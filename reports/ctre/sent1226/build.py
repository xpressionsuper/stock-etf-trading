"""CTRE 심리 리포트 데이터: py build.py → data.json, crowd.json, drivers.json. 숫자는 fetch.py 등으로 저장한 자료에서 계산한다."""
import csv, json, os, statistics as st, sys
from html import escape as E
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, "../../html/_design")
import metrics as M
J = lambda f: json.load(open(f + ".json", encoding="utf-8"))
P, PE, R, SI, SH, OP = J("prices"), J("peers"), J("raw"), J("finra_short"), J("shares"), J("options")
DATE = "2026-12-26"; last = P[-1]; px = last["close"]; assert last["date"] == "2026-12-24"
C = {p["date"]: p["close"] for p in P}; ds = list(C); S = {k: dict(v) for k, v in PE.items()}
end = lambda s: list(s.values())[-1]
ytd = lambda s: 100 * (end(s) / s["2025-12-31"] - 1)
day = lambda s, d: 100 * (s[d] / s[ds[ds.index(d) - 1]] - 1)
mv = lambda d: f"CTRE {day(C, d):+.1f}%, 부동산 업종 ETF {day(S['XLRE'], d):+.1f}%"
yr = P[-252:]; hi = max(yr, key=lambda p: p["close"]); lo = min((p for p in yr if p["date"] > hi["date"]), key=lambda p: p["close"])

# ---------- 공매도(발행주식 수로 나눔), 업종 대비 3개월 ----------
SI = sorted(SI, key=lambda r: r["settlementDate"])
sr = [(r["settlementDate"], r["currentShortPositionQuantity"], 100 * r["currentShortPositionQuantity"] / [v for d, v in SH if d <= r["settlementDate"]][-1]) for r in SI]
neg = [-r[2] for r in sr]; s_pos, s_prev = M.rank(neg[-1], neg), M.rank(neg[-2], neg); s1, s0 = sr[-1], sr[-2]; sv = {r[0]: r for r in sr}
k = [d for d in ds if d in S["XLRE"]]
rel = [100 * (C[k[i]] / C[k[i - 63]] - S["XLRE"][k[i]] / S["XLRE"][k[i - 63]]) for i in range(63, len(k))]
h = rel[-756:]; r_pos, r_prev = M.rank(rel[-1], h), M.rank(rel[-6], h)
assert abs(s_pos - r_pos) < 25  # 25 이상 벌어지면 '엇갈림 없음' 문구를 고쳐야 한다

# ---------- 애널리스트 ----------
sb, b, hd, sl, ss = R["recommendations"]["data"][0][1:]; n = sb + b + hd + sl + ss; bull = round(100 * (sb + b) / n); q3 = R["recommendations"]["data"][3][1:]
T = R["analyst_price_targets"]; up = 100 * (T["mean"] / px - 1)
ud = [x for x in R["upgrades_downgrades"] if x["GradeDate"] >= "2026-10-01"]; cut = sum(x["priceTargetAction"] == "Lowers" for x in ud); rai = sum(x["priceTargetAction"] == "Raises" for x in ud)
rv = {i: r for i, r in zip(R["eps_revisions"]["index"], R["eps_revisions"]["data"])}; et = {i: r for i, r in zip(R["eps_trend"]["index"], R["eps_trend"]["data"])}
u30, d30 = (sum(rv[q][j] for q in ("0q", "+1q", "+1y")) for j in (1, 2)); ny = et["+1y"]

# ---------- 옵션 ----------
e1 = list(OP)[0]; mid = lambda side: next((x["bid"] + x["ask"]) / 2 for x in OP[e1][side] if x["strike"] == 40); imp = 100 * (mid("calls") + mid("puts")) / px
near = list(OP)[:3]; tot = lambda s, f: int(sum(x[f] or 0 for e in near for x in OP[e][s])); cv, pv, co, po = tot("calls", "volume"), tot("puts", "volume"), tot("calls", "openInterest"), tot("puts", "openInterest")

# ---------- 펀더멘털 ----------
FFO, FAD = 2.085, 2.045; DIV = 1.56; tnx = end(S["^TNX"]); dy = 100 * DIV / px
peers = [("OHI", "오메가", 3.29, "조정 FFO"), ("SBRA", "사브라", 1.545, "정상화 FFO"), ("NHI", "내셔널헬스", 4.69, "정상화 FFO"), ("LTC", "LTC", 2.77, "코어 FFO"), ("VTR", "벤타스", 3.885, "정상화 FFO"), ("WELL", "웰타워", 6.50, "정상화 FFO")]
mult = {t: end(S[t]) / f for t, _, f, _ in peers}; pf = px / FFO; nn = [mult[t] for t in ("OHI", "SBRA", "NHI", "LTC")]
lo_v, hi_v = min(nn) * FFO, max(nn) * FFO; vtr_v = mult["VTR"] * FFO
beta = R["info"]["beta"]; ke = tnx + beta * 4.5
def ddm(g, r, t=3.0, y=5):
    g, r, t = g / 100, r / 100, t / 100; d, v = DIV, 0
    for i in range(1, y + 1): d *= 1 + g; v += d / (1 + r) ** i
    return v + d * (1 + t) / (r - t) / (1 + r) ** y
