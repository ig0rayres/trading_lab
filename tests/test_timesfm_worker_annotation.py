import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import tradingview_worker as tvw
from signal_copy import sign
from tradingview_worker import process_one


class TimesFmWorkerAnnotationTests(unittest.TestCase):
    def _write_pending(self, base: Path, payload: dict) -> Path:
        pending = base / 'pending'
        pending.mkdir(parents=True, exist_ok=True)
        path = pending / 'sig-test.json'
        path.write_text(json.dumps(payload), encoding='utf-8')
        return path

    def _signal_body(self):
        body = {
            'provider': 'tradingview',
            'signal_id': 'worker-tfm-ann-001',
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'market': 'US_EQUITY',
            'sent_at_utc': '2026-01-01T12:00:00+00:00',
            'entry': '100',
            'stop': '95',
            'target': '110',
            'quantity': 1,
            'ttl_seconds': 30,
            'strategy_key': 'signal_copy',
        }
        body['provider_signature'] = sign(body, 'z' * 24)
        return body

    def test_process_one_includes_timesfm_and_same_gate_b(self):
        captured = {}

        def _gate_b(obj, decision, env, queue_idempotency_key):
            captured['decision'] = decision
            return {'status': 'PAPER_SUBMITTED', 'orders_sent': 0}

        snap = {
            'status': 'OK',
            'as_of': '2026-01-01T00:00:00+00:00',
            'forecasts': [{'symbol': 'AAPL', 'direction': 'up', 'expected_move_pct': 1.0}],
        }
        with tempfile.TemporaryDirectory() as d:
            wh = Path(d) / 'webhooks'
            wh.mkdir()
            (wh / 'journal.jsonl').write_text('', encoding='utf-8')
            intel = Path(d) / 'intelligence'
            intel.mkdir()
            (intel / 'timesfm_forecasts_latest.json').write_text(json.dumps(snap), encoding='utf-8')
            path = self._write_pending(wh, self._signal_body())
            tvw.BASE = wh / 'pending'
            env = {
                'TV_QUEUE_DIR': str(wh / 'pending'),
                'DASHBOARD_ROOT': d,
                'SIGNAL_COPY_SECRET': 'z' * 24,
                'USD_BRL_REFERENCE': '5.0',
                'LIVE_TRADING_ENABLED': 'false',
            }
            with patch.dict(os.environ, env, clear=False):
                with patch('tradingview_worker.validate', return_value=[]):
                    with patch('tradingview_worker.validate_env', return_value=5.0):
                        with patch('tradingview_worker.is_us_market_open', return_value=True):
                            with patch('tradingview_worker.broker_open_positions', return_value=[]):
                                with patch('tradingview_worker.evaluate_signed_signal', return_value={'allow': True}):
                                    with patch('tradingview_worker.process_after_gate_b', side_effect=_gate_b):
                                        result = process_one(path)
            self.assertIn('timesfm', result)
            self.assertEqual(result['timesfm'].get('agreement'), 'concorda')
            decision_with = captured['decision']

        with tempfile.TemporaryDirectory() as d2:
            wh2 = Path(d2) / 'webhooks'
            wh2.mkdir()
            (wh2 / 'journal.jsonl').write_text('', encoding='utf-8')
            path2 = self._write_pending(wh2, self._signal_body())
            tvw.BASE = wh2 / 'pending'
            env2 = {
                'TV_QUEUE_DIR': str(wh2 / 'pending'),
                'DASHBOARD_ROOT': d2,
                'SIGNAL_COPY_SECRET': 'z' * 24,
                'USD_BRL_REFERENCE': '5.0',
                'LIVE_TRADING_ENABLED': 'false',
            }
            captured2 = {}

            def _gate_b2(obj, decision, env, queue_idempotency_key):
                captured2['decision'] = decision
                return {'status': 'PAPER_SUBMITTED', 'orders_sent': 0}

            with patch.dict(os.environ, env2, clear=False):
                with patch('tradingview_worker.validate', return_value=[]):
                    with patch('tradingview_worker.validate_env', return_value=5.0):
                        with patch('tradingview_worker.is_us_market_open', return_value=True):
                            with patch('tradingview_worker.broker_open_positions', return_value=[]):
                                with patch('tradingview_worker.evaluate_signed_signal', return_value={'allow': True}):
                                    with patch('tradingview_worker.process_after_gate_b', side_effect=_gate_b2):
                                        process_one(path2)
            self.assertEqual(captured2['decision'], decision_with)

    def test_annotate_failure_still_has_sem_previsao(self):
        with tempfile.TemporaryDirectory() as d:
            wh = Path(d) / 'webhooks'
            wh.mkdir()
            (wh / 'journal.jsonl').write_text('', encoding='utf-8')
            path = self._write_pending(wh, self._signal_body())
            tvw.BASE = wh / 'pending'
            env = {
                'TV_QUEUE_DIR': str(wh / 'pending'),
                'DASHBOARD_ROOT': d,
                'SIGNAL_COPY_SECRET': 'z' * 24,
                'USD_BRL_REFERENCE': '5.0',
                'LIVE_TRADING_ENABLED': 'false',
            }
            with patch.dict(os.environ, env, clear=False):
                with patch('tradingview_worker.validate', return_value=[]):
                    with patch('tradingview_worker.validate_env', return_value=5.0):
                        with patch('tradingview_worker.is_us_market_open', return_value=True):
                            with patch('tradingview_worker.broker_open_positions', return_value=[]):
                                with patch('tradingview_worker.evaluate_signed_signal', return_value={'allow': True}):
                                    with patch('tradingview_worker.process_after_gate_b', return_value={'status': 'OK', 'orders_sent': 0}):
                                        with patch('timesfm_scan.annotate', side_effect=RuntimeError('boom')):
                                            result = process_one(path)
            self.assertEqual(result['timesfm']['agreement'], 'sem_previsao')


if __name__ == '__main__':
    unittest.main()