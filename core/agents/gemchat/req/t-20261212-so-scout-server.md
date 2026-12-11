# 두 번째 시각(code) 20261212-so-scout-server
- 제목: 두 번째 시각(code) 20261212-so-scout-server
- 급함: 다음 예약
- 깊이: 보통
- 결과 모양: JSON
- 할 일: 아래 지시 그대로(일감 통로 20261212-so-scout-server — Antigravity가 못 해서 넘어옴: agy 주간 한도 아낌)
- 하지 않을 것: 매수·매도 권유, 보유 종목 언급, 키·비밀번호

## 지시
너는 다른 AI(클로드)가 만든 결과물을 검토하는 '두 번째 시각'이다. 클로드와 다른 관점에서 보는 것이 네 몫이다.
- 칭찬·요약은 짧게, 고칠 점을 구체적으로. 고칠 필요 없는 것은 쓰지 않는다. 확신이 없으면 confidence를 낮게.
- 결정권은 클로드에게 있다. 의견만 낸다.
출력: JSON 하나만.
{"summary": "한두 문장 총평", "items": [{"where": "파일·줄·칸·문단", "issue": "무엇이 문제인가", "suggest": "어떻게 바꾸면 되나(구체적으로)",
  "severity": "high|mid|low", "confidence": 0-100}]}
[코드 검토] 아래 변경을 검토하라. 볼 것: 실제로 깨질 버그·경계 조건(빈 값·날짜·시간대·인코딩), 실패할 때 조용히 넘어가는 곳,
키·비밀값이 출력·커밋될 위험, 같은 일을 하는 기존 코드와의 겹침, 더 단순한 방법, 서버 시간·메모리 한계. 스타일 지적은 하지 않는다.

[클로드가 한 일 한 줄] scout_fast.py에 서버 원천 그림자 지표 3개(Ramp AI·SEC 8-K 1.05·EPSS) 받기·지표·알림 더함, cards.py 그림자 줄

## 변경 요약
 core/factors/candidates.md                         |   2 +-
 ...62\260\352\263\274-\354\204\234\353\262\204.md" |  53 ++
 .../scout/20261211-\354\204\234\353\262\204.json"  | 604 +++++++++++++++++++++
 core/factors/scout/fasttrack_20261211_server.py    | 138 +++++
 core/series/registry.json                          |  36 ++
 core/thesis/cards.py                               |  11 +
 core/thesis/indicators.json                        |   5 +-
 core/thesis/scout_fast.py                          | 324 ++++++++++-
 8 files changed, 1166 insertions(+), 7 deletions(-)

## 변경(diff)
diff --git a/core/factors/candidates.md b/core/factors/candidates.md
index 80b0088b9..f78470148 100644
--- a/core/factors/candidates.md
+++ b/core/factors/candidates.md
@@ -74,7 +74,7 @@
 | X9 | 로빈후드 예측시장 계약 수 | + | 로빈후드 월별 지표 | 이벤트 거래 참여 | 대기 — 표본 부족(2025-09~), 2027-03 다시 |
 | X10 | Indeed 미국 AI 구인 공고 비중 3개월 변화(그림자 `ai.aijob`) | − (QQQ·NVDA 1~2개월) | hiring-lab/ai-tracker AI_posting.csv(풀 `indeed:ai_share_us`) | 채용 비중이 빠르게 오르는 때는 기대가 이미 실린 열기 구간, 전체 공고 감소 때 분모 효과(사후 이유 — 월 24점) | 빠른 편입 2026-12-11 — 그림자 (12/11 회차 `scout/20261211-결과.md`) |
 | X11 | CISA KEV 신규 등재 수(4주 합·13주 대비) | ± | cisagov/kev-data | 실제 악용 취약점↑ → 보안 지출 당김 | 표시 전용 2026-12-11 — ② 탈락(앞뒤 절반 부호 갈림), 2027-03 다시 |
-| X12 | Ramp AI 지수(FRED RAMPAIALL) · SEC 8-K 1.05 건수 · EPSS 고위험 CVE 수 · OpenRouter 토큰 | — | FRED·SEC·FIRST·OpenRouter | 각 후보 편지 | 대기 — B 환경 403, API 실행기 일감 `20261211-2010-지표탐사-서버원천` |
+| X12 | Ramp AI 지수 3개월 변화(그림자 `ai.rampai`) · SEC 8-K 1.05 공시 65영업일 대비(그림자 `cyber.sec105`) · EPSS 고위험 CVE 13주 대비(그림자 `cyber.epss`) · OpenRouter 토큰 | RAMP + (IGV·QQQ·NVDA 1~2개월) · SEC105 + (CIBR·CRWD 1~2개월) · EPSS − (CIBR·PANW 1~8주) | FRED RAMPAIALL(풀 `fred:ramp_ai`) · EDGAR 전문 검색(풀 `sec:8k_105`) · FIRST EPSS 날짜별 파일(풀 `epss:hi_count`) · OpenRouter | 기업 AI 지출 도입이 빨라지면 AI 매출 기대 / 큰 사고 공시 → 보안 예산 / 고위험 취약점 몰림 = 보안 장비 자체 악재·위험 회피(EPSS는 사후 이유, 가설과 반대) | 빠른 편입 2026-12-11 — 그림자 3개(RAMP·SEC105·EPSS, 12/11 서버 회차 `scout/20261211-결과-서버.md`), OpenRouter 못 받음(과거 일별 공개 없음) |
 | X13 | Cloudflare Radar AI 봇 트래픽 | — | Cloudflare Radar API | AI 에이전트 트래픽 → 엣지·추론 매출 | 제외 2026-12-11 — 계정 토큰 필요(석스님 몫), 생기면 다시 |
 | X14 | 미국 컨테이너 수입 TEU(Descartes) | + | Descartes 월보 | 수입 물동량 → 유통 재고·운송 | 대기 — 제미나이 백필 `20261211-gem-scout-backfill` 뒤 시험 |
 | X15 | 미국 반도체·관련 소자 PPI 전년비 3개월 변화(그림자 `semi.ppisemi`) | + (SMH·MU·INTC 1~3개월) | BLS PPI·FRED PCU334413334413(풀 `fred:ppi_semi`) | 수급이 빡빡해지면 출하 가격 결정력이 손익계산서보다 먼저 판가 전년비 반등으로 나타남(후보 가설과 같은 쪽 — 월 23점) | 빠른 편입 2026-12-11 — 그림자 (12/11 2회차 `scout/20261211-2-결과.md`, 전년비 수준(A)은 탈락) |
