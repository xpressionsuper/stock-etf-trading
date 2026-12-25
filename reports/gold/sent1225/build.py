"""금 심리 리포트 데이터 만들기: python build.py → data.json, crowd.json, drivers.json, prices.json

숫자는 저장된 자료(thermo·cot·drivers_full·raw_prices·kitco_gold.csv)에서 계산한다.
웹에서 확인한 값(현물 시세, 은행 전망, 예측시장, 발표치)은 아래 '웹 확인 값'에만 적는다.
"""
import csv, datetime as dt, json, math, os, statistics as st, sys

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
sys.path.insert(0, os.path.join(HERE, "../../html/_design"))
import metrics as M

J = lambda p: json.load(open(p, encoding="utf-8"))
T, P, COT, F = J("thermo.json"), J("raw_prices.json"), J("cot.json"), J("drivers_full.json")
K = [r for r in csv.DictReader(open("../../../state/surveys/kitco_gold.csv", encoding="utf-8")) if r["date"] <= T["date"]]

# ---------- 웹 확인 값 (2026-12-25 조회) ----------
KIT = "https://www.kitco.com/news/article/2026-12-18/wall-street-stampedes-sidelines-ahead-holidays-main-street-perfectly"
K27 = "https://www.kitco.com/news/article/2026-12-24/retail-traders-see-gold-top-metal-2027-wall-street-experts-see-potential"
PM = "https://www.kitco.com/news/article/2026-12-24/gold-and-silver-gain-us-dollar-eases-equities-rally-christmas-eve-trading"
WGC = "https://www.gold.org/goldhub/research/gold-etfs-holdings-and-flows/2026/12"
SPOT, SPOT_HIGH = 3636.99, 5595            # gold-api.com 12/25 05:46 UTC, 1월 현물 최고(보도)
YEAR_END = {"Morgan Stanley": 5250, "UBS": 5000, "Goldman Sachs": 4650, "JPMorgan": 4500, "ING": 4500, "Wells Fargo": (4300, 4500), "Commerzbank": 4100}
AVERAGE = {"HSBC": 4825, "BofA": 4438, "Citi": 4275}
POLY = {"3,700 이상": 40.5, "3,800 이상": 11, "3,600 이하": 52.5, "3,500 이하": 17, "3,400 이하": 3.1}

# ---------- 계산 ----------
A, B, C3 = T["parts"]
now = K[-1]; assert now["date"] == A["asof"] == B["asof"]
C1 = COT[-1]; assert C1["date"] == C3["asof"]
C0 = [c for c in COT if c["date"] <= "2026-12-18"][-1]; Cd = next(c for c in COT if c["date"] == "2026-12-01")
md = lambda d: f"{int(d[5:7])}/{int(d[8:])}"
share = lambda c: round(100 * c["ml"] / (c["ml"] + c["ms"]))
man = lambda v: f"{v / 10000:.1f}만"
updn = lambda d, up="늘고", dn="줄고": up if d > 0 else dn
bar = {r["date"]: r for r in P}; close = {d: r["close"] for d, r in bar.items()}
chg = lambda a, b: 100 * (close[b] / close[a] - 1)
last = P[-1]["date"]; assert last == "2026-12-24"
year = lambda k: [v for d, v in F[k] if d >= "2025-12-25"]
val = lambda k: F[k][-1][1]
at = lambda k, d: dict(map(tuple, F[k]))[d]


def weeks(series):
    """주마다 마지막 값."""
    return list({dt.date.fromisoformat(d).isocalendar()[:2]: v for d, v in series}.values())


def streak(v, sign):
    n = 0
    while sign * (v[-1 - n] - v[-2 - n]) > 0: n += 1
    return n


