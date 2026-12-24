#!/usr/bin/env python3
"""t9 (a) AVA 점수표 25만 장: 분포, 사람끼리의 어긋남, 주제별 차이. AVA.txt와 tags.txt만 쓴다.
t9-ava-scores.py <AVA.txt> <tags.txt> <나갈 json>"""
import sys, json, re, numpy as np, pandas as pd
a, tg, out = sys.argv[1:]
d = pd.read_csv(a, sep=' ', header=None, names=['i', 'id'] + [f's{k}' for k in range(1, 11)] + ['t1', 't2', 'ch'])
T = {int(m[1]): m[2].strip() for m in (re.match(r'(\d+)\s+(.*)', l) for l in open(tg)) if m}
V = d[[f's{k}' for k in range(1, 11)]].to_numpy(float); n = V.sum(1); k = np.arange(1, 11)
d['n'] = n; d['m'] = V @ k / n; d['sd'] = np.sqrt((V @ (k ** 2) / n - d.m ** 2) * n / (n - 1))
d = d[d.n >= 50].copy(); V = V[d.index]; P = V / V.sum(1, keepdims=True)
R = {'그림': len(d), '표 모두': int(V.sum()), '한 장에 준 사람 중앙값': float(d.n.median())}
q = [.01, .1, .25, .5, .75, .9, .99]
R['평균 점수 분위(1,10,25,50,75,90,99%)'] = d.m.quantile(q).round(2).tolist(); R['평균 점수의 평균과 표준편차'] = [round(d.m.mean(), 3), round(d.m.std(), 3)]
R['사람끼리 표준편차 분위'] = d.sd.quantile(q).round(2).tolist()
wv = (d.sd ** 2).mean(); bv = d.m.var() - (d.sd ** 2 / d.n).mean()
R['점수 흩어짐 가운데 그림 몫(한 사람이 한 장에 준 점수)'] = round(bv / (bv + wv), 3)
R['100명 평균의 믿을 만함'] = round(bv / (bv + wv / 100), 3)
# 한 사람이 두 장 가운데 더 좋다고 할 확률: 상위10% 그림과 하위10% 그림, 이웃한 그림
def win(p, q2):
    c = np.cumsum(q2) - q2; return float((p * c).sum() + .5 * (p * q2).sum())
o = d.m.to_numpy().argsort(); N = len(o); mp = lambda x, y: P[o[int(N * x):int(N * y)]].mean(0)
R['아무나 한 사람이 상위 10%를 하위 10%보다 높게 줄 확률'] = round(win(mp(.9, 1), mp(0, .1)), 3)
R['위 1/4을 아래 1/4보다 높게 줄 확률'] = round(win(mp(.75, 1), mp(0, .25)), 3)
R['상위 10% 그림에 5점 아래를 준 몫'] = round(mp(.9, 1)[:4].sum(), 3); R['하위 10% 그림에 7점 위를 준 몫'] = round(mp(0, .1)[6:].sum(), 3)
b = pd.cut(d.m, [0, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 10]); R['평균 구간별 어긋남'] = {str(i): [int(g.size), round(g.mean(), 3)] for i, g in d.groupby(b, observed=True).sd}
c = np.polyfit(d.m, d.sd, 3); d['ex'] = d.sd - np.polyval(c, d.m)
R['어긋남을 평균 점수로 맞힌 R2'] = round(1 - d.ex.var() / d.sd.var(), 3)
half = (pd.util.hash_array(d.id.astype(str).to_numpy(object)) % 2).astype(int); d['half'] = half
rows = []
for t, name in T.items():
    s = d[(d.t1 == t) | (d.t2 == t)]
    if len(s) < 500: continue
    cm = s.groupby('ch').m.mean(); r = {'주제': name, 'n': len(s), '공모 수': int(cm.size), '평균': round(s.m.mean(), 3),
         'A': round(s[s.half == 0].m.mean(), 3), 'B': round(s[s.half == 1].m.mean(), 3), '어긋남': round(s.sd.mean(), 3), '점수 맞춘 어긋남': round(s.ex.mean(), 3), 'A어긋남': round(s[s.half == 0].ex.mean(), 3), 'B어긋남': round(s[s.half == 1].ex.mean(), 3)}
    rng = np.random.default_rng(1); ch = s.groupby('ch').agg(a=('m', 'sum'), c=('m', 'size'), e=('ex', 'sum')).to_numpy(); bs = [ch[rng.integers(0, len(ch), len(ch))].sum(0) for _ in range(400)]; bs = np.array(bs)
    r['평균 구간(공모 묶음)'] = np.quantile(bs[:, 0] / bs[:, 1], [.025, .975]).round(3).tolist(); r['맞춘 어긋남 구간'] = np.quantile(bs[:, 2] / bs[:, 1], [.025, .975]).round(3).tolist()
    # 같은 공모 안에서 그 주제가 붙은 것과 아닌 것의 차이
    z = d[d.ch.isin(s.ch.unique())]; is_ = (z.t1 == t) | (z.t2 == t); dm = z.m - z.groupby('ch').m.transform('mean'); g = is_.groupby(z.ch).transform('mean'); x = is_ - g
    r['같은 공모 안 차이'] = round(float((x * dm).sum() / (x * x).sum()), 3); rows.append(r)
R['주제'] = sorted(rows, key=lambda r: -r['평균'])
v = d.groupby('t1'); tot = d.m.var(); ok = d[d.t1 > 0]
R['점수 차이 가운데 주제(첫 꼬리표) 몫'] = round(float((ok.groupby('t1').m.transform('mean')).var() / ok.m.var()), 4)
R['점수 차이 가운데 공모 몫'] = round(float((d.groupby('ch').m.transform('mean')).var() / tot), 4)
# 가장 갈리는 그림의 모양: 어긋남 상위 1%
top = d.nlargest(len(d) // 100, 'ex'); R['가장 갈리는 1%'] = {'점수 나눔(1~10)': P[d.index.get_indexer(top.index)].mean(0).round(3).tolist(), '전체 나눔': P.mean(0).round(3).tolist(),
  '주제별 배수(위에서 열)': ((top.t1.value_counts(normalize=True) / d.t1.value_counts(normalize=True)).loc[lambda x: x.index.map(lambda i: i > 0 and (d.t1 == i).sum() > 1500)].sort_values(ascending=False).head(10).rename(index=T).round(2)).to_dict()}
json.dump(R, open(out, 'w'), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in R.items() if k != '주제'}, ensure_ascii=False, indent=0)); print(pd.DataFrame(rows).sort_values('평균', ascending=False).to_string())
