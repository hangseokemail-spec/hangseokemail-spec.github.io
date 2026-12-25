#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""시장 국면 판정 엔진 — S&P 500이 지금 추세 상승 / 추세 하락 / 데드캣 반등 / 변곡점 중 어디인가.

표준 라이브러리만 쓴다. 원천을 직접 부르지 않고 공동 데이터 풀만 읽는다.
  python3 core/regime/engine.py run --hub .            # 풀을 읽어 core/regime/verdict.json 을 쓴다(서버)
  python3 core/regime/engine.py signal --hub .         # 통합 PB·텔레그램이 부르는 자리(pb.signal/1 JSON 하나)
  python3 core/regime/engine.py show --hub .           # 한마디와 근거만
  python3 core/regime/engine.py run --csv <폴더> --out <폴더>   # 시험용: SPX.csv HYG.csv IEF.csv T10Y3M.csv ICSA.csv

판정 순서(README.md 에 풀이)
  1. 단계: 고점에서 종가 -10% → 하락 국면. 저점에서 +5% → 반등. 옛 고점을 되찾거나(또는 저점 +20%이면서 200일선 위) → 상승 국면.
  2. 자리: 반등 중이면 저점(0)과 회복선(100) 사이 어디까지 올라왔나. 그 자리가 곧 '회복선을 먼저 넘을 확률'이다(배운 숫자 없음).
  3. 이름: 65 이상 바닥, 35 이하 데드캣, 그 사이는 판단 보류. 매크로는 이름에 끼어들지 않는다(넣으면 첫 이름이 더 자주 틀렸다).
  4. 날씨: 매크로 경보 4개(200일선·신용·고용·금리차)를 센다. 하락 국면에서 3개 이상이면 '줄일 때'다(stance).
  5. 점수: 한 달 뒤 어느 국면일지 합 100으로 나눠 높은 순서로 세운다(scores).
     이름과 경보 수마다 과거에 실제로 어땠는지는 validate.py가 track.json에 쓴다.
