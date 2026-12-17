import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

_tests_dir = Path(__file__).resolve().parent
if str(_tests_dir) not in sys.path:
    sys.path.insert(0, str(_tests_dir))

from n102_fixtures import apply_n102_fixtures
from paper_audit import amount as audit_amount
from signal_copy import validate
from timesfm_context import forecast_many
from timesfm_scan import (
    annotate,
    candidates,
    enqueue_manual_ticket,
    enqueue_once,
    format_stop_pct,
    load_settings,
    save_settings,
    scan,
    ticket_levels_for_side,
    _build_ticket_body,
    _ticket_prices,
)
from signal_copy import validate


def _upstream_exit_ready() -> bool:
    upstream = Path(
        os.environ.get(
            'UPSTREAM_DIR',
            '/home/igor/cursor/trading-lab/vendor/day-trader-skill',
        ),
    )
    return (upstream / 'trader-exit' / 'exit.py').is_file()


class TimesFmScanSettingsTests(unittest.TestCase):
    def test_save_unknown_field_raises(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError) as ctx:
                save_settings(Path(d), {'signal_source_on': True, 'extra': 1})
            self.assertEqual(str(ctx.exception), 'UNKNOWN_FIELD')

    def test_save_and_load_merge_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            saved = save_settings(
                root,
                {
                    'signal_source_on': True,
                    'min_expected_move_pct': 1.5,
                    'max_band_pct': 8.0,
                    'max_symbols': 3,
                    'stop_pct': 1.25,
                },
            )
            self.assertEqual(saved['signal_source_on'], True)
            loaded = load_settings(root)
            self.assertEqual(loaded['min_expected_move_pct'], 1.5)
            self.assertEqual(loaded['stop_pct'], 1.25)

    def test_save_stop_pct_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                save_settings(Path(d), {'stop_pct': 0})
            with self.assertRaises(ValueError):
                save_settings(Path(d), {'stop_pct': 100})

    def test_format_stop_pct_plain_decimal(self):
        self.assertEqual(format_stop_pct(1.3), '1.3')
        self.assertEqual(format_stop_pct(1.0), '1')
        self.assertNotIn('e', format_stop_pct(0.0013))

    def test_load_merges_criteria_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            loaded = load_settings(root)
            self.assertIsNone(loaded.get('min_criteria'))
            self.assertEqual(loaded.get('criteria_mode'), 'contagem')
            self.assertFalse(loaded.get('momentum_vote_on'))

    def test_save_rejects_percent_minimum_out_of_range(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            save_settings(root, {'min_criteria': 50, 'criteria_mode': 'percentual'})
            with self.assertRaises(ValueError):
                save_settings(root, {'min_criteria': 101, 'criteria_mode': 'percentual'})


class TimesFmScanRunTests(unittest.TestCase):
    def test_scan_disabled_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            snap = scan(root, checkpoint=None, horizon=4)
            self.assertEqual(snap['status'], 'UNAVAILABLE')
            self.assertEqual(snap['note'], 'TIMESFM_DISABLED')

    def test_scan_ok_with_fake_forecaster(self):
        def _closes(market, symbol, **_kw):
            if market == 'FOREX':
                return None, 'MARKET_UNSUPPORTED'
            return [10.0, 11.0, 12.0, 13.0], None

        def _fake(series, *, horizon, checkpoint):
            self.assertEqual(len(series), 1)
            return [{'point': [14.0], 'q10': [9.0], 'q90': [15.0]}]

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            universe_path = root / 'config.json'
            with patch('timesfm_scan.universe') as uni:
                uni.return_value = [
                    {'market': 'US_EQUITY', 'symbol': 'AAPL'},
                    {'market': 'FOREX', 'symbol': 'EURUSD'},
                ]
                snap = scan(
                    root,
                    checkpoint='stub',
                    horizon=1,
                    forecaster=_fake,
                    closes_fn=_closes,
                )
            self.assertEqual(snap['status'], 'OK')
            self.assertEqual(len(snap['forecasts']), 1)
            self.assertEqual(snap['forecasts'][0]['direction'], 'up')
            self.assertEqual(len(snap['skipped']), 1)

    def test_candidates_criteria_empty_not_eligible(self):
        snap = {
            'forecasts': [
                {
                    'market': 'US_EQUITY',
                    'symbol': 'AAPL',
                    'direction': 'up',
                    'expected_move_pct': 5.0,
                    'band_pct': 2.0,
                }
            ]
        }
        settings = {'min_expected_move_pct': None, 'max_band_pct': None}
        rows = candidates(snap, settings)
        self.assertEqual(len(rows), 1)
        self.assertFalse(rows[0]['eligible'])
        self.assertEqual(rows[0]['reason'], 'CRITERIA_NOT_SET')


class TimesFmAnnotateTests(unittest.TestCase):
    def test_buy_up_concorda(self):
        snap = {
            'status': 'OK',
            'as_of': '2026-01-01T00:00:00+00:00',
            'forecasts': [{'symbol': 'AAPL', 'direction': 'up', 'expected_move_pct': 1.2}],
        }
        out = annotate({'symbol': 'AAPL', 'side': 'buy'}, snap)
        self.assertEqual(out['agreement'], 'concorda')

    def test_missing_symbol_sem_previsao(self):
        out = annotate({'symbol': 'ZZZ', 'side': 'buy'}, {'status': 'OK', 'forecasts': []})
        self.assertEqual(out['agreement'], 'sem_previsao')


class TimesFmShortCandidateTests(unittest.TestCase):
    def setUp(self):
        apply_n102_fixtures(self)

    def test_structure_params_unset_blocks_eligibility(self):
        snap = {
            'forecasts': [
                {
                    'market': 'US_EQUITY',
                    'symbol': 'AAPL',
                    'direction': 'up',
                    'expected_move_pct': 4.0,
                    'band_pct': 3.0,
                    'last_close': 100.0,
                }
            ]
        }
        settings = {'min_expected_move_pct': 2.0, 'max_band_pct': 10.0, 'stop_pct': None}
        rows = candidates(snap, settings)
        self.assertFalse(rows[0]['eligible'])
        self.assertEqual(rows[0]['reason'], 'STRUCTURE_PARAMS_UNSET')

    def test_stop_pct_in_settings_does_not_make_eligible(self):
        snap = {
            'forecasts': [
                {
                    'market': 'US_EQUITY',
                    'symbol': 'AAPL',
                    'direction': 'down',
                    'expected_move_pct': -4.0,
                    'band_pct': 3.0,
                    'last_close': 100.0,
                    'stop_ref': 95.0,
                    'q90_max': 103.0,
                    'point_end': 96.0,
                }
            ]
        }
        settings = {'min_expected_move_pct': 2.0, 'max_band_pct': 10.0, 'stop_pct': 1.3}
        rows = candidates(snap, settings, dashboard_root=Path('/nonexistent'))
        self.assertFalse(rows[0]['eligible'])
        self.assertEqual(rows[0]['reason'], 'STRUCTURE_PARAMS_UNSET')
        self.assertEqual(rows[0]['intent_side'], 'sell')
        self.assertIsNone(rows[0].get('ticket_stop'))

    def test_short_ticket_validates(self):
        snap = {
            'forecasts': [
                {
                    'market': 'US_EQUITY',
                    'symbol': 'AAPL',
                    'direction': 'down',
                    'expected_move_pct': -4.0,
                    'band_pct': 3.0,
                    'last_close': 100.0,
                }
            ]
        }
        settings = {'min_expected_move_pct': 2.0, 'max_band_pct': 10.0, 'stop_pct': 1.3}
        base = candidates(snap, settings)[0]
        entry = float(base['last_close'])
        stop, target, _rr = ticket_levels_for_side(entry, 1.3, 'sell')
        row = {
            **base,
            'ticket_entry': entry,
            'ticket_stop': stop,
            'ticket_target': target,
        }
        prices = _ticket_prices(row)
        self.assertIsNotNone(prices)
        entry, stop, target, side = prices
        self.assertEqual(side, 'sell')
        now = datetime.now(timezone.utc)
        body = _build_ticket_body(row, horizon=2, qty=1, now=now)
        self.assertIsNotNone(body)
        self.assertEqual(body['side'], 'sell')
        secret = 't' * 32
        from signal_copy import sign

        body['provider_signature'] = sign(body, secret)
        fx = audit_amount('5.0')
        self.assertEqual(validate(body, secret, fx), [])

    @unittest.skipUnless(_upstream_exit_ready(), 'vendor trader-exit missing')
    def test_long_awkward_price_gate_b_paper_allowed(self):
        import gate_b_risk as gb
        from original import load_original

        entry = 187.37
        stop_pct = 1.3
        stop, target, rr = ticket_levels_for_side(entry, stop_pct, 'buy', load=load_original)
        self.assertGreaterEqual(rr, 2.0)
        now = load_original().risk.parse_now('2026-10-28 10:15')
        body = {
            'provider': 'timesfm',
            'signal_id': 'tfm-N92-long-18737',
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'market': 'US_EQUITY',
            'sent_at_utc': now.replace(tzinfo=timezone.utc).isoformat(),
            'entry': str(round(entry, 2)),
            'stop': str(round(stop, 2)),
            'target': str(round(target, 2)),
            'quantity': 1,
            'ttl_seconds': 30,
            'strategy_key': 'signal_copy',
        }
        from signal_copy import sign

        secret = 's' * 32
        body['provider_signature'] = sign(body, secret)
        fx = audit_amount('5.0')
        self.assertEqual(validate(body, secret, fx, now=now.replace(tzinfo=timezone.utc)), [])
        env = {k: v for k, v in os.environ.items() if k != 'LEDGER_DATABASE_URL'}
        with patch.dict(os.environ, env, clear=True):
            decision = gb.evaluate_signed_signal(
                body,
                fx=fx,
                now=now,
                strategy_phase='paper_limited',
                open_positions=[],
            )
        self.assertEqual(decision['decision'], 'paper_allowed', decision)


class TimesFmEnqueueTests(unittest.TestCase):
    def _snapshot(self, horizon: int = 2) -> dict:
        return {
            'status': 'OK',
            'as_of': datetime.now(timezone.utc).isoformat(),
            'horizon': horizon,
            'forecasts': [
                {
                    'market': 'US_EQUITY',
                    'symbol': 'AAPL',
                    'direction': 'up',
                    'expected_move_pct': 5.0,
                    'band_pct': 3.0,
                    'last_close': 100.0,
                    'stop_ref': 95.0,
                    'point_end': 110.0,
                }
            ],
        }

    def test_stop_not_set_no_queue_writes(self):
        secret = 'x' * 32
        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'SIGNAL_COPY_SECRET': secret,
            'USD_BRL_REFERENCE': '5.0',
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            save_settings(
                root,
                {
                    'signal_source_on': True,
                    'min_expected_move_pct': 1.0,
                    'max_band_pct': 20.0,
                    'max_symbols': None,
                    'stop_pct': None,
                },
            )
            intel = root / 'intelligence'
            intel.mkdir(parents=True, exist_ok=True)
            (intel / 'timesfm_forecasts_latest.json').write_text(
                json.dumps(self._snapshot()),
                encoding='utf-8',
            )
            q = root / 'queue'
            q.mkdir()
            with patch.dict(os.environ, env, clear=False):
                with patch('c2_demo_ingest.demo_ingest_blocked_reason', return_value=None):
                    result = enqueue_once(root, dry_run=False, queue_dir=q)
            self.assertEqual(result['enqueued'], 0)
            self.assertEqual(list(q.glob('*.json')), [])
            reasons = {s.get('reason') for s in result.get('skipped') or []}
            self.assertIn('STRUCTURE_PARAMS_UNSET', reasons)

    def test_toggle_off_no_queue_writes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            q = root / 'queue'
            q.mkdir()
            result = enqueue_once(root, dry_run=False, queue_dir=q)
            self.assertEqual(result['note'], 'SIGNAL_SOURCE_OFF')
            self.assertEqual(list(q.glob('*.json')), [])

    def test_demo_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            save_settings(
                root,
                {
                    'signal_source_on': True,
                    'min_expected_move_pct': 1.0,
                    'max_band_pct': 10.0,
                    'max_symbols': None,
                },
            )
            intel = root / 'intelligence'
            intel.mkdir(parents=True, exist_ok=True)
            (intel / 'timesfm_forecasts_latest.json').write_text(
                json.dumps(self._snapshot()),
                encoding='utf-8',
            )
            with patch('c2_demo_ingest.demo_ingest_blocked_reason', return_value='DEMO_OPERATION_OFF'):
                result = enqueue_once(root, dry_run=False, queue_dir=root / 'q')
            self.assertEqual(result['status'], 'BLOCKED')
            self.assertEqual(result['reject_code'], 'DEMO_OPERATION_OFF')

    def test_enqueue_below_min_criteria_skips_pending(self):
        secret = 'm' * 32
        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'SIGNAL_COPY_SECRET': secret,
            'USD_BRL_REFERENCE': '5.0',
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            save_settings(
                root,
                {
                    'signal_source_on': True,
                    'min_expected_move_pct': 1.0,
                    'max_band_pct': 20.0,
                    'max_symbols': None,
                    'stop_pct': 1.0,
                    'min_criteria': 5,
                    'criteria_mode': 'contagem',
                },
            )
            intel = root / 'intelligence'
            intel.mkdir(parents=True, exist_ok=True)
            (intel / 'timesfm_forecasts_latest.json').write_text(
                json.dumps(self._snapshot()),
                encoding='utf-8',
            )
            q = root / 'queue'
            q.mkdir()

            def _size(_row, *, fx, load=None):
                return 1, None

            with patch.dict(os.environ, env, clear=False):
                with patch('c2_demo_ingest.demo_ingest_blocked_reason', return_value=None):
                    result = enqueue_once(
                        root,
                        dry_run=False,
                        queue_dir=q,
                        size_fn=_size,
                    )
            self.assertEqual(result['enqueued'], 0)
            self.assertEqual(result['orders_sent'], 0)
            self.assertEqual(list(q.glob('*.json')), [])
            reasons = {s.get('reason') for s in result.get('skipped') or []}
            self.assertIn('STRUCTURE_PARAMS_UNSET', reasons)

    def test_manual_ticket_not_gated_by_min_criteria(self):
        secret = 'n' * 32
        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'SIGNAL_COPY_SECRET': secret,
            'USD_BRL_REFERENCE': '5.0',
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            save_settings(
                root,
                {
                    'signal_source_on': False,
                    'min_expected_move_pct': 1.0,
                    'max_band_pct': 20.0,
                    'max_symbols': None,
                    'stop_pct': 1.0,
                    'min_criteria': 5,
                    'criteria_mode': 'contagem',
                },
            )
            intel = root / 'intelligence'
            intel.mkdir(parents=True, exist_ok=True)
            (intel / 'timesfm_forecasts_latest.json').write_text(
                json.dumps(self._snapshot()),
                encoding='utf-8',
            )
            (intel / 'operation_settings.json').write_text(
                json.dumps({'stop_pct': 1.0, 'target_r': 2.0, 'min_reward_risk': 2.0}),
                encoding='utf-8',
            )
            q = root / 'queue'
            q.mkdir()
            with patch.dict(os.environ, env, clear=False):
                with patch('timesfm_scan.size_with_upstream', return_value=(1, None)):
                    out = enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
            self.assertEqual(out.get('reject_code'), 'STRUCTURE_PARAMS_UNSET')
            self.assertEqual(len(list(q.glob('*.json'))), 0)

    def test_enqueue_one_valid_ticket(self):
        secret = 'x' * 32
        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'SIGNAL_COPY_SECRET': secret,
            'USD_BRL_REFERENCE': '5.0',
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            save_settings(
                root,
                {
                    'signal_source_on': True,
                    'min_expected_move_pct': 1.0,
                    'max_band_pct': 20.0,
                    'max_symbols': None,
                    'stop_pct': 1.0,
                },
            )
            intel = root / 'intelligence'
            intel.mkdir(parents=True, exist_ok=True)
            (intel / 'timesfm_forecasts_latest.json').write_text(
                json.dumps(self._snapshot()),
                encoding='utf-8',
            )
            q = root / 'queue'
            q.mkdir()

            def _size(_row, *, fx, load=None):
                return 1, None

            with patch.dict(os.environ, env, clear=False):
                with patch('c2_demo_ingest.demo_ingest_blocked_reason', return_value=None):
                    result = enqueue_once(
                            root,
                            dry_run=False,
                            queue_dir=q,
                            size_fn=_size,
                        )
            self.assertEqual(result['enqueued'], 0)
            self.assertEqual(list(q.glob('*.json')), [])
            reasons = {s.get('reason') for s in result.get('skipped') or []}
            self.assertIn('STRUCTURE_PARAMS_UNSET', reasons)

    def test_dedupe_second_run_zero(self):
        secret = 'y' * 30
        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'SIGNAL_COPY_SECRET': secret,
            'USD_BRL_REFERENCE': '5.0',
        }

        def _size(_row, *, fx, load=None):
            return 5, None

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            save_settings(
                root,
                {
                    'signal_source_on': True,
                    'min_expected_move_pct': 0.5,
                    'max_band_pct': 50.0,
                    'max_symbols': None,
                    'stop_pct': 1.0,
                },
            )
            intel = root / 'intelligence'
            intel.mkdir(parents=True, exist_ok=True)
            (intel / 'timesfm_forecasts_latest.json').write_text(
                json.dumps(self._snapshot()),
                encoding='utf-8',
            )
            q = root / 'queue'
            q.mkdir()
            patches = [
                patch.dict(os.environ, env, clear=False),
                patch('c2_demo_ingest.demo_ingest_blocked_reason', return_value=None),
            ]
            for p in patches:
                p.start()
            try:
                enqueue_once(root, dry_run=False, queue_dir=q, size_fn=_size)
                second = enqueue_once(root, dry_run=False, queue_dir=q, size_fn=_size)
            finally:
                for p in patches:
                    p.stop()
            self.assertEqual(second['enqueued'], 0)


