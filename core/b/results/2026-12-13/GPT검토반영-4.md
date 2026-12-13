# GPT 검토 반영 ④ 마무리 + 계정 A 짐 옮기기 — 결과 (2026-12-13, B 실행기(즉시))

일감 `core/b/inbox/done/20261213-0855-GPT검토반영-4-마무리와-사용량-옮기기.md` · 근거 `core/council/2026-12-13-gpt63-review/결정.md` 8·12·15·21번 + 결과 ①②③ '남은 것'. 보유·계좌·키 없음.

## 1. 서버 줄 연결(전략실 위임 — jobs.json)
| 줄 | 한 것 |
|---|---|
| `index-watch` 끝 | `index_diff.py watch` 새 명령 — **06:20·07:40 회차만**(RUNNER_SLOT), 오늘 판 `draft/<판>/slate.json`이 있을 때 `index_ids`와 차집합 → `draft/<판>/index-diff-<HHMM>.json`(07:40은 `hold/<판>/front.json`과 대조). 배정할 것이 있으면 hq 편지(급함 즉시). 끝 코드 2는 성공으로(`|| [ $? -eq 2 ]`). 커밋 경로에 `core/brief/draft`·`core/signal/hq/inbox` 더함. 토큰 0 — 편집 진행 세션이 06:25·07:43에 손으로 돌리던 것을 서버가 먼저 써 둠 |
| `brief-late-audit`(새, 화~토 08:40, after brief-release) | 판이 있으면 `index_diff.py late --date <오늘> --out core/brief/check/<판>-late.json --letter core/signal/hq/inbox`. 끝 코드 2(major 빠짐·오늘 개정판 0)면 hq 편지에 **낮 개정판 한 번짜리 줄 초안**(`brief-revise-<MMDD>`, `lock.py --revise --midday --src core/brief/hold/<판>-rev`, `once_until` = rules_by_date revise_window 13:00)을 JSON으로 담음 — 전략실은 hold를 고치고 once 시각만 채워 붙이면 됨(새 정기 예약 없음) |
| `slate-replay`(새, 일 23:55, after brain-preempt) | 아래 2번 코드 주 1회 |
- `decision_guard.py check` 지수·개정판·index-watch·늦은 재료 — 충돌 없음. `index_diff.py selftest`(watch 회차 거름·slate 없음 건너뜀·07:40 대기판 대조·편지·개정판 줄 초안 시험 추가) 통과.

## 2. 결정 21번 재생 비교 코드 — `core/brief/tools/slate_replay.py`
- 갈래 넷: `old` 옛 순서 · `new` 현행 점수순 · `used` 실제 배치순(slate 최종) · `pub` 공개 판 1~3위(편집 진행이 합친 뒤 — 꼭지가 덮은 카드 전부로 큰 사건을 셈).
- 얼림 파일(`vault/slate/<판>.json`, 12/15부터)이 있으면 그것, 없으면 `draft/<판>/slate.json` shadow로 대신(12/15 전 판도 같은 표로).
- 라벨 = 비공개 `L/digest/preempt.jsonl`(brain-preempt와 같은 정의·SCORE_VER), 거기 없는 갈래 카드(대개 `old`만의 카드)는 `importance.label`로 같은 잣대(서버 맥락).
- 갈래·창(y5·Y4·Y8)마다 n·포착·적중·대기·라벨 없음, **먼저 잡음** = 큰 사건(포착 1)을 실(thr) 단위로 어느 갈래가 가장 이른 판 상위 3에 넣었나(같으면 함께, 혼자 가장 이른 것 따로).
- 출력: 공개 `core/brief/replay21.json`(숫자만 — 카드·종목 이름 없음을 시험으로 확인), 비공개 `L/digest/replay21.jsonl`(줄별).
- **12/12 판 표본**(`core/b/results/2026-12-13/replay21-표본-2026-12-12.json`): old 상위 3 = 젠슨 청문회·엔스케일 매각·엔비디아 매출채권 보증 / new = used = pub = 캐터필러 전력주 급락·NAND 계약가(MU 미리보기)·ASIC 출하 — 옛 순서는 1~3위가 전부 달랐다. 12/8~12/12 다섯 판 요약 표본(`…-요약-1208-1212.json`)은 라벨이 비공개 장부에 있어 이 세션에선 '라벨 없음'만(서버 첫 회 12/20 일 23:55). 결과는 기록이 쌓이면(Y4 = 4주 뒤부터) 나온다.