"""
import argparse, glob, contextlib, csv, datetime as dt, json, math, os, sys
from statistics import NormalDist

VERSION = '2.2'
DROP, REC, ARM, DISARM = 0.10, 0.20, 0.05, 0.025
STORM = 3                         # 하락 국면에서 경보가 이만큼 켜지면 줄일 때
CALL_LO, CALL_HI = 0.35, 0.65     # 이 밖에서만 이름을 붙인다
TOP_LINE = 0.50                   # 상승 국면에서 '고점 경계'로 바꾸는 선
CRED_PCT, JOBS_PCT = 3.0, 12.0
SPOTS = [NormalDist().inv_cdf((i + .5) / 200) for i in range(200)]      # 정규분포를 같은 확률로 200등분한 자리
DAYS = 520                        # 화면에 싣고 '언제부터'를 세는 거래일
KST = dt.timezone(dt.timedelta(hours=9))
MAX_AGE = {'SPX': 5, 'HYG': 5, 'IEF': 5, 'T10Y3M': 8, 'ICSA': 17}   # 이 날수(달력)를 넘기면 낡은 자료

LABEL = {'up': '추세 상승', 'top': '변곡점 · 꺾일 위험', 'down': '추세 하락', 'deadcat': '데드캣 반등',
         'bottom': '변곡점 · 바닥', 'hold': '반등 중 · 판단 보류'}


# ───────── 계산(순수 함수) ─────────
def sma(v, n):
    out, s = [None] * len(v), 0.0
    for i, x in enumerate(v):
        s += x
        if i >= n:
            s -= v[i - n]
        if i >= n - 1:
            out[i] = s / n
    return out


def machine(px, ma, DROP=DROP, REC=REC, ARM=ARM, DISARM=DISARM):
    """그날까지의 종가만으로 국면을 매긴다. 날마다 (mode, peak, trough, peak_i, trough_i, armed)."""
    P, Pi, T, Ti, m, a, out = px[0], 0, None, 0, 0, False, []
    for i, x in enumerate(px):
        if m == 0:
            if x >= P:
                P, Pi = x, i
            if x <= P * (1 - DROP):
                m, T, Ti, a = 1, x, i, False
        else:
            if x < T:
                T, Ti, a = x, i, False
            if x >= T * (1 + ARM):
                a = True
            elif x < T * (1 + DISARM):
                a = False
            if x >= P or (x >= T * (1 + REC) and ma[i] is not None and x > ma[i]):
                m, P, Pi, T, a = 0, x, i, None, False
        out.append((m, P, T, Pi, Ti, a))
    return out


def recovery_line(P, T, ma):
    """여기를 넘으면 하락 국면이 끝난다: 옛 고점, 또는 저점 +20%와 200일선 중 높은 쪽 — 둘 중 가까운 곳."""
    return min(P, max(T * (1 + REC), ma)) if ma is not None else P


def position_prob(x, P, T, ma):
    """저점이 회복선보다 먼저 닿을 확률 = 회복선까지 남은 폭 ÷ (회복선 - 저점). 방향 없이 오르내리는 값이라면 정확히 이 값이다."""
    L = recovery_line(P, T, ma)
    return min(max((L - x) / (L - T), 0.02), 0.98) if L > T else 0.02


def top_prob(x, P, vol_day):
    """상승 국면에서 63거래일 안에 고점 -10% 선에 닿을 확률(반사 원리). 거리와 최근 20일 출렁임만 쓴다."""
    d = max(math.log(x / (P * (1 - DROP))), 0.0)
    return 1 - math.erf(d / (vol_day * math.sqrt(63)) / math.sqrt(2)) if vol_day > 0 else 0.0


def vol20(px, i):
    if i < 20:
        return 0.0
    r = [math.log(px[k] / px[k - 1]) for k in range(i - 19, i + 1)]
    m = sum(r) / 20
    return math.sqrt(sum((v - m) ** 2 for v in r) / 19)


def vol_mix(px, i):
    """하루 출렁임: 최근 20일과 250일 분산의 평균. 20일만 쓰면 급락 직후에 너무 크게 잡힌다."""
    r = [math.log(px[k] / px[k - 1]) for k in range(i - 249, i + 1)]
    m = sum(r) / 250
    return math.sqrt((vol20(px, i) ** 2 + sum((v - m) ** 2 for v in r) / 249) / 2)


def decide(m, armed, p, p_top):
    if m == 0:
        return 'top' if p_top >= TOP_LINE else 'up'
    if not armed:
        return 'down'
    return 'deadcat' if p >= CALL_HI else 'bottom' if p <= CALL_LO else 'hold'


# ───────── 경보 4개 ─────────
def upto(s, d):
    """[(날짜, 값)…]에서 d까지. s는 날짜순."""
    lo, hi = 0, len(s)
    while lo < hi:
        mid = (lo + hi) // 2
        if s[mid][0] <= d:
            lo = mid + 1
        else:
            hi = mid
    return s[:lo]


def ago(d, n):
    return (dt.date.fromisoformat(d) - dt.timedelta(days=n)).isoformat()


def alarms(d, x, ma, data):
    """그날 알 수 있던 값만. 값이 없거나 낡았으면 on=None(셈에서 뺌)."""
    A = []
    A.append(dict(id='trend', name='200일 평균선', on=(x < ma) if ma else None, value=round((x / ma - 1) * 100, 2) if ma else None,
                  unit='%', line=0, asof=d, bad='아래', ask='지수가 200일 평균선 아래인가'))
    h, f = upto(data.get('HYG') or [], d)[-90:], dict(upto(data.get('IEF') or [], d)[-90:])
    r = [(k, v / f[k]) for k, v in h if k in f]
    ok = len(r) > 63 and r[-1][0] >= ago(d, MAX_AGE['HYG']) and r[-64][0] >= ago(d, 110)      # 중간이 비어 석 달보다 훨씬 긴 변화가 되면 쓰지 않는다
    v = (r[-1][1] / r[-64][1] - 1) * 100 if ok else None
    A.append(dict(id='credit', name='회사채 시장', on=(v < -CRED_PCT) if ok else None, value=round(v, 2) if ok else None, unit='%',
                  line=-CRED_PCT, asof=r[-1][0] if r else None, bad='아래', ask='위험한 회사채가 국채보다 석 달 새 3% 넘게 떨어졌나'))
    # 청구건수는 토요일 끝난 주의 값이 다음 목요일에 나온다 → 6일 뒤부터 안다고 본다
    c = upto(data.get('ICSA') or [], ago(d, 6))[-60:]
    ok = len(c) >= 56 and c[-1][0] >= ago(d, MAX_AGE['ICSA'])
    if ok:
        w = [q for _, q in c]
        a4 = [sum(w[k - 3:k + 1]) / 4 for k in range(3, len(w))][-52:]
        v = (a4[-1] / min(a4) - 1) * 100
    A.append(dict(id='jobs', name='실업수당 청구', on=(v > JOBS_PCT) if ok else None, value=round(v, 2) if ok else None, unit='%',
                  line=JOBS_PCT, asof=c[-1][0] if c else None, bad='위', ask='4주 평균이 1년 최저보다 12% 넘게 늘었나',
                  level=round(a4[-1]) if ok else None))
    t = upto(data.get('T10Y3M') or [], ago(d, 1))[-1:]      # 그날 금리는 다음 영업일에 나온다
    ok = bool(t) and t[0][0] >= ago(d, MAX_AGE['T10Y3M'])
    A.append(dict(id='curve', name='장단기 금리차', on=(t[0][1] < 0) if ok else None, value=round(t[0][1], 2) if ok else None, unit='%p',
                  line=0, asof=t[0][0] if t else None, bad='아래', ask='10년 금리가 3개월 금리보다 낮은가'))
    return A


def known(data, d):
    """d일 저녁에 알고 있던 매크로 값만. 내일을 가정하는 계산이 뒤에 나온 값을 훔쳐보지 않게 한다."""
    return {k: upto(v, ago(d, {'ICSA': 6, 'T10Y3M': 1}.get(k, 0))) for k, v in data.items()}


def count(A):
    k = [a['on'] for a in A if a['on'] is not None]
    return sum(k) if len(k) >= 3 else None      # 셋도 못 읽으면 세지 않는다


def names(raw, modes):
    """하루짜리 뒤집힘 막기: 같은 국면 안에서는 이틀 연속 지금 이름과 달라야 바꾼다. 추세 하락과 국면 전환은 바로."""
    cur, out = raw[0], [raw[0]]
    for i in range(1, len(raw)):
        r = raw[i]
        if r != cur and (r == 'down' or cur == 'down' or modes[i] != modes[i - 1] or raw[i - 1] != cur):
            cur = r
        out.append(cur)
    return out


# ───────── 하루 판정 ─────────
def judge(dates, px, data, i=None, st=None, ma=None):
    i = len(px) - 1 if i is None else i
    ma = ma or sma(px, 200)
    m, P, T, Pi, Ti, a = (st or machine(px, ma))[i]
    x, d = px[i], dates[i]
    A = alarms(d, x, ma[i], data)
    n = count(A)
    r = dict(date=d, close=x, mode=m, armed=a, peak=P, peak_date=dates[Pi], alarms=A, n_alarm=n, ma200=ma[i], p_low=None, p_top=None)
    if m == 1:
        r.update(trough=T, trough_date=dates[Ti], line=recovery_line(P, T, ma[i]), p_low=position_prob(x, P, T, ma[i]))
    else:
        r['p_top'] = top_prob(x, P, vol20(px, i)) if x < P else 0.0      # 새 고점을 찍은 날은 출렁임이 커도 '꺾일 위험'이 아니다
    r['id'] = r['raw'] = decide(m, a, r['p_low'], r['p_top'])
    return r


def what_if(dates, px, data, span=0.12, step=0.0025):
    """다음 거래일 종가가 이렇다면 판정이 어떻게 바뀌나 — 화면의 자와 '판정이 바뀌는 가격'에 쓴다."""
    nd = dates + [(dt.date.fromisoformat(dates[-1]) + dt.timedelta(days=1)).isoformat()]
    out, n = [], int(round(span / step))
    for k in range(-n, n + 1):
        x = px[-1] * (1 + k * step)
        r = judge(nd, px + [x], data)
        p = r['p_low'] if r['mode'] else r['p_top']
        out.append([round(x, 2), r['raw'], round(p, 3), r['n_alarm']])
    return out


def flips(dates, px, data, now_id, now_raw, w):
    """이름이 바뀌는 가장 가까운 위·아래 종가(둘씩). 격자에서 찾아 이분 탐색으로 좁히고, 내보내는 값(소수 둘째 자리)을 다시 넣어 확인한다."""
    nd = dates + [(dt.date.fromisoformat(dates[-1]) + dt.timedelta(days=1)).isoformat()]
    name = lambda x: judge(nd, px + [x], data)['raw']
    mode = lambda x: judge(nd, px + [x], data)['mode']
    m0, mid, out = mode(px[-1]), len(w) // 2, []
    for rng, side, step in ((range(mid + 1, len(w)), '위', .01), (range(mid - 1, -1, -1), '아래', -.01)):
        prev, px0, found = w[mid][1], w[mid][0], 0      # 내일 종가가 오늘과 같을 때의 이름에서 출발
        for k in rng:
            if w[k][1] != prev:
                lo, hi = px0, w[k][0]
                for _ in range(24):
                    m = (lo + hi) / 2
                    if name(m) == prev:
                        lo = m
                    else:
                        hi = m
                new = name(hi)
                x = (math.ceil if step > 0 else math.floor)(round(hi * 100, 4)) / 100
                while name(x) != new:
                    x = round(x + step, 2)
                one = new == 'down' or now_id == 'down' or mode(x) != m0 or now_raw != now_id      # 국면이 바뀌거나 오늘 이미 하루를 채웠으면 하루
                if new != now_id:
                    out.append(dict(side=side, price=x, id=new, label=LABEL[new], days=1 if one else 2, n_alarm=judge(nd, px + [x], data)['n_alarm']))
                    found += 1
                prev = w[k][1]
                if found == 2:
                    break
            px0 = w[k][0]
    return out


def alternatives(px, ma, n_alarm=None):
    """우리가 정한 기준(-10%, +5%)을 조금 바꾸면 오늘 이름과 새 돈의 답이 달라지나 — 숨기지 않고 화면에 적는다."""
    out = []
    for text, kw in (('하락 기준을 -8%로', dict(DROP=.08)), ('하락 기준을 -12%로', dict(DROP=.12)), ('하락 기준을 -15%로', dict(DROP=.15)),
                     ('반등 기준을 +3%로', dict(ARM=.03, DISARM=.015)), ('반등 기준을 +7%로', dict(ARM=.07, DISARM=.035))):
        m, P, T, _, _, a = machine(px, ma, **kw)[-1]
        x, i = px[-1], len(px) - 1
        if m:
            k = decide(1, a, position_prob(x, P, T, ma[-1]), None)
        else:
            d = max(math.log(x / (P * (1 - kw.get('DROP', DROP)))), 0.0); v = vol20(px, i)
            k = decide(0, False, None, 1 - math.erf(d / (v * math.sqrt(63)) / math.sqrt(2)) if v > 0 and x < P else 0.0)
        out.append(dict(text=text, id=k, label=LABEL[k], entry=stance(k, n_alarm)[0], **({'drop': round(100 * kw['DROP'])} if 'DROP' in kw else {})))
    return out


def drops(out):
    """하락 기준만 10, 12, 15%로 바꿨을 때 오늘 자리의 이름과 새 돈의 답. alternatives에서 그대로 옮길 뿐이고 내보내는 답(verdict)은 바꾸지 않는다. 기준 하나라도 빠졌으면 None"""
    by = {a['drop']: a for a in out['alternatives'] if a.get('drop')}
    if not {12, 15} <= set(by):
        return None
    k = out['pending'] or out['verdict']          # 다른 기준의 답은 이틀 확인을 거치지 않은 오늘 자리다. 견줄 때는 이쪽도 오늘 자리로
    rows = [dict(pct=10, id=k, label=LABEL[k], entry=stance(k, out['n_alarm'])[0])]
    rows += [dict(pct=n, **{f: by[n][f] for f in ('id', 'label', 'entry')}) for n in (12, 15)]
    return dict(rows=rows, split=len({r['id'] for r in rows}) > 1, split_entry=len({r['entry'] for r in rows}) > 1)


def edge(out, hub, days=10):
    """경계에 걸린 날인가: 기준을 조금 바꾸면 새 돈의 답이 달라진다. 어느 쪽이 맞는지는 대세 협의체가 따로 정한 것을 옆에 붙일 뿐, 이름과 행동은 바꾸지 않는다."""
    side = [a for a in out['alternatives'] if a['entry'] != out['stance']['entry']]
    r = dict(on=bool(side), other=sorted({a['id'] for a in side}), council=None)
    if side and hub:
        for f in sorted(glob.glob(os.path.join(hub, 'core', 'stance', 'log', '20*.json')), reverse=True):
            day = os.path.basename(f)[:10]
            if day > out['asof'] or (dt.date.fromisoformat(out['asof']) - dt.date.fromisoformat(day)).days > days:
                continue
            with open(f, encoding='utf-8') as h:
                g = json.load(h)
            e = g.get('regime_edge') or {}
            if e.get('pick') in {out['verdict'], *r['other']}:          # 지금 갈리는 답 가운데 하나를 고른 회의만 쓴다
                r['council'] = dict(day=day, pick=e['pick'], label=LABEL[e['pick']], conf=e.get('conf'), why=e.get('why'), provisional=bool(g.get('provisional')))
                break
    return r


def stance(k, n_alarm):
    """(새 돈, 이미 가진 주식). 하락 국면에서 경보 3개 이상일 때만 줄이라고 한다 — 과거에 기다린 쪽이 뚜렷이 나았던 유일한 조합."""
    if n_alarm is None:
        return ('wait', 'hold')
    if k in ('down', 'deadcat', 'hold'):
        return ('avoid', 'trim') if n_alarm >= STORM else ('wait', 'hold')
    return ('wait' if n_alarm >= STORM else 'buy', 'hold')


def scores(out, trans):
    """한 달(21거래일) 뒤 어느 국면일지 점수(합 100)를 높은 순서로. 두 값의 평균이다.
    ① 과거에 지금과 같은 이름이던 날들이 21거래일 뒤 실제로 가졌던 이름의 비율
    ② 요즘 출렁임(20일·250일 분산의 평균)대로 오르내릴 때 21거래일 뒤 종가가 어느 이름의 칸에 들어가나"""
    p, v = out['price'], out['vol_day'] * math.sqrt(21)
    q = dict.fromkeys(LABEL, 0.0)
    for z in SPOTS:
        y = p['close'] * math.exp(v * z)
        if 'trough' in p:
            T, L = p['trough'], p['recovery_line']
            if y >= L:
                k = 'up'
            elif y < T * (1 + (DISARM if out['armed'] else ARM)):
                k = 'down'
            else:
                k = decide(1, True, (L - y) / (L - T), None)
        else:
            k = 'down' if y <= p['peak'] * (1 - DROP) else decide(0, False, None, top_prob(y, p['peak'], out['vol20'])) if y < p['peak'] else 'up'
        q[k] += 1 / len(SPOTS)
    t = trans[out['verdict']]
    raw = {k: 50 * (q[k] + t[k]) for k in LABEL}
    n = {k: int(raw[k]) for k in LABEL}
    for k in sorted(LABEL, key=lambda k: n[k] - raw[k])[:100 - sum(n.values())]:      # 반올림해도 합이 100
        n[k] += 1
    return [dict(id=k, label=LABEL[k], score=n[k], raw=raw[k]) for k in sorted(LABEL, key=lambda k: -raw[k])]


def danger(a, grid):
    """경보마다 위험 점수 0~100: 과거에 지금보다 덜 위험했던 날의 비율. 단위가 다른 네 경보를 한 줄로 세우려고 쓴다."""
    if a['value'] is None or not grid:
        return None
    n, x = len(grid) - 1, a['value']
    if x <= grid[0]:
        r = 0.0
    elif x >= grid[-1]:
        r = 1.0
    else:
        i = next(i for i in range(n) if grid[i] <= x < grid[i + 1])
        r = (i + (x - grid[i]) / (grid[i + 1] - grid[i])) / n
    return round(100 * (r if a['bad'] == '위' else 1 - r))


def rank(out, track):
    """성적표(그날까지 쌓인 것)를 보고 국면 점수와 경보 점수를 붙이고, 둘 다 높은 순서로 세운다."""
    out['scores'] = scores(out, track['trans'])
    for a in out['alarms']:
        a['danger'] = danger(a, track['grid'].get(a['id']))
    out['alarms'].sort(key=lambda a: -1 if a['danger'] is None else a['danger'], reverse=True)
    return out


def missing_matters(k, A):
    """빠진 경보가 켜져 있든 꺼져 있든 태도가 같으면 False."""
    lo = sum(a['on'] is True for a in A)
    return len({stance(k, n) for n in range(lo, lo + sum(a['on'] is None for a in A) + 1)}) > 1


def pct(v):
    return f'{round(v * 100)}%'


def confidence(r):
    if r['mode'] == 0:
        return '높음' if r['p_top'] < 0.10 else '보통' if r['p_top'] < TOP_LINE else '낮음'
    g = abs(r['p_low'] - 0.5)
    return '높음' if g >= 0.30 else '보통' if g >= 0.15 else '낮음'


def build(dates, px, data, src=None, now=None):
    now = now or dt.datetime.now(KST)
    ma = sma(px, 200)
    st = machine(px, ma)
    n0 = max(250, len(px) - DAYS)
    H = [judge(dates, px, data, i, st, ma) for i in range(n0, len(px))]
    nm = names([h['raw'] for h in H], [h['mode'] for h in H])
    r = H[-1]
    r['id'] = nm[-1]
    now_known = known(data, dates[-1])
    w = what_if(dates, px, now_known)
    fl = flips(dates, px, now_known, r['id'], r['raw'], w)
    age = (now.date() - dt.date.fromisoformat(r['date'])).days
    chg = px[-1] / px[-2] - 1
    since = next((dates[n0 + k + 1] for k in range(len(nm) - 2, -1, -1) if nm[k] != nm[-1]), dates[n0])
    stale = [a['name'] for a in r['alarms'] if a['on'] is None] + (['S&P 500 종가'] if age > MAX_AGE['SPX'] else [])
    out = dict(app='regime', version=VERSION, market='S&P 500', made=now.isoformat(timespec='seconds'), asof=r['date'],
               verdict=r['id'], label=LABEL[r['id']], since=since, pending=None if r['raw'] == r['id'] else r['raw'],
               usable=age <= MAX_AGE['SPX'], confidence='낮음' if age > MAX_AGE['SPX'] else confidence(r),
               lean=None if r['mode'] == 0 else ('bottom' if r['p_low'] < 0.5 else 'deadcat') if r['armed'] else 'down',
               armed=r['armed'], vol20=vol20(px, len(px) - 1), vol_day=vol_mix(px, len(px) - 1),
               prob=dict(low_breaks_first=r['p_low'] and round(r['p_low'], 3),
                         enter_down_63d_formula=None if r['p_top'] is None else round(r['p_top'], 3)),
               one_liner=None, stale=stale,
               stance=dict(zip(('entry', 'holder'), stance(r['id'], r['n_alarm']))), alternatives=alternatives(px, ma, r['n_alarm']),
               price=dict(close=round(r['close'], 2), day=round(chg, 4), peak=round(r['peak'], 2), peak_date=r['peak_date'], ma200=r['ma200'] and round(r['ma200'], 2),
                          **(dict(trough=round(r['trough'], 2), trough_date=r['trough_date'], recovery_line=round(r['line'], 2),
                                  rebound=round(r['close'] / r['trough'] - 1, 4),
                                  retraced=round((r['close'] - r['trough']) / (r['peak'] - r['trough']), 3)) if r['mode'] else {})),
               alarms=r['alarms'], n_alarm=r['n_alarm'], flips=fl, what_if=w, sources=src or {},
               chart=[[h['date'], round(h['close'], 1), h['ma200'] and round(h['ma200'], 1), k, h['n_alarm']] for h, k in zip(H, nm)])
    out['drops'] = drops(out)
    out['one_liner'] = short(out) if out['usable'] else f'종가가 {age}일 전 것이라 지금 국면을 말할 수 없습니다. 자료 수집부터 확인해야 합니다.'
    return out


# ───────── 자료 읽기 ─────────
def clean(rows, positive=True):
    """유한한 수만, 날짜순, 같은 날은 마지막 것."""
    d = {}
    for k, v in rows:
        if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and (v > 0 or not positive):
            d[str(k)[:10]] = float(v)
    return sorted(d.items())


def check_bars(rows, n=300):
    """판정을 멈춰야 하는 자료 오류. 최근 n봉에서 7일 넘는 구멍, 다음 날 되돌린 ±15% 튐(2020-03-12의 -9.5%는 진짜였으니 막지 않는다)."""
    k = rows[-n:]
    for a, b in zip(k, k[1:]):
        if (dt.date.fromisoformat(b[0]) - dt.date.fromisoformat(a[0])).days > 7:
            return f'{a[0]}~{b[0]} 종가가 비어 있음'
    for a, b, c in zip(k, k[1:], k[2:]):
        if abs(b[1] / a[1] - 1) > .15 and abs(c[1] / a[1] - 1) < .03:
            return f'{b[0]} 종가가 튐({b[1]})'
    if len(k) > 1 and abs(k[-1][1] / k[-2][1] - 1) > .25:      # 미국 시장은 하루 20% 하락에서 거래를 멈춘다
        return f'{k[-1][0]} 종가가 하루 만에 {k[-2][1]}에서 {k[-1][1]}로 바뀜'
    return None


def from_pool(hub):
    sys.path.insert(0, os.path.join(hub, 'core', 'data'))
    import prices, ledger  # noqa: E402
    b = prices.get_daily(['^GSPC', 'HYG', 'IEF'], app='regime', allow_fetch=True)
    adj = lambda s: [(r['date'], r.get('adjclose') or r['close']) for r in b.get(s, []) if r.get('close')]
    s = ledger.get_series(['fred:T10Y3M', 'fred:ICSA'])
    num = lambda k: [(r['date'], r['value']) for r in s.get(k, [])]
    data = dict(HYG=adj('HYG'), IEF=adj('IEF'), T10Y3M=num('fred:T10Y3M'), ICSA=num('fred:ICSA'))
    spx = [(r['date'], r['close']) for r in b.get('^GSPC', []) if r.get('close')]
    src = {'SPX': f"공용 시세 자료 ^GSPC({getattr(b.get('^GSPC'), 'src', '없음')})", 'HYG·IEF': '공용 시세 자료 수정종가', 'T10Y3M·ICSA': 'FRED(공동 지표 장부)'}
    return spx, data, src


def from_csv(folder):
    def rd(n):
        with open(os.path.join(folder, n + '.csv'), encoding='utf-8') as f:
            return [(r[0], float(r[1])) for r in list(csv.reader(f))[1:] if r[1] not in ('', '.')]
    return rd('SPX'), {k: rd(k) for k in ('HYG', 'IEF', 'T10Y3M', 'ICSA')}, {'모두': 'CSV ' + folder}


AL_TEXT = {'trend': 'S&P 500이 200일 평균선보다 {v}% {side} 있습니다.', 'credit': '위험한 회사채가 국채보다 석 달 새 {v}% {side}습니다(경보선 3% 하락).',
           'jobs': '실업수당 청구 4주 평균이 1년 최저보다 {v}% 많습니다(경보선 12%).', 'curve': '10년 금리가 3개월 금리보다 {v}%포인트 {side}습니다.'}
SIDE = {'trend': ('위에', '아래에'), 'credit': ('더 올랐', '더 떨어졌'), 'jobs': ('', ''), 'curve': ('높', '낮')}
ACTION = {'buy': '새로 사도 되는 장', 'wait': '신규 매수는 기다릴 장', 'avoid': '새로 사지 않을 장'}
KEEP = {'hold': '가진 주식은 그대로 둘 때', 'trim': '가진 주식은 줄일 때'}


def ro(w):
    """'바닥'으로 / '보류'로"""
    c = (ord(w[-1]) - 0xAC00) % 28
    return f"'{w}'" + ('로' if c in (0, 8) else '으로')


def short(out):
    """종합 답에 그대로 들어가는 두 문장. 자세한 까닭은 detail.sections에."""
    k, n, st = out['verdict'], out['n_alarm'], out['stance']
    lo = out['prob']['low_breaks_first']
    up = pct(1 - (lo or 0))
    a = {'up': '상승 추세가 이어지고 있습니다.', 'top': '상승 추세지만 하락 국면 기준에 가깝습니다.', 'down': '하락 추세이고 의미 있는 반등은 아직 없습니다.',
         'deadcat': f'데드캣 반등 쪽입니다. 저점이 먼저 깨질 확률이 {pct(lo or 0)}입니다.', 'bottom': f'바닥을 지난 쪽입니다. 저점보다 회복선에 먼저 도달할 확률이 {up}입니다.',
         'hold': f'반등이 진짜인지 아직 가릴 수 없습니다(바닥 {up}, 데드캣 {pct(lo or 0)}).'}[k]
    if out['pending']:
        a = f"{LABEL[k]}입니다. 다만 오늘 같은 숫자{f'(바닥 {up}, 데드캣 {pct(lo)})' if lo is not None else ''}가 하루 더 이어지면 {ro(LABEL[out['pending']])} 바뀝니다."
    why = f'매크로 경보가 4개 중 {n}개 켜져 있어, ' if (n or 0) >= 3 else ''
    return f"{a} {why}{ACTION[st['entry']]}이고, {KEEP[st['holder']]}입니다."


def al_text(a):
    if a['id'] == 'jobs' and a['value'] < 0.5:
        return '실업수당 청구 4주 평균이 1년 최저 수준입니다(경보선 12% 증가).'
    return AL_TEXT[a['id']].format(v=abs(a['value']) if a['id'] != 'jobs' else a['value'], side=SIDE[a['id']][a['value'] < 0])


def ny(d, h):
    """뉴욕 h시. 서머타임은 3월 둘째 일요일 ~ 11월 첫 일요일(시간대 자료가 없는 컴퓨터에서도 돌게 직접 센다)."""
    sun = lambda m, k: next(x for x in (dt.date(d.year, m, 1 + i) for i in range(7)) if x.weekday() == 6) + dt.timedelta(days=7 * (k - 1))
    return dt.datetime.combine(d, dt.time(h), dt.timezone(dt.timedelta(hours=-4 if sun(3, 2) <= d < sun(11, 1) else -5)))


def us_closed():
    """허브의 미국 휴장일(core/calendar.json). 못 읽으면 주말만 쉰다."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'calendar.json'), encoding='utf-8') as f:
            return set(json.load(f)['us']['closed'])
    except (OSError, KeyError, ValueError, TypeError):
        return set()


