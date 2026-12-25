# Stock & ETF Trading Practice

이 폴더는 주식·ETF·원자재 시장 분석 전용이다. 아래 규칙은 이 폴더 안에서만 적용된다.

## 분석의 목적 (2026-12-13 사용자 결정으로 전면 개편)

사용자는 가격 판단(기술적 분석)을 스스로 한다. 이 폴더의 리포트는 **차트에 보이지 않는 것**을 보여준다:
**누가(개인·전문가·실제 돈·예측시장) 어느 쪽에 얼마나 기울어 있는지, 왜 그런지, 무슨 일이 있었고 무엇이 다가오는지.**
개별 주식이면 여기에 **펀더멘털(사업이 좋아지는지, 가격이 싼지 비싼지)**을 더한다.

### 쓰지 않는 표현 (리포트·채팅 모두)
매수·매도·진입·청산·손절·익절·체결·정리·주문·목표가·손익비·비중·R(리스크 배수)·"사라/팔아라/들어가라" 같은
행동 지시. 지지선·저항선·가격 수준선으로 "어디서 무엇을 하라"를 말하지 않는다.
무엇이 일어나고 있는지, 누가 어떻게 생각하는지만 서술한다. 판단은 사용자가 한다.

### 리포트에 넣지 않는 것
기술적 현황 목록, 가격 사다리, 매크로 점수·구성요소 막대, 향후 n주 시나리오와 확률, 판단 카드·신호 점수표,
지난 계획의 결과, 분석 단계 요약, 페이퍼 주문표. 수량·사이징·진입 게이트·서킷브레이커·thesis 등록
(`trade-hypothesis-ideator`, `position-sizer`, `futures-position-sizer`, `pre-trade-discipline-gate`,
`drawdown-circuit-breaker`, `trader-memory-core`, `sepa-strategy`)은 실행하지 않는다. 기존 `state/theses/` 기록은 그대로 둔다.

## 분석 순서 (요청이 오면 되묻지 않고 자동 실행)

0. **데이터 수집** — 가격·옵션·애널리스트·재무는 **yfinance-data** 절차(명령의 `python3`는 `py`로)로 받는다.
   Yahoo 장애(`YFDataException: YAHOO! FINANCE IS CURRENTLY DOWN`)면 가격은 FMP(`/stable/historical-price-eod/full`),
   뉴스는 웹 검색으로 대체하고 각주에 적는다. 원자재는 현물 종가를 보도(Bloomberg·Kitco 등)로 확인한다.
   선물(GC=F 등) 정산 시각과 현물 마감 시각이 달라 차이가 날 수 있으니 차트에 쓴 가격의 종류를 각주에 적는다.

1. **시장 분위기 (macro-regime-detector, 내부 참고용)** — 실행은 하되 점수·구성요소는 리포트에 싣지 않는다.
   `py "C:/Users/xpres/.claude/skills/macro-regime-detector/scripts/macro_regime_detector.py" --output-dir reports/`
   금은 TIP ETF 가격 대신 **10년 실질금리(FRED DFII10, `py metrics.py fred DFII10 <시작일> out.json`)**를 쓴다.
   환율은 한미 금리 차와 엔·위안과의 동행 정도(**stock-correlation**)를 넣는다. 원화 금은 KRX와 국제 시세의 웃돈을 날마다 기록해 추이로 보여준다.
   결과는 "지금 시장 분위기" 한 문장과, 이 자산에 영향을 주는 요인 2~3개(예: 금 → 실질금리·달러·주식시장,
   기술주 → 금리·AI 투자 흐름)를 **실제 추이선(최근 90일)과 함께 말로** 설명하는 데만 쓴다.
   요인 설명 틀: 금·실질금리는 **wealth-management:fixed-income-sovereign**(TIPS·실질금리),
   통화는 **wealth-management:currencies-and-fx**(금리 차이·금리평형·캐리).

