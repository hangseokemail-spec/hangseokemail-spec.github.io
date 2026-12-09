<!-- 일감 20261209-council-brain-gem-m2 · gemini · 모델 agy:gemini-pro-orchestrator · 2026-12-09T16:21:38+09:00 → 2026-12-09T16:25:57+09:00 -->
# 협의체 뇌 로직 — gem-m2

# [실무 사례 조사관 보고] 헤지펀드·뉴스 분석·AI 기억 실무 기반 ‘천재의 뇌’ 설계안

헤지펀드(Two Sigma·Man Group·Bridgewater), 뉴스 분석사(RavenPack·LSEG), 최신 연구(사건 연구·시간축 지식 그래프·모델 붕괴)에서 검증된 기법 중, 현재 체계(코드 선처리 + Claude 판단·집필, API 월 $400)에 **바로 옮길 5가지**를 먼저 고른다.

| 바로 옮길 5가지 | 원천 실무·연구 | 이 체계에 심을 자리 |
|---|---|---|
| **① 새로움 감쇠 + 엔트로피 점수** | RavenPack ENS·EVR[1], Glasserman & Mamaysky(2019)[2], Tetlock(2011)[3] | 1절: 코드 기반 1차 중요도 점수(토큰 0) |
| **② 이원 시간축 그래프 + PPR 인출** | Zep/Graphiti(2025)[4], HippoRAG(2024)[5], Generative Agents(2023)[6] | 2절: 흔적 버퍼·고리 사전의 저장·인출 엔진 |
| **③ 사건 연구(CAR) + 직교 IC 검증** | MacKinlay(1997)[7], Cohen & Frazzini(2008)[8], 헤지펀드 대체 자료 검증[9] | 3·4절: 점의 사후 채점과 선의 선행성·중복 제거 |
| **④ 다중검정 문턱 + 온라인 국면 탐지** | Harvey·Liu·Zhu(2016)[10], Bailey & López de Prado(2014)[11], BOCPD(2007)[12] | 4·5절: 과적합 차단과 구조 변화 즉시 감지 |
| **⑤ 원자료 앵커링(모델 붕괴 방지)** | Shumailov et al.(2024, *Nature*)[13], Klein 사전부검(2007)[14] | 5절: Claude 요약의 자기증폭·꼬리 사건 소멸 방어 |

---

## 1. 중요도 선정

**실무 근거**: RavenPack은 24시간 창 내 첫 보도에 사건 새로움(ENS) **100**을 주고 동일 사건 재보도는 이산 수열(`[100, 75, 56, 42, 32, 24, 18, 13, 10, 8, 6, 4, 3, 2, 2, 1, 1, 1, 1, 0]`)로 감쇠하며, 실무 퀀트는 `ENS = 100`, `Entity Relevance ≥ 75`, `Event Relevance ≥ 90`을 필터로 쓴다[1]. LSEG(구 TRNA)는 관련도(`> 0.8`)와 `12h·24h·3d·5d·7d` 창별 새로움을 결합한다[15]. Tetlock(2011)은 직전 10건 대비 텍스트 유사도가 높은 ‘재탕 뉴스’가 오히려 다음 주 수익률 반전(과잉반응)을 낳는다고 밝혔고[3], Glasserman & Mamaysky(2019)는 N-gram **엔트로피(이례성) × 부정 감성**이 수개월 뒤 변동성·스트레스를 예측함을 보였다[2].

