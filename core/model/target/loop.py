"""Seok's Bridge 목표 규칙 — 매일 돌리는 피드백 루프 (서버 실행기 작업 bridge-target, 화~토 06:20·06:36 KST)

세 모델은 서로 다른 로직(2026-12-02 선생님 "3가지 모델이 각각의 서로 다른 로직에 의해 움직여야지"):
- Keel(연 12%·낙폭 −15%)      rules.py      느린 추세(150일선) + 목표 변동성, 주식 최대 80%, 남는 돈은 국채(추세 꺾이면 현금)
- Alpha(연 15%·−25%)          strategies.py 성장 ETF 모멘텀 회전 상위 3개, SPY 150일선 관문
- Spinnaker(연 25%·−40%)      strategies.py 두 속도 레버리지: QQQ 50일선 위 1배, 150일선 위 최대 2배(TQQQ)

매일    : 시세 갱신 → 오늘 마감 신호·다음 장 목표 비중 → 실전 추적(live.json) → today.json·ledger.csv
분기    : 그 분기 첫 실행에서 후보 묶음(candidates.py) 전체를 그날까지 자료로 다시 채점 → 교체 조건이면 교체, state.json log에 기록
반기    : 1·7월 첫 실행에서 진단(today.json diagnosis) — 실전 연환산·낙폭 사용률 vs 목표

교체 조건: (a) 지금 설정의 학습 낙폭이 한도의 85%를 넘거나 (b) 새 1등의 학습 연수익이 1%p 넘게 앞설 때만. 분기당 1회.
후보 묶음을 넓히는 것은 2007~ 전진검증에서 지금보다 나을 때만, 선생님 승인 뒤(넓히기만 하면 과최적화로 나빠졌음).
낙폭 방어(경고·위험 단계)는 설정과 무관하게 매일 먼저 작동한다.
"""
import json, os, sys, itertools
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rules as E
import strategies as S
from candidates import G

TICKERS = ['SPY', 'QQQ', 'IEF', 'VFITX', '^IRX', 'QLD', 'TQQQ', 'GLD', 'BIL', 'SMH', 'XLK', 'XLY', 'XLC', 'IWM']
CACHE = os.path.join(os.environ.get('RUNNER_CACHE', '/tmp'), 'bridge_target_px.csv')
P = lambda f: os.path.join(HERE, f)
MARGIN, HYST = 0.85, 0.01
VALID = {  # 2007~ 분기 재선택 전진검증(모의, 비용 반영) — 2026-12-02 작성. 후보 묶음을 바꾸면 다시 잰다
    'Keel': dict(oos=[0.093, 0.127], ten=[0.111, 0.126], bench='SPY', mwin=0.44, mp10=-0.033),
    'Alpha': dict(oos=[0.125, 0.212], ten=[0.159, 0.212], bench='SPY', mwin=0.51, mp10=-0.051),
    'Spinnaker': dict(oos=[0.155, 0.408], ten=[0.214, 0.268], bench='QQQ', mwin=0.49, mp10=-0.056)}
# 단기 점검(12/2 선생님 "1달 성과부터 지수와 비교해 볼테니 감안해서"): mwin=2007~ 비교 지수를 이긴 달 비율, mp10=지수 대비 월 성적 하위 10%(정상 범위의 아래 끝).
# 실전 월 성적이 mp10보다 나쁜 달이 3달 연속이면 분기를 기다리지 않고 다음 실행에서 재선택한다(조기 재선택).
# 12/2 시험: 분기 재선택 점수에 월간 지수 대비 성적을 넣거나 Alpha에 S&P 바닥 몫을 두는 안은 낙폭만 키우고 월 성적은 거의 못 바꿔 넣지 않았다.
LOGIC = {'Keel': '느린 추세 + 목표 변동성: SPY·QQQ 반반, 150일선 위일 때만, 주식 최대 80%, 남는 돈은 국채(추세가 꺾이면 단기 국채)',
         'Alpha': '성장 ETF 모멘텀 회전: QQQ·SMH·XLK·XLY·XLC·SPY·IWM 중 3·6·12개월 수익 평균 상위 3개를 월말에 교체. SPY가 150일선 −2% 아래로 내려가면 국채·단기 국채로, +2% 위로 올라오면 그날 다시 고름',
         'Spinnaker': '두 속도 레버리지: QQQ가 50일선 위면 1배, 150일선 위면 변동성 목표로 최대 2배(넘는 몫은 TQQQ). 둘 다 아래면 국채·단기 국채'}
