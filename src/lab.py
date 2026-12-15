#!/usr/bin/env python3
"""Minimal multi-market research lab. No broker, no live trading. Stdlib only, except the
momentum stop, which reuses structural_levels and upstream trader-exit atr_of.
CSV: timestamp,open,high,low,close,volume,session (session=YYYY-MM-DD exchange-local).
Bars in chronological order; timestamps ISO 8601; timestamps should have timezone offsets.
Signals use fully closed bar i and enter at next bar open. Never trades across sessions.
"""
import argparse,csv,datetime as dt,json,math,statistics
from pathlib import Path

def read_bars(path):
    bars=[]
    with open(path,newline='') as f:
        for row in csv.DictReader(f):
            b={k:float(row[k]) for k in ('open','high','low','close','volume')}
            b.update(timestamp=row['timestamp'],session=row['session'])
            if not (0<b['low']<=min(b['open'],b['close'])<=max(b['open'],b['close'])<=b['high'] and b['volume']>=0):
                raise ValueError('invalid OHLCV: '+str(row))
            bars.append(b)
    if any(bars[i]['timestamp']>=bars[i+1]['timestamp'] for i in range(len(bars)-1)):
        raise ValueError('bars are not strictly sorted')
    return bars

def signal(strategy,session,i):
    """Signal at a closed bar. No forward information."""
    if i<5:return False
    closes=[b['close'] for b in session[:i+1]]
    if strategy=='orb':
        return i>=5 and closes[i]>max(b['high'] for b in session[:3]) and closes[i-1]<=max(b['high'] for b in session[:3])
    if strategy=='momentum':
        vols=[b['volume'] for b in session[i-5:i]]
        return closes[i]>max(closes[i-5:i]) and session[i]['volume']>1.5*statistics.mean(vols)
    if strategy=='vwap':
        def vwap(j):
            bs=session[:j+1]; den=sum(x['volume'] for x in bs)
            return sum(((x['high']+x['low']+x['close'])/3)*x['volume'] for x in bs)/den if den else float('nan')
        return closes[i]>vwap(i) and closes[i-1]<=vwap(i-1)
    raise ValueError(strategy)

# Momentum stop (operator decision 2026-12-14, F-035): last ZigZag swing low below entry
# minus K x ATR, reversal threshold M x ATR; ATR is upstream trader-exit atr_of.
MOMENTUM_ZIGZAG_M=2.0
MOMENTUM_ATR_K=1.0

def momentum_short_signal(session,i):
    """Short mirror of momentum long (operator decision 2026-12-15)."""
    if i<5:return False
    closes=[b['close'] for b in session[:i+1]]
    vols=[b['volume'] for b in session[i-5:i]]
    return closes[i]<min(closes[i-5:i]) and session[i]['volume']>1.5*statistics.mean(vols)

def momentum_structural_stop(history,entry,exit_mod,side='buy'):
    """Stop from bars up to the signal bar only. Returns (stop, None) or (None, reason)."""
    from structural_levels import structure_levels_zigzag
    hl=[{'h':b['high'],'l':b['low'],'c':b['close']} for b in history]
    if len(hl)<2:return None,'NO_STRUCTURE_BARS'
    atr,_=exit_mod.atr_of(hl,exit_mod.ATR_BARS)
    if not atr or atr<=0:return None,'NO_ATR'
    norm=str(side or 'buy').strip().lower()
    zig_side='sell' if norm in {'sell','short','s'} else 'buy'
    out=structure_levels_zigzag(hl,side=zig_side,entry=entry,threshold=MOMENTUM_ZIGZAG_M*atr,atr_k=MOMENTUM_ATR_K,atr=atr)
    if out.reason:return None,out.reason
    if zig_side=='buy':
        if out.stop is None or not 0<out.stop<entry:return None,'STOP_NOT_BELOW_ENTRY'
    elif out.stop is None or not entry<out.stop:
        return None,'STOP_NOT_ABOVE_ENTRY'
    return out.stop,None

