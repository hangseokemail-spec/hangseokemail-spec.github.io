#!/usr/bin/env python3
"""순위판의 필자 가리기, 순위 합치기, 원고 만들기(12/29 석스님 10:19 "아스트라, 오퍼스가 1번만 하면 되잖아", 10:20 "순위 정하면서 윤문도 같이").

아스트라 한 번(순위, 숫자와 시각 대조), 오퍼스 한 번(순위, 윤문). 하루 총평은 12/30 호부터 없다(12/30 20:10 석스님 "걍 빼"). 나머지는 이 코드가 한다. 셋째 심사는 없다.
    python3 core/brief/tools/rank4.py blind <글.json> <낼 폴더>
        글.json = [{"writer", "desk"(sheet4.DESKS의 자리), "beat", "when", "us", "keys", "guess", "title", "what", "why", "watch", "body", "main", "src", "big", "fig"}]
        →  심사자료.txt(필자 없음, 순서 섞음, 출처 있음)와 짝.json
    python3 core/brief/tools/rank4.py front <심사 폴더> <판 날짜> <낼 front.json>
        폴더 안의 글.json, 짝.json, 아스트라.json, 오퍼스.json, 고침.json을 읽어 원고를 만든다
        아스트라.json = {"rank": ["다", …], "same": [["가","사"]], "wrong": [{"id","said","right","url"}], "unknown": […], "late": ["라"], "cut": {"마": "이유"}}
        오퍼스.json   = {"rank", "same", "edit": {"가": {"title","what","why","watch","body","big","fig"}}, "cut": {}}
        cut은 "미국 주식 투자자가 왜 이 글을 봐야 하나"에 설득되지 않은 글. 한쪽만 적어도 순위와 상관없이 싣지 않는다(12/29 13:19 석스님)
        고침.json     = {"wrong": ["0번 지적을 어떻게 했는지", …], "unknown": ["…"], "put": [{"id": "가", "from": "…", "to": "…"}], "drop": {"라": "이유"}, "src": {"가": [{"name","url","at"}]}}
        실을 글의 지적(wrong, unknown)마다 어떻게 했는지 한 줄이 있어야 '대조함' 표시를 넣는다. 윤문에서 숫자가 바뀐 글이 있으면 멈춘다
    python3 core/brief/tools/rank4.py selftest
글과 결과는 공개 저장소 밖(/mnt/project-files/brief/<판>/)에 둔다. 싣지 않은 소재는 공개하지 않는다.
"""
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet4 as S4  # noqa: E402

NAMES = '가나다라마바사아자차카타파하'


def blind(items, seed=None):
    order = list(range(len(items)))
    random.Random(seed).shuffle(order)
    pair = {NAMES[k]: {'writer': items[i]['writer'], 'title': items[i]['title'], 'i': i} for k, i in enumerate(order)}
    out = []
    for k, i in enumerate(order):
        x = items[i]
        m = x.get('main') or {}
        src = '\n'.join(f"- {(q.get('name') or '')[:60]} {q.get('url') or ''} {q.get('at') or ''}" for q in x.get('src') or [])
        out.append(f"## [{NAMES[k]}] {x['title']}\n무슨 일: {x.get('what')}\n왜 봐야 하나: {x.get('why')}\n회사: {json.dumps(x.get('us'), ensure_ascii=False)}\n예측: {json.dumps(x.get('guess'), ensure_ascii=False)}\n볼 것: {x.get('watch')}\n큰 숫자: {json.dumps(x.get('big'), ensure_ascii=False)}\n"
                   f"그림 자료: {json.dumps(x.get('fig') or x.get('figure'), ensure_ascii=False)}\n중심 사실: {m.get('fact')} ({m.get('at')})\n중심 출처: {m.get('name')} {m.get('url')}\n출처:\n{src}\n\n{x['body'].strip()}"
                   + (f"\n\n견준 과거(화면에 안 나옴, past): {json.dumps(x['past'], ensure_ascii=False)}" if x.get('past') else ''))
    return '\n\n'.join(out) + '\n', pair


def both(p, q):
    """두 심사가 모두 겹친다고 본 글끼리만 묶는다. 한쪽만 겹친다고 본 것은 남긴다"""
    link = lambda gs: {frozenset((x, y)) for g in gs or [] for x in g for y in g if x != y}  # noqa: E731
    out = []
    for e in sorted(map(sorted, link(p) & link(q))):
        hit = [g for g in out if g & set(e)]
        for g in hit:
            out.remove(g)
        out.append(set(e).union(*hit))
    return [sorted(g) for g in out]


