"""Operational panel data: signals, performance, blocked-signal context. No broker calls."""
from __future__ import annotations

import json
import math
import os
import re
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Callable

GATE_A_REJECT_CODES = frozenset({
    'AUTH_FAILED', 'INVALID_SCHEMA', 'INVALID_PROVIDER', 'INVALID_SYMBOL',
    'EXPIRED_OR_FUTURE_SIGNAL', 'DUPLICATE_IGNORED',
})
ANCHOR_FIELD_BY_REJECT = {
    'MAX_POSITIONS': 'max_open_positions',
    'MAX_DAILY_LOSS': 'max_daily_loss_cents',
    'MAX_WEEKLY_LOSS': 'max_weekly_loss_cents',
    'LOSS_DAILY': 'max_daily_loss_cents',
    'LOSS_WEEKLY': 'max_weekly_loss_cents',
    'KILL_SWITCH': 'kill_switch_on',
}
EXCLUDED_PNL_ORDER_STATUSES = frozenset({
    'new', 'accepted', 'queued_intent', 'pending_new', 'pending_replace',
})
OPEN_ORDER_BROKER_STATUSES = frozenset({
    'new', 'accepted', 'pending_new', 'pending_replace', 'partially_filled',
})
PERFORMANCE_LABEL_GROSS = 'gross_unverified_costs'
SIGNAL_COPY_STRATEGY_KEY = 'signal_copy'
PROVENANCE_UNKNOWN_ORIGIN = 'origem desconhecida'
PROVENANCE_UNKNOWN_SIGNAL = 'sem vínculo com sinal'
INVENTORY_EMPTY_PT = 'Nenhum sinal neste inventário.'
PRODIGY_POOL_EMPTY_PT = 'Nenhum candidato de pesquisa no pool.'
_CANDIDATES_REFRESH_FILENAME = 'candidates-refresh-latest.json'


def _panel_json_value(value: Any) -> Any:
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return value
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        dt = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if type(value).__name__ == 'UUID':
        return str(value)
    if isinstance(value, (bytes, bytearray)):
        return bytes(value).decode('utf-8', errors='replace')
    return str(value)


def _sanitize_order_row(row: dict[str, Any]) -> dict[str, Any]:
    return {key: _panel_json_value(val) for key, val in row.items()}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding='utf-8').splitlines():
        try:
            item = json.loads(line)
            if isinstance(item, dict):
                rows.append(item)
        except (ValueError, TypeError):
            continue
    return rows


def tv_pending_queue_summary(root: Path, env: dict[str, str] | None = None) -> dict[str, Any]:
    """Count pending TV webhook JSON files (Gate A queue). No broker calls."""
    env = env or os.environ
    override = str(env.get('TV_QUEUE_DIR', '')).strip()
    if override:
        pending_dir = Path(override)
    else:
        candidates = [
            Path(root) / 'reports' / 'webhooks' / 'pending',
            Path(root) / 'webhooks' / 'pending',
        ]
        pending_dir = next((p for p in candidates if p.is_dir()), candidates[0])
    if not pending_dir.is_dir():
        return {'pending_count': 0, 'path': str(pending_dir), 'exists': False}
    return {
        'pending_count': len(list(pending_dir.glob('*.json'))),
        'path': str(pending_dir),
        'exists': True,
    }


