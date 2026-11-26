# r2-B (병목) — 2026-11-26 판 · 2라운드

## 판단 한 줄 (바꾼 뒤)
돈은 주식을 떠나지 않고 AI의 '돈 대는 고리'에서 현금을 버는 저베타 주도주로 옮겨 갔다. 반일장(11/27)에는 아무것도 쫓아 사지 않는다. 11/30부터 주도주는 시작분과 지지선 지정가로 담는다. 병목의 주인(TSM·MU)은 깊은 지지선에서만 사고, 둘째 몫은 FOMC 뒤에만 체결되게 건다. 지수 몫은 추세가 돌아오는 사다리로 싣는다.

- 국면: **축소**(유지) · 확신도 **64**(62에서 올림 — 세 사람이 같은 국면, 같은 주도주 진단) · 불명료: **아님**

## 1. 두 메모에 동의하는 점
- **A·C 공통 — 주도주 진단이 같다.** RS 90 이상이면서 50일선 위인 GILD·ABBV·LLY·AMGN·V, 방어−공격 +13.4%p, 사요 '사요' 0개에 셋 다 같은 숫자를 댔다 — [Picker](https://hangseokemail-spec.github.io/chart/). 빚으로 크는 AI 인프라(ORCL·CRWV)를 0%로 두는 데도 셋이 같다.
- **C — 반일장 시장가 금지.** 받아들인다. B 1라운드의 LLY·PANW 시장가 시작분은 엔진의 새 `not_before`로 **11/30 시가**로 옮긴다. 11/27은 거래가 얇고 FTD로도 치지 않는다. 지정가도 첫 몫은 모두 not_before 11/30으로 건다.
- **C — 지수 몫은 SPY 200일선·50일선 회복으로 쌓는 사다리.** 받아들인다. B 1라운드는 'SPY 50일선' 한 칸뿐이었는데, 그 칸은 지금 값에서 너무 멀다(Stock 시세 참고치로 SPY 716.70, 50일선 757.89, 200일선 733.16 — 묶음 밖 숫자라 주문에는 쓰지 않고 엔진의 sma 조건에 맡긴다). 200일선 칸이 있어야 V자 반등을 놓치는 폭이 준다.
- **C — XLV.** 헬스케어 주도를 개별주 사건(12/7 LLY 이노베이션 데이, 12/8 JNJ 설명회) 없이 담는 방법으로 Keel에 맞다. XLV는 50일선 위에 있어(Stock 참고치 183.68 대 177.39) `sma_below XLV 50` 손절이 걸자마자 발동하지 않는다.
- **A — 풍향계 백분위 조건에 대한 지적.** 맞다. 순풍(55.5)도 98백분위에 그쳐 꼭대기가 막혀 있다. 그리고 '역풍'은 위험 신호가 아니라 *겁이 풀린* 상태다(현황판 시나리오: VIX 20 아래·공포탐욕 25 이상일 때 역풍). B 1라운드의 "wind_pct_le 77 → QQQ 매도"는 뜻을 거꾸로 쓴 것이라 **철회**한다. 대신 새 조건 `wind_score_ge 55`(순풍 = 겁이 커진 날)를 Alpha의 분할 매수 칸으로 쓴다. 현황판도 그때를 "살 돈을 서너 번으로 나눠 사 볼 만한 때"라고 한다 — [풍향계](https://hangseokemail-spec.github.io/seoks/?tab=wind&date=2026-11-25). 지금 점수는 51.0이라 바로 발동하지 않는다.
- **A — SPY 손절 696·QQQ 608.** 원본 현황판 장중 자료(board.json intraday: SPY 저점 696.275, QQQ 608.665)에 있는 숫자라 검증을 통과한다. 둘 다 쓴다.
- **C — 포트 낙폭 조건.** 엔진에 `nav_dd_ge`가 생겼다. Keel은 -5%, Alpha는 -12%에서 높은 베타부터 덜도록 건다.

## 2. 반박하는 점
1. **A m1 'QQQ 시장가 15%'에 반대한다(가장 큰 반대).** 시가가 거래가 가장 얇은 반일장(11/27)이다. 분산일 10, FTD 실패, SPY가 200일선 아래인 상태에서 15%를 한 번에 싣는 셈이다 — [Picker](https://hangseokemail-spec.github.io/chart/). 손절 608까지는 Stock 참고치 633.93에서 약 -4.1%라 손실은 총자산의 약 0.6%에 그친다. 그래도 같은 15%를 'SPY 200일선 회복'(약 +2.2%)에 걸면 추세가 확인된 뒤 들어가므로, 놓치는 폭은 작고 2018형 하락은 통째로 피한다. 대안: QQQ 사다리 세 칸(순풍 55·SPY 200일선·SPY 50일선) 각 8%.
2. **A m1 'GILD 시장가 6%'·C m1 'GILD 지정가 171.80'에 반대한다.** Picker 보기가 "보유 중이면 정리, 186.25 위로 올라서기 전에는 사지 않는다"이고, 다각도 모델 상대강도 -0.49·시장 -0.928로 음수가 넓다. 평균 목표가 176.80은 지금 값과 같다 — [Picker #GILD](https://hangseokemail-spec.github.io/chart/#GILD) · [TOP100](https://hangseokemail-spec.github.io/top100/#co-gild). 헬스케어는 LLY·ABBV(Alpha)와 XLV(Keel)로 이미 담는다.
3. **C m1 'TSM·MU 0%'에 반대한다.** C는 "200일선 -14.9%"를 이유로 들었는데, B가 산다고 한 값은 지금 값이 아니라 **지지선**(TSM 318.48·289.78, MU 450.30)이다. 둘은 '돈이 병목'인 국면에서 빚이 아니라 제 돈으로 투자하는 병목의 주인이다. TSM은 선행PER 14.82·영업이익률 57.78%, MU는 선행PER 2.89·영업이익률 75.01%다 — [TOP100 #co-tsm](https://hangseokemail-spec.github.io/top100/#co-tsm) · [#co-mu](https://hangseokemail-spec.github.io/top100/#co-mu). 이 둘을 빼면 Alpha가 반등 때 지수를 이길 몫이 QQQ 하나만 남는다. 대신 C의 이벤트 걱정을 받아 크기를 줄였다. TSM 2차(289.78)는 `not_before 12/10`(FOMC 뒤), MU는 4%·12/16까지만 유효하다. 손절까지 가도 TSM은 총자산의 약 1.0%, MU는 약 0.6%를 잃는다.
4. **C의 손절 ABBV 273·LLY 1,248·PANW 310에 반대한다.** 셋 다 사요가 "ATR 1배 거리라 흔들림에 털린다"며 버린 앱 손절선이다. ABBV 273은 매수가 280.27에서 -2.6%로 ATR(7.28) 1배 안이다 — [Picker #ABBV](https://hangseokemail-spec.github.io/chart/#ABBV). C가 지키려는 '종목당 손실 0.45~0.6%'는 손절을 좁혀서가 아니라 크기를 줄여서 지킨다. ABBV 5%에 손절 255(-9.0%)면 손실이 약 0.45%로 같은 예산이다.
5. **A m1 'CRWD 196.41'·'MSFT 475.91'에 반대한다.** CRWD는 SEPA 3단계(천정 가능)이고, 지스케일러를 전액 주식으로 사들여 주식 수가 약 19% 늘고, 선행PER은 127.02다. 보안은 PANW(2단계) 한 종목으로 충분하다 — [Picker #CRWD](https://hangseokemail-spec.github.io/chart/#CRWD). MSFT는 병목의 주인이 아니라 AI에 **돈을 대는 쪽**(하이퍼스케일러 투자)이다. 리포트 「MAGA AI」가 "빅테크가 현금을 버는 쪽에서 태우는 쪽으로" 돌아섰다고 짚은 바로 그 고리다 — [Paper 총평](https://hangseokemail-spec.github.io/news/#/2026-11-26/column). 이 판의 질문('누가 돈을 대나')에서는 공급자가 먼저다.
6. **A m2 'GLD 6%'에 반대하고 C 편에 선다.** 금이 11/25 하루 +1.57%로 따로 움직였지만, 지난주에는 금·은·비트코인이 주식과 함께 팔렸다 — [SEOKONOMY](https://hangseokemail-spec.github.io/news/seokonomy/). 하루짜리 분리를 보험의 근거로 삼기는 이르다. 그리고 Picker 자료가 없어 지지·손절을 근거 있게 정할 수 없다.
7. **A m2 'BRK-B·V 시장가'에 반대한다.** 사요는 둘 다 지지선(BRK-B 549.96·V 414)을 기다리라고 했고, 지금 손익비는 0.46과 0.36 안팎이다 — [Picker #BRK-B](https://hangseokemail-spec.github.io/chart/#BRK-B) · [#V](https://hangseokemail-spec.github.io/chart/#V). 지정가로 바꾼다.
8. **C m2 'XLP 10%'에 반대한다.** 필수소비재 일등주는 이미 52주 고점 근처(PG 99.2%, KO 97.0%)이고 Picker 판정은 '매도'다. C 스스로 "도망칠 곳도 비싸다"고 썼다. Keel의 낙폭 방어는 SGOV·XLV·저베타 지정가로 충분하다.
9. **C의 'wind_pct_le 40 → 30% 덜기'에 반대한다.** A가 낸 3년 표본에서 '역풍'도 60거래일 뒤 평균 +3.72%, 승률 81%다. 겁이 풀렸다고 덜어 내는 근거로는 약하다.

## 3. 바꾼 B의 판단 (1라운드 → 2라운드)
| 항목 | 1라운드 | 2라운드 | 이유 |
|---|---|---|---|
| 시장가 시점 | 11/27 시가 | **11/30 시가**(not_before) | C: 반일장 |
| 2차 지정가 | 기한만 | **not_before 12/10**(FOMC 뒤) | 새 엔진 기능, C의 이벤트 걱정 |
| 지수 몫(m1) | QQQ 15%(SPY 50일선) | QQQ 사다리 8%×3(순풍 55·SPY 200일·SPY 50일) | C 사다리 + A 지적 |
| 지수 몫(m2) | SPY 15% 시장가 | SPY 10% 시장가(손절 696) + 사다리 10%×3 | A의 손절 + C의 사다리 |
| 풍향계 조건 | wind_pct_le 77 → 매도 | **철회**, wind_score_ge 55 → 매수 | A: 뜻이 거꾸로 |
| m2 헬스케어 | LLY 시장가 + ABBV | **XLV 8%** + ABBV 지정가 | C: 개별 사건 위험 분산 |
| m2 금융 | CB | CB 4% + BRK-B 4%(지정가) | A·C 둘 다 BRK-B |
| 대기 현금 | 현금으로 남김 | **SGOV**(엔진이 매수 때 자동으로 팜) | 새 엔진 기능 |
| 낙폭 장치 | 없음 | nav_dd_ge(m1 12%, m2 5%) | C 제안, 엔진 반영 |
| MU | 5% | 4% | C: 실적 12/17 |

## 4. 최종 제안 포트

공통: 기준 종가는 11/25. 지정가 첫 몫은 `not_before 2026-11-30`, 둘째 몫은 `not_before 2026-12-10`이다. 손절은 모두 `close_below`(종가 판정, 다음 장 시가 집행)이고, 들고 있지 않으면 대기로 남는다.

### m1 Alpha — 9종목(한 칸은 12/10 판 AVGO 재판정 몫)
- 11/30 시가 **10%** → 첫 몫 지정가가 다 체결되면 **44%** → 둘째 몫까지 **54%** → 돌파·사다리까지 모두 발동하면 **91%**(돌파는 오를 때, 지정가는 내릴 때 체결되므로 전부 동시에 차기는 어렵다)
- SGOV 40%(11/27 시가): 대기 현금. 엔진이 매수할 때 판다.

| 종목 | 비중 | 방식 | 가격 / 조건 | not_before · 기한 | 손절 종가 | 근거 |
|---|---|---|---|---|---|---|
| SGOV | 40% | 시장가 | — | — | — | 현금성 |
| LLY | 6% | 시장가 | — | 11/30 | 1,208 | RS 92·TT 8/8·영업이익률 51.25% · [Picker](https://hangseokemail-spec.github.io/chart/#LLY) |
| LLY | +5% | 지정가 | 1,331.60 | 11/30 · 12/11 | 〃 | 사요 1차 |
| LLY | +4% | 조건 | close_above 1,475.25 | — | 〃 | 52주 고점 돌파 |
| PANW | 4% | 시장가 | — | 11/30 | 286 | RS 98·TOP10 종가 '매수' · [Picker](https://hangseokemail-spec.github.io/chart/#PANW) · [h10](https://hangseokemail-spec.github.io/news/#/2026-11-26/hot/h10) |
| PANW | +4% | 지정가 | 335 | 11/30 · 12/18 | 〃 | 사요 1차 |
| PANW | +4% | 지정가 | 311 | 12/10 · 12/18 | 〃 | 사요 2차(12/8 주총·FOMC 뒤) |
| PANW | +4% | 조건 | close_above 368.49 | — | 〃 | 저항 돌파 |
| TXN | 7% | 지정가 | 266 | 11/30 · 12/11 | 247 | 지지 265.31(8번)·200일선, 손익비 약 2.0 · [Picker](https://hangseokemail-spec.github.io/chart/#TXN) · [TOP100](https://hangseokemail-spec.github.io/top100/#co-txn) |
| TSM | 4% | 지정가 | 318.48 | 11/30 · 12/31 | 266 | 병목의 주인 · [Picker](https://hangseokemail-spec.github.io/chart/#TSM) |
| TSM | +6% | 지정가 | 289.78 | 12/10 · 12/31 | 〃 | 사요 2차 |
| TSM | +5% | 조건 | close_above 369.15 | — | 〃 | 저항 돌파 |
| MU | 4% | 지정가 | 450.30 | 11/30 · 12/16 | 383 | 메모리 가격 결정력(h7), 실적 전 작게 · [Picker](https://hangseokemail-spec.github.io/chart/#MU) |
| ABBV | 5% | 지정가 | 280.27 | 11/30 · 12/18 | 255 | RS 93·50일선 · [Picker](https://hangseokemail-spec.github.io/chart/#ABBV) |
| V | 5% | 지정가 | 414 | 11/30 · 12/18 | 379 | 영업이익률 66.47% · [Picker](https://hangseokemail-spec.github.io/chart/#V) |
| QQQ | 8% | 조건 | wind_score_ge 55 | — | 아래 | 겁이 커진 날 분할 매수 |
| QQQ | +8% | 조건 | sma_above SPY 200 | — | 아래 | 추세 회복 1칸 |
| QQQ | +8% | 조건 | sma_above SPY 50 | — | 아래 | 추세 회복 2칸 |

m1 위험 대응(조건 → 행동):
- close_below QQQ 608(11/25 장중 저점) → QQQ 전량 매도
- sma_below SPY 200(QQQ를 들고 있을 때) → QQQ 전량 매도
- picker_band 심각 → QQQ 전량 매도, PANW frac 0.5 매도
- nav_dd_ge 12 → QQQ 전량 매도, TSM frac 0.5 매도
- 종목 손절: LLY 1,208 · PANW 286 · TXN 247 · TSM 266 · MU 383 · ABBV 255 · V 379

손실 예산: 첫 몫만 체결된 상태에서 손절이 다 터지면 약 -3.0%. 헬스케어(LLY+ABBV)는 최대 20%다(C의 상한과 같다).

### m2 Keel — 8종목
- 11/30 시가 **18%**(SPY 10 + XLV 8) → 지정가가 다 체결되면 **40%** → 사다리까지 **70%**. SGOV 45%(11/27 시가).

| 종목 | 비중 | 방식 | 가격 / 조건 | not_before · 기한 | 손절 | 근거 |
|---|---|---|---|---|---|---|
| SGOV | 45% | 시장가 | — | — | — | 현금성(매수 때 엔진이 자동으로 팜) |
| SPY | 10% | 시장가 | — | 11/30 | close_below 696 | 11/25 장중 저점 696.275(현황판 원본) |
| SPY | +10% | 조건 | sma_above SPY 200 | — | 〃 + sma_below SPY 200 | C 사다리 |
| SPY | +10% | 조건 | sma_above SPY 50 | — | 〃 | 〃 |
| SPY | +10% | 조건 | picker_band 경계·주의·정상 | — | 〃 | 꼭지 60 아래 |
| XLV | 8% | 시장가 | — | 11/30 | sma_below XLV 50 | 주도주 넷이 헬스케어 · [Picker](https://hangseokemail-spec.github.io/chart/) |
| ABBV | 5% | 지정가 | 280.27 | 11/30 · 12/18 | 255 | 베타 0.19 · [Picker](https://hangseokemail-spec.github.io/chart/#ABBV) |
| V | 5% | 지정가 | 414 | 11/30 · 12/18 | 379 | [Picker](https://hangseokemail-spec.github.io/chart/#V) |
| CB | 4% | 지정가 | 370.87 | 11/30 · 12/18 | 356.78 | Picker 베타 -0.37·ATR 1.79% · [Picker](https://hangseokemail-spec.github.io/chart/#CB) |
| BRK-B | 4% | 지정가 | 573.74 (Picker 매수 1단 = 20일선) | 11/30 · 12/18 | 528 | 베타 0.07, 사요 손절 · [Picker](https://hangseokemail-spec.github.io/chart/#BRK-B) |
| CVX | 4% | 지정가 | 204.31 | 11/30 · 12/18 | 191.5 | 호르무즈 보험(h9)·배당 3.38% · [Picker](https://hangseokemail-spec.github.io/chart/#CVX) |

m2 위험 대응:
- picker_band 심각 → SPY 전량 매도, XLV frac 0.5 매도
- nav_dd_ge 5 → SPY 전량 매도, XLV frac 0.5 매도(Keel의 낙폭 상한)
- sma_below SPY 200(사다리로 산 뒤) → SPY 전량 매도
- close_below SPY 696 → SPY 전량 매도
- 종목 손절: XLV sma_below 50 · ABBV 255 · V 379 · CB 356.78 · BRK-B 528 · CVX 191.5

손실 예산: 시작분만 들고 있을 때 SPY가 손절되면 약 -0.3%. 지정가가 다 찬 뒤 손절이 모두 터져도 약 -1.8%다.

## 5. 틀렸다고 볼 조건 셋 (유지)
1. S&P 500 종가가 **7,561.67**을 넘는다, **2026-12-11까지** → 축소가 틀렸다(C도 같은 줄을 냈다).
2. LLY 종가가 **1,229.47** 아래로 내려간다, **2026-12-11까지** → '저베타 헬스케어 주도' 가설이 틀렸다.
3. TSM 종가가 **266** 아래로 내려간다, **2026-12-18까지** → '병목의 주인은 깊은 지지선에서 싸다'는 가설이 틀렸다.

## 6. 의장에게
- m1 목표 노출이 A 60 · C 32 · B 44로 20%p 넘게 갈려 의장 호출 조건에 해당한다. 첫 판이므로 어차피 의장 판정일이다.
- B의 가장 큰 반대는 A의 m1 QQQ 시장가 15%다. 포트의 5% 이상 주문이고 B 확신도가 64이므로, 이것도 호출 조건에 해당한다.

```json
{"role":"B","stance":"축소","confidence":64,"unclear":false,
 "m1":{"exposure":44,"exposure_open":10,"exposure_max":91,"holdings":[
  {"t":"SGOV","w":40,"entry":"market","why":"대기 현금, 엔진이 매수 때 자동 매도"},
  {"t":"LLY","w":6,"entry":"market","not_before":"2026-11-30","stop_close":1208,"why":"RS 92·TT 8/8·영업이익률 51.25%, 헬스케어 주도"},
  {"t":"LLY","w":5,"entry":"limit","limit":1331.6,"not_before":"2026-11-30","valid_until":"2026-12-11","stop_close":1208,"why":"사요 1차 지지"},
  {"t":"LLY","w":4,"entry":"cond","cond":{"kind":"close_above","t":"LLY","level":1475.25},"stop_close":1208,"why":"52주 고점 돌파"},
  {"t":"PANW","w":4,"entry":"market","not_before":"2026-11-30","stop_close":286,"why":"RS 98·TOP10 종가 매수, 연방기관 침해(h10)"},
  {"t":"PANW","w":4,"entry":"limit","limit":335,"not_before":"2026-11-30","valid_until":"2026-12-18","stop_close":286,"why":"사요 1차"},
  {"t":"PANW","w":4,"entry":"limit","limit":311,"not_before":"2026-12-10","valid_until":"2026-12-18","stop_close":286,"why":"사요 2차, 주총·FOMC 뒤"},
  {"t":"PANW","w":4,"entry":"cond","cond":{"kind":"close_above","t":"PANW","level":368.49},"stop_close":286,"why":"저항 돌파"},
  {"t":"TXN","w":7,"entry":"limit","limit":266,"not_before":"2026-11-30","valid_until":"2026-12-11","stop_close":247,"why":"지지 265.31(8번)·200일선, 손익비 약 2.0, AI 빚과 무관한 아날로그"},
  {"t":"TSM","w":4,"entry":"limit","limit":318.48,"not_before":"2026-11-30","valid_until":"2026-12-31","stop_close":266,"why":"병목의 주인, 선행PER 14.82·영업이익률 57.78%"},
  {"t":"TSM","w":6,"entry":"limit","limit":289.78,"not_before":"2026-12-10","valid_until":"2026-12-31","stop_close":266,"why":"사요 2차, FOMC 뒤"},
  {"t":"TSM","w":5,"entry":"cond","cond":{"kind":"close_above","t":"TSM","level":369.15},"stop_close":266,"why":"저항 돌파"},
  {"t":"MU","w":4,"entry":"limit","limit":450.3,"not_before":"2026-11-30","valid_until":"2026-12-16","stop_close":383,"why":"메모리 가격 결정력(h7), 선행PER 2.89, 12/17 실적 전 작게"},
  {"t":"ABBV","w":5,"entry":"limit","limit":280.27,"not_before":"2026-11-30","valid_until":"2026-12-18","stop_close":255,"why":"RS 93·50일선, 손실 예산 0.45%"},
  {"t":"V","w":5,"entry":"limit","limit":414,"not_before":"2026-11-30","valid_until":"2026-12-18","stop_close":379,"why":"영업이익률 66.47%, 사요 1차"},
  {"t":"QQQ","w":8,"entry":"cond","cond":{"kind":"wind_score_ge","value":55},"why":"순풍(겁이 커진 날) 분할 매수"},
  {"t":"QQQ","w":8,"entry":"cond","cond":{"kind":"sma_above","t":"SPY","n":200},"why":"추세 회복 1칸"},
  {"t":"QQQ","w":8,"entry":"cond","cond":{"kind":"sma_above","t":"SPY","n":50},"why":"추세 회복 2칸"}],
  "signals":[
  {"cond":{"kind":"close_below","t":"QQQ","level":608},"action":{"t":"QQQ","side":"sell","shares":"all"},"why":"11/25 장중 저점 608.665"},
  {"cond":{"kind":"sma_below","t":"SPY","n":200},"action":{"t":"QQQ","side":"sell","shares":"all"},"why":"추세 재이탈"},
  {"cond":{"kind":"picker_band","bands":["심각"]},"action":{"t":"QQQ","side":"sell","shares":"all"},"why":"꼭지 심각"},
  {"cond":{"kind":"picker_band","bands":["심각"]},"action":{"t":"PANW","side":"sell","frac":0.5},"why":"높은 베타부터"},
  {"cond":{"kind":"nav_dd_ge","value":12},"action":{"t":"QQQ","side":"sell","shares":"all"},"why":"포트 낙폭"},
  {"cond":{"kind":"nav_dd_ge","value":12},"action":{"t":"TSM","side":"sell","frac":0.5},"why":"포트 낙폭"},
  {"cond":{"kind":"close_below","t":"LLY","level":1208},"action":{"t":"LLY","side":"sell","shares":"all"},"why":"손절"},
  {"cond":{"kind":"close_below","t":"PANW","level":286},"action":{"t":"PANW","side":"sell","shares":"all"},"why":"손절"},
  {"cond":{"kind":"close_below","t":"TXN","level":247},"action":{"t":"TXN","side":"sell","shares":"all"},"why":"손절"},
  {"cond":{"kind":"close_below","t":"TSM","level":266},"action":{"t":"TSM","side":"sell","shares":"all"},"why":"손절"},
  {"cond":{"kind":"close_below","t":"MU","level":383},"action":{"t":"MU","side":"sell","shares":"all"},"why":"손절"},
  {"cond":{"kind":"close_below","t":"ABBV","level":255},"action":{"t":"ABBV","side":"sell","shares":"all"},"why":"손절"},
  {"cond":{"kind":"close_below","t":"V","level":379},"action":{"t":"V","side":"sell","shares":"all"},"why":"손절"}],
  "tickers":["SGOV","LLY","PANW","TXN","TSM","MU","ABBV","V","QQQ"],
  "reserved_slot":"AVGO — 12/10 판에서 실적 뒤 재판정"},
 "m2":{"exposure":40,"exposure_open":18,"exposure_max":70,"holdings":[
  {"t":"SGOV","w":45,"entry":"market","why":"대기 현금"},
  {"t":"SPY","w":10,"entry":"market","not_before":"2026-11-30","stop_close":696,"why":"S&P 추종 몸통, 손절은 11/25 장중 저점 696.275"},
  {"t":"SPY","w":10,"entry":"cond","cond":{"kind":"sma_above","t":"SPY","n":200},"why":"사다리 1"},
  {"t":"SPY","w":10,"entry":"cond","cond":{"kind":"sma_above","t":"SPY","n":50},"why":"사다리 2"},
  {"t":"SPY","w":10,"entry":"cond","cond":{"kind":"picker_band","bands":["경계","주의","정상"]},"why":"사다리 3, 꼭지 60 아래"},
  {"t":"XLV","w":8,"entry":"market","not_before":"2026-11-30","stop_close":null,"stop_cond":{"kind":"sma_below","t":"XLV","n":50},"why":"헬스케어 주도를 개별 사건 없이"},
  {"t":"ABBV","w":5,"entry":"limit","limit":280.27,"not_before":"2026-11-30","valid_until":"2026-12-18","stop_close":255,"why":"베타 0.19·RS 93"},
  {"t":"V","w":5,"entry":"limit","limit":414,"not_before":"2026-11-30","valid_until":"2026-12-18","stop_close":379,"why":"영업이익률 66.47%"},
  {"t":"CB","w":4,"entry":"limit","limit":370.87,"not_before":"2026-11-30","valid_until":"2026-12-18","stop_close":356.78,"why":"Picker 베타 -0.37·ATR 1.79%"},
  {"t":"BRK-B","w":4,"entry":"limit","limit":573.74,"not_before":"2026-11-30","valid_until":"2026-12-18","stop_close":528,"why":"베타 0.07, Picker 매수 1단"},
  {"t":"CVX","w":4,"entry":"limit","limit":204.31,"not_before":"2026-11-30","valid_until":"2026-12-18","stop_close":191.5,"why":"호르무즈 보험, 배당 3.38%"}],
  "signals":[
  {"cond":{"kind":"close_below","t":"SPY","level":696},"action":{"t":"SPY","side":"sell","shares":"all"},"why":"손절"},
  {"cond":{"kind":"sma_below","t":"SPY","n":200},"action":{"t":"SPY","side":"sell","shares":"all"},"why":"사다리 뒤 추세 재이탈"},
  {"cond":{"kind":"picker_band","bands":["심각"]},"action":{"t":"SPY","side":"sell","shares":"all"},"why":"꼭지 심각"},
  {"cond":{"kind":"picker_band","bands":["심각"]},"action":{"t":"XLV","side":"sell","frac":0.5},"why":"꼭지 심각"},
  {"cond":{"kind":"nav_dd_ge","value":5},"action":{"t":"SPY","side":"sell","shares":"all"},"why":"Keel 낙폭 상한"},
  {"cond":{"kind":"nav_dd_ge","value":5},"action":{"t":"XLV","side":"sell","frac":0.5},"why":"Keel 낙폭 상한"},
  {"cond":{"kind":"sma_below","t":"XLV","n":50},"action":{"t":"XLV","side":"sell","shares":"all"},"why":"손절"},
  {"cond":{"kind":"close_below","t":"ABBV","level":255},"action":{"t":"ABBV","side":"sell","shares":"all"},"why":"손절"},
  {"cond":{"kind":"close_below","t":"V","level":379},"action":{"t":"V","side":"sell","shares":"all"},"why":"손절"},
  {"cond":{"kind":"close_below","t":"CB","level":356.78},"action":{"t":"CB","side":"sell","shares":"all"},"why":"손절"},
  {"cond":{"kind":"close_below","t":"BRK-B","level":528},"action":{"t":"BRK-B","side":"sell","shares":"all"},"why":"손절"},
  {"cond":{"kind":"close_below","t":"CVX","level":191.5},"action":{"t":"CVX","side":"sell","shares":"all"},"why":"손절"}],
  "tickers":["SGOV","SPY","XLV","ABBV","V","CB","BRK-B","CVX"]},
 "falsifiers":[
  {"text":"S&P 500이 7,561.67을 넘으면 축소가 틀림","metric":"S&P 500 종가","op":">","value":7561.67,"by":"2026-12-11"},
  {"text":"LLY가 1,229.47을 잃으면 저베타 헬스케어 주도 가설이 틀림","metric":"LLY 종가","op":"<","value":1229.47,"by":"2026-12-11"},
  {"text":"TSM이 266 아래면 병목의 주인은 지지선에서 싸다는 가설이 틀림","metric":"TSM 종가","op":"<","value":266,"by":"2026-12-18"}],
 "votes":{
  "A:m1:QQQ 시장가 15%":"반대",
  "A:m1:QQQ 손절 close_below 608":"찬성",
  "A:m1:QQQ sma_above QQQ 50 → 15%":"반대",
  "A:m1:QQQ picker_band 경계·주의·정상 → 10%":"찬성",
  "A:m1:QQQ picker_band 심각 → 전량":"찬성",
  "A:m1:LLY 시장가 7%":"찬성",
  "A:m1:LLY 지정가 1331.6 4%":"찬성",
  "A:m1:PANW 시장가 6%":"찬성",
  "A:m1:PANW 지정가 335 3%":"찬성",
  "A:m1:GILD 시장가 6%":"반대",
  "A:m1:CRWD 지정가 196.41 5%":"반대",
  "A:m1:MSFT 지정가 475.91 5%":"반대",
  "A:m1:TSM 지정가 318.48 5%":"찬성",
  "A:m1:MU 지정가 450.3 4%":"찬성",
  "A:m2:SPY 시장가 10%":"찬성",
  "A:m2:SPY 손절 close_below 696":"찬성",
  "A:m2:BRK-B 시장가 5%":"반대",
  "A:m2:V 시장가 5%":"반대",
  "A:m2:ABBV 지정가 280.27 5%":"찬성",
  "A:m2:JNJ 지정가 263 4%":"반대",
  "A:m2:KO 지정가 95.37 3%":"반대",
  "A:m2:XOM 지정가 147.2 3%":"반대",
  "A:m2:GLD 시장가 6%":"반대",
  "A:m2:SGOV 시장가 35%":"찬성",
  "A:m2:SPY sma_above SPY 50 → 20%(+SGOV 매도)":"찬성",
  "A:m2:SPY picker_band 경계·주의·정상 → 15%":"찬성",
  "A:m2:SPY picker_band 심각 → 전량":"찬성",
  "C:m2:SGOV 시장가 25%":"찬성",
  "C:m2:XLP 시장가 10%":"반대",
  "C:m2:XLV 시장가 10%":"찬성",
  "C:m2:BRK-B 지정가 573.74/549.96 8%":"찬성",
  "C:m2:SPY 사다리 sma_above SPY 200·50, picker_band 주의·정상 각 15%":"찬성",
  "C:m2:SPY sma_below SPY 200 → 전량":"찬성",
  "C:m2:picker_band 심각 → SPY 전량·XLP·XLV·BRK-B 절반":"찬성",
  "C:m2:wind_pct_le 40 → SPY 30% 덜기":"반대",
  "C:m1:SGOV 시장가 15%":"찬성",
  "C:m1:ABBV 지정가 291.4 5%":"반대",
  "C:m1:ABBV 지정가 280.27 4%":"찬성",
  "C:m1:ABBV 손절 273":"반대",
  "C:m1:LLY 지정가 1331.6 6%":"찬성",
  "C:m1:LLY 손절 1248":"반대",
  "C:m1:GILD 지정가 171.8 5%":"반대",
  "C:m1:PANW 지정가 335 6%":"찬성",
  "C:m1:PANW 손절 310":"반대",
  "C:m1:V 지정가 414 6%":"찬성",
  "C:m1:QQQ 사다리 sma_above SPY 200·50, picker_band 주의·정상 각 15%":"찬성",
  "C:m1:QQQ sma_below SPY 200 → 전량":"찬성",
  "C:m1:picker_band 심각 → QQQ·PANW 전량, 나머지 절반":"찬성",
  "C:m1:wind_pct_le 40 → QQQ 30% 덜기":"반대",
  "C:m1:TSM·MU·AVGO 0%":"반대"}}
```
