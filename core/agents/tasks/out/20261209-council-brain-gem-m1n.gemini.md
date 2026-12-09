<!-- 일감 20261209-council-brain-gem-m1n · gemini · 모델 agy:gemini-4-neon-xhigh · 2026-12-09T16:27:52+09:00 → 2026-12-09T16:33:56+09:00 -->
# 협의체 뇌 로직 — gem-m1 (네온 — 석스님 16:19)

# 뇌과학·학습 이론 기반 ‘선행 신호 기억·추론’ 내부 로직 설계안

## 0. 뇌 비유가 성능을 높이는 곳 vs 해치는 곳

생물학적 뇌를 그대로 모방하면 실패한다. [추정] 이 체계는 **계산 원리만 빌리고 생물학적 제약은 버려야** 선행성과 안정성을 함께 얻는다.

| 구분 | 구체 메커니즘 | 이 체계에서의 처리 |
|---|---|---|
| **도움이 되는 곳 (도입)** | **상보 학습(CLS)**(McClelland et al., 1995-07; Kumaran et al., 2016-07), **정밀도 가중 예측 오차**(Rao & Ballard, 1999-01; Friston, 2010-02), **U자형 스키마(SLIMM)**(van Kesteren et al., 2012-04), **우선순위 재생(EVB)**(Mattar & Daw, 2018-11), **재공고화·잠재 원인 분기**(Gershman et al., 2017-03), **저장·인출 강도 분리**(Bjork & Bjork, 2020-12) | 빠른 완충(버퍼)과 느린 장기 구조(고리·판)를 분리해 과적합을 막고, 이미 아는 뉴스는 억제하며, 깨짐·국면 전환 신호만 정밀하게 올린다. |
| **해로운 곳 (폐기)** | **대사 한계에 따른 원본 망각·재구성**, **편도체식 자극·바이럴 편향**, **단순 동시발화(헤비안) 강화** | 원자료는 영구 보존(디스크는 뇌와 달리 싸다). 바이럴·조회수는 가점이 아니라 **선점 감점**으로 뒤집고, 동시 상관은 통계적 인과 관문으로 대체한다. |

---

## 1. 중요도 선정: 바이럴 억압과 선행·선점 우선주의

예측 부호화에서 이미 예측한 반복 자극은 감쇠(반복 억제)되고, **신뢰할 수 있는 출처에서 나온 예측 오차**만 상위로 전달된다(Rao & Ballard, 1999-01; Friston, 2010-02). 금융 뉴스 실증에서도 재탕 뉴스(stale news)는 단기 과민반응 뒤 되돌림을 부르는 반면(Tetlock, 2011-05), 비일상적 언어·새 정보(unusual news)가 시장 스트레스를 선행한다(Glasserman & Mamaysky, 2019-10).

### 자료 흐름
`원자료 풀(정량·리포트·어닝콜·뉴스)` → `코드 1차 정규화·원천 클러스터링` → `중요도 점수 S(x) 산출(토큰 0)` → `상위 25~30건만 Claude 의미 판정` → `기존 브리프 8슬롯·흔적 버퍼 투입`

### 규칙·식·문턱
새 점 $x$의 선행 중요도 $S(x) \in [0, 1.5]$는 다음과 같이 정의한다 `[추정: 초기 가중치·문턱은 1달 동결용 기준값]`.

$$S(x) = \pi_s \cdot \big(w_1 U + w_2 R + w_3 L + w_4 E\big) + w_5 T$$

