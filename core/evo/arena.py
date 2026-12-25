#!/usr/bin/env python3
"""모든 금융 앱의 자연선택. 규칙은 README.md. 표준 라이브러리만, 토큰 0, 어느 앱의 답도 바꾸지 않는다.

  python3 core/evo/arena.py run [--ledger <seoks-ledger>]            적기 → 채점 → 다음 세대 → status.json
  python3 core/evo/arena.py run --only-private --ledger <seoks-ledger>  비공개 장부에 쓰는 앱만(장부 저장소에서 도는 작업)
  python3 core/evo/arena.py switched <앱> <방법> [--ledger ...]        앱이 정말 그 방법으로 바뀐 뒤 한 번. 이날부터 새로 견준다
  python3 core/evo/arena.py show"""
import argparse
import datetime as dt
import glob
import json
import math
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'find'))
import apps  # noqa: E402
import find  # noqa: E402
import tell  # noqa: E402

RULES = 'evo/3'                                         # 2 = 검증 기준(find/README.md 4절)을 통과하면 바꾼다(12/24 석스님). 3 = 시세가 없는 것의 셈과 규칙이 바뀐 날의 경계(12/25)
UTC, KST = dt.timezone.utc, dt.timezone(dt.timedelta(hours=9))
TURN, READY, CAP, TWIN, DRAWS = 20, 12, 20, .9, 4000    # 한 세대의 거래일 수, 참고 구간을 내는 묶음 수, 정원, 같은 방법으로 보는 겹침, 재추출 수
CALM, SLOW, IDLE = 60, 20, 40                           # 시장 앱이 평소 몫을 보는 날 수와 가장 적은 날 수, 이만큼 채점돼도 답이 없으면 뺀다
KEEP = ('now', 'now+mem', 'mem', 'prev')                        # 버리지 않는 방법
SOON, WAIT, LONG = 4, 6, 40                                       # 겨뤄야 하는 겹치지 않는 묶음 수: 과거 시험을 끝까지 넘은 재료가 들었거나 결과가 LONG 거래일 이상 걸리는 앱은 SOON, 그 밖은 WAIT
SKIP = ('id', 't', 'group')


# ── 방법 ──
def ingredients(rows):
    return [k for k in rows[0] if k not in SKIP]


def first(app, rows, now):
    """첫 세대"""
    ing = [k for k in ingredients(rows) if k != 'now']
    g = [('now', {'now': 1.0}), ('now+mem', {'now': .7, 'mem': .3})] + [(k, {k: 1.0}) for k in ing] + [('all', {k: 1.0 for k in ['now'] + ing})]
    return [{'id': i, 'w': w, 'born': now, 'gen': 1} for i, w in g]


def pct(rows, k):
    """재료 하나를 그날 안의 백분위(0~1)로. 같은 값은 같은 자리, 모르면 None"""
    v = sorted(r[k] for r in rows if r.get(k) is not None)
    if len(v) < 2 or v[0] == v[-1]:
        return None                                      # 모두 같으면 가르지 못한다
    lo, hi = {}, {}
    for i, x in enumerate(v):
        lo.setdefault(x, i)
        hi[x] = i
    return [None if r.get(k) is None else (lo[r[k]] + hi[r[k]]) / 2 / (len(v) - 1) for r in rows]


def rank(w, rows):
    """방법 하나가 세운 차례 [(점수, id)]. 쓸 재료가 하나도 없으면 None. 모르는 재료는 한가운데로 본다"""
    p = {k: pct(rows, k) for k in w}
    p = {k: v for k, v in p.items() if v}
    if not p:
        return None
    s = [sum(w[k] * ((.5 if v[i] is None else v[i]) - .5) for k, v in p.items()) for i in range(len(rows))]
    return sorted(((-round(x, 9), r['id']) for x, r in zip(s, rows)))


