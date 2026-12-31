당신은 주식 판정 코드의 화면 문구를 검증하는 검토자입니다. 파일이나 웹은 열지 말고 아래 내용만으로 판단하세요. 한국어로, 틀린 곳부터 구체적으로 답하세요. 결론은 맨 위에 '올려도 됨 / 고친 뒤 올림 / 올리면 안 됨' 가운데 하나로 쓰고 확신(0~100)을 붙이세요.

[판정 규칙] BUY=0.09, AVOID=0.065, RF=0.05. e는 그 주가에 샀을 때의 추정 연 기대수익이고 주가가 내려가면 커진다.
```python
def decide(o):
    bad = [c for c in o['checks'] if c['ok'] is False]; e = o['er']; ids = {c['id'] for c in bad}; hard = ids & {'growth', 'peak', 'margin', 'cash', 'oneoff'}; short = any(c['id'] == 'peak' and c['ok'] is None for c in o['checks'])
    if o['late'] or short: hard = hard | {'late' if o['late'] else 'short'}
    if e >= BUY and not hard and len(bad) <= 1 and o['er_lo'] >= RF: v, why = ('wait', 'moat') if o.get('moat') is False else ('buy', None)
    elif e >= AVOID: v, why = 'wait', ('quality' if hard or len(bad) > 1 else 'range' if e >= BUY else 'price')
    else: v, why = 'avoid', 'price'
    if e < RF and 'oneoff' not in ids and (hard & {'growth', 'margin'}): h = 'sell'
    elif e < RF: h = 'trim'
    else: h = 'hold'
```
화면의 말: entry wait=기다리세요, avoid=비쌉니다 / holder(이미 가진 사람) hold=그대로 두세요, trim=일부 줄이세요, sell=파세요.
buy_px, avoid_px, rf_px는 각각 e가 9%, 6.5%, 5%가 되는 주가다.
analyze(t, price)는 매출 기준이 바뀐 회사라면 옛 분기를 넣은 계산과 뺀 계산을 둘 다 하고, entry가 다르면 판정을 보류한다(entry 없음).

[12월 24일에 바뀐 규칙 v1.2] 클로드와 아스트라가 어닝콜을 따로 읽고 둘 다 '탄탄'(solid)이라고 해야 o['moat']가 True다. 읽지 않았거나 의견이 갈리면 False이고, 그러면 아무리 싸도 '기다리세요'(why=moat)다. 지금 사세요는 1곳(씨티그룹)이다. 그래서 그 밖의 회사에서 '주가가 N달러 아래로 내려오면'만으로 사세요가 된다고 적은 줄은 한 곳도 없고, 그런 줄은 모두 '…내려오고, 두 AI가 어닝콜을 읽고 모두 탄탄하다고 보면'으로 적는다(제목 후보에서도 뺀다).

[문제] '이렇게 되면' 화면은 답이 바뀌는 조건을 모아 가장 가까운 것을 제목으로 쓴다. 기존 목록에는 답이 나빠지는 조건과 '사세요'가 되는 조건만 있고, '비쌉니다 → 기다리세요'와 '일부 줄이세요·파세요 → 그대로 두세요'로 풀리는 주가가 없었다. 예: 어떤 회사는 주가가 4%만 내려도 기다리세요가 되는데 제목은 '5년 매출이 매년 2.4% 넘게 줄면 일부 줄이세요'였다.

[고침] decide와 analyze의 판정은 그대로 두고 설명 줄만 고쳤다. at(p)는 주가만 p로 바꿔 analyze를 처음부터 다시 돌린 결과다.
1) back: 나쁜 답이 풀리는 주가를 더한다.
2) held: '사세요'가 된다는 주가에서 판정이 보류되면 그 줄을 뺀다(EXE, BKR, DASH 세 곳).
```python
def held(w, at):
    """사세요가 된다는 주가에서 분석을 다시 돌리면 판정이 보류되는 줄(시가총액 확인에 걸리는 아주 낮은 주가). 화면에 적지 않는다."""
    x = w.get('x') or w.get('px'); return w['to'] == 'buy' and bool(x) and at(x * .99).get('entry') is None


def back(o, at):
    """나쁜 답이 풀리는 주가. 비쌉니다 → 기다리세요(entry), 일부 줄이세요·파세요 → 그대로 두세요(holder). conditions는 답이 나빠지는 쪽과 사세요만 적으므로 따로 낸다.
    at(p)는 그 주가로 분석을 처음부터 다시 돌린 결과(engine.analyze). 판정이 보류되는 구간이 있으면 그 아래, 답이 실제로 나오는 주가를 적는다."""
    out = []
    for k, now, px in (('entry', 'avoid', o.get('avoid_px')), ('holder', o.get('holder'), o.get('rf_px'))):
        if o.get(k) != now or now in (None, 'hold') or not px or px >= o['price']: continue
        ok = lambda p, k=k: at(p).get(k) in dict(entry=('wait', 'buy'), holder=('hold',))[k]; lo = next((px * m for m in (.999, .98, .95, .9, .8, .7) if ok(px * m)), None)
        if lo is None: continue
        if lo == px * .999 and at(px * 1.001).get(k) == now: lo = px
        else:
            hi = o['price']
            for _ in range(14): m = (lo + hi) / 2; lo, hi = (m, hi) if ok(m) else (lo, m)
        out.append(dict(k=k, ans=ANS[at(lo * .999).get(k)], x=round(lo, 2), er=round(at(lo)['er'], 4)))
    return out
```
3) 설명 줄에만 쓰는 재계산 함수 er의 이익률 하한. 예전 식은 낮은 추정의 이익률이 이미 음수인 회사에서 아무것도 바꾸지 않아도 이익률을 0.1%로 올려, 낮은 추정의 기대수익(er_lo)을 실제보다 높게 냈다. 그래서 DASH는 '11달러 아래면 사세요'라고 적었지만 analyze는 기다리세요였다.
```python
# 전: ms=[max(.001, x + dm) for x in w['ms']]
# 후: ms=[max(min(.001, x), x + dm) for x in w['ms']]
```
4) 조건 값과 지금 값이 반올림으로 같은 글자가 되면 소수 자리를 하나씩 늘려 적는다.

