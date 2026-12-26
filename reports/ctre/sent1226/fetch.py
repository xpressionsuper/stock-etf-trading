"""CTRE 원자료 수집: py fetch.py  → raw.json, prices.json, peers.json"""
import json, os, yfinance as yf, pandas as pd
H=os.path.dirname(os.path.abspath(__file__)); t=yf.Ticker("CTRE"); R={}
def df(x):
    if isinstance(x,(pd.DataFrame,pd.Series)): return json.loads(x.reset_index().to_json(orient="records",date_format="iso")) if isinstance(x,pd.DataFrame) and isinstance(x.index,pd.DatetimeIndex) else json.loads(x.to_json(orient="split",date_format="iso"))
    return x
for k in "info analyst_price_targets recommendations earnings_estimate revenue_estimate eps_trend eps_revisions growth_estimates earnings_history earnings_dates calendar upgrades_downgrades institutional_holders major_holders insider_transactions insider_purchases income_stmt quarterly_income_stmt balance_sheet quarterly_balance_sheet cashflow quarterly_cashflow dividends news".split():
    try: R[k]=df(getattr(t,k))
    except Exception as e: R[k]="ERR "+repr(e)[:150]
json.dump(R,open(H+"/raw.json","w",encoding="utf-8"),ensure_ascii=False,default=str,indent=0)
h=t.history(period="4y",auto_adjust=False)
json.dump([dict(date=str(i.date()),open=round(r.Open,2),high=round(r.High,2),low=round(r.Low,2),close=round(r.Close,2),volume=int(r.Volume)) for i,r in h.iterrows() if r.Close==r.Close],open(H+"/prices.json","w"))
c=yf.download("CTRE XLRE VNQ OHI SBRA NHI LTC WELL VTR SPY ^TNX ENSG PACS HYG IWM".split(),period="4y",auto_adjust=False,progress=False)["Close"]
json.dump({k:[[str(i.date()),round(float(v),3)] for i,v in c[k].dropna().items()] for k in c},open(H+"/peers.json","w"))
pi={}
for p in "CTRE OHI SBRA NHI LTC WELL VTR".split():
    i=yf.Ticker(p).info; pi[p]={k:i.get(k) for k in "currentPrice marketCap enterpriseValue enterpriseToEbitda trailingPE forwardPE priceToBook dividendYield totalDebt totalCash ebitda totalRevenue sharesOutstanding revenueGrowth shortPercentOfFloat shortRatio".split()}
json.dump(pi,open(H+"/peer_info.json","w"),indent=1)
op={}
for e in t.options[:6]:
    o=t.option_chain(e); op[e]={s:json.loads(getattr(o,s)[["strike","lastPrice","bid","ask","volume","openInterest","impliedVolatility","lastTradeDate"]].to_json(orient="records",date_format="iso")) for s in("calls","puts")}
json.dump(op,open(H+"/options.json","w"))
