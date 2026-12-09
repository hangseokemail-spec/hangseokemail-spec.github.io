#!/usr/bin/env python3
"""뇌 로직 — 선행·선점 중요도 I (설계 원본 core/council/2026-12-09-brain/final.md 3-1, 결정 D-hq-2026-12-09-4).

    I = 100 · (0.30L + 0.25P + 0.15X + 0.10N + 0.10Q + 0.10R + B) · (1 − 0.4·K_eff)
    K_eff = K · (0.5 + 0.5·(1 − P_pc))        P_pc = mean(P_cons, P_price), 둘 다 없으면 0.5
    × 1.3              논리 카드 깨짐 쪽(hits.dir '-')
    max(I, 80)         잊지 않는 목록(core/thesis/memory/pinned.json) 항목 & (|z|≥2 또는 사건형) — K 면제
    빠진 항은 빼고 무게 재분배, imp.miss에 이름

토큰 0(코드만). 자료가 없는 항은 지어내지 않고 miss로 둔다(P_cons는 yf_est 이력 20일 전엔 결측).
순서에 쓰는 곳: brief_select `_rank` → core/thesis/imp_weights.py blend('brief', …) (apply_from 2026-12-11부터, 그 전엔 그림자).

    python3 core/brief/tools/importance.py compute --date YYYY-MM-DD [--kinds am,pm]   # → L/digest/day/<날짜>/imp.json {카드 id: imp}
    python3 core/brief/tools/importance.py preempt [--since 2026-12-01] [--until 오늘]     # 선점 채점·라벨 → L/digest/preempt.jsonl + core/brief/preempt_score.json(숫자만)
    python3 core/brief/tools/importance.py selftest
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
THESIS = os.path.join(HUB, 'core', 'thesis')
DATA = os.path.join(HUB, 'core', 'data')
EDITIONS = os.path.join(HUB, 'core', 'brief', 'editions')
KST = dt.timezone(dt.timedelta(hours=9))
VER = 'imp-2026-12-09.1'

W = {'L': 0.30, 'P': 0.25, 'X': 0.15, 'N': 0.10, 'Q': 0.10, 'R': 0.10}
AXIS_ETF = {'ai': ['QQQ'], 'semi': ['SMH'], 'cyber': ['CIBR', 'HACK']}
BENCH = 'SPY'
NEWS_KINDS = ('news', 'x', 'telegram', 'hankyung')


def _load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _clip01(v):
    return max(0.0, min(1.0, v))


def _ld(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except (TypeError, ValueError):
        return None


def _strs(v):
    """문자열 하나·목록 모두 → 문자열 목록(글자 단위 순회 막기)."""
    if isinstance(v, str):
        return [v] if v else []
    return [x for x in (v or []) if isinstance(x, str) and x]


def _dtm(s):
    """시각 있는 ISO 문자열 → aware datetime(시각대 없으면 KST로 봄). 날짜만이면 None."""
    s = str(s or '')
    if len(s) < 13:
        return None
    try:
        x = dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
    except ValueError:
        return None
    return x if x.tzinfo else x.replace(tzinfo=KST)


def eff_date(known_at, fallback=None):
    """사건 뒤 첫 미국 마감 거래일(일봉 날짜 기준) — 뉴욕 16:00 마감 전이면 그날, 뒤면 다음 날. 시각 없으면 그 날짜."""
    x = _dtm(known_at)
    if x is None:
        return _ld(known_at) or _ld(fallback)
    try:
        from zoneinfo import ZoneInfo
        ny = x.astimezone(ZoneInfo('America/New_York'))
    except Exception:
        ny = x.astimezone(dt.timezone(dt.timedelta(hours=-5)))
    return ny.date() + dt.timedelta(days=1) if ny.hour >= 16 else ny.date()


def _before(a, b):
    """a가 b보다 앞인가(둘 다 시각 있으면 시각, 아니면 날짜 문자열)."""
    da, db = _dtm(a), _dtm(b)
    if da and db:
        return da < db
    return str(a or '')[:10] < str(b or '')[:10]


def _after(a, b):
    """a가 b보다 확실히 뒤인가 — 둘 다 시각 있으면 시각, 아니면 날짜가 더 늦을 때만."""
    da, db = _dtm(a), _dtm(b)
    if da and db:
        return da > db
    return str(a or '')[:10] > str(b or '')[:10]


def card_key(c):
    return c.get('id') or c.get('event_id')


def text_of(c):
    return ' '.join(str(c.get(k) or '') for k in ('title', 'claim'))


# ── 맥락(자료 읽는 곳 — 시험에선 바꿔 끼움) ──
class Ctx:
    """closes(sym) → [(date, close)] · news(syms, since, until) → [event] · eps(sym) → [(date, v)] · history(date, days) → [card]."""

    def __init__(self, date, closes=None, news=None, eps=None, history=None, hot_thr=None, series=None):
        self.date = date
        self._closes, self._news, self._eps, self._hist, self._series = closes, news, eps, history, series
        self.prior = _load(os.path.join(THESIS, 'lead_prior.json'), {}) or {}
        self.src = _load(os.path.join(THESIS, 'lead_src.json'), {}) or {}
        self.lines = _load(os.path.join(THESIS, 'lines.json'), {}) or {}
        self.pinned = (_load(os.path.join(THESIS, 'memory', 'pinned.json'), {}) or {}).get('items') or []
        self.hot_thr = hot_thr if hot_thr is not None else recent_hot_thr(date)
        self._cache = {}

    def closes(self, sym):
        if sym not in self._cache:
            try:
                self._cache[sym] = self._closes(sym) if self._closes else []
            except Exception:
                self._cache[sym] = []
        return self._cache[sym]

    def _memo(self, k, fn, dflt):
        if k not in self._cache:
            try:
                self._cache[k] = fn()
            except Exception:
                self._cache[k] = dflt
        return self._cache[k]

    def news(self, syms, since, until):
        if not self._news:
            return None
        return self._memo(('news', tuple(sorted(syms)), since, until), lambda: self._news(syms, since, until), None)

    def series(self, sid):
        return self._memo(('series', sid), lambda: sorted(self._series(sid)) if self._series else [], [])

    def eps(self, sym):
        return self._memo(('eps', sym), lambda: sorted(self._eps(sym)) if self._eps else [], [])

    def history(self, days=14):
        k = ('hist', days)
        if k not in self._cache:
            try:
                self._cache[k] = self._hist(self.date, days) if self._hist else []
            except Exception:
                self._cache[k] = []
        return self._cache[k]


def recent_hot_thr(date, n=5):
    """최근 5판 핫이슈의 thr — K(이미 알려짐) 0.7."""
    out, seen = set(), 0
    try:
        names = sorted(f for f in os.listdir(EDITIONS) if re.match(r'\d{4}-\d{2}-\d{2}\.json$', f) and f[:10] < str(date))
    except OSError:
        return out
    for f in reversed(names):
        d = _load(os.path.join(EDITIONS, f), {}) or {}
        for h in (d.get('front') or {}).get('hot') or []:
            t = h.get('thr')
            out.update([t] if isinstance(t, str) else [x for x in (t or []) if isinstance(x, str)])
        seen += 1
        if seen >= n:
            break
    out.discard('')
    return out


def server_ctx(date):
    """서버(LEDGER_DIR 있음)에서 쓰는 진짜 맥락 — 공동 시세 풀·사건 장부·yf_est 이력·지난 카드."""
    sys.path.insert(0, DATA)

    def closes(sym):
        import prices
        r = prices.get_daily([sym], allow_fetch=False)
        return [(x['date'], float(x['close'])) for x in (r.get(sym) or []) if x.get('close') is not None]

    def news(syms, since, until):
        import ledger
        return ledger.get_events(kinds=list(NEWS_KINDS), syms=syms, since=since, until=until)

    def series(sid):
        import ledger
        r = ledger.get_series([sid])
        rows = r.get(sid) if isinstance(r, dict) else None
        out = []
        for x in rows or []:
            if isinstance(x, dict):
                d, v = x.get('date'), x.get('value', x.get('v'))
            else:
                d, v = x[0], x[1]
            if d and isinstance(v, (int, float)):
                out.append((str(d)[:10], float(v)))
        return out

    def eps(sym):
        return series(f'yf_est:{sym}:eps1y')

    def history(day, days):
        import digest
        d0 = (_ld(day) - dt.timedelta(days=days)).isoformat()
        return digest.get_cards(since=d0, until=day)

    return Ctx(date, closes=closes, news=news, eps=eps, history=history, series=series)


# ── 항목별 ──
def _sign(c):
    st = c.get('stance')
    return 1 if st == 'bull' else -1 if st == 'bear' else 0


def _lead_sym(c):
    try:
        sys.path.insert(0, HERE)
        import rules
        s = rules.lead_of(c)
    except Exception:
        s = None
    syms = [x for x in c.get('syms') or [] if isinstance(x, str) and not x.startswith('^') and '=' not in x]
    return s or (syms[0] if syms else None)


def _bench(c):
    for a in _strs(c.get('axis')):
        if a in AXIS_ETF:
            return AXIS_ETF[a]
    return [BENCH]


def L_type(c, prior):
    t = text_of(c).lower()
    for r in prior.get('rules') or []:
        if r.get('types') and c.get('type') not in r['types']:
            continue
        if r.get('cls') and c.get('cls') not in r['cls']:
            continue
        if r.get('need_nums') and not c.get('nums'):
            continue
        kw = r.get('kw')
        if kw and not any(k.lower() in t for k in kw):
            continue
        return float(r['v']), r.get('name')
    return float(prior.get('default', 0.4)), '기본'


def L_link(c, lines):
    """고리 앞쪽 계열 1.0 / judge `lead` 칸만 0.6 / 뒤쪽만 0.3. 카드 cue·hits에 계열·고리 id가 있을 때만."""
    ser, ids = set(), set()   # 계열 단서와 고리 id 단서를 따로(검토 12/9: 섞으면 뒤쪽 적중도 앞쪽으로 셈)
    for k in ('cue', 'series'):
        for x in _strs(c.get(k)):
            (ids if x.startswith('L-') else ser).add(x)
    for h in c.get('hits') or []:
        if isinstance(h, dict):
            ser.update(str(h.get(k)) for k in ('series', 'ind') if h.get(k))
            ids.update(str(h.get(k)) for k in ('line',) if h.get(k))
    lns = lines.get('lines') or []
    if any(ln.get('from') in ser for ln in lns):
        return 1.0
    if any(ln.get('to') in ser for ln in lns):
        return 0.3
    if (isinstance(c.get('lead'), dict) and c['lead'].get('from')) or any(ln.get('id') in ids for ln in lns):
        return 0.6
    return None


def L_src(c, src):
    a0, b0 = (src.get('prior') or [1, 1])[:2]
    keys = [c.get('src_key')] + [x.get('src_key') for x in c.get('src') or [] if isinstance(x, dict)]
    for k in keys:
        if k and k in (src.get('src') or {}):
            a, b = src['src'][k][:2]
            return a / (a + b)
    return a0 / (a0 + b0)


def roots_of(c):
    rs = set()
    for x in c.get('src') or []:
        if isinstance(x, dict):
            k = x.get('src_key') or x.get('name') or x.get('url')
            if k:
                rs.add(str(k))
    if c.get('src_key'):
        rs.add(c['src_key'])
    return max(1, len(rs)) if not c.get('root') else max(1, len(set(c['root'])) if isinstance(c['root'], list) else 1)


def _ret_series(rows):
    return [(rows[i][0], rows[i][1] / rows[i - 1][1] - 1) for i in range(1, len(rows)) if rows[i - 1][1]]


def _excess(ctx, c):
    sym = _lead_sym(c)
    if not sym or sym == BENCH:
        return None
    a = dict(_ret_series(ctx.closes(sym)))
    if not a:
        return None
    bench = _bench(c)
    if sym in bench or sym in sum(AXIS_ETF.values(), []):   # 주인공이 축 ETF 자체면 시장(SPY) 대비
        bench = [BENCH]
    for b in bench:
        br = dict(_ret_series(ctx.closes(b)))
        if br:
            return sorted((d, a[d] - br[d]) for d in a if d in br)
    return None


def P_price(ctx, c, known):
    """known_at 전 20거래일 초과수익: 카드 방향(없으면 크기)으로 0.5σ 이내 1, 2σ 초과 0, 사이 선형."""
    er = _excess(ctx, c)
    if not er or not known:
        return None
    before = [v for d, v in er if d < known.isoformat()]
    if len(before) < 80:
        return None
    win, base = before[-20:], before[-80:-20]
    sd = statistics.pstdev(base)
    if not sd:
        return None
    z = sum(win) / (sd * math.sqrt(20))
    s = _sign(c)
    m = z * s if s else abs(z)
    return _clip01(1 - (m - 0.5) / 1.5) if m > 0.5 else 1.0


def X_term(ctx, c, known):
    """좋은 소식인데 첫 거래일 AR_z≤−1, 나쁜 소식인데 ≥+1 → 1, 아니면 0. 첫 거래일이 아직 없으면 결측."""
    s = _sign(c)
    er = _excess(ctx, c)
    if not s or not er or not known:
        return None
    after = [(d, v) for d, v in er if d >= known.isoformat()]
    before = [v for d, v in er if d < known.isoformat()][-60:]
    if not after or len(before) < 20:
        return None
    sd = statistics.pstdev(before)
    if not sd:
        return None
    z = after[0][1] / sd
    return 1.0 if (s > 0 and z <= -1) or (s < 0 and z >= 1) else 0.0


def P_crowd(ctx, c, day):
    syms = _strs(c.get('syms'))
    if not syms:
        return None
    d = _ld(day)
    ev = ctx.news(syms, (d - dt.timedelta(days=33)).isoformat(), d.isoformat())
    if ev is None:
        return None
    cut = c.get('known_at') or c.get('made_at')
    cnt = {}
    for e in ev:
        if cut and _after(e.get('known_at') or e.get('day'), cut):
            continue   # 카드보다 뒤에 나온 기사는 세지 않음(그때 시점)
        k = str(e.get('known_at') or e.get('day') or '')[:10]
        if k:
            cnt[k] = cnt.get(k, 0) + 1
    c72 = sum(v for k, v in cnt.items() if k > (d - dt.timedelta(days=3)).isoformat())
    days30 = [cnt.get((d - dt.timedelta(days=i)).isoformat(), 0) for i in range(3, 33)]
    m30 = max(statistics.median(days30), 1 / 3)
    return _clip01(1 - min(1.0, c72 / (3 * m30)))


def P_cons(ctx, c, known):
    """+1y EPS 30일 변화가 카드 방향으로 1% 이내 1, 3% 초과 0. 이력 20일 전엔 결측."""
    sym, s = _lead_sym(c), _sign(c)
    if not sym or not known:
        return None
    rows = sorted((d, v) for d, v in ctx.eps(sym) if d <= known.isoformat())   # 값이 바뀐 날만 적힌 계단 계열
    if not rows or (known - _ld(rows[0][0])).days < 20:
        return None
    lo = (known - dt.timedelta(days=30)).isoformat()
    olds = [v for d, v in rows if d <= lo]
    old = olds[-1] if olds else rows[0][1]
    base = sorted(ctx.series(f'yf_est:{sym}:base1y'))
    if base:   # 회계연도 교체가 30일 안에 있으면 비교 불가
        b0 = [v for d, v in base if d <= lo]
        b1 = [v for d, v in base if d <= known.isoformat()]
        if b0 and b1 and b0[-1] != b1[-1]:
            return None
    if not old or abs(old) < 0.05 or (old < 0) != (rows[-1][1] < 0):
        return None   # 적자 전환·극소 분모는 결측
    ch = (rows[-1][1] - old) / abs(old) * 100
    m = ch * s if s else abs(ch)
    return 1.0 if m <= 1 else 0.0 if m >= 3 else _clip01(1 - (m - 1) / 2)


def _grams(t):
    t = re.sub(r'\s+', '', t or '')
    return {t[i:i + 3] for i in range(len(t) - 2)}


def N_term(ctx, c):
    g = _grams(c.get('claim'))
    me = card_key(c)
    keys = set(_strs(c.get('syms'))) | set(_strs(c.get('thr')))
    cut = c.get('known_at') or c.get('made_at')
    jmax = 0.0
    for h in ctx.history(14):
        if card_key(h) == me or not g:
            continue
        hk = h.get('known_at') or h.get('made_at')
        if cut and hk and not _before(hk, cut) and (_dtm(hk) and _dtm(cut) or str(hk)[:10] > str(cut)[:10]):
            continue   # 이 카드 뒤에 나온 카드는 비교하지 않음(그때 시점)
        if keys and not (keys & (set(_strs(h.get('syms'))) | set(_strs(h.get('thr'))))):
            continue
        hg = _grams(h.get('claim'))
        if hg:
            jmax = max(jmax, len(g & hg) / len(g | hg))
    z = c.get('z')
    zt = min(1.0, abs(z) / 3) if isinstance(z, (int, float)) else 0.0
    return max(1 - jmax, zt)


def Q_term(c, roots):
    if c.get('taint'):
        return 0.0
    w = c.get('w') if isinstance(c.get('w'), (int, float)) else None
    a = 0.5 * min(1.0, w / 2) if w is not None else None
    b = 0.5 * min(1.0, (roots - 1) / 3)
    return (a if a is not None else 0.25) + b


def R_term(c, lines):
    hits = [h for h in c.get('hits') or [] if isinstance(h, dict)]
    if hits:
        return 1.0
    line_thr = set()
    for fid, fr in (lines.get('frames') or {}).items():
        line_thr.update(x for x in (fr.get('thr') or []) if isinstance(x, str))
    thr = set(_strs(c.get('thr')))
    if c.get('cue') or (thr & line_thr):
        return 0.7
    if _strs(c.get('axis')):
        return 0.4
    if c.get('window') or any(str(t).startswith('win-') for t in thr):
        return 0.2
    return 0.0


def B_term(c, N, R, Q, roots):
    if c.get('taint') or not (c.get('src') or c.get('src_key')):
        return 0.0          # 원천 불명은 B=0
    if not (N >= 0.5 and R is not None and R >= 0.4 and Q >= 0.5 and 1 <= roots <= 2):
        return 0.0
    b = 0.0
    if c.get('type') in ('report', 'event') and c.get('nums'):
        b += 0.035          # 1차 자료
    if any(isinstance(n, dict) and n.get('u') and n.get('date') for n in c.get('nums') or []):
        b += 0.035          # 단위·기간 있는 숫자
    if c.get('type') == 'fringe' or str(c.get('grade') or '') in ('C', 'D'):
        b += 0.03           # 주류 밖
    return min(b, 0.10)


def K_term(ctx, c, roots):
    k = min(1.0, math.log2(1 + roots) / 4)
    v = c.get('views_pct')
    if isinstance(v, (int, float)):
        k = max(k, _clip01(v / 100.0))   # 0~100 백분위로 고정
    thr = set(_strs(c.get('thr')))
    if thr & ctx.hot_thr:
        k = max(k, 0.7)
    return k


def pinned_of(ctx, c):
    t = text_of(c).lower()
    for p in ctx.pinned:
        if any(k.lower() in t for k in p.get('cards') or []):
            return p.get('id')
    return None


def compute_one(ctx, c, day=None):
    day = day or ctx.date
    kt = c.get('known_at') or c.get('made_at')
    known = eff_date(kt, day)
    miss, parts = [], {}
    lt, lt_name = L_type(c, ctx.prior)
    ll = L_link(c, ctx.lines)
    ls = L_src(c, ctx.src)
    lw = [(0.4, lt), (0.3, ll), (0.3, ls)]
    if ll is None:
        miss.append('L_link')
    lw = [(w, v) for w, v in lw if v is not None]
    parts['L'] = sum(w * v for w, v in lw) / sum(w for w, _ in lw)
    pc, pr, pcons = P_crowd(ctx, c, day), P_price(ctx, c, known), P_cons(ctx, c, known)
    for n, v in (('P_crowd', pc), ('P_price', pr), ('P_cons', pcons)):
        if v is None:
            miss.append(n)
    ps = [v for v in (pc, pr, pcons) if v is not None]
    parts['P'] = sum(ps) / len(ps) if ps else None
    parts['X'] = X_term(ctx, c, known)
    parts['N'] = N_term(ctx, c)
    roots = roots_of(c)
    parts['Q'] = Q_term(c, roots)
    parts['R'] = R_term(c, ctx.lines)
    for k in ('P', 'X'):
        if parts[k] is None and k not in miss:
            miss.append(k)
    have = {k: v for k, v in parts.items() if v is not None}
    wsum = sum(W[k] for k in have)
    base = sum(W[k] * v for k, v in have.items()) / wsum if wsum else 0.0
    B = B_term(c, parts['N'], parts['R'], parts['Q'], roots)
    K = K_term(ctx, c, roots)
    pp = [v for v in (pcons, pr) if v is not None]
    p_pc = sum(pp) / len(pp) if pp else 0.5
    k_eff = K * (0.5 + 0.5 * (1 - p_pc))
    pin = pinned_of(ctx, c)
    z = c.get('z')
    pinned = bool(pin and ((isinstance(z, (int, float)) and abs(z) >= 2) or (c.get('type') in ('event', 'report') and parts['N'] >= 0.5)))
    if pinned:
        k_eff = 0.0   # K 면제
    I = 100 * (base + B) * (1 - 0.4 * k_eff)
    flags = []
    if any(isinstance(h, dict) and h.get('dir') == '-' for h in c.get('hits') or []):
        I *= 1.3
        flags.append('깨짐쪽×1.3')
    if pinned:
        I = max(I, 80.0)
        flags.append(f'잊지않음:{pin}')
    I = max(0.0, min(100.0, I))
    r = lambda v: None if v is None else round(v, 3)
    return {'I': round(I, 1), 'L': r(parts['L']), 'L_type': lt_name, 'P': r(parts['P']), 'P_crowd': r(pc), 'P_price': r(pr),
            'P_cons': r(pcons), 'X': r(parts['X']), 'N': r(parts['N']), 'Q': r(parts['Q']), 'R': r(parts['R']), 'B': r(B),
            'K': r(K), 'K_eff': r(k_eff), 'roots': roots, 'miss': miss, 'flags': flags, 'ver': VER}


def compute(ctx, cards):
    out = {}
    for c in cards:
        if isinstance(c, dict) and card_key(c):
            try:
                out[card_key(c)] = compute_one(ctx, c)
            except Exception as e:   # 한 장이 틀려도 나머지는 — 그 카드는 옛 순서
                out[card_key(c)] = {'I': None, 'err': str(e)[:200], 'ver': VER}
    return out


def attach(cards, imp):
    """카드에 imp{} 붙이기(사본 아님 — 제자리). 없는 카드는 그대로."""
    for c in cards:
        if isinstance(c, dict):
            x = imp.get(card_key(c)) or imp.get(c.get('event_id'))
            if x and x.get('I') is not None:
                c['imp'] = x
    return cards


def ledger_root():
    return os.environ.get('LEDGER_DIR')


def day_path(date, root=None):
    return os.path.join(root or ledger_root() or '', 'digest', 'day', date, 'imp.json')


def save_json(p, doc):
    """임시 파일에 쓰고 바꿔 끼움(중간에 끊겨도 반쪽 파일 없음)."""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False)
    os.replace(tmp, p)


def merge_day(date, root, cards=None, **top):
    """imp.json에 cards를 덧붙이고 최상위 칸(shadow 등)은 그대로 둔다."""
    p = day_path(date, root)
    doc = _load(p, {}) or {}
    if cards:
        doc.setdefault('cards', {}).update(cards)
    doc.update(top)
    doc.update(date=date, ver=VER, at=dt.datetime.now(KST).isoformat(timespec='seconds'))
    save_json(p, doc)
    return doc


def load_day(date, root=None):
    return ((_load(day_path(date, root), {}) or {}).get('cards')) or {}


def cmd_compute(date, kinds=('am', 'pm'), root=None):
    root = root or ledger_root()
    if not root:
        print('LEDGER_DIR가 없음 — 서버에서 돌린다', file=sys.stderr)
        return 2
    cards = []
    for k in kinds:
        d = _load(os.path.join(root, 'digest', 'day', date, f'{k}.json'))
        cards += (d.get('cards') if isinstance(d, dict) else d) or []
    imp = compute(server_ctx(date), cards)
    p = day_path(date, root)
    merge_day(date, root, imp)
    n = sum(1 for v in imp.values() if v.get('I') is not None)
    print(json.dumps({'date': date, 'cards': len(imp), 'scored': n, 'out': p}, ensure_ascii=False))
    return 0


# ── 선점 채점(final.md 3-5) — preempt·label. 토큰 0, 전부 그때 시점 자료로(값은 장부 asof) ──
CROWD_X, CROWD_MIN, CROWD_ROOTS = 3, 5, 3
WINDOWS = {'y5': 5, 'Y4': 20, 'Y8': 40}          # 판정 창(앞보기 기본 2개월=8주 — final.md 10절, D-hq-2026-12-09-5)
MAX_WINDOWS = {'Y13': 65}                         # '최대' 칸 — 기록만, 판정엔 쓰지 않음(3개월 상한)
PREEMPT_LOG = 'preempt.jsonl'
SCORE_PUBLIC = os.path.join(HUB, 'core', 'brief', 'preempt_score.json')


def _tdays(ctx):
    return [d for d, _ in ctx.closes(BENCH)]


def _tidx(days, d):
    """d 이상인 첫 거래일 자리(없으면 None)."""
    for i, x in enumerate(days):
        if x >= d:
            return i
    return None


def t_crowd(ctx, c, start, until):
    syms = [x for x in c.get('syms') or [] if isinstance(x, str)]
    if not syms:
        return None, '결측'
    d0 = _ld(start)
    ev = ctx.news(syms, (d0 - dt.timedelta(days=30)).isoformat(), until)
    if ev is None:
        return None, '결측'
    by = {}
    for e in ev:
        k = str(e.get('known_at') or e.get('day') or '')[:10]
        if k:
            by.setdefault(k, []).append(e)
    d = d0
    while d.isoformat() <= until:
        base = [len(by.get((d - dt.timedelta(days=i)).isoformat(), [])) for i in range(1, 31)]
        m30 = statistics.median(base)
        today = by.get(d.isoformat(), [])
        roots = {str(e.get('src_key') or e.get('src') or e.get('ch') or e.get('id')) for e in today}
        if len(today) >= max(CROWD_MIN, CROWD_X * m30) and len(roots) >= CROWD_ROOTS:
            return d.isoformat(), None
        d += dt.timedelta(days=1)
    return None, '우측 검열'


def t_cons(ctx, c, start, until):
    sym, sg = _lead_sym(c), _sign(c)
    if not sym or not sg:
        return None, '결측'
    eps = [(d, v) for d, v in ctx.series(f'yf_est:{sym}:eps1y') if d <= until]
    rev = [(d, v) for d, v in ctx.series(f'yf_est:{sym}:rev30') if d <= until]
    base = [v for d, v in eps if d <= start]
    if not base or (eps and (_ld(eps[0][0]) - _ld(start)).days > -20 and len(base) < 2):
        return None, '결측'      # 이력 20일 전엔 결측(설계)
    b = base[-1]
    for d, v in eps:
        if d > start and b and sg * (v / b - 1) * 100 >= 2:
            return d, None
    for d, v in rev:
        if d > start and sg * v > 3:
            return d, None
    return None, '우측 검열'


def _er_after(ctx, c, start):
    er = _excess(ctx, c)
    if not er:
        return None, None
    before = [v for d, v in er if d < start][-60:]
    after = [(d, v) for d, v in er if d >= start]
    if len(before) < 20:
        return None, None
    return after, statistics.pstdev(before) or None


def t_px(ctx, c, start, until):
    sg = _sign(c)
    after, sd = _er_after(ctx, c, start)
    if not sg or after is None or not sd:
        return None, '결측'
    cum = 0.0
    for n, (d, v) in enumerate([x for x in after if x[0] <= until], 1):
        cum += v
        if sg * cum > 2 * sd * math.sqrt(n):
            return d, None
    return None, '우측 검열'


def label(ctx, c, t_sel, until):
    """사후 중요도(시장 쪽: |CAR|≥2σ√n 또는 컨센서스 ≥3%) — 창마다 y(판정 창 1주·4주·8주, 13주는 out['max'] 기록만). 실물 F는 고리·지표 상태 연결 전까지 결측. 창이 덜 차면 None(대기)."""
    after, sd = _er_after(ctx, c, t_sel)
    sym, sg = _lead_sym(c), _sign(c)
    eps = ctx.series(f'yf_est:{sym}:eps1y') if sym else []
    b = [v for d, v in eps if d <= t_sel]
    out, mx = {}, {}
    for k, n in list(WINDOWS.items()) + list(MAX_WINDOWS.items()):
        dst = mx if k in MAX_WINDOWS else out
        if after is None or not sd:
            dst[k] = None
            continue
        win = [x for x in after if x[0] <= until][:n]
        if len(win) < n:
            dst[k] = None
            continue
        car = sum(v for _, v in win)
        y = abs(car) >= 2 * sd * math.sqrt(n)
        if not y and b and b[-1]:
            end = win[-1][0]
            e2 = [v for d, v in eps if d <= end]
            y = bool(e2) and abs(e2[-1] / b[-1] - 1) * 100 >= 3
        dst[k] = 1 if y else 0
    out['max'] = mx      # 13주 — 기록만(판정 제외)
    out['F'] = None
    # 남은 몫 = CAR(t_sel→창 끝)/CAR(t_sel−20일→창 끝) — 카드 방향, 4주 창
    er = _excess(ctx, c)
    rem = None
    if er and sg:
        ds = [d for d, _ in er]
        i0 = _tidx(ds, t_sel)
        if i0 is not None and i0 >= 20 and i0 + WINDOWS['Y4'] <= len(ds) and ds[min(len(ds) - 1, i0 + WINDOWS['Y4'] - 1)] <= until:
            end = i0 + WINDOWS['Y4']
            a = sum(v for _, v in er[i0:end]) * sg
            tot = sum(v for _, v in er[i0 - 20:end]) * sg
            rem = round(a / tot, 3) if tot > 1e-9 else None
    out['remain'] = rem
    return out


def lead_days(ctx, t_sel, times):
    """리드 = min(t_crowd, t_cons, t_px) − t_sel (거래일). → (값, 상태)"""
    got = [t for t in times if t]
    if not got:
        return None, '우측 검열'
    days = _tdays(ctx)
    a, b = _tidx(days, t_sel), _tidx(days, min(got))
    if a is None or b is None:
        return None, '결측'
    if a == b:
        return 0, '순서 미확정'
    return b - a, None


def verdict(rec):
    y = rec.get('label', {}).get('Y4')
    if y is None:
        y = rec.get('label', {}).get('y5')
    ld, rem = rec.get('lead'), rec.get('label', {}).get('remain')
    if y is None:
        return '대기'
    if rec.get('selected'):
        if y == 1 and ld is not None and ld >= 5 and rem is not None and rem >= 0.5:
            return '선점 적중'
        if y == 1 and ld is not None and ld <= 0:
            return '늦음'
        if y == 0 and rec.get('quiet'):
            return '헛짚음'
        return '보통'
    if y == 1 and ld is not None and ld >= 5:
        return '잘못 고름'
    return '보통'


def selected_days(since, until):
    """판마다 핫이슈에 든 카드 id → 처음 든 날(t_sel)."""
    out = {}
    try:
        names = sorted(f for f in os.listdir(EDITIONS) if re.match(r'\d{4}-\d{2}-\d{2}\.json$', f))
    except OSError:
        return out
    for f in names:
        d = f[:10]
        if not (since <= d <= until):
            continue
        ed = _load(os.path.join(EDITIONS, f), {}) or {}
        for h in (ed.get('front') or {}).get('hot') or []:
            for cid in h.get('cards') or []:
                out.setdefault(cid, d)
    return out


def preempt(ctx, cards_by_day, imp_by_day, since, until):
    """cards_by_day {날짜: [카드]} · imp_by_day {날짜: {id: imp}} → 채점 줄 목록. 대상 = 판에 실린 카드 + 코드 I 상위 20."""
    sel = selected_days(since, until)
    recs, seen = [], set()
    for day in sorted(cards_by_day):
        imp = imp_by_day.get(day) or {}
        top20 = {k for k, _ in sorted(((k, v.get('I')) for k, v in imp.items() if v.get('I') is not None), key=lambda kv: -kv[1])[:20]}
        for c in cards_by_day[day]:
            k = card_key(c)
            if not k or k in seen:
                continue
            eid = c.get('event_id') or k
            in_sel = sel.get(eid) or sel.get(k)
            if not in_sel and k not in top20 and eid not in top20:
                continue
            seen.add(k)
            t_code = day if (k in top20 or eid in top20) else None
            t_sel = in_sel or t_code
            x = imp.get(k) or imp.get(eid) or {}
            tc, sc = t_crowd(ctx, c, t_sel, until)
            tn, sn = t_cons(ctx, c, t_sel, until)
            tp, sp = t_px(ctx, c, t_sel, until)
            ld, ls = lead_days(ctx, t_sel, [tc, tn, tp])
            rec = {'card': k, 'day': day, 't_sel': in_sel, 't_code': t_code, 't_crowd': tc, 't_cons': tn, 't_px': tp,
                   'state': {'crowd': sc, 'cons': sn, 'px': sp, 'lead': ls}, 'lead': ld, 'selected': bool(in_sel),
                   'I': x.get('I'), 'quiet': bool(x.get('L') is not None and x.get('P') is not None and x['L'] >= 0.6 and x['P'] >= 0.6),
                   'K': x.get('K'), 'label': label(ctx, c, t_sel, until), 'ver': VER}
            rec['verdict'] = verdict(rec)
            recs.append(rec)
    return recs


def score_summary(recs, until):
    """공개 허브 요약 — 숫자만(카드·종목 이름 없음)."""
    v = {}
    for r in recs:
        v[r['verdict']] = v.get(r['verdict'], 0) + 1
    sel = [r for r in recs if r['selected'] and r['verdict'] != '대기']
    lead = sorted(r['lead'] for r in recs if r['lead'] is not None and (r['label'].get('Y4') or r['label'].get('y5')))
    return {'asof': until, 'n': len(recs), 'selected': sum(1 for r in recs if r['selected']), 'verdict': v,
            'hit_rate_selected': round(sum(1 for r in sel if r['verdict'] == '선점 적중') / len(sel), 3) if sel else None,
            'median_lead_y1': lead[len(lead) // 2] if lead else None, 'ver': VER,
            '_설명': '뇌 로직 선점 채점 요약(importance.py preempt) — 화면 미사용. 줄별 기록은 비공개 L/digest/preempt.jsonl.'}


def cmd_preempt(since, until, root=None):
    root = root or ledger_root()
    if not root:
        print('LEDGER_DIR가 없음 — 서버에서 돌린다', file=sys.stderr)
        return 2
    cards_by_day, imp_by_day = {}, {}
    d = _ld(since)
    while d.isoformat() <= until:
        day = d.isoformat()
        cs = []
        for k in ('am', 'pm'):
            x = _load(os.path.join(root, 'digest', 'day', day, f'{k}.json'))
            cs += (x.get('cards') if isinstance(x, dict) else x) or []
        if cs:
            cards_by_day[day] = cs
            imp = load_day(day, root)
            if not imp:   # 소급: 그날 시점 맥락으로 계산해 둔다
                imp = compute(server_ctx(day), cs)
                merge_day(day, root, imp, backfill=True)
            imp_by_day[day] = imp
        d += dt.timedelta(days=1)
    recs = preempt(server_ctx(until), cards_by_day, imp_by_day, since, until)
    with open(os.path.join(root, 'digest', PREEMPT_LOG), 'w', encoding='utf-8') as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    sm = score_summary(recs, until)
    save_json(SCORE_PUBLIC, sm)
    print(json.dumps({k: sm[k] for k in ('asof', 'n', 'selected', 'verdict')}, ensure_ascii=False))
    return 0


# ── 시험 ──
def selftest():
    days = [(dt.date(2026, 6, 1) + dt.timedelta(days=i)) for i in range(200)]
    days = [d.isoformat() for d in days if d.weekday() < 5]
    import random
    rnd = random.Random(7)
    spy = [100.0]
    for _ in days[1:]:
        spy.append(spy[-1] * (1 + rnd.gauss(0, 0.01)))
    quiet = [v * 1.0 for v in spy]                      # 시장과 똑같이 — 초과수익 0
    hot = [v * (1 + 0.006 * max(0, i - (len(days) - 21))) for i, v in enumerate(spy)]   # 끝 20일 크게 앞섬
    series = {'SPY': list(zip(days, spy)), 'QQQ': list(zip(days, spy)), 'SMH': list(zip(days, spy)),
              'QUIET': list(zip(days, [q * (1 + rnd.gauss(0, 0.002)) for q in quiet])), 'HOT': list(zip(days, [x * (1 + rnd.gauss(0, 0.002)) for x in hot]))}
    day = days[-1]
    news = {'QUIET': [], 'HOT': [{'known_at': day} for _ in range(30)]}
    ctx = Ctx(day, closes=lambda s: series.get(s, []), news=lambda syms, a, b: sum((news.get(s, []) for s in syms), []),
              eps=lambda s: [], history=lambda d, n: [{'id': 'old', 'claim': '메모리 현물 가격이 4주 연속 내렸다', 'syms': ['HOT']}],
              hot_thr={'ai-capex'})
    q = {'id': 'q', 'type': 'report', 'cls': '산업', 'claim': '서버 고객사 재고가 2분기째 줄어 수주가 다시 늘기 시작했다', 'syms': ['QUIET'],
         'stance': 'bull', 'axis': ['semi'], 'src': [{'src_key': 'report:가'}], 'w': 1.6, 'nums': [{'v': 3, 'u': '%', 'date': day}],
         'known_at': day}
    h = {'id': 'h', 'type': 'event', 'cls': '기업', 'claim': '메모리 현물 가격이 4주 연속 내렸다 주가 급등', 'syms': ['HOT'], 'stance': 'bull',
         'axis': ['semi'], 'thr': ['ai-capex'], 'src': [{'src_key': f'news:{i}'} for i in range(6)], 'w': 1.0, 'known_at': day}
    a, b = compute_one(ctx, q), compute_one(ctx, h)
    assert a['I'] > b['I'], (a, b)                      # 조용한 선행 글 > 이미 퍼지고 오른 글
    assert a['P_crowd'] == 1.0 and b['P_crowd'] == 0.0, (a['P_crowd'], b['P_crowd'])
    assert a['P_price'] is not None and b['P_price'] is not None and a['P_price'] > b['P_price'], (a['P_price'], b['P_price'])
    assert a['L_type'] == '어닝콜 수주·재고·가이던스' and b['L_type'] == '시황·주가 해설'
    assert 'P_cons' in a['miss'] and 'L_link' in a['miss']
    assert b['K'] >= 0.7 and b['N'] < 0.5
    p = {'id': 'p', 'type': 'event', 'cls': '매크로', 'claim': '미 상무부 반도체 수출통제 확대', 'syms': [], 'src': [{'src_key': 'news:1'}], 'known_at': day}
    assert compute_one(ctx, p)['I'] >= 80                 # 잊지 않는 목록(수출통제) 사건형
    br = dict(q, id='br', hits=[{'id': 'x', 'dir': '-'}])
    assert compute_one(ctx, br)['I'] >= a['I']            # 깨짐 쪽 가산
    bad = compute(ctx, [{'id': 'bad', 'claim': None, 'syms': 5}])
    assert bad['bad'].get('I') is None or isinstance(bad['bad']['I'], float)
    cs = [dict(q), dict(h)]
    attach(cs, compute(ctx, cs))
    assert all('imp' in c for c in cs)
    # 검토 12/9 반영: 시각대(뉴욕 마감 전후)·계단 계열 P_cons·문자열 thr
    assert eff_date('2026-12-09T03:00+09:00') == dt.date(2026, 12, 8)     # 뉴욕 12/8 13시 — 장중
    assert eff_date('2026-12-09T07:30+09:00') == dt.date(2026, 12, 9)     # 뉴욕 12/8 17:30 — 마감 뒤 → 다음 날
    assert eff_date('2026-12-09') == dt.date(2026, 12, 9)
    k0 = dt.date(2026, 12, 9)
    step = Ctx('2026-12-09', eps=lambda s: [('2026-10-01', 10.0), ('2026-12-08', 12.5)], hot_thr=set())
    assert P_cons(step, {'syms': ['A'], 'stance': 'bull'}, k0) == 0.0          # 어제 +25% 상향 → 이미 반영
    flat = Ctx('2026-12-09', eps=lambda s: [('2026-10-01', 10.0)], hot_thr=set())
    assert P_cons(flat, {'syms': ['A'], 'stance': 'bull'}, k0) == 1.0          # 두 달 무변동 → 미반영
    assert _bench({'axis': 'semi'}) == ['SMH'] and R_term({'axis': 'ai'}, {}) == 0.4
    # 선점 채점: 조용히 고른 날 뒤에 값이 카드 방향으로 크게 움직이고, 보도가 나중에 몰림 → 리드>0
    sel_day = days[-30]
    up = [v * (1 + (0.02 * (i - (len(days) - 25)) if i >= len(days) - 25 else 0)) * (1 + rnd.gauss(0, 0.002)) for i, v in enumerate(spy)]
    series['UP'] = list(zip(days, up))
    burst = days[-15]
    news['UP'] = [{'known_at': burst, 'src_key': f'n{i}'} for i in range(8)]
    cu = {'id': 'u', 'event_id': 'u', 'type': 'report', 'cls': '산업', 'claim': '재고 감소로 수주 회복', 'syms': ['UP'], 'stance': 'bull',
          'axis': ['semi'], 'src': [{'src_key': 'report:가'}], 'known_at': sel_day}
    tc, _ = t_crowd(ctx, cu, sel_day, day)
    tp, _ = t_px(ctx, cu, sel_day, day)
    assert tc == burst and tp and tp > sel_day, (tc, tp)
    ld, st = lead_days(ctx, sel_day, [tc, tp])
    assert ld and ld >= 5, (ld, st)
    lb = label(ctx, cu, sel_day, day)
    assert lb['y5'] in (0, 1) and lb['Y4'] == 1 and lb['Y8'] is None and lb['max']['Y13'] is None and 'Y13' not in lb, lb
    rec = {'selected': True, 'lead': ld, 'label': dict(lb, remain=0.8), 'quiet': True}
    assert verdict(rec) == '선점 적중' and verdict(dict(rec, lead=0)) == '늦음' and verdict(dict(rec, selected=False)) == '잘못 고름'
    assert verdict({'selected': True, 'lead': None, 'label': {'Y4': 0}, 'quiet': True}) == '헛짚음'
    recs = preempt(ctx, {sel_day: [cu]}, {sel_day: {'u': {'I': 90, 'L': 0.8, 'P': 0.7}}}, sel_day, day)
    assert len(recs) == 1 and recs[0]['t_code'] == sel_day and not recs[0]['selected'], recs
    assert score_summary(recs, day)['n'] == 1
    print(f"importance selftest 통과 — 조용한 선행 I={a['I']} · 퍼진 글 I={b['I']} · 수출통제 {compute_one(ctx, p)['I']}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('compute'); c.add_argument('--date', required=True); c.add_argument('--kinds', default='am,pm')
    pr = sub.add_parser('preempt'); pr.add_argument('--since', default='2026-12-01'); pr.add_argument('--until')
    sub.add_parser('selftest')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        return selftest()
    if a.cmd == 'preempt':
        return cmd_preempt(a.since, a.until or dt.datetime.now(KST).strftime('%Y-%m-%d'))
    return cmd_compute(a.date, tuple(x for x in a.kinds.split(',') if x))


if __name__ == '__main__':
    sys.exit(main())
