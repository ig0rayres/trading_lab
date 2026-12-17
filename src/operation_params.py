"""Central operation parameters (stop %, target R, min R:R, risk %) for all signal sources."""
from __future__ import annotations

import json
import math
import os
import time
from decimal import Decimal
from pathlib import Path
from typing import Any

_EQUITY_CACHE: dict[str, tuple[float, Decimal | None, str | None]] = {}
_EQUITY_CACHE_TTL_SEC = 30.0
_order_risk_scope: str | None = None

_SETTINGS_NAME = 'operation_settings.json'
_DEFAULT_RISK_BRL = Decimal('50')
_DEFAULT_NOTIONAL_BRL = Decimal('5000')
RISK_PCT_MAX = 3.0

DEFAULT_SETTINGS: dict[str, Any] = {
    'stop_pct': None,
    'target_r': 2.0,
    'min_reward_risk': 2.0,
    'risk_pct': None,
    'structure_detector': None,
    'structure_pivot_bars': None,
    'structure_zigzag_m': None,
    'structure_atr_k': None,
    'structure_queue_enabled': False,
    'tb_pe_max': None,
    'tb_pb_max': None,
    'tb_dy_min': None,
    'tb_roe_min': None,
    'tb_net_debt_ebitda_max': None,
    'tb_net_debt_equity_max': None,
    'tb_dcf_discount_rate': None,
    'tb_dcf_growth': None,
    'tb_dcf_margin_of_safety': None,
    'tb_history_window': None,
    'tb_history_min_points': None,
    'tb_history_stat': None,
    'tb_history_discount': None,
}
STRUCTURE_DETECTORS: tuple[str, ...] = ('fractal', 'zigzag')
TB_HISTORY_STATS: tuple[str, ...] = ('mean', 'median')
_KNOWN_KEYS = frozenset(DEFAULT_SETTINGS)


def _intel_dir(root: Path) -> Path:
    return Path(root) / 'intelligence'


def _settings_path(root: Path) -> Path:
    return _intel_dir(root) / _SETTINGS_NAME


def _maybe_copy_timesfm_stop(
    root: Path,
    out: dict[str, Any],
    *,
    persist: bool = True,
) -> dict[str, Any]:
    if out.get('stop_pct') is not None:
        return out
    try:
        from timesfm_scan import load_settings as load_tf  # noqa: PLC0415

        raw = load_tf(root).get('stop_pct')
        if raw is None:
            return out
        stop = float(raw)
    except (ImportError, TypeError, ValueError):
        return out
    if stop <= 0 or stop >= 100:
        return out
    out = dict(out)
    out['stop_pct'] = stop
    if not persist:
        return out
    path = _settings_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {k: out[k] for k in DEFAULT_SETTINGS}
    path.write_text(json.dumps(payload, indent=2), encoding='utf-8')
    return out


def _sanitize_loaded_settings(merged: dict[str, Any]) -> dict[str, Any]:
    def _risk_pct() -> float | None:
        val = merged.get('risk_pct')
        try:
            return _validate_risk_pct(val)
        except ValueError as exc:
            if str(exc) == 'RISK_PCT_ABOVE_MAX':
                return float(val)  # type: ignore[arg-type]
            return None

    def _field(key: str, validator) -> Any:
        try:
            return validator(merged.get(key))
        except ValueError:
            return DEFAULT_SETTINGS[key]

    return {
        'stop_pct': _field('stop_pct', _validate_stop_pct),
        'target_r': _field(
            'target_r',
            lambda v: _validate_positive(
                v if v is not None else DEFAULT_SETTINGS['target_r'],
                'target_r',
            ),
        ),
        'min_reward_risk': _field(
            'min_reward_risk',
            lambda v: _validate_positive(
                v if v is not None else DEFAULT_SETTINGS['min_reward_risk'],
                'min_reward_risk',
            ),
        ),
        'risk_pct': _risk_pct(),
        'structure_detector': _field('structure_detector', _validate_structure_detector),
        'structure_pivot_bars': _field('structure_pivot_bars', _validate_structure_pivot),
        'structure_zigzag_m': _field('structure_zigzag_m', _validate_structure_zigzag_m),
        'structure_atr_k': _field('structure_atr_k', _validate_structure_atr_k),
        'structure_queue_enabled': _field(
            'structure_queue_enabled',
            lambda v: _validate_structure_queue(
                v if v is not None else DEFAULT_SETTINGS['structure_queue_enabled'],
            ),
        ),
        **_tb_sanitized_fields(merged),
    }


