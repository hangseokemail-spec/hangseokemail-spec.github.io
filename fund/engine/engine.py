#!/usr/bin/env python3
"""펀더멘털 분석 엔진: 한 회사에 대해 추정·기대수익률·판정·근거를 만든다.
쓰는 재료: 분기 재무(SEC 공시), 어닝콜에서 회사가 한 말(원문 대조를 마친 카드), 주가(지금 값을 재는 데만).
쓰지 않는 것: 차트, 수급, 심리, 매크로, 증권사 의견, 언어모델의 짐작.
"""
import bisect, datetime as dt, hashlib, json, math, os, pickle, statistics as st, sys
import cover, eight, guide, model, pool, reguide
from model import clip, q
from panel import ttm, yago

BANK = {'JPM', 'BAC', 'WFC', 'C', 'GS', 'MS', 'SCHW', 'AXP', 'SOFI'}
REIT = {'AMT', 'PLD', 'DLR', 'EQIX', 'O'}
HOLD = {'BRK-B': '투자 평가이익에 따라 순이익 변동이 크고 사업도 여러 가지라 한 가지 방식으로 가치를 평가하지 않습니다', 'MSTR': '기업가치의 대부분이 보유한 비트코인이라 사업 실적으로는 가치를 평가할 수 없습니다'}
STEADY = {'LIN', 'KMI', 'WMB', 'OKE'}     # 요금·장기 계약 중심이라 원자재 값에 덜 흔들린다
# 사업을 떼어 낸 회사: 주가는 떼어 낸 만큼 고쳐져 있는데 옛 이익에는 그 사업이 들어 있어, 그 전 PER은 실제보다 낮게 보인다. 그 뒤만 비교한다
SPIN = {'GE': '2024-04', 'MMM': '2024-04', 'WDC': '2025-02', 'DHR': '2023-10', 'JNJ': '2023-08', 'RTX': '2020-04', 'T': '2022-04', 'IBM': '2021-11', 'CMCSA': '2026-01', 'DELL': '2021-11', 'MRK': '2021-06', 'PFE': '2020-11', 'HON': '2026-06', 'ABT': '2013-01'}
NAMES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'names.json')))   # 공동 명부에 한글 이름이 없는 회사
INSURE = '보험사는 보험금 준비금과 투자 손익에 따라 이익 변동이 커 아직 가치를 평가할 방법이 없습니다'
for _t, _x in pool.extra().items():   # 새로 넓힌 회사는 SEC 업종 번호로 나눈다(봉인 시험과 같은 규칙)
    _s = int(_x.get('sic') or 0)
    if _s in (6021, 6022, 6211) or _t == 'SYF': BANK.add(_t)
    elif _s == 6798 or _t == 'INVH': REIT.add(_t)
    elif 6300 <= _s < 6400 and _s != 6324: HOLD[_t] = INSURE
BUY, AVOID, RF = .09, .065, .05     # 살 값: 연 9% / 비싼 값: 연 6.5% 아래 / 장기 국채 이자에 가까운 연 5%
RULES = 'v1.3'
JUMP = .15     # 원자료와 맞춰 보지 못한 새 분기: 성장률이 앞 분기와 이만큼 벌어지면 미룬다
D = dt.date.fromisoformat
CACHE = os.environ.get('FUND_CACHE', os.path.expanduser('~/.cache/fund'))
pc = lambda x, n=0: f'{x * 100:.{n}f}%'
won = lambda x: f'{x / 1e12:.2f}조 달러' if abs(x) >= 1e12 else f'{x / 1e8:,.0f}억 달러'
def josa(w, a, b):
    c = w[-1]
    if '가' <= c <= '힣': return w + (a if (ord(c) - 44032) % 28 else b)
    return w + (a if c in '013678lmnrLMNR' else b)


def library():
    """닮은 사례 자료. 재무 파일이나 바로잡은 칸(fix.json)이 바뀌면 다시 만든다. 바로잡은 칸을 빼면 컴퓨터마다 옛 사례로 다른 답을 낸다."""
    src = pool.HUB + '/stock/data/fund/US_STOCK.json'; key = f'{model.VERSION}-' + hashlib.md5(open(src, 'rb').read() + json.dumps([pool.FIX, pool.CASH, pool.IMPAIR], sort_keys=True).encode()).hexdigest(); p = CACHE + '/library.pkl'
    try:
        with open(p, 'rb') as f: k, L = pickle.load(f)
        if k == key: return L
    except Exception: pass
    L = model.library({t: pool.rows(t, fix=False) for t in pool.fund()['t'] if t not in BANK | REIT | set(HOLD)})
    os.makedirs(CACHE, exist_ok=True)
    with open(p + '.tmp', 'wb') as f: pickle.dump((key, L), f)
    os.replace(p + '.tmp', p)
    return L


