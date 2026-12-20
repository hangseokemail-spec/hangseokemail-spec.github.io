# 크기 규칙 재시험(석스님 12/20 09:36 "전부 또는 절반, 한 번에") — 안전층·다시 키우기·반등 콜을 '나눠서'(옛 규칙)와 '한 번에'(새 규칙)로 견줌.
# 틀: core/council/2026-12-19-speed/bt/dial50_extra.py(a4·다이얼 50·코어 20%) 그대로 — 신호 그날 종가, 체결 다음 장 종가, 바꾼 양 × 0.05%. 자료 stock/data/px(원천 호출 0).
#   python3 core/criteria/engine/bt_sizing.py   → core/criteria/engine/bt_sizing.json
import json, os
import numpy as np
exec(open('/home/user/hangseokemail-spec.github.io/core/council/2026-12-19-speed/bt/dial50_extra.py').read().split("O = {")[0])
SUBK = 'a4 방어주+자기출구, SPY 아래면 SHY'
CORE = .2
base_trig = {k: trig(A[k]) for k in ('SMH', 'QQQ')}
g200 = ~np.isnan(sma(A['SMH'], 200)) & (A['SMH'] < sma(A['SMH'], 200))


def target(k):
    w = base_trig[k].copy()
    return np.where(g200, w * .5, w) if k == 'SMH' else w


def split_path(tg, first=1 / 3, wait=5):
    """옛 규칙 흉내: 목표가 올라가는 날 오른 몫의 first만 먼저, wait일 뒤에도 목표가 그대로면 나머지. 내려가는 날은 바로(출구는 옛 규칙도 전량)."""
    w = np.zeros(N); cur = 0.0; pend = None
    for i in range(N):
        t = tg[i]
        if t < cur - 1e-12:
            cur = t; pend = None
        elif t > cur + 1e-12 and pend is None:
            cur = cur + (t - cur) * first; pend = (i + wait, t)
        if pend and i >= pend[0]:
            if tg[i] >= pend[1] - 1e-12:
                cur = max(cur, pend[1])
            pend = None
        w[i] = cur
    return w


def run(wS, wQ):
    """다이얼 50 출구판(빠진 몫 a4) 80% + 코어 20%."""
    x = .5
    WS['SMH'], WS['QQQ'] = wS, wQ
    r, to, W = book(x, SUBK)
    bh = x * R['SMH'] + (1 - x) * R['QQQ']
    return CORE * bh + (1 - CORE) * r, to * (1 - CORE)


def table(r, to):
    q = rep(r, to)
    return {p: (q[p]['CAGR'], q[p]['MDD'], q[p].get('바꿈')) for p in ('5년', '2년', '1년', '검증25~26', '2007~26')}


OUT = {'원칙': 'dial50_extra.py 틀 · a4 · 다이얼 50 · 코어 20% · 다음 장 종가 체결 · 0.05%', '기준일': str(DATES[-1])}
tS, tQ = target('SMH'), target('QQQ')
OUT['안전층·다시 키우기'] = {
    '새 규칙(한 번에: 출구 전부·다시 들기 전부·200일선 문 절반/전부)': table(*run(tS, tQ)),
    '옛 규칙 A(다시 들기 1/3 먼저, 5일 뒤 나머지)': table(*run(split_path(tS, 1 / 3), split_path(tQ, 1 / 3))),
    '옛 규칙 B(반도체 다시 키우기 절반 먼저, 5일 뒤 나머지 — SMH만)': table(*run(split_path(tS, .5), tQ)),
}
# 반등 콜: 테마 지수(flow_lib 19묶음, 지금 구성 — 생존 편향) 첫 울림 다음 장에 QQQ 몫의 10%를 테마로, 10거래일 뒤 되돌림·테마 10일 −3%면 전부·+8%면 익절 몫
TH = {'메모리·저장': 'MU SNDK WDC STX', '반도체 장비': 'AMAT LRCX KLAC ASML', 'AI 연산칩': 'NVDA AMD ARM QCOM', '네트워크칩': 'AVGO MRVL CRDO ALAB RMBS',
      '아날로그칩': 'TXN ADI NXPI ON', '파운드리': 'TSM INTC', '광·네트워크장비': 'ANET LITE COHR CIEN GLW APH CSCO', 'AI 서버·냉각': 'DELL HPE SMCI VRT FIX',
      '전력·원전': 'ETN PWR CEG VST NRG BE GEV OKLO SMR CCJ', '소프트웨어': 'ORCL IBM CRM ADBE NOW INTU PLTR DDOG SNOW MDB SHOP APP SNPS CDNS',
      '사이버보안': 'CRWD PANW FTNT ZS NET OKTA', '대형 플랫폼': 'AAPL MSFT GOOGL AMZN META NFLX', '방어주': 'WMT COST KO PEP PG PM MO MCD NEE SO DUK T VZ',
      '금리 민감': 'O AMT PLD EQIX DLR HD', '금융': 'JPM BAC WFC C GS MS SCHW AXP BX BLK', '방산·항공': 'BA LMT RTX NOC GD GE',
      '에너지': 'XOM CVX COP SLB OXY EOG LNG WMB KMI OKE', '고변동 성장': 'COIN HOOD SOFI MSTR RKLB ASTS IONQ TSLA'}


