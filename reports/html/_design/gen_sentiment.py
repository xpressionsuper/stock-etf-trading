"""시장 심리 리포트 생성기.

py gen_sentiment.py --data data.json --prices prices.json --crowd crowd.json --out out.html
    [--cot cot.json] [--drivers drivers.json] [--template sentiment_template.html]

data.json: 문구와 층별 비율(예: reports/gold/sent1223/data.json)
  thermo.parts: [{name, pos, prev}] 자산별 고정 재료. pos는 metrics.rank()로 낸 '자기 과거 대비 위치'(0~100), 기록이 짧으면 null
  layers[]: 비율(bull/neutral/bear)을 내려면 n_num>=30 이거나 panel=true(매번 같은 질문을 받는 고정 패널)여야 한다
  divergence.horizon: 비교한 두 층의 공통 기간. candles.asset: 패턴 성적 문구에 쓸 이름
prices.json: [{date, open, high, low, close, volume}, ...] 일봉
crowd.json: 선택 "compare": {"name": "나스닥", "series": [[날짜, 값], ...]} — 시작일을 본 자산과 같게 맞춘 점선
crowd.json: {"periods": [{label, name, start, end}], "gauge": [[날짜, 0~100], ...]} — gauge는 온도계의 과거 값(없으면 가격만)
cot.json: [{date, ml, ms, oi}] (선물이 없는 자산은 생략)
drivers.json: {티커: [[date, value], ...]}
"""
import argparse, json, math, os
from html import escape as E
import metrics as M

ap = argparse.ArgumentParser()
for k in ("data", "prices", "crowd", "out"):
    ap.add_argument("--" + k, required=True)
ap.add_argument("--cot")
ap.add_argument("--drivers")
ap.add_argument("--template", default=os.path.join(os.path.dirname(__file__), "sentiment_template.html"))
a = ap.parse_args()
J = lambda p: json.load(open(p, encoding="utf-8"))
D, P, C = J(a.data), J(a.prices), J(a.crowd)
COT = (J(a.cot) if a.cot else [])[-15:]  # 변화를 14번 보이려면 15회가 필요하다
DRV = J(a.drivers) if a.drivers else {}
LBL = {"bull": "강세", "bear": "약세", "end_bull": "오를 것으로 보는 쪽", "end_bear": "내릴 것으로 보는 쪽",
       "side_bull": "오를 것으로 보는 이유", "side_bear": "내릴 것으로 보는 이유"}
LBL.update(D.get("labels", {}))


def ticks(lo, hi, want=5):
    span = hi - lo
    for st in (1, 2, 2.5, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000, 500000):
        if span / st <= want:
            break
    v = math.ceil(lo / st) * st; out = []
    while v <= hi:
        out.append(v); v += st
    assert len(out) <= want + 1, f"눈금이 너무 많다: {len(out)}개"
    return out


def bar(b, n, s, cls="bar"):
    seg = lambda v, c, t: f'<div class="{c}" style="flex:{v}">{t}</div>' if v else ""
    return (f'<div class="{cls}" role="img" aria-label="{LBL["bull"]} {b}%, 중립 {n}%, {LBL["bear"]} {s}%">'
            + seg(b, "sb", f"{b}%") + seg(n, "sn", f"{n}%" if n >= 8 else "") + seg(s, "ss", f"{s}%") + "</div>")


# ---------- 온도계 ----------
parts = D["thermo"]["parts"]
avg = lambda k: round(sum(x[k] for x in parts if x.get("pos") is not None) / len(have)) if have and all(x.get(k) is not None for x in have) else None
have = [x for x in parts if x.get("pos") is not None]
POS, PREV = avg("pos"), avg("prev")


def track(pos, prev, cls):
    pv = f'<i class="prev" style="left:{prev}%"></i>' if prev is not None else ""
    return f'<div class="{cls}" aria-hidden="true"><i class="mid"></i>{pv}<i class="now" style="left:{pos}%"></i></div>'


