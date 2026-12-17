"""Scan momentum, ta_barato, and mean_reversion; enqueue signed demo tickets (orders_sent always 0)."""
from __future__ import annotations

import argparse
import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable
from zoneinfo import ZoneInfo

from gate_b_session import within_signal_session
from strategy_catalog import gate_b_strategy_reject

_NY = ZoneInfo('America/New_York')
_NATIVE_KEYS = ('momentum', 'ta_barato', 'mean_reversion')
_NORMALIZED_BAR_KEY = re.compile(r'^\d{8}T\d{4}$')


def normalize_bar_key(raw: Any, *, fallback: str = '0') -> str:
    if raw is None or raw == '':
        return fallback
    if isinstance(raw, str):
        text = raw.strip()
        if _NORMALIZED_BAR_KEY.fullmatch(text):
            return text
    if isinstance(raw, date) and not isinstance(raw, datetime):
        return raw.strftime('%Y%m%dT0000')
    if isinstance(raw, datetime):
        stamp = raw if raw.tzinfo is not None else raw.replace(tzinfo=timezone.utc)
        return stamp.astimezone(timezone.utc).strftime('%Y%m%dT%H%M')
    text = str(raw).strip()
    if _NORMALIZED_BAR_KEY.fullmatch(text):
        return text
    try:
        stamp = datetime.fromisoformat(text.replace('Z', '+00:00'))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        return stamp.astimezone(timezone.utc).strftime('%Y%m%dT%H%M')
    except (TypeError, ValueError):
        return fallback
_DEDUPE_NAME = 'native_strategy_dedupe.json'
_STATUS_NAME = 'native_strategy_scan.json'
_SNAPSHOT_NAME = 'native_strategy_opportunities.json'
REJECTION_SAMPLE_CAP = 5
RejectionsMap = dict[str, dict[str, dict[str, Any]]]


def _day_radar_interval_sec() -> int:
    try:
        return int(os.environ.get('DAY_RADAR_INTERVAL_SEC', '900'))
    except ValueError:
        return 900


def _ny_session_day(now: datetime) -> str:
    return now.astimezone(_NY).date().isoformat()


def _capped_universe(root: Path) -> list[dict[str, str]]:
    from timesfm_scan import _cap_universe, load_settings, universe  # noqa: PLC0415

    settings = load_settings(Path(root))
    return _cap_universe(universe(Path(root)), settings.get('max_symbols'))


