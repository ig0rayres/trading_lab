"""Scan momentum, ta_barato, and mean_reversion; enqueue signed demo tickets (orders_sent always 0)."""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from day_radar import bars_from_yahoo  # momentum path uses fetch_live -> bars_from_yahoo
from gate_b_session import within_signal_session
from strategy_catalog import gate_b_strategy_reject

_BAR_PARSER = bars_from_yahoo

_NATIVE_KEYS = ('momentum', 'ta_barato', 'mean_reversion')
_DEDUPE_NAME = 'native_strategy_dedupe.json'
_STATUS_NAME = 'native_strategy_scan.json'
_SNAPSHOT_NAME = 'native_strategy_opportunities.json'
_DEFAULT_QUEUE = Path(os.environ.get('PENDING_SIGNAL_QUEUE', '/app/reports/signals/pending'))


def _day_radar_interval_sec() -> int:
    try:
        return int(os.environ.get('DAY_RADAR_INTERVAL_SEC', '900'))
    except ValueError:
        return 900


def _capped_universe(root: Path) -> list[dict[str, str]]:
    from timesfm_scan import _cap_universe, load_settings, universe  # noqa: PLC0415

    settings = load_settings(Path(root))
    return _cap_universe(universe(Path(root)), settings.get('max_symbols'))