1. **출처 정밀도 $\pi_s \in [0.2, 1.0]$**: 원자료 1차 정량(현물가·관세청 10일 잠정치·대만 월매출·SEC 공시) `1.0`, 어닝콜 경영진 직접 발언 `0.9`, 1차 긴 리포트·명부 상위 화자 `0.8`, 일반 기사 `0.5`, 2차 요약·SNS `0.2` `[추정]`. 무작위 잡음에 주의가 쏠리는 ‘시끄러운 TV’ 함정을 막는다(Gottlieb et al., 2013-11).
2. **예측 오차·새로움 $U \in [0,1]$**: 정량 데이터는 직전 12개월 계절조정 분포 대비 표준화 오차 $\min(|z|/3, 1)$, 텍스트는 최근 14일 클러스터 임베딩 대비 최소 코사인 거리와 베이지안 놀람(기존 판 분포 대비 정보량 변화; Itti & Baldi, 2009-05).
3. **스키마 관련성 $R \in [0, 1.5]$ (SLIMM U자형)**: 활성 판(3개)·고리(14개)의 기전과 강하게 **일치**하거나 정면 **반증(깨짐 조건)**할 때만 고점, 무관한 중간 잡음은 `0`(van Kesteren et al., 2012-04). 특히 **깨짐·반증 신호에 1.5배 비대칭 가중**: $R = \max(R_{\text{일치}},\, 1.5\,R_{\text{반증}})$ `[추정]`.
4. **선행 계층 $L \in [0,1]$**: 현물가·수주·설비투자 계획·공급망 잠정치 `1.0`, 어닝콜 가이던스·톤 변화 `0.8`, 애널리스트 추정치 초동 수정 `0.7`, 분기 확정 실적·사후 해설 `0.25` `[추정]`.
5. **선점도·반(反)바이럴 $E \in [0,1]$**: 동일 사건 클러스터의 24시간 내 주류 매체 보도 건수 $N_{\text{main}}$과 직전 2거래일 관련 지표 이미 반영률 $P_{\text{priced}} \in [0,1]$이 클수록 감점한다.
   $$E(x) = \frac{1 - 0.5\,P_{\text{priced}}}{1 + \ln(1 + N_{\text{main}})}$$
   따라서 바이럴 기사($N_{\text{main}}=30$)는 저확산 1차 신호($N_{\text{main}}=1$) 대비 $E$가 약 4분의 1로 깎인다 `[추정]`.
6. **복측 주의 인터럽트(꼬리 위험) $T \in \{0, 1\}$**: 하향식(목표 지향) 스키마 밖이라도 신용스프레드·단기자금·대형 규제·지정학 충격이 $2.5\sigma$를 넘으면 복측 주의망(circuit-breaker)처럼 $S(x)$와 무관하게 강제 진입한다(Corbetta & Shulman, 2002-03).
7. **초기 가중치·문턱**: $(w_1, w_2, w_3, w_4, w_5) = (0.25, 0.30, 0.25, 0.20, 0.50)$, 흔적 버퍼 진입 문턱 $S(x) \ge 0.55$ `[추정]`.

### 무게의 결과 기반 학습
1달 동결 종료 후, 매월 오프라인 재생에서만 가중치를 갱신한다. 사후 라벨 $y_x \in \{0,1\}$은 **“선점 시간 $\ge +3$거래일 AND 사후 중요도 충족(4절 정의)”**으로 두고, 유효 표본 $n \ge 50$건 이상 모였을 때만 L2 정규화 로지스틱 회귀(또는 지수 가중치 갱신)로 $w_1 \dots w_4$를 이동폭 $|\Delta w_j| \le 0.05$/월로 제한해 조정한다 `[추정]`.

---

## 2. 부호화·기억·다시 꺼내기: CLS와 이중 강도 기억

### 점의 부호화 스키마
원자료는 영구 저장하고, 각 점 레코드는 다음 필드를 가진다: `point_id`, `source_lineage_hash`(원천 계보), `ts_utc`(발행·수집 시각), `layer_L`(선행 계층), `claim_triplet(원인, 방향, 시차k)`, `schema_links(판/고리 ID)`, `pe_z`(예측 오차), `spread_t0`($N_{\text{main},0}$), `price_react_t0`, `SS`(저장 강도), `RS`(인출 강도), `status(active|archived)`.