def signal(out, track, url=None):
    """통합 PB 공통 형식 pb.signal/1. 판정을 새로 하지 않고 build()의 결과를 옮기기만 한다."""
    d = dt.date.fromisoformat(out['asof'])
    close = ny(d, 16)
    nx = d + dt.timedelta(days=1)
    off = us_closed()
    while nx.weekday() > 4 or nx.isoformat() in off:
        nx += dt.timedelta(days=1)
    head = dict(schema='pb.signal/1', engine='macro', engine_version=VERSION, subject=dict(type='market', ticker='^GSPC', name='미국 주식시장(S&P 500)'), computed_at=out['made'])
    if not out['usable']:
        return dict(head, status='error', reason=out['one_liner'])
    k, n, p, A = out['verdict'], out['n_alarm'], out['price'], out['alarms']
    ent, hol = out['stance']['entry'], out['stance']['holder']
    miss = [a['name'] for a in A if a['on'] is None]
    crit = missing_matters(k, A)
    # 확신: 정한 기준이 전체 과거를 보고 고른 것이라 표본 밖 적중률이 아니다 → estimate
    t = track['after'].get(f"{k}|{'3+' if (n or 0) >= 3 else '<3'}") or {}
    key = 'up63' if ent == 'buy' else 'dip63'
    thin = t.get('events', 0) < 5
    base = track['after']['all'][key]
    conf = dict(p=base if thin else t[key], kind='estimate', n=t.get('events', 0), base_rate=base,
                basis=('석 달 뒤 지금보다 높을 확률' if ent == 'buy' else '석 달 안에 지금보다 5% 넘게 싸게 살 기회가 올 확률') +
                      ('. 같은 조합이 드물어 평소 비율을 그대로 씁니다.' if thin else f". 1967년부터 {track['made'][:4]}년까지 같은 이름·같은 경보 단계였던 {t['days']}일(서로 다른 하락 국면 {t['events']}번)의 실제 비율. 기준을 정할 때 이미 본 기간이라, 새 자료로 검증한 성적은 아닙니다."))
    tr = []
    for i, f in enumerate(out['flips']):
        e2, h2 = stance(f['id'], f['n_alarm'])
        eff = 'entry_buy' if e2 == 'buy' != ent else 'entry_avoid' if e2 == 'avoid' != ent else 'holder_trim' if h2 == 'trim' != hol else 'recheck'
        tr.append(dict(id=f'macro{i + 1}', effect=eff, metric='index:^GSPC', op='>=' if f['side'] == '위' else '<=', value=f['price'], basis='close', days=f['days'],
                       expires=(d + dt.timedelta(days=14)).isoformat(),
                       text=f"S&P 500 종가가 {'이틀 연속 ' if f['days'] == 2 else ''}{f['price']:,.2f} {'이상' if f['side'] == '위' else '이하'}이면 {ro(f['label'])} 바뀝니다({ACTION[e2]})."))
    src = lambda a: '공용 시세 자료' if a['id'] in ('trend', 'credit') else 'FRED'
    item = lambda a: dict(text=al_text(a), value=a['value'], unit=a['unit'], source=src(a), as_of=a['asof'])
    P = lambda text, v, u: dict(text=text, value=v, unit=u, source='공용 시세 자료 ^GSPC', as_of=out['asof'])
    known = [a for a in A if a['on'] is not None]
    ev, ct, lo = [], [], out['prob']['low_breaks_first']
    if 'trough' in p:
        ev.append(P(f"고점 {p['peak']:,.0f}에서 {p['trough']:,.0f}까지 {abs(p['trough'] / p['peak'] - 1):.1%} 빠진 뒤 저점에서 {p['rebound']:.1%} 올라왔습니다.", round(p['rebound'] * 100, 1), '%'))
        up, dn = p['recovery_line'] / p['close'] - 1, 1 - p['trough'] / p['close']
        ev.append(P(f"하락 국면이 끝나는 선까지 {up:.1%}, 저점까지 {dn:.1%} 남았습니다.", round(up * 100, 1), '%'))
        if k != 'down':
            ct.append(P(f"저점이 먼저 깨질 확률도 {lo:.0%}입니다.", round(lo * 100), '%') if ent == 'buy' else
                      P(f"이미 바닥을 지났을 확률도 {1 - lo:.0%}라, 기다리는 동안 더 오를 수 있습니다.", round((1 - lo) * 100), '%'))
        else:
            ct.append(P('급락의 바닥은 매크로 지표보다 먼저 나타납니다. 저점에서 5% 오르기 전까지 이 앱은 바닥을 알아채지 못합니다.', 5, '%'))
    else:
        ev.append(P(f"고점 {p['peak']:,.0f}보다 {abs(p['close'] / p['peak'] - 1):.1%} 낮습니다. 하락 국면은 10% 아래부터입니다.", round((p['close'] / p['peak'] - 1) * 100, 1), '%'))
        ct.append(P(f"과거 {'이런 자리' if k == 'top' else '상승 추세였던 날'}의 {track['top_hit'] if k == 'top' else track['up_hit']:.0%}가 석 달 안에 하락 국면으로 넘어갔습니다.", round((track['top_hit'] if k == 'top' else track['up_hit']) * 100), '%'))
    against = lambda a: a['on'] == (ent == 'buy')      # 살 장이면 켜진 경보가, 아니면 꺼진 경보가 반대 근거
    ev += [item(a) for a in known if not against(a)]
    ct += [item(a) for a in known if against(a)]
    why = [e['text'] for e in ev[:2]]
    if 'trough' in p and k != 'down':
        why.append(f"저점을 0, 회복선을 100으로 놓으면 지금은 {(1 - lo) * 100:.0f}입니다. 65 이상이면 바닥, 35 이하면 데드캣이라고 부릅니다.")
    S = [dict(title='왜 이렇게 봤나', lines=why),
         dict(title='한 달 뒤 국면 점수(합 100)', lines=[f"{i + 1}위 {x['label']} {x['score']}점" for i, x in enumerate(out['scores']) if x['score']] + [track['score_note']]),
         dict(title=f'매크로 경보 {n if n is not None else "?"}/4', lines=[('🔴 ' if a['on'] else '🟢 ') + al_text(a) if a['on'] is not None else f"⚪ {a['name']}: 자료가 없어 뺐습니다." for a in A]),
         dict(title='판정이 바뀌는 종가', lines=[x['text'] for x in tr]),
         dict(title='얼마나 믿을 수 있나', lines=track['trust'])]
    alt = [a for a in out['alternatives'] if a['id'] != k]
    if alt:
        S.append(dict(title='기준을 바꾸면', lines=[f"{a['text']} 바꾸면 이름이 {ro(a['label'])} 달라집니다." for a in alt]))
    det = dict(sections=S, verdict=out)
    if url:
        det['url'] = url
    r = dict(head, status='partial' if miss else 'ok', data_as_of=close.isoformat(), valid_until=ny(nx, 18).isoformat(),
             verdict=dict(entry=ent, holder=hol, label=out['label'], line=short(out)), confidence=conf, horizon_days=[1, 90],
             triggers=tr, next_checks=[], evidence=ev[:5], counter=ct[:3],
             inputs=[dict(name='^GSPC', as_of=out['asof'], stale=False)] + [dict(name={'credit': 'HYG/IEF', 'jobs': 'fred:ICSA', 'curve': 'fred:T10Y3M'}[a['id']], as_of=a['asof'] or out['asof'], stale=a['on'] is None and crit) for a in A if a['id'] != 'trend'], detail=det)
    if miss:
        r['critical_missing'] = crit
        r['reason'] = '빠진 자료: ' + ', '.join(miss)
    return r


