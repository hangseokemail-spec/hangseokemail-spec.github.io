# 석코노미 — 계정·일정·서버 작업

이 문서는 누가 언제 무엇을 돌리는지만 적는다. **만드는 규칙은 모두 `core/seokonomy/SPEC.md`를 따른다**(탭·분량·문장·숫자·화면·검사 기준·로직 바꾸는 법). 그날 실행 순서와 명령은 `core/brief/RUN-weekly.md`.

## 1. 계정 분배 — 왜 이렇게 나누나

- **계정 A**는 월 20:00에 초기화된다 → 토·일이 A 한 주의 끝이다. 평일 브리프(화~토)와 전략실 판단이 A 몫이라 주말 큰 일을 A에 두면 매주 주말에 바닥난다. 그래서 A는 일요일 새벽 2차(고치기만)와 점검만 한다.
- **계정 B**는 목 07:00에 초기화된다 → 목~일이 B 한 주의 앞쪽이다. 토요일 1차 제작(고르기·쓰기·엮기)을 B가 맡는다.
- 서버 코드는 토큰 0. 바깥 자리(Dot·뮤즈·안티그래비티·제미나이)는 Claude 토큰을 쓰지 않는다.

## 2. 예약 (Claude)

| 예약 | 계정 | 언제(KST) | 하는 일 | 지시 |
|---|---|---|---|---|
| ② 깊이 주제 예비 후보 + 공부 초고 | B | 목 21:03(22:30 전 끝) | 깊이·겹쳐 읽기 후보 셋 → 드라이브 `AI/석코노미/week/<토>/depth-mid.md` · 공부 초고 → 허브 `core/seokonomy/week/<토>-study.json`(12/17~) | RUN-weekly 6절, `prompts/study.md` |
| ④ 석코노미 제작 1차 | B | 토 08:35(cron `CRON_TZ=Asia/Seoul 35 8 * * 6`) · `trig_01VtC2i42bNekMmHDbK7n97W`(12/19 교체 — 옛 `trig_019BinAfCeqEvHVqSNuN6MY5`는 꺼 둠) → 11:00 1차 푸시 | 편집장·깊이석·마무리 1차 | RUN-weekly 1~2절, 지시문 RUN-weekly 7절 |
| ⑥ 일요 2차 | A | 일 05:00~06:30 · `trig_018KTJx51h7bf5LKdXeCziQQ` | 마무리 2차(채점 합치기·반론·윤문 반영, 고치기만) | RUN-weekly 3절 |
| ⑤ 점검 | A | 일 06:31 | 통과본 지문 판만 점검, 늦은 수정 후보 | RUN-weekly 4절 |

1차 판은 혼자서도 나갈 수 있는 완성본이다 — ⑥이 실패하면 토 11:00 판이 그대로 나간다.

## 3. 서버 작업 (`core/runner/jobs.json`)

| 작업 | 언제(KST) | 하는 일 |
|---|---|---|
| `seokonomy-week` | 목 20:50(mid) · 금 18:35(pre) · 토 08:32·20:32(main) | week 묶음(비공개 원장 → 드라이브 `AI/석코노미/week/<토>/`) · 공개 숫자 표 `core/seokonomy/week/<토>-tables.json` |
| `seokonomy-pack` | 금 23:00 · 토 `seokonomy-pool` 뒤 한 번 더 | 재료 묶음 `core/seokonomy/week/<토>-pack.json`(+ 비공개 몫 seoks-ledger `seokonomy/pack/`) |
| `seokonomy-agents` | 토 06:50 | GPT·제미나이 참고 일감(놓친 것·반대 논지) → `core/agents/tasks/out/<토8>-gem-sk-*` |
| `seokonomy-pool` | 토 07:00 | `week_pool.py`·`next_scan.py` → `week/<토>-pool.json`·`next/<토>.json`·`next/log.jsonl` |
| `seokonomy-judge` | 토 11:05 묻기 · 15:30 읽기 | 안티그래비티 채점(`judge_v3.py ask`/`read`) → `core/seokonomy/check/judge-agy-<토>.json` |
| `seokonomy-lock` | 일 06:50(막히면 3분마다 07:25까지) | `lock.py --lock --weekly` → `weekly.py`(v3만 받음) → `gate_v3` |
| `seokonomy-release` | 일 06:57 → 공개 07:00 | `weekly.py release` → `core/seokonomy/issues/<토>.json`·`index.json` |
| `seokonomy-eval` | 일 07:05(공개 뒤) · 토 07:40 | `eval_v3.py` → `core/seokonomy/eval/` |
| `frames-patch-apply` | 일 07:10 | 면 장부 수정안 반영 — v3 제작은 수정안을 만들지 않아 할 일이 없다 |

배포는 `deploy-site`가 `seokonomy/**`·`core/seokonomy/issues/**` 푸시를 보면 바로 한다. 손으로 다시 돌릴 때는 `core/runner/kick/<작업>.txt`.

## 4. 바깥 자리