2. **무슨 일이 있었나 (뉴스 타임라인)** — 지난 30일 주요 사건을 날짜순으로 정리한다. 사건마다 시장 반응과
   여론 변화를 한 줄씩. **market-news-analyst** 기준으로 당일 기사를 확인하고, 확인 못 한 원인은 "미확인".
   yfinance 뉴스(`yf.Ticker(T).news`)와 웹 검색을 쓴다.

3. **누가 어느 쪽인가 — 4개 층 심리 지도 (리포트의 핵심)** — 층마다 강세/중립/약세 비율(%)·표본 수·출처와
   **'평소 대비 위치'**(그 층 자신의 과거 기록 중 몇 번째 자리인지, 0=가장 약세, 50=평소, 100=가장 강세)를 낸다.
   계산은 `reports/html/_design/metrics.py`의 `rank()`. (2026-12-23 사용자 승인으로 개편)
   - **표본 규칙:** 그때그때 모은 글·댓글·코멘트는 **30건 미만이면 비율을 내지 않고** "표본 부족(n건)"이라고 적는다(생성기가 막는다).
     매번 같은 질문을 같은 방식으로 묻는 고정 패널(Kitco 월가 설문, 은행 전망 등)은 30명 미만이어도 비율을 내되 인원을 함께 적는다.
     과거 기록이 26회 미만인 층은 위치를 내지 않고 "비교 기준 없음"으로 둔다. 같은 설문을 두 번 세지 않는다. 개인 설문은 개인 층에만 넣는다.
   - **개인 투자자:** **last30days**를 스킬 절차 그대로 실행한다(`--plan`, 전용 서브레딧은 `--dedicated-subreddits`,
     웹 보충 검색 2~3개, 저장 파일에 `## WebSearch Supplemental Results` 덧붙이기). 그다음 저장된 원본 파일의
     Reddit·YouTube 글과 댓글을 **하나씩 강세/중립/약세로 분류**하고(Claude가 분류, 기준을 각주에 공개),
     ① 단순 개수 비율 ② 추천·좋아요 가중 비율을 둘 다 계산한다. 주(週) 단위로 나눠 변화도 본다.
     주제와 무관한 항목(코인 감정, 판매 사기, 수집품 자랑, 욕설·농담)은 제외하고 제외 수를 적는다. r/Gold처럼 원래 그 자산을
     좋아하는 모임은 절대 비율이 아니라 자기 과거와의 차이로만 읽는다.
   - **개인 투자자(금)의 주 지표는 Kitco 주간 설문(Main Street)**이다. 매주 금요일 기사 본문에서 인원과 비율을 읽어
     `state/surveys/kitco_gold.csv`에 한 줄 추가한다(기사는 curl로 열린다. 비율 합이 100이 아니면 인원으로 다시 계산).
     Reddit·YouTube는 분위기와 인용문을 전하는 보조 자료다. 참여 100표 미만인 주는 비교에서 뺀다.
     실행 환경: Python `C:/Program Files/Python314/python.exe`, 저장 위치 `~/Documents/Last30Days`, 설정 완료.
     X는 쿠키가 없어, TikTok·Instagram은 ScrapeCreators 키가 없어 빠진다. 소스는 `--diagnose`로 확인.
   - **전문가:** 금 단기는 Kitco 월가 설문(Wall Street), 장기는 은행 전망(연말 목표와 연평균을 섞지 않는다). 개별 주식은 yfinance `recommendations`(Strong Buy~Strong Sell 분포), 목표가 분포,
     **estimate-analysis**(최근 7/30/60/90일 추정치 상향·하향). 원자재·지수는 주요 은행 전망치 분포(웹 검색).
     전문가 층에서도 행동 단어 대신 "강세/중립/약세 시각"으로 옮겨 적는다.
   - **실제 돈:**
     - 선물이 있는 자산(금·은·원유·지수·통화 등): **CFTC 공식 API**(무료, FMP 불필요)로 투기 자금(Managed Money)
       롱·숏과 최근 8~12주 변화를 보고, **(롱−숏)/미결제약정의 최근 3년 내 위치**로 쏠림을 판단한다
       (금은 롱 84%가 평소 수준이다). `py metrics.py cot "GOLD - COMMODITY EXCHANGE%" cot.json`. 원 주소 예:
       `https://publicreporting.cftc.gov/resource/72hh-3qpy.json?$where=market_and_exchange_names like 'GOLD - COMMODITY EXCHANGE%'&$order=report_date_as_yyyy_mm_dd DESC&$limit=12`
       (필드 `m_money_positions_long_all`, `m_money_positions_short_all`, `open_interest_all`)
     - 옵션(긴장도 설명에만 쓰고 강세·약세 비율이나 온도계에는 넣지 않는다. 콜에는 헤지·분배금 거래가 섞인다): 풋/콜 비율(거래량·미결제약정, 가까운 만기 3개), 내재변동성(금 GVZ, 지수 VIX, 주식 ATM IV)의 1년 내 위치
       — **wealth-management:volatility-modeling** 틀로 "옵션 시장이 얼마나 겁먹었나"를 말로 옮긴다.
     - 개별 주식: 공매도는 **short-interest**(`shortPercentOfFloat`·days to cover), **insider-trading**(최근 90일
       임원 거래, 공개시장 거래와 10b5-1 정기 거래 구분), 기관 보유 변화는 **institutional-ownership**.
     - ETF: **etf-premium**으로 NAV 괴리, 가능하면 자금 유출입.
   - **예측시장:** Polymarket. 어느 가격 구간의 확률인지 확인될 때만 싣고, 아니면 각주에 "구간 미확인으로 제외".
   - **온도계(첫 화면):** 자산별로 **고정한 재료**의 '평소 대비 위치'를 같은 무게로 평균한다. 단기(앞으로 몇 주)만 담고,
     1년 뒤 시각은 그 아래 한 줄로 따로 적는다. 재료를 바꾸면 지난번과 비교하지 않고 각주에 적는다.

     | 자산 | 단기 온도계 재료(고정) |
     |---|---|
     | 금(XAU/USD) | Kitco 개인 설문 · Kitco 월가 설문 · CFTC 투기 자금 순롱/미결제약정(3년) |
     | 원달러 | 외국인 코스피 순매수 **금액**(20거래일 합) · 거주자 외화예금 증감 · 달러지수 선물 투기 자금(CFTC) |
     | 원화 금 | 금 온도계와 원달러 온도계를 나란히 두 개. 하나로 합치지 않는다 |
     | S&P 500 | AAII 개인 설문(3년) · CFTC 기관 운용사 순롱/(롱+숏)(3년, 만기 왜곡 때문에 미결제약정으로 나누지 않음) · 하이일드 회사채 가산금리(뒤집음, 3년). 나스닥은 같은 리포트 안 비교선으로만 |
     | 개별 주식 | 추정치 상향·하향(30일) · 공매도 비율 · 업종 ETF 대비 3개월 상대 수익률 |

     원달러·주식 재료는 과거 기록을 처음 모으는 날부터 쓴다. 기록이 모자라면 온도계를 비우고 층별 숫자만 보여준다.
   - **"말과 돈이 다른 곳":** **같은 기간을 보는 층끼리만** 비교하고 비교 기간을 적는다(1년 뒤 전망과 지난 열흘의 자금을 맞붙이지 않는다).
     뚜렷한 차이(위치 25 이상)가 없으면 "이번 주는 뚜렷한 엇갈림 없음"이라고 쓴다.
   - **기록:** 생성기가 층별 수치를 `state/sentiment_history.csv`에 자동으로 쌓는다. 온도계 아래 "지난번과 달라진 점"을 한 줄 적는다.

