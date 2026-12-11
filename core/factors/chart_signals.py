#!/usr/bin/env python3
"""차트 신호 그림자 점수 6개 — 매일 계산·소급(탐색용)·매달 판정 (B 일감 20261210-1625, 결정 D-hq-2026-12-10-1).

화면 순위는 건드리지 않는다. 공식·매개변수·사전 등록은 core/factors/chart_signals.json 한 곳 —
이 코드는 그 파일의 숫자만 읽는다(사전 등록 뒤 고치지 않음, 고치려면 correction 결정 줄).

  python3 core/factors/chart_signals.py daily [--date YYYY-MM-DD]       # core/data/chart_sig/<날짜>.json (서버 06:50)
  python3 core/factors/chart_signals.py backfill [--since 2024-12-01]   # 소급(탐색용) — 판정에 쓰지 않음
  python3 core/factors/chart_signals.py review --month 2027-01          # 실시간 기록으로 월간 판정표
  python3 core/factors/chart_signals.py selftest

숫자는 공동 시세 풀(core/data/prices.py get_daily, allow_fetch=False)에서만 읽는다. 명부는 Picker chart/db/universe.json.
"""
import argparse
import datetime as dt
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
import prices  # noqa: E402

SPEC_PATH = os.path.join(HERE, 'chart_signals.json')
OUT_DAILY = os.path.join(HUB, 'core', 'data', 'chart_sig')
OUT_REVIEW = os.path.join(HERE, 'chart_signals_review')
UNIVERSE = os.path.join(HUB, 'chart', 'db', 'universe.json')
BENCH = 'SPY'
NEED = 300          # 한 종목 계산에 필요한 최소 거래일(252 + 여유)


def spec():
    return json.load(open(SPEC_PATH, encoding='utf-8'))


def universe():
    u = json.load(open(UNIVERSE, encoding='utf-8'))
    return [x['t'] for x in u['list'] if x.get('t') and not x.get('auto')]   # 자동 차트 종목(ETF 등, 12/11)은 시험 범위 밖


# ───────────────────────── 자료 → (날짜, 종목) 행렬
def load_panel(tickers, since):
    """공동 풀 일봉을 SPY 거래일 축에 맞춘 행렬로. C=조정 종가, O·H=조정 비율을 곱한 시가·고가, V=거래량."""
    r = prices.get_daily([BENCH] + list(tickers), since=since, app='chart_sig', allow_fetch=False)
    b = r.get(BENCH)
    if not b:
        raise SystemExit('SPY 일봉이 풀에 없음 — 계산하지 않음')
    dates = [x['date'] for x in b]
    di = {d: i for i, d in enumerate(dates)}
    T, names = len(dates), [t for t in tickers if r.get(t)]
    N = len(names)
    C = np.full((T, N), np.nan); O = C.copy(); H = C.copy(); V = C.copy()
    for j, t in enumerate(names):
        for row in r[t]:
            i = di.get(row['date'])
            if i is None:
                continue
            try:
                c, ac = float(row['close']), float(row['adjclose'])
                f = ac / c if c else np.nan
                C[i, j] = ac; O[i, j] = float(row['open']) * f; H[i, j] = float(row['high']) * f
                V[i, j] = float(row['volume'])
            except (TypeError, ValueError, KeyError):
                pass
    M = np.array([float(x['adjclose']) for x in b])
    C[C <= 0] = np.nan; O[O <= 0] = np.nan; H[H <= 0] = np.nan; V[V < 0] = np.nan
    return dict(dates=dates, names=names, C=C, O=O, H=H, V=V, M=M,
                stale=r.meta.get('stale', []), missing=[t for t in tickers if not r.get(t)])


def pct(x):
    """같은 날 명부 안 백분위(0~1, 큰 값이 1). nan은 nan."""
    out = np.full(x.shape, np.nan)
    ok = ~np.isnan(x)
    n = ok.sum()
    if n < 2:
        return out
    order = x[ok].argsort(kind='mergesort')
    rk = np.empty(n); rk[order] = np.arange(n)
    out[ok] = rk / (n - 1)
    return out