MOMENTUM_TICKET_TARGET_R=1.5

def _momentum_signal_index(session,side):
    for i in range(len(session)-2,4,-1):
        fired=signal('momentum',session,i) if side=='buy' else momentum_short_signal(session,i)
        if fired:return i
    return None

def _momentum_ticket_at_index(bars,session,idx,side_n,exit_mod,position):
    if idx is None or idx+1>=len(session):
        return {'ok':False,'reason':'NO_SIGNAL' if idx is None else 'NO_ENTRY_BAR'}
    entry=session[idx+1]['open']
    global_idx=position[id(session[idx])]
    stop,reason=momentum_structural_stop(bars[:global_idx+1],entry,exit_mod,side=side_n)
    if reason:return {'ok':False,'reason':reason}
    risk=(entry-stop) if side_n=='buy' else (stop-entry)
    target=entry+MOMENTUM_TICKET_TARGET_R*risk if side_n=='buy' else entry-MOMENTUM_TICKET_TARGET_R*risk
    return {'ok':True,'signal_bar':session[idx]['timestamp'],
        'ticket':{'strategy_key':'momentum','side':side_n,'ticket_entry':entry,
            'ticket_stop':stop,'ticket_target':target,'levels_source':'lab_momentum'}}

def build_momentum_ticket(bars,*,side='buy',exit_mod=None,session_day=None,last_completed_bar_only=False):
    """Pure ticket from closed bars; stop history matches simulate (bars through signal bar)."""
    side_n='sell' if str(side).lower() in {'sell','short','s'} else 'buy'
    if exit_mod is None:
        from original import load_original
        exit_mod=load_original().exit
    sessions={}
    for b in bars:sessions.setdefault(b['session'],[]).append(b)
    position={id(b):k for k,b in enumerate(bars)}
    if session_day is not None:
        ss=sessions.get(session_day)
        if not ss:
            return {'ok':False,'reason':'NO_SIGNAL'}
        if last_completed_bar_only:
            if len(ss)<7:
                return {'ok':False,'reason':'INSUFFICIENT_SESSION'}
            idx=len(ss)-2
            fired=signal('momentum',ss,idx) if side_n=='buy' else momentum_short_signal(ss,idx)
            if not fired:
                return {'ok':False,'reason':'NO_SIGNAL'}
            return _momentum_ticket_at_index(bars,ss,idx,side_n,exit_mod,position)
        idx=_momentum_signal_index(ss,side_n)
        return _momentum_ticket_at_index(bars,ss,idx,side_n,exit_mod,position)
    for day in sorted(sessions.keys(),reverse=True):
        ss=sessions[day]
        idx=_momentum_signal_index(ss,side_n)
        if idx is None:continue
        return _momentum_ticket_at_index(bars,ss,idx,side_n,exit_mod,position)
    return {'ok':False,'reason':'NO_SIGNAL'}

