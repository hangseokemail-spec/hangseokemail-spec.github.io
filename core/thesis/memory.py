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
    'log': 'log.jsonl', 'retest': 'retest.jsonl', 'journal': 'journal', 'pinned': 'pinned.json', 'pinned_status': 'pinned_status.json',
    'misses': 'misses.jsonl', 'scorecard': 'scorecard.json', 'monthly': 'monthly.json'}.items()}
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
SRC_KIND = {'comove': '같이 움직임', 'surprise': '놀람 뒤 따라감', 'card': '카드', 'scout': '탐사 후보', 'seoks': '석스님 말씀',
            'miss': '놓친 움직임 역탐색', 'replay': '월 전수 재생', 'external': '외부 눈', 'explore': '탐색 몫'}
EXPLORE_MAX = 3          # 버퍼 10% = 판 밖 무작위 쌍 자리
DAILY_GAP = 1.43         # 일 자료 평균 간격(달력일) — 빈도 맞춤 감쇠의 기준
BIG_Z = 2.0              # 놓침 장부: 큰 움직임
BIG_TARGETS = ['px:SPY', 'px:QQQ', 'px:SMH', 'px:CIBR', 'kospi']
MISS_BACK = (5, 40)      # 앞 1~8주(관측)
SCORE_WEEKS = 8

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


def add(a, b, src, day=None, directed=None, lag=None, sign=None, note=None, z=None, axis=None, buf=None, write=True, relearn=None):
    """같은 쌍이면 강화(다른 날·다른 출처만), 새 쌍이면 흔적 한 줄. → (상태, 흔적)"""
    day = day or today_s()
    if src not in SRC_KIND:
        raise ValueError(f'출처는 {list(SRC_KIND)} 중 하나')
    if not a or not b or a == b:
        raise ValueError('a·b는 서로 다른 계열')
    directed = directed if directed is not None else src in ('surprise', 'card', 'scout', 'seoks', 'miss', 'external')
    buf = load_short() if buf is None else buf
    k = key_of(a, b, directed)
    alt = key_of(a, b, not directed)
    tr = next((t for t in buf if t['key'] in (k, alt)), None)
    w = first_weight(a, b, src, z, axis)
    if tr:
        seen = {(d, s) for d, s in tr.get('hits') or []}
        if (day, src) in seen:
            return '같은 날 같은 출처', tr
        _decay_one(tr, day)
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
        arc = _archived().get(k) or _archived().get(alt) or relearn
        tr = {'key': k, 'a': a, 'b': b, 'directed': directed, 's': w, 'born': day, 'last': day, 'hits': [[day, src]],
              'lag': lag, 'sign': sign, 'note': (note or '')[:120] or None, 'relearn': bool(arc) or None, 'tau': TAU_SHORT,
              'explore': (src == 'explore') or None}
        tr = {x: v for x, v in tr.items() if v is not None}
        buf.append(tr)
        state = '다시 배움' if arc else '새 흔적'
        ex = [t for t in buf if t.get('explore')]
        while len(ex) > EXPLORE_MAX:            # 탐색 몫은 버퍼의 10%까지
            weakest = min(ex, key=lambda t: t['s'])
            ex.remove(weakest)
            buf.remove(weakest)
            _forget(weakest, day, '탐색 몫 상한(3)', write)
        while len(buf) > BUF_MAX:
            weakest = min([t for t in buf if not t.get('explore')] or buf, key=lambda t: t['s'])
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


# ── decay: 망각 곡선 (빈도 맞춤 — 발표 횟수로 셈, 잊지 않는 목록은 감쇠 없음) ──
_GAP = {}


def _gap(name, today):
    """계열 평균 발표 간격(달력일). 모르면 일 자료로 봄."""
    if name not in _GAP:
        try:
            r = L.rows_of(name, today)[-60:]
        except Exception:
            r = []
        _GAP[name] = (_days(r[0][0], r[-1][0]) / (len(r) - 1)) if len(r) >= 3 else DAILY_GAP
    return max(DAILY_GAP, _GAP[name])


def _slow():
    """체계 성적이 '잘못 잊음 10% 넘음'이면 감쇠를 늦춤(τ×1.5)."""
    return 1.5 if (L.load_json(P['scorecard'], {}).get('decision') or {}).get('slow_decay') else 1.0


