"""N100.1 — strategy phase selector on /estrategias."""
from __future__ import annotations

import json
import os
import re
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.request import urlopen

from v4_web_dashboard import make_handler

from test_panel_triggers import (
    _default_store,
    _get,
    _memory_connect,
    _patch,
)

_CATALOG_FIXTURE = [
    {
        'strategy_key': 'momentum',
        'phase': 'research',
        'paper_allowed': False,
        'promotion': 'operator_only',
    },
    {
        'strategy_key': 'orb',
        'phase': 'shadow',
        'paper_allowed': False,
        'promotion': 'operator_only',
    },
    {
        'strategy_key': 'mean_reversion',
        'phase': 'research',
        'paper_allowed': False,
        'promotion': 'operator_only',
    },
]


class StrategyPhaseControlTests(unittest.TestCase):
    def setUp(self):
        self._ledger_env = patch.dict(os.environ, {'LEDGER_DATABASE_URL': 'postgres://test'}, clear=False)
        self._ledger_env.start()
        self._catalog_patch = patch(
            'strategy_catalog.list_strategy_states',
            return_value=_CATALOG_FIXTURE,
        )
        self._catalog_patch.start()

    def tearDown(self):
        self._catalog_patch.stop()
        self._ledger_env.stop()

    def _server(self, store=None):
        store = store or _default_store()
        handler = make_handler(
            Path('/tmp'),
            token=None,
            operator_session='op-session-token',
            connect_factory=_memory_connect(store),
        )
        server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = 'http://127.0.0.1:' + str(server.server_port)
        return server, thread, base, store

    def _shutdown(self, server, thread):
        server.shutdown()
        server.server_close()
        thread.join(3)

    def test_each_row_posts_phase_patch(self):
        server, thread, base, _store = self._server()
        try:
            with urlopen(_get(base + '/estrategias', session='op-session-token'), timeout=3) as resp:
                html = resp.read().decode('utf-8')
            self.assertIn('/api/strategies/', html)
            self.assertIn('patchStrategyPhase', html)
            self.assertIn('JSON.stringify({phase', html)
            self.assertNotIn('Promoção de fase: somente operador (fora deste menu)', html)
        finally:
            self._shutdown(server, thread)

    def test_never_paper_key_hides_paper_phases(self):
        from panel_ops_html import _strategy_phase_select_html

        locked = _strategy_phase_select_html('orb', 'shadow', never_paper_keys=frozenset({'orb'}))
        self.assertNotIn('value="paper_limited"', locked)
        self.assertNotIn('value="paper_validated"', locked)
        self.assertIn('value="shadow" selected', locked)
        open_ = _strategy_phase_select_html('orb', 'shadow', never_paper_keys=frozenset())
        self.assertIn('value="paper_limited"', open_)

    def test_never_paper_empty_shows_paper_phases_for_mean_reversion(self):
        server, thread, base, _store = self._server()
        try:
            with urlopen(_get(base + '/estrategias', session='op-session-token'), timeout=3) as resp:
                html = resp.read().decode('utf-8')
            block = re.search(
                r'data-strategy-key="mean_reversion"[^>]*>.*?</select>',
                html,
                flags=re.DOTALL,
            )
            self.assertIsNotNone(block, 'mean_reversion phase select missing')
            select_html = block.group(0)
            self.assertIn('value="paper_limited"', select_html)
            self.assertIn('value="paper_validated"', select_html)
        finally:
            self._shutdown(server, thread)

    def test_patch_audits_and_sends_no_order(self):
        store = _default_store()
        server, thread, base, _store = self._server(store=store)
        try:
            req = _patch(
                base + '/api/strategies/momentum',
                {'phase': 'shadow'},
                session='op-session-token',
            )
            with urlopen(req, timeout=3) as response:
                body = json.load(response)
            self.assertEqual(body['strategy_key'], 'momentum')
            self.assertEqual(body['phase'], 'shadow')
            self.assertEqual(store['strategy_states']['momentum']['phase'], 'shadow')
            self.assertEqual(len(store['trigger_changes']), 1)
            audit = store['trigger_changes'][0]
            self.assertEqual(audit['field_name'], 'phase')
            self.assertEqual(audit['target_table'], 'strategy_states')
            self.assertEqual(store['paper_orders'], [])
        finally:
            self._shutdown(server, thread)