diff --git "a/core/factors/scout/20261211-\352\262\260\352\263\274-\354\204\234\353\262\204.md" "b/core/factors/scout/20261211-\352\262\260\352\263\274-\354\204\234\353\262\204.md"
new file mode 100644
index 000000000..069e1ad73
--- /dev/null
+++ "b/core/factors/scout/20261211-\352\262\260\352\263\274-\354\204\234\353\262\204.md"
@@ -0,0 +1,53 @@
+# 새 지표 탐사 20261211 — 서버 원천 결과 (API 실행기, 2026-12-12 KST)
+
+**후보 4개(B 환경 403으로 넘어온 것) · 시험 3개(RAMP Ramp AI 지수·SEC105 8-K 1.05 공시·EPSS 고위험 CVE) · 시험 묶음 18개, 조합 54개(×시차 3) · 통과 묶음 7개 → 빠른 편입 3개(그림자) · 못 받음 1개(OpenRouter).**
+
+사전등록 `20261211-서버-사전등록.md`(결과 전에 푸시 e2908908f, EPSS 모델 끊김 correction b3e37a431 — 둘 다 시험 숫자 보기 전) · 코드 `fasttrack_20261211_server.py` · 숫자 원본 `20261211-서버.json` · 잣대 `core/factors/README.md` 5절. 가격은 앞 회차와 같은 `stock/data/px`(종가+배당 재투자, 끝 2026-12-10).
+
+> 과적합 주의: 묶음 18개면 ~1σ 문턱에서 우연 통과 2개 안팎. 통과 7개는 그보다 많지만 대상끼리 겹친다(CIBR 안에 CRWD·PANW, QQQ 안에 NVDA). 셋 모두 **여러 대상 또는 두 변환에서 같은 쪽**이라 편입 규칙은 넘었고, 그림자로만 둔다(깨짐 판정에 안 넣음).
+
+## 판정
+| 후보 | 판정 | 까닭 |
+|---|---|---|
+| RAMP Ramp AI 지수(FRED RAMPAIALL, 월) | **빠른 편입 12/11** — 그림자 `ai.rampai` | 3개월 변화(B)가 IGV·QQQ·NVDA 셋 다 통과, 예상 부호(+)와 같음: IGV 1·2·3개월 ρ +0.49/+0.55/+0.41(σ 0.19~0.22, 가장 강한 2개월 앞뒤 +0.43/+0.50), QQQ +0.42/+0.35/+0.21(1개월 앞뒤 +0.65/+0.21), NVDA +0.41/+0.39/+0.20(1개월 앞뒤 +0.46/+0.25). 수준(A)은 셋 다 탈락(거의 단조 증가라 추세만 실림). 주의: 월 22~24점, FRED 지금 판(사후 수정 포함)으로 잰 값 — 공개 시차는 m+2월 1일로 보수적으로 잡음. **같은 AI 축 그림자 I-AI(Indeed AI 구인 비중 3개월 변화)는 반대 부호(−)** — '지출 도입이 빨라짐 = 좋음, 채용 열기가 빨라짐 = 후반' 두 줄이 서로 다른 것을 잰다는 해석이지만, 둘 다 표본이 작아 3개월 실시간 그림자로 함께 본다 |
+| SEC105 SEC 8-K Item 1.05 최초 공시 건수(일) | **빠른 편입 12/11** — 그림자 `cyber.sec105` | 65영업일 대비 변화(B)가 CIBR·CRWD 통과(+, 예상과 같음): CIBR 20·40일 +0.20/+0.23(σ 0.11/0.15, 40일 앞뒤 +0.23/+0.27), CRWD +0.22/+0.24(σ 0.11/0.15, 40일 앞뒤 +0.32/+0.22). 20일 합(A)은 CIBR가 ①을 넘었지만 앞 절반 −0.04로 ② 탈락, PANW는 둘 다 탈락. 주의: **3년 61건(한 달 0~4건)뿐인 성긴 자료** — 한두 건에 값이 크게 흔들리고 0이 많아 동순위가 많다. 2024-05 SEC가 '중대성 판단 전에는 8.01로' 안내한 뒤 1.05 건수 자체가 줄었다(구조 변화 — 그래서 수준 A보다 변화 B가 맞는 쪽) |
+| EPSS 고위험(≥0.1) CVE 수(주) | **빠른 편입 12/11** — 그림자 `cyber.epss` | 두 변환이 CIBR에서, 13주 대비(B)가 PANW에서도 통과 — **예상(+)과 반대(−)**: CIBR A 1주 −0.25(σ 0.10, 앞뒤 −0.30/−0.23), CIBR B 8주 −0.30(σ 0.19, 앞뒤 −0.52/−0.19), PANW B 8주 −0.33(σ 0.23, 앞뒤 −0.52/−0.10). CRWD는 둘 다 탈락(같은 −쪽이지만 약함). 이유(사후 — 주 57~82점): 악용될 듯한 취약점이 몰리는 때는 방화벽·VPN 등 보안 장비 자체 취약점이 섞여 '보안 업체 악재'가 되고(PANW 장비 CVE 사례), 위험 회피로 고PER 사이버 종목이 먼저 빠진다. 주의: EPSS 모델이 2025-03-17·2026-06-15 두 번 바뀌어(고위험 수 23,042 → 17,041 계단) 같은 버전 안 창만 씀 — 버전이 바뀌면 13주 동안 값이 비고, 시험 표본도 2025-03~로 짧다 |
+| OpenRouter 유료 모델 토큰 | 못 받음 | 공개 rankings 화면에 최근 하루치만 실리고 과거 일별 토큰 API가 없음(404). 일감 말대로 한 줄로 끝 — 제미나이 백필(웹 보도 표)을 쓰려면 전략실 판단 |
+| (참고) Indeed GenAI_posting.csv | 없음 | hiring-lab/ai-tracker 저장소 트리 전체에 `AI_posting.csv` 하나뿐(다른 이름 없음) — X10과 상관 적을 것 없음. 생성형 AI 비중은 Indeed 블로그 그림에만 있음 |
+
+## 시험 숫자 (ρ (σ; 앞 절반/뒤 절반), 시차는 거래일)
+| 후보 | 대상 | 변환 | 시차별 | 표본 | 판정 |
+|---|---|---|---|---|---|
+| RAMP | IGV | A | 21: +0.031 (σ 0.22; +0.01/+0.20) / 42: +0.053 (σ 0.25; +0.26/+0.51) / 63: +0.202 (σ 0.30; +0.21/+0.45) | n 24,23,22 | 탈락(①) |
+| RAMP | QQQ | A | 21: -0.174 (σ 0.21; +0.36/-0.13) / 42: -0.096 (σ 0.29; +0.56/-0.28) / 63: +0.023 (σ 0.36; +0.46/-0.13) | n 24,23,22 | 탈락(①②) |
+| RAMP | NVDA | A | 21: -0.143 (σ 0.23; +0.23/-0.22) / 42: -0.032 (σ 0.34; +0.47/-0.12) / 63: -0.127 (σ 0.36; +0.33/-0.04) | n 24,23,22 | 탈락(①②) |
+| RAMP | IGV | B | 21: +0.490 (σ 0.20; +0.38/+0.45) / 42: +0.553 (σ 0.19; +0.43/+0.50) / 63: +0.407 (σ 0.22; +0.26/+0.44) | n 24,23,22 | **통과** |
+| RAMP | QQQ | B | 21: +0.423 (σ 0.18; +0.65/+0.21) / 42: +0.346 (σ 0.24; +0.64/+0.07) / 63: +0.214 (σ 0.26; +0.58/-0.06) | n 24,23,22 | **통과** |
+| RAMP | NVDA | B | 21: +0.414 (σ 0.18; +0.46/+0.25) / 42: +0.393 (σ 0.20; +0.52/+0.12) / 63: +0.197 (σ 0.23; +0.39/+0.03) | n 24,23,22 | **통과** |
+| SEC105 | CIBR | A | 5: +0.107 (σ 0.08; -0.05/+0.19) / 20: +0.239 (σ 0.10; -0.04/+0.41) / 40: +0.206 (σ 0.14; +0.10/+0.26) | n 503,488,468 | 탈락(②) |
+| SEC105 | CRWD | A | 5: +0.164 (σ 0.08; +0.06/+0.21) / 20: +0.195 (σ 0.11; +0.01/+0.33) / 40: +0.181 (σ 0.14; +0.13/+0.21) | n 503,488,468 | 탈락(①) |
+| SEC105 | PANW | A | 5: +0.052 (σ 0.08; -0.13/+0.14) / 20: +0.087 (σ 0.12; -0.29/+0.33) / 40: +0.116 (σ 0.14; -0.06/+0.20) | n 503,488,468 | 탈락(①②) |
+| SEC105 | CIBR | B | 5: +0.010 (σ 0.08; -0.04/+0.08) / 20: +0.195 (σ 0.11; +0.02/+0.32) / 40: +0.233 (σ 0.15; +0.23/+0.27) | n 503,488,468 | **통과** |
+| SEC105 | CRWD | B | 5: +0.094 (σ 0.08; +0.08/+0.12) / 20: +0.222 (σ 0.11; +0.17/+0.26) / 40: +0.238 (σ 0.15; +0.32/+0.22) | n 503,488,468 | **통과** |
+| SEC105 | PANW | B | 5: -0.031 (σ 0.08; -0.14/+0.05) / 20: +0.069 (σ 0.11; -0.23/+0.31) / 40: +0.146 (σ 0.14; +0.01/+0.28) | n 503,488,468 | 탈락(①) |
+| EPSS | CIBR | A | 5: -0.251 (σ 0.10; -0.30/-0.23) / 20: -0.163 (σ 0.13; -0.36/+0.09) / 40: -0.187 (σ 0.15; -0.44/+0.12) | n 82,79,75 | **통과** |
+| EPSS | CRWD | A | 5: -0.067 (σ 0.10; +0.05/-0.11) / 20: -0.027 (σ 0.13; +0.05/+0.08) / 40: -0.074 (σ 0.12; -0.16/+0.20) | n 82,79,75 | 탈락(①②) |
+| EPSS | PANW | A | 5: -0.186 (σ 0.10; -0.18/-0.14) / 20: -0.066 (σ 0.12; -0.18/+0.24) / 40: -0.178 (σ 0.15; -0.39/+0.18) | n 82,79,75 | 탈락(①) |
+| EPSS | CIBR | B | 5: -0.208 (σ 0.12; -0.23/-0.17) / 20: -0.187 (σ 0.18; -0.43/+0.09) / 40: -0.302 (σ 0.19; -0.52/-0.19) | n 64,61,57 | **통과** |
+| EPSS | CRWD | B | 5: -0.070 (σ 0.13; +0.01/-0.04) / 20: -0.023 (σ 0.18; -0.06/+0.21) / 40: -0.151 (σ 0.23; -0.18/-0.01) | n 64,61,57 | 탈락(①) |
+| EPSS | PANW | B | 5: -0.198 (σ 0.12; -0.23/-0.12) / 20: -0.122 (σ 0.21; -0.32/+0.15) / 40: -0.333 (σ 0.23; -0.52/-0.10) | n 64,61,57 | **통과** |
+
+변환: RAMP A 수준·B 3개월 변화 / SEC105 A 20거래일 합·B A − 65거래일 합×20/65 / EPSS A 직전 4주 평균과의 차·B 직전 13주 평균과의 차(같은 모델 버전 안만 — correction).
+
+## 편입한 것 — 붙인 곳(토큰 0, feed-industry가 부르는 `core/thesis/scout_fast.py` `run()`)
+- 풀 계열(`core/series/registry.json` 등록, 서버 장부 `/srv/seoks/data/series/`):
+  - `fred:ramp_ai` — `fetch_rampai()`가 FRED `RAMPAIALL` 전체를 받아 넣음. known_at = m월 값은 m+2월 1일(사전등록).
+  - `sec:8k_105` — `fetch_sec105()`가 EDGAR 전문 검색(두 문구 합집합, 8-K 원본·items 1.05만)을 2023-12-18부터 매번 받아 날짜별 건수로. 접수 다음 날 09:00 KST에 앎. SEC는 `users.noreply` 주소가 든 UA를 403으로 막아 일반 UA를 씀(SEC_UA 환경 변수가 있으면 그것).
+  - `epss:hi_count`(+ 모델 버전 `epss:model`, YYYYMMDD 숫자) — `fetch_epss()`가 처음 20주를 백필하고 그 뒤 최근 2주 월요일 파일만(약 2MB씩, 메모리 26MB).
+- 논리 카드 그림자 줄: `scout_fast.indicator('rampai')` → `cards.py` ai 축, `indicator('sec105')`·`indicator('epss')` → cyber 축. 지표 사전 `indicators.json` `ai.rampai`·`cyber.sec105`·`cyber.epss`. 깨짐 판정에는 안 넣음.
+- 브리프 소화 카드 알림(등급 A, 같은 종류 14일에 한 번): 각 변화 값의 부호가 바뀔 때 — thr `ai-adopt`(RAMP), `cyber-incident`(SEC105·EPSS). EPSS는 많아짐 = '−'(시험 부호대로).
+- 자료가 끊기면 status '자료 끊김(그림자)': RAMP 다음 달 1일부터 75일, SEC105 받은 날로부터 11일, EPSS 마지막 파일로부터 14일.
+- 지금 값(12/12 04시 KST 서버 첫 수집): Ramp 도입 비율 57.76%(2026-11) · 3개월 변화 **+2.65%p(빨라짐 — 시험상 1~2개월 뒤 IGV·QQQ·NVDA 강세 쪽)** / SEC 1.05 최근 20영업일 2건 · 65영업일 평균 대비 +0.77건(많아짐 — CIBR·CRWD 강세 쪽, 성김 주의) / EPSS 고위험 17,868건(12/7) · 13주 평균 대비 +644(많아짐 — 시험상 1~8주 뒤 CIBR·PANW 약세 쪽). 그림자라 판단에는 아직 안 씀.
+
+## 숫자 원본
+`python3 core/factors/scout/fasttrack_20261211_server.py <자료 폴더>`(ramp.csv = FRED RAMPAIALL · sec_105.json = 접수번호→{form, file_date, items} · epss.csv = date,n_hi,n_all,model). σ = 이동 블록 부트스트랩 1000번(시드 20261211). 자료 끝: RAMPAIALL 2026-11-01 · SEC 2026-12-08 접수분 · EPSS 2026-12-07 · 가격 2026-12-10.
diff --git "a/core/factors/scout/20261211-\354\204\234\353\262\204.json" "b/core/factors/scout/20261211-\354\204\234\353\262\204.json"
new file mode 100644
index 000000000..6d3f6c99b
--- /dev/null
+++ "b/core/factors/scout/20261211-\354\204\234\353\262\204.json"
@@ -0,0 +1,604 @@
+{
+ "RAMP|IGV|A": {
+  "rows": [
+   {
+    "lag": 21,
+    "n": 24,
+    "rho": 0.031,
+    "sigma": 0.222,
+    "h1": 0.014,
+    "h2": 0.203
+   },
+   {
+    "lag": 42,
+    "n": 23,
+    "rho": 0.053,
+    "sigma": 0.247,
+    "h1": 0.264,
+    "h2": 0.51
+   },
+   {
+    "lag": 63,
+    "n": 22,
+    "rho": 0.202,
+    "sigma": 0.3,
+    "h1": 0.209,
+    "h2": 0.445
+   }
+  ],
+  "pass": false,
+  "c1": false,
+  "c2": true,
+  "sign": 1,
+  "best_lag": 63
+ },
+ "RAMP|QQQ|A": {
+  "rows": [
+   {
+    "lag": 21,
+    "n": 24,
+    "rho": -0.174,
+    "sigma": 0.215,
+    "h1": 0.357,
+    "h2": -0.133
+   },
+   {
+    "lag": 42,
+    "n": 23,
+    "rho": -0.096,
+    "sigma": 0.294,
+    "h1": 0.564,
+    "h2": -0.28
+   },
+   {
+    "lag": 63,
+    "n": 22,
+    "rho": 0.023,
+    "sigma": 0.359,
+    "h1": 0.464,
+    "h2": -0.127
+   }
+  ],
+  "pass": false,
+  "c1": false,
+  "c2": false,
+  "sign": -1,
+  "best_lag": 21
+ },
+ "RAMP|NVDA|A": {
+  "rows": [
+   {
+    "lag": 21,
+    "n": 24,
+    "rho": -0.143,
+    "sigma": 0.233,
+    "h1": 0.231,
+    "h2": -0.217
+   },
+   {
+    "lag": 42,
+    "n": 23,
+    "rho": -0.032,
+    "sigma": 0.336,
+    "h1": 0.473,
+    "h2": -0.119
+   },
+   {
+    "lag": 63,
+    "n": 22,
+    "rho": -0.127,
+    "sigma": 0.356,
+    "h1": 0.327,
+    "h2": -0.036
+   }
+  ],
+  "pass": false,
+  "c1": false,
+  "c2": false,
+  "sign": -1,
+  "best_lag": 21
+ },
+ "RAMP|IGV|B": {
+  "rows": [
+   {
+    "lag": 21,
+    "n": 24,
+    "rho": 0.49,
+    "sigma": 0.199,
+    "h1": 0.378,
+    "h2": 0.448
+   },
+   {
+    "lag": 42,
+    "n": 23,
+    "rho": 0.553,
+    "sigma": 0.188,
+    "h1": 0.427,
+    "h2": 0.503
+   },
+   {
+    "lag": 63,
+    "n": 22,
+    "rho": 0.407,
+    "sigma": 0.216,
+    "h1": 0.264,
+    "h2": 0.436
+   }
+  ],
+  "pass": true,
+  "c1": true,
+  "c2": true,
+  "sign": 1,
+  "best_lag": 42
+ },
+ "RAMP|QQQ|B": {
+  "rows": [
+   {
+    "lag": 21,
+    "n": 24,
+    "rho": 0.423,
+    "sigma": 0.185,
+    "h1": 0.65,
+    "h2": 0.21
+   },
+   {
+    "lag": 42,
+    "n": 23,
+    "rho": 0.346,
+    "sigma": 0.24,
+    "h1": 0.636,
+    "h2": 0.07
+   },
+   {
+    "lag": 63,
+    "n": 22,
+    "rho": 0.214,
+    "sigma": 0.258,
+    "h1": 0.582,
+    "h2": -0.055
+   }
+  ],
+  "pass": true,
+  "c1": true,
+  "c2": true,
+  "sign": 1,
+  "best_lag": 21
+ },
+ "RAMP|NVDA|B": {
+  "rows": [
+   {
+    "lag": 21,
+    "n": 24,
+    "rho": 0.414,
+    "sigma": 0.184,
+    "h1": 0.462,
+    "h2": 0.252
+   },
+   {
+    "lag": 42,
+    "n": 23,
+    "rho": 0.393,
+    "sigma": 0.196,
+    "h1": 0.518,
+    "h2": 0.119
+   },
+   {
+    "lag": 63,
+    "n": 22,
+    "rho": 0.197,
+    "sigma": 0.229,
+    "h1": 0.391,
+    "h2": 0.027
+   }
+  ],
+  "pass": true,
+  "c1": true,
+  "c2": true,
+  "sign": 1,
+  "best_lag": 21
+ },
+ "SEC105|CIBR|A": {
+  "rows": [
+   {
+    "lag": 5,
+    "n": 503,
+    "rho": 0.107,
+    "sigma": 0.077,
+    "h1": -0.046,
+    "h2": 0.193
+   },
+   {
+    "lag": 20,
+    "n": 488,
+    "rho": 0.239,
+    "sigma": 0.104,
+    "h1": -0.039,
+    "h2": 0.409
+   },
+   {
+    "lag": 40,
+    "n": 468,
+    "rho": 0.206,
+    "sigma": 0.139,
+    "h1": 0.095,
+    "h2": 0.264
+   }
+  ],
+  "pass": false,
+  "c1": true,
+  "c2": false,
+  "sign": 1,
+  "best_lag": 20
+ },
+ "SEC105|CRWD|A": {
+  "rows": [
+   {
+    "lag": 5,
+    "n": 503,
+    "rho": 0.164,
+    "sigma": 0.077,
+    "h1": 0.056,
+    "h2": 0.215
+   },
+   {
+    "lag": 20,
+    "n": 488,
+    "rho": 0.195,
+    "sigma": 0.108,
+    "h1": 0.009,
+    "h2": 0.331
+   },
+   {
+    "lag": 40,
+    "n": 468,
+    "rho": 0.181,
+    "sigma": 0.136,
+    "h1": 0.13,
+    "h2": 0.208
+   }
+  ],
+  "pass": false,
+  "c1": false,
+  "c2": true,
+  "sign": 1,
+  "best_lag": 20
+ },
+ "SEC105|PANW|A": {
+  "rows": [
+   {
+    "lag": 5,
+    "n": 503,
+    "rho": 0.052,
+    "sigma": 0.082,
+    "h1": -0.133,
+    "h2": 0.14
+   },
+   {
+    "lag": 20,
+    "n": 488,
+    "rho": 0.087,
+    "sigma": 0.123,
+    "h1": -0.292,
+    "h2": 0.326
+   },
+   {
+    "lag": 40,
+    "n": 468,
+    "rho": 0.116,
+    "sigma": 0.137,
+    "h1": -0.063,
+    "h2": 0.199
+   }
+  ],
+  "pass": false,
+  "c1": false,
+  "c2": false,
+  "sign": 1,
+  "best_lag": 40
+ },
+ "SEC105|CIBR|B": {
+  "rows": [
+   {
+    "lag": 5,
+    "n": 503,
+    "rho": 0.01,
+    "sigma": 0.078,
+    "h1": -0.044,
+    "h2": 0.077
+   },
+   {
+    "lag": 20,
+    "n": 488,
+    "rho": 0.195,
+    "sigma": 0.11,
+    "h1": 0.022,
+    "h2": 0.317
+   },
+   {
+    "lag": 40,
+    "n": 468,
+    "rho": 0.233,
+    "sigma": 0.151,
+    "h1": 0.231,
+    "h2": 0.272
+   }
+  ],
+  "pass": true,
+  "c1": true,
+  "c2": true,
+  "sign": 1,
+  "best_lag": 40
+ },
+ "SEC105|CRWD|B": {
+  "rows": [
+   {
+    "lag": 5,
+    "n": 503,
+    "rho": 0.094,
+    "sigma": 0.076,
+    "h1": 0.082,
+    "h2": 0.116
+   },
+   {
+    "lag": 20,
+    "n": 488,
+    "rho": 0.222,
+    "sigma": 0.112,
+    "h1": 0.167,
+    "h2": 0.258
+   },
+   {
+    "lag": 40,
+    "n": 468,
+    "rho": 0.238,
+    "sigma": 0.148,
+    "h1": 0.324,
+    "h2": 0.217
+   }
+  ],
+  "pass": true,
+  "c1": true,
+  "c2": true,
+  "sign": 1,
+  "best_lag": 40
+ },
+ "SEC105|PANW|B": {
+  "rows": [
+   {
+    "lag": 5,
+    "n": 503,
+    "rho": -0.031,
+    "sigma": 0.081,
+    "h1": -0.14,
+    "h2": 0.052
+   },
+   {
+    "lag": 20,
+    "n": 488,
+    "rho": 0.069,
+    "sigma": 0.112,
+    "h1": -0.234,
+    "h2": 0.308
+   },
+   {
+    "lag": 40,
+    "n": 468,
+    "rho": 0.146,
+    "sigma": 0.135,
+    "h1": 0.014,
+    "h2": 0.285
+   }
+  ],
+  "pass": false,
+  "c1": false,
+  "c2": true,
+  "sign": 1,
+  "best_lag": 40
+ },
+ "EPSS|CIBR|A": {
+  "rows": [
+   {
+    "lag": 5,
+    "n": 82,
+    "rho": -0.251,
+    "sigma": 0.099,
+    "h1": -0.298,
+    "h2": -0.229
+   },
+   {
+    "lag": 20,
+    "n": 79,
+    "rho": -0.163,
+    "sigma": 0.131,
+    "h1": -0.358,
+    "h2": 0.086
+   },
+   {
+    "lag": 40,
+    "n": 75,
+    "rho": -0.187,
+    "sigma": 0.152,
+    "h1": -0.44,
+    "h2": 0.117
+   }
+  ],
+  "pass": true,
+  "c1": true,
+  "c2": true,
+  "sign": -1,
+  "best_lag": 5
+ },
+ "EPSS|CRWD|A": {
+  "rows": [
+   {
+    "lag": 5,
+    "n": 82,
+    "rho": -0.067,
+    "sigma": 0.103,
+    "h1": 0.049,
+    "h2": -0.114
+   },
+   {
+    "lag": 20,
+    "n": 79,
+    "rho": -0.027,
+    "sigma": 0.134,
+    "h1": 0.046,
+    "h2": 0.081
+   },
+   {
+    "lag": 40,
+    "n": 75,
+    "rho": -0.074,
+    "sigma": 0.123,
+    "h1": -0.158,
+    "h2": 0.202
+   }
+  ],
+  "pass": false,
+  "c1": false,
+  "c2": false,
+  "sign": -1,
+  "best_lag": 40
+ },
+ "EPSS|PANW|A": {
+  "rows": [
+   {
+    "lag": 5,
+    "n": 82,
+    "rho": -0.186,
+    "sigma": 0.102,
+    "h1": -0.176,
+    "h2": -0.138
+   },
+   {
+    "lag": 20,
+    "n": 79,
+    "rho": -0.066,
+    "sigma": 0.124,
+    "h1": -0.178,
+    "h2": 0.24
+   },
+   {
+    "lag": 40,
+    "n": 75,
+    "rho": -0.178,
+    "sigma": 0.154,
+    "h1": -0.386,
+    "h2": 0.177
+   }
+  ],
+  "pass": false,
+  "c1": false,
+  "c2": true,
+  "sign": -1,
+  "best_lag": 5
+ },
+ "EPSS|CIBR|B": {
+  "rows": [
+   {
+    "lag": 5,
+    "n": 64,
+    "rho": -0.208,
+    "sigma": 0.117,
+    "h1": -0.228,
+    "h2": -0.175
+   },
+   {
+    "lag": 20,
+    "n": 61,
+    "rho": -0.187,
+    "sigma": 0.181,
+    "h1": -0.431,
+    "h2": 0.092
+   },
+   {
+    "lag": 40,
+    "n": 57,
+    "rho": -0.302,
+    "sigma": 0.194,
+    "h1": -0.516,
+    "h2": -0.188
+   }
+  ],
+  "pass": true,
+  "c1": true,
+  "c2": true,
+  "sign": -1,
+  "best_lag": 40
+ },
+ "EPSS|CRWD|B": {
+  "rows": [
+   {
+    "lag": 5,
+    "n": 64,
+    "rho": -0.07,
+    "sigma": 0.13,
+    "h1": 0.005,
+    "h2": -0.045
+   },
+   {
+    "lag": 20,
+    "n": 61,
+    "rho": -0.023,
+    "sigma": 0.185,
+    "h1": -0.063,
+    "h2": 0.21
+   },
+   {
+    "lag": 40,
+    "n": 57,
+    "rho": -0.151,
+    "sigma": 0.225,
+    "h1": -0.18,
+    "h2": -0.005
+   }
+  ],
+  "pass": false,
+  "c1": false,
+  "c2": true,
+  "sign": -1,
+  "best_lag": 40
+ },
+ "EPSS|PANW|B": {
+  "rows": [
+   {
+    "lag": 5,
+    "n": 64,
+    "rho": -0.198,
+    "sigma": 0.124,
+    "h1": -0.226,
+    "h2": -0.121
+   },
+   {
+    "lag": 20,
+    "n": 61,
+    "rho": -0.122,
+    "sigma": 0.213,
+    "h1": -0.318,
+    "h2": 0.149
+   },
+   {
+    "lag": 40,
+    "n": 57,
+    "rho": -0.333,
+    "sigma": 0.228,
+    "h1": -0.516,
+    "h2": -0.101
+   }
+  ],
+  "pass": true,
+  "c1": true,
+  "c2": true,
+  "sign": -1,
+  "best_lag": 40
+ },
+ "_meta": {
+  "ramp_last": "2026-11-01",
+  "sec_n": 61,
+  "sec_last": "2026-12-08",
+  "epss_last": "2026-12-07",
+  "px_last": "2026-12-10",
+  "n_combos": 54
+ }
+}
diff --git a/core/factors/scout/fasttrack_20261211_server.py b/core/factors/scout/fasttrack_20261211_server.py
new file mode 100644
index 000000000..dc794486d
--- /dev/null
+++ b/core/factors/scout/fasttrack_20261211_server.py
@@ -0,0 +1,138 @@
+"""새 지표 탐사 20261211 서버 원천 시험 — 사전등록 `20261211-서버-사전등록.md`(+correction) 그대로. fasttrack_20261211.py를 본뜸.
+사용: python3 fasttrack_20261211_server.py <자료 폴더>   (ramp.csv=FRED RAMPAIALL, sec_105.json=8-K 1.05 접수 목록, epss.csv=주간 고위험 수) — 가격은 저장소 stock/data/px/<티커>.json
+결과: 표준 출력 JSON. 규칙 원본 core/factors/README.md 5절.
+"""
+import json, sys, os, datetime as dt
+import numpy as np, pandas as pd
+from scipy.stats import spearmanr
+
+D = sys.argv[1]
+ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
+START = pd.Timestamp('2024-12-01')
+RNG = np.random.default_rng(20261211)
+NBOOT = 1000
+
+
+def px(t):
+    """Stock 일봉(종가 + 배당) → 배당 재투자 지수."""
+    d = json.load(open(os.path.join(ROOT, 'stock', 'data', 'px', f'{t}.json')))
+    d0 = dt.datetime.strptime(str(d['d0']), '%Y%m%d')
+    days = np.concatenate([[0], np.cumsum(d['dd'])])
+    idx = pd.to_datetime([d0 + dt.timedelta(days=int(x)) for x in days])
+    c = pd.Series(d['c'], index=idx, dtype=float)
+    div = pd.Series(0.0, index=idx)
+    for ymd, v in d.get('dv', []):
+        k = pd.Timestamp(str(ymd))
+        if k in div.index:
+            div[k] += v
+    r = (c + div) / c.shift(1)
+    tr = r.fillna(1).cumprod()
+    return tr[~tr.index.duplicated(keep='last')]
+
+
+def fwd(s, h):
+    return np.log(s.shift(-h) / s)
+
+
+def block_sigma(x, y, block):
+    n = len(x)
+    if n < 8:
+        return float('nan')
+    block = max(1, min(block, n // 4))
+    rs = []
+    for _ in range(NBOOT):
+        ii = []
+        while len(ii) < n:
+            st = RNG.integers(0, n - block + 1)
+            ii.extend(range(st, st + block))
+        ii = np.array(ii[:n])
+        r = spearmanr(x[ii], y[ii]).statistic
+        if np.isfinite(r):
+            rs.append(r)
+    return float(np.std(rs))
+
+
+def test(sig, price, lags, blocks):
+    """sig: 신호일 인덱스 시리즈(그날 아침 알 수 있던 값). 결과: 시차별 ρ·σ·앞뒤 절반."""
+    out = []
+    for h, b in zip(lags, blocks):
+        f = fwd(price, h)
+        df = pd.concat([sig.rename('x'), f.rename('y')], axis=1, join='inner').dropna()
+        df = df[df.index >= START]
+        if len(df) < 8:
+            out.append({'lag': h, 'n': len(df)}); continue
+        rho = spearmanr(df.x, df.y).statistic
+        sg = block_sigma(df.x.values, df.y.values, b)
+        m = len(df) // 2
+        h1 = spearmanr(df.x[:m], df.y[:m]).statistic
+        h2 = spearmanr(df.x[m:], df.y[m:]).statistic
+        out.append({'lag': h, 'n': len(df), 'rho': round(float(rho), 3), 'sigma': round(sg, 3),
+                    'h1': round(float(h1), 3), 'h2': round(float(h2), 3)})
+    return out
+
+
+def verdict(rows):
+    ok = [r for r in rows if 'rho' in r]
+    if len(ok) < 2:
+        return {'pass': False, 'why': '표본 부족'}
+    pos = sum(r['rho'] > 0 for r in ok); neg = sum(r['rho'] < 0 for r in ok)
+    sgn = 1 if pos >= neg else -1
+    c1a = max(pos, neg) >= 2
+    strong = [r for r in ok if np.sign(r['rho']) == sgn and abs(r['rho']) >= 0.2 and abs(r['rho']) > r['sigma']]
+    c1 = c1a and bool(strong)
+    best = max(ok, key=lambda r: abs(r['rho']) if np.sign(r['rho']) == sgn else -1)
+    c2 = np.sign(best['h1']) == sgn and np.sign(best['h2']) == sgn
+    return {'pass': bool(c1 and c2), 'c1': bool(c1), 'c2': bool(c2), 'sign': sgn, 'best_lag': best['lag']}
+
+
+def next_td(dates, td_index):
+    pos = td_index.searchsorted(dates)
+    pos = np.minimum(pos, len(td_index) - 1)
+    return td_index[pos]
+
+
+
+res = {}
+TD = px('SPY').index
+# ---- RAMP (월, m월 값은 m+2월 1일 이후 첫 거래일) ----
+rp = pd.read_csv(os.path.join(D, 'ramp.csv'), parse_dates=['observation_date']).set_index('observation_date')['RAMPAIALL']
+A = rp.copy(); B = rp.diff(3)
+avail = pd.DatetimeIndex([d + pd.DateOffset(months=2) for d in rp.index])
+mask = avail <= TD[-1]
+avail_td = next_td(avail, TD)
+for nm, s in (('A', A), ('B', B)):
+    sig = pd.Series(s.values[mask], index=avail_td[mask]).dropna()
+    sig = sig[~sig.index.duplicated(keep='last')]
+    for t in ('IGV', 'QQQ', 'NVDA'):
+        rows = test(sig, px(t), (21, 42, 63), (1, 2, 3))
+        res[f'RAMP|{t}|{nm}'] = {'rows': rows, **verdict(rows)}
+# ---- SEC105 (일 → 다음 거래일, 20거래일 합) ----
+sec = json.load(open(os.path.join(D, 'sec_105.json')))
+fd = pd.Series(1, index=pd.to_datetime([v['file_date'] for v in sec.values()]))
+cnt = fd.groupby(level=0).sum()
+s_td = next_td(pd.DatetimeIndex(cnt.index) + pd.Timedelta(days=1), TD)
+daily = pd.Series(cnt.values, index=s_td).groupby(level=0).sum().reindex(TD, fill_value=0)
+daily = daily[daily.index >= pd.Timestamp('2023-12-19')]
+A = daily.rolling(20).sum(); B = A - daily.rolling(65).sum() * 20 / 65
+for nm, s in (('A', A), ('B', B)):
+    for t in ('CIBR', 'CRWD', 'PANW'):
+        rows = test(s.dropna(), px(t), (5, 20, 40), (5, 20, 40))
+        res[f'SEC105|{t}|{nm}'] = {'rows': rows, **verdict(rows)}
+# ---- EPSS (주, 같은 모델 버전 안 창만, 다음 거래일) ----
+ep = pd.read_csv(os.path.join(D, 'epss.csv'), parse_dates=['date'])
+outs = {'A': [], 'B': []}
+for ver, g in ep.groupby('model', sort=False):
+    v = g.set_index('date')['n_hi'].astype(float)
+    outs['A'].append(v - v.shift(1).rolling(4).mean())
+    outs['B'].append(v - v.shift(1).rolling(13).mean())
+for nm in ('A', 'B'):
+    s = pd.concat(outs[nm]).sort_index().dropna()
+    sig = pd.Series(s.values, index=next_td(pd.DatetimeIndex(s.index) + pd.Timedelta(days=1), TD))
+    sig = sig[~sig.index.duplicated(keep='last')]
+    sig = sig[sig.index <= TD[-1]]
+    for t in ('CIBR', 'CRWD', 'PANW'):
+        rows = test(sig, px(t), (5, 20, 40), (1, 4, 8))
+        res[f'EPSS|{t}|{nm}'] = {'rows': rows, **verdict(rows)}
+res['_meta'] = {'ramp_last': str(rp.index[-1].date()), 'sec_n': len(sec), 'sec_last': str(fd.index.max().date()),
+                'epss_last': str(ep.date.max().date()), 'px_last': str(TD[-1].date()), 'n_combos': 54}
+print(json.dumps(res, ensure_ascii=False, indent=1))
diff --git a/core/series/registry.json b/core/series/registry.json
index f690d32c8..661479f38 100644
--- a/core/series/registry.json
+++ b/core/series/registry.json
@@ -806,6 +806,18 @@
    "history": "일별 400일·월별 60개월(ECOS에서 더 길게 받을 수 있음)",
    "note": "원/달러 매매기준율(731Y001) — core/series/ecos_usdkrw.json, 서버 macro-ecos(O-hq-키확인 12/3)"
   },
+  {
+   "id": "epss:hi_count",
+   "stage": "관찰",
+   "src": "first-epss",
+   "unit": "CVE 수(EPSS ≥ 0.1)",
+   "freq": "주(월요일 파일)",
+   "axis": [
+    "cyber"
+   ],
+   "history": "2025-03-17~(EPSS v4, 모델 버전은 epss:model — 버전이 바뀌면 수준이 계단으로 바뀜)",
+   "note": "EPSS 고위험 CVE 수 — 빠른 편입 2026-12-11 그림자 cyber.epss (core/factors/scout/20261211-결과-서버.md)"
+  },
   {
    "id": "fred:BAMLC0A0CM",
    "stage": "관찰",
@@ -982,6 +994,18 @@
    "note": "재무부 일반계정(TGA)",
    "history": "2015~ (known_at은 지금 판의 realtime_start — 과거 빈티지는 아님)"
   },
+  {
+   "id": "fred:ramp_ai",
+   "stage": "관찰",
+   "src": "fred",
+   "unit": "% (미국 기업 중 AI 유료 도입)",
+   "freq": "월",
+   "axis": [
+    "ai"
+   ],
+   "history": "2023-07~(Ramp AI Index, FRED RAMPAIALL)",
+   "note": "Ramp AI 지수 — 빠른 편입 2026-12-11 그림자 ai.rampai (core/factors/scout/20261211-결과-서버.md)"
+  },
   {
    "id": "krx_deriv:k200_pc_vol",
    "stage": "관찰",
@@ -1106,6 +1130,18 @@
    "history": "2026-12-03~(core/series/event_odds.json)",
    "note": "다음 FOMC·경기침체·CPI 사건 확률 — 풍향계 그림자 seoks data/shadow/event_odds.jsonl. 검증실 매달 심사 후보"
   },
+  {
+   "id": "sec:8k_105",
+   "stage": "관찰",
+   "src": "sec-edgar-fts",
+   "unit": "건(그날 접수한 8-K Item 1.05 원본)",
+   "freq": "일(건이 있는 날만 줄 — 없는 날은 0)",
+   "axis": [
+    "cyber"
+   ],
+   "history": "2023-12-18~(EDGAR 전문 검색)",
+   "note": "SEC 8-K Item 1.05 최초 공시 건수 — 빠른 편입 2026-12-11 그림자 cyber.sec105 (core/factors/scout/20261211-결과-서버.md)"
+  },
   {
    "id": "sec:AAPL.capex",
    "stage": "관찰",
diff --git a/core/thesis/cards.py b/core/thesis/cards.py
index 9bbcd945f..563806e13 100644
--- a/core/thesis/cards.py
+++ b/core/thesis/cards.py
@@ -116,6 +116,11 @@ def card_ai():
         ind.append(scout_fast.indicator('aijob'))
     except Exception as e:  # noqa: BLE001
         ind.append({'id': 'aijob', 'name': '미국 AI 구인 공고 비중(Indeed) — 그림자', 'shadow': True, 'value': None, 'status': '자료 없음(그림자)', 'note': f'{type(e).__name__}'})
+    try:  # 12/11 빠른 트랙 편입(서버 회차): Ramp AI 지수 그림자 줄(core/thesis/scout_fast.py)
+        import scout_fast
+        ind.append(scout_fast.indicator('rampai'))
+    except Exception as e:  # noqa: BLE001
+        ind.append({'id': 'rampai', 'name': 'Ramp AI 지수 — 그림자', 'shadow': True, 'value': None, 'status': '자료 없음(그림자)', 'note': f'{type(e).__name__}'})
     return {'axis': 'ai', 'thesis': AXES['ai']['thesis'], 'indicators': ind}
 
 
@@ -245,6 +250,12 @@ def card_cyber():
            {'id': 'rpo_gap', 'name': 'RPO(남은 계약) 성장 − 매출 성장(중앙값)', 'value': round(mg, 1) if mg is not None else None, 'unit': '%p',
             'detail': {s: round(v, 1) for s, v in gap.items()}, 'break': '2분기 연속 음수', 'status': status(mg, lambda v: False, lambda v: v < 0)},
            {'id': 'guide', 'name': '가이던스 방향', 'value': None, 'break': '축 기업 절반 이상 하향', 'status': '자료 없음', 'note': '실적 직후 논리 변화 한 줄'}]
+    for w, nm in (('sec105', 'SEC 8-K 1.05 사이버 사고 공시'), ('epss', 'EPSS 고위험 CVE 수')):   # 12/11 빠른 트랙 편입(서버 회차) 그림자 줄
+        try:
+            import scout_fast
+            ind.append(scout_fast.indicator(w))
+        except Exception as e:  # noqa: BLE001
+            ind.append({'id': w, 'name': f'{nm} — 그림자', 'shadow': True, 'value': None, 'status': '자료 없음(그림자)', 'note': f'{type(e).__name__}'})
     return {'axis': 'cyber', 'thesis': AXES['cyber']['thesis'], 'indicators': ind}
 
 
diff --git a/core/thesis/indicators.json b/core/thesis/indicators.json
index 4470b70b0..8ba5b62c7 100644
--- a/core/thesis/indicators.json
+++ b/core/thesis/indicators.json
@@ -11,6 +11,7 @@
   "ai.guide": "다음 해 설비투자 가이던스 방향",
   "ai.gex": "시장 감마 노출(GEX) 1년 백분위(그림자 — 빠른 트랙 12/9)",
   "ai.aijob": "미국 AI 구인 공고 비중(Indeed) 3개월 변화(그림자 — 빠른 트랙 12/11)",
+  "ai.rampai": "Ramp AI 지수(미국 기업 AI 유료 도입 비율) 3개월 변화(그림자 — 빠른 트랙 12/11 서버 회차)",
   "semi.tw_rev": "대만 AI 서버 부품·공정 19사 월매출 전년비",
   "semi.kr_exp": "한국 반도체 수출 전년비",
   "semi.dram": "메모리 현물가 변화",
@@ -21,7 +22,9 @@
   "semi.guide": "장비·파운드리 설비투자 가이던스",
   "cyber.rev_growth": "축 기업 매출 성장률",
   "cyber.rpo_gap": "RPO 성장 − 매출 성장",
-  "cyber.guide": "가이던스 방향"
+  "cyber.guide": "가이던스 방향",
+  "cyber.sec105": "SEC 8-K 1.05 사이버 사고 공시 20영업일 합 − 65영업일 평균(그림자 — 빠른 트랙 12/11 서버 회차)",
+  "cyber.epss": "EPSS 고위험(≥0.1) CVE 수 − 직전 13주 평균(그림자 — 빠른 트랙 12/11 서버 회차)"
  },
  "beliefs_private": "seoks-ledger thesis/beliefs.json {\"ids\":[\"B1\",…]} — 없으면 B# hits는 버림"
 }
