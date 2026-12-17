"""Risk anchors from panel control_flags; tight coded ceiling when DB is unavailable."""
from __future__ import annotations

import os
from decimal import Decimal
from typing import Any, Callable

TIGHT_DEFAULTS: dict[str, Any] = {
    'capital_cents': 500_000,
    'max_risk_per_trade_cents': 5_000,
    'max_open_positions': 3,
    'max_aggregate_risk_cents': 20_000,
    'max_daily_loss_cents': 20_000,
    'max_weekly_loss_cents': 50_000,
    'prodigy_risk_cents': 2_000,
    'demo_operation_on': False,
    'kill_switch_on': False,
}

_FETCH_SQL = (
    'SELECT kill_switch_on, demo_operation_on, capital_cents, max_risk_per_trade_cents, '
    'max_open_positions, max_aggregate_risk_cents, max_daily_loss_cents, '
    'max_weekly_loss_cents, prodigy_risk_cents '
    'FROM control_flags WHERE deleted_at IS NULL ORDER BY created_at DESC LIMIT 1'
)


def _coerce_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def brl_from_cents(cents: int) -> Decimal:
    return Decimal(cents) / Decimal(100)


def _require_positive_fx(fx: Any) -> Decimal:
    if fx is None:
        raise ValueError('fx must be a positive number')
    try:
        rate = fx if isinstance(fx, Decimal) else Decimal(str(fx))
    except Exception as exc:
        raise ValueError('fx must be a positive number') from exc
    if rate <= 0:
        raise ValueError('fx must be a positive number')
    return rate


def _flag_cents(flags: dict[str, Any], key: str) -> int:
    return _coerce_int(flags.get(key), int(TIGHT_DEFAULTS[key]))


def _brl_cents_to_usd(cents: int, fx: Decimal) -> Decimal:
    return brl_from_cents(cents) / fx


def _capital_usd_and_source(
    flags: dict[str, Any],
    fx: Decimal,
    equity_usd: Any,
) -> tuple[Decimal, str]:
    if equity_usd is not None:
        try:
            equity = (
                equity_usd
                if isinstance(equity_usd, Decimal)
                else Decimal(str(equity_usd))
            )
        except Exception:
            equity = Decimal(0)
        if equity > 0:
            return equity, 'broker_equity'
    cents = _flag_cents(flags, 'capital_cents')
    return _brl_cents_to_usd(cents, fx), 'explicit_fallback'


def us_paper_limits(
    flags: dict[str, Any],
    fx: Decimal,
    equity_usd: Decimal | float | int | None = None,
) -> dict[str, Any]:
    rate = _require_positive_fx(fx)
    capital_usd, capital_source = _capital_usd_and_source(flags, rate, equity_usd)
    return {
        'capital_usd': capital_usd,
        'capital_source': capital_source,
        'max_loss_per_trade_usd': _brl_cents_to_usd(
            _flag_cents(flags, 'max_risk_per_trade_cents'),
            rate,
        ),
        'max_daily_loss_usd': _brl_cents_to_usd(
            _flag_cents(flags, 'max_daily_loss_cents'),
            rate,
        ),
        'max_weekly_loss_usd': _brl_cents_to_usd(
            _flag_cents(flags, 'max_weekly_loss_cents'),
            rate,
        ),
        'max_aggregate_risk_usd': _brl_cents_to_usd(
            _flag_cents(flags, 'max_aggregate_risk_cents'),
            rate,
        ),
        'prodigy_risk_usd': _brl_cents_to_usd(
            _flag_cents(flags, 'prodigy_risk_cents'),
            rate,
        ),
        'max_open_positions': _flag_cents(flags, 'max_open_positions'),
    }


def merge_row(row: tuple[Any, ...] | None) -> dict[str, Any]:
    out = dict(TIGHT_DEFAULTS)
    if not row:
        return out
    keys = (
        'kill_switch_on',
        'demo_operation_on',
        'capital_cents',
        'max_risk_per_trade_cents',
        'max_open_positions',
        'max_aggregate_risk_cents',
        'max_daily_loss_cents',
        'max_weekly_loss_cents',
        'prodigy_risk_cents',
    )
    for idx, key in enumerate(keys):
        raw = row[idx]
        if key in ('kill_switch_on', 'demo_operation_on'):
            out[key] = bool(raw) if raw is not None else out[key]
        elif raw is not None:
            out[key] = _coerce_int(raw, int(TIGHT_DEFAULTS[key]))
    return out


def fetch_control_flags(
    *,
    conn_factory: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    if not os.environ.get('LEDGER_DATABASE_URL', '').strip():
        return dict(TIGHT_DEFAULTS)
    if conn_factory is None:
        from ledger_store import connect

        conn_factory = connect
    try:
        with conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(_FETCH_SQL)
                row = cur.fetchone()
        return merge_row(row)
    except Exception:
        return dict(TIGHT_DEFAULTS)


def demo_send_allowed(
    *,
    conn_factory: Callable[..., Any] | None = None,
) -> tuple[bool, str | None]:
    flags = fetch_control_flags(conn_factory=conn_factory)
    if flags.get('demo_operation_on') is True:
        return True, None
    return False, 'DEMO_OPERATION_OFF'
