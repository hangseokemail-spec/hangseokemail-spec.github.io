"""앞으로 무엇이 일어나면 답이 바뀌나: 앱들이 낸 숫자 조건을 규칙에 다시 넣어 보고, 정말 달라지는 것만 가까운 순서로 세운다.

앱의 말을 그대로 옮기지 않는 까닭: 한 앱의 판정이 바뀌어도 종합한 답은 그대로일 수 있다.
그래서 조건이 일어났다고 치고 policy.decide를 다시 불러, 바뀐 뒤의 답을 적는다. 모델은 부르지 않는다.
"""
import json
import math
import os
import re
import statistics

import contract
import policy

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))

SPAN = 20              # 거래일. 한 달
# 2012~2018년 미국 큰 회사 159곳: [z, 한 달 안에 닿은 비율]. reach_test.py가 만들고 2019~2026년으로 확인했다
TABLE = {'up': [[0.023, 0.861], [0.042, 0.861], [0.079, 0.825], [0.14, 0.792], [0.245, 0.73], [0.371, 0.639], [0.52, 0.534], [0.701, 0.428], [0.895, 0.34], [1.119, 0.233], [1.371, 0.148], [1.64, 0.095], [2.001, 0.048], [2.435, 0.02], [3.075, 0.008], [4.124, 0.002], [6.301, 0.0]],
         'down': [[0.023, 0.812], [0.042, 0.798], [0.079, 0.762], [0.14, 0.704], [0.244, 0.618], [0.371, 0.52], [0.521, 0.44], [0.697, 0.336], [0.896, 0.26], [1.109, 0.196], [1.371, 0.131], [1.645, 0.095], [1.978, 0.067], [2.441, 0.032], [3.066, 0.014], [4.187, 0.004], [7.284, 0.0]]}


def shake(closes):
    """하루 출렁임: 종가 로그 수익의 표준편차"""
    return statistics.pstdev([math.log(b / a) for a, b in zip(closes, closes[1:])])


def reach(gap, vol, table=None):
    """지금 값에서 gap(+.05면 5% 위)만큼 떨어진 값에 한 달 안에 종가로 한 번이라도 닿은 과거 비율. 셈이 아니라 표에서 읽는다"""
    if gap <= -1 or vol <= 0:
        return 0.0
    z, pts = abs(math.log1p(gap)) / vol / SPAN ** .5, (table or TABLE)['up' if gap > 0 else 'down']
    if z <= pts[0][0]:
        return pts[0][1]
    for (a, p), (b, q) in zip(pts, pts[1:]):
        if z <= b:
            return p + (q - p) * (z - a) / (b - a)
    return pts[-1][1]


def closes(ticker):
    """타점 앱이 날마다 펴내는 일봉의 최근 61거래일 종가. 없거나 일봉이 아니면 None(펀더멘털 앱의 시세 파일에는 월별인 회사가 있어 쓰지 않는다)"""
    try:
        with open(os.path.join(HUB, 'ta', 'data', 't', ticker + '.json'), encoding='utf-8') as f:
            x = json.load(f)['chart']
        days = [contract.parse_date(d) for d in x['t'][-61:]]
        return x['c'][-61:] if len(days) == 61 and (days[-1] - days[0]).days < 110 else None
    except (OSError, ValueError, KeyError):
        return None


def index_price():
    """매크로 앱이 펴낸 S&P 500 종가. 없으면 None"""
    try:
        with open(os.path.join(HUB, 'regime', 'verdict.json'), encoding='utf-8') as f:
            return json.load(f)['price']['close']
    except (OSError, ValueError, KeyError, TypeError):
        return None


ENTRY = {'buy': '사세요', 'wait': '기다리세요', 'avoid': '사지 마세요', 'unknown': '답을 미룸'}
HOLDER = {'hold': '계속 가져가세요', 'trim': '일부만 파세요', 'sell': '파세요', 'unknown': '답을 미룸'}
NEAR = (-.8, 1)                                            # 지금 값의 두 배가 넘거나 5분의 1이 안 되는 값은 방아쇠로 말하지 않는다
CHANGE = {'entry_buy': {'entry': 'buy', 'holder': 'hold'}, 'entry_avoid': {'entry': 'avoid'}, 'holder_trim': {'holder': 'trim'}, 'holder_sell': {'entry': 'avoid', 'holder': 'sell'}}

# 펀더멘털 앱이 "이렇게 되면"(detail.when)에 적는 바뀐 뒤의 답 → 우리 판정의 이름
WHEN = {'entry': {'사세요': 'buy', '기다리세요': 'wait', '비쌉니다': 'avoid', '사지 마세요': 'avoid'}, 'holder': {'그대로 두세요': 'hold', '일부 줄이세요': 'trim', '파세요': 'sell'}}


