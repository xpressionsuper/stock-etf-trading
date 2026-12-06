# Stock & ETF Trading Practice

이 폴더는 주식/ETF 트레이딩 연습(페이퍼 트레이딩) 전용이다. 아래 규칙은 이 폴더 안에서만 적용된다.

## 자동 발동 규칙

이 폴더에서 주식/ETF 관련 분석/매매 요청이 들어오면, 스킬 이름을 언급하지 않아도
Plan → Trade → Record 루프 순서대로 아래 스킬을 자동으로 검토·실행한다.

1. **macro-regime-detector** — 매크로 국면 판정 (Concentration/Broadening/Contraction/Inflationary/Transitional).
   개별 종목도 시장 전체 국면(집중/확산/수축 등)에 영향을 받으므로 항상 첫 단계로 실행한다.
   실행: `py "C:/Users/xpres/.claude/skills/macro-regime-detector/scripts/macro_regime_detector.py" --output-dir reports/`
   **FMP_API_KEY 필요** — 아래 "API 키" 절 참고.

2. **technical-analyst** — 주간 차트(이미지 업로드 또는 데이터 기반)로 추세·지지저항·이동평균선·거래량·
   패턴·시나리오 확률을 분석한다. 차트 이미지가 있으면 이 스킬부터, 없으면 1번 다음으로 실행.
   개별 종목/ETF 모두 동일한 프레임워크로 분석 가능.
   - **캔들·이평선 패턴 참조서로 `notes/chart_bulkkotgi_notes.md`를 반드시 적극 활용한다.** 차트 분석 시
     7대 지지캔들, 해머/도지/비석형 등 캔들 신호와 5·20·60·120일선 돌파 기법(520, 한방520, 골드돌파,
     5선심터, 다이아몬드, UFO, 이격축소, 권역축대, 120돌림 등), 구간별 매매 지도(바닥/중기/추세/고점권)를
     찾아 적용 가능한 패턴을 식별하고, 리포트에 "적용 패턴: <기법명> (근거: 캔들 + 이평선 돌파 + 거래량)"
     형식으로 명시한다. 핵심 원칙 6가지(기준선 설정 → 돌파·지지·재돌파 → 거래량 동반 → 이평 기울기 →
     5일선 이탈 손절 → 단타는 당일청산)는 매매 판단의 기본 체크리스트로 쓴다.

3. **(선택) 종목 스크리닝 스킬** — 특정 종목이 아직 정해지지 않고 "찾아달라"는 요청이면
   `canslim-screener`, `vcp-screener`, `pead-screener`, `dividend-growth-pullback-screener` 등
   목적에 맞는 스크리너를 먼저 실행해 후보를 뽑은 뒤 2번으로 이어간다.

3-E. **(조건부) 실적 이벤트 점검** — 최근 10일 안에 실적이 나왔거나 2주 안에 실적 발표가 있으면
   반드시 실행한다 (무료 FMP 키로 동작 확인, 2026-10-31).
   - 실적이 이미 나왔으면 **earnings-trade-analyzer**로 실적 후 갭을 5요소(갭 크기·실적 전 추세·거래량·
     MA200·MA50) A~D 등급으로 매긴다. 시장 전체 스캔이므로 호출 수를 줄이려고 `--as-of <최근 거래일>
     --lookback-days 3 --min-market-cap <대상 시총보다 약간 작게> --max-api-calls 40`으로 범위를 좁히고,
     결과에서 해당 티커만 뽑는다. 클래스 주식(GOOG 등)이 무료 플랜에서 막히면 GOOGL처럼 같은 회사의
     다른 클래스로 대체하고 리포트에 각주를 단다.
   - 실적이 다가오면 **earnings-calendar** (`fetch_earnings_fmp.py START END`)로 날짜를 확인하고, 발표 전
     진입은 가설의 kill criteria와 사이징에 반영한다.
   - 갭 원인 뉴스는 **market-news-analyst** 기준으로 당일 기사를 확인한다. 확인하지 못하면 리포트에 "미확인"으로 남긴다.

