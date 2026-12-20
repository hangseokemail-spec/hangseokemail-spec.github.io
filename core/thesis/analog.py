#!/usr/bin/env python3
"""닮은 과거 꺼내기 + '먼저 가 있을 자리' — 뇌의 에피소드 기억 1판 (2026-12-20 brief-chart, 석스님 직접 지시).

석스님 12/20: "이거 언제 뭐랑 비슷한데를 누구보다 빠르게 꺼내고 … 이렇다면 이렇게 돼야 하는데 같은 추론으로 예측 성공률을 키우는"
· "남이 보지 못하는 변화를 먼저 보고, 그 자리에 대장주를 골라서 누워있자" · "2023년 AI 출현 이후만, 최근일수록 가중치".
설계·사전 등록: core/thesis/ANALOG.md (이 파일의 상수는 그 문서 2절과 같아야 한다 — 결과를 보고 바꾸지 않는다).

하는 일(코드만, 토큰 0)
 1) 상태(state): 미국 마감마다 세상 상태 12칸(지수·반도체·소프트웨어·소형주·VIX·VIX 기간구조·신용·금리·달러·유가·한국)을
    그날까지의 자료로만 252거래일 z로 잰다.  → 에피소드 창고 = 2023-01-03 이후 매 거래일의 상태 + (따로) 그 뒤 결과.
 2) 닮은 과거(recall): 오늘 상태와 가장 가까운 과거 날 K개(서로 10거래일 이상 떨어짐, 결과가 이미 확정된 날만, 최근 60거래일 제외).
    무게 = 최근 가중 0.5^(나이일/H) × 1/(1+거리).
 3) 조건부 예측(pred): 닮은 날들 뒤 40거래일에 업종·종목이 S&P 500(SPY)을 이긴 무게 비율 p vs 같은 무게로 센 평소 비율 base.
 4) 먼저 가 있을 자리(spots): p−base가 큰 종목 중 '아직 안 움직였고'(최근 20일 SPY 대비 ≤ 0) '대비 신호'(추정치 상향 rev30>0
    또는 +1y EPS 30일 변화 > 0 — core/data/yf_est*.json, 없으면 '모름')가 있는 곳 상위 5.  비교 갈래 = 지금 이미 센 종목(모멘텀) 5.
 5) 장부(ledger): 매일 예측·후보·비교 갈래를 그림자 장부에 박제 → 만기(40거래일) 뒤 코드가 브라이어·초과수익으로 채점.

    python3 core/thesis/analog.py today  [--date YYYY-MM-DD] [--cache DIR]     # 오늘 판 → core/thesis/analog/today.json·<날짜>.json·ledger.jsonl
    python3 core/thesis/analog.py backtest --cache DIR                         # 사전 등록 시험(2026 홀드아웃 1회) → analog/backtest.json
    python3 core/thesis/analog.py score  [--cache DIR]                         # 만기 된 장부 줄 채점 → analog/score.json
    python3 core/thesis/analog.py selftest

원칙: 보유·비중과 무관. 화면에 숫자·개념어를 내지 않는다(브리프 편집장 참고 재료). 실전 기억(memory/·lines.json·long.json)에 쓰지 않는다.
"""
import argparse
import datetime as dt
import glob
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, 'analog')
KST = dt.timezone(dt.timedelta(hours=9))

