"""N99.15 / D2 — structural queue enqueues when both panel switches are on; no broker POST."""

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
from timesfm_scan import DEFAULT_SETTINGS as TIMESFM_DEFAULTS, compose_structural_levels, enqueue_once, save_settings

SECRET = 'x' * 32
ZIGZAG_M = 2.0
ATR_K = 1.0


def _upstream_ready() -> bool:
    upstream = Path(
        os.environ.get('UPSTREAM_DIR', '/home/igor/cursor/trading-lab/vendor/day-trader-skill'),
    )
    return (upstream / 'trader-exit' / 'exit.py').is_file()


def _triangle_bars(n: int = 60, lo: float = 100.0, hi: float = 110.0) -> list[dict[str, float]]:
    bars: list[dict[str, float]] = []
    step = (hi - lo) / 5.0
    price = lo
    direction = 1
    for _ in range(n):
        price += direction * step
        if price >= hi:
            price, direction = hi, -1
        elif price <= lo:
            price, direction = lo, 1
        bars.append({'h': price + 0.5, 'l': price - 0.5, 'c': price})
    return bars


def _structural_forecast_row(bars: list[dict[str, float]]) -> dict:
    entry = 105.0
    composed = compose_structural_levels(
        bars,
        side='buy',
        entry=entry,
        detector='zigzag',
        pivot_bars=None,
        zigzag_m=ZIGZAG_M,
        structure_atr_k=ATR_K,
        target_r=2.0,
        min_rr=0.5,
    )
    if composed.get('reason'):
        raise RuntimeError(composed['reason'])
    return {
        'market': 'US_EQUITY',
        'symbol': 'AAPL',
        'direction': 'up',
        'expected_move_pct': 5.0,
        'band_pct': 3.0,
        'last_close': entry,
        'ticket_entry': entry,
        'ticket_stop': composed['stop'],
        'ticket_target': composed['target'],
        'reward_risk': composed.get('reward_risk'),
        'levels_source': 'structure_1h',
    }


@unittest.skipUnless(_upstream_ready(), 'vendor trader-exit missing')
class N9915StructureQueueReadyTests(unittest.TestCase):
    def test_product_defaults_keep_switches_off(self):
        self.assertFalse(op.DEFAULT_SETTINGS['structure_queue_enabled'])
        self.assertFalse(TIMESFM_DEFAULTS['signal_source_on'])

    def test_enqueue_structural_ticket_without_broker(self):
        bars = _triangle_bars()

        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'SIGNAL_COPY_SECRET': SECRET,
            'USD_BRL_REFERENCE': '5.0',
            'DASHBOARD_ROOT': '',
        }
        snap = {
            'status': 'OK',
            'as_of': datetime.now(timezone.utc).isoformat(),
            'horizon': 2,
            'forecasts': [_structural_forecast_row(bars)],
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
            op.save_settings(
                root,
                {
                    'structure_queue_enabled': True,
                    'structure_detector': 'zigzag',
                    'structure_zigzag_m': ZIGZAG_M,
                    'structure_atr_k': ATR_K,
                    'target_r': 2.0,
                    'min_reward_risk': 0.5,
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

            def _bars(_market, _symbol, **_kw):
                return bars, None

            patches = [
                patch.dict(
                    os.environ,
                    {k: v for k, v in env.items()
                     if k not in ('PAPER_SIGNAL_AUTO_ENABLED', 'PAPER_EXECUTION_ENABLED')},
                    clear=False,
                ),
                patch('c2_demo_ingest.demo_ingest_blocked_reason', return_value=None),
                patch('timesfm_series.bars_for', side_effect=_bars),
            ]
            for p in patches:
                p.start()
            try:
                result = enqueue_once(
                    root,
                    dry_run=False,
                    queue_dir=q,
                    size_fn=_size,
                )
            finally:
                for p in patches:
                    p.stop()

            self.assertEqual(result['enqueued'], 1)
            self.assertEqual(result['orders_sent'], 0)
            self.assertFalse(result.get('execution_authorized'))
            pending = list(q.glob('*.json'))
            self.assertEqual(len(pending), 1)
            ticket = json.loads(pending[0].read_text(encoding='utf-8'))
            self.assertIn(ticket.get('levels_source'), ('structure_1h', 'structure_target'))


if __name__ == '__main__':
    unittest.main()