"""리포트 수치 계산: '평소 대비 위치', CFTC 과거 자료, 캔들 패턴 전수 검색.

py metrics.py                                  자체 점검
py metrics.py cot "GOLD - COMMODITY EXCHANGE%" cot.json     최근 3년(158건) 투기 자금
py metrics.py fred DFII10 2025-12-01 out.json               FRED 일별 자료(키 불필요)
"""
import csv, json, os, statistics as st, sys, urllib.parse, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
HISTORY = os.path.join(ROOT, "state", "sentiment_history.csv")
MIN_N = 30          # 그때그때 모은 글·코멘트는 이보다 적으면 비율을 내지 않는다
MIN_HISTORY = 26    # 과거 기록이 이보다 짧으면 '평소 대비' 위치를 내지 않는다


def rank(x, hist):
    """hist 안에서 x의 위치(0=가장 약세, 100=가장 강세). 같은 값은 절반만 센다. 기록이 짧으면 None."""
    if len(hist) < MIN_HISTORY:
        return None
    return round(100 * (sum(h < x for h in hist) + 0.5 * sum(h == x for h in hist)) / len(hist))


def word(p):
    if p is None:
        return "비교 기준 없음"
    return ("평소보다 뚜렷한 약세" if p < 20 else "평소보다 약세 쪽" if p < 40 else "평소 수준" if p <= 60
            else "평소보다 강세 쪽" if p <= 80 else "평소보다 뚜렷한 강세")


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8.0"}), timeout=20) as r:
        return r.read().decode("utf-8")


def cot(market, limit=158):
    q = {"$where": f"market_and_exchange_names like '{market}'", "$order": "report_date_as_yyyy_mm_dd DESC", "$limit": limit,
         "$select": "report_date_as_yyyy_mm_dd,m_money_positions_long_all,m_money_positions_short_all,open_interest_all"}
    rows = json.loads(get("https://publicreporting.cftc.gov/resource/72hh-3qpy.json?" + urllib.parse.urlencode(q)))
    return [dict(date=r["report_date_as_yyyy_mm_dd"][:10], ml=int(r["m_money_positions_long_all"]),
                 ms=int(r["m_money_positions_short_all"]), oi=int(r["open_interest_all"])) for r in reversed(rows)]


def cot_net(c):
    return 100 * (c["ml"] - c["ms"]) / c["oi"]


