"""순차 전진 시험(8년 고르기 → 2년 평가) — 12/20 대협의체가 미완으로 넘긴 첫 일감. 허브 맨 위에서 돈다.
    python3 core/criteria/weekly/2026-W52/bt/walk_forward.py
고르는 법은 돌리기 전에 정했다: 앞 8년에서 낙폭 −40% 안인 것 가운데 연수익이 가장 높은 조합(없으면 낙폭이 가장 얕은 것). 비용 한쪽 0.05%.
조합 42개 = 축 몫 50·60·70·80·90·100% × (회전 자리, 유지 순위) 7가지. 규칙은 v2와 v2.1 둘, 축 단계 한 번 확인과 두 번 확인 둘.
"""
import json, os, sys, datetime as dt
import numpy as np
HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 5)); os.chdir(HUB)
sys.path.insert(0, 'core/criteria/engine')
import port_v2 as V, judge as J
closed = set(json.load(open(J.PROJ, encoding='utf-8')).get('usMarketClosed', []))
pv = json.load(open('core/criteria/current.json', encoding='utf-8'))['portfolio_v2']
AXW, SLOT = (.5, .6, .7, .8, .9, 1.0), ((3, 4), (3, 6), (3, 8), (4, 6), (4, 8), (5, 8), (5, 10))
NOW = (.8, 3, 6)


class Two(V.Model):
    """축 단계는 점검 두 번 이어서 같은 단계가 나와야 바꾼다."""
    def check(self, i, held, rot=None, filler='BIL'):
        raw = super().check(i, held, rot, filler)
        if not hasattr(self, 'cf'):
            self.cf = {}; self.pr = {}
        if i not in self.cf:
            last = self.cf[max(self.cf)] if self.cf else None; pr = self.pr.get('ax')
            self.cf[i] = dict(raw[0]) if last is None else {t: (raw[0][t] if pr and pr[t] == raw[0][t] else last[t]) for t in self.axis}
            self.pr['ax'] = dict(raw[0])
        ax = self.cf[i]
        if ax == raw[0]:
            return raw
        _, elig, up, keep, _, bil12 = raw
        slot = (1 - sum(self.axw * self.split[t] * ax[t] for t in self.axis)) / self.K
        new = {t: self.axw * self.split[t] * ax[t] for t in self.axis if ax[t]}
        for t in keep: new[t] = new.get(t, 0) + slot
        if len(keep) < self.K: new[filler] = new.get(filler, 0) + slot * (self.K - len(keep))
        return ax, elig, up, keep, new, bil12


def st(r):
    c = np.cumprod(1 + r); y = len(r) / 252
    return (c[-1] ** (1 / y) - 1) * 100, (c / np.maximum.accumulate(np.r_[1, c])[1:] - 1).min() * 100


def go(rule, cls):
    cfg = dict(pv); cfg['v21'] = {**pv['v21'], 'on_from': '2006-01-01'} if rule == 'v2.1' else None
    m = cls(cfg, '2026-12-24', J.PX, closed); R = {}
    for a in AXW:
        for K, k in SLOT:
            m.axw, m.K, m.keep_rank = a, K, k
            for z in ('cf', 'pr'):
                if hasattr(m, z): delattr(m, z)
            m.run(); R[a, K, k] = m.rets.copy()
    D = m.D; ix = lambda s: next(i for i, d in enumerate(D) if d >= dt.date.fromisoformat(s))
    spy = m.R['SPY']; rows = []
    for y in range(2014, 2025):
        a, b, c = ix(f'{y-8}-06-01'), ix(f'{y}-06-01'), ix(f'{y+2}-06-01')
        s = {q: st(r[a:b]) for q, r in R.items()}; ok = [q for q in s if s[q][1] >= -40]
        pick = max(ok, key=lambda q: s[q][0]) if ok else max(s, key=lambda q: s[q][1])
        rows.append(dict(평가=f'{y}-06~{y+2}-06', 고른것=pick, 앞8년=[round(x, 1) for x in s[pick]], 뒤2년=[round(x, 1) for x in st(R[pick][b:c])], 지금규칙=[round(x, 1) for x in st(R[NOW][b:c])],
                         축70=[round(x, 1) for x in st(R[.7, 3, 6][b:c])], SPY=[round(x, 1) for x in st(spy[b:c])]))
    med = lambda n, w=rows: round(float(np.median([x[n][0] for x in w])), 1)
    even = rows[::2]
    i0 = ix('2006-06-01')
    per = {n: {str(q): [round(x, 1) for x in st(R[q][ix(s):ix(e) if e else len(D)])] for q in (NOW, (.7, 3, 6))} for n, s, e in (('2006~26', '2006-06-01', None), ('07~20', '2007-01-01', '2021-01-01'), ('21~24', '2021-01-04', '2025-01-01'), ('25~26', '2025-01-02', None))}
    return dict(창=rows, 중앙={'겹치는 창 11개': {n: med(n) for n in ('뒤2년', '지금규칙', '축70', 'SPY')}, '안 겹치는 창 6개': {n: med(n, even) for n in ('뒤2년', '지금규칙', '축70', 'SPY')}},
                SPY에짐={n: int(sum(x[n][0] < x['SPY'][0] for x in rows)) for n in ('뒤2년', '지금규칙', '축70')}, 기간=per)


if __name__ == '__main__':
    out = {f'{r}·{n}': go(r, c) for r in ('v2', 'v2.1') for n, c in (('한 번 확인', V.Model), ('두 번 확인', Two))}
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'walk_forward.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0, default=float)
    for k, v in out.items():
        print('##', k, json.dumps(v['중앙'], ensure_ascii=False), 'SPY에 짐', v['SPY에짐']); print('  ', json.dumps(v['기간'], ensure_ascii=False))
        for x in v['창']: print('  ', json.dumps(x, ensure_ascii=False))