def compute(a):
    spx, data, src = from_csv(a.csv) if a.csv else from_pool(a.hub)
    spx, data = clean(spx), {k: clean(v, k != 'T10Y3M') for k, v in data.items()}
    if a.asof:
        dt.date.fromisoformat(a.asof)
        spx, data = [r for r in spx if r[0] <= a.asof], known(data, a.asof)
    bad = f'S&P 500 일봉이 {len(spx)}개뿐' if len(spx) < 1500 else check_bars(spx)      # 옛 고점·저점을 알려면 6년치는 있어야 한다
    if bad:
        raise ValueError(bad)
    dates, px = [r[0] for r in spx], [r[1] for r in spx]
    now = dt.datetime.fromisoformat(a.asof + 'T07:00:00+09:00') + dt.timedelta(days=1) if a.asof else None
    out = build(dates, px, data, src, now)
    out['_px'] = (px,)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run', 'show', 'signal']); ap.add_argument('--hub', default='.'); ap.add_argument('--csv'); ap.add_argument('--out'); ap.add_argument('--asof'); ap.add_argument('--ticker')
    a = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        if a.cmd == 'signal':      # 풀 읽기가 무엇을 찍든 표준 출력에는 JSON 하나만 남긴다
            with contextlib.redirect_stdout(sys.stderr):
                out = compute(a)
        else:
            out = compute(a)
    except Exception as e:      # 못 읽으면 앞 판정을 그대로 두고, 부르는 쪽에는 까닭을 준다
        if a.cmd != 'signal':
            sys.exit(f'판정하지 않음(앞 판정을 그대로 둠): {type(e).__name__} {e}')
        print(json.dumps(dict(schema='pb.signal/1', engine='macro', engine_version=VERSION, status='error', subject=dict(type='market', ticker='^GSPC', name='미국 주식시장(S&P 500)'),
                              computed_at=dt.datetime.now(KST).isoformat(timespec='seconds'), reason=f'자료를 읽지 못했습니다: {e}'), ensure_ascii=False))
        return
    with open(os.path.join(here, 'track.json'), encoding='utf-8') as f:
        T = json.load(f)
    old = [v for v in T['vintages'] if v['made'] <= out['asof']]      # 과거로 돌려 볼 때는 그때까지 쌓인 성적표만
    if old:
        rank(out, old[-1])
    try:                                       # 겨루기는 곁들임이다. 틀어져도 판정은 나간다
        import arena
        out['rivals'] = arena.today(*out.pop('_px'))
    except Exception as e:
        out['rivals'] = None; print(f'겨루기 건너뜀: {type(e).__name__} {e}', file=sys.stderr)
    try:                                       # 협의체의 확인도 곁들임이다
        out['edge'] = edge(out, a.hub)
    except Exception as e:
        out['edge'] = None; print(f'경계 확인 건너뜀: {type(e).__name__} {e}', file=sys.stderr)
    if a.cmd == 'signal':
        if not old:
            r = dict(schema='pb.signal/1', engine='macro', engine_version=VERSION, status='unsupported', subject=dict(type='market', ticker='^GSPC', name='미국 주식시장(S&P 500)'),
                     computed_at=out['made'], reason=f"성적표가 {T['vintages'][0]['made']}부터라 그 전 날짜는 답하지 않습니다.")
        else:
            r = signal(out, old[-1], T.get('url'))
        print(json.dumps(r, ensure_ascii=False))
        return
    if a.cmd == 'show':
        print(json.dumps({k: out.get(k) for k in ('label', 'confidence', 'one_liner', 'scores', 'prob', 'flips', 'asof', 'made', 'stale')}, ensure_ascii=False, indent=1))
        return
    dst = os.path.join(a.out or os.path.join(a.hub, 'regime'), 'verdict.json')
    with open(dst + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(dst + '.tmp', dst)
    print(out['asof'], out['label'], out['confidence'], out['one_liner'])


if __name__ == '__main__':
    main()