def _lab_bars_from_day_radar(bars: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for b in bars:
        day = str(b.get('day') or '')
        tm = str(b.get('time') or '09:30')
        out.append(
            {
                'timestamp': f'{day}T{tm}:00-04:00',
                'session': day,
                'open': float(b['open']),
                'high': float(b['high']),
                'low': float(b['low']),
                'close': float(b['close']),
                'volume': float(b.get('volume') or 0),
            },
        )
    return out


def _read_day_report(root: Path) -> dict[str, Any] | None:
    path = Path(root) / 'day' / 'latest.json'
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    return payload if isinstance(payload, dict) else None


def _momentum_opportunities(
    report: dict[str, Any] | None,
    *,
    now: datetime,
    fetch: Callable[..., list[dict[str, Any]]],
    exit_mod: Any,
) -> list[dict[str, Any]]:
    from lab import build_momentum_ticket

    out: list[dict[str, Any]] = []
    candidates = (report or {}).get('candidates') or []
    for row in candidates:
        symbol = str(row.get('symbol') or '').upper()
        if not symbol:
            continue
        raw = row.get('intraday_bars') or []
        bars = _lab_bars_from_day_radar(raw) if raw else _lab_bars_from_day_radar(fetch(symbol, now))
        if not bars:
            continue
        for side in ('buy', 'sell'):
            built = build_momentum_ticket(bars, side=side, exit_mod=exit_mod)
            if not built.get('ok'):
                continue
            ticket = built['ticket']
            out.append(
                {
                    'strategy_key': 'momentum',
                    'market': 'US_EQUITY',
                    'symbol': symbol,
                    'side': side,
                    'bar_key': f'{side[0]}-{len(bars)}',
                    'ticket': ticket,
                },
            )
    return out


def _ta_barato_opportunities(
    entries: list[dict[str, str]],
    *,
    opportunity_bars: Callable[..., tuple[list[dict[str, Any]] | None, bool, str | None]],
    operation_params: dict[str, Any],
) -> list[dict[str, Any]]:
    from market_opportunities import build_ta_barato_ticket

    out: list[dict[str, Any]] = []
    for row in entries:
        market = str(row.get('market') or '').upper()
        symbol = str(row.get('symbol') or '').upper()
        if market not in {'US_EQUITY', 'B3_EQUITY', 'CRYPTO'} or not symbol:
            continue
        bars, quality, err = opportunity_bars(market, symbol)
        if err or not bars:
            continue
        display = symbol.replace('.SA', '')
        for side in ('buy', 'sell'):
            item = {
                'market': market,
                'symbol': display,
                'bars': bars,
                'quality_verified': quality,
                'event_reviewed': False,
            }
            built = build_ta_barato_ticket(item, side=side, operation_params=operation_params)
            if not built.get('ok'):
                continue
            out.append(
                {
                    'strategy_key': 'ta_barato',
                    'market': market,
                    'symbol': display,
                    'side': side,
                    'bar_key': 'tb',
                    'ticket': built['ticket'],
                },
            )
    return out


def _mean_reversion_opportunities(
    entries: list[dict[str, str]],
    *,
    now: datetime,
    daily_fetch: Callable[..., list[float]],
    bars_for: Callable[..., tuple[list[dict[str, float]] | None, str | None]],
    operation_params: dict[str, Any],
    scanner: Any,
) -> list[dict[str, Any]]:
    from mean_reversion import build_mean_reversion_ticket

    out: list[dict[str, Any]] = []
    for row in entries:
        if str(row.get('market') or '').upper() != 'US_EQUITY':
            continue
        symbol = str(row.get('symbol') or '').upper()
        if not symbol:
            continue
        closes = daily_fetch(symbol, now)
        if not closes:
            continue
        struct_bars, err = bars_for('US_EQUITY', symbol)
        if err or not struct_bars:
            continue
        for side in ('buy', 'sell'):
            built = build_mean_reversion_ticket(
                daily_closes=closes,
                structure_bars=struct_bars,
                side=side,
                operation_params=operation_params,
                market='US_EQUITY',
                scanner=scanner,
            )
            if not built.get('ok'):
                continue
            out.append(
                {
                    'strategy_key': 'mean_reversion',
                    'market': 'US_EQUITY',
                    'symbol': symbol,
                    'side': side,
                    'bar_key': 'mr',
                    'ticket': built['ticket'],
                },
            )
    return out


def fetch_upstream_daily_closes(symbol: str, now: datetime, scanner: Any) -> list[float]:
    try:
        path = scanner.chart_path(symbol, '3mo', '1d')
        raw = scanner.yahoo_get(path)
        series = scanner.parse_chart(raw, symbol)
        pairs = scanner.daily_closes(series, now)
    except Exception:
        return []
    return [close for _day, close in pairs]


def _default_daily_fetch(symbol: str, now: datetime, scanner: Any) -> list[float]:
    return fetch_upstream_daily_closes(symbol, now, scanner)


def _default_bars_for(market: str, symbol: str, **kwargs: Any) -> tuple[list[dict[str, float]] | None, str | None]:
    from timesfm_series import bars_for  # noqa: PLC0415

    return bars_for(market, symbol, **kwargs)


def _default_opportunity_bars(
    market: str,
    symbol: str,
    **kwargs: Any,
) -> tuple[list[dict[str, Any]] | None, bool, str | None]:
    from timesfm_series import opportunity_bars_for  # noqa: PLC0415

    return opportunity_bars_for(market, symbol, **kwargs)


def collect_opportunities(
    root: Path,
    *,
    now: datetime,
    momentum_fetch: Callable[..., list[dict[str, Any]]] | None = None,
    bars_for: Callable[..., tuple[list[dict[str, float]] | None, str | None]] | None = None,
    opportunity_bars: Callable[..., tuple[list[dict[str, Any]] | None, bool, str | None]] | None = None,
    daily_fetch: Callable[..., list[float]] | None = None,
    exit_mod: Any | None = None,
    day_report: dict[str, Any] | None = None,
    scanner: Any | None = None,
    series_cache: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    from day_radar import fetch_live

    root = Path(root)
    report = day_report if day_report is not None else _read_day_report(root)
    if exit_mod is None:
        from original import load_original

        exit_mod = load_original().exit
    if scanner is None:
        from original import load_original

        scanner = load_original().scanner
    momentum_fetch = momentum_fetch or fetch_live
    op = _operation_settings(root)
    cache = series_cache if series_cache is not None else {}
    cache_kw = {'cache': cache}
    bars_fn = bars_for or (lambda m, s: _default_bars_for(m, s, **cache_kw))
    opp_fn = opportunity_bars or (lambda m, s: _default_opportunity_bars(m, s, **cache_kw))
    daily_fn = daily_fetch or (lambda sym, clock: _default_daily_fetch(sym, clock, scanner))
    entries = _capped_universe(root)
    opps: list[dict[str, Any]] = []
    opps.extend(_momentum_opportunities(report, now=now, fetch=momentum_fetch, exit_mod=exit_mod))
    opps.extend(_ta_barato_opportunities(entries, opportunity_bars=opp_fn, operation_params=op))
    opps.extend(
        _mean_reversion_opportunities(
            entries,
            now=now,
            daily_fetch=daily_fn,
            bars_for=bars_fn,
            operation_params=op,
            scanner=scanner,
        ),
    )
    return opps


def _snapshot_path(root: Path) -> Path:
    return Path(root) / 'intelligence' / _SNAPSHOT_NAME


def persist_opportunities_snapshot(root: Path, opportunities: list[dict[str, Any]], *, now: datetime) -> None:
    path = _snapshot_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {
        'as_of_utc': now.astimezone(timezone.utc).isoformat(),
        'opportunities': opportunities,
    }
    path.write_text(json.dumps(body, indent=2), encoding='utf-8')


def _snapshot_stale(as_of_raw: str, now: datetime) -> bool:
    try:
        as_of = datetime.fromisoformat(str(as_of_raw).replace('Z', '+00:00'))
        if as_of.tzinfo is None:
            as_of = as_of.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return True
    age = (now.astimezone(timezone.utc) - as_of.astimezone(timezone.utc)).total_seconds()
    return age > _day_radar_interval_sec()


def load_opportunities_snapshot(root: Path, *, now: datetime) -> list[dict[str, Any]] | None:
    path = _snapshot_path(root)
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    if not isinstance(payload, dict):
        return None
    if _snapshot_stale(str(payload.get('as_of_utc') or ''), now):
        return None
    opps = payload.get('opportunities')
    return opps if isinstance(opps, list) else None


def _operation_settings(root: Path) -> dict[str, Any]:
    from operation_params import load_settings

    return load_settings(Path(root))


def _dedupe_path(root: Path) -> Path:
    return Path(root) / 'intelligence' / _DEDUPE_NAME


def _load_dedupe(root: Path) -> set[str]:
    path = _dedupe_path(root)
    if not path.is_file():
        return set()
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
        ids = payload.get('signal_ids') or []
        return {str(x) for x in ids}
    except (OSError, ValueError, TypeError):
        return set()


def _persist_dedupe(root: Path, ids: set[str]) -> None:
    path = _dedupe_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(ids)[-500:]
    path.write_text(json.dumps({'signal_ids': ordered}, indent=2), encoding='utf-8')


def _fx_from_env() -> tuple[float | None, str | None]:
    raw = os.environ.get('USD_BRL_REFERENCE', '').strip()
    if not raw:
        return None, 'FX_MISSING'
    try:
        return float(raw), None
    except ValueError:
        return None, 'FX_MISSING'


def _skip_short_non_us(opp: dict[str, Any]) -> str | None:
    if str(opp.get('side')).lower() != 'sell':
        return None
    if str(opp.get('market')).upper() != 'US_EQUITY':
        return 'INVALID_TICKET'
    return None


def _signal_id(opp: dict[str, Any], *, now: datetime) -> str:
    day = now.astimezone(timezone.utc).strftime('%Y%m%d')
    sym = str(opp['symbol']).upper()
    side = str(opp['side']).lower()
    sk = str(opp['strategy_key'])
    tag = str(opp.get('bar_key') or '0')
    return f'native-{sk}-{sym}-{day}-{side[0]}-{tag}'[:100]


def _body_from_opportunity(opp: dict[str, Any], *, qty: int, now: datetime) -> dict[str, Any]:
    ticket = opp['ticket']
    market = str(opp['market']).upper()
    side = str(ticket['side']).lower()
    asset = 'crypto' if market == 'CRYPTO' else ('b3_equity' if market == 'B3_EQUITY' else 'us_equity')
    return {
        'provider': 'native_strategy',
        'signal_id': _signal_id(opp, now=now),
        'symbol': str(opp['symbol']).upper(),
        'side': side,
        'asset_class': asset,
        'market': market,
        'sent_at_utc': now.astimezone(timezone.utc).isoformat(),
        'entry': str(ticket['ticket_entry']),
        'stop': str(ticket['ticket_stop']),
        'target': str(ticket['ticket_target']),
        'quantity': int(qty),
        'ttl_seconds': 30,
        'strategy_key': str(ticket['strategy_key']),
        'levels_source': str(ticket['levels_source']),
    }


def _size_row(opp: dict[str, Any], fx: float) -> tuple[int | None, str | None]:
    from timesfm_scan import size_with_upstream

    ticket = opp['ticket']
    direction = 'down' if str(ticket['side']).lower() == 'sell' else 'up'
    row = {
        'symbol': opp['symbol'],
        'ticket_entry': ticket['ticket_entry'],
        'ticket_stop': ticket['ticket_stop'],
        'ticket_target': ticket['ticket_target'],
        'direction': direction,
        'last_close': ticket['ticket_entry'],
    }
    return size_with_upstream(row, fx=fx)


def _gate_enqueue(
    body: dict[str, Any],
    *,
    strategy_phase: str | None,
    structure_queue_enabled: bool,
    now: datetime,
) -> str | None:
    code = gate_b_strategy_reject(body, strategy_phase=strategy_phase)
    if code:
        return code
    if not structure_queue_enabled:
        return 'STRUCTURE_QUEUE_DISABLED'
    secret = os.environ.get('SIGNAL_COPY_SECRET', '')
    if len(secret) < 16:
        return 'SIGNAL_COPY_SECRET_MISSING'
    if not within_signal_session(body, now):
        return 'OUTSIDE_SIGNAL_SESSION'
    return None


def run_once(
    root: Path,
    *,
    submit: bool = False,
    now: datetime | None = None,
    queue_dir: Path | None = None,
    strategy_phases: dict[str, str] | None = None,
    opportunities: list[dict[str, Any]] | None = None,
    collect_fn: Callable[..., list[dict[str, Any]]] | None = None,
    size_fn: Callable[..., tuple[int | None, str | None]] | None = None,
    momentum_fetch: Callable[..., list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    root = Path(root)
    now = now or datetime.now(timezone.utc)
    phases = strategy_phases or {k: 'paper_limited' for k in _NATIVE_KEYS}
    op = _operation_settings(root)
    structure_on = bool(op.get('structure_queue_enabled', False))
    qdir = queue_dir or _DEFAULT_QUEUE
    fx, fx_err = _fx_from_env()
    skipped: list[dict[str, str]] = []
    if fx is None:
        return {'status': 'BLOCKED', 'reject_code': fx_err, 'enqueued': 0, 'orders_sent': 0, 'skipped': []}
    opps = _resolve_opportunities(
        root,
        submit=submit,
        now=now,
        opportunities=opportunities,
        collect_fn=collect_fn,
        momentum_fetch=momentum_fetch,
    )
    if opps is None:
        return {
            'status': 'BLOCKED',
            'reject_code': 'SNAPSHOT_STALE_OR_MISSING',
            'enqueued': 0,
            'orders_sent': 0,
            'skipped': [],
        }
    sizer = size_fn or (lambda opp, f: _size_row(opp, f))
    enqueued = 0
    dedupe = _load_dedupe(root)
    from c2_demo_ingest import enqueue_pending, pending_path_for_signal  # noqa: PLC0415
    from signal_copy import sign  # noqa: PLC0415

    for opp in opps:
        sk = str(opp.get('strategy_key') or '')
        short_block = _skip_short_non_us(opp)
        if short_block:
            skipped.append({'symbol': str(opp.get('symbol')), 'reason': short_block})
            continue
        body = _body_from_opportunity(opp, qty=1, now=now)
        gate = _gate_enqueue(
            body,
            strategy_phase=phases.get(sk),
            structure_queue_enabled=structure_on,
            now=now,
        )
        if gate:
            skipped.append({'symbol': str(opp.get('symbol')), 'reason': gate})
            continue
        qty, err = sizer(opp, fx)
        if qty is None:
            skipped.append({'symbol': str(opp.get('symbol')), 'reason': err or 'NO_SIZE'})
            continue
        body['quantity'] = int(qty)
        if body['signal_id'] in dedupe or pending_path_for_signal(body, qdir).is_file():
            skipped.append({'symbol': body['symbol'], 'reason': 'ALREADY_QUEUED'})
            continue
        body['provider_signature'] = sign(body, os.environ.get('SIGNAL_COPY_SECRET', ''))
        if not submit:
            skipped.append({'symbol': body['symbol'], 'reason': 'DRY_RUN'})
            continue
        enqueue_pending(body, qdir)
        dedupe.add(body['signal_id'])
        enqueued += 1
    if enqueued and submit:
        _persist_dedupe(root, dedupe)
    result = {
        'status': 'OK',
        'enqueued': enqueued,
        'orders_sent': 0,
        'execution_authorized': False,
        'skipped': skipped,
    }
    _persist_status(root, result)
    return result


def _resolve_opportunities(
    root: Path,
    *,
    submit: bool,
    now: datetime,
    opportunities: list[dict[str, Any]] | None,
    collect_fn: Callable[..., list[dict[str, Any]]] | None,
    momentum_fetch: Callable[..., list[dict[str, Any]]] | None,
) -> list[dict[str, Any]] | None:
    if opportunities is not None:
        return opportunities
    if submit:
        return load_opportunities_snapshot(root, now=now)
    collector = collect_fn or (
        lambda **kw: collect_opportunities(root, now=now, momentum_fetch=momentum_fetch, **kw)
    )
    opps = collector(root=root, now=now)
    persist_opportunities_snapshot(root, opps, now=now)
    return opps


def _persist_status(root: Path, payload: dict[str, Any]) -> None:
    path = Path(root) / 'intelligence' / _STATUS_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {**payload, 'recorded_at_utc': datetime.now(timezone.utc).isoformat()}
    path.write_text(json.dumps(body, indent=2), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', default=os.environ.get('DASHBOARD_ROOT', '/app/reports'))
    parser.add_argument('--submit', action='store_true')
    args = parser.parse_args()
    if os.environ.get('LIVE_TRADING_ENABLED', 'false').lower() != 'false':
        raise SystemExit('Live trading prohibited')
    out = run_once(Path(args.root), submit=bool(args.submit))
    print(json.dumps({**out, 'orders_sent': 0}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())