def pick(w, rows, k):
    """위 k개에 드는 몫 {id: 0~1}. 같은 점수가 경계에 걸리면 똑같이 나눠 든다(이름 차례로 이기지 않게)"""
    o = rank(w, rows)
    if not o:
        return None
    cut = o[min(k, len(o)) - 1][0]
    sure, edge = [i for s, i in o if s < cut], [i for s, i in o if s == cut]
    return {**{i: 1.0 for i in sure}, **{i: (min(k, len(o)) - len(sure)) / len(edge) for i in edge}}


def hold(w, row):
    """시장 앱: 얼마나 들까 0~1"""
    v = [(abs(x), row[k] if x > 0 else 1 - row[k]) for k, x in w.items() if row.get(k) is not None]
    n = sum(a for a, _ in v)
    return sum(a * b for a, b in v) / n if n else None


# ── 시세 ──
class Prices:
    """서버의 공동 시세 풀(배당 반영), 없으면 허브의 stock/data/px. 새로 받아 오지 않는다."""
    def __init__(self, hub, since):
        self.hub, self.since, self.got, self.pool = hub, since, {}, None
        try:
            sys.path.insert(0, os.path.join(hub, 'core', 'data'))
            import prices
            self.pool = prices if prices.pool_dir() else None
        except Exception:                                # 풀이 없는 곳
            pass

    def __call__(self, t):
        if t not in self.got:
            self.got[t] = self.read(t)
        return self.got[t]

    def read(self, t):
        if self.pool:
            r = self.pool.get_daily([t], since=self.since, app='evo', allow_fetch=False).get(t) or []
            if r:
                return {x['date']: float(x['adjclose']) for x in r if x['adjclose']}
        d = apps.load(self.hub, 'stock/data/px', t + '.json')
        if not d:
            return {}
        day, out = dt.datetime.strptime(str(d['d0']), '%Y%m%d').date(), {}
        for i, c in enumerate(d['c']):
            if i:
                day += dt.timedelta(days=d['dd'][i - 1])
            if c and day.isoformat() >= self.since:
                out[day.isoformat()] = c
        for when, v in d.get('dv') or []:                # 배당은 다시 산 것으로
            when = f'{str(when)[:4]}-{str(when)[4:6]}-{str(when)[6:]}'
            before = [x for x in out if x < when]
            if before and any(x >= when for x in out):
                f = 1 - v / out[max(before)]
                out.update({x: out[x] * f for x in before})
        return out


def enter(cal, asof, made):
    """적은 시각 뒤에 처음 오는 종가의 자리. 미국 장은 UTC 20~21시에 끝나므로 18시 뒤에 적었으면 다음 날부터"""
    m = dt.datetime.fromisoformat(made).astimezone(UTC)
    day = max((m.date() + dt.timedelta(days=m.hour >= 18)).isoformat(), asof)
    return next((i for i, d in enumerate(cal) if d >= day and d > asof), None)


def korean(t):
    return len(t) == 6 and t[0].isdigit()


def gain(prices, cal, t, i, span, made=''):
    """i에 사서 span거래일 뒤까지의 수익. 살 값은 그날 것만 쓴다(적기 전의 움직임이 섞이지 않게). 도중에 끊기면 마지막 값으로 끝낸다.
    국내 종목은 적은 날(한국) 다음 날부터 처음 오는 종가에 산다."""
    b = prices(t)
    if not b:
        return None
    if korean(t):
        k = dt.datetime.fromisoformat(made).astimezone(KST).date().isoformat() if made else ''
        day = next((d for d in sorted(b) if d >= cal[i] and d > k), None)
        if day is None or (dt.date.fromisoformat(day) - dt.date.fromisoformat(cal[i])).days > 7:
            return None
    else:
        day = cal[i]
    last = max((d for d in b if d <= cal[i + span]), default=None)
    return b[last] / b[day] - 1 if b.get(day) and last and last >= day else None


def usual(prices, cal, t, i):
    """들어가기 전 60거래일 하루 출렁임(시장을 뺀 것)"""
    b, m = prices(t), prices('SPY')
    v = [b[y] / b[x] - m[y] / m[x] for x, y in zip(cal[max(0, i - 61):i - 1], cal[max(1, i - 60):i]) if x in b and y in b and x in m and y in m]
    return st.pstdev(v) if len(v) >= 40 else None


