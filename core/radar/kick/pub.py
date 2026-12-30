#!/usr/bin/env python3
"""kick 자료의 공개본을 만든다: 장부 future/kick/changes.json(비공개, 인용 있음) -> 허브 radar/kick.json(요지만).

레이더 kick 탭, TOP100, 브리프가 모두 이 한 파일을 읽는다(12/30 08:33 석스님 "새롭게 생성되는 모든 지식은 공유되어야 함"). 사본을 만들지 않는다.
  python3 pub.py --ledger L --out radar/kick.json [--names radar/v3/names.json]
칸: changes[] 그대로 화면 차례. byco[티커] = [{id, title, as(win|lose|fresh|say), x}] 회사 화면에서 찾아 쓰는 곳.
"""
import argparse, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shape as SH  # noqa: E402
from weave import weigh  # noqa: E402

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..'))
U = {'trillion': 1e12, 'billion': 1e9, 'million': 1e6, 'b': 1e9, 'm': 1e6}
CUR = {'$': '달러', '€': '유로', 'euro': '유로', 'euros': '유로'}


def won(s):
    """영어 금액을 우리말로. 못 읽으면 빈칸(지어내지 않는다)"""
    m = re.search(r'([$€])?\s?(\d[\d,.]*)\s*(trillion|billion|million|b|m)\b\s*(euros?)?', str(s or ''), re.I)
    if not m or not (m[1] or m[4]):
        return ''
    v, cur = float(m[2].replace(',', '').rstrip('.')) * U[m[3].lower()], CUR[(m[1] or m[4]).lower()]
    if re.search(r'\d.*\b(to|between)\b.*\d', str(s)):   # 범위로 말한 금액은 줄이지 않는다
        return ''
    man = round(v / 1e4)
    jo, eok, man = man // 10 ** 8, man % 10 ** 8 // 10 ** 4, man % 10 ** 4
    if jo:
        man = 0
    return ' '.join(x for x in (f'{jo}조' if jo else '', f'{eok:,}억' if eok else '', f'{man:,}만' if man else '', cur) if x)


def way(s):
    """방향: 다섯 분기의 1년 전 대비와 그 뜻"""
    if not s:
        return None
    o = {'end': s['end']}
    for k in ('rev', 'op'):
        if s.get(k):
            o[k] = {'yoy': s[k].get('yoy'), 'ph': SH.NAME.get(s[k].get('phase'), ''), 'note': s[k].get('base') or s[k].get('clash') or ''}
    o['margin'] = s.get('margin')
    return o


