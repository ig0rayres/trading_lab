"""N97 verifier gap fixes — default bars_for path, band, defer, TTL."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import c2_demo_ingest as c2ingest
import operation_params as op
import tradingview_worker as tvw
from signal_copy import signal_ttl_errors
from timesfm_scan import _forecast_row, forecast_band_for_symbol


def _bar(h: float, low: float, c: float) -> dict[str, float]:
    return {'h': h, 'l': low, 'c': c}


def _equity_payload(symbol: str = 'AAPL') -> dict:
    return {
        'points': [
            {'high': 11.0, 'low': 9.0, 'close': 10.0},
            {'high': 12.0, 'low': 10.0, 'close': 11.0},
        ],
    }


class DefaultBarsPathTests(unittest.TestCase):
    def test_worker_bars_for_symbol_uses_market_and_bars_for_signature(self):
        with patch('timesfm_series.bars_for') as mock_bf:
            mock_bf.return_value = ([{'h': 11.0, 'l': 9.0, 'c': 10.0}], None)
            bars = tvw._bars_for_symbol('AAPL', market='US_EQUITY')
        mock_bf.assert_called_once()
        market, symbol = mock_bf.call_args.args[:2]
        self.assertEqual(market, 'US_EQUITY')
        self.assertEqual(symbol, 'AAPL')
        self.assertEqual(bars[0]['c'], 10.0)

    def test_c2_default_bars_for_uses_market_and_bars_for_signature(self):
        with patch('timesfm_series.bars_for') as mock_bf:
            mock_bf.return_value = ([_bar(11, 10, 10.5)], None)
            bars = c2ingest._default_bars_for('MSFT', market='US_EQUITY')
        mock_bf.assert_called_once()
        market, symbol = mock_bf.call_args.args[:2]
        self.assertEqual(market, 'US_EQUITY')
        self.assertEqual(symbol, 'MSFT')
        self.assertEqual(bars[0]['c'], 10.5)


class ForecastSnapshotBarsTests(unittest.TestCase):
    def test_forecast_row_stores_compact_ohlc_bars(self):
        bars = [_bar(11, 10, 10.5), _bar(12, 11, 11.5)]
        row = _forecast_row(
            {'market': 'US_EQUITY', 'symbol': 'AAPL'},
            [10.5, 11.5],
            {'point': [11.0], 'q10': [9.5], 'q90': [12.0]},
            bars=bars,
        )
        self.assertIn('bars', row)
        self.assertEqual(row['bars'][0]['h'], 11.0)
        self.assertEqual(row['bars'][0]['l'], 10.0)
        self.assertEqual(row['bars'][0]['c'], 10.5)


class ComposeBandFromSnapshotTests(unittest.TestCase):
    def test_forecast_band_helper_reads_snapshot(self):
        snap = {
            'status': 'OK',
            'forecasts': [
                {
                    'symbol': 'AAPL',
                    'stop_ref': 90.0,
                    'q90_max': 105.0,
                },
            ],
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'timesfm_forecasts_latest.json').write_text(
                json.dumps(snap),
                encoding='utf-8',
            )
            with patch.dict(os.environ, {'DASHBOARD_ROOT': str(root)}, clear=False):
                ref, q90 = forecast_band_for_symbol(root, 'AAPL')
            self.assertEqual(ref, 90.0)
            self.assertEqual(q90, 105.0)


class SignalTtlFetchBudgetTests(unittest.TestCase):
    def test_needs_levels_rejected_when_ttl_remaining_under_fetch_budget(self):
        now = datetime(2026, 1, 1, 12, 0, 21, tzinfo=timezone.utc)
        sent = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        sig = {
            'sent_at_utc': sent.isoformat(),
            'ttl_seconds': 30,
            'needs_levels': True,
        }
        errs = signal_ttl_errors(sig, now=now)
        self.assertEqual(errs, ['EXPIRED_OR_FUTURE_SIGNAL'])

    def test_needs_levels_allowed_when_ttl_remaining_equals_fetch_budget(self):
        now = datetime(2026, 1, 1, 12, 0, 20, tzinfo=timezone.utc)
        sent = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        sig = {
            'sent_at_utc': sent.isoformat(),
            'ttl_seconds': 30,
            'needs_levels': True,
        }
        errs = signal_ttl_errors(sig, now=now)
        self.assertEqual(errs, [])


class LegacyTimesfmManualDeferTests(unittest.TestCase):
    def test_timesfm_manual_with_stop_pct_discarded_not_repriced(self):
        from market_defer import defer_signal_record, release_deferred_when_open

        secret = 'z' * 32
        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'ALPACA_PAPER_TRADE': 'true',
            'ALPACA_BASE_URL': 'https://paper-api.alpaca.markets',
            'ALPACA_API_KEY': 'k',
            'ALPACA_SECRET_KEY': 's',
            'USD_BRL_REFERENCE': '5',
            'SIGNAL_COPY_SECRET': secret,
        }
        signal = {
            'provider': 'timesfm_manual',
            'signal_id': 'legacy-manual',
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'market': 'US_EQUITY',
            'entry': '100',
            'stop': '99',
            'target': '102',
            'quantity': 1,
            'ttl_seconds': 30,
            'strategy_key': 'signal_copy',
            'levels_source': 'timesfm_manual',
        }
        with tempfile.TemporaryDirectory() as d:
            queue = Path(d) / 'pending'
            queue.mkdir()
            defer_signal_record(queue, 'lm1', signal, stop_pct=1.25)
            with patch('market_defer.is_us_market_open', return_value=True):
                with patch('market_defer._fresh_price_us', return_value=(188.0, None)):
                    outcomes = release_deferred_when_open(queue, env=env)
            self.assertEqual(outcomes[0]['status'], 'discarded')
            self.assertEqual(outcomes[0]['reason'], 'STRUCTURE_PARAMS_UNSET')
            self.assertEqual(list(queue.glob('*.json')), [])


if __name__ == '__main__':
    unittest.main()