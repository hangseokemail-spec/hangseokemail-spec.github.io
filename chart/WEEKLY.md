# 주간 작업 (예약 「차트 판정 주간 검토」가 이 문서대로 한다 — 지금 토 10:43, 계정 A로 옮기면 일 13:43, 7절)

모델·특징·판정 규칙을 바꾸거나 유지하기로 정할 때는 core/decisions/APP_DECIDE.md를 따른다.

> **먼저 확인(2026-11-27 선생님 지시 "예약 작업 옮기는 것도 하고")**: 토 10:43 GitHub Actions `chart-api`(weekly)가 이 문서 1~4단계를 Claude API로 한다(`tools/weekly_api.py`, 담당별 모델은 `db/api/config.json`). 예약으로 돌 때는 `git pull` 뒤 `chart/db/api/weekly.json`을 보고 — `status`가 `done`이고 `basis_date`가 이번 기준일(지난 미국 거래 주 마지막 종가일)이면 **"주간: API가 이미 함(약 $usd)" 한 줄 보고만 하고 끝**, `running`·`started`이고 `at`이 3시간 안이면 **기다리지 말고 같은 한 줄로 끝**(API가 끝까지 함). `failed`·`skipped`이거나 파일이 없거나 오늘 것이 아니면 아래대로 직접 한다. 보고(6절)는 API가 했어도 `db/reviews/week-{기준일}.md`를 읽어 똑같이 보낸다.

목표: 미국 상장 시가총액 상위 100개 기업(ADR 포함)과 요청 종목(db/watch.json)을 판정자 A·B·C(필요하면 D)가 판단하고, 결과를 기록·채점해 판단 효율을 높인다.
저장소 맨 위 CLAUDE.md와 chart/CLAUDE.md 규칙을 따른다(한국어, `git pull --rebase`, 커밋 신원, 공개 저장소에 비밀값 금지).

## 0. 준비
- 저장소: `/home/claude/hangseokemail-spec.github.io` (없으면 GitHub `hangseokemail-spec/hangseokemail-spec.github.io`를 받는다). `git pull --rebase`.
- 패키지: `pip install --break-system-packages -q TA-Lib lightgbm ta pandas-ta-classic alphalens-reloaded scikit-learn pandas numpy`
- 폴더: 시세 `/tmp/chart_px`, 작업 `/tmp/chart_week`

## 1. 코드 단계 (약 10분)
```
cd chart/tools && python3 weekly.py prep /tmp/chart_px /tmp/chart_week
```
종목 목록 맞춤(시총 상위 100은 월간 작업이 정한 그대로 쓴다 — 순위는 한 달에 한 번만 확인. 주간에는 S&P 500·요청 종목만 반영) → 시세 받기 → 전 종목 분석(data/t, data/index.json, db/log/{기준일}.json) → 채점(db/grades.json) → 자료 묶음(batch_1~3.json, 34종목씩).
실패하면 원인을 고치고 다시 돌린다. 시세가 지난주와 같으면(휴장 등) 보고만 하고 끝낸다.

## 2. 판정자 A·B·C (묶음 수 × 3, 동시에)
- `chart/prompts/judges.md`의 공통 지시 + 역할 지시를 그대로 붙여 하위 에이전트를 띄운다. model은 "opus". 묶음마다 A·B·C를 서로 모르게 동시에 돌린다.
- 결과 `/tmp/chart_week/{A|B|C}_{k}.json`. 빠진 종목·형식 오류가 있으면 그 판정자에게만 다시 맡긴다.
- 묶음에는 종목마다 `sepa`(미너비니 SEPA — 스테이지·트렌드 템플릿·RS 등급·VCP·피벗·매도 신호·지침 매매 계획), market.json에는 `market.turn`(시장 꼭지·바닥 점검·노출 제안)이 들어 있다(2026-11-26 선생님 지시로 더함). 판정자가 쓰는 법은 judges.md '자료 읽는 법'(대형주 20년 검증상 단독 우위는 없고 모델에 특징으로 이미 반영 — 사는 자리 모양과 크기 조절에 씀).

## 3. 집계 → D 중재
```
python3 aggregate.py week /tmp/chart_week {오늘 날짜}
```
- `d_needed.json`이 비어 있으면 4단계로. 있으면 요청 종목 먼저, 판정 차이가 큰 순으로 **최대 12종목**만 D(model "fable")에게 맡긴다(한 에이전트에 4종목까지). 결과 `D_{n}.json`.
- 12종목을 넘는 나머지 티커는 `/tmp/chart_week/skip_d.json`(티커 배열)에 적는다 → D 없이 가중 다수로 확정되고 이유에 'D 생략'이 남는다.
- 다시 `python3 aggregate.py week /tmp/chart_week {오늘 날짜}` → 모든 종목 반영, `db/judgments/{기준일}.json` 기록.