def gauge():
    if POS is None:
        return '<p class="nogauge">비교할 과거 기록이 아직 짧아 온도계를 내지 않았습니다. 층별 숫자는 아래에 있습니다.</p>'
    ch = "" if PREV is None else f' · {E(D["thermo"]["prev_label"])} {PREV}에서 {POS - PREV:+d}'
    return (f'<p class="gv"><b class="num">{POS}</b><span>{M.word(POS).replace("강세", LBL["bull"]).replace("약세", LBL["bear"])}{ch}</span></p>'
            f'<div class="zones">{track(POS, PREV, "trk")}<div class="z zs">{LBL["bear"]} 쪽</div><div class="z zn">평소 수준</div><div class="z zb">{LBL["bull"]} 쪽</div></div>')


# ---------- 층별 막대 ----------
def layer_viz(l):
    out = ""
    if l.get("bull") is None:
        out += f'<p class="na">{E(l.get("na", "비율을 낼 표본이 없습니다"))}</p>'
    else:
        assert l.get("panel") or l.get("n_num", 0) >= M.MIN_N, f'{l["name"]}: 표본 {M.MIN_N}건 미만이면 비율 대신 na를 쓴다'
        out += bar(l["bull"], l["neutral"], l["bear"])
    if l.get("pos") is not None:
        w = M.word(l["pos"]).replace("강세", LBL["bull"]).replace("약세", LBL["bear"])
        out += f'<div class="posrow">{track(l["pos"], l.get("prev"), "pos")}<span>{E(l["span"])}의 기록과 비교해 100점 중 {l["pos"]}점(50이 평소) · <b>{w}</b></span></div>'
    return out


layers = "".join(
    f'<div class="lyr"><div class="nm"><b>{E(l["name"])}</b><span>{E(l["sub"])}</span></div>'
    f'<div class="viz">{layer_viz(l)}<span class="cnt">{E(l["n"])}</span></div>'
    f'<p class="rd">{E(l["read"])}</p></div>' for l in D["layers"])

# ---------- COT 롱/숏 막대 ----------
def cot_svg():
    """롱·숏을 각각 확대한 선(눈금 한 칸의 계약 수는 같게) + 직전 보고서 대비 순롱 변화 막대."""
    if len(COT) < 3:
        return ""
    C15 = COT; win = C15[1:]; n = len(win)
    W, L, R, PH, GAP = 760, 74, 92, 92, 34
    X = lambda i: L + (W - L - R) * (i + 0.5) / n
    span = max(max(c[k] for c in win) - min(c[k] for c in win) for k in ("ml", "ms")) * 1.25 or 1
    g = []; top = 26
    for k, name, cls in (("ml", "롱", "b"), ("ms", "숏", "s")):
        v = [c[k] for c in win]; mid = (max(v) + min(v)) / 2
        Y = lambda x, t=top, m=mid: t + PH * (0.5 - (x - m) / span)
        g.append(f'<text x="{L}" y="{top-10}" class="lbl cot-t">{name} 계약 수</text>')
        for q in ticks(mid - span / 2, mid + span / 2, 3):
            g.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(q):.1f}" y2="{Y(q):.1f}" class="grid"/><text x="{L-8}" y="{Y(q)+4:.1f}" class="ax" text-anchor="end">{q:,.0f}</text>')
        g.append(f'<polyline points="' + " ".join(f"{X(i):.1f},{Y(x):.1f}" for i, x in enumerate(v)) + f'" class="cl {cls}"/>')
        g += [f'<circle cx="{X(i):.1f}" cy="{Y(x):.1f}" r="{4.5 if i == n - 1 else 2.6}" class="f{cls}"/>' for i, x in enumerate(v)]
        g.append(f'<text x="{W-R+8}" y="{Y(v[-1])-1:.1f}" class="lbl cot-t">{v[-1]:,}</text>'
                 f'<text x="{W-R+8}" y="{Y(v[-1])+14:.1f}" class="lbl-m">{v[-1]-v[0]:+,}</text>')
        top += PH + GAP
    net = [(b["ml"] - b["ms"]) - (a["ml"] - a["ms"]) for a, b in zip(C15, C15[1:])]; mx = max(map(abs, net)) or 1
    top += 14; z = top + PH / 2; bw = (W - L - R) / n * 0.56
    g.append(f'<text x="{L}" y="{top-20}" class="lbl cot-t">직전 보고서보다 순롱(롱−숏)이 늘고 준 폭, 천 계약</text><line x1="{L}" x2="{W-R}" y1="{z:.1f}" y2="{z:.1f}" class="zero"/>')
    for i, v in enumerate(net):
        h = abs(v) / mx * (PH / 2 - 4)
        g.append(f'<rect x="{X(i)-bw/2:.1f}" y="{z-h if v > 0 else z:.1f}" width="{bw:.1f}" height="{max(h, 1):.1f}" class="{"fb" if v > 0 else "fs"}"/>')
        g.append(f'<text x="{X(i):.1f}" y="{z-h-5 if v > 0 else z+h+13:.1f}" class="ax" text-anchor="middle">{v/1000:+.1f}</text>')
        m, d = win[i]["date"][5:7], win[i]["date"][8:10]
        g.append(f'<text x="{X(i):.1f}" y="{top+PH+26}" class="ax" text-anchor="middle">{int(m)}/{int(d)}</text>')
    H = top + PH + 34; name = E(D.get("cot_name", "선물 투기 자금"))
    lab = f'{name}: 롱 {win[0]["ml"]:,}에서 {win[-1]["ml"]:,}, 숏 {win[0]["ms"]:,}에서 {win[-1]["ms"]:,} 계약, 최근 {n}회'
    return f'<svg viewBox="0 0 {W} {H:.0f}" role="img" aria-label="{lab}">' + "".join(g) + "</svg>"


