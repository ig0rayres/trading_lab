import json
import os
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from http.cookiejar import CookieJar
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

import dashboard_login as dl
from v4_web_dashboard import build_snapshot, make_handler, render_page


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class DashboardTests(unittest.TestCase):
    def test_empty_data_never_invents_pnl(self):
        with tempfile.TemporaryDirectory() as d:
            result = build_snapshot(d)
            self.assertIsNone(result['realized_gross_pnl_usd'])
            self.assertFalse(result['operational_acceptance'])
            self.assertEqual(result['execution_state'], 'READ_ONLY_NO_ORDER_SUBMISSION')
            self.assertIn('shadow_vs_paper', result)
            self.assertIn('kill_switch_on', result)
            self.assertIn('command_panel', result)
            cp = result['command_panel']
            self.assertEqual(cp['schema_version'], 'command-panel-v1')
            self.assertIn('strategy_catalog', cp)
            self.assertIn('opportunities', cp)
            self.assertIn('ta_barato_shadow', cp)
            self.assertEqual(cp['ta_barato_shadow']['upstream_formula'], 'LAB_SHADOW')

    def test_html_escapes_data(self):
        with tempfile.TemporaryDirectory() as d:
            data = build_snapshot(d)
            data['limitations'] = ['<script>alert(1)</script>']
            page = render_page(data)
            self.assertNotIn('<script>', page)
            self.assertIn('&lt;script&gt;', page)

    def test_http_read_only_contract(self):
        with tempfile.TemporaryDirectory() as d:
            server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(Path(d)))
            task = threading.Thread(target=server.serve_forever, daemon=True)
            task.start()
            base = 'http://127.0.0.1:' + str(server.server_port)
            try:
                with urlopen(base + '/api/status', timeout=3) as response:
                    data = json.load(response)
                    self.assertFalse(data['operational_acceptance'])
                with self.assertRaises(HTTPError) as caught:
                    urlopen(Request(base + '/', data=b'{}', method='POST'), timeout=3)
                self.assertEqual(caught.exception.code, 405)
            finally:
                server.shutdown()
                server.server_close()
                task.join(3)

