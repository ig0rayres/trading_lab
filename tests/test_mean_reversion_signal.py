"""N100.5 — mean reversion daily signal via upstream scanner."""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from mean_reversion import build_mean_reversion_ticket  # noqa: E402
from original import SCRIPTS  # noqa: E402


def _upstream_ready() -> bool:
    root = Path(os.environ.get('UPSTREAM_DIR', '/home/igor/cursor/trading-lab/vendor/day-trader-skill'))
    return (root / 'trader-scanner' / 'scan.py').is_file()


def _structure_bars() -> list[dict[str, float]]:
    unit = [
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
    return unit * 8


def _operation_params() -> dict:
    return {
        'structure_detector': 'zigzag',
        'structure_zigzag_m': 2.0,
        'structure_atr_k': 1.0,
        'target_r': 2.0,
        'min_reward_risk': 0.1,
    }


def _long_closes() -> list[float]:
    closes = [200.0 - i * 3.0 for i in range(40)]
    closes[-1] = closes[-2] + 2.0
    return closes


def _short_closes() -> list[float]:
    closes = [100.0]
    for i in range(50):
        if i % 7 == 0:
            closes.append(closes[-1] * 0.995)
        else:
            closes.append(closes[-1] * 1.008)
    closes.append(closes[-2] * 0.99)
    return closes


@unittest.skipUnless(_upstream_ready(), 'UPSTREAM_DIR missing trader-scanner/scan.py')
class MeanReversionSignalTests(unittest.TestCase):
    def setUp(self) -> None:
        from original import load_original

        self.scanner = load_original().scanner

    def test_long_is_upstream_oversold_bounce(self):
        closes = _long_closes()
        tags, _ = self.scanner.find_setups(closes)
        self.assertIn('oversold_bounce', tags)
        out = build_mean_reversion_ticket(
            daily_closes=closes,
            structure_bars=_structure_bars(),
            side='buy',
            operation_params=_operation_params(),
            scanner=self.scanner,
        )
        self.assertTrue(out.get('ok'), out)
        ticket = out['ticket']
        self.assertEqual(ticket['strategy_key'], 'mean_reversion')
        self.assertEqual(ticket['levels_source'], 'structure_1h')

    def test_short_uses_upstream_rsi_above_70(self):
        closes = _short_closes()
        rsi_prev = self.scanner.rsi(closes[:-1])
        self.assertIsNotNone(rsi_prev)
        self.assertGreater(rsi_prev, 70)
        self.assertLess(closes[-1], closes[-2])
        out = build_mean_reversion_ticket(
            daily_closes=closes,
            structure_bars=_structure_bars(),
            side='sell',
            operation_params=_operation_params(),
            scanner=self.scanner,
        )
        self.assertTrue(out.get('ok'), out)
        self.assertEqual(out['ticket']['side'], 'sell')

    def test_loader_requires_rsi_and_find_setups(self):
        required = SCRIPTS['scanner'][1]
        self.assertIn('rsi', required)
        self.assertIn('find_setups', required)
        self.assertIn('orb_hit', required)

    def test_unset_structure_refuses(self):
        closes = _long_closes()
        out = build_mean_reversion_ticket(
            daily_closes=closes,
            structure_bars=_structure_bars(),
            operation_params={'structure_detector': 'zigzag'},
            scanner=self.scanner,
        )
        self.assertFalse(out.get('ok'))
        self.assertIn(
            out.get('reason'),
            ('STRUCTURE_PARAMS_UNSET', 'STRUCTURE_ZIGZAG_M_UNSET', 'STRUCTURE_ATR_K_UNSET'),
        )

    def test_sell_blocked_when_rsi_not_above_70(self):
        closes = _long_closes()
        out = build_mean_reversion_ticket(
            daily_closes=closes,
            structure_bars=_structure_bars(),
            side='sell',
            operation_params=_operation_params(),
            scanner=self.scanner,
        )
        self.assertFalse(out.get('ok'))
        self.assertEqual(out.get('reason'), 'NO_SIGNAL')

    def test_sell_blocked_when_last_close_not_down(self):
        closes = _short_closes()
        closes[-1] = closes[-2] + 0.5
        out = build_mean_reversion_ticket(
            daily_closes=closes,
            structure_bars=_structure_bars(),
            side='sell',
            operation_params=_operation_params(),
            scanner=self.scanner,
        )
        self.assertFalse(out.get('ok'))
        self.assertEqual(out.get('reason'), 'NO_SIGNAL')

    def test_buy_blocked_without_oversold_bounce(self):
        closes = _short_closes()
        out = build_mean_reversion_ticket(
            daily_closes=closes,
            structure_bars=_structure_bars(),
            side='buy',
            operation_params=_operation_params(),
            scanner=self.scanner,
        )
        self.assertFalse(out.get('ok'))
        self.assertEqual(out.get('reason'), 'NO_SIGNAL')

    def test_module_does_not_define_local_rsi(self):
        path = Path(__file__).resolve().parents[1] / 'src' / 'mean_reversion.py'
        text = path.read_text(encoding='utf-8')
        self.assertNotIn('def rsi', text)