def shares(t, R, i=-1):
    """지금 시가총액에 쓸 주식 수. 기본은 희석 주식 수(순이익÷희석 EPS), 은행은 우선주 배당 때문에 틀어져서 발행 주식 수."""
    s = R[i]['sh']; p = pool.px(t); y = [x for x in (p['sh'] if p else []) if x[0] <= R[i]['end']]
    k = pool._late_split(t, p)
    if t == 'BRK-B': return y[-1][1] * 1500 if y else None
    if y and (dt.date.fromisoformat(R[i]['end']) - D(y[-1][0])).days < 120 and (not s or t in BANK or s < y[-1][1] * k * .92): return y[-1][1] * k
    e = R[i].get('eps'); new = y and (D(R[i]['end']) - D(y[-1][0])).days < 400
    if new and s and e and abs(e) < .25:   # 분기 주당순이익이 아주 작으면(예: 0.12달러) 반올림과 우선주 배당 때문에 되돌린 주식 수가 크게 틀린다. 앞 분기들의 희석 비율을 발행 주식 수에 곱한다
        q = [r['sh'] / max((x for x in p['sh'] if x[0] <= r['end']), key=lambda x: x[0])[1] / k for r in R[max(0, (i % len(R)) - 6):i % len(R)] if r.get('sh') and r.get('eps') and abs(r['eps']) >= .25 and any(0 <= (D(r['end']) - D(x[0])).days < 120 for x in p['sh'])]
        if len(q) >= 2 and .9 < st.median(q) < 1.2: s = y[-1][1] * k * st.median(q)
    if new and s: s = min(s, y[-1][1] * k * 1.06)   # 발행 주식 수가 몇 해 전 것뿐이면 견주지 않는다
    return s

def shares_now(t, R, asof=None):
    """지금 값에 쓸 주식 수: 표지의 실제 발행 주식 수(시가총액)와 희석분을 더한 주식 수(한 주의 가치). 2026-12-24 아스트라와 협의.
    과거 PER 등은 shares()가 돌려주는 그 분기의 희석 평균을 그대로 쓴다. 표지 값이 없거나 재생하는 날보다 뒤의 것이면 앞의 길로 돌아간다."""
    s = shares(t, R); p = pool.px(t); c = cover.data().get(t); f = R[-1]['filed']; old = dict(sh=s, out=None, why='', guess=t != 'BRK-B' and not asof)
    if not c or not c.get('out') or t == 'BRK-B' or not s or (asof and c['filed'] > asof) or pool._gap(f, c['filed']) > 140 or not -100 <= pool._gap(c.get('end') or c['d'], R[-1]['end']) + (0 if c.get('end') else 45) < 130: return old
    k = pool._late_split(t, p); e = pool.close(t, R[-1]['end']); a, r, why = cover.choose(t, c, p['sh'] if p else [], k, R[-1].get('bb') if pool._gap(f, c['filed']) <= 45 else None, e and e[1])   # 실적 자료가 한 분기 늦은 회사는 새 주식 수를 쓰되, 산 돈의 분기가 달라 매입으로는 설명하지 않는다
    if not why and not .8 < a * r / s < 1.25: why = '공시 첫 장의 주식 수가 이익으로 되돌린 주식 수와 크게 다릅니다'
    return dict(sh=s if why else a * r, out=None if why else a, why=why, guess=False)


def history(t, R, asof):
    """달마다 그날 알 수 있던 최근 4분기 실적으로 잰 PER·PBR·PSR."""
    p = pool.px(t); o = []; last = None; n = bisect.bisect_right(p['d'], asof); sh = {}
    idx = [k for k in range(n) if k == n - 1 or p['d'][k][:7] != p['d'][k + 1][:7]]; j = -1; F = [r['filed'] for r in R]
    for k in idx:
        d = p['d'][k]
        if d[:7] < SPIN.get(t, '0'): continue
        while j + 1 < len(R) and F[j + 1] <= d: j += 1
        if j < 3 or ttm(R, j, 'rev') is None or (D(d) - D(R[j]['end'])).days > 200: continue
        s = sh.setdefault(j, shares(t, R, j))
        if not s: continue
        mc = p['c'][k] * s; ni, rv, eq = ttm(R, j, 'ni'), ttm(R, j, 'rev'), R[j]['eq']; last = dict(d=d, mc=mc, i=j)
        last['pe'] = mc / ni if ni and ni > 0 else None; last['pb'] = mc / eq if eq and eq > 0 else None; last['ps'] = mc / rv if rv and rv > 0 else None
        o.append(last)
    return o


def place(v, x):
    """x가 자기 과거에서 몇 번째 백분위인가."""
    v = [a for a in v if a is not None]
    return None if len(v) < 36 or x is None else sum(a < x for a in v) / len(v)


def own(H):
    o = {}
    for k in ('pe', 'pb', 'ps'):
        v = [h[k] for h in H[-121:] if h[k] is not None and (k != 'pe' or h[k] < 300)]; x = H[-1][k]
        if len(v) >= 36: o[k] = dict(now=x, lo=min(v), p20=q(v, .2), med=q(v, .5), p80=q(v, .8), hi=max(v), pct=place(v, x), n=len(v), since=next(h['d'] for h in H[-121:] if h[k] is not None))
        else: o[k] = dict(now=x, n=len(v))
    return o


def drop(R, i, f):
    """지난 4분기 이익률이 1년 전보다 얼마나 변했나. 일회성 손익을 뺀 값끼리(use), 넣은 값끼리(raw) 따로 견준다. (뺀 것, 넣은 것)"""
    q = lambda c, k: (lambda a, b: a / b if a is not None and b else None)(ttm(R, k, c), ttm(R, k, 'rev'))
    return [None if i < 7 or q(c, i) is None or q(c, i - 4) is None else q(c, i) - q(c, i - 4) for c in (f['use'], f['use'][:2])]