4. **심리 사이클 위치 (wealth-management:finance-psychology)** — 낙관 → 흥분 → 도취 → 불안 → 부정 → 공포 → 항복 → 낙담 → 희망 → 안도
   곡선 위에 지금 위치를 점으로 찍고, 근거가 된 실제 댓글 2~3개를 붙인다.

5. **양쪽 이야기** — 강세 논리와 약세 논리를 나란히(각 3개 안팎, 출처 링크). 각 논리 밑에 "무엇을 보면 어느 쪽이
   맞는지 드러나는가"를 **관찰 지표로만** 적는다(예: 10년물 금리, 투기 자금 순롱 변화). 개별 주식은 **bear-case**
   스킬로 약세 쪽을 세우고 근거가 확인된 것만 남긴다.

6. **(개별 주식만) 펀더멘털** — 판단 문구 없이 사실과 해석만.
   1. **wealth-management:financial-statements**: 매출·이익·마진 추세, FCF, ROIC vs WACC, 이익의 질(발생액·운전자본).
      "이익이 현금으로 뒷받침되는가" 한 줄.
   2. **wealth-management:qualitative-valuation**: 해자, 경영진 자본배분, 위험 신호.
   3. **company-valuation**: DCF + 동종 멀티플(+ 필요 시 SOTP)로 적정가치 범위와 민감도. 현재가가 그 범위의
      어디쯤인지만 말한다(가정은 그대로 공개). **stock-eval**은 이것들을 묶는 종합 틀.
   4. 실적이 2주 안이면 **equity-research:earnings-preview** + **estimate-analysis**(무엇이 발표될지, 시장 기대치.
      스킬이 내는 포지셔닝 노트·시나리오별 대응은 버린다), 10일 안에 이미 나왔으면 **earnings-recap**(서프라이즈와
      주가 반응). 처음 다루는 종목이면 **equity-research:sector-overview**로 업종 한 문단(보고서 전체가 아니라 한 문단만).
      실적일 확인은 **earnings-calendar**. 실적 전이면 옵션이 예상하는 변동폭(가까운 만기 등가격 콜+풋 가격 ÷ 주가)도 적는다.