def outcomes(app, day, prices, cal, i):
    """{id: 결과}. 시세가 없는 줄은 빠진다"""
    out, span = {}, app['span']
    m = gain(prices, cal, 'SPY', i, span)
    for r in day['rows']:
        v = []
        for t in r['t']:
            g = gain(prices, cal, t, i, span, day['made'])
            if g is not None and app['how'] == 'move':
                u = usual(prices, cal, t, i)
                g = min(6, abs(g - m) / u / math.sqrt(span)) if u else None
            v.append(g)
        if any(x is not None for x in v):
            out[r['id']] = v
    if not out:
        return out
    mid = st.fmean(st.fmean(x for x in v if x is not None) for v in out.values())
    return {i: st.fmean(mid if x is None else x for x in v) for i, v in out.items()}    # 한 줄의 여러 종목 가운데 시세가 없는 것은 평균만큼 움직인 것으로 센다


# ── 채점 ──
def answers(day):
    """바꾸기 전 답으로 차례를 세울 수 있나. 시장 앱은 값 하나면 되고, 고르는 앱은 서로 다른 값이 반 넘는 줄에 있어야 한다"""
    v = [r['prev'] for r in day['rows'] if r.get('prev') is not None]
    return bool(v) if len(day['rows']) == 1 else len(v) * 2 > len(day['rows']) and len(set(v)) > 1


def moment(at):
    """날짜만 있으면 그날 한국 밤 12시로 읽는다"""
    t = dt.datetime.fromisoformat(at)
    return t if t.tzinfo else t.replace(tzinfo=KST)


def begun(pool, log):
    """앱의 규칙을 바꾼 뒤 새 규칙으로 낸 첫 기록의 차례. 바꾸기 전에 만든 자료를 나중에 적은 것은 넣지 않는다. 바꾼 적이 없으면 0"""
    at = pool.get('since')
    if not at:
        return 0
    t = moment(at)
    return next((n for n, d in enumerate(log) if dt.datetime.fromisoformat(d['made']) > t and d['asof'] >= at[:10] and answers(d)), len(log))


def after(pool, log, cal):
    """새 규칙의 성적으로 세는 첫 자리. 옛 규칙으로 낸 답이 들어간 날은 모두 앞에 남는다"""
    old = [enter(cal, d['asof'], d['made']) for d in log[:begun(pool, log)]]
    return max((len(cal) if i is None else i + 1 for i in old), default=0)


def grade(app, genes, log, prices, cal, start=0):
    """{방법: {들어간 자리: 점수}}. start = 앱이 새 규칙으로 답한 첫 기록의 차례.
    고르는 일은 그날 있던 모든 줄에서 한다. 나중에 시세가 없던 것은 빼고 다음 차례를 넣지 않고, 평균만큼 오른 것(차이 0)으로 센다"""
    seen = set()
    out = {g['id']: {} for g in genes}
    lean = {g['id']: [hold(g['w'], d['rows'][0]) for d in log] if app['how'] == 'time' else None for g in genes}
    for n, day in enumerate(log):
        i = enter(cal, day['asof'], day['made'])
        if i is None or i + app['span'] >= len(cal):
            continue
        res = outcomes(app, day, prices, cal, i)
        if not res or (app['how'] in ('rise', 'move') and len(res) < 2 * app['k']):
            continue
        if i in seen:                                                           # 같은 날에 산 두 기록은 먼저 적은 것만. 모든 방법이 같은 기록으로 겨룬다
            continue
        seen.add(i)
        rows = day['rows']
        for g in genes:
            if day['made'] < g['born']:
                continue
            if app['how'] == 'time':
                past = [x for x in lean[g['id']][max(start if 'now' in g['w'] and n >= start else 0, n - CALM):n] if x is not None]      # 지금 답의 버릇은 규칙이 바뀌면 새로 잰다
                x = lean[g['id']][n]
                if x is not None and len(past) >= SLOW:                         # 평소보다 얼마나 더 들었나를 그때까지의 버릇으로 잰다. 늘 같으면 0
                    sd = st.pstdev(past)
                    out[g['id']][i] = (max(-2, min(2, (x - st.fmean(past)) / sd)) if sd > .01 else 0.0) * res[rows[0]['id']]
                continue
            p = share(app, g['w'], rows)
            if not p:
                continue
            if app['how'] == 'weight':                                         # 포트마다 고르게 담은 것과의 차이, 포트끼리는 평균
                by = {}
                for r in rows:
                    if r['id'] in res:
                        by.setdefault(r['group'], []).append(r['id'])
                v = [over(p, {t: res[t] for t in ids}) for ids in by.values() if all(t in p for t in ids) and len(ids) >= app['k']]
                if v:
                    out[g['id']][i] = st.fmean(v)
            else:
                out[g['id']][i] = over(p, res)
    return out