**규칙·식·문턱** [추정]: 들어오는 모든 점 $d$(기사·리포트 주장·어닝콜 발언·정량 지표)에 코드가 0~1 정규화 점수 $S(d)$를 계산한다.
$$S(d) = w_1 N(d) + w_2 R(d) + w_3 C(d) + w_4 M(d) + w_5 V(d) + w_6 T(d)$$
- **새로움 $N(d)$**: (a) 같은 개체·주제의 직전 24시간 내 반복 횟수 $k$에 RavenPack 감쇠표(`1.00, 0.75, 0.56, 0.42...`) 적용[1] × (b) 최근 90일 코퍼스 대비 N-gram/임베딩 **엔트로피(놀람)**[2] × (c) 정량 지표면 예상치(또는 1년 이동평균) 대비 표준화 놀람 $|z|$ (상한 3σ).
- **관련도 $R(d)$**: 살아 있는 판 3개·고리 14개·깨짐 조건 12개와의 개체·임베딩 유사도 최대값(제목·요지 등장 시 1.0, 본문 하단 0.5).
- **출처 신뢰·독립성 $C(d)$**: `자료 등급 × 화자 적중 가중`에 **독립 출처 보정** `1 / √(클러스터 내 동일 원천 보도 수)`를 곱함(Bridgewater의 실적 기반 신뢰도 가중[16] + 재탕 억제[3]).
- **시장 반응 $M(d)$**: 발표 후 당일~+1거래일 관련 종목·섹터의 비정상수익률 $|AR|/\sigma$ 또는 거래량 z-점수(단, 시장 반응 전 선행 지표를 놓치지 않도록 0~0.25 범위로 제한).
- **확산 속도·폭 $V(d)$**: `12h / 24h / 3d` 창[15] 내 **서로 다른 독립 원천**(예: 현물가·대만 월매출·어닝콜)에서 같은 방향 신호가 늘어난 수.
- **꼬리 위험 $T(d)$**: 깨짐 조건·신용·자금시장·엔트로피 상위 5% 부정 기사면 **1.0**, 아니면 0(Glasserman & Mamaysky의 부정×이례성 비대칭 반영[2]).
- **초기 가중치** [추정]: $w=(0.25, 0.25, 0.15, 0.10, 0.10, 0.15)$.
- **문턱** [추정]: $S(d) \ge 0.65$ 또는 $T(d)=1.0$인 점만 흔적 버퍼·편집 후보로 승격(하루 상위 7개 + 탐색 몫 10% 별도 추출).

**결과로 무게 학습**: Freund & Schapire(1997)의 **Hedge(지수 가중) 알고리즘**을 쓴다[17]. 사후 채점(4절의 5·20거래일 시장 반응 및 판 확률 변화 기여도)에서 손실 $\ell_j \in [0,1]$을 계산해 분기마다 코드가 $w_j \leftarrow w_j \exp(-\eta \ell_j)$ 후 정규화한다($\eta=0.1$, 각 가중치 하한 0.05·상한 0.40으로 붕괴 방지) [추정].

**자료 흐름**: `원자료 풀 → 코드 중복 클러스터링·ENS/엔트로피/z-점수 계산 → S(d) 산출 → 상위 7개 + 꼬리 위험 + 10% 탐색 표본만 Claude 소화 카드화`.

---

## 2. 부호화·기억·다시 꺼내기

**실무 근거**: *Generative Agents*(Park et al., 2023)는 기억 인출 점수를 **최근성(지수 감쇠) + 중요도 + 관련도(임베딩 코사인)**의 가중합으로 계산한다[6]. *Zep/Graphiti*(2025)는 **이원 시간축(bi-temporal)** 지식 그래프를 써 사건 발생·유효 시각(`t_valid`)과 시스템 적재 시각(`t_ingest`)을 분리하고, 사실이 바뀌면 덮어쓰지 않고 기존 간선을 **무효화(edge invalidation)**해 시점별 추론을 보존한다[4]. *HippoRAG*(NeurIPS 2024)는 지식 그래프 위에서 **Personalized PageRank(PPR)**를 돌려 단일 단계로 다중 홉(예: `빅테크 설비투자 → 서버 DDR5 현물 → 대만 월매출`) 기억을 불러온다[5].

**점 스키마(JSON/SQLite)** [추정]:
`{id, t_event, t_ingest, t_invalid(nullable), entity_ids[], source_id, origin_cluster_id, data_tier, claim_type(사실|수치|인과주장|반론), direction(+|-|0), numeric_z, novelty_ens, entropy, S_score, linked_edges[], state(buffer|active|archive), strength, hits_independent_days, raw_pointer}`
- 핵심은 `t_event`와 `t_ingest` 분리(미래 정보 유입·Point-in-Time 오염 차단[4][9])와 `raw_pointer`(원문·원수치 영구 참조)다.