gold_down = streak(weeks([[r["date"], r["close"]] for r in P]), -1)
dxy_w = weeks(F["DX-Y.NYB"]); dxy_up = streak(dxy_w[:-1], 1); assert dxy_w[-1] < dxy_w[-2]
low = min(T["weekly"], key=lambda x: x[1])
lr = [math.log(b["close"] / a["close"]) for a, b in zip(P, P[1:])]
rv = lambda end: 100 * st.stdev(lr[end - 20:end]) * 252 ** 0.5
rv_now = rv(len(lr))
peak = max(P, key=lambda r: r["close"]); m, dd = 0, []
for r in P:
    m = max(m, r["close"]); dd.append((r["close"] / m - 1, r["date"]))
worst = min(dd)
real, dxy, gvz = year("DFII10"), year("DX-Y.NYB"), year("^GVZ")
bei = at("^TNX", F["DFII10"][-1][0]) - val("DFII10")
maps = [close, dict(map(tuple, F["SPY"])), dict(map(tuple, F["DX-Y.NYB"]))]
days = sorted(set(maps[0]) & set(maps[1]) & set(maps[2]))[-61:]
ret = lambda q: [math.log(q[b] / q[a]) for a, b in zip(days, days[1:])]
c_spy, c_dxy = st.correlation(ret(maps[0]), ret(maps[1])), st.correlation(ret(maps[0]), ret(maps[2]))
assert c_spy > abs(c_dxy)
gvz_nov = max(v for d, v in F["^GVZ"] if d >= "2026-11-01")
top = lambda v: v[-1] if isinstance(v, tuple) else v
bot = lambda v: v[0] if isinstance(v, tuple) else v
fmt = lambda v: f"{v[0]:,}~{v[1]:,}" if isinstance(v, tuple) else f"{v:,}"
nb = len(YEAR_END) + len(AVERAGE)
assert min(map(bot, [*YEAR_END.values(), *AVERAGE.values()])) > SPOT
ye_lo, ye_hi = min(map(bot, YEAR_END.values())), max(map(top, YEAR_END.values()))
nn = lambda k: round(int(now["pro_n"]) * int(now[k]) / 100)
rv_votes = 73  # 기사 원문의 표수(강세 73·약세 73·중립 44)
assert abs(100 * rv_votes / int(now["retail_n"]) - int(now["retail_bull"])) < 1
assert (nn("pro_bull"), nn("pro_neutral"), nn("pro_bear")) == (3, 6, 4)
assert A["pos"] < 20 and 40 <= C3["pos"] <= 60 and C3["pos"] - A["pos"] >= 25

ev = lambda n, iso, e, mk, c: dict(n=n, iso=iso, date=md(iso), event=e, market=mk, crowd=c)
fut = lambda a, b: f"선물 종가 {close[a]:,.0f}→{close[b]:,.0f}({chg(a, b):+.1f}%)"
sv = {r["date"]: r for r in K}
timeline = [
    ev(1, "2026-11-25", "미국 10월 PCE 물가 1년 3.8%, 3분기 성장률은 4.3%로 상향",
       f"현물 장중 3,426(2025년 8월 이후 최저). 선물은 저가 {bar['2026-11-25']['low']:,.0f}에서 종가 {close['2026-11-25']:,.0f}로 되돌림",
       f"이틀 뒤 개인 설문은 약세 {sv['2026-11-27']['retail_bear']}%가 강세 {sv['2026-11-27']['retail_bull']}%보다 많음"),
    ev(2, "2026-12-04", "미국 11월 고용 6천 명 감소(예상 9만 명 증가)",
       f"선물이 장중 {bar['2026-12-04']['low']:,.0f}까지 내렸다가 {close['2026-12-04']:,.0f}에 마감", f"개인 설문 강세 {sv['2026-11-27']['retail_bull']}%→{sv['2026-12-04']['retail_bull']}%"),
    ev(3, "2026-12-09", "연준 0.25%p 인상(4.00~4.25%), 내년 두 번 더 올릴 뜻 시사", f"다음 날 {fut('2026-12-09', '2026-12-10')}",
       f"월가 강세 {sv['2026-12-04']['pro_bull']}%→{sv['2026-12-11']['pro_bull']}%로 큰 변화 없음"),
    ev(4, "2026-12-15", "호주 중앙은행, 금 80톤 중 36톤을 팔았다고 공개",
       f"다음 날 {fut('2026-12-15', '2026-12-16')}. 같은 날 달러지수도 {at('DX-Y.NYB', '2026-12-15'):.1f}→{at('DX-Y.NYB', '2026-12-16'):.1f}로 올라 어느 쪽 영향인지는 미확인",
       "중앙은행은 외환보유액의 안전성·유동성·분산을 위한 조정이라고 설명"),
    ev(5, "2026-12-18", f"달러지수 {dxy_up}주 연속 상승", f"금 선물은 한 주 동안 {close['2026-12-11']:,.0f}→{close['2026-12-18']:,.0f}",
       f"개인 강세 {sv['2026-12-11']['retail_bull']}%→{now['retail_bull']}%, 월가 강세 {sv['2026-12-11']['pro_bull']}%→{now['pro_bull']}%"),
    ev(6, "2026-12-21", "미국 10년 국채금리, 약 2주 만에 다시 5% 위에서 마감", fut("2026-12-18", "2026-12-21"), "시장이 보는 1월 인상 확률 약 85%"),
    ev(7, "2026-12-23", "11월 근원 PCE 1년 3.4%(예상 3.3%), 약 3년 만의 최고", f"인상 우려에도 {fut('2026-12-22', '2026-12-23')}", "1월 인상 확률은 85% 안팎으로 거의 그대로"),
    ev(8, "2026-12-24", "미·중 무역 휴전 6개월 연장, 달러 약세", fut("2026-12-23", "2026-12-24"),
       "Kitco '2027년 최고의 금속' 설문(214명)에서 금 44%로 1위, 은 39%"),
]