def over(p, res):
    """몫 p대로 들었을 때 평균보다 얼마나 더 벌었나. 결과를 모르는 것은 차이 0"""
    m = st.fmean(res.values())
    return sum(x * (res[t] - m) for t, x in p.items() if t in res)


def blocks(days, span):
    """서로 겹치지 않는 날만 앞에서부터 고른다. 하나를 고르면 그 결과가 끝난 뒤에 들어간 날이 다음이다"""
    out = []
    for d in sorted(days):
        if not out or d >= out[-1] + span:
            out.append(d)
    return out


def compare(app, score, genes, champ='now', seed=7, since=0):
    """지금 방법과의 차이 {방법: {days, blocks, diff, every, better, ci, sure}}.
    better = 검증 기준의 실전 몫: 필요한 묶음 수(need)를 채웠고, 겹치지 않는 묶음으로 재도 모든 날로 재도 지금보다 낫다.
    ci·sure는 막는 조건이 아니라 함께 보는 값: 여러 후보를 함께 본 95% 구간과, 그 아래 끝도 0보다 큰가. since = 앱이 바뀐 날의 자리"""
    out, D = {}, {}
    for g in genes:
        i = g['id']
        if i == champ:
            continue
        days = sorted(d for d in set(score[i]) & set(score[champ]) if d >= since)
        D[i] = {d: score[i][d] - score[champ][d] for d in blocks(days, app['span'])}
        out[i] = {'days': len(days), 'blocks': len(D[i]), 'diff': round(st.fmean(D[i].values()), 5) if D[i] else None,
                  'every': round(st.fmean(score[i][d] - score[champ][d] for d in days), 5) if days else None, 'by': [round(x, 4) for x in D[i].values()], 'last': max(D[i], default=None), 'sure': False}
        c, need = out[i], SOON if app['span'] >= LONG or any(k.startswith('x_') for k in g['w']) else WAIT
        c['need'], c['better'] = need, bool(c['blocks'] >= need and c['diff'] > 0 and c['every'] > 0)
    ready = [i for i in D if len(D[i]) >= READY and st.pstdev(D[i].values()) > 0]
    if not ready:
        return out
    rnd, sims = random.Random(seed), {i: [] for i in ready}
    every = sorted({k for i in ready for k in D[i]})
    for _ in range(DRAWS):
        draw = [rnd.choice(every) for _ in every]           # 후보끼리 같은 묶음을 뽑아야 닮은 정도가 살아 있다
        for i in ready:
            v = [D[i][k] for k in draw if k in D[i]]
            sims[i].append(st.fmean(v) - st.fmean(D[i].values()) if v else 0)
    se = {i: st.pstdev(sims[i]) or 1e-12 for i in ready}
    top = sorted(max(abs(sims[i][n]) / se[i] for i in ready) for n in range(DRAWS))[int(.95 * DRAWS)]
    for i in ready:
        m = st.fmean(D[i].values())
        out[i]['ci'] = [round(m - top * se[i], 5), round(m + top * se[i], 5)]
        out[i]['sure'] = m - top * se[i] > 0
    return out


# ── 다음 세대 ──
def niche(g):
    k = max(g['w'], key=lambda x: (abs(g['w'][x]), x))
    return k if g['w'][k] > 0 else '-' + k


