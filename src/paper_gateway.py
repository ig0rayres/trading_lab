"""Explicit, single-order Alpaca Paper gateway. No automation, no live endpoint.

This does not infer a trading edge. Signal evidence and fresh price must be
prepared independently; unverified news_cycle outputs never qualify.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.request import Request, urlopen

from paper_audit import PAPER_URL, get_json, validate_env, amount
from us_equity_symbol import normalize_us_symbol

ALLOWED_KEYS = {'symbol','side','asset_class','event_id','primary_source_url',
                'event_verified_at_utc','price_observed_at_utc','entry','stop','target',
                'quantity','event_verified','reaction_confirmed','news_first'}
LOG = Path('/app/reports/paper/submissions.jsonl')
OPERATOR_LEVELS_SOURCE = 'operator_ticket'


def _min_reward_risk() -> float:
    try:
        from operation_params import dashboard_root, load_settings  # noqa: PLC0415

        return float(load_settings(dashboard_root()).get('min_reward_risk') or 2.0)
    except Exception:
        return 2.0


def _trade_caps(
    fx: Decimal,
    dashboard_root: Path | None = None,
) -> tuple[Decimal, Decimal]:
    try:
        from operation_params import dashboard_root as default_root  # noqa: PLC0415
        from operation_params import trade_caps_decimal  # noqa: PLC0415

        root = dashboard_root if dashboard_root is not None else default_root()
        return trade_caps_decimal(root, fx, env=os.environ)[:2]
    except Exception:
        return Decimal('50') / fx, Decimal('5000') / fx


def parse_time(x):
    d = datetime.fromisoformat(str(x).replace('Z','+00:00'))
    if d.tzinfo is None:
        raise ValueError('Naive timestamp')
    return d.astimezone(timezone.utc)

def fingerprint(ticket):
    packed=json.dumps(ticket,sort_keys=True,separators=(',',':'))
    return hashlib.sha256(packed.encode()).hexdigest()[:24]

def _operation_bracket_caps_gate(
    t: dict,
    fx: Decimal,
    *,
    dashboard_root: Path | None = None,
) -> list[str]:
    reasons: list[str] = []
    side = str(t.get('side') or 'buy').lower()
    if side not in ('buy', 'sell'):
        reasons.append('INVALID_SIDE')
    if t.get('asset_class') != 'us_equity':
        reasons.append('UNSUPPORTED_ASSET')
    if normalize_us_symbol(str(t.get('symbol', ''))) is None:
        reasons.append('INVALID_SYMBOL')
    try:
        entry = amount(t['entry'])
        stop = amount(t['stop'])
        target = amount(t['target'])
        qty = t['quantity']
        if type(qty) != int or qty < 1 or qty > 10000:
            reasons.append('INVALID_INTEGER_QUANTITY')
            return reasons
        min_rr = Decimal(str(_min_reward_risk()))
        if side == 'sell':
            if not (
                stop > entry > 0
                and entry > target
                and entry - target >= min_rr * (stop - entry)
            ):
                reasons.append('INVALID_BRACKET_OR_REWARD')
                return reasons
            risk = qty * (stop - entry)
        elif not (
            entry > stop > 0
            and target > entry
            and target - entry >= min_rr * (entry - stop)
        ):
            reasons.append('INVALID_BRACKET_OR_REWARD')
            return reasons
        else:
            risk = qty * (entry - stop)
        risk_cap, notional_cap = _trade_caps(fx, dashboard_root=dashboard_root)
        notional = qty * entry
        if risk > risk_cap or notional > notional_cap:
            reasons.append('CAPITAL_OR_ONE_PERCENT_RISK_EXCEEDED')
    except (KeyError, ValueError, TypeError):
        reasons.append('INVALID_NUMERIC_OR_TIME_FIELD')
    return reasons


def ticket_gate(t, fx, now=None, dashboard_root: Path | None = None):
    now=now or datetime.now(timezone.utc)
    if (
        isinstance(t, dict)
        and 'event_id' not in t
        and t.get('news_first') is not True
        and {'entry', 'stop', 'target', 'quantity'} <= set(t)
    ):
        return _operation_bracket_caps_gate(t, fx, dashboard_root=dashboard_root)
    reasons=[]
    if not isinstance(t,dict) or set(t)-ALLOWED_KEYS:
        return ['INVALID_TICKET_SCHEMA']
    if t.get('news_first') is not True or t.get('event_verified') is not True or t.get('reaction_confirmed') is not True:
        reasons.append('NEWS_OR_REACTION_NOT_VERIFIED')
    side = str(t.get('side') or 'buy').lower()
    if side not in ('buy', 'sell'):
        reasons.append('INVALID_SIDE')
    if t.get('asset_class') != 'us_equity':
        reasons.append('UNSUPPORTED_ASSET')
    if normalize_us_symbol(str(t.get('symbol', ''))) is None:
        reasons.append('INVALID_SYMBOL')
    if not str(t.get('event_id','')).strip() or not str(t.get('primary_source_url','')).startswith('https://'):
        reasons.append('MISSING_PRIMARY_EVIDENCE')
    try:
        event_time=parse_time(t['event_verified_at_utc'])
        quote_time=parse_time(t['price_observed_at_utc'])
        if not (now-timedelta(days=5)<=event_time<=quote_time<=now+timedelta(seconds=10)):
            reasons.append('EVENT_TIME_ORDER_OR_STALENESS')
        if now-quote_time>timedelta(seconds=60):
            reasons.append('STALE_PRICE')
        entry=amount(t['entry']);stop=amount(t['stop']);target=amount(t['target'])
        qty=t['quantity']
        if type(qty)!=int or qty<1 or qty>10000:
            reasons.append('INVALID_INTEGER_QUANTITY')
        elif side == 'sell':
            min_rr = Decimal(str(_min_reward_risk()))
            if not (
                stop > entry > 0
                and entry > target
                and entry - target >= min_rr * (stop - entry)
            ):
                reasons.append('INVALID_BRACKET_OR_REWARD')
            else:
                risk_cap, notional_cap = _trade_caps(fx, dashboard_root=dashboard_root)
                notional = qty * entry
                risk = qty * (stop - entry)
                if risk > risk_cap or notional > notional_cap:
                    reasons.append('CAPITAL_OR_ONE_PERCENT_RISK_EXCEEDED')
        elif not (
            entry > stop > 0
            and target > entry
            and target - entry >= Decimal(str(_min_reward_risk())) * (entry - stop)
        ):
            reasons.append('INVALID_BRACKET_OR_REWARD')
        elif side == 'buy':
            risk_cap, notional_cap = _trade_caps(fx, dashboard_root=dashboard_root)
            notional=qty*entry
            risk=qty*(entry-stop)
            if risk>risk_cap or notional>notional_cap:
                reasons.append('CAPITAL_OR_ONE_PERCENT_RISK_EXCEEDED')
    except (KeyError,ValueError,TypeError):
        reasons.append('INVALID_NUMERIC_OR_TIME_FIELD')
    return reasons

def account_gate(account,positions,orders,t,fx):
    reasons=[]
    if account.get('status')!='ACTIVE' or account.get('currency')!='USD' or account.get('trading_blocked'):
        reasons.append('ACCOUNT_UNAVAILABLE')
    if orders:
        reasons.append('EXISTING_OPEN_ORDERS')
    if len(positions)>=3:
        reasons.append('MAX_POSITIONS')
    if any(x.get('symbol')==t['symbol'] for x in positions):
        reasons.append('DUPLICATE_SYMBOL_POSITION')
    exposure=sum((abs(amount(x.get('market_value',0))) for x in positions),Decimal(0))
    requested=amount(t['entry'])*t['quantity']
    _risk_cap, notional_cap = _trade_caps(fx)
    if exposure+requested>notional_cap:
        reasons.append('PORTFOLIO_CAPITAL_LIMIT')
    side = str(t.get('side') or 'buy').lower()
    if side == 'sell':
        if account.get('shorting_enabled') is not True:
            reasons.append('SHORTING_DISABLED')
    elif amount(account.get('cash',0))<requested or amount(account.get('equity',0))<requested:
        reasons.append('CASH_ONLY_NO_MARGIN')
    return reasons

def order_body(t, fp):
    return {'symbol':t['symbol'],'qty':str(t['quantity']), 'side':str(t.get('side') or 'buy'),
            'type':'limit','limit_price':str(t['entry']),'time_in_force':'day',
            'order_class':'bracket','take_profit':{'limit_price':str(t['target'])},
            'stop_loss':{'stop_price':str(t['stop'])}, 'client_order_id':'nf-'+fp}

def send_paper(body,env,opener=urlopen):
    req=Request(PAPER_URL+'/v2/orders',data=json.dumps(body).encode(),method='POST',
                headers={'APCA-API-KEY-ID':env['ALPACA_API_KEY'],
                         'APCA-API-SECRET-KEY':env['ALPACA_SECRET_KEY'],
                         'Content-Type':'application/json'})
    with opener(req,timeout=15) as response:
        return json.load(response)

def process(t,env,confirm=None,opener=urlopen,now=None,log=LOG):
    fx=validate_env(env)
    reasons=ticket_gate(t,fx,now=now)
    fp=fingerprint(t)
    if reasons:
        return {'status':'BLOCKED','reasons':reasons,'fingerprint':fp,'orders_sent':0}
    if env.get('PAPER_EXECUTION_ENABLED','false').lower()!='true':
        return {'status':'PREVIEW_ONLY','reason':'PAPER_EXECUTION_ENABLED_NOT_TRUE','fingerprint':fp,
                'order_preview':order_body(t,fp),'levels_source':OPERATOR_LEVELS_SOURCE,'orders_sent':0}
    if confirm!=fp:
        return {'status':'AWAITING_ORDER_SPECIFIC_APPROVAL','fingerprint':fp,
                'order_preview':order_body(t,fp),'levels_source':OPERATOR_LEVELS_SOURCE,'orders_sent':0}
    # Fetch and recheck live Paper account directly before submission.
    try:
        a=get_json('/v2/account',env,opener)
        p=get_json('/v2/positions',env,opener)
        o=get_json('/v2/orders?status=open&limit=500',env,opener)
        reasons=account_gate(a,p,o,t,fx)
        if reasons:
            return {'status':'BLOCKED','reasons':reasons,'fingerprint':fp,'orders_sent':0}
        if log.exists() and any(fp==json.loads(line).get('fingerprint') for line in log.read_text().splitlines() if line.strip()):
            return {'status':'BLOCKED','reasons':['ORDER_ALREADY_SUBMITTED'],'orders_sent':0}
        log.parent.mkdir(parents=True,exist_ok=True)
        response=send_paper(order_body(t,fp),env,opener)
        record={'fingerprint':fp,'at':datetime.now(timezone.utc).isoformat(),
                'broker_id':response.get('id'),'client_order_id':'nf-'+fp,'status':response.get('status'),
                'levels_source':OPERATOR_LEVELS_SOURCE}
        with log.open('a') as handle:handle.write(json.dumps(record)+'\n')
        return {'status':'PAPER_SUBMITTED','broker_id':response.get('id'),'fingerprint':fp,
                'orders_sent':1,'broker_status':response.get('status'),'levels_source':OPERATOR_LEVELS_SOURCE}
    except Exception as exc:
        # A timed out POST may have been accepted. Never automatically retry it.
        return {'status':'UNKNOWN_BROKER_STATE_DO_NOT_RETRY','error_type':type(exc).__name__,
                'client_order_id':'nf-'+fp,'orders_sent':'UNKNOWN'}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--ticket',required=True)
    parser.add_argument('--confirm-fingerprint',default=None)
    args=parser.parse_args()
    if os.environ.get('LIVE_TRADING_ENABLED','false').lower()!='false':
        print(json.dumps({'status':'BLOCKED_LIVE_FLAG','orders_sent':0}));return 2
    try:
        t=json.loads(Path(args.ticket).read_text())
        result=process(t,os.environ,args.confirm_fingerprint)
    except Exception as exc:
        result={'status':'BLOCKED','error_type':type(exc).__name__,'orders_sent':0}
    print(json.dumps(result,ensure_ascii=False))
    return 0 if result['status'] in ('PREVIEW_ONLY','AWAITING_ORDER_SPECIFIC_APPROVAL','PAPER_SUBMITTED') else 2

if __name__=='__main__':sys.exit(main())
