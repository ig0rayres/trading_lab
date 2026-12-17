"""Fundamental screening for Tá Barato (N103). Calls vendor trader-analyst/facts.py only."""
from __future__ import annotations

import math
from datetime import date
from statistics import mean, median

_FACTS_MOD = None


def _facts_api():
    global _FACTS_MOD
    if _FACTS_MOD is None:
        from original import load_analyst

        _FACTS_MOD = load_analyst().facts
    return _FACTS_MOD


def _parse_date(text: str) -> date:
    return date.fromisoformat(text[:10])


def _finite_number(value) -> float | None:
    if not isinstance(value, (int, float)):
        return None
    num = float(value)
    return num if math.isfinite(num) else None


def _instant_10k_by_end(raw_facts: list) -> dict[str, dict]:
    grouped: dict[str, dict] = {}
    for fact in raw_facts:
        form = (fact.get('form') or '').split('/')[0]
        if form != '10-K' or 'end' not in fact or 'val' not in fact:
            continue
        end = fact['end']
        stamp = (fact.get('filed', ''), fact.get('accn', ''))
        prev = grouped.get(end)
        if prev is None or stamp > (prev.get('filed', ''), prev.get('accn', '')):
            grouped[end] = fact
    return grouped


def _is_annual_duration(fact: dict) -> bool:
    form = (fact.get('form') or '').split('/')[0]
    if form != '10-K' or 'start' not in fact or 'end' not in fact or 'val' not in fact:
        return False
    try:
        span = (_parse_date(fact['end']) - _parse_date(fact['start'])).days
        if not 330 <= span <= 380:
            return False
        if fact.get('filed', '') < fact['end']:
            return False
        return math.isfinite(float(fact['val']))
    except (TypeError, ValueError, OverflowError):
        return False


def _latest_annual_fact(raw_facts: list) -> dict | None:
    found = [f for f in raw_facts if _is_annual_duration(f)]
    if not found:
        return None
    return max(found, key=lambda item: (item['end'], item.get('filed', '')))


def _latest_instant(end_map: dict[str, dict]) -> dict | None:
    if not end_map:
        return None
    end = max(end_map)
    return end_map[end]


def _annual_report_ends(facts_mod, companyfacts) -> list[str]:
    ends: set[str] = set()
    for concept in ('NetIncomeLoss', 'Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax'):
        for fact in facts_mod.facts_for(companyfacts, concept, 'USD'):
            if _is_annual_duration(fact):
                ends.add(fact['end'])
    return sorted(ends)


def _ttm_from_eps_series(eps_map: dict, as_of_end: str) -> float | None:
    ends = sorted(end for end in eps_map if end <= as_of_end)
    if len(ends) < 4:
        return None
    last4 = ends[-4:]
    if (_parse_date(last4[-1]) - _parse_date(last4[0])).days >= 300:
        return None
    total = 0.0
    for end in last4:
        node = eps_map[end]
        val = node.get('value', node) if isinstance(node, dict) else node
        num = _finite_number(val)
        if num is None:
            return None
        total += num
    return round(total, 2)


def _close_on_or_before(bars: list | None, end_str: str) -> float | None:
    if not bars:
        return None
    target = _parse_date(end_str)
    best_day = None
    best_close = None
    for bar in bars:
        raw = bar.get('date') or str(bar.get('at', ''))[:10]
        if not raw:
            continue
        day = _parse_date(raw)
        if day <= target and (best_day is None or day > best_day):
            best_day = day
            best_close = _finite_number(bar.get('close'))
    return best_close


def _history_stat(values: list[float], mode: str) -> float | None:
    if not values:
        return None
    if mode == 'median':
        return float(median(values))
    if mode == 'mean':
        return float(mean(values))
    return None


def _build_pe_history(eps_map, bars, ends: list[str]) -> list[float]:
    points: list[float] = []
    for end in ends:
        ttm = _ttm_from_eps_series(eps_map, end)
        close = _close_on_or_before(bars, end)
        if ttm is None or ttm <= 0 or close is None or close <= 0:
            continue
        points.append(close / ttm)
    return points


