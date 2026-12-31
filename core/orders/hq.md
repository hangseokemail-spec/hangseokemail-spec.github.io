# 지휘 본부 주문서

## O-hq-융합 융합 운영 — 결과 채점·과목 신뢰도·앱마다 예측 기록·과목 지도 갱신·주간 드라이브 사본 (12/1 11:08 선생님 "그래 진행해")  [상태: 완료(2026-12-01 15:55 — 지휘 본부 직접: fusion_score.py·서버 fusion-score·Bridge RUN.md 신뢰도·hub 앱 지침, 드라이브 사본은 일요일 브리핑 몫, 회신 2026-12-01-1555-hq-오후주문넷)]
- 원본(지휘 본부가 씀): `core/fusion/README.md`·`FLOW.md`·`flow.json`·`subjects/*`·`links.jsonl`·`outcomes.jsonl`·`trust.json`.
- 할 일:
  1. 채점 코드 `core/tools/fusion_score.py`: `core/fusion/outcomes.jsonl`·Picker `chart/db/grades.json`·`core/decisions/scoreboard.json`을 읽어 숫자로 가릴 수 있는 것은 채점, 말로 된 것은 '판정 대기' 목록으로. 과목×분야 최근 90일 적중률 → 베이즈 줄임(사전 1.0, 표본 20 미만이면 1.0 쪽으로) → 0.5~1.5 배수로 `trust.json`. 바뀐 배수는 `core/decisions/` 줄(type: trust). 서버 작업 `fusion-score`(작은 자리, 토큰 0, 매일 23:40).
  2. Bridge 종합(core/bridge)이 과목 의견을 섞을 때 `trust.json` 배수를 읽게 한 줄(RUN.md) — 판단 근거에 배수를 밝힘. 아침 정시 창에는 쓰지 않음.
  3. 앱 지침에 `core/fusion/README.md` 한 단락씩(news-data CLAUDE.md, seoks CLAUDE.md, 허브 chart/·stock/·core/bridge, top100-work, guru13f): ① 일 끝날 때 `core/fusion/subjects/<과목>.md` 최근 발견 한 줄 ② 판단은 예측 한 줄로(투자 calls, 그 밖 outcomes) ③ 확신 80 규칙 ④ 다른 과목에 쓸 만한 것은 links.jsonl 한 줄.
  4. 서버 작업 `fusion-archive`(일요일 15:50): `core/fusion/`·`core/decisions`·`core/ops/ask` 전체를 드라이브 `AI/원장 보관/fusion/<YYYY-MM-DD>/`에(서버 backup-drive와 같은 방법).
  5. 실행기에 안 붙은 과목(nova·계정 B 게임·lawyer)은 편지로 같은 내용(lawyer는 비공개 우편함, 요지만).
  6. 회신 한 장 + 각 앱 신호함 공지.
- 실행: A 실행기

## O-hq-외부AI GPT·제미나이 CLI에 공통 지침·전략실 연락 길 (12/1 10:46 선생님 "gpt나 제미나이한테도 … 석스 위키는 채울 수 있으니 … 연락도 컨트롤 … 너는 웹상의 내 대리인")  [상태: 완료(2026-12-01 15:55 — agents_sync.py·서버 agents-sync·우편함 폴더. 남음: 텔레그램 봇 [전략실 편지] 한 줄 — 텔레그램 창구 서버판 이전 작업에서)]
- 지침 원본(지휘 본부가 씀): `core/agents/AGENTS.md`(코덱스)·`GEMINI.md`(제미나이)·`WEB.md`(웹, 선생님이 붙여 넣음). routes.json에 `gpt`·`gemini`(via: mailbox) 넣음.
- 할 일:
  1. 서버 작업 `agents-sync`(jobs.json, 작은 자리, 토큰 0, 매일 05:50 + 허브 `core/agents/**`가 바뀌면): 서버에서 GPT·제미나이 CLI를 돌리는 사용자(텔레그램 창구·nd-* 작업 — `codex` lane 확인)의 `~/.codex/AGENTS.md`·`~/.gemini/GEMINI.md`를 허브 원본으로 덮어씀. 그 사용자가 seoks-ledger `wiki/선생님.md`를 읽을 수 있게 `~/seoks-wiki/선생님.md` 사본도 함께(권한 600, 같은 작업이 seoks-ledger에서 그 파일만 받음).
  2. 서버 우편함 `in/gpt/`·`in/gemini/` 폴더를 만들고 그 사용자가 쓸 수 있게(mailbox_bridge.py `fix_perm`과 같은 그룹).
  3. 텔레그램 창구 봇이 `[전략실 편지]`로 시작하는 선생님 메시지를 받으면 `in/gpt/`(또는 보낸 쪽에 맞게)에 그대로 저장하게 — 텔레그램 창구 설정 문서가 있는 곳(서버판 이전 작업)에 한 줄.
  4. 시험: `in/gpt/`에 시험 편지(급함: 다음 정기) 한 장 → 1~2분 뒤 `core/signal/hq/inbox/`에 넘어오는지 확인 후 done.
  5. 회신 한 장.
- 실행: A 실행기

## O-hq-모델정책 새 모델 자동 반영·스킬 정기 점검·앱마다 등급으로 모델 읽기 (12/1 10:31 선생님 "새로운 모델이 나오고 성능이 좋아지면 … 자동으로 수정 … 스킬 전체를 가장 상위모델이 확인 … 빼도 괜찮아 … 가중치 조절 등에 들어가는 모델도 자동으로 … 각 앱에 전달")  [상태: 완료(2026-12-01 15:55 — model_watch.py·서버 model-watch·roles.json replaced/prices·Picker 등급 해석·hub 앱 지침·Nova 편지, 스킬 점검은 top 등급 진행 중)]
- 정책 원본: `core/models/README.md`, 역할표 `core/models/roles.json`(지휘 본부가 12/1 씀).
- 할 일:
  1. 서버 작업 `model-watch`를 `core/runner/jobs.json`에 넣는다(작은 자리, 토큰 0, 매일 09:13): `GET https://api.anthropic.com/v1/models`(키 `ANTHROPIC_API_KEY`, keyhealth.py `c_anthropic`과 같은 방식) → `roles.json known_models`에 없는 id가 있으면 `core/signal/hq/inbox/<YYYYMMDD-HHMM>-새모델-<id>.md`(급함: 즉시, 할 일: core/models/README.md 3절). 장부 `state/model_seen.json`으로 같은 모델 한 번만.
  2. 허브 `chart/db/api/config.json`·`chart/` 코드가 모델을 고를 때 `core/models/roles.json`의 `used_in` 표(tier_map)를 따라 등급에서 모델을 읽게 고친다(config의 models 칸은 '없으면 쓰는 기본값'으로 남김). 아침 정시 창(화~토 04:20~08:45)에는 chart/에 쓰지 않는다.
  3. 앱 지침에 `core/models/README.md` 5절 한 줄씩: news-data `CLAUDE.md`(+`config/models.json`도 등급 읽기), seoks `CLAUDE.md`·`WEIGHTS.md`, 허브 `chart/CLAUDE.md`·`stock/CLAUDE.md`·`core/bridge/RUN.md`, top100-work `CLAUDE.md`, guru13f `CLAUDE.md`. 드라이브 지침서 사본이 있으면 같이.
  4. 실행기에 안 붙은 앱(nova, 계정 B 게임)은 편지로 — `core/signal/nova/inbox/`(nova_ask.py가 NOVA_MODEL 대신 등급을 읽거나, 서버 env를 등급에 맞춰 바꾸는 법), 계정 B는 `core/b/README.md`에 한 줄(게임이 Claude API를 쓰면 등급을 읽는다).
  5. 첫 스킬 점검을 지금 한 번: `top` 등급 일꾼이 README 4절대로 허브 `core/skills/*`와 선생님 편 7절 스킬을 보고 `core/models/skill-review-2026-12-01.md`(유지/고침/뺌·이유). 허브 원본은 바로 고치고, 계정 스킬 수정안은 그 파일에 남김(전략실이 카드로 띄움).
  6. 회신 한 장 + 각 앱 신호함에 공지 편지(다음 정기) — 받는 곳 paper·seoks·picker·stock·top100·guru13f·bridge·nova.
- 실행: A 실행기

## O-hq-질문사용량 앱별 질문하기(Claude API) 사용량 모니터링 (12/1 10:02 선생님 "여러 잡지에 질문하기 api 붙여놓은거 사용량 체크..어떤 앱에서 질문 소요가 크고 대략 어느정도 사용하는지 모니터링 붙여놔")  [상태: 완료(2026-12-01 15:55 — picker_api /usage·브라우저 4곳 기록·ask_usage.py·서버 ask-usage·경보. Nova 정확 토큰은 편지)]
- 지금 상태(지휘 본부 조사 12/1 10:10): Claude API를 부르는 곳은 여섯 곳인데 **기록이 남는 곳은 Picker 판정 하나뿐**이다.
  | 앱 | 기능 | 부르는 길 | 지금 기록 |
  |---|---|---|---|
  | Nova | '무엇이든 물어보세요' | 서버 nova-ask(127.0.0.1:8787, nova 저장소 `편집실/site/ask_server/nova_ask.py`) | journal에 '답함 … 질문 N자 답 N자'만 — 토큰·달러 없음 |
  | Picker | 판정(사요·자동) | 서버 picker-api | `chart/db/api/runs/` — 11/28~12/1 사흘 sayo 64회 $52.16 · sayo-auto 7회 $29.68 |
  | Picker | 종목 '물어보기' | 브라우저 → api.anthropic.com(`chart/api.js` 386줄) | 그 기기 localStorage(`seoks-picker-ask-usd-v1`)에만 |
  | Seok's Stock | AI 해설 | 브라우저(`stock/js/core/ai.js` 13줄) | 없음 |
  | 단골 책방 | '물어보기' | 브라우저(`dangol/index.html` 892·919줄) | 없음 |
  | 가판대 | 카드 요약 쓰기 | 브라우저(`ai.js`) | 없음 |
- 할 일:
  1. **공통 기록 한 줄 형식**: `{at, app, feature, model, in, out, cache_read, cache_write, usd, src: server|browser}` — 질문·답 내용은 절대 넣지 않는다. 단가는 `chart/db/api/config.json` 가격표 하나를 함께 쓴다.
  2. **받는 곳**: 서버 `core/runner/picker_api.py`에 `POST /usage`(CORS는 seoks.app 출처만, 한 IP 분당 30줄, 칸 검사 — 숫자·짧은 이름만) → 서버 `/srv/seoks/state/ask_usage.jsonl`에 덧붙임. 키 없음.
  3. **브라우저 네 곳**(chart/api.js 물어보기, stock/js/core/ai.js, dangol/index.html, ai.js): 응답의 `usage`를 받아 `navigator.sendBeacon('https://picker-api.3-34-169-45.sslip.io/usage', …)`로 한 줄 보냄(실패해도 화면은 그대로, seoks.app 아닌 주소에서는 안 보냄). dangol·ai.js는 허브 다른 앱 폴더라 그 지침(dangol/README.md 등)을 읽고 그 한 줄만 넣는다.
  4. **Nova 질문 서버**: nova 저장소는 실행기에 안 붙어 있으므로, 우선 서버 작업이 nova-ask journal의 '답함' 줄을 하루 단위로 세어(질문 수·글자 수 → 토큰 추정, 표에 `[추정]`) 넣는다. 정확한 토큰은 `core/signal/nova/inbox/`에 편지(다음 정기): nova_ask.py가 응답 `usage`를 `/var/lib/nova-ask/usage.jsonl`에 한 줄씩 쓰게 고쳐 달라 — 고쳐지면 서버 작업이 그 파일을 읽는다.
  5. **집계 서버 작업 `ask-usage`**(jobs.json, 작은 자리, 토큰 0, 매일 23:50): ask_usage.jsonl + `chart/db/api/runs/` + nova 집계를 합쳐 허브 `core/ops/ask/<YYYY-MM>.json`(앱·기능별 횟수·토큰·달러, 날짜별)과 `core/ops/ask/README.md` 맨 위 '이번 달 표'를 고쳐 커밋(바뀔 때만).
  6. **경보**: 하루 합계 $5 넘거나 한 앱이 이번 달 $30 넘으면 `core/signal/hq/inbox/`에 편지(급함: 즉시 — 수신기가 선생님 휴대폰 한 줄). 같은 경보는 하루 한 번.
  7. **보고에 넣기**: 매주 일 06:53 「토큰 사용 조사」와 12/5 「주간 토큰 보고」가 `core/ops/ask/`도 읽도록 `core/ops/README.md` '주간 보고가 읽는 곳'에 한 줄.
  8. 회신: 처음 하루치 표(앱별)를 회신에 붙인다. Picker 판정이 사흘 $82로 가장 큰 몫인지, 질문하기는 얼마인지 비교 한 단락.
- 지킬 것: 키는 어디에도 쓰지 않는다. 질문·답 내용, 아이 이름은 기록하지 않는다. 화~토 04:20~08:45 chart/에는 쓰지 않는다.
- 실행: A 실행기

## O-hq-1 계정 A에 이관 예약 만들기  [상태: 완료(11/26)]
- 만든 예약 7개(현황판 코멘트·가중치, 사요, Picker 주간·월간, TOP100 화목·토)는 `handover.json`에 id와 함께 적었다. 처음에는 점검 모드로만 돌고, B가 옛 예약을 끈 뒤(b_off) 본 실행을 한다.

## O-hq-2 얼리기(W-HQ-2)  [상태: 완료(11/26)]
- 비공개 `hangseokemail-spec/seoks-ledger` 만듦. `freeze` 액션: 화~토 07:20, 토 08:40, 일 12:20 KST. 첫 실행 11/26 20:06 성공(원천 7곳, 태그 f-2026-11-26).

## O-hq-3 주문서 실행기(13:17·21:17)·신선도 알림(07:47)·합동 검토(둘째 일요일 16:13)  [상태: 완료(11/26)]

## O-hq-4 Finviz 전 종목 스냅샷 얼리기  [상태: 완료(11/26)]
- seoks-ledger 비밀값 `FINVIZ_KEY`(선생님이 11/26 넣음). `freeze` 액션 평일 07:20 실행 때 스크리너 4화면(개요·밸류·재무·기술)을 합쳐 `snap/finviz/screener.csv`에 저장. 첫 실행 11/26 20:47 — 5,576종목 × 43열. 3,000종목 미만이면 전날 값 유지 + 실패 표시. 제한 등급(공개 금지).

## O-hq-5 멈춘 깃허브 Actions 조사 → 서버 작업표로 (11/28 13:25, 14:41 고쳐 씀)  [상태: 완료(11/28 15:10 — A 실행기, 회신 replies/2026-11-28-1505-hq-O-hq-5-7.md)]
- 까닭: 11/28 09:40부터 깃허브 계정 표시로 Actions·Pages가 멈춤. **11/28 14:36~14:40 선생님 결정(새 판)**: 깃허브는 코드·자료 창고로만, 아마존 서버(3.34.169.45)가 시계·계산, 화면은 Cloudflare(seoks.app), 글·판단은 계정 A Claude 예약. 계정 B는 없는 것으로 본다. 계획판: 프로젝트 문서 `claude/seoks-새판-서버이전-1판-2026-11-28.md`.
- 할 일: ① 9개 저장소의 `.github/workflows/*.yml` 전부를 표로(이름·KST 시각·run 단계·비밀값 이름·외부 접속 주소·커밋 경로·12/1 아침에 꼭 필요한가) ② 그 작업들을 O-hq-7의 `core/runner/jobs.json` 항목으로 옮겨 적고, 클라우드 작업 환경에서 한 번씩 돌려 걸린 시간을 적는다(비밀값 필요한 것은 건너뜀) ③ 문서는 `core/runner/README.md` ④ 워크플로 yml은 지우지 않고 맨 위에 `# 2026-11-28부터 아마존 서버(core/runner)가 대신 돌림 — 깃허브 복구 뒤에도 켜지 말 것` 한 줄 + schedule 줄 주석 — 단, 서버가 실제로 도는 것을 확인하기 전까지는 갈래 `wip/actions-off`에 준비만.
- ③ 덧붙임(O-hq-6, 선생님 승인 11/28 14:31 — O-picker-4 회신): chart-daily를 대신 돌릴 때 `chart/tools/sayo.py flags`도 한 번 돌려 data/sayo/flags.json을 올린다(토큰 없음).
- 예약은 만들지 않는다.
- 실행: A 실행기
- 참고(14:36에 첫 판으로 시작한 실행기 결과, 회신 `replies/2026-11-28-1450-hq-O-hq-5.md`): 워크플로 표·잰 시간은 `core/ops/actions-fallback.md`, yml 그대로 돌리는 도구 `core/tools/run_actions.py`(jobs.json cmd를 이 한 줄로 쓸 수 있음), Pages·raw 404 대비 읽기 `core/tools/ghfetch.py`(신선도 감시·정시 기록·모델 엔진에 적용). top100/daily·bridge-model은 실제로 돌려 올림.

## O-hq-6 작은 일 셋 — Picker flags·회신 읽음 표시·구구탑 주소 기록 (11/28 14:35)  [상태: 완료(11/28)]
- ① O-picker-4 '지휘 본부 판단 필요' → 넣음(선생님 승인 11/28 14:31): O-hq-5에 "chart-daily를 대신 돌릴 때 `chart/tools/sayo.py flags`도 한 번" 줄 더하고, 지금 flags를 한 번 다시 계산해 올린다. ② `replies/LAST_READ` → 2026-11-28 13:35. ③ CLAUDE.md 3절 구구탑 줄에 https 하위 주소 이전 기록만(projects.json url은 그대로).
- 실행: A 실행기

## O-hq-7 서버 실행기 `core/runner/` (11/28 14:41)  [상태: 완료(11/28 15:10 — A 실행기, 서버 설치는 구구탑 프로젝트 몫 — 회신의 설치 글)]
- 할 일: `jobs.json`(name·cron KST·repo·cmd·env 이름만·timeout_min·commit·after·enabled — Actions 전부 + 배포 5개 deploy_cf.py, Picker chart-daily 뒤 `chart/tools/sayo.py flags`) · `runner.py`(표준 라이브러리, systemd 타이머 1분, 한 번에 하나, nice 15·메모리 상한, `/srv/seoks/repos/<repo>` 얕게, 바뀐 것만 커밋·pull --rebase·push, `core/ops/runner_log.jsonl` 하루 한 번 묶어 커밋, 같은 날 성공이면 건너뜀·작업별 잠금·2연속 실패면 회신, 놓친 것 한 번 줍기, `--dry`·`--run`) · 비밀값은 서버 `/etc/seoks/secrets.env`(600)만, 저장소엔 `secrets.example` · `bootstrap.sh`(멱등, 구구탑 서비스·포트·nginx·인증서는 안 건드림) · 시험(`--dry` + 비밀값 없는 작업 하나 `--run`, 커밋은 `wip/runner-test`) · 회신에 구구탑 프로젝트에 전할 설치 글·선생님이 넣을 비밀값 이름·끌 수 있게 된 Claude 예약 목록.
- 예약은 만들거나 끄지 않는다(지휘 본부 몫).
- 실행: A 실행기

## O-hq-8 구구탑 https 주소 교체·서버 운영 경계 기록·서버 토큰 한 줄 (11/28 16:17)  [상태: 완료(11/28 16:45 — A 실행기, 회신 replies/2026-11-28-1640-hq-O-hq-8.md)]
- ① 구구탑 https 완료(구구탑 16:00 확인) → `home/app.js` SECTIONS 구구탑 href·`projects.json` 구구탑 url을 `https://gugutop.seoks.app/`로, CLAUDE.md 3절·README '읽는 곳' 표 정리, 점검·배포 확인. ② 선생님 결정(16:14): 게임·앱이 쓰는 서버의 설치·운영은 각 앱 프로젝트가 독립적으로, 지휘 본부는 이름·한 줄 소개·주소·표지로 홈페이지 배치만 → hq.md 한 창구 원칙·seoks-ledger `mail/README.md`에 한 줄. 본부 실행기 `core/runner`는 본부 자체 일(구구탑 서버에 설치 — 선생님 16:15). ③ `mail/gugutop/out/`에 답장. ④ 서버 토큰: 구구탑이 `/etc/seoks/secrets.env`에 `GITHUB_TOKEN=`(root 600)·`sudo seoks-set-token` → runner·bootstrap·seoks-secret·git-cred가 `GITHUB_TOKEN`도 읽고, 파일 소유자가 root여도 돌게, 값이 화면·로그에 안 남게. 설치 글·한 줄 판. ⑤ 회신.
- 실행: A 실행기

## O-hq-9 서버 실행기 1GB 모드 (11/28 16:27)  [상태: 완료(11/28 16:55 — A 실행기, 회신 replies/2026-11-28-1650-hq-O-hq-9.md)]
- 서버(확정): Lightsail 1GB RAM·2 vCPU·40GB SSD, 게임(:80)·Caddy(:443)·Nova(:8787) 상주. 선생님 결정 "1GB 그대로, 대안으로"(16:23), 아이들 게임 시간 13:00~21:00(주말 포함, 21시 뒤 게임 없음 — 16:24).
- 할 일: ① 서버 전체 잠금 하나(flock)로 동시에 하나만, 아침 06:00~08:45 우선순위 풍향계 → Picker → Paper 수집 → Bridge → 배포 ② 시간대 한도: 21~13시 MemoryHigh 650M/Max 750M, 13~21시 300M/350M + `heavy: true` 작업은 21시 뒤로, 무거운 정기 작업(stock-fund·하루 정리)은 21~05시로 ③ bootstrap: zram(zstd)·디스크 스왑 2GB 뒤 순위·swappiness, 게임·Caddy·Nova drop-in `OOMScoreAdjust=-500`, 본부 작업 +500, OOM이면 재시도 1번(게임 시간이면 21시 뒤) ④ 작업 다이어트: peak RSS를 runner_log에, 큰 작업 재서 README 표, 장중 고리 간격 넓히기·news-data 한 벌(sparse·얕게)·stock-fund 주 1회 나눠 받기·설치 최소(앱 로직은 안 바꿈) ⑤ `where: cloud|server` 후보 ⑥ O-hq-8 토큰 정리 확인 ⑦ 시험: `--dry` + 750M 흉내로 큰 작업 2개 실제 실행 ⑧ 회신(메모리 표·아침 끝나는 예상 시각·cloud 후보·설치 한 줄·비밀값 이름).
- 실행: A 실행기

## O-hq-10 블록팡 카드 등록 — 새 홈 놀이 섹션·옛 가판대 (11/28 16:37)  [상태: 완료(11/28 17:05 — A 실행기, 회신 replies/2026-11-28-1705-hq-O-hq-10.md)]
- 선생님 요청 "블록팡 홈페이지에 같이 넣어줘"(16:36). 새 게임 블록팡 M1(혼자 하는 테트리스, 버튼·손가락 밀기, 젤리 블록·효과음, 최고 기록 저장, 휴대폰용), 주소 `https://blockpang.3-34-169-45.sslip.io/`(구구탑 서버, 구구탑 프로젝트가 올림 — 16:14 결정대로 본부는 배치만).
- 할 일: ① `home/app.js` 놀이 섹션 구구탑 다음·오목 앞에 카드, 한 줄 소개 "젤리 블록이 톡톡 터지는 손가락 테트리스", 블록팡다운 SVG 표지(hub.js buildCover 새 style) ② `projects.json` 한 덩어리(id blockpang, tab play, group always, static) ③ 가판대 단추는 넣지 않음(아이들 전체 화면 게임) ④ CLAUDE.md 3절·README '읽는 곳' 한 줄, 점검·배포·/play/·블록팡 주소 확인 ⑤ 회신. 주소가 `blockpang.seoks.app`으로 바뀌면(선생님 DNS + 구구탑 Caddy) url만 교체.
- 실행: A 실행기

