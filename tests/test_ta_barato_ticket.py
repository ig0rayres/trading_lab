"""N103.3 — Tá Barato tickets use fundamentals (offline); long-only."""
from __future__ import annotations

import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

_tests_dir = Path(__file__).resolve().parent
_root = _tests_dir.parent
sys.path.insert(0, str(_root / 'src'))
sys.path.insert(0, str(_tests_dir))

from market_opportunities import build_ta_barato_ticket, inspect  # noqa: E402
from test_ta_barato_fundamentals import (  # noqa: E402
    _companyfacts,
    _daily_bars,
    _eps_quarters,
    _full_params,
)


def _upstream_ready() -> bool:
    root = Path(os.environ.get('UPSTREAM_DIR', '/home/igor/cursor/trading-lab/vendor/day-trader-skill'))
    return (root / 'trader-exit' / 'exit.py').is_file()


def _series_bars(closes: list[float]) -> list[dict]:
    start = datetime(2026, 1, 2, 15, 0, tzinfo=timezone.utc)
    bars = []
    for i, close in enumerate(closes):
        at = (start + timedelta(minutes=i)).isoformat()
        bars.append(
            {
                'at': at,
                'close': close,
                'high': close + 0.6,
                'low': close - 0.6,
                'volume': 1000.0,
            },
        )
    return bars


def _long_item() -> dict:
    swing = []
    price = 100.0
    direction = 1
    for _ in range(30):
        price += direction * 2.0
        if price >= 118:
            price, direction = 118.0, -1
        elif price <= 92:
            price, direction = 92.0, 1
        swing.append(price)
    closes = swing + [100.0, 100.0, 100.0, 100.0, 100.0, 93.0, 94.0]
    return {
        'market': 'US_EQUITY',
        'symbol': 'AAPL',
        'bars': _series_bars(closes),
        'quality_verified': True,
        'event_reviewed': False,
    }


def _short_item() -> dict:
    swing = []
    price = 100.0
    direction = 1
    for _ in range(30):
        price += direction * 2.0
        if price >= 118:
            price, direction = 118.0, -1
        elif price <= 92:
            price, direction = 92.0, 1
        swing.append(price)
    closes = swing + [100.0, 100.0, 100.0, 100.0, 100.0, 107.5, 105.0]
    return {
        'market': 'US_EQUITY',
        'symbol': 'AAPL',
        'bars': _series_bars(closes),
        'quality_verified': True,
        'event_reviewed': True,
    }


def _structure_params() -> dict:
    return {
        'structure_detector': 'zigzag',
        'structure_pivot_bars': None,
        'structure_zigzag_m': 2.0,
        'structure_atr_k': 1.0,
        'target_r': 2.0,
        'min_reward_risk': 0.1,
    }


def _operation_params(**overrides) -> dict:
    merged = {**_structure_params(), **_full_params()}
    merged.update(overrides)
    return merged


def _params_history_unset(**overrides) -> dict:
    merged = _operation_params(**overrides)
    for key in ('tb_history_window', 'tb_history_min_points', 'tb_history_stat', 'tb_history_discount'):
        merged[key] = None
    return merged


def _facts_patches():
    from original import load_analyst

    facts = load_analyst().facts
    return (
        patch('ta_barato_fundamentals._facts_api', return_value=facts),
        patch.object(facts, 'user_agent', return_value='Test test@example.com'),
    )


def _item_entry(item: dict, entry: float) -> dict:
    out = {**item, 'bars': [dict(bar) for bar in item['bars']]}
    for bar in out['bars'][-3:]:
        bar['close'] = entry
        bar['high'] = entry + 0.6
        bar['low'] = entry - 0.6
    return out


def _yahoo_chart_payload() -> dict:
    ts = [1_700_000_000 + i * 86_400 for i in range(5)]
    return {
        'chart': {
            'result': [
                {
                    'timestamp': ts,
                    'indicators': {'quote': [{'close': [30.0, 35.0, 40.0, 45.0, 10.0]}]},
                    'meta': {},
                },
            ],
        },
    }


