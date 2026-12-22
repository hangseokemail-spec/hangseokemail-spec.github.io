#!/usr/bin/env python3
"""지표 자연선택 경쟁장. 규칙은 PROTOCOL.md.
  python3 arena.py scale                                                    적합도의 눈금 정하기(한 번)
  python3 arena.py breed --evals 30000 --plan "map:1-3,rand:1-3,map:1:A1-20"  번식과 예심(방법:씨[:가짜 세계 종류와 번호])
규칙(유전체) = dict(terms=[[유전자, 모양, 자리, 무게, 장세]], gate=[[유전자, 아래, 위]], q=[살 비율, 팔 비율])
유전자 번호 = 지표 × 2 (+1이면 문턱). 모양: 0 높을수록 1 낮을수록 2 가운데 3 문턱 위 4 문턱 아래. 장세: 0 늘 1 오름장 2 내림장"""
import argparse
import json
import os
import time
from multiprocessing import Pool

import numpy as np

import world as W
from lut import lut

QS = [(.04, .1), (.06, .15), (.1, .2), (.1, .3), (.15, .3), (.2, .4), (.05, .3), (.2, .3)]


def run(w, g, cost=W.COST, held=None):
    d = np.zeros((len(w.D), 7))
    ga = g['gate']
    W.live(w.G, w.sid, w.ptr, len(w.tick), w.R, w.bad, w.bull, w.fold, w.bench, w.base, w.mom, w.vol, w.group, np.array([t[0] for t in g['terms']], np.int64), lut(g['terms']).astype(np.float32),
           np.array([x[0] for x in ga], np.int64), np.array([x[1] for x in ga], np.int64), np.array([x[2] for x in ga], np.int64), g['q'][0], g['q'][1], cost, d, np.zeros(len(w.sid), np.bool_) if held is None else held)
    return d


def parts(d, fold, size):
    """적합도의 재료: 겹 IR의 가운데, 가장 나쁜 겹 IR(IR은 비용 한 배와 두 배의 평균), 급락 차이, 갈아탐, 크기"""
    s = np.stack([W.stats(d, fold, k) for k in range(fold.max() + 1)])
    d2 = d.copy()
    d2[:, 0] -= d[:, 3] * W.COST
    ir = (s[:, 1] + np.array([W.stats(d2, fold, k)[1] for k in range(len(s))])) / 2
    safe = min(-s[:, 2].mean(), .08)                                               # 급락이 8%포인트 덜하면 그 위는 더 쳐주지 않는다
    if safe > 0 and np.median(s[:, 0]) < 0:                                        # 움직이지 않는 종목만 골라 손해를 보는 '겁쟁이 답'은 절반만
        safe /= 2
    return np.array([np.median(ir), ir.min(), safe, -s[:, 4].mean(), -size]), s


WEIGHT = np.array([.42, .25, .25, .03, .05])
SCALE = None                                                                       # 재료마다 (가운데, 위쪽 폭). 진짜 세계의 무작위 규칙 2천 개로 한 번 정하고 모든 세계에 그대로 쓴다


def fitness(d, fold, size):
    """단위가 다른 재료를 무작위 규칙들의 흩어짐으로 나눠 더한다. 너무 적게 담거나 거의 사지 않거나 한 업종에 쏠리면 그만큼 뺀다."""
    x, s = parts(d, fold, size)
    f = float((WEIGHT * (x - SCALE[0]) / SCALE[1]).sum())
    on = d[:, 2] > 0
    f -= 3 * max(0, 1 - s[:, 3].min() / 12) + 3 * max(0, .9 - s[:, 5].min()) + 2 * max(0, d[on, 6].mean() - .4 if on.any() else 0)
    return f, s


def niche(d):
    """생태 자리는 유전자가 아니라 행동으로: 담은 종목의 힘(5) × 흔들림(5) × 갈아타는 빠르기(3)"""
    k = d[:, 2] > 0
    if not k.any():
        return None
    m, v, t = d[k, 4].mean(), d[k, 5].mean(), d[k, 3].mean()
    return int(np.digitize(m, [80, 110, 145, 175])), int(np.digitize(v, [65, 100, 145, 190])), int(np.digitize(t, [.05, .15]))


