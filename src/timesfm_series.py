"""Price series for TimesFM scan — public feeds only; never fabricate bars."""
from __future__ import annotations

from typing import Any, Callable

_MARKET_EQUITY = frozenset({'US_EQUITY', 'B3_EQUITY'})


def _bar_close(bar: dict[str, Any]) -> float:
    raw = bar.get('close')
    if raw is None:
        raw = bar.get('close_brl')
    if raw is None:
        raise KeyError('close')
    return float(raw)


def _closes_from_bars(bars: list[Any]) -> list[float] | None:
    if not isinstance(bars, list):
        return None
    closes: list[float] = []
    for bar in bars:
        if not isinstance(bar, dict):
            return None
        try:
            closes.append(_bar_close(bar))
        except (KeyError, TypeError, ValueError):
            return None
    if len(closes) < 4:
        return None
    return closes


def closes_for(
    market: str,
    symbol: str,
    *,
    equity_fetch: Callable[..., dict[str, Any]] | None = None,
    crypto_fetch: Callable[..., dict[str, Any]] | None = None,
) -> tuple[list[float] | None, str | None]:
    """Return hourly close series or (None, reason)."""
    mkt = str(market or '').strip().upper()
    sym = str(symbol or '').strip().upper()
    if mkt in _MARKET_EQUITY:
        return _equity_closes(mkt, sym, equity_fetch=equity_fetch)
    if mkt == 'CRYPTO':
        return _crypto_closes(sym, crypto_fetch=crypto_fetch)
    return None, 'MARKET_UNSUPPORTED'


def _equity_closes(
    market: str,
    symbol: str,
    *,
    equity_fetch: Callable[..., dict[str, Any]] | None,
) -> tuple[list[float] | None, str | None]:
    try:
        if equity_fetch is None:
            from v4_equity_feed import fetch_public_candles as equity_fetch  # noqa: PLC0415
        payload = equity_fetch(
            market=market,
            symbol=symbol,
            interval='1h',
            period='1mo',
        )
        closes = _closes_from_bars(payload.get('bars') or [])
    except Exception as exc:
        return None, f'FEED_ERROR:{type(exc).__name__}'
    if closes is None:
        return None, 'INSUFFICIENT_SERIES'
    return closes, None


def _crypto_closes(
    symbol: str,
    *,
    crypto_fetch: Callable[..., dict[str, Any]] | None,
) -> tuple[list[float] | None, str | None]:
    try:
        if crypto_fetch is None:
            from v4_crypto_feed import fetch_public_candles as crypto_fetch  # noqa: PLC0415
        payload = crypto_fetch(symbol=symbol, interval='1h', limit=100)
        closes = _closes_from_bars(payload.get('bars') or [])
    except Exception as exc:
        return None, f'FEED_ERROR:{type(exc).__name__}'
    if closes is None:
        return None, 'INSUFFICIENT_SERIES'
    return closes, None