def quality(R, i, f, note=None):
    """판정에 쓰는 네 가지 확인. ok=True 통과, False 걸림, None 자료 없음. note: 공시로 확인한 결과(recheck.json)"""
    raw = f['use'][:2]; T = lambda c, k=i: ttm(R, k, c); ch = []; odd = raw in (R[i].get('odd') or {}); hist = f['mhist']; ni, cfo, cap = T('ni'), T('cfo'), T('capex'); fcf = cfo - abs(cap) if cfo is not None and cap is not None else None
    ye, mo = R[i]['end'].split('-')[:2]; q1 = f'최근 분기({ye}년 {int(mo)}월까지)'; q4 = '지난 4분기'
    mu, sd = f['mb'], st.pstdev(hist) if len(hist) >= 8 else 0
    a, b = T(f['use'], i - 4) if i >= 7 else None, T('rev', i - 4) if i >= 7 else None; dm = f['m'] - a / b if a is not None and b else None
    ch.append(dict(id='growth', name='매출이 줄고 있지 않은가', ok=f['y0'] > -.03, v=f['y0'], lim=-.03, text=f"{q1} 매출이 1년 전 같은 분기보다 {f['y0'] * 100:+.0f}%"))
    ch.append(dict(id='peak', name='이익률이 이 회사 평균보다 지나치게 높지 않은가', ok=None if len(hist) < 8 else not (f['m'] > mu + 1.5 * sd and f['m'] > mu * 1.35 or len(hist) < 14 and f['m'] > 2 * max(mu, .01)), v=f['m'], lim=max(mu + 1.5 * sd, mu * 1.35) if len(hist) >= 14 else min(max(mu + 1.5 * sd, mu * 1.35), 2 * max(mu, .01)), text=f"{q4} {pc(f['m'], 1)}, 최근 5년 평균 {pc(mu, 1)}"))
    lim = -max(.03, .2 * abs(f['m'])); W = [x for x in drop(R, i, f) if x is not None]; low = [x <= lim for x in W]; clear = bool(note) and note['r'] == 'clear'   # 하나라도 나쁘면 '사세요'에서 걸리고, 둘 다 나빠야 '파세요'의 근거가 된다
    if clear: dm = note['dm']
    say = f'{q4}를 1년 전 4분기와 비교하면 ' + (f'{min(W) * 100:+.1f}%p' if W and all(low) or not any(low) else f'일회성 손익을 빼고 {W[0] * 100:+.1f}%p, 넣고 {W[1] * 100:+.1f}%p. 재는 방법에 따라 달라 걸린 것으로 둡니다') if W else None
    ch.append(dict(id='margin', name='이익률이 크게 떨어지고 있지 않은가', ok=None if not W else True if clear else not any(low), sell=bool(W) and all(low) and not clear, low=any(low), v=None if not W else note['dm'] if clear else min(W), lim=lim, text=note['text'] if clear else say))
    imp = sum((r.get('imp') or {}).get(raw, 0) for r in R[i - 3:i + 1]); back = imp > .1 * max(T(f['use']) or 0, 1)   # 공시로 확인한 손실을 되돌린 몫이 지난 4분기 이익의 10%를 넘으면, 한 분기가 지났다고 풀지 않고 한 해 동안 건다
    if odd or f['norm'] or back: ch.append(dict(id='oneoff', name='이익이 평소 수준인가', ok=False, text=f'{q4}에 자산을 깎은 손실과 소송 같은 큰 비용 {won(imp)}를 빼고 계산했습니다' if back else '일회성으로 보이는 큰 손익이 섞여 있어 평소 이익률로 바꿔 계산했습니다'))
    ch.append(dict(id='cash', name='장부상 이익이 현금으로 들어오는가', ok=None if cfo is None or not ni or ni <= 0 else cfo > .7 * ni, v=cfo / ni if cfo is not None and ni else None, lim=.7, text=None if cfo is None or not ni or ni <= 0 else f'{q4} 순이익 1달러당 영업현금 {cfo / ni:.2f}달러'))
    ch.append(dict(id='fcf', name='투자하고도 현금이 남는가', ok=None if fcf is None else fcf > 0, v=fcf, lim=0, text=None if fcf is None else f'{q4} 잉여현금 {won(fcf)}'))
    return ch, dm, fcf


def mixed(R, i, t=None):
    """매출 기준이 섞여 성장률을 견줄 수 없으면 그 까닭. 최근 여덟 분기(올해 넷 + 작년 넷)가 모두 같은 기준이어야 한다."""
    W = R[max(0, i - 7):i + 1]; new = sum(not r.get('old') for r in W)
    if pool.REV_OK.get(t, R[i]['end']) < R[i]['end']: return '새 분기의 매출이 공시된 총매출과 같은지 원문과 맞춰 볼 때까지 판정을 보류합니다'   # 자료에 고객 계약 매출만 들어오는 회사
    if any(r.get('mix') for r in W): return '다시 공시한 연간 매출과 처음 공시한 분기 매출의 기준이 달라 분기 매출을 계산할 수 없습니다. 같은 기준의 숫자가 나올 때까지 판정을 보류합니다'
    if new < len(W): return f'사업 분리 등으로 매출 기준이 바뀌었는데, 새 기준으로 나온 분기가 최근 여덟 분기 가운데 {new}개뿐입니다. 여덟 분기가 모두 같은 기준이 될 때까지 판정을 보류합니다'
    a, b = yago(R, i, 'rev'), yago(R, i - 1, 'rev')
    if not R[i].get('seen') and a and b and R[i]['rev'] and R[i - 1]['rev'] and abs(R[i]['rev'] / a - R[i - 1]['rev'] / b) > JUMP: return '새 분기의 매출 성장률이 앞 분기와 크게 달라, 매출 기준이 바뀐 것인지 원자료와 대조할 때까지 판정을 보류합니다'


