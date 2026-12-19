# 석코노미 v3 서버 작업 제안 — `core/runner/jobs.json`에 넣을 덩어리 (2026-12-13, 코드 자리 Opus)

**이 파일은 제안만 한다. jobs.json은 고치지 않았다 — 메인 세션이 넣는다.** 근거: `core/council/2026-12-13-seokonomy-v3/final.md` 10절(금 23:00 재료 묶음).
cron은 KST 5칸(jobs.json `about` 그대로).

## 1. seokonomy-pack — 금 23:00 재료 묶음 (+ 토 07:10 다시)

> **12/20 석스님 결정 C(묶음 시점)**: 토 07:15 `radar-rebuild` 한 회차를 더 두고 토 07:50 `seokonomy-pack-sat`(signal 자리 — paper 자리는 토 아침 칸을 놓친 기록이 있어서)이 묶음을 다시 만든다 — 집필(토 08:35) 전에 어닝콜 숫자를 최신으로. 집필 뒤 레이더가 고친 숫자는 일 04:50 `seokonomy-earn-drift`(`earn_drift.py`)가 `check/earn-<토>.json`과 hq 편지로 알리기만 하고, 일 05:00 ⑥이 기사에 나온 숫자만 맞춘다(RUN-weekly 3절 3-1). 토 밤·일 새벽에 묶음을 다시 만들지는 않는다(윤문 끝난 글이 흔들리지 않게).

- 금 23:00: 그 주 일간지 5판·Lens·리포트 목록·어닝콜·숫자 표(금 18:35 `seokonomy-week` pre가 만든 `<토>-tables.json`)·지난 호 만기 확인 거리를 묶는다.
- 토 07:00대: `seokonomy-pool`(토 07:00 — `week_pool.py`·`next_scan.py`)이 성공하면 `after`로 바로 이어 한 번 더 돌려 `tables.week_pool`·`tables.next_scan` 칸을 채운다(금요일 판에서는 `missing`). 같은 파일을 덮는다 — 토 08:35 편집장은 늘 토요일 아침 판을 읽는다.
- 금요일 밤에 돌면 판 키는 다음 날(토)이다(`week_pack.py`의 `saturday_of` — 금 → 그 주 토, 일 → 어제 토). 실행기 환경은 `TZ=UTC`지만 week_pack은 날짜를 KST로 직접 잰다.

```json
{
 "name": "seokonomy-pack",
 "lane": "paper",
 "repo": "hangseokemail-spec.github.io",
 "priority": 6,
 "cron": ["0 23 * * 5"],
 "late_ok_min": 60,
 "after": ["seokonomy-pool"],
 "checkouts": [{"repo": "seoks-ledger", "link": "{tmp}/ledger"}],
 "cmd": ["python3 core/seokonomy/tools/week_pack.py --ledger \"$RUNNER_TMP/ledger\" --quiet"],
 "timeout_min": 4,
 "commit": [
  {"paths": ["core/seokonomy/week"], "message": "seokonomy-pack: 석코노미 재료 묶음 {kst_date} {kst_hm}(서버)", "theirs": true},
  {"checkout": "{tmp}/ledger", "paths": ["seokonomy/pack"], "message": "seokonomy-pack: 석코노미 재료 묶음 비공개 몫 {kst_date} {kst_hm}(서버)"}
 ],
 "where": "server",
 "where_why": "비공개 seoks-ledger(글로벌 리서치 목록·소화 카드·어닝콜 풀이)를 --ledger로 읽어 비공개 몫을 원장에만 씀",
 "mem_mb": 80,
 "mem_src": "추정(표준 라이브러리, 일간지 5판 + 리포트 목록 한 주 + Lens 7판)",
 "note": "석코노미 v3(12/13 협의체 final.md 10절): week_pack.py — 금 23:00 재료 묶음(토큰 0) → 공개 core/seokonomy/week/<토>-pack.json(일간지 핫이슈 무리·Lens 바뀐 줄과 근거 카드·리포트 조회 상위·업종별·의견 갈림 짝·어닝콜 새 카드·숫자 표·만기 확인 거리·지난 호 물음·글로벌 리서치 주간정리 이름·묶일 후보 8) + 비공개 seoks-ledger seokonomy/pack/<토>.json. 토 07:00 seokonomy-pool 성공 뒤 after로 한 번 더(week_pool·next_scan 칸 채움). 토 08:35 편집장·깊이석은 이 묶음과 PLAN v3 절만 읽고 시작. 손 실행 core/runner/kick/seokonomy-pack.txt"
}
```

`after`는 `core/runner/README.md` 표 그대로 '그 작업이 성공하면 바로 이어 돎'이다 — 금 23:00 cron은 따로 돌고, 토 07:00 seokonomy-pool이 끝나면 한 번 더 돈다(기다리는 조건이 아님).

## 2. 관문 — 새 작업 없음

`gate_v3.py`는 따로 돌리지 않는다. 기존 `seokonomy-lock`(일 06:50 `lock.py --lock --weekly`)과 편집장 `lock.py --pre --weekly`가 원고 `v ≥ 3`이면 `weekly.py check()` → `check_v3()` → `gate_v3.check()`를 부른다(바뀐 곳은 `core/council/2026-12-13-seokonomy-v3/code-v3.md` 3절). 실패 = `잠금 기준: v3 …`(HARD, 잠금을 막음), 경고는 `checks.warns`. 결과 JSON을 따로 남기고 싶으면 `seokonomy-lock` cmd 앞에 한 줄을 더한다(선택):

