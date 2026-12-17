import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from n102_fixtures import apply_n102_fixtures
from signal_copy import sign
import tradingview_worker as tvw
from tradingview_worker import process_one


class TradingviewWorkerCriteriaGateTests(unittest.TestCase):
    def setUp(self):
        apply_n102_fixtures(self)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        wh = Path(self.tmp.name)
        self.pending = wh / 'pending'
        self.pending.mkdir(parents=True)
        self.dashboard = wh
        tvw.BASE = self.pending
        self.secret = 'w' * 32
        self.env = {
            'TV_QUEUE_DIR': str(self.pending),
            'DASHBOARD_ROOT': str(self.dashboard),
            'LIVE_TRADING_ENABLED': 'false',
            'SIGNAL_COPY_SECRET': self.secret,
            'USD_BRL_REFERENCE': '5',
            'ALPACA_PAPER_TRADE': 'true',
            'ALPACA_BASE_URL': 'https://paper-api.alpaca.markets',
            'ALPACA_API_KEY': 'k',
            'ALPACA_SECRET_KEY': 's',
        }
        self.env_patch = patch.dict(os.environ, self.env, clear=False)
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)

    def _write_intel(self):
        intel = self.dashboard / 'intelligence'
        intel.mkdir(parents=True, exist_ok=True)
        snap = {
            'status': 'OK',
            'as_of': '2026-01-01T00:00:00+00:00',
            'forecasts': [
                {
                    'symbol': 'AAPL',
                    'direction': 'down',
                    'expected_move_pct': -5.0,
                    'band_pct': 3.0,
                    'last_close': 100.0,
                }
            ],
        }
        (intel / 'timesfm_forecasts_latest.json').write_text(json.dumps(snap), encoding='utf-8')
        (intel / 'timesfm_settings.json').write_text(
            json.dumps(
                {
                    'signal_source_on': False,
                    'min_expected_move_pct': 1.0,
                    'max_band_pct': 20.0,
                    'max_symbols': None,
                    'stop_pct': None,
                    'min_criteria': 4,
                    'criteria_mode': 'contagem',
                    'momentum_vote_on': False,
                }
            ),
            encoding='utf-8',
        )

    def _signed_path(self):
        body = {
            'provider': 'tv',
            'signal_id': 'worker-crit-123456',
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'market': 'US_EQUITY',
            'sent_at_utc': '2026-01-01T12:00:00+00:00',
            'entry': '100',
            'stop': '99',
            'target': '104',
            'quantity': 1,
            'ttl_seconds': 30,
            'strategy_key': 'signal_copy',
        }
        body['provider_signature'] = sign(body, self.secret)
        path = self.pending / 'crit.json'
        path.write_text(json.dumps(body), encoding='utf-8')
        return path

    def test_criteria_below_min_blocks_before_paper_gate(self):
        self._write_intel()
        path = self._signed_path()
        posts = []

        def forbidden_post(*_a, **_k):
            posts.append(1)
            return {'status': 'PAPER_SUBMITTED', 'orders_sent': 1}

        with patch('tradingview_worker.validate', return_value=[]):
            with patch('tradingview_worker.validate_env', return_value=5.0):
                with patch('tradingview_worker.broker_open_positions', return_value=[]):
                    ledger_env = {k: v for k, v in os.environ.items() if k != 'LEDGER_DATABASE_URL'}
                    with patch.dict(os.environ, ledger_env, clear=True):
                        with patch('tradingview_worker.is_us_market_open', return_value=True):
                            with patch(
                                'tradingview_worker.process_after_gate_b',
                                side_effect=forbidden_post,
                            ):
                                result = process_one(path)
        self.assertEqual(posts, [])
        self.assertEqual(result.get('reject_code'), 'TIMESFM_CRITERIA_BELOW_MIN')
        self.assertEqual(result.get('reasons', [None])[0], 'TIMESFM_CRITERIA_BELOW_MIN')
        self.assertEqual(result.get('orders_sent', 0), 0)
        label = str(
            (result.get('timesfm') or {}).get('criteria_met')
            or (result.get('timesfm') or {}).get('count_label')
            or ''
        )
        self.assertRegex(label, r'^\d+/\d+ \(\d+\)$')
        self.assertEqual(
            result.get('message'),
            f'Critérios abaixo do mínimo: {label}.',
        )

    def test_native_strategy_skips_min_criteria_when_set(self):
        import native_strategy_scan as nss

        self._write_intel()
        opp = {
            'strategy_key': 'momentum',
            'market': 'US_EQUITY',
            'symbol': 'AAPL',
            'side': 'buy',
            'bar_key': '20261020T1500',
            'ticket': {
                'strategy_key': 'momentum',
                'side': 'buy',
                'ticket_entry': 100.0,
                'ticket_stop': 99.0,
                'ticket_target': 101.5,
                'levels_source': 'lab_momentum',
            },
        }
        body = nss._body_from_opportunity(opp, qty=1, now=datetime.now(timezone.utc))
        body['provider_signature'] = sign(body, self.secret)
        path = self.pending / 'native-crit.json'
        path.write_text(json.dumps(body), encoding='utf-8')
        with patch('tradingview_worker.broker_open_positions', return_value=[]):
            with patch('tradingview_worker.is_us_market_open', return_value=True):
                with patch(
                    'tradingview_worker.process_after_gate_b',
                    return_value={'status': 'QUEUED', 'orders_sent': 0},
                ) as after_gate_b:
                    result = process_one(path)
        self.assertTrue(after_gate_b.called, result)
        self.assertNotEqual(result.get('reject_code'), 'TIMESFM_CRITERIA_BELOW_MIN')

    def test_native_process_one_min_criteria_unset(self):
        import native_strategy_scan as nss

        intel = self.dashboard / 'intelligence'
        intel.mkdir(parents=True, exist_ok=True)
        (intel / 'timesfm_settings.json').write_text(
            json.dumps({'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False}),
            encoding='utf-8',
        )
        opp = {
            'strategy_key': 'momentum',
            'market': 'US_EQUITY',
            'symbol': 'AAPL',
            'side': 'buy',
            'bar_key': '20261020T1500',
            'ticket': {
                'strategy_key': 'momentum',
                'side': 'buy',
                'ticket_entry': 50.0,
                'ticket_stop': 49.5,
                'ticket_target': 51.0,
                'levels_source': 'lab_momentum',
            },
        }
        body = nss._body_from_opportunity(
            opp,
            qty=1,
            now=datetime.now(timezone.utc),
        )
        body['provider_signature'] = sign(body, self.secret)
        path = self.pending / 'native.json'
        path.write_text(json.dumps(body), encoding='utf-8')
        with patch('tradingview_worker.broker_open_positions', return_value=[]):
            with patch('tradingview_worker.is_us_market_open', return_value=True):
                with patch(
                    'tradingview_worker.process_after_gate_b',
                    return_value={'status': 'QUEUED', 'orders_sent': 0},
                ) as after_gate_b:
                    result = process_one(path)
        self.assertTrue(after_gate_b.called, result)
        reasons = [str(r) for r in (result.get('reasons') or [])]
        reject = str(result.get('reject_code') or '')
        self.assertNotIn('INVALID_SIGNAL_ID', reasons + [reject])
        self.assertNotRegex(reject, r'TIMESFM_CRITERIA')
        self.assertFalse(any('TIMESFM_CRITERIA' in r for r in reasons))

    def test_empty_minimum_still_reaches_gate_b(self):
        intel = self.dashboard / 'intelligence'
        intel.mkdir(parents=True, exist_ok=True)
        (intel / 'timesfm_settings.json').write_text(
            json.dumps({'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False}),
            encoding='utf-8',
        )
        path = self._signed_path()
        with patch('tradingview_worker.validate', return_value=[]):
            with patch('tradingview_worker.validate_env', return_value=5.0):
                with patch('tradingview_worker.broker_open_positions', return_value=[]):
                    with patch('tradingview_worker.is_us_market_open', return_value=True):
                        with patch(
                            'tradingview_worker.process_after_gate_b',
                            return_value={'status': 'BLOCKED', 'orders_sent': 0},
                        ) as gate:
                            process_one(path)
        gate.assert_called_once()


if __name__ == '__main__':
    unittest.main()