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
  core/thesis/memory/retest_done.jsonl  재시험 결과(밤 재생이 하루 RETEST_MAX건까지 소비 — 12/21 고침)
  core/thesis/memory/broken.jsonl       깨진 JSONL 줄 보관(12/21 B-01) · 바꾼 날 장부 core/thesis/CHANGES.md
  core/thesis/memory/journal/<날짜>.json 주간 기억 일지(석코노미 Verdict '이번 주 기억 일지' 세 칸)
  core/thesis/memory/trials.jsonl       빠른 트랙 시도 전부(새 문 gate.py + 옛 문 그림자) — 뇌 로직 7
  core/thesis/memory/trials_month.json  달별 시도·통과 수·통과율(감시만 — 강등 없음, 12/13 결정 3)
  core/thesis/memory/regime.json        국면 깃발(CUSUM·늦음) — triage·importance가 읽음
  core/thesis/memory/status_hist.jsonl  논리 카드 지표 상태 하루 한 줄(거리 바뀜 판정용)
  core/thesis/memory/miss_review.json   놓침 '지금 알려도 의미' 판정 → core/seokonomy/indepth_candidates/<토>.json(1순위)
  core/thesis/memory/m5.json            M5 모의 결과(무작위 쌍 거짓 통과율)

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
import gate as G  # noqa: E402

KST = L.KST
MEM = os.path.join(HERE, 'memory')
P = {k: os.path.join(MEM, v) for k, v in {
    'short': 'short.jsonl', 'long': 'long.json', 'archive': 'archive.jsonl', 'pending': 'pending_why.json',
    'log': 'log.jsonl', 'retest': 'retest.jsonl', 'retest_done': 'retest_done.jsonl', 'journal': 'journal', 'pinned': 'pinned.json', 'pinned_status': 'pinned_status.json',
    'misses': 'misses.jsonl', 'scorecard': 'scorecard.json', 'monthly': 'monthly.json',
    'trials': 'trials.jsonl', 'trials_month': 'trials_month.json', 'regime': 'regime.json', 'status_hist': 'status_hist.jsonl',
    'miss_review': 'miss_review.json'}.items()}
SCOUT_GLOB = os.path.join(HUB, 'core', 'factors', 'scout', '2*.json')

# ── 값(MEMORY.md 그대로) ──
TAU_SHORT = 10.0        # 단기 τ(일)
TAU_LONG = 182.0        # 장기 τ = 26주
DAY_NEW_MAX = 7         # 하루 새 흔적 상한
BUF_MAX = 30            # 버퍼 상한
FORGET_BELOW = 0.2      # 단기 강도가 이 아래면 잊음(보관함으로)
REPLAY_S, REPLAY_DAYS, REPLAY_SRC = 3.0, 3, 1   # 밤 재생 문턱 — 출처 2→1(12/20 석스님 직접 지시 '너가 보면서 기준치를 조정해', 동결 예외 final.md 127~131)
# 출처 한 갈래(통계만)로 시험에 간 흔적은 그림자 문턱 대신 공식 문턱(gate.P_FORMAL 0.05)을 넘어야 통과 — 느슨해진 만큼 거짓 고리를 막음(12/20)
SINGLE_SRC_FORMAL = True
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
    """JSONL 읽기. 깨진 줄은 버리지 않고 memory/broken.jsonl로 옮겨 적는다(12/21 고침 — 제미나이 B-01·점검 2차 P6:
    조용히 버린 뒤 short.jsonl을 다시 쓰면 그 줄이 영구 유실됐다. 같은 줄은 한 번만 옮김)."""
    out, bad = [], []
    try:
        with open(p, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        bad.append(line)
    except OSError:
        pass
    if bad and os.path.basename(p) != 'broken.jsonl':
        _keep_broken(p, bad)
    return out


def _keep_broken(p, bad):
    bp = os.path.join(os.path.dirname(p), 'broken.jsonl')
    seen = set()
    try:
        with open(bp, encoding='utf-8') as f:
            for line in f:
                try:
                    r = json.loads(line)
                    seen.add((r.get('file'), r.get('raw')))
                except ValueError:
                    pass
    except OSError:
        pass
    new = [x for x in bad if (os.path.basename(p), x) not in seen]
    if not new:
        return
    at = now_kst().strftime('%Y-%m-%d %H:%M')
    with open(bp, 'a', encoding='utf-8') as f:
        for x in new:
            f.write(json.dumps({'at': at, 'file': os.path.basename(p), 'raw': x}, ensure_ascii=False) + '\n')
    print(f'경고: {os.path.basename(p)} 깨진 줄 {len(new)}개 → broken.jsonl로 옮김', file=sys.stderr)


def _atomic_write(p, text):
    """같은 폴더 임시 파일 → fsync → os.replace(12/21 고침 — B-05 비원자적 덮어쓰기). 도중에 죽어도 옛 파일은 그대로."""
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    tmp = f'{p}.tmp{os.getpid()}'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def _wjl(p, rows):
    _atomic_write(p, ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))


def _ajl(p, row):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def _wj(p, obj):
    _atomic_write(p, json.dumps(obj, ensure_ascii=False, indent=1))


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