7. **캔들 차트 분석 (그림 필수)** — `notes/chart_bulkkotgi_notes.md`의 기법을 코드로 옮긴
   `metrics.find()`가 최근 36봉에서 찾은 패턴을 **빠짐없이** 싣는다(골라 싣지 않는다). 패턴마다 과거 5년 횟수와 10거래일 뒤 결과를
   "아무 날이나 골랐을 때"와 나란히 적는다(생성기가 자동으로 씀). 장중의 덜 끝난 봉은 뺀다. 가격 자료는 5년치를 받는다.
   ① 실제 일봉 데이터로 그린 캔들 차트(최근 30~40봉, 해당 봉 강조, 이동평균선은 5일선과 20일선),
   ② 교재의 이상적인 모양을 그린 도식을 나란히 둔다. 설명은 "교재에서는 이 모양을 ~로 해석한다" 형태로만,
   행동 지시 없이. 해당하는 패턴이 없으면 섹션을 빼고 "이번 기간엔 교재 패턴 없음"이라고만 적는다.

8. **앞으로의 일정** — 다음 2~4주 동안 심리를 바꿀 수 있는 일정(FOMC, CPI, 고용, 실적, 옵션 만기 등).
   **economic-calendar-fetcher**, **catalyst-calendar**(단독 스킬. `equity-research:catalyst-calendar`는 여러 종목
   관리용이라 쓰지 않는다), 웹 검색.

참고 스킬: **stock-correlation**(무엇과 같이 움직이는지 — 요인 설명에 사용), **wealth-management:commodities**(원자재의
선물 곡선·현물/선물/ETF 가격 차이 설명), **wealth-management:historical-risk**(급락의 크기를 과거와 비교할 때),
**hormuz-strait**(원유·금에 중동 해상 운송 위험이 걸릴 때만). 종목이 정해지지 않은
"찾아달라" 요청이면 `canslim-screener`, `vcp-screener`, `pead-screener`, `dividend-growth-pullback-screener` 등을 먼저 쓴다.
`cot-contrarian-detector`는 FMP 유료 플랜이 필요하니 쓰지 않고, COT는 위 CFTC 공식 API로 직접 받는다.

## 리포트 구성과 디자인

- 파일명: `reports/html/<티커>_sentiment_YYYY-MM-DD.html`. 생성기·템플릿은 `reports/html/_design/`의
  `gen_sentiment.py` + `sentiment_template.html`(데이터 JSON 하나를 넣으면 페이지가 나옴). 새 종목은 이 구조를
  재사용하고 데이터 JSON만 바꾼다. 모든 차트는 실제 데이터로 생성기에서 그린다(손 좌표 금지).
