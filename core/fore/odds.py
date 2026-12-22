"""과거에서 확률을 세는 법 하나. 유전자(gene)만 바꾸면 '평범한 과거 빈도'도 '요즘 출렁임에 맞춘 빈도'도 '닮은 때만 센 빈도'도 된다.

과거의 모든 날을 출발점으로 놓고, 그 뒤 n거래일 동안 값이 얼마나 움직였는지를 잰다. 지금의 문턱을 넘은 비율이 확률이다.
- gamma: 0이면 움직임을 그대로, 1이면 그날의 출렁임으로 나눠 견준다(요즘 출렁임이 크면 문턱이 가까워진다)
- vol: 출렁임 재는 법(e10·e20·e60 = 반감기, mix = 20일 출렁임과 VIX의 평균)
- feats·bw: 지금과 닮은 때를 더 무겁게(비어 있으면 모두 같음), half: 최근을 더 무겁게(반감기, 해)
- lam: 평범한 과거 빈도 쪽으로 당기는 정도
앞날을 보지 않는다: t에 쓰는 과거는 t까지 결과가 다 나온 출발점뿐이다.
"""
import numpy as np

FEATS = ['own_gap', 'own_mom', 'own_level', 'mkt_gap', 'mkt_dd', 'fear', 'curve', 'rate6m', 'credit']
CLIMO = {'gamma': 0.0, 'vol': 'e20', 'feats': [], 'bw': 1.0, 'half': None, 'lam': 0.0}
SCALED = {'gamma': 1.0, 'vol': 'e20', 'feats': [], 'bw': 1.0, 'half': None, 'lam': 0.0}
STEP = 5        # 과거 출발점 간격(거래일)
PRIOR = 8.0     # 평범한 빈도를 이만큼의 사례로 쳐서 섞는다(사례가 적을 때 0%·100%를 막음)
DIFF = {'^TNX', '^IRX', '^FVX'}


def ewm(x, half):
    a = 1 - 0.5 ** (1 / half)
    out = np.empty(len(x)); s = np.nan
    for i, v in enumerate(x):
        if np.isnan(v):
            out[i] = s
            continue
        s = v if np.isnan(s) else s + a * (v - s)
        out[i] = s
    return out


def lag(x, n):
    y = np.full(len(x), np.nan)
    if len(x) > n:
        y[n:] = x[:-n] if n else x
    return y


def roll(x, n, f):
    y = np.full(len(x), np.nan)
    if len(x) >= n:
        w = np.lib.stride_tricks.sliding_window_view(x, n)
        with np.errstate(all='ignore'):
            y[n - 1:] = f(w, axis=1)
    return y


class World:
    """px: {이름: S&P 500 거래일에 맞춘 값 배열}. DEFEN은 XLP·XLV·XLU를 고루 담은 것."""

    def __init__(self, dates, px):
        self.d, self.px, self._c = dates, dict(px), {}
        if 'DEFEN' not in self.px and all(k in self.px for k in ('XLP', 'XLV', 'XLU')):
            r = np.nanmean([np.diff(np.log(self.px[k]), prepend=np.nan) for k in ('XLP', 'XLV', 'XLU')], axis=0)
            ok = ~np.isnan(r)
            c = np.full(len(r), np.nan); c[ok] = 100 * np.exp(np.cumsum(r[ok]))
            self.px['DEFEN'] = c
        self.yr = (dates - np.datetime64('1900-01-01')).astype(float) / 365.25

    def memo(self, key, f):
        if key not in self._c:
            self._c[key] = f()
        return self._c[key]

    def forget(self):
        """기억해 둔 중간 계산을 버린다(서버의 작은 자리에서 돌기 위해)."""
        self._c.clear()

    def path(self, q):
        """질문의 자: 로그 값(금리는 값 그대로), 견줄 대상이 있으면 뺀 것."""
        def f():
            x = self.px[q['s']]
            y = x.copy() if q['s'] in DIFF else np.log(np.where(x > 0, x, np.nan))
            return y - np.log(self.px[q['b']]) if q.get('b') else y
        return self.memo(('p', q['s'], q.get('b')), f)

    def threshold(self, q):
        """각 날의 문턱까지 거리(오르는 쪽이면 +). 문턱을 그날 값에서 정하므로 앞날을 보지 않는다."""
        def f():
            p, u = self.path(q), q['unit']
            if u == 'pct':
                return np.full(len(p), np.log1p(q['k'] / 100))
            if u == 'abs':
                return np.full(len(p), float(q['k']))
            if u == 'level':
                return (q['k'] if q['s'] in DIFF else np.log(q['k'])) - p
            if u == 'grid':     # 지금 값에서 k만큼 떨어진 곳을 부르기 쉬운 숫자로 맞춘 문턱
                x = self.px[q['s']]
                lv = np.round((x + q['k'] if q['s'] in DIFF else x * (1 + q['k'] / 100)) / q['g']) * q['g']
                return (lv if q['s'] in DIFF else np.log(np.maximum(lv, q['g']))) - p
            if u == 'last_low':
                return roll(p, 63, np.min) - p
            return roll(p, 252, np.max) - p
        return self.memo(('k', q['id'], q['unit'], q.get('k')), f)

    def move(self, q, n):
        """출발일마다 n거래일 뒤(또는 그때까지 가장 멀리 간) 움직임. 문턱을 넘는 쪽이 +."""
        def f():
            p = self.path(q); y = np.full(len(p), np.nan)
            if len(p) <= n:
                return y
            if q['kind'].startswith('end'):
                y[:-n] = p[n:] - p[:-n]
            else:
                w = np.lib.stride_tricks.sliding_window_view(p[1:], n)
                y[:-n] = (np.max if q['kind'] == 'touch_up' else np.min)(w, axis=1) - p[:-n]
            return y if q['kind'].endswith('up') else -y
        return self.memo(('m', q['s'], q.get('b'), q['kind'], n), f)

    def kappa(self, q):
        k = self.threshold(q)
        return k if q['kind'].endswith('up') else -k

    def vol(self, q, how):
        def f():
            r = np.diff(self.path(q), prepend=np.nan)
            v = np.sqrt(ewm(r * r, {'e10': 10, 'e20': 20, 'e60': 60, 'mix': 20}[how]))
            if how == 'mix' and q['s'] in ('^GSPC', 'SMH') and not q.get('b'):
                x = self.px['^VIX'] / 100 / np.sqrt(252)
                ratio = v / np.sqrt(ewm(np.diff(np.log(self.px['^GSPC']), prepend=np.nan) ** 2, 20))
                v = np.where(np.isnan(x), v, (v + x * ratio) / 2)
            return np.maximum(v, 1e-6)
        return self.memo(('v', q['s'], q.get('b'), how), f)

    def feat(self, q, name):
        def f():
            p, m = self.path(q), np.log(self.px['^GSPC'])
            v = self.vol(q, 'e60')
            if name == 'own_gap':
                return (p - roll(p, 200, np.mean)) / (v * np.sqrt(100))
            if name == 'own_mom':
                return (lag(p, 21) - lag(p, 252)) / (v * np.sqrt(231))
            if name == 'own_level':
                a, s = roll(p, 756, np.mean), roll(p, 756, np.std)
                return (p - a) / np.maximum(s, 1e-6)
            if name == 'mkt_gap':
                return (m - roll(m, 200, np.mean)) / 0.07
            if name == 'mkt_dd':
                return (m - roll(m, 252, np.max)) / 0.08
            if name == 'fear':
                return np.log(self.px['^VIX'] / 19) / 0.35
            if name == 'curve':
                return (self.px['^TNX'] - self.px['^IRX']) / 1.2
            if name == 'rate6m':
                return (self.px['^TNX'] - lag(self.px['^TNX'], 126)) / 0.7
            c = np.log(self.px['HYG'] / self.px['IEF'])
            return (c - lag(c, 63)) / 0.04
        return self.memo(('f', q['s'], q.get('b'), name), f)