3-S. **최근 30일 여론 점검 (last30days, 매번 실행)** — 모든 종목·ETF·원자재 분석에서 2번 다음에 반드시 실행한다.
   가격만으로는 안 보이는 원인(뉴스 촉매)과 군중 심리(투매·과열·피로)를 확인해 4번 가설의 근거로 쓴다.
   - 스킬 절차(SKILL.md와 runtime·research-runbook·synthesis 참조 문서)를 그대로 따른다. 계획 파일(`--plan`),
     Reddit 커뮤니티 지정(종목 전용 서브레딧은 `--dedicated-subreddits`), 웹 기사 보충 검색 2~3개,
     저장 파일에 `## WebSearch Supplemental Results` 덧붙이기까지 생략하지 않는다.
   - 실행 환경(2026-11-07 설정): Python은 `C:/Program Files/Python314/python.exe`, 저장 위치 `~/Documents/Last30Days`.
     초기 설정은 끝났다(SETUP_COMPLETE). 브라우저 쿠키 사용 동의는 받았지만 X 쿠키를 찾지 못해 X는 빠지고,
     ScrapeCreators 키가 없어 TikTok·Instagram도 빠진다. 사용 가능한 소스는 `--diagnose`로 매번 확인한다.
   - Polymarket 확률은 어느 가격 구간인지 데이터에 표시되지 않으면 판단 근거로 쓰지 않고 각주에 그렇게 적는다.
   - 리포트에는 매크로 국면 다음에 **"최근 30일 여론" 섹션**을 넣는다: 시기별 흐름 3칸 → 실제 댓글 인용 3개
     (출처·추천 수 포함) → 강세 논리 / 약세 논리 → "매매에 주는 의미" 한 문단. 커뮤니티 의견은 사실이 아니라
     견해라는 점을 각주에 남긴다. 채팅 응답은 스킬 출력 형식(배지 → What I learned → KEY PATTERNS → 엔진 footer)으로
     여론 요약을 먼저 보여주고, 그다음 리포트 요약과 링크를 붙인다.

   - 뉴스 헤드라인 보강: `py -c "import yfinance as yf; [print(n) for n in yf.Ticker('TICKER').news[:15]]"`로
     최근 기사를 받아 커뮤니티 여론(last30days)과 언론 보도를 구분해 적는다. 별도 뉴스 스킬은 설치하지 않았다
     (staskh `news-sentiment`가 하는 일이 이 한 줄이라 2026-11-14 판단으로 생략).
     Yahoo가 막히면(`YFDataException: YAHOO! FINANCE IS CURRENTLY DOWN`, 2026-11-14 실제 발생) 뉴스는 웹 검색으로,
     가격 일봉은 FMP(`/stable/historical-price-eod/full`, 무료 키로 되는 종목만)로 대체하고 리포트 각주에 적는다.

3-F. **펀더멘털·밸류에이션 (개별 주식만, ETF·원자재는 생략)** — 가격이 싼지 비싼지, 사업이 좋아지는지 나빠지는지.
   - **stock-eval**로 실적 추세·마진·재무 건전성·밸류에이션(P/E, EV/EBITDA, 동종 대비)을 본다. 데이터는 yfinance
     재무제표(`Ticker.financials`, `.quarterly_financials`, `.info`)와 웹 검색으로 받고 출처·날짜를 적는다.
   - 적정가 범위는 **company-valuation**으로 낸다(아래 "확장 스킬 적용 계획" 참고, dcf-valuation은 보조).
   - **insider-trading**으로 최근 90일 임원 매수·매도(SEC Form 4)를 확인한다. 임원의 공개시장 매수는 강한 신호,
     정기 매도(10b5-1)는 약한 신호로 구분한다.

3-E 보강. **실적이 2주 안에 있으면 earnings-preview** (Anthropic 공식, 2026-11-14 설치) — 컨센서스(웹 검색),
   중요 지표 순위, 강세/기본/약세 시나리오별 예상 주가 반응, 옵션 내재 변동폭(yfinance 옵션 체인의
   ATM 스트래들 가격 ÷ 주가)을 정리한다. 이미 발표됐으면 기존대로 earnings-trade-analyzer를 쓴다.

