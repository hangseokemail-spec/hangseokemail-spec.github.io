# Seok's Stock — Claude Code 작업 안내


> **조사 중복 금지 — 이미 읽은 사실은 다시 찾지 않는다(전체 지침, 2026-12-05 선생님 "2번으로 가자. 이거 전체 지침으로 확정해서 뿌려")**: 웹 검색·페이지 열기 전에 이미 받은 자료(그날 묶음·읽기 일꾼 주제 JSON·사건풀·소화 카드·원인 카드 `core/data/why/`·조사원 요약·다른 앱 결과물)를 먼저 본다. 거기 **출처와 함께** 있는 사실·숫자는 다시 찾지 않고 그 출처를 그대로 쓴다. '출처 3곳 이상'·'숫자마다 원문 열기' 같은 확인 규칙은 **새로 찾은 사실**과 출처 없이 텔레그램·X·SNS에서만 나온 숫자에만 적용한다. 같은 사실을 두 일꾼이 따로 찾지 않는다(나눠 받은 몫만). 품질 규칙(숫자는 자료에 있는 것만, 확인 못 하면 partial·rumor·추정 표시)은 그대로. 금융 앱 표지 그림은 「표지 그림실」만 그린다(허브 `core/assets/COVER_STUDIO.md`).

- **새 버전이 나오면 말 없이도 더 나은 지능으로(12/22 05:43 석스님, 상시 규칙)**: 클로드·GPT·제미나이 어느 쪽이든 새 버전이 나오면 석스님이 말하지 않아도 ① 지능의 자리(등급) 기준으로 그 자리를 더 나은 모델로 바꾸고 ② 코드·스킬·로직을 점검하고 ③ 거기서 나온 오류·수정사항은 묻지 않고 바로 적용한다. 모델 이름은 새로 박지 않고 허브 `core/models/roles.json` 등급으로 읽는다. 원본 허브 `core/models/README.md` 0절. 지금 judge = 오퍼스 5.6, work = 소네트 5.6(5.5가 하던 일 전부).

