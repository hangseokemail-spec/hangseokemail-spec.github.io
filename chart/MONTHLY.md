# 월간 작업 (매달 2일 예약 「차트 판정 월간 재조정」이 이 문서대로 한다)

모델·특징·판정 규칙을 바꾸거나 유지하기로 정할 때는 core/decisions/APP_DECIDE.md를 따른다: 채점 먼저 → 합동 검토 권고 읽기 → 새 모델·권고안·유지 비교(채택 규칙: 개선된 연도 비율 60% 이상 + 전체 하락 없음) → 미리 적는 예측·자신감과 함께 decision 줄을 먼저 푸시 → 그 뒤 모델 교체 → 옛 모델 판정을 chart/data/shadow/에 review_on까지 계속 계산. 결정은 Picker 위원회가 마지막으로 내린다.

목표: 미국 상장 시총 상위 100(ADR 포함) 순위를 다시 확인해 구성을 맞추고, 한 달 동안의 판정 전체를 돌아보고 판단 공식(모델)과 판정자 가중치를 다시 맞추며, 새 논문을 훑어 새 흐름을 반영한다. 찾은 것은 데이터베이스에 남겨 매번 다시 찾지 않는다.
규칙은 WEEKLY.md 0단계와 같다(저장소·패키지·한국어·커밋 신원).

**예약으로 돌 때**(예약 지시문에서 옮겨 옴, 2026-11-26 W-K-1): 선생님 지시(2026-11-24) "한달 간격으론 그 동안 판단 전체적으로 가중치 조절하고, 1달에 한번 그동안 나온 논문 자료 훑어보면서 새로운 트렌드 나오는지 확인하고 반영하고,, 관련 내용은 매번 찾지 않게 데이터베이스에 잘 담아두고 확인하고..", "변곡점을 맞추고, 매수 매도 시점을 그냥 아무때나 판단하는 것보다 확률을 높이는게 이런 일을 하는 이유". 지켜보는 사람이 없으니 질문하지 말고 끝까지 한다. 모든 글은 한국어로만, chart/ 밖 파일은 건드리지 않는다. `monthly.py`(약 25~35분)는 Bash run_in_background로 돌리고 2분 간격으로 확인한다. 시간과 계정: Seoks 통합 계획(core/PLAN.md 2-1절)에 따라 계정 B → 계정 A로 옮기고 시각은 매달 2일 10:37 그대로. 새 예약은 `core/STATUS.md`에서 B 쪽 옛 예약이 '꺼짐'인지 보고 돈다.

## 1. 코드 단계 (약 25분)
```
cd chart/tools && python3 monthly.py /tmp/chart_px /tmp/chart_month
```
1. **시총 순위 확인**(2026-11-25 선생님 결정: 한 달마다 확인하고 바뀌면 맞춰 바꿈): 나스닥 전 종목 목록으로 미국 상장 시총 상위 100을 다시 뽑는다(ADR 모두 포함, 같은 회사 여러 주식은 하나로, 하루 거래대금 1천만 달러 미만만 제외). 들어온·나간 종목과 순위는 `db/universe_changes.json`(누적)과 `/tmp/chart_month/universe_changes.json`. 빠지고 S&P 500·요청 종목도 아닌 종목은 data/t·data/h 파일을 지운다. 나스닥 목록을 못 받으면 지난 목록 그대로 두고 보고에 적는다.
   그다음 시세 갱신, 20년 다각도 특징값 데이터셋 다시 만들기
