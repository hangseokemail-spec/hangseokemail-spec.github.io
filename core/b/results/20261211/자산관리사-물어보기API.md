# 자산관리사 물어보기 — 서버 API 협의체로 바로 답하기 (B 실행기, 2026-12-11 23:10~23:25)

일감: `core/b/inbox/done/20261211-2225-자산관리사-물어보기-API협의체.md` · 커밋 4cf5e934e

## 만든 것
- `core/wealth/ask_api.py`(새 파일, 표준 라이브러리만) — 레이더 API(`core/radar/qa_api.py`)가 읽어 두 길을 연다(같은 잠금 쿠키):
  - `POST /api/wealth/ask {q, scope}` → 바로 `{id, status:'생각 중', kind, progress}` · 뒤에서 협의체
  - `GET /api/wealth/ask/<id>` → `{status, progress{m1,m2,merge}, sec, answer?, note?}`
  - `GET /api/wealth/qa`(지난 질문 목록)도 '생각 중' 질문에 위원 진행·걸린 초를 얹음
- 재료(서버가 계산, 모델은 계산 안 함 — 약 5KB): 그 범위 보유 비중·평가손익(거울 book.json + stock/data/px 종가·FX_USDKRW), 계좌별 종목 수(8종목 상한), 최신 판단 요약(판정·지금 할 일·종목별 한 낱말)·걸어 둔 트리거, 질문 종목 + 보유 종목(최대 16)의 50·200일선 이격·52주 고점 대비·1년·3개월·QQQ 대비 3개월·QQQ 대비 1년 베타, yf_est derived(선행 PER·성장·30일 추정치 변화·목표가·목표가 여유), us_profile 시총 순위(150위 풀 안/밖)·PER·매출/EPS 성장·이익률·실적 발표일, 거울 etf_look의 ETF 속 겹침(질문 종목이 보유 ETF 안에 몇 %), 포트 베타.
- 협의체: 위원 1 '실적·밸류' + 위원 2 '추세·포트 위험·반론'(서로 안 봄, 동시에, 각 60초) → 의장 합치기 한 번(30초, 넘거나 모양이 틀리면 코드로 합침 — 확신 높은 쪽 앞, 갈린 점 표시). 모델은 roles.json judge 등급(지금 Opus 5.5, 이름 박지 않음). 사실만 묻는 질문(가격·날짜·뜻 등, 판단 말이 없을 때)은 한 명. 시스템 글에 JUDGE.md 원칙(현금 권고 금지·단기채 20% + 되돌아올 조건·베타로 공격/수비·8종목 상한·추천 풀 150위·기계적 손절 금지·'그냥 버티라' 금지).
- 기록: 답은 거울 즉시 + 작업 줄 `qa_upd` → wealth-book(5분마다)이 장부 `wealth/qa/<id>.json`에(`engine:'api-2'`, `sec`, `usage` 토큰, `usd` 어림, `model`, `answer.council` 위원별) → 장부 notify()가 앱 푸시 "답이 왔어요". 하루 30문 상한(넘으면 예전 B 길).
- 실패 길: 위원 둘 다 실패·시간 넘김 → qa_req → wealth-judge-req가 B 일감(예전 그대로), 화면 "협의체가 늦어 전략실로 넘김". 서비스가 다시 켜져 '생각 중'인 채 남으면 5분 뒤 GET이, 10분 뒤 wealth-judge-req(qa_rewake)가 B로 넘김.
- `core/wealth/book.py`: sync·거울이 `qa_upd`를 합침(답함 뒤엔 덮지 않음), qa 작업 줄의 status·engine을 장부 파일에, qa_rewake가 '생각 중' 10분도 줍게.
- 화면(`wealth/`): 물어보기 탭·TABS 되살림, 보낸 뒤 맨 위 고정 카드에 "협의체 생각 중 · 0:42"(1초 시계)와 위원 1·2·합치기 진행, 2초마다 상태(최대 5분), 답이 오면 그 자리에 답. 서버가 아직 옛 코드(404·503)면 예전 길(/api/wealth/qa)로. app.js v20261211m·panels.js v20261211k(book.js는 그대로 — 여러 모듈이 같은 판을 import).
- JUDGE.md 12절에 한 줄(앱 물어보기는 서버 API 협의체가 먼저).

## 시험
- `python3 core/wealth/ask_api.py selftest` 통과(가짜 모델로 협의체 한 바퀴·장부 작업 줄 qa→qa_upd·실패 → B 길), `core/wealth/test_book.py` 64 · `test_wealth.py` 176 · `test_alerts.py` 125 통과, `node --input-type=module --check` app.js·panels.js 통과, qa_api.py py_compile 통과.
- 가짜 보유(공개 종목 7개)로 재료 만들기 0.07초·5KB.

## 막힌 것과 대안
- **실제 API 시험 질문 3개는 못 함** — B 클라우드는 seoks.app·서버에 닿지 않고 Claude API 키도 없음. 대안(스스로 정함): 서버 시험 일감 `core/b/inbox/20261211-2324-물어보기API-서버시험.md`(실행: API)를 올림 — 서버에서 자료 폴더 복사본으로 Asker를 직접 불러 3문(사실·매수 고민·비중 조정) 걸린 초·비용을 재고, 2분을 넘으면 위원 max_tokens(1500)·재료 종목 수(16)를 줄임. 석스님이 앱에서 먼저 물으면 그 답의 `sec`가 첫 실측.
- 서비스는 qa_api.py가 바뀌면 1분 안에 스스로 다시 켜짐(코드 감시) — 서버 허브가 당겨진 뒤.
