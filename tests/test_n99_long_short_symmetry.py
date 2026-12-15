"""N99.4 / N98.9 — long/short invariants across signal paths (offline, orders_sent=0)."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import operation_params as op
from gate_b_risk import reward_risk_ratio_cents
from paper_gateway import account_gate, ticket_gate
from timesfm_scan import compose_orb_levels, compose_structural_levels, ticket_strategy_key

SECRET = 'x' * 32
NOW = datetime(2026, 10, 28, 17, 0, tzinfo=timezone.utc)
FX = Decimal('5')
MIN_RR = 0.5
TARGET_R = 2.0
ZIGZAG_M = 2.0
ATR_K = 1.0

# Paths deliberately not covered in this battery (must stay in sync with test_gap_registry).
KNOWN_SYMMETRY_GAPS: dict[str, str] = {}

# Exercised paths whose short side is limited to some markets (asserted below, fail-closed).
KNOWN_MARKET_LIMITS: dict[str, str] = {
    'signal_paper_runner': 'sell only on US_EQUITY',
    'paper_gateway': 'us_equity only, both sides (UNSUPPORTED_ASSET otherwise)',
}

ALL_SIGNAL_PATHS = frozenset(
    {
        'tradingview_worker',
        'c2_demo_ingest',
        'timesfm_structural_compose',
        'orb_compose',
        'market_defer',
        'paper_gateway',
        'signal_paper_runner',
    },
)


def _upstream_ready() -> bool:
    upstream = Path(
        os.environ.get('UPSTREAM_DIR', '/home/igor/cursor/trading-lab/vendor/day-trader-skill'),
    )
    return (upstream / 'trader-exit' / 'exit.py').is_file()


def _triangle_bars(n: int = 60, lo: float = 100.0, hi: float = 110.0) -> list[dict[str, float]]:
    bars: list[dict[str, float]] = []
    step = (hi - lo) / 5.0
    price = lo
    direction = 1
    for _ in range(n):
        price += direction * step
        if price >= hi:
            price, direction = hi, -1
        elif price <= lo:
            price, direction = lo, 1
        bars.append({'h': price + 0.5, 'l': price - 0.5, 'c': price})
    return bars


def _swing_fixture_bars() -> list[dict[str, float]]:
    return [
        {'h': 110, 'l': 100, 'c': 105},
        {'h': 110, 'l': 100, 'c': 105},
        {'h': 110, 'l': 100, 'c': 105},
        {'h': 110, 'l': 100, 'c': 105},
        {'h': 60, 'l': 50, 'c': 55},
        {'h': 110, 'l': 100, 'c': 105},
        {'h': 110, 'l': 100, 'c': 105},
        {'h': 160, 'l': 140, 'c': 150},
        {'h': 110, 'l': 100, 'c': 105},
        {'h': 110, 'l': 100, 'c': 105},
    ]


def _flat_bars(n: int = 60) -> list[dict[str, float]]:
    return [{'h': 100.0, 'l': 100.0, 'c': 100.0} for _ in range(n)]


def _assert_bracket(side: str, entry: float, stop: float, target: float, *, min_rr: float) -> None:
    entry, stop, target = float(entry), float(stop), float(target)
    side_n = side.lower()
    if side_n == 'buy':
        assert stop < entry < target, (side, entry, stop, target)
        assert (target - entry) >= min_rr * (entry - stop)
    else:
        assert target < entry < stop, (side, entry, stop, target)
        assert (entry - target) >= min_rr * (stop - entry)


def _assert_rr_matches_composed(composed: dict, entry: float, stop: float, target: float) -> None:
    expected = reward_risk_ratio_cents(entry, stop, target)
    got = float(composed.get('reward_risk') or reward_risk_ratio_cents(entry, stop, target))
    assert abs(got - expected) < 0.02, (got, expected)


def _composed_levels(side: str, *, entry: float | None = None, bars: list | None = None) -> dict:
    side_n = side.lower()
    if bars is None:
        bars = _swing_fixture_bars() if side_n == 'sell' else _triangle_bars()
    entry_f = float(entry if entry is not None else (105.0 if side_n == 'buy' else 140.0))
    return compose_structural_levels(
        bars,
        side=side_n,
        entry=entry_f,
        detector='zigzag',
        pivot_bars=None,
        zigzag_m=ZIGZAG_M,
        structure_atr_k=ATR_K,
        target_r=TARGET_R,
        min_rr=MIN_RR,
    )


def _save_zigzag_root(root: Path) -> None:
    op.save_settings(
        root,
        {
            'structure_detector': 'zigzag',
            'structure_zigzag_m': ZIGZAG_M,
            'structure_atr_k': ATR_K,
            'target_r': TARGET_R,
            'min_reward_risk': MIN_RR,
        },
    )


@unittest.skipUnless(_upstream_ready(), 'vendor trader-exit missing')
class N994SymmetryPathTests(unittest.TestCase):
    def test_gap_registry_matches_declared_paths(self):
        self.assertLessEqual(set(KNOWN_SYMMETRY_GAPS.keys()), ALL_SIGNAL_PATHS)
        documented = set(KNOWN_SYMMETRY_GAPS.keys())
        exercised = ALL_SIGNAL_PATHS - documented
        self.assertEqual(exercised | documented, ALL_SIGNAL_PATHS)

    def test_timesfm_structural_compose_buy_and_sell(self):
        if 'timesfm_structural_compose' in KNOWN_SYMMETRY_GAPS:
            self.skipTest(KNOWN_SYMMETRY_GAPS['timesfm_structural_compose'])
        for side in ('buy', 'sell'):
            with self.subTest(side=side):
                out = _composed_levels(side)
                self.assertIsNone(out.get('reason'))
                entry = 105.0 if side == 'buy' else 140.0
                _assert_bracket(side, entry, out['stop'], out['target'], min_rr=MIN_RR)
                _assert_rr_matches_composed(out, entry, out['stop'], out['target'])

    def test_no_structure_refusal_both_sides(self):
        if 'timesfm_structural_compose' in KNOWN_SYMMETRY_GAPS:
            self.skipTest(KNOWN_SYMMETRY_GAPS['timesfm_structural_compose'])
        for side in ('buy', 'sell'):
            with self.subTest(side=side):
                out = _composed_levels(side, bars=_flat_bars())
                self.assertEqual(out.get('reason'), 'NO_STRUCTURE')

    def test_tradingview_worker_structural_fill(self):
        if 'tradingview_worker' in KNOWN_SYMMETRY_GAPS:
            self.skipTest(KNOWN_SYMMETRY_GAPS['tradingview_worker'])
        from tradingview_worker import _apply_structural_levels

        def _bars_buy(_sym: str) -> list[dict[str, float]]:
            return _triangle_bars()

        def _bars_sell(_sym: str) -> list[dict[str, float]]:
            return _swing_fixture_bars()

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _save_zigzag_root(root)
            for side, entry, bars_fn in (
                ('buy', '105', _bars_buy),
                ('sell', '140', _bars_sell),
            ):
                with self.subTest(side=side):
                    obj = {
                        'symbol': 'AAPL',
                        'side': side,
                        'entry': entry,
                        'market': 'US_EQUITY',
                    }
                    errs = _apply_structural_levels(obj, root, bars_fn=bars_fn)
                    self.assertEqual(errs, [])
                    stop = float(obj['stop'])
                    target = float(obj['target'])
                    _assert_bracket(side, float(entry), stop, target, min_rr=MIN_RR)
                    rr = reward_risk_ratio_cents(float(entry), stop, target)
                    self.assertGreater(rr, 0)

    def test_c2_demo_ingest_entry_mapping_and_target_sign(self):
        if 'c2_demo_ingest' in KNOWN_SYMMETRY_GAPS:
            self.skipTest(KNOWN_SYMMETRY_GAPS['c2_demo_ingest'])
        import c2_demo_ingest as c2

        buy_row = {
            'ExchangeSymbol': 'AAPL',
            'LimitPrice': 105,
            'StopPrice': 100,
            'Quantity': 2,
            'SignalId': 'sym-c2-buy',
            'Action': 'BUY',
        }
        sell_row = {
            'ExchangeSymbol': 'AAPL',
            'LimitPrice': 140,
            'StopPrice': 145,
            'Quantity': 2,
            'SignalId': 'sym-c2-sell',
            'Action': 'SSHORT',
        }
        body_buy, err_b = c2.map_c2_active_order_to_ticket(buy_row, strategy_id='demo')
        body_sell, err_s = c2.map_c2_active_order_to_ticket(sell_row, strategy_id='demo')
        self.assertIsNone(err_b)
        self.assertIsNone(err_s)
        self.assertEqual(body_buy['side'], 'buy')
        self.assertEqual(body_sell['side'], 'sell')

        now = NOW

        def _bars(_sym: str) -> list[dict[str, float]]:
            return _swing_fixture_bars()

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _save_zigzag_root(root)
            for body, side in ((body_buy, 'buy'), (body_sell, 'sell')):
                with self.subTest(side=side):
                    signed = c2.sign_c2_entry_ticket(body, SECRET, root, now=now, bars_fn=_bars)
                    entry = float(signed['entry'])
                    stop = float(signed['stop'])
                    target = float(signed['target'])
                    _assert_bracket(side, entry, stop, target, min_rr=MIN_RR)
                    self.assertEqual(signed['levels_source'], 'structure_target')

    def test_orb_compose_and_strategy_key(self):
        if 'orb_compose' in KNOWN_SYMMETRY_GAPS:
            self.skipTest(KNOWN_SYMMETRY_GAPS['orb_compose'])
        long_orb = compose_orb_levels(
            side='buy',
            entry=102.5,
            or_high=101.0,
            or_low=99.0,
            target_r=TARGET_R,
            min_rr=MIN_RR,
        )
        short_orb = compose_orb_levels(
            side='sell',
            entry=98.0,
            or_high=101.0,
            or_low=99.0,
            target_r=TARGET_R,
            min_rr=MIN_RR,
        )
        self.assertIsNone(long_orb.get('reason'))
        self.assertIsNone(short_orb.get('reason'))
        _assert_bracket('buy', 102.5, long_orb['stop'], long_orb['target'], min_rr=MIN_RR)
        _assert_bracket('sell', 98.0, short_orb['stop'], short_orb['target'], min_rr=MIN_RR)
        self.assertEqual(ticket_strategy_key('orb_upstream'), 'orb')
        body_stub = {
            'symbol': 'AAPL',
            'direction': 'down',
            'last_close': 98.0,
            'levels_source': 'orb_upstream',
            'ticket_entry': 98.0,
            'ticket_stop': short_orb['stop'],
            'ticket_target': short_orb['target'],
        }
        from timesfm_scan import _build_ticket_body

        ticket = _build_ticket_body(body_stub, horizon=2, qty=1, now=NOW)
        assert ticket is not None
        self.assertEqual(ticket['strategy_key'], 'orb')

    def test_market_defer_entry_validity_and_resize(self):
        if 'market_defer' in KNOWN_SYMMETRY_GAPS:
            self.skipTest(KNOWN_SYMMETRY_GAPS['market_defer'])
        from market_defer import entry_still_valid, _resize_qty

        cases = (
            ('buy', '100', '98', '104', 99.0),
            ('sell', '100', '102', '96', 99.0),
        )
        for side, entry, stop, target, fresh in cases:
            with self.subTest(side=side):
                sig = {
                    'symbol': 'AAPL',
                    'side': side,
                    'entry': entry,
                    'stop': stop,
                    'target': target,
                    'quantity': 1,
                    'levels_source': 'structure_1h',
                }
                _assert_bracket(side, float(entry), float(stop), float(target), min_rr=MIN_RR)
                self.assertIsNone(entry_still_valid(sig, fresh))
                qty, err = _resize_qty(sig, FX, fresh)
                self.assertIsNone(err)
                self.assertIsInstance(qty, int)
                self.assertGreaterEqual(qty, 1)
                rr = reward_risk_ratio_cents(fresh, float(stop), float(target))
                self.assertGreaterEqual(rr, MIN_RR)

    def test_paper_gateway_ticket_and_account_gates(self):
        if 'paper_gateway' in KNOWN_SYMMETRY_GAPS:
            self.skipTest(KNOWN_SYMMETRY_GAPS['paper_gateway'])
        account_off = {
            'status': 'ACTIVE',
            'currency': 'USD',
            'cash': '5000',
            'equity': '5000',
            'shorting_enabled': False,
        }
        account_on = {**account_off, 'shorting_enabled': True}
        tickets = (
            ('buy', {'symbol': 'AAPL', 'side': 'buy', 'asset_class': 'us_equity',
                     'entry': '100', 'stop': '98', 'target': '104', 'quantity': 2}),
            ('sell', {'symbol': 'AAPL', 'side': 'sell', 'asset_class': 'us_equity',
                      'entry': '100', 'stop': '102', 'target': '96', 'quantity': 2}),
        )
        for side, ticket in tickets:
            with self.subTest(side=side, gate='ticket'):
                reasons = ticket_gate(ticket, FX, NOW)
                self.assertNotIn('INVALID_BRACKET_OR_REWARD', reasons)
                self.assertNotIn('INVALID_SIDE', reasons)
        sell_ticket = tickets[1][1]
        self.assertIn('SHORTING_DISABLED', account_gate(account_off, [], [], sell_ticket, FX))
        self.assertNotIn(
            'SHORTING_DISABLED',
            account_gate(account_on, [], [], sell_ticket, FX),
        )
        buy_ticket = tickets[0][1]
        self.assertNotIn('SHORTING_DISABLED', account_gate(account_off, [], [], buy_ticket, FX))

    def test_signal_paper_runner_shorting_gate_only_on_sell(self):
        if 'signal_paper_runner' in KNOWN_SYMMETRY_GAPS:
            self.skipTest(KNOWN_SYMMETRY_GAPS['signal_paper_runner'])
        from unittest.mock import patch

        import signal_paper_runner as runner
        from risk_control_flags import TIGHT_DEFAULTS

        sell = {
            'symbol': 'AAPL',
            'side': 'sell',
            'market': 'US_EQUITY',
            'signal_id': 'n99-4-sell',
            'entry': '100',
            'stop': '102',
            'target': '96',
            'quantity': 1,
        }
        buy = {**sell, 'side': 'buy', 'signal_id': 'n99-4-buy', 'stop': '98', 'target': '104'}
        account = {'status': 'ACTIVE', 'currency': 'USD', 'cash': '5000', 'equity': '5000',
                   'shorting_enabled': False}
        env = {'LIVE_TRADING_ENABLED': 'false', 'USD_BRL_REFERENCE': '5'}
        with patch.object(runner, 'fetch_control_flags', return_value=dict(TIGHT_DEFAULTS)), \
                patch.object(runner, 'evaluate_portfolio_risk', return_value={'reasons': []}):
            sell_reasons = runner.risk_check(dict(sell), account, [], [], FX, env)
            buy_reasons = runner.risk_check(dict(buy), account, [], [], FX, env)
        self.assertIn('SHORTING_DISABLED', sell_reasons)
        self.assertNotIn('SHORTING_DISABLED', buy_reasons)

    def test_runner_sell_outside_us_equity_is_declared_limit(self):
        """Declared market limit: the runner has a short branch only for US_EQUITY.

        A sell with a valid short bracket on another market is refused as INVALID_TICKET,
        while the mirrored buy passes the bracket check. Fail-closed, not silent.
        """
        from unittest.mock import patch

        import signal_paper_runner as runner
        from risk_control_flags import TIGHT_DEFAULTS

        self.assertEqual(KNOWN_MARKET_LIMITS['signal_paper_runner'], 'sell only on US_EQUITY')
        sell = {'symbol': 'BTCUSD', 'side': 'sell', 'market': 'CRYPTO', 'signal_id': 'n99-4-crypto-sell',
                'entry': '100', 'stop': '102', 'target': '96', 'quantity': 1}
        buy = {**sell, 'side': 'buy', 'signal_id': 'n99-4-crypto-buy', 'stop': '98', 'target': '104'}
        account = {'status': 'ACTIVE', 'currency': 'USD', 'cash': '5000', 'equity': '5000',
                   'shorting_enabled': True}
        env = {'LIVE_TRADING_ENABLED': 'false', 'USD_BRL_REFERENCE': '5'}
        with patch.object(runner, 'fetch_control_flags', return_value=dict(TIGHT_DEFAULTS)), \
                patch.object(runner, 'evaluate_portfolio_risk', return_value={'reasons': []}):
            sell_reasons = runner.risk_check(dict(sell), account, [], [], FX, env)
            buy_reasons = runner.risk_check(dict(buy), account, [], [], FX, env)
        self.assertIn('INVALID_TICKET', sell_reasons)
        self.assertNotIn('INVALID_TICKET', buy_reasons)


if __name__ == '__main__':
    unittest.main()