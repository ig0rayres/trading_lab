"""Price series for TimesFM scan — public feeds only; never fabricate bars."""
from __future__ import annotations

import os
import time
from typing import Any, Callable

_MARKET_EQUITY = frozenset({'US_EQUITY', 'B3_EQUITY'})


def _bar_close(bar: dict[str, Any]) -> float:
    raw = bar.get('close')
    if raw is None:
        raw = bar.get('close_brl')
    if raw is None:
        raise KeyError('close')
    return float(raw)


def _bar_high(bar: dict[str, Any]) -> float:
    raw = bar.get('high')
    if raw is None:
        raw = bar.get('high_brl')
    if raw is None:
        raise KeyError('high')
    return float(raw)


def _bar_low(bar: dict[str, Any]) -> float:
    raw = bar.get('low')
    if raw is None:
        raw = bar.get('low_brl')
    if raw is None:
        raise KeyError('low')
    return float(raw)


def _ohlc_from_bars(bars: list[Any]) -> list[dict[str, float]] | None:
    if not isinstance(bars, list):
        return None
    out: list[dict[str, float]] = []
    for bar in bars:
        if not isinstance(bar, dict):
            return None
        try:
            out.append({'h': _bar_high(bar), 'l': _bar_low(bar), 'c': _bar_close(bar)})
        except (KeyError, TypeError, ValueError):
            return None
    if len(out) < 4:
        return None
    return out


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


def _scan_interval_sec() -> int:
    try:
        return int(os.environ.get('TIMESFM_SCAN_INTERVAL_SEC', '900'))
    except ValueError:
        return 900


def _fetch_pause_sec() -> float:
    try:
        return float(os.environ.get('YAHOO_FETCH_PAUSE_MS', '100')) / 1000.0
    except ValueError:
        return 0.1


def _cache_key(market: str, symbol: str, interval: str, period: str) -> str:
    return f'{market}|{symbol}|{interval}|{period}'


def _rate_limit_reason(exc: Exception) -> str | None:
    code = getattr(exc, 'code', None)
    if code == 429:
        return 'YAHOO_RATE_LIMIT'
    text = str(exc)
    if '429' in text or '503' in text:
        return 'YAHOO_RATE_LIMIT'
    return None


def bars_for(
    market: str,
    symbol: str,
    *,
    equity_fetch: Callable[..., dict[str, Any]] | None = None,
    crypto_fetch: Callable[..., dict[str, Any]] | None = None,
    cache: dict[str, tuple[float, list[dict[str, float]]]] | None = None,
    cache_ttl_sec: int | None = None,
    clock: Callable[[], float] | None = None,
    sleep_fn: Callable[[float], None] | None = None,
    fetch_state: dict[str, bool] | None = None,
    interval: str = '1h',
    period: str = '1mo',
) -> tuple[list[dict[str, float]] | None, str | None]:
    """Return hourly OHLC series (h/l/c floats) or (None, reason)."""
    mkt = str(market or '').strip().upper()
    sym = str(symbol or '').strip().upper()
    if mkt in _MARKET_EQUITY:
        return _equity_bars(
            mkt,
            sym,
            equity_fetch=equity_fetch,
            cache=cache,
            cache_ttl_sec=cache_ttl_sec,
            clock=clock,
            sleep_fn=sleep_fn,
            fetch_state=fetch_state,
            interval=interval,
            period=period,
        )
    if mkt == 'CRYPTO':
        return _crypto_bars(sym, crypto_fetch=crypto_fetch)
    return None, 'MARKET_UNSUPPORTED'


def closes_for(
    market: str,
    symbol: str,
    *,
    equity_fetch: Callable[..., dict[str, Any]] | None = None,
    crypto_fetch: Callable[..., dict[str, Any]] | None = None,
    cache: dict[str, tuple[float, list[float]]] | None = None,
    cache_ttl_sec: int | None = None,
    clock: Callable[[], float] | None = None,
    sleep_fn: Callable[[float], None] | None = None,
    fetch_state: dict[str, bool] | None = None,
    interval: str = '1h',
    period: str = '1mo',
) -> tuple[list[float] | None, str | None]:
    """Return hourly close series or (None, reason)."""
    mkt = str(market or '').strip().upper()
    sym = str(symbol or '').strip().upper()
    if mkt in _MARKET_EQUITY:
        return _equity_closes(
            mkt,
            sym,
            equity_fetch=equity_fetch,
            cache=cache,
            cache_ttl_sec=cache_ttl_sec,
            clock=clock,
            sleep_fn=sleep_fn,
            fetch_state=fetch_state,
            interval=interval,
            period=period,
        )
    if mkt == 'CRYPTO':
        return _crypto_closes(sym, crypto_fetch=crypto_fetch)
    return None, 'MARKET_UNSUPPORTED'


