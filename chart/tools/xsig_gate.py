"""검증된 보조 신호(xsig) 월간 관문 — 사전 등록한 새 후보를 협의 최종안 C절 2번 기준으로 한 번에 판정 (규칙 chart/XSIG.md)

  python3 chart/tools/xsig_gate.py chart/db/xsig/prereg/<YYYY-MM>.json [--max N] [--dry]

순서(바꾸지 않는다):
 1) 사전 등록 파일이 '돌리기 전에' 깃에 커밋돼 있어야 한다(커밋 안 됐거나 고친 채면 멈춤) — 결과를 보고 기준을 고치는 일을 막는다.
 2) 후보마다 룩어헤드 검사(자른 자료로 다시 계산해 과거 값이 그대로인지)와 값 일치 검사(최근 1000봉 계산 = 전체 계산)를 먼저.
 3) 517종목·2004~ 자료로 백테스트와 같은 표(chart/tools/tvpicks.py robust와 같은 회귀): 날짜 고정효과 + 분기 군집,
    통제(RSI14·200일선 거리·12-1 모멘텀·20일 변동성·RSI<30·RSI>70) + 대조군(20일 신저가 low20·1일 −2σ 급락 drop2),
    표본 안 2004~2016 / 밖 2017~, 섹터 조정, 연속 사건 첫날만, 해마다 부호.
 4) 기준(등록부 thresholds) 모두 통과 → 등록부에 shadow로 추가(계산은 xsig.impl이 등록부 impl로 바로 — 코드 수정 없음).
    하나라도 미달 → rejected(미달 항목을 까닭으로). 누적 검정 수 N_tests += 후보 수 × 변형 수. 회차·바뀐 내역 기록.
메모리: 종목마다 필요한 칸만 float32로 패널에 쌓고 원자료는 바로 버림(서버 상한 1.0GB). 결과 chart/db/xsig/gate/<YYYY-MM>.json.
"""
import argparse, datetime as dt, json, os, statistics, subprocess, sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CH = os.path.abspath(os.path.join(HERE, '..'))
HUB = os.path.abspath(os.path.join(CH, '..'))
REG = os.path.join(CH, 'data', 'xsig_registry.json')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
import tvpicks as TV

BASE = ['rsi', 'dist', 'mom', 'vol', 'r30', 'r70']
CTRL = ['low20', 'drop2']


def committed(path):
    rel = os.path.relpath(path, HUB)
    r = subprocess.run(['git', '-C', HUB, 'log', '-1', '--format=%cI', '--', rel], capture_output=True, text=True)
    dirty = subprocess.run(['git', '-C', HUB, 'diff', '--quiet', 'HEAD', '--', rel]).returncode != 0
    return (r.stdout.strip() or None), dirty


def fn(c):
    f = getattr(TV, c['func'])
    kw = c.get('kwargs') or {}
    def g(d, spy):
        x = (f(d, spy, **kw) if c.get('spy') else f(d, **kw))[c['col']]
        if x.dtype != bool and x.dtype != object and c.get('gt') is not None:   # 연속값이면 사전 등록한 문턱(gt)으로 켜짐
            x = x > float(c['gt'])
        return x.fillna(False).astype(bool)
    return g


