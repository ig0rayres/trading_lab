"""Read-only Alpaca PAPER account audit. No order mutation imports or methods.

Operator decision 2026-12-17: live USD/BRL quote first (v4_equity_feed.fetch_usd_brl_quote);
USD_BRL_REFERENCE is fallback when the quote fails. Guessed rates remain forbidden.
"""
import argparse
import json
import os
import time
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Callable
from urllib.request import Request, urlopen

PAPER_URL = 'https://paper-api.alpaca.markets'
_FX_RESOLVE_CACHE: tuple[float, dict[str, Any]] | None = None


def amount(x):
    try:
        d = Decimal(str(x))
        if not d.is_finite():
            raise ValueError('nonfinite')
        return d
    except (InvalidOperation, ValueError) as exc:
        raise ValueError('Invalid numeric value') from exc


def _fx_quote_ttl_seconds(env: dict[str, str]) -> float | None:
    raw = str(env.get('FX_QUOTE_TTL_SEC', '')).strip()
    if not raw:
        return None
    try:
        ttl = float(raw)
    except (TypeError, ValueError):
        return None
    return ttl if ttl > 0 else None


def _env_usd_brl_reference(env: dict[str, str]) -> Decimal | None:
    from v4_equity_feed import FX_MAX_BRL_PER_USD, FX_MIN_BRL_PER_USD  # noqa: PLC0415

    ref = str(env.get('USD_BRL_REFERENCE') or '').strip()
    if not ref:
        return None
    try:
        fx = amount(ref)
    except ValueError:
        return None
    if FX_MIN_BRL_PER_USD <= fx <= FX_MAX_BRL_PER_USD:
        return fx
    return None


def _resolve_usd_brl_uncached(
    env: dict[str, str],
    *,
    now_seconds: int | None,
    fetch: Callable[..., dict[str, Any]] | None,
) -> dict[str, Any]:
    if fetch is None:
        from v4_equity_feed import fetch_usd_brl_quote as fetch  # noqa: PLC0415

    quote = fetch(env=env, now_seconds=now_seconds)
    if isinstance(quote, dict) and quote.get('status') == 'ok' and quote.get('rate') is not None:
        return {
            'status': 'ok',
            'rate': quote['rate'],
            'source': 'live_quote',
            'as_of_utc': quote.get('as_of_utc'),
        }
    quote_err = str(quote.get('status') if isinstance(quote, dict) else '') or 'FX_MISSING'
    env_fx = _env_usd_brl_reference(env)
    if env_fx is not None:
        return {
            'status': 'ok',
            'rate': env_fx,
            'source': 'env_fallback',
            'as_of_utc': None,
        }
    return {'status': quote_err, 'rate': None, 'source': 'live_quote', 'as_of_utc': None}


