---
name: "market-turning-points"
description: "미국 시장의 꼭지·바닥·변곡점을 분산일, 팔로스루 데이(FTD), 주도주 약화, 시장 폭, 방어 섹터 순환, 심리 지표로 점수화해 노출 비중을 제안할 때 사용. '시장 꼭지', '바닥 확인', '변곡점', 'FTD', '분산일' 요청에 사용."
---

# 시장 꼭지·바닥 점검

> 판 2026-12-22 · 원본: 허브 `core/skills/market-turning-points/SKILL.md`. 계정에 저장된 사본을 읽고 있다면, 열 수 있을 때 원본(허브 또는 https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/skills/market-turning-points/SKILL.md)의 판 날짜를 보고 더 새것이면 그 글을 따른다. 못 열면 이 글대로 한다.

미국 시장이 꼭지를 만드는 중인지, 바닥을 확인했는지를 규칙에 따라 점수로 판단하고, 주식 노출 비중을 숫자로 제안한다. 답은 한국어로 한다.

먼저 알아 둘 원칙: 이 스킬은 꼭지와 바닥을 **예측**하지 않는다. 위험이 쌓이는지(꼭지 점수)와 바닥이 **확인**됐는지(바닥 점수)를 본다. 신호는 대체로 늦게 나오며, 그 대신 감정이 아닌 규칙으로 판단하게 해 준다. 답에도 이 점을 한 줄로 밝힌다.

**먼저 허브 `core/criteria/current.json`과 `core/criteria/CHARTER.md` 0절을 읽는다(금융 판단 기준 = 상위법, 12/19 석스님).** 아래 표와 점수는 참고 재료다. 노출·현금·교체·손절 권고가 기준판과 다르면 기준판을 따르고, 다르다는 사실을 답에 한 줄로 밝힌다.

## 0. 시장 국면부터 정한다

S&P 500(^GSPC)과 나스닥 종합(^IXIC)의 최근 고점 대비 낙폭으로 어떤 점검을 할지 정한다.

- 고점 대비 -5% 이내, 50일선 위: **상승 국면** → 꼭지 점수(2장) 위주
- -5% ~ -10%: **압력 국면** → 꼭지 점수 + 바닥 점수 둘 다
- -10% 이하 또는 200일선 아래: **조정 국면** → 바닥 점수(3장) 위주

## 1. 데이터 모으기

판단은 반드시 최신 데이터로 한다. 기억에 있는 지수 수준이나 뉴스로 판단하지 않는다.

1. 먼저 Seok's Picker가 날마다 같은 규칙으로 계산해 둔 값을 읽는다: `https://seoks.app/chart/data/index.json`의 `market.turn`(국면, 꼭지·바닥 점수와 항목별 점수, 분산일, 주도주(RS 90 이상) 50일선 아래 비율, 50일선 위 종목 비율, 노출 제안, 기준일 `asof`). 주도주를 전 종목 RS 순위로 고르고 시장 폭도 직접 세므로 아래 대체 방법보다 정확하다. 기준일이 3영업일 안이면 이 값을 쓰고, 여기 없는 항목(AAII·풋콜 등)만 웹으로 더한다.
2. Picker 값을 못 읽거나 오래됐으면 Bash에서 yfinance로 받아 본다(`pip install yfinance --break-system-packages`). 아래 스크립트가 분산일, FTD, 방어 섹터 순환, 주도주 50일선 이탈 비율, VIX를 계산한다.
3. 네트워크가 막히면 WebSearch/WebFetch로 찾는다. 지수 종가·거래량(일별), 섹터 ETF 수익률, VIX.
4. 스크립트로 못 구하는 것은 항상 웹 검색으로 찾는다.
   - 시장 폭: S&P 500 종목 중 50일선·200일선 위 비율(barchart $S5FI·$S5TH, $MMFI 등), 신고가−신저가, 등락주선
   - 심리: AAII 투자자 심리 조사(강세·약세 비율), CBOE 풋콜 비율, CNN 공포·탐욕 지수
   - 현재 주도주: IBD 50, 최근 신고가 상위 종목, 상대강도 상위 종목. 못 찾으면 대형 기술주 10개로 대신하고 그 사실을 밝힌다.