def cot_cap():
    days = [(int(b["date"][8:]) - int(a["date"][8:])) for a, b in zip(COT[1:], COT[2:]) if a["date"][:7] == b["date"][:7]]
    return (f'{D.get("cot_name", "선물 투기 자금")}의 최근 {len(COT) - 1}회 보고서입니다. 변화가 보이도록 롱과 숏을 따로 확대했고, 눈금 간격은 같은 계약 수로 맞췄습니다(0부터 시작하지 않음). '
            f'오른쪽 작은 숫자는 그림의 첫 보고서와 비교한 증감입니다. 아래 막대가 위로 솟으면 순롱이 늘어난 것입니다.'
            + (" 보고서 간격이 일주일보다 짧은 구간이 있어 막대끼리 크기를 견줄 때 주의가 필요합니다." if any(0 < x < 6 for x in days) else ""))

# ---------- 가격 + 심리 겹침 ----------
def overlay_svg():
    per = C["periods"]
    start = per[0]["start"]
    px = [p for p in P if p["date"] >= start]
    ga = [q for q in C.get("gauge", []) if q[0] >= start]; has = len(ga) > 1
    W, H, L, R = 1000, (430 if has else 300), 56, 16
    T1, B1 = 16, (270 if has else 270)   # 가격 패널
    T2, B2 = 312, 372                    # 심리 패널
    n = len(px)
    lo = min(p["low"] for p in px); hi = max(p["high"] for p in px)
    cmp = C.get("compare"); cs = {}
    if cmp:
        raw = {d: v for d, v in cmp["series"]}; k0 = next(p for p in px if p["date"] in raw)
        cs = {i: raw[p["date"]] * k0["close"] / raw[k0["date"]] for i, p in enumerate(px) if p["date"] in raw}
        lo, hi = min(lo, *cs.values()), max(hi, *cs.values())
    pad = (hi - lo) * 0.06; lo -= pad; hi += pad
    X = lambda i: L + (W - L - R) * i / (n - 1)
    Y = lambda v: T1 + (B1 - T1) * (hi - v) / (hi - lo)
    idx = {p["date"]: i for i, p in enumerate(px)}
    def xi(date):
        ds = [d for d in idx if d <= date]
        return idx[max(ds)] if ds else 0
    def xe(date):
        ds = [d for d in idx if d <= date]
        return idx[max(ds)] if ds else n - 1
    g = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{E(D["asset"])} 종가와 심리 온도계 추이">']
    for k, p in enumerate(per):
        x0 = X(xi(p["start"])) - (2 if k else 0); x1 = X(xe(p["end"])) + 2 if k < len(per) - 1 else W - R
        if k % 2 == 0:
            g.append(f'<rect x="{x0:.1f}" y="{T1}" width="{x1-x0:.1f}" height="{(B2 if has else B1)-T1}" class="band"/>')
        g.append(f'<text x="{(x0+x1)/2:.1f}" y="{T1+14}" class="lbl-m" text-anchor="middle">{E(p["name"])}</text>')
    for v in ticks(lo, hi):
        g.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="grid" opacity=".6"/><text x="{L-8}" y="{Y(v)+4:.1f}" class="ax" text-anchor="end">{v:,.0f}</text>')
    if has:
        G = lambda v: T2 + (B2 - T2) * (100 - v) / 100
        for v in (0, 50, 100):
            g.append(f'<line x1="{L}" x2="{W-R}" y1="{G(v):.1f}" y2="{G(v):.1f}" class="grid"/><text x="{L-8}" y="{G(v)+4:.1f}" class="ax" text-anchor="end">{v}</text>')
        g.append(f'<text x="{L}" y="{T2-10}" class="lbl-m">심리 온도계 (50 = 평소)</text>')
        g.append('<polyline points="' + " ".join(f"{X(xi(d)):.1f},{G(v):.1f}" for d, v in ga) + '" class="gl"/>')
        for d, v in ga:
            g.append(f'<circle cx="{X(xi(d)):.1f}" cy="{G(v):.1f}" r="4" class="{"fb" if v > 60 else "fs" if v < 40 else "fn"}"/>')
            g.append(f'<text x="{X(xi(d)):.1f}" y="{G(v)-9:.1f}" class="ax" text-anchor="middle">{v}</text>')
    g.append('<polyline points="' + " ".join(f"{X(i):.1f},{Y(p['close']):.1f}" for i, p in enumerate(px)) + '" class="px"/>')
    if cs:
        g.append('<polyline points="' + " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in cs.items()) + '" class="px cmp"/>')
        pc = lambda s: f"{100 * (s[-1] / s[0] - 1):+.1f}%"
        g.append(f'<line x1="{L+8}" x2="{L+32}" y1="{B1-24}" y2="{B1-24}" class="px"/><text x="{L+38}" y="{B1-20}" class="lbl">{E(cmp["asset"])} {pc([p["close"] for p in px])}</text>'
                 f'<line x1="{L+8}" x2="{L+32}" y1="{B1-6}" y2="{B1-6}" class="px cmp"/><text x="{L+38}" y="{B1-2}" class="lbl">{E(cmp["name"])} {pc(list(cs.values()))} (시작일을 같게 맞춤)</text>')
    for i, p in enumerate(px):
        if i % 10 == 0 and n - 1 - i > 5 or i == n - 1:
            g.append(f'<text x="{X(i):.1f}" y="{(B2 if has else B1)+22}" class="ax" text-anchor="middle">{int(p["date"][5:7])}/{int(p["date"][8:10])}</text>')
    for pin in D["pins"]:
        if pin["date"] < start:
            continue
        i = xi(pin["date"]); x = X(i); y = Y(px[i]["close"])
        top = T1 + 26 + (pin["n"] % 2) * 18
        g.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top+9:.1f}" y2="{y:.1f}" class="pinline"/>')
        g.append(f'<g class="pin"><circle cx="{x:.1f}" cy="{top:.1f}" r="9"/><text x="{x:.1f}" y="{top+4:.1f}" text-anchor="middle">{pin["n"]}</text></g>')
    g.append("</svg>")
    return "".join(g)