def _equity_closes(
    market: str,
    symbol: str,
    *,
    equity_fetch: Callable[..., dict[str, Any]] | None,
    cache: dict[str, tuple[float, list[float]]] | None,
    cache_ttl_sec: int | None,
    clock: Callable[[], float] | None,
    sleep_fn: Callable[[float], None] | None,
    fetch_state: dict[str, bool] | None,
    interval: str,
    period: str,
) -> tuple[list[float] | None, str | None]:
    now_fn = clock or time.time
    pause = sleep_fn or time.sleep
    ttl = cache_ttl_sec if cache_ttl_sec is not None else _scan_interval_sec()
    key = _cache_key(market, symbol, interval, period)
    if cache is not None:
        hit = cache.get(key)
        if hit and (now_fn() - hit[0]) <= ttl:
            return list(hit[1]), None
    try:
        if equity_fetch is None:
            from v4_equity_feed import fetch_public_candles as equity_fetch  # noqa: PLC0415
        payload = equity_fetch(
            market=market,
            symbol=symbol,
            interval=interval,
            period=period,
        )
        closes = _closes_from_bars(payload.get('bars') or [])
    except Exception as exc:
        reason = _rate_limit_reason(exc)
        if reason and fetch_state is not None:
            fetch_state['rate_limited'] = True
        if reason:
            return None, reason
        return None, f'FEED_ERROR:{type(exc).__name__}'
    if closes is None:
        return None, 'INSUFFICIENT_SERIES'
    if cache is not None:
        cache[key] = (now_fn(), list(closes))
    pause(_fetch_pause_sec())
    return closes, None


def _bars_cache_key(market: str, symbol: str, interval: str, period: str) -> str:
    return f'{market}|{symbol}|{interval}|{period}|bars'


def _equity_bars(
    market: str,
    symbol: str,
    *,
    equity_fetch: Callable[..., dict[str, Any]] | None,
    cache: dict[str, tuple[float, list[dict[str, float]]]] | None,
    cache_ttl_sec: int | None,
    clock: Callable[[], float] | None,
    sleep_fn: Callable[[float], None] | None,
    fetch_state: dict[str, bool] | None,
    interval: str,
    period: str,
) -> tuple[list[dict[str, float]] | None, str | None]:
    now_fn = clock or time.time
    pause = sleep_fn or time.sleep
    ttl = cache_ttl_sec if cache_ttl_sec is not None else _scan_interval_sec()
    key = _bars_cache_key(market, symbol, interval, period)
    if cache is not None:
        hit = cache.get(key)
        if hit and (now_fn() - hit[0]) <= ttl:
            return [dict(b) for b in hit[1]], None
    try:
        if equity_fetch is None:
            from v4_equity_feed import fetch_public_candles as equity_fetch  # noqa: PLC0415
        payload = equity_fetch(
            market=market,
            symbol=symbol,
            interval=interval,
            period=period,
        )
        series = _ohlc_from_bars(payload.get('bars') or [])
    except Exception as exc:
        reason = _rate_limit_reason(exc)
        if reason and fetch_state is not None:
            fetch_state['rate_limited'] = True
        if reason:
            return None, reason
        return None, f'FEED_ERROR:{type(exc).__name__}'
    if series is None:
        return None, 'INSUFFICIENT_SERIES'
    if cache is not None:
        cache[key] = (now_fn(), [dict(b) for b in series])
    pause(_fetch_pause_sec())
    return series, None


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


def _crypto_bars(
    symbol: str,
    *,
    crypto_fetch: Callable[..., dict[str, Any]] | None,
) -> tuple[list[dict[str, float]] | None, str | None]:
    try:
        if crypto_fetch is None:
            from v4_crypto_feed import fetch_public_candles as crypto_fetch  # noqa: PLC0415
        payload = crypto_fetch(symbol=symbol, interval='1h', limit=100)
        series = _ohlc_from_bars(payload.get('bars') or [])
    except Exception as exc:
        return None, f'FEED_ERROR:{type(exc).__name__}'
    if series is None:
        return None, 'INSUFFICIENT_SERIES'
    return series, None