# ───────────────────────── 신호 6개 (t날 종가까지만 씀)
def compute_day(P, t, sp):
    C, H, V, M = P['C'], P['H'], P['V'], P['M']
    p = sp['params']
    if t < NEED:
        return None
    win = C[t - NEED + 1:t + 1]
    elig = (np.isnan(win).sum(0) <= 5) & ~np.isnan(C[t]) & ~np.isnan(V[t]) & (np.nan_to_num(V[t]) > 0)
    res = {}
    nan = np.full(C.shape[1], np.nan)

    # 1. 52주 신고가 근접 + 최근성
    q = p['near52h']
    Hw = H[t - 251:t + 1]
    Hf = np.where(np.isnan(Hw), -np.inf, Hw)
    mx = Hf.max(0)
    last_arg = 251 - np.argmax(Hf[::-1], axis=0)          # 같은 고점이 여럿이면 가장 최근
    days = 251 - last_arg
    near = np.where(elig, C[t] / mx, np.nan)
    rec = np.where(elig, 1 - days / 252.0, np.nan)
    s1 = pct(near) + pct(rec)
    f1 = elig & (near >= q['near_min']) & (days <= q['days_max'])
    res['near52h'] = (s1, f1)

    # 2. 거래 활발 종목의 1개월 상대강도
    q = p['hiturn_rs21']
    L = q['ret_days']
    r21 = C[t] / C[t - L] - 1
    cur = np.nansum(V[t - L + 1:t + 1], 0)
    past = np.stack([np.nansum(V[t - L * (k + 1) + 1:t - L * k + 1], 0) for k in range(1, q['base_blocks'] + 1)])
    A = cur / np.where(np.median(past, 0) > 0, np.median(past, 0), np.nan)
    A = np.where(elig & ~np.isnan(r21), A, np.nan)
    hiA = pct(A) >= 1 - q['act_top']
    rs = np.where(hiA, r21, np.nan)
    s2 = pct(rs)
    f2 = hiA & (s2 >= 1 - q['ret_top'])
    res['hiturn_rs21'] = (s2, f2)

    # 3. 추세 선명도 결합 상대강도(12-1 수익 + frog-in-the-pan)
    q = p['trend_fip']
    a, z = q['look'], q['skip']
    R = C[t - z] / C[t - a] - 1
    dr = np.diff(C[t - a:t - z + 1], axis=0)
    n_ok = (~np.isnan(dr)).sum(0)
    pos = (dr > 0).sum(0) / np.maximum(n_ok, 1); neg = (dr < 0).sum(0) / np.maximum(n_ok, 1)
    ID = np.sign(R) * (neg - pos)
    R = np.where(elig, R, np.nan); ID = np.where(elig, ID, np.nan)
    pR, pID = pct(R), pct(ID)
    s3 = pR + (1 - pID)
    topR = pR >= 1 - q['ret_top']
    sub = np.where(topR, ID, np.nan)
    f3 = topR & (pct(sub) <= q['id_low'])
    res['trend_fip'] = (s3, f3)

    # 4. 지수 영향 뺀 잔차 모멘텀(SPY 베타 제거)
    q = p['resid_mom']
    a, z = q['look'], q['skip']
    ri = C[t - a + 1:t - z + 1] / C[t - a:t - z] - 1
    rm = (M[t - a + 1:t - z + 1] / M[t - a:t - z] - 1)[:, None]
    ok = ~np.isnan(ri)
    rmk = np.where(ok, rm, np.nan)
    mi, mm = np.nanmean(ri, 0), np.nanmean(rmk, 0)
    cov = np.nanmean((ri - mi) * (rmk - mm), 0); var = np.nanmean((rmk - mm) ** 2, 0)
    beta = cov / np.where(var > 0, var, np.nan)
    # 잔차 = ri − β·rm(알파는 남김). 점수 = 잔차 합 ÷ (잔차 표준편차 × √n) — 지수 몫을 뺀 누적 수익을 그 잡음으로 나눈 값
    e2 = ri - beta * rmk
    sd = np.nanstd(e2, 0)
    with np.errstate(invalid='ignore', divide='ignore'):
        rm_score = np.where(elig & (sd > 0), np.nansum(e2, 0) / (sd * np.sqrt(np.maximum(ok.sum(0), 1))), np.nan)
    s4 = pct(rm_score)
    f4 = s4 >= 1 - q['top']
    res['resid_mom'] = (s4, f4)

    # 5. 21일·200일 이동평균 비율과 기울기(정배열)
    q = p['lmad']
    ma_s = np.nanmean(C[t - q['short'] + 1:t + 1], 0)
    ma_l = np.nanmean(C[t - q['long'] + 1:t + 1], 0)
    ma_l0 = np.nanmean(C[t - q['slope_days'] - q['long'] + 1:t - q['slope_days'] + 1], 0)
    lmad = np.where(elig, ma_s / ma_l, np.nan)
    s5 = pct(lmad)
    f5 = elig & (C[t] > ma_s) & (ma_s > ma_l) & (ma_l > ma_l0) & (s5 >= 1 - q['top'])
    res['lmad'] = (s5, f5)

    # 6. 종목 자체 거래량 충격 동반 돌파
    q = p['vol_breakout']
    vb = np.nanmean(V[t - q['vol_base']:t], 0)
    vr = V[t] / np.where(vb > 0, vb, np.nan)
    prior_hi = np.nanmax(np.where(np.isnan(H[t - q['break_days']:t]), -np.inf, H[t - q['break_days']:t]), 0)
    brk = C[t] > prior_hi
    s6 = np.where(elig & brk, vr, np.nan)
    f6 = elig & brk & (vr >= q['vol_mult'])
    res['vol_breakout'] = (s6, f6)

    for k in res:
        s, f = res[k]
        res[k] = (s, np.nan_to_num(f, nan=0).astype(bool) & elig)
    return res, elig


