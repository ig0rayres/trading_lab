"""N100.7 — native strategy scan enqueue (offline)."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import native_strategy_scan as nss  # noqa: E402
from native_strategy_scan import run_once  # noqa: E402
from operation_params import save_settings  # noqa: E402

from market_opportunities import build_ta_barato_ticket, inspect  # noqa: E402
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


def _ta_barato_inspect_bars() -> list[dict]:
    start = datetime(2026, 1, 2, 15, 0, tzinfo=timezone.utc)
    swing: list[float] = []
    price = 100.0
    direction = 1
    for _ in range(30):
        price += direction * 2.0
        if price >= 118:
            price, direction = 118.0, -1
        elif price <= 92:
            price, direction = 92.0, 1
        swing.append(price)
    closes = swing + [100.0, 100.0, 100.0, 100.0, 100.0, 93.0, 94.0]
    bars = []
    for i, close in enumerate(closes):
        at = (start + timedelta(hours=i)).isoformat()
        bars.append(
            {
                'at': at,
                'close': close,
                'high': close + 0.6,
                'low': close - 0.6,
                'volume': 1000.0 + float(i),
            },
        )
    return bars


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
                opportunity_bars=lambda _m, _s: (None, False, 'INJECTED_SKIP'),
                daily_fetch=lambda _s, _n: [],
            )
        fetch.assert_called()

    def test_quality_unverified_blocks_ta_barato_collect(self):
        from original import load_original

        bars = _ta_barato_inspect_bars()
        exit_mod = load_original().exit

        def opp_bars(_market: str, _symbol: str):
            return bars, False, None

        with patch.dict(os.environ, self.env, clear=False):
            opps = nss.collect_opportunities(
                self.root,
                now=NOW_US,
                momentum_fetch=MagicMock(return_value=[]),
                exit_mod=exit_mod,
                day_report={'candidates': []},
                opportunity_bars=opp_bars,
                bars_for=lambda _m, _s: ([{'h': 1.0, 'l': 0.5, 'c': 0.8}] * 8, None),
                daily_fetch=lambda _s, _n: [],
            )
        self.assertFalse(any(row.get('strategy_key') == 'ta_barato' for row in opps))
        screen = inspect(
            {
                'market': 'US_EQUITY',
                'symbol': 'AAPL',
                'bars': bars,
                'quality_verified': False,
                'event_reviewed': False,
            },
        )
        self.assertIn('QUALITY_UNVERIFIED', screen['issues'])
        built = build_ta_barato_ticket(
            {
                'market': 'US_EQUITY',
                'symbol': 'AAPL',
                'bars': bars,
                'quality_verified': False,
                'event_reviewed': False,
            },
            side='buy',
            operation_params={
                'structure_detector': 'zigzag',
                'structure_zigzag_m': 2.0,
                'structure_atr_k': 1.0,
                'target_r': 2.0,
                'min_reward_risk': 0.1,
            },
        )
        self.assertFalse(built.get('ok'))
        self.assertEqual(built.get('reason'), 'QUALITY_UNVERIFIED')

    def test_catalyst_not_reviewed_does_not_block_enqueue(self):
        bars = _ta_barato_inspect_bars()
        item = {
            'market': 'US_EQUITY',
            'symbol': 'AAPL',
            'bars': bars,
            'quality_verified': True,
            'event_reviewed': False,
        }
        screen = inspect(item)
        self.assertIn('CATALYST_NOT_REVIEWED', screen['issues'])
        built = build_ta_barato_ticket(
            item,
            side='buy',
            operation_params={
                'structure_detector': 'zigzag',
                'structure_zigzag_m': 2.0,
                'structure_atr_k': 1.0,
                'target_r': 2.0,
                'min_reward_risk': 0.1,
            },
        )
        self.assertTrue(built.get('ok'), built)
        opp = {
            'strategy_key': 'ta_barato',
            'market': 'US_EQUITY',
            'symbol': 'AAPL',
            'side': 'buy',
            'bar_key': 'tb',
            'ticket': built['ticket'],
        }
        with patch.dict(os.environ, self.env, clear=False):
            out = self._run(opportunities=[opp])
        self.assertEqual(out['enqueued'], 1)

    def test_submit_uses_snapshot_without_collect_or_fetch(self):
        nss.persist_opportunities_snapshot(self.root, [_momentum_long_opp()], now=NOW_US)
        collect = MagicMock()
        fetch_live = MagicMock()
        with patch.dict(os.environ, self.env, clear=False):
            with patch.object(nss, 'collect_opportunities', collect):
                with patch('day_radar.fetch_live', fetch_live):
                    out = run_once(
                        self.root,
                        submit=True,
                        now=NOW_US,
                        queue_dir=self.queue,
                    )
        collect.assert_not_called()
        fetch_live.assert_not_called()
        self.assertEqual(out['enqueued'], 1)

    def test_submit_rejects_stale_snapshot(self):
        stale = NOW_US - timedelta(seconds=901)
        nss.persist_opportunities_snapshot(self.root, [_momentum_long_opp()], now=stale)
        with patch.dict(os.environ, {**self.env, 'DAY_RADAR_INTERVAL_SEC': '900'}, clear=False):
            out = run_once(
                self.root,
                submit=True,
                now=NOW_US,
                queue_dir=self.queue,
            )
        self.assertEqual(out['status'], 'BLOCKED')
        self.assertEqual(out['reject_code'], 'SNAPSHOT_STALE_OR_MISSING')
        self.assertEqual(out['enqueued'], 0)