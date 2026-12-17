"""N97.5 — TradingView HMAC queue, worker structural fill, C2 target, defer."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import operation_params as op
from n102_fixtures import apply_n102_fixtures
from gate_b_test_clock import patch_worker_gate_b_session
from market_defer import defer_signal_record, release_deferred_when_open
from signal_copy import sign, validate
from tradingview_webhook import ingest
import tradingview_worker as tvw
from tradingview_worker import process_one

SECRET = 's' * 32
WEBHOOK_TOKEN = 'w' * 48
OPEN_UTC = datetime(2026, 10, 28, 19, 0, tzinfo=timezone.utc)
FX = Decimal('5')
PIVOT = 2
ATR_K = 1.0


def _bar(h: float, low: float, c: float) -> dict[str, float]:
    return {'h': h, 'l': low, 'c': c}


def _swing_bars() -> list[dict[str, float]]:
    return [
        _bar(110, 100, 105),
        _bar(110, 100, 105),
        _bar(110, 100, 105),
        _bar(110, 100, 105),
        _bar(60, 50, 55),
        _bar(110, 100, 105),
        _bar(110, 100, 105),
        _bar(160, 140, 150),
        _bar(110, 100, 105),
        _bar(110, 100, 105),
    ]


def _upstream_ready() -> bool:
    upstream = Path(
        os.environ.get(
            'UPSTREAM_DIR',
            '/home/igor/cursor/trading-lab/vendor/day-trader-skill',
        ),
    )
    return (upstream / 'trader-exit' / 'exit.py').is_file()


def _tv_payload(**overrides) -> dict:
    body = {
        'provider': 'tradingview',
        'signal_id': 'TV-N97-5-001',
        'symbol': 'AAPL',
        'side': 'buy',
        'asset_class': 'us_equity',
        'sent_at_utc': OPEN_UTC.isoformat(),
        'entry': '105',
        'quantity': 1,
        'ttl_seconds': 30,
    }
    body.update(overrides)
    return body


def _upstream_dir() -> str:
    return os.environ.get(
        'UPSTREAM_DIR',
        '/home/igor/cursor/trading-lab/vendor/day-trader-skill',
    )


def _patch_env(root: Path, **extra) -> patch:
    env = {
        k: v
        for k, v in os.environ.items()
        if k != 'LEDGER_DATABASE_URL'
    }
    env.update(
        {
            'SIGNAL_COPY_SECRET': SECRET,
            'DASHBOARD_ROOT': str(root),
            'UPSTREAM_DIR': _upstream_dir(),
        },
    )
    env.update(extra)
    return patch.dict(os.environ, env, clear=True)


def _read_single_queue(pending: Path) -> dict:
    return json.loads(next(pending.glob('*.json')).read_text(encoding='utf-8'))


def _digest_for(provider: str, signal_id: str) -> str:
    return hashlib.sha256(f'{provider}|{signal_id}'.encode()).hexdigest()


@unittest.skipUnless(_upstream_ready(), 'vendor trader-exit missing')
class N975WebhookTests(unittest.TestCase):
    def test_missing_stop_queues_with_hmac_and_needs_levels(self):
        fetch_calls: list[str] = []

        def _no_fetch(sym: str):
            fetch_calls.append(sym)
            return _swing_bars()

        with patch(
            'operation_params.fill_missing_prices',
            side_effect=AssertionError('no network on webhook'),
        ):
            with tempfile.TemporaryDirectory() as d:
                root = Path(d)
                pending = root / 'pending'
                pending.mkdir()
                with _patch_env(root):
                    status, body = ingest(
                        _tv_payload(signal_id='TV-NEEDS-LVL'),
                        WEBHOOK_TOKEN,
                        pending,
                        now=OPEN_UTC,
                    )
                self.assertEqual(status, 202, body)
                self.assertEqual(body['status'], 'QUEUED')
                ticket = _read_single_queue(pending)
                self.assertTrue(ticket.get('needs_levels'))
                self.assertNotIn('stop', ticket)
                self.assertEqual(fetch_calls, [])
                self.assertTrue(
                    hmac.compare_digest(str(ticket['provider_signature']), sign(ticket, SECRET)),
                )

    def test_duplicate_post_same_stem(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            pending = root / 'pending'
            pending.mkdir()
            payload = _tv_payload(signal_id='TV-DEDUP')
            with _patch_env(root):
                a = ingest(payload, WEBHOOK_TOKEN, pending, now=OPEN_UTC)
                b = ingest(payload, WEBHOOK_TOKEN, pending, now=OPEN_UTC)
            stem = _digest_for('tradingview', 'TV-DEDUP')
            self.assertTrue((pending / f'{stem}.json').is_file())
            self.assertEqual(b[1]['status'], 'DUPLICATE_IGNORED')
            self.assertEqual(a[1]['reference'], b[1]['reference'])


@unittest.skipUnless(_upstream_ready(), 'vendor trader-exit missing')
class N975WorkerTests(unittest.TestCase):
    def _settings(self, root: Path) -> None:
        op.save_settings(
            root,
            {
                'structure_detector': 'fractal',
                'structure_pivot_bars': PIVOT,
                'structure_atr_k': ATR_K,
                'target_r': 2.0,
                'min_reward_risk': 0.5,
            },
        )

    def test_auth_failed_without_signature_never_fetches(self):
        fetched: list[str] = []

        def _bars(sym: str):
            fetched.append(sym)
            return _swing_bars()

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            wh = root / 'webhooks'
            pending = wh / 'pending'
            pending.mkdir(parents=True)
            (wh / 'journal.jsonl').write_text('', encoding='utf-8')
            body = {
                'provider': 'tradingview',
                'signal_id': 'abc123',
                'symbol': 'AAPL',
                'side': 'buy',
                'asset_class': 'us_equity',
                'market': 'US_EQUITY',
                'sent_at_utc': OPEN_UTC.isoformat(),
                'entry': '105',
                'quantity': 1,
                'ttl_seconds': 30,
                'strategy_key': 'signal_copy',
                'needs_levels': True,
            }
            path = pending / 'unsigned.json'
            path.write_text(json.dumps(body), encoding='utf-8')
            tvw.BASE = pending
            env = {
                'TV_QUEUE_DIR': str(pending),
                'DASHBOARD_ROOT': str(root),
                'SIGNAL_COPY_SECRET': SECRET,
                'USD_BRL_REFERENCE': '5',
                'UPSTREAM_DIR': _upstream_dir(),
                'LIVE_TRADING_ENABLED': 'false',
                'ALPACA_PAPER_TRADE': 'true',
                'ALPACA_BASE_URL': 'https://paper-api.alpaca.markets',
                'ALPACA_API_KEY': 'k',
                'ALPACA_SECRET_KEY': 's',
            }
            with patch.dict(os.environ, env, clear=True):
                with patch('tradingview_worker._bars_for_symbol', side_effect=_bars):
                    result = process_one(path)
            self.assertEqual(fetched, [])
            self.assertIn('AUTH_FAILED', result.get('reasons') or [])

    def test_fills_levels_preserves_signal_id_and_sent_at(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            wh = root / 'webhooks'
            pending = wh / 'pending'
            pending.mkdir(parents=True)
            (wh / 'journal.jsonl').write_text('', encoding='utf-8')
            self._settings(root)
            run_now = datetime.now(timezone.utc)
            payload = _tv_payload(
                signal_id='TV-WORKER-FILL',
                entry='100',
                sent_at_utc=run_now.isoformat(),
            )
            with _patch_env(root):
                ingest(payload, WEBHOOK_TOKEN, pending, now=run_now)
            path = next(pending.glob('*.json'))
            orig = json.loads(path.read_text(encoding='utf-8'))
            orig_id = orig['signal_id']
            orig_sent = orig['sent_at_utc']
            tvw.BASE = pending
            env = {
                'TV_QUEUE_DIR': str(pending),
                'DASHBOARD_ROOT': str(root),
                'SIGNAL_COPY_SECRET': SECRET,
                'USD_BRL_REFERENCE': '5',
                'UPSTREAM_DIR': _upstream_dir(),
                'LIVE_TRADING_ENABLED': 'false',
                'ALPACA_PAPER_TRADE': 'true',
                'ALPACA_BASE_URL': 'https://paper-api.alpaca.markets',
                'ALPACA_API_KEY': 'k',
                'ALPACA_SECRET_KEY': 's',
            }
            with patch.dict(os.environ, env, clear=True):
                with patch('strategy_catalog.resolve_strategy_phase', return_value='paper_limited'):
                    with patch('tradingview_worker.is_us_market_open', return_value=True):
                        with patch('tradingview_worker.broker_open_positions', return_value=[]):
                            with patch_worker_gate_b_session():
                                with patch(
                                    'tradingview_worker.process_after_gate_b',
                                    return_value={'status': 'QUEUED', 'orders_sent': 0},
                                ):
                                    with patch(
                                        'tradingview_worker._bars_for_symbol',
                                        return_value=_swing_bars(),
                                    ):
                                        result = process_one(path)
            self.assertNotIn('AUTH_FAILED', result.get('reasons') or [])
            completed = json.loads(
                (wh / 'processed' / path.name).read_text(encoding='utf-8'),
            )
            self.assertEqual(completed['signal_id'], orig_id)
            self.assertEqual(completed['sent_at_utc'], orig_sent)
            self.assertEqual(completed.get('levels_source'), 'structure_1h')
            self.assertNotIn('needs_levels', completed)

    def test_wide_stop_yields_risk_or_notional_limit(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            wh = root / 'webhooks'
            pending = wh / 'pending'
            pending.mkdir(parents=True)
            (wh / 'journal.jsonl').write_text('', encoding='utf-8')
            op.save_settings(
                root,
                {
                    'structure_detector': 'fractal',
                    'structure_pivot_bars': PIVOT,
                    'structure_atr_k': ATR_K,
                    'target_r': 2.0,
                    'min_reward_risk': 0.5,
                    'risk_pct': 0.01,
                },
            )
            run_now = datetime.now(timezone.utc)
            payload = _tv_payload(
                signal_id='TV-RISK-CAP',
                entry='100',
                quantity=500,
                sent_at_utc=run_now.isoformat(),
            )
            with _patch_env(root):
                ingest(payload, WEBHOOK_TOKEN, pending, now=run_now)
            path = next(pending.glob('*.json'))
            tvw.BASE = pending
            env = {
                'TV_QUEUE_DIR': str(pending),
                'DASHBOARD_ROOT': str(root),
                'SIGNAL_COPY_SECRET': SECRET,
                'USD_BRL_REFERENCE': '5',
                'UPSTREAM_DIR': _upstream_dir(),
                'LIVE_TRADING_ENABLED': 'false',
                'ALPACA_PAPER_TRADE': 'true',
                'ALPACA_BASE_URL': 'https://paper-api.alpaca.markets',
                'ALPACA_API_KEY': 'k',
                'ALPACA_SECRET_KEY': 's',
            }
            with patch.dict(os.environ, env, clear=True):
                with patch(
                    'tradingview_worker._bars_for_symbol',
                    return_value=_swing_bars(),
                ):
                    with patch.object(
                        op,
                        'read_paper_equity_brl',
                        return_value=(Decimal('10000'), None),
                    ):
                        result = process_one(path)
            self.assertIn('RISK_OR_NOTIONAL_LIMIT', result.get('reasons') or [])


class N975DeferTests(unittest.TestCase):
    def setUp(self):
        apply_n102_fixtures(self)

    def test_structural_defer_does_not_store_stop_pct(self):
        signal = {
            'provider': 'timesfm',
            'signal_id': 'struct-defer',
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'market': 'US_EQUITY',
            'entry': '100',
            'stop': '95',
            'target': '110',
            'quantity': 1,
            'ttl_seconds': 30,
            'strategy_key': 'signal_copy',
            'levels_source': 'structure_1h',
        }
        with tempfile.TemporaryDirectory() as d:
            queue = Path(d) / 'pending'
            queue.mkdir()
            defer_signal_record(queue, 's1', signal)
            record = json.loads((queue.parent / 'deferred' / 's1.json').read_text())
            self.assertNotIn('stop_pct', record)

    def test_deferred_with_stop_pct_keeps_stored_prices(self):
        secret = SECRET
        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'SIGNAL_COPY_SECRET': secret,
            'USD_BRL_REFERENCE': '5',
            'ALPACA_PAPER_TRADE': 'true',
            'ALPACA_BASE_URL': 'https://paper-api.alpaca.markets',
            'ALPACA_API_KEY': 'k',
            'ALPACA_SECRET_KEY': 's',
        }
        signal = {
            'provider': 'tradingview',
            'signal_id': 'legacy-pct',
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'market': 'US_EQUITY',
            'entry': '100',
            'stop': '99',
            'target': '102',
            'quantity': 1,
            'ttl_seconds': 30,
            'strategy_key': 'signal_copy',
        }
        with tempfile.TemporaryDirectory() as d:
            queue = Path(d) / 'pending'
            queue.mkdir()
            defer_signal_record(queue, 'l1', signal, stop_pct=1.25)
            with patch('market_defer.is_us_market_open', return_value=True):
                with patch('market_defer._fresh_price_us', return_value=(100.0, None)):
                    with patch('market_defer._resize_qty', return_value=(1, None)):
                        outcomes = release_deferred_when_open(queue, env=env)
            self.assertEqual(outcomes[0]['status'], 'released')
            body = json.loads(next(queue.glob('*.json')).read_text(encoding='utf-8'))
            self.assertEqual(float(body['stop']), 99.0)
            self.assertEqual(float(body['target']), 102.0)


if __name__ == '__main__':
    unittest.main()