### 단기·장기 이원 구조 및 강화·감쇠 규칙
- **단기(해마 — 흔적 버퍼)**: 신규 일일 상한 7개, 활성 상한 30개. 기존 초안의 단순 지수 감쇠($\tau=10$일) 대신 **ACT-R 멱법칙 기저활성**(Anderson & Schooler, 1991-11)과 **Bjork 이중 강도**(Bjork & Bjork, 2020-12)를 결합한다.
  $$RS_i(t) = \ln\!\left(\sum_{k=1}^{m} I_k \cdot \max(\Delta t_k, 1)^{-0.5}\right)$$
  여기서 $\Delta t_k$는 $k$번째 관측 후 경과 일수(또는 발표 회차 수), $I_k \in \{0,1\}$는 **간격·독립성 필터**다: **원천 계보가 다르고 직전 관측과 최소 3일 이상 간격**일 때만 $I_k=1$이다(같은 날 10개 매체 도배는 $I_k=0$).
- **간격 강화 규칙(Spacing Effect)**: 인출 강도 $RS$가 낮아진 시점에 독립 출처로 다시 관측되면 저장 강도 $SS$가 크게 오른다(Cepeda et al., 2006-05; Bjork & Bjork, 2020-12):
  $$\Delta SS_i = 0.35 \cdot I_k \cdot \big(1 - \sigma(RS_i)\big) \quad [\text{추정}]$$
  $SS$는 감소하지 않는다. $RS_i < -1.0$이면 버퍼에서 **보관함**으로 내리되 $SS_i$를 보존해, 재등장 시 진입 문턱을 $0.55 \times \max(0.5, 1 - 0.25\,SS_i)$로 자동 하향한다 `[추정]`.
- **장기(신피질 — 고리 사전·면 장부)**: 구조화된 인과·시차 규칙만 저장한다. 기존 스키마에 강하게 부합하는 1차 정량 변화는 빠른 통합 경로로 48시간 내 판 확률 점검에 반영한다(Tse et al., 2007-04-06).

### 단서 기반 인출(Cue-Based Retrieval)
새 점이 들어오면 코드가 3중 색인으로 과거 기억(활성+보관함)을 꺼낸다:
1. **구조 단서**: 동일 공급망·지표 계열·판/고리 ID 일치 상위 5건.
2. **반증·불완전 단서**: 의미 임베딩 유사도 $\ge 0.78$이면서 **방향 부호가 반대**인 과거 점 상위 3건(재공고화 촉발용 불완전·충돌 단서; Sinclair & Barense, 2019-10).
3. **상태 유사 단서**: 현재 핵심 상태 벡터(현물 4주 변화율, 설비투자/영업현금흐름, SKEW, 수출 잠정치)와 코사인 유사도가 가장 높은 과거 국면의 보관함 기억 상위 3건.

### 공고화(밤 수면 재생)
매일 미국 정규장 마감(16:00 EST / 다음 날 06:00 KST) 직후인 **16:30 EST(06:30 KST)**에 코드 배치가 수면 재생을 실행한다. 단순 최신순이 아니라 Mattar & Daw(2018-11)의 **기대 갱신 가치(EVB = Gain × Need)**와 우선순위 경험 재생(PER; Schaul et al., 2015-11)을 따른다.
$$\text{EVB}(i) = \underbrace{|\Delta P_{\text{판}}(i)|}_{\text{Gain: 판 확률 변화폭}} \times \underbrace{f_{\text{4주}}(i)}_{\text{Need: 향후 4주 이벤트 빈도}}$$
상위 15개 흔적과 무작위 탐색 2개(10%)를 추출해 1~2년 정량 시계열과 교차 검증하고, 통과한 흔적만 장기 고리 후보로 승격한다.

---

## 3. 선·면 구성: 상관에서 인과로, 가지치기로 상한 유지

