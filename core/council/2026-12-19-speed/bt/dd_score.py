# 낙폭 목표로 다시 채점 (12/19 B 실행기(즉시) — 일감 20261219-1405). 허브 맨 위에서 돈다: python3 core/council/2026-12-19-speed/bt/dd_score.py
# 목표 함수(brief 0-3): 1순위 추세 — 보유분 고점 대비 낙폭 −15% 목표·−20% 상한. 2순위 어느 정도 저점에 사기. 수익은 그다음.
# 원칙은 다른 시험과 같다: i일 종가에 정한 비중은 i+1일 종가에 체결(그 다음 날 수익부터), 바꿀 때마다 0.05%. 현금 이자 0.
# ① 기존 세 자리 규칙(b-research·b-flow·b-trigger)을 같은 표로 다시 채점 ② 추세 필터 위에서만 사고 추세 이탈에 더는 조합을 2021~24에서 고르고 2025~26에 검증.
import sys, os, json, itertools
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from flow_lib import *
from res_sig import staged, sc, PICK5, SMH, QQQ

COST = .0005
BASK = 'NVDA AVGO AMD TSM MU AMAT LRCX KLAC ASML ANET MRVL'.split()   # 반도체·AI 대형주 바구니(같은 몫, 매일 맞춤) — 시험 대상일 뿐 보유 아님
BR_ = np.nanmean(np.array([R[t] for t in BASK]), 0); BASKET = np.cumprod(1 + np.nan_to_num(BR_))
ASSET = {'SMH': SMH, 'QQQ': QQQ, '반도체·AI 바구니': BASKET}
PER = [('5년', F5, N), ('2년', IDX[min(x for x in DATES if x >= WIN[1][1])], N), ('1년', IDX[min(x for x in DATES if x >= WIN[2][1])], N),
       ('3개월', IDX[min(x for x in DATES if x >= WIN[4][1])], N), ('고르기 2021~24', F0, ISPL), ('검증 2025~26', ISPL, N)]


def run(a, w):
    r = np.nan_to_num(rets(a)); ww = np.r_[[1, 1], np.asarray(w, float)[:-2]]; t = np.abs(np.diff(ww, prepend=1))
    return ww * r - t * COST, t


def dd_stats(r, i0, i1):
    c = np.cumprod(1 + np.nan_to_num(r[i0:i1])); pk = np.maximum.accumulate(np.r_[1, c])[1:]; dd = c / pk - 1
    def ep(x):   # 고점에서 −x를 넘은 횟수(새 고점이 나와야 다음 번으로 셈)
        n, on = 0, False
        for i in range(len(dd)):
            if not on and dd[i] <= -x: n += 1; on = True
            if dd[i] >= 0: on = False
        return n
    y = len(c) / 252
    return dict(낙폭=round(float(dd.min()) * 100, 1), 넘15=ep(.15), 넘20=ep(.20), 안15=round(float((dd > -.15).mean()) * 100), 연수익=round(float(c[-1] ** (1 / y) - 1) * 100, 1))


def score(r, t, b):
    o = {}
    for pn, i0, i1 in PER:
        s, q = dd_stats(r, i0, i1), dd_stats(b, i0, i1)
        o[pn] = dict(**s, 그냥낙폭=q['낙폭'], 그냥넘15=q['넘15'], 그냥넘20=q['넘20'], 그냥연수익=q['연수익'], 내준수익=round(q['연수익'] - s['연수익'], 1), 바꾼횟수=int((t[i0:i1] > 1e-9).sum()))
    return o


OUT = {'기존': {}, '조합_고르기': [], '조합_뽑힘': {}}
# ── ① 기존 규칙
s200 = {k: sma(a, 200) for k, a in ASSET.items()}
OLD = {}
for k, a in ASSET.items():
    OLD[f'{k} · 200일선 아래면 멈춤(b-research 2)'] = (a, np.where(a < s200[k], 0, 1.))
    OLD[f'{k} · QQQ 3단 덜기 신호(b-research 1)'] = (a, staged(sc(PICK5)))
# b-trigger: 출구 '테마(자기) 10일 −3%에서 덜기' + 다시 들 때는 미리 건 가격 '20일 최고 종가 돌파'(트리거판 약속)
def trig_rule(a, cut=-.03, part=0.):
    m10 = mom(a, 10); h20 = rmax(a, 20); w = np.ones(N); on = True
    for i in range(1, N):
        if on and m10[i] <= cut: on = False
        elif not on and a[i] >= h20[i - 1]: on = True
        w[i] = 1 if on else part
    return w
for k, a in ASSET.items():
    OLD[f'{k} · 10일 −3% 덜기 → 20일 고점 돌파에 다시(b-trigger 출구)'] = (a, trig_rule(a))
    OLD[f'{k} · 10일 −3%에 2/3 덜기 → 20일 고점 돌파에 다시'] = (a, trig_rule(a, part=1/3))
