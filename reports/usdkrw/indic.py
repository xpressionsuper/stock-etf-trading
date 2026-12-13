import json, math, datetime, sys
d = json.load(open(sys.argv[1]))
d = [x for x in d if datetime.date.fromisoformat(x["date"]).weekday() < 5]
json.dump(d, open(sys.argv[1], "w"))
c = [x["close"] for x in d]; h=[x["high"] for x in d]; l=[x["low"] for x in d]; n=len(c)
sma=lambda k,i=n-1: sum(c[i-k+1:i+1])/k
print("last", d[-1]["date"], round(c[-1],2))
for k in (5,20,60,120,200): print(f"SMA{k}", round(sma(k),2), "5d ago", round(sma(k,n-6),2))
def ema(s,k):
    a=2/(k+1); e=[s[0]]
    for v in s[1:]: e.append(a*v+(1-a)*e[-1])
    return e
m=[a-b for a,b in zip(ema(c,12),ema(c,26))]; sg=ema(m,9)
print("MACD", [round(m[i],2) for i in range(-5,0)], "sig", [round(sg[i],2) for i in range(-5,0)])
g=[max(c[i]-c[i-1],0) for i in range(1,n)]; lo_=[max(c[i-1]-c[i],0) for i in range(1,n)]
ag=sum(g[:14])/14; al=sum(lo_[:14])/14
for i in range(14,len(g)): ag=(ag*13+g[i])/14; al=(al*13+lo_[i])/14
print("RSI14", round(100-100/(1+ag/al),1))
s20=sma(20); sd=(sum((x-s20)**2 for x in c[-20:])/20)**.5
print("BB", round(s20-2*sd,2), round(s20+2*sd,2))
tr=[max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1])) for i in range(1,n)]
print("ATR14", round(sum(tr[-14:])/14,2))
r=[math.log(c[i]/c[i-1]) for i in range(1,n)]
vol=lambda k: (sum((x-sum(r[-k:])/k)**2 for x in r[-k:])/(k-1))**.5*math.sqrt(252)*100
print("RV20", round(vol(20),1), "RV60", round(vol(60),1), "RV252", round(vol(252),1))
# rolling RV20 percentile over 1y
rv=[]
for j in range(len(r)-252, len(r)):
    w=r[j-19:j+1]; mu=sum(w)/20; rv.append((sum((x-mu)**2 for x in w)/19)**.5*math.sqrt(252)*100)
print("RV20 pct rank 1y", round(sum(v<=rv[-1] for v in rv)/len(rv)*100))
y=d[-252:]; hi=max(y,key=lambda x:x["high"]); lw=min(y,key=lambda x:x["low"])
print("52w hi", hi["date"], round(hi["high"],2), "lo", lw["date"], round(lw["low"],2))
for k,lab in ((5,"1w"),(21,"1m"),(63,"3m"),(126,"6m"),(252,"1y")): print(lab, round((c[-1]/c[-1-k]-1)*100,2))
# weekly closes (Fri or last day of week)
wk={}
for x in d: wk[datetime.date.fromisoformat(x["date"]).isocalendar()[:2]]=x
wl=list(wk.values())
print("weekly", [(x["date"], round(x["close"],1)) for x in wl[-10:]])
wc=[x["close"] for x in wl]; print("10wMA", round(sum(wc[-10:])/10,1), "40wMA", round(sum(wc[-40:])/40,1))
# drawdown from peak (USD strength), up-move dd
pk=c[0]; mdd=0
for x in c[-504:]: pk=max(pk,x); mdd=min(mdd,x/pk-1)
print("maxDD 2y", round(mdd*100,1))
print("since 11/14:")
for x in d:
    if x["date"]>="2026-11-13": print(x["date"], round(x["open"],1), round(x["high"],1), round(x["low"],1), round(x["close"],1))
