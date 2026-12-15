"""Collective2 active orders → TV pending queue for adopted strategy ids (N65).

Maps only rows with stop + entry + quantity. Active orders are not tickets by themselves;
missing fields fail closed. LIVE_TRADING_ENABLED must stay false.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from panel_ops_data import resolve_c2_paper_copy_approved_ids
from risk_control_flags import fetch_control_flags
from us_equity_symbol import normalize_us_symbol

_QUEUE_DIR = Path(os.environ.get('TV_QUEUE_DIR', '/app/reports/webhooks/pending'))
_REPORT_NAME = 'active-orders-latest.json'
_STATUS_NAME = 'c2_demo_ingest_latest.json'
_DEDUPE_NAME = 'c2_demo_ingest_dedupe.json'
_DEDUPE_MAX = 500


def execution_authorized() -> bool:
    return False


def _symbol_from_c2(row: dict[str, Any]) -> str | None:
    raw = str(row.get('ExchangeSymbol') or row.get('C2Symbol') or '').strip()
    return normalize_us_symbol(raw)


_OPEN_LONG = frozenset({'BUY', 'BTO'})
_OPEN_SHORT = frozenset({'SELL', 'SSHORT', 'STO'})
_CLOSE_LONG = frozenset({'STC'})
_COVER_SHORT = frozenset({'BTC'})


def _c2_action_token(row: dict[str, Any]) -> str | None:
    for key in ('Action', 'BuySell', 'Side'):
        raw = row.get(key)
        if raw is not None and str(raw).strip():
            return str(raw).strip().upper()
    return None


def is_c2_exit_action(row: dict[str, Any]) -> bool:
    action = _c2_action_token(row)
    return action in _CLOSE_LONG or action in _COVER_SHORT


def _decimal_str(value: Any) -> str | None:
    if value is None or value == '':
        return None
    try:
        text = str(value).strip().replace(',', '')
        if not text:
            return None
        val = float(text)
        if val <= 0:
            return None
        return str(val)
    except (TypeError, ValueError):
        return None


def map_c2_active_order_to_ticket(
    row: dict[str, Any],
    *,
    strategy_id: str,
    now: datetime | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    """Build unsigned signal body fields; caller signs with secret."""
    action = _c2_action_token(row) or 'BUY'
    if action in _CLOSE_LONG or action in _COVER_SHORT:
        return None, 'C2_EXIT_NOT_ENTRY'
    if action in _OPEN_SHORT:
        side = 'sell'
    elif action in _OPEN_LONG:
        side = 'buy'
    else:
        return None, 'C2_SIDE_UNKNOWN'
    sym = _symbol_from_c2(row)
    if not sym:
        return None, 'C2_SYMBOL_MISSING'
    entry = _decimal_str(row.get('LimitPrice') or row.get('AvgFillPrice'))
    stop = _decimal_str(row.get('StopPrice'))
    if not entry or not stop:
        return None, 'C2_PRICES_INCOMPLETE'
    try:
        entry_f = float(entry)
        stop_f = float(stop)
        if side == 'sell':
            if not (stop_f > entry_f > 0):
                return None, 'C2_INVALID_PRICES'
        elif not (entry_f > stop_f > 0):
            return None, 'C2_INVALID_PRICES'
    except ValueError:
        return None, 'C2_INVALID_PRICES'
    qty_raw = row.get('Quantity') or row.get('FilledQuantity') or row.get('RemainingQuantity')
    try:
        qty = int(qty_raw)
    except (TypeError, ValueError):
        return None, 'C2_INVALID_QTY'
    if qty < 1:
        return None, 'C2_INVALID_QTY'
    signal_id = str(row.get('SignalId') or row.get('OrderId') or row.get('Id') or '')
    if not signal_id:
        return None, 'C2_ID_MISSING'
    body: dict[str, Any] = {
        'provider': f'collective2-{strategy_id}',
        'signal_id': f'c2-{strategy_id}-{signal_id}',
        'symbol': sym,
        'side': side,
        'asset_class': 'us_equity',
        'market': 'US_EQUITY',
        'entry': entry,
        'stop': stop,
        'quantity': qty,
        'ttl_seconds': 30,
        'strategy_key': 'signal_copy',
    }
    return body, None


def _default_bars_for(symbol: str, *, market: str | None = None) -> list[dict[str, float]]:
    from timesfm_series import bars_for  # noqa: PLC0415

    mkt = str(market or 'US_EQUITY').strip().upper()
    sym = str(symbol or '').strip().upper()
    bars, reason = bars_for(mkt, sym)
    if bars is None:
        raise ValueError(reason or 'NO_STRUCTURE_BARS')
    return bars


def sign_c2_entry_ticket(
    body: dict[str, Any],
    secret: str,
    root: Path,
    *,
    now: datetime,
    bars_fn=None,
) -> dict[str, Any]:
    from operation_params import load_settings  # noqa: PLC0415
    from signal_copy import sign  # noqa: PLC0415
    from timesfm_scan import compose_structural_levels  # noqa: PLC0415

    mkt = str(body.get('market') or 'US_EQUITY')
    fetch = bars_fn or (lambda s: _default_bars_for(s, market=mkt))
    try:
        bars = fetch(str(body['symbol']))
    except ValueError as exc:
        raise ValueError(str(exc) or 'NO_STRUCTURE_BARS') from exc
    if not bars:
        raise ValueError('NO_STRUCTURE_BARS')
    settings = load_settings(root)
    composed = compose_structural_levels(
        bars,
        side=str(body.get('side') or 'buy'),
        entry=float(body['entry']),
        detector=settings.get('structure_detector'),
        pivot_bars=settings.get('structure_pivot_bars'),
        zigzag_m=settings.get('structure_zigzag_m'),
        structure_atr_k=settings.get('structure_atr_k'),
        target_r=float(settings.get('target_r') or 2.0),
        min_rr=float(settings.get('min_reward_risk') or 2.0),
        target_only=True,
    )
    reason = composed.get('reason')
    if reason:
        raise ValueError(str(reason))
    signed = dict(body)
    signed['target'] = str(composed['target'])
    signed['levels_source'] = 'structure_target'
    signed['sent_at_utc'] = now.astimezone(timezone.utc).isoformat()
    signed['provider_signature'] = sign(signed, secret)
    return signed


def map_c2_close_to_ticket(
    row: dict[str, Any],
    *,
    strategy_id: str,
    positions: list[dict[str, Any]] | None,
    now: datetime | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    """Explicit C2 STC/BTC close — not a new entry ticket."""
    action = _c2_action_token(row)
    if action not in _CLOSE_LONG and action not in _COVER_SHORT:
        return None, 'C2_EXIT_NOT_ENTRY'
    sym = _symbol_from_c2(row)
    if not sym:
        return None, 'C2_SYMBOL_MISSING'
    if not isinstance(positions, list):
        return None, 'NO_POSITION_TO_CLOSE'
    pos = next((p for p in positions if str(p.get('symbol', '')).upper() == sym), None)
    if not pos:
        return None, 'NO_POSITION_TO_CLOSE'
    pos_side = str(pos.get('side', 'long')).lower()
    if action in _CLOSE_LONG and pos_side != 'long':
        return None, 'NO_POSITION_TO_CLOSE'
    if action in _COVER_SHORT and pos_side != 'short':
        return None, 'NO_POSITION_TO_CLOSE'
    try:
        qty = int(pos.get('qty') or pos.get('quantity') or 0)
    except (TypeError, ValueError):
        return None, 'NO_POSITION_TO_CLOSE'
    if qty < 1:
        return None, 'NO_POSITION_TO_CLOSE'
    side = 'sell' if action in _CLOSE_LONG else 'buy'
    entry = _decimal_str(row.get('LimitPrice') or row.get('AvgFillPrice') or pos.get('current_price'))
    if not entry:
        entry = '1'
    now = now or datetime.now(timezone.utc)
    signal_id = str(row.get('SignalId') or row.get('OrderId') or row.get('Id') or 'close')
    body: dict[str, Any] = {
        'provider': f'collective2-{strategy_id}',
        'signal_id': f'c2-close-{strategy_id}-{signal_id}',
        'symbol': sym,
        'side': side,
        'asset_class': 'us_equity',
        'market': 'US_EQUITY',
        'sent_at_utc': now.isoformat(),
        'entry': entry,
        'stop': entry,
        'target': entry,
        'quantity': qty,
        'ttl_seconds': 30,
        'strategy_key': 'signal_copy',
    }
    return body, None


def _report_paths(root: Path) -> list[Path]:
    root = Path(root)
    return [
        root / 'providers' / 'signals' / _REPORT_NAME,
        root / 'reports' / 'providers' / 'signals' / _REPORT_NAME,
    ]


def load_active_order_report(root: Path) -> dict[str, Any] | None:
    for path in _report_paths(root):
        if not path.is_file():
            continue
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError, TypeError):
            continue
        if isinstance(payload, dict):
            return payload
    return None


def new_orders_for_adopted(
    report: dict[str, Any],
    approved_ids: set[str],
) -> list[tuple[str, dict[str, Any]]]:
    """Return (strategy_id, row) for new_or_changed rows on approved strategies only."""
    out: list[tuple[str, dict[str, Any]]] = []
    for row in report.get('new_or_changed') or []:
        if not isinstance(row, dict):
            continue
        sid = str(row.get('StrategyId') or '').strip()
        if sid not in approved_ids:
            continue
        out.append((sid, row))
    return out


def _dedupe_path(root: Path) -> Path:
    return root / 'intelligence' / _DEDUPE_NAME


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


def _c2_levels_skip_reason(exc: BaseException) -> str:
    msg = str(exc).strip() or type(exc).__name__
    return f'C2_LEVELS_INVALID:{msg}'


def persist_dedupe_ids(root: Path, ids: set[str]) -> None:
    path = _dedupe_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(ids)[-_DEDUPE_MAX:]
    path.write_text(
        json.dumps({'signal_ids': ordered}, indent=2),
        encoding='utf-8',
    )


def pending_path_for_signal(signal: dict[str, Any], queue_dir: Path) -> Path:
    stem = str(signal['signal_id']).replace('/', '_')[:100]
    return queue_dir / f'{stem}.json'


def enqueue_pending(signal: dict[str, Any], queue_dir: Path | None = None) -> Path:
    queue_dir = queue_dir or _QUEUE_DIR
    queue_dir.mkdir(parents=True, exist_ok=True)
    path = pending_path_for_signal(signal, queue_dir)
    path.write_text(json.dumps(signal, indent=2), encoding='utf-8')
    return path


def _status_path(root: Path) -> Path:
    return root / 'intelligence' / _STATUS_NAME


def persist_run_status(root: Path, result: dict[str, Any]) -> None:
    path = _status_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        **result,
        'recorded_at_utc': datetime.now(timezone.utc).isoformat(),
    }
    path.write_text(json.dumps(payload, indent=2), encoding='utf-8')


def load_run_status(root: Path) -> dict[str, Any] | None:
    path = _status_path(root)
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    return payload if isinstance(payload, dict) else None


def default_ledger_conn_factory():
    if not os.environ.get('LEDGER_DATABASE_URL', '').strip():
        return None
    from ledger_store import connect

    return connect


def demo_ingest_blocked_reason() -> str | None:
    if os.environ.get('LIVE_TRADING_ENABLED', 'false').lower() != 'false':
        return 'LIVE_TRADING_DISABLED_REQUIRED'
    flags = fetch_control_flags()
    if flags.get('kill_switch_on') is True:
        return 'KILL_SWITCH'
    if flags.get('demo_operation_on') is not True:
        return 'DEMO_OPERATION_OFF'
    secret = os.environ.get('SIGNAL_COPY_SECRET', '')
    if len(secret) < 24:
        return 'SIGNAL_COPY_SECRET_MISSING'
    return None


def run_once(
    root: Path,
    *,
    conn_factory=None,
    dry_run: bool = True,
    queue_dir: Path | None = None,
    now: datetime | None = None,
    bars_fn=None,
) -> dict[str, Any]:
    queue_dir = queue_dir or _QUEUE_DIR
    blocked = demo_ingest_blocked_reason()
    if blocked:
        return {
            'status': 'BLOCKED',
            'reject_code': blocked,
            'orders_sent': 0,
            'execution_authorized': execution_authorized(),
            'enqueued': 0,
        }
    approved = set(resolve_c2_paper_copy_approved_ids(root, conn_factory))
    if not approved:
        return {
            'status': 'OK',
            'mode': 'C2_DEMO_INGEST',
            'orders_sent': 0,
            'execution_authorized': execution_authorized(),
            'enqueued': 0,
            'approved_ids': [],
            'note': 'no_pearl_adopted_c2_ids',
        }
    report = load_active_order_report(root)
    if not report:
        return {
            'status': 'OK',
            'mode': 'C2_DEMO_INGEST',
            'orders_sent': 0,
            'execution_authorized': execution_authorized(),
            'enqueued': 0,
            'approved_ids': sorted(approved, key=lambda x: int(x) if str(x).isdigit() else x),
            'note': 'no_active_orders_report',
        }
    secret = os.environ['SIGNAL_COPY_SECRET']
    stamp = now or datetime.now(timezone.utc)
    enqueued = 0
    skipped: list[dict[str, str]] = []
    dedupe = load_dedupe_ids(root)
    for sid, row in new_orders_for_adopted(report, approved):
        body, err = map_c2_active_order_to_ticket(row, strategy_id=sid, now=now)
        if err or body is None:
            skipped.append({'strategy_id': sid, 'reason': err or 'MAP_FAILED'})
            continue
        signal_id = str(body['signal_id'])
        pending_path = pending_path_for_signal(body, queue_dir)
        if signal_id in dedupe or pending_path.is_file():
            skipped.append({'strategy_id': sid, 'reason': 'ALREADY_QUEUED'})
            continue
        try:
            body = sign_c2_entry_ticket(
                body,
                secret,
                root,
                now=stamp,
                bars_fn=bars_fn,
            )
        except Exception as exc:
            skipped.append({'strategy_id': sid, 'reason': _c2_levels_skip_reason(exc)})
            continue
        if dry_run:
            skipped.append({'strategy_id': sid, 'reason': 'DRY_RUN'})
            continue
        enqueue_pending(body, queue_dir)
        dedupe.add(signal_id)
        enqueued += 1
        persist_dedupe_ids(root, dedupe)
    active_n = len(report.get('records') or []) if isinstance(report.get('records'), list) else 0
    new_n = len(report.get('new_or_changed') or []) if isinstance(report.get('new_or_changed'), list) else 0
    note = None
    if enqueued == 0:
        feed_note = str(report.get('note') or '')
        if feed_note.startswith('C2_API_') or feed_note.startswith('C2_FEED_'):
            note = feed_note
        elif new_n == 0:
            note = 'no_new_or_changed_c2_orders'
        else:
            note = 'c2_map_or_queue_skipped'
    return {
        'status': 'OK',
        'mode': 'C2_DEMO_INGEST',
        'orders_sent': 0,
        'execution_authorized': execution_authorized(),
        'enqueued': enqueued,
        'skipped': skipped,
        'approved_ids': sorted(approved, key=lambda x: int(x) if x.isdigit() else x),
        'active_orders_count': active_n,
        'new_or_changed_count': new_n,
        'report_as_of': report.get('as_of'),
        'note': note,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Enqueue adopted Collective2 active-order changes to TV pending (N65)',
    )
    parser.add_argument('--root', default=os.environ.get('DASHBOARD_ROOT', '/app/reports'))
    parser.add_argument(
        '--submit',
        action='store_true',
        help='Write pending JSON files (tv-worker processes next)',
    )
    args = parser.parse_args()
    root = Path(args.root)
    result = run_once(
        root,
        dry_run=not args.submit,
        conn_factory=default_ledger_conn_factory(),
    )
    try:
        persist_run_status(root, result)
    except OSError:
        pass
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if result.get('status') == 'BLOCKED':
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())