def lookahead_ok(f, data, spy, k=15):
    """자른 자료로 계산한 마지막 값 = 전체 계산의 그 날 값(미래를 안 봄)."""
    bad = 0
    for t in list(data)[:k]:
        d = data[t]; full = f(d, spy)
        for cut in (len(d) // 3, len(d) // 2, len(d) - 300, len(d) - 61):
            if cut < 300: continue
            part = f(d.iloc[:cut], spy.loc[:d.index[cut - 1]])
            bad += int(bool(part.iloc[-1]) != bool(full.iloc[cut - 1]))
    return bad == 0, bad


def window_ok(f, data, spy, k=15, bars=1000):
    """서버 매일 계산(최근 1000봉)과 전체 계산이 최근 200일 같은지."""
    bad = 0
    for t in list(data)[:k]:
        d = data[t]
        if len(d) < bars + 200: continue
        a = f(d, spy).iloc[-200:]; b = f(d.iloc[-bars:], spy.iloc[-bars - 300:]).iloc[-200:]
        bad += int((a.to_numpy() != b.to_numpy()).sum())
    return bad == 0, bad


def ge(v, thr, sg=1):
    """v*sg ≥ thr. 값이 없으면(None) 미달."""
    return v is not None and v * sg >= thr


def z_bonf(N):
    return statistics.NormalDist().inv_cdf(1 - 0.05 / (2 * max(1, N)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('prereg')
    ap.add_argument('--max', type=int, default=0)
    ap.add_argument('--since', default='2004-01-01')
    ap.add_argument('--dry', action='store_true', help='등록부 안 고침(코드 점검용)')
    ap.add_argument('--min-events', type=int, default=200)
    ap.add_argument('--local', action='store_true', help='chart/data/t 320봉으로 코드만 점검(--dry와 함께)')
    a = ap.parse_args()
    P0 = json.load(open(a.prereg, encoding='utf-8'))
    when, dirty = committed(a.prereg)
    if not a.dry and (not when or dirty):
        sys.exit('사전 등록 파일이 커밋되지 않았거나 커밋 뒤 고쳐졌습니다 — 먼저 커밋하고 돌리세요(규칙 C1)')
    reg = json.load(open(REG, encoding='utf-8')); th = reg['thresholds']
    C = P0['candidates'][:th.get('max_new_per_month', 5)]
    known = {s['id'] for s in reg['signals']}
    C = [c for c in C if c['id'] not in known] if not a.dry else C
    if not C:
        print('새 후보 없음(이미 판정했거나 비어 있음) — 끝'); return
    N = int(reg.get('N_tests', 0)) + sum(int(c.get('variants', 1)) for c in C)
    t_main = max(3.3, z_bonf(N))
    U = json.load(open(os.path.join(CH, 'db', 'universe.json')))
    tick = [x['t'] for x in U['list'] if not x.get('auto')]
    if a.max: tick = tick[:a.max]
    sectors = {x['t']: x.get('sector', '?') for x in U['list']}
    data = TV.load(tick + ['SPY'], a.since, local=a.local)
    spy = data.pop('SPY')
    F = {c['id']: fn(c) for c in C}
    checks = {cid: {'lookahead': lookahead_ok(f, data, spy), 'window': window_ok(f, data, spy)} for cid, f in F.items()}
    rows = []
    for t in list(data):
        d = data.pop(t)   # 원자료는 쓰고 바로 버림
        d = d[~d.index.duplicated()]
        if len(d) < (300 if a.local else 400): continue
        r14 = TV.rsi(d['c'], 14); ret = d['c'].pct_change(); vol20 = ret.rolling(20).std()
        cols = {'ex20': TV.fwd_excess(d, spy, 20), 'ex60': TV.fwd_excess(d, spy, 60), 'rsi': r14,
                'dist': d['c'] / d['c'].rolling(200).mean() - 1, 'mom': d['c'].shift(21) / d['c'].shift(252) - 1, 'vol': vol20,
                'r30': (r14 < 30).astype(float), 'r70': (r14 > 70).astype(float),
                'low20': (d['c'] <= d['c'].rolling(20).min()).astype(float), 'drop2': (ret < -2 * vol20.shift()).astype(float)}
        for cid, f in F.items():
            try:
                s = f(d, spy)
            except Exception:
                s = pd.Series(False, index=d.index)
            cols[cid] = s.astype(float); cols[cid + '_first'] = (s & ~s.shift(1, fill_value=False)).astype(float)
        df = pd.DataFrame({k: v.to_numpy(np.float32) for k, v in cols.items()}); df['date'] = d.index; df['sec'] = sectors.get(t, '?')
        rows.append(df.iloc[60 if a.local else 250:].dropna())
    P = pd.concat(rows, ignore_index=True); del rows
    P['q'] = P['date'].dt.to_period('Q').astype(str); P['yr'] = P['date'].dt.year
    for y in ('ex20', 'ex60'):
        P[y + 's'] = P[y] - P.groupby(['date', 'sec'])[y].transform('mean')
    isn, oos = P['date'] < pd.Timestamp(TV.SPLIT), P['date'] >= pd.Timestamp(TV.SPLIT)
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    res = {'month': P0.get('month'), 'prereg': os.path.relpath(a.prereg, HUB), 'prereg_committed': when, 'N_tests': N, 't_main': round(t_main, 2), 'cand': {}}
    for c in C:
        cid, h, sg = c['id'], int(c.get('horizon', 60)), int(c.get('expect_sign', 1))
        me = float(c.get('min_effect_pct') or th['min_effect_pct'][str(h)])
        y = f'ex{h}'; ctrl = BASE + CTRL
        if P[cid].sum() < a.min_events:
            res['cand'][cid] = {'pass': False, 'fail': [f'사건 {a.min_events}건 미만'], 'n': int(P[cid].sum())}; continue
        T = {'main': TV.fe_reg(P, y, cid, ctrl, 'q'),
             'is': TV.fe_reg(P[isn], y, cid, ctrl, 'q'), 'oos': TV.fe_reg(P[oos], y, cid, ctrl, 'q'),
             'sec_is': TV.fe_reg(P[isn], y + 's', cid, ctrl, 'q'), 'sec_oos': TV.fe_reg(P[oos], y + 's', cid, ctrl, 'q'),
             'first_is': TV.fe_reg(P[isn], y, cid + '_first', ctrl, 'q'), 'first_oos': TV.fe_reg(P[oos], y, cid + '_first', ctrl, 'q')}
        T = {k: tuple(None if isinstance(x, float) and x != x else x for x in v) for k, v in T.items()}   # NaN → None(브라우저 JSON이 깨지지 않게)
        nq = int(P.loc[P[cid] > 0, 'q'].nunique())
        yrs = [TV.fe_reg(Q, y, cid, ctrl, 'q')[0] for _, Q in P.groupby('yr') if Q[cid].sum() >= 50]
        share = sum((v * sg) > 0 for v in yrs) / max(1, len(yrs))
        fail = []   # 비교는 'not (≥ 기준)' 꼴 — 사건 0건·값 없음(None)이면 미달로 떨어지게
        if nq < 12: fail.append(f'사건이 있는 분기 {nq}개 < 12 (군집 표준오차를 믿을 수 없음)')
        if not ge(T['main'][1], t_main, sg): fail.append(f"주 기간 t {T['main'][1]} < {round(t_main, 2)}")
        for k in ('is', 'oos'):
            if not ge(T[k][1], th['t_each'], sg): fail.append(f"{'표본 안' if k == 'is' else '표본 밖'} t {T[k][1]} < {th['t_each']}")
            if not ge(T['sec_' + k][1], th['t_sector'], sg): fail.append(f"섹터 조정 {k} t {T['sec_' + k][1]} < {th['t_sector']}")
            if not ge(T['first_' + k][1], th['t_first'], sg): fail.append(f"첫날만 {k} t {T['first_' + k][1]} < {th['t_first']}")
        if not (share >= th['years_sign']): fail.append(f'해마다 같은 부호 {round(share * 100)}% < {round(th["years_sign"] * 100)}%')
        if not ge(T['main'][0], me, sg): fail.append(f"효과 {T['main'][0]}%p < {me}%p")
        if not checks[cid]['lookahead'][0]: fail.append(f"룩어헤드 검사 불일치 {checks[cid]['lookahead'][1]}")
        if not checks[cid]['window'][0]: fail.append(f"1000봉 값 일치 검사 불일치 {checks[cid]['window'][1]}")
        res['cand'][cid] = {'pass': not fail, 'fail': fail, 'tests': T, 'years_share': round(share, 2)}
    os.makedirs(os.path.join(CH, 'db', 'xsig', 'gate'), exist_ok=True)
    json.dump(res, open(os.path.join(CH, 'db', 'xsig', 'gate', f"{P0.get('month', today.strftime('%Y-%m'))}{'-dry' if a.dry else ''}.json"), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if a.dry:
        print(json.dumps(res, ensure_ascii=False)[:3000]); return
    # 등록부 반영
    nshadow = 0
    for c in C:
        r = res['cand'][c['id']]; T = r.get('tests', {})
        ev = {f'ex{c.get("horizon", 60)}_fe_q': {'is': list(T['is'][:2]), 'oos': list(T['oos'][:2])},
              f'ex{c.get("horizon", 60)}_sector': {'is': list(T['sec_is'][:2]), 'oos': list(T['sec_oos'][:2])},
              f'first_day_ex{c.get("horizon", 60)}': {'is': list(T['first_is'][:2]), 'oos': list(T['first_oos'][:2])}} if T else {}
        if T: ev['years_pos' if int(c.get('expect_sign', 1)) > 0 else 'years_neg'] = r['years_share']
        s = {k: c.get(k) for k in ('id', 'name', 'plain', 'side', 'horizon', 'expect_sign', 'min_effect_pct', 'what', 'how', 'limits', 'formula', 'params', 'source')}
        s['impl'] = {k: c.get(k) for k in ('func', 'col', 'kwargs', 'spy', 'gt')}
        s.update(rev=1, hide=False, evidence=ev, round=P0.get('month'))
        if r['pass']:
            nshadow += 1
            s.update(status='shadow', shadow_start=str(today + dt.timedelta(days=1)), review_after=str(today + dt.timedelta(days=183)),
                     why_status=f"그림자: {P0.get('month')} 관문 통과. 6개월·독립 300건 실시간 성적 뒤 자동 판정.")
        else:
            s.update(status='rejected', why_status='기각: ' + '; '.join(r['fail'][:4]))
        reg['signals'].append(s)
    reg['N_tests'] = N
    reg.setdefault('rounds', []).append({'month': P0.get('month'), 'candidates': len(C), 'by': P0.get('by', ''), 'tests': N,
                                         'shown': 0, 'shadow': nshadow, 'rejected': len(C) - nshadow, 'gate': f"chart/db/xsig/gate/{P0.get('month')}.json"})
    reg.setdefault('changes', []).append({'date': str(today), 'what': f"{P0.get('month')} 월간 관문: 후보 {len(C)} → 그림자 {nshadow}, 기각 {len(C) - nshadow} (누적 검정 {N})"})
    reg['updated'] = str(today)
    json.dump(reg, open(REG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('관문 끝', {k: v['pass'] for k, v in res['cand'].items()})


if __name__ == '__main__':
    main()
