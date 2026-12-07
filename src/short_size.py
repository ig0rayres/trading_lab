"""Lab short sizing — mirrors signal_copy BRL caps without patching upstream vendor."""
from __future__ import annotations

from decimal import Decimal, ROUND_DOWN
from typing import Any

_RISK_BRL = Decimal('50')
_NOTIONAL_BRL = Decimal('5000')


def _plan_float(plan: dict[str, Any], key: str) -> float | None:
    try:
        val = float(plan[key])
    except (KeyError, TypeError, ValueError):
        return None
    if val <= 0:
        return None
    return val


def size_short_trade(plan: dict[str, Any], fx: Decimal | float) -> tuple[int | None, str | None]:
    """Integer share qty from 50 BRL risk and 5000 BRL notional; short stop above entry."""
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