def _lab_bars_from_day_radar(bars: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for b in bars:
        day = str(b.get('day') or '')
        tm = str(b.get('time') or '09:30')
        local = datetime.strptime(f'{day} {tm}', '%Y-%m-%d %H:%M').replace(tzinfo=_NY)
        out.append(
            {
                'timestamp': local.isoformat(),
                'session': day,
                'open': float(b['open']),
                'high': float(b['high']),
                'low': float(b['low']),
                'close': float(b['close']),
                'volume': float(b.get('volume') or 0),
            },
        )
    return out


def _empty_rejections() -> RejectionsMap:
    return {}


def _sample_symbol(entry: Any) -> str:
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        return str(entry.get('symbol') or '').strip()
    return ''


def _record_rejection(
    rejections: RejectionsMap,
    strategy_key: str,
    symbol: str,
    reason: Any,
    *,
    factors: dict[str, Any] | None = None,
) -> None:
    code = str(reason) if reason else 'NO_SIGNAL'
    by_reason = rejections.setdefault(strategy_key, {})
    bucket = by_reason.setdefault(code, {'count': 0, 'sample': []})
    bucket['count'] = int(bucket['count']) + 1
    sample = bucket['sample']
    if not isinstance(sample, list):
        sample = []
        bucket['sample'] = sample
    sym = str(symbol or '').strip()
    existing = {_sample_symbol(entry) for entry in sample}
    if sym and sym not in existing and len(sample) < REJECTION_SAMPLE_CAP:
        if factors is not None:
            sample.append({'symbol': sym, 'factors': factors})
        else:
            sample.append(sym)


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
    exit_mod: Any,
    collect_errors: list[dict[str, str]],
    rejections: RejectionsMap,
) -> list[dict[str, Any]]:
    from lab import build_momentum_ticket  # noqa: PLC0415

    out: list[dict[str, Any]] = []
    today = _ny_session_day(now)
    candidates = (report or {}).get('candidates') or []
    for row in candidates:
        symbol = str(row.get('symbol') or '').upper()
        if not symbol:
            continue
        try:
            raw = row.get('intraday_bars')
            if not raw:
                collect_errors.append(
                    {'strategy_key': 'momentum', 'symbol': symbol, 'reason': 'DATA_UNAVAILABLE'},
                )
                continue
            bars = _lab_bars_from_day_radar(raw)
            buy = build_momentum_ticket(
                bars,
                side='buy',
                exit_mod=exit_mod,
                session_day=today,
                last_completed_bar_only=True,
            )
            sell = build_momentum_ticket(
                bars,
                side='sell',
                exit_mod=exit_mod,
                session_day=today,
                last_completed_bar_only=True,
            )
            if buy.get('ok') and sell.get('ok'):
                collect_errors.append(
                    {'strategy_key': 'momentum', 'symbol': symbol, 'reason': 'MOMENTUM_BOTH_SIDES'},
                )
                continue
            picked = buy if buy.get('ok') else sell if sell.get('ok') else None
            if not picked:
                if not buy.get('ok'):
                    _record_rejection(rejections, 'momentum', symbol, buy.get('reason'))
                if not sell.get('ok'):
                    _record_rejection(rejections, 'momentum', symbol, sell.get('reason'))
                continue
            ticket = picked['ticket']
            bar_key = normalize_bar_key(picked.get('signal_bar'), fallback=f'{today}-m')
            out.append(
                {
                    'strategy_key': 'momentum',
                    'market': 'US_EQUITY',
                    'symbol': symbol,
                    'side': ticket['side'],
                    'bar_key': bar_key,
                    'ticket': ticket,
                },
            )
        except Exception as exc:
            collect_errors.append(
                {'strategy_key': 'momentum', 'symbol': symbol, 'reason': type(exc).__name__},
            )
    return out


def _ta_barato_opportunities(
    entries: list[dict[str, str]],
    *,
    opportunity_bars: Callable[..., tuple[list[dict[str, Any]] | None, bool, str | None]],
    operation_params: dict[str, Any],
    collect_errors: list[dict[str, str]],
    rejections: RejectionsMap,
) -> list[dict[str, Any]]:
    from market_opportunities import build_ta_barato_ticket

    out: list[dict[str, Any]] = []
    for row in entries:
        market = str(row.get('market') or '').upper()
        symbol = str(row.get('symbol') or '').upper()
        if market != 'US_EQUITY' or not symbol:
            continue
        try:
            bars, quality, err = opportunity_bars(market, symbol)
        except Exception as exc:
            collect_errors.append(
                {'strategy_key': 'ta_barato', 'symbol': symbol, 'reason': type(exc).__name__},
            )
            continue
        if err or not bars:
            collect_errors.append(
                {'strategy_key': 'ta_barato', 'symbol': symbol, 'reason': err or 'NO_BARS'},
            )
            continue
        bar_key = normalize_bar_key(bars[-1].get('at'), fallback='tb')
        display = symbol.replace('.SA', '')
        item_base = {
            'market': market,
            'symbol': display,
            'bars': bars,
            'quality_verified': quality,
            'event_reviewed': False,
        }
        built_sides: list[dict[str, Any]] = []
        for side in ('buy', 'sell'):
            try:
                built = build_ta_barato_ticket({**item_base}, side=side, operation_params=operation_params)
            except (ValueError, TypeError) as exc:
                collect_errors.append(
                    {'strategy_key': 'ta_barato', 'symbol': symbol, 'reason': type(exc).__name__},
                )
                break
            if built.get('ok'):
                built_sides.append({'side': side, 'ticket': built['ticket']})
            else:
                _record_rejection(
                    rejections,
                    'ta_barato',
                    display,
                    built.get('reason'),
                    factors=built.get('factors'),
                )
        for row_out in built_sides:
            out.append(
                {
                    'strategy_key': 'ta_barato',
                    'market': market,
                    'symbol': display,
                    'side': row_out['side'],
                    'bar_key': bar_key,
                    'ticket': row_out['ticket'],
                },
            )
    return out