# ---------- 심리 사이클 ----------
def cycle_svg():
    cy = D["cycle"]; st = cy["stages"]
    W, H, L, R = 1000, 300, 50, 50
    ys = [0.55, 0.36, 0.12, 0.26, 0.42, 0.64, 0.88, 0.84, 0.66, 0.5]
    pts = [(L + (W - L - R) * i / (len(st) - 1), 40 + (H - 100) * ys[i]) for i in range(len(st))]
    def cr(p0, p1, p2, p3):
        return (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6,
                p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, p2[0], p2[1])
    ext = [pts[0]] + pts + [pts[-1]]
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    segs = []
    for i in range(len(pts) - 1):
        c = cr(ext[i], ext[i + 1], ext[i + 2], ext[i + 3]); segs.append((ext[i + 1], c))
        d += " C{:.1f},{:.1f} {:.1f},{:.1f} {:.1f},{:.1f}".format(*c)
    g = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="투자 심리 사이클, 현재 위치: {E(cy["label"])}">', f'<path d="{d}" class="curve"/>']
    for i, (x, y) in enumerate(pts):
        up = ys[i] > 0.6
        g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" class="fn"/>')
        g.append(f'<text x="{x:.1f}" y="{y + (24 if up else -12):.1f}" class="stage" text-anchor="middle">{E(st[i])}</text>')
    k = int(cy["now"]); t = cy["now"] - k
    p0, (c1x, c1y, c2x, c2y, ex, ey) = segs[min(k, len(segs) - 1)]
    bx = (1-t)**3*p0[0] + 3*(1-t)**2*t*c1x + 3*(1-t)*t*t*c2x + t**3*ex
    by = (1-t)**3*p0[1] + 3*(1-t)**2*t*c1y + 3*(1-t)*t*t*c2y + t**3*ey
    g.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="22" class="halo"/><circle cx="{bx:.1f}" cy="{by:.1f}" r="9" class="now"/>')
    g.append(f'<text x="{bx:.1f}" y="{by-40:.1f}" class="nowlbl" text-anchor="middle">지금 · {E(cy["label"])}</text>')
    g.append("</svg>")
    return "".join(g)

