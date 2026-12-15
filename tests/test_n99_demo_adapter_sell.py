"""N99.5 / N98.10 — offline sell behaviour per G-MKT demo adapter.

Covers Clear simulated, OANDA practice, and Alpaca paper with injected openers
(no real HTTP). Documents adapter gaps (no bracket orders on demo submit, etc.).
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from urllib.request import Request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from demo_broker_adapters import (  # noqa: E402
    G_MKT_ADAPTER_PATH_ALPACA_PAPER,
    G_MKT_ADAPTER_PATH_CLEAR_SIMULATED,
    G_MKT_ADAPTER_PATH_OANDA_PRACTICE,
    build_demo_adapter,
)

STUB_CLEAR_BASE = 'https://simulator.clear.example'
STUB_CLEAR_KEY = 'stub-clear-key'
STUB_CLEAR_SECRET = 'stub-clear-secret'
STUB_OANDA_TOKEN = 'stub-oanda-token'
STUB_OANDA_ACCOUNT = 'stub-oanda-account-id'
MOCK_ORDER_ID = 'demo-sell-offline-n99'


def _clear_env(*, live: str = 'false') -> dict[str, str]:
    return {
        'LIVE_TRADING_ENABLED': live,
        'CLEAR_SIM_BASE_URL': STUB_CLEAR_BASE,
        'CLEAR_SIM_API_KEY': STUB_CLEAR_KEY,
        'CLEAR_SIM_API_SECRET': STUB_CLEAR_SECRET,
    }


def _oanda_env(*, live: str = 'false') -> dict[str, str]:
    return {
        'LIVE_TRADING_ENABLED': live,
        'OANDA_PRACTICE_API_TOKEN': STUB_OANDA_TOKEN,
        'OANDA_PRACTICE_ACCOUNT_ID': STUB_OANDA_ACCOUNT,
    }


def _alpaca_env(*, live: str = 'false') -> dict[str, str]:
    return {'LIVE_TRADING_ENABLED': live}


class _JsonResponse:
    def __init__(self, payload: dict) -> None:
        self._raw = json.dumps(payload).encode('utf-8')

    def read(self) -> bytes:
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def _fake_opener_factory(captured: list[dict]) -> object:
    def fake_urlopen(req: Request, timeout=None):  # noqa: ARG001
        body = json.loads(req.data.decode('utf-8')) if req.data else {}
        captured.append({'url': req.full_url, 'method': req.method, 'body': body})
        return _JsonResponse({'order_id': MOCK_ORDER_ID, 'id': MOCK_ORDER_ID, 'status': 'accepted'})

    return fake_urlopen


class N995DemoAdapterSellTests(unittest.TestCase):
    """Per-adapter sell wiring; orders_sent stays 0 at lab layer (adapter HTTP is mocked).

    Known gaps (ISS-010 / N29.5): demo submit_order is market-only (no bracket/stop/target);
    real Clear/OANDA/Alpaca homolog out of scope; fill reconciliation not exercised here.
    """

    def test_clear_simulated_sell_posts_side_in_json_body(self):
        captured: list[dict] = []
        adapter = build_demo_adapter(
            G_MKT_ADAPTER_PATH_CLEAR_SIMULATED,
            _clear_env(),
            opener=_fake_opener_factory(captured),
        )
        result = adapter.submit_order(symbol='ITUB4', side='sell', quantity=50)
        self.assertEqual(result['broker_order_id'], MOCK_ORDER_ID)
        self.assertEqual(len(captured), 1)
        post = captured[0]
        self.assertEqual(post['method'], 'POST')
        self.assertIn('/orders', post['url'])
        self.assertEqual(post['body']['side'], 'sell')
        self.assertEqual(post['body']['symbol'], 'ITUB4')
        self.assertEqual(post['body']['quantity'], 50)

    def test_oanda_practice_sell_uses_negative_units(self):
        captured: list[dict] = []
        adapter = build_demo_adapter(
            G_MKT_ADAPTER_PATH_OANDA_PRACTICE,
            _oanda_env(),
            opener=_fake_opener_factory(captured),
        )
        adapter.submit_order(symbol='EUR_USD', side='sell', quantity=1000)
        self.assertEqual(len(captured), 1)
        order = captured[0]['body']['order']
        self.assertEqual(order['units'], '-1000')
        self.assertEqual(order['instrument'], 'EUR_USD')

    def test_oanda_practice_buy_keeps_positive_units(self):
        captured: list[dict] = []
        adapter = build_demo_adapter(
            G_MKT_ADAPTER_PATH_OANDA_PRACTICE,
            _oanda_env(),
            opener=_fake_opener_factory(captured),
        )
        adapter.submit_order(symbol='EUR_USD', side='buy', quantity=500)
        self.assertEqual(captured[0]['body']['order']['units'], '500')

    def test_alpaca_paper_sell_passes_side(self):
        captured: list[dict] = []
        adapter = build_demo_adapter(
            G_MKT_ADAPTER_PATH_ALPACA_PAPER,
            _alpaca_env(),
            opener=_fake_opener_factory(captured),
        )
        adapter.submit_order(symbol='BTCUSD', side='sell', quantity=1)
        self.assertEqual(captured[0]['body']['side'], 'sell')
        self.assertEqual(captured[0]['body']['qty'], '1')

    def test_live_trading_enabled_blocks_each_adapter_before_http(self):
        captured: list[dict] = []
        opener = _fake_opener_factory(captured)
        cases = (
            (G_MKT_ADAPTER_PATH_CLEAR_SIMULATED, _clear_env(live='true'), 'PETR4'),
            (G_MKT_ADAPTER_PATH_OANDA_PRACTICE, _oanda_env(live='true'), 'USD_JPY'),
            (G_MKT_ADAPTER_PATH_ALPACA_PAPER, _alpaca_env(live='true'), 'ETHUSD'),
        )
        for path, env, symbol in cases:
            with self.subTest(adapter=path):
                captured.clear()
                adapter = build_demo_adapter(path, env, opener=opener)
                with self.assertRaises(RuntimeError) as ctx:
                    adapter.submit_order(symbol=symbol, side='sell', quantity=1)
                self.assertEqual(str(ctx.exception), 'LIVE_TRADING_ENABLED')
                self.assertEqual(captured, [])


if __name__ == '__main__':
    unittest.main()