def fred(sid, start):
    rows = list(csv.reader(get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={start}").splitlines()))[1:]
    return [[d, float(v)] for d, v in rows if v not in ("", ".")]


# ---------- 캔들 패턴: 조건을 코드로 고정하고 해당하는 날을 전부 찾는다 ----------
# 조건은 notes/chart_bulkkotgi_notes.md를 숫자로 옮긴 것(교재에 숫자가 없는 부분은 여기서 정했다)
PATTERNS = {
    "hammer": ("해머형", "하락 뒤 20일선 아래에서 나온 긴 아래꼬리를 '하락이 멈추는 신호'로 해석합니다."),
    "invhammer": ("역망치형", "하락 뒤 저점 부근의 긴 위꼬리를 '위로 한 번 찔러 본 자리'로 해석합니다."),
    "bullengulf": ("상승장악형", "전날 음봉 몸통을 덮은 양봉을 상승 신호로 보고, 다음 날 종가가 유지되는지를 봅니다."),
    "bearengulf": ("하락장악형", "고가권에서는 하락 반전, 횡보·바닥권에서는 추가 하락 신호로 해석합니다."),
    "longbull": ("대량거래 장대양봉", "대량 거래가 실린 큰 양봉의 시가·종가를 '기준선'으로 삼아 이후 흐름을 봅니다."),
    "cross": ("5·20 골든크로스 (520 기법)", "5일선이 20일선을 뚫는 자리를 단기 추세가 바뀌는 시점으로 보고, 20일선 기울기와 거래량을 함께 봅니다."),
}


def find(rows):
    """{패턴: [인덱스, ...]}"""
    C = [r["close"] for r in rows]; hit = {k: [] for k in PATTERNS}
    ma = lambda n, j: sum(C[j - n + 1:j + 1]) / n
    for i in range(21, len(rows)):
        r, p = rows[i], rows[i - 1]; o, h, l, c = r["open"], r["high"], r["low"], r["close"]
        body, up, dn = abs(c - o), h - max(o, c), min(o, c) - l
        rng20 = st.mean(x["high"] - x["low"] for x in rows[i - 20:i]); vol20 = st.mean(x["volume"] for x in rows[i - 20:i])
        big, below = h - l >= 0.8 * rng20, l < ma(20, i)
        if big and below and dn >= 2 * body and up <= dn / 3: hit["hammer"].append(i)
        if big and below and up >= 2 * body and dn <= up / 3: hit["invhammer"].append(i)
        if p["close"] < p["open"] and c > o and o <= p["close"] and c >= p["open"]: hit["bullengulf"].append(i)
        if p["close"] > p["open"] and c < o and o >= p["close"] and c <= p["open"]: hit["bearengulf"].append(i)
        if c > o and body >= 1.2 * rng20 and vol20 and r["volume"] > vol20: hit["longbull"].append(i)
        if ma(5, i - 1) <= ma(20, i - 1) and ma(5, i) > ma(20, i): hit["cross"].append(i)
    return hit


def after(rows, idx, days=10):
    """패턴 뒤 days거래일 성적과, 같은 기간 아무 날이나 골랐을 때의 성적."""
    f = lambda i: rows[i + days]["close"] / rows[i]["close"] - 1
    a = [f(i) for i in idx if i + days < len(rows)]; b = [f(i) for i in range(21, len(rows) - days)]
    s = lambda x: dict(n=len(x), up=round(100 * sum(v > 0 for v in x) / len(x)), med=round(100 * st.median(x), 1)) if x else dict(n=0)
    return s(a), s(b)


def save_history(date, asset, rows):
    """층별 수치를 state/sentiment_history.csv에 쌓는다. 같은 날짜·자산은 새 값으로 바꾼다."""
    cols = ["date", "asset", "layer", "bull", "neutral", "bear", "n", "pos"]
    old = list(csv.DictReader(open(HISTORY, encoding="utf-8"))) if os.path.exists(HISTORY) else []
    keep = [r for r in old if (r["date"], r["asset"]) != (date, asset)]
    new = [{"date": date, "asset": asset, **{k: "" if r.get(k) is None else r[k] for k in cols[2:]}} for r in rows]
    with open(HISTORY, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n"); w.writeheader()
        w.writerows(sorted(keep + new, key=lambda r: (r["asset"], r["date"])))


def demo():
    assert rank(5, list(range(10))) is None                      # 기록이 짧으면 위치를 내지 않는다
    assert rank(99, list(range(50))) == 100 and rank(-1, list(range(50))) == 0
    assert rank(1, [1] * 30) == 50
    flat = [dict(open=100, high=101, low=99, close=100, volume=10) for _ in range(30)]
    r = flat + [dict(open=99, high=99.6, low=94, close=99.5, volume=10)]
    assert find(r)["hammer"] == [30] and not find(flat)["hammer"]
    r = flat + [dict(open=99, high=101, low=99, close=100.5, volume=10), dict(open=101, high=101, low=97, close=98, volume=10)]
    assert find(r)["bearengulf"] == [31]
    a, b = after([dict(close=100 + i) for i in range(60)], [30, 55]); assert a == dict(n=1, up=100, med=7.7) and b["up"] == 100
    print("ok")


if __name__ == "__main__":
    A = sys.argv[1:]
    if not A: demo()
    else: json.dump(cot(A[1]) if A[0] == "cot" else fred(A[1], A[2]), open(A[-1], "w"))
