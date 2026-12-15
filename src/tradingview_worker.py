"""Process authenticated queued TradingView signals: Gate B then paper queue (no broker by default)."""
import argparse
import fcntl
import hmac
import json
import os
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable

from gate_b_risk import broker_open_positions, evaluate_signed_signal
from market_defer import (
    defer_signal_record,
    is_deferrable_us_signal,
    is_us_market_open,
    release_deferred_when_open,
)
from paper_audit import get_json
from paper_gateway_queue import process_after_gate_b
from signal_copy import sign, signal_ttl_errors, validate
from paper_audit import validate_env

BASE=Path(os.environ.get('TV_QUEUE_DIR','/app/reports/webhooks/pending'))

BarsFn = Callable[[str], list[dict[str, float]]]


def _dashboard_root() -> Path:
    return Path(os.environ.get('DASHBOARD_ROOT', '/app/reports'))


def _bars_for_symbol(symbol: str, *, market: str | None = None) -> list[dict[str, float]]:
    from timesfm_series import bars_for  # noqa: PLC0415

    mkt = str(market or 'US_EQUITY').strip().upper()
    sym = str(symbol or '').strip().upper()
    bars, reason = bars_for(mkt, sym)
    if bars is None:
        raise ValueError(reason or 'NO_STRUCTURE_BARS')
    return bars


def _verify_queued_hmac(obj: dict[str, Any], secret: str) -> list[str]:
    sig = str(obj.get('provider_signature') or '')
    if not secret or len(secret) < 24 or not sig:
        return ['AUTH_FAILED']
    if not hmac.compare_digest(sig, sign(obj, secret)):
        return ['AUTH_FAILED']
    return []


def _apply_structural_levels(
    obj: dict[str, Any],
    root: Path,
    *,
    bars_fn: BarsFn | None = None,
) -> list[str]:
    from gate_b_session import market_from_signal  # noqa: PLC0415
    from operation_params import _has_price, load_settings  # noqa: PLC0415
    from timesfm_scan import compose_structural_levels, forecast_band_for_symbol  # noqa: PLC0415

    settings = load_settings(root)
    sym = str(obj.get('symbol') or '')
    mkt = market_from_signal(obj)
    fetch = bars_fn or (lambda s: _bars_for_symbol(s, market=mkt))
    try:
        bars = fetch(sym)
    except Exception:
        return ['NO_STRUCTURE_BARS']
    if not bars:
        return ['NO_STRUCTURE_BARS']
    has_stop = _has_price(obj.get('stop'))
    has_target = _has_price(obj.get('target'))
    stop_ref, q90_max = None, None
    if not has_stop:
        stop_ref, q90_max = forecast_band_for_symbol(root, sym)
    composed = compose_structural_levels(
        bars,
        side=str(obj.get('side') or 'buy'),
        entry=float(obj['entry']),
        detector=settings.get('structure_detector'),
        pivot_bars=settings.get('structure_pivot_bars'),
        zigzag_m=settings.get('structure_zigzag_m'),
        structure_atr_k=settings.get('structure_atr_k'),
        target_r=float(settings.get('target_r') or 2.0),
        min_rr=float(settings.get('min_reward_risk') or 2.0),
        stop_ref=stop_ref,
        q90_max=q90_max,
        target_only=has_stop and not has_target,
    )
    reason = composed.get('reason')
    if reason:
        return [str(reason)]
    if not has_stop:
        obj['stop'] = str(round(float(composed['stop']), 4))
        obj['target'] = str(round(float(composed['target']), 4))
        obj['levels_source'] = 'structure_1h'
    elif not has_target:
        obj['target'] = str(round(float(composed['target']), 4))
        obj['levels_source'] = 'structure_target'
    return []


def _finalize_queued_levels(
    obj: dict[str, Any],
    secret: str,
    root: Path,
    *,
    now: datetime,
    bars_fn: BarsFn | None = None,
) -> list[str]:
    errs = _verify_queued_hmac(obj, secret)
    if errs:
        return errs
    if obj.get('needs_levels'):
        errs = signal_ttl_errors(obj, now=now)
        if errs:
            return errs
        errs = _apply_structural_levels(obj, root, bars_fn=bars_fn)
        if errs:
            return errs
        obj.pop('needs_levels', None)
        obj['provider_signature'] = sign(obj, secret)
    return []


