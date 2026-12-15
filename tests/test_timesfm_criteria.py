import inspect
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import timesfm_criteria as crit
from timesfm_scan import enqueue_once, save_settings


def _base_signal(**overrides):
    body = {
        'symbol': 'AAPL',
        'side': 'buy',
        'entry': '100',
        'stop': '99',
        'target': '104',
        'strategy_key': 'signal_copy',
    }
    body.update(overrides)
    return body


def _orb_ny_open(session_date='2026-10-27', hour=11, minute=0):
    y, m, d = (int(p) for p in session_date.split('-'))
    return datetime(y, m, d, hour, minute, tzinfo=ZoneInfo('America/New_York'))


def _forecast(symbol='AAPL', direction='up', move=4.0, band=2.0):
    return {
        'symbol': symbol,
        'direction': direction,
        'expected_move_pct': move,
        'band_pct': band,
        'last_close': 100.0,
    }


class TimesFmCriteriaModuleTests(unittest.TestCase):
    def test_module_does_not_import_paper_gateway_queue(self):
        src = inspect.getsource(crit)
        self.assertNotIn('paper_gateway_queue', src)


class TimesFmCriteriaMinimumTests(unittest.TestCase):
    def test_null_minimum_annotate_only_contagem(self):
        mod = crit
        ctx = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast()],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
        )
        out = mod.evaluate_minimum(ctx)
        self.assertTrue(out['pass'])
        self.assertIsNone(out.get('reject_code'))

    def test_contagem_below_minimum_rejects(self):
        mod = crit
        ctx = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast()],
            annotation={'agreement': 'discorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': 3, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
        )
        out = mod.evaluate_minimum(ctx)
        self.assertFalse(out['pass'])
        self.assertEqual(out['reject_code'], 'TIMESFM_CRITERIA_BELOW_MIN')

    def test_contagem_equal_minimum_passes(self):
        mod = crit
        ctx = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast(move=6.0, band=2.0), _forecast(symbol='MSFT', move=2.0, band=2.0)],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': 2, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
            day_report=None,
        )
        scored = mod.score_context(ctx)
        self.assertGreaterEqual(scored['x'], 2)
        out = mod.evaluate_minimum({**ctx, **scored})
        self.assertTrue(out['pass'])

    def test_percent_mode_one_of_two_at_fifty_passes(self):
        mod = crit
        ctx = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast(), _forecast(symbol='MSFT', move=8.0, band=2.0)],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': 50, 'criteria_mode': 'percentual', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
        )
        scored = mod.score_context(ctx)
        self.assertEqual(scored['y'], 3)
        self.assertEqual(scored['x'], 2)
        self.assertGreaterEqual(scored['x'] * 100, 50 * scored['y'])
        out = mod.evaluate_minimum({**ctx, **scored})
        self.assertTrue(out['pass'])

    def test_percent_mode_one_of_three_at_thirty_four_fails(self):
        mod = crit
        ctx = mod.build_context(
            signal=_base_signal(target='101'),
            scan_rows=[_forecast(), _forecast(symbol='MSFT', move=8.0, band=2.0)],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': 34, 'criteria_mode': 'percentual', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
        )
        scored = mod.score_context(ctx)
        self.assertEqual(scored['y'], 3)
        self.assertEqual(scored['x'], 1)
        self.assertLess(scored['x'] * 100, 34 * scored['y'])
        out = mod.evaluate_minimum({**ctx, **scored})
        self.assertFalse(out['pass'])
        self.assertEqual(out['reject_code'], 'TIMESFM_CRITERIA_BELOW_MIN')

    def test_sem_previsao_forex_with_minimum_skips_filter(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            save_settings(root, {'min_criteria': 2, 'criteria_mode': 'contagem', 'momentum_vote_on': False})
            signal = {
                'symbol': 'EUR_USD',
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

    def test_snapshot_error_fail_open_when_minimum_empty(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            save_settings(root, {'min_criteria': None, 'criteria_mode': 'contagem'})
            with patch('timesfm_scan.load_snapshot', side_effect=RuntimeError('boom')):
                out = crit.evaluate_signal_criteria(_base_signal(), root)
        self.assertTrue(out['pass'])

    def test_snapshot_error_rejects_when_minimum_armed(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            save_settings(root, {'min_criteria': 2, 'criteria_mode': 'contagem'})
            with patch('timesfm_scan.load_snapshot', side_effect=RuntimeError('boom')):
                out = crit.evaluate_signal_criteria(_base_signal(), root)
        self.assertFalse(out['pass'])
        self.assertEqual(out['reject_code'], 'TIMESFM_CRITERIA_UNAVAILABLE')

    def test_y_zero_including_sem_previsao_passes(self):
        mod = crit
        ctx = mod.build_context(
            signal={'symbol': 'EURUSD', 'side': 'buy', 'strategy_key': 'signal_copy'},
            scan_rows=[],
            annotation={'agreement': 'sem_previsao'},
            settings={'min_criteria': 5, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
        )
        scored = mod.score_context(ctx)
        self.assertEqual(scored['y'], 0)
        out = mod.evaluate_minimum({**ctx, **scored})
        self.assertTrue(out['pass'])

    def test_contagem_minimum_larger_than_y_blocks_even_when_x_equals_y(self):
        mod = crit
        ctx = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast()],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': 4, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
        )
        scored = mod.score_context(ctx)
        self.assertEqual(scored['x'], scored['y'])
        self.assertLess(scored['y'], 4)
        out = mod.evaluate_minimum({**ctx, **scored})
        self.assertFalse(out['pass'])


class TimesFmCriteriaStrengthOrbMomentumTests(unittest.TestCase):
    def test_strength_uses_scan_median_not_hardcoded(self):
        mod = crit
        rows = [
            _forecast(move=4.0, band=2.0),
            _forecast(symbol='MSFT', move=2.0, band=2.0),
            _forecast(symbol='NVDA', move=1.0, band=2.0),
        ]
        ctx = mod.build_context(
            signal=_base_signal(symbol='MSFT'),
            scan_rows=rows,
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
        )
        scored = mod.score_context(ctx)
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('strength'), 'pass')

    def test_strength_below_median_fails(self):
        mod = crit
        rows = [
            _forecast(move=6.0, band=2.0),
            _forecast(symbol='MSFT', move=1.0, band=2.0),
        ]
        ctx = mod.build_context(
            signal=_base_signal(symbol='MSFT'),
            scan_rows=rows,
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
        )
        scored = mod.score_context(ctx)
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('strength'), 'fail')

    def test_orb_missing_day_file_is_na_without_urlopen(self):
        mod = crit
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            ctx = mod.build_context(
                signal=_base_signal(),
                scan_rows=[_forecast()],
                annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
                settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
                operation={'min_reward_risk': 2.0},
                dashboard_root=root,
            )
            with patch('urllib.request.urlopen') as net:
                scored = mod.score_context(ctx)
                net.assert_not_called()
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('orb'), 'na')

    def test_orb_outside_window_blocker_is_na(self):
        mod = crit
        fixed = '2026-10-27'
        day = {
            'session': fixed,
            'candidates': [
                {
                    'symbol': 'AAPL',
                    'session': fixed,
                    'blockers': ['OUTSIDE_ORB_WINDOW'],
                    'research_setup': None,
                }
            ],
        }
        ctx = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast()],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
            day_report=day,
        )
        with patch.object(mod, '_ny_now', return_value=_orb_ny_open(fixed)):
            scored = mod.score_context(ctx)
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('orb'), 'na')

    def test_orb_inside_window_no_setup_fails(self):
        mod = crit
        fixed = '2026-10-27'
        day = {
            'session': fixed,
            'candidates': [
                {
                    'symbol': 'AAPL',
                    'session': fixed,
                    'blockers': ['NO_ORB_BREAKOUT'],
                    'research_setup': None,
                    'research_setups': {'LONG': None, 'SHORT': None},
                }
            ],
        }
        ctx = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast()],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
            day_report=day,
        )
        with patch.object(mod, '_ny_now', return_value=_orb_ny_open(fixed)):
            scored = mod.score_context(ctx)
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('orb'), 'fail')

    def test_orb_long_only_legacy_setup_short_fails_long_passes(self):
        mod = crit
        fixed = '2026-10-27'
        setup = {'kind': 'ORB_15M_BREAKOUT', 'side': 'LONG'}
        day = {
            'session': fixed,
            'candidates': [
                {
                    'symbol': 'AAPL',
                    'session': fixed,
                    'research_setup': setup,
                    'research_setups': {'LONG': setup, 'SHORT': None},
                }
            ],
        }
        base = dict(
            scan_rows=[_forecast()],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
            day_report=day,
        )
        with patch.object(mod, '_ny_now', return_value=_orb_ny_open(fixed)):
            long_scored = mod.score_context(mod.build_context(signal=_base_signal(side='buy'), **base))
            short_scored = mod.score_context(
                mod.build_context(
                    signal=_base_signal(side='sell'),
                    scan_rows=[_forecast(direction='down')],
                    annotation=base['annotation'],
                    settings=base['settings'],
                    operation=base['operation'],
                    day_report=day,
                )
            )
        long_by = {it['id']: it['status'] for it in long_scored['items']}
        short_by = {it['id']: it['status'] for it in short_scored['items']}
        self.assertEqual(long_by.get('orb'), 'pass')
        self.assertEqual(short_by.get('orb'), 'fail')

    def test_orb_market_data_unavailable_is_na(self):
        mod = crit
        fixed = '2026-10-27'
        day = {
            'session': fixed,
            'candidates': [
                {
                    'symbol': 'AAPL',
                    'session': fixed,
                    'blockers': ['MARKET_DATA_UNAVAILABLE'],
                    'research_setup': None,
                }
            ],
        }
        ctx = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast()],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
            day_report=day,
        )
        with patch.object(mod, '_ny_now', return_value=_orb_ny_open(fixed)):
            scored = mod.score_context(ctx)
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('orb'), 'na')

    def test_missing_bar_blockers_are_na_not_fail(self):
        mod = crit
        fixed = '2026-10-27'
        for code in (
            'OPENING_BARS_MISSING',
            'OPENING_BARS_DUPLICATED',
            'NO_COMPLETED_CONFIRMATION_BAR',
        ):
            with self.subTest(blocker=code):
                day = {
                    'session': fixed,
                    'candidates': [
                        {
                            'symbol': 'AAPL',
                            'session': fixed,
                            'blockers': [code],
                            'research_setup': None,
                        }
                    ],
                }
                ctx = mod.build_context(
                    signal=_base_signal(),
                    scan_rows=[_forecast()],
                    annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
                    settings={
                        'min_criteria': None,
                        'criteria_mode': 'contagem',
                        'momentum_vote_on': False,
                    },
                    operation={'min_reward_risk': 2.0},
                    day_report=day,
                )
                with patch.object(mod, '_ny_now', return_value=_orb_ny_open(fixed)):
                    scored = mod.score_context(ctx)
                by_id = {it['id']: it['status'] for it in scored['items']}
                self.assertEqual(by_id.get('orb'), 'na')
                self.assertEqual(scored['y'], scored['y_total'] - scored['z_na'])

    def test_missing_bar_blocker_excluded_from_percent_gate(self):
        mod = crit
        fixed = '2026-10-27'
        base_day = {
            'session': fixed,
            'candidates': [
                {
                    'symbol': 'AAPL',
                    'session': fixed,
                    'research_setup': None,
                    'research_setups': {'LONG': None, 'SHORT': None},
                }
            ],
        }
        settings_pct = {'min_criteria': 100, 'criteria_mode': 'percentual', 'momentum_vote_on': False}
        for blocker, orb_expect in (
            ('OPENING_BARS_MISSING', 'na'),
            ('NO_ORB_BREAKOUT', 'fail'),
        ):
            with self.subTest(blocker=blocker, orb=orb_expect):
                day = {
                    **base_day,
                    'candidates': [
                        {**base_day['candidates'][0], 'blockers': [blocker]},
                    ],
                }
                ctx = mod.build_context(
                    signal=_base_signal(),
                    scan_rows=[_forecast()],
                    annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
                    settings=settings_pct,
                    operation={'min_reward_risk': 2.0},
                    day_report=day,
                )
                with patch.object(mod, '_ny_now', return_value=_orb_ny_open(fixed)):
                    scored = mod.score_context(ctx)
                by_id = {it['id']: it['status'] for it in scored['items']}
                self.assertEqual(by_id.get('orb'), orb_expect)
                verdict = mod.evaluate_minimum({**scored, 'settings': settings_pct})
                if orb_expect == 'na':
                    self.assertTrue(verdict['pass'])
                else:
                    self.assertFalse(verdict['pass'])
                    self.assertEqual(verdict['reject_code'], 'TIMESFM_CRITERIA_BELOW_MIN')

    def test_enqueue_once_and_worker_call_evaluate_signal_criteria(self):
        scan_src = (Path(__file__).resolve().parents[1] / 'src' / 'timesfm_scan.py').read_text(
            encoding='utf-8'
        )
        worker_src = (
            Path(__file__).resolve().parents[1] / 'src' / 'tradingview_worker.py'
        ).read_text(encoding='utf-8')
        self.assertIn('evaluate_signal_criteria', scan_src)
        self.assertIn('evaluate_signal_criteria(body, root)', scan_src)
        self.assertIn('evaluate_signal_criteria', worker_src)
        self.assertIn('evaluate_signal_criteria(obj, root)', worker_src)

    def test_orb_short_side_uses_research_setups(self):
        mod = crit
        fixed = '2026-10-27'
        day = {
            'session': fixed,
            'candidates': [
                {
                    'symbol': 'AAPL',
                    'session': fixed,
                    'research_setup': None,
                    'research_setups': {
                        'LONG': None,
                        'SHORT': {'kind': 'ORB_15M_BREAKDOWN'},
                    },
                }
            ],
        }
        ctx = mod.build_context(
            signal=_base_signal(side='sell'),
            scan_rows=[_forecast(direction='down')],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
            day_report=day,
        )
        with patch.object(mod, '_ny_now', return_value=_orb_ny_open(fixed)):
            scored = mod.score_context(ctx)
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('orb'), 'pass')

    def test_orb_session_from_market_time_ny(self):
        mod = crit
        fixed = '2026-10-27'
        day = {
            'market_time_ny': f'{fixed}T11:00:00-04:00',
            'candidates': [
                {
                    'symbol': 'AAPL',
                    'session': fixed,
                    'research_setup': {'kind': 'ORB_15M_BREAKOUT'},
                }
            ],
        }
        ctx = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast()],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
            day_report=day,
        )
        with patch.object(mod, '_ny_now', return_value=_orb_ny_open(fixed)):
            scored = mod.score_context(ctx)
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('orb'), 'pass')

    def test_orb_wrong_session_date_is_na(self):
        mod = crit
        day = {
            'session': '2026-01-01',
            'candidates': [
                {
                    'symbol': 'AAPL',
                    'research_setup': {'kind': 'ORB_15M_BREAKOUT'},
                }
            ],
        }
        ctx = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast()],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
            day_report=day,
        )
        with patch.object(mod, '_ny_now', return_value=_orb_ny_open('2026-10-27')):
            scored = mod.score_context(ctx)
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('orb'), 'na')

    def test_momentum_on_lab_signal_pass_and_fail(self):
        mod = crit
        bars = [{'close': float(i)} for i in range(8)]
        ctx_pass = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast()],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': True},
            operation={'min_reward_risk': 2.0},
            momentum_bars=bars,
        )
        with patch('lab.signal', return_value=True):
            scored = mod.score_context(ctx_pass)
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('momentum'), 'pass')
        with patch('lab.signal', return_value=False):
            scored = mod.score_context(ctx_pass)
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('momentum'), 'fail')

    def test_momentum_sell_side_stays_na_without_lab(self):
        mod = crit
        bars = [{'close': float(i)} for i in range(8)]
        ctx = mod.build_context(
            signal=_base_signal(side='sell'),
            scan_rows=[_forecast(direction='down')],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': True},
            operation={'min_reward_risk': 2.0},
            momentum_bars=bars,
        )
        with patch('lab.signal') as lab_sig:
            scored = mod.score_context(ctx)
            lab_sig.assert_not_called()
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('momentum'), 'na')

    def test_percent_mode_one_of_two_at_fifty_passes_fifty_one_fails(self):
        mod = crit
        base = {
            'x': 1,
            'y': 2,
            'items': [
                {'id': 'timesfm_agreement', 'status': 'pass'},
                {'id': 'strength', 'status': 'fail'},
                {'id': 'reward_risk', 'status': 'na'},
                {'id': 'orb', 'status': 'na'},
                {'id': 'momentum', 'status': 'na'},
            ],
        }
        ok = mod.evaluate_minimum(
            {**base, 'settings': {'min_criteria': 50, 'criteria_mode': 'percentual'}}
        )
        self.assertTrue(ok['pass'])
        bad = mod.evaluate_minimum(
            {**base, 'settings': {'min_criteria': 51, 'criteria_mode': 'percentual'}}
        )
        self.assertFalse(bad['pass'])
        self.assertEqual(bad['reject_code'], 'TIMESFM_CRITERIA_BELOW_MIN')

    def test_orb_today_session_matching_side_passes(self):
        mod = crit
        ny_today = '2026-10-27'
        day = {
            'session': ny_today,
            'candidates': [
                {
                    'symbol': 'AAPL',
                    'research_setup': {'kind': 'ORB_15M_BREAKOUT'},
                }
            ],
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            day_dir = root / 'day'
            day_dir.mkdir(parents=True)
            (day_dir / 'latest.json').write_text(json.dumps(day), encoding='utf-8')
            ctx = mod.build_context(
                signal=_base_signal(),
                scan_rows=[_forecast()],
                annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
                settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
                operation={'min_reward_risk': 2.0},
                dashboard_root=root,
            )
            with patch.object(mod, '_ny_now', return_value=_orb_ny_open(ny_today)):
                scored = mod.score_context(ctx)
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('orb'), 'pass')

    def test_not_a_weekday_blocker_is_na(self):
        mod = crit
        fixed = '2026-10-27'
        day = {
            'session': fixed,
            'candidates': [
                {
                    'symbol': 'AAPL',
                    'session': fixed,
                    'blockers': ['NOT_A_WEEKDAY'],
                    'research_setup': None,
                }
            ],
        }
        ctx = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast()],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
            day_report=day,
        )
        with patch.object(mod, '_ny_now', return_value=_orb_ny_open(fixed)):
            scored = mod.score_context(ctx)
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('orb'), 'na')

    def test_same_session_outside_quotes_window_is_na(self):
        mod = crit
        fixed = '2026-10-27'
        setup = {'kind': 'ORB_15M_BREAKOUT'}
        day = {
            'session': fixed,
            'candidates': [
                {
                    'symbol': 'AAPL',
                    'session': fixed,
                    'research_setup': setup,
                }
            ],
        }
        ctx = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast()],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
            day_report=day,
        )
        cases = [
            (_orb_ny_open(fixed, 9, 40), 'na'),
            (_orb_ny_open(fixed, 16, 0), 'na'),
            (datetime(2026, 10, 31, 11, 0, tzinfo=ZoneInfo('America/New_York')), 'na'),
            (_orb_ny_open(fixed, 11, 0), 'pass'),
        ]
        for when, expect in cases:
            with self.subTest(when=when.isoformat(), expect=expect):
                with patch.object(mod, '_ny_now', return_value=when):
                    scored = mod.score_context(ctx)
                by_id = {it['id']: it['status'] for it in scored['items']}
                self.assertEqual(by_id.get('orb'), expect)

    def test_execution_setup_outside_quotes_window_returns_none(self):
        mod = crit
        fixed = '2026-10-27'
        day = {
            'session': fixed,
            'candidates': [
                {
                    'symbol': 'AAPL',
                    'session': fixed,
                    'research_setups': {
                        'LONG': {
                            'opening_range_high': 101.0,
                            'opening_range_low': 99.0,
                            'confirmation_close': 102.0,
                        },
                        'SHORT': None,
                    },
                }
            ],
        }
        row = {'symbol': 'AAPL', 'direction': 'up'}
        with patch.object(mod, '_ny_now', return_value=_orb_ny_open(fixed, 9, 40)):
            self.assertIsNone(mod.orb_execution_setup_for_forecast(row, day))
        with patch.object(mod, '_ny_now', return_value=_orb_ny_open(fixed, 11, 0)):
            setup = mod.orb_execution_setup_for_forecast(row, day)
            self.assertIsInstance(setup, dict)
            self.assertIn('confirmation_close', setup)

    def test_momentum_off_listed_as_na_in_y_total_and_z(self):
        mod = crit
        ctx = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast()],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
        )
        scored = mod.score_context(ctx)
        ids = [it['id'] for it in scored['items']]
        self.assertIn('momentum', ids)
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('momentum'), 'na')
        self.assertEqual(scored.get('y_total'), 5)
        self.assertIsInstance(scored.get('z_na'), int)
        self.assertGreaterEqual(scored['z_na'], 1)
        self.assertEqual(scored['y'], scored['y_total'] - scored['z_na'])

    def test_momentum_on_without_bars_is_na_and_skips_closes_for(self):
        mod = crit
        ctx = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast()],
            annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': True},
            operation={'min_reward_risk': 2.0},
            momentum_bars=None,
        )
        with patch('timesfm_series.closes_for') as closes_for:
            scored = mod.score_context(ctx)
            closes_for.assert_not_called()
        by_id = {it['id']: it['status'] for it in scored['items']}
        self.assertEqual(by_id.get('momentum'), 'na')


