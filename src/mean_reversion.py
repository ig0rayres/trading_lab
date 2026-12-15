"""Mean reversion daily tickets via upstream trader-scanner (no local RSI)."""
from __future__ import annotations

from typing import Any

MEAN_REVERSION_MARKET = 'US_EQUITY'


def _bars_hlc(bars: list[dict[str, Any]]) -> list[dict[str, float]]:
    return [{'h': float(b['h']), 'l': float(b['l']), 'c': float(b['c'])} for b in bars]


def _compose_levels(
    structure_bars: list[dict[str, Any]],
    *,
    side: str,
    entry: float,
    operation_params: dict[str, Any] | None,
) -> dict[str, Any]:
    from timesfm_scan import compose_structural_levels

    op = operation_params or {}
    return compose_structural_levels(
        _bars_hlc(structure_bars),
        side=side,
        entry=entry,
        detector=op.get('structure_detector'),
        pivot_bars=op.get('structure_pivot_bars'),
        zigzag_m=op.get('structure_zigzag_m'),
        structure_atr_k=op.get('structure_atr_k'),
        target_r=float(op.get('target_r') or 2.0),
        min_rr=float(op.get('min_reward_risk') or 2.0),
    )


def _signal_reason(scanner: Any, closes: list[float], side: str) -> str | None:
    if len(closes) < 30:
        return 'INSUFFICIENT_CLOSES'
    if side == 'buy':
        tags, _meta = scanner.find_setups(closes)
        if 'oversold_bounce' not in tags:
            return 'NO_SIGNAL'
        return None
    rsi_prev = scanner.rsi(closes[:-1])
    if rsi_prev is None or rsi_prev <= 70:
        return 'NO_SIGNAL'
    if not closes[-1] < closes[-2]:
        return 'NO_SIGNAL'
    return None


def build_mean_reversion_ticket(
    *,
    daily_closes: list[float],
    structure_bars: list[dict[str, Any]],
    side: str = 'buy',
    operation_params: dict[str, Any] | None = None,
    market: str = MEAN_REVERSION_MARKET,
    scanner: Any | None = None,
) -> dict[str, Any]:
    if market != MEAN_REVERSION_MARKET:
        return {'ok': False, 'reason': 'MARKET_NOT_SUPPORTED'}
    if scanner is None:
        from original import load_original

        scanner = load_original().scanner
    side_n = 'sell' if str(side).lower() in {'sell', 'short', 's'} else 'buy'
    closes = [float(x) for x in daily_closes]
    reject = _signal_reason(scanner, closes, side_n)
    if reject:
        return {'ok': False, 'reason': reject}
    entry = closes[-1]
    composed = _compose_levels(structure_bars, side=side_n, entry=entry, operation_params=operation_params)
    if composed.get('reason'):
        return {'ok': False, 'reason': composed['reason']}
    return {
        'ok': True,
        'ticket': {
            'strategy_key': 'mean_reversion',
            'side': side_n,
            'ticket_entry': entry,
            'ticket_stop': composed['stop'],
            'ticket_target': composed['target'],
            'levels_source': 'structure_1h',
        },
    }