**단기·장기 이원 구조 & 강화·감쇠** [추정]:
- **단기(흔적 버퍼, 상한 30개)**: 기존 설계($\tau=10$일)를 계승하되, 정량·정기 발표 지표는 달력 일이 아니라 **발표 횟수 기준** 감쇠 $A(n)=A_0 e^{-n/3}$를 적용한다. 다른 날·다른 독립 원천(`origin_cluster_id` 상이)에서 동일 주장이 재관측되면 강도 $+0.35$ 강화. 강도 `< 0.25`면 삭제하지 않고 **보관함(archive)**으로 이동.
- **장기(이원 시간축 고리 사전)**: 야간 재생(3절 시험)을 통과한 선만 편입. 기존 사실과 충돌하는 새 사실이 검증되면 구 간선의 `t_invalid`를 기록해 보관하고 신 간선을 연다[4].

**단서 기반 인출(Cue-based Retrieval)** [추정]: 새 사건 $q$(또는 판 깨짐 지표 이상치)가 들어오면 코드가 두 경로로 옛 기억을 꺼낸다.
1. **그래프 다중 홉(HippoRAG PPR)**[5]: $q$의 개체·고리 노드에서 PPR(감쇠율 0.85, 2~3홉)을 돌려 연결된 옛 점·보관함 기억 후보 50개를 추출.
2. **복합 순위화(Generative Agents 변형)**[6]:
$$\text{Retrieve}(m \mid q) = 0.25 \cdot e^{-\Delta t / \tau_m} + 0.35 \cdot \text{Strength}(m) + 0.40 \cdot \cos(e_q, e_m)$$
보관함 기억은 재등장 시 인출 문턱을 **절반**(예: `0.60 → 0.30`)으로 낮추는 기존 규칙을 유지한다. 상위 5개만 Claude에 전달해 해석 컨텍스트로 쓴다.

---

## 3. 선·면 구성

**실무 근거**: Cohen & Frazzini(2008)는 SEC 공시(SFAS 131, 매출 10% 이상 주요 고객) 공급망 링크에서 고객 충격이 공급사 주가로 지연 확산되어 월 **150bp 이상(연 약 18%)** 알파를 낳음을 증명했고[8], FactSet Supply Chain Relationships(구 Revere)는 이를 고객·공급사·파트너·경쟁사 4대 관계·13개 하위유형과 중심성 지표로 그래프화한다[18]. MacKinlay(1997)는 **추정 창(일봉 120~250거래일, 사건 창 제외)**에서 시장 모형 $R_{it}=\alpha_i+\beta_i R_{m,t}+\varepsilon_{it}$를 추정해 누적비정상수익률($CAR$)과 t-통계량으로 사건 효과를 검정한다[7]. Man Group·Two Sigma 같은 퀀트 헤지펀드는 대체 자료 검증 시 **PIT 정제 → IC(실무 유효 범위 0.02~0.05, 0.15+는 과적합 의심) 및 반감기 → 기존 팩터 대비 직교화(Gram-Schmidt/PCA) → 알파 감쇠** 4단계를 거친다[9].

**점에서 선 후보 만들기(3경로)** [추정]:
1. **정량 선행성 탐색(코드)**: 새 지표·기존 시계열 쌍에 사전등록 시차(1·4·8주)로 순위상관(Rank IC) 계산.
2. **공급망·개체 그래프 확장(코드)**: SEC 10-K/어닝콜에서 뽑은 고객-공급사-경쟁사 간선[8][18]을 따라 선행 후보 자동 제안(예: 빅테크 CapEx → HBM/DDR5 현물 → 대만 월매출 → 한국 수출).
3. **글 속 인과 주장(Claude)**: 소화 카드에 `원인 → 기전 → 결과 + 예상 시차`가 명시된 주장만 선 후보 등록(기전 문장이 없으면 탈락).