class Life:
    def __init__(self, seed, ng, cross=True):
        self.cross = cross
        self.r, self.ng = np.random.default_rng(seed), ng

    def term(self):
        r = self.r
        return [int(r.integers(self.ng)), int(r.choice(5, p=[.32, .32, .12, .12, .12])), float(r.choice(np.arange(.05, 1, .05))), float(r.choice([.5, 1, 1, 1.5, 2, 3])), int(r.choice(3, p=[.7, .15, .15]))]

    def door(self):
        a = int(self.r.integers(1, 200))
        return [int(self.r.integers(self.ng)), *((a, 255) if self.r.random() < .5 else (1, 256 - a))]

    def new(self):
        r = self.r
        return dict(terms=[self.term() for _ in range(int(r.integers(1, 6)))], gate=[self.door() for _ in range(int(r.choice(3, p=[.6, .3, .1])))], q=list(QS[int(r.integers(len(QS)))]))

    def child(self, a, b):
        r = self.r
        g = json.loads(json.dumps(a))
        how = []
        if b is not None and self.cross and r.random() < .35:                     # 교차
            pool = g['terms'] + json.loads(json.dumps(b['terms']))
            k = min(8, max(1, int(r.integers(1, len(pool) + 1))))
            g['terms'] = [pool[i] for i in sorted(r.choice(len(pool), k, False))]
            if r.random() < .5:
                g['gate'] = json.loads(json.dumps(b['gate']))
            how.append('교차')
        for _ in range(1 + (r.random() < .4)):                                      # 변이
            u, T = r.random(), g['terms']
            i = int(r.integers(len(T)))
            if u < .2 and len(T) < 8:
                T.append(self.term()); how.append('항 넣기')
            elif u < .35 and len(T) > 1:
                T.pop(i); how.append('항 빼기')
            elif u < .5:
                T[i][3] = float(np.clip(T[i][3] * r.choice([.5, .7, 1.4, 2]), .1, 8)); how.append('무게')
            elif u < .62:
                T[i][2] = float(np.clip(T[i][2] + r.normal(0, .12), .02, .98)); T[i][1] = int(r.integers(5)) if r.random() < .3 else T[i][1]; how.append('문턱·모양')
            elif u < .72:
                T[i][0] = int(np.clip(T[i][0] + r.choice([-2, -1, 1, 2]), 0, self.ng - 1)); how.append('기간·이웃 지표')
            elif u < .8:
                T[i][4] = int(r.integers(3)); how.append('장세')
            elif u < .9:
                g['gate'] = (g['gate'] + [self.door()])[-2:] if r.random() < .5 or not g['gate'] else g['gate'][1:]; how.append('문')
            else:
                g['q'] = list(QS[int(r.integers(len(QS)))]); how.append('살 비율')
        return g, '·'.join(how)


def seeds(names):
    """이름난 방법들. 첫 세대에 씨앗으로 넣고, 따로도 견준다."""
    i = lambda n, a=0: 2 * names.index(n) + a
    hi, lo = lambda n, w=1.: [i(n), 0, .5, w, 0], lambda n, w=1.: [i(n), 1, .5, w, 0]
    m = lambda terms, gate=(), q=(.1, .2): dict(terms=terms, gate=[list(x) for x in gate], q=list(q))
    up = [i('ta_checks', 1), 180, 255]
    return {'지금 타점(초록불 + 점수)': m([lo('vol60', 2.), lo('ta_gap')], [up], (.2, .4)), '초록불 아무거나': m([[i('ta_checks', 1), 3, .7, 1., 0]], [up], (1., 1.)), '12−1개월 힘': m([hi('mom12_1')]), '6개월 힘': m([hi('mom126')]),
            '52주 최고가 근접': m([hi('off_high252')]), '미너비니 조건 + 강도': m([hi('minervini', 2.), hi('rs252')]), 'VCP 돌파': m([lo('vcp_brk', 2.), hi('vcp')]), '골든크로스': m([lo('golden_days')]), 'RSI2 눌림': m([lo('rsi2')], [up]),
            '터틀 20일 돌파': m([lo('brk20')]), '터틀 55일 돌파': m([lo('brk55')]), '일목 구름 위': m([hi('ich_pos', 2.), hi('ich_tk')]), '볼린저 하단': m([lo('bb_pos')]), 'MACD': m([hi('macd_hist')]), 'RSI14 낮음': m([lo('rsi14')]),
            '클레노 회귀 추세': m([hi('reg_clenow126')]), '컵과 손잡이': m([lo('cup_brk', 2.), hi('cup')]), '쌍바닥': m([lo('dbl_bot')]), '거꾸로 머리어깨': m([lo('hs_bot')]), '깃발': m([hi('flag')]), '상자 돌파': m([lo('box_brk')]), '포켓 피벗': m([lo('pocket')]),
            '매집일': m([hi('accum')]), 'OBV': m([hi('obv60')]), '차이킨 자금': m([hi('cmf')]), '앵커 VWAP': m([hi('avwap_low')]), '피보나치 되돌림': m([lo('fib_near')], [up]), '와이코프 스프링': m([lo('spring')]), '장악형 캔들': m([lo('engulf')]), '슈퍼트렌드': m([hi('st_days')]),
            '터틀 55 + 거래량': m([lo('brk_vol')]), '갭 상승 지킴': m([lo('gap_days', 2.), hi('gap_hold')]), '주봉 와인스타인': m([hi('w30_gap'), hi('w30_slope')]), '낮은 흔들림': m([lo('vol60')]), 'BAB 낮은 베타': m([lo('beta')]), '계절성': m([hi('season')]), '짧은 되돌림': m([lo('mom21')]), '효율': m([hi('eff60')]), 'TD 9': m([hi('td_buy')])}