2. 걷어가기 검증(해마다 과거로만 학습 → 다음 해 시험)으로 새 모델 성적 계산 → **채택 규칙**: 기존보다 전체 AUC가 0.003 넘게, 최근 3년 AUC가 0.005 넘게 낮지 않고, 새 단계 경계로 2023년 이후 판단 수익이 10% 넘게 줄거나 매수 쪽·매도의 비율이 20%p 넘게 달라지지 않을 때만 교체(`monthly.band_change`, 12/24). 못 넘으면 지금 모델과 경계를 함께 두고 이유를 보고서에 적는다. 결정은 `db/model_decisions.json`, 이전 모델 정보는 `db/model_history/`
3. alphalens로 지표별 예측력(IC) 전체·최근 12개월 → `db/indicator_ic.json` ('요즘 잘 맞는 지표')
4. 채점 결과로 판정자 A·B·C 가중치 조정(20일 채점 60건 이상일 때만, 0.7~1.3) → `db/weights.json`
5. OpenAlex에서 지난 확인일 이후 논문 후보 → `/tmp/chart_month/papers_new.json`
6. 상위 100 구성이 바뀌었거나 모델이 바뀌었으면 전 종목 다시 계산(engine.py — 보드·차트 파일·긴 기록·db/log)

## 2. 논문 검토 (AI)
- `papers_new.json`을 읽고 차트(가격·거래량)만으로 쓸 수 있는 기술적 분석·모멘텀·반전·변동성·국면·차트 이미지 학습·LLM 판정 구조 관련 논문만 고른다. 필요하면 WebSearch로 원문 요약을 확인한다.
- 고른 논문마다 `{id, status: 채택|참고|기각, area, stance(+|−|±|방법론), finding(결론 한 문장), use(앱 활용 한 문장), test(채택이면 시험 방법)}`를 `/tmp/chart_month/papers_judged.json`에 쓰고 `python3 papers.py --add /tmp/chart_month/papers_judged.json`. 판정하지 않은 후보도 '검토함'으로 남아 다음 달에 다시 나오지 않는다.
- **채택**(차트로 계산 가능한 새 신호)이면: `features.py`의 FEATURES에 특징을 더하고(각도·화면 이름 포함), 데이터셋을 다시 만들어 `model.py`로 걷어가기 검증을 돌려 비교한다. 전체·최근 3년 AUC가 모두 나아질 때만 남기고, 아니면 되돌린 뒤 논문 status를 '참고(시험했으나 개선 없음)'로 바꾼다. 결과는 `db/ideas.json`에 `{date, paper, feature, before, after, kept}`로 남긴다.

## 2-1. 사요? 마요? 품질 점검 — **폐지(2026-12-02 13:03 선생님, O-picker-사요폐지): 하지 않는다.** 2027-01-02까지 `db/sayo/grades.json`(chart-daily가 코드로 채점) 요약만 월간 보고서에 한 줄, 1월 월간에서 마지막 요약을 `core/fusion/outcomes.jsonl`에 남기고 닫는다. 아래는 옛 절차(기록)

### (옛) 99안 — 선생님 결정 2026-11-25 "지속적인 품질 관리계획은 들어가 있어야 하고"
SAYO.md 8절 '품질 관리 계획'의 월간 몫. 기준값은 `tools/sayo.py` 맨 위(Q_TARGET 99 · Q_WARN 97 · Q_FLOOR 95).
1. **그림자 비교**: `cd chart/tools && python3 sayo.py audit pick` — 지난 35일 안 한 명 갱신(팀 '하나') 하나를 골라 그때 묶음을 `/tmp/sayo_audit/<티커>/packet.json`, 그때 답을 `light_final.json`으로 꺼낸다('대상 없음'이면 2로).
   - 같은 묶음으로 SAYO.md 2절 **넷**을 돌린다(작업 폴더만 `/tmp/sayo_audit/<티커>/` — opinion 셋 + `final.json`).
   - 채점자 둘을 동시에(model "fable" 하나, "opus" 하나, subagent_type "general-purpose"): "한국어로만. `chart/prompts/sayo.md`의 '품질 점검 채점자' 부분을 Read로 읽고 그대로 따른다. 폴더: /tmp/sayo_audit/<티커>/ (packet.json, 기준 final.json, 후보 light_final.json). 결과: score_<1|2>.json".
   - `python3 sayo.py audit record <티커>` → `db/sayo/quality.json`에 점수·판정 일치 기록, 갱신 팀 정책 `db/sayo/policy.json` 자동 결정(한 번이라도 95 미만·두 달 평균 97 미만·판정 다름 → '하나+검토', 두 달 연속 99 이상 → '하나'). **판정이 달랐으면** 그 종목을 네 명 결과로 바꿔 올린다: `/tmp/sayo_audit/<티커>/`의 packet·opinion·final을 `/tmp/sayo/<티커>/`로 복사 → `python3 sayo.py write <티커>` → 커밋.