for nm, (a, w) in OLD.items():
    r, t = run(a, w); OUT['기존'][nm] = score(r, t, np.nan_to_num(rets(a)))
# b-flow: 느린 상대강도 순환(테마 120·60일, 상위 4, 10일마다) — 같은 몫 테마 대비
def rotate(T, Rr, look, step, top, off=0):
    K = list(T); mm = np.array([mom(T[k], look) for k in K]); X = np.array([Rr[k] for k in K]); cur, nxt = [], None; r = np.zeros(N); to = np.zeros(N)
    for i in range(F0, N):
        if cur: r[i] = np.nanmean(X[cur, i])
        if nxt is not None: ch = len(set(nxt) - set(cur)) / top; r[i] -= 2 * ch * .001; to[i] = 2 * ch; cur = nxt; nxt = None
        if (i - F0 - off) % step == 0:
            s = np.nan_to_num(mm[:, i], nan=-9); nxt = list(np.argsort(-s)[:top]); nxt = None if set(nxt) == set(cur) else nxt
    return r, to
eqT = np.nanmean([TR[k] for k in THEMES], 0); eqT[:F0] = 0
for look in (120, 60):
    r, t = rotate(TI, TR, look, 10, 4); OUT['기존'][f'테마 순환 상위4 · {look}일 · 10일마다(b-flow 3) — 견줌은 같은 몫 테마'] = score(r, t, eqT)
    # 순환에 200일선 덮개: 같은 몫 테마 지수가 200일선 아래면 멈춤
    ei = np.cumprod(1 + eqT); g = np.r_[[1, 1], (ei >= sma(ei, 200)).astype(float)[:-2]]; g[np.isnan(sma(ei, 200))] = 1
    t2 = t + np.abs(np.diff(g, prepend=1)); OUT['기존'][f'테마 순환 상위4 · {look}일 + 테마 200일선 덮개'] = score(r * g - np.abs(np.diff(g, prepend=1)) * COST, t2, eqT)

# ── ② 추세 필터 위에서만 사고, 추세 이탈에 덜기
def feats(a):
    s50, s200_, s10 = sma(a, 50), sma(a, 200), sma(a, 10)
    up50 = s50 > np.r_[np.full(10, np.nan), s50[:-10]]
    lo20 = rmin(a, 20); lo2 = np.r_[np.full(20, np.nan), lo20[:-20]]; hi20 = rmax(a, 20); hi2 = np.r_[np.full(20, np.nan), hi20[:-20]]
    hl = (lo20 > lo2) & (hi20 > hi2)
    return dict(s50=s50, s200=s200_, s10=s10, up50=up50, hl=hl, hi20=hi20, lo20=lo20)
FILT = {'필터 없음': lambda f, a: np.ones(N, bool), '200일선 위': lambda f, a: a > f['s200'], '200일선 위+50일선 오름': lambda f, a: (a > f['s200']) & f['up50'],
        '200일선 위+50일선 오름+고점·저점 높아짐': lambda f, a: (a > f['s200']) & f['up50'] & f['hl']}
ENTRY = ['추세 켜지면 바로', '20일 고점 돌파', '눌림 −5% 뒤 오른 날', '눌림 −8% 뒤 오른 날']
EXIT = ['200일선 이탈', '+50일선 아래·꺾임', '+보유 고점 −8%', '+보유 고점 −10%', '+보유 고점 −12%', '+20일 저점 깨짐', '+50일선 아래·꺾임 +보유 고점 −10%', '+10일 −3%', '+10일 −5%', '+10일 −3% +보유 고점 −10%']
PARTS = [0., 1/3]
def combo(a, f, fl, en, ex, part):
    on_t = np.nan_to_num(FILT[fl](f, a)).astype(bool); w = np.ones(N); hold = False; pk = 0; pull = np.zeros(N, bool)
    dd20 = a / f['hi20'] - 1
    for i in range(201, N):
        if hold:
            pk = max(pk, a[i]); out = a[i] < f['s200'][i] if fl != '필터 없음' else False
            if '50일선' in ex: out |= (a[i] < f['s50'][i]) and not f['up50'][i]
            for s in (8, 10, 12):
                if f'−{s}%' in ex and a[i] <= pk * (1 - s / 100): out = True
            if '20일 저점' in ex: out |= a[i] < f['lo20'][i - 1]
            for s in (3, 5):
                if f'10일 −{s}%' in ex and a[i] / a[i - 10] - 1 <= -s / 100: out = True
            if out: hold = False
        else:
            if on_t[i]:
                if en == '추세 켜지면 바로': go = True
                elif en == '20일 고점 돌파': go = a[i] >= f['hi20'][i - 1]
                else:
                    p = .05 if '5%' in en else .08; go = np.nanmin(dd20[i - 10:i + 1]) <= -p and a[i] > a[i - 1]
                if go: hold = True; pk = a[i]
        w[i] = 1 if hold else part
    return w