def series(R, f):
    return [dict(end=r['end'], filed=r['filed'], rev=r['rev'], oi=r['oi'], ni=r['ni'], y=(r['rev'] / yago(R, k, 'rev') - 1) if r['rev'] and yago(R, k, 'rev') and not (k >= 4 and bool(R[k - 4].get('old')) != bool(r.get('old'))) else None,
                 m=(r[f['use']] / r['rev']) if r['rev'] and r[f['use']] is not None else None, gm=r['gp'] / r['rev'] if r['rev'] and r['gp'] is not None else None,
                 ttm=ttm(R, k, 'rev'), ttmm=(ttm(R, k, f['use']) / ttm(R, k, 'rev')) if ttm(R, k, f['use']) is not None and ttm(R, k, 'rev') else None) for k, r in enumerate(R)]


STOPPED = {t: x for t, x in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hold.json'))).items() if t != '_'}   # 원문으로 확인한 자료 문제로 답을 멈춘 회사
ACQ = {t: x for t, x in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'acquired.json'))).items() if t != '_'}   # 최근에 다른 회사를 인수한 회사
LISTED = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'listed.json')))   # 상장한 지 얼마 안 된 회사. 화면은 listed.py
MOAT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'moat.json')))['t']
RECHECK = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'recheck.json')))   # 나빠졌다는 숫자를 공시로 확인한 결과
AFTER = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'after.json')))


def said(t, cs):
    """가장 최근 어닝콜에서 회사가 한 말. 인용은 원문 대조를 마친 것만 들어 있다."""
    if not cs: return None
    c = cs[-1]; F = {f['id']: f for f in c['facts']}
    g = lambda i: (F[i]['quote'], F[i].get('loc')) if i in F else (None, None)
    o = dict(date=c['call_date'], fq=c['fiscal_q'], guide=[dict(item=x.get('item'), value=x.get('value'), prev=x.get('vs_prev'), quote=g(x.get('fact'))[0]) for x in c.get('guide') or []],
                changed=[dict(kind=x['kind'], text=x['text'], quote=g(x.get('fact'))[0]) for x in c.get('changed') or []],
                facts=[dict(kind=f['kind'], text=f['ko'], quote=f['quote'], metric=f.get('metric')) for f in c['facts']], done=c.get('said_vs_done') or [], n=len(cs))
    for x in AFTER.get(t, []):  # 어닝콜 뒤 공시로 뒤집힌 말은 지금 사실로 바꾸고, 원래 말은 was에 남긴다
        if x['call'] != o['date']: continue
        for c in o['changed']:
            if x['match'] in c['text']: c['was'], c['text'], c['after'] = c['text'], x['text'], x['date']
        for f in o['facts']:
            if x['match'] in f['text']: f['was'], f['text'], f['after'] = f['text'], f"{f['text']} {x['note']}", x['date']
    return o


def analyze(t, asof=None, price=None, lib=None):
    """한 회사의 답. 매출 기준이 바뀐 적이 있으면 옛 기준 분기를 빼고도 계산해, 두 답이 같을 때만 판정한다."""
    t = t.upper().replace('.', '-'); lib = lib or library(); o = _analyze(t, asof, price, lib)
    if 'entry' in o and o['kind'] == 'normal' and o.get('oldq'):
        c = _analyze(t, asof, price, lib, True)
        if c.get('entry') != o['entry']:
            o = _analyze(t, asof, price, lib, stop=True)
            return o | dict(kind='hold', status='partial', reason='사업 분리 등으로 매출 기준이 바뀌었습니다. 이전 기준의 이익률을 포함하느냐 제외하느냐에 따라 판정이 달라져 판정을 보류합니다')
    hold = lambda why: _analyze(t, asof, price, lib, stop=True) | dict(kind='hold', status='partial', reason=why, sh_hold=1)
    if not asof and t in STOPPED and o.get('entry'): return hold(STOPPED[t])
    a = None if asof else ACQ.get(t)
    if a and o.get('entry') and o['kind'] == 'normal' and (D(o['end']) - D(a['date'])).days < 640:   # 산 매출은 한 해 뒤 분기 비교에서, 두 해 뒤 네 분기 비교에서 빠진다
        if a.get('organic') is not None and a['end'] == o['end']:
            o = _analyze(t, asof, price, lib, org=a['organic'], miss=a['miss'])
            if o.get('entry'): o['acq'] = a; next(c for c in o['checks'] if c['id'] == 'growth')['text'] += f". {a['what']} 인수로 붙은 매출을 빼면 {a['organic'] * 100:+.0f}%이고, 앞으로의 성장은 이 숫자로 계산했습니다"
        else:
            c = _analyze(t, asof, price, lib, org=0)
            if c.get('entry') != o['entry'] or (c['er'] >= BUY) != (o['er'] >= BUY): return hold(f"{a['what']} 인수로 붙은 매출이 성장률에 섞여 있고, 이것을 빼면 판정이 달라질 수 있습니다. 인수를 뺀 성장률을 확인할 때까지 판정을 보류합니다")
    if not asof and (o.get('entry') == 'buy' or o.get('why') == 'moat') and o['kind'] == 'normal' and any(o['use'] in r.get('guess', ()) for r in pool.rows(t)[-20:]):   # 살 후보의 이익이 어림에 기대고 있으면, 어림을 끄고도 같은 답일 때만 낸다
        pool.GUESS = False
        try: c = _analyze(t, asof, price, lib)
        finally: pool.GUESS = True
        if c.get('entry') != o['entry'] or c.get('why') != o.get('why'): return hold('한 분기에 크게 튄 손익을 평소 이익률로 어림했는데, 어림하지 않으면 판정이 달라집니다. 공시에서 금액을 확인할 때까지 판정을 보류합니다')
    if o.get('sh_why') and o.get('entry'): return hold(o['sh_why'] + '. 확인할 때까지 판정을 보류합니다')
    if o.get('sh_guess') and o.get('entry'):   # 공시 첫 장을 아직 못 읽은 회사: 주식 수가 10% 틀려도 답이 같을 때만 낸다
        if any(_analyze(t, asof, price, lib, sh_x=x, **(dict(org=o['acq']['organic'], miss=o['acq']['miss']) if o.get('acq') else {})).get('entry') != o['entry'] for x in (.9, 1.1)): return hold('공시 첫 장의 주식 수를 아직 읽지 못했고, 주식 수가 10% 다르면 판정이 달라집니다. 읽을 때까지 판정을 보류합니다')
    return o


