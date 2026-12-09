#!/usr/bin/env python3
"""해석의 기억 — 흔적 버퍼·강화·감쇠·밤 재생·보관함 (D-hq-2026-12-09-3, 설계 원본 core/thesis/MEMORY.md)

뇌가 단기 기억을 장기 기억으로 옮기듯, '이것과 저것이 같이 움직였다'는 흔적을 모아 굳은 것만 고리(lines.json)로 올린다.
표준 라이브러리·코드만(토큰 0). 풀 읽기·판정·시험 함수는 lines.py 것을 그대로 쓴다.

두는 곳(공개 — 값은 없음, 계열 이름·강도·날짜·출처 종류만. 보유 여부는 어디에도 쓰지 않음):
  core/thesis/memory/short.jsonl        흔적 버퍼(단기, 30개 상한) — 한 줄 = 한 쌍
  core/thesis/memory/long.json          고리의 장기 강도(사람이 쓴 고리 + 기억에서 온 고리)
  core/thesis/memory/archive.jsonl      보관함(잊은 흔적·고리 — 지우지 않음, 다시 보이면 문턱 절반)
  core/thesis/memory/pending_why.json   밤 재생을 통과해 기전·맞수 한 줄을 기다리는 고리(브리프 의장이 채움)
  core/thesis/memory/log.jsonl          모든 사건(생김·강화·잊음·시험·굳음·고쳐 씀) — 거꾸로 보기용
  core/thesis/memory/retest.jsonl       재공고화로 생긴 '시차·조건 재시험' 일감 줄
  core/thesis/memory/journal/<날짜>.json 주간 기억 일지(석코노미 Verdict '이번 주 기억 일지' 세 칸)

    python3 core/thesis/memory.py add --a <계열> --b <계열> --from seoks|card|scout|comove|surprise [--lag 4주] [--sign +] [--note ..] [--z 2.3] [--axis]
    python3 core/thesis/memory.py scan [--today D]       # 흔적 공급원 ①~③ 훑기(같이 움직임·카드·탐사 후보) → add
    python3 core/thesis/memory.py decay [--today D]
    python3 core/thesis/memory.py replay [--today D]     # 밤 재생 + 재공고화 + 보관(서버 memory-replay 23:30이 scan→decay→replay)
    python3 core/thesis/memory.py nightly [--today D]    # scan + decay + replay 한 번에
    python3 core/thesis/memory.py journal [--today D]    # 주간 일지(서버 memory-journal 토 09:00)
    python3 core/thesis/memory.py show                   # 버퍼·장기·보관함 수와 흔적 상위 7개
    python3 core/thesis/memory.py selftest
"""
import argparse
import datetime as dt
import glob
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import lines as L  # noqa: E402

KST = L.KST
MEM = os.path.join(HERE, 'memory')
P = {k: os.path.join(MEM, v) for k, v in {
    'short': 'short.jsonl', 'long': 'long.json', 'archive': 'archive.jsonl', 'pending': 'pending_why.json',
    'log': 'log.jsonl', 'retest': 'retest.jsonl', 'journal': 'journal'}.items()}
SCOUT_GLOB = os.path.join(HUB, 'core', 'factors', 'scout', '2*.json')

# ── 값(MEMORY.md 그대로) ──
TAU_SHORT = 10.0        # 단기 τ(일)
TAU_LONG = 182.0        # 장기 τ = 26주
DAY_NEW_MAX = 7         # 하루 새 흔적 상한
BUF_MAX = 30            # 버퍼 상한
FORGET_BELOW = 0.2      # 단기 강도가 이 아래면 잊음(보관함으로)
REPLAY_S, REPLAY_DAYS, REPLAY_SRC = 3.0, 3, 2   # 밤 재생 문턱
SCHEMA_CUT = 0.75       # 살아 있는 판과 같은 쪽이면 강도 문턱 ×0.75 (Tse 2007)
LONG_START_HAND = 5.0   # 사람이 쓴 고리(LINES.md)의 첫 장기 강도
LONG_HIT = 1.0          # 맞으면 +
PENDING_DAYS = 3        # 기전 한 줄을 이 날수 안에 못 채우면 올리지 않음(보관함)
SRC_KIND = {'comove': '같이 움직임', 'surprise': '놀람 뒤 따라감', 'card': '카드', 'scout': '탐사 후보', 'seoks': '석스님 말씀'}
AXIS_REP = {'semi': ['px:SMH', 'px:MU', 'px:TSM'], 'ai': ['px:NVDA', 'px:QQQ'], 'kr': ['kospi'], 'cyber': ['px:CIBR']}
# 같이 움직임 감지 시험(사전등록 core/factors/scout/20261209-기억-사전등록.md — 결과를 본 뒤 바꾸지 않음)
RHO_WIN, RHO_YEAR, RHO_TOP = 20, 252, 0.95
Z_SURPRISE, Z_FOLLOW, FOLLOW_DAYS = 2.0, 1.5, 3
TEST_LAGS = [5, 20, 60]   # 영업일(관측) — 1주·4주·3개월, 방향 둘 × 시차 셋 = 조합 6
TEST_CHG = 20             # 후보 변환 = 20관측 변화


def now_kst():
    return dt.datetime.now(KST)


def today_s():
    return now_kst().strftime('%Y-%m-%d')


