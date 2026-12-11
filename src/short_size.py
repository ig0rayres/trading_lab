"""Lab short sizing — mirrors signal_copy BRL caps without patching upstream vendor."""
from __future__ import annotations

from decimal import Decimal, ROUND_CEILING, ROUND_DOWN, ROUND_FLOOR
from typing import Any

_RISK_BRL = Decimal('50')
_NOTIONAL_BRL = Decimal('5000')
_CENT = Decimal('0.01')


def cent_reward_risk(entry: float, stop: float, target: float) -> float:
    risk_c = int(round(abs(entry - stop) * 100))
    if risk_c <= 0:
        return 0.0
    reward_c = int(round(abs(target - entry) * 100))
    return round(reward_c / float(risk_c), 2)


def _ceil_cent(value: float) -> float:
    return float(Decimal(str(value)).quantize(_CENT, rounding=ROUND_CEILING))


def _floor_cent(value: float) -> float:
    return float(Decimal(str(value)).quantize(_CENT, rounding=ROUND_FLOOR))


def short_exit_from_prices(
    entry: float,
    stop: float,
    target: float | None,
    *,
    target_r: float,
    min_rr: float,
    min_risk_pct: float,
) -> tuple[float, float, float]:
    if entry <= 0:
        raise ValueError('INVALID_SHORT_PLAN')
    stop_px = _ceil_cent(stop)
    risk = stop_px - entry
    floor_risk = entry * float(min_risk_pct) / 100.0
    if risk < floor_risk:
        raise ValueError('STOP_TOO_TIGHT')
    if risk <= 0:
        raise ValueError('INVALID_SHORT_PLAN')
    if target is not None:
        target_px = _floor_cent(target)
        if not (stop_px > entry > target_px > 0):
            raise ValueError('INVALID_SHORT_GEOMETRY')
        rr = cent_reward_risk(entry, stop_px, target_px)
        return stop_px, target_px, rr
    target_px = _floor_cent(entry - target_r * risk)
    while cent_reward_risk(entry, stop_px, target_px) + 1e-9 < min_rr:
        target_px = _floor_cent(target_px - 0.01)
        if target_px <= 0 or target_px >= entry:
            raise ValueError('INVALID_SHORT_PLAN')
    if not (stop_px > entry > target_px > 0):
        raise ValueError('INVALID_SHORT_GEOMETRY')
    rr = cent_reward_risk(entry, stop_px, target_px)
    return stop_px, target_px, rr


def short_exit_levels(
    entry: float,
    stop_pct: float,
    *,
    target_r: float = 2.0,
    min_rr: float = 2.0,
) -> tuple[float, float, float]:
    """Documented-gap short mirror of trader-exit 2R (long-only vendor)."""
    if entry <= 0 or stop_pct <= 0:
        raise ValueError('INVALID_SHORT_PLAN')
    stop = _ceil_cent(entry * (1 + stop_pct / 100))
    risk = stop - entry
    if risk <= 0:
        raise ValueError('INVALID_SHORT_PLAN')
    target = _floor_cent(entry - target_r * risk)
    while cent_reward_risk(entry, stop, target) + 1e-9 < min_rr:
        target = _floor_cent(target - 0.01)
        if target <= 0 or target >= entry:
            raise ValueError('INVALID_SHORT_PLAN')
    rr = cent_reward_risk(entry, stop, target)
    return stop, target, rr


def _plan_float(plan: dict[str, Any], key: str) -> float | None:
    try:
        val = float(plan[key])
    except (KeyError, TypeError, ValueError):
        return None
    if val <= 0:
        return None
    return val


def size_short_trade(plan: dict[str, Any], fx: Decimal | float) -> tuple[int | None, str | None]:
    """Integer share qty from operation risk cap and 5000 BRL notional; short stop above entry."""
    entry = _plan_float(plan, 'entry')
    stop = _plan_float(plan, 'stop')
    target = _plan_float(plan, 'target')
    if entry is None or stop is None or target is None:
        return None, 'INVALID_PLAN'
    if not (stop > entry > 0 and entry > target > 0):
        return None, 'INVALID_SHORT_GEOMETRY'
    try:
        fx_d = Decimal(str(fx))
    except (TypeError, ValueError):
        return None, 'INVALID_FX'
    if fx_d <= 0:
        return None, 'INVALID_FX'
    try:
        import os
        from operation_params import dashboard_root, trade_caps_decimal  # noqa: PLC0415

        risk_cap, notional_cap, _meta = trade_caps_decimal(dashboard_root(), fx_d, env=os.environ)
    except Exception:
        risk_cap = _RISK_BRL / fx_d
        notional_cap = _NOTIONAL_BRL / fx_d
    risk_per_share = Decimal(str(stop)) - Decimal(str(entry))
    if risk_per_share <= 0:
        return None, 'INVALID_SHORT_GEOMETRY'
    qty_risk = int((risk_cap / risk_per_share).to_integral_value(rounding=ROUND_DOWN))
    qty_notional = int((notional_cap / Decimal(str(entry))).to_integral_value(rounding=ROUND_DOWN))
    qty = min(qty_risk, qty_notional)
    if qty < 1:
        return None, 'NO_SIZE'
    return qty, None