def _decay_one(t, today):
    if t.get('pinned') or _pinned_hit(t.get('a'), t.get('b')):
        t['pinned'] = True
        return
    last = t.get('decayed') or t.get('last') or t['born']
    dd = max(0, _days(last, today))
    if dd:
        f = DAILY_GAP / max(_gap(t['a'], today), _gap(t['b'], today))   # 월 자료면 같은 날수에 덜 잊힘
        t['s'] = round(t['s'] * math.exp(-dd * f / (float(t.get('tau') or TAU_SHORT) * _slow())), 4)
        t['decayed'] = today


def decay(today=None, write=True):
    today = today or today_s()
    buf = load_short()
    keep, gone = [], []
    for t in buf:
        _decay_one(t, today)
        (keep if t['s'] >= FORGET_BELOW or t.get('pinned') else gone).append(t)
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
    for a, b, src, kw in scan_comove(today) + scan_cards(today) + scan_scout(today) + scan_explore(today) + scan_outside(today):
        try:
            st, _ = add(a, b, src, day=today, buf=buf, write=write, **{k: v for k, v in kw.items() if k in ('lag', 'sign', 'note', 'z', 'axis', 'relearn')})
        except ValueError as e:
            st = f'건너뜀: {e}'
        res.append((st, key_of(a, b, src not in ('comove', 'explore', 'replay')), src))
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



# ── 잊지 않는 목록(섬광 기억) — 감쇠 없음, 매일 봄 ──
PINNED_DEFAULT = [
    {'id': 'P-credit', 'name': '신용 스프레드 급등', 'series': ['fred:BAMLH0A0HYM2'], 'trigger': 'chg4w(fred:BAMLH0A0HYM2) > 1',
     'why': '하이일드 스프레드가 한 달에 1%p 넘게 벌어지면 위험자산 전체가 같이 빠진 적이 많다'},
    {'id': 'P-funding', 'name': '자금시장 경색', 'series': ['fred:SOFR', 'fred:RRPONTSYD', 'fred:WRESBAL'],
     'trigger': 'chg5d(fred:SOFR) > 0.15', 'why': '단기 자금 금리가 정책금리 밖으로 튀면 유동성 사고의 앞 신호(2019·2020)'},
    {'id': 'P-vixterm', 'name': 'VIX 기간구조 역전', 'series': ['vix_term'], 'trigger': 'vix_term > 1',
     'why': '단기 변동성이 장기보다 비싸지는 역전은 급락 국면의 표식'},
    {'id': 'P-guide', 'name': '빅테크 가이던스 하향', 'series': [], 'cards': ['가이던스 하향', '가이던스를 낮', 'guidance cut', 'lowered guidance'],
     'why': 'AI 설비투자 축의 판이 바뀌는 첫 장면'},
    {'id': 'P-export', 'name': '수출통제', 'series': [], 'cards': ['수출통제', '수출 통제', 'export control', 'Entity List', '엔티티 리스트'],
     'why': '반도체 축의 깨짐 조건과 바로 닿음'},
    {'id': 'P-break', 'name': '보유 종목 깨짐 조건', 'series': [], 'private': True,
     'why': '자산관리사 금고 안 결정판에서만 봄(공개 저장소에는 종목을 쓰지 않음)'},
]


def load_pinned():
    d = L.load_json(P['pinned'], {})
    if not d.get('items'):
        d = {'_설명': '잊지 않는 목록 — 드물지만 치명적인 무늬. 감쇠하지 않고 매일 본다. 전략실이 관리, 늘릴 땐 까닭(why) 한 줄. 문턱은 전략실이 고침.',
             'items': PINNED_DEFAULT}
    return d


def _pinned_hit(a, b):
    ser = {x for it in load_pinned()['items'] for x in it.get('series') or []}
    return bool({a, b} & ser)


