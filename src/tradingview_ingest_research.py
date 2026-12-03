"""TradingView inbox metrics from ingested signals only (ISS-025.0).

No marketplace search API — aggregates ledger/report signal rows per origin.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _parse_ts(value: Any) -> datetime | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        stamp = datetime.fromisoformat(text.replace('Z', '+00:00'))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        return stamp
    except (TypeError, ValueError):
        return None


def origin_metrics(signals: list[dict[str, Any]], origin: str) -> dict[str, Any]:
    """Honest research row for pérola — not Feature 4 15d ranks."""
    needle = str(origin or '').strip().lower()
    if not needle:
        return {'status': 'TV_INGEST_RESEARCH_ONLY'}
    total = 0
    symbols: set[str] = set()
    last_at: datetime | None = None
    destinations: dict[str, int] = {}
    for row in signals:
        if not isinstance(row, dict):
            continue
        orig = str(row.get('origin') or row.get('source') or '').strip().lower()
        if orig != needle:
            continue
        total += 1
        sym = str(row.get('symbol') or '').strip().upper()
        if sym:
            symbols.add(sym)
        ts = _parse_ts(row.get('received_at'))
        if ts and (last_at is None or ts > last_at):
            last_at = ts
        dest = str(row.get('destination') or row.get('status') or '—').strip() or '—'
        destinations[dest] = destinations.get(dest, 0) + 1
    return {
        'status': 'TV_INGEST_RESEARCH_ONLY',
        'score': total,
        'reported_pnl_sum': len(symbols),
        'win_rate_pct': destinations.get('paper', 0),
        'profit_factor_reported': destinations.get('blocked', 0),
        'tv_last_ingested_at': last_at.isoformat() if last_at else None,
        'tv_unique_symbols': len(symbols),
    }