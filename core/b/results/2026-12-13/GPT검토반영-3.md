# GPT 검토 반영 ③ 석코노미·면 장부 — 결과 (2026-12-13 B 실행기(즉시))

일감 `core/b/inbox/done/20261213-0722-GPT검토반영-3-석코노미.md` · 근거 `core/council/2026-12-13-gpt63-review/결정.md` 9·10·11·12·16·17·18번 + gpt63/codex 석코노미 fix 1.
커밋 dd2236f(본 변경) · 8c7c09c(두 번째 시각 요청). 적용: 12/20(토) 제작분부터(화면 street 숨김은 12/19 판부터 — 1호 12/12는 그대로 보임).

## 번호별
| # | 한 일 | 파일 |
|---|---|---|
| 9 | RUN-weekly 4절·'주간지의 결' 6번 — 괄호 풀이 금지, 공용 `core/brief/glossary.json` 밑줄 클릭 풀이. 목록에 없는 말은 판 겉봉 `gloss{용어:풀이}` → 화면이 공용 풀이에 더함(`addGloss`) | RUN-weekly.md · seokonomy/weekly.js(v=7) |
| 10 | 일정 문구를 토 B ④ 1차 · 일 A ⑥ 2차 · 일 A ⑤ 점검 셋으로 통일('B 2차'·'판당 B 약 3%' 지움). 06:30 ⑥ 마지막 푸시와 같은 커밋에 통과본 지문 `hold/<토>/passed.json{sha256,at,by}` → ⑤는 그 판만 점검, 늦은 수정은 `late.json` 후보로만(⑤ 재검사 통과 때 교체). 주말 검색 끝 = 실행 시각과 일 06:30 KST 중 빠른 쪽, `checks.weekend_search{from_et,to_et}` 미 동부로 기록 | RUN-weekly.md 머리·표·5-1 · PLAN.md 4절 |
| 11 | 최초 발행 예측 불변 보관 `frames/origins.jsonl`(추가만): id·rev·기준 시각·기준값(chg·rel 계열 그날 풀 값)·시나리오 전체·확인일·지문. **채점은 보관본으로 원래 만기에**(면 파일을 고쳐도 옛 rev는 옛 확률·rule·기준값). 같은 면·겹치는 기간은 최초 rev만 `official`, 개정은 `revises`(변화 분석용). rev 안 올리고 고치면 `frame-mismatch`. 공개 요약 평균 브라이어는 정식 표본만 + revisions_scored·invalid_rev·mismatch 수 | core/thesis/frame_score.py(freeze·run·score_frame·public_summary) · jobs.json frame-score 커밋 경로에 origins.jsonl |
| 12 | 등록 검사 `validate()` / `frame_score.py check --frame <면.json>`: rule 구문·이름(풀 계열·카드 지표·고리, 카드 지표 chg 금지)·0≤p≤1·합 1·would_break·확인일 3개월, **모든 문턱의 아래·같음·위(+사이) 조합에서 참인 갈래 정확히 하나**(겹침·빈틈 거절). 조합이 너무 많으면 `rule:"else"` 갈래(채점 때 나머지 모두 거짓이면 참). 검사에 걸린 rev는 보관·채점 안 함(`frame-invalid`, 고치면 다시 검사) | frame_score.py · FRAMES.md 1절 예시를 전 갈래 rule로 |
| 16 | 인뎁스 `contra` = 같은 관측을 다르게 설명하는 맞수, `decides[]`에 두 설명이 반대 방향을 예측하는 관측 `{what,when,ours,rival}`. 핵심 고리가 깨지면 claim을 좁히거나 철회(contra에만 넣고 끝내지 않음). 목요일 후보마다 '가장 비슷한 일간 결론(날짜)'·'새로 설명할 연결 하나', 리포트 한 편으로 같은 결론이면 탈락 | RUN-weekly.md 3절·7절 |
| 17 | Depth 첫 화면 = `depth.indepth` 고정. `depth.street` 키는 유지·편집 재료 전용 — 화면은 12/19 판부터 증권가 글을 그리지 않고 코드 집계표만 | RUN-weekly 2·3절 · PLAN 3절·6절 · weekly.js |
| 18 | 2호 4·5·6 · 3호 7·8·9, 어닝콜 검증대는 4번에 합침(새 칸으로 안 셈), 7(내 장부)은 잠금 검증 뒤에만 | PLAN 2절·6절 · RUN-weekly 4절 |
| 5 (fix 1) | **없어서 만듦**: ① week 묶음(비공개, 드라이브)에 `frames` — 살아 있는 면의 id·rev·claim·rival·state·next_check·시나리오(s·p·rule·looks_like·would_break) + 최초 보관본 rev. 공개 tables엔 없음(시험으로 확인). 보유 칸은 애초에 없음 ② 토 B가 드라이브 `AI/석코노미/week/<토>/frames-patch.json{sat,base_rev,frame}` → 일 A ⑥이 최종 글과 대조해 `approved:true` → 서버 `frame_score.py apply`가 **공개된 판(issues/index.json)·승인·기준 rev 일치·등록 검사 통과**일 때만 한 번 반영(rev+1 + 보관). 서버 작업 `frames-patch-apply`(일 07:10, after seokonomy-release)를 jobs.json에 **꺼진 채(enabled:false)** 넣음 | week.py · frame_score.py apply · jobs.json · RUN-weekly 5-2절 · FRAMES 2절 |

## 시험
- `frame_score.py selftest` 통과 — 겹침(문턱 '같음' 포함)·빈틈·else 메움·합·범위·모르는 이름·카드 지표 chg·would_break 거절, 보관 한 번만, mismatch, apply 거절 4종(승인 없음·공개 안 된 판·기준 rev 다름·rev 번호)·두 번째 반영 no-op, rev1은 보관본으로 원래 만기(12/18)에 official 채점·rev2는 자기 만기에 비정식, 기준값 고정, else 채점.
- `week.py selftest` 통과(면 묶음·버림 제외·공개 표에 없음) · `lines.py selftest` 통과.
- 로컬 화면 /seokonomy/ 네 탭 1376×1032 오류 0, 1호(12/12) Depth 순서 그대로(인뎁스 → 검증대 → 증권가 → 숫자표 → 산업 구조).

## 남긴 것
- 기존 seoks-ledger `frames/*.json`(씨앗 셋)은 rule이 비었거나 겹치면 다음 23:30 frame-score 회차에 `frame-invalid`로 보관만 되고 채점되지 않는다(결정 12 그대로 — 고쳐서 rev+1로 다시 등록해야 함).
- `core/WRITING.md`·PLAN '글자 맞춤'의 textfit 버전 차이(codex 지적)는 이 일감 범위 밖이라 손대지 않음.
