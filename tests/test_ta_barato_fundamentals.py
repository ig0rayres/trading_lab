"""N103.2 — Tá Barato fundamentals (offline, injected SEC/Yahoo data)."""
from __future__ import annotations

import math
import os
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from ta_barato_fundamentals import evaluate_fundamentals  # noqa: E402


def _q_fact(start: str, end: str, val: float, form: str = '10-Q', filed: str | None = None) -> dict:
    return {
        'start': start,
        'end': end,
        'val': val,
        'form': form,
        'filed': filed or end,
        'accn': '0001',
        'fy': int(end[:4]),
        'fp': 'Q1',
    }


def _annual(start: str, end: str, val: float, filed: str | None = None) -> dict:
    return {
        'start': start,
        'end': end,
        'val': val,
        'form': '10-K',
        'filed': filed or end,
        'accn': '0001',
    }


def _instant(end: str, val: float, unit: str = 'USD') -> dict:
    return {'end': end, 'val': val, 'form': '10-K', 'filed': end, 'accn': '0001', 'unit': unit}


def _eps_quarters(base_end: date, eps: float = 1.0, count: int = 16) -> list[dict]:
    out = []
    for i in range(count):
        end_d = base_end - timedelta(days=90 * i)
        start_d = end_d - timedelta(days=88)
        out.append(_q_fact(start_d.isoformat(), end_d.isoformat(), eps))
    return out


def _companyfacts(eps_quarters: list[dict], extras: dict | None = None) -> dict:
    ni_quarters = []
    for q in eps_quarters:
        ni_quarters.append({**q, 'val': q['val'] * 1e9})
    gaap = {
        'EarningsPerShareDiluted': {'units': {'USD/shares': eps_quarters}},
        'Revenues': {'units': {'USD': ni_quarters}},
        'NetIncomeLoss': {
            'units': {
                'USD': ni_quarters
                + [
                    _annual('2023-01-01', '2023-12-31', 4e9),
                    _annual('2022-01-01', '2022-12-31', 3e9),
                    _annual('2021-01-01', '2021-12-31', 2e9),
                ],
            },
        },
        'StockholdersEquity': {
            'units': {
                'USD': [
                    _instant('2023-12-31', 50e9),
                    _instant('2022-12-31', 45e9),
                    _instant('2021-12-31', 40e9),
                ],
            },
        },
        'CommonStockSharesOutstanding': {
            'units': {
                'shares': [
                    _instant('2023-12-31', 1e9, 'shares'),
                    _instant('2022-12-31', 1e9, 'shares'),
                    _instant('2021-12-31', 1e9, 'shares'),
                ],
            },
        },
        'CommonStockDividendsPerShareDeclared': {
            'units': {'USD/shares': [_annual('2023-01-01', '2023-12-31', 0.5)]},
        },
        'LongTermDebt': {'units': {'USD': [_annual('2023-01-01', '2023-12-31', 10e9)]}},
        'LongTermDebtCurrent': {'units': {'USD': [_annual('2023-01-01', '2023-12-31', 1e9)]}},
        'ShortTermBorrowings': {'units': {'USD': [_annual('2023-01-01', '2023-12-31', 0.5e9)]}},
        'CashAndCashEquivalents': {'units': {'USD': [_annual('2023-01-01', '2023-12-31', 5e9)]}},
        'EarningsBeforeInterestTaxesDepreciationAndAmortization': {
            'units': {'USD': [_annual('2023-01-01', '2023-12-31', 8e9)]},
        },
        'NetCashProvidedByUsedInOperatingActivities': {
            'units': {'USD': [_annual('2023-01-01', '2023-12-31', 12e9)]},
        },
        'PaymentsToAcquirePropertyPlantAndEquipment': {
            'units': {'USD': [_annual('2023-01-01', '2023-12-31', 2e9)]},
        },
    }
    if extras:
        gaap.update(extras)
    return {'entityName': 'Test Co', 'cik': '320193', 'facts': {'us-gaap': gaap}}


def _daily_bars(closes: list[tuple[str, float]]) -> list[dict]:
    return [{'date': d, 'close': c} for d, c in closes]


def _full_params(**overrides) -> dict:
    base = {
        'tb_pe_max': 50.0,
        'tb_pb_max': 50.0,
        'tb_dy_min': 0.001,
        'tb_roe_min': 0.01,
        'tb_net_debt_ebitda_max': 10.0,
        'tb_net_debt_equity_max': 10.0,
        'tb_dcf_discount_rate': 0.12,
        'tb_dcf_growth': 0.03,
        'tb_dcf_margin_of_safety': 0.2,
        'tb_history_window': '5y',
        'tb_history_min_points': 1,
        'tb_history_stat': 'mean',
        'tb_history_discount': 0.5,
    }
    base.update(overrides)
    return base


