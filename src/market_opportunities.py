"""Cross-market, offline-verifiable shadow opportunity screens; NEVER an order signal.

Input JSON: {market, symbol, bars:[{at,close,high,low,volume}, ...],
              quality_verified:boolean, event_reviewed:boolean}
Not a substitute for market/news feeds, corporate-actions handling, or execution.
"""
import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, pstdev

MARKETS = {'US_EQUITY', 'B3_EQUITY', 'CRYPTO'}
DROP_RADAR = {'US_EQUITY': 5.0, 'B3_EQUITY': 5.0, 'CRYPTO': 8.0}
DROP_EXTREME = {'US_EQUITY': 10.0, 'B3_EQUITY': 10.0, 'CRYPTO': 15.0}

def inspect(item):
    market = item.get('market')
    symbol = item.get('symbol')
    if market not in MARKETS or not isinstance(symbol, str) or not symbol or len(symbol)>28:
        raise ValueError('INVALID_MARKET_OR_SYMBOL')
    bars = item.get('bars')
    if not isinstance(bars, list) or len(bars)<6:
        raise ValueError('INSUFFICIENT_BARS')
    stamp=[]; prices=[]; volumes=[]; highs=[]; lows=[]
    for b in bars:
        at=datetime.fromisoformat(str(b['at']).replace('Z','+00:00'))
        if at.tzinfo is None or at.utcoffset() is None: raise ValueError('UNZONED_TIMESTAMP')
        close=float(b['close']); high=float(b['high']); low=float(b['low']); volume=float(b['volume'])
        if not all(map(math.isfinite,(close,high,low,volume))) or close<=0 or low<=0 or high<close or close<low or volume<0:
            raise ValueError('INVALID_BAR')
        stamp.append(at.astimezone(timezone.utc));prices.append(close);volumes.append(volume);highs.append(high);lows.append(low)
    if any(b<=a for a,b in zip(stamp,stamp[1:])):raise ValueError('UNSORTED_OR_DUPLICATE_BARS')
    # Use the last 5 completed bars; reject stale source data rather than saying 'live'.
    peak=max(prices[-6:-1]);last=prices[-1]
    drawdown_pct=100*(last/peak-1)
    returns=[math.log(prices[i]/prices[i-1]) for i in range(1,len(prices))]
    vol_pct=100*pstdev(returns[-min(20,len(returns)):])
    fall=abs(drawdown_pct)
    trigger=fall>=DROP_RADAR[market]
    # Evidence of rebound is recorded separately from price drawdown.
    last_rebound=last>prices[-2] and last> (highs[-2]+lows[-2])/2
    flags=[]
    if not item.get('quality_verified'):flags.append('QUALITY_UNVERIFIED')
    if not item.get('event_reviewed'):flags.append('CATALYST_NOT_REVIEWED')
    if not last_rebound:flags.append('REVERSAL_UNCONFIRMED')
    if vol_pct==0:flags.append('VOLATILITY_UNAVAILABLE')
    if not trigger:flags.append('DROP_BELOW_RADAR_THRESHOLD')
    return {'market':market,'symbol':symbol,'strategy':'TA_BARATO_DEMAIS','mode':'SHADOW_ONLY',
            'as_of':stamp[-1].isoformat(),'drop_pct_from_previous_5_bar_peak':round(fall,3),
            'return_volatility_pct':round(vol_pct,3),'extreme_drop':fall>=DROP_EXTREME[market],
            'radar_candidate':trigger,'rebound_confirmation':last_rebound,
            'issues':flags,'paper_approved':False,'orders_sent':0}

_TICKET_BLOCK_ISSUES=frozenset({'QUALITY_UNVERIFIED','VOLATILITY_UNAVAILABLE','REVERSAL_UNCONFIRMED','DROP_BELOW_RADAR_THRESHOLD'})

def _bars_hlc(bars):
    return [{'h':float(b['high']),'l':float(b['low']),'c':float(b['close'])} for b in bars]

def _ticket_block_reason(flags):
    for code in flags:
        if code in _TICKET_BLOCK_ISSUES:return code
    return None

def screen_ta_barato_short(item):
    """Short mirror of inspect: rise from 5-bar trough and rejection (shadow fields only)."""
    market= item.get('market')
    symbol=item.get('symbol')
    if market not in MARKETS or not isinstance(symbol,str) or not symbol or len(symbol)>28:
        raise ValueError('INVALID_MARKET_OR_SYMBOL')
    bars=item.get('bars')
    if not isinstance(bars,list) or len(bars)<6:raise ValueError('INSUFFICIENT_BARS')
    stamp=[];prices=[];highs=[];lows=[]
    for b in bars:
        at=datetime.fromisoformat(str(b['at']).replace('Z','+00:00'))
        if at.tzinfo is None or at.utcoffset() is None:raise ValueError('UNZONED_TIMESTAMP')
        close=float(b['close']);high=float(b['high']);low=float(b['low']);volume=float(b['volume'])
        if not all(map(math.isfinite,(close,high,low,volume))) or close<=0 or low<=0 or high<close or close<low or volume<0:
            raise ValueError('INVALID_BAR')
        stamp.append(at.astimezone(timezone.utc));prices.append(close);highs.append(high);lows.append(low)
    if any(b<=a for a,b in zip(stamp,stamp[1:])):raise ValueError('UNSORTED_OR_DUPLICATE_BARS')
    trough=min(prices[-6:-1]);last=prices[-1]
    rise_pct=100*(last/trough-1)
    trigger=rise_pct>=DROP_RADAR[market]
    rejection=last<prices[-2] and last<(highs[-2]+lows[-2])/2
    flags=[]
    if not item.get('quality_verified'):flags.append('QUALITY_UNVERIFIED')
    if not item.get('event_reviewed'):flags.append('CATALYST_NOT_REVIEWED')
    if not rejection:flags.append('REVERSAL_UNCONFIRMED')
    returns=[math.log(prices[i]/prices[i-1]) for i in range(1,len(prices))]
    vol_pct=100*pstdev(returns[-min(20,len(returns)):])
    if vol_pct==0:flags.append('VOLATILITY_UNAVAILABLE')
    if not trigger:flags.append('DROP_BELOW_RADAR_THRESHOLD')
    return {'market':market,'symbol':symbol,'radar_candidate':trigger,'issues':flags,
            'rise_pct_from_previous_5_bar_trough':round(rise_pct,3),'rejection_confirmation':rejection}