def _principal_fallback_meta(root: Path, env: dict[str, str]) -> list[str]:
    try:
        from operation_params import load_settings, read_paper_equity_brl  # noqa: PLC0415

        if load_settings(root).get('risk_pct') is None:
            return []
        equity, err = read_paper_equity_brl(env)
        if equity is None or err:
            return ['PRINCIPAL_FALLBACK']
    except Exception:
        return []
    return []


def _timesfm_annotation(obj, crit_result: dict | None):
    try:
        from timesfm_scan import annotate, load_snapshot  # noqa: PLC0415

        root = _dashboard_root()
        snap = load_snapshot(root)
        base = annotate(obj if isinstance(obj, dict) else None, snap)
    except Exception:
        base = {'agreement': 'sem_previsao'}
    if not crit_result:
        return base
    out = dict(base)
    out['x'] = crit_result.get('x')
    out['y'] = crit_result.get('y')
    out['y_total'] = crit_result.get('y_total')
    out['z_na'] = crit_result.get('z_na')
    out['criteria_x'] = crit_result.get('x')
    out['criteria_y'] = crit_result.get('y')
    out['criteria'] = crit_result.get('items') or []
    out['criteria_mode'] = (crit_result.get('settings') or {}).get('criteria_mode')
    out['as_of'] = crit_result.get('as_of') or base.get('as_of')
    if crit_result.get('criteria_error'):
        out['criteria_error'] = True
    label = crit_result.get('count_label') or crit_result.get('criteria_met')
    if label:
        out['criteria_met'] = label
        out['count_label'] = label
    return out


def _blocked_result(errs: list[str]) -> dict[str, Any]:
    return {'status': 'BLOCKED', 'reasons': errs, 'orders_sent': 0}


_NATIVE_STRATEGY_KEYS = frozenset({'momentum', 'ta_barato', 'mean_reversion'})


def _is_native_strategy_signal(obj: dict[str, Any]) -> bool:
    # Native tickets are the strategies the criteria vote is built from; phase + Gate B decide them.
    return (
        str(obj.get('provider', '')).lower() == 'native_strategy'
        and str(obj.get('strategy_key', '')) in _NATIVE_STRATEGY_KEYS
    )


def _continue_after_validate(
    obj: dict[str, Any],
    path,
    fx: Decimal,
    crit_result_holder: list,
    principal_notes_holder: list,
) -> dict[str, Any]:
    if not obj.get('strategy_key'):
        provider = str(obj.get('provider', '')).lower()
        if provider == 'tradingview':
            obj['strategy_key'] = 'signal_copy'
    from timesfm_criteria import evaluate_signal_criteria  # noqa: PLC0415
    from timesfm_scan import load_settings as load_tf_settings  # noqa: PLC0415

    root = _dashboard_root()
    try:
        if _is_native_strategy_signal(obj):
            crit_result = {'pass': True, 'reject_code': None}
        else:
            crit_result = evaluate_signal_criteria(obj, root)
    except Exception:
        minimum = load_tf_settings(root).get('min_criteria')
        if minimum is not None:
            crit_result = {
                'pass': False,
                'reject_code': 'TIMESFM_CRITERIA_UNAVAILABLE',
            }
        else:
            crit_result = {'pass': True, 'reject_code': None}
    crit_result_holder.append(crit_result)
    if not crit_result.get('pass'):
        code = crit_result.get('reject_code') or 'TIMESFM_CRITERIA_BELOW_MIN'
        result = {
            'status': 'BLOCKED',
            'reasons': [code],
            'reject_code': code,
            'orders_sent': 0,
        }
        if code == 'TIMESFM_CRITERIA_BELOW_MIN':
            label = crit_result.get('count_label') or crit_result.get('criteria_met')
            if label:
                result['message'] = f'Critérios abaixo do mínimo: {label}.'
        return result
    open_pos = broker_open_positions(get_json, os.environ)
    decision = evaluate_signed_signal(
        obj,
        fx=fx,
        env=os.environ,
        open_positions=open_pos,
        dashboard_root=root,
    )
    principal_notes_holder.extend(_principal_fallback_meta(root, os.environ))
    result = process_after_gate_b(
        obj,
        decision,
        os.environ,
        queue_idempotency_key=path.stem,
    )
    if principal_notes_holder and isinstance(result, dict):
        result['principal_fallback'] = True
        result['principal_fallback_notes'] = principal_notes_holder
    return result