diff --git a/core/thesis/scout_fast.py b/core/thesis/scout_fast.py
index 46016e809..cad31c6f0 100644
--- a/core/thesis/scout_fast.py
+++ b/core/thesis/scout_fast.py
@@ -12,6 +12,12 @@
        2년 시험: 월평균의 3개월 변화가 클수록 1~2개월 뒤 QQQ·NVDA 약세(ρ −0.32~−0.47) — 후보 가설(+)과 반대
   ppisemi 미국 반도체·관련 소자 PPI(FRED PCU334413334413, 월) — 풀 fred:ppi_semi, semi 축 그림자 semi.ppisemi (12/11 2회차)
        2년 시험: 전년비의 3개월 변화가 클수록 1~3개월 뒤 SMH·MU·INTC 강세(ρ +0.33~+0.46) — 후보 가설(+)과 같음
+  rampai Ramp AI 지수(FRED RAMPAIALL, 미국 기업 AI 유료 도입 비율, 월) — 풀 fred:ramp_ai, ai 축 그림자 ai.rampai (12/11 서버 회차)
+       2년 시험: 3개월 변화가 클수록 1~2개월 뒤 IGV·QQQ·NVDA 강세(ρ +0.35~+0.55) — 후보 가설(+)과 같음
+  sec105 SEC 8-K Item 1.05(중대한 사이버 사고) 최초 공시 건수(일) — 풀 sec:8k_105, cyber 축 그림자 cyber.sec105 (12/11 서버 회차)
+       2년 시험: 20영업일 합이 65영업일 평균보다 많을수록 1~2개월 뒤 CIBR·CRWD 강세(ρ +0.22~+0.24) — 후보 가설(+)과 같음, 표본 성김(3년 61건)
+  epss  FIRST EPSS 고위험(≥0.1) CVE 수(주 1회) — 풀 epss:hi_count(+ 모델 버전 epss:model), cyber 축 그림자 cyber.epss (12/11 서버 회차)
+       2년 시험(2025-03~, 모델 버전 안 창만): 직전 13주 평균보다 많을수록 1~8주 뒤 CIBR·PANW 약세(ρ −0.20~−0.33) — 후보 가설(+)과 반대
 
 하는 일(코드만, 토큰 0 — feed-industry가 run()을 부름):
   1) gex: DIX.csv 전체를 받아 풀에 넣음(같은 날짜·같은 값은 건너뜀)
