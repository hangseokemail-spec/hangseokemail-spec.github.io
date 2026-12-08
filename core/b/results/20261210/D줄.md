# D줄(Antigravity 안 Claude) 일감 통로 열기 — B 실행기, 2026-12-09 05:10~05:33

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
3. **시험 일감** `core/agents/tasks/req/20261209-cl-run-review.json`(to claude, Opus high, rules work, md — 이번 run.py·compute.py D줄 부분 자체 검토, files 두 개). 05:16 푸시 → 서버가 05:21에 집어 돌림(아래 '서버 첫 시험').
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

## 서버 첫 시험(05:21~05:28)
- **Claude(agy --model claude-opus-5-5-high)는 모델 이름·인자 모두 받았지만 실패**: Claude가 터미널 명령을 쓰려 했고 머리 없는 실행이라 권한이 자동 거부됨(`out/_agy_help.txt` 첫 줄 — "permission that headless mode cannot prompt for, so it was auto-denied"). 즉 쓰기·명령 도구는 승인 없이 못 쓴다는 것도 실측으로 확인.
- **안전장치는 그대로 동작**: 도움말을 남기고 제미나이(agy CLI)로 넘겨 `out/20261209-cl-run-review.claude.md`(모델 agy, route `cli · D줄 대신`) — 검토 표 6줄 남짓이 옴.
- **고침(cc9921cd6)**: 규칙에 '터미널 명령 쓰지 말 것(파일은 읽기 도구로만)' + 권한 거부로 실패하면 '도구 없이 본문만 보고 답하라'로 한 번 더 시킨 뒤 제미나이로. 가짜 agy로 거부→재시도 성공·두 번 거부→제미나이 확인.
- 두 번째 Claude 시험(-2)은 **올리지 않음** — 석스님 12/9 05:20 결정(아래).

## 석스님 12/9 05:20 결정과 맞추기
- "안티그래비티는 제미나이류를 더 쓰도록 … 거기서 소넷을 쓸 거면 걍 api로 우리 소넷 쓰고" → 전략실이 공지판 D줄을 지우고 'Antigravity = 제미나이 4 계열만'으로 바꿈(0db957de5), 후속 B 일감 `20261209-0540-agy-제미나이모델-고르기`(D줄은 비상용, compute pick은 A·B·API가 모두 막혔을 때만 D, 제미나이 모델 고르기).
- 그래서 이 일감에서는: run.py D줄 코드는 **비상용 길로 남김**(검토 반영해 다듬음), README 7절 머리에 '비상용' 표시, compute.py는 내가 더한 조사→D 나눔을 뺌. 초안·검수·코드검토의 D 순서(전략실이 원래 넣어 둔 것)와 '비상용' 전환은 후속 일감 몫으로 남김(겹쳐 손대지 않음).

## 검토 반영(두 번째 시각 — 제미나이 `20261209-gem-rv-D줄` + D 시험이 제미나이로 넘어가 낸 검토, 둘이 거의 같은 지적)
- 받음: 사본 경로를 realpath 기준 저장소 안 경로로만(`..`·링크로 작업 폴더 밖 쓰기 막음)·차단 목록 소문자 비교·`files` 문자열 허용·크기 먼저 보고 읽기(2MB 넘으면 뺌) / agy JSON `error`·`is_error`도 실패로 / `AGY_CLAUDE_MODEL` 빈 값 / 도움말 저장은 한 번·15초·시간 초과 실패면 생략·비밀 환경 변수 빼고 / `to` 목록 중복 제거 / 인자 이름 겹침(extra→extra_args) / 격리 한계(OS 격리 아님)를 주석·README에 / compute 조사 나눔 뺌·동점이면 순서표 앞 줄.
- 일부: '폴백 때 사본이 지워져 60KB 넘는 파일을 제미나이가 못 읽음' — 큰 파일은 드묾, 그때는 제미나이가 본문 없이 답하거나 E2BIG(이제 잡힘) → API로. 비상용이라 더 키우지 않음.
- 버림: OS 샌드박스(bwrap) 감싸기 — 서버 실측에서 명령·쓰기 도구가 승인 없이 거부되므로 지금은 과함. agy 동시 실행 잠금 — 이미 GPT 대신 줄이 같은 방식으로 동시에 돌고 문제 없었음.

## 남은 것·대안
- D줄 Claude가 실제로 끝까지 답하는지는 아직 서버 실측 없음(권한 거부 고친 뒤 시험 안 함 — 05:20 결정). 비상 때 쓰기 전에 작은 일감 하나로 확인: `to: "claude"`, `model: "sonnet"`, `effort: "low"`, `files` 없이.
- 계기판의 B `floor_pct`(10)는 그대로 둠 — 공지판은 'A 일감 우선'으로 고쳤지만 compute.py는 여전히 B를 '바닥'으로 보여 준다. 전략실이 `usage.json` B `floor_pct`를 2~3으로 낮추면 둘이 맞는다(전략실 파일이라 손대지 않음).
- 두 번째 시각(제미나이 코드 검토) `req/20261209-gem-rv-D줄.json` 냄 — 기다리지 않음.
