"""Pure structural swing levels from hourly OHLC bars — no network, no defaults."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

REASON_NO_STRUCTURE = 'NO_STRUCTURE'
REASON_PARAMS_UNSET = 'STRUCTURE_PARAMS_UNSET'

_Ohlc = Mapping[str, float]


@dataclass(frozen=True)
class StructureOutcome:
    stop: float | None
    target: float | None
    reason: str | None
    target_fallback: bool = False


def stop_inside_forecast_band(
    stop: float,
    *,
    stop_ref: float,
    q90_max: float,
) -> bool:
    return stop_ref <= stop <= q90_max


def confirmed_swing_lows(bars: Sequence[_Ohlc], pivot_bars: int) -> list[tuple[int, float]]:
    return _confirmed_pivots(bars, pivot_bars, use_high=False)


def confirmed_swing_highs(bars: Sequence[_Ohlc], pivot_bars: int) -> list[tuple[int, float]]:
    return _confirmed_pivots(bars, pivot_bars, use_high=True)


def zigzag_pivots(
    bars: Sequence[_Ohlc],
    threshold: float,
) -> list[tuple[int, float, str]]:
    th = _require_positive_threshold(threshold)
    if len(bars) < 2:
        return []
    pivots: list[tuple[int, float, str]] = []
    direction: str | None = None
    pending_high = (0, float(bars[0]['h']))
    pending_low = (0, float(bars[0]['l']))
    for i in range(1, len(bars)):
        h = float(bars[i]['h'])
        low_px = float(bars[i]['l'])
        if direction is None:
            direction, pending_high, pending_low = _zigzag_boot(
                pending_high, pending_low, h, low_px, th, i,
            )
            continue
        direction, pending_high, pending_low, pivots = _zigzag_step(
            direction, pending_high, pending_low, h, low_px, th, i, pivots,
        )
    return pivots


def structure_levels_zigzag(
    bars: Sequence[_Ohlc],
    *,
    side: str,
    entry: float,
    threshold: float,
    atr_k: float | None,
    atr: float | None,
) -> StructureOutcome:
    if _zigzag_atr_params_missing(atr_k, atr):
        return StructureOutcome(None, None, REASON_PARAMS_UNSET)
    assert atr_k is not None and atr is not None
    th = _require_positive_threshold(threshold)
    buffer = float(atr_k) * float(atr)
    norm = str(side or '').strip().lower()
    if norm in {'long', 'buy', 'b'}:
        return _long_levels_zigzag(bars, entry, th, buffer)
    if norm in {'short', 'sell', 's'}:
        return _short_levels_zigzag(bars, entry, th, buffer)
    return StructureOutcome(None, None, REASON_NO_STRUCTURE)


def structure_levels(
    bars: Sequence[_Ohlc],
    *,
    side: str,
    entry: float,
    pivot_bars: int | None,
    atr_k: float | None,
    atr: float | None,
) -> StructureOutcome:
    missing = _params_missing(pivot_bars, atr_k, atr)
    if missing:
        return StructureOutcome(None, None, REASON_PARAMS_UNSET)
    assert pivot_bars is not None and atr_k is not None and atr is not None
    buffer = atr_k * atr
    norm = str(side or '').strip().lower()
    if norm in {'long', 'buy', 'b'}:
        return _long_levels(bars, entry, pivot_bars, buffer)
    if norm in {'short', 'sell', 's'}:
        return _short_levels(bars, entry, pivot_bars, buffer)
    return StructureOutcome(None, None, REASON_NO_STRUCTURE)


def structure_coverage_summary(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    total = len(rows)
    valid = 0
    reasons: dict[str, int] = {}
    for row in rows:
        out = structure_levels(
            row['bars'],
            side=row['side'],
            entry=float(row['entry']),
            pivot_bars=row.get('pivot_bars'),
            atr_k=row.get('atr_k'),
            atr=row.get('atr'),
        )
        if out.reason:
            reasons[out.reason] = reasons.get(out.reason, 0) + 1
            continue
        if out.stop is not None and (out.target is not None or out.target_fallback):
            valid += 1
    return {
        'total': total,
        'valid': valid,
        'coverage_pct': (100.0 * valid / total) if total else 0.0,
        'reasons': reasons,
    }


def _require_positive_threshold(threshold: float) -> float:
    th = float(threshold)
    if th <= 0 or math.isnan(th):
        raise ValueError('threshold must be a positive finite number')
    return th


def _zigzag_atr_params_missing(atr_k: float | None, atr: float | None) -> bool:
    if atr_k is None or atr is None:
        return True
    if float(atr_k) <= 0 or float(atr) <= 0:
        return True
    return False


def _zigzag_boot(
    pending_high: tuple[int, float],
    pending_low: tuple[int, float],
    h: float,
    low_px: float,
    th: float,
    i: int,
) -> tuple[str | None, tuple[int, float], tuple[int, float]]:
    hi = pending_high if h <= pending_high[1] else (i, h)
    lo = pending_low if low_px >= pending_low[1] else (i, low_px)
    if h >= lo[1] + th:
        return 'up', hi if h > hi[1] else (i, h), lo
    if low_px <= hi[1] - th:
        return 'down', hi, lo if low_px < lo[1] else (i, low_px)
    return None, hi, lo


def _zigzag_step(
    direction: str,
    pending_high: tuple[int, float],
    pending_low: tuple[int, float],
    h: float,
    low_px: float,
    th: float,
    i: int,
    pivots: list[tuple[int, float, str]],
) -> tuple[str, tuple[int, float], tuple[int, float], list[tuple[int, float, str]]]:
    if direction == 'up':
        hi = (i, h) if h > pending_high[1] else pending_high
        if hi[1] - low_px >= th:
            pivots.append((hi[0], hi[1], 'high'))
            return 'down', hi, (i, low_px), pivots
        return direction, hi, pending_low, pivots
    lo = (i, low_px) if low_px < pending_low[1] else pending_low
    if h - lo[1] >= th:
        pivots.append((lo[0], lo[1], 'low'))
        return 'up', (i, h), lo, pivots
    return direction, pending_high, lo, pivots


def _split_zigzag_pivots(
    pivots: list[tuple[int, float, str]],
) -> tuple[list[tuple[int, float]], list[tuple[int, float]]]:
    lows = [(i, px) for i, px, kind in pivots if kind == 'low']
    highs = [(i, px) for i, px, kind in pivots if kind == 'high']
    return lows, highs


def _long_levels_zigzag(
    bars: Sequence[_Ohlc],
    entry: float,
    threshold: float,
    buffer: float,
) -> StructureOutcome:
    lows, highs = _split_zigzag_pivots(zigzag_pivots(bars, threshold))
    stop_row = _last_below(lows, entry)
    if stop_row is None:
        return StructureOutcome(None, None, REASON_NO_STRUCTURE)
    stop = stop_row[1] - buffer
    target_row = _nearest_above(highs, entry)
    if target_row is None:
        return StructureOutcome(stop, None, None, target_fallback=True)
    return StructureOutcome(stop, target_row[1], None)


def _short_levels_zigzag(
    bars: Sequence[_Ohlc],
    entry: float,
    threshold: float,
    buffer: float,
) -> StructureOutcome:
    lows, highs = _split_zigzag_pivots(zigzag_pivots(bars, threshold))
    stop_row = _last_above(highs, entry)
    if stop_row is None:
        return StructureOutcome(None, None, REASON_NO_STRUCTURE)
    stop = stop_row[1] + buffer
    target_row = _nearest_below(lows, entry)
    if target_row is None:
        return StructureOutcome(stop, None, None, target_fallback=True)
    return StructureOutcome(stop, target_row[1], None)


def _params_missing(
    pivot_bars: int | None,
    atr_k: float | None,
    atr: float | None,
) -> bool:
    if pivot_bars is None or atr_k is None or atr is None:
        return True
    if int(pivot_bars) <= 0 or float(atr_k) <= 0 or float(atr) <= 0:
        return True
    return False


def _long_levels(
    bars: Sequence[_Ohlc],
    entry: float,
    pivot_bars: int,
    buffer: float,
) -> StructureOutcome:
    lows = confirmed_swing_lows(bars, pivot_bars)
    stop_row = _last_below(lows, entry)
    if stop_row is None:
        return StructureOutcome(None, None, REASON_NO_STRUCTURE)
    _, swing_low = stop_row
    stop = swing_low - buffer
    highs = confirmed_swing_highs(bars, pivot_bars)
    target_row = _nearest_above(highs, entry)
    if target_row is None:
        return StructureOutcome(stop, None, None, target_fallback=True)
    return StructureOutcome(stop, target_row[1], None)


def _short_levels(
    bars: Sequence[_Ohlc],
    entry: float,
    pivot_bars: int,
    buffer: float,
) -> StructureOutcome:
    highs = confirmed_swing_highs(bars, pivot_bars)
    stop_row = _last_above(highs, entry)
    if stop_row is None:
        return StructureOutcome(None, None, REASON_NO_STRUCTURE)
    _, swing_high = stop_row
    stop = swing_high + buffer
    lows = confirmed_swing_lows(bars, pivot_bars)
    target_row = _nearest_below(lows, entry)
    if target_row is None:
        return StructureOutcome(stop, None, None, target_fallback=True)
    return StructureOutcome(stop, target_row[1], None)


def _confirmed_pivots(
    bars: Sequence[_Ohlc],
    pivot_bars: int,
    *,
    use_high: bool,
) -> list[tuple[int, float]]:
    n = int(pivot_bars)
    out: list[tuple[int, float]] = []
    last_i = len(bars) - 1 - n
    if last_i < n:
        return out
    key = 'h' if use_high else 'l'
    for i in range(n, last_i + 1):
        px = float(bars[i][key])
        if _is_pivot(bars, i, n, px, use_high=use_high):
            out.append((i, px))
    return out


def _is_pivot(
    bars: Sequence[_Ohlc],
    i: int,
    n: int,
    px: float,
    *,
    use_high: bool,
) -> bool:
    key = 'h' if use_high else 'l'
    for j in range(i - n, i):
        other = float(bars[j][key])
        if use_high:
            if other >= px:
                return False
        elif other <= px:
            return False
    for j in range(i + 1, i + n + 1):
        other = float(bars[j][key])
        if use_high:
            if other >= px:
                return False
        elif other <= px:
            return False
    return True


def _last_below(rows: Sequence[tuple[int, float]], entry: float) -> tuple[int, float] | None:
    below = [r for r in rows if r[1] < entry]
    if not below:
        return None
    return max(below, key=lambda r: r[0])


def _last_above(rows: Sequence[tuple[int, float]], entry: float) -> tuple[int, float] | None:
    above = [r for r in rows if r[1] > entry]
    if not above:
        return None
    return max(above, key=lambda r: r[0])


def _nearest_above(rows: Sequence[tuple[int, float]], entry: float) -> tuple[int, float] | None:
    above = [r for r in rows if r[1] > entry]
    if not above:
        return None
    return min(above, key=lambda r: r[1])


def _nearest_below(rows: Sequence[tuple[int, float]], entry: float) -> tuple[int, float] | None:
    below = [r for r in rows if r[1] < entry]
    if not below:
        return None
    return max(below, key=lambda r: r[1])