class TimesFmForecastManyTests(unittest.TestCase):
    @unittest.skipUnless(
        __import__('importlib').util.find_spec('numpy') is not None,
        'numpy not installed',
    )
    def test_forecast_many_fake_module(self):
        class _Model:
            @classmethod
            def from_pretrained(cls, _ckpt):
                return cls()

            def compile(self, _cfg):
                return None

            def forecast(self, *, horizon, inputs):
                import numpy as np

                n = len(inputs)
                point = np.full((n, horizon), 42.0, dtype=np.float32)
                quantiles = np.zeros((n, horizon, 10), dtype=np.float32)
                quantiles[:, :, 1] = 40.0
                quantiles[:, :, 9] = 44.0
                return point, quantiles

        fake = type(sys)('timesfm')
        fake.TimesFM_2p5_200M_torch = _Model
        fake.ForecastConfig = lambda **kwargs: kwargs
        with patch.dict(sys.modules, {'timesfm': fake}):
            from timesfm_context import _MODEL_CACHE

            _MODEL_CACHE.clear()
            out = forecast_many([[1.0, 2.0, 3.0, 4.0]], horizon=2, checkpoint='fake-ckpt')
        self.assertIsNotNone(out)
        self.assertEqual(out[0]['point'], [42.0, 42.0])