def _bar_volume(bar: dict[str, Any]) -> float:
    raw = bar.get('volume')
    if raw is None:
        return 0.0
    return float(raw)


def _inspect_bars_from_feed(bars: list[Any]) -> list[dict[str, Any]] | None:
    if not isinstance(bars, list) or len(bars) < 6:
        return None
    out: list[dict[str, Any]] = []
    for bar in bars:
        if not isinstance(bar, dict):
            return None
        try:
            at = str(bar.get('at_utc') or bar.get('at') or '')
            if not at:
                return None
            out.append(
                {
                    'at': at,
                    'close': _bar_close(bar),
                    'high': _bar_high(bar),
                    'low': _bar_low(bar),
                    'volume': _bar_volume(bar),
                },
            )
        except (KeyError, TypeError, ValueError):
            return None
    return out


def quality_verified_from_feed_bars(bars: list[Any]) -> bool:
    """True when all completed bars came from the validated public candle fetchers."""
    if not isinstance(bars, list) or len(bars) < 6:
        return False
    return all(isinstance(b, dict) and b.get('complete') for b in bars)


def opportunity_bars_for(
    market: str,
    symbol: str,
    *,
    equity_fetch: Callable[..., dict[str, Any]] | None = None,
    crypto_fetch: Callable[..., dict[str, Any]] | None = None,
    cache: dict[str, tuple[float, tuple[list[dict[str, Any]], bool]]] | None = None,
    cache_ttl_sec: int | None = None,
    clock: Callable[[], float] | None = None,
    sleep_fn: Callable[[float], None] | None = None,
    fetch_state: dict[str, bool] | None = None,
    interval: str = '1h',
    period: str = '1mo',
) -> tuple[list[dict[str, Any]] | None, bool, str | None]:
    """Hourly inspect bars with at/volume, quality flag, or (None, False, reason)."""
    mkt = str(market or '').strip().upper()
    sym = str(symbol or '').strip().upper()
    cache_key = f'opp|{mkt}|{sym}|{interval}|{period}'
    now_fn = clock or time.time
    ttl = cache_ttl_sec if cache_ttl_sec is not None else _scan_interval_sec()
    if cache is not None:
        hit = cache.get(cache_key)
        if hit and (now_fn() - hit[0]) <= ttl:
            bars, quality = hit[1]
            return [dict(b) for b in bars], quality, None
    payload, err = _fetch_opportunity_payload(
        mkt,
        sym,
        equity_fetch=equity_fetch,
        crypto_fetch=crypto_fetch,
        fetch_state=fetch_state,
        interval=interval,
        period=period,
    )
    if err:
        return None, False, err
    raw = payload.get('bars') or []
    inspect_bars = _inspect_bars_from_feed(raw)
    if inspect_bars is None:
        return None, False, 'INSUFFICIENT_SERIES'
    quality = quality_verified_from_feed_bars(raw)
    if cache is not None:
        cache[cache_key] = (now_fn(), (list(inspect_bars), quality))
    pause = sleep_fn or time.sleep
    pause(_fetch_pause_sec())
    return inspect_bars, quality, None


def _fetch_opportunity_payload(
    market: str,
    symbol: str,
    *,
    equity_fetch: Callable[..., dict[str, Any]] | None,
    crypto_fetch: Callable[..., dict[str, Any]] | None,
    fetch_state: dict[str, bool] | None,
    interval: str,
    period: str,
) -> tuple[dict[str, Any], str | None]:
    if market in _MARKET_EQUITY:
        try:
            if equity_fetch is None:
                from v4_equity_feed import fetch_public_candles as equity_fetch  # noqa: PLC0415
            payload = equity_fetch(
                market=market,
                symbol=symbol,
                interval=interval,
                period=period,
            )
        except Exception as exc:
            reason = _rate_limit_reason(exc)
            if reason and fetch_state is not None:
                fetch_state['rate_limited'] = True
            if reason:
                return {}, reason
            return {}, f'FEED_ERROR:{type(exc).__name__}'
        return payload, None
    if market == 'CRYPTO':
        try:
            if crypto_fetch is None:
                from v4_crypto_feed import fetch_public_candles as crypto_fetch  # noqa: PLC0415
            payload = crypto_fetch(symbol=symbol, interval='1h', limit=100)
        except Exception as exc:
            return {}, f'FEED_ERROR:{type(exc).__name__}'
        return payload, None
    return {}, 'MARKET_UNSUPPORTED'