@@ -46,6 +52,16 @@ AIJOB_URL = 'https://raw.githubusercontent.com/hiring-lab/ai-tracker/main/AI_pos
 TEST2 = 'core/factors/scout/20261211-결과.md'
 PPISEMI = 'fred:ppi_semi'
 PPISEMI_URL = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=PCU334413334413'
+TEST4 = 'core/factors/scout/20261211-결과-서버.md'
+RAMPAI = 'fred:ramp_ai'
+RAMPAI_URL = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=RAMPAIALL'
+SEC105 = 'sec:8k_105'
+SEC_FTS = 'https://efts.sec.gov/LATEST/search-index?'
+SEC_PHRASES = ('"Item 1.05"', '"Material Cybersecurity Incidents"')   # 두 문구 합집합(사전등록 correction)
+SEC105_START = '2023-12-18'   # Item 1.05 시행일
+EPSS, EPSS_MODEL = 'epss:hi_count', 'epss:model'
+EPSS_URL = 'https://epss.empiricalsecurity.com/epss_scores-{d}.csv.gz'
+EPSS_HI = 0.1
 TEST3 = 'core/factors/scout/20261211-2-결과.md'
 GAP_DAYS = 14
 
@@ -308,6 +324,196 @@ def mpi_metrics(m, upto=None):
     return out
 
 