# ── 사전 등록 상수(ANALOG.md 2절) ───────────────────────────────────────────
START = '2023-01-01'          # 석스님: ChatGPT(2022-11-30) 뒤 2023년부터
H_DAYS = 365                  # 최근 가중 반감기(Fable·네온 12개월, 아스트라 18개월 → 둘이 같은 365일; 182·548은 민감도만)
K = 10                        # 닮은 날 수
GAP = 10                      # 닮은 날끼리 최소 간격(거래일)
EXCL = 60                     # 최근 60거래일은 닮은 날로 안 씀(같은 국면 반복 방지)
ZWIN = 252                    # z 창(그날까지)
HZ = 40                       # 예측 시차(거래일 ≈ 2개월 — 석스님 '앞보기 보통 2개월')
EDGE = 0.15                   # 후보 문턱: p − base ≥ 0.15
PMIN = 0.60                   # 그리고 p ≥ 0.60
NSPOT = 5
HOLD_FROM = '2026-01-01'      # 홀드아웃(시험) 시작 — 2023~2025는 짓기, 2026은 한 번만 시험
BENCH = 'SPY'
FEATS = [  # (이름, 종류, 계열들, 창)
    ('spy20', 'ret', ['SPY'], 20),
    ('semi20', 'rel', ['SMH', 'SPY'], 20),
    ('semi60', 'rel', ['SMH', 'SPY'], 60),
    ('sw_semi20', 'rel', ['IGV', 'SMH'], 20),
    ('small20', 'rel', ['IWM', 'SPY'], 20),
    ('vix', 'loglvl', ['^VIX'], 0),
    ('vterm', 'ratio', ['^VIX', '^VIX3M'], 0),
    ('credit20', 'rel', ['HYG', 'IEF'], 20),
    ('rate20', 'diff', ['^TNX'], 20),
    ('usd20', 'ret', ['DX-Y.NYB'], 20),
    ('oil20', 'ret', ['CL=F'], 20),
    ('kr20', 'rel', ['^KS11', 'SPY'], 20),
]
SECTORS = ['XLK', 'SMH', 'IGV', 'CIBR', 'XLE', 'XLF', 'XLI', 'XLU', 'XLV', 'XLY', 'XLP', 'XLB', 'XLRE', 'XLC',
           'XBI', 'ITA', 'KRE', 'XHB', 'URA', 'GRID', 'PAVE']
SECTOR_KO = {'XLK': '정보기술', 'SMH': '반도체', 'IGV': '소프트웨어', 'CIBR': '사이버보안', 'XLE': '에너지', 'XLF': '금융',
             'XLI': '산업재', 'XLU': '유틸리티', 'XLV': '헬스케어', 'XLY': '경기소비재', 'XLP': '필수소비재', 'XLB': '소재',
             'XLRE': '부동산', 'XLC': '커뮤니케이션', 'XBI': '바이오', 'ITA': '방산·항공', 'KRE': '지역은행', 'XHB': '주택건설',
             'URA': '우라늄·원전', 'GRID': '전력망', 'PAVE': '인프라 건설'}


# ── 자료 ────────────────────────────────────────────────────────────────
def stock_list():
    try:
        L = json.load(open(os.path.join(HUB, 'chart', 'data', 'index.json'), encoding='utf-8'))['list']
        return [(x['t'], x.get('n') or x['t'], x.get('s')) for x in L if x.get('t')]
    except Exception:
        return []


def load_px(syms, cache=None, since='2021-12-01'):
    """{종목: [(날짜, 조정가)]}. cache 폴더(<종목>.json = [[날짜, 값], …])가 있으면 그것, 없으면 공동 시세 풀(core/data/prices.py)."""
    out = {}
    if cache:
        for s in syms:
            p = os.path.join(cache, f'{s}.json')
            if os.path.exists(p):
                out[s] = [(d, float(v)) for d, v in json.load(open(p)) if v]
        return out
    sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
    import prices
    for i in range(0, len(syms), 40):
        ch = syms[i:i + 40]
        r = prices.get_daily(ch, since=since, app='brain-analog')
        for s in ch:
            out[s] = [(b['date'], float(b.get('adjclose') or b.get('close'))) for b in (r.get(s) or []) if (b.get('adjclose') or b.get('close'))]
    return out


def calendar(px):
    return sorted({d for d, _ in px.get(BENCH, [])})


def aligned(px, cal):
    """달력에 맞춰 앞값 채움(그날까지 값만) → {종목: [값 or None]}."""
    A = {}
    for s, rows in px.items():
        m = dict(rows)
        last, col = None, []
        for d in cal:
            if d in m:
                last = m[d]
            col.append(last)
        A[s] = col
    return A


def _lr(a, b):
    return math.log(a / b) if a and b and a > 0 and b > 0 else None


