# GPT 검토 반영 ① 브리프 공정·화면 — 결과 (B 실행기(즉시), 2026-12-13)

일감: `core/b/inbox/done/20261213-0720-GPT검토반영-1-브리프공정.md` · 근거: `core/council/2026-12-13-gpt63-review/결정.md` 6·7·8·13·14·15·21번.
적용: 12/15(화) 판부터(날짜는 모두 `core/brief/rules_by_date.json` 한 곳). 보유·계좌·키 없음.

## 한 일 (번호 = 결정 번호)
| 번호 | 한 것 | 파일 |
|---|---|---|
| 6 | 판 날짜별 유효 규칙 한 설정 `core/brief/rules_by_date.json` + 읽는 모듈 `core/brief/tools/edrules.py`. 시험(brain_rehearsal)·실전(brief_select slate·check, lock.py)·검사(checks.py·rules.py)가 모두 여기서 읽음 — 코드 속 `'2026-12-15'` 날짜 비교를 걷어 냄(lead_mode·min_off·sector3·lead_box·layout·no_debate·layout2_level·index_level). balance.json 비상 스위치(min_off·layout·layout2_at·index_at)는 표의 override로 그대로 먼저. lock.py 사전 검사의 '축 밖 3' 고정값이 balance·날짜를 안 보던 어긋남도 같이 고침. 문서: RUN-front·RUN-digest·RUN-judge의 12/15 뒤 무효 줄을 각 파일 끝 '이력' 절로 옮기고 맨 위에 표 안내 상자, 단순화안(final.md)·뇌 로직 final.md 35:65 줄에 이력 표시 | `core/brief/rules_by_date.json` · `tools/edrules.py` · `tools/brief_select.py` · `tools/checks.py` · `tools/rules.py` · `tools/lock.py` · `tools/brain_rehearsal.py` · RUN-*.md · council final.md 둘 |
| 7 | 윤문 기한 07:56 통일(`polish.py req` 기본 기한 = 표 polish_due, 더 늦게 주면 07:56으로 당김, `wait`는 req 기한을 그대로). 새 `polish.py finish` = 재조립 → select check → numfill lint → checks layout2 → lock --pre, 끝에 검사본 지문. `lock.py --pre`가 지문(fp, front·brief 키 정렬 sha256 16자)을 check 파일에 남기고, `--lock`이 잠금 대상 지문과 마지막 사전 검사 지문을 대조해 `fp`·`fp_pre`·`fp_match`(판 `checks.fp`에도) — 다르면 경고(08:30은 막지 않음, 잠금 검사는 lock 모드로 다시 돎) | `tools/polish.py` · `tools/lock.py` · RUN-front 5-1절 |
| 8 | slate가 `index_ids`(선정 때 본 지수 발표 식별자)·`index_ids_at`을 남김. 새 `index_diff.py`: `scope`(범위 = 판 08:30 기준 36시간 ∪ 직전 성공 잠금 이후 미처리 — 토→화 휴간 구멍 메움), `diff`(06:25·07:43 차집합 → 배정할 것만, 대기판이 이미 다뤘는지 covered — 티커 있는 발표는 티커로 판정해 같은 지수 다른 기사로 대신 못 함), `late`(08:40 감사). 선정(brief_select.index_groups)·검사(checks.index_check)가 같은 범위를 읽음 | `tools/index_diff.py` · `tools/brief_select.py` · `tools/checks.py` · RUN-front 2절 |
| 13 | 총평 첫 문단 = 오늘 판단 + 어제 판에서 바뀐 점, 마지막 줄 = 내일 갈림길(분량 그대로) | RUN-judge 맨 위 상자 2 · CONTRACT `meaning.why` |
| 14 | 화면 탭 잇기: 총평 문단 끝 '근거 N위 ›'(문단의 숫자 자리가 나온 핫이슈, 없으면 `meaning.basis`) → 핫이슈 상세를 바로 열고 '‹ 총평'·×로 닫으면 Front 읽던 자리(스크롤·문단 강조)로. 내일 갈림길 'Brief 조건 ›' → Brief 조건판 겹창에서 그 줄 강조(예측 계열 → 같은 숫자 자리 → 이름 낱말 순으로 맞춤, 없으면 링크 없음). `core/ui/textfit.js` data-all 그대로 | `brief/app.js`(v53) · `brief/hot.js`(v5) · `brief/w1.js`(v7) · `css/onepage.css`(v4) · `css/hot.css`(v4) |
| 15 가 | 새 `judge_diff.py`: `snap`(편집장이 총평 쓴 직후 — 기댄 기사 = `meaning.basis` → 없으면 총평 숫자 자리·제목 낱말 → 1~3위)과 `diff`(07:40 assemble 뒤 — 순위에서 빠짐·핵심 토큰 바뀜·결론 문단·격자 한 문장·dir·stance 바뀜, 그 기사를 쓴 총평 문장 번호). 바뀐 것만 07:50 안에. 발행 시각 변화 0. CONTRACT에 선택 칸 `meaning.basis` | `tools/judge_diff.py` · RUN-judge 상자 3 · CONTRACT |
| 15 나 | 낮 개정판: `lock.py --revise --midday` — 표 revise_window(13:00 KST 전·하루 1번)를 코드가 막고 `revisions[].kind:'개정판'`, 화면 날짜 줄 '개정판 HH:MM'(일반은 '수정판'). 기준(필수 major 지수 누락 또는 총평 결론을 뒤집을 사건 누락만)·08:40 감사 명령·이월 규칙을 RUN-front 5-2절에 | `tools/lock.py` · `brief/app.js` · RUN-front 5-2절 |
| 21 | `brief_select.freeze` — slate 때 후보 전부(오늘 카드 + 72시간 카드, 화이트리스트 칸만 — 보유·비중 칸 없음 확인)·입력 지문(am.json·rules_by_date·imp_weights·index_changes·코드)·대장 업종·산정 시각·실제 순위·옛/새/실제 상위 3을 `core/brief/vault/slate/<판>.json`(시험은 `rehearsal/<판>/slate-frozen.json`)에 얼림, 12/15 판부터. 재생 비교 코드는 1/10 전까지(이번엔 보관만) | `tools/brief_select.py` |