def _analyze(t, asof=None, price=None, lib=None, cut=False, stop=False, sh_x=1, org=None, miss=0):
    t = t.upper().replace('.', '-'); today = asof or dt.date.today().isoformat(); pr = pool.profile().get(t) or {}; name = NAMES['name'].get(t) or pr.get('name_ko') or pr.get('name') or t; what = pr.get('what_ko') or pr.get('industry_ko') or pr.get('industry')
    o = dict(t=t, name=name, name_en=pr.get('name'), what=NAMES['what'].get(what, what), desc=pr.get('desc_ko'), sector=pr.get('sector'), asof=today, rules=RULES, model=model.VERSION)
    if asof and t in pool.extra(): return o | dict(status='unsupported', reason='이 회사는 지금 시점의 판정만 합니다. 지난 날짜의 자료는 따로 남기지 않았습니다')
    if pr.get('etf'): return o | dict(status='unsupported', reason='ETF는 회사가 아니라서 실적으로 가치를 평가하지 않습니다')
    R = pool.rows(t, asof); P = pool.px(t)
    if cut: R = [r for r in R if not r.get('old')]
    new = LISTED.get(t)
    if new and not asof: return o | dict(name=new['name'], status='unsupported', reason=f"상장한 지 얼마 안 돼 분기 실적이 {len(new['q'])}개뿐이라 살 가격을 계산할 수 없습니다" + ('' if new['sp500'] else '. S&P 500 회사도 아니어서 추천과 순위에 넣지 않습니다'))
    if not R or not P: return o | dict(status='unsupported', reason='공식 분기 재무 자료를 확보하지 못한 종목입니다')
    c = pool.close(t, today)
    if not c or len(R) < 9: return o | dict(status='unsupported', reason='분기 실적 기록이 2년보다 짧아 추정할 수 없습니다')
    i = len(R) - 1; r = R[i]; f = model.feat(R, i); H = history(t, R, today)
    if not f or not H: return o | dict(status='unsupported', reason='최근 매출이나 주식 수 자료가 비어 있습니다')
    if (D(today) - D(r['end'])).days > 200 or H[-1]['i'] != i: return o | dict(status='unsupported', reason=f"가장 최근 재무 자료가 {r['end']} 분기 것이라 오래됐습니다")
    S = shares_now(t, R, asof); sh = S['sh'] and S['sh'] * sh_x; px_ = price or c[1]; mc = px_ * sh; cs = pool.cards(t, asof); cs = cs if asof else reguide.patch(t, cs); G = guide.summary(R, cs, today); ne = pool.next_earn(t, today)
    note = RECHECK.get(t) if not asof else None; note = note if note and note['end'] == r['end'] else None; ch, dm, fcf = quality(R, i, f, note); late = (D(today) - D(r['end'])).days > 135
    o |= dict(newfrom=next((x['end'] for x in R if not x.get('old')), None), oldq=sum(bool(x.get('old')) for x in R[max(0, i - 22):]), status='ok', price=px_, price_d=c[0], sh=sh, out=S['out'], sh_why=S['why'], sh_guess=S['guess'], mc=mc, end=r['end'], filed=r['filed'], late=late, next=ne, newq=None if asof else eight.fresh(t, r['end'], today, [x['end'] for x in R[-5:-1]]), use=f['use'], rev=f['rev'], y0=f['y0'], g_ttm=f['g'], m=f['m'], mb=f['mb'], dm=dm, fcf=fcf,
              ni=ttm(R, i, 'ni'), checks=ch, note=note, own=own(H), _H=H, hist=[[h['d'][:7], *(round(h[k], 2) if h[k] else None for k in ('pe', 'pb', 'ps'))] for h in H[-121:]], q=series(R, f)[-44:], said=said(t, cs),
              track=[dict(end=x['end'], gap=x['gap'], guide=x['guide'], actual=x['actual'], said=x['said']) for x in (G or {}).get('track', [])], kind='normal')
    q1, yb = R[i - 1]['rev'], yago(R, i, 'rev')
    if q1 and yb and r['rev'] < .72 * q1 and r['rev'] < .72 * yb: return o | dict(kind='split', status='partial', reason='최근 분기 매출이 갑자기 3분의 1 가까이 줄었습니다. 사업을 분리한 것으로 보여, 바뀐 사업 기준으로 네 분기가 쌓일 때까지 가치를 평가하지 않습니다')
    if t in REIT: return o | dict(kind='reit', status='partial', reason='리츠는 감가상각이 커서 순이익으로는 가치를 제대로 평가할 수 없습니다')
    x = mixed(R, i, t)
    if x and t not in BANK: return o | dict(kind='hold', status='partial', reason=x)
    if t in HOLD: return o | dict(kind='hold', status='partial', reason=HOLD[t])
    halt = None if asof else eight.stopped(t, [x['end'] for x in R[-12:]])   # 계산의 바탕이 무효가 된 일(파산 절차, 재무제표 철회)
    if halt and not eight.ON: halt = halt | dict(sure=False) if (D(today) - D(halt['d'])).days <= eight.SHOW else None
    if halt and halt['sure']: return o | dict(kind='hold', status='partial', halt=halt, reason=f"{int(halt['d'][5:7])}월 {int(halt['d'][8:])}일 {eight.STOP[halt['no']]}{'' if halt['no'] == '4.02' else ' 공시'}가 나와 지금까지의 숫자로 계산한 답을 멈췄습니다. 새 자료가 나오면 다시 계산합니다")
    if t in pool.extra() and pr.get('mcap') and pr.get('asof'):   # 새로 넓힌 회사: 다른 원천의 시가총액과 크게 어긋나면 주식 수를 믿지 않는다
        k = (pool.px(t) or {}).get('ref'); k = k if k and 0 <= pool._gap(k[0], pr['asof']) <= 4 else pool.close(t, pr['asof'])   # 같은 날의 종가로 견준다(쉬는 날이면 바로 앞 거래일). 주식 분할을 짐작하는 pool._late_split에는 쓰지 않는다(킴벌리가 켄뷰를 인수하며 1.87배가 된 것을 분할로 읽는다)
        if k and not .75 < pr['mcap'] * 1e6 / (sh * k[1]) < 1.33: return o | dict(kind='hold', status='partial', reason='시가총액이 다른 자료와 크게 어긋납니다. 합병이나 여러 종류의 주식 때문에 주식 수가 맞지 않는 것으로 보여 판정을 보류합니다')
    if t in pool.extra() and o['ni'] and 0 < mc < 3 * o['ni']: return o | dict(kind='hold', status='partial', reason='시가총액이 한 해 순이익의 세 배에도 못 미치는 것으로 나옵니다. 주식 수 자료가 맞지 않는 것으로 보여 판정을 보류합니다')
    if halt: o['halt'] = halt   # 원문만으로 가리지 못한 것은 답을 두고 확인하는 중이라고 적는다
    o |= moat(t, r['end'], cs, asof)
    if t in BANK: return bank(o, R, i, mc, sh)
    if stop: return o
    cni, conv = model.core(R, i, f)
    a, b = ttm(R, i, 'cfo'), ttm(R, i, 'capex')
    base = dict(f); src = None
    if G and G['y0'] is not None: base['y0'] = G['y0']; src = 'q'
    if org is not None: G = None; base['y0'] = base['g'] = org   # 인수로 붙은 매출을 뺀 성장률로 다시 계산. 회사 전망에도 산 매출이 들어 있어 쓰지 않는다
    gs, info = model.growth(lib or library(), base, today, t, dict(g=G['g'], scope='year') if G and G['g'] is not None else None); plain, _ = model.growth(lib or library(), f, today, t) if src or (G and G['g'] is not None) else (gs, None)
    if org is not None: gs = [[x + miss for x in gs[0]]] + gs[1:]; plain = gs   # 산 회사의 매출 가운데 아직 네 분기에 들어오지 않은 몫은 첫해에 한 번만 더한다
    cyc = (pr.get('sector') in ('에너지', '소재')) and t not in STEADY
    if cyc:  # 값을 스스로 정하지 못하는 업종: 최근 성장은 원자재 값이 만든 것이라 이어진다고 보지 않는다
        b = info['base']; gs = [[min(x[0], b - .06), min(x[1], b), max(b + .04, min(x[2], b + .10))] for x in gs]; plain = gs
    peak = any(c['id'] == 'peak' and c['ok'] is False for c in ch)  # 이익률 고점 의심이면 10년 중간값 쪽으로 두 배 빨리 되돌린다
    ms = model.margins(f, cyc=cyc or peak); o['cyc'] = cyc
    fr = []  # 남기는 비율은 한 해 투자에 휘둘리지 않게 최근 3년을 5:3:2로 섞는다
    for k, w in ((i, .5), (i - 4, .3), (i - 8, .2)):
        x, y, z = ttm(R, k, 'cfo'), ttm(R, k, 'capex'), model.feat(R, k)
        if x is not None and y is not None and z and z['m'] is not None:
            n = model.core(R, k, z)[0]
            if n > 0: fr.append((clip((x - abs(y)) / n, -.6, 1.0), w))
    pay0 = sum(a * w for a, w in fr) / sum(w for _, w in fr) if fr else .7
    o |= dict(core=cni, conv=conv, pay0=pay0, ginfo=dict(n=info['n'], base=info['base'], sample=info['sample']), gs=gs, plain=[x[1] for x in plain], ms=ms,
              gsrc=None if not G or (G['y0'] is None and G['g'] is None) else dict(call=G['call'], y0=G['y0'], g=G['g'], beat=G['beat'], item=(G.get('src') or G['gsrc'])['g'].get('item'), value=(G.get('src') or G['gsrc'])['g'].get('value'), item2=G['gsrc']['g'].get('item') if G.get('gsrc') else None, value2=G['gsrc']['g'].get('value') if G.get('gsrc') else None))
    g5 = math.prod(1 + x[1] for x in gs) ** .2 - 1; j = max(3, i - 20); y = (i - j) / 4; past = ttm(R, j, 'rev'); o['g5'] = g5; o['g5past'] = (f['rev'] / past) ** (1 / y) - 1 if past and past > 0 and y >= 3 and not R[j - 3].get('old') else None
    o['g5lo'] = math.prod(1 + x[0] for x in gs) ** .2 - 1; o['g5hi'] = math.prod(1 + x[2] for x in gs) ** .2 - 1
    if cni <= 0 or f['m'] <= .02 or min(ms) <= 0: return o | dict(kind='loss', status='partial', reason='지금은 흑자지만 적자였던 해가 많아, 평소 이익률로 계산하면 앞으로의 이익이 0 아래로 나옵니다. 이익으로는 가치를 평가할 수 없습니다' if cni > 0 and f['m'] > .02 else '아직 이익이 없거나 너무 적어서 이익으로 가치를 평가할 수 없습니다')
    # 자기 과거 중간 PER(일회성을 걷어 낸 이익 기준)
    cp = []
    for h in H[-121:]:
        ff = model.feat(R, h['i'])
        if ff and ff['m'] is not None:
            x = model.core(R, h['i'], ff)[0]
            if x > 0 and h['mc'] / x < 300: cp.append(h['mc'] / x)
    p = dict(rev=f['rev'], gs=[x[1] for x in gs], ms=ms, conv=conv, pay0=pay0, pe=q(cp, .5) if len(cp) >= 36 else None)
    sd = st.pstdev(f['mhist']) if len(f['mhist']) > 4 else .03; dmr = clip(.8 * sd, .06 * f['m'], .25 * f['m']); W = .55  # 다섯 해 내내 낮은 쪽만 나오는 일은 드물어 폭을 줄인다
    side = lambda s: dict(p, gs=[x[1] + s * W * (x[1 + s] - x[1]) * s for x in gs], ms=[m + s * dmr * min(1, (h + 1) / 3) for h, m in enumerate(ms)])
    pl, ph = side(-1), side(1); e = model.expected(p, mc); elo, ehi = model.expected(pl, mc), model.expected(ph, mc)
    fn = lambda k: (lambda v: model.expected(k, v)); at = lambda k, tgt: model.price_for(fn(k), tgt, mc) / sh
    _, path, tv = model.dcf(**{k: p[k] for k in ('rev', 'gs', 'ms', 'conv', 'pay0')})
    o |= dict(p=p, pl=pl, ph=ph, dmr=dmr, er=e, er_own=model.own_return(path, min(p['pe'], 40), mc) if p.get('pe') else None, er_lo=elo, er_hi=ehi, core_pe=mc / cni, core_pe_med=p['pe'], buy_px=at(p, BUY), avoid_px=at(p, AVOID), rf_px=at(p, RF), buy_lo=at(pl, BUY), buy_hi=at(ph, BUY),
              g_need=model.implied(p, mc, BUY), g_need65=model.implied(p, mc, AVOID), path=path, tv=tv)
    keep = lambda k=1, dg=0, dm=0: model.expected(dict(p, gs=[x + dg for x in p['gs']], ms=[max(.001, max(f['m'], *ms) + dm)] * len(ms)), mc * k); o['er_keep'] = keep()   # 이익률이 평균으로 돌아가지 않고 지금 수준(더 높은 추정이 있으면 그 값)에 머문다고 볼 때
    def er(k=1, dg=0, dm=0):
        s = lambda w: dict(w, gs=[x + dg for x in w['gs']], ms=[max(min(.001, x), x + dm) for x in w['ms']])
        return model.expected(s(p), mc * k), model.expected(s(pl), mc * k)
    return o | decide(o) | dict(_er=er, _keep=keep)