- 섹션 순서:
  1. **첫 화면 — 남색 히어로 밴드(2026-12-13 사용자가 유지 요청):** 어두운 남색 그라디언트 배경에 한 줄 요약 헤드라인,
     오른쪽 큰 현재가와 그 아래 최근 30거래일 캔들(5일선·20일선), 요약 문단, 전체 강세↔약세 심리 온도계(평소 대비 위치 0~100, 지난번 값과 변화, 1년 뒤 시각 한 줄), 그 아래 **3칸 코멘트 줄**(개인 / 전문가 / 실제 돈을
     각각 굵은 한 줄 + 설명 한 줄로, 행동 지시 없이). data.json의 `calls`로 채운다.
  2. **누가 어느 쪽인가:** 4개 층(개인·전문가·실제 돈·예측시장) 비율 막대와 평소 대비 위치, 표본 수·출처. "말과 돈이 다른 곳" 강조. 선물 롱·숏은 0부터 시작하는 막대가 아니라 각각 확대한 선과 직전 보고서 대비 순롱 변화 막대로 그린다(2026-12-25 사용자 요청).
  3. **가격과 심리를 겹친 그림:** 최근 90일 가격선 + 주간 심리 온도계 추이 + 주요 뉴스 핀. 가격 수준선 없음.
  4. **심리 사이클 위치.**
  5. **무슨 일이 있었나:** 뉴스 타임라인.
  6. **양쪽 이야기:** 강세/약세 논리 + 관찰 지표.
  7. **(개별 주식) 펀더멘털.**
  8. **캔들 차트 분석:** 실제 캔들 + 교재 도식 + 과거 5년 실제 기록. (2026-12-13 사용자 지정 섹션 이름. 예전 이름 "캔들 교실"은 쓰지 않는다)
  9. **시장 분위기:** 한 문장 + 요인 2~3개 추이선. (2026-12-13 사용자 지정 섹션 이름. 예전 이름 "시장 분위기를 말로"는 쓰지 않는다)
  10. **앞으로의 일정.**
  11. **각주:** 데이터 출처, 분류 기준, 표본 수, 가격 종류.
