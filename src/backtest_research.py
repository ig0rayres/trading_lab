"""Panel backtest — research-only wrapper around v4_run_once.build (N74)."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from .v4_run_once import atomic_json, build, parse_universe
except ImportError:
    from v4_run_once import atomic_json, build, parse_universe

PANEL_BACKTEST_MAX_SYMBOLS = 8
LAST_BACKTEST_REL = Path('backtest_runs') / 'last.json'


def resolve_universe_file(root: Path) -> Path:
    candidates = (
        root / 'config' / 'universe.json',
        Path(__file__).resolve().parents[1] / 'config' / 'universe.json',
    )
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError('UNIVERSE_CONFIG_MISSING')


def load_last_backtest_summary(root: Path) -> dict[str, Any] | None:
    path = root / LAST_BACKTEST_REL
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def run_panel_backtest(
    root: Path,
    *,
    period_days: int = 30,
    mode: str = 'feed_strategy',
) -> dict[str, Any]:
    if os.getenv('LIVE_TRADING_ENABLED', 'false').lower() != 'false':
        return {
            'status': 'BLOCKED_LIVE_FLAG',
            'orders_sent': 0,
            'execution_authorized': False,
            'reject_code': 'LIVE_FLAG',
        }
    period_days = max(1, min(int(period_days), 365))
    mode = str(mode or 'feed_strategy').strip()[:64]
    universe_file = resolve_universe_file(root)
    raw = json.loads(universe_file.read_text(encoding='utf-8'))
    universe = parse_universe(raw)[:PANEL_BACKTEST_MAX_SYMBOLS]
    result = build(universe)
    manifest = result.get('manifest') if isinstance(result.get('manifest'), dict) else {}
    ran_at = datetime.now(timezone.utc).isoformat()
    summary = {
        'ran_at_utc': ran_at,
        'period_days': period_days,
        'mode': mode,
        'status': manifest.get('status', 'UNKNOWN'),
        'orders_sent': 0,
        'execution_authorized': bool(manifest.get('execution_authorized')),
        'automatic_order_submission': False,
        'decision_count': manifest.get('decision_count', 0),
        'market_count': manifest.get('market_count', 0),
        'risk_count': manifest.get('risk_count', 0),
        'universe_symbols': len(universe),
        'universe_cap': PANEL_BACKTEST_MAX_SYMBOLS,
        'disclaimer': 'Research only — not fill; feeds may be partial offline.',
        'limitations': manifest.get('limitations') or [],
    }
    out_dir = root / LAST_BACKTEST_REL.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    atomic_json(root / LAST_BACKTEST_REL, summary)
    return summary