def prob(w, q, n, ts, g):
    """ts(날 번호들)마다의 확률과, 근거가 된 사례 수(겹치지 않게 센 값)."""
    mv, kap, p = w.move(q, n), w.kappa(q), w.path(q)
    lib = np.arange(260 % STEP, len(mv), STEP)
    lib = lib[~np.isnan(mv[lib])]
    ts = np.asarray(ts)
    if g['gamma']:
        s = w.vol(q, g['vol']) ** g['gamma']
        lib = lib[~np.isnan(s[lib])]
        y, th = mv[lib] / s[lib], kap[ts] / s[ts]
    else:
        y, th = mv[lib], kap[ts]
    past = lib[None, :] + n <= ts[:, None]
    W = past.astype(np.float32)
    if g.get('half'):
        W *= 0.5 ** ((w.yr[ts][:, None] - w.yr[lib][None, :]) / g['half'])
    if g['feats']:
        d2, cnt = 0.0, 0
        for f in g['feats']:
            x = w.feat(q, f); a, b = np.clip(x[ts], -4, 4)[:, None], np.clip(x[lib], -4, 4)[None, :]
            e = (a - b) ** 2
            d2 = d2 + np.where(np.isnan(e), 2.0, e); cnt += 1     # 그때 없던 지표는 '평범하게 다름'으로 본다
        W *= np.exp(-d2 / cnt / (2 * g['bw'] ** 2))
    hit = y[None, :] > th[:, None] if q['kind'].startswith('end') else y[None, :] >= th[:, None]
    base_hit = mv[lib][None, :] > kap[ts][:, None] if q['kind'].startswith('end') else mv[lib][None, :] >= kap[ts][:, None]
    np_ = past.sum(1)
    base = (base_hit & past).sum(1) / np.maximum(np_, 1)
    sw = W.sum(1)
    eff = sw ** 2 / np.maximum((W ** 2).sum(1), 1e-9) * STEP / max(n, STEP)     # 겹친 기간을 빼고 센 사례 수
    raw = (W * hit).sum(1) / np.maximum(sw, 1e-9)
    out = (raw * eff + base * PRIOR) / (eff + PRIOR) if (g['feats'] or g.get('half')) else raw
    out = (1 - g['lam']) * out + g['lam'] * base
    out = np.where((np_ * STEP < 750) | np.isnan(kap[ts]) | np.isnan(p[ts]), np.nan, out)
    return np.clip(out, 0.01, 0.99), eff


def outcome(w, q, n, ts):
    mv, kap = w.move(q, n)[ts], w.kappa(q)[ts]
    o = (mv > kap if q['kind'].startswith('end') else mv >= kap).astype(float)
    return np.where(np.isnan(mv) | np.isnan(kap), np.nan, o)