_w = None


def score(g):
    d = run(_w, g)
    f, s = fitness(d, _w.fold, size(g))
    return f, s, niche(d)


def ready(genes, half, folds, top=None):
    global SCALE
    p = os.path.join(genes, 'scale.json')
    if os.path.exists(p):
        SCALE = np.array(json.load(open(p)))
    return W.World(genes, half, folds, top)


def size(g):
    """자유도: 항, 문(두 몫), 장세나 문턱을 따로 정한 항"""
    return len(g['terms']) + 2 * len(g['gate']) + .5 * sum((t[1] > 1) + (t[4] > 0) for t in g['terms'])


def make_scale(genes):
    w = ready(genes, 0, W.BREED)
    ready(genes, 1, W.BREED + W.AHEAD)
    life = Life(777, len(w.G))
    X = np.stack([parts(run(w, g), w.fold, size(g))[0] for g in (life.new() for _ in range(2000))])
    q = np.quantile(X, [.5, .95], 0)
    s = np.stack([q[0], np.maximum(q[1] - q[0], 1e-6)])
    json.dump(s.tolist(), open(os.path.join(genes, 'scale.json'), 'w'))
    print('눈금', s.round(4).tolist())


class Keep:
    """살아남는 자리. map = 자리마다 셋(가장 센 것, 가장 안전한 것, 가장 단순한 것), 아니면 전체에서 위 200개."""
    def __init__(self, arm):
        self.map, self.cell, self.n = arm == 'map', {}, 0

    def put(self, x):
        if not self.map:
            self.cell[x['id']] = x
            if len(self.cell) > 1500:
                self.cell = {y['id']: y for y in sorted(self.cell.values(), key=lambda y: -y['fit'])[:200]}
            return True
        c, new = x['cell'], False
        best = self.cell.get((c, 0))
        near = best is None or (x['fit'] > 0 and x['fit'] > best['fit'] - .3)
        for k, val in enumerate((lambda y: y['fit'], lambda y: -np.mean([f[2] for f in y['folds']]), lambda y: -size(y['g']) + y['fit'] / 100)):
            old = self.cell.get((c, k))
            if (k == 0 or near) and (old is None or val(x) > val(old) or (k and old['fit'] < self.cell[(c, 0)]['fit'] - .3)):
                self.cell[(c, k)] = x
                new = True
        return new

    def all(self):
        L = sorted({x['id']: x for x in self.cell.values()}.values(), key=lambda x: -x['fit'])
        return L if self.map else L[:200]