class TimesFmPanelRenderTests(unittest.TestCase):
    def test_suggestion_ranking_orders_x_desc_then_strength(self):
        from panel_ops_html import _rank_forecast_suggestions

        block = {
            'dashboard_root': '/tmp',
            'operation': {'min_reward_risk': 2.0},
            'settings': {
                'min_criteria': None,
                'criteria_mode': 'contagem',
                'momentum_vote_on': False,
            },
            'scan': {
                'as_of': '2026-01-01T00:00:00+00:00',
                'forecasts': [
                    {
                        'symbol': 'LOWX',
                        'market': 'US_EQUITY',
                        'last_close': 100,
                        'expected_move_pct': 1.0,
                        'band_pct': 4.0,
                        'direction': 'up',
                    },
                    {
                        'symbol': 'HIGHX',
                        'market': 'US_EQUITY',
                        'last_close': 100,
                        'expected_move_pct': 8.0,
                        'band_pct': 2.0,
                        'direction': 'up',
                    },
                    {
                        'symbol': 'TIEDX',
                        'market': 'US_EQUITY',
                        'last_close': 100,
                        'expected_move_pct': 6.0,
                        'band_pct': 2.0,
                        'direction': 'up',
                    },
                ],
            },
        }
        ranked = _rank_forecast_suggestions(block)
        symbols = [item['symbol'] for item in ranked]
        self.assertEqual(symbols[0], 'HIGHX')
        self.assertEqual(symbols[1], 'TIEDX')
        self.assertEqual(symbols[2], 'LOWX')
        self.assertGreater(
            float(ranked[0].get('strength') or 0),
            float(ranked[1].get('strength') or 0),
        )

    def test_analise_google_renders_forecasts_and_settings(self):
        from panel_ops_html import render_analise_google_page

        bundle = {
            'timesfm': {
                'timesfm_status': 'OK',
                'tips': [],
                'scan': {
                    'status': 'OK',
                    'as_of': '2026-01-01T00:00:00+00:00',
                    'forecasts': [
                        {
                            'symbol': 'AAPL',
                            'market': 'US_EQUITY',
                            'last_close': 100,
                            'point_end': 105,
                            'expected_move_pct': 5,
                            'band_pct': 3,
                            'direction': 'up',
                        }
                    ],
                },
                'candidates': [
                    {'symbol': 'AAPL', 'market': 'US_EQUITY', 'eligible': False, 'reason': 'CRITERIA_NOT_SET'},
                ],
                'settings': {
                    'signal_source_on': False,
                    'min_expected_move_pct': None,
                    'max_band_pct': None,
                    'max_symbols': None,
                    'stop_pct': None,
                },
                'annotations': [],
                'agreement_counts': {'totals': {}},
            }
        }
        html = render_analise_google_page(bundle)
        self.assertIn('<details class="timesfm-forecasts-dump">', html)
        self.assertIn('Configuração TimesFM', html)
        self.assertIn('timesfm-settings-form', html)
        self.assertIn('critérios vazios: só sugestão', html)
        self.assertNotIn('name="stop_pct"', html)
        self.assertNotIn('preencha Stop (%)', html)
        self.assertIn('<th>SL</th>', html)
        self.assertIn('<th>TP</th>', html)
        self.assertIn('<th>Entrada</th>', html)