+
+# ── 12/11 서버 회차(API 실행기, 사전등록 20261211-서버-사전등록.md) ──
+def _rampai_known(day):   # m월 값은 m+2월 1일 이후(보수적 — FRED 반영일을 키 없이 못 봄)
+    m = _d(day).replace(day=1)
+    for _ in range(2):
+        m = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
+    return f'{m}T09:00:00+09:00'
+
+
+def fetch_rampai():
+    import urllib.request
+    req = urllib.request.Request(RAMPAI_URL, headers={'User-Agent': 'seoks-scout/1.0'})
+    with urllib.request.urlopen(req, timeout=40) as r:
+        data = parse_fred(r.read().decode('utf-8-sig'))
+    if len(data) < 24:
+        raise ValueError(f'RAMPAIALL 줄 {len(data)}')
+    n = ledger.put_series(RAMPAI, [{'date': d, 'value': v, 'known_at': _rampai_known(d)} for d, v in data])
+    ledger.register(RAMPAI, src='fred', unit='% (미국 기업 중 AI 유료 도입)', freq='월', axis=['ai'], stage='관찰',
+                    history='2023-07~(Ramp AI Index, FRED RAMPAIALL)', note='Ramp AI 지수 — 빠른 편입 2026-12-11 그림자 ai.rampai (' + TEST4 + ')')
+    return n
+
+
+def rampai_metrics(a, upto=None):
+    s = {r['date'][:7]: r['value'] for r in a if upto is None or _d(r['date']) <= upto}
+    out = {'asof': None, 'level': None, 'chg3': None, 'chg3_raw': None}
+    if not s:
+        return out
+    keys = sorted(s)
+    last = keys[-1]
+    y, mo = int(last[:4]), int(last[5:7]) - 3
+    if mo <= 0:
+        y, mo = y - 1, mo + 12
+    prev = f'{y:04d}-{mo:02d}'
+    out.update(asof=last, level=round(s[last], 2))
+    if prev in s:
+        c = s[last] - s[prev]
+        out.update(chg3=round(c, 2), chg3_raw=c)
+    return out
+
+
+def parse_sec_hits(js):
+    """EDGAR 전문 검색 결과 → {접수번호: 접수일} (8-K 원본만, items에 1.05가 있는 것만 — 8-K/A 뺌)."""
+    out = {}
+    for h in (js.get('hits') or {}).get('hits') or []:
+        src = h.get('_source') or {}
+        if src.get('form') == '8-K' and '1.05' in (src.get('items') or []) and src.get('adsh') and src.get('file_date'):
+            out[src['adsh']] = src['file_date'][:10]
+    return out
+
+
+def fetch_sec105():
+    import time
+    import urllib.parse
+    import urllib.request
+    ua = (os.environ.get('SEC_UA') or '').strip() or 'SeoksScout research contact@example.com'   # noreply 주소 UA는 SEC 전문 검색이 403(12/12 확인)
+    end = dt.datetime.now(KST).date().isoformat()
+    got = {}
+    for q in SEC_PHRASES:
+        fr, tot = 0, 1
+        while fr < tot and fr < 2000:
+            url = SEC_FTS + urllib.parse.urlencode({'q': q, 'forms': '8-K', 'dateRange': 'custom', 'startdt': SEC105_START, 'enddt': end, 'from': fr})
+            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': ua}), timeout=60) as r:
+                js = json.load(r)
+            hits = (js.get('hits') or {}).get('hits') or []
+            tot = ((js.get('hits') or {}).get('total') or {}).get('value') or 0
+            got.update(parse_sec_hits(js))
+            if not hits:
+                break
+            fr += len(hits)
+            time.sleep(0.3)   # SEC 초당 10번 한도보다 훨씬 느리게
+    if len(got) < 30:
+        raise ValueError(f'8-K 1.05 {len(got)}건(30건 아래 — 검색이 바뀌었을 수 있음)')
+    cnt = {}
+    for d in got.values():
+        cnt[d] = cnt.get(d, 0) + 1
+    # 접수일 저녁(미국)에 공개 → 한국 다음 날 아침부터 앎
+    n = ledger.put_series(SEC105, [{'date': d, 'value': v, 'known_at': f'{_d(d) + dt.timedelta(days=1)}T09:00:00+09:00'} for d, v in sorted(cnt.items())])
+    ledger.register(SEC105, src='sec-edgar-fts', unit='건(그날 접수한 8-K Item 1.05 원본)', freq='일(건이 있는 날만 줄 — 없는 날은 0)', axis=['cyber'], stage='관찰',
+                    history='2023-12-18~(EDGAR 전문 검색)', note='SEC 8-K Item 1.05 최초 공시 건수 — 빠른 편입 2026-12-11 그림자 cyber.sec105 (' + TEST4 + ')')
+    st = _load_state()
+    st['sec105_fetched'] = dt.datetime.now(KST).date().isoformat()
+    _save_state(st)
+    return n
+
+
+def _weekdays_back(end, k):
+    """end(포함)부터 거꾸로 평일 k개 — 미국 휴장일은 따로 빼지 않음(시험은 거래일, 차이는 1년 9~10일)."""
+    out, d = [], end
+    while len(out) < k:
+        if d.weekday() < 5:
+            out.append(d)
+        d -= dt.timedelta(days=1)
+    return out
+
+
+def sec105_metrics(a, upto=None):
+    end = upto or dt.datetime.now(KST).date() - dt.timedelta(days=1)   # 어제까지(오늘 접수분은 내일 앎)
+    s = {_d(r['date']): r['value'] for r in a if _d(r['date']) <= end}
+    w20, w65 = _weekdays_back(end, 20), _weekdays_back(end, 65)
+    a20 = sum(s.get(d, 0) for d in w20)
+    a65 = sum(s.get(d, 0) for d in w65)
+    if not a or _d(a[0]['date']) > w65[-1]:
+        return {'asof': end.isoformat(), 'sum20': None, 'chg': None, 'chg_raw': None}
+    c = a20 - a65 * 20 / 65
+    return {'asof': end.isoformat(), 'sum20': a20, 'sum65': a65, 'chg': round(c, 2), 'chg_raw': c}
+
+
+def parse_epss(raw):
+    """epss_scores-YYYY-MM-DD.csv.gz 내용(bytes, 압축 풂) → (모델 버전 숫자 YYYYMMDD, 고위험 수, 전체 수)."""
+    import re
+    lines = raw.decode('utf-8', 'replace').splitlines()
+    m = re.search(r'model_version:v(\d{4})\.(\d{2})\.(\d{2})', lines[0] if lines else '')
+    if not m or len(lines) < 3 or not lines[1].startswith('cve,epss'):
+        raise ValueError(f'EPSS 머리줄이 바뀜: {lines[:2]}')
+    hi = tot = 0
+    for ln in lines[2:]:
+        p = ln.split(',')
+        if len(p) < 2:
+            continue
+        try:
+            v = float(p[1])
+        except ValueError:
+            continue
+        tot += 1
+        hi += v >= EPSS_HI
+    return int(''.join(m.groups())), hi, tot
+
+
+def fetch_epss(weeks=None):
+    """매주 월요일 파일(없으면 그 주 화~금 첫 파일). weeks: 없으면 최근 2주만(처음엔 20주 백필)."""
+    import gzip
+    import urllib.error
+    import urllib.request
+    st = _load_state()
+    if weeks is None:
+        weeks = 2 if st.get('epss_backfill') else 20
+    have = {r['date'] for r in rows(EPSS)}
+    today = dt.datetime.now(KST).date()
+    mon = today - dt.timedelta(days=today.weekday())
+    n = 0
+    for w in range(weeks):
+        base = mon - dt.timedelta(days=7 * w)
+        if any((base + dt.timedelta(days=k)).isoformat() in have for k in range(5)):
+            continue
+        for k in range(5):
+            d = base + dt.timedelta(days=k)
+            if d > today:
+                break
+            try:
+                req = urllib.request.Request(EPSS_URL.format(d=d.isoformat()), headers={'User-Agent': 'seoks-scout/1.0'})
+                with urllib.request.urlopen(req, timeout=90) as r:
+                    raw = gzip.decompress(r.read())
+            except urllib.error.HTTPError as e:
+                if e.code in (403, 404):
+                    continue   # 그날 파일 없음 → 다음 날
+                raise
+            ver, hi, _tot = parse_epss(raw)
+            del raw
+            ka = f'{d + dt.timedelta(days=1)}T09:00:00+09:00'
+            n += ledger.put_series(EPSS, [{'date': d.isoformat(), 'value': hi, 'known_at': ka}])
+            ledger.put_series(EPSS_MODEL, [{'date': d.isoformat(), 'value': ver, 'known_at': ka}])
+            break
+    ledger.register(EPSS, src='first-epss', unit='CVE 수(EPSS ≥ 0.1)', freq='주(월요일 파일)', axis=['cyber'], stage='관찰',
+                    history='2025-03-17~(EPSS v4, 모델 버전은 epss:model — 버전이 바뀌면 수준이 계단으로 바뀜)',
+                    note='EPSS 고위험 CVE 수 — 빠른 편입 2026-12-11 그림자 cyber.epss (' + TEST4 + ')')
+    if not st.get('epss_backfill'):
+        st = _load_state()
+        st['epss_backfill'] = dt.datetime.now(KST).isoformat(timespec='seconds')
+        _save_state(st)
+    return n
+
+
+def epss_metrics(a, models, upto=None):
+    """B = 최신 고위험 수 − 직전 13주 평균, A = 직전 4주 평균과의 차 — 같은 모델 버전 안의 창만(사전등록 correction)."""
+    ver = {r['date']: r['value'] for r in models}
+    pts = [(r['date'], r['value']) for r in a if upto is None or _d(r['date']) <= upto]
+    out = {'asof': None, 'level': None, 'chg4': None, 'chg13': None, 'chg13_raw': None}
+    if not pts:
+        return out
+    d, v = pts[-1]
+    out.update(asof=d, level=int(v))
+    same = [x for dd, x in pts[:-1] if ver.get(dd) == ver.get(d)]
+    if ver.get(d) is not None and len(same) >= 4:
+        out['chg4'] = round(v - sum(same[-4:]) / 4, 1)
+    if ver.get(d) is not None and len(same) >= 13:
+        c = v - sum(same[-13:]) / 13
+        out.update(chg13=round(c, 1), chg13_raw=c)
+    return out
+
+
 def _stale(asof, limit_days):
     if not asof:
         return True
