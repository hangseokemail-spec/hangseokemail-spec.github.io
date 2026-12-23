# 실적 레이더 코드 `core/radar/` (지휘 본부, 2026-12-08 시험판)

> **기본 모토(12/23 석스님)**: 판단하거나 고르거나 의견을 쓰기 전에 `core/future/MOTTO.md`를 읽는다. 어닝콜에서 고객의 행동이나 지출이 처음 바뀌었다는 말과 숫자를 찾는다. 카드의 칸과 숫자 규칙은 그대로다.

설계 기준: 드라이브 「07_실적레이더_설계문서_최종_20261206」 — 점(기업 카드)·선(밸류 체인)·면(산업 지도). 주문 O-hq-실적레이더.
**이 폴더에는 코드와 틀만 둔다.** 카드·인용·녹취록·결과는 비공개 seoks-ledger `radar/`(README 참고). 녹취록 수집·받는 자리는 `core/earnings/`(다른 작업 몫 — 여기서 고치지 않음).

| 파일 | 하는 일(전부 코드, AI 0) |
|---|---|
| `WATCH_NUMBERS.md` | 공시(8-K·10-Q·10-K)에서 꼭 챙길 숫자·문턱·메모·전달(12/8 석스님) — 숫자 칸을 더할 때 이 목록부터 |
| `sec_numbers.py` | SEC companyfacts(XBRL) → 분기 숫자 칸(매출·마진·EPS·설비투자·재고·채권·RPO, 전년·전 분기 대비). 4분기·누적 보고는 차이로 만듦 |
| `sec_docs.py` | 최근 실적 8-K(Item 2.02) 보도자료 원문과 10-K·10-Q·NT 10-Q 목록 → 작업 폴더(비공개) |
| `sec_ixbrl.py` | 10-Q·10-K 인라인 XBRL → 부문·지역 매출·10% 고객·단기 RPO / 8-K 보도자료 표 → 10-Q 전 매출·마진·EPS(12/9) |
| `watch_numbers.py` + `watch_numbers_test.py` | 공시 주목 숫자(WATCH_NUMBERS.md): 코드 숫자·가이던스 정규식 → 코드가 못 찾은 문장만 API(bucket earnings, 원문 대조 통과분만) → 문턱 최대 3개 → 비공개 `radar/memo/`·공개 `watch/notable.json`(회사 한 장 '이번 공시에서 눈에 띈 것'). 서버 `radar-watch`(12/9) |
| `verify_10k.py` | Gemini 등이 뽑은 10-K 고객·공급처 후보를 10-K 원문에서 이름으로 다시 찾아 '공시 35/15점'을 줌(못 찾으면 0) |
| `code_cards.py` | 어닝콜 카드가 없는 명부 회사(51~100위·실 핵심)를 SEC 분기 숫자 **코드 카드**로(12/9, 협의체 B1). `--fetch` → 공개 `code_cards.json`, `--patch-public radar/index.html`(화면 자료만 바꿔 app.html로 다시 그림), `v2_build.py`도 `apply()`로 같은 카드. 외국 상장(20-F·6-K)은 '분기 숫자 없음' 까닭, SEC 표가 200일 넘게 멈춘 회사는 대기로. 서버 `radar-code-cards`(매일 12:20) |
| `tenq_numbers.py` + `tenq_cards.py` + `tenq/` | **10-Q 정독 칸**(12/10 석스님 — 엔비디아부터): `tenq_numbers.py <티커> --cache <비공개 폴더>`가 10-Q 본문 XBRL·표에서 숫자·태그·쪽을 뽑아 `tenq/<키>.num.json`으로(원문 문장은 저장 안 함), 글은 `tenq/<키>.card.json`(숫자는 자리표 `{칸.때:모양}`만), `tenq_cards.py --check`가 손 숫자·쪽 검사, `apply()`를 `v2_build.py`·`code_cards.patch_public`이 불러 다음 빌드에도 남음. 우려 판정은 커짐·남음·풀림 셋. 새 분기 카드가 나오면 저절로 빠짐 |
| `review_plan.py` + `review_fields.json` + `REVIEW_PIPELINE.md` + `review/` | **검토 깊이 파이프라인**(12/11, 석스님 12/10 결정 ②③④): 8-K 2.02 감지(period/) → 시총 순위로 등급(1~15 Opus 배치·16~30 agy 정독·31~100 코드 + 걸린 칸만 API) → 단계별 일감 `review/jobs/<티커>-FY<fy>Q<fq>.json`. 회사마다 공식 자료 칸·고른 이유(1~30위), 비용은 장부 라벨 `<키>:<단계>`로 `review_plan.py cost` |
| `rebuild.py` + `events.py` | **공개 화면 다시 그리기**(12/11 석스님 "어닝콜 들어오면 뒤의 내용들 자연스럽게 다 업데이트"): 서버 `radar-rebuild`가 어닝콜 카드·공시 숫자가 바뀔 때마다 `v2_build.py` → 지키기(발표함 3곳 넘게 줄거나 어닝콜 카드가 빠지면 멈추고 hq 편지) → `radar/index.html` · `events.py`가 바뀌기 전·뒤를 비교해 `radar/updates.json`(첫 화면 '새로 들어온 분석' 달력, 종류 콜·정독·공시·숫자)과 `radar/handoff.json`(최근 30일 어닝콜 요지 묶음, 인용 없음 — 브리프·TOP100·석코노미가 읽음). `code_cards.patch_public`도 updates를 씀 |
| `build.py` | 카드 말 칸 + 숫자 + 가이던스 대비 + 주가 반응(공동 시세 자료 읽기) + 인용 원문 대조(정확 일치·위치·15단어) + 선 신뢰도 점수(공시35·상호20·반복20·강도15·최근10) + R1~R6 + 교차 기업 + 산업 온도계 + GPT 교차검증 일치율 + A·B 합 맞춤 → data.json |
| `chain.js` + `chains.json` + `chain-schema.md` + `chain-demo.html` | v2 실(밸류 체인)·관계도 부품(radar-chain, 12/8). 실 5개 정의(마디·회사·home), 실 전체·회사 실 띠·관계도(노출도) 그림과 제목 문장. 시험 쪽은 같은 폴더의 radar.json(비공개, 허브에 없음)을 읽음 |
| `render.py` + `preview.html` | data.json을 넣은 한 장짜리 시험판 화면(탭: 기업 카드·밸류 체인·산업 지도·관계도·과거 기록·합 맞춤). 인용이 들어가므로 공개 자리에 올리지 않음 |

시험판 한계(12/8): 컨센서스 칸 빈칸(발표 직전 예상치 고정 자료 없음 — 다음부터 `core/data/earnings_cal.json`), 온도계는 단순 산식(설계 5요소·8분기 표준화는 카드가 쌓인 뒤), 숫자는 서버 공동 풀(series:sec)이 마진·EPS를 갖추면 그쪽에서 읽도록 바꿈(O-hq-실적풀).

재료 더함(12/13, D-hq-2026-12-13-5): 지메일 **Earnings Whispers**(월요일 주간 실적 미리보기 — pm 소화 카드 `sender: ewhispers`, `use: ["radar"]`)는 핫이슈 후보가 아니라 **실적 레이더 일정·기대치 칸 대조 재료**다 — `core/data/earnings_cal.json`(Finnhub) 일정과 다르면 원천 일정을 먼저 믿고 차이만 적는다(숫자 옮겨 적지 않음).
