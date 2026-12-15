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

from timesfm_scan import save_settings


def _enqueue_manual_ticket(*args, **kwargs):
    from timesfm_scan import enqueue_manual_ticket

    return enqueue_manual_ticket(*args, **kwargs)

SECRET = 'n' * 32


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


class N95ManualEnqueueTests(unittest.TestCase):
    def test_manual_rejects_without_structure_params_even_with_stop_pct(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            q = _seed_root(root, _fresh_snapshot())
            with patch.dict(os.environ, _env_no_ledger(root), clear=True):
                out = _enqueue_manual_ticket(root, 'AAPL', queue_dir=q, ignored_client={'entry': '1'})
            self.assertEqual(out.get('reject_code'), 'STRUCTURE_PARAMS_UNSET')
            self.assertEqual(list(q.glob('*.json')), [])

    def test_second_call_same_reject_no_file(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            q = _seed_root(root, _fresh_snapshot())
            with patch.dict(os.environ, _env_no_ledger(root), clear=True):
                first = _enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
                second = _enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
            self.assertEqual(first.get('reject_code'), 'STRUCTURE_PARAMS_UNSET')
            self.assertEqual(second.get('reject_code'), 'STRUCTURE_PARAMS_UNSET')
            self.assertEqual(len(list(q.glob('*.json'))), 0)

    @unittest.skipUnless(
        Path(
            os.environ.get(
                'UPSTREAM_DIR',
                '/home/igor/cursor/trading-lab/vendor/day-trader-skill',
            ),
        ).joinpath('trader-exit/exit.py').is_file(),
        'vendor trader-exit missing',
    )
    def test_manual_enqueue_uses_structure_1h_levels_source(self):
        snap = _fresh_snapshot()
        snap['forecasts'][0].update(
            {
                'ticket_entry': 100.0,
                'ticket_stop': 95.0,
                'ticket_target': 110.0,
            },
        )
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            q = _seed_root(root, snap)
            intel = root / 'intelligence'
            op_payload = {
                'structure_detector': 'fractal',
                'structure_pivot_bars': 24,
                'structure_atr_k': 1.0,
                'structure_queue_enabled': True,
                'target_r': 2.0,
                'min_reward_risk': 2.0,
            }
            (intel / 'operation_settings.json').write_text(
                json.dumps(op_payload),
                encoding='utf-8',
            )
            with patch.dict(os.environ, _env_no_ledger(root), clear=True):
                with patch('timesfm_scan.size_with_upstream', return_value=(1, None)):
                    out = _enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
            self.assertEqual(out.get('status'), 'OK')
            files = list(q.glob('*.json'))
            self.assertEqual(len(files), 1)
            body = json.loads(files[0].read_text(encoding='utf-8'))
            self.assertEqual(body.get('levels_source'), 'structure_1h')

    def test_existing_automatic_pending_returns_already_queued(self):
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
                out = _enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
            self.assertEqual(out.get('status'), 'already_queued')
            self.assertEqual(out.get('signal_id'), 'tfm-AAPL-2026-h2-L')

    def test_empty_stop_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            q = _seed_root(root, _fresh_snapshot(), stop_pct=None)
            with patch.dict(os.environ, _env_no_ledger(root), clear=True):
                out = _enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
            self.assertEqual(out.get('reject_code'), 'STRUCTURE_PARAMS_UNSET')
            self.assertEqual(list(q.glob('*.json')), [])

    def test_signal_source_off_still_rejects_without_structure(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            q = _seed_root(root, _fresh_snapshot())
            settings = json.loads((root / 'intelligence' / 'timesfm_settings.json').read_text())
            self.assertFalse(settings['signal_source_on'])
            with patch.dict(os.environ, _env_no_ledger(root), clear=True):
                out = _enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
            self.assertEqual(out.get('reject_code'), 'STRUCTURE_PARAMS_UNSET')
            self.assertEqual(len(list(q.glob('*.json'))), 0)

    def test_stale_snapshot_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            snap = _fresh_snapshot(as_of='2019-01-01T00:00:00+00:00')
            q = _seed_root(root, snap)
            with patch.dict(os.environ, _env_no_ledger(root), clear=True):
                out = _enqueue_manual_ticket(root, 'AAPL', queue_dir=q)
            self.assertEqual(out.get('reject_code'), 'FORECAST_STALE')
            self.assertEqual(list(q.glob('*.json')), [])


if __name__ == '__main__':
    unittest.main()