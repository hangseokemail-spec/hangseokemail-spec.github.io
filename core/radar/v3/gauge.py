"""판단을 바꿀 조건의 글에서 눈금에 놓을 숫자를 읽는다. gen.py(회사 화면)와 장부 future/firm/front.py(TOP100 첫 화면)가 함께 쓴다."""
import re

N_ = r'\d[\d,]*(?:\.\d+)?'
QTY = re.compile(rf'((?<!\d)[+−-])?(?:({N_})\s?조(?!(?!달러|건)[가-힣])\s?)?(?:({N_})\s?억(?!(?!달러|건)[가-힣])\s?)?(?:({N_})\s?만(?!(?!달러|건)[가-힣])\s?)?({N_})?\s?(달러|건|%p|%(?!대)|GW|배)?')


def amounts(t):
    """글에서 단위가 붙은 숫자를 차례로 [([값] 또는 [낮은 끝, 높은 끝], 단위)]로. 돈은 만 달러로 맞춘다. '2억 7,000~9,000만 달러'처럼 한쪽에만 쓴 단위는 나눠 갖는다."""
    t, f, L, i = re.sub(r'(?<=[조억만]) ?(?=달러|건)', '', t or ''), lambda x: float(x.replace(',', '')), [], 0
    while i < len(t):
        m = QTY.match(t, i)
        if not (m and any(m[k] for k in (2, 3, 4, 5))) or i and re.match(r'[\d.,]', t[i - 1]) and t[i].isdigit():
            i += 1
            continue
        L.append((m.start(), m.end() - (len(m[0]) - len(m[0].rstrip())), m))
        i = L[-1][1]
    size = lambda m, plus=0: sum(f(m[k]) * w for k, w in ((2, 1e8), (3, 1e4), (4, 1)) if m[k]) + (f(m[5]) * plus if m[5] else 0)
    out, skip = [], False
    for k, (a, b, m) in enumerate(L):
        if skip:
            skip = False
            continue
        n = L[k + 1] if k + 1 < len(L) and re.fullmatch(r'\s?[~∼]\s?', t[b:L[k + 1][0]]) else None
        e, last = (n[2], n[1]) if n else (m, b)
        unit = e[6] or m[6]
        big = [any(x[j] for j in (2, 3, 4)) for x in (m, e)]
        if re.match(r'\s?넘음', t[last:]) or not (unit or any(big)):
            skip = bool(n)
            continue
        sg = [-1 if x[1] and x[1] in '−-' else 1 for x in (m, e)]
        if any(big):                                       # 억, 만이 붙은 수. 숫자만 남은 쪽은 다른 쪽의 단위를 따른다
            low = next((w for j, w in ((4, 1), (3, 1e4), (2, 1e8)) if e[j]), 1)
            v = [size(m, low if n and not m[4] else 1e-4), size(e, 1e-4)]
            if n and m[3] and not e[3] and not e[2] and v[1] < v[0]:
                v[1] += f(m[3]) * 1e4                       # '2억 7,000~9,000만'
            if unit == '건':
                v, u = [x * 1e4 for x in v], '건'
            else:
                u = '만 달러' if unit == '달러' or any(x[j] for x in (m, e) for j in (2, 3)) else unit or '만'
        else:
            v, u = [f(m[5]), f(e[5])], unit
        v = [round(x * z, 6) for x, z in zip(v, sg)]
        out.append((v if n else v[:1], u))
        skip = bool(n)
    return out


def gauge(now, line):
    """판단을 바꿀 조건을 눈금 하나에 놓을 숫자. '122GW'와 '130GW에 못 미침' → {now:122, line:130, unit:'GW'}.
    회사 전망의 범위는 lo, hi. 선에 숫자가 없거나 단위가 다르면 None(글로만 적는다)."""
    pair = re.match(r'(\S+) ([\d.]+)배, (\S+) ([\d.]+)배', now or '')
    if pair and pair[1] in (line or '') and pair[3] in line:       # '주문이 방문보다 더디게 늘어남'은 막대 둘의 길이로
        return {'pair': [[pair[1], float(pair[2])], [pair[3], float(pair[4])]], 'unit': '배'}
    ln, now = amounts(line), now or ''
    if not ln or len(ln[0][0]) != 1:
        return None
    unit, g = ln[0][1], {'line': ln[0][0][0], 'unit': ln[0][1]}
    at = min([i for i in (now.find('전망'), now.find('목표')) if i >= 0], default=0 if '어림' in now else -1)
    a, b = (now, '') if at < 0 else (now[:at], now[at:])
    x = next((v for v, u in amounts(a) if u == unit and len(v) == 1), None)
    y = next((v for v, u in amounts(b) if u == unit), None)
    if x:
        g['now'] = x[0]
    if y:
        g['lo'], g['hi'] = y[0], y[-1]
    return g if x or y else None
