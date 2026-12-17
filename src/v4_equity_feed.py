"""Read-only public Yahoo chart collector for US and B3 research.

No guarantee of provider availability, exchange licensing, or independent price
verification. Never usable by an execution adapter without separate validation.

Operator decision 2026-12-17: public USD/BRL quotes (Yahoo chart) are allowed for
paper diagnostics; guessing or silent default rates remains forbidden.
"""
import argparse
import hashlib
import json
import os
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

ENDPOINT = 'https://query1.finance.yahoo.com/v8/finance/chart/'
MAX_BYTES = 3_000_000
INTERVALS = {'1d', '1h'}
RANGES = {'5d', '1mo', '3mo'}
FX_SYMBOL = 'USDBRL=X'
FX_MIN_BRL_PER_USD = Decimal('2')
FX_MAX_BRL_PER_USD = Decimal('12')
FX_STALE_AFTER_SEC = 3600
from us_equity_symbol import normalize_us_symbol, yahoo_chart_symbol

US_SYMBOL = re.compile(r'^[A-Z][A-Z0-9.]{0,9}$')
B3_SYMBOL = re.compile(r'^[A-Z]{4}[0-9]{1,2}$')


def _price(value):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError) as exc:
        raise ValueError('INVALID_PRICE') from exc
    if not result.is_finite() or result <= 0:
        raise ValueError('INVALID_PRICE')
    return str(result)


def _regular_market_from_meta(meta):
    if not isinstance(meta, dict):
        return None, None
    price = None
    try:
        if meta.get('regularMarketPrice') is not None:
            price = _price(meta['regularMarketPrice'])
    except ValueError:
        price = None
    time_utc = None
    raw_ts = meta.get('regularMarketTime')
    if type(raw_ts) is int and raw_ts >= 0:
        time_utc = datetime.fromtimestamp(raw_ts, timezone.utc).isoformat()
    return price, time_utc


def _chart_result_meta(payload, *, market, symbol):
    if not isinstance(payload, dict):
        raise ValueError('INVALID_RESPONSE')
    try:
        chart = payload['chart']
        if chart.get('error') is not None:
            raise ValueError('PROVIDER_ERROR')
        results = chart['result']
        if not isinstance(results, list) or len(results) != 1:
            raise ValueError('INVALID_RESULTS')
        meta = results[0]['meta']
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError('INVALID_RESPONSE_SHAPE') from exc
    query_symbol, currency = validate_symbol(market, symbol)
    if meta.get('currency') != currency or meta.get('symbol', '').upper() != query_symbol:
        raise ValueError('SYMBOL_OR_CURRENCY_MISMATCH')
    if meta.get('instrumentType') not in ('EQUITY', 'ETF'):
        raise ValueError('UNSUPPORTED_INSTRUMENT')
    return meta


def _us_today_session_open_utc(now_seconds: int):
    from zoneinfo import ZoneInfo

    now = datetime.fromtimestamp(now_seconds, timezone.utc)
    ny = now.astimezone(ZoneInfo('America/New_York'))
    try:
        from original import load_original

        sess = load_original().entry.session(ny.date())
    except Exception:
        return None
    if sess is None:
        return None
    open_t, _close_t = sess
    open_local = datetime.combine(ny.date(), open_t, tzinfo=ZoneInfo('America/New_York'))
    return open_local.astimezone(timezone.utc)


def _regular_market_time_fresh(price_time_utc: str, now_seconds: int) -> bool:
    try:
        price_dt = datetime.fromisoformat(str(price_time_utc).replace('Z', '+00:00'))
    except (TypeError, ValueError):
        return False
    if price_dt.tzinfo is None:
        price_dt = price_dt.replace(tzinfo=timezone.utc)
    open_utc = _us_today_session_open_utc(now_seconds)
    if open_utc is not None:
        return price_dt >= open_utc
    from gate_b_session import within_regular_session

    now = datetime.fromtimestamp(now_seconds, timezone.utc)
    if not within_regular_session(now):
        return False
    from zoneinfo import ZoneInfo

    ny = ZoneInfo('America/New_York')
    return price_dt.astimezone(ny).date() == now.astimezone(ny).date()


def validate_symbol(market, symbol):
    if not isinstance(symbol, str) or symbol != symbol.upper():
        raise ValueError('INVALID_SYMBOL')
    if market == 'B3_EQUITY' and B3_SYMBOL.fullmatch(symbol):
        return symbol + '.SA', 'BRL'
    if market == 'US_EQUITY':
        canonical = normalize_us_symbol(symbol)
        if canonical is not None:
            return yahoo_chart_symbol(canonical), 'USD'
    raise ValueError('INVALID_MARKET_OR_SYMBOL')