def pinned_check(today=None, write=True):
    """→ {id: 켜짐|꺼짐|자료 없음|금고 안} (값 없음)"""
    today = today or today_s()
    out = {}
    cards = None
    for it in load_pinned()['items']:
        if it.get('private'):
            out[it['id']] = '금고 안'
            continue
        if it.get('trigger'):
            try:
                ok, _ = L.eval_trigger(it['trigger'], today)
            except ValueError:
                ok = None
            out[it['id']] = '켜짐' if ok is True else ('꺼짐' if ok is False else '자료 없음')
        elif it.get('cards'):
            if cards is None:
                try:
                    sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
                    import digest
                    lo = (dt.date.fromisoformat(today) - dt.timedelta(days=1)).isoformat()
                    cards = digest.get_cards(since=lo, until=today + 'T23:59:59+09:00')
                except Exception:
                    cards = []
            hit = any(any(k.lower() in (c.get('claim') or '').lower() for k in it['cards']) for c in cards)
            out[it['id']] = '켜짐' if hit else ('꺼짐' if cards else '자료 없음')
    if write:
        if not os.path.exists(P['pinned']):
            _wj(P['pinned'], load_pinned())
        prev = L.load_json(P['pinned_status'], {}).get('items') or {}
        st = {}
        for k, v in out.items():
            since = (prev.get(k) or {}).get('since') if (prev.get(k) or {}).get('state') == v else today
            st[k] = {'state': v, 'since': since}
            if v == '켜짐' and (prev.get(k) or {}).get('state') != '켜짐':
                log('잊지 않는 목록 켜짐', day=today, pin=k)
        _wj(P['pinned_status'], {'asof': today, 'items': st})
    return out


# ── 풀 전체(역탐색·탐색 몫·전수 재생용) ──
_UNI = None   # 시험용 바꿔 끼우기


def universe(limit=600):
    if _UNI is not None:
        return list(_UNI)
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
        import ledger
        fs = sorted(glob.glob(os.path.join(ledger.root(), 'series', '*.csv')))
    except Exception:
        fs = []
    out = []
    for f in fs[:limit * 2]:
        base = os.path.basename(f)[:-4]
        src, _, name = base.partition('_')
        if name:
            out.append(f'{src}:{name}')
    return out[:limit]


def _comove_sign(a, b, today):
    ra, rb = _daily(a, today), _daily(b, today)
    if not ra or not rb:
        return None
    da, db = dict(_chg_series(ra, a)), dict(_chg_series(rb, b))
    common = sorted(set(da) & set(db))[-(RHO_YEAR + RHO_WIN):]
    if len(common) < RHO_WIN * 4 or common[-1] < (dt.date.fromisoformat(today) - dt.timedelta(days=5)).isoformat():
        return None
    rhos = [L.spearman([da[d] for d in common[e - RHO_WIN:e]], [db[d] for d in common[e - RHO_WIN:e]])
            for e in range(RHO_WIN, len(common) + 1)]
    rhos = [r for r in rhos if r is not None]
    if len(rhos) < 40:
        return None
    cut = sorted(abs(r) for r in rhos[:-1])[int(RHO_TOP * (len(rhos) - 1)) - 1]
    return ('+' if rhos[-1] > 0 else '-') if abs(rhos[-1]) > cut else None


def scan_explore(today, tries=30):
    """탐색 몫: 판 밖·한 번도 안 본 계열 쌍을 날짜 씨앗으로 무작위로 골라 같이 움직임 시험 — 걸린 것만(최대 3)."""
    import random
    uni = universe()
    if len(uni) < 4:
        return []
    inside = {x for v in groups().values() for x in v}
    seen = {t['key'] for t in load_short()} | set(_archived())
    rnd = random.Random(f'explore-{today}')
    out = []
    for _ in range(tries):
        a, b = rnd.sample(uni, 2)
        if (a in inside and b in inside) or key_of(a, b, False) in seen:
            continue
        sg = _comove_sign(a, b, today)
        if sg:
            out.append((a, b, 'explore', {'sign': sg, 'note': '판 밖 무작위 쌍(탐색 몫)'}))
            if len(out) >= EXPLORE_MAX:
                break
    return out


# ── 놓침 장부: 큰 움직임마다 미리 본 것이 있었나 ──
def _z_last(rows_chg, k):
    xs = [v for _, v in rows_chg[max(0, k - 252):k]]
    return _z(xs, rows_chg[k][1])


def _chg_n(rows, name, n):
    diff = L.is_diff(name)
    out = []
    for i in range(n, len(rows)):
        p, c = rows[i - n][1], rows[i][1]
        if diff:
            out.append((rows[i][0], c - p))
        elif p:
            out.append((rows[i][0], c / p - 1))
    return out


