"""Offline grid measurement: fractal vs zigzag on frozen hourly bars (N98.2)."""

from __future__ import annotations

import json
import math
import statistics
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Sequence

from original import load_original
from structural_levels import (
    StructureOutcome,
    confirmed_swing_highs,
    confirmed_swing_lows,
    structure_levels,
    structure_levels_zigzag,
    zigzag_pivots,
)
from structure_replay import freeze_bars, load_frozen
from v4_crypto_feed import ENDPOINT, MAX_BYTES, PAIRS, parse_klines

FRACTAL_PIVOT_NS: tuple[int, ...] = (3, 5, 8, 12, 24)
FRACTAL_ATR_KS: tuple[float, ...] = (0.5, 1.0, 2.0)
ZIGZAG_M_MULTS: tuple[float, ...] = (1.0, 2.0, 3.0)
ZIGZAG_ATR_KS: tuple[float, ...] = (0.5, 1.0, 2.0)
SAMPLE_STRIDE = 12
MIN_PRIOR_BARS = 100
PROXY_SYMBOLS: tuple[str, ...] = ('BTCBRL', 'ETHBRL', 'SOLBRL')
TARGET_BAR_COUNT = 720

_Ohlc = dict[str, float]


@dataclass(frozen=True)
class SettingKey:
    family: str
    pivot_n: int | None = None
    m_mult: float | None = None
    atr_k: float = 0.0

    def label(self) -> str:
        if self.family == 'fractal':
            return f'fractal N={self.pivot_n} K={self.atr_k:g}'
        return f'zigzag M={self.m_mult:g} K={self.atr_k:g}'


def is_valid_coverage(out: StructureOutcome) -> bool:
    if out.reason:
        return False
    if out.stop is None:
        return False
    return out.target is not None or out.target_fallback


def sample_indices(bar_count: int) -> list[int]:
    if bar_count < MIN_PRIOR_BARS + 1:
        return []
    start = MIN_PRIOR_BARS
    out: list[int] = []
    t = start
    while t < bar_count:
        out.append(t)
        t += SAMPLE_STRIDE
    return out


def _atr_from_upstream(bars: Sequence[_Ohlc], exit_mod: Any) -> float:
    atr_val, _ = exit_mod.atr_of(list(bars), exit_mod.ATR_BARS)
    return float(atr_val)


def levels_at_prefix(
    bars_prefix: Sequence[_Ohlc],
    *,
    side: str,
    entry: float,
    key: SettingKey,
    exit_mod: Any,
) -> StructureOutcome:
    atr = _atr_from_upstream(bars_prefix, exit_mod)
    if key.family == 'fractal':
        assert key.pivot_n is not None
        return structure_levels(
            bars_prefix,
            side=side,
            entry=entry,
            pivot_bars=key.pivot_n,
            atr_k=key.atr_k,
            atr=atr,
        )
    assert key.m_mult is not None
    threshold = float(key.m_mult) * atr
    return structure_levels_zigzag(
        bars_prefix,
        side=side,
        entry=entry,
        threshold=threshold,
        atr_k=key.atr_k,
        atr=atr,
    )


def fractal_setting_keys() -> list[SettingKey]:
    keys: list[SettingKey] = []
    for n in FRACTAL_PIVOT_NS:
        for k in FRACTAL_ATR_KS:
            keys.append(SettingKey('fractal', pivot_n=n, atr_k=k))
    return keys


def zigzag_setting_keys() -> list[SettingKey]:
    keys: list[SettingKey] = []
    for m in ZIGZAG_M_MULTS:
        for k in ZIGZAG_ATR_KS:
            keys.append(SettingKey('zigzag', m_mult=m, atr_k=k))
    return keys


def all_setting_keys() -> list[SettingKey]:
    return fractal_setting_keys() + zigzag_setting_keys()


def last_fractal_pivot(bars: Sequence[_Ohlc], pivot_n: int) -> tuple[int, float, str] | None:
    lows = [(i, px, 'low') for i, px in confirmed_swing_lows(bars, pivot_n)]
    highs = [(i, px, 'high') for i, px in confirmed_swing_highs(bars, pivot_n)]
    merged = lows + highs
    if not merged:
        return None
    return max(merged, key=lambda row: row[0])


def last_zigzag_pivot(bars: Sequence[_Ohlc], threshold: float) -> tuple[int, float, str] | None:
    pivots = zigzag_pivots(bars, threshold)
    if not pivots:
        return None
    return pivots[-1]