def load_settings(root: Path, *, persist_timesfm_copy: bool = True) -> dict[str, Any]:
    root = Path(root)
    out = dict(DEFAULT_SETTINGS)
    path = _settings_path(root)
    if path.is_file():
        try:
            raw = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError, TypeError):
            return out
        if isinstance(raw, dict):
            for key, val in raw.items():
                if key in _KNOWN_KEYS:
                    out[key] = val
            return _sanitize_loaded_settings(out)
        return out
    return _maybe_copy_timesfm_stop(root, out, persist=persist_timesfm_copy)


def _reject_non_number(val: Any, code: str) -> float:
    if val is None:
        raise ValueError(code)
    if isinstance(val, bool):
        raise ValueError(code)
    try:
        num = float(val)
    except (TypeError, ValueError):
        raise ValueError(code) from None
    if math.isnan(num) or math.isinf(num):
        raise ValueError(code)
    return num


def _validate_stop_pct(val: Any) -> float | None:
    if val is None:
        return None
    num = _reject_non_number(val, 'INVALID_STOP_PCT')
    if num <= 0 or num >= 100:
        raise ValueError('INVALID_STOP_PCT')
    return num


def _validate_positive(val: Any, field: str) -> float:
    code = f'INVALID_{field.upper()}'
    num = _reject_non_number(val, code)
    if num <= 0:
        raise ValueError(code)
    return num


def _validate_risk_pct(val: Any) -> float | None:
    if val is None:
        return None
    num = _validate_positive(val, 'risk_pct')
    if num > RISK_PCT_MAX:
        raise ValueError('RISK_PCT_ABOVE_MAX')
    return num


def _validate_structure_pivot(val: Any) -> int | None:
    if val is None:
        return None
    if isinstance(val, bool):
        raise ValueError('INVALID_STRUCTURE_PIVOT_BARS')
    try:
        num = int(val)
    except (TypeError, ValueError, OverflowError):
        raise ValueError('INVALID_STRUCTURE_PIVOT_BARS') from None
    if num <= 0:
        raise ValueError('INVALID_STRUCTURE_PIVOT_BARS')
    return num


def _validate_structure_atr_k(val: Any) -> float | None:
    if val is None:
        return None
    return _validate_positive(val, 'structure_atr_k')


def _validate_structure_detector(val: Any) -> str | None:
    if val is None:
        return None
    if val not in STRUCTURE_DETECTORS:
        raise ValueError('INVALID_STRUCTURE_DETECTOR')
    return val


def _validate_structure_zigzag_m(val: Any) -> float | None:
    if val is None:
        return None
    return _validate_positive(val, 'structure_zigzag_m')


def _validate_structure_queue(val: Any) -> bool:
    if not isinstance(val, bool):
        raise ValueError('INVALID_STRUCTURE_QUEUE_ENABLED')
    return val


def _validate_tb_finite(val: Any, field: str) -> float | None:
    if val is None:
        return None
    return _reject_non_number(val, f'INVALID_{field.upper()}')


def _validate_tb_open_unit_fraction(val: Any, field: str) -> float | None:
    if val is None:
        return None
    code = f'INVALID_{field.upper()}'
    num = _reject_non_number(val, code)
    if num < 0 or num >= 1:
        raise ValueError(code)
    return num


def _validate_tb_history_window(val: Any) -> str | None:
    if val is None:
        return None
    if not isinstance(val, str):
        raise ValueError('INVALID_TB_HISTORY_WINDOW')
    text = val.strip()
    if not text:
        raise ValueError('INVALID_TB_HISTORY_WINDOW')
    return text


def _validate_tb_history_stat(val: Any) -> str | None:
    if val is None:
        return None
    if val not in TB_HISTORY_STATS:
        raise ValueError('INVALID_TB_HISTORY_STAT')
    return val


