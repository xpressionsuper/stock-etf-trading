"""전체 페이지 점검: py render_full.py <html> <출력폴더> — 1280 라이트·다크, 820, 390 스크린샷 + 콘솔 에러 + 가로 넘침."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"; bad = 0
src = Path(sys.argv[1]).read_text(encoding="utf-8"); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
page = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><style>body{margin:0}</style></head><body>' + src + '</body></html>'
with sync_playwright() as p:
    b = p.chromium.launch(**({"executable_path": EDGE} if Path(EDGE).exists() else {}))  # GitHub 서버에는 Edge 대신 Chromium
    for w, name, scheme in [(1280, "d-light", "light"), (1280, "d-dark", "dark"), (820, "tab", "light"), (390, "phone", "light")]:
        pg = b.new_page(viewport={"width": w, "height": 900}, color_scheme=scheme); errs = []
        pg.on("console", lambda m: m.type == "error" and errs.append(m.text)); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.set_content(page); pg.wait_for_timeout(1500)
        pg.screenshot(path=str(out / f"{name}.png"), full_page=True)
        print(name, "scrollWidth", pg.evaluate("document.documentElement.scrollWidth"), "height", pg.evaluate("document.documentElement.scrollHeight"), "errors", errs)
        bad += bool(errs) or pg.evaluate("document.documentElement.scrollWidth") > w
    b.close()
sys.exit(1 if bad else 0)