def _mean_reversion_opportunities(
    entries: list[dict[str, str]],
    *,
    now: datetime,
    daily_series: Callable[..., list[tuple[Any, float]]],
    bars_for: Callable[..., tuple[list[dict[str, float]] | None, str | None]],
    operation_params: dict[str, Any],
    scanner: Any,
    collect_errors: list[dict[str, str]],
    rejections: RejectionsMap,
) -> list[dict[str, Any]]:
    from mean_reversion import build_mean_reversion_ticket

    out: list[dict[str, Any]] = []
    for row in entries:
        if str(row.get('market') or '').upper() != 'US_EQUITY':
            continue
        symbol = str(row.get('symbol') or '').upper()
        if not symbol:
            continue
        try:
            pairs = daily_series(symbol, now)
        except Exception as exc:
            collect_errors.append(
                {'strategy_key': 'mean_reversion', 'symbol': symbol, 'reason': type(exc).__name__},
            )
            continue
        if not pairs:
            collect_errors.append(
                {'strategy_key': 'mean_reversion', 'symbol': symbol, 'reason': 'NO_DAILY_CLOSES'},
            )
            continue
        try:
            closes = [close for _day, close in pairs]
            bar_key = normalize_bar_key(pairs[-1][0], fallback='mr')
            struct_bars, err = bars_for('US_EQUITY', symbol)
            if err or not struct_bars:
                collect_errors.append(
                    {'strategy_key': 'mean_reversion', 'symbol': symbol, 'reason': err or 'NO_STRUCTURE'},
                )
                continue
            for side in ('buy', 'sell'):
                try:
                    built = build_mean_reversion_ticket(
                        daily_closes=closes,
                        structure_bars=struct_bars,
                        side=side,
                        operation_params=operation_params,
                        market='US_EQUITY',
                        scanner=scanner,
                    )
                except Exception as exc:
                    collect_errors.append(
                        {'strategy_key': 'mean_reversion', 'symbol': symbol, 'reason': type(exc).__name__},
                    )
                    break
                if not built.get('ok'):
                    _record_rejection(rejections, 'mean_reversion', symbol, built.get('reason'))
                    continue
                out.append(
                    {
                        'strategy_key': 'mean_reversion',
                        'market': 'US_EQUITY',
                        'symbol': symbol,
                        'side': side,
                        'bar_key': bar_key,
                        'ticket': built['ticket'],
                    },
                )
        except Exception as exc:
            collect_errors.append(
                {'strategy_key': 'mean_reversion', 'symbol': symbol, 'reason': type(exc).__name__},
            )
    return out


def fetch_upstream_daily_series(symbol: str, now: datetime, scanner: Any) -> list[tuple[Any, float]]:
    try:
        path = scanner.chart_path(symbol, '3mo', '1d')
        raw = scanner.yahoo_get(path)
        series = scanner.parse_chart(raw, symbol)
        pairs = scanner.daily_closes(series, now)
    except Exception:
        return []
    return list(pairs)


def _default_daily_series(symbol: str, now: datetime, scanner: Any) -> list[tuple[Any, float]]:
    return fetch_upstream_daily_series(symbol, now, scanner)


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
    bars_for: Callable[..., tuple[list[dict[str, float]] | None, str | None]] | None = None,
    opportunity_bars: Callable[..., tuple[list[dict[str, Any]] | None, bool, str | None]] | None = None,
    daily_series: Callable[..., list[tuple[Any, float]]] | None = None,
    exit_mod: Any | None = None,
    day_report: dict[str, Any] | None = None,
    scanner: Any | None = None,
    series_cache: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    opps, _errors, _rejections = collect_opportunities_bundle(
        root,
        now=now,
        bars_for=bars_for,
        opportunity_bars=opportunity_bars,
        daily_series=daily_series,
        exit_mod=exit_mod,
        day_report=day_report,
        scanner=scanner,
        series_cache=series_cache,
    )
    return opps


