# 주간 작업 (매주 토요일 10:43 예약 「차트 판정 주간 검토」가 이 문서대로 한다)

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
SendUserMessage로 다섯 줄 이내: 시장 한 줄, 요청 종목 판정, 판정이 바뀐 주요 종목, 지난 판정 채점 한 줄, 주소.

## 참고: 매일 갱신
시총 상위 100 + 요청 종목은 GitHub Actions `chart-daily`가 화~토 07:10에 갱신한다. 주간 작업은 전 종목을 갱신하고 AI 판정을 더한다. `chart-daily`가 실패했으면(Actions 탭) 원인을 고친다.

## 하지 않는 것
- 판정자에게 웹 검색·뉴스를 쓰게 하지 않는다. 수치는 코드가 계산한다.
- 가중치·모델은 주간에 바꾸지 않는다(월간 작업에서만).