class TestEvaluateFundamentals(unittest.TestCase):
    def setUp(self):
        self._ua_patch = patch(
            'ta_barato_fundamentals._facts_api',
            wraps=None,
        )
        from original import load_analyst

        root = os.environ.get('UPSTREAM_DIR', '/home/igor/cursor/trading-lab/vendor/day-trader-skill')
        analyst = load_analyst(root)
        self.facts = analyst.facts
        patcher = patch('ta_barato_fundamentals._facts_api', return_value=self.facts)
        self.addCleanup(patcher.stop)
        patcher.start()
        self.ua_patcher = patch.object(self.facts, 'user_agent', return_value='Test User test@example.com')
        self.addCleanup(self.ua_patcher.stop)
        self.ua_patcher.start()

    def test_sec_user_agent_missing_skips_fetcher(self):
        self.ua_patcher.stop()
        with patch.object(self.facts, 'user_agent', return_value=None):
            fetcher = unittest.mock.Mock()
            out = evaluate_fundamentals(
                'AAPL',
                100.0,
                _full_params(),
                fetcher=fetcher,
            )
        self.assertEqual(out['reason'], 'SEC_USER_AGENT_MISSING')
        fetcher.assert_not_called()

    def test_pe_when_eps_and_price_present(self):
        base = date(2024, 3, 31)
        cf = _companyfacts(_eps_quarters(base, eps=2.0))
        out = evaluate_fundamentals(
            'TST',
            20.0,
            {'tb_pe_max': 100.0},
            companyfacts=cf,
            fetcher=unittest.mock.Mock(),
        )
        self.assertIn('pe', out['factors'])
        pe_val = out['factors']['pe'].get('value')
        self.assertIsNotNone(pe_val)
        self.assertTrue(math.isfinite(pe_val))
        self.assertAlmostEqual(pe_val, 2.5, places=1)

    def test_missing_ebitda_reason(self):
        base = date(2024, 3, 31)
        cf = _companyfacts(_eps_quarters(base))
        cf['facts']['us-gaap'].pop('EarningsBeforeInterestTaxesDepreciationAndAmortization')
        out = evaluate_fundamentals(
            'TST',
            50.0,
            _full_params(),
            companyfacts=cf,
            fetcher=unittest.mock.Mock(),
            price_bars=_daily_bars([('2023-12-31', 50.0), ('2024-03-31', 50.0)]),
        )
        self.assertEqual(out['reason'], 'MISSING_EBITDA')

    def test_history_insufficient(self):
        base = date(2024, 3, 31)
        cf = _companyfacts(_eps_quarters(base))
        bars = _daily_bars([('2022-12-31', 40.0), ('2023-12-31', 50.0)])
        out = evaluate_fundamentals(
            'TST',
            50.0,
            _full_params(tb_history_min_points=5),
            companyfacts=cf,
            fetcher=unittest.mock.Mock(),
            price_bars=bars,
        )
        self.assertEqual(out['reason'], 'TB_HISTORY_INSUFFICIENT')

    def test_all_cuts_pass_empty_reason(self):
        base = date(2024, 3, 31)
        cf = _companyfacts(_eps_quarters(base, eps=2.0))
        bars = _daily_bars(
            [
                ('2020-12-31', 30.0),
                ('2021-12-31', 35.0),
                ('2022-12-31', 40.0),
                ('2023-12-31', 45.0),
                ('2024-03-31', 10.0),
            ],
        )
        out = evaluate_fundamentals(
            'TST',
            20.0,
            _full_params(),
            companyfacts=cf,
            fetcher=unittest.mock.Mock(),
            price_bars=bars,
        )
        self.assertEqual(out['reason'], '')

    def test_fetcher_used_when_companyfacts_omitted(self):
        base = date(2024, 3, 31)
        cf = _companyfacts(_eps_quarters(base))
        calls = []

        def fetch(url):
            calls.append(url)
            return cf

        fetcher = type('F', (), {'json': staticmethod(fetch)})()
        with patch.object(self.facts, 'ticker_ciks', return_value={'TST': ('0000320193', 'Test')}):
            evaluate_fundamentals('TST', 20.0, {'tb_pe_max': 100.0}, fetcher=fetcher)
        self.assertTrue(calls)


class TestLoadAnalyst(unittest.TestCase):
    def test_load_original_without_analyst_in_scripts(self):
        from original import SCRIPTS, load_analyst, load_original

        self.assertNotIn('analyst', SCRIPTS)
        root = os.environ.get('UPSTREAM_DIR', '/home/igor/cursor/trading-lab/vendor/day-trader-skill')
        if not (Path(root) / 'trader-entry' / 'entry.py').is_file():
            self.skipTest('vendor missing')
        load_original(root)
        analyst = load_analyst(root)
        for name in ('user_agent', 'facts_for', 'periods', 'series', 'analyse', 'ticker_ciks'):
            self.assertTrue(callable(getattr(analyst.facts, name, None)))


if __name__ == '__main__':
    unittest.main()