"""N94 — criteria count display X/Y (z), Portuguese detail, journal fallbacks."""

import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import timesfm_criteria as crit
from panel_ops_data import build_panel_bundle
from panel_ops_html import _rank_forecast_suggestions, render_analise_google_page, render_signals_page
from signal_copy import sign
from tradingview_worker import process_one
import tradingview_worker as tvw

CRITERIA_ORDER = (
    'timesfm_agreement',
    'strength',
    'reward_risk',
    'orb',
    'momentum',
)
COLUMN_HEADER = 'Critérios (atendidos/total (não se aplicam))'
TABLE_LEGEND = (
    'Atendidos/total (não se aplicam). '
    'Detalhe: atendido, não atendido ou não se aplica.'
)
LABEL_XY_Z = re.compile(r'^\d+/\d+ \(\d+\)$')


def _env_no_ledger(**extra):
    env = {k: v for k, v in os.environ.items() if k != 'LEDGER_DATABASE_URL'}
    env.update(extra)
    return env


def _jkhy_forecast_block():
    forecast = {
        'symbol': 'JKHY',
        'market': 'US_EQUITY',
        'direction': 'up',
        'expected_move_pct': 8.0,
        'band_pct': 2.0,
        'last_close': 100.0,
    }
    weaker = {**forecast, 'symbol': 'PEER', 'expected_move_pct': 2.0}
    return {
        'dashboard_root': '/tmp/n94-jkhy',
        'operation': {'min_reward_risk': 2.0},
        'settings': {
            'min_criteria': None,
            'criteria_mode': 'contagem',
            'momentum_vote_on': False,
        },
        'scan': {
            'as_of': '2026-01-01T00:00:00+00:00',
            'forecasts': [forecast, weaker],
        },
    }


def _jkhy_scored():
    block = _jkhy_forecast_block()
    row = block['scan']['forecasts'][0]
    return crit.score_timesfm_suggestion(
        row,
        scan_rows=block['scan']['forecasts'],
        settings=block['settings'],
        operation=block['operation'],
        as_of=block['scan']['as_of'],
        dashboard_root=Path(block['dashboard_root']),
    )