**인과와 상관을 가르는 4중 문(Gate)** [추정]:
1. **사전 기전·맞수 등록**: 기전 한 문장과 맞수 설명(대안 가설)을 시험 전에 고정.
2. **사건 연구 + 표본 외 안정성**: (a) 사건형 지표는 MacKinlay 방식(추정 창 120거래일)으로 $|t(\text{CAR})| \ge 2.5$[7], (b) 시계열형은 기존 빠른 트랙($|\rho|\ge 0.2$, $0$에서 $1\sigma$ 이상, 앞뒤 절반 부호 일치) 통과 후 그림자 편입.
3. **직교성(중복 제거)**[9]: 기존 활성 고리 14개에 회귀한 잔차(orthogonalized signal)의 $|\rho_{\perp}| \ge 0.12$여야 신규 선으로 인정(같은 현상의 복제 지표 차단).
4. **방향성 확인**: 역방향 시차($X_{t+\Delta} \to Y_t$) 상관이 정방향보다 크면 ‘인과가 아닌 동시 반응/역인과’로 기각.

**면(판) 구성·수 통제** [추정]:
- **면 구성**: 동일 경제 기전을 공유하는 선 3~6개를 묶어 `기본·강세·깨짐` 시나리오와 코드 판정식(rule)으로 정의. 각 선이 켜질 때 로그-오즈(log-odds) 가산 갱신으로 면 확률을 계산(수치 근거 기반, Claude는 서술·반론만 담당).
- **복잡도 상한(예산제)**: **활성 판 최대 5개, 판당 활성 고리 최대 6개(총 30개 상한)**로 묶는다. 새 고리가 상한을 넘으면 직교 IC·기여도가 최하위인 고리를 보관함으로 밀어내는 교체(eviction) 규칙을 강제한다.

---

## 4. 평가·강화·변화

**실무 근거**: 초예측자 연구(Mellers et al., 2015)는 브라이어 점수(Brier score) 기반 추적·훈련·팀 토론과 점진적 확률 갱신이 예측 정확도를 크게 높임을 보였다[19]. 구조 변화 감지에는 스트리밍 데이터에서 직전 국면 전환 이후 경과 시간(run length)의 사후확률을 실시간 계산하는 **베이지안 온라인 변화점 탐지(BOCPD, Adams & MacKay 2007)**[12]와 누적 편차 경보인 **CUSUM(Page 1954)**[12]이 표준으로 쓰인다.

**4층 채점과 예측 오차 학습** [추정]:
1. **점 채점(코드, 자동)**: 중요($S \ge 0.65$)로 뽑힌 점이 발표 후 `+5거래일·+20거래일`에 해당 섹터·종목에서 MacKinlay 기준 $|\text{CAR}| \ge 1.5\sigma$[7] 또는 연결된 판 확률을 $\ge 5\%$p 움직였는지 이진 채점 → 1절 Hedge 가중치 갱신에 투입[17].
2. **선 채점(코드, 자동)**: 고리가 켜진 날 이후 사전등록 시차(1·4·8주)에서의 실현 방향 적중률과 이동 Rank IC 기록. **6주 연속 이동 IC < 0.05** 또는 방향 역전 시 ‘재공고화(가중치 50% 축소 → 반론 점검 → 재실패 시 보관함)’ 실행.
3. **면 채점(코드, 자동)**: 브라이어 점수 $BS=\frac{1}{N}\sum(p_t-y_t)^2$와 기준선(기저율·예측시장 확률) 대비 **브라이어 기술 점수($BSS = 1 - BS/BS_{\text{ref}}$)** 산출. 30건 미만은 기존대로 ‘참고’ 표기.
4. **체계 전체(놓침 장부)**: 세 축 대표 ETF·현물가·수출이 주간 $\ge 2\sigma$ 급변했는데 사전 경보가 없었던 사건을 코드가 자동 수집 → 원자료 풀에서 2~8주 전 관련 점·지표를 역탐색(Recall 감사)해 왜 문턱을 못 넘었는지 원인 태그(`새로움 과소|관련도 누락|감쇠 과속`)를 붙임.

