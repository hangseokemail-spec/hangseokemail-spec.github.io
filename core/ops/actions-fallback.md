# 멈춘 깃허브 Actions 대신 돌리기 — 조사 (O-hq-5 첫 판, 2026-11-28 14:36~15:00 A 실행기)

> **2026-12-10 03:19 석스님 "액션 예비로 두자"** — 12/10 확인: Pages 배포가 Actions로 다시 성공(계정 표시 풀림). 시계·계산은 서버가 주, Actions는 서버가 멈출 때의 예비 길로만 둔다(정기 cron은 켜지 않음 — 다시 계정 표시가 걸리면 Pages까지 같이 멈추므로).


> 이 판은 **고쳐 쓰기 전 O-hq-5**(13:25판)로 한 조사다. 14:41 고쳐 쓴 판(서버 `core/runner/`, O-hq-7)은 다른 실행기가 맡았다 — 이 문서의 표·잰 시간·도구를 그쪽 `jobs.json`·`README.md`의 재료로 쓴다.
> 시험 환경: 계정 A 클라우드 작업 환경(프록시 경유, 이 저장소 9개 git 인증). 비밀값은 하나도 없음.

## 0. 먼저 알아야 할 것 — Pages·raw가 통째로 404
- 14:40 확인: `https://hangseokemail-spec.github.io/…` 전부 404, `raw.githubusercontent.com/hangseokemail-spec/…` 404, 로그인 안 한 `github.com/hangseokemail-spec/…`도 404. **로그인한 API(토큰)로는 읽힘**(공개 저장소가 '숨김' 상태).
- 그래서 Actions를 대신 돌려도 ① 화면은 안 보이고 ② 공개 주소로 다른 앱 자료를 읽는 코드가 조용히 실패한다: `core/model/engine.py`(풍향계 wind.json → 11/27 판정이 '값 없음'으로 밀림), `core/fresh/check.py`·`punctuality.py`(모든 앱 '읽기 실패').
- 이 판에서 고친 것: `core/tools/ghfetch.py` — 공개 주소가 안 열리면 같은 파일을 GitHub API(토큰 `GITHUB_TOKEN`/`GH_TOKEN`)로 읽는다. 위 세 파일이 이걸 쓴다. 시험: 신선도 감시가 9개 중 8 ok·TOP100 일봉 늦음을 바로 잡아냄, 모델 엔진이 11/27 판정(새 거래 2건)을 처리.
- 서버(core/runner)·Cloudflare로 옮겨도 공개 주소를 읽는 곳은 그대로 깨지므로 이 대비 길(또는 seoks.app 주소로 바꾸기)이 필요하다.