def moat(t, end, cs, asof):
    """두 AI가 어닝콜을 읽은 결과(석스님 결정 2026-12-24). 읽은 어닝콜 뒤에 끝난 분기가 공시되거나 새 어닝콜이 들어오면 다시 읽을 때까지 쓰지 않는다. 지난 날짜의 재생에는 없다(None)."""
    if asof: return dict(moat=None, read=None)
    r = MOAT.get(t); old = bool(r) and (end > r['call'] or any((D(c['call_date']) - D(r['call'])).days > 20 for c in cs)); a = 'old' if old else r['a'] if r else 'none'
    Q = ('버틸 돈', '고객이 남을 이유', '주주에게 남는 몫'); bad = [Q[i] for i, q in enumerate(r['q']) if q['a'] == 'check'] if r else []
    st = dict(none='아직 어닝콜을 읽지 않음', old='새 분기 어닝콜을 읽기 전', split='두 AI의 답이 갈림', solid='두 AI가 모두 탄탄하다고 봄').get(a) or ((bad[0] + ' 더 확인') if bad else '두 AI 모두 더 확인')
    say = dict(none='두 AI가 아직 어닝콜을 읽지 않았습니다.', old='새 분기 어닝콜을 다시 읽어야 합니다.', split='클로드와 아스트라의 답이 갈렸습니다.', solid='두 AI가 모두 탄탄하다고 봅니다.').get(a) or (f"두 AI 모두 {bad[0]}{'를' if bad[0].endswith('유') else '을'} 더 확인해야 한다고 봅니다." if bad else '두 AI 모두 더 확인해야 한다고 봅니다.')
    return dict(moat=a == 'solid', read=dict(a=a, st=st, say=say) | ({} if not r or old else {k: r.get(k) for k in ('call', 'who', 'line', 'q', 'against', 'signal', 'up', 'brief', 're', 'first', 'src')}))


