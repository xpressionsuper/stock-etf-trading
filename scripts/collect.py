"""주간 자동 분석용 자료 수집과 온도계 계산.

python scripts/collect.py XAUUSD 2027-01-02   → reports/gold/sent0102/ 에 원자료 + thermo.json
python scripts/collect.py --test              → 자체 점검(인터넷 불필요)
"""
import csv, datetime as dt, html, json, os, re, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports/html/_design"))
import metrics as M

SV = ROOT / "state/surveys"
ASSETS = {"XAUUSD": dict(dir="gold", ticker="GC", px="GC=F", yf=["^GVZ", "DX-Y.NYB", "^TNX", "SPY"]),
          "USDKRW": dict(dir="usdkrw", ticker="USDKRW", px="KRW=X", yf=["DX-Y.NYB", "JPY=X", "CNY=X", "^KS11"]),
          "SPX": dict(dir="spx", ticker="SPX", px="^GSPC", yf=["^IXIC", "^VIX", "^TNX", "RSP", "SPY"])}
D = dt.date.fromisoformat
ago = lambda d, n: (D(d) - dt.timedelta(days=n)).isoformat()


def folder(asset, date):
    return ROOT / "reports" / ASSETS[asset]["dir"] / f"sent{date[5:7]}{date[8:]}" if date < "2027" else \
        ROOT / "reports" / ASSETS[asset]["dir"] / f"sent{date.replace('-', '')}"


def read(p):
    return json.load(open(p, encoding="utf-8"))


# ---------- 한국은행 ECOS ----------
def ecos(name, stat, item, cycle, start, end):
    """state/surveys/<name>.csv에 쌓아 두고 새 구간만 받는다. 열쇠가 없으면 공개 시험용 열쇠(한 번에 10줄)를 쓴다."""
    path, key = SV / f"{name}.csv", os.environ.get("ECOS_API_KEY") or "sample"
    have = {r["date"]: r["value"] for r in csv.DictReader(open(path, encoding="utf-8"))} if path.exists() else {}
    s = D(max(ago(max(have), 20), start) if have and cycle == "D" else start)
    step, spans = 14 if cycle == "D" else 270, []
    while s <= D(end):
        e = min(s + dt.timedelta(days=step - 1), D(end)); spans.append((s, e)); s = e + dt.timedelta(days=1)
    f = "%Y%m%d" if cycle == "D" else "%Y%m"

    def one(se):
        r = json.loads(M.get(f"https://ecos.bok.or.kr/api/StatisticSearch/{key}/json/kr/1/10/{stat}/{cycle}/{se[0]:{f}}/{se[1]:{f}}/{item}"))
        if "StatisticSearch" not in r:
            assert r.get("RESULT", {}).get("CODE") == "INFO-200", r  # INFO-200 = 해당 구간 자료 없음(연휴)
            return []
        assert r["StatisticSearch"]["list_total_count"] <= 10, "구간이 10줄을 넘어 잘렸다"
        return r["StatisticSearch"]["row"]
    with ThreadPoolExecutor(6) as ex:
        for rows in ex.map(one, spans):
            for r in rows:
                t = r["TIME"]; have["-".join(x for x in (t[:4], t[4:6], t[6:]) if x)] = r["DATA_VALUE"]
    with open(path, "w", encoding="utf-8", newline="") as fp:
        w = csv.writer(fp, lineterminator="\n"); w.writerow(["date", "value"]); w.writerows(sorted(have.items()))
    return [[k, float(v)] for k, v in sorted(have.items())]


def tff(market, who):
    """CFTC 금융선물 보고서. who: lev_money(헤지펀드 등) | asset_mgr(연기금·운용사)"""
    q = {"$where": f"market_and_exchange_names='{market}'", "$order": "report_date_as_yyyy_mm_dd DESC", "$limit": 158,
         "$select": f"report_date_as_yyyy_mm_dd,{who}_positions_long,{who}_positions_short,open_interest_all"}
    rows = json.loads(M.get("https://publicreporting.cftc.gov/resource/gpe5-46if.json?" + urllib.parse.urlencode(q)))
    return [dict(date=r["report_date_as_yyyy_mm_dd"][:10], ml=int(r[f"{who}_positions_long"]), ms=int(r[f"{who}_positions_short"]),
                 oi=int(r["open_interest_all"])) for r in reversed(rows)]


# ---------- S&P 500 ----------
def aaii_rows(page, today):
    """AAII 결과 페이지의 표(월 일만 적힘, 최신이 위)에 연도를 붙인다."""
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page))); out, prev = [], D(today) + dt.timedelta(days=1)
    for m, d, *v in re.findall(r"([A-Z][a-z]{2}) (\d{1,2}) (\d+\.\d)% (\d+\.\d)% (\d+\.\d)%", t):
        x = dt.datetime.strptime(f"{m} {d} {prev.year}", "%b %d %Y").date()
        if x > prev: x = x.replace(year=x.year - 1)
        prev = x; assert 99 <= sum(map(float, v)) <= 101, (x, v); out.append([x.isoformat(), *v])
    return out