QSLOT = {1.0: 'QQQ', 2.0: 'QLD', 3.0: 'TQQQ'}
LIVE_START = '2026-12-01'


def prices():
    import yfinance as yf
    old = pd.read_csv(CACHE, index_col=0, parse_dates=True) if os.path.exists(CACHE) else None
    if old is not None and set(TICKERS) - set(old.columns):
        old = None  # 새 종목이 생기면 처음부터 받음
    start = '1993-01-01' if old is None else str((old.index[-1] - pd.Timedelta(days=12)).date())
    new = yf.download(TICKERS, start=start, progress=False, auto_adjust=True)['Close']
    new.index = pd.to_datetime(new.index).tz_localize(None)
    # 야후가 이미 받은 날을 빈 칸으로 돌려줄 때가 있다(12/2 11:32 — 12/1 줄이 통째로 비어 하루 전 자료로 되돌아감). 새 값이 있는 칸만 덮는다
    df = new if old is None else new.combine_first(old).sort_index()
    df = df[[c for c in TICKERS if c in df]]
    if df[['SPY', 'QQQ']].iloc[-1].isna().any():
        df = df.iloc[:-1]  # 마지막 줄이 덜 찼으면 버림
    ny = pd.Timestamp.now(tz='America/New_York')
    if df.index[-1].date() >= ny.date() and ny.hour * 60 + ny.minute < 16 * 60 + 20:
        df = df.iloc[:-1]  # 미국장이 아직 열려 있으면 오늘 줄(장중 값)은 쓰지 않는다 — 12/2 04:30 사고
    df.to_csv(CACHE)
    return df


class Data:
    def __init__(self, px):
        self.px = px; self.dK = E.load(px); self.sp, self.sr, _ = S.prep(px)

    def run(self, k, cfg):
        cap = E.TARGETS[k][1]
        if k == 'Keel':
            s, W, X, Gd = E.run(self.dK, dict(cfg), cap, return_detail=True)
            w = W.iloc[-1]; L = cfg['lev'] if X.iloc[-1] > w['spy'] + w['qqq'] + 1e-9 else 1.0
            return s, holdings(w, L), int(Gd.iloc[-1]), float(X.iloc[-1])
        s, W, Gd = S.run(k, self.sp, self.sr, dict(cfg), detail=True)
        w = W.iloc[-1]; h = {}
        for a, v in w.items():
            if v > .005:
                t = {'CASH': 'BIL', 'QQQx3': 'TQQQ', 'QQQx2': 'QLD'}.get(a, a); h[t] = round(float(v), 4)
        expo = sum(v * (3 if a == 'QQQx3' else 2 if a == 'QQQx2' else 1) for a, v in w.items() if a not in ('CASH', 'IEF', 'GLD'))
        return s, h, int(Gd.iloc[-1]), float(expo)


def score(d, k, cfg):
    st = E.stats(d.run(k, cfg)[0])
    return st['cagr'], st['mdd']


def review(d, k, cur):
    cap = E.TARGETS[k][1]; best = None
    for v in itertools.product(*G[k].values()):
        c = dict(zip(G[k].keys(), v)); C, M = score(d, k, c)
        if M <= MARGIN * cap and (best is None or C > best[1]):
            best = (c, C, M)
    cC, cM = score(d, k, cur)
    if best and cM > MARGIN * cap:
        return best[0], f'지금 설정 학습 낙폭 {cM:.1%}가 여유선(한도의 85%) 넘음'
    if best and best[1] > cC + HYST and best[0] != cur:
        return best[0], f'새 설정 학습 연수익 {best[1]:.1%} > 지금 {cC:.1%} + 1%p'
    return cur, None


def holdings(w, L):
    h = {}
    if w['spy'] > .005: h['SPY'] = w['spy']
    if w['qqq'] > .005: h[QSLOT[L]] = w['qqq']
    if w['bond'] > .005: h['IEF'] = w['bond']
    if w['gold'] > .005: h['GLD'] = w['gold']
    if w['cash'] > .005: h['BIL'] = w['cash']
    return {a: round(float(v), 4) for a, v in h.items()}