### 선(고리) 후보 생성 3경로
1. **정량 시차 스캔**: 신규·기존 정량 지표와 3축 목표 시계열 간 사전등록 시차 $k \in \{1, 4, 8\}$주 순위상관 계산.
2. **텍스트 인과 추출**: 어닝콜·1차 리포트에서 `A → (k주 뒤) B` 주장이 독립 출처 $\ge 2$곳, 3일 이상 간격으로 반복될 때 후보 등록.
3. **사건 연구(Event Study)**: 특정 점 유형 발생 직후 1·4·8주 누적 비정상 변화 분포 산출.

### 인과와 상관을 가르는 4중 관문
단순 동시발화(헤비안 강화)로 생기는 허위 상관을 막기 위해 아래 4개를 모두 통과해야 장기 고리에 들어간다.
1. **기전·맞수 필수**: 인과 기전 1문장 + 대안(맞수) 설명 1문장.
2. **시간 선행성**: 사전등록 시차 $k \ge 1$주에서 유의해야 하며, 동시상관($k=0$)만 높으면 탈락.
3. **표본 분할·다중검정 보정**: 기존 빠른 트랙($|\rho| \ge 0.2$, $1\sigma$ 이상, 전·후반기 부호 일치)에 더해 **거시 공통요인(금리·시장지수) 통제 잔차**에서도 유지되고, 동시 탐색 후보 수 $M$에 대해 Benjamini-Hochberg FDR $q \le 0.10$을 통과해야 한다(다중검정 과적합 보정 원리; Bailey & López de Prado, 2014-09) `[추정]`.
4. **6주 그림자 시험**: 전향적(out-of-sample) 6주 추적 통과 후 정식 편입.

### 면(판) 구성과 시냅스 가지치기(수량 상한)
면(판)은 `핵심 질문 + 선행 고리(3~6개) + 명시적 깨짐 규칙 + 맞수 틀 + 시나리오(기본/강세/깨짐) 확률`로 묶는다. 무한 팽창을 막기 위해 **활성 판 상한 5개(현재 3개 유지), 판당 고리 상한 6개(전체 활성 고리 상한 25개)**를 둔다 `[추정]`. 상한 도달 시 새 고리는 기존 최저 EVB 또는 최근 6주 방향 적중률 $< 45\%$인 고리를 보관함으로 강등해야만 편입된다.

---

## 4. 평가·강화·변화: 선점 시간 중심 채점과 국면 분기

### 4층 채점 틀
1. **점(선정) 채점 — 선점 시간과 확산군 대조(핵심)**:
   - **주류 인식 시점 $t_{\text{crowd}}$**: (a) 주류 뉴스 일보도량이 직전 30일 중앙값의 3배 돌파, (b) 애널리스트 컨센서스 수정 집중일, (c) 관련 지표·섹터 $2\sigma$ 가격 반응일 중 **가장 빠른 날**(코드 자동 산출).
   - **선점 시간**: $\Delta t_{\text{preempt}} = t_{\text{crowd}} - t_{\text{pick}}$ (거래일). 양수면 선점, 0 이하면 후행.
   - **사후 중요도 $M_{\text{post}} \in \{0,1\}$**: 선정 후 $H \in \{14, 30, 60\}$일 내 (i) 목표 지표/섹터 누적 이동 $|\Delta| \ge 1.5\sigma$, (ii) 해당 판 확률 변동 $|\Delta P| \ge 0.10$, (iii) 주요 기업 어닝콜 핵심 의제화 중 1개 이상 충족 시 `1` `[추정]`.
   - **저확산 vs 고확산 성적 비교**: 매월 선정 시점 $N_{\text{main},0}$ 하위 50%(저확산)와 상위 50%(고확산)로 2분해해 **평균 $\Delta t_{\text{preempt}}$·사후 중요도 정밀도·거짓경보율**을 나란히 비교한다.