## 1. 워크플로 전부 (KST, 9개 저장소 — news·guru13f·top100-work는 워크플로 없음, etf-tracker는 폐간으로 꺼짐)
| 작업 | KST 시각 | 하는 일 | 비밀값 | 외부 주소 | 12/1 아침 꼭? | 여기서 시험 |
|---|---|---|---|---|---|---|
| hub/chart-daily | 화~토 06:35(본)·07:30(예비) | Picker 종가 판정·TOP10·사요 표시 | ANTHROPIC_API_KEY(선택 — 없으면 끝 단계만 건너뜀) | Yahoo query1 | **꼭** | ok — 시세 39초(544종목)+분석 112초 |
| hub/stock-data | 화~토 06:40, 월~금 16:50(국내), 일 07:10(전체) | Stock 시세·US 실적 | - | Yahoo q2, 네이버, FRED csv, stooq(막힘, 대체 있음) | **꼭** | ok — 50초(885종목 실패 0)+실적 3초 |
| hub/bridge-model | 화~토 07:25·09:15 | Bridge 모델 엔진(Alpha·Keel) | - | Yahoo, 풍향계 wind.json | **꼭** | ok 4초(ghfetch 고친 뒤) |
| hub/core-fresh | 화~토 06:45·07:40, 일 08:40, 평일 13:10·00:15·02:15 | 신선도 감시·정시 기록·재실행·이슈 | GITHUB_TOKEN | Pages·raw → API | 있으면 좋음 | ok 4초(ghfetch 뒤). 재실행(gh workflow run)·이슈는 Actions 없으면 무의미 |
| hub/core-decisions | 매일 07:35 + 푸시 | 판단 기록 검사·채점 | - | - | 미뤄도 됨 | 안 돌림 |
| hub/core-orders | 푸시 | 주문 index.json | - | - | 실행기가 직접 돌림 | 이 실행이 손으로 돌림 |
| hub/chart-live | 평일 21:11·22:41·00:11·02:41(이어 달리기 6시간) | Picker 장중 15분 가격 | - | Yahoo | 아니오(장중) | 안 돌림 — 6시간 고리라 Claude 예약엔 안 맞음, 서버 몫 |
| hub/chart-api | 토 10:43·14:13 | 사요 자동·주간 판정(API) | ANTHROPIC_API_KEY(필수) | api.anthropic.com | 아니오 | 막힘(키) |
| hub/stock-fund | 매일 19:20 | 국내 실적(DART) | DART_API_KEY | opendart | 아니오 | 막힘(키) |
| hub/stock-add-ticker | 이슈 | 종목 추가 | - | Yahoo 등 | 아니오 | 이슈 이벤트라 대신 못 돌림 |
| seoks/keys-work | 화~토 06:05·06:20·06:35·06:50·07:10·07:40 | 풍향계 매일 수집(auto)·알림·팩터 | FINVIZ_AUTH, FRED_KEY, ONESIGNAL_KEY | elite.finviz, api.stlouisfed, 네이버 | **꼭(06:02 수집)** | 막힘(키 3개). 접속은 됨(finviz 301=로그인 필요, FRED api 400=키 필요, fredgraph.csv는 키 없이 200) |
| seoks-ledger/freeze | 화~토 07:20(본)·08:50·10:20, 토 08:40, 일 12:20 | 얼리기 + Finviz 전 종목 | SRC_TOKEN(여기선 git 인증으로 대신), FINVIZ_KEY·FINVIZ_AUTH | github, elite.finviz | 있으면 좋음 | 얼리기 ok 13초(원천 6곳). Finviz 단계만 막힘(키) |
| top100/daily | 화~토 06:40 | TOP100 일봉·기준가 | - | Yahoo | **꼭** | **실제로 돌려 올림**: data 갈래 ed20dff「일봉 2026-11-28」35초(11/25에 멈춰 있던 것 11/27까지 채움) |
| top100/quotes | 평일 21:11~02:41 이어 달리기 | TOP100 장중 시세 | - | Yahoo | 아니오 | 안 돌림(6시간 고리, 서버 몫) |
| top100/admin | 이슈 | 관리자 명령 | - | - | 아니오 | 대신 못 돌림 |
| news-data/collect | 매일 04:40 | 텔레그램·Finviz·시장·레딧·Gemini(유튜브는 O-hq-19로 뺌) | FINVIZ_API_KEY, GEMINI_API_KEY, GEMINI_RESEARCH_KEY(선택), TG_API_ID·HASH, YOUTUBE_API_KEY | 텔레그램 MTProto(TCP 149.154.167.51:443 닿음), googleapis, elite.finviz, Yahoo, reddit(403) | **꼭(Paper 재료)** | 막힘(키). 레딧은 이 환경에서 403 |
| news-data/research-gpt | 매일 04:40 | GPT 조사원(Codex 로그인 파일) | TG_API_ID·HASH(잠긴 Codex 인증 파일 열쇠) | chatgpt.com(200) | Paper 재료 | 막힘(키) |
| news-data/screen | 토 06:07 | 주간지 스크리닝 | FINVIZ_API_KEY | elite.finviz | 토요일만 | 막힘(키) |
| news-data/close·calibrate·backfill·cover·chart-art·codex-*·gemini-tasks·reddit·research-gemini·seokscope-*·telegram-login | 손·푸시(트리거 파일) | Paper·바이오스가 그때그때 부름 | (표 2 참고) | | 부르는 쪽이 대신 돌려야 함 | calibrate만 키 없음 |

