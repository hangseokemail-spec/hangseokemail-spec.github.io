# r2-C (위험) — 2026-11-26 판 2라운드 (미국 11/25 종가 기준)

- **판단 한 줄**: 셋 다 '축소'로 모였다. 남은 쟁점은 "얼마나"가 아니라 "언제, 어떤 값에"다. 반일장(11/27) 시장가는 현금성만 쓰고, 주식 시작분은 11/30 시가로 미룬다. 2차 분할은 FOMC 뒤(12/10)로 묶는다. 낙폭은 `nav_dd_ge`로 포트 단위에서 막는다.
- **국면**: 축소 (r1과 같음)
- **확신도**: 66 (r1 68에서 조금 낮춤 — 아래 1-1 A의 공포탐욕 지적을 받아들임)
- **불명료**: 아님
- **노출 변경**: m1 32% → **45%**(11/30 시가 14% + 1차 지정가 31%, 끝까지 가면 약 95%). m2 28% → **32%**(11/30 시가 22% + 1차 지정가 일부, 끝까지 가면 약 78%).
- **r1에서 고친 것**: 묶음 밖에서 계산한 숫자(SPY·QQQ 이동평균, 2025년 SPY 경로, 11/20 SPY·QQQ 종가)를 모두 뺐다. 이동평균은 `sma_*` 조건으로만 쓴다. 가격 손절은 묶음·원자료에 있는 값(현황판 장중 저점 SPY 696.275·QQQ 608.665, Picker 지지·손절)만 쓴다.

---

## 1. 두 메모에 대한 동의·반박

### 1-1. A(국면)에 대해