2. **선(고리) 채점**: 켜짐 신호 발생 후 시차 $k$주 방향 적중률, 거짓켜짐률.
3. **면(판) 채점**: 브라이어 점수 $BS = \frac{1}{N}\sum(p_i - o_i)^2$(Brier, 1950-01) 및 기준선(기저율·직전 확률 유지) 대비 기술 점수 $BSS = 1 - BS/BS_{\text{ref}}$. 30건 미만은 ‘참고’ 유지.
4. **체계 전체(놓침 장부)**: 3축 관련 지표·섹터에서 2주 내 $|\Delta| \ge 2\sigma$ 급변이 일어났을 때, 3~21일 전 원자료 풀에는 있었으나 미선정된 선행 신호 비율(**선행 놓침률**).

### 예측 오차 학습·재공고화·국면 전환 대응
환경 변동성이 커지면 학습률을 높이고 안정기엔 낮추는 베이지안 적응 학습률(Behrens et al., 2007-09; Nassar et al., 2010-09-15)과 잠재 원인 기반 재공고화 규칙(Sinclair & Barense, 2019-10; Gershman et al., 2017-03-15)을 적용한다 `[추정: 구간 문턱]`:
- **$|\text{PE}| < 1\sigma$**: 기존 고리 유지(단순 재인출로 덮어쓰기 금지).
- **$1\sigma \le |\text{PE}| < 2.5\sigma$ (연속 2회)**: **재공고화(수정)** — 고리의 시차·문턱·신뢰도만 갱신(학습률 $\alpha_t \in [0.05, 0.25]$).
- **$|\text{PE}| \ge 2.5\sigma$ 또는 깨짐 규칙 충족 + 고리 2개 이상 동시 위배**: **새 잠재 원인(국면 전환) 분기** — 과거 호황기 고리를 지워 오염시키지 않고 ‘국면 A’로 보관한 채 ‘국면 B(피크아웃/전환)’ 스키마를 새로 열어 확률을 이동시킨다.

---

## 5. 망각·편향 방어

- **잘못 잊음 방어**: 원자료 영구 보존, 2σ 이상 사건 뒤 3~21일 전 탈락 점을 역탐색하는 **놓침 장부**, 하루 1건 스키마 외 고비일상도·저확산 1차 자료를 버퍼에 넣는 **탐색 몫 10%**, 월 1회 전수 수면 재생, 신용·자금·현물 핵심 지표의 **절대 망각 금지($RS$ 하한 고정)**.
- **원천·모델 메아리 방어**: 통신사 원문 1건의 다중 받아쓰기를 `source_lineage_hash`로 1건 처리(강화 중복 차단). 주 1~2회 구독 중인 GPT·제미나이에 **Claude의 현재 판 결론을 반박하는 1차 정량 근거만** 별도 탐색시켜 동일 모델 확증 메아리를 끊는다.
- **과적합 방어**: 고리 사전등록, 다중검정 FDR 보정, 파라미터 5개 이내 제한, 1달 동결 규율.

---

## 6. 사람에게 보여 주기: 겉모습 불변, 내부 의미만 교체

**일간지 ‘브리프’(화~토 07:00/08:30 KST), 주간지 ‘석코노미’(토), 자산관리·실적 레이더의 레이아웃·탭·알림은 일절 바꾸지 않는다.** 내부 로직이 기존 슬롯의 글감 선정·순서·해석만 바꾼다. 화면 문장에는 ‘점·선·면’ 같은 설계 용어를 쓰지 않는다.