class DashboardAuthenticationTests(unittest.TestCase):
    def test_token_protects_status_and_liveness(self):
        with tempfile.TemporaryDirectory() as d:
            server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(Path(d), 'sample-token-' + 'x' * 30))
            task = threading.Thread(target=server.serve_forever, daemon=True)
            task.start()
            base = 'http://127.0.0.1:' + str(server.server_port)
            try:
                for route in ('/api/status', '/', '/healthz'):
                    with self.assertRaises(HTTPError) as err:
                        urlopen(base + route, timeout=3)
                    self.assertEqual(err.exception.code, 401)
                req = Request(base + '/api/status', headers={'Authorization': 'Bearer sample-token-' + 'x' * 30})
                with urlopen(req, timeout=3) as response:
                    self.assertEqual(json.load(response)['execution_state'], 'READ_ONLY_NO_ORDER_SUBMISSION')
            finally:
                server.shutdown()
                server.server_close()
                task.join(3)

    def test_research_manifest_does_not_claim_execution(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / 'v4'
            folder.mkdir()
            (folder / 'v4_manifest.json').write_text(json.dumps({'schema_version':'v4-once-1',
                'status':'PARTIAL_OR_BLOCKED','orders_sent':0,'market_count':2}))
            result = build_snapshot(d)
            self.assertEqual(result['research_cycle']['status'], 'INCOMPLETE')
            self.assertFalse(result['research_cycle']['trusted'])
            self.assertFalse(result['operational_acceptance'])


class DashboardLoginPostTests(unittest.TestCase):
    _OP_PASSWORD = 'unit-test-panel-password'

    def _post_login(self, base, password, *, session='panel-secret'):
        data = ('password=' + password).encode('utf-8')
        req = Request(
            base + '/api/login',
            data=data,
            headers={'Content-Type': 'application/x-www-form-urlencoded'},
            method='POST',
        )
        opener = build_opener(_NoRedirect)
        try:
            raw = opener.open(req, timeout=3)
        except HTTPError as resp:
            return resp

        class _LoginResponse:
            def __init__(self, http_resp):
                self.code = http_resp.getcode()
                self.headers = http_resp.headers

        try:
            return _LoginResponse(raw)
        finally:
            raw.close()

    def test_login_success_sets_trading_lab_session_cookie(self):
        env = {
            'DASHBOARD_OPERATOR_SESSION': 'panel-secret',
            'DASHBOARD_OPERATOR_PASSWORD': self._OP_PASSWORD,
        }
        with patch.dict(os.environ, env, clear=False):
            with tempfile.TemporaryDirectory() as d:
                server = ThreadingHTTPServer(
                    ('127.0.0.1', 0),
                    make_handler(Path(d), operator_session='panel-secret'),
                )
                task = threading.Thread(target=server.serve_forever, daemon=True)
                task.start()
                base = 'http://127.0.0.1:' + str(server.server_port)
                try:
                    resp = self._post_login(base, self._OP_PASSWORD)
                    self.assertEqual(resp.code, 303)
                    self.assertIn(
                        'trading_lab_session=panel-secret',
                        resp.headers.get('Set-Cookie') or '',
                    )
                finally:
                    server.shutdown()
                    server.server_close()
                    task.join(3)

    def test_wrong_password_does_not_set_cookie(self):
        env = {
            'DASHBOARD_OPERATOR_SESSION': 'panel-secret',
            'DASHBOARD_OPERATOR_PASSWORD': self._OP_PASSWORD,
        }
        with patch.dict(os.environ, env, clear=False):
            with tempfile.TemporaryDirectory() as d:
                server = ThreadingHTTPServer(
                    ('127.0.0.1', 0),
                    make_handler(Path(d), operator_session='panel-secret'),
                )
                task = threading.Thread(target=server.serve_forever, daemon=True)
                task.start()
                base = 'http://127.0.0.1:' + str(server.server_port)
                try:
                    resp = self._post_login(base, 'wrong-password-value')
                    self.assertEqual(resp.code, 200)
                    self.assertIsNone(resp.headers.get('Set-Cookie'))
                finally:
                    server.shutdown()
                    server.server_close()
                    task.join(3)

    def test_missing_password_env_returns_503(self):
        env = {'DASHBOARD_OPERATOR_SESSION': 'panel-secret'}
        with patch.dict(os.environ, env, clear=True):
            with tempfile.TemporaryDirectory() as d:
                server = ThreadingHTTPServer(
                    ('127.0.0.1', 0),
                    make_handler(Path(d), operator_session='panel-secret'),
                )
                task = threading.Thread(target=server.serve_forever, daemon=True)
                task.start()
                base = 'http://127.0.0.1:' + str(server.server_port)
                try:
                    resp = self._post_login(base, self._OP_PASSWORD)
                    self.assertEqual(resp.code, 503)
                finally:
                    server.shutdown()
                    server.server_close()
                    task.join(3)

    def test_empty_password_returns_400(self):
        env = {
            'DASHBOARD_OPERATOR_SESSION': 'panel-secret',
            'DASHBOARD_OPERATOR_PASSWORD': self._OP_PASSWORD,
        }
        with patch.dict(os.environ, env, clear=False):
            with tempfile.TemporaryDirectory() as d:
                server = ThreadingHTTPServer(
                    ('127.0.0.1', 0),
                    make_handler(Path(d), operator_session='panel-secret'),
                )
                task = threading.Thread(target=server.serve_forever, daemon=True)
                task.start()
                base = 'http://127.0.0.1:' + str(server.server_port)
                try:
                    resp = self._post_login(base, '   ')
                    self.assertEqual(resp.code, 400)
                finally:
                    server.shutdown()
                    server.server_close()
                    task.join(3)

    def test_lockout_blocks_after_failed_attempts_until_expiry(self):
        clock = [0.0]

        def now():
            return clock[0]

        dl.install_process_lockout_for_tests(dl.LoginLockoutState(now_fn=now))
        self.addCleanup(dl.reset_process_lockout_for_tests)
        env = {
            'DASHBOARD_OPERATOR_SESSION': 'panel-secret',
            'DASHBOARD_OPERATOR_PASSWORD': self._OP_PASSWORD,
            'DASHBOARD_LOGIN_MAX_ATTEMPTS': '2',
            'DASHBOARD_LOGIN_LOCKOUT_SEC': '60',
        }
        with patch.dict(os.environ, env, clear=False):
            with tempfile.TemporaryDirectory() as d:
                server = ThreadingHTTPServer(
                    ('127.0.0.1', 0),
                    make_handler(Path(d), operator_session='panel-secret'),
                )
                task = threading.Thread(target=server.serve_forever, daemon=True)
                task.start()
                base = 'http://127.0.0.1:' + str(server.server_port)
                try:
                    self._post_login(base, 'bad-1')
                    self._post_login(base, 'bad-2')
                    locked = self._post_login(base, self._OP_PASSWORD)
                    self.assertEqual(locked.code, 200)
                    self.assertIsNone(locked.headers.get('Set-Cookie'))
                    clock[0] = 61.0
                    ok = self._post_login(base, self._OP_PASSWORD)
                    self.assertEqual(ok.code, 303)
                finally:
                    server.shutdown()
                    server.server_close()
                    task.join(3)