## 3. 면 장부 씨앗 — rule 고쳐 rev 1 재등록(seoks-ledger 커밋 327dbad)
- 셋이 아니라 **여섯 면 모두** rule·확률이 비어 있어 다 고침(F-ai-capex-cycle·F-semi-bottleneck·F-cyber-platform = 12/8 논리 카드 씨앗, F-mem-cycle·F-ai-capex·F-kr-flow = 12/9 고리 씨앗). 6면 모두 `frame_score.py check --frame` **통과(겹침·빈틈 0)**.
- 짜는 법: 강세·깨짐 갈래는 한 변수에서 서로 겹치지 않는 문턱(논리 카드 지표 `ai.capex4`·`semi.tw_rev`·`cyber.rev_growth` 지금 값, 또는 고리 `line(L-…)`), 기본은 `else`. 고리 면은 기존 tilt_rule에서 겹침을 뺀 식(예: 메모리 깨짐 `line(L-mem-2)==1`, 강세 = 자료 있는 고리 넷 모두 0). kr-flow는 would_break가 없어 기본 갈래에 '과열·공포 고리가 켜진다'를 넣음.
- **확률은 근거 붙은 값이 아님** — 석코노미 1호(12/12)가 확률을 매기지 않아, 기계 사전확률(지금 값·고리 상태가 놓인 갈래 0.70, 나머지 0.15씩, 지속 가정)으로 두고 note에 '30건 전 참고'로 밝힘.
- 스스로 정함: **확인일을 12/19로 짧게**(updated 12/13) — 결정 11대로 겹치는 기간은 최초 rev만 정식 표본이라, 확인일을 길게 잡으면 기계 사전확률이 정식 표본을 차지하고 12/20 인뎁스 수정안(rev 2)이 '변화 분석용'으로 밀림. 12/19 만기면 12/21 apply되는 rev 2와 기간이 겹치지 않는다.

## 4. GPT-6.3 재검토 묶음 — `core/council/2026-12-13-gpt63-review/round2/`
| 파일 | 크기 | 붙인 원본 |
|---|---|---|
| 뇌로직.md | 104,885 B | council 2026-12-09-brain/final.md · RUN-judge · RUN-digest |
| 브리프구성.md | 105,598 B | council 2026-12-12-brief-simplify/final.md · 2026-12-05-two-papers/final-v2.md · RUN-front · rules_by_date.json |
| 석코노미.md | 86,336 B | seokonomy/PLAN · RUN-weekly · thesis/FRAMES · WRITING |
- 맨 위 = 아침 지시문 그대로(req/20261213-gpt-잡지검토-*.json prompt) + '2차에서 더 볼 것'(그 묶음 범위 번호 7~8개 고친 내용, 다른 묶음 번호는 참고로, 받지 않은 것) + 2차 질문 셋(고친 게 맞나·새 문제·남은 것) + 답 모양에 `round1_check[{no,verdict 맞음|부분|틀림,where,why,fix}]` 칸 하나 더함. 셋 다 110KB 안.

## 5. 계정 A 짐 옮기기 (12/14 월 ~ 12/19 토)
A 예약 목록 = `core/agents/usage.json` A keeps · `core/orders/handover.json` · `core/WIKI.md` 5절 · RUN-*(이 세션은 계정 A 예약 화면을 볼 수 없어 문서 기준).

