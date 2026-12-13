import json, sys
# USD/KRW 2026-12-13 버전: reports/gold/gen_gold.py와 같은 구조, 수치·문구만 환율로 교체
# 사용: py gen.py krw_daily.json <출력 html> template.html
d = json.load(open(sys.argv[1]))
out = sys.argv[2]
c = [x["close"] for x in d]
sma = lambda n, i: sum(c[i-n+1:i+1]) / n
N = 90
base = len(d) - N
win = d[base:]

# 판단 카드 가격 (달러 숏 기준)
E, S, T1, T2 = 1337, 1352, 1310, 1290

# ---------- hero chart ----------
W, H, L, R, T, B = 1000, 380, 48, 16, 18, 30
lo, hi = 1290, 1430
X = lambda k: L + (W-L-R) * k / (N-1)
Y = lambda p: T + (H-T-B) * (hi-p) / (hi-lo)
pts = lambda f: " ".join(f"{X(k):.1f},{Y(f(base+k)):.1f}" for k in range(N))
g = [f'<svg id="hc" tabindex="0" viewBox="0 0 {W} {H}" role="img" aria-label="USD/KRW 최근 90거래일 종가 차트. 좌우 화살표 키로 날짜별 종가를 확인합니다">']
for p in range(1300, 1431, 20):
    g.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(p):.1f}" y2="{Y(p):.1f}" class="h-grid"/><text x="{L-8}" y="{Y(p)+4:.1f}" class="h-ax" text-anchor="end">{p:,}</text>')
seen = set()
for k, x in enumerate(win):
    m = x["date"][5:7]
    if m not in seen and k > 2:
        g.append(f'<text x="{X(k):.1f}" y="{H-8}" class="h-ax" text-anchor="middle">{int(m)}월</text>')
    seen.add(m)
# 숏 구간 1335–1340
g.append(f'<rect x="{L}" width="{W-L-R}" y="{Y(1340):.1f}" height="{Y(1335)-Y(1340):.1f}" class="h-gap"/>')
g.append(f'<text x="{X(4):.1f}" y="{Y(1340)-7:.1f}" class="h-lab h-r">달러 숏 구간 1,335–1,340 · 20일선과 60일선 사이</text>')
# 52주 저점 지지 1308
g.append(f'<rect x="{L}" width="{W-L-R}" y="{Y(1312):.1f}" height="{Y(1305)-Y(1312):.1f}" class="h-sup"/>')
g.append(f'<text x="{X(30):.1f}" y="{Y(1305)+15:.1f}" class="h-lab h-g">52주 저점 1,308.6 (12/7 해머)</text>')
# 고점 하향선: 9/18 → 11/6 → 11/23
idx = {x["date"]: k for k, x in enumerate(win)}
hs = [(idx[dt], win[idx[dt]]["high"]) for dt in ("2026-09-18", "2026-11-06", "2026-11-23") if dt in idx]
if len(hs) == 3:
    g.append('<polyline points="' + " ".join(f"{X(k):.1f},{Y(p):.1f}" for k, p in hs) + '" class="h-trig" fill="none"/>')
    k0, p0 = hs[0]
    g.append(f'<text x="{X(k0)+160:.1f}" y="{Y(1412):.1f}" class="h-lab h-r">낮아지는 고점 1,390 → 1,365 → 1,351</text>')
g.append(f'<polyline points="{pts(lambda i: sma(60, i))}" class="h-ma200"/>')
g.append(f'<polyline points="{pts(lambda i: sma(20, i))}" class="h-ma50"/>')
g.append(f'<polyline points="{pts(lambda i: c[i])}" class="h-px"/>')
g.append(f'<line x1="{X(N-30):.1f}" x2="{W-R}" y1="{Y(S):.1f}" y2="{Y(S):.1f}" class="h-stop"/>')
g.append(f'<text x="{X(N-30)-6:.1f}" y="{Y(S)+4:.1f}" class="h-lab h-r" text-anchor="end">손절 {S:,}</text>')
g.append(f'<line id="hx" x1="0" x2="0" y1="{T}" y2="{H-B}" class="h-cross" visibility="hidden"/>')
g.append(f'<circle id="hd" cx="{X(N-1):.1f}" cy="{Y(c[-1]):.1f}" r="5" class="h-end"/>')
g.append(f'<rect x="{L}" y="{T}" width="{W-L-R}" height="{H-T-B}" fill="transparent" id="hz"/>')
g.append('</svg>')
hero_svg = "".join(g)
series = json.dumps([[x["date"], round(x["close"], 1)] for x in win])
geom = json.dumps(dict(W=W, L=L, R=R, T=T, B=B, H=H, lo=lo, hi=hi, N=N))

