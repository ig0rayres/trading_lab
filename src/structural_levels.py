"""Pure structural swing levels from hourly OHLC bars — no network, no defaults."""
from __future__ import annotations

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