def share(app, w, rows):
    """방법이 실제로 드는 몫 {id: 몫}. 답을 못 내면 None"""
    if app['how'] == 'time':
        x = hold(w, rows[0])
        return None if x is None else {'x': x}
    if app['how'] == 'weight':
        out = {}
        for g in dict.fromkeys(r['group'] for r in rows):
            mine = [r for r in rows if r['group'] == g]
            if set(w) == {'now'}:
                v = {r['id']: r['now'] for r in mine}                          # 지금 비중 그대로
            else:
                o = rank(w, mine)
                if not o:
                    continue
                lo, hi = o[-1][0], o[0][0]                                      # 점수는 음수로 들어 있다. 가장 나은 것이 가장 못한 것의 세 배
                v = {i: 1 + 2 * ((s - lo) / (hi - lo) if hi != lo else .5) for s, i in o}
            n = sum(v.values())
            out.update({i: x / n for i, x in v.items()})
        return out or None
    p = pick(w, rows, app['k'])
    return p and {i: x / sum(p.values()) for i, x in p.items()}


def same(app, a, b, logs):
    """두 방법이 든 것이 얼마나 같은가 0~1(최근 기록들의 평균). 함께 답한 날이 없으면 None"""
    v = []
    for d in logs:
        x, y = share(app, a, d['rows']), share(app, b, d['rows'])
        if x and y:
            both = set(x) & set(y)
            v.append(1 - abs(x['x'] - y['x']) if app['how'] == 'time' else sum(min(x[i], y[i]) for i in both) / max(sum(x.values()), 1e-9))
    return st.fmean(v) if v else None


def turn(app, pool, score, logs, now, cal, since=0):
    """새로 채점된 날이 거래일로 TURN만큼 쌓였으면 한 세대 나아간다. 겹치는 날도 쓰므로 여기서 이긴 것은 증거가 아니라 다음에 겨룰 자격이다"""
    fresh = sorted(d for d in score['now'] if cal[d] > pool.get('turned', ''))
    if len(fresh) < 3 or fresh[-1] - fresh[0] < TURN - 1:
        return False
    genes, v, out = pool['genes'], {'now': 0.0}, []
    for g in genes[:]:
        both = sorted(d for d in set(score[g['id']]) & set(score['now']) if d >= since)
        if g['id'] == 'now':
            continue
        if both:                                                # 함께 산 날이 적은 새 방법은 0 쪽으로 당겨 운으로 살고 죽지 않게
            v[g['id']] = st.fmean(score[g['id']][d] - score['now'][d] for d in both) * len(both) / (len(both) + 60)
        elif g['id'] not in KEEP and sum(d >= since and cal[d] >= g['born'][:10] for d in score['now']) >= IDLE:
            out.append((g, '재료가 없어 한 번도 답하지 못함'))
    old = [g for g in genes if g['id'] in v]
    best = {}
    for g in sorted(old, key=lambda g: -v[g['id']]):
        best.setdefault(niche(g), g['id'])
    weak = [g for g in old if g['id'] not in KEEP and g['id'] not in best.values()]
    full = len(genes) - len(out) >= CAP
    if not full:                                                # 자리가 남으면 지금 방법보다 못한 것만 버린다
        weak = [g for g in weak if v[g['id']] < 0]
    if not weak and full:               # 모두 무리 1등인데 자리가 없으면 그 가운데 가장 못한 것
        weak = [g for g in old if g['id'] not in KEEP]
    if weak:
        w = min(weak, key=lambda g: v[g['id']])
        out.append((w, f"지금 방법과의 차이 {v[w['id']]:+.4f}"))
    for g, why in out:
        genes.remove(g)
        pool['dead'].append({**g, 'died': now, 'why': why})
    pool['generation'] += 1
    pool['turned'] = cal[fresh[-1]]
    r = random.Random(f"{pool['app']}:{pool['generation']}")
    par, ing = [g for g in sorted(old, key=lambda g: -v[g['id']]) if g in genes], ingredients(logs[-1]['rows'])
    norm = lambda w: {k: x / sum(map(abs, w.values())) for k, x in w.items()}  # noqa: E731
    for n in range(60):
        if len(genes) >= CAP or not par:
            break
        worst = min(old, key=lambda g: v[g['id']])
        if n == 0 and v[worst['id']] < 0 and 'now' not in worst['w']:            # 가장 못한 방법을 거꾸로 보는 방법도 한 번 세운다
            w, parents = {k: -x for k, x in norm(worst['w']).items()}, ['-' + worst['id']]
        else:
            a = par[min(int(r.expovariate(.5)), len(par) - 1)]
            far = [g for g in par if niche(g) != niche(a)]
            if not far:
                break
            b, mix = r.choice(far), r.uniform(.3, .7)
            x, y, parents = norm(a['w']), norm(b['w']), [a['id'], b['id']]
            w = {k: mix * x.get(k, 0) + (1 - mix) * y.get(k, 0) + (r.gauss(0, .15) if r.random() < .3 else 0) for k in ing}
        w = {k: round(x, 3) for k, x in w.items() if abs(x) >= .05}
        if w and any(share(app, w, d['rows']) for d in logs) and max(same(app, w, g['w'], logs) or 0 for g in genes) < TWIN:
            genes.append({'id': f"g{pool['generation']}", 'w': w, 'born': now, 'gen': pool['generation'], 'from': parents})
            break
    return True


