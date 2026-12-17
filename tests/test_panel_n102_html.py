"""N102.9 — Central SSR: rejections, structure, USD limits, FX quote."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from panel_ops_html import render_central_page, render_strategies_page  # noqa: E402


def _triggers() -> dict:
    return {
        'control_flags': {'max_open_positions': 3, 'kill_switch_on': False},
        'market_controls': [],
    }


def _bundle_base() -> dict:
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
            'brl_cents': {
                'capital_cents': 500_000,
                'max_risk_per_trade_cents': 5_000,
                'max_daily_loss_cents': 20_000,
            },
        },
        'fx_quote': {
            'rate': '5.42',
            'as_of_utc': '2026-12-17T14:00:00+00:00',
            'status': 'ok',
            'source': 'yahoo',
        },
        'structure_params_unset': True,
        'structure_params_missing': ['structure_detector', 'structure_atr_k'],
        'native_board': {
            'missing': False,
            'opportunities': [],
            'collect_errors': [],
            'skipped': [],
            'rejections': {
                'ta_barato': {
                    'REVERSAL_UNCONFIRMED': {'count': 128, 'sample': ['AAPL', 'MSFT']},
                },
            },
            'as_of_utc': '2026-12-17T14:00:00+00:00',
            'recorded_at_utc': '2026-12-17T14:01:00+00:00',
        },
    }


class PanelN102HtmlTests(unittest.TestCase):
    def test_rejections_when_no_opportunities(self):
        html = render_central_page(_bundle_base(), _triggers())
        self.assertIn('REVERSAL_UNCONFIRMED', html)
        self.assertIn('128', html)
        self.assertIn('AAPL', html)
        self.assertIn('ta_barato', html)

    def test_rejections_hidden_when_opportunities_present(self):
        bundle = _bundle_base()
        bundle['native_board']['opportunities'] = [
            {
                'strategy_key': 'momentum',
                'symbol': 'NVDA',
                'side': 'buy',
                'entry': 1,
                'stop': 2,
                'target': 3,
            },
        ]
        html = render_central_page(bundle, _triggers())
        self.assertNotIn('REVERSAL_UNCONFIRMED', html)

    def test_structure_unset_warning_on_central_and_strategies(self):
        html_c = render_central_page(_bundle_base(), _triggers())
        html_s = render_strategies_page(_bundle_base())
        for html in (html_c, html_s):
            self.assertIn('reversão média', html.lower())
            self.assertIn('zigzag', html.lower())
            self.assertIn('pivô', html.lower())

    def test_fx_ok_shows_rate_time_and_live_label(self):
        html = render_central_page(_bundle_base(), _triggers())
        self.assertIn('5.42', html)
        self.assertIn('2026-12-17T14:00:00+00:00', html)
        self.assertIn('cotação ao vivo', html.lower())

    def test_fx_stale_warning_not_rate(self):
        bundle = _bundle_base()
        bundle['fx_quote'] = {
            'rate': None,
            'as_of_utc': '2020-01-01T00:00:00+00:00',
            'status': 'stale',
            'source': 'yahoo',
        }
        html = render_central_page(bundle, _triggers())
        self.assertNotIn('5.42', html)
        self.assertIn('velh', html.lower())

    def test_fx_explicit_reserve_label(self):
        bundle = _bundle_base()
        bundle['fx_quote'] = {
            'rate': '5.25',
            'as_of_utc': None,
            'status': 'ok',
            'source': 'explicit',
        }
        html = render_central_page(bundle, _triggers())
        self.assertIn('taxa fixa de reserva', html.lower())
        self.assertIn('5.25', html)

    def test_usd_inputs_enabled_without_fx_configured(self):
        bundle = _bundle_base()
        bundle['risk_limits_view']['fx_configured'] = False
        html = render_central_page(bundle, _triggers())
        self.assertNotIn('name="max_risk_per_trade_usd" disabled', html.replace(' ', ''))
        self.assertNotIn(
            'não podem ser gravados',
            html.lower(),
        )

    def test_brl_legacy_line_and_no_fx_suggestion(self):
        html = render_central_page(_bundle_base(), _triggers())
        self.assertIn('500000', html)
        self.assertIn('real', html.lower())
        self.assertIn('conta americana', html.lower())
        self.assertNotIn('divid', html.lower())

    def test_us_limits_unconfirmed_message(self):
        bundle = _bundle_base()
        bundle['risk_limits_view']['us_limits_status'] = 'us_limits_unconfirmed'
        bundle['risk_limits_view']['limits_currency'] = 'unconfirmed'
        bundle['risk_limits_view']['max_daily_loss_usd'] = None
        html = render_central_page(bundle, _triggers())
        self.assertIn('cinco', html.lower())
        self.assertIn('bloquead', html.lower())

    def test_us_migration_missing_message(self):
        bundle = _bundle_base()
        bundle['risk_limits_view']['us_limits_status'] = 'us_migration_missing'
        html = render_central_page(bundle, _triggers())
        self.assertIn('migration', html.lower())
        self.assertIn('colunas', html.lower())
        self.assertIn('bloquead', html.lower())

    def test_collect_errors_preserved_with_rejections(self):
        bundle = _bundle_base()
        bundle['native_board']['collect_errors'] = [
            {'strategy_key': 'momentum', 'symbol': 'X', 'reason': 'NO_BARS'},
        ]
        html = render_central_page(bundle, _triggers())
        self.assertIn('NO_BARS', html)
        self.assertIn('REVERSAL_UNCONFIRMED', html)


if __name__ == '__main__':
    unittest.main()