def _build_pb_history(equity_by_end, shares_by_end, bars, ends: list[str]) -> list[float]:
    points: list[float] = []
    for end in ends:
        eq = equity_by_end.get(end)
        sh = shares_by_end.get(end)
        if not eq or not sh:
            continue
        book = _finite_number(eq.get('val'))
        shares = _finite_number(sh.get('val'))
        close = _close_on_or_before(bars, end)
        if book is None or shares is None or book <= 0 or shares <= 0 or close is None:
            continue
        points.append(close / (book / shares))
    return points


def _factor(value=None, reason: str = '') -> dict:
    out = {'reason': reason}
    if value is not None:
        out['value'] = value
    return out


def _history_params_ready(params: dict) -> tuple[bool, str]:
    keys = ('tb_history_window', 'tb_history_min_points', 'tb_history_stat', 'tb_history_discount')
    if any(params.get(k) in (None, '') for k in keys):
        return False, 'TB_HISTORY_PARAMS_UNSET'
    stat = str(params.get('tb_history_stat') or '').strip()
    if stat not in ('mean', 'median'):
        return False, 'TB_HISTORY_PARAMS_UNSET'
    window = str(params.get('tb_history_window') or '').strip()
    if not window:
        return False, 'TB_HISTORY_PARAMS_UNSET'
    disc = _finite_number(params.get('tb_history_discount'))
    if disc is None or disc < 0 or disc >= 1:
        return False, 'TB_HISTORY_DISCOUNT_INVALID'
    min_pts = params.get('tb_history_min_points')
    if not isinstance(min_pts, int) or min_pts < 1:
        try:
            min_pts = int(min_pts)
        except (TypeError, ValueError):
            return False, 'TB_HISTORY_PARAMS_UNSET'
        if min_pts < 1:
            return False, 'TB_HISTORY_PARAMS_UNSET'
    return True, ''


def _dcf_params_ready(params: dict) -> tuple[str, float | None, float | None, float | None]:
    rate = _finite_number(params.get('tb_dcf_discount_rate'))
    growth = _finite_number(params.get('tb_dcf_growth'))
    margin = _finite_number(params.get('tb_dcf_margin_of_safety'))
    if rate is None or growth is None or margin is None:
        return 'TB_DCF_UNSET', None, None, None
    if margin < 0 or margin >= 1:
        return 'TB_DCF_MARGIN_INVALID', None, None, None
    return '', rate, growth, margin


def _gordon_value(fcf: float, growth: float, rate: float, shares: float) -> tuple[float | None, str]:
    if rate <= growth:
        return None, 'DCF_RATE_NOT_ABOVE_GROWTH'
    total = fcf * (1.0 + growth) / (rate - growth)
    return total / shares, ''


def _fetch_companyfacts(symbol, fetcher, facts_mod):
    maps = facts_mod.ticker_ciks(fetcher)
    record = maps.get(symbol.upper().replace('-', '.'))
    if not record:
        return None
    cik = record[0]
    url = 'https://data.sec.gov/api/xbrl/companyfacts/CIK%s.json' % cik
    return fetcher.json(url)


def _dividend_per_share(facts_mod, companyfacts, shares_fact) -> tuple[float | None, str]:
    per_share = _latest_annual_fact(facts_mod.facts_for(companyfacts, 'CommonStockDividendsPerShareDeclared', 'USD/shares'))
    if per_share:
        val = _finite_number(per_share.get('val'))
        return (val, '') if val is not None else (None, 'MISSING_DIVIDEND')
    pay = _latest_annual_fact(facts_mod.facts_for(companyfacts, 'PaymentsOfDividendsCommonStock', 'USD'))
    shares = _finite_number(shares_fact.get('val')) if shares_fact else None
    if not pay or shares is None or shares <= 0:
        return None, 'MISSING_DIVIDEND'
    paid = _finite_number(pay.get('val'))
    if paid is None:
        return None, 'MISSING_DIVIDEND'
    return abs(paid) / shares, ''


