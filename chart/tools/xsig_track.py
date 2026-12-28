"""검증된 보조 신호(xsig) 실시간 채점·자동 올림/내림 — 협의 최종안 core/council/2026-12-13-chart-ta/final.md C절 3~5 (규칙 chart/XSIG.md)

  python3 chart/tools/xsig_track.py                 # 채점 + 규칙대로 상태 바꿈(등록부 chart/data/xsig_registry.json 고침)
  python3 chart/tools/xsig_track.py --dry           # 채점만, 등록부 안 고침
  python3 chart/tools/xsig_track.py --promote ID --review 경로1,경로2   # 올림 준비(ready)된 신호를 GPT·Fable 검토 기록과 함께 표시로

읽는 것: chart/data/xsig/log/<기준일>.json(chart-daily가 매일 씀: 켜진 종목), 공동 시세 풀(core/data/prices.py get_daily, 조정가),
        chart/data/index.json(섹터). 쓰는 것: 등록부 signals[].live, 상태 바뀌면 changes 한 줄, chart/db/xsig/track/<YYYY-MM>.json.

채점 방법(백테스트와 같게): 켜진 날 t 종가 신호 → t+1 시가 진입 → 주 기간 H거래일 뒤 종가. 수익 − 같은 기간 SPY − 왕복 비용 0.2%.
  독립 사건: 같은 종목은 H거래일 간격(앞 사건이 끝난 뒤의 첫 켜짐만). 결과가 확정된(H일 지난) 사건만 센다.
  섹터 조정: 같은 진입일·같은 섹터의 (신호와 무관한) 전 종목 평균 초과수익을 뺀다.
  t: 진입 달로 묶은 군집 표준오차(상수 회귀).
메모리: 종가만 float32로 들고 감(종목 520 × 최근 약 2년) — 100MB 안쪽.
"""
import argparse, datetime as dt, glob, json, math, os, sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CH = os.path.abspath(os.path.join(HERE, '..'))
HUB = os.path.abspath(os.path.join(CH, '..'))
REG = os.path.join(CH, 'data', 'xsig_registry.json')
LOG = os.path.join(CH, 'data', 'xsig', 'log')
OUT = os.path.join(CH, 'db', 'xsig', 'track')
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
COST = 0.002   # 왕복


def kst_today():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()


def months_between(a, b):
    return (b.year - a.year) * 12 + (b.month - a.month) - (1 if b.day < a.day else 0)


def load_px(tickers, since):
    """{t: DataFrame(o, c) float32} — 조정가."""
    import prices
    res = prices.get_daily(sorted(set(tickers)), since=since, app='xsig_track', allow_fetch=True, workers=6)
    out = {}
    for t, rows in res.items():
        if not rows:
            continue
        df = pd.DataFrame(rows)
        idx = pd.to_datetime(df['date'])
        c = pd.to_numeric(df['close'], errors='coerce'); a = pd.to_numeric(df.get('adjclose', c), errors='coerce').fillna(c)
        f = (a / c).fillna(1.0)
        o = pd.to_numeric(df['open'], errors='coerce') * f
        out[t] = pd.DataFrame({'o': o.to_numpy(np.float32), 'c': a.to_numpy(np.float32)}, index=idx).dropna().sort_index()
        out[t] = out[t][~out[t].index.duplicated()]
    return out


def fwd(df, d, h):
    """d일 신호 → 다음 거래일 시가 진입, h거래일 뒤 종가. 확정 안 됐으면 None. 반환 (진입일, 수익)."""
    i = df.index.searchsorted(pd.Timestamp(d), side='right')
    if i + h - 1 >= len(df):
        return None
    o = float(df['o'].iloc[i]); c = float(df['c'].iloc[i + h - 1])
    return (df.index[i], c / o - 1) if o > 0 else None