def _compose_ta_barato_levels(item,*,side,operation_params):
    from timesfm_scan import compose_structural_levels
    op=operation_params or {}
    entry=float(item['bars'][-1]['close'])
    return compose_structural_levels(_bars_hlc(item['bars']),side=side,entry=entry,
        detector=op.get('structure_detector'),pivot_bars=op.get('structure_pivot_bars'),
        zigzag_m=op.get('structure_zigzag_m'),structure_atr_k=op.get('structure_atr_k'),
        target_r=float(op.get('target_r') or 2.0),min_rr=float(op.get('min_reward_risk') or 2.0))

_TB_HISTORY_KEYS = ('tb_history_window', 'tb_history_min_points', 'tb_history_stat', 'tb_history_discount')

def _tb_history_params_filled(operation_params):
    op = operation_params or {}
    return all(op.get(key) not in (None, '') for key in _TB_HISTORY_KEYS)

def _bars_from_yahoo_series(series):
    stamp = series.get('t') or []
    closes = series.get('c') or []
    bars = []
    for ts, close in zip(stamp, closes):
        if ts is None or close is None:
            continue
        day = datetime.fromtimestamp(int(ts), timezone.utc).date().isoformat()
        bars.append({'date': day, 'close': float(close)})
    return bars

def _tb_history_bars_from_scanner(symbol, window, scanner):
    path = scanner.chart_path(symbol, str(window), '1d')
    raw = scanner.yahoo_get(path)
    chart = raw.get('chart') if isinstance(raw, dict) else None
    results = chart.get('result') if isinstance(chart, dict) else None
    if not results:
        return []
    series_fn = getattr(scanner, 'series_from_result', None)
    if not callable(series_fn):
        raise RuntimeError('scanner.series_from_result unavailable')
    return _bars_from_yahoo_series(series_fn(results[0]))

def _load_tb_history_bars(symbol, operation_params):
    if not _tb_history_params_filled(operation_params):
        return None
    from original import load_original
    scanner = load_original().scanner
    window = operation_params['tb_history_window']
    return _tb_history_bars_from_scanner(symbol, window, scanner)

def _sec_fetcher():
    from original import load_analyst
    facts_mod = load_analyst().facts
    ua = facts_mod.user_agent()
    if not ua:
        return None
    inner = facts_mod.Fetcher(ua=ua)

    class _Adapter:
        @staticmethod
        def json(url, name='sec.json'):
            return inner.json(url, name)

    return _Adapter()

def _evaluate_tb_fundamentals(symbol, price, operation_params):
    from ta_barato_fundamentals import evaluate_fundamentals
    params = operation_params or {}
    price_bars = _load_tb_history_bars(symbol, params) if _tb_history_params_filled(params) else None
    return evaluate_fundamentals(symbol, price, params, fetcher=_sec_fetcher(), price_bars=price_bars)

def build_ta_barato_ticket(item,*,side='buy',operation_params=None):
    side_n='sell' if str(side).lower() in {'sell','short','s'} else 'buy'
    if side_n == 'sell':
        return {'ok': False, 'reason': 'TB_LONG_ONLY'}
    market = item.get('market')
    if market != 'US_EQUITY':
        return {'ok': False, 'reason': 'MARKET_FUNDAMENTALS_UNAVAILABLE'}
    symbol = str(item.get('symbol') or '').strip()
    if not symbol:
        raise ValueError('INVALID_MARKET_OR_SYMBOL')
    bars = item.get('bars')
    if not isinstance(bars, list) or len(bars) < 1:
        raise ValueError('INSUFFICIENT_BARS')
    entry = float(bars[-1]['close'])
    fundamentals = _evaluate_tb_fundamentals(symbol, entry, operation_params)
    reason = fundamentals.get('reason') or ''
    factors = fundamentals.get('factors') or {}
    if reason:
        return {'ok': False, 'reason': reason, 'factors': factors}
    composed = _compose_ta_barato_levels(item, side=side_n, operation_params=operation_params)
    if composed.get('reason'):
        return {'ok': False, 'reason': composed['reason'], 'factors': factors}
    return {'ok': True, 'ticket': {'strategy_key': 'ta_barato', 'side': side_n, 'ticket_entry': entry,
        'ticket_stop': composed['stop'], 'ticket_target': composed['target'], 'levels_source': 'structure_1h'}}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--input',required=True);parser.add_argument('--output')
    args=parser.parse_args()
    inp=Path(args.input); obj=json.loads(inp.read_text())
    rows=obj if isinstance(obj,list) else [obj]
    output={'schema_version':'opportunity-v4','mode':'SHADOW_ONLY','opportunities':[inspect(x) for x in rows], 'orders_sent':0}
    if args.output:
        path=Path(args.output);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(output,indent=2))
    print(json.dumps(output,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