def add(a, b, src, day=None, directed=None, lag=None, sign=None, note=None, z=None, axis=None, buf=None, write=True, relearn=None, ev=None):
    """같은 쌍이면 강화(다른 날·다른 출처만), 새 쌍이면 흔적 한 줄. → (상태, 흔적)
    ev: 사건 날짜 — 놀람은 놀란 날로 센다. 최근 3관측을 날마다 다시 보느라 놀람 한 번이 사흘 동안 '다른 날' 셋으로 쌓이던 것(12/20 점검 3차 P2)."""
    day = day or today_s()
    hit = [str(ev)[:10] if ev else day, src]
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
        if tuple(hit) in seen:
            return '같은 날 같은 출처', tr
        _decay_one(tr, day)
        tr['s'] = round(tr['s'] + w, 3)
        tr['hits'].append(hit)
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
        tr = {'key': k, 'a': a, 'b': b, 'directed': directed, 's': w, 'born': day, 'last': day, 'hits': [hit],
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


def _slow(today=None):
    """체계 성적이 '잘못 잊음 10% 넘음'이면 감쇠를 늦춤(τ×1.5) — 동결 중엔 멈춤(final.md 5절). 국면 깃발이면 τ 절반(3-5)."""
    today = today or today_s()
    f = 1.5 if (not _in_freeze(today) and (L.load_json(P['scorecard'], {}).get('decision') or {}).get('slow_decay')) else 1.0
    rg = L.load_json(P['regime'], {}) or {}
    if rg.get('flag') and str(rg.get('since') or '')[:10] <= today <= str(rg.get('until') or '')[:10]:   # 켜진 날 앞의 과거 재생엔 안 걸리게(imp_weights.regime_on과 같게)
        f *= 0.5
    return f


def _decay_one(t, today):
    if t.get('pinned') or _pinned_hit(t.get('a'), t.get('b')):
        t['pinned'] = True
        return
    last = t.get('decayed') or t.get('last') or t['born']
    dd = max(0, _days(last, today))
    if dd:
        f = DAILY_GAP / max(_gap(t['a'], today), _gap(t['b'], today))   # 월 자료면 같은 날수에 덜 잊힘
        t['s'] = round(t['s'] * math.exp(-dd * f / (float(t.get('tau') or TAU_SHORT) * _slow(today))), 4)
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
        if 'lo' in e:
            lq = e.get('lo_decayed') or e.get('since') or today
            if _days(lq, today) > 0:
                G.decay_lo(e, _days(lq, today))
                e['lo_decayed'] = today
    if write:
        _wjl(P['short'], keep)
        save_long(lg)
    return keep, gone


# ── 장기 강도 ──
def load_long():
    d = L.load_json(P['long'], None)
    if d is None and os.path.exists(P['long']):   # 깨진 파일을 빈 기억으로 보고 덮어쓰면 고리 강도·에피소드가 조용히 지워짐(12/20 B 점검 2차) — 멈춰서 알린다
        raise RuntimeError(f"장기 기억 파일이 깨짐 — {os.path.relpath(P['long'], HUB)}(덮어쓰지 않음, 손으로 되살리거나 git에서 꺼냄)")
    d = d if isinstance(d, dict) else {}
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


# 같은 바구니(12/25 석스님 "장기기억 … 세상을 보는 프레임 … 목적에 맞게"): 12/25 버퍼 상위 7개가 모두 NVDA~SMH·TSM~SMH·QQQ~SMH처럼
# ETF와 그 안 종목(또는 크게 겹치는 ETF) 쌍이었다 — 회계상 같이 움직이는 것이라 앞서는 고리가 될 수 없고(시험 9건 모두 탈락)
# 다른 분야를 잇는 흔적이 들어올 자리를 막는다. 통계 출처(같이 움직임·놀람)에서만 뺀다 — 카드·석스님 말씀으로 온 쌍은 그대로.
BASKET = {
    'px:SMH': {'px:NVDA', 'px:TSM', 'px:AVGO', 'px:AMD', 'px:ASML', 'px:MU', 'px:QCOM', 'px:INTC', 'px:AMAT', 'px:LRCX', 'px:KLAC', 'px:TXN',
               'px:ADI', 'px:MRVL', 'px:NXPI', 'px:MCHP', 'px:ON', 'px:CDNS', 'px:SNPS', 'px:QQQ'},
    'px:QQQ': {'px:NVDA', 'px:AVGO', 'px:AMD', 'px:MU', 'px:QCOM', 'px:INTC', 'px:AMAT', 'px:LRCX', 'px:KLAC', 'px:TXN', 'px:ADI', 'px:MRVL',
               'px:ASML', 'px:MSFT', 'px:AAPL', 'px:AMZN', 'px:META', 'px:GOOGL', 'px:GOOG', 'px:TSLA', 'px:CRWD', 'px:PANW', 'px:FTNT', 'px:ZS'},
    'px:CIBR': {'px:CRWD', 'px:PANW', 'px:FTNT', 'px:ZS', 'px:OKTA', 'px:NET', 'px:CHKP', 'px:CYBR', 'px:S', 'px:QLYS', 'px:TENB', 'px:HACK'},
    'px:SPY': {'px:QQQ', 'px:NVDA', 'px:MSFT', 'px:AAPL', 'px:AMZN', 'px:META', 'px:GOOGL', 'px:AVGO'},
}


def same_basket(a, b):
    return b in BASKET.get(a, ()) or a in BASKET.get(b, ())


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
            for k in range(max(1, len(xs) - 1 - FOLLOW_DAYS), len(xs)):   # 최근 놀람 — 3관측 뒤따름까지 볼 수 있게 4관측(12/20: 옛 '최근 3'은 셋째 날 뒤따름을 못 봄)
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
                            found.append((a, b, 'surprise', {'ev': d0, 'z': z0, 'axis': True, 'sign': '+' if (z0 > 0) == (zb > 0) else '-',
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
    # 이미 버퍼에 든 같은 바구니 쌍(12/25 전 들어온 것)도 통계 출처뿐이면 내보냄 — 새로 막기만 하면 여섯 쌍이 감쇠까지 자리를 쥠(노선도 점검)
    keep = [t for t in buf if not (same_basket(t.get('a'), t.get('b')) and {h[1] if isinstance(h, (list, tuple)) else h for h in (t.get('hits') or [])} <= {'comove', 'surprise'})]
    if len(keep) != len(buf):
        buf[:] = keep
    res = []
    for a, b, src, kw in scan_comove(today) + scan_cards(today) + scan_scout(today) + scan_explore(today) + scan_outside(today):
        if src in ('comove', 'surprise') and same_basket(a, b):
            continue   # ETF와 그 안 종목·겹치는 ETF끼리는 같이 움직이는 게 당연 — 틀이 될 수 없는 흔적(12/25)
        try:
            st, _ = add(a, b, src, day=today, buf=buf, write=write, **{k: v for k, v in kw.items() if k in ('lag', 'sign', 'note', 'z', 'axis', 'relearn', 'ev')})
        except ValueError as e:
            st = f'건너뜀: {e}'
        res.append((st, key_of(a, b, src not in ('comove', 'explore', 'replay')), src))
    if write:   # 사건 기록(log)은 add()가 이미 한 줄씩 남김 — 여기서 또 적으면 강화·새 흔적이 두 번씩 쌓임(12/20 B 점검 2차)
        _wjl(P['short'], buf)
    return res


# ── 밤 재생: 빠른 트랙 시험(core/factors/README.md 5절) ──
def _frame_of(a, b):
    """두 계열이 같이 들어 있는 살아 있는 판(스키마) — 없으면 None."""
    for fid, names in groups().items():
        if a in names and b in names:
            return fid
    return None


def fast_test(a, b, today, kind='memory', write=True):
    """새 문(gate.py — 대리 500·가족 p·두 단계) + 옛 문 그림자. 모든 시도는 trials.jsonl.
    → (판정, 까닭, 방향(x,y), 시차(관측), 부호, 조합) — 옛 반환 꼴 그대로(조합 자리에 새 문 결과 dict)"""
    ra, rb = L.rows_of(a, today), L.rows_of(b, today)
    if not ra or not rb or _days(ra[0][0], ra[-1][0]) < L.MIN_HIST_DAYS or _days(rb[0][0], rb[-1][0]) < L.MIN_HIST_DAYS:
        return '자료 없음', '과거 값 1년 미만(풀)', None, None, None, []
    start = (dt.date.fromisoformat(today) - dt.timedelta(days=730)).isoformat()
    ra = [r for r in ra if r[0] >= start]
    rb = [r for r in rb if r[0] >= start]
    r = G.test_pair(ra, rb, L.is_diff(a), L.is_diff(b), names=(a, b))
    r['_start'] = ra[0][0] if ra else None
    try:
        ov, owhy = fast_test_old(a, b, today)[:2]
    except Exception as e:   # 옛 문은 비교용 — 실패해도 새 문은 그대로
        ov, owhy = '오류', str(e)[:80]
    trial = {'at': today, 'kind': kind, 'a': a, 'b': b, 'verdict': r['verdict'], 'p': r.get('p'), 'max_rho': r.get('max_rho'),
             'n_combos': r.get('n_combos'), 'top': {k: (r.get('top') or {}).get(k) for k in ('x', 'y', 'tf', 'lag_obs', 'rho', 'half1', 'half2')} if r.get('top') else None,
             'models': r.get('models'), 'data_start': ra[0][0] if ra else None, 'data_end': today, 'old': ov, 'old_why': owhy, 'gate': 'gate-2026-12-09'}
    if write:
        _ajl(P['trials'], trial)
    if r['verdict'] == '표본 부족':
        return '표본 부족', r['why'], None, None, None, r
    if r['verdict'] != '통과':
        return '탈락', r['why'] + f' · 옛 문 {ov}', None, None, None, r
    t = r['top']
    return '통과', r['why'] + f' · 옛 문 {ov}', (t['x'], t['y']), t['lag_obs'], r['sign'], r


def fast_test_old(a, b, today):
    """[옛 문 — 그림자 비교용] 후보 20관측 변화 ↔ 대상 앞날 변화, 방향 둘 × 시차 셋(조합 6). → (판정, 까닭, 방향(a,b), 시차, 부호, 조합)"""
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
    return {5: '1주', 20: '4주', 40: '8주', 60: '3개월'}.get(obs, f'{obs}영업일')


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


# ── 새 문·로그오즈 강도 도우미 (gate.py, final.md 3-2·3-4·3-5) ──
ROOT_SRC = ('card', 'scout', 'seoks', 'external')   # 사람·글이 낸 독립 뿌리(통계 출처 comove·surprise·miss·replay·explore는 빼고)


def _lo_init(x, y, sign, tr, doc, hand=False):
    """π0: 사람이 쓴 고리 0.5 / 독립 뿌리 둘의 인과 주장 0.15 / 판 안 기전 0.10 / 통계 쌍 0.03. 판의 사람 고리와 같은 방향 +0.7, 반대 −0.7."""
    if hand:
        return G.strength_init('hand')
    srcs = {s for _, s in (tr or {}).get('hits') or []}
    kind = 'roots2' if len(srcs & set(ROOT_SRC)) >= 2 else 'mech' if _frame_of(x, y) else 'stat'
    fd = 0
    for ln in doc.get('lines') or []:
        if ln.get('origin') == 'memory':
            continue
        if {ln.get('from'), ln.get('to')} == {x, y}:
            fd = 1 if (ln.get('sign', '+') == (sign or '+')) else -1
            break
    return G.strength_init(kind, fd)


def _round_days():
    try:
        import brain_rounds as BR
        return BR.FREEZE_START, {BR.round_date(n) for n in range(1, 37)}
    except Exception:
        return '2026-12-12', set()


def _promote_ok(today):
    """동결(2026-12-12~) 중엔 새 고리를 공식으로 올리지 않는다 — 회차 판정일에만(final.md 5절 '그림자로만', 10절 월간 회차)."""
    start, rounds = _round_days()
    return today < start or today in rounds or not _in_freeze(today)


def _freeze_end():
    try:
        import brain_rounds as BR
        return BR.FREEZE_END
    except Exception:
        return '2026-12-21'


def _in_freeze(today):
    """동결 기간(시작~끝, 둘 다 포함). 12/20 석스님 지시로 끝 = 2026-12-21(D-hq-2026-12-20-동결해제) — 12/22부터 매일 승격·감쇠 판정 정상."""
    return _round_days()[0] <= today <= _freeze_end()


def _month_cap(doc, today, write=True):
    """닫힌 달마다 한 번: 새 문 시도 수·통과 수·통과율을 감시용으로만 적는다. 강등하지 않는다(→ 늘 []).
    옛 '통과 ≤ 시도×0.10이면 그 달 통과분 강등' 줄은 12/13 GPT 검토 결정 3으로 지움 — 실제 통과율과 무작위 자료의 거짓 통과율이
    섞였고, 낮은 통과율을 벌했다. 거짓 통과는 M5(gate.py, 조정에 안 쓴 씨앗)로만 잰다. doc은 옛 호출 모양을 지키려고 받기만 함."""
    tm = L.load_json(P['trials_month'], {}) or {}
    tm.setdefault('months', {})
    rows = [t for t in _jl(P['trials']) if t.get('gate') and t.get('verdict') in ('통과', '탈락')]
    by = {}
    for t in rows:
        m = (t.get('at') or '')[:7]
        b = by.setdefault(m, {'tries': 0, 'pass': 0})
        b['tries'] += 1
        b['pass'] += t['verdict'] == '통과'
    cur = today[:7]
    for m, b in sorted(by.items()):
        rec = tm['months'].setdefault(m, {})
        rec.update(b)
        rec['rate'] = round(b['pass'] / b['tries'], 4) if b['tries'] else None
        rec.pop('demote', None)
        rec['closed'] = m < cur
    tm['_설명'] = ('새 빠른 트랙 문 달별 시도·통과 수·통과율(값 없음) — 감시만, 강등 없음(12/13 GPT 검토 결정 3). '
                  '거짓 통과는 M5(core/thesis/gate.py m5, 문턱 조정에 안 쓴 씨앗). core/thesis/memory.py')
    tm['updated'] = today
    if write:
        _wj(P['trials_month'], tm)
    return []


def _want(ln):
    w = (-1 if L.trig_dir(ln.get('trigger')) == '내림' else 1) * (1 if ln.get('sign', '+') == '+' else -1)
    return -w if ln['id'] in getattr(L, 'INVERT', set()) else w


def _p0(spec, lag, want, today, years=2):
    """같은 기간 무조건 같은 방향일 비율 — 지난 2년, 7일 간격 시작점에서 lag 뒤 대상 움직임."""
    t = dt.date.fromisoformat(today)
    d = t - dt.timedelta(days=365 * years)
    n = k = 0
    while d + dt.timedelta(days=lag) <= t:
        try:
            mv = L.target_move(spec, d.isoformat(), (d + dt.timedelta(days=lag)).isoformat())
        except Exception:
            mv = None
        if mv is not None and mv != 0:
            n += 1
            k += (mv > 0) == (want > 0)
        d += dt.timedelta(days=7)
    return (k / n) if n >= 20 else 0.5


def _episode_step(ln, st, e, today):
    """켜짐 since가 새로 보이면 에피소드 열고, since+lag가 지난 것마다 한 번씩 채점. → [적중 True/실패 False …](채점 없으면 []).
    12/21 고침(점선면 넘김 버그 ②, 아스트라 지적): 열린 사건을 하나(open)만 두어 만기 전에 다시 켜지면 앞 사건을 덮어썼다 →
    열린 사건 목록(opens)으로 모두 채점. 옛 칸 open은 읽어서 opens로 옮김. 바꾼 날은 core/thesis/CHANGES.md."""
    ep = e.setdefault('ep', {'hit': 0, 'miss': 0, 'p0s': []})
    opens = ep.setdefault('opens', [])
    if ep.get('open'):
        if ep['open'] not in opens:
            opens.append(ep['open'])
        ep['open'] = None
    done = ep.setdefault('scored_all', [ep['scored']] if ep.get('scored') else [])
    since = st.get('since') if st.get('state') == L.ON else None
    if since and since not in opens and since not in done:
        opens.append(since)
    opens.sort()
    lag = min(L.lag_days(ln.get('lag')), L.MAX_LAG_D)
    spec = L.TARGET.get(ln['id']) or ('chg', ln.get('to'))
    want = _want(ln)
    res = []
    for op in list(opens):
        end = (dt.date.fromisoformat(op) + dt.timedelta(days=lag)).isoformat()
        if end > today:
            continue
        try:
            mv = L.target_move(spec, op, end)
        except Exception:
            mv = None
        opens.remove(op)
        ep['scored'] = op
        done.append(op)
        if mv is None or mv == 0:
            ep['nodata'] = ep.get('nodata', 0) + 1
            continue
        hit = (mv > 0) == (want > 0)
        G.episode(e, hit, _p0(spec, lag, want, op), day=today)
        log('에피소드', day=today, line=ln['id'], hit=hit, lo=e['lo'], beta=e['beta']['verdict'], opened=op)
        res.append(hit)
    ep['scored_all'] = done[-30:]
    ep.pop('open', None)
    return res


def _shadow_state(ln, e, today):
    """그림자 고리의 켜짐 상태(lines.py는 그림자를 채점하지 않음) — 고리 trigger를 그날 값으로 보고 켜진 날(since)을 이어 적는다.
    12/21 고침(버그 ③ 통계 고리 38%): 통계 쌍 π0 0.03 + 증거 한 번(BF 상한 20)으로는 σ(s) 최대 약 0.38이라 공식 문(σ≥0.5)이 닫혀 있었다.
    증거는 2년 창이 겹쳐 다시 더할 수 없으니, 그림자 6주 동안 실제로 켜졌다 lag 지나 맞힌 에피소드로만 s를 올린다(문턱·π0는 그대로)."""
    sh = e.setdefault('shadow_st', {'state': L.OFF, 'since': None})
    trig = ln.get('trigger')
    if not trig:
        return sh
    try:
        ok, _ = L.eval_trigger(trig, today)
    except Exception:
        ok = None
    if ok is True:
        if sh.get('state') != L.ON:
            sh.update(state=L.ON, since=today)
    elif ok is False:
        sh.update(state=L.OFF, since=None)
    sh['asof'] = today
    return sh


def _late_14d(today):
    """선점 채점(비공개 L/digest/preempt.jsonl)의 '늦음' 중 지난 14일 안 t_sel — 장부가 없으면 None."""
    root = os.environ.get('LEDGER_DIR')
    if not root:
        return None
    lo = (dt.date.fromisoformat(today) - dt.timedelta(days=G.LATE_DAYS)).isoformat()
    n = 0
    for r in _jl(os.path.join(root, 'digest', 'preempt.jsonl')):
        if r.get('verdict') == '늦음' and lo <= str(r.get('t_sel') or r.get('day') or '')[:10] <= today:
            n += 1
    return n


def replay(today=None, write=True):
    """밤 재생 + 기전 기다림 정리 + 재공고화 + 장기 보관. → 요약 dict"""
    today = today or today_s()
    buf = load_short()
    doc = L.load_json(L.LINES, {})
    pend = L.load_json(P['pending'], {}).get('pending') or []
    lg = load_long()
    out = {'tested': [], 'passed': [], 'failed': [], 'promoted': [], 'shadowed': [], 'dropped_pending': [], 'reconsolidated': [],
           'archived': [], 'episodes': [], 'demoted': [], 'retested': []}
    existing = {(ln.get('from'), ln.get('to')) for ln in doc.get('lines') or []}
    # 1) 문턱 넘은 흔적 시험
    for tr in buf:
        if not ready(tr):
            continue
        if (tr['a'], tr['b']) in existing or (tr['b'], tr['a']) in existing:
            tr['tested_on'] = today
            tr['test'] = '이미 고리'
            continue
        v, why, dirn, lag, sign, combos = fast_test(tr['a'], tr['b'], today, write=write)
        if (v == '통과' and SINGLE_SRC_FORMAL and len({x for _, x in tr.get('hits') or []}) < 2
                and not (isinstance(combos, dict) and combos.get('formal_p_ok'))):
            v, why = '탈락', why + ' · 출처 한 갈래는 공식 문턱(p≤0.05)까지(12/20)'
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
                             'sources': sorted({x for _, x in tr['hits']}), 'test': why,
                             'gate': {'p': combos.get('p'), 'formal_p_ok': bool(combos.get('formal_p_ok')), 'month': today[:7],
                                      'data_start': combos.get('_start')}}}
            doc.setdefault('lines', []).append(ln)
            existing.add((x, y))
            pend.append({'id': lid, 'from': x, 'to': y, 'sign': sign, 'lag': ln['lag'], 'born': today, 'test': why,
                         'ask': '기전 한 줄(why)·맞수 한 줄(rival)을 lines.json 이 고리에 — 못 쓰면 비워 둠(올리지 않음)'})
            lg['lines'][lid] = dict(_lo_init(x, y, sign, tr, doc), s=tr['s'], since=today, origin='memory')
            G.add_evidence(lg['lines'][lid], combos.get('p'), today, combos.get('_start') or today, today)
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
            ln.setdefault('shadow_since', today)     # 새 문 2단계: 기전·맞수 한 줄까지 = 그림자. 공식은 아래 2-1)
            out['shadowed'].append(p['id'])
            log('그림자 확인', day=today, line=p['id'])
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
    # 2-1) 그림자 → 공식: 가족 p ≤ 0.05 & σ(s) ≥ 0.5 & 그림자 6주 & 강등 아님 — 동결 중엔 회차 판정일에만
    for ln in doc.get('lines') or []:
        if ln.get('origin') != 'memory' or ln.get('state') != '그림자' or not ln.get('shadow_since') or ln.get('demoted'):
            continue
        e = lg['lines'].get(ln['id']) or {}
        g = (ln.get('memory') or {}).get('gate') or {}
        ok = (g.get('formal_p_ok') and e.get('lo') is not None and G.sigmoid(e['lo']) >= 0.5
              and _days(ln['shadow_since'], today) >= G.SHADOW_WEEKS * 7)
        if ok and _promote_ok(today):
            ln.pop('state', None)
            ln['promoted'] = today
            out['promoted'].append(ln['id'])
            log('굳음', day=today, line=ln['id'], lo=e.get('lo'))
        elif ok and not ln.get('formal_wait'):
            ln['formal_wait'] = today               # 문은 넘음 — 다음 회차 판정일에 올림
    # 2-2) 달마다: 시도·통과 수는 감시만(강등 줄은 12/13 결정 3으로 지움)
    out['demoted'] = _month_cap(doc, today, write)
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
    # 3-2) 재시험 소비(12/21 고침 — 버그 ④ retest.jsonl을 읽는 코드가 없어 틀린 고리가 다시 시험되지 않았다)
    out['retested'] = _retest(doc, today, write)
    # 3-1) 로그오즈 강도·에피소드(켜짐 → lag 지남 1회 = 1건) · Beta 판정 · CUSUM
    errs = []
    for ln in doc.get('lines') or []:
        if ln.get('state') == '그림자':
            continue
        e = lg['lines'].get(ln['id'])
        if e is None:
            continue
        if 'lo' not in e:
            e.update(_lo_init(ln.get('from'), ln.get('to'), ln.get('sign'), None, doc, hand=ln.get('origin', 'hand') != 'memory'))
        for r in _episode_step(ln, stt.get(ln['id']) or {}, e, today):
            errs.append(0 if r else 1)
            out['episodes'].append([ln['id'], r])
    # 3-1') 그림자 고리도 켜짐 → lag 지남 에피소드로 강도를 얻는다(12/21 버그 ③) — 국면 CUSUM(errs)에는 넣지 않음
    for ln in doc.get('lines') or []:
        if ln.get('state') != '그림자' or not ln.get('shadow_since') or ln.get('origin') != 'memory':
            continue
        e = lg['lines'].get(ln['id'])
        if e is None or 'lo' not in e:
            continue
        for r in _episode_step(ln, _shadow_state(ln, e, today), e, today):
            out['episodes'].append([ln['id'], r, '그림자'])
    rg = L.load_json(P['regime'], {}) or {}
    G.cusum(rg, errs, today)
    G.regime(rg, today, _late_14d(today))
    rg['_설명'] = ('국면 깃발(final.md 3-5) — 고리 예측 오차 CUSUM S=max(0,S+e−0.5)>4 또는 선점 채점 늦음 2주 5건 초과면 4주 켜짐. '
                  '켜지면 조용한 후보 20→30자리(triage)·기억 τ 절반(memory)·L_src 30% 사전값 쪽(importance). 값 없음.')
    out['regime'] = bool(rg.get('flag'))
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
        _wj(P['regime'], rg)
        if out['passed'] or out['promoted'] or out['dropped_pending'] or out['archived'] or any(x.get('origin') == 'memory' for x in doc.get('lines') or []):
            doc['updated'] = now_kst().strftime('%Y-%m-%d %H:%M')
            _wj(L.LINES, doc)
    return out


RETEST_MAX = 3          # 밤마다 재시험 상한(대리 500 시험이라 무거움)
RETEST_WAIT_D = 7       # 고쳐 쓴 뒤 일주일은 그대로 둠(같은 자료로 곧바로 다시 보지 않게)


def _retest(doc, today, write=True):
    """retest.jsonl의 안 다룬 줄(at·line)을 하루 RETEST_MAX건까지 새 문(fast_test)으로 다시 본다. 사전등록 범위: 같은 쌍·같은 방향,
    시차는 원래 칸과 앞뒤 한 칸(1·4·8주 중)만 받아들임. 결과는 retest_done.jsonl. 기억 고리(origin memory)는 통과 시 시차를 고치고
    '고쳐 쓰기'를 풂, 탈락이면 그대로 둠(장기 강도는 이미 깎였고 0 아래면 4)에서 보관). 사람이 쓴 고리는 결과만 적음(전략실 판단)."""
    done = {(r.get('at'), r.get('line')) for r in _jl(P['retest_done'])}
    lines = {ln['id']: ln for ln in doc.get('lines') or []}
    slots = [5, 20, 40]
    res = []
    for it in _jl(P['retest']):
        if len(res) >= RETEST_MAX:
            break
        k = (it.get('at'), it.get('line'))
        if k in done or not it.get('at') or _days(it['at'], today) < RETEST_WAIT_D:
            continue
        ln = lines.get(it.get('line'))
        row = {'at': it['at'], 'line': it.get('line'), 'done': today}
        if ln is None:
            row.update(verdict='고리 없음')
        else:
            v, why, dirn, lag, sign, _ = fast_test(ln.get('from'), ln.get('to'), today, kind='retest', write=write)
            old = min(slots, key=lambda x: abs(x - L.lag_days(ln.get('lag')) * 5 / 7))
            ok = (v == '통과' and dirn == (ln.get('from'), ln.get('to')) and (sign or '+') == ln.get('sign', '+')
                  and lag in slots and abs(slots.index(lag) - slots.index(old)) <= 1)
            row.update(verdict=('통과' if ok else '탈락' if v in ('통과', '탈락') else v), why=(why or '')[:160],
                       lag=_lag_text(lag) if lag else None, old_lag=ln.get('lag'))
            if ok and ln.get('origin') == 'memory':
                ln['lag'] = _lag_text(lag)
                if ln.get('state') == '고쳐 쓰기':
                    ln.pop('state', None)
                ln['retest'] = {'at': today, 'verdict': '통과', 'lag': ln['lag']}
            elif ln.get('origin') == 'memory':
                ln['retest'] = {'at': today, 'verdict': row['verdict']}
        res.append(row)
        log('재시험', day=today, line=row['line'], verdict=row['verdict'])
        if write:
            _ajl(P['retest_done'], row)
    return res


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


def _drop_rc(name):
    """읽은 계열을 기억에서 놓음(lines._RC + numfill._CACHE) — 풀 전체를 훑는 곳(놓침 역탐색·점검)만."""
    n = L.ALIAS.get(name, name)
    L._RC.pop(n, None)
    nf = sys.modules.get('numfill')
    if nf is not None:
        for k in [k for k in getattr(nf, '_CACHE', {}) if k and k[0] == n]:
            nf._CACHE.pop(k, None)


def universe(limit=1500):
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
    # 12/20: 시세 풀(prices.pool_dir()/bars)도 '풀 전체' — 옛 판은 지표 장부(series)만 봐서 px 계열이 하나도 없었음(탐색 몫·놓침 역탐색이 비던 까닭)
    try:
        import prices
        pd_ = prices.pool_dir()
        bars = sorted(glob.glob(os.path.join(pd_, 'bars', '*.csv'))) if pd_ else []
    except Exception:
        bars = []
    for f in bars:
        sym = os.path.basename(f)[:-4].replace('_', '^').replace('~', '=')
        if sym and not sym.startswith('.'):
            out.append(f'px:{sym}')
    # 12/20 밤(아스트라·네온 점검): 지표를 먼저 담고 [:limit]로 자르면 krx 1,393개가 px를 통째로 밀어냄(diag px 0).
    # 출처별로 돌아가며 한 개씩 담아(라운드 로빈) 작은 출처는 전부, 큰 출처(krx·px)는 남은 자리를 나눠 갖게 한다.
    by = {}
    for n in out:
        by.setdefault(n.split(':', 1)[0], []).append(n)
    fair, i = [], 0
    while len(fair) < limit and any(i < len(v) for v in by.values()):
        for k in sorted(by):
            if i < len(by[k]) and len(fair) < limit:
                fair.append(by[k][i])
        i += 1
    return fair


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
    uni = [x for x in universe() if x.startswith('px:')] or universe()   # 12/21: 시세에서만 뽑음 — 섞인 풀(px 1/3)에서는 30번 중 둘 다 일 자료인 쌍이 3쌍 남짓이라 늘 0(서버 diag 12/21)
    if len(uni) < 4:
        return []
    inside = {x for v in groups().values() for x in v}
    buf = load_short()
    seen = {t['key'] for t in buf} | set(_archived())
    rnd = random.Random(f'explore-{today}')
    out = []
    # 12/20: 이미 버퍼에 든 탐색 몫 흔적은 날마다 다시 잼 — 옛 판은 본 쌍을 다시 안 뽑아 하루짜리로 늘 잊힘(강화 길 없음)
    for t in buf:
        if t.get('explore'):
            sg = _comove_sign(t['a'], t['b'], today)
            if sg:
                out.append((t['a'], t['b'], 'explore', {'sign': sg, 'note': '판 밖 무작위 쌍(탐색 몫) 다시 잼'}))
    new = 0
    for _ in range(tries):
        a, b = rnd.sample(uni, 2)
        if (a in inside and b in inside) or key_of(a, b, False) in seen:
            continue
        sg = _comove_sign(a, b, today)
        if sg:
            out.append((a, b, 'explore', {'sign': sg, 'note': '판 밖 무작위 쌍(탐색 몫)'}))
            new += 1
            if new >= EXPLORE_MAX:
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


def _covered(target, day, dirn=None):
    """(고리만, 고리 또는 흔적) — 그날 앞에 켜져 있던 고리·버퍼 흔적이 그 움직임에 닿아 있었나.
    12/21 고침(점선면 넘김 버그 ①·제미나이 B-03): ① 고리는 기대 방향(_want)이 실제 움직임(dirn '+'/'-')과 같을 때만 포착
    ② SPY·보유처럼 축 표가 없던 대상이 '아무 켜진 고리'로 포착되던 것 → TARGET_AXES(SPY = ai·semi·cyber), 없으면 대상 그 자체만
    ③ 여러 축(SMH = semi·ai)에서 집합 첫 원소 하나만 보던 비결정성 → 축 모두의 대표 계열. 흔적은 방향이 없어 축만 본다."""
    doc = L.load_json(L.LINES, {})
    st = L.load_json(L.STATUS, {}).get('lines') or {}
    fr = doc.get('frames') or {}
    ax = set(TARGET_AXES.get(target) or ())
    want_dir = 1 if dirn == '+' else -1 if dirn == '-' else 0
    by_line = False
    for ln in doc.get('lines') or []:
        s = st.get(ln['id']) or {}
        if s.get('state') != L.ON or (s.get('since') or '9') > day:
            continue
        fax = set((fr.get(ln.get('frame')) or {}).get('axis') or []) | ({'kr'} if ln.get('frame') == 'F-kr-flow' else set())
        if not (ln.get('to') == target or (ax & fax)):
            continue
        if want_dir and _want(ln) != want_dir:
            continue
        by_line = True
        break
    reps = {x for a in sorted(ax) for x in AXIS_REP.get(a, [])}
    by_trace = any(target in (t['a'], t['b']) or (reps & {t['a'], t['b']})
                   for t in load_short() if t.get('born', '9') <= day)
    return by_line, by_line or by_trace


SLOW_PCTL, SLOW_YEARS_OBS, DD_CUT, DD_PEAK_OBS = 0.05, 756, -0.15, 252
FAST5_Z = 3.0
CAUSES = ('수집 누락', '묶음 오류', '점수 탈락', '인출 실패', '지면 미반영', '사전 관측 없음')
TARGET_AXES = {'px:SMH': {'semi', 'ai'}, 'px:QQQ': {'ai'}, 'px:CIBR': {'cyber'}, 'kospi': {'kr'}, 'px:SPY': {'ai', 'semi', 'cyber'}}


def _slow_events(rows, k):
    """그날 느린 사건 종류(첫날만): 20·60일 수익이 3년 하위 5%로 들어감, 252일 고점 대비 −15%를 처음 넘음."""
    out = []
    vals = [v for _, v in rows]
    for n, kind in ((20, 'slow20'), (60, 'slow60')):
        if k - n - 1 < 0 or k < 252:
            continue
        hist = [vals[i] / vals[i - n] - 1 for i in range(max(n, k - SLOW_YEARS_OBS), k) if vals[i - n]]
        if len(hist) < 200:
            continue
        hs = sorted(hist)
        cut = hs[int(SLOW_PCTL * (len(hs) - 1))]
        now = vals[k] / vals[k - n] - 1 if vals[k - n] else None
        prev = vals[k - 1] / vals[k - 1 - n] - 1 if vals[k - 1 - n] else None
        if now is not None and prev is not None and now <= cut < prev:
            out.append(kind)
    if k >= 2:
        pk = max(vals[max(0, k - DD_PEAK_OBS):k + 1])
        pk1 = max(vals[max(0, k - 1 - DD_PEAK_OBS):k])
        if pk and pk1 and vals[k] / pk - 1 <= DD_CUT < vals[k - 1] / pk1 - 1:
            out.append('dd15')
    return out


def _fast5(rows, bench, k):
    """5일 잔차(지수 대비) |z| ≥ 3 — 체계 성적표의 '빠른 사건'(final.md 3-5)."""
    if k < 260:
        return None
    bm = dict(bench or [])

    def res(i):
        d0, d1 = rows[i - 5][0], rows[i][0]
        r = rows[i][1] / rows[i - 5][1] - 1 if rows[i - 5][1] else None
        if r is None:
            return None
        if bm and d0 in bm and d1 in bm and bm[d0]:
            r -= bm[d1] / bm[d0] - 1
        return r
    hist = [x for x in (res(i) for i in range(max(5, k - 252), k - 4)) if x is not None]
    v = res(k)
    z = _z(hist, v) if v is not None else None
    return z if z is not None and abs(z) >= FAST5_Z else None


def _cards_before(target, day, window_d):
    """사건 전 window_d일 안의 관련 카드(비공개 장부 — 서버에서만). 사건 뒤 카드는 보지 않는다(적중 소급 금지). → (카드들, 사건 줄 수) | None"""
    if not os.environ.get('LEDGER_DIR'):
        return None
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
        import digest as DG
    except Exception:
        return None
    syms = set()
    if target.startswith('px:'):
        syms.add(target[3:])
    for ax in TARGET_AXES.get(target, set()):
        syms.update(x[3:] for x in AXIS_REP.get(ax, []) if x.startswith('px:'))
    d0 = (dt.date.fromisoformat(day) - dt.timedelta(days=window_d)).isoformat()
    try:
        cards = [c for c in DG.get_cards(since=d0, until=day, syms=syms or None) if str(c.get('made_at', ''))[:10] < day]
    except Exception:
        return None
    nev = None
    try:
        import ledger as LG
        nev = len(LG.get_events(kinds=['news', 'x', 'telegram', 'hankyung'], syms=sorted(syms), since=d0, until=day) or [])
    except Exception:
        pass
    return cards, nev


def _on_paper(ids, since, until):
    hit = set()
    for f in sorted(glob.glob(os.path.join(HUB, 'core', 'brief', 'editions', '2*.json'))):
        d = os.path.basename(f)[:10]
        if not (since <= d <= until):
            continue
        try:
            ed = json.load(open(f, encoding='utf-8'))
        except (OSError, ValueError):
            continue
        for h in (ed.get('front') or {}).get('hot') or []:
            hit.update(set(h.get('cards') or []) & ids)
            hit.update(set(h.get('recall') or []) & ids)
    return hit


def _imp_top20(c):
    """카드에 붙은 imp(있으면)로 그날 코드 I 상위 20 안이었나 — imp.json은 장부(서버)."""
    root = os.environ.get('LEDGER_DIR')
    d = str(c.get('made_at', ''))[:10]
    if not root or not d:
        return None
    try:
        doc = json.load(open(os.path.join(root, 'digest', 'day', d, 'imp.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return None
    cs = doc.get('cards') or {}
    top = sorted(((k, v.get('I')) for k, v in cs.items() if v.get('I') is not None), key=lambda kv: -kv[1])[:20]
    keys = {k for k, _ in top}
    return (c.get('id') in keys) or (c.get('event_id') in keys)


def miss_cause(target, day, slow=False, leaders=None):
    """원인 6종 중 하나(final.md 3-6) — 코드 규칙(사전등록):
    카드 없음: 사건 줄 있으면 '묶음 오류', 앞선 계열(역탐색)만 있으면 '수집 누락', 둘 다 없으면 '사전 관측 없음'.
    카드 있음: 지면(핫이슈·recall)에 실렸으면 None(지면은 봄), 코드 I 상위 20이었는데 안 실림 '지면 미반영',
              카드가 창 앞쪽(최근 14일 밖)에만 있음 '인출 실패', 그 밖 '점수 탈락'."""
    win = 91 if slow else 28
    got = _cards_before(target, day, win)
    if got is None:
        return {'cause': None, 'why': '장부 없음(서버에서만 판정)'}
    cards, nev = got
    if not cards:
        if nev:
            return {'cause': '묶음 오류', 'cards': 0, 'events': nev}
        return {'cause': '수집 누락' if leaders else '사전 관측 없음', 'cards': 0, 'events': nev}
    ids = {c.get('id') for c in cards} | {c.get('event_id') for c in cards}
    ids.discard(None)
    d0 = (dt.date.fromisoformat(day) - dt.timedelta(days=win)).isoformat()
    seen = _on_paper(ids, d0, day)
    if seen:
        return {'cause': None, 'cards': len(cards), 'on_paper': len(seen)}
    if any(_imp_top20(c) for c in cards):
        return {'cause': '지면 미반영', 'cards': len(cards)}
    recent = (dt.date.fromisoformat(day) - dt.timedelta(days=14)).isoformat()
    if not any(str(c.get('made_at', ''))[:10] >= recent for c in cards):
        return {'cause': '인출 실패', 'cards': len(cards)}
    return {'cause': '점수 탈락', 'cards': len(cards)}


def misses(today=None, write=True, lookback=3):
    """지수·세 축 ETF(+보유)가 |z|≥2로 움직인 날 → 미리 본 고리·흔적이 없었으면 '놓침' → 앞 1~8주 먼저 움직인 계열을 풀 전체에서 찾아 흔적으로.
    더해(뇌 로직 7, final.md 3-5·3-6): 5일 잔차 |z|≥3(fast5)·느린 사건(slow20·slow60·dd15)도 적고, 사건 전 카드(빠른 28일·느린 13주)로 원인 6종."""
    today = today or today_s()
    # 12/21 고침(제미나이 B-02): 보유는 'hold'로 가려 적으므로 원 티커로 찾으면 매번 다시 적혔다 → 보유는 (날, 'hold', 종류, 방향)으로 찾음.
    # 같은 날 같은 방향으로 움직인 보유가 둘이면 하나만 남음(공개 허브에 종목을 쓰지 않는 대가 — 그날 묶음 한 줄)
    done = {(m['day'], m['target'], m.get('kind', 'fast')) for m in _jl(P['misses'])}
    done |= {(m['day'], 'hold', m.get('kind', 'fast'), m.get('dir')) for m in _jl(P['misses']) if m.get('target') == 'hold'}
    uni = None
    res = []
    hold_set = _hold_syms()
    bench = None
    for tg in BIG_TARGETS + sorted(hold_set):
        r = _daily(tg, today)
        if not r:
            continue
        hold = tg in hold_set
        ch = _chg_series(r, tg)
        for k in range(max(60, len(ch) - lookback), len(ch)):
            day = ch[k][0]
            z = _z_last(ch, k)
            kinds = []
            if z is not None and abs(z) >= BIG_Z:
                kinds.append(('fast', z))
            ki = k + 1                       # rows 자리(변화 계열은 하루 밀림)
            if not L.is_diff(tg):
                if bench is None:
                    bench = _daily('px:SPY', today) or []
                z5 = _fast5(r, bench if tg != 'px:SPY' else None, ki)
                if z5 is not None:
                    kinds.append(('fast5', z5))
                for sk in _slow_events(r, ki):
                    kinds.append((sk, -1.0))
            for kind, zz in kinds:
                if (day, tg, kind) in done or (kind == 'fast' and (day, tg, 'fast') in done):
                    continue
                if hold and (day, 'hold', kind, '+' if zz > 0 else '-') in done:
                    continue
                by_line, by_any = _covered(tg, day, '+' if zz > 0 else '-')
                row = {'day': day, 'target': 'hold' if hold else tg, 'dir': '+' if zz > 0 else '-', 'covered_lines': by_line,
                       'covered': by_any, 'leaders': [], 'wrong_forget': False}
                if kind != 'fast':
                    row['kind'] = kind
                if kind == 'fast' and not by_any:
                    uni = uni if uni is not None else universe()
                    keep_rc = set(BIG_TARGETS) | {x for v in groups().values() for x in v}
                    cands = []
                    for name in uni:
                        if name == tg:
                            continue
                        rr = _daily(name, day)
                        if name not in keep_rc:
                            _drop_rc(name)   # 12/20 풀 전체(1,500)를 다 붙들지 않게 — 작은 자리(100MB) 안
                        if len(rr) < 120:
                            continue
                        c20 = _chg_n(rr, name, 20)
                        best = None
                        for back in range(MISS_BACK[0], MISS_BACK[1] + 1, 5):
                            j = len(c20) - 1 - back
                            if j < 60:
                                break
                            zb = _z([v for _, v in c20[max(0, j - 252):j]], c20[j][1])
                            if zb is not None and abs(zb) >= BIG_Z and (best is None or abs(zb) > abs(best[1])):
                                best = (back, zb)
                        if best:
                            cands.append((abs(best[1]), name, best[0], '+' if (best[1] > 0) == (zz > 0) else '-'))
                    cands.sort(reverse=True)
                    arc_a = {a['a'] for a in _jl(P['archive']) if a.get('b') == tg}
                    for _, name, back, sg in cands[:3]:
                        row['leaders'].append(name)
                        if write and not hold:
                            add(name, tg, 'miss', day=today, lag=f'{back}관측', sign=sg, note=f'{day} 큰 움직임 놓침 — 역탐색')
                    row['wrong_forget'] = bool(arc_a & set(row['leaders']))
                if not by_any and not hold:
                    mc = miss_cause(tg, day, slow=kind.startswith(('slow', 'dd')), leaders=row['leaders'])
                    if mc.get('cause') or mc.get('why'):
                        row['cause'] = mc.get('cause')
                    if mc.get('on_paper'):
                        row['paper_saw'] = True
                done.add((day, tg, kind))
                if hold:
                    done.add((day, 'hold', kind, row['dir']))
                res.append(row)
                if write:
                    _ajl(P['misses'], row)
    return res


# ── 7-1 놓침 처리 (석스님 결정 D-hq-2026-12-09-4 9절 3) ──
SEOKONOMY_CAND = os.path.join(HUB, 'core', 'seokonomy', 'indepth_candidates')
REVIEW_OBS = 3            # 사건 뒤 3거래일이 지나야 남은 몫을 잼
REVIEW_MAX_D = 10         # 사건 뒤 10일 안에 판정(그 뒤엔 이미 후행)
AX_RANK = {'멀음': 0, '근처': 1, '닿음': 2}


def status_snapshot(today=None, write=True):
    """논리 카드 지표 상태(공개 status.json — 이름·상태만)를 하루 한 줄 쌓음 — '깨짐 조건까지 거리 바뀜' 판정용."""
    today = today or today_s()
    st = L.load_json(os.path.join(HERE, 'status.json'), {}) or {}
    snap = {}
    for ax, a in (st.get('axes') or {}).items():
        for ind in a.get('indicators') or []:
            snap[f'{ax}.{ind.get("id")}'] = ind.get('status')
    rows = _jl(P['status_hist'])
    if rows and rows[-1].get('day') == today:
        return rows[-1]
    row = {'day': today, 'ind': snap}
    if write and snap:
        _ajl(P['status_hist'], row)
    return row


def _remain(target, day, today, sign):
    """남은 몫 R = 사건 뒤 움직임 ÷ (사건 20관측 전부터 지금까지 움직임) — 지수 대비(SPY 자신은 그대로). 3관측 전엔 None."""
    r = L.rows_of(target, today)
    if not r:
        return None
    idx = next((i for i, (d, _) in enumerate(r) if d >= day), None)
    if idx is None or idx < 20 or len(r) - 1 - idx < REVIEW_OBS:
        return None
    b = dict(L.rows_of('px:SPY', today)) if target != 'px:SPY' and not L.is_diff(target) else {}
    diff = L.is_diff(target)

    def mv(i0, i1):
        v0, v1 = r[i0][1], r[i1][1]
        x = (v1 - v0) if diff else ((v1 / v0 - 1) if v0 else None)
        if x is None:
            return None
        d0, d1 = r[i0][0], r[i1][0]
        if b and d0 in b and d1 in b and b[d0]:
            x -= b[d1] / b[d0] - 1
        return x
    tot, aft = mv(idx - 20, len(r) - 1), mv(idx, len(r) - 1)
    if tot is None or aft is None or not tot:
        return None
    sg = 1 if sign == '+' else -1
    if tot * sg <= 0:
        return 0.0
    return round(aft / tot, 3)


def _lines_changed(target, day, today):
    """그 사건에 닿는 판의 고리가 사건 뒤 상태를 바꿈(lines_status since ≥ 사건일) & 판이 아직 판가름 전(접힘·버림 아님)."""
    doc = L.load_json(L.LINES, {})
    st = L.load_json(L.STATUS, {}).get('lines') or {}
    fr = doc.get('frames') or {}
    ax = TARGET_AXES.get(target, set())
    out = []
    for ln in doc.get('lines') or []:
        f = fr.get(ln.get('frame')) or {}
        if f.get('state') in ('버림', '판가름', '닫힘'):
            continue
        fax = set(f.get('axis') or []) | ({'kr'} if ln.get('frame') == 'F-kr-flow' else set())
        if not (ln.get('to') == target or (ax & fax)):
            continue
        s = st.get(ln['id']) or {}
        if s.get('state') in (L.ON, L.OFF) and day <= (s.get('since') or '') <= today:
            out.append(ln['id'])
    return out


def _dist_changed(target, day, today):
    """논리 카드 지표 상태(멀음·근처·닿음)가 사건 전 날과 지금 사이 바뀜 — 그 사건 축만."""
    rows = _jl(P['status_hist'])
    before = [r for r in rows if r['day'] < day]
    now = [r for r in rows if r['day'] <= today]
    if not before or not now:
        return []
    a, b = before[-1]['ind'], now[-1]['ind']
    ax = TARGET_AXES.get(target, set())
    return [k for k in b if k.split('.')[0] in ax and a.get(k) != b.get(k) and a.get(k) in AX_RANK and b.get(k) in AX_RANK]


def _sat_of(day):
    d = dt.date.fromisoformat(day)
    return (d + dt.timedelta(days=(5 - d.weekday()) % 7)).isoformat()


def miss_review(today=None, write=True):
    """놓침마다 '지금 알려도 의미 있나'(사전등록 셋 중 하나): ① 남은 몫 R ≥ 0.5 ② 닿는 판이 판가름 전이고 고리 상태를 바꿈
    ③ 논리 카드 깨짐 조건까지 거리(지표 상태)가 바뀜. 참 → core/seokonomy/indepth_candidates/<토>.json 1순위 한 줄, 거짓 → 내부 보관만.
    보유 대상(hold)은 공개 파일에 쓰지 않는다. 카드 원문 없음 — 날짜·대상·숫자만."""
    today = today or today_s()
    rv = L.load_json(P['miss_review'], {}) or {}
    items = rv.setdefault('items', {})
    lo = (dt.date.fromisoformat(today) - dt.timedelta(days=REVIEW_MAX_D)).isoformat()
    wrote = []
    for m in _jl(P['misses']):
        if m.get('covered') or m.get('target') == 'hold' or m['day'] < lo or m.get('paper_saw'):
            continue
        kind = m.get('kind', 'fast')
        key = f"{m['day']}|{m['target']}|{kind}"
        if (items.get(key) or {}).get('meaningful') is not None:
            continue
        R = _remain(m['target'], m['day'], today, m.get('dir', '+'))
        lc = _lines_changed(m['target'], m['day'], today)
        dc = _dist_changed(m['target'], m['day'], today)
        why = []
        if R is not None and R >= 0.5:
            why.append(f'R={R}')
        if lc:
            why.append('고리 상태 바뀜 ' + ','.join(lc))
        if dc:
            why.append('지표 거리 바뀜 ' + ','.join(dc))
        rec = {'day': m['day'], 'target': m['target'], 'kind': kind, 'dir': m.get('dir'), 'cause': m.get('cause'),
               'R': R, 'lines': lc, 'dist': dc, 'checked': today}
        if why:
            rec['meaningful'] = True
            rec['why'] = why
            sat = _sat_of(today)
            rec['seokonomy'] = sat
            if write:
                p = os.path.join(SEOKONOMY_CAND, f'{sat}.json')
                doc = L.load_json(p, {}) or {}
                doc['_설명'] = ('석코노미 그 주 인뎁스 후보 1순위 — 지금 알려도 의미 있는 놓침(석스님 12/9 결정 D-hq-2026-12-09-4 9절 3). '
                               '새 칸 없이 기존 인뎁스 글 안에서 다룬다. 값·보유·카드 원문 없음. core/thesis/memory.py miss_review')
                doc['sat'] = sat
                its = doc.setdefault('items', [])
                if not any(x.get('id') == key for x in its):
                    its.append({'rank': 1, 'id': key, 'kind': 'miss', 'day': m['day'], 'target': m['target'], 'miss_kind': kind,
                                'dir': m.get('dir'), 'cause': m.get('cause'), 'why': why})
                doc['updated'] = today
                _wj(p, doc)
            wrote.append(key)
        elif R is not None or _days(m['day'], today) >= REVIEW_MAX_D:
            rec['meaningful'] = False          # 이미 후행 — 내부 보관만
        items[key] = rec
    rv['_설명'] = '놓침 의미 판정(7-1) — meaningful 참이면 석코노미 인뎁스 후보 1순위로 넘김, 거짓이면 내부 보관. 값 없음.'
    rv['updated'] = today
    if write:
        _wj(P['miss_review'], rv)
    return wrote


def scorecard(today=None, write=True, start='2026-12-09'):
    """체계 성적 두 줄: ① 큰 움직임 중 미리 켜진 고리·흔적이 있던 비율 ② 놓친 것 중 보관함에 원인이 있던 비율."""
    today = today or today_s()
    lo = (dt.date.fromisoformat(today) - dt.timedelta(weeks=SCORE_WEEKS)).isoformat()
    allm = [m for m in _jl(P['misses']) if m['day'] > lo]
    ms = [m for m in allm if m.get('kind', 'fast') == 'fast']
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
           'wrong_forget': wf, 'wrong_forget_rate': r2, 'decision': dec, 'by_kind': _by_kind(allm)}
    if _in_freeze(today):
        out['decision']['slow_decay_frozen'] = True      # 동결 중 자동 slow_decay 정지(final.md 5절)
    if write:
        prev = (L.load_json(P['scorecard'], {}).get('decision') or {})
        _wj(P['scorecard'], out)
        if dec['slow_decay'] != bool(prev.get('slow_decay')) or dec['off_candidate'] != bool(prev.get('off_candidate')):
            log('체계 성적 판정 바뀜', day=today, decision=dec)
    return out


def _by_kind(rows):
    """사건 종류별(빠른 fast·fast5 / 느린 slow20·slow60·dd15) 놓침률·원인 수 — 값 없음."""
    out = {}
    for m in rows:
        k = m.get('kind', 'fast')
        b = out.setdefault(k, {'n': 0, 'missed': 0, 'cause': {}})
        b['n'] += 1
        if not m.get('covered'):
            b['missed'] += 1
            c = m.get('cause') or '판정 전'
            b['cause'][c] = b['cause'].get(c, 0) + 1
    for b in out.values():
        b['miss_rate'] = round(b['missed'] / b['n'], 3) if b['n'] else None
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
        v, why, dirn, lag, sign, _ = fast_test(a, b, today, kind='full_replay', write=write)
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
    status_snapshot(today)
    ms = misses(today)
    mr = miss_review(today)
    sc = scan(today)
    decay(today)
    rp = replay(today)
    scorecard(today)
    try:                                   # 12/20 공급원 점검표(memory/diag.json) — 실패해도 밤 재생은 그대로
        diag(today, back=3, light=True)   # 12/21: 밤 재생 안에서는 가벼운 판만(12/21 09:07 회차가 15분 시간 초과 — 풀 전체 훑기를 두 번 함)
    except Exception:
        pass
    return {'scan': len([s for s in sc if not s[0].startswith(('같은 날', '건너뜀', '오늘 상한'))]), 'replay': rp, 'big_moves': len(ms),
            'miss_to_seokonomy': mr, 'counts': counts()}


# ── 시험 ──
def selftest():
    import tempfile
    global P, _UNI, REQ_DIR, OUT_DIR, SEOKONOMY_CAND
    assert same_basket('px:NVDA', 'px:SMH') and same_basket('px:SMH', 'px:QQQ') and not same_basket('px:NVDA', 'px:TSM')
    old = dict(P)
    oldL = (L.LINES, L.STATUS, L._FIX)
    tmp = tempfile.mkdtemp()
    P = {k: os.path.join(tmp, os.path.basename(v)) for k, v in old.items()}
    oldR = (REQ_DIR, OUT_DIR)
    REQ_DIR, OUT_DIR = os.path.join(tmp, 'req'), os.path.join(tmp, 'out')
    oldS = SEOKONOMY_CAND
    SEOKONOMY_CAND = os.path.join(tmp, 'cand')
    oldLD = os.environ.pop('LEDGER_DIR', None)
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
        # 12/20 점검 3차 P2 — 놀람 한 번을 사흘 보아도 하루로만 셈, 다른 날 놀람이면 다시 셈
        bf = []
        for dd in ('2025-12-03', '2025-12-04', '2025-12-05'):
            r_ = add('px:SA', 'px:SB', 'surprise', day=dd, ev='2025-12-03', buf=bf, write=False, z=2.5, axis=True)
        assert r_[0] == '같은 날 같은 출처' and r_[1]['hits'] == [['2025-12-03', 'surprise']], r_
        assert add('px:SA', 'px:SB', 'surprise', day='2025-12-08', ev='2025-12-08', buf=bf, write=False)[0] == '강화' and len(bf[0]['hits']) == 2
        # P7 — 국면 깃발은 켜진 날부터 끝나는 날까지만
        rg0 = L.load_json(P['regime'], None)
        _wj(P['regime'], {'flag': True, 'since': '2025-12-10', 'until': '2025-12-20'})
        assert [_slow(x) for x in ('2025-12-09', '2025-12-10', '2025-12-20', '2025-12-21')] == [2 * _slow('2025-12-10')] + [_slow('2025-12-10')] * 2 + [2 * _slow('2025-12-10')]
        _wj(P['regime'], rg0) if rg0 is not None else os.remove(P['regime'])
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
        # 기전 채우면 '그림자 확인'(새 문 2단계 첫 칸) — 바로 공식이 아님
        nl['why'], nl['rival'] = '앞선다', '우연'
        json.dump(doc, open(L.LINES, 'w'))
        rp = replay('2025-12-11')
        assert rp['shadowed'] == ['L-m-1'] and rp['promoted'] == [], rp
        assert json.load(open(L.LINES))['lines'][-1]['state'] == '그림자'
        e = load_long()['lines']['L-m-1']
        assert e['kind'] == 'roots2' and e['ev'] and e['lo'] > e['lo0'], e      # 증거 ln BF가 더해짐
        tl = _jl(P['trials'])
        assert tl and tl[0]['verdict'] == '통과' and tl[0]['old'] in ('통과', '탈락', '표본 부족', '자료 없음'), tl
        # 6주 전엔 공식 아님, 6주 지나 σ(s)≥0.5 & p≤0.05면 공식(동결 전 날짜)
        assert replay('2026-01-10')['promoted'] == []
        assert replay('2026-01-22')['promoted'] == []           # 6주는 지났지만 σ(s) < 0.5(증거 하나로는 부족 — 정직한 문)
        lg = load_long()
        assert G.sigmoid(lg['lines']['L-m-1']['lo']) < 0.5
        assert G.add_evidence(lg['lines']['L-m-1'], 0.004, '2026-01-23', '2026-01-08', '2026-01-23')   # 겹치지 않는 새 표본
        save_long(lg)
        rp = replay('2026-01-23')
        assert rp['promoted'] == ['L-m-1'] and 'state' not in json.load(open(L.LINES))['lines'][-1], rp
        # 동결 중엔 회차 판정일에만 올림
        assert not _promote_ok('2026-12-20') and _promote_ok('2026-12-22') and _promote_ok('2027-01-13') and _promote_ok('2026-12-01') and not _in_freeze('2026-12-22')
        # 재공고화: 채점에서 반대
        json.dump({'lines': {'L-m-1': {'scored_week': '2026-W05', 'recent': [0]}}}, open(L.STATUS, 'w'))
        rp = replay('2026-01-26')
        assert rp['reconsolidated'] == ['L-m-1'] and json.load(open(L.LINES))['lines'][-1]['state'] == '고쳐 쓰기'
        assert _jl(P['retest'])
        # 장기 0 아래 → 보관
        lg = load_long()
        lg['lines']['L-m-1']['s'] = -0.1
        save_long(lg)
        rp = replay('2026-01-27')
        assert rp['archived'] == ['L-m-1'], rp
        assert not any(x['id'] == 'L-m-1' for x in json.load(open(L.LINES))['lines'])
        # 다시 보이면 문턱 절반
        st, tr = add('px:BB', 'px:CC', 'card', day='2026-01-28')
        assert st == '다시 배움' and _need(tr)[1] == 2
        # 달 통과율은 감시만(결정 3, 12/13): 12월 시도 1·통과 1 / 2월 시도 21·통과 2 — 어느 쪽도 강등 없음
        tm = json.load(open(P['trials_month']))
        assert tm['months']['2025-12']['closed'] and 'demote' not in tm['months']['2025-12'], tm
        for i in range(19):
            _ajl(P['trials'], {'at': '2026-02-0%d' % (1 + i % 9), 'gate': 'g', 'verdict': '탈락'})
        _ajl(P['trials'], {'at': '2026-02-10', 'gate': 'g', 'verdict': '통과'})
        _ajl(P['trials'], {'at': '2026-02-11', 'gate': 'g', 'verdict': '통과'})
        d2 = json.load(open(L.LINES))
        d2['lines'].append({'id': 'L-m-9', 'frame': None, 'from': 'px:Q1', 'to': 'px:Q2', 'origin': 'memory', 'lag': '4주',
                            'sign': '+', 'why': 'w', 'rival': 'r', 'memory': {'gate': {'month': '2026-02', 'formal_p_ok': True}}})
        json.dump(d2, open(L.LINES, 'w'))
        rp = replay('2026-03-02')
        assert rp['demoted'] == [], rp
        l9 = next(x for x in json.load(open(L.LINES))['lines'] if x['id'] == 'L-m-9')
        assert 'demoted' not in l9, l9
        tm = json.load(open(P['trials_month']))['months']['2026-02']
        assert tm['closed'] and tm['tries'] == 21 and tm['pass'] == 2 and tm['rate'] == round(2 / 21, 4) and 'demote' not in tm, tm
        # 에피소드: 사람 고리 켜짐 → lag 지나 채점, CUSUM 쌓임
        json.dump({'lines': {'L-x-1': {'state': L.ON, 'since': '2025-12-01'}}}, open(L.STATUS, 'w'))
        rp = replay('2026-03-03')
        assert rp['episodes'] and rp['episodes'][0][0] == 'L-x-1', rp
        e = load_long()['lines']['L-x-1']
        assert e['kind'] == 'hand' and e['ep']['hit'] + e['ep']['miss'] == 1 and e['beta']['verdict'] == '참고', e
        assert replay('2026-03-04')['episodes'] == []          # 같은 켜짐은 한 번만
        assert 'S' in json.load(open(P['regime']))
        json.dump({'lines': {}}, open(L.STATUS, 'w'))
        # 망각
        decay('2026-02-20')
        assert all(x['s'] >= FORGET_BELOW for x in load_short())
        j = journal('2026-01-30')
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
        assert ms[0].get('cause') is None                      # 장부 없음 — 원인은 서버에서만
        # 7-1: 사건 뒤에도 같은 쪽으로 더 감(남은 몫 ≥ 0.5) → 석코노미 인뎁스 후보 1순위
        dd2 = dd + [(dt.date.fromisoformat(dd[-1]) + dt.timedelta(days=i)).isoformat() for i in range(1, 6)]
        L._FIX['px:SPY'] = list(zip(dd2, spy + [spy[-1] * (1 - 0.03 * i) for i in range(1, 6)]))
        L._RC.clear()
        w = miss_review(dd2[-1])
        assert w == [f'{dd[-1]}|px:SPY|fast'], w
        cf = os.path.join(SEOKONOMY_CAND, _sat_of(dd2[-1]) + '.json')
        cd = json.load(open(cf))
        assert cd['items'][0]['rank'] == 1 and cd['items'][0]['why'][0].startswith('R='), cd
        assert miss_review(dd2[-1]) == []                      # 한 번만
        # 이미 후행(되돌아옴) → 내부 보관만
        _ajl(P['misses'], {'day': dd[-2], 'target': 'px:QQQ', 'dir': '-', 'covered': False, 'covered_lines': False, 'leaders': []})
        L._FIX['px:QQQ'] = list(zip(dd2, [100.0] * len(dd2)))
        L._RC.clear()
        miss_review(dd2[-1])
        assert json.load(open(P['miss_review']))['items'][f'{dd[-2]}|px:QQQ|fast']['meaningful'] is False
        # 12/21 B-02 — 보유(가려 적음)는 다시 돌려도 같은 사건을 또 적지 않음(지어낸 종목)
        hf = os.path.join(tmp, 'h.txt')
        open(hf, 'w', encoding='utf-8').write('HH\n')
        L._FIX['px:HH'] = list(zip(dd, spy))
        L._RC.clear()
        oldH, os.environ['SEOKS_HOLD_SYMS'] = os.environ.get('SEOKS_HOLD_SYMS'), hf
        try:
            h1, h2 = misses(dd[-1]), misses(dd[-1])
        finally:
            if oldH is None:
                os.environ.pop('SEOKS_HOLD_SYMS')
            else:
                os.environ['SEOKS_HOLD_SYMS'] = oldH
        assert 'hold' in {m['target'] for m in h1} and 'px:HH' not in {m['target'] for m in h1} and h2 == [], (h1, h2)
        # 12/21 B-03 — 축이 둘인 대상(SMH = ai·semi)은 어느 축의 흔적이든 닿은 것으로 봄
        keepB = load_short()
        for nm in ('px:NVDA', 'px:MU'):
            _wjl(P['short'], [{'a': nm, 'b': 'px:QX', 'key': f'{nm}~px:QX', 'born': '2025-01-01', 's': 1.0}])
            assert _covered('px:SMH', '2025-02-01', '+')[1], nm
        _wjl(P['short'], keepB)
        # 느린 사건: 고점 대비 −15% 첫날
        rows = [(f'd{i:04d}', 100.0) for i in range(300)] + [('d0300', 84.0)]
        assert 'dd15' in _slow_events(rows, 300)
        assert _slow_events(rows[:300] + [('d0300', 90.0)], 300) == []
        # 외부 눈: 요청 두 장 → 답을 흔적으로
        ids = outside_ask('2026-07-01')
        assert len(ids) == 2 and all(os.path.exists(os.path.join(REQ_DIR, i + '.json')) for i in ids)
        _wj(os.path.join(OUT_DIR, ids[0] + '.gpt.json'), {'result': {'pairs': [{'from': 'px:LD', 'to': 'px:SMH', 'lag': '4주', 'why': 'x'},
                                                                              {'from': '모르는 것', 'to': 'px:SMH'}]}})
        _wj(os.path.join(OUT_DIR, ids[1] + '.gemini.json'), {'result': '{"pairs": []}'})
        assert scan_outside('2026-07-02') == [('px:LD', 'px:SMH', 'external', {'lag': '4주', 'note': 'x'})]
        assert L.load_json(P['monthly'], {})['outside']['2026-07']['unmatched']
        assert full_replay('2026-07-01')['tested'] >= 1
        # 12/20 B 점검 2차: 깨진 장기 기억 파일은 빈 기억으로 덮지 않고 멈춤(없는 파일은 빈 기억)
        good = open(P['long'], encoding='utf-8').read()
        open(P['long'], 'w', encoding='utf-8').write(good[:-3])
        try:
            decay('2026-07-03')
            raise AssertionError('깨진 long.json을 덮어씀')
        except RuntimeError:
            pass
        assert open(P['long'], encoding='utf-8').read() == good[:-3]
        open(P['long'], 'w', encoding='utf-8').write(good)
        # 12/21 점선면 넘김 버그 ② — 만기 전에 다시 켜져도 앞 사건을 덮어쓰지 않고 둘 다 채점
        lnT = {'id': 'L-t-1', 'from': 'px:BB', 'to': 'px:CC', 'lag': '1주', 'sign': '+', 'trigger': 'chg4w(px:BB) > 1'}
        eT = G.strength_init('stat')
        assert _episode_step(lnT, {'state': L.ON, 'since': '2025-06-02'}, eT, '2025-06-04') == []
        assert _episode_step(lnT, {'state': L.ON, 'since': '2025-06-05'}, eT, '2025-06-06') == []
        assert eT['ep']['opens'] == ['2025-06-02', '2025-06-05'], eT['ep']
        rT = _episode_step(lnT, {'state': L.ON, 'since': '2025-06-05'}, eT, '2025-06-20')
        assert len(rT) == 2 and eT['ep']['hit'] + eT['ep']['miss'] == 2 and eT['ep']['opens'] == [], (rT, eT['ep'])
        assert _episode_step(lnT, {'state': L.ON, 'since': '2025-06-05'}, eT, '2025-06-27') == []      # 같은 켜짐 두 번 채점 안 함
        eO = G.strength_init('stat')
        eO['ep']['open'] = '2025-06-02'                                                                  # 옛 칸 옮김
        assert len(_episode_step(lnT, {}, eO, '2025-06-20')) == 1 and 'open' not in eO['ep']
        # 버그 ③ — 그림자 고리 켜짐 상태를 trigger로 이어 적음
        shT = _shadow_state(lnT, eO, '2025-06-20')
        assert shT['state'] in (L.ON, L.OFF) and shT['asof'] == '2025-06-20'
        # 버그 ①·B-03 — 방향 다르면 포착 아님, SPY는 축 표로, 표 없는 대상은 그 대상 고리만
        keepL, keepS = open(L.LINES, encoding='utf-8').read(), (open(L.STATUS, encoding='utf-8').read() if os.path.exists(L.STATUS) else None)
        json.dump({'frames': {'F-x': {'name': 'x', 'axis': ['semi']}},
                   'lines': [{'id': 'L-x-1', 'frame': 'F-x', 'from': 'px:AA', 'to': 'px:SMH', 'lag': '4주', 'sign': '+',
                              'trigger': 'chg4w(px:AA) > 5'}]}, open(L.LINES, 'w'))
        json.dump({'lines': {'L-x-1': {'state': L.ON, 'since': '2025-01-01'}}}, open(L.STATUS, 'w'))
        assert _covered('px:SMH', '2025-02-01', '+')[0] and not _covered('px:SMH', '2025-02-01', '-')[0]
        assert _covered('px:SPY', '2025-02-01', '+')[0] and not _covered('px:ZZZ', '2025-02-01', '+')[0]
        assert not _covered('px:SMH', '2024-12-01', '+')[0]                                             # 켜지기 전
        # 버그 ④ — retest.jsonl을 밤 재생이 소비(일주일 기다림·한 번만)
        _ajl(P['retest'], {'at': '2025-11-01', 'line': 'L-x-1', 'what': 't'})
        _ajl(P['retest'], {'at': '2025-12-08', 'line': 'L-x-1', 'what': '너무 이름'})
        docR = json.load(open(L.LINES))
        rr = _retest(docR, '2025-12-10')
        assert [x['at'] for x in rr] == ['2025-11-01'] and rr[0]['verdict'] in ('통과', '탈락', '표본 부족', '자료 없음'), rr
        assert _retest(docR, '2025-12-11') == [] and len(_retest(docR, '2025-12-16')) == 1
        assert 'retest' not in docR['lines'][0]                                                         # 사람이 쓴 고리는 결과만
        open(L.LINES, 'w', encoding='utf-8').write(keepL)
        if keepS is None:
            os.remove(L.STATUS)
        else:
            open(L.STATUS, 'w', encoding='utf-8').write(keepS)
        # 12/21 B-01 — 깨진 줄은 broken.jsonl로 옮김(한 번만), B-05 — 원자적 쓰기(임시 파일 안 남음)
        pj = os.path.join(tmp, 'x.jsonl')
        open(pj, 'w', encoding='utf-8').write('{"a": 1}\n{깨짐\n{"a": 2}\n')
        assert _jl(pj) == [{'a': 1}, {'a': 2}] and _jl(pj) == [{'a': 1}, {'a': 2}]
        assert [r['raw'] for r in _jl(os.path.join(tmp, 'broken.jsonl'))] == ['{깨짐']
        long_bad = '{"key": "' + '가' * 3000          # 12/21 점검 4차: 2,000자 넘는 깨진 줄도 통째로 옮김(전에는 뒤가 잘려 그만큼 유실)
        open(pj, 'a', encoding='utf-8').write(long_bad + '\n')
        _jl(pj), _jl(pj)
        assert [r['raw'] for r in _jl(os.path.join(tmp, 'broken.jsonl'))] == ['{깨짐', long_bad]
        _wj(os.path.join(tmp, 'y.json'), {'k': 1})
        assert json.load(open(os.path.join(tmp, 'y.json'))) == {'k': 1} and not [f for f in os.listdir(tmp) if '.tmp' in f]
        print('memory.py selftest 통과')
    finally:
        P = old
        _UNI = None
        REQ_DIR, OUT_DIR = oldR
        SEOKONOMY_CAND = oldS
        if oldLD is not None:
            os.environ['LEDGER_DIR'] = oldLD
        _GAP.clear()
        L.LINES, L.STATUS, L._FIX = oldL
        L._RC.clear()


def diag(today=None, write=True, back=10, light=False):
    """공급원 점검(12/20 brain-chart 스레드 — '흔적이 장기로 안 오름'): 공급원마다 몇 개가 들어올 수 있었나만 센다.
    버퍼·장부는 건드리지 않음(add 안 부름, fast_test write=False). 값·보유 없음 → memory/diag.json"""
    today = today or today_s()
    out = {'asof': today, 'at': now_kst().strftime('%Y-%m-%d %H:%M'), 'light': light}
    try:
        _diag_body(today, out, back, light)
    except BaseException:
        import traceback
        out['error'] = traceback.format_exc()[-1500:]
    out['done'] = now_kst().strftime('%H:%M:%S')
    if write:
        _wj(os.path.join(MEM, 'diag.json'), out)
    return out


def _diag_body(today, out, back, light=False):
    def save():
        _wj(os.path.join(MEM, 'diag.json'), out)
    try:
        import ledger
        out['ledger_root'] = ledger.root()
    except Exception as e:
        out['ledger_root'] = f'오류 {e}'[:120]
    uni = universe()
    src_n = {}
    for n in uni:
        src_n[n.split(':')[0]] = src_n.get(n.split(':')[0], 0) + 1
    daily = []
    for n in ([] if light else uni):
        if len(_daily(n, today)) >= 120:
            daily.append(n)
        _drop_rc(n)
    out['universe'] = {'n': len(uni), 'by_src': src_n, 'daily120': len(daily), 'daily_sample': daily[:15]}
    save()
    gr = groups()
    out['groups'] = {f: {'n': len(v), 'daily': [x for x in v if _daily(x, today)], 'no_daily': [x for x in v if not _daily(x, today)]}
                     for f, v in gr.items()}
    # ① 같이 움직임·놀람 — 지난 back일을 다시 훑어 보면(기록 없이) 출처별 몇 개
    d0 = dt.date.fromisoformat(today)
    per = {}
    for i in range(back):
        d = (d0 - dt.timedelta(days=i)).isoformat()
        try:
            f = scan_comove(d)
        except Exception as e:
            per[d] = f'오류 {e}'[:80]
            continue
        c = {}
        for a, b, src, kw in f:
            c[src] = c.get(src, 0) + 1
        per[d] = c
    out['scan_comove_by_day'] = per
    save()
    # 놀람 최대 |z|(판 계열, 최근 3관측) — 문턱 2.0에 얼마나 닿나
    zmax = {}
    for n in sorted({x for v in gr.values() for x in v}):
        r = _daily(n, today)
        if not r:
            continue
        xs = _chg_series(r, n)
        zs = [abs(_z([v for _, v in xs[max(0, k - 252):k]], xs[k][1]) or 0) for k in range(max(1, len(xs) - 10), len(xs))]
        zmax[n] = round(max(zs), 2) if zs else None
    out['surprise_zmax_10obs'] = zmax
    # ② 카드
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
        import digest
        lo = (d0 - dt.timedelta(days=7)).isoformat()
        cards = digest.get_cards(since=lo, until=today + 'T23:59:59+09:00')
        out['cards'] = {'n7d': len(cards), 'with_lead': sum(1 for c in cards if isinstance(c.get('lead'), dict)),
                        'hits_from_to': sum(1 for c in cards for h in c.get('hits') or [] if isinstance(h, dict) and h.get('from') and h.get('to')),
                        'scan_cards': len(scan_cards(today))}
    except Exception as e:
        out['cards'] = f'오류 {e}'[:120]
    # ③ 탐사 후보
    out['scout'] = {'scan_scout': len(scan_scout(today, days=30))}
    # ④ 탐색 몫
    try:
        ex = scan_explore(today)
        out['explore'] = {'found': len(ex), 'pairs': [(a, b) for a, b, *_ in ex]}
    except Exception as e:
        out['explore'] = f'오류 {e}'[:120]
    # ⑤ 놓침 역탐색 — 놓친 큰 움직임마다 앞서 움직인 후보 수(universe 일 자료 중)
    mm = []
    for m in ([] if light else _jl(P['misses'])):
        if m.get('kind') or m.get('covered') or m.get('target') == 'hold':
            continue
        day, tg = m['day'], m['target']
        n_ok = n_hit = 0
        for name in uni:
            if name == tg:
                continue
            rr = _daily(name, day)
            _drop_rc(name)
            if len(rr) < 120:
                continue
            n_ok += 1
            c20 = _chg_n(rr, name, 20)
            for bk in range(MISS_BACK[0], MISS_BACK[1] + 1, 5):
                j = len(c20) - 1 - bk
                if j < 60:
                    break
                zb = _z([v for _, v in c20[max(0, j - 252):j]], c20[j][1])
                if zb is not None and abs(zb) >= BIG_Z:
                    n_hit += 1
                    break
        mm.append({'day': day, 'target': tg, 'leaders_logged': len(m.get('leaders') or []), 'daily_series': n_ok, 'would_lead': n_hit})
    out['miss_backsearch'] = mm
    save()
    # 밤 재생 — 버퍼 흔적마다 문턱과 '시험했다면' 결과(기록 안 함)
    tl = []
    for t in load_short():
        s, dd, sc = _need(t)
        row = {'key': t['key'], 's': t['s'], 'need_s': round(s, 2), 'days': len({d for d, _ in t['hits']}), 'need_days': dd,
               'srcs': sorted({x for _, x in t['hits']}), 'need_src': sc, 'ready': ready(t)}
        if light:
            tl.append(row)
            continue
        try:
            v, why, dirn, lag, sign, combos = fast_test(t['a'], t['b'], today, write=False)
            row.update(would=v, p=(combos or {}).get('p') if isinstance(combos, dict) else None, why=str(why)[:140])
        except Exception as e:
            row['would'] = f'오류 {e}'[:80]
        tl.append(row)
    out['buffer_if_tested'] = tl


def show():
    sh = load_short()
    c = counts()
    print(json.dumps(c, ensure_ascii=False))
    for t in top(sh, 7):
        print(f"  {t['a']} {'→' if t.get('directed') else '~'} {t['b']}  s={t['s']} 날 {len({d for d, _ in t['hits']})} 출처 {sorted({x for _, x in t['hits']})}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['add', 'scan', 'decay', 'replay', 'nightly', 'journal', 'show', 'selftest', 'init', 'misses', 'pinned',
                                       'scorecard', 'monthly', 'full-replay', 'outside', 'diag'])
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
          'pinned': pinned_check, 'scorecard': scorecard, 'monthly': monthly, 'full-replay': full_replay, 'outside': outside_ask, 'diag': diag}[x.cmd]
    r = fn(x.today)
    print(json.dumps(r if not isinstance(r, tuple) else {'keep': len(r[0]), 'gone': len(r[1])}, ensure_ascii=False, default=str)[:3000])


if __name__ == '__main__':
    main()
