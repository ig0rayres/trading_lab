"""Freeze and replay 1h OHLC bar series for offline structure measurement (N98.1)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from timesfm_series import bars_for

_REPO_ROOT = Path(__file__).resolve().parent.parent


def repo_root() -> Path:
    return _REPO_ROOT


def canonical_bars_payload(bars: list[dict[str, float]]) -> str:
    return json.dumps(bars, sort_keys=True, separators=(',', ':'))


def bars_sha256(bars: list[dict[str, float]]) -> str:
    return hashlib.sha256(canonical_bars_payload(bars).encode('utf-8')).hexdigest()


def _coerce_utc(now: datetime | None) -> datetime:
    if now is None:
        return datetime.now(timezone.utc)
    if now.tzinfo is None:
        return now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc)


def _freeze_path(
    out_dir: Path,
    market: str,
    symbol: str,
    interval: str,
    period: str,
    fetched_at: datetime,
) -> Path:
    ts = fetched_at.strftime('%Y%m%dT%H%M%SZ')
    name = f'{market}_{symbol}_{interval}_{period}_{ts}.json'
    return out_dir / name


def _build_meta(
    market: str,
    symbol: str,
    interval: str,
    period: str,
    fetched_at: datetime,
    bars: list[dict[str, float]],
    *,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    meta: dict[str, Any] = {
        'market': market,
        'symbol': symbol,
        'interval': interval,
        'period': period,
        'fetched_at_utc': fetched_at.isoformat(),
        'bar_count': len(bars),
        'source_note': 'bars_for',
        'upstream_commit': None,
        'bars_sha256': bars_sha256(bars),
    }
    if extra:
        meta.update(extra)
    return meta


def _write_frozen(path: Path, meta: dict[str, Any], bars: list[dict[str, float]]) -> None:
    if path.exists():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {'meta': meta, 'bars': bars}
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def freeze_bars(
    market: str,
    symbol: str,
    *,
    out_dir: str | Path,
    interval: str = '1h',
    period: str = '1mo',
    equity_fetch: Callable[..., dict[str, Any]] | None = None,
    crypto_fetch: Callable[..., dict[str, Any]] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    bars, reason = bars_for(
        market,
        symbol,
        equity_fetch=equity_fetch,
        crypto_fetch=crypto_fetch,
        interval=interval,
        period=period,
    )
    if bars is None:
        if reason == 'INSUFFICIENT_SERIES':
            raise ValueError('EMPTY')
        raise ValueError(reason or 'FETCH_FAILED')
    if not bars:
        raise ValueError('EMPTY')
    mkt = str(market or '').strip().upper()
    sym = str(symbol or '').strip().upper()
    fetched_at = _coerce_utc(now)
    dest = _freeze_path(Path(out_dir), mkt, sym, interval, period, fetched_at)
    meta = _build_meta(mkt, sym, interval, period, fetched_at, bars)
    _write_frozen(dest, meta, bars)
    return {'path': str(dest), 'meta': meta}


def load_frozen(path: str | Path) -> tuple[dict[str, Any], list[dict[str, float]]]:
    raw = json.loads(Path(path).read_text(encoding='utf-8'))
    meta = raw.get('meta')
    bars = raw.get('bars')
    if not isinstance(meta, dict) or not isinstance(bars, list):
        raise ValueError('INVALID_FROZEN')
    if not bars:
        raise ValueError('EMPTY')
    expected = meta.get('bars_sha256')
    actual = bars_sha256(bars)
    if expected != actual:
        raise ValueError('HASH_MISMATCH')
    return meta, bars


def freeze_slice(src_path: str | Path, out_path: str | Path, n: int) -> dict[str, Any]:
    if n < 1:
        raise ValueError('SLICE_N_INVALID')
    src_meta, src_bars = load_frozen(src_path)
    if n > len(src_bars):
        raise ValueError('SLICE_N_TOO_LARGE')
    slice_bars = src_bars[:n]
    fetched_raw = src_meta.get('fetched_at_utc', '')
    try:
        fetched_at = datetime.fromisoformat(str(fetched_raw))
    except ValueError:
        fetched_at = _coerce_utc(None)
    fetched_at = _coerce_utc(fetched_at)
    extra = {
        'slice_of': str(Path(src_path).resolve()),
        'slice_n': n,
        'source_bars_sha256': src_meta.get('bars_sha256'),
    }
    meta = _build_meta(
        str(src_meta.get('market', '')),
        str(src_meta.get('symbol', '')),
        str(src_meta.get('interval', '1h')),
        str(src_meta.get('period', '1mo')),
        fetched_at,
        slice_bars,
        extra=extra,
    )
    dest = Path(out_path)
    _write_frozen(dest, meta, slice_bars)
    return {'path': str(dest), 'meta': meta}


def out_dir_inside_repo(out_dir: str | Path, root: Path | None = None) -> bool:
    base = (root or repo_root()).resolve()
    try:
        target = Path(out_dir).resolve()
    except OSError:
        return True
    return target == base or base in target.parents


def require_out_dir_outside_repo(out_dir: str | Path) -> Path:
    path = Path(out_dir)
    if out_dir_inside_repo(path):
        raise ValueError('OUT_DIR_INSIDE_REPO')
    return path