def _covered(target, day):
    """(고리만, 고리 또는 흔적) — 그날 앞에 켜져 있던 고리·버퍼 흔적이 그 움직임에 닿아 있었나."""
    doc = L.load_json(L.LINES, {})
    st = L.load_json(L.STATUS, {}).get('lines') or {}
    fr = doc.get('frames') or {}
    ax = {'px:SMH': {'semi', 'ai'}, 'px:QQQ': {'ai'}, 'px:CIBR': {'cyber'}, 'kospi': {'kr'}}.get(target)
    by_line = False
    for ln in doc.get('lines') or []:
        s = st.get(ln['id']) or {}
        if s.get('state') != L.ON or (s.get('since') or '9') > day:
            continue
        fax = set((fr.get(ln.get('frame')) or {}).get('axis') or []) | ({'kr'} if ln.get('frame') == 'F-kr-flow' else set())
        if ln.get('to') == target or ax is None or (ax & fax):
            by_line = True
            break
    by_trace = any(target in (t['a'], t['b']) or (ax and (set(AXIS_REP.get(next(iter(ax)), [])) & {t['a'], t['b']}))
                   for t in load_short() if t.get('born', '9') <= day)
    return by_line, by_line or by_trace


def misses(today=None, write=True, lookback=3):
    """지수·세 축 ETF(+보유)가 |z|≥2로 움직인 날 → 미리 본 고리·흔적이 없었으면 '놓침' → 앞 1~8주 먼저 움직인 계열을 풀 전체에서 찾아 흔적으로."""
    today = today or today_s()
    done = {(m['day'], m['target']) for m in _jl(P['misses'])}
    uni = None
    res = []
    for tg in BIG_TARGETS + sorted(_hold_syms()):
        r = _daily(tg, today)
        if not r:
            continue
        ch = _chg_series(r, tg)
        for k in range(max(60, len(ch) - lookback), len(ch)):
            day = ch[k][0]
            z = _z_last(ch, k)
            if z is None or abs(z) < BIG_Z or (day, tg) in done:
                continue
            hold = tg in _hold_syms()
            by_line, by_any = _covered(tg, day)
            row = {'day': day, 'target': 'hold' if hold else tg, 'dir': '+' if z > 0 else '-', 'covered_lines': by_line,
                   'covered': by_any, 'leaders': [], 'wrong_forget': False}
            if not by_any:
                uni = uni if uni is not None else universe()
                cands = []
                for name in uni:
                    if name == tg:
                        continue
                    rr = _daily(name, day)
                    if len(rr) < 120:
                        continue
                    c20 = _chg_n(rr, name, 20)
                    best = None
                    for back in range(MISS_BACK[0], MISS_BACK[1] + 1, 5):
                        j = len(c20) - 1 - back
                        if j < 60:
                            break
                        zz = _z([v for _, v in c20[max(0, j - 252):j]], c20[j][1])
                        if zz is not None and abs(zz) >= BIG_Z and (best is None or abs(zz) > abs(best[1])):
                            best = (back, zz)
                    if best:
                        cands.append((abs(best[1]), name, best[0], '+' if (best[1] > 0) == (z > 0) else '-'))
                cands.sort(reverse=True)
                arc_a = {a['a'] for a in _jl(P['archive']) if a.get('b') == tg}
                for _, name, back, sg in cands[:3]:
                    row['leaders'].append(name if not hold else name)
                    if write and not hold:
                        add(name, tg, 'miss', day=today, lag=f'{back}관측', sign=sg, note=f'{day} 큰 움직임 놓침 — 역탐색')
                row['wrong_forget'] = bool(arc_a & set(row['leaders']))
            done.add((day, tg))
            res.append(row)
            if write:
                _ajl(P['misses'], row)
    return res