@unittest.skipUnless(_upstream_ready(), 'vendor trader-exit missing')
class TaBaratoTicketTests(unittest.TestCase):
    def test_large_drop_without_fundamentals_not_drop_radar(self):
        out = build_ta_barato_ticket(_long_item(), side='buy', operation_params=_structure_params())
        self.assertFalse(out.get('ok'))
        self.assertNotEqual(out.get('reason'), 'DROP_BELOW_RADAR_THRESHOLD')

    def test_sell_is_long_only_no_sec(self):
        with patch('ta_barato_fundamentals.evaluate_fundamentals') as evaluate:
            with patch('ta_barato_fundamentals._fetch_companyfacts') as fetch_cf:
                out = build_ta_barato_ticket(
                    _short_item(),
                    side='sell',
                    operation_params=_operation_params(),
                )
        self.assertEqual(out, {'ok': False, 'reason': 'TB_LONG_ONLY'})
        evaluate.assert_not_called()
        fetch_cf.assert_not_called()

    def test_history_params_unset_skips_yahoo(self):
        item = _long_item()
        scanner = MagicMock()
        base = __import__('datetime').date(2024, 3, 31)
        cf = _companyfacts(_eps_quarters(base, eps=2.0))
        p_facts, p_ua = _facts_patches()
        with p_facts, p_ua, patch('original.load_original') as load_orig:
            load_orig.return_value = MagicMock(scanner=scanner)
            with patch('ta_barato_fundamentals._resolve_payload', return_value=cf):
                out = build_ta_barato_ticket(item, side='buy', operation_params=_params_history_unset())
        scanner.yahoo_get.assert_not_called()
        self.assertFalse(out.get('ok'))
        self.assertEqual(out.get('reason'), 'TB_HISTORY_PARAMS_UNSET')

    def test_history_insufficient(self):
        from datetime import date

        base = date(2024, 3, 31)
        cf = _companyfacts(_eps_quarters(base, eps=2.0))
        bars = _daily_bars([('2022-12-31', 40.0), ('2023-12-31', 50.0)])
        p_facts, p_ua = _facts_patches()
        with p_facts, p_ua:
            with patch('market_opportunities._tb_history_bars_from_scanner', return_value=bars):
                with patch('market_opportunities._sec_fetcher', return_value=MagicMock()):
                    with patch('ta_barato_fundamentals._resolve_payload', return_value=cf):
                        out = build_ta_barato_ticket(
                            _item_entry(_long_item(), 20.0),
                            side='buy',
                            operation_params=_operation_params(tb_history_min_points=5),
                        )
        self.assertFalse(out.get('ok'))
        self.assertEqual(out.get('reason'), 'TB_HISTORY_INSUFFICIENT')
        self.assertIn('factors', out)

    def test_buy_ok_with_entry_stop_target(self):
        fundamentals = {
            'reason': '',
            'factors': {'pe': {'value': 2.5}, 'history_pe': {'value': 5.0}},
        }
        with patch('market_opportunities._evaluate_tb_fundamentals', return_value=fundamentals):
            out = build_ta_barato_ticket(
                _long_item(),
                side='buy',
                operation_params=_operation_params(),
            )
        self.assertTrue(out.get('ok'), out)
        ticket = out['ticket']
        self.assertEqual(ticket['strategy_key'], 'ta_barato')
        self.assertEqual(ticket['side'], 'buy')
        self.assertEqual(ticket['levels_source'], 'structure_1h')
        self.assertLess(ticket['ticket_stop'], ticket['ticket_entry'])
        self.assertGreater(ticket['ticket_target'], ticket['ticket_entry'])

    def test_non_us_equity_buy_unavailable(self):
        item = {**_long_item(), 'market': 'B3_EQUITY', 'symbol': 'PETR4'}
        with patch('ta_barato_fundamentals.evaluate_fundamentals') as evaluate:
            out = build_ta_barato_ticket(item, side='buy', operation_params=_operation_params())
        evaluate.assert_not_called()
        self.assertEqual(out, {'ok': False, 'reason': 'MARKET_FUNDAMENTALS_UNAVAILABLE'})

    def test_unset_structure_params_after_fundamentals(self):
        hist = _daily_bars([('2020-12-31', 10.0), ('2023-12-31', 10.0)])
        with patch(
            'ta_barato_fundamentals.evaluate_fundamentals',
            return_value={'reason': '', 'factors': {}},
        ):
            with patch('market_opportunities._tb_history_bars_from_scanner', return_value=hist):
                out = build_ta_barato_ticket(
                    _long_item(),
                    side='buy',
                    operation_params={**_full_params(), 'structure_detector': 'zigzag'},
                )
        self.assertFalse(out.get('ok'))
        self.assertIn(
            out.get('reason'),
            ('STRUCTURE_PARAMS_UNSET', 'STRUCTURE_ZIGZAG_M_UNSET', 'STRUCTURE_ATR_K_UNSET'),
        )

    def test_inspect_stays_shadow_orders_sent_zero(self):
        screen = inspect(_long_item())
        self.assertEqual(screen['orders_sent'], 0)
        self.assertEqual(screen['mode'], 'SHADOW_ONLY')


if __name__ == '__main__':
    unittest.main()