"""무엇이 어떻게 되면 답이 바뀌나. 줄마다 그 값 하나만 바꿔 engine.decide를 다시 돌려, 답이 실제로 뒤집히는 자리를 찾는다.
to: 사자(buy)·조심하자(careful)·팔자(sell). 다른 것은 지금 그대로라고 본다. 한 가지로 안 되면 둘이 함께 바뀌는 자리를 both로 적는다."""
import copy, math
from engine import AVOID, BUY, RF, decide

ANS = dict(buy='사세요', wait='기다리세요', avoid='비쌉니다', hold='그대로 두세요', trim='일부 줄이세요', sell='파세요')
ENTRY, HOLD = ('buy', 'wait', 'avoid'), ('hold', 'trim', 'sell')
pc = lambda x, n=1: f'{x * 100:.{n}f}%'.replace('-', '−')
sg = lambda x, n=0: ('+' if x > 0 else '') + pc(x, n)
won = lambda x: f'{x:,.0f}달러' if x >= 100 else f'{x + 1e-9:.1f}달러'   # 30.25는 화면(app.js)처럼 30.3으로
CURED = dict(growth=('매출이 다시 늘고', '매출이 다시 늘면'), peak=('이익률이 평소 수준 가까이 내려오고', '이익률이 평소 수준 가까이 내려오면'), margin=('이익률이 더 떨어지지 않고', '이익률이 더 떨어지지 않으면'),
             cash=('이익이 현금으로 들어오고', '이익이 현금으로 들어오면'), fcf=('투자하고도 현금이 남고', '투자하고도 현금이 남으면'), oneoff=('일회성 손익이 빠지고', '일회성 손익이 빠지면'))
two = lambda f, a, b: next(((f(a, n), f(b, n)) for n in (1, 2, 3) if f(a, n) != f(b, n)), (f(a, 4), f(b, 4)))   # 반올림해서 같아 보이면 한 자리 더 적는다
wons = lambda a, b: (won(a), won(b)) if won(a) != won(b) else next(((f'{a:,.{n}f}달러', f'{b:,.{n}f}달러') for n in (1, 2, 3) if f'{a:.{n}f}' != f'{b:.{n}f}'), (f'{a:,.4f}달러', f'{b:,.4f}달러'))
gap = lambda x: sg(x, 0 if abs(x) >= .01 else 1 if abs(x) >= .0005 else 2)
pts = lambda x: f'{x * 100:+.{1 if abs(x) >= .0005 else 2}f}%p'.replace('-', '−')


def verdict(o, k=1., dg=0., dm=0., flip=()):
    """값을 바꾼 뒤의 (사는 답, 가진 사람 답)."""
    x = {a: o[a] for a in ('late', 'er', 'er_lo')} | dict(moat=o.get('moat')); x['er_keep'] = o.get('er_keep'); x['checks'] = [dict(c, ok=not c['ok'], sell=True) if c['id'] in flip else c for c in o['checks']]
    if k != 1 or dg or dm: x['er'], x['er_lo'] = o['_er'](k, dg, dm); x['er_keep'] = o['_keep'](k, dg, dm) if o.get('_keep') else None
    d = decide(x); return d['entry'], d['holder']


def edge(f, base, far, n=30):
    """base에서 far로 갈 때 f가 처음 참이 되는 자리. 끝까지 거짓이면 None"""
    if f(base) or not f(far): return None
    a, b = base, far
    for _ in range(n):
        m = (a + b) / 2; a, b = (a, m) if f(m) else (m, b)
    return b


