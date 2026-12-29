#!/usr/bin/env python3
"""순위판의 필자 가리기와 순위 합치기(12/29 석스님: 오퍼스 둘이 순위, 겹치면 하나만, 여러 AI가 고른 소재는 순위를 올림).

    python3 core/brief/tools/rank4.py blind <글.json> <낼 폴더>
        글.json = [{"writer": "아스트라", "title": "…", "body": "…"}]  →  눈가림.md(필자 없음, 순서 섞음)와 짝.json
    python3 core/brief/tools/rank4.py merge <짝.json> <심사.json>
        심사.json = {"a": ["다", "가", …], "b": [...], "same": [["가", "사"]]}   a와 b는 모든 글의 순서, same은 소재가 겹치는 묶음
        → 실을 순서(많으면 8편). 겹치면 앞선 하나만 남기고 한 칸 올린다. 겹쳤다는 까닭만으로 1위가 되지는 않는다
    python3 core/brief/tools/rank4.py selftest
글과 결과는 공개 저장소 밖(/mnt/project-files/brief/<판>/)에 둔다. 싣지 않은 소재는 공개하지 않는다.
"""
import json
import os
import random
import sys

NAMES = '가나다라마바사아자차카타파하'


def blind(items, seed=None):
    order = list(range(len(items)))
    random.Random(seed).shuffle(order)
    pair = {NAMES[k]: {'writer': items[i]['writer'], 'title': items[i]['title']} for k, i in enumerate(order)}
    text = '\n\n'.join(f"## [{NAMES[k]}] {items[i]['title']}\n\n{items[i]['body'].strip()}" for k, i in enumerate(order)) + '\n'
    return text, pair


def merge(pair, j, top=8):
    a, b, ids = j['a'], j['b'], sorted(pair)
    for w, r in (('a', a), ('b', b)):
        if sorted(r) != ids:
            raise SystemExit(f'심사 {w}에 빠지거나 겹친 글이 있음: {sorted(set(ids) ^ set(r)) or r}')
    score = {k: a.index(k) + b.index(k) + 2 for k in ids}
    best = {k: min(a.index(k), b.index(k)) for k in ids}
    also = {k: 1 for k in ids}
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
    print('rank4 시험 통과')
    return 0


def main():
    c = sys.argv[1:]
    rd = lambda f: json.load(open(f, encoding='utf-8'))  # noqa: E731
    if c[:1] == ['blind'] and len(c) == 3:
        t, p = blind(rd(c[1]))
        os.makedirs(c[2], exist_ok=True)
        open(os.path.join(c[2], '눈가림.md'), 'w', encoding='utf-8').write(t)
        json.dump(p, open(os.path.join(c[2], '짝.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'{len(p)}편')
        return 0
    if c[:1] == ['merge'] and len(c) == 3:
        print(json.dumps(merge(rd(c[1]), rd(c[2])), ensure_ascii=False, indent=1))
        return 0
    if c[:1] == ['selftest']:
        return selftest()
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main())
