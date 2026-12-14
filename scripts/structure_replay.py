#!/usr/bin/env python3
"""CLI: freeze live 1h bars outside the repo or verify a frozen file offline."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent.parent / 'src'
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from structure_replay import freeze_bars, load_frozen, require_out_dir_outside_repo


def _cmd_freeze(args: argparse.Namespace) -> int:
    try:
        out_dir = require_out_dir_outside_repo(args.out_dir)
    except ValueError as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 2
    try:
        result = freeze_bars(args.market, args.symbol, out_dir=out_dir)
    except (ValueError, FileExistsError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 1
    print(result['path'])
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    try:
        meta, bars = load_frozen(args.path)
    except ValueError as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 1
    print(f'ok bar_count={len(bars)} sha256={meta.get("bars_sha256")}')
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog='structure_replay')
    sub = parser.add_subparsers(dest='command', required=True)

    p_freeze = sub.add_parser('freeze', help='fetch bars via bars_for and write frozen JSON')
    p_freeze.add_argument('--market', required=True)
    p_freeze.add_argument('--symbol', required=True)
    p_freeze.add_argument('--out-dir', required=True, help='directory outside the git repo')
    p_freeze.set_defaults(func=_cmd_freeze)

    p_verify = sub.add_parser('verify', help='recompute bars hash for a frozen file')
    p_verify.add_argument('path')
    p_verify.set_defaults(func=_cmd_verify)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == '__main__':
    raise SystemExit(main())