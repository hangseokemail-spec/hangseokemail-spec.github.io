#!/usr/bin/env python3
"""기준판 판정 엔진 — current.json을 읽어 매일 한 번 계산 → core/criteria/state.json (2026-12-20 B 실행기, 첫 기준판 2026-12-council).

★ 2026-12-21 포트 v2(석스님 12/20 11:16 A안): current.json에 portfolio_v2가 있으면 RULES_V 2 — 주문은 port_v2.py(축80·회전3,
그 주 마지막 거래일 종가 판정)만 낸다. 아래 v1 계산(안전층 출구·테마 감지기·QQQ 3단·고변동 신규주)은 '참고' 칸으로만 남고 주문을 내지 않는다.
주문표는 점검일(그 주 마지막 거래일 종가가 들어온 날)에만 — 권고 있는 주는 한 장, 없는 주는 [유지] 한 줄(final.md 4절).

    python3 core/criteria/engine/judge.py                 # 허브 stock/data/px 마지막 종가로 계산 → state.json (바뀐 날만 notify/out 주문표)
    python3 core/criteria/engine/judge.py --asof 2026-12-18 --no-notify --out /tmp/s.json   # 그날까지 자료만으로(미래값 없이)
    python3 core/criteria/engine/judge.py --print         # 쓰지 않고 요약만

공개 허브다 — 자산·테마 수준만. 보유·수량·계좌는 쓰지 않는다(계좌별 주문은 비공개 seoks-ledger 쪽 스크립트가 state.json을 읽어 만든다).
실행 명세(current.json execution_spec — 바꾸면 RULES_V를 올린다):
- 출구: t 종가 <= t−10 종가 × 0.97 → t+1 종가 그 자산 몫 전부(100%) 덜기 → 갈아탈 곳 a4.
- 다시 들기: t 종가 > max(t−20 … t−1 종가) → t+1 종가 다시 들기. SMH는 200일선 아래면 반 몫(50%) — 다시 200일선 위면 그날 한 번에 전부.
- 갈아탈 곳 a4: 방어주 바구니(XLP·XLU·XLV 같은 몫, 바구니에도 같은 출구) — 바구니가 출구 상태이거나 SPY < 200일선이면 초단기채(SHY).
- 우선순위: 1 안전층 출구 · 2 새 위험 차단(1단 경계·달력 멈춤) · 3 안전층 다시 들기 · 4 전술 진입(반등·돌파). 같은 자산·같은 재원에서 부딪치면 위가 이기고,
  2는 4(그리고 달력 멈춤이 걸린 그 종목의 3)를 막는다. 같은 입력이면 같은 주문(결정적).
- 크기 규칙(석스님 12/20 09:36): 모든 주문은 전부(100%) 또는 절반(50%) 한 번에. 나눠 사기·나눠 팔기 없음.
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PX = os.path.join(HUB, 'stock', 'data', 'px')
CUR = os.path.join(HUB, 'core', 'criteria', 'current.json')
STATE = os.path.join(HUB, 'core', 'criteria', 'state.json')
NOTIFY = os.path.join(HUB, 'core', 'notify', 'out')
PROJ = os.environ.get('JUDGE_PROJECTS') or os.path.join(HUB, 'projects.json')   # 휴장 달력 — 가상 회차만 사본을 씀(달력 잘못 시험)
HOLDF = os.path.join(HUB, 'core', 'criteria', 'hold.json')   # 어느 갈래든 '확인 중'이 나가 있으면 여기 한 곳에 — 계좌 표가 이것을 보고 거둠(아스트라 12/22 ③)
RULES_V = 1
KST = dt.timezone(dt.timedelta(hours=9))

ASSETS = ['QQQ', 'SMH']
DEF_BASKET = ['XLP', 'XLU', 'XLV']
SECT = ['XLK', 'XLE', 'XLF', 'XLI', 'XLB', 'XLY', 'XLP', 'XLU', 'XLV', 'XLRE', 'XLC']
BOND = 'SHY'
CORE = 0.2          # current.json safety_exit.dial.chosen.core_always_hold
DIAL = 0.5          # semis_share 50
# 테마 19묶음 — core/council/2026-12-19-speed/bt/flow_lib.py THEMES 그대로(주간 회의가 바꾸면 여기도)
THEMES = {
    '메모리·저장': 'MU SNDK WDC STX', '반도체 장비': 'AMAT LRCX KLAC ASML', 'AI 연산칩': 'NVDA AMD ARM QCOM', '네트워크칩': 'AVGO MRVL CRDO ALAB RMBS',
    '아날로그칩': 'TXN ADI NXPI ON', '파운드리': 'TSM INTC', '광·네트워크장비': 'ANET LITE COHR CIEN GLW APH CSCO', 'AI 서버·냉각': 'DELL HPE SMCI VRT FIX',
    '전력·원전': 'ETN PWR CEG VST NRG BE GEV OKLO SMR CCJ', '소프트웨어': 'ORCL IBM CRM ADBE NOW INTU PLTR DDOG SNOW MDB SHOP APP SNPS CDNS',
    '사이버보안': 'CRWD PANW FTNT ZS NET OKTA', '대형 플랫폼': 'AAPL MSFT GOOGL AMZN META NFLX',
    '헬스케어': 'LLY UNH JNJ ABBV MRK PFE TMO ABT DHR ISRG AMGN GILD NVO VRTX REGN BMY MDT',
    '방어주': 'WMT COST KO PEP PG PM MO MCD NEE SO DUK T VZ', '금리 민감': 'O AMT PLD EQIX DLR HD', '금융': 'JPM BAC WFC C GS MS SCHW AXP BX BLK',
    '방산·항공': 'BA LMT RTX NOC GD GE', '에너지': 'XOM CVX COP SLB OXY EOG LNG WMB KMI OKE', '고변동 성장': 'COIN HOOD SOFI MSTR RKLB ASTS IONQ TSLA'}
THEMES = {k: v.split() for k, v in THEMES.items()}
# 고변동 신규주(current.json high_vol_new_listing, core/council/2026-12-19-ant/b-result.md 4절) — 공개 숫자만(층·해제일)
HIGHVOL = {
    'ANT': {'layers': {'1층 생존선': 83.0, '2층 추세선': 113.0, '3층 과열 되돌림': 137.5},
            'unlock': ['2027-01-05', '2027-01-19', '2027-02-02']},
}
NAN = float('nan')


def isnan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


# ---------------------------------------------------------------- 자료
def load_px(t, px=PX):
    f = os.path.join(px, f'{t}.json')
    if not os.path.exists(f):
        return None
    d = json.load(open(f))
    s = str(d['d0'])
    x = dt.date(int(s[:4]), int(s[4:6]), int(s[6:]))
    ds = [x]
    for k in d['dd']:
        ds.append(ds[-1] + dt.timedelta(days=k))
    return dict(zip(ds, d['c']))


def align(m, dates):
    """SPY 거래일 달력에 맞춤. 앞쪽 없음은 NaN, 중간 빈 날은 앞 값(휴장 아닌 결측), 마지막 날이 없으면 NaN으로 둔다(결측 = 그날 판정 보류)."""
    out = [NAN] * len(dates)
    if not m:
        return out
    last = None
    for i, d in enumerate(dates):
        v = m.get(d)
        if v is not None and v > 0:
            out[i] = float(v)
            last = float(v)
        elif last is not None and i < len(dates) - 1:
            out[i] = last
    return out


# ---------------------------------------------------------------- 순수 함수(시험 대상)
def sma(c, n, t):
    if t < n - 1:
        return NAN
    w = c[t - n + 1:t + 1]
    if any(isnan(x) for x in w):
        return NAN
    return sum(w) / n


def exit_hit(c, t, cut=0.97, n=10):
    """t 종가 <= t−n 종가 × cut. 자료 모자람·결측이면 None(판정 보류)."""
    if t < n or isnan(c[t]) or isnan(c[t - n]):
        return None
    return c[t] <= c[t - n] * cut


def reenter_hit(c, t, n=20):
    """t 종가 > max(t−n … t−1 종가). 결측이면 None."""
    if t < n or isnan(c[t]):
        return None
    w = [x for x in c[t - n:t] if not isnan(x)]
    if len(w) < n:
        return None
    return c[t] > max(w)


def run_exit(c, upto, cut=0.97, n_exit=10, n_re=20):
    """자산 하나의 출구 상태를 처음부터 upto까지 돌림 → (상태 목록 'hold'|'out', 마지막 신호 칸).
    처음은 'hold'. 'hold'에서 출구, 'out'에서 다시 들기만 본다(둘은 같은 날 함께 참일 수 없다: t 종가 > 20일 최고 ≥ t−10 종가). 결측 날은 어제 상태 유지."""
    st = []
    cur = 'hold'
    last = None
    for t in range(upto + 1):
        if cur == 'hold':
            h = exit_hit(c, t, cut, n_exit)
            if h:
                cur = 'out'
                last = (t, 'exit')
        else:
            h = reenter_hit(c, t, n_re)
            if h:
                cur = 'hold'
                last = (t, 'reenter')
        st.append(cur)
    return st, last


def ratio_chg(a, b, t, n=10):
    if t < n or any(isnan(x) for x in (a[t], a[t - n], b[t], b[t - n])):
        return NAN
    return (a[t] / b[t]) / (a[t - n] / b[t - n]) - 1


def def_rot(xlp, xlu, spy, t, n=10):
    """방어주 이동: mean(XLP, XLU)/SPY 10일 변화(두 종목을 t−n에 1로 맞춘 평균)."""
    if t < n or any(isnan(x) for x in (xlp[t], xlp[t - n], xlu[t], xlu[t - n], spy[t], spy[t - n])):
        return NAN
    m = (xlp[t] / xlp[t - n] + xlu[t] / xlu[t - n]) / 2
    return m / (spy[t] / spy[t - n]) - 1


def chg(c, t, n):
    if t < n or isnan(c[t]) or isnan(c[t - n]):
        return NAN
    return c[t] / c[t - n] - 1


def stage_score(sig):
    """QQQ 3단 점수 — 다섯 신호 중 켜진 수(결측은 꺼짐으로 셈)."""
    return sum(1 for v in sig.values() if v is True)


def run_stage(scores, release=1, hold=3, th=2):
    """1단 경계: 점수 ≥ th면 켜짐, 점수 ≤ release가 hold일 이어지면 풂. → 마지막 날 켜짐 여부."""
    on = False
    calm = 0
    for s in scores:
        if s >= th:
            on = True
            calm = 0
        elif on:
            calm = calm + 1 if s <= release else 0
            if calm >= hold:
                on = False
                calm = 0
    return on


def theme_index(members, t_end):
    """테마 지수 = 종목 하루 수익 평균의 누적(빠진 종목은 그날 빼고). → (지수, 하루 수익)."""
    n = t_end + 1
    idx = [NAN] * n
    r = [NAN] * n
    lvl = 1.0
    started = False
    for t in range(n):
        rs = []
        for c in members:
            if t > 0 and not isnan(c[t]) and not isnan(c[t - 1]):
                rs.append(c[t] / c[t - 1] - 1)
        if rs:
            started = True
            rr = sum(rs) / len(rs)
            lvl *= 1 + rr
            r[t] = rr
        if started or any(not isnan(c[t]) for c in members):
            idx[t] = lvl
    return idx, r


def std(xs):
    xs = [x for x in xs if not isnan(x)]
    if len(xs) < 2:
        return NAN
    m = sum(xs) / len(xs)
    return (sum((x - m) ** 2 for x in xs) / len(xs)) ** .5


def rebound_fire(idx, r, t, dd=-0.10, up=1.5):
    """급락 뒤 반등(flow_detect.detect a_급락뒤반등 그대로): 최근 5일 안 (지수/20일 최고 −1) ≤ −10% 이고,
    하루 상승 r/σ60 ≥ 1.5 또는 이틀 상승/(σ60·√2) ≥ 1.5. σ60 = 60일 하루 수익 표준편차."""
    if t < 60:
        return None
    draws = []
    for j in range(t - 4, t + 1):
        w = [x for x in idx[max(0, j - 19):j + 1] if not isnan(x)]
        if not w or isnan(idx[j]):
            return None
        draws.append(idx[j] / max(w) - 1)
    if min(draws) > dd:
        return False
    sd = std(r[t - 59:t + 1])
    if isnan(sd) or sd <= 0 or isnan(r[t]):
        return None
    z1 = r[t] / sd
    z2 = (idx[t] / idx[t - 2] - 1) / (sd * 2 ** .5) if not isnan(idx[t - 2]) else NAN
    return z1 >= up or (not isnan(z2) and z2 >= up)


def breakout_fire(idx, t):
    """저항 돌파(B형): 200일선 위 · 60일 최고의 95~100% · 5일 +6%."""
    if t < 200:
        return None
    s = sma(idx, 200, t)
    w = [x for x in idx[t - 59:t + 1] if not isnan(x)]
    if isnan(s) or isnan(idx[t]) or not w or isnan(idx[t - 5]):
        return None
    return idx[t] > s and idx[t] >= 0.95 * max(w) and idx[t] / idx[t - 5] - 1 >= 0.06


def rvol(c, t, n=20):
    """SPY n일 실현 변동성(연율 %)."""
    rs = [c[j] / c[j - 1] - 1 for j in range(t - n + 1, t + 1) if j > 0 and not isnan(c[j]) and not isnan(c[j - 1])]
    s = std(rs)
    return NAN if isnan(s) else s * 252 ** .5 * 100


def trading_days(start, n, closed, direction=1):
    """start에서 n거래일 앞/뒤 날짜(주말·usMarketClosed 뺌). n=0이면 start(거래일이 아니면 다음 거래일)."""
    d = start
    while d.weekday() >= 5 or d.isoformat() in closed:
        d += dt.timedelta(days=direction)
    k = 0
    while k < n:
        d += dt.timedelta(days=direction)
        if d.weekday() < 5 and d.isoformat() not in closed:
            k += 1
    return d


def freeze_window(unlock, closed, before=3, after=2):
    u = dt.date.fromisoformat(unlock) if isinstance(unlock, str) else unlock
    return trading_days(u, before, closed, -1), trading_days(u, after, closed, 1)


def in_freeze(day, unlocks, closed):
    for u in unlocks:
        a, b = freeze_window(u, closed)
        if a <= day <= b:
            return u
    return None


def highvol_state(c, dates, t, cfg, closed):
    """고변동 신규주: 출구 = 10일 −11% 종가(자료 10일 미만이면 첫 종가 대비) 또는 2층 아래 종가 · 생존선 아래면 끝 · 달력 멈춤 · 해제 뒤 다시 들기."""
    if isnan(c[t]):
        return {'결측': True}
    lay = cfg['layers']
    first = next((j for j in range(t + 1) if not isnan(c[j])), t)
    base = c[t - 10] if t - 10 >= first else c[first]
    nb = c[t - 9] if t - 9 >= first else c[first]
    o = {'종가': round(c[t], 2), '덜기선_10일−11%': round(base * 0.89, 2), '다음 장 덜기선': round(nb * 0.89, 2),
         '다음 장 2층선': lay['2층 추세선'], '층': lay}
    o['출구'] = bool(c[t] <= base * 0.89 or c[t] < lay['2층 추세선'])
    o['끝'] = bool(c[t] < lay['1층 생존선'])
    day = dates[t]
    nxt = trading_days(day + dt.timedelta(days=1), 0, closed)
    fz = in_freeze(nxt, cfg['unlock'], closed)
    o['다음 장 달력 멈춤'] = fz
    # 다시 들기: 가장 최근 지난 해제일 뒤 2거래일 종가 > 해제 전 3거래일 최저
    past = [u for u in cfg['unlock'] if dt.date.fromisoformat(u) <= day]
    o['다시 들기'] = False
    if past:
        u = dt.date.fromisoformat(past[-1])
        ui = next((j for j, d in enumerate(dates) if d >= u), None)
        if ui is not None and ui >= 3 and t >= ui + 1:
            pre = [x for x in c[ui - 3:ui] if not isnan(x)]
            post = c[ui + 1:ui + 3] if ui + 2 <= t else []
            if pre and len(post) == 2 and all(not isnan(x) and x > min(pre) for x in post):
                o['다시 들기'] = True
    return o


# ---------------------------------------------------------------- 주문 고르기
def choose_orders(cands, blocks):
    """cands: [{prio, asset, act, size, fund}] · blocks: {'stage1': bool, 'freeze': set(자산)}
    → (주문 목록, 미룬 목록). 같은 자산은 가장 높은 우선순위 하나만. 2(차단)는 4를 막고, 달력 멈춤 자산의 3·4를 막는다.
    4의 재원(QQQ·SPY 몫)이 같은 날 1(출구)에 걸린 자산이면 4는 미룸. 크기는 1.0 또는 0.5만."""
    out, held = [], []
    by = {}
    for c in sorted(cands, key=lambda x: (x['prio'], x['asset'], x['act'])):
        if c.get('size') not in (1.0, 0.5):
            raise ValueError(f"크기 규칙 위반(전부·절반만): {c}")
        if c['asset'] in by:
            held.append(dict(c, why=f"같은 자산에 우선순위 {by[c['asset']]['prio']} 주문"))
            continue
        if c['prio'] >= 4 and blocks.get('stage1'):
            held.append(dict(c, why='1단 경계 — 새 매수 멈춤'))
            continue
        if c['prio'] >= 3 and c['asset'] in blocks.get('freeze', set()):
            held.append(dict(c, why='달력 멈춤'))
            continue
        if c['prio'] >= 4 and any(o['prio'] == 1 and o['asset'] in (c.get('fund') or []) for o in out):
            held.append(dict(c, why='재원 자산이 같은 날 출구'))
            continue
        by[c['asset']] = c
        out.append(c)
    out.sort(key=lambda x: (x['prio'], x['asset']))
    return out, held


def model_weights(st):
    """모델 몫(보유 아님): 코어 20%는 늘 SMH·QQQ 반반, 나머지 80%는 출구판(SMH 50·QQQ 50, SMH 200일선 아래 반 몫) — 빠진 몫은 a4로."""
    book = 1 - CORE
    wS = book * DIAL * (0 if st['SMH']['상태'] == 'out' else (0.5 if st['SMH']['200일선 아래'] else 1))
    wQ = book * (1 - DIAL) * (0 if st['QQQ']['상태'] == 'out' else 1)
    free = book - wS - wQ
    w = {'SMH': CORE * DIAL + wS, 'QQQ': CORE * (1 - DIAL) + wQ}
    if st['_a4'] == 'defensive':
        for e in DEF_BASKET:
            w[e] = free / 3
    else:
        w[BOND] = free
    return {k: round(v, 4) for k, v in w.items() if v > 1e-9}


# ---------------------------------------------------------------- 하루 계산
def judge(asof=None, px=PX, cur_path=CUR):
    """포트 v2 기준판이면 주문은 port_v2가 내고 v1은 '참고' — v1 계산이 죽어도 v2 판정은 나간다(12/22)."""
    cur = json.load(open(cur_path, encoding='utf-8'))
    if not cur.get('portfolio_v2'):
        return judge_v1(asof, px, cur_path)
    import port_v2 as V
    closed = set(json.load(open(PROJ, encoding='utf-8')).get('usMarketClosed', []))
    v = V.state(cur['portfolio_v2'], asof, px, closed)
    try:
        out = judge_v1(asof, px, cur_path)
    except Exception as e:  # noqa: BLE001
        d = dt.date.fromisoformat(v['asof'])
        out = {'criteria': cur.get('version'), 'asof': v['asof'], '체결일': str(trading_days(d + dt.timedelta(days=1), 0, closed)),
               'note': '공개 허브 — 자산·테마 수준 모델 판정. 보유·수량·계좌 없음. 과거 시험 숫자는 보장 아님.',
               '결측': v['결측'], '참고 오류': f'{type(e).__name__}: {str(e)[:120]}'}
    return apply_v2(out, v)


def judge_v1(asof=None, px=PX, cur_path=CUR):
    cur = json.load(open(cur_path, encoding='utf-8'))
    closed = set(json.load(open(PROJ, encoding='utf-8')).get('usMarketClosed', []))
    spy_m = load_px('SPY', px)
    dates = sorted(d for d in spy_m if d >= dt.date(2015, 1, 2))
    if asof:
        a = dt.date.fromisoformat(asof)
        dates = [d for d in dates if d <= a]
    t = len(dates) - 1
    C = {}
    need = set(ASSETS + DEF_BASKET + SECT + [BOND, 'SPY', 'IEF', 'IDX_VIX'] + list(HIGHVOL)) | {x for v in THEMES.values() for x in v}
    for k in sorted(need):
        C[k] = align(load_px(k, px), dates)
    spy = C['SPY']
    missing = sorted(k for k in ASSETS + DEF_BASKET + [BOND, 'IEF', 'IDX_VIX'] if isnan(C[k][t]))

    st = {}
    for k in ASSETS:
        c = C[k]
        seq, last = run_exit(c, t)
        s200 = sma(c, 200, t)
        st[k] = {
            '종가': round(c[t], 2) if not isnan(c[t]) else None,
            '상태': seq[-1], '어제 상태': seq[-2] if len(seq) > 1 else seq[-1],
            '오늘 출구 닿음': exit_hit(c, t), '오늘 다시 들기 닿음': reenter_hit(c, t),
            '마지막 신호': {'날': str(dates[last[0]]), '종류': '출구' if last[1] == 'exit' else '다시 들기'} if last else None,
            '200일선': round(s200, 2) if not isnan(s200) else None,
            '200일선 아래': bool(not isnan(s200) and not isnan(c[t]) and c[t] < s200),
            '어제 200일선 아래': bool(t >= 1 and not isnan(sma(c, 200, t - 1)) and c[t - 1] < sma(c, 200, t - 1)),
            '다음 장 덜기선': round(c[t - 9] * 0.97, 2) if t >= 9 and not isnan(c[t - 9]) else None,
            '다음 장 다시 들 값': round(max(x for x in c[t - 19:t + 1] if not isnan(x)), 2) if t >= 19 else None,
        }
        st[k]['결측'] = isnan(c[t])
    # 방어주 바구니(같은 몫 지수) 자기 출구
    dI, _ = theme_index([C[e] for e in DEF_BASKET], t)
    dseq, dlast = run_exit(dI, t)
    s200spy = sma(spy, 200, t)
    spy_below = bool(not isnan(s200spy) and spy[t] < s200spy)
    a4 = 'bond' if (dseq[-1] == 'out' or spy_below) else 'defensive'
    st['_a4'] = a4
    # 국면
    s200_20 = sma(spy, 200, t - 20) if t >= 220 else NAN
    slope_neg = bool(not isnan(s200_20) and not isnan(s200spy) and s200spy < s200_20)
    br_ok = [C[e][t] > sma(C[e], 200, t) for e in SECT if not isnan(sma(C[e], 200, t)) and not isnan(C[e][t])]
    breadth = sum(br_ok) / len(br_ok) if br_ok else NAN
    B2 = bool(spy_below and slope_neg and not isnan(breadth) and breadth < 0.4)
    d200 = sma(dI, 200, t)
    vix = C['IDX_VIX'][t]
    C1 = bool(B2 and not isnan(d200) and dI[t] < d200 and not isnan(vix) and vix >= 30)
    # 두 경보·3단 점수
    def sigs(j):
        q = C['QQQ']
        s50 = sma(q, 50, j)
        smh_rs = ratio_chg(C['SMH'], spy, j)
        dr = def_rot(C['XLP'], C['XLU'], spy, j)
        ief = chg(C['IEF'], j, 10)
        v = C['IDX_VIX'][j]
        return {
            'IEF 10일 −1.5%↓': None if isnan(ief) else ief <= -0.015,
            'QQQ 50일선 +7%↑': None if isnan(s50) or isnan(q[j]) else q[j] / s50 - 1 >= 0.07,
            '방어주 10일 +2%↑': None if isnan(dr) else dr >= 0.02,
            'SMH÷SPY 10일 −4%↓': None if isnan(smh_rs) else smh_rs <= -0.04,
            'VIX 20 위': None if isnan(v) else v > 20,
        }, smh_rs, dr
    S, smh_rs, dr = sigs(t)
    alarms = {'반도체 상대강도 붕괴': S['SMH÷SPY 10일 −4%↓'] is True, '방어주 이동': S['방어주 10일 +2%↑'] is True}
    n_al = sum(alarms.values())
    p_end = cur['trend_end_prob']['p_by_alarms'][str(min(2, n_al))]
    scores = [stage_score(sigs(j)[0]) for j in range(max(0, t - 30), t + 1)]
    # 시장 폭(테마 종목 50일선 위 비율)
    ab = [C[x][t] > sma(C[x], 50, t) for v in THEMES.values() for x in v if not isnan(C[x][t]) and not isnan(sma(C[x], 50, t))]
    br50 = sum(ab) / len(ab) * 100 if ab else NAN
    stage1_q = run_stage(scores)
    stage1 = bool(stage1_q or n_al >= 1 or (not isnan(br50) and br50 < 45))
    both_out = st['QQQ']['상태'] == 'out' and st['SMH']['상태'] == 'out'
    q = C['QQQ']
    h20q = max(x for x in q[t - 19:t + 1] if not isnan(x)) if t >= 19 else NAN
    capitulation = bool(not isnan(h20q) and q[t] <= h20q * 0.89 and not isnan(vix) and vix > 35)
    lock = bool(both_out and scores[-1] >= 4)
    # 테마 감지기
    vol25 = rvol(spy, t) > 25
    themes = []
    for k, mem in THEMES.items():
        cs = [C[x] for x in mem if any(not isnan(v) for v in C[x])]
        if len(cs) < 2:
            continue
        idx, r = theme_index(cs, t)
        rb = rebound_fire(idx, r, t) and not any(rebound_fire(idx, r, j) for j in range(t - 4, t))   # 처음 울린 날만 콜(앞 4일 안에 울렸으면 '이미 울림')
        rb_recent = any(rebound_fire(idx, r, j) for j in range(t - 4, t + 1))
        bo = breakout_fire(idx, t)
        bo_prev = breakout_fire(idx, t - 1)
        w20 = [x for x in idx[t - 19:t + 1] if not isnan(x)]
        themes.append({'테마': k, '반등 울림(오늘)': bool(rb), '반등 울림(5일 안)': bool(rb_recent), '돌파(오늘)': bool(bo), '돌파 이틀 확인': bool(bo and bo_prev),
                       'd5': round((idx[t] / idx[t - 5] - 1) * 100, 1), 'd20': round((idx[t] / idx[t - 20] - 1) * 100, 1),
                       '20일 고점 대비': round((idx[t] / max(w20) - 1) * 100, 1), '10일': round((idx[t] / idx[t - 10] - 1) * 100, 1)})
    # 고변동 신규주
    hv = {}
    freeze = set()
    for k, cfg in HIGHVOL.items():
        o = highvol_state(C[k], dates, t, cfg, closed)
        hv[k] = o
        if o.get('다음 장 달력 멈춤'):
            freeze.add(k)
    # 주문 후보
    cands = []
    for k in ASSETS:
        a = st[k]
        if a['결측']:
            continue
        if a['어제 상태'] == 'hold' and a['상태'] == 'out':
            cands.append({'prio': 1, 'asset': k, 'act': '덜기', 'size': 1.0, 'to': '초단기채(SHY)' if a4 == 'bond' else '방어주 바구니(XLP·XLU·XLV)',
                          'why': f"종가 {a['종가']} ≤ 10거래일 전 종가×0.97"})
        elif a['어제 상태'] == 'out' and a['상태'] == 'hold':
            size = 0.5 if (k == 'SMH' and a['200일선 아래']) else 1.0
            cands.append({'prio': 3, 'asset': k, 'act': '다시 들기', 'size': size, 'why': f"종가 {a['종가']} > 20일 최고 종가" + (' · 200일선 아래 반 몫' if size == 0.5 else '')})
        elif k == 'SMH' and a['상태'] == 'hold' and a['어제 200일선 아래'] != a['200일선 아래']:
            if a['200일선 아래']:
                cands.append({'prio': 1, 'asset': k, 'act': '절반 덜기', 'size': 0.5, 'to': '초단기채(SHY)' if a4 == 'bond' else '방어주 바구니(XLP·XLU·XLV)', 'why': '200일선 아래로 — 반 몫 문'})
            else:
                cands.append({'prio': 3, 'asset': k, 'act': '나머지 절반 다시 들기', 'size': 0.5, 'why': '200일선 위로 — 한 번에 전부 몫'})
    for k, o in hv.items():
        if o.get('결측'):
            continue
        if o.get('끝'):
            cands.append({'prio': 1, 'asset': k, 'act': '남은 몫 전부 덜기', 'size': 1.0, 'why': '생존선 아래 종가'})
        elif o.get('출구'):
            cands.append({'prio': 1, 'asset': k, 'act': '절반 덜기', 'size': 0.5, 'why': '10일 −11% 또는 2층 아래 종가(크기 규칙 — 절반 한 번에)'})
        elif o.get('다시 들기'):
            cands.append({'prio': 3, 'asset': k, 'act': '덜어 둔 몫 절반 다시 들기', 'size': 0.5, 'why': '해제일 뒤 2거래일 종가 > 해제 전 3일 최저'})
    for th in themes:
        if th['반등 울림(오늘)']:
            cands.append({'prio': 4, 'asset': f"테마:{th['테마']}", 'act': '반등 콜(시장 ETF 몫의 10%)', 'size': 1.0, 'fund': ['QQQ', 'SPY'],
                          'why': '급락 뒤 반등 — 후보 상위 3, 크기 = 단위 ÷ 60일 β, 10거래일 뒤 되돌림·+8% 절반·테마 10일 −3% 전부'})
        need2 = vol25
        if th['돌파(오늘)'] and (not need2 or th['돌파 이틀 확인']):
            cands.append({'prio': 4, 'asset': f"테마:{th['테마']}", 'act': '돌파 진입(1/β, 전술 합계 ≤10%)', 'size': 1.0, 'fund': ['QQQ', 'SPY'],
                          'why': '200일선 위·60일 최고 95%↑·5일 +6%' + (' · 변동성 25↑ 이틀 확인' if need2 else '')})
    # 전술 합계 ≤10%(tactical_caps) — 전술 진입은 하루 하나: 20일 고점 대비 가장 깊은 테마, 같으면 이름 순
    tac = sorted([c for c in cands if c['prio'] == 4], key=lambda c: (next(x['20일 고점 대비'] for x in themes if f"테마:{x['테마']}" == c['asset']), c['asset'], c['act']))
    extra = [dict(c, why='전술 합계 ≤10% — 하루 하나만') for c in tac[1:]]
    cands = [c for c in cands if c['prio'] != 4] + tac[:1]
    orders, held = choose_orders(cands, {'stage1': stage1, 'freeze': freeze})
    held += extra
    if capitulation:   # 투매 잠금: QQQ 20일 고점 −11%↓ · VIX 35↑ → 더 팔지 않음
        held += [dict(o, why='투매 잠금 — 더 팔지 않음') for o in orders if o['prio'] == 1 and o['asset'] in ASSETS]
        orders = [o for o in orders if not (o['prio'] == 1 and o['asset'] in ASSETS)]
    w = model_weights(st)
    mood = 'lock' if lock else 'trim' if any(st[k]['상태'] == 'out' for k in ASSETS) else 'wait' if stage1 else 'go'
    out = {
        'v': RULES_V, 'criteria': cur.get('version'), 'asof': str(dates[t]),
        '체결일': str(trading_days(dates[t] + dt.timedelta(days=1), 0, closed)),
        'note': '공개 허브 — 자산·테마 수준 모델 판정. 보유·수량·계좌 없음. 종목·테마는 후보 표시일 뿐 권유 아님. 과거 시험 숫자는 보장 아님.',
        '결측': missing,
        '안전층': {k: {kk: vv for kk, vv in st[k].items() if kk not in ('어제 200일선 아래',)} for k in ASSETS},
        '갈아탈 곳': {'안': 'a4', '지금': '초단기채(SHY)' if a4 == 'bond' else '방어주 바구니(XLP·XLU·XLV)', '방어주 바구니 상태': dseq[-1],
                   'SPY 200일선 아래': spy_below, 'SPY': round(spy[t], 2), 'SPY 200일선': round(s200spy, 2) if not isnan(s200spy) else None},
        '국면': {'B2 대세 하락': B2, 'C1 위기': C1, '업종 200일선 위 비율': None if isnan(breadth) else round(breadth, 2), 'SPY 200일선 기울기 음': slope_neg,
               'VIX': None if isnan(vix) else round(vix, 2), '단기채 상한': 0.3 if C1 else 0.2 if B2 else 0.0},
        '두 경보': {'반도체 상대강도 붕괴': alarms['반도체 상대강도 붕괴'], 'SMH÷SPY 10일%': None if isnan(smh_rs) else round(smh_rs * 100, 2),
                  '방어주 이동': alarms['방어주 이동'], '방어주÷SPY 10일%': None if isnan(dr) else round(dr * 100, 2),
                  'p(추세 끝)': p_end, 'p 쓰임': '숨김(BSS 문턱 전) — 과거 기준률일 뿐, 알림·설명만(300건 전까지 크기·거부권에 안 씀)'},
        'QQQ 3단': {'신호': S, '점수': scores[-1], '1단 경계(3단 점수)': stage1_q, '시장 폭(50일선 위 %)': None if isnan(br50) else round(br50, 1),
                   '1단 경계(전체)': stage1, '3단 잠금': lock, '투매 잠금': capitulation},
        'mood': mood,
        '테마': sorted(themes, key=lambda x: (not x['반등 울림(오늘)'], not x['돌파(오늘)'], -x['d5'])),
        '고변동 신규주': hv,
        '모델 몫': {'w': w, '뜻': '다이얼 50·코어 20%·a4 모델이 가리키는 몫(오늘 판정대로 다음 장 종가에 체결한 뒤). 보유 아님'},
        '주문': orders, '미룸': held,
    }
    sig = json.dumps({'a': {k: (st[k]['상태'], st[k]['200일선 아래']) for k in ASSETS}, 'a4': a4, 'o': [(o['prio'], o['asset'], o['act']) for o in orders],
                      's1': stage1, 'lock': lock, 'hv': {k: (o.get('출구'), o.get('다음 장 달력 멈춤')) for k, o in hv.items()}, 'B2': B2, 'C1': C1}, ensure_ascii=False, sort_keys=True)
    out['sig'] = hashlib.sha1(sig.encode()).hexdigest()[:12]
    return out


def apply_v2(out, v):
    """v1 판(out)을 '참고'로 내리고 포트 v2 판정으로 주문·안전층·모델 몫을 바꿈."""
    err = out.pop('참고 오류', None)
    ref = {'뜻': '옛 v1 신호 — 이번 회차는 계산 못 함(주문에는 영향 없음)', '오류': err} if err else {'뜻': '옛 v1 신호 — 포트 v2에서는 알림·설명만(주문 아님). 1단 경계·투매 잠금·테마 감지기·고변동 신규주 그대로 계산',
           '주문(옛 v1, 안 냄)': out['주문'], '미룸(옛 v1)': out['미룸'], '안전층(옛 v1 10일 −3%)': out['안전층'],
           '갈아탈 곳(옛 a4)': out['갈아탈 곳'], '모델 몫(옛 v1)': out['모델 몫']}
    sig = v.pop('_sig')
    o = dict(out)
    o['v'] = 2
    o['안전층'] = {k: {kk: x[kk] for kk in ('종가', '상태', '다음 장 덜기선', '다음 장 다시 들 값', '200일선 아래')} | {'단계': x['단계']} for k, x in v['축'].items()}
    o['주문'] = v['주문']
    o['미룸'] = []
    o['모델 몫'] = v['모델 몫']
    o['v2'] = v
    o['참고 v1'] = ref
    for k in ('갈아탈 곳',):
        o.pop(k, None)
    o['mood'] = 'trim' if any(x['단계'] != '전부' for x in v['축'].values()) else '모름' if err else ('wait' if out['QQQ 3단']['1단 경계(전체)'] else 'go')
    o['sig'] = hashlib.sha1(json.dumps({'v2': sig, 'o': [(x['kind'], x['asset'], x['act']) for x in v['주문']], 'chk': v['asof'] if v['점검일'] else None},
                                       ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]
    return o


def rule_of(x):
    """상태 파일이 쓴 포트 규칙 — 옛 파일(칸 없음)은 v2."""
    return ((x or {}).get('v2') or {}).get('규칙', 'v2') if (x or {}).get('v') == 2 else None


def legacy_wait(prev, rule):
    """v1 → v2 첫 전환(12/21~25)만 쓰던 '전환 대기' 칸 — 규칙 v2에서만 이어 감."""
    return prev is not None and rule == 'v2' and (prev.get('v') != 2 or bool(prev.get('전환 대기')))


def sent_rule(prev):
    """마지막으로 사람에게 보낸 표의 규칙. 옛 상태 파일(보낸 점검일에 규칙 칸 없음)은 기준 판이 보낸 표와 같을 때만 기준 판 규칙으로 읽음."""
    sent = prev.get('보낸 점검일') or {}
    base = prev.get('기준 판') or {}
    if sent.get('규칙'):
        return sent['규칙']
    if base and (not sent or (sent.get('asof') == base.get('asof') and sent.get('판') == base.get('판'))):
        return base.get('규칙', 'v2')
    return None


def transition_due(prev, rule):
    """이번 점검일 표가 전환표여야 하나 — 마지막으로 보낸 표의 규칙이 v2이고 지금이 v2.1이면 전환(아스트라 12/25 2차: 직전 계산 규칙·전환 대기 칸으로 보면
    막힌 회차·자료 되돌아감 뒤 전환을 잊거나 두 번 보냄). v1에서 오는 첫 전환은 옛 전환 대기 칸 그대로."""
    if prev is None:
        return False
    if prev.get('v') != 2:
        return True
    old = sent_rule(prev)
    if old is not None and old != rule:
        return (old, rule) == ('v2', 'v2.1')
    return legacy_wait(prev, rule)


def sheet_mode(prev, rule):
    if transition_due(prev, rule):
        return '전환'
    if (prev or {}).get('맞춤 대기'):
        return '맞춤'
    return '일반'


def write_json(path, obj):
    """임시 파일에 쓴 뒤 바꿔치기 — 쓰다 끊긴 state.json이 올라가지 않게(12/22, 실패한 회차도 커밋하므로)."""
    tmp = f'{path}.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def put_text(path, txt):
    """알림 글을 숨은 임시 이름(.md가 아님 — 텔레그램 중계가 줍지 않음)에 다 쓴 뒤 바꿔치기(아스트라·페이블 12/22 1)."""
    d, b = os.path.split(path)
    tmp = os.path.join(d, f'.{b}.tmp')
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(txt)
    os.replace(tmp, path)


def hold_path(a):
    """공개 state.json을 쓰는 정식 회차만 hold.json을 씀(가상 회차는 상태 파일 옆)."""
    return HOLDF if a.out == STATE else os.path.join(os.path.dirname(os.path.abspath(a.out)), 'hold.json')


def read_hold(a):
    try:
        x = json.load(open(hold_path(a), encoding='utf-8'))
        return x if isinstance(x, dict) and x.get('확인 중') else None
    except (OSError, ValueError):
        return None


def set_hold(a, now, kind, why, day):
    old = read_hold(a) or {}
    at = now.astimezone(KST).isoformat(timespec='minutes')
    first = (old.get('처음 보류') or old.get('at')) if old.get('확인 중') else None   # 이어진 보류는 처음 막힌 시각을 지킴(체결 전이었는지 판단, 아스트라 4차 2-1)
    write_json(hold_path(a), {'확인 중': True, '갈래': kind, '까닭': why, '날': day, 'at': at, '처음 보류': first or at})


def clear_hold(a):
    if read_hold(a):
        write_json(hold_path(a), {'확인 중': False})


def sheet_file(nd, now, key, dedupe=True):
    """표 파일 이름 = 시각 + 판정 열쇠(판정일·판 지문). 같은 열쇠의 표가 이미 있으면 None — 상태 저장 전에 멈췄다 다시 돌아도 두 번 안 나감(아스트라·페이블 12/22 ①)."""
    import glob as G
    os.makedirs(nd, exist_ok=True)
    if dedupe and G.glob(os.path.join(nd, f'*-{key}-기준판-*.md')):
        return None   # 이름으로 막기는 주문표에만 — '확인 중'·'확인 끝'은 상태로 막음(2)
    return os.path.join(nd, f"{now.astimezone(KST).strftime('%Y%m%d-%H%M')}-{key}-기준판-주문표.md")


def fill_cut(fill):
    """체결일 정규장 마감(미국 동부 16:00, UTC 시각) — 이 뒤로는 그 표대로 체결할 수 없음(아스트라 4차 2-3). 종가 확정(16:15)과 따로 봄."""
    from zoneinfo import ZoneInfo
    d = dt.date.fromisoformat(fill)
    return dt.datetime(d.year, d.month, d.day, 16, 0, tzinfo=ZoneInfo('America/New_York')).astimezone(dt.timezone.utc)


def fill_closed(now, fill):
    return now.astimezone(dt.timezone.utc) >= fill_cut(fill)


def fill_key(snt0):
    return f"{(snt0 or {}).get('asof')}|{(snt0 or {}).get('체결일')}"


def pending_fill(prev, h, at=None):
    """보낸 맞춤 표(전환·맞춤·권고)의 체결 마감 전에 '사고팔지 마세요'가 나갔는지 — 그렇다면 체결 확인 대기.
    상태에 적힌 대기, 또는 보류 기록(hold.json, 갈래 가리지 않음)의 처음 보류 시각으로 앎(아스트라 3차 2-2·4차 G·H·P). 사람이 확인한 것(체결 확인 완료)은 되살리지 않음."""
    prev = prev or {}
    if prev.get('체결 확인 대기'):
        return prev['체결 확인 대기']
    snt = prev.get('보낸 점검일') or {}
    fill = snt.get('체결일')
    if not snt.get('맞춤') or not fill or prev.get('체결 확인 완료') == fill_key(snt):
        return None
    p = {'판정일': snt['asof'], '체결일': fill}
    if at is not None:
        return p if at.astimezone(dt.timezone.utc) < fill_cut(fill) else None
    if not h or not h.get('확인 중'):
        return None
    t0 = h.get('처음 보류') or h.get('at')
    try:
        return p if dt.datetime.fromisoformat(t0).astimezone(dt.timezone.utc) < fill_cut(fill) else None
    except Exception:  # noqa: BLE001 — 막힌 시각을 모르면 사람 확인 쪽
        return p


def early_hold(a, now, why):
    """상태·설정을 못 읽은 날 — 상태 파일은 건드리지 않고 '확인 중' 한 장(같은 까닭은 그날 한 번, 표시는 알림 폴더에)."""
    nd = a.notify_dir or (NOTIFY if a.out == STATE else None)
    if not nd or a.no_notify:
        print('확인 중(알림 없음):', why)
        return
    day = now.astimezone(KST).strftime('%Y%m%d')
    h0 = read_hold(a)
    if h0 and h0.get('까닭') == why and h0.get('날') == day:
        return
    f = sheet_file(nd, now, f"오류{day}-{hashlib.sha1(why.encode()).hexdigest()[:8]}", dedupe=False)
    put_text(f, f"[포트 v2] 판정 확인 중 — 아직 사고팔지 마세요\n· {why} — 사람 확인 필요\n확인이 끝나면 다시 알립니다.\n")
    set_hold(a, now, 'early', why, day)


def error_hold(a, now, exp, prev0, kind, why):
    """판정을 못 한 날 — 주문 문구 없이 '확인 중' 한 장(같은 까닭은 하루 한 번). 기준 판·보낸 점검일·전환 대기·맞춤 대기는 그대로 둠."""
    import port_v2 as V
    nd = a.notify_dir or (NOTIFY if a.out == STATE else None)
    key = f'{exp}|{kind}'
    if not nd or a.no_notify or prev0.get('판정 오류') == key:
        return
    f = sheet_file(nd, now, f"오류{str(exp).replace('-', '')}-{hashlib.sha1(key.encode()).hexdigest()[:8]}", dedupe=False)
    put_text(f, V.hold_sheet(str(exp), [why + ' — 사람 확인 필요'], '확인 뒤') + '\n')
    set_hold(a, now, kind, why, str(exp))
    if prev0:   # 지난 state를 읽지 못했으면 덮어쓰지 않음
        prev0['판정 오류'] = key
        p = None if prev0.get('체결 확인 대기') else pending_fill(prev0, None, at=now)
        if p:
            prev0['체결 확인 대기'] = p   # 체결 전 '사고팔지 마세요' — 체결일이 지나면 실제 체결 여부 확인 전까지 막음(4차 G)
        write_json(a.out, prev0)


# ---------------------------------------------------------------- 주문표
def order_sheet(s, prev=None):
    if s.get('v') == 2:
        import port_v2 as V
        mode = sheet_mode(prev, s['v2'].get('규칙', 'v2'))
        txt = V.order_sheet(s, mode)
        chk = (s['v2'].get('확인') or {}).get('확인')
        if chk:
            txt += '\n확인: ' + ' · '.join(chk)
        if (s.get('참고 v1') or {}).get('오류'):
            txt += '\n참고 신호(옛 v1) 계산 실패 — 주문에는 영향 없음'
        txt += f"\n같은 판정일({s['asof']}) 표가 또 오면 한 건입니다 — 한 번만 맞추세요."   # 보낸 기록을 못 올리면 한 번 더 갈 수 있음(아스트라 12/22)
        if mode == '전환':   # 맞출 몫은 아래 표 한 곳에만(아스트라 12/25 ⑤)
            if s['v2'].get('규칙') == 'v2.1':
                lead = ('[전환] 포트 v2 → v2.1(평소 주식판, SPY가 252일 고점 대비 −12·−17·−22%에 닿을 때마다 방어판 1/3씩 — 석스님 12/24 결정). '
                        'USO·DBC·SLV·HYG는 후보에서 빠짐 — 이번 표부터 v2.1 규칙 몫\n')
            else:
                lead = '[전환] 기준판 v1 → 포트 v2(A안 축80·회전3, 석스님 12/20 확정). 옛 10일 −3% 출구·a4 갈아탈 곳은 끝 — 이번 표부터 v2 규칙 몫\n'
            txt = lead + txt
        elif mode == '맞춤':
            why = prev.get('맞춤 까닭') or '기준 판을 다시 잡음'
            txt = f"[맞춤] {prev['맞춤 대기']} 사람 확인: {why} — 계좌가 옛 판일 수 있어 이번 주는 규칙 몫으로 한 번에 맞춤\n" + txt
        return txt
    L = [f"[기준판 주문표] {s['asof']} 종가 기준 → {s.get('체결일', '다음 장')} 종가 체결 (조건 주문은 전날 밤)"]
    if not s['주문']:
        L.append('주문 없음 — 상태만 바뀜')
    for o in s['주문']:
        sz = '전부' if o['size'] == 1.0 else '절반'
        to = f" → {o['to']}" if o.get('to') else ''
        L.append(f"{o['prio']}. [{o['act']}] {o['asset']} {sz}{to} | {o['why']}")
    for o in s['미룸']:
        L.append(f"(미룸) {o['asset']} {o['act']} — {o['why']}")
    for k in ASSETS:
        a = s['안전층'][k]
        L.append(f"{k} {'들고 있음' if a['상태'] == 'hold' else '덜어 둠'} · 덜기선 {a['다음 장 덜기선']} · 다시 들 값 {a['다음 장 다시 들 값']}" + (' · 200일선 아래(반 몫)' if k == 'SMH' and a['200일선 아래'] else ''))
    g = s['갈아탈 곳']
    L.append(f"갈아탈 곳 a4: {g['지금']} · 1단 경계 {'켜짐' if s['QQQ 3단']['1단 경계(전체)'] else '꺼짐'} · 두 경보 {sum(1 for k in ('반도체 상대강도 붕괴', '방어주 이동') if s['두 경보'][k])}개 · p(끝) {int(s['두 경보']['p(추세 끝)'] * 100)}%(알림만)")
    for k, o in s['고변동 신규주'].items():
        if o.get('다음 장 달력 멈춤'):
            L.append(f"{k} 달력 멈춤(해제 {o['다음 장 달력 멈춤']}) — 새 매수 없음")
    L.append('계좌별 수량은 비공개 장부 쪽에서. 과거 시험 숫자는 보장 아님.')
    return '\n'.join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--asof')
    ap.add_argument('--out', default=STATE)
    ap.add_argument('--no-notify', action='store_true')
    ap.add_argument('--print', action='store_true')
    ap.add_argument('--cur', default=CUR, help='기준판 파일(미리보기용 — 기본 current.json)')
    ap.add_argument('--now', help='지금 시각(가상 회차 시험용, ISO — 시간대 없으면 KST)')
    ap.add_argument('--px', default=PX, help='종가 폴더(가상 회차 시험용)')
    ap.add_argument('--notify-dir', default=None, help='주문표 폴더(가상 회차 시험용)')
    ap.add_argument('--accept-board', action='store_true', help='사람이 확인한 뒤에만: 기준 판을 오늘 다시 돌린 마지막 점검일 판으로 바꿈(어긋남 막힘 풀기)')
    ap.add_argument('--fill-ok', action='store_true', help='체결일 종가 확정 뒤, 보낸 표대로 전부 체결됐음을 확인했을 때: 체결 확인 대기를 풂')
    ap.add_argument('--fill-missed', action='store_true', help='체결일 종가 확정 뒤, 미체결 또는 일부 체결을 확인했을 때: 대기를 풀고 다음 점검일에 규칙 몫 맞춤표를 냄')
    ap.add_argument('--hold', metavar='까닭', help="판정하지 않고 '확인 중' 한 장만(서버에서 경계 사례 시험이 실패했을 때) — 끝 코드 1")
    a = ap.parse_args()
    acts = [x for x in ('accept_board', 'fill_ok', 'fill_missed', 'hold') if getattr(a, x)]
    if len(acts) > 1:
        ap.error('--accept-board·--fill-ok·--fill-missed·--hold는 하나만')
    if a.print:   # 미리보기는 읽기만 — 상태·보류 기록·알림을 건드리지 않음(아스트라 4차 3-5)
        if acts:
            ap.error('--print와 상태를 바꾸는 명령은 함께 쓸 수 없음')
        a.no_notify = True
    now = dt.datetime.fromisoformat(a.now) if a.now else dt.datetime.now(KST)
    if now.tzinfo is None:
        now = now.replace(tzinfo=KST)
    hold, past = None, False
    if a.out == STATE and not os.path.exists(a.out) or os.environ.get('JUDGE_STATE_REQUIRED') and not os.path.exists(a.out):
        early_hold(a, now, '정식 상태 파일(state.json)이 없음 — 마지막으로 보낸 기록을 되살려야 함(전환표·일반 표 모두 내지 않음)')   # 아스트라 4차 2-4
        return 1
    try:   # 설정·휴장 달력·SPY 종가가 깨져도 조용히 멈추지 않고 '확인 중'(아스트라·네온 12/22 ③)
        cur_doc = json.load(open(a.cur, encoding='utf-8'))
        if cur_doc.get('portfolio_v2'):
            import port_v2 as V
            closed = set(json.load(open(PROJ, encoding='utf-8')).get('usMarketClosed', []))
            if not any(str(d).startswith(str(now.year)) for d in closed):
                raise ValueError(f'projects.json usMarketClosed에 {now.year}년 휴장일이 없음')
            exp = V.last_confirmed_day(now.astimezone(dt.timezone.utc), closed)
            last = V.px_last(a.px)
    except Exception as e:  # noqa: BLE001
        early_hold(a, now, f'설정·종가 파일을 못 읽음({type(e).__name__}: {str(e)[:120]})')
        raise
    if cur_doc.get('portfolio_v2'):
        asof = a.asof or (min(last, exp).isoformat() if last else None)   # 확정 전 종가(장중·마감 직후)는 판정에 쓰지 않음
        prev0 = {}
        if os.path.exists(a.out):   # 상태 파일이 있는데 못 읽으면 막음 — 전환 대기·기준 판을 잃은 채 [유지]가 나가지 않게(②)
            try:
                prev0 = json.load(open(a.out, encoding='utf-8'))
                if not isinstance(prev0, dict) or 'asof' not in prev0:
                    raise ValueError('state 모양이 아님')
            except Exception as e:  # noqa: BLE001
                early_hold(a, now, f'지난 상태 파일({os.path.basename(a.out)})을 못 읽음({type(e).__name__}) — 사람이 고쳐야 함')
                return 1
            if (a.out == STATE or os.environ.get('JUDGE_STATE_REQUIRED')) and prev0.get('v') == 2 and not prev0.get('보낸 점검일') and not prev0.get('기준 판'):
                early_hold(a, now, '상태 파일에 기준 판과 보낸 기록이 모두 없음 — 사람 확인 필요')
                return 1
        if last is None:
            early_hold(a, now, 'SPY 종가 파일을 못 읽음')
            return 1
        if a.hold:
            error_hold(a, now, exp, prev0, 'hold', a.hold)
            return 1
        if a.fill_ok or a.fill_missed:
            p0 = pending_fill(prev0, read_hold(a))
            if p0 is None:
                print('체결 확인 대기가 없음 — 바꾼 것 없음', file=sys.stderr)
                return 1
            if exp.isoformat() < p0['체결일']:   # 체결일 종가가 확정된 뒤에만 실제 체결 여부를 받음(4차 2-2)
                print(f"{p0['체결일']} 종가가 아직 확정되지 않음 — 체결 결과는 그 뒤에 확인", file=sys.stderr)
                return 1
            prev0.pop('체결 확인 대기', None)
            prev0['체결 확인 완료'] = f"{p0['판정일']}|{p0['체결일']}"   # hold.json에서 같은 대기가 되살아나지 않게
            if a.fill_missed:   # 안 샀거나 일부만 샀으면 계좌는 옛 판 — 다음 점검일에 규칙 몫으로 한 번에 맞춤(4차 I)
                t = now.astimezone(KST).strftime('%m/%d %H:%M')
                prev0['맞춤 대기'] = t
                prev0['맞춤 까닭'] = f"{p0['판정일']} 표({p0['체결일']} 체결)가 미체결 또는 일부 체결"
                if prev0.get('확인 중'):
                    prev0['사람 풂'] = t
            write_json(a.out, prev0)
            print('체결 확인 대기 풂', '(미체결·일부 — 다음 점검일 맞춤표)' if a.fill_missed else '(전부 체결)', p0)
            return 0
        try:
            s = judge(asof, px=a.px, cur_path=a.cur)
            s2 = judge(asof, px=a.px, cur_path=a.cur)
            if s2['sig'] != s['sig']:
                raise RuntimeError('같은 입력에 다른 판')
        except Exception as e:  # noqa: BLE001 — 판정이 깨지면 주문 문구 없이 '확인 중'만(하루 한 번)
            error_hold(a, now, exp, prev0, type(e).__name__, f'판정 코드 오류({type(e).__name__}: {str(e)[:120]})')
            raise
        if a.accept_board:
            boards0 = s['v2'].get('점검일 판') or {}
            W0 = max((d for d in boards0 if d <= s['asof']), default=None)
            pv = cur_doc['portfolio_v2']
            ob, osent = prev0.get('기준 판') or {}, prev0.get('보낸 점검일') or {}
            since = ob.get('asof') or osent.get('asof')
            r_old, r_new, st0 = sent_rule(prev0) if prev0.get('v') == 2 else None, s['v2'].get('규칙', 'v2'), (pv.get('v21') or {}).get('on_from')
            why = None   # 사람이 판을 받아들여도 자료 빠짐·예정 밖 규칙 바뀜까지 받아들이지는 않음(아스트라 12/25 3차 2-3·2-4)
            if W0 is None or not since:
                why = '기준 판을 정할 점검일이 없음'
            elif s['asof'] != exp.isoformat():
                why = f"판정일 {s['asof']}이 확정된 마지막 거래일 {exp}과 다름(종가 늦음)"
            elif W0 < since:
                why = f'기준 판을 앞({W0} < {since})으로 되돌릴 수 없음'
            elif prev0.get('v') == 2 and prev0.get('보낸 점검일') and r_old is None:
                why = '마지막으로 보낸 표의 규칙을 알 수 없음'
            elif r_old and r_old != r_new and not ((r_old, r_new) == ('v2', 'v2.1') and st0 and s['asof'] >= st0):
                why = f'예정하지 않은 규칙 바뀜({r_old} → {r_new})'
            elif ob.get('규칙') == 'v2.1' and r_new != 'v2.1':
                why = '이미 받아들인 v2.1 기준 판을 v2로 되돌릴 수 없음'
            else:
                h = V.holes(pv, dt.date.fromisoformat(since) - dt.timedelta(days=1), exp + dt.timedelta(days=1), closed, a.px)   # 기준 판 날부터 마지막 거래일까지 원본 종가(4차 3-2)
                if h:
                    why = V.hole_text(since, h)
            if why:
                print(f'기준 판을 바꾸지 않음 — {why}(사람 확인)', file=sys.stderr)
                return 1
            if prev0.get('보낸 점검일') and not prev0['보낸 점검일'].get('규칙'):
                r0 = sent_rule(prev0)
                if r0 is None:
                    print('보낸 점검일의 규칙을 알 수 없음 — 기준 판을 바꾸지 않음(사람 확인)', file=sys.stderr)
                    return 1
                prev0['보낸 점검일']['규칙'] = r0   # 기준 판을 바꾸기 전에 마지막으로 보낸 표의 규칙을 적어 둠(전환 판단이 이것을 봄)
            prev0['기준 판'] = {'asof': W0, '판': boards0.get(W0), '규칙': s['v2'].get('규칙', 'v2'), '바꾼 때': now.isoformat(), '까닭': '사람 확인(--accept-board)'}
            if prev0.get('확인 중'):
                prev0['사람 풂'] = now.astimezone(KST).strftime('%m/%d %H:%M')   # 다음 회차가 '확인 끝 — 맞춤표는 다음 점검일' 한 줄을 냄(아스트라 12/25 3차)
            prev0['맞춤 대기'] = now.astimezone(KST).strftime('%m/%d %H:%M')
            prev0.pop('맞춤 까닭', None)
            write_json(a.out, prev0)
            print('기준 판 바꿈', prev0['기준 판'])
            return 0
        # 점검일인데 종가가 아직 안 들어옴 — 미국 동부 18:00(한국 겨울 08:00·여름 07:00) 전이면 알림 없이 기다림(시세 수집이 06:40이라 이른 회차마다 헛 '확인 중'이 나가던 것, 12/22)
        pv = cur_doc['portfolio_v2']
        start = (pv.get('v21') or {}).get('on_from')
        # v2.1은 단계를 날마다 봄 — 주중 종가가 늦거나 빠져도 알아야 함. 계산된 규칙이 아니라 설정·확정 거래일로 정함(SPY가 늦으면 계산은 아직 v2일 수 있음, 아스트라 12/25 ③)
        daily = bool(start and exp.isoformat() >= start)
        en = V.et_now(now.astimezone(dt.timezone.utc))
        if (last is None or last < exp) and (daily or V.is_week_last(exp, closed)) and en.date() == exp and en.hour < 18:
            print(f'{exp} 종가 기다리는 중(자료 {last}까지) — 아직 알리지 않음')
            return 0
        # 이미 지난 점검일 — 표를 보냈거나 기준 판으로 잡은 점검일이고, 다음 거래일 종가만 늦은 것. 체결이 끝난 뒤 '사고팔지 마세요'를 보내지 않게 자료 확인을 다시 하지 않음(12/22)
        sent0 = prev0.get('보낸 점검일') or prev0.get('기준 판') or {}
        past = bool(sent0.get('asof') == s['asof'] and last is not None and last < exp and not V.is_week_last(exp, closed))
        bad, oks = [], []
        rule = s['v2'].get('규칙', 'v2')
        today = s['asof']
        snt0 = prev0.get('보낸 점검일') or {}
        if prev0.get('v') == 2 and snt0 and sent_rule(prev0) is None:   # 옛 상태 파일 — 마지막으로 보낸 규칙을 모르면 일반 표로 내려가지 않게(3차 2-5)
            bad.append('마지막으로 보낸 표의 규칙을 알 수 없음 — 옛 보낸 기록 확인 필요')
        live_send = bool(not a.print and not a.no_notify and (a.notify_dir or a.out == STATE))
        if a.asof and live_send and a.asof != exp.isoformat():   # 지난 판정일 표를 정식으로 내지 않음(3차 2-6)
            bad.append(f"판정일 {a.asof}이 확정된 마지막 거래일 {exp}과 다름 — 지난 판정 주문표는 내지 않음(미리보기는 --no-notify)")
        if start == '2026-12-31':   # 이번 전환의 달력(12/31 판정 → 1/4 체결)을 그대로 확인(3차 3-4)
            d31 = dt.date(2026, 12, 31)
            if d31.isoformat() in closed or '2027-01-01' not in closed or not V.is_week_last(d31, closed) or trading_days(d31 + dt.timedelta(days=1), 0, closed) != dt.date(2027, 1, 4):
                bad.append('휴장 달력 확인 필요 — 12/31 판정·1/4 체결이 아님(projects.json usMarketClosed)')
        if snt0.get('asof') and snt0['asof'] > today:   # 기준 판 유무와 따로 늘 봄
            bad.append(f"종가 자료가 보낸 점검일({snt0['asof']})보다 앞({today})으로 되돌아감 — 사람 확인 필요")
        # 기준 판: 마지막으로 주문표를 보낸 점검일의 판. 매 회차 다시 돌린 그날 판과 같아야 하고, 다르면 사람이 확인할 때까지 막음(저절로 안 풀림).
        base = prev0.get('기준 판')
        boards = s['v2'].get('점검일 판') or {}
        if base:
            bday, old = base['asof'], base.get('규칙', 'v2')
            missed = set()
            if today < bday:
                bad.append(f"종가 자료가 기준 판({bday})보다 앞({today})으로 되돌아감 — 사람 확인 필요")
            if old == rule:
                if boards.get(bday) != base['판']:
                    bad.append(f"{bday} 점검일에 알린 판({base['판']})과 오늘 다시 돌린 그날 판({boards.get(bday)})이 다름 — 과거 종가·배당 자료가 바뀐 듯, 사람 확인 필요")
                missed.update(d for d in boards if bday < d < today)
            elif (old, rule) == ('v2', 'v2.1') and start and bday < start <= today:
                # 예정된 전환(v2 → v2.1). 새 규칙 판은 옛 판과 같을 수 없으니 옛 판은 옛 설정(v21 뺀 것)으로 다시 돌려 대조(아스트라 12/25 ②).
                # 못 보낸 점검일: 전환 전은 옛 달력(주 마지막 거래일), 전환일부터는 새 달력(주 마지막 + 단계 바뀐 날). 전환일 자체는 꼭 보내야 하는 날 — 그 줄이 빠져도 잡게
                missed.update(d for d in boards if bday < d < today and (d >= start or V.is_week_last(dt.date.fromisoformat(d), closed)))
                first = dt.date.fromisoformat(start)   # 꼭 보내야 하는 첫 점검일 = 시작일 뒤 첫 주 마지막 거래일(12/31 시작이면 12/31)
                while first.weekday() >= 5 or first.isoformat() in closed or not V.is_week_last(first, closed):
                    first += dt.timedelta(days=1)
                first = first.isoformat()
                if today > first:
                    missed.add(first)
                elif today == first and not s['v2']['점검일']:
                    bad.append(f'v2.1 첫 점검일({first})이 점검일로 잡히지 않음 — 사람 확인 필요')
                try:
                    o = V.state({k: x for k, x in pv.items() if k != 'v21'}, bday, a.px, closed)
                    got0 = o['판'] if (o.get('asof') == bday and o.get('점검일')) else f"{o.get('asof')} 판(점검일 {o.get('점검일')})"
                except Exception as e:  # noqa: BLE001
                    got0 = f'다시 돌리기 실패({type(e).__name__})'
                if got0 != base['판']:
                    bad.append(f"{bday} 점검일에 알린 v2 판({base['판']})과 옛 설정으로 다시 돌린 판({got0})이 다름 — 과거 종가·배당 자료가 바뀐 듯, 사람 확인 필요")
                elif not bad:
                    oks.append(f"규칙 바뀜(v2 → v2.1) — 기준 판({bday})은 옛 설정으로 다시 돌려 같음, 이번 표는 전환표")
            else:
                bad.append(f"예정하지 않은 규칙 바뀜({old} → {rule}, 기준 판 {bday}, v2.1 시작일 {start}) — 사람 확인 필요")
            if missed:
                bad.append(f"{', '.join(sorted(missed)[-3:])} 점검일 주문표를 보내지 못한 채 지나감 — 사람 확인 필요")
            if not bad and old == rule:
                oks.append(f"기준 판({bday})과 이어짐")
        if daily:
            # 날마다 자료 확인 — 점검일이 아니어도, 지난 점검일 표를 보낸 뒤(past)여도. 주문표 내보내기 전 확인(verify)과 따로(아스트라 12/25 ③).
            # 단계는 SPY만 보므로 SPY는 확정된 마지막 거래일까지 엄격히, 다른 자산의 빈 줄은 점검일이 아니면 경고만(점검일엔 verify가 엄격히 — 3차 3-1)
            try:
                if last is None or last < exp:
                    bad.append(f"종가 자료 늦음 — 확정된 마지막 거래일 {exp}, 자료는 {last}까지")
                since = (base or {}).get('asof') or (snt0 or {}).get('asof')
                if since:
                    d0 = dt.date.fromisoformat(since)
                    spy = V.holes({'rotation': {'universe': []}, 'core': {'assets': []}}, d0, min(last or exp, exp) + dt.timedelta(days=1), closed, a.px)
                    spy = [x for x in spy if x.startswith('SPY ')]
                    if spy:
                        bad.append(V.hole_text(since, spy) + ' — 단계를 알 수 없음')
                    if not s['v2']['점검일']:
                        drop = set((pv.get('v21') or {}).get('removed') or [])
                        other = [x for x in V.holes(pv, d0, exp, closed, a.px) if not x.startswith('SPY ') and x.split(' ')[0] not in drop]
                        if other:
                            oks.append('자료 경고(주문에는 아직 영향 없음, 점검일 전에 채워야 함): ' + V.hole_text(since, other))
                near = ((s['v2'].get('경계') or {}).get('가까운 자산') or {})
                # 단계 경계의 SPY 배당 — 점검일이 아니어도 보고, 확인 못 한 날은 다음 날 경계에서 멀어져도 남겨 둠(3차 2-7)
                pend_div = set(prev0.get('SPY 단계 배당 확인 대기') or [])
                if 'SPY' in near:
                    pend_div.add(today)
                left = []
                for d in sorted(pend_div):
                    dbad = V.div_check(pv, {'경계': {'가까운 자산': {'SPY': ['단계 경계']}}}, dt.date.fromisoformat(d), a.px)[0]
                    if dbad:
                        left.append(d)
                        bad += [f"{d} " + x for x in dbad]
                if left:
                    s['SPY 단계 배당 확인 대기'] = left
            except Exception as e:  # noqa: BLE001
                error_hold(a, now, exp, prev0, 'daily-' + type(e).__name__, f'날마다 확인 코드 오류({type(e).__name__}: {str(e)[:120]})')
                raise
        # 보낸 표의 체결 전에 막혔으면, 체결일이 지난 뒤엔 사람이 실제 체결 여부를 확인할 때까지 막음(3차 2-2 — 안내대로 안 샀으면 계좌는 옛 판)
        # 설정·상태를 못 읽은 날·--hold·판정 오류도 같은 원칙 — 보류 기록의 처음 보류 시각이 체결 마감 전이면 대기(4차 G·H·P)
        pend = pending_fill(prev0, read_hold(a))
        if pend and fill_closed(now, pend['체결일']):
            bad.append(f"{pend['판정일']} 표({pend['체결일']} 종가 체결)의 체결 전에 '사고팔지 마세요'가 나갔음 — 실제 계좌 체결 여부 확인 필요. "
                       "체결일 종가 확정 뒤, 표대로 전부 체결했으면 --fill-ok, 미체결·일부 체결이면 --fill-missed")
        # 아직 보내지 않은 표인데 체결 마감(동부 16:00)이 이미 지남 — 지나간 종가에 체결하라는 표는 내지 않음(4차 2-3 L)
        if live_send and s['v2']['점검일'] and s['asof'] == exp.isoformat() and s.get('체결일') and fill_closed(now, s['체결일']) and snt0.get('asof') != s['asof']:
            bad.append(f"{s['asof']} 표의 체결 시각({s['체결일']} 동부 16:00)이 지남 — 지난 주문표는 내지 않음(사람 확인)")
        # 점검일이거나, 확정된 마지막 거래일이 점검일인데 자료가 늦은 경우 → 내보내기 전 확인. 모르면 막는다.
        if not past and (s['v2']['점검일'] or (V.is_week_last(exp, closed) and (last is None or last < exp))):
            cross = {}
            try:
                sys.path.insert(0, os.path.join(HUB, 'core', 'toss'))
                import read as T   # 서버에서만 있음(토스 일봉) — 없으면 빈 dict
                cross = T.close_map('us_daily', max_age_h=48)
            except Exception:  # noqa: BLE001
                cross = {}
            try:
                good, oks2, bad2 = V.verify(pv, s['v2'], now.astimezone(dt.timezone.utc), closed, a.px, cross,
                                             since=(prev0.get('기준 판') or {}).get('asof'))
            except Exception as e:  # noqa: BLE001 — 확인 코드가 깨져도 말없이 죽지 않고 '확인 중'(4)
                error_hold(a, now, exp, prev0, 'verify-' + type(e).__name__, f'확인 코드 오류({type(e).__name__}: {str(e)[:120]})')
                raise
            oks, bad = oks2 + oks, bad2 + bad
        bad = list(dict.fromkeys(bad))
        oks = list(dict.fromkeys(oks))
        if not pend and bad:
            pend = pending_fill(prev0, None, at=now)
        elif pend and not bad and not fill_closed(now, pend['체결일']):
            pend = None   # 체결 전에 풀림 — '확인 끝, 앞서 보낸 표 그대로'가 나감
        if pend:
            s['체결 확인 대기'] = pend
        if prev0.get('체결 확인 완료') and prev0['체결 확인 완료'] == fill_key(snt0):
            s['체결 확인 완료'] = prev0['체결 확인 완료']   # 그 표가 바뀔 때까지 들고 감(보류 기록에서 되살아나지 않게)
        s['v2']['확인'] = {'통과': not bad, '확인': oks, '막음': bad}
        if True:
            if bad:
                hold = {'날': exp.isoformat() if (last is None or last < exp) else s['asof'], '까닭': bad}
                s['확인 중'] = hold
                s['v2']['주문 보류'] = s['주문']
                s['주문'] = []
                s['sig'] = hashlib.sha1((s['sig'] + '|확인 중|' + json.dumps(hold, ensure_ascii=False)).encode()).hexdigest()[:12]
    else:
        try:
            st_v = json.load(open(a.out, encoding='utf-8')).get('v') if os.path.exists(a.out) else None
        except Exception:  # noqa: BLE001
            st_v = 'broken'
        if st_v in (2, 'broken'):   # v2로 돌던 상태인데 설정에서 portfolio_v2가 사라짐 → 옛 v1 표를 내지 않고 막음(3차 3-5)
            early_hold(a, now, '기준판 설정에 portfolio_v2가 없음 — 옛 v1 규칙으로 돌아가지 않음, 사람 확인 필요')
            return 1
        s = judge(a.asof, px=a.px, cur_path=a.cur)
    s['made'] = now.strftime('%Y-%m-%dT%H:%M+09:00')
    if a.print and hold:   # 막힌 날 미리보기에 맞출 몫·주문 문구를 보이지 않음(3차 3-3)
        import port_v2 as V
        hd = dt.date.fromisoformat(hold['날'])
        print(V.hold_sheet(hold['날'], hold['까닭'], str(trading_days(hd + dt.timedelta(days=1), 0, closed))))
        return 1
    if a.print:
        print(json.dumps({k: s.get(k) for k in ('asof', '주문', '미룸', 'mood', '갈아탈 곳', '모델 몫', 'sig')}, ensure_ascii=False, indent=1))
        if s.get('v') == 2:
            try:   # 미리보기도 실제 지난 상태로 — 정상 판이 전환표로 보이지 않게(아스트라 12/25 2차)
                pp = json.load(open(a.out, encoding='utf-8')) if os.path.exists(a.out) else None
            except Exception:  # noqa: BLE001
                pp = None
            print(order_sheet(s, pp))
        return 0
    prev = None
    if os.path.exists(a.out):
        try:
            prev = json.load(open(a.out, encoding='utf-8'))
        except Exception:
            prev = None
    changed = prev is None or prev.get('sig') != s['sig'] or prev.get('asof') != s['asof'] and bool(s['주문'])
    h_prev = read_hold(a)
    # 앞 회차가 '확인 중'(판정 오류·파일 깨짐·자료 막힘)을 보냈다 풀림 → 풀렸다는 한 줄. 지금도 막혀 있으면 절대 '확인 끝'을 내지 않음(아스트라 12/25 3차 2-1)
    fixed = bool(not hold and ((prev or {}).get('판정 오류') or h_prev
                               or (s.get('v') == 2 and ((prev or {}).get('확인 중') or (prev or {}).get('사람 풂')))))
    same_day = prev is not None and prev.get('asof') == s['asof'] and prev.get('sig') == s['sig'] and not fixed
    if same_day:
        s['made'] = prev.get('made', s['made'])   # 같은 날 같은 판이면 파일을 건드리지 않음(커밋 없음)
        print('같은 판 — 그대로', s['asof'], s['sig'])
        return 0
    if s.get('v') == 2:
        # v2: 주문표는 점검일(그 주 마지막 거래일 종가)에 한 번 — 권고 있으면 한 장, 없으면 [유지] 한 줄. v1 → v2 첫 판정은 점검일에 전환표.
        changed = bool(s['v2']['점검일'] and (prev is None or prev.get('asof') != s['asof'] or prev.get('sig') != s['sig']))
        b0 = (prev or {}).get('기준 판') or {}
        sent = (prev or {}).get('보낸 점검일') or {}   # 실제로 주문표를 보낸 기록 — 기준 판(사람이 --accept-board로 바꿀 수 있음)과 따로 둠
        already = (not hold and s['v2']['점검일'] and sent.get('asof') == s['asof'] and sent.get('판') == s['v2']['판'])
        if already:
            # 이 점검일 주문표는 이미 보냄 — 뒤에 '확인 중'이 났다 풀린 것이면 '확인 끝' 한 줄만, 주문표를 다시 보내지 않음(네온 12/22 ②)
            changed = bool((prev or {}).get('확인 중'))
            s['v2']['맞춤'] = bool(sent.get('맞춤'))
            s['이미 보냄'] = True
        elif past:
            changed = False   # 체결일이 지난 점검일 — 주문표를 뒤늦게 내지 않음(지나간 점검일 막음은 기준 판 대조가 맡음)
        if hold:
            changed = (prev or {}).get('확인 중') != hold   # 같은 까닭이면 '확인 중'을 한 번만
            if legacy_wait(prev, s['v2'].get('규칙', 'v2')):
                s['전환 대기'] = True
        if not s['v2']['점검일'] and legacy_wait(prev, s['v2'].get('규칙', 'v2')):
            s['전환 대기'] = True   # 점검일 전에 v2(·v2.1)로 바뀌면 첫 점검일 주문표에 전환표를 붙임
    nd = a.notify_dir or (NOTIFY if a.out == STATE else None)
    can_send = bool(nd) and not a.no_notify   # --no-notify·알림 폴더 없음이면 '보냄'으로 적지 않음(①)
    if s.get('v') == 2:
        base = (prev or {}).get('기준 판')
        if changed and not hold and s['v2']['점검일'] and not s.get('이미 보냄') and can_send:
            mode = sheet_mode(prev, s['v2'].get('규칙', 'v2'))
            s['v2']['맞춤'] = bool(mode != '일반' or s['주문'])   # 계좌 표가 '이 표대로 맞춤'인지 '참고만'인지 읽는 칸
            s['기준 판'] = {'asof': s['asof'], '판': s['v2']['판'], '규칙': s['v2'].get('규칙', 'v2')}
            s['보낸 점검일'] = {'asof': s['asof'], '판': s['v2']['판'], '규칙': s['v2'].get('규칙', 'v2'), '맞춤': s['v2']['맞춤'], '체결일': s.get('체결일')}
            s.pop('전환 대기', None)
        else:
            if base:
                s['기준 판'] = base
            if (prev or {}).get('보낸 점검일'):
                s['보낸 점검일'] = prev['보낸 점검일']
            if (prev or {}).get('맞춤 대기'):
                s['맞춤 대기'] = prev['맞춤 대기']   # 사람이 기준 판을 다시 잡은 뒤 첫 점검일 표까지 들고 감
                if prev.get('맞춤 까닭'):
                    s['맞춤 까닭'] = prev['맞춤 까닭']
            if legacy_wait(prev, s['v2'].get('규칙', 'v2')):
                s['전환 대기'] = True   # v1 → v2 전환표가 실제로 나갈 때까지 남김(v2 → v2.1은 보낸 점검일의 규칙으로 앎)

    trip_new = []
    if s.get('v') == 2:   # 틀릴 조건이 새로 켜진 날 — 주문표가 안 나가는 회차면 한 줄(주문 아님). 판 지문(sig)에는 넣지 않음
        import port_v2 as V
        s['켜진 틀릴 조건'] = V.trips_on(s['v2'])
        told = dict((prev or {}).get('틀릴 조건 알린 날') or {})   # 문턱 근처에서 켜졌다 꺼졌다 해도 같은 조건은 7일에 한 번만
        near = (dt.date.fromisoformat(s['asof']) - dt.timedelta(days=7)).isoformat()
        trip_new = [k for k in s['켜진 틀릴 조건'] if k not in ((prev or {}).get('켜진 틀릴 조건') or []) and told.get(k, '') <= near]
        if hold:
            trip_new = []   # 막힌 날 값은 믿을 수 없음 — 알리지 않고 알린 날로도 적지 않음(네온 12/22 4)
            s['켜진 틀릴 조건'] = (prev or {}).get('켜진 틀릴 조건') or []
        told.update({k: s['asof'] for k in trip_new})
        if a.out == STATE and prev:   # 새로 켜진 조건은 공개 기록에 한 줄 — 국면이 바뀌어 꺼져도 남게(12/22 D2)
            fresh = [k for k in s['켜진 틀릴 조건'] if k not in (prev.get('켜진 틀릴 조건') or [])]
            if fresh:
                with open(os.path.join(HUB, 'core', 'criteria', 'log.jsonl'), 'a', encoding='utf-8') as f:
                    f.write(json.dumps({'at': now.astimezone(KST).isoformat(timespec='minutes'), 'kind': '틀릴 조건 켜짐', 'by': 'judge.py', 'asof': s['asof'],
                                        '조건': fresh, '대세 하락': s['v2']['국면']['대세 하락(사전 정의)'], 'note': V.dd_text(s['v2'])}, ensure_ascii=False) + '\n')
        s['틀릴 조건 알린 날'] = told
        if changed and not hold and not s.get('이미 보냄'):
            trip_new = []   # 주문표에 같은 줄이 들어감
    s['바뀜'] = bool(changed)
    hist = (prev or {}).get('최근', [])
    hist = ([{'asof': prev['asof'], 'sig': prev['sig'], '주문': [f"{o['asset']} {o['act']}" for o in prev.get('주문', [])]}] if prev else []) + hist
    s['최근'] = hist[:20]
    if s.get('v2'):
        s['v2'].pop('점검일 판', None)   # 2006년부터 모든 점검일 판 — 대조에만 쓰고 공개 파일에는 싣지 않음
    if trip_new and not a.no_notify and nd:
        os.makedirs(nd, exist_ok=True)
        put_text(os.path.join(nd, f"{now.astimezone(KST).strftime('%Y%m%d-%H%M')}-기준판-틀릴조건.md"),
                 f"[포트 v2] {s['asof']} 종가 — 틀릴 조건이 새로 켜짐: {' · '.join(trip_new)}\n주문 아님 — 주간 회의에서 다시 봅니다({V.dd_text(s['v2'])}).\n")
    if fixed and not hold and not changed and not a.no_notify and nd:
        os.makedirs(nd, exist_ok=True)
        snt = s.get('보낸 점검일') or {}
        if (prev or {}).get('사람 풂') or s.get('맞춤 대기'):
            t2 = (f"[포트 {rule_of(s) or 'v2'}] {s['asof']} 종가 판정 확인 끝 — {(prev or {}).get('사람 풂') or s.get('맞춤 대기')} 사람 확인: {s.get('맞춤 까닭') or '기준 판을 다시 잡았습니다'}. "
                  "아직 계좌 맞춤표는 보내지 않았고, 다음 점검일 종가 뒤에 맞출 몫을 보냅니다. 그때까지 모델과 실제 계좌가 다를 수 있습니다"
                  "(바로 맞출지는 석스님 판단).\n")
        elif snt.get('asof') == s['asof']:
            t2 = f"[포트 v2] {s['asof']} 종가 판정 확인 끝 — 앞서 보낸 이 점검일 주문표 그대로입니다(다시 보내지 않음). 체결 예정 {s.get('체결일') or ''} 종가.\n"
        else:
            t2 = (f"[포트 v2] {s['asof']} 종가 판정 확인 끝 — 오류가 풀렸습니다. 새 주문 없음"
                  + ("(주문표는 주 마지막 거래일과 단계가 바뀐 날에만).\n" if (s.get('v2') or {}).get('규칙') == 'v2.1' else "(주문표는 점검일에만).\n"))
        put_text(os.path.join(nd, f"{now.astimezone(KST).strftime('%Y%m%d-%H%M')}-기준판-오류풀림.md"), t2)
    if changed and not a.no_notify and nd:
        key = f"{s['asof'].replace('-', '')}-{s['sig'][:8]}"
        f = sheet_file(nd, now, key, dedupe=not (hold or s.get('이미 보냄')))
        if f is None:
            print('같은 판정 열쇠의 표가 이미 있음 — 다시 쓰지 않음')
        elif hold:
            import port_v2 as V
            hd = dt.date.fromisoformat(hold['날'])
            txt = V.hold_sheet(hold['날'], hold['까닭'], str(trading_days(hd + dt.timedelta(days=1), 0, closed)),
                               '포트 v2.1' if rule_of(s) == 'v2.1' else '포트 v2')
        elif s.get('이미 보냄'):
            txt = (f"[포트 v2] {s['asof']} 종가 판정 확인 끝 — 앞서 보낸 이 점검일 주문표 그대로입니다(판 바뀜 없음, 다시 보내지 않음).\n"
                   f"체결 예정 {s.get('체결일') or ''} 종가.")
        else:
            txt = order_sheet(s, prev)
        if f:
            put_text(f, txt + '\n')
            print('주문표', f)
    # 표를 먼저 쓰고 상태는 나중(①) — 그 사이 멈추면 다음 회차가 표를 다시 냄(한 장 더 갈 수는 있어도 안 나가지는 않음)
    if s.get('v') == 2 and (changed or fixed or trip_new) and not can_send:
        print('알림을 보낼 수 없는 회차(--no-notify 등) — 보낼 표·확인 끝이 있어 상태 파일·보류 기록을 건드리지 않음')
        return 0
    write_json(a.out, s)
    if s.get('v') == 2:
        if hold:
            set_hold(a, now, 'judge', hold['까닭'], hold['날'])
        else:
            clear_hold(a)
    print('판정', s['asof'], '바뀜' if changed else '그대로', '주문', [(o['asset'], o['act']) for o in s['주문']])
    return 0


if __name__ == '__main__':
    sys.exit(main())