class N94CriteriaXyzScoreTests(unittest.TestCase):
    def test_jkhy_suggestion_shape_one_of_five_four_na(self):
        scored = _jkhy_scored()
        ids = [it['id'] for it in scored['items']]
        self.assertEqual(ids, list(CRITERIA_ORDER))
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id['timesfm_agreement'], 'na')
        self.assertEqual(by_id['strength'], 'pass')
        self.assertEqual(by_id['reward_risk'], 'na')
        self.assertEqual(by_id['orb'], 'na')
        self.assertEqual(by_id['momentum'], 'na')
        self.assertEqual(scored['x'], 1)
        self.assertEqual(scored['y'], 1)
        self.assertEqual(scored['y_total'], 5)
        self.assertEqual(scored['z_na'], 4)
        self.assertEqual(scored['count_label'], '1/5 (4)')
        self.assertEqual(scored['criteria_met'], '1/5 (4)')

    def test_count_minimum_unchanged_on_jkhy_shape(self):
        scored = _jkhy_scored()
        ctx = {
            'settings': {'min_criteria': 1, 'criteria_mode': 'contagem'},
            **scored,
        }
        self.assertTrue(crit.evaluate_minimum(ctx)['pass'])
        ctx['settings']['min_criteria'] = 2
        below = crit.evaluate_minimum(ctx)
        self.assertFalse(below['pass'])
        self.assertEqual(below['reject_code'], 'TIMESFM_CRITERIA_BELOW_MIN')

    def test_evaluate_signal_sem_previsao_armed_minimum_passes_zero_five_label(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'intelligence').mkdir(parents=True)
            (root / 'intelligence' / 'timesfm_settings.json').write_text(
                json.dumps(
                    {
                        'min_criteria': 5,
                        'criteria_mode': 'contagem',
                        'momentum_vote_on': False,
                    }
                ),
                encoding='utf-8',
            )
            (root / 'intelligence' / 'timesfm_forecasts_latest.json').write_text(
                json.dumps({'status': 'OK', 'as_of': '2026-01-01T00:00:00+00:00', 'forecasts': []}),
                encoding='utf-8',
            )
            signal = {
                'symbol': 'EURUSD',
                'side': 'buy',
                'asset_class': 'forex',
                'market': 'FOREX',
                'entry': '1.10',
                'stop': '1.09',
                'target': '1.12',
                'strategy_key': 'signal_copy',
            }
            out = crit.evaluate_signal_criteria(signal, root)
        self.assertTrue(out['pass'])
        self.assertIsNone(out.get('reject_code'))
        self.assertTrue(out.get('sem_previsao'))
        self.assertEqual(out.get('count_label'), '0/5 (5)')
        self.assertEqual(out.get('y'), 0)
        self.assertEqual(out.get('y_total'), 5)
        self.assertEqual(out.get('z_na'), 5)

    def test_sem_previsao_skips_minimum_with_zero_five_label(self):
        ctx = crit.build_context(
            signal={'symbol': 'EURUSD', 'side': 'buy', 'strategy_key': 'signal_copy'},
            scan_rows=[],
            annotation={'agreement': 'sem_previsao'},
            settings={'min_criteria': 5, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
        )
        scored = crit.score_context(ctx)
        self.assertEqual(scored['count_label'], '0/5 (5)')
        self.assertEqual(scored['y'], 0)
        self.assertTrue(crit.evaluate_minimum({**ctx, **scored})['pass'])

    def test_unavailable_label_stays_em_dash(self):
        row = {
            'symbol': 'AAPL',
            'market': 'US_EQUITY',
            'direction': 'up',
            'expected_move_pct': 4.0,
            'band_pct': 2.0,
            'last_close': 'bad',
        }
        scored = crit.score_timesfm_suggestion(
            row,
            scan_rows=[row],
            settings={'min_criteria': None, 'criteria_mode': 'contagem'},
            operation={'min_reward_risk': 2.0, 'stop_pct': 1.0},
            as_of='2026-01-01T00:00:00+00:00',
        )
        self.assertEqual(scored.get('count_label'), '—')


class N94PanelAndJournalTests(unittest.TestCase):
    def test_analise_google_tables_header_legend_and_portuguese_detail(self):
        block = _jkhy_forecast_block()
        ranked = _rank_forecast_suggestions(block)
        bundle = {
            'timesfm': {
                'timesfm_status': 'OK',
                'tips': [],
                'scan': block['scan'],
                'candidates': [],
                'settings': block['settings'],
                'annotations': [],
                'agreement_counts': {'totals': {}},
                'suggestion_rows': ranked,
                'operation': block['operation'],
            }
        }
        html = render_analise_google_page(bundle)
        self.assertIn(COLUMN_HEADER, html)
        self.assertIn(TABLE_LEGEND, html)
        self.assertIn('1/5 (4)', html)
        self.assertIn('Direção: não se aplica', html)
        self.assertIn('Força: atendido', html)
        self.assertIn('ORB: não se aplica', html)
        self.assertNotIn('timesfm_agreement:na', html)

    def test_journal_status_portuguese_queued_blocked_deferred(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            wh = root / 'webhooks'
            wh.mkdir(parents=True)

            def _row(status: str, sid: str) -> dict:
                return {
                    'received_at': '2026-01-01T12:00:00+00:00',
                    'payload': {
                        'provider': 'tradingview',
                        'symbol': sid,
                        'signal_id': sid,
                    },
                    'result': {
                        'status': status,
                        'timesfm': {
                            'agreement': 'concorda',
                            'x': 1,
                            'y': 1,
                            'criteria_mode': 'contagem',
                            'as_of': '2026-01-01T00:00:00+00:00',
                        },
                    },
                }

            rows = [
                _row('QUEUED', 'q1'),
                _row('BLOCKED', 'b1'),
                _row('DEFERRED_UNTIL_OPEN', 'd1'),
            ]
            (wh / 'journal.jsonl').write_text(
                '\n'.join(json.dumps(r) for r in rows),
                encoding='utf-8',
            )
            html = render_signals_page(build_panel_bundle(root, conn_factory=None))
            self.assertIn('na fila', html)
            self.assertIn('recusada', html)
            self.assertIn('adiada para abertura', html)

    def test_signals_annotations_new_label_and_legacy_row(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            wh = root / 'webhooks'
            wh.mkdir(parents=True)
            rows = [
                {
                    'payload': {'provider': 'tradingview', 'symbol': 'JKHY', 'signal_id': 'n94-new'},
                    'result': {
                        'status': 'rejected',
                        'timesfm': {
                            'criteria_met': '1/5 (4)',
                            'count_label': '1/5 (4)',
                            'x': 1,
                            'y': 1,
                            'y_total': 5,
                            'z_na': 4,
                            'criteria_mode': 'contagem',
                            'as_of': '2026-01-01T00:00:00+00:00',
                            'criteria': [],
                        },
                    },
                    'received_at': '2026-01-01T12:00:00+00:00',
                },
                {
                    'payload': {'provider': 'tradingview', 'symbol': 'LEG', 'signal_id': 'n94-old'},
                    'result': {
                        'status': 'rejected',
                        'timesfm': {
                            'agreement': 'concorda',
                            'x': 3,
                            'y': 4,
                            'criteria_mode': 'contagem',
                            'as_of': '2026-01-01T00:00:00+00:00',
                        },
                    },
                    'received_at': '2026-01-01T13:00:00+00:00',
                },
            ]
            (wh / 'journal.jsonl').write_text(
                '\n'.join(json.dumps(r) for r in rows),
                encoding='utf-8',
            )
            html = render_signals_page(build_panel_bundle(root, conn_factory=None))
            self.assertIn(COLUMN_HEADER, html)
            self.assertIn('1/5 (4)', html)
            self.assertIn('3/4', html)
            self.assertNotRegex(html, r'3/4 \(\d+\)')

    def test_journal_criteria_error_xy_zero_shows_em_dash_not_fraction(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            wh = root / 'webhooks'
            wh.mkdir(parents=True)
            (wh / 'journal.jsonl').write_text(
                json.dumps(
                    {
                        'payload': {'provider': 'tradingview', 'symbol': 'ERR', 'signal_id': 'crit-err'},
                        'result': {
                            'status': 'BLOCKED',
                            'timesfm': {
                                'agreement': 'concorda',
                                'x': 0,
                                'y': 0,
                                'criteria_error': True,
                                'criteria_mode': 'contagem',
                                'as_of': '2026-01-01T00:00:00+00:00',
                            },
                        },
                        'received_at': '2026-01-01T15:00:00+00:00',
                    }
                ),
                encoding='utf-8',
            )
            html = render_signals_page(build_panel_bundle(root, conn_factory=None))
            self.assertNotIn('0/0', html)

    def test_legacy_journal_xy_only_renders_without_crash(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            wh = root / 'webhooks'
            wh.mkdir(parents=True)
            (wh / 'journal.jsonl').write_text(
                json.dumps(
                    {
                        'payload': {'provider': 'tradingview', 'symbol': 'OLD', 'signal_id': 'xy-only'},
                        'result': {
                            'status': 'rejected',
                            'timesfm': {
                                'agreement': 'concorda',
                                'x': 3,
                                'y': 4,
                                'criteria_mode': 'contagem',
                                'as_of': '2026-01-01T00:00:00+00:00',
                            },
                        },
                        'received_at': '2026-01-01T14:00:00+00:00',
                    }
                ),
                encoding='utf-8',
            )
            html = render_signals_page(build_panel_bundle(root, conn_factory=None))
            self.assertIn('3/4', html)
            self.assertNotRegex(html, r'3/4 \(\d+\)')


class N94WorkerJournalRejectTests(unittest.TestCase):
    def test_process_one_persists_y_total_z_na_and_reject_message(self):
        snap = {
            'status': 'OK',
            'as_of': '2026-01-01T00:00:00+00:00',
            'forecasts': [
                {
                    'symbol': 'AAPL',
                    'direction': 'down',
                    'expected_move_pct': -5.0,
                    'band_pct': 3.0,
                    'last_close': 100.0,
                }
            ],
        }
        secret = 'w' * 32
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
                        'min_criteria': 4,
                        'criteria_mode': 'contagem',
                        'momentum_vote_on': False,
                    }
                ),
                encoding='utf-8',
            )
            body = {
                'provider': 'tv',
                'signal_id': 'N94-REJ-001',
                'symbol': 'AAPL',
                'side': 'buy',
                'asset_class': 'us_equity',
                'market': 'US_EQUITY',
                'sent_at_utc': '2026-01-01T12:00:00+00:00',
                'entry': '100',
                'stop': '99',
                'target': '104',
                'quantity': 1,
                'ttl_seconds': 30,
                'strategy_key': 'signal_copy',
            }
            body['provider_signature'] = sign(body, secret)
            path = pending / 'rej.json'
            path.write_text(json.dumps(body), encoding='utf-8')
            tvw.BASE = pending
            posts = []

            def forbidden_post(*_a, **_k):
                posts.append(1)
                return {'status': 'PAPER_SUBMITTED', 'orders_sent': 1}

            env = _env_no_ledger(
                TV_QUEUE_DIR=str(pending),
                DASHBOARD_ROOT=d,
                SIGNAL_COPY_SECRET=secret,
                USD_BRL_REFERENCE='5',
                LIVE_TRADING_ENABLED='false',
                ALPACA_PAPER_TRADE='true',
                ALPACA_BASE_URL='https://paper-api.alpaca.markets',
                ALPACA_API_KEY='k',
                ALPACA_SECRET_KEY='s',
            )
            with patch.dict(os.environ, env, clear=True):
                with patch('tradingview_worker.validate', return_value=[]):
                    with patch('tradingview_worker.validate_env', return_value=5.0):
                        with patch('tradingview_worker.broker_open_positions', return_value=[]):
                            with patch('tradingview_worker.is_us_market_open', return_value=True):
                                with patch(
                                    'tradingview_worker.process_after_gate_b',
                                    side_effect=forbidden_post,
                                ):
                                    result = process_one(path)
            self.assertEqual(posts, [])
            self.assertEqual(result.get('reject_code'), 'TIMESFM_CRITERIA_BELOW_MIN')
            self.assertEqual(result.get('reasons', [None])[0], 'TIMESFM_CRITERIA_BELOW_MIN')
            self.assertEqual(result.get('orders_sent', 0), 0)
            label = str(
                (result.get('timesfm') or {}).get('criteria_met')
                or (result.get('timesfm') or {}).get('count_label')
                or ''
            )
            self.assertRegex(label, LABEL_XY_Z)
            self.assertEqual(
                result.get('message'),
                f'Critérios abaixo do mínimo: {label}.',
            )
            tfm = result.get('timesfm') or {}
            self.assertEqual(tfm.get('y_total'), 5)
            self.assertIn('z_na', tfm)


if __name__ == '__main__':
    unittest.main()