2. **결과 채점 요약**(`db/sayo/grades.json` summary — 매일 Actions가 씀): 팀(넷·하나)별·판정별 20일 적중%, 평균 SPY 대비, '놓침'(기다려요인데 매수가에 안 닿고 +5% 넘게 감) 수.
3. **재평가 표시 점검**: 한 달 동안 `data/sayo/flags.json`에 표시가 난 수, 그 뒤 다시 판정해 실제로 판정이 바뀐 비율(이력 비교), 표시 없이 ATR 2배 넘게 움직인 종목(놓친 사건). 놓친 사건이 있으면 `sayo.py` 맨 위 기준값(BIG_WORDS·TGT_MOVE·REC_MOVE·DEC_MOVE·VALID_TD)을 고치고 까닭을 quality.json `changes`에 남긴다. 표시가 너무 잦아 바뀐 비율이 20% 아래면 기준을 조금 올린다.
4. **빈틈 메우기**: 채점자 notes와 기록의 `checks.warnings`에서 두 번 넘게 나온 빈틈을 `prompts/sayo.md` '점검 항목'에 한 줄로 더한다(지울 때는 세 달 동안 안 나왔을 때만).
5. **분기 확인**(3·6·9·12월): 20일 채점이 30건 넘으면 팀별 적중을 비교해, 하나가 넷보다 10%p 넘게 낮으면 보고에 '갱신도 네 명으로 돌릴지 선생님 판단 필요'를 적는다(정책을 혼자 바꾸지 않음).

## 2-2. 미너비니 SEPA·시장 꼭지/바닥 비중 다시 고르기 (선생님 지시 2026-11-26 "하나의 지표나 스타일로 간주하고, 비중이나 가중치 같은 것들을 시뮬레이션으로 확인해서 최적의 효과")
- `cd chart/tools && python3 sepa_test.py /tmp/chart_px /tmp/chart_month --apply` (약 35분, Bash run_in_background로 돌리고 확인). 2007~ 신호 단독 성적, 2012~ 표본 밖 모델 비교(기존 86개 vs + 미너비니), SEPA 점수를 따로 섞는 비중 w(앞 기간 고르고 뒤 기간 확인), 시장 노출 최소값(앞 기간 샤프 최고)을 다시 계산해 `db/sepa_validation.json`에 쓰고 권고를 `db/sepa_policy.json`에 적용한다(`use_in_model`·`blend_w`·`expo_floor`).
- `use_in_model`이 바뀌었으면(미너비니 특징을 넣었다 뺐다) 이번 달 모델 재학습(1단계 monthly.py)이 이미 그 전 정책으로 돌았으니, 정책이 바뀐 경우에만 `python3 retrain_sepa.py /tmp/chart_month/ds_sepa.pkl /tmp/chart_month`로 다시 학습하고 `engine.py /tmp/chart_px`로 전 종목 다시 계산한다(이름은 retrain_sepa지만 정책대로 특징을 고른다).
- 화면 '꼭지 경고·바닥 확인' 설명 숫자(구간별 그 뒤 20거래일 S&P 500: −5% 넘게 빠진 비율·올라 있던 비율)를 다시 센다: `python3 turn_stats.py /tmp/chart_px /tmp/chart_month/ds_sepa.pkl` → `data/turn_stats.json`.
- `blend_w`는 지금 화면·판정에 쓰지 않는다(0이 최선이었음) — 0보다 커지면 보고에 적고 선생님께 반영 여부를 묻는다.
- 보고서에 한 단락: 템플릿 8/8·VCP 셋업·돌파의 20일 적중과 시장 대비, 모델 비교 AUC, 고른 w·최소 노출과 그 성적(연수익·최대 낙폭·샤프).

