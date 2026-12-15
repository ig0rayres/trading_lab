import os
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import gate_b_risk as gb


def _signal(qty=1, entry='100', stop='99', target='102'):
    return {
        'provider': 'tradingview',
        'signal_id': 'RISK_TEST_001',
        'symbol': 'AAPL',
        'side': 'buy',
        'asset_class': 'us_equity',
        'entry': entry,
        'stop': stop,
        'target': target,
        'quantity': qty,
        'strategy_key': 'signal_copy',
    }


class GateBRiskTest(unittest.TestCase):
    def setUp(self):
        from original import load_original

        self.risk = load_original().risk
        self.now = self.risk.parse_now('2026-10-28 10:15')
        self.fx = Decimal('5')

    def test_within_risk_passes(self):
        d = gb.evaluate_signed_signal(
            _signal(), fx=self.fx, now=self.now, strategy_phase='paper_limited'
        )
        self.assertEqual(d['decision'], 'paper_allowed')
        self.assertIsNone(d['reject_code'])

    def test_exceeds_brl50_risk_blocked(self):
        d = gb.evaluate_signed_signal(
            _signal(qty=100), fx=self.fx, now=self.now, strategy_phase='paper_limited'
        )
        self.assertEqual(d['decision'], 'rejected')
        self.assertTrue(d['reject_code'])

    def test_max_open_positions_blocked(self):
        positions = [{'symbol': 'MSFT'}, {'symbol': 'GOOG'}, {'symbol': 'NVDA'}]
        d = gb.evaluate_signed_signal(
            _signal(),
            fx=self.fx,
            now=self.now,
            open_positions=positions,
            strategy_phase='paper_limited',
        )
        self.assertEqual(d['decision'], 'rejected')
        self.assertEqual(d['reject_code'], 'MAX_POSITIONS')

    def test_outside_session_blocked(self):
        saturday = self.risk.parse_now('2026-11-01 10:15')
        d = gb.evaluate_signed_signal(
            _signal(), fx=self.fx, now=saturday, strategy_phase='paper_limited'
        )
        self.assertEqual(d['reject_code'], 'OUTSIDE_SESSION')

    def test_kill_switch_env(self):
        with patch.dict(os.environ, {'TRADING_LAB_KILL_SWITCH': 'true'}, clear=False):
            d = gb.evaluate_signed_signal(
                _signal(), fx=self.fx, now=self.now, strategy_phase='paper_limited'
            )
        self.assertEqual(d['reject_code'], 'KILL_SWITCH')

    def test_strategy_phase_research_blocked(self):
        d = gb.evaluate_signed_signal(
            _signal(), fx=self.fx, now=self.now, strategy_phase='research'
        )
        self.assertEqual(d['reject_code'], 'STRATEGY_PHASE_BLOCKED')

    def test_orb_paper_limited_passes_strategy_gate(self):
        sig = _signal()
        sig['strategy_key'] = 'orb'
        d = gb.evaluate_signed_signal(sig, fx=self.fx, now=self.now, strategy_phase='paper_limited')
        self.assertNotIn(d.get('reject_code'), ('STRATEGY_NOT_PAPER', 'STRATEGY_PHASE_BLOCKED'))

    def test_orb_shadow_blocked(self):
        sig = _signal()
        sig['strategy_key'] = 'orb'
        d = gb.evaluate_signed_signal(sig, fx=self.fx, now=self.now, strategy_phase='shadow')
        self.assertEqual(d['reject_code'], 'STRATEGY_PHASE_BLOCKED')

    def test_mean_reversion_paper_limited_passes_strategy_gate(self):
        sig = _signal()
        sig['strategy_key'] = 'mean_reversion'
        d = gb.evaluate_signed_signal(sig, fx=self.fx, now=self.now, strategy_phase='paper_limited')
        self.assertNotIn(d.get('reject_code'), ('STRATEGY_NOT_PAPER', 'STRATEGY_PHASE_BLOCKED'))

    def test_mean_reversion_shadow_blocked(self):
        sig = _signal()
        sig['strategy_key'] = 'mean_reversion'
        d = gb.evaluate_signed_signal(sig, fx=self.fx, now=self.now, strategy_phase='shadow')
        self.assertEqual(d['reject_code'], 'STRATEGY_PHASE_BLOCKED')

    def test_missing_strategy_key(self):
        sig = _signal()
        del sig['strategy_key']
        d = gb.evaluate_signed_signal(sig, fx=self.fx, now=self.now, strategy_phase='paper_limited')
        self.assertEqual(d['reject_code'], 'STRATEGY_KEY_REQUIRED')

    def test_control_flags_tighten_capital_config(self):
        flags = {
            'capital_cents': 300_000,
            'max_risk_per_trade_cents': 3_000,
            'max_daily_loss_cents': 10_000,
            'max_open_positions': 2,
        }
        cfg = gb.config_for_fx(self.fx, flags)
        self.assertAlmostEqual(cfg['budget'], 600.0)
        self.assertAlmostEqual(cfg['max_loss_per_trade_usd'], 6.0)
        self.assertEqual(cfg['max_trades_per_day'], 2)

    def test_short_bracket_side_and_pass(self):
        sig = _signal(entry='100', stop='102', target='96')
        sig['side'] = 'sell'
        order = gb.signal_to_bracket_order(sig)
        self.assertEqual(order['side'], 'sell')
        d = gb.evaluate_signed_signal(
            sig, fx=self.fx, now=self.now, strategy_phase='paper_limited',
        )
        self.assertEqual(d['decision'], 'paper_allowed')

    def test_short_poor_rr_rejected(self):
        sig = _signal(entry='100', stop='101', target='99')
        sig['side'] = 'sell'
        d = gb.evaluate_signed_signal(
            sig, fx=self.fx, now=self.now, strategy_phase='paper_limited',
        )
        self.assertEqual(d['decision'], 'rejected')

    def test_b3_outside_session_blocked(self):
        sig = _signal()
        sig['asset_class'] = 'b3_equity'
        sig['symbol'] = 'ITUB4'
        from zoneinfo import ZoneInfo
        from datetime import datetime

        saturday = datetime(2026, 11, 7, 15, 0, tzinfo=ZoneInfo('America/Sao_Paulo'))
        d = gb.evaluate_signed_signal(
            sig, fx=self.fx, now=saturday, strategy_phase='paper_limited',
        )
        self.assertEqual(d['reject_code'], 'OUTSIDE_SESSION')


if __name__ == '__main__':
    unittest.main()
