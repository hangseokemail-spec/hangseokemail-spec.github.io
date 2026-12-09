<!-- 일감 20261209-council-brain-gem-m2n · gemini · 모델 agy:gemini-pro-orchestrator-neon · 2026-12-09T16:33:59+09:00 → 2026-12-09T16:38:12+09:00 -->
# 협의체 뇌 로직 — gem-m2 (네온 — 석스님 16:19)

### 실무 사례 조사 요약 및 바로 옮길 5가지

헤지펀드·뉴스 분석사·금융 연구의 실무 방법은 “많이 퍼진 뉴스를 요약”하는 것이 아니라 **처음 나온 비일상적 신호를 시점 왜곡 없이 저장하고, 공급망·사건 연구로 선행성을 검증하며, 과적합과 메아리를 통계적으로 차단**하는 데 집중된다.

| 분야 | 실무·연구 핵심 기법 (출처) | 이 체계에 바로 옮길 5가지 |
|---|---|---|
| 뉴스 새로움·관련도 | RavenPack `ENS`/`RELEVANCE` ([RavenPack](https://www.ravenpack.com)), 직전 10건 유사도 반전 ([Tetlock, 2011](https://doi.org/10.1093/rfs/hhq141)), 재조합 뉴스 반전 ([Fedyk & Hodson, 2023](https://doi.org/10.1016/j.jfineco.2023.04.008)), 뉴스 엔트로피 ([Glasserman et al., 2023](https://arxiv.org/abs/2309.05560)) | **① 반(反)바이럴·최초성·엔트로피 점수**: 최초 보도·언어 이탈도에 가점, 복제·재조합·고확산에 감점 |
| 지식 그래프·기억 | 이중 시간축 그래프 ([Zep/Graphiti, 2025](https://arxiv.org/abs/2501.13956)), 4대 공급망 관계 ([FactSet Revere](https://www.factset.com), [Bloomberg SPLC](https://www.bloomberg.com)), 고객→공급사 선행 ([Cohen & Frazzini, 2008](https://doi.org/10.1111/j.1540-6261.2008.01379.x)) | **② 이중 시간축(Bi-Temporal) 점 저장소**: 현실 시각과 인지 시각을 분리해 덮어쓰기 없이 무효화·시점 조회 |
| 사건 연구 | 시장 모형 기반 누적 비정상 수익률 $CAR$ 검정 ([MacKinlay, 1997](https://www.jstor.org/stable/2729691)), 수익률 지도학습 텍스트 ([Ke, Kelly & Xiu, 2019](https://www.nber.org/papers/w26186)) | **③ 경량 공급망 그래프 + $CAR$·선점 시간 자동 채점**: 세 축 기업·현물·수출을 4관계로 잇고 사건 후 $CAR$ 측정 |
| 대체 자료 검증 | 시점 정합성(PIT)·Purged+Embargo CV·CUSUM ([López de Prado, 2018](https://ssrn.com/abstract=2460551)), 시행 횟수 보정 DSR ([Bailey & López de Prado, 2014](https://doi.org/10.3905/jpm.2014.40.5.094)) | **④ Purged+Embargo·DSR·CUSUM 검증 관문**: 빠른 트랙 과적합·정보 누수 차단 및 국면 전환 경보 |
| 메아리·붕괴 방지 | 재귀 생성 데이터 모델 붕괴 ([Shumailov et al., 2024](https://doi.org/10.1038/s41586-024-07566-y)), 소폭·빈번 확률 갱신 ([Mellers et al., 2015](https://doi.org/10.1177/1745691615577794)) | **⑤ 1차 원천 쿼터·AI 재귀 금지**: 1차 정량·공시·녹취 최소 비중 강제 및 독립 출처 중복 제거 |

---

### 1. 중요도 선정: 확산이 아니라 ‘선행성·선점’ 중심 점수

실무에서 [RavenPack](https://www.ravenpack.com)은 핵심 개체 중심도 `RELEVANCE=100`과 24시간 내 최초 보도 `ENS=100`의 교집합을 가장 깨끗한 신호로 쓴다. [Tetlock(2011)](https://doi.org/10.1093/rfs/hhq141)은 직전 10개 기사와 비슷한 진부한 뉴스가 개인 과잉반응 뒤 다음 주 반전됨을 보였고, [Fedyk & Hodson(2023)](https://doi.org/10.1016/j.jfineco.2023.04.008)은 여러 옛 기사를 짜깁기한 ‘재조합 뉴스’도 같은 반전을 낳음을 확인했다. 반면 [Glasserman & Mamaysky(2019)](https://doi.org/10.1017/S0022109019000127)와 [Glasserman, Mamaysky & Qin(2023)](https://arxiv.org/abs/2309.05560)은 과거 분포에서 벗어난 **비일상적 뉴스(높은 엔트로피)**가 합리적 무관심 때문에 수개월에 걸쳐 변동성과 수익률을 선행 예측함을 보였다.

* **자료 흐름**: 원문 수집(정량·공시·녹취·리포트·뉴스) → 코드로 임베딩·키워드 중복 제거(`신규성` 산출) → 세 축/살아 있는 고리 매칭 → 점수 계산 → 상위 후보만 Claude 소화 카드화.
* **점수 식 `[추정]`** (각 항목 $0\sim 1$ 정규화):
  $$I_i = (0.30 N_i + 0.25 L_i + 0.20 S_i + 0.15 T_i + 0.10 M_i) \times P_{\text{stale}}(i) \times P_{\text{crowd}}(i)$$
  * **새로움·엔트로피($N_i$) `[추정]`**: 직전 14일 동일 개체·주제 카드 상위 10건 대비 코사인 거리 $1 - \max(\text{sim})$과 24시간 내 최초 보도 여부(`ENS` 모사), 문구 재조합 감지(최대 3개 과거 카드 합집합 토큰 겹침률 $r_{\text{recomb}}$)를 결합: $N_i = (1 - \max(\text{sim})) \cdot (1 - 0.5 r_{\text{recomb}})$.
  * **판·고리 선행 관련도($L_i$) `[추정]`**: 살아 있는 3개 판·14개 고리 또는 ‘깨짐 조건’에 직결(1.0), 1홉 공급망·현물·수출 선행 지표(0.7), 일반 동향(0.2).
  * **출처 신뢰·독립성($S_i$) `[추정]`**: 1차 정량·공시·어닝콜 원문(1.0) > 긴 리포트·화자 명부 상위(0.8) > 일반 외신(0.5) > 2차 요약·SNS(0.2). 동일 원천(통신사 신디케이션)은 1건으로 묶음.
  * **꼬리 위험($T_i$) `[추정]`**: 기존 판의 기본 시나리오를 깨뜨리는 반증·제약·수율·가격 꺾임 언급 시 $1.0$, 아니면 $0.2$.
  * **시장 미반영 보너스($M_i$) `[추정]`**: 선행 신호는 ‘아직 주가에 다 안 녹았을 때’ 가치가 크므로, 당일 대상 섹터 $|AR_0| < 1\sigma$이면 $1.0$(미반영 선점), 이미 $|AR_0| \ge 2.5\sigma$ 급등락했으면 $0.3$(후행 추격 감점).
  * **진부·고확산 감점 `[추정]`**: 24시간 내 동일 사건 보도 매체 수 $c_i$가 주류 포화($c_i \ge 15$)이면서 가격 반응이 끝난 경우 $P_{\text{crowd}} = 0.6$, 소수 전문지·1차 자료 단독($c_i \le 3$)이면 $1.15$(상한 1.0 절삭 전 보너스). 직전 10건 유사도 $\ge 0.85$이면 $P_{\text{stale}} = 0.3$.
* **문턱 `[추정]`**: $I_i \ge 0.62$면 일간 후보 풀 진입; 단, $T_i = 1.0$이면서 $N_i \ge 0.6$이면 합산 점수와 무관하게 강제 통과(꼬리 위험 우회문).
* **결과 기반 가중치 학습 `[추정]`**: [Ke, Kelly & Xiu(2019)](https://www.nber.org/papers/w26186)의 수익률 지도학습 원리를 단순화해, 분기마다(최소 60건 누적 후, 1달 동결 이후) 5개 하위 점수를 설명변수로, 사후 중요도(4절)를 종속변수로 $L_2$ 정규화 로지스틱 회귀(리지)를 돌려 가중치를 1회 최대 $\pm 0.05$ 범위에서만 갱신한다.

---

### 2. 부호화·기억·다시 꺼내기: 이중 시간축과 단서 인출

정적 벡터 검색(RAG)은 시간이 지나 논리가 깨질 때 옛 사실과 새 사실이 섞인다. [Zep/Graphiti(2025)](https://arxiv.org/abs/2501.13956)는 **이중 시간축(bi-temporal)** 지식 그래프를 도입해 LongMemEval 정확도를 최대 18.5%p 높이고 지연을 약 90% 줄였다.

* **점 스키마(JSON/SQLite) `[추정]`**: `id`, `entity_ids[]`, `axis`(AI/반도체/보안), `claim_type`(관측/인과주장/반증), `direction`($+1/-1/0$), `numeric_value`, `source_id`, `source_tier`, `valid_at`(현실 발생 시각), `invalid_at`(현실 무효화 시각), `created_at`(시스템 인지 시각, PIT 기준), `expired_at`(시스템 상 폐기 시각), `novelty`, `spread_count_at_pick`, `strength`($w_t$), `stage`(단기/장기/보관함), `embedding`.
* **단기·장기 이원 구조 및 감쇠·강화 규칙 `[추정]`**:
  * **단기 흔적 버퍼**(상한 30, 하루 신규 최대 7): 기본 감쇠는 기존 $\tau=10$일 대신 **발표·관측 횟수 기준**을 병행한다. 일간 자료는 $w_t = w_0 e^{-\Delta t / 10}$, 월간(대만 매출·수출)·분기(어닝콜) 자료는 발표 주기 1회당 $e^{-0.35}$ 감쇠(거시·실적 발표 사이의 부당한 망각 방지).
  * **강화**: 다른 날($\Delta t \ge 2$일) **독립 출처**가 같은 방향 주장을 내면 $w \leftarrow \min(1.0, w + 0.25)$; 1차 정량(현물·수출·재무)이 같은 방향 $1\sigma$ 이상 움직이면 $+0.35$.
  * **공고화(단기 → 장기)**: $w \ge 0.75$ AND 독립 출처 $\ge 2$ AND 야간 정량/사건 시험(3절) 통과 시 장기 고리 사전으로 승격. $w < 0.20$이면 삭제하지 않고 `보관함`으로 이동(`expired_at` 기록, 재등장 시 승격 문턱 $0.75 \to 0.45$로 완화).
* **단서 기반 인출(Cue-Based Retrieval) `[추정]`**: [Zep(2025)](https://arxiv.org/abs/2501.13956)의 하이브리드 검색을 그대로 옮겨, 새 점 $q$가 들어올 때 코드가 ① 벡터 유사도($\ge 0.78$), ② 동일 개체·공급망 1~2홉 그래프 거리($\le 2$), ③ 반대 방향(`direction` 부호 반대) 조건으로 **보관함 포함** 옛 기억 상위 5건을 자동 호출한다. 특히 ‘과거에 깨진 논리’나 ‘반대 근거’를 반드시 1건 이상 함께 꺼내 Claude에 넘긴다.

---

### 3. 선·면 구성: 공급망 그래프와 인과 관문

[Cohen & Frazzini(2008)](https://doi.org/10.1111/j.1540-6261.2008.01379.x)는 매출 10% 이상 주요 고객사의 주가 충격이 공급사 주가를 선행 예측함을 보였다(월 150bp 이상 초과수익). 실무에서는 [FactSet Revere](https://www.factset.com)가 기업 간 관계를 **고객·공급사·파트너·경쟁사** 4범주·13하위유형과 매출 비중으로 구조화하고, [Bloomberg SPLC](https://www.bloomberg.com)가 다단계(Tier-1/2) 충격 전파를 추적한다.

* **선(고리) 후보 생성 3경로 `[추정]`**:
  1. **구조 그래프 경로**: 세 축 핵심 기업·품목(현물 DDR5·대만 월매출·관세청 품목·빅테크 설비투자)을 4관계(고객/공급/대체/거시선행)로 매핑한 경량 그래프에서 1~2홉 인접 쌍을 후보 생성.
  2. **텍스트 인과 추출**: Claude가 긴 리포트·어닝콜에서 `원인(X) → 결과(Y), 예상 시차(k주), 반증 조건` 삼중항을 추출(동일 기전 2회 이상 등장 시 후보화).
  3. **사건 연구 경로**: [MacKinlay(1997)](https://www.jstor.org/stable/2729691)의 시장 모형 $AR_{it} = R_{it} - (\hat{\alpha}_i + \hat{\beta}_i R_{mt})$와 누적 비정상 수익률 $CAR_i(\tau_1,\tau_2)=\sum_{t=\tau_1}^{\tau_2} AR_{it}$을 사건 후 $[+1,+5]$, $[+1,+20]$거래일에 계산해 $t$-통계량 $|t| \ge 2.0$인 반복 사건을 후보화.
* **인과와 상관을 가르는 4중 문 `[추정]`**:
  1. **기전·맞수 명시**: 경제 기전 1문장 + 맞수 설명(교란 변수) 사전 등록.
  2. **시간 선행·PIT 확인**: 모든 지표는 `created_at`(실제 발표·입수 시각)으로 정렬해 후행 수정·미래 누수 제거.
  3. **Purged + Embargo 교차검증**: [López de Prado(2018)](https://ssrn.com/abstract=2460551) 방식대로 1·4·8주 시차 검증 시 레이블 구간이 겹치는 학습 표본을 제거(Purging)하고 테스트 직후 1개 시차 구간을 배제(Embargo)한 뒤 순위상관 $|\rho| \ge 0.20$과 전·후반 부호 일치 유지.
  4. **다중 검정 보정(DSR)**: [Bailey & López de Prado(2014)](https://doi.org/10.3905/jpm.2014.40.5.094)의 Deflated Sharpe Ratio 원리를 적용해, 주 2회 탐사로 누적된 전체 후보 시험 횟수 $N$을 장부에 기록하고 $N$이 커질수록 승격 문턱($t$-값)을 상향(예: $N=50$이면 단순 $1\sigma$ 대신 보정 $p < 0.05$ 통과 시만 그림자 편입).
* **면 구성과 수 제한 `[추정]`**: 판은 세 축당 1~2개(전체 상한 5개), 활성 고리는 전체 상한 20개(그림자 상한 10개)로 고정한다. 새 고리를 넣으려면 6주 이상 성과 최하위 고리를 보관함으로 내려야 하는 **고정 정원(1-in, 1-out)** 규칙을 적용한다.

---

### 4. 평가·강화·변화: 선점 시간·브라이어·국면 전환

의뢰인 추가 조건의 핵심은 **“남보다 먼저 봤는가(선점)”**와 **“실제로 중요해졌는가(사후 중요도)”**를 숫자로 채점하는 것이다.

* **점 채점(사후 중요도 & 선점 시간) `[추정]`**: 선정된 점 $i$의 포착 시각을 $t_{\text{pick}}$이라 할 때, 이후 20거래일 동안 아래를 자동 집계한다.
  * **사후 중요도($M_{\text{post}} \in \{0,1\}$)**: 20거래일 내 ① 관련 종목/섹터 $|CAR(1,20)| \ge 2\sigma$, ② 컨센서스(실적·목표가) 방향 일치 수정, ③ 관련 판의 정량 깨짐 조건 발동 중 1개 이상 발생 시 `1`.
  * **선점 시간($\Delta t_{\text{lead}}$)**: $\Delta t_{\text{lead}} = \min(t_{\text{mainstream}}, t_{\text{consensus}}, t_{\text{price}}) - t_{\text{pick}}$ (단, $t_{\text{mainstream}}$은 주류 보도량이 직전 30일 평균 $+3\sigma$ 돌파한 날, $t_{\text{price}}$는 누적 $|CAR|$이 $1.5\sigma$ 돌파한 날). $\Delta t_{\text{lead}} > 0$이면 **선점 성공**, $\le 0$이면 **후행 추격**.
  * **확산도별 코호트 비교**: 포착 시점 확산도를 `저확산(매체 ≤3)` vs `고확산(매체 ≥10)`으로 나눠 사후 중요도 적중률과 평균 $\Delta t_{\text{lead}}$를 매주 대조한다.
* **선·면·전체 채점**:
  * **선(고리)**: 켜짐 발동 후 등록 시차($k$주)의 방향 적중률과 평균 $CAR$. 6주 연속 음(-) 기여 시 강등.
  * **면(판)**: [Mellers, Tetlock et al.(2015)](https://doi.org/10.1177/1745691615577794)의 Good Judgment Project 규칙을 따라 확률 $p$는 새 증거가 들어올 때마다 소폭($\Delta p \le 0.15$)·빈번히 갱신하고, 확인일에 브라이어 점수 $BS = \frac{1}{K}\sum (p_k - o_k)^2$로 채점(30건 미만은 ‘참고’, 30건 이상부터 기준선 대비 기술 점수 $BSS = 1 - BS/BS_{\text{base}}$ 산출).
  * **체계 전체(놓침 장부)**: 관련 종목/섹터에서 $|CAR(1,5)| \ge 3\sigma$ 급변이 발생했는데 직전 15일 내 선정 점이 0건이면 ‘놓침’으로 기록하고, 원자료 영구 풀에서 역탐색해 어떤 필터가 탈락시켰는지 태그한다.
* **국면 전환 감지 `[추정]`**: [López de Prado(2018)](https://ssrn.com/abstract=2460551)의 대칭 CUSUM 필터($S_t^+ = \max(0, S_{t-1}^+ + e_t)$, $S_t^- = \min(0, S_{t-1}^- + e_t)$, $e_t$는 고리 예측 오차 또는 현물–실적 괴리)를 매일 계산한다. $|S_t| > h$($h = 3\sigma_{\text{60일}}$) 돌파 시 해당 판에 **국면 전환 의심** 플래그를 띄우고, 과거 1~2년 회귀 가중치를 반감시키며 반증·대안 가설 탐색 비중을 높인다.

---

### 5. 망각·편향·모델 붕괴 방어

[Shumailov et al.(2024, *Nature*)](https://doi.org/10.1038/s41586-024-07566-y)는 AI가 생성한 데이터를 재귀적으로 다시 소비·학습할수록 **분포의 꼬리(희귀·초기 변곡점 신호)가 가장 먼저 사라지는 모델 붕괴**를 증명했다. 뉴스 파이프라인에서도 AI 요약·2차 기사만 돌리면 초기 변곡점이 증발한다.

* **원천 쿼터(모델 붕괴 방지) `[추정]`**: 일간 후보 풀에서 **1차 원천(정량 수치·SEC 공시·어닝콜 원문·원본 리포트) 비중 $\ge 60\%$**를 강제하고, 이전 날 Claude가 생성한 브리프·요약 텍스트를 다음 날 점 추출 입력으로 재투입하는 것을 코드 레벨에서 금지한다.
* **메아리·재조합 차단**: 동일 통신사·신디케이션 기사는 URL/문장 지문(SimHash)으로 1건 병합하고, 직전 10건과 재조합 비율이 높은 기사($r_{\text{recomb}} \ge 0.7$)는 독립 출처 카운트에서 제외한다([Fedyk & Hodson, 2023](https://doi.org/10.1016/j.jfineco.2023.04.008)).
* **망각 방어(탐색 몫 & 역탐색)**: 매일 후보 중 **10%(최소 1건)**는 기존 판·고리와 연결되지 않았지만 엔트로피($N_i \ge 0.85$)가 최상위인 미분류 신호를 강제 할당한다(기존 틀의 사각지대 방어). ‘잊지 않는 목록’(신용 스프레드·자금시장·현물가)은 감쇠 하한 $w_{\min} = 0.35$를 고정한다.
* **과적합 방어**: 새 지표·고리 시험 시 모든 실패 시행 횟수 $N$을 지우지 않고 누적 보관해 DSR 계산에 강제 반영한다.

---

### 6. 사람에게 보여 주기: 겉모습 유지·내부 교체

의뢰인 조건대로 **일간지(화~토 07:00/08:30 KST, 전일 미국 장 마감 `16:00 EST / 06:00 KST` 이후 생성)·주간지(토)·자산관리 앱의 화면 구성·칸·알림 수는 일절 바꾸지 않는다.** 내부 로직만 교체해 기존 지면의 글감·우선순위·해석 구조를 바꾼다. 화면 문구에는 ‘점·선·면·엔트로피·CUSUM’ 같은 설계 개념어를 쓰지 않는다.

* **일간지(‘브리프’) 반영 규칙 `[추정]`**: 기존 핫이슈 8개 슬롯을 **① 깨짐·변곡 경보(최대 2, 해당일 없으면 일반 배정) ② 저확산 선행 포착(2~3) ③ 핵심 축 주요 변화(3~4)**로 내부 배정한다. 고리가 켜지거나 꺼진 날만 1면 기존 단락에 “무엇이 왜 달라졌는지” 1단락을 교체 삽입한다.
* **주간지(‘석코노미’) 반영 규칙 `[추정]`**: 기존 판 1장 지면의 순서를 **결론(지금 판단과 바뀐 점) → 근거(1차 숫자·공급망 흐름) → 반대(이 판단이 틀릴 조건·가장 강한 반론) → 다음에 볼 것(확인 날짜와 숫자 문턱)** 4단 고정 구조로 통일한다.

---

### 7. 구현 순서 및 1달 동결 검증 계획

* **역할 분리(월 $400 예산 준수)**:
  * **코드(토큰 0)**: PIT 이중 시간축 저장, SimHash·코사인 유사도·엔트로피 계산, `ENS`/확산도 집계, $CAR$·선점 시간·CUSUM·Purged CV·DSR 계산, 브라이어 채점, 놓침 장부 역탐색.
  * **Claude(판단·한국어 글)**: 문턱 통과 후보의 인과 주장/반증 추출, 맞수 가설 검토, 기존 지면용 한국어 해석 작성.
* **첫 4주 구현 순서 `[추정]`**:
  * **1주차**: 이중 시간축 스키마 적용, SimHash·직전 10건 유사도·확산도 집계 코드 구현(점수식 1차 배포, 기존 출력 병행 기록).
  * **2주차**: 세 축 경량 공급망 그래프(4관계) 구축, $CAR$·선점 시간·놓침 장부 자동 채점 스크립트 완성.
  * **3주차**: Purged+Embargo CV·DSR(누적 $N$ 기록)·대칭 CUSUM 국면 전환 감지기를 빠른 트랙과 고리 사전에 연결.
  * **4주차**: 1차 원천 60% 쿼터·재귀 입력 차단·기존 지면 내부 배정 연결 완료 → **파라미터·가중치·프롬프트 버전 동결(Freeze v1.0) 선언**.
* **최소 1달(30일) 동결 검증틀 `[추정]`**:
  * **기준선(Baseline)**: 동결 직전 30일 기존 편집장 선정 기록 + 동결 기간 중 ‘고확산 상위 기사(매체 수 상위 20%)’ 대조군을 그림자 기록.
  * **측정 지표 & 1달 뒤 판정 문턱**:
    1. **선점 시간 중앙값($\text{median } \Delta t_{\text{lead}}$)**: $> +2$거래일(기준선 대비 $+1.5$거래일 이상 개선).
    2. **사후 중요도 정밀도($P(M_{\text{post}}=1)$)**: $\ge 35\%$ AND 기준선 대비 $+5\%p$ 이상.
    3. **저확산 vs 고확산 우위**: `저확산` 선정군의 사후 중요도 적중률 또는 평균 $\Delta t_{\text{lead}}$가 `고확산` 대조군보다 우위(양수 격차).
    4. **놓침률**: 세 축 $3\sigma$ 급변 사건 중 직전 15일 사전 포착 실패율 $\le 30\%$.
    5. **면 브라이어 점수**: 동결 기간 완료 건은 ‘참고’로 누적 기록(30건 도달 시점에 공식 판정).
  * **1달 뒤 판정 규칙**: ①~④ 중 3개 이상 통과 시 유지·미세 학습(1절 리지 회귀 개시), 2개 이하 통과 시 놓침 장부 원인 태그를 근거로 단 1회 구조 수정 후 재동결.
  * **동결 중 비상 중단 조건**: (a) 파이프라인 장애로 일간지 생성 실패 2일 연속, (b) 1차 원천 비중 $< 40\%$로 하락 또는 재귀 요약 오염 발견, (c) 세 축 핵심 지표 $3\sigma$ 이상 급변을 2회 연속 완전 누락, (d) Claude API 일 소진액이 월 예산 환산 130% 초과 시 즉시 중단·점검.
* **하지 말아야 할 것**: 동결 30일 중 하루 성과가 아쉽다고 가중치·문턱 수동 수정 금지; 새 탭·새 알림 추가 금지; 출처·시각(PIT) 없는 과거 소급 백테스트로 고리 승격 금지.

---

**가장 중요한 한 가지**: 이 체계의 성패를 가르는 단일 축은 **‘확산도(인기)’와 ‘선행성(선점)’을 의도적으로 분리해 채점하는 것**이다. 많이 보도된 기사는 이미 가격에 녹았거나([Tetlock, 2011](https://doi.org/10.1093/rfs/hhq141)) 재조합 잡음일 가능성이 크므로([Fedyk & Hodson, 2023](https://doi.org/10.1016/j.jfineco.2023.04.008)), 최초 보도·언어 이탈도·1차 정량에 가점을 주고 **선점 시간($\Delta t_{\text{lead}}$)과 저확산 대 고확산 성적표**로 1달간 동결 검증해야만 ‘실적보다 먼저 꺾이는 변곡점’을 실제로 잡는지 확인할 수 있다. `[추정]`

**이 설계의 가장 큰 위험**: **표본 부족에 따른 오판과 동결 기간의 국면 편향**이다. 1달(약 20~22거래일)은 일간 점 선정의 선점 시간과 저확산 우위를 1차 점검하기에는 충분하지만, 중기 고리(4~8주 시차)와 판의 브라이어 점수(30건 이상 필요)를 통계적으로 확정하기에는 짧다. `[추정]` 1달 동결 뒤 표본이 적은 지표까지 성급히 손대면 오히려 과적합을 부르므로, 1달 판정은 **점 선정(선점 시간·놓침률·저확산 우위)**에 한정하고 선·면의 가중치 수정은 누적 30건·분기 단위까지 미루는 절제가 필요하다.

---

## 출처
1. **RavenPack News Analytics** (상시 문서): Relevance Score 및 Event Novelty Score(ENS) 정의·필터링 기준 — https://www.ravenpack.com
2. **Paul C. Tetlock** (2011): *All the News That's Fit to Reprint: Do Investors React to Stale Information?*, The Review of Financial Studies — https://doi.org/10.1093/rfs/hhq141
3. **Anastassia Fedyk & James Hodson** (2023-07): *When Can the Market Identify Old News?*, Journal of Financial Economics, Vol. 149, Issue 1, pp. 92–113 — https://doi.org/10.1016/j.jfineco.2023.04.008
4. **Paul Glasserman & Harry Mamaysky** (2019): *Does Unusual News Forecast Market Stress?*, Journal of Financial and Quantitative Analysis, Vol. 54, Issue 5, pp. 1937–1974 — https://doi.org/10.1017/S0022109019000127
5. **Paul Glasserman, Harry Mamaysky & Jimmy Qin** (2023-09): *New News is Bad News*, arXiv:2309.05560 — https://arxiv.org/abs/2309.05560
6. **Preston Rasmussen et al. (Zep AI)** (2025-01): *Zep: A Temporal Knowledge Graph Architecture for Agent Memory*, arXiv:2501.13956 — https://arxiv.org/abs/2501.13956
7. **Lauren Cohen & Andrea Frazzini** (2008): *Economic Links and Predictable Returns*, The Journal of Finance, Vol. 63, No. 4, pp. 1977–2011 — https://doi.org/10.1111/j.1540-6261.2008.01379.x
8. **FactSet Research Systems** (상시 문서): FactSet Supply Chain Relationships (Revere) — https://www.factset.com
9. **Bloomberg L.P.** (상시 문서): Bloomberg Supply Chain Analysis (SPLC) — https://www.bloomberg.com
10. **A. Craig MacKinlay** (1997-03): *Event Studies in Economics and Finance*, Journal of Economic Literature, Vol. 35, No. 1, pp. 13–39 — https://www.jstor.org/stable/2729691
11. **Zheng Tracy Ke, Bryan T. Kelly & Dacheng Xiu** (2019-08): *Predicting Returns with Text Data*, NBER Working Paper No. 26186 — https://www.nber.org/papers/w26186
12. **David H. Bailey & Marcos López de Prado** (2014): *The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality*, The Journal of Portfolio Management, Vol. 40, No. 5, pp. 94–107 (SSRN 2460551) — https://doi.org/10.3905/jpm.2014.40.5.094 / https://ssrn.com/abstract=2460551
13. **Marcos López de Prado** (2018-02): *Advances in Financial Machine Learning*, Wiley (ISBN 978-1-119-48208-6; Purged K-Fold·Embargo·CUSUM 필터 및 구조적 단절 검정) — https://www.wiley.com
14. **Ilia Shumailov et al.** (2024-07): *AI models collapse when trained on recursively generated data*, Nature — https://doi.org/10.1038/s41586-024-07566-y
15. **Barbara Mellers, Philip Tetlock et al.** (2015-05): *Identifying and Cultivating Superforecasters as a Method of Improving Probabilistic Predictions*, Perspectives on Psychological Science, Vol. 10, Issue 3, pp. 267–281 — https://doi.org/10.1177/1745691615577794