class TimesFmCriteriaDayRadarIntegrationTests(unittest.TestCase):
    def test_orb_reads_run_output_breakout_and_outside_window(self):
        from day_radar import run

        mod = crit
        fixed = '2026-10-27'
        now = datetime(2026, 10, 27, 11, 0, tzinfo=ZoneInfo('America/New_York'))
        opening = [
            {'day': fixed, 'time': t, 'open': 100, 'high': 101, 'low': 99, 'close': 100, 'volume': 1000}
            for t in ('09:30', '09:35', '09:40')
        ]
        breakout = opening + [
            {
                'day': fixed,
                'time': '09:45',
                'open': 100,
                'high': 103,
                'low': 100,
                'close': 102,
                'volume': 3000,
            }
        ]
        early = datetime(2026, 10, 27, 9, 40, tzinfo=ZoneInfo('America/New_York'))
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            out = root / 'day' / 'latest.json'
            run(
                ['AAPL'],
                now_utc=now.astimezone(timezone.utc),
                fetch=lambda _s, _t: breakout,
                output=str(out),
            )
            base_kwargs = dict(
                scan_rows=[_forecast()],
                annotation={'agreement': 'concorda', 'as_of': '2026-01-01T00:00:00+00:00'},
                settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
                operation={'min_reward_risk': 2.0},
                dashboard_root=root,
            )
            with patch.object(mod, '_ny_now', return_value=now):
                long_scored = mod.score_context(mod.build_context(signal=_base_signal(side='buy'), **base_kwargs))
                short_scored = mod.score_context(
                    mod.build_context(
                        signal=_base_signal(side='sell'),
                        scan_rows=[_forecast(direction='down')],
                        annotation=base_kwargs['annotation'],
                        settings=base_kwargs['settings'],
                        operation=base_kwargs['operation'],
                        dashboard_root=root,
                    )
                )
            long_by = {it['id']: it['status'] for it in long_scored['items']}
            short_by = {it['id']: it['status'] for it in short_scored['items']}
            self.assertEqual(long_by.get('orb'), 'pass')
            self.assertEqual(short_by.get('orb'), 'fail')
            run(
                ['AAPL'],
                now_utc=early.astimezone(timezone.utc),
                fetch=lambda _s, _t: breakout,
                output=str(out),
            )
            with patch.object(mod, '_ny_now', return_value=early):
                early_scored = mod.score_context(mod.build_context(signal=_base_signal(), **base_kwargs))
            early_by = {it['id']: it['status'] for it in early_scored['items']}
            self.assertEqual(early_by.get('orb'), 'na')


