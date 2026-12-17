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

US_LIMIT_CENT_KEYS: tuple[str, ...] = (
    'us_max_risk_per_trade_cents',
    'us_max_daily_loss_cents',
    'us_max_weekly_loss_cents',
    'us_max_aggregate_risk_cents',
    'us_prodigy_risk_cents',
)

_FETCH_SQL_LEGACY = (
    'SELECT kill_switch_on, demo_operation_on, capital_cents, max_risk_per_trade_cents, '
    'max_open_positions, max_aggregate_risk_cents, max_daily_loss_cents, '
    'max_weekly_loss_cents, prodigy_risk_cents '
    'FROM control_flags WHERE deleted_at IS NULL ORDER BY created_at DESC LIMIT 1'
)

_FETCH_SQL = (
    'SELECT kill_switch_on, demo_operation_on, capital_cents, max_risk_per_trade_cents, '
    'max_open_positions, max_aggregate_risk_cents, max_daily_loss_cents, '
    'max_weekly_loss_cents, prodigy_risk_cents, '
    'us_capital_cents, us_max_risk_per_trade_cents, us_max_aggregate_risk_cents, '
    'us_max_daily_loss_cents, us_max_weekly_loss_cents, us_prodigy_risk_cents '
    'FROM control_flags WHERE deleted_at IS NULL ORDER BY created_at DESC LIMIT 1'
)