def collect_opportunities_bundle(
    root: Path,
    *,
    now: datetime,
    bars_for: Callable[..., tuple[list[dict[str, float]] | None, str | None]] | None = None,
    opportunity_bars: Callable[..., tuple[list[dict[str, Any]] | None, bool, str | None]] | None = None,
    daily_series: Callable[..., list[tuple[Any, float]]] | None = None,
    exit_mod: Any | None = None,
    day_report: dict[str, Any] | None = None,
    scanner: Any | None = None,
    series_cache: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, str]], RejectionsMap]:
    root = Path(root)
    report = day_report if day_report is not None else _read_day_report(root)
    if exit_mod is None:
        from original import load_original

        exit_mod = load_original().exit
    if scanner is None:
        from original import load_original

        scanner = load_original().scanner
    op = _operation_settings(root)
    cache = series_cache if series_cache is not None else {}
    cache_kw = {'cache': cache}
    bars_fn = bars_for or (lambda m, s: _default_bars_for(m, s, **cache_kw))
    opp_fn = opportunity_bars or (lambda m, s: _default_opportunity_bars(m, s, **cache_kw))
    daily_fn = daily_series or (lambda sym, clock: _default_daily_series(sym, clock, scanner))
    entries = _capped_universe(root)
    collect_errors: list[dict[str, str]] = []
    rejections = _empty_rejections()
    opps: list[dict[str, Any]] = []
    opps.extend(
        _momentum_opportunities(
            report,
            now=now,
            exit_mod=exit_mod,
            collect_errors=collect_errors,
            rejections=rejections,
        ),
    )
    opps.extend(
        _ta_barato_opportunities(
            entries,
            opportunity_bars=opp_fn,
            operation_params=op,
            collect_errors=collect_errors,
            rejections=rejections,
        ),
    )
    opps.extend(
        _mean_reversion_opportunities(
            entries,
            now=now,
            daily_series=daily_fn,
            bars_for=bars_fn,
            operation_params=op,
            scanner=scanner,
            collect_errors=collect_errors,
            rejections=rejections,
        ),
    )
    return _drop_conflicting_sides(opps, collect_errors), collect_errors, rejections


def _drop_conflicting_sides(
    opps: list[dict[str, Any]],
    collect_errors: list[dict[str, str]],
) -> list[dict[str, Any]]:
    sides: dict[tuple[str, str, str, str], set[str]] = {}
    for opp in opps:
        key = (
            str(opp.get('strategy_key')),
            str(opp.get('market')),
            str(opp.get('symbol')),
            str(opp.get('bar_key')),
        )
        sides.setdefault(key, set()).add(str(opp.get('side')).lower())
    conflicted = {key for key, seen in sides.items() if {'buy', 'sell'} <= seen}
    for sk, _market, symbol, _bar in sorted(conflicted):
        collect_errors.append({'strategy_key': sk, 'symbol': symbol, 'reason': 'BOTH_SIDES_SAME_BAR'})
    return [
        opp
        for opp in opps
        if (
            str(opp.get('strategy_key')),
            str(opp.get('market')),
            str(opp.get('symbol')),
            str(opp.get('bar_key')),
        )
        not in conflicted
    ]


def _snapshot_path(root: Path) -> Path:
    return Path(root) / 'intelligence' / _SNAPSHOT_NAME


def _rejections_from_snapshot_file(root: Path) -> RejectionsMap:
    path = _snapshot_path(root)
    if not path.is_file():
        return _empty_rejections()
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return _empty_rejections()
    if not isinstance(payload, dict):
        return _empty_rejections()
    raw = payload.get('rejections')
    return raw if isinstance(raw, dict) else _empty_rejections()


def persist_opportunities_snapshot(
    root: Path,
    opportunities: list[dict[str, Any]],
    *,
    now: datetime,
    collect_errors: list[dict[str, str]] | None = None,
    rejections: RejectionsMap | None = None,
) -> None:
    path = _snapshot_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {
        'as_of_utc': now.astimezone(timezone.utc).isoformat(),
        'opportunities': opportunities,
        'collect_errors': collect_errors or [],
        'rejections': rejections if rejections is not None else _empty_rejections(),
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
    return age > 2 * _day_radar_interval_sec()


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


def _prune_dedupe_entries(entries: list[dict[str, str]], now: datetime) -> list[dict[str, str]]:
    today = now.astimezone(_NY).date()
    yesterday = today - timedelta(days=1)
    allowed = {today, yesterday}
    kept: list[dict[str, str]] = []
    for row in entries:
        raw = str(row.get('recorded_utc') or '')
        try:
            stamp = datetime.fromisoformat(raw.replace('Z', '+00:00'))
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=timezone.utc)
            day = stamp.astimezone(_NY).date()
        except (TypeError, ValueError):
            continue
        if day in allowed:
            kept.append(row)
    return kept[-500:]