def aaii(date):
    """새 주만 state/surveys/aaii.csv에 더한다(날짜는 AAII 웹페이지의 수요일 기준)."""
    ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
    with urllib.request.urlopen(urllib.request.Request("https://www.aaii.com/sentimentsurvey/sent_results", headers={"User-Agent": ua}), timeout=25) as r:
        new = aaii_rows(r.read().decode("utf-8", "replace"), date)
    assert len(new) >= 4, "AAII 표를 읽지 못했다"
    path = SV / "aaii.csv"; have = {r[0]: r for r in list(csv.reader(open(path, encoding="utf-8")))[1:]}
    assert min(n[0] for n in new) <= ago(max(have), -8), "AAII 기록에 빈 주가 생긴다"
    have.update({n[0]: n for n in new if n[0] <= date and not any(abs((D(n[0]) - D(h)).days) <= 3 for h in have)})
    with open(path, "w", encoding="utf-8", newline="") as fp:
        w = csv.writer(fp, lineterminator="\n"); w.writerow(["date", "bull", "neutral", "bear"]); w.writerows(have[k] for k in sorted(have))


def spx_series(cot, hy, date):
    k = [r for r in csv.DictReader(open(SV / "aaii.csv", encoding="utf-8")) if r["date"] <= date][-156:]
    return [("AAII 개인 설문", [[r["date"], round(float(r["bull"]) - float(r["bear"]), 1)] for r in k]),
            # 만기 때 미결제약정이 크게 줄어 숫자가 튀므로 미결제약정 대신 롱+숏으로 나눈다
            ("CFTC 기관 운용사 선물", [[c["date"], 100 * (c["ml"] - c["ms"]) / (c["ml"] + c["ms"])] for c in cot]),
            ("회사채 가산금리(뒤집음)", [[d, -v] for d, v in hy])]


# ---------- 온도계: 자산마다 고정한 재료 3개 ----------
def last(series, date):
    c = [x for x in series if x[0] <= date]
    return c[-1] if c else None


def part(name, series, date):
    """series=[[날짜, 값]](클수록 강세·환율 상승). 비교 기간은 고정하고 date와 그 일주일 전 위치를 낸다."""
    h = [v for _, v in series]; a, b = last(series, date), last(series, ago(date, 7))
    return dict(name=name, asof=a[0], value=round(a[1], 2), pos=M.rank(a[1], h), prev=M.rank(b[1], h) if b else None, n=len(h))


def gold_series(cot, date):
    k = [r for r in csv.DictReader(open(SV / "kitco_gold.csv", encoding="utf-8")) if r["date"] <= date][-52:]
    net = lambda r, w: int(r[w + "_bull"]) - int(r[w + "_bear"])
    return [("Kitco 개인 설문", [[r["date"], net(r, "retail")] for r in k if int(r["retail_n"]) >= 100]),
            ("Kitco 월가 설문", [[r["date"], net(r, "pro")] for r in k]),
            ("CFTC 투기 자금", [[c["date"], M.cot_net(c)] for c in cot])]


