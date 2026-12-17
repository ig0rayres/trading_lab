import json
import os
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import gate_b_risk as gb
import operation_params as op


class OperationParamsDefaultsTests(unittest.TestCase):
    def test_missing_file_preserves_today_defaults(self):
        mod = op
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            loaded = mod.load_settings(root)
        self.assertIsNone(loaded.get('stop_pct'))
        self.assertAlmostEqual(float(loaded.get('target_r', 0)), 2.0)
        self.assertAlmostEqual(float(loaded.get('min_reward_risk', 0)), 2.0)
        self.assertIsNone(loaded.get('risk_pct'))
        self.assertNotAlmostEqual(float(loaded.get('risk_pct') or 0), 1.0)

    def test_unknown_key_rejected(self):
        mod = op
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                mod.save_settings(Path(d), {'stop_pct': 1.0, 'extra': 1})

    def test_one_shot_copy_timesfm_stop_when_operation_empty(self):
        mod = op
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            intel = root / 'intelligence'
            intel.mkdir(parents=True)
            (intel / 'timesfm_settings.json').write_text(
                json.dumps({'stop_pct': 1.25}),
                encoding='utf-8',
            )
            first = mod.load_settings(root)
            self.assertEqual(first.get('stop_pct'), 1.25)
            (intel / 'operation_settings.json').write_text(
                json.dumps({'stop_pct': 1.25, 'target_r': 2.0, 'min_reward_risk': 2.0}),
                encoding='utf-8',
            )
            second = mod.load_settings(root)
            self.assertEqual(second.get('stop_pct'), 1.25)


class OperationParamsInvalidNumberTests(unittest.TestCase):
    def test_null_stop_and_risk_remain_unset(self):
        mod = op
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            saved = mod.save_settings(
                root,
                {'stop_pct': None, 'risk_pct': None, 'target_r': 2.0, 'min_reward_risk': 2.0},
            )
            self.assertIsNone(saved['stop_pct'])
            self.assertIsNone(saved['risk_pct'])

    def test_null_target_fields_rejected(self):
        mod = op
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with self.assertRaises(ValueError):
                mod.save_settings(root, {'target_r': None})
            with self.assertRaises(ValueError):
                mod.save_settings(root, {'min_reward_risk': None})

    def test_non_finite_and_invalid_types_rejected(self):
        mod = op
        bad_values = [
            float('nan'),
            float('inf'),
            float('-inf'),
            -1.0,
            0,
            True,
            'abc',
        ]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / 'intelligence' / 'operation_settings.json'
            path.parent.mkdir(parents=True, exist_ok=True)
            baseline = json.dumps(
                {'stop_pct': 1.25, 'target_r': 2.0, 'min_reward_risk': 2.0, 'risk_pct': None},
                indent=2,
            )
            path.write_text(baseline, encoding='utf-8')
            for val in bad_values:
                for field in ('stop_pct', 'target_r', 'min_reward_risk', 'risk_pct'):
                    with self.subTest(field=field, val=val):
                        with self.assertRaises(ValueError):
                            mod.save_settings(root, {field: val})
                        self.assertEqual(path.read_text(encoding='utf-8'), baseline)

    def test_loaded_nan_risk_pct_uses_fixed_fifty_and_leaves_file(self):
        mod = op
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / 'intelligence' / 'operation_settings.json'
            path.parent.mkdir(parents=True)
            raw = json.dumps({'risk_pct': float('nan')}, indent=2)
            path.write_text(raw, encoding='utf-8')
            loaded = mod.load_settings(root)
            self.assertIsNone(loaded.get('risk_pct'))
            flags = OperationRiskBudgetTests._us_confirmed_flags()
            usd, _meta = mod.resolve_max_loss_usd(
                root,
                env={'USD_BRL_REFERENCE': '5'},
                flags=flags,
            )
            self.assertAlmostEqual(usd, 10.0)
            self.assertIn('nan', path.read_text(encoding='utf-8').lower())

    def test_loaded_negative_and_non_numeric_fields_use_defaults(self):
        mod = op
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / 'intelligence' / 'operation_settings.json'
            path.parent.mkdir(parents=True)
            path.write_text(
                json.dumps(
                    {
                        'risk_pct': -2.0,
                        'target_r': 'bad',
                        'min_reward_risk': 0,
                        'stop_pct': True,
                    },
                    indent=2,
                ),
                encoding='utf-8',
            )
            loaded = mod.load_settings(root)
            self.assertIsNone(loaded.get('risk_pct'))
            self.assertEqual(loaded.get('target_r'), mod.DEFAULT_SETTINGS['target_r'])
            self.assertEqual(loaded.get('min_reward_risk'), mod.DEFAULT_SETTINGS['min_reward_risk'])
            self.assertIsNone(loaded.get('stop_pct'))

    def test_loaded_overflowing_pivot_bars_uses_default(self):
        mod = op
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / 'intelligence' / 'operation_settings.json'
            path.parent.mkdir(parents=True)
            path.write_text('{"structure_pivot_bars": 1e400, "risk_pct": 2.0}', encoding='utf-8')
            loaded = mod.load_settings(root)
            self.assertEqual(
                loaded.get('structure_pivot_bars'), mod.DEFAULT_SETTINGS['structure_pivot_bars']
            )
            self.assertEqual(loaded.get('risk_pct'), 2.0)

    def test_save_overflowing_pivot_bars_rejected(self):
        mod = op
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError) as ctx:
                mod.save_settings(Path(d), {'structure_pivot_bars': float('inf')})
            self.assertEqual(str(ctx.exception), 'INVALID_STRUCTURE_PIVOT_BARS')