def _load_dedupe_entries(root: Path) -> list[dict[str, str]]:
    path = _dedupe_path(root)
    if not path.is_file():
        return []
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return []
    if not isinstance(payload, dict):
        return []
    raw_entries = payload.get('entries')
    if isinstance(raw_entries, list):
        return [dict(x) for x in raw_entries if isinstance(x, dict) and x.get('signal_id')]
    legacy = payload.get('signal_ids') or []
    if not isinstance(legacy, list):
        return []
    stamp = datetime.now(timezone.utc).isoformat()
    return [{'signal_id': str(x), 'recorded_utc': stamp} for x in legacy if x]


def _dedupe_id_set(entries: list[dict[str, str]]) -> set[str]:
    return {str(row['signal_id']) for row in entries if row.get('signal_id')}


def _persist_dedupe(root: Path, entries: list[dict[str, str]], *, now: datetime) -> None:
    path = _dedupe_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    pruned = _prune_dedupe_entries(entries, now)
    path.write_text(json.dumps({'entries': pruned}, indent=2), encoding='utf-8')


def _fx_from_env() -> tuple[float | None, str | None]:
    try:
        from paper_audit import resolve_usd_brl  # noqa: PLC0415

        resolved = resolve_usd_brl(os.environ)
        if resolved.get('status') == 'ok' and resolved.get('rate') is not None:
            return float(resolved['rate']), None
        return None, str(resolved.get('status') or 'FX_MISSING')
    except (ImportError, TypeError, ValueError):
        return None, 'FX_MISSING'


def _skip_short_non_us(opp: dict[str, Any]) -> str | None:
    if str(opp.get('side')).lower() != 'sell':
        return None
    if str(opp.get('market')).upper() != 'US_EQUITY':
        return 'INVALID_TICKET'
    return None


def _signal_id(opp: dict[str, Any]) -> str:
    sym = str(opp['symbol']).upper()
    side = str(opp['side']).lower()
    sk = str(opp['strategy_key'])
    tag = normalize_bar_key(opp.get('bar_key'), fallback='0')
    return f'native-{sk}-{sym}-{side[0]}-{tag}'[:100]


def _body_from_opportunity(opp: dict[str, Any], *, qty: int, now: datetime) -> dict[str, Any]:
    ticket = opp['ticket']
    market = str(opp['market']).upper()
    side = str(ticket['side']).lower()
    entry = round(float(ticket['ticket_entry']), 2)
    stop = round(float(ticket['ticket_stop']), 2)
    target = round(float(ticket['ticket_target']), 2)
    return {
        'provider': 'native_strategy',
        'signal_id': _signal_id(opp),
        'symbol': str(opp['symbol']).upper(),
        'side': side,
        'asset_class': 'us_equity',
        'market': market,
        'sent_at_utc': now.astimezone(timezone.utc).isoformat(),
        'entry': str(entry),
        'stop': str(stop),
        'target': str(target),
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
    conn_factory: Callable[..., Any] | None,
) -> str | None:
    code = gate_b_strategy_reject(
        body,
        strategy_phase=strategy_phase,
        conn_factory=conn_factory,
    )
    if code:
        return code
    if not structure_queue_enabled:
        return 'STRUCTURE_QUEUE_DISABLED'
    secret = os.environ.get('SIGNAL_COPY_SECRET', '')
    if len(secret) < 24:
        return 'SIGNAL_COPY_SECRET_MISSING'
    if not within_signal_session(body, now):
        return 'OUTSIDE_SIGNAL_SESSION'
    return None