def scorecard(today=None, write=True, start='2026-12-09'):
    """체계 성적 두 줄: ① 큰 움직임 중 미리 켜진 고리·흔적이 있던 비율 ② 놓친 것 중 보관함에 원인이 있던 비율."""
    today = today or today_s()
    lo = (dt.date.fromisoformat(today) - dt.timedelta(weeks=SCORE_WEEKS)).isoformat()
    ms = [m for m in _jl(P['misses']) if m['day'] > lo]
    n = len(ms)
    cov = sum(1 for m in ms if m['covered'])
    covl = sum(1 for m in ms if m['covered_lines'])
    miss = [m for m in ms if not m['covered']]
    wf = sum(1 for m in miss if m.get('wrong_forget'))
    r1 = round(cov / n, 3) if n else None
    r1l = round(covl / n, 3) if n else None
    r2 = round(wf / len(miss), 3) if miss else None
    shadow_end = (dt.date.fromisoformat(start) + dt.timedelta(weeks=SCORE_WEEKS)).isoformat()
    dec = {'slow_decay': bool(r2 is not None and len(miss) >= 5 and r2 > 0.10),
           'off_candidate': bool(today >= shadow_end and r1 is not None and r1l is not None and r1 <= r1l),
           'shadow_until': shadow_end}
    out = {'_설명': "해석의 기억 체계 성적(값 없음) — ① 미리 본 비율(고리+흔적) vs 고리 사전만 ② 잘못 잊음률. 8주 그림자 뒤 ①이 고리 사전만보다 낫지 않으면 끄기 판정(전략실), ②가 10% 넘으면 감쇠를 늦춤(τ×1.5).",
           'asof': today, 'since': lo, 'big_moves': n, 'saw_rate': r1, 'saw_rate_lines_only': r1l, 'missed': len(miss),
           'wrong_forget': wf, 'wrong_forget_rate': r2, 'decision': dec}
    if write:
        prev = (L.load_json(P['scorecard'], {}).get('decision') or {})
        _wj(P['scorecard'], out)
        if dec['slow_decay'] != bool(prev.get('slow_decay')) or dec['off_candidate'] != bool(prev.get('off_candidate')):
            log('체계 성적 판정 바뀜', day=today, decision=dec)
    return out


# ── 한 달에 한 번: 전수 재생 + 외부 눈 ──
def full_replay(today=None, sample=20, write=True):
    import random
    today = today or today_s()
    pairs = {}
    for a in _jl(P['archive']):
        if a.get('a') and a.get('b'):
            pairs[key_of(a['a'], a['b'], False)] = (a['a'], a['b'])
    uni = universe()
    rnd = random.Random(f'full-{today[:7]}')
    for _ in range(sample if len(uni) >= 2 else 0):
        a, b = rnd.sample(uni, 2)
        pairs.setdefault(key_of(a, b, False), (a, b))
    revived, tested = [], 0
    for k, (a, b) in sorted(pairs.items()):
        v, why, dirn, lag, sign, _ = fast_test(a, b, today)
        if v == '자료 없음':
            continue
        tested += 1
        if v == '통과':
            x, y = dirn
            if write:
                add(x, y, 'replay', day=today, lag=_lag_text(lag), sign=sign, note='월 전수 재생에서 다시 맞음', relearn=True)
            revived.append(f'{x}>{y}')
    out = {'tested': tested, 'revived': revived}
    if write:
        m = L.load_json(P['monthly'], {})
        m.setdefault('runs', {})[today[:7]] = dict(out, at=today)
        _wj(P['monthly'], m)
        log('월 전수 재생', day=today, tested=tested, revived=len(revived))
    return out


REQ_DIR = os.path.join(HUB, 'core', 'agents', 'tasks', 'req')
OUT_DIR = os.path.join(HUB, 'core', 'agents', 'tasks', 'out')


def outside_ask(today=None, write=True):
    """월 1회 GPT·제미나이에 고리·판 목록만 주고 '이 체계가 안 보고 있는 것' 반론을 묻는다(협의체 자리 둘)."""
    today = today or today_s()
    doc = L.load_json(L.LINES, {})
    fr = '\n'.join(f'- {f.get("name")}' for f in (doc.get('frames') or {}).values())
    ls = '\n'.join(f'- {ln.get("from")} → {ln.get("to")} (시차 {ln.get("lag")})' for ln in doc.get('lines') or [])
    names = sorted({x for v in groups().values() for x in v})
    prompt = ('너는 협의체의 반론석이다. 아래는 우리가 지금 보고 있는 큰 질문(판)과 숫자 사이 연결(고리) 목록이다. '
              '이 체계가 **안 보고 있는** 것 — 지금 판들이 못 잡는 새 국면, 빠진 선행 계열, 반대로 움직일 수 있는 연결 — 을 최대 7개 내라. '
              '각 항목은 JSON {"from": 앞서는 계열, "to": 따라가는 계열, "lag": 시차, "why": 경제적 이유 한 줄, "evidence": 근거·출처}. '
              f'계열 이름은 가능하면 아래 우리 풀 이름을 그대로 쓰고, 없으면 설명으로 쓴다(그건 사람이 판정한다).\n\n판:\n{fr}\n\n고리:\n{ls}\n\n풀 이름 예:\n'
              + ', '.join(names) + '\n\n답: {"pairs": [...]}')
    ids = []
    for to, tag in (('gpt', 'gpt'), ('gemini', 'gem')):
        rid = f'{today.replace("-", "")}-council-memory-blindspot-{tag}'
        ids.append(rid)
        if write:
            p = os.path.join(REQ_DIR, rid + '.json')
            if not os.path.exists(p):
                _wj(p, {'id': rid, 'to': to, 'rules': 'work', 'kind': 'council', 'want': 'json',
                        'title': '해석의 기억 — 이 체계가 안 보고 있는 것(월 1회 외부 눈)', 'prompt': prompt})
    if write:
        m = L.load_json(P['monthly'], {})
        m.setdefault('outside', {})[today[:7]] = {'ids': ids, 'asked': today, 'taken': False}
        _wj(P['monthly'], m)
    return ids


