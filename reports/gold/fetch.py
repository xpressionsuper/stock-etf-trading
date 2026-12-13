import yfinance as yf, json, sys, datetime
df = yf.Ticker("GC=F").history(period="2y", interval="1d", auto_adjust=False)
rows = [dict(date=i.strftime("%Y-%m-%d"), open=float(r.Open), high=float(r.High), low=float(r.Low), close=float(r.Close), volume=int(r.Volume))
        for i, r in df.iterrows() if r.Close > 0 and i.weekday() < 5]
json.dump(rows, open(sys.argv[1], "w"))
print(len(rows), rows[-1])
