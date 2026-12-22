"""성적표의 '추세 시험' 탭이 읽는 evo/trend.json을 만든다: opened.json(확인 시험) + early.json(변곡점의 빠르기)."""
import json
import os

import numpy as np

H = os.path.dirname(os.path.abspath(__file__))
load = lambda n: json.load(open(os.path.join(H, n), encoding='utf-8'))
O, E, F = load('opened.json'), load('early.json'), load('frozen.json')
r3 = lambda v: [round(float(x), 4) for x in v]
A, L = O['all'], O['last5']
D = [m['doors']['55일 신고가'] for m in E.values()]
out = dict(
    table=dict(said=F['table'], now=[r3(x) for x in O['table']['now']], events=O['table']['events'], within=O['table']['within'], cells=O['table']['cells'], worst=round(O['table']['worst'], 3)),
    line=dict(wins=A['넓은 선']['wins'], diff=r3(A['넓은 선']['diff'])), switch={k: A['스위치'][k] if k == 'wins' else r3(A['스위치'][k]) for k in ('wins', 'dd', 'cagr')},
    trim={k: A['덜기'][k] if k == 'wins' else r3(A['덜기'][k]) for k in ('wins', 'dd', 'cagr')},
    one=dict(all=r3(A['단순']['pick']), last5=r3(L['단순']['pick'])),
    team={k: r3(O[n]['연합']['best']) for k, n in dict(all='all', last5='last5', killed='killed', killed25='killed25', cost2='cost2', us5='us5').items()},
    early=dict(late=float(np.median([d['late'] for d in D])), gone=round(float(np.mean([d['gone'] for d in D])), 2), caught=round(float(np.mean([d['caught'] for d in D])), 2), up=round(float(np.mean([d['up_first'] for d in D])), 3), any=round(float(np.mean([m['any'] for m in E.values()])), 3)),
    markets={k: {w: {n: r3(R['per'][k][s][:2]) for n, s in dict(team='연합', any='연합무작위', index='지수').items()} for w, R in (('all', A), ('last5', L))} for k in A['per']})
with open(os.path.join(H, '..', 'evo', 'trend.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
print({k: out[k] for k in ('line', 'switch', 'trim', 'one', 'team', 'early')})
