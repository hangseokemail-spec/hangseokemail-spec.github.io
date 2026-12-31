#!/usr/bin/env python3
"""과거사 기자의 사례 장부(2026-12-29 석스님 "이런 형태의 과거사 전문가가 필요해.. 한명 키우자"). AI를 부르지 않는다.
글의 past 칸을 원자료와 맞춰 보고, 견준 사례를 비공개 장부 seoks-ledger brief/과거사/에 쌓고, 날짜가 되면 꺼내 채점하게 한다.

    python3 core/brief/tools/past4.py ask <ledger>                    # 기자에게 줄 것: 쌓인 사례, 앞서 견준 것, 채점, 배운 것
    python3 core/brief/tools/past4.py check <글.json>                  # 과거 주가(야후 종가), 날짜 차례, 빠진 칸. 막음이 있으면 끝 상태 1
    python3 core/brief/tools/past4.py add <ledger> <판> <글.json> <쓴 AI> [맞춰 본 AI]   # 쌓기. 맞춰 본 AI가 없거나 쓴 AI와 같으면 '잠정'
    python3 core/brief/tools/past4.py due <ledger> [날짜]              # 날짜가 된 신호. 쓰지 않은 AI에게 물어 판정받는다
    python3 core/brief/tools/past4.py settle <ledger> <판정.json> <판정한 AI>
    python3 core/brief/tools/past4.py find <ledger> <낱말...>          # 총평 기자나 다른 기자가 사례를 찾을 때
    python3 core/brief/tools/past4.py selftest
사례.jsonl: 한 줄에 사례 하나. state가 '확인'인 것만 사실로 쓴다. 견줌.jsonl: 한 줄에 글 하나, signs마다 result가 붙는다.
"""
import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request

FIELDS = ('지정학', '새 산업', '사이버 보안', '금융', '규제')   # 같은 분야만 잇따라 쓰지 않게 ask가 보여 준다
WENT = ('같은 길', '다른 길', '가르지 못함')
DAY = lambda s: bool(isinstance(s, str) and len(s) == 10 and _d(s))


def _d(s):
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        return None


def close(t, a, b):
    """a부터 b까지 일봉 종가 {날짜: 값}. 쉬는 날이면 앞 거래일을 쓰도록 열흘 앞부터 받는다"""
    sec = lambda d: int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp())
    u = f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?period1={sec(_d(a) - dt.timedelta(10))}&period2={sec(_d(b) + dt.timedelta(1))}&interval=1d'
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30))['chart']['result'][0]
    gap = r['meta'].get('gmtoffset') or 0
    return {str(dt.datetime.fromtimestamp(x + gap, dt.timezone.utc).date()): c for x, c in zip(r['timestamp'], r['indicators']['quote'][0]['close']) if c}


def move(s, a, b):
    """시작일과 끝일(쉬는 날이면 그 앞 거래일)의 종가 등락률. 자료가 그날보다 늦게 시작하면 None"""
    at = lambda day: next((s[k] for k in sorted(s, reverse=True) if k <= day and (_d(day) - _d(k)).days <= 7), None)
    x, y = at(a), at(b)
    return (y / x - 1) * 100 if x and y else None


def past_of(path):
    j = json.load(open(path, encoding='utf-8'))
    j = j if isinstance(j, list) else [j]
    return next((x for x in j if isinstance(x, dict) and isinstance(x.get('past'), dict)), None)


def check(x, get=close):
    p, out = x['past'], []
    for k in ('now', 'breaks'):
        if not p.get(k):
            out.append(f'막음 past.{k} 없음')
    if not p.get('same') or not p.get('diff'):
        out.append('막음 닮은 점(same)과 다른 점(diff)이 다 있어야 함')
    if len(p.get('cases') or []) < 2:
        out.append('막음 견준 때가 둘보다 적음')
    for c in p.get('cases') or []:
        o = c.get('order') or []
        if not c.get('name') or not c.get('turned') or not o or any(not DAY(e.get('on')) or not e.get('what') or not str(e.get('url')).startswith('http') for e in o):
            out.append(f"막음 사례 「{c.get('name')}」: name, turned, order(on 날짜, what, url)")
        elif [e['on'] for e in o] != sorted(e['on'] for e in o):
            out.append(f"막음 사례 「{c['name']}」: 날짜 차례가 뒤집힘")
    if not p.get('signs') or any(not DAY(s.get('by')) or not s.get('see') or not s.get('same') or not s.get('other') for s in p['signs']):
        out.append('막음 신호(signs)마다 by(날짜), see, same, other')
    if p.get('field') not in FIELDS:
        out.append('막음 past.field는 ' + ', '.join(FIELDS) + ' 가운데 하나')
    for r in p.get('read') or []:   # 한경에서 읽은 것. 본문은 남기지 않는다
        if not r.get('title') or not DAY(r.get('on')) or not str(r.get('url')).startswith('http') or not 1 <= len(r.get('memo') or '') <= 150:
            out.append(f"막음 read 「{r.get('title')}」: on, title, url, memo(150자 안쪽의 우리 말)")
    for r in p.get('px') or []:
        tag = f"{r.get('t')} {r.get('a')}~{r.get('b')}"
        if not DAY(r.get('a')) or not DAY(r.get('b')) or not isinstance(r.get('pct'), (int, float)):
            out.append(f'막음 px {tag}: t, a, b, pct')
            continue
        try:
            v = move(get(r['t'], r['a'], r['b']), r['a'], r['b'])
        except Exception as e:  # 못 받으면 맞았다고 하지 않는다
            v, tag = None, f'{tag} ({type(e).__name__})'
        if v is None:
            out.append(f'막음 px {tag}: 종가를 못 받음. 다른 원천으로 확인하거나 뺀다')
        elif abs(v - r['pct']) > .15:
            out.append(f"막음 px {tag}: 글 {r['pct']}%, 종가로는 {v:.1f}%")
    return out


