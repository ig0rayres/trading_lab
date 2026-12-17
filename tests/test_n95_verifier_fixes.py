"""N95 verifier — MEDIUM panel/situation and LOW auth/fx/queue guards."""

import json
import os
import sys
import tempfile
from datetime import datetime, timezone
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from n102_fixtures import offline_fx_missing
from panel_ops_data import (
    build_timesfm_execute_situation_index,
    timesfm_execute_situation_from_index,
)
from panel_ops_html import render_analise_google_page
from timesfm_scan import enqueue_manual_ticket, save_settings
from v4_web_dashboard import make_handler, post_same_host_authorized

SECRET = 'v' * 32


class N95PanelTicketColumnsTests(unittest.TestCase):
    def test_lado_entrada_render_when_stop_empty(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'timesfm_forecasts_latest.json').write_text(
                json.dumps(
                    {
                        'status': 'OK',
                        'as_of': datetime.now(timezone.utc).isoformat(),
                        'forecasts': [
                            {
                                'market': 'US_EQUITY',
                                'symbol': 'AAPL',
                                'direction': 'up',
                                'expected_move_pct': 6.0,
                                'band_pct': 2.0,
                                'last_close': 100.0,
                            }
                        ],
                    }
                ),
                encoding='utf-8',
            )
            save_settings(
                root,
                {
                    'signal_source_on': False,
                    'min_expected_move_pct': 1.0,
                    'max_band_pct': 20.0,
                    'max_symbols': None,
                    'stop_pct': None,
                    'min_criteria': None,
                    'criteria_mode': 'contagem',
                    'momentum_vote_on': False,
                },
            )
            from panel_ops_data import build_panel_bundle

            keep = {
                'PYTHONPATH': os.environ.get('PYTHONPATH', ''),
                'PATH': os.environ.get('PATH', ''),
                'UPSTREAM_DIR': os.environ.get('UPSTREAM_DIR', ''),
                'USD_BRL_REFERENCE': '5.0',
            }
            with patch.dict(os.environ, keep, clear=True):
                html = render_analise_google_page(build_panel_bundle(root, conn_factory=None))
            self.assertIn('Compra (LONG)', html)
            self.assertIn('100', html)
            self.assertIn('parâmetros de estrutura não definidos', html)
            self.assertNotIn('preencha Stop (%)', html)


def _situation_journal_wh(root: Path, fid: str) -> Path:
    wh = root / 'webhooks'
    wh.mkdir(parents=True)
    (wh / 'processed').mkdir(exist_ok=True)
    ticket = {
        'provider': 'timesfm_manual',
        'signal_id': fid,
        'symbol': 'AAPL',
        'side': 'buy',
        'market': 'US_EQUITY',
    }
    (wh / 'processed' / f'{fid}.json').write_text(json.dumps(ticket), encoding='utf-8')
    return wh


def _write_situation_journal(wh: Path, rows: list[dict]) -> None:
    (wh / 'journal.jsonl').write_text(
        ''.join(json.dumps(r) + '\n' for r in rows),
        encoding='utf-8',
    )