def day_record(P, t, sp):
    out = compute_day(P, t, sp)
    if out is None:
        return None
    res, elig = out
    names = P['names']
    sig = {}
    for k, (s, f) in res.items():
        fired = sorted(((names[j], round(float(s[j]), 4) if not np.isnan(s[j]) else None) for j in np.where(f)[0]),
                       key=lambda x: -(x[1] if x[1] is not None else -1e9))
        sig[k] = {'n': len(fired), 'fired': fired}
    return {'date': P['dates'][t], 'universe_n': int(elig.sum()), 'signals': sig}


# ───────────────────────── 평가
def fwd_returns(P, h):
    """t날 신호 → t+1 시가 진입, t+h 종가 청산."""
    C, O = P['C'], P['O']
    T = C.shape[0]
    out = np.full(C.shape, np.nan)
    if T > h:
        out[:T - h] = C[h:] / O[1:T - h + 1] - 1
    return out


def evaluate(P, fires_by_date, sp, seed=7):
    """fires_by_date: {날짜: {신호: [종목,...]}}. 같은 날 같은 명부 무작위(초기하 분포 1,000번)와 비교, 가족 최대 통계 p."""
    ev = sp['evaluation']
    hs, B = ev['horizons'], ev['random_draws']
    rng = np.random.default_rng(seed)
    di = {d: i for i, d in enumerate(P['dates'])}
    col = {n: j for j, n in enumerate(P['names'])}
    keys = [s['id'] for s in sp['signals']]
    rows, null_z, obs_z = {}, {}, {}
    for h in hs:
        F = fwd_returns(P, h)
        for k in keys:
            last_open = {}
            hit_sig = 0; ret_sig = []; n = 0; dates_used = set()
            exp_hit = 0.0; var_hit = 0.0; draws = np.zeros(B); exp_ret = 0.0; ret_var = 0.0
            halves = []
            months = {}
            for d in sorted(fires_by_date):
                t = di.get(d)
                if t is None:
                    continue
                f = F[t]
                univ = ~np.isnan(f)
                nU = int(univ.sum())
                if nU < 20:
                    continue
                sel = []
                for tk in fires_by_date[d].get(k, []):
                    j = col.get(tk)
                    if j is None or not univ[j]:
                        continue
                    if tk in last_open and t < last_open[tk] + h:     # 겹치는 열린 창에선 첫 신호만
                        continue
                    last_open[tk] = t
                    sel.append(j)
                kk = len(sel)
                if not kk:
                    continue
                fu = f[univ]
                m_up = int((fu > 0).sum())
                mean_u = float(fu.mean())
                hs_ = int((f[sel] > 0).sum())
                hit_sig += hs_; n += kk; dates_used.add(d)
                ret_sig.extend((f[sel] - mean_u).tolist())
                exp_hit += kk * m_up / nU
                draws += rng.hypergeometric(m_up, nU - m_up, kk, size=B) if 0 < m_up < nU else (kk if m_up == nU else 0)
                halves.append((d, hs_ - kk * m_up / nU, kk))
                mo = d[:7]
                a = months.setdefault(mo, [0, 0.0, 0])
                a[0] += hs_; a[1] += kk * m_up / nU; a[2] += kk
            if not n:
                rows[(k, h)] = {'signal': k, 'h': h, 'n': 0}
                continue
            hr = hit_sig / n; rh = exp_hit / n
            sd_b = draws.std() / n if draws.std() > 0 else np.nan
            z = (hit_sig - draws.mean()) / draws.std() if draws.std() > 0 else 0.0
            obs_z[(k, h)] = z
            null_z[(k, h)] = (draws - draws.mean()) / (draws.std() if draws.std() > 0 else 1)
            # 날짜 묶음 Newey-West(시차 h): 이웃 날 신호의 앞날 창이 겹쳐 생기는 상관을 반영한 한쪽 p
            x = np.array([v[1] for v in halves]); Td = len(x)
            xc = x - x.mean() if Td else x
            lrv = float((xc ** 2).mean()) if Td else 0.0
            for l in range(1, min(h, Td - 1) + 1):
                lrv += 2 * (1 - l / (h + 1)) * float((xc[l:] * xc[:-l]).mean())
            p_nw = float(0.5 * math.erfc((x.sum() / math.sqrt(Td * lrv)) / math.sqrt(2))) if Td > 1 and lrv > 0 else 1.0
            half = len(halves) // 2
            first = sum(x[1] for x in halves[:half]); second = sum(x[1] for x in halves[half:])
            rows[(k, h)] = {
                'signal': k, 'h': h, 'n': n, 'dates': len(dates_used),
                'hit': round(hr, 4), 'rand_hit': round(rh, 4), 'excess_hit': round(hr - rh, 4),
                'excess_ret': round(float(np.mean(ret_sig)), 5),
                'z': round(float(z), 3), 'p_nw': round(p_nw, 4), 'p_raw': round(float((draws >= hit_sig).mean()), 4),
                'half_same_sign': bool(np.sign(first) == np.sign(second) and first != 0),
                'months': {mo: round(a[0] / a[2] - a[1] / a[2], 4) for mo, a in sorted(months.items())},
            }
    # 가족 최대 통계: 사전 등록한 신호×기간 모든 조합의 무작위 z 최댓값 분포
    if null_z:
        fam = np.max(np.stack(list(null_z.values())), axis=0)
        for key, z in obs_z.items():
            rows[key]['p_family'] = round(float((fam >= z).mean()), 4)
            rows[key]['p_nw_fam'] = round(min(1.0, rows[key]['p_nw'] * len(obs_z)), 4)   # 본페로니(조합 수)
    for key, r in rows.items():
        r['verdict'] = verdict(r, sp)
    return [rows[(k, h)] for k in keys for h in hs if (k, h) in rows]