def names():
    out = {}
    try:
        c = json.load(open(os.path.join(HUB, 'core/radar/chains.json'), encoding='utf-8'))
        def walk(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    if k == 'names' and isinstance(v, dict):
                        out.update({t: n if isinstance(n, str) else (n.get('ko') or t) for t, n in v.items()})
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(c)
    except (OSError, ValueError):
        pass
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    D = json.load(open(os.path.join(a.ledger, 'future/kick/changes.json'), encoding='utf-8'))
    N = {**names(), **D.get('names', {})}
    H = SH.load(a.ledger)
    try:   # 회사가 콜에서 말한 이번 분기 전체 매출 증가율. 다섯 분기 숫자가 없을 때만 쓴다
        G = json.load(open(os.path.join(a.ledger, 'future/kick/sales.json'), encoding='utf-8'))
    except (OSError, ValueError):
        G = {}
    ch, by = [], {}

    SIG = {}
    for f in glob.glob(os.path.join(a.ledger, 'future/kick/sig/*.json')):
        S = json.load(open(f, encoding='utf-8'))
        SIG.update({g['id']: {**g, 'date': S['date']} for g in S['signals']})

    def own(t, ev, day):
        """그 회사가 전에 한 말과 이번에 한 말. 엮을 때 쓴 바로 그 콜의 신호에서만, 전에 한 말이 없으면 비운다"""
        for e in ev or []:
            g = SIG.get(e)
            if g and re.sub(r'\d+$', '', e) == t and g['date'] <= day and not re.search('처음 나옴|자료 없음|언급하지 않|언급은 없|없었다|밝히지 않|나오지 않', g.get('was') or '처음 나옴'):
                w = [re.sub('까닭', '이유', re.sub(r'(\S)·(\S)', r'\1, \2', g[k])) for k in ('was', 'what')]
                return {'before': w[0], 'now': w[1], 'when': g['date']}
        return {}

    def put(t, c, as_, x, more=None):
        if t and not any(r['id'] == c['id'] for r in by.setdefault(t, [])):
            by[t].append({'id': c['id'], 'title': c['title'], 'as': as_, 'x': x, **(more or {})})
    for c in D['changes']:
        for x in c['win'] + c.get('lose', []):
            if not x.get('mean') and not x.get('note'):
                weigh(x, H)
        co = lambda x: {'t': x.get('t', ''), 'name': N.get(x.get('t')) or x.get('name') or x.get('t'), 'why': x['why'], 'when': x.get('when', ''),
                        'amt': x.get('amt_ko') or ' '.join(q for q in ('약' if x.get('about') == '약' else '', won(x.get('amt')), '넘게' if x.get('about') == '넘게' else '') if q and won(x.get('amt'))), 'per': x.get('per', ''), 'of': x.get('of', ''), 'pct': x.get('pct'), 'mean': x.get('mean') or x.get('share') or x.get('note') or '',
                        'acq': x.get('acq', ''), 'way': way(H.get(x.get('t'))), 'yoy': (G.get(x.get('t')) or {}).get('yoy'),
                        'part': int(m[1]) if (m := re.search(r'^(?:물량|매출|주문)의 (\d+)%$', x.get('amt_ko') or '')) else None}
        p = {k: c.get(k) for k in ('id', 'tag', 'title', 'so', 'before', 'now', 'stage', 'against', 'date')}
        p['tag'] = c.get('tag') or c['title'][:8]
        p['say'] = sorted({re.sub(r'\d+$', '', i) for i in c['ids']})
        p['spread'] = [[q, *v] for q, v in sorted(c['spread'].items())]
        p['links'] = [{'a': x['a'], 'an': N.get(x['a'], x['a']), 'b': x['b'], 'bn': N.get(x['b'], x['b']), 'rel': x['rel'], 'x': x['x'], 'fit': x['fit']} for x in c['links']]
        p['win'], p['lose'] = [co(x) for x in c['win']], [co(x) for x in c.get('lose', [])]
        p['fresh'] = [{'t': x['t'], 'name': N.get(x['t']) or x.get('name') or x['t'], 'why': x['why'], 'sure': x.get('sure', '추정')} for x in c.get('fresh', [])]
        p['test'] = [{'t': x['t'], 'name': N.get(x['t'], x['t']), **{k: x.get(k, '') for k in ('what', 'by', 'right', 'wrong', 'done')}} for x in c.get('test', [])]
        for k, L in (('win', p['win']), ('lose', p['lose']), ('fresh', p['fresh'])):
            for x in L:
                raw = next((y for y in c.get(k, []) if y.get('t') == x['t']), {})
                put(x['t'], c, k, x['why'], {**{q: x[q] for q in ('amt', 'of', 'mean', 'pct', 'part') if x.get(q)}, **own(x['t'], raw.get('ev'), c.get('date') or D['asof'])} if k != 'fresh' else None)
        for x in p['links']:
            put(x['a'], c, 'say', x['x']); put(x['b'], c, 'say', x['x'])
        ch.append(p)
    json.dump({'v': 1, 'asof': D['asof'], 'from': D['from'], 'to': D.get('to') or D['asof'], 'n': D['n'], 'changes': ch, 'byco': by}, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f"변화 {len(ch)} · 회사 {len(by)} → {a.out}")


if __name__ == '__main__':
    main()