def raw_feats(A, n):
    R = {}
    for name, kind, ss, w in FEATS:
        col = [None] * n
        x = A.get(ss[0]); y = A.get(ss[1]) if len(ss) > 1 else None
        if x is None or (len(ss) > 1 and y is None):
            R[name] = col
            continue
        for i in range(n):
            if kind == 'ret' and i >= w:
                col[i] = _lr(x[i], x[i - w])
            elif kind == 'rel' and i >= w:
                a, b = _lr(x[i], x[i - w]), _lr(y[i], y[i - w])
                col[i] = a - b if a is not None and b is not None else None
            elif kind == 'loglvl':
                col[i] = math.log(x[i]) if x[i] else None
            elif kind == 'ratio':
                col[i] = x[i] / y[i] if x[i] and y[i] else None
            elif kind == 'diff' and i >= w:
                col[i] = x[i] - x[i - w] if x[i] is not None and x[i - w] is not None else None
        R[name] = col
    return R


def zfeats(R, n):
    """그날 포함 지난 ZWIN일로만 z(미래 값 안 씀)."""
    Z = []
    for i in range(n):
        row = []
        for name, *_ in FEATS:
            col = R[name]
            win = [v for v in col[max(0, i - ZWIN + 1):i + 1] if v is not None]
            v = col[i]
            if v is None or len(win) < ZWIN // 2:
                row.append(None)
                continue
            m = sum(win) / len(win)
            sd = math.sqrt(sum((u - m) ** 2 for u in win) / len(win)) or 1e-9
            row.append(max(-4.0, min(4.0, (v - m) / sd)))
        Z.append(row)
    return Z


def fwd_rel(A, s, i, h=HZ):
    """i일 종가 → i+h일 종가, SPY 대비 로그 초과수익. 결과 파일 몫(상태와 섞지 않음)."""
    x, b = A.get(s), A.get(BENCH)
    if x is None or i + h >= len(b):
        return None
    a, c = _lr(x[i + h], x[i]), _lr(b[i + h], b[i])
    return a - c if a is not None and c is not None else None


def rel_back(A, s, i, w=20):
    x, b = A.get(s), A.get(BENCH)
    if x is None or i < w:
        return None
    a, c = _lr(x[i], x[i - w]), _lr(b[i], b[i - w])
    return a - c if a is not None and c is not None else None


# ── 닮은 과거 ────────────────────────────────────────────────────────────
def _dist(a, b):
    acc, k = 0.0, 0
    for u, v in zip(a, b):
        if u is not None and v is not None:
            acc += (u - v) ** 2
            k += 1
    return math.sqrt(acc / k) if k >= 9 else None


def _age_w(d0, d1, H=H_DAYS):
    days = (dt.date.fromisoformat(d1) - dt.date.fromisoformat(d0)).days
    return 0.5 ** (days / H)


def recall(cal, Z, t, H=H_DAYS):
    """t(인덱스) 기준 닮은 날. 결과가 확정된 날(i + HZ ≤ t)만, 시작은 START 뒤, 최근 EXCL 제외."""
    cands = []
    for i in range(len(cal)):
        if cal[i] < START or i + HZ > t or i > t - EXCL:
            continue
        d = _dist(Z[t], Z[i])
        if d is not None:
            cands.append((d, i))
    cands.sort()
    pick = []
    for d, i in cands:
        if all(abs(i - j) >= GAP for _, j, _ in pick):
            w = _age_w(cal[i], cal[t], H) / (1 + d)
            pick.append((d, i, w))
        if len(pick) >= K:
            break
    return pick


def base_rate(A, s, cal, t, H=H_DAYS):
    """평소 비율: START 뒤 결과가 확정된 모든 날을 같은 최근 가중으로 — SPY를 이긴 무게 비율."""
    num = den = 0.0
    for i in range(len(cal)):
        if cal[i] < START or i + HZ > t:
            continue
        r = fwd_rel(A, s, i)
        if r is None:
            continue
        w = _age_w(cal[i], cal[t], H)
        den += w
        num += w * (r > 0)
    return num / den if den else None