## 2-3. 오늘의 TOP10 기록 점검 (선생님 지시 2026-11-26 "매일 기록 남기고 db에 넣고 … 얼마나 신뢰할 수 있는지 직관적으로")
- 2-2가 만든 그 달 표본 밖 예측으로 모의 기록을 다시 만든다: `cd chart/tools && python3 top10_hist.py sim /tmp/chart_px /tmp/chart_month/wf_all.pkl 3` → `db/top10/sim.json`, `data/top10_hist.json`(달력·성적 요약). 실제 기록(`db/top10/{날짜}.json`)과 성적은 매일 Actions가 쌓는다.
- TOP10 규칙(판정 매수·분할매수, 상승 추세/조정, RSI 70 미만, 1차 매수가 + ATR 1배, 최대 10개)은 **자동으로 바꾸지 않는다**. 실제 기록 20거래일 채점이 60건 넘게 쌓인 뒤, 실제와 모의 모두 20일 시장 대비 적중이 50% 아래로 석 달 이어지면 바꿀 후보(RSI 기준·ATR 배수 등 한 번에 하나)를 모의로 시험해 보고에 적고 선생님께 묻는다.
- 보고서에 한 단락: 실제 기록 일수·고른 종목 수·5·20거래일 시장 대비 적중과 평균, 모의 3년 적중·평균·해마다.