class OperationParamsValidationTests(unittest.TestCase):
    def test_stop_pct_invalid_ranges(self):
        mod = op
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with self.assertRaises(ValueError):
                mod.save_settings(root, {'stop_pct': 0})
            with self.assertRaises(ValueError):
                mod.save_settings(root, {'stop_pct': 100})

    def test_empty_stop_does_not_synthesize_price(self):
        mod = op
        signal = {
            'symbol': 'AAPL',
            'side': 'buy',
            'entry': '100',
        }
        with tempfile.TemporaryDirectory() as d:
            filled = mod.fill_missing_prices(dict(signal), Path(d))
        self.assertTrue(filled.get('stop') in (None, ''))


class OperationGeometryTests(unittest.TestCase):
    def test_present_stop_and_target_unchanged(self):
        mod = op
        signal = {
            'symbol': 'AAPL',
            'side': 'buy',
            'entry': '100',
            'stop': '99',
            'target': '110',
        }
        with tempfile.TemporaryDirectory() as d:
            out = mod.fill_missing_prices(dict(signal), Path(d))
        self.assertEqual(out['stop'], '99')
        self.assertEqual(out['target'], '110')

    @unittest.skipUnless(
        Path(
            os.environ.get(
                'UPSTREAM_DIR',
                '/home/igor/cursor/trading-lab/vendor/day-trader-skill',
            ),
        ).joinpath('trader-exit', 'exit.py').is_file(),
        'vendor trader-exit missing',
    )
    def test_long_target_from_operation_multiple_matches_upstream_rr(self):
        mod = op
        from original import load_original

        upstream = load_original()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            mod.save_settings(root, {'target_r': 2.0, 'min_reward_risk': 2.0})
            filled = mod.fill_missing_prices(
                {'symbol': 'AAPL', 'side': 'buy', 'entry': '100', 'stop': '99'},
                root,
            )
        entry = float(filled['entry'])
        stop = float(filled['stop'])
        target = float(filled['target'])
        lab_rr = gb.reward_risk_ratio_cents(entry, stop, target)
        cfg = {'min_reward_risk': 2.0, 'budget': 1000.0, 'max_loss_per_trade_usd': 10.0}
        order = gb.signal_to_bracket_order(
            {
                'symbol': 'AAPL',
                'side': 'buy',
                'entry': filled['entry'],
                'stop': filled['stop'],
                'target': filled['target'],
                'quantity': 1,
            }
        )
        res = upstream.risk.check(
            [order],
            cfg,
            None,
            None,
            now=upstream.risk.parse_now('2026-10-28 10:15'),
        )
        ok = res['results'][0]['verdict'] == 'PASS'
        self.assertTrue(ok)
        self.assertGreaterEqual(lab_rr, 2.0)

    def test_short_geometry_uses_operation_target_r(self):
        mod = op
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            mod.save_settings(root, {'target_r': 2.0, 'stop_pct': 1.0})
            filled = mod.fill_missing_prices(
                {'symbol': 'AAPL', 'side': 'sell', 'entry': '100', 'stop': '102'},
                root,
            )
        self.assertGreater(float(filled['target']), 0)
        rr = gb.reward_risk_ratio_cents(
            float(filled['entry']),
            float(filled['stop']),
            float(filled['target']),
        )
        self.assertGreaterEqual(rr, 2.0)