def track(live, px, today_hold):
    """실전 추적: 어제 정한 비중 × 오늘 실제 ETF 수익률(종가 체결 가정, 비용 0.05%)"""
    r = px.pct_change()
    r['BIL'] = r['BIL'].fillna((px['^IRX'].ffill() / 100 / 252).shift(1))
    dates = [x for x in r.index if str(x.date()) > live['dates'][-1]]
    for dt in dates:
        live['dates'].append(str(dt.date()))
        for k in live['nav']:
            w = live['w'][k]
            ret = sum(v * (0 if pd.isna(r.at[dt, a]) else r.at[dt, a]) for a, v in w.items())
            live['nav'][k].append(round(live['nav'][k][-1] * (1 + ret), 2))
        for b in ('SPY', 'QQQ'):
            live['bench'][b].append(round(live['bench'][b][-1] * (1 + r.at[dt, b]), 2))
    for k, h in today_hold.items():
        turn = sum(abs(h.get(a, 0) - live['w'][k].get(a, 0)) for a in set(h) | set(live['w'][k]))
        if turn > 1e-9 and dates:
            live['nav'][k][-1] = round(live['nav'][k][-1] * (1 - 0.0005 * turn), 2)
        live['w'][k] = h
    return live


def main():
    px = prices()
    d = Data(px)
    today = d.dK.index[-1]
    try:
        prev = json.load(open(P('today.json'))).get('date')
    except Exception:  # noqa
        prev = None
    if prev and str(today.date()) < prev:
        print(f'시세가 {today.date()}까지뿐인데 이미 {prev} 결과가 있음 — 덮어쓰지 않고 끝냄(야후 자료 공백)'); return
    st = json.load(open(P('state.json')))
    qs = pd.Timestamp(today.year, 3 * ((today.month - 1) // 3) + 1, 1)
    early = st.get('early_due')  # 단기 점검이 건 조기 재선택
    due = pd.Timestamp(st['last_review']) < qs or bool(early)
    out = {'date': str(today.date()), 'made': pd.Timestamp.now(tz='Asia/Seoul').strftime('%Y-%m-%d %H:%M KST'),
           'note': '모의 규칙 모델. 투자 권유가 아님. 신호는 미국 종가 기준, 다음 장에 반영.', 'portfolios': {}}
    hold_all = {}
    for k, (t, cap) in E.TARGETS.items():
        cur = st['cfg'][k]
        if due:
            new, why = review(d, k, cur)
            if early and k in early.get('models', []) and not why:
                st['log'].append({'date': str(today.date()), 'portfolio': k, 'from': cur, 'to': cur, 'why': f"조기 재선택({early['why']}) — 다시 채점했지만 더 나은 설정이 없어 그대로"})
            if why:
                st['log'].append({'date': str(today.date()), 'portfolio': k, 'from': cur, 'to': new, 'why': (f"조기 재선택({early['why']}) — " if early else '') + why})
                cur = new
            st['cfg'][k] = cur
        s, hold_all[k], g_, X_ = d.run(k, cur)
        dd = 1 - s.iloc[-1] / s.cummax().iloc[-1]
        a10 = E.stats(s[s.index >= today - pd.DateOffset(years=10)])
        out['portfolios'][k] = dict(
            target=t, cap=cap, warn=cur['warn'], stop=cur['stop'],
            logic=LOGIC[k], validation=VALID[k], stage=['정상', '경고', '위험'][g_], exposure=round(X_, 3),
            holdings=hold_all[k], model_drawdown=round(float(dd), 4),
            sim_ten_year=dict(cagr=round(a10['cagr'], 4), mdd=round(a10['mdd'], 4)), config=cur)
    q, spy = px['QQQ'].dropna(), px['SPY'].dropna()
    U = [c for c in S.ROT_GROWTH if c in px]
    lb = st['cfg']['Alpha']['lb']
    mom = (sum(px[U] / px[U].shift(21 * m) - 1 for m in lb) / len(lb)).iloc[-1].dropna().sort_values(ascending=False)
    out['signals'] = {
        'SPY_vs_150': round(float(spy.iloc[-1] / spy.rolling(150).mean().iloc[-1] - 1), 4),
        'QQQ_vs_50': round(float(q.iloc[-1] / q.rolling(50).mean().iloc[-1] - 1), 4),
        'QQQ_vs_150': round(float(q.iloc[-1] / q.rolling(150).mean().iloc[-1] - 1), 4),
        'IEF_trend_up': bool(px['IEF'].iloc[-1] > px['IEF'].rolling(150).mean().iloc[-1]),
        'growth_momentum': {a: round(float(v), 4) for a, v in mom.items()}}
    # 실전 추적
    lp = P('live.json')
    live = json.load(open(lp)) if os.path.exists(lp) else None
    if live is None:
        live = {'start': LIVE_START, 'dates': [LIVE_START], 'nav': {k: [100.0] for k in E.TARGETS},
                'bench': {'SPY': [100.0], 'QQQ': [100.0]}, 'w': {k: {} for k in E.TARGETS}}
    live = track(live, px, hold_all)
    json.dump(live, open(lp, 'w'), ensure_ascii=False)
    for k in E.TARGETS:
        n = np.array(live['nav'][k]); out['portfolios'][k]['live'] = dict(
            since=live['start'], ret=round(float(n[-1] / n[0] - 1), 4),
            drawdown=round(float(1 - n[-1] / n.max()), 4), mdd=round(float((1 - n / np.maximum.accumulate(n)).max()), 4))
    # 기간별 성적(실전): 1개월(21거래일)·3개월(63)·연초 이후·1년(252) — 모델과 S&P·나스닥
    def per(n, back):
        n = np.array(n); b = max(0, len(n) - 1 - back)
        return round(float(n[-1] / n[b] - 1), 4)
    ds = live['dates']; y0 = next((i for i, x in enumerate(ds) if x[:4] == ds[-1][:4]), 0)
    y0 = max(0, y0 - 1) if y0 > 0 else 0
    for k in E.TARGETS:
        pr = {}
        for lab, back in (('1M', 21), ('3M', 63), ('YTD', len(ds) - 1 - y0), ('1Y', 252)):
            pr[lab] = {'m': per(live['nav'][k], back), 'SPY': per(live['bench']['SPY'], back), 'QQQ': per(live['bench']['QQQ'], back),
                       'days': min(back, len(ds) - 1)}
        out['portfolios'][k]['periods'] = pr
    # 월말 점검: 끝난 달마다 비교 지수 대비 성적을 적고, 정상 범위(mp10) 밖 뒤처짐이 3달 연속이면 조기 재선택을 건다
    mon = st.setdefault('monthly', {})
    idx_m = {}
    for i, x in enumerate(ds):
        idx_m.setdefault(x[:7], []).append(i)
    months = sorted(idx_m)
    for a, b in zip(months[:-1], months[1:]):  # 마지막(진행 중) 달은 빼고
        if a in mon:
            continue
        i0, i1 = max(0, idx_m[a][0] - 1), idx_m[a][-1]
        mon[a] = {}
        for k in E.TARGETS:
            bn = VALID[k]['bench']; mr = live['nav'][k][i1] / live['nav'][k][i0] - 1; br_ = live['bench'][bn][i1] / live['bench'][bn][i0] - 1
            mon[a][k] = dict(m=round(mr, 4), bench=bn, b=round(br_, 4), gap=round(mr - br_, 4), out_band=bool(mr - br_ < VALID[k]['mp10']))
    last3 = sorted(mon)[-3:]
    lag = [k for k in E.TARGETS if len(last3) == 3 and all(mon[m].get(k, {}).get('out_band') for m in last3)]
    if early:
        st.pop('early_due', None)
    elif lag and st.get('early_month') != last3[-1]:
        st['early_due'] = {'models': lag, 'why': f"{', '.join(lag)}가 {last3[0]}~{last3[-1]} 3달 연속 지수보다 정상 범위 밖으로 뒤처짐"}
        st['early_month'] = last3[-1]
    out['monthly'] = {m: mon[m] for m in sorted(mon)[-12:]}
    if due and today.month in (1, 7):
        out['diagnosis'] = {k: dict(live=out['portfolios'][k]['live'], target=E.TARGETS[k]) for k in E.TARGETS}
    if due and not early:
        st['last_review'] = str(today.date())
    out['changes'] = st['log'][-5:]
    json.dump(st, open(P('state.json'), 'w'), ensure_ascii=False, indent=1)
    json.dump(out, open(P('today.json'), 'w'), ensure_ascii=False, indent=1)
    new_row = not os.path.exists(P('ledger.csv'))
    if not new_row and open(P('ledger.csv')).read().splitlines()[-1].startswith(out['date'] + ','):
        print('오늘 줄이 이미 있음 — 장부는 건너뜀'); return
    with open(P('ledger.csv'), 'a') as f:
        if new_row:
            f.write('date,portfolio,stage,exposure,holdings,model_drawdown,live_nav\n')
        for k, p in out['portfolios'].items():
            hs = ' '.join(f'{a}:{v}' for a, v in p['holdings'].items())
            f.write(f"{out['date']},{k},{p['stage']},{p['exposure']},{hs},{p['model_drawdown']},{live['nav'][k][-1]}\n")
    print(json.dumps({k: (p['stage'], p['holdings']) for k, p in out['portfolios'].items()}, ensure_ascii=False))


if __name__ == '__main__':
    main()
