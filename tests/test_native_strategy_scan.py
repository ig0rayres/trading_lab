"""N100.7 — native strategy scan enqueue (offline)."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

_tests_dir = Path(__file__).resolve().parent
sys.path.insert(0, str(_tests_dir.parent / 'src'))
if str(_tests_dir) not in sys.path:
    sys.path.insert(0, str(_tests_dir))

import native_strategy_scan as nss  # noqa: E402
from native_strategy_scan import run_once  # noqa: E402
from operation_params import save_settings  # noqa: E402

from market_opportunities import build_ta_barato_ticket, inspect  # noqa: E402
from n102_fixtures import apply_n102_fixtures, offline_fx_missing  # noqa: E402


def _upstream_ready() -> bool:
    root = Path(os.environ.get('UPSTREAM_DIR', '/home/igor/cursor/trading-lab/vendor/day-trader-skill'))
    return (root / 'trader-exit' / 'exit.py').is_file()


NOW_US = datetime(2026, 10, 20, 17, 0, tzinfo=timezone.utc)
NOW_WEEKEND = datetime(2026, 10, 18, 17, 0, tzinfo=timezone.utc)
SECRET = 's' * 24
PAPER_PHASES = {
    'momentum': 'paper_limited',
    'ta_barato': 'paper_limited',
    'mean_reversion': 'paper_limited',
}


def _submit_once(root: Path, *, env: dict[str, str] | None = None, **kwargs):
    phases = kwargs.pop('strategy_phases', PAPER_PHASES)
    merged_env = {**os.environ}
    if env:
        merged_env.update(env)
    with patch('c2_demo_ingest.demo_ingest_blocked_reason', return_value=None):
        with patch.dict(os.environ, merged_env, clear=True):
            return run_once(root, strategy_phases=phases, **kwargs)


def _momentum_long_opp() -> dict:
    return {
        'strategy_key': 'momentum',
        'market': 'US_EQUITY',
        'symbol': 'AAPL',
        'side': 'buy',
        'bar_key': 'm1',
        'ticket': {
            'strategy_key': 'momentum',
            'side': 'buy',
            'ticket_entry': 105.0,
            'ticket_stop': 98.0,
            'ticket_target': 115.5,
            'levels_source': 'lab_momentum',
        },
    }


def _ta_barato_inspect_bars() -> list[dict]:
    start = datetime(2026, 1, 2, 15, 0, tzinfo=timezone.utc)
    swing: list[float] = []
    price = 100.0
    direction = 1
    for _ in range(30):
        price += direction * 2.0
        if price >= 118:
            price, direction = 118.0, -1
        elif price <= 92:
            price, direction = 92.0, 1
        swing.append(price)
    closes = swing + [100.0, 100.0, 100.0, 100.0, 100.0, 93.0, 94.0]
    bars = []
    for i, close in enumerate(closes):
        at = (start + timedelta(hours=i)).isoformat()
        bars.append(
            {
                'at': at,
                'close': close,
                'high': close + 0.6,
                'low': close - 0.6,
                'volume': 1000.0 + float(i),
            },
        )
    return bars


def _ta_barato_short_b3() -> dict:
    return {
        'strategy_key': 'ta_barato',
        'market': 'B3_EQUITY',
        'symbol': 'PETR4',
        'side': 'sell',
        'bar_key': 'tb1',
        'ticket': {
            'strategy_key': 'ta_barato',
            'side': 'sell',
            'ticket_entry': 40.0,
            'ticket_stop': 42.0,
            'ticket_target': 36.0,
            'levels_source': 'structure_1h',
        },
    }


@unittest.skipUnless(_upstream_ready(), 'vendor trader-exit missing')
class NativeStrategyScanTests(unittest.TestCase):
    def setUp(self) -> None:
        apply_n102_fixtures(self)
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        save_settings(
            self.root,
            {
                'structure_detector': 'zigzag',
                'structure_zigzag_m': 2.0,
                'structure_atr_k': 1.0,
                'target_r': 2.0,
                'min_reward_risk': 0.1,
                'structure_queue_enabled': True,
            },
        )
        self.queue = self.root / 'queue'
        self.queue.mkdir()
        self.env = {
            'SIGNAL_COPY_SECRET': SECRET,
            'USD_BRL_REFERENCE': '5.0',
            'LIVE_TRADING_ENABLED': 'false',
            'ALPACA_PAPER_TRADE': 'true',
        }

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run(self, **kwargs):
        kwargs.setdefault('now', NOW_US)
        kwargs.setdefault('submit', True)
        kwargs.setdefault('queue_dir', self.queue)
        kwargs.setdefault('size_fn', lambda _opp, _fx: (1, None))
        return _submit_once(self.root, env=self.env, **kwargs)

    def test_shadow_phase_does_not_write_queue(self):
        with patch.dict(os.environ, self.env, clear=False):
            out = self._run(
                strategy_phases={'momentum': 'shadow', 'ta_barato': 'shadow', 'mean_reversion': 'shadow'},
                opportunities=[_momentum_long_opp()],
            )
        self.assertEqual(out['orders_sent'], 0)
        self.assertEqual(out['enqueued'], 0)
        self.assertEqual(list(self.queue.glob('*.json')), [])
        reasons = {row['reason'] for row in out.get('skipped', [])}
        self.assertIn('STRATEGY_PHASE_BLOCKED', reasons)

    def test_paper_phase_enqueues_signed_ticket_orders_sent_zero(self):
        with patch.dict(os.environ, self.env, clear=False):
            out = self._run(opportunities=[_momentum_long_opp()])
        self.assertEqual(out['orders_sent'], 0)
        self.assertEqual(out['enqueued'], 1)
        files = list(self.queue.glob('*.json'))
        self.assertEqual(len(files), 1)
        body = json.loads(files[0].read_text(encoding='utf-8'))
        self.assertEqual(body['strategy_key'], 'momentum')
        self.assertNotEqual(body['strategy_key'], 'signal_copy')
        self.assertIn('provider_signature', body)

    def test_structure_queue_off_skips(self):
        save_settings(self.root, {'structure_queue_enabled': False})
        with patch.dict(os.environ, self.env, clear=False):
            out = self._run(opportunities=[_momentum_long_opp()])
        self.assertEqual(out['enqueued'], 0)
        reasons = {row['reason'] for row in out.get('skipped', [])}
        self.assertIn('STRUCTURE_QUEUE_DISABLED', reasons)

    def test_short_b3_not_enqueued(self):
        with patch.dict(os.environ, self.env, clear=False):
            out = self._run(opportunities=[_ta_barato_short_b3()])
        self.assertEqual(out['enqueued'], 0)
        reasons = {row['reason'] for row in out.get('skipped', [])}
        self.assertIn('INVALID_TICKET', reasons)

    def test_short_crypto_not_enqueued(self):
        opp = {
            **_momentum_long_opp(),
            'market': 'CRYPTO',
            'symbol': 'BTC-USD',
            'side': 'sell',
            'ticket': {**_momentum_long_opp()['ticket'], 'side': 'sell'},
        }
        with patch.dict(os.environ, self.env, clear=False):
            out = self._run(opportunities=[opp])
        self.assertEqual(out['enqueued'], 0)
        self.assertEqual(list(self.queue.glob('*.json')), [])
        reasons = {row['reason'] for row in out.get('skipped', [])}
        self.assertIn('INVALID_TICKET', reasons)

    def test_short_secret_skips_enqueue(self):
        self.env['SIGNAL_COPY_SECRET'] = 's' * 23
        out = self._run(opportunities=[_momentum_long_opp()])
        self.assertEqual(out['enqueued'], 0)
        self.assertEqual(list(self.queue.glob('*.json')), [])
        reasons = {row['reason'] for row in out.get('skipped', [])}
        self.assertIn('SIGNAL_COPY_SECRET_MISSING', reasons)

    def test_fx_missing_blocks_submit_but_collect_persists_snapshot(self):
        self.env['USD_BRL_REFERENCE'] = ''
        with offline_fx_missing():
            out = self._run(opportunities=[_momentum_long_opp()])
            self.assertEqual(out['reject_code'], 'FX_MISSING')
            self.assertEqual(list(self.queue.glob('*.json')), [])
            collected = self._run(submit=False, collect_fn=lambda **_k: [_momentum_long_opp()])
            self.assertEqual(collected['status'], 'OK')
            self.assertTrue(nss._snapshot_path(self.root).is_file())
            reasons = {row['reason'] for row in collected.get('skipped', [])}
            self.assertIn('FX_MISSING', reasons)

    def test_both_sides_same_bar_dropped(self):
        buy = {**_momentum_long_opp(), 'strategy_key': 'ta_barato'}
        sell = {**buy, 'side': 'sell'}
        other = {**buy, 'symbol': 'MSFT'}
        errors: list[dict[str, str]] = []
        kept = nss._drop_conflicting_sides([buy, sell, other], errors)
        self.assertEqual(kept, [other])
        self.assertEqual(errors, [{'strategy_key': 'ta_barato', 'symbol': 'AAPL', 'reason': 'BOTH_SIDES_SAME_BAR'}])

    def test_outside_existing_session_skips(self):
        with patch.dict(os.environ, self.env, clear=False):
            out = self._run(opportunities=[_momentum_long_opp()], now=NOW_WEEKEND)
        self.assertEqual(out['enqueued'], 0)
        reasons = {row['reason'] for row in out.get('skipped', [])}
        self.assertIn('OUTSIDE_SIGNAL_SESSION', reasons)

    def test_missing_intraday_bars_no_fetch_data_unavailable(self):
        from original import load_original

        exit_mod = load_original().exit
        fetch = MagicMock(return_value=[])
        report = {'candidates': [{'symbol': 'AAPL', 'intraday_bars': []}]}
        with patch.dict(os.environ, self.env, clear=False):
            _opps, errors, _rej = nss.collect_opportunities_bundle(
                self.root,
                now=NOW_US,
                exit_mod=exit_mod,
                day_report=report,
                bars_for=lambda _m, _s: (None, 'INJECTED_SKIP'),
                opportunity_bars=lambda _m, _s: (None, False, 'INJECTED_SKIP'),
                daily_series=lambda _s, _n: [],
            )
        fetch.assert_not_called()
        self.assertEqual(_opps, [])
        self.assertIn('DATA_UNAVAILABLE', {row['reason'] for row in errors})

    def test_enqueue_uses_tv_queue_dir_default(self):
        tv_queue = self.root / 'webhooks' / 'pending'
        tv_queue.mkdir(parents=True)
        nss.persist_opportunities_snapshot(self.root, [_momentum_long_opp()], now=NOW_US)
        out = _submit_once(
            self.root,
            env={**self.env, 'TV_QUEUE_DIR': str(tv_queue)},
            submit=True,
            now=NOW_US,
        )
        self.assertEqual(out['enqueued'], 1)
        self.assertEqual(len(list(tv_queue.glob('*.json'))), 1)

    def test_db_shadow_phase_blocks_without_inline_phases(self):
        opp = _momentum_long_opp()
        opp['bar_key'] = 'stable-bar-key'
        with patch('strategy_catalog.resolve_strategy_phase', return_value='shadow'):
            out = _submit_once(
                self.root,
                env={**self.env, 'LEDGER_DATABASE_URL': 'postgres://test'},
                submit=True,
                now=NOW_US,
                opportunities=[opp],
                strategy_phases={},
            )
        self.assertEqual(out['enqueued'], 0)
        reasons = {row['reason'] for row in out.get('skipped', [])}
        self.assertIn('STRATEGY_PHASE_BLOCKED', reasons)

    def test_momentum_previous_session_not_emitted(self):
        from original import load_original

        exit_mod = load_original().exit
        stale_day = '2026-10-19'
        raw = []
        for k, c in enumerate([100, 101, 102, 103, 104, 105, 104, 103, 102, 101, 100, 99]):
            raw.append({'day': stale_day, 'time': f'10:{k:02d}', 'open': c, 'high': c + 1, 'low': c - 1, 'close': c, 'volume': 200})
        report = {'candidates': [{'symbol': 'AAPL', 'intraday_bars': raw}]}
        with patch.dict(os.environ, self.env, clear=False):
            opps, _errors, _rej = nss.collect_opportunities_bundle(
                self.root,
                now=NOW_US,
                exit_mod=exit_mod,
                day_report=report,
                opportunity_bars=lambda _m, _s: (None, False, 'SKIP'),
                daily_series=lambda _s, _n: [],
                bars_for=lambda _m, _s: (None, 'SKIP'),
            )
        self.assertFalse(any(row.get('strategy_key') == 'momentum' for row in opps))

    def test_same_signal_two_submit_cycles_one_enqueue(self):
        opp = _momentum_long_opp()
        opp['bar_key'] = '20261020T1700'
        nss.persist_opportunities_snapshot(self.root, [opp], now=NOW_US)
        env = {**self.env, 'TV_QUEUE_DIR': str(self.queue)}
        first = _submit_once(
            self.root,
            env=env,
            submit=True,
            now=NOW_US,
            queue_dir=self.queue,
            strategy_phases={'momentum': 'paper_limited'},
        )
        second = _submit_once(
            self.root,
            env=env,
            submit=True,
            now=NOW_US,
            queue_dir=self.queue,
            strategy_phases={'momentum': 'paper_limited'},
        )
        self.assertEqual(first['enqueued'], 1)
        self.assertEqual(second['enqueued'], 0)
        self.assertEqual(len(list(self.queue.glob('*.json'))), 1)

    def test_dedupe_prunes_old_ids_keeps_recent(self):
        now = NOW_US
        old = now - timedelta(days=3)
        entries = [{'signal_id': f'native-momentum-AAPL-b-old{i}', 'recorded_utc': old.isoformat()} for i in range(600)]
        entries.extend(
            {'signal_id': f'native-momentum-ZZZ-b-today{i}', 'recorded_utc': now.isoformat()}
            for i in range(5)
        )
        nss._persist_dedupe(self.root, entries, now=now)
        loaded = nss._load_dedupe_entries(self.root)
        kept = {row['signal_id'] for row in loaded}
        self.assertTrue(all('today' in sid or 'ZZZ' in sid for sid in kept))
        self.assertEqual(len(kept), 5)

    def test_quality_unverified_blocks_ta_barato_collect(self):
        from original import load_original

        bars = _ta_barato_inspect_bars()
        exit_mod = load_original().exit

        def opp_bars(_market: str, _symbol: str):
            return bars, False, None

        with patch.dict(os.environ, self.env, clear=False):
            opps = nss.collect_opportunities(
                self.root,
                now=NOW_US,
                exit_mod=exit_mod,
                day_report={'candidates': []},
                opportunity_bars=opp_bars,
                bars_for=lambda _m, _s: ([{'h': 1.0, 'l': 0.5, 'c': 0.8}] * 8, None),
                daily_series=lambda _s, _n: [],
            )
        self.assertFalse(any(row.get('strategy_key') == 'ta_barato' for row in opps))
        screen = inspect(
            {
                'market': 'US_EQUITY',
                'symbol': 'AAPL',
                'bars': bars,
                'quality_verified': False,
                'event_reviewed': False,
            },
        )
        self.assertIn('QUALITY_UNVERIFIED', screen['issues'])
        built = build_ta_barato_ticket(
            {
                'market': 'US_EQUITY',
                'symbol': 'AAPL',
                'bars': bars,
                'quality_verified': False,
                'event_reviewed': False,
            },
            side='buy',
            operation_params={
                'structure_detector': 'zigzag',
                'structure_zigzag_m': 2.0,
                'structure_atr_k': 1.0,
                'target_r': 2.0,
                'min_reward_risk': 0.1,
                'tb_pe_max': 50.0,
                'tb_pb_max': 50.0,
                'tb_dy_min': 0.001,
                'tb_roe_min': 0.01,
                'tb_net_debt_ebitda_max': 10.0,
                'tb_net_debt_equity_max': 10.0,
                'tb_dcf_discount_rate': 0.12,
                'tb_dcf_growth': 0.03,
                'tb_dcf_margin_of_safety': 0.2,
            },
        )
        self.assertFalse(built.get('ok'))
        self.assertIn(built.get('reason'), ('TB_HISTORY_PARAMS_UNSET', 'SEC_USER_AGENT_MISSING'))

    def test_catalyst_not_reviewed_does_not_block_shadow_inspect(self):
        bars = _ta_barato_inspect_bars()
        item = {
            'market': 'US_EQUITY',
            'symbol': 'AAPL',
            'bars': bars,
            'quality_verified': True,
            'event_reviewed': False,
        }
        screen = inspect(item)
        self.assertIn('CATALYST_NOT_REVIEWED', screen['issues'])
        built = build_ta_barato_ticket(
            item,
            side='buy',
            operation_params={
                'structure_detector': 'zigzag',
                'structure_zigzag_m': 2.0,
                'structure_atr_k': 1.0,
                'target_r': 2.0,
                'min_reward_risk': 0.1,
                'tb_pe_max': 50.0,
                'tb_pb_max': 50.0,
                'tb_dy_min': 0.001,
                'tb_roe_min': 0.01,
                'tb_net_debt_ebitda_max': 10.0,
                'tb_net_debt_equity_max': 10.0,
                'tb_dcf_discount_rate': 0.12,
                'tb_dcf_growth': 0.03,
                'tb_dcf_margin_of_safety': 0.2,
            },
        )
        self.assertFalse(built.get('ok'))
        self.assertIn(built.get('reason'), ('TB_HISTORY_PARAMS_UNSET', 'SEC_USER_AGENT_MISSING'))

    def test_submit_uses_snapshot_without_collect_or_fetch(self):
        nss.persist_opportunities_snapshot(self.root, [_momentum_long_opp()], now=NOW_US)
        collect = MagicMock()
        fetch_live = MagicMock()
        with patch.object(nss, 'collect_opportunities', collect):
            with patch('day_radar.fetch_live', fetch_live):
                out = _submit_once(
                    self.root,
                    env=self.env,
                    submit=True,
                    now=NOW_US,
                    queue_dir=self.queue,
                )
        collect.assert_not_called()
        fetch_live.assert_not_called()
        self.assertEqual(out['enqueued'], 1)

    def test_submit_rejects_stale_snapshot(self):
        stale = NOW_US - timedelta(seconds=1801)
        nss.persist_opportunities_snapshot(self.root, [_momentum_long_opp()], now=stale)
        out = _submit_once(
            self.root,
            env={**self.env, 'DAY_RADAR_INTERVAL_SEC': '900'},
            submit=True,
            now=NOW_US,
            queue_dir=self.queue,
        )
        self.assertEqual(out['status'], 'BLOCKED')
        self.assertEqual(out['reject_code'], 'SNAPSHOT_STALE_OR_MISSING')
        self.assertEqual(out['enqueued'], 0)

    def test_submit_accepts_snapshot_within_2x_interval(self):
        aged = NOW_US - timedelta(seconds=1799)
        nss.persist_opportunities_snapshot(self.root, [_momentum_long_opp()], now=aged)
        out = _submit_once(
            self.root,
            env={**self.env, 'DAY_RADAR_INTERVAL_SEC': '900'},
            submit=True,
            now=NOW_US,
            queue_dir=self.queue,
        )
        self.assertEqual(out['enqueued'], 1)

    def test_demo_operation_off_blocks_without_mock(self):
        with patch('c2_demo_ingest.fetch_control_flags', return_value={'demo_operation_on': False, 'kill_switch_on': False}):
            with patch.dict(os.environ, self.env, clear=False):
                out = run_once(
                    self.root,
                    submit=True,
                    now=NOW_US,
                    opportunities=[_momentum_long_opp()],
                    strategy_phases=PAPER_PHASES,
                )
        self.assertEqual(out['reject_code'], 'DEMO_OPERATION_OFF')
        self.assertEqual(out['enqueued'], 0)

    def test_native_enqueue_body_passes_signal_copy_validate(self):
        from decimal import Decimal

        from mean_reversion import build_mean_reversion_ticket
        from signal_copy import sign, validate

        op_params = {
            'structure_detector': 'zigzag',
            'structure_zigzag_m': 2.0,
            'structure_atr_k': 1.0,
            'target_r': 2.0,
            'min_reward_risk': 0.1,
        }
        struct_unit = [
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
        struct = struct_unit * 8
        cases: list[dict] = []
        for side in ('buy', 'sell'):
            mom = dict(_momentum_long_opp())
            mom['side'] = side
            mom['bar_key'] = f'20261020T{12 if side == "buy" else 13}00'
            ticket = {**mom['ticket'], 'side': side}
            if side == 'sell':
                ticket.update({'ticket_entry': 105.0, 'ticket_stop': 110.0, 'ticket_target': 97.5})
            mom['ticket'] = ticket
            cases.append(mom)
        from unittest.mock import patch

        from test_ta_barato_ticket import _long_item, _operation_params as tb_op

        fundamentals = {'reason': '', 'factors': {'pe': {'value': 2.5}}}
        with patch('market_opportunities._evaluate_tb_fundamentals', return_value=fundamentals):
            built = build_ta_barato_ticket(_long_item(), side='buy', operation_params=tb_op())
        self.assertTrue(built.get('ok'), built)
        cases.append(
            {
                'strategy_key': 'ta_barato',
                'market': 'US_EQUITY',
                'symbol': 'AAPL',
                'side': 'buy',
                'bar_key': '20261020T1500',
                'ticket': built['ticket'],
            },
        )
        from original import load_original

        scanner = load_original().scanner
        long_closes = [200.0 - i * 3.0 for i in range(40)]
        long_closes[-1] = long_closes[-2] + 2.0
        short_closes = [100.0]
        for i in range(50):
            if i % 7 == 0:
                short_closes.append(short_closes[-1] * 0.995)
            else:
                short_closes.append(short_closes[-1] * 1.008)
        short_closes.append(short_closes[-2] * 0.99)
        for side, closes in (('buy', long_closes), ('sell', short_closes)):
            built = build_mean_reversion_ticket(
                daily_closes=closes,
                structure_bars=struct,
                side=side,
                operation_params=op_params,
                market='US_EQUITY',
                scanner=scanner,
            )
            self.assertTrue(built.get('ok'), built)
            cases.append(
                {
                    'strategy_key': 'mean_reversion',
                    'market': 'US_EQUITY',
                    'symbol': 'MSFT',
                    'side': side,
                    'bar_key': '20261019T0000',
                    'ticket': built['ticket'],
                },
            )
        fx = Decimal('5')

        def _tight_ticket(ticket: dict, side: str) -> dict:
            out = dict(ticket)
            if side == 'sell':
                out.update({'ticket_entry': 50.0, 'ticket_stop': 50.5, 'ticket_target': 49.0})
            else:
                out.update({'ticket_entry': 50.0, 'ticket_stop': 49.5, 'ticket_target': 51.0})
            return out

        for opp in cases:
            opp = {**opp, 'ticket': _tight_ticket(opp['ticket'], str(opp['side']))}
            with self.subTest(strategy=opp['strategy_key'], side=opp['side']):
                body = nss._body_from_opportunity(opp, qty=1, now=NOW_US)
                body['provider_signature'] = sign(body, SECRET)
                errs = validate(body, SECRET, fx, now=NOW_US)
                self.assertEqual(errs, [], errs)
                self.queue.mkdir(parents=True, exist_ok=True)
                for p in self.queue.glob('*.json'):
                    p.unlink()
                submit_env = {
                    **self.env,
                    'TV_QUEUE_DIR': str(self.queue),
                    'UPSTREAM_DIR': os.environ.get(
                        'UPSTREAM_DIR',
                        '/home/igor/cursor/trading-lab/vendor/day-trader-skill',
                    ),
                }
                with patch('c2_demo_ingest.demo_ingest_blocked_reason', return_value=None):
                    with patch.dict(os.environ, submit_env, clear=True):
                        out = run_once(
                            self.root,
                            submit=True,
                            now=NOW_US,
                            queue_dir=self.queue,
                            opportunities=[opp],
                            strategy_phases={str(opp['strategy_key']): 'paper_limited'},
                            size_fn=lambda _o, _f: (1, None),
                        )
                self.assertEqual(out['enqueued'], 1, out)
                queued = json.loads(next(self.queue.glob('*.json')).read_text(encoding='utf-8'))
                self.assertEqual(validate(queued, SECRET, fx, now=NOW_US), [])

    def test_normalize_bar_key_date_and_idempotent(self):
        self.assertEqual(nss.normalize_bar_key(date(2026, 12, 11)), '20261211T0000')
        self.assertEqual(nss.normalize_bar_key('20261020T1500'), '20261020T1500')
        once = nss.normalize_bar_key('20261020T1500')
        self.assertEqual(nss.normalize_bar_key(once), once)

    def test_mean_reversion_collect_date_pairs_valid_signal_id(self):
        from decimal import Decimal

        from original import load_original
        from signal_copy import validate

        scanner = load_original().scanner
        exit_mod = load_original().exit
        long_closes = [200.0 - i * 3.0 for i in range(40)]
        long_closes[-1] = long_closes[-2] + 2.0
        pairs = [(date(2026, 10, 1) + timedelta(days=i), long_closes[i]) for i in range(40)]
        struct_unit = [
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
        struct = struct_unit * 8

        def daily(_sym: str, _now: datetime) -> list[tuple[date, float]]:
            return pairs

        with patch.object(nss, '_capped_universe', return_value=[{'market': 'US_EQUITY', 'symbol': 'MSFT'}]):
            opps, _errs, _rej = nss.collect_opportunities_bundle(
                self.root,
                now=NOW_US,
                daily_series=daily,
                bars_for=lambda _m, _s: (struct, None),
                opportunity_bars=lambda _m, _s: (None, False, 'SKIP'),
                scanner=scanner,
                exit_mod=exit_mod,
                day_report={'candidates': []},
            )
        buy = [row for row in opps if row.get('strategy_key') == 'mean_reversion' and row.get('side') == 'buy']
        self.assertTrue(buy, opps)
        self.assertEqual(buy[0]['bar_key'], '20261109T0000')
        ticket = dict(buy[0]['ticket'])
        ticket.update({'ticket_entry': 50.0, 'ticket_stop': 49.5, 'ticket_target': 51.0})
        body = nss._body_from_opportunity({**buy[0], 'ticket': ticket}, qty=1, now=NOW_US)
        from signal_copy import sign

        body['provider_signature'] = sign(body, SECRET)
        self.assertEqual(validate(body, SECRET, Decimal('5'), now=NOW_US), [])

    def test_collect_persists_snapshot_when_one_symbol_fails(self):
        end_stamp = NOW_US + timedelta(seconds=5)

        def daily(sym: str, _now: datetime) -> list[tuple[date, float]]:
            if sym == 'FAIL':
                raise RuntimeError('boom')
            return [(date(2026, 12, 11), 100.0)]

        with patch.object(
            nss,
            '_capped_universe',
            return_value=[
                {'market': 'US_EQUITY', 'symbol': 'OK'},
                {'market': 'US_EQUITY', 'symbol': 'FAIL'},
            ],
        ):
            opps, errs, _rej = nss.collect_opportunities_bundle(
                self.root,
                now=NOW_US,
                daily_series=daily,
                day_report={'candidates': []},
                opportunity_bars=lambda _m, _s: (None, False, 'SKIP'),
                bars_for=lambda _m, _s: (None, 'SKIP'),
            )
            nss.persist_opportunities_snapshot(self.root, opps, now=end_stamp, collect_errors=errs)
        path = nss._snapshot_path(self.root)
        self.assertTrue(path.is_file())
        payload = json.loads(path.read_text(encoding='utf-8'))
        reasons = {row['symbol']: row['reason'] for row in payload.get('collect_errors', [])}
        self.assertEqual(reasons.get('FAIL'), 'RuntimeError')
        self.assertEqual(payload['as_of_utc'], end_stamp.astimezone(timezone.utc).isoformat())

    def test_snapshot_as_of_uses_snapshot_clock(self):
        end_stamp = NOW_US + timedelta(seconds=30)
        with patch.dict(os.environ, self.env, clear=False):
            with patch.object(nss, '_capped_universe', return_value=[]):
                run_once(
                    self.root,
                    submit=False,
                    now=NOW_US,
                    snapshot_clock=lambda: end_stamp,
                )
        payload = json.loads(nss._snapshot_path(self.root).read_text(encoding='utf-8'))
        self.assertEqual(payload['as_of_utc'], end_stamp.astimezone(timezone.utc).isoformat())

    def _n102_ta_barato_collect_patches(self, universe: list[dict[str, str]], bars: list[dict]):
        return (
            patch.object(nss, '_capped_universe', return_value=universe),
            patch.object(nss, '_read_day_report', return_value={'candidates': []}),
            patch.object(
                nss,
                '_default_opportunity_bars',
                lambda _m, _s, **kwargs: (bars, True, None),
            ),
            patch.object(nss, '_default_daily_series', lambda _sym, _clock, _scanner: []),
            patch.object(
                nss,
                '_default_bars_for',
                lambda _m, _s, **kwargs: (None, 'SKIP'),
            ),
        )

    def test_n102_rejections_two_symbols_two_reasons_empty_opportunities(self):
        bars = [
            {
                'at': '2026-01-01T12:00:00+00:00',
                'close': 100.0,
                'high': 101.0,
                'low': 99.0,
                'volume': 1000.0,
            },
        ]

        def fake_tb(item: dict, side: str, operation_params: dict) -> dict:
            sym = str(item.get('symbol') or '')
            if sym == 'AAA':
                return {'ok': False, 'reason': 'REVERSAL_UNCONFIRMED'}
            if sym == 'BBB':
                return {'ok': False, 'reason': 'DROP_BELOW_RADAR_THRESHOLD'}
            return {'ok': False, 'reason': 'NO_SIGNAL'}

        universe = [
            {'market': 'US_EQUITY', 'symbol': 'AAA'},
            {'market': 'US_EQUITY', 'symbol': 'BBB'},
        ]
        patches = self._n102_ta_barato_collect_patches(universe, bars)
        with patch('market_opportunities.build_ta_barato_ticket', fake_tb):
            with patches[0], patches[1], patches[2], patches[3], patches[4]:
                with patch.dict(os.environ, self.env, clear=False):
                    out = run_once(self.root, submit=False, now=NOW_US)
        self.assertEqual(out['orders_sent'], 0)
        snap = json.loads(nss._snapshot_path(self.root).read_text(encoding='utf-8'))
        self.assertEqual(snap['opportunities'], [])
        tb = snap['rejections']['ta_barato']
        self.assertEqual(tb['REVERSAL_UNCONFIRMED']['count'], 2)
        self.assertEqual(tb['REVERSAL_UNCONFIRMED']['sample'], ['AAA'])
        self.assertEqual(tb['DROP_BELOW_RADAR_THRESHOLD']['count'], 2)
        self.assertEqual(tb['DROP_BELOW_RADAR_THRESHOLD']['sample'], ['BBB'])
        status = json.loads(
            (self.root / 'intelligence' / nss._STATUS_NAME).read_text(encoding='utf-8'),
        )
        self.assertEqual(status['rejections'], snap['rejections'])

    def test_n102_rejection_sample_cap_five_symbols(self):
        bars = [
            {
                'at': '2026-01-01T12:00:00+00:00',
                'close': 100.0,
                'high': 101.0,
                'low': 99.0,
                'volume': 1000.0,
            },
        ]
        universe = [{'market': 'US_EQUITY', 'symbol': f'S{i}'} for i in range(6)]

        def fake_tb(item: dict, side: str, operation_params: dict) -> dict:
            return {'ok': False, 'reason': 'REVERSAL_UNCONFIRMED'}

        patches = self._n102_ta_barato_collect_patches(universe, bars)
        with patch('market_opportunities.build_ta_barato_ticket', fake_tb):
            with patches[0], patches[1], patches[2], patches[3], patches[4]:
                with patch.dict(os.environ, self.env, clear=False):
                    run_once(self.root, submit=False, now=NOW_US)
        snap = json.loads(nss._snapshot_path(self.root).read_text(encoding='utf-8'))
        bucket = snap['rejections']['ta_barato']['REVERSAL_UNCONFIRMED']
        self.assertEqual(bucket['count'], 12)
        self.assertEqual(len(bucket['sample']), nss.REJECTION_SAMPLE_CAP)
        self.assertEqual(bucket['sample'], ['S0', 'S1', 'S2', 'S3', 'S4'])

    def test_n102_no_bars_stays_collect_errors_not_rejections(self):
        universe = [{'market': 'US_EQUITY', 'symbol': 'ZZZ'}]
        with patch.object(nss, '_capped_universe', return_value=universe):
            with patch.object(nss, '_read_day_report', return_value={'candidates': []}):
                with patch.object(
                    nss,
                    '_default_opportunity_bars',
                    lambda _m, _s, **kwargs: (None, False, 'NO_BARS'),
                ):
                    with patch.object(nss, '_default_daily_series', lambda _sym, _clock, _scanner: []):
                        with patch.object(
                            nss,
                            '_default_bars_for',
                            lambda _m, _s, **kwargs: (None, 'SKIP'),
                        ):
                            with patch.dict(os.environ, self.env, clear=False):
                                run_once(self.root, submit=False, now=NOW_US)
        snap = json.loads(nss._snapshot_path(self.root).read_text(encoding='utf-8'))
        self.assertEqual(snap.get('rejections', {}).get('ta_barato', {}), {})
        reasons = {row['reason'] for row in snap['collect_errors']}
        self.assertIn('NO_BARS', reasons)
        self.assertEqual(
            [row for row in snap['collect_errors'] if row.get('strategy_key') == 'ta_barato'],
            [{'strategy_key': 'ta_barato', 'symbol': 'ZZZ', 'reason': 'NO_BARS'}],
        )

    def test_n102_submit_copies_rejections_from_snapshot_to_status(self):
        rejections = {
            'mean_reversion': {
                'NO_SIGNAL': {'count': 2, 'sample': ['MSFT']},
            },
        }
        nss.persist_opportunities_snapshot(
            self.root,
            [],
            now=NOW_US,
            rejections=rejections,
        )
        with patch.dict(os.environ, self.env, clear=False):
            out = self._run(opportunities=[])
        self.assertEqual(out['orders_sent'], 0)
        status = json.loads(
            (self.root / 'intelligence' / nss._STATUS_NAME).read_text(encoding='utf-8'),
        )
        self.assertEqual(status['rejections'], rejections)