이 앱은 Seoks 통합 계획(https://github.com/hangseokemail-spec/hangseokemail-spec.github.io/blob/main/core/PLAN.md)을 따른다. 원천 수집·휴장일·종목 이름표는 core/에서 읽고, 계약(5절)을 바꿀 때는 STATUS.md에 먼저 적는다.

한국·미국 주식·ETF 백테스트, 전략 찾기, 목표·노후 설계, 내 자산 관리 웹앱(정적 사이트, 빌드 없음). 자세한 구조는 README.md. **작업을 이어받을 때는 `HANDOFF.md`(세부 지침서: 현재 상태·대기 중인 일·계산 규칙·보안 규칙)를 먼저 읽는다.**

## 규칙
- 본문 문단은 공용 `core/ui/textfit.js` 한 줄로 짠다(양쪽 정렬 + 줄마다 글자 사이 고르게, 2026-12-10 석스님 "앞으로 모든글 적용") — 화면 맨 아래 스크립트 줄을 지우지 말 것, 자간·양쪽 정렬을 따로 흉내 내지 않음. 쓰는 법 `core/ui/README.md`.
  - **12/12부터 `data-all`(모든 글 모드, `textfit.js?v=4`)** — 석스님 "이제 이거 그만좀 얘기하게 해줘". 칸 이름을 `text-overflow:ellipsis`로 자르지 않고 감는다. **올리기 전 `python3 core/ui/audit_textfit.py --url <이 화면> --sizes 세로,가로,폰` 들쭉 0**(규칙 core/WRITING.md 3절).
- **석스 자산관리사(허브 `wealth/`, 2026-12-08 지휘 본부)가 이 앱 모듈을 그대로 import한다** — `core/auth.js`(restoreSession·login·logout·currentUser·PERSONAL), `ui/dom.js`(settings·saveSettings·store), `core/data.js`(loadUniverse·assetInfo·loadPx·searchAssets), `core/holdings.js`(loadHoldings·saveHoldings·valuate·mergeByKey·dailyBalance·riskCheck·toBacktestAssets·ensureKrAll·matchName·infoOf·refreshFx·fxNow·ACCOUNT_TYPES·typeLabel·uid·priceDates), `ui/format.js`(fmtMoney·fmtMoneyShort·fmtPct·fmtPp·esc). 이 이름·반환 모양을 바꾸면 `wealth/app.js`도 같이 고친다. 금고의 `ss.wealth` 키(자산관리사 몫 — 거래 기록·원칙·판단)는 지우지 않는다. `ss.pendingBt`(백테스트 넘기기) 모양도 유지. 자산관리사 백테스트 탭은 `/stock/?only=bt#backtest`(백테스트만 — 머리·탭 막대·전략 찾기·로그인·설정 숨김, 기기 밝기 따름, `body.embed`)를 iframe으로 연다(12/8 석스님 "백테스트만 들어가면 됨").
- **자료 지도(2026-12-03 지휘 본부 O-hq-자료지도)**: 새 기능·새 앱을 만들 때는 먼저 `core/data/CATALOG.md`(자료 지도)를 본다 — 이미 있는 자료는 다시 모으지 않고 풀에서 읽는다. 없는 자료가 필요하면 전략실에 원천 요청(허브 `core/signal/hq/inbox/`). 국내 ETF·개별주·ECOS 같은 풀 자료는 지도에서 경로·읽는 법을 찾는다.
- **경제 리포트함(2026-12-09 O-stock-리포트함 정리)**: 백테스트 아이디어·심사에 증권사 리포트를 쓸 때는 따로 모으지 않고 리포트함 규칙 `core/reports/README.md`(3판)를 따른다 — 원문 PDF를 다시 읽지 말고 소화가 만든 카드·논리 장부를 읽고(한 번 읽은 것은 다시 안 읽음), 원문 문장은 화면에 옮기지 않는다. 따로 쓰던 리포트 폴더는 없음.
- **지휘 본부와 연락(2026-11-29 16:50 선생님)**: Seok's Stock은 계정 A 「Seoks 검증실」이 맡는다. 받을 때 허브 `core/signal/stock/inbox/`, 보낼 때 `core/signal/hq/inbox/`(틀은 `core/signal/README.md` 2절). 키 값·개인 정보는 쓰지 않는다.
- **토스·한투 자료는 허브 `core/toss/read.py`로만 읽는다**(허브 공지 2026-11-29 17:35, 선생님 지시 "투자 앱에 전체적으로 공지해") — 토스증권·한국투자증권을 직접 부르지 않고 키를 묻지 않는다. 1단계는 `tools/toss_check.py`(stock-data 워크플로 fetch 뒤)가 토스 `us_daily` 종가와 우리 종가를 같은 날짜끼리 비교(0.5%)하고 `master_*` 종목 목록에 없는 기호(상장폐지 후보)를 `data/shadow/toss_check.jsonl`에 **기록만** 한다(시세 파일·계산·화면은 안 바꿈). 없으면 원래 원천(야후·네이버) 그대로, 첫 달은 두 번째 원천만, 주 원천 교체·새 팩터(개미 온도계·순 신고가 극단 뒤 수익 — 2단계)는 12/31 전후 평가 → 선생님 확인 → core/decisions. 공개에는 계산 결과만·출처 "토스증권"·"한국투자증권".
- 가격 신선도 검사 — 수집은 마지막 미국 거래일(마감+15분, 반일장 반영) 날짜를 meta `us_expect`로 남기고 그보다 묵은 종목은 `us_stale`(미국 주식·ETF, 뮤추얼펀드는 `us_stale_fund`)에, 장중 값은 백테스트 시세에 붙이지 않는다(수집 `yahoo_chart`는 마감+15분 전 오늘 봉을 버리고, 화면 `withLive`는 장중 값을 표시만). 월말 마지막 평일 전에 멈춘 자료는 그 달을 끝난 달로 보지 않는다(O-hq-시세판정점검 12/1).
- 화면 글은 한국어. 마이너스는 U+2212(−), 상승 빨강·하락 파랑(한국식). 색은 `css/app.css` 토큰만 쓴다.
- 계산을 바꾸면 반드시 `node tests/run.mjs`(96개), `node tests/timing_check.mjs`, `node tests/finder_check.mjs`를 돌려 통과를 확인한다.
- 개인 데이터는 계정별 암호화 저장소(`js/core/auth.js`)로만. 비밀번호·키 원문을 저장소에 커밋하지 않는다.
- 커밋 전 `git pull --rebase`(시세 봇이 자주 커밋함).
- 코드(js·css·index.html)를 바꿔 올릴 때마다 `node tests/version.mjs --bump "바뀐 것 한 줄"`로 버전을 올린다(화면 맨 아래 '버전 2026.11.23-1'). 사용자에게 보고할 때 그 버전 번호를 같이 말한다.

## GPT(Codex CLI)와 협업하기
이 PC에는 Codex CLI(`codex`)가 있다. 두 번째 의견이 필요할 때(색·디자인 제안, 코드 검토, 다른 해법) Codex에게 물어 결과를 받아 쓴다.

- 짧은 질문: `codex exec --skip-git-repo-check "질문"` — 마지막 답이 표준출력으로 나온다.
- 긴 질문: 질문을 파일로 쓰고 PowerShell에서 `codex exec --skip-git-repo-check (Get-Content .\tools\agents\ask.md -Raw)` 또는 `-o .\tools\agents\answer.md`로 답을 파일에 받는다.
- 제안만 받을 때는 질문 첫 줄에 "파일을 고치지 말고 제안만 해 줘"를 넣고, 가능하면 `--sandbox read-only`를 붙인다(옵션 이름은 `codex exec --help`로 확인).
- 받은 답은 제안일 뿐이다. 수치(대비비·색각이상 구분)는 `node tools/design_check/verify.mjs`로 직접 계산해 확인하고, 통과한 것만 반영한다.
- 색 제안 받기: `tools/agents/gpt_color_brief.md`를 그대로 보내고, 받은 안은 같은 파일 아래쪽 '받아들이는 규칙'으로 판정한다.

## Codex가 Claude에게 물을 때
Codex 쪽에서는 `claude -p "질문"`(출력만 받는 모드)으로 이 저장소에 대해 Claude에게 물을 수 있다. 같은 내용이 `AGENTS.md`에 있다.

## 모델·융합·확신 (2026-12-01 지휘 본부 — 주문 O-hq-모델정책·O-hq-융합)
- **모델은 이름이 아니라 등급**: `core/models/roles.json`(top·judge·work·fast). 지침의 "Fable"=top, "Opus"=judge. 새로 모델 이름을 박지 않는다 — 코드는 roles.json을 읽고(옛 id는 `replaced`로 자동 교체), 새 모델이 나오면 지휘 본부가 표만 바꾼다(`core/models/README.md`). 모델이 바뀐 뒤 첫 가중치 점검은 decision 줄 note에 '모델 바뀜'.
- **확신 80**: 확신 80 이상이면 하고, 미만이면 "확신 N — 이유, 제가 고르면 A"로 전략실에 묻는다(`core/signal/hq/inbox/`).
- **융합**: 일이 끝나면 `core/fusion/subjects/<과목>.md` '최근 발견'에 한 줄, 판단은 예측 한 줄(`core/fusion/outcomes.jsonl`), 다른 과목에 쓸 만한 것은 `core/fusion/links.jsonl` 한 줄. 흐름표 `core/fusion/FLOW.md`.

## 이 기기 기억 1년 (2026-12-19 전략실 일감 — 지우지 말 것)
- `js/core/auth.js`의 `KEEP_APP`·`seoksKeep()` 줄: 세션 `ss.sess`를 seoks.app `/api/keep`(HttpOnly 1년 쿠키, 서버 비밀로 잠근 암호문)에도 한 벌 둔다. 사파리가 localStorage를 지워도 `restoreSession()`이 거기서 되살린다. 로그아웃·기억 끄기는 쿠키도 지운다. 규칙 `core/skills/seoks-dev/SKILL.md` 4-1절.
