"""리포트 수치 계산: '평소 대비 위치', CFTC 과거 자료.

py metrics.py                                  자체 점검
py metrics.py cot "GOLD - COMMODITY EXCHANGE%" cot.json     최근 3년(158건) 투기 자금
py metrics.py fred DFII10 2025-12-01 out.json               FRED 일별 자료(키 불필요)
"""
import csv, json, os, sys, urllib.parse, urllib.request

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
    print("ok")


if __name__ == "__main__":
    A = sys.argv[1:]
    if not A: demo()
    else: json.dump(cot(A[1]) if A[0] == "cot" else fred(A[1], A[2]), open(A[-1], "w"))
