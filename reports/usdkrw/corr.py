import yfinance as yf, pandas as pd, numpy as np
t = {"USDKRW":"KRW=X","DXY":"DX-Y.NYB","USDJPY":"JPY=X","USDCNY":"CNY=X","KOSPI":"^KS11","US10Y":"^TNX","SPX":"^GSPC","VIX":"^VIX","WTI":"CL=F"}
px = pd.DataFrame({k: yf.Ticker(v).history(period="1y")["Close"] for k,v in t.items()})
px.index = px.index.tz_localize(None).normalize()
px = px.groupby(level=0).last().ffill().dropna()
px = px[px.index.dayofweek < 5]
r = px.pct_change().dropna(); r["US10Y"] = px["US10Y"].diff().dropna()
for w in (60, 20):
    rr = r.tail(w); print(f"corr {w}d", rr.corr()["USDKRW"].round(2).to_dict())
rr = r.tail(60)
for k in ("DXY","USDJPY","USDCNY","KOSPI"): print("beta", k, round(np.cov(rr["USDKRW"], rr[k])[0,1]/rr[k].var(), 2))
last = px.tail(1).T.iloc[:,0].round(2).to_dict(); print("last", px.index[-1].date(), last)
for k in px: print(k, "1m %", round((px[k].iloc[-1]/px[k].iloc[-22]-1)*100,2), "3m %", round((px[k].iloc[-1]/px[k].iloc[-64]-1)*100,2))
lag = r.copy(); 
for k in [c for c in r if c!="USDKRW"]: lag[k] = r[k].shift(1)
print("lag1 corr 60d", lag.tail(60).corr()["USDKRW"].round(2).to_dict())
w = px.resample("W-FRI").last().pct_change().dropna().tail(26); print("weekly corr 26w", w.corr()["USDKRW"].round(2).to_dict())
