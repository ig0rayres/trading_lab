"""N95 — manual TimesFM ticket enqueue (server recompute, idempotency)."""

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from signal_copy import validate
from paper_audit import amount as audit_amount
from timesfm_scan import save_settings


def _enqueue_manual_ticket(*args, **kwargs):
    from timesfm_scan import enqueue_manual_ticket

    return enqueue_manual_ticket(*args, **kwargs)

SECRET = 'n' * 32
FX = audit_amount('5.0')


def _env_no_ledger(root: Path, **extra) -> dict:
    env = {
        'PYTHONPATH': os.environ.get('PYTHONPATH', ''),
        'PATH': os.environ.get('PATH', ''),
        'UPSTREAM_DIR': os.environ.get('UPSTREAM_DIR', ''),
        'LIVE_TRADING_ENABLED': 'false',
        'SIGNAL_COPY_SECRET': SECRET,
        'USD_BRL_REFERENCE': '5.0',
        'DASHBOARD_ROOT': str(root),
    }
    env.update(extra)
    return env


def _fresh_snapshot(*, as_of: str | None = None) -> dict:
    return {
        'status': 'OK',
        'as_of': as_of or datetime.now(timezone.utc).isoformat(),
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


def _seed_root(root: Path, snap: dict, *, stop_pct: float | None = 1.25) -> Path:
    intel = root / 'intelligence'
    intel.mkdir(parents=True, exist_ok=True)
    (intel / 'timesfm_forecasts_latest.json').write_text(json.dumps(snap), encoding='utf-8')
    save_settings(
        root,
        {
            'signal_source_on': False,
            'min_expected_move_pct': 1.0,
            'max_band_pct': 20.0,
            'max_symbols': None,
            'stop_pct': stop_pct,
            'min_criteria': None,
            'criteria_mode': 'contagem',
            'momentum_vote_on': False,
        },
    )
    if stop_pct is not None:
        (intel / 'operation_settings.json').write_text(
            json.dumps({'stop_pct': stop_pct, 'target_r': 2.0, 'min_reward_risk': 2.0}),
            encoding='utf-8',
        )
    q = root / 'queue'
    q.mkdir()
    return q


def _size_one(_row, *, fx, load=None, dashboard_root=None):
    return 1, None


class N95ManualEnqueueTests(unittest.TestCase):
    def test_server_recomputes_ignores_client_prices(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            q = _seed_root(root, _fresh_snapshot())
            client = {
                'entry': '0.01',
                'stop': '0.02',
                'target': '999',
                'quantity': 99999,
                'side': 'sell',
                'reward_risk': 99,
            }
            with patch.dict(os.environ, _env_no_ledger(root), clear=True):
                with patch('timesfm_scan.size_with_upstream', side_effect=_size_one):
                    out = _enqueue_manual_ticket(
                        root,
                        'AAPL',
                        queue_dir=q,
                        ignored_client=client,
                    )
            self.assertEqual(out['status'], 'queued')
            pending = list(q.glob('*.json'))
            self.assertEqual(len(pending), 1)
            body = json.loads(pending[0].read_text(encoding='utf-8'))
            self.assertEqual(body['provider'], 'timesfm_manual')
            self.assertEqual(body['levels_source'], 'timesfm_manual')
            self.assertEqual(body['strategy_key'], 'signal_copy')
            self.assertEqual(float(body['entry']), 100.0)
            self.assertNotEqual(body['side'], 'sell')
            self.assertEqual(body['quantity'], 1)

    def test_second_call_idempotent_same_signal_id_one_file(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            q = _seed_root(root, _fresh_snapshot())
            with patch.dict(os.environ, _env_no_ledger(root), clear=True):
                with patch('timesfm_scan.size_with_upstream', side_effect=_size_one):
                    first = _enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
                    second = _enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
            self.assertEqual(first['signal_id'], second['signal_id'])
            self.assertEqual(second['status'], 'already_queued')
            self.assertEqual(len(list(q.glob('*.json'))), 1)

    def test_existing_automatic_pending_same_symbol_side_blocks_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            q = _seed_root(root, _fresh_snapshot())
            auto = {
                'provider': 'timesfm',
                'signal_id': 'tfm-AAPL-2026-h2-L',
                'symbol': 'AAPL',
                'side': 'buy',
                'asset_class': 'us_equity',
                'market': 'US_EQUITY',
            }
            (q / 'auto-wait.json').write_text(json.dumps(auto), encoding='utf-8')
            with patch.dict(os.environ, _env_no_ledger(root), clear=True):
                with patch('timesfm_scan.size_with_upstream', side_effect=_size_one):
                    out = _enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
            self.assertEqual(out['status'], 'already_queued')
            self.assertEqual(out['signal_id'], 'tfm-AAPL-2026-h2-L')
            self.assertEqual(len(list(q.glob('*.json'))), 1)

    def test_empty_stop_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            q = _seed_root(root, _fresh_snapshot(), stop_pct=None)
            with patch.dict(os.environ, _env_no_ledger(root), clear=True):
                out = _enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
            self.assertEqual(out.get('reject_code'), 'STOP_NOT_SET')
            self.assertEqual(list(q.glob('*.json')), [])

    def test_signal_source_off_still_enqueues(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            q = _seed_root(root, _fresh_snapshot())
            settings = json.loads((root / 'intelligence' / 'timesfm_settings.json').read_text())
            self.assertFalse(settings['signal_source_on'])
            with patch.dict(os.environ, _env_no_ledger(root), clear=True):
                with patch('timesfm_scan.size_with_upstream', side_effect=_size_one):
                    out = _enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
            self.assertEqual(out['status'], 'queued')
            self.assertEqual(len(list(q.glob('*.json'))), 1)

    def test_stale_snapshot_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            snap = _fresh_snapshot(as_of='2019-01-01T00:00:00+00:00')
            q = _seed_root(root, snap)
            with patch.dict(os.environ, _env_no_ledger(root), clear=True):
                out = _enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
            self.assertEqual(out.get('reject_code'), 'FORECAST_STALE')
            self.assertEqual(list(q.glob('*.json')), [])

    def test_secret_too_short_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            q = _seed_root(root, _fresh_snapshot())
            env = _env_no_ledger(root)
            env['SIGNAL_COPY_SECRET'] = 'short'
            with patch.dict(os.environ, env, clear=True):
                out = _enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
            self.assertEqual(out.get('reject_code'), 'SIGNAL_COPY_SECRET_MISSING')
            self.assertEqual(list(q.glob('*.json')), [])

    def test_signed_ticket_validates_and_scan_has_no_process_after_gate_b(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            q = _seed_root(root, _fresh_snapshot())
            with patch.dict(os.environ, _env_no_ledger(root), clear=True):
                with patch('timesfm_scan.size_with_upstream', side_effect=_size_one):
                    _enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
            body = json.loads(next(q.glob('*.json')).read_text(encoding='utf-8'))
            self.assertFalse(validate(body, SECRET, FX))
        text = (Path(__file__).resolve().parents[1] / 'src' / 'timesfm_scan.py').read_text(
            encoding='utf-8',
        )
        self.assertNotIn('process_after_gate_b', text)


if __name__ == '__main__':
    unittest.main()