#!/usr/bin/env python3
"""맞대결에서 뽑힌 넷(picked.json)을 브리프 원고 칸에 앉힌다. AI를 부르지 않고 글은 한 글자도 바꾸지 않는다.

    python3 core/brief/tools/seat.py put picked.json --date 2026-12-30 [--swap 2]   hold/<판>/front.json의 hot, asks/<판>.json, verify/<판>-claims.json
    python3 core/brief/tools/seat.py selftest

하는 일
  - 글 속 숫자 가운데 nums에 같은 값과 단위가 있는 것만 자리표로 바꾼다. 못 바꾼 숫자는 이유와 함께 찍는다(사람이 확인)
  - 숫자마다 제 출처와 기준일을 카드에 적는다. 지난해 값의 날짜는 비운다(화면이 해를 적지 않는다)
  - --swap N  N번째 글을 예비(spare)로 바꾼다. 새벽 소식으로 결론이 틀리게 된 글에 쓴다
  - 이미 있는 원고의 총평, 시장 전망, 시세 줄은 그대로 둔다. 큰 숫자(key)와 그림(figs)은 첫 초안만 만들고 '손볼 것'으로 찍는다
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import numfill  # noqa: E402

TEXT = ('title', 'line', 'concl', 'wrong_if')


def num(v):
    try:
        return float(re.sub(r'[,+\s]', '', str(v)).replace('−', '-'))
    except ValueError:
        return None


def place(text, nums, cid):
    """글 속의 '값+단위'를 자리표로. 긴 것부터 바꿔 5%가 15%의 뒤를 물지 않게 한다. → (글, 쓴 번호들)"""
    used = set()
    for i, n in sorted(enumerate(nums, 1), key=lambda x: -len(f"{x[1].get('v')}{x[1].get('unit') or ''}")):
        v, u = str(n.get('v') or '').strip(), str(n.get('unit') or '').strip()
        if not v or not u and re.fullmatch(r'\d', v):   # 단위 없는 한 자리 수는 다른 뜻일 때가 많다
            continue
        rx = re.compile(r'(?<![\d.,])' + re.escape(v) + r'\s?' + re.escape(u) + (r'(?!\d|[.,]\d)' if not u or u[-1].isdigit() else ''))
        parts = re.split(r'(⟦[^⟧]*⟧)', text)
        for j in range(0, len(parts), 2):
            parts[j], k = rx.subn(f'⟦card:{cid}#{i}⟧', parts[j])
            if k:
                used.add(i)
        text = ''.join(parts)
    return text, used


def date_of(d, ed):
    d = str(d or '')
    return d[:10] if re.match(r'\d{4}-\d\d-\d\d', d) and d[:4] == ed[:4] else ''


def article(p, rank, ed):
    """→ (hot 칸, 카드, 채점할 문장, 손볼 것)"""
    cid = f'cl:{ed}:a{rank}'
    nums = [n for n in p.get('nums') or [] if isinstance(n, dict) and n.get('v') not in (None, '')]
    todo = [f'{p.get("id")}: {x}' for x in p.get('notes') or []]
    h, used = {'rank': rank}, set()

    def put(t):
        out, u = place(str(t or ''), nums, cid)
        used.update(u)
        return out
    for k in TEXT:
        h[k] = put(p.get(k))
    h['body'] = [put(t) for t in p.get('body') or []]
    nx = p.get('next') or {}
    h['next'] = {'date': nx.get('date') or '', 'what': put(nx.get('what')), 'text': put(nx.get('text'))}
    h['by'] = {'name': '', 'desk': p.get('desk') or ''}   # 분야만 적는다(필명은 1/4부터)
    h['who'] = p.get('who') or '누가 영향을 받나'
    src = {}
    for s in list(p.get('src') or []) + nums:
        url = str(s.get('url') or '')
        if url.startswith('https://') and url not in src:
            src[url] = {'name': s.get('name') or s.get('what') or '', 'url': url, 'at': s.get('at') or ''}
        elif url and not url.startswith('https://'):
            todo.append(f'{p.get("id")}: 주소가 웹이 아님 {url[:50]}')
    h['src'], h['cards'] = list(src.values()), [cid]
    tok = lambda i: f'⟦card:{cid}#{i}⟧'
    same = {}
    for i, n in enumerate(nums, 1):
        if num(n['v']) is not None:
            same.setdefault(n.get('unit') or '', []).append(i)
    row = max(same.values(), key=len, default=[])[:5]     # 단위가 같은 숫자끼리만 한 그림에
    h['key'] = {'tok': tok(1), 'label': nums[0].get('what') or ''} if nums else {}
    h['figs'] = [{'kind': 'gap', 'title': '', 'note': '', 'rows': [{'label': nums[i - 1].get('what') or '', 'tok': tok(i)} for i in row]}] if len(row) > 1 else []
    todo.append(f'{p.get("id")}: 분야, 셋째 문단 이름, 큰 숫자, 그림 제목과 이름을 정할 것' + ('' if h['figs'] else '(한 그림에 넣을 같은 단위의 숫자가 없음)'))
    for k in TEXT:
        todo += [f'{p.get("id")}: {k}에 출처 없는 숫자 {x}' for x in numfill.bare_numbers(h[k])]
    for j, t in enumerate(h['body'], 1):
        todo += [f'{p.get("id")}: 본문 {j}문단에 출처 없는 숫자 {x}' for x in numfill.bare_numbers(t)]
    todo += [f'{p.get("id")}: 출처의 발행 시각 없음 {s["name"]}' for s in h['src'] if not s['at']]
    first = next((n.get('name') for n in nums if n.get('name')), '이 기사 아래 목록')
    card = {'event_id': cid, 'type': 'news', 'src': [{'name': first}] + [dict(s, grade='A') for s in h['src']],
            'nums': [{'v': str(n['v']), 'u': n.get('unit') or '', 'what': n.get('what') or '', 'date': date_of(n.get('asof'), ed), 'src': n.get('name') or first} for n in nums]}
    c = p.get('claim') or {}
    claim = {'article': rank, 'id': p.get('id'), 'claim': c.get('text'), 'check_on': c.get('check_on'), 'p': c.get('p'), 'wrong_if': c.get('wrong_if') or p.get('wrong_if'), 'why_us': p.get('why_us')}
    return h, card, claim, todo


def seat(picked, ed, swap=()):
    main = sorted((p for p in picked if not p.get('spare')), key=lambda p: p['rank'])
    spare = sorted((p for p in picked if p.get('spare')), key=lambda p: p['rank'])
    for r in swap:
        if not spare:
            raise SystemExit('갈아 끼울 예비 글이 없음')
        main = [spare.pop(0) if p['rank'] == r else p for p in main]
    return [article(p, i, ed) for i, p in enumerate(main, 1)]


def jload(p, d):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else d


def jsave(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


def put(path, ed, swap=(), root=ROOT):
    got = seat(json.load(open(path, encoding='utf-8')), ed, swap)
    b = os.path.join(root, 'core', 'brief')
    fp, ap = os.path.join(b, 'hold', ed, 'front.json'), os.path.join(b, 'asks', f'{ed}.json')
    front, asks = jload(fp, {'plan': 'b'}), jload(ap, {'ed': ed, 'cards': []})
    front['hot'] = [g[0] for g in got]
    asks['cards'] = [c for c in asks['cards'] if not re.search(r':a\d+$', c.get('event_id', ''))] + [g[1] for g in got]
    jsave(fp, front)
    jsave(ap, asks)
    jsave(os.path.join(b, 'verify', f'{ed}-claims.json'), {'ed': ed, 'claims': [g[2] for g in got]})
    todo = [t for g in got for t in g[3]]
    print(f'{len(got)}편을 앉힘. 손볼 것 {len(todo)}')
    print('\n'.join('  ' + t for t in todo))
    return todo


def selftest():
    import tempfile
    n = [{'v': '15', 'unit': '%', 'what': '올해', 'asof': '2026-12-28', 'name': '로이터', 'url': 'https://a.b/1'},
         {'v': '5', 'unit': '%', 'what': '작년', 'asof': '2025-12-31', 'name': '블룸버그', 'url': 'https://a.b/2'}]
    p = {'id': 'x', 'rank': 1, 'spare': False, 'title': '비중이 15%로 늘었다', 'line': '작년에는 5%였다.', 'concl': '늘었다.', 'body': ['5%에서 15%로 늘고 25%는 아니다.', '나', '다'],
         'wrong_if': '비중이 5% 아래면 틀렸다.', 'next': {'date': '1/8', 'what': '비중', 'text': '비중을 본다.'}, 'nums': n, 'src': [{'what': '기사', 'url': 'https://a.b/1'}, {'what': '콜', 'url': 'call:MU'}],
         'claim': {'text': '는다', 'check_on': '2027-01-08', 'p': 0.6}, 'why_us': '직접 셈', 'notes': []}
    h, c, cl, todo = article(p, 1, '2026-12-30')
    assert h['title'] == '비중이 ⟦card:cl:2026-12-30:a1#1⟧로 늘었다', h['title']
    assert h['body'][0].count('⟦') == 2 and '25%' in h['body'][0] and any('25%' in t for t in todo), (h['body'], todo)
    assert [x['src'] for x in c['nums']] == ['로이터', '블룸버그'] and [x['date'] for x in c['nums']] == ['2026-12-28', '']
    assert any('웹이 아님' in t for t in todo) and cl['p'] == 0.6 and len(h['figs'][0]['rows']) == 2
    got, err = numfill.resolve('card:cl:2026-12-30:a1#2', '2026-12-30', numfill.card_index([c]))
    assert not err and got['d'] == '5%' and got['src'] == '블룸버그', (got, err)
    s = dict(p, id='y', rank=5, spare=True)
    assert [g[2]['id'] for g in seat([p, s], '2026-12-30')] == ['x'] and [g[2]['id'] for g in seat([p, s], '2026-12-30', (1,))] == ['y']
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'p.json')
        json.dump([p, s], open(f, 'w'))
        os.makedirs(os.path.join(d, 'core/brief/hold/2026-12-30'))
        json.dump({'plan': 'b', 'summary': '총평'}, open(os.path.join(d, 'core/brief/hold/2026-12-30/front.json'), 'w'))
        put(f, '2026-12-30', root=d)
        put(f, '2026-12-30', root=d)
        a = json.load(open(os.path.join(d, 'core/brief/asks/2026-12-30.json')))
        assert json.load(open(os.path.join(d, 'core/brief/hold/2026-12-30/front.json')))['summary'] == '총평' and len(a['cards']) == 1
    print('seat 시험 통과')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] != ['put']:
        selftest()
    else:
        ed = a[a.index('--date') + 1]
        put(a[1], ed, tuple(int(a[i + 1]) for i, x in enumerate(a) if x == '--swap'))