def scan_outside(today):
    """외부 눈 답이 오면 한 번만: 풀 이름과 맞는 쌍은 흔적, 나머지는 monthly.json에 남겨 전략실·의장이 판정."""
    m = L.load_json(P['monthly'], {})
    out = []
    known = set(universe()) | {x for v in groups().values() for x in v}
    changed = False
    for mon, e in (m.get('outside') or {}).items():
        if e.get('taken'):
            continue
        got = 0
        for rid in e.get('ids') or []:
            for f in glob.glob(os.path.join(OUT_DIR, rid + '.*.json')):
                if f.endswith('.err.json'):
                    continue
                got += 1
                r = L.load_json(f, {}).get('result')
                if isinstance(r, str):
                    try:
                        r = json.loads(re.sub(r'^```(?:json)?|```$', '', r.strip()).strip())
                    except ValueError:
                        r = {}
                for pr in (r or {}).get('pairs') or []:
                    a, b = str(pr.get('from', '')).strip(), str(pr.get('to', '')).strip()
                    if a in known and b in known and a != b:
                        out.append((a, b, 'external', {'lag': pr.get('lag'), 'note': str(pr.get('why', ''))[:100]}))
                    else:
                        e.setdefault('unmatched', []).append({k: str(pr.get(k, ''))[:160] for k in ('from', 'to', 'lag', 'why')})
        if got >= len(e.get('ids') or []) and got:
            e['taken'] = today
            changed = True
    if changed:
        _wj(P['monthly'], m)
    return out


def monthly(today=None):
    today = today or today_s()
    return {'full_replay': full_replay(today), 'outside': outside_ask(today)}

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
           'pinned_on': [k for k, v in (L.load_json(P['pinned_status'], {}).get('items') or {}).items() if v.get('state') == '켜짐'],
           'missed': [{'day': m['day'], 'target': m['target'], 'leaders': m['leaders']} for m in _jl(P['misses'])
                      if lo < m['day'] <= today and not m['covered']],
           'scorecard': {k: v for k, v in L.load_json(P['scorecard'], {}).items() if not k.startswith('_')},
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
            'archive': len(_jl(P['archive'])), 'pinned': len(load_pinned()['items']),
            'misses': len(_jl(P['misses']))}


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
    pinned_check(today)
    ms = misses(today)
    sc = scan(today)
    decay(today)
    rp = replay(today)
    scorecard(today)
    return {'scan': len([s for s in sc if not s[0].startswith(('같은 날', '건너뜀', '오늘 상한'))]), 'replay': rp, 'big_moves': len(ms), 'counts': counts()}


