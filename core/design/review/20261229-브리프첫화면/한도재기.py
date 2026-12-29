#!/usr/bin/env python3
"""front.json의 첫 화면 칸을 한도.json과 견줘 넘친 칸만 적는다.  python3 한도재기.py <front.json>  (넘친 칸이 있으면 1로 끝남)"""
import json, os, sys

L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '한도.json'), encoding='utf-8'))


def get(d, path):
    for k in path.split('.'):
        d = d.get(k) if isinstance(d, dict) else None
    return d.strip() if isinstance(d, str) else ''


def norm(f):
    """실제 원고의 칸 이름(editorial, big, watch)을 한도.json의 이름으로 맞춘다"""
    f, e = dict(f), f.get('editorial')
    if e and not f.get('wrap'):
        f['wrap'] = {'title': e.get('title') or '', 'text': ' '.join(e.get('text') or [])}
    f['hot'] = [{**h, 'num': h.get('num') or h.get('big'), 'look': h.get('look') or h.get('watch')} for h in f.get('hot') or []]
    return f


def check(doc):
    f, out = norm(doc.get('front', doc)), []
    def run(where, d, lim):
        for k, v in lim.items():
            n = len(get(d, k))
            if not n:
                out.append(f'{where} {k} 비어 있음')
            elif n > v['글자']:
                out.append(f'{where} {k} {n}자, 한도 {v["글자"]}자: {get(d, k)}')
    run('총평', f, L['총평'])
    for h in f.get('hot') or []:
        r = h.get('rank') or 0
        run(f'{r}위', h, L['1' if r == 1 else '2-4' if r <= 4 else '5-8'])
    return out


if __name__ == '__main__':
    bad = check(json.load(open(sys.argv[1], encoding='utf-8')))
    print('\n'.join(bad) or '넘친 칸 없음')
    sys.exit(1 if bad else 0)