def parse_chart(payload, *, market, symbol, interval, now_seconds=None):
    query_symbol, currency = validate_symbol(market, symbol)
    if interval not in INTERVALS or not isinstance(payload, dict):
        raise ValueError('INVALID_RESPONSE')
    try:
        chart = payload['chart']
        if chart.get('error') is not None:
            raise ValueError('PROVIDER_ERROR')
        results = chart['result']
        if not isinstance(results, list) or len(results) != 1:
            raise ValueError('INVALID_RESULTS')
        result = results[0]
        meta = result['meta']
        reg_price, reg_time = _regular_market_from_meta(meta)
        timestamps = result['timestamp']
        quote = result['indicators']['quote'][0]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError('INVALID_RESPONSE_SHAPE') from exc
    if meta.get('currency') != currency or meta.get('symbol', '').upper() != query_symbol:
        raise ValueError('SYMBOL_OR_CURRENCY_MISMATCH')
    if meta.get('instrumentType') not in ('EQUITY', 'ETF'):
        raise ValueError('UNSUPPORTED_INSTRUMENT')
    if not isinstance(timestamps, list) or not 1 <= len(timestamps) <= 2000:
        raise ValueError('INVALID_TIMESTAMPS')
    if not all(isinstance(quote.get(k), list) and len(quote[k]) == len(timestamps) for k in ('open', 'high', 'low', 'close')):
        raise ValueError('INVALID_PRICE_ARRAYS')
    now_seconds = now_seconds if now_seconds is not None else int(datetime.now(timezone.utc).timestamp())
    if type(now_seconds) is not int:
        raise ValueError('INVALID_CLOCK')
    period = 86400 if interval == '1d' else 3600
    bars = []
    previous = -1
    for idx, ts in enumerate(timestamps):
        if type(ts) is not int or ts <= previous or ts < 0:
            raise ValueError('UNSORTED_TIMESTAMP')
        previous = ts
        prices = [quote[k][idx] for k in ('open', 'high', 'low', 'close')]
        if any(p is None for p in prices):
            continue  # explicit vendor missing bar, not a fabricated price
        vol_raw = None
        vol_list = quote.get('volume')
        if isinstance(vol_list, list) and idx < len(vol_list):
            vol_raw = vol_list[idx]
        op, hi, lo, cl = map(_price, prices)
        if Decimal(lo) > min(Decimal(op), Decimal(cl)) or Decimal(hi) < max(Decimal(op), Decimal(cl)):
            raise ValueError('INVALID_OHLC')
        # Conservative daily completion: do not include today's daily bar.
        dt = datetime.fromtimestamp(ts, timezone.utc)
        now_dt = datetime.fromtimestamp(now_seconds, timezone.utc)
        if interval == '1d' and dt.date() >= now_dt.date():
            continue
        if interval == '1h' and ts + period > now_seconds:
            continue
        bar = {'at_utc': dt.isoformat(), 'open': op, 'high': hi,
               'low': lo, 'close': cl, 'complete': True, 'verified': False}
        if vol_raw is not None:
            try:
                bar['volume'] = float(vol_raw)
            except (TypeError, ValueError):
                pass
        bars.append(bar)
    if not bars:
        raise ValueError('NO_COMPLETED_BARS')
    return {
        'market': market,
        'symbol': symbol,
        'denomination': currency,
        'bars': bars,
        'bar_count': len(bars),
        'regular_market_price': reg_price,
        'regular_market_time_utc': reg_time,
        'venue': 'YAHOO_PUBLIC_CHART',
        'source': ENDPOINT,
        'provenance_level': 'SINGLE_PUBLIC_DATA_PROVIDER',
        'independent_market_verification': False,
        'usable_for_live_trading': False,
    }


def _fx_chart_meta(payload):
    if not isinstance(payload, dict):
        return None
    try:
        chart = payload['chart']
        if chart.get('error') is not None:
            return None
        results = chart['result']
        if not isinstance(results, list) or len(results) != 1:
            return None
        meta = results[0]['meta']
    except (KeyError, IndexError, TypeError):
        return None
    return meta if isinstance(meta, dict) else None


def _fx_quote_error(status, *, source='yahoo'):
    return {'status': status, 'source': source}


def _fx_rate_in_sanity_range(price_str):
    try:
        rate = Decimal(price_str)
    except InvalidOperation:
        return False
    return FX_MIN_BRL_PER_USD <= rate <= FX_MAX_BRL_PER_USD


def _fx_market_time_stale(time_utc, now_seconds):
    if not time_utc:
        return True
    try:
        price_dt = datetime.fromisoformat(str(time_utc).replace('Z', '+00:00'))
    except (TypeError, ValueError):
        return True
    if price_dt.tzinfo is None:
        price_dt = price_dt.replace(tzinfo=timezone.utc)
    age = now_seconds - int(price_dt.timestamp())
    return age > FX_STALE_AFTER_SEC


def _fetch_usd_brl_chart_json(*, opener=None):
    url = ENDPOINT + urllib.parse.quote(FX_SYMBOL, safe='=.') + '?' + urllib.parse.urlencode(
        {'interval': '1d', 'range': '1mo'},
    )
    request = urllib.request.Request(
        url,
        headers={'User-Agent': 'TradingLabResearch/4.0', 'Accept': 'application/json'},
    )
    opener = opener or urllib.request.urlopen
    with opener(request, timeout=10) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('RESPONSE_TOO_LARGE')
    try:
        return json.loads(raw)
    except (UnicodeError, ValueError) as exc:
        raise ValueError('INVALID_JSON') from exc


