# facts.md — 위원 공통 사실 한 장 (2026-12-10 10:50 KST, B 실행기 의장이 저장소에서 확인)

위원은 이 장을 출발점으로 쓰고, 같은 조사를 되풀이하지 않는다. [추정]은 실측이 없어 어림한 값.

## 1. 지금 앱 셋의 구성
| 앱 | 자리 | 지금 구성(확인한 것) |
|---|---|---|
| 실적 레이더 | 공개판 `radar/index.html`(1.1MB 한 장, `core/radar/v2_build.py`·`v2/render.py`가 만듦), 원본·카드·녹취는 비공개 seoks-ledger `radar/` | 명부 `core/radar/universe.json`: TOP100 중 실에 집 있음 96 + 실 밖 4 + 100위 밖 실 핵심 35(상한 30, 5곳 초과). 어닝콜 카드가 있는 회사 49곳(`top100/data/radar_link.json` n=49). 카드 없는 회사는 SEC 분기 숫자 **코드 카드**(`code_cards.py`, 매일 12:20). 화면 탭: 기업 카드·밸류 체인·산업 지도·관계도·과거 기록·합 맞춤 |
| 레이더 코드(전부 코드, AI 0) | `core/radar/` | `sec_numbers.py`(companyfacts XBRL → 매출·마진·EPS·설비투자·재고·채권·RPO, 전년·전분기 대비) · `sec_docs.py`(8-K Item 2.02 보도자료·10-K/10-Q/NT 목록) · `sec_ixbrl.py`(인라인 XBRL → 부문·지역 매출·10% 고객·단기 RPO) · `watch_numbers.py`(공시 주목 숫자 — 코드 정규식 먼저, 못 찾은 문장만 API, 문턱 최대 3개, 서버 `radar-watch`) · `verify_10k.py`(고객·공급처 이름 원문 대조) · `tenq_numbers.py`+`tenq_cards.py`(**10-Q 정독 칸**, 12/10 엔비디아부터 — 숫자는 자리표 `{칸.때:모양}`, 원문 문장은 저장 안 함) |
| 의혹 장부의 씨앗 | `core/radar/tenq/NVDA-FY2027Q3.card.json` | 칸: verdict·**concerns(12개, 판정 커짐·남음·풀림 셋, 칸마다 q·a·next·cites)**·table·risk·next·next_when. 예: "숫자를 믿어도 되나(내부통제)", "매출이 외상으로 늘었나(매출채권·DSO)", "공급 약정 과다", "순환 거래", "고객 집중", "감가상각 수명" — 이미 석스님이 말한 '의혹이 풀렸나'의 틀이 한 회사에 있음 |
| 어닝콜 문답(비밀번호) | `core/radar/qa_api.py` → 서버 `seoks-radar-api`(127.0.0.1:8830) ← Pages 함수 `seoks.app/api/radar/*` | 문답 번호를 누르면 그때 Sonnet 풀이(시총 20위+8개사는 미리 내장), 한 번 만든 풀이는 저장. 비밀번호 → 서명 쿠키 1년. 12/9부터 설정(⚙)에 Claude API 키·모델을 서버 금고에 하나 두고 모든 기기 공용. 하루 300회 상한. **지금은 '정해진 문답 풀이'만 — 자유 질문(아무거나 묻기) 길은 없음** |
| 자료실 | `shelf/index.html` | 문 두 개: `/top100/`·`/guru13f/`(전략 실험실 링크는 따로 카드) |
| TOP100 | 공개 저장소 hangseokemail-spec/top100(화면 main, 자료 data 갈래), 작업 절차는 비공개 top100-work(`doc/실적갱신_절차.md` — 이번 세션은 못 읽음) | 100곳 목록 + **상세 분석 70곳(시총 50위는 50곳 모두, 51~100위 20곳)**. 상세 분석 작성일: 11/24 49곳, 11/25~28 19곳, 12/3·12/10 각 1곳(AVGO FY26 4Q가 12/10). 기업 화면 탭 13개: 대시보드·기업 이해·성장 동력·Moat vs Risk·실적·가이던스·매출 구성·재무·자본배분·**경쟁사 비교·밸류에이션·시장의 시선·주가 흐름·향후 일정**·출처·용어(굵은 5개가 이번에 뺄 대상) |
| TOP100 회사 자료 칸 | `data/<티커>.json`(AVGO 108KB, 그중 일봉 bars 46KB) | verdict·points·kpis·consensus·biz(제품·고객·체인·돈 버는 법·현금 쓰임)·growth(backlog)·mvr(moat/risk 짝)·results(beat·surprise·guide·margin)·mix(부문·지역·집중도)·capital(자사주·약정)·comp·val·senti·tone·calendar·events·glossary·sources. 글자 수(시세 제외) AVGO 약 27,500자. 뺄 칸 크기: comp 1.2KB·val 1.0KB·senti 3.0KB·consensus 0.5KB·calendar 0.6KB·events 0.4KB |
| TOP100 분기 표시 | `meta.fq` 예 `FY26 4분기(2026.8~10월)`, `meta.fq_end`, `meta.next_earn` | **발표일 칸이 없음** — 레이더 `radar_link.json`에는 회사마다 `fq`("FY2026Q4")·`end`·`call`(어닝콜 날짜) 있음. 목록의 '분석' 꼬리표는 `REPORTS[t]` 유무만 봄(index.html 746줄) |
| TOP100 순위 | `top100.json` rows[].`rank`(스냅샷 고정 값) | 목록 첫 칸이 `r.rank` 그대로라 시총 외 다른 칸으로 정렬하면 숫자가 뒤섞임, 시총 정렬해도 스냅샷 뒤 시총 변동이 반영 안 됨(index.html 743·746줄) |
| 13F | 공개 저장소 hangseokemail-spec/guru13f, v2.0(12/8) | 수익률로 고른 구루 30곳의 13F 분기 매매, 첫 화면 결론+증거 카드 3장·확신 점수·장단기 동의·공개 뒤 주가·세 축·채점, TOP100 링크. 분기(2·5·8·11월 18일) 갱신 `pipeline/`. 자료 data/stats.json·firms/·stocks.json. 가판대에선 자료실 안 |