def money(v, ticker):
    if ticker.endswith(('.KS', '.KQ')):
        return f'{v:,.0f}원'
    return f'${v:,.2f}' if v < 1000 else f'${v:,.0f}'


def last_price(signals):
    """{지표: 지금 값}"""
    t, f = signals.get('technical') or {}, signals.get('fundamental') or {}
    x = (t.get('detail') or {}).get('numbers', {}).get('close') or (f.get('detail') or {}).get('price')
    s = (t or f).get('subject', {}).get('ticker')
    return {'index:^GSPC': index_price(), **({f'price:{s}': x, f'index:{s}': x} if s and x else {})}


def supposed(signals, k, change, d, now, subject_type, stock_market):
    """k 앱의 판정이 change로 바뀌었다고 치고 다시 정한 답"""
    after = {**signals[k], 'verdict': {**signals[k]['verdict'], **change}}
    after.pop('scores', None)                              # 점수는 옛 판정의 것이라 함께 두면 어긋난다
    return policy.decide({**signals, k: after}, d['kind'], now, subject_type, stock_market)


def when(signals, d):
    """펀더멘털 앱의 "이렇게 되면" 가운데 이 질문(살 때 또는 팔 때)에 관한 줄 → [(줄, 바뀐 판정)]"""
    s = signals.get('fundamental')
    if 'fundamental' not in d['used'] or not s or d['engines']['fundamental']['state'] == 'missing':
        return []
    words = WHEN[d['kind']]
    # 사라면서 팔라는 판정은 계약에 어긋나 빠진 답이 되므로 두 쪽을 함께 바꾼다
    pair = {'buy': {'entry': 'buy', 'holder': 'hold'}, 'sell': {'entry': 'avoid', 'holder': 'sell'}}
    return [(x, pair.get(words[x['ans']], {d['kind']: words[x['ans']]})) for x in (s.get('detail') or {}).get('when') or [] if x.get('ans') in words]


def pricey(k, x, old, new):
    """값이 올랐는데 왜 덜 좋은 답이 되는지(또는 그 반대) 한 낱말로. 회사의 값을 재는 앱의 가격 선에만 붙인다"""
    order = ('buy', 'hold', 'wait', 'trim', 'avoid', 'sell')
    worse, up = order.index(new) > order.index(old), x['op'].startswith('>')
    return '' if k != 'fundamental' or not x['metric'].startswith('price:') or worse != up else '비싸져서 ' if up else '싸져서 '


def report(signals, d, now, subject_type='stock', stock_market=True, most=3):
    """다음 실적에서 무엇이 나오면 종합한 답이 바뀌나 → [{what, now, line, to, then}] 가까운 것부터. 정말 바뀌는 줄만 남긴다"""
    words, out = ENTRY if d['kind'] == 'entry' else HOLDER, []
    for x, change in when(signals, d) if d['answer'] != 'unknown' else []:
        if x['when'] != 'report':
            continue
        a = supposed(signals, 'fundamental', change, d, now, subject_type, stock_market)['answer']
        if a not in (d['answer'], 'unknown'):
            out.append((x['near'], {'what': x['what'], 'now': x['now'], 'line': x['line'], 'to': a, 'then': f'"{words[a]}"로 바뀝니다'}))
    return [o for _, o in sorted(out, key=lambda q: q[0])[:most]]


