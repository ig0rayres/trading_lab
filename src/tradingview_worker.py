"""Process authenticated queued TradingView signals: Gate B then paper queue (no broker by default)."""
import argparse
import fcntl
import json
import os
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from gate_b_risk import broker_open_positions, evaluate_signed_signal
from market_defer import (
    defer_signal_record,
    is_deferrable_us_signal,
    is_us_market_open,
    release_deferred_when_open,
)
from paper_audit import get_json
from paper_gateway_queue import process_after_gate_b
from signal_copy import validate
from paper_audit import validate_env

BASE=Path(os.environ.get('TV_QUEUE_DIR','/app/reports/webhooks/pending'))


def _dashboard_root() -> Path:
    return Path(os.environ.get('DASHBOARD_ROOT', '/app/reports'))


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


def process_one(path):
    # Atomic rename before processing, prevents double-run from concurrent workers.
    processing=BASE.parent/'processing';processing.mkdir(parents=True,exist_ok=True)
    claimed=processing/path.name
    try:path.rename(claimed)
    except FileNotFoundError:return None
    obj = None
    crit_result = None
    principal_notes: list[str] = []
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
        errs = validate(obj, os.environ.get('SIGNAL_COPY_SECRET', ''), fx)
        if errs:
            result={'status':'BLOCKED','reasons':errs,'orders_sent':0}
        elif is_deferrable_us_signal(obj) and not is_us_market_open(
            clock_get=get_json, env=os.environ,
        ):
            result = defer_signal_record(BASE, path.stem, obj)
        else:
            if not obj.get('strategy_key'):
                provider = str(obj.get('provider', '')).lower()
                if provider == 'tradingview':
                    obj['strategy_key'] = 'signal_copy'
            from timesfm_criteria import evaluate_signal_criteria  # noqa: PLC0415
            from timesfm_scan import load_settings as load_tf_settings  # noqa: PLC0415

            try:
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
            else:
                open_pos = broker_open_positions(get_json, os.environ)
                decision = evaluate_signed_signal(
                    obj,
                    fx=fx,
                    env=os.environ,
                    open_positions=open_pos,
                    dashboard_root=root,
                )
                principal_notes = _principal_fallback_meta(root, os.environ)
                result = process_after_gate_b(
                    obj,
                    decision,
                    os.environ,
                    queue_idempotency_key=path.stem,
                )
                if principal_notes and isinstance(result, dict):
                    result['principal_fallback'] = True
                    result['principal_fallback_notes'] = principal_notes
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