3-B. **반대 논리 점검 (매번 실행)** — 결론을 내기 전에 일부러 반대편을 세운다.
   - 개별 주식: **bear-case** 스킬로 "사지 말아야 할 이유"를 만들고, 그중 근거가 확인된 것만 리포트에 남긴다.
     매도·보류 판단일 때는 반대로 강세 논리를 같은 강도로 점검한다.
   - ETF·원자재: 스킬 없이 3-S 약세/강세 논리와 매크로 결과로 반대 시나리오를 한 문단 쓴다.
   - 반대 논리마다 "이게 맞다면 어떤 가격·지표로 드러나는가"를 적어 무효화 조건으로 연결한다.

4. **판단 카드 (최종 결과물의 핵심)** — 사용자가 바로 매수·매도를 결정할 수 있게 아래를 빠짐없이 정한다.
   별도 스킬 없이 1~3-B 결과를 종합한다.
   - **결론 한 줄:** 매수 / 분할 매수 / 조건부 매수(가격 대기) / 보유 / 비중 축소 / 매도 중 하나와 확신도(높음·보통·낮음).
   - **신호 점수표:** 매크로 · 추세(기술) · 모멘텀 · 변동성·리스크 · 펀더멘털 · 밸류에이션 · 추정치 리비전 ·
     여론·뉴스 · 이벤트(실적 등) · 내부자 · 반대 논리 각 항목을 +1 / 0 / −1로 매기고 한 줄 근거를 단다(해당 없는 항목은 "해당 없음").
     합계는 참고용이고, 결론과 점수가 어긋나면 그 이유를 적는다.
   - **아직 안 산 사람:** 매수 가격(구간), 손절 가격, 1차·2차 목표 가격, 손익비, 주문을 취소할 조건과 기한.
   - **이미 보유한 사람:** 계속 보유 조건, 일부 익절 가격, 전량 매도 조건.
   - **판단을 바꿀 신호:** 위·아래 각 2~3개 (가격, 지표, 이벤트). **다음 점검일**(실적·FOMC 등 이벤트 기준).
   - 수량·리스크 금액 계산은 하지 않는다. 단, 손절 폭을 %로 적어 사용자가 직접 비중을 정할 수 있게 한다.

### 확장 스킬 적용 계획 (2026-12-06 설치)

세 출처에서 14개를 골라 설치했다(`npx skills add <owner/repo@skill> -g -y`, 실체는 `~/.agents/skills/`, `~/.claude/skills/`에
심볼릭 링크). 기존 루프 순서는 그대로 두고, 각 단계의 근거를 숫자로 보강하는 용도로 쓴다.

| 출처 | 설치한 스킬 | 성격 |
|---|---|---|
| himself65/finance-skills (별 3.6K, MIT) | yfinance-data, earnings-recap, estimate-analysis, company-valuation, stock-correlation, etf-premium | yfinance로 실제 숫자를 계산하는 실행형 |
| joellewis/finance_skills (별 280, MIT) | financial-statements, qualitative-valuation, historical-risk, volatility-modeling, commodities, finance-psychology | 분석 틀과 공식을 주는 지식형 (데이터는 직접 받음) |
| anthropics/financial-services (별 4.1만) | earnings-analysis, sector-overview (+ 기존 earnings-preview) | 증권사 리서치 형식 |

**단계별 적용**
- **0. 데이터 수집 (모든 분석 공통):** 가격·재무제표·옵션·애널리스트 추정·보유 현황은 **yfinance-data** 절차로 받는다.
  스킬 안의 명령은 `python3`로 적혀 있지만 이 PC에서는 `py`로 바꿔 실행한다. Yahoo 장애 시 3-S의 대체 경로를 따른다.
- **2. 기술적 분석 보강:**
  - **historical-risk:** 최근 1년 실현변동성, 최대 낙폭과 회복 기간, 하방 편차를 계산한다. 판단 카드의 손절 폭이
    일상적인 흔들림(예: 1~2 ATR, 20일 실현변동성) 안에 들어가서 너무 쉽게 털리는지 확인하는 데 쓴다.
  - **volatility-modeling:** 실현변동성과 옵션 내재변동성(주식은 ATM IV, 금은 GVZ, 지수는 VIX)을 비교한다.
    내재 > 실현이 크게 벌어지면 시장이 큰 움직임을 예상한다는 뜻이니 이벤트 리스크로 적는다.
  - **stock-correlation:** 함께 움직이는 종목·자산과 베타를 확인한다(개별 주식은 동종·공급망, 금은 은·달러·10년물).
    동반 하락 중인지, 혼자 약한지를 구분해 "업종 문제 vs 종목 문제"를 판단한다.
