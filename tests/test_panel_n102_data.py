"""N102.8 — panel bundle: rejections, structure params, USD limits, fx quote (offline)."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from panel_ops_data import (  # noqa: E402
    build_panel_bundle,
    build_panel_fx_quote,
    build_risk_limits_view,
    build_structure_params_view,
    load_native_board,
)

PROD_FLAGS_BRL_ONLY = {
    'capital_cents': 500_000,
    'max_risk_per_trade_cents': 5_000,
    'max_daily_loss_cents': 20_000,
    'max_weekly_loss_cents': 50_000,
    'max_aggregate_risk_cents': 20_000,
    'max_open_positions': 3,
    'prodigy_risk_cents': 2_000,
}

PROD_FLAGS_US_CONFIRMED = {
    **PROD_FLAGS_BRL_ONLY,
    'us_max_risk_per_trade_cents': 500,
    'us_max_daily_loss_cents': 4000,
    'us_max_weekly_loss_cents': 10_000,
    'us_max_aggregate_risk_cents': 2000,
    'us_prodigy_risk_cents': 200,
}


def _stale_quote_fetch(*, opener=None, now_seconds=None, env=None):
    return {
        'status': 'FX_STALE',
        'rate': 5.5,
        'as_of_utc': '2020-01-01T00:00:00+00:00',
        'source': 'yahoo',
        'symbol': 'USDBRL=X',
    }


class PanelN102DataTests(unittest.TestCase):
    def test_native_board_copies_rejections_passthrough(self):
        rejections = {
            'ta_barato': {
                'REVERSAL_UNCONFIRMED': {'count': 128, 'sample': ['AAPL', 'MSFT']},
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'native_strategy_opportunities.json').write_text(
                json.dumps(
                    {
                        'as_of_utc': '2026-12-17T14:00:00+00:00',
                        'opportunities': [],
                        'collect_errors': [],
                        'rejections': rejections,
                    },
                ),
                encoding='utf-8',
            )
            board = load_native_board(root)
            self.assertEqual(board['rejections'], rejections)
            self.assertEqual(
                board['rejections']['ta_barato']['REVERSAL_UNCONFIRMED']['count'],
                128,
            )

    def test_structure_params_view_lists_missing_fields(self):
        settings = {
            'structure_detector': None,
            'structure_pivot_bars': 3,
            'structure_zigzag_m': None,
            'structure_atr_k': None,
        }
        view = build_structure_params_view(settings)
        self.assertTrue(view['structure_params_unset'])
        self.assertEqual(
            set(view['structure_params_missing']),
            {'structure_detector', 'structure_zigzag_m', 'structure_atr_k'},
        )

    def test_structure_params_view_all_set(self):
        settings = {
            'structure_detector': 'fractal',
            'structure_pivot_bars': 3,
            'structure_zigzag_m': 1.5,
            'structure_atr_k': 2.0,
        }
        view = build_structure_params_view(settings)
        self.assertFalse(view['structure_params_unset'])
        self.assertEqual(view['structure_params_missing'], [])

    def test_risk_limits_us_native_not_brl_over_fx(self):
        audit = {'account_equity_usd': '5000'}
        env = {'USD_BRL_REFERENCE': '9'}
        view = build_risk_limits_view(PROD_FLAGS_BRL_ONLY, audit, env)
        self.assertEqual(view['limits_currency'], 'unconfirmed')
        self.assertIsNone(view['max_daily_loss_usd'])
        self.assertEqual(view['capital_source'], 'broker_equity')
        self.assertEqual(view['capital_usd'], '5000')

    def test_risk_limits_confirmed_us_cents(self):
        audit = {'account_equity_usd': '5000'}
        view = build_risk_limits_view(PROD_FLAGS_US_CONFIRMED, audit, {})
        self.assertEqual(view['limits_currency'], 'USD')
        self.assertEqual(view['us_limits_status'], 'ok')
        self.assertEqual(view['max_daily_loss_usd'], '40')
        self.assertEqual(view['max_loss_per_trade_usd'], '5')

    def test_fx_quote_explicit_ok_when_live_fails(self):
        def _fail_fetch(**_kwargs):
            return {'status': 'FX_MISSING', 'source': 'yahoo'}

        quote = build_panel_fx_quote(
            {'USD_BRL_REFERENCE': '5.25', 'LIVE_TRADING_ENABLED': 'false'},
            fetch_usd_brl_quote=_fail_fetch,
        )
        self.assertEqual(quote['status'], 'ok')
        self.assertEqual(quote['source'], 'explicit')
        self.assertEqual(quote['rate'], '5.25')

    def test_fx_quote_live_ok_when_env_set(self):
        def _ok_fetch(**_kwargs):
            return {
                'status': 'ok',
                'rate': 6.0,
                'as_of_utc': '2026-12-17T12:00:00+00:00',
                'source': 'yahoo',
            }

        quote = build_panel_fx_quote(
            {'USD_BRL_REFERENCE': '5.25', 'LIVE_TRADING_ENABLED': 'false'},
            fetch_usd_brl_quote=_ok_fetch,
        )
        self.assertEqual(quote['status'], 'ok')
        self.assertEqual(quote['source'], 'yahoo')
        self.assertEqual(quote['rate'], 6.0)

    def test_fx_quote_stale_fetch_does_not_expose_rate(self):
        quote = build_panel_fx_quote(
            {'LIVE_TRADING_ENABLED': 'false'},
            fetch_usd_brl_quote=_stale_quote_fetch,
        )
        self.assertEqual(quote['status'], 'stale')
        self.assertIsNone(quote['rate'])
        self.assertEqual(quote['source'], 'yahoo')

    def test_build_panel_bundle_n102_keys_without_network(self):
        rejections = {
            'mean_reversion': {'NO_SIGNAL': {'count': 10, 'sample': ['XYZ']}},
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'native_strategy_opportunities.json').write_text(
                json.dumps(
                    {
                        'as_of_utc': '2026-12-17T14:00:00+00:00',
                        'opportunities': [],
                        'rejections': rejections,
                    },
                ),
                encoding='utf-8',
            )
            (intel / 'timesfm_settings.json').write_text(
                json.dumps({'min_criteria': None}),
                encoding='utf-8',
            )
            env = {'LIVE_TRADING_ENABLED': 'false'}
            with patch.dict(os.environ, env, clear=False):
                bundle = build_panel_bundle(
                    root,
                    conn_factory=None,
                    fetch_usd_brl_quote=_stale_quote_fetch,
                )
            self.assertIn('structure_params_unset', bundle)
            self.assertTrue(bundle['structure_params_unset'])
            self.assertIn('structure_params_missing', bundle)
            self.assertGreater(len(bundle['structure_params_missing']), 0)
            self.assertEqual(bundle['native_board']['rejections'], rejections)
            self.assertIn('fx_quote', bundle)
            self.assertEqual(bundle['fx_quote']['status'], 'stale')
            limits = bundle['risk_limits_view']
            self.assertIn('limits_currency', limits)
            self.assertEqual(limits['limits_currency'], 'unconfirmed')
            self.assertNotIn('operation_settings.json', [p.name for p in intel.iterdir()])


if __name__ == '__main__':
    unittest.main()