grid = []
for k, a in ASSET.items():
    f = feats(a); b = np.nan_to_num(rets(a))
    for fl, en, ex, part in itertools.product(FILT, ENTRY, EXIT, PARTS):
        w = combo(a, f, fl, en, ex, part); r, t = run(a, w); sel = dd_stats(r, F0, ISPL); bh = dd_stats(b, F0, ISPL)
        grid.append(dict(자산=k, 필터=fl, 사기=en, 덜기=ex, 남김=round(part, 2), **{f'고르기_{x}': v for x, v in sel.items()}, 고르기_바꾼=int((t[F0:ISPL] > 1e-9).sum()), _w=w))
# 고르기 기준(2021~24만): 낙폭 −20% 안(필수) → 점수 = 연수익 − 2×max(0, −15−낙폭) − 0.02×바꾼횟수. 자산마다 다른 꼴의 상위 하나씩 + 전체 상위
for g in grid: g['점수'] = round(g['고르기_연수익'] - 2 * max(0, -15 - g['고르기_낙폭']) - .02 * g['고르기_바꾼'] - (99 if g['고르기_낙폭'] < -20 else 0), 2)
grid.sort(key=lambda g: -g['점수'])
OUT['조합_고르기'] = [{k: v for k, v in g.items() if k != '_w'} for g in grid[:40]]
pick = []
for k in ASSET:
    best = [g for g in grid if g['자산'] == k and g['점수'] > -50][:3]
    pick += best
for g in pick:
    a = ASSET[g['자산']]; r, t = run(a, g['_w'])
    OUT['조합_뽑힘'][f"{g['자산']} · {g['필터']} · 사기 {g['사기']} · 덜기 {g['덜기']} · 남김 {round(g['남김'] * 100)}%"] = dict(점수=g['점수'], **score(r, t, np.nan_to_num(rets(a))))
# 고르기 상위 20개 꼴이 검증에서 얼마나 무너지나(과적합 점검): 고르기 점수와 검증 낙폭·연수익 상관
top = [g for g in grid if g['점수'] > -50]
vs = [(g['점수'], dd_stats(run(ASSET[g['자산']], g['_w'])[0], ISPL, N)) for g in top]
OUT['과적합점검'] = dict(조합수=len(grid), 낙폭20안_고르기=len(top), 검증에서도_20안=sum(v['낙폭'] > -20 for _, v in vs), 검증에서도_15안=sum(v['낙폭'] > -15 for _, v in vs),
                       점수와검증연수익상관=round(float(np.corrcoef([s for s, _ in vs], [v['연수익'] for _, v in vs])[0, 1]), 2) if len(vs) > 2 else None)
OUT['자산별지속'] = {}
for k in ASSET:
    z = [(g, dd_stats(run(ASSET[k], g['_w'])[0], ISPL, N)) for g in grid if g['자산'] == k and g['점수'] > -50]
    OUT['자산별지속'][k] = dict(고르기20안=len(z), 검증20안=sum(v['낙폭'] > -20 for _, v in z), 검증15안=sum(v['낙폭'] > -15 for _, v in z),
        검증20안_내준수익중앙=round(float(np.median([dd_stats(np.nan_to_num(rets(ASSET[k])), ISPL, N)['연수익'] - v['연수익'] for _, v in z if v['낙폭'] > -20])), 1) if any(v['낙폭'] > -20 for _, v in z) else None,
        덜기별_검증20안={ex: f"{sum(v['낙폭'] > -20 for g, v in z if g['덜기'] == ex)}/{sum(1 for g, v in z if g['덜기'] == ex)}" for ex in EXIT})
# 지금 상태(12/17 종가 기준)
OUT['지금'] = {k: dict(종가대200일선=round(float(a[-1] / s200[k][-1] - 1) * 100, 1), 고점대비=round(float(a[-1] / np.nanmax(a[-252:]) - 1) * 100, 1)) for k, a in ASSET.items()}
OUT['기준일'] = str(DATES[-1])
json.dump(OUT, open(os.path.join(HERE, 'dd_score.json'), 'w'), ensure_ascii=False, indent=0)
def line(nm, o):
    return nm + ' | ' + ' | '.join(f"{p} {o[p]['낙폭']}/{o[p]['그냥낙폭']} ({o[p]['넘15']},{o[p]['넘20']}|{o[p]['그냥넘15']},{o[p]['그냥넘20']}) {o[p]['연수익']}/{o[p]['그냥연수익']} 바꿈{o[p]['바꾼횟수']}" for p, _, _ in PER)
