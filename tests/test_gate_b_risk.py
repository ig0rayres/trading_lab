import os
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch  # noqa: F401 — used in N101 tests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import gate_b_risk as gb
from risk_control_flags import TIGHT_DEFAULTS, us_paper_limits

US_LIMITS_CONFIRMED = {
    'us_capital_cents': 100_000,
    'us_max_risk_per_trade_cents': 1000,
    'us_max_daily_loss_cents': 4000,
    'us_max_weekly_loss_cents': 10_000,
    'us_max_aggregate_risk_cents': 4000,
    'us_prodigy_risk_cents': 400,
}


def _flags_with_us(**overrides):
    flags = dict(TIGHT_DEFAULTS)
    flags.update(US_LIMITS_CONFIRMED)
    flags.update(overrides)
    return flags


_UPSTREAM_DIR = Path(
    os.environ.get('UPSTREAM_DIR', '/home/igor/cursor/trading-lab/vendor/day-trader-skill'),
)


def _upstream_risk():
    try:
        from original import load_original

        return load_original().risk
    except Exception as exc:
        raise unittest.SkipTest(
            f'UPSTREAM_DIR checkout required for risk.check ({_UPSTREAM_DIR}): {exc}'
        ) from exc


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
        self._flags_patch = patch(
            'gate_b_risk.fetch_control_flags',
            return_value=_flags_with_us(),
        )
        self._flags_patch.start()

    def tearDown(self):
        self._flags_patch.stop()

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
        flags = _flags_with_us(
            capital_cents=300_000,
            max_risk_per_trade_cents=3_000,
            max_daily_loss_cents=10_000,
            max_open_positions=2,
            us_capital_cents=60_000,
            us_max_risk_per_trade_cents=600,
            us_max_daily_loss_cents=2000,
            us_max_weekly_loss_cents=5000,
            us_max_aggregate_risk_cents=2000,
            us_prodigy_risk_cents=200,
        )
        import operation_params as op

        with patch.object(op, 'read_paper_equity_usd', return_value=(None, 'ACCOUNT_ERROR')):
            cfg = gb.config_for_fx(self.fx, flags, env={'USD_BRL_REFERENCE': '5'})
        self.assertAlmostEqual(cfg['budget'], 600.0)
        self.assertAlmostEqual(cfg['max_loss_per_trade_usd'], 6.0)
        self.assertEqual(cfg['max_trades_per_day'], 2)

    def test_unconfirmed_us_limits_rejected(self):
        with patch(
            'gate_b_risk.fetch_control_flags',
            return_value=dict(TIGHT_DEFAULTS),
        ):
            d = gb.evaluate_signed_signal(
                _signal(), fx=self.fx, now=self.now, strategy_phase='paper_limited',
            )
        self.assertEqual(d['reject_code'], 'LIMITS_CURRENCY_UNCONFIRMED')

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


class N101UnifiedPaperLimitsTests(unittest.TestCase):
    def setUp(self):
        self.fx = Decimal('5')
        self.flags = _flags_with_us()
        self.env = {'USD_BRL_REFERENCE': '5'}

    def test_production_cents_agree_across_view_config_and_resolve(self):
        import operation_params as op

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            op.save_settings(root, {'risk_pct': 3.0, 'min_reward_risk': 2.0})
            with patch.object(op, 'read_paper_equity_usd', return_value=(5000.0, None)):
                view = us_paper_limits(self.flags, self.fx, 5000.0)
                cfg = gb.config_for_fx(
                    self.fx,
                    self.flags,
                    dashboard_root=root,
                    env=self.env,
                )
                resolved, meta = op.resolve_max_loss_usd(
                    root,
                    env=self.env,
                    flags=self.flags,
                )
        self.assertAlmostEqual(float(view['capital_usd']), 5000.0)
        self.assertEqual(view['capital_source'], 'broker_equity')
        self.assertAlmostEqual(float(view['max_loss_per_trade_usd']), 10.0)
        self.assertAlmostEqual(float(view['max_daily_loss_usd']), 40.0)
        self.assertAlmostEqual(cfg['budget'], 5000.0)
        self.assertAlmostEqual(cfg['max_loss_per_trade_usd'], 10.0)
        self.assertAlmostEqual(cfg['max_daily_loss_usd'], 40.0)
        self.assertAlmostEqual(resolved, 10.0)
        self.assertEqual(meta.get('limits_currency'), 'USD')

    def test_explicit_capital_budget_without_equity(self):
        import operation_params as op

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with patch.object(op, 'read_paper_equity_usd', return_value=(None, 'ACCOUNT_ERROR')):
                view = us_paper_limits(self.flags, self.fx, None)
                cfg = gb.config_for_fx(
                    self.fx,
                    self.flags,
                    dashboard_root=root,
                    env=self.env,
                )
        self.assertAlmostEqual(float(view['capital_usd']), 1000.0)
        self.assertEqual(view['capital_source'], 'explicit_usd')
        self.assertAlmostEqual(cfg['budget'], 1000.0)

    def test_pnc_production_ticket_blocked_by_upstream_risk(self):
        risk = _upstream_risk()
        now = risk.parse_now('2026-12-15 10:15')
        import operation_params as op

        sig = {
            'provider': 'tradingview',
            'signal_id': 'N101-PNC',
            'symbol': 'PNC',
            'side': 'sell',
            'asset_class': 'us_equity',
            'entry': '190.74',
            'stop': '202.40',
            'target': '167.42',
            'quantity': 4,
            'strategy_key': 'signal_copy',
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            op.save_settings(root, {'risk_pct': 3.0, 'min_reward_risk': 2.0})
            with patch.object(op, 'read_paper_equity_usd', return_value=(5000.0, None)):
                cfg = gb.config_for_fx(
                    self.fx,
                    self.flags,
                    allow_short=True,
                    dashboard_root=root,
                    env=self.env,
                )
                order = gb.signal_to_bracket_order(sig)
                res = risk.check([order], cfg, None, {sig['symbol']: 190.74}, now=now)
        row = res['results'][0]
        self.assertNotEqual(row['verdict'], 'PASS')

    def test_amd_production_ticket_avoids_cash_rejection(self):
        risk = _upstream_risk()
        now = risk.parse_now('2026-12-15 10:15')
        import operation_params as op

        sig = {
            'provider': 'tradingview',
            'signal_id': 'N101-AMD',
            'symbol': 'AMD',
            'side': 'buy',
            'asset_class': 'us_equity',
            'entry': '422.50',
            'stop': '417.50',
            'target': '432.50',
            'quantity': 2,
            'strategy_key': 'signal_copy',
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            op.save_settings(root, {'risk_pct': 3.0, 'min_reward_risk': 2.0})
            with patch.object(op, 'read_paper_equity_usd', return_value=(5000.0, None)):
                cfg = gb.config_for_fx(
                    self.fx,
                    self.flags,
                    dashboard_root=root,
                    env=self.env,
                )
                order = gb.signal_to_bracket_order(sig)
                res = risk.check([order], cfg, None, {sig['symbol']: 422.50}, now=now)
        reasons = res['results'][0].get('reasons') or []
        first = (reasons[0] if reasons else '').lower()
        self.assertFalse(first.startswith('cash:'))


if __name__ == '__main__':
    unittest.main()
