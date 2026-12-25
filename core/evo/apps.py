#!/usr/bin/env python3
"""앱마다 무엇을 고르는지와 재료를 읽는 법. 모두 이미 있는 파일을 읽기만 한다.

읽는 함수는 (자료의 날짜, 줄들)을 돌려준다. 자료가 없으면 None.
  고르는 앱의 줄   {'id', 't': [시세를 볼 티커], 재료...}   재료는 클수록 앞. 모르면 None
  시장 앱의 줄     {'id': 'market', 't': [티커], 재료...}   재료는 0(비움)~1(다 듦)
'now'는 그 앱의 지금 답.
'mem'은 뇌 기억: 고르는 앱은 뇌 로직이 매긴 선점 중요도 I(core/brief/tools/importance.py)를 회사별로 쌓은 것, 시장 앱은 켜진 장기 고리(core/thesis/lines.json)가 가리키는 쪽."""
import bisect
import csv
import datetime as dt
import glob
import json
import os

EVID = ('flow', 'growth', 'est', 'val', 'trend', 'money', 'fit', 'counter', 'break')


def load(*p):
    try:
        with open(os.path.join(*p), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def last_line(pattern):
    fs = sorted(glob.glob(pattern))
    if not fs:
        return None
    with open(fs[-1], encoding='utf-8') as f:
        rows = [x for x in f if x.strip()]
    return json.loads(rows[-1]) if rows else None


def total(*v):
    v = [x for x in v if x is not None]
    return sum(v) if v else None


def mean(v):
    v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else None


def memory(hub, until):
    """뇌 기억이 매긴 회사별 또렷함: 최근 열 판의 소식마다 선점 중요도 I(다시 떠올린 카드 포함)를 더하되, 한 판 지날 때마다 0.87배(다섯 판이면 반).
    I를 못 잰 판은 건너뛴다. 잰 판이 하나도 없으면 None(모름)이고, 쟀는데 안 나온 회사는 0이다."""
    out, seen, age = {}, 0, 0
    fs = [f for f in sorted(glob.glob(os.path.join(hub, 'core/brief/vault/slate/*.json')), reverse=True) if os.path.basename(f)[:10] <= until]
    for f in fs[:10]:
        rows = [c for c in (load(f) or {}).get('cands') or [] if (c.get('imp') or {}).get('I') is not None]
        seen += bool(rows)
        for c in rows:
            for t in set(c.get('syms') or []):
                out[t] = out.get(t, 0) + c['imp']['I'] * .87 ** age
        age += 1
    return (lambda t: round(out.get(t, 0), 2)) if seen else (lambda t: None)


def brief(hub, ledger):
    fs = sorted(glob.glob(os.path.join(hub, 'core/brief/vault/slate/*.json')))
    d = load(fs[-1]) if fs else None
    if not d or d.get('rehearsal'):
        return None
    rows, put = [], {p['card']: p['rank'] for p in d.get('picked') or []}         # 실제로 실은 차례가 지금 답, 나머지는 그 뒤에 점수대로
    for c in d['cands']:
        m = c.get('imp') or {}
        if c.get('syms'):
            rows.append({'id': c['event_id'], 't': c['syms'][:6], 'now': 1000 - put[c['event_id']] if c['event_id'] in put else c.get('rank_score'), 'mem': m.get('I'), 'score': c.get('score'), 'lead': m.get('L'),
                         'quiet': m.get('P'), 'fresh': m.get('N'), 'source': m.get('Q'), 'logic': m.get('V'), 'many': len(c.get('members') or [])})
    return d['ed'], rows


def seokonomy(hub, ledger):
    fs = sorted(glob.glob(os.path.join(hub, 'core/seokonomy/next/20*.json')))
    d = load(fs[-1]) if fs else None
    if not d:
        return None
    member, mem = {}, memory(hub, d['asof'])
    with open(os.path.join(hub, 'chart/db/sp500.csv'), encoding='utf-8') as f:
        for r in csv.DictReader(f):
            member.setdefault(r['GICS Sub-Industry'], set()).add(r['Symbol'].replace('.', '-'))
    rows, card = [], {c['sub']: c['card'] for c in d.get('cards') or []}
    for x in d['table']:
        t = sorted(member.get(x['sub'], set()) | {c[0] for c in (x.get('earn') or {}).get('by_co') or []} - set(x.get('axis_removed') or []))
        t = [i for i in t if i not in (x.get('axis_removed') or [])]
        if t and x.get('rank'):
            p, s, e = x.get('price') or {}, x.get('spread') or {}, x.get('earn') or {}
            rows.append({'id': x['sub'], 't': t[:20], 'now': 1000 - card[x['sub']] if x['sub'] in card else -x['rank'], 'mem': mean([mem(i) for i in t]), 'price': p.get('ex4_med'), 'earn': e.get('net_ratio'),
                         'spread': s.get('beat_pct'), 'early': None if p.get('strong_weeks') is None else -p['strong_weeks'], 'volume': (x.get('aux') or {}).get('dv_ratio')})
    return d['asof'], rows


def radar(hub, ledger):
    """레이더에는 숫자 판정이 없다. 화면의 '왜' 줄에서 좋은 말과 나쁜 말을 세어 지금 답으로 삼는다."""
    d = load(hub, 'radar/handoff.json')
    if not d:
        return None
    rows, mem = [], memory(hub, d['built'][:10])
    good, bad = ('잘함', '빨라짐', '올림', '오름', '상회'), ('느려짐', '경고', '못', '내림', '하회')
    for x in d['items']:
        why, n = (x.get('verdict') or {}).get('why') or [], x.get('numbers') or {}
        svd = [s.get('verdict') for s in x.get('said_vs_done') or []]
        ch = [c.get('kind') for c in x.get('changed') or []]
        g = [str(s.get('vs_prev') or '') for s in x.get('guide') or []]
        rows.append({'id': f"{x['t']}|{x['call_date']}", 't': [x['t']], 'now': sum(any(w in s for w in good) - any(w in s for w in bad) for s in why), 'mem': mem(x['t']),
                     'promise': svd.count('beat') - svd.count('miss'), 'change': ch.count('up') - ch.count('down'), 'guide': sum(('올' in s or '상향' in s) - ('내' in s or '하향' in s) for s in g),
                     'speed': None if None in (n.get('rev_yoy'), n.get('rev_yoy_prev')) else round(n['rev_yoy'] - n['rev_yoy_prev'], 2), 'clean': -len(x.get('warnings') or []),
                     'react': (x.get('reaction') or {}).get('d1_excess')})
    return d['built'][:10], rows


def etf(hub, ledger):
    d = load(hub, 'core/etf/board.json')
    if not d:
        return None
    flow, mem = {f['t']: f for f in d.get('flow') or []}, memory(hub, d['asof'])
    net = lambda t: (lambda f: f.get('new', 0) + f.get('buy', 0) - f.get('sell', 0) - f.get('out', 0))(flow.get(t, {}))  # noqa: E731
    return d['asof'], [{'id': t, 't': [t], 'now': n, 'mem': mem(t), 'weight': w, 'buying': net(t), 'rare': -n} for t, _, n, w in d['common']]


def ports(hub, ledger):
    """포트마다 따로 겨룬다. 담을 회사는 그대로 두고 비중만 방법마다 다르게 매긴다."""
    d = load(hub, 'core/wealth/ports/picks.json')
    if not d:
        return None
    mem = memory(hub, d['made'][:10])
    return d['made'][:10], [{'id': f"{p['title']}|{h['ticker']}", 't': [h['ticker']], 'group': p['title'], 'now': h['weight'], 'mem': mem(h['ticker']),
                             **{k: {'g': 2, 'y': 1, 'r': 0}.get(((h.get('evidence') or {}).get(k) or {}).get('level')) for k in EVID}} for p in d['j']['picks'] for h in p['holdings']]


def chart(hub, ledger):
    d = load(hub, 'chart/data/index.json')
    if not d:
        return None
    say, mem = {'매수': 2, '분할매수': 1, '관망': 0, '분할매도': -1, '매도': -2}, memory(hub, d['asof'])
    return d['asof'], [{'id': x['t'], 't': [x['t']], 'now': say.get(x.get('v')), 'mem': mem(x['t']), 'strong': x.get('rs'), 'template': x.get('tt'), 'high': x.get('h52'),
                        'dip': None if x.get('r1') is None else -x['r1'], 'far200': x.get('d2')} for x in d['list'] if x.get('rk')]


def pb(hub, ledger):
    """석스 콜과 펀더멘털 저울: 석스 콜이 순위를 매기는 회사 안에서 점수에 뇌 기억을 더해 본다. '사세요'만 넣으면 살 때를 기다리는 날에는 비교할 회사가 없다.
    타점은 매수 강도만 정하므로(12/25 석스님) 순서를 겨루는 재료에 넣지 않는다."""
    d = last_line(os.path.join(hub, 'core/pb/evo/log/*.jsonl'))
    if not d:
        return None
    at, mem = {c: i for i, c in enumerate(d['cols'])}, memory(hub, d['date'])
    return d['date'], [{'id': r[0], 't': [r[0]], 'now': r[at['v']], 'fund': r[at['f']], 'mem': mem(r[0])} for r in d['rows'] if (r[at['ok']] if 'ok' in at else r[at['a']] == 'buy')]


def top100(hub, ledger):
    """순위는 시가총액이라 답이 아니다. 화면에 보여 주는 증권가 의견의 평균을 지금 답으로 삼아, 잘 맞힌 증권사만 보거나 최근 바뀐 쪽을 보는 것이 더 나은지 겨룬다.
    그날 화면에 있던 100곳만 넣는다. 목표 주가까지 남은 폭은 공개 기록에 값 대신 그날의 순위(0~1)로 적는다(겨루기는 순위만 쓴다)."""
    d, names = load(hub, 'core/data/analyst_view.json'), set((((load(hub, 'core/share/board.json') or {}).get('apps') or {}).get('top100') or {}).get('names') or [])
    if not d or not d.get('data') or not names:
        return None
    fund = load(hub, 'fund/index.json') or {}
    inside = load(hub, 'core/data/fh_insider.json') or {}
    old, day = d['at'][:10], max(d['at'][:10], str(fund.get('price_d') or '')[:10], str(inside.get('at') or '')[:10])          # 의견, 주가, 내부자 거래 가운데 가장 나중 날짜로 적는다
    if (dt.date.fromisoformat(day) - dt.date.fromisoformat(old)).days > 9:                   # 주가만 새것이고 의견이 묵었으면 적지 않는다
        return None
    px = {r['t']: r.get('price') for r in fund.get('rows') or []}
    deal, mem, rows = inside.get('data') or {}, memory(hub, day), []
    score = lambda v: (v['buy'] - v['sell']) / v['n']  # noqa: E731
    for t, x in sorted(d['data'].items()):
        a, top, i = x.get('all') or {}, x.get('top') or {}, deal.get(t) or {}
        if t in names and a.get('n', 0) >= 3:                                                    # 의견이 셋도 안 되면 평균이라 할 수 없다
            rows.append({'id': t, 't': [t], 'now': round(score(a), 3), 'mem': mem(t), 'skill': round(score(top), 3) if top.get('n') else None, 'turn': x.get('chg90'),
                         'room': round(a['pt'] / px[t] - 1, 3) if a.get('pt') and px.get(t) else None, 'inside': i['buy_n'] - i['sell_n'] if None not in (i.get('buy_n'), i.get('sell_n')) else None})
    v = sorted(r['room'] for r in rows if r['room'] is not None)
    for r in rows:
        if r['room'] is not None:
            r['room'] = round((bisect.bisect_left(v, r['room']) + bisect.bisect_right(v, r['room']) - 1) / 2 / max(1, len(v) - 1), 3)
    return day, rows


def guru(hub, ledger):
    """분기마다 한 번, 큰손들의 매매가 공시된 뒤. 화면이 앞세우는 '비중 변화의 합'이 지금 답이다. 큰손의 자료가 장부에만 있어 비공개 쪽에 적는다."""
    at = os.path.join(ledger or '', 'snap/guru13f/data')
    info = {x.get('sec'): x for x in load(at, 'stats.json') or []} if ledger else {}
    if not info.get('brief') or not info.get('info'):
        return None
    best = {f['id'] for f in info['info']['firms'] if f['rank'] <= 10}
    day, mem, rows = info['brief']['filed'], memory(hub, '9'), []             # 공시는 석 달 전 것이라도 적는 날의 기억으로 본다
    for s in load(at, 'stocks.json') or []:
        step = {f: h[-1] - h[-2] for f, h in s['h'].items() if len(h) > 1}
        act = {f: a for f, a in s['a'].items() if a and a[-1] in 'NARS'}
        if s.get('px') and len(act) >= 3:
            buy = [f for f, a in act.items() if a[-1] in 'NA']
            rows.append({'id': s['k'].replace('.', '-'), 't': [s['k'].replace('.', '-')], 'now': round(sum(step.values()), 3), 'mem': mem(s['k']), 'count': 2 * len(buy) - len(act),
                         'fresh': sum(act[f][-1] == 'N' for f in buy), 'skill': round(sum(step[f] for f in act if f in best and f in step), 3), 'again': sum(len(act[f]) > 1 and act[f][-2] in 'NA' for f in buy)})
    return day, rows


def wealth(hub, ledger):
    """비공개. 계좌마다의 마지막 판단을 회사별로 모은다. 집계 폴더(all)와 가장 새 판단보다 아흐레 넘게 묵은 판단은 뺀다."""
    if not ledger:
        return None
    say, got, day = {'늘림': 1, '유지': 0, '줄임': -1, '뺌': -2}, {}, ''
    last = [load(fs[-1]) for a in glob.glob(os.path.join(ledger, 'wealth/judgments/a*')) if os.path.basename(a) != 'all' and (fs := sorted(glob.glob(a + '/*.json')))]
    last = sorted((d for d in last if d and d.get('stocks')), key=lambda d: str(d['at']))
    for d in last:
        day = str(last[-1]['at'])[:10]
        if (dt.date.fromisoformat(day) - dt.date.fromisoformat(str(d['at'])[:10])).days > 9:
            continue
        for s in d['stocks']:
            r = got.setdefault(s['ticker'], {'now': [], **{k: [] for k in ('실적', '추정', '밸류', '추세', '자금흐름', '맞음')}})
            r['now'].append(next((v for k, v in say.items() if str(s.get('call') or '').startswith(k)), None))
            for k, v in (s.get('scores') or {}).items():
                if k in r and isinstance(v, (int, float)):
                    r[k].append(v)
    name, mem = {'실적': 'earn', '추정': 'est', '밸류': 'val', '추세': 'trend', '자금흐름': 'money', '맞음': 'fit'}, memory(hub, day or '9')
    return (day, [{'id': t, 't': [t], 'mem': mem(t), **{name.get(k, k): mean(v) for k, v in r.items()}} for t, r in sorted(got.items())]) if got else None


# ── 시장 앱 ──
def lean(text):
    """방향 낱말 하나를 0~1로. '상승 초입·중립 61'처럼 국면과 방향이 함께 있으면 마지막 가운뎃점 뒤의 방향만 읽는다"""
    text = (text or '').split('·')[-1]
    for w, v in (('상승 초입', .75), ('수비', 0), ('방어', 0), ('하락', 0), ('중립', .5), ('공격', 1), ('상승', 1)):
        if w in text:
            return v
    return None


def lines(hub):
    """뇌의 장기 기억: 켜진 고리(메모리·AI)들이 그 뒤를 위로 보나 아래로 보나를 기억의 세기로 평균(0 모두 아래 ~ 1 모두 위). 켜진 고리가 없으면 모름.
    방향은 lines.py의 기대(want)와 같다: 켜진 쪽(dir) × 고리의 부호(sign)"""
    now, s = (load(hub, 'core/thesis/lines_status.json') or {}).get('lines') or {}, (load(hub, 'core/thesis/memory/long.json') or {}).get('lines') or {}
    v = []
    for x in (load(hub, 'core/thesis/lines.json') or {}).get('lines') or []:
        n = now.get(x['id']) or {}
        power = (s.get(x['id']) or {}).get('s') or 0
        if n.get('state') == '켜짐' and n.get('dir') and power > 0 and str(x.get('frame')).startswith(('F-mem', 'F-ai')):
            v.append((power, float((n['dir'] == '오름') == (x.get('sign', '+') == '+'))))
    n = sum(a for a, _ in v)
    return round(sum(a * b for a, b in v) / n, 3) if n else None


def common(hub):
    r, s = load(hub, 'regime/verdict.json') or {}, load(hub, 'core/criteria/state.json') or {}
    vix, wide = (s.get('국면') or {}).get('VIX'), (s.get('QQQ 3단') or {}).get('시장 폭(50일선 위 %)')
    p = r.get('price') or {}
    return {'regime': {'buy': 1, 'wait': .5, 'avoid': 0}.get((r.get('stance') or {}).get('entry')),
            'trend': None if not p.get('ma200') else float(p['close'] > p['ma200']), 'calm': None if vix is None else round(min(1, max(0, (30 - vix) / 15)), 3),
            'wide': None if wide is None else round(wide / 100, 3), 'mem': lines(hub)}


def stance(hub, ledger):
    d = load(hub, 'core/stance/current.json')
    if not d:
        return None
    seat = {k: lean(str(v).split(':')[0].split('—')[-1]) for k, v in (d.get('seats') or {}).items() if '불참' not in str(v)}
    return market_day(hub), [{'id': 'market', 't': ['SPY'], 'now': lean(d.get('direction')), **{k: seat.get(k) for k in ('gpt', 'gemini', 'muse')}, **common(hub)}]


def market_day(hub):
    return (load(hub, 'regime/verdict.json') or {}).get('asof') or ''


def criteria(hub, ledger):
    """안전층 출구 규칙의 다른 벌(얼마나, 며칠 만에 빠지면 나오나)을 QQQ로 나란히. 포트 v2 엔진은 읽지도 고치지도 않는다."""
    d = load(hub, 'core/criteria/state.json')
    b = load(hub, 'stock/data/px/QQQ.json')
    if not d or not b:
        return None
    c = b['c']

    def hold(drop, look, back):
        x = 1.0
        for i in range(len(c) - 300, len(c)):
            x = 0.0 if c[i] <= c[i - look] * (1 - drop) else 1.0 if c[i] > max(c[i - back:i]) else x
        return x
    q = ((d.get('안전층') or {}).get('QQQ') or {}).get('상태')                              # 엔진도 QQQ는 다 들거나 다 비운다(judge.py wQ)
    return d['asof'], [{'id': 'market', 't': ['QQQ'], 'now': {'hold': 1, 'out': 0}.get(q), 'exit3': hold(.03, 10, 20), 'exit5': hold(.05, 10, 20), 'exit8': hold(.08, 20, 20), 'slow': hold(.05, 20, 50), **common(hub)}]


def wind(hub, ledger):
    fs = sorted(glob.glob(os.path.join(hub, 'core/brief/editions/20*.json')))
    s = ((load(fs[-1]) if fs else None) or {}).get('snap') or {}
    w = s.get('wind') or {}
    if w.get('w') is None:
        return None
    t = s.get('turn') or {}
    top = t.get('top_score')
    return w['date'], [{'id': 'market', 't': ['SPY'], 'now': w['w'] / 100, 'turn': None if top is None else 1 - top / 100, **common(hub)}]


# k 고르는 수 · span 거래일 · how 재는 법 · late 이보다 늦은 자료는 적지 않음(날) · guard 석스님 말씀 없이는 못 바꿈
APPS = {
    'brief': dict(name='석스 브리프', what='소식 고르기와 순서', read=brief, how='move', k=8, span=5, late=4),
    'seokonomy': dict(name='석코노미', what='다음 대장 업종', read=seokonomy, how='rise', k=3, span=40, late=9),
    'radar': dict(name='실적 레이더', what='발표한 회사의 판정', read=radar, how='rise', k=5, span=40, late=4),
    'etf': dict(name='액티브 ETF', what='여러 운용사가 함께 든 회사의 순서', read=etf, how='rise', k=8, span=20, late=5),
    'ports': dict(name='추천 포트', what='담은 회사의 비중', read=ports, how='weight', k=4, span=40, late=12),
    'chart': dict(name='차트', what='매수·매도 판정', read=chart, how='rise', k=15, span=20, late=5),
    'pb': dict(name='석스 콜·펀더멘털 저울', what='뇌 기억을 더한 순서', read=pb, how='rise', k=10, span=60, late=5),
    'top100': dict(name='기업 TOP100', what='증권가 의견을 보는 법', read=top100, how='rise', k=10, span=60, late=9),
    'stance': dict(name='대세 협의체', what='시장 방향', read=stance, how='time', k=1, span=10, late=5),
    'criteria': dict(name='판단 기준', what='안전층에서 나오고 들어가는 때', read=criteria, how='time', k=1, span=10, late=5, guard=True),
    'wind': dict(name='증시 풍향계', what='시장 점수', read=wind, how='time', k=1, span=10, late=5),
    'guru': dict(name='구루들의 생각', what='큰손이 산 회사의 순서', read=guru, how='rise', k=10, span=60, late=140, private=True),
    'wealth': dict(name='자산관리사', what='회사별 판단', read=wealth, how='rise', k=4, span=40, late=9, guard=True, private=True),
}