def verdict(r, sp):
    g = sp['gate']
    if not r.get('n'):
        return '표본 없음'
    mn = sp['evaluation']['min_samples'][str(r['h'])]
    if r['n'] < mn['events'] or r['dates'] < mn['dates']:
        return f"표본 부족(최소 {mn['events']}건·{mn['dates']}일)"
    p = max(r.get('p_family', 1), r.get('p_nw_fam', 1))     # 무작위 가족 p와 NW×조합 수 중 큰 쪽(둘 다 넘어야 통과)
    if p <= g['official_p'] and r['excess_hit'] >= g['official_excess_hit'] and r['half_same_sign']:
        return '채택 후보(공식 문 통과)'
    if p <= g['shadow_p'] and r['excess_hit'] > 0 and r['half_same_sign']:
        return '그림자 통과'
    return '미통과'


def table_md(rows, sp):
    name = {s['id']: s['name'] for s in sp['signals']}
    out = ['| 신호 | 기간 | 건수 | 날짜 | 적중 | 무작위 | 초과 적중 | 초과 수익 | p(원) | p(가족) | p(NW×24) | 앞뒤 절반 | 판정 |',
           '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        if not r.get('n'):
            out.append(f"| {name[r['signal']]} | {r['h']}일 | 0 | | | | | | | | | | 표본 없음 |")
            continue
        out.append(f"| {name[r['signal']]} | {r['h']}일 | {r['n']} | {r['dates']} | {r['hit']:.1%} | {r['rand_hit']:.1%} | "
                   f"{r['excess_hit'] * 100:+.1f}%p | {r['excess_ret'] * 100:+.2f}% | {r['p_raw']:.3f} | {r.get('p_family', 1):.3f} | {r.get('p_nw_fam', 1):.3f} | "
                   f"{'같음' if r['half_same_sign'] else '다름'} | {r['verdict']} |")
    return '\n'.join(out)


# ───────────────────────── 명령
def cmd_daily(a):
    sp = spec()
    since = (dt.date.today() - dt.timedelta(days=700)).isoformat()
    P = load_panel(universe(), since)
    t = len(P['dates']) - 1
    if a.date:
        if a.date not in P['dates']:
            raise SystemExit(f'{a.date}는 풀 거래일이 아님')
        t = P['dates'].index(a.date)
    expect = prices.last_us_session().isoformat()
    if P['dates'][t] < expect and not a.date:
        print(f"풀 일봉이 {P['dates'][t]}에서 멈춤(기대 {expect}) — 묵은 값으로 새 점수를 내지 않음")
        return 0
    rec = day_record(P, t, sp)
    rec.update({'spec_version': sp['version'], 'made': prices.now_kst().strftime('%Y-%m-%d %H:%M KST'),
                'stale': P['stale'][:50], 'missing': P['missing'][:50],
                'note': '그림자 기록 — 화면 순위에 쓰지 않음. 판정은 chart_signals.py review(매달)'})
    os.makedirs(OUT_DAILY, exist_ok=True)
    path = os.path.join(OUT_DAILY, rec['date'] + '.json')
    if os.path.exists(path) and not a.force:
        print(f'{path} 이미 있음 — 그날 기록은 고치지 않음(--force로만)')
        return 0
    json.dump(rec, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(path, {k: v['n'] for k, v in rec['signals'].items()})
    return 0


def cmd_backfill(a):
    sp = spec()
    since_load = (dt.date.fromisoformat(a.since) - dt.timedelta(days=500)).isoformat()
    P = load_panel(universe(), since_load)
    fires = {}
    for t, d in enumerate(P['dates']):
        if d < a.since:
            continue
        rec = day_record(P, t, sp)
        if rec:
            fires[d] = {k: [x[0] for x in v['fired']] for k, v in rec['signals'].items()}
    rows = evaluate(P, fires, sp)
    avg = {k: round(float(np.mean([len(v[k]) for v in fires.values()])), 1) for k in next(iter(fires.values()))}
    os.makedirs(OUT_REVIEW, exist_ok=True)
    stamp = P['dates'][-1]
    base = os.path.join(OUT_REVIEW, f'탐색-소급-{stamp}')
    json.dump({'kind': '탐색용 소급(판정에 쓰지 않음)', 'since': a.since, 'until': stamp, 'signal_days': len(fires),
               'avg_fired': avg, 'universe': len(P['names']), 'rows': rows, 'spec_version': sp['version']},
              open(base + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    md = [f'# 차트 신호 소급 — **탐색용**(판정 아님) {a.since} ~ {stamp}', '',
          f"- 신호 날 {len(fires)}일 · 명부 지금 Picker {len(P['names'])}종목(생존 편향 있음 — 지금 명부로 과거를 봄) · 사전 등록 v{sp['version']}",
          f"- 하루 평균 켜진 종목: " + ' · '.join(f"{s['name']} {avg[s['id']]}" for s in sp['signals']),
          '- 시험 조합 수 24(신호 6 × 기간 4) — p(가족)은 이 24개 최대 통계 기준. 매개변수를 학습하지 않는 규칙이라 걷어내기·전진은 달마다 나눠 본 초과 적중(아래 json months)로 갈음.',
          '- 판정은 2026-12-12부터 쌓는 실시간 기록(core/data/chart_sig/)으로만 한다.', '',
          table_md(rows, sp), '']
    open(base + '.md', 'w', encoding='utf-8').write('\n'.join(md))
    print(base + '.md')
    print('\n'.join(md))
    return 0


def cmd_review(a):
    sp = spec()
    start = sp['evaluation']['live_start']
    fires = {}
    if os.path.isdir(OUT_DAILY):
        for fn in sorted(os.listdir(OUT_DAILY)):
            if fn.endswith('.json') and start <= fn[:10] <= a.month + '-31':
                rec = json.load(open(os.path.join(OUT_DAILY, fn), encoding='utf-8'))
                fires[rec['date']] = {k: [x[0] for x in v['fired']] for k, v in rec['signals'].items()}
    os.makedirs(OUT_REVIEW, exist_ok=True)
    path = os.path.join(OUT_REVIEW, f'{a.month}.md')
    if not fires:
        open(path, 'w', encoding='utf-8').write(f'# 차트 신호 월간 판정 {a.month}\n\n- 실시간 기록 없음 — 판정 미룸\n')
        print(path, '기록 없음'); return 0
    since_load = (dt.date.fromisoformat(min(fires)) - dt.timedelta(days=30)).isoformat()
    P = load_panel(universe(), since_load)
    rows = evaluate(P, fires, sp)
    md = [f'# 차트 신호 월간 판정 {a.month} (실시간 기록 {min(fires)} ~ {max(fires)}, {len(fires)}일)', '',
          f"- 사전 등록 v{sp['version']} · 문: 그림자 p(가족)≤{sp['gate']['shadow_p']} · 공식 p(가족)≤{sp['gate']['official_p']} & 초과 적중 ≥{sp['gate']['official_excess_hit'] * 100:.0f}%p & 앞뒤 절반 부호 같음",
          '- 한 회차 바꿈 최대 3개(채택·버림 합). 표본 부족 칸은 판정하지 않는다.', '', table_md(rows, sp), '']
    open(path, 'w', encoding='utf-8').write('\n'.join(md))
    json.dump(rows, open(path[:-3] + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\n'.join(md))
    return 0


def cmd_selftest(a):
    """가짜 자료: 무작위 걸음이면 신호가 무작위와 다르지 않아야(p 크게), 앞날을 엿본 가짜 신호면 p 작게."""
    sp = spec()
    rng = np.random.default_rng(1)
    T, N = 700, 200
    r = rng.normal(0.0004, 0.02, (T, N))
    C = 50 * np.exp(np.cumsum(r, 0))
    P = dict(dates=[(dt.date(2024, 1, 1) + dt.timedelta(days=i)).isoformat() for i in range(T)],
             names=[f'X{j}' for j in range(N)], C=C, O=C * (1 + rng.normal(0, .002, (T, N))), H=C * 1.01,
             V=rng.lognormal(10, .5, (T, N)), M=C.mean(1))
    fires = {}
    for t in range(NEED, T - 45):
        rec = day_record(P, t, sp)
        fires[P['dates'][t]] = {k: [x[0] for x in v['fired']] for k, v in rec['signals'].items()}
    rows = evaluate(P, fires, sp)
    worst = min(x.get('p_family', 1) for x in rows if x.get('n'))
    F = fwd_returns(P, 20)
    cheat = {P['dates'][t]: {'near52h': [P['names'][j] for j in np.argsort(-np.nan_to_num(F[t], nan=-9))[:10]]}
             for t in range(NEED, T - 45, 5)}
    sp2 = json.loads(json.dumps(sp)); sp2['signals'] = [s for s in sp['signals'] if s['id'] == 'near52h']
    cr = [x for x in evaluate(P, cheat, sp2) if x['h'] == 20][0]
    print('무작위 걸음 최소 p(가족):', worst, '· 엿본 신호 20일 p(가족):', cr['p_family'], '초과 적중', cr['excess_hit'])
    ok = worst > 0.05 and cr['p_family'] <= 0.01 and cr['excess_hit'] > 0.3
    print('selftest', 'ok' if ok else '실패')
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    d = sub.add_parser('daily'); d.add_argument('--date'); d.add_argument('--force', action='store_true')
    b = sub.add_parser('backfill'); b.add_argument('--since', default='2024-12-01')
    rv = sub.add_parser('review'); rv.add_argument('--month', required=True)
    sub.add_parser('selftest')
    a = ap.parse_args()
    return {'daily': cmd_daily, 'backfill': cmd_backfill, 'review': cmd_review, 'selftest': cmd_selftest}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
