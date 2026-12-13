import yfinance as yf, pandas as pd, numpy as np
t = {"GC":"GC=F","SI":"SI=F","SPX":"^GSPC","DXY":"DX-Y.NYB","US10Y":"^TNX","GVZ":"^GVZ","VIX":"^VIX","TIP":"TIP"}
px = pd.DataFrame({k: yf.Ticker(v).history(period="1y")["Close"] for k,v in t.items()})
px.index = px.index.tz_localize(None).normalize(); px = px.groupby(level=0).last().ffill().dropna()
r = px.pct_change().dropna(); r["US10Y"] = px["US10Y"].diff()
print("corr60", r.tail(60).corr()["GC"].round(2).to_dict())
g = px["GVZ"]; print("GVZ", round(g.iloc[-1],1), "pct rank 1y", round((g <= g.iloc[-1]).mean()*100), "1m ago", round(g.iloc[-22],1))
print("last", px.index[-1].date(), px.iloc[-1].round(2).to_dict())
for k in ("SPX","DXY","US10Y","VIX","SI"): print(k, "1w", round((px[k].iloc[-1]/px[k].iloc[-6]-1)*100,2))
c = px["GC"]; dd = (c/c.cummax()-1).min(); print("1y maxDD", round(dd*100,1))
for s in ("GCZ26.CMX","GCG27.CMX","GCJ27.CMX","GCM27.CMX","GCQ27.CMX","GCZ27.CMX"):
    try:
        h = yf.Ticker(s).history(period="5d")["Close"]; print(s, round(h.iloc[-1],1) if len(h) else "none")
    except Exception as e: print(s, "err")
