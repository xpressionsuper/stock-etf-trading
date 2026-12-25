"""배포 전 검사: 리포트를 다시 만들고, 하나라도 어긋나면 실패(종료 코드 1).

python scripts/gate.py XAUUSD 2027-01-02 [스크린샷 폴더]
python scripts/gate.py --test
"""
import csv, os, re, subprocess, sys, tempfile
from html import unescape
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import collect as C

# 순매수·순매도는 통계 이름이라 허용한다
BANNED = re.compile(r"(?<!순)매[수도](?!자)|진입|청산|손절|익절|목표가|손익비|체결|비중")
SECRET = re.compile(r"sk-ant-[\w-]{8,}|gh[pousr]_\w{20,}|github_pat_\w{20,}")
DESIGN = C.ROOT / "reports/html/_design"


def text(html):
    html = re.sub(r"<(style|script)\b.*?</\1>", " ", html, flags=re.S)
    attrs = " ".join(re.findall(r'(?:aria-label|title|alt)="([^"]*)"', html))
    return unescape(re.sub(r"<[^>]+>", " ", html) + " " + attrs)


def survey(rows):
    bad = []
    for r in rows:
        for w in ("pro", "retail"):
            v = [int(r[f"{w}_{k}"]) for k in ("bull", "neutral", "bear")]
            if not 98 <= sum(v) <= 102 or min(v) < 0 or int(r[w + "_n"]) <= 0: bad.append(f"설문 {r['date']} {w}: {v}")
    if [r["date"] for r in rows] != sorted({r["date"] for r in rows}): bad.append("설문 날짜가 순서대로가 아니거나 겹친다")
    return bad


def compare(d, t):
    """리포트에 적힌 온도계 숫자가 자료로 다시 계산한 값과 같은가."""
    a = [(p["pos"], p.get("prev")) for p in d["thermo"]["parts"]]; b = [(p["pos"], p["prev"]) for p in t["parts"]]
    return [] if a == b else [f"온도계 숫자가 계산과 다르다: 리포트 {a}, 계산 {b}"]


def main(asset, date, shots=None):
    f, a, bad = C.folder(asset, date), C.ASSETS[asset], []
    d = C.read(f / "data.json"); t = C.thermo(asset, date)
    rel = lambda p: str(p.relative_to(C.ROOT))
    if (d.get("asset_id"), d.get("date")) != (asset, date): bad.append(f"asset_id·date가 {asset}·{date}가 아니다")
    bad += compare(d, t)
    if asset == "XAUUSD": bad += survey(list(csv.DictReader(open(C.SV / "kitco_gold.csv", encoding="utf-8"))))
    if asset == "SPX" and not C.read(f / "crowd.json").get("compare"): bad.append("나스닥 비교선(crowd.json compare)이 없다")
    out = C.ROOT / "reports/html" / f"{a['ticker']}_sentiment_{date}.html"
    cmd = [sys.executable, "-X", "utf8", str(DESIGN / "gen_sentiment.py"), "--data", rel(f / "data.json"), "--prices", rel(f / "prices.json"),
           "--crowd", rel(f / "crowd.json"), "--drivers", rel(f / "drivers.json"), "--out", rel(out)]
    if asset in ("XAUUSD", "SPX"): cmd += ["--cot", rel(f / "cot.json")]
    r = subprocess.run(cmd, cwd=C.ROOT, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.exit("생성기 실패:\n" + r.stderr[-1500:])
    html = out.read_text(encoding="utf-8"); body = text(html)
    bad += [f"금지 표현 '{m.group()}': …{body[max(0, m.start() - 20):m.end() + 20].strip()}…" for m in BANNED.finditer(body)]
    tpl = (DESIGN / "sentiment_template.html").read_text(encoding="utf-8")
    if html.count("<script") != tpl.count("<script") or re.search(r"<iframe|javascript:|\son\w+=", re.sub(r"<script.*?</script>", "", html, flags=re.S)):
        bad.append("허용되지 않은 스크립트가 들어 있다")
    for p in [out, *C.SV.glob("*.csv"), *f.glob("*")]:
        s = p.read_text(encoding="utf-8", errors="replace")
        if SECRET.search(s) or any(v and len(v) > 12 and v in s for k, v in os.environ.items() if k.endswith(("_TOKEN", "_KEY"))): bad.append(f"열쇠로 보이는 글자: {p.name}")
    r = subprocess.run([sys.executable, "-X", "utf8", str(DESIGN / "render_full.py"), str(out), shots or tempfile.mkdtemp()], capture_output=True, text=True, encoding="utf-8")
    print(r.stdout)
    if r.returncode: bad.append("화면 점검 실패(가로 넘침 또는 콘솔 에러) " + r.stderr[-600:])
    print("\n".join("실패: " + b for b in bad) or f"통과: {rel(out)} · 온도계 {t['prev']} → {t['pos']}")
    return 1 if bad else 0


def test():
    hit = lambda s: [m.group() for m in BANNED.finditer(s)]
    assert not hit("외국인 순매도 9일, 순매수 전환, 매도자 우위") and hit("지금 매수 구간, 목표가 5,000") == ["매수", "목표가"]
    assert "금지" in text('<p aria-label="금지">x</p><style>매수</style>') and not hit(text("<style>매수</style>"))
    ok = dict(date="2026-12-18", pro_n="13", pro_bull="23", pro_neutral="46", pro_bear="31", retail_n="190", retail_bull="38", retail_neutral="23", retail_bear="38")
    assert not survey([ok]) and survey([dict(ok, pro_neutral="36")]) and survey([ok, ok])
    d = dict(thermo=dict(parts=[dict(pos=12, prev=43)]))
    assert not compare(d, dict(parts=[dict(pos=12, prev=43)])) and compare(d, dict(parts=[dict(pos=13, prev=43)]))
    assert SECRET.search("sk-ant-oat01-abcdefgh")
    print("ok")


if __name__ == "__main__":
    test() if sys.argv[1:] == ["--test"] else sys.exit(main(*sys.argv[1:]))