# ── 기록 ──
def read_log(folder):
    out = []
    for p in sorted(glob.glob(os.path.join(folder, '*.jsonl'))):
        with open(p, encoding='utf-8') as f:
            out += [json.loads(x) for x in f if x.strip()]
    return out


def write(path, d):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(path + '.tmp', path)


def note(app, folder, got, now):
    """오늘 재료를 적는다 → (기록, 오늘 상태)"""
    log = read_log(folder)
    if not got or not got[0] or not got[1]:
        return log, '재료 없음'
    asof, rows = got
    rows = [r for r in rows if r.get('t')]
    if app['how'] != 'time' and len(rows) < 2 * app['k']:
        return log, f'고를 것이 {len(rows)}개뿐'
    if any(d['asof'] >= asof for d in log):
        return log, '이미 적음'
    if (dt.date.fromisoformat(now[:10]) - dt.date.fromisoformat(asof)).days > app['late']:
        return log, f'재료가 늦음({asof})'
    if app['how'] == 'time' and rows[0].get('now') is None:
        return log, '지금 답을 못 읽음'
    d = {'v': RULES, 'asof': asof, 'made': now, 'rows': rows}
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, asof[:7] + '.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps(d, ensure_ascii=False, separators=(',', ':')) + '\n')
    return log + [d], '적음'


def newcomers(key, app, pool, rows, now):
    """과거 시험을 끝까지 넘은 후보를 방법 두 벌(그것만, 지금 방법에 셋을 섞은 것)로 넣는다"""
    had = {g['id'] for g in pool['genes'] + pool['dead']}
    if 'prev' not in had and any(r.get('prev') is not None for r in rows):        # 앱이 바뀌면 바뀌기 전 답도 계속 겨룬다. 다시 나아지면 되돌린다
        pool['genes'].append({'id': 'prev', 'w': {'prev': 1.0}, 'born': now, 'gen': pool['generation'], 'from': ['now']})
    for c in find.live(key):
        x = 'x_' + c['id']
        if x not in had and any(r.get(x) is not None for r in rows):
            pool['genes'] += [{'id': x, 'w': {x: 1.0}, 'born': now, 'gen': pool['generation'], 'from': [c['by']]},
                              {'id': 'now+' + x, 'w': {'now': .7, x: .3}, 'born': now, 'gen': pool['generation'], 'from': ['now', c['by']]}]


def lost(pool, log):
    """앱의 규칙을 바꾼 뒤의 기록에 바꾸기 전 답이 없다. 그러면 다시 나아져도 되돌릴 수 없다"""
    at = pool.get('since')
    d = log[-1]
    return bool(at) and d['asof'] >= at[:10] and dt.datetime.fromisoformat(d['made']) > moment(at) and not answers(d)


