# 월간 작업 (매달 첫 일요일 예약 「차트 판정 월간 재조정」이 이 문서대로 한다)

목표: 한 달 동안의 판정 전체를 돌아보고 판단 공식(모델)과 판정자 가중치를 다시 맞추며, 새 논문을 훑어 새 흐름을 반영한다. 찾은 것은 데이터베이스에 남겨 매번 다시 찾지 않는다.
규칙은 WEEKLY.md 0단계와 같다(저장소·패키지·한국어·커밋 신원).

## 1. 코드 단계 (약 25분)
```
cd chart/tools && python3 monthly.py /tmp/chart_px /tmp/chart_month
```
1. 종목 목록·시세 갱신, 20년 다각도 특징값 데이터셋 다시 만들기
2. 걷어가기 검증(해마다 과거로만 학습 → 다음 해 시험)으로 새 모델 성적 계산 → **채택 규칙**: 기존보다 전체 AUC가 0.003 넘게, 최근 3년 AUC가 0.005 넘게 낮지 않을 때만 교체. 결정은 `db/model_decisions.json`, 이전 모델 정보는 `db/model_history/`
3. alphalens로 지표별 예측력(IC) 전체·최근 12개월 → `db/indicator_ic.json` ('요즘 잘 맞는 지표')
4. 채점 결과로 판정자 A·B·C 가중치 조정(20일 채점 60건 이상일 때만, 0.7~1.3) → `db/weights.json`
5. OpenAlex에서 지난 확인일 이후 논문 후보 → `/tmp/chart_month/papers_new.json`

## 2. 논문 검토 (AI)
- `papers_new.json`을 읽고 차트(가격·거래량)만으로 쓸 수 있는 기술적 분석·모멘텀·반전·변동성·국면·차트 이미지 학습·LLM 판정 구조 관련 논문만 고른다. 필요하면 WebSearch로 원문 요약을 확인한다.
- 고른 논문마다 `{id, status: 채택|참고|기각, area, stance(+|−|±|방법론), finding(결론 한 문장), use(앱 활용 한 문장), test(채택이면 시험 방법)}`를 `/tmp/chart_month/papers_judged.json`에 쓰고 `python3 papers.py --add /tmp/chart_month/papers_judged.json`. 판정하지 않은 후보도 '검토함'으로 남아 다음 달에 다시 나오지 않는다.
- **채택**(차트로 계산 가능한 새 신호)이면: `features.py`의 FEATURES에 특징을 더하고(각도·화면 이름 포함), 데이터셋을 다시 만들어 `model.py`로 걷어가기 검증을 돌려 비교한다. 전체·최근 3년 AUC가 모두 나아질 때만 남기고, 아니면 되돌린 뒤 논문 status를 '참고(시험했으나 개선 없음)'로 바꾼다. 결과는 `db/ideas.json`에 `{date, paper, feature, before, after, kept}`로 남긴다.

## 3. 월간 보고서
`db/reviews/month-{YYYY-MM}.md`: 모델 교체 여부와 성적(전체·최근 3년·최근 1년 AUC, 10단계 적중률), 각도별 비중 변화, 요즘 잘 맞는 지표 상위 5개와 안 맞게 된 지표, 판정자 A·B·C·D·모델의 한 달 성적과 새 가중치, 새로 반영한 논문·기법.

## 4. 올리기·기록
- 모델이 바뀌었으면 `python3 engine.py /tmp/chart_px` 로 전 종목 다시 계산(AI 판정은 보존됨).
- `git pull --rebase` → 커밋("차트: 월간 재조정 {YYYY-MM}") → 푸시 → 실제 주소 확인.
- 프로젝트 도구가 있으면 `claude/ta-db/월간검토/{YYYY-MM}.md`를 쓰고, 새 논문이 있으면 `claude/ta-db/핵심_논문.md`에 같은 형식으로 더한다.
- SendUserMessage 다섯 줄 이내: 모델 교체 여부와 이유, 요즘 잘 맞는 지표, 판정자 성적, 새 논문·기법.

## 과최적화를 막는 원칙(바꾸지 않음)
- 모든 비교는 표본 밖(걷어가기) 성적으로만 한다. 한 달 성적만 보고 공식을 바꾸지 않는다.
- 새 특징은 한 달에 최대 3개까지만 시험한다(여러 번 시험할수록 우연히 좋아 보이는 것이 생김).
- 판정자 가중치는 채점 60건 전에는 1로 둔다.
