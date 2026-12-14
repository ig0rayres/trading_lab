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

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from paper_gateway import account_gate, ticket_gate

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
    def test_sell_blocked_when_shorting_disabled(self):
        account = {'status': 'ACTIVE', 'currency': 'USD', 'cash': '5000', 'equity': '5000',
                   'shorting_enabled': False}
        reasons = account_gate(account, [], [], {**NEWS, 'side': 'sell'}, Decimal(5))
        self.assertIn('SHORTING_DISABLED', reasons)


if __name__ == '__main__':
    unittest.main()
