import yfinance as yf, json, sys
df = yf.Ticker("KRW=X").history(period="2y", interval="1d", auto_adjust=False)
df = df[df["Close"] > 0]
rows = [dict(date=i.strftime("%Y-%m-%d"), open=float(r.Open), high=float(r.High), low=float(r.Low), close=float(r.Close)) for i, r in df.iterrows()]
json.dump(rows, open(sys.argv[1], "w"))
print(len(rows), rows[-1])