def evolve(arm, seed, evals, names, score, crowd=1000):
    """arm: rand 무작위만, mut 고르고 변이, cross 변이와 교차, map 변이·교차·자리마다 살리기"""
    life, keep, log, n, gen = Life(seed, 2 * len(names), arm != 'mut'), Keep(arm), [], 0, 0
    batch = [(g, f'씨앗: {k}', None) for k, g in seeds(names).items()] + [(life.new(), '무작위', None) for _ in range(2000)]
    while True:
        for g, how, par in batch:
            f, s, c = score(g)
            n += 1
            if c is None:
                continue
            x = dict(id=n, fit=round(f, 4), gen=gen, how=how, parent=par, cell=c, folds=s.round(4).tolist(), g=g)
            if keep.put(x) and keep.map:
                log.append(x)
        if n >= evals:
            return keep.all(), log, n, gen
        gen += 1
        if arm == 'rand':
            batch = [(life.new(), '무작위', None) for _ in range(crowd)]
            continue
        L, r = keep.all(), life.r
        batch = [(life.new(), '이주', None) for _ in range(crowd // 10)]
        for _ in range(crowd - len(batch)):
            x = L[int(r.integers(len(L)))] if r.random() < .6 else L[int(min(len(L) - 1, r.exponential(6)))]
            g, how = life.child(x['g'], L[int(r.integers(len(L)))]['g'])
            batch.append((g, how, x['id']))


def pre(cells, w, k=10):
    """예심: 다른 절반의 종목, 그리고 번식이 보지 못한 2024년. 두 성적의 낮은 쪽이 높은 순으로,
    이미 뽑힌 규칙과 날마다의 성적이 닮았거나(상관 0.7 이상) 쓰는 지표가 절반 넘게 겹치면 건너뛰며 k개를 고른다."""
    out = []
    for c in cells[:300]:
        d = run(w, c['g'])
        f, _ = fitness(d, w.fold, size(c['g']))
        out.append(dict(c, pre=round(f, 4), low=min(f, c['fit']), d=d))
    out.sort(key=lambda c: -c['low'])
    top = []
    for c in out:
        u = {x[0] // 2 for x in c['g']['terms'] + c['g']['gate']}
        if all(np.corrcoef(c['d'][:, 0], t['d'][:, 0])[0, 1] < .7 and len(u & t['u']) / len(u | t['u']) <= .5 for t in top):
            top.append(dict(c, u=u))
        if len(top) == k:
            break
    return top


def one(job):
    """판 하나: 번식장에서 진화하고 예심까지. 진짜·무작위·가짜 세계가 모두 같은 길을 걷는다."""
    genes, arm, seed, evals, fake, kind = job
    t0, names = time.time(), _w.names
    tag = f'{"real" if fake is None else kind + str(fake)}_{arm}_{seed}'
    _w.set_fake(fake, kind)
    cells, log, n, gen = evolve(arm, seed, evals, names, score)
    _v.set_fake(fake, kind)
    top = pre(cells, _v)
    team = np.mean([c['d'] for c in top], 0)                                        # 연합체: 열 규칙에 돈을 고르게 나눔
    f, s = fitness(team, _v.fold, 0)
    r = dict(tag=tag, skill=float(s[:, 1].mean()), safe=float(-s[:, 2].mean()), rules=len(top), evals=n, gens=gen, sec=round(time.time() - t0), best=cells[0]['fit'], pre=top[0]['pre'], team=round(f, 3), ir=s[:, 1].round(2).tolist(), ex=(s[:, 0] * 100).round(1).tolist(), drop=(s[:, 2] * 100).round(1).tolist(), n=s[:, 3].round().tolist())
    out = os.environ.get('BT_OUT', 'out')
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, tag + '.json')
    json.dump(dict(r, names=names, top=[{k: v for k, v in c.items() if k not in 'du'} for c in top], cells=cells if fake is None else []), open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, default=float)
    os.replace(p + '.tmp', p)
    if fake is None and arm == 'map':
        with open(os.path.join(out, tag + '.lineage.jsonl'), 'w', encoding='utf-8') as h:
            h.writelines(json.dumps(x, ensure_ascii=False, default=float) + '\n' for x in log)
    print(f"{tag:14s} {n}규칙 {r['sec']}초 자리 {len(cells)} 번식 {r['best']:5.2f} 예심 {r['pre']:5.2f} 연합 {r['team']:5.2f} IR {r['ir']} 초과% {r['ex']} 급락차 {r['drop']}", flush=True)
    return r


_v = None


def _init(genes):
    global _w, _v
    _v, _w = ready(genes, 1, W.BREED + W.AHEAD), ready(genes, 0, W.BREED)


def breed(a):
    """--plan "map:1-3,rand:1-3,map:1:A1-20" 처럼 판을 적는다. 판마다 코어 하나. 끝난 판은 건너뛰므로 멈췄다가 같은 명령으로 잇는다."""
    jobs, span = [], lambda x: range(int(x.split('-')[0]), int(x.split('-')[-1]) + 1)
    for p in a.plan.split(','):
        arm, sd, *fk = p.split(':')
        for s in span(sd):
            jobs += [(a.genes, arm, s, a.evals, k, fk[0][0]) for k in span(fk[0][1:])] if fk else [(a.genes, arm, s, a.evals, None, '')]
    done = os.environ.get('BT_OUT', 'out')
    jobs = [j for j in jobs if not os.path.exists(os.path.join(done, f'{"real" if j[4] is None else j[5] + str(j[4])}_{j[1]}_{j[2]}.json'))]
    with Pool(int(os.environ.get('BT_WORKERS', '4')), _init, (a.genes,)) as p:
        for _ in p.imap_unordered(one, jobs, chunksize=1):
            pass


def show(g, names):
    sh, rg = ['높음', '낮음', '가운데', '위', '아래'], ['', '(오름장)', '(내림장)']
    t = [f'{names[a // 2]}{"*" if a % 2 else ""} {sh[s]}{f" {at:.2f}" if s > 1 else ""} ×{w:.1f}{rg[r]}' for a, s, at, w, r in g['terms']]
    return ' + '.join(t) + ''.join(f' | {names[a // 2]}{"*" if a % 2 else ""} {lo}~{hi}' for a, lo, hi in g['gate']) + f' | 위 {g["q"][0]:.0%} 사서 {g["q"][1]:.0%} 밖이면 팜'


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=['scale', 'breed'])
    p.add_argument('--genes', default=os.environ.get('BT_GENES', 'out'))
    p.add_argument('--evals', type=int, default=30000)
    p.add_argument('--plan', default='map:1')
    a = p.parse_args()
    make_scale(a.genes) if a.cmd == 'scale' else breed(a)