- **3-E. 실적 이벤트:**
  - 발표 전: 기존 **earnings-preview**(틀) + **estimate-analysis**(컨센서스 수치, 7/30/60/90일 추정치 상향·하향 흐름,
    추정치 분산)로 채운다. 추정치가 최근 하향 중이면 실적 전 진입 확신도를 낮춘다.
  - 발표 후: **earnings-recap**으로 EPS·매출 서프라이즈와 주가 반응을 먼저 보고, 갭 등급은 기존 earnings-trade-analyzer로 매긴다.
  - 실적이 판단의 핵심일 때만 **earnings-analysis**의 구성(서프라이즈 → 핵심 지표 → 추정치 변경 → 논리 수정)을 빌려 쓴다.
    이 스킬은 원래 8~12쪽 DOCX를 만드는데, 여기서는 HTML 리포트 섹션 하나로 줄인다.
- **3-F. 펀더멘털·밸류에이션 (개별 주식):** 아래 순서로 쓰고, **stock-eval**은 결과를 묶는 종합 틀로 유지한다.
  1. **financial-statements:** FCF(FCFF/FCFE), ROIC vs WACC, 마진 추세, DuPont ROE, 이익의 질(발생액·운전자본).
     "이익이 현금으로 뒷받침되는가"를 한 줄로 결론 낸다.
  2. **qualitative-valuation:** 해자(전환비용·네트워크 효과·브랜드·원가우위), 경영진 자본배분, 위험 신호.
  3. **company-valuation:** DCF + 동종 멀티플 (+ 사업부가 여럿이면 SOTP)을 섞어 적정가 범위와 WACC·영구성장률
     민감도를 낸다. 기존 dcf-valuation 대신 이것을 기본으로 쓰고, 현재가 대비 상승/하락 여력을 판단 카드
     "밸류에이션" 점수의 근거로 쓴다. 가정(성장률·마진·WACC)은 리포트에 그대로 적는다.
  4. **insider-trading**(기존)으로 내부자 거래를 확인한다.
  - 처음 다루는 종목이거나 업종 흐름이 판단에 중요하면 **sector-overview**로 업종 구조·경쟁 구도를 한 문단 덧붙인다.
- **ETF·원자재:**
  - ETF는 **etf-premium**으로 NAV 대비 프리미엄·할인을 확인한다. 레버리지·원자재·해외·채권 ETF는 괴리가
    크게 벌어질 수 있으니, 괴리가 크면 그 ETF 대신 기초자산을 기준으로 판단한다.
  - 원자재(금 등)와 원자재 ETF는 **commodities**로 선물 곡선(콘탱고/백워데이션), 롤 수익, 보관비,
    수급 요인을 점검한다. 현물·선물·ETF 가격이 왜 다른지 각주에 적을 때도 이 틀을 쓴다.
- **3-B. 반대 논리 + 편향 점검:** 반대 논리 다음에 **finance-psychology**로 내 판단의 편향을 점검한다.
  특히 ① 직전 계획이 손절된 직후의 복수 매매·과도한 신중함, ② 이전 리포트 가격에 대한 앵커링,
  ③ 여론과 같은 방향만 보는 확증 편향을 확인하고, 해당되면 판단 카드에 한 줄로 적는다.
- **4. 판단 카드 신호표에 두 줄 추가:** "변동성·리스크"(historical-risk·volatility-modeling 결과)와
  "추정치 리비전"(estimate-analysis, 개별 주식만). 둘 다 +1 / 0 / −1로 매긴다.