class OperationParamsN102NoDefaultFxTests(unittest.TestCase):
    """N102.2: missing USD_BRL_REFERENCE must not imply rate 5."""

    def test_resolve_notional_cap_without_fx_is_zero_not_thousand(self):
        mod = op
        env = {k: v for k, v in os.environ.items() if k != 'USD_BRL_REFERENCE'}
        with tempfile.TemporaryDirectory() as d:
            cap = mod.resolve_notional_cap_usd(Path(d), env=env)
        self.assertEqual(cap, 0.0)
        self.assertNotAlmostEqual(cap, 1000.0)

    def test_resolve_notional_cap_uses_confirmed_us_capital(self):
        mod = op
        from risk_control_flags import TIGHT_DEFAULTS

        flags = {
            **TIGHT_DEFAULTS,
            'us_capital_cents': 100_000,
            'us_max_risk_per_trade_cents': 1000,
            'us_max_daily_loss_cents': 4000,
            'us_max_weekly_loss_cents': 10_000,
            'us_max_aggregate_risk_cents': 4000,
            'us_prodigy_risk_cents': 400,
        }
        with tempfile.TemporaryDirectory() as d:
            with patch.object(mod, 'read_paper_equity_usd', return_value=(None, 'ACCOUNT_ERROR')):
                cap = mod.resolve_notional_cap_usd(
                    Path(d),
                    env={'USD_BRL_REFERENCE': '5'},
                    flags=flags,
                )
        self.assertAlmostEqual(cap, 1000.0)

    def test_equity_cache_key_missing_fx_uses_missing_suffix(self):
        mod = op
        env = {k: v for k, v in os.environ.items() if k != 'USD_BRL_REFERENCE'}
        env['LIVE_TRADING_ENABLED'] = 'false'

        def _fail_fetch(**_kwargs):
            return {'status': 'FX_MISSING', 'source': 'yahoo'}

        with patch('v4_equity_feed.fetch_usd_brl_quote', side_effect=_fail_fetch):
            key = mod._equity_cache_key(env)
        self.assertTrue(key.endswith(':missing'), key)
        self.assertNotIn(':5', key)

    def test_equity_cache_key_explicit_five(self):
        mod = op
        env = {'USD_BRL_REFERENCE': '5', 'LIVE_TRADING_ENABLED': 'false'}

        def _fail_fetch(**_kwargs):
            return {'status': 'FX_MISSING', 'source': 'yahoo'}

        with patch('v4_equity_feed.fetch_usd_brl_quote', side_effect=_fail_fetch):
            key = mod._equity_cache_key(env)
        self.assertTrue(key.endswith(':5'), key)

    def test_fetch_paper_equity_brl_without_fx_returns_fx_missing(self):
        mod = op
        env = {k: v for k, v in os.environ.items() if k != 'USD_BRL_REFERENCE'}
        with patch.object(mod, '_fetch_paper_equity_usd', return_value=(5000.0, None)):
            with patch.object(
                mod,
                '_fx_brl_per_usd',
                return_value=(None, 'FX_MISSING'),
            ):
                brl, err = mod._fetch_paper_equity_brl(env)
        self.assertIsNone(brl)
        self.assertEqual(err, 'FX_MISSING')

    def test_fetch_paper_equity_brl_with_explicit_fx_multiplies(self):
        mod = op
        env = {'USD_BRL_REFERENCE': '5', 'LIVE_TRADING_ENABLED': 'false'}

        def _fail_fetch(**_kwargs):
            return {'status': 'FX_MISSING', 'source': 'yahoo'}

        with patch.object(mod, '_fetch_paper_equity_usd', return_value=(100.0, None)):
            with patch('paper_audit.resolve_usd_brl', wraps=__import__('paper_audit').resolve_usd_brl):
                with patch('v4_equity_feed.fetch_usd_brl_quote', side_effect=_fail_fetch):
                    brl, err = mod._fetch_paper_equity_brl(env)
        self.assertIsNone(err)
        self.assertEqual(brl, Decimal('500'))