def signal_destination_counts(signals: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {'blocked': 0, 'queue': 0, 'order': 0}
    for row in signals:
        if not isinstance(row, dict):
            continue
        dest = str(row.get('destination') or '').lower()
        if dest in counts:
            counts[dest] += 1
    return counts


def order_status_counts(open_orders: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in open_orders:
        if not isinstance(row, dict):
            continue
        status = str(row.get('status') or row.get('paper_status') or 'unknown')
        counts[status] = counts.get(status, 0) + 1
    return counts


def ledger_paper_queue_summary(conn_factory: Callable[..., Any] | None) -> dict[str, Any]:
    if conn_factory is None or not os.environ.get('LEDGER_DATABASE_URL', '').strip():
        return {'ledger_connected': False}
    try:
        from ledger_reconcile import ledger_snapshot

        snap = ledger_snapshot(conn_factory)
    except Exception:
        return {'ledger_connected': False}
    if not isinstance(snap, dict) or snap.get('status') == 'LEDGER_UNAVAILABLE':
        return {'ledger_connected': False}
    return {
        'ledger_connected': True,
        'paper_queued_intent': int(snap.get('paper_queued_intent') or 0),
        'paper_fills': int(snap.get('paper_fills') or 0),
        'paper_orders_total': int(snap.get('paper_orders') or 0),
    }


def build_paper_observability(
    root: Path,
    signals: list[dict[str, Any]],
    *,
    flags: dict[str, Any] | None = None,
    copy: dict[str, Any] | None = None,
    open_orders: list[dict[str, Any]] | None = None,
    conn_factory: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    copy = copy or {}
    orders = open_orders or []
    loop = copy.get('demo_loop_status') if isinstance(copy.get('demo_loop_status'), dict) else None
    status_counts = order_status_counts(orders)
    return {
        'demo_operation_on': flags.get('demo_operation_on') is True if flags else False,
        'kill_switch_on': flags.get('kill_switch_on') is True if flags else False,
        'tv_queue': tv_pending_queue_summary(root),
        'signal_destinations': signal_destination_counts(signals),
        'open_orders_count': len(orders),
        'open_order_status_counts': status_counts,
        'ledger': ledger_paper_queue_summary(conn_factory),
        'demo_loop_status': loop,
    }


def build_demo_operational_status(
    *,
    flags: dict[str, Any] | None,
    copy: dict[str, Any] | None,
    paper_obs: dict[str, Any] | None,
) -> dict[str, Any]:
    """Honest demo/paper readiness: internal path vs external C2 API blockers."""
    copy = copy or {}
    flags = flags or {}
    paper_obs = paper_obs or {}
    internal_issues: list[str] = []
    external: list[str] = []
    demo_on = (
        flags.get('demo_operation_on') is True
        or paper_obs.get('demo_operation_on') is True
    )
    if not demo_on:
        internal_issues.append('demo_operation_off')
    if flags.get('kill_switch_on') is True or paper_obs.get('kill_switch_on') is True:
        internal_issues.append('kill_switch_on')
    pre = copy.get('preapproval') if isinstance(copy.get('preapproval'), dict) else {}
    n_adopted = len(pre.get('adopted_queue') or []) if isinstance(pre, dict) else 0
    loop = copy.get('demo_loop_status') if isinstance(copy.get('demo_loop_status'), dict) else {}
    approved = loop.get('approved_ids') if isinstance(loop.get('approved_ids'), list) else []
    if n_adopted < 1 and len(approved) < 1:
        internal_issues.append('no_pearl_adoption')
    snap = copy.get('c2_active_orders_snapshot')
    if not isinstance(snap, dict):
        internal_issues.append('no_c2_active_snapshot')
    else:
        note = str(snap.get('note') or '').strip()
        if note.startswith('C2_API_') or note.startswith('C2_FEED_'):
            external.append(note)
    ledger = paper_obs.get('ledger') if isinstance(paper_obs.get('ledger'), dict) else {}
    if not ledger.get('ledger_connected'):
        internal_issues.append('ledger_unavailable')
    internal_ok = not internal_issues
    c2_poll_ok = internal_ok and not external
    if internal_ok and external:
        headline = (
            'Demo operacional (paper): pérola e laços OK. '
            'Collective2 API bloqueada — poll de ordens C2 indisponível até chave/conta C2 válida. '
            'TradingView/ledger continuam no fluxo documentado. Live desligado.'
        )
        level = 'ok_with_external'
    elif internal_ok:
        headline = 'Demo operacional OK (paper, live desligado).'
        level = 'ok'
    else:
        headline = 'Demo não operacional: ' + ', '.join(internal_issues)
        level = 'blocked'
    return {
        'level': level,
        'internal_ok': internal_ok,
        'c2_poll_ok': c2_poll_ok,
        'internal_issues': internal_issues,
        'external_blockers': external,
        'headline_pt': headline,
        'as_of': datetime.now(timezone.utc).isoformat(),
    }


def signal_destination(
    *,
    event_status: str | None,
    reject_code: str | None = None,
    paper_status: str | None = None,
    gateway_status: str | None = None,
) -> str:
    if reject_code or (event_status or '').lower() == 'rejected':
        return 'blocked'
    if paper_status in EXCLUDED_PNL_ORDER_STATUSES or gateway_status == 'QUEUED':
        return 'queue'
    if paper_status in ('filled', 'partially_filled', 'MONITORED'):
        return 'order'
    if (event_status or '').lower() == 'accepted':
        return 'queue'
    return 'blocked'


def classify_gate(reject_code: str | None, *, has_risk_row: bool = False) -> str | None:
    if not reject_code:
        return None
    if reject_code in GATE_A_REJECT_CODES or not has_risk_row:
        return 'gate_a'
    return 'gate_b'


def blocked_context(reject_code: str | None, flags: dict[str, Any] | None) -> dict[str, Any] | None:
    if not reject_code:
        return None
    flags = flags or {}
    anchor_field = ANCHOR_FIELD_BY_REJECT.get(reject_code)
    gate = classify_gate(reject_code, has_risk_row=anchor_field is not None)
    ctx: dict[str, Any] = {'gate': gate, 'reject_code': reject_code}
    if anchor_field and anchor_field in flags:
        ctx['anchor_field'] = anchor_field
        ctx['anchor_value'] = flags[anchor_field]
    elif reject_code == 'KILL_SWITCH':
        ctx['anchor_field'] = 'kill_switch_on'
        ctx['anchor_value'] = flags.get('kill_switch_on', True)
    return ctx


def normalize_signal_row(
    row: dict[str, Any],
    *,
    flags: dict[str, Any] | None = None,
    paper_status: str | None = None,
) -> dict[str, Any]:
    reject = row.get('reject_code')
    dest = signal_destination(
        event_status=str(row.get('status') or ''),
        reject_code=str(reject) if reject else None,
        paper_status=paper_status,
        gateway_status=row.get('gateway_status'),
    )
    out = {
        'origin': row.get('source') or row.get('provider') or 'unknown',
        'symbol': row.get('symbol'),
        'market': row.get('market') or 'US_EQUITY',
        'destination': dest,
        'reject_reason': reject or row.get('reason'),
        'received_at': row.get('received_at') or row.get('at'),
        'is_fill': False,
        'label': 'signal_event_not_fill',
    }
    if dest == 'blocked':
        ctx = blocked_context(str(reject) if reject else 'BLOCKED', flags)
        if ctx:
            out['block_detail'] = ctx
    return out


def signals_from_reports(root: Path, *, limit: int = 50) -> list[dict[str, Any]]:
    root = Path(root)
    rows = read_jsonl(root / 'webhooks' / 'journal.jsonl')
    items: list[dict[str, Any]] = []
    for row in reversed(rows[-limit:]):
        payload = row.get('payload') if isinstance(row.get('payload'), dict) else row
        result = row.get('result') if isinstance(row.get('result'), dict) else {}
        merged = {
            'source': payload.get('provider') or 'tradingview',
            'symbol': payload.get('symbol'),
            'market': payload.get('market') or 'US_EQUITY',
            'status': result.get('status') or row.get('status') or 'received',
            'reject_code': result.get('reject_code') or result.get('reason'),
            'received_at': row.get('received_at') or row.get('ts'),
            'gateway_status': result.get('status'),
        }
        items.append(normalize_signal_row(merged))
    return list(reversed(items))


def prodigy_copied_signals(root: Path) -> list[dict[str, Any]]:
    root = Path(root)
    copied: list[dict[str, Any]] = []
    for row in read_jsonl(root / 'evolution' / 'decisions.jsonl'):
        if row.get('kind') != 'signal_copy':
            continue
        copied.append({
            'provider': row.get('provider'),
            'symbol': row.get('symbol'),
            'signal_id': row.get('signal_id'),
            'label': 'research_copy_not_order_auth',
        })
    return copied[-20:]


def _decimal_sum(values: list[Decimal]) -> str | None:
    if not values:
        return None
    return str(sum(values, Decimal(0)))


def latest_monitored_snapshots(root: Path) -> dict[str, dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    for snap in read_jsonl(Path(root) / 'paper' / 'order-snapshots.jsonl'):
        key = snap.get('client_order_id')
        if key and snap.get('status') == 'MONITORED':
            latest[key] = snap
    return latest


def _snap_qtys(snap: dict[str, Any]) -> tuple[Decimal, Decimal] | None:
    try:
        entry = Decimal(str(snap.get('entry_qty') or 0))
        raw_remaining = snap.get('remaining_qty')
        remaining = Decimal(str(entry if raw_remaining is None else raw_remaining))
        return entry, remaining
    except (InvalidOperation, TypeError):
        return None


def snapshot_is_confirmed_fill(snap: dict[str, Any]) -> bool:
    if str(snap.get('paper_status') or '') == 'queued_intent':
        return False
    broker_status = str(snap.get('broker_status') or snap.get('alpaca_status') or '').lower()
    if broker_status in EXCLUDED_PNL_ORDER_STATUSES:
        return False
    qtys = _snap_qtys(snap)
    if qtys is None:
        return False
    entry, remaining = qtys
    if entry <= 0 or remaining != 0:
        return False
    return bool(snap.get('broker_fill_confirmed') or snap.get('fill_qty'))


def snapshot_is_open_order(snap: dict[str, Any]) -> bool:
    if snapshot_is_confirmed_fill(snap):
        return False
    if str(snap.get('paper_status') or '') == 'queued_intent':
        return True
    qtys = _snap_qtys(snap)
    if qtys is None:
        return False
    entry, remaining = qtys
    if entry > 0 and remaining > 0:
        return True
    broker_status = str(snap.get('broker_status') or snap.get('alpaca_status') or '').lower()
    return broker_status in OPEN_ORDER_BROKER_STATUSES


def _signal_orders_overlay_by_client_id(root: Path) -> dict[str, dict[str, Any]]:
    by_cid: dict[str, dict[str, Any]] = {}
    for rel in ('paper/signal-orders.jsonl', 'reports/paper/signal-orders.jsonl'):
        for row in read_jsonl(Path(root) / rel):
            cid = row.get('client_order_id')
            if not cid:
                continue
            entry: dict[str, Any] = {}
            if row.get('signal_id') is not None:
                entry['signal_id'] = row['signal_id']
            if row.get('provider') is not None:
                entry['provider'] = row['provider']
            if entry:
                by_cid[str(cid)] = entry
    return by_cid


def _apply_ticket_overlay(row: dict[str, Any], overlay: dict[str, dict[str, Any]]) -> None:
    cid = str(row.get('client_order_id') or '')
    journal = overlay.get(cid) or {}
    if journal.get('signal_id') is not None:
        row['signal_id'] = journal['signal_id']
    if row.get('provenance_status') != 'linked' and journal.get('provider'):
        row['origin'] = journal['provider']
        row['provenance_status'] = 'linked'


def _finalize_order_provenance(row: dict[str, Any]) -> dict[str, Any]:
    status = row.get('provenance_status')
    if status != 'linked':
        row['provenance_status'] = 'unknown'
        if not row.get('origin') or row.get('origin') == 'unknown':
            row['origin'] = PROVENANCE_UNKNOWN_ORIGIN
    if not row.get('signal_id'):
        row['signal_link_notice'] = PROVENANCE_UNKNOWN_SIGNAL
    return row


def _decorate_order_rows(
    rows: list[dict[str, Any]],
    overlay: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        _apply_ticket_overlay(item, overlay)
        out.append(_finalize_order_provenance(item))
    return out


def order_row_from_snapshot(snap: dict[str, Any], *, history: bool = False) -> dict[str, Any]:
    row: dict[str, Any] = {
        'client_order_id': snap.get('client_order_id'),
        'symbol': snap.get('symbol'),
        'side': snap.get('side'),
        'status': snap.get('status'),
        'broker_status': snap.get('broker_status') or snap.get('alpaca_status'),
        'paper_status': snap.get('paper_status'),
        'entry_qty': snap.get('entry_qty'),
        'remaining_qty': snap.get('remaining_qty'),
        'strategy_key': snap.get('strategy_key'),
        'broker_order_id': snap.get('broker_order_id'),
        'market': snap.get('market') or 'US_EQUITY',
    }
    if snap.get('origin'):
        row['origin'] = snap.get('origin')
        row['provenance_status'] = 'linked'
    if snap.get('signal_id'):
        row['signal_id'] = snap.get('signal_id')
    if history:
        row['realized_gross_pnl_usd'] = snap.get('realized_gross_pnl_usd')
        row['pnl_label'] = PERFORMANCE_LABEL_GROSS
        row['broker_fill_confirmed'] = snap.get('broker_fill_confirmed')
    return _sanitize_order_row(row)


def open_orders_from_snapshots(root: Path) -> list[dict[str, Any]]:
    overlay = _signal_orders_overlay_by_client_id(root)
    rows = [
        order_row_from_snapshot(snap)
        for snap in latest_monitored_snapshots(root).values()
        if snapshot_is_open_order(snap)
    ]
    rows = _decorate_order_rows(rows, overlay)
    return sorted(rows, key=lambda item: str(item.get('symbol') or ''))


def order_history_from_snapshots(root: Path) -> list[dict[str, Any]]:
    overlay = _signal_orders_overlay_by_client_id(root)
    rows = [
        order_row_from_snapshot(snap, history=True)
        for snap in latest_monitored_snapshots(root).values()
        if snapshot_is_confirmed_fill(snap)
    ]
    rows = _decorate_order_rows(rows, overlay)
    return sorted(rows, key=lambda item: str(item.get('symbol') or ''))


def _ledger_open_order_row(
    cid: Any,
    symbol: Any,
    side: Any,
    status: Any,
    qty: Any,
    broker_id: Any,
    strategy_key: Any,
    signal_source: Any = None,
    signal_event_id: Any = None,
) -> dict[str, Any]:
    row: dict[str, Any] = {
        'client_order_id': cid,
        'symbol': symbol,
        'side': side,
        'status': status,
        'entry_qty': qty,
        'remaining_qty': qty,
        'broker_order_id': broker_id,
        'strategy_key': strategy_key,
        'market': 'US_EQUITY',
    }
    if signal_source and signal_event_id:
        row['origin'] = signal_source
        row['signal_event_id'] = signal_event_id
        row['provenance_status'] = 'linked'
    return _sanitize_order_row(row)


def open_orders_from_ledger(conn_factory: Callable[..., Any]) -> list[dict[str, Any]] | None:
    try:
        with conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    'SELECT po.client_order_id, po.symbol, po.side, po.status, po.qty, '
                    'po.broker_order_id, rd.strategy_key, se.source, se.id '
                    'FROM paper_orders po '
                    'JOIN risk_decisions rd ON rd.id = po.risk_decision_id AND rd.deleted_at IS NULL '
                    'LEFT JOIN signal_events se ON se.id = rd.signal_event_id AND se.deleted_at IS NULL '
                    'WHERE po.deleted_at IS NULL AND po.status != %s '
                    'ORDER BY po.created_at DESC LIMIT 100',
                    ('filled',),
                )
                fetched = cur.fetchall()
        if not fetched:
            return None
        rows = [
            _ledger_open_order_row(
                cid, symbol, side, status, qty, broker_id, strategy_key, signal_source, signal_event_id,
            )
            for cid, symbol, side, status, qty, broker_id, strategy_key, signal_source, signal_event_id in fetched
            if str(status) != 'filled'
        ]
        return rows or None
    except Exception:
        return None


def _ledger_history_row(
    cid: Any,
    symbol: Any,
    side: Any,
    status: Any,
    broker_id: Any,
    strategy_key: Any,
    qty: Any,
    cents: Any,
    filled_at: Any,
    signal_source: Any = None,
    signal_event_id: Any = None,
) -> dict[str, Any] | None:
    if str(status) in EXCLUDED_PNL_ORDER_STATUSES:
        return None
    gross = None
    if cents is not None:
        gross = str(Decimal(cents) / Decimal(100))
    row: dict[str, Any] = {
        'client_order_id': cid,
        'symbol': symbol,
        'side': side,
        'status': status,
        'broker_order_id': broker_id,
        'strategy_key': strategy_key,
        'entry_qty': qty,
        'remaining_qty': 0,
        'realized_gross_pnl_usd': gross,
        'pnl_label': PERFORMANCE_LABEL_GROSS,
        'broker_fill_confirmed': True,
        'filled_at': filled_at,
        'market': 'US_EQUITY',
    }
    if signal_source and signal_event_id:
        row['origin'] = signal_source
        row['signal_event_id'] = signal_event_id
        row['provenance_status'] = 'linked'
    return _sanitize_order_row(row)


def order_history_from_ledger(conn_factory: Callable[..., Any]) -> list[dict[str, Any]] | None:
    try:
        with conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    'SELECT po.client_order_id, po.symbol, po.side, po.status, po.broker_order_id, '
                    'rd.strategy_key, pf.qty, le.amount_cents, pf.filled_at, se.source, se.id '
                    'FROM paper_fills pf '
                    'JOIN paper_orders po ON po.id = pf.paper_order_id AND po.deleted_at IS NULL '
                    'JOIN risk_decisions rd ON rd.id = po.risk_decision_id AND rd.deleted_at IS NULL '
                    'LEFT JOIN signal_events se ON se.id = rd.signal_event_id AND se.deleted_at IS NULL '
                    'JOIN ledger_entries le ON le.paper_fill_id = pf.id AND le.deleted_at IS NULL '
                    "WHERE pf.deleted_at IS NULL AND le.kind = %s AND po.status NOT IN %s "
                    'ORDER BY pf.filled_at DESC NULLS LAST LIMIT 100',
                    ('fill', tuple(EXCLUDED_PNL_ORDER_STATUSES)),
                )
                fetched = cur.fetchall()
        if not fetched:
            return None
        rows: list[dict[str, Any]] = []
        for row in fetched:
            item = _ledger_history_row(*row)
            if item is not None:
                rows.append(item)
        return rows or None
    except Exception:
        return None


def load_panel_open_orders(root: Path, conn_factory: Callable[..., Any] | None) -> list[dict[str, Any]]:
    overlay = _signal_orders_overlay_by_client_id(root)
    if conn_factory is not None:
        try:
            from_db = open_orders_from_ledger(conn_factory)
            if from_db:
                return _decorate_order_rows(from_db, overlay)
        except Exception:
            pass
    try:
        return open_orders_from_snapshots(root)
    except Exception:
        return []


def load_panel_order_history(root: Path, conn_factory: Callable[..., Any] | None) -> list[dict[str, Any]]:
    overlay = _signal_orders_overlay_by_client_id(root)
    if conn_factory is not None:
        try:
            from_db = order_history_from_ledger(conn_factory)
            if from_db:
                return _decorate_order_rows(from_db, overlay)
        except Exception:
            pass
    try:
        return order_history_from_snapshots(root)
    except Exception:
        return []


def performance_from_snapshots(root: Path) -> dict[str, Any]:
    root = Path(root)
    snaps = read_jsonl(root / 'paper' / 'order-snapshots.jsonl')
    latest: dict[str, dict[str, Any]] = {}
    for snap in snaps:
        key = snap.get('client_order_id')
        if key and snap.get('status') == 'MONITORED':
            latest[key] = snap
    by_strategy: dict[str, Decimal] = {}
    total = Decimal(0)
    counted = 0
    for snap in latest.values():
        broker_status = str(snap.get('broker_status') or snap.get('alpaca_status') or '').lower()
        if broker_status in EXCLUDED_PNL_ORDER_STATUSES:
            continue
        try:
            entry = Decimal(str(snap.get('entry_qty') or 0))
            raw_remaining = snap.get('remaining_qty')
            remaining = Decimal(str(entry if raw_remaining is None else raw_remaining))
        except (InvalidOperation, TypeError):
            continue
        if entry <= 0 or remaining != 0:
            continue
        if not snap.get('broker_fill_confirmed') and not snap.get('fill_qty'):
            continue
        try:
            pnl = Decimal(str(snap['realized_gross_pnl_usd']))
        except (InvalidOperation, KeyError, TypeError):
            continue
        strategy = str(snap.get('strategy_key') or 'unknown')
        by_strategy[strategy] = by_strategy.get(strategy, Decimal(0)) + pnl
        total += pnl
        counted += 1
    return {
        'schema_version': 'panel-performance-v1',
        'source': 'confirmed_fills_only',
        'total_gross_usd': str(total) if counted else None,
        'pnl_label': PERFORMANCE_LABEL_GROSS,
        'strategies': [
            {'strategy_key': key, 'gross_usd': str(val), 'pnl_label': PERFORMANCE_LABEL_GROSS}
            for key, val in sorted(by_strategy.items())
        ],
        'excluded_order_statuses': sorted(EXCLUDED_PNL_ORDER_STATUSES),
        'orders_included': counted,
    }


def performance_from_ledger(conn_factory: Callable[..., Any]) -> dict[str, Any] | None:
    try:
        with conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    'SELECT rd.strategy_key, le.amount_cents, po.status '
                    'FROM ledger_entries le '
                    'JOIN paper_fills pf ON pf.id = le.paper_fill_id AND pf.deleted_at IS NULL '
                    'JOIN paper_orders po ON po.id = pf.paper_order_id AND po.deleted_at IS NULL '
                    'JOIN risk_decisions rd ON rd.id = po.risk_decision_id AND rd.deleted_at IS NULL '
                    'WHERE le.deleted_at IS NULL AND le.kind = %s',
                    ('fill',),
                )
                rows = cur.fetchall()
    except Exception:
        return None
    by_strategy: dict[str, int] = {}
    total = 0
    counted = 0
    for strategy_key, amount_cents, status in rows:
        if str(status) in EXCLUDED_PNL_ORDER_STATUSES:
            continue
        cents = int(amount_cents or 0)
        key = str(strategy_key or 'unknown')
        by_strategy[key] = by_strategy.get(key, 0) + cents
        total += cents
        counted += 1
    return {
        'schema_version': 'panel-performance-v1',
        'source': 'ledger_confirmed_fills',
        'total_gross_brl_cents': total if counted else None,
        'pnl_label': PERFORMANCE_LABEL_GROSS,
        'strategies': [
            {
                'strategy_key': key,
                'gross_brl_cents': val,
                'pnl_label': PERFORMANCE_LABEL_GROSS,
            }
            for key, val in sorted(by_strategy.items())
        ],
        'excluded_order_statuses': sorted(EXCLUDED_PNL_ORDER_STATUSES),
        'orders_included': counted,
    }


def load_panel_signals(root: Path, conn_factory: Callable[..., Any] | None, flags: dict[str, Any] | None):
    from_db = []
    if conn_factory is not None:
        try:
            with conn_factory() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        'SELECT source, symbol, market, status, reject_code, received_at '
                        'FROM signal_events WHERE deleted_at IS NULL '
                        'ORDER BY received_at DESC LIMIT 50'
                    )
                    for source, symbol, market, status, reject_code, received_at in cur.fetchall():
                        from_db.append(
                            normalize_signal_row(
                                {
                                    'source': source,
                                    'symbol': symbol,
                                    'market': market,
                                    'status': status,
                                    'reject_code': reject_code,
                                    'received_at': received_at.isoformat()
                                    if isinstance(received_at, datetime)
                                    else received_at,
                                },
                                flags=flags,
                            )
                        )
        except Exception:
            from_db = []
    if from_db:
        return from_db
    return signals_from_reports(root)


_TIMESFM_RESEARCH_LABELS = frozenset({'research_tip', 'suggestion'})
_TIMESFM_NOTE_TO_REASON = {
    'TIMESFM_ENABLED off': 'modelo desligado neste ambiente.',
    'TIMESFM_CHECKPOINT unset': 'checkpoint não configurado.',
    'insufficient_context_series': 'série de contexto insuficiente.',
    'runtime_unavailable': 'modelo ou dependência ausente.',
}
def _operator_reason_from_note(note: str | None) -> str:
    raw = (note or '').strip()
    return _TIMESFM_NOTE_TO_REASON.get(raw, 'modelo ou dependência ausente.')


def _read_latest_daily_timesfm(root: Path) -> tuple[dict[str, Any], dict[str, Any]] | None:
    daily_dir = root / 'evolution' / 'daily'
    if not daily_dir.is_dir():
        return None
    daily_files = sorted(daily_dir.glob('*.json'), reverse=True)
    if not daily_files:
        return None
    try:
        payload = json.loads(daily_files[0].read_text(encoding='utf-8'))
    except (json.JSONDecodeError, OSError):
        return None
    timesfm = payload.get('timesfm')
    if not isinstance(timesfm, dict):
        return None
    return timesfm, payload


def _cheap_context_series(root: Path) -> list[float]:
    series: list[float] = []
    for row in read_jsonl(root / 'webhooks' / 'journal.jsonl'):
        res = row.get('result') if isinstance(row.get('result'), dict) else {}
        added = False
        for key in ('fill_qty', 'qty', 'score'):
            if key in res:
                try:
                    series.append(float(res[key]))
                    added = True
                except (TypeError, ValueError):
                    pass
                break
        if not added:
            series.append(float(len(series) + 1))
    return series[-64:]


def _sanitize_research_tip(tip: dict[str, Any]) -> dict[str, Any]:
    label = tip.get('label') or 'suggestion'
    if label not in _TIMESFM_RESEARCH_LABELS:
        label = 'suggestion'
    summary = tip.get('summary') or tip.get('note')
    return {
        'label': _panel_json_value(label),
        'kind': _panel_json_value(tip.get('kind')),
        'summary': _panel_json_value(summary),
        'execution_authorized': False,
        'paper_allowed': False,
        'orders_sent': _panel_json_value(tip.get('orders_sent', 0)),
    }


def _append_research_tips(
    dest: list[dict[str, Any]],
    seen: set[tuple[Any, Any]],
    rows: list[Any],
) -> None:
    for tip in rows:
        if not isinstance(tip, dict):
            continue
        if (tip.get('label') or '') not in _TIMESFM_RESEARCH_LABELS:
            continue
        sanitized = _sanitize_research_tip(tip)
        key = (sanitized.get('label'), sanitized.get('summary'))
        if key in seen:
            continue
        seen.add(key)
        dest.append(sanitized)


def _collect_research_tips(
    timesfm: dict[str, Any],
    daily_payload: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    tips: list[dict[str, Any]] = []
    seen: set[tuple[Any, Any]] = set()
    _append_research_tips(tips, seen, list(timesfm.get('tips') or []))
    if daily_payload:
        _append_research_tips(tips, seen, list(daily_payload.get('tips') or []))
    return tips


def _panel_timesfm_shape(
    *,
    status: str,
    note: str | None,
    tips: list[dict[str, Any]],
) -> dict[str, Any]:
    out: dict[str, Any] = {
        'timesfm_status': status,
        'tips': tips if status == 'OK' else [],
        'operator_reason': _operator_reason_from_note(note),
        'execution_authorized': False,
        'paper_allowed': False,
    }
    if note:
        out['note'] = _panel_json_value(note)
    return out


def _timesfm_journal_criteria_label(tfm: dict[str, Any]) -> str | None:
    stored = tfm.get('criteria_met') or tfm.get('count_label')
    if stored not in (None, ''):
        return str(stored)
    if tfm.get('criteria_error'):
        return None
    x_val, y_val = tfm.get('x'), tfm.get('y')
    if x_val is not None and y_val is not None:
        if x_val == 0 and y_val == 0 and tfm.get('y_total') is None:
            return None
        return f'{x_val}/{y_val}'
    y_total = tfm.get('y_total')
    z_na = tfm.get('z_na')
    if x_val is not None and y_total is not None and z_na is not None:
        return f'{x_val}/{y_total} ({z_na})'
    return None


def _timesfm_journal_annotations(root: Path, *, limit: int = 20) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    counts = {'concorda': 0, 'discorda': 0, 'neutro': 0, 'sem_previsao': 0}
    by_status: dict[str, dict[str, int]] = {'PAPER_SUBMITTED': dict(counts), 'other': dict(counts)}
    for row in reversed(read_jsonl(root / 'webhooks' / 'journal.jsonl')):
        result = row.get('result') if isinstance(row.get('result'), dict) else {}
        tfm = result.get('timesfm') if isinstance(result.get('timesfm'), dict) else None
        if not tfm:
            continue
        agreement = str(tfm.get('agreement') or 'sem_previsao')
        if agreement in counts:
            counts[agreement] += 1
        bucket = by_status['PAPER_SUBMITTED'] if result.get('status') == 'PAPER_SUBMITTED' else by_status['other']
        if agreement in bucket:
            bucket[agreement] += 1
        criteria_met = _timesfm_journal_criteria_label(tfm)
        rows.append({
            'at': _panel_json_value(row.get('at') or row.get('received_at')),
            'file_id': _panel_json_value(row.get('file_id')),
            'status': _panel_json_value(result.get('status')),
            'agreement': _panel_json_value(agreement),
            'criteria_met': _panel_json_value(criteria_met),
        })
        if len(rows) >= limit:
            break
    return rows, {'totals': counts, 'by_result_status': by_status}


def _timesfm_family_provider(provider: Any) -> bool:
    return str(provider or '') in ('timesfm', 'timesfm_manual')


def _execute_side_norm(side: Any) -> str:
    return 'sell' if str(side or '').lower() in ('sell', 'short') else 'buy'


def _ticket_key(body: dict[str, Any] | None) -> tuple[str, str] | None:
    if not body or not _timesfm_family_provider(body.get('provider')):
        return None
    sym = str(body.get('symbol') or '').upper()
    if not sym:
        return None
    return sym, _execute_side_norm(body.get('side'))


def _ticket_from_webhooks_file(wh: Path, file_id: str) -> dict[str, Any] | None:
    if not file_id:
        return None
    for sub in ('pending', 'processing', 'processed'):
        body = _panel_read_json(wh / sub / f'{file_id}.json')
        if body:
            return body
    record = _panel_read_json(wh / 'deferred' / f'{file_id}.json')
    if isinstance(record, dict):
        sig = record.get('signal')
        if isinstance(sig, dict):
            return sig
    return None


def _label_from_worker_result(result: dict[str, Any]) -> str | None:
    if not isinstance(result, dict):
        return None
    status = str(result.get('status') or '')
    if status == 'DEFERRED_UNTIL_OPEN':
        return 'adiada para abertura'
    if status == 'QUEUED' or result.get('mode') == 'PAPER_GATEWAY_QUEUE_ONLY':
        return 'na fila'
    if result.get('gate_b') == 'paper_allowed':
        return 'na fila'
    if status == 'BLOCKED':
        reasons = result.get('reasons') or []
        code = result.get('reject_code') or (reasons[0] if reasons else 'BLOCKED')
        return f'recusada: {code}'
    return None


def _apply_timesfm_ticket_label(
    index: dict[tuple[str, str], str],
    body: dict[str, Any] | None,
    label: str,
) -> None:
    key = _ticket_key(body)
    if key:
        index[key] = label


def build_timesfm_execute_situation_index(root: Path) -> dict[tuple[str, str], str]:
    root = Path(root)
    wh = root / 'webhooks'
    journal_rows = list(read_jsonl(wh / 'journal.jsonl'))
    journal_index: dict[tuple[str, str], str] = {}
    released_file_ids: set[str] = set()
    deferred_keys: dict[str, tuple[str, str]] = {}

    for row in journal_rows:
        event = str(row.get('event') or '')
        file_id = str(row.get('file_id') or '')
        if event in ('DEFERRED_RELEASED', 'DEFERRED_CLOSE_RELEASED', 'DEFERRED_DISCARDED'):
            if file_id:
                released_file_ids.add(file_id)
                key = deferred_keys.pop(file_id, None)
                if key and journal_index.get(key) == 'adiada para abertura':
                    if event == 'DEFERRED_DISCARDED':
                        journal_index[key] = f"recusada: {row.get('reason') or 'DEFERRED_DISCARDED'}"
                    else:
                        del journal_index[key]
            continue
        if event == 'DEFERRED_UNTIL_OPEN':
            sym = str(row.get('symbol') or '').upper()
            if sym and file_id not in released_file_ids:
                key = (sym, _execute_side_norm(row.get('side')))
                journal_index[key] = 'adiada para abertura'
                if file_id:
                    deferred_keys[file_id] = key
            continue
        result = row.get('result')
        if not isinstance(result, dict):
            continue
        ticket = _ticket_from_webhooks_file(wh, file_id)
        key = _ticket_key(ticket)
        if not key or file_id in released_file_ids:
            continue
        label = _label_from_worker_result(result)
        if label:
            journal_index[key] = label
            if label == 'adiada para abertura' and file_id:
                deferred_keys[file_id] = key
        else:
            journal_index.pop(key, None)

    index = dict(journal_index)
    defer = wh / 'deferred'
    if defer.is_dir():
        for path in defer.glob('*.json'):
            if path.stem in released_file_ids:
                continue
            record = _panel_read_json(path)
            sig = record.get('signal') if isinstance(record, dict) else None
            _apply_timesfm_ticket_label(index, sig, 'adiada para abertura')
    for sub in ('pending', 'processing'):
        folder = wh / sub
        if folder.is_dir():
            for path in folder.glob('*.json'):
                _apply_timesfm_ticket_label(index, _panel_read_json(path), 'na fila')
    return index


def timesfm_execute_situation_from_index(
    index: dict[tuple[str, str], str],
    *,
    symbol: str,
    side: str,
) -> str:
    return index.get((str(symbol).upper(), _execute_side_norm(side)), '—')


def timesfm_execute_situation(
    root: Path,
    *,
    symbol: str,
    side: str,
) -> str:
    return timesfm_execute_situation_from_index(
        build_timesfm_execute_situation_index(root),
        symbol=symbol,
        side=side,
    )


def _panel_read_json(path: Path) -> dict[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    return payload if isinstance(payload, dict) else None


def load_deferred_signals(root: Path) -> dict[str, Any]:
    root = Path(root)
    defer = root / 'webhooks' / 'deferred'
    discarded = root / 'webhooks' / 'deferred_discarded'
    pending: list[dict[str, Any]] = []
    if defer.is_dir():
        for path in sorted(defer.glob('*.json')):
            try:
                payload = json.loads(path.read_text(encoding='utf-8'))
            except (OSError, ValueError, TypeError):
                continue
            if not isinstance(payload, dict):
                continue
            sig = payload.get('signal') if isinstance(payload.get('signal'), dict) else {}
            pending.append(
                {
                    'file_id': _panel_json_value(payload.get('file_id')),
                    'symbol': _panel_json_value(sig.get('symbol')),
                    'side': _panel_json_value(sig.get('side')),
                    'provider': _panel_json_value(sig.get('provider')),
                    'deferred_at': _panel_json_value(payload.get('deferred_at')),
                    'defer_reason': _panel_json_value(payload.get('defer_reason')),
                    'kind': _panel_json_value(payload.get('kind')),
                    'outcome': _panel_json_value(payload.get('outcome') or 'pending'),
                }
            )
    last_discarded: dict[str, Any] | None = None
    if discarded.is_dir():
        files = sorted(discarded.glob('*.json'), key=lambda p: p.stat().st_mtime, reverse=True)
        if files:
            try:
                payload = json.loads(files[0].read_text(encoding='utf-8'))
            except (OSError, ValueError, TypeError):
                payload = None
            if isinstance(payload, dict):
                sig = payload.get('signal') if isinstance(payload.get('signal'), dict) else {}
                last_discarded = {
                    'symbol': _panel_json_value(sig.get('symbol')),
                    'side': _panel_json_value(sig.get('side')),
                    'reason': _panel_json_value(payload.get('discard_reason')),
                    'discarded_at': _panel_json_value(payload.get('discarded_at')),
                }
    return {'pending': pending, 'last_discarded': last_discarded}


def _timesfm_scan_extras(root: Path) -> dict[str, Any]:
    try:
        from timesfm_scan import (
            candidates as tfm_candidates,
            load_enqueue_latest,
            load_settings,
            load_snapshot,
        )
    except ImportError:
        return {
            'scan': None,
            'settings': None,
            'candidates': [],
            'enqueue_last': None,
            'annotations': [],
            'agreement_counts': {'totals': {}, 'by_result_status': {}},
        }
    settings = load_settings(root)
    scan = load_snapshot(root)
    cand = tfm_candidates(scan, settings, dashboard_root=root) if isinstance(scan, dict) else []
    annotations, agreement_counts = _timesfm_journal_annotations(root)
    operation = None
    try:
        from operation_params import load_settings as load_operation  # noqa: PLC0415

        operation = load_operation(root)
    except ImportError:
        operation = None
    return {
        'scan': scan,
        'settings': settings,
        'operation': operation,
        'candidates': cand,
        'enqueue_last': load_enqueue_latest(root),
        'annotations': annotations,
        'agreement_counts': agreement_counts,
        'dashboard_root': str(root),
    }


def load_panel_timesfm_summary(root: Path) -> dict[str, Any]:
    extras = _timesfm_scan_extras(root)
    settings = extras.get('settings') if isinstance(extras.get('settings'), dict) else {}
    scan = extras.get('scan') if isinstance(extras.get('scan'), dict) else None
    status = 'OK' if isinstance(scan, dict) and scan.get('status') == 'OK' else 'UNAVAILABLE'
    on = bool(settings.get('signal_source_on')) if isinstance(settings, dict) else False
    return {
        'timesfm_status': status,
        'settings': settings,
        'candidates': extras.get('candidates') or [],
        'signal_source_on': on,
    }


def load_panel_timesfm(root: Path) -> dict[str, Any]:
    root = Path(root)
    extras = _timesfm_scan_extras(root)
    latest = _read_latest_daily_timesfm(root)
    if latest is not None:
        timesfm, payload = latest
        status = str(timesfm.get('timesfm_status') or 'UNAVAILABLE')
        note = timesfm.get('note')
        note_str = str(note) if note is not None else None
        if status == 'OK':
            tips = _collect_research_tips(timesfm, payload)
        else:
            tips = []
        out = _panel_timesfm_shape(status=status, note=note_str, tips=tips)
    else:
        day = date.today().isoformat()
        try:
            from timesfm_context import build_timesfm_block
        except ImportError:
            out = _panel_timesfm_shape(status='UNAVAILABLE', note=None, tips=[])
        else:
            block = build_timesfm_block(day=day, context_values=_cheap_context_series(root))
            status = str(block.get('timesfm_status') or 'UNAVAILABLE')
            note = block.get('note')
            note_str = str(note) if note is not None else None
            tips = _collect_research_tips(block, None) if status == 'OK' else []
            out = _panel_timesfm_shape(status=status, note=note_str, tips=tips)
    scan = extras.get('scan') if isinstance(extras.get('scan'), dict) else None
    if isinstance(scan, dict) and scan.get('status') == 'OK':
        out['timesfm_status'] = 'OK'
    out.update(extras)
    return out


def load_panel_strategy_catalog(
    conn_factory: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    try:
        from strategy_catalog import NEVER_PAPER_KEYS, list_strategy_states

        rows = list_strategy_states(conn_factory=conn_factory)
    except ImportError:
        rows = None
        never_paper_keys: tuple[str, ...] = ()
    else:
        never_paper_keys = tuple(sorted(NEVER_PAPER_KEYS))
    if rows is None:
        return {'status': 'LEDGER_UNAVAILABLE', 'strategies': [], 'never_paper_keys': never_paper_keys}
    strategies: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        strategies.append(
            {
                'strategy_key': _panel_json_value(row.get('strategy_key')),
                'phase': _panel_json_value(row.get('phase')),
                'paper_allowed': bool(row.get('paper_allowed')),
                'promotion': _panel_json_value(row.get('promotion')),
            }
        )
    return {
        'status': 'OK',
        'strategies': strategies,
        'never_paper_keys': never_paper_keys,
        'note': 'Phase changes use the selector below; audit via trigger_changes.',
    }


def _is_signal_copy_row(row: dict[str, Any]) -> bool:
    return str(row.get('strategy_key') or '') == SIGNAL_COPY_STRATEGY_KEY


def _signal_copy_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row for row in rows if _is_signal_copy_row(row)]


def _copy_providers(research_copies: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    providers: list[dict[str, Any]] = []
    for row in research_copies:
        raw = row.get('provider')
        provider = str(raw).strip() if raw is not None else ''
        if not provider or provider in seen:
            continue
        seen.add(provider)
        providers.append({'provider': provider, 'label': 'research_only'})
    return providers


def _copy_performance_slice(perf: dict[str, Any] | None) -> dict[str, Any]:
    base = perf if isinstance(perf, dict) else {}
    strategies = _signal_copy_rows(base.get('strategies') or [])
    total: str | None = None
    if strategies:
        gross_vals: list[Decimal] = []
        for row in strategies:
            try:
                gross_vals.append(Decimal(str(row.get('gross_usd') or 0)))
            except (InvalidOperation, TypeError):
                continue
        total = _decimal_sum(gross_vals)
    return {
        'schema_version': base.get('schema_version'),
        'source': base.get('source'),
        'pnl_label': base.get('pnl_label') or PERFORMANCE_LABEL_GROSS,
        'strategies': strategies,
        'total_gross_usd': total,
        'orders_included': len(strategies) if strategies else 0,
        'excluded_order_statuses': base.get('excluded_order_statuses'),
    }


def _inventory_key(row: dict[str, Any]) -> str | None:
    if row.get('provenance_status') != 'linked':
        return None
    origin = str(row.get('origin') or '')
    sid = row.get('signal_id') or row.get('signal_event_id')
    if not origin or not sid:
        return None
    return f'{origin}|{sid}'


def _inventory_upsert(
    items_map: dict[str, dict[str, Any]],
    row: dict[str, Any],
) -> dict[str, Any] | None:
    key = _inventory_key(row)
    if key is None:
        return None
    if key not in items_map:
        items_map[key] = {
            'origin': row.get('origin'),
            'signal_id': row.get('signal_id'),
            'signal_event_id': row.get('signal_event_id'),
            'provenance_status': 'linked',
            'operating': 0,
            'fills_confirmed': 0,
            'gross_usd_total': None,
            'pnl_label': PERFORMANCE_LABEL_GROSS,
        }
    return items_map[key]


def _build_copy_inventory(
    operating: list[dict[str, Any]],
    history: list[dict[str, Any]],
) -> dict[str, Any]:
    items_map: dict[str, dict[str, Any]] = {}
    unknown_unlinked = 0
    for row in operating:
        if row.get('provenance_status') != 'linked':
            unknown_unlinked += 1
            continue
        entry = _inventory_upsert(items_map, row)
        if entry is None:
            unknown_unlinked += 1
            continue
        entry['operating'] += 1
    for row in history:
        if str(row.get('paper_status') or '') == 'queued_intent':
            continue
        if not row.get('broker_fill_confirmed') and row.get('realized_gross_pnl_usd') is None:
            continue
        if row.get('provenance_status') != 'linked':
            unknown_unlinked += 1
            continue
        entry = _inventory_upsert(items_map, row)
        if entry is None:
            unknown_unlinked += 1
            continue
        try:
            gross = Decimal(str(row.get('realized_gross_pnl_usd') or 0))
        except (InvalidOperation, TypeError):
            gross = Decimal(0)
        entry['fills_confirmed'] += 1
        prior = entry.get('gross_usd_total')
        try:
            prior_dec = Decimal(str(prior)) if prior is not None else Decimal(0)
        except (InvalidOperation, TypeError):
            prior_dec = Decimal(0)
        entry['gross_usd_total'] = str(prior_dec + gross)
    items = sorted(items_map.values(), key=lambda item: str(item.get('origin') or ''))
    return {
        'items': items,
        'unknown_unlinked_count': unknown_unlinked,
        'empty_label': INVENTORY_EMPTY_PT,
        'source': 'confirmed_fills_only',
        'pnl_label': PERFORMANCE_LABEL_GROSS,
    }


PREAPPROVAL_METRIC_KEYS = (
    'win_rate_pct',
    'shrunk_win_rate_pct',
    'profit_factor_reported',
    'reported_pnl_sum',
    'net_return_pct',
    'max_drawdown_pct',
    'prodigy_score',
    'score',
    'status',
    'eligible',
    'copy_approved',
)
PREAPPROVAL_METRICS_LABEL = 'research_only'
PLATFORM_EPIC_CLOSEOUT: dict[str, str] = {
    'campaign': 'PLATAFORMA-RESTRUCT',
    'status': 'closed',
    'closed_at': '2026-12-03',
    'note_pt': (
        'Épico PLATAFORMA-RESTRUCT entregue (#100–#103). '
        'Plataforma demo finalizada (#100–#108). '
        'Pérola (Feed) = sessão principal. ISS-025 marketplace e live em sprint à parte.'
    ),
}
_PREAPPROVAL_PLATFORMS = frozenset({'collective2', 'prodigy', 'tradingview'})


def _overlay_research_metrics(row: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(row, dict):
        return {}
    out: dict[str, Any] = {}
    for key in PREAPPROVAL_METRIC_KEYS:
        if key not in row:
            continue
        val = row[key]
        if val is None:
            continue
        out[key] = _panel_json_value(val)
    return out


def fetch_signal_provider_approvals(conn_factory: Callable[..., Any]) -> list[dict[str, Any]]:
    with conn_factory() as conn:
        with conn.cursor() as cur:
            cur.execute(
                'SELECT platform, provider_id, status, source, decided_at '
                'FROM signal_provider_approvals ORDER BY platform, provider_id'
            )
            rows = []
            for platform, provider_id, status, source, decided_at in cur.fetchall():
                rows.append(
                    {
                        'platform': platform,
                        'provider_id': provider_id,
                        'status': status,
                        'source': source,
                        'decided_at': decided_at.isoformat()
                        if isinstance(decided_at, datetime)
                        else decided_at,
                    }
                )
            return rows


def _is_pearl_numeric_c2_id(provider_id: str) -> bool:
    return bool(_C2_NAMED_ID_RE.match(str(provider_id or '').strip()))


def _write_signal_provider_approval_row(
    cur: Any, platform: str, provider_id: str, status: str
) -> None:
    cur.execute(
        '''
        INSERT INTO signal_provider_approvals (
            platform, provider_id, status, source, decided_at
        ) VALUES (%s, %s, %s, 'panel', now())
        ON CONFLICT (platform, provider_id) DO UPDATE SET
            status = EXCLUDED.status,
            source = 'panel',
            decided_at = now(),
            updated_at = now()
        ''',
        (platform, provider_id, status),
    )


def pearl_demo_adoption_active(
    ledger: dict[tuple[str, str], dict[str, Any]], provider_id: str
) -> bool:
    pid = str(provider_id or '').strip()
    if not _is_pearl_numeric_c2_id(pid):
        return False
    prod = ledger.get(('prodigy', pid)) or {}
    c2 = ledger.get(('collective2', pid)) or {}
    return prod.get('status') == 'approved' and c2.get('status') == 'approved'


def upsert_signal_provider_approval(
    conn_factory: Callable[..., Any],
    platform: str,
    provider_id: str,
    action: str,
) -> dict[str, Any]:
    plat = str(platform or '').strip().lower()
    pid = str(provider_id or '').strip()
    if plat not in _PREAPPROVAL_PLATFORMS or not pid:
        raise ValueError('INVALID_BODY')
    if plat == 'collective2' and not _C2_NAMED_ID_RE.match(pid):
        raise ValueError('INVALID_BODY')
    if action not in ('approve', 'reject'):
        raise ValueError('INVALID_BODY')
    status = 'approved' if action == 'approve' else 'rejected'
    mirror_c2 = plat == 'prodigy' and _is_pearl_numeric_c2_id(pid)
    with conn_factory() as conn:
        with conn.cursor() as cur:
            _write_signal_provider_approval_row(cur, plat, pid, status)
            if mirror_c2:
                _write_signal_provider_approval_row(cur, 'collective2', pid, status)
        conn.commit()
    adopted = pearl_demo_adoption_active(
        _provider_approval_map(conn_factory),
        pid,
    ) if mirror_c2 and action == 'approve' else False
    out: dict[str, Any] = {
        'platform': plat,
        'provider_id': pid,
        'status': status,
        'source': 'panel',
    }
    if mirror_c2:
        out['collective2_mirrored'] = True
        out['adopted_for_execution_demo'] = adopted
    return out


def _provider_approval_map(
    conn_factory: Callable[..., Any] | None,
) -> dict[tuple[str, str], dict[str, Any]]:
    if conn_factory is None:
        return {}
    try:
        rows = fetch_signal_provider_approvals(conn_factory)
    except Exception:
        return {}
    return {(str(r['platform']), str(r['provider_id'])): r for r in rows}


def _c2_seed_source_for_id(root: Path, provider_id: str) -> str:
    env_ids = set(_c2_approved_ids_from_env())
    if provider_id in env_ids:
        return 'seed_env'
    for path in _load_c2_allowlist_config_paths(root):
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError, TypeError):
            continue
        if not isinstance(payload, dict):
            continue
        if provider_id in _parse_numeric_ids(payload.get('approved_ids')):
            return 'seed_json'
    return 'seed_json'


def resolve_c2_paper_copy_approved_ids(
    root: Path,
    conn_factory: Callable[..., Any] | None,
) -> list[str]:
    seed = load_c2_paper_copy_approved_ids(root)
    ledger = _provider_approval_map(conn_factory)
    approved: set[str] = set()
    for (plat, pid), row in ledger.items():
        if plat == 'collective2' and row.get('status') == 'approved':
            approved.add(pid)
    pearl_ids: set[str] = set()
    for (plat, pid), _row in ledger.items():
        if pid in pearl_ids:
            continue
        pearl_ids.add(pid)
        if pearl_demo_adoption_active(ledger, pid):
            approved.add(pid)
    for pid in seed:
        key = ('collective2', pid)
        row = ledger.get(key)
        if row and row.get('status') == 'rejected':
            continue
        if row and row.get('status') == 'approved':
            continue
        if row and row.get('status') == 'pending':
            continue
        if row is None:
            approved.add(pid)
    return sorted(
        approved,
        key=lambda x: (not str(x).isdigit(), int(x) if str(x).isdigit() else 0, str(x)),
    )


def persist_candidates_refresh(root: Path, record: dict[str, Any]) -> None:
    intel = Path(root) / 'intelligence'
    intel.mkdir(parents=True, exist_ok=True)
    path = intel / _CANDIDATES_REFRESH_FILENAME
    path.write_text(json.dumps(record, indent=2), encoding='utf-8')


def load_candidates_refresh(root: Path) -> dict[str, Any] | None:
    path = Path(root) / 'intelligence' / _CANDIDATES_REFRESH_FILENAME
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    return payload if isinstance(payload, dict) else None


def _load_c2_research_rows(root: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for rel in (
        'intelligence/provider-research-top10-latest.json',
        'reports/intelligence/provider-research-top10-latest.json',
    ):
        path = Path(root) / rel
        if not path.is_file():
            path = _repo_config_root() / rel
        if not path.is_file():
            continue
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError, TypeError):
            continue
        if not isinstance(payload, dict):
            continue
        if payload.get('mode') == 'PRODIGY_RANK_RESEARCH_ONLY':
            continue
        for row in payload.get('top_10_research') or []:
            if isinstance(row, dict):
                rows.append(dict(row))
        if rows:
            break
    return rows


def _prodigy_rank_json_path(root: Path) -> Path | None:
    for candidate in (
        Path(root) / 'intelligence' / 'prodigy-top10-latest.json',
        _repo_config_root() / 'intelligence' / 'prodigy-top10-latest.json',
    ):
        if candidate.is_file():
            return candidate
    return None


def _read_prodigy_rank_payload(root: Path) -> dict[str, Any] | None:
    path = _prodigy_rank_json_path(root)
    if path is None:
        return None
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    if not isinstance(payload, dict) or payload.get('mode') != 'PRODIGY_RANK_RESEARCH_ONLY':
        return None
    return payload


def _load_prodigy_rank_provider_rows(root: Path) -> list[dict[str, Any]]:
    payload = _read_prodigy_rank_payload(root)
    if not payload:
        return []
    providers = payload.get('providers')
    if isinstance(providers, list) and providers:
        return [dict(row) for row in providers if isinstance(row, dict)]
    top = payload.get('top_10_research')
    if isinstance(top, list):
        return [dict(row) for row in top if isinstance(row, dict)]
    return []


def _load_prodigy_research_rows(root: Path) -> list[dict[str, Any]]:
    return _load_prodigy_rank_provider_rows(root)


def _providers_raw_dir(root: Path) -> Path:
    return Path(root) / 'providers' / 'raw'


_RAW_C2_IDS_CACHE: dict[str, tuple[int, list[str]]] = {}


def discover_c2_strategy_ids_from_raw(root: Path) -> list[str]:
    raw_dir = _providers_raw_dir(root)
    if not raw_dir.is_dir():
        return []
    cache_key = str(raw_dir)
    try:
        dir_mtime = raw_dir.stat().st_mtime_ns
    except OSError:
        dir_mtime = 0
    cached = _RAW_C2_IDS_CACHE.get(cache_key)
    if cached and cached[0] == dir_mtime:
        return list(cached[1])
    seen: set[str] = set()
    ids: list[str] = []
    try:
        with os.scandir(raw_dir) as it:
            for entry in it:
                if not entry.is_file():
                    continue
                name = entry.name
                if not name.endswith('_closed_trades.json'):
                    continue
                prefix = name.split('_', 1)[0]
                if not prefix.isdigit() or prefix in seen:
                    continue
                seen.add(prefix)
                ids.append(prefix)
    except OSError:
        ids = []
    ids = sorted(ids, key=int)
    _RAW_C2_IDS_CACHE[cache_key] = (dir_mtime, ids)
    return ids


def _prodigy_research_row_by_id(root: Path) -> dict[str, dict[str, Any]]:
    rows = _load_prodigy_research_rows(root)
    out: dict[str, dict[str, Any]] = {}
    for row in rows:
        pid = row.get('provider_id') or row.get('provider')
        if pid is not None:
            out[str(pid).strip()] = row
    return out


def _c2_scan_strategy_ids(root: Path) -> set[str]:
    for rel in (
        Path(root) / 'intelligence' / 'c2_search_strategies_latest.json',
        _providers_raw_dir(root) / 'c2_search_strategies_latest.json',
    ):
        if not rel.is_file():
            continue
        try:
            payload = json.loads(rel.read_text(encoding='utf-8'))
        except (OSError, ValueError, TypeError):
            continue
        raw = payload.get('raw') if isinstance(payload, dict) else {}
        if not isinstance(raw, dict):
            continue
        found: set[str] = set()
        for row in raw.get('Results') or []:
            if not isinstance(row, dict):
                continue
            sid = row.get('StrategyId')
            if sid is None:
                continue
            try:
                found.add(str(int(sid)))
            except (TypeError, ValueError):
                continue
        if found:
            return found
    return set()


def _c2_raw_closed_trades_results_empty(root: Path, provider_id: str) -> bool:
    path = _providers_raw_dir(root) / f'{provider_id}_closed_trades.json'
    if not path.is_file():
        return True
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return True
    raw = payload.get('raw') if isinstance(payload, dict) else {}
    results = raw.get('Results') if isinstance(raw, dict) else None
    return not results


def _unique_tradingview_origins(signals: list[dict[str, Any]]) -> list[str]:
    seen: set[str] = set()
    origins: list[str] = []
    for row in signals:
        if not isinstance(row, dict):
            continue
        source = str(row.get('source') or '').strip()
        if source and source.lower() != 'tradingview':
            continue
        origin = str(row.get('origin') or source).strip()
        if not origin or origin.lower() == 'unknown':
            continue
        key = origin.lower()
        if key in seen:
            continue
        seen.add(key)
        origins.append(origin)
    return sorted(origins, key=str.lower)


def _prodigy_young_subsection(root: Path) -> dict[str, Any]:
    from prodigy_rank import (
        PEARL_TOP_N,
        PRODIGY_YOUNG_MAX_DAYS,
        is_prodigy_young_candidate,
        pearl_sort_key,
    )

    rows = [
        dict(row)
        for row in _load_prodigy_rank_provider_rows(root)
        if is_prodigy_young_candidate(row)
    ]
    rows.sort(key=pearl_sort_key)
    queue: list[dict[str, Any]] = []
    for row in rows[: PEARL_TOP_N]:
        pid = str(row.get('provider_id') or row.get('provider') or '').strip()
        if not pid:
            continue
        queue.append(
            {
                'platform': 'prodigy',
                'provider_id': pid,
                'metrics': _overlay_research_metrics(row),
                'history_span_days': row.get('history_span_days'),
            }
        )
    return {
        'queue': queue,
        'metrics_label': PREAPPROVAL_METRICS_LABEL,
        'max_history_days': PRODIGY_YOUNG_MAX_DAYS,
    }


def _pearl_inbox_sort_key(item: dict[str, Any]) -> tuple[float, float, float, float]:
    from prodigy_rank import pearl_sort_key

    metrics = item.get('metrics') if isinstance(item.get('metrics'), dict) else {}
    return pearl_sort_key(metrics)


def _collapse_inbox_rows_by_provider(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One inbox row per provider_id; prefer prodigy over collective2 mirror."""
    by_pid: dict[str, dict[str, Any]] = {}
    for row in rows:
        pid = str(row.get('provider_id') or '').strip()
        if not pid:
            continue
        plat = str(row.get('platform') or '').lower()
        prior = by_pid.get(pid)
        if prior is None:
            by_pid[pid] = row
            continue
        if plat == 'prodigy':
            by_pid[pid] = row
        elif prior.get('platform') != 'prodigy':
            by_pid[pid] = row
    return list(by_pid.values())


def _inbox_research_candidate(row: dict[str, Any] | None) -> bool:
    """Feature 4 / 15d screen passed (rank job); broader than pearl hero filter."""
    if not isinstance(row, dict):
        return False
    return str(row.get('status') or '') == 'PRODIGY_CANDIDATE_RESEARCH'


def build_preapproval_queue(
    root: Path,
    conn_factory: Callable[..., Any] | None,
    signals: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    from prodigy_rank import PEARL_TOP_N, is_pearl_candidate

    ledger = _provider_approval_map(conn_factory)
    seen: set[tuple[str, str]] = set()
    queue: list[dict[str, Any]] = []

    def add(
        platform: str,
        provider_id: str,
        metrics_row: dict[str, Any] | None,
        *,
        seed: bool = False,
    ) -> None:
        pid = str(provider_id or '').strip()
        if not pid:
            return
        key = (platform, pid)
        if key in seen:
            return
        seen.add(key)
        row = ledger.get(key)
        if row:
            status = row['status']
            source = row['source']
        elif seed and platform == 'collective2':
            status = 'pending'
            source = _c2_seed_source_for_id(root, pid)
        else:
            status = 'pending'
            source = 'discovered'
        adopted_demo = (
            pearl_demo_adoption_active(ledger, pid)
            if platform in ('prodigy', 'collective2') and _is_pearl_numeric_c2_id(pid)
            else False
        )
        queue.append(
            {
                'platform': platform,
                'provider_id': pid,
                'status': status,
                'source': source,
                'metrics': _overlay_research_metrics(metrics_row or {}),
                'metrics_label': PREAPPROVAL_METRICS_LABEL,
                'adopted_for_execution_demo': adopted_demo,
            }
        )

    metrics_by_c2: dict[str, dict[str, Any]] = {}
    for row in _load_c2_research_rows(root):
        pid = row.get('provider_id') or row.get('provider')
        if pid is None:
            continue
        status = row.get('status')
        if status is not None and not _inbox_research_candidate(row):
            continue
        metrics_by_c2[str(pid).strip()] = row
        add('collective2', str(pid), row)

    for pid in load_c2_paper_copy_approved_ids(root):
        add('collective2', pid, metrics_by_c2.get(pid), seed=True)

    for row in _load_prodigy_research_rows(root):
        pid = row.get('provider') or row.get('provider_id')
        if pid is None:
            continue
        if not _inbox_research_candidate(row):
            continue
        add('prodigy', str(pid), row)

    sigs = signals if signals is not None else []
    from tradingview_ingest_research import origin_metrics as tv_origin_metrics

    for origin in _unique_tradingview_origins(sigs):
        add('tradingview', origin, tv_origin_metrics(sigs, origin))

    raw_c2_ids = discover_c2_strategy_ids_from_raw(root)
    eligible = list(queue)
    eligible.sort(key=_pearl_inbox_sort_key)
    inbox_rows = _collapse_inbox_rows_by_provider(eligible)
    for row in inbox_rows:
        pid = str(row.get('provider_id') or '').strip()
        if _is_pearl_numeric_c2_id(pid):
            row['adopted_for_execution_demo'] = pearl_demo_adoption_active(ledger, pid)
    inbox_rows.sort(key=_pearl_inbox_sort_key)
    pearl_queue = inbox_rows[:PEARL_TOP_N]
    adopted_queue = [row for row in inbox_rows if row.get('adopted_for_execution_demo')]
    adopted_ids = {str(r.get('provider_id')) for r in adopted_queue}
    candidate_queue = [
        row for row in inbox_rows if not row.get('adopted_for_execution_demo')
    ]
    young = _prodigy_young_subsection(root)
    young_seen = {(r.get('platform'), r.get('provider_id')) for r in candidate_queue}
    for item in young.get('queue') or []:
        pid = str(item.get('provider_id') or '').strip()
        if not pid:
            continue
        key = ('prodigy', pid)
        if key in young_seen or pid in adopted_ids:
            continue
        young_seen.add(key)
        candidate_queue.append(
            {
                'platform': 'prodigy',
                'provider_id': pid,
                'status': 'pending',
                'source': 'prodigy_young',
                'metrics': _overlay_research_metrics(
                    item.get('metrics') if isinstance(item.get('metrics'), dict) else {}
                ),
                'metrics_label': PREAPPROVAL_METRICS_LABEL,
                'adopted_for_execution_demo': False,
                'young_history_note': (
                    f'Histórico canônico curto ({item.get("history_span_days")} dias)'
                ),
            }
        )
    return {
        'queue': pearl_queue,
        'pearl_queue': pearl_queue,
        'eligible_queue': inbox_rows,
        'candidate_queue': candidate_queue,
        'adopted_queue': adopted_queue,
        'metrics_label': PREAPPROVAL_METRICS_LABEL,
        'prodigy_young': young,
        'discovery': {
            'pearl_cap': PEARL_TOP_N,
            'pearl_eligible_total': len(inbox_rows),
            'pearl_capped': len(inbox_rows) > PEARL_TOP_N,
            'collective2_raw_ids_on_disk': len(raw_c2_ids),
        },
    }


_C2_ALLOWLIST_FILENAME = 'c2_paper_copy_allowlist.json'
_C2_NAMED_ID_RE = re.compile(r'^\d+$')
_C2_SNAPSHOT_NOT_TICKET_PT = (
    'Instantâneo de ordens ativas — não é ticket nem autoriza execução.'
)


def _repo_config_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _load_c2_allowlist_config_paths(root: Path) -> list[Path]:
    paths: list[Path] = []
    for candidate in (
        Path(root) / 'config' / _C2_ALLOWLIST_FILENAME,
        _repo_config_root() / 'config' / _C2_ALLOWLIST_FILENAME,
    ):
        if candidate.is_file() and candidate not in paths:
            paths.append(candidate)
    return paths


def _parse_numeric_ids(values: Any) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    if not isinstance(values, list):
        return out
    for raw in values:
        text = str(raw).strip()
        if not _C2_NAMED_ID_RE.match(text) or text in seen:
            continue
        seen.add(text)
        out.append(text)
    return sorted(out, key=int)


def _c2_approved_ids_from_env() -> list[str]:
    raw = os.environ.get('C2_PAPER_COPY_APPROVED_IDS', '').strip()
    if not raw:
        return []
    parts = [p.strip() for p in raw.replace(';', ',').split(',')]
    return _parse_numeric_ids(parts)


def load_c2_paper_copy_approved_ids(root: Path) -> list[str]:
    """Named Collective2 strategy IDs approved for paper-copy (default empty)."""
    merged: list[str] = []
    seen: set[str] = set()
    for path in _load_c2_allowlist_config_paths(root):
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError, TypeError):
            continue
        if not isinstance(payload, dict):
            continue
        for item in _parse_numeric_ids(payload.get('approved_ids')):
            if item not in seen:
                seen.add(item)
                merged.append(item)
    for item in _c2_approved_ids_from_env():
        if item not in seen:
            seen.add(item)
            merged.append(item)
    return sorted(merged, key=int)


def _load_c2_research_candidates(root: Path) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for rel in (
        'intelligence/provider-research-top10-latest.json',
        'reports/intelligence/provider-research-top10-latest.json',
    ):
        path = Path(root) / rel
        if not path.is_file():
            path = _repo_config_root() / rel
        if not path.is_file():
            continue
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError, TypeError):
            continue
        if not isinstance(payload, dict):
            continue
        if payload.get('mode') == 'PRODIGY_RANK_RESEARCH_ONLY':
            continue
        top = payload.get('top_10_research') or []
        for row in top:
            if not isinstance(row, dict):
                continue
            pid = row.get('provider_id') or row.get('provider')
            if pid is None:
                continue
            pid_text = str(pid).strip()
            if not pid_text:
                continue
            item = {
                'provider_id': pid_text,
                'name': row.get('name') or pid_text,
                'label': 'research_only',
                'eligible_for_copy': False,
            }
            item.update(_overlay_research_metrics(row))
            candidates.append(item)
        if candidates:
            break
    return candidates


def _load_c2_active_orders_snapshot(root: Path) -> dict[str, Any] | None:
    for rel in (
        'reports/providers/signals/active-orders-latest.json',
        'providers/signals/active-orders-latest.json',
    ):
        path = Path(root) / rel
        if not path.is_file():
            continue
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError, TypeError):
            continue
        if not isinstance(payload, dict):
            continue
        return {
            'mode': payload.get('mode') or 'C2_ACTIVE_ORDERS_READ_ONLY',
            'as_of': payload.get('as_of'),
            'strategy_ids': payload.get('strategy_ids') or [],
            'active_orders_count': len(payload.get('records') or []),
            'execution_authorized': False,
            'not_a_ticket_label_pt': _C2_SNAPSHOT_NOT_TICKET_PT,
            'orders_sent': 0,
        }
    return None


def _is_collective2_order_row(row: dict[str, Any]) -> bool:
    origin = str(row.get('origin') or row.get('provider') or '').lower()
    if 'collective2' in origin or origin == 'c2':
        return True
    sk = str(row.get('strategy_key') or '').lower()
    return 'collective2' in sk or sk == 'c2'


def _collective2_operating_rows(
    open_orders: list[dict[str, Any]],
    order_history: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for source in (open_orders, order_history):
        for row in source:
            if not isinstance(row, dict) or not _is_collective2_order_row(row):
                continue
            key = str(row.get('client_order_id') or row.get('symbol') or '')
            if key in seen:
                continue
            seen.add(key)
            rows.append(dict(row))
    return rows


def _build_collective2_block(root: Path, approved_ids: list[str]) -> dict[str, Any]:
    subscribed = [
        {
            'provider_id': pid,
            'status': 'subscribed_named',
            'label': 'named_allowlist',
        }
        for pid in approved_ids
    ]
    return {
        'approved_ids': list(approved_ids),
        'approved_for_paper_copy': bool(approved_ids),
        'status': 'allowlist' if approved_ids else 'closed',
        'subscribed': subscribed,
        'candidates': _load_c2_research_candidates(root),
        'active_orders_snapshot': _load_c2_active_orders_snapshot(root),
    }


def _build_copy_adoption(strategy_catalog: dict[str, Any] | None) -> dict[str, Any]:
    catalog = strategy_catalog if isinstance(strategy_catalog, dict) else {}
    phases: list[dict[str, Any]] = []
    for row in catalog.get('strategies') or []:
        if not isinstance(row, dict):
            continue
        key = str(row.get('strategy_key') or '')
        if key in ('signal_copy', 'prodigy_15d'):
            phases.append(row)
    criteria_pt = [
        'Cópia de sinais de terceiros (TradingView / provedores).',
        'Prodígio: janela móvel de 15 dias, mínimo de 5 operações em pelo menos 3 dias, '
        'retorno líquido positivo, drawdown e consistência; fórmula de pontuação ainda pendente.',
        'Risco paper inicial sugerido: R$ 20; fase padrão pesquisa; ranking não promove sozinho.',
        'Fases: pesquisa, sombra, paper limitado, paper validado — promoção somente operador.',
        'Live desligado; fase não sobe por lucratividade aparente nem HTTP 200.',
        'Collective2: cópia paper só após pré-aprovação no painel; JSON/ambiente são semente se não houver decisão no livro-razão.',
        'Performance e inventário: somente fill confirmado (valores brutos se o custo faltar).',
    ]
    return {
        'criteria_pt': criteria_pt,
        'catalog_phases': phases,
        'collective2_closed': True,
        'collective2_named_allowlist': True,
        'auto_promote': False,
        'live_trading_enabled': False,
        'source': 'REQUIREMENTS Feature 4, 9 and 10',
    }


def _build_prodigy_pool(root: Path) -> dict[str, Any]:
    try:
        from trading_dashboard_data import _load_prodigy_opportunities
    except ImportError:
        return {
            'status': 'UNAVAILABLE',
            'items': [],
            'label': 'research_tip',
            'disclaimer': 'Research rank only; does not authorize orders.',
        }
    pool = _load_prodigy_opportunities(root)
    if isinstance(pool, dict):
        pool = dict(pool)
        pool.setdefault('label', 'research_tip')
    return pool


def build_panel_copy(
    root: Path,
    open_orders: list[dict[str, Any]],
    order_history: list[dict[str, Any]],
    perf: dict[str, Any] | None,
    research_copies: list[dict[str, Any]],
    *,
    strategy_catalog: dict[str, Any] | None = None,
    conn_factory: Callable[..., Any] | None = None,
    signals: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    operating = _signal_copy_rows(open_orders)
    history = _signal_copy_rows(order_history)
    approved_ids = resolve_c2_paper_copy_approved_ids(root, conn_factory)
    collective2 = _build_collective2_block(root, approved_ids)
    c2_operating = _collective2_operating_rows(open_orders, order_history)
    adoption = _build_copy_adoption(strategy_catalog)
    adoption['collective2_closed'] = not bool(approved_ids)
    preapproval = build_preapproval_queue(root, conn_factory, signals=signals)
    demo_operation_on: bool | None = None
    if conn_factory is not None:
        try:
            from risk_control_flags import fetch_control_flags

            flags = fetch_control_flags(conn_factory=conn_factory)
            demo_operation_on = flags.get('demo_operation_on') is True
        except Exception:
            demo_operation_on = None
    if demo_operation_on is False:
        preapproval = {
            **preapproval,
            'demo_operation_off_notice': (
                'Laço demo desligado (demo_operation_on=false). Adotar prepara cópia C2; '
                'com demo ligado, v4-ops enfileira mudanças C2 em adopted ids → fila paper '
                '(sem fill garantido).'
            ),
        }
    refresh_meta = load_candidates_refresh(root)
    copy_block: dict[str, Any] = {
        'operating': operating,
        'history': history,
        'performance': _copy_performance_slice(perf),
        'collective2': collective2,
        'collective2_operating': c2_operating,
        'research_copies': list(research_copies),
        'providers': _copy_providers(research_copies),
        'inventory': _build_copy_inventory(operating, history),
        'adoption': adoption,
        'prodigy_pool': _build_prodigy_pool(root),
        'preapproval': preapproval,
    }
    if refresh_meta:
        copy_block['candidates_refresh'] = refresh_meta
    try:
        from c2_demo_ingest import load_active_order_report, load_run_status

        loop_status = load_run_status(root)
        if loop_status:
            copy_block['demo_loop_status'] = loop_status
        active_report = load_active_order_report(root)
        if active_report:
            copy_block['c2_active_orders_snapshot'] = {
                'as_of': active_report.get('as_of'),
                'active_count': len(active_report.get('records') or []),
                'new_or_changed_count': len(active_report.get('new_or_changed') or []),
                'strategy_ids': active_report.get('strategy_ids'),
                'note': active_report.get('note'),
            }
    except Exception:
        pass
    return copy_block


def _panel_fx_decimal(env: dict[str, str]) -> Decimal | None:
    try:
        from paper_audit import amount  # noqa: PLC0415

        raw = str(env.get('USD_BRL_REFERENCE', '')).strip()
        if not raw:
            return None
        fx = amount(raw)
        if fx <= 0:
            return None
        return fx if isinstance(fx, Decimal) else Decimal(str(fx))
    except (ImportError, ValueError, TypeError, InvalidOperation):
        return None


def _equity_usd_from_audit(audit: dict[str, Any] | None) -> Decimal | float | None:
    if not audit:
        return None
    raw = audit.get('account_equity_usd')
    if raw is None or raw == '':
        return None
    try:
        equity = Decimal(str(raw))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return equity if equity > 0 else None


_STRUCTURE_PARAM_KEYS: tuple[str, ...] = (
    'structure_detector',
    'structure_pivot_bars',
    'structure_zigzag_m',
    'structure_atr_k',
)

def _empty_usd_limits_view(*, fx_configured: bool = False) -> dict[str, Any]:
    return {
        'fx_configured': fx_configured,
        'limits_currency': 'unconfirmed',
        'us_limits_status': 'us_limits_unconfirmed',
        'capital_usd': None,
        'capital_source': 'unconfirmed',
        'max_loss_per_trade_usd': None,
        'max_daily_loss_usd': None,
        'max_weekly_loss_usd': None,
        'max_aggregate_risk_usd': None,
        'prodigy_risk_usd': None,
        'max_open_positions': None,
        'brl_cents': None,
    }


def build_structure_params_view(settings: dict[str, Any] | None) -> dict[str, Any]:
    src = settings if isinstance(settings, dict) else {}
    missing = [key for key in _STRUCTURE_PARAM_KEYS if src.get(key) is None]
    return {
        'structure_params_unset': bool(missing),
        'structure_params_missing': missing,
    }


def _panel_fx_status_from_fetch(status: str) -> str:
    mapping = {
        'ok': 'ok',
        'FX_STALE': 'stale',
        'FX_MISSING': 'missing',
        'FX_OUT_OF_RANGE': 'out_of_range',
    }
    return mapping.get(str(status or ''), 'missing')


def build_panel_fx_quote(
    env: dict[str, str],
    *,
    fetch_usd_brl_quote: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    explicit = _panel_fx_decimal(env)
    if explicit is not None:
        try:
            from v4_equity_feed import FX_MAX_BRL_PER_USD, FX_MIN_BRL_PER_USD  # noqa: PLC0415

            if FX_MIN_BRL_PER_USD <= explicit <= FX_MAX_BRL_PER_USD:
                return {
                    'rate': _panel_json_value(explicit),
                    'as_of_utc': None,
                    'status': 'ok',
                    'source': 'explicit',
                }
        except ImportError:
            return {
                'rate': _panel_json_value(explicit),
                'as_of_utc': None,
                'status': 'ok',
                'source': 'explicit',
            }
        return {
            'rate': None,
            'as_of_utc': None,
            'status': 'out_of_range',
            'source': 'explicit',
        }
    try:
        from v4_equity_feed import fetch_usd_brl_quote as default_fetch  # noqa: PLC0415

        fetch = fetch_usd_brl_quote if fetch_usd_brl_quote is not None else default_fetch
        raw = fetch(env=env)
    except Exception:
        return {'rate': None, 'as_of_utc': None, 'status': 'missing', 'source': 'yahoo'}
    if not isinstance(raw, dict):
        return {'rate': None, 'as_of_utc': None, 'status': 'missing', 'source': 'yahoo'}
    panel_status = _panel_fx_status_from_fetch(str(raw.get('status') or ''))
    if panel_status != 'ok':
        return {
            'rate': None,
            'as_of_utc': _panel_json_value(raw.get('as_of_utc')),
            'status': panel_status,
            'source': 'yahoo',
        }
    return {
        'rate': _panel_json_value(raw.get('rate')),
        'as_of_utc': _panel_json_value(raw.get('as_of_utc')),
        'status': 'ok',
        'source': 'yahoo',
    }


def build_risk_limits_view(
    flags: dict[str, Any] | None,
    audit: dict[str, Any] | None,
    env: dict[str, str],
) -> dict[str, Any]:
    from risk_control_flags import TIGHT_DEFAULTS, us_paper_limits  # noqa: PLC0415

    merged = flags if isinstance(flags, dict) else dict(TIGHT_DEFAULTS)
    env_fx = _panel_fx_decimal(env)
    equity = _equity_usd_from_audit(audit)
    try:
        raw = us_paper_limits(merged, env_fx, equity_usd=equity)
    except (ImportError, ValueError, TypeError):
        return _empty_usd_limits_view(fx_configured=env_fx is not None)
    out: dict[str, Any] = {'fx_configured': env_fx is not None}
    for key, val in raw.items():
        out[key] = _panel_json_value(val)
    return out


def build_timesfm_auto_queue_state(root: Path) -> str:
    try:
        from timesfm_scan import load_settings  # noqa: PLC0415
    except ImportError:
        return 'off_minimum_empty'
    settings = load_settings(Path(root))
    minimum = settings.get('min_criteria') if isinstance(settings, dict) else None
    return 'minimum_set' if minimum is not None else 'off_minimum_empty'


def _native_board_read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    return payload if isinstance(payload, dict) else None


def _native_opportunity_row(opp: dict[str, Any]) -> dict[str, Any]:
    ticket = opp.get('ticket') if isinstance(opp.get('ticket'), dict) else {}
    return {
        'strategy_key': _panel_json_value(opp.get('strategy_key')),
        'symbol': _panel_json_value(opp.get('symbol')),
        'side': _panel_json_value(opp.get('side')),
        'entry': _panel_json_value(ticket.get('ticket_entry')),
        'stop': _panel_json_value(ticket.get('ticket_stop')),
        'target': _panel_json_value(ticket.get('ticket_target')),
    }


def load_native_board(root: Path) -> dict[str, Any]:
    root = Path(root)
    opp_path = root / 'intelligence' / 'native_strategy_opportunities.json'
    scan_path = root / 'intelligence' / 'native_strategy_scan.json'
    opp_payload = _native_board_read_json(opp_path)
    scan_payload = _native_board_read_json(scan_path)
    missing = opp_payload is None
    opps_raw = opp_payload.get('opportunities') if opp_payload else []
    errors_raw = opp_payload.get('collect_errors') if opp_payload else []
    opportunities = [
        _native_opportunity_row(row)
        for row in (opps_raw if isinstance(opps_raw, list) else [])
        if isinstance(row, dict)
    ]
    collect_errors = [dict(x) for x in errors_raw if isinstance(x, dict)] if isinstance(errors_raw, list) else []
    skipped_raw = scan_payload.get('skipped') if scan_payload else []
    skipped = [dict(x) for x in skipped_raw if isinstance(x, dict)] if isinstance(skipped_raw, list) else []
    as_of = opp_payload.get('as_of_utc') if opp_payload else None
    recorded = scan_payload.get('recorded_at_utc') if scan_payload else None
    rejections_raw = opp_payload.get('rejections') if opp_payload else None
    if rejections_raw is None and scan_payload:
        rejections_raw = scan_payload.get('rejections')
    rejections = rejections_raw if isinstance(rejections_raw, dict) else {}
    return {
        'missing': missing,
        'opportunities': opportunities,
        'collect_errors': collect_errors,
        'skipped': skipped,
        'rejections': rejections,
        'as_of_utc': _panel_json_value(as_of),
        'recorded_at_utc': _panel_json_value(recorded),
    }


def _empty_funnel_decided() -> dict[str, str]:
    return {'status': '', 'reject_code': '', 'reasons': ''}


def _funnel_decided_from_result(result: dict[str, Any]) -> dict[str, str]:
    reasons = result.get('reasons')
    if isinstance(reasons, list):
        reasons_text = '; '.join(str(x) for x in reasons)
    elif reasons is None:
        reasons_text = ''
    else:
        reasons_text = str(reasons)
    return {
        'status': str(result.get('status') or ''),
        'reject_code': str(result.get('reject_code') or ''),
        'reasons': reasons_text,
    }


def _journal_decision_indexes(root: Path) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    by_file: dict[str, dict[str, str]] = {}
    by_signal: dict[str, dict[str, str]] = {}
    for row in read_jsonl(Path(root) / 'webhooks' / 'journal.jsonl'):
        result = row.get('result') if isinstance(row.get('result'), dict) else {}
        if not result:
            continue
        decided = _funnel_decided_from_result(result)
        file_id = str(row.get('file_id') or '').strip()
        if file_id:
            by_file[file_id] = decided
        payload = row.get('payload') if isinstance(row.get('payload'), dict) else {}
        signal_id = row.get('signal_id') or payload.get('signal_id')
        if signal_id:
            by_signal[str(signal_id)] = decided
    return by_file, by_signal


def _funnel_lookup_decided(
    indexes: tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]],
    *,
    signal_id: str,
    file_id: str,
) -> dict[str, str]:
    by_file, by_signal = indexes
    if signal_id and signal_id in by_signal:
        return dict(by_signal[signal_id])
    if file_id and file_id in by_file:
        return dict(by_file[file_id])
    return _empty_funnel_decided()


def _funnel_match_order(
    rows: list[dict[str, Any]],
    *,
    strategy_key: str,
    symbol: str,
    side: str,
) -> dict[str, Any] | None:
    sym = str(symbol or '').upper()
    side_norm = _execute_side_norm(side)
    for row in rows:
        if str(row.get('symbol') or '').upper() != sym:
            continue
        if _execute_side_norm(row.get('side')) != side_norm:
            continue
        row_key = str(row.get('strategy_key') or '')
        if strategy_key and row_key and row_key != strategy_key:
            continue
        return row
    return None


def _funnel_apply_order(row: dict[str, Any], order: dict[str, Any] | None) -> None:
    if not order:
        return
    row['broker_order_id'] = _panel_json_value(order.get('broker_order_id') or '')
    row['fill_status'] = _panel_json_value(
        order.get('paper_status') or order.get('broker_status') or order.get('status') or '',
    )
    pnl = order.get('realized_gross_pnl_usd')
    row['result_pnl_usd'] = '' if pnl is None else _panel_json_value(pnl)


def _timesfm_candidate_strategy_key(candidate: dict[str, Any]) -> str:
    try:
        from timesfm_scan import ticket_strategy_key  # noqa: PLC0415

        return ticket_strategy_key(candidate.get('levels_source'))
    except ImportError:
        return 'signal_copy'


def _timesfm_funnel_row(
    candidate: dict[str, Any],
    indexes: tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]],
    orders: list[dict[str, Any]],
) -> dict[str, Any]:
    strategy_key = _timesfm_candidate_strategy_key(candidate)
    symbol = str(candidate.get('symbol') or '')
    side = str(candidate.get('intent_side') or candidate.get('side') or '')
    signal_id = str(candidate.get('signal_id') or '')
    row: dict[str, Any] = {
        'kind': 'timesfm',
        'strategy_key': _panel_json_value(strategy_key),
        'symbol': _panel_json_value(symbol),
        'side': _panel_json_value(side),
        'signal_id': _panel_json_value(signal_id),
        'suggested': {
            'entry': _panel_json_value(candidate.get('ticket_entry')),
            'stop': _panel_json_value(candidate.get('ticket_stop')),
            'target': _panel_json_value(candidate.get('ticket_target')),
        },
        'decided': _funnel_lookup_decided(indexes, signal_id=signal_id, file_id=''),
        'broker_order_id': '',
        'fill_status': '',
        'result_pnl_usd': '',
    }
    order = _funnel_match_order(orders, strategy_key=strategy_key, symbol=symbol, side=side)
    if order and not signal_id:
        signal_id = str(order.get('signal_id') or '')
        row['signal_id'] = _panel_json_value(signal_id)
        row['decided'] = _funnel_lookup_decided(indexes, signal_id=signal_id, file_id='')
    _funnel_apply_order(row, order)
    return row


def _native_funnel_row(
    opp: dict[str, Any],
    indexes: tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]],
    orders: list[dict[str, Any]],
) -> dict[str, Any]:
    strategy_key = str(opp.get('strategy_key') or '')
    symbol = str(opp.get('symbol') or '')
    side = str(opp.get('side') or '')
    signal_id = str(opp.get('signal_id') or '')
    row: dict[str, Any] = {
        'kind': 'native',
        'strategy_key': _panel_json_value(strategy_key),
        'symbol': _panel_json_value(symbol),
        'side': _panel_json_value(side),
        'signal_id': _panel_json_value(signal_id),
        'suggested': {
            'entry': _panel_json_value(opp.get('entry')),
            'stop': _panel_json_value(opp.get('stop')),
            'target': _panel_json_value(opp.get('target')),
        },
        'decided': _funnel_lookup_decided(indexes, signal_id=signal_id, file_id=''),
        'broker_order_id': '',
        'fill_status': '',
        'result_pnl_usd': '',
    }
    order = _funnel_match_order(orders, strategy_key=strategy_key, symbol=symbol, side=side)
    if order and not signal_id:
        signal_id = str(order.get('signal_id') or '')
        row['signal_id'] = _panel_json_value(signal_id)
        row['decided'] = _funnel_lookup_decided(indexes, signal_id=signal_id, file_id='')
    _funnel_apply_order(row, order)
    return row


def build_validation_funnel(
    root: Path,
    *,
    timesfm_candidates: list[dict[str, Any]],
    native_board: dict[str, Any],
    open_orders: list[dict[str, Any]],
    order_history: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    indexes = _journal_decision_indexes(Path(root))
    orders = [*(open_orders or []), *(order_history or [])]
    rows: list[dict[str, Any]] = []
    for cand in timesfm_candidates or []:
        if isinstance(cand, dict):
            rows.append(_timesfm_funnel_row(cand, indexes, orders))
    natives = native_board.get('opportunities') if isinstance(native_board, dict) else []
    for opp in natives or []:
        if isinstance(opp, dict):
            rows.append(_native_funnel_row(opp, indexes, orders))
    return rows


def _last_tradingview_received_at(conn_factory: Callable[..., Any] | None) -> str | None:
    if conn_factory is None:
        return None
    try:
        with conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    'SELECT received_at FROM signal_events WHERE deleted_at IS NULL '
                    "AND lower(source) = 'tradingview' ORDER BY received_at DESC LIMIT 1"
                )
                row = cur.fetchone()
    except Exception:
        return None
    if not row:
        return None
    received = row[0]
    return _panel_json_value(received)


def build_panel_bundle(
    root: Path,
    conn_factory: Callable[..., Any] | None = None,
    *,
    lean: bool = False,
    fetch_usd_brl_quote: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    flags = None
    if conn_factory is not None:
        try:
            from risk_control_flags import fetch_control_flags

            flags = fetch_control_flags(conn_factory=conn_factory)
        except Exception:
            flags = None
    perf = performance_from_ledger(conn_factory) if conn_factory else None
    if perf is None:
        perf = performance_from_snapshots(root)
    research_copies = prodigy_copied_signals(root)
    open_orders = load_panel_open_orders(root, conn_factory)
    order_history = load_panel_order_history(root, conn_factory)
    strategy_catalog = load_panel_strategy_catalog(conn_factory) if not lean else {}
    signals = load_panel_signals(root, conn_factory, flags)
    copy_block = build_panel_copy(
        root,
        open_orders,
        order_history,
        perf,
        research_copies,
        strategy_catalog=strategy_catalog or None,
        conn_factory=conn_factory,
        signals=signals,
    )
    paper_observability = build_paper_observability(
        root,
        signals,
        flags=flags,
        copy=copy_block,
        open_orders=open_orders,
        conn_factory=conn_factory,
    )
    demo_operational = build_demo_operational_status(
        flags=flags,
        copy=copy_block,
        paper_obs=paper_observability,
    )
    bundle: dict[str, Any] = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'deferred_signals': load_deferred_signals(root),
        'signals': signals,
        'open_orders': open_orders,
        'order_history': order_history,
        'paper_observability': paper_observability,
        'demo_operational_status': demo_operational,
        'prodigy': {
            'ranking': None,
            'copied_signals': research_copies,
            'disclaimer': 'research_only_not_order_auth',
        },
        'performance': perf,
        'copy': copy_block,
        'strategy_catalog': strategy_catalog,
        'live_trading_ui': {'enabled': False, 'control_visible': False},
        'platform_epic': dict(PLATFORM_EPIC_CLOSEOUT),
    }
    if lean:
        bundle['timesfm'] = load_panel_timesfm_summary(root)
        bundle['panel_lean'] = True
    else:
        bundle['timesfm'] = load_panel_timesfm(root)
    timesfm_settings = (bundle.get('timesfm') or {}).get('settings') or {}
    op_settings: dict[str, Any] = {}
    try:
        from operation_params import load_settings as load_operation  # noqa: PLC0415

        op_settings = load_operation(root)
    except ImportError:
        op_settings = {}
    audit_snap = load_paper_audit_snapshot(root)
    env_map = dict(os.environ)
    bundle['paper_readiness'] = paper_readiness(
        env_map,
        strategy_catalog if isinstance(strategy_catalog, dict) else {},
        {**op_settings, 'signal_source_on': timesfm_settings.get('signal_source_on')},
        audit_snap,
        root=root,
        flags=flags,
    )
    native_board = load_native_board(root)
    timesfm_candidates = (bundle.get('timesfm') or {}).get('candidates') or []
    structure_view = build_structure_params_view(op_settings)
    bundle.update(structure_view)
    bundle['risk_limits_view'] = build_risk_limits_view(flags, audit_snap, env_map)
    bundle['fx_quote'] = build_panel_fx_quote(
        env_map,
        fetch_usd_brl_quote=fetch_usd_brl_quote,
    )
    bundle['timesfm_auto_queue'] = build_timesfm_auto_queue_state(root)
    ts = audit_snap.get('timestamp_utc') if isinstance(audit_snap, dict) else None
    bundle['paper_audit_timestamp_utc'] = _panel_json_value(ts)
    bundle['native_board'] = native_board
    bundle['validation_funnel'] = build_validation_funnel(
        root,
        timesfm_candidates=timesfm_candidates,
        native_board=native_board,
        open_orders=open_orders,
        order_history=order_history,
    )
    bundle['last_tradingview_received_at'] = _last_tradingview_received_at(conn_factory)
    return bundle


_PAPER_AUDIT_REL_PATHS = (
    'paper/paper-audit.json',
    'reports/paper/paper-audit.json',
)

_NATIVE_STRATEGY_PANEL: dict[str, dict[str, Any]] = {
    'momentum': {
        'sides': ('buy', 'sell'),
        'markets': ('US_EQUITY',),
        'scan_note': 'Universo = candidatos DAY_SYMBOLS do radar do dia (N96); barras intraday US.',
    },
    'ta_barato': {
        'sides': ('buy', 'sell'),
        'markets': ('US_EQUITY',),
        'scan_note': 'Universo TimesFM com cap max_symbols; só US_EQUITY na fila.',
    },
    'mean_reversion': {
        'sides': ('buy', 'sell'),
        'markets': ('US_EQUITY',),
        'scan_note': 'Universo TimesFM com cap max_symbols; só US_EQUITY (fechamentos diários).',
    },
}


def load_paper_audit_snapshot(root: Path) -> dict[str, Any] | None:
    root = Path(root)
    for rel in _PAPER_AUDIT_REL_PATHS:
        path = root / rel
        if not path.is_file():
            continue
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError, TypeError):
            continue
        return payload if isinstance(payload, dict) else None
    return None


def _env_tri_state(env: dict[str, str], key: str) -> str:
    raw = str(env.get(key, '')).strip().lower()
    if raw == 'true':
        return 'on'
    if raw in ('false', '0', 'no'):
        return 'off'
    return 'absent'


def _live_trading_display(env: dict[str, str]) -> str:
    if 'LIVE_TRADING_ENABLED' not in env or not str(env.get('LIVE_TRADING_ENABLED', '')).strip():
        return 'off (padrão)'
    return _env_tri_state(env, 'LIVE_TRADING_ENABLED')


def _paper_ack_state(env: dict[str, str]) -> str:
    return 'yes' if env.get('PAPER_SIGNAL_ACCOUNT_ACK') == 'I_AUTHORIZE_ALPACA_PAPER_ONLY' else 'no'


def _alpaca_host_state(env: dict[str, str]) -> str:
    url = str(env.get('ALPACA_BASE_URL', '')).rstrip('/')
    if not url:
        return 'absent'
    if url == 'https://paper-api.alpaca.markets':
        return 'paper'
    return 'other'


def _credential_presence(env: dict[str, str]) -> str:
    if env.get('ALPACA_API_KEY') and env.get('ALPACA_SECRET_KEY'):
        return 'present'
    return 'absent'


def _native_snapshot_panel(root: Path, *, now: datetime) -> dict[str, Any]:
    from native_strategy_scan import (  # noqa: PLC0415
        _snapshot_path,
        load_opportunities_snapshot,
    )

    path = _snapshot_path(root)
    if not path.is_file():
        return {'status': 'missing', 'opportunity_count': 0}
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
        as_of = str((payload or {}).get('as_of_utc') or '')
    except (OSError, ValueError, TypeError):
        return {'status': 'unreadable', 'opportunity_count': 0}
    opps = load_opportunities_snapshot(root, now=now)
    if opps is None:
        return {'status': 'stale', 'as_of_utc': as_of, 'opportunity_count': 0}
    return {'status': 'fresh', 'as_of_utc': as_of, 'opportunity_count': len(opps)}


def _strategy_readiness_row(
    row: dict[str, Any],
    *,
    settings: dict[str, Any],
    never_paper: frozenset[str],
) -> dict[str, Any]:
    key = str(row.get('strategy_key') or '')
    phase = str(row.get('phase') or 'research')
    meta = _NATIVE_STRATEGY_PANEL.get(key, {})
    blocker = _strategy_blocker_label(key, phase, settings=settings, never_paper=never_paper)
    return {
        'strategy_key': key,
        'phase': phase,
        'sides': list(meta.get('sides') or ('buy', 'sell')),
        'markets': list(meta.get('markets') or ('—',)),
        'scan_note': meta.get('scan_note'),
        'blocker': blocker,
    }


def _strategy_blocker_label(
    strategy_key: str,
    phase: str,
    *,
    settings: dict[str, Any],
    never_paper: frozenset[str],
) -> str | None:
    if strategy_key in never_paper:
        return 'STRATEGY_NOT_PAPER'
    if strategy_key in _NATIVE_STRATEGY_PANEL:
        if not settings.get('structure_queue_enabled'):
            return 'STRUCTURE_QUEUE_DISABLED'
    try:
        from strategy_catalog import PAPER_PHASES, gate_b_strategy_reject  # noqa: PLC0415

        if phase not in PAPER_PHASES:
            code = gate_b_strategy_reject({'strategy_key': strategy_key}, strategy_phase=phase)
            return code or 'STRATEGY_PHASE_BLOCKED'
    except ImportError:
        if phase not in ('paper_limited', 'paper_validated'):
            return 'STRATEGY_PHASE_BLOCKED'
    return None


def _paper_switch_rows(env: dict[str, str], settings: dict[str, Any], flags: dict[str, Any] | None) -> list[dict[str, str]]:
    flags = flags or {}
    rows = [
        ('LIVE_TRADING_ENABLED', _live_trading_display(env)),
        ('PAPER_EXECUTION_ENABLED', _env_tri_state(env, 'PAPER_EXECUTION_ENABLED')),
        ('PAPER_SIGNAL_AUTO_ENABLED', _env_tri_state(env, 'PAPER_SIGNAL_AUTO_ENABLED')),
        ('PAPER_SIGNAL_ACCOUNT_ACK', _paper_ack_state(env)),
        ('PAPER_DAILY_RISK_CONFIRMED', _env_tri_state(env, 'PAPER_DAILY_RISK_CONFIRMED')),
        ('PAPER_RECONCILE_LEDGER_APPLY', _env_tri_state(env, 'PAPER_RECONCILE_LEDGER_APPLY')),
        ('PAPER_SHORT_ENABLED', _env_tri_state(env, 'PAPER_SHORT_ENABLED')),
        ('ALPACA_BASE_URL', _alpaca_host_state(env)),
        ('ALPACA_CREDENTIALS', _credential_presence(env)),
        ('TV_WORKER_AUTOSTART', _env_tri_state(env, 'TV_WORKER_AUTOSTART')),
        ('DAY_RADAR_AUTOSTART', _env_tri_state(env, 'DAY_RADAR_AUTOSTART')),
        ('TIMESFM_ENABLED', _env_tri_state(env, 'TIMESFM_ENABLED')),
        ('structure_queue_enabled', 'on' if settings.get('structure_queue_enabled') else 'off'),
        ('signal_source_on', 'on' if settings.get('signal_source_on') else 'off'),
        ('demo_operation_on', 'on' if flags.get('demo_operation_on') else 'off'),
        ('kill_switch_on', 'on' if flags.get('kill_switch_on') else 'off'),
    ]
    return [{'key': key, 'state': state} for key, state in rows]


def paper_readiness(
    env: dict[str, str],
    catalog: dict[str, Any],
    settings: dict[str, Any],
    audit: dict[str, Any] | None,
    *,
    root: Path | None = None,
    now: datetime | None = None,
    flags: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Read-only paper/demo readiness for /estrategias (no broker HTTP)."""
    from paper_gateway_queue import broker_auto_allowed  # noqa: PLC0415

    now = now or datetime.now(timezone.utc)
    never_raw = catalog.get('never_paper_keys') or ()
    never_paper = frozenset(str(k) for k in never_raw)
    strategies = [
        _strategy_readiness_row(row, settings=settings, never_paper=never_paper)
        for row in (catalog.get('strategies') or [])
        if isinstance(row, dict)
    ]
    shorting: Any
    if audit is None:
        shorting = 'audit_not_recorded'
        shorting_note = (
            'Auditoria paper ainda não gravada; a venda americana continua sujeita à permissão '
            'da conta na hora do envio.'
        )
    else:
        shorting = audit.get('account_shorting_enabled') is True
        shorting_note = None
    snap = _native_snapshot_panel(Path(root), now=now) if root is not None else {'status': 'unknown'}
    criteria_note = (
        'Critérios mínimo vale só para sinais externos (TradingView). Momentum, Tá Barato e '
        'reversão média são estratégias que alimentam essa votação; o ticket delas passa pela '
        'fase, Gate B e risco, sem TIMESFM_CRITERIA no worker.'
    )
    return {
        'live_trading_enabled': _live_trading_display(env),
        'broker_auto_allowed': broker_auto_allowed(env),
        'worker_criteria_note_pt': criteria_note,
        'switches': _paper_switch_rows(env, settings, flags),
        'market_short_limit_pt': (
            'US_EQUITY: venda no corredor exige shorting_enabled na conta paper. '
            'B3_EQUITY e CRYPTO: só compra; venda → INVALID_TICKET.'
        ),
        'account_shorting_enabled': shorting,
        'account_shorting_note_pt': shorting_note,
        'native_scan_snapshot': snap,
        'strategies': strategies,
        'as_of_utc': now.astimezone(timezone.utc).isoformat(),
    }