def conditions(o):
    """해자를 아직 확인하지 못한 회사는 숫자만 맞아서는 사세요가 되지 않는다. 숫자의 선은 해자가 확인됐다고 치고 찾은 다음, 사자 줄마다 그 조건을 붙인다."""
    if o.get('moat') is not False: return numbers(o)
    st = o['read']['st']; tie = '두 AI가 어닝콜을 읽고 모두 탄탄하다고 보면'
    if o.get('why') == 'moat':
        free = o | dict(moat=None); free |= decide(free); L = [x for x in numbers(free) if x['to'] != 'careful' or x['ans'] != ANS['wait']]
        return [dict(to='buy', ans=ANS['buy'], id='moat', what=tie, now=st, line='둘 다 탄탄', gap='가격은 이미 맞음', near=1, when='report')] + L
    return [x if x['to'] != 'buy' else {k: v for k, v in x.items() if k != 'x'} | dict(what=x['what'].removesuffix('면') + '고, ' + tie, when='report', both=True, near=max(x['near'], .9)) | (dict(px=x['x']) if 'x' in x else {}) for x in numbers(o | dict(moat=None))]


def numbers(o):
    if 'er' not in o or '_er' not in o: return []
    e0, h0 = o['entry'], o['holder']; bank = o['kind'] == 'bank'; P = o['price']; out = []; ei, hi = ENTRY.index(e0), HOLD.index(h0)
    def add(to, ans, id, what, now, line, gap, near, when, **k): out.append(dict(to=to, ans=ANS[ans], id=id, what=what, now=now, line=line, gap=gap, near=round(abs(near), 3), when=when, **k))
    # 바뀌는 방향: 좋아지면 사자, 나빠지면 조심하자, 가진 사람 답이 나빠지면 팔자
    goals = ([('buy', 'buy', lambda v: v[0] == 'buy')] if e0 != 'buy' else []) + [('careful', x, lambda v, i=ENTRY.index(x): ENTRY.index(v[0]) >= i) for x in ENTRY[max(1, ei + 1):]] + [('sell', x, lambda v, i=HOLD.index(x): HOLD.index(v[1]) >= i) for x in HOLD[hi + 1:]]
    g0 = o['bg'] if bank else o['g5']; m0 = o['roe_used'] if bank else o['ms'][4]; mn = '자기자본이익률' if bank else '이익률'
    span = (.08 if bank else max(.05, (o['g5hi'] - o['g5lo']) / 2 + .03)); dspan = .10 if bank else max(.03, 3 * o['dmr'])
    g5 = lambda d: math.prod(1 + x[1] + d for x in o['gs']) ** .2 - 1
    for to, ans, ok in goals:
        up = to == 'buy'; hit = lambda **k: verdict(o, **k)[to == 'sell'] == ans   # 이 선을 넘자마자 더 센 답으로 건너뛰면 그 답의 줄에만 적는다
        z = edge(lambda u: ok(verdict(o, k=math.exp(u))), 0, math.log(.02) if up else math.log(12))
        if z is not None and hit(k=math.exp(z)) and (up or hit(k=math.exp(z) * 1.012)):   # 1% 안에 더 센 답이 나오면 그 답의 줄만 남긴다
            x = P * math.exp(z); a, b = wons(P, x); add(to, ans, 'price', f"주가가 {b} {'아래로 내려오면' if up else '위로 오르면'}", a, b, f'지금보다 {gap(x / P - 1)}', z / .3, 'price', x=round(x, 2))
        if not bank:
            z = edge(lambda d: ok(verdict(o, dg=d)), 0, span if up else -span)
            if z is not None and hit(dg=z): add(to, ans, 'g5', (f"앞으로 5년 매출이 매년 {two(pc, g5(0), g5(z))[1]} {'넘게 늘 것으로 보이면' if up else '미만으로 늘 것으로 보이면'}" if g5(z) >= 0 else f"앞으로 5년 매출이 매년 {pc(-g5(z))} {'보다 덜' if up else '넘게'} 줄 것으로 보이면"), *two(pc, g5(0), g5(z)), pts(g5(z) - g5(0)), z / (span / 2), 'report')
        z = edge(lambda d: ok(verdict(o, dm=d)), 0, dspan if up else -min(dspan, m0 * .95))
        if z is not None and hit(dm=z): add(to, ans, 'm5', f"{'값 계산에 쓰는' if bank else '5년 뒤'} {mn} 추정이 {two(pc, m0, m0 + z)[1]} {'위로 올라가면' if up else '아래로 내려가면'}", *two(pc, m0, m0 + z), pts(z), z / (dspan / 2), 'report')
        for c in o['checks']:
            if c['ok'] is None or c['ok'] == up or not hit(flip=(c['id'],)): continue
            add(to, ans, c['id'], *check(o, c), 'report')
    # 한 가지로는 사세요가 되지 않으면: 걸린 항목이 모두 풀리고 값도 내려와야 하는 자리
    if e0 != 'buy' and not any(x['to'] == 'buy' for x in out):
        bad = [c['id'] for c in o['checks'] if c['ok'] is False]; f = lambda u: verdict(o, k=math.exp(u), flip=bad)[0] == 'buy'; z = 0 if f(0) else edge(f, 0, math.log(.02)); un = o['late'] or any(c['id'] == 'peak' and c['ok'] is None for c in o['checks'])
        if un: add('buy', 'buy', 'data', '새 분기 실적이 나와 확인할 자료가 채워지면' if o['late'] else '이익률을 비교할 기록이 2년 넘게 쌓이면', '자료 부족', '자료 채움', '그때 다시 계산', 9, 'report')
        elif bad and z is not None:
            x = P * math.exp(z); add('buy', 'buy', 'both', (f'탈락한 확인 항목 {len(bad)}개가 모두 통과로 바뀌' + ('고' if z else '면') if len(bad) > 1 else CURED[bad[0]][0 if z else 1]) + (f', 주가도 {won(x)} 아래로 내려오면' if z else ''), f'탈락 {len(bad)}개, {won(P)}', f'탈락 0개, {won(x)}' if z else '탈락 0개', f'주가 {sg(x / P - 1)}' if z else '값은 이미 맞음', 3 + abs(z) / .3, 'report', both=True, **(dict(px=round(x, 2)) if z else {}))
    if h0 != 'sell' and not any(x['to'] == 'sell' and x['ans'] == ANS['sell'] for x in out):   # 파세요는 값과 실적이 함께 나빠야 나온다
        f = lambda u: verdict(o, k=math.exp(u), flip=() if any(c['id'] == 'growth' and c['ok'] is False for c in o['checks']) else ('growth',))[1] == 'sell'; z = edge(f, 0, math.log(12))
        if z is not None: x = P * math.exp(z); add('sell', 'sell', 'both', f'매출이 1년 전보다 3% 넘게 줄고, 그때 주가가 {won(x)} 위면', f"매출 {sg(o['y0'])}, {won(P)}", f'매출 −3%, {won(x)}', f'주가 {sg(x / P - 1)}', 3 + z / .3, 'report', both=True)
    order = dict(buy=0, careful=1, sell=2); out.sort(key=lambda x: (order[x['to']], x['near'])); seen = set(); L = []
    for x in out:   # 같은 까닭으로 더 센 답까지 가는 줄은 칸마다 하나만 남긴다(값은 둘 다 남긴다)
        k = (x['to'], x['id'])
        if k in seen and x['id'] != 'price': continue
        seen.add(k); L.append(x)
    return L


