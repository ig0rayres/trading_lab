"""N98.8 — gateway separates invalid side from unsupported asset.

Before: one code ONLY_LONG_US_EQUITY_PAPER_SUPPORTED for both cases (F-034).
After: INVALID_SIDE for a side other than buy/sell; UNSUPPORTED_ASSET for a non-US-equity asset.
Sell on US equity passes the ticket gate; shorting is still enforced by account_gate.
"""

import sys
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from paper_gateway import account_gate, ticket_gate
from n102_fixtures import apply_n102_fixtures, control_flags

NOW = datetime(2026, 10, 28, 17, 0, tzinfo=timezone.utc)
OLD_CODE = 'ONLY_LONG_US_EQUITY_PAPER_SUPPORTED'

# Operation-bracket path: no event_id, no news_first, has entry/stop/target/quantity.
BRACKET = {
    'symbol': 'AAPL',
    'side': 'buy',
    'asset_class': 'us_equity',
    'entry': '100',
    'stop': '98',
    'target': '104',
    'quantity': 2,
}

# News-first path (sell on US equity is a valid shape here).
NEWS = {
    'symbol': 'AAPL',
    'side': 'buy',
    'asset_class': 'us_equity',
    'event_id': 'sec-123',
    'primary_source_url': 'https://www.sec.gov/a',
    'event_verified_at_utc': '2026-10-28T16:00:00+00:00',
    'price_observed_at_utc': '2026-10-28T16:59:45+00:00',
    'entry': '100',
    'stop': '98',
    'target': '104',
    'quantity': 2,
    'event_verified': True,
    'reaction_confirmed': True,
    'news_first': True,
}


class N988GatewayReasonTests(unittest.TestCase):
    def setUp(self):
        apply_n102_fixtures(self)

    def test_crypto_gives_unsupported_asset_not_old_code(self):
        reasons = ticket_gate({**NEWS, 'asset_class': 'crypto'}, Decimal(5), NOW)
        self.assertIn('UNSUPPORTED_ASSET', reasons)
        self.assertNotIn(OLD_CODE, reasons)
        self.assertNotIn('INVALID_SIDE', reasons)

    def test_unknown_side_gives_invalid_side_not_asset(self):
        reasons = ticket_gate({**NEWS, 'side': 'short'}, Decimal(5), NOW)
        self.assertIn('INVALID_SIDE', reasons)
        self.assertNotIn('UNSUPPORTED_ASSET', reasons)
        self.assertNotIn(OLD_CODE, reasons)

    def test_sell_us_equity_passes_side_and_asset_checks(self):
        reasons = ticket_gate({**NEWS, 'side': 'sell'}, Decimal(5), NOW)
        self.assertNotIn('INVALID_SIDE', reasons)
        self.assertNotIn('UNSUPPORTED_ASSET', reasons)
        self.assertNotIn(OLD_CODE, reasons)

    def test_operation_bracket_path_unknown_side(self):
        reasons = ticket_gate({**BRACKET, 'side': 'short'}, Decimal(5), NOW)
        self.assertIn('INVALID_SIDE', reasons)
        self.assertNotIn(OLD_CODE, reasons)

    def test_operation_bracket_path_crypto(self):
        reasons = ticket_gate({**BRACKET, 'asset_class': 'crypto'}, Decimal(5), NOW)
        self.assertIn('UNSUPPORTED_ASSET', reasons)
        self.assertNotIn(OLD_CODE, reasons)

    def test_operation_bracket_path_sell_us_equity_not_blocked_by_side_or_asset(self):
        reasons = ticket_gate({**BRACKET, 'side': 'sell'}, Decimal(5), NOW)
        self.assertNotIn('INVALID_SIDE', reasons)
        self.assertNotIn('UNSUPPORTED_ASSET', reasons)


class N988ShortingStillEnforcedTests(unittest.TestCase):
    def setUp(self):
        apply_n102_fixtures(self)

    def test_sell_blocked_when_shorting_disabled(self):
        account = {'status': 'ACTIVE', 'currency': 'USD', 'cash': '5000', 'equity': '5000',
                   'shorting_enabled': False}
        reasons = account_gate(account, [], [], {**NEWS, 'side': 'sell'}, Decimal(5))
        self.assertIn('SHORTING_DISABLED', reasons)


class N992RunnerShortingTests(unittest.TestCase):
    """N99.2 (F-034): the signal runner refuses a US-equity sell when the paper account has no shorting."""

    SELL = {'symbol': 'AAPL', 'side': 'sell', 'market': 'US_EQUITY', 'signal_id': 'n99-2-sell',
            'entry': '100', 'stop': '102', 'target': '96', 'quantity': 1}
    BUY = {'symbol': 'AAPL', 'side': 'buy', 'market': 'US_EQUITY', 'signal_id': 'n99-2-buy',
           'entry': '100', 'stop': '98', 'target': '104', 'quantity': 1}

    def _reasons(self, ticket, shorting):
        from src import signal_paper_runner as runner

        account = {'status': 'ACTIVE', 'currency': 'USD', 'trading_blocked': False,
                   'cash': '5000', 'equity': '5000'}
        if shorting is not None:
            account['shorting_enabled'] = shorting
        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'USD_BRL_REFERENCE': '5',
            'PAPER_DAILY_RISK_CONFIRMED': 'true',
            'V4_RISK_SNAPSHOT_FILE': '/dev/null',
        }
        with patch.object(runner, 'fetch_control_flags', return_value=control_flags(), create=True), \
                patch.object(runner, 'evaluate_portfolio_risk', return_value={'reasons': []}):
            return runner.risk_check(dict(ticket), account, [], [], Decimal(5), env)

    def test_sell_refused_when_shorting_disabled(self):
        self.assertIn('SHORTING_DISABLED', self._reasons(self.SELL, False))

    def test_sell_refused_when_shorting_field_missing(self):
        self.assertIn('SHORTING_DISABLED', self._reasons(self.SELL, None))

    def test_sell_not_refused_for_shorting_when_enabled(self):
        self.assertNotIn('SHORTING_DISABLED', self._reasons(self.SELL, True))

    def test_buy_never_uses_shorting_reason(self):
        self.assertNotIn('SHORTING_DISABLED', self._reasons(self.BUY, False))


if __name__ == '__main__':
    unittest.main()