def cluster_t(x, g):
    x = np.asarray(x, float); n = len(x)
    if n < 3:
        return 0.0
    m = x.mean(); u = x - m
    S = pd.Series(u).groupby(np.asarray(g)).sum().to_numpy()
    k = len(S)
    se = math.sqrt((S ** 2).sum() * (k / max(1, k - 1))) / n
    return float(m / se) if se > 0 else 0.0


def score(sig, logs, px, sec, spy, today):
    h = int(sig.get('horizon', 60))
    start = sig.get('shown_at') if sig.get('status') == 'shown' and sig.get('shown_at') else sig.get('shadow_start')
    start = start or '2099-01-01'
    last_end = {}
    ev = []
    for day in sorted(logs):
        if day < start:
            continue
        for t in logs[day].get(sig['id'], []):
            df = px.get(t)
            if df is None:
                continue
            i = df.index.searchsorted(pd.Timestamp(day))
            if t in last_end and i <= last_end[t]:
                continue   # 앞 사건이 끝나기 전 → 독립 아님
            last_end[t] = i + h
            r = fwd(df, day, h)
            if r is None:
                continue
            e, ret = r
            s = fwd(spy, day, h)
            if s is None:
                continue
            ev.append({'t': t, 'd': day, 'e': e, 'x': ret - s[1] - COST, 'sec': sec.get(t, '?')})
    if not ev:
        return {'n': 0, 'asof': str(today)}
    E = pd.DataFrame(ev)
    # 섹터 조정: 같은 진입일·같은 섹터 전 종목 h일 초과수익 평균(사건 무관 기준선)
    base = {}
    for (e, s_), _ in E.groupby(['e', 'sec']):
        xs = []
        for t, df in px.items():
            if sec.get(t, '?') != s_ or t == 'SPY':
                continue
            i = df.index.searchsorted(e)
            if i >= len(df) or df.index[i] != e or i + h - 1 >= len(df):
                continue
            o = float(df['o'].iloc[i]); c = float(df['c'].iloc[i + h - 1])
            if o > 0:
                xs.append(c / o - 1)
        sp = fwd(spy, e - pd.Timedelta(days=1), h)
        base[(e, s_)] = (np.mean(xs) - (sp[1] if sp else 0) - COST) if xs else 0.0
    E['xs'] = E['x'] - [base[(a, b)] for a, b in zip(E['e'], E['sec'])]
    E['m'] = E['e'].dt.to_period('M').astype(str)
    y12 = E[E['e'] >= pd.Timestamp(today) - pd.Timedelta(days=365)]
    return {'n': int(len(E)), 'months': int(E['m'].nunique()), 'mean': round(float(E['x'].mean() * 100), 3),
            'sec_mean': round(float(E['xs'].mean() * 100), 3), 't': round(cluster_t(E['xs'], E['m']), 2),
            'coef': round(float(E['xs'].mean() * 100), 3),
            'n12': int(len(y12)), 'sec_mean12': round(float(y12['xs'].mean() * 100), 3) if len(y12) else None,
            'first': str(E['d'].min()), 'last': str(E['d'].max()), 'asof': str(today)}


