"""Process authenticated queued TradingView signals: Gate B then paper queue (no broker by default)."""
import argparse
import fcntl
import json
import os
from pathlib import Path
from datetime import datetime, timezone

from gate_b_risk import broker_open_positions, evaluate_signed_signal
from paper_audit import get_json
from paper_gateway_queue import process_after_gate_b
from signal_copy import validate
from paper_audit import validate_env

BASE=Path(os.environ.get('TV_QUEUE_DIR','/app/reports/webhooks/pending'))


def _timesfm_annotation(obj):
    try:
        from pathlib import Path as _Path
        import os as _os
        from timesfm_scan import annotate, load_snapshot
        root = _Path(_os.environ.get('DASHBOARD_ROOT', '/app/reports'))
        snap = load_snapshot(root)
        return annotate(obj if isinstance(obj, dict) else None, snap)
    except Exception:
        return {'agreement': 'sem_previsao'}


def process_one(path):
    # Atomic rename before processing, prevents double-run from concurrent workers.
    processing=BASE.parent/'processing';processing.mkdir(parents=True,exist_ok=True)
    claimed=processing/path.name
    try:path.rename(claimed)
    except FileNotFoundError:return None
    obj = None
    try:
        obj=json.loads(claimed.read_text())
        fx=validate_env(os.environ)
        errs=validate(obj,os.environ.get('SIGNAL_COPY_SECRET',''),fx)
        if errs:
            result={'status':'BLOCKED','reasons':errs,'orders_sent':0}
        else:
            if not obj.get('strategy_key'):
                provider = str(obj.get('provider', '')).lower()
                if provider == 'tradingview':
                    obj['strategy_key'] = 'signal_copy'
            open_pos = broker_open_positions(get_json, os.environ)
            decision = evaluate_signed_signal(
                obj, fx=fx, env=os.environ, open_positions=open_pos,
            )
            result = process_after_gate_b(
                obj,
                decision,
                os.environ,
                queue_idempotency_key=path.stem,
            )
    except Exception as e:
        result={'status':'BLOCKED','reasons':[type(e).__name__],'orders_sent':0}
    result['timesfm'] = _timesfm_annotation(obj)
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
        for path in sorted(BASE.glob('*.json')):
            results.append(process_one(path))
        try:
            from platform_health import write_worker_stamp

            reports_root = Path(os.environ.get('DASHBOARD_ROOT', '/app/reports'))
            write_worker_stamp(reports_root, processed=len([r for r in results if r is not None]))
        except Exception:
            pass
        print(json.dumps({'processed':len(results),'outcomes':results,'live_trading':False},ensure_ascii=False))
if __name__=='__main__':main()