def step(key, app, hub, ledger, now, prices=None):
    root = os.path.join(ledger, 'wealth/evo') if app.get('private') else HERE if hub == HUB else os.path.join(hub, 'core/evo')
    folder = os.path.join(root, 'log', key)
    try:
        got = app['read'](hub, ledger)
    except (KeyError, TypeError, ValueError, IndexError, OSError) as e:      # 한 앱의 자료 모양이 바뀌어도 나머지는 돈다
        got, bad = None, f'읽기 실패({type(e).__name__})'
    else:
        bad = None
    if got and got[0] and got[1]:
        find.measure(hub, key, got[1], got[0])                                # 새 후보의 값도 같은 줄에 함께 적는다
    log, today = note(app, folder, got, now)
    today = bad or today
    gf = os.path.join(root, 'genes.json')
    book = apps.load(gf) or {'rules': RULES, 'apps': {}}
    if key not in book['apps']:
        if not log:
            return {'name': app['name'], 'what': app['what'], 'today': today, 'logged': 0}
        book['apps'][key] = {'app': key, 'generation': 1, 'turned': '', 'genes': first(app, log[0]['rows'], log[0]['made']), 'dead': []}
    pool = book['apps'][key]
    if today == '적음':
        newcomers(key, app, pool, log[-1]['rows'], now)
    prices = prices or Prices(hub, (dt.date.fromisoformat(log[0]['asof']) - dt.timedelta(days=120)).isoformat())
    start = log[0]['asof']
    # 자리는 첫 기록 앞에서부터 세어 날이 더해져도 변하지 않는다
    cal = [d for d in sorted(prices('SPY')) if d >= (dt.date.fromisoformat(start) - dt.timedelta(days=110)).isoformat()]
    near = log[-20:]
    start, since = begun(pool, log), after(pool, log, cal)
    score = grade(app, pool['genes'], log, prices, cal, start)
    if turn(app, pool, score, near, now, cal, since):
        score = grade(app, pool['genes'], log, prices, cal, start)
    versus, rows = compare(app, score, pool['genes'], since=since), []
    for g in pool['genes']:
        s, c = score[g['id']], versus.get(g['id'])
        if c and c['last'] is not None:
            c['last'] = cal[c['last']]                                          # 마지막 묶음이 들어간 날. 계획표가 다음 묶음의 날을 센다
        x = same(app, g['w'], pool['genes'][0]['w'], near)
        rows.append({'id': g['id'], 'w': g['w'], 'gen': g['gen'], 'same': None if x is None else round(x, 2), 'days': len(s), 'score': round(st.fmean(s.values()), 5) if s else None,
                     **({'versus': c} if c else {})})
    write(gf, book)
    win, last = sorted((i for i, c in versus.items() if c['better']), key=lambda i: -versus[i]['every']), log[-1]['rows']
    names = {t for r in last for t in r['t']}
    return {'name': app['name'], 'what': app['what'], 'today': today, 'asof': log[-1]['asof'], 'logged': len(log), 'graded': len(score['now']), 'generation': pool['generation'],
            'alive': len(rows), 'dead': len(pool['dead']), 'memory': round(sum(r.get('mem') is not None for r in last) / len(last), 2), 'priced': round(sum(bool(prices(t)) for t in names) / len(names), 2),
            'answer': '지금 방법 그대로', 'ready': win, **({'since': pool['since']} if pool.get('since') else {}), **({'lost': True} if lost(pool, log) else {}), **({'guard': '석스님 말씀 필요'} if app.get('guard') else {}), 'rows': rows}