| A 예약·세션 | 시각 | 이번 주 횟수 | 판정 | 까닭·옮긴 곳 |
|---|---|---|---|---|
| 브리프 ① 소화 **pm** | 월~금 18:50 | 5 | **옮김 → B** | 리포트는 서버 report-card가 이미 카드로 — pm은 카드 옮기기·블로그·지메일 카드(판단·최종 글 아님). B 일감 5장 `core/b/inbox/2026121{4..8}-1836-소화pm-대행-*.md`(할 때 18:36, 실행 B만): 준비 확인 → 18:50 전에 `brief-digest-<date>-pm` 선점 → A ① 18:50 회차는 RUN-digest 0절 선점에서 끝 코드 1로 바로 끝남. 준비가 안 되면 선점하지 않아 A가 그대로 함(빈틈 0) |
| 브리프 ① 소화 am | 화~토 04:50(마감 05:38) | 5(+월 am 1) | 그대로 | 05:40 slate에 바로 이어져 발행 시각이 흔들림 — B 즉시 깨우기 지연(1~2분 + 세션 시작)과 B 클라우드 프록시 403 위험 |
| 브리프 ② 편집 진행 | 화~토 05:40 | 5 | 그대로(일부 코드로) | 08:30 발행 공정. 06:25·07:43 지수 차집합은 이제 서버 index-watch가 코드로 써 둠(1번) — 세션은 파일만 읽음 |
| 브리프 ③ 판단·1면(편집장·의장) | 화~토 06:57 | 5 | 그대로 | 판단·최종 글 |
| 석코노미 ⑥ 2차 / ⑤ 점검 | 일 05:00 / 06:31 | 0(12/20·21은 창 밖) | 그대로 | 최종 글·점검(가벼움) |
| 실적 레이더·TOP100 보고서 | 월~토 10:23 · 22:53 | 12 | 그대로 | B 클라우드는 SEC·Finviz·seoks.app 프록시 403(CHANNEL 2절) — 옮기려면 서버 API(`- 실행: API`)여야 하고 레이더 검토 파이프라인(12/15 B 일감 20261211-0915)이 그 길을 준비 중 |
| MU 첫 가동 리허설·당일 | 12/15·12/18 06:35 | 2 | 그대로 | 한 번짜리·실적 당일(품질) |
| 주문서 실행기·우편함 | 12:17 · 21:17 | 12 | 그대로 | 저장소 9개·판단 섞임. 대신 이번 주 새 큰 일감은 처음부터 B·API로 보내면 실행기 회차가 짧아짐 |
| 표지 그림실 · Vooy 카드 보내기/받기 · RISE · X한경 · TipRanks(토 13:43) · 자료 창구 점검(토 21:37) · 글로벌 리서치 연결(목 19:43) | 매일·주 1 | — | 그대로 | 대부분 Sonnet·짧은 절차이거나 석스님 컴퓨터·A 커넥터(TipRanks·크롬)에 묶임 — 옮겨도 절감이 작고 접속 위험 |
- **A 예상 절감**: 소화 pm 5회 ≈ 회당 A 1~1.5%(토큰 상한 50만, 리포트 정독이 빠진 지금은 상한보다 작음 — 실측 없음, 어림) → **약 5~7%p**. 여기에 06:25·07:43 지수 차집합 손 작업이 빠져 편집 진행 회차가 조금 짧아짐(어림 0.5%p 안팎). 합계 어림 **6~8%p**.
- A ① pm 회차는 선점에서 바로 끝나도 세션 시작·RUN-digest 앞부분 읽기 몫이 남음 → 전략실이 이번 주 ① cron을 am만(`50 4 * * 1-6`)으로 바꾸면 그 몫도 0(아래 '전략실이 정할 것').

## 두 번째 시각
- 바뀐 코드 index_diff.py +128줄·slate_replay.py 새 파일·jobs.json 3줄 → 푸시 뒤 `second_opinion.py ask --kind code` 요청(결과 편지에 판정).