def fetch_usd_brl_quote(*, opener=None, now_seconds=None, env=None):
    env = env if env is not None else os.environ
    if env.get('LIVE_TRADING_ENABLED', 'false').lower() != 'false':
        return _fx_quote_error('LIVE_TRADING_ENABLED')
    now_seconds = now_seconds if now_seconds is not None else int(datetime.now(timezone.utc).timestamp())
    if type(now_seconds) is not int:
        return _fx_quote_error('FX_MISSING')
    try:
        payload = _fetch_usd_brl_chart_json(opener=opener)
    except (OSError, ValueError):
        return _fx_quote_error('FX_MISSING')
    meta = _fx_chart_meta(payload)
    if meta is None:
        return _fx_quote_error('FX_MISSING')
    if meta.get('instrumentType') != 'CURRENCY':
        return _fx_quote_error('UNSUPPORTED_INSTRUMENT')
    price, time_utc = _regular_market_from_meta(meta)
    if price is None:
        return _fx_quote_error('FX_MISSING')
    if not _fx_rate_in_sanity_range(price):
        return _fx_quote_error('FX_OUT_OF_RANGE')
    if _fx_market_time_stale(time_utc, now_seconds):
        return _fx_quote_error('FX_STALE')
    return {
        'status': 'ok',
        'rate': float(price),
        'as_of_utc': time_utc,
        'source': 'yahoo',
        'symbol': FX_SYMBOL,
    }


def _fetch_yahoo_chart_json(*, market, symbol, interval='1d', period='1mo', opener=None):
    provider_symbol, _ = validate_symbol(market, symbol)
    if interval not in INTERVALS or period not in RANGES:
        raise ValueError('INVALID_REQUEST')
    url = ENDPOINT + urllib.parse.quote(provider_symbol, safe='.') + '?' + urllib.parse.urlencode(
        {'interval': interval, 'range': period},
    )
    request = urllib.request.Request(
        url,
        headers={'User-Agent': 'TradingLabResearch/4.0', 'Accept': 'application/json'},
    )
    opener = opener or urllib.request.urlopen
    with opener(request, timeout=10) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('RESPONSE_TOO_LARGE')
    try:
        return json.loads(raw)
    except (UnicodeError, ValueError) as exc:
        raise ValueError('INVALID_JSON') from exc


def latest_market_price(symbol, *, now_seconds=None, opener=None):
    now_seconds = now_seconds if now_seconds is not None else int(datetime.now(timezone.utc).timestamp())
    if type(now_seconds) is not int:
        raise ValueError('INVALID_CLOCK')
    try:
        payload = _fetch_yahoo_chart_json(
            market='US_EQUITY',
            symbol=symbol,
            interval='1h',
            period='5d',
            opener=opener,
        )
        meta = _chart_result_meta(payload, market='US_EQUITY', symbol=symbol)
    except ValueError as exc:
        return None, str(exc)
    price, time_utc = _regular_market_from_meta(meta)
    if price is None or time_utc is None:
        return None, 'PRICE_UNAVAILABLE'
    if not _regular_market_time_fresh(time_utc, now_seconds):
        return None, 'PRICE_STALE'
    return float(price), None


def fetch_public_candles(*, market, symbol, interval='1d', period='1mo', now_seconds=None, opener=None):
    provider_symbol, _ = validate_symbol(market, symbol)
    if interval not in INTERVALS or period not in RANGES:
        raise ValueError('INVALID_REQUEST')
    url = ENDPOINT + urllib.parse.quote(provider_symbol, safe='.') + '?' + urllib.parse.urlencode(
        {'interval': interval, 'range': period},
    )
    request = urllib.request.Request(
        url,
        headers={'User-Agent': 'TradingLabResearch/4.0', 'Accept': 'application/json'},
    )
    opener = opener or urllib.request.urlopen
    with opener(request, timeout=10) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('RESPONSE_TOO_LARGE')
    try:
        payload = json.loads(raw)
    except (UnicodeError, ValueError) as exc:
        raise ValueError('INVALID_JSON') from exc
    result = parse_chart(payload, market=market, symbol=symbol, interval=interval, now_seconds=now_seconds)
    result['source_sha256'] = hashlib.sha256(raw).hexdigest()
    result['query_interval'] = interval
    return result


def main():
    parser = argparse.ArgumentParser(description='Read-only public chart collector, Shadow only')
    parser.add_argument('--market', choices=['US_EQUITY', 'B3_EQUITY'], required=True)
    parser.add_argument('--symbol', required=True)
    parser.add_argument('--interval', choices=sorted(INTERVALS), default='1d')
    parser.add_argument('--period', choices=sorted(RANGES), default='1mo')
    args = parser.parse_args()
    try:
        result = fetch_public_candles(market=args.market, symbol=args.symbol, interval=args.interval, period=args.period)
        result['status'] = 'RESEARCH_ONLY'
        status = 0
    except Exception as exc:
        result = {'status': 'BLOCKED', 'reason': str(exc), 'usable_for_live_trading': False}
        status = 2
    print(json.dumps(result, indent=2))
    return status


if __name__ == '__main__':
    raise SystemExit(main())