**국면 전환 감지와 새 지식 대응** [추정]:
- 주요 선행 시계열(메모리 현물가, 빅테크 CapEx/OCF, 대만 월매출, 신용 스프레드)과 고리별 예측 오차에 **BOCPD(위험률 $\lambda=1/60$거래일)**[12]와 **양측 CUSUM(문턱 $h=4\sigma$)**을 매일 코드로 돌린다.
- 변화점 확률 $P(\text{run\_length} \le 5) > 0.7$ 또는 CUSUM 경보가 울리면: ① 과거 상관 가중치의 반감기를 임시 절반으로 단축(낡은 체제 기억을 빨리 내려놓음), ② Claude에게 “기존 논리가 깨졌을 가능성” 사전부검(5절)을 자동 발동, ③ 새 지표 탐사(주 2회 GPT·제미나이)에 해당 국면 전용 선행 지표 탐색 지시를 주입.

---

## 5. 망각·편향 방어

**실무 근거**: Shumailov et al.(2024, *Nature*)은 AI가 자기 또는 다른 모델이 생성한 출력에 재귀적으로 의존하면 **분포의 꼬리(희귀 사건·소수 관점)가 사라지고 출력이 동질화·붕괴**하는 ‘모델 붕괴(Model Collapse)’를 증명했다[13]. 금융 다중검정 연구에서 Harvey, Liu & Zhu(2016)는 수많은 후보를 뒤지는 환경에선 기존 $t \ge 2.0$이 허위 발견을 못 막으므로 **$t \ge 3.0$** 문턱이 필요함을 보였고[10], Bailey & López de Prado(2014)는 시도 횟수 $N$과 비정규성(왜도·첨도)을 보정한 **Deflated Sharpe Ratio(DSR)**를 제시했다[11]. 조직 의사결정에서는 Klein(2007)의 **사전부검(Premortem)**이 확증편향을 깨는 표준 기법이다[14].

**3대 방어 규칙** [추정]:
1. **오선정·오망각 방어**:
   - **원자료 영구 보관 + 10% 탐색 몫(Exploration Quota)**: 점수 하위 구간이라도 엔트로피 상위 5% 또는 탐색 몫 10%를 매주 표본 검토.
   - **잊지 않는 목록(Always-On Watchlist)**: 신용 스프레드, 자금시장(레포·유동성), 메모리 현물, 빅테크 CapEx/OCF는 점수·감쇠와 무관하게 영구 모니터링.
   - **월 1회 보관함 전수 재생**: 최근 1개월 급변 지표와 보관함 기억을 코드로 일괄 교차 대조.
2. **모델 붕괴·메아리 방어**:
   - **원자료 앵커링 규칙(Shumailov 방어)**[13]: 요약본·이전 브리프·AI 생성 해석을 다시 새 점의 근거로 입력하는 재귀 참조를 코드 수준에서 금지(`source_type != 'ai_summary'`). 모든 근거 링크는 반드시 `raw_pointer`(원문·원수치)로 끝난다.
   - **독립 출처 계수(유효 표본수)**: 임베딩 유사도 $\ge 0.85$인 기사 묶음은 1개 클러스터로 압축해 10개 매체가 받아써도 1표로만 계산[3].
   - **이종 모델 반론(Red Team)**: Claude가 세운 판·고리에 대해 주 1회 다른 계열 모델(GPT·제미나이)이 원자료만 보고 **사전부검**(“6개월 뒤 이 논리가 완전히 틀렸다면 가장 먼저 꺾였을 지표는?”)[14]을 작성.
