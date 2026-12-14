"""N98.1 — freeze and replay 1h OHLC bars offline (no network in tests)."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from structure_replay import (
    bars_sha256,
    freeze_bars,
    freeze_slice,
    load_frozen,
    repo_root,
)

_REPO = repo_root()
_SCRIPT = _REPO / 'scripts' / 'structure_replay.py'

_SAMPLE_BARS = [
    {'h': 12.0, 'l': 10.0, 'c': 11.0},
    {'h': 13.0, 'l': 11.0, 'c': 12.0},
    {'h': 14.0, 'l': 12.0, 'c': 13.0},
    {'h': 15.0, 'l': 13.0, 'c': 14.0},
]

_FIXED_NOW = datetime(2025, 6, 15, 14, 30, 0, tzinfo=timezone.utc)


def _equity_fetch_ok(**_kwargs):
    bars = [
        {'high': '12', 'low': '10', 'close': '11'},
        {'high': '13', 'low': '11', 'close': '12'},
        {'high': '14', 'low': '12', 'close': '13'},
        {'high': '15', 'low': '13', 'close': '14'},
    ]
    return {'bars': bars}


class StructureReplayTests(unittest.TestCase):
    def test_freeze_writes_file_and_hash_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            result = freeze_bars(
                'US_EQUITY',
                'AAPL',
                out_dir=out_dir,
                equity_fetch=_equity_fetch_ok,
                now=_FIXED_NOW,
            )
            path = Path(result['path'])
            self.assertTrue(path.is_file())
            meta, bars = load_frozen(path)
            self.assertEqual(meta['bars_sha256'], bars_sha256(bars))
            self.assertEqual(meta['bar_count'], 4)
            self.assertEqual(meta['source_note'], 'bars_for')
            self.assertIsNone(meta['upstream_commit'])
            self.assertEqual(bars, _SAMPLE_BARS)

    def test_load_frozen_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            result = freeze_bars(
                'US_EQUITY',
                'AAPL',
                out_dir=out_dir,
                equity_fetch=_equity_fetch_ok,
                now=_FIXED_NOW,
            )
            path = Path(result['path'])
            payload = json.loads(path.read_text(encoding='utf-8'))
            payload['bars'][0]['c'] = 999.0
            path.write_text(json.dumps(payload), encoding='utf-8')
            with self.assertRaises(ValueError) as ctx:
                load_frozen(path)
            self.assertEqual(str(ctx.exception), 'HASH_MISMATCH')

    def test_freeze_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            freeze_bars(
                'US_EQUITY',
                'AAPL',
                out_dir=out_dir,
                equity_fetch=_equity_fetch_ok,
                now=_FIXED_NOW,
            )
            with self.assertRaises(FileExistsError):
                freeze_bars(
                    'US_EQUITY',
                    'AAPL',
                    out_dir=out_dir,
                    equity_fetch=_equity_fetch_ok,
                    now=_FIXED_NOW,
                )

    def test_empty_bars_raises(self):
        def _empty(**_kwargs):
            return {'bars': []}

        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError) as ctx:
                freeze_bars(
                    'US_EQUITY',
                    'AAPL',
                    out_dir=Path(tmp),
                    equity_fetch=_empty,
                    now=_FIXED_NOW,
                )
            self.assertEqual(str(ctx.exception), 'EMPTY')

    def test_bars_for_none_surfaces_reason(self):
        def _fail(**_kwargs):
            raise RuntimeError('net')

        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError) as ctx:
                freeze_bars(
                    'US_EQUITY',
                    'AAPL',
                    out_dir=Path(tmp),
                    equity_fetch=_fail,
                    now=_FIXED_NOW,
                )
            self.assertEqual(str(ctx.exception), 'FEED_ERROR:RuntimeError')

    def test_freeze_slice_first_n_and_verifies_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = freeze_bars(
                'US_EQUITY',
                'AAPL',
                out_dir=root,
                equity_fetch=_equity_fetch_ok,
                now=_FIXED_NOW,
            )['path']
            dst = root / 'slice.json'
            freeze_slice(src, dst, 2)
            meta, bars = load_frozen(dst)
            self.assertEqual(len(bars), 2)
            self.assertEqual(bars, _SAMPLE_BARS[:2])
            self.assertEqual(meta['bar_count'], 2)
            self.assertEqual(meta['bars_sha256'], bars_sha256(bars))

    def test_cli_refuses_out_dir_inside_repo(self):
        inner = _REPO / 'var' / 'structure_replay_test_out'
        inner.mkdir(parents=True, exist_ok=True)
        try:
            proc = subprocess.run(
                [
                    sys.executable,
                    str(_SCRIPT),
                    'freeze',
                    '--market',
                    'US_EQUITY',
                    '--symbol',
                    'AAPL',
                    '--out-dir',
                    str(inner),
                ],
                capture_output=True,
                text=True,
                cwd=str(_REPO),
            )
            self.assertNotEqual(proc.returncode, 0)
            combined = (proc.stdout + proc.stderr).lower()
            self.assertTrue(
                'out-dir' in combined or 'inside' in combined or 'repo' in combined,
                msg=combined,
            )
        finally:
            if inner.is_dir():
                inner.rmdir()
            parent = inner.parent
            if parent.is_dir() and not any(parent.iterdir()):
                parent.rmdir()


if __name__ == '__main__':
    unittest.main()