# ── 시험 ──
def selftest():
    import tempfile
    global P, _UNI, REQ_DIR, OUT_DIR
    old = dict(P)
    oldL = (L.LINES, L.STATUS, L._FIX)
    tmp = tempfile.mkdtemp()
    P = {k: os.path.join(tmp, os.path.basename(v)) for k, v in old.items()}
    oldR = (REQ_DIR, OUT_DIR)
    REQ_DIR, OUT_DIR = os.path.join(tmp, 'req'), os.path.join(tmp, 'out')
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
        # ── 잘못 잊는 것 막기 ──
        _GAP.clear()
        # 빈도 맞춤: 월 자료 쌍은 같은 날수에 덜 잊힘
        m_days = [(dt.date(2024, 1, 1) + dt.timedelta(days=30 * i)).isoformat() for i in range(30)]
        L._FIX['ecos:MM'] = [(d, 100 + i) for i, d in enumerate(m_days)]
        L._FIX['ecos:NN'] = [(d, 50 + i) for i, d in enumerate(m_days)]
        L._RC.clear()
        add('ecos:MM', 'ecos:NN', 'card', day='2026-03-01')
        add('px:BB', 'px:SMH', 'card', day='2026-03-01')
        decay('2026-03-11')
        sm = {t['key']: t['s'] for t in load_short()}
        assert sm['ecos:MM>ecos:NN'] > sm['px:BB>px:SMH'], sm
        # 잊지 않는 목록: 감쇠 없음
        add('fred:BAMLH0A0HYM2', 'px:SMH', 'card', day='2026-03-01')
        decay('2026-06-01')
        assert any(t['a'] == 'fred:BAMLH0A0HYM2' and t['s'] >= 1 for t in load_short())
        assert pinned_check('2026-06-01')['P-break'] == '금고 안'
        # 탐색 몫 상한 3
        for i in range(5):
            add(f'px:E{i}', f'px:F{i}', 'explore', day='2026-06-02')
        assert sum(1 for t in load_short() if t.get('explore')) == EXPLORE_MAX
        # 놓침 장부: SPY가 크게 빠진 날, 앞서 움직인 px:LD를 역탐색으로 찾음
        rnd2 = random.Random(3)
        dd = [(dt.date(2025, 1, 1) + dt.timedelta(days=i)).isoformat() for i in range(400)]
        spy, ld = [100.0], [100.0]
        for i in range(1, 400):
            spy.append(spy[-1] * (1 + rnd2.gauss(0, 0.005) - (0.06 if i == 399 else 0)))
            ld.append(ld[-1] * (1 + rnd2.gauss(0, 0.005) - (0.03 if 370 <= i <= 372 else 0)))
        L._FIX['px:SPY'] = list(zip(dd, spy))
        L._FIX['px:LD'] = list(zip(dd, ld))
        L._RC.clear()
        _UNI = ['px:SPY', 'px:LD']
        ms = misses(dd[-1])
        assert ms and ms[0]['target'] == 'px:SPY' and not ms[0]['covered'] and 'px:LD' in ms[0]['leaders'], ms
        assert any(t['a'] == 'px:LD' and t['b'] == 'px:SPY' for t in load_short())
        assert misses(dd[-1]) == []          # 같은 날 한 번
        sc = scorecard(dd[-1])
        assert sc['big_moves'] == 1 and sc['saw_rate'] == 0.0, sc
        # 외부 눈: 요청 두 장 → 답을 흔적으로
        ids = outside_ask('2026-07-01')
        assert len(ids) == 2 and all(os.path.exists(os.path.join(REQ_DIR, i + '.json')) for i in ids)
        _wj(os.path.join(OUT_DIR, ids[0] + '.gpt.json'), {'result': {'pairs': [{'from': 'px:LD', 'to': 'px:SMH', 'lag': '4주', 'why': 'x'},
                                                                              {'from': '모르는 것', 'to': 'px:SMH'}]}})
        _wj(os.path.join(OUT_DIR, ids[1] + '.gemini.json'), {'result': '{"pairs": []}'})
        assert scan_outside('2026-07-02') == [('px:LD', 'px:SMH', 'external', {'lag': '4주', 'note': 'x'})]
        assert L.load_json(P['monthly'], {})['outside']['2026-07']['unmatched']
        assert full_replay('2026-07-01')['tested'] >= 1
        print('memory.py selftest 통과')
    finally:
        P = old
        _UNI = None
        REQ_DIR, OUT_DIR = oldR
        _GAP.clear()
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
    ap.add_argument('cmd', choices=['add', 'scan', 'decay', 'replay', 'nightly', 'journal', 'show', 'selftest', 'init', 'misses', 'pinned',
                                       'scorecard', 'monthly', 'full-replay', 'outside'])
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
    fn = {'scan': scan, 'decay': decay, 'replay': replay, 'nightly': nightly, 'journal': journal, 'misses': misses,
          'pinned': pinned_check, 'scorecard': scorecard, 'monthly': monthly, 'full-replay': full_replay, 'outside': outside_ask}[x.cmd]
    r = fn(x.today)
    print(json.dumps(r if not isinstance(r, tuple) else {'keep': len(r[0]), 'gone': len(r[1])}, ensure_ascii=False, default=str)[:3000])


if __name__ == '__main__':
    main()