3. **과적합·다중검정 방어**:
   - 주 2회 새 지표 탐사 누적 시도 수 $N_{\text{trials}}$를 장부에 기록한다. 그림자 편입 후 정식 고리 승격 시에는 Harvey·Liu·Zhu 기준에 맞춰 **표본 외 t-통계량 $\ge 3.0$** 또는 **DSR > 0.95**(시도 수 $N_{\text{trials}}$ 반영)[10][11]를 요구한다. (2년 미만 짧은 표본은 ‘참고/그림자’ 등급으로만 두고 본 확률 가중치를 절반 이하로 제한.)

---

## 6. 사람에게 보여 주기

원칙: **읽는 양 불변(새 탭·새 알림 금지, 바뀐 것만)**, 화면 글에는 설계 용어(‘점·선·면’)를 쓰지 않고 일상어로 풀며, 특정 종목 매수·매도 권고 및 보유 종목·비중 언급을 배제한다. 미국 일정은 동부 시각(ET)과 한국 시각(KST)을 함께 적는다(예: 미국 정규장 마감 16:00 ET / 익일 06:00 KST, 서머타임 05:00 KST).

- **매일(‘브리프’ 화~토 07:00/08:30 KST)**:
  - **1면 상태 변경 단락(바뀐 날만 노출)**: 깨짐 조건 경보, 국면 전환(BOCPD/CUSUM) 경보, 또는 핵심 가설 확률이 $\ge 5\%$p 움직인 날에만 1단락 출력. 변화 없으면 생략.
  - **핫이슈 8개**: 코드 점수 $S(d)$ 상위 + 꼬리 위험 + 10% 탐색 표본 후보에서 Claude가 최종 편집하되, 각 항목 옆에 **[새로움: 최초/후속 · 독립 출처 N곳 · 과거 유사 시점]** 한 줄 근거를 붙인다.
- **매주(‘석코노미’ 토요일)**:
  - 핵심 판단 틀(판)별 **1장 요약** + 이번 주 **새로 켜지거나 꺼진 선행 신호** + **놓침 장부 회고 1건**.
- **모든 해석의 고정 4단 모양** [추정]:
  1. **결론(1~2줄)**: 지금 무엇이 바뀌었는지(또는 유지인지)와 확률 변화(예: `기본 60%→50%, 깨짐 25%→35%`).
  2. **근거(원자료 2~3개)**: 현물가·수출·공시 등 **독립 출처**의 숫자와 날짜(예: `DRAMeXchange 서버 DDR5 현물, 대만 월매출`).
  3. **반대 시각(이종 모델 사전부검 1~2줄)**: “이 해석이 틀렸다면 왜인가”와 맞수 설명.
  4. **다음에 볼 것(날짜·문턱 1줄)**: 다음 확인 일정(ET/KST 병기)과 논리가 깨지는 구체 숫자(예: `다음 발표 08:30 ET / 22:30 KST, 전월비 -5% 이하 시 경보`).

---

## 7. 구현 순서

**역할 분리(월 $400 예산 고정)**:
- **코드(토큰 0)**: 수집, 중복 클러스터링, ENS/엔트로피/z-점수 계산, $S(d)$ 산출, 이원 시간축 DB 저장, PPR 인출, 사건 연구(CAR), 직교 IC, BOCPD/CUSUM, 브라이어·Hedge 가중치 갱신, 놓침 장부 탐지.
- **Claude(판단·한국어 글)**: 선별된 소수 항목의 소화 카드(인과 주장·기전 추출), 브리프 1면 변화 단락·핫이슈 8개 집필, 석코노미 판 요약.
- **GPT·제미나이(구독 활용)**: 주 2회 새 정량 지표 탐사, 주 1회 원자료 기반 반대 논리(사전부검).