5. 데이터마다 기준일을 적는다. 3영업일보다 오래된 값은 "오래된 데이터"로 표시한다.

```python
import yfinance as yf, sys

def load(t, period="1y"):
    return yf.Ticker(t).history(period=period)

def distribution_days(d, window=25):
    """오닐 분산일: 지수 -0.2% 이상 하락 + 전일보다 거래량 증가.
    25거래일이 지나거나, 그날 종가보다 지수가 5% 넘게 오르면 소멸."""
    c, v = d["Close"], d["Volume"]
    chg = c.pct_change()
    out = []
    for dt in d.index[-window:]:
        i = d.index.get_loc(dt)
        if chg.iloc[i] <= -0.002 and v.iloc[i] > v.iloc[i-1]:
            if c.iloc[i:].max() >= c.iloc[i] * 1.05:
                continue
            out.append((dt.date(), f"{chg.iloc[i]:.2%}"))
    return out

def ftd_scan(d, lookback=60, thresh=0.0125):
    """최근 60거래일 최저점에서 반등 시도를 세고 FTD(4일차 이후, +1.25% 이상, 거래량 증가)를 찾는다."""
    c, v, lo = d["Close"], d["Volume"], d["Low"]
    chg = c.pct_change()
    low_dt = d["Low"][-lookback:].idxmin()
    pos = d.index.get_loc(low_dt)
    peak = c.iloc[max(0, pos-120):pos+1].max()
    depth = lo.iloc[pos] / peak - 1
    res = {"저점일": low_dt.date(), "고점 대비 낙폭": f"{depth:.1%}"}
    if depth > -0.05:
        res["상태"] = "의미 있는 조정 없음(-5% 이내)"
        return res
    day1 = next((i for i in range(pos, len(d)) if chg.iloc[i] > 0), None)
    if day1 is None:
        res["상태"] = "반등 시도 없음"
        return res
    res["반등 1일차"] = d.index[day1].date()
    res["경과 거래일"] = len(d) - day1
    ftd = next((i for i in range(day1 + 3, len(d))
                if chg.iloc[i] >= thresh and v.iloc[i] > v.iloc[i-1]), None)
    if ftd is None:
        res["FTD"] = "아직 없음"
    else:
        res["FTD"] = d.index[ftd].date()
        res["FTD 상승률"] = f"{chg.iloc[ftd]:.2%}"
        res["FTD 회차"] = ftd - day1 + 1
        res["FTD 거래량/전일"] = f"{v.iloc[ftd]/v.iloc[ftd-1]:.2f}"
        after = lo.iloc[ftd+1:]
        res["FTD일 저가 유지"] = bool(after.empty or after.min() >= lo.iloc[ftd])
    return res

def ret(t, n=20):
    c = load(t, "3mo")["Close"]
    return c.iloc[-1] / c.iloc[-n-1] - 1

def rotation(n=20):
    dfn = sum(ret(t, n) for t in ["XLU", "XLP", "XLV"]) / 3
    off = sum(ret(t, n) for t in ["XLK", "XLY", "QQQ"]) / 3
    return dfn, off, dfn - off

def leaders_below_50(tickers):
    below = []
    for t in tickers:
        c = load(t, "6mo")["Close"]
        if c.iloc[-1] < c.rolling(50).mean().iloc[-1]:
            below.append(t)
    return below, len(below) / len(tickers)

leaders = sys.argv[1:] or ["NVDA","MSFT","AAPL","AMZN","META","GOOGL","AVGO","TSLA","NFLX","AMD"]
for name, t in [("S&P 500", "^GSPC"), ("나스닥", "^IXIC")]:
    d = load(t)
    c = d["Close"]
    print(f"\n[{name}] 종가 {c.iloc[-1]:.2f} ({d.index[-1].date()})")
    print(f"고점 대비 {c.iloc[-1]/c[-252:].max()-1:.1%} / 21EMA 위: {c.iloc[-1] > c.ewm(span=21).mean().iloc[-1]}"
          f" / 50MA 위: {c.iloc[-1] > c.rolling(50).mean().iloc[-1]} / 200MA 위: {c.iloc[-1] > c.rolling(200).mean().iloc[-1]}")
    dd = distribution_days(d)
    print(f"분산일(25일) {len(dd)}개: {dd}")
    print("FTD 점검:", ftd_scan(d))
dfn, off, diff = rotation()
print(f"\n방어 섹터 20일 {dfn:.1%} / 공격 섹터 {off:.1%} / 차이 {diff:+.1%}")
below, ratio = leaders_below_50(leaders)
print(f"주도주 50일선 아래 {ratio:.0%}: {below}")
vix = load("^VIX", "6mo")["Close"]
print(f"VIX {vix.iloc[-1]:.1f} (20일 전 {vix.iloc[-21]:.1f})")
```

