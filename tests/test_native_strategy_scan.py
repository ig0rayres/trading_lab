"""N100.7 — native strategy scan enqueue (offline)."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import native_strategy_scan as nss  # noqa: E402
from native_strategy_scan import run_once  # noqa: E402
from operation_params import save_settings  # noqa: E402

from test_lab import _momentum_fixture  # noqa: E402


def _upstream_ready() -> bool:
    root = Path(os.environ.get('UPSTREAM_DIR', '/home/igor/cursor/trading-lab/vendor/day-trader-skill'))
    return (root / 'trader-exit' / 'exit.py').is_file()


NOW_US = datetime(2026, 10, 20, 17, 0, tzinfo=timezone.utc)
NOW_WEEKEND = datetime(2026, 10, 18, 17, 0, tzinfo=timezone.utc)
SECRET = 's' * 32


def _momentum_long_opp() -> dict:
    return {
        'strategy_key': 'momentum',
        'market': 'US_EQUITY',
        'symbol': 'AAPL',
        'side': 'buy',
        'bar_key': 'm1',
        'ticket': {
            'strategy_key': 'momentum',
            'side': 'buy',
            'ticket_entry': 105.0,
            'ticket_stop': 98.0,
            'ticket_target': 115.5,
            'levels_source': 'lab_momentum',
        },
    }


def _ta_barato_short_b3() -> dict:
    return {
        'strategy_key': 'ta_barato',
        'market': 'B3_EQUITY',
        'symbol': 'PETR4',
        'side': 'sell',
        'bar_key': 'tb1',
        'ticket': {
            'strategy_key': 'ta_barato',
            'side': 'sell',
            'ticket_entry': 40.0,
            'ticket_stop': 42.0,
            'ticket_target': 36.0,
            'levels_source': 'structure_1h',
        },
    }


@unittest.skipUnless(_upstream_ready(), 'vendor trader-exit missing')
class NativeStrategyScanTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        save_settings(
            self.root,
            {
                'structure_detector': 'zigzag',
                'structure_zigzag_m': 2.0,
                'structure_atr_k': 1.0,
                'target_r': 2.0,
                'min_reward_risk': 0.1,
                'structure_queue_enabled': True,
            },
        )
        self.queue = self.root / 'queue'
        self.queue.mkdir()
        self.env = {
            'SIGNAL_COPY_SECRET': SECRET,
            'USD_BRL_REFERENCE': '5.0',
            'LIVE_TRADING_ENABLED': 'false',
            'ALPACA_PAPER_TRADE': 'true',
        }

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run(self, **kwargs):
        phases = kwargs.pop(
            'strategy_phases',
            {'momentum': 'paper_limited', 'ta_barato': 'paper_limited', 'mean_reversion': 'paper_limited'},
        )
        return run_once(
            self.root,
            submit=True,
            now=kwargs.pop('now', NOW_US),
            queue_dir=self.queue,
            strategy_phases=phases,
            opportunities=kwargs.pop('opportunities', None),
            size_fn=kwargs.pop('size_fn', lambda _opp, _fx: (1, None)),
            **kwargs,
        )

    def test_shadow_phase_does_not_write_queue(self):
        with patch.dict(os.environ, self.env, clear=False):
            out = self._run(
                strategy_phases={'momentum': 'shadow', 'ta_barato': 'shadow', 'mean_reversion': 'shadow'},
                opportunities=[_momentum_long_opp()],
            )
        self.assertEqual(out['orders_sent'], 0)
        self.assertEqual(out['enqueued'], 0)
        self.assertEqual(list(self.queue.glob('*.json')), [])
        reasons = {row['reason'] for row in out.get('skipped', [])}
        self.assertIn('STRATEGY_PHASE_BLOCKED', reasons)

    def test_paper_phase_enqueues_signed_ticket_orders_sent_zero(self):
        with patch.dict(os.environ, self.env, clear=False):
            out = self._run(opportunities=[_momentum_long_opp()])
        self.assertEqual(out['orders_sent'], 0)
        self.assertEqual(out['enqueued'], 1)
        files = list(self.queue.glob('*.json'))
        self.assertEqual(len(files), 1)
        body = json.loads(files[0].read_text(encoding='utf-8'))
        self.assertEqual(body['strategy_key'], 'momentum')
        self.assertNotEqual(body['strategy_key'], 'signal_copy')
        self.assertIn('provider_signature', body)

    def test_structure_queue_off_skips(self):
        save_settings(self.root, {'structure_queue_enabled': False})
        with patch.dict(os.environ, self.env, clear=False):
            out = self._run(opportunities=[_momentum_long_opp()])
        self.assertEqual(out['enqueued'], 0)
        reasons = {row['reason'] for row in out.get('skipped', [])}
        self.assertIn('STRUCTURE_QUEUE_DISABLED', reasons)

    def test_short_b3_and_crypto_not_enqueued(self):
        with patch.dict(os.environ, self.env, clear=False):
            out = self._run(opportunities=[_ta_barato_short_b3()])
        self.assertEqual(out['enqueued'], 0)
        reasons = {row['reason'] for row in out.get('skipped', [])}
        self.assertIn('INVALID_TICKET', reasons)

    def test_outside_existing_session_skips(self):
        with patch.dict(os.environ, self.env, clear=False):
            out = self._run(opportunities=[_momentum_long_opp()], now=NOW_WEEKEND)
        self.assertEqual(out['enqueued'], 0)
        reasons = {row['reason'] for row in out.get('skipped', [])}
        self.assertIn('OUTSIDE_SIGNAL_SESSION', reasons)

    def test_fetch_is_injected(self):
        from original import load_original

        exit_mod = load_original().exit
        fetch = MagicMock(return_value=_momentum_fixture())
        report = {'candidates': [{'symbol': 'AAPL', 'intraday_bars': []}]}
        with patch.dict(os.environ, self.env, clear=False):
            nss.collect_opportunities(
                self.root,
                now=NOW_US,
                momentum_fetch=fetch,
                exit_mod=exit_mod,
                day_report=report,
                bars_for=lambda _m, _s: (None, 'INJECTED_SKIP'),
                daily_fetch=lambda _s: [],
            )
        fetch.assert_called()