def _net_debt_inputs(facts_mod, companyfacts) -> tuple[float | None, str]:
    tags = (
        ('LongTermDebt', 'MISSING_DEBT'),
        ('LongTermDebtCurrent', 'MISSING_DEBT'),
        ('ShortTermBorrowings', 'MISSING_DEBT'),
        ('CashAndCashEquivalents', 'MISSING_CASH'),
    )
    values = []
    for tag, miss in tags:
        fact = _latest_annual_fact(facts_mod.facts_for(companyfacts, tag, 'USD'))
        if not fact:
            return None, miss
        num = _finite_number(fact.get('val'))
        if num is None:
            return None, miss
        values.append(num)
    debt = values[0] + values[1] + values[2] - values[3]
    return debt, ''


REASON_ORDER = (
    'SEC_USER_AGENT_MISSING',
    'MISSING_EPS',
    'PE_EPS_NOT_POSITIVE',
    'MISSING_BOOK',
    'MISSING_SHARES',
    'MISSING_DIVIDEND',
    'MISSING_ROE_INPUTS',
    'ROE_EQUITY_NOT_POSITIVE',
    'MISSING_DEBT',
    'MISSING_CASH',
    'MISSING_EBITDA',
    'MISSING_CASH_FLOW',
    'TB_PE_UNSET',
    'TB_PB_UNSET',
    'TB_DY_UNSET',
    'TB_ROE_UNSET',
    'TB_NET_DEBT_EBITDA_UNSET',
    'TB_NET_DEBT_EQUITY_UNSET',
    'TB_DCF_UNSET',
    'TB_DCF_MARGIN_INVALID',
    'TB_HISTORY_PARAMS_UNSET',
    'TB_HISTORY_DISCOUNT_INVALID',
    'TB_HISTORY_INSUFFICIENT',
    'TB_PE_ABOVE_MAX',
    'TB_PB_ABOVE_MAX',
    'TB_PE_ABOVE_OWN_HISTORY',
    'TB_PB_ABOVE_OWN_HISTORY',
    'TB_DY_BELOW_MIN',
    'TB_ROE_BELOW_MIN',
    'TB_NET_DEBT_EBITDA_ABOVE_MAX',
    'TB_NET_DEBT_EQUITY_ABOVE_MAX',
    'DCF_RATE_NOT_ABOVE_GROWTH',
    'TB_DCF_ABOVE_VALUE',
)


def _pick_reason(ctx: dict) -> str:
    active = set(ctx.get('reasons', []))
    for code in REASON_ORDER:
        if code in active:
            return code
    return ''


def _resolve_payload(symbol, companyfacts, fetcher, facts_mod, reasons):
    if companyfacts is not None:
        return companyfacts
    if fetcher is None:
        reasons.append('MISSING_EPS')
        return None
    payload = _fetch_companyfacts(symbol, fetcher, facts_mod)
    if payload is None:
        reasons.append('MISSING_EPS')
    return payload


def _fill_pe_pb(report, price_num, equity_latest, shares_latest, factors, reasons):
    ttm_eps = (report.get('ttm') or {}).get('eps_diluted')
    if ttm_eps is None:
        reasons.append('MISSING_EPS')
        factors['pe'] = _factor(reason='MISSING_EPS')
    elif ttm_eps <= 0:
        reasons.append('PE_EPS_NOT_POSITIVE')
        factors['pe'] = _factor(value=price_num / ttm_eps if price_num else None, reason='PE_EPS_NOT_POSITIVE')
    else:
        factors['pe'] = _factor(value=price_num / ttm_eps if price_num else None)
    if not equity_latest:
        reasons.append('MISSING_BOOK')
        factors['pb'] = _factor(reason='MISSING_BOOK')
        return
    if not shares_latest:
        reasons.append('MISSING_SHARES')
        factors['pb'] = _factor(reason='MISSING_SHARES')
        return
    book = _finite_number(equity_latest.get('val'))
    shares = _finite_number(shares_latest.get('val'))
    if book is None or shares is None or shares <= 0 or book <= 0:
        reasons.append('MISSING_BOOK')
        factors['pb'] = _factor(reason='MISSING_BOOK')
    else:
        factors['pb'] = _factor(value=price_num / (book / shares) if price_num else None)