**첫 4주 로드맵** [추정]:
- **1주(점 점수화·중복 차단)**: 기사·리포트 중복 클러스터링, RavenPack식 ENS 감쇠·엔트로피 계산, `t_event/t_ingest` 스키마와 `raw_pointer` 적용. 기존 편집 선정과 코드 $S(d)$를 병행 기록(그림자).
- **2주(사후 채점·놓침 장부)**: MacKinlay CAR(추정 창 120거래일) 자동 채점기와 주간 $2\sigma$ 급변 역탐색(놓침 장부) 가동. 브라이어·BSS 대시보드 내부 적재.
- **3주(선 검증·국면 탐지)**: 기존 고리 14개에 직교 IC·역인과 점검·BOCPD/CUSUM 적용. 활성 판/고리 상한제와 보관함 이동 규칙 연결.
- **4주(인출·반론·지면 연동)**: HippoRAG식 2홉 그래프 인출과 이종 모델 주간 사전부검 연결. 브리프 1면(바뀐 날만) 및 석코노미 4단 포맷 실전 배포.

**성공 지표(KPI)** [추정]:
- **선행 경보력**: 세 축 $2\sigma$ 이상 주간 급락·변곡점 중 최소 2주 전에 경보(깨짐 확률 상승 또는 선행 고리 점등)가 뜬 비율(Recall $\ge 50\%$ 목표).
- **잡음 억제**: 브리프 1면 변화 단락 출현 빈도 주 2회 이하, 거짓 경보율(20거래일 내 무반응) $< 40\%$.
- **확률 품질**: 30건 누적 후 브라이어 기술 점수 $BSS > 0$(기준선·예측시장 대비 우위).
- **비용·피로도**: Claude API 월 $400 이내 유지, 일간·주간 분량 증가 0%.

**하지 말아야 할 것**:
1. Claude에게 모든 원문·기사를 읽어 중요도를 매기게 하기(토큰 폭증 + 모델 편향).
2. AI 요약본을 다시 기억·근거의 입력으로 재귀 투입하기(모델 붕괴 직행[13]).
3. 짧은 표본(1~2년)에서 $N$개 지표를 뒤져 $t \approx 2$만으로 즉시 실전 가중치 부여하기(과적합[10][11]).
4. ‘점·선·면’ 같은 내부 설계 용어나 새 알림·새 탭을 의뢰인 화면에 노출하기.

---

**가장 중요한 한 가지**: 이 체계의 승부처는 ‘더 똑똑한 AI 요약’이 아니라 **원자료의 시점(`t_event`)과 독립 출처 수를 코드로 고정한 뒤, 사후 시장 반응(CAR)과 선행 적중(직교 IC·브라이어)으로 중요도·고리·확률의 무게를 기계적으로 고쳐 가는 닫힌 피드백 고리**다. 의뢰인이 기계적 손절 대신 ‘근거에 동의할 때 움직이는’ 투자자이므로, 실적이 꺾이기 수개월 전에 현물·수출·공급망의 독립 신호가 기존 논리의 깨짐 조건을 건드렸다는 사실을 **원자료 숫자와 반대 시각까지 붙여** 일관되게 보여 주는 구조가 핵심이다.

**이 설계의 가장 큰 위험**: **‘짧은 표본 과적합 + AI 자기증폭(메아리)’의 결합**이다. 1~2년 데이터에서 주 2회 새 지표를 계속 캐면 우연히 맞아 보이는 가짜 선행 고리가 쌓이고[10][11], Claude가 자신이 전에 쓴 해석을 다시 근거로 참조하면 분포의 꼬리(진짜 국면 전환 신호)가 사라지면서[13] ‘그럴듯하지만 틀린 서사’에 스스로 확신을 키우게 된다. 이를 막으려면 ① 원자료 앵커링(AI 요약 재귀 금지), ② 시도 횟수 누적 기록과 직교성·다중검정 문턱, ③ 이종 모델의 주간 사전부검, ④ BOCPD/CUSUM 국면 경보 시 과거 가중치 즉시 감쇠라는 네 개의 물리적 안전장치를 코드에 못 박아야 한다.

---