def others(hub):
    """자기 경쟁장이 있는 네 앱의 상태를 읽어 함께 둔다"""
    p, r, f, t = (apps.load(hub, x) or {} for x in ('pb/evo.json', 'regime/arena.json', 'fund/evolve.json', 'ta/evo/book.json'))
    ta = sum(1 for x in glob.glob(os.path.join(hub, 'ta/log/challenger-*.jsonl')) for _ in open(x, encoding='utf-8'))
    return {'pb': {'name': '석스 콜', 'where': 'core/pb/evo', 'alive': len([x for x in p.get('rows', []) if not x.get('control')]), 'logged': p.get('logged'), 'graded': (p.get('graded') or {}).get('60')},
            'regime': {'name': '시장 국면', 'where': 'core/regime/arena.py', 'alive': len(r.get('rows', [])), 'graded': r.get('done')},
            'fund': {'name': '펀더멘털 저울', 'where': 'fund/engine/evolve.py', 'alive': len(f.get('pop', [])), 'generation': f.get('gen')},
            'ta': {'name': '타점', 'where': 'ta/evo', 'found': bool(t), 'logged': ta}}


def run(hub, ledger, now, only=None, private=False, prices=None):
    out = {}
    for key, app in apps.APPS.items():
        if (only and key not in only) or bool(app.get('private')) != private:
            continue
        if app.get('private') and not ledger:
            continue
        try:
            s = step(key, app, hub, ledger, now, prices)
        except Exception as e:                             # 한 앱이 멈춰도 나머지는 적는다. 까닭은 비공개 내용이 섞일 수 있어 종류만
            tb = e.__traceback__
            while tb.tb_next:
                tb = tb.tb_next
            s = {'name': app['name'], 'what': app['what'], 'today': f'멈춤({type(e).__name__}, {tb.tb_frame.f_code.co_name}:{tb.tb_lineno})', 'logged': 0}
        out[key] = s
        print(f"{app['name']}: {s['today']} · 쌓인 기록 {s['logged']} · 채점 {s.get('graded', 0)} · 방법 {s.get('alive', 0)}벌" + (f" · 바꿀 만함 {s['ready']}" if s.get('ready') else ''))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['run', 'show', 'switched'])
    ap.add_argument('names', nargs='*')
    ap.add_argument('--hub', default=HUB)
    ap.add_argument('--ledger')
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--only-private', action='store_true')
    o = ap.parse_args()
    where = os.path.join(o.ledger, 'wealth/evo/status.json') if o.only_private else os.path.join(o.hub, 'core/evo/status.json')
    if o.cmd == 'show':
        for k, s in (apps.load(where) or {}).get('apps', {}).items():
            print(k, s['name'], s['today'], '기록', s['logged'], '채점', s.get('graded'), '방법', s.get('alive'), '뇌 기억', s.get('memory'))
        return
    now = dt.datetime.now(KST).isoformat(timespec='seconds')
    if o.cmd == 'switched':
        key, gene = o.names
        gf = os.path.join(os.path.dirname(where), 'genes.json')
        book = apps.load(gf)
        pool = book['apps'][key]
        g = next(g for g in pool['genes'] if g['id'] == gene)
        if gene == 'now' or (pool.get('switched') or [{}])[-1].get('to') == gene:
            sys.exit(f'이미 바꾼 방법입니다: {gene}. 견주는 첫날을 뒤로 밀지 않도록 그대로 둡니다')
        pool['since'] = now
        pool.setdefault('switched', []).append({'at': now, 'to': gene, 'w': g['w']})
        write(gf, book)
        print(apps.APPS[key]['name'], '이날부터 새 답으로 견준다', gene)
        return
    new = run(o.hub, o.ledger, now, o.only, o.only_private)
    old = apps.load(where) or {}
    write(where, {'rules': RULES, 'made': now, 'apps': {**old.get('apps', {}), **new}, **({} if o.only_private else {'others': others(o.hub)})})
    if not o.only_private:
        tell.daily(o.hub, now, old.get('apps', {}), new)
    bad = [s['name'] for s in new.values() if s['today'].startswith(('읽기 실패', '멈춤'))]
    bad += [s['name'] + '(바꾸기 전 답이 적히지 않음)' for s in new.values() if s.get('lost')]
    if bad:
        sys.exit('고칠 앱: ' + ', '.join(bad))


if __name__ == '__main__':
    main()