def _coerce_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _coerce_int_or_none(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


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


def flag_cents(flags: dict[str, Any], key: str) -> int:
    return _coerce_int(flags.get(key), int(TIGHT_DEFAULTS[key]))


def _usd_from_us_cents(cents: int | None) -> Decimal | None:
    if cents is None:
        return None
    return Decimal(cents) / Decimal(100)


def _us_loss_limits_confirmed(flags: dict[str, Any]) -> bool:
    return all(_coerce_int_or_none(flags.get(key)) is not None for key in US_LIMIT_CENT_KEYS)


def _brl_cents_snapshot(flags: dict[str, Any]) -> dict[str, int]:
    keys = (
        'capital_cents',
        'max_risk_per_trade_cents',
        'max_aggregate_risk_cents',
        'max_daily_loss_cents',
        'max_weekly_loss_cents',
        'prodigy_risk_cents',
    )
    return {key: flag_cents(flags, key) for key in keys}


def _capital_usd_and_source(
    flags: dict[str, Any],
    equity_usd: Any,
) -> tuple[Decimal | None, str]:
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
    us_cap = _coerce_int_or_none(flags.get('us_capital_cents'))
    if us_cap is not None:
        return _usd_from_us_cents(us_cap), 'explicit_usd'
    return None, 'unconfirmed'


def _us_limits_status(flags: dict[str, Any]) -> str:
    explicit = flags.get('us_limits_status')
    if explicit in ('us_migration_missing', 'us_limits_unconfirmed', 'ok'):
        return str(explicit)
    if flags.get('us_limits_migration_missing'):
        return 'us_migration_missing'
    if _us_loss_limits_confirmed(flags):
        return 'ok'
    return 'us_limits_unconfirmed'


def us_paper_limits(
    flags: dict[str, Any],
    fx: Decimal | None = None,
    equity_usd: Decimal | float | int | None = None,
) -> dict[str, Any]:
    if fx is not None:
        _require_positive_fx(fx)
    capital_usd, capital_source = _capital_usd_and_source(flags, equity_usd)
    confirmed = _us_loss_limits_confirmed(flags)
    limits_currency = 'USD' if confirmed else 'unconfirmed'
    status = _us_limits_status(flags)

    view: dict[str, Any] = {
        'limits_currency': limits_currency,
        'us_limits_status': status,
        'capital_source': capital_source,
        'capital_usd': capital_usd,
        'max_open_positions': flag_cents(flags, 'max_open_positions'),
        'brl_cents': _brl_cents_snapshot(flags),
    }
    if confirmed:
        view['max_loss_per_trade_usd'] = _usd_from_us_cents(
            _coerce_int_or_none(flags.get('us_max_risk_per_trade_cents')),
        )
        view['max_daily_loss_usd'] = _usd_from_us_cents(
            _coerce_int_or_none(flags.get('us_max_daily_loss_cents')),
        )
        view['max_weekly_loss_usd'] = _usd_from_us_cents(
            _coerce_int_or_none(flags.get('us_max_weekly_loss_cents')),
        )
        view['max_aggregate_risk_usd'] = _usd_from_us_cents(
            _coerce_int_or_none(flags.get('us_max_aggregate_risk_cents')),
        )
        view['prodigy_risk_usd'] = _usd_from_us_cents(
            _coerce_int_or_none(flags.get('us_prodigy_risk_cents')),
        )
    else:
        view['max_loss_per_trade_usd'] = None
        view['max_daily_loss_usd'] = None
        view['max_weekly_loss_usd'] = None
        view['max_aggregate_risk_usd'] = None
        view['prodigy_risk_usd'] = None
    return view


def merge_row(
    row: tuple[Any, ...] | None,
    *,
    us_migration_missing: bool = False,
) -> dict[str, Any]:
    out = dict(TIGHT_DEFAULTS)
    for key in US_LIMIT_CENT_KEYS:
        out[key] = None
    out['us_capital_cents'] = None
    if not row:
        out['us_limits_status'] = (
            'us_migration_missing' if us_migration_missing else 'us_limits_unconfirmed'
        )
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
    us_keys = (
        'us_capital_cents',
        'us_max_risk_per_trade_cents',
        'us_max_aggregate_risk_cents',
        'us_max_daily_loss_cents',
        'us_max_weekly_loss_cents',
        'us_prodigy_risk_cents',
    )
    base = len(keys)
    if us_migration_missing or len(row) <= base:
        out['us_limits_status'] = 'us_migration_missing'
        return out
    for offset, key in enumerate(us_keys):
        out[key] = _coerce_int_or_none(row[base + offset])
    out['us_limits_status'] = 'ok' if _us_loss_limits_confirmed(out) else 'us_limits_unconfirmed'
    return out


def _undefined_column_error(exc: BaseException) -> bool:
    text = str(exc).lower()
    return 'us_capital_cents' in text or 'undefined column' in text or 'does not exist' in text


def _fetch_flags_row(cur: Any) -> tuple[tuple[Any, ...] | None, bool]:
    try:
        cur.execute(_FETCH_SQL)
        return cur.fetchone(), False
    except Exception as exc:
        if not _undefined_column_error(exc):
            raise
        cur.execute(_FETCH_SQL_LEGACY)
        return cur.fetchone(), True


def fetch_control_flags(
    *,
    conn_factory: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    if not os.environ.get('LEDGER_DATABASE_URL', '').strip():
        flags = dict(TIGHT_DEFAULTS)
        for key in ('us_capital_cents', *US_LIMIT_CENT_KEYS):
            flags[key] = None
        flags['us_limits_status'] = 'us_limits_unconfirmed'
        return flags
    if conn_factory is None:
        from ledger_store import connect

        conn_factory = connect
    try:
        with conn_factory() as conn:
            with conn.cursor() as cur:
                row, legacy = _fetch_flags_row(cur)
        return merge_row(row, us_migration_missing=legacy)
    except Exception:
        flags = dict(TIGHT_DEFAULTS)
        for key in ('us_capital_cents', *US_LIMIT_CENT_KEYS):
            flags[key] = None
        flags['us_limits_status'] = 'us_limits_unconfirmed'
        return flags


def demo_send_allowed(
    *,
    conn_factory: Callable[..., Any] | None = None,
) -> tuple[bool, str | None]:
    flags = fetch_control_flags(conn_factory=conn_factory)
    if flags.get('demo_operation_on') is True:
        return True, None
    return False, 'DEMO_OPERATION_OFF'