def pivot_changed(
    bars_a: Sequence[_Ohlc],
    bars_b: Sequence[_Ohlc],
    key: SettingKey,
    exit_mod: Any,
) -> bool:
    if key.family == 'fractal':
        assert key.pivot_n is not None
        pa = last_fractal_pivot(bars_a, key.pivot_n)
        pb = last_fractal_pivot(bars_b, key.pivot_n)
    else:
        assert key.m_mult is not None
        atr_a = _atr_from_upstream(bars_a, exit_mod)
        atr_b = _atr_from_upstream(bars_b, exit_mod)
        th_a = float(key.m_mult) * atr_a
        th_b = float(key.m_mult) * atr_b
        pa = last_zigzag_pivot(bars_a, th_a)
        pb = last_zigzag_pivot(bars_b, th_b)
    return pa != pb


def _percentile(vals: list[float], pct: float) -> float | None:
    if not vals:
        return None
    ordered = sorted(vals)
    rank = (pct / 100.0) * (len(ordered) - 1)
    lo = int(math.floor(rank))
    hi = int(math.ceil(rank))
    if lo == hi:
        return ordered[lo]
    frac = rank - lo
    return ordered[lo] * (1.0 - frac) + ordered[hi] * frac


def _median(vals: list[float]) -> float | None:
    if not vals:
        return None
    return float(statistics.median(vals))


def _empty_bucket() -> dict[str, Any]:
    return {
        'points': 0,
        'covered': 0,
        'coverage_pct': 0.0,
        'stop_pct_median': None,
        'stop_pct_p90': None,
        'stop_atr_median': None,
        'stop_atr_p90': None,
        'reason_counts': {},
        'stability_points': 0,
        'stability_changes': 0,
        'stability_frac': None,
    }


def _accumulate_outcome(
    bucket: dict[str, Any],
    out: StructureOutcome,
    *,
    entry: float,
    atr: float,
    stop_pcts: list[float],
    stop_atrs: list[float],
) -> None:
    bucket['points'] = int(bucket['points']) + 1
    reason = out.reason or 'OK'
    if out.reason:
        counts = bucket['reason_counts']
        counts[reason] = counts.get(reason, 0) + 1
        bucket['reason_counts'] = counts
    if not is_valid_coverage(out):
        return
    bucket['covered'] = int(bucket['covered']) + 1
    assert out.stop is not None
    dist = abs(float(entry) - float(out.stop))
    if entry > 0:
        stop_pcts.append(100.0 * dist / float(entry))
    if atr > 0:
        stop_atrs.append(dist / atr)


def _finalize_bucket(
    bucket: dict[str, Any],
    stop_pcts: list[float],
    stop_atrs: list[float],
) -> dict[str, Any]:
    points = int(bucket['points'])
    covered = int(bucket['covered'])
    bucket['coverage_pct'] = (100.0 * covered / points) if points else 0.0
    bucket['stop_pct_median'] = _median(stop_pcts)
    bucket['stop_pct_p90'] = _percentile(stop_pcts, 90.0)
    bucket['stop_atr_median'] = _median(stop_atrs)
    bucket['stop_atr_p90'] = _percentile(stop_atrs, 90.0)
    counts = bucket['reason_counts']
    bucket['reason_shares'] = {
        k: (100.0 * v / points) if points else 0.0 for k, v in counts.items()
    }
    sp = int(bucket['stability_points'])
    ch = int(bucket['stability_changes'])
    bucket['stability_frac'] = (ch / sp) if sp else None
    return bucket


def measure_series(
    bars: Sequence[_Ohlc],
    exit_mod: Any | None = None,
) -> tuple[dict[str, dict[str, Any]], dict[str, tuple[list[float], list[float]]]]:
    mod = exit_mod if exit_mod is not None else load_original().exit
    buckets: dict[str, dict[str, Any]] = {k.label(): _empty_bucket() for k in all_setting_keys()}
    dist_store: dict[str, tuple[list[float], list[float]]] = {
        k.label(): ([], []) for k in all_setting_keys()
    }
    indices = sample_indices(len(bars))
    sides = ('long', 'short')
    for key in all_setting_keys():
        label = key.label()
        for t in indices:
            prefix = bars[: t + 1]
            entry = float(prefix[-1]['c'])
            atr = _atr_from_upstream(prefix, mod)
            bucket = buckets[label]
            stop_pcts, stop_atrs = dist_store[label]
            if t + 1 < len(bars):
                bucket['stability_points'] = int(bucket['stability_points']) + 1
                if pivot_changed(prefix, bars[: t + 2], key, mod):
                    bucket['stability_changes'] = int(bucket['stability_changes']) + 1
            for side in sides:
                out = levels_at_prefix(prefix, side=side, entry=entry, key=key, exit_mod=mod)
                _accumulate_outcome(bucket, out, entry=entry, atr=atr, stop_pcts=stop_pcts, stop_atrs=stop_atrs)
    for key in all_setting_keys():
        label = key.label()
        pcts, atrs = dist_store[label]
        _finalize_bucket(buckets[label], pcts, atrs)
    return buckets, dist_store