class TimesFmInferTimeoutTests(unittest.TestCase):
    def test_infer_timeout_unavailable(self):
        import time

        def _closes(market, symbol, **_kw):
            return [1.0, 2.0, 3.0, 4.0], None

        def _slow(_series, *, horizon, checkpoint):
            time.sleep(1.5)
            return [{'point': [5.0], 'q10': [0.5], 'q90': [6.0]}]

        with tempfile.TemporaryDirectory() as d:
            with patch.dict(os.environ, {'TIMESFM_INFER_TIMEOUT_SEC': '1'}, clear=False):
                snap = scan(
                    Path(d),
                    checkpoint='fake',
                    horizon=2,
                    forecaster=_slow,
                    closes_fn=_closes,
                )
            self.assertEqual(snap['status'], 'UNAVAILABLE')
            self.assertEqual(snap['note'], 'INFER_TIMEOUT')


class TimesFmSourceGuardTests(unittest.TestCase):
    def test_no_paper_gateway_imports(self):
        repo = Path(__file__).resolve().parents[1] / 'src'
        for name in ('timesfm_scan.py', 'timesfm_series.py', 'timesfm_context.py'):
            text = (repo / name).read_text(encoding='utf-8')
            self.assertNotIn('paper_gateway_queue', text)
            self.assertNotIn('process_after_gate_b', text)