for nm, o in OUT['기존'].items(): print(line(nm, o))
print('---- 뽑힘'); [print(line(nm, o)) for nm, o in OUT['조합_뽑힘'].items()]
print(OUT['과적합점검'], OUT['지금']); [print(k, v) for k, v in OUT['자산별지속'].items()]
# ── ③ 크기로 맞추기: 반도체·AI 바구니 x + QQQ (1−x) 섞기(매일 맞춤). 타이밍만으로 안 되는 낙폭을 몫으로 맞출 수 있나
MIX = {}
rb_bh, rq_bh = np.nan_to_num(rets(BASKET)), np.nan_to_num(rets(QQQ))
rb_tr, tb = run(BASKET, trig_rule(BASKET)); rq_tr, tq = run(QQQ, trig_rule(QQQ))
def vt(r, tgt=.20, n=20):   # 변동성 맞추기: 20일 실현 변동성이 목표보다 크면 줄임(다음 장 반영)
    v = rstd(r, n) * 252 ** .5; w = np.clip(np.nan_to_num(tgt / v, nan=1), 0, 1); w = np.r_[[1, 1], w[:-2]]; t = np.abs(np.diff(w, prepend=1)); return w * r - t * COST, t
for x in (.2, .3, .4, .5, .7):
    MIX[f'그냥 섞기 바구니 {int(x*100)}%'] = (x * rb_bh + (1 - x) * rq_bh, np.zeros(N))
    MIX[f'둘 다 b-trigger 출구 · 바구니 {int(x*100)}%'] = (x * rb_tr + (1 - x) * rq_tr, x * tb + (1 - x) * tq)
    m = x * rb_bh + (1 - x) * rq_bh; MIX[f'섞고 변동성 20% 맞추기 · 바구니 {int(x*100)}%'] = vt(m)
    MIX[f'둘 다 b-trigger 출구 + 변동성 20% · 바구니 {int(x*100)}%'] = vt(x * rb_tr + (1 - x) * rq_tr)
OUT['섞기'] = {}
for nm, (r, t) in MIX.items():
    x = int(nm.rsplit(' ', 1)[1][:-1]) / 100; OUT['섞기'][nm] = score(r, t, x * rb_bh + (1 - x) * rq_bh)
print('---- 섞기 (견줌 = 같은 몫 그냥 섞기)'); [print(line(nm, o)) for nm, o in OUT['섞기'].items()]
json.dump(OUT, open(os.path.join(HERE, 'dd_score.json'), 'w'), ensure_ascii=False, indent=0)
# ── ④ 민감도: 출구 문턱(10일 −2~−6%)과 다시 들 돌파 창(10·20·50일)을 바꿔도 남나 — 바구니 50% + QQQ 50%
def trig2(a, cut, hw, look=10):
    m = mom(a, look); h = rmax(a, hw); w = np.ones(N); on = True
    for i in range(1, N):
        if on and m[i] <= cut: on = False
        elif not on and a[i] >= h[i - 1]: on = True
        w[i] = 1 if on else 0
    return w
OUT['민감도'] = {}
for cut in (-.02, -.03, -.04, -.05, -.06):
    for hw in (10, 20, 50):
        rb, t1 = run(BASKET, trig2(BASKET, cut, hw)); rq, t2 = run(QQQ, trig2(QQQ, cut, hw)); o = score(.5 * rb + .5 * rq, .5 * t1 + .5 * t2, .5 * rb_bh + .5 * rq_bh)
        OUT['민감도'][f'10일 {int(cut*100)}% · {hw}일 고점 돌파'] = o
        print(f'{int(cut*100)}% {hw}일', ' | '.join(f"{p} {o[p]['낙폭']} ({o[p]['넘15']},{o[p]['넘20']}) 내줌 {o[p]['내준수익']}" for p in ('고르기 2021~24', '검증 2025~26', '5년', '1년', '3개월')))
json.dump(OUT, open(os.path.join(HERE, 'dd_score.json'), 'w'), ensure_ascii=False, indent=0)
# 지금 켜짐/꺼짐(12/17 종가 기준, 다음 장 체결)과 마지막으로 바뀐 날
OUT['지금_출구규칙'] = {}
for k, a in ASSET.items():
    for cut, hw in ((-.03, 20), (-.05, 20)):
        w = trig2(a, cut, hw); ch = np.where(np.diff(w) != 0)[0]
        OUT['지금_출구규칙'][f'{k} · 10일 {int(cut*100)}% · {hw}일 돌파'] = dict(지금='들기' if w[-1] else '덜어 둠', 마지막바뀜=str(DATES[ch[-1] + 1]) if len(ch) else None, 다시들값=round(float(rmax(a, hw)[-1]), 2) if not w[-1] else None)
print(OUT['지금_출구규칙'])
json.dump(OUT, open(os.path.join(HERE, 'dd_score.json'), 'w'), ensure_ascii=False, indent=0)