## 리허설 (오늘 돌림)
- **12/14·12/15 시험 사례**(`edrules.py selftest`): 축 밖 2건 + 대장 업종 45점 후보 → 12/14 판은 slate(new·old)·select check·checks(실전·시험)·lock --pre·rules 모두 '막힘/45점 안 뽑힘', 12/15 판은 모두 '통과/45점 뽑힘' — 다섯 경로 결과 같음.
- **12/15 시험판**(표본 카드 `core/brief/sample/cards-2026-12-08.json`): 12/14 판은 옛 규칙(축 밖 섹터 2개 < 3)으로 막히고 12/15 판은 통과, 지수 자리 2·`index_ids` 42건, 얼림 파일 후보·순위·지문·상위 3 정상, 보유 칸 0.
- **12/12 판 재생**(`draft/2026-12-12`·`hold/2026-12-12` 사본, 임시 뿌리): ① 지수 차집합 — 12/12 대기판은 **Nasdaq-100 정기 변경(12/11 발표)을 빠뜨렸고 새 diff가 배정할 것 3건(Nasdaq-100·S&P 600·러셀)으로 잡음** — 석스님 12/12 15:58 지적 그 건을 07:43 회차에 잡았을 것. ② 늦은 재료 감사 — 공개 판(수정판)은 major 빠짐 0. ③ judge_diff — 기댄 기사 6건, 그대로면 0건, 1위 결론 문단을 바꾸면 그 기사와 총평 문장 [9, 10]을 짚음(끝 코드 2). ④ 지문 — `lock --pre`와 같은 원고로 잠그면 `fp_match: true`, 윤문 뒤 finish 없이 잠그면 `false`+경고. ⑤ `polish.py finish` 다섯 단계 차례대로(12/12 판은 grid·short가 없어 layout2 ✗ — 12/15 판부터 검사라 정상).
- 자체 시험: edrules·index_diff·judge_diff·brief_select·checks·rules·brain_rehearsal selftest 모두 통과. 화면: 12/10·12/11·12/12 판에서 근거 링크 4~5개, 상세 열림·복귀(스크롤·강조), 갈림길→조건판 줄 강조, 오류 0. `audit_textfit.py` front·hot·brief × 세로·가로·폰 들쭉 0. `decision_guard.py check`(총평·윤문·지수 변경·축 밖·개정판·핫이슈 상세) — 걸린 고정 결정 P-20261212-1·2·P-20261208-3은 이번 변경이 따르는 쪽(충돌 없음).

## 남은 것 · 채팅 몫
- **서버 작업 연결(전략실 몫 — jobs.json)**: ① 08:40 늦은 재료 감사 `python3 core/brief/tools/index_diff.py late --date <판> --out core/brief/check/<판>-late.json`(끝 코드 2면 hq 편지) — 정기 줄이 아직 없음. ② 낮 개정판은 그날 `brief-revise-<MMDD>` 한 번짜리 줄에 `--midday` 붙임(새 정기 예약 없음). 둘 다 서버 작업 켜기라 전략실이 정함.
- 06:25·07:43 지수 차집합은 편집 진행(예약 ②) 절차로 넣음 — 서버 코드로 돌리고 싶으면 index-watch 줄 끝에 `index_diff.py diff`를 붙이는 안(전략실 판단).
- 21번 재생 비교 코드(옛 순서·현행 점수순·실제 배치순 상위 3 그림자 재생)는 1/10 월간 판정 전까지 — 이번엔 보관만.
- 화면 잇기 맞춤은 숫자 자리 기준이라 첫 실전판(12/15)에서 링크 수·맞춤을 한 번 볼 것(12/15 08:50 점검 일감과 같이).

## 두 번째 시각 (`20261213-so-code-gpt검토반영1`, GPT·제미나이 — 판정 second_opinion.jsonl)
둘 다 같은 쪽 9건, **모두 받음**(버그·경계 조건): ① 같은 지수 발표 묶음에서 티커 하나만 맞아도 다 다룬 것으로 보던 것 → 발표 하나씩 판정 ② 지수 파일·slate 깨짐을 '새 발표 없음'(0)으로 보던 것 → 끝 코드 1 ③ 08:40 감사가 08:30 위 끝이라 08:31~ 발표를 놓침 → 감사 시각까지 ④ 시간대 없는 pub의 TypeError·깨진 최신 잠금 → 건너뛰고 보고 ⑤ checks 축 밖 최소치 min(인자, 표) → 선정과 같은 표 값 ⑥ judge_diff가 잠근 판 {{nN}}을 못 보고 사라진 토큰만 보던 것 → 양쪽 차이·큰 숫자·숫자 줄 칸별 ⑦ 합친 기사 두 번째 카드·합본에도 없는 근거 id → 연결·알림 ⑧ 얼림 파일 같은 분 덮어쓰기·반쯤 쓴 파일 → 임시 파일 후 덮어쓰지 않는 이름(os.link) ⑨ 화면 잇기 요청이 배열 번호만 전역에 남던 것 → 대상 주소에 묶고 다른 주소면 버림(app.js v54·w1.js v8). 버림 0. 고친 뒤 selftest 7종·화면 시험 다시 통과.