| 자리 | 길 | 마감 |
|---|---|---|
| 뮤즈 윤문 | 드라이브 `AI/연합 모임/석코노미<토>`의 원고 문서 + 연합 모임 장부 대화 탭 지시 + 초인종 메일 `[지휘:muse] 석코노미<토>윤문`. 도구가 없는 세션은 듀엣 편지함 `core/signal/duet/inbox/`. 결과가 없으면 GPT 윤문 대체 길(`core/agents/tasks/README.md` 윤문 나눔) | 토 22:00 |
| Dot 반론 | 같은 원고 문서 + 장부 대화 탭 지시 + 초인종 `[지휘:dot] 석코노미<토>반론`(지휘 우편함 seoks-ledger `command/`) | 토 22:00 |
| 안티그래비티 채점 | 서버 `seokonomy-judge`(to gemini — agy 먼저, 안 되면 제미나이 API) | 토 15:30 |
| 석스님 반응 | 한 주 탭 끝 단추 → 메일 `[석코노미반응] 제N호 …` | 다음 토 08:35에 편집장이 읽음 |

## 새 화면 (2026-12-24 22:31 석스님 결정 "26일 호부터 새 화면")

- 토 08:35 제작, 채점, 잠금, 공개의 예약과 v3 원고의 꼴은 그대로다. 새 글을 v3에 넣지 않는다.
- 새 글은 한 장에 따로 담는다: `core/seokonomy/hold/<토>/n3.json`. 일 07:00에 `weekly.py release`가 v3 호를 공개하면서 `core/seokonomy/issues/n3/<토>.json`으로 옮긴다(`core/seokonomy/tools/n3.py`). 깊이는 잠근 v3 원고의 깊이 탭을 이때 그대로 붙인다.
- 화면은 `seokonomy/new/`. `seokonomy/index.html`은 가장 새 호의 n3 파일이 있으면 새 화면으로 보내고, 없으면 옛 화면을 보인다. `?old`나 지난 호 주소는 늘 옛 화면이다.
- **새 글이 없거나 꼴이 틀리면** 그 호는 옛 화면으로 나간다. 되돌릴 때도 `issues/n3/<토>.json`만 지우면 된다.
- 쓰기 전에 그 주에 계정 B가 끝까지 읽은 글로벌 리포트를 본다: `python3 core/reports/deep.py find --ledger <seoks-ledger>`(새로 안 것, 시장이 놓친 변화, 반대 근거). 원문은 다시 열지 않는다. 글이 달라졌으면 `deep.py used … --app seokonomy`를 남긴다(`core/reports/DEEP.md` 4절).
- 싣기 전 확인: `python3 core/seokonomy/tools/n3.py check <토>`.
- 화면을 만드는 코드와 원고, 레이아웃 재는 도구는 비공개 seoks-ledger `seokonomy/n3-fix/`에 있다. `seokonomy/new/`를 직접 고치면 다음 호에 덮인다.

| 탭 | 맡는 곳 | 마감 |
|---|---|---|
| 이번 주 핵심, 새로운 시각, 리포트 비교, 산업별 판단 | 금융 프로젝트 「석코노미 새 지면 마무리하기」 | 금 밤 초고, 토 미국 종가로 숫자 고침 |
| 깊이 | 지금 제작 그대로(v3 원고). 깊이가 없는 얇은 호는 한 주 칼럼과 길목을 공개 때 한 탭으로 잇는다(`n3.py` thin) | 지금 제작 시간 그대로 |
| 전망 | 원고는 금융 앱 개발 프로젝트의 예보 스레드, 화면은 금융 프로젝트 | 토 09:00 |

싣기 전 검사: 주장마다 계산한 숫자와 출처 · 읽고 할 일 · 다른 데서 못 읽는 글인지 · 흔한 생각과 부딪치는 글 하나 · 투자 논리에 아스트라의 반론 · 한 호 안에서 같은 회사의 답이 같은지 · 아이패드 창(1376×945)에서 글자를 1.12배로 키워 걸린 화면 0.

## 5. 연말·동결 일정

- 12/26(토) 호·1/2(토) 호는 얇은 호로 잡아 둔다(공개는 다음 날 일요일).
- 뇌 로직 동결(12/15~1/15) 동안 석코노미는 `core/seokonomy/shadow/<토>.json`에 기록만 한다. 일간지 파이프라인은 이것을 읽지 않는다. 가설 둘은 1/13 전에 `core/factors/candidates.md`에 사전등록, 2/12 회차에 채택 후보로(결정은 석스님).
- 주말 점검(석스님): `core/seokonomy/eval/`·`FEEDBACK.md`를 보고 로직을 바꿀지 정한다(SPEC 12절).
- 협의체(의장 + Opus 셋 + Astra)는 석스님이 직접 시킬 때만 연다.

## 6. 몫(어림)

정규 호 — B 1차 주간 약 12~14% · A 2차 약 3% [추정]. 매주 실측을 `core/agents/CAPACITY.md`에 한 줄씩 적고 이 줄을 고친다. 넘치면 먼저 겹쳐 읽기 원문 편수를 줄이고, 그래도 넘치면 얇은 호.
