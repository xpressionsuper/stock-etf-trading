"""금 심리 리포트 데이터 만들기: py build.py → data.json, crowd.json, drivers.json, prices.json

숫자는 저장된 자료에서 계산하고, 여기에는 문장만 적는다.
"""
import csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
sys.path.insert(0, os.path.join(HERE, "../../html/_design"))
import metrics as M

J = lambda p: json.load(open(p, encoding="utf-8"))
LIVE = J("live.json")  # 작성 시점 시세·PCE·예측시장
P = [r for r in J("gc.json") if r["date"] < "2026-12-23"]  # 덜 끝난 봉은 뺀다
COT = J("cot.json"); F = J("drivers_full.json"); REAL = J("dfii10.json")
K = list(csv.DictReader(open("../../../state/surveys/kitco_gold.csv", encoding="utf-8")))[-52:]

net = lambda r, w: int(r[w + "_bull"]) - int(r[w + "_bear"])
RET = [r for r in K if int(r["retail_n"]) >= 100]
hr, hp, hc = [net(r, "retail") for r in RET], [net(r, "pro") for r in K], [M.cot_net(c) for c in COT]


def pos(r):
    c = [x for x in COT if x["date"] <= r["date"]][-1]
    return M.rank(net(r, "retail"), hr), M.rank(net(r, "pro"), hp), M.rank(M.cot_net(c), hc)


now, prev = K[-1], K[-2]
(r1, p1, c1), (r0, p0, c0) = pos(now), pos(prev)
T1, T0 = round((r1 + p1 + c1) / 3), round((r0 + p0 + c0) / 3)
low = min(((r["date"], round(sum(pos(r)) / 3)) for r in RET), key=lambda x: x[1])
C1 = COT[-1]; C_dec = next(c for c in COT if c["date"] == "2026-12-01")
share = lambda c: round(100 * c["ml"] / (c["ml"] + c["ms"]))
man = lambda v: f"{v / 10000:.1f}만"
year = lambda s: [x[1] for x in s if x[0] >= "2025-12-23"]
gvz, dxy, real, tnx = year(F["^GVZ"]), year(F["DX-Y.NYB"]), year(REAL), year(F["^TNX"])
close = {r["date"]: r["close"] for r in P}
pct = lambda a, b: 100 * (b / a - 1)