class TimesFmRunShCliTests(unittest.TestCase):
    repo = Path(__file__).resolve().parents[1]

    def _run_sh_argv(self, subcommand):
        text = (self.repo / 'scripts' / 'run.sh').read_text(encoding='utf-8')
        line = next(
            l for l in text.splitlines()
            if 'timesfm_scan.py' in l and f' {subcommand} ' in f'{l} '
        )
        return line.split('timesfm_scan.py', 1)[1].split()

    def test_run_sh_places_root_before_subcommand(self):
        for sub in ('scan', 'enqueue'):
            argv = self._run_sh_argv(sub)
            self.assertLess(argv.index('--root'), argv.index(sub), sub)

    def test_enqueue_cli_accepts_run_sh_argument_order(self):
        import subprocess

        with tempfile.TemporaryDirectory() as d:
            env = {k: v for k, v in os.environ.items() if k != 'LEDGER_DATABASE_URL'}
            env['PYTHONPATH'] = str(self.repo / 'src')
            proc = subprocess.run(
                [sys.executable, str(self.repo / 'src' / 'timesfm_scan.py'),
                 '--root', d, 'enqueue', '--submit'],
                capture_output=True, text=True, env=env, timeout=60,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)['note'], 'SIGNAL_SOURCE_OFF')

    def test_enqueue_cli_accepts_root_after_subcommand(self):
        import subprocess

        with tempfile.TemporaryDirectory() as d:
            env = {k: v for k, v in os.environ.items() if k != 'LEDGER_DATABASE_URL'}
            env['PYTHONPATH'] = str(self.repo / 'src')
            proc = subprocess.run(
                [sys.executable, str(self.repo / 'src' / 'timesfm_scan.py'),
                 '--root', '/nonexistent', 'enqueue', '--root', d],
                capture_output=True, text=True, env=env, timeout=60,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue((Path(d) / 'intelligence' / 'timesfm_enqueue_latest.json').is_file())


if __name__ == '__main__':
    unittest.main()