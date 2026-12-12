# GPT 검토 반영 ② 뇌 로직·채점 — 결과 (2026-12-13, B 실행기(즉시))

근거: `core/council/2026-12-13-gpt63-review/결정.md` 1·2·3·4·5·19·20번, `gpt63-뇌로직.json`·`codex-뇌로직.json`. 적용: 12/15 판부터(채점 판 `SCORE_VER = preempt-2026-12-15.1`). 커밋 `747cc5980`.

## 한 일 (할 일 1~7)
1. **결정 1 — BF 식**: 코드(`core/thesis/gate.py bf`)는 이미 p ≥ 1/e → BF 1(ln BF 0)이었다. 문서(final.md 3-2, gate.py 머리말)에 규칙과 까닭을 적고, 시험 p=0.05(≈2.456)·0.5·0.99·1(→1, 가산 0)·1/e, 옛 식이면 p=0.99가 상한 20이 됨을 `gate.py selftest`에 넣음.
2. **결정 3 — 강등 줄 삭제·M5 씨앗 분리**: `memory.py _month_cap`은 달별 시도·통과·통과율만 적고 강등하지 않음(늘 `[]`, 옛 `demote` 칸 지움). `gate.py`에 `TUNE_SEEDS=(5,6,7)`(0.09 결정에 본 씨앗)·`USED_SEEDS`(+12)·`M5_SEED=20261213`(다음 확인 기본), `m5_ok()`는 조정 씨앗 값이면 None. `brain_metrics.py` M5는 조정 씨앗으로 잰 값이면 판정하지 않음 — 지금 판정값은 12/12 씨앗 12 실제 풀 0.088(조정에 안 쓴 씨앗이라 그대로 유효).
3. **결정 4 — Y8·창 끝·회차별·ver 귀속**: `label.end{y5,Y4,Y8}`(익지 않았으면 예정일), Y13은 `label.max` 기록만(판정 코드 밖). 채점 줄마다 `verdicts{y5,Y4,Y8}`(1회차 y5 · 2회차 Y4 · 3회차 Y8 — `brain_rounds.labels_ripe`), `ver`는 선정 당시 imp 판(현재 VER가 아니라 그날 imp 기록의 ver), `ed`(판 날짜)·`score_ver`. M7은 4주 ≤60%·8주 ≤50%를 따로 내고 판별 건수 `by_ver`.
4. **결정 5 — 독자 리드**: `public_times()`가 발행된 판(`state=published`, 예행·견본 제외)의 `published_at`(개정판 항목은 `added_at`)으로 최초 공개 시각 `t_pub`, `reader_lead()` = 선점 시각 − 공개 뒤 첫 미국 정규장 세션. `t_sel`(내부)은 그대로. 요약에 `median_reader_lead_sel`.
5. **결정 2 — 포착/적중 분리**: `label()`이 창마다 포착 y(방향 무관, 키 y5·Y4·Y8 그대로 — M4·늦음·잘못 고름)와 적중 `hit[창]`(카드 방향 CAR·컨센서스, 또는 실물 대상 `target{series,dir}`/`lead.to` 방향 z≥1σ — M3·M7·채널 학습)을 따로, `path[창]` 시장·실물·둘 다. 남은 몫은 총변화가 2σ√40을 넘고 카드 방향일 때만, 아니면 `remain_why` '방향 역전'·'분모 미달'·'방향 없음'(요약에 사유별 건수). 채널 학습: `learn_ok()`(방향 판정 가능 건만), `rooms_score.py` 적중 = hit.Y4. 시험: 방향 반전(오른 종목에 내림 전망 → 포착 1·적중 0·'방향 역전'·헛짚음), 분모 0(지수와 같은 종목 → '분모 미달'), 실물만 적중(대상 계열만 오름 → path '실물'·선점 적중), 방향 없는 카드(적중 None).
6. **view→V(GPT 질문)**: 코드 `importance.py V_term` — V = view/3, 카드 `view`가 0~3 숫자일 때만(옛 글자 칸 무시), 없으면 `view_hint`, 둘 다 없으면 빠진 항(무게 재분배). I는 가산·×1.3·지정 방 S·바닥 80을 모두 적용한 **뒤 0~100으로 자름**. 문서(final.md 11절)에 없던 것이라 코드대로 한 줄 넣음(코드는 안 바꿈).
7. **결정 19·20**: `core/factors/candidates.md` '업종별 8주 선행 쌍' 절 — G1 DDR5 현물→서버 계약가, G2 AI 인프라 수주·재고·가이던스→추정치 수정, G3 보안(같은 정의 3회 관측될 때만), 시차·맞수 설명·발표 시점 고정, 1/10 시험. `RUN-judge.md` §1 C 자리에 비공개 관찰 칸(`L/digest/day/<date>/c_watch.json`, 1건, 지면·D·허브에 안 씀), `brain_rounds.c_watch_score()`가 회차에 맞음·틀림·미관측·대기 숫자만 채점(시험 포함).

## 시험
gate · memory · importance · brain_metrics · brain_rounds · rooms_score · week · triage · brief_select · brain_rehearsal selftest 모두 통과.

## 두 번째 시각
`second_opinion.py ask --kind code`(id `20261213-0820-so-code-gpt검토반영2`) — 판정은 아래 절.

## 막힌 것과 대안
- 실물 경로 F는 카드에 `target{series,dir}` 또는 계열 id 꼴 `lead.to`(`dram:…`처럼 ':' 포함)가 있을 때만 잰다. 지금 소화 카드의 `lead.to`가 이름 글자일 때가 많아 실물 적중은 드물게 잡힐 것 — 스스로 정함: 이름 글자는 미관측으로 둠(추론으로 계열을 붙이지 않음, RUN-digest '추론으로 달지 않는다'와 같음).
- 동결 중 채점 정의 변경: 석스님 12/13 07:15 결정이라 그대로 적용하되 `score_ver`로 12/15 전후를 가를 수 있게 함.