def theme(mem):
    rs = []
    for t in mem.split():
        if os.path.exists(f'stock/data/px/{t}.json'):
            a = arr(t); r = np.full(N, np.nan); r[1:] = a[1:] / a[:-1] - 1; r[np.isnan(a)] = np.nan; rs.append(r)
    rr = np.nanmean(np.array(rs), 0) if rs else np.zeros(N)
    return np.nan_to_num(rr)


TR = {k: theme(v) for k, v in TH.items()}
TI = {k: np.cumprod(1 + v) for k, v in TR.items()}


def fires(k):
    a, r = TI[k], TR[k]
    sd = np.array([np.std(r[i - 59:i + 1]) if i >= 60 else np.nan for i in range(N)])
    h20 = rmax(a, 20); draw = a / h20 - 1
    rd = np.array([np.min(draw[max(0, i - 4):i + 1]) for i in range(N)])
    z1 = r / sd; z2 = np.r_[np.nan, np.nan, a[2:] / a[:-2] - 1] / (sd * 2 ** .5)
    f = (rd <= -.10) & ((z1 >= 1.5) | (z2 >= 1.5))
    f = np.nan_to_num(f).astype(bool)
    first = f & ~np.array([f[max(0, i - 4):i].any() for i in range(N)])
    return first


FI = {k: fires(k) for k in TH}


def overlay(take):
    """전술 몫(하루 하나, 합계 ≤10%): QQQ 몫 10%를 테마로. take = +8%에서 덜 몫(새 0.5 / 옛 1/3 / 0 없음)."""
    w = np.zeros(N); src = np.zeros(N); i = 0; n = 0
    while i < N - 2:
        ks = [k for k in TH if FI[k][i]]
        if not ks:
            i += 1; continue
        k = sorted(ks)[0]; n += 1
        e = i + 1; px0 = TI[k][e]; size = .1; took = False
        for j in range(e, min(N, e + 11)):
            if j + 1 < N:
                w[j + 1] = size; src[j + 1] = 1
            if j - 10 >= 0 and TI[k][j] / TI[k][j - 10] - 1 <= -.03:
                break
            if not took and take > 0 and TI[k][j] / px0 - 1 >= .08:
                size = size * (1 - take); took = True
        i = j + 1
        OV.setdefault(take, []).append(k)
    return w, n


OV = {}
r0, to0 = run(tS, tQ)
for nm, take in (('새 규칙: +8%에서 절반 한 번에', .5), ('옛 규칙: +8%에서 1/3', 1 / 3), ('익절 없음(10일 뒤 전부)', 0.0)):
    w, n = overlay(take)
    # 무게 w는 '이틀 뒤 수익'에 붙도록 이미 하루 밀었음(체결 다음 장). 테마 − QQQ 차익을 코어 밖 QQQ 몫(0.4·출구 상태)에서 빌림.
    qshare = (1 - CORE) * .5 * tQ + CORE * .5
    wl = w * qshare   # w는 이미 수익 날에 맞춤(신호 i → 체결 i+1 → 수익 i+2)
    # 그날 든 테마 수익: overlay가 고른 테마 순서를 다시 따라감
    rr = r0.copy(); picks = OV.get(take, [])
    pos = np.where(np.diff(np.r_[0, (w > 0).astype(int)]) == 1)[0]
    for s_i, k in zip(pos, picks):
        j = s_i
        while j < N and w[j] > 0:
            rr[j] += wl[j] * (TR[k][j] - R['QQQ'][j]) - (COST * wl[j] if j == s_i else 0)
            j += 1
    OUT.setdefault('반등 콜(전술 몫 하나·QQQ 몫 10%)', {})[f'{nm} ({n}번)'] = table(rr, to0)
json.dump(OUT, open('core/criteria/engine/bt_sizing.json', 'w'), ensure_ascii=False, indent=1, default=str)
for k, v in OUT.items():
    if isinstance(v, dict):
        for kk, vv in v.items(): print(k, '|', kk, vv)