def _jl(p):
    out = []
    try:
        for line in open(p, encoding='utf-8'):
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def _wjl(p, rows):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def _ajl(p, row):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def _wj(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(obj, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def log(ev, **kw):
    _ajl(P['log'], dict({'at': now_kst().strftime('%Y-%m-%d %H:%M'), 'ev': ev}, **kw))


def key_of(a, b, directed):
    return f'{a}>{b}' if directed else '~'.join(sorted([a, b]))


def _days(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


# ── 편도체 가중: 첫 강도 ──
def _axis_series():
    """세 축(axes.json)·판 축에 닿는 계열 이름."""
    out = set()
    try:
        ax = json.load(open(os.path.join(HERE, 'axes.json'), encoding='utf-8'))
        for k in ('ai', 'semi', 'cyber'):
            for t in (ax.get(k) or {}).get('watch') or []:
                out.add(f'px:{t}')
    except (OSError, ValueError):
        pass
    for k in ('ai', 'semi', 'cyber'):
        out.update(AXIS_REP.get(k, []))
    doc = L.load_json(L.LINES, {})
    for ln in doc.get('lines') or []:
        fr = (doc.get('frames') or {}).get(ln.get('frame')) or {}
        if set(fr.get('axis') or []) & {'ai', 'semi', 'cyber'}:
            out.update([ln.get('from'), ln.get('to')])
    return out


def _hold_syms():
    """보유 닿음 — 서버 비공개 파일(SEOKS_HOLD_SYMS, 한 줄에 하나)을 메모리에서만 읽는다. 저장·기록하지 않는다."""
    p = os.environ.get('SEOKS_HOLD_SYMS')
    if not p:
        return set()
    try:
        return {f'px:{x.strip()}' for x in open(p, encoding='utf-8') if x.strip()}
    except OSError:
        return set()


def first_weight(a, b, src, z=None, axis=None):
    w = 1.0
    if src == 'seoks':
        return 3.0                                   # 석스님 말씀 = 가중 최대
    ax = _axis_series()
    if axis or a in ax or b in ax:
        w += 0.5
    if {a, b} & _hold_syms():
        w += 0.5                                     # 까닭은 남기지 않음(공개 저장소)
    if z is not None and abs(z) >= Z_SURPRISE:
        w += 0.5
    return w


# ── add: 흔적 넣기·강화 ──
def load_short():
    return _jl(P['short'])


def _archived():
    return {r['key']: r for r in _jl(P['archive']) if r.get('key')}


def add(a, b, src, day=None, directed=None, lag=None, sign=None, note=None, z=None, axis=None, buf=None, write=True):
    """같은 쌍이면 강화(다른 날·다른 출처만), 새 쌍이면 흔적 한 줄. → (상태, 흔적)"""
    day = day or today_s()
    if src not in SRC_KIND:
        raise ValueError(f'출처는 {list(SRC_KIND)} 중 하나')
    if not a or not b or a == b:
        raise ValueError('a·b는 서로 다른 계열')
    directed = directed if directed is not None else src in ('surprise', 'card', 'scout', 'seoks')
    buf = load_short() if buf is None else buf
    k = key_of(a, b, directed)
    alt = key_of(a, b, not directed)
    tr = next((t for t in buf if t['key'] in (k, alt)), None)
    w = first_weight(a, b, src, z, axis)
    if tr:
        seen = {(d, s) for d, s in tr.get('hits') or []}
        if (day, src) in seen:
            return '같은 날 같은 출처', tr
        tr['s'] = round(tr['s'] + w, 3)
        tr['hits'].append([day, src])
        tr['last'] = day
        if directed and not tr.get('directed'):   # 방향을 아는 출처가 오면 방향을 단다
            tr.update(key=k, a=a, b=b, directed=True)
        for f, v in (('lag', lag), ('sign', sign)):
            if v and not tr.get(f):
                tr[f] = v
        state = '강화'
    else:
        if sum(1 for t in buf if t.get('born') == day) >= DAY_NEW_MAX:
            weakest = min((t for t in buf if t.get('born') == day), key=lambda t: t['s'])
            if weakest['s'] >= w:
                return '오늘 상한(7)', None
            buf.remove(weakest)
            _forget(weakest, day, '하루 상한에 밀림', write)
        arc = _archived().get(k) or _archived().get(alt)
        tr = {'key': k, 'a': a, 'b': b, 'directed': directed, 's': w, 'born': day, 'last': day, 'hits': [[day, src]],
              'lag': lag, 'sign': sign, 'note': (note or '')[:120] or None, 'relearn': bool(arc) or None, 'tau': TAU_SHORT}
        tr = {x: v for x, v in tr.items() if v is not None}
        buf.append(tr)
        state = '다시 배움' if arc else '새 흔적'
        while len(buf) > BUF_MAX:
            weakest = min(buf, key=lambda t: t['s'])
            buf.remove(weakest)
            _forget(weakest, day, '버퍼 상한(30)', write)
    if write:
        _wjl(P['short'], buf)
        log(state, day=day, key=tr['key'], src=src, s=tr['s'])
    return state, tr


def _forget(tr, day, why, write=True):
    if write:
        _ajl(P['archive'], {'key': tr['key'], 'a': tr['a'], 'b': tr['b'], 'kind': '흔적', 'gone': day, 'why': why,
                            's_peak': tr.get('s'), 'born': tr.get('born'), 'n': len(tr.get('hits') or [])})
        log('잊음', day=day, key=tr['key'], why=why)


# ── decay: 망각 곡선 ──
def decay(today=None, write=True):
    today = today or today_s()
    buf = load_short()
    keep, gone = [], []
    for t in buf:
        last = t.get('decayed') or t.get('last') or t['born']
        dd = max(0, _days(last, today))
        if dd:
            t['s'] = round(t['s'] * math.exp(-dd / float(t.get('tau') or TAU_SHORT)), 4)
            t['decayed'] = today
        (keep if t['s'] >= FORGET_BELOW else gone).append(t)
    for t in gone:
        _forget(t, today, '다시 안 보여 흐려짐', write)
    lg = load_long()
    for lid, e in lg['lines'].items():
        last = e.get('decayed') or e.get('since') or today
        dd = max(0, _days(last, today))
        if dd:
            e['s'] = round(e['s'] * math.exp(-dd / TAU_LONG), 4)
            e['decayed'] = today
    if write:
        _wjl(P['short'], keep)
        save_long(lg)
    return keep, gone


# ── 장기 강도 ──
def load_long():
    d = L.load_json(P['long'], {})
    d.setdefault('lines', {})
    return d


def save_long(d):
    d['_설명'] = '고리의 장기 강도(값 없음). 맞으면 +, 틀리면 예측 오차만큼 −, τ=26주 감쇠, 0 아래면 보관함 — core/thesis/memory.py'
    d['updated'] = now_kst().strftime('%Y-%m-%d %H:%M')
    _wj(P['long'], d)


# ── 같이 움직임·놀람 감지 (공급원 ①) ──
def _daily(name, today):
    rows = L.rows_of(name, today)
    if len(rows) < 30:
        return []
    span = _days(rows[0][0], rows[-1][0]) / max(1, len(rows) - 1)
    return rows if span <= 4 else []          # 일 자료만(평균 간격 4일 이하)


def _chg_series(rows, name):
    diff = L.is_diff(name)
    out = []
    for i in range(1, len(rows)):
        p, c = rows[i - 1][1], rows[i][1]
        if diff:
            out.append((rows[i][0], c - p))
        elif p:
            out.append((rows[i][0], c / p - 1))
    return out


def _z(xs, v):
    if len(xs) < 20:
        return None
    m = sum(xs) / len(xs)
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))
    return (v - m) / sd if sd else None


def groups():
    """판마다 계열 묶음 = 그 판 고리의 from·to + 판 축 대표. 같은 묶음 안에서만 짝짓는다(우연 상관 막기)."""
    doc = L.load_json(L.LINES, {})
    out = {}
    for fid, fr in (doc.get('frames') or {}).items():
        s = set()
        for ln in doc.get('lines') or []:
            if ln.get('frame') == fid and ln.get('origin') != 'memory':
                s.update(x for x in (ln.get('from'), ln.get('to')) if x and re.match(L.NAME + '$', x))
        for ax in fr.get('axis') or []:
            s.update(AXIS_REP.get(ax, []))
        if fid == 'F-kr-flow':
            s.update(AXIS_REP['kr'])
        out[fid] = sorted(s)
    return out


def scan_comove(today):
    """→ [(a, b, src, kw)] 오늘 생긴 같이 움직임·놀람 흔적."""
    found = []
    for fid, names in groups().items():
        ch = {}
        for n in names:
            r = _daily(n, today)
            if r:
                ch[n] = _chg_series(r, n)
        ns = sorted(ch)
        for i, a in enumerate(ns):
            for b in ns[i + 1:]:
                da, db = dict(ch[a]), dict(ch[b])
                common = sorted(set(da) & set(db))[-(RHO_YEAR + RHO_WIN):]
                if len(common) < RHO_WIN * 4:
                    continue
                if common[-1] < (dt.date.fromisoformat(today) - dt.timedelta(days=5)).isoformat():
                    continue
                rhos = []
                for e in range(RHO_WIN, len(common) + 1):
                    w = common[e - RHO_WIN:e]
                    r = L.spearman([da[d] for d in w], [db[d] for d in w])
                    if r is not None:
                        rhos.append(r)
                if len(rhos) < 40:
                    continue
                cut = sorted(abs(r) for r in rhos[:-1])[int(RHO_TOP * (len(rhos) - 1)) - 1]
                if abs(rhos[-1]) > cut:
                    found.append((a, b, 'comove', {'axis': True, 'note': f'{fid} 20일 순위상관 1년 상위 5%',
                                                    'sign': '+' if rhos[-1] > 0 else '-'}))
        # 놀람 |z|≥2 뒤 3관측 안 따라 움직임
        for a in ns:
            xs = ch[a]
            if len(xs) < 60:
                continue
            for k in range(max(1, len(xs) - 3), len(xs)):   # 최근 3일 안 놀람만
                d0, v0 = xs[k]
                z0 = _z([v for _, v in xs[max(0, k - 252):k]], v0)
                if z0 is None or abs(z0) < Z_SURPRISE:
                    continue
                for b in ns:
                    if b == a:
                        continue
                    yb = ch[b]
                    idx = [j for j, (d, _) in enumerate(yb) if d > d0][:FOLLOW_DAYS]
                    for j in idx:
                        zb = _z([v for _, v in yb[max(0, j - 252):j]], yb[j][1])
                        if zb is not None and abs(zb) >= Z_FOLLOW:
                            found.append((a, b, 'surprise', {'z': z0, 'axis': True, 'sign': '+' if (z0 > 0) == (zb > 0) else '-',
                                                             'note': f'{fid} {d0} 놀람 뒤 따라감'}))
                            break
    return found


# ── 카드 hits (공급원 ②): 서로 다른 출처 두 곳이 같은 '앞 → 뒤' ──
def scan_cards(today, days=7):
    """카드 `lead: {from, to, sign?, lag?}`(또는 hits의 {from, to}) — 독립 출처(src_key) 2곳 이상인 쌍만."""
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
        import digest
        lo = (dt.date.fromisoformat(today) - dt.timedelta(days=days)).isoformat()
        cards = digest.get_cards(since=lo, until=today + 'T23:59:59+09:00')
    except Exception:
        return []
    pairs = {}
    for c in cards:
        leads = [c['lead']] if isinstance(c.get('lead'), dict) else []
        leads += [h for h in c.get('hits') or [] if isinstance(h, dict) and h.get('from') and h.get('to')]
        for ld in leads:
            a, b = ld.get('from'), ld.get('to')
            if a and b and a != b:
                e = pairs.setdefault((a, b), {'src': set(), 'sign': ld.get('sign'), 'lag': ld.get('lag')})
                e['src'].add(c.get('src_key') or c.get('kind') or c.get('id'))
    return [(a, b, 'card', {'sign': e['sign'], 'lag': e['lag'], 'note': f'카드 독립 출처 {len(e["src"])}곳'})
            for (a, b), e in pairs.items() if len(e['src']) >= 2]


# ── 탐사 후보 leads (공급원 ③) ──
TICK = re.compile(r'\b([A-Z]{2,5})\b')


def scan_scout(today, days=7):
    lo = (dt.date.fromisoformat(today) - dt.timedelta(days=days)).isoformat()
    out = []
    for p in sorted(glob.glob(SCOUT_GLOB)):
        d = L.load_json(p, {})
        day = str(d.get('day') or os.path.basename(p)[:8])
        day = f'{day[:4]}-{day[4:6]}-{day[6:8]}' if re.match(r'^\d{8}$', day) else day[:10]
        if not (lo <= day <= today):
            continue
        for c in d.get('candidates') or []:
            a = c.get('series') or c.get('pool_id')
            if not a or not c.get('leads') or c.get('status', '').startswith('못 받음'):
                continue
            for t in TICK.findall(c['leads'])[:2]:
                if t not in ('AI', 'GPU', 'OEM', 'HBM', 'DRAM', 'ETF', 'KR', 'US'):
                    out.append((a, f'px:{t}', 'scout', {'lag': c.get('lead_guess'), 'note': (c.get('name') or '')[:60],
                                                       'axis': c.get('axis') in ('ai', 'semi', 'cyber')}))
    return out


def scan(today=None, write=True):
    today = today or today_s()
    buf = load_short()
    res = []
    for a, b, src, kw in scan_comove(today) + scan_cards(today) + scan_scout(today):
        try:
            st, _ = add(a, b, src, day=today, buf=buf, write=False, **{k: v for k, v in kw.items() if k in ('lag', 'sign', 'note', 'z', 'axis')})
        except ValueError as e:
            st = f'건너뜀: {e}'
        res.append((st, key_of(a, b, src != 'comove'), src))
    if write:
        _wjl(P['short'], buf)
        for st, k, src in res:
            if not st.startswith(('같은 날', '건너뜀', '오늘 상한')):
                log(st, day=today, key=k, src=src)
    return res


# ── 밤 재생: 빠른 트랙 시험(core/factors/README.md 5절) ──
def _frame_of(a, b):
    """두 계열이 같이 들어 있는 살아 있는 판(스키마) — 없으면 None."""
    for fid, names in groups().items():
        if a in names and b in names:
            return fid
    return None


def fast_test(a, b, today):
    """후보 20관측 변화 ↔ 대상 앞날 변화, 방향 둘 × 시차 셋(조합 6). → (판정, 까닭, 방향(a,b), 시차, 부호, 조합)"""
    ra, rb = L.rows_of(a, today), L.rows_of(b, today)
    if not ra or not rb or _days(ra[0][0], ra[-1][0]) < L.MIN_HIST_DAYS or _days(rb[0][0], rb[-1][0]) < L.MIN_HIST_DAYS:
        return '자료 없음', '과거 값 1년 미만(풀)', None, None, None, []
    start = (dt.date.fromisoformat(today) - dt.timedelta(days=730)).isoformat()
    best = None
    allc = []
    for x, y, rx, ry in ((a, b, ra, rb), (b, a, rb, ra)):
        rx = [r for r in rx if r[0] >= start]
        ry = [r for r in ry if r[0] >= start]
        dx = L.is_diff(x)
        dy = L.is_diff(y)
        combos = []
        for lag in TEST_LAGS:
            xs, ys = [], []
            for i in range(TEST_CHG, len(rx)):
                d, v = rx[i]
                b0 = rx[i - TEST_CHG][1]
                xv = v - b0 if dx else (v / b0 - 1 if b0 else None)
                y0 = L._last_le(ry, d)
                yi = next((k for k, r in enumerate(ry) if r[0] > d), None)
                if xv is None or y0 is None or yi is None or yi + lag - 1 >= len(ry):
                    continue
                y1 = ry[yi + lag - 1][1]
                yv = y1 - y0[1] if dy else (y1 / y0[1] - 1 if y0[1] else None)
                if yv is None:
                    continue
                xs.append(xv)
                ys.append(yv)
            step = max(1, lag // 2)        # 겹침 줄이기 — 시차 절반 간격 표본
            xs, ys = xs[::step], ys[::step]
            rho = L.spearman(xs, ys)
            sg = L.block_sigma(xs, ys, max(1, lag // step)) if rho is not None else None
            h = len(xs) // 2
            r1, r2 = (L.spearman(xs[:h], ys[:h]), L.spearman(xs[h:], ys[h:])) if h >= 3 else (None, None)
            combos.append({'dir': f'{x}>{y}', 'lag_obs': lag, 'n': len(xs), 'rho': None if rho is None else round(rho, 3),
                           'sigma': None if sg is None else round(sg, 3), 'half1': None if r1 is None else round(r1, 3),
                           'half2': None if r2 is None else round(r2, 3)})
        allc += combos
        ok = [c for c in combos if c['rho'] is not None and c['n'] >= 8]
        for sgn in (1, -1):
            same = [c for c in ok if c['rho'] * sgn > 0]
            strong = [c for c in same if abs(c['rho']) >= 0.2 and c['sigma'] and abs(c['rho']) > c['sigma']]
            halves = [c for c in strong if c['half1'] and c['half2'] and c['half1'] * sgn > 0 and c['half2'] * sgn > 0]
            if len(same) >= 2 and halves:
                top = max(halves, key=lambda c: abs(c['rho']))
                cand = ('통과', f'{x}→{y}: 같은 부호 {len(same)}/{len(ok)}, 강한 시차 {len(strong)}, 절반 일치 {len(halves)}',
                        (x, y), top['lag_obs'], '+' if sgn > 0 else '-', abs(top['rho']))
                if best is None or cand[5] > best[5]:
                    best = cand
    if best:
        return best[0], best[1], best[2], best[3], best[4], allc
    if not any(c['rho'] is not None and c['n'] >= 8 for c in allc):
        return '표본 부족', '쓸 수 있는 조합 없음(n<8)', None, None, None, allc
    return '탈락', '사전등록 통과 셋 중 하나 이상 못 넘음', None, None, None, allc


def _lag_text(obs):
    return {5: '1주', 20: '4주', 60: '3개월'}.get(obs, f'{obs}영업일')


def _need(tr):
    s, days, src = REPLAY_S, REPLAY_DAYS, REPLAY_SRC
    if tr.get('relearn'):                    # 절약 효과 — 문턱 절반
        s, days, src = s / 2, math.ceil(days / 2), 1
    if _frame_of(tr['a'], tr['b']):          # 스키마와 맞음 — 강도 문턱 낮게
        s *= SCHEMA_CUT
    return s, days, src


def ready(tr):
    s, days, src = _need(tr)
    hits = tr.get('hits') or []
    return (tr['s'] >= s and len({d for d, _ in hits}) >= days and len({x for _, x in hits}) >= src
            and not tr.get('tested_on'))


def _new_line_id(doc):
    n = [int(m.group(1)) for ln in doc.get('lines') or [] for m in [re.match(r'^L-m-(\d+)$', ln.get('id', ''))] if m]
    return f'L-m-{(max(n) if n else 0) + 1}'


def _q80_chg4w(name, today):
    rows = L.rows_of(name, today)[-300:]
    vals = []
    for i, (d, v) in enumerate(rows):
        b = L._last_le(rows, (dt.date.fromisoformat(d) - dt.timedelta(days=28)).isoformat())
        if b and b[0] != d:
            vals.append(abs(v - b[1]) if L.is_diff(name) else (abs(v / b[1] - 1) * 100 if b[1] else 0))
    if len(vals) < 20:
        return None
    vals.sort()
    return round(vals[int(0.8 * (len(vals) - 1))], 2)


def replay(today=None, write=True):
    """밤 재생 + 기전 기다림 정리 + 재공고화 + 장기 보관. → 요약 dict"""
    today = today or today_s()
    buf = load_short()
    doc = L.load_json(L.LINES, {})
    pend = L.load_json(P['pending'], {}).get('pending') or []
    lg = load_long()
    out = {'tested': [], 'passed': [], 'failed': [], 'promoted': [], 'dropped_pending': [], 'reconsolidated': [], 'archived': []}
    existing = {(ln.get('from'), ln.get('to')) for ln in doc.get('lines') or []}
    # 1) 문턱 넘은 흔적 시험
    for tr in buf:
        if not ready(tr):
            continue
        if (tr['a'], tr['b']) in existing or (tr['b'], tr['a']) in existing:
            tr['tested_on'] = today
            tr['test'] = '이미 고리'
            continue
        v, why, dirn, lag, sign, combos = fast_test(tr['a'], tr['b'], today)
        if tr.get('directed') and dirn and dirn != (tr['a'], tr['b']) and v == '통과':
            why += ' (흔적과 반대 방향이 앞섬)'
        tr['tested_on'] = today
        tr['test'] = v
        out['tested'].append(tr['key'])
        log('시험', day=today, key=tr['key'], verdict=v, why=why)
        if v == '통과':
            lid = _new_line_id(doc)
            x, y = dirn
            q = _q80_chg4w(x, today)
            ln = {'id': lid, 'frame': _frame_of(x, y), 'from': x, 'to': y, 'sign': sign, 'lag': _lag_text(lag),
                  'why': '', 'rival': '', 'trigger': f'chg4w({x}) > {q}' if q is not None else '',
                  'origin': 'memory', 'state': '그림자', 'born': today,
                  'memory': {'trace': tr['key'], 's': tr['s'], 'days': len({d for d, _ in tr['hits']}),
                             'sources': sorted({x for _, x in tr['hits']}), 'test': why}}
            doc.setdefault('lines', []).append(ln)
            existing.add((x, y))
            pend.append({'id': lid, 'from': x, 'to': y, 'sign': sign, 'lag': ln['lag'], 'born': today, 'test': why,
                         'ask': '기전 한 줄(why)·맞수 한 줄(rival)을 lines.json 이 고리에 — 못 쓰면 비워 둠(올리지 않음)'})
            lg['lines'][lid] = {'s': tr['s'], 'since': today, 'origin': 'memory'}
            out['passed'].append(lid)
            tr['_moved'] = True                  # 장기로 옮김 — 버퍼에서 뺌
        elif v == '탈락':
            tr['tau'] = TAU_SHORT / 2            # 감쇠 두 배
            out['failed'].append(tr['key'])
    # 2) 기전 기다림: 채워졌으면 그림자 → 고리, 날수 넘기면 보관
    keep = []
    for p in pend:
        ln = next((x for x in doc.get('lines') or [] if x['id'] == p['id']), None)
        if ln is None:
            continue
        if (ln.get('why') or '').strip() and (ln.get('rival') or '').strip():
            ln.pop('state', None)
            ln['promoted'] = today
            out['promoted'].append(p['id'])
            log('굳음', day=today, line=p['id'])
        elif _days(p['born'], today) > PENDING_DAYS:
            doc['lines'] = [x for x in doc['lines'] if x['id'] != p['id']]
            lg['lines'].pop(p['id'], None)
            if write:
                _ajl(P['archive'], {'key': key_of(p['from'], p['to'], True), 'a': p['from'], 'b': p['to'], 'kind': '고리 후보',
                                    'gone': today, 'why': f'기전 한 줄을 {PENDING_DAYS}일 안에 못 씀', 'line': p['id']})
            out['dropped_pending'].append(p['id'])
        else:
            keep.append(p)
    pend = keep
    # 3) 재공고화·장기 강도: lines_status 채점(recent) 새 줄만
    stt = L.load_json(L.STATUS, {}).get('lines') or {}
    for ln in doc.get('lines') or []:
        lid = ln['id']
        if ln.get('state') == '그림자':
            continue
        e = lg['lines'].setdefault(lid, {'s': LONG_START_HAND, 'since': today, 'origin': ln.get('origin', 'hand')})
        st = stt.get(lid) or {}
        wk = st.get('scored_week')
        if not wk or e.get('seen_week') == wk:
            continue
        e['seen_week'] = wk
        ok = (st.get('recent') or [None])[-1]
        if ok == 1:
            e['s'] = round(e['s'] + LONG_HIT, 3)
            e.pop('rewrite', None)
        elif ok == 0:
            err = _pred_err(ln, st, today)
            e['s'] = round(e['s'] - err, 3)
            e['rewrite'] = today
            out['reconsolidated'].append(lid)
            if ln.get('origin') == 'memory':
                ln['state'] = '고쳐 쓰기'
            if write:
                _ajl(P['retest'], {'at': today, 'line': lid, 'what': f'켜진 뒤 {ln.get("lag")} 지나 반대로 감 — 시차(앞뒤 한 칸)·켜짐 조건을 사전등록하고 다시 시험',
                                   'err': err, 'by': 'memory.py'})
            log('고쳐 씀', day=today, line=lid, err=err)
    # 4) 장기 강도 0 아래 → 보관(기억에서 온 고리만 빼고, 사람이 쓴 고리는 전략실에 후보로)
    for lid, e in list(lg['lines'].items()):
        if e['s'] >= 0:
            continue
        ln = next((x for x in doc.get('lines') or [] if x['id'] == lid), None)
        if ln is not None and ln.get('origin') == 'memory':
            doc['lines'] = [x for x in doc['lines'] if x['id'] != lid]
            lg['lines'].pop(lid)
            if write:
                _ajl(P['archive'], {'key': key_of(ln['from'], ln['to'], True), 'a': ln['from'], 'b': ln['to'], 'kind': '고리',
                                    'gone': today, 'why': '장기 강도 0 아래', 'line': lid})
            out['archived'].append(lid)
        elif not e.get('archive_ask'):
            e['archive_ask'] = today        # 사람이 쓴 고리 — 전략실이 판단(일지에 '접을 후보')
            out['archived'].append(lid + '(후보)')
    buf = [t for t in buf if not t.get('_moved')]
    if write:
        _wjl(P['short'], buf)
        _wj(P['pending'], {'_설명': '밤 재생을 통과해 기전·맞수 한 줄을 기다리는 고리 — 브리프 의장이 lines.json의 그 고리 why·rival을 채움(RUN-judge). '
                                     f'{PENDING_DAYS}일 안에 못 채우면 올리지 않음(보관함)', 'updated': today, 'pending': pend})
        save_long(lg)
        if out['passed'] or out['promoted'] or out['dropped_pending'] or out['archived'] or any(x.get('origin') == 'memory' for x in doc.get('lines') or []):
            doc['updated'] = now_kst().strftime('%Y-%m-%d %H:%M')
            _wj(L.LINES, doc)
    return out


def _pred_err(ln, st, today):
    """예측 오차 = 1 + 대상이 반대로 간 크기(가격류 10%당 +1, 최대 +1). 크게 틀릴수록 크게 깎음."""
    try:
        lag = L.lag_days(ln.get('lag'))
        start = (dt.date.fromisoformat(today) - dt.timedelta(days=lag)).isoformat()
        spec = L.TARGET.get(ln['id']) or ('chg', ln.get('to'))
        mv = L.target_move(spec, start, today)
        if mv is None:
            return 1.0
        return round(1.0 + min(1.0, abs(mv) * (0.1 if L.is_diff(spec[-1]) else 10)), 3)
    except Exception:
        return 1.0


# ── 주간 일지 ──
def journal(today=None, write=True):
    today = today or today_s()
    lo = (dt.date.fromisoformat(today) - dt.timedelta(days=7)).isoformat()
    ev = [e for e in _jl(P['log']) if lo < (e.get('day') or e.get('at', ''))[:10] <= today]
    doc = L.load_json(L.LINES, {})
    names = {ln['id']: ln for ln in doc.get('lines') or []}
    arc = [a for a in _jl(P['archive']) if lo < a.get('gone', '') <= today and a.get('kind') in ('고리', '고리 후보')]

    def pair(lid=None, a=None, b=None):
        ln = names.get(lid) or {}
        return {'from': ln.get('from', a), 'to': ln.get('to', b), 'lag': ln.get('lag'), 'why': ln.get('why') or None}
    new = [dict(pair(e['line']), line=e['line']) for e in ev if e['ev'] == '굳음']
    forgot = [dict(pair(a=a['a'], b=a['b']), line=a.get('line'), because=a.get('why')) for a in arc]
    rewrote = [dict(pair(e['line']), line=e['line']) for e in ev if e['ev'] == '고쳐 씀']
    sh = load_short()
    out = {'asof': today, 'since': lo,
           'about': "석코노미 Verdict '이번 주 기억 일지' 세 칸 — 화면엔 '새로 생긴 연결·더는 맞지 않아 접은 연결·고쳐 본 연결'(설계 이름 금지). 값 없음.",
           'new': new, 'forgot': forgot, 'rewrote': rewrote,
           'watching': [{'a': t['a'], 'b': t['b'], 'days': len({d for d, _ in t['hits']})} for t in top(sh, 7)],
           'counts': counts()}
    if write:
        _wj(os.path.join(P['journal'], f'{today}.json'), out)
    return out


def top(buf, n=7):
    return sorted(buf, key=lambda t: -t['s'])[:n]


def counts():
    doc = L.load_json(L.LINES, {})
    return {'buffer': len(load_short()), 'long': len(load_long()['lines']),
            'lines_memory': sum(1 for ln in doc.get('lines') or [] if ln.get('origin') == 'memory'),
            'pending_why': len(L.load_json(P['pending'], {}).get('pending') or []),
            'archive': len(_jl(P['archive']))}


def init_long(today=None):
    """사람이 쓴 고리(LINES.md) 장기 강도 시작값 — 없을 때만."""
    today = today or today_s()
    lg = load_long()
    for ln in L.load_json(L.LINES, {}).get('lines') or []:
        if ln['id'] not in lg['lines'] and ln.get('state') != '그림자':
            lg['lines'][ln['id']] = {'s': LONG_START_HAND, 'since': today, 'origin': ln.get('origin', 'hand')}
    save_long(lg)
    return lg


def nightly(today=None):
    today = today or today_s()
    init_long(today)
    sc = scan(today)
    decay(today)
    rp = replay(today)
    return {'scan': len([s for s in sc if not s[0].startswith(('같은 날', '건너뜀', '오늘 상한'))]), 'replay': rp, 'counts': counts()}


# ── 시험 ──
def selftest():
    import tempfile
    global P
    old = dict(P)
    oldL = (L.LINES, L.STATUS, L._FIX)
    tmp = tempfile.mkdtemp()
    P = {k: os.path.join(tmp, os.path.basename(v)) for k, v in old.items()}
    L.LINES = os.path.join(tmp, 'lines.json')
    L.STATUS = os.path.join(tmp, 'lines_status.json')
    json.dump({'frames': {'F-x': {'name': 'x', 'axis': ['semi'], 'scenarios': {'기본': 'a'}}},
               'lines': [{'id': 'L-x-1', 'frame': 'F-x', 'from': 'px:AA', 'to': 'px:SMH', 'lag': '4주', 'sign': '+',
                          'why': 'w', 'trigger': 'chg4w(px:AA) > 5'}]}, open(L.LINES, 'w'))
    # 합성 풀: BB가 CC를 5관측 앞섬
    import random
    rnd = random.Random(7)
    d0 = dt.date(2024, 6, 3)
    days = [(d0 + dt.timedelta(days=i)).isoformat() for i in range(560)]
    bb, cc = [100.0], [100.0]
    shocks = [rnd.gauss(0, 0.02) for _ in days]
    for i in range(1, len(days)):
        bb.append(bb[-1] * (1 + shocks[i]))
        cc.append(cc[-1] * (1 + (0.9 * shocks[i - 5] if i >= 5 else 0) + rnd.gauss(0, 0.004)))
    L._FIX = {'px:BB': list(zip(days, bb)), 'px:CC': list(zip(days, cc)), 'px:AA': list(zip(days, bb)), 'px:SMH': list(zip(days, cc))}
    L._RC.clear()
    try:
        t = '2025-12-10'
        s1, tr = add('px:BB', 'px:CC', 'card', day='2025-12-01')
        assert s1 == '새 흔적' and tr['s'] >= 1, (s1, tr)
        assert add('px:BB', 'px:CC', 'card', day='2025-12-01')[0] == '같은 날 같은 출처'
        assert add('px:BB', 'px:CC', 'seoks', day='2025-12-01')[0] == '강화'
        assert add('px:BB', 'px:CC', 'card', day='2025-12-04')[0] == '강화'
        tr = load_short()[0]
        assert len({d for d, _ in tr['hits']}) == 2 and not ready(tr)
        add('px:BB', 'px:CC', 'scout', day='2025-12-08')
        decay('2025-12-08')
        tr = load_short()[0]
        assert ready(tr), tr
        # 하루 상한 7
        for i in range(9):
            add(f'px:Q{i}', 'px:SMH', 'scout', day='2025-12-08')
        assert sum(1 for x in load_short() if x['born'] == '2025-12-08') <= DAY_NEW_MAX
        rp = replay(t)
        assert rp['passed'] == ['L-m-1'], rp
        doc = json.load(open(L.LINES))
        nl = doc['lines'][-1]
        assert nl['origin'] == 'memory' and nl['state'] == '그림자' and nl['why'] == '' and nl['from'] == 'px:BB', nl
        assert json.load(open(P['pending']))['pending'][0]['id'] == 'L-m-1'
        # 기전 채우면 그림자 벗음
        nl['why'], nl['rival'] = '앞선다', '우연'
        json.dump(doc, open(L.LINES, 'w'))
        rp = replay('2025-12-11')
        assert rp['promoted'] == ['L-m-1'] and 'state' not in json.load(open(L.LINES))['lines'][-1]
        # 재공고화: 채점에서 반대
        json.dump({'lines': {'L-m-1': {'scored_week': '2025-W51', 'recent': [0]}}}, open(L.STATUS, 'w'))
        rp = replay('2025-12-15')
        assert rp['reconsolidated'] == ['L-m-1'] and json.load(open(L.LINES))['lines'][-1]['state'] == '고쳐 쓰기'
        assert _jl(P['retest'])
        # 장기 0 아래 → 보관
        lg = load_long()
        lg['lines']['L-m-1']['s'] = -0.1
        save_long(lg)
        rp = replay('2025-12-16')
        assert rp['archived'] == ['L-m-1'], rp
        assert not any(x['id'] == 'L-m-1' for x in json.load(open(L.LINES))['lines'])
        # 다시 보이면 문턱 절반
        st, tr = add('px:BB', 'px:CC', 'card', day='2025-12-17')
        assert st == '다시 배움' and _need(tr)[1] == 2
        # 망각
        decay('2026-02-20')
        assert all(x['s'] >= FORGET_BELOW for x in load_short())
        j = journal('2025-12-19')
        assert j['forgot'] and j['rewrote'] and 'counts' in j, j
        print('memory.py selftest 통과')
    finally:
        P = old
        L.LINES, L.STATUS, L._FIX = oldL
        L._RC.clear()


def show():
    sh = load_short()
    c = counts()
    print(json.dumps(c, ensure_ascii=False))
    for t in top(sh, 7):
        print(f"  {t['a']} {'→' if t.get('directed') else '~'} {t['b']}  s={t['s']} 날 {len({d for d, _ in t['hits']})} 출처 {sorted({x for _, x in t['hits']})}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['add', 'scan', 'decay', 'replay', 'nightly', 'journal', 'show', 'selftest', 'init'])
    ap.add_argument('--today')
    ap.add_argument('--a')
    ap.add_argument('--b')
    ap.add_argument('--from', dest='src')
    ap.add_argument('--lag')
    ap.add_argument('--sign')
    ap.add_argument('--note')
    ap.add_argument('--z', type=float)
    ap.add_argument('--axis', action='store_true')
    x = ap.parse_args()
    if x.cmd == 'selftest':
        return selftest()
    if x.cmd == 'show':
        return show()
    if x.cmd == 'init':
        init_long(x.today)
        return show()
    if x.cmd == 'add':
        st, tr = add(x.a, x.b, x.src, day=x.today, lag=x.lag, sign=x.sign, note=x.note, z=x.z, axis=x.axis or None)
        print(st, json.dumps(tr, ensure_ascii=False) if tr else '')
        return
    fn = {'scan': scan, 'decay': decay, 'replay': replay, 'nightly': nightly, 'journal': journal}[x.cmd]
    r = fn(x.today)
    print(json.dumps(r if not isinstance(r, tuple) else {'keep': len(r[0]), 'gone': len(r[1])}, ensure_ascii=False, default=str)[:3000])


if __name__ == '__main__':
    main()