data = {
    "title": "금 심리 지도", "asset": "금 (XAU/USD)", "asset_id": "XAUUSD", "date": T["date"],
    "asof": "2026-12-25 작성 · 성탄절 휴장 중",
    "price": {"value": f"{SPOT:,.0f}", "unit": "달러/온스 · 현물 · 12/24 거래 마감 무렵",
              "note": f"1월 고점 {SPOT_HIGH:,} 대비 {100 * (SPOT / SPOT_HIGH - 1):.0f}% · 선물은 올해 들어 {chg('2025-12-31', last):+.0f}%"},
    "headline": "이틀 반등했지만, 식은 마음이 돌아왔는지는 아직 모른다",
    "lede": f"금 선물은 23일과 24일 이틀 올랐지만 주간으로는 {gold_down}주 연속 내렸습니다. {dxy_up}주 동안 오르던 달러가 쉬어 갔고, 미·중 무역 휴전도 연장됐습니다. "
            f"다만 11월 근원 물가가 1년 3.4%로 예상을 넘어, 시장은 1월에도 금리가 오를 확률을 85% 안팎으로 봅니다. "
            f"가장 최근 설문(12/18)에서 개인의 기대는 1년 중 낮은 자리였고, 선물 투기 자금은 평소와 비슷했습니다.",
    "thermo": {
        "prev_label": "일주일 전",
        "parts": [{"name": p["name"], "pos": p["pos"], "prev": p["prev"]} for p in T["parts"]],
        "change": f"달라진 것은 투기 자금({C3['prev']}→{C3['pos']})뿐입니다. 연휴로 새 설문이 없어 개인({A['pos']})과 월가({B['pos']})는 12/18 값 그대로입니다. "
                  f"최근 석 달 중 가장 낮았던 때는 {md(low[0])} 투매 주간의 {low[1]}입니다.",
        "long": f"은행 {nb}곳의 2027년 전망은 모두 지금 가격보다 높습니다(연말·4분기 {ye_lo:,}~{ye_hi:,}달러).",
        "how": f"세 재료가 각자 자기 과거에서 어느 자리인지를 같은 무게로 평균했습니다. 50이 평소입니다. 기준일: 개인 설문 {md(A['asof'])}, 월가 설문 {md(B['asof'])}(모두 최근 1년과 비교), "
               f"CFTC 투기 자금 {md(C3['asof'])}(최근 3년과 비교). 설문은 일주일 전 것이라 이번 주 물가 발표와 반등 뒤의 심리는 담기지 않았습니다.",
    },
    "calls": [
        {"k": "개인 투자자", "v": "기대가 많이 식은 상태", "tone": "약세", "p": f"12/18 Kitco 설문 강세 {now['retail_bull']}% · 약세 {now['retail_bear']}%. 이번 주 새 설문은 없음"},
        {"k": "전문가", "v": "당장은 관망 · 내년은 위", "tone": "w", "p": f"월가 {now['pro_n']}명 중 {nn('pro_neutral')}명이 '옆으로'. 은행 {nb}곳은 모두 내년을 더 높게 봄"},
        {"k": "실제 돈", "v": "평소 수준, 조금 줄었음", "tone": "w", "p": f"투기 자금 롱 {share(C1)}%. {md(C0['date'])}~{md(C1['date'])} 사이 롱과 숏이 함께 소폭 감소"},
    ],
    "layers": [
        {"name": "개인 투자자 · 설문", "sub": f"Kitco Main Street, {md(now['date'])}", "n": f"{now['retail_n']}표", "n_num": int(now["retail_n"]), "panel": True,
         "bull": int(now["retail_bull"]), "neutral": int(now["retail_neutral"]), "bear": int(now["retail_bear"]), "pos": A["pos"], "prev": A["prev"], "span": f"최근 1년 {A['n']}주",
         "read": f"강세와 약세가 {rv_votes}표씩 같았습니다. 이 설문은 평소 강세가 더 많아서, 반반이면 꽤 식은 편입니다. 연휴로 이번 주 설문은 찾지 못했습니다."},
        {"name": "개인 투자자 · 커뮤니티", "sub": "Reddit·유튜브", "n": "수집하지 않음",
         "na": "자동 실행에서는 커뮤니티 글을 모으지 않습니다.", "read": "조용했다는 뜻이 아니라 확인하지 않았다는 뜻입니다."},
        {"name": "전문가 · 다음 주", "sub": f"Kitco Wall Street, {md(now['date'])}", "n": f"분석가 {now['pro_n']}명", "n_num": int(now["pro_n"]), "panel": True,
         "bull": int(now["pro_bull"]), "neutral": int(now["pro_neutral"]), "bear": int(now["pro_bear"]), "pos": B["pos"], "prev": B["prev"], "span": f"최근 1년 {B['n']}주",
         "read": f"강세 {nn('pro_bull')}명, 관망 {nn('pro_neutral')}명, 약세 {nn('pro_bear')}명. Forex.com은 3,500 부근이 버틴 것을 바닥의 초기 신호로, FxPro는 하락 흐름의 지속으로 봤습니다."},
        {"name": "전문가 · 1년 뒤", "sub": f"은행 {nb}곳의 2027년 전망", "n": f"{nb}곳",
         "na": f"{nb}곳 모두 지금 가격보다 높게 봅니다. 비교 기준 없음(과거 전망 기록이 짧아 평소보다 강한지는 알 수 없습니다).",
         "read": "연말·4분기: " + " · ".join(f"{k} {fmt(v)}" for k, v in YEAR_END.items()) + ". 연평균: " + " · ".join(f"{k} {fmt(v)}" for k, v in AVERAGE.items()) + "."},
        {"name": "선물 투기 자금", "sub": f"CFTC Managed Money, {md(C1['date'])}", "n": f"롱 {C1['ml']:,} · 숏 {C1['ms']:,} 계약", "n_num": C1["ml"] + C1["ms"], "panel": True,
         "bull": share(C1), "neutral": 0, "bear": 100 - share(C1), "pos": C3["pos"], "prev": C3["prev"], "span": f"최근 3년 {C3['n']}회",
         "read": f"롱 {share(C1)}%는 쏠림처럼 보이지만 금 선물에서는 흔한 수준입니다. 12월 1일과 비교하면 롱은 {man(Cd['ml'])}→{man(C1['ml'])}, 숏은 {man(Cd['ms'])}→{man(C1['ms'])} 계약입니다."},
        {"name": "옵션 시장의 긴장도", "sub": f"금 변동성 지수(GVZ), {md(F['^GVZ'][-1][0])}", "n": f"GVZ {gvz[-1]:.1f}",
         "na": f"최근 1년과 비교해 100점 중 {M.rank(gvz[-1], gvz)}점(100이 가장 긴장). 11월 투매 때 {gvz_nov:.1f}까지 올랐다가 내려왔습니다.",
         "read": f"최근 20거래일 동안 금은 연율 {rv_now:.0f}% 폭으로 움직였습니다. 옵션이 예상하는 폭({gvz[-1]:.0f}%)이 이와 비슷해 특별히 겁먹은 상태는 아닙니다. 방향은 알려주지 않습니다."},
        {"name": "예측시장", "sub": "Polymarket, 금 현물이 12월 안에 닿을 가격", "n": "12/25 14:44 조회",
         "na": f"12월 31일까지 한 번이라도 닿을 확률: 3,700 이상 {POLY['3,700 이상']}%, 3,800 이상 {POLY['3,800 이상']}%. 3,500 이하 {POLY['3,500 이하']}%, 3,400 이하 {POLY['3,400 이하']:.0f}%.",
         "read": "연말까지 크게 움직일 가능성은 낮게 봅니다. 항목당 거래액이 수천 달러인 작은 시장이라 참고로만 봅니다."},
    ],
    "excluded_layer": "금 옵션의 풋/콜 비율은 강세·약세로 세지 않습니다. 보유한 금을 지키려는 거래와 섞여 방향을 알려주지 않기 때문입니다.",
    "divergence": {
        "title": "말과 돈이 다른 곳",
        "body": f"개인의 말은 100점 중 {A['pos']}점으로 식어 있는데(50이 평소), 선물 투기 자금은 {C3['pos']}점으로 평소 수준입니다. "
                f"{md(C0['date'])}부터 {md(C1['date'])}까지 롱은 {C0['ml'] - C1['ml']:,}계약, 숏은 {C0['ms'] - C1['ms']:,}계약 줄었습니다. 12월 중순 이후 가격은 내렸지만 투기 자금이 급하게 빠져나가지는 않았습니다. "
                f"다만 이 숫자는 23일 물가 발표 전 것입니다. 그 뒤의 움직임은 12/30에 나올 보고서(12/28 기준)에서 드러납니다.",
        "horizon": f"개인 설문 {md(A['asof'])}과 CFTC {md(C1['date'])}, 둘 다 앞으로 몇 주를 보는 시각",
        "cot_cap": "선물 투기 자금의 롱(초록)과 숏(붉은색) 계약 수, 최근 14회. 막대 높이보다 앞뒤 변화를 보세요.",
    },
    "overlay_title": "가격과 심리를 겹쳐 보기",
    "overlay_desc": "위는 금 선물 종가, 아래는 같은 방식으로 다시 계산한 주간 심리 온도계입니다. 번호는 아래 '무슨 일이 있었나'의 사건입니다.",
    "overlay_cap": f"온도계 점은 Kitco 설문이 나온 주마다 찍었고, 마지막 점은 12/18({T['weekly'][-1][1]})입니다. 첫 화면의 {T['pos']}은 그 뒤 나온 12/21 CFTC 자료까지 넣은 값입니다. "
                   "과거 값은 지금의 비교 기간으로 다시 계산한 것이라, 그때 발표했던 숫자와 다를 수 있습니다.",
    "pins": [{"n": e["n"], "date": e["iso"]} for e in timeline],
    "timeline": timeline,
    "cycle": {
        "stages": ["낙관", "흥분", "도취", "불안", "부정", "공포", "항복", "낙담", "희망", "안도"], "now": 7.1, "label": "낙담",
        "why": f"온도계는 {md(low[0])} 투매 주간의 {low[1]}보다 높지만 {T['pos']}로 여전히 평소 아래입니다. 옵션 시장의 긴장도 내려와 공포는 지나갔습니다. "
               "그렇다고 기대가 살아났다는 증거도 아직 없습니다. 한쪽은 바닥의 초기 신호를, 다른 쪽은 한 번 더 내려갈 가능성을 말합니다. 커뮤니티 글 없이 설문과 분석가 발언으로만 정한 위치입니다.",
        "quotes": [
            {"q": "I do believe that the next leg up for gold really is going to require a rollover in interest rate expectations", "who": "Chris Gaffney, EverBank · Kitco · 12/24", "url": K27},
            {"q": "I think this could be an early sign of bottoming as that 3500 level has so far held up well in spot.", "who": "James Stanley, Forex.com · Kitco 설문 · 12/18", "url": KIT},
            {"q": "I still don't think we're out of this", "who": "Daniel Pavilonis, StoneX · Kitco 설문 · 12/18", "url": KIT},
        ],
    },
    "sides": {
        "bull": [
            dict(t="달러의 긴 상승이 멈췄다", b=f"{dxy_up}주 연속 오른 달러지수가 이번 주 {dxy_w[-2]:.1f}에서 {dxy_w[-1]:.1f}로 내렸습니다. 달러로 값을 매기는 금에는 부담이 조금 줄었습니다.",
                 src=["Kitco", PM], watch="달러지수가 다음 주에도 내리는지"),
            dict(t="은행들은 내년 하반기를 높게 본다", b="ING는 상반기 평균 약 4,000달러, 4분기 4,500달러를 예상합니다. State Street는 하반기 4,500~5,000달러에 65%의 확률을 둡니다.",
                 src=["Kitco", K27], watch="연준의 1월·3월 결정 뒤 은행들이 전망을 고치는지"),
            dict(t="중국은 25개월째 금을 늘렸다", b="중국 인민은행의 금 보유량은 11월에도 약 20톤 늘었습니다. 가격이 내려도 이어진 수요입니다.",
                 src=["Kitco·Reuters", "https://www.kitco.com/news/off-the-wire/2026-12-08/china-set-become-third-largest-country-holder-official-gold-reserves"], watch="1월 초 나올 중국의 12월 보유량")],
        "bear": [
            dict(t="금리 인상이 끝나지 않았다", b=f"11월 근원 PCE가 1년 3.4%로 예상을 넘었습니다. 물가를 뺀 10년 금리는 {val('DFII10'):.2f}%로 1년 중 높은 자리이고, 1월 인상 확률은 85% 안팎입니다.",
                 src=["미국 상무부", "https://www.bea.gov/news/2026/personal-income-and-outlays-november-2026"], watch="10년 실질금리, 1/8 고용과 1/13 CPI"),
            dict(t="내년에도 약할 수 있다는 시각", b="FxPro는 내년 1분기 말 3,200~3,300달러를 예상합니다. State Street도 내년에 3,250~4,000달러에 머물 가능성을 25%로 봅니다.",
                 src=["Kitco", KIT], watch="CFTC 숏 계약이 다시 늘어나는지"),
            dict(t="ETF 자금이 빠지기 시작했다", b="11월 전 세계 금 ETF에서 16억 달러(21톤)가 빠져 넉 달 연속 유입이 끝났습니다. 다만 올해 전체로는 400억 달러 유입입니다.",
                 src=["세계금협회", WGC], watch="1월 초 세계금협회의 12월 ETF 자금 흐름")],
    },
    "candles": {
        "lookback": 38, "asset": "금 선물",
        "desc": f"최근 38거래일({md(last)}까지) COMEX 금 선물 일봉에서 교재(차트불꽃기 노트)의 모양을 컴퓨터로 전부 찾았습니다. 골라 싣지 않았고, 모양마다 지난 5년 동안 실제로 어떻게 됐는지를 함께 적었습니다.",
        "notes": {
            "cross": f"11/10 신호 뒤 종가는 {close['2026-11-10']:,.0f}에서 11/20 {close['2026-11-20']:,.0f}로 내렸고, 12/8 신호 뒤에는 {close['2026-12-08']:,.0f}에서 {md(last)} {close[last]:,.0f}로 내렸습니다.",
            "hammer": f"저가 {bar['2026-11-25']['low']:,.0f}, 종가 {close['2026-11-25']:,.0f}. 다음 거래일 종가는 {close['2026-11-27']:,.0f}입니다.",
            "bearengulf": "세 번 가운데 12/10은 연준이 금리를 올린 다음 날입니다.",
        },
    },
    "mood": {
        "tag_prefix": "금에",
        "sentence": "물가가 잘 내려오지 않아 금리는 높습니다. 그래도 연말 주식시장은 무역 휴전 연장에 올랐고, 달러도 쉬어 갔습니다. 금은 높은 금리에 눌린 채 이 분위기를 타고 조금 올랐습니다.",
        "drivers": [
            {"key": "DFII10", "name": "미국 10년 실질금리", "now": f"{val('DFII10'):.2f}%", "dir": "부담", "tone": "r",
             "text": f"10년 국채금리에서 물가 예상(약 {bei:.1f}%)을 뺀 이자입니다. 최근 1년과 비교해 100점 중 {M.rank(real[-1], real)}점으로 높습니다. 금은 이자가 없어서 이 금리가 높을수록 불리합니다."},
            {"key": "DX-Y.NYB", "name": "달러지수", "now": f"{dxy[-1]:.1f}", "dir": "부담", "tone": "r",
             "text": f"이번 주 조금 내렸지만 최근 1년과 비교하면 100점 중 {M.rank(dxy[-1], dxy)}점으로 여전히 꼭대기 부근입니다."},
            {"key": "SPY", "name": "미국 주식(SPY)", "now": f"{val('SPY'):.0f}", "dir": "조금 우호적", "tone": "m",
             "text": f"최근 60거래일 동안 금은 주식과 같은 방향으로 움직이는 편이었습니다(상관계수 {c_spy:+.2f}). 달러와의 관계({c_dxy:+.2f})보다 뚜렷했습니다. 이 기간에는 금이 주식의 피난처 역할을 잘 하지 못했다는 뜻입니다."},
        ],
    },
    "calendar": [
        dict(date="12/30 (수)", event="연준 12월 회의록", why="추가 인상에 얼마나 뜻이 모였는지", sure="Kitco 일정 기준"),
        dict(date="12/30 (수)", event="CFTC 투기 자금 (12/28 기준)", why="물가 발표 뒤에도 돈이 평소 수준인지", sure="CFTC 일정"),
        dict(date="1/1 (금)", event="새해 휴장", why="앞뒤로 거래가 얇아 작은 거래에도 크게 흔들릴 수 있음", sure=""),
        dict(date="1월 초", event="중국 12월 금 보유량 · 세계금협회 12월 ETF 흐름", why="중앙은행 수요와 ETF 유출이 이어지는지", sure="날짜 미확정"),
        dict(date="1/8 (금)", event="미국 12월 고용", why="11월의 고용 감소가 일시적이었는지", sure="BLS 확정"),
        dict(date="1/13 (수)", event="미국 12월 CPI", why="1월 FOMC 전 가장 큰 물가 지표", sure="BLS 확정"),
        dict(date="1/26~27", event="1월 FOMC", why="시장이 85% 안팎으로 보는 인상이 실제로 나오는지", sure="연준 일정"),
    ],
    "foot": [
        "가격: 첫 화면은 현물(gold-api.com, 12/25 05:46 UTC 조회)입니다. 휴장이라 12/24 마지막 시세이며, Kitco의 12/24 오후 시세 3,635.80과 비슷합니다. "
        f"차트와 캔들은 COMEX 금 선물 연속물(GC=F, yfinance) {md(last)} 종가까지입니다. 선물은 만기까지의 이자와 보관료가 더해져 보통 현물보다 조금 높습니다. {md(last)} 거래량은 전날과 똑같은 숫자로 들어와 믿기 어렵습니다.",
        f"큰 흐름: 선물 종가는 {md(peak['date'])} {peak['close']:,.0f}에서 {md(worst[1])}까지 {-100 * worst[0]:.0f}% 내렸고, 받은 5년치 자료에서 가장 큰 하락입니다. {md(last)} 종가는 고점보다 {100 * (1 - close[last] / peak['close']):.0f}% 낮습니다.",
        "심리 온도계: 개인과 월가는 '강세%−약세%', 투기 자금은 '(롱−숏)÷미결제약정'이 자기 과거에서 몇 번째 자리인지를 계산해 평균했습니다. '일주일 전'은 12/18까지 나온 자료로 같은 계산을 한 값입니다.",
        f"설문: 12/25까지 Kitco의 새 주간 설문을 찾지 못해 {md(now['date'])} 설문을 그대로 썼습니다. 개인 설문은 참여 100표 미만인 주를 비교에서 뺐습니다. 12/18 월가 '관망'은 기사에 6명 36%로 적혀 있으나 13명 중 6명은 46%여서 고쳐 썼습니다. "
        "온라인 자율 참여 설문이라 전체 개인 투자자를 대표하지는 않습니다. '2027년 최고의 금속' 설문은 오를지 내릴지를 묻지 않아 온도계에 넣지 않았습니다.",
        "커뮤니티: 자동 실행에서는 커뮤니티 글을 모으지 않습니다.",
        "은행 전망: UBS·ING·Wells Fargo·Commerzbank와 State Street는 Kitco(12/24), Goldman Sachs·JPMorgan·Morgan Stanley는 Currency Recap(12/8), HSBC·BofA·Citi는 FXBrokerTrust가 정리한 표 기준입니다. 모두 2차 보도이고 원문 보고서는 확인하지 못했습니다. "
        "UBS의 2027년 평균은 보도마다 4,250과 4,600으로 달라 싣지 않았습니다. 연말·4분기 값과 연평균은 따로 적었습니다.",
        f"물가·금리: PCE는 미국 상무부 12/23 발표, 예상치와 1월 인상 확률(83~86%)은 FXBrokerTrust·Kitco 보도 기준입니다. 실질금리는 FRED DFII10({md(F['DFII10'][-1][0])})이고, 물가 예상은 Yahoo의 10년 금리에서 이를 뺀 어림값입니다.",
        f"CFTC: Disaggregated COT의 Managed Money, {md(C1['date'])} 기준. 12월부터 한 주에 두 번 나오는 때가 있어 비교 간격이 일정하지 않습니다.",
        "예측시장: 12월 중 이미 닿은 가격은 다시 열린 항목(3,700은 12/18, 3,800은 12/10 시작)의 확률입니다. 조회 시각은 한국시간입니다.",
        "캔들: 교재에 숫자 기준이 없는 부분은 직접 정했습니다(예: 해머형은 아래꼬리가 몸통의 2배 이상이고 저가가 20일선 아래). 기준을 바꾸면 횟수와 성적도 달라집니다. 교재는 한국 주식 일봉용이라 금 선물에 그대로 맞는다는 보장은 없습니다.",
        "이 리포트는 시장 심리를 정리한 자료이며 어떤 거래도 권하지 않습니다.",
    ],
}
crowd = {"periods": [{"name": n, "start": s, "end": e} for n, s, e in (
            ("완만한 하락", "2026-09-25", "2026-10-29"), ("4,000 안팎", "2026-10-30", "2026-11-17"), ("투매", "2026-11-18", "2026-11-27"),
            ("반등과 FOMC", "2026-11-28", "2026-12-09"), ("다시 하락", "2026-12-10", last))],
         "gauge": T["weekly"]}
W = lambda p, o: json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
W("data.json", data); W("crowd.json", crowd); W("prices.json", P)
W("drivers.json", {k: F[k] for k in ("DFII10", "DX-Y.NYB", "SPY")})
print("온도계", T["prev"], "→", T["pos"], "| 금 주간 하락", gold_down, "주 | 달러 상승", dxy_up, "주 | 상관", round(c_spy, 2), round(c_dxy, 2), "| BEI", round(bei, 2))
