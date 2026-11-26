# 분석가 A(국면) 2라운드 메모 — 2026-11-26 판 (미국 11/25 종가 기준)

- **판단 한 줄**: 셋 다 축소다. 남은 쟁점은 '지금 얼마를 싣느냐'다. 나는 바로 싣는 몫을 줄이되 0으로 두지는 않는다. m1은 QQQ 10%를 포함해 19%를 바로 사고, m2는 SPY 없이 방어 ETF 14%로 시작한다. 지수 몫은 200일선·50일선 사다리로 싣는다.
- **국면**: 축소 (유지)
- **확신도**: 64 (62에서 올림. 세 메모가 같은 국면을 각자 다른 길로 도출했다)
- **불명료**: 아니오
- **노출**:
  - m1 목표 55%: 바로 19%, 지정가 36%, 사다리를 다 타면 현금 한도 안에서 약 95%
  - m2 목표 36%: 바로 14%, 지정가 22%, 사다리를 다 타면 76%
- **바뀐 것**:
  - m1 바로 싣는 몫 34% → 19%
  - m2 SPY 시장가 10% → 0%(200일선 사다리로)
  - GLD·CRWD·JNJ·KO·XOM을 빼고 XLV·XLP·TXN·CB·CVX를 넣음
  - 대기 몫은 SGOV로(엔진 변경)

---

## 1. 동의하는 점

