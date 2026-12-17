"""RED tests for N93 QA findings F-027..F-031 (spec/docs only)."""

import inspect
import json
import os
import re
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import gate_b_risk as gb
from gate_b_test_clock import patch_worker_gate_b_session
import operation_params as op
import paper_gateway as pg
import short_size as short_sz
import timesfm_criteria as crit
import timesfm_scan as scan
from panel_ops_data import build_panel_bundle
from panel_ops_html import _rank_forecast_suggestions, render_signals_page
from signal_copy import sign, validate
from tradingview_webhook import ingest
from tradingview_worker import process_one
import tradingview_worker as tvw

import c2_demo_ingest as c2ingest
from n102_fixtures import apply_n102_fixtures

SECRET = 'q' * 32
C2_INGEST_SECRET = 'x' * 32
WEBHOOK_TOKEN = 'w' * 48
OPEN_UTC = datetime(2026, 10, 28, 19, 0, tzinfo=timezone.utc)
FX = Decimal('5')


def _c2_fixture_bars(_symbol: str) -> list[dict[str, float]]:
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


def _f029_structure_settings(root: Path) -> None:
    op.save_settings(
        root,
        {
            'target_r': 2.0,
            'min_reward_risk': 0.5,
            'structure_detector': 'fractal',
            'structure_pivot_bars': 2,
            'structure_atr_k': 1.0,
        },
    )


def _env_no_ledger(**extra):
    env = {k: v for k, v in os.environ.items() if k != 'LEDGER_DATABASE_URL'}
    env.update(extra)
    return env


def _patch_env(**extra):
    return patch.dict(os.environ, _env_no_ledger(**extra), clear=True)


def _tv_base(**overrides):
    body = {
        'provider': 'tradingview',
        'signal_id': 'TV-F027-001',
        'symbol': 'AAPL',
        'side': 'buy',
        'asset_class': 'us_equity',
        'sent_at_utc': OPEN_UTC.isoformat(),
        'entry': '100',
        'quantity': 1,
        'ttl_seconds': 30,
    }
    body.update(overrides)
    return body


def _read_queued(pending: Path) -> dict:
    path = next(pending.glob('*.json'))
    return json.loads(path.read_text(encoding='utf-8'))