def merge(pair, j, top=8, drop=()):
    a, b, ids = j['a'], j['b'], sorted(pair)
    for w, r in (('a', a), ('b', b)):
        if sorted(r) != ids:
            raise SystemExit(f'심사 {w}에 빠지거나 겹친 글이 있음: {sorted(set(ids) ^ set(r)) or r}')
    ids = [k for k in ids if k not in drop]
    a, b = ([k for k in r if k in ids] for r in (a, b))
    score = {k: a.index(k) + b.index(k) + 2 for k in ids}
    best = {k: min(a.index(k), b.index(k)) for k in ids}
    also = {k: 1 for k in ids}
    if not ids:
        raise SystemExit('실을 글이 하나도 남지 않음(모두 cut이나 late). 날마다.md 「넷이 안 될 때」대로 채운다')
    first = min(ids, key=lambda k: (score[k], best[k], k))
    for g in j.get('same') or []:
        g = sorted((k for k in g if k in score), key=lambda k: (score[k], best[k], k))
        if len(g) < 2:
            continue
        who = {pair[k]['writer'] for k in g}
        also[g[0]] = len(who)
        for k in g[1:]:
            score.pop(k)
        if len(who) > 1 and g[0] != first:
            score[g[0]] = max(score[g[0]] - 2, score[first] + .5)   # 두 심사에서 한 칸씩 오른 셈
    out = sorted(score, key=lambda k: (score[k], best[k], k))[:top]
    return [{'rank': i + 1, 'id': k, 'writer': pair[k]['writer'], 'title': pair[k]['title'], 'also': also[k], 'score': score[k]} for i, k in enumerate(out)]


nums = lambda t: {x.replace(',', '') for x in re.findall(r'\d[\d,]*(?:\.\d+)?', t or '')}  # noqa: E731


def build(items, pair, A, B, F, ed):
    order = merge(pair, {'a': A['rank'], 'b': B['rank'], 'same': both(A.get('same'), B.get('same'))}, drop=set(F.get('drop') or {}) | set(A.get('late') or []) | set(A.get('cut') or {}) | set(B.get('cut') or {}))
    ids = {x['id'] for x in order}
    stop = []
    for k in ('wrong', 'unknown'):
        for n, w in enumerate(A.get(k) or []):
            did = F.get(k) or []
            if w.get('id') in ids and not (n < len(did) and did[n]):
                stop.append(f"{k} {n}번 [{w['id']}] {w.get('said')} → {w.get('right') or '확인 못 함'}: 어떻게 했는지 고침.json에 없음")
    used = set()

    def put(k, v):
        t = json.dumps(v, ensure_ascii=False)
        for n, q in enumerate(F.get('put') or []):
            if q['id'] == k and q['from'] in t:
                t = t.replace(q['from'], q['to'])
                used.add(n)
        return json.loads(t)
    hot = []
    for o in order:
        x = items[pair[o['id']]['i']]
        e = {**{k: x.get(k) for k in ('title', 'what', 'why', 'watch', 'body', 'big', 'fig')}, **(B.get('edit') or {}).get(o['id'], {})}   # 오퍼스는 바꾼 칸만 적는다(12/30부터 문장은 아스트라가 교열)
        new = nums(e['body']) - nums(json.dumps(x, ensure_ascii=False))
        if new:
            stop.append(f"[{o['id']}] 윤문에서 새로 생긴 숫자 {sorted(new)}")
        e = put(o['id'], e)
        h = {'rank': o['rank'], **{k: e[k] for k in ('title', 'what', 'why', 'watch')}, 'text': [t.strip() for t in e['body'].split('\n\n') if t.strip()], 'writer': o['writer'], 'also': o['also'],
             'main': put(o['id'], x['main']), 'src': (F.get('src') or {}).get(o['id']) or x['src'], 'checked': {'at': ed, 'by': A.get('by') or '아스트라', 'bad': 0}, 'big': e['big']}
        h['beat'] = S4.byline(x.get('desk') or f"{o['writer']}1", x.get('beat') or '')['beat']   # 기자 이름은 글.json과 장부에만 둔다
        for q in ('when', 'us', 'keys', 'guess'):
            v = e.get(q) or put(o['id'], x.get(q))
            if v:
                h[q] = v
        if e.get('fig'):
            h['fig'] = e['fig']
        stop += [f"[{o['id']}] {w}" for w in S4.companies(h)]
        hot.append(h)
    stop += [f"고침 {n}번이 아무 글에도 맞지 않음: {q['from']}" for n, q in enumerate(F.get('put') or []) if n not in used and q['id'] in ids]
    if stop:
        raise SystemExit('\n'.join(stop))
    return {'summary': hot[0]['what'], 'meaning': {'line': hot[0]['title']}, 'hot': hot}, order


