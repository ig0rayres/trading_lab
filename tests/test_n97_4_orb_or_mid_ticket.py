"""N97.4 — ORB ticket uses or-mid and confirmation_close entry."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

_VENDOR = Path('/home/igor/cursor/trading-lab/vendor/day-trader-skill')
if _VENDOR.is_dir():
    os.environ.setdefault('UPSTREAM_DIR', str(_VENDOR))

import operation_params as op
import timesfm_criteria as crit
from timesfm_scan import (
    apply_orb_ticket_overlay,
    candidates,
    compose_orb_levels,
    enqueue_once,
    save_settings,
)


def _orb_ny_open(session: str = '2026-10-27') -> datetime:
    y, m, d = (int(part) for part in session.split('-'))
    return datetime(y, m, d, 11, 0, tzinfo=ZoneInfo('America/New_York'))


def _upstream_ready() -> bool:
    upstream = Path(
        os.environ.get(
            'UPSTREAM_DIR',
            '/home/igor/cursor/trading-lab/vendor/day-trader-skill',
        ),
    )
    return (upstream / 'trader-exit' / 'exit.py').is_file()


def _day_fixture(
    *,
    session: str,
    symbol: str = 'AAPL',
    side: str = 'LONG',
    or_high: float = 101.0,
    or_low: float = 99.0,
    confirmation: float = 102.5,
    blockers: list[str] | None = None,
) -> dict:
    kind = 'ORB_15M_BREAKOUT' if side == 'LONG' else 'ORB_15M_BREAKDOWN'
    setup = {
        'kind': kind,
        'side': side,
        'opening_range_high': or_high,
        'opening_range_low': or_low,
        'confirmation_close': confirmation,
    }
    return {
        'session': session,
        'candidates': [
            {
                'symbol': symbol,
                'blockers': list(blockers or []),
                'research_setups': {'LONG': setup if side == 'LONG' else None, 'SHORT': setup if side == 'SHORT' else None},
                'research_setup': setup if side == 'LONG' else None,
            },
        ],
    }


def _forecast_row(*, direction: str = 'up', last_close: float = 100.0) -> dict:
    return {
        'market': 'US_EQUITY',
        'symbol': 'AAPL',
        'direction': direction,
        'expected_move_pct': 5.0,
        'band_pct': 3.0,
        'last_close': last_close,
        'ticket_entry': last_close,
        'ticket_stop': 88.0,
        'ticket_target': 110.0,
        'stop_ref': 90.0,
        'q90_max': 105.0,
    }


@unittest.skipUnless(_upstream_ready(), 'vendor trader-exit missing')
class N974ComposeOrbLevelsTests(unittest.TestCase):
    def test_long_or_mid_matches_upstream_compute(self):
        from original import load_original

        or_high, or_low = 101.0, 99.0
        entry = 102.5
        composed = compose_orb_levels(
            side='buy',
            entry=entry,
            or_high=or_high,
            or_low=or_low,
            target_r=2.0,
            min_rr=0.5,
        )
        self.assertIsNone(composed.get('reason'))
        orig = load_original()
        sr, sp = orig.exit.parse_stop('or-mid')
        tr, tp = orig.exit.parse_target('2R')
        plan = orig.exit.compute(entry, sr, sp, tr, tp, or_high=or_high, or_low=or_low)
        self.assertAlmostEqual(float(composed['stop']), float(plan['stop']))
        self.assertAlmostEqual(float(composed['target']), float(plan['target']))

    def test_short_or_mid_uses_short_size_mirror(self):
        from original import load_original
        from short_size import short_exit_from_prices

        or_high, or_low = 101.0, 99.0
        entry = 98.0
        composed = compose_orb_levels(
            side='sell',
            entry=entry,
            or_high=or_high,
            or_low=or_low,
            target_r=2.0,
            min_rr=0.5,
        )
        self.assertIsNone(composed.get('reason'))
        orig = load_original()
        sr, sp = orig.exit.parse_stop('or-mid')
        tr, tp = orig.exit.parse_target('2R')
        long_plan = orig.exit.compute(or_high, sr, sp, tr, tp, or_high=or_high, or_low=or_low)
        mid_stop = float(long_plan['stop'])
        exp_stop, exp_target, _ = short_exit_from_prices(
            entry,
            mid_stop,
            None,
            target_r=2.0,
            min_rr=0.5,
            min_risk_pct=float(orig.exit.MIN_RISK_PCT),
        )
        self.assertAlmostEqual(float(composed['stop']), exp_stop)
        self.assertAlmostEqual(float(composed['target']), exp_target)

    def test_short_rejects_when_mid_not_above_entry(self):
        out = compose_orb_levels(
            side='sell',
            entry=100.0,
            or_high=101.0,
            or_low=99.0,
            target_r=2.0,
            min_rr=2.0,
        )
        self.assertEqual(out.get('reason'), 'NO_STRUCTURE')
        self.assertNotIn('stop', out)


class N974OrbOverlayTests(unittest.TestCase):
    def test_overlay_uses_confirmation_close_not_last_close(self):
        ny = '2026-10-27'
        day = _day_fixture(session=ny, confirmation=102.5)
        row = _forecast_row(direction='up', last_close=100.0)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            day_dir = root / 'day'
            day_dir.mkdir(parents=True)
            (day_dir / 'latest.json').write_text(json.dumps(day), encoding='utf-8')
            with patch.object(crit, '_ny_now', return_value=_orb_ny_open(ny)):
                patched = apply_orb_ticket_overlay(row, root)
        self.assertEqual(patched.get('levels_source'), 'orb_upstream')
        self.assertAlmostEqual(float(patched['ticket_entry']), 102.5)
        self.assertNotAlmostEqual(float(patched['ticket_entry']), 100.0)

    def test_wrong_session_keeps_structural_ticket(self):
        row = _forecast_row()
        day = _day_fixture(session='2020-01-01')
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'day').mkdir(parents=True)
            (root / 'day' / 'latest.json').write_text(json.dumps(day), encoding='utf-8')
            with patch.object(crit, '_ny_now', return_value=_orb_ny_open('2026-10-27')):
                patched = apply_orb_ticket_overlay(row, root)
        self.assertNotEqual(patched.get('levels_source'), 'orb_upstream')
        self.assertEqual(float(patched['ticket_stop']), 88.0)

    def test_outside_orb_window_blocker_skips_orb(self):
        ny = '2026-10-27'
        day = _day_fixture(session=ny, blockers=['OUTSIDE_ORB_WINDOW'])
        row = _forecast_row()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'day').mkdir(parents=True)
            (root / 'day' / 'latest.json').write_text(json.dumps(day), encoding='utf-8')
            with patch.object(crit, '_ny_now', return_value=_orb_ny_open(ny)):
                patched = apply_orb_ticket_overlay(row, root)
        self.assertNotEqual(patched.get('levels_source'), 'orb_upstream')


class N9914OrbTicketStrategyKeyTests(unittest.TestCase):
    """N99.14 (D3): tickets with ORB levels carry strategy_key 'orb'; others stay 'signal_copy'."""

    NOW = datetime(2026, 10, 27, 14, 0, tzinfo=timezone.utc)

    def test_auto_ticket_from_orb_overlay_is_orb(self):
        from timesfm_scan import _build_ticket_body

        ny = '2026-10-27'
        day = _day_fixture(session=ny, confirmation=102.5)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'day').mkdir(parents=True)
            (root / 'day' / 'latest.json').write_text(json.dumps(day), encoding='utf-8')
            with patch.object(crit, '_ny_now', return_value=_orb_ny_open(ny)):
                row = apply_orb_ticket_overlay(_forecast_row(), root)
        self.assertEqual(row.get('levels_source'), 'orb_upstream')
        body = _build_ticket_body(row, horizon=2, qty=1, now=self.NOW)
        self.assertEqual(body['strategy_key'], 'orb')
        self.assertEqual(body['levels_source'], 'orb_upstream')

    def test_auto_ticket_structural_stays_signal_copy(self):
        from timesfm_scan import _build_ticket_body

        row = dict(_forecast_row(), levels_source='structure_1h')
        body = _build_ticket_body(row, horizon=2, qty=1, now=self.NOW)
        self.assertEqual(body['strategy_key'], 'signal_copy')

    def test_manual_ticket_follows_levels_source(self):
        from timesfm_scan import _build_manual_ticket_body

        kwargs = dict(side='buy', entry=102.5, stop=100.0, target=107.5, qty=1,
                      signal_id='tfmm-AAPL-L-x', now=self.NOW)
        orb = _build_manual_ticket_body(_forecast_row(), levels_source='orb_upstream', **kwargs)
        structural = _build_manual_ticket_body(_forecast_row(), **kwargs)
        self.assertEqual(orb['strategy_key'], 'orb')
        self.assertEqual(structural['strategy_key'], 'signal_copy')

    def test_orb_ticket_gate_b_needs_paper_phase(self):
        from strategy_catalog import gate_b_strategy_reject

        ticket = {'strategy_key': 'orb'}
        self.assertIsNone(gate_b_strategy_reject(ticket, strategy_phase='paper_limited'))
        self.assertEqual(gate_b_strategy_reject(ticket, strategy_phase='shadow'), 'STRATEGY_PHASE_BLOCKED')


class N974CandidatesQueueTests(unittest.TestCase):
    def test_candidate_shows_orb_stop_with_queue_off(self):
        ny = '2026-10-27'
        day = _day_fixture(session=ny, or_high=101.0, or_low=99.0, confirmation=102.5)
        snap = {
            'status': 'OK',
            'horizon': 2,
            'forecasts': [_forecast_row(direction='up', last_close=100.0)],
        }
        settings = {'min_expected_move_pct': 1.0, 'max_band_pct': 20.0}
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'day').mkdir(parents=True)
            (root / 'day' / 'latest.json').write_text(json.dumps(day), encoding='utf-8')
            op.save_settings(
                root,
                {
                    'structure_detector': 'fractal',
                    'structure_pivot_bars': 24,
                    'structure_atr_k': 1.0,
                    'structure_queue_enabled': False,
                    'target_r': 2.0,
                    'min_reward_risk': 2.0,
                },
            )
            with patch.object(crit, '_ny_now', return_value=_orb_ny_open(ny)):
                row = candidates(snap, settings, dashboard_root=root)[0]
        self.assertEqual(row.get('reason'), 'STRUCTURE_QUEUE_DISABLED')
        self.assertAlmostEqual(float(row['ticket_entry']), 102.5)
        expected = compose_orb_levels(
            side='buy',
            entry=102.5,
            or_high=101.0,
            or_low=99.0,
            target_r=2.0,
            min_rr=2.0,
        )
        self.assertAlmostEqual(float(row['ticket_stop']), float(expected['stop']))

    def test_enqueue_skipped_when_queue_off_with_orb_prices(self):
        ny = '2026-10-27'
        secret = 'x' * 32
        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'SIGNAL_COPY_SECRET': secret,
            'USD_BRL_REFERENCE': '5.0',
            'DASHBOARD_ROOT': '',
        }
        day = _day_fixture(session=ny, confirmation=102.5)
        snap = {
            'status': 'OK',
            'as_of': datetime.now(timezone.utc).isoformat(),
            'horizon': 2,
            'forecasts': [_forecast_row(direction='up', last_close=100.0)],
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            env['DASHBOARD_ROOT'] = str(root)
            (root / 'day').mkdir(parents=True)
            (root / 'day' / 'latest.json').write_text(json.dumps(day), encoding='utf-8')
            save_settings(
                root,
                {
                    'signal_source_on': True,
                    'min_expected_move_pct': 1.0,
                    'max_band_pct': 20.0,
                },
            )
            op.save_settings(
                root,
                {
                    'structure_queue_enabled': False,
                    'target_r': 2.0,
                    'min_reward_risk': 2.0,
                },
            )
            intel = root / 'intelligence'
            intel.mkdir(parents=True, exist_ok=True)
            (intel / 'timesfm_forecasts_latest.json').write_text(
                json.dumps(snap),
                encoding='utf-8',
            )
            q = root / 'queue'
            q.mkdir()

            def _size(_row, *, fx, load=None):
                return 1, None

            with patch.object(crit, '_ny_now', return_value=_orb_ny_open(ny)):
                with patch.dict(os.environ, env, clear=False):
                    with patch('c2_demo_ingest.demo_ingest_blocked_reason', return_value=None):
                        result = enqueue_once(
                            root,
                            dry_run=False,
                            queue_dir=q,
                            size_fn=_size,
                        )
            self.assertEqual(result['enqueued'], 0)
            reasons = {s.get('reason') for s in result.get('skipped') or []}
            self.assertIn('STRUCTURE_QUEUE_DISABLED', reasons)


class N974NoOrLowRuleTests(unittest.TestCase):
    def test_timesfm_scan_has_no_new_or_low_ticket_rule(self):
        text = (Path(__file__).resolve().parents[1] / 'src' / 'timesfm_scan.py').read_text(
            encoding='utf-8',
        )
        self.assertNotIn('or-low', text)
        self.assertNotIn("parse_stop('or-low'", text)


if __name__ == '__main__':
    unittest.main()