스크립트의 판단(분산일·FTD)은 기계적이다. 지수 거래량이 휴일 전후로 왜곡되거나 데이터가 빠진 날이 있으면 직접 확인하고 보정한다.

## 2. 꼭지 점수 (0~100, 높을수록 위험)

다섯 항목을 각 0~20점으로 매긴다.

**① 분산일** (S&P 500·나스닥 중 많은 쪽, 최근 25거래일)
- 2개 이하 0 / 3개 6 / 4개 10 / 5개 15 / 6개 이상 20
- 지수가 고점 근처에서 거래량은 늘었는데 거의 못 오른 날(정체일, stalling day)은 분산일 0.5개로 센다.

**② 주도주 약화** (미너비니)
- 주도주 중 50일선 아래 비율: 20% 미만 0 / 20~40% 8 / 40~60% 14 / 60% 이상 20
- 가산 신호(합계 20 넘지 않게): 큰 거래량을 동반한 50일선 이탈, 돌파 실패가 잇따름, 소진형 급등(몇 주 사이 수직 상승, 갭 상승 뒤 반락), 신고가 종목 수 감소

**③ 시장 폭**
- 50일선 위 종목 비율 60% 이상이며 상승 중 0
- 지수는 고점 근처인데 50일선 위 비율이 하락(다이버전스) 10
- 50일선 위 비율 50% 미만 + 신고가−신저가 음수 또는 등락주선 하락 20

**④ 방어 섹터 순환** (방어 XLU·XLP·XLV − 공격 XLK·XLY·QQQ, 20일 수익률 차이)
- 0% 미만 0 / 0~2% 8 / 2~4% 14 / 4% 이상 20

**⑤ 지수 추세와 심리**
- 지수가 21일 EMA 아래 +5, 50일선 아래 +5
- VIX가 20 위로 오르며 상승 중 +5
- 과열 심리: AAII 강세 50% 이상, 풋콜 0.7 미만, 공포·탐욕 75 이상 중 하나라도 해당 +5

**위험 구간과 노출 비중**

| 점수 | 구간 | 주식 노출 제안 |
|---|---|---|
| 0~20 | 정상 | 80~100% |
| 21~40 | 주의 | 60~80%, 신규 매수 선별 |
| 41~60 | 경계 | 40~60%, 신규 매수 축소, 손절 촘촘히 |
| 61~80 | 위험 | 20~40%, 약한 종목 정리 |
| 81~100 | 심각 | 0~20%, 현금·방어 |

## 3. 바닥 점수 (0~100, 높을수록 바닥 확인에 가까움)

조정 국면일 때 쓴다. 오닐에 따르면 큰 상승장은 FTD 없이 시작하지 않지만, 실패하는 FTD도 잦다. 그래서 FTD 하나만으로 판단하지 않는다.

**① FTD 존재와 질** (0~30)
- 반등 시도 중, FTD 없음 0~5(반등 1일차 저가가 지켜지는 일수에 따라)
- FTD 발생 15. 가산: 4~7일차 발생 +5, 상승률 1.7% 이상 +5, 거래량 전일 대비 크게 증가(1.3배 이상) +5
- 반등 1일차 저가를 깨면 반등 시도는 무효, 처음부터 다시 센다. FTD 이후 FTD일 저가를 깨거나 분산일이 빠르게 쌓이면 FTD 실패로 보고 0점

