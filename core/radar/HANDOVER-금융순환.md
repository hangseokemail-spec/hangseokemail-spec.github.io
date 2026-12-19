# 실적 레이더 금융 순환 고침 인수 카드 — 마지막 갱신 2026-12-20 07:00 (계정 B, 프로젝트 「실적 레이더 정보 순환 고치기」)

## 한 줄
실적 레이더가 만든 숫자·판정이 브리프·석코노미·TOP100·자산관리사로 같은 값으로 이어지게 고치는 일. P0 다섯 가지를 고쳐 허브 PR 6으로 올렸다.

## 지금 상태
- 갈래·PR: 허브 `claude/radar-flow-p0` → PR 6. 기준 문서는 비공개 원장 PR 3 갈래의 `command/union/금융순환-인수인계.md`(아스트라·제미나이 검토 포함).
- 마지막으로 한 일: P0(분기 오결합 · 숫자 확정 뒤 판정 · 숫자 있는 약속만 · 공개 판정 차단 · 장 전 발표 주가 반응)과 2차 보강(발표 시각 출처, 새 분석 줄 문장, 낮 코드 카드 덧대기, 일치 점검). 재발 시험 `core/radar/flow_test.py` 25개, 고리 점검 `core/radar/flow_check.py` + 서버 작업 `radar-flow-check`.
- 확인: 원장 사본 전체 재빌드에서 일치 점검 모두 맞음, 넘김 묶음 17곳 = 레이더 자료, 낮 덧대기 뒤 달라진 회사 0.
- 바뀐 결과: 판정 태그 7곳(V·MA·PM·BLK·QCOM·DE·COP — 숫자 없는 '약속보다 잘함' 근거가 빠짐), 주가 반응 날짜 18곳(장 전 발표).
- 석스님 결정(12/20 06:45) 반영: B 브리프 Front는 '최근 7일 어닝콜 N건 ›' 링크만(`brief/desk.js` earnCards, front.earn 폐기). C 석코노미는 토 07:15 radar-rebuild → 07:50 seokonomy-pack-sat(집필 전 갱신, signal 자리) + 일 04:50 `seokonomy-earn-drift`(집필 뒤 바뀐 숫자 알림, ⑥이 기사 숫자만 맞춤).
- 하다 만 일: 없음(아래 알려진 문제가 후속)

## 알려진 문제(이번에 안 고침)
- 발표 시각을 모르는 회사는 장 마감 뒤로 가정(`reaction.session` 없음). TD·RY는 장 전 발표일 가능성 — SEC 8-K 접수 시각을 받는 것이 근본 해법.
- `radar/briefs.json`의 tag '혼조'·반응 해석 문장, 월간 요지 재사용, 3판 '발표 다음 날' 문구, T 카드 문장 오류, `brief/desk.js`가 해석 문장이 없으면 반응 줄을 안 그림, TOP100 `scripts/radar_link.py`가 덜 찬 5일 값을 실음, `advanced.abs_item` 연간 꼬리표 중복.
- 대세 판단(stance) 온도는 coverage.json의 없는 키를 읽어 '없음' — 뇌 재료라 1/15 동결 뒤에 연결.
- 판정 문턱 변경은 과거 분기 검증 뒤에만. 이미 발행한 석코노미 묶음 두 개의 판정 태그는 그대로 둠.
- P1: 다음 발표일, earn_watch, ready 누락 검사, 한국 kr_fin.

## 이어받는 법
1. 허브를 붙이고 CLAUDE.md → 이 파일 → `core/radar/rules.py`·`flow_check.py` 머리말 순서로 읽는다.
2. 검증: 원장 `radar/`·`digest/` 사본과 허브 worktree에서 `python3 core/radar/rebuild.py --hub <사본> --ledger <원장 사본> --site <top100>` → `python3 core/radar/flow_check.py --hub <사본> --site <top100>` → `python3 core/radar/code_cards.py --patch-public <사본>/radar/index.html --hub <사본>`.
3. 바로 다음 할 일: 첫 토요일(12/26) 07:15·07:50 회차와 일 04:50 `core/seokonomy/check/earn-<토>.json`이 돌았는지, `core/ops/radar_flow.json`이 '이어짐'인지 본다.

## 자원
- 서버 작업: radar-rebuild, radar-flow-check, radar-code-cards(`core/runner/jobs.json`). 키 없음.