def held(w, at):
    """'사세요'가 된다는 주가에서 분석을 처음부터 다시 돌려 그 답이 나오지 않는 줄. 화면에 적지 않는다.
    주가 하나로 된다는 줄은 정말 사세요여야 한다. 어닝콜 확인이 함께 붙은 줄은 어닝콜만 남은 상태(why=moat)여야 하고, 확인 항목까지 풀려야 하는 줄은 판정이 보류되지만 않으면 된다."""
    x = w.get('x') or w.get('px')
    if w['to'] != 'buy' or not x: return False
    r = at(x * .99); return r.get('entry') is None if w['id'] == 'both' else not (r.get('entry') == 'buy' or w.get('both') and r.get('why') == 'moat')


def back(o, at):
    """나쁜 답이 풀리는 주가. 비쌉니다 → 기다리세요(entry), 일부 줄이세요·파세요 → 그대로 두세요(holder). conditions는 답이 나빠지는 쪽과 사세요만 적으므로 따로 낸다.
    at(p)는 그 주가로 분석을 처음부터 다시 돌린 결과(engine.analyze). 기준 주가 바로 아래에서 판정이 보류되면 내려가며 훑어 답이 처음 나오는 주가를 찾는다. 화면에 적을 센트 단위 주가에서 나온 답과 기대수익을 그대로 쓴다."""
    out = []; cent = lambda p: math.floor(p * 100 + 1e-6) / 100
    for k, now, px in (('entry', 'avoid', o.get('avoid_px')), ('holder', o.get('holder'), o.get('rf_px'))):
        if o.get(k) != now or now in (None, 'hold') or not px or px >= o['price']: continue
        good = dict(entry=('wait', 'buy'), holder=('hold',))[k]; ok = lambda p: at(p).get(k) in good; x = cent(px)
        if not ok(x):
            hi = px; lo = None
            for i in range(1, 141):   # 0.5%씩 절반까지
                p = px * .995 ** i
                if ok(p): lo = p; break
                hi = p
            if lo is None: continue
            for _ in range(20): m = (lo + hi) / 2; lo, hi = (m, hi) if ok(m) else (lo, m)
            x = cent(lo)
            if not ok(x): continue
        r = at(x); out.append(dict(k=k, ans=ANS[r[k]], x=x, er=round(r['er'], 4)))
    return out