class OperationRiskBudgetTests(unittest.TestCase):
    @staticmethod
    def _us_confirmed_flags():
        from risk_control_flags import TIGHT_DEFAULTS

        return {
            **TIGHT_DEFAULTS,
            'us_capital_cents': 100_000,
            'us_max_risk_per_trade_cents': 1000,
            'us_max_daily_loss_cents': 4000,
            'us_max_weekly_loss_cents': 10_000,
            'us_max_aggregate_risk_cents': 4000,
            'us_prodigy_risk_cents': 400,
        }

    def test_empty_risk_pct_keeps_fixed_fifty_brl_cap(self):
        mod = op
        with tempfile.TemporaryDirectory() as d:
            usd, meta = mod.resolve_max_loss_usd(
                Path(d),
                env={'USD_BRL_REFERENCE': '5'},
                flags=self._us_confirmed_flags(),
            )
        self.assertAlmostEqual(usd, 10.0)
        self.assertNotIn('PRINCIPAL_FALLBACK', (meta or {}).get('notes', []))

    def test_equity_failure_keeps_central_trade_cap_despite_risk_pct(self):
        mod = op
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            mod.save_settings(root, {'risk_pct': 1.0})
            with patch.object(mod, 'read_paper_equity_usd', return_value=(None, 'ACCOUNT_ERROR')):
                usd, meta = mod.resolve_max_loss_usd(
                    root,
                    env={'USD_BRL_REFERENCE': '5'},
                    flags=self._us_confirmed_flags(),
                )
        self.assertAlmostEqual(usd, 10.0)
        self.assertEqual(meta.get('limits_currency'), 'USD')

    def test_risk_pct_ignored_for_gate_b_max_loss_with_equity(self):
        mod = op
        from risk_control_flags import us_paper_limits

        flags = self._us_confirmed_flags()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            mod.save_settings(root, {'risk_pct': 3.0, 'min_reward_risk': 2.0})
            fx = Decimal('5')
            with patch.object(mod, 'read_paper_equity_usd', return_value=(5000.0, None)):
                view = us_paper_limits(flags, fx, 5000.0)
                usd, _meta = mod.resolve_max_loss_usd(
                    root,
                    env={'USD_BRL_REFERENCE': '5'},
                    flags=flags,
                )
                cfg = gb.config_for_fx(fx, flags, dashboard_root=root)
        self.assertAlmostEqual(float(view['max_loss_per_trade_usd']), 10.0)
        self.assertAlmostEqual(usd, 10.0)
        self.assertAlmostEqual(cfg['max_loss_per_trade_usd'], 10.0)
        self.assertAlmostEqual(cfg['budget'], 5000.0)

    def test_risk_pct_at_ceiling_saves(self):
        with tempfile.TemporaryDirectory() as d:
            saved = op.save_settings(Path(d), {'risk_pct': 3})
        self.assertEqual(saved['risk_pct'], 3.0)

    def test_risk_pct_above_ceiling_rejected_and_file_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            op.save_settings(root, {'risk_pct': 1.0})
            path = root / 'intelligence' / 'operation_settings.json'
            before = path.read_text(encoding='utf-8')
            for val in (3.01, 5, 100):
                with self.subTest(val=val):
                    with self.assertRaises(ValueError) as ctx:
                        op.save_settings(root, {'risk_pct': val})
                    self.assertEqual(str(ctx.exception), 'RISK_PCT_ABOVE_MAX')
                    self.assertEqual(path.read_text(encoding='utf-8'), before)

    def test_legacy_risk_pct_above_ceiling_uses_central_cap_not_pct(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / 'intelligence' / 'operation_settings.json'
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({'risk_pct': 10.0}), encoding='utf-8')
            with patch.object(op, 'read_paper_equity_usd', return_value=(5000.0, None)):
                usd, meta = op.resolve_max_loss_usd(
                    root,
                    env={'USD_BRL_REFERENCE': '5'},
                    flags=self._us_confirmed_flags(),
                )
        self.assertAlmostEqual(usd, 10.0)
        self.assertNotIn('RISK_PCT_CLAMPED', meta.get('notes', []))

    def test_risk_pct_within_ceiling_still_uses_central_cap(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            op.save_settings(root, {'risk_pct': 2.0})
            with patch.object(op, 'read_paper_equity_usd', return_value=(5000.0, None)):
                usd, meta = op.resolve_max_loss_usd(
                    root,
                    env={'USD_BRL_REFERENCE': '5'},
                    flags=self._us_confirmed_flags(),
                )
        self.assertAlmostEqual(usd, 10.0)
        self.assertEqual(meta.get('limits_currency'), 'USD')

    def test_unconfirmed_us_limits_resolve_max_loss_zero(self):
        from risk_control_flags import TIGHT_DEFAULTS

        with tempfile.TemporaryDirectory() as d:
            usd, meta = op.resolve_max_loss_usd(
                Path(d),
                env={'USD_BRL_REFERENCE': '5'},
                flags=dict(TIGHT_DEFAULTS),
            )
        self.assertEqual(usd, 0.0)
        self.assertIn('LIMITS_CURRENCY_UNCONFIRMED', meta.get('notes', []))


class OperationGateARiskCapTests(unittest.TestCase):
    def test_risk_pct_does_not_raise_gate_a_above_central_cap(self):
        from datetime import datetime, timezone
        from signal_copy import sign, validate

        mod = op
        secret = 'r' * 32
        now = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
        confirmed = OperationRiskBudgetTests._us_confirmed_flags()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            mod.save_settings(root, {'risk_pct': 1.0})
            env = {
                'DASHBOARD_ROOT': str(root),
                'USD_BRL_REFERENCE': '5',
            }
            with patch('risk_control_flags.fetch_control_flags', return_value=confirmed):
                with patch.object(mod, 'read_paper_equity_usd', return_value=(5000.0, None)):
                    with patch.dict(os.environ, env, clear=False):
                        body = {
                            'provider': 'tv',
                            'signal_id': 'risk-cap-10',
                            'symbol': 'AAPL',
                            'side': 'buy',
                            'asset_class': 'us_equity',
                            'market': 'US_EQUITY',
                            'sent_at_utc': now.isoformat(),
                            'entry': '50',
                            'stop': '49',
                            'target': '52',
                            'quantity': 10,
                            'ttl_seconds': 30,
                        }
                        body['provider_signature'] = sign(body, secret)
                        self.assertEqual(validate(body, secret, Decimal('5'), now), [])
                        body['quantity'] = 11
                        body['signal_id'] = 'risk-cap-11'
                        body['provider_signature'] = sign(body, secret)
                        self.assertIn(
                            'RISK_OR_NOTIONAL_LIMIT',
                            validate(body, secret, Decimal('5'), now),
                        )


class GateBOperationIntegrationTests(unittest.TestCase):
    def setUp(self):
        from original import load_original

        self.risk = load_original().risk
        self.now = self.risk.parse_now('2026-10-28 10:15')
        self.fx = Decimal('5')
        self._flags_patch = patch(
            'gate_b_risk.fetch_control_flags',
            return_value=OperationRiskBudgetTests._us_confirmed_flags(),
        )
        self._flags_patch.start()
        self.addCleanup(self._flags_patch.stop)

    def test_default_min_reward_risk_rejects_one_r(self):
        mod = op
        sig = {
            'provider': 'tradingview',
            'signal_id': 'N93-RR-1R',
            'symbol': 'AAPL',
            'side': 'buy',
            'asset_class': 'us_equity',
            'entry': '100',
            'stop': '99',
            'target': '100.5',
            'quantity': 1,
            'strategy_key': 'signal_copy',
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            mod.save_settings(root, {'min_reward_risk': 2.0})
            env = {k: v for k, v in os.environ.items() if k != 'LEDGER_DATABASE_URL'}
            with patch.dict(os.environ, env, clear=True):
                decision = gb.evaluate_signed_signal(
                    sig,
                    fx=self.fx,
                    now=self.now,
                    strategy_phase='paper_limited',
                    dashboard_root=root,
                )
        self.assertEqual(decision['decision'], 'rejected')

    def test_config_for_fx_reads_operation_min_reward_risk(self):
        mod = op
        flags = OperationRiskBudgetTests._us_confirmed_flags()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            mod.save_settings(root, {'min_reward_risk': 2.5})
            with patch.object(mod, 'read_paper_equity_usd', return_value=(None, 'ACCOUNT_ERROR')):
                cfg = gb.config_for_fx(
                    self.fx,
                    flags,
                    dashboard_root=root,
                    env={'USD_BRL_REFERENCE': '5'},
                )
        self.assertAlmostEqual(cfg['min_reward_risk'], 2.5)


class OperationParamsN103TbFundamentalsTests(unittest.TestCase):
    _TB_DEFAULT_KEYS = (
        'tb_pe_max',
        'tb_pb_max',
        'tb_dy_min',
        'tb_roe_min',
        'tb_net_debt_ebitda_max',
        'tb_net_debt_equity_max',
        'tb_dcf_discount_rate',
        'tb_dcf_growth',
        'tb_dcf_margin_of_safety',
        'tb_history_window',
        'tb_history_min_points',
        'tb_history_stat',
        'tb_history_discount',
    )

    def test_defaults_tb_cuts_unset(self):
        for key in self._TB_DEFAULT_KEYS:
            self.assertIsNone(op.DEFAULT_SETTINGS.get(key), key)

    def test_load_without_tb_keys_stays_none(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            op.save_settings(
                root,
                {'target_r': 2.0, 'min_reward_risk': 2.0},
            )
            loaded = op.load_settings(root)
        for key in self._TB_DEFAULT_KEYS:
            self.assertIsNone(loaded.get(key), key)

    def test_tb_pe_max_valid_number_persists(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            saved = op.save_settings(root, {'tb_pe_max': 18.5})
            self.assertAlmostEqual(saved['tb_pe_max'], 18.5)
            loaded = op.load_settings(root)
            self.assertAlmostEqual(loaded['tb_pe_max'], 18.5)

    def test_tb_nan_rejected_and_file_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            op.save_settings(root, {'target_r': 2.0, 'min_reward_risk': 2.0})
            path = root / 'intelligence' / 'operation_settings.json'
            before = path.read_text(encoding='utf-8')
            with self.assertRaises(ValueError):
                op.save_settings(root, {'tb_roe_min': float('nan')})
            self.assertEqual(path.read_text(encoding='utf-8'), before)

    def test_tb_history_stat_outside_pair_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with self.assertRaisesRegex(ValueError, 'INVALID_TB_HISTORY_STAT'):
                op.save_settings(root, {'tb_history_stat': 'average'})

    def test_tb_history_stat_mean_and_median_save(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for stat in ('mean', 'median'):
                with self.subTest(stat=stat):
                    saved = op.save_settings(root, {'tb_history_stat': stat})
                    self.assertEqual(saved['tb_history_stat'], stat)

    def test_tb_history_discount_at_least_one_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for val in (1.0, 1.5):
                with self.subTest(val=val):
                    with self.assertRaises(ValueError):
                        op.save_settings(root, {'tb_history_discount': val})

    def test_tb_history_window_blank_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, 'INVALID_TB_HISTORY_WINDOW'):
                op.save_settings(Path(d), {'tb_history_window': '   '})


if __name__ == '__main__':
    unittest.main()