**동의**
- **'방어가 아닌 축소'라는 결론.** A가 낸 근거 셋은 C가 r1에서 빠뜨렸다.
  - 금융여건지수 -0.444(느슨)
  - 달러 6개월 상승률 4.53%(경고선 5% 아래)
  - 하이일드 수준은 아직 3.76%·4% 아래
  - 출처: [현황판 lq](https://hangseokemail-spec.github.io/seoks/?tab=lq&date=2026-11-25)
- **공포탐욕 16(극단적 공포).** 출처: [Paper 총평](https://hangseokemail-spec.github.io/news/#/2026-11-26/column), 현황판 tc 코멘트. 여기서 C가 놓친 문제가 하나 드러난다. **Picker 꼭지·바닥 사실표에는 '공포탐욕(현황판)': null로 들어가 있다**([Picker](https://hangseokemail-spec.github.io/chart/)). 바닥 점수의 '심리 극단' 항목(8점)이 공포탐욕 없이 매겨진 것이다. 그러니 바닥 21은 실제보다 낮게 나왔을 수 있다. 이것이 확신도를 2 낮추고 m1 시작분을 0%에서 14%로 올린 첫째 이유다.
  - **대안**: Picker의 market_turn 계산에 현황판 공포탐욕 값을 연결한다(chart 작업 몫).
- **두 바늘은 재는 기간이 달라서 엇갈린다.** 풍향계는 3개월, Picker 꼭지는 2~4주를 잰다. 그래서 "앞 2주는 위험, 3개월은 기회"로 정리한 것에 동의한다. 이것이 'FOMC 전에는 1차만, 뒤에 2차'라는 `not_before` 설계의 바탕이다.
- **SPY 200일선 아래(-1.93%)**: Picker 시장 특징 spy_d200 -0.0193. C가 r1에서 Stock 시세로 계산했던 사실을 묶음 안 숫자로 바꿔 준다.
- **QQQ 손절 608, SPY 손절 696**: 근거는 11/25 장중 저점이다([현황판 board](https://hangseokemail-spec.github.io/seoks/?tab=board&date=2026-11-25) 장중 자료 QQQ 608.665, SPY 696.275). 약세장 문턱 날의 저점이라는 뜻이 분명하고, 손절까지 거리가 짧아 손실이 작게 묶인다(QQQ 종가 633.93 기준 -4.1%). 채택한다.

**반박**
1. **A m1 QQQ 15% 11/27 시가 매수 — 반대(가장 큰 반대).**
   - A 스스로 "11/27은 거래가 얇아 FTD가 나와도 믿기 어렵다"고 썼다. 그날 시가에 포트의 15%를 시장가로 사는 것은 그 판단과 어긋난다.
   - 반등 시도는 3일째인데 11/23 이후 이틀 연속 밀렸다(S&P 500 7,237.17 → 7,201.09 → 7,182.78, [현황판 board](https://hangseokemail-spec.github.io/seoks/?tab=board&date=2026-11-25)).
   - **대안**: QQQ 7%를 `not_before` 2026-11-30 시장가로 넣고 손절 608을 건다. 나머지는 SPY 200일선·50일선 회복 사다리로 채운다. 손절이 나면 잃는 몫은 총자산의 약 0.3%다.
2. **A m1 LLY 7%·PANW 6%·GILD 6% 반일장 시장가 — 반대.**
   - Picker 사요? 마요?는 세 종목 모두 '기다려요'다. PANW는 지금 손익비 0.19([Picker #PANW](https://hangseokemail-spec.github.io/chart/#PANW)).
   - LLY 손절 1,208은 종가 1,392.22에서 -13.2%다. 7%+4%를 담으면 손절 한 번에 총자산 약 1.4%를 잃는다.
   - **대안**:
     - LLY는 4%를 11/30 시가에, 5%를 지정가 1,331.60에 넣는다. 손절은 Picker 앱 손절 1,248.46에 맞춰 1,248로 한다.
     - GILD는 3%를 11/30 시가에, 3%를 지지 171.8 지정가에 넣는다.
     - PANW는 지정가만 쓴다.
3. **A m1 MU 450.3 지정가 — 반대.**
   - 450.30에 닿는다는 것은 MU가 -25% 더 빠진다는 뜻이다(601.25 기준). 그때는 꼭지 '심각'이나 포트 낙폭 조건이 QQQ를 팔고 있을 날이다. 한쪽에서 베타를 덜고 다른 쪽에서 베타 3.68(Picker #MU)짜리를 사는 꼴이다.
   - 12/17 실적도 남아 있다([Picker #MU](https://hangseokemail-spec.github.io/chart/#MU)).
   - **대안**: 12/17 실적 뒤 판에서 다시 본다.
4. **A m1 CRWD 196.41 — 반대.**
   - 영업이익률 -0.51%, 선행PER 127.02다. 50일선 아래이고 SEPA도 탈락이다.
   - 손절 163.67은 지정가에서 -16.7%다([Picker #CRWD](https://hangseokemail-spec.github.io/chart/#CRWD) · [TOP100](https://hangseokemail-spec.github.io/top100/#co-crwd)).
   - 12/9 인상 앞에서 이익이 없는 고PER주의 넓은 손절은 m1 손실 한도(종목당 1% 안팎)를 넘는다.
5. **A m1 MSFT 475.91 — 반대(종목 칸 문제).**
   - 회사는 좋다. 하지만 QQQ 안에 이미 들어 있고, 손절 418은 -12.2%로 넓다.
   - 10칸 상한 안에서 B가 남겨 둔 AVGO(12/10 판) 칸을 지키는 쪽이 낫다.
6. **A m2 GLD 6% + 손절 `sma_below` GLD 50 — 반대.**
   - SEOKONOMY는 지난주 금·은·비트코인까지 함께 팔렸다고 썼다([SEOKONOMY](https://hangseokemail-spec.github.io/news/seokonomy/)). 11/25 하루의 +1.57%로 '분리'를 확인하기는 이르다.
   - 더 큰 문제는 엔진이다. Stock 시세로 보면 GLD는 지금 50일선 아래에 있다(숫자는 묶음 밖이라 적지 않는다). 엔진이 11/27 종가에 `sma_below`를 판정하면 **사자마자 다음 장에 손절이 발동**해 수수료만 낸다.
   - **대안**: 보험 몫은 SGOV와 저베타 ETF(XLP·XLV)로 대신한다.
7. **A m2 JNJ·KO·XOM 지정가 — 반대(겹침).**
   - JNJ에는 12/8 설명회가 있다. KO는 XLP, JNJ는 XLV 안에 이미 있다.
   - XOM과 B의 CVX는 같은 보험이다. 지정가가 종가에 더 가까운 CVX(204.31, -3.1%) 하나만 쓴다.
8. **A m2 SGOV frac 0.6 매도 짝 주문 — 필요 없어짐.** 엔진이 이제 매수 현금이 모자라면 SGOV를 자동으로 판다(COMMITTEE 5절). 짝 주문은 지우고 SPY 매수만 건다.

### 1-2. B(병목)에 대해

**동의**
- **'돈은 주식을 떠나지 않고 AI를 떠났다'.** RS 90+ 가운데 50일선 위를 지킨 다섯이 모두 헬스케어·결제이고, 방어 순환이 20점 만점이다([Picker](https://hangseokemail-spec.github.io/chart/)). 두 모델 모두 이 묶음을 핵심으로 둔다.
- **빚으로 크는 AI 인프라(ORCL·CRWV)·전력주(GEV RS 13, VRT RS 4, CEG RS 7)는 0%.** 같은 의견이다.
- **TXN 266 지정가, 손절 247.** 지지 265.31(8번 닿음)이 200일선 264.92와 겹치고, 손익비는 약 2.0이다([Picker #TXN](https://hangseokemail-spec.github.io/chart/#TXN)). 찬성한다. 다만 Picker 베타가 2.09라 7%를 5%로 줄인다.
- **TSM은 사요? 마요? 비율 그대로(1차 작게, 2차 크게).** 찬성한다. 2차 289.78은 사요? 마요?가 "FOMC 결과 뒤 종가로 확인"이라 했으니([Picker #TSM](https://hangseokemail-spec.github.io/chart/#TSM)) `not_before` 2026-12-10을 붙인다.
- **CB(Picker 베타 -0.37, ATR 1.79%, 손절 356.78)와 CVX 지정가.** m2 낙폭을 줄이는 데 맞다([Picker #CB](https://hangseokemail-spec.github.io/chart/#CB) · [#CVX](https://hangseokemail-spec.github.io/chart/#CVX)). 찬성한다.
- **AVGO 칸을 12/10 판을 위해 비워 두기.** 찬성한다. m1을 9종목으로 맞췄다.

**반박**
1. **B의 `wind_pct_le` 77 → m1 QQQ 전량, m2 SPY 절반 — 반대.**
   - 풍향계 '역풍'(45 미만)은 3년 표본 779일 가운데 541일, 가장 흔한 상태다.
   - 역풍의 60일 뒤 S&P 500은 평균 +3.72%, 승률 81%다([풍향계](https://hangseokemail-spec.github.io/seoks/?tab=wind&date=2026-11-25), wind.json stats). 역풍에 들어섰다고 전량을 파는 것은 평범한 날에 파는 것이다.
   - 20일 뒤 성적이 마이너스인 구간은 '강한 역풍'(30 미만)뿐이다(S&P 500 -0.2%, 승률 54% / 나스닥 100 -0.75%, 승률 44%).
   - **대안**: 새 조건 `wind_score_le` 30 → QQQ·SPY 30% 덜기.
2. **B m1 PANW close_above 368.49 추가 4%, TSM close_above 369.15 추가 5% — 반대.**
   - 돌파를 사는 것 자체는 맞다. 하지만 손절이 그대로 PANW 286(돌파가에서 -22%), TSM 266(-28%)이라 이 몫만 손실이 너무 크다.
   - **대안**: 돌파가 실제로 나오면 그날 판에서 돌파 뒤 지지(PANW 365.44, TSM 369.15 아래)를 새 손절로 다시 건다.
   - LLY close_above 1,475.25는 손절 1,248까지 -15%다. 그래도 3%로 줄이면 0.46%라 찬성한다.
3. **B m1·m2 MU 450.3 — 반대.** 이유는 A에 대한 반박 3과 같다.
4. **B m1 PANW 4%·LLY 6%, m2 SPY 15%·LLY 5% 반일장 시장가 — 반대.**
   - 근거는 B 스스로 쓴 체결 규칙("반일장은 거래가 얇다")이다.
   - **대안**: 시작분을 `not_before` 2026-11-30으로 미룬다. m2의 LLY는 XLV로 대신한다. 12/7 단일 종목 이벤트와 손절 -13% 때문이다.
5. **B m2 SPY에 가격 손절이 없다.** 꼭지 '심각'은 80점이 넘어야 켜진다. 지금 68에서 거기까지 가는 동안 SPY는 무방비다.
   - **대안**: A의 696(11/25 장중 저점) 손절과 `nav_dd_ge` 4를 함께 건다.
6. **B의 손절 ABBV 255·V 379 — 반대(좁힘).**
   - ABBV 280.27→255는 -9.0%다. 가장 단단한 지지 262.2 바로 아래인 262로 좁힌다.
   - V는 Picker 앱 손절 387.35에 맞춰 387로 한다([Picker #V](https://hangseokemail-spec.github.io/chart/#V)).

### 1-3. 세 메모가 함께 놓친 것
- **12/1~12/4 FTD 판정 규칙.** 반일장(11/27)은 FTD로 치지 않는다. 정상장 12/1~12/4에 지수가 +1.7% 이상 오르고 거래량이 전날보다 많으면, 다음 판에서 사다리 한 칸(QQQ 10%·SPY 12%)을 앞당긴다.
- **조건 주문은 한 번 발동하면 끝난다.** 판마다 손절·사다리를 다시 걸어야 한다. 주문 파일 맨 앞에 '재무장' 항목을 두자.

---

## 2. 바꾼 판단

| 항목 | r1 | r2 | 바꾼 이유 |
|---|---|---|---|
| 확신도 | 68 | 66 | Picker 바닥 점수에 공포탐욕 16이 빠져 있다(A) |
| m1 노출 | 32 | 45 | 바닥 점수가 낮게 나왔을 수 있고, 손절이 짧은 QQQ 시작분은 위험이 작다(A·B) |
| m2 노출 | 28 | 32 | SPY 시작분 8%. 손절 696이면 잃는 몫이 0.25%뿐이라 받아들인다 |
| 반일장 | 지정가만 | 주식 시장가는 `not_before` 11/30 | 새 엔진 기능 |
| 2차 분할 | 다음 판 | `not_before` 12/10 | 새 엔진 기능, 사요? 마요?의 FOMC 확인과 같은 뜻 |
| SPY 지수 손절 | `sma_below` 200 | `close_below` 696 | 시작분을 200일선 아래에서 들고 있으므로 `sma_below` 200은 바로 발동한다 |
| 사다리 재원 | 현금으로 따로 | SGOV 자동 매도 | 새 엔진 기능 |
| 포트 낙폭 | 사람이 판정 | `nav_dd_ge` | 새 엔진 기능(C 제안 반영) |
| 풍향계 | `wind_pct_le` 40 | `wind_score_le` 30 | 점수 조건이 생겼고, 3년 표본에서 '강한 역풍'만 20일 성적이 마이너스 |

---

## 3. 두 모델의 최종 제안 포트

공통:
- 11/27 반일장에 체결되는 것은 SGOV 시장가와 지정가뿐이다. 주식 시장가는 `not_before` 2026-11-30이다.
- 1차 지정가는 12/8(FOMC 전날)까지 유효하다. 2차 지정가는 `not_before` 2026-12-10이다.
- 대기 몫은 SGOV에 둔다(엔진이 자동으로 팔아 채운다).

### m1 Alpha — 노출 45% (11/30 시가 14% + 1차 지정가 31%) · 끝까지 가면 약 95% · 9종목(AVGO 칸 비움)

| 종목 | 비중 | 진입 | 가격 | 기한 | 손절(종가) | 근거 |
|---|---|---|---|---|---|---|
| SGOV | 55% | 시장가(11/27) | — | — | — | 대기 현금. 매수 때 엔진이 자동으로 판다 |
| QQQ | 7% | 시장가 `not_before` 11/30 | — | — | 608 | 반등 베타. 11/25 장중 저점 608.665 · [Paper h1](https://hangseokemail-spec.github.io/news/#/2026-11-26/hot/h1) · [현황판 board](https://hangseokemail-spec.github.io/seoks/?tab=board&date=2026-11-25) |
| LLY | 4% | 시장가 `not_before` 11/30 | — | — | 1,248 | RS 92, 50일선 위, 영업이익률 51.25% · [Picker #LLY](https://hangseokemail-spec.github.io/chart/#LLY) · [TOP100](https://hangseokemail-spec.github.io/top100/#co-lly) |
| LLY | +5% | 지정가 | 1,331.60 | 12/4(12/7 이벤트 전) | 〃 | 사요? 마요? 1차 = 첫 지지 |
| LLY | +3% | 조건 `close_above` LLY 1,475.25 | — | — | 〃 | 52주 고점 돌파 확인(B) |
| GILD | 3% | 시장가 `not_before` 11/30 | — | — | 159.25 | RS 94, 50일선 위, 베타 0.25 · [Picker #GILD](https://hangseokemail-spec.github.io/chart/#GILD) · [TOP100](https://hangseokemail-spec.github.io/top100/#co-gild) |
| GILD | +3% | 지정가 | 171.80 | 12/8 | 〃 | 첫 지지 |
| ABBV | 4% | 지정가 | 291.40 | 12/8 | 262 | RS 93, 선행PER 18.11, 베타 -0.12 · [Picker #ABBV](https://hangseokemail-spec.github.io/chart/#ABBV) · [TOP100](https://hangseokemail-spec.github.io/top100/#co-abbv) |
| ABBV | +3% | 지정가 | 280.27 | 12/18 | 〃 | 50일선·지지 279.54 |
| V | 5% | 지정가 | 414 | 12/8 | 387 | RS 90, 영업이익률 66.47% · [Picker #V](https://hangseokemail-spec.github.io/chart/#V) · [TOP100](https://hangseokemail-spec.github.io/top100/#co-v) |
| PANW | 4% | 지정가 | 335 | 12/8 | 286 | RS 98, TOP10 '매수'. 다만 선행PER 72.47 · [Picker #PANW](https://hangseokemail-spec.github.io/chart/#PANW) · [TOP100](https://hangseokemail-spec.github.io/top100/#co-panw) · [Paper h10](https://hangseokemail-spec.github.io/news/#/2026-11-26/hot/h10) |
| PANW | +4% | 지정가 `not_before` 12/10 | 311 | 12/18 | 〃 | 가장 단단한 지지 310.21 |
| TXN | 5% | 지정가 | 266 | 12/8 | 247 | 지지 265.31·200일선 겹침, 영업이익률 41.12% · [Picker #TXN](https://hangseokemail-spec.github.io/chart/#TXN) · [TOP100](https://hangseokemail-spec.github.io/top100/#co-txn) |
| TSM | 4% | 지정가 | 318.48 | 12/8 | 266 | 선행PER 14.82, 영업이익률 57.78% · [Picker #TSM](https://hangseokemail-spec.github.io/chart/#TSM) · [TOP100](https://hangseokemail-spec.github.io/top100/#co-tsm) |
| TSM | +5% | 지정가 `not_before` 12/10 | 289.78 | 12/31 | 〃 | 사요? 마요? 2차 |
| QQQ | +10% | 조건 `sma_above` SPY 200 | — | — | 608 | 지수 장기 추세 회복 |
| QQQ | +15% | 조건 `sma_above` SPY 50 | — | — | 〃 | 지수 중기 추세 회복(A·B 공통) |
| QQQ | +10% | 조건 `picker_band` 경계·주의·정상 | — | — | 〃 | 꼭지 60 이하(A) |

1차 지정가까지 다 체결된 뒤 손절이 모두 나면 손실은 총자산의 약 4.0%다(QQQ 0.29%, LLY 0.72%, GILD 0.5%, ABBV 0.6%, V 0.33%, PANW 0.58%, TXN 0.36%, TSM 0.66%). 그 전에 `nav_dd_ge` 6이 고베타부터 덜어 내므로 한 달 안 m1 낙폭은 6~10%에서 끊긴다.

**m1 줄이는 조건(엔진)**
| 조건 | 행동 |
|---|---|
| `close_below` QQQ 608 | QQQ 전량 |
| `close_below` LLY 1248 / GILD 159.25 / ABBV 262 / V 387 / PANW 286 / TXN 247 / TSM 266 | 그 종목 전량 |
| `picker_band` 심각 | QQQ·PANW·TXN·TSM 전량, LLY·GILD·ABBV·V 절반 |
| `nav_dd_ge` 6 | QQQ 전량, PANW·TXN·TSM 절반 |
| `nav_dd_ge` 10 | LLY·GILD·ABBV·V 절반, PANW·TXN·TSM 전량 |
| `wind_score_le` 30 | QQQ 30% 덜기 |

### m2 Keel — 노출 32% (11/30 시가 22% + 지정가 일부) · 끝까지 가면 약 78% · 8종목

**설계**: 저베타 바닥(XLP·XLV·BRK-B·V·CB) + 보험(CVX) + SPY 사다리 + 포트 낙폭 2단 차단이다. S&P가 11/20 저점 쪽으로 다시 밀리면 SPY 손절(696)과 `nav_dd_ge` 4가 먼저 나와 낙폭을 4% 안팎에서 끊는다. 반대로 추세가 돌아오면 SPY가 200일선·50일선을 넘는 동안 27%p를 따라 들어간다.

| 종목 | 비중 | 진입 | 가격 | 기한 | 손절 | 근거 |
|---|---|---|---|---|---|---|
| SGOV | 50% | 시장가(11/27) | — | — | — | 대기 현금 |
| SPY | 8% | 시장가 `not_before` 11/30 | — | — | 종가 696 | 11/25 장중 저점 696.275(A) · [현황판 board](https://hangseokemail-spec.github.io/seoks/?tab=board&date=2026-11-25) |
| SPY | +12% | 조건 `sma_above` SPY 200 | — | — | 〃 | 지금 200일선 -1.93%(Picker spy_d200) |
| SPY | +15% | 조건 `sma_above` SPY 50 | — | — | 〃 | A·B 공통 |
| SPY | +10% | 조건 `picker_band` 경계·주의·정상 | — | — | 〃 | 꼭지 60 이하 |
| XLP | 7% | 시장가 `not_before` 11/30 | — | — | `sma_below` XLP 50 | 필수소비재 섹터 '상승'(Picker KO 섹터 상태 r6 10.8%, 200일선 위), 11/25 업종 +0.47% · [Picker #KO](https://hangseokemail-spec.github.io/chart/#KO) |
| XLV | 7% | 시장가 `not_before` 11/30 | — | — | `sma_below` XLV 50 | 헬스케어 섹터 '상승'(Picker GILD 섹터 상태 r6 22.7%, 200일선 +14.49%), RS 90+ 50일선 위 주도주 넷이 이 섹터 · [Picker #GILD](https://hangseokemail-spec.github.io/chart/#GILD) |
| BRK-B | 4% | 지정가 | 573.74 | 12/8 | 528 | 베타 0.07, 20일선 · [Picker #BRK-B](https://hangseokemail-spec.github.io/chart/#BRK-B) |
| BRK-B | +4% | 지정가 | 549.96 | 12/18 | 〃 | 사요? 마요? 1차 |
| V | 4% | 지정가 | 414 | 12/8 | 387 | A·B 모두 m2에 둠 · [Picker #V](https://hangseokemail-spec.github.io/chart/#V) |
| CB | 4% | 지정가 | 370.87 | 12/18 | 356.78 | Picker 베타 -0.37, ATR 1.79%(B) · [Picker #CB](https://hangseokemail-spec.github.io/chart/#CB) · [TOP100](https://hangseokemail-spec.github.io/top100/#co-cb) |
| CVX | 3% | 지정가 | 204.31 | 12/18 | 191.5 | 호르무즈 보험, 베타 -0.41(B) · [Picker #CVX](https://hangseokemail-spec.github.io/chart/#CVX) · [Paper h9](https://hangseokemail-spec.github.io/news/#/2026-11-26/hot/h9) |

**m2 줄이는 조건(엔진)**
| 조건 | 행동 |
|---|---|
| `close_below` SPY 696 | SPY 전량 |
| `sma_below` XLP 50 / `sma_below` XLV 50 | 그 ETF 전량 |
| `close_below` BRK-B 528 / V 387 / CB 356.78 / CVX 191.5 | 그 종목 전량 |
| `picker_band` 심각 | SPY 전량, XLP·XLV·BRK-B·V·CB·CVX 절반 |
| `nav_dd_ge` 4 | SPY 전량, XLP·XLV·BRK-B 절반 |
| `nav_dd_ge` 7 | XLP·XLV·BRK-B·V·CB·CVX 전량 |
| `wind_score_le` 30 | SPY 30% 덜기 |

**사람이 판정할 것(다음 판)**
- 하이일드 3.76% 초과 → 남은 지정가 취소, m2 주식 상한 15%.
- S&P 500 종가 6,910.39(11/20) 아래 → m1 1차 지정가 취소.
- 12/1~12/4 정상장 FTD → 사다리 한 칸 앞당김.

---

## 4. 틀렸다고 볼 조건 셋 (r1에서 하나 바꿈)

1. **S&P 500 종가가 2026-12-08까지 7,323.63(11/18 종가, 현황판)을 넘는다** → C의 시작분이 너무 작았다. A의 조건을 받아들여 기한을 FOMC 전으로 당겼다.
2. **Picker 꼭지 점수가 2026-12-11까지 40 이하로 내려온다** → 위험이 걷혔다.
3. **하이일드 스프레드가 2026-12-11까지 3.47%(11/18, SEOKONOMY) 이하로 좁혀진다** → 돈줄 걱정이 풀렸다.

---

```json
{"role":"C","stance":"축소","confidence":66,"unclear":false,
 "m1":{"exposure":45,"exposure_now":14,"exposure_max":95,"tickers":["SGOV","QQQ","LLY","GILD","ABBV","V","PANW","TXN","TSM"],
  "holdings":[
   {"t":"SGOV","w":55,"entry":"market","stop_close":null,"why":"대기 현금, 매수 때 엔진 자동 매도"},
   {"t":"QQQ","w":7,"entry":"market","not_before":"2026-11-30","stop_close":608,"why":"반등 베타, 손절은 11/25 장중 저점 608.665","ladder":[{"w":10,"cond":{"kind":"sma_above","t":"SPY","n":200}},{"w":15,"cond":{"kind":"sma_above","t":"SPY","n":50}},{"w":10,"cond":{"kind":"picker_band","bands":["경계","주의","정상"]}}]},
   {"t":"LLY","w":12,"entry":"market","not_before":"2026-11-30","stop_close":1248,"why":"RS 92, 50일선 위, 영업이익률 51.25%","legs":[{"entry":"market","w":4,"not_before":"2026-11-30"},{"entry":"limit","limit":1331.6,"w":5,"valid_until":"2026-12-04"},{"entry":"cond","cond":{"kind":"close_above","t":"LLY","level":1475.25},"w":3}]},
   {"t":"GILD","w":6,"entry":"market","not_before":"2026-11-30","stop_close":159.25,"why":"RS 94, 50일선 위, 베타 0.25","legs":[{"entry":"market","w":3,"not_before":"2026-11-30"},{"entry":"limit","limit":171.8,"w":3,"valid_until":"2026-12-08"}]},
   {"t":"ABBV","w":7,"entry":"limit","limit":291.4,"stop_close":262,"why":"RS 93, 선행PER 18.11, 베타 -0.12","legs":[{"entry":"limit","limit":291.4,"w":4,"valid_until":"2026-12-08"},{"entry":"limit","limit":280.27,"w":3,"valid_until":"2026-12-18"}]},
   {"t":"V","w":5,"entry":"limit","limit":414,"valid_until":"2026-12-08","stop_close":387,"why":"RS 90, 영업이익률 66.47%, 앱 손절 387.35"},
   {"t":"PANW","w":8,"entry":"limit","limit":335,"stop_close":286,"why":"RS 98, TOP10 매수, 선행PER 72.47이라 지지선에서만","legs":[{"entry":"limit","limit":335,"w":4,"valid_until":"2026-12-08"},{"entry":"limit","limit":311,"w":4,"not_before":"2026-12-10","valid_until":"2026-12-18"}]},
   {"t":"TXN","w":5,"entry":"limit","limit":266,"valid_until":"2026-12-08","stop_close":247,"why":"지지 265.31·200일선 겹침, 손익비 약 2.0, 베타 2.09라 5%"},
   {"t":"TSM","w":9,"entry":"limit","limit":318.48,"stop_close":266,"why":"병목의 주인, 선행PER 14.82, 2차는 FOMC 뒤","legs":[{"entry":"limit","limit":318.48,"w":4,"valid_until":"2026-12-08"},{"entry":"limit","limit":289.78,"w":5,"not_before":"2026-12-10","valid_until":"2026-12-31"}]}],
  "signals":[
   {"if":{"kind":"close_below","t":"QQQ","level":608},"then":"QQQ sell all"},
   {"if":{"kind":"close_below","t":"LLY","level":1248},"then":"LLY sell all"},
   {"if":{"kind":"close_below","t":"GILD","level":159.25},"then":"GILD sell all"},
   {"if":{"kind":"close_below","t":"ABBV","level":262},"then":"ABBV sell all"},
   {"if":{"kind":"close_below","t":"V","level":387},"then":"V sell all"},
   {"if":{"kind":"close_below","t":"PANW","level":286},"then":"PANW sell all"},
   {"if":{"kind":"close_below","t":"TXN","level":247},"then":"TXN sell all"},
   {"if":{"kind":"close_below","t":"TSM","level":266},"then":"TSM sell all"},
   {"if":{"kind":"picker_band","bands":["심각"]},"then":"QQQ·PANW·TXN·TSM sell all; LLY·GILD·ABBV·V sell frac 0.5"},
   {"if":{"kind":"nav_dd_ge","value":6},"then":"QQQ sell all; PANW·TXN·TSM sell frac 0.5"},
   {"if":{"kind":"nav_dd_ge","value":10},"then":"LLY·GILD·ABBV·V sell frac 0.5; PANW·TXN·TSM sell all"},
   {"if":{"kind":"wind_score_le","value":30},"then":"QQQ sell frac 0.3"}]},
 "m2":{"exposure":32,"exposure_now":22,"exposure_max":78,"tickers":["SGOV","SPY","XLP","XLV","BRK-B","V","CB","CVX"],
  "holdings":[
   {"t":"SGOV","w":50,"entry":"market","stop_close":null,"why":"대기 현금"},
   {"t":"SPY","w":8,"entry":"market","not_before":"2026-11-30","stop_close":696,"why":"S&P 추종 시작분, 손절은 11/25 장중 저점 696.275","ladder":[{"w":12,"cond":{"kind":"sma_above","t":"SPY","n":200}},{"w":15,"cond":{"kind":"sma_above","t":"SPY","n":50}},{"w":10,"cond":{"kind":"picker_band","bands":["경계","주의","정상"]}}]},
   {"t":"XLP","w":7,"entry":"market","not_before":"2026-11-30","stop_close":null,"stop_cond":{"kind":"sma_below","t":"XLP","n":50},"why":"필수소비재 섹터 상승, 개별 방어주 과열을 ETF로 분산"},
   {"t":"XLV","w":7,"entry":"market","not_before":"2026-11-30","stop_close":null,"stop_cond":{"kind":"sma_below","t":"XLV","n":50},"why":"헬스케어 섹터 상승, RS 90+ 50일선 위 주도주 넷이 이 섹터"},
   {"t":"BRK-B","w":8,"entry":"limit","limit":573.74,"stop_close":528,"why":"베타 0.07","legs":[{"entry":"limit","limit":573.74,"w":4,"valid_until":"2026-12-08"},{"entry":"limit","limit":549.96,"w":4,"valid_until":"2026-12-18"}]},
   {"t":"V","w":4,"entry":"limit","limit":414,"valid_until":"2026-12-08","stop_close":387,"why":"베타 0.24, RS 90"},
   {"t":"CB","w":4,"entry":"limit","limit":370.87,"valid_until":"2026-12-18","stop_close":356.78,"why":"Picker 베타 -0.37, ATR 1.79%"},
   {"t":"CVX","w":3,"entry":"limit","limit":204.31,"valid_until":"2026-12-18","stop_close":191.5,"why":"호르무즈 보험, 베타 -0.41"}],
  "signals":[
   {"if":{"kind":"close_below","t":"SPY","level":696},"then":"SPY sell all"},
   {"if":{"kind":"sma_below","t":"XLP","n":50},"then":"XLP sell all"},
   {"if":{"kind":"sma_below","t":"XLV","n":50},"then":"XLV sell all"},
   {"if":{"kind":"close_below","t":"BRK-B","level":528},"then":"BRK-B sell all"},
   {"if":{"kind":"close_below","t":"V","level":387},"then":"V sell all"},
   {"if":{"kind":"close_below","t":"CB","level":356.78},"then":"CB sell all"},
   {"if":{"kind":"close_below","t":"CVX","level":191.5},"then":"CVX sell all"},
   {"if":{"kind":"picker_band","bands":["심각"]},"then":"SPY sell all; XLP·XLV·BRK-B·V·CB·CVX sell frac 0.5"},
   {"if":{"kind":"nav_dd_ge","value":4},"then":"SPY sell all; XLP·XLV·BRK-B sell frac 0.5"},
   {"if":{"kind":"nav_dd_ge","value":7},"then":"XLP·XLV·BRK-B·V·CB·CVX sell all"},
   {"if":{"kind":"wind_score_le","value":30},"then":"SPY sell frac 0.3"}]},
 "falsifiers":[
  {"text":"S&P 500이 FOMC 전에 11/18 종가를 되찾으면 C의 시작분이 너무 작았다","metric":"S&P 500 종가","op":">","value":7323.63,"by":"2026-12-08"},
  {"text":"꼭지 점수가 '주의'로 내려오면 위험이 걷힌 것","metric":"Picker 꼭지 점수","op":"<=","value":40,"by":"2026-12-11"},
  {"text":"하이일드가 11/18 수준으로 좁혀지면 돈줄 걱정이 풀린 것","metric":"하이일드 스프레드(%)","op":"<=","value":3.47,"by":"2026-12-11"}],
 "votes":{
  "A:m1:QQQ 시장가 15% (11/27)":"반대",
  "A:m1:QQQ 손절 608":"찬성",
  "A:m1:LLY 시장가 7%":"반대",
  "A:m1:LLY 지정가 1331.6 4%":"찬성",
  "A:m1:LLY 손절 1208":"반대",
  "A:m1:PANW 시장가 6%":"반대",
  "A:m1:PANW 지정가 335 3%":"찬성",
  "A:m1:PANW 손절 286":"찬성",
  "A:m1:GILD 시장가 6%":"반대",
  "A:m1:GILD 손절 159.25":"찬성",
  "A:m1:CRWD 지정가 196.41 5%":"반대",
  "A:m1:MSFT 지정가 475.91 5%":"반대",
  "A:m1:TSM 지정가 318.48 5%":"찬성",
  "A:m1:TSM 손절 266":"찬성",
  "A:m1:MU 지정가 450.3 4%":"반대",
  "A:m1:QQQ sma_above QQQ 50 15%":"찬성",
  "A:m1:QQQ picker_band 경계·주의·정상 10%":"찬성",
  "A:m1:QQQ picker_band 심각 전량":"찬성",
  "A:m2:SPY 시장가 10% (11/27)":"반대",
  "A:m2:SPY 손절 696":"찬성",
  "A:m2:BRK-B 시장가 5%":"반대",
  "A:m2:BRK-B 손절 528":"찬성",
  "A:m2:V 시장가 5%":"반대",
  "A:m2:ABBV 지정가 280.27 5%":"반대",
  "A:m2:JNJ 지정가 263 4%":"반대",
  "A:m2:KO 지정가 95.37 3%":"반대",
  "A:m2:XOM 지정가 147.2 3%":"반대",
  "A:m2:GLD 시장가 6% + sma_below GLD 50":"반대",
  "A:m2:SGOV 35%":"찬성",
  "A:m2:SGOV frac 0.6 매도 + SPY 20% (sma_above SPY 50)":"찬성",
  "A:m2:SPY picker_band 경계·주의·정상 15%":"찬성",
  "A:m2:SPY picker_band 심각 전량":"찬성",
  "B:m1:LLY 시장가 6%":"반대",
  "B:m1:LLY 지정가 1331.6 5%":"찬성",
  "B:m1:LLY close_above 1475.25 4%":"찬성",
  "B:m1:LLY 손절 1208":"반대",
  "B:m1:PANW 시장가 4%":"반대",
  "B:m1:PANW 지정가 335 4%":"찬성",
  "B:m1:PANW 지정가 311 4%":"찬성",
  "B:m1:PANW close_above 368.49 4%":"반대",
  "B:m1:TXN 지정가 266 7%":"찬성",
  "B:m1:TXN 손절 247":"찬성",
  "B:m1:TSM 지정가 318.48 4%":"찬성",
  "B:m1:TSM 지정가 289.78 6%":"찬성",
  "B:m1:TSM close_above 369.15 5%":"반대",
  "B:m1:MU 지정가 450.3 5%":"반대",
  "B:m1:ABBV 지정가 280.27 5%":"찬성",
  "B:m1:ABBV 손절 255":"반대",
  "B:m1:V 지정가 414 5%":"찬성",
  "B:m1:V 손절 379":"반대",
  "B:m1:QQQ sma_above SPY 50 15%":"찬성",
  "B:m1:picker_band 심각 QQQ 전량·PANW 절반":"찬성",
  "B:m1:wind_pct_le 77 QQQ 전량":"반대",
  "B:m1:AVGO 칸 비워 두기":"찬성",
  "B:m2:SGOV 35%":"찬성",
  "B:m2:SPY 시장가 15% (11/27)":"반대",
  "B:m2:SPY sma_above SPY 50 10%":"찬성",
  "B:m2:SPY picker_band 경계·주의·정상 10%":"찬성",
  "B:m2:SPY picker_band 심각 전량":"찬성",
  "B:m2:wind_pct_le 77 SPY 절반":"반대",
  "B:m2:LLY 시장가 5% + 지정가 1331.6 4%":"반대",
  "B:m2:ABBV 지정가 280.27 5%":"반대",
  "B:m2:V 지정가 414 5%":"찬성",
  "B:m2:CB 지정가 370.87 5%":"찬성",
  "B:m2:CVX 지정가 204.31 5%":"찬성"}}
```