**검토했지만 설치하지 않은 것**
- himself65 `earnings-preview`: 이미 설치한 Anthropic `earnings-preview`와 이름이 같아 덮어쓰게 된다.
  숫자는 estimate-analysis로 보충한다. `sepa-strategy`는 기존 vcp-screener와 겹친다.
  `finance-sentiment`·`fintel-data`(유료 API 키), `tradingview-reader`(TradingView 데스크톱 필요),
  `stock-liquidity`(대형주 위주라 불필요)도 제외했다.
- joellewis `quantitative-valuation`(company-valuation과 겹침), `bet-sizing`(수량 계산 안 하기로 함),
  compliance·advisory-practice·client-operations·trading-operations 계열(자문사·증권사 업무용)은 제외했다.
- Anthropic `dcf-model`·`comps-analysis`·`initiating-coverage`: Excel·Word 산출물 중심이고 company-valuation으로 대신한다.

**쓰지 않는 단계 (2026-11-14 사용자 결정):** 예전 루프의 4~8단계인 `trade-hypothesis-ideator`(가설 카드),
`position-sizer`·`futures-position-sizer`(수량 계산), `pre-trade-discipline-gate`(진입 게이트),
`drawdown-circuit-breaker`(서킷브레이커), `trader-memory-core`(thesis 등록·추적)는 실행하지 않는다.
사용자가 특정 분석에서 직접 요청할 때만 쓴다. 기존 `state/theses/` 기록은 남겨두되 새로 등록하지 않는다.

## 참고: 이 폴더에서 쓰지 않는 것

- **cot-contrarian-detector**는 CFTC 선물시장(지수/금리/통화/원자재/암호화폐 등) 대형 투기 포지셔닝을
  다루는 스킬로, **개별 주식·ETF에는 적용되지 않는다** (CFTC COT 리포트 자체가 선물 시장만 다룸).
  이 폴더의 자동 루프에서는 기본적으로 제외한다. 단, 사용자가 지수선물(ES, NQ 등)이나 원자재
  ETF 기초자산처럼 COT 대상 선물시장을 직접 분석해달라고 명시하면 예외적으로 사용할 수 있다.

## 출력 형식 규칙

- 분석 결과(기술적 현황, 매수/매도/홀딩 판단, 향후 전망, 대응책 등)를 사용자에게 전달할 때는
  **항상 채팅 텍스트뿐 아니라 HTML 아티팩트로도 발행**한다 (Artifact 툴 사용).
  사용자가 나중에도 브라우저에서 다시 열어볼 수 있어야 하기 때문이다.
- 같은 세션에서 이어지는 업데이트는 새 아티팩트를 또 만들지 말고, 기존 아티팩트 URL을 `url` 파라미터로
  넘겨 같은 링크를 갱신한다.
- 아티팩트 작성 전 `artifact-design` 스킬을 먼저 로드해 분량에 맞는 디자인을 정한다.
- 리포트 본문(HTML)은 **한글로 작성**하고, 채팅 응답에 링크만 붙이는 것으로 끝내지 말고
  **`reports/html/` 폴더에도 같은 내용의 `.html` 파일로 저장**한다 (아티팩트와 로컬 파일 둘 다 유지).
  파일명 규칙: `<티커>_technical_YYYY-MM-DD.html` (예: `AAPL_technical_2026-08-11.html`).

### 리포트 디자인 과정 (매 리포트마다 수행)

밋밋한 기본 리포트로 끝내지 않는다. 아래 순서를 매번 따른다.