def _validate_tb_history_min_points(val: Any) -> int | None:
    if val is None:
        return None
    if isinstance(val, bool):
        raise ValueError('INVALID_TB_HISTORY_MIN_POINTS')
    try:
        num = int(val)
    except (TypeError, ValueError, OverflowError):
        raise ValueError('INVALID_TB_HISTORY_MIN_POINTS') from None
    if num < 1:
        raise ValueError('INVALID_TB_HISTORY_MIN_POINTS')
    return num


def _tb_field_specs() -> tuple[tuple[str, Any], ...]:
    finite = lambda name: (lambda v: _validate_tb_finite(v, name))
    unit = lambda name: (lambda v: _validate_tb_open_unit_fraction(v, name))
    return (
      ('tb_pe_max', finite('tb_pe_max')),
      ('tb_pb_max', finite('tb_pb_max')),
      ('tb_dy_min', finite('tb_dy_min')),
      ('tb_roe_min', finite('tb_roe_min')),
      ('tb_net_debt_ebitda_max', finite('tb_net_debt_ebitda_max')),
      ('tb_net_debt_equity_max', finite('tb_net_debt_equity_max')),
      ('tb_dcf_discount_rate', finite('tb_dcf_discount_rate')),
      ('tb_dcf_growth', finite('tb_dcf_growth')),
      ('tb_dcf_margin_of_safety', unit('tb_dcf_margin_of_safety')),
      ('tb_history_window', _validate_tb_history_window),
      ('tb_history_min_points', _validate_tb_history_min_points),
      ('tb_history_stat', _validate_tb_history_stat),
      ('tb_history_discount', unit('tb_history_discount')),
  )