## O-hq-11 계정 B 완전 삭제 (11/28 23:00 선생님 "모든 정보에서 계정 B는 아예 빼고 판을 다시 설계 해")  [상태: 완료(11/29 06:55 — A 실행기, 회신 replies/2026-11-29-0655-hq-O-hq-11~14·desk-2.md)]
- ① `handover.json` 모든 항목 `b_off` = "2026-11-28 B 없음(선생님 결정)" → 점검 모드로만 돌던 A 예약이 본 실행으로. 예약 지시문에서 지울 'b_off 점검 모드' 문장 목록은 회신에(예약 고치기는 지휘 본부). ② 허브(CLAUDE.md, REMODEL.md, PLAN.md, paper_move.md, orders/README.md·b-account.md, projects/*.md, STATUS.md)·news-data(CLAUDE.md, EDITOR.md, WEEKLY.md, PC_COLLECT.md, MONTHLY.md)의 계정 B 언급 삭제 → "계정 A 단일". b-account 주문 [상태: 폐기(B 없음)]. 지운 곳 목록은 회신에.
- 실행: A 실행기

## O-hq-12 수집 통로 전수 점검 (11/28 23:00 선생님 "확실히 체크.. 허접한 일간지 발행할거면 안하는게 나아")  [상태: 완료(11/29 06:55 — A 실행기, 결론: 12/1 재료 부족 — 서버 미가동, 회신 replies/2026-11-29-0655-hq-O-hq-11~14·desk-2.md)]
- 통로마다: 마지막 성공 시각 / 지금 돌리는 주체 / 이 세션 실제 호출 결과(키 필요한 것은 비밀값 이름만) / 12/1 04:26 전 도착 ○△× / 대안·선생님 할 일. 대상: Finviz, Yahoo(일봉·장중), 네이버, FRED, OpenDART, ETF 합의, 텔레그램, Reddit, 유튜브, X 7갈래·한경, 리포트(바탕화면·드라이브 소몽), Gemini·GPT 리서치, 풍향계 06:02, 중앙 스냅샷 06:01, 배포 deploy_cf. 서버 runner 실제 가동·jobs.json 누락·비밀값 이름 누락. 결론 한 줄 + news-data EDITOR.md '발행 최소 재료 기준' 초안(제안만).
- 실행: A 실행기

## O-hq-13 텔레그램·Reddit·유튜브 수집을 서버로 (11/29 06:31 선생님 "깃허브 액션 기능을 아마존 서버에 구현")  [상태: 완료(11/29 06:55 — A 실행기, jobs.json 세 작업·시험 작업 probe-social, 서버 가동 대기, 회신 replies/2026-11-29-0655-hq-O-hq-11~14·desk-2.md)]
- ① news-data 워크플로·수집 코드 방식 조사 ② `core/runner/jobs.json`에 세 작업(03:40·04:31·05:30, 21~13시 창 750MB 안, 시간 한도·nice), 비밀값 이름만 ③ 데이터센터 IP 차단 위험 점검 + 오늘 낮 '시험 작업' 1회, 막히면 대안(Reddit OAuth, 유튜브 Data API·자막은 선생님 컴퓨터 수집에 얹기) ④ runner 기록에 peak RSS 칸.
- 실행: A 실행기

## O-hq-14 저장 구조 (11/29 06:28 선생님 질문 — 권고: 글·코드 깃허브 / 그림·영상 R2 / 화면 Cloudflare / 계산·백업 아마존)  [상태: 완료(11/29 06:55 — A 실행기, 계획·백업 작업(드라이브 묶음은 새 키 필요로 꺼 둠), 회신 replies/2026-11-29-0655-hq-O-hq-11~14·desk-2.md)]
- ① 저장소별 크기·그림·영상 용량 상위 조사 ② R2 이전 계획안(버킷·media.seoks.app·토큰 권한·deploy_cf.py 주소 바꾸기) — 옮기지 않음 ③ jobs.json 백업 작업(매일 03:00 mirror 7일, 매주 일요일 드라이브 'AI/Seoks App/백업') ④ 저장소별 하루 푸시 수(7일)·묶어 올리기 안 ⑤ cloudflare.env → 서버 secrets.env 이전 절차(서버 가동 확인 뒤에만).
- 실행: A 실행기

## O-desk-2 Seok's Bridge 포트 변화 표 (11/28 23:00 선생님 "날짜 별로 2 모델의 포트 변화를 쉽게 확인할 수 있는 테이블")  [상태: 완료(11/29 06:55 — A 실행기, port_table.py·desk 표, 회신 replies/2026-11-29-0655-hq-O-hq-11~14·desk-2.md)]
- desk/ Model Book에 Alpha·Keel 날짜별 표: 행=날짜, 열=종목·비중%·그날 매매(+/−, 색)·현금·그날/누적 수익률·S&P 500. 기본은 바뀐 종목만, 행 누르면 펼침, 휴대폰 가로 스크롤 없이. core/model 장부에서 코드로 생성(새 수집 없음), Bridge publish 흐름에 붙이고 RUN.md 한 줄. 모델 포트만(개인 계좌·My Book 금지).
- 실행: A 실행기

## O-hq-15 서버 2GB 모드 (11/29 06:41 선생님 "지금 아마존 서버 2g로 업데이트 했어. 잘 되는지 확인해보고.. 최대 메모리를 쓰는 타임이 몰리지 않게만 하면 될듯")  [상태: 완료(11/29 07:05 — A 실행기, 서버 실행기는 아직 미가동 — 선생님이 칠 줄은 회신 맨 위, 회신 replies/2026-11-29-0700-hq-O-hq-15.md)]
- ① 가동 확인(흔적: runner_status·서버 커밋·실패 회신) — 안 섰으면 선생님이 Lightsail 터미널에 칠 줄을 회신 맨 위에 ② 1GB → 2GB 모드: 메모리 상한 13~21시 약 700MB, 21~13시 약 1.4GB, zram 유지·크기 조정, 무거운 작업 하나 + 가벼운 작업(100MB 아래) 1개 동시 ③ 모든 작업의 예상 최대 메모리 시간표 — 200MB 넘는 작업이 같은 10분 칸에 둘 이상 오지 않게(발행 사슬·텔레그램 03:40·04:31·05:30은 지킴) ④ 오늘 12시 전 '시험 작업' 1회(텔레그램·Reddit·유튜브 --dry, peak RSS) ⑤ REMODEL.md·서버 문서 '1GB 모드' → '2GB 모드'.
- O-hq-13(같은 jobs.json)이 끝난 뒤 ②~④.
- 실행: A 실행기

## O-bridge-보유변화 Seok's Bridge 모델별 일별 보유 변화와 교체 이유 (11/29 07:25 선생님 "모델 포트폴리오의 일별 종목 변화가 보여지면 좋겠어. 두 모델 각각.. 빠지고 들어온 건 표시가 되고.. 표시 클릭하면 간단한 이유 설명")  [상태: 완료(2026-11-29 07:38 — A 실행기, 회신 replies/2026-11-29-0738-bridge-보유변화.md, 77a7a48)]
- 엔진: `core/model/holdings.json` — 거래일마다 두 모델(m1 Alpha·m2 Keel)의 장 마감 보유(pos t·w·sh, cash_w)와 그날 in·out·chg(order_id·reason·edition·links). 첫날 base(전액 현금), 지난 날은 trades.jsonl로 되살림, 엔진이 매일 그날 줄을 덧붙임(덧붙이기만). 조건·손절로 빠진 것은 조건 문장, 사유가 비면 판 총평 링크 + "판 총평 참고".
- 화면: desk 모델 탭 「보유 변화」 — 모델 고르기, 날짜별 비중 순 칩, + 새로 / − 빠짐 / ▲▼ n%p(2%p 넘게), 표시를 누르면 이유 한두 문장 + 근거 링크, 변화 없는 날 접음, 휴대폰 줄바꿈.
- 검사: publish.py에 holdings.json 모양 검사, 로컬 화면 확인, 리허설로 화요일 판이 깨지지 않는지.
- 실행: A 실행기
- 추가분(11/29 07:28 선생님 "지금 호부터 넣어줘. 변화좀 보게. 업데이트 자료로 해서"): 최신 판(11/28 호)까지 반영 확인 + 맨 위 「다음 장 예정」 줄(미체결 주문 = 점선 '예정' 칩, 손절·조건 매도는 '조건: …' 묶음) — [상태: 완료(2026-11-29 0742 — A 실행기, 회신 replies/2026-11-29-0742-bridge-보유변화-추가.md)]

## O-hq-액션서버 깃허브 액션 → 아마존 서버 빈틈 메우기 (11/29 07:10 선생님 "깃허브 액션에 기대지 말고 필요한 일은 aws 서버에 프로그램 짜서 구현해봐", 07:26 "그냥 시키는 거면 해")  [상태: 완료(2026-11-29 08:00 — A 실행기, 회신 replies/2026-11-29-0800-hq-액션서버.md)]
- 할 일: ① 9개 저장소 워크플로 전부 ↔ core/runner/jobs.json 대조표, 빠진 것은 작업으로 ② deploy-site 정시 창 빠른 감시(06:55~07:05 news 30초, 06:25~06:35 seoks, 08:23~08:33 Bridge) ③ 서버 설치 필요 여부 ④ 비밀값 이름·skip-secret 확인 ⑤ wip/actions-off 확인(합치기는 12/1 아침 뒤 지휘 본부) ⑥ 회신 + 드라이브 「Seoks 액션 서버 이전 2026-11-29」
- 완료 기준: 대조표의 모든 워크플로가 서버 작업 또는 '안 옮김(까닭)'으로 맞고, 정시 창 배포가 30초 감시로 돈다(`runner.py --dry` 확인).
- 실행: A 실행기

## O-hq-16 신호줄 — 이벤트 → 앱 깨우기 (11/29 07:45 선생님 "일단 신호줄 만들어두고 한번만 해보면서 테스트")  [상태: 완료(2026-11-29 08:22 — A 실행기, 서버 감시 가동·시험 no-token까지, 실제 깨우기는 SIG_TOKEN_HQ 뒤 — 회신 replies/2026-11-29-0822-hq-O-hq-16.md)]
- 판: 허브 `core/signal/<앱>/inbox/<YYYYMMDD-HHMM>-<제목>.md`(지휘 본부는 `core/signal/hq/inbox/`). 비공개 내용은 seoks-ledger `mail/` 규칙으로 두고 편지에는 경로만. 편지 틀: 보낸 곳·받는 곳·급함(즉시/다음 정기)·할 일·읽을 파일·마감·회신 받을 곳.
- 감시: 서버 실행기 작은 자리 작업 `signal-watch` — 1분마다 허브 머리 커밋을 보고 마지막 본 커밋 뒤 새 inbox 편지를 찾음(코드라 토큰 0).
- 깨우기: '즉시' 편지면 그 앱 예약을 API 트리거로 부름(`POST https://api.anthropic.com/v1/claude_code/routines/{id}/fire`, Bearer 앱별 토큰 `SIG_TOKEN_<앱>`, 본문 `text`에 편지 경로). 서버 장부 `state/signal_fired.jsonl`로 중복 막기, 같은 앱 10분 1회·하루 상한, 실패 2회 재시도 뒤 hq/inbox에 실패 편지, 화~토 04:20~08:45 발행 예약은 미룸.
- 할 일: core/signal/README.md, core/runner/signal_watch.py + jobs.json 작업, core/signal/routes.json. 한 번 시험(hq 짝, 토큰 없으면 --dry). 앱 예약 지시문 맨 앞 단락은 회신에만(예약 수정은 지휘 본부 몫).
- 실행: A 실행기

## O-hq-17 신호줄 실제 연결·시험 — 받는 곳 = 「Seoks 신호 수신기」 하나 (11/29 08:38 선생님 "너가 할것 다하고", 08:56 신호줄 토큰 입력 완료)  [상태: 완료(2026-11-29 09:08 — A 실행기, 시험 성공: 09:01 편지 푸시 → 09:02 수신기 깨움 → 09:03 회신, 회신 replies/2026-11-29-0908-hq-O-hq-17.md)]
- 사정: 채팅에서 만든 예약은 API 트리거를 붙일 수 없어, 선생님이 claude.ai/code/routines 에서 API 트리거만 있는 새 루틴 「Seoks 신호 수신기」(trig_01BMFPhUT8AhYNuoinpm4L2Q, 저장소 허브·seoks·news-data·seoks-ledger)를 만듦. 서버 비밀값 `SIG_TOKEN_hq`에 그 토큰(08:57 지휘 본부 확인).
- 할 일: routes.json 모든 앱의 '즉시' 깨우기 대상을 이 루틴 하나로(token_secret SIG_TOKEN_hq), 앱별 예약은 '받는 곳' 기록으로 남김 · signal_watch.py 실제 호출(장부·10분 1회·하루 상한·04:20~08:45 미룸 유지) · README 반영 · hq 시험 편지 1장 → 15분 안 회신 확인 · 회신 + 알림.
- 실행: A 실행기

## O-hq-18 예약 ↔ 신호 교차 점검·충돌 방지 (11/29 09:15 선생님 "예약이랑 신호 꼬이지 않게 크로스 체크 하고 확인 잘해봐. 신호 시스템이 좋을듯")  [상태: 완료(2026-11-29 10:00 — A 실행기, 겹침 위험 7곳 막음·실행기 축소 안은 선생님 확인, 회신 replies/2026-11-29-1000-hq-O-hq-18.md)]
- ① core/signal/README.md '겹침 규칙' 절(done/·'처리:' 줄이면 끝 · 받는 앱 정기 예약이 돌거나 30분 안이면 '정기 예약 뒤로 미룸' 적고 inbox에 둠 · 회신 급함 기본 '다음 정기'·하루 즉시 전체 20회 · 같은 주문 '진행'이면 손대지 않음 · 화~토 04:20~08:45 발행 저장소 쓰기 금지) ② signal_watch.py 점검(대상 수신기 하나, 장부·10분 1회·하루 상한·아침 창, watch/cron 이중 호출 잠금) ③ 앱 정기 예약 지침에 미룸 편지 줍기 한 줄(news-data EDITOR.md·WEEKLY.md, core/bridge/RUN.md, chart/SAYO.md, seoks DAILY.md, top100-work doc/실적갱신_절차.md, core/projects/hq.md) ④ 교차 점검표 ⑤ 실행기 정기 축소 안(회신에만).
- 실행: A 실행기

## O-desk-주간표 Seok's Bridge 화면 개편 — 지난 호 오른쪽 위·모델 작은 그래프 2개·주간 표 (11/29 09:53 선생님 "지금 즉시 수정해서 반영해줘")  [상태: 완료(2026-11-29 10:10 — A 실행기, 회신 replies/2026-11-29-1010-desk-주간표.md, 7f8d617)]
- ① 머리줄 신선도 표시(#fresh) 없애고 그 자리에 「지난 호」 고르기(#arch 옮김) ② 모델 탭 위 큰 누적·낙폭 그래프 → 작은 그래프 2개 나란히(Alpha·Keel, SPY·QQQ 옅게, 마지막 값, 낙폭 한 줄, 390px 쌓기) ③ 주간 표: 가로 그 주 거래일(휴장 표시)+'주간', 세로 Alpha·Keel·S&P 500·나스닥 100, 모델 칸 포트 요약+일간 수익률, ◀ 지난주 · 이번 주 ▶ ④ 옛 날짜별 포트 변화 표(O-desk-2)는 '전체 날짜 보기'로 접음 ⑤ 데스크톱·390px 확인, publish.py 검사, seoks.app/desk/ 확인 ⑥ 회신·드라이브 문서. 「보유 변화」는 그대로.
- 추가(11/29 10:15 선생님 "오르면 빨강, 내리면 파랑으로 가자"): 주간 표·작은 그래프 수익률 색을 화면 전체와 같게 빨강(+)·파랑(−)으로 — [상태: 완료(2026-11-29 10:20, a0abf4c, seoks.app 반영 10:19)]
- 실행: A 실행기

## O-hq-19 Paper 지면 바꿈 뒷일 — 유튜브 수집 끄기·발행 기록 DB 원장에 (11/29 10:06~10:16 선생님이 편집국 대화에서 직접 지시, 10:27 "유튜브 뺐으니 자료 수집하고 예약도 다 정리해줘" — 급함, 지금)  [상태: 완료 11/29 10:50 신호 수신기 — 회신 replies/2026-11-29-1050-hq-O-hq-19.md]
- 사정: 선생님 지시 "유튜브 정보 수집해서 쓰는건 빼자. 이건 별의미 없는듯" · "발행한 내용들은 어딘가의 db에 잘 담아줘. 나중에 평가할 때 쓰게". 편집국이 지침(news-data EDITOR.md 맨 위 '★ 지면 바꿈')·화면·도구(tools/archive.py, data/archive/*.jsonl — 지난 13호 채움)는 바꿨다. 서버 작업표는 지휘 본부 몫이라 넘긴다.
- 할 일: ① `core/runner/jobs.json`의 `nd-youtube` 작업을 **지금** 끈다(편집국 쪽 prep_digest.py는 이미 유튜브 브리프를 안 만듦 — news-data 커밋). 다른 예약·지시문·`core/runner/README.md` 표·신선도 감시(fresh/feeds.json)·memprobe 단계에 유튜브가 남아 있으면 같이 정리(04:31 Gemini 유튜브 요약 — 신문이 더 쓰지 않음, Gemini 비용 0으로). probe-mem의 youtube 단계도 필요 없음. ② 얼리기(seoks-ledger freeze)에 news-data `data/archive/`(paper_items·paper_column·seokonomy.jsonl, 추가만)를 넣어 태그와 함께 원장으로. ③ (선택) 채점: core/scores가 seokonomy.jsonl 매수 관심·매도 검토(발행 때 가격 price)와 paper_items 종목을 4·13주 뒤 수익률로 채점할지 지휘 본부가 정함.
- 완료 기준: 12/1 아침 nd-youtube가 안 돌고, 다음 얼리기 태그에 archive 파일이 있음.
- 실행: A 실행기

## O-hq-20 서버 실행기: 풍향계 신호가 늘 auto로 처리됨 — keys-what 고치기 (11/29 11:11 선생님 "이거 체크" — 증시 풍향계 프로젝트가 확인)  [상태: 완료(2026-11-29 11:20)]
- 원인(재현함): `runner.py` `watch_check`가 실제로 바뀐 경로가 아니라 감시 묶음 이름 `seoks@main:.github/triggers/auto,…,data/manual.json`을 `RUNNER_CHANGED`로 넘긴다. `checks.py keys_what`은 그 문자열 안에 `.github/triggers/<이름>`이 들어 있나를 auto부터 차례로 보므로 **늘 auto**가 뽑힌다. collect·notify·check·factors 신호와 data/manual.json(recalc)이 모두 auto로 처리된다. 11/29 11:02 factors 신호 두 번이 auto로 처리됨(주말이라 건너뜀). `RUNNER_CHANGED`를 읽는 곳은 keys_what 하나뿐이라 다른 작업은 영향 없음.
- 급함: 지금은 seoks 깃허브 액션 keys-work가 아직 켜져 있어 notify·recalc도 그쪽이 처리한다. **wip/actions-off를 합치기 전에** 고쳐야 한다. 안 고치고 합치면 화~토 06:38 notify 신호(아침 알림)와 웹 지표 반영(recalc)이 auto로 처리돼 알림이 안 나간다.
- 할 일(시험한 패치, 증시 풍향계 대화가 seoks 복제본에서 확인 — factors가 가장 최근일 때 `factors`, 이전 코드는 `auto 신호`): `keys_what`이 신호 파일 다섯과 data/manual.json 가운데 **가장 최근에 커밋된 것**을 고르게 한다(작업 폴더가 seoks라 `git log -1 --format=%ct -- <경로>`로 셈).
```diff
diff --git a/core/runner/checks.py b/core/runner/checks.py
index e1e811d..b224040 100755
--- a/core/runner/checks.py
+++ b/core/runner/checks.py
@@ -64,17 +64,21 @@ def freeze_done():
     return 0 if ok else 1
 
 
+def _last_commit_ts(path):
+    r = subprocess.run(['git', 'log', '-1', '--format=%ct', '--', path], capture_output=True, text=True)
+    return int(r.stdout.strip() or 0) if r.returncode == 0 else 0
+
+
 def keys_what():
-    ch = os.environ.get('RUNNER_CHANGED', '')
-    trig = None
-    for name in ('auto', 'collect', 'notify', 'check', 'factors'):
-        if f'.github/triggers/{name}' in ch:
-            trig = name
-            break
-    if trig is None and 'data/manual.json' in ch:
+    """seoks 신호 파일 중 '가장 최근에 커밋된 것'을 고른다.
+    RUNNER_CHANGED에는 실제로 바뀐 경로가 아니라 감시 묶음 이름(`seoks@main:<감시 경로 전부>`)이 들어오므로
+    이름에 들어 있나로 고르면 늘 맨 앞의 auto가 뽑혔다(11/29 증시 풍향계 프로젝트가 찾음 — factors 신호 2번이 auto로 처리됨)."""
+    cand = {name: _last_commit_ts(f'.github/triggers/{name}') for name in ('auto', 'collect', 'notify', 'check', 'factors')}
+    cand['recalc'] = _last_commit_ts('data/manual.json')
+    trig = max(cand, key=lambda k: cand[k]) if any(cand.values()) else 'check'
+    if trig == 'recalc':
         print('recalc')
         return 0
-    trig = trig or 'check'
     if trig == 'auto':
         print('auto 신호')
         return 0
```
- 다른 안(더 넓음): `watch_check`가 감시 묶음 이름 대신 `git diff --name-only <옛 head> <새 head>`로 실제 바뀐 경로를 넘긴다. 다른 작업에도 쓸모 있지만 고칠 곳이 많아, 우선 위 패치를 권한다.
- 완료 기준: 서버에서 `cd <seoks 복제본> && python3 core/runner/checks.py keys-what`이 가장 최근 신호 이름을 찍고, factors 신호 한 번이 factors로 돎(data/runs/factors_last.json 시각이 바뀜). 회신 한 장.
- 실행: A 실행기(지휘 본부 소관 — core/runner)


## O-hq-바이오스폐간 바이오스 폐간 — 가판대·seoks.app에서 내리기 (11/29 11:06 선생님 "바이오스 폐간 할꺼야. 가판대에서도 내려줘")  [상태: 완료(2026-11-29 11:25 — A 실행기, 회신 replies/2026-11-29-1125-hq-바이오스폐간.md, 4944c0d)]
- 지휘 본부가 바이오스 예약 4개(기획 회의·제작·발행·공개 확인)를 이미 껐다.
- 할 일: projects.json에서 바이오스 카드를 빼고(summaries.json 바이오스 줄은 그대로), 서버·배포·요약·신선도에서 바이오스를 기다리는 곳을 빼고, STATUS.md에 한 줄. 지난 호 주소 seoks.app/bios/는 그대로 둔다.
- 실행: A 실행기(지휘 본부 바로 실행)

## O-hq-바이오스폐간-2 바이오스 지난 호 주소까지 없애기 (11/29 11:09 선생님 "지난호 주소도 다 없애줘. 선택과 집중을 해야겠어")  [상태: 완료(2026-11-29 11:30 — A 실행기, 회신 replies/2026-11-29-1130-hq-바이오스폐간-2.md, 410cc05)]
- 위 주문의 '지난 호 주소 seoks.app/bios/는 그대로 둔다'를 바꿈. deploy_cf.py 배포 묶음·서버 deploy-site 감시·받기·신호줄 routes.json에서 bios를 빼고, /bios/·/bios/*는 홈으로 302(Pages는 404.html이 없으면 없는 주소에 홈을 200으로 줌). summaries.json은 기록이라 그대로, hangseokemail-spec/bios 저장소는 지우지 않음(선생님 몫).
- 실행: A 실행기(지휘 본부 바로 실행)

## O-hq-신호알림 신호 처리 한 줄 알림 + 급함 표기 규칙 + 모든 앱에 공지 (11/29 11:12 선생님 "바로 바꿔줘. 애들한테도 다 전달해주고.. 급한건 즉시라고 표기하라고")  [상태: 완료(2026-11-29 11:27 — A 실행기, 회신 replies/2026-11-29-1127-hq-신호알림.md)]
- 할 일: ① 신호 수신기·주문서 실행기가 편지·우편함에 답하면 PushNotification 한 줄("<보낸 앱> 질문: <요지> → <한 일/답>") — core/signal/README.md·core/projects/hq.md·core/orders/README.md ② 급함 표기: 급한 일은 `급함: 즉시`, 나머지 `급함: 다음 정기` — core/signal/README.md·seoks-ledger mail/README.md ③ 신호줄 앱·우편함 앱 모두에 공지 편지, 실행기가 고칠 수 있는 앱 지침에 한 줄 ④ 회신
- 완료 기준: 위 문서 고침, 공지 편지, 앱 지침 한 줄, 회신 한 장
- 실행: A 실행기

## O-hq-서버우편함 서버 우편함 — 계정 B 독립 앱 ↔ 지휘 본부 (11/29 12:02 선생님 "지금해. 서버 우편함 만들고..")  [상태: 완료(2026-11-29 12:25 — A 실행기, 회신 replies/2026-11-29-1225-hq-서버우편함·picker화면.md · root 설치는 드라이브 「서버 우편함 설치 2026-11-29」로 지휘 본부가)]
- 할 일: 서버 /srv/seoks/mailbox/in/<앱>/(B → 본부)·out/<앱>/(본부 → B), ubuntu가 읽고 쓰게(그룹), README(편지 틀·급함·키·개인 정보 금지). 러너 작업 `mailbox-bridge`(키 없음, 작은 자리): in 새 편지 → 허브 core/signal/hq/inbox/로(원본 in/<앱>/sent/), 허브 core/signal/<B 앱>/inbox/(routes.json `via: mailbox`) → out/<앱>/, 개인 정보 의심 편지는 seoks-ledger mail/<앱>/in/. root 설치는 드라이브 「서버 우편함 설치 2026-11-29」(영어, base64+sha256). paldo·gugutop·blockpang·chilgyo 폴더, core/signal/README.md·core/projects/hq.md·core/runner/ports.md 한 줄씩.
- 완료 기준: 작업공간 시험(가짜 우편함으로 들어옴·나감·개인 정보·키 보류), 설치 문서, 작업표 줄, 회신.
- 실행: A 실행기
- (지휘 본부가 실행기에 덧붙인 말(11/29 12:0x)을 실행기가 옮겨 적음)

## O-hq-질문폐간 Seok's Question(호기심 탭) 폐간 — 가판대·seoks.app에서 내리고 주소까지 닫기 (11/29 12:51 선생님 "호기심 탭 없애주고.. 가판대에서 질문 다 지워줘. 이거 폐간. 관련 내용 다 정리해줘")  [상태: 완료(2026-11-29 12:59 — A 실행기, 회신 replies/2026-11-29-1259-hq-질문폐간.md, e14070c)]
- 할 일: projects.json 호기심 탭·question 카드 빼기(summaries.json은 기록으로 둠), curious/ 사본 지우기·hub.js 꼬리표 올리기, 배포 묶음 CLOSED로 /question/·/curious/ 302, 서버 작업표·신호줄·요약·신선도에서 question 빼기, CLAUDE.md·README·STATUS.md 반영, 배포 깨워 curl 확인. 허브 question/ 폴더는 지우지 않음(선생님 몫).
- 실행: A 실행기(지휘 본부 바로 실행, 토큰 한도 40만 — 바이오스 폐간과 같은 방식)
- (지휘 본부가 실행기에 덧붙인 말(11/29 12:5x)을 실행기가 옮겨 적음)

## O-hq-StreetMP-1 증권사 모델 포트폴리오 수집기 만들기  [상태: 완료 — 지휘 본부가 11/29 직접 처리, core/mp/README.md 수집 상태 표]
- 배경: 2026-11-29 선생님 지시. Bridge `desk/`에 Street MP 탭과 Brief 'Street MP' 칸을 이미 넣었다(커밋 5c1a84e). 화면은 `core/mp/latest.json` 하나만 읽는다. 형식·시리즈·원천은 `core/mp/README.md`. KB 두 시리즈는 받을 방법이 생길 때까지 넣지 않는다.
- 할 일:
  1. `core/mp/collect.py` + `.github/workflows/core-mp.yml`(코드만, 토큰 0). 평일 17:47·22:47 KST(UTC 08:47·13:47 월~금)와 수동 실행. 화~토 04:20~08:45 KST에는 쓰지 않는다.
  2. 시리즈마다 새 호를 찾는다: 네이버 리서치 목록(finance.naver.com/research/invest_list.naver·market_info_list.naver, 증권사 번호 신한 21·한화 16·하나 57·iM 61·키움 39), 삼성 samsungpop 리서치 목록(Global Portfolio), 미래에셋 리서치 목록(글로벌 (ETF) 주식 전략). 제목 규칙으로 시리즈를 가리고, 이미 받은 호는 건너뛴다.
  3. PDF 표에서 티커 목록과 편입·편출 표기를 pdfplumber로 뽑는다. 뽑기가 실패하거나 종목 수가 지난 호와 크게 다르면 그 호는 `core/mp/review/`에 남기고 latest.json에 올리지 않는다.
  4. `core/mp/<id>/<발간일>.json`(추가만)과 `core/mp/latest.json`(README 형식, `fresh`·`added`·`dropped` 계산)을 쓰고 커밋한다. 비중 숫자·리포트 문장은 공개 파일에 쓰지 않는다.
  5. 지금 바로 한 번 돌려 시리즈별 최신 호로 첫 latest.json을 만든다. 손으로 확인한 호만 올린다.
  6. 실패한 원천(목록이 안 열림·PDF가 막힘)은 회신에 원인과 대안을 적는다.
- 완료 기준: seoks.app/desk/#street 에 시리즈 8개(신한 2·삼성·한화·iM·미래에셋·하나·키움 참고)가 실제 최신 호로 보이고, Brief에 Street MP 칸이 나온다. 회신 한 장 + PushNotification 한 줄("Street MP 첫 수집 — 성공 N, 실패 N").
- 실행: A 실행기

## O-hq-리허설1 이전 리허설(11/29)에서 나온 예약 고침 — 예약 실행 중에는 예약을 고칠 수 없어 지휘 본부 대화로 넘김  [상태: 완료(2026-12-09 13:20 전략실 채팅 — 석스님 13:10 "이런거 빠르게 처리해.. 계정b랑 나눠서": ① 풍향계 코멘트 05:56은 WIKI 시각표대로 이미 바뀜 ② due.json은 이제 github.io·seoks.app 둘 다 200 ③ 가판대 요약 예약은 12/2 꺼짐 — 고칠 대상 없음)]
- 왜: 11/29 15:23 이전 리허설이 update_trigger를 불렀으나 "예약 실행 중에는 예약을 바꾸려면 선생님 승인이 필요"로 막힘. 자세한 표는 core/ops/rehearsal-2026-11-29.md.
- 할 일(지휘 본부 대화에서 선생님이 아무 말이나 한 번 하면 그 턴에서 처리 — 승인 창이 뜸):
  1. **현황판 아침 코멘트 trig_0194Mwb8LLKN9Kwm3iyBpxzG**: 시각 `CRON_TZ=Asia/Seoul 56 5 * * 2-6`(06:12 → 05:56, seoks DAILY.md 시각표), 지시문 4절을 "DAILY.md 맨 위 06:30·06:40 시각표가 우선, 숫자는 서버 keys-work-auto(06:05~), 마감 넘겨 기다리지 않음 — '07:00 예비 수집까지 기다렸다가' 삭제"로. **12/1 전 꼭.** 고친 뒤 REMODEL.md 2절 표의 06:12도 05:56으로.
  2. **신선도 알림 trig_01L1Xw3RxoLb7d5MFtBbQSWn** 4절: `https://hangseokemail-spec.github.io/core/decisions/due.json`(지금 404) → 받은 허브의 `core/decisions/due.json` 파일.
  3. **가판대 요약 trig_01XA8qd26LEev9cTaikgUWeL** 4·7절: 'github.io 주소를 엽니다' → `latest.py`가 준 read 주소(이제 seoks.app — 11/29 리허설에서 latest.py 고침), 7절 확인 주소 → https://seoks.app/summaries.json.
  4. **Bridge trig_01JJNSGmP9xGq6dtXEJwHDzh**·**Bridge 모의 판 trig_01DHHJ3jiNaKpVo7CiRMWgy2**(11/30 13:23): 화면·알림 주소 hangseokemail-spec.github.io/desk/ → https://seoks.app/desk/ (모의 판 3절 ②의 링크 확인도 seoks.app에서).
  5. (판단) 배포가 두 겹: 서버 작업 deploy-site(06:47·07:02·08:32·토 07:32·13:17·22:17 + 정시 창 30초 감시)와 Claude 배포 예약 넷(06:37·07:02·08:32·토 07:32·매일 10:17~22:17 다섯 번). Claude 쪽은 하루 최대 8번 Opus 세션 — 서버가 12/1에 정시로 돌면 Claude 낮 배포(trig_013VWEGaC55HcFWqxjRdKm8V)부터 끄고, 아침 셋은 12/1~12/5 안전망으로 두었다가 끄기를 권함. 지시문의 `bios` 받기는 deploy_cf.py CLOSED가 거르므로 해는 없음.
  6. (판단) 주간 토큰 보고가 둘: trig_01Tqezb2QBtmDXiy6FfRB3VW(12/5 토 08:13, 11/28 지시 — REMODEL 9절)와 trig_01DLG6kQfD6Fubz24s6dkt2e(12/6 일 07:00, 11/29 지시 '월~토 추적, 일요일 7시 보고'). 11/29 지시가 나중이니 둘 다 둘지(12/5는 중간 보고) 12/5 것을 끌지 정하고 REMODEL 9절을 맞춘다.
- 완료 기준: list_triggers에서 1~4 반영 확인, handover.json seoks_comment.a_issue 비움.
- 실행: 지휘 본부 대화(예약 고치기는 실행기 몫이 아님 — 실행기 규칙 9)

## O-hq-자료실 공용 자료실(그림·음악·목소리·영상 한 곳) 열기와 첫 모으기  [상태: 완료(2026-12-13 B 실행기 — W50 마무리, D-hq-2026-12-13-W50마무리 ③: 공용 자료실 운영 중) · 옛 상태: 진행(2026-11-29 19:20 — A 실행기 1차 끝: README·편지 12장·힉스필드 524줄·수노 50줄·미리보기 8장. 남은 일: 수노 이어 받기(정리 기록 커서)·드라이브 지난 자료 위치 줄·힉스필드 원본 파일 길 — 회신 replies/2026-11-29-1920-hq-자료실.md)]
- 선생님 지시(11/29 18:36): "제작한 이미지, 음악 등은 공통으로 쓸 수도 있으니 모두 저장소에 모아줘. 내가 가진 제일 용량 큰 건 구글 드라이브 ai 폴더 … 모든 아이들이 쓸 수 있게 판을 짜고 어떻게 사용하라고 전체 메시지 전달해 … 힉스필드, 수노, gpt로 그린 그림들은 모아야 … 지금까지 만든 것들 모아 놓은 것도 한 곳에." 18:59 "주문서 실행기 돌려".
- 원문: claude.ai 프로젝트 문서 `claude/공용자료실-1판-2026-11-29.md`(공지 틀·앱별 몫·붙여넣기 프롬프트), 드라이브 「공용 자료실 안내 (먼저 읽기)」(1UpYIammz1qx9xFBh63-iLC0Y7MB6Gzhfj2trwQUDXAM).
- 지휘 본부가 이미 한 것(11/29 18:40, 대화): 드라이브 `AI/공용 자료실`(1f-FdVSNoL_HEDMih6ESdZNPUZ9dltk_y)과 하위 폴더, 시트 「공용 자료실 목록」(1ID8gp-UO8RkPzj2PT2TNksG3lPCBx4DLswQPFoY5sUk), 안내 문서, 옛 `음악 및 목소리` → `지난 모음`.
- 할 일: ① 허브 `core/assets/README.md`(드라이브 안내 + 폴더 id 표), `core/projects/hq.md`·`CLAUDE.md`·`core/STATUS.md` 지휘 본부 줄에 한 줄 ② 공지 편지 12장(급함: 다음 정기, 마감 12/5) `core/signal/<앱>/inbox/20261129-1900-공지-공용자료실.md` — paper·bridge·picker·stock·seoks·top100·guru13f·nova + gugutop·blockpang·paldo·chilgyo(서버 우편함) ③ 첫 모으기 목록: 힉스필드 show_generations·수노 library-list 끝까지 → 시트 `hf:<id>`/`suno:<id>`, 드라이브 지난 자료는 `drive:<id>` 위치만, `정리 기록` 탭 ④ 첫 모으기 파일: 힉스필드 원본 날짜별 zip(`그림/힉스필드/원본 묶음/<날짜>.zip`, 100MB 넘으면 나눔, 오디오·영상은 각 폴더 `힉스필드 묶음/`)과 미리보기 모음판(최대 60칸) — 최근 날짜부터, 수노 파일은 받지 않음 ⑤ 정리 담당: 21:17 정기 실행 맨 끝 「자료실 정리」 단계를 `core/projects/hq.md`·`core/orders/README.md`에.
- 완료 기준: README 올라감, 편지 12장, 시트에 번호 겹침 없이, 최근 7일 힉스필드 묶음·미리보기가 드라이브에, 회신 한 장 + PushNotification.
- 지킬 것: 지우지 않음. 키·개인 정보·아이 이름은 시트·파일 이름에 쓰지 않음. 화~토 04:20~08:45 창 규칙. 토큰 한 번 60만 이하 — 넘으면 멈추고 남은 일을 회신에.
- 실행: A 실행기
- 19:20 선생님 결정: 원본 zip 대신 힉스필드에 둠(위 ④ 바뀜 — 드라이브 연결 한 번 3MB 한도). 19:40 지휘 본부 대화가 README·hq.md 10번 반영.

## O-hq-리포트함 경제 리포트함 — 리포트 한 곳에 모으고 반영하면 반영완료로 (11/29 20:18 선생님 "경제 관련한 팀.. 리포트 수집하면 모아놓는 곳 만들어서 같이 모아두자. 반영하면 반영완료 폴더 안으로 옮겨두고.. 이거 정리해서 전체에 연락줘", 20:28 "실행기 돌려")  [상태: 완료(2026-11-29 20:50 — A 실행기, 회신 replies/2026-11-29-2050-hq-리포트함.md)]
- 지휘 본부가 이미 한 것(대화): 드라이브 AI/경제 리포트함·반영완료·반영 기록 시트·규칙 안내 문서.
- 할 일: core/reports/README.md(규칙 원본), 경제 앱 주문서마다 O-<앱>-리포트함 + 신호 편지(다음 정기), 리포트 수집 지침(PC_REPORTS.md·Street MP)에 저장 위치 바꾸기 줄, PLAN.md 3절 공용 자원 한 줄, 회신 + PushNotification.
- 실행: A 실행기

## O-hq-서브지휘선 서브 지휘선 — 드라이브 지시함 → core/dispatch/ → Actions → 신호 수신기 (11/29 21:41 선생님 "대안1, 만들어")  [상태: 완료(2026-11-29 21:50 — A 실행기, 회신 replies/2026-11-29-2150-hq-서브지휘선.md · Actions가 계정 단위로 꺼져 있어 상태 '액션 막힘 — 줍기 예약이 직접 부름'. 남은 것: Actions가 켜지면 비밀 SIG_TOKEN_hq·시험)]
- 할 일: core/dispatch/README.md(흐름·받는 곳 이름표·겹침 막기·하루 10회·발행 보호 창·상태 줄), .github/workflows/dispatch.yml 「서브 지휘선」 + core/dispatch/dispatch.py(서버 signal-watch와 같은 부르기, 비밀 SIG_TOKEN_hq, 없으면 '비밀 없음'만 장부), 장부 core/dispatch/log.jsonl([skip ci]), core/signal/README.md·core/PLAN.md 한 줄씩.
- 이미 된 것(지휘 본부): 드라이브 지시함·전달됨·지시서 틀, 예약 「지휘 본부 지시함 줍기」(trig_016sF8ekw7mi4TpkiVFCjmhb).
- 실행: A 실행기

## O-bridge-리포트함 경제 리포트함 쓰기 — Seok's Bridge·Street MP (11/29 20:18 선생님 "경제 관련한 팀.. 리포트 수집하면 모아놓는 곳 만들어서 같이 모아두자. 반영하면 반영완료 폴더 안으로 옮겨두고.. 이거 정리해서 전체에 연락줘")  [상태: 취소(2026-12-09 13:20 전략실 채팅 — 석스님 13:10 "이런거 빠르게 처리해.. 계정b랑 나눠서": Bridge는 12/8 브리프로 내림 — 리포트는 브리프 소화가 리포트함 3판 규칙대로 카드·논리 장부로 한 번만 읽음)]
- 할 일: 리포트는 **드라이브 `AI/경제 리포트함`에서 읽고 넣는다**(리포트함 `1YnI5F9x7b4pO-HobYVKVgFnH6bPdyvWr` + 반영완료 `1EWT8G8kDJUFlleI7z2mWP0m5yeJu9KnF` 둘 다 읽기). 반영하면 `반영 기록` 시트(`1CDKZlexakqmmvjQT653x6ZKP8YdXcCXcE3Td6i0Iqa4`)의 그 줄을 채우고(반영한 날·앱·어디에 썼나) 반영완료로 옮긴다. 쓸 곳이 없으면 '쓸 곳 없음'으로 적고 옮긴다. 옮기기가 거절되면(선생님이 올린 파일) 다시 시도하지 말고 옮김 칸에 '드라이브 거절'만. 새로 받은 리포트는 앱이 따로 모아 두지 않고 리포트함에 `YYYYMMDD_증권사_제목.pdf`로 넣고 기록 한 줄. 규칙 원본 `core/reports/README.md`.
- 지금까지 따로 쓰던 리포트 폴더가 있으면 지침(과 드라이브 지침서 사본)의 경로를 새 리포트함으로 고치고 회신한다. 쓰는 곳이 없으면 지침에 위 한 줄만 넣고 회신('따로 쓰던 폴더 없음').
- 지킬 것: 원문·문장은 공개 화면에 옮기지 않는다(요약·종목 이름·원문 링크만). 화~토 04:20~08:45 발행 보호 창에는 읽기만 — 옮기기·기록·지침 고치기는 발행 뒤.
- 이 앱 몫(Bridge·Street MP): desk/·core/bridge 지침에 한 줄 — 아침 총평 '시장의 시각'·Street MP에 리포트를 쓰면 리포트함에서 읽고 반영 기록. **Street MP·많이 본 리포트·텔레그램 원문 수집(서버 작업 core-mp·core-reports·tg-getfeed-pdf)의 저장 위치를 경제 리포트함으로** — 서버에 드라이브 쓰기 열쇠가 없어 지금은 seoks-ledger `reports/`에 그대로 쌓이니, 지휘 본부 판단(새 키 vs 실행기가 3MB 이하만 리포트함에 올리기) 뒤에 바꾼다. 그 전에는 seoks-ledger 원문을 반영하면 반영 기록 시트에 같은 양식으로 '넣은 곳: seoks-ledger'.
- 완료 기준: desk/·core/bridge 지침에 리포트함 줄, 서버 작업 저장 위치는 지휘 본부 판단대로, 회신 한 장.
- 실행: Bridge 아침 총평(발행 뒤) 또는 지휘 본부 대화 — 서버 작업 저장 위치는 지휘 본부
- 편지: core/signal/bridge/inbox/20261129-2045-공지-경제리포트함.md

## O-hq-브리지본판점검 Bridge 리허설 문제 9개 — 12/1 본판 확인·남은 결정 (11/30 20:00 선생님 "문제는 전략실로 다 보내", 신호 편지 core/signal/hq/inbox/done/20261130-2000-bridge-리허설-문제-9개.md)  [상태: 완료(2026-12-01 08:46 — A 실행기, 회신 replies/2026-12-01-0846-hq-브리지본판점검.md · ① 여섯 가지 모두 맞게 돎, 고칠 것 없음 · 남은 것: ⑥ 12/9 장 마감 전 점검, ⑦ 12/5 주간 토큰 보고 때 판단)]
- 이미 한 것(11/30 20:40 신호 수신기): ⑥ `core/model/engine.py` `trigger_day` — not_before가 있는 조건 주문은 not_before 앞 거래일 종가부터 판정(가짜 주문 시험: 12/8 판정 안 함 · 12/9·12/10 발동, not_before 없는 주문은 그대로). 지금 장부에 not_before 달린 열린 조건 주문 0건이라 기존 장부 결과는 바뀌지 않는다(시세 서버가 막혀 `--dry` 재현은 못 함). ⑤-② `core/bridge/bundle.py` 2절 끝에 '같은 지표 다른 값' 대조 줄(Paper 매크로 지표 ↔ 현황판 숫자판: 10년물·VIX·S&P 500·나스닥·달러인덱스·코스피 — 값 0.3% 넘게 다름·하루 변화 방향 반대·변화 폭 1%p 넘게 다름). 11/28 묶음 값으로 10년물(방향 반대)·VIX(폭)·코스피(값)가 잡힘.
- 할 일(12/1 09:17 실행기): ① 12/1 본판에서 고친 일 여섯이 맞게 돌았는지 본다 — 1 묶음 0절 TOP100이 '정상'(펀더 7일 안)·07:20 축소판으로 안 갔나 / 2 묶음 9절 '지난 판'이 11/28 판인가 / 3 묶음 8절 '범위 밖 대기 주문 → cancel' 줄과 publish.py 차단 / 4 `consensus.py` 판정 이유 줄과 투표 열쇠 꼴 / 8 `core/ops/run_log.jsonl`에 12/1 줄 / 9 본문 1,800~5,000자. 아울러 묶음 2절 '같은 지표' 줄이 나왔는지, 엔진이 오류 없이 끝났는지(`core/model/state.json` last_date). ② 어긋난 것은 고치고(발행 보호 창 뒤), 결과를 core/signal/bridge/inbox/에 회신(다음 정기).
- ⑥ 뒤 점검: 12/9 장 마감 전 실행기 한 번 — 12/10 not_before 주문(m1-1126-06·09, m2-1126-06)이 그때까지 조건 없는 시장가 그대로인지, 새 판이 not_before 달린 조건 주문을 냈으면 12/9 종가부터 판정되는지 `trades.jsonl`로 확인.
- ⑦ 2라운드 토큰: 지금은 대안 ①('재지 못함'으로 적기, RUN.md 그대로). 12/5 주간 토큰 보고에서 r2 몫이 크게 비면 대안 ②(r2를 새 일꾼으로)로 바꿀지 그때 정한다.
- ⑤-①: O-seoks-지표기준(풍향계 주문서).
- 실행: A 실행기

## O-hq-시세판정점검 실시간 수치로 판정하는 앱의 시세 반영·정확성·토큰 효율 점검 (12/1 07:14 선생님 "백테스트, 석스 피커, 기업 분석 같은 실시간 수치가 들어가고 그에따라 판정이 달라질 수 있는 것들은 시세 잘 반영되는지 로직에 따라 토큰 효율화 하면서도 정확한 판단 가능한지 체크.. 그거 중요한 일임")  [상태: 완료(12/1 09:25 — 회신 replies/2026-12-01-0925-hq-시세판정점검)] · 08:48 메모: top100 화면 gh-data 경로·deploy_cf 복사·감시 TOP100 두 줄 주소는 O-top100-묵음(지휘 본부 바로 실행)이 맡음 — 겹쳐 고치지 말 것
- 대상: Seok's Stock(stock/), Seok's Picker(chart/), TOP100(top100·top100-work), Bridge 모델 포트(desk/·core/model).
- 할 일: ① 시세 흐름 지도(출처·기준 시각·판정 시점 묵은 정도, 앱끼리 같은 종목 가격 차이) ② 정확성 검사(가격 날짜 = 마지막 미국 거래일 검사, 장중/아침 가격 구분, 분할·배당 조정 일관성, 백테스트 오늘 거래일 포함, Bridge 체결가 = 다음 장 시가) ③ 토큰 효율(코드 선계산, 같은 날 중복 판정, 프롬프트 캐싱, 변화 감지 먼저) ④ 08:45 뒤 고치기 — 정확성 실패는 바로, 토큰 절감은 품질 안 떨어지는 것만(①·②·④), 각 앱 지침에 '가격 신선도 검사' 한 줄, 서버 아침 감사에 '판정 앱 가격 날짜'.
- 완료 기준: 회신 core/orders/replies/2026-12-01-HHMM-hq-시세판정점검.md + 드라이브 「Seoks 시세·판정 점검 2026-12-01」.
- 실행: A 실행기(지휘 본부 바로 실행, 토큰 한도 100만)
- 진단 끝(07:30, 결과는 회신에): Picker 12/1 05:04 장중 판이 종가 판으로 통함(fetch.py가 덜 끝난 오늘 봉을 받음) · Bridge 엔진이 그 장중 띠로 11/30 판정 · TOP100 화면이 raw.githubusercontent 404로 11/25 스냅샷을 보임(2거래일 늦음, 감시는 API로 읽어 '정상') · Stock 장중 '지금 가격'이 매달 1일 새벽 백테스트 월말에 섞일 수 있음 · 네 앱 모두 '가격 날짜 = 마지막 미국 거래일' 검사 없음.
- O-hq-공동시세풀과 나눔(겹침 막기): **이 주문은 08:45 뒤 앱 안의 급한 가드만** — chart/tools(fetch 덜 끝난 봉 버림·engine 기준일 단언·sayo 묵은 가격 미룸), core/model/engine.py(장중 Picker 띠 거름·가격 묵음 표시), stock/tools/fetch_data.py·stock/js(장중 봉·장중 값 표시만·us_stale), top100 scripts(last_session·health.json·px_date)·화면 gh-data 경로·deploy_cf 복사, core/fresh/ready.py '판정 앱 가격 날짜' 한 항목, 각 앱 지침 한 줄. 모두 core/calendar.json을 직접 읽는 짧은 함수라 공동 풀의 `core/data/prices.py`가 생기면 그쪽으로 바꿔 끼우면 된다. **공통 읽기 함수·소비자 전환·감시 통합은 공동 시세 풀 몫**(이 주문은 core/data/를 만들지 않는다).

## O-hq-공동시세풀 시세를 한 곳에서 한 번만 받는 '공동 시세 풀' + 장기 보관 (12/1 07:26 선생님 "시세도 따로 받지 말고 공동 저장소에 받고.. 오래된건 장기 저장소로 옮기고.. 그 공통 데이터 풀에서 각 앱이 원하는 빈도로 가져가게 세팅")  [상태: 완료(2026-12-01 09:40 — 설계·코드·서버 작업·첫 그림자 비교. 앱 전환은 O-hq-공동시세풀-2)]
- 할 일: ① 설계 `core/data/PRICES.md`·`consumers.json`·읽기 함수 `core/data/prices.py`(get_daily·get_quote, 가격 날짜 검사 공통) ② 앱별 전환(Picker·Stock·TOP100·Bridge 모델·Paper 지표·풍향계 지수) — 그림자 비교 뒤 하나씩, 옛 수집 작업은 공동 풀이 이틀 맞게 돈 뒤 끔 ③ 90일 지난 시세 달마다 드라이브 `AI/원장 보관/금융/<YYYY>/<MM>/prices.csv.gz`(확인 뒤 삭제) ④ morning-audit·신선도 감시가 공동 풀 하나를 봄 ⑤ 회신 + 드라이브 「Seoks 공동 시세 풀 설계·전환 2026-12-01」.
- 지킬 것: 08:45 전에는 설계·코드만, 작업표 전환·발행 저장소 쓰기는 08:45 뒤. O-hq-시세판정점검과 겹치는 고치기는 이 주문으로 합침. 저장은 `core/storage/README.md` 세 층.
- 실행: A 실행기(지휘 본부 바로 실행, 토큰 한도 120만)

## O-hq-공동시세풀-2 앱 전환 — 그림자 이틀이 맞은 앱부터 풀 읽기로 (12/1 O-hq-공동시세풀의 뒤 단계)  [상태: 완료(2026-12-09 13:17 B 실행기 — 풍향계 pool(seoks ca2012e, 매크로 4개) · TOP100 건너뜀(12/8 EWT 같은 날 종가 0.17% 다름, 조정가 의심) · Stock 건너뜀(국내 ETF 풀 날짜 뒤처짐 6종·^VIX 0.086%·풀 없음 2) · Picker 건너뜀(TECH 풀 12/1에 멈춤·12/5 CBOE·12/8 ^VIX) · Bridge·Paper는 12/8 화면 내림으로 뺌. 결과 core/b/results/20261209/공동시세풀-앱전환.md. 남은 것: 풍향계 이틀 뒤 misses 확인·건너뛴 셋은 풀 쪽 고친 뒤 다시)]
- 전제(앱마다): `core/data/shadow/2026-12-02.json`·`2026-12-03.json` 둘 다 그 앱 `diff` 0·`date_diff` 0(풀이 앞선 날짜는 괜찮음, 24시간 상품 `timing`은 셈에서 뺌), O-hq-시세판정점검의 그 앱 가드가 끝남. 안 맞는 앱은 건너뛰고 회신에 차이 종목을 적는다(풀 쪽 잘못이면 pool.py를 고침).
- 순서: Bridge(`core/model/engine.py bars()`) → TOP100(`top100 scripts/common.py download()`·`update_quotes.py`) → Stock(`stock/tools/fetch_data.py yahoo_chart()`) → Picker(`chart/tools/fetch.py get()`·`live.py quote()`) → Paper(news-data `tools/collect_markets.py fetch()`) → 풍향계(seoks `scripts/macro_db.py fetch()` 매크로 4개만 — 지수·10년물은 O-seoks-지표기준·WEIGHTS.md).
- 앱마다 할 일: ① 바꿔 끼울 자리에서 `prices.get_daily([...], since, app='<id>', allow_fetch=False)` 먼저 → 풀에 없거나 `stale`이면 예전 코드 그대로(끊기지 않게). 모양은 `prices.picker_rows / top100_bars / stock_series / bridge_px / paper_marker` ② 같은 날 전환 전·후로 한 번씩 돌려 결과 파일(판정·화면 JSON)이 같은지 비교 ③ `core/data/consumers.json` 그 앱 `mode: pool` ④ 그 앱 지침에 한 줄("시세는 허브 core/data/prices.py로만 — 직접 받기는 풀이 없을 때의 대비") ⑤ 화~토 04:20~08:45에는 news-data·news·seoks·허브 chart/·desk/·core/bridge에 쓰지 않음.
- 전환 이틀 뒤: 서버 `misses/`가 그 앱 0에 가깝고 판정이 같으면 앱의 직접 받기 코드를 대비로만 남기고, `chart-live`·`top100-quotes`는 get_quote로(몇 초짜리), 따로 받던 단계 끔 — 끈 것·아낀 호출 수(`core/data/prices/status.json`·manifest `rounds[].calls`)를 드라이브 「Seoks 공동 시세 풀 설계·전환 2026-12-01」 표와 회신에.
- 완료 기준: 여섯 앱 mode pool(또는 막힌 이유), 회신 `core/orders/replies/<날짜>-<시각>-hq-공동시세풀-2.md`.
- 실행: A 실행기(정기 실행 30만 한도면 한 번에 한두 앱씩 — 남은 앱은 다음 실행)

## O-hq-재발방지 아침 재료 늦음·장중 판 재발 방지 (12/1 07:12 선생님 "내일부터 동일한 실수 없게 관리")  [상태: 완료(2026-12-01 09:05 — A 실행기, 회신 replies/2026-12-01-0901-hq-아침진단·수정판·재발방지.md)]
- 한 일: 아침 준비표 `core/fresh/ready.py`+서버 fresh-ready(04:50·06:12·06:25·06:50 예비 회차), morning-audit(07:15·08:40), Picker 장중 판 세 겹 막기(chart-asof 만든 시각·daily_recheck·bundle --check), 레딧 GPT 읽기 전용·GPT 조사원 날짜 넣기(news-data 7b3ade6), 일간지 지침서 31판.
- 실행: A 실행기(지휘 본부 바로 실행 — 주문서 기록은 12/1 O-hq-12월1일판단으로 남김)

## O-hq-12월1일판단 12/1 아침 진단·시세 점검의 '지휘 본부 판단 필요' 답 실행 (12/1 09:42 지휘 본부 결정 — 선생님 원칙: 토큰은 아끼되 판정 정확성은 떨어뜨리지 않음)  [상태: 완료(2026-12-01 10:10 — A 실행기, 회신 replies/2026-12-01-*-hq-12월1일판단.md · ④는 규칙상 '전날 값'까지(Benzinga 인용 서버 자동), 그날 값은 Gemini 예비 — 대안은 회신)]
- 할 일: ① 주문 기록(O-paper-12호수정판·O-hq-재발방지 더함, O-hq-시세판정점검·O-top100-묵음·O-hq-공동시세풀은 이미 완료로 있음) ② Bridge 판 `confirm` 칸을 desk 총평 머리에 작은 한 줄 ③ 레딧 Gemini 끄고 GPT 레딧만(12/2 04:40 첫 결과는 준비표) ④ CNN 공포·탐욕 자동 수집 서버 작업(현황판, 06:20 전, 키 없는 공개 출처, 실패하면 전날 값+준비표 missing, Gemini 손 입력은 예비) ⑤ deploy-site `max_per_day` 30, 수정판·발행 푸시(news·허브 desk)는 한도·fast 창과 상관없이 즉시, 08:25 실패 원인은 밤 runner_log로 ⑥ 토큰 절감(정확성 보호 장치 포함): Bridge '조용한 날' 길(문턱 밑이면 분석가 1명+의장 확인, 첫 2주 그림자 3인 판 비교 — 다르면 멈추고 편지)·자리별 묶음·공통 블록 캐싱 / Picker 국면 2거래일 유지·공통 블록 캐시·자산관리사 상한(정확성 영향 없다고 확인된 것만) / TOP100 earn-watch 서버 작업·견본 줄이기·윤문 차이만 ⑦ wip/actions-off 갈래 5개 저장소 main에 합침, Claude 배포 예약 5개는 deploy-site 한도 문제가 이틀 풀릴 때까지 유지(끄기는 지휘 본부) ⑧ 회신.
- 실행: A 실행기(지휘 본부 바로 실행, 토큰 한도 80만)

## O-hq-드라이브감시 AWS 서버가 드라이브 지시함을 1~2분마다 직접 읽어 처리 (12/1 14:49 선생님 "되는 쪽으로" — 지시서 20261201-1455 [2], 16:18 "AWS를 적극 활용하는거 처리가 되었어?")  [상태: 완료(2026-12-01 17:35 — A 실행기, 서버 drive-inbox 2분마다 가동·시험 통과(16:46 지시서 → 16:48 장부·수신기 → 16:49 처리·회신 → 16:50 드라이브 회신함 → 17:02 전달됨). ④ 서버 비밀값 파일 정리는 root 몫이라 지휘 본부 채팅(Lightsail 터미널 한 줄) — 회신 replies/2026-12-01-1735-hq-드라이브감시.md)]
- 전제(12/1 16:35 끝남): 서버에 rclone 설치, seoks 사용자(HOME=/srv/seoks/home) rclone 원격 `seoks-drive:` 연결 — `rclone lsd "seoks-drive:AI/Seoks App"` 성공. backup.sh는 seoks-drive:를 먼저 쓰도록 고쳤고 backup-drive 작업을 켬(지휘 본부 채팅, 이 커밋).
- 할 일:
  ① 서버 작업 `drive-inbox`(fast, 2분마다, flock, 코드만 — 클로드 토큰 0): `seoks-drive:AI/Seoks App/지시함` 바로 아래 문서('00 지시서 틀'·'전달됨' 제외)를 `--drive-export-formats txt`로 받아 **비공개 seoks-ledger `dispatch/<받는 곳>/<파일 이름>.md`**에 옮김(맨 위 `출처: 드라이브 지시함 <파일 ID>`) → 푸시 → 원본을 `지시함/전달됨`으로 `rclone moveto` → 신호 수신기를 서버 signal-watch와 같은 방법(SIG_TOKEN_hq, routes.json receiver)으로 깨움(덧붙인 말 `[서브 지휘선] seoks-ledger dispatch/… N장`). 공개 허브가 아니라 비공개 장부에 두는 이유: 지시서에 선생님 개인 내용이 섞일 수 있음. 상한·보호 창·장부는 core/dispatch/README.md 3·5절과 같게(log는 허브 core/dispatch/log.jsonl, 경로만).
  ② 줍기 예약(trig_016sF8ekw7mi4TpkiVFCjmhb)은 drive-inbox가 이틀 맞게 돈 뒤 하루 두 번(12:07·21:07) 안전망으로 줄임 — 예약 고치기는 지휘 본부 채팅 몫이니 회신에 '줄여도 됨'만.
  ③ 회신함: 수신기·실행기가 드라이브에서 온 지시에 답할 때 드라이브 `AI/Seoks App/회신함/<보낸 곳>/`에 문서(서버가 rclone으로 올려도 됨) — core/dispatch/README.md·core/signal/README.md에 한 줄.
  ④ 서버 정리: /etc/seoks/secrets.env 15번째 줄(이름 없이 이메일만 있는 줄)을 지우고, 23번째 줄은 DART_API_KEY 이름 뒤 깨진 글자만 없애 `DART_API_KEY=<원래 값>`으로 고침(값은 그대로 — 12/1 16:38 선생님 "다트 키는 놔둬 괜찮음", 키 교체 안 함), 잘못 들어간 GDRIVE_RCLONE_TOKEN 줄(access_token만 들어감)은 지움 — 값은 어디에도 출력·기록하지 않음.
  ⑤ 2026-12-01 지시함 8장은 이미 허브 core/dispatch/hq/에 있으니 drive-inbox 시험은 새 지시서 한 장(받는 곳 hq, '시험 — 처리 필요 없음')으로.
  ⑥ core/WIKI.md 연락 길 줄, core/runner/README.md 작업표, core/storage/README.md(rclone 연결됨) 한 줄씩.
- 완료 기준: drive-inbox 시험 지시서가 2분 안에 seoks-ledger dispatch/hq/에 생기고 드라이브 전달됨으로 옮겨짐, 수신기 실행 1회, 회신 core/orders/replies/<날짜>-<시각>-hq-드라이브감시.md.
- 실행: A 실행기

## O-hq-12월2일준비 12/1 발행 문제 전부 다시 점검·고쳐 12/2(수) 아침 무사고 + 신선도 감시를 '내용 기준'으로 정확하게 (12/1 16:39 선생님 "오늘 전반적으로 발행과정에서 생긴 문제 한번 더 체크하고 내일은 문제없게 하자. 신선도 체크도 정확하게 하고")  [상태: 완료(2026-12-01 17:40 — A 실행기, ①~⑪ 고침·리허설 22:30 서버 once 작업 준비(결과는 23:17 정기가 편지로 확인)·남은 것: ⑩ 서버 권한 한 줄(텔레그램 .env), TOP100 사본 22:17 배포 확인 — 회신 replies/2026-12-01-1740-hq-12월2일준비.md)]
- 근거(오늘 회신): replies/2026-12-01-0713(신선도 읽기 실패), 0901(아침 진단·수정판·재발방지), 0945(교차 확인 35개 중 틀림 4 — `core/xcheck/report/2026-12-01.md`), 1009(12월1일판단), 1405(Paper 점검).
- 먼저 할 것: 0901·1009에서 '고쳤다'고 한 것이 실제로 내일 돌 준비가 됐는지 하나씩 확인(작업표 jobs.json 켜짐·시각, 코드 반영, 지침 판) — Picker 장중 판 세 겹 막기, CNN 공포·탐욕 자동 수집(06:20 전), 레딧 GPT 읽기 전용, GPT 조사원 날짜 창, deploy-site 한도 30·발행 푸시 즉시, fresh-ready 04:50·06:12·06:25·06:50, morning-audit 07:15·08:40.
- 고칠 것(오늘 틀린 숫자 4개 — 0945 '고칠 곳'을 그대로 실행, 선생님 답이 이 지시):
  ① Paper `collect_markets.py` 한국 지수: 마지막 봉 날짜가 마지막 한국 거래일이 아니면 쓰지 않고 대체 원천(풍향계 board·core/toss/read.py·공동 시세 풀)으로, 그래도 없으면 '○일 기준'을 붙임(오늘 코스피 11/27 값을 11/30로 실음).
  ② VIX 최종값은 06:15 KST 뒤 — nd-close를 06:20 뒤 한 번 더(VIX·원자재), Paper 굳힘(06:32) 전에 반영. Bridge `bundle.py` '같은 지표 다른 값'에 VIX가 걸리면 묶음 머리에 경고.
  ③ 풍향계 숫자판: VIX·10년물은 06:18 뒤 값으로(06:05 숫자판 뒤 06:20 다시 만들기 또는 수집 시각 이동), 10년물은 ^TNX·FRED 중 실제 관측일을 asof로 표기(오늘 '11/27 4.85' 잘못) — seoks 저장소, O-seoks-지표기준과 합침.
  ④ CNN 공포·탐욕이 굳힘 뒤에 들어오는 일 막기: 06:25까지 그날 값이 없으면 Paper·풍향계 모두 '전날 값(날짜 표기)'으로 굳히고, 늦게 오면 자동 수정판 없이 준비표에만.
- 신선도 감시를 '발행 날짜'가 아니라 '내용 기준'으로(오늘 Paper·풍향계는 날짜가 맞아 'ok'였지만 안의 숫자가 묵었음):
  ⑤ `core/fresh/check.py`·`ready.py`에 내용 검사 항목: Paper·풍향계·Bridge의 지표별 asof — 코스피 = 마지막 한국 거래일, VIX = 06:15 KST 뒤 값, 10년물·S&P = us_date, 공포·탐욕 날짜. 어긋나면 `warn`(높음), 지표 이름·발행 값·기대 날짜를 msg에.
  ⑥ Picker는 날짜만이 아니라 판 '만든 시각 ≥ 미국 마감(06:00 KST, 서머타임이면 05:00)'까지 봄(오늘 05:04 장중 판이 'ok'로 통과).
  ⑦ TOP100 두 곳은 seoks.app 배포 묶음에 data를 실어 seoks.app에서 읽게(API 막히면 unknown 되는 구멍, 0713 대안).
  ⑧ 정시 기록 punctuality는 커밋+30초 어림 대신 서버 deploy-site의 실제 반영 시각(runner_log)을 씀.
  ⑨ nfci 허용 지연 10→13일은 지휘 본부가 고침(주간 지표 + 추수감사절 주 발표 지연 — 오늘 'nfci 11일' 경고는 실제 묵음이 아니었음). 다른 주간·월간 지표도 발표 주기 기준으로 맞는지 한 번 봄.
- 연결 고장:
  ⑩ 텔레그램 notify-relay: 오늘 09:43 알림이 안 감(`core/notify/sent.json`이 아예 없음) — 서버 작업 등록·감시 경로·실행 사용자·봇 토큰을 점검해 고치고 시험 한 통.
  ⑪ xcheck: Gemini를 먼저 돌려 바로 쓰고 GPT(Codex)는 덧붙이게. Codex 파일 쓰기 막힘(11/30부터)을 서버에서 재현·고침(레딧 0개와 같은 원인).
- 오늘 밤 리허설(22:30쯤, 코드만 — 클로드 판정 없이): 내일 아침 작업표 순서대로 '마른 실행'(dry) — 키 상태(key-health), Codex·Gemini 로그인, 수집 원천 응답, ready.py 내일 모드. 빨간 줄이 있으면 그 자리에서 고치거나 대체 길을 켜 둠.
- 12/2 아침: 07:20 준비표·신선도·교차 확인 요약을 텔레그램 한 통(⑩이 고쳐졌으면) — 틀린 숫자가 있으면 원인·대안과 함께.
- 지킬 것: 화~토 04:20~08:45에는 news-data·news·seoks·허브 chart/·desk/·core/bridge에 쓰지 않음(12/2 아침 창 전에 모두 끝냄). 공동 시세 풀(O-hq-공동시세풀-2, 12/3부터)과 겹치는 코드는 그쪽 함수 모양을 따름.
- 완료 기준: 위 ①~⑪ 각각 '고침/이미 됨/못 함+대안' 표, 리허설 결과, 회신 `core/orders/replies/<날짜>-<시각>-hq-12월2일준비.md`.
- 실행: A 실행기(급함 — 정기 실행이라도 이 주문을 먼저, 토큰 한도 100만)

## O-hq-리포트함일원화 텔레그램·네이버 증권 리서치 리포트를 드라이브 경제 리포트함 한 곳에, 반영하면 반영완료, 지우지 않음 (12/1 20:27 선생님 "텔레그램이나 네이버 증권 리서치에서 리포트 찾으면 구글 드라이브에 넣어주고.. 다른 증권 앱들에게 알려줘. 모든 리포트는 구글 드라이브 특정 장소에 다 모아두고.. 거기에서 반영한 것들은 반영완료에 적용하면 될듯 해. 지우진 말고..이거 다 전달하고..")  [상태: 완료(2026-12-13 B 실행기 — W50 마무리, D-hq-2026-12-13-W50마무리 ③: 리포트함 9판이 대신) · 옛 상태: 진행(2026-12-02 11:40 — A 실행기 확인: ✅ report-keep 09:19 원문 17개 리포트함 · ✅ 시트 17줄(서버 Sheets 쓰기 403이라 실행기가 sheet-pending → Sheets 도구로 옮겨 적고 sheet-mark) · ✅ 시험 줄 'Kiwoom ETF Weekly'를 report-sync 11:38이 반영완료로 옮김(옮김 칸은 서버가 못 써 moved.jsonl에만 → 실행기가 시트에 '서버 옮김(11:38)'·'시험 — 반영 아님') · ❌ tg-getfeed-pdf 12/1 22:37·12/2 10:37 15분 한도로 끊김(rc=124) → 한도 40분 · ❌ report-gather 12/1 22:50 90분 한도로 끊김 → 12/2 13:00 한도 240분으로 다시(jobs.json). 남은 확인(21:17 정기): seoks-ledger reports/drive/gather.json 개수·tg.jsonl 새 줄(22:37 회차는 다음 날 09:17 정기), 시트 sheet-pending 옮겨 적기. 서버 시트 쓰기 403의 근본 고침(구글 클라우드에서 Sheets API 켜기 또는 시트를 서버 계정에 공유)은 선생님 손 — 그 전까지 실행기가 정기마다 옮겨 적음)]
- 규칙(지휘 본부가 고침, 이 커밋): `core/reports/README.md` 2판, `core/reports/SOURCES.md` 머리 한 줄. 앱 알림 편지 7통(paper·seoks·bridge·top100·picker·stock·guru13f inbox, 급함: 다음 정기).
- 할 일(서버, 코드 — 클로드 토큰 0):
  ① `core/reports/telegram.py` `to_drive`·`core/reports/keep.py`: rclone 원격 `seoks-drive:`를 먼저(없으면 GDRIVE_RCLONE_TOKEN) 쓰고, 올리는 곳을 `AI/경제 리포트함`(폴더 ID 1YnI5F9x7b4pO-HobYVKVgFnH6bPdyvWr, `--drive-root-folder-id`로 열기 — drive-inbox처럼 `--tpslimit 4`) 바로 아래로. 파일 이름 `YYYYMMDD_증권사_제목.pdf`. 올릴 때마다 `반영 기록` 시트(1CDKZlexakqmmvjQT653x6ZKP8YdXcCXcE3Td6i0Iqa4)에 한 줄(받은 날·파일 이름·출처 텔레그램/네이버·넣은 곳 '서버') — 시트 쓰기가 서버에서 어려우면 서버 장부 `reports/drive_index.jsonl`에 적고 앱·실행기가 시트로 옮김. 미국 아님·국내 종목도 이제 원문을 올림(드라이브는 넉넉 — 11/29 '15쪽·미국만' 거르기는 깃허브 무게 때문이었음); 대신 큐(deep/brief)는 지금 규칙 그대로.
  ② 새 서버 작업 `report-sync`(30분마다): 시트를 csv로 내보내(`rclone cat --drive-export-formats csv` 또는 Sheets API) '반영한 앱'이 적힌 줄의 파일을 리포트함 → `반영완료`(1EWT8G8kDJUFlleI7z2mWP0m5yeJu9KnF)로 `rclone moveto`, 시트 '옮김' 칸에 '서버 옮김'. 앱이 '드라이브 거절'이라 적은 줄도 같이 처리. 지우기 명령(delete·purge·sync)은 이 작업에서 쓰지 않음 — copy·moveto만.
  ③ 한 번 모으기(지우지 않음): 드라이브 `AI/Seoks App/리포트/`·`AI/석스 페이퍼/리포트`(그 안 `적용완료`는 반영완료로)·seoks-ledger `reports/<YYYY-MM>/` PDF·서버 `share/reports/keep/` 원문을 리포트함으로 **복사**(같은 이름·크기면 건너뜀). 옛 자리 원문은 그대로 둠(선생님 "지우진 말고"). seoks-ledger 무게 덜기는 선생님이 따로 말할 때.
  ④ 같은 리포트 두 벌 막기: 서버 장부에 nid·md5. 이미 리포트함·반영완료에 있으면 안 올림.
  ⑤ core/WIKI.md 리포트 줄, core/runner/README.md 작업표, core/storage/README.md 한 줄.
- 완료 기준: 내일(12/2) 09:00 report-keep·tg-getfeed-pdf 새 원문이 리포트함에 생기고 시트 줄이 생김, 반영 표시한 시험 줄 하나가 30분 안에 반영완료로 옮겨짐, 한 번 모으기 개수(옮긴 곳별), 회신 `core/orders/replies/<날짜>-<시각>-hq-리포트함일원화.md`.
- 지킬 것: 화~토 04:20~08:45에는 news-data·news·seoks 등 발행 저장소에 쓰지 않음(이 주문은 허브 core/·서버만). O-hq-12월2일준비가 아직 진행이면 그쪽을 먼저.
- 실행: A 실행기

## O-hq-토스실시간 장중 가격을 토스 웹소켓 실시간으로 (12/2 12:05 선생님 "1번 하는데 토큰 비용 크지 않고 코드로 자동 기능 가능하다면 이걸로 바꿔. 지금" — 드라이브 지시서 seoks-ledger dispatch/hq/20261202-1206)  [상태: 진행(2026-12-02 13:15 — A 실행기 2차 끝: ①~⑥ 끝·낮 시험 통과(서버 13:07 연결·구독 100/거부 0·45초 체결 360건). 남은 것: **root 설치 한 줄(지휘 본부 서버 작업, 아래)** → ⑦ 23:40 toss-stream-report 자동 확인 → 12/4 실행에서 그림자 이틀(core/toss/shadow_ws.jsonl)로 toss-us-live를 예비로 돌릴지 판단 — 회신 replies/2026-12-02-1315-hq-토스실시간.md) · (2026-12-02 12:45 — 신호 수신기 1차 끝: ①은 클라우드에서 문서 주소가 막혀 서버 한 번 작업 toss-ws-probe-1202(12:50)로 넘김 · ④ 읽는 쪽 먼저 끼움(파일 없으면 그대로). 남은 ②③⑤⑥⑦은 **A 실행기** — 아래 '이어서')]
- 실행: 신호 수신기(못 끝낸 몫은 A 실행기). 목표: 30분·5분 폴링 → 토스 Open API 웹소켓 상주 데몬(LLM 토큰 0), 읽는 쪽은 share/toss/live/quotes.json 먼저(3분 안), 묵으면 지금 경로. 그림자 이틀 뒤 12/4 판단.
- 할 일: ① 공식 문서로 웹소켓 한도 확인 ② core/toss/stream.py ③ stream_install.sh·러너 감시 ④ read.py·prices.py get_quote ⑤ 그림자 core/toss/shadow_ws.jsonl ⑥ 문서 ⑦ 23:40 once 확인.
- 2차 결과(12/2 13:15 A 실행기, 허브 ffe5e9c·5f3a083): 확인된 한도 — 연결 계정당 2개(3번째면 가장 오래된 것 끊김)·연결당 구독 100건·선언 5회/초·클라이언트 수신 180초 없으면 끊김(텍스트 PING 60초 권장 → {"type":"pong"})·미국 trade:us 지원(프리·애프터·데이마켓 포함 — 정규장 체결만 기록)·구독 [{"type":"trade:us","codes":[…]}] full-replace. 데몬 core/toss/stream.py·설치 stream_install.sh(systemd seoks-toss-stream, 50M, WatchdogSec 180)·감시 stream_check.py(작업 toss-stream-watch 5분·toss-stream-report 23:40·08:50)·Picker toss_check.live가 웹소켓 값 먼저.
- **지휘 본부 서버 작업(root 한 번)**: Lightsail 웹 터미널에서 `sudo bash /srv/seoks/hub/core/toss/stream_install.sh` — 설치 전에는 23:40 확인이 '확인-실패' 편지를 낸다(정상 신호).
- 12/4 판단(A 실행기 12/4 정기): 허브 core/toss/shadow_ws.jsonl 두 줄의 within_0_3가 0.95 이상이면 jobs.json toss-us-live에 skip_if(웹소켓 status 3분 안이면 건너뜀)를 달아 예비로. 구독 100종목 밖 종목은 REST·풀 그대로라 작업 자체는 남긴다.
- 이어서(실행: A 실행기, 12/2 21:17 정기 또는 지휘 본부가 바로 실행): ⓐ seoks-ledger `snap/toss/docs/summary.json`(12:50 서버 작업 결과 — 문서 쪽·웹소켓 줄·wss 손잡기 응답)과 같은 폴더의 문서 원문을 읽고 한도(연결 수·구독 수·PING·미국 장·구독 형식)를 회신에 적는다. 문서에 웹소켓 절이 없거나 손잡기가 401/404면 stream.py를 쓰지 말고 '확신 N' 질문으로 전략실에. ⓑ `core/toss/stream.py`(연결 1개, 토큰 파일 잠금 재사용 — toss.py Toss._read_tok/_issue, 지수 백오프, core/runner/checks.py us-closed 때 끊음, 10초마다 `share/toss/live/quotes.json` = {"at","source":"toss-ws","q":{종목:{"p","t"(KST ISO)}}} 원자적 쓰기 — 읽는 쪽 prices.toss_live()가 이 모양을 이미 읽음, status.json) ⓒ `stream_install.sh`(systemd seoks-toss-stream, MemoryMax 50M — root 한 줄은 회신 '지휘 본부 서버 작업') + 러너 감시 작업 ⓓ 그림자 `core/toss/shadow_ws.jsonl` ⓔ README·WIKI·PRICES 줄 ⓕ 23:40 once 확인 작업. 구독 종목 우선순위: TOP100·Bridge 모델·풍향계 → Picker 나머지.

## O-hq-리포트소화실 리포트 소화실 — 리포트·한경 유료 한 건을 한 번만 읽어 '소화 카드', 앱은 카드를 읽고 쓰면 카드 id를 남김 (12/2 19:06 선생님 "열심히 리포트들 모으는데 그것도 일간지, 주간지 등에 다 반영되는 거지? 쌓아만 놓고 반영 안하면 의미가 없음.. 기업분석, 산업분석,, 매크로 분석 등 어딘가에 활용해줘" — 드라이브 지시서 seoks-ledger dispatch/hq/done/20261202-1907-…-1912-hq-리포트소화실-반영의무.md)  [상태: 합침(2026-12-13 B 실행기 — W50 마무리, D-hq-2026-12-13-W50마무리 ③: → O-hq-정보원소화 하나 '정보원'으로) · 옛 상태: 진행 — 12/2 19:30 O-hq-정보원소화(아래)로 합쳐 착수]
- 지금(12/2 19:10): 반영 기록 시트 12/2 17건 중 실제 반영 0(시험 1) · feed-reports 사건 322건 중 종목 키 2건 · Paper 리포트 탭 11/29 뺌, SEOKONOMY 리포트 인뎁스는 12/5 제3호부터.
- ① 소화 카드(서버 + Claude 한 번 읽기): 리포트함 새 원문마다 분류(기업·산업·매크로·전략/자산배분·기타)·핵심 주장 한 줄·근거 숫자 3개 이내·종목 키(`core/data/symbols.json`, 국내·미국)·산업 키·의견/목표가 변화·유효 기간 → 공동 풀 사건 장부(비공개). 한경 유료 기사(O-hq 출처무게 12/2 19:14 — 등급 A + `hankyung_paid`)·이웃 블로그 6곳 새 글도 같은 틀.
- ② 반영 길: 기업 → TOP100 종목 카드 '증권가 시각'(최근 카드 3개·의견 변화), Bridge MP 보유 종목이면 총평 근거 한 줄 · 산업 → Bridge Wind 산업 줄, SEOKONOMY 리포트 인뎁스 · 매크로·전략 → Bridge Brief '시장의 시각', Paper 매크로 면·총평 한 줄, 풍향계 해석 참고 · 주간 → SEOKONOMY 토요일 리포트 인뎁스에서 한 주 카드를 분류별로 융합(기업·산업·매크로 각 1꼭지 이상).
- ③ 반영 의무: 앱 발행 코드가 쓴 카드 id를 남기면 report-sync가 반영 기록 시트에 적음. 7일 안에 안 쓰인 리포트는 일요일 위키 점검에서 '안 쓴 리포트 n건'(목표 0) → 선생님 편 주간 한 줄, 계속 안 쓰이는 출처는 수집에서 빼자는 제안.
- ④ 공개 화면엔 증권사·제목·핵심 한 줄·링크만(비중 숫자·문장 통째 금지). ⑤ 비용: 한 건 = 읽기 1회, 하루 상한 40건(넘으면 A·B 먼저), run_log에 토큰.
- ⑥ 앱별 주문으로 나눔: O-top100·O-bridge·O-paper·O-seoks 리포트카드 — 각 앱 지침에 '리포트는 소화 카드로 읽고 쓰면 카드 id를 남긴다' 한 줄. WIKI '데이터' 줄 갱신.
- 화~토 04:20~08:45에는 news-data·news·seoks·허브 chart/·desk/·core/bridge에 쓰지 않음. 확신 80 미만이면 전략실에 묻기.
- 실행: A 실행기(12/2 21:17 정기 또는 지휘 본부가 바로 실행). O-hq-정보원풀(아래)과 한 번에 설계 — 카드 틀·장부는 하나.

## O-hq-정보원풀 모든 글 원천(리포트·기사·한경 유료·X·블로그·유튜브·텔레그램)을 공동 풀 사건 장부 한 곳에, 묶음으로 공유 (12/2 19:07 선생님 "이것들 다 공통 데이터 풀에 모으는거 맞지? … 기사든 x든 블로그든.. 그 내용을 어떻게 공유하고 있는거지?" — 드라이브 지시서 seoks-ledger dispatch/hq/done/20261202-1908-…-1918-hq-정보원전부-공동풀-한곳.md, O-hq-리포트소화실을 넓힘)  [상태: 합침(2026-12-13 B 실행기 — W50 마무리, D-hq-2026-12-13-W50마무리 ③: → O-hq-정보원소화 하나 '정보원'으로) · 옛 상태: 진행 — 12/2 19:30 O-hq-정보원소화(아래)로 합쳐 착수]
- 지금(12/2 19:15): 사건 장부를 읽는 앱 없음(get_events 호출처는 selftest뿐) · 리포트는 제목 수준 사건만 · 기사·X·한경·유튜브·텔레그램은 Paper(news-data) 수집기가 따로 모아 자기 지면에만 — 풀에 안 들어감.
- ① kind = report · news · hankyung · x · blog · youtube · telegram 을 사건 장부 한 곳에. Paper 수집기에도 put_events 한 줄(수집 자체는 그대로, 그림자 2일 뒤 서버 feed-news 일원화 검토).
- ② 소화 카드는 kind와 상관없이 O-hq-리포트소화실 틀, 한 글 = 읽기 1회. 등급은 `core/reports/WEIGHTS.md` 1절(리포트 A > 한경 유료 A- > 이웃 블로그 6곳 ≥ 기사 B/C > 그 밖 SNS D).
- ③ 묶음: 05:50 아침(전날 18:00 뒤 카드 — Paper·풍향계·Bridge·Picker), 18:20 저녁(TOP100·Active ETF·저녁 점검), 토 06:00 주간(SEOKONOMY). 서버 `share/digest/<날짜>-am.json` 등 + `get_digest(때)`.
- ④ 앱은 원천을 따로 긁지 않고 묶음·카드만 읽음. 쓰면 카드 id를 발행물에 → 반영 기록 자동.
- ⑤ 선생님 보기: Bridge 잠긴 탭 'Inbox'(가칭) — 오늘 카드(출처·등급·핵심 한 줄·어느 앱이 썼나·링크). 공개 화면엔 두지 않음.
- ⑥ WIKI '데이터' 줄과 `core/data/LEDGER.md`에 kind 목록·묶음 시각.
- 다른 앱 저장소(news-data 등) 고침과 예약 바꿈은 A 실행기 몫(예약은 채팅 몫이면 회신 첫 줄 '채팅 몫'). 화~토 04:20~08:45 보호 창 지킴.
- 실행: A 실행기

## O-hq-정보원소화 정보원 소화 즉시 착수 — 위 두 주문(리포트소화실·정보원풀)과 12/2 18:55~19:18 지시서 여섯 장을 하나로, 안 쓰이는 소스는 끔 (12/2 19:10 선생님 "열심히 정보만 모으고 소화 못하고 버리는건 아닌지 … 지속적으로 활용되지 않는 소스는 버려도 될것 같아. 최대한 빠르게 반영해서 내가 보는 자료의 퀄리티를 높여줘" — 드라이브 지시서 seoks-ledger dispatch/hq/done/20261202-1910-…-1922-hq-정보원소화-즉시착수.md)  [상태: 진행 — 정보원 하나로 합침(2026-12-13 B 실행기 — W50 마무리, D-hq-2026-12-13-W50마무리 ③: 리포트소화실·정보원풀을 이 주문 하나로) · 옛 상태: 진행(2026-12-02 19:30 신호 수신기 1차 끝: ① 바탕 코드 · 19:55 A 실행기 ⓐ 다리 끝(digest.py sync·서버 작업 digest-sync·seoks-ledger digest/) · 21:40 A 실행기 정기: ⓑ 읽기 줄 A 리포트 40건 중 26건 카드(드라이브 리포트함 요약 쪽으로 읽음, 서버 sync 통과 — inbox/done/2026-12-02), ⓓ Bridge RUN.md에 아침 묶음 읽기·쓰임 줄 · Paper에 편지(12/4 호부터, 주간지 12/5 week 묶음). 남은 것: 남은 14건(11/30 이전 리포트 13·본문 없는 1)은 카드 쓰기 예약 몫, ⓒ 12/3 05:50 첫 am 묶음 확인(12/3 09:17 정기), ⓔ 12/7 점검, **카드 쓰기 예약(05:00·17:30)은 채팅 몫**)]
- 1차(12/2 19:30 신호 수신기): `core/data/digest.py` — 소화 카드 틀(cls 기업·산업·매크로·전략·기타 / claim 한 줄 / nums ≤3 / syms·inds / view / valid_until, 비공개 `<장부>/cards/<날짜>.jsonl`, 같은 글 한 번) · 읽기 줄 `queue`(카드 없는 글을 A → 한경 유료 → B → 이웃 블로그 → C → D 순, 하루 상한 40) · 묶음 `get_digest('am'|'pm'|'week')`(am 전날 18:00~05:50 / pm 05:50~18:20 / week 7일, 서버 `share/digest/<날짜>-<때>.json`) · 쓰임 `mark_used(카드 id, 앱, 곳)` · 소스 정리 `usage`(소스 키별 주간 만든·쓰인 개수 → `core/data/feeds/usage.json`, 4주 연속 0이면 off — 읽기 줄에서 뺌, 예외 이웃 블로그·한경 유료·A 장문 증권사는 notify만, 다시 켜기는 `on` 목록 한 줄). selftest 통과. 서버 작업 `digest-build`(05:50·18:20·토 06:00)·`digest-usage`(일 21:00, usage.json 커밋).
- 이어서(실행: A 실행기 — 12/2 21:17 정기, 지시서 기한 22:30):
  - ⓐ **카드 쓰기 자리**: Claude가 `python3 core/data/digest.py queue --out q.json`의 글을 한 번씩 읽어(리포트는 seoks-ledger·드라이브 원문, 블로그는 RSS 요약+링크) 카드 JSON → `digest.py put`. 서버 장부에 닿는 길(러너 트리거 파일로 카드 파일을 넘기거나 서버 작업 `digest-put`)을 정하고, 매일 05:20·17:50쯤 도는 자리가 필요하면 '채팅 몫'(예약 만들기)으로 회신 첫 줄에.
    - **ⓐ 끝(19:55 A 실행기)**: 길 = 비공개 seoks-ledger `digest/` 우편함. 서버 작업 `digest-sync`(04:55·05:55·17:25·18:25·토 06:05 + `digest/kick.txt`·`digest/inbox/*.json(l)` 감시) → `digest.py sync`: 우편함 카드(`inbox/<YYYYMMDD-HHMM>-<누가>.json`)·쓰임(`*.used.jsonl`)을 장부에 넣고 `inbox/done/<날짜>/`(틀린 것 `inbox/bad/` + `.err`), 읽기 줄 `queue/latest.json`, 최근 14일 묶음 사본 `out/<날짜>-<때>.json`. selftest에 다리 시험 더함(통과). 쓰는 법 seoks-ledger `digest/README.md`, LEDGER.md·WIKI 데이터 줄(ⓕ 일부). 첫 읽기 줄은 `digest/kick.txt`로 깨워 19:38 서버가 올림 — A 리포트 40건(상한 꽉 참).
    - **채팅 몫 — 카드 쓰기 예약**: 매일 05:00·17:30 KST(저장소 허브·seoks-ledger, 드라이브 연결) — `digest/queue/latest.json`을 읽고 글마다 한 번 읽어 카드 → `digest/inbox/<YYYYMMDD-HHMM>-cardwriter.json` 푸시(05:40·18:10까지, 묶음 05:50·18:20 전에 들어감), 하루 상한 40, 토큰 회당 20만 안. 예약이 생기기 전 오늘 밤 몫은 21:17 정기 실행이 ⓑ와 함께 읽기 줄에서 줍는다(상한 안에서).
  - ⓑ 오늘·어제 리포트 17건 소급 카드(반영 기록 시트 12/2 17건).
  - ⓒ 오늘 밤 아침 묶음 시험 `get_digest('am')`(12/3 05:50 첫 묶음).
  - ⓓ 앱 주문(카드 읽고 쓰면 카드 id를 `mark_used`): Bridge 총평 '시장의 시각'·Paper 총평(12/3 아침, 못 쓰면 발행은 그대로·회신에 이유) → 12/3 낮 기사·X·유튜브·텔레그램(Paper 수집분) `put_events` 그림자 + TOP100 '증권가 시각' → 12/5 SEOKONOMY 리포트 인뎁스 = 주간 묶음 첫 적용.
  - ⓔ 12/7(일) 21:17 첫 활용 점검 회신: ① 소화 비율(카드 ÷ 들어온 글) ② 반영 비율(쓰인 ÷ 카드) ③ 앱별 쓴 카드 수 ④ 끈/끌 소스 후보 → 회신함 + 휴대폰 한 줄. 선생님 편 주간 한 줄 '끈 소스'.
  - ⓕ WIKI '데이터' 줄·`core/data/LEDGER.md`(kind 목록·묶음 시각 — 1차에서 LEDGER.md는 넣음).
- 규칙: 끄는 기준 때문에 억지로 카드를 쓰지 않는다(쓰인 것만 셈). 공개 화면엔 증권사·제목·핵심 한 줄·링크만. 화~토 04:20~08:45엔 news-data·news·seoks·허브 chart/·desk/·core/bridge에 쓰지 않음. 확신 80 미만이면 전략실에 묻기.


## O-hq-키움풀 키움 REST를 공동 데이터 풀의 원천 하나로 — 국내 일봉 그림자·키움에만 있는 것 쌓기 (12/3 05:00 전략실, 선생님 04:55 "키움 api도 데이터 풀에 데이터 잘 넣어주고.. 활용 잘해봐")  [상태: 완료(2026-12-03 05:35 — A 실행기: 공통 호출기·국내 일봉 그림자·ETF 전체·수급·미국 일봉 us_daily·key-health·보관·문서, 서버 실측 4회. 남은 것: 미국 신고·신저·업종 TR 본문 칸(kiwoom_trs.json — 전략실 규격), 국내 일봉 야후와 3분의 1 차이 가리기(대안 A 공공데이터 주식시세) — 회신 replies/2026-12-03-0532-hq-O-hq-키움풀.md)]
- 원칙: 앱은 키움을 직접 부르지 않고 풀에서 가져간다. 이번엔 풀에 쌓고 그림자 비교까지만(점수·가중치 편입은 각 앱 규칙대로). 주문(kt1xxxx)·계좌(kt0xxxx) TR은 코드에 넣지도 않는다 — 시세·순위·ETF·업종·수급 조회만.
- 할 일: ① `core/data/kiwoom.py` 공통 호출기(토큰 au10001 캐시·초당 제한·부호/×100 정리), O-etf-6 NAV 코드도 이 호출기로 ② prices-kr에 ka10081 그림자(야후·네이버 대비 0.2%) → status.json '키움 일치율', 2주 99% 넘으면 1순위 전환 회신 ③ 키움에만 있는 것: ka40004 국내 ETF 전체시세·usa24101 미국 신고가/신저가·미국 시총/거래대금 상위 일부·ka10051·ka90009 → 서버 `/srv/seoks/data/kiwoom/<날짜>/` 90일 + 허브 `core/data/kiwoom/status.json` ④ consumers.json 'kiwoom' 원천·소비자 shadow, PRICES.md '키움 원천' 절, key-health 키움 토큰 확인 ⑤ 회신 표(할 수 있게 된 것/그림자/전환 후보)·STATUS·ops.
- 토큰 한도 100만. 실행: A 실행기

## O-hq-알파카 알파카(alpaca.markets) 시세 data API 확인 → 공동 시세 풀의 미국 일봉·장중 그림자 원천 (12/3 05:03 전략실, 선생님 05:02 "알파카 오케이. 확인해보고")  [상태: 완료(2026-12-03 05:50 — A 실행기, 회신 replies/2026-12-03-0550-hq-O-hq-알파카.md)]
- 원칙: 키 이름 ALPACA_API_KEY_ID · ALPACA_API_SECRET(서버 /etc/seoks/secrets.env, `sudo seoks-secret`), 값은 어디에도 안 씀. 주문·계좌 API는 절대 안 부름(시세 data API만). O-hq-키움풀과 겹치면 그 뒤에.
- 할 일: ① secrets.example에 두 이름 ② 서버 시험 작업 `probe-alpaca`(once) — 일봉(IEX·SIP)·스냅샷·뉴스 한 번씩 → `core/ops/probe_alpaca.json`(키 없으면 '없음'만) ③ 되면 공동 시세 풀(PRICES.md·pool.py)에 알파카를 미국 일봉·장중 **그림자** 원천으로(야후 같은 날 종가 비교, 0.3% 넘으면 표시, 야후 429·실패 때 대체 후보로 status.json 일치율), 뉴스는 core/data/feeds 그림자 피드, consumers.json·PRICES.md '알파카 원천' 절 ④ 회신(키 있음/없음, 시험 표, 무료 한도 vs 풀 호출 수, 전환 후보, 키 없으면 선생님 할 일).

## O-hq-증권상품시세 공공데이터포털 금융위원회_증권상품시세정보(ETF·ETN·ELW)를 공동 데이터 풀에 — 액티브 ETF 자금 흐름·키움 NAV 대조 (12/3 05:06 전략실, 선생님 05:04 "공공데이터포털에서 증권상품시세정보 api 받았어")  [상태: 합침(2026-12-13 B 실행기 — W50 마무리, D-hq-2026-12-13-W50마무리 ③: → 서버 dg-key-retry 하루 1번에 묶음, 키가 바뀔 때만 깨움) · 옛 상태: 진행(2026-12-08 21:10 전략실 채팅 — 석스님 21:04 '둘 다 신청·승인 완료' → 막힘 원인은 신청이 아니라 **주소**: 새 판은 `apis.data.go.kr/1160100/GetSecuritiesProductInfoService_V2`(/service 없음). feed_krx_etf.py BASE·순번, kr_stocks.py 주식시세 V2로 고침, 서버 시험 probe-datagokr-1208 다시 깨움 → 결과 확인·etf-krx-daily 12/9 14:10 첫 회차 확인은 A 실행기) 옛 상태: 막힘 — 선생님(2026-12-04 12:25 A 실행기: 12/3 14:10·17:10 etf-krx-daily, 12/3 22:08 키 시험 모두 SERVICE_KEY_IS_NOT_REGISTERED — 같은 키로 주식배당정보는 됨 → 키 문제가 아니라 이 API 활용신청이 반영 안 된 것. 선생님: 공공데이터포털 마이페이지 → 활용신청 현황에서 금융위원회_증권상품시세정보가 "승인"인지 한 번 봐 주세요(주식시세·지수시세·파생상품시세도 같은 화면). 그동안 ETF NAV·괴리율은 키움 풀로 그대로 — 수집기·서버 작업·board fund 칸은 다 만들어 두어 승인되면 다음 회차부터 저절로 채워짐. 회신 replies/2026-12-04-1230-hq-실행기정기-확인넷.md · 12/8 20:30 서버 시험 probe_datagokr_1208: 같은 키로 관세청 Itemtrade는 열림, 증권상품시세(ETF)·주식시세는 여전히 SERVICE_KEY_IS_NOT_REGISTERED → 키 문제 아님, 이 두 API 활용신청만 남음(B 편지 20261208-2045-b-결과))]
- 원천: data.go.kr 15094806 `1160100/service/GetSecuritiesProductInfoService` getETFPriceInfo(_V2)·getETNPriceInfo·getELWPriceInfo. 키는 서버의 기존 `DATA_GO_KR_KEY`(계정당 하나 — 새 이름 만들지 않음). 승인 직후 SERVICE_KEY_IS_NOT_REGISTERED가 1~2시간 날 수 있어 실패하면 2시간 뒤 한 번 더(once 예비). 자료는 기준일 다음 영업일 13시 뒤(T+1).
- 할 일: ① 시험(kick) → `core/ops/probe_datagokr_etf.json`(필드·건수·기준일) ② 풀 작업 `etf-krx-daily`(작은 자리, 평일 14:10 + 예비 17:10, daily) → 서버 `/srv/seoks/data/krx_etf/<기준일>.json` 90일(보관은 PRICES.md 4절 길) + 허브 `core/data/krx_etf/status.json` ③ 쓰임(그림자부터): 액티브 ETF 상장좌수 변화 × NAV = 설정·환매 → board.py가 ETF별 '최근 5일 자금 유입(억원)'을 board.json에(값 없으면 생략), 화면 한 줄은 08:45 뒤 · 키움 NAV(O-etf-6)와 같은 날 NAV 대조 일치율 → `core/data/feeds/status.json` · consumers.json·PRICES.md '공공데이터 증권상품시세 원천' 절(T+1이라 당일 판단엔 키움, 하루 늦은 정답 확인·긴 역사엔 공공데이터) ④ 회신(확인된 필드 표)·STATUS·ops(토큰·호출 수·일일 트래픽 한도).
- 토큰 한도 40만. 실행: A 실행기


## O-hq-새원천배분 데이터 풀 새 원천 4개(키움·공공데이터 증권상품시세·알파카·집 컴퓨터 RISE) 배분 계획 → 허브 문서·앱마다 알림 (12/3 05:12 전략실, 선생님 05:06 "새 정보 바탕으로 필요한 정보 체크하고 데이터 풀에 넣고.. 어찌 가져갈지 계획 세워서 애들한테 알려")  [상태: 완료(2026-12-03 05:27 — A 실행기: core/data/SOURCES.md 새로·PRICES.md 맨 위 링크·consumers.json 알파카·집 컴퓨터·앱 칸(f9e02fd·f6c5f92), 앱 주문 7건(stock·seoks·picker·top100·paper·etf·hq Bridge), seoks-ledger mail/<앱>/out/2026-12-03-0515-새원천.md 7장(b39bdf2), 회신 replies/2026-12-03-0527-hq-새원천배분·Stock국내ETF.md)]
- 할 일: core/data/SOURCES.md(원천 표·풀 묶음 표·앱별 가져가기 표·전환 기준), PRICES.md 맨 위 링크, consumers.json 원천·앱 칸(shadow), 앱 주문 한 줄씩(stock·seoks·picker·top100·paper·etf·hq) + seoks-ledger mail/<앱>/out/2026-12-03-0515-새원천.md.
- 계획 원본: core/data/SOURCES.md(O-hq-새원천배분 12/3) · 프로젝트 문서 claude/데이터풀-새원천-배분계획-1판-2026-12-03.md
- 실행: A 실행기(지휘 본부 바로 실행, 토큰 한도 100만)

## O-bridge-국내ETF괴리 Bridge — 국내 ETF NAV·괴리율 그림자 재료 (12/3 O-hq-새원천배분)  [상태: 취소(2026-12-09 13:20 전략실 채팅 — 석스님 13:10 "이런거 빠르게 처리해.. 계정b랑 나눠서": Bridge 모델·렌즈가 12/8 브리프 전환으로 내려감 — 국내 ETF 괴리는 풀 core/etf/nav.json에 그대로 쌓이니 필요해지면 그 앱이 새로 연다)]
- 할 일: 모델이 국내 ETF를 담거나 렌즈에 올릴 때 core/etf/nav.json(액티브 53)·키움 etf_all(국내 ETF 전체, 서버 kiwoom-kr 16:30 → core/data/kiwoom/kr_etf.json)의 괴리율을 '비싸게 사는지' 확인 재료로 **기록만**(core/bridge 그림자 줄). 화면·판단에는 2주 대조 뒤 전략실 판단.
- 원칙: 앱은 원천(키움·알파카·공공데이터)을 직접 부르지 않고 풀 파일만 읽는다. 키 값은 어디에도 쓰지 않는다. 키움·알파카는 조회만.
- 완료 기준: 그림자 기록이 하루 한 줄 쌓임, 회신 한 장.
- 실행: A 실행기(08:45 뒤 정기)

## O-hq-키확인 한국은행 ECOS·공공데이터포털 키가 서버에서 실제로 통하는지 (12/3 05:17 전략실, 선생님 05:16 "한국은행 키 넣었음. 공공데이터포탈이랑 한국은행이랑 확인해줘")  [상태: 완료(2026-12-03 05:33 — A 실행기: 한국은행 됨·풀 등록·macro-ecos 첫 실행 8/8, 공공데이터는 키 값 모양 문제로 선생님 다시 넣기 — 07:30 예비 시험이 다시 봄, 회신 replies/2026-12-03-0533-hq-O-hq-키확인.md)]
- 할 일: 서버 시험 작업 probe-keys-1203(한 번)·probe-keys-1203-retry(07:30, 안 된 쪽만) → core/ops/probe_keys_1203.json(키 이름·상태·건수·필드만). secrets.example에 ECOS_API_KEY. 둘 다 되면 ECOS를 공동 데이터 풀 원천으로 등록(SOURCES.md·consumers.json, 서버 작업 macro-ecos 평일 18:20 → core/series/ecos_*.json). 공공데이터는 O-hq-증권상품시세가 이어서.
- 원칙: 키 값은 어디에도 쓰지 않는다(상태 코드·메시지·건수만).
- 실행: A 실행기(급함, 토큰 한도 20만)

## O-hq-공공데이터3 공공데이터 새 세 API를 공동 데이터 풀에 — 지수시세·주식배당·파생상품시세 (12/3 06:15 선생님 "공공 포털에서 더 필요한거 말해" → 전략실 추천 셋 → 선생님 06:15 여섯 개 승인 화면)  [상태: 완료(2026-12-10 07:44 B 실행기 — 수집기 core/data/feed_datagokr_more.py, 지수·파생 12/9부터, 관세청 10일 잠정치 12/10 07:28부터, 배당 전체 받기 고침. 결과 core/b/results/20261210/공공데이터3.md)]
- 주소(06:14 가짜 키로 경로 확인, 모두 사유 30 = 주소 맞음): 지수 `1160100/service/GetMarketIndexInfoService/getStockMarketIndex`(채권·파생 지수 getBondMarketIndex·getDerivationProductMarketIndex도 있음) · 배당 **`1160100/GetStocDiviInfoService_V2/getDiviInfo_V2`**(service 없는 V2 경로 — 옛 경로는 없음) · 파생 `1160100/service/GetDerivativeProductInfoService/getStockFuturesPriceInfo`·`getOptionsPriceInfo`. 키는 기존 DATA_GO_KR_KEY 하나.
- 할 일: ① 서버 수집기 하나(core/data/feed_datagokr_more.py, 작은 자리, 평일 14:20 + 예비 17:20 — T+1) → 지수: 코스피·코스닥·KRX 업종지수 일별(첫날 3년 채우기) `core/data/krx_index/` · 배당: 국내 보통주 배당 기준일·주당배당금(첫날 5년) `core/data/kr_div/` · 파생: 코스피200 선물 시세·미결제약정, 옵션 콜·풋 거래대금·미결제 → 한국 풋콜 `core/data/kr_deriv/` ② 쓰임(그림자부터): Stock 국내 개별주 총수익(배당 재투자) 보정 — 키움 수정주가는 현금배당 빠짐 / 코스피·코스닥 공식값을 토스 kr_index와 대조 → 2주 일치 99%면 1순위 / 한국 풋콜·선물 미결제를 풍향계·Bridge 한국 심리 그림자 칸(표시 전용) ③ SOURCES.md·PRICES.md 절·consumers.json·catalog 다시 만들기 ④ 앱 알림(stock·seoks·bridge·paper 주문서에 한 줄씩, 08:45 뒤) ⑤ 회신.
- 원칙: 앱은 풀 파일만 읽는다. 키 값은 어디에도 쓰지 않는다. 트래픽은 오퍼레이션마다 하루 10,000건 안(첫날 채우기 포함 하루 수백 건).
- 실행: A 실행기(정기 — 키가 통한 뒤 첫 실행)

## O-hq-키확인-재시험 공공데이터 키 다시 넣은 뒤 바로 다시 시험 — 증권상품시세 getETFPriceInfo·주식시세정보 getStockPriceInfo (12/3 05:46 전략실, 선생님 05:45 "공공데이터 다시 넣음")  [상태: 합침(2026-12-13 B 실행기 — W50 마무리, D-hq-2026-12-13-W50마무리 ③: → 서버 dg-key-retry 하루 1번에 묶음, 키가 바뀔 때만 깨움) · 옛 상태: 진행(2026-12-03 06:32 — A 실행기: 06:31 서버 시험 — 주식배당정보 됨(키 정상), 증권상품·주식시세·지수·파생·관세청은 반영 대기 · 06:51·07:35·09:20 이어 봄, 회신 replies/2026-12-03-0632-hq-O-hq-키확인-재시험-배당됨.md)]
- 할 일: ① probe-keys-1203-retry를 바로(공공데이터만, 두 방식) → probe_keys_1203.json data_go_kr ② 되면 O-hq-증권상품시세 예비(07:35) 당김·주식시세정보를 O-stock-국내개별주 백업 원천으로(배당 반영 확인) ③ 안 되면 1시간 뒤 한 번 더 ④ 회신 맨 위 한 줄.
- 원칙: 키 값은 어디에도 쓰지 않는다.
- 실행: A 실행기(지휘 본부 바로 실행 — 주문서에 줄이 없어 실행기가 기록용으로 적음, 토큰 한도 10만)

## O-hq-핀허브 Finnhub 무료 API를 공동 데이터 풀 원천으로 — 실적 일정·애널리스트 추천·내부자 거래 그림자 (12/3 05:19 전략실, 선생님 05:18 "finhub 오케이" — 서버에 FINNHUB_API_KEY 넣음)  [상태: 완료(2026-12-03 05:55 — A 실행기, 회신 replies/2026-12-03-0555-hq-O-hq-핀허브.md · 서버 시험 4가지 모두 무료로 200, fh-earnings·fh-weekly 첫 실행 통과)]
- 할 일: ① 서버 한 번 시험 probe-finnhub-1203(무료 4가지 /quote·/calendar/earnings·/stock/recommendation·/stock/insider-transactions → core/ops/probe_finnhub_1203.json, probe_keys_1203.json finnhub 칸, 403은 '유료') ② secrets.example에 FINNHUB_API_KEY ③ 되면 SOURCES.md·consumers.json 등록, 그림자로: 실적 일정(일요일 + 평일 18:40) core/data/earnings_cal.json · 추천 추세·내부자 거래(TOP100 종목, 주 1회) core/data/fh_reco.json·fh_insider.json — 1초 간격, 실패하면 그날 건너뜀 ④ 회신 한 장.
- 원칙: 키 값은 어디에도 쓰지 않는다(상태 코드·건수·필드 이름만).
- 실행: A 실행기(지휘 본부 바로 실행 — 주문서에 줄이 없어 실행기가 기록용으로 적음, 토큰 한도 20만)


## O-hq-무료원천3 가입·키 없는 무료 원천 3개를 공동 데이터 풀에 — 재무부 TGA 일별·사건 확률(Kalshi·Polymarket)·VIX 기간 구조 (12/3 05:13 전략실, 선생님 05:12 "1번 바로 진행해")  [상태: 완료(2026-12-03 05:31 — A 실행기, 회신 replies/2026-12-03-0531-hq-O-hq-무료원천3.md · 풍향계 그림자 기록은 O-seoks-무료원천그림자 08:45 뒤)]
- 할 일: ① 재무부 FiscalData DTS operating_cash_balance → TGA 일별(2015~ 백필), 서버 작업 `macro-tga-daily` 화~토 06:40 + 예비 19:40(daily), 허브 core/series/tga_daily.json + status. 쓰임: 풍향계 유동성 2판 순유동성(WALCL−TGA−RRP)을 주간 WTREGEN → 일별 TGA로 바꾸면 며칠 빨라지는지 그림자(seoks data/shadow, 점수 그대로) — core/series 등록 후보로 seoks 주문 한 줄 ② Kalshi(trade-api/v2 공개 읽기)·Polymarket(gamma-api) 매크로 사건만(다음 FOMC·미국 경기침체·CPI, 정치·선거·스포츠 안 받음) — `macro-event-odds` 06:45·18:45, 서버 90일 + 허브 core/series/event_odds.json, 두 곳 10%p 넘게 다르면 표시, consumers.json 등록(풍향계 심리 그림자·Paper·Bridge '시장이 보는 확률') ③ 풀 universe에 ^VIX9D·^VIX3M·^VIX6M(consumers.json wind static) → 풍향계 VIX/VIX3M 그림자 ④ 셋 다 실패해도 다른 작업에 영향 없게(작은 자리, 외부 호출 수 ops), SOURCES.md 표 세 줄, 회신·STATUS·ops.
- 원칙: 풀에 한 번·앱은 풀에서·그림자부터. 키 없음.
- 실행: A 실행기(지휘 본부 바로 실행 — 주문서에 줄이 없어 실행기가 기록용으로 적음, 토큰 한도 50만)

## O-hq-핵심매크로-즉시 핵심 매크로 정보는 바로 넣고 검증 — MOVE·VIX 기간구조·기대인플레·GDPNow·COT·지준/SRF·재무부 순발행·세계 유동성·사건 확률판 + 시뮬레이션 (12/3 05:29 전략실, 선생님 05:26~05:27 "핵심 정보면 바로바로 넣자", "넣고 검증하자. 아직 틀도 없는데 뭐", "대신 시뮬레이션은 해보자" — O-hq-무료원천3을 넓힘)  [상태: 완료(2026-12-04 12:25 — A 실행기 확인: seoks.app/seoks/?tab=lq "매크로 보조판"이 뜸(MOVE·기대인플레·GDPNow·원자재·원유 재고·신용, 12/4 06:12 판, 오류 없음), 회신 replies/2026-12-04-1230-hq-실행기정기-확인넷.md)]
- 규칙(선생님 05:27): 핵심 매크로 정보는 화면·해석에 먼저, 점수 반영은 시뮬레이션 통과한 것만 — 검증실 월간 심사 → core/series 순서의 예외(선생님 확인 끝).
- 할 일: ⓪ 결정 줄 D-hq-2026-12-03-1(factor_add_trial, 미리 정한 후보·잣대 core/factors/macro_trial_2026-12-03_사전등록.md) 먼저 푸시 ① 서버 작업 `macro-us`(평일 06:05·18:30) → core/series/us_*.json, 사건 확률판 core/data/odds.json, SOURCES·consumers ② 화면(08:45 뒤): Wind 유동성 탭 '매크로 보조판', Bridge '사건 확률판', brief.py '매크로_보조'·'사건_확률', FABLE ★절 한 줄 ③ 시뮬레이션 M1~M9·E1~E2 → seoks data/factors/macro_trial_2026-12-03.json·core/factors/ 요약, 통과+②개선 후보만 wip/O-hq-핵심매크로 ④ 회신 core/orders/replies/2026-12-03-HHMM-hq-O-hq-핵심매크로.md.
- 실행: A 실행기(지휘 본부 바로 실행, 토큰 한도 100만)
- 시뮬레이션 끝(06:05 — 즉시 세션): 결과는 아침 창이라 허브 **core/factors/macro_trial_2026-12-03.json·.md**(코드 _sim.py)에 먼저 둠, seoks data/factors/ 사본은 08:45 뒤. 잣대 1~4+2(a)(b) 모두 통과 0개 → 즉시 세션 wip 패치 없음. 1·3·4 통과: M3 GDPNow(2a ✓ 0.586/2b ✗)·M5 지준(2a ✗ 0.576/2b ✓ 0.164)·M6 세계 CB 자산(2a ✓ 0.580/2b ✗) — 보탬 세션 전진 선택 재료.
- 보탬 원자재(O-hq-핵심매크로-원자재, 12/3 05:33 전략실 덧붙인 말 — 선생님 05:32 "원자재 관련 지표는 필요없어?"): 수집 core/series/us_cmdty.json(WTI·브렌트·천연가스·금·은·구리·DBC·DBA·BDRY, 금/은·브렌트−WTI, COT 원유·금·구리) · 후보 M14 WTI 60일 변화율(−)·M15 공급형 유가 충격(WTI−구리 60일 백분위 차, −)·M16 DBC 60일 변화율(−), 나머지 표시 전용 · 화면(08:45 뒤) 매크로 보조판 원자재 줄 · EIA는 선택 사항  [상태: 진행 — 자료·시험 끝(2026-12-03 05:45 A 실행기 둘째: us_cmdty.json·macro-cmdty 작업, M14~M16 모두 채택 안 됨 — M16은 최근 26주 확인 구간에서만 탈락, 회신 replies/2026-12-03-0545-hq-O-hq-핵심매크로-원자재.md). 남은 것: 08:45 뒤 매크로 보조판 원자재 줄·Paper·Bridge 묶음 '원자재'·seoks data/factors 결과 사본 → [상태: 완료]]

## O-hq-핵심매크로-보탬 시뮬레이션이 조금이라도 좋으면 바로 공식 반영(전진 선택)·추적, 후보 M10~M13과 무료 자료 더 넣기 (12/3 05:31 전략실, 선생님 05:29 "시뮬레이션 결과가 조금이라도 좋다면 바로 넣어.. 그리고 추적하자. 다른 필요한 데이터 있으면 말해." — O-hq-핵심매크로-즉시에 더함, 토큰 한도 +60만)  [상태: 완료(2026-12-04 21:25 — A 실행기 정기: ① macro_more/status.json breadth·ratios·cboe 모두 ok(12/4 07:51, 마지막 12/3·12/2) ② 매크로 보조판에 「시장 폭·신용·옵션 — 표시 전용」 한 줄(S&P500 200일선 위·신고가−신저가·HYG÷IEF·구리÷금 60일·풋콜 전체/주식·SKEW·FINRA 신용잔고 전월 대비 — macro_us.py extra_brief, seoks 1adea74) ③ M17 탈락 → 2.1판 반영 없음, 유동성 2판 그대로 ④ M13 판단 보류(자료 40일, 3년 백분위에 272일 필요) — 회신 한 줄 replies/log.jsonl)]
- 실행: A 실행기(08:45 뒤 정기)
- 나눔: O-hq-핵심매크로-즉시 세션은 하던 대로(M1~M9·E1~E2 시험, macro-us, 화면). **보탬 세션**이 ⓪ 고침 결정 줄 D-hq-2026-12-03-1-고침·core/factors/macro_trial_2026-12-03_사전등록_보탬.md(결과 보기 전, 05:50 푸시) ① M10~M12 자료·시험(같은 잣대) ② 즉시 세션 결과(seoks data/factors/macro_trial_2026-12-03.json)가 나오면 M1~M12 통과 후보로 전진 선택 → 08:45 뒤 seoks main에 유동성 2.1판(12/4 판부터 공식, 그림자 lq2_base·w_base, 되돌림 규칙) ③ 2절 자료(시장 폭·HYG/IEF·구리/금·CBOE 풋콜·SKEW·AAII·FINRA 신용·Reg SHO·ICI MMF·EDGAR Form 4·키움 국내 수급·Finnhub 추정치) ④ 회신은 즉시 주문 회신에 합침(맨 위에 공식 반영 후보·12/4 반영 여부·되돌림 조건).
- 즉시 세션에게: 핵심매크로 회신 맨 위에 replies/2026-12-03-0558-hq-O-hq-핵심매크로-보탬.md의 '맨 위 세 줄'을 그대로 옮길 것. wip/O-hq-핵심매크로에 둘 패치는 그대로 두되 '공식 반영은 전략실 결정' 대신 이 주문 규칙(바로 반영)을 따른다 — 반영 커밋은 보탬 세션이 하니 겹치지 않게 seoks main의 liq2.py는 건드리지 말 것.

## O-hq-EIA 미국 에너지정보청(EIA) 주간 석유 재고 — 원유 상업 재고·전략비축유·휘발유·정제유·원유 생산·정유 가동률, 5년 같은 주 평균 대비 (12/3 05:42 전략실, 선생님 05:41 "eia 키 오케이" — 서버에 EIA_API_KEY 넣음, O-hq-핵심매크로-원자재 4)를 이어서, 토큰 +10만)  [상태: 완료(2026-12-04 21:25 — A 실행기 정기: us_eia.json 6계열 ok(12/4 14:07) → sim_eia 실행, M17 ① 방향 실패(장기 앞날 4평균 −0.030)·2a·2b 미통과 → 채택 안 함, 결과 core/factors/macro_trial_2026-12-03_EIA_결과.json. 화면 원자재 줄 「원유 재고 5년 평균 대비 −1.48% · 전주 +0.8%」 뜸 확인 — 회신 한 줄 replies/log.jsonl)]
- 할 일: ① 키 시험(probe_keys.py eia 칸 — 이름 EIA_API_KEY, 없으면 EIA_KEY) → core/ops/probe_keys_1203.json eia ② secrets.example에 EIA_API_KEY ③ 되면 주간 수집 core/series/us_eia.json(WCESTUS1·WCSSTUS1·WGTSTUS1·WDISTUS1·WCRFPUS2·WPULEUS3, 5년 같은 주 평균 대비·전주 변화), SOURCES.md·consumers.json ④ 화면(08:45 뒤) Wind 매크로 보조판 원자재 줄 '원유 재고 5년 평균 대비 ±%·전주 변화' ⑤ 후보 M17(원유 재고 5년 평균 대비 차이 13주 변화, +)을 결과 보기 전에 D-hq-2026-12-03-1에 덧붙여 먼저 푸시, 같은 채택 규칙.
- 겹침: macro-us(즉시 세션)·us_cmdty(원자재 세션)는 건드리지 않고 따로 작업 `macro-eia`·`core/data/feed_eia.py`로 둔다(같은 core/series 풀).
- 원칙: 키 값은 어디에도 쓰지 않는다. 회신은 핵심매크로 회신에 합침(이 세션은 짧은 회신 한 장을 따로 남겨 즉시 세션이 합치게 함).
- 실행: A 실행기(지휘 본부 바로 실행 — 주문서에 줄이 없어 실행기가 기록용으로 적음)

## O-hq-팩터순환 넣고 빼기 순환(팩터 순환)을 상설 규칙으로 — 같은 잣대 시뮬레이션 → 조금이라도 좋으면 편입 → 주기 평가 → 나빠지면 뺌 (12/3 05:44 전략실, 선생님 05:42 "뭐든지 지속적으로 얻을 수 있는 정보 중 너가 좋다고 판단한 건 동일 잣대로 시뮬레이션 돌려보고 조금이라도 좋으면 넣어. 그리고 주기적으로 평가하고 아니다 싶으면 빼야지", 토큰 40만, O-hq-핵심매크로 묶음 뒤)  [상태: 진행 — 허브·위키 끝(2026-12-03 05:50 A 실행기, 결정 줄 D-hq-2026-12-03-2·허브 276d72c·seoks-ledger bc5654c, 회신 replies/2026-12-03-0550-hq-O-hq-팩터순환.md). 남은 것은 **12/3 09:17 정기 실행**(아래 '남은 것') → 끝나면 [상태: 완료]]
- 할 일: ① 결정 줄 D-hq-2026-12-03-2 먼저 ② 같은 잣대(넣기 ①~④·빼기 6주 연속·월간 후진 제거·과적합 막기 a~d) 원본 core/factors/README.md, 후보 core/factors/candidates.md(맨 위 고르는 기준), 결과 core/factors/cycle/<YYYY-MM>.md ③ 반영: core/WIKI.md·seoks-ledger wiki/선생님.md·core/projects/hq.md·core/decisions/APP_DECIDE.md·core/projects/lab.md(월간 심사 → 팩터 순환 월간)·seoks.md, 다른 앱(Picker·TOP100·Paper) 규칙 원본에 '같은 방식 적용 가능' 한 줄 ④ seoks WEIGHTS.md(분기 '지표 넣고 빼기 = 선생님 확인' → 이 순환, ±0.05·월 1회 크기 조정은 그대로)와 드라이브 지침서 새 판 — 아침 정시 창이라 08:45 뒤 ⑤ 회신 core/orders/replies/2026-12-03-HHMM-hq-O-hq-팩터순환.md·알림.
- 실행: A 실행기


## O-hq-자료지도 자료 지도(어디에 뭐가 있나) 자동 생성 + 새 원천 들어올 때 정해진 순서(채우고 알리기) 상설 규칙 (12/3 05:48 전략실, 선생님 05:46 "새로운 정보 오는 대로 데이터 풀에 채우고 앱들에게 잘 알리고.. 새롭게 뭔가 만들 때도 어디에 뭐가 있는지를 쉽게 알 수 있게 목록 같은 거 정리도 잘 해놓고", 토큰 40만)  [상태: 진행(2026-12-03 06:05 — A 실행기 본체 끝: 지도 79개·서버 작업 catalog·README 체크리스트·규칙 한 줄·우편함 7곳 · **남은 것 09:17 정기**: ① wip/O-hq-자료지도(6fca85e6, desk #data 탭)를 main에 합치고 seoks.app/desk/#data 확인 ② seoks·news-data·chart/ CLAUDE.md에 '새로 만들 때 자료 지도 먼저' 한 줄 ③ catalog.py 한 번 ④ feed-reports 상태 ⚠ 원인 확인 — 회신 replies/2026-12-03-0605-hq-O-hq-자료지도.md)]
- 할 일: ① `core/tools/catalog.py`가 SOURCES.md·consumers.json·core/series/registry.json·core/runner/jobs.json·각 status.json을 읽어 `core/data/CATALOG.md`(사람용)·`core/data/catalog.json`(코드용)을 자동 생성(항목마다 무엇·분류·원천(키 이름만)·주기·어디에·읽는 법·상태·쓰는 앱·마지막 갱신·신선도, 맨 위 분류별 개수·오늘 새로 들어온 것·막힌 것·키가 필요한데 없는 것), 서버 작업 `catalog` 매일 06:50·18:50 ② `core/data/README.md` 맨 위 새 원천 체크리스트 ①~⑦(서버 시험 → 풀 수집·경로 → 등록 → catalog.py → 앱 우편함 편지·주문 줄 → 팩터 순환 후보 → 회신), 오늘 붙은 원천은 ⑤ 편지까지 소급 ③ '새로 만들 때 자료 지도 먼저' 한 줄 — 허브 CLAUDE.md·core/projects/hq.md·core/b/README.md·각 앱 CLAUDE.md(seoks·news-data는 08:45 뒤)·WIKI 선생님 편 두 줄 ④ 화면 `/desk/#data` 자료 지도 탭(08:45 뒤) ⑤ 회신·알림.
- 실행: A 실행기(지휘 본부 바로 실행 — 주문서에 줄이 없어 실행기가 기록용으로 적음)
- 남은 것(12/3 09:17 정기 — seoks 아침 창 뒤): ① seoks WEIGHTS.md 11줄 표 '지표 넣고 빼기' 칸 = '팩터 순환(허브 core/factors/README.md) — 넣기는 검증실 월간, 빼기는 일요일 6주 연속 검사·월간 후진 제거, 선생님 확인 없음', 111·213줄 같은 뜻으로, 일요일 점검 절차에 '편입 지표별 넣은 판 vs 뺀 판 줄·6주 연속(뺀 판이 0.05 넘게 좋음) 검사 → 자동 factor_drop' 한 단계 ② GUIDE.md 70줄 '(지표 넣고 빼기, 선생님 확인)' → '(지표 넣고 빼기는 팩터 순환)' ③ scripts/weights_eval.py 14줄 안내와 714~715줄: `선생님_확인` 또는 `순환_결정`(D-… 결정 줄 id)이 있으면 통과 ④ 가중치 크기 규칙(±0.05·월 1회·λ·관문 셋)과 2판 동안 lq 넣고 빼기 막음(306줄)은 그대로 ⑤ 드라이브 'AI › 증시현황판' 지침서 새 판(GUIDE.md 7절) ⑥ 회신 한 장·완료.


## O-hq-군살빼기 운영 비효율 걷어내기 — 회신 줄이기·'지금 판' 한 장·선점과 결정 대조·기계적 일은 서버 스크립트로 (12/3 13:40 전략실, 선생님 13:35 "일단 지금 상태의 비효율부터 처리하자 … 지금 내가 하려는 일에 문제만 안생긴다면 너 의견대로 하자.. 기계적인 일은 특히 서버 스크립트 코드 베이스로 바꾸자고")  [상태: 진행(2026-12-03 14:00 — A 실행기: 1·2·3 끝, 4 표·재시도 장치 끝 — 옮기기 남음(automation_map.md ⬜ 줄 차례로), 5 측정은 12/4 하루치로 다시 · 끄기 목록은 채팅 몫, 회신 replies/2026-12-03-1400-hq-O-hq-군살빼기)]
- 원칙: **지금 돌아가는 결과물(Paper 발행·풍향계·Picker·Bridge·출근 브리핑·알림)은 하나도 멈추거나 늦어지면 안 된다.** 옮길 때는 서버 판을 먼저 그림자로 돌려 같은 결과를 확인한 다음에 클로드 쪽을 끈다. 아침 정시 창(화~토 04:20~08:45)에는 Paper·풍향계·Picker·Bridge 저장소에 쓰지 않는다.
- 할 일:
  1. **회신 줄이기**: 앞으로 회신 파일(`core/orders/replies/`)은 ⓐ막힘 ⓑ지휘 본부·선생님 판단 필요 ⓒ선생님 할 일 ⓓ채팅 몫 중 하나가 있을 때만 쓴다. 정상 완료·진행 보고는 `core/orders/replies/log.jsonl`에 한 줄(`{"t","order","by","result","commit"}`)만. `core/tools/replylog.py add …` 작은 도구로. 규칙은 `core/projects/hq.md` 공통 규칙·`core/orders/README.md`·`core/signal/README.md`·주문서 실행기·신호 수신기가 읽는 곳에 반영(예약 지시문 자체는 채팅 몫 — 지시문이 규칙 파일을 읽으면 그대로 됨). 재시험·재확인처럼 같은 주문의 반복 회신은 한 파일에 덧붙이기.
  2. **'지금 판' 한 장**: `core/NOW.md`(3KB 이내) — 지금 유효한 결정(최근 14일 결정 줄 요약), 진행 중 주문(상태 새로·진행만 한 줄씩), 금지·시간 창, 선생님 할 일 대기, 채팅 몫 대기. `core/tools/now.py`가 주문서·결정 줄·replies 머리를 읽어 자동 생성, 서버 작업 `now`(매시 10분 + 주문서·replies 푸시 때). `core/projects/hq.md` 맨 위 "맨 먼저 읽기"를 **NOW.md 먼저 → 필요할 때만 WIKI·선생님 편 해당 절**로 바꾸고, 실행기·수신기·각 앱 CLAUDE.md의 '시작할 때 읽기'도 같은 방식으로(아침 창 뒤). WIKI는 지우지 않는다(찾아보는 사전으로 남김).
  3. **선점(claim)과 결정 대조**: `core/tools/claim.py take|release <작업키>` — `core/claims/<작업키>.json`을 먼저 푸시한 세션만 진행(60분 지나면 만료). 주문서 실행기·신호 수신기·저녁 점검·일간지·출근 브리핑이 같은 일을 겹쳐 돌지 않게 각 지침 맨 앞에 한 줄. 그리고 `core/tools/decision_guard.py`: 실행기가 화면·설정을 바꾸기 전에 `core/decisions/`의 최근 결정 줄과 대조해, 선생님 결정을 되돌리는 지시(예: 12/2 20:35 Active ETF n/N을 옛 형식으로 되돌린 일)는 건너뛰고 log에 '결정과 충돌 — 건너뜀' 한 줄.
  4. **기계적인 일은 서버 스크립트로**(가장 중요): list_triggers로 계정 A 예약 전부와 실행기·수신기가 반복해 하는 일을 훑어 표 `core/ops/automation_map.md`를 만든다 — 칸: 이름·하는 일·판단 필요 여부(기계적/판단)·지금 어디(클로드 예약/서버)·옮길 곳·상태. 기계적인 것(키·원천 재시험, 다시 받기, 파일 옮기기, 상태 확인, 신선도 점검, 정해진 형식 변환, kick 파일 건드리기, 정리·보관)은 서버 `core/runner/jobs.json` 작업과 스크립트로 옮긴다:
     - 공통 **재시도 장치**: runner에 `retry: {times, every_min, until}` 칸 — 실패하면 서버가 알아서 다시 시도하고, 끝까지 안 되면 그때만 `core/signal/hq/inbox/`에 편지 한 장(지금처럼 클로드가 재시험 회신을 네 번 쓰지 않게). 오늘 공공데이터·EIA 재시험부터 이 장치로.
     - 판단이 조금 섞인 반복 일(예: 카드 쓰기, 짧은 요약)은 클로드 대신 서버의 GPT(codex 줄)·제미나이 줄로 돌리고, 클로드는 이상할 때만 부른다 — 결과 품질은 처음 1주 그림자로 비교.
     - 옮긴 클로드 예약은 **끄기 목록**으로 회신 '채팅 몫'에 모은다(실행기는 예약을 못 끄므로 — 한 번에 묶어서).
  5. 측정: 이 주문 전후 하루 기준으로 회신 파일 수·클로드 예약 실행 수·실행 시간 합계를 `core/ops/run_log.jsonl`에서 비교해 회신에 숫자로.
  6. `core/WIKI.md` 그 줄들·`core/projects/hq.md` 같은 커밋에서 고침. 회신 한 장(이 주문은 판단 필요가 있으니 파일로).
- 실행: A 실행기
- 순서: 1·2·3 오늘 안(아침 창과 겹치지 않음) → 4는 표 먼저, 옮기기는 그림자 확인되는 것부터 차례로(며칠 걸려도 됨, 주문서에 진행 표시).


## O-hq-원인카드 [상태: 진행(2026-12-07 21:30 — A 실행기: 3 seoks DAILY.md 4절·FABLE.md(036647b), 6 news-data EDITOR.md 한 줄(c243b44) 끝 — 12/8 판부터 풍향계 4절이 카드를 씀. 남은 것: 4 Picker 지시문(채팅 몫), 7 12/12 측정) · 이전: 진행(2026-12-05 12:55 — A 실행기: 1·2·5 끝 — 대상 코드 core/tools/why_targets.py(12/4 시험 종목 28·섹터 5, 신저가는 현황판 nl_list·풀 계산 둘 다 없어 빔), 카드 규칙 core/data/why/README.md, Bridge 묶음 9-3절(자리 A·B·C 모두)·COMMITTEE.md 0절·RUN.md 2절. 남은 것: 3·4·6은 12/7(월)까지 A 실행기 정기(아침 창 밖), Picker 지시문은 채팅 몫, 7은 12/12 측정)] 종목이 움직인 이유는 한 곳에서 한 번만 찾고 나눠 쓴다 (12/5 09:20 전략실, 선생님 09:00 "종목이 움직인 이유도 어차피 이유는 하나니까 한곳에서 한번만 찾고 그거 내용 나눠가지는 걸로")
- 지금: 같은 날 같은 종목 원인을 네 곳이 따로 찾는다 — 풍향계 아침코멘트 4절 '웹 사실 조사'(movers·대표 신고가, 종목 원인 일꾼 회당 약 14만), Picker 예약 '왜 움직였나'(07:13, 신고가·신저가 최대 15개씩·섹터·세부 산업), Bridge 분석가(자리 묶음 밖 조사), Paper 기자(기업 카드).
- 정한 것: **찾는 곳 = 풍향계 아침코멘트 4절 '웹 사실 조사' 하나**(마감 뒤 가장 먼저 도는 곳, 이미 출처 순서·'그날 날짜 기사로 확인된 것만' 규칙이 있음). 결과는 허브 **`core/data/why/<미국 날짜>.json`**(원인 카드) 한 장에 쓰고, 나머지는 읽기만 한다.
- 할 일:
  1. 카드 모양: `{"date","made","by":"seoks","items":[{"t":"<티커>","chg":<1일 %>,"why":"한 문장(사실·원인·숫자·날짜)","src":["<이름>|<주소>"],"kind":"실적|가이던스|정책|지표|수주|업종|기타","sure":"확인|추정"}],"sectors":[{"s","why","src"}]}` — '추정'은 Picker 규칙대로 "뚜렷한 개별 뉴스 없음 — 추정: …". `core/data/why/README.md`에 모양·누가 쓰고 누가 읽는지.
  2. 대상 목록을 코드로 한 번에(새 스크립트 `core/tools/why_targets.py <미국 날짜>` — 토큰 0): ① 풍향계 movers 규칙(S&P 500 강·약세 상위 3 + 시총 상위 ±3%) ② 52주 신고가·신저가 S&P 500(풍향계 brief.py·공동 시세풀 기준, 각 최대 15, 1일 수익률 큰 순) ③ Bridge 규칙 모델 보유·관심 종목 중 ±3% ④ 섹터 ETF 1일 상·하위 2개와 1개월 상·하위 1개(시세풀에 있으면). 풍향계 4절이 이 목록을 받아 조사한다(병렬 검색, 한 종목 한 번).
  3. 풍향계 seoks `DAILY.md` 4절·`FABLE.md`: movers·features.why는 카드에서 읽고, 카드를 쓰는 것도 4절이 한다(허브 푸시 — 풍향계 세션에 허브가 붙어 있음). 06:28:30 숫자판·06:40 해석 시각은 그대로 — 조사 시간이 늘면 대상 ④를 빼고 Picker 몫으로 둔다(회신에 적음).
  4. Picker '왜 움직였나'(trig_01ULBh3M3e41M6CxVc8BdMDs): 종목(nh·nl) 줄은 카드 문장을 그대로 `chart/data/why.json`에 옮기고 **새로 검색하지 않는다** — 카드에 없는 종목은 "원인 카드에 없음"으로 비우지 말고 줄을 뺀다. 섹터·세부 산업 줄만 카드의 sectors가 없을 때 직접 찾는다. 지시문 고치기는 채팅 몫(회신 '채팅 몫'에 새 지시문 전문).
  5. Bridge `core/bridge/bundle.py`: 카드를 묶음 새 절('원인 카드')로 싣고, RUN.md·COMMITTEE.md에 "종목 원인은 카드 그대로, 따로 찾지 않는다".
  6. Paper EDITOR.md 기업·실적 영역: 발행이 마감 전이라 카드를 못 쓰므로 그대로 두되, 다음 날 아침 '어제 꼭 알아야 할 것'·이월 판단에서 원인이 필요하면 카드를 먼저 본다(한 줄).
  7. 측정: 전환 첫 주 풍향계 4절 일꾼 토큰과 Picker 예약 실행 시간을 전주와 비교해 효율화 장부(전략실)에 넘길 숫자를 회신 log 한 줄에.
- 순서: 1·2·5는 오늘, 3·4는 화요일(12/8) 아침 판부터 적용 — 아침 창(화~토 04:20~08:45) 밖에서 고친다. 12/8 판이 그림자처럼 같이 돌 필요는 없다(원인 문장은 같은 규칙).
- 실행: A 실행기


## O-bridge-확신80 [상태: 취소(2026-12-09 13:20 전략실 채팅 — 석스님 13:10 "이런거 빠르게 처리해.. 계정b랑 나눠서": Bridge 분석가 자리가 12/8 브리프로 내려감 — 확신 숫자는 브리프 소화 요지(gist conf)가 이미 같은 일을 함)] Bridge 분석가는 Paper·풍향계가 준 내용 중 확신 80 미만만 더 읽는다 (12/5 09:20 전략실, 선생님 09:00 "원자료를 처음부터 다 읽을 필요는 없고.. 확신이 80을 넘지 않는 내용에 대해서만 관련 내용을 추가적으로 읽자. 확신이 80 넘어가는건 페이퍼와 풍향계가 주는 내용 그대로 반영")
- 바뀐 원칙: 12/3 'Bridge는 절감 대상에서 뺀다'를 이 결정이 대신한다(이 범위만 — 협의 구조·조용한 날·검증은 그대로).
- 할 일:
  1. **확신 숫자 만들기**: Paper는 지금 `confidence`가 confirmed/partial/rumor 세 칸뿐이라, `bundle.py`가 항목마다 `확신`(0~100)을 계산해 묶음에 붙인다 — confirmed 90 / partial 60 / rumor 30에서 `detail.checks`의 '엇갈림'·'확인 안 됨' 하나마다 −15, '일치' 2개 이상이고 그 밖이 없으면 +5(최대 95). 풍향계는 수집 숫자(현황판·지표·점수) = 100, 해석 문장(코멘트 points·features)은 아래 3이 생기기 전까지 70.
  2. Paper EDITOR.md(영역 담당 지시·4절 모양): 항목마다 `conf`(0~100, "이 사실과 의미가 맞을 확률")를 영역 담당이 매기게 한 줄 — 있으면 bundle.py가 1의 계산 대신 이것을 쓴다. 같은 커밋에 news-data CLAUDE.md는 손대지 않음.
  3. 풍향계 FABLE.md: tc_points·lq_points·features마다 `conf`(0~100) — 있으면 bundle.py가 쓴다.
  4. 묶음 표시: 항목 줄 끝에 `[확신 N]`. 80 이상은 '그대로 반영' 묶음, 80 미만은 '더 볼 것' 묶음으로 나눠 맨 앞에 목록.
  5. COMMITTEE.md 0·1·3절과 RUN.md 3절: "확신 80 이상 = Paper·풍향계 내용 그대로 쓴다(원문·웹 다시 열지 않음). 80 미만 = 그 항목의 원문 링크·관련 자료만 추가로 읽는다(항목당 검색·열기 3회 안). 묶음 전체를 처음부터 다 읽지 않는다 — 자리 묶음 + '더 볼 것'만." 의장 확인·숫자 검사(publish.py)는 그대로.
  6. 측정: runlog 분석가 줄은 그대로 적고, 12/8~12/12 분석가 1명 평균 토큰·도구 수를 이번 주(17.1만·17.3회)와 비교해 회신 log 한 줄. 판단이 나빠지는지는 Bridge 채점(지난 판 조건)으로 2주 본다.
- 순서: 오늘 안에 bundle.py·문서, 12/8 화요일 판부터 적용. 아침 창 밖에서 고친다.
- 실행: A 실행기

## O-hq-어닝콜수집 [상태: 진행] 시총 상위 60 어닝콜 전문 — 수집 채팅 ↔ 새 금융 판 받는 자리 계약 (12/5 10:30 전략실, 선생님 10:28 "시총 60위까지는 어닝콜 전문을 수집해 보려고 해 … 가장 중요한 등급의 고급 자료" · 10:30 "같은 프로젝트 안이라 너가 전달해")
- 받는 쪽: 이 프로젝트에서 **어닝콜 수집 방법을 맡은 채팅**(무료 API 티어리스트·Alpha Vantage·ROIC.AI를 보던 대화). 수집 방법은 그 채팅이 정하고, 아래 **받는 자리**에만 맞춰 떨군다 — 새 금융 판(석스 브리프·석코노미)이 여기서 바로 읽는다.
- 대상: 시총 상위 60(TOP100 앞 60, 분기 첫날 코드가 갱신), 실적 일정은 `core/data/earnings_cal.json`(Finnhub).
- 받는 자리:
  1. 원문(영구): 드라이브 `AI/경제 리포트함/어닝콜/<YYYY>Q<n>/<티커>-<발표일 YYYY-MM-DD>.txt`
  2. 정리본(비공개): seoks-ledger `digest/calls/<발표일>-<티커>.json` = `{sym, company, fiscal_q, call_date, known_at(UTC ISO), source, url, sections:{prepared, qa}, text_path}` — prepared/qa는 화자 줄 목록 `[{speaker, role, text}]`.
  3. **공개 저장소·공개 화면에는 원문을 두지 않는다**(저작권·약관). 키는 서버 비밀값에만.
- 쓰는 쪽(새 판): 등급 **S**(리포트 A보다 위) → 그날 저녁 소화가 judge로 전문을 읽어 '어닝콜 카드'(가이던스 방향·숫자 3·설비투자·수요·가격 발언·지난 분기 대비 바뀐 말·Q&A에서 피한 것·깨짐 조건 근접) → 다음 날 브리프 Front '어제의 어닝콜'·Brief 근거·석코노미 Depth '이번 주 어닝콜 종합'·TOP100 카드 링크. 원본 계획: 허브 `core/council/2026-12-05-two-papers/final-v2.md` 4-1절.
- 순서: 12/8 창간호 필수 아님. 수집 채팅이 준비되면 받는 자리에 시험 3콜(빅테크) → 새 판 소화가 카드로 읽는지 확인 → 1월 하순 실적 시즌부터 전면. 유료 원천이 필요하면 그 채팅이 석스님께 한 줄로 여쭌다.
- 회신: 수집 채팅이 받는 자리 준비를 마치면 `replylog.py add O-hq-어닝콜수집 …` 한 줄.
- 실행: 어닝콜 수집 채팅(전략실 채팅) — A 실행기 몫 아님
- 진행(12/5 10:55 수집 채팅): 수집기 `core/earnings/collect.py`(규칙 `core/earnings/README.md`) — 받는 자리 계약 그대로. 서버 `earnings-collect` 11:00 뒤 한 번 시험 3콜(MSFT·GOOGL·META). 작업공간 시험: SEC 발표일·회계 분기 7곳 맞음, Alpha Vantage 응답 틀(demo 키 IBM) 확인.
- 12/5 11:25 시험 3콜 도착: 드라이브 `AI/경제 리포트함/어닝콜/2026Q4/` MSFT-2026-10-28(FY2027Q1)·GOOGL-2026-10-28(FY2026Q3)·META-2026-10-21(FY2026Q3), 분기 맞음, seoks-ledger `digest/calls/` 정리본. **새 판 소화 쪽 확인 차례.** 60곳 덮는지 확인(`--probe`)은 석스님 확인 뒤.
- 12/5 12:07 석스님 "바로 수집하자 … 천천히 100위까지 … 없는 것들만 GPT랑 GEMINI" → `earnings-collect` 매일 09:40·17:10(오늘 12:30 한 번 더), 시총 1~100 최근 콜 → 앞 3분기, **지난 콜은 `backfill: true` — 새 판 저녁 소화는 `backfill: false`만 카드로 읽는다(계약 보탬)**. 빈 칸 `_missing.json` → GPT(서버 CLI)·제미나이. 활용 계획 프로젝트 문서 `claude/어닝콜-활용계획-1판-2026-12-05.md`.

## O-hq-실적풀 [상태: 완료(2026-12-09 13:26 B 실행기 — feed_sec.py FACTS_VER 3: eps_dil·opinc·netinc·gross·shares_dil + REV_FIX·4분기 역산 검사·분할 EPS·8-K known_at, 실적 트래킹 답장 core/signal/earnings/inbox/20261209-1340-…, 결과 core/b/results/20261209/실적풀-어닝콜보조.md. 남은 것: 첫 회차 뒤 TOP100·Bridge 편지·팩터 후보) — 이전: 진행(2026-12-09 13:20 전략실 채팅 — 석스님 13:10 "이런거 빠르게 처리해.. 계정b랑 나눠서": '확인'은 기본안(별도 earn-pack 안 둠, feed-sec 확장)으로 전략실이 정함 — B 일감 core/b/inbox/20261209-1320-실적풀-어닝콜보조.md)] 실적 트래킹(earnings) 수집을 따로 두지 않고 공동 데이터 풀 feed-sec 확장으로 (12/5 12:55 신호 수신기, 드라이브 지시서 seoks-ledger dispatch/hq/done/20261205-1246-earnings-…등록·서버수집요청.md)
- 배경: 계정 B 프로젝트 「실적 트래킹」이 서버에 별도 작업 earn-pack(드라이브 `AI/실적 트래킹/06_수집코드/earn_pipeline.py`, 월~토 07:10 + 실적 시즌 22:40, SEC_UA만)을 요청. 이미 있는 것과 겹침: `feed-sec`(SEC submissions 8-K 2.02 실적 사건 + companyfacts 분기 capex·revenue·opcf·cogs·inventory·rpo, 누적→3개월 환산) · `top100-earn-watch`(SEC 새 실적 감지) · `fh-earnings`(`core/data/earnings_cal.json` EPS·매출 예상과 실제) · `earnings-collect`(어닝콜 전문).
- 판단(확신 85): 별도 earn-pack은 두지 않는다 — SEC를 두 길로 읽고 같은 XBRL 함정을 두 번 고치게 됨. 대신 **feed-sec의 FACTS를 넓히고**(EPS 희석·영업이익·순이익·매출총이익·희석주식수 등, 실적 트래킹 earn_pipeline.py의 개념 목록·함정 처리를 참고로 읽기만) `FACTS_VER`를 올려 다시 받는다. 함정 처리: 회사별 매출 개념 고정표(MA 등)·재작성 뒤 4분기 역산 검사(JNJ 2021Q4)·주식분할 EPS 보정·10-Q 지연은 8-K 2.02 사건 시각으로 known_at 보완. 대상은 TOP100 전부(앞 60 핵심).
- 실적 트래킹은 풀에서 읽는다: `core/data/ledger.py get_series(['sec:<티커>.<지표>'])` + `earnings_cal.json`. '알짜장부'(회사×분기 카드·변곡점·체인표)는 그 프로젝트가 드라이브에 쌓는다(풀 원자료를 드라이브에 다시 백업하지 않음 — 영구 원본은 기존 `AI/원장 보관/`).
- 순서: `core/data/README.md` 맨 위 ①~⑦(서버 시험 → 풀 → consumers·SOURCES·registry → catalog.py → 쓸 앱 편지(TOP100·Bridge·실적 트래킹은 드라이브 회신함/earnings/) → 팩터 순환 후보(빅테크4 Capex÷영업현금, NVDA 매출÷빅테크4 Capex) → 회신).
- 확인(선생님): 실적 트래킹이 꼭 별도 earn-pack(드라이브 코드 그대로 서버 예약)을 원하면 그건 새 서버 작업이라 선생님 결정 — 기본안은 '안 둠(풀 확장)'.
- 실행: A 실행기(화~토 04:20~08:45 밖)

## O-hq-어닝콜보조길 [상태: 완료(2026-12-09 13:26 B 실행기 — R1b Equibles는 12/8 붙어 있음, probe 3콜 once 12/9 13:50 다시, ROIC 키 없음 자리, README 속도 줄. 남은 것: probe 결과 README 5절·R4-public·드라이브 회신 — 전략실) — 이전: 진행(2026-12-09 13:20 전략실 채팅 — 석스님 13:10 "이런거 빠르게 처리해.. 계정b랑 나눠서": EQUIBLES_KEY 서버 ok 확인 — B 일감 core/b/inbox/20261209-1320-실적풀-어닝콜보조.md, ROIC_KEY는 서버에 없어 그 길만 건너뜀)] 어닝콜 수집기(earnings-collect)에 Equibles·공개 녹취 페이지 보조 길 (12/5 13:55 신호 수신기, 드라이브 지시서 seoks-ledger dispatch/hq/done/20261205-1348-earnings-…녹취록-무료-자동수집-추가.md)
- 배경: 실적 트래킹(earnings)이 '녹취록 무료 자동 수집'(시총 100위, Alpha Vantage·Equibles 무료 키, 매일, 토큰 0)을 서버 배치 요청에 더해 달라고 함. **이미 O-hq-어닝콜수집의 `earnings-collect`(매일 09:40·17:10, 시총 1~100, R1 Alpha Vantage, 12/5 오후 기준 정리본 19콜)가 같은 일을 하고 있어 새 작업은 두지 않는다.** 받는 자리도 계약(`core/earnings/README.md` 1절 — 드라이브 `AI/경제 리포트함/어닝콜/`·seoks-ledger `digest/calls/`) 그대로 — 실적 트래킹 `02_원자료/녹취록/`에 따로 두지 않고 거기서 읽는다.
- 할 일(빠진 몫만):
  1. `collect.py`에 R1b Equibles(`api.equibles.com/v1`, 무료 하루 100회 → 90회 상한, 키 `EQUIBLES_KEY`) — Alpha Vantage가 없음·한도일 때만. 키가 없으면 그 길만 건너뛰고 `_status.json`에 'EQUIBLES_KEY 없음'(지금 R1처럼). 과거 깊이·응답 모양은 키 들어온 뒤 `--probe`로 3콜 시험하고 README 5절에 기록.
  2. R4-public 예비 길로 공개 녹취 페이지(Motley Fool) — R1·R1b 모두 없고 발표 3일 지난 칸만, `core/earnings/README.md` 4절 규칙대로(robots·약관 확인, 서버 스크립트 하루 30쪽 아래).
  3. 메우기 속도: 두 길을 합치면 하루 약 110칸 → 100곳×4분기 전부 약 1주(지금 약 3주). README 2절 '속도' 줄 고치기.
  4. 끝나면 실적 트래킹 드라이브 회신함(seoks-ledger `dispatch/회신/earnings/`)에 '쓸 수 있음' 한 장 — 정리본 읽는 자리와 `call` 칸 알짜(가이던스 문장·부정어 비율·질문 주제·말투 변화)는 그 프로젝트가 정리본에서 뽑는다.
- 선생님 몫(한 번): roic.ai·equibles.com 가입해 키를 받고 서버 SSH에서 `sudo seoks-secret ROIC_KEY` · `sudo seoks-secret EQUIBLES_KEY`(값을 물으면 붙여 넣기). ALPHAVANTAGE_KEY는 이미 들어가 있음(12/5 v2).
- **v2 바꿈(12/5 14:35 신호 수신기, 드라이브 지시서 seoks-ledger dispatch/hq/done/20261205-1429-earnings-…녹취록-최종안-v2.md — v1 할 일 1·2를 아래로 대신)**:
  - 길 순서: **새 콜**은 R1a ROIC.AI(무료 분당 5회·하루 제한 없음, 회사당 최근 2건만 → 새 콜 전용, 키 `ROIC_KEY`) → R1b Equibles(하루 90회 상한, `EQUIBLES_KEY`) → R1 Alpha Vantage(지금 그대로 23회) → R4-public Motley Fool → R3-ir 회사 IR. **지난 콜 메우기**는 Equibles(최근 28분기 안팎) + Alpha Vantage만(ROIC.AI 무료는 과거가 없음). 키 없는 길은 건너뛰고 `_status.json`에 'ROIC_KEY 없음'처럼.
  - 실트 확인 사항(12/5 석스님 크롬): Equibles 공개 페이지에 약 88곳, 빠짐 AAPL·CVX·ASML·SAN·AZN·TM·BABA·SHEL·MUFG·CRM·SKHY → 이 12곳 최신 콜은 ROIC.AI에 다 있음(SKHY 포함, 6-K로 돌릴 필요 없음). **BRK-B는 어닝콜이 없어 대상에서 뺀다**(`_missing.json`에 '콜 없음'으로 확정).
  - 호출: 종목당 목록 1 + 원문 1 = 2회, 시즌 최대 하루 20곳 = 40회로 한도 안. 받은 분기는 다시 안 받음(지금 `_coverage.json` 그대로), 성공한 길·시각은 `_routes.jsonl`.
  - 시각: 지금 09:40·17:10에 **시즌(1·4·7·10월 중순~다음 달 말) 22:40 한 번 더**(미국 장 끝난 뒤 콜). 발표일은 지금처럼 SEC 8-K 2.02 + 나스닥 실적 달력(`api.nasdaq.com/api/calendar/earnings?date=`)을 앞날 예고로 더해 '발표일~+7일' 칸만 새 콜로 시도.
  - 그대로 두는 것(실트 v2와 다른 점, 회신에 설명): 받는 자리는 1절 계약(드라이브 `경제 리포트함/어닝콜/`·seoks-ledger `digest/calls/`) — 실트 `02_원자료/녹취록/`에 따로 쌓지 않음. 서버 SQLite FTS5 검색 색인은 2단계(정리본이 50콜 넘으면 `digest/calls/` 위에 서버 한 파일로 — 분석실은 검색 결과 문단만 읽음). `call` 칸 알짜 뽑기·새 변곡 규칙 4개는 실트 몫(정리본에서 코드로). 매일 알림 없음 — 주 1회(월 07:10) `_coverage.json`을 드라이브 `실적 트래킹/05_그림자테스트/녹취록_커버리지.csv`로도 내보내고, 7일 넘게 못 받은 새 콜이 생길 때만 알림.
  - 속도: 세 길이면 메우기 하루 약 110칸 → 약 1주(지금 약 3주).
- **v3 확정(12/5 14:48 신호 수신기, 드라이브 지시서 seoks-ledger dispatch/hq/done/20261205-1441-earnings-…녹취록-확정본-v3-+-코드.md — v2 길 순서·시각 줄을 아래로 대신, 나머지 v2 줄은 그대로)**:
  - 길 순서(새 콜·메우기 공통): **R1b Equibles**(하루 80회, 한도 100 — `GET /v1/stocks/{T}/investor-events?eventType=EarningsCall` → `/v1/stocks/{T}/earnings-calls/{FY}/{FQ}/speakers?limit=200&offset=`, `Authorization: Bearer`, `hasMore`로 페이지) → **R1a ROIC.AI**(분당 5회 = 13초 간격, 회사당 최근 2건 — `api.roic.ai/v3.0.0/company-events?identifier=EXCH:SYM&content=transcript` → `documents/transcripts/{id}/raw`, 화자 없음, 거래소 접두어는 첫 회 찾아 상태에 저장) → **R1 Alpha Vantage**(20회) → R4-public → R3-ir. SEC 8-K/6-K 실적발표문은 녹취록이 아니라 품질 1 연결만(수집기는 SEC를 녹취록 길로 부르지 않음).
  - 품질 `quality` 칸을 정리본에 더함: 3 = 화자·발표/Q&A 갖춘 전문(Equibles·AV), 2 = 화자 없는 원시 전사(ROIC.AI — Q&A 구분이 확인되면 3), 1 = 실적발표문만, 0 = 없음. **더 높은 품질일 때만 바꿔 넣고, 3이면 다시 시도하지 않음.** Q&A 나눔: ① 역할 Analyst 첫 발언 ② 진행자의 질문 안내 문장 ③ 둘 다 없으면 발표부로만 두고 품질 한 단계 낮춤.
  - 시도 날: 발표 당일·+1·+3·+7·+14, 일정 없는 종목은 주 1회 나눠 점검, 429·예산 끝이면 멈추고 다음 날 이어받기. 일정 백업에 나스닥 달력(`api.nasdaq.com/api/calendar/earnings?date=`). 달력분기 환산 = 기간 끝 −45일(없으면 콜 날짜 −75일) — MU(9월 결산)로 시험.
  - 시각: **시즌 22:40 추가는 하지 않는다**(v3 '하루 1회 단순화'). 새 서버 cron(07:10 transcripts.py)과 따로 SQLite 장부는 두지 않고 지금 `earnings-collect`(09:40·17:10 — 09:40이 미국 콜 끝난 다음 아침이라 v3 07:10과 같은 몫)에 길만 더한다. 실트 드라이브 `06_수집코드/transcripts.py`는 주소·응답 모양 참고로만 읽는다.
  - 시험 9곳: NVDA·TSM·AAPL·CRM·ASML·SHEL·BRK-B(콜 없음 확정)·SKHY·MU — 분기 맞음·발표/Q&A 나눔·중복 없음·재실행 이어받기·길별 품질 기록. 키 들어온 뒤 `--probe`로.
- 실행: A 실행기(화~토 04:20~08:45 밖)

## O-hq-GPT종료준비 [상태: 취소(2026-12-12 17:08 석스님 "gpt는 유지할께" — 아무것도 끄거나 옮기지 않음. 실행기는 이 주문의 남은 3단계를 하지 않는다) — 옛 상태: 진행(2026-12-07 21:58 — A 실행기: 1·2 끝 — core/agents/GPT_END.md 목록 12줄·대안(조사원·레딧은 제미나이, xcheck는 제미나이+클로드, 표지·차트 그림·바이오스·Codex 로그인은 끔). 남은 것: 3 바꾸기 — 12/15쯤 조사원 그림자 이틀 → 12/18 전환, 나머지 12/20까지 A 실행기 정기(아침 창 밖)) — 12/20까지 바꿈] GPT(Codex) 의존 작업을 제미나이·클로드로 옮기기 (12/7 20:27 전략실, 석스님 "이달 말이면 gpt는 구독을 끊을 생각 … gemini와 클로드 2계정을 이용해 볼까 … 12월 21일까지만 이용할 수 있어")
- **12/9 05:0x 석스님 "gpt 활용도 면에서 어때? 21일까지 gpt도 잘 봐봐.. gpt도 놔두는 게 좋으면 그리하고 gemini 쓰임이 많으면 제미나이 상위 요금제를 결제"** → 전략실 판단: ① 12/20까지 GPT를 더 쓴다(이미 낸 값, 12/7 주간 84% 남음) — 두 번째 시각(second_opinion)·협의체 한 자리·xcheck·Paper 조사원은 GPT와 제미나이에 번갈아 보내고, 결과마다 `core/agents/tasks/out/_eval.jsonl`에 채택·부분·버림을 남긴다. ② **12/18 판정**(A 실행기): 같은 종류 일에서 GPT 채택률이 제미나이보다 뚜렷이 높고(10%p↑, 표본 각 8건↑) 제미나이·API로 못 메우는 일이 있으면 '유지'를 석스님께 권함, 아니면 예정대로 12/21 종료. ③ **Antigravity 구독의 'Claude and GPT models' 줄(주간 99% 남음)**에 GPT 모델이 들어 있는지 확인 — 들어 있으면 ChatGPT 구독을 끊어도 GPT 시각은 남는다(D줄 통로 열기 일감 `core/b/inbox/20261208-2230-D줄-일감통로-열기.md`에 함께). ④ 제미나이 상위 요금제는 **지금은 불필요** — agy 주간 92% 남음(12/9 03:17), 일감 채택 4·부분 3/7. 올릴 조건: 주간 사용 70% 넘는 주가 두 번 연속이거나 5시간 한도에 막혀 일이 멈출 때 — 그때 석스님께 권함.

- 12/21부터 GPT(Codex CLI·웹)를 쓸 수 없다고 보고 준비한다. 그 전까지는 남은 사용량 안에서 그대로 쓴다(12/7 기준 주간 84% 남음 — 제미나이 주간 1% 사용).
- 1) `core/runner/jobs.json`에서 lane `codex`·Codex 인증을 쓰는 작업 전부(nd-research-gpt·nd-reddit gpt·nd-cover·nd-chart-art·nd-seokscope-gpt·xcheck GPT 쪽·agent-tasks gpt 등)와 지시문·코드의 GPT 호출을 목록으로 → `core/agents/GPT_END.md`.
- 2) 작업마다 대안: 제미나이(API+검색)로 바꿈 / 클로드 예약으로 흡수 / 끔(쓰임 장부로 안 쓰이는 것). 교차 확인(xcheck)은 제미나이 단독 + 클로드 확인으로.
- 3) 12/20까지 바꾸고, 12/21 00:00 이후 Codex 인증 작업이 실패 편지를 쏟지 않게 막는다(`enabled:false`). `core/agents/AGENTS.md`·`core/WIKI.md` GPT 줄 고침.
- 실행: A 실행기(화~토 04:20~08:45 밖). 끝나면 replylog 한 줄.

## O-hq-한경큰리포트 [상태: 완료(2026-12-08 19:30 전략실 채팅 — hk-big-once verdict '끝'(19편 모두 이미 있음, 막힘 0) → 2는 report-keep 대신 새 하루 10편 `report-pick`(daily10.py)의 한경 원천으로 들어감, O-hq-리포트10) / 옛: 진행(2026-12-07 21:45 신호 수신기 — 2는 선생님 확인 받음(21:37 "서버가 매일 하게"), verdict '끝'이면 실행 / 21:40 A 실행기: 1 서버 일회 작업 hk-big-once(12/7 21:50~12/8 03:30) 걸어 둠 — core/reports/hk_big.py·hk_big_1207.json(목록 문서에 report_idx가 없어 한경 산업 목록에서 제목으로 찾음, 리포트함·반영완료 같은 제목은 건너뜀). 남은 것: 다음 정기에 seoks-ledger reports/drive/hk_big.json verdict 확인 → '끝'이면 1 완료·research 회신함에 한 줄, '서버 막힘'이면 research에 PC 길 회신) ] 한경 컨센서스 20쪽 이상 산업 리포트를 서버가 받아 리포트함에 (12/7 21:10 신호 수신기, 드라이브 지시서 seoks-ledger dispatch/hq/done/20261207-2059-research-리포트-수집-경과·막힌-길)
- 배경: research(계정 B 「자료조사」)가 한경 컨센서스 산업 리포트 2주 치(11/23~12/07) 153건 중 Weekly·Daily 빼고 20쪽 이상 19건을 골라 목록 문서 「20쪽 이상 산업·심층 리포트 목록 (2026-11-23~12-07)」을 리포트함에 넣었다. 클라우드 curl은 프록시 403, 드라이브 연결 업로드는 파일당 약 3MB 한도라 13건이 막힘. 번호(report_idx) 19개는 그 목록 문서에.
- 1(실행: A 실행기, 일회): 목록 문서의 report_idx를 읽고, **리포트함·반영완료에 같은 제목이 있는 것은 빼고**(report-keep이 네이버 쪽으로 이미 넣은 것 다수 — SK 'IT인플레이션'·SK 자동차산업·iM '양보다 질'·유진 '빅파마' 등) 나머지만 서버 `once` 작업으로 `https://consensus.hankyung.com/analysis/downpdf?report_idx=<번호>`를 4초 간격으로 받아 `core/reports/drive.py`로 리포트함에 `YYYYMMDD_증권사_제목.pdf`(md5 중복 건너뜀, 지우기 없음). 서울 서버 IP가 한경에 막히면(403·429 연속) 멈추고 research 회신함에 '서버 막힘' — 그때 대안은 선생님 PC Remote Control(research가 카드 올려 둠).
- 2(선생님 확인 필요 — 새 정기 작업): 매주 한 번 서버가 한경 컨센서스 산업 리포트 쪽수를 세어 20쪽 이상만 리포트함에(research 제안). 1이 되면 report-keep에 한경 원천을 더하는 쪽(새 예약 대신 기존 작업 확장)을 권함.
  - (12/7 21:35 신호 수신기) 선생님 12/07 21:21 결정 "꾸준히 매일 찾아서 올리는 역할을 하자, 하루 최대 10개까지" — research 3번째 편지(seoks-ledger dispatch/hq/done/20261207-2122-research-…). 방향: 1의 verdict가 '끝'이면 **새 예약 없이 report-keep(평일 09:00)에 한경 컨센서스 산업·시장·경제 20쪽↑(기준 SOURCES.md 2-7, 정기물 빼고)을 더한다** — 실행 전 선생님 한 줄 확인(새 원천을 정기 작업에 붙이는 일). '서버 막힘'이면 research의 대안 B(선생님 PC 19:13 예약 — research가 지시문 보유)를 선생님께. 어느 쪽이든 research 회신함에 결과 한 줄.
  - (12/7 21:45 신호 수신기) **선생님 확인 받음 — 12/07 21:37 "서버가 매일 하게"**(research 4번째 지시서 seoks-ledger dispatch/hq/done/20261207-2138-research-…로 전달). 그래서 2의 실행 조건은 hk-big-once verdict 하나뿐: 12/8 03:30 뒤 첫 정기(A 실행기)가 seoks-ledger `reports/drive/hk_big.json`을 보고 **'끝'이면 report-keep(평일 09:00)에 한경 컨센서스 산업·시장·경제 원천을 더해 매일 돌림**(기준 SOURCES.md 2-7: 20쪽↑·정기물 제외·관심 축 7:그 밖 3·한 증권사/한 섹터 하루 3건·하루 최대 10건, 새 예약 아님) → research 회신함에 한 줄. **'서버 막힘'이면** 서버 확장 없이 research 회신함에 '서버 막힘'만(B 지시문은 research가 그때 선생님께 드림). hk_big_1207.json에 research가 준 report_idx 19개를 넣었고, research가 21:20에 이미 올린 3건(654566·654515·654493)은 건너뜀.

## O-hq-석코노미예약 [상태: 진행(2026-12-08 13:15 — 구성 고침·계정 분배 확정, 원본 core/seokonomy/PLAN.md · 공정 코드·B 예약 셋은 B 일감 core/b/inbox/20261208-1315-석코노미-공정·예약.md(12/10 09:00~) · GPT 검수 12/10 18:00 · A 점검 예약 토 09:20)] 석코노미 예약을 새 판 경로로 다시 만들기 (12/7 23:20 전략실)
- 20:05 자동 세션이 만든 「석코노미 — 주간지」 예약(trig_01AyARxDb37p5Qtht8FS4hm8)은 되돌린 판의 경로(core/brief/RUN-weekly.md·core/brief/today.py)를 가리켜 12/7 23:19에 껐다. 그 세션의 RUN-weekly.md는 갈래 `wip/brief-alt`에 있다.
- 12/10까지: CONTRACT 경로(core/brief/tools/today.py --slot weekly, core/seokonomy/hold/<토>/)로 RUN-weekly.md를 다시 쓰고(alt 판을 바탕으로), 서버 seokonomy-lock(토 09:50)·release(09:57) 작업, 화면(seokonomy/) 칸 맞추기, 예약 다시 만들기(채팅 몫 — 토 08:35). 첫 호 12/12 10:00.
- 실행: 전략실 채팅(예약) + A 실행기(코드)
- **12/8 13:15 바뀜(석스님 12:37)**: ① '리포트 인뎁스 1편' → **증권가 한 주 종합**(그 주 리포트 전부를 엮어 의미 — PLAN 1절) ② 추가 칸 9개를 호마다 셋 이하로 나눠 넣음(1호 숫자 성적표·바뀐 것·증권가 종합, 2호 실적 결산·돈의 흐름·놓친 것·내 장부(잠금), 3호 정책 시계·이번 주의 개념 — PLAN 2절) ③ **석코노미 제작은 계정 B 예약**(B는 목 07:00 초기화라 주말이 B의 앞쪽, A는 월 20:00 초기화라 주말이 끝 — PLAN 4절), A는 토 09:20 점검·잠금 칸만 ④ 12/10 석코노미 코드는 A에서 빼고 B로(몰림 없애기 — PLAN 6절). 실행: B 실행기(코드·B 예약) + 전략실 채팅(A 점검 예약).

## O-hq-실적레이더-2판 [상태: 진행(12/8 13:47 1번 화면 끝 — 전략실 채팅: core/radar/v2/app.html 반복 막기(인용·숫자·문장 한 번만), 좋아짐·섞임·나빠짐 태그·주가 해석 문구·산업 온도 점수·다음에 볼 것 칸 뺌, 맨 위 '이 발표가 실에 남긴 것'(공급·수요·가격·증설 말 3줄 — 지금은 코드가 추림, 12/14 API 카드기가 대신), '같은 마디 회사·다음에 확인할 발표'(확정일 + 지난 발표+91일 어림 '쯤'), 시작 화면은 최근 14일 발표만·없으면 '쉬는 기간 — 다음은 …'·다음 90일 발표·지난 시즌은 접기. 공개판 다시 만듦. 실행기는 2번부터 · 12/9 B: 공시 주목 숫자 watch_numbers.py·서버 radar-watch(첫 실전 12/18 MU), 시험 core/b/results/20261210/레이더-주목숫자.md, Front 연결은 08:45 뒤)] 협의체(Fable 의장·Opus 둘) 최종안대로 레이더를 '병목 추적 실 장부'로 다시 세움 (12/8 13:15 전략실, 석스님 12:47 "밸류체인 아이디어는 좋은데 그 외에는 모두 구림.. 최근 발표도 계속 반복 … 뭘 제공할건지 … 100위까지 엮고 … 밸류체인에서 필요하면 넣는 로직 … 놓치지 않고 받을건지" · 13:08 "서버 클로드 api 쓰자 … 적극 활용 … 400$ … api 활용이 가능한 곳에서는 지체없이 써")
- 기준 = `core/radar/COUNCIL-2026-12-08.md`(최종안, 프로젝트 문서 `claude/실적레이더-협의체최종안-1판-2026-12-08.md`). 단, 3절 '석스님 확인 1'과 B1 판정은 13:08 결정으로 아래처럼 바뀜.
- 정체성: 회사 실적 열람기 ✕ → "병목이 어느 마디에 있고 이번 발표로 어디로 옮겨 갔나"를 1차 자료로 고쳐 쓰는 실 장부. 단위 = 마디·실, 회사 카드는 재료.
- **13:08 결정 반영 — 서버 Claude API 적극 사용(월 예산 400달러, 레이더 몫 상한 월 150달러부터)**: 콜마다 사실 장부 추출·1차 카드·질의응답 한글 풀이를 서버 Claude API로 자동(등급은 `core/models/roles.json` — 추출은 work 등급, 마디 판정·실 종합은 judge 등급). Gemini는 대조(교차 검증)로 내림. 51~100위·실 핵심도 모델 카드(코드 카드 판정 취소 — 깊이는 그대로 병목 실에 먼저). 비용은 `core/ops/ask/` 사용량 장부에 '레이더' 줄로, 하루 15달러·월 150달러 넘으면 경보.
- 버림(되돌리지 않음 — decision_guard pin 대상): 좋아짐·나빠짐·섞임 태그 / 회사별 '공급 부족' 한 칸 병목 표시 / 개수 비율 산업 온도·1곳짜리 마디 점수 / 개수형 시즌 한 줄 / 시즌 밖 '최근 발표' 목록 / note·say·주장 8·새 위험·다음에 볼 것 별도 칸 / 주가 반응 해석 문구 / 기준 없는 체인 밖 회사 / 시총순 카드 채우기 / MU 하루에 고정된 감시.
- 할 일(누가·기한·완료 기준 — 최종안 5절 표가 원본, API 몫만 바뀜):
  1. **12/11 계정 A(이 실행기)**: 반복 제거(사실마다 주인 한 칸, 빌드 검사 — 같은 인용 2회·같은 숫자 3회면 실패, 중복 인용 44→0) · '곧 발표' 버그(카드 있는 회사가 빠짐 — 다음 발표일을 상태와 따로) · 판정 태그 폐지 → '실에 남긴 것'(강화·완화·새로 생김) 자리 · 시즌 밖 시작 화면(병목 한 줄·실 띠 / 14일 안 발표만 / 다음 검증표·90일 달력 / 선행 자료 / 말 맞힘 회고). 화면은 화~토 04:20~08:45 밖.
  1-1. **(12/8 13:52 전략실 발견 — 실행기 오늘 21:17 회차 몫) 공개판 자동 갱신이 없다**: radar/index.html은 12/8 09:37 손 빌드 뒤로 다시 만드는 서버 작업이 없음(radar-sync는 문답 API 자료만). 서버 작업 `radar-build` 를 만든다 — `core/radar/v2_build.py`(작업 폴더 자료: sec_numbers·digest/calls·top100·chains) → `v2/render.py --qa-api /api` → radar/index.html 커밋, 매일 17:40(earnings-collect 17:10 뒤)·09:55 + 새 정리본·API 카드가 들어오면 watch로. 화~토 04:20~08:45엔 쓰지 않음. 회사 수·발표 수가 전 판보다 크게 줄면(10% 넘게) 올리지 않고 hq 편지.
  2. **12/10·12/11 서버**: AVGO·COST 그림자 감시(보도자료만, 접수 뒤 10분 안 감지 기록) — watch.py를 날짜·티커 인자로.
  3. **12/14 서버 코드(A 작성)**: watch.py 준비 원고 기준선(12/17 링크 기록, 새 링크만, 글에서 분기 확인) · 8-K 접수 '시각' 기준 · collect.py 발표 3일 안 빈 응답은 다음 실행 재시도(14일 쉼 예외) · MU 발표 전 예상치 고정 저장 · 06:20까지 못 받으면 급한 경보 · 12/18 05:40~09:05 장부 커밋 작업 쉬기. 완료 = 12/16 오늘 날짜 시험에서 '대기' 유지.
  4. **→ 계정 B 일감 core/b/inbox/20261208-1345-레이더-API카드기.md로 넘김(12/8 13:50 — 실행기는 하지 않음)** ~~12/14 서버 코드(A 작성)~~ — API 카드기 `core/radar/api_card.py`**: 보도자료·녹취 정리본 → 사실 장부(사실마다 번호·출처 위치·15단어 미만 인용) → 마디 병목 질문 5개 답 → '실에 남긴 것' 3줄·말 맞힘. 인용 원문 대조는 코드(틀리면 다시 쓰게). 서버 작업 `radar-api-card`(녹취·보도자료가 새로 들어오면 돌고, 메우기는 13~21시 밖). 키는 서버 비밀값(chart-api와 같은 ANTHROPIC_API_KEY)만.
  5. **12/15 리허설**: API 카드기로 MU FQ4·ORCL·AVGO 실제 생성 + Gemini 대조 → 인용 대조 통과율·비용 보고. 통과하면 12/16부터 지난 4분기 100곳 메우기(API, 레이더 몫 상한 안).
  6. **12/10 07:00 리셋 뒤 계정 B(core/b/inbox/ 일감, 상한 15%)**: 메모리 마디 병목 질문 5개 지난 분기 답 검수 + AAPL–MU 선(애플 '메모리 가격' 발언) — 12/11까지, MU 마디 화면 표. 카드 쓰기는 API로 넘어가므로 B는 검수·마디 판정만.
  7. **12/20까지 GPT**: 빈 녹취 메우기(빈 칸 수 감소 보고).
  8. **12/18 MU 당일**: 서버 06:30 코드 속보 + API 카드기 1차(보도자료·준비 원고) → 계정 A 07:40까지 '실에 남긴 것' 3줄·말 맞힘 확인 → 08:30 Front, 12/19 Depth. 기존 예약 trig_0137WckWYutCHC6kAKfLfuNv 지시문 새 틀 반영은 전략실 채팅 몫.
  9. **→ 계정 B 일감 core/b/inbox/20261208-1350-레이더-명부·새실·체인후보.md로 당김(12/8 13:50 — 실행기는 하지 않음)**: 명부 `universe.json`(TOP100 + 실 핵심 30 이하) · 새 실 '실물 경기'(15곳) · 기존 마디로 14곳 옮김(APH→연결, NEE→전력, ARM→칩, QCOM→기기 등) · 실 밖 4곳(통신 3·WELL) · `chain_candidates.py`(관문: 시총 100억 달러 초과·숫자나 영문 녹취 길 / 점수 공시35·상호20·반복20·병목15·최근10 / 60점↑ 후보, 40점↓ 2달이면 뺌 / 상한 30·마디당 4 / 매달 첫 일요일).
  10. **1월 둘째 주 월간 협의체 → 서버**: 실 핵심 확정(30곳 이하, 전력 마디 카드 2장 이상 — VRT·ETN·CEG·VST·서버·패키징 먼저).
  11. **1월 하순 시즌 전**: 병목 장부 v1(마디별 완판 기간·수요 증가율·공급 증설률·가격 방향) · 엇갈림 경보 · 말 맞힘 장부 · `watch --auto`(일정 + 최신 8-K 2분마다) · 일정 −3~+90일·예상치 쌓기·SEC 날짜 대조 · 시즌 수집 하루 4회 · `gap.py`(하루 2회, 보도자료 당일·녹취 D+2·카드 D+3 넘으면 본부 편지, 화면 '아직 못 받음') · 보도자료 숫자 '잠정' → 10-Q 대조. 완료 = 리허설 하루 20곳(API 카드기 처리량 포함).
- 순위 변동: 매달 첫 거래일, 들어오기 95위 안·나가기 110위 밖 2달 연속.
- 정해진 것: 질의응답 한글 풀이는 지금처럼 비밀번호 뒤(공개 화면은 요약·15단어 미만 인용, 카드당 6개 상한) · 새 실 '실물 경기'·실 밖 4곳 진행.
- 겹침: 녹취 수집·받는 자리 = O-hq-어닝콜수집, 숫자 = O-hq-실적풀, 옛 O-hq-실적레이더의 남은 것(thermo.py 개수형 온도계)은 이 주문의 병목 판으로 대체 — thermo.py는 '선행 자료(대만 월매출·한국 수출)' 칸만 살림.
- 실행: A 실행기(화~토 04:20~08:45 밖) · 회신은 막힘·판단·채팅 몫만, 나머지 replylog

## O-hq-실적레이더 [상태: 진행(2026-12-08 07:35 — 녹취록 합치기 끝: 정리본 32→370, 칸 있음 32→279/318·최근 콜 32→88/100, AV 줄 285→38 · 전수 점검 audit.py로 분기 오인 4건(CRM·CRWD·DELL·UNH) 정리, 분기 검사 새 판·본 콜 우선(call_kind) · Equibles 길 켬(probe 3콜: CRWD·DELL 받음, CRM 아직) · 회신 둘(07:10 배치·07:40 결과) · 편지 넷 처리 · 첫 가동 MU FQ1-27(12/18) 서버 감시·예약 둘·B·GPT·제미나이 일감 걸어 둠. 남은 것: 면 온도계 thermo.py(12/14), Front '어제의 어닝콜' 칸 연결(core/brief — 아침 창 밖), 파일럿 나머지 5곳) → 12/8 13:15 남은 것은 O-hq-실적레이더-2판으로 넘김] 실적 레이더(옛 기업분석 top100 확장) 등록·배치 회신과 녹취록 합치기 (12/8 06:30 전략실, 계정 B 「실적 트래킹」 12/6 편지 넷 — seoks-ledger dispatch/hq/done/20261206-0707·1409·2048·2127)
- 겹침 막기(12/8 07:50 전략실): MU 12/15 리허설은 trig_017Nccog6W6hRB2RPCvG742x, 12/18 당일 카드는 trig_0137WckWYutCHC6kAKfLfuNv **한 곳만** 쓴다. 본부 세션의 send_later 둘(12/15 21:00·12/18 05:50)은 **점검만**(서버 earnings-watch·예약이 돌았는지, 막혔으면 그때만 손댐) — 카드를 따로 쓰지 않는다. → 12/8 11시 전략실: 12/18 05:50 send_later(trig_01SwBC9TnKHAwZMTmuTis7Bj)는 지시문에 '카드를 써서 Front에 넣는다'가 남아 있어(컴퓨터 묶임이라 지시문을 여기서 못 고침) 겹쳐 쓸 수 있어 **끔**. 당일 점검·보고는 trig_0137WckWYutCHC6kAKfLfuNv가 끝 줄로 한다. 12/15 21:00 점검은 그대로.
- **12/15 21:00 리허설 점검(전략실) — 12/18 당일 담당(trig_0137WckWYutCHC6kAKfLfuNv)은 이 줄을 먼저 따른다**:
  - 리허설 통과: 보도자료·숫자 06:03, 1차 카드 06:40(마감 07:40), 숫자 대조 18/18, 준비 원고 CDN 길 07:27 성공(status.json prepared ok). 이웃 카드: NVDA·MSFT·TSM·AAPL·AMAT·LRCX·SKHY·WDC·삼성(005930.KS)은 레이더 radar.json에 있음, SNDK만 없음(자료 없음 — 당일 선 후보에서 SNDK는 '대기'). 메모리 온도계 thermo.py는 O-hq-실적레이더-2판 병목 판으로 대체됨(따로 만들지 않음).
  - **카드는 서버가 먼저 쓴다(겹침 금지)**: 12/9 뒤로 서버 사슬 `earnings-watch`(보도자료 06:01 감지) → `radar-api-card`(after earnings-watch:changed — 보도자료·준비 원고·녹취로 카드) → `radar-rebuild` → `radar/briefs.json`·`radar/handoff.json` → 브리프 화면 '그날 분석'(brief/desk.js가 열 때마다 읽음)으로 자동으로 이어진다. 그래서 당일 담당은 ① seoks-ledger `radar/cards_api/`에 MU FY2027Q1 카드가 생겼으면 **카드를 새로 쓰지 말고** 숫자(press key)·인용 대조·GPT 대조만 해서 틀린 칸을 고치고, 07:40까지 안 생기면 그때만 지시 3)대로 1차 카드를 쓴다. ② ROIC로 받은 녹취는 transcript.txt만 두지 말고 받는 자리 계약(core/earnings/README.md — `digest/calls/<발표일>-MU.json`, call_kind 'post_call_qa')으로도 넣고 `core/runner/kick/radar-api-card.txt`를 고쳐 2차 보강을 서버가 하게 한다. ③ `core/earnings/day/` 공개 요약은 만들지 않아도 된다(브리프는 radar/handoff.json을 읽음) — 대신 08:20 전에 radar/handoff.json에 MU가 들어갔는지만 확인하고, 없으면 `core/runner/kick/radar-rebuild.txt`를 고친다.
  - ROIC에는 본 콜이 아니라 'Q&A만 하는 실적 뒤 애널리스트 콜'만 올라온다(리허설 확인). 07:40 전에 안 보이면 기다리지 않는다.
  - **12/18 MU 당일 결과(trig_0137WckWYutCHC6kAKfLfuNv)**: 보도자료 06:04 감지 · 서버 카드기 06:07·06:27 실패(추출은 됨, $0 — 보도자료만일 때) → **1차 카드 06:40 계정 A가 대신**(cards_api 틀, 인용 9/9 원문 대조) · radar-rebuild 깨움 20분 무응답이라 07:02 handoff.json에 MU 손으로 넣음 → 07:34 서버 rebuild가 정식으로 이어받음, 08:28 브리프에 MU 실림 · 녹취: ROIC 무료판엔 10:00까지 FY27Q1 콜 안 올라옴(호출 10회) → 09:44 earnings-collect(Equibles) 본 콜 정리본 → 서버 카드기 09:51 성공(인용 12/12) → **2차 09:55**: 서버 카드는 말한 것 vs 한 것 숫자만 채움, a 카드(radar/cards/a/MU-FY2027Q1.json)에 콜 주장 10·언급 5·지난 분기와 말 비교, 최종 묶음 seoks-ledger radar/day/2026-12-18-MU-final.json(선 후보 NVDA 65·AAPL 45·ASML 45 — 확정은 1월 협의체, 면 온도계 한 줄) · GPT 대조 09:07 도착(07:30 목표보다 늦음) 숫자 8/9 같음·1개 GPT 빈칸 — 우리 값 고정 · **막힌 것과 대안**: ① IR 준비 원고 PDF를 09:00까지 못 받음 — 실제 이름이 `Q1FY27-Prepared-Remarks.pdf`(하이픈 없음)라 CDN 틀 3개가 빗나감 → watch.py 틀 맨 앞에 하이픈 없는 틀 더함(다음 MU 3월 발표부터) ② 서버 카드기가 '보도자료만' 입력에서 실패 — 로그가 허브에 안 옴 → 대안: log-tail 작업 목록에 radar-api-card를 더하고 다음 실적일 전에 보도자료만으로 시험(실행기 몫) ③ kick 파일 깨움이 20분 넘게 안 돎 — 당일엔 handoff 손 반영으로 막았고, 다음엔 07:00까지 안 돌면 바로 손 반영.
- **기준 = 설계 확정본 드라이브 「07_실적레이더_설계문서_최종_20261206」(석스님 확정) — 핵심은 점·선·면(12/8 06:33 석스님 "점선면의 개념 도입하기로 했는데 그 부분이 이 앱의 핵심")**:
  - 점 = 기업 카드: 발표 즉시 상위 등급이 녹취록·보도자료로 한 장, 숫자는 코드(SEC XBRL — 공동 풀에서), 주장은 원문 인용(카드는 비공개 DB에만, 공개 화면엔 숫자·한 줄).
  - 선 = 밸류 체인: 카드 언급·10-K로 후보, 코드 신뢰도(공시35·상호20·반복20·강도15·최근10), 새 선은 월간 협의체 고유 권한, 교차 기업 주시 목록.
  - 면 = 산업 지도: 온도계 점수 매일(코드)·주간 판단(상위)·월간 협의체 4위원(월 확정 기준선 + 주간 잠정). 월간 선행(대만 월매출 `twse:`·한국 수출 `ecos:exports`·소매판매·제조업 지수 — 공동 풀).
  - 관계도 탭(기본 묶음 8개는 석스님 확인 대기).
- **모으는 것(12/8 06:31 석스님 "분기실적, 어닝콜 스크립트와 공식 자료들이 우선 … 센티멘트 이런 건 우리 일간지 주간지 자료 활용")**: ① 분기 실적 숫자(SEC XBRL 10-Q·10-K, 해외 6-K·20-F) ② 어닝콜 녹취록 ③ 공식 자료(8-K 보도자료·실적 슬라이드·주주서한·IR 가이던스·10-K 사업 위험·고객 집중) 셋뿐. 감성·뉴스·주가 반응 해석·애널리스트 시각·거시는 새로 모으지 않고 석스 브리프·석코노미 자료(소화 카드 `digest:cards`·리포트 카드·Wind·공동 풀)를 읽기만. 설계본의 서프라이즈·1일·5일 반응은 `core/data/earnings_cal.json`(Finnhub 예상·실제)·공동 시세 풀(`prices.py get_daily`)에서 코드로 계산.
- **보관(설계 존중, 겹침만 막음)**: 카드·체인·지도 결과 = 서버 SQLite `/srv/seoks/radar/radar.db`(영구, 레이더 작업만 씀) — 주 1회 `sqlite3 .backup` 사본을 드라이브 `AI/실적 트래킹/radar_db/`로(backup.sh drive에 한 줄, DB가 생기면 본부가 더함). SEC 숫자는 feed-sec 확장 공동 풀에서 읽어 넣음(O-hq-실적풀 — 같은 SEC를 두 번 받지 않음), 녹취록은 seoks-ledger `digest/calls/`에서 읽음. 일간지용 04:00 스냅숏 = radar.db → seoks-ledger `radar/snapshot/<날짜>.json`(비공개, 브리프·석코노미가 읽음).
- 겹치는 줄은 그 주문을 따른다: 숫자 수집 = O-hq-실적풀 · 녹취록 수집기·받는 자리 = O-hq-어닝콜수집(`core/earnings/README.md`) · Equibles·ROIC 키 길 = O-hq-어닝콜보조길.
- 한 일: 1 `core/earnings/import_drive.py` + 서버 한 번 작업 `earnings-import-drive`(12/8 06:55~13:00, kick `core/runner/kick/earnings-import-drive.txt`) — 드라이브 `AI/실적 트래킹/02_원자료(백업)/*__어닝콜__*` → seoks-ledger `digest/calls/`(backfill:true, route b-drive-equibles|roic, 발표일은 SEC 8-K 2.02 회계 분기로 맞춤, ±10일 있으면 건너뜀, 품질 3,000단어·Q&A 표지·끝 잘림) + `_coverage.json` '있음' → 이어서 collect.py를 키 없이 돌려 `_status.json` progress·queue만 다시 셈(Alpha Vantage 23회는 빈 칸에만). 결과 `digest/calls/_import_drive.json`. 2 회신 드라이브 `AI/Seoks App/회신함/earnings/` 「20261208-전략실-실적레이더-배치회신」. 3 위키 12절 명부 earnings 줄·8절 어닝콜 줄, `core/data/feed_macro.py`에 FRED 셋(투자등급 스프레드 BAMLC0A0CM·소매판매 RSAFS·필라델피아 연준 제조업 GACDFSA066MSFRBPHI — ISM 대용).
- 다음 걸음(점·선·면 차례):
  ① 합치기 결과 확인 — `_import_drive.json` fail·no_date를 `_missing.json`과 합쳐 크롬 빈 칸 메우기 목록으로 회신함에.
  ② **점(파일럿)**: 6곳(NVDA·MSFT·TSM·MU·AAPL·JPM) 한 분기 기업 카드 — 재료 = 공동 풀 SEC 숫자 + `digest/calls/` + 8-K 보도자료, L1 추출기 `core/earnings/extract.py`(어닝콜 활용계획 1판 L1 — 가이던스 문장·숫자 언급·질문 주제·부정어 비율, 코드·토큰 0)를 먼저 → 카드 작성은 계정 B 레이더 작업, 결과 radar.db. 동시에 feed-sec FACTS 확장(O-hq-실적풀).
  ③ **선**: 파일럿 카드 언급·10-K로 체인 후보와 신뢰도 점수(코드) → 첫 월간 협의체가 선 확정.
  ④ **면**: 온도계 점수(코드, 매일) → 주간 판단 → 월간 협의체 기준선.
  ⑤ 화면: top100 저장소 화면을 점(기업 카드에 최근 콜 날짜·바뀐 말 한 줄, 숫자·요약만) → 선(밸류 체인 탭) → 면(산업 지도) → 관계도 순서로(화~토 04:20~08:45 밖). 100곳 확대는 파일럿 점검 뒤.
- 키(12/8 갱신): EQUIBLES_KEY 서버에 들어옴(석스님) → collect.py R1b, `earnings-probe-equibles` 3콜 시험. ROIC는 claude.ai 커넥터(`mcp__Roic_MCP__*`, 무료 = 회사당 최근 2콜, 달력 유료)로 계정 A 당일 작업이 씀 — 서버 ROIC_KEY는 미정(들어오면 R1a를 probe 뒤 켬). ALPHAVANTAGE_KEY는 그대로. 석스님 손: 관계도 기본 묶음 8개 확인만.
- 실행: A 실행기(화~토 04:20~08:45 밖)
- **첫 가동 = MU FQ1-27(12/18 KST)** (석스님 06:36 "마이크론 실적 발표나면 그때부터 시작. 미리 만들어두고 나오면 즉시 어닝콜 자료 받아서 나오게. 연산량 과하면 계정별로 나눠"). 일정: 미 12/17(목) 장 뒤 보도자료(8-K) ≈ 한국 12/18(금) 06:01, 콜 14:30 MT = 06:30 KST. 파일럿 6곳 중 MU를 먼저 실전으로.
  - 마감표: **12/11** 수집·감시 코드(끝 — 12/8 `core/earnings/watch.py`·작업 `earnings-watch`, 작업실 시험 FQ4 8-K에서 숫자 줄 8·가이던스 8·표 120) · **12/14** 이웃 카드 완료(계정 B 일감 `core/b/inbox/20261208-0700-MU첫가동-지난분기·이웃카드.md`) + 면 기준선 코드 · **12/15** 리허설(서버 `earnings-watch-rehearsal` 06:00 — MU FQ4 9/30 자료를 실시간처럼, 같은 날 계정 A 리허설 세션이 1차 카드 07:40까지 + ROIC 커넥터로 `get_earnings_call_transcript(MU, 2026, 4)` 실제 받기 시험) · **12/17 저녁** 준비 확인(감시 cron·예약·몫 잠금·GPT 당일 일감).
  - 서버(토큰 0): `earnings-watch` 12/18 05:50~09:00 2분마다 — EDGAR MU 8-K → 보도자료 글·숫자·가이던스(코드), Micron IR 준비 원고(있으면) → 비공개 seoks-ledger `digest/calls/live/2026-12-17-MU/`(status.json stage waiting→press→prepared). 녹취록(Q&A)은 당일 창엔 계정 A가 ROIC 커넥터로(`list_earnings_calls(MU, 2027, 1)`로 등장 확인 → `get_earnings_call_transcript(MU, 2027, 1, text)`), 09:00 뒤엔 earnings-collect(Equibles→AV). 시간외 주가는 공동 시세 풀. 숫자 = 코드, 인용 대조 = 코드.
  - 2단계 출고: ① 1차 카드(보도자료 + 준비 원고, 숫자는 코드·말은 인용) **07:40까지** → 12/18 08:30 석스 브리프 Front '어제의 어닝콜' 칸(08:20 잠금 전) ② 2차(Q&A 녹취록 오면) 카드 보강 + 선·면 갱신 → 12/19(토) 석코노미 Depth '메모리 지도'. 원문은 비공개 장부·드라이브만, 공개 화면은 요약 + 15단어 미만 인용.
  - 계정 나누기: 서버 = 숫자·감시·인용 대조 / 계정 A(본부) = 당일 MU 점 카드·면 판단(예약 「실적 레이더 MU 당일 카드(12/18)」 trig_0137WckWYutCHC6kAKfLfuNv 12/18 06:35 한 번 · 「…리허설(12/15)」 trig_017Nccog6W6hRB2RPCvG742x 12/15 06:35 한 번 — 녹취록은 ROIC 커넥터 먼저, 없으면 서버 정리본) / 계정 B(12/10 07:00 리셋 뒤) = MU FY2026 Q1~Q3 + 선 이웃 최신(NVDA·MSFT·TSM·AAPL·SNDK·AMAT·LRCX, SKHY·삼성 영문 IR) — 이미 받은 녹취록 먼저 / GPT(12/21까지) = 사전 `core/agents/tasks/req/20261208-gpt-mu-fq4-card.json`(FQ4 독립 카드 → A·B 카드 표본 대조), 당일 `20261218-gpt-mu-fq1-card.json`(06:40 뒤 독립 카드 → A 1차와 대조) / Gemini = `20261208-gem-mu-10k-chain.json`(FY26 10-K 고객 집중·공급망 → 선 후보), GPT 실패 시 당일 대조 대체. 레이더 시험판(core/radar/, 별도 작업자)과 같은 회사·분기 카드는 겹쳐 쓰지 않는다.
  - 한도: `core/ops/quota.json`(서버·A·B 한 통 — Equibles 하루 90 중 서버 60·A 15·B 15, AV 23 서버만, ROIC 분당 5·새 콜 전용 A 당일 우선, 레이더 시험판 ROIC 20회). **12/18 06:00~09:00 ROIC·Equibles는 A 당일 작업 전용 잠금**(collect.py가 읽음). 쓴 쪽이 쓴 수를 남김(B는 `calls_used`).
  - 면(남은 일, 12/14까지): 메모리 산업 온도계 기준선 코드 — 한국 수출(`ecos:exports`, 반도체 품목은 feed_ecos에 더할 것)·대만 월매출(`twse:rev_*`, 메모리·패키징 계열)·풀의 메모리 관련 시세(MU·SNDK·WDC·SKHY 등) → 점수 하루 한 번(코드). 자리는 레이더 시험판과 맞춰 `core/earnings/thermo.py`(결과 seoks-ledger `radar/thermo/memory.json`).
  - **12/15 리허설 결과(A 리허설 세션 trig_017Nccog6W6hRB2RPCvG742x, 06:35~06:45 KST)** — MU FQ4-26(미 9/30) 자료를 '오늘 나온 것'처럼:
    - 걸린 시간: 서버 감시 06:00 시작 → 보도자료·숫자 06:03(3분) · ROIC 커넥터 `list_earnings_calls(MU)` 약 3초(FY26 Q4·Q3 두 콜 = 무료 '최근 2콜') · `get_earnings_call_transcript(MU, 2026, 4, text)` 약 7초, 발언 56줄(애널리스트 18·경영진 27)·5,574단어 → 1차 카드 06:40 · 공개 한 줄 초안 06:40(카드 안 `public_draft`). 07:40 마감보다 1시간 앞. 쓴 몫: ROIC 2회·Equibles 0.
    - 결과(비공개): 카드 seoks-ledger `radar/rehearsal/MU-FY2026Q4.json`(틀 키 + guidance·calls_used·cross_check·timing) · 녹취 원문 `digest/calls/live/2026-09-30-MU-rehearsal/transcript.txt`(애널리스트 줄에 `(Analyst, 회사)` 붙임) · press.json에 `key` 칸 더함.
    - 교차 대조(B 12/8 카드·GPT 12/8 카드): 숫자 비교 가능한 6칸(매출·총마진·영업마진·EPS·가이던스 중간값·설비투자) **셋 다 같음 18/18**, 전년 대비 증가율만 A 계산(+379.1%)·B·GPT 비움. 주장: B 8개 중 7 같은 뜻 + 1 부분(중국 2노드), GPT 5개 중 2 같음·1 방향만·2 확인 불가(준비 원고·본 콜 문장 — 우리 원문 밖). 인용 코드 대조(군말·기호 정규화): A 14/14 · B 9/12(받아쓰기 차이 'HPM 4E'·'two nodes') · GPT 1/6. tone 수요·공급 3/3 같음, guide는 A·B raise / GPT none으로 갈림.
    - 막힌 곳 → 고친 것: ① **가이던스 표 값이 안 뽑힘**(press.json guidance가 표 머리 줄뿐 — $61.5B±1.5·총마진 86.25%·EPS가 글 속에만) → `watch.py key_numbers()` 더함(고침, 리허설 보도자료로 시험: 매출·전 분기·전년·증가율·GAAP/Non-GAAP 총마진·영업마진·EPS·가이던스 표 4줄·사업부 4곳·설비투자 모두 맞음, 결과 press.json `key`·status `press.key`) ② **준비 원고 '아직 없음'** — IR 페이지가 자바스크립트로 그려져 링크 긁기가 못 찾음(FQ4 원고는 실제로 있었음 — GPT 카드 출처가 그 PDF) → MU는 문서 CDN 주소를 직접 묻는 길(`PREPARED_CDN`, 회계 분기는 `_fq`로 12월 보고 = 다음 해 1분기)을 더함(고침). 주소 틀이 맞는지는 서버에서만 확인 가능 → `earnings-watch-rehearsal` once를 **07:20으로 다시 걸어** 같은 폴더에서 준비 원고만 다시 시도(결과 status.json `prepared`).
    - 12/18 전에 정할 것·지킬 것: ③ **ROIC에는 'Q&A만 하는 실적 뒤 애널리스트 콜'만 있다**(MU는 본 콜 대신 준비 원고 PDF + 이 콜). 1차 카드(07:40)는 보도자료 key + 준비 원고로 쓰고, ROIC 녹취는 콜(06:30 시작, 약 1시간) 뒤 들어오는 대로 2차 보강 — 07:40 전에 `list_earnings_calls(MU, 2027, 1)`에 안 보이면 기다리지 않는다. ④ **tone.guide 뜻 고정**: '다음 분기 가이던스 중간값 vs 이번 분기 실적' 방향(raise = 높음)으로 쓰고, 지난 가이던스 대비는 `guide_vs_prior` 칸에 따로(없으면 null). ⑤ **revenue_yoy_pct**: 보도자료 두 값으로 코드가 계산한 값은 넣는다(추정 아님) — key.revenue_yoy_pct. ⑥ 인용 대조는 원천마다 받아쓰기가 달라(군말 'you know'·숫자 'two/2'·'HPM') 글자 그대로 비교하면 틀린 경보가 난다 → 서버 인용 대조도 정규화(소문자·기호·군말 빼기)로. ⑦ 12/17 저녁 준비 확인 때 07:20 재시도 결과로 CDN 주소가 맞았는지 본다 — 안 맞으면 대안: 당일 A 세션이 IR 페이지를 클로드 브라우저로 열어 PDF 주소를 받아 `--ir-page` 대신 kick으로 넘기거나, 준비 원고 없이 보도자료 key만으로 1차 카드(이번 리허설 품질로 충분 — 숫자 18/18).


## O-hq-제미나이CLI [상태: 완료(2026-12-08 16:40 전략실 채팅 — 석스님 키링 설치·agy 로그인 끝, 서버 시험 통과(키링 세션에서 답 '확인'). 일감 통로 제미나이 = agy 먼저 → 실패면 API. 구독 남은 양은 서버 agy-usage가 3시간마다 core/ops/agy_usage.json(compute.py C 줄 자동 실측). Antigravity 구독엔 Claude·GPT 모델 몫도 따로 있음(usage 표) — 쓸지는 다음에))] 제미나이 일은 가능하면 CLI(구독 몫)로 (석스님 12/8 14:06 "제미나이 일은 가능하다면 cli로 쓰도록 해")
- ① 끝: `core/agents/tasks/run.py` — `run_gemini`가 CLI(`gemini -p … -o json`, API 키를 뺀 환경 = 구글 계정 로그인)를 먼저, 명령 없음·로그인 없음·한도(429·quota)·형식 오류면 API로 넘김. 결과 meta `route: cli | api(CLI 안 됨: …)`. 강제로 API만 쓰려면 환경 `GEMINI_ROUTE=api`.
- ② 서버 시험 `probe-gemini-cli`(줄 codex, 12/8 14:11 한 번, 다시는 `core/runner/kick/probe-gemini-cli.txt`) → `core/ops/probe_gemini_cli.json`. ok면 끝. **명령 없음**이면 실행기가 줄 codex 사용자에 설치(`npm i -g --prefix ~/.local @google/gemini-cli`, PATH 확인)하는 서버 한 번 작업을 걸고 다시 시험. **로그인 필요(auth)**면 선생님 손 한 묶음: 서버 터미널에서 실행기 사용자로 `gemini` 한 번 → 'Login with Google' → 제미나이 구독 계정으로 로그인(기기 코드). 로그인 뒤 kick 파일을 고쳐 다시 시험. **한도(quota)**면 그대로 둠(API로 넘어감) — compute.py C 줄에 석스님 실측을 받는다.
- ③ news-data의 Gemini API 세 곳(analyze_gemini.py·reddit_research.py gemini·gemini_tasks.py) = B 일감 `core/b/inbox/20261208-1415-제미나이-CLI먼저-news-data.md`(15:00 뒤, 상한 6%).
- 연산 배분: CLI로 돈 몫은 제미나이 구독(C 줄), API로 넘어간 몫은 구독 밖 — 스킬 seoks-compute 5절.
- 실행: ②의 후속은 A 실행기(정기 13:17·21:17에 probe 결과 확인), ③은 B 실행기.

## O-hq-브리프잠금 [상태: 완료(2026-12-08 09:05 — A 실행기: 원인 = 서버 저장소 잠금 경합(radar-ko 55분이 허브·seoks-ledger 잠금을 쥐어 08:20 잠금 시각이 밀리고, late_ok 30분이 지나 재시도도 안 걸림 + 08:43 깨우기는 큰 자리가 바빠 '처음 본 파일 = 기록만'으로 묻힘). 08:58 다시 깨움 → 08:59 정규 잠금(숫자 56·빠짐 0·고칠 것 0, 마감 잠금·수정판 필요 없음) → 09:00 공개(late) → 09:01 전환 합침 → seoks.app/brief/ 200 확인. 재발 막기: brief-lock 실패 사유 lock-err 커밋(대안 B)·예비 시각 08:23~11:55·radar-ko not_during 04:00~09:30·11:50~12:30. brief-lock-early(09:45)는 잠긴 판이 있어 건너뜀)] 석스 브리프 창간호 잠금이 서버에서 안 돎 → 대안 A로 손 잠금·공개 (12/8 08:46 전략실, 석스님 08:45 "A")
- 근거 편지: core/signal/hq/inbox/20261208-0843-brief-서버잠금-안돎.md (대기판 07:50 완료·`lock.py --pre` 통과·경고 0, 그런데 brief-precheck·brief-lock 결과 커밋이 08:43까지 없음).
- 할 일(선점 `claim.py take signal-20261208-0843-brief-서버잠금-안돎.md` — 수신기가 잡았으면 건너뜀):
  1. 서버에서 `LEDGER_DIR=… python3 core/brief/tools/lock.py --lock --date 2026-12-08`를 손으로 한 번 돌려 실패 원인을 본다(runner 로그·runner_status.json의 brief-lock 칸도).
  2. 원인이 시세 풀에 없는 숫자 토큰이면 그 사실 칸만 `--deadline`(빠짐 표기)로 잠근다 → `locked/2026-12-08.json`·checks 통과 → brief-switch가 합치고 release·deploy로 바로 공개(`late:true`, `published_at`). 실행기가 jobs.json 새 줄을 못 읽은 것이면 실행기를 다시 읽혀 brief-lock을 즉시 돌린다.
  3. 공개 뒤 빠진 숫자는 `--revise` 수정판으로 채운다.
  4. 재발 막기(대안 B): brief-lock이 실패해도 `core/brief/check/<판>-lock-err.json`을 커밋하게 commit 조건을 바꾼다(12/9 08:20 전에).
- 12:00 `brief-lock-deadline`은 안전망으로 그대로 둔다(끄지 않음). 옛 Paper·Bridge로 되돌리지 않는다(RUNBOOK).
- 회신: 공개 시각·원인·수정판 여부를 replylog 한 줄, 막히면 회신 파일 + 확신 80 규칙.
- 실행: A 실행기(지금 바로)


## O-hq-리포트10 [상태: 완료(2026-12-13 B 실행기 — W50 마무리, D-hq-2026-12-13-W50마무리 ③: 리포트함 9판이 대신) · 옛 상태: 진행(2026-12-08 19:30 전략실 채팅 — 코드·서버 작업·화면·규칙 올림, 첫 회 오늘 밤: report-backlog-export 19:30~ → B 21:07 / report-backlog-gemini 20:50 / report-pick 21:40 → report-card 22:20 → report-lens 00:10)] 리포트 하루 10편 + 카드 공유 + Lens 논리 장부 + 석코노미 면 인뎁스
- 석스님 12/8 19:01 "매일 리포트를 무조건 다 받지 말고 20페이지 이상되는 미국을 설명하는 것만 10편정도 받아.. 주말 포함해서 매일 10개.. 한번 받은거 또 받아서 2번 쓰는일 없게 … 여러개를 보면서 일관된 논리 … 상반된 견해가 있다면 그건 둘다 … 알맹이 다 빼고 그냥 거죽만 얘기할거면 아예 다 빼 … 석코노미 … 면으로 해석한 깊이 있는 리포트를 너가 직접" · 19:05 "멋진 말로 탭하나 … 한번 읽은거는 다른 곳에서도 또 읽지 않게" · 19:08 "정말 중요한거는 매일 3개 정도만 너가 직접 하고 나머지는 계정 b든 제미나이든" · 19:09 "밀린 리포트들 요약 다 b에게 시켜서 카드로"
- 실행: A 실행기(정기 13:17·21:17 안전망)
- 한 일(12/8 19:30): `core/reports/daily10.py`·`card.py`·`lens.py`, `telegram.py`(20쪽↑·미국 후보와 모델 포트만), 서버 작업 report-pick·report-card·report-lens·report-backlog-export(한 번)·report-backlog-gemini·report-card-import, report-keep 끔, core-reports 원문 안 받음, 브리프 Lens 탭(`brief/lens.js`), 규칙 `core/reports/README.md` 3판·SOURCES·RUN-digest pm(리포트 다시 안 읽고 카드 옮겨 적기)·석코노미 PLAN 1절, 결정 고정 P-20261208-8~12, B 일감 `core/b/inbox/20261208-1915-밀린리포트-카드.md`, research 회신(매일 고르기 멈춤).
- B 결과(12/8 19:42 편지 `core/signal/hq/inbox/done/20261208-1942-b-결과.md`, 19:45 신호 수신기 기록): backlog B 몫 17편 모두 카드(없는 숫자 0·빠진 칸 0) → seoks-ledger `reports/cards/2026-11·2026-12/` 푸시, 다음은 서버 report-card-import. 원문 8만 자 잘림(특히 b5bcbb)은 필요하면 그 id만 다시 내보내 '보충' 일감.
- 남은 것(다음 정기가 확인): ① 오늘 밤 첫 회 결과 — `reports/daily10/<날짜>.json` 10편인지, 카드 reader 나눔(claude-judge 3)·verified 숫자 수, Lens `core/brief/lens/latest.json` 생겼는지 ② agy가 report.txt 파일을 읽는지(안 되면 Gemini API로 넘어가는지) — 실패면 card.py 고침 ③ 12/13(일) 효율화 보고에 쓰임 장부(`reports/lens/usage.json`)·리포트 API 비용 ④ 토 석코노미 예약(계정 B 토 08:35)이 PLAN 1절 새 인뎁스대로 쓰는지 — 12/12 09:20 A 점검

## O-hq-점선면 [상태: 진행(2026-12-08 19:55 전략실 채팅 — 결정 D-hq-2026-12-08-3 기록, B 일감 셋(항목 1·2+4·3) '바로', 제미나이 일감 둘(관세청 10일 수출 규격·추정치 수정 원천) 올림. 나머지는 아래 마감대로 A 실행기·A 예약 · 20:42 B: 관세청 Itemtrade 열림 확인·24개월 받게 고침 → kr_exp 채워짐(thesis-cards 20:42 '멀음'), 결과 core/b/results/20261209/공공데이터-키.md) · 21:29 B: 태블릿 최적화 2번 자산관리사 wealth/ CSS(768↑ 글자 17px·손가락 44px·13형 가로 폭) — 3번 석코노미·레이더와 브리프 안쪽 2단 남음 · 12/9 05:40 B: 비중 서버 1~3 끝 — core/wealth/score.py(두 묶음 따로 채점·판단 재료 feed.json, 작업 wealth-score)·/api/wealth/weights·feed(레이더 쿠키 Path /api로 넓힘)·wealth/app.js 주 1회 보내기, 설치 손 0(서비스 6시간 재시작·다음 배포), 결과 core/b/results/20261209/비중-서버.md · 12/9 05:30 B: 태블릿 4차 — 레이더 템플릿·공개판·석코노미 커밋, 브리프 안쪽 2단은 08:45 뒤 패치 적용(core/b/results/20261209/tablet/brief-inner.patch)] 점·선·면·검증·자산 조언 보강 — 내 앱만 봐도 되게, 앱 사이사이에, 오래 갈 토큰으로 (12/8 19:15 석스님 "점…선…면…포트 조언 … 협의체가 붙어서 … 오케이하면 즉시 시작", 19:39 "선-면-조언 이 라인 잘 보강해줘. 내가 가진 앱들 사이사이에 잘 들어올 수 있도록.. 난 다른거 아무것도 안보고 내가 만든 앱만 보고 싶어 … 지속가능할려면 어느정도 토큰량의 효율성도")
- 원본: 안건 `core/council/2026-12-08-dot-line-plane/BRIEF.md` · 의견 `opinions/`·`core/agents/tasks/out/20261208-*council*` · **합의안 `final.md`**(비공개 덧붙임 seoks-ledger `council/2026-12-08-dot-line-plane/final-private.md`) · 프로젝트 문서 `claude/점선면-보강계획-1판-2026-12-08.md`.
- 석스님 결정(19:4x): 합의안 12항목 그대로 · 실계좌는 **주 1회 비중만**(금액 없이) 비공개 장부로 · '기대 깨짐' 울릴 때 최대 행동 = **추가 매수 멈춤 + 부검 3문**(1월 과거 재생 뒤 다시) · 반도체 1/3·상품 25%는 **미국 계좌·가족 전체 둘 다 따로 표시** · 결정판 = 일요일 브리핑 D절을 바꿈(의장 권고, 읽을 것 순증 0).
- **원칙(19:39)**: ① 석스님은 앱만 본다 — 외부 거울(가격·컨센서스·반대 진영·실계좌 성적)도 **앱 안으로** 들인다. 새 앱·새 탭 0. ② 선·면·조언은 지금 읽는 세 자리에 끼운다(아래 배치도) — 석스님이 여는 곳은 매일 브리프, 토 석코노미, 일 자산관리사 맨 위 결정판뿐. ③ 오래 갈 토큰: 새 몫은 서버 코드(토큰 0) 먼저, 반복틀은 서버 API(Sonnet), 판단만 A. 새로 늘어나는 정기 비용 상한 = **API 월 10달러·A 판단 주 2건·제미나이 주 1회**(넘으면 이 주문에 경보 줄, 4주 안 읽힌 칸은 접어 순증 0).

- **읽히는 글·화면(19:43 석스님 "결국 내가 읽어야 하니까 … 근거가 있고, 논리적인 글 … AI 티 나는 어색한 문장은 안 됨")**: 이 주문으로 생기는 모든 글·칸은 `core/WRITING.md`(결론 → 근거 2~3·숫자마다 뜻 → 반대 근거 1 → 다음에 볼 것, AI 티 금지표, 한 화면 한 메시지, 늘리면 접기)를 지킨다. 점검 = 글은 polish(제미나이)→클로드 판정 + korean-humanizer S1 0건, 새 화면·칸은 design-critique 한 번 → 첫 판을 석스님께 보이고 반응 반영. 결정판·경보 문장은 기계 틀 문장이 아니라 WRITING.md 4절 본보기처럼 사람이 쓴 문장으로(서버 API가 쓸 때도 같은 기준).

- **설계 이름은 글에 쓰지 않음(20:03 석스님 "면이 어떻고 선이 어떻고 이런 걸 직접적으로 언급해서 맥락 없게 하지 말고 … 풀어서")**: 점·선·면·기대 깨짐·결정판·id 같은 말은 데이터 칸에만, 화면·글은 뜻을 풀어 쓴다(`core/WRITING.md` 1-1절). 아래 표의 이름들도 설계 이름이다.
- **아이패드 프로 먼저(19:55)**: 새 칸·화면의 기준 화면은 아이패드 프로 13·11형 가로·세로(`core/WRITING.md` 3절), 기존 금융 화면 최적화는 B 일감 `20261208-2000-태블릿-최적화.md`.

### 앱 사이사이 배치도 (선 → 면 → 조언)
| 층 | 들어가는 자리 | 무엇이 보이나 | 만드는 쪽(토큰) |
|---|---|---|---|
| 점→선 | 브리프 Front 핫이슈 카드 | 카드마다 '닿는 축·지표' 꼬리표(hits, ±) — 소식이 내 논리 어디를 밀고 당기는지 | 소화 카드 칸(하루 약 2천) |
| 선 | 실적 레이더 | 가이던스 방향(up·keep·down) → 논리 카드 guide 지표 | 서버 API 분기 약 $1 |
| 선→면 | 브리프 Brief 조건판 | 축 상대강도·'기대 깨짐' 줄을 반증 계열에 더함, 예측마다 근거(basis) | 서버 코드(0) |
| **면(장부)** | 석코노미 Depth 인뎁스 → 면 장부 `core/thesis/FRAMES.md`(비공개 원본 seoks-ledger `frames/`) | 면 3~6개를 쌓아 두고 매주 하나를 세우거나 고침 — 주장·받치는 선·시나리오 2~3과 확률·맞수 면·버리는 조건. 브리프 regime이 '오늘 기운 면' 한 구절로 가리킴, 자산관리사 결정판이 면 상태와 비중을 나란히 | 기존 인뎁스(top) 안 · 채점은 서버 |
| 면 | 석코노미 '내 논리 판정' | 생각 B#별 지지·반대 상위 3(선 장부 요약) + 반대 진영 3석 요지 + 축 카드 맞수 가설 1 + 독립 근거 n건 | 제미나이 주 1회(구독) + 기존 제작 안 |
| 면 검증 | 일요일 브리핑 D절 = 결정판 공개 부분 | 성적표(자리·축별 n·유효 n·skill, 30건 전 '참고') + 카드 신호등 변화 | 서버 scorecard(0) |
| 조언 | 자산관리사 맨 위 = 결정판 비공개 부분 | 경보·약속 이행 문장·두 기준 비중 거리·성과 거울(지수·축 ETF·가만히 둔 포트)·지난 조언 성적 | 코드 + Opus 주 1회 |
- GPT는 12/21 종료 — 블라인드 반론은 제미나이(다른 계열)로, 12/21 뒤 GPT 자리 없음.

### 항목·담당·마감 (합의안 5절)
1. 자동 채점(+결정판 성적표) — B 일감 `core/b/inbox/done/20261208-1950-점선면-1-자동채점.md` — 12/10(묶기·edge 12/14) — **12/8 B 완료**: `fusion_machine.py`·`--machine`·edge5·lock 거절 규칙·jobs(fusion-score·once fusion-verify-1211), 첫 실채점 12/11 23:40(요약 `core/b/results/20261209/점선면-1.md`)
2. 논리 카드 되살리기 + 4. 소화 카드 열쇠 — B 일감 `20261208-1952-점선면-2-논리카드·소화열쇠.md` — 12/14 — **12/8 B 완료**(요약 `core/b/results/20261209/점선면-2.md`; 남은 손: 서버 `DATA_GO_KR_KEY`, 비공개 `thesis/beliefs.json` B# id 목록) · 관세청 규격은 제미나이 `20261208-gem-customs-semi`
3. 기대 깨짐·괴리 경보(그림자)·자산관리사 입력 잇기·비중 주 1회 내보내기 — B 일감 `20261208-1954-점선면-3-기대깨짐·괴리경보.md` — 12/14(추정치 줄 12/31) — **12/8 B: 1·2 완료**(expect.py·alerts·replay once), 3~5 설계만 `core/b/results/20261209/점선면-3.md`(4·5는 석스님 토큰 손 뒤) · 추정치 원천 제미나이 `20261208-gem-revisions-source`
5. 일요일 결정판 첫 장 — A 실행기: 일요일 브리핑 예약(trig_017QzYeBV8NMm7gnj3nTGCNt)이 읽는 절차 문서에 D절 = scorecard 표 + 카드 신호등 변화 + 조건 변수 10개 이하(지시문 대신 절차 문서) — 12/13
6. 사전 약정 초안(경보 시 '추가 매수 멈춤 + 부검 3문'·구성 변경 전 24시간 대기·이유 한 줄·유지하려면 반박문 세 줄) + 조언 장부(seoks-ledger `decisions/`) — A 전략실 초안 12/17 → 석스님 서명 12/21
7. 성과 거울 — B 일감(목 리셋 뒤) — 12/31 첫 장
8. 면의 성적(면 장부 시나리오 확률 브라이어 채점, 국면·풍향계 5구간 다음 1·4주 분포, 조건판 발동 뒤 채점, 예측 형식 통일) — B 일감 — 12/21
9. 반론 독립(금요일: 제미나이 반대 진영 3석·블라인드 반론, 축 카드 맞수 가설, 독립 근거 n건) — A 실행기가 석코노미 절차 문서에 칸 + 제미나이 정기 일감 — 12/31 첫 회
10. 과거 재생(2000·2008·2018·2022·2026) — B 일감 — 1/9
11. 선 장부(그림자) — 서버 + API — 1/31
12. 가족 자산판(금고 안) + 첫 본판정 — B + 석스님 첫 입력 — 3/31
- 실행: A 실행기(5·6·9와 B 결과 확인·상태 줄), B 실행기(B 일감)


## O-hq-빈칸채우기 [상태: 완료(2026-12-09 13:20 전략실 채팅 — 석스님 13:10 "이런거 빠르게 처리해.. 계정b랑 나눠서": B 결과 core/b/results/20261209/ 빈칸-채우기·13F-30곳·TOP100-자동갱신 셋, 서버 gaps-scan 매일 22:40 — 남은 빈칸은 gaps.json blocked 4줄)] 내 앱들 빈 칸 채우기 + TOP100·13F 30곳 앞당김
- 석스님 12/8 20:00 "기업 top100이든 내가 가진 것중 못한것들 다 채우고.. 구루 13f도 계정 b한테 맡겨서 30개 채워넣자" · 19:51 "계정 b는 주간 토큰 88% 사용 … 내일 아침 7시에 리셋 … 무거운 작업 있으면 b한테 시켜 빠르게"
- 실행: 계정 B 실행기(일감 `core/b/inbox/20261208-1325-13F-30곳-재구축.md` 1순위 · `20261208-1320-TOP100-자동갱신-1단계.md` 2순위 — 둘 다 할 때 '바로'로 앞당김 · `20261208-2005-빈칸-채우기-전수.md` 3순위). 리셋 전엔 되는 데까지, 리셋 뒤 이어서.
- 확인(A 실행기 정기): `core/b/results/20261209/` 결과 셋, `core/ops/gaps.json` 앱별 빈 칸 수.

## O-hq-API이관 [상태: 진행(2026-12-08 22:00 전략실 채팅 — B 일감 `core/b/inbox/20261208-2200-API-공용통로·이관1차.md` 올림)] Claude API 두 키(A·B 각 200달러, 월 400달러)로 정해진 틀의 반복 일을 옮겨 채팅·예약 세션 여력을 지키고 품질은 그대로 (12/8 21:54 석스님 "계정 b도 api 200달러 받으니까..총 400달러치야.. api 쓸 수 있는 것들은 적극 활용해서 채팅 토큰 여력 확보 및 퀄리티 유지 하자")
- 원칙: 세션(구독)은 판단·최종 글·석스님 대화·협의체만, 읽기·뽑기·분류·1차 카드·초안은 서버 API. 새 일을 짤 때 'API로 되나'를 먼저 묻는다(hq.md 공통 규칙). 품질은 3일 그림자 비교 뒤 전환.
- 키 나눔: A 키 180달러 → B 키 180달러 → 예비 40달러(급한 몫). 장부 `core/ops/ask/`, 경보 하루 15·달 350달러.
- 단계: ① 공용 통로 `core/tools/claude_api.py`(등급·키 나눔·Batches·캐싱·장부) ② 기존 API 호출 옮기기 ③ 1차 이관(리포트·어닝콜 카드, 소화 hits, 가이던스 분류, 레이더 3줄 카드, 결정판 초안) ④ 2차(12/21 뒤 — 일요일 토큰 보고를 보고 세션 큰 몫부터) 
- 실행: B 실행기(①~③), A 실행기(확인·2차 고르기)

- **12/8 22:15 덧붙임 — 코드 먼저**: 이관할 때마다 그 일에서 규칙으로 되는 부분(숫자·표·형식·꼬리표 사전 대조·중복)은 서버 코드로 먼저 떼고, 뜻을 읽어야 하는 나머지만 API. 결과 표에 '코드로 뗀 몫·API로 간 몫'을 나눠 적는다.
- **12/8 22:10 석스님 "API는 지금부터 적극적으로 써"**: 공용 통로 완성(B). 지금 바로 할 이관(그림자 3일 동시) — ① 브리프 소화 예약(RUN-digest, A 04:50·18:50)의 정리층 묶음 읽기를 하위 일꾼 대신 `claude_api.py`(work, bucket report_card·digest_tag)로: **12/9 18:50 저녁 회차부터 그림자**(아침 창 04:20~08:45엔 손대지 않음), 12/12 아침 전환 판정 ② 리포트·어닝콜 카드 1차 ③ 실적 레이더 3줄·가이던스 방향 ④ 일요일 결정판 초안(12/13). 손: B 남은 몫 → 모자라면 Antigravity Claude(D, 일감 통로 `to: claude`) → 목 리셋 뒤 B. RUN-digest 고치기는 A 실행기 12/9 12:17 정기(아침 창 밖).
- **12/8 22:2x B 실행기**: ① 공용 통로 `core/tools/claude_api.py` 완료(가짜 서버 시험 — 키 나눔·크레딧 넘김·몫 소진 멈춤·급한 몫·경보 편지 확인) ② 레이더 qa_api(서버 키 길)·monthly·api_card를 통로로(api_card 시험 44/44), ask_usage에 장부·키별 표 ③ 레이더 카드·가이던스 방향·'남긴 것' 3줄은 이미 API(api_card)라 통로로 옮긴 것으로 끝 — 소화 hits·리포트 카드·결정판 초안은 비공개 seoks-ledger 코드라 B가 못 만듦 → A 실행기 몫(결과 `core/b/results/20261209/API-이관.md`). 남은 것: Picker(chart/tools/claude_api.py)는 다른 앱 코드라 그대로(A 몫으로 셈), 실호출 ping은 서버에서 한 번

## O-hq-외부연산총동원 [상태: 진행(2026-12-09 13:20 전략실 채팅 — 석스님 13:10 "이런거 빠르게 처리해.. 계정b랑 나눠서": 계획 주문 — 표의 줄마다 시작일대로, 12/20 목표 점검)] 이미 낸 구독(Antigravity 안 Claude·제미나이·GPT)을 끝까지 쓴다 — API 달러·A·B 세션보다 먼저 (12/9 05:14 석스님 "겨우 그 정도가 아니라 더 적극적으로 사용할 방법을 찾고, 활용해야 해.. 겨우 안티그래비티가 조금 작은 gpt 토큰양 정도를 계획하고 있다면 문제야")
- 지금(12/9 03:17): 제미나이 주간 92% 남음 · GPT(Codex) 12/7 84% 남음, 12/21 종료 → 거의 놀고 있음. **Antigravity는 제미나이 4 계열만 쓴다 — 안의 Claude 몫(99%)은 쓰지 않음, 클로드는 우리 API로(12/9 05:20 석스님 '거기서만 얻을 수 있는 걸 써야지').**
- 목표(12/20): GPT 70%↑, 제미나이(Antigravity) 60%↑ — 일요일 주간 사용량 보고(`usage-weekly`)가 셋을 함께 보여 줌. 미달이면 아래 표의 다음 줄을 당긴다.
| # | 옮길 일(지금 누가) | 받을 곳 | 왜 | 시작 |
|---|---|---|---|---|
| 1 | 브리프 소화 분류(A 예약 하위 일꾼 Haiku 3개, 회당 약 63만 토큰, 하루 2번) | **제미나이 4(Antigravity) — 긴 자료 한꺼번에 읽기가 주특기**, 서버 사전 처리 04:20·18:20에 정리층 덩이를 카드 초안으로, 예약은 판단만. 막히면 API(클로드 work) | A 세션에서 가장 큰 덩이 | agy 모델 고르기 붙은 뒤 그림자 3일(아침 창 밖에서 고침) |
| 2 | 리포트·어닝콜 1차 카드(API work 예정) | 제미나이 4(agy) 먼저, 막히면 API | API 달러 대신 구독 | **12/9 시작**(B 앞당김 — 어닝콜: `core/radar/api_card.py` extract() 제미나이 먼저·12/9~12/11 그림자. 리포트 카드는 이미 7편 제미나이 `core/reports/card.py`) |
| 3 | 실적 레이더: 어닝콜 전문·10-K 긴 원문에서 뽑기 = 제미나이 4 / '남긴 것' 3줄·질의응답 한글 풀이 = 클로드 API(judge) | 읽기는 제미나이 주특기, 한국어 최종 글은 클로드 주특기 | **12/9 시작**(B 앞당김 — 추출 배치표 long_doc_extract 자리 제미나이, left·bneck 판정은 API judge 그대로) |
| 4 | 두 번째 시각(코드·글 검토 — 지금 제미나이만) | GPT·제미나이 번갈아(12/20까지), 그 뒤 제미나이·Antigravity Opus | GPT 남은 양 소진 + 다른 계열 시각 | B 리셋 뒤 `second_opinion.py --to auto` |
| 5 | 석코노미 반대 진영 3석·논지 가린 반론·맞수 판단 | GPT(12/20까지) → 제미나이 | 다른 계열 | 12/12 1호부터 |
| 6 | 협의체 기본 자리 | Fable·Opus + GPT 1~3(12/20까지)·제미나이 1~3(Neon·Hydrogen 등 서로 다른 모델로) | 다른 계열 시각 | 다음 협의체부터 |
| 7 | Paper 조사원·레딧·숫자 교차 확인 | GPT·제미나이 둘 다(이미) — 12/20까지 GPT 몫을 늘림(조사 주제 2배) | GPT 소진 | **12/10 04:40 첫 회**(12/9 B — news-data `research_gpt.py --pass2` 다른 각도 두 번째 조사, nd-research-gpt 레딧 다음) |
| 8 | TOP100 51~100 한 줄·13F 해설·단골집 해설 등 가벼운 글(API·세션) | 제미나이 | 구독 | 각 앱 다음 갱신 |
| 9 | 판단 장부 반대 근거 찾기·주간 깊은 조사(세션 웹 검색) | 제미나이(웹)·GPT(웹, 12/20까지) | 세션 웹 검색 대신 | 금 주간 |
| 10 | 공지·지침 변경 점검, 문서 정리, 테스트 코드 초안 | 클로드 API(work) — Antigravity Claude 쓰지 않음 | 잡일을 세션 밖으로 | **12/9 21:30 첫 회**(B — 서버 doc-watch `core/tools/doc_watch.py`, 결과 core/ops/doc_watch/) |
- 원칙: 코드로 되는 건 여전히 코드가 먼저(12/8 22:15). 품질은 옮길 때마다 그림자 비교·채택 기록(`_eval.jsonl`). 받을 곳이 한도에 막히면 API로 넘김(예산판).
- 실행: B 실행기(D줄 통로 — 급함: 즉시, 그 뒤 4·1 코드), A 실행기(2·3·5·7·8 지시문·주문 고침, 12/13 중간 점검), 전략실(협의체 구성).

## O-hq-월요판 석스 브리프 월~토 발행  [상태: 취소(2026-12-09 05:58 석스님 "아니다..그냥 5일로 하자..이건 미국 시장이 열리는게 늘어나면 그때 적용하자") — 05:49 결정으로 넣었던 today.py·서버 작업·예약 ①②③·문서 변경을 모두 되돌림(화~토 그대로). 다시 꺼낼 때: 미국 거래일·시간이 늘어나면(주말·야간 정규 거래 등) 이 주문을 새로 열고 되돌린 커밋 4f121b2를 본으로 쓴다]

## O-hq-레이더첫화면 실적 레이더 첫 화면 달력 두 개 + 어닝콜이 들어오면 화면·TOP100·브리프가 저절로  [상태: 완료(2026-12-11 21:0x 전략실 채팅 — 코드·공개 화면 직접, 서버 radar-rebuild once 21:25 · fh-earnings once 21:10)] (12/11 20:33 석스님 "실적 레이더에서 최근에 업데이트 된 것들을 보여주는 달력이 맨 첫 화면에 … 그 달력에서 그거 클릭하면 바로 넘어가게 … 실적 발표 달력을 월별로 2달정도 … 분석 끝났다는 마크나 도장", 20:33 "어닝콜 들어오면 뒤의 내용들 자연스럽게 다 업데이트", 20:35 "이게 가장 첫 화면에 … 실적 발표하면 top100도 자연스럽게 … 일간지 쪽에도 정보 올리고 … 어닝콜 쪽은 좀 정리해서 잘 넘기면")
- 발견: 공개 화면 radar/index.html의 정식 빌드가 12/8 09:37 뒤로 없었다(매일 12:20 코드 카드만 덧씌움) → 12/9~12/11 만든 어닝콜 카드 143장(AVGO 12/9 등)이 화면·TOP100(radar_link)·브리프 '어닝콜 핵심'(radar/briefs.json) 어디에도 안 넘어감. 이번에 한 번 다시 그려 어닝콜 카드 회사 54 → 86곳.
- 한 것: ① 첫 화면 맨 위 '새로 들어온 분석' 달력(radar/updates.json, 안 읽은 것 파란 점·누르면 그 회사 어닝콜로) + '실적 발표 달력' 이번 달·다음 달(도장 완료·숫자·대기, 확정 일정·어림) — core/radar/v2/app.html ② 서버 radar-rebuild(core/radar/rebuild.py·events.py — radar-api-card·radar-watch 뒤 바로 + 11:05·23:55, 지키기 뒤 공개 화면·updates·handoff) ③ radar/handoff.json 어닝콜 묶음(인용 없음) — 브리프 RUN-front ⑪·CONTRACT earn ④ 판정 보강: 숫자 칸이 아직 없는 분기도 카드의 전망 올림·내림과 '말한 것 vs 한 것'으로(AVGO '섞임 · 신호 없음' → '좋아짐') + 숫자 칸은 code_cards.json의 더 새 분기를 먼저 ⑤ radar-api-card 새 콜 시작 12/15 → 12/9(COST·ORCL 바로) ⑥ fh-earnings가 다음 달 말까지 일정(core/data/earnings_cal_ahead.json).
- TOP100: 숫자·레이더 칸은 top100-fund가 radar/index.html watch로 바로 따라옴. 보고서 글(narr) 자동 고쳐 쓰기(light-update)는 O-top100-자동갱신 ④대로 12/17 MU 시험 뒤 켬 — 그 전에는 '실적 레이더 · TOP100 보고서 갱신' 예약이 레이더 카드를 읽고 고침.
- 12/11 20:52 덧붙임(석스님 "어닝콜들에서 유의미한 것들 … 진짜인지 거짓인지는 이 기업의 실적으로 확인 … 실적 시즌에는 석코노미에서 매주 … 실적 레이더, 어닝콜 분석이 top100의 근간 … 이 기본 분석이 잘못되면 모래 위에 쌓은 성"): 석코노미 '어닝콜 검증대'(`depth.calls` — 콜에서 한 말 → 누구의 어떤 숫자로 확인하나 → 확인됨·반박됨·아직, 지난 주장은 매주 다시 채점) 1호(12/12)부터. 재료 `radar/crosscheck.json`(core/radar/crosscheck.py, 체인 위·아래·같은 마디·10-K 거래선 + 다음 발표일, radar-rebuild가 함께 씀). 석코노미가 레이더 숫자·판정의 어긋남을 보면 hq '레이더-의심' 편지 → 전략실이 그날 고침(기본 분석 바로잡는 고리).
- 12/11 20:58 덧붙임(석스님 "반도체쪽은 … 수출입 데이터랑 대만쪽 수치들도 있으니까 크로스체크"): `crosscheck.py`가 공동 풀에서 대만 월매출(22사, 전년 같은 달·전달 대비)·관세청 반도체·메모리 수출(금액·물량·kg당 값, 나라별)·10일 단위 잠정치·서버 메모리 현물(방향만)을 마디별로 붙임 — AI 인프라 회사마다 자기 마디·바로 위·아래 마디 숫자(`data.own/up/down`). 석코노미 RUN-weekly 3-1절에 맞대 보는 법(말과 숫자가 같은 쪽인가, 엇갈리면 이유 한 줄).
- 12/11 21:05 덧붙임(석스님 "반도체 스팟가격 같은거도 의미 있고 뭔가에 선행하면 것도 잘 수집해두고..이런건 gemini 시키면 잘할듯", 21:06 "gemini 못하면 그록쪽에도 물어봐"): 제미나이 일감 `core/agents/tasks/req/20261211-scout-semi-gem.json`(메모리 계약가·현물의 과거 1~3년 무료 원천 — ECOS 수출물가·BLS PPI·보도자료 표, HBM·웨이퍼·ABF 기판·CoWoS 가격·리드타임, SEAJ·SEMI 장비, GPU 대여 지수, 앞서는 대상·시차·근거) → `indicator_scout.py collect`(주제 탐사 `scout-<주제>-<gem|gpt|grok>`도 받게 고침) → B 빠른 트랙 시험 → 통과분 풀 등록·crosscheck semi. 제미나이가 못 하면(err·빈 결과) 같은 질문을 그록에 — 그록은 아직 연결 길이 없어 전략실 채팅이 석스님 크롬(grok.com)으로 묻고 결과를 `out/20261211-scout-semi-grok.grok.json`으로 둔다— 12/11 21:08 석스님 "xai api키는 너무 비싼듯": **xAI API는 쓰지 않는다**(서버 길 없음). 그록은 제미나이가 못 할 때만 채팅이 크롬 grok.com으로.


## O-hq-GPT유지 [상태: 완료(2026-12-12 21:31 B 실행기 — 3ⓐ~ⓓ 끝, 커밋 de3f96e·2d3a44c. 서버 작업표에 usage-weekly가 없어 ⓒ는 compute.py status GPT 줄로)] GPT(Codex)를 계속 쓰는 쪽으로 로직 정비 (12/12 17:08 석스님 "그럼 일단 gpt는 유지할께.. 앞으로도 gpt 활용해..이거 계속 활용하는 식으로 로직 정비해")
- 실행: **B 실행기**(12/12 21:03 석스님 "너 연산량 5% 남아서 작업 볼륨 크면 다 넘겨..b 한테" — 일감 core/b/inbox/20261212-2105-전략실-주문5건-넘김.md, A 실행기는 손대지 않음)
- 까닭(12/12 전략실 집계): 일감 통로 GPT 66건·실패 0, 제미나이 agy 174건·실패 27(머리 없는 실행 권한 거부 12, 주간 한도 바닥 → 채팅 넘김 다수). 코드 검토 채택률은 비슷(GPT 35%·제미나이 41% 전부 받음). agy는 머리 없는 실행에서 웹 검색이 막혀 웹 조사를 못 함.
- 1) 끝(채팅): 코드의 GPT 종료일 → 2099-12-31(run.py GPT_END, routing.py·second_opinion.py·role_trial.py·peer_models_watch.py GPT_LAST). routing.json until_gpt 모두 뺌, web_research alt → claude_api:work, 협의체 alt 'gpt x2 + gemini x2'. GPT_END.md 맨 위 '취소'. COMPUTE_NOTICE·WIKI·hq.md의 'GPT 12/20까지' 줄 고침.
- 2) 끝(채팅): run.py — agy 제미나이 주간 12% 아래일 때, 깊은 조사(kind research)·유튜브가 아닌 일감은 채팅 통로 대신 GPT로 먼저(route 칸에 표시). GPT도 안 되면 지금처럼 채팅.
- 3) A 실행기: ⓐ `core/runner/jobs.json` note·지시문의 'GPT 12/21 종료'·'to gemini만(GPT 종료)' 문구를 찾아 GPT도 쓰게 되돌림 — 특히 seokonomy-agents(sk_agents.py: 놓친 것·반대 논지 일감을 gemini 하나 → gpt·gemini 둘, 서로 다른 시각), peer-ideas·peer-model-watch note. ⓑ routing-review의 12/21 once(GPT 자리 넘김)는 GPT_LAST가 바뀌어 할 일이 없으니 once 칸을 지움. ⓒ 'GPT 주간 70%↑' 목표가 매주 사용량 보고(usage-weekly)에 계속 보이게. ⓓ 위키 '두 번째 시각' 줄과 주특기 지도의 GPT 칸이 맞는지 한 번 더 봄. 테스트가 있는 파일은 돌려 보고 끝나면 replylog 한 줄.

## O-hq-agy웹권한 [상태: 진행(2026-12-12 21:31 B 실행기 — 서버 agy-webperm 12/12 22:40 once → 통과면 시험 20261212-mt-web·채점 뒤 배치표 자동, 결과 core/ops/probe_agy_web.json)] Antigravity CLI가 머리 없는 실행에서 웹 검색만 쓰게 허용 목록 시험 (12/12 17:08 석스님 "대안1번 진행해봐")
- 실행: **B 실행기**(12/12 21:03 석스님 "너 연산량 5% 남아서 작업 볼륨 크면 다 넘겨..b 한테" — 일감 core/b/inbox/20261212-2105-전략실-주문5건-넘김.md, A 실행기는 손대지 않음)
- 문제: `agy -p`를 사람 없이 돌리면 도구 권한 요청이 자동 거부돼 일감이 실패한다(오류 문구 'permission that headless mode cannot prompt for', run.py DENIED). 12/9 모델 시험에서 제미나이 5개 모델 모두 '웹 조사' 과목 실패. Gemini API를 안 쓰기로 해서(12/10) 지금 제미나이 웹 조사 길은 느린 채팅 통로뿐.
- 할 일: ① 서버에서 `agy --help`·설정 파일 위치를 확인하고, 오류 문구가 가리키는 `permissions.allow`에 **웹 검색·웹 읽기 도구만** 넣는다(서버 사용자 seoks-agent의 agy 설정 — 저장소에는 설정 예시만, 비밀값 없음). `--dangerously-skip-permissions`·셸·파일 쓰기 허용은 넣지 않는다. ② `core/agents/tasks/model_trial.py`의 웹 조사 과목만 다시(새 시험 id, 모델 5개) → 표 갱신. ③ 통과(점수 4 이상·실패 0)면 routing.json web_research alt를 gemini:<1등 모델>로 바꾸고 run.py 공통 규칙 문구('터미널 명령 금지')에 '웹 검색은 써도 됨'을 더함. 실패면 web_research는 GPT 주·클로드 API 보조로 두고 결과만 회신.
- 마감: 12/14(월) 저녁. 발행 창(화~토 04:20~08:45) 피함. 결과는 replylog 한 줄 + 통과/실패 회신 1장(전략실 판단 필요 시).

## O-hq-뮤즈통로 [상태: 진행(2026-12-12 21:31 B 실행기 — ②~⑥ 끝, agent-post-sync가 저장소 있으면 ①도 만듦. 없으면 state.json post=missing·hq 편지 → 석스님 손: 저장소 만들기·서버 토큰 범위)] 뮤즈(Meta Muse)에게 직접 일감 — 비공개 우편함 저장소 + 서버 sync (12/12 19:01 석스님 "b로 가자..뮤즈는 지메일, 드라이브 연결되어 있고 깃허브도 30분 안으로 연결할꺼야")
- 실행: **B 실행기**(12/12 21:03 석스님 "너 연산량 5% 남아서 작업 볼륨 크면 다 넘겨..b 한테" — 일감 core/b/inbox/20261212-2105-전략실-주문5건-넘김.md, A 실행기는 손대지 않음)
- 설계: `core/agents/muse/README.md`, 붙여 넣는 글 `PROMPT.md`, 배치표 `core/agents/EXTERNAL.md`.
- 할 일: ① 비공개 저장소 `hangseokemail-spec/agent-post`(석스님이 만들고 뮤즈에는 이 저장소만 연결)에 `muse/req/`·`muse/out/`·README 한 장. ② 서버 jobs.json `agent-post-sync`(2분마다, 할 일 없으면 skip_if): 허브 `core/agents/muse/req/*.md` → agent-post `muse/req/`, agent-post `muse/out/*.md` → 허브 `core/agents/muse/out/` + `core/signal/hq/inbox/<시각>-muse-결과.md`(번호·한 줄). 30시간 결과 없으면 `-muse-막힘`. 저장소 토큰은 서버 .env(비밀값 저장소에 안 씀). ③ 깨움 메일: 지메일 연결이 있는 세션이 req 푸시 뒤 `[뮤즈깨움] <id>` 본인 주소로 한 통(제미나이 깨움과 같은 규칙, GMAIL_RULES.md에 한 줄). ④ run.py: `to: "muse"` 줄(파일만 쓰고 끝 — 결과는 sync가 out으로), agy 한도 아낌 때 `kind: research`이고 유튜브가 아닌 일감은 제미나이 채팅 대신 뮤즈로(1주 시험, route 표시). ⑤ `core/agents/agent_eval.jsonl` 칸(at·id·who·minutes·verdict·note). ⑥ 첫 시험 일감 하나(예: 12/15 주 경제지표 발표 일정 표, 공식 출처만)로 깨움→결과 분 실측 → replylog 한 줄.
- 막히면: agent-post가 아직 없으면 ①은 건너뛰고 ②~⑤만 해 두고(경로만), 회신에 '석스님 손 필요: 저장소 만들기'.

## O-hq-리포트3주 [상태: 완료] 반영완료는 남기고, 받고 3주 안 읽은 리포트만 지우기 (12/12 19:04 석스님 "시간 지난 리포트 버리라고 한거 보류..일단 놔둬야 링크를 달아서 보겠네.. 반영된건 그냥 놔두고.. 받았는데 3주 지난거는 다 지워줘.. 3주 동안 안봤으면 앞으로도 못봐.. 리포트는 계속 새로 나오니까")
- 실행: 전략실 채팅(바로) — 11:39 '반영완료 1달 뒤 지우기'(report-prune 첫 실행 전, 지운 것 없음)를 바꿈.
- 한 것: `core/reports/drive.py prune` — 반영완료·브리프 선정 리포트는 손대지 않고, 리포트함 바로 아래·탈락 폴더에서 받은 지 21일 지난 파일만 휴지통(해설·대기열·선정 대기 건너뜀). `daily10.py` 9판 — 대기열 기한 60·30일 → 받은 날부터 21일, 받는 문 발행 21일(고정 원천 63일). 서버 `report-prune` --days 21, 오늘 19:40 한 번 + 매일 03:25. `core/reports/README.md` 9판 머리.
- 확인: 서버 회차 뒤 원장 `reports/drive/pruned.jsonl` 줄 수, 리포트함 바로 아래·탈락에 21일 넘은 파일 0.

## O-hq-해외리포트사냥 [상태: 완료] GPT가 해외 유명 기관 최근 1개월 공개 리포트를 찾아 리포트 길로 (12/12 19:31 석스님 "gpt한테 블랙록 등 해외 유명 기관이 최근 1개월 이내 발행한 리포트들 있다면 다운 받아서 리포트함에 채워넣으라고 얘기해 놔.. 맘껏 써먹어야지")
- 한 것(전략실 채팅 19:33): `core/reports/gpt_hunt.py`(ask·fetch), 첫 GPT 일감 `core/agents/tasks/req/20261212-gpt-해외리포트.json`(블랙록·뱅가드·JP모건·골드만·모건스탠리·핌코 등 26곳, 로그인 없이 받히는 PDF 주소 최대 40건).
- 받는 길: GPT 결과 → 서버가 PDF 확인(5쪽↑·발행 30일 안·중복 없음) → 드라이브 `AI/원장 보관/리포트/글로벌/<YYYY>/<MM>/` → report-global이 훑어 daily10 후보·종목 노트로, 원문은 리포트함 `반영완료/글로벌`(지우지 않음).
- 서버 작업 등록(19:36, 석스님 19:35 승인 "이런건 알아서 고쳐"): report-gpt-ask(매주 토 20:20)·report-gpt-fetch(매시 35분 + out 감시) · report-global after report-gpt-fetch:changed.

## O-hq-그림길 [상태: 취소(12/25 석스님 "힉스필드는 1년 계정 구독했으니까 이제 크레딧 있는 만큼 쓰면 됨")] 힉스필드는 1/3까지 마음껏, 1/4부터 GPT·제미나이 (12/12 19:31 석스님)
- 규칙: `core/WIKI.md`·`core/assets/README.md`·`COVER_STUDIO.md` 머리 줄. 할 일(12/27까지 전략실): 표지 그림실·캐릭터 시트 스킬·각 앱 그림 요청 길을 GPT·제미나이 이미지로 옮길 설계와 시험 한 장씩.

## O-hq-그록활용 [상태: 완료(2026-12-12 21:31 B 실행기 — ①~⑤, 커밋 2d3a44c. 그록 예약 ①②를 석스님이 붙여야 재료가 옴)] 그록 X 수집·경보·조사 일감을 받아 쓰는 길 (12/12 20:57 석스님 "이런거 위주로 잘 시켜.. 조사쪽은 굉장히 강할 수 있으니 적극 활용하자")
- 실행: **B 실행기**(12/12 21:03 석스님 "너 연산량 5% 남아서 작업 볼륨 크면 다 넘겨..b 한테" — 일감 core/b/inbox/20261212-2105-전략실-주문5건-넘김.md, A 실행기는 손대지 않음)
- 설계: `core/agents/grokchat/ROLES.md`(그록에 붙여 넣는 글 셋 — 석스님이 붙임), 배치표 `core/agents/EXTERNAL.md`.
- 할 일: ① 브리프 소화(RUN 재료 표)에 '그록 X 수집' — 드라이브 `AI/Seoks App/에이전트 일감`의 `[그록X] <날짜>`(없으면 지메일 같은 제목)를 읽어 핫이슈 '시장 반응' 근거 후보로. 쓰기 전 게시물 주소 무작위 2개를 열어 계정·내용이 맞는지 확인, 틀리면 그날 그록 재료는 쓰지 않고 agent_eval에 기록. 숫자는 풀·원출처만. 출근 대화 재료(seoks-ledger `wiki/대화재료/<날짜>.md`)에도 '어젯밤 X 반응' 3줄. ② 석코노미 주간: 그 주 `[그록X]` 묶음에서 '업계가 가장 많이 말한 것·우리가 놓친 것' 후보. ③ indicator-scout(화·금 18:10) 일감에 그록 자리 추가 — 드라이브 `[그록일감]` + 지메일 `[그록깨움]`(지메일 연결 세션 몫), 결과 `[그록결과]` 수거는 기존 collect가 드라이브에서. ④ 지시함 `[그록경보]` 문서를 수신기가 받으면: 시장 심리 알림 규칙(환희=비중 조금 줄일 때, 공포=팔지 말 때)으로 전략실 판단 → 텔레그램 한 줄(석스님 12/2 '지체 없이'), 근거 주소 2개 확인 뒤. 하루 3번 넘으면 무시하고 기록. ⑤ agent_eval.jsonl(who: grok) — 제때·주소 확인·쓰임.
- 마감: 12/15(월) 저녁(브리프 12/16판부터). 주중 변경 예외 — 석스님이 직접 시킨 일.

## O-hq-그록CLI [상태: 진행(2026-12-12 21:31 B 실행기 — 설치 12/12 21:45·로그인 12/13 07:10 once 준비 끝, 커밋 89399be·d1d026c. 로그인 뒤 routing x_research·협의체 자리는 남음)] 서버에 Grok Build CLI(구독 로그인) 깔고 일감 통로에 그록 줄 (12/12 20:58 석스님 "너는 그록봇이랑 cli 연결 가능해?")
- 실행: **B 실행기**(12/12 21:03 석스님 "너 연산량 5% 남아서 작업 볼륨 크면 다 넘겨..b 한테" — 일감 core/b/inbox/20261212-2105-전략실-주문5건-넘김.md, A 실행기는 손대지 않음)
- 근거: xAI 공식 CLI 「Grok Build」 — SuperGrok·X Premium+ 구독으로 터미널에서 씀(API 키 아님), `grok -p "<일>"` 한 번 실행, 원격 서버용 기기 코드 로그인 있음. 설치 `curl -fsSL https://x.ai/cli/install.sh | bash` 또는 `npm i -g @xai-official/grok`. xAI API(유료 키)는 계속 쓰지 않는다(12/11 석스님).
- 할 일: ① 서버 seoks-agent 사용자에 설치(codex·agy와 같은 자리), `grok --help`·로그인 방법을 `core/ops/probe_grok.json`에 남김. ② 로그인은 석스님 손 — 기기 코드 방식이면 주소·코드를 **텔레그램 한 줄**로 석스님께(막혔을 때 규칙), 석스님이 휴대폰으로 승인. 토큰은 서버에만(저장소에 안 씀). ③ 시험 셋(각 1회): ㉮ 코드 검토 diff 하나 ㉯ "지난 24시간 X에서 HBM 가격 관련 업계 반응 3개, 게시물 주소 필수"(머리 없는 실행에서 X·웹 검색이 되는지 — agy처럼 도구 권한이 자동 거부되는지 확인) ㉰ 한국어 요약 하나. 결과·초·실패 까닭을 `core/agents/tasks/MODELS.md`에 그록 절로. ④ 되면 run.py에 `to: "grok"` 줄(Codex와 같은 꼴, `grok -p`, 읽기 전용·도구 최소), routing.json에 x_research(X 실시간 반응) job 새로 만들어 primary grok·alt gemchat, 협의체 자리 후보에 grok 추가(반론). 사용량은 Grok Build와 같은 주간 한도 — `core/agents/usage.json`에 그록 칸, 15% 남으면 알림 규칙 그대로. ⑤ 안 되면(구독 등급이 안 맞음·X 검색 불가 등) 까닭과 대안(그록 예약 작업 + 드라이브 일감 길 유지)을 회신.
- 마감: 12/14(월). 발행 창 피함.

## O-hq-글로벌한주 [상태: 완료] 글로벌 리서치 하루 1장 주기·반영완료·주말 못 실은 것·주 끝 버림 (12/13 06:24 석스님 "글로벌 리포트는 매일 1장씩 내는 걸로 하자.. 월욜 오후부터 매일 업로드되면 그걸로 화욜날 발행 … 토요일, 일요일은 … 주중에 미처 실리지 못한 보고서들 중 중요한거 정리해서 보여주면 되고..그 주 리포트는 그 주에 소화 못한건 그냥 버리면 됨.. 소화된건 반영완료 폴더 만들어서 놓고.. 그리고 다시 다운 받아놓으면 그걸 그 담날 아침에 내보내는 걸로 하자")
- 예약 「하루 1장 글로벌 리서치」(trig_01PCsHVr48T51gWWTntb11Dv) 지시문: 새로 받은 것이 있으면 다음 날 아침(요일 무관), 없고 일·월이면 '주중에 못 실은 리포트'(일 가장 중요한 것 → 월 나머지), 화~토 없으면 쉼. 쓴 리포트는 빠짐없이 번호 링크(소화 기준).
- 서버: `core/research/files.py` — research-file(장이 바뀌면·매일 07:05: 링크된 원문 → 글로벌/반영완료/<YYYY-MM>), research-sweep(월 07:15: 반영완료 밖 지난주 받은 PDF → 휴지통), research-restore(12/13 06:50 한 번: 12/12 밤 리포트함 반영완료/글로벌로 옮겨진 148편을 글로벌 원래 자리로). report-global은 `--no-move`(훑기만). report-gpt-ask는 월 12:20(새 주 흐름에 들게).
- 옛 duet 채널 예약 trig_01HykgFbFVawzsrWR7etW4t3(05:47, 옛 아티팩트에 같은 장) 끔 — 12/13 06:30 석스님 "꺼".

## O-hq-Finviz전면 [상태: 진행(2026-12-14 08:55 B 실행기 — 주문 넣고 API 일감 core/b/inbox/20261214-0855-Finviz전면-1묶음.md 올림. 지시서 seoks-ledger dispatch/hq/done/20261211-2209-hq-채팅-Finviz-전면-활용-주문-(O-hq-Finviz전면).md — 12/11부터 정기 실행기가 줍지 못해 남아 있던 것)] Finviz 전면 활용 1묶음 (12/11 22:07 석스님 "핀비즈 적극 활용해.. 찾으면 정말 좋은 정보가 많거든..")
- 계획 원본: 프로젝트 문서 claude/Finviz-전면활용-1판-2026-12-11.md
- 1순위(서버 코드, 토큰 0): (가) seoks-ledger `tools/finviz_snap.py` 확장 — 4화면(111·121·161·171)에 소유·성과 화면과 사용자 열(목표주가·애널리스트 추천·EPS/매출 서프라이즈·분기 성장·다음 분기 EPS)을 종목 기준으로 합침, 열은 머리줄 이름으로 확인, 4,000줄 아래면 전날 값 유지, 호출 간격 1초↑(429면 5초 뒤 한 번 더) (나) 새 작업 finviz-signals(화~토 07:50): 신호 필터별 명단·개수(52주 신고가·신저가, 애널리스트 상·하향, 거래량 급증, 실적 전후, 차트 패턴) — 원값은 비공개 장부, 허브 core/data엔 개수·순위·티커 명단만.
- 그림자 3거래일(원래 12/15까지 → 가동일부터 3거래일로 밀림) 뒤 확인: TOP100 fund_auto missing에서 tgt 사라짐, 서프라이즈 Finviz↔야후 일치율, 순 신고가 Finviz↔한투(100개 상한) 대조.
- 다음 묶음(따로 주문): 12/16~ 그룹·달력(core/events.json), 12/22~ 펀드·매니저·뉴스 그림자, 1/12 원천 평가.
- 지킬 것: 서버가 한 번 받아 풀에, 앱은 Finviz 직접 호출 안 함. 원값은 비공개만, 키 값 어디에도 안 씀.

## O-hq-자산관리사실시간 자산관리사 추천 수익률·시세·행동 요령을 지금 값으로, 데이터 풀 자동 연동, 단계마다 말 바뀜, 텔레그램은 선에 닿을 때만 (12/15 06:27 석스님 "자산관리사 추천 수익률, 시세, 행동요령 모두 시세 빠르게 반영하는 걸로 교체.. 우리 데이터풀에 데이터 들어오면 자동연동되게 바꾸고..그게 바뀌면 미리 걸어둔 기준에 따라 행동요령 말이 달라지게 해주고..행동요령 텔레그램 알림은 미리 주지 말고 기준선에 오면 연락하자.. 이제 좀 확실하게 손봐")  [상태: 완료(2026-12-15 전략실 채팅 — 서버·화면 넣음, 첫 장중 확인은 12/15 23:30 미국장·12/16 09:00 국내장)]
- 실행: 전략실 채팅(직접). 되돌리지 말 것: 가까워짐 알림 없음(핀 P-20261215-17).
- 서버: `core/wealth/trigger_watch.py` — 미국·국내 장중 1분(skip_if `fresh` — 풀 quote.json·토스 at이 그대로면 건너뜀, 국내 장중은 늘, 15분마다 한 번은), 국내 6자리 대상을 .KS 풀 기호로(전엔 국내 트리거가 시세를 못 찾아 영영 안 울렸음), 단계 stage(far·near·hit·past·back·watch)와 말 say_now(판단 쪽 `say`·`past_pct`가 있으면 그것), 가까워짐 알림 줄·편지 없앰, 발동 tg에 사자/줄이자·지금 값·할 일·안 하면·근거·계좌 비중, 시세 칸만 바뀐 회차는 장부를 안 씀(15분에 한 번), 비공개 `wealth/live_syms.json`. `push.py` 발동 텔레그램 본문. `perf.py` 비교 항목에 lw·lp(기준일 비중·종가). jobs: trigger-watch 1분·push after trigger-watch·book watch triggers.json·perf 06:45 더함. 풀 `consumers.json` wealth(live 5분), 토스 `stream.py` 구독 맨 앞.
- 화면: `wealth/live.js`(지금 값·단계·말·liveDoc) — 행동 요령 탭 거리·단계 알약·말을 1분마다 그 자리에서(펼친 칸 그대로), 추천 탭 비교·'추천 뒤' 숫자에 오늘 점, 계좌 탭 보유 시세. 시험 `core/wealth/test_live.mjs`(서버와 같은 말 대조)·test_alerts·test_perf.
- 판단 쪽 몫: 트리거마다 `say`{far, near, hit, past, back}를 걸어 둠(JUDGE.md 9절) — 없으면 코드 기본 말(준비 단계에 계좌·몇 %→몇 %).
- 확인(07:18 서버 첫 회차, 깨우기): 장부 triggers.json에 stage·say_now, live_syms.json 48종목, 국내 이동평균 트리거 2개가 처음으로 잼(전엔 measure 빈 칸). 추천 비교 27항목 모두 lw·lp(06:45 perf).
- 남은 것: 국내 신규 상장 ETF 하나의 '52주 고점 대비' 트리거 3개는 공동 시세 풀에 일봉이 없어 아직 '직접 확인'(watch) — 대안 ① 판단 쪽이 그 트리거를 가격 조건(price_below)으로 바꿈(바로 가능) ② 키움·data.go.kr ETF 일봉(/srv/seoks/data/krx_etf, 90일)을 풀에 붙여 상장 뒤 고점으로 잼 — 다음 판단 때 ①로.

## O-hq-편지묶음-1219 [상태: 진행(2026-12-19 12:51 A 실행기 — 1~5·9·10 끝, 6·8 일부, 7 서버 확인, 11·12 채팅 몫·판단 대기. 회신 2026-12-19-1251-hq-편지묶음-1219.md)] 전략실 편지 일괄 처리(12/19) 뒤 남은 코드 고침 묶음 — 편지는 모두 `core/signal/hq/inbox/done/`
- 실행: A 실행기(바로 — 12/19 전략실 채팅이 fire). 석스님 12/19 06:13 "지금 전략실로 온 편지들 다 처리해". 바꾸는 시점 한 줄: 고장 고치기 = 다음 판부터. 화~토 04:20~08:45 창은 지킨다(오늘 토요일 판이 끝난 뒤 시작).
- 이미 끝낸 것(채팅): 어닝콜 바로 반영 작업표 3건(b1302e9) · 뇌 로직 비상 09:00 해제 예약·새 핀 한 문장 규칙 · 이웃 블로그 pending 클라우드 구멍(176b994) · 상태판 runner-log 하루 세 번(0571253) · 명부 4곳 · 자산관리사 모아보기 B 일감 · 브리프 레이더 링크 v3(ab3e15a) · 디스크 50% 규칙(277fd21) · 선생님 편 9-1절 · 브리프 ③ 지시문 석코노미 카드 예외.
- 할 일(편지마다 지금도 남았는지 먼저 보고, 이미 고쳐졌으면 replylog 한 줄로 닫음):
  1. 브리프 서버 검사: brief-precheck에 seoks-ledger 체크아웃·`LEDGER_DIR`(20261209-0813), figure_check가 서버에서 풍향계 자료를 못 읽음(20261211-0817), 의장 사전 점검 서버 칸 두 곳 매번 실패(20261217-0825), 시세 풀 dxy·us2y·유가·금·구리가 하루 묵음(20261218-0825), 예측 기저율을 07:00에 미리 계산(20261210-0815 대안).
  2. 지수 감시 오탐: index_changes.json의 다우 '편출'·이미 적용된 미드캡 재탕(20261217-0815·0840·0740) — 제목만 보고 편입·편출을 정하지 않게.
  3. 풍향계 유동성 코멘트 '다음 회의 인상 확률' 착시 3번째·소화 카드 이름 날짜 하루 어긋남(20261216-0723) — check_comments.py 검사로.
  4. agent-tasks가 req 푸시를 늦게 줍는 문제(20261216-0812)·외부자리 일감통로 멈춤 감시(20261215-1453)·gemchat 30시간 무결과(20261211-1531).
  5. 풍향계 아침 예약 wait_job.py가 서버 keys-work를 못 알아봄(20261217-0635), 아침 수치 관문 늦음·numbind 잘못 묶음(20261211-0652), 서버 gemini-sheet-sync가 시트 새 줄을 늦게 잡음(20261210-0645).
  6. 레이더 기본 지표 점검 최신판(radar-rebuild 12/18 07:33·09:57)의 빈칸·Yahoo 차이 — 원천 고치기. 보도자료 단계 서버 카드기 실패 원인(earnings 20261218-1817 '같이 봐 주세요')·MU 회사 기준 총이익률 칸.
  7. 성적표 멈춤(감시 12/19 03:33·수신기 회신 03:45) — 서버 fusion-score 23:40 회차 로그 첫 오류.
  8. 데이터 흐름 끊김 최신판(flow 12/18 22:24)·자료 점검 최신판(core/data/audit/2026-12-16.md) 깃발 — 그날 고치기 규칙대로.
  9. 자산관리사 '잴 수 없는 트리거'(wealth-trigger-watch 12/18 6개)·이평선 묵은 종가(12/18 am) — 판단 쪽 몫이면 B 일감으로.
  10. API 사용량 경보 12/17 $6.93(기준 $5, '그 밖의 앱') — core/ops/ask 표로 어느 기능인지 찾고 예산판에 'gyeol-ai'(결 AI가 공용 키로 옮김, 하루 400번 상한) 칸.
  11. **뮤즈 지휘 메일 '안전 점검 보류' 3연속(12/18 18:26 album-design · 20:01 여행코스디자인 · 12/19 06:50 앨범큐레이터)** — 뮤즈 쪽 안전 점검이 메일 본문 지시를 막는다(피클·dot은 같은 모양 메일을 처리함). ① 지휘 결과 줍기(seoks-ledger command/tools/pickup.py)가 `[보고:muse] … 안전 점검 보류` 메일을 보면 그 일감을 30분 안에 제미나이(agy)→GPT 일감(core/agents/tasks/req/)으로 대신 보내고 board.json에 `대신:` 줄 ② 뮤즈 지휘 메일 본문에서 "너는 …이다" 역할 문장·명령조를 빼고 '할 일·마감·결과 모양' 세 칸만 남기는 틀(command/TEMPLATE.md 뮤즈 칸)로 다음 회차 시험 — 두 번 더 보류면 뮤즈는 디자인 검수 자리에서 빼고 결과는 석스님께 한 줄.
  12. **dot 무응답 = 가리키기 메일(12/19 석스님 "dot는 별로 움직임이 없는데?")** — 리포트 카드 일감(cards-*-1d, Vooy 배턴)과 여행코스디자인 지휘가 "드라이브 문서/장부 파일을 읽고 처리"만 적어 보내 dot이 한 번도 답하지 않음(본문에 할 일이 다 있는 지휘는 늘 답함). 리포트 카드 받기 예약·지휘 보내는 코드가 dot·muse·pickle에 보낼 때 카드일감 문서 내용(PDF 주소·칸·결과 자리)을 메일 본문에 그대로 넣게 고친다 — 규칙 원본 seoks-ledger command/README.md 맨 위(12/19). 예약 지시문 고치기는 전략실 채팅 몫이면 회신 '채팅 몫'으로.
- 끝: 항목마다 replylog 한 줄, 막힘·석스님 몫만 회신 파일.


## O-hq-인계-1219 전략실 남은 일 전부 인계 (12/19 18:15 석스님 "이제 일 다넘겨")  [상태: 완료(2026-12-19 21:29 A 실행기 — B 18:50이 본문 1·3·5·6·7 처리했고, A 몫 레이더빈곳만 남았던 것을 아래에서 끝냄)]
- 실행: A 실행기(21:17 정기 회차가 B가 못 닿는 몫을 줍는다) · 본문 `core/b/inbox/20261219-1815-전략실-인계-남은일전부.md` — 판단은 이미 정해 둠, 그대로.

### O-hq-레이더빈곳-1219 [상태: 완료(2026-12-19 21:29 A 실행기 — ② 풀이 구멍 고침·③ yf_fin(earnings 651c6189)+kr-fin 작업·④ 앤트로픽 설명서 분기표 병합·⑤ 서버는 정상, 화면이 옛 숫자 장부를 읽던 구멍 고침·⑥ 진행 답 / 남은 것: 판정 태그 규칙·ANT 총이익률 정의)] 실행: A 실행기
earnings 편지 12/19 20:22 후속: ② MUFG 풀이 누락 원인(calls_auto plan이 cards_api 카드만 봄) 점검·수정 ③ yf_fin에 005930.KS·2317.TW 추가 ④ 앤트로픽 11/10 분기 8-K 받기 ⑤ radar-numbers 서버 실행 결과 확인 ⑥ 12/17 원천 남은 것(TD 가속·verdict.label·애널리스트 오타·API JSON) 진행 답.


## O-hq-밤알림미룸 텔레그램 밤 10시~새벽 5시는 급한 것만 (12/1 14:49 석스님 — 지시서 20261201-1455 [5])  [상태: 완료(2026-12-22)]
- 실행: A 실행기
- 할 일: `core/notify/send.py`(notify-relay)에 밤 시간 미룸이 보이지 않는다(12/22 신호 수신기 확인). 이미 다른 곳(서버 seoks-notify 등)에서 하는지 먼저 보고, 없으면 22:00~05:00 KST에는 급한 것(막힘 중 정말 급한 것·행동 알림)만 보내고 나머지는 05:00 뒤에 보낸다. 급함을 가리는 표시를 정하고 `core/notify/README.md`에 한 줄. 시험 뒤 회신 한 줄.


## O-hq-실행기밀림-1223 서버 실행기 빈틈·pb-board 연속 실패 (12/23 신호 수신기 — B 결과 편지 20261223-0716)  [상태: 진행(2026-12-23 13:05 A 실행기 — 1 완료: pb-board 11:48 판 성공(db97689c1) · 2·3은 B 일감 a-takeover/20261223-1303 · 4는 etf 작업 세 개 정상 확인)]
- 실행: A 실행기
- 할 일:
  1. pb-board: 12/22 21:54~12/23 03:54 네 번 연속 실패(시간 초과 3번, 마지막 `tuple.index(x): x not in tuple`). 09:25 정시 결과를 먼저 보고, 또 실패하면 원인을 고친다(회신 `core/orders/replies/2026-12-22-2249-hq-서버-pb-board.md`도 같은 건).
  2. 정시 칸이 사라진 뒤에는 굶은 작업이 후보가 되지 않는 빈틈(`runner.py` starved()): B 제안은 starved()가 참이면 'starve'로 후보에 넣기. 12/20 cron_age_boost와 겹치는지 보고, 넣으면 시험(test_cron_age·test_tick_guard)과 두 번째 시각 검토 뒤에.
  3. api-exec가 아침 창(04:20~08:45)에 쉬어 '즉시' 자동 일감이 3시간 넘게 묵음: 발행 저장소를 안 건드리는 장부 쓰기 일감만 아침 창에도 줍게 할지 판단.
  4. etf-us-changes-kick 연속 실패는 금융 프로젝트가 12/22 23:05 편지(`core/signal/hq/inbox/20261222-2305-금융-실행기-감시멈춤.md`)로 다루는 중 — 겹쳐 고치지 않는다.
- 완료 기준: pb-board 성공 1회, 2·3은 넣었는지 안 넣었는지와 까닭 한 줄.
