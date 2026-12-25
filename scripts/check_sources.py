"""GitHub 서버에서 데이터 사이트가 열리는지 확인한다. 상태 코드만이 아니라 본문에 있어야 할 글자까지 본다."""
import re, urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
CURL = "curl/8.0"  # FRED는 브라우저 헤더를 쓰면 멈춘다
KIT = "https://www.kitco.com/news/article/2026-12-18/wall-street-stampedes-sidelines-ahead-holidays-main-street-perfectly"
SRC = [  # 이름, 주소, 헤더, 본문에 있어야 할 정규식, 필수 여부
    ("Kitco 설문 기사", KIT, UA, r"Main Street", True),
    ("Kitco 뉴스 목록", "https://www.kitco.com/news/category/commodities/gold", UA, r"/news/article/20\d\d-", False),
    ("CFTC 금", "https://publicreporting.cftc.gov/resource/72hh-3qpy.json?$limit=1", CURL, r"m_money_positions_long_all", True),
    ("CFTC 금융선물(달러지수)", "https://publicreporting.cftc.gov/resource/gpe5-46if.json?$limit=1", CURL, r"lev_money_positions_long", True),
    ("FRED 실질금리", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFII10&cosd=2026-12-01", CURL, r"2026-12-\d\d,\d", True),
    ("Yahoo 금 선물", "https://query1.finance.yahoo.com/v8/finance/chart/GC=F?range=5d&interval=1d", UA, r'"close":\[', True),
    ("Yahoo 원달러", "https://query1.finance.yahoo.com/v8/finance/chart/KRW=X?range=5d&interval=1d", UA, r'"close":\[', True),
    ("금 현물 gold-api", "https://api.gold-api.com/price/XAU", CURL, r'"price"', True),
    ("Polymarket", "https://gamma-api.polymarket.com/public-search?q=gold", UA, r'"events"', False),
    ("한국은행 외국인 순매수", "https://ecos.bok.or.kr/api/StatisticSearch/sample/json/kr/1/10/802Y001/D/20261201/20261211/0030000", CURL, r"DATA_VALUE", True),
    ("한국은행", "https://www.bok.or.kr/portal/main/main.do", UA, r"<title", False),
    ("BEA", "https://www.bea.gov/news/2026/personal-income-and-outlays-november-2026", UA, r"PCE", False),
    ("AAII 설문", "https://www.aaii.com/sentimentsurvey/sent_results", UA, r"\d+\.\d%", True),
    ("FRED 회사채 가산금리", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAMLH0A0HYM2&cosd=2026-12-01", CURL, r"2026-12-\d\d,\d", True),
    ("Reddit", "https://www.reddit.com/r/Gold/new.json?limit=5", UA, r'"children"', False),
]

def check(s):
    name, url, ua, want, must = s
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua}), timeout=25) as r:
            body = r.read().decode("utf-8", "replace")
        ok, note = bool(re.search(want, body)), f"{r.status}, {len(body):,}자"
        if not ok: note += ", 필요한 내용 없음"
    except Exception as e:
        ok, note = False, f"{type(e).__name__}: {e}"[:120]
    print(f"{'열림' if ok else '막힘'} | {'필수' if must else '보조'} | {name} | {note}", flush=True)
    return ok or not must

if __name__ == "__main__":
    with ThreadPoolExecutor(8) as ex:
        raise SystemExit(0 if all(list(ex.map(check, SRC))) else 1)