def simulate(bars,strategy,fee_bps=5,slippage_bps=5,stop_pct=.0075,target_r=1.5,exit_mod=None,refusals=None):
    """stop_pct applies to orb/vwap only; momentum uses momentum_structural_stop (no percent)."""
    sessions={}
    for b in bars:sessions.setdefault(b['session'],[]).append(b)
    if strategy=='momentum' and exit_mod is None:
        from original import load_original
        exit_mod=load_original().exit
    position={id(b):k for k,b in enumerate(bars)}
    trades=[]
    for day,ss in sorted(sessions.items()):
        if len(ss)<12:continue
        # one entry per session, entry at NEXT bar open, exit at stop/target or final close
        for i in range(5,len(ss)-2):
            if not signal(strategy,ss,i):continue
            entry=ss[i+1]['open']*(1+slippage_bps/10000)
            if strategy=='momentum':
                stop,reason=momentum_structural_stop(bars[:position[id(ss[i])]+1],entry,exit_mod)
                if reason:
                    if refusals is not None:refusals.append({'session':day,'signal':ss[i]['timestamp'],'reason':reason})
                    continue
                risk_frac=(entry-stop)/entry
            else:
                risk_frac=stop_pct;stop=entry*(1-stop_pct)
            target=entry+(entry-stop)*target_r
            out=None;exit_at=None
            for j in range(i+1,len(ss)):
                b=ss[j]
                if j==i+1 and b['open']<=stop:out=b['open'];exit_at=j;break
                if b['low']<=stop:out=min(stop,b['open']);exit_at=j;break # stop first if both hit
                if b['high']>=target:out=target;exit_at=j;break
            if out is None:out=ss[-1]['close'];exit_at=len(ss)-1
            exit_price=out*(1-slippage_bps/10000)
            net_pct=(exit_price-entry)/entry-(2*fee_bps/10000)
            trades.append({'session':day,'strategy':strategy,'signal':ss[i]['timestamp'],'entry':entry,'exit':exit_price,'net_pct':net_pct*100,'r':net_pct/risk_frac,'exit_time':ss[exit_at]['timestamp']})
            break
    return trades

def report(trades):
    if not trades:return {'n':0,'status':'INSUFFICIENT_DATA'}
    returns=[t['net_pct'] for t in trades];wins=sum(r>0 for r in returns)
    pos=sum(max(0,r) for r in returns);neg=-sum(min(0,r) for r in returns)
    equity=peak=1.;maxdd=0
    for r in returns:
        equity*=1+r/100;peak=max(peak,equity);maxdd=max(maxdd,1-equity/peak)
    return {'n':len(trades),'win_rate_pct':round(100*wins/len(trades),2),'mean_net_pct':round(statistics.mean(returns),4),'profit_factor':round(pos/neg,3) if neg else None,'max_drawdown_pct':round(100*maxdd,3),'total_net_pct_compounded':round((equity-1)*100,3)}

def run(path,output,fees,slippage):
    bars=read_bars(path)
    dates=sorted(set(b['session'] for b in bars));cut=int(len(dates)*.7)
    train=set(dates[:cut]);test=set(dates[cut:]);output=Path(output);output.mkdir(parents=True,exist_ok=True)
    result={'disclaimer':'Research only. No brokerage integration. CSV data quality and costs must be validated before financial conclusions.', 'source':str(path),'sessions':len(dates),'train_sessions':len(train),'test_sessions':len(test),'cost_assumptions':{'fee_bps_per_side':fees,'slippage_bps_per_side':slippage},'strategies':{}}
    for strat in ('orb','vwap','momentum'):
        refused=[]
        a=simulate([b for b in bars if b['session'] in train],strat,fees,slippage,refusals=refused)
        b=simulate([b for b in bars if b['session'] in test],strat,fees,slippage,refusals=refused)
        stressed=simulate([x for x in bars if x['session'] in test],strat,fees*2,slippage*2)
        result['strategies'][strat]={'train':report(a),'test':report(b),'test_costs_x2':report(stressed),'decision':'INSUFFICIENT_EVIDENCE' if len(b)<100 else ('RESEARCH_CANDIDATE' if report(b)['mean_net_pct']>0 and report(stressed)['mean_net_pct']>0 else 'REJECT')}
        if strat=='momentum':
            counts={}
            for r in refused:counts[r['reason']]=counts.get(r['reason'],0)+1
            result['strategies'][strat]['stop_rule']='zigzag_swing_low_minus_k_atr'
            result['strategies'][strat]['refusals']=counts
        with open(output/(strat+'_trades.csv'),'w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=['session','strategy','signal','entry','exit','net_pct','r','exit_time']);w.writeheader();w.writerows(a+b)
    (output/'report.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--csv',required=True);p.add_argument('--output',default='reports');p.add_argument('--fee-bps',type=float,default=5);p.add_argument('--slippage-bps',type=float,default=5);a=p.parse_args();run(a.csv,a.output,a.fee_bps,a.slippage_bps)
