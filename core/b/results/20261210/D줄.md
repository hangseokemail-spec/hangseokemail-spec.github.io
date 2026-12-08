# D줄(Antigravity 안 Claude) 일감 통로 열기 — B 실행기, 2026-12-09 05:10~05:35

석스님 12/9 "못한 거 지금 해.. 사용량 관리하지 말고 시킨 거 빠르게 다해"로 '할 때 12/10 07:10' 일감을 당겨 처리.

## 한 일
1. **`core/agents/tasks/run.py` — `to: "claude"`**
   - agy 인자는 서버 실측 그대로(`core/ops/agy_models.json` 12/8 16:58: `agy -p … --model claude-opus-5-5-low --output-format json` rc 0, 응답 `{"status":"SUCCESS","response":…}` · `probe_agy.json` 도움말에 `--model`).
   - 모델 고르기: req `model`(opus|sonnet|전체 이름) + `effort`(low|medium|high) → `claude-<opus|sonnet>-5-5-<effort>`, 기본 Opus high(`AGY_CLAUDE_MODEL`).
   - 읽기 전용 작업 폴더: req `files`(허브 기준 경로)만 임시 폴더에 복사 → 파일 0444·하위 폴더 0555, 60KB 안이면 본문도 프롬프트에 붙임, `.env`·비밀·seoks-ledger 경로는 뺌. 프롬프트가 90KB를 넘으면 `prompt.md`로(인자 한도 128KB). 비밀 이름(KEY·TOKEN·SECRET·PASS·HASH·CRED·AUTH·_ID) 환경 변수를 빼고 실행, 프롬프트 끝에 '고치지 말고·커밋하지 말고 답으로만' 규칙. 끝나면 폴더 삭제.
   - 결과 `out/<id>.claude.{json,md}` — 실행기는 out/만 올린다(D는 커밋 안 함, 적용은 A·B).
   - 안전장치: Claude 쪽이 실패하면 `out/_agy_help.txt`(agy --help·agy models, 토큰·키 줄 뺌)를 남기고 같은 일을 제미나이(CLI → API)로 — route `… · D줄 대신`, note에 까닭(효과 장부가 D로 잘못 세지 않게 route에 'claude'를 넣지 않음). `fallback: false`면 넘기지 않고 실패로 남김.
   - 덤: `rules: "work"`(웹 출처 규칙 없는 초안·정리·코드 검토 꼬리), `to` 목록(`["gemini","claude"]`), 모르는 `to` 값 알림, agy JSON `status`≠SUCCESS를 실패로, 인자 한도 넘침(OSError)을 실패로 잡음(제미나이 줄에도 이롭다). 기존 `run_gemini_cli` 호출(lens.py·card.py)은 인자 그대로 맞음.
2. **`core/tools/compute.py pick`** — 조사·초안·검수·코드검토(새 종류)는 순서표 첫 줄보다 남은 양이 15%p 넘게 많은 줄(A 제외)로 보냄. 조사 순서에 D(C 다음), 코드검토 = D→B→C→A. D를 고르면 통로 안내에 `to: "claude"` 쓰는 법. 지금 계기판: 초안·검수·코드검토·코드 → D, 조사 → C(92% vs D 99%, 차이 7%p).
3. **시험 일감** `core/agents/tasks/req/20261209-cl-run-review.json`(to claude, Opus high, rules work, md — 이번 run.py·compute.py D줄 부분 자체 검토, files 두 개). 05:2x 푸시 → 서버 agent-tasks 감시가 1~2분 안에 돈다. 결과 `core/agents/tasks/out/20261209-cl-run-review.claude.md`.
4. 문서: `core/agents/tasks/README.md` 7절(D줄 쓰는 법·모델 고르기·커밋 안 함·안 될 때), `core/agents/COMPUTE_NOTICE.md` D줄 '열림', B줄 'A 일감 우선 — 계정 한도에 실제 막힐 때만 멈춤'.

## 시험(이 세션 — agy가 없어 가짜 agy를 PATH 앞에)
| 경우 | 결과 |
|---|---|
| 정상 | route agy-claude, 모델 agy:claude-opus-5-5-high, 사본 파일 0444·폴더 0555, 규칙이 맨 끝, 비밀 환경 변수 0개 |
| 모델 모름(rc 1) | _agy_help.txt 남김 → 제미나이 `cli · D줄 대신`, note에 까닭 |
| 한도(status ERROR) | 같음 |
| 둘 다 안 됨 | err.json(다음 실행에서 한 번 더) |
| 큰 프롬프트(40만 바이트급) | prompt.md로 넘김 |
| fallback false | 실패로만 남김 |
| todo·main 끝까지 | `.claude.md`·`.claude.json`·_eval.jsonl(who claude, route agy-claude) |

## 서버 첫 시험
- (아래 줄은 결과가 오면 고친다)

## 남은 것·대안
- 실제 agy에서 `--disable-slash-commands`·읽기 전용 사본이 문제를 내면 첫 시험이 제미나이로 넘어가고 `out/_agy_help.txt`가 생긴다 → 다음 B가 그 도움말을 보고 인자를 고친다.
- 계기판의 B `floor_pct`(10)는 그대로 둠 — 공지판은 'A 일감 우선'으로 고쳤지만 compute.py는 여전히 B를 '바닥'으로 보여 준다. 전략실이 `usage.json` B `floor_pct`를 2~3으로 낮추면 둘이 맞는다(전략실 파일이라 손대지 않음).
- 두 번째 시각(제미나이 코드 검토) `req/20261209-gem-rv-D줄.json` 냄 — 기다리지 않음.
