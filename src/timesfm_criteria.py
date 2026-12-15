"""Criteria met X/Y gate before Gate B (not a probability score)."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from gate_b_risk import reward_risk_ratio_cents

KNOWN_CRITERIA_COUNT = 5

KNOWN_CRITERIA_IDS = (
    'timesfm_agreement',
    'strength',
    'reward_risk',
    'orb',
    'momentum',
)

_CRITERIA_DETAIL_PT: dict[str, dict[str, str]] = {
    'timesfm_agreement': {
        'pass': 'Direção: atendido',
        'fail': 'Direção: não atendido',
        'na': 'Direção: não se aplica',
    },
    'strength': {
        'pass': 'Força: atendido',
        'fail': 'Força: não atendido',
        'na': 'Força: não se aplica',
    },
    'reward_risk': {
        'pass': 'R:R: atendido',
        'fail': 'R:R: não atendido',
        'na': 'R:R: não se aplica',
    },
    'orb': {
        'pass': 'ORB: atendido',
        'fail': 'ORB: não atendido',
        'na': 'ORB: não se aplica',
    },
    'momentum': {
        'pass': 'Momentum: atendido',
        'fail': 'Momentum: não atendido',
        'na': 'Momentum: não se aplica',
    },
}


def format_criteria_detail_pt(items: list[dict[str, str]]) -> str:
    by_id = {
        str(it.get('id')): str(it.get('status'))
        for it in items
        if isinstance(it, dict) and it.get('id')
    }
    parts: list[str] = []
    for cid in KNOWN_CRITERIA_IDS:
        status = by_id.get(cid, 'na')
        labels = _CRITERIA_DETAIL_PT.get(cid)
        if labels:
            parts.append(labels.get(status, labels['na']))
        else:
            parts.append('Critério: não mapeado')
    for cid, status in by_id.items():
        if cid not in KNOWN_CRITERIA_IDS:
            parts.append('Critério: não mapeado')
    return ', '.join(parts)


def _score_fields_from_items(items: list[dict[str, str]]) -> dict[str, Any]:
    applicable = [it for it in items if it['status'] != 'na']
    x = sum(1 for it in applicable if it['status'] == 'pass')
    y = len(applicable)
    y_total = len(items)
    z_na = sum(1 for it in items if it['status'] == 'na')
    if y_total:
        label = f'{x}/{y_total} ({z_na})'
    else:
        label = '0/0'
    return {
        'items': items,
        'x': x,
        'y': y,
        'y_total': y_total,
        'z_na': z_na,
        'count_label': label,
        'criteria_met': label,
    }


def save_timesfm_criteria_settings(root: Path, body: dict[str, Any]) -> dict[str, Any]:
    from timesfm_scan import save_settings  # noqa: PLC0415

    allowed = {'min_criteria', 'criteria_mode', 'momentum_vote_on'}
    if not isinstance(body, dict):
        raise ValueError('INVALID_BODY')
    patch = {k: body[k] for k in body if k in allowed}
    return save_settings(root, patch)


def _strength_ratios(scan_rows: list[dict[str, Any]]) -> list[float]:
    out: list[float] = []
    for row in scan_rows:
        if not isinstance(row, dict):
            continue
        band = row.get('band_pct')
        move = row.get('expected_move_pct')
        try:
            band_f = float(band)
            move_f = abs(float(move))
        except (TypeError, ValueError):
            continue
        if band_f <= 0:
            continue
        out.append(move_f / band_f)
    return out


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2.0


def _signal_side_long(signal: dict[str, Any]) -> bool:
    return str(signal.get('side') or 'buy').lower() != 'sell'


def _forecast_row(signal: dict[str, Any], scan_rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    sym = str(signal.get('symbol') or '').upper()
    for row in scan_rows:
        if isinstance(row, dict) and str(row.get('symbol') or '').upper() == sym:
            return row
    return None


def _read_day_report(root: Path | None) -> dict[str, Any] | None:
    if root is None:
        return None
    path = Path(root) / 'day' / 'latest.json'
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    return data if isinstance(data, dict) else None


def _ny_now() -> datetime:
    return datetime.now(ZoneInfo('America/New_York'))


def _ny_session_today() -> str:
    return _ny_now().date().isoformat()


def _orb_quotes_active() -> bool:
    from day_radar import _quotes_due  # noqa: PLC0415

    return _quotes_due(_ny_now())


def _report_session(day_report: dict[str, Any]) -> str | None:
    top = str(day_report.get('session') or '').strip()
    if top:
        return top
    mtn = str(day_report.get('market_time_ny') or '')
    if len(mtn) >= 10 and mtn[4:5] == '-' and mtn[7:8] == '-':
        return mtn[:10]
    sessions: set[str] = set()
    for cand in day_report.get('candidates') or []:
        if not isinstance(cand, dict):
            continue
        cs = str(cand.get('session') or '').strip()
        if cs:
            sessions.add(cs)
    if len(sessions) == 1:
        return next(iter(sessions))
    return None


def _orb_na_blockers(blockers: list[Any]) -> bool:
    names = {str(b) for b in blockers if b is not None}
    na_codes = {
        'OUTSIDE_ORB_WINDOW',
        'NOT_A_WEEKDAY',
        'MARKET_DATA_UNAVAILABLE',
        'OPENING_BARS_MISSING',
        'OPENING_BARS_DUPLICATED',
        'NO_COMPLETED_CONFIRMATION_BAR',
    }
    return bool(names & na_codes)


def _orb_setup_for_side(cand: dict[str, Any], want: str) -> Any:
    setups = cand.get('research_setups')
    if isinstance(setups, dict):
        setup = setups.get(want)
        if setup:
            return setup
    directions = cand.get('directions')
    if isinstance(directions, dict):
        leg = directions.get(want)
        if isinstance(leg, dict) and leg.get('research_setup'):
            return leg['research_setup']
    if want == 'LONG':
        return cand.get('research_setup')
    return None


def orb_execution_setup_for_forecast(
    row: dict[str, Any],
    day_report: dict[str, Any] | None,
    *,
    session_today: str | None = None,
) -> dict[str, float] | None:
    if not day_report or not isinstance(row, dict):
        return None
    today = session_today if session_today is not None else _ny_session_today()
    report_session = _report_session(day_report)
    if not report_session or report_session != today:
        return None
    if not _orb_quotes_active():
        return None
    sym = str(row.get('symbol') or '').upper()
    direction = str(row.get('direction') or 'flat').lower()
    if direction not in ('up', 'down'):
        return None
    want = 'LONG' if direction == 'up' else 'SHORT'
    for cand in day_report.get('candidates') or []:
        if not isinstance(cand, dict):
            continue
        if str(cand.get('symbol') or '').upper() != sym:
            continue
        if _orb_na_blockers(list(cand.get('blockers') or [])):
            return None
        setup = _orb_setup_for_side(cand, want)
        if not isinstance(setup, dict):
            return None
        try:
            return {
                'opening_range_high': float(setup['opening_range_high']),
                'opening_range_low': float(setup['opening_range_low']),
                'confirmation_close': float(setup['confirmation_close']),
            }
        except (KeyError, TypeError, ValueError):
            return None
    return None


def _orb_status(signal: dict[str, Any], day_report: dict[str, Any] | None) -> str:
    if not day_report:
        return 'na'
    report_session = _report_session(day_report)
    if not report_session or report_session != _ny_session_today():
        return 'na'
    if not _orb_quotes_active():
        return 'na'
    sym = str(signal.get('symbol') or '').upper()
    side_long = _signal_side_long(signal)
    want = 'LONG' if side_long else 'SHORT'
    for cand in day_report.get('candidates') or []:
        if not isinstance(cand, dict):
            continue
        if str(cand.get('symbol') or '').upper() != sym:
            continue
        if _orb_na_blockers(list(cand.get('blockers') or [])):
            return 'na'
        setup = _orb_setup_for_side(cand, want)
        if setup:
            return 'pass'
        return 'fail'
    return 'na'


def _momentum_status(
    signal: dict[str, Any],
    settings: dict[str, Any],
    momentum_bars: list[dict[str, Any]] | None,
) -> str | None:
    if not settings.get('momentum_vote_on'):
        return 'na'
    if not _signal_side_long(signal):
        return 'na'
    if not momentum_bars or len(momentum_bars) < 6:
        return 'na'
    import lab  # noqa: PLC0415

    session = momentum_bars
    i = len(session) - 1
    try:
        return 'pass' if lab.signal('momentum', session, i) else 'fail'
    except Exception:
        return 'na'


def _timesfm_agreement_status(annotation: dict[str, Any]) -> str:
    agree = str(annotation.get('agreement') or 'sem_previsao')
    if agree == 'sem_previsao':
        return 'na'
    if agree == 'concorda':
        return 'pass'
    return 'fail'


def _strength_status(row: dict[str, Any] | None, scan_rows: list[dict[str, Any]]) -> str:
    if not row:
        return 'na'
    ratios = _strength_ratios(scan_rows)
    median = _median(ratios)
    if median is None:
        return 'na'
    try:
        band_f = float(row.get('band_pct'))
        move_f = abs(float(row.get('expected_move_pct')))
    except (TypeError, ValueError):
        return 'na'
    if band_f <= 0:
        return 'na'
    ratio = move_f / band_f
    return 'pass' if ratio >= median else 'fail'


def _reward_risk_status(signal: dict[str, Any], operation: dict[str, Any]) -> str:
    try:
        entry = float(signal['entry'])
        stop = float(signal['stop'])
        target = float(signal['target'])
    except (KeyError, TypeError, ValueError):
        return 'na'
    min_rr = float(operation.get('min_reward_risk') or 2.0)
    rr = reward_risk_ratio_cents(entry, stop, target)
    return 'pass' if rr + 1e-9 >= min_rr else 'fail'


def build_context(
    *,
    signal: dict[str, Any],
    scan_rows: list[dict[str, Any]],
    annotation: dict[str, Any],
    settings: dict[str, Any],
    operation: dict[str, Any] | None = None,
    dashboard_root: Path | None = None,
    day_report: dict[str, Any] | None = None,
    momentum_bars: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if day_report is None and dashboard_root is not None:
        day_report = _read_day_report(dashboard_root)
    return {
        'signal': signal,
        'scan_rows': scan_rows,
        'annotation': annotation,
        'settings': settings,
        'operation': operation or {'min_reward_risk': 2.0},
        'day_report': day_report,
        'momentum_bars': momentum_bars,
    }


def score_context(ctx: dict[str, Any]) -> dict[str, Any]:
    signal = ctx['signal']
    settings = ctx['settings']
    annotation = ctx['annotation']
    scan_rows = ctx.get('scan_rows') or []
    row = _forecast_row(signal, scan_rows)
    statuses = {
        'timesfm_agreement': _timesfm_agreement_status(annotation),
        'strength': _strength_status(row, scan_rows),
        'reward_risk': _reward_risk_status(signal, ctx.get('operation') or {}),
        'orb': _orb_status(signal, ctx.get('day_report')),
        'momentum': _momentum_status(signal, settings, ctx.get('momentum_bars')),
    }
    items = [{'id': cid, 'status': statuses[cid]} for cid in KNOWN_CRITERIA_IDS]
    scored = _score_fields_from_items(items)
    scored['as_of'] = annotation.get('as_of')
    return scored


def _suggestion_items(scored: dict[str, Any]) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    saw_agreement = False
    for it in scored.get('items') or []:
        if not isinstance(it, dict):
            continue
        if it.get('id') == 'timesfm_agreement':
            items.append({'id': 'timesfm_agreement', 'status': 'na'})
            saw_agreement = True
        else:
            items.append({'id': str(it['id']), 'status': str(it['status'])})
    if not saw_agreement:
        items.insert(0, {'id': 'timesfm_agreement', 'status': 'na'})
    return items


def _rescored(items: list[dict[str, str]], scored: dict[str, Any]) -> dict[str, Any]:
    fields = _score_fields_from_items(items)
    return {**scored, **fields}


def _suggestion_criteria_unavailable(*, as_of: str | None = None) -> dict[str, Any]:
    return {
        'items': [],
        'x': 0,
        'y': 0,
        'count_label': '—',
        'as_of': as_of,
    }


def score_timesfm_suggestion(
    row: dict[str, Any],
    *,
    scan_rows: list[dict[str, Any]],
    settings: dict[str, Any],
    operation: dict[str, Any],
    as_of: str | None = None,
    dashboard_root: Path | None = None,
) -> dict[str, Any]:
    try:
        from timesfm_scan import apply_orb_ticket_overlay, ticket_strategy_key  # noqa: PLC0415

        row = apply_orb_ticket_overlay(dict(row), dashboard_root)
        direction = str(row.get('direction') or 'up')
        side = 'buy' if direction == 'up' else 'sell'
        entry_f = float(row.get('ticket_entry') or row.get('last_close') or 0)
        op = dict(operation or {'min_reward_risk': 2.0})
        signal: dict[str, Any] = {
            'symbol': row.get('symbol'),
            'side': side,
            'entry': str(entry_f),
            'strategy_key': ticket_strategy_key(row.get('levels_source')),
        }
        if row.get('ticket_stop') is not None and row.get('ticket_target') is not None:
            signal['stop'] = str(row['ticket_stop'])
            signal['target'] = str(row['ticket_target'])
        annotation = {'agreement': 'sem_previsao', 'as_of': as_of}
        ctx = build_context(
            signal=signal,
            scan_rows=scan_rows,
            annotation=annotation,
            settings=settings,
            operation=op,
            dashboard_root=dashboard_root,
        )
        scored = score_context(ctx)
        return _rescored(_suggestion_items(scored), scored)
    except Exception:
        return _suggestion_criteria_unavailable(as_of=as_of)


def evaluate_minimum(ctx: dict[str, Any]) -> dict[str, Any]:
    scored = ctx if 'x' in ctx and 'y' in ctx else score_context(ctx)
    y = int(scored.get('y') or 0)
    x = int(scored.get('x') or 0)
    if y == 0:
        return {'pass': True, 'reject_code': None, **scored}
    settings = ctx.get('settings') or {}
    minimum = settings.get('min_criteria')
    if minimum is None:
        return {'pass': True, 'reject_code': None, **scored}
    mode = str(settings.get('criteria_mode') or 'contagem')
    try:
        min_val = int(minimum)
    except (TypeError, ValueError):
        return {'pass': False, 'reject_code': 'TIMESFM_CRITERIA_UNAVAILABLE', **scored}
    if mode == 'percentual':
        ok = x * 100 >= min_val * y
    else:
        ok = y >= min_val and x >= min_val
    if ok:
        return {'pass': True, 'reject_code': None, **scored}
    return {'pass': False, 'reject_code': 'TIMESFM_CRITERIA_BELOW_MIN', **scored}


def _sem_previsao_verdict(annotation: dict[str, Any], settings: dict[str, Any]) -> dict[str, Any]:
    items = [{'id': cid, 'status': 'na'} for cid in KNOWN_CRITERIA_IDS]
    fields = _score_fields_from_items(items)
    return {
        'pass': True,
        'reject_code': None,
        'sem_previsao': True,
        **fields,
        'as_of': annotation.get('as_of'),
        'annotation': annotation,
        'settings': settings,
    }


def _criteria_unavailable(settings: dict[str, Any], *, minimum_armed: bool) -> dict[str, Any]:
    base = {
        'x': 0,
        'y': 0,
        'items': [],
        'settings': settings,
        'criteria_error': True,
        'count_label': '—',
    }
    if minimum_armed:
        return {'pass': False, 'reject_code': 'TIMESFM_CRITERIA_UNAVAILABLE', **base}
    return {'pass': True, 'reject_code': None, **base}


def _load_criteria_context(
    signal: dict[str, Any],
    root: Path,
    momentum_bars: list[dict[str, Any]] | None,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    from operation_params import load_settings as load_operation  # noqa: PLC0415
    from timesfm_scan import annotate, load_settings, load_snapshot  # noqa: PLC0415

    settings = load_settings(root)
    operation = load_operation(root)
    snap = load_snapshot(root)
    rows = list(snap.get('forecasts') or []) if isinstance(snap, dict) else []
    annotation = annotate(signal, snap if isinstance(snap, dict) else None)
    ctx = build_context(
        signal=signal,
        scan_rows=rows,
        annotation=annotation,
        settings=settings,
        operation=operation,
        dashboard_root=root,
        momentum_bars=momentum_bars,
    )
    return settings, operation, annotation, rows, ctx


def evaluate_signal_criteria(
    signal: dict[str, Any],
    root: Path,
    *,
    momentum_bars: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    from timesfm_scan import load_settings  # noqa: PLC0415

    settings = load_settings(root)
    minimum = settings.get('min_criteria')
    try:
        settings, _op, annotation, rows, ctx = _load_criteria_context(signal, root, momentum_bars)
    except Exception:
        return _criteria_unavailable(settings, minimum_armed=minimum is not None)

    if str(annotation.get('agreement') or '') == 'sem_previsao' or _forecast_row(signal, rows) is None:
        return _sem_previsao_verdict(annotation, settings)

    try:
        scored = score_context(ctx)
        verdict = evaluate_minimum({**ctx, **scored})
        verdict['settings'] = settings
        return verdict
    except Exception:
        return _criteria_unavailable(settings, minimum_armed=minimum is not None)