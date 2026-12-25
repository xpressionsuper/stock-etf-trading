"""S&P 500 심리 리포트 데이터 만들기: python build.py → data.json, crowd.json, drivers.json, prices.json

온도계·가격·수급 숫자는 저장된 자료에서 계산하고, 여기에는 문장과 보도에서 확인한 숫자만 적는다.
"""
import csv, json, math, os, statistics as st, sys

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
sys.path.insert(0, os.path.join(HERE, "../../html/_design"))
import metrics as M

J = lambda p: json.load(open(p, encoding="utf-8"))
T, P, F, C, HY = (J(f + ".json") for f in ("thermo", "raw_prices", "drivers_full", "cot", "hy"))
A = [r for r in csv.DictReader(open("../../../state/surveys/aaii.csv", encoding="utf-8")) if r["date"] <= T["date"]]
YEAR, NB = "2025-12-25", 36  # NB는 5의 배수+1이어야 오른쪽 끝 날짜가 겹치지 않는다
md = lambda d: f"{int(d[5:7])}/{int(d[8:10])}"
year = lambda s: [v for d, v in s if d >= YEAR]
man = lambda v: f"{v / 10000:.1f}만"

# ---------- 가격 ----------
S = [[r["date"], r["close"]] for r in P]; close = dict(S); last = P[-1]; ds = [d for d, _ in S]
bar = {r["date"]: r for r in P}
ret = {S[i][0]: 100 * (S[i][1] / S[i - 1][1] - 1) for i in range(1, len(S))}
IX, RSP, VIX, HYD = dict(F["^IXIC"]), dict(F["RSP"]), dict(F["^VIX"]), dict(HY)
ixr = lambda d: 100 * (IX[d] / IX[ds[ds.index(d) - 1]] - 1)
since = lambda s, a: 100 * (list(s.values())[-1] / s[a] - 1)
top = max(S, key=lambda x: x[1]); low = min((x for x in S if x[0] > top[0]), key=lambda x: x[1])
assert top[0] == "2026-10-06" and low[0] == "2026-12-15" and max(IX, key=IX.get) == top[0] and last["date"] == "2026-12-24"
worst = sorted(ret.values()); assert worst.index(ret["2026-11-05"]) == 2  # 5년 가운데 세 번째로 큰 하락
big = sum(abs(v) >= 2 for d, v in ret.items() if d >= "2026-11-01"); big_y = sum(abs(v) >= 2 for d, v in ret.items() if "2026-01-01" <= d < "2026-11-01")

# ---------- 온도계 ----------
aa, cf, hy = T["parts"]; t1, t0, W = T["pos"], T["prev"], T["weekly"]
wl = min(W, key=lambda x: x[1])
a1, a0 = A[-1], A[-2]; g = lambda r, k: float(r[k]); spread = lambda r: g(r, "bull") - g(r, "bear")
assert a1["date"] == aa["asof"] == "2026-12-23"
ad = {r["date"]: r for r in A}
assert max((r for r in A if r["date"] >= YEAR), key=lambda r: g(r, "bear"))["date"] == "2026-09-16"
bear_drop = g(a0, "bear") - g(a1, "bear")
c1, c0 = C[-1], next(c for c in C if c["date"] == "2026-12-16")
share = round(100 * c1["ml"] / (c1["ml"] + c1["ms"]))
hmax = max((x for x in HY if x[0] >= "2026-06-01"), key=lambda x: x[1]); hmin = min((x for x in HY if x[0] >= "2026-06-01"), key=lambda x: x[1])
h1 = HY[-1]; assert hmax[0] == low[0] and hy["pos"] < 20 < aa["pos"] - hy["pos"]

# ---------- 옵션 긴장도와 실제 흔들림 ----------
lr = [math.log(S[i][1] / S[i - 1][1]) for i in range(1, len(S))]
rv = st.stdev(lr[-20:]) * 252 ** .5 * 100
vix = year(F["^VIX"]); vr = M.rank(vix[-1], vix)
assert vix[-1] < rv