1. **국면·질문·빼는 종목이 셋 다 같다.** 셋 모두 축소이고, 질문은 '돈줄'이다. ORCL·CRWV·NVDA는 넣지 않는다. B는 병목이 "칩·전력·메모리를 지나 돈으로" 옮겨 갔다고 했다. 이것은 내 1번 변화(위험의 진원이 주식에서 신용으로)와 같은 말을 종목 쪽에서 한 것이다([Paper h2](https://hangseokemail-spec.github.io/news/#/2026-11-26/hot/h2) · [h6](https://hangseokemail-spec.github.io/news/#/2026-11-26/hot/h6)).
2. **C의 '도착점 통계' 반박은 맞다. 그래서 m2를 고쳤다.** 무풍의 60거래일 +8.05%(n=151)는 가는 길의 낙폭을 재지 않는다. 표본도 상승장 안에서 겹친 날들이다. 내 1라운드는 이 숫자를 '전량 현금은 위험하다'는 근거로 썼다. 그런데 m2 Keel에는 도착점보다 가는 길이 중요하다. 게다가 SPY는 200일선 아래 1.93%(Picker 시장 특징 `spy_d200` -0.0193, [Picker](https://hangseokemail-spec.github.io/chart/))밖에 안 된다. 200일선 회복을 기다리는 비용은 작다. **그래서 m2 SPY 시장가 10%를 빼고, C의 'SPY 200일선 아래 지수 노출 0' 규칙을 받는다.**
3. **C의 GLD 반대를 받는다.** SEOKONOMY 기준으로 11/20 주간에는 금·은·비트코인까지 함께 팔렸다([SEOKONOMY](https://hangseokemail-spec.github.io/news/seokonomy/)). 더 실무적인 이유도 있다. 묶음에는 GLD의 50일선 위치가 없다. 이미 그 아래라면 내가 건 `sma_below GLD 50` 손절이 첫날 바로 발동해 사고팔기만 한다. 확인할 수 없는 보험은 넣지 않는다. **GLD를 뺀다.**
4. **B의 CRWD 지적(지스케일러 인수로 주식 수 약 19% 증가, SEPA 탈락)을 받는다.** CRWD를 뺀다. 보안은 PANW 하나로 둔다.
5. **B의 TXN을 받는다.** ADI(+6.44%)와 TXN(+4.55%)이 11/25 올랐다. AI 빚과 상관없는 아날로그 회복이다. 내 3번 변화(소재 +2.29%·산업재 +1.05%로 경기 쪽 순환)와 같은 흐름이다([Paper 실적](https://hangseokemail-spec.github.io/news/#/2026-11-26/earnings) · [Picker #TXN](https://hangseokemail-spec.github.io/chart/#TXN)). 지지 265.31(8번 닿음)과 200일선 264.92가 겹치는 266은 근거가 단단하다. 다만 TXN의 섹터 상태는 '조정'(XLK 1개월 -17.8%)이고 베타는 2.09라서 7%가 아니라 5%로 담는다.
6. **C의 XLV·XLP를 받는다(크기는 줄여서).** 50일선 위를 지키는 RS 90+ 주도주 다섯 가운데 넷(GILD·ABBV·LLY·AMGN)이 헬스케어다. 개별 방어주는 52주 고점 근처라 과열이다(C: PG 99.2%, KO 97.0%). 그러니 Keel의 '바로 사는 몫'은 개별주보다 섹터 ETF가 낫다. Picker 섹터 상태도 XLV는 '상승'(1개월 +2.5%), XLP는 '상승'(1개월 +5.9%)이다([Picker #LLY](https://hangseokemail-spec.github.io/chart/#LLY) · [#PG](https://hangseokemail-spec.github.io/chart/#PG)). 이 값이 50일선 손절이 첫날 발동할 위험이 낮다는 근거다. 크기는 XLV 8%, XLP 6%다. XLP를 줄인 이유는 실질 소비가 0.0%이고 방어 쏠림이 이미 +13.4%p라서다.
7. **B의 MU 기한 12/16(12/17 실적 전)과 CVX·CB를 받는다.** 에너지 보험은 CVX 204.31이 낫다. 내 XOM 147.2보다 가까워 실제로 체결될 가능성이 크고, 배당은 3.38%다. CB는 베타 -0.37, ATR 1.79%로 Keel의 낙폭 방어에 맞다([Picker #CVX](https://hangseokemail-spec.github.io/chart/#CVX) · [#CB](https://hangseokemail-spec.github.io/chart/#CB)).
8. **C의 사다리 첫 칸(SPY 200일선 회복)을 받는다.** 내 1라운드는 QQQ 50일선을 썼다. 셋 다 SPY 기준으로 맞추면 판정이 하나로 모인다. SPY 200일선은 1.93%만 위에 있어, 반등이 오면 첫 칸이 빨리 켜진다.

## 2. 반박하는 점

1. **C의 m1 '지금 0~5%'에 반대한다(가장 큰 반대).**
   - 근거 ①: 풍향계가 '순풍'(55.5)을 찍은 11/20이 지금까지 이번 조정의 최저 종가일(S&P 500 6,910.39)이었다. 공포가 가장 컸던 날이 저점이었다. 순풍의 60거래일 성적은 평균 +19.4%, 승률 100%(n=11)다([현황판 wind](https://hangseokemail-spec.github.io/seoks/?tab=wind&date=2026-11-25), [현황판 board](https://hangseokemail-spec.github.io/seoks/?tab=board&date=2026-11-25)).
   - 근거 ②: m1의 목표는 지수를 이기는 것이다. 0%에서 시작하면 V자 반등에서 사다리 첫 칸이 켜질 때까지 지수 상승분을 통째로 내준다. 그 몫을 메울 길이 없다.
   - 근거 ③: C의 양보안(QQQ 10% 시장가, 손절 608)은 비용이 정해져 있다. 608은 묶음 원자료로도 확인된다. 현황판 장중 자료의 11/25 QQQ 저점이 608.665이고, C가 Stock 시세로 본 11/20 종가 608.45와 겹친다. 두 저점이 같은 자리다. 이 아래 종가는 이중 바닥이 깨졌다는 뜻이라 손절 근거로 맞다.
   - **처리**: C의 양보안을 그대로 받아 QQQ 10%를 시장가로 산다. 여기에 사요 1차분 수준의 LLY 5%·PANW 4%를 더해 19%로 시작한다.
2. **C의 'SPY 200일선 아래면 QQQ 전량'(`sma_below SPY 200`)은 m1에서 반대한다.** QQQ를 들고 시작하는 안에서는 SPY가 지금 200일선 아래라 11/27 종가에 바로 발동해 사자마자 판다. m1 지수 몫의 손절은 `close_below QQQ 608`과 `nav_dd_ge 12`로 대신한다. m2에서는 SPY를 0%로 시작하므로 C의 규칙을 그대로 쓴다.
3. **C의 손절 PANW 310·LLY 1248에 반대한다.**
   - PANW: 310은 지지 310.21 바로 밑이다. ATR이 5.71%라 흔들림에 털린다.
   - LLY: 사요가 앱 손절(1,248.46)을 일부러 1,208로 낮춘 판정이 있다([Picker #LLY](https://hangseokemail-spec.github.io/chart/#LLY) · [#PANW](https://hangseokemail-spec.github.io/chart/#PANW)).
   - 사요 손절(PANW 286, LLY 1208)을 쓰고, 대신 비중을 줄여 한 종목 손실을 맞춘다. C의 '한 종목 손절 손실 0.6% 이내' 원칙에는 찬성한다.
4. **B의 `wind_pct_le 77` → QQQ 전량·SPY 절반 매도에 반대한다.** 3년 표본에서 '역풍'의 60거래일 성적은 평균 +3.72%, 승률 81%(n=529)다. 매도 신호가 아니다. 백분위 77은 점수 45, 곧 '역풍' 문턱일 뿐이다.
   - **대안**: 깊은 역풍만 Keel에서 30% 덜어 내는 C의 규칙을 받는다. 다만 새 조건인 점수 기준(`wind_score_le 40`)으로 바꿔서 쓴다. '강한 역풍'의 20거래일 성적이 평균 -0.2%이니, 낙폭이 먼저인 Keel에는 근거가 있다. m1에는 걸지 않는다.
5. **B의 m2 SPY 시장가 15%에 반대한다.** 이유는 동의 2번과 같다. 200일선까지 1.93%이니 기다리는 비용이 작다.
6. **B의 TSM 돌파 추가(`close_above 369.15`)에 반대한다.** 369.15는 아직 50일선(418.26)과 200일선(402.23)보다 한참 아래다. 하락 추세 안의 첫 저항을 넘는 것은 추세 회복이 아니다. TSM 추가는 깊은 지지선 지정가로만 한다.
7. **B·C의 m1 V·ABBV에 반대한다.** 둘 다 좋은 회사지만 베타가 0.24와 -0.12다. Alpha의 이길 수가 되지 못하고 종목 칸만 쓴다. 두 종목은 m2에 둔다. m1의 방어 쪽 주도주 몫은 LLY·GILD로 채운다. 헬스케어 합계는 지정가가 다 차도 15%로, C가 제안한 20% 상한 안이다.
8. **C의 사다리 셋째 칸('주의'·'정상', 꼭지 40 이하)은 너무 늦다.** 지금 68에서 40까지 내려오려면 분산일 20점 항목이 거의 다 빠져야 한다. B처럼 '경계'(60 이하)부터 켜되 크기를 줄인다(m1 6%, m2 10%).
9. **데이터 주의(C에게)**: C의 SPY 이동평균값(716.70·733.16·741.85·757.89)과 2025년 3~4월 경로는 Seok's Stock 시세이고 묶음 밖이다. 판 파일에는 묶음의 `spy_d200 -0.0193`과 현황판 장중 저점(QQQ 608.665, SPY 696.275)만 쓰자. 검증(validate.py)에 걸리지 않게 하기 위해서다.

## 3. 바뀐 내 판단

- 국면은 축소 그대로다. 바로 싣는 몫을 줄인 이유는 두 가지다. 하나는 C의 '도착점 통계' 반박이다. 다른 하나는 엔진의 SGOV 자동 매도다. 이제 대기 몫을 SGOV에 넣어도 사다리가 현금 부족으로 덜 사지 않는다. 그래서 현금으로 기다리는 비용이 사라졌다.
- **새 조건을 이렇게 쓴다.**
  - `wind_score_ge 55` → m1 QQQ +6%. 공포가 11/20 수준으로 다시 커지는 날을 노린다. 지금 점수는 51이라 바로 발동하지 않는다.
  - `wind_score_le 40` → m2 SPY 30% 덜기.
  - `nav_dd_ge` → m1 12%, m2 5%에서 차단기로 쓴다. m2 5%는 C의 '-5%면 절반' 제안을 엔진으로 옮긴 것이다.
  - `not_before 2026-12-10` → m1 TSM 2차(289.78)에만 건다. 사요가 '발표 뒤 종가로 확인'하라고 한 FOMC 반응 구간에서 체결되도록 한다.
- **m1 빈칸 하나**는 AVGO를 12/10 판(실적 뒤)에서 다시 보기 위해 비워 둔다. B의 제안을 받았다.

## 4. 최종 제안 포트

공통 사항:
- 11/27 시가부터 체결된다. 지정가 근거는 모두 Picker 사요 1·2차 매수가이거나 Picker 지지선이다.
- 손절은 사요 손절 종가를 쓰고, 사요가 없는 종목(TXN·CB)은 Picker 손절이나 B의 계산을 쓴다.
- 조건은 한 번 발동하면 끝이다. 그래서 판마다 다시 건다(C 제안에 찬성).

### m1 Alpha — 9종목(1칸은 AVGO용 빈칸)

| 종목 | 비중 | 방식 | 가격 | 기한·not_before | 손절 종가 | 근거 |
|---|---|---|---|---|---|---|
| QQQ | 10% | 시장가 | — | — | 608 | 반등 베타. 11/20 종가와 11/25 장중 저점이 겹치는 이중 바닥 · [Paper h1](https://hangseokemail-spec.github.io/news/#/2026-11-26/hot/h1) · [현황판 board](https://hangseokemail-spec.github.io/seoks/?tab=board&date=2026-11-25) |
| LLY | 5% | 시장가 | — | — | 1208 | RS 92, 50일선 위, 영업이익률 51.25% · [Picker #LLY](https://hangseokemail-spec.github.io/chart/#LLY) · [TOP100](https://hangseokemail-spec.github.io/top100/#co-lly) |
| LLY | 5% | 지정가 | 1331.6 | ~12/11 | 1208 | 사요 1차 매수가 = 첫 지지선 |
| PANW | 4% | 시장가 | — | — | 286 | Picker 종가 TOP 선정, RS 98, 보안 지출(h10) · [Picker #PANW](https://hangseokemail-spec.github.io/chart/#PANW) · [Paper h10](https://hangseokemail-spec.github.io/news/#/2026-11-26/hot/h10) |
| PANW | 4% | 지정가 | 335 | ~12/18 | 286 | 사요 1차(지지 334.75) |
| GILD | 5% | 지정가 | 171.8 | ~12/11 | 159.25 | RS 94, 50일선 위. 52주 고점 근처라 Picker 지지에서(C 안) · [Picker #GILD](https://hangseokemail-spec.github.io/chart/#GILD) |
| TXN | 5% | 지정가 | 266 | ~12/11 | 247 | 지지 265.31(8번 닿음)과 200일선 264.92가 겹침, AI 빚과 무관한 아날로그 회복(B 안) · [Picker #TXN](https://hangseokemail-spec.github.io/chart/#TXN) · [TOP100](https://hangseokemail-spec.github.io/top100/#co-txn) |
| MSFT | 4% | 지정가 | 475.91 | ~12/11 | 418 | 영업이익률 47.1%, 현금이 넉넉한 AI · [Picker #MSFT](https://hangseokemail-spec.github.io/chart/#MSFT) |
| TSM | 4% | 지정가 | 318.48 | ~12/31 | 266 | 병목의 주인, 선행PER 14.82 · [Picker #TSM](https://hangseokemail-spec.github.io/chart/#TSM) · [TOP100](https://hangseokemail-spec.github.io/top100/#co-tsm) |
| TSM | 5% | 지정가 | 289.78 | ~12/31, not_before 12/10 | 266 | 사요 2차. FOMC 반응 뒤에만 체결 |
| MU | 4% | 지정가 | 450.3 | ~12/16 | 383 | 메모리 가격 결정력(h7), 12/17 실적 전까지만 · [Picker #MU](https://hangseokemail-spec.github.io/chart/#MU) · [Paper h7](https://hangseokemail-spec.github.io/news/#/2026-11-26/hot/h7) |
| SGOV | 76% | 시장가 | — | — | — | 대기 몫. 지정가·사다리 매수 때 엔진이 자동으로 판다 |

주식 비중은 바로 19%이고 지정가가 다 차면 55%다. 처음 현금은 약 5%이고, 지정가는 SGOV를 팔아 채운다.

**m1 조건 주문**

| 조건 | 행동 |
|---|---|
| `sma_above SPY 200` | QQQ 매수 w 0.12 |
| `sma_above SPY 50` | QQQ 매수 w 0.12 |
| `picker_band ["경계","주의","정상"]` | QQQ 매수 w 0.06 |
| `wind_score_ge 55` | QQQ 매수 w 0.06 (공포가 11/20 수준으로 다시 커질 때) |
| `close_above LLY 1475.25` | LLY 매수 w 0.04 (52주 고점 돌파, B 안) |
| `close_above PANW 368.49` | PANW 매수 w 0.04 (저항 돌파로 50일선 366.18 회복, B 안) |
| `close_below QQQ 608` | QQQ 전량 매도 |
| `picker_band ["심각"]` | QQQ 전량 매도 + PANW frac 0.5 매도 |
| `nav_dd_ge 12` | QQQ 전량 매도 (차단기) |
| `close_below` LLY 1208 · PANW 286 · GILD 159.25 · TXN 247 · MSFT 418 · TSM 266 · MU 383 | 각 종목 전량 매도 |

### m2 Keel — 9종목

| 종목 | 비중 | 방식 | 가격 | 기한 | 손절 | 근거 |
|---|---|---|---|---|---|---|
| XLV | 8% | 시장가 | — | — | `sma_below XLV 50` → 전량 | 주도주 넷이 헬스케어, 섹터 '상승'(C 안) · [Picker](https://hangseokemail-spec.github.io/chart/) |
| XLP | 6% | 시장가 | — | — | `sma_below XLP 50` → 전량 | 개별 방어주 과열을 ETF로 나눔, 섹터 '상승'(C 안, 크기 줄임) · [Picker #PG](https://hangseokemail-spec.github.io/chart/#PG) |
| BRK-B | 4% | 지정가 | 573.74 | ~12/11 | 528 | 베타 0.07, 현금을 쥔 쪽(C 안) · [Picker #BRK-B](https://hangseokemail-spec.github.io/chart/#BRK-B) |
| BRK-B | 4% | 지정가 | 549.96 | ~12/18 | 528 | 사요 1차 |
| V | 4% | 지정가 | 414 | ~12/18 | 379 | 영업이익률 66.47%, RS 90 · [Picker #V](https://hangseokemail-spec.github.io/chart/#V) |
| ABBV | 4% | 지정가 | 280.27 | ~12/18 | 255 | 베타 -0.12, 50일선 · [Picker #ABBV](https://hangseokemail-spec.github.io/chart/#ABBV) |
| CVX | 3% | 지정가 | 204.31 | ~12/18 | 191.5 | 호르무즈(h9) 보험(B 안) · [Picker #CVX](https://hangseokemail-spec.github.io/chart/#CVX) · [Paper h9](https://hangseokemail-spec.github.io/news/#/2026-11-26/hot/h9) |
| CB | 3% | 지정가 | 370.87 | ~12/18 | 356.78 | 베타 -0.37, ATR 1.79%(B 안) · [Picker #CB](https://hangseokemail-spec.github.io/chart/#CB) |
| SGOV | 82% | 시장가 | — | — | — | 대기 몫. 지정가·사다리 매수 때 엔진이 자동으로 판다 |
| SPY | 0% | 조건 | — | — | 아래 표 | 200일선 아래에서는 지수 노출 0 |

주식 비중은 바로 14%이고 지정가가 다 차면 36%다. 처음 현금은 약 4%이고, 지정가는 SGOV를 팔아 채운다.

**m2 조건 주문**

| 조건 | 행동 |
|---|---|
| `sma_above SPY 200` | SPY 매수 w 0.15 |
| `sma_above SPY 50` | SPY 매수 w 0.15 |
| `picker_band ["경계","주의","정상"]` | SPY 매수 w 0.10 |
| `sma_below SPY 200` | SPY 전량 매도 (들고 있을 때만 발동) |
| `picker_band ["심각"]` | SPY 전량 + XLV·XLP 각 frac 0.5 매도 |
| `nav_dd_ge 5` | SPY·XLV·XLP 각 frac 0.5 매도 |
| `wind_score_le 40` | SPY frac 0.3 매도 (깊은 역풍) |
| `close_below` BRK-B 528 · V 379 · ABBV 255 · CVX 191.5 · CB 356.78 | 각 종목 전량 매도 |

## 5. 틀렸다고 볼 조건 셋 (1라운드 그대로)
1. S&P 500 종가가 7,323.63 위로 2026-12-08까지 올라서면 축소가 너무 조심스러웠다.
2. S&P 500 종가가 6,910.39 아래로 2026-12-11까지 내려가면 방어였어야 했다. 그 경우 다음 판에서 대기 지정가를 모두 취소하자는 C의 안에 찬성한다.
3. 하이일드 스프레드(현황판)가 3.76%를 2026-12-04까지 넘으면 방어였어야 했다. 이때도 같은 처리를 한다.

참고로 B와 C는 첫째 조건에 7,561.67(SEOKONOMY가 적은 11/16주 출발값)을 썼다. 나는 FOMC 전에 판정이 나는 7,323.63을 쓴다. 의장이 하나로 고르면 된다.

```json
{"role":"A","stance":"축소","confidence":64,"unclear":false,
 "headline":"셋 다 축소 — 바로 싣는 몫은 줄이되 0은 아니다. m1 19%, m2는 SPY 없이 방어 ETF 14%로 시작하고 지수는 200·50일선 사다리로",
 "m1":{"exposure":55,"exposure_now":19,"exposure_max_on_confirm":95,"holdings":[
   {"t":"QQQ","w":10,"entry":"market","stop_close":608,"why":"반등 베타, 11/20 종가·11/25 장중 저점(608.665)이 겹치는 이중 바닥 손절","links":["https://hangseokemail-spec.github.io/news/#/2026-11-26/hot/h1","https://hangseokemail-spec.github.io/seoks/?tab=board&date=2026-11-25"]},
   {"t":"LLY","w":5,"entry":"market","stop_close":1208,"why":"RS 92 50일선 위 주도주","links":["https://hangseokemail-spec.github.io/chart/#LLY","https://hangseokemail-spec.github.io/top100/#co-lly"]},
   {"t":"LLY","w":5,"entry":"limit","limit":1331.6,"valid_until":"2026-12-11","stop_close":1208,"why":"사요 1차","links":["https://hangseokemail-spec.github.io/chart/#LLY"]},
   {"t":"PANW","w":4,"entry":"market","stop_close":286,"why":"종가 TOP 선정, RS 98","links":["https://hangseokemail-spec.github.io/chart/#PANW","https://hangseokemail-spec.github.io/news/#/2026-11-26/hot/h10"]},
   {"t":"PANW","w":4,"entry":"limit","limit":335,"valid_until":"2026-12-18","stop_close":286,"why":"사요 1차","links":["https://hangseokemail-spec.github.io/chart/#PANW"]},
   {"t":"GILD","w":5,"entry":"limit","limit":171.8,"valid_until":"2026-12-11","stop_close":159.25,"why":"RS 94 50일선 위, 고점 근처라 지지에서","links":["https://hangseokemail-spec.github.io/chart/#GILD"]},
   {"t":"TXN","w":5,"entry":"limit","limit":266,"valid_until":"2026-12-11","stop_close":247,"why":"지지 265.31·200일선 겹침, 아날로그 회복","links":["https://hangseokemail-spec.github.io/chart/#TXN","https://hangseokemail-spec.github.io/top100/#co-txn"]},
   {"t":"MSFT","w":4,"entry":"limit","limit":475.91,"valid_until":"2026-12-11","stop_close":418,"why":"현금 넉넉한 AI","links":["https://hangseokemail-spec.github.io/chart/#MSFT"]},
   {"t":"TSM","w":4,"entry":"limit","limit":318.48,"valid_until":"2026-12-31","stop_close":266,"why":"병목의 주인, 사요 1차","links":["https://hangseokemail-spec.github.io/chart/#TSM","https://hangseokemail-spec.github.io/top100/#co-tsm"]},
   {"t":"TSM","w":5,"entry":"limit","limit":289.78,"valid_until":"2026-12-31","not_before":"2026-12-10","stop_close":266,"why":"사요 2차, FOMC 반응 뒤","links":["https://hangseokemail-spec.github.io/chart/#TSM"]},
   {"t":"MU","w":4,"entry":"limit","limit":450.3,"valid_until":"2026-12-16","stop_close":383,"why":"메모리 가격 결정력, 실적 전까지","links":["https://hangseokemail-spec.github.io/chart/#MU","https://hangseokemail-spec.github.io/news/#/2026-11-26/hot/h7"]},
   {"t":"SGOV","w":76,"entry":"market","stop_close":null,"why":"대기 몫, 엔진 자동 매도로 매수 재원"}],
  "signals":[
   {"cond":{"kind":"sma_above","t":"SPY","n":200},"action":{"t":"QQQ","side":"buy","w":0.12}},
   {"cond":{"kind":"sma_above","t":"SPY","n":50},"action":{"t":"QQQ","side":"buy","w":0.12}},
   {"cond":{"kind":"picker_band","bands":["경계","주의","정상"]},"action":{"t":"QQQ","side":"buy","w":0.06}},
   {"cond":{"kind":"wind_score_ge","value":55},"action":{"t":"QQQ","side":"buy","w":0.06}},
   {"cond":{"kind":"close_above","t":"LLY","level":1475.25},"action":{"t":"LLY","side":"buy","w":0.04}},
   {"cond":{"kind":"close_above","t":"PANW","level":368.49},"action":{"t":"PANW","side":"buy","w":0.04}},
   {"cond":{"kind":"close_below","t":"QQQ","level":608},"action":{"t":"QQQ","side":"sell","shares":"all"}},
   {"cond":{"kind":"picker_band","bands":["심각"]},"action":{"t":"QQQ","side":"sell","shares":"all"}},
   {"cond":{"kind":"picker_band","bands":["심각"]},"action":{"t":"PANW","side":"sell","frac":0.5}},
   {"cond":{"kind":"nav_dd_ge","value":12},"action":{"t":"QQQ","side":"sell","shares":"all"}},
   {"cond":{"kind":"close_below","t":"LLY","level":1208},"action":{"t":"LLY","side":"sell","shares":"all"}},
   {"cond":{"kind":"close_below","t":"PANW","level":286},"action":{"t":"PANW","side":"sell","shares":"all"}},
   {"cond":{"kind":"close_below","t":"GILD","level":159.25},"action":{"t":"GILD","side":"sell","shares":"all"}},
   {"cond":{"kind":"close_below","t":"TXN","level":247},"action":{"t":"TXN","side":"sell","shares":"all"}},
   {"cond":{"kind":"close_below","t":"MSFT","level":418},"action":{"t":"MSFT","side":"sell","shares":"all"}},
   {"cond":{"kind":"close_below","t":"TSM","level":266},"action":{"t":"TSM","side":"sell","shares":"all"}},
   {"cond":{"kind":"close_below","t":"MU","level":383},"action":{"t":"MU","side":"sell","shares":"all"}}],
  "tickers":["QQQ","LLY","PANW","GILD","TXN","MSFT","TSM","MU","SGOV"],"reserved_slot":"AVGO — 12/10 판"},
 "m2":{"exposure":36,"exposure_now":14,"exposure_max_on_confirm":76,"holdings":[
   {"t":"XLV","w":8,"entry":"market","stop_close":null,"stop_rule":{"kind":"sma_below","t":"XLV","n":50},"why":"주도주 넷이 헬스케어, 섹터 상승","links":["https://hangseokemail-spec.github.io/chart/"]},
   {"t":"XLP","w":6,"entry":"market","stop_close":null,"stop_rule":{"kind":"sma_below","t":"XLP","n":50},"why":"개별 방어주 과열을 ETF로","links":["https://hangseokemail-spec.github.io/chart/#PG"]},
   {"t":"BRK-B","w":4,"entry":"limit","limit":573.74,"valid_until":"2026-12-11","stop_close":528,"why":"베타 0.07, 현금 보유자","links":["https://hangseokemail-spec.github.io/chart/#BRK-B"]},
   {"t":"BRK-B","w":4,"entry":"limit","limit":549.96,"valid_until":"2026-12-18","stop_close":528,"why":"사요 1차","links":["https://hangseokemail-spec.github.io/chart/#BRK-B"]},
   {"t":"V","w":4,"entry":"limit","limit":414,"valid_until":"2026-12-18","stop_close":379,"why":"영업이익률 66.47%, RS 90","links":["https://hangseokemail-spec.github.io/chart/#V"]},
   {"t":"ABBV","w":4,"entry":"limit","limit":280.27,"valid_until":"2026-12-18","stop_close":255,"why":"베타 -0.12, 50일선","links":["https://hangseokemail-spec.github.io/chart/#ABBV"]},
   {"t":"CVX","w":3,"entry":"limit","limit":204.31,"valid_until":"2026-12-18","stop_close":191.5,"why":"유가 보험","links":["https://hangseokemail-spec.github.io/chart/#CVX","https://hangseokemail-spec.github.io/news/#/2026-11-26/hot/h9"]},
   {"t":"CB","w":3,"entry":"limit","limit":370.87,"valid_until":"2026-12-18","stop_close":356.78,"why":"베타 -0.37, ATR 1.79%","links":["https://hangseokemail-spec.github.io/chart/#CB"]},
   {"t":"SGOV","w":82,"entry":"market","stop_close":null,"why":"대기 몫, 엔진 자동 매도로 지정가·사다리 재원"}],
  "signals":[
   {"cond":{"kind":"sma_above","t":"SPY","n":200},"action":{"t":"SPY","side":"buy","w":0.15}},
   {"cond":{"kind":"sma_above","t":"SPY","n":50},"action":{"t":"SPY","side":"buy","w":0.15}},
   {"cond":{"kind":"picker_band","bands":["경계","주의","정상"]},"action":{"t":"SPY","side":"buy","w":0.10}},
   {"cond":{"kind":"sma_below","t":"SPY","n":200},"action":{"t":"SPY","side":"sell","shares":"all"}},
   {"cond":{"kind":"picker_band","bands":["심각"]},"action":{"t":"SPY","side":"sell","shares":"all"}},
   {"cond":{"kind":"picker_band","bands":["심각"]},"action":{"t":"XLV","side":"sell","frac":0.5}},
   {"cond":{"kind":"picker_band","bands":["심각"]},"action":{"t":"XLP","side":"sell","frac":0.5}},
   {"cond":{"kind":"nav_dd_ge","value":5},"action":{"t":"SPY","side":"sell","frac":0.5}},
   {"cond":{"kind":"nav_dd_ge","value":5},"action":{"t":"XLV","side":"sell","frac":0.5}},
   {"cond":{"kind":"nav_dd_ge","value":5},"action":{"t":"XLP","side":"sell","frac":0.5}},
   {"cond":{"kind":"wind_score_le","value":40},"action":{"t":"SPY","side":"sell","frac":0.3}},
   {"cond":{"kind":"sma_below","t":"XLV","n":50},"action":{"t":"XLV","side":"sell","shares":"all"}},
   {"cond":{"kind":"sma_below","t":"XLP","n":50},"action":{"t":"XLP","side":"sell","shares":"all"}},
   {"cond":{"kind":"close_below","t":"BRK-B","level":528},"action":{"t":"BRK-B","side":"sell","shares":"all"}},
   {"cond":{"kind":"close_below","t":"V","level":379},"action":{"t":"V","side":"sell","shares":"all"}},
   {"cond":{"kind":"close_below","t":"ABBV","level":255},"action":{"t":"ABBV","side":"sell","shares":"all"}},
   {"cond":{"kind":"close_below","t":"CVX","level":191.5},"action":{"t":"CVX","side":"sell","shares":"all"}},
   {"cond":{"kind":"close_below","t":"CB","level":356.78},"action":{"t":"CB","side":"sell","shares":"all"}}],
  "tickers":["XLV","XLP","BRK-B","V","ABBV","CVX","CB","SGOV","SPY"]},
 "falsifiers":[
   {"text":"S&P 500이 급락 전 11/18 종가를 FOMC 전에 되찾으면 축소가 너무 조심스러웠다","metric":"S&P 500 종가","op":">","value":7323.63,"by":"2026-12-08"},
   {"text":"S&P 500이 11/20 종가 아래면 반등 시도 실패, 방어였어야 했다","metric":"S&P 500 종가","op":"<","value":6910.39,"by":"2026-12-11"},
   {"text":"하이일드가 1년 최고를 넘으면 신용이 번진 것, 방어였어야 했다","metric":"하이일드 스프레드(현황판)","op":">","value":3.76,"by":"2026-12-04"}],
 "votes":{
   "B:m1:LLY 시장가 6%":"찬성",
   "B:m1:LLY 지정가 1331.6 5%":"찬성",
   "B:m1:LLY 조건 close_above 1475.25 4%":"찬성",
   "B:m1:PANW 시장가 4%":"찬성",
   "B:m1:PANW 지정가 335 4%":"찬성",
   "B:m1:PANW 지정가 311 4%":"반대",
   "B:m1:PANW 조건 close_above 368.49 4%":"찬성",
   "B:m1:TXN 지정가 266 7%":"찬성",
   "B:m1:TSM 지정가 318.48 4%":"찬성",
   "B:m1:TSM 지정가 289.78 6%":"찬성",
   "B:m1:TSM 조건 close_above 369.15 5%":"반대",
   "B:m1:MU 지정가 450.3 5% (~12/16)":"찬성",
   "B:m1:ABBV 지정가 280.27 5%":"반대",
   "B:m1:V 지정가 414 5%":"반대",
   "B:m1:QQQ 조건 sma_above SPY 50 15%":"찬성",
   "B:m1:꼭지 심각 → QQQ 전량·PANW 절반":"찬성",
   "B:m1:wind_pct_le 77 → QQQ 전량":"반대",
   "B:m1:손절 LLY 1208·PANW 286·TXN 247·TSM 266·MU 383":"찬성",
   "B:m2:SGOV 시장가 35%":"찬성",
   "B:m2:SPY 시장가 15%":"반대",
   "B:m2:SPY 조건 sma_above SPY 50 10%":"찬성",
   "B:m2:SPY 조건 picker_band 경계·주의·정상 10%":"찬성",
   "B:m2:LLY 시장가 5%":"반대",
   "B:m2:LLY 지정가 1331.6 4%":"반대",
   "B:m2:ABBV 지정가 280.27 5%":"찬성",
   "B:m2:V 지정가 414 5%":"찬성",
   "B:m2:CB 지정가 370.87 5%":"찬성",
   "B:m2:CVX 지정가 204.31 5%":"찬성",
   "B:m2:꼭지 심각 → SPY 전량":"찬성",
   "B:m2:wind_pct_le 77 → SPY 절반":"반대",
   "B:m2:손절 LLY 1208·ABBV 255·V 379·CB 356.78·CVX 191.5":"찬성",
   "C:m1:지금 주식 0~5%(목표 32%)":"반대",
   "C:m1:SGOV 시장가 15%":"찬성",
   "C:m1:ABBV 지정가 291.4 5%·280.27 4%":"반대",
   "C:m1:LLY 지정가 1331.6 6% (~12/4)":"찬성",
   "C:m1:GILD 지정가 171.8 5%":"찬성",
   "C:m1:PANW 지정가 335 6%":"찬성",
   "C:m1:V 지정가 414 6%":"반대",
   "C:m1:QQQ 조건 sma_above SPY 200 15%":"찬성",
   "C:m1:QQQ 조건 sma_above SPY 50 15%":"찬성",
   "C:m1:QQQ 조건 picker_band 주의·정상 15%":"반대",
   "C:m1:sma_below SPY 200 → QQQ 전량":"반대",
   "C:m1:꼭지 심각 → QQQ·PANW 전량, ABBV·LLY·GILD·V 절반":"찬성",
   "C:m1:wind_pct_le 40 → QQQ 30% 덜기":"반대",
   "C:m1:손절 ABBV 273":"찬성",
   "C:m1:손절 LLY 1248":"반대",
   "C:m1:손절 GILD 159":"찬성",
   "C:m1:손절 PANW 310":"반대",
   "C:m1:손절 V 387":"반대",
   "C:m1:양보안 QQQ 시장가 10% 손절 608":"찬성",
   "C:m2:SGOV 시장가 25%":"찬성",
   "C:m2:XLP 시장가 10%":"찬성",
   "C:m2:XLV 시장가 10%":"찬성",
   "C:m2:BRK-B 지정가 573.74 4%·549.96 4%":"찬성",
   "C:m2:SPY 조건 sma_above SPY 200 15%":"찬성",
   "C:m2:SPY 조건 sma_above SPY 50 15%":"찬성",
   "C:m2:SPY 조건 picker_band 주의·정상 15%":"반대",
   "C:m2:sma_below SPY 200 → SPY 전량":"찬성",
   "C:m2:꼭지 심각 → SPY 전량, XLP·XLV·BRK-B 절반":"찬성",
   "C:m2:XLP·XLV 50일선 아래 → 전량":"찬성",
   "C:m2:BRK-B 손절 528":"찬성",
   "C:m2:wind_pct_le 40 → SPY 30% 덜기(wind_score_le 40으로 바꿔서)":"찬성",
   "C:m2:GLD 넣지 않음":"찬성"}}
```