class N95SituationJournalTests(unittest.TestCase):
    def test_journal_nested_result_blocked_and_released(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fid = 'tfmm-AAPL-B-abc'
            wh = _situation_journal_wh(root, fid)
            _write_situation_journal(
                wh,
                [
                    {
                        'at': '2026-12-08T10:00:00+00:00',
                        'file_id': fid,
                        'result': {
                            'status': 'BLOCKED',
                            'reasons': ['KILL_SWITCH'],
                            'orders_sent': 0,
                        },
                    },
                    {
                        'at': '2026-12-08T11:00:00+00:00',
                        'event': 'DEFERRED_RELEASED',
                        'file_id': fid,
                        'symbol': 'AAPL',
                    },
                ],
            )
            index = build_timesfm_execute_situation_index(root)
            self.assertEqual(
                timesfm_execute_situation_from_index(index, symbol='AAPL', side='buy'),
                'recusada: KILL_SWITCH',
            )

    def test_deferred_close_released_clears_adiada(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fid = 'tfmm-AAPL-B-close-rel'
            wh = _situation_journal_wh(root, fid)
            lines = [
                {
                    'at': '2026-12-08T09:00:00+00:00',
                    'file_id': fid,
                    'event': 'DEFERRED_UNTIL_OPEN',
                    'defer_reason': 'MARKET_CLOSED',
                    'kind': 'entry',
                    'symbol': 'AAPL',
                    'side': 'buy',
                },
                {
                    'at': '2026-12-08T10:00:00+00:00',
                    'event': 'DEFERRED_CLOSE_RELEASED',
                    'file_id': fid,
                    'symbol': 'AAPL',
                    'new_signal_id': 'c2-close-x',
                },
            ]
            _write_situation_journal(wh, lines)
            label = timesfm_execute_situation_from_index(
                build_timesfm_execute_situation_index(root),
                symbol='AAPL',
                side='buy',
            )
            self.assertNotEqual(label, 'adiada para abertura')
            self.assertEqual(label, '—')

    def test_defer_event_then_worker_then_released_clears_adiada(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fid = 'tfmm-AAPL-B-defer-rel'
            wh = _situation_journal_wh(root, fid)
            lines = [
                {
                    'at': '2026-12-08T09:00:00+00:00',
                    'file_id': fid,
                    'event': 'DEFERRED_UNTIL_OPEN',
                    'defer_reason': 'MARKET_CLOSED',
                    'kind': 'entry',
                    'symbol': 'AAPL',
                    'side': 'buy',
                },
                {
                    'at': '2026-12-08T09:01:00+00:00',
                    'file_id': fid,
                    'result': {'status': 'DEFERRED_UNTIL_OPEN', 'orders_sent': 0},
                },
                {
                    'at': '2026-12-08T10:00:00+00:00',
                    'event': 'DEFERRED_RELEASED',
                    'file_id': fid,
                    'symbol': 'AAPL',
                },
            ]
            _write_situation_journal(wh, lines)
            final = build_timesfm_execute_situation_index(root)
            label = timesfm_execute_situation_from_index(final, symbol='AAPL', side='buy')
            self.assertNotEqual(label, 'adiada para abertura')
            self.assertEqual(label, '—')

    def test_deferred_discarded_becomes_recusada(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fid = 'tfmm-AAPL-B-defer-disc'
            wh = _situation_journal_wh(root, fid)
            _write_situation_journal(
                wh,
                [
                    {
                        'at': '2026-12-08T09:00:00+00:00',
                        'file_id': fid,
                        'event': 'DEFERRED_UNTIL_OPEN',
                        'defer_reason': 'MARKET_CLOSED',
                        'kind': 'entry',
                        'symbol': 'AAPL',
                        'side': 'buy',
                    },
                    {
                        'at': '2026-12-08T09:01:00+00:00',
                        'file_id': fid,
                        'result': {'status': 'DEFERRED_UNTIL_OPEN', 'orders_sent': 0},
                    },
                    {
                        'at': '2026-12-08T10:00:00+00:00',
                        'event': 'DEFERRED_DISCARDED',
                        'file_id': fid,
                        'symbol': 'AAPL',
                        'reason': 'STALE_SIGNAL',
                    },
                ],
            )
            index = build_timesfm_execute_situation_index(root)
            self.assertEqual(
                timesfm_execute_situation_from_index(index, symbol='AAPL', side='buy'),
                'recusada: STALE_SIGNAL',
            )

    def test_released_then_paper_submitted_not_adiada(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fid = 'tfmm-AAPL-B-defer-paper'
            wh = _situation_journal_wh(root, fid)
            _write_situation_journal(
                wh,
                [
                    {
                        'at': '2026-12-08T09:00:00+00:00',
                        'file_id': fid,
                        'event': 'DEFERRED_UNTIL_OPEN',
                        'defer_reason': 'MARKET_CLOSED',
                        'kind': 'entry',
                        'symbol': 'AAPL',
                        'side': 'buy',
                    },
                    {
                        'at': '2026-12-08T09:01:00+00:00',
                        'file_id': fid,
                        'result': {'status': 'DEFERRED_UNTIL_OPEN', 'orders_sent': 0},
                    },
                    {
                        'at': '2026-12-08T10:00:00+00:00',
                        'event': 'DEFERRED_RELEASED',
                        'file_id': fid,
                        'symbol': 'AAPL',
                    },
                    {
                        'at': '2026-12-08T11:00:00+00:00',
                        'file_id': fid,
                        'result': {'status': 'PAPER_SUBMITTED', 'orders_sent': 1},
                    },
                ],
            )
            index = build_timesfm_execute_situation_index(root)
            label = timesfm_execute_situation_from_index(index, symbol='AAPL', side='buy')
            self.assertNotEqual(label, 'adiada para abertura')
            self.assertEqual(label, '—')

    def test_open_defer_stays_adiada_para_abertura(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fid = 'tfmm-AAPL-B-defer-only'
            wh = _situation_journal_wh(root, fid)
            _write_situation_journal(
                wh,
                [
                    {
                        'at': '2026-12-08T09:00:00+00:00',
                        'file_id': fid,
                        'event': 'DEFERRED_UNTIL_OPEN',
                        'defer_reason': 'MARKET_CLOSED',
                        'kind': 'entry',
                        'symbol': 'AAPL',
                        'side': 'buy',
                    },
                    {
                        'at': '2026-12-08T09:05:00+00:00',
                        'file_id': fid,
                        'result': {
                            'status': 'DEFERRED_UNTIL_OPEN',
                            'reasons': ['MARKET_CLOSED'],
                            'orders_sent': 0,
                        },
                    },
                ],
            )
            index = build_timesfm_execute_situation_index(root)
            label = timesfm_execute_situation_from_index(index, symbol='AAPL', side='buy')
            self.assertEqual(label, 'adiada para abertura')


class N95SituationIndexOncePerPageTests(unittest.TestCase):
    def test_situation_index_built_once_for_two_tables(self):
        from panel_ops_html import _timesfm_suggestion_tables

        forecasts = []
        for i in range(11):
            forecasts.append(
                {
                    'market': 'US_EQUITY',
                    'symbol': f'SYM{i:02d}',
                    'direction': 'up',
                    'expected_move_pct': 6.0 + i * 0.01,
                    'band_pct': 2.0,
                    'last_close': 100.0 + i,
                }
            )
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            block = {
                'dashboard_root': str(root),
                'scan': {
                    'as_of': datetime.now(timezone.utc).isoformat(),
                    'forecasts': forecasts,
                },
                'settings': {
                    'signal_source_on': False,
                    'min_expected_move_pct': 1.0,
                    'max_band_pct': 20.0,
                    'stop_pct': 1.25,
                    'criteria_mode': 'contagem',
                    'momentum_vote_on': False,
                },
                'operation': {'min_reward_risk': 2.0, 'stop_pct': 1.25, 'target_r': 2.0},
            }
            calls = {'n': 0}
            real = build_timesfm_execute_situation_index

            def _counting_build(r: Path):
                calls['n'] += 1
                return real(r)

            with patch(
                'panel_ops_data.build_timesfm_execute_situation_index',
                side_effect=_counting_build,
            ):
                html = _timesfm_suggestion_tables(block)
            self.assertIn('data-suggestion-table="primary"', html)
            self.assertIn('data-suggestion-table="secondary"', html)
            self.assertEqual(calls['n'], 1)


class N95SameHostLowTests(unittest.TestCase):
    def test_origin_null_rejected(self):
        class H(dict):
            def get(self, k, default=None):
                return {'Host': '127.0.0.1:9', 'Origin': 'null'}.get(k, default)

        self.assertFalse(post_same_host_authorized(H()))

    def test_cross_host_referer_rejected(self):
        class H(dict):
            def get(self, k, default=None):
                return {
                    'Host': '127.0.0.1:9',
                    'Referer': 'http://evil.test/page',
                }.get(k, default)

        self.assertFalse(post_same_host_authorized(H()))


class N95FxMissingPanelTests(unittest.TestCase):
    def test_fx_missing_hint_without_default_rate(self):
        from panel_ops_data import build_panel_bundle
        from timesfm_scan import save_settings as tf_save

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'timesfm_forecasts_latest.json').write_text(
                json.dumps(
                    {
                        'status': 'OK',
                        'as_of': datetime.now(timezone.utc).isoformat(),
                        'forecasts': [
                            {
                                'market': 'US_EQUITY',
                                'symbol': 'AAPL',
                                'direction': 'up',
                                'expected_move_pct': 6.0,
                                'band_pct': 2.0,
                                'last_close': 100.0,
                            }
                        ],
                    }
                ),
                encoding='utf-8',
            )
            tf_save(
                root,
                {
                    'signal_source_on': False,
                    'min_expected_move_pct': 1.0,
                    'max_band_pct': 20.0,
                    'max_symbols': None,
                    'stop_pct': 1.25,
                    'min_criteria': None,
                    'criteria_mode': 'contagem',
                    'momentum_vote_on': False,
                },
            )
            (intel / 'operation_settings.json').write_text(
                json.dumps({'stop_pct': 1.25, 'target_r': 2.0, 'min_reward_risk': 2.0}),
                encoding='utf-8',
            )
            env = {
                'PYTHONPATH': os.environ.get('PYTHONPATH', ''),
                'PATH': os.environ.get('PATH', ''),
                'UPSTREAM_DIR': os.environ.get('UPSTREAM_DIR', ''),
            }
            with offline_fx_missing():
                with patch.dict(os.environ, env, clear=True):
                    html = render_analise_google_page(build_panel_bundle(root, conn_factory=None))
            self.assertIn('FX_MISSING', html)


class N95ProcessingQueueGuardTests(unittest.TestCase):
    def test_processing_ticket_blocks_duplicate_enqueue(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'timesfm_forecasts_latest.json').write_text(
                json.dumps(
                    {
                        'status': 'OK',
                        'as_of': datetime.now(timezone.utc).isoformat(),
                        'forecasts': [
                            {
                                'market': 'US_EQUITY',
                                'symbol': 'AAPL',
                                'direction': 'up',
                                'expected_move_pct': 6.0,
                                'band_pct': 2.0,
                                'last_close': 100.0,
                            }
                        ],
                    }
                ),
                encoding='utf-8',
            )
            save_settings(
                root,
                {
                    'signal_source_on': False,
                    'min_expected_move_pct': 1.0,
                    'max_band_pct': 20.0,
                    'max_symbols': None,
                    'stop_pct': 1.25,
                    'min_criteria': None,
                    'criteria_mode': 'contagem',
                    'momentum_vote_on': False,
                },
            )
            (intel / 'operation_settings.json').write_text(
                json.dumps({'stop_pct': 1.25, 'target_r': 2.0, 'min_reward_risk': 2.0}),
                encoding='utf-8',
            )
            q = root / 'webhooks' / 'pending'
            proc = root / 'webhooks' / 'processing'
            q.mkdir(parents=True)
            proc.mkdir(parents=True)
            waiting = {
                'provider': 'timesfm_manual',
                'signal_id': 'tfmm-AAPL-B-wait',
                'symbol': 'AAPL',
                'side': 'buy',
                'market': 'US_EQUITY',
            }
            (proc / 'wait.json').write_text(json.dumps(waiting), encoding='utf-8')
            env = {
                'PYTHONPATH': os.environ.get('PYTHONPATH', ''),
                'PATH': os.environ.get('PATH', ''),
                'UPSTREAM_DIR': os.environ.get('UPSTREAM_DIR', ''),
                'SIGNAL_COPY_SECRET': SECRET,
                'USD_BRL_REFERENCE': '5.0',
                'DASHBOARD_ROOT': str(root),
            }
            with patch.dict(os.environ, env, clear=True):
                with patch('timesfm_scan.size_with_upstream', return_value=(1, None)):
                    out = enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
            self.assertEqual(out.get('status'), 'already_queued')
            self.assertEqual(out.get('signal_id'), 'tfmm-AAPL-B-wait')
            self.assertEqual(list(q.glob('*.json')), [])


if __name__ == '__main__':
    unittest.main()