- **브리프 8개 이슈 내부 배분**: 선행·저확산 고정밀 신호 **최소 5개** + 깨짐 경고/꼬리위험 **1개**(없으면 선행 신호로 대체) + 시장 화제(단, **“이미 주류에 알려진 재료”** 표시) **최대 2개** `[추정]`.
- **변화 기반 출력**: 주요 논리나 선행 지표에 유의한 변화가 없으면 1면 요약은 “기존 판단 변화 없음” 1줄로 끝낸다.
- **4단 고정 해석 구조**(근거에 동의해야 행동하는 의뢰인 맞춤):
  1. **결론**: 오늘 기존 생각이 어떻게 바뀌었는가 한 줄.
  2. **선행 근거**: 뒤늦은 실적이나 화제 기사가 아닌 1차 숫자·발언과 과거 시차 2~3개.
  3. **반대 시각**: 이 신호가 착시일 수 있는 맞수 설명 1~2개.
  4. **다음 확인 관문**: 구체 날짜·수치(예: “다음 주 관세청 10일 잠정치가 X 미만이면 기존 가정 재검토”) — 의뢰인이 핵심 깨짐 기준을 잊지 않게 주기적으로 대조시키는 인간 대상 간격 효과 적용.

---

## 7. 구현 순서 및 1달 동결·평가 규율

### 역할 분담(월 Claude $400 이내)
- **코드(토큰 0, 80%+)**: 원천 중복 클러스터링, $N_{\text{main}}$ 집계, $S(x)$ 점수화, ACT-R/Bjork 강도 갱신, 3중 단서 인출, EVB 밤 재생, 시차·FDR 검증, 선점 시간·사후 중요도·브라이어 자동 채점.
- **Claude(판단·한국어 글쓰기만)**: 1차 통과 상위 25~30건의 인과 추출·스키마 충돌 판정·기존 지면용 4단 해석 작성.
- **GPT·제미나이(구독)**: 주 2회 신규 선행지표 탐사 + 주 1회 교차 반론 생성.

### 첫 4주 실행 순서
1. **1주차**: 원천 계보 해시·확산도($N_{\text{main}}$) 계측·점 스키마·$S(x)$ 계산 코드 구축(섀도 로깅).
2. **2주차**: ACT-R+Bjork 버퍼·보관함, 3중 단서 인출, 16:30 EST(06:30 KST) EVB 밤 재생 파이프라인 구축.
3. **3주차**: 최근 6~12개월 원자료 후향 재생으로 기존 편집 선정의 기준선(평균 선점 시간·사후 중요도·놓침률) 산출 및 4단 해석을 기존 지면 파이프라인에 무변경 연동.
4. **4주차**: 내부 로직 전환 후 **최소 1달(30~35일, 거래일 20~25일) 완전 동결** 개시(가중치·문턱·프롬프트 수정 금지).

### 1달 동결 측정 지표·판정 규칙·비상 중단 조건
*한계 명시(모르는 것)*: 1달(거래일 20~25일)은 거시 국면 전환 표본과 60일 사후 중요도 완결 표본이 부족하므로, **판(면)의 브라이어 우열이나 최적 가중치는 1달 만에 알 수 없다.** 따라서 1달 판정은 **선정 품질(14~30일 창)·선점 우위·놓침 방어**에 한정한다.

| 지표 | 기준선 | 1달 뒤 통과 문턱 `[추정]` |
|---|---|---|
| 평균 선점 시간($\overline{\Delta t_{\text{preempt}}}$) | 전환 전 4주 기존 편집 로직 | 기준선 대비 **+2거래일 이상** AND **$\ge +3$거래일** |
| 사후 중요도 정밀도(14~30일 창) | 기존 편집 로직 | 기준선 대비 **+5%p 이상** (또는 동등 이상 + 선점 우위) |
| 저확산 vs 고확산 선정 격차 | 내부 2분해 비교 | 저확산군 선점 시간 **$\ge +3$일 우위**, 정밀도 격차 $\ge -3\%p$ |
| 선행 놓침률(2σ 사건) | 기존 편집 로직 | 기준선 대비 감소 (**목표 $\le 25\%$**) |
| 운영 제약 | 월 $400 / 기존 분량 | API **$\le \$400$/월**, 지면 증가 **0%** |