def ahead(signals, d, now, subject_type='stock', stock_market=True, prices=closes):
    """→ [{what, gap, p, by, then, new, id}] 가까운 것부터.
    what 무엇이 일어나면 / gap 지금 값에서의 거리 / p 한 달 안에 닿은 과거 비율(살 회사가 아니면 None) / by 날짜 / then 그러면 /
    k 무엇이 바뀌나: answer 답 | risk 차트가 꺾임 표시 | look 다시 봄 | date 날짜가 정해진 일"""
    if d['answer'] == 'unknown':
        return []
    kind, words, here, today = d['kind'], ENTRY if d['kind'] == 'entry' else HOLDER, last_price(signals), now.date()
    risky = lambda q: q['engines']['technical'].get('entry') == 'avoid'  # noqa: E731
    out = []
    for k in d['used']:
        s = signals.get(k)
        if not s or d['engines'][k]['state'] == 'missing':
            continue
        t = s['subject'].get('ticker', '')
        # 값이 올라 "사세요"가 "기다리세요"가 되는 선은 triggers에 없고 펀더멘털 앱의 "이렇게 되면"에만 있다
        px0 = here.get(f'price:{t}')
        lines = [{'metric': f'price:{t}', 'op': '>' if x['x'] > px0 else '<', 'value': x['x'], 'days': 1, 'effect': None, 'change': c}
                 for x, c in when(signals, d) if x['when'] == 'price' and x.get('x')] if k == 'fundamental' and px0 else []
        for x in s.get('triggers', []) + lines:
            if x.get('expires') and contract.parse_date(x['expires']) < today or not x['metric'].startswith(('price:', 'index:')):
                continue
            sym, sort, then = x['metric'].split(':', 1)[1], 'look', None
            change = x.get('change') or CHANGE.get(x['effect'])
            if change:
                q = supposed(signals, k, change, d, now, subject_type, stock_market)
                if q['answer'] == 'unknown':               # 다른 앱의 자료가 비어 바뀐 뒤의 답을 말할 수 없는 선은 싣지 않는다
                    continue
                if q['answer'] != d['answer']:
                    sort, then = 'answer', f'{pricey(k, x, d["answer"], q["answer"])}"{words[q["answer"]]}"로 바뀝니다'
                elif risky(q) != risky(d):
                    sort, then = 'risk', '답은 그대로지만, 주가 흐름은 하락세로 봅니다' if risky(q) else '답은 그대로지만, 주가 흐름이 나쁘다는 경고는 사라집니다'
                elif len(d['shut']) > 1 and k in d['shut']:
                    then = f'{policy.NAME[k]} 쪽은 좋아진 것으로 봅니다. {", ".join(policy.NAME[z] for z in d["shut"] if z != k)}도 함께 좋아져야 답이 바뀝니다'
            elif k in d['shut']:
                then = '기다릴 이유가 사라졌는지 다시 봅니다'
            elif k == 'technical' and risky(d):
                then = '주가 흐름이 나쁘다는 경고를 해제할지 다시 봅니다'
            elif k == 'macro' and 'fundamental' not in d['used']:
                then = '시장에 대한 판단이 바뀝니다'
            if not then:
                continue
            up = x['op'].startswith('>')
            px, name = here.get(x['metric']), f'S&P 500이 {x["value"]:,.0f}' if sym == '^GSPC' else money(x['value'], sym)
            gap = x['value'] / px - 1 if px else None
            if gap is not None and not NEAR[0] < gap < NEAR[1]:
                continue
            old = next((o for o in out if o['_'] == (k, up, then)), None)
            if old:                                        # 같은 결과를 내는 더 먼 값은 되풀이하지 않는다
                if x['value'] == old['value'] or (x['value'] < old['value']) != up:
                    continue
                out.remove(old)
            c = prices(sym) if gap is not None and sym == t and subject_type == 'stock' and not t.endswith(('.KS', '.KQ')) else None
            out.append({'what': f'{"이틀 연속 " if x["days"] == 2 else ""}{name} {"위" if up else "아래"}에서 마감하면', 'gap': gap and round(gap, 4),
                        'p': round(reach(gap, shake(c)), 3) if c else None, 'by': None, 'then': then, 'k': sort, 'value': x['value'], '_': (k, up, then)})
        for n in s.get('next_checks', []) if k == 'fundamental' else []:
            if contract.parse_date(n['date']) >= today:
                m = next((x for x in s.get('triggers', []) if x['metric'].endswith(':op_margin')), None)
                limit = f'. 최근 1년 이익률이 {m["value"]:g}%보다 낮으면 평가가 나빠질 수 있습니다' if m and m['op'] == '<' else ''
                out.append({'what': '다음 실적 발표' + ('(예상 날짜)' if re.search('어림|추정|예상', n['what']) else ''), 'gap': None, 'p': None, 'by': n['date'],
                            'then': '새 실적으로 적정 가격을 다시 계산합니다' + limit, 'k': 'date', '_': None})
    # 닿기 쉬운 것 먼저. 날짜가 정해진 일은 맨 뒤
    out.sort(key=lambda o: (o['by'] is not None, -(o['p'] if o['p'] is not None else 0), abs(o['gap'] or 9)))
    return [{a: b for a, b in o.items() if a not in ('_', 'value')} for o in out]


def say(o, day):
    """한 줄 글. day: 날짜를 읽기 쉽게 바꾸는 함수"""
    if o['by']:
        return f'{day(o["by"])} {o["what"]}: {o["then"]}.'
    far = [f'지금보다 {abs(o["gap"]) * 100:.1f}% {"높은" if o["gap"] > 0 else "낮은"} 가격'] if o['gap'] is not None else []
    if o['p'] is not None:
        # 앞날의 확률로 읽히지 않게, 과거에 닿은 횟수라고 적는다(12/24 석스님 "2% 그럴 가능성이라는 게 무슨 말이야")
        far.append('비슷하게 출렁이던 회사가 과거 한 달 안에 이만큼 움직인 일은 100번 중 ' + ('1번이 안 됨' if o['p'] < .01 else f'{o["p"] * 100:.0f}번'))
    return f'{o["what"]}{" (" + ", ".join(far) + ")" if far else ""}: {o["then"]}.'