## 2-4. 검증된 보조 신호(xsig) 월간 회차 (석스님 2026-12-13 "1달에 한번 새로운 방법을 능동적으로 찾아 백테스트, 좋으면 자동 반영" — 규칙 `XSIG.md`)
1. **후보 찾기**: Claude가 트레이딩뷰 에디터 픽(https://kr.tradingview.com/scripts/editors-picks/) 새 글·이번 달 논문(2단계)에서 가격·거래량만으로 계산되는 후보를 고르고, 따로 GPT 아스트라 6.3에 `core/agents/tasks/req/<날짜>-gpt-xsig-scout.json`(to gpt, "model": "gpt-6.3-astra")으로 독립 선정을 맡긴다. 의뢰문에 우리 원자료 경로만 적는다(허브 `chart/XSIG.md`·`chart/data/xsig_registry.json`·`chart/db/tvpicks/`, 공동 풀 `/srv/seoks/data/prices/bars`, 드라이브 `AI/Seoks App`) — 애매한 외부 검색 금지. 등록부에 이미 있는 것(기각 포함, 재등록 시점 전)은 빼고 합쳐 **최대 5개**.
2. 새 수식은 `tools/tvpicks.py`에 `ind_<이름>`로 넣고 `python3 tools/tests/tvpicks_lookahead.py`로 미래 값 안 쓰는지 본다.
3. **사전 등록** `db/xsig/prereg/<YYYY-MM>.json`(형식 XSIG.md 4절) → 커밋·푸시 **먼저**. 결과를 본 뒤 고치지 않는다.
4. 관문·채점은 서버가 밤에 코드로 돈다(`xsig_gate.py`·`xsig_track.py`, 실행기 작업 chart-xsig-monthly). 다음 날 `db/xsig/gate/<YYYY-MM>.json`·`db/xsig/track/<YYYY-MM>.json`을 읽는다.
5. `live.ready`인 신호가 있으면 GPT(agent-tasks)·Fable(서브에이전트 model "fable")에 검토를 받아 `core/council/<날짜>-xsig-<id>/`에 남기고 `python3 tools/xsig_track.py --promote <id> --review <경로들>`. 화면 꼬리표가 생기므로 PC·모바일 스크린샷으로 확인한다.
6. 보고서 한 단락: 후보·통과·기각(까닭), 그림자 실시간 성적, 올림·내림, 누적 검정 수.

## 3. 월간 보고서
`db/reviews/month-{YYYY-MM}.md`: 시총 상위 100 구성 변화(들어온·나간 종목과 순위, 없으면 '변화 없음'), 모델 교체 여부와 성적(전체·최근 3년·최근 1년 AUC, 10단계 적중률), 각도별 비중 변화, 요즘 잘 맞는 지표 상위 5개와 안 맞게 된 지표, 판정자 A·B·C·D·모델의 한 달 성적과 새 가중치, 새로 반영한 논문·기법, **사요? 마요? 품질 점검(그림자 비교 점수·판정 일치·갱신 팀 정책, 결과 채점 요약, 재평가 표시 점검, 고친 기준·점검 항목)**, **미너비니 SEPA 비중(2-2: 모델 특징 사용 여부·섞는 비중·노출 최소값과 성적)**, **오늘의 TOP10 기록(2-3: 실제·모의 적중과 평균)**.

## 4. 올리기·기록
- 구성·모델이 바뀐 경우 monthly.py가 이미 전 종목을 다시 계산했다. 2단계에서 새 기법을 채택해 모델이 또 바뀌었을 때만 `python3 engine.py /tmp/chart_px`를 다시 돌린다(AI 판정은 보존됨).
- `git pull --rebase` → 커밋("차트: 월간 재조정 {YYYY-MM}") → 푸시 → 실제 주소 확인.
- 프로젝트 도구가 있으면 `claude/ta-db/월간검토/{YYYY-MM}.md`를 쓰고, 새 논문이 있으면 `claude/ta-db/핵심_논문.md`에 같은 형식으로 더한다.
- SendUserMessage 700자 이내: 시총 상위 100 구성 변화(들어온·나간 종목, 없으면 '변화 없음'), 모델 교체 여부와 이유(전체·최근 3년·최근 1년 AUC, 10단계 적중률), 각도별 비중 변화, 요즘 잘 맞는 지표 상위 5개와 안 맞게 된 지표, 판정자 A·B·C·D와 모델의 성적·새 가중치, 새 논문·기법과 시험 결과, 사요? 마요? 품질(그림자 비교 점수·판정 일치·갱신 팀 정책·네 명 vs 한 명 20일 적중), 실패하거나 건너뛴 것. 끝에 "차트 수치만으로 본 참고 판단이며 투자 권유가 아닙니다" 한 줄.
- 프로젝트 도구가 있으면 `claude/ta-db/사요_품질.md`에 이번 달 한 단락(점수·정책·채점 요약·고친 것)을 더한다.

## 과최적화를 막는 원칙(바꾸지 않음)
- 모든 비교는 표본 밖(걷어가기) 성적으로만 한다. 한 달 성적만 보고 공식을 바꾸지 않는다.
- 새 특징은 한 달에 최대 3개까지만 시험한다(여러 번 시험할수록 우연히 좋아 보이는 것이 생김).
- 판정자 가중치는 채점 60건 전에는 1로 둔다.

## 측정 (선생님 지시 2026-11-28 — `core/ops/README.md`, 1차 보고 12/5)
작업의 **마지막 단계**에서 허브 저장소 맨 위에서: 하위 일꾼마다 완료 알림의 `subagent_tokens`(또는 `total_tokens`)·`tool_uses`·`duration_ms`로 `python3 core/tools/runlog.py add picker monthly "<역할|모델|토큰|도구수|밀리초>" …`, 주 세션 한 줄 `python3 core/tools/runlog.py run picker monthly --start HH:MM --end HH:MM --edition 자동`(주 세션 토큰은 재는 길이 없음 — 추측 숫자 금지). API로 한 몫은 `chart/db/api/runs/`에 이미 남는다. 그 밖의 외부 API(GPT·Gemini·Finviz·힉스필드)를 불렀으면 `runlog.py api picker <서비스> …`. `core/ops/run_log.jsonl`을 함께 커밋.
