#!/usr/bin/env python3
"""한국 갈래마다 많이 뽑힌 쪽이 실제로 어떤 값을 쓰는지 적는다(가운데값과 가운데 절반의 범위, 평범한 쪽의 가운데값, 짝에서 뽑힌 쪽이 큰 몫).
  python3 한국값.py --set 갈래이름=폴더[:목록에서 고를 정규식] ... --face face.jsonl --tcol 폴더 --out 한국값.json
폴더에는 목록.jsonl, 값.jsonl, 더값.jsonl이 있다. 짝이 없는 폴더(뱅크 작품)는 뽑힌 쪽만 적는다"""
import argparse, collections, json, os, re
import numpy as np

HUE = ((8, '분홍'), (38, '빨강'), (72, '주황·갈색'), (112, '노랑'), (165, '초록'), (215, '청록'), (275, '파랑'), (322, '보라'), (361, '분홍'))
rd = lambda p: [json.loads(x) for x in open(p, encoding='utf-8')] if os.path.exists(p) else []


def name(p):
    """palette 한 칸의 색 이름. 옅은 색은 무채색으로 본다"""
    if p['L'] < .27 or (p['C'] < .045 and p['L'] < .33): return '검정'
    if p['C'] < .045 or p['H'] is None: return '흰색' if p['L'] > .88 else '회색'
    return next(n for t, n in HUE if p['H'] < t)


def feats(v, f):
    g = v.get; P = g('palette') or []; o = {k: g(k) for k in '''color_1 color_2 color_3 color_n hue_n C_mean C_p95 vivid gray dark light warm cool accent hue_gap L_mean L_sd squint bg_L bg_C text_max text_ratio text_sizes text_n text_area text_x text_y
        text_contrast title_clutter title_weight weight_range line_gap title_w title_on_subj title_tall title_tilt empty empty_big m_left m_top m_bottom subj_area subj_x subj_y subj_third subj_n subj_clear subj_dE sym_lr edge focus flat grain soft line_h line_v line_diag line_other el_rect el_round el_circle el_repeat'''.split()}
    a = collections.Counter()
    for p in P: a[name(p)] += p['area']
    s = sum(a.values()) or 1; o['색'] = {k: x / s for k, x in a.items()}; o['으뜸색'] = name(P[0]) if P else None
    c = [(n, x) for n, x in a.most_common() if n not in ('흰색', '회색', '검정') and x > .03]; o['두 유채색'] = '+'.join(sorted(n for n, _ in c[:2])) if len(c) > 1 else ('한 색' if c else '무채색')
    if not g('text_n'):
        for k in ('text_max', 'text_sizes', 'text_area'): o[k] = None
    if g('text_align'): o['정렬'] = max(v['text_align'], key=v['text_align'].get)
    if f and f[0] is not None: o['face_n'] = f[0]; o['face_a'] = f[1] if f[0] else None
    if o['subj_area'] is not None and o['subj_area'] < .002:
        for k in ('subj_area', 'subj_x', 'subj_y', 'subj_third', 'subj_n', 'subj_clear', 'subj_dE'): o[k] = None
    return o


def table(rows, y):
    """rows: [(side, pair, feats)]"""
    o = {}; S = [r for r in rows if r[0] == y]
    for k in dict.fromkeys(k for r in S for k in r[2]):
        x = [r[2].get(k) for r in S]; x = [t for t in x if t is not None]
        if not x: continue
        if isinstance(x[0], dict): o[k] = {n: float(np.mean([t.get(n, 0) for t in x])) for n in ('흰색', '회색', '검정', *dict.fromkeys(n for _, n in HUE))}
        elif isinstance(x[0], str): o[k] = {n: c / len(x) for n, c in collections.Counter(x).most_common(12)}
        else: o[k] = [float(t) for t in np.percentile(x, (50, 25, 75))] + [len(x), float(np.mean(x))]
    return o


def main(a):
    F = {(x[0], x[1]): x[2:] for p in a.face for x in rd(p)}; O = {}
    for s in a.set:
        nm, d = s.split('=', 1); d, _, rx = d.partition(':'); M = {v['id']: v for v in rd(d + '/더값.jsonl')}; V = {v['id']: {**v, **M[v['id']]} for v in rd(d + '/값.jsonl') if 'error' not in v and v['id'] in M}
        T = {r['id']: r for r in rd(f"{a.tcol}/{nm}.jsonl")}; b = os.path.basename(d); L = [q for q in rd(d + '/목록.jsonl') if q['id'] in V and (not rx or re.search(rx, '|'.join(str(q.get(k)) for k in ('id', 'group', 'info', 'zone'))))]
        R = []
        for q in L:
            f = feats(V[q['id']], F.get((b, q['id']))); t = T.get(q['id'])
            if t: f['제목색'] = t['t']; f['제목 바탕색'] = t['b']; f['제목 짝'] = t['t'] + ' 글자, ' + t['b'] + ' 바탕'
            R.append((q.get('side', '인기'), q.get('pair'), f))
        P = collections.defaultdict(dict)
        for y, p, f in R: P[p][y] = f
        P = [p for p in P.values() if len(p) == 2] if R and R[0][1] else []
        if P: R = [(y, 0, f) for p in P for y, f in p.items()]
        if not R: print('없음', nm); continue
        o = O[nm] = {'n': len(P) or len(R), '뽑힌': table(R, '인기')}
        if P:
            o['평범'] = table(R, '평범'); o['몫'] = {}
            for k, x in o['뽑힌'].items():
                if isinstance(x, list):
                    z = [(p['인기'][k], p['평범'][k]) for p in P if p['인기'].get(k) is not None and p['평범'].get(k) is not None]; w = sum(i > j for i, j in z); l = sum(i < j for i, j in z); o['몫'][k] = [(w + .5 * (len(z) - w - l)) / len(z), len(z), abs(w - l) / max(1, w + l) ** .5] if z else None
        print(nm, o['n'])
    json.dump(O, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('--set', nargs='+', required=True); p.add_argument('--face', nargs='*', default=[]); p.add_argument('--tcol', default=''); p.add_argument('--out', required=True); main(p.parse_args())