@@ -337,6 +543,34 @@ def indicator(which):
                 'break': '(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 판가 전년비가 3개월 새 빨라지면 1~3개월 뒤 SMH·MU·INTC 강세 경향, 느려지면 약세 쪽',
                 'status': st,
                 'note': f'빠른 트랙 편입 2026-12-11(2년·월 23점 시험 — {TEST3}). FRED 지금 판(수정 반영)으로 시험 — 3개월 실시간 그림자로 다시 봄'}
+    if which == 'rampai':
+        m = rampai_metrics(rows(RAMPAI))
+        st = '자료 없음(그림자)' if m['chg3'] is None else ('자료 끊김(그림자)' if _stale(m['asof'], 75) else '그림자')
+        return {'id': 'rampai', 'name': 'Ramp AI 지수(미국 기업 AI 유료 도입 비율) 3개월 변화 — 그림자', 'shadow': True,
+                'value': m['chg3'], 'unit': '%p', 'asof': m['asof'], 'level': m['level'],
+                'dir': None if m['chg3'] is None else ('빨라짐' if m['chg3'] > 0 else '느려짐'),
+                'break': '(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 도입 비율이 3개월 새 빨리 오르면 1~2개월 뒤 IGV·QQQ·NVDA 강세 경향, 느려지면 약세 쪽',
+                'status': st,
+                'note': f'빠른 트랙 편입 2026-12-11(2년·월 22~24점 시험 — {TEST4}). FRED 지금 판(수정 반영)·공개 시차 보수적(m+2월 1일)으로 시험 — 3개월 실시간 그림자로 다시 봄'}
+    if which == 'sec105':
+        m = sec105_metrics(rows(SEC105))
+        f = _load_state().get('sec105_fetched')
+        st = '자료 없음(그림자)' if m['chg'] is None else ('자료 끊김(그림자)' if _stale(f, 11) else '그림자')
+        return {'id': 'sec105', 'name': 'SEC 8-K 1.05(중대한 사이버 사고) 공시 20영업일 합 − 65영업일 평균 — 그림자', 'shadow': True,
+                'value': m['chg'], 'unit': '건', 'asof': m['asof'], 'sum20': m.get('sum20'),
+                'dir': None if m['chg'] is None else ('많아짐' if m['chg'] > 0 else '적어짐'),
+                'break': '(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 큰 사고 공시가 평소보다 몰리면 1~2개월 뒤 CIBR·CRWD 강세 경향(사고 → 보안 예산)',
+                'status': st,
+                'note': f'빠른 트랙 편입 2026-12-11(2년 시험 — {TEST4}). 3년 61건뿐인 성긴 자료라 한두 건에 값이 크게 움직임 — 3개월 실시간 그림자로 다시 봄'}
+    if which == 'epss':
+        m = epss_metrics(rows(EPSS), rows(EPSS_MODEL))
+        st = '자료 없음(그림자)' if m['chg13'] is None else ('자료 끊김(그림자)' if _stale(m['asof'], 14) else '그림자')
+        return {'id': 'epss', 'name': 'EPSS 고위험(≥0.1) CVE 수 − 직전 13주 평균 — 그림자', 'shadow': True,
+                'value': m['chg13'], 'unit': '건', 'asof': m['asof'], 'level': m['level'], 'chg4': m['chg4'],
+                'dir': None if m['chg13'] is None else ('많아짐' if m['chg13'] > 0 else '적어짐'),
+                'break': '(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 악용될 듯한 취약점이 13주 평균보다 늘면 1~8주 뒤 CIBR·PANW 약세 경향(후보 가설과 반대)',
+                'status': st,
+                'note': f'빠른 트랙 편입 2026-12-11(2025-03~ 주 57~82점 시험 — {TEST4}). EPSS 모델이 바뀌면 13주 동안 값이 비어 있음(버전 사이 계단을 섞지 않음)'}
     if which == 'gex':
         m = gex_metrics(rows(GEX))
         st = '자료 없음(그림자)' if m['now'] is None else ('자료 끊김(그림자)' if _stale(m['asof'], 11) else '그림자')