def _p(led, n):
    return os.path.join(led, 'brief', '과거사', n + '.jsonl')


def load(led, n):
    try:
        return [json.loads(s) for s in open(_p(led, n), encoding='utf-8') if s.strip()]
    except FileNotFoundError:
        return []


def save(led, n, rs):
    os.makedirs(os.path.dirname(_p(led, n)), exist_ok=True)
    open(_p(led, n), 'w', encoding='utf-8').write(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rs))


def add(led, ed, x, by, seen=''):
    cs, ms, p, ids = load(led, '사례'), load(led, '견줌'), x['past'], []
    ok = '확인' if seen and seen != by else '잠정'
    n = max([int(c['id'][1:]) for c in cs] or [0])
    for c in p['cases']:
        old = next((o for o in cs if o['id'] == c.get('id') or o['name'] == c['name']), None)
        if old is None:
            n += 1
            old = {'id': f'P{n:03}', 'name': c['name'], 'by': by, 'state': '잠정', 'used': []}
            cs.append(old)
        # 확인된 사례를 잠정 글이 덮어쓰지 않는다
        if old['state'] != '확인' or ok == '확인':
            old.update({k: c.get(k) for k in ('shape', 'order', 'good', 'bad', 'turned') if c.get(k)}, state=ok, seen=seen)
        old['used'] = sorted(set(old['used']) | {ed})
        ids.append(old['id'])
    row = {'ed': ed, 'title': x.get('title'), 'by': by, 'seen': seen, 'cases': ids, **{k: p.get(k) for k in ('field', 'now', 'same', 'diff', 'breaks', 'px', 'read')},
           'signs': [dict(s, k=f'{ed}#{i}') for i, s in enumerate(p['signs'])]}
    was = {s['k']: s for m in ms if m['ed'] == ed for s in m['signs']}
    for s in row['signs']:   # 같은 판을 다시 넣어도 이미 난 판정은 남긴다
        if was.get(s['k'], {}).get('result') and was[s['k']]['see'] == s['see']:
            s['result'] = was[s['k']]['result']
    save(led, '사례', cs)
    save(led, '견줌', [m for m in ms if m['ed'] != ed] + [row])
    return ids


def due(led, day):
    return [dict(s, title=m['title'], now=m['now'], writer=m['by']) for m in load(led, '견줌') for s in m['signs'] if s['by'] <= day and not s.get('result')]


def settle(led, rs, by):
    ms, n, no = load(led, '견줌'), 0, []
    for r in rs:
        m, s = next(((m, s) for m in ms for s in m['signs'] if s['k'] == r.get('k')), (None, None))
        if s is None or r.get('went') not in WENT or not r.get('why') or not str(r.get('url')).startswith('http') or m['by'] == by:
            no.append(r.get('k'))
            continue
        s['result'], n = {**{k: r.get(k) for k in ('on', 'went', 'why', 'url', 'learn')}, 'by': by}, n + 1
    save(led, '견줌', ms)
    return n, no


def line(c, full=True):
    o = c['order']
    if not full and c.get('from'):   # 옛 데이터 뱅크에서 옮긴 것은 이름과 가른 것만. 전문은 find
        return f"- {c['id']} {c['name']} ({o[0]['on']}~{o[-1]['on']}) 가른 것: {c['turned'].split('다. ')[0].rstrip('.')}"
    return f"- {c['id']} {c['name']} ({o[0]['on']}~{o[-1]['on']}, {c.get('shape')}) 차례: " + ' > '.join(f"{e['on']} {e['what']}" for e in o) + f" / 좋았던 것: {c.get('good')} / 나빴던 것: {c.get('bad')} / 가른 것: {c['turned']}" + ('' if c['state'] == '확인' else ' [대조 전. 쓰려면 다시 확인]')