def cond_p(A, s, picks):
    num = den = 0.0
    rs = []
    for d, i, w in picks:
        r = fwd_rel(A, s, i)
        if r is None:
            continue
        den += w
        num += w * (r > 0)
        rs.append(r)
    if den == 0 or len(rs) < K // 2:
        return None, None
    rs.sort()
    return num / den, rs[len(rs) // 2]


def _est():
    est = {}
    for f in ('yf_est.json', 'yf_est_sp500.json'):
        try:
            d = json.load(open(os.path.join(HUB, 'core', 'data', f), encoding='utf-8'))
        except Exception:
            continue
        rows = d.get('rows') or d.get('tickers') or {}
        if isinstance(rows, list):
            rows = {r.get('t') or r.get('ticker'): r for r in rows if isinstance(r, dict)}
        for t, r in rows.items():
            dv = (r or {}).get('derived') or r or {}
            est[t] = {'rev30': dv.get('rev30'), 'trend30_pct': dv.get('trend30_pct')}
    return est


def _ready(e):
    if not e:
        return None
    r, tr = e.get('rev30'), e.get('trend30_pct')
    if r is None and tr is None:
        return None
    return bool((r is not None and r > 0) or (tr is not None and tr > 0))


def board(A, cal, Z, t, stocks, est=None, H=H_DAYS, use_ready=True):
    picks = recall(cal, Z, t, H)
    sec = []
    for s in SECTORS:
        p, med = cond_p(A, s, picks)
        b = base_rate(A, s, cal, t, H)
        if p is None or b is None:
            continue
        sec.append({'etf': s, 'ko': SECTOR_KO.get(s, s), 'p': round(p, 3), 'base': round(b, 3), 'edge': round(p - b, 3),
                    'med40': round(med, 4)})
    sec.sort(key=lambda r: -r['edge'])
    cand, mom = [], []
    for tk, nm, sc in stocks:
        if tk not in A:
            continue
        p, med = cond_p(A, tk, picks)
        b = base_rate(A, tk, cal, t, H) if p is not None else None
        r20 = rel_back(A, tk, t)
        if r20 is not None:
            mom.append((r20, tk, nm, sc))
        if p is None or b is None or r20 is None:
            continue
        if p - b < EDGE or p < PMIN or r20 > 0:
            continue
        rd = _ready((est or {}).get(tk)) if use_ready else None
        if use_ready and rd is False:
            continue
        cand.append({'t': tk, 'n': nm, 's': sc, 'p': round(p, 3), 'base': round(b, 3), 'edge': round(p - b, 3),
                     'med40': round(med, 4), 'rel20': round(r20, 4), 'ready': rd})
    cand.sort(key=lambda r: (-(r['ready'] is True), -r['edge']))
    mom.sort(reverse=True)
    return {
        'date': cal[t],
        'analogs': [{'date': cal[i], 'dist': round(d, 3), 'w': round(w, 4),
                     'spy40': (round(_lr(A[BENCH][i + HZ], A[BENCH][i]), 4) if i + HZ < len(cal) else None),
                     'best': _best(A, i)} for d, i, w in picks],
        'sectors': sec,
        'spots': cand[:NSPOT],
        'momentum': [{'t': tk, 'n': nm, 's': sc, 'rel20': round(r, 4)} for r, tk, nm, sc in mom[:NSPOT]],
        'state': {name: (round(Z[t][j], 2) if Z[t][j] is not None else None) for j, (name, *_) in enumerate(FEATS)},
    }


def _best(A, i):
    rs = [(fwd_rel(A, s, i), s) for s in SECTORS]
    rs = sorted([x for x in rs if x[0] is not None], reverse=True)
    return [SECTOR_KO.get(s, s) for _, s in rs[:3]]


# ── 명령 ────────────────────────────────────────────────────────────────
def build(cache=None):
    stocks = stock_list()
    syms = sorted({s for _, _, ss, _ in FEATS for s in ss} | set(SECTORS) | {t for t, _, _ in stocks} | {BENCH})
    px = load_px(syms, cache)
    cal = calendar(px)
    A = aligned(px, cal)
    Z = zfeats(raw_feats(A, len(cal)), len(cal))
    return stocks, A, cal, Z


def cmd_today(a):
    stocks, A, cal, Z = build(a.cache)
    t = len(cal) - 1
    if a.date:
        t = max(i for i, d in enumerate(cal) if d <= a.date)
    b = board(A, cal, Z, t, stocks, _est())
    b['made'] = dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M KST')
    b['ver'] = 'analog-2026-12-20.1'
    b['note'] = '그림자·참고 재료(편집장). 닮은 날 = 그날까지 자료로 잰 세상 상태가 가까운 2023년 뒤 날. p = 그 뒤 40거래일 SPY를 이긴 무게 비율, base = 평소 비율.'
    os.makedirs(OUT, exist_ok=True)
    for p in (os.path.join(OUT, 'today.json'), os.path.join(OUT, f'{cal[t]}.json')):
        json.dump(b, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    _ledger(b, cal, t)
    print(json.dumps({'date': b['date'], 'analogs': [x['date'] for x in b['analogs']], 'spots': [x['t'] for x in b['spots']],
                      'top_sectors': [x['ko'] for x in b['sectors'][:3]]}, ensure_ascii=False))


def _ledger(b, cal, t):
    p = os.path.join(OUT, 'ledger.jsonl')
    seen = set()
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            try:
                seen.add(json.loads(ln)['date'])
            except Exception:
                pass
    if b['date'] in seen:
        return
    row = {'date': b['date'], 'hz': HZ, 'ver': b['ver'],
           'sectors': [{k: r[k] for k in ('etf', 'p', 'base')} for r in b['sectors']],
           'spots': [r['t'] for r in b['spots']], 'momentum': [r['t'] for r in b['momentum']],
           'analogs': [x['date'] for x in b['analogs']]}
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def _brier(rows):
    return sum((p - y) ** 2 for p, y in rows) / len(rows) if rows else None


def evaluate(A, cal, Z, stocks, idx, H=H_DAYS, use_ready=False):
    """idx(시험 날 인덱스들)마다 그날 판을 만들고, 결과가 있으면 채점."""
    bs_p, bs_b, spot_r, mom_r, ndays = [], [], [], [], 0
    for t in idx:
        b = board(A, cal, Z, t, stocks, None, H, use_ready)
        if not b['analogs']:
            continue
        ndays += 1
        for r in b['sectors']:
            y = fwd_rel(A, r['etf'], t)
            if y is None:
                continue
            bs_p.append((r['p'], 1.0 * (y > 0)))
            bs_b.append((r['base'], 1.0 * (y > 0)))
        sr = [fwd_rel(A, x['t'], t) for x in b['spots']]
        mr = [fwd_rel(A, x['t'], t) for x in b['momentum']]
        sr = [x for x in sr if x is not None]
        mr = [x for x in mr if x is not None]
        if sr:
            spot_r.append(sum(sr) / len(sr))
        if mr:
            mom_r.append(sum(mr) / len(mr))
    bp, bb = _brier(bs_p), _brier(bs_b)
    avg = lambda v: sum(v) / len(v) if v else None
    return {'days': ndays, 'sector_preds': len(bs_p), 'brier_analog': bp, 'brier_base': bb,
            'bss': (1 - bp / bb) if bp is not None and bb else None,
            'spots_days': len(spot_r), 'spots_rel40_mean': avg(spot_r),
            'spots_hit': avg([1.0 * (x > 0) for x in spot_r]),
            'mom_days': len(mom_r), 'mom_rel40_mean': avg(mom_r),
            'mom_hit': avg([1.0 * (x > 0) for x in mom_r])}


def cmd_backtest(a):
    stocks, A, cal, Z = build(a.cache)
    hold = [i for i, d in enumerate(cal) if d >= HOLD_FROM and i + HZ < len(cal)]
    build_ = [i for i, d in enumerate(cal) if '2024-01-01' <= d < HOLD_FROM and i + HZ < len(cal)]
    step = 5   # 5거래일마다(겹침 줄이기 — 사전 등록)
    res = {'ver': 'analog-2026-12-20.1', 'prereg': 'core/thesis/ANALOG.md', 'step': step,
           'hold': evaluate(A, cal, Z, stocks, hold[::step]),
           'build_2024_25': evaluate(A, cal, Z, stocks, build_[::step]),
           'sens_H182': evaluate(A, cal, Z, stocks, hold[::step], H=182),
           'sens_H548': evaluate(A, cal, Z, stocks, hold[::step], H=548),
           'hold_range': [cal[hold[0]], cal[hold[-1]]] if hold else None,
           'made': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M KST')}
    h = res['hold']
    res['pass'] = bool(h['bss'] is not None and h['bss'] > 0 and h['spots_rel40_mean'] is not None
                       and h['mom_rel40_mean'] is not None and h['spots_rel40_mean'] > h['mom_rel40_mean'])
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, 'backtest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


def cmd_score(a):
    p = os.path.join(OUT, 'ledger.jsonl')
    if not os.path.exists(p):
        print('장부 없음'); return
    rows = [json.loads(x) for x in open(p, encoding='utf-8') if x.strip()]
    stocks, A, cal, Z = build(a.cache)
    pos = {d: i for i, d in enumerate(cal)}
    bp, bb, sp, mo, n = [], [], [], [], 0
    for r in rows:
        t = pos.get(r['date'])
        if t is None or t + r['hz'] >= len(cal):
            continue
        n += 1
        for s in r['sectors']:
            y = fwd_rel(A, s['etf'], t)
            if y is not None:
                bp.append((s['p'], 1.0 * (y > 0))); bb.append((s['base'], 1.0 * (y > 0)))
        for k, acc in (('spots', sp), ('momentum', mo)):
            v = [fwd_rel(A, x, t) for x in r[k]]
            v = [x for x in v if x is not None]
            if v:
                acc.append(sum(v) / len(v))
    avg = lambda v: sum(v) / len(v) if v else None
    out = {'scored_days': n, 'open_days': len(rows) - n, 'brier_analog': _brier(bp), 'brier_base': _brier(bb),
           'spots_rel40_mean': avg(sp), 'mom_rel40_mean': avg(mo),
           'note': '12건 전엔 참고. 판정은 ANALOG.md 4절(1/17 뒤 첫 판정은 2027-02-17쯤 — 40거래일)'}
    json.dump(out, open(os.path.join(OUT, 'score.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False))


def cmd_selftest(a):
    cal = [(dt.date(2023, 1, 2) + dt.timedelta(days=i)).isoformat() for i in range(700)]
    import random
    random.seed(1)
    A = {}
    for s in {s for _, _, ss, _ in FEATS for s in ss} | set(SECTORS) | {BENCH, 'AAA'}:
        v, col = 100.0, []
        for _ in cal:
            v *= math.exp(random.gauss(0, 0.01)); col.append(v)
        A[s] = col
    Z = zfeats(raw_feats(A, len(cal)), len(cal))
    t = len(cal) - 1
    picks = recall(cal, Z, t)
    assert picks and all(i + HZ <= t and i <= t - EXCL for _, i, _ in picks), '결과 확정 전 날을 씀'
    assert all(abs(i - j) >= GAP for _, i, _ in picks for _, j, _ in picks if i != j)
    # 미래 값 바꿔도 t의 상태는 그대로(룩어헤드 없음)
    z0 = Z[300][:]
    A2 = {k: v[:301] + [x * 2 for x in v[301:]] for k, v in A.items()}
    Z2 = zfeats(raw_feats(A2, len(cal)), len(cal))
    assert Z2[300] == z0, '미래 값이 그날 상태에 샘'
    b = board(A, cal, Z, t, [('AAA', 'a', '정보기술')])
    assert 'spots' in b and 'sectors' in b
    print('analog.py selftest 통과')


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd')
    for c in ('today', 'backtest', 'score', 'selftest'):
        q = sp.add_parser(c)
        q.add_argument('--cache')
        q.add_argument('--date')
    a = ap.parse_args()
    {'today': cmd_today, 'backtest': cmd_backtest, 'score': cmd_score, 'selftest': cmd_selftest}.get(a.cmd, lambda _: ap.print_help())(a)


if __name__ == '__main__':
    main()