[제목을 고르는 법] 조건마다 '가까움'이 가장 작은 것을 고른다. 주가 조건은 |ln(그 주가/지금 주가)|/0.3, 5년 매출 전망 조건은 변화폭/(회사별 추정 범위의 절반), 이익률 전망도 같은 식, 확인 항목은 기준선까지의 차이를 항목마다 정한 폭으로 나눈 값이다. 두 가지가 함께 바뀌어야 하는 조건은 제목 후보에서 뺀다. 가진 사람의 답이 바뀌는 조건이 제목이면 옆에 '이미 갖고 있을 때'라고 적는다.

[시험 결과] 판정이 있는 회사와 자료가 있는 회사 498곳을 12월 23일 종가로 처음부터 다시 돌려 2,226번 견줬고 어긋난 것은 0이다. 줄마다 적힌 주가의 1% 안쪽과 바깥쪽에서 analyze를 돌려 바깥쪽에서만 그 답이 나오는지 봤고, back은 적힌 주가의 0.99배와 0.999배에서 답이 풀리고 1.001배에서 풀리지 않는지 봤다. back이 더한 주가는 118개다. 그중 4곳(DHR, EW, SNPS, JNJ)은 원래 선(avoid_px) 근처에서 판정이 보류되어, 원래 선보다 각각 5.2%, 5.5%, 9.7%, 0.7% 낮은 주가를 적었다. buy_px, avoid_px, rf_px의 기대수익은 판정이 있는 371곳 모두 9%, 6.5%, 5%와 0.05%포인트 안으로 맞는다.

[함께 넣는 글]
- '지금 답' 칸에 살 가격(buy_px), 비쌈(avoid_px), 일부 줄이기(rf_px)를 지금과의 차이와 함께 세 줄로 적는다.
- 조건 주가가 avoid_px, rf_px와 같을 때만 '506달러에 사면 기대수익 연 6.5%', '1,020달러에 사면 기대수익 연 5%'처럼 적는다.
- '두 AI가 어닝콜을 읽고 모두 탄탄하다고 보면 사세요'라는 조건 아래에는 이미 있는 '탄탄으로 바뀌려면' 문장을 그대로 붙인다.

- 넓은 화면에는 같은 세 가격을 가로 자로 그린다. 가격만으로 사세요가 되지 않는 회사는 살 가격 왼쪽도 초록이 아니라 기다리세요의 노랑으로 칠하고, '살 가격 281달러' 밑에 '어닝콜 확인도 필요'(확인 항목에 걸린 회사는 '다른 조건도 필요')라고 적는다. 초록으로 칠하는 것은 이미 사세요이거나 가격 하나로 사세요가 되는 줄이 엔진 목록에 있을 때뿐이다.

[물음]
1. 더한 주가와 문구가 판정 규칙의 답과 논리적으로 맞는가. 빠진 경우나 거꾸로 되는 경우가 있는가(e가 9%를 넘으면서 moat, quality, range로 기다리세요인 경우와 oneoff, late 포함).
2. back, held, 이익률 하한 고침에 버그가 있는가(보류 구간, 이분 탐색의 단조성, 반올림, dm이 음수일 때).
3. '가까움'을 비교해 제목을 고르는 방식이 매수·매도를 생각하는 사람을 오해하게 할 수 있는가. 있다면 가장 작은 고침은 무엇인가.
4. 이대로 올리면 안 되는 이유가 하나라도 있는가.
5. 새 규칙 v1.2에서 이 화면이 '가격만 맞으면 살 수 있다'로 읽힐 곳이 남아 있는가.