def _binance_page(
    *,
    symbol: str,
    interval: str,
    limit: int,
    end_ms: int | None,
) -> dict[str, Any]:
    if symbol not in PAIRS:
        raise ValueError('UNSUPPORTED_PAIR')
    url = f'{ENDPOINT}?symbol={symbol}&interval={interval}&limit={limit}'
    if end_ms is not None:
        url += f'&endTime={end_ms}'
    request = urllib.request.Request(
        url,
        headers={'User-Agent': 'TradingLabResearch/4.0', 'Accept': 'application/json'},
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('RESPONSE_TOO_LARGE')
    payload = json.loads(raw)
    return parse_klines(payload, symbol=symbol, interval=interval)


def fetch_crypto_bars_multi(
    symbol: str,
    *,
    interval: str = '1h',
    target: int = TARGET_BAR_COUNT,
) -> dict[str, Any]:
    merged: list[dict[str, Any]] = []
    seen: set[str] = set()
    end_ms: int | None = None
    while len(merged) < target:
        page_limit = min(500, max(target - len(merged), 50))
        page = _binance_page(symbol=symbol, interval=interval, limit=page_limit, end_ms=end_ms)
        page_bars = page.get('bars') or []
        if not page_bars:
            break
        oldest = str(page_bars[0]['at_utc'])
        chunk: list[dict[str, Any]] = []
        for bar in page_bars:
            key = str(bar.get('at_utc', ''))
            if key in seen:
                continue
            seen.add(key)
            chunk.append(bar)
        if not chunk:
            break
        merged = chunk + merged
        merged.sort(key=lambda b: str(b.get('at_utc', '')))
        if len(merged) >= target:
            break
        first_ms = int(datetime.fromisoformat(oldest).timestamp() * 1000)
        end_ms = first_ms - 1
    trimmed = merged[-target:] if len(merged) > target else merged
    return {
        'market': 'CRYPTO',
        'symbol': symbol,
        'bars': trimmed,
        'bar_count': len(trimmed),
        'venue': 'BINANCE_PUBLIC',
    }


def make_month_crypto_fetch(target: int = TARGET_BAR_COUNT) -> Callable[..., dict[str, Any]]:
    def _fetch(*, symbol: str, interval: str = '1h', limit: int = 100, **_: Any) -> dict[str, Any]:
        _ = limit
        return fetch_crypto_bars_multi(symbol, interval=interval, target=target)

    return _fetch


def freeze_proxy_series(out_dir: str | Path) -> list[dict[str, Any]]:
    fetcher = make_month_crypto_fetch()
    results: list[dict[str, Any]] = []
    for symbol in PROXY_SYMBOLS:
        try:
            row = freeze_bars(
                'CRYPTO',
                symbol,
                out_dir=out_dir,
                interval='1h',
                period='1mo',
                crypto_fetch=fetcher,
            )
            meta, bars = load_frozen(row['path'])
            row['verified'] = len(bars) == meta['bar_count']
            results.append({'symbol': symbol, 'ok': True, **row})
        except Exception as exc:
            results.append({'symbol': symbol, 'ok': False, 'error': f'{type(exc).__name__}: {exc}'})
    return results


def pool_buckets(
    per_symbol: dict[str, dict[str, dict[str, Any]]],
    dist_by_symbol: dict[str, dict[str, tuple[list[float], list[float]]]],
) -> dict[str, dict[str, Any]]:
    pooled: dict[str, dict[str, Any]] = {k.label(): _empty_bucket() for k in all_setting_keys()}
    pooled_dist: dict[str, tuple[list[float], list[float]]] = {
        k.label(): ([], []) for k in all_setting_keys()
    }
    for _sym, buckets in per_symbol.items():
        for label, bucket in buckets.items():
            target = pooled[label]
            target['points'] += int(bucket['points'])
            target['covered'] += int(bucket['covered'])
            target['stability_points'] += int(bucket['stability_points'])
            target['stability_changes'] += int(bucket['stability_changes'])
            rc = target['reason_counts']
            for reason, count in bucket.get('reason_counts', {}).items():
                rc[reason] = rc.get(reason, 0) + int(count)
            target['reason_counts'] = rc
    for _sym, dist_map in dist_by_symbol.items():
        for label, (pcts, atrs) in dist_map.items():
            pp, pa = pooled_dist[label]
            pp.extend(pcts)
            pa.extend(atrs)
    for label in pooled:
        pcts, atrs = pooled_dist[label]
        _finalize_bucket(pooled[label], pcts, atrs)
    return pooled


def _family_headline(pooled: dict[str, dict[str, Any]], family: str) -> dict[str, float | None]:
    keys = [k for k in pooled if k.startswith(family)]
    if not keys:
        return {'coverage_pct': None, 'stop_atr_median': None}
    cov = [float(pooled[k]['coverage_pct']) for k in keys]
    med_atr = [
        float(pooled[k]['stop_atr_median'])
        for k in keys
        if pooled[k].get('stop_atr_median') is not None
    ]
    return {
        'coverage_pct': sum(cov) / len(cov) if cov else None,
        'stop_atr_median': sum(med_atr) / len(med_atr) if med_atr else None,
    }


def build_report_markdown(
    frozen_rows: list[dict[str, Any]],
    per_symbol: dict[str, dict[str, dict[str, Any]]],
    pooled: dict[str, dict[str, Any]],
) -> str:
    lines: list[str] = [
        '# N98.2 structure replay grid',
        '',
        'PROXY = Binance BRL crypto (BTCBRL, ETHBRL, SOLBRL), **not** US equities.',
        'US equity Yahoo freeze pending operator unblock (HTTP 429 on this host).',
        '',
        '## Frozen files',
        '',
        '| symbol | path | sha256 | bars | status |',
        '|--------|------|--------|------|--------|',
    ]
    for row in frozen_rows:
        if row.get('ok'):
            meta = row['meta']
            lines.append(
                f"| {row['symbol']} | `{row['path']}` | `{meta['bars_sha256']}` "
                f"| {meta['bar_count']} | ok |"
            )
        else:
            lines.append(f"| {row['symbol']} | — | — | — | FAIL: {row.get('error', '?')} |")
    lines.extend(['', '## Grid (coverage %, median stop distance ATR)', ''])
    for sym, buckets in per_symbol.items():
        lines.append(f'### {sym}')
        lines.append(
            '| setting | coverage % | stop % med | stop % p90 | stop ATR med | stop ATR p90 | NO_STRUCT % | stab |'
        )
        lines.append(
            '|---------|------------|------------|------------|--------------|--------------|-------------|------|'
        )
        for label in sorted(buckets.keys()):
            b = buckets[label]
            ns = b.get('reason_shares', {}).get('NO_STRUCTURE', 0.0)
            stab = b.get('stability_frac')
            stab_s = f'{stab:.3f}' if stab is not None else 'n/a'
            med = b.get('stop_atr_median')
            p90 = b.get('stop_atr_p90')
            med_s = f'{med:.3f}' if med is not None else 'n/a'
            p90_s = f'{p90:.3f}' if p90 is not None else 'n/a'
            pct_med = b.get('stop_pct_median')
            pct_p90 = b.get('stop_pct_p90')
            pct_med_s = f'{pct_med:.2f}' if pct_med is not None else 'n/a'
            pct_p90_s = f'{pct_p90:.2f}' if pct_p90 is not None else 'n/a'
            lines.append(
                f"| {label} | {b['coverage_pct']:.1f} | {pct_med_s} | {pct_p90_s} | "
                f"{med_s} | {p90_s} | {ns:.1f} | {stab_s} |"
            )
        lines.append('')
    lines.append('### Pooled')
    lines.append('| setting | coverage % | stop % med | stop ATR med | stability |')
    lines.append('|---------|------------|------------|--------------|-----------|')
    for label in sorted(pooled.keys()):
        b = pooled[label]
        med = b.get('stop_atr_median')
        med_s = f'{med:.3f}' if med is not None else 'n/a'
        pct_med = b.get('stop_pct_median')
        pct_med_s = f'{pct_med:.2f}' if pct_med is not None else 'n/a'
        stab = b.get('stability_frac')
        stab_s = f'{stab:.3f}' if stab is not None else 'n/a'
        lines.append(f"| {label} | {b['coverage_pct']:.1f} | {pct_med_s} | {med_s} | {stab_s} |")
    lines.extend(
        [
            '',
            '## Stability (last confirmed pivot vs +1 bar)',
            '',
            'Higher fraction = more flip when the next bar arrives (lag / revision).',
            '',
            '## What this does NOT decide',
            '',
            '- No winning N, M, or K; trade-offs only.',
            '- Proxy crypto BRL ≠ US equity structure; equities NOT VERIFIED here.',
            '- No paper orders, fills, or live trading implications.',
            '',
        ]
    )
    return '\n'.join(lines)


def run_measurement_on_frozen(
    paths: list[str],
) -> tuple[dict[str, dict[str, dict[str, Any]]], dict[str, dict[str, Any]]]:
    exit_mod = load_original().exit
    per_symbol: dict[str, dict[str, dict[str, Any]]] = {}
    dist_by_symbol: dict[str, dict[str, tuple[list[float], list[float]]]] = {}
    for path in paths:
        meta, bars = load_frozen(path)
        sym = str(meta.get('symbol', Path(path).name))
        buckets, dist_store = measure_series(bars, exit_mod)
        per_symbol[sym] = buckets
        dist_by_symbol[sym] = dist_store
    pooled = pool_buckets(per_symbol, dist_by_symbol)
    return per_symbol, pooled