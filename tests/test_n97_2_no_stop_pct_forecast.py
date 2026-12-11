"""N97.2 — TimesFM forecast path ignores stop_pct; panel shows structure reasons."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from timesfm_scan import candidates, timesfm_structure_block_reason


class N972ForecastBlockReasonTests(unittest.TestCase):
    def test_stop_pct_does_not_change_block_reason(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'operation_settings.json').write_text(
                json.dumps({'stop_pct': 1.25, 'target_r': 2.0, 'min_reward_risk': 2.0}),
                encoding='utf-8',
            )
            self.assertEqual(timesfm_structure_block_reason(root), 'STRUCTURE_PARAMS_UNSET')

    def test_candidates_ignore_timesfm_settings_stop_pct(self):
        snap = {
            'forecasts': [
                {
                    'market': 'US_EQUITY',
                    'symbol': 'AAPL',
                    'direction': 'up',
                    'expected_move_pct': 4.0,
                    'band_pct': 3.0,
                    'last_close': 100.0,
                }
            ]
        }
        settings = {'min_expected_move_pct': 2.0, 'max_band_pct': 10.0, 'stop_pct': 1.3}
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'operation_settings.json').write_text(
                json.dumps({'stop_pct': 1.3}),
                encoding='utf-8',
            )
            row = candidates(snap, settings, dashboard_root=root)[0]
            self.assertFalse(row['eligible'])
            self.assertEqual(row['reason'], 'STRUCTURE_PARAMS_UNSET')
            self.assertIsNone(row.get('ticket_stop'))

    def test_size_with_upstream_uses_row_ticket_levels(self):
        from timesfm_scan import size_with_upstream

        row = {
            'symbol': 'AAPL',
            'market': 'US_EQUITY',
            'direction': 'up',
            'expected_move_pct': 5.0,
            'band_pct': 2.0,
            'last_close': 100.0,
            'ticket_stop': 98.0,
            'ticket_target': 104.0,
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'operation_settings.json').write_text(
                json.dumps({'stop_pct': 1.0, 'target_r': 2.0, 'risk_pct': 1.0}),
                encoding='utf-8',
            )
            _qty, err = size_with_upstream(row, fx=5.0, dashboard_root=root)
        self.assertNotEqual(err, 'STRUCTURE_PARAMS_UNSET')


if __name__ == '__main__':
    unittest.main()