def _tb_sanitized_fields(merged: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, validator in _tb_field_specs():
        try:
            out[key] = validator(merged.get(key))
        except ValueError:
            out[key] = DEFAULT_SETTINGS[key]
    return out


def _tb_saved_fields(merged: dict[str, Any]) -> dict[str, Any]:
    return {key: validator(merged.get(key)) for key, validator in _tb_field_specs()}


def save_settings(root: Path, body: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(body, dict):
        raise ValueError('INVALID_BODY')
    for key in body:
        if key not in _KNOWN_KEYS:
            raise ValueError('UNKNOWN_FIELD')
    current = load_settings(root, persist_timesfm_copy=False)
    merged = dict(current)
    for key, val in body.items():
        merged[key] = val
    saved = {
        'stop_pct': _validate_stop_pct(merged.get('stop_pct')),
        'target_r': _validate_positive(merged.get('target_r', 2.0), 'target_r'),
        'min_reward_risk': _validate_positive(merged.get('min_reward_risk', 2.0), 'min_reward_risk'),
        'risk_pct': _validate_risk_pct(merged.get('risk_pct')),
        'structure_detector': _validate_structure_detector(merged.get('structure_detector')),
        'structure_pivot_bars': _validate_structure_pivot(merged.get('structure_pivot_bars')),
        'structure_zigzag_m': _validate_structure_zigzag_m(merged.get('structure_zigzag_m')),
        'structure_atr_k': _validate_structure_atr_k(merged.get('structure_atr_k')),
        'structure_queue_enabled': _validate_structure_queue(
            merged.get('structure_queue_enabled', False),
        ),
        **_tb_saved_fields(merged),
    }
    path = _settings_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(saved, indent=2), encoding='utf-8')
    return saved


def dashboard_root(env: dict[str, str] | None = None) -> Path:
    env = env or os.environ
    return Path(env.get('DASHBOARD_ROOT', '/app/reports'))


def effective_stop_pct(root: Path) -> float | None:
    raw = load_settings(root).get('stop_pct')
    if raw is not None:
        return float(raw)
    try:
        from timesfm_scan import load_settings as load_tf  # noqa: PLC0415

        legacy = load_tf(root).get('stop_pct')
        return float(legacy) if legacy is not None else None
    except (ImportError, TypeError, ValueError):
        return None


def sign_platform_ticket(body: dict[str, Any], secret: str, root: Path) -> dict[str, Any]:
    from signal_copy import sign  # noqa: PLC0415

    raw = dict(body)
    filled = fill_missing_prices(raw, root)
    if not _has_price(raw.get('target')) and _has_price(filled.get('target')):
        filled['levels_source'] = 'operation_defaults'
    signed = dict(filled)
    signed['provider_signature'] = sign(signed, secret)
    return signed


def begin_order_risk_scope(scope_id: str) -> None:
    global _order_risk_scope
    _order_risk_scope = str(scope_id)


def end_order_risk_scope() -> None:
    global _order_risk_scope
    _order_risk_scope = None


def _equity_cache_key(env: dict[str, str]) -> str:
    scope = _order_risk_scope or 'global'
    fx, _fx_err = _fx_brl_per_usd(env)
    suffix = 'missing' if fx is None else str(fx)
    return f'{scope}:{suffix}'


def _fx_decimal_from_env(env: dict[str, str]) -> tuple[Decimal | None, str | None]:
    raw = env.get('USD_BRL_REFERENCE', '')
    if not str(raw).strip():
        return None, 'FX_MISSING'
    try:
        from paper_audit import amount  # noqa: PLC0415

        fx = Decimal(str(amount(raw)))
    except (ImportError, TypeError, ValueError):
        return None, 'FX_MISSING'
    if fx <= 0 or fx < Decimal('2') or fx > Decimal('12'):
        return None, 'FX_MISSING'
    return fx, None


def _fetch_paper_equity_usd(env: dict[str, str]) -> tuple[float | None, str | None]:
    try:
        from paper_audit import amount, get_json  # noqa: PLC0415

        account = get_json('/v2/account', env)
        equity_usd = float(amount(account.get('equity', '0')))
        if equity_usd <= 0:
            return None, 'ACCOUNT_ERROR'
        return equity_usd, None
    except Exception:
        return None, 'ACCOUNT_ERROR'


_EQUITY_USD_CACHE: dict[str, tuple[float, float | None, str | None]] = {}


def read_paper_equity_usd(
    env: dict[str, str] | None = None,
    *,
    use_cache: bool = True,
) -> tuple[float | None, str | None]:
    env = env or os.environ
    if not use_cache:
        return _fetch_paper_equity_usd(env)
    scope = _order_risk_scope or 'global'
    key = f'{scope}:usd'
    now = time.monotonic()
    cached = _EQUITY_USD_CACHE.get(key)
    if cached is not None and (now - cached[0]) < _EQUITY_CACHE_TTL_SEC:
        return cached[1], cached[2]
    equity, err = _fetch_paper_equity_usd(env)
    _EQUITY_USD_CACHE[key] = (now, equity, err)
    return equity, err


def _fx_brl_per_usd(env: dict[str, str]) -> tuple[Decimal | None, str | None]:
    from paper_audit import resolve_usd_brl  # noqa: PLC0415

    resolved = resolve_usd_brl(env)
    if resolved.get('status') == 'ok' and resolved.get('rate') is not None:
        try:
            return Decimal(str(resolved['rate'])), None
        except (TypeError, ValueError):
            return None, 'FX_MISSING'
    return None, str(resolved.get('status') or 'FX_MISSING')


def _fetch_paper_equity_brl(env: dict[str, str]) -> tuple[Decimal | None, str | None]:
    equity_usd, err = _fetch_paper_equity_usd(env)
    if equity_usd is None:
        return None, err
    fx, fx_err = _fx_brl_per_usd(env)
    if fx is None:
        return None, fx_err or 'FX_MISSING'
    return Decimal(str(equity_usd)) * fx, None


def _control_flags_for_limits(
    conn_factory: Any | None = None,
) -> dict[str, Any]:
    from risk_control_flags import fetch_control_flags  # noqa: PLC0415

    return fetch_control_flags(conn_factory=conn_factory)


def us_paper_limits_for_env(
    env: dict[str, str] | None = None,
    *,
    flags: dict[str, Any] | None = None,
    conn_factory: Any | None = None,
    fx: Decimal | float | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    from risk_control_flags import us_paper_limits  # noqa: PLC0415

    env = env or os.environ
    meta: dict[str, Any] = {}
    if fx is None:
        rate, fx_err = _fx_brl_per_usd(env)
        if rate is None:
            raise ValueError(fx_err or 'FX_MISSING')
    else:
        rate = fx if isinstance(fx, Decimal) else Decimal(str(fx))
        if rate <= 0:
            raise ValueError('FX_MISSING')
    flag_row = flags if flags is not None else _control_flags_for_limits(conn_factory)
    equity_usd, _eq_err = read_paper_equity_usd(env, use_cache=True)
    view = us_paper_limits(flag_row, rate, equity_usd)
    meta['limits_currency'] = view.get('limits_currency')
    meta['us_limits_status'] = view.get('us_limits_status')
    return view, meta


def read_paper_equity_brl(
    env: dict[str, str] | None = None,
    *,
    use_cache: bool = True,
) -> tuple[Decimal | None, str | None]:
    env = env or os.environ
    if not use_cache:
        return _fetch_paper_equity_brl(env)
    key = _equity_cache_key(env)
    now = time.monotonic()
    cached = _EQUITY_CACHE.get(key)
    if cached is not None and (now - cached[0]) < _EQUITY_CACHE_TTL_SEC:
        return cached[1], cached[2]
    equity, err = _fetch_paper_equity_brl(env)
    _EQUITY_CACHE[key] = (now, equity, err)
    return equity, err


def resolve_max_loss_usd(
    root: Path,
    env: dict[str, str] | None = None,
    *,
    flags: dict[str, Any] | None = None,
    conn_factory: Any | None = None,
    fx: Decimal | float | None = None,
) -> tuple[float, dict[str, Any]]:
    del root  # limits come from control_flags, not operation_settings
    env = env or os.environ
    try:
        view, meta = us_paper_limits_for_env(
            env,
            flags=flags,
            conn_factory=conn_factory,
            fx=fx,
        )
    except ValueError as exc:
        if str(exc) == 'FX_MISSING':
            return 0.0, {'notes': ['FX_MISSING'], 'fallback_codes': ['FX_MISSING']}
        if str(exc) == 'LIMITS_CURRENCY_UNCONFIRMED':
            return 0.0, {
                'notes': ['LIMITS_CURRENCY_UNCONFIRMED'],
                'fallback_codes': ['LIMITS_CURRENCY_UNCONFIRMED'],
            }
        raise
    if view.get('limits_currency') != 'USD':
        return 0.0, {
            'notes': ['LIMITS_CURRENCY_UNCONFIRMED'],
            'fallback_codes': ['LIMITS_CURRENCY_UNCONFIRMED'],
        }
    loss = view.get('max_loss_per_trade_usd')
    if loss is None:
        return 0.0, {
            'notes': ['LIMITS_CURRENCY_UNCONFIRMED'],
            'fallback_codes': ['LIMITS_CURRENCY_UNCONFIRMED'],
        }
    return float(loss), meta


def resolve_notional_cap_usd(
    root: Path,
    env: dict[str, str] | None = None,
    fx: Decimal | float | None = None,
    *,
    flags: dict[str, Any] | None = None,
    conn_factory: Any | None = None,
) -> float:
    del root
    from risk_control_flags import us_paper_limits  # noqa: PLC0415

    env = env or os.environ
    if fx is not None:
        fx_dec = Decimal(str(fx))
        if fx_dec <= 0:
            return 0.0
    else:
        fx_dec, _fx_err = _fx_brl_per_usd(env)
        if fx_dec is None:
            return 0.0
    flag_row = flags if flags is not None else _control_flags_for_limits(conn_factory)
    equity_usd, _eq_err = read_paper_equity_usd(env, use_cache=True)
    view = us_paper_limits(flag_row, fx_dec, equity_usd)
    if view.get('limits_currency') != 'USD':
        return 0.0
    cap = view.get('capital_usd')
    if cap is None:
        return 0.0
    return float(cap)


def trade_caps_usd(
    root: Path,
    fx: Decimal | float,
    env: dict[str, str] | None = None,
) -> tuple[float, float, dict[str, Any]]:
    env = env or os.environ
    meta: dict[str, Any] = {}
    risk_usd, risk_meta = resolve_max_loss_usd(root, env=env, fx=fx)
    meta.update(risk_meta)
    notional_usd = resolve_notional_cap_usd(root, env=env, fx=fx)
    return risk_usd, notional_usd, meta


def trade_caps_decimal(
    root: Path,
    fx: Decimal | float,
    env: dict[str, str] | None = None,
) -> tuple[Decimal, Decimal, dict[str, Any]]:
    risk_usd, notional_usd, meta = trade_caps_usd(root, fx, env=env)
    return Decimal(str(risk_usd)), Decimal(str(notional_usd)), meta


def _skip_fill(signal: dict[str, Any]) -> bool:
    sid = str(signal.get('signal_id') or '')
    return sid.startswith('c2-close-')


def _has_price(val: Any) -> bool:
    if val is None:
        return False
    text = str(val).strip()
    return bool(text)


def _long_fill(
    signal: dict[str, Any],
    settings: dict[str, Any],
    load: Any,
) -> dict[str, Any]:
    orig = load()
    entry = float(signal['entry'])
    target_r = float(settings.get('target_r') or 2.0)
    out = dict(signal)
    if not _has_price(out.get('stop')):
        stop_pct = settings.get('stop_pct')
        if stop_pct is None:
            return out
        from timesfm_scan import format_stop_pct  # noqa: PLC0415

        token = 'pct:' + format_stop_pct(float(stop_pct))
        sr, sp = orig.exit.parse_stop(token)
        tr, tp = orig.exit.parse_target(f'{target_r:g}R')
        plan = orig.exit.compute(entry, sr, sp, tr, tp)
        out['stop'] = str(plan['stop'])
        if not _has_price(out.get('target')):
            out['target'] = str(plan['target'])
        return out
    if not _has_price(out.get('target')):
        stop = float(out['stop'])
        sr, sp = orig.exit.parse_stop('price:' + str(stop))
        tr, tp = orig.exit.parse_target(f'{target_r:g}R')
        plan = orig.exit.compute(entry, sr, sp, tr, tp)
        out['target'] = str(plan['target'])
    return out


def _short_target_from_stop(entry: float, stop: float, target_r: float) -> str:
    from short_size import cent_reward_risk  # noqa: PLC0415
    from short_size import _floor_cent  # noqa: PLC0415

    risk = stop - entry
    if risk <= 0:
        raise ValueError('INVALID_SHORT_PLAN')
    target = _floor_cent(entry - target_r * risk)
    while cent_reward_risk(entry, stop, target) + 1e-9 < target_r:
        target = _floor_cent(target - 0.01)
        if target <= 0:
            raise ValueError('INVALID_SHORT_PLAN')
    return str(target)


def _short_fill(signal: dict[str, Any], settings: dict[str, Any]) -> dict[str, Any]:
    from short_size import short_exit_levels  # noqa: PLC0415

    entry = float(signal['entry'])
    target_r = float(settings.get('target_r') or 2.0)
    min_rr = float(settings.get('min_reward_risk') or 2.0)
    out = dict(signal)
    if not _has_price(out.get('stop')):
        stop_pct = settings.get('stop_pct')
        if stop_pct is None:
            return out
        stop, target, _rr = short_exit_levels(entry, float(stop_pct), target_r=target_r, min_rr=min_rr)
        out['stop'] = str(stop)
        if not _has_price(out.get('target')):
            out['target'] = str(target)
        return out
    if not _has_price(out.get('target')):
        stop = float(out['stop'])
        out['target'] = _short_target_from_stop(entry, stop, target_r)
    return out


def fill_missing_prices(signal: dict[str, Any], root: Path) -> dict[str, Any]:
    if _skip_fill(signal):
        return dict(signal)
    if not _has_price(signal.get('entry')):
        return dict(signal)
    settings = load_settings(root)
    side = str(signal.get('side') or 'buy').lower()
    if side == 'sell':
        return _short_fill(dict(signal), settings)
    from original import load_original  # noqa: PLC0415

    return _long_fill(dict(signal), settings, load_original)