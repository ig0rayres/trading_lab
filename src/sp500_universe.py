"""Load versioned S&P 500 constituent list from config/sp500.json."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from us_equity_symbol import normalize_us_symbol

_DEFAULT_PATH = Path(__file__).resolve().parents[1] / 'config' / 'sp500.json'


def _require_meta(payload: dict[str, Any]) -> None:
    for key in ('as_of', 'source', 'source_retrieved_at', 'symbols'):
        if key not in payload:
            raise ValueError('INVALID_SP500_CONFIG')
    if not isinstance(payload['symbols'], list) or not payload['symbols']:
        raise ValueError('EMPTY_SP500_LIST')


def load_config(path: Path | None = None) -> dict[str, Any]:
    cfg_path = Path(path) if path else _DEFAULT_PATH
    if not cfg_path.is_file():
        raise ValueError('SP500_CONFIG_MISSING')
    try:
        payload = json.loads(cfg_path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError) as exc:
        raise ValueError('INVALID_SP500_CONFIG') from exc
    if not isinstance(payload, dict):
        raise ValueError('INVALID_SP500_CONFIG')
    _require_meta(payload)
    return payload


def normalized_symbols(payload: dict[str, Any]) -> list[str]:
    _require_meta(payload)
    out: list[str] = []
    seen: set[str] = set()
    for raw in payload['symbols']:
        sym = normalize_us_symbol(str(raw))
        if sym is None or sym in seen:
            continue
        seen.add(sym)
        out.append(sym)
    if not out:
        raise ValueError('EMPTY_SP500_LIST')
    return out


def universe_rows(path: Path | None = None) -> list[dict[str, str]]:
    symbols = normalized_symbols(load_config(path))
    return [{'market': 'US_EQUITY', 'symbol': sym} for sym in symbols]