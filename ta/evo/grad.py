#!/usr/bin/env python3
"""졸업 시험. 한 번만 연다.
  python3 grad.py pick      번식과 예심 결과에서 도전자를 정해 frozen.json에 못 박는다(졸업 기간은 읽지 않는다)
  python3 grad.py rehearse  같은 계산을 예심 기간에 해 본다(코드 확인용)
  python3 grad.py open      졸업 기간을 연다. opened.json이 이미 있으면 거절한다."""
import datetime
import glob
import hashlib
import json
import os
import sys

import numpy as np

import arena
import sell
import world as W

HERE = os.path.dirname(os.path.abspath(__file__))
GENES, OUT = os.environ.get('BT_GENES', 'out'), os.environ.get('BT_OUT', 'out')
FROZEN, OPENED = os.path.join(HERE, 'frozen.json'), os.path.join(HERE, 'opened.json')


def pick():
    v = arena.ready(GENES, 1, W.BREED + W.AHEAD)
    cells = []
    for p in sorted(glob.glob(os.path.join(OUT, 'real_map_*.json'))):
        r = json.load(open(p))
        cells += [dict(c, id=f"{r['tag'].split('_')[-1]}-{c['id']}") for c in sorted(r['cells'], key=lambda c: -c['fit'])[:60]]      # 씨마다 60개씩, 모두 300개
    top = arena.pre(sorted(cells, key=lambda c: -c['fit']), v)
    s = []
    for p in sorted(glob.glob(os.path.join(OUT, 'sell_real_map_*.json'))):
        s += [dict(c, id=f"{p.split('_')[-1][:-5]}-{c['id']}") for c in json.load(open(p))['cells'] if c['g'] != sell.CHAMP]
    s.sort(key=lambda c: -c['low'])
    ok = bool(s) and s[0]['low'] > 0
    keep = lambda c, ks: {k: c[k] for k in ks}
    fz = dict(at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec='minutes'), names=v.names, team=[keep(c, ('id', 'cell', 'fit', 'pre', 'how', 'g')) for c in top], solo=0,
              sell=keep(s[0], ('id', 'fit', 'pre', 'g')) if ok else None, code={f: digest(os.path.join(HERE, f)) for f in ('PROTOCOL.md', 'arena.py', 'world.py', 'lut.py', 'grad.py', 'sell.py')})
    json.dump(fz, open(FROZEN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
    for c in top:
        print(c['id'], c['fit'], c['pre'], c['cell'], arena.show(c['g'], v.names))
    print('팔 때', 'O' if ok else '도전자 없음: 지금 선보다 나은 것이 예심에 없음', [(c['id'], c['fit'], c['pre'], sell.show(c['g'], v.names)) for c in s[:3]])


def digest(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]


def beta_free(d, w):
    """시장(그날 전체 평균)에 따라 움직인 몫을 뺀 하루 초과수익"""
    r = d[:, 0] + w.bench
    b = np.cov(r, w.bench)[0, 1] / w.bench.var()
    return r - b * w.bench, b


def boot(x, lo=1.25, hi=98.75):
    """날짜 토막(20일과 60일)으로 다시 뽑은 평균의 구간 가운데 더 넓은 끝. 겹침과 종목들이 함께 움직이는 것을 그대로 둔다."""
    a, b = _boot(x, 20, lo, hi), _boot(x, 60, lo, hi)
    return [a[0], min(a[1], b[1]), max(a[2], b[2])]


def _boot(x, block, lo, hi, n=4000):
    r, T = np.random.default_rng(1), len(x)
    st = r.integers(0, T, (n, int(np.ceil(T / block))))
    ix = (st[:, :, None] + np.arange(block)).reshape(n, -1)[:, :T] % T
    m = np.nanmean(x[ix], 1)
    return [float(np.nanmean(x)), float(np.quantile(m, lo / 100)), float(np.quantile(m, hi / 100))]


def exam(folds):
    fz = json.load(open(FROZEN))
    w = arena.ready(GENES, 1, folds)
    assert w.names == fz['names'], '지표 목록이 바뀌었습니다'
    small = arena.ready(GENES, 1, folds, 200)
    champ = arena.seeds(w.names)['지금 타점(초록불 + 점수)']
    n, dd = len(w.D), w.G[2 * w.names.index('off_high252') + 1]
    edges = json.load(open(os.path.join(GENES, 'edges.json')))['off_high252']
    deep = (dd > 0) & (dd <= 1 + int(np.searchsorted(edges, -.4) / len(edges) * 254))

    def life(gs, cost):
        ds, weight = [], np.zeros(len(w.sid))
        for g in gs:
            h = np.zeros(len(w.sid), np.bool_)
            ds.append(arena.run(w, g, cost, h))
            weight += h / np.maximum(np.bincount(w.day, h, n), 1)[w.day]
        return np.mean(ds, 0), weight / len(gs)

    def sixty(weight):
        """그날 담은 것을 60거래일 들고 있었다면: 같은 날 전체와의 차이"""
        k = np.isfinite(w.F)
        a = np.bincount(w.day[k], (weight * np.clip(w.F, -1, 3))[k], n) / np.maximum(np.bincount(w.day[k], weight[k], n), 1e-9)
        b = np.bincount(w.day[k], np.clip(w.F, -1, 3)[k], n) / np.maximum(np.bincount(w.day[k], minlength=n), 1)
        return np.where(np.bincount(w.day[k], minlength=n) > 0, a - b, np.nan)

    def crash(weight):
        k = w.bad >= 0
        a = np.bincount(w.day[k], (weight * (w.bad == 1))[k], n) / np.maximum(np.bincount(w.day[k], weight[k], n), 1e-9)
        return np.where(np.bincount(w.day[k], weight[k], n) > 0, a, np.nan)

    res, cd, cw = {}, *life([champ], W.COST)
    gw = life([arena.seeds(w.names)['초록불 아무거나']], W.COST)[1]
    who = {'지금 챔피언': [champ], '초록불 전체': [arena.seeds(w.names)['초록불 아무거나']], '열 규칙 연합': [c['g'] for c in fz['team']], '예심 1등': [fz['team'][fz['solo']]['g']]}
    for name, gs in who.items():
        d, h = life(gs, W.COST)
        d2 = life(gs, 2 * W.COST)[0]
        f, s = arena.fitness(d, w.fold, 0)
        al, beta = beta_free(d, w)
        ds = np.mean([arena.run(small, g) for g in gs], 0)
        c60 = crash(h)
        k = np.isfinite(c60)
        res[name] = dict(year_ex=boot(d[:, 0] * 252), vs_champ=boot((d[:, 0] - cd[:, 0]) * 252), ex_folds=(s[:, 0]).round(4).tolist(), ir_folds=s[:, 1].round(2).tolist(), cost2_folds=[float(d2[w.fold == i, 0].mean() * 252) for i in range(len(folds))],
                         crash=float(c60[k].mean()), crash_all=float(w.base[k].mean()), crash_vs_champ=boot((c60 - crash(cw))[k]), crash_vs_green=boot((c60 - crash(gw))[k], lo=5, hi=95), crash_vs_all=boot((c60 - w.base)[k], lo=5, hi=95), alpha=boot(al * 252), beta=float(beta), top200=[float(ds[small.fold == i, 0].mean() * 252) for i in range(len(folds))] + [float(ds[:, 0].mean() * 252)], deep=float((h * deep).sum() / h.sum()), deep_all=float(deep.mean()), sixty=boot(sixty(h)[np.isfinite(sixty(h))]), n=float(d[:, 2].mean()), turn=float(d[:, 3].mean()), fit=f)
        x = res[name]
        q = lambda v: f'{v[0] * 100:+.1f}% [{v[1] * 100:+.1f}, {v[2] * 100:+.1f}]'
        print(f"{name}: 연 초과 {q(x['year_ex'])} | 챔피언 대비 {q(x['vs_champ'])} | 60일 초과 {q(x['sixty'])} | 급락 {x['crash']:.1%} (전체 {x['crash_all']:.1%}) 챔피언 대비 {q(x['crash_vs_champ'])} 초록불 대비 {q(x['crash_vs_green'])} 전체 대비 {q(x['crash_vs_all'])} | 겹 {x['ex_folds']} 비용 두 배 {np.round(x['cost2_folds'], 3).tolist()} | 베타 {x['beta']:.2f} 뺀 초과 {q(x['alpha'])} | 상위 200곳 {np.round(x['top200'], 3).tolist()} | 1년 고점 −40% 아래 {x['deep']:.1%} (전체 {x['deep_all']:.1%}) | {x['n']:.0f}종목")
    if fz['sell']:
        f = sell.Field(GENES, 1, folds)
        ref, new = sell.run(f, sell.CHAMP), sell.run(f, fz['sell']['g'])
        m = f.E[:, 1] - f.E[:, 1].min()
        by = lambda c: np.array([np.nan if not (m == t).any() else (new - ref)[m == t, c].mean() for t in range(m.max() + 1)])
        res['팔 때'] = x = dict(gain=boot(by(0)), depth=boot(by(1)), gain_cash=boot(by(3)), depth_cash=boot(by(4)), trades=len(ref), folds=[(new - ref)[f.fold == i].mean(0).round(4).tolist() for i in range(len(folds))], ref=ref.mean(0).tolist(), new=new.mean(0).tolist())
        print(f"팔 때: 수익 차 {q(x['gain'])} 깊은 손실 차 {q(x['depth'])} | 현금 갈래 {q(x['gain_cash'])} {q(x['depth_cash'])} | 거래 {x['trades']} 든 날 {x['ref'][2]:.0f} → {x['new'][2]:.0f}")
    return res


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'pick':
        pick()
    elif cmd == 'rehearse':
        exam(W.BREED[2:] + W.AHEAD)
    elif cmd == 'open':
        if os.path.exists(OPENED):
            sys.exit('이미 열었습니다: ' + OPENED)
        fz = json.load(open(FROZEN))
        bad = [f for f, h in fz['code'].items() if digest(os.path.join(HERE, f)) != h]
        if bad:
            sys.exit(f'못 박은 뒤에 바뀐 파일이 있습니다: {bad}')
        res = exam(W.GRAD)
        json.dump(dict(at=datetime.datetime.now().isoformat(timespec='minutes'), frozen=digest(FROZEN), result=res), open(OPENED, 'w'), ensure_ascii=False, indent=1, default=float)