def cycle_section():
    if not D.get("cycle"):
        return ""
    qs = "".join(f'<blockquote><q>{E(q["q"])}</q><cite><a href="{E(q["url"])}">{E(q["who"])}</a></cite></blockquote>' for q in D["cycle"]["quotes"])
    return (f'<section>\n  <div class="sh"><h2>심리 사이클에서 지금은 어디쯤인가</h2><p>{E(D["cycle"]["why"])}</p></div>\n'
            f'  <div class="fig wide cyc">{cycle_svg()}</div>\n  <div class="quotes">{qs}</div>\n</section>')

def money_fig():
    dv = D["divergence"]; out = ""
    if COT:
        out += f'<div class="fig wide cot">{cot_svg()}</div>\n    <p class="figcap">{E(cot_cap())}</p>'
    ms = dv.get("money_split")
    if ms:
        col = lambda t, xs, c: (f'<div><h4 class="{c}">{E(t)}</h4><ul>' + "".join(f'<li>{E(x["t"])} <span>{E(x["b"])}</span></li>' for x in xs) + '</ul></div>')
        out += '<div class="money2">' + col(ms["up_title"], ms["up"], "b") + col(ms["down_title"], ms["down"], "r") + '</div>' + (f'<p class="figcap">{E(dv["figcap"])}</p>' if dv.get("figcap") else "")
    return out
timeline = "".join(
    f'<div class="ev"><span class="no">{e["n"]}</span><span class="dt">{E(e["date"])}</span>'
    f'<div class="tx"><b>{E(e["event"])}</b><span>시장 · {E(e["market"])}</span><span>여론 · {E(e["crowd"])}</span></div></div>'
    for e in D["timeline"])
arg = lambda x: (f'<div class="arg"><b>{E(x["t"])}</b><p>{E(x["b"])} <a href="{E(x["src"][1])}">{E(x["src"][0])}</a></p>'
                 f'<span class="w">{E(x["watch"])}</span></div>')
bull = "".join(arg(x) for x in D["sides"]["bull"])
bear = "".join(arg(x) for x in D["sides"]["bear"])

# ---------- 캔들: 패턴은 metrics.find()가 전부 찾는다(골라 싣지 않는다) ----------
CD = D["candles"]; NB = CD["lookback"]
FOUND = [(k, ix, [i for i in ix if i >= len(P) - NB]) for k, ix in M.find(P).items()]
FOUND = sorted([f for f in FOUND if f[2]], key=lambda f: f[2][0])
def sma(i, k):
    if i < k - 1:
        return None
    return sum(p["close"] for p in P[i - k + 1:i + 1]) / k