def corr(a, b, n):
    a, b = dict(a), dict(b); k = sorted(set(a) & set(b))[-n - 1:]
    ch = lambda x: [x[k[i]] / x[k[i - 1]] - 1 for i in range(1, len(k))]
    return st.correlation(ch(a), ch(b))


k60, k250 = corr(S, F["^TNX"], 60), corr(S, F["^TNX"], 250)
real, tnx, rs, ixs = year(F["DFII10"]), year(F["^TNX"]), year(F["RSP/SPY"]), year(F["IXIC/SPX"])
Y0 = "2025-12-31"

U = dict(cnbc24="https://www.cnbc.com/2026/12/23/stock-market-today-live-updates.html", fortune="https://fortune.com/2026/12/23/stocks-sp-500-santa-rally-nvidia/",
         yard="https://finance.yahoo.com/markets/article/holiday-lights-after-all-wall-street-eyes-odds-of-santa-claus-rally-amid-recent-ai-trade-shakiness-182942624.html",
         fed="https://finance.yahoo.com/economy/policy/articles/factbox-wall-st-brokerages-expect-122155060.html",
         jpm="https://finance.yahoo.com/markets/stocks/articles/jpmorgan-now-wall-street-lowest-120720453.html",
         y24="https://finance.yahoo.com/markets/live/stock-market-today-thursday-december-24-dow-sp-500-nasdaq-santa-claus-rally-121804405.html",
         c22="https://www.cnbc.com/2026/12/21/stock-market-today-live-updates.html",
         fact="https://insight.factset.com/sp-500-cy-2027-earnings-preview-analysts-expect-earnings-growth-of-16.4",
         dc="https://www.boycewealth.com/thought-leadership/data-center-spreads-near-575-bps-charts-and-chat-dec-20-2026")