1. **빌드:** `artifact-design` 로드 → `impeccable` 스킬의 `bolder` 기준으로 처음부터 완성도 있게 만든다.
   기준 디자인은 `reports/html/_design/`의 템플릿(`report_template.html`)과 생성기(`gen_report.py`)다.
   새 종목은 이 구조를 재사용하고 수치·문구만 바꾼다. 데이터 차트(SVG)는 반드시 실제 가격 데이터로
   생성기에서 그린다 — 손으로 좌표를 찍지 않는다.
   - 구성: 어두운 히어로 밴드(판단 헤드라인 + 현재가 + 주석 달린 대형 차트, 마우스·←/→ 키로 날짜별 종가) →
     지금/진입 조건/무효화 3칸 → 판단 본문 + 보유자 대응 → 기술적 현황 + 실제 축척 **가격 사다리**
     (리스크 -1R / 보상 +nR 구간) → 매크로 게이지(현재 vs 직전 점수) + 구성요소 막대 → 최근 30일 여론(last30days) →
     (개별 주식) 펀더멘털·밸류에이션 + 내부자 → 반대 논리(3-B) → 시나리오 확률 분할 막대(하락→상승 순) →
     **판단 카드**(결론 + 신호 점수표 + 신규/보유자 대응 + 판단을 바꿀 신호 + 다음 점검일) → 분석 단계 요약 → 각주.
     판단 카드의 결론은 히어로의 지금/진입 조건/무효화 3칸과 일치시킨다.
     가설 표, 페이퍼 주문표, 8단계 점검 루프 섹션은 더 이상 넣지 않는다.
   - 서체: 제목 Nanum Myeongjo, 본문 IBM Plex Sans KR, 숫자 IBM Plex Mono(한글에는 모노 금지).
     `word-break: keep-all`로 한글 단어가 쪼개지지 않게 한다. 라이트/다크 둘 다 토큰으로 정의.
   - 금지: 헤딩 위 eyebrow 라벨, 카드 왼쪽 두꺼운 색 띠, 그라디언트 텍스트, 이모지 아이콘.
2. **다듬기(polish):** `impeccable`의 `polish` 기준으로 점검한다. Edge(playwright, `executable_path`
   = msedge.exe)로 데스크톱 1280 라이트·다크, 태블릿 820, 폰 390을 렌더링해 확인한다:
   가로 넘침 0, 콘솔 에러 0, 라벨 겹침·잘림 없음, 폰에서 히어로 차트는 최신 구간(오른쪽 끝)이 보이게.
   (`py reports/html/_design/render_check.py <html> <출력폴더>` 로 스크린샷·콘솔 에러·820px 넘침을 한 번에 확인)
   그다음 `impeccable detect --json`을 한 번 돌린다 (라이트/다크 토큰을 섞어 계산한 대비 경고는 오탐).
3. **발행:** 문제를 고친 뒤 같은 파일 경로로 아티팩트를 갱신하고 `reports/html/`에 저장한다.
4. **GitHub Pages 배포 (폰 웹 확인용):** macro-dashboard와 같은 방식이다. 리포트를 저장하면 바로
   `git add reports/ state/ && git commit && git push`까지 한다 (`.env`는 `.gitignore`로 제외, 커밋 전
   FMP 키 문자열이 어떤 파일에도 없는지 확인). push하면 `.github/workflows/pages.yml`이 `scripts/build_site.py`로
   목록 페이지(index.html)를 만들고 Pages에 배포한다. 아티팩트용 본문에는 head가 없어서 빌더가 doctype·viewport
   골격을 씌운다. 배포 주소: https://xpressionsuper.github.io/stock-etf-trading/ (저장소는 공개 — 리포트 내용은 누구나 볼 수 있다).
   리모트 컨트롤로 분석한 경우에도 같은 절차로 push하고, 답변 끝에 해당 리포트의 Pages 링크를 붙인다.

## 기본 페이퍼 계좌 설정 (매번 되묻지 않음)

- **기본 계좌 규모: $100,000 (가상 자본금)**, 기본 수단: **개별 주식/ETF 현물**.
  사용자가 특정 세션에서 다른 금액/수단을 명시하면 그 값을 그 대화 동안 사용하되, 별도 언급이
  없으면 항상 이 기본값으로 되돌아간다 — 계좌 규모나 배분을 매번 묻지 않는다.
  지수/원자재 선물 계약을 직접 다뤄야 하는 상황(사용자가 "선물로" 명시, 또는 ES/NQ 등 선물 티커
  자체를 요청)에서는 futures-position-sizer로 전환하고, 표준 계약 스펙을 그대로 사용한다.
- 여러 종목을 동시에 다룰 경우, 포트폴리오 총 리스크(6~8% 이내)를 넘지 않는 선에서 종목별 배분을
  알아서 정하고 진행한다 — 배분 비율을 사용자에게 확인받지 않는다.