def process_one(path):
    processing=BASE.parent/'processing';processing.mkdir(parents=True,exist_ok=True)
    claimed=processing/path.name
    try:path.rename(claimed)
    except FileNotFoundError:return None
    obj = None
    crit_result = None
    principal_notes: list[str] = []
    now = datetime.now(timezone.utc)
    try:
        from operation_params import (  # noqa: PLC0415
            begin_order_risk_scope,
            end_order_risk_scope,
        )

        begin_order_risk_scope(path.stem)
        obj=json.loads(claimed.read_text())
        root = _dashboard_root()
        fx_raw = validate_env(os.environ)
        fx = fx_raw if isinstance(fx_raw, Decimal) else Decimal(str(fx_raw))
        secret = os.environ.get('SIGNAL_COPY_SECRET', '')
        pre_errs = _finalize_queued_levels(obj, secret, root, now=now)
        if pre_errs:
            result = _blocked_result(pre_errs)
        else:
            errs = validate(obj, secret, fx, now=now)
            if errs:
                result = _blocked_result(errs)
            elif is_deferrable_us_signal(obj) and not is_us_market_open(
                clock_get=get_json, env=os.environ,
            ):
                result = defer_signal_record(BASE, path.stem, obj)
            else:
                holder: list = []
                note_holder: list = []
                result = _continue_after_validate(obj, path, fx, holder, note_holder)
                crit_result = holder[0] if holder else None
                principal_notes = note_holder
    except Exception as e:
        result={'status':'BLOCKED','reasons':[type(e).__name__],'orders_sent':0}
    finally:
        try:
            from operation_params import end_order_risk_scope  # noqa: PLC0415

            end_order_risk_scope()
        except Exception:
            pass
    tfm = _timesfm_annotation(obj, crit_result)
    if principal_notes:
        tfm = {**tfm, 'principal_fallback': principal_notes}
    result['timesfm'] = tfm
    completed=BASE.parent/'processed';completed.mkdir(parents=True,exist_ok=True)
    archive=completed/path.name
    if isinstance(obj, dict):
        claimed.write_text(
            json.dumps(obj, separators=(',', ':'), ensure_ascii=False),
            encoding='utf-8',
        )
    claimed.rename(archive)
    with (BASE.parent/'journal.jsonl').open('a') as f:
        f.write(json.dumps({'at':datetime.now(timezone.utc).isoformat(), 'file_id':path.stem,'result':result},ensure_ascii=False)+'\n')
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--once',action='store_true');a=p.parse_args()
    BASE.mkdir(parents=True,exist_ok=True)
    lock=BASE.parent/'worker.lock'
    with lock.open('a+') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        results=[]
        deferred_release_error = None
        try:
            release_deferred_when_open(BASE, env=os.environ, clock_get=get_json)
        except Exception as exc:
            deferred_release_error = type(exc).__name__
            err_row = {
                'at': datetime.now(timezone.utc).isoformat(),
                'event': 'DEFERRED_RELEASE_ERROR',
                'error': deferred_release_error,
            }
            with (BASE.parent / 'journal.jsonl').open('a') as jf:
                jf.write(json.dumps(err_row, ensure_ascii=False) + '\n')
        for path in sorted(BASE.glob('*.json')):
            results.append(process_one(path))
        try:
            from platform_health import write_worker_stamp

            reports_root = Path(os.environ.get('DASHBOARD_ROOT', '/app/reports'))
            write_worker_stamp(reports_root, processed=len([r for r in results if r is not None]))
        except Exception:
            pass
        payload = {'processed': len(results), 'outcomes': results, 'live_trading': False}
        if deferred_release_error:
            payload['deferred_release_error'] = deferred_release_error
        print(json.dumps(payload, ensure_ascii=False))
if __name__=='__main__':main()