def resolve_usd_brl(
    env: dict[str, str] | None = None,
    *,
    now_seconds: int | None = None,
    fetch: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    env = env if env is not None else os.environ
    ttl = _fx_quote_ttl_seconds(env)
    global _FX_RESOLVE_CACHE
    if ttl is not None and _FX_RESOLVE_CACHE is not None:
        cached_at, cached = _FX_RESOLVE_CACHE
        if (time.monotonic() - cached_at) < ttl:
            return dict(cached)
    resolved = _resolve_usd_brl_uncached(env, now_seconds=now_seconds, fetch=fetch)
    if (
        ttl is not None
        and resolved.get('status') == 'ok'
        and resolved.get('source') == 'live_quote'
    ):
        _FX_RESOLVE_CACHE = (time.monotonic(), dict(resolved))
    return resolved


def validate_env(env, *, now_seconds=None, fetch=None):
    if env.get('LIVE_TRADING_ENABLED', 'false').lower() != 'false':
        raise ValueError('LIVE_TRADING_ENABLED must be false')
    if env.get('ALPACA_PAPER_TRADE', '').lower() != 'true':
        raise ValueError('ALPACA_PAPER_TRADE must be true')
    if env.get('ALPACA_BASE_URL', '').rstrip('/') != PAPER_URL:
        raise ValueError('Paper endpoint mismatch')
    if not env.get('ALPACA_API_KEY') or not env.get('ALPACA_SECRET_KEY'):
        raise ValueError('Paper credentials missing')
    resolved = resolve_usd_brl(env, now_seconds=now_seconds, fetch=fetch)
    if resolved.get('status') != 'ok' or resolved.get('rate') is None:
        raise ValueError(str(resolved.get('status') or 'FX_MISSING'))
    return amount(resolved['rate'])


def get_json(endpoint, env, opener=urlopen):
    allow_exact = (
        '/v2/account',
        '/v2/positions',
        '/v2/orders?status=open&limit=500',
        '/v2/clock',
    )
    if endpoint not in allow_exact and not str(endpoint).startswith('/v2/assets/'):
        raise ValueError('GET endpoint not allowlisted')
    req = Request(PAPER_URL + endpoint, headers={
        'APCA-API-KEY-ID': env['ALPACA_API_KEY'],
        'APCA-API-SECRET-KEY': env['ALPACA_SECRET_KEY'],
    }, method='GET')
    with opener(req, timeout=15) as response:
        return json.load(response)


def short_sell_asset_block(
    symbol: str,
    env: dict,
    broker_get=None,
) -> str | None:
    from us_equity_symbol import normalize_us_symbol  # noqa: PLC0415

    canonical = normalize_us_symbol(str(symbol or ''))
    if canonical is None:
        return 'INVALID_SYMBOL'
    getter = broker_get or get_json
    try:
        asset = getter(f'/v2/assets/{canonical}', env)
    except Exception:
        return 'ASSET_FETCH_FAILED'
    reasons = shortable_asset_reasons(asset)
    return reasons[0] if reasons else None


def shortable_asset_reasons(asset: dict) -> list[str]:
    if not isinstance(asset, dict):
        return ['NOT_SHORTABLE']
    reasons: list[str] = []
    if not asset.get('shortable'):
        reasons.append('NOT_SHORTABLE')
    if not asset.get('easy_to_borrow'):
        reasons.append('NOT_EASY_TO_BORROW')
    return reasons


def audit(account, positions, orders, fx, *, short_paper_enabled: bool | None = None):
    cap_brl = Decimal('5000')
    cap_usd = cap_brl / fx
    risk_usd = Decimal('50') / fx
    equity = amount(account.get('equity', '0'))
    cash = amount(account.get('cash', '0'))
    if not isinstance(positions, list) or not isinstance(orders, list):
        raise ValueError('Unexpected Alpaca positions/orders response')
    long_exposure = Decimal('0')
    short_symbols = []
    for p in positions:
        side = str(p.get('side', '')).lower()
        val = amount(p.get('market_value', '0'))
        if side != 'long' or val < 0:
            short_symbols.append(p.get('symbol', 'UNKNOWN'))
        else:
            long_exposure += val
    flags = []
    if account.get('status') != 'ACTIVE': flags.append('ACCOUNT_NOT_ACTIVE')
    if account.get('currency') != 'USD': flags.append('CURRENCY_NOT_USD')
    if account.get('trading_blocked'): flags.append('BROKER_TRADING_BLOCKED')
    if len(positions) > 3: flags.append('OVER_THREE_POSITIONS')
    short_on = short_paper_enabled
    if short_on is None:
        short_on = os.environ.get('PAPER_SHORT_ENABLED', 'true').lower() == 'true'
    if short_symbols and not short_on:
        flags.append('SHORT_POSITION_FOUND')
    if long_exposure > cap_usd: flags.append('CAPITAL_LIMIT_EXCEEDED')
    if orders: flags.append('OPEN_ORDERS_REQUIRE_REVIEW')
    if equity <= 0 or cash < 0: flags.append('ACCOUNT_EQUITY_OR_CASH_INVALID')
    # A read-only snapshot cannot prove 1% stop risk or absence of leverage.
    flags.extend(['ORDER_RISK_NOT_VERIFIED', 'LEVERAGE_POLICY_NOT_ENFORCED'])
    return {
        'status': 'READ_ONLY_DIAGNOSTIC_NO_ORDERS',
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'broker': 'alpaca', 'endpoint': PAPER_URL,
        'reference_fx_brl_per_usd': str(fx),
        'capital_ceiling_brl': str(cap_brl),
        'capital_ceiling_usd': str(cap_usd.quantize(Decimal('0.01'))),
        'planned_risk_per_trade_brl': '50.00',
        'planned_risk_per_trade_usd': str(risk_usd.quantize(Decimal('0.01'))),
        'max_positions': 3, 'account_status': account.get('status'),
        'account_currency': account.get('currency'),
        'account_equity_usd': str(equity), 'account_cash_usd': str(cash),
        'open_positions': len(positions), 'long_market_exposure_usd': str(long_exposure),
        'open_orders': len(orders), 'short_symbols': short_symbols,
        'account_shorting_enabled': account.get('shorting_enabled') is True,
        'flags': flags, 'paper_execution_authorized': False,
        'live_execution_authorized': False,
        'notes': ['Read-only snapshot; cannot enforce limits on future orders.',
                  'Swing-trade gaps may exceed planned stop loss.',
                  'FX is a user-supplied reference rate, not a live quote.']
                  + ([f'SHORT_POSITION_FOUND informational: {short_symbols}']
                     if short_symbols and short_on else []),
    }


def main():
    parser = argparse.ArgumentParser(description='Alpaca paper read-only diagnostic')
    parser.add_argument('--output', default='/app/reports/paper/paper-audit.json')
    args = parser.parse_args()
    env = os.environ
    try:
        fx = validate_env(env)
        result = audit(get_json('/v2/account', env), get_json('/v2/positions', env),
                       get_json('/v2/orders?status=open&limit=500', env), fx)
    except Exception as exc:
        # Avoid echoing secrets or request headers in exceptions.
        raise SystemExit('Paper read-only audit failed: ' + type(exc).__name__ + '. Verify environment, API access and FX reference.')
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