```
python3 core/seokonomy/tools/gate_v3.py core/seokonomy/hold/$(TZ=Asia/Seoul date -d yesterday +%F)/seokonomy.json --quiet || true;
```
(실행기는 `TZ=UTC`라 날짜는 꼭 `TZ=Asia/Seoul`로 — 일 06:50 KST는 UTC로 토 21:50이다. 커밋 경로 `core/seokonomy/check`는 seokonomy-lock에 이미 있다 — `gate-<토>.json`이 같이 올라간다.)

## 3. 판정 일감 — 선택(토 11:05 묻기 · 토 15:30 읽기)

토 11:00 1차 푸시 뒤 GPT(Astra) 한 자리에 품질 판정을 맡기고, 결과를 토 15:30에 요약해 일요일 새벽 ⑥이 읽게 한다. 넣을지는 메인 세션이 정한다(GPT 자리는 `core/agents/tasks/README.md` 10절 until_gpt 12/20까지 — 그 뒤에는 `to`를 배치표 job으로 바꾼다).

```json
{
 "name": "seokonomy-judge",
 "lane": "signal",
 "repo": "hangseokemail-spec.github.io",
 "priority": 5,
 "cron": ["5 11 * * 6", "30 15 * * 6"],
 "late_ok_min": 60,
 "cmd": ["S=$(TZ=Asia/Seoul date +%F); if [ \"${RUNNER_SLOT%%:*}\" -lt 13 ]; then python3 core/seokonomy/tools/judge_v3.py ask core/seokonomy/hold/$S/seokonomy.json --sat $S; else python3 core/seokonomy/tools/judge_v3.py read --sat $S || true; fi"],
 "timeout_min": 2,
 "commit": {"paths": ["core/agents/tasks/req", "core/seokonomy/check"], "message": "seokonomy-judge: 석코노미 판정 일감·결과 {kst_date} {kst_hm}(서버)", "theirs": true},
 "where": "server",
 "mem_mb": 40,
 "mem_src": "추정(표준 라이브러리 — gate_v3 한 번 + 지시문 만들기)",
 "note": "석코노미 v3 판정(judge_v3.py): 토 11:05 ask — req/<토>-gpt-석코노미판정.json(gpt-6.3-astra, rules review, {score,items[{tab,what,fix}],verdict pass|revise|thin}) · 토 15:30 read — out → core/seokonomy/check/judge-<토>.json. 일 05:00 ⑥이 반론·윤문과 함께 읽음"
}
```

## 4. 손 실행

```
python3 core/seokonomy/tools/week_pack.py --date 2026-12-19                  # 공개 몫만(이 세션처럼 원장 없을 때)
python3 core/seokonomy/tools/week_pack.py --ledger /경로/seoks-ledger         # 서버
python3 core/seokonomy/tools/gate_v3.py core/seokonomy/hold/2026-12-19/seokonomy.json
python3 core/brief/tools/lock.py --pre --weekly --date 2026-12-19             # 잠금 전 검사(v3면 gate_v3)
python3 core/seokonomy/tools/judge_v3.py ask core/seokonomy/hold/2026-12-19/seokonomy.json
python3 core/seokonomy/tools/test_v3.py                                       # 시험 20개
```

## 발행 전 화면 검사(12/13 16:00 석스님 "코드 오류 보임 … 앞으로 이런 일 없게")
- 잠금 전에 `python3 core/seokonomy/tools/screen_v3.py` — 모든 탭 × 가로·세로·폰에서 화면과 모든 창 글을 열어 코드 조각(undefined·{{ }}·tabindex=" 같은 속성 조각·태그·null)·빈 창·카드 단추 잘림·자바스크립트 오류를 찾는다. 걸림 0이어야 잠근다.
- 원인이었던 것: 원문 번호 [n]을 숫자를 채운 뒤에 바꿔서, 숫자 풍선 글(src)의 '[1]'까지 링크로 바뀌어 속성이 깨졌다 → 이제 숫자 채우기 전에 자리표로 바꾼다(v3.js F).

## 원문 번호 자동(12/13 16:13)
1. 원고의 `[@…]` 꼬리표 → `python3 core/seokonomy/tools/refs_auto.py <호.json> --extra /tmp/global-refs.json`
   - 공개 원문은 자료 풀(core/brief/lens)과 `core/seokonomy/refs_fixed.json`에서 저절로 찾는다.
   - 해외 리서치 PDF는 드라이브 '글로벌' 폴더 목록을 제작 대화가 드라이브 도구로 읽어 `[{broker,date,title,url}]`로 /tmp에만 쓴다(저장소 금지).
   - '못 찾음·후보 여럿' 줄만 사람이(제작 대화가) 본다. 못 찾은 꼬리표는 글에서 지워져 발행을 막지 않는다.
2. `node core/seokonomy/tools/refs_lock.mjs <호.json>` — 공개 열쇠로 잠금(비밀번호 필요 없음, 서버 seokonomy-refs 일 06:44 자동). 석스님 기기는 한 번 넣은 비밀번호로 모든 호가 열린다.
3. `screen_v3.py` 걸림 0 → 잠금.
