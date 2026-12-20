<!-- 일감 20261220-brain-review · gemini · 모델 agy:gemini-4-neon-high · 2026-12-20T17:38:55+09:00 → 2026-12-20T17:43:57+09:00 · cli-now -->
# AI 뇌 구조 최종 점검

원자료 저장소(`hangseokemail-spec/hangseokemail-spec.github.io`)를 받아오는 중입니다. 완료되는 대로 지정된 문서와 코드를 점검하겠습니다.
## 1. 한 줄 결론

지금 구조는 **'조용한 기사를 먼저 고르는 정교한 편집 선별기'**로서는 완성도가 높지만, 석스님이 원하는 **'세상을 분류하고 유사 과거를 꺼내 조건부 예측을 학습하는 AI 뇌'**로서는 **에피소드 기억 층·비가격 지식 공급원·1년 내 학습 가능한 표본 설계**가 비어 있어 핵심 목표(G0~G4)가 아직 작동하지 않는다.

---

## 2. G0~G6 점검표 (및 `final.md` 6절 평가)

| 항목 | 판정 | 까닭 (파일·줄 근거) | 구체적 대안 (무엇을 · 어디에 · 언제) |
|---|---|---|---|
| **G0** 세상 분류·새 지식 생성 | **안 된다** | ① 판이 3개(`F-mem-cycle`·`F-ai-capex`·`F-kr-flow`)로 고정([lines.json:4-12](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/lines.json#L4-L12)), `groups()`가 이 안의 일간 계열 1~5개끼리만 짝지어 반도체·지수 동행 쌍만 양산([memory.py:300-313](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/memory.py#L300-L313), [diag.json:27-57](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/memory/diag.json#L27-L57)). ② **숨은 코드 버그**: [memory.py:1132-1158](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/memory.py#L1132-L1158)의 `universe(limit=1500)`가 `series/*.csv`를 먼저 채운 뒤 `out[:1500]`으로 잘라 `krx` 1,393개가 `px:*`를 통째로 밀어냄([diag.json:5-25](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/memory/diag.json#L5-L25) `daily120: 5`, `explore: 0`). ③ `long.json` 14개 전부 수동(`origin: hand`), 카드 `lead` 1/297장, `scan_scout` 0([diag.json:103-111](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/memory/diag.json#L103-L111)). ④ [final.md:133](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/council/2026-12-09-brain/final.md#L133)의 면 후보 자동 군집화 코드 미구현. | **① `universe()` 층화 복구**: `krx` 독점을 막고 원천별 쿼터(거시·실물·글로벌 ETF·섹터·개별주)로 재구성([memory.py](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/memory.py), **지금 즉시 버그 수정**).<br>**② 2층 도메인 분류 신설**: 기존 3축 외 거시·유동성·신용·에너지/전력·지정학·소비/고용 등 6~8개 상위 도메인(`core/thesis/domains.json`)을 두고 하위 면을 동적 생성(**동결 중 설계, 1/17 뒤 적용**). |
| **G1** 새 사실의 빠른 의미 수용 | **일부** | ① `L_link`는 동결 중 실전 미사용([final.md:26](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/council/2026-12-09-brain/final.md#L26)), 297장 중 `hits_from_to` 0이라([diag.json:103-108](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/memory/diag.json#L103-L108)) 대부분 `R=0.4`(축 일치)에 그침([importance.py:298-315](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/brief/tools/importance.py#L298-L315), [455-472](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/brief/tools/importance.py#L455-L472)). ② 새 카드 유입 시 기존 면 확률이나 고리 강도(`lo`)를 즉시 강화·약화하는 스키마 동화 경로 없음(`replay`는 사후 시계열만 반영, [memory.py:846-905](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/memory.py#L846-L905)). ③ 고리 14개 중 8개가 `자료 없음`([lines_status.json:5-10](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/lines_status.json#L5-L10)). | **① 소화 스키마 태깅**: `RUN-digest`·`judge`에서 중·상 카드에 `lead{from,to,sign,lag_d}`와 `frame_impact[{frame,scenario,dir,strength}]`를 표준 사전 기준으로 강제 출력(**1/17 뒤**).<br>**② 실시간 동화 계기판(`assimilate.py`)**: 새 카드가 기존 면/고리를 지지·반박하는 압력(`frame_pressure`)과 놀람(모순) 점수를 토큰 0으로 즉시 산출(**1/17 뒤 그림자**). |
| **G2** 유사 사례 인출 ('언제 뭐랑 비슷') | **안 된다** | ① [importance.py:1672-1752](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/brief/tools/importance.py#L1672-L1752)의 `recall`은 최근 365일 개별 카드의 단어 겹침+활성도 A 순 3장+반대 1장일 뿐(수집 시작 2026-12-08, [importance.py:390](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/brief/tools/importance.py#L390)). ② `PATTERNS`는 1개(DDR5 현물 4주 −10%)뿐이고([importance.py:1572-1573](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/brief/tools/importance.py#L1572-L1573)), 발동해도 "발생 앞 28일 카드"만 꺼낼 뿐 **그 사건 이후 결과(1·4·8주 전개)**를 안 줌([importance.py:1726-1729](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/brief/tools/importance.py#L1726-L1729)). ③ 국면·사건 특징 기반 유사도 매칭 전무. | **① 에피소드 기억(`episodes.jsonl`) 신설**: `{시점, 도메인, 사건유형, 당시 수치 특징벡터(거시·신용·변동성·모멘텀 8~12개), 촉매태그, 사후 1·4·8주 결과·요약}` 저장.<br>**② 하이브리드 유추 인출(`recall_episode`)**: 수치 특징 거리+태그 자카드+시간 감쇠 가중으로 상위 3건과 **"그때 이후 실제 결과 + 지금과의 차이"**를 동시 반환(**백필은 지금 격리 구축, 운영 연결 1/17 뒤**). |
| **G3** 조건부 예측·닫힌 학습 고리 | **일부** | ① 고리 `trigger`·면 `rule`+`origins.jsonl` 보관([frame_score.py:236-389](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/frame_score.py#L236-L389))·해석실 `틀리려면` 등 **예측 형식은 매우 우수**. ② 그러나 고리 8/14개가 `자료 없음`, `L-mem-4`·`L-kr-4`는 `to`가 자연어라 `TARGET=None`(채점 불가, [lines.py:56-61](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/lines.py#L56-L61)), `long.json` 에피소드 채점 0건. ③ 틀렸을 때 [memory.py:875-877](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/memory.py#L875-L877)이 `retest.jsonl`에 메모만 남기고 자동 재시험·조건 수정 없음. ④ [gate.py:46](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/gate.py#L46)가 조건부 승률을 고정 `0.65/0.35`로 계산. | **① 8개 결측 고리 피드 복구**([lines.py](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/lines.py), **지금**)+`TARGET=None` 2건 계열화(**1/17 뒤**).<br>**② 조건부 예측 자동 닫힌 고리(`cond_pred.jsonl`)**: 조건 발동 시 기저율 `p0`·조건부 승률 `p_cond`·시차 자동 박제 → 만기 자동 채점 → 실측 사후 승률 갱신 + 오차 누적 시 `retest` 주간 자동 재검증 후보 생성(**1/17 뒤**). |
| **G4** 예측 성공률 향상 학습 고리 | **안 된다** | ① **표본 속도 병목**: 고리 `BETA_MIN=12`([gate.py:48](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/gate.py#L48))인데 시차 1~3개월 고리의 연간 독립 발동은 1~4건 → 판정까지 **3~6년**. 면도 3~6개·만기 2~3개월·겹침 제외(`official`, [frame_score.py:372-375](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/frame_score.py#L372-L375))라 1년 표본 12~36건으로 30건([FRAMES.md:38](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/FRAMES.md#L38)) 아슬아슬. I 가중치 학습도 300건 대기([final.md:145](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/council/2026-12-09-brain/final.md#L145)). ② 현행 `arms`는 기사 순위 비교이지 기억의 조건부 예측 성공률 상승 곡선이 아님. | **① 계층적 풀링(Hierarchical Beta)**: 개별 고리 12건 대신 '유형/도메인 묶음'(예: 현물→계약류, 신용→성장주류)으로 1년 내 30~50건 확보.<br>**② 통합 학습 곡선(`learning_curve.json`)**: 고리·면·해석실·유추 예측의 1·4·8주 **분기 이동 BSS(기저율 `p0` 대비)·보정오차(ECE)·무기억 기준선 대비 리프트** 추적(**설계 지금, 가동 1/17 뒤**). |
| **G5** 점선면(해석실)과의 통합 | **안 된다** | ① 동결 중 쓰기 차단([core/interp/README.md:54-56](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/interp/README.md#L54-L56), `D-hq-2026-12-20-해석실기억` [2026-12.jsonl:88](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/decisions/2026-12.jsonl#L88)). ② **더 본질적 문제(임피던스 불일치)**: 1/17 뒤에도 "풀 계열 2개를 댈 때만" 연동 허용인데, 실제 해석실 선([ledger.jsonl:1-6](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/interp/ledger.jsonl#L1-L6): 손님 국적별 계약값 분화, 보험·결제 주도 보안 지출 등)은 시계열 2개로 환원되지 않는 질적 인과 가설임 → 두 기억이 영구 분리. | **2트랙 단일 기억 통합**:<br>- Track A(정량): `lines.json` + `gate.py`<br>- Track B(정성·사건 가설): 해석실 3밤+ 생존 줄기(`틀리려면`·`확인일`·`확신` 필수)를 `hypotheses.jsonl`로 승격 → 만기 채점 → 맞은 줄기는 장기 스키마, `cut.jsonl` 끊긴 줄기는 **반례 기억**으로 저장해 `recall`·`night` 입력에 재투입(**1/17 판정 뒤**). |
| **G6** 백필 (2023~현재) | **안 된다** | 현재 기억은 2026-12-08 수집분 2주치뿐([importance.py:390](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/brief/tools/importance.py#L390)). 과거 사례 DB·조건부 사전분포 전무. | 아래 **4절 백필 설계안** 참조 (격리 공간 구축은 **지금**, 운영 투입은 **1/17 뒤**). |

> **`final.md` 6절("하지 않을 것", [final.md:194-200](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/council/2026-12-09-brain/final.md#L194-L200)) 재평가**
> - **유지할 것**: 그래프 DB 인프라, 조회 가점 금지, 모델 합의=증거 금지, 동결 중 문턱 변경 금지, 겹침 창 이중 셈 금지.
> - **수정 필수 3가지**: ① **"모델 고리·라벨 생성 금지"** → **'무검증 확정 금지'**로 완화(모델이 `lead`·가설·에피소드 태그를 *제안*하고 코드·통계·채점이 *승격 판정*해야 G0·G1이 삼). ② **"임베딩 전면 금지"** → 벡터 DB는 금지하되, G2를 위해 **구조화 특징벡터 + 로컬 BM25/경량 텍스트 유사도(단일 JSON)**는 허용해야 3-그램 자카드의 한계를 넘음. ③ **"공급망 그래프 금지"** → 이미 [axes.json:66-102](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/axes.json#L66-L102)의 `tw_roles`처럼 쓰는 **경량 1-hop 가치사슬 매핑 사전(`value_chain.json`)**은 G1 의미 전파를 위해 공식화 필요.

---

## 3. 가장 큰 구조적 빈틈 3개 (우선순위)

1. **에피소드 기억과 사후 결과(`Outcome`) 결합의 완전 부재 (G2·G3)**
   기사 카드(365일 단어 겹침)와 시계열 상관 쌍만 있고, **"비슷한 조건·국면이 과거 언제 있었고 그 뒤 4·8주에 실제로 어찌 됐나(거짓 경보 포함)"**를 저장·인출하는 층이 없다. 장기 기억이 예측 성공률을 못 키우는 제1원인.
2. **지식 공급 파이프라인 마비와 이중 뇌 분열 (G0·G1·G5)**
   정량 쪽은 `universe()`의 `krx` 1,393개 절단 버그([diag.json:6-25](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/memory/diag.json#L6-L25)), 고리 8/14 `자료 없음`, 카드 `lead` 1/297장으로 굶어 있고, 정성 쪽(해석실)은 '풀 계열 2개' 문턱 탓에 핵심 인과 줄기가 뇌 기억에 못 들어가 따로 논다.
3. **1년 내 판정 불가한 표본 설계와 열린 학습 고리 (G3·G4)**
   고리 개별 `BETA_MIN=12`(3~6년 소요)·면 30건 대기·고정 `HIT_P=0.65`·`retest.jsonl` 수동 메모 방치로, 틀려도 기억과 조건이 스스로 고쳐지지 않는다.

---

## 4. 백필 설계안 (2023-01-01 ~ 현재, 사전 등록용)

- **기간**: **2023-01-01 ~ 2026-12-07** (ChatGPT 공개 직후 AI 시대 국면만 대상, 수집 시작 12/8·동결 12/15 이전에서 엄격 절단). 내부 분할: **2023-01-01 ~ 2025-12-31(구축·초기 분포)** / **2026-01-01 ~ 2026-12-07(튜닝 금지 OOS 홀드아웃 검증)**.
- **대상 (2트랙)**:
  1. **에피소드 기억 DB (`episodes_backfill_2023.jsonl`, 60~100건)**: AI·반도체뿐 아니라 거시·유동성·신용·에너지/전력·지정학·보안·한국 수급 전 도메인. 서버 풀에서 기계 탐지한 큰 움직임(`|z|≥2`, `slow20`, `dd15`) **뿐만 아니라, 선행 조건이 켜졌으나 무반응이었던 거짓 경보(False Positive) 사례도 반드시 동수 이상 포함**(생존·사후 편향 차단).
  2. **조건부 규칙·무늬 사전분포 (`cond_priors_backfill.json`)**: 피드 있는 수동 고리 + 확장 `PATTERNS` 10~15개(하이일드 급등, VIX 역전, 대만 ODM 매출 둔화, DDR5 현물 급락, 10년물 급등 등)의 워크포워드 조건부 승률 `P(Y|X)` 및 기저율 `p0`.
- **시간 감쇠 함수·반감기 (사전 등록안)**:
  - **방식**: 지수 감쇠 $w(\Delta t) = 2^{-\Delta t / H}$ ($\Delta t$: 기준일 대비 경과일, `memory.py`의 지수 망각과 일관).
  - **반감기 $H$ 기본값: `365일` (1년, $\tau \approx 527$일)** *(선택적 2원화: 빠른 기술/수급 도메인 `270일`, 느린 거시/신용 `540일`)*.
  - **근거**: 2026-12-20 기준 $H=365$일이면 가중치가 최근 6개월 `1.0~0.71`, 1년 전 `0.50`, 2년 전 `0.25`, 3년 전 `0.125`, 4년 전(2023초) `0.0625`로 분포한다. 최근 1년이 전체 무게의 ~53%, 최근 2년이 ~80%, 2023~2024년이 ~20%를 차지해 **AI 시대 4년 경험을 유지하되 최근 1~2년에 4:1 비중을 두면서** 유효 표본 수($N_{\text{eff}}$) 붕괴(과적합)를 피한다. ($H=180$일은 2024년 가중치가 0.06으로 급락해 최근 몇 달에 과적합, $H=730$일은 최근성 강화가 약함.)
  - **실전 압도 방지 캡**: 백필 가중합이 Beta 사전분포에 들어갈 때 유효 표본 상한을 `k_cap = 8`로 고정해, 향후 실시간 적중·실패가 빠르게 덮어쓸 수 있게 함.
- **룩어헤드·과적합 방지**:
  - 모든 지표는 기준월이 아닌 **실제 공표일(`asof`)**로 시차 정렬(예: 월매출·관세·FRED 발표 지연 반영).
  - JSON에서 `asof_features`(당시 관측값·촉매)와 `outcomes`(사후 1·4·8주 결과)를 물리 분리하고, 인출·매칭 함수는 `asof_features`만 입력 허용(코드 단언 검사).
  - 2026년 홀드아웃 창(1~12월 초)에서 `recall_episode`·조건부 승률의 OOS Brier Skill Score > 0 통과 시에만 승격.
- **둘 곳 (동결 기준선 보호)**:
  - 운영 경로(`core/thesis/memory/`, `lines.json`, `L/digest/preempt.jsonl`, `core/interp/`)에 **절대 쓰지 않음**.
  - 공개 메타·설계·OOS 검증 요약은 `core/thesis/backfill/`, 원시 에피소드·특징 본문은 비공개 `seoks-ledger/memory_backfill/`에 격리 보관.

---

## 5. 지금(동결 ~1/15) 할 것 vs 1/13·1/17 판정 뒤로 미룰 것

- **지금 해도 되는 것 (동결 규칙 [final.md:155-160](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/council/2026-12-09-brain/final.md#L155-L160) 준수: 버그·피드 복구 + 격리 사전구축)**
  1. [memory.py:1132-1158](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/memory.py#L1132-L1158) `universe()`의 `krx` 절단 버그 수정(12/20 피드 복구 누락분, 결정 장부 `correction` 기록).
  2. [lines_status.json](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-smwydv9k/repo/core/thesis/lines_status.json) `자료 없음` 8개 고리의 피드 연결 복구(정의·문턱 불변).
  3. 격리 폴더(`core/thesis/backfill/`, `seoks-ledger/memory_backfill/`)에 2023~2026 백필 에피소드 DB 구축·시간 감쇠($H=365$일) 사전등록·2026 홀드아웃 검증 완료.
  4. 2층 도메인 분류, Track B 가설 기억, 계층적 Beta·학습 곡선, `final.md` 6절 개정안 사전등록 문서 작성.
- **1/13(뇌)·1/17(해석실 블라인드, 기준 커밋 `b75c73d0`) 뒤로 미룰 것**
  1. `importance.py`의 `I` 수식·`L_link` 투입·`recall` 출력 변경(1/17 블라인드 총평 오염 방지).
  2. `RUN-digest`·`judge`에 `lead`·`frame_impact` 스키마 출력 추가.
  3. 백필 에피소드·조건부 승률 및 해석실 Track B 가설 기억의 운영 그림자 연결(1/17 뒤 그림자 → 2/12 2회차 판정).
  4. `lines.json` `TARGET=None` 개편, `retest` 자동 재검증 닫힌 고리, 초장기 기억 승격 문 적용.

---

## 6. 이 설계에서 내가 틀렸을 수 있는 곳 한 줄

2023년 이후 백필에서 "조건이 켜졌으나 아무 일도 없었던 거짓 경보"를 충분히 채우지 못해 사후 편향이 섞이거나 AI 국면의 구조 변화 속도가 반감기 365일보다 빠르다면, 미리 넣은 과거 기억이 오히려 낡은 유추로 새 국면의 조건부 예측을 왜곡할 수 있다.