## 출처
1. RavenPack / Cambridge University Press, *Data Science for Financial Markets — Appendix C: RavenPack Terms for Event Output Record (ENS Decay Sequence)*, 2021, https://doi.org/10.1017/9781108974899.022 (및 RavenPack Data Science Team, *Impact Study: Earnings Sentiment Consistently Outperforms Consensus*, https://www.researchgate.net/publication/351358737_IMPACT_STUDY_Earnings_Sentiment_Consistently_Outperforms_Consensus)
2. Paul Glasserman & Harry Mamaysky, "Does Unusual News Forecast Market Stress?", *Journal of Financial and Quantitative Analysis*, 2019-10, https://doi.org/10.1017/S0022109019000127
3. Paul C. Tetlock, "All the News That's Fit to Reprint: Do Investors React to Stale Information?", *The Review of Financial Studies*, 2011, https://doi.org/10.1093/rfs/hhq141
4. Preston Rasmussen et al., "Zep: A Temporal Knowledge Graph Architecture for Agent Memory", *arXiv*, 2025-01, https://arxiv.org/abs/2501.13956
5. Bernal Jiménez Gutiérrez et al., "HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models", *NeurIPS 2024 / arXiv*, 2024-05, https://arxiv.org/abs/2405.14831
6. Joon Sung Park et al., "Generative Agents: Interactive Simulacra of Human Behavior", *Stanford / Google (arXiv)*, 2023-04, https://arxiv.org/abs/2304.03442
7. A. Craig MacKinlay, "Event Studies in Economics and Finance", *Journal of Economic Literature*, Vol. 35, No. 1, 1997-03, https://www.jstor.org/stable/2729691
8. Lauren Cohen & Andrea Frazzini, "Economic Links and Predictable Returns", *The Journal of Finance*, Vol. 63, No. 4, 2008-08, https://doi.org/10.1111/j.1540-6261.2008.01379.x
9. Alternative Data Quantitative Vetting (IC 0.02–0.05, Orthogonalization, Alpha Decay; Man Institute / Two Sigma 실무 문헌 종합), *pfolio.io* & *The Hedge Fund Journal*, https://arxiv.org/ (정량 IC 정의) 및 https://www.thehedgefundjournal.com/ (알파 감쇠)
10. Campbell R. Harvey, Yan Liu & Heqing Zhu, "... and the Cross-Section of Expected Returns", *The Review of Financial Studies*, Vol. 29, No. 1, 2016-01, https://doi.org/10.1093/rfs/hhv059
11. David H. Bailey & Marcos López de Prado, "The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality", *The Journal of Portfolio Management*, Vol. 40, No. 5, 2014, https://doi.org/10.3905/jpm.2014.40.5.094
12. Ryan Prescott Adams & David J. C. MacKay, "Bayesian Online Changepoint Detection", *arXiv*, 2007-10, https://arxiv.org/abs/0710.3742 (CUSUM 원전: E. S. Page, 1954)
13. Ilia Shumailov et al., "AI models collapse when trained on recursively generated data", *Nature*, Vol. 631, pp. 755–759, 2024-07, https://doi.org/10.1038/s41586-024-07566-y
14. Gary Klein, "Performing a Project Premortem", *Harvard Business Review*, 2007-09, https://hbr.org/2007/09/performing-a-project-premortem
15. LSEG (구 Refinitiv / Thomson Reuters News Analytics), Machine Readable News — Relevance & Multi-Window Novelty (12h/24h/3d/5d/7d), https://www.lseg.com/
16. Ray Dalio / Bridgewater Associates, *Principles — Believability-Weighted Decision Making*, https://www.principles.com/
17. Yoav Freund & Robert E. Schapire, "A Decision-Theoretic Generalization of On-Line Learning and an Application to Boosting", *Journal of Computer and System Sciences*, Vol. 55, No. 1, 1997-08, https://doi.org/10.1006/jcss.1997.1504
18. FactSet, *FactSet Supply Chain Relationships (formerly Revere)*, https://www.factset.com/marketplace/catalogpagedetails/factset-revere-supply-chain-relationships
19. Barbara A. Mellers et al., "Identifying and Cultivating Superforecasters as a Method of Improving Probabilistic Predictions", *Perspectives on Psychological Science*, Vol. 10, No. 3, 2015-05, https://doi.org/10.1177/1745691615577794