def decide(o):
    """고정된 규칙. 같은 숫자면 언제나 같은 답."""
    bad = [c for c in o['checks'] if c['ok'] is False]; e = o['er']; ids = {c['id'] for c in bad}; hard = ids & {'growth', 'peak', 'margin', 'cash', 'oneoff'}; short = any(c['id'] == 'peak' and c['ok'] is None for c in o['checks'])
    if o['late'] or short: hard = hard | {'late' if o['late'] else 'short'}
    if e >= BUY and not hard and len(bad) <= 1 and o['er_lo'] >= RF: v, why = ('wait', 'moat') if o.get('moat') is False else ('buy', None)   # moat: 가격과 확인 항목은 맞지만 두 AI가 아직 탄탄하다고 보지 않음
    elif e >= AVOID: v, why = 'wait', ('quality' if hard or len(bad) > 1 else 'range' if e >= BUY else 'price')
    else: v, why = 'avoid', 'price'
    k = o.get('er_keep'); worse = 'growth' in ids or 'oneoff' not in ids and any(c['id'] == 'margin' and c.get('sell', True) for c in bad)
    if e < RF and (k is None or k < RF) and worse: h = 'sell'   # 지금 이익률이 10년 이어진다고 봐도 5%가 안 되고, 실적이 나빠진 것이 분명할 때만
    elif e < RF: h = 'trim'
    else: h = 'hold'
    return dict(entry=v, why=why, holder=h, bad=[c['id'] for c in bad] + [x for x in ('late', 'short') if x in hard], edge=min(abs(e - BUY), abs(e - AVOID)) < .005)