class TimesFmSettingsCriteriaValidationTests(unittest.TestCase):
    def test_invalid_min_criteria_keeps_previous_file(self):
        mod = crit
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            save_settings(root, {'signal_source_on': False, 'min_criteria': 2, 'criteria_mode': 'contagem'})
            before = (root / 'intelligence' / 'timesfm_settings.json').read_text(encoding='utf-8')
            with self.assertRaises(ValueError):
                mod.save_timesfm_criteria_settings(root, {'min_criteria': 0, 'criteria_mode': 'contagem'})
            after = (root / 'intelligence' / 'timesfm_settings.json').read_text(encoding='utf-8')
            self.assertEqual(before, after)

    def test_stale_snapshot_still_used_with_as_of(self):
        mod = crit
        old = (datetime.now(timezone.utc) - __import__('datetime').timedelta(days=30)).isoformat()
        ctx = mod.build_context(
            signal=_base_signal(),
            scan_rows=[_forecast()],
            annotation={'agreement': 'concorda', 'as_of': old},
            settings={'min_criteria': None, 'criteria_mode': 'contagem', 'momentum_vote_on': False},
            operation={'min_reward_risk': 2.0},
        )
        scored = mod.score_context(ctx)
        self.assertEqual(scored.get('as_of'), old)


class TimesFmEnqueueStaleRegressionTests(unittest.TestCase):
    def test_enqueue_stale_snapshot_still_forecast_stale(self):
        secret = 'x' * 32
        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'SIGNAL_COPY_SECRET': secret,
            'USD_BRL_REFERENCE': '5.0',
        }
        stale = (datetime.now(timezone.utc) - __import__('datetime').timedelta(days=2)).isoformat()
        snap = {
            'status': 'OK',
            'as_of': stale,
            'horizon': 2,
            'forecasts': [
                {
                    'market': 'US_EQUITY',
                    'symbol': 'AAPL',
                    'direction': 'up',
                    'expected_move_pct': 5.0,
                    'band_pct': 3.0,
                    'last_close': 100.0,
                }
            ],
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
            (intel / 'timesfm_forecasts_latest.json').write_text(json.dumps(snap), encoding='utf-8')
            q = root / 'queue'
            q.mkdir()
            with patch.dict(os.environ, env, clear=False):
                with patch('c2_demo_ingest.demo_ingest_blocked_reason', return_value=None):
                    result = enqueue_once(root, dry_run=False, queue_dir=q)
            self.assertEqual(result.get('note'), 'FORECAST_STALE')
            self.assertEqual(result.get('enqueued', 0), 0)


class ScoreTimesFmSuggestionResilienceTests(unittest.TestCase):
    def test_bad_last_close_returns_unavailable_label(self):
        row = {
            'symbol': 'AAPL',
            'market': 'US_EQUITY',
            'direction': 'up',
            'expected_move_pct': 4.0,
            'band_pct': 2.0,
            'last_close': 'not-a-number',
        }
        scored = crit.score_timesfm_suggestion(
            row,
            scan_rows=[row],
            settings={'min_criteria': None, 'criteria_mode': 'contagem'},
            operation={'min_reward_risk': 2.0, 'stop_pct': 1.0},
            as_of='2026-01-01T00:00:00+00:00',
        )
        self.assertEqual(scored.get('count_label'), '—')
        self.assertEqual(scored.get('x'), 0)
        self.assertEqual(scored.get('y'), 0)


if __name__ == '__main__':
    unittest.main()