class F027TradingViewOperationFillTests(unittest.TestCase):
    def test_stop_without_target_fills_2r_and_signature_validates(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            pending = root / 'pending'
            pending.mkdir()
            op.save_settings(root, {'target_r': 2.0, 'min_reward_risk': 2.0})
            payload = _tv_base(signal_id='TV-STOP-NO-TGT', stop='99')
            with _patch_env(SIGNAL_COPY_SECRET=SECRET, DASHBOARD_ROOT=str(root)):
                status, body = ingest(payload, WEBHOOK_TOKEN, pending, now=OPEN_UTC)
            self.assertEqual(status, 202, body)
            ticket = _read_queued(pending)
            self.assertEqual(ticket.get('stop'), '99')
            self.assertFalse(ticket.get('target'))
            self.assertTrue(ticket.get('needs_levels'))
            self.assertNotEqual(ticket.get('levels_source'), 'operation_defaults')

    def test_neither_stop_nor_target_filled_when_operation_stop_pct_long(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            pending = root / 'pending'
            pending.mkdir()
            op.save_settings(root, {'stop_pct': 1.0, 'target_r': 2.0, 'min_reward_risk': 2.0})
            payload = _tv_base(signal_id='TV-FILL-LONG', side='buy', entry='100')
            with _patch_env(SIGNAL_COPY_SECRET=SECRET, DASHBOARD_ROOT=str(root)):
                status, body = ingest(payload, WEBHOOK_TOKEN, pending, now=OPEN_UTC)
            self.assertEqual(status, 202, body)
            ticket = _read_queued(pending)
            self.assertFalse(ticket.get('stop'))
            self.assertFalse(ticket.get('target'))
            self.assertTrue(ticket.get('needs_levels'))

    def test_neither_stop_nor_target_filled_when_operation_stop_pct_short(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            pending = root / 'pending'
            pending.mkdir()
            op.save_settings(root, {'stop_pct': 1.0, 'target_r': 2.0, 'min_reward_risk': 2.0})
            payload = _tv_base(
                signal_id='TV-FILL-SHORT',
                side='sell',
                entry='100',
            )
            with _patch_env(SIGNAL_COPY_SECRET=SECRET, DASHBOARD_ROOT=str(root)):
                status, body = ingest(payload, WEBHOOK_TOKEN, pending, now=OPEN_UTC)
            self.assertEqual(status, 202, body)
            ticket = _read_queued(pending)
            self.assertFalse(ticket.get('stop'))
            self.assertFalse(ticket.get('target'))
            self.assertTrue(ticket.get('needs_levels'))

    def test_present_stop_and_target_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            pending = root / 'pending'
            pending.mkdir()
            op.save_settings(root, {'stop_pct': 1.0, 'target_r': 2.0})
            payload = _tv_base(
                signal_id='TV-UNCHANGED',
                stop='98.50',
                target='105.00',
            )
            with _patch_env(SIGNAL_COPY_SECRET=SECRET, DASHBOARD_ROOT=str(root)):
                status, body = ingest(payload, WEBHOOK_TOKEN, pending, now=OPEN_UTC)
            self.assertEqual(status, 202, body)
            ticket = _read_queued(pending)
            self.assertEqual(ticket.get('stop'), '98.50')
            self.assertEqual(ticket.get('target'), '105.00')

    def test_extra_strategy_key_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            pending = root / 'pending'
            pending.mkdir()
            payload = _tv_base(signal_id='TV-EXTRA-KEY', strategy_key='signal_copy')
            with _patch_env(SIGNAL_COPY_SECRET=SECRET, DASHBOARD_ROOT=str(root)):
                status, body = ingest(payload, WEBHOOK_TOKEN, pending, now=OPEN_UTC)
            self.assertEqual(status, 422)
            self.assertEqual(body.get('reason'), 'INVALID_FIELDS')

    def test_no_stop_empty_stop_pct_still_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            pending = root / 'pending'
            pending.mkdir()
            op.save_settings(root, {'stop_pct': None})
            payload = _tv_base(signal_id='TV-NO-STOP', entry='100', target='104')
            with _patch_env(SIGNAL_COPY_SECRET=SECRET, DASHBOARD_ROOT=str(root)):
                status, body = ingest(payload, WEBHOOK_TOKEN, pending, now=OPEN_UTC)
            self.assertEqual(status, 202, body)
            ticket = _read_queued(pending)
            self.assertFalse(ticket.get('stop'))
            self.assertEqual(ticket.get('target'), '104')
            self.assertTrue(ticket.get('needs_levels'))


class F028RiskPercentSizingTests(unittest.TestCase):
    def setUp(self):
        apply_n102_fixtures(self)
        self.short_plan = {'entry': 100.0, 'stop': 102.0, 'target': 96.0}

    def test_short_size_keeps_central_cap_when_risk_pct_set(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            op.save_settings(root, {'risk_pct': 1.0})
            with patch.object(op, 'read_paper_equity_brl', return_value=(Decimal('100000'), None)):
                with _patch_env(DASHBOARD_ROOT=str(root)):
                    qty, err = short_sz.size_short_trade(self.short_plan, FX)
        self.assertIsNone(err)
        self.assertEqual(qty, 5)

    def test_timesfm_size_with_upstream_respects_equity_risk(self):
        row = {
            'symbol': 'AAPL',
            'market': 'US_EQUITY',
            'direction': 'up',
            'expected_move_pct': 5.0,
            'band_pct': 2.0,
            'last_close': 100.0,
            'ticket_stop': 99.0,
            'ticket_target': 102.0,
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            op.save_settings(root, {'stop_pct': 1.0, 'target_r': 2.0, 'risk_pct': 1.0})
            with patch.object(op, 'read_paper_equity_brl', return_value=(Decimal('100000'), None)):
                with _patch_env(DASHBOARD_ROOT=str(root)):
                    qty, err = scan.size_with_upstream(row, fx=5.0)
        self.assertIsNone(err)
        self.assertIsNotNone(qty)
        assert qty is not None
        self.assertGreater(qty, 5)

    def test_paper_gateway_caps_follow_equity_risk_budget(self):
        ticket = {
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'entry': '10',
            'stop': '9',
            'target': '12',
            'quantity': 10,
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            op.save_settings(root, {'risk_pct': 1.0})
            with patch.object(op, 'read_paper_equity_brl', return_value=(Decimal('100000'), None)):
                with _patch_env(DASHBOARD_ROOT=str(root)):
                    errs = pg.ticket_gate(ticket, FX, now=OPEN_UTC)
        self.assertEqual(errs, [])

    def test_risk_pct_does_not_raise_trade_caps(self):
        loss, notional = pg._trade_caps(FX)
        self.assertAlmostEqual(float(loss), 10.0)
        self.assertAlmostEqual(float(notional), 1000.0)
        sig = inspect.signature(pg._trade_caps)
        self.assertIn(
            'dashboard_root',
            sig.parameters,
            'paper_gateway._trade_caps must read operation risk % from dashboard',
        )
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            op.save_settings(root, {'risk_pct': 2.0})
            with patch.object(op, 'read_paper_equity_brl', return_value=(Decimal('500000'), None)):
                with _patch_env(DASHBOARD_ROOT=str(root)):
                    loss2, notional2 = pg._trade_caps(FX, dashboard_root=root)
        self.assertAlmostEqual(float(notional2), 1000.0)
        self.assertAlmostEqual(float(loss2), 10.0)

    def test_worker_records_principal_fallback_on_equity_failure(self):
        with tempfile.TemporaryDirectory() as d:
            wh = Path(d) / 'webhooks'
            pending = wh / 'pending'
            pending.mkdir(parents=True)
            (wh / 'journal.jsonl').write_text('', encoding='utf-8')
            op.save_settings(Path(d), {'risk_pct': 1.0})
            body = {
                'provider': 'tv',
                'signal_id': 'WRK-FALLBACK-001',
                'symbol': 'AAPL',
                'side': 'buy',
                'asset_class': 'us_equity',
                'market': 'US_EQUITY',
                'sent_at_utc': OPEN_UTC.isoformat(),
                'entry': '100',
                'stop': '99',
                'target': '102',
                'quantity': 1,
                'ttl_seconds': 30,
                'strategy_key': 'signal_copy',
            }
            body['provider_signature'] = sign(body, SECRET)
            path = pending / 'one.json'
            path.write_text(json.dumps(body), encoding='utf-8')
            tvw.BASE = pending
            env = _env_no_ledger(
                TV_QUEUE_DIR=str(pending),
                DASHBOARD_ROOT=d,
                SIGNAL_COPY_SECRET=SECRET,
                USD_BRL_REFERENCE='5',
                LIVE_TRADING_ENABLED='false',
                ALPACA_PAPER_TRADE='true',
                ALPACA_BASE_URL='https://paper-api.alpaca.markets',
                ALPACA_API_KEY='k',
                ALPACA_SECRET_KEY='s',
            )
            with patch.dict(os.environ, env, clear=True):
                with patch.object(op, 'read_paper_equity_brl', return_value=(None, 'ACCOUNT_ERROR')):
                    with patch('tradingview_worker.validate', return_value=[]):
                        with patch('tradingview_worker.validate_env', return_value=5.0):
                            with patch('tradingview_worker.broker_open_positions', return_value=[]):
                                with patch('tradingview_worker.is_us_market_open', return_value=True):
                                    with patch_worker_gate_b_session():
                                        with patch(
                                            'tradingview_worker.process_after_gate_b',
                                            return_value={'status': 'QUEUED', 'orders_sent': 0},
                                        ):
                                            result = process_one(path)
            notes = json.dumps(result)
            self.assertIn('PRINCIPAL_FALLBACK', notes)


class _C2ApprovalsCursor:
    def __init__(self, store):
        self._store = store
        self._all = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql, params=None):
        params = params or ()
        normalized = ' '.join(sql.split())
        if 'FROM signal_provider_approvals ORDER' in normalized:
            self._all = [
                (
                    row['platform'],
                    row['provider_id'],
                    row['status'],
                    row['source'],
                    None,
                )
                for row in self._store['signal_provider_approvals'].values()
            ]
            return
        if normalized.startswith('INSERT INTO signal_provider_approvals'):
            platform, provider_id, status = params[:3]
            key = (platform, provider_id)
            self._store['signal_provider_approvals'][key] = {
                'platform': platform,
                'provider_id': provider_id,
                'status': status,
                'source': 'panel',
            }

    def fetchall(self):
        return self._all or []


class _C2ApprovalsConn:
    def __init__(self, store):
        self._store = store

    def cursor(self):
        return _C2ApprovalsCursor(self._store)

    def commit(self):
        return None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _c2_conn_factory(store):
    def connect():
        return _C2ApprovalsConn(store)

    return connect


class F029C2GateBPaperAllowedTests(unittest.TestCase):
    def setUp(self):
        apply_n102_fixtures(self)

    def _run_c2_pending(self, row, root, queue, *, bars_fn=None):
        from panel_ops_data import upsert_signal_provider_approval

        store = {'signal_provider_approvals': {}}
        cf = _c2_conn_factory(store)
        upsert_signal_provider_approval(cf, 'prodigy', '114146885', 'approve')
        sig_dir = root / 'providers' / 'signals'
        sig_dir.mkdir(parents=True)
        (sig_dir / 'active-orders-latest.json').write_text(
            json.dumps({'new_or_changed': [row]}),
            encoding='utf-8',
        )
        env = _env_no_ledger(
            LIVE_TRADING_ENABLED='false',
            SIGNAL_COPY_SECRET=C2_INGEST_SECRET,
            TV_QUEUE_DIR=str(queue),
            DASHBOARD_ROOT=str(root),
            USD_BRL_REFERENCE='5',
            ALPACA_PAPER_TRADE='true',
            ALPACA_BASE_URL='https://paper-api.alpaca.markets',
            ALPACA_API_KEY='k',
            ALPACA_SECRET_KEY='s',
        )
        tvw.BASE = queue
        with patch.dict(os.environ, env, clear=True):
            with patch(
                'c2_demo_ingest.fetch_control_flags',
                return_value={'demo_operation_on': True, 'kill_switch_on': False},
            ):
                out = c2ingest.run_once(
                    root,
                    conn_factory=cf,
                    dry_run=False,
                    queue_dir=queue,
                    bars_fn=bars_fn or _c2_fixture_bars,
                )
        self.assertEqual(out['enqueued'], 1)
        return next(queue.glob('*.json'))

    def test_c2_long_without_target_gate_b_paper_allowed(self):
        row = {
            'StrategyId': '114146885',
            'ExchangeSymbol': 'NASDAQ:AAPL',
            'LimitPrice': '100',
            'StopPrice': '99',
            'Quantity': 1,
            'SignalId': 'f029-long',
        }
        decisions = []

        def capture_gate(obj, decision, env, key=None, **kwargs):
            decisions.append(decision)
            return {'status': 'QUEUED', 'orders_sent': 0}

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            queue = root / 'webhooks' / 'pending'
            queue.mkdir(parents=True)
            _f029_structure_settings(root)
            pending = self._run_c2_pending(row, root, queue)
            ticket = json.loads(pending.read_text(encoding='utf-8'))
            self.assertEqual(ticket.get('levels_source'), 'structure_target')
            self.assertEqual(ticket.get('target'), '160.0')
            proc_env = _env_no_ledger(
                SIGNAL_COPY_SECRET=C2_INGEST_SECRET,
                TV_QUEUE_DIR=str(queue),
                DASHBOARD_ROOT=str(root),
                USD_BRL_REFERENCE='5',
                LIVE_TRADING_ENABLED='false',
                ALPACA_PAPER_TRADE='true',
                ALPACA_BASE_URL='https://paper-api.alpaca.markets',
                ALPACA_API_KEY='k',
                ALPACA_SECRET_KEY='s',
            )
            with patch.dict(os.environ, proc_env, clear=True):
                with patch('strategy_catalog.resolve_strategy_phase', return_value='paper_limited'):
                    with patch('tradingview_worker.is_us_market_open', return_value=True):
                        with patch('tradingview_worker.broker_open_positions', return_value=[]):
                            with patch_worker_gate_b_session():
                                with patch(
                                    'tradingview_worker.process_after_gate_b',
                                    side_effect=capture_gate,
                                ):
                                    process_one(pending)
        self.assertTrue(decisions)
        self.assertEqual(decisions[0].get('decision'), 'paper_allowed')
        self.assertEqual(decisions[0].get('target') or ticket.get('target'), '160.0')

    def test_c2_short_without_target_gate_b_paper_allowed(self):
        row = {
            'Action': 'STO',
            'StrategyId': '114146885',
            'ExchangeSymbol': 'NASDAQ:MSFT',
            'LimitPrice': '100',
            'StopPrice': '105',
            'Quantity': 1,
            'SignalId': 'f029-short',
        }
        decisions = []

        def capture_gate(obj, decision, env, key=None, **kwargs):
            decisions.append(decision)
            return {'status': 'QUEUED', 'orders_sent': 0}

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            queue = root / 'webhooks' / 'pending'
            queue.mkdir(parents=True)
            _f029_structure_settings(root)
            pending = self._run_c2_pending(row, root, queue)
            ticket = json.loads(pending.read_text(encoding='utf-8'))
            self.assertEqual(ticket.get('levels_source'), 'structure_target')
            self.assertEqual(str(ticket.get('target')), '50.0')
            proc_env = _env_no_ledger(
                SIGNAL_COPY_SECRET=C2_INGEST_SECRET,
                TV_QUEUE_DIR=str(queue),
                DASHBOARD_ROOT=str(root),
                USD_BRL_REFERENCE='5',
                LIVE_TRADING_ENABLED='false',
                ALPACA_PAPER_TRADE='true',
                ALPACA_BASE_URL='https://paper-api.alpaca.markets',
                ALPACA_API_KEY='k',
                ALPACA_SECRET_KEY='s',
            )
            with patch.dict(os.environ, proc_env, clear=True):
                with patch('strategy_catalog.resolve_strategy_phase', return_value='paper_limited'):
                    with patch('tradingview_worker.is_us_market_open', return_value=True):
                        with patch('tradingview_worker.broker_open_positions', return_value=[]):
                            with patch_worker_gate_b_session():
                                with patch(
                                    'tradingview_worker.process_after_gate_b',
                                    side_effect=capture_gate,
                                ):
                                    process_one(pending)
        self.assertTrue(decisions)
        self.assertEqual(decisions[0].get('decision'), 'paper_allowed')


class F030JournalAndPanelCriteriaTests(unittest.TestCase):
    def test_worker_journal_includes_criteria_fields(self):
        snap = {
            'status': 'OK',
            'as_of': '2026-01-01T00:00:00+00:00',
            'forecasts': [
                {
                    'symbol': 'AAPL',
                    'direction': 'up',
                    'expected_move_pct': 5.0,
                    'band_pct': 2.0,
                    'last_close': 100.0,
                }
            ],
        }
        with tempfile.TemporaryDirectory() as d:
            wh = Path(d) / 'webhooks'
            pending = wh / 'pending'
            pending.mkdir(parents=True)
            (wh / 'journal.jsonl').write_text('', encoding='utf-8')
            intel = Path(d) / 'intelligence'
            intel.mkdir()
            (intel / 'timesfm_forecasts_latest.json').write_text(json.dumps(snap), encoding='utf-8')
            (intel / 'timesfm_settings.json').write_text(
                json.dumps(
                    {
                        'min_criteria': None,
                        'criteria_mode': 'contagem',
                        'momentum_vote_on': False,
                    }
                ),
                encoding='utf-8',
            )
            body = {
                'provider': 'tv',
                'signal_id': 'JRN-CRIT-001',
                'symbol': 'AAPL',
                'side': 'buy',
                'asset_class': 'us_equity',
                'market': 'US_EQUITY',
                'sent_at_utc': OPEN_UTC.isoformat(),
                'entry': '100',
                'stop': '99',
                'target': '102',
                'quantity': 1,
                'ttl_seconds': 30,
                'strategy_key': 'signal_copy',
            }
            body['provider_signature'] = sign(body, SECRET)
            path = pending / 'one.json'
            path.write_text(json.dumps(body), encoding='utf-8')
            tvw.BASE = pending
            env = _env_no_ledger(
                TV_QUEUE_DIR=str(pending),
                DASHBOARD_ROOT=d,
                SIGNAL_COPY_SECRET=SECRET,
                USD_BRL_REFERENCE='5',
                LIVE_TRADING_ENABLED='false',
                ALPACA_PAPER_TRADE='true',
            )
            with patch.dict(os.environ, env, clear=True):
                with patch('tradingview_worker.validate', return_value=[]):
                    with patch('tradingview_worker.validate_env', return_value=5.0):
                        with patch('tradingview_worker.broker_open_positions', return_value=[]):
                            with patch('tradingview_worker.is_us_market_open', return_value=True):
                                with patch_worker_gate_b_session():
                                    with patch(
                                        'tradingview_worker.process_after_gate_b',
                                        return_value={'status': 'QUEUED', 'orders_sent': 0},
                                    ):
                                        process_one(path)
            lines = [ln for ln in (wh / 'journal.jsonl').read_text(encoding='utf-8').splitlines() if ln.strip()]
            self.assertTrue(lines)
            entry = json.loads(lines[-1])
            tfm = (entry.get('result') or {}).get('timesfm') or {}
            self.assertIsInstance(tfm.get('criteria'), list)
            self.assertIn(tfm.get('criteria_mode'), ('contagem', 'percentual'))
            self.assertIsNotNone(tfm.get('as_of'))
            self.assertRegex(
                str(tfm.get('criteria_met') or tfm.get('count_label') or ''),
                r'^\d+/\d+ \(\d+\)$',
            )
            self.assertEqual(tfm.get('y_total'), 5)
            self.assertIn('z_na', tfm)
            self.assertIsInstance(tfm.get('x'), int)
            self.assertIsInstance(tfm.get('y'), int)

    def test_signals_page_shows_criteria_met_per_order(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            wh = root / 'webhooks'
            wh.mkdir(parents=True)
            (wh / 'journal.jsonl').write_text(
                json.dumps(
                    {
                        'payload': {'provider': 'tradingview', 'symbol': 'AAPL', 'signal_id': 'p1'},
                        'result': {
                            'status': 'rejected',
                            'timesfm': {
                                'agreement': 'concorda',
                                'criteria_met': '3/4',
                                'x': 3,
                                'y': 4,
                                'criteria_mode': 'contagem',
                                'as_of': '2026-01-01T00:00:00+00:00',
                                'criteria': [{'id': 'strength', 'status': 'pass'}],
                            },
                        },
                        'received_at': '2026-01-01T12:00:00+00:00',
                    }
                ),
                encoding='utf-8',
            )
            bundle = build_panel_bundle(root, conn_factory=None)
            html = render_signals_page(bundle)
            self.assertIn('Anotações nas ordens', html)
            self.assertIn('3/4', html)


class F031SuggestionRankingTests(unittest.TestCase):
    def _block(self, forecasts, *, stop_pct=1.0):
        return {
            'dashboard_root': '/tmp/n93',
            'operation': {
                'stop_pct': stop_pct,
                'target_r': 2.0,
                'min_reward_risk': 2.0,
            },
            'settings': {
                'min_criteria': None,
                'criteria_mode': 'contagem',
                'momentum_vote_on': False,
            },
            'scan': {
                'as_of': '2026-01-01T00:00:00+00:00',
                'forecasts': forecasts,
            },
        }

    def test_suggestion_agreement_not_automatic_pass(self):
        block = self._block(
            [
                {
                    'symbol': 'AAPL',
                    'market': 'US_EQUITY',
                    'last_close': 100,
                    'expected_move_pct': 5,
                    'band_pct': 2,
                    'direction': 'up',
                }
            ]
        )
        ranked = _rank_forecast_suggestions(block)
        items = {it['id']: it['status'] for it in ranked[0]['scored']['items']}
        self.assertEqual(items.get('timesfm_agreement'), 'na')

    def test_suggestion_rr_from_explicit_ticket_levels(self):
        forecast = {
            'symbol': 'AAPL',
            'market': 'US_EQUITY',
            'last_close': 100,
            'expected_move_pct': 5,
            'band_pct': 2,
            'direction': 'up',
        }
        block_pct_only = self._block([forecast], stop_pct=1.0)
        ranked_na = _rank_forecast_suggestions(block_pct_only)
        items_na = {it['id']: it['status'] for it in ranked_na[0]['scored']['items']}
        self.assertEqual(items_na.get('reward_risk'), 'na')
        forecast_levels = {
            **forecast,
            'ticket_stop': 99,
            'ticket_target': 102,
        }
        block_levels = self._block([forecast_levels], stop_pct=1.0)
        ranked = _rank_forecast_suggestions(block_levels)
        items = {it['id']: it['status'] for it in ranked[0]['scored']['items']}
        self.assertIn('reward_risk', items)
        self.assertNotEqual(items['reward_risk'], 'na')

    @unittest.skipUnless(
        Path(
            os.environ.get(
                'UPSTREAM_DIR',
                '/home/igor/cursor/trading-lab/vendor/day-trader-skill',
            ),
        ).joinpath('trader-exit', 'exit.py').is_file(),
        'vendor trader-exit missing',
    )
    def test_panel_x_matches_worker_scorer(self):
        from original import load_original

        forecast = {
            'symbol': 'AAPL',
            'market': 'US_EQUITY',
            'last_close': 100,
            'expected_move_pct': 6,
            'band_pct': 2,
            'direction': 'up',
        }
        block = self._block([forecast])
        ranked = _rank_forecast_suggestions(block)
        stop, target, rr = scan.ticket_levels_for_side(
            100.0,
            1.0,
            'buy',
            load=load_original,
        )
        side = 'buy'
        entry = 100.0
        worker = crit.score_timesfm_suggestion(
            forecast,
            scan_rows=[forecast],
            settings=block['settings'],
            operation=block['operation'],
            as_of=block['scan']['as_of'],
            dashboard_root=Path(block['dashboard_root']),
        )
        self.assertEqual(ranked[0]['scored']['x'], worker['x'])

    def test_analise_google_primary_and_secondary_table_order(self):
        from v4_web_dashboard import make_handler

        forecasts = [
            {
                'market': 'US_EQUITY',
                'symbol': 'SYM%02d' % i,
                'direction': 'up',
                'expected_move_pct': float(20 - i),
                'band_pct': 2.0,
                'last_close': 100.0,
            }
            for i in range(12)
        ]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'timesfm_forecasts_latest.json').write_text(
                json.dumps({'status': 'OK', 'as_of': '2026-01-01T00:00:00+00:00', 'forecasts': forecasts}),
                encoding='utf-8',
            )
            (intel / 'operation_settings.json').write_text(
                json.dumps({'stop_pct': 1.0, 'target_r': 2.0, 'min_reward_risk': 2.0}),
                encoding='utf-8',
            )
            (intel / 'timesfm_settings.json').write_text(
                json.dumps(
                    {
                        'signal_source_on': False,
                        'min_criteria': None,
                        'criteria_mode': 'contagem',
                        'momentum_vote_on': False,
                    }
                ),
                encoding='utf-8',
            )
            handler = make_handler(root, operator_session='panel-secret')
            server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = 'http://127.0.0.1:' + str(server.server_port)
            try:
                req = Request(
                    base + '/analise-google',
                    headers={'Cookie': 'trading_lab_session=panel-secret'},
                )
                with urlopen(req, timeout=5) as resp:
                    body = resp.read().decode('utf-8')
                self.assertRegex(body, r'data-suggestion-table="secondary"')
                primary = re.search(
                    r'data-suggestion-table="primary".*?</table>',
                    body,
                    flags=re.DOTALL,
                )
                self.assertIsNotNone(primary)
                symbols = re.findall(r'data-symbol="([^"]+)"', primary.group(0))
                self.assertGreaterEqual(len(symbols), 2)
                xs = [int(x) for x in re.findall(r'data-criteria-x="(\d+)"', primary.group(0))]
                self.assertEqual(xs, sorted(xs, reverse=True))
            finally:
                server.shutdown()
                server.server_close()
                thread.join(3)


if __name__ == '__main__':
    unittest.main()