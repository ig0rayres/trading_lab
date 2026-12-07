"""Canonical US equity symbols (dotted class shares) and Yahoo chart aliases."""
from __future__ import annotations

import re

_US_SYMBOL = re.compile(r'^[A-Z]{1,5}(\.[A-Z])?$')


def normalize_us_symbol(raw: str | None) -> str | None:
    if not isinstance(raw, str):
        return None
    sym = raw.strip().upper()
    if ':' in sym:
        sym = sym.split(':', 1)[1]
    sym = sym.strip()
    if not _US_SYMBOL.fullmatch(sym):
        return None
    return sym


def yahoo_chart_symbol(canonical: str) -> str:
    norm = normalize_us_symbol(canonical)
    if norm is None:
        raise ValueError('INVALID_SYMBOL')
    return norm.replace('.', '-')


def us_symbol_pattern() -> re.Pattern[str]:
    return _US_SYMBOL