- 리스크는 항상 1% 기본, 필요해도 2% 초과 금지 — 이 상한 자체는 계속 지키되, 1~2% 범위 안에서의
  계산은 되묻지 않고 바로 진행한다. 사용자가 2%를 넘는 리스크를 명시적으로 요청할 때만 확인 질문을 한다.
- ETF 실시간 시세를 API로 못 가져오면(무료 플랜 제한 등) 근사치로 환산해 진행하고, 그 사실을
  리포트에 각주로 남긴다 — 되묻지 않는다.

## 사용 원칙

- "이 종목 지금 어때", "진입해도 될까" 같은 모호한 질문에도 되묻지 않고 1 → 2 → (3·3-E 조건부) → 3-S →
  (3-F 개별 주식) → 3-B → 4 순서로 자동 실행한다. 기술적 판단만 궁금하다고 해도 매크로 국면(1번),
  여론(3-S), 반대 논리(3-B), 판단 카드(4번)는 포함한다. 사용자가 특정 단계 결과를 원치 않는다고 명시적으로 말할 때만 그 단계를 생략한다.
- 리스크 관련 사용자 지시(예: "리스크 20%로")가 스킬 기본 원칙(1~2%)을 벗어나면, 계산 전에 반드시 확인 질문을 한다. 그 외 계좌 규모/배분/수단 관련 세부사항은 위 "기본 페이퍼 계좌 설정"을 따라 알아서 정하고 진행한다.
- 이 폴더는 페이퍼 트레이딩 연습 목적이 기본값이다. 실계좌 실주문을 의미하는 표현이 없으면 페이퍼 트레이딩으로 간주하고 매번 명시한다.
- 이 폴더 밖에서는 이 규칙을 적용하지 않는다.
- 리포트/가설 상태는 각 스킬의 `reports/`, `state/theses/` 경로에 남기고, 이 폴더에는 최종 요약 문서만 보관한다.
- 여러 종목을 동시에 다룰 경우, 트레이드 기록(`state/theses/`)은 티커별로 별도 thesis로 등록해 구분한다.

## 스킬 출처와 업데이트

- 트레이딩 스킬 대부분은 `tradermonty/claude-trading-skills`에서 왔다 (`~/.claude/skills/`).
  2026-10-31에 원본 저장소 최신 버전(c9b8419)으로 52개를 업데이트했다. 이전 버전 백업은
  `~/.claude/skills-backup-2026-10-31/`에 있다 (교체 목록: `_updated_list.txt`).
- 업데이트할 때는 줄바꿈(CRLF) 차이를 무시하고(`diff --strip-trailing-cr`) 실제로 바뀐 스킬만 교체한다.
  스킬 폴더 안의 `state/`·`reports/`는 로컬 데이터이므로 교체 후 반드시 복원한다.
  교체 뒤에는 `requirements.txt`의 새 의존성(예: `pandas-market-calendars==5.2.2`, `jsonschema`)을 설치하고
  루프 1·4·5·6·7·8단계를 한 번씩 실행해 정상 동작을 확인한다.
- 매크로 스킬은 옛 FMP v3 엔드포인트에서 "Legacy Endpoint" 오류를 출력하지만, 다른 경로로 데이터를 받아 정상 계산한다. 무시해도 된다.

## API 키

`macro-regime-detector`는 FMP(Financial Modeling Prep) 무료 API 키가 필요하다.
`.env` 파일에 아래처럼 채워넣는다 (커밋 금지):

```
FMP_API_KEY=your_key_here
```

일부 스크리너/펀더멘털 스킬(`canslim-screener`, `earnings-calendar`, `institutional-flow-tracker` 등)도
동일한 FMP 키를 사용하며, 엔드포인트에 따라 무료 티어로 부족할 수 있다 — 402/403 에러가 나면 해당
엔드포인트가 유료 플랜 전용인지 확인한다.
- 2026-11-14 추가 설치: `anthropics/financial-services@earnings-preview` (`npx skills add ... -g -y`, 실체는
  `~/.agents/skills/earnings-preview`, `~/.claude/skills/`에 심볼릭 링크). 이미 있던 `stock-eval`, `bear-case`,
  `dcf-valuation`, `insider-trading`과 조합해 3-F·3-B·3-E 단계에 쓴다.