## 4. 보고서·올리기
```
python3 weekly.py report /tmp/chart_week
cd ../.. && git pull --rebase && git add chart && git -c user.name="hangseokemail-spec" -c user.email="hangseokemail-spec@users.noreply.github.com" commit -m "차트: 주간 검토 {기준일}" && git -c push.negotiate=true push origin main
```
실제 주소 https://hangseokemail-spec.github.io/chart/ 에서 요청 종목 하나를 열어 본다(1~10분 뒤).

## 5. 프로젝트 기록(프로젝트 도구가 있을 때)
claude.ai 프로젝트 「기술적 분석 앱」에 `claude/ta-db/주간검토/{기준일}.md`(보고서 내용)와 요청 종목별 `claude/ta-db/tickers/{티커}.md`(이번 주 판정 한 단락 추가)를 쓴다.

## 6. 알림
SendUserMessage로 500자 이내: 시장 한 줄, 요청 종목(db/watch.json) 판정과 판정자 A·B·C·D 표, 판정이 바뀐 주요 종목, 지난 판정 채점(모델·AI 최종의 5·20일 적중률), D 호출 수, 실패하거나 건너뛴 것, 주소. 끝에 "차트 수치만으로 본 참고 판단이며 투자 권유가 아닙니다" 한 줄.

## 7. 예약으로 돌 때 (예약 지시문에서 옮겨 옴, 2026-11-26 W-K-1)
- 선생님 지시(2026-11-24): "1주일 간격으로 내가 검색한 종목들 너가 판단한 자료 가지고 검토한 후 너희 판단을 내리는 수식, 가중치를 조정해줘. 뭘 어떻게 하든 변곡점을 맞추고, 매수 매도 시점을 그냥 아무때나 판단하는 것보다 확률을 높이는게 이런 일을 하는 이유", "내가 검색하지 않은 것 중 미국에 상장된 기업들 중 시총 100위 안에 드는 것들은 너가 데이터베이스에 넣으면서 1주일 간격으로 전반적으로 판단해주고 그 결과를 데이터베이스에 기록하면서 스스로 판단 효율을 높여 나가면 좋겠어". 2026-11-25: 대상은 ADR 포함 시총 상위 100 + 요청 종목, 순위는 월간 작업이 정한 그대로.
- 지켜보는 사람이 없으니 질문하지 말고 끝까지 한다. 모든 글(보고·하위 일꾼 지시·커밋 메시지)은 한국어로만. chart/ 밖 파일은 건드리지 않는다.
- 시간과 계정: Seoks 통합 계획(core/PLAN.md 2-1절)에 따라 계정 B 토 10:43 → 계정 A **일 13:43**으로 옮긴다. 새 예약은 `core/STATUS.md`에서 B 쪽 옛 예약이 '꺼짐'인지 보고 돈다. 절차는 이 문서 그대로.

## 참고: 매일 갱신
시총 상위 100 + 요청 종목은 GitHub Actions `chart-daily`가 화~토 06:35(예비 07:30)에 갱신한다. 주간 작업은 전 종목을 갱신하고 AI 판정을 더한다. `chart-daily`가 실패했으면(Actions 탭) 원인을 고친다.

## 하지 않는 것
- 판정자에게 웹 검색·뉴스를 쓰게 하지 않는다. 수치는 코드가 계산한다.
- 가중치·모델은 주간에 바꾸지 않는다(월간 작업에서만).

## 측정 (선생님 지시 2026-11-28 — `core/ops/README.md`, 1차 보고 12/5)
작업의 **마지막 단계**에서 허브 저장소 맨 위에서: 하위 일꾼마다 완료 알림의 `subagent_tokens`(또는 `total_tokens`)·`tool_uses`·`duration_ms`로 `python3 core/tools/runlog.py add picker weekly "<역할|모델|토큰|도구수|밀리초>" …`, 주 세션 한 줄 `python3 core/tools/runlog.py run picker weekly --start HH:MM --end HH:MM --edition 자동`(주 세션 토큰은 재는 길이 없음 — 추측 숫자 금지). API로 한 몫은 `chart/db/api/runs/`에 이미 남는다. 그 밖의 외부 API(GPT·Gemini·Finviz·힉스필드)를 불렀으면 `runlog.py api picker <서비스> …`. `core/ops/run_log.jsonl`을 함께 커밋.
