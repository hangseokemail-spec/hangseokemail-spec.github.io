# AI 키 → 서버 공용 키 옮기기 결과 (B 실행기, 2026-12-17 22:02~22:20)

일감: core/b/inbox/done/20261217-2150-AI키-공용키-옮기기.md · 규칙: core/WIKI.md 3절 'AI 키는 서버 공용 키 하나'

## 1. 기기 키로 Claude를 직접 부르던 곳
| 앱 | 파일 | 전에 | 지금 |
|---|---|---|---|
| Seok's Stock(백테스트 문장 해석·결과 풀이·리포트 요약·계좌 캡처 인식) | stock/js/core/ai.js, app.js(설정), views/assets·backtest·report.js(문구) | 설정 'Claude API 키 (선택)' → 브라우저가 바로 부름 | **옮김** — seoks.app이면 `POST /api/ai/claude`(app=stock). 서버 길이 안 될 때만 예전 기기 키. 키 칸 지움, 문구 고침 |
| Seok's Picker 질문하기 | chart/api.js, chart/index.html(v=20261217k) | 설정 '1. Claude API 키' → 스트림 직접 | **옮김** — 서버 길(app=chart, 한 번에 받음), 안 되면 예전 기기 키 스트림. 키 칸·확인 단추 지움(남은 키는 '이 기기에서 지우기'만) |
| 단골집 물어보기·취향 기록 | dangol/index.html | 설정 Claude API 키 칸 → 직접 | **옮김** — callClaude·claudeOnce 모두 서버 길(app=dangol) 먼저. 키 칸 지움(모델 고르기·연결 확인·예전 키 지우기만) |
| 자산관리사 | wealth/brain.js | — | 전략실이 12/17 옮김(`/api/wealth/claude`) — 서버 쪽은 이번에 A→B 넘김을 붙임 |
| 실적 레이더 설정 ⚙ | radar/v3 | — | **이미 됨** — 12/12부터 서버 공용 통로만(화면엔 모델 고르기만, 키 칸 없음) |
| 결·모둠결 | gyeol 저장소 js/ai.js·modum/js/ai.js, server/ai-relay | 기기 키 직접 + 결 AI 중계(관리자가 넣은 키) | **앱에 편지** — 다른 저장소·앱 서버(gyeol-ai)라 결 쪽이 옮김: core/signal/gyeol/inbox/20261217-2215-hq-공용키로.md |
| 바이오인포 매뉴얼 물어보기 | bioinfo-manual 저장소 assets/ask.js | 기기 키(암호화 보관) 직접 | **앱에 편지**(예상 목록 밖에서 찾음): core/signal/bioinfo/inbox/20261217-2215-hq-공용키로.md |
| 서버 쪽(정기·작업) | core/tools/claude_api.py 등 | 이미 서버 키 | 대상 아님 |

## 2. 서버 길
- `core/radar/qa_api.py`
  - `post_messages()` — A(ANTHROPIC_API_KEY) → 401·402·403·429·잔액 부족(400 credit/billing)이면 B(ANTHROPIC_API_KEY_B). 키 값은 출력 안 함.
  - `/api/wealth/claude`(잠금 쿠키) — 이 함수를 쓰게 바꿈. 장부 줄의 키 이름도 실제 쓴 키로 적음.
  - `/api/ai/claude`(새로 — 누구나 여는 앱): 앱 목록 `OPEN_APPS` stock 200·chart 100·dangol 100회/일, 주소(IP)마다 하루 30회(`OPEN_IP_CAP`). 잠금 안 풀린 기기는 work 등급(Sonnet)만, 답 4000토큰·몸통 8MB까지, tools·thinking은 뺌. 잠금 풀린 기기(석스님)는 자산관리사와 같게. 세는 곳 `<state>/ai_open.json`(내용 없음, 숫자만). 예산판 ask 칸으로 셈(`CA.plan_call`·`Meter(app,'screen',bucket='ask')`).
- `core/radar/cf_functions/api/ai/[[path]].js` — seoks.app/api/ai/* → 레이더 서버(배포 때 deploy_cf가 함께 실음).
- `core/tools/claude_api.py` `_call` — 401·403이거나 마지막 시도의 429면 남은 다른 키로 넘김(레이더 풀이·자산관리사 물어보기가 이 길).
- `core/radar/server/install.sh` — nova식으로: 도우미 `seoks-radar-keys`가 secrets.env에서 두 줄만 `/run/seoks-radar/keys.env`(0400)로 → `ExecStartPre=+` + `EnvironmentFile=-`, `--key-file` 뺌. `seoks-radar-keys.path`(PathChanged=secrets.env)가 서비스를 다시 켬. 옛 `seoks-radar-key.path/.service`와 키 파일은 지움.
- `core/agents/api_budget.json` ask 칸 설명에 두 서버 길과 상한을 적음.

## 3. 시험 (B 클라우드, 가짜 Anthropic 서버 127.0.0.1:8999로)
- 잠금 안 풀린 기기 `POST /api/wealth/claude` → **401** ✓
- A 가짜 키 401 → B로 넘어가 200 ✓ / A 잔액 부족(400 credit) → B 200 ✓ / 키 둘 다 없음 → 503 '서버 공용 키가 아직 없음'(화면은 기기 키로 넘어감) ✓
- 등록 안 된 앱 400 ✓, 같은 주소 31번째 429 ✓
- claude_api.call: A 401 → "키 A 오류 401 — 다른 키로" 후 B 시도 ✓
- node --check: stock 5파일·chart/api.js·dangol 인라인 스크립트 통과
- **못 함**: 실제 캡처 한 장 읽는 시간 — B 클라우드는 seoks.app·실제 키에 닿지 않음(프록시 403). 대안: install.sh를 다시 돌린 뒤 전략실(서버)에서 `/api/wealth/claude`로 캡처 한 장 시간 재기.
