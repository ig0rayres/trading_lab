"""Defer US equity signals until regular session open; re-issue with fresh price."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable

from gate_b_session import market_from_signal, within_regular_session
from paper_audit import amount, get_json, validate_env
from us_equity_symbol import normalize_us_symbol


def webhooks_root(queue_dir: Path) -> Path:
    return Path(queue_dir).parent


def deferred_dir(queue_dir: Path) -> Path:
    return webhooks_root(queue_dir) / 'deferred'


def discarded_dir(queue_dir: Path) -> Path:
    return webhooks_root(queue_dir) / 'deferred_discarded'


def _journal_path(queue_dir: Path) -> Path:
    return webhooks_root(queue_dir) / 'journal.jsonl'


def _append_journal(queue_dir: Path, entry: dict[str, Any]) -> None:
    path = _journal_path(queue_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + '\n')


def _alpaca_clock_configured(env: dict[str, str]) -> bool:
    try:
        validate_env(env)
        return True
    except ValueError:
        return False


def is_us_market_open(
    now: datetime | None = None,
    env: dict[str, str] | None = None,
    *,
    clock_get: Callable[..., Any] | None = None,
) -> bool:
    env = env or dict(os.environ)
    now = now or datetime.now(timezone.utc)
    if _alpaca_clock_configured(env):
        getter = clock_get or get_json
        try:
            clock = getter('/v2/clock', env)
            if isinstance(clock, dict) and 'is_open' in clock:
                return bool(clock.get('is_open'))
        except Exception:
            pass
    return within_regular_session(now)


def is_deferrable_us_signal(signal: dict[str, Any]) -> bool:
    return market_from_signal(signal) == 'US_EQUITY'


def is_close_signal(signal: dict[str, Any]) -> bool:
    sid = str(signal.get('signal_id') or '')
    if sid.startswith('c2-close-'):
        return True
    try:
        entry, stop, target = (amount(signal[k]) for k in ('entry', 'stop', 'target'))
        return entry > 0 and entry == stop == target
    except (KeyError, TypeError, ValueError):
        return False


def _timesfm_family_provider(provider: str) -> bool:
    return str(provider or '') in ('timesfm', 'timesfm_manual')


_STRUCTURAL_LEVELS_SOURCES = frozenset(
    {'structure_1h', 'structure_target', 'orb_upstream'},
)


def _structural_levels_source(signal: dict[str, Any]) -> bool:
    return str(signal.get('levels_source') or '') in _STRUCTURAL_LEVELS_SOURCES


def _signal_has_exit_prices(signal: dict[str, Any]) -> bool:
    try:
        stop = float(amount(signal['stop']))
        target = float(amount(signal['target']))
    except (KeyError, TypeError, ValueError):
        return False
    return stop > 0 and target > 0


def _timesfm_stop_pct_from_dashboard() -> float | None:
    try:
        from operation_params import dashboard_root, effective_stop_pct  # noqa: PLC0415

        return effective_stop_pct(dashboard_root())
    except (ImportError, TypeError, ValueError):
        return None


def defer_signal_record(
    queue_dir: Path,
    file_id: str,
    signal: dict[str, Any],
    *,
    reason: str = 'MARKET_CLOSED',
    now: datetime | None = None,
    stop_pct: float | None = None,
) -> dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    out_dir = deferred_dir(queue_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    kind = 'close' if is_close_signal(signal) else 'entry'
    record: dict[str, Any] = {
        'signal': signal,
        'file_id': file_id,
        'provider': signal.get('provider'),
        'deferred_at': now.astimezone(timezone.utc).isoformat(),
        'defer_reason': reason,
        'kind': kind,
        'outcome': 'pending',
    }
    if kind == 'entry' and not _structural_levels_source(signal):
        if _timesfm_family_provider(str(signal.get('provider') or '')):
            pct = stop_pct if stop_pct is not None else _timesfm_stop_pct_from_dashboard()
            if pct is not None:
                record['stop_pct'] = float(pct)
    path = out_dir / f'{file_id}.json'
    path.write_text(json.dumps(record, indent=2), encoding='utf-8')
    _append_journal(
        queue_dir,
        {
            'at': now.isoformat(),
            'file_id': file_id,
            'event': 'DEFERRED_UNTIL_OPEN',
            'defer_reason': reason,
            'kind': kind,
            'symbol': signal.get('symbol'),
            'side': signal.get('side'),
        },
    )
    return {
        'status': 'DEFERRED_UNTIL_OPEN',
        'defer_reason': reason,
        'orders_sent': 0,
        'kind': kind,
    }


def _fresh_price_us(
    symbol: str,
    *,
    price_fn: Callable[[str], tuple[float | None, str | None]] | None = None,
) -> tuple[float | None, str | None]:
    if price_fn is not None:
        return price_fn(symbol.upper())
    from v4_equity_feed import latest_market_price  # noqa: PLC0415

    return latest_market_price(symbol.upper())


def entry_still_valid(signal: dict[str, Any], fresh: float) -> str | None:
    side = str(signal.get('side') or 'buy').lower()
    try:
        stop = float(amount(signal['stop']))
        target = float(amount(signal['target']))
    except (KeyError, TypeError, ValueError):
        return 'PRICE_UNAVAILABLE'
    if side == 'sell':
        if fresh >= stop:
            return 'STOP_BREACHED'
        if fresh <= target:
            return 'TARGET_ALREADY_HIT'
        if not (target < fresh < stop):
            return 'PRICE_UNAVAILABLE'
        return None
    if fresh <= stop:
        return 'STOP_BREACHED'
    if fresh >= target:
        return 'TARGET_ALREADY_HIT'
    if not (stop < fresh < target):
        return 'PRICE_UNAVAILABLE'
    return None


def _resize_qty(
    signal: dict[str, Any],
    fx: Decimal,
    fresh: float,
) -> tuple[int | None, str | None]:
    side = str(signal.get('side') or 'buy').lower()
    plan = {
        'symbol': signal['symbol'],
        'side': side,
        'entry': fresh,
        'stop': float(amount(signal['stop'])),
        'target': float(amount(signal['target'])),
    }
    if side == 'sell':
        from short_size import size_short_trade  # noqa: PLC0415

        return size_short_trade(plan, fx)
    from original import load_original  # noqa: PLC0415

    orig = load_original()
    try:
        from operation_params import dashboard_root, trade_caps_usd  # noqa: PLC0415

        risk_usd, notional_usd, _meta = trade_caps_usd(dashboard_root(), fx, env=os.environ)
    except Exception:
        risk_usd = float(Decimal('50') / fx)
        notional_usd = float(Decimal('5000') / fx)
    cfg = {
        'budget': notional_usd,
        'max_loss_per_trade_usd': risk_usd,
        'cash_buffer_pct': 0,
        'max_position_pct': 100,
        'paper': True,
    }
    sized = orig.budget.size_trade({**plan, 'side': 'buy'}, cfg)
    if sized is None or (isinstance(sized, dict) and sized.get('refusal')):
        return None, 'NO_SIZE'
    bracket = orig.budget.bracket_order(sized)
    if bracket is None:
        return None, 'NO_SIZE'
    qty = sized.get('qty') if isinstance(sized, dict) else None
    if qty is None:
        return None, 'NO_SIZE'
    return int(qty), None


def _close_position_ok(signal: dict[str, Any], positions: list[dict[str, Any]] | None) -> bool:
    if not isinstance(positions, list):
        return False
    sym = str(signal.get('symbol') or '').upper()
    side = str(signal.get('side') or '').lower()
    want = 'long' if side == 'sell' else 'short'
    for row in positions:
        if str(row.get('symbol', '')).upper() != sym:
            continue
        if str(row.get('side', 'long')).lower() == want:
            return True
    return False


def _reissue_body(
    signal: dict[str, Any],
    *,
    fresh: float | None,
    qty: int | None,
    now: datetime,
    stop: float | None = None,
    target: float | None = None,
) -> dict[str, Any]:
    out = {k: v for k, v in signal.items() if k != 'provider_signature'}
    stamp = int(now.timestamp())
    base_id = str(signal.get('signal_id') or 'sig')
    out['signal_id'] = f'{base_id}-r{stamp}'[:100]
    out['sent_at_utc'] = now.astimezone(timezone.utc).isoformat()
    out['ttl_seconds'] = int(signal.get('ttl_seconds') or 30)
    if fresh is not None:
        out['entry'] = str(round(fresh, 4))
    if stop is not None:
        out['stop'] = str(round(stop, 4))
    if target is not None:
        out['target'] = str(round(target, 4))
    if qty is not None:
        out['quantity'] = int(qty)
    return out


def _release_rr_below_min(fresh: float, signal: dict[str, Any], fx: Decimal) -> bool:
    from gate_b_risk import min_reward_risk_default, reward_risk_ratio_cents  # noqa: PLC0415

    try:
        stop = float(amount(signal['stop']))
        target = float(amount(signal['target']))
    except (KeyError, TypeError, ValueError):
        return True
    min_rr = min_reward_risk_default(fx)
    return reward_risk_ratio_cents(fresh, stop, target) + 1e-9 < min_rr


def _timesfm_levels_at_entry(
    fresh: float,
    stop_pct: float,
    signal: dict[str, Any],
) -> tuple[float, float] | None:
    from timesfm_scan import ticket_levels_for_side  # noqa: PLC0415

    side = str(signal.get('side') or 'buy').lower()
    try:
        stop, target, _rr = ticket_levels_for_side(fresh, stop_pct, side)
    except Exception:
        return None
    return stop, target


def _discard_record(
    queue_dir: Path,
    record: dict[str, Any],
    path: Path,
    *,
    reason: str,
    now: datetime,
) -> None:
    out_dir = discarded_dir(queue_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        **record,
        'outcome': 'discarded',
        'discard_reason': reason,
        'discarded_at': now.isoformat(),
    }
    dest = out_dir / path.name
    dest.write_text(json.dumps(payload, indent=2), encoding='utf-8')
    try:
        path.unlink()
    except OSError:
        pass
    _append_journal(
        queue_dir,
        {
            'at': now.isoformat(),
            'file_id': record.get('file_id'),
            'event': 'DEFERRED_DISCARDED',
            'reason': reason,
            'symbol': (record.get('signal') or {}).get('symbol'),
        },
    )


def _enqueue_reissued(
    queue_dir: Path,
    body: dict[str, Any],
    secret: str,
    *,
    pending_dir: Path | None = None,
) -> Path:
    from c2_demo_ingest import enqueue_pending, pending_path_for_signal  # noqa: PLC0415
    from signal_copy import sign  # noqa: PLC0415

    body = dict(body)
    if not body.get('provider_signature'):
        body['provider_signature'] = sign(body, secret)
    target = pending_dir or queue_dir
    return enqueue_pending(body, target)


def release_deferred_when_open(
    queue_dir: Path,
    *,
    env: dict[str, str] | None = None,
    now: datetime | None = None,
    clock_get: Callable[..., Any] | None = None,
    price_fn: Callable[[str], tuple[float | None, str | None]] | None = None,
    positions_get: Callable[..., list[dict[str, Any]] | None] | None = None,
) -> list[dict[str, Any]]:
    env = env or dict(os.environ)
    now = now or datetime.now(timezone.utc)
    if not is_us_market_open(now, env, clock_get=clock_get):
        return []
    secret = env.get('SIGNAL_COPY_SECRET', '')
    if len(secret) < 24:
        return []
    from signal_copy import validate  # noqa: PLC0415

    try:
        fx = validate_env(env)
    except ValueError:
        return []
    outcomes: list[dict[str, Any]] = []
    defer_path = deferred_dir(queue_dir)
    if not defer_path.is_dir():
        return outcomes
    positions: list[dict[str, Any]] | None
    if positions_get is None:
        try:
            from gate_b_risk import broker_open_positions  # noqa: PLC0415

            positions = broker_open_positions(get_json, env)
        except Exception:
            positions = None
    else:
        try:
            positions = positions_get(env)
        except Exception:
            positions = None
    for path in sorted(defer_path.glob('*.json')):
        outcome = _release_one_deferred(
            queue_dir,
            path,
            env=env,
            now=now,
            secret=secret,
            fx=fx,
            validate_fn=validate,
            price_fn=price_fn,
            positions=positions,
        )
        if outcome:
            outcomes.append(outcome)
    return outcomes


def _release_one_deferred(
    queue_dir: Path,
    path: Path,
    *,
    env: dict[str, str],
    now: datetime,
    secret: str,
    fx: Decimal,
    validate_fn: Callable[..., list[str]],
    price_fn: Callable[[str], tuple[float | None, str | None]] | None,
    positions: list[dict[str, Any]] | None,
) -> dict[str, Any] | None:
    try:
        record = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    if not isinstance(record, dict):
        return None
    signal = record.get('signal')
    if not isinstance(signal, dict):
        return None
    kind = str(record.get('kind') or ('close' if is_close_signal(signal) else 'entry'))
    sym = str(signal.get('symbol') or '')
    if normalize_us_symbol(sym) is None:
        _discard_record(queue_dir, record, path, reason='INVALID_SYMBOL', now=now)
        return {'file_id': record.get('file_id'), 'status': 'discarded', 'reason': 'INVALID_SYMBOL'}
    if kind == 'close':
        return _release_close_deferred(
            queue_dir, path, record, signal, env=env, now=now, secret=secret,
            validate_fn=validate_fn, positions=positions,
        )
    fresh, price_err = _fresh_price_us(sym, price_fn=price_fn)
    if fresh is None:
        _discard_record(queue_dir, record, path, reason=price_err or 'PRICE_UNAVAILABLE', now=now)
        return {'file_id': record.get('file_id'), 'status': 'discarded', 'reason': price_err}
    release_stop: float | None = None
    release_target: float | None = None
    sizing_signal = signal
    provider = str(signal.get('provider') or '')
    if _structural_levels_source(signal):
        try:
            release_stop = float(amount(signal['stop']))
            release_target = float(amount(signal['target']))
        except (KeyError, TypeError, ValueError):
            _discard_record(queue_dir, record, path, reason='PRICE_UNAVAILABLE', now=now)
            return {'file_id': record.get('file_id'), 'status': 'discarded', 'reason': 'PRICE_UNAVAILABLE'}
        sizing_signal = {
            **signal,
            'entry': str(round(fresh, 4)),
            'stop': str(round(release_stop, 4)),
            'target': str(round(release_target, 4)),
        }
    elif _timesfm_family_provider(provider):
        if str(signal.get('levels_source') or '') == 'timesfm_manual':
            _discard_record(queue_dir, record, path, reason='STRUCTURE_PARAMS_UNSET', now=now)
            return {
                'file_id': record.get('file_id'),
                'status': 'discarded',
                'reason': 'STRUCTURE_PARAMS_UNSET',
            }
        else:
            _discard_record(queue_dir, record, path, reason='STRUCTURE_PARAMS_UNSET', now=now)
            return {'file_id': record.get('file_id'), 'status': 'discarded', 'reason': 'STRUCTURE_PARAMS_UNSET'}
    elif _signal_has_exit_prices(signal):
        try:
            release_stop = float(amount(signal['stop']))
            release_target = float(amount(signal['target']))
        except (KeyError, TypeError, ValueError):
            _discard_record(queue_dir, record, path, reason='PRICE_UNAVAILABLE', now=now)
            return {'file_id': record.get('file_id'), 'status': 'discarded', 'reason': 'PRICE_UNAVAILABLE'}
        sizing_signal = {
            **signal,
            'entry': str(round(fresh, 4)),
            'stop': str(round(release_stop, 4)),
            'target': str(round(release_target, 4)),
        }
    if not _timesfm_family_provider(provider) and _release_rr_below_min(
        fresh,
        sizing_signal,
        fx,
    ):
        _discard_record(queue_dir, record, path, reason='RR_BELOW_MIN', now=now)
        return {'file_id': record.get('file_id'), 'status': 'discarded', 'reason': 'RR_BELOW_MIN'}
    geom_err = entry_still_valid(sizing_signal, fresh)
    if geom_err:
        _discard_record(queue_dir, record, path, reason=geom_err, now=now)
        return {'file_id': record.get('file_id'), 'status': 'discarded', 'reason': geom_err}
    qty, err = _resize_qty(sizing_signal, fx, fresh)
    if qty is None:
        _discard_record(queue_dir, record, path, reason=err or 'NO_SIZE', now=now)
        return {'file_id': record.get('file_id'), 'status': 'discarded', 'reason': err}
    body = _reissue_body(
        signal,
        fresh=fresh,
        qty=int(qty),
        now=now,
        stop=release_stop,
        target=release_target,
    )
    from signal_copy import sign  # noqa: PLC0415

    body['provider_signature'] = sign(body, secret)
    errs = validate_fn(body, secret, fx, now=now)
    if errs:
        _discard_record(queue_dir, record, path, reason=errs[0], now=now)
        return {'file_id': record.get('file_id'), 'status': 'discarded', 'reason': errs[0]}
    _enqueue_reissued(queue_dir, body, secret)
    try:
        path.unlink()
    except OSError:
        pass
    _append_journal(
        queue_dir,
        {
            'at': now.isoformat(),
            'file_id': record.get('file_id'),
            'event': 'DEFERRED_RELEASED',
            'new_signal_id': body.get('signal_id'),
            'symbol': sym,
        },
    )
    return {'file_id': record.get('file_id'), 'status': 'released', 'signal_id': body.get('signal_id')}


def _release_close_deferred(
    queue_dir: Path,
    path: Path,
    record: dict[str, Any],
    signal: dict[str, Any],
    *,
    env: dict[str, str],
    now: datetime,
    secret: str,
    validate_fn: Callable[..., list[str]],
    positions: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    sym = str(signal.get('symbol') or '')
    if not _close_position_ok(signal, positions):
        _discard_record(queue_dir, record, path, reason='NO_POSITION_TO_CLOSE', now=now)
        return {'file_id': record.get('file_id'), 'status': 'discarded', 'reason': 'NO_POSITION_TO_CLOSE'}
    fx = validate_env(env)
    body = _reissue_body(signal, fresh=None, qty=signal.get('quantity'), now=now)
    from signal_copy import sign  # noqa: PLC0415

    body['provider_signature'] = sign(body, secret)
    errs = validate_fn(body, secret, fx, now=now)
    if errs:
        _discard_record(queue_dir, record, path, reason=errs[0], now=now)
        return {'file_id': record.get('file_id'), 'status': 'discarded', 'reason': errs[0]}
    _enqueue_reissued(queue_dir, body, secret)
    try:
        path.unlink()
    except OSError:
        pass
    _append_journal(
        queue_dir,
        {
            'at': now.isoformat(),
            'file_id': record.get('file_id'),
            'event': 'DEFERRED_CLOSE_RELEASED',
            'new_signal_id': body.get('signal_id'),
            'symbol': sym,
        },
    )
    return {'file_id': record.get('file_id'), 'status': 'released', 'signal_id': body.get('signal_id')}