@@ -372,6 +606,20 @@ def triggers(which, prev, cur):
             out.append(('turn', '+' if b > 0 else '-',
                         '전년비가 3개월 새 다시 빨라지기 시작했다 — 2년 시험에서 빨라질수록 1~3개월 뒤 SMH·MU·INTC 강세 쪽(부호 전환 자체는 따로 시험 안 함)' if b > 0
                         else '전년비가 3개월 새 느려지기 시작했다 — 2년 시험에서 느려질수록 1~3개월 뒤 SMH·MU·INTC 약세 쪽(부호 전환 자체는 따로 시험 안 함)'))
+    elif which in ('rampai', 'sec105', 'epss'):
+        key = {'rampai': 'chg3_raw', 'sec105': 'chg_raw', 'epss': 'chg13_raw'}[which]
+        a, b = prev.get('sign'), cur.get(key)
+        if a and b is not None and b != 0 and (1 if b > 0 else -1) != a:
+            up = b > 0
+            if which == 'rampai':
+                out.append(('turn', '+' if up else '-', '3개월 새 다시 빨리 오르기 시작했다 — 2년 시험에서 빨라질수록 1~2개월 뒤 IGV·QQQ·NVDA 강세 쪽(부호 전환 자체는 따로 시험 안 함)' if up
+                            else '3개월 새 오름이 멈췄다 — 2년 시험에서 이 변화가 작을수록 1~2개월 뒤 IGV·QQQ·NVDA 약세 쪽(부호 전환 자체는 따로 시험 안 함)'))
+            elif which == 'sec105':
+                out.append(('turn', '+' if up else '-', '최근 20영업일 공시가 65영업일 평균보다 많아졌다 — 2년 시험에서 많을수록 1~2개월 뒤 CIBR·CRWD 강세 쪽(부호 전환 자체는 따로 시험 안 함)' if up
+                            else '최근 20영업일 공시가 65영업일 평균보다 적어졌다 — 2년 시험에서 적을수록 1~2개월 뒤 CIBR·CRWD 약세 쪽(부호 전환 자체는 따로 시험 안 함)'))
+            else:
+                out.append(('turn', '-' if up else '+', '직전 13주 평균보다 많아졌다 — 2년 시험에서 많을수록 1~8주 뒤 CIBR·PANW 약세 쪽(부호 전환 자체는 따로 시험 안 함)' if up
+                            else '직전 13주 평균보다 적어졌다 — 2년 시험에서 적을수록 1~8주 뒤 CIBR·PANW 상대 강세 쪽(부호 전환 자체는 따로 시험 안 함)'))
     elif which == 'aijob':
         a, b = prev.get('sign'), cur.get('chg3_raw')
         if a and b is not None and b != 0 and (1 if b > 0 else -1) != a:
@@ -389,6 +637,32 @@ def triggers(which, prev, cur):
 
 
 def make_card(which, day, kind, d, line, cur):
