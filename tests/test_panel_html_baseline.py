"""N71.0 — SSR HTML size baselines for main panel routes (empty bundle).

Ceilings allow modest growth; update docs/PANEL-HTML-BASELINE.md when raising intentionally.
"""
from __future__ import annotations

import unittest

from panel_ops_html import (
    render_backtest_page,
    render_central_page,
    render_performance_page,
    render_signals_page,
)

# Measured 2026-12-03 (post-#96); UTF-8 bytes and line counts, empty/minimal bundle.
_BASELINE_BYTES = {
    'central': 15_531,
    'sinais': 20_488,
    'performance': 14_440,
    'backtest': 16_271,
}
_GROWTH_SLACK = 1.25  # fail if empty SSR grows more than 25% without updating baseline doc.


def _measure(html: str) -> tuple[int, int]:
    raw = html.encode('utf-8')
    return len(raw), html.count('\n') + 1


class PanelHtmlBaselineTests(unittest.TestCase):
    def _assert_under_ceiling(self, label: str, html: str) -> None:
        nbytes, nlines = _measure(html)
        ceiling = int(_BASELINE_BYTES[label] * _GROWTH_SLACK)
        self.assertLessEqual(
            nbytes,
            ceiling,
            msg=f'{label} SSR {nbytes} bytes > ceiling {ceiling} (baseline {_BASELINE_BYTES[label]})',
        )
        self.assertGreater(nbytes, 1000, msg=f'{label} suspiciously small ({nbytes} bytes)')

    def test_baseline_central_empty(self):
        self._assert_under_ceiling('central', render_central_page({'signals': []}, {}))

    def test_baseline_sinais_empty(self):
        bundle = {
            'signals': [],
            'copy': {
                'preapproval': {'queue': []},
                'collective2': {'approved_ids': []},
            },
        }
        self._assert_under_ceiling('sinais', render_signals_page(bundle))

    def test_baseline_performance_empty(self):
        perf = {
            'pnl_label': 'gross_unverified_costs',
            'orders_included': 0,
            'strategies': [],
            'source': 'ledger_confirmed_fills',
        }
        self._assert_under_ceiling('performance', render_performance_page(perf))

    def test_baseline_backtest_empty(self):
        self._assert_under_ceiling('backtest', render_backtest_page({}))