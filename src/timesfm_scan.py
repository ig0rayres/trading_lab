"""TimesFM universe scan, panel settings, annotation, and optional signal enqueue."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable

from timesfm_context import env_checkpoint, env_horizon, forecast_many
from timesfm_series import closes_for

_SETTINGS_NAME = 'timesfm_settings.json'
_FORECASTS_NAME = 'timesfm_forecasts_latest.json'
_ENQUEUE_NAME = 'timesfm_enqueue_latest.json'
_DEDUPE_NAME = 'timesfm_enqueue_dedupe.json'
_DEFAULT_QUEUE = Path(os.environ.get('TV_QUEUE_DIR', '/app/reports/webhooks/pending'))

DEFAULT_SETTINGS: dict[str, Any] = {
    'signal_source_on': False,
    'min_expected_move_pct': None,
    'max_band_pct': None,
    'max_symbols': None,
    'stop_pct': None,
    'min_criteria': None,
    'criteria_mode': 'contagem',
    'momentum_vote_on': False,
}
_KNOWN_SETTINGS = frozenset(DEFAULT_SETTINGS)


def _intel_dir(root: Path) -> Path:
    return Path(root) / 'intelligence'


def _settings_path(root: Path) -> Path:
    return _intel_dir(root) / _SETTINGS_NAME


def _forecasts_path(root: Path) -> Path:
    return _intel_dir(root) / _FORECASTS_NAME


def _enqueue_path(root: Path) -> Path:
    return _intel_dir(root) / _ENQUEUE_NAME


def _dedupe_path(root: Path) -> Path:
    return _intel_dir(root) / _DEDUPE_NAME


def load_settings(root: Path) -> dict[str, Any]:
    out = dict(DEFAULT_SETTINGS)
    path = _settings_path(root)
    if not path.is_file():
        return out
    try:
        raw = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return out
    if isinstance(raw, dict):
        for key, val in raw.items():
            if key in _KNOWN_SETTINGS:
                out[key] = val
    if out.get('criteria_mode') is None:
        out['criteria_mode'] = 'contagem'
    if out.get('momentum_vote_on') is None:
        out['momentum_vote_on'] = False
    return out


def _validate_bool(val: Any, field: str) -> bool:
    if not isinstance(val, bool):
        raise ValueError(f'INVALID_{field.upper()}')
    return val


def _validate_optional_float(val: Any, field: str) -> float | None:
    if val is None:
        return None
    try:
        num = float(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f'INVALID_{field.upper()}') from exc
    if num <= 0:
        raise ValueError(f'INVALID_{field.upper()}')
    return num


def _validate_stop_pct(val: Any) -> float | None:
    out = _validate_optional_float(val, 'stop_pct')
    if out is not None and out >= 100:
        raise ValueError('INVALID_STOP_PCT')
    return out


def format_stop_pct(val: float) -> str:
    normalized = Decimal(str(val)).normalize()
    text = format(normalized, 'f')
    if '.' in text:
        text = text.rstrip('0').rstrip('.')
    return text


def _operation_target_r() -> float:
    try:
        root = Path(os.environ.get('DASHBOARD_ROOT', '/app/reports'))
        from operation_params import load_settings  # noqa: PLC0415

        return float(load_settings(root).get('target_r') or 2.0)
    except Exception:
        return 2.0


def _long_ticket_levels(
    entry: float,
    stop_pct: float,
    *,
    load: Callable[..., Any] | None = None,
    target_r: float | None = None,
) -> tuple[float, float, float]:
    if load is None:
        from original import load_original as load  # noqa: PLC0415
    orig = load()
    multiple = target_r if target_r is not None else _operation_target_r()
    pct_token = 'pct:' + format_stop_pct(stop_pct)
    sr, sp = orig.exit.parse_stop(pct_token)
    tr, tp = orig.exit.parse_target(f'{multiple:g}R')
    plan = orig.exit.compute(float(entry), sr, sp, tr, tp)
    return float(plan['stop']), float(plan['target']), float(plan['reward_risk'])


def ticket_levels_for_side(
    entry: float,
    stop_pct: float,
    side: str,
    *,
    load: Callable[..., Any] | None = None,
) -> tuple[float, float, float]:
    side = str(side or 'buy').lower()
    if side == 'sell':
        from short_size import short_exit_levels  # noqa: PLC0415

        return short_exit_levels(entry, stop_pct, target_r=_operation_target_r())
    return _long_ticket_levels(entry, stop_pct, load=load)


def _validate_optional_max_symbols(val: Any) -> int | None:
    if val is None:
        return None
    try:
        num = int(val)
    except (TypeError, ValueError) as exc:
        raise ValueError('INVALID_MAX_SYMBOLS') from exc
    if num < 1:
        raise ValueError('INVALID_MAX_SYMBOLS')
    return num


def _validate_criteria_mode(val: Any) -> str:
    mode = str(val or 'contagem').strip().lower()
    if mode not in ('contagem', 'percentual'):
        raise ValueError('INVALID_CRITERIA_MODE')
    return mode


def _validate_min_criteria(val: Any, mode: str) -> int | None:
    if val is None or val == '':
        return None
    try:
        num = int(val)
    except (TypeError, ValueError) as exc:
        raise ValueError('INVALID_MIN_CRITERIA') from exc
    if mode == 'percentual':
        if num < 1 or num > 100:
            raise ValueError('INVALID_MIN_CRITERIA')
    elif num < 1 or num > 5:
        raise ValueError('INVALID_MIN_CRITERIA')
    return num


def save_settings(root: Path, body: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(body, dict):
        raise ValueError('INVALID_BODY')
    for key in body:
        if key not in _KNOWN_SETTINGS:
            raise ValueError('UNKNOWN_FIELD')
    current = load_settings(root)
    merged = dict(current)
    for key, val in body.items():
        merged[key] = val
    mode = _validate_criteria_mode(merged.get('criteria_mode'))
    saved = {
        'signal_source_on': _validate_bool(
            merged.get('signal_source_on', DEFAULT_SETTINGS['signal_source_on']),
            'signal_source_on',
        ),
        'min_expected_move_pct': _validate_optional_float(
            merged.get('min_expected_move_pct'),
            'min_expected_move_pct',
        ),
        'max_band_pct': _validate_optional_float(merged.get('max_band_pct'), 'max_band_pct'),
        'max_symbols': _validate_optional_max_symbols(merged.get('max_symbols')),
        'stop_pct': _validate_stop_pct(merged.get('stop_pct')),
        'min_criteria': _validate_min_criteria(merged.get('min_criteria'), mode),
        'criteria_mode': mode,
        'momentum_vote_on': _validate_bool(
            merged.get('momentum_vote_on', False),
            'momentum_vote_on',
        ),
    }
    path = _settings_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(saved, indent=2), encoding='utf-8')
    return saved


def _load_universe_config(repo_config: Path) -> list[dict[str, str]]:
    if not repo_config.is_file():
        return []
    try:
        raw = json.loads(repo_config.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return []
    if not isinstance(raw, list):
        return []
    out: list[dict[str, str]] = []
    for row in raw:
        if not isinstance(row, dict):
            continue
        sym = str(row.get('symbol') or '').strip().upper()
        mkt = str(row.get('market') or '').strip().upper()
        if sym and mkt:
            out.append({'symbol': sym, 'market': mkt})
    return out


def _journal_symbols(root: Path, limit: int = 50) -> list[dict[str, str]]:
    proc = Path(root) / 'webhooks' / 'processed'
    if not proc.is_dir():
        return []
    files = sorted(proc.glob('*.json'), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]
    out: list[dict[str, str]] = []
    for path in files:
        try:
            obj = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError, TypeError):
            continue
        if not isinstance(obj, dict):
            continue
        sym = str(obj.get('symbol') or '').strip().upper()
        if not sym:
            continue
        mkt = str(obj.get('market') or 'US_EQUITY').strip().upper()
        out.append({'symbol': sym, 'market': mkt})
    return out


def _dedupe_entries(entries: list[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[tuple[str, str]] = set()
    out: list[dict[str, str]] = []
    for row in entries:
        key = (row['market'], row['symbol'])
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out


def _non_us_config_rows(cfg: Path) -> list[dict[str, str]]:
    return [row for row in _load_universe_config(cfg) if row.get('market') != 'US_EQUITY']


def universe(
    root: Path,
    repo_config: Path | None = None,
    sp500_config: Path | None = None,
) -> list[dict[str, str]]:
    cfg = repo_config or Path(__file__).resolve().parents[1] / 'config' / 'universe.json'
    from sp500_universe import universe_rows  # noqa: PLC0415

    try:
        sp500 = universe_rows(sp500_config)
    except ValueError:
        sp500 = []
    combined = sp500 + _non_us_config_rows(cfg) + _journal_symbols(root)
    return _dedupe_entries(combined)


def _cap_universe(entries: list[dict[str, str]], max_symbols: int | None) -> list[dict[str, str]]:
    if max_symbols is None:
        return entries
    return entries[: int(max_symbols)]


def _r6(value: float) -> float:
    return round(float(value), 6)


def _forecast_row(
    entry: dict[str, str],
    closes: list[float],
    fc: dict[str, Any],
) -> dict[str, Any]:
    last_close = closes[-1]
    point = fc.get('point') or []
    q10 = fc.get('q10') or []
    q90 = fc.get('q90') or []
    point_end = float(point[-1]) if point else last_close
    stop_ref = min(q10) if q10 else last_close
    q90_max = max(q90) if q90 else last_close
    expected_move_pct = (point_end / last_close - 1.0) * 100.0
    band_pct = (q90_max - stop_ref) / last_close * 100.0
    if point_end > last_close:
        direction = 'up'
    elif point_end < last_close:
        direction = 'down'
    else:
        direction = 'flat'
    return {
        'market': entry['market'],
        'symbol': entry['symbol'],
        'last_close': _r6(last_close),
        'point_end': _r6(point_end),
        'stop_ref': _r6(stop_ref),
        'q90_max': _r6(q90_max),
        'expected_move_pct': _r6(expected_move_pct),
        'band_pct': _r6(band_pct),
        'direction': direction,
    }


def _infer_timeout_sec() -> int:
    try:
        return int(os.environ.get('TIMESFM_INFER_TIMEOUT_SEC', '450'))
    except ValueError:
        return 450


def _forecast_with_timeout(
    forecaster: Callable[..., list[dict[str, Any]] | None],
    series_list: list[list[float]],
    *,
    horizon: int,
    checkpoint: str,
) -> list[dict[str, Any]] | None:
    timeout = _infer_timeout_sec()
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        fut = pool.submit(forecaster, series_list, horizon=horizon, checkpoint=checkpoint)
        try:
            return fut.result(timeout=timeout), None
        except concurrent.futures.TimeoutError:
            return None, 'INFER_TIMEOUT'


def _unavailable_snapshot(*, horizon: int, note: str, model_id: str | None = None) -> dict[str, Any]:
    snap: dict[str, Any] = {
        'as_of': datetime.now(timezone.utc).isoformat(),
        'status': 'UNAVAILABLE',
        'horizon': horizon,
        'forecasts': [],
        'skipped': [],
        'orders_sent': 0,
        'execution_authorized': False,
        'note': note,
    }
    if model_id:
        snap['model_id'] = model_id
    return snap


def scan(
    root: Path,
    *,
    checkpoint: str | None,
    horizon: int,
    forecaster: Callable[..., list[dict[str, Any]] | None] = forecast_many,
    closes_fn: Callable[..., tuple[list[float] | None, str | None]] = closes_for,
    now: datetime | None = None,
) -> dict[str, Any]:
    root = Path(root)
    settings = load_settings(root)
    entries = _cap_universe(universe(root), settings.get('max_symbols'))
    if checkpoint is None:
        snap = _unavailable_snapshot(horizon=horizon, note='TIMESFM_DISABLED')
        _write_forecasts(root, snap)
        return snap
    series_list: list[list[float]] = []
    index_map: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    fetch_state: dict[str, bool] = {'rate_limited': False}
    series_cache: dict[str, tuple[float, list[float]]] = {}
    for entry in entries:
        if fetch_state.get('rate_limited'):
            skipped.append({
                'symbol': entry['symbol'],
                'market': entry['market'],
                'reason': 'YAHOO_RATE_LIMIT',
            })
            continue
        closes, reason = closes_fn(
            entry['market'],
            entry['symbol'],
            fetch_state=fetch_state,
            cache=series_cache,
            cache_ttl_sec=_scan_interval_sec(),
        )
        if closes is None:
            skipped.append({
                'symbol': entry['symbol'],
                'market': entry['market'],
                'reason': reason or 'SERIES_UNAVAILABLE',
            })
            if reason == 'YAHOO_RATE_LIMIT':
                fetch_state['rate_limited'] = True
            continue
        series_list.append(closes)
        index_map.append(entry)
    infer_note: str | None = None
    if series_list:
        paths, infer_note = _forecast_with_timeout(
            forecaster, series_list, horizon=horizon, checkpoint=checkpoint,
        )
    else:
        paths = []
    if paths is None:
        snap = _unavailable_snapshot(
            horizon=horizon,
            note=infer_note or 'RUNTIME_UNAVAILABLE',
            model_id=checkpoint,
        )
        snap['skipped'] = skipped
        _write_forecasts(root, snap)
        return snap
    forecasts: list[dict[str, Any]] = []
    for idx, entry in enumerate(index_map):
        fc = paths[idx] if idx < len(paths) else {}
        forecasts.append(_forecast_row(entry, series_list[idx], fc))
    as_of = (now or datetime.now(timezone.utc)).isoformat()
    snap = {
        'as_of': as_of,
        'status': 'OK',
        'model_id': checkpoint,
        'horizon': horizon,
        'forecasts': forecasts,
        'skipped': skipped,
        'orders_sent': 0,
        'execution_authorized': False,
    }
    _write_forecasts(root, snap)
    return snap


def _write_forecasts(root: Path, snap: dict[str, Any]) -> None:
    path = _forecasts_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(snap, indent=2), encoding='utf-8')


def load_snapshot(root: Path) -> dict[str, Any] | None:
    path = _forecasts_path(root)
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    return payload if isinstance(payload, dict) else None


def candidates(
    snapshot: dict[str, Any],
    settings: dict[str, Any],
    *,
    dashboard_root: Path | None = None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row in snapshot.get('forecasts') or []:
        if not isinstance(row, dict):
            continue
        enriched = dict(row)
        enriched['eligible'] = False
        enriched['reason'] = 'NOT_DIRECTIONAL'
        direction = str(row.get('direction') or 'flat').lower()
        if direction not in ('up', 'down'):
            rows.append(enriched)
            continue
        enriched['intent_side'] = 'sell' if direction == 'down' else 'buy'
        if row.get('market') != 'US_EQUITY':
            enriched['reason'] = 'MARKET_NOT_PAPER'
            rows.append(enriched)
            continue
        min_move = settings.get('min_expected_move_pct')
        max_band = settings.get('max_band_pct')
        if min_move is None or max_band is None:
            enriched['reason'] = 'CRITERIA_NOT_SET'
            rows.append(enriched)
            continue
        exp_move = abs(float(row.get('expected_move_pct', 0)))
        band = float(row.get('band_pct', 0))
        if exp_move < float(min_move):
            enriched['reason'] = 'BELOW_MIN_MOVE'
        elif band > float(max_band):
            enriched['reason'] = 'BAND_TOO_WIDE'
        else:
            from operation_params import dashboard_root as _dash_root  # noqa: PLC0415
            from operation_params import effective_stop_pct  # noqa: PLC0415

            root = dashboard_root if dashboard_root is not None else _dash_root()
            stop_pct = effective_stop_pct(root)
            if stop_pct is None and settings.get('stop_pct') is not None:
                stop_pct = float(settings['stop_pct'])
            if stop_pct is None:
                enriched['reason'] = 'STOP_NOT_SET'
            else:
                _attach_ticket_geometry(enriched, row, float(stop_pct))
        rows.append(enriched)
    return rows


def _attach_ticket_geometry(row_out: dict[str, Any], row: dict[str, Any], stop_pct: float) -> None:
    try:
        entry = float(row['last_close'])
        side = 'sell' if str(row.get('direction') or '').lower() == 'down' else 'buy'
        stop, target, rr = ticket_levels_for_side(entry, stop_pct, side)
        row_out['ticket_entry'] = _r6(entry)
        row_out['ticket_stop'] = _r6(stop)
        row_out['ticket_target'] = _r6(target)
        row_out['reward_risk'] = _r6(rr)
        row_out['eligible'] = True
        row_out['reason'] = 'OK'
    except Exception:
        row_out['reason'] = 'EXIT_COMPUTE_FAILED'


def annotate(signal: dict[str, Any] | None, snapshot: dict[str, Any] | None) -> dict[str, Any]:
    try:
        return _annotate_inner(signal, snapshot)
    except Exception:
        return {'agreement': 'sem_previsao', 'direction': None, 'expected_move_pct': None, 'as_of': None}


def _annotate_inner(signal: dict[str, Any] | None, snapshot: dict[str, Any] | None) -> dict[str, Any]:
    if not signal or not snapshot or snapshot.get('status') != 'OK':
        return {'agreement': 'sem_previsao', 'direction': None, 'expected_move_pct': None, 'as_of': None}
    sym = str(signal.get('symbol') or '').upper()
    if not sym:
        return {'agreement': 'sem_previsao', 'direction': None, 'expected_move_pct': None, 'as_of': None}
    match = None
    for row in snapshot.get('forecasts') or []:
        if isinstance(row, dict) and str(row.get('symbol') or '').upper() == sym:
            match = row
            break
    if not match:
        return {
            'agreement': 'sem_previsao',
            'direction': None,
            'expected_move_pct': None,
            'as_of': snapshot.get('as_of'),
        }
    direction = str(match.get('direction') or 'flat')
    side = str(signal.get('side') or 'buy').lower()
    agreement = _agreement_for_side(side, direction)
    return {
        'agreement': agreement,
        'direction': direction,
        'expected_move_pct': match.get('expected_move_pct'),
        'as_of': snapshot.get('as_of'),
    }


def _agreement_for_side(side: str, direction: str) -> str:
    side = str(side or 'buy').lower()
    if side == 'buy':
        if direction == 'up':
            return 'concorda'
        if direction == 'down':
            return 'discorda'
        return 'neutro'
    if side == 'sell':
        if direction == 'down':
            return 'concorda'
        if direction == 'up':
            return 'discorda'
        return 'neutro'
    return 'neutro'


def size_with_upstream(
    row: dict[str, Any],
    *,
    fx: float,
    load: Callable[..., Any] | None = None,
    dashboard_root: Path | None = None,
) -> tuple[int | None, str | None]:
    try:
        return _size_upstream_inner(row, fx=fx, load=load, dashboard_root=dashboard_root)
    except Exception as exc:
        return None, f'SIZE_ERROR:{type(exc).__name__}'


def _row_ticket_levels(
    row: dict[str, Any],
    *,
    entry: float,
    side: str,
    dashboard_root: Path | None = None,
) -> tuple[float, float] | None:
    stop_raw = row.get('ticket_stop')
    target_raw = row.get('ticket_target')
    if stop_raw is not None and target_raw is not None:
        return float(stop_raw), float(target_raw)
    try:
        from operation_params import effective_stop_pct  # noqa: PLC0415

        caps_root = dashboard_root if dashboard_root is not None else Path(
            os.environ.get('DASHBOARD_ROOT', '/app/reports'),
        )
        stop_pct = effective_stop_pct(caps_root)
    except Exception:
        return None
    if stop_pct is None:
        return None
    stop, target, _rr = ticket_levels_for_side(entry, float(stop_pct), side)
    return stop, target


def _size_upstream_inner(
    row: dict[str, Any],
    *,
    fx: float,
    load: Callable[..., Any] | None,
    dashboard_root: Path | None,
) -> tuple[int | None, str | None]:
    direction = str(row.get('direction') or 'up').lower()
    side = 'sell' if direction == 'down' else 'buy'
    entry = float(row.get('ticket_entry') or row['last_close'])
    levels = _row_ticket_levels(row, entry=entry, side=side, dashboard_root=dashboard_root)
    if levels is None:
        return None, 'STOP_NOT_SET'
    stop_f, target_f = levels
    if direction == 'down':
        from short_size import size_short_trade  # noqa: PLC0415

        plan = {
            'symbol': row['symbol'],
            'side': 'sell',
            'entry': entry,
            'stop': stop_f,
            'target': target_f,
        }
        return size_short_trade(plan, Decimal(str(fx)))
    if load is None:
        from original import load_original as load  # noqa: PLC0415
    orig = load()
    plan = {
        'symbol': row['symbol'],
        'side': 'buy',
        'entry': entry,
        'stop': stop_f,
        'target': target_f,
    }
    try:
        from operation_params import trade_caps_usd  # noqa: PLC0415

        caps_root = dashboard_root if dashboard_root is not None else Path(
            os.environ.get('DASHBOARD_ROOT', '/app/reports'),
        )
        risk_usd, notional_usd, _meta = trade_caps_usd(caps_root, fx, env=os.environ)
    except Exception:
        risk_usd = float(Decimal('50') / Decimal(str(fx)))
        notional_usd = float(Decimal('5000') / Decimal(str(fx)))
    cfg = {
        'budget': notional_usd,
        'max_loss_per_trade_usd': risk_usd,
        'cash_buffer_pct': 0,
        'max_position_pct': 100,
        'paper': True,
    }
    sized = orig.budget.size_trade(plan, cfg)
    if sized is None:
        return None, 'NO_SIZE'
    if isinstance(sized, dict) and sized.get('refusal'):
        return None, str(sized.get('refusal'))
    bracket = orig.budget.bracket_order(sized)
    if bracket is None:
        return None, str(sized.get('refusal') if isinstance(sized, dict) else 'NO_SIZE')
    qty = sized.get('qty') if isinstance(sized, dict) else None
    if qty is None:
        return None, 'NO_SIZE'
    return int(qty), None


def _scan_interval_sec() -> int:
    try:
        return int(os.environ.get('TIMESFM_SCAN_INTERVAL_SEC', '900'))
    except ValueError:
        return 900


def _snapshot_stale(snapshot: dict[str, Any], now: datetime) -> bool:
    raw = snapshot.get('as_of')
    if not raw:
        return True
    try:
        as_of = datetime.fromisoformat(str(raw).replace('Z', '+00:00'))
        if as_of.tzinfo is None:
            as_of = as_of.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return True
    age = (now - as_of.astimezone(timezone.utc)).total_seconds()
    return age > 2 * _scan_interval_sec()


def load_dedupe_ids(root: Path) -> set[str]:
    path = _dedupe_path(root)
    if not path.is_file():
        return set()
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return set()
    raw = payload.get('signal_ids') if isinstance(payload, dict) else []
    if not isinstance(raw, list):
        return set()
    return {str(x) for x in raw if x}


def persist_dedupe_ids(root: Path, ids: set[str]) -> None:
    path = _dedupe_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(ids)[-500:]
    path.write_text(json.dumps({'signal_ids': ordered}, indent=2), encoding='utf-8')


def _fx_from_env() -> tuple[float | None, str | None]:
    try:
        from paper_audit import amount  # noqa: PLC0415
        raw = os.environ.get('USD_BRL_REFERENCE', '')
        if not raw:
            return None, 'FX_MISSING'
        fx = float(amount(raw))
        if not 2 <= fx <= 12:
            return None, 'FX_MISSING'
        return fx, None
    except (ImportError, TypeError, ValueError):
        return None, 'FX_MISSING'


def _ticket_prices(row: dict[str, Any]) -> tuple[str, str, str, str] | None:
    direction = str(row.get('direction') or 'up').lower()
    try:
        entry = round(float(row.get('ticket_entry') or row['last_close']), 2)
        stop = round(float(row['ticket_stop']), 2)
        target = round(float(row['ticket_target']), 2)
        if direction == 'down':
            if not (stop > entry > target > 0):
                return None
            return str(entry), str(stop), str(target), 'sell'
        if not (target > entry > stop > 0):
            return None
        return str(entry), str(stop), str(target), 'buy'
    except (KeyError, TypeError, ValueError):
        return None


def _build_ticket_body(
    row: dict[str, Any],
    *,
    horizon: int,
    qty: int,
    now: datetime,
) -> dict[str, Any] | None:
    prices = _ticket_prices(row)
    if prices is None:
        return None
    entry, stop, target, side = prices
    sym = str(row['symbol']).upper()
    day = now.astimezone(timezone.utc).strftime('%Y%m%d')
    tag = 'S' if side == 'sell' else 'L'
    signal_id = f'tfm-{sym}-{day}-h{horizon}-{tag}'
    return {
        'provider': 'timesfm',
        'signal_id': signal_id,
        'symbol': sym,
        'side': side,
        'asset_class': 'us_equity',
        'market': 'US_EQUITY',
        'sent_at_utc': now.astimezone(timezone.utc).isoformat(),
        'entry': entry,
        'stop': stop,
        'target': target,
        'quantity': int(qty),
        'ttl_seconds': 30,
        'strategy_key': 'signal_copy',
    }


def enqueue_once(
    root: Path,
    *,
    dry_run: bool = True,
    queue_dir: Path | None = None,
    now: datetime | None = None,
    size_fn: Callable[..., tuple[int | None, str | None]] = size_with_upstream,
    conn_factory: Any = None,
) -> dict[str, Any]:
    _ = conn_factory
    root = Path(root)
    settings = load_settings(root)
    if not settings.get('signal_source_on'):
        result = {
            'status': 'OK',
            'note': 'SIGNAL_SOURCE_OFF',
            'enqueued': 0,
            'orders_sent': 0,
            'execution_authorized': False,
            'skipped': [],
        }
        _persist_enqueue(root, result)
        return result
    from c2_demo_ingest import (  # noqa: PLC0415
        demo_ingest_blocked_reason,
        enqueue_pending,
        pending_path_for_signal,
    )
    blocked = demo_ingest_blocked_reason()
    if blocked:
        result = {
            'status': 'BLOCKED',
            'reject_code': blocked,
            'enqueued': 0,
            'orders_sent': 0,
            'execution_authorized': False,
            'skipped': [],
        }
        _persist_enqueue(root, result)
        return result
    snapshot = load_snapshot(root)
    if not snapshot or snapshot.get('status') != 'OK':
        result = {
            'status': 'OK',
            'note': 'NO_FORECAST',
            'enqueued': 0,
            'orders_sent': 0,
            'execution_authorized': False,
            'skipped': [],
        }
        _persist_enqueue(root, result)
        return result
    now = now or datetime.now(timezone.utc)
    if _snapshot_stale(snapshot, now):
        result = {
            'status': 'OK',
            'note': 'FORECAST_STALE',
            'enqueued': 0,
            'orders_sent': 0,
            'execution_authorized': False,
            'skipped': [],
        }
        _persist_enqueue(root, result)
        return result
    fx, fx_err = _fx_from_env()
    if fx is None:
        result = {
            'status': 'BLOCKED',
            'reject_code': fx_err or 'FX_MISSING',
            'enqueued': 0,
            'orders_sent': 0,
            'execution_authorized': False,
            'skipped': [],
        }
        _persist_enqueue(root, result)
        return result
    return _enqueue_eligible(
        root,
        snapshot=snapshot,
        settings=settings,
        fx=fx,
        dry_run=dry_run,
        queue_dir=queue_dir or _DEFAULT_QUEUE,
        now=now,
        size_fn=size_fn,
    )


def _enqueue_eligible(
    root: Path,
    *,
    snapshot: dict[str, Any],
    settings: dict[str, Any],
    fx: float,
    dry_run: bool,
    queue_dir: Path,
    now: datetime,
    size_fn: Callable[..., tuple[int | None, str | None]],
) -> dict[str, Any]:
    from c2_demo_ingest import enqueue_pending, pending_path_for_signal  # noqa: PLC0415
    from signal_copy import sign  # noqa: PLC0415

    horizon = int(snapshot.get('horizon') or env_horizon())
    secret = os.environ.get('SIGNAL_COPY_SECRET', '')
    dedupe = load_dedupe_ids(root)
    skipped: list[dict[str, str]] = []
    enqueued = 0
    for row in candidates(snapshot, settings, dashboard_root=root):
        if not row.get('eligible'):
            continue
        qty, err = size_fn(row, fx=fx)
        if qty is None:
            skipped.append({'symbol': row['symbol'], 'reason': err or 'NO_SIZE'})
            continue
        body = _build_ticket_body(row, horizon=horizon, qty=qty, now=now)
        if body is None:
            skipped.append({'symbol': row['symbol'], 'reason': 'INVALID_PRICES'})
            continue
        signal_id = str(body['signal_id'])
        if signal_id in dedupe or pending_path_for_signal(body, queue_dir).is_file():
            skipped.append({'symbol': row['symbol'], 'reason': 'ALREADY_QUEUED'})
            continue
        from timesfm_criteria import evaluate_signal_criteria  # noqa: PLC0415

        crit = evaluate_signal_criteria(body, root)
        if not crit.get('pass'):
            code = str(crit.get('reject_code') or 'TIMESFM_CRITERIA_BELOW_MIN')
            skipped.append({'symbol': row['symbol'], 'reason': code})
            continue
        body['provider_signature'] = sign(body, secret)
        if dry_run:
            skipped.append({'symbol': row['symbol'], 'reason': 'DRY_RUN'})
            continue
        enqueue_pending(body, queue_dir)
        dedupe.add(signal_id)
        enqueued += 1
    if enqueued and not dry_run:
        persist_dedupe_ids(root, dedupe)
    result = {
        'status': 'OK',
        'enqueued': enqueued,
        'orders_sent': 0,
        'execution_authorized': False,
        'skipped': skipped,
        'note': None if enqueued else 'no_eligible_enqueued',
    }
    _persist_enqueue(root, result)
    return result


def _persist_enqueue(root: Path, result: dict[str, Any]) -> None:
    path = _enqueue_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        **result,
        'recorded_at_utc': datetime.now(timezone.utc).isoformat(),
    }
    path.write_text(json.dumps(payload, indent=2), encoding='utf-8')


def load_enqueue_latest(root: Path) -> dict[str, Any] | None:
    path = _enqueue_path(root)
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    return payload if isinstance(payload, dict) else None


_TIMESFM_QUEUE_PROVIDERS = frozenset({'timesfm', 'timesfm_manual'})


def _manual_trade_side(direction: str) -> str | None:
    d = str(direction or 'flat').lower()
    if d == 'down':
        return 'sell'
    if d == 'up':
        return 'buy'
    return None


def _manual_side_tag(side: str) -> str:
    return 'S' if str(side).lower() == 'sell' else 'B'


def _signal_side_norm(side: Any) -> str:
    return 'sell' if str(side or '').lower() in ('sell', 'short') else 'buy'


def _waiting_timesfm_ticket(
    queue_dir: Path,
    *,
    symbol: str,
    side: str,
) -> tuple[dict[str, Any] | None, bool]:
    from market_defer import deferred_dir  # noqa: PLC0415

    sym = str(symbol).upper()
    side_n = _signal_side_norm(side)
    defer_hit = False
    queue_dir = Path(queue_dir)
    for folder in (queue_dir, queue_dir.parent / 'processing'):
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob('*.json')):
            body = _read_signal_json(path)
            if _ticket_matches_timesfm_wait(body, sym=sym, side_n=side_n):
                return body, False
    for path in sorted(deferred_dir(queue_dir).glob('*.json')):
        record = _read_signal_json(path)
        if not isinstance(record, dict):
            continue
        body = record.get('signal') if isinstance(record.get('signal'), dict) else None
        if _ticket_matches_timesfm_wait(body, sym=sym, side_n=side_n):
            defer_hit = True
            return body, True
    return None, defer_hit


def _read_signal_json(path: Path) -> dict[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    return payload if isinstance(payload, dict) else None


def _ticket_matches_timesfm_wait(
    body: dict[str, Any] | None,
    *,
    sym: str,
    side_n: str,
) -> bool:
    if not body:
        return False
    if str(body.get('provider') or '') not in _TIMESFM_QUEUE_PROVIDERS:
        return False
    if str(body.get('symbol') or '').upper() != sym:
        return False
    return _signal_side_norm(body.get('side')) == side_n


def _manual_signal_id(symbol: str, side: str, as_of: str) -> str:
    digest = hashlib.sha256(str(as_of).encode('utf-8')).hexdigest()[:16]
    return f'tfmm-{symbol.upper()}-{_manual_side_tag(side)}-{digest}'


def _snapshot_forecast_row(snapshot: dict[str, Any], symbol: str) -> dict[str, Any] | None:
    sym = str(symbol).upper()
    for row in snapshot.get('forecasts') or []:
        if not isinstance(row, dict):
            continue
        if str(row.get('symbol') or '').upper() == sym:
            return row
    return None


def _build_manual_ticket_body(
    row: dict[str, Any],
    *,
    side: str,
    entry: float,
    stop: float,
    target: float,
    qty: int,
    signal_id: str,
    now: datetime,
) -> dict[str, Any]:
    return {
        'provider': 'timesfm_manual',
        'levels_source': 'timesfm_manual',
        'strategy_key': 'signal_copy',
        'signal_id': signal_id,
        'symbol': str(row['symbol']).upper(),
        'side': side,
        'asset_class': 'us_equity',
        'market': 'US_EQUITY',
        'sent_at_utc': now.astimezone(timezone.utc).isoformat(),
        'entry': str(round(entry, 2)),
        'stop': str(round(stop, 2)),
        'target': str(round(target, 2)),
        'quantity': int(qty),
        'ttl_seconds': 30,
    }


def _secret_ready() -> tuple[str | None, str | None]:
    secret = os.environ.get('SIGNAL_COPY_SECRET', '')
    if not secret or len(secret) < 24:
        return None, 'SIGNAL_COPY_SECRET_MISSING'
    return secret, None


def enqueue_manual_ticket(
    root: Path,
    symbol: str,
    *,
    queue_dir: Path | None = None,
    now: datetime | None = None,
    ignored_client: dict[str, Any] | None = None,
) -> dict[str, Any]:
    _ = ignored_client
    root = Path(root)
    qdir = Path(queue_dir) if queue_dir is not None else root / 'webhooks' / 'pending'
    now = now or datetime.now(timezone.utc)
    snapshot = load_snapshot(root)
    if not snapshot or snapshot.get('status') != 'OK' or _snapshot_stale(snapshot, now):
        return {'reject_code': 'FORECAST_STALE'}
    row = _snapshot_forecast_row(snapshot, symbol)
    if row is None:
        return {'reject_code': 'NOT_IN_SCAN'}
    side = _manual_trade_side(str(row.get('direction') or 'flat'))
    if side is None:
        return {'reject_code': 'NOT_IN_SCAN'}
    if row.get('market') != 'US_EQUITY':
        return {'reject_code': 'MARKET_NOT_PAPER'}
    from operation_params import effective_stop_pct  # noqa: PLC0415

    stop_pct = effective_stop_pct(root)
    if stop_pct is None:
        return {'reject_code': 'STOP_NOT_SET'}
    secret, sec_err = _secret_ready()
    if secret is None:
        return {'reject_code': sec_err}
    try:
        entry = float(row['last_close'])
        stop, target, _rr = ticket_levels_for_side(entry, float(stop_pct), side)
    except Exception:
        return {'reject_code': 'NO_LEVELS'}
    fx, fx_err = _fx_from_env()
    if fx is None:
        return {'reject_code': fx_err or 'FX_MISSING'}
    qty, size_err = size_with_upstream(row, fx=fx, dashboard_root=root)
    if qty is None:
        return {'reject_code': size_err or 'NO_SIZE'}
    waiting, deferred = _waiting_timesfm_ticket(qdir, symbol=str(row['symbol']), side=side)
    if waiting is not None:
        label = 'adiada para abertura' if deferred else 'na fila'
        return {
            'status': 'already_queued',
            'signal_id': str(waiting.get('signal_id') or ''),
            'label': label,
            'orders_sent': 0,
        }
    as_of = str(snapshot.get('as_of') or '')
    signal_id = _manual_signal_id(str(row['symbol']), side, as_of)
    body = _build_manual_ticket_body(
        row,
        side=side,
        entry=entry,
        stop=stop,
        target=target,
        qty=int(qty),
        signal_id=signal_id,
        now=now,
    )
    from c2_demo_ingest import enqueue_pending  # noqa: PLC0415
    from operation_params import sign_platform_ticket  # noqa: PLC0415

    signed = sign_platform_ticket(body, secret, root)
    qdir.mkdir(parents=True, exist_ok=True)
    enqueue_pending(signed, qdir)
    return {
        'status': 'queued',
        'signal_id': signal_id,
        'label': 'na fila',
        'orders_sent': 0,
    }


def _cmd_scan(root: Path) -> int:
    checkpoint = env_checkpoint()
    horizon = env_horizon()
    snap = scan(root, checkpoint=checkpoint, horizon=horizon)
    print(json.dumps(snap, indent=2, ensure_ascii=False))
    return 0


def _cmd_enqueue(root: Path, *, submit: bool) -> int:
    result = enqueue_once(root, dry_run=not submit)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 2 if result.get('status') == 'BLOCKED' else 0


def main() -> int:
    parser = argparse.ArgumentParser(description='TimesFM scan and optional enqueue')
    parser.add_argument('--root', default=os.environ.get('DASHBOARD_ROOT', '/app/reports'))
    sub = parser.add_subparsers(dest='command', required=True)
    scan_p = sub.add_parser('scan')
    enq = sub.add_parser('enqueue')
    enq.add_argument('--submit', action='store_true')
    for p in (scan_p, enq):
        p.add_argument('--root', default=argparse.SUPPRESS)
    args = parser.parse_args()
    root = Path(args.root)
    if args.command == 'scan':
        return _cmd_scan(root)
    return _cmd_enqueue(root, submit=bool(args.submit))


if __name__ == '__main__':
    raise SystemExit(main())