- 디자인: 페이지 색은 예전 리포트 체계(청회색 바탕 #eef1f5, 남색 강조 #1f4f8a, 히어로 #0c1522~#13233a). 서체는 제목 Nanum Myeongjo, 본문 IBM Plex Sans KR, 숫자 IBM Plex Mono(한글엔 모노 금지),
  `word-break: keep-all`, 라이트/다크 토큰. 금지: 헤딩 위 eyebrow 라벨, 카드 왼쪽 두꺼운 색 띠, 그라디언트 텍스트, 이모지 아이콘.
- 점검: Edge(playwright, msedge.exe)로 1280 라이트·다크, 820, 390 렌더링 — 가로 넘침 0, 콘솔 에러 0,
  라벨 겹침·잘림 없음. `py reports/html/_design/render_check.py <html> <출력폴더>`(섹션 셀렉터가 없으면 전체 스크린샷).
- 발행: 아티팩트 도구로 게시(같은 세션·같은 자산이면 기존 링크 갱신). 게시 도구가 완전한 HTML을 요구하면
  doctype·head를 씌운 사본을 게시한다. 로컬 `reports/html/`에도 저장한다.
- 채팅 응답: last30days 스킬 출력 형식(배지 → What I learned → KEY PATTERNS → 엔진 footer)으로 여론 요약을
  먼저 보여주고, 그다음 리포트 핵심(심리 온도계 결과, 말과 돈이 다른 곳)과 링크를 붙인다. 행동 단어 금지.
- **GitHub Pages 배포:** 리포트를 저장하면 바로 `git add reports/ state/ && git commit && git push`
  (`.env` 제외, 커밋 전 FMP 키 문자열이 어떤 파일에도 없는지 확인). `.github/workflows/pages.yml`이
  `scripts/build_site.py`로 목록 페이지를 만들어 배포한다. 주소: https://xpressionsuper.github.io/stock-etf-trading/
  (저장소 공개). 답변 끝에 해당 리포트의 Pages 링크를 붙인다.

## 사용 원칙

- "이 종목 어때" 같은 모호한 요청에도 되묻지 않고 위 순서를 전부 실행한다. 사용자가 특정 섹션을 원치 않는다고
  명시할 때만 뺀다.
- 개별 주식이면 6번(펀더멘털)을 반드시 포함하고, ETF·원자재·지수·통화면 뺀다.
- 이 폴더 밖에서는 이 규칙을 적용하지 않는다.

## 설치된 확장 스킬 (참고)

(2026-12-20 기준)
- **JoelLewis/finance_skills** — Claude Code 플러그인(마켓플레이스 `finance-skills`). 스킬 이름 앞에 플러그인 이름이 붙는다.
  이 폴더에서 쓰는 것은 `wealth-management:` 아래 financial-statements, qualitative-valuation, historical-risk,
  volatility-modeling, commodities, finance-psychology, currencies-and-fx, fixed-income-sovereign.
  core·compliance·advisory-practice·trading-operations·client-operations·data-integration은 이 폴더와 무관.
- **anthropics/financial-services** — 플러그인(마켓플레이스 `claude-for-financial-services`): `financial-analysis`,
  `equity-research`. 이 폴더에서는 `equity-research:earnings-preview`, `equity-research:sector-overview`만 쓴다.
  financial-analysis의 유료 데이터 커넥터(FactSet·PitchBook 등)는 인증하지 않았다.
- **himself65/finance-skills** — 단독 스킬(`npx skills add himself65/finance-skills --skill <이름> -g -a claude-code -y`,
  실체 `~/.agents/skills/`). 마켓플레이스 이름이 JoelLewis와 같아 플러그인으로는 설치하지 않았다.
  쓰는 것: yfinance-data, earnings-recap, estimate-analysis, company-valuation, stock-correlation, etf-premium, hormuz-strait.
  설치돼 있지만 아직 못 쓰는 것: finance-sentiment(`ADANOS_API_KEY` 없음), fintel-data(`FINTEL_API_KEY` 없음, 유료).
- **tradingview MCP (2026-12-20 설치):** `uv`(winget `astral-sh.uv`) + 사용자 범위 MCP 서버 `tradingview`
  (`uvx --python 3.12 --from git+https://github.com/atilaahmettaner/tradingview-mcp@898ccd33… tradingmcp`).
  스킬 문서가 고정한 옛 커밋은 의존 패키지 `tradingview-screener`가 PyPI에서 삭제돼 설치되지 않아, 원본 1.0.0(12/6)으로
  고정했다. 1.0.0에는 도구가 13개뿐이라 **tradingview-mcp 스킬 문서의 TA 요약·거래소 스캔·선물 개요·stock_prices는 없다.**
  남은 것 중 쓰는 것: `stock_options_unusual_activity`(가까운 만기 4개 풋/콜 거래량과 거래량/미결제약정 비율이 큰 계약 —
  3번 "실제 돈" 층의 옵션 항목), `stock_options_chain`(행사가별 미결제약정 — "돈이 쌓인 자리" 그림), `yahoo_price`,
  `market_snapshot`, `stock_extended_hours`. `market_sentiment`·`financial_news`는 `MARKETAUX_API_TOKEN`이 없어 못 쓴다.
  행사가 집중은 관찰 자료로만 쓰고 "그 가격에서 무엇을 하라"로 옮기지 않는다. MCP 도구는 Claude Code 재시작 후 보인다.
- 트레이딩 스킬 대부분은 `tradermonty/claude-trading-skills`(`~/.claude/skills/`, 2026-10-31 c9b8419로 업데이트,
  백업 `~/.claude/skills-backup-2026-10-31/`). 업데이트 시 CRLF 차이 무시(`diff --strip-trailing-cr`), 스킬 폴더의
  `state/`·`reports/`는 복원. 매크로 스킬의 "Legacy Endpoint" 오류는 무시해도 된다.

## API 키

FMP 무료 키를 `.env`에 `FMP_API_KEY=...`로 둔다(커밋 금지). macro-regime-detector와 일부 스크리너가 쓴다.
402/403이면 유료 전용 엔드포인트인지 확인한다. CFTC·yfinance·last30days는 키가 필요 없다.

## 2026-12-13 운영 메모

- 첫 적용: `reports/html/GC_sentiment_2026-12-13.html` (데이터 `reports/gold/sent1213/`). 새 종목은 이 폴더 구조
  (data.json, prices, crowd.json, cot.json, drivers.json)를 복사해 채우고 `gen_sentiment.py`를 돌린다.
- 점검은 `py reports/html/_design/render_full.py <html> <출력폴더>`(전체 페이지 4종 스크린샷).
  impeccable detect의 대비 경고 중 라이트/다크 색을 섞어 계산한 것과 "#000000 on 다크 배경"은 오탐(실제 다크 렌더링 확인).
- 통화·선물 없는 자산(USD/KRW 등): data.json의 `labels`로 강세/약세를 "환율 상승/환율 하락"처럼 바꾼다(환율 상승 = 달러 강세·원화 약세).
  CFTC가 없으면 `divergence.money_split`(환율을 올리는 돈 vs 내리는 돈 두 칸)로 대신하고, 개인 표본이 없으면 층에
  `bull` 대신 `na` 문구를 넣는다(행동 지표: 달러예금·서학개미 순매수). 크라우드 비율이 없으면 `crowd.json` 구간에
  `pct`를 빼면 가격만 그린다(`overlay_title`로 제목 변경). 심리 사이클 근거가 없으면 `cycle`을 빼면 섹션이 사라진다.
  영어 Reddit에는 원화 이야기가 거의 없고 한국 커뮤니티는 수집이 안 되니, 개인 심리는 웹 보도의 행동 지표로 본다.
- last30days: Reddit 일반 검색이 403으로 막히면 `--dedicated-subreddits`만 남기고 다시 돌린다. YouTube는
  yt-dlp 형식 오류가 날 수 있다(2026-12-12 버전으로 올려도 발생) — 실패하면 직전 수집분을 쓰고 각주에 적는다.

## 2026-12-23 운영 메모

- 새 방식 첫 적용: `reports/html/GC_sentiment_2026-12-23.html` (데이터 `reports/gold/sent1223/`). 새 리포트는 이 폴더 구조를 복사한다.
  12/20 이전 data.json은 옛 형식이라 지금 생성기로 다시 만들 수 없다(필요하면 git에서 옛 생성기를 꺼내 쓴다).
- 온도계 재료와 과거 값 계산은 같은 폴더의 `build.py`가 한다. 숫자를 손으로 적지 않는다.
- FRED는 브라우저 흉내 헤더(Mozilla)를 쓰면 응답이 멈춘다. metrics.py가 쓰는 헤더를 그대로 둔다.
- 사실 문장(최고치·순위·"몇 주 만")은 저장된 자료로 계산해 확인한 뒤 쓴다. 은행 전망은 매번 새로 찾고 지난 리포트 숫자를 옮겨 오지 않는다.

## 주간 자동 실행 (2026-12-25)

- `.github/workflows/weekly.yml`이 매주 토요일 09:17 KST에 금·원달러·S&P 500 리포트를 GitHub 서버에서 만들고, `scripts/gate.py`를 통과한 것만 커밋·배포한다.
  PC는 꺼져 있어도 된다. 수동 실행: `gh workflow run weekly.yml -f publish=true`(false면 시험만).
- 자료 수집·온도계 계산 `scripts/collect.py`, 지시문 `scripts/weekly_prompt.md`, 스킬 설치(버전 고정) `scripts/install_skills.sh`.
- 봇이 main에 직접 커밋하므로 이 PC에서 작업하기 전에 `git pull`을 먼저 한다.
- 인증은 저장소 Secret `CLAUDE_CODE_OAUTH_TOKEN`. 만료되면 `claude setup-token`으로 새로 만들어 바꾼다.