def _ledger_conn_factory() -> Callable[..., Any] | None:
    if not os.environ.get('LEDGER_DATABASE_URL', '').strip():
        return None
    from ledger_store import connect  # noqa: PLC0415

    return connect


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
    conn_factory: Callable[..., Any] | None = None,
    snapshot_clock: Callable[[], datetime] | None = None,
) -> dict[str, Any]:
    from c2_demo_ingest import demo_ingest_blocked_reason, enqueue_pending, pending_path_for_signal  # noqa: PLC0415
    from signal_copy import sign  # noqa: PLC0415

    root = Path(root)
    now = now or datetime.now(timezone.utc)
    phases = strategy_phases if strategy_phases is not None else {}
    op = _operation_settings(root)
    structure_on = bool(op.get('structure_queue_enabled', False))
    factory = conn_factory if conn_factory is not None else _ledger_conn_factory()
    if factory is not None:
        from strategy_catalog import ensure_strategy_defaults  # noqa: PLC0415

        ensure_strategy_defaults(factory)
    skipped: list[dict[str, str]] = []
    if submit:
        blocked = demo_ingest_blocked_reason()
        if blocked:
            return {
                'status': 'BLOCKED',
                'reject_code': blocked,
                'enqueued': 0,
                'orders_sent': 0,
                'skipped': [],
            }
    fx, fx_err = _fx_from_env()
    if fx is None and submit:
        return {'status': 'BLOCKED', 'reject_code': fx_err, 'enqueued': 0, 'orders_sent': 0, 'skipped': []}
    opps = _resolve_opportunities(
        root,
        submit=submit,
        now=now,
        opportunities=opportunities,
        collect_fn=collect_fn,
        snapshot_clock=snapshot_clock,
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
    dedupe_entries = _load_dedupe_entries(root)
    dedupe = _dedupe_id_set(dedupe_entries)
    effective_queue = queue_dir or Path(
        os.environ.get('TV_QUEUE_DIR', '/app/reports/webhooks/pending'),
    )
    enqueued = 0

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
            conn_factory=factory,
        )
        if gate:
            skipped.append({'symbol': str(opp.get('symbol')), 'reason': gate})
            continue
        if fx is None:
            skipped.append({'symbol': str(opp.get('symbol')), 'reason': fx_err or 'FX_MISSING'})
            continue
        qty, err = sizer(opp, fx)
        if qty is None:
            skipped.append({'symbol': str(opp.get('symbol')), 'reason': err or 'NO_SIZE'})
            continue
        body['quantity'] = int(qty)
        if body['signal_id'] in dedupe or pending_path_for_signal(body, effective_queue).is_file():
            skipped.append({'symbol': body['symbol'], 'reason': 'ALREADY_QUEUED'})
            continue
        body['provider_signature'] = sign(body, os.environ.get('SIGNAL_COPY_SECRET', ''))
        if not submit:
            skipped.append({'symbol': body['symbol'], 'reason': 'DRY_RUN'})
            continue
        enqueue_pending(body, effective_queue)
        dedupe.add(body['signal_id'])
        dedupe_entries.append({'signal_id': body['signal_id'], 'recorded_utc': now.astimezone(timezone.utc).isoformat()})
        enqueued += 1
    if enqueued and submit:
        _persist_dedupe(root, dedupe_entries, now=now)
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
    snapshot_clock: Callable[[], datetime] | None = None,
) -> list[dict[str, Any]] | None:
    if opportunities is not None:
        return opportunities
    if submit:
        return load_opportunities_snapshot(root, now=now)
    if collect_fn is not None:
        opps = collect_fn(root=root, now=now)
        collect_errors = []
        rejections = _empty_rejections()
    else:
        opps, collect_errors, rejections = collect_opportunities_bundle(root, now=now)
    as_of = snapshot_clock() if snapshot_clock is not None else now
    persist_opportunities_snapshot(
        root,
        opps,
        now=as_of,
        collect_errors=collect_errors,
        rejections=rejections,
    )
    return opps


def _persist_status(root: Path, payload: dict[str, Any]) -> None:
    path = Path(root) / 'intelligence' / _STATUS_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {
        **payload,
        'recorded_at_utc': datetime.now(timezone.utc).isoformat(),
        'rejections': _rejections_from_snapshot_file(root),
    }
    path.write_text(json.dumps(body, indent=2), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', default=os.environ.get('DASHBOARD_ROOT', '/app/reports'))
    parser.add_argument('--submit', action='store_true')
    args = parser.parse_args()
    if os.environ.get('LIVE_TRADING_ENABLED', 'false').lower() != 'false':
        raise SystemExit('Live trading prohibited')
    out = run_once(
        Path(args.root),
        submit=bool(args.submit),
        conn_factory=_ledger_conn_factory(),
        snapshot_clock=lambda: datetime.now(timezone.utc),
    )
    print(json.dumps({**out, 'orders_sent': 0}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())