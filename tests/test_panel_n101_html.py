"""N101.13 — Central SSR shows USD limits, readiness, native board, funnel."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from panel_ops_html import render_central_page, render_login_page  # noqa: E402


def _triggers(*, max_open: int = 3) -> dict:
    return {
        'control_flags': {'max_open_positions': max_open, 'kill_switch_on': False},
        'market_controls': [],
    }


def _bundle_full() -> dict:
    return {
        'signals': [],
        'timesfm_auto_queue': 'off_minimum_empty',
        'paper_audit_timestamp_utc': '2026-12-15T17:40:00+00:00',
        'last_tradingview_received_at': '2026-12-15T16:00:00+00:00',
        'paper_readiness': {
            'account_shorting_enabled': False,
            'live_trading_enabled': 'off',
        },
        'risk_limits_view': {
            'fx_configured': True,
            'capital_usd': '5000',
            'capital_source': 'broker_equity',
            'max_loss_per_trade_usd': '10',
            'max_daily_loss_usd': '40',
            'max_weekly_loss_usd': '100',
            'max_aggregate_risk_usd': '40',
            'prodigy_risk_usd': '4',
            'max_open_positions': 3,
        },
        'timesfm': {
            'operation': {'risk_pct': 2.0},
        },
        'native_board': {
            'missing': False,
            'opportunities': [
                {
                    'strategy_key': 'momentum',
                    'symbol': 'AAPL',
                    'side': 'buy',
                    'entry': 105.0,
                    'stop': 98.0,
                    'target': 115.5,
                },
            ],
            'collect_errors': [{'strategy_key': 'ta_barato', 'symbol': 'MSFT', 'reason': 'FX_MISSING'}],
            'skipped': [{'symbol': 'AMD', 'reason': 'ALREADY_QUEUED'}],
            'as_of_utc': '2026-12-15T17:55:00+00:00',
            'recorded_at_utc': '2026-12-15T17:56:00+00:00',
        },
        'validation_funnel': [
            {
                'kind': 'native',
                'strategy_key': 'momentum',
                'symbol': 'AAPL',
                'side': 'buy',
                'signal_id': 'nat-1',
                'suggested': {'entry': 105.0, 'stop': 98.0, 'target': 115.5},
                'decided': {'status': 'BLOCKED', 'reject_code': 'DAILY_LOSS', 'reasons': 'daily cap'},
                'broker_order_id': '',
                'fill_status': 'queued_intent',
                'result_pnl_usd': '',
            },
        ],
        'platform_health': {
            'overall': 'degraded',
            'generated_at': '2026-12-15T18:00:00+00:00',
            'components': [
                {'id': 'webhook', 'status': 'skipped', 'detail': 'WEBHOOK_HEALTH_URL unset'},
            ],
        },
    }


class PanelN101HtmlTests(unittest.TestCase):
    def test_login_drops_prototype_password_hint(self):
        html = render_login_page()
        self.assertNotIn('qualquer senha', html.lower())
        self.assertNotIn('Protótipo:', html)

    def test_central_usd_form_fields_and_patch_script(self):
        html = render_central_page(_bundle_full(), _triggers())
        for name in (
            'capital_usd_fallback',
            'max_risk_per_trade_usd',
            'max_daily_loss_usd',
            'max_weekly_loss_usd',
            'max_aggregate_risk_usd',
            'prodigy_risk_usd',
            'max_open_positions',
        ):
            with self.subTest(field=name):
                self.assertIn(f'name="{name}"', html)
        self.assertIn("method:'PATCH'", html.replace(' ', ''))
        self.assertIn("fetch('/api/triggers'", html)

    def test_central_fx_missing_still_enables_usd_inputs(self):
        bundle = _bundle_full()
        bundle['risk_limits_view'] = {
            'fx_configured': False,
            'us_limits_status': 'us_limits_unconfirmed',
            'limits_currency': 'unconfirmed',
            'capital_usd': None,
            'capital_source': 'unconfirmed',
            'max_loss_per_trade_usd': None,
            'max_daily_loss_usd': None,
            'max_weekly_loss_usd': None,
            'max_aggregate_risk_usd': None,
            'prodigy_risk_usd': None,
            'max_open_positions': 3,
        }
        html = render_central_page(bundle, _triggers())
        self.assertNotIn('name="max_risk_per_trade_usd" disabled', html.replace(' ', ''))
        self.assertIn('cinco', html.lower())
        self.assertIn('name="max_open_positions"', html)

    def test_central_broker_equity_readonly_and_risk_pct_note(self):
        html = render_central_page(_bundle_full(), _triggers())
        self.assertIn('patrimônio em uso', html.lower())
        self.assertIn('5000', html)
        self.assertIn('2.0', html)
        self.assertIn('não define o teto', html.lower())

    def test_central_timesfm_minimum_empty_notice(self):
        html = render_central_page(_bundle_full(), _triggers())
        self.assertIn('mínimo está vazio', html.lower())
        self.assertIn('fila automática', html.lower())

    def test_central_audit_timestamp_and_us_sale(self):
        html = render_central_page(_bundle_full(), _triggers())
        self.assertIn('2026-12-15T17:40:00+00:00', html)
        self.assertIn('Venda US', html)

    def test_central_native_table_and_errors(self):
        html = render_central_page(_bundle_full(), _triggers())
        self.assertIn('momentum', html)
        self.assertIn('AAPL', html)
        self.assertIn('FX_MISSING', html)
        self.assertIn('ALREADY_QUEUED', html)

    def test_central_native_missing_file_explicit(self):
        bundle = _bundle_full()
        bundle['native_board'] = {
            'missing': True,
            'opportunities': [],
            'collect_errors': [],
            'skipped': [],
            'as_of_utc': None,
            'recorded_at_utc': None,
        }
        html = render_central_page(bundle, _triggers())
        self.assertIn('arquivo não encontrado', html.lower())

    def test_central_funnel_reject_and_queued_not_sent(self):
        html = render_central_page(_bundle_full(), _triggers())
        self.assertIn('DAILY_LOSS', html)
        self.assertIn('enfileirada', html.lower())
        self.assertNotIn('preenchida', html.lower())

    def test_central_webhook_and_last_tradingview(self):
        html = render_central_page(_bundle_full(), _triggers())
        self.assertIn('webhook', html.lower())
        self.assertIn('2026-12-15T16:00:00+00:00', html)

    def test_html_escape_injected_values(self):
        bundle = _bundle_full()
        bundle['native_board']['opportunities'][0]['symbol'] = '<img onerror=alert(1)>'
        html = render_central_page(bundle, _triggers())
        self.assertNotIn('<img onerror', html)
        self.assertIn('&lt;img', html)


if __name__ == '__main__':
    unittest.main()