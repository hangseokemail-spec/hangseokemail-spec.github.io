#!/usr/bin/env python3
"""화면(성적표 → 진화)이 읽는 book.json을 만든다. 경쟁장 결과 + frozen.json + opened.json + changes.json(바뀐 기록, 손으로 한 줄씩)."""
import glob
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('BT_OUT', 'out')

def load(pat):
    return [json.load(open(p, encoding='utf-8')) for p in sorted(glob.glob(os.path.join(OUT, pat)))]


def chain(cid):
    """대표 도전자의 조상을 거슬러 올라간다."""
    seed, i = map(int, str(cid).split('-'))
    L = {}
    for line in open(os.path.join(OUT, f'real_map_{seed}.lineage.jsonl'), encoding='utf-8'):
        x = json.loads(line)
        L[x['id']] = x
    out = []
    while i in L:
        out.append(dict(gen=L[i]['gen'], how=L[i]['how'], fit=round(L[i]['fit'], 2), size=len(L[i]['g']['terms']) + len(L[i]['g']['gate'])))
        i = L[i]['parent']
    out, best = out[::-1], []
    for x in out:                                                                    # 그때까지의 조상보다 나아진 대만 남긴다
        if not best or x['fit'] > best[-1]['fit']:
            best.append(x)
    return dict(depth=len(out), steps=best)


def main():
    arms = {}
    for k, n in (('map', '자리마다 살려 다양성을 지킨 진화'), ('mut', '센 것만 남기고 변이'), ('cross', '센 것만 남기고 변이와 교차'), ('rand', '선택 없이 무작위')):
        r = load(f'real_{k}_*.json')
        arms[k] = dict(name=n, skill=[round(x['skill'], 3) for x in r], ex=[round(float(np.mean(x['ex'])), 2) for x in r], drop=[round(float(np.mean(x['drop'])), 2) for x in r])
    A = load('A*_map_1.json')
    p = lambda k: round(float(np.median([(1 + sum(x[k] >= r[k] for x in A)) / (1 + len(A)) for r in load('real_map_*.json')])), 4)
    old = json.load(open(os.path.join(HERE, 'before.json'), encoding='utf-8'))                 # 앞선 판들에서 만든 규칙 수
    book = dict(tried=sum(x['evals'] for x in load('real_*.json')) + sum(x['evals'] for x in A) + sum(x['evals'] for x in load('sell_real_*.json')) + sum(x['tried'] for x in old), genes=len(json.load(open(os.path.join(OUT, 'real_map_1.json')))['names']),
                files=len(glob.glob(os.path.join(HERE, 'ind', '*.py'))), arms=arms, fake=dict(A=[round(x['skill'], 3) for x in A], pA=p('skill'), pSafe=p('safe')))
    for k in ('frozen', 'opened', 'changes'):
        f = os.path.join(HERE, k + '.json')
        if os.path.exists(f):
            book[k] = json.load(open(f, encoding='utf-8'))
    if 'frozen' in book:
        t = book['frozen']['team'][0]
        book['line'] = chain(t['id'])
        book['frozen'] = dict(at=book['frozen']['at'])
    if 'opened' in book:
        r = book['opened']['result']
        book['exam'] = [dict(name=n, ex=r[k]['year_ex'], crash=r[k]['crash'], years=r[k]['ex_folds'], alpha=r[k]['alpha'][0]) for n, k in (('도전자: 열 규칙 연합', '열 규칙 연합'), ('도전자: 예심 1등', '예심 1등'), ('지금 초록불 전체', '초록불 전체'), ('지금 점수 상위', '지금 챔피언'))]
        book['all'], book['sell'] = r['지금 챔피언']['crash_all'], {k: r['팔 때'][k] for k in ('gain', 'depth', 'gain_cash', 'depth_cash', 'trades')}
        del book['opened']
    json.dump(book, open(os.path.join(HERE, 'book.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print({k: v for k, v in book.items() if k not in ('changes', 'line')})


if __name__ == '__main__':
    main()