def month_end(m):
    y, n = int(m[:4]), int(m[5:7]); return (dt.date(y + n // 12, n % 12 + 1, 1) - dt.timedelta(days=1)).isoformat()


def krw_series(cot, foreign, deposit, prices):
    px = [[r["date"], r["close"]] for r in prices]
    roll = [[foreign[i][0], -sum(v for _, v in foreign[i - 19:i + 1])] for i in range(19, len(foreign))]  # 팔수록 환율 상승 쪽
    usd = [[m, v * 1e9 / last(px, month_end(m))[1] / 1e8] for m, v in deposit if last(px, month_end(m))]    # 십억원 → 억달러
    chg = [[usd[i][0], usd[i][1] - usd[i - 1][1]] for i in range(1, len(usd))][-36:]
    return [("외국인 코스피 순매수(20거래일 합, 뒤집음)", roll), ("은행 외화예금 증감(월)", chg),
            ("달러지수 선물 투기 자금", [[c["date"], M.cot_net(c)] for c in cot])]


def series(asset, date):
    f = folder(asset, date)
    if asset == "XAUUSD":
        return gold_series(read(f / "cot.json"), date)
    if asset == "SPX":
        return spx_series(read(f / "cot.json"), read(f / "hy.json"), date)
    return krw_series(read(f / "cot.json"), read(f / "foreign.json"), read(f / "deposit.json"), read(f / "raw_prices.json"))


def thermo(asset, date):
    s = series(asset, date); parts = [part(n, x, date) for n, x in s]
    mean = lambda ps, k: round(sum(p[k] for p in ps) / len(ps)) if all(p[k] is not None for p in ps) else None
    fridays = [d for d in (ago(date, i) for i in range(98, -1, -1)) if D(d).weekday() == 4]
    if asset == "XAUUSD":
        fridays = [d for d, _ in s[0][1] if d >= ago(date, 98)]
    weekly = []
    for d in fridays:
        ps = [part(n, x, d) for n, x in s if last(x, d)]
        if len(ps) == len(s): weekly.append([d, mean(ps, "pos")])
    return dict(asset=asset, date=date, pos=mean(parts, "pos"), prev=mean(parts, "prev"), parts=parts, weekly=weekly)


def fx_open(rows):
    """Yahoo 환율 자료는 시가가 종가와 같게 적힌 날이 많다. 환율은 이어서 거래되므로 시가를 전날 종가로 바꾼다."""
    out = [dict(rows[0])]
    for p, r in zip(rows, rows[1:]):
        o = p["close"]; out.append(dict(r, open=o, high=max(o, r["high"], r["close"]), low=min(o, r["low"], r["close"])))
    return out


def collect(asset, date):
    import yfinance as yf
    a, out = ASSETS[asset], folder(asset, date); out.mkdir(parents=True, exist_ok=True)
    W = lambda n, o: json.dump(o, open(out / n, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    def bars(t):
        h = yf.Ticker(t).history(period="5y", auto_adjust=False).dropna(subset=["Close"])
        assert len(h) > 200, f"{t}: {len(h)}일치뿐"
        return [dict(date=str(i.date()), **{k.lower(): round(float(r[k]), 4) for k in ("Open", "High", "Low", "Close", "Volume")})
                for i, r in h.iterrows() if str(i.date()) < date]  # 덜 끝난 오늘 봉은 뺀다
    px = bars(a["px"]); px = fx_open(px) if asset == "USDKRW" else px; W("raw_prices.json", px)
    drv = {t: [[r["date"], r["close"]] for r in bars(t) if r["date"] >= ago(date, 400)] for t in a["yf"]}
    if asset == "XAUUSD":
        W("cot.json", M.cot("GOLD - COMMODITY EXCHANGE%")); drv["DFII10"] = M.fred("DFII10", ago(date, 400))
    elif asset == "SPX":
        es = "E-MINI S&P 500 - CHICAGO MERCANTILE EXCHANGE"
        aaii(date); W("cot.json", tff(es, "asset_mgr")); W("cot_hedge.json", tff(es, "lev_money"))
        W("hy.json", M.fred("BAMLH0A0HYM2", ago(date, 1095))); drv["DFII10"] = M.fred("DFII10", ago(date, 400))
        ixic = dict(drv["^IXIC"]); drv["IXIC/SPX"] = [[r["date"], round(ixic[r["date"]] / r["close"], 4)] for r in px if r["date"] in ixic]
        spy = dict(drv["SPY"]); drv["RSP/SPY"] = [[d, round(v / spy[d], 4)] for d, v in drv["RSP"] if d in spy]
    else:
        W("cot.json", tff("USD INDEX - ICE FUTURES U.S.", "lev_money"))
        W("foreign.json", ecos("krx_foreign", "802Y001", "0030000", "D", ago(date, 1095), date))
        W("deposit.json", ecos("fx_deposit", "104Y013", "BCB2", "M", ago(date, 1300), date))
        kr = ecos("kr_3y", "817Y002", "010200000", "D", ago(date, 400), date); us = M.fred("DGS3", ago(date, 400))
        drv["US3Y-KR3Y"] = [[d, round(v - last(kr, d)[1], 3)] for d, v in us if last(kr, d)]
    W("drivers_full.json", drv); W("thermo.json", thermo(asset, date))
    print(json.dumps(read(out / "thermo.json"), ensure_ascii=False)); print("가격", px[-1]["date"], px[-1]["close"], "→", out.relative_to(ROOT))


def test():
    s = [[f"2026-{m:02d}-{d:02d}", i] for i, (m, d) in enumerate((m, d) for m in (1, 2) for d in range(1, 29))]
    p = part("x", s, "2026-02-28"); assert p["pos"] == 99 and p["prev"] == 87 and p["asof"] == "2026-02-28", p
    assert month_end("2026-12") == "2026-12-31" and month_end("2027-02") == "2027-02-28"
    f = [[(D("2026-01-01") + dt.timedelta(days=i)).isoformat(), 10] for i in range(25)]
    k = krw_series([dict(date="2026-01-06", ml=3, ms=1, oi=10)], f, [["2026-01", 100], ["2026-02", 200]], [dict(date="2026-01-01", close=1000)])
    assert k[0][1][0][1] == -200 and k[1][1] == [["2026-02", 1.0]] and k[2][1][0][1] == 20, k
    b = fx_open([dict(open=5, high=6, low=4, close=5), dict(open=8, high=9, low=7, close=8)])
    assert b[1] == dict(open=5, high=9, low=5, close=8), b
    a = aaii_rows("<td>Jan 6</td><td>40.0%</td><td>20.0%</td><td>40.0%</td> Dec 30 41.5% 25.4% 33.1%", "2027-01-09")
    assert a == [["2027-01-06", "40.0", "20.0", "40.0"], ["2026-12-30", "41.5", "25.4", "33.1"]], a
    t = [part(n, x, "2026-12-23")["pos"] for n, x in gold_series(read(ROOT / "reports/gold/sent1223/cot.json"), "2026-12-23")]
    assert t == [12, 30, 49], t   # 12/23 리포트와 같은 값이 나와야 한다
    print("ok")


if __name__ == "__main__":
    test() if sys.argv[1:] == ["--test"] else collect(sys.argv[1], sys.argv[2])