**② 시장 폭 개선** (0~25)
- 50일선 위 종목 비율이 20% 아래에서 회복 중 +10
- 지수가 저점을 다시 시험하는데 신저가 종목 수는 줄어듦(긍정적 다이버전스) +8
- 폭발적 상승 확산(하루 상승 종목이 압도적인 날이 연이어 나옴, 브레드스 스러스트) +7

**③ 심리 극단** (0~20)
- VIX 30 이상 급등 뒤 하락 전환 +8
- 풋콜 1.0 이상, AAII 약세 50% 이상, 공포·탐욕 25 이하 중 해당 항목마다 +4

**④ 주도주 출현** (0~25)
- 조정 중에도 52주 고가 근처를 지킨 종목이 있음 +10
- FTD 전후로 그런 종목들이 피벗을 돌파함 +15

**해석과 노출 비중**

| 점수 | 판단 | 주식 노출 제안 |
|---|---|---|
| 0~25 | 바닥 미확인 | 0~20%, 관찰 목록만 정리 |
| 26~50 | 바닥 시도 중 | 20~40%, 가장 강한 1~2종목 시험 매수 |
| 51~75 | 바닥 확인 가능성 높음 | 40~70%, 성공하는 종목만 늘림 |
| 76~100 | 새 상승 확인 | 70~100% |

노출은 한꺼번에 늘리지 않는다. 시험 매수가 수익을 낼 때만 다음 단계로 올린다.

## 4. 판단 규칙

- 한 지표만으로 결론 내지 않는다. 최소 세 항목이 같은 방향일 때 "변곡 신호"라고 부른다.
- 꼭지 점수와 바닥 점수가 둘 다 중간이면 "방향 불명확, 노출 중립"으로 정리한다.
- 지난번 점검 결과가 대화에 있으면 점수 변화(예: 32 → 47)와 무엇이 바뀌었는지 적는다.
- 경고를 줄 때는 항상 대안을 같이 낸다. 예: "분산일 5개로 경계 → 신규 매수는 멈추고, 50일선 아래로 내려간 보유 종목부터 정리, 손절을 최근 저점 아래로 올림". "FTD 없음 → 언제, 어떤 조건이면 FTD로 인정되는지(예: 4일차 이후 나스닥 +1.25% 이상 + 거래량 증가)와 그때 먼저 볼 종목 후보"를 함께 적는다.
- 개별 종목 진입 판단은 minervini-sepa 스킬과 연결한다. 그 스킬의 '시장 환경' 단계에서 이 스킬의 구간과 노출 비중을 쓴다.
- 노출 제안은 두 값을 함께 적는다: 위 표 그대로의 값(Picker `exposure_range_raw`)과 Picker가 시뮬레이션으로 고른 정책을 입힌 값(`exposure_range`, 정책은 허브 `chart/db/sepa_policy.json` — 2026-11-26 현재 '최소 20% + 나머지 × 표 값', 매달 2일 다시 고름). 정책 숫자는 외워 쓰지 않고 그때 읽는다.

## 출력 형식

모바일에서 읽기 쉽게 짧게 쓴다.

```
시장 꼭지·바닥 점검 (데이터 기준일: YYYY-MM-DD)
국면: 상승 / 압력 / 조정 — S&P 500 고점 대비 -3.2%, 나스닥 -4.8%
결론: 꼭지 점수 46 (경계) → 주식 노출 40~60% 제안

꼭지 점수
① 분산일 15/20 — 나스닥 5개(날짜…)
② 주도주 약화 14/20 — 10개 중 5개 50일선 아래
③ 시장 폭 10/20 — 50일선 위 52%, 하락 다이버전스
④ 방어 순환 0/20 — 방어 -1.0% vs 공격 +0.5%
⑤ 추세·심리 7/20 — 21EMA 아래, VIX 19

바닥 점수 (압력·조정 국면일 때만)
FTD: 없음 / YYYY-MM-DD (n일차, +1.9%, 거래량 1.4배)

지금 할 일
- …(구체적 행동 2~3개)
다음 확인 신호
- 좋아지는 신호: …
- 나빠지는 신호: …
```

마지막에 한 줄로, 이 점검은 규칙 기반의 참고 자료이며 신호는 늦게 나올 수 있고 투자 결정과 책임은 본인에게 있다고 적는다.