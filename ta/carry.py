"""이어받는 평균의 앞 값. 차트 파일에는 최근 봉만 실리는데 MACD·RSI·ADX는 앞 값을 이어받아 셈하므로,
첫 봉에서의 값을 함께 실어(chart.z) 창이 하루씩 밀려도 지난 값과 화살표가 그대로이게 한다. chart.js calc()가 읽는다."""
KEYS = ('e12', 'e26', 'sig', 'up', 'dn', 'tr', 'pd', 'md', 'adx')        # adx만 가격 단위가 아니다


def _run(a, n, k, z=None):
    """처음 n개의 평균에서 시작하는 지수평균. z가 있으면 a[0] 자리의 값이 z다."""
    out, q, y = [], [], z
    for i, v in enumerate(a):
        if i == 0 and z is not None:
            out.append(z)
            continue
        if v is None:
            out.append(None)
        elif y is None:
            q.append(v)
            y = sum(q) / n if len(q) == n else None
            out.append(y)
        else:
            y += (v - y) * k
            out.append(y)
    return out


def series(h, l, c, z=None):
    """봉마다의 이어받는 값들 {이름: 목록}"""
    z, n = z or {}, len(c)
    ch = [None] + [c[i] - c[i - 1] for i in range(1, n)]
    pd, md, tr = [None], [None], [None]
    for i in range(1, n):
        u, d = h[i] - h[i - 1], l[i - 1] - l[i]
        pd.append(max(u, 0) if u > d else 0)
        md.append(max(d, 0) if d > u else 0)
        tr.append(max(h[i], c[i - 1]) - min(l[i], c[i - 1]))
    s = {k: _run(c, m, 2 / (m + 1), z.get(k)) for k, m in (('e12', 12), ('e26', 26))}
    s['sig'] = _run([None if a is None or b is None else a - b for a, b in zip(s['e12'], s['e26'])], 9, .2, z.get('sig'))
    for k, a in (('up', [None if x is None else max(x, 0) for x in ch]), ('dn', [None if x is None else max(-x, 0) for x in ch]), ('tr', tr), ('pd', pd), ('md', md)):
        s[k] = _run(a, 14, 1 / 14, z.get(k))
    dx = []
    for p, m, t in zip(s['pd'], s['md'], s['tr']):
        dx.append(None if None in (p, m, t) else abs(p - m) / (p + m) * 100 if t and p + m else 0)
    s['adx'] = _run(dx, 14, 1 / 14, z.get('adx'))
    return s


def seed(h, l, c, n, old=None, first=None):
    """마지막 n봉을 실을 때 그 첫 봉에서의 값. 긴 시세가 있으면 그것으로 셈하고,
    없으면 앞서 만든 파일(old)의 값을 새 첫 봉(first 날짜)까지 이어 간다. 둘 다 안 되면 None."""
    def pack(s, i, k=1):
        x = {q: s[q][i] for q in KEYS}
        return None if None in x.values() else {q: float(f'{v * (1 if q == "adx" else k):.9g}') for q, v in x.items()}
    if len(c) >= n + 120:                         # 앞에 120봉은 있어야 처음 값의 흔적이 사라진다
        return pack(series(h, l, c), len(c) - n)
    if old and old.get('z') and first in old['t']:
        i = old['t'].index(first)
        k = c[len(c) - min(n, len(c))] / old['c'][i]                 # 배당과 분할로 지난 값이 통째로 바뀐 몫
        return pack(series(old['h'][:i + 1], old['l'][:i + 1], old['c'][:i + 1], old['z']), i, k)
    return None