def _fill_dy_roe(report, price_num, equity_latest, shares_latest, facts_mod, payload, factors, reasons):
    div_ps, div_reason = _dividend_per_share(facts_mod, payload, shares_latest)
    if div_reason:
        reasons.append(div_reason)
        factors['dy'] = _factor(reason=div_reason)
    elif price_num and price_num > 0 and div_ps is not None:
        factors['dy'] = _factor(value=div_ps / price_num)
    else:
        reasons.append('MISSING_DIVIDEND')
        factors['dy'] = _factor(reason='MISSING_DIVIDEND')
    ttm_ni = (report.get('ttm') or {}).get('net_income')
    if ttm_ni is None or not equity_latest:
        reasons.append('MISSING_ROE_INPUTS')
        factors['roe'] = _factor(reason='MISSING_ROE_INPUTS')
        return
    book = _finite_number(equity_latest.get('val'))
    ni = _finite_number(ttm_ni)
    if book is None or ni is None:
        reasons.append('MISSING_ROE_INPUTS')
        factors['roe'] = _factor(reason='MISSING_ROE_INPUTS')
    elif book <= 0:
        reasons.append('ROE_EQUITY_NOT_POSITIVE')
        factors['roe'] = _factor(reason='ROE_EQUITY_NOT_POSITIVE')
    else:
        factors['roe'] = _factor(value=ni / book)


def _fill_leverage(facts_mod, payload, equity_latest, factors, reasons):
    net_debt, debt_reason = _net_debt_inputs(facts_mod, payload)
    if debt_reason:
        reasons.append(debt_reason)
    ebitda_fact = _latest_annual_fact(
        facts_mod.facts_for(payload, 'EarningsBeforeInterestTaxesDepreciationAndAmortization', 'USD'),
    )
    ebitda = _finite_number(ebitda_fact.get('val')) if ebitda_fact else None
    if ebitda is None:
        reasons.append('MISSING_EBITDA')
        factors['net_debt_ebitda'] = _factor(reason='MISSING_EBITDA')
    elif net_debt is None:
        factors['net_debt_ebitda'] = _factor(reason=debt_reason)
    elif ebitda == 0:
        factors['net_debt_ebitda'] = _factor()
    else:
        factors['net_debt_ebitda'] = _factor(value=net_debt / ebitda)
    if net_debt is None:
        factors['net_debt_equity'] = _factor(reason=debt_reason)
    elif not equity_latest:
        factors['net_debt_equity'] = _factor(reason='MISSING_BOOK')
    else:
        book = _finite_number(equity_latest.get('val'))
        if book is None or book <= 0:
            factors['net_debt_equity'] = _factor(reason='ROE_EQUITY_NOT_POSITIVE')
        else:
            factors['net_debt_equity'] = _factor(value=net_debt / book)


def _fill_dcf(facts_mod, payload, shares_latest, params, factors, reasons):
    op_cf = _latest_annual_fact(facts_mod.facts_for(payload, 'NetCashProvidedByUsedInOperatingActivities', 'USD'))
    capex = _latest_annual_fact(facts_mod.facts_for(payload, 'PaymentsToAcquirePropertyPlantAndEquipment', 'USD'))
    dcf_label, d_rate, d_growth, _margin = _dcf_params_ready(params)
    if not op_cf or not capex:
        reasons.append('MISSING_CASH_FLOW')
        factors['dcf'] = _factor(reason='MISSING_CASH_FLOW')
        return
    if not shares_latest:
        reasons.append('MISSING_SHARES')
        factors['dcf'] = _factor(reason='MISSING_SHARES')
        return
    fcf_left = _finite_number(op_cf.get('val'))
    fcf_right = _finite_number(capex.get('val'))
    shares = _finite_number(shares_latest.get('val'))
    if fcf_left is None or fcf_right is None or shares is None or shares <= 0:
        reasons.append('MISSING_CASH_FLOW')
        factors['dcf'] = _factor(reason='MISSING_CASH_FLOW')
        return
    fcf = fcf_left - fcf_right
    if dcf_label:
        factors['dcf'] = _factor(reason=dcf_label)
        return
    gval, grow_reason = _gordon_value(fcf, d_growth, d_rate, shares)
    factors['dcf'] = _factor(reason=grow_reason) if grow_reason else _factor(value=gval)