def decide(sig, L, th, today):
    """규칙 C3~C5. 반환 (새 상태 또는 None, 까닭)."""
    sg = int(sig.get('expect_sign', 1)); st = sig.get('status')
    me = float(sig.get('min_effect_pct') or th['min_effect_pct'].get(str(sig.get('horizon', 60)), 0.4))
    n, t, cm = L.get('n', 0), L.get('t', 0.0), L.get('sec_mean') or 0.0
    # 내림(C5): 실시간 150건 이상에서 반대 부호 |t|≥1.0, 또는 최근 12개월 부호 반전(50건 이상)
    if st in ('shown', 'shadow') and n >= th['demote_min_events'] and t * sg <= -th['demote_t']:
        return 'retired', f'실시간 {n}건 반대 방향(t {t})'
    if st == 'shown' and L.get('n12', 0) >= 50 and (L.get('sec_mean12') or 0) * sg < 0:
        return 'retired', f"최근 12개월 {L['n12']}건 부호 반전({L['sec_mean12']}%p)"
    if st == 'shadow':
        s0 = dt.date.fromisoformat(sig.get('shadow_start', '2099-01-01'))
        ok = (months_between(s0, today) >= th['shadow_min_months'] and n >= th['shadow_min_events'] and L.get('months', 0) >= 6
              and cm * sg > 0 and abs(cm) >= me / 2 and t * sg >= th['promote_t'])
        if ok:
            return 'ready', f'올림 조건 충족(사건 {n}, 섹터 조정 {cm}%p, t {t}) — GPT·Fable 검토 기록 뒤 표시'
        if months_between(s0, today) >= 18:                          # 사건이 300건에 못 미쳐도 내린다(XSIG.md 5절 C5)
            return 'retired', f'그림자 18개월에도 올림 조건 미달(사건 {n}, t {t})'
    return None, ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--promote')
    ap.add_argument('--review', default='')
    a = ap.parse_args()
    reg = json.load(open(REG, encoding='utf-8'))
    th = reg['thresholds']; today = kst_today()
    S = {s['id']: s for s in reg['signals']}
    if a.promote:
        s = S[a.promote]
        if s.get('track') == 'council':
            sys.exit('이 신호는 협의 판정 신호(track: council)라 자동 올림 길을 쓰지 않습니다 — chart/TURNPTS.md')
        if not (s.get('live') or {}).get('ready') or not a.review:
            sys.exit('올림 준비(ready) 상태와 검토 기록 경로(--review)가 둘 다 있어야 합니다')
        s.update(status='shown', shown_at=str(today), review=a.review.split(','))
        reg.setdefault('changes', []).append({'date': str(today), 'what': f"{s['name']}({s['id']}) 그림자 → 표시(검토 {a.review})"})
        reg['updated'] = str(today)
        json.dump(reg, open(REG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('표시로 올림', a.promote); return
    # track:"council"(변곡점 회차 panic_rebound_loser 등) — 판정 규칙이 협의 기록에 따로 있어(자동 올림·내림 없음) 여기서 채점·상태 변경을 하지 않는다.
    live = [s for s in reg['signals'] if s.get('status') in ('shadow', 'shown') and s.get('track') != 'council']
    logs = {}
    for f in sorted(glob.glob(os.path.join(LOG, '*.json'))):
        try:
            j = json.load(open(f)); logs[j['asof']] = j.get('on', {})
        except Exception:
            pass
    rep = {'asof': str(today), 'days_logged': len(logs), 'signals': {}}
    if live and logs:
        ix = json.load(open(os.path.join(CH, 'data', 'index.json'), encoding='utf-8'))
        sec = {r['t']: r.get('s') or '?' for r in ix.get('list', []) if not r.get('auto')}
        since = (min(dt.date.fromisoformat(min(logs)), today) - dt.timedelta(days=10)).isoformat()
        px = load_px(list(sec) + ['SPY'], since)
        spy = px.get('SPY')
        for s in live:
            L = score(s, logs, px, sec, spy, today) if spy is not None else {'n': 0, 'err': 'SPY 없음'}
            new, why = decide(s, L, th, today)
            L['ready'] = new == 'ready'
            if L['ready']:
                L['ready_why'] = why
            s['live'] = L
            rep['signals'][s['id']] = dict(L, status=s['status'], action=new, why=why)
            if new == 'retired' and not a.dry:
                s.update(status='retired', retired_at=str(today), why_status=why, relist_after=str(today + dt.timedelta(days=183)))
                reg.setdefault('changes', []).append({'date': str(today), 'what': f"{s['name']}({s['id']}) 자동 내림 — {why}"})
    if not a.dry:
        reg['updated'] = str(today)
        json.dump(reg, open(REG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        os.makedirs(OUT, exist_ok=True)
        json.dump(rep, open(os.path.join(OUT, f'{today:%Y-%m}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False)[:2000])


if __name__ == '__main__':
    main()