assert abs(ddm(3, 8) - DIV * 1.03 / .05) < 1e-6  # 성장률이 끝까지 같으면 고든 공식과 같아야 한다
GS, RS = (6, 9, 12), (8.0, 8.5, 9.0); grid = {(g, r): ddm(g, r) for g in GS for r in RS}; dl, dh = min(grid.values()), max(grid.values())
IC = 2075.0 + 5370.0 - 1200.8; roic = 100 * (640.2 - 33.258 * 4) / IC
mc, debt = R["info"]["marketCap"] / 1e6, 2025.0; wacc = (mc * ke + debt * 4.72) / (mc + debt)
qi = R["quarterly_cashflow"]; row = lambda n: sum(qi["data"][qi["index"].index(n)][:4]) / 1e6
ocf, divp = row("Operating Cash Flow"), -row("Cash Dividends Paid"); qs = R["quarterly_income_stmt"]; ni = sum(qs["data"][qs["index"].index("Net Income")][:4]) / 1e6

def tbl(head, rows): return '<div class="fig"><table class="ft"><thead><tr>' + "".join(f"<th>{E(x)}</th>" for x in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{E(x)}</td>" for x in r) + "</tr>" for r in rows) + "</tbody></table></div>"
chg = lambda a, b: f"{100 * (a / b - 1):+.0f}%"
fund = ('<section><style>.ft{width:100%;border-collapse:collapse;font-size:.9rem;font-variant-numeric:tabular-nums}.ft th,.ft td{padding:8px 10px;text-align:right;border-bottom:1px solid var(--line)}.ft th{color:var(--muted);font-weight:500}.ft td+td{white-space:nowrap}.ft th:first-child,.ft td:first-child{text-align:left}@media(max-width:600px){.ft th,.ft td{padding:8px 5px;font-size:.82rem}}.ft tr:last-child td{border-bottom:0}.fh{font-family:var(--display);font-size:1.15rem;margin-top:10px}</style>'
 '<div class="sh"><h2>펀더멘털</h2><p>리츠는 건물 감가상각이 커서 순이익보다 FFO(임대로 실제 번 돈)와 FAD(배당으로 나눠 줄 수 있는 돈)로 봅니다.</p></div>'
 '<h3 class="fh">사업은 커지고 있나</h3>'
 + tbl(["3분기", "2025", "2026", "변화"], [["매출", "$132.4M", "$176.4M", chg(176.36, 132.444)], ["정상화 FFO(전체)", "$94.7M", "$129.2M", chg(129.236, 94.677)], ["희석 주식 수(평균)", "212.6M", "241.2M", chg(241.214, 212.575)], ["정상화 FFO(주당)", "$0.45", "$0.54", chg(.54, .45)], ["순이익(주당)", "$0.35", "$0.35", "0%"], ["정상화 FAD(주당)", "$0.44", "$0.53", chg(.53, .44)]])
 + f'<p>전체 FFO는 {chg(129.236, 94.677)[1:]} 늘었지만 주식 수도 {chg(241.214, 212.575)[1:]} 늘어 주당으로는 20% 증가입니다. 새 주식을 찍어 건물을 사는 방식이 지금까지는 주당 이익을 키웠다는 뜻입니다. 순이익이 제자리인 데에는 거래 비용 $8.9M과 투자 평가손 $7.3M이 들어 있습니다.</p>'
 '<h3 class="fh">이익이 현금으로 뒷받침되나</h3>'
 + f'<p>네, 최근 네 분기 영업현금흐름은 ${ocf:,.0f}M으로 순이익 ${ni:,.0f}M의 {ocf / ni:.1f}배, 배당 지급액 ${divp:,.0f}M의 {ocf / divp:.1f}배입니다. 3분기 임대료와 이자는 100% 걷혔고 배당은 FAD의 약 74%입니다. 다만 건물을 사는 돈은 이 현금만으로 모자라 증자와 차입에 기댑니다.</p>'
 + f'<p>투입 자본 대비 수익률(ROIC)은 약 {roic:.1f}%, 자본 비용(WACC)은 약 {wacc:.1f}%로 어림됩니다. 차이가 작아서 금리가 오르거나 주가가 내리면 새 투자의 이득이 빠르게 줄어드는 구조입니다. 올해 투자의 안정화 수익률은 8.1%지만, 가장 큰 영국 LNT 주택의 첫 수익률은 5.8%입니다.</p>'
 '<h3 class="fh">강점과 걱정거리</h3>'
 '<p><b>강점.</b> 세입자 체력이 두텁습니다. 전문요양시설 세입자는 임대료의 2.62배를 법니다(임대료·세금·이자·감가상각 전 이익 기준, 6월까지 1년). 순부채는 연간 이익(EBITDA)의 1.4배이고, 10월 이후 투자를 넣어도 2.7배로 회사 목표 4~5배보다 낮습니다. 2028년 전에 갚을 빚이 없습니다.</p>'
 '<p><b>걱정거리.</b> 임대료의 17%를 엔사인, 9%를 PACS가 냅니다. 상위 10곳이 64%입니다. 시니어하우징 임대의 보상 배율은 1.80배로 요양시설보다 얇습니다. 영국이 임대료의 18%로 커져 파운드 환율과 현지 인건비의 영향도 늘었습니다. 회계 책임자는 2026년 연차보고서를 낸 뒤 물러나고 내부 인사가 이어받습니다.</p>'
 '<h3 class="fh">가격은 어디쯤인가</h3>'
 + tbl(["회사", "주가", "2026년 회사 전망 FFO", "주가 ÷ FFO"], [["케어트러스트", f"${px:.2f}", f"${FFO:.3f}", f"{pf:.1f}배"]] + [[f"{nm}({t})", f"${end(S[t]):.2f}", f"${f:.3f}", f"{mult[t]:.1f}배"] for t, nm, f, _ in peers])
 + f'<p>요양시설·시니어 임대 위주의 네 곳은 {min(nn):.1f}~{max(nn):.1f}배입니다. 케어트러스트 {pf:.1f}배는 그보다 비싸고, 직접 운영하는 시니어하우징이 많은 벤타스와 웰타워보다는 쌉니다. 네 곳의 배수를 그대로 대면 ${lo_v:.0f}~{hi_v:.0f}, 벤타스 배수를 대면 ${vtr_v:.0f}입니다.</p>'
 + tbl(["5년간 배당 성장률"] + [f"요구 수익률 {r}%" for r in RS], [[f"연 {g}%"] + [f"${grid[g, r]:.0f}" for r in RS] for g in GS])
 + f'<p>배당을 현재 가치로 바꾼 계산입니다. 연 주당 배당 $1.56에서 출발해 5년 뒤부터 해마다 3%씩 는다고 놓았습니다. 가정에 따라 ${dl:.0f}~{dh:.0f}로 넓게 벌어집니다. 현재가 ${px:.2f}는 요구 수익률 8.5%에 배당이 5년간 해마다 9%쯤 느는 경우(${grid[9, 8.5]:.0f})와 {"비슷합니다" if abs(grid[9, 8.5] / px - 1) < .05 else "견줄 수 있습니다"}. 최근 배당 인상률은 16%였습니다. 즉 지금 가격에는 빠른 성장이 한동안 이어진다는 기대가 이미 들어 있습니다.</p></section>')

# ---------- 요인 ----------
def corr(a, b, m, diff=False):
    kk = sorted(set(a) & set(b))[-m - 1:]; f = lambda s, d: [s[kk[i]] - s[kk[i - 1]] if d else s[kk[i]] / s[kk[i - 1]] - 1 for i in range(1, len(kk))]
    return st.correlation(f(a, False), f(b, diff))
tn = list(S["^TNX"].values()); tr = M.rank(tn[-1], tn[-252:]); ct = corr(C, S["^TNX"], 60, True); cx = corr(C, S["XLRE"], 60); cp = corr(C, S["OHI"], 60)
x3 = lambda t: 100 * (list(S[t].values())[-1] / list(S[t].values())[-64] - 1); c3 = 100 * (px / P[-64]["close"] - 1)

U = dict(q3="https://finviz.com/news/417864/caretrust-reit-announces-third-quarter-2026-operating-results-updates-2026-guidance", call="https://www.fool.com/earnings/call-transcripts/2026/11/06/caretrust-reit-ctre-q3-2026-earnings-call-transcript/",
 off="https://www.stocktitan.net/news/CTRE/care-trust-reit-inc-announces-pricing-of-public-offering-of-common-bvr7nwgcv99y.html", state="https://www.2ndmarketcapital.com/2026/12/24/the-state-of-reits-december-2026-edition/",
 fr="https://www.federalregister.gov/documents/2026/05/22/2026-10292/medicaid-program-medicaid-managed-care-state-directed-payments-and-medicaid-fee-for-service-targeted",
 sup="https://s21.q4cdn.com/798411034/files/doc_earnings/2026/q3/presentation/Q3-2026-Financial-Supplement.pdf")
none = "확인된 반응 없음(커뮤니티 수집 실패)"
md = lambda d: f"{int(d[5:7])}/{int(d[8:])}"
ev = lambda i, d, e, c, m=None: dict(n=i, iso=d, date=md(d), event=e, market=m or mv(d), crowd=c)
vol = {p["date"]: p["volume"] for p in P}
timeline = [
 ev(1, "2026-11-06", "(배경) 전날 장 마감 뒤 3분기 실적. 주당 FFO 20% 증가, 올해 전망 하단을 올림", "실적 설명회에서 도이체방크는 '20% 성장인데 주가는 제자리'라며 2028년 이후 성장이 이어질지를 물음"),
 ev(2, "2026-11-12", "(배경) 새 주식 1,700만 주를 주당 약 $37.50, 모두 $637.5M에 팔기로 결정(선도 방식)", "UBS는 전날 12개월 전망가를 $46으로 올림", f"{mv('2026-11-12')}. 거래량 {vol['2026-11-12'] / 1e6:.1f}백만 주"),
 ev(3, "2026-11-30", "BMO, 12개월 전망가를 $45에서 $43으로 낮춤(긍정 의견 유지)", "10월 이후 전망가 하향 %d건, 상향 %d건" % (cut, rai)),
 ev(4, "2026-12-04", "미국 11월 고용 6천 명 감소", none),
 ev(5, "2026-12-10", "전날 연준이 0.25%p 올림(4.00~4.25%), 내년 추가 인상 예고", "Zacks는 12월 인상으로 변동금리 빚이 많은 리츠의 배당을 걱정함. 케어트러스트는 차입의 약 79%를 고정금리로 묶어 둠"),
 ev(6, "2026-12-11", "회계 책임자 로런 빌이 2026년 연차보고서 뒤 물러난다고 공시. 후임은 내부의 크리스토퍼 리스", none),
 ev(7, "2026-12-15", "분기 배당 $0.39 발표(장 마감 뒤, 지난 분기와 같음)", "장중 하락의 원인은 미확인"),
 ev(8, "2026-12-17", "덴버포스트 탐사보도: 콜로라도에서 엔사인과 PACS 시설의 돌봄 시간이 필요량보다 33%, 32% 적음", "두 회사는 케어트러스트 임대료의 약 26%를 내는 세입자"),
 ev(9, "2026-12-24", "조기 마감. 10/28 저점 이후 최고 종가", none)]
assert px == max(p["close"] for p in P if p["date"] >= lo["date"]) and lo["date"] == "2026-10-28"

arg = lambda t, b, s, w: dict(t=t, b=b, src=s, watch=w)
data = dict(title="케어트러스트 리츠 심리 지도", asset="케어트러스트 리츠(CTRE)", asset_id="CTRE", date=DATE, asof="2026-12-24 조기 마감 종가 · 2026-12-26 작성",
 price=dict(value=f"${px:.2f}", unit="달러 · 12/24 종가", note=f"일주일 전(12/17) 대비 {100 * (px / C['2026-12-17'] - 1):+.1f}% · 7/21 고점 {hi['close']:.2f} 대비 {100 * (px / hi['close'] - 1):+.1f}% · 올해 {ytd(C):+.1f}%"),
 headline="회사는 20% 자랐는데, 주가는 업종만큼만 올랐다",
 lede=f"미국 요양시설과 영국 요양원을 사서 빌려주는 리츠입니다. 3분기 주당 FFO(임대로 실제 번 돈)는 20% 늘었지만 올해 주가는 {ytd(C):.1f}% 올라 부동산 업종({ytd(S['XLRE']):.1f}%)에 조금 못 미칩니다. 애널리스트는 {n}명 중 {sb + b}명이 긍정적입니다. 반면 최근 석 달 성과는 업종보다 약하고, 공매도는 2주 새 {100 * (s1[1] / s0[1] - 1):.0f}% 늘었습니다. 10년 국채가 {tnx:.2f}%를 주는데 이 주식의 배당은 {dy:.2f}%라는 점이 가장 큰 부담입니다.",
 thermo=dict(prev_label="지난번", parts=[dict(name=x, pos=None, prev=None) for x in ("추정치 상향·하향(30일)", "공매도 비율", "업종 ETF 대비 3개월 성과")],
  change="이 종목은 첫 리포트라 비교할 지난번이 없습니다.",
  long=f"대체로 위쪽입니다. 애널리스트 {R['info']['numberOfAnalystOpinions']}명의 12개월 전망가 평균은 ${T['mean']:.2f}로 지금보다 {up:.0f}% 높고, 범위는 ${T['low']:.0f}~{T['high']:.0f}입니다. 다만 10월 이후 숫자를 낮춘 경우({cut}건)가 올린 경우({rai}건)보다 많습니다.",
  how=f"개별 주식 온도계는 재료 세 가지가 모두 과거 기록을 가져야 냅니다. 추정치 변화는 오늘부터 기록을 쌓기 시작해 아직 비웁니다. 나머지 둘은 3년 기록과 비교해 공매도 {s_pos}점, 업종 대비 성과 {r_pos}점(50이 평소)으로 둘 다 평소보다 약세 쪽입니다."),
 calls=[dict(k="개인 투자자", v="확인하지 못했다", tone="w", p="Reddit·유튜브 수집이 막혀 0건. 조용하다는 뜻은 아님"),
  dict(k="전문가", v="1년 뒤는 위, 기대 폭은 줄었다", tone="강세", p=f"{n}명 중 {sb + b}명 긍정, {hd}명 중립, 부정 0명. 10월 이후 전망가 하향 {cut}건·상향 {rai}건"),
  dict(k="실제 돈", v="평소보다 조심스럽다", tone="약세", p=f"공매도가 발행주식의 {s1[2]:.1f}%. 석 달 성과는 업종보다 {-rel[-1]:.1f}%p 뒤짐")],
 layers=[
  dict(name="개인 투자자", sub="Reddit·유튜브·Stocktwits", n="표본 부족(0건)", na="Reddit과 Stocktwits는 접근이 막혔고 유튜브는 도구 오류로 글과 댓글을 받지 못했습니다.", read="조용하다는 뜻이 아니라 확인하지 못했다는 뜻입니다. 이 주식은 지분의 약 98%를 기관이 들고 있어 원래 개인의 이야기가 적은 편입니다."),
  dict(name="전문가 · 1년 뒤", sub="증권사 의견, 12월", n=f"애널리스트 {n}명(Yahoo 집계)", n_num=n, panel=True, bull=bull, neutral=100 - bull, bear=0, read=f"석 달 전에는 {sum(q3)}명 중 {q3[0] + q3[1]}명이 긍정적이었습니다. 그 뒤 JP모건이 중립으로 새로 합류했습니다. 증권사 의견은 원래 긍정 쪽에 몰리는 편이라 비율보다 변화가 중요합니다. 비교 기준 없음(과거 기록이 아직 없습니다)."),
  dict(name="이익 추정치 변화", sub="최근 30일, 주당순이익", n=f"상향 {u30}건 · 하향 {d30}건", na=f"내년 추정치는 30일 전 ${ny[2]:.2f}에서 ${ny[0]:.2f}로 올랐습니다. 표본이 {u30 + d30}건이라 비율은 내지 않습니다.", read="추정하는 사람이 3~4명뿐입니다. Yahoo 숫자에는 순이익과 FFO 기준이 섞인 것으로 보여 방향만 참고하세요."),
  dict(name="공매도", sub="FINRA, 12/15 기준", n=f"{s1[1] / 1e6:.1f}백만 주 · 발행주식의 {s1[2]:.1f}%", na=f"하루 평균 거래량으로 나누면 {SI[-1]['daysToCoverQuantity']:.1f}일치. 주가 하락에 거는 거래라 많을수록 왼쪽(약세)입니다.", pos=s_pos, prev=s_prev, span=f"최근 3년 {len(sr)}회", read=f"11/30 {s0[1] / 1e6:.1f}백만 주에서 늘었습니다. 다만 증자를 전후한 11/13에도 {sv['2026-11-13'][1] / 1e6:.1f}백만 주로 뛰었다가 곧 줄었습니다. 이 회사가 쓰는 선도 방식 증자에서는 은행이 주식을 빌려 먼저 팔기 때문에, 전부를 약세 의견으로 볼 수는 없습니다."),
  dict(name="업종 대비 성과", sub="부동산 ETF(XLRE)와 석 달 비교", n=f"CTRE {c3:+.1f}% · XLRE {x3('XLRE'):+.1f}%", na="찬반 비율이 없는 시장 가격이라 위치만 냅니다.", pos=r_pos, prev=r_prev, span="최근 3년 756거래일", read=f"빈 점은 일주일 전입니다. 같은 기간 비슷한 리츠인 사브라는 {x3('SBRA'):+.1f}%, 오메가는 {x3('OHI'):+.1f}%였습니다."),
  dict(name="기관과 임원", sub="9월 말 보유 보고, 최근 90일", n="임원 공개시장 거래 0건", na="코헨앤드스티어스가 3분기에 보유 주식을 28% 늘려 지분 6.4%가 됐습니다. 블랙록은 7% 늘렸습니다.", read=f"3분기에 전체 주식 수가 9% 늘었으므로, 블랙록의 증가는 지분율로는 오히려 줄어든 셈입니다. 리츠 전문 운용사인 코헨앤드스티어스의 증가는 그보다 뚜렷합니다."),
  dict(name="옵션 시장의 긴장도", sub="가까운 만기 3개", n=f"콜 {cv}계약 · 풋 {pv}계약", na=f"1/15 만기 옵션은 그때까지 위아래 약 {imp:.0f}%의 움직임을 예상합니다.", read="거래가 하루 200계약도 안 돼 의미를 크게 두기 어렵습니다. 방향이 아니라 흔들림의 크기라 강세·약세로 세지 않습니다."),
  dict(name="예측시장", sub="Polymarket", n="관련 시장 없음", na="케어트러스트를 다루는 시장이 없습니다.", read="해당 사항이 없습니다.")],
 excluded_layer="CTRE에는 개별 주식 선물이 없어 CFTC 투기 자금 자료가 없습니다.",
 divergence=dict(title="이번 주는 뚜렷한 엇갈림 없음", horizon="공매도(12/15)와 석 달 성과(12/24). 1년 뒤를 보는 애널리스트 의견과는 맞비교하지 않았습니다",
  body=f"짧은 기간을 보는 두 지표는 공매도 {s_pos}점, 업종 대비 성과 {r_pos}점으로 같은 방향입니다. 애널리스트의 긍정적인 시각은 1년 뒤 이야기라 여기에 맞붙이지 않습니다. 아래는 지금 주가를 위로 미는 돈과 아래로 누르는 돈입니다.",
  money_split=dict(up_title="위로 미는 돈", up=[dict(t="리츠 전문 운용사", b="코헨앤드스티어스 3분기 보유 +28%"), dict(t="회사의 투자 여력", b="11/4 기준 현금과 한도 약 $2.3B. 증자 없이도 예정된 투자를 할 수 있다고 설명"), dict(t="배당", b="분기 $0.39, 1/15 지급")],
   down_title="아래로 누르는 돈", down=[dict(t="새 주식 공급", b="11월 1,700만 주(발행주식의 약 7%), 추가 최대 255만 주"), dict(t="공매도", b=f"2주 새 {s0[1] / 1e6:.1f}백만에서 {s1[1] / 1e6:.1f}백만 주로"), dict(t="국채와의 경쟁", b=f"10년 금리 {tnx:.2f}%, 배당수익률 {dy:.2f}%")]),
  figcap="회사 발표, FINRA, 9월 말 기관 보유 보고를 모았습니다. 항목끼리 금액을 더하거나 뺄 수는 없습니다."),
 overlay_title="가격과 사건을 겹쳐 보기", overlay_desc=f"실선은 CTRE 종가, 점선은 시작일을 같게 맞춘 부동산 업종 ETF입니다. 10월 말까지 업종보다 약했다가 그 뒤 차이를 좁혔습니다.",
 overlay_cap="온도계 기록이 아직 없어 심리 추이는 그리지 않았습니다. 번호는 아래 '무슨 일이 있었나'의 사건입니다.",
 pins=[dict(n=e["n"], date=e["iso"]) for e in timeline], timeline=timeline,
 sides=dict(bull=[
   arg("세입자가 임대료를 낼 힘이 있다", "전문요양시설 세입자는 임대료의 2.62배를 벌어 회사 기록을 새로 썼습니다. 정부 지원이 줄어도 버틸 완충 폭이 있다는 주장입니다.", ["실적 설명회", U["call"]], "2월 실적의 세입자 보상 배율(2.62배)"),
   arg("빚이 적어 금리 상승기에 유리하다", "순부채는 연간 이익의 1.4배, 10월 이후 투자를 넣어도 2.7배입니다. 회사는 주식을 더 찍지 않고도 2027년 두 자릿수 성장이 가능하다고 말합니다.", ["실적 설명회", U["call"]], "2027년 회사 전망과 추가 증자 여부"),
   arg("영국 LNT가 새 성장길을 열었다", "새로 지은 요양원 45곳을 약 £1.1B에 차례로 사들입니다. 2027년 말부터 차례로 직접 운영으로 바꾸면 첫해 수익률이 7% 후반이 된다고 회사는 봅니다.", ["실적 설명회", U["call"]], "1~9월 예정된 나머지 22곳의 인수 속도와 입주율")],
  bear=[
   arg("국채보다 낮은 배당", f"배당수익률 {dy:.2f}%는 10년 국채 {tnx:.2f}%보다 1%p 넘게 낮습니다. 성장이 느려지면 이 차이를 설명하기 어려워집니다.", ["3분기 실적", U["q3"]], "10년 금리와 배당수익률의 차이"),
   arg("성장이 새 주식에 기대고 있다", f"희석 주식 수가 1년 새 13% 늘었습니다. 11월 증자 가격은 약 $37.50으로, 3분기에 판 평균 $40.11보다 낮았습니다. LNT의 첫 수익률도 5.8%로 올해 평균 8.1%보다 낮습니다.", ["증자 가격 발표", U["off"]], "주식 수 증가율과 주당 FFO 증가율의 차이"),
   arg("정부 지급 규칙이 바뀔 수 있다", "정부는 5월 메디케이드 추가 지급의 상한을 낮추는 규칙을 제안했습니다. 요양시설 세입자의 수입에 영향을 줄 수 있습니다. 12/26 현재 최종 규칙은 찾지 못했습니다.", ["연방관보", U["fr"]], "최종 규칙 발표와 엔사인·PACS의 실적")]),
 fundamentals_html=fund, candles=dict(asset="CTRE"),
 mood=dict(tag_prefix="이 주식에", sentence=f"연준이 12월에 금리를 올렸는데도 리츠는 잘 버텼습니다. 최근 석 달 S&P 500이 {x3('SPY'):+.1f}%인 동안 부동산 업종은 {x3('XLRE'):+.1f}%였습니다. 헬스케어 리츠는 11월 말 자산 가치보다 비싸게 거래된 유일한 리츠 업종이었습니다.",
  drivers=[dict(key="^TNX", name="미국 10년 금리", now=f"{tnx:.2f}%", dir="부담", tone="r", text=f"최근 1년 중 100점 만점에 {tr}점으로 높은 편입니다. 오르면 배당주의 매력이 줄고 건물을 살 돈도 비싸집니다. 다만 최근 60거래일 하루 움직임의 상관은 {ct:.2f}로 약해서 금리만으로 주가를 설명할 수는 없습니다."),
   dict(key="XLRE", name="부동산 업종 ETF", now=f"${end(S['XLRE']):.2f}", dir="버팀목", tone="b", text=f"같이 움직이는 정도가 큽니다(상관 {cx:.2f}). 같은 요양 리츠인 오메가와는 {cp:.2f}로 더 높습니다. 회사 고유의 소식보다 업종 흐름을 탄 날이 많았다는 뜻입니다."),
   dict(key="ENSG", name="최대 세입자 엔사인 주가", now=f"${end(S['ENSG']):.0f}", dir="버팀목", tone="b", text=f"임대료의 17%를 내는 회사입니다. 석 달간 {x3('ENSG'):.1f}% 올랐고 PACS도 {x3('PACS'):.1f}% 올랐습니다. 시장은 아직 요양시설 운영사의 사정을 나쁘게 보지 않습니다.")]),
 calendar=[dict(date="12/31 (목)", event="배당 기준일 겸 배당락일", why="이날부터는 새 주주가 1월 배당을 받지 못해 주가가 배당만큼 낮게 시작할 수 있음", sure="회사 발표"),
  dict(date="1/8 (금)", event="미국 12월 고용", why="금리 전망이 움직이면 리츠도 함께 움직임", sure="BLS"),
  dict(date="1/13 (수)", event="미국 12월 소비자물가", why="1월 연준 회의 전 가장 큰 물가 지표", sure="BLS"),
  dict(date="1/15 (금)", event="배당 지급, 옵션 만기", why="주당 $0.39", sure="회사 발표"),
  dict(date="1/26~27", event="연준 회의", why="추가 인상 여부", sure="연준 공지"),
  dict(date="1~9월", event="영국 LNT 나머지 요양원 인수", why="예정대로 넘어오는지가 2027년 성장의 핵심", sure="회사 설명"),
  dict(date="2/18 무렵", event="4분기 실적과 2027년 전망", why="회사가 처음으로 2027년 숫자를 내놓을 가능성이 큰 자리", sure="추정, 회사 미확정")],
 foot=["가격: Yahoo 일봉 종가(배당 미반영)입니다. 12/24는 조기 마감이었습니다. 올해 성과와 석 달(63거래일) 비교도 배당을 뺀 값입니다.",
  "개인 심리: last30days로 11/26~12/26을 두 차례 수집했으나 Reddit은 접근 거부(403), Stocktwits는 종목 확인 실패, 유튜브는 형식 오류로 0건이었습니다. Hacker News와 Polymarket은 결과가 없었습니다. X·TikTok·Instagram은 설정돼 있지 않습니다. 근거가 될 댓글이 없어 심리 사이클 그림은 뺐습니다.",
  "온도계: 개별 주식의 고정 재료 셋 가운데 추정치 변화의 과거 기록이 없어 비웠습니다. 오늘 값부터 state/surveys/stock_inputs.csv에 쌓습니다.",
  "공매도: FINRA 격주 자료를 그 시점의 발행주식 수(SEC 공시)로 나눴습니다. 3년 새 주식 수가 두 배 넘게 늘어 주식 수만 보면 실제보다 늘어 보이기 때문입니다. 유통주식으로 나눈 Yahoo 값은 6.8%입니다. 증자와 관련된 물량을 따로 떼어 낼 자료는 없습니다.",
  "애널리스트: Yahoo Finance 집계입니다. Strong Buy·Buy를 강세, Hold를 중립, Sell 이하를 약세 시각으로 옮겼습니다. 전망가 상향·하향은 10/1 이후 Yahoo에 기록된 건수이며 같은 증권사가 두 번 나올 수 있습니다.",
  "임원 거래: SEC 공시 목록에서 9/26 이후 Form 4가 한 건도 없음을 확인했습니다. 기관 보유는 9월 말 기준이라 11월 증자 이후의 변화는 담지 못합니다.",
  "실적: 회사의 11/5 발표문과 3분기 부록입니다. 정상화 FFO·FAD는 회사가 일회성 항목을 뺀 값입니다. 세입자 보상 배율은 세입자가 낸 자료로, 회사도 따로 검증하지 않았다고 밝혔습니다. LNT 인수 대상 수는 10/2 발표(24곳+21곳)와 11/5 발표(23곳+22곳)가 달라 최근 것을 썼습니다.",
  f"가치 계산: 리츠에는 일반 현금흐름할인(DCF)이 맞지 않아 배당할인과 FFO 배수를 썼습니다. 요구 수익률은 10년 금리 {tnx:.2f}% + 베타 {beta:.2f} × 위험 프리미엄 4.5%(가정) = {ke:.1f}%를 가운데에 두었습니다. ROIC는 3분기 연 환산 EBITDA $640M에서 감가상각을 빼고 순투입자본 ${IC / 1000:.1f}B로 나눈 어림값입니다. WACC의 차입 금리는 4.72%입니다.",
  "비교 회사의 FFO는 각사 3분기 발표의 2026년 전망 중간값입니다. 오메가는 조정 FFO, LTC는 코어 FFO라 정의가 조금씩 다릅니다.",
  "사건: 회사 발표, SEC 공시, KUNC(덴버포스트 기사 재게재), Zacks, 2nd Market Capital, Yahoo 자료를 바탕으로 했습니다. 같은 날의 등락이 그 사건 때문이라고 증명된 것은 아닙니다. (배경)으로 적은 두 건은 30일보다 앞선 일입니다.",
  "이 리포트는 시장 심리와 회사 사정을 정리한 자료이며 어떤 거래도 권하지 않습니다."])
W = lambda f, o: json.dump(o, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
W("data.json", data); W("drivers.json", {x: PE[x][-90:] for x in ("^TNX", "XLRE", "ENSG")})
W("crowd.json", dict(periods=[dict(label="a", name="10월", start="2026-09-28", end="2026-10-30"), dict(label="b", name="11월", start="2026-11-02", end="2026-11-30"), dict(label="c", name="12월", start="2026-12-01", end="2026-12-24")],
  compare=dict(asset="CTRE", name="부동산 업종 ETF", series=PE["XLRE"])))
f = "../../../state/surveys/stock_inputs.csv"; cols = ["date", "ticker", "eps_up30", "eps_down30", "eps_next_year", "short_pct_out", "rel3m_sector"]
old = [r for r in csv.DictReader(open(f, encoding="utf-8")) if (r["date"], r["ticker"]) != (DATE, "CTRE")] if os.path.exists(f) else []
with open(f, "w", encoding="utf-8", newline="") as o:
    w = csv.DictWriter(o, cols, lineterminator="\n"); w.writeheader(); w.writerows(old + [dict(zip(cols, (DATE, "CTRE", u30, d30, ny[0], round(s1[2], 2), round(rel[-1], 2))))])
print(dict(s=(s_pos, s_prev), r=(r_pos, r_prev), rel=rel[-1], bull=bull, cut=cut, rai=rai, u=(u30, d30), ny=ny, imp=imp, pf=pf, mult=mult, lo=lo_v, hi=hi_v, vtr=vtr_v, ke=ke, roic=roic, wacc=wacc, ocf=ocf, ni=ni, divp=divp, grid=grid, tr=tr, ct=ct, opt=(cv, pv, co, po)))