def _fill_history(facts_mod, payload, params, price_bars, equity_map, shares_map, factors, reasons):
    hist_ready, hist_param_reason = _history_params_ready(params)
    if not hist_ready:
        reasons.append(hist_param_reason)
        factors['history_pe'] = _factor(reason=hist_param_reason)
        factors['history_pb'] = _factor(reason=hist_param_reason)
        return
    if price_bars is None:
        reasons.append('TB_HISTORY_INSUFFICIENT')
        factors['history_pe'] = _factor(reason='TB_HISTORY_INSUFFICIENT')
        factors['history_pb'] = _factor(reason='TB_HISTORY_INSUFFICIENT')
        return
    ends = _annual_report_ends(facts_mod, payload)
    eps_map, _used = facts_mod.series(payload, 'eps_diluted')
    pe_hist = _build_pe_history(eps_map, price_bars, ends)
    pb_hist = _build_pb_history(equity_map, shares_map, price_bars, ends)
    min_pts = int(params['tb_history_min_points'])
    if len(pe_hist) < min_pts or len(pb_hist) < min_pts:
        reasons.append('TB_HISTORY_INSUFFICIENT')
        factors['history_pe'] = _factor(reason='TB_HISTORY_INSUFFICIENT')
        factors['history_pb'] = _factor(reason='TB_HISTORY_INSUFFICIENT')
        return
    _apply_history_refs(params, pe_hist, pb_hist, factors, reasons)


def _apply_history_refs(params, pe_hist, pb_hist, factors, reasons):
    stat = str(params['tb_history_stat']).strip()
    discount = float(params['tb_history_discount'])
    ref_pe = _history_stat(pe_hist, stat)
    ref_pb = _history_stat(pb_hist, stat)
    factors['history_pe'] = _factor(value=ref_pe)
    factors['history_pb'] = _factor(value=ref_pb)
    cur_pe = factors.get('pe', {}).get('value')
    cur_pb = factors.get('pb', {}).get('value')
    if ref_pe is not None and cur_pe is not None and cur_pe > ref_pe * (1.0 - discount):
        reasons.append('TB_PE_ABOVE_OWN_HISTORY')
        factors['history_pe']['reason'] = 'TB_PE_ABOVE_OWN_HISTORY'
    if ref_pb is not None and cur_pb is not None and cur_pb > ref_pb * (1.0 - discount):
        reasons.append('TB_PB_ABOVE_OWN_HISTORY')
        factors['history_pb']['reason'] = 'TB_PB_ABOVE_OWN_HISTORY'


def _apply_scalar_gates(params, factors, reasons):
    checks = (
        ('pe', 'tb_pe_max', 'TB_PE_UNSET', 'TB_PE_ABOVE_MAX', lambda cur, lim: cur > lim),
        ('pb', 'tb_pb_max', 'TB_PB_UNSET', 'TB_PB_ABOVE_MAX', lambda cur, lim: cur > lim),
        ('dy', 'tb_dy_min', 'TB_DY_UNSET', 'TB_DY_BELOW_MIN', lambda cur, lim: cur < lim),
        ('roe', 'tb_roe_min', 'TB_ROE_UNSET', 'TB_ROE_BELOW_MIN', lambda cur, lim: cur < lim),
    )
    for key, param_key, unset, fail, cmp in checks:
        limit = _finite_number(params.get(param_key))
        cur = _finite_number((factors.get(key) or {}).get('value'))
        if limit is None:
            reasons.append(unset)
            if key in factors:
                factors[key]['reason'] = unset
            continue
        if cur is None or not cmp(cur, limit):
            continue
        reasons.append(fail)
        factors[key]['reason'] = fail