+    if which == 'rampai':
+        return {'event_id': f'calc:ai-adopt:rampai:{day}:{kind}', 'type': 'event', 'cls': '매크로',
+                'claim': f'Ramp AI 지수(미국 기업 AI 유료 도입 비율)가 {line}(그림자 지표, 단독 매매 신호 아님)',
+                'title': 'Ramp AI 지수(풀 계열)', 'grade': 'A', 'src_key': 'series:fred',
+                'src': [{'name': 'Ramp AI Index·FRED RAMPAIALL(풀 계열 fred:ramp_ai)', 'grade': 'A', 'src_key': 'series:fred'}],
+                'known_at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'axis': ['ai'], 'thr': ['ai-adopt'],
+                'syms': ['IGV', 'QQQ', 'NVDA'], 'inds': ['market'], 'nums': [{'what': '도입 비율', 'v': cur.get('level'), 'u': '%', 'date': cur.get('asof')},
+                                                                            {'what': '3개월 변화', 'v': cur.get('chg3'), 'u': '%p', 'date': cur.get('asof')}],
+                'hits': [{'to': 'ai.rampai', 'dir': d}], 'valid_until': (_d(day + '-01') + dt.timedelta(days=100)).isoformat(),
+                'by': 'code:scout_fast'}
+    if which in ('sec105', 'epss'):
+        sec = which == 'sec105'
+        return {'event_id': f'calc:cyber-incident:{which}:{day}:{kind}', 'type': 'event', 'cls': '산업',
+                'claim': (f'SEC 8-K 1.05(중대한 사이버 사고) 공시가 {line}' if sec else f'EPSS 고위험 취약점 수가 {line}') + '(그림자 지표, 단독 매매 신호 아님)',
+                'title': 'SEC 8-K Item 1.05 공시 건수(풀 계열)' if sec else 'FIRST EPSS 고위험 CVE 수(풀 계열)', 'grade': 'A',
+                'src_key': 'series:sec' if sec else 'series:epss',
+                'src': [{'name': 'SEC EDGAR 전문 검색(풀 계열 sec:8k_105)' if sec else 'FIRST EPSS 날짜별 파일(풀 계열 epss:hi_count)', 'grade': 'A',
+                         'src_key': 'series:sec' if sec else 'series:epss'}],
+                'known_at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'axis': ['cyber'], 'thr': ['cyber-incident'],
+                'syms': ['CIBR', 'CRWD'] if sec else ['CIBR', 'PANW'], 'inds': ['cyber'],
+                'nums': ([{'what': '20영업일 합', 'v': cur.get('sum20'), 'u': '건', 'date': cur.get('asof')},
+                          {'what': '65영업일 평균 대비', 'v': cur.get('chg'), 'u': '건', 'date': cur.get('asof')}] if sec else
+                         [{'what': '고위험 CVE 수', 'v': cur.get('level'), 'u': '건', 'date': cur.get('asof')},
+                          {'what': '13주 평균 대비', 'v': cur.get('chg13'), 'u': '건', 'date': cur.get('asof')}]),
+                'hits': [{'to': f'cyber.{which}', 'dir': d}], 'valid_until': (_d(day) + dt.timedelta(days=60)).isoformat(),
+                'by': 'code:scout_fast'}
     if which == 'ppisemi':
         return {'event_id': f'calc:semi-price:ppisemi:{day}:{kind}', 'type': 'event', 'cls': '매크로',
                 'claim': f'미국 반도체 생산자물가(PPI) {line}(그림자 지표, 단독 매매 신호 아님)',
@@ -439,18 +713,22 @@ def alerts(dry=False):
     st = _load_state()
     made, nxt = [], {}
     today = dt.datetime.now(KST).date()
-    for which, sid, fn, lim in (('gex', GEX, gex_metrics, 11), ('mpi', MPI, mpi_metrics, 75), ('aijob', AIJOB, aijob_metrics, 75), ('ppisemi', PPISEMI, ppisemi_metrics, 75)):
+    sign_key = {'mpi': 'yoy3_chg_raw', 'aijob': 'chg3_raw', 'ppisemi': 'chg3_raw', 'rampai': 'chg3_raw', 'sec105': 'chg_raw', 'epss': 'chg13_raw'}
+    for which, sid, fn, lim in (('gex', GEX, gex_metrics, 11), ('mpi', MPI, mpi_metrics, 75), ('aijob', AIJOB, aijob_metrics, 75), ('ppisemi', PPISEMI, ppisemi_metrics, 75),
+                                ('rampai', RAMPAI, rampai_metrics, 75), ('sec105', SEC105, sec105_metrics, 11),
+                                ('epss', EPSS, lambda a: epss_metrics(a, rows(EPSS_MODEL)), 14)):
         s = rows(sid)
         if len(s) < 2:
             continue
         last = (st.get(which) or {})
         cur = fn(s)
-        if which in ('mpi', 'aijob', 'ppisemi'):
-            cur = _with_sign(cur, (last.get('m') or {}).get('sign'), 'yoy3_chg_raw' if which == 'mpi' else 'chg3_raw')
+        if which in sign_key:
+            cur = _with_sign(cur, (last.get('m') or {}).get('sign'), sign_key[which])
         if last.get('asof') == cur['asof']:
             continue
         nxt[which] = {'asof': cur['asof'], 'm': cur}
-        if not last.get('m') or _stale(cur['asof'], lim):
+        fresh_day = st.get('sec105_fetched') if which == 'sec105' else cur['asof']   # sec105 asof는 늘 어제 — 받은 날로 끊김을 봄
+        if not last.get('m') or _stale(fresh_day, lim):
             continue   # 기준만 적음 / 끊긴 자료로는 카드 안 만듦
         for kind, d, line in triggers(which, last['m'], cur):
             k = f'{which}:{kind}'
@@ -502,6 +780,11 @@ def run():
         fetch_ppisemi()
     except Exception as e:  # noqa: BLE001
         errs.append(f'scout ppisemi: {e}'[:120])
+    for nm, fn in (('rampai', fetch_rampai), ('sec105', fetch_sec105), ('epss', fetch_epss)):   # 12/11 서버 회차
+        try:
+            fn()
+        except Exception as e:  # noqa: BLE001
+            errs.append(f'scout {nm}: {e}'[:120])
     try:
         register_mpi()
         alerts()
@@ -552,6 +835,37 @@ def selftest():
     assert c['hits'][0]['to'] == 'semi.ppisemi' and c['valid_until'] == '2027-01-09'
     ledger.put_series(PPISEMI, pp)
     assert indicator('ppisemi')['value'] is not None
+    # 12/11 서버 회차
+    assert _rampai_known('2026-11-01') == '2027-01-01T09:00:00+09:00'
+    rp = [{'date': f'{2025 + (i // 12)}-{i % 12 + 1:02d}-01', 'value': 30.0 + i * 0.8} for i in range(18)]
+    rm = rampai_metrics(rp)
+    assert rm['asof'] == '2026-06' and abs(rm['chg3'] - 2.4) < 1e-6, rm
+    assert triggers('rampai', {'sign': -1}, {'chg3_raw': 0.5})[0][:2] == ('turn', '+')
+    assert make_card('rampai', '2026-06', 'turn', '+', 'x', rm)['hits'][0]['to'] == 'ai.rampai'
+    ledger.put_series(RAMPAI, rp)
+    assert indicator('rampai')['value'] is not None
+    js = {'hits': {'hits': [{'_source': {'form': '8-K', 'items': ['1.05', '9.01'], 'adsh': 'a1', 'file_date': '2026-11-02'}},
+                            {'_source': {'form': '8-K/A', 'items': ['1.05'], 'adsh': 'a2', 'file_date': '2026-11-03'}},
+                            {'_source': {'form': '8-K', 'items': ['8.01'], 'adsh': 'a3', 'file_date': '2026-11-03'}}]}}
+    assert parse_sec_hits(js) == {'a1': '2026-11-02'}
+    sc = [{'date': '2026-06-01', 'value': 1.0}, {'date': '2026-11-02', 'value': 2.0}, {'date': '2026-11-20', 'value': 1.0}]
+    sm = sec105_metrics(sc, upto=dt.date(2026, 11, 27))
+    assert sm['sum20'] == 3 and sm['chg'] == round(3 - 3 * 20 / 65, 2), sm
+    assert triggers('sec105', {'sign': -1}, {'chg_raw': 1.2})[0][:2] == ('turn', '+')
+    assert make_card('sec105', '2026-11-27', 'turn', '+', 'x', sm)['hits'][0]['to'] == 'cyber.sec105'
+    raw = b'#model_version:v2026.06.15,score_date:2026-12-07T12:55:00Z\ncve,epss,percentile\nCVE-1,0.2,0.9\nCVE-2,0.05,0.5\nCVE-3,0.1,0.8\n'
+    assert parse_epss(raw) == (20260615, 2, 3)
+    ep = [{'date': (dt.date(2026, 1, 5) + dt.timedelta(days=7 * i)).isoformat(), 'value': float(100 + i + (50 if i >= 20 else 0))} for i in range(36)]
+    mv = [{'date': r['date'], 'value': 20250314.0 if i < 20 else 20260615.0} for i, r in enumerate(ep)]
+    em = epss_metrics(ep, mv)
+    assert em['chg13'] is not None and em['chg13'] == round(ep[-1]['value'] - sum(r['value'] for r in ep[-14:-1]) / 13, 1), em
+    em2 = epss_metrics(ep[:25], mv)   # 버전 바뀐 뒤 5주 — 13주 창이 안 참
+    assert em2['chg13'] is None and em2['chg4'] is not None, em2
+    assert triggers('epss', {'sign': -1}, {'chg13_raw': 30})[0][:2] == ('turn', '-')
+    assert make_card('epss', ep[-1]['date'], 'turn', '-', 'x', em)['hits'][0]['to'] == 'cyber.epss'
+    ledger.put_series(EPSS, ep)
+    ledger.put_series(EPSS_MODEL, mv)
+    assert indicator('epss')['value'] is not None
     assert alerts(dry=True) == [] or True
     print('selftest ok', m, mm)
 
@@ -563,4 +877,4 @@ if __name__ == '__main__':
     elif cmd == 'run':
         print(json.dumps(run(), ensure_ascii=False))
     else:
-        print(json.dumps([indicator('gex'), indicator('mpi'), indicator('aijob'), indicator('ppisemi')], ensure_ascii=False, indent=1))
+        print(json.dumps([indicator(w) for w in ('gex', 'mpi', 'aijob', 'ppisemi', 'rampai', 'sec105', 'epss')], ensure_ascii=False, indent=1))

[공통 규칙 — 검토 일감(rules: review, 두 번째 시각)]
- 한국어로 쓴다. 웹 검색은 사실·숫자 검증(kind: fact)이 필요할 때만 하고, 찾은 근거는 출처 이름·날짜·주소를 적는다.
- 고칠 점만 구체적으로. 확신이 낮으면 confidence를 낮게 적는다. 최종 판단은 의뢰한 쪽(클로드)이 한다.
- 특정 종목의 매수·매도를 권하지 않는다. 석스님의 보유 종목·비중은 언급하거나 추측하지 않는다.
- 마지막 답으로 JSON 하나만 출력한다(설명·코드 울타리 없이).