# ---------- price ladder (숏: 위가 리스크, 아래가 보상) ----------
LW, LH, lt, lb = 520, 620, 20, 20
plo, phi = 1280, 1400
LY = lambda p: lt + (LH-lt-lb) * (phi-p) / (phi-plo)
ax = 112
lad = [f'<svg viewBox="0 0 {LW} {LH}" role="img" aria-label="환율 가격 사다리: 달러 숏 {E:,}, 손절 {S:,}, 목표 {T1:,}과 {T2:,}, 주요 지지와 저항">']
lad.append(f'<rect x="{ax-14}" width="28" y="{LY(S):.1f}" height="{LY(E)-LY(S):.1f}" class="l-risk"/>')
lad.append(f'<rect x="{ax-14}" width="28" y="{LY(E):.1f}" height="{LY(T2)-LY(E):.1f}" class="l-rew"/>')
lad.append(f'<line x1="{ax}" x2="{ax}" y1="{lt}" y2="{LH-lb}" class="l-axis"/>')
for p in range(1280, 1401, 10):
    lad.append(f'<line x1="{ax-4}" x2="{ax+4}" y1="{LY(p):.1f}" y2="{LY(p):.1f}" class="l-tick"/><text x="{ax-22}" y="{LY(p)+4:.1f}" class="l-ax" text-anchor="end">{p:,}</text>')
def band(a, b, cls):
    lad.append(f'<rect x="{ax+18}" width="10" y="{LY(b):.1f}" height="{max(LY(a)-LY(b),2):.1f}" class="{cls}"/>')
def level(p, label, sub, cls, dy=0):
    lad.append(f'<line x1="{ax-14}" x2="{ax+34}" y1="{LY(p):.1f}" y2="{LY(p):.1f}" class="l-lv {cls}"/>')
    lad.append(f'<text x="{ax+44}" y="{LY(p)+4+dy:.1f}" class="l-lab {cls}"><tspan class="l-p">{label}</tspan><tspan dx="10" class="l-sub">{sub}</tspan></text>')
level(1385, "1,385", "120일선 (달러 롱 전환 목표)", "c-r")
level(1364.7, "1,364.7", "11/6 고점", "c-r")
level(S, f"{S:,}", "손절 · 11/23 고점 1,351 위 종가", "c-r", -4)
band(1335, 1340, "l-b-r"); level(E, f"{E:,}", "달러 숏 (20·60일선 사이 반등)", "c-a", -6)
level(1330, "1,330", "20일선", "c-m", 8)
level(c[-1], f"{c[-1]:,.1f}", "현재 (12/11)", "c-f", 6)
level(1317.6, "1,317.6", "5일선", "c-m", 6)
band(1305, 1312, "l-b-g"); level(T1, f"{T1:,}", "목표 1 · 52주 저점 앞", "c-g", -6)
level(1308.6, "1,308.6", "52주 저점 (12/7)", "c-g", 10)
level(T2, f"{T2:,}", "목표 2 · 1,300 아래 첫 구간", "c-g")
lad.append(f'<text x="{ax-58}" y="{(LY(E)+LY(S))/2+4:.1f}" class="l-r" text-anchor="end">-1R</text>')
lad.append(f'<text x="{ax-58}" y="{(LY(T2)+LY(E))/2+4:.1f}" class="l-w" text-anchor="end">+{(E-T2)/(S-E):.2f}R</text>')
lad.append(f'<circle cx="{ax}" cy="{LY(c[-1]):.1f}" r="5" class="l-now"/>')
lad.append('</svg>')
ladder = "".join(lad)

# ---------- macro bars (2026-12-13 실행분) ----------
comps = [("시장 집중도", "RSP/SPY", 80, "확산 확정, 골든크로스 유지"),
         ("수익률 곡선", "10Y–2Y", 69, "스티프닝 진행"),
         ("신용", "HYG/LQD", 56, "신용 조건 조이는 중"),
         ("규모", "IWM/SPY", 60, "대형주 우위로 이동"),
         ("주식·채권", "SPY/TLT", 60, "리스크 오프"),
         ("섹터 로테이션", "XLY/XLP", 60, "방어주 선호")]
macro_rows = "".join(
    f'<div class="mrow"><div class="mname"><b>{a}</b><span>{b}</span></div>'
    f'<div class="mtrack"><i style="width:{s_}%"></i></div><div class="mval num">{s_}</div><div class="mnote">{n}</div></div>'
    for a, b, s_, n in comps)

html = open(sys.argv[3], encoding="utf-8").read()
for k, v in {"{{HERO}}": hero_svg, "{{LADDER}}": ladder, "{{MACRO}}": macro_rows,
             "{{SERIES}}": series, "{{GEOM}}": geom}.items():
    html = html.replace(k, v)
open(out, "w", encoding="utf-8").write(html)
print("ok", len(html), "last", round(c[-1], 1), "sma5/20/60", round(sma(5, len(c)-1), 1), round(sma(20, len(c)-1), 1), round(sma(60, len(c)-1), 1))
