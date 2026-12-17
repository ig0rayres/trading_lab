import os
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from n102_fixtures import apply_n102_fixtures
import operation_params as op
import paper_gateway as pg

FX = Decimal('5')


def _patch_env(**overrides):
    base = {k: v for k, v in os.environ.items() if k != 'LEDGER_DATABASE_URL'}
    base.update(overrides)
    return patch.dict(os.environ, base, clear=True)


class F028BracketNotionalGateTests(unittest.TestCase):
    def setUp(self):
        apply_n102_fixtures(self)

    def test_notional_cap_enforced_when_risk_pct_set(self):
        ticket = {
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'entry': '100',
            'stop': '99.2',
            'target': '101.6',
            'quantity': 11,
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            op.save_settings(root, {'risk_pct': 1.0})
            with patch.object(op, 'read_paper_equity_brl', return_value=(Decimal('100000'), None)):
                with _patch_env(DASHBOARD_ROOT=str(root), USD_BRL_REFERENCE='5'):
                    errs = pg.ticket_gate(ticket, FX)
        self.assertIn('CAPITAL_OR_ONE_PERCENT_RISK_EXCEEDED', errs)

    def test_risk_ok_notional_ok_when_risk_pct_set(self):
        ticket = {
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'entry': '10',
            'stop': '9',
            'target': '12',
            'quantity': 10,
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            op.save_settings(root, {'risk_pct': 1.0})
            with patch.object(op, 'read_paper_equity_brl', return_value=(Decimal('100000'), None)):
                with _patch_env(DASHBOARD_ROOT=str(root), USD_BRL_REFERENCE='5'):
                    errs = pg.ticket_gate(ticket, FX)
        self.assertEqual(errs, [])


if __name__ == '__main__':
    unittest.main()