data = {
    "title": "금 심리 지도", "asset": "금 (XAU/USD)", "asset_id": "XAUUSD", "date": "2026-12-23",
    "asof": LIVE["asof"], "price": LIVE["price"], "headline": LIVE["headline"], "lede": LIVE["lede"],
    "thermo": {
        "prev_label": "12/11",
        "parts": [{"name": "Kitco 개인 설문", "pos": r1, "prev": r0}, {"name": "Kitco 월가 설문", "pos": p1, "prev": p0},
                  {"name": "CFTC 투기 자금", "pos": c1, "prev": c0}],
        "change": f"개인({r0}→{r1})과 월가({p0}→{p1})의 말이 크게 식었고, 선물 투기 자금({c0}→{c1})만 제자리를 지켰습니다. "
                  f"올해 가장 낮았던 때는 11월 20일 투매 주간의 {low[1]}입니다.",
        "long": "은행 8곳의 2027년 전망이 모두 지금 가격보다 높습니다(연평균 4,100~4,600달러, 연말 4,500~5,000달러). 다만 최근 두 달 동안 여러 곳이 숫자를 낮췄습니다.",
        "how": f"개인 설문·월가 설문(최근 1년)과 CFTC 투기 자금(최근 3년)이 각자 자기 과거에서 어느 자리인지를 같은 무게로 평균했습니다. 50이 평소입니다. "
               f"설문은 12/18, CFTC는 {int(C1['date'][5:7])}/{int(C1['date'][8:])} 기준이라 이번 주 하락과 오늘 물가 발표 뒤의 심리는 아직 담기지 않았습니다.",
    },
    "calls": [
        {"k": "개인 투자자", "v": "1년 중 가장 식은 편", "tone": "약세", "p": f"Kitco 설문 강세 {now['retail_bull']}% · 약세 {now['retail_bear']}%. 한 주 전에는 {prev['retail_bull']}% · {prev['retail_bear']}%"},
        {"k": "전문가", "v": "당장은 관망 · 1년 뒤는 위", "tone": "w", "p": f"월가 13명 중 6명이 '옆으로', 은행 8곳은 모두 내년을 더 높게 봄"},
        {"k": "실제 돈", "v": "평소만큼 롱, 쏠림 아님", "tone": "w", "p": f"투기 자금 롱 {share(C1)}%는 3년 중 딱 중간. 12월 들어 롱은 늘고 숏은 줄었음"},
    ],
    "layers": [
        {"name": "개인 투자자 · 설문", "sub": "Kitco Main Street, 12/18", "n": f"{now['retail_n']}표", "n_num": int(now["retail_n"]), "panel": True,
         "bull": int(now["retail_bull"]), "neutral": int(now["retail_neutral"]), "bear": int(now["retail_bear"]), "pos": r1, "prev": r0, "span": f"최근 1년 {len(RET)}주",
         "read": "강세와 약세가 73표씩 같았습니다. 숫자만 보면 반반이지만, 이 설문은 평소 강세가 훨씬 많아서 '반반'이면 꽤 식은 편입니다."},
        {"name": "개인 투자자 · 커뮤니티", "sub": "Reddit r/Gold 등, 유튜브", "n": "이번 수집 0건",
         "na": "표본 부족. 오늘은 Reddit이 접속을 막았고(403) 유튜브 수집도 실패해 새 글을 한 건도 받지 못했습니다. 비율을 내지 않습니다.",
         "read": "조용했다는 뜻이 아니라 확인하지 못했다는 뜻입니다."},
        {"name": "전문가 · 다음 주", "sub": "Kitco Wall Street, 12/18", "n": f"분석가 {now['pro_n']}명", "n_num": int(now["pro_n"]), "panel": True,
         "bull": int(now["pro_bull"]), "neutral": int(now["pro_neutral"]), "bear": int(now["pro_bear"]), "pos": p1, "prev": p0, "span": f"최근 1년 {len(K)}주",
         "read": "강세 3명, 관망 6명, 약세 4명. 한 주 전 강세 6명에서 절반으로 줄었습니다. StoneX는 11월 저점 아래로 한 번 더 밀릴 수 있다고, FxPro는 하락 흐름이 이어진다고 봅니다."},
        {"name": "전문가 · 1년 뒤", "sub": "은행 8곳의 2027년 전망", "n": "8곳",
         "na": "8곳 모두 지금 가격보다 높게 봅니다. 비교 기준 없음(과거 전망 기록이 아직 짧아 평소보다 강한지는 알 수 없습니다).",
         "read": "연말·4분기: UBS 5,000 · TD 5,000 이상 · Goldman 4,650 · JPMorgan 4,500 · ING 4,500. 연평균: BofA 4,438 · Morgan Stanley 4,375 · Citi 4,275."},
        {"name": "선물 투기 자금", "sub": f"CFTC Managed Money, {int(C1['date'][5:7])}/{int(C1['date'][8:])}", "n": f"롱 {C1['ml']:,} · 숏 {C1['ms']:,} 계약", "n_num": C1["ml"] + C1["ms"], "panel": True,
         "bull": share(C1), "neutral": 0, "bear": 100 - share(C1), "pos": c1, "prev": c0, "span": "최근 3년 158회",
         "read": f"롱 {share(C1)}%는 쏠림처럼 보이지만 금 선물에서는 늘 이 정도입니다. 12월 1일과 비교하면 롱은 {man(C_dec['ml'])}→{man(C1['ml'])}, 숏은 {man(C_dec['ms'])}→{man(C1['ms'])} 계약입니다."},
        {"name": "옵션 시장의 긴장도", "sub": "금 변동성 지수(GVZ), 12/21", "n": f"GVZ {gvz[-1]:.1f}",
         "na": f"최근 1년과 비교해 100점 중 {M.rank(gvz[-1], gvz)}점(100이 가장 긴장). 11월 투매 때 {max(x[1] for x in F['^GVZ'] if x[0] >= '2026-11-01'):.1f}까지 올랐다가 내려왔습니다.",
         "read": "방향이 아니라 '얼마나 크게 흔들릴 것으로 보는지'입니다. 그래서 강세·약세로 세지 않습니다."},
        {"name": "예측시장", "sub": "Polymarket, 금 현물이 12월 안에 닿을 가격", "n": LIVE["poly_n"], "na": LIVE["poly"], "read": LIVE["poly_read"]},
    ],
    "excluded_layer": "금에서 '콜이 풋보다 많다'는 옵션 거래 비율은 이번부터 강세로 세지 않습니다. 보유한 금을 지키려는 거래와 섞여 방향을 알려주지 않기 때문입니다.",
    "divergence": {
        "title": "말과 돈이 다른 곳",
        "body": f"개인의 말은 100점 중 {r1}점까지 식었는데(50이 평소), 선물 투기 자금은 {c1}점으로 평소 그대로입니다. 11월 투매 때는 말과 돈이 함께 내려갔습니다. "
                f"이번에는 말만 내려갔습니다. 12월 1일부터 16일 사이 투기 자금은 롱을 {C1['ml'] - C_dec['ml']:,}계약 늘리고 숏을 {C_dec['ms'] - C1['ms']:,}계약 줄였습니다. "
                "다만 이 집계 뒤에 금은 더 내렸습니다. 12/22 기준 다음 보고서가 나와야 돈이 여전히 버티는지 알 수 있습니다.",
        "horizon": "둘 다 12월 셋째 주, 앞으로 몇 주를 보는 시각",
        "cot_cap": "선물 투기 자금의 롱(초록)과 숏(붉은색) 계약 수, 최근 14회. 막대 높이보다 앞뒤 변화를 보세요.",
    },
    "overlay_title": "가격과 심리를 겹쳐 보기",
    "overlay_desc": "위는 금 선물 종가, 아래는 같은 방식으로 다시 계산한 주간 심리 온도계입니다. 번호는 아래 '무슨 일이 있었나'의 사건입니다.",
    "overlay_cap": "온도계 점은 Kitco 설문이 나온 금요일마다 찍었습니다. 과거 값도 지금의 비교 기간으로 다시 계산한 것이라, 그때 실제로 발표했던 숫자는 아닙니다.",
    "pins": [{"n": e["n"], "date": e["iso"]} for e in LIVE["timeline"]],
    "timeline": LIVE["timeline"],
    "cycle": {
        "stages": ["낙관", "흥분", "도취", "불안", "부정", "공포", "항복", "낙담", "희망", "안도"], "now": 7.1, "label": "낙담",
        "why": f"온도계가 투매 주간 {low[1]}에서 12월 중순 {T0}까지 올라왔다가 다시 {T1}로 내려왔습니다. 공포에 던지는 분위기는 아니지만 기대도 식었습니다. "
               "커뮤니티 글을 새로 받지 못해 이번 위치는 설문과 분석가 발언으로만 정했습니다.",
        "quotes": [
            {"q": "I still don't think we're out of this … I think we're trying to bottom out here", "who": "Daniel Pavilonis, StoneX · Kitco 설문 · 12/18", "url": LIVE["kitco"]},
            {"q": "… the metals haven't caught the Christmas rally, and that's atypical", "who": "Daniel Pavilonis, StoneX · Kitco 설문 · 12/18", "url": LIVE["kitco"]},
            {"q": "… the dollar played the Grinch, recording an eighth consecutive week of gains", "who": "Alex Kuptsikevich, FxPro · Kitco 설문 · 12/18", "url": LIVE["kitco"]},
        ],
    },
    "sides": LIVE["sides"],
    "candles": {
        "lookback": 36, "asset": "금 선물",
        "desc": "최근 36거래일(12/22까지) COMEX 금 선물 일봉에서 교재(차트불꽃기 노트)의 모양을 컴퓨터로 전부 찾았습니다. 마음에 드는 것만 고르지 않았고, 모양마다 지난 5년 동안 실제로 어떻게 됐는지를 함께 적었습니다.",
        "notes": {
            "cross": f"11/10에는 신호 뒤 8거래일 만에 종가가 {close['2026-11-10']:,.0f}에서 {close['2026-11-20']:,.0f}로 내려갔고, 12/8 신호 뒤에도 {close['2026-12-08']:,.0f}에서 12/22 {close['2026-12-22']:,.0f}로 내려왔습니다.",
            "hammer": f"투매 저점이었습니다. 저가 3,425, 종가 {close['2026-11-25']:,.0f}, 다음 거래일 종가 {close['2026-11-27']:,.0f}.",
            "bearengulf": "세 번 가운데 12/10은 연준이 금리를 올린 다음 날입니다.",
        },
    },
    "mood": {
        "tag_prefix": "금에",
        "sentence": LIVE["mood"],
        "drivers": [
            {"key": "DFII10", "name": "미국 10년 실질금리", "now": f"{real[-1]:.2f}%", "dir": "부담", "tone": "r",
             "text": f"물가를 뺀 진짜 이자입니다. 최근 1년과 비교해 100점 중 {M.rank(real[-1], real)}점으로 높은 편입니다. 이자가 없는 금을 들고 있는 대가가 그만큼 큽니다."},
            {"key": "DX-Y.NYB", "name": "달러지수", "now": f"{dxy[-1]:.1f}", "dir": "부담", "tone": "r",
             "text": f"최근 1년과 비교해 100점 중 {M.rank(dxy[-1], dxy)}점, 사실상 꼭대기입니다. 달러로 값을 매기는 금에는 역풍입니다."},
            {"key": "^GVZ", "name": "금 변동성(GVZ)", "now": f"{gvz[-1]:.1f}", "dir": "긴장 완화", "tone": "m",
             "text": f"11월 투매 때보다 내려와 1년 기준 100점 중 {M.rank(gvz[-1], gvz)}점. 공포가 크지도, 완전히 가라앉지도 않았습니다."},
        ],
    },
    "calendar": LIVE["calendar"],
    "foot": LIVE["foot"],
}
crowd = {"periods": [{"name": n, "start": s, "end": e} for n, s, e in (
            ("완만한 하락", "2026-09-22", "2026-10-29"), ("4,000 아래", "2026-10-30", "2026-11-19"), ("투매", "2026-11-20", "2026-11-27"),
            ("반등과 FOMC", "2026-11-28", "2026-12-11"), ("다시 하락", "2026-12-12", "2026-12-22"))],
         "gauge": [[r["date"], round(sum(pos(r)) / 3)] for r in RET if r["date"] >= "2026-09-22"]}
W = lambda p, o: json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
W("data.json", data); W("crowd.json", crowd); W("prices.json", P)
W("drivers.json", {"DFII10": REAL, "DX-Y.NYB": F["DX-Y.NYB"], "^GVZ": F["^GVZ"]})
print("온도계", T0, "→", T1, "| 개인", r1, "월가", p1, "투기자금", c1, "| 최저", low)