def stamp(o, c):
    """확인 도장: 통과 pass, 주의 care(통과했지만 선에 바짝 붙었거나, 혼자서는 답을 바꾸지 않는 탈락), 탈락 fail, 자료 없음 na"""
    if c['ok'] is None: return 'na'
    if not c['ok']: return 'care' if c['id'] == 'fcf' else 'fail'
    return 'care' if c['id'] != 'fcf' and c.get('v') is not None and abs(check(o, c)[4]) < .1 else 'pass'


def check(o, c):
    """확인 항목이 뒤집히는 자리: (무엇이, 지금, 선, 남은 거리, 가까움)"""
    v, l, i, bad = c.get('v'), c.get('lim'), c['id'], c['ok'] is False; pp = lambda x: f'{x * 100:+.1f}%p'.replace('-', '−')
    if i == 'growth': return ('분기 매출이 1년 전 같은 분기의 97%를 다시 넘으면' if bad else '분기 매출이 1년 전 같은 분기보다 3% 넘게 줄면'), sg(v, 1 if abs(v - l) < .01 else 0), '−3%', pp(l - v), (v - l) / .10
    if i == 'margin' and o['kind'] == 'bank': return (f"지난 4분기 자기자본이익률이 {pc(l)} {'위로 돌아오면' if bad else '아래로 떨어지면'}"), *two(pc, v, l), pp(l - v), (v - l) / .03
    if i == 'margin': return (f"지난 4분기 이익률이 1년 전보다 {abs(l) * 100:.1f}%p 넘게 {'떨어진 상태에서 벗어나면' if bad else '떨어지면'}"), pp(v), pp(l), pp(l - v), (v - l) / abs(l)
    if i == 'peak': return (f"지난 4분기 이익률이 {pc(l)} {'아래로 내려와 평소에 가까워지면' if bad else '위로 치솟으면(평소보다 지나치게 높음)'}"), *two(pc, v, l), pp(l - v), (v - l) / .05
    if i == 'cash': return (f"지난 4분기 순이익 1달러당 영업현금이 0.70달러 {'위로 돌아오면' if bad else '아래로 떨어지면'}"), f'{v:.{3 if abs(v - l) < .01 else 2}f}달러', '0.70달러', f'{l - v:+.{3 if abs(v - l) < .01 else 2}f}달러'.replace('-', '−'), (v - l) / .3
    if i == 'fcf': return ('지난 4분기 잉여현금이 다시 남으면' if bad else '지난 4분기 잉여현금이 마이너스가 되면'), f'{v / 1e8:,.0f}억 달러'.replace('-', '−'), '0', '흑자와 적자의 경계', v / o['rev'] / .1
    return '일회성 손익이 지난 4분기에서 빠지면', '섞여 있음', '없음', '보통 1년이면 빠짐', 2