def bank(o, R, i, mc, sh):
    ro = [ttm(R, k, 'ni') / st.mean([R[m]['eq'] for m in range(k - 3, k + 1)]) for k in range(max(3, i - 27), i + 1) if ttm(R, k, 'ni') is not None and all(R[m]['eq'] for m in range(k - 3, k + 1))]
    if len(ro) < 8 or not R[i]['eq']: return o | dict(kind='bank', status='partial', reason='자기자본 자료 기간이 짧아 가치를 평가하지 않습니다')
    now, avg = ro[-1], st.mean(ro[-20:]); roe = .6 * now + .4 * avg; sd = clip(st.pstdev(ro[-20:]) * .8, .01, .03); g = clip(o['g_ttm'] * .3 + .035, .02, .07); eq = R[i]['eq']
    f = lambda x, m: model.bank_irr(eq, x, min(g, x * .8), m, (.11 + .5 * (avg - .11) if avg > .11 else min(.11, max(avg, now) + .01)) + .6 * (x - roe)); e = f(roe, mc); at = lambda x, tgt: model.price_for(lambda m: f(x, m), tgt, mc) / sh
    o |= dict(kind='bank', roe=now, roe_avg=avg, roe_used=roe, bg=g, eq=eq, roes=[[R[i - len(ro) + 1 + k]['end'], round(x, 4)] for k, x in enumerate(ro)], er=e, er_lo=f(roe - sd, mc), er_hi=f(roe + sd, mc), buy_px=at(roe, BUY), avoid_px=at(roe, AVOID), rf_px=at(roe, RF), buy_lo=at(roe - sd, BUY), buy_hi=at(roe + sd, BUY))
    o['checks'] = [c for c in o['checks'] if c['id'] == 'growth'] + [dict(id='margin', name='자기자본이익률이 크게 떨어지고 있지 않은가', ok=now > avg - .025, v=now, lim=avg - .025, text=f'지난 4분기 {pc(now, 1)}, 최근 5년 평균 {pc(avg, 1)}')]
    return o | decide(o) | dict(_er=lambda k=1, dg=0, dm=0: (f(roe + dm, mc * k), f(roe - sd + dm, mc * k)))


if __name__ == '__main__':
    L = library()
    for t in (sys.argv[1:] or pool.names()):
        a = analyze(t, lib=L)
        if a['status'] == 'unsupported' or 'er' not in a: print(f"{t:6} {a['status']} {a.get('reason')}"); continue
        print(f"{t:6} {a['entry']:5} {a['holder']:4} {str(a['why']):7} 기대 {pc(a['er'], 1):>6} [{pc(a['er_lo'], 1)}~{pc(a['er_hi'], 1)}] 값 {a['price']:.0f} 살값 {a['buy_px']:.0f} " + (f"g5 {pc(a['g5'])} 과거 {pc(a['g5past'] or 0)} 필요 {pc(a['g_need'])} m {pc(a['m'])}→{pc(a['ms'][4])} PE {a['core_pe']:.0f}/{(a['core_pe_med'] or 0):.0f} 5년뒤자기PER {pc(a['er_own'] or 0)} pay {a['pay0']:.2f}" if a['kind'] == 'normal' else f"ROE {pc(a['roe'], 1)}/{pc(a['roe_avg'], 1)} PB {a['own']['pb']['now']:.2f}") + f" 걸림 {a['bad']}")