## 2. 이미 있는 자료(`core/data/CATALOG.md` — 다시 모으지 않는다)
- `series:sec` SEC 재무 965계열(capex·매출·영업현금·원가·재고·RPO·EPS·영업이익·순이익·매출총이익·희석주식수, 분기) — 화~토 06:42·평일 22:30.
- `companies:us_profile` 1,871곳 기본 정보(한글 소개 포함), `symbols:keys`(시총 100위 CIK), `finnhub:earnings_cal`(+14일 실적 일정, 장 전·후, 예상·실제), `pool:us_daily`·`pool:live`(주가 — 매일 코드).
- 어닝콜 녹취: `core/earnings/`(다른 작업 몫 — collect·import_drive·audit·watch) → 비공개 장부 `radar/calls_in/<id>.json`.
- 공식 자료가 아닌 것(이번에 레이더에서 빼야 할 재료): `fh_reco`(애널리스트 추천), `yf_est`(EPS 추정 추세), `reports:*`(증권사 리포트), `alpaca:news`, `fv_insider`(내부자 — Form 4라 SEC 공식이긴 함), `macro_more:us_short`, TOP100 `senti/`.

## 3. 비용 실측(근거 파일)
| 일 | 실측 | 근거 |
|---|---|---|
| 어닝콜 1건 → 레이더 카드(API, Sonnet 추출 + Opus 병목 판정) | **평균 0.126달러/건**(24건 3.03달러), 입력 약 2만 토큰(캐시 쓰기 1.7만)·출력 약 7천, 약 45초 | `core/radar/api/runs/2026-12/*card-*.json`, `last_run.json` |
| 공시 주목 숫자(watch, 코드 먼저 → 남은 문장만 API) | 평균 0.01달러/회사 | `runs/*watch-*` 11건 0.107달러 |
| 어닝콜 카드를 B 세션으로 | 녹취 1건 ≈ B 주간 사용량 3~4%(75KB 녹취 ≈ 5%) | `core/agents/CAPACITY.md` 12/8 |
| 54콜 문답 1,034줄 요지(B 세션 + 하위 8조) | B 15~20% | CAPACITY 12/8 |
| 리포트 1편 → 카드(세션) | 약 6만 토큰 | CAPACITY 12/8 |
| TOP100 상세 분석 1곳(처음 작성) | **실측 기록 없음** — 11/24 하루 49곳을 세션으로 씀. [추정] 산출물 글 약 2.7만 자(≈1.8~2만 출력 토큰) + 10-K·10-Q·보도자료 입력 10~20만 토큰 | `top100/data/AVGO.json` 크기에서 어림 |
| 10-Q 정독 카드(tenq, NVDA 1건) | 실측 기록 없음(12/10 첫 건, 세션) | `core/radar/tenq/` |
| API 단가(백만 토큰당 달러) | Opus 5.5 입 4·출 20·캐시 읽기 0.2 / Sonnet 5.5 입 2·출 10 / Haiku 입 0.1·출 0.5 / Fable(top) 입 10·출 50, 배치 절반 | `core/tools/claude_api.py` PRICES |
| API 예산 | 월 400달러(A 180·B 180·예비 40), `earnings` 칸 55달러/달(judge), `ask` 30달러/달, agent_exec 120달러/달 | `core/agents/api_budget.json`, COMPUTE_NOTICE |

## 4. 지켜야 할 운영 규칙(COMPUTE_NOTICE)
- 순서: 코드 → 구독 외부 연산(Antigravity 제미나이·GPT 12/20까지) → API → 세션. 규칙으로 되는 일은 전부 코드.
- 제미나이는 agy·채팅 통로만(Gemini API 금지). 협의체는 한 바퀴 + 의장 종합(AI끼리 되묻기 금지).
- 공개 저장소 — 녹취 원문·인용은 비공개 장부에만. 매수·매도 권유·보유 종목 언급 금지.