손·푸시 작업 비밀값: close FINVIZ_API_KEY · backfill·chart-art·codex-login·codex-test·cover·research-gpt·seokscope-gpt TG_API_ID·TG_API_HASH · telegram-login + TG_2FA_PASSWORD · gemini-tasks·seokscope-gemini GEMINI_API_KEY·GEMINI_RESEARCH_KEY·YOUTUBE_API_KEY · reddit·research-gemini GEMINI 둘.

## 2. 도구 `core/tools/run_actions.py`
- `python3 core/tools/run_actions.py list` — 작업·예약·비밀값과 '여기 없음'.
- `python3 core/tools/run_actions.py <작업> [--schedule "<cron>"] [--input k=v] [--force] [--allow-missing] [--dry]` — 그 저장소를 새로 얕게 받아 yml의 run 단계를 그대로 차례로 돌린다(`${{ }}` 식·if·GITHUB_OUTPUT/ENV·continue-on-error·`actions/checkout`의 path·ref 흉내). 커밋·푸시는 yml 안의 커밋 단계가 그대로 해서 Actions 커밋과 똑같다.
- 그날 결과가 있으면 건너뜀: chart-daily(picker)·stock-data 06:40분(stock)·top100/daily·keys-work(wind)는 신선도 감시가 ok면 건너뜀. 나머지는 yml이 스스로 '바뀐 것 없음'이면 안 올린다.
- 비밀값: 같은 이름의 환경 변수(값은 출력 안 함). 없으면 `blocked`로 이름만 낸다.
- 서버(core/runner)로 옮길 때도 cmd를 `python3 core/tools/run_actions.py <작업>` 한 줄로 쓰면 yml을 두 벌로 관리하지 않아도 된다.

## 3. 나눔(추천)
- **Claude 예약(클라우드)으로 돌릴 것 — 키 없이 됨, 12/1 아침에 필요**: chart-daily 06:35 → stock-data 06:40 → top100/daily 06:40 → bridge-model 07:25 → freeze 07:20(Finviz 빼고) → core-fresh 06:45·07:40. 한 예약이 06:33에 깨어 차례로 돌리면 약 7~8분(pip 설치 포함). 단 클라우드 세션은 06:35 정각 보장이 없으니 서버가 서면 서버로.
- **비밀값이 있어야 하는 것(선생님 손 또는 서버 secrets.env)**: 풍향계 keys-work(FINVIZ_AUTH·FRED_KEY·ONESIGNAL_KEY), Paper collect·research-gpt(TG·YouTube·Finviz·Gemini), freeze Finviz, stock-fund(DART), chart-api(ANTHROPIC). 클라우드 작업 환경에는 넣을 곳이 없다 → 대안 ① 서버 `/etc/seoks/secrets.env`(O-hq-7) ② 선생님 컴퓨터에 묶인 예약(키는 그 컴퓨터 환경 변수) ③ claude.ai 클라우드 환경 설정의 환경 변수(넣으면 예약 세션 전체에 보임 — 덜 안전).
- **깃허브 복구(또는 서버)까지 미뤄도 되는 것**: chart-live·top100/quotes(장중 6시간 고리), core-decisions, stock-add-ticker·top100/admin(이슈 이벤트), chart-api(토요일), 손·푸시 작업들(부르는 쪽이 필요할 때).
- 화면: Pages가 죽어 있으니 무엇을 돌려도 선생님 눈에는 안 보인다 — Cloudflare(seoks.app) 배포가 서기 전까지는 '자료는 저장소에 쌓인다'까지만.