- **1달 뒤 판정 규칙**: 핵심 지표 4개 중 **3개 이상 통과 + 놓침률 악화 없음**이면 유지 후 1회 소폭 가중치 학습($|\Delta w| \le 0.05$) 뒤 재동결; 선점은 늘었으나 정밀도가 하락하면 $\pi_s$ 하향 조정 후 재동결; 선점·정밀도·놓침률 모두 미달이면 기존 로직 원복 및 놓침 장부 해부.
- **동결 중 비상 중단 조건(즉시 정지·개입)**: (1) 핵심 선행 피드(현물·관세청·시세·어닝콜) 48시간 이상 누락 또는 중복 클러스터링 실패로 동일 사건이 일간 슬롯 50% 이상 점유, (2) 3축 핵심 지표 $3\sigma$ 급변이나 신용·자금시장 꼬리위험을 24시간 내 브리프 상단에 포착 실패, (3) Claude 일일 비용이 월 예산 일할의 3배를 2일 연속 초과하거나 비공개 정보·내부 설계 용어가 공개 화면에 노출.
- **하지 말아야 할 것**: 동결 기간 중 직감에 의한 수시 튜닝, 조회수·바이럴을 중요도 가점으로 복원, 30건 미만 표본의 공격적 재학습, 새 탭·새 알림 추가, 원자료 삭제.

---

**가장 중요한 한 가지**: 이 체계의 성패는 정교한 AI 요약이 아니라 **선정 식에서 바이럴(확산)을 선점 페널티로 뒤집고, 그 결과를 `주류 인식 시점 − 우리 선정 시점`(선점 시간)으로 1달간 흔들리지 않고 채점하는 규율**에 달려 있다. 뇌과학이 주는 진짜 가치는 화려한 은유가 아니라, 이미 예측한 소음을 억제하고 스키마를 깨는 저확산 1차 예측 오차만 통과시키는 정보 필터 구조다.

**이 설계의 가장 큰 위험**: **‘초기 잡음(저확산 헛신호)’과 ‘진짜 선행 신호’의 경계를 1달 표본만으로 오판하는 것**이다. 반바이럴 가중치($E$)가 지나치게 크면 시장이 영영 무시할 변방 잡음만 브리프에 채워 의뢰인의 신뢰를 잃고(거짓경보 과다), 반대로 스키마 일치($R_{\text{일치}}$)에 치우치면 올해 겪은 것처럼 기존 논리가 조용히 깨질 때 초기 균열을 놓친다. 이 위험을 막는 유일한 장치는 1달 동결 기간의 저확산 vs 고확산 정밀도 대조표와 놓침 장부의 냉정한 사후 부검뿐이다.

---

