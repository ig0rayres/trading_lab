"""N97.3 — compose_structural_levels, scan bars_for once, operation structure keys."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import operation_params as op
from timesfm_scan import (
    candidates,
    compose_structural_levels,
    enqueue_manual_ticket,
    enqueue_once,
    scan,
    save_settings,
)


def _upstream_ready() -> bool:
    upstream = Path(
        os.environ.get(
            'UPSTREAM_DIR',
            '/home/igor/cursor/trading-lab/vendor/day-trader-skill',
        ),
    )
    return (upstream / 'trader-exit' / 'exit.py').is_file()


def _bar(h: float, low: float, c: float) -> dict[str, float]:
    return {'h': h, 'l': low, 'c': c}


def _swing_fixture_bars() -> list[dict[str, float]]:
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


PIVOT_FIXTURE = 2
ATR_K_FIXTURE = 1.0


@unittest.skipUnless(_upstream_ready(), 'vendor trader-exit missing')
class N973ComposeStructuralLevelsTests(unittest.TestCase):
    def test_missing_pivot_not_defaulted_to_24(self):
        out = compose_structural_levels(
            _swing_fixture_bars(),
            side='buy',
            entry=105.0,
            detector='fractal',
            pivot_bars=None,
            structure_atr_k=ATR_K_FIXTURE,
            target_r=2.0,
            min_rr=2.0,
        )
        self.assertEqual(out.get('reason'), 'STRUCTURE_PARAMS_UNSET')
        self.assertNotIn('stop', out)

    def test_missing_k_returns_atr_k_unset(self):
        out = compose_structural_levels(
            _swing_fixture_bars(),
            side='buy',
            entry=105.0,
            detector='fractal',
            pivot_bars=PIVOT_FIXTURE,
            structure_atr_k=None,
            target_r=2.0,
            min_rr=2.0,
        )
        self.assertEqual(out.get('reason'), 'STRUCTURE_ATR_K_UNSET')

    def test_long_stop_matches_upstream_compute_on_buffered_stop(self):
        from original import load_original

        bars = _swing_fixture_bars()
        entry = 105.0
        composed = compose_structural_levels(
            bars,
            side='buy',
            entry=entry,
            detector='fractal',
            pivot_bars=PIVOT_FIXTURE,
            structure_atr_k=ATR_K_FIXTURE,
            target_r=2.0,
            min_rr=0.5,
        )
        self.assertIsNone(composed.get('reason'))
        orig = load_original()
        sr, sp = orig.exit.parse_stop(f"price:{composed['stop']}")
        tr, tp = orig.exit.parse_target(f"price:{composed['target']}")
        plan = orig.exit.compute(entry, sr, sp, tr, tp)
        self.assertAlmostEqual(float(composed['stop']), float(plan['stop']))
        self.assertAlmostEqual(float(composed['target']), float(plan['target']))

    def test_short_structural_target_rejects_low_rr_without_moving_tp(self):
        bars = _swing_fixture_bars()
        entry = 140.0
        from original import load_original
        from structural_levels import structure_levels

        orig = load_original()
        atr_bars = [{'h': b['h'], 'l': b['l'], 'c': b['c']} for b in bars]
        atr_val, _ = orig.exit.atr_of(atr_bars, orig.exit.ATR_BARS)
        raw = structure_levels(
            bars,
            side='short',
            entry=entry,
            pivot_bars=PIVOT_FIXTURE,
            atr_k=ATR_K_FIXTURE,
            atr=float(atr_val),
        )
        self.assertIsNone(raw.reason)
        self.assertIsNotNone(raw.target)
        out = compose_structural_levels(
            bars,
            side='sell',
            entry=entry,
            detector='fractal',
            pivot_bars=PIVOT_FIXTURE,
            structure_atr_k=ATR_K_FIXTURE,
            target_r=2.0,
            min_rr=2.0,
        )
        self.assertEqual(out.get('reason'), 'REWARD_RISK_BELOW_MIN')
        self.assertNotIn('target', out)
        from short_size import short_exit_from_prices

        stop_px, target_px, _rr = short_exit_from_prices(
            entry,
            float(raw.stop),
            float(raw.target),
            target_r=2.0,
            min_rr=2.0,
            min_risk_pct=float(orig.exit.MIN_RISK_PCT),
        )
        self.assertEqual(target_px, float(raw.target))

    def test_stop_inside_forecast_band_rejected(self):
        bars = _swing_fixture_bars()
        plain = compose_structural_levels(
            bars,
            side='buy',
            entry=105.0,
            detector='fractal',
            pivot_bars=PIVOT_FIXTURE,
            structure_atr_k=ATR_K_FIXTURE,
            target_r=2.0,
            min_rr=0.5,
        )
        self.assertNotIn('reason', plain)
        from structural_levels import stop_inside_forecast_band  # noqa: PLC0415

        stop_px = float(plain['stop'])
        out = compose_structural_levels(
            bars,
            side='buy',
            entry=105.0,
            detector='fractal',
            pivot_bars=PIVOT_FIXTURE,
            structure_atr_k=ATR_K_FIXTURE,
            stop_ref=stop_px - 1.0,
            q90_max=stop_px + 1.0,
            target_r=2.0,
            min_rr=0.5,
        )
        self.assertTrue(
            stop_inside_forecast_band(stop_px, stop_ref=stop_px - 1.0, q90_max=stop_px + 1.0),
        )
        self.assertEqual(out.get('reason'), 'STOP_IN_MODEL_BAND')


class N973OperationSettingsTests(unittest.TestCase):
    def test_save_structure_pivot_24(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            saved = op.save_settings(
                root,
                {'structure_pivot_bars': 24, 'target_r': 2.0, 'min_reward_risk': 2.0},
            )
            self.assertEqual(saved['structure_pivot_bars'], 24)

    def test_post_without_stop_pct_preserves_stop_pct(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'operation_settings.json').write_text(
                json.dumps(
                    {
                        'stop_pct': 1.25,
                        'target_r': 2.0,
                        'min_reward_risk': 2.0,
                        'risk_pct': None,
                    },
                ),
                encoding='utf-8',
            )
            saved = op.save_settings(
                root,
                {'structure_pivot_bars': 24, 'target_r': 2.0, 'min_reward_risk': 2.0},
            )
            self.assertEqual(saved.get('stop_pct'), 1.25)

    def test_unknown_structure_field_still_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError) as ctx:
                op.save_settings(Path(d), {'structure_extra': 1})
            self.assertEqual(str(ctx.exception), 'UNKNOWN_FIELD')


class N973ScanBarsOnceTests(unittest.TestCase):
    def test_scan_calls_bars_for_once_not_closes_for(self):
        bars_calls: list[str] = []

        def _bars(market, symbol, **_kw):
            bars_calls.append(symbol)
            return [_bar(11.0, 9.0, 10.0), _bar(12.0, 10.0, 11.0)], None

        def _fake(series, *, horizon, checkpoint):
            return [{'point': [14.0], 'q10': [9.0], 'q90': [15.0]} for _ in series]

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with patch('timesfm_scan.universe') as uni:
                uni.return_value = [{'market': 'US_EQUITY', 'symbol': 'AAPL'}]
                with patch('timesfm_scan.closes_for') as closes_for_mock:
                    closes_for_mock.side_effect = AssertionError('closes_for must not run')
                    snap = scan(
                        root,
                        checkpoint='stub',
                        horizon=1,
                        forecaster=_fake,
                        bars_fn=_bars,
                    )
            self.assertEqual(snap['status'], 'OK')
            self.assertEqual(bars_calls, ['AAPL'])
            row = snap['forecasts'][0]
            self.assertAlmostEqual(float(row['last_close']), 11.0)


class N973QueueSwitchTests(unittest.TestCase):
    def _snapshot(self) -> dict:
        return {
            'status': 'OK',
            'as_of': datetime.now(timezone.utc).isoformat(),
            'horizon': 2,
            'forecasts': [
                {
                    'market': 'US_EQUITY',
                    'symbol': 'AAPL',
                    'direction': 'up',
                    'expected_move_pct': 5.0,
                    'band_pct': 3.0,
                    'last_close': 100.0,
                    'ticket_entry': 100.0,
                    'ticket_stop': 88.0,
                    'ticket_target': 110.0,
                    'stop_ref': 90.0,
                    'q90_max': 105.0,
                }
            ],
        }

    def test_queue_disabled_shows_ticket_but_not_eligible(self):
        snap = self._snapshot()
        settings = {'min_expected_move_pct': 1.0, 'max_band_pct': 20.0}
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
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
            row = candidates(snap, settings, dashboard_root=root)[0]
            self.assertFalse(row['eligible'])
            self.assertEqual(row['reason'], 'STRUCTURE_QUEUE_DISABLED')
            self.assertEqual(row.get('ticket_stop'), 88.0)

    def test_enqueue_skipped_when_queue_switch_off(self):
        secret = 'x' * 32
        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'SIGNAL_COPY_SECRET': secret,
            'USD_BRL_REFERENCE': '5.0',
            'DASHBOARD_ROOT': '',
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            env['DASHBOARD_ROOT'] = str(root)
            save_settings(
                root,
                {
                    'signal_source_on': True,
                    'min_expected_move_pct': 1.0,
                    'max_band_pct': 20.0,
                },
            )
            intel = root / 'intelligence'
            intel.mkdir(parents=True, exist_ok=True)
            (intel / 'timesfm_forecasts_latest.json').write_text(
                json.dumps(self._snapshot()),
                encoding='utf-8',
            )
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
            q = root / 'queue'
            q.mkdir()

            def _size(_row, *, fx, load=None):
                return 1, None

            with patch.dict(os.environ, env, clear=False):
                with patch('c2_demo_ingest.demo_ingest_blocked_reason', return_value=None):
                    result = enqueue_once(
                        root,
                        dry_run=False,
                        queue_dir=q,
                        size_fn=_size,
                    )
            self.assertEqual(result['enqueued'], 0)
            self.assertEqual(result['orders_sent'], 0)
            reasons = {s.get('reason') for s in result.get('skipped') or []}
            self.assertIn('STRUCTURE_QUEUE_DISABLED', reasons)


if __name__ == '__main__':
    unittest.main()