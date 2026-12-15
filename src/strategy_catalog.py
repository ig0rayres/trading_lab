"""Strategy family phases (Feature 4). Read-only promotion; insert-if-missing seed only."""
from __future__ import annotations

import os
import re
from typing import Callable

KNOWN_STRATEGY_KEYS = frozenset(
    {
        'news_first',
        'momentum',
        'ta_barato',
        'signal_copy',
        'prodigy_15d',
        'orb',
        'mean_reversion',
    }
)

# Operator decisions 2026-12-15 (N100): momentum, ta_barato, mean_reversion seed paper_limited on new installs.
DEFAULT_PHASE_BY_KEY = {
    'news_first': 'research',
    'momentum': 'paper_limited',
    'ta_barato': 'paper_limited',
    'prodigy_15d': 'research',
    'signal_copy': 'paper_limited',
    'orb': 'paper_limited',
    'mean_reversion': 'paper_limited',
}

NEVER_PAPER_KEYS: frozenset[str] = frozenset()
NON_PAPER_PHASES = frozenset({'research', 'shadow'})
PAPER_PHASES = frozenset({'paper_limited', 'paper_validated'})

# G-FORM (N17): prodigy_15d remains without upstream formula; momentum/ta_barato promoted in N100.
UPSTREAM_FORMULA_BLOCKED_KEYS: frozenset[str] = frozenset()
UPSTREAM_VENDOR_PIN = '3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd'


def upstream_formula_blocked(strategy_key: str) -> bool:
    key = normalize_strategy_key(strategy_key)
    return key in UPSTREAM_FORMULA_BLOCKED_KEYS if key else False

_KEY_RE = re.compile(r'^[a-z][a-z0-9_]{1,62}$')


def normalize_strategy_key(raw) -> str | None:
    if raw is None:
        return None
    key = str(raw).strip().lower()
    if not _KEY_RE.fullmatch(key):
        return None
    return key


def ensure_strategy_defaults(conn_factory: Callable | None = None, *, strict: bool = False) -> None:
    if conn_factory is None:
        from ledger_store import connect

        conn_factory = connect
    if not os.environ.get('LEDGER_DATABASE_URL', '').strip():
        if strict:
            raise RuntimeError('LEDGER_DATABASE_URL is not set')
        return
    try:
        with conn_factory() as conn:
            for strategy_key, phase in DEFAULT_PHASE_BY_KEY.items():
                with conn.cursor() as cur:
                    cur.execute(
                        'INSERT INTO strategy_states (strategy_key, phase) VALUES (%s, %s) '
                        'ON CONFLICT (strategy_key) DO NOTHING',
                        (strategy_key, phase),
                    )
            conn.commit()
    except Exception:
        if strict:
            raise
        return


def list_strategy_states(conn_factory: Callable | None = None) -> list[dict] | None:
    """Read-only catalog rows for dashboard; None if DB unavailable."""
    if conn_factory is None:
        from ledger_store import connect

        conn_factory = connect
    if not os.environ.get('LEDGER_DATABASE_URL', '').strip():
        return None
    ensure_strategy_defaults(conn_factory)
    try:
        with conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    'SELECT strategy_key, phase FROM strategy_states '
                    'WHERE deleted_at IS NULL ORDER BY strategy_key'
                )
                rows = cur.fetchall()
        out = []
        for key, phase in rows:
            key_s = str(key)
            phase_s = str(phase)
            paper_allowed = phase_s in PAPER_PHASES and key_s not in NEVER_PAPER_KEYS
            out.append(
                {
                    'strategy_key': key_s,
                    'phase': phase_s,
                    'paper_allowed': paper_allowed,
                    'promotion': 'operator_only',
                }
            )
        return out
    except Exception:
        return None


def fetch_strategy_phase(strategy_key: str, conn_factory: Callable | None = None) -> str | None:
    if conn_factory is None:
        from ledger_store import connect

        conn_factory = connect
    ensure_strategy_defaults(conn_factory)
    try:
        with conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    'SELECT phase FROM strategy_states WHERE strategy_key = %s AND deleted_at IS NULL',
                    (strategy_key,),
                )
                row = cur.fetchone()
        return str(row[0]) if row else None
    except Exception:
        return None


def resolve_strategy_phase(
    strategy_key: str,
    *,
    strategy_phase: str | None = None,
    conn_factory: Callable | None = None,
) -> str | None:
    if strategy_phase is not None:
        return strategy_phase
    if not os.environ.get('LEDGER_DATABASE_URL', '').strip():
        return None
    return fetch_strategy_phase(strategy_key, conn_factory)


def gate_b_strategy_reject(
    signal: dict,
    *,
    strategy_phase: str | None = None,
    conn_factory: Callable | None = None,
) -> str | None:
    """Return reject_code or None if strategy catalog allows proceeding to trader-risk."""
    raw_key = signal.get('strategy_key')
    if raw_key is None or raw_key == '':
        return 'STRATEGY_KEY_REQUIRED'
    key = normalize_strategy_key(raw_key)
    if key is None or key not in KNOWN_STRATEGY_KEYS:
        return 'STRATEGY_UNKNOWN'
    if key in NEVER_PAPER_KEYS:
        return 'STRATEGY_NOT_PAPER'
    phase = resolve_strategy_phase(key, strategy_phase=strategy_phase, conn_factory=conn_factory)
    if phase is None:
        return 'STRATEGY_PHASE_UNKNOWN'
    if phase in NON_PAPER_PHASES:
        return 'STRATEGY_PHASE_BLOCKED'
    if phase not in PAPER_PHASES:
        return 'STRATEGY_PHASE_UNKNOWN'
    return None