## 출처
- Anderson, J. R., & Schooler, L. J. (1991-11). *Reflections of the environment in memory*. Psychological Science. https://doi.org/10.1111/j.1467-9280.1991.tb00174.x
- Bailey, D. H., & López de Prado, M. (2014-09). *The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting, and Non-Normality*. The Journal of Portfolio Management. https://doi.org/10.3905/jpm.2014.40.5.094
- Behrens, T. E. J., Woolrich, M. W., Walton, M. E., & Rushworth, M. F. S. (2007-09). *Learning the value of information in an uncertain world*. Nature Neuroscience. https://doi.org/10.1038/nn1954
- Bjork, R. A., & Bjork, E. L. (2020-12). *Desirable Difficulties in Theory and Practice*. Journal of Applied Research in Memory and Cognition. https://doi.org/10.1016/j.jarmac.2020.09.003
- Brier, G. W. (1950-01). *Verification of forecasts expressed in terms of probability*. Monthly Weather Review. https://doi.org/10.1175/1520-0493(1950)078<0001:VOFEIT>2.0.CO;2
- Cepeda, N. J., Pashler, H., Vul, E., Wixted, J. T., & Rohrer, D. (2006-05). *Distributed practice in verbal recall tasks: A review and quantitative synthesis*. Psychological Bulletin. https://doi.org/10.1037/0033-2909.132.3.354
- Corbetta, M., & Shulman, G. L. (2002-03). *Control of goal-directed and stimulus-driven attention in the brain*. Nature Reviews Neuroscience. https://doi.org/10.1038/nrn755
- Friston, K. (2010-02). *The free-energy principle: a unified brain theory?* Nature Reviews Neuroscience. https://doi.org/10.1038/nrn2787
- Gershman, S. J., Monfils, M.-H., Norman, K. A., & Niv, Y. (2017-03-15). *The computational nature of memory modification*. eLife. https://doi.org/10.7554/eLife.23763
- Glasserman, P., & Mamaysky, H. (2019-10). *Does Unusual News Forecast Market Stress?* Journal of Financial and Quantitative Analysis. https://doi.org/10.1017/S0022109019000127
- Gottlieb, J., Oudeyer, P.-Y., Lopes, M., & Baranes, A. (2013-11). *Information-seeking, curiosity, and attention: computational and neural mechanisms*. Trends in Cognitive Sciences. https://doi.org/10.1016/j.tics.2013.09.001
- Itti, L., & Baldi, P. (2009-05). *Bayesian surprise attracts human attention*. Vision Research. https://doi.org/10.1016/j.visres.2008.09.007
- Kumaran, D., Hassabis, D., & McClelland, J. L. (2016-07). *What Learning Systems do Intelligent Agents Need? Complementary Learning Systems Theory Updated*. Trends in Cognitive Sciences. https://doi.org/10.1016/j.tics.2016.05.004
- Mattar, M. G., & Daw, N. D. (2018-11). *Prioritized memory access explains planning and hippocampal replay*. Nature Neuroscience. https://doi.org/10.1038/s41593-018-0232-z
- McClelland, J. L., McNaughton, B. L., & O'Reilly, R. C. (1995-07). *Why there are complementary learning systems in the hippocampus and neocortex*. Psychological Review. https://doi.org/10.1037/0033-295X.102.3.419
- Nassar, M. R., Wilson, R. C., Heasly, B., & Gold, J. I. (2010-09-15). *An approximately Bayesian delta-rule model explains the dynamics of belief updating in a changing environment*. The Journal of Neuroscience. https://doi.org/10.1523/JNEUROSCI.0822-10.2010
- Rao, R. P. N., & Ballard, D. H. (1999-01). *Predictive coding in the visual cortex: a functional interpretation of some extra-classical receptive-field effects*. Nature Neuroscience. https://doi.org/10.1038/4580
- Schaul, T., Quan, J., Antonoglou, I., & Silver, D. (2015-11). *Prioritized Experience Replay*. arXiv / ICLR 2016. https://arxiv.org/abs/1511.05952
- Sinclair, A. H., & Barense, M. D. (2019-10). *Prediction Error and Memory Reactivation: How Incomplete Reminders Drive Reconsolidation*. Trends in Neurosciences. https://doi.org/10.1016/j.tins.2019.08.007
- Tetlock, P. C. (2011-05). *All the News That's Fit to Reprint: Do Investors React to Stale Information?* The Review of Financial Studies. https://doi.org/10.1093/rfs/hhq141
- Tse, D., Langston, R. F., Kakeyama, M., Bethus, I., Spooner, P. A., Wood, E. R., Witter, M. P., & Morris, R. G. M. (2007-04-06). *Schemas and Memory Consolidation*. Science. https://doi.org/10.1126/science.1135935
- van Kesteren, M. T. R., Ruiter, D. J., Fernández, G., & Henson, R. N. (2012-04). *How schema and novelty augment memory formation*. Trends in Neurosciences. https://doi.org/10.1016/j.tins.2012.02.001