mv = lambda d: f"S&P 500 {ret[d]:+.1f}%, 나스닥 {ixr(d):+.1f}%"
sv = lambda d: f"AAII({md(d)}) 강세 {ad[d]['bull']}% · 약세 {ad[d]['bear']}%"
ev = lambda n, iso, e, m, c: dict(n=n, iso=iso, date=md(iso), event=e, market=m, crowd=c)
timeline = [
    ev(1, "2026-11-05", "(배경) 민주당의 의회 장악 뒤 데이터센터 규제 걱정, AI 관련주 급락", f"{mv('2026-11-05')}. 하루 하락으로는 최근 5년 중 세 번째", sv("2026-11-11")),
    ev(2, "2026-11-20", "(배경) 앤트로픽 상장 직후 AI주 투매, 엔비디아 하루 14% 하락", f"{mv('2026-11-20')}. VIX {VIX['2026-11-20']:.1f}", sv("2026-11-25")),
    ev(3, "2026-11-25", "10월 근원 PCE 물가 1년 3.3%(예상 3.2%), 새 관세안 발표", f"장중 {bar['2026-11-25']['low']:,.0f}까지 밀렸다가 {ret['2026-11-25']:+.1f}%로 마감", sv("2026-12-02")),
    ev(4, "2026-12-04", "11월 고용 6천 명 감소(예상 9만 명 증가), 오픈AI 매출이 내부 목표에 못 미쳤다는 보도", mv("2026-12-04"), sv("2026-12-09")),
    ev(5, "2026-12-10", "전날 연준 0.25%p 인상(4.00~4.25%)과 내년 두 번 추가 인상 예고, 11월 소비자물가 1년 3.7%", mv("2026-12-10"), "AAII 특별 질문에서 회원 70.4%가 12월 인상을 '옳은 결정'이라고 답함"),
    ev(6, "2026-12-15", "JP모건, 2027년 말 전망치를 8,200에서 7,700으로 낮춤", f"{mv('2026-12-15')}. 종가 {low[1]:,.0f}, 10월 고점 뒤 최저", sv("2026-12-16")),
    ev(7, "2026-12-17", "엔비디아 약 12% 급등. 칩 수출을 둘러싼 미·중 협력 기대와 상무장관의 청문회 발언", mv("2026-12-17"), "펀드매니저 빌 애크먼은 X에 '아는 주식이 전부 정말 싸다'고 적음"),
    ev(8, "2026-12-22", "AI 칩 수출통제 법안의 의회 통과(21일) 여파, 엔비디아 신용등급 강등", mv("2026-12-22"), "12월 소비자신뢰지수 92.2로 11월 102.4에서 급락(예상 103.3)"),
    ev(9, "2026-12-23", "미·중 무역 휴전 6개월 연장 발표. 11월 근원 PCE 1년 3.4%(예상 3.3%)", f"{mv('2026-12-23')}. 24일에도 {ret['2026-12-24']:+.1f}%로 이틀 연속 상승", sv("2026-12-23")),
]
data = {
    "title": "S&P 500 심리 지도", "asset": "S&P 500", "asset_id": "SPX", "date": T["date"],
    "asof": "2026-12-24 조기 마감 종가 · 2026-12-25 작성",
    "price": dict(value=f"{last['close']:,.0f}", unit="포인트 · 12/24 종가", note=f"일주일 전(12/18) 대비 {since(close, '2026-12-18'):+.1f}% · 10/6 고점 {top[1]:,.0f} 대비 {since(close, top[0]):+.1f}% · 올해 {since(close, Y0):+.1f}%"),
    "headline": "개인의 말은 풀렸는데, 회사채 시장은 아직 긴장을 놓지 않았다",
    "lede": f"S&P 500은 12월 15일 저점에서 7거래일 만에 {since(close, low[0]):.1f}% 올랐습니다. AAII 설문의 약세 응답은 한 주 만에 {bear_drop:.0f}%포인트 줄었고, 옵션 시장의 긴장도도 1년 중 낮은 편으로 내려왔습니다. "
            f"그런데 신용이 낮은 기업이 빚을 낼 때 더 얹어 주는 이자는 {h1[1]:.2f}%포인트로, 3년 기록과 비교하면 여전히 높은 쪽입니다. 나스닥은 10월 고점에서 {-since(IX, top[0]):.1f}% 낮아 S&P 500({-since(close, top[0]):.1f}%)보다 회복이 더딥니다.",
    "thermo": {
        "prev_label": "일주일 전", "parts": [{k: p[k] for k in ("name", "pos", "prev")} for p in T["parts"]],
        "change": f"개인 설문({aa['prev']}→{aa['pos']})과 기관 운용사 선물({cf['prev']}→{cf['pos']})이 함께 올랐습니다. 회사채 가산금리({hy['prev']}→{hy['pos']})는 거의 그대로여서 평균을 끌어내립니다. "
                  f"최근 석 달 중 가장 낮았던 때는 {md(wl[0])}의 {wl[1]}입니다.",
        "long": "1년 뒤 시각은 대체로 위쪽입니다. CNBC가 12/15 집계한 월가 13곳의 2027년 말 전망치 평균은 8,423입니다. 다만 JP모건과 제프리스가 최근 숫자를 낮췄고, 스티펠은 지금보다 낮은 7,000을 봅니다.",
        "how": "세 재료가 각자 최근 약 3년의 자기 기록에서 어느 자리인지를 같은 무게로 평균했습니다. 50이 평소입니다. "
               f"기준일은 AAII 개인 설문 {md(aa['asof'])}, CFTC 기관 운용사 선물 {md(cf['asof'])}, 회사채 가산금리 {md(hy['asof'])}입니다. 가산금리는 부호를 뒤집어, 높을수록 투자자가 편안하다는 뜻입니다. 주식 자체가 아니라 위험 자산 전반의 자금 사정을 봅니다.",
    },
    "calls": [
        {"k": "개인 투자자", "v": "약세 응답이 크게 줄었다", "tone": "강세", "p": f"AAII 강세 {a1['bull']}% · 약세 {a1['bear']}%. 한 주 전에는 {a0['bull']}% · {a0['bear']}%"},
        {"k": "전문가", "v": "1년 뒤는 위가 다수, 폭은 줄었다", "tone": "w", "p": "2027년 말 전망치 평균 8,423. 이달 JP모건 7,700, 제프리스 8,200으로 낮춤"},
        {"k": "실제 돈", "v": "선물은 평소, 회사채는 긴장", "tone": "약세", "p": f"기관 운용사 롱 {share}%는 평소 수준. 회사채 가산금리는 3년 중 높은 쪽"},
    ],
    "layers": [
        {"name": "개인 투자자 · 설문", "sub": f"AAII 주간 설문, {md(a1['date'])}", "n": "응답 인원 미공개", "panel": True,
         "bull": g(a1, "bull"), "neutral": g(a1, "neutral"), "bear": g(a1, "bear"), "pos": aa["pos"], "prev": aa["prev"], "span": f"최근 3년 {aa['n']}주",
         "read": f"앞으로 6개월을 묻는 설문입니다. 강세에서 약세를 뺀 값이 {spread(a0):+.1f}에서 {spread(a1):+.1f}로 돌아섰습니다. 최근 1년 중 약세가 가장 많았던 9/16에는 약세 {ad['2026-09-16']['bear']}%였습니다."},
        {"name": "개인 투자자 · 커뮤니티", "sub": "Reddit·유튜브 등", "n": "수집 안 함", "na": "자동 실행에서는 커뮤니티 글을 모으지 않습니다.", "read": "조용하다는 뜻이 아니라 확인하지 않았다는 뜻입니다."},
        {"name": "전문가 · 단기", "sub": "앞으로 몇 주", "n": "비율 없음", "na": "매주 무료로 공개되는 전문가 설문이 없어 비율을 내지 않습니다. NAAIM 설문은 2026년 8월부터 유료이고 공개값은 3개월 늦습니다.",
         "read": "개별 발언은 엇갈립니다. 야데니는 연말 상승이 시작됐을 수 있다고 봤고, 호라이즌의 스콧 래드너는 가능하지만 기본 시나리오는 아니라고 했습니다."},
        {"name": "전문가 · 1년 뒤", "sub": "월가의 2027년 말 전망치", "n": "13곳 집계(CNBC 12/15)",
         "na": "평균 8,423, 중간값 8,550. 최고는 도이체방크 9,000, 최저는 JP모건 7,700입니다. 집계 밖의 스티펠은 7,000입니다. 비교 기준 없음(과거 전망 기록이 아직 없습니다).",
         "read": "골드만삭스·모건스탠리·바클레이스 8,700 · 제프리스 8,200 · 뱅크오브아메리카 7,800. JP모건은 AI 투자에 돈을 대는 여건이 나빠지는 것을 가장 큰 위험으로 꼽았습니다."},
        {"name": "기관 운용사 선물", "sub": f"CFTC Asset Manager, {md(c1['date'])}", "n": f"롱 {c1['ml']:,} · 숏 {c1['ms']:,} 계약", "n_num": c1["ml"] + c1["ms"], "panel": True,
         "bull": share, "neutral": 0, "bear": 100 - share, "pos": cf["pos"], "prev": cf["prev"], "span": f"최근 3년 {cf['n']}회",
         "read": f"연기금과 운용사는 늘 롱이 훨씬 많아 {share}%는 평소 수준입니다. {md(c0['date'])}과 비교하면 숏이 {man(c0['ms'])}→{man(c1['ms'])}, 롱도 {man(c0['ml'])}→{man(c1['ml'])} 계약으로 줄었습니다. 새로 사들였다기보다 숏을 줄인 영향이 컸습니다."},
        {"name": "회사채 가산금리", "sub": f"미국 하이일드, {md(h1[0])}", "n": f"{h1[1]:.2f}%포인트", "na": "신용등급이 낮은 기업이 국채보다 더 얹어 주는 이자입니다. 찬반 비율이 없는 시장 가격이라 위치만 냅니다.",
         "pos": hy["pos"], "prev": hy["prev"], "span": f"최근 3년 {hy['n']}일",
         "read": f"{md(hmin[0])} {hmin[1]:.2f}에서 {md(hmax[0])} {hmax[1]:.2f}까지 벌어졌다가 조금 좁혀졌습니다. 주가는 많이 되돌렸지만 돈을 빌려주는 쪽의 경계는 덜 풀렸습니다."},
        {"name": "옵션 시장의 긴장도", "sub": "변동성 지수(VIX), 12/24", "n": f"VIX {vix[-1]:.1f}",
         "na": f"최근 1년과 비교해 100점 중 {vr}점(100이 가장 긴장). 11/20에는 {VIX['2026-11-20']:.1f}까지 올랐습니다.",
         "read": f"최근 20거래일의 실제 흔들림은 1년으로 환산해 {rv:.0f}%인데 옵션은 앞으로 한 달을 {vix[-1]:.0f}%로 봅니다. 보통은 옵션 쪽이 더 높습니다. 연말 휴장이 낀 때라 낮게 나온 영향도 있을 수 있습니다. 방향이 아니라 흔들림의 크기라 강세·약세로 세지 않습니다."},
        {"name": "예측시장", "sub": "Polymarket, 12월 말까지 닿을 수준", "n": "12/25 조회",
         "na": "12월 말까지 한 번이라도 닿을 확률: 8,000 이상 0.9%, 6,200 이하 0.6%.",
         "read": "남은 거래일이 나흘뿐이고 두 구간 모두 지금과 멀어, 큰 움직임을 예상하는 사람이 적다는 정도만 알 수 있습니다."},
    ],
    "excluded_layer": "헤지펀드 선물(CFTC Leveraged Funds)의 숏은 현물과 선물의 가격 차이를 노린 거래가 섞여 있어 약세 의견으로 세지 않았습니다.",
    "divergence": {
        "title": "말과 돈이 다른 곳",
        "body": f"개인 설문은 100점 중 {aa['pos']}점으로 평소보다 조금 밝은데, 회사채 시장은 {hy['pos']}점입니다. {aa['pos'] - hy['pos']}점 차이입니다. 옵션 시장도 개인 쪽에 가깝게 차분합니다. "
                f"회사채가 더 조심스러운 배경으로는 AI 투자에 들어간 빚이 꼽힙니다. 12/20 공개된 아폴로 자료에서 데이터센터 기업의 가산금리는 약 5.75%포인트로, 전체 하이일드(약 3.55)보다 훨씬 높습니다. "
                f"기관 운용사 선물({cf['pos']}점)은 그 사이, 평소 수준입니다.",
        "horizon": "12/21~23에 잰 현재 심리끼리. AAII는 앞으로 6개월을 묻고, 가산금리에는 그보다 긴 기간의 부도 걱정도 섞여 있습니다",
        "cot_cap": "기관 운용사(연기금·자산운용사)의 S&P 500 선물 롱(초록)과 숏(붉은색) 계약 수, 최근 14회. 막대 높이보다 앞뒤 변화를 보세요.",
    },
    "cot_name": "기관 운용사 선물",
    "overlay_title": "가격과 심리를 겹쳐 보기",
    "overlay_desc": f"위는 S&P 500 종가와 나스닥 종합(점선, 시작일을 같게 맞춤), 아래는 주간 심리 온도계입니다. 두 지수는 10/6 같은 날 고점을 찍은 뒤 벌어졌습니다. 고점 대비 나스닥은 {since(IX, top[0]):+.1f}%, S&P 500은 {since(close, top[0]):+.1f}%입니다. 엔비디아 등 AI 관련주가 크게 내렸고, 나스닥은 그런 기업의 영향을 더 많이 받는 지수라는 점이 이유로 꼽힙니다.",
    "overlay_cap": "온도계 점은 금요일마다 찍었습니다. 과거 값도 지금의 비교 기간으로 다시 계산한 것이라 그때 발표했던 숫자는 아닙니다. 번호는 아래 '무슨 일이 있었나'의 사건입니다.",
    "pins": [{"n": e["n"], "date": e["iso"]} for e in timeline], "timeline": timeline,
    "cycle": {
        "stages": ["낙관", "흥분", "도취", "불안", "부정", "공포", "항복", "낙담", "희망", "안도"], "now": 8.25, "label": "희망",
        "why": f"온도계는 {md(wl[0])} {wl[1]}에서 {t1}까지 올라왔고 VIX도 {VIX['2026-11-20']:.0f}에서 {vix[-1]:.0f}로 내려왔습니다. 공포는 지나갔지만 회사채 시장이 아직 조심스러워 '안도'로 보기는 이릅니다. "
               "커뮤니티 글을 모으지 않아 설문·시장 가격·전문가 발언으로만 정한 위치입니다.",
        "quotes": [
            {"q": "the Santa Claus rally might have started.", "who": "Ed Yardeni, Yardeni Research · Yahoo Finance · 12/21", "url": U["yard"]},
            {"q": "Just because stocks are rebounding doesn't mean the trajectory from here will be a straight line up", "who": "Rick Gardner, RGA Investments · Fortune · 12/23", "url": U["fortune"]},
            {"q": "If past is prologue, 2027 won't be fun.", "who": "John Kolovos, Macro Risk Advisors · CNBC · 12/24", "url": U["cnbc24"]},
        ],
    },
    "sides": {
        "bull": [
            dict(t="기업 이익은 아직 빠르게 늘고 있다", b="팩트셋이 12/18 집계한 4분기 이익 증가율 추정치는 29.1%입니다. 2027년은 16.4%로, 최근 10년 평균 8.6%의 두 배 가까이 됩니다.", src=["FactSet", U["fact"]], watch="1/14 시작되는 은행 실적과 4분기 이익 추정치의 변화"),
            dict(t="AI 밖의 주식은 잘 버텼다", b=f"500개 기업을 똑같이 나눠 담은 ETF(RSP)는 올해 {since(RSP, Y0):+.1f}%로, 큰 기업에 쏠린 S&P 500({since(close, Y0):+.1f}%)보다 많이 올랐습니다.", src=["Fortune", U["fortune"]], watch="똑같이 나눠 담은 지수와의 비율(RSP/SPY)"),
            dict(t="무역 갈등이 한 고비 미뤄졌다", b="미국은 중국과의 무역 휴전을 2027년 7월 10일까지 늘린다고 발표했습니다. 보도 시점에 중국의 확인은 아직 없었습니다.", src=["Yahoo Finance", U["y24"]], watch="중국의 공식 확인과 AI 칩 수출통제 법안 서명 뒤의 반응")],
        "bear": [
            dict(t="AI 투자의 돈줄이 비싸졌다", b="JP모건은 AI 수요보다 자금 조달과 규제 여건의 악화를 주된 위험으로 꼽으며 2027년 이익 추정치도 430달러에서 415달러로 낮췄습니다.", src=["Yahoo Finance", U["jpm"]], watch="하이일드 가산금리와 데이터센터 채권의 이자"),
            dict(t="연준의 인상이 끝나지 않았다", b="선물시장이 본 1월 인상 확률은 12/22 기준 85%입니다. 10년 국채금리는 다시 5%를 넘었습니다.", src=["Reuters", U["fed"]], watch="1/8 고용, 1/13 소비자물가, 10년 실질금리"),
            dict(t="고용과 소비 심리가 식었다", b="11월 고용은 6천 명 줄었고, 12월 소비자신뢰지수는 92.2로 예상(103.3)을 크게 밑돌았습니다.", src=["CNBC", U["c22"]], watch="12월 고용이 다시 늘어나는지")],
    },
    "candles": {
        "lookback": NB, "asset": "S&P 500",
        "desc": f"최근 {NB}거래일({md(P[-NB]['date'])}~{md(last['date'])}) S&P 500 일봉에서 교재(차트불꽃기 노트)의 모양을 컴퓨터로 전부 찾았습니다. 마음에 드는 것만 고르지 않았고, 모양마다 지난 5년 동안 실제로 어떻게 됐는지를 함께 적었습니다.",
        "notes": {
            "invhammer": f"급락 다음 날이었습니다. 다음 거래일에 {ret['2026-11-09']:+.1f}% 올랐지만, 10거래일 뒤(11/20) 종가는 {close['2026-11-06']:,.0f}에서 {close['2026-11-20']:,.0f}로 내려와 있었습니다.",
            "longbull": f"이날 종가 {close['2026-11-09']:,.0f}은 이틀 뒤 {close['2026-11-11']:,.0f}까지 이어졌다가 11/20 {close['2026-11-20']:,.0f}로 내려왔습니다.",
            "cross": f"12/3 신호 뒤에는 {close['2026-12-03']:,.0f}에서 12/15 {close['2026-12-15']:,.0f}로 내렸습니다. 12/22 신호 뒤 이틀 동안은 {close['2026-12-22']:,.0f}에서 {last['close']:,.0f}로 올랐습니다.",
            "bearengulf": f"다음 날 {ret['2026-12-15']:+.1f}% 더 내린 뒤, 그다음 날부터 반등했습니다.",
        },
    },
    "mood": {
        "tag_prefix": "주식에",
        "sentence": f"금리는 1년 중 높은 자리에 있는데 주가는 반등했습니다. 11월 이후 하루 2% 넘게 움직인 날이 {big}일로, 그 전 열 달({big_y}일)보다 {'많습니다' if big > big_y else '적습니다'}. AI 대형주가 흔들리는 동안 나머지 기업이 받쳐 주는 시장입니다.",
        "drivers": [
            {"key": "DFII10", "name": "미국 10년 실질금리", "now": f"{real[-1]:.2f}%", "dir": "부담", "tone": "r",
             "text": f"물가를 뺀 진짜 이자로, 1년 기준 100점 중 {M.rank(real[-1], real)}점입니다. 높을수록 먼 미래의 이익을 보고 사는 성장주에 부담입니다. 다만 최근 60거래일에는 주가와 10년 금리가 같은 방향으로 움직인 날이 많았습니다(상관 {k60:.2f}, 1년은 {k250:.2f}). 금리만으로 이번 등락을 설명하기는 어렵습니다."},
            {"key": "IXIC/SPX", "name": "나스닥 ÷ S&P 500", "now": f"{ixs[-1]:.2f}", "dir": "엇갈림", "tone": "m",
             "text": f"내려가면 나스닥이 뒤처진다는 뜻입니다. 1년 기준 100점 중 {M.rank(ixs[-1], ixs)}점. 11/20 이후에는 나스닥이 {since(IX, '2026-11-20'):+.1f}%로 S&P 500({since(close, '2026-11-20'):+.1f}%)보다 빨리 올랐지만 10월에 벌어진 차이를 다 메우지는 못했습니다."},
            {"key": "RSP/SPY", "name": "똑같이 나눠 담은 지수 ÷ S&P 500", "now": f"{rs[-1]:.3f}", "dir": "넓은 버팀목", "tone": "b",
             "text": f"올라가면 상승이 여러 기업으로 퍼졌다는 뜻입니다. 1년 기준 100점 중 {M.rank(rs[-1], rs)}점. 10/6 이후 S&P 500이 {since(close, top[0]):+.1f}%인 동안 RSP는 {since(RSP, top[0]):+.1f}%입니다. 12월 중순 이후에는 대형주가 다시 앞서면서 조금 내려왔습니다."},
        ],
    },
    "calendar": [
        dict(date="12/30 무렵", event="12월 FOMC 의사록", why="내년 추가 인상을 두고 의견이 얼마나 갈렸는지", sure="관례상 3주 뒤"),
        dict(date="1/1 (금)", event="새해 휴장", why="앞뒤로 거래가 얇아 작은 거래에도 크게 흔들릴 수 있음", sure=""),
        dict(date="1/8 (금)", event="미국 12월 고용", why="11월 감소가 일시적이었는지", sure="BLS 확정"),
        dict(date="1/13 (수)", event="미국 12월 소비자물가", why="1월 FOMC 전 가장 큰 물가 지표", sure="BLS 확정"),
        dict(date="1/14 (목)", event="JP모건·웰스파고 4분기 실적", why="실적 시즌의 시작. 은행이 보는 AI 대출 위험도 관심", sure="일정 집계 기준"),
        dict(date="1/26~27", event="1월 FOMC", why="추가 인상 여부", sure="연준 공지"),
    ],
    "foot": [
        "가격: S&P 500(^GSPC)과 나스닥 종합(^IXIC)의 Yahoo 일봉 종가입니다. 12/24는 오후 1시(미 동부) 조기 마감이었습니다. 지수 거래량도 Yahoo 값입니다. RSP와 SPY는 배당을 뺀 가격 기준입니다. RSP의 올해 상승률은 12/24까지 계산한 값이라, 12/22까지를 다룬 Fortune의 약 12%와 다릅니다.",
        "AAII: 미국개인투자자협회 회원에게 앞으로 6개월을 묻는 주간 설문입니다. 응답 인원은 공개되지 않습니다. 회원 설문이라 전체 개인 투자자를 대표하지는 않습니다. 반올림 때문에 합이 100.1%입니다.",
        "기관 운용사 선물: CFTC 금융선물 보고서의 Asset Manager, E-mini S&P 500입니다. 선물 만기 때 미결제약정이 크게 줄어 (롱−숏)÷(롱+숏)으로 계산했습니다. 12/18 만기가 끼어 12/16과 12/21 비교에는 만기 이월의 영향도 섞여 있습니다.",
        f"회사채 가산금리: FRED BAMLH0A0HYM2(ICE BofA 미국 하이일드)입니다. 위치는 최근 3년({HY[0][0]}부터) 안에서만 비교한 것입니다. 이 기간은 가산금리가 낮았던 때가 많아, 더 긴 역사와 비교하면 결과가 다를 수 있습니다.",
        "1년 뒤 전망: CNBC 집계(12/15)를 인용한 Yahoo Finance(12/16)와 BigGo Finance(12/23) 보도 기준이며 원문 보고서는 확인하지 못했습니다. 웰스파고는 보도마다 8,200과 8,300으로 달라 본문에 적지 않았습니다. 도이체방크는 투자은행 전략가의 숫자이고, 같은 은행 자산관리 부문은 8,200을 봅니다.",
        "사건: CNBC, Yahoo Finance, Fortune, BNN Bloomberg, Chase, AAII, Reuters 보도를 바탕으로 했습니다. 하루 등락의 이유는 언론의 해석이며 원인이 증명된 것은 아닙니다. (배경)으로 적은 두 건은 30일보다 앞선 일입니다.",
        "이익 증가율: 팩트셋 12월 18일 자료입니다. 4분기 29.1%는 검색 결과에 인용된 부분으로만 확인했습니다. 데이터센터 가산금리는 아폴로 자료를 인용한 Boyce & Associates(12/20)입니다.",
        "실제 흔들림: 최근 20거래일 일간 로그수익률의 표준편차를 1년으로 환산했습니다. VIX는 앞으로 30일을 보는 값이라 기간이 서로 다릅니다. 상관은 함께 움직인 정도일 뿐 원인을 뜻하지 않습니다.",
        "예측시장: Polymarket은 확률이 1% 안팎인 항목에서는 가격이 정확하지 않을 수 있습니다. 한 해 종가 구간을 묻는 시장은 자료를 다 읽지 못해 구간 미확인으로 뺐습니다.",
        "캔들: 교재에 숫자 기준이 없는 부분은 직접 정했습니다. 기준을 바꾸면 횟수와 성적도 달라집니다. 교재는 한국 주식 일봉용이라 미국 지수에 그대로 맞는다는 보장은 없습니다.",
        "이 리포트는 시장 심리를 정리한 자료이며 어떤 거래도 권하지 않습니다.",
    ],
}
crowd = {"periods": [{"name": n, "start": s, "end": e} for n, s, e in (
            ("고점까지", "2026-09-18", "2026-10-06"), ("완만한 하락", "2026-10-07", "2026-11-04"), ("AI주 급락", "2026-11-05", "2026-11-20"),
            ("급반등", "2026-11-23", "2026-12-03"), ("다시 하락", "2026-12-04", "2026-12-15"), ("반등", "2026-12-16", "2026-12-24"))],
         "gauge": W, "compare": {"asset": "S&P 500", "name": "나스닥 종합", "series": F["^IXIC"]}}
D = lambda p, o: json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
D("data.json", data); D("crowd.json", crowd); D("prices.json", P)
D("drivers.json", {k: F[k] for k in ("DFII10", "IXIC/SPX", "RSP/SPY")})
print("온도계", t0, "→", t1, "| 2% 이상", big, big_y, "| RV", round(rv, 1), "| 상관", round(k60, 2), round(k250, 2))
print(data["lede"]); print(data["mood"]["sentence"])
