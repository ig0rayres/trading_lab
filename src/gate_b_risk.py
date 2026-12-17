"""Gate B: upstream trader-risk check + Trading Lab paper policy. No broker calls."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from gate_b_session import within_signal_session
from paper_audit import amount
from risk_control_flags import TIGHT_DEFAULTS, brl_from_cents, fetch_control_flags, us_paper_limits

PAPER_CAPITAL_BRL = brl_from_cents(int(TIGHT_DEFAULTS['capital_cents']))
PAPER_RISK_BRL = brl_from_cents(int(TIGHT_DEFAULTS['max_risk_per_trade_cents']))
PAPER_DAILY_LOSS_BRL = brl_from_cents(int(TIGHT_DEFAULTS['max_daily_loss_cents']))
MAX_CONCURRENT_TRADES = int(TIGHT_DEFAULTS['max_open_positions'])


def open_positions_cap_reached(open_positions, cap=MAX_CONCURRENT_TRADES) -> str | None:
    if open_positions is None:
        return None
    if len(open_positions) >= cap:
        return 'MAX_POSITIONS'
    return None


def kill_switch_active(env: dict[str, str] | None = None, conn_factory=None) -> bool:
    env = env or os.environ
    if env.get('TRADING_LAB_KILL_SWITCH', '').lower() in ('1', 'true', 'yes', 'on'):
        return True
    if not os.environ.get('LEDGER_DATABASE_URL', '').strip():
        return False
    if conn_factory is None:
        from ledger_store import connect

        conn_factory = connect
    try:
        with conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    'SELECT kill_switch_on FROM control_flags WHERE deleted_at IS NULL '
                    'ORDER BY created_at DESC LIMIT 1'
                )
                row = cur.fetchone()
        return bool(row and row[0])
    except Exception:
        return False


def config_for_fx(
    fx: Decimal,
    flags: dict[str, Any] | None = None,
    *,
    allow_short: bool = False,
    dashboard_root: Path | None = None,
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    flags = flags or TIGHT_DEFAULTS
    env = env or os.environ
    from operation_params import load_settings, read_paper_equity_usd  # noqa: PLC0415

    equity_usd, _eq_err = read_paper_equity_usd(env, use_cache=True)
    view = us_paper_limits(flags, fx, equity_usd)
    if view.get('limits_currency') != 'USD':
        raise ValueError('LIMITS_CURRENCY_UNCONFIRMED')
    cap_raw = view.get('capital_usd')
    loss_raw = view.get('max_loss_per_trade_usd')
    daily_raw = view.get('max_daily_loss_usd')
    if cap_raw is None or loss_raw is None or daily_raw is None:
        raise ValueError('LIMITS_CURRENCY_UNCONFIRMED')
    cap_usd = float(cap_raw)
    max_loss_usd = float(loss_raw)
    max_daily = float(daily_raw)
    max_trades = int(view['max_open_positions'])
    root = dashboard_root or Path(env.get('DASHBOARD_ROOT', '/app/reports'))
    min_rr = 2.0
    try:
        op = load_settings(root)
        min_rr = float(op.get('min_reward_risk') or 2.0)
    except Exception:
        pass
    return {
        'budget': cap_usd,
        'max_loss_per_trade_usd': max_loss_usd,
        'max_daily_loss_usd': max_daily,
        'max_trades_per_day': max_trades,
        'max_orders_per_day': max_trades,
        'max_order_usd': cap_usd,
        'paper': True,
        'require_stop': True,
        'min_reward_risk': min_rr,
        'allow_short': bool(allow_short),
        'allow_margin': False,
    }


def reward_risk_ratio_cents(entry: float, stop: float, target: float) -> float:
    """Cent-based R:R matching trader-risk/check.py (Gate B)."""
    risk_c = int(round(abs(entry - stop) * 100))
    if risk_c <= 0:
        return 0.0
    reward_c = int(round(abs(target - entry) * 100))
    return round(reward_c / float(risk_c), 2)


def min_reward_risk_default(fx: Decimal, flags: dict[str, Any] | None = None) -> float:
    return float(config_for_fx(fx, flags)['min_reward_risk'])


def signal_to_bracket_order(signal: dict[str, Any]) -> dict[str, Any]:
    entry = float(amount(signal['entry']))
    stop = float(amount(signal['stop']))
    target = float(amount(signal['target']))
    qty = int(signal['quantity'])
    sym = str(signal['symbol']).upper()
    side = str(signal.get('side') or 'buy').lower()
    if side not in ('buy', 'sell'):
        side = 'buy'
    return {
        'symbol': sym,
        'side': side,
        'qty': str(qty),
        'type': 'limit',
        'time_in_force': 'day',
        'limit_price': '%.2f' % entry,
        'order_class': 'bracket',
        'take_profit_limit_price': '%.2f' % target,
        'stop_loss_stop_price': '%.2f' % stop,
        'plan': {'entry': entry, 'stop': stop, 'target': target},
    }


def evaluate_signed_signal(
    signal: dict[str, Any],
    *,
    fx: Decimal,
    portfolio=None,
    state=None,
    now=None,
    env: dict[str, str] | None = None,
    open_positions=None,
    strategy_phase: str | None = None,
    conn_factory=None,
    dashboard_root=None,
) -> dict[str, Any]:
    """Return decision dict: paper_allowed | rejected with reject_code."""
    if kill_switch_active(env):
        return {'decision': 'rejected', 'reject_code': 'KILL_SWITCH', 'risk_amount_cents': 0}
    if now is not None and now.tzinfo is None:
        session_now = now.replace(tzinfo=timezone.utc)
    elif now is not None:
        session_now = now
    else:
        session_now = datetime.now(timezone.utc)
    if os.environ.get('LEDGER_DATABASE_URL', '').strip():
        from ledger_loss_anchor import gate_b_loss_reject

        loss_code = gate_b_loss_reject(conn_factory=conn_factory, now_utc=session_now)
        if loss_code:
            return {
                'decision': 'rejected',
                'reject_code': loss_code,
                'risk_amount_cents': 0,
            }
    if not within_signal_session(signal, session_now):
        return {'decision': 'rejected', 'reject_code': 'OUTSIDE_SESSION', 'risk_amount_cents': 0}
    flags = fetch_control_flags(conn_factory=conn_factory)
    from operation_params import read_paper_equity_usd  # noqa: PLC0415

    equity_usd, _eq_err = read_paper_equity_usd(env or os.environ, use_cache=True)
    preview = us_paper_limits(flags, fx, equity_usd)
    if preview.get('limits_currency') != 'USD':
        return {
            'decision': 'rejected',
            'reject_code': 'LIMITS_CURRENCY_UNCONFIRMED',
            'risk_amount_cents': 0,
        }
    cap_code = open_positions_cap_reached(
        open_positions, cap=int(flags['max_open_positions']),
    )
    if cap_code:
        return {'decision': 'rejected', 'reject_code': cap_code, 'risk_amount_cents': 0}
    from strategy_catalog import gate_b_strategy_reject

    strat_code = gate_b_strategy_reject(
        signal, strategy_phase=strategy_phase, conn_factory=conn_factory
    )
    if strat_code:
        return {'decision': 'rejected', 'reject_code': strat_code, 'risk_amount_cents': 0}
    from original import load_original

    risk = load_original().risk
    order = signal_to_bracket_order(signal)
    short_entry = str(signal.get('side') or 'buy').lower() == 'sell'
    prices = {order['symbol']: order['plan']['entry']}
    price_times = {order['symbol']: now} if now is not None else None
    res = risk.check(
        [order],
        config_for_fx(
            fx,
            flags,
            allow_short=short_entry,
            dashboard_root=dashboard_root,
            env=env,
        ),
        portfolio,
        prices,
        state,
        now=now,
        price_times=price_times,
    )
    row = res['results'][0]
    if row['verdict'] == 'PASS':
        max_loss = row.get('max_loss') or 0.0
        risk_cents = int(Decimal(str(max_loss)) * fx * 100)
        return {
            'decision': 'paper_allowed',
            'reject_code': None,
            'risk_amount_cents': risk_cents,
            'upstream_fingerprint': row.get('fingerprint'),
        }
    reason = (row.get('reasons') or ['RISK_BLOCK'])[0]
    code = reason.split(':', 1)[0].strip().replace(' ', '_').upper()[:64]
    return {'decision': 'rejected', 'reject_code': code or 'RISK_BLOCK', 'risk_amount_cents': 0}


def broker_open_positions(broker_get, env):
    """Read Alpaca paper positions for Gate B cap. Returns list or None if unavailable."""
    if broker_get is None:
        return None
    try:
        pos = broker_get('/v2/positions', env)
        return pos if isinstance(pos, list) else None
    except Exception:
        return None
