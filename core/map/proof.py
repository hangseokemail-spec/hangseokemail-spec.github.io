#!/usr/bin/env python3
"""노선도 설명의 줄마다 붙은 근거. AI를 부르지 않는다.

설명 한 줄이 기대는 코드 한 줄을 장부 finance-map/proof.json에 적어 두고({칸: {설명 글: {p: 파일, q: 코드 글}}}),
만들기(build.py)가 돌 때마다 그 글이 아직 파일에 있는지 본다. 없으면 그 설명이 틀렸을 수 있으므로 일감이 된다.

  python3 core/map/proof.py --ledger <장부> [--hub .] [--repo top100=<폴더>]     # 근거가 사라진 줄과 근거 없는 줄 세기. 사라진 것이 있으면 끝 코드 1"""
import argparse, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

squash = lambda s: re.sub(r'\s+', ' ', str(s)).strip()   # noqa: E731


def lines(n):
    """설명의 (자리, 글). split은 이름표라 뺀다"""
    if n.get('one'):
        yield 'one', n['one']
    j = n.get('judge') or []
    for k, t in enumerate(j if isinstance(j, list) else []):
        yield 'judge.%d' % k, t
    for a, g in enumerate(n.get('calc') or []):
        for b, t in enumerate(g[1]):
            yield 'calc.%d.1.%d' % (a, b), t
    for a, w in enumerate(n.get('weak') or []):
        for b, t in enumerate(w[:2]):
            yield 'weak.%d.%d' % (a, b), t


def here(src, x):
    """근거가 아직 파일에 있는가. 저장소를 볼 수 없으면 None(모름)"""
    t = src.text(x['p'])
    if t is None:   # 저장소는 있는데 파일만 없으면 지워진 것
        root = src.roots.get(x['p'].split(':')[0] if re.match(r'^\w+:', x['p']) else 'hub')
        return False if root and os.path.isdir(root) else None
    return x['q'] in squash(t)


def gone(n, proof, src):
    """근거가 코드에서 사라진 줄 [{path, text, p, q}]"""
    pr = (proof or {}).get(n['id']) or {}
    return [dict(path=k, text=t, p=pr[t]['p'], q=pr[t]['q']) for k, t in lines(n) if t in pr and here(src, pr[t]) is False]


def bare(n, proof):
    """근거를 아직 붙이지 못한 줄"""
    pr = (proof or {}).get(n['id']) or {}
    return [dict(path=k, text=t) for k, t in lines(n) if t not in pr]


def runs(n, jobs):
    """이 칸의 서버 작업이 지금 켜졌는지. 원본에는 [작업 이름, 하는 일, 켤 예정인가]만 적고 상태는 늘 작업표에서 읽는다"""
    on = {j['name']: j.get('enabled', True) for j in jobs}
    return [dict(job=r[0], what=r[1], st='켜짐' if on[r[0]] else '준비됨' if len(r) > 2 and r[2] else '쉼') for r in n.get('run') or [] if r[0] in on]


def tidy(n, pr):
    """지금 설명에 남은 줄의 근거만"""
    now = {t for _, t in lines(n)}
    return {t: x for t, x in (pr or {}).items() if t in now}


def main():
    import build as B
    a = argparse.ArgumentParser()
    a.add_argument('--ledger', required=True); a.add_argument('--hub', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); a.add_argument('--repo', action='append', default=[])
    a = a.parse_args()
    base = os.path.join(a.ledger, 'finance-map')
    m, pr = B.load(os.path.join(base, 'map.json')), B.load(os.path.join(base, 'proof.json'), {})
    src, bad = B.Src({'hub': a.hub, 'ledger': a.ledger, **dict(x.split('=', 1) for x in a.repo)}), 0
    for n in m['nodes']:
        if n['id'] in pr:
            g = gone(n, pr, src); bad += len(g)
            print(n['id'], '줄', len(list(lines(n))), '근거 사라짐', len(g), '근거 없음', len(bare(n, pr)))
            for x in g:
                print('  ', x['path'], x['p'])   # 글은 비공개라 자리만
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