def ask(led):
    cs, ms = load(led, '사례'), load(led, '견줌')
    done = [(m, s) for m in ms for s in m['signs'] if s.get('result')]
    t = ['쌓아 둔 과거 사례입니다. 오늘 소식과 맞을 때만 씁니다. 같은 사례를 다시 쓸 때는 달라진 것만 씁니다.', *([line(c, False) for c in cs[-40:]] or ['- 아직 없음']), '', '앞서 견준 것과 지켜보는 신호']
    t += [f"- {m['ed']} [{m.get('field') or '분야 없음'}] 「{m['title']}」 {', '.join(m['cases'])} / 신호: " + '; '.join(f"{s['by']} {s['see']}" + (f" → {s['result']['went']}" if s.get('result') else '') for s in m['signs']) for m in ms[-14:]] or ['- 아직 없음']
    if done:
        t += ['', '채점: ' + ', '.join(f"{w} {sum(s['result']['went'] == w for _, s in done)}" for w in WENT), *[f"- 배운 것({m['ed']}): {s['result']['learn']}" for m, s in done[-8:] if s['result'].get('learn')]]
    return '\n'.join(t)


def find(led, ws):
    return '\n'.join(line(c) for c in load(led, '사례') if any(w in json.dumps(c, ensure_ascii=False) for w in ws)) or '없음'


def selftest():
    import copy
    import tempfile
    ev = lambda d: {'on': d, 'what': '일', 'url': 'https://a.b'}
    x = {'title': '글', 'past': {'field': '금융', 'now': '지금', 'same': ['가'], 'diff': ['나'], 'breaks': '다', 'px': [{'t': 'X', 'a': '2007-01-06', 'b': '2007-01-10', 'pct': 10.0}],
                               'cases': [{'id': None, 'name': n, 'shape': '꼴', 'order': [ev('2007-01-10'), ev('2007-05-01')], 'good': '', 'bad': '', 'turned': '까닭'} for n in ('A', 'B')],
                               'signs': [{'by': '2027-03-19', 'see': '예산', 'same': 's', 'other': 'o'}]}}
    get = lambda *_: {'2007-01-05': 100., '2007-01-10': 110.}   # 6일은 토요일이라 5일 종가를 쓴다
    assert check(x, get) == [], check(x, get)
    b = copy.deepcopy(x)
    b['past']['px'][0]['pct'] = 12
    b['past']['cases'][0]['order'].reverse()
    assert len(check(b, get)) == 2 and '10.0%' in check(b, get)[1] and '못 받음' in check(x, lambda *_: {})[0]
    b = copy.deepcopy(x)
    b['past'].update(field='', read=[{'on': '2026-12-29', 'title': '기사', 'url': 'https://a.b', 'memo': '가' * 151}])
    assert len(check(b, get)) == 2
    with tempfile.TemporaryDirectory() as d:
        assert add(d, '2026-12-30', x, '오퍼스', '아스트라') == ['P001', 'P002'] == add(d, '2026-12-31', x, '오퍼스')
        assert [c['state'] for c in load(d, '사례')] == ['확인'] * 2 and len(due(d, '2027-03-19')) == 2 and not due(d, '2027-03-18')
        v = {'k': '2026-12-30#0', 'on': '2027-03-18', 'went': '다른 길', 'why': '까닭', 'url': 'https://a.b', 'learn': '돈의 시한을 볼 것'}
        assert settle(d, [v], '오퍼스') == (0, ['2026-12-30#0']) and settle(d, [v], '아스트라') == (1, [])
        add(d, '2026-12-30', x, '오퍼스', '아스트라')
        assert len(due(d, '2027-03-19')) == 1 and '돈의 시한' in ask(d) and '다른 길 1' in ask(d) and 'P001' in find(d, ['까닭']) and '[금융]' in ask(d)
    print('past4 시험 통과')


def main(a):
    if a[:1] == ['ask']:
        print(ask(a[1]))
    elif a[:1] == ['check']:
        x = past_of(a[1])
        r = check(x) if x else []
        print('\n'.join(r) or ('막음 0' if x else '과거사 글 없음(쉬는 날)'))
        return 1 if r else 0
    elif a[:1] == ['add']:
        x = past_of(a[3])
        print(add(a[1], a[2], x, a[4], a[5] if len(a) > 5 else '') if x else '과거사 글 없음(쉬는 날)')
    elif a[:1] == ['due']:
        print('\n'.join(json.dumps(r, ensure_ascii=False) for r in due(a[1], a[2] if len(a) > 2 else str(dt.date.today()))) or '날짜가 된 신호 없음')
    elif a[:1] == ['settle']:
        n, no = settle(a[1], json.load(open(a[2], encoding='utf-8')), a[3])
        print(f'판정 {n}개' + (f', 받지 않음 {no}(쓴 AI가 스스로 판정했거나 칸이 빠짐)' if no else ''))
        return 1 if no else 0
    elif a[:1] == ['find']:
        print(find(a[1], a[2:]))
    else:
        selftest()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
