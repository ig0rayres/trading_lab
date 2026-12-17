"""N103.4 — native rejections factors + Tá Barato operation cuts form."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from operation_params import load_settings, save_settings  # noqa: E402
from panel_ops_html import (  # noqa: E402
    _TIMESFM_SETTINGS_SCRIPT,
    render_analise_google_page,
    render_central_page,
)


def _triggers() -> dict:
    return {
        'control_flags': {'max_open_positions': 3, 'kill_switch_on': False},
        'market_controls': [],
    }


def _central_bundle(*, rejections: dict | None = None) -> dict:
    return {
        'signals': [],
        'strategy_catalog': {'strategies': [], 'status': 'LEDGER_UNAVAILABLE'},
        'paper_readiness': {'live_trading_enabled': 'off'},
        'risk_limits_view': {
            'fx_configured': False,
            'limits_currency': 'USD',
            'us_limits_status': 'ok',
            'capital_usd': '5000',
            'capital_source': 'broker_equity',
            'max_loss_per_trade_usd': '10',
            'max_daily_loss_usd': '40',
            'max_weekly_loss_usd': '100',
            'max_aggregate_risk_usd': '40',
            'prodigy_risk_usd': '4',
            'max_open_positions': 3,
        },
        'fx_quote': {'rate': None, 'as_of_utc': None, 'status': 'stale', 'source': 'yahoo'},
        'native_board': {
            'missing': False,
            'opportunities': [],
            'collect_errors': [],
            'skipped': [],
            'rejections': rejections or {},
            'as_of_utc': '2026-12-17T14:00:00+00:00',
            'recorded_at_utc': '2026-12-17T14:01:00+00:00',
        },
    }


def _timesfm_bundle(operation: dict | None = None) -> dict:
    return {
        'timesfm': {
            'scan': None,
            'settings': {},
            'candidates': [],
            'operation': operation
            or {
                'target_r': 2.0,
                'min_reward_risk': 2.0,
                'risk_pct': None,
                'structure_detector': None,
                'structure_pivot_bars': None,
                'structure_zigzag_m': None,
                'structure_atr_k': None,
                'structure_queue_enabled': False,
            },
        },
    }


class PanelN103HtmlTests(unittest.TestCase):
    def test_rejection_shows_pe_value_and_history_reason_pt(self):
        rejections = {
            'ta_barato': {
                'TB_HISTORY_INSUFFICIENT': {
                    'count': 3,
                    'sample': [
                        {
                            'symbol': 'AAPL',
                            'factors': {
                                'pe': {'value': 12.5},
                                'history_pe': {'reason': 'TB_HISTORY_INSUFFICIENT'},
                            },
                        },
                    ],
                },
            },
        }
        html = render_central_page(_central_bundle(rejections=rejections), _triggers())
        self.assertIn('história própria curta', html.lower())
        self.assertIn('12.5', html)
        self.assertIn('P/L', html)
        self.assertIn('AAPL', html)
        self.assertNotIn('TB_HISTORY_INSUFFICIENT', html)

    def test_rejection_tb_long_only_pt(self):
        rejections = {
            'ta_barato': {
                'TB_LONG_ONLY': {'count': 1, 'sample': [{'symbol': 'MSFT', 'factors': {}}]},
            },
        }
        html = render_central_page(_central_bundle(rejections=rejections), _triggers())
        self.assertIn('só compra', html.lower())

    def test_rejection_legacy_symbol_strings(self):
        rejections = {
            'ta_barato': {
                'NO_SIGNAL': {'count': 2, 'sample': ['AAA', 'BBB']},
            },
        }
        html = render_central_page(_central_bundle(rejections=rejections), _triggers())
        self.assertIn('AAA', html)
        self.assertIn('BBB', html)

    def test_operation_form_tb_fieldset_and_saved_values(self):
        operation = {
            'target_r': 2.0,
            'min_reward_risk': 2.0,
            'risk_pct': None,
            'structure_detector': 'fractal',
            'structure_pivot_bars': 3,
            'structure_zigzag_m': None,
            'structure_atr_k': 1.5,
            'structure_queue_enabled': False,
            'tb_pe_max': 18.0,
            'tb_history_window': '5y',
            'tb_history_stat': 'mean',
            'tb_history_min_points': 4,
        }
        html = render_analise_google_page(_timesfm_bundle(operation=operation))
        self.assertIn('Tá Barato — fundamentos', html)
        self.assertIn('name="tb_pe_max"', html)
        self.assertIn('value="18.0"', html)
        self.assertIn('name="tb_history_window"', html)
        self.assertIn('value="5y"', html)
        self.assertIn('em fração (1 = 100%)', html)
        self.assertIn('name="tb_history_stat"', html)
        self.assertIn('média', html)
        self.assertIn('mediana', html)
        self.assertIn('tb_pe_max', _TIMESFM_SETTINGS_SCRIPT)

    def test_save_operation_partial_payload_preserves_tb_keys(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            save_settings(
                root,
                {
                    'target_r': 2.0,
                    'min_reward_risk': 2.0,
                    'tb_pe_max': 15.0,
                    'tb_pb_max': 2.5,
                    'structure_detector': 'zigzag',
                    'structure_atr_k': 1.0,
                    'structure_zigzag_m': 2.0,
                },
            )
            partial = {
                'target_r': 2.5,
                'min_reward_risk': 2.0,
                'risk_pct': None,
                'structure_detector': 'fractal',
                'structure_pivot_bars': 4,
                'structure_zigzag_m': None,
                'structure_atr_k': 1.2,
                'structure_queue_enabled': True,
            }
            saved = save_settings(root, partial)
            self.assertEqual(saved['tb_pe_max'], 15.0)
            self.assertEqual(saved['tb_pb_max'], 2.5)
            self.assertEqual(saved['structure_detector'], 'fractal')
            self.assertEqual(saved['structure_pivot_bars'], 4)
            reloaded = load_settings(root, persist_timesfm_copy=False)
            self.assertEqual(reloaded['tb_pe_max'], 15.0)


if __name__ == '__main__':
    unittest.main()