def bars(win, base, X, Y, cw):
    """캔들 + 20일선·5일선"""
    g = []
    for i, p in enumerate(win):
        x = X(i); up = p["close"] >= p["open"]; top, bot = max(p["open"], p["close"]), min(p["open"], p["close"])
        g.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{Y(p["high"]):.1f}" y2="{Y(p["low"]):.1f}" class="wick"/>')
        g.append(f'<rect x="{x-cw*0.32:.1f}" y="{Y(top):.1f}" width="{cw*0.64:.1f}" height="{max(Y(bot)-Y(top),1.2):.1f}" class="{"up" if up else "dn"}"/>')
    for k in (20, 5):
        g.append('<polyline points="' + " ".join(f"{X(i):.1f},{Y(v):.1f}" for i in range(len(win)) if (v := sma(base + i, k))) + f'" class="ma{k}"/>')
    return g


def hero_svg():
    nb = 30; base = len(P) - nb; win = P[base:]; W, H, T, Bm, R = 480, 230, 8, 24, 48
    ma = [v for i in range(nb) for k in (5, 20) if (v := sma(base + i, k))]
    lo = min(ma + [p["low"] for p in win]); hi = max(ma + [p["high"] for p in win]); cw = (W - R) / nb
    X = lambda i: cw * (i + 0.5)
    Y = lambda v: T + (H - T - Bm) * (hi - v) / (hi - lo)
    d = lambda p: f'{int(p["date"][5:7])}/{int(p["date"][8:])}'
    g = [f'<line x1="0" x2="{W-R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="hg"/><text x="{W-R+6}" y="{Y(v)+4:.1f}" class="hx">{v:,.0f}</text>' for v in ticks(lo, hi, 4)]
    g += bars(win, base, X, Y, cw)
    g += [f'<text x="{X(i):.1f}" y="{H-5}" class="hx" text-anchor="{a}">{d(win[i])}</text>' for i, a in ((0, "start"), (nb // 2, "middle"), (nb - 1, "end"))]
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{E(CD["asset"])} 최근 {nb}거래일 일봉과 5일선, 20일선">' + "".join(g) + '</svg>'
            f'<figcaption><span>{E(CD["asset"])} 일봉 · 최근 {nb}거래일</span><span><i class="k5"></i>5일선</span><span><i class="k20"></i>20일선</span></figcaption>')


def candle_svg():
    nb = NB; base = len(P) - nb; win = P[base:]
    W, H, L, R, T, Bm = 1000, 330, 56, 16, 20, 34
    lo = min(p["low"] for p in win); hi = max(p["high"] for p in win); pad = (hi - lo) * 0.12; lo -= pad; hi += pad
    cw = (W - L - R) / nb
    X = lambda i: L + cw * (i + 0.5)
    Y = lambda v: T + (H - T - Bm) * (hi - v) / (hi - lo)
    g = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="최근 {nb}거래일 {E(D["asset"])} 일봉과 교재 패턴 위치">']
    for v in ticks(lo, hi):
        g.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="grid" opacity=".6"/><text x="{L-8}" y="{Y(v)+4:.1f}" class="ax" text-anchor="end">{v:,.0f}</text>')
    for no, (k, _, ix) in enumerate(FOUND, 1):
        for i in (x - base for x in ix):
            p = win[i]; lift = 14 * sum(1 for f in FOUND[:no - 1] if i + base in f[2])
            g.append(f'<rect x="{X(i)-cw*0.75:.1f}" y="{Y(p["high"])-8:.1f}" width="{cw*1.5:.1f}" height="{Y(p["low"])-Y(p["high"])+16:.1f}" rx="4" class="hl"/>')
            g.append(f'<text x="{X(i):.1f}" y="{Y(p["high"])-14-lift:.1f}" class="hln" text-anchor="middle">{no}</text>')
    g += bars(win, base, X, Y, cw)
    for i, p in enumerate(win):
        x = X(i)
        if i % 5 == 0 or i == nb - 1:
            g.append(f'<text x="{x:.1f}" y="{H-12}" class="ax" text-anchor="middle">{int(p["date"][5:7])}/{int(p["date"][8:10])}</text>')
    g.append("</svg>")
    return "".join(g)

def schematic(shape):
    W, H = 120, 130
    g = [f'<svg class="sch" viewBox="0 0 {W} {H}" role="img" aria-label="교재의 이상적인 캔들 모양">']
    def c(x, o, h, l, cl, cls=None, w=18):
        up = cl <= o  # 좌표계: 위가 작은 값
        g.append(f'<line x1="{x}" x2="{x}" y1="{h}" y2="{l}" class="wick"/>')
        t, b = (cl, o) if up else (o, cl)
        g.append(f'<rect x="{x-w/2}" y="{t}" width="{w}" height="{max(b-t,2)}" class="{cls or ("up" if up else "dn")}"/>')
    if shape == "hammer":
        g.append('<polyline points="8,20 30,45 52,70" class="ghost"/>')
        c(78, 34, 26, 112, 28)
    elif shape == "longbull":
        c(34, 80, 76, 96, 86, "dn", 14); c(74, 104, 22, 108, 30, None, 22)
    elif shape == "bearengulf":
        c(40, 64, 56, 76, 50, None, 14); c(78, 40, 32, 102, 90, None, 24)
    elif shape == "bullengulf":
        c(40, 50, 44, 72, 64, None, 14); c(78, 92, 30, 98, 38, None, 24)
    elif shape == "invhammer":
        g.append('<polyline points="8,30 30,58 52,86" class="ghost"/>')
        c(78, 104, 20, 110, 98)
    elif shape == "cross":
        # 5일선(굵게)이 20일선(점선)을 아래에서 위로 뚫는 모양
        g.append('<polyline points="8,40 40,60 70,72 112,82" class="ghost"/>')
        g.append('<polyline points="8,110 40,96 70,70 112,30" fill="none" stroke="var(--accent)" stroke-width="3"/>')
    elif shape == "doji":
        c(60, 64, 20, 110, 63)
    else:
        c(60, 80, 30, 100, 40)
    g.append("</svg>")
    return "".join(g)

def lesson(no, k, ix, near):
    name, book = M.PATTERNS[k]; a_, b_ = M.after(P, ix)
    md = lambda i: f'{int(P[i]["date"][5:7])}/{int(P[i]["date"][8:10])}'
    yrs = round(len(P) / 252)
    rec = "지난 기록이 없습니다." if not a_["n"] else (
        f'지난 {yrs}년 {CD["asset"]}에서 결과까지 나온 {a_["n"]}번 가운데 10거래일 뒤 더 높았던 경우는 {a_["up"]}%(중앙값 {a_["med"]:+.1f}%). '
        f'아무 날이나 골랐을 때는 {b_["up"]}%({b_["med"]:+.1f}%)입니다.' + (" 횟수가 적어 참고만 할 수준입니다." if a_["n"] < 30 else ""))
    return (f'<div class="lesson">{schematic(k)}<div style="display:grid;gap:6px"><h3><span class="no">{no}</span>{E(name)}</h3>'
            f'<p class="f">나온 날: {", ".join(md(i) for i in near)}. {E(CD.get("notes", {}).get(k, ""))}</p>'
            f'<p class="bk">{E(book)}</p><p class="rec">{E(rec)}</p></div></div>')


lessons = "".join(lesson(no, *f) for no, f in enumerate(FOUND, 1)) or '<p class="na">이번 기간엔 교재 패턴 없음</p>'

# ---------- 분위기 요인 ----------
def spark(series):
    if not series:
        return ""
    v = [s[1] for s in series][-90:]
    W, H, p = 300, 60, 4
    lo, hi = min(v), max(v); hi = hi if hi > lo else lo + 1
    X = lambda i: p + (W - 2 * p) * i / (len(v) - 1)
    Y = lambda x: p + (H - 2 * p) * (hi - x) / (hi - lo)
    pts = " ".join(f"{X(i):.1f},{Y(x):.1f}" for i, x in enumerate(v))
    return (f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" role="img" aria-label="최근 90거래일 추이">'
            f'<polyline points="{pts}" class="sp" vector-effect="non-scaling-stroke"/><circle cx="{X(len(v)-1):.1f}" cy="{Y(v[-1]):.1f}" r="3" class="spd"/></svg>')

def tagcls(t):
    return "r" if "불리" in t and "덜" not in t else ("b" if "유리" in t or "덜" in t else "m")

drivers = "".join(
    f'<div class="drv"><div class="hd"><b>{E(d["name"])}</b><span class="num">{E(d["now"])}</span></div>'
    f'{spark(DRV.get(d["key"], []))}<span class="tag {d.get("tone") or tagcls(d["dir"])}">{E(D["mood"]["tag_prefix"])} {E(d["dir"])}</span><p>{E(d["text"])}</p></div>'
    for d in D["mood"]["drivers"])
cal = "".join(f'<div><span class="d">{E(c["date"])}</span><span class="e"><b>{E(c["event"])}</b><span>{E(c["why"])}</span></span><span class="s">{E(c["sure"])}</span></div>' for c in D["calendar"])
foot = "".join(f"<p>{E(f)}</p>" for f in D["foot"])
calls = "".join(f'<div><span>{E(c["k"])}</span><b class="{ {"강세": "g", "약세": "rr"}.get(c.get("tone"), "w") }">{E(c["v"])}</b><p>{E(c["p"])}</p></div>' for c in D.get("calls", []))
cap = D["overlay_cap"]

fund = D.get("fundamentals_html", "")
t = D["thermo"]
rep = {
    "{{TITLE}}": D["title"], "{{ASSET}}": D["asset"], "{{ASOF}}": D["asof"], "{{PRICE}}": D["price"]["value"],
    "{{PRICE_UNIT}}": D["price"]["unit"], "{{PRICE_NOTE}}": D["price"]["note"], "{{HEADLINE}}": D["headline"],
    "{{LEDE}}": D["lede"], "{{THERMO_HOW}}": t["how"], "{{LONG}}": t["long"], "{{CHANGE}}": t["change"], "{{DIV_H}}": D["divergence"]["horizon"], "{{EXCLUDED}}": D.get("excluded_layer", ""),
    "{{DIV_TITLE}}": D["divergence"]["title"], "{{DIV_BODY}}": D["divergence"]["body"],
    "{{MOOD}}": D["mood"]["sentence"], "{{OVERLAY_CAP}}": cap, "{{OVERLAY_DESC}}": D["overlay_desc"], "{{OVERLAY_TITLE}}": D.get("overlay_title", "가격과 심리를 겹쳐 보기"),
    "{{CANDLE_DESC}}": CD["desc"], "{{LB}}": LBL["bull"], "{{LS}}": LBL["bear"], "{{END_B}}": LBL["end_bull"],
    "{{END_S}}": LBL["end_bear"], "{{SIDE_B}}": LBL["side_bull"], "{{SIDE_S}}": LBL["side_bear"],
}
html = open(a.template, encoding="utf-8").read()
for k, v in rep.items():
    html = html.replace(k, E(v))
for k, v in {"{{CANDLE_N}}": NB}.items():
    html = html.replace(k, str(v))
for k, v in {"{{GAUGE}}": gauge(), "{{LAYERS}}": layers, "{{MONEY_FIG}}": money_fig(), "{{OVERLAY_SVG}}": overlay_svg(), "{{CYCLE_SECTION}}": cycle_section(), "{{TIMELINE}}": timeline, "{{BULL}}": bull, "{{BEAR}}": bear, "{{FUNDAMENTALS}}": fund,
             "{{CANDLE_SVG}}": candle_svg(), "{{HERO_SVG}}": hero_svg(), "{{LESSONS}}": lessons, "{{DRIVERS}}": drivers, "{{CAL}}": cal, "{{FOOT}}": foot, "{{CALLS}}": calls}.items():
    html = html.replace(k, v)
assert "{{" not in html, html[html.index("{{"):html.index("{{") + 40]
open(a.out, "w", encoding="utf-8").write(html)
print("ok", a.out, len(html))
if D.get("asset_id"):
    M.save_history(D["date"], D["asset_id"], [dict(layer="온도계", pos=POS)] + [dict(l, layer=l["name"], n=l.get("n_num")) for l in D["layers"]])