def selftest():
    items = [{'writer': w, 'title': f't{i}', 'body': f'b{i}'} for i, w in enumerate(['오퍼스', '아스트라', '네온', '피클'])]
    t, p = blind(items, 1)
    assert len(p) == 4 and not any(x['writer'] in t for x in items) and {v['title'] for v in p.values()} == {'t0', 't1', 't2', 't3'}
    q = {k: {'writer': w, 'title': k} for k, w in zip('가나다라', ['오퍼스', '아스트라', '네온', '피클'])}
    r = merge(q, {'a': list('가나다라'), 'b': list('가나다라'), 'same': [['다', '라']]})
    assert [x['id'] for x in r] == ['가', '나', '다'] and r[2]['also'] == 2, r
    r = merge(q, {'a': list('가나다라'), 'b': list('가나다라'), 'same': [['나', '라']]})
    assert r[0]['id'] == '가' and r[1]['id'] == '나'   # 겹침만으로 1위가 되지 않는다
    try:
        merge(q, {'a': list('가나다'), 'b': list('가나다라')})
        raise AssertionError
    except SystemExit:
        pass
    assert both([['가', '나', '다'], ['라', '마']], [['나', '다'], ['라', '바']]) == [['나', '다']]
    its = [{'writer': w, 'title': f't{i}', 'body': '1,000대, 가나(MP) 2026.12.28\n\n둘째', 'src': [], 'main': {}, 'when': '2026.12.28', 'keys': [{'at': '01.10', 't': '가'}] * 2, 'us': [{'name': '가나', 't': 'MP', 'way': '유리', 'why': '판다.'}]} for i, w in enumerate(['오퍼스', '아스트라'])]
    t, p = blind(its, 1)
    e = {'title': 'x', 'what': 'x', 'why': 'x', 'watch': 'x', 'big': None, 'fig': None, 'body': '1000대, 가나(MP) 2026.12.28\n\n둘째'}
    A = {'rank': ['가', '나'], 'wrong': [{'id': '가', 'said': '둘째', 'right': '셋째'}]}
    B = {'rank': ['가', '나'], 'edit': {'가': e, '나': e}}
    f, _ = build(its, p, A, B, {'wrong': ['고침'], 'put': [{'id': '가', 'from': '둘째', 'to': '셋째'}]}, '2026-12-29')
    assert f['hot'][0]['text'] == ['1000대, 가나(MP) 2026.12.28', '셋째'] and f['hot'][1]['text'][1] == '둘째'
    assert len(build(its, p, dict(A, wrong=[], cut={'나': '미국 회사가 없다'}), B, {}, '2026-12-29')[0]['hot']) == 1
    for bad in ({}, {'wrong': ['고침'], 'put': [{'id': '가', 'from': '없는 말', 'to': '셋째'}]}):
        try:
            build(its, p, A, B, bad, '2026-12-29')
            raise AssertionError
        except SystemExit:
            pass
    try:
        build(its, p, dict(A, wrong=[], cut={'가': 'x', '나': 'x'}), {'rank': ['가', '나']}, {}, '2026-12-29')
        raise AssertionError
    except SystemExit as x:
        assert '남지 않음' in str(x)
    print('rank4 시험 통과')
    return 0


def main():
    c = sys.argv[1:]
    rd = lambda f: json.load(open(f, encoding='utf-8'))  # noqa: E731
    if c[:1] == ['blind'] and len(c) == 3:
        t, p = blind(rd(c[1]))
        os.makedirs(c[2], exist_ok=True)
        open(os.path.join(c[2], '심사자료.txt'), 'w', encoding='utf-8').write(t)
        json.dump(p, open(os.path.join(c[2], '짝.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'{len(p)}편')
        return 0
    if c[:1] == ['front'] and len(c) == 4:
        q = lambda n: rd(os.path.join(c[1], n))  # noqa: E731
        fix = q('고침.json') if os.path.exists(os.path.join(c[1], '고침.json')) else {}
        has = lambda n: os.path.exists(os.path.join(c[1], n))  # noqa: E731
        if not has('아스트라.json'):
            raise SystemExit('아스트라.json이 없음. 숫자 대조 없이는 내지 않는다. 다른 AI(네온, 듀엣 B)에게 같은 물음을 주고 답에 "by":"네온"을 더해 이 이름으로 둔다')
        A = q('아스트라.json')
        B = q('오퍼스.json') if has('오퍼스.json') else {'rank': A['rank']}   # 듀엣 B가 늦으면 아스트라 심사 하나로 낸다. 문장은 어차피 아스트라가 교열한다
        if not has('오퍼스.json'):
            print('오퍼스.json이 없어 아스트라 심사 하나로 냄')
        f, order = build(q('글.json'), q('짝.json'), A, B, fix, c[2])
        json.dump({'layout': 4, 'edition': c[2], 'front': f}, open(c[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        for o in order:
            print(o['rank'], f"[{o['id']}]", o['writer'], o['title'], f"점수 {o['score']}", f"함께 고른 AI {o['also']}")
        return 0
    if c[:1] == ['selftest']:
        return selftest()
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main())