def _apply_leverage_gates(params, factors, reasons):
    lim_e = _finite_number(params.get('tb_net_debt_ebitda_max'))
    cur_e = _finite_number((factors.get('net_debt_ebitda') or {}).get('value'))
    if lim_e is None:
        reasons.append('TB_NET_DEBT_EBITDA_UNSET')
    elif cur_e is not None and cur_e > lim_e:
        reasons.append('TB_NET_DEBT_EBITDA_ABOVE_MAX')
        factors['net_debt_ebitda']['reason'] = 'TB_NET_DEBT_EBITDA_ABOVE_MAX'
    lim_eq = _finite_number(params.get('tb_net_debt_equity_max'))
    cur_eq = _finite_number((factors.get('net_debt_equity') or {}).get('value'))
    if lim_eq is None:
        reasons.append('TB_NET_DEBT_EQUITY_UNSET')
    elif cur_eq is not None and cur_eq > lim_eq:
        reasons.append('TB_NET_DEBT_EQUITY_ABOVE_MAX')
        factors['net_debt_equity']['reason'] = 'TB_NET_DEBT_EQUITY_ABOVE_MAX'


def _apply_dcf_gate(params, factors, reasons, price_num):
    dcf_label, _rate, _growth, d_margin = _dcf_params_ready(params)
    if dcf_label:
        reasons.append(dcf_label)
        if factors.get('dcf') and not factors['dcf'].get('reason'):
            factors['dcf']['reason'] = dcf_label
        return
    gval = _finite_number((factors.get('dcf') or {}).get('value'))
    if gval is None or price_num is None or price_num <= gval * (1.0 - d_margin):
        return
    reasons.append('TB_DCF_ABOVE_VALUE')
    factors.setdefault('dcf', {})['reason'] = 'TB_DCF_ABOVE_VALUE'


def _apply_param_gates(params, factors, reasons, price_num):
    _apply_scalar_gates(params, factors, reasons)
    _apply_leverage_gates(params, factors, reasons)
    _apply_dcf_gate(params, factors, reasons, price_num)


def evaluate_fundamentals(symbol, price, params, *, companyfacts=None, fetcher=None, price_bars=None) -> dict:
    facts_mod = _facts_api()
    factors: dict[str, dict] = {}
    reasons: list[str] = []
    if not facts_mod.user_agent():
        reasons.append('SEC_USER_AGENT_MISSING')
        return {'factors': factors, 'reason': _pick_reason({'reasons': reasons})}
    payload = _resolve_payload(symbol, companyfacts, fetcher, facts_mod, reasons)
    if payload is None:
        return {'factors': factors, 'reason': _pick_reason({'reasons': reasons})}
    report = facts_mod.analyse(payload)
    price_num = _finite_number(price)
    equity_map = _instant_10k_by_end(facts_mod.facts_for(payload, 'StockholdersEquity', 'USD'))
    shares_map = _instant_10k_by_end(facts_mod.facts_for(payload, 'CommonStockSharesOutstanding', 'shares'))
    equity_latest = _latest_instant(equity_map)
    shares_latest = _latest_instant(shares_map)
    _fill_pe_pb(report, price_num, equity_latest, shares_latest, factors, reasons)
    _fill_dy_roe(report, price_num, equity_latest, shares_latest, facts_mod, payload, factors, reasons)
    _fill_leverage(facts_mod, payload, equity_latest, factors, reasons)
    _fill_dcf(facts_mod, payload, shares_latest, params, factors, reasons)
    _fill_history(facts_mod, payload, params, price_bars, equity_map, shares_map, factors, reasons)
    _apply_param_gates(params, factors, reasons, price_num)
    dcf_reason = (factors.get('dcf') or {}).get('reason')
    if dcf_reason == 'DCF_RATE_NOT_ABOVE_GROWTH':
        reasons.append(dcf_reason)
    return {'factors': factors, 'reason': _pick_reason({'reasons': reasons})}