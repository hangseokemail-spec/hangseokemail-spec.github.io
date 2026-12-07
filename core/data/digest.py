#!/usr/bin/env python3
"""정보원 소화 — 소화 카드·묶음·쓰임 장부 (O-hq-정보원소화, 2026-12-02 19:22 — O-hq-리포트소화실 + O-hq-정보원풀을 하나로).

선생님 12/2 19:10 "열심히 정보만 모으고 소화 못하고 버리는건 아닌지 … 지속적으로 활용되지 않는 소스는 버려도 될것 같아."

흐름: 수집기(feed-reports·feed-blogs·Paper 수집기 …) → 사건 장부(ledger events) → **읽기 줄(queue)** →
Claude가 한 글을 한 번 읽고 **소화 카드**(put_cards) → **묶음**(am 05:50 · pm 18:20 · week 토 06:00) →
앱은 묶음·카드만 읽고, 발행물에 쓴 카드 id를 **mark_used**로 남김 → 소스마다 주간 '쓰인 카드 ÷ 만든 카드'(usage.json).

    import sys; sys.path.insert(0, '<허브>/core/data'); import digest
    digest.get_digest('am')                       # 오늘 아침 묶음(없으면 그 자리에서 만듦)
    digest.mark_used(['card:report:…'], app='bridge', where='2026-12-03 시장의 시각')

손으로:
    python3 core/data/digest.py queue [--limit 40] [--hours 48] [--out q.json]   # 아직 카드가 없는 글(등급 순)
    python3 core/data/digest.py put cards.json                                  # 카드 넣기(같은 id는 한 번)
    python3 core/data/digest.py build am|pm|week|auto [--date YYYY-MM-DD]            # 묶음 만들기 → share/digest/
    python3 core/data/digest.py usage [--weeks 4]                               # 소스별 주간 쓰임 → core/data/feeds/usage.json
    python3 core/data/digest.py sync <seoks-ledger 경로>                          # 서버: 우편함 카드·쓰임 넣기 + 읽기 줄·묶음 내보내기(아래 '다리')
    python3 core/data/digest.py selftest

두는 곳(비공개 — 서버 장부 자리, ledger.root()):
    <root>/cards/<만든 KST 날짜>.jsonl     소화 카드
    <root>/used/<YYYY-MM>.jsonl            쓰임 기록 {card, app, where, at}
    <share>/digest/<날짜>-<am|pm|week>.json 묶음(share = $RUNNER_ROOT/share, 서버 밖이면 <root>/share)
허브(공개)에는 core/data/feeds/usage.json — 소스 키별 개수만(문장·제목 없음).

카드 규칙(지시서 원문 요지)
- 한 글 = 읽기 1회. 하루 상한 40건(넘으면 A·한경 유료·B·이웃 블로그 순).
- 칸: cls(기업·산업·매크로·전략·기타) · claim(핵심 주장 한 줄) · nums(근거 숫자 3개 이내) · syms(symbols.json 키) ·
  inds(산업 키) · view(의견·목표가 변화, 없으면 빈칸) · valid_until(유효 기간).
- 공개 화면에는 증권사·제목·핵심 한 줄·링크만. 문장 통째·비중 숫자 금지.
- 끄는 기준 때문에 억지로 카드를 쓰지 않는다 — 실제로 발행물에 쓴 것만 mark_used.
"""
import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ledger  # noqa: E402

KST = ledger.KST
CLS = ('기업', '산업', '매크로', '전략', '기타')
KINDS = ('report', 'hankyung', 'blog', 'news', 'x', 'youtube', 'telegram')
DAILY_CAP = 40
NUMS_MAX = 3
# 석스 브리프 카드 확장(core/brief/CONTRACT.md 6절, S2 1-1 ①②④ — 2026-12-07)
TYPES = ('event', 'report', 'blog', 'fringe', 'gist')
AXES = ('ai', 'semi', 'cyber')
STANCES = {'bull': 'bull', 'bear': 'bear', 'neutral': 'neutral', '긍정': 'bull', '부정': 'bear', '중립': 'neutral'}
VIEWS = {'up': 'up', 'keep': 'keep', 'down': 'down', 'new': 'new', 'none': 'none',
         '상향': 'up', '유지': 'keep', '하향': 'down', '신규': 'new', '없음': 'none', '': 'none'}
WINDOW_THREADS = ('win-macro', 'win-policy', 'win-geo', 'win-energy', 'win-consumer', 'win-bio', 'win-china', 'win-eujp')
TYPE_CAP = {'event': 60, 'report:A': 5, 'report:B': 15, 'blog': 20, 'fringe': 5}   # 하루(만든 KST 날짜) 상한 — type을 밝힌 카드만
NEW_THREADS_DAY = 2
THREADS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'threads.json')
OFF_WEEKS = 4
# 끄기 전에 선생님께 먼저 알림만(자동으로 끄지 않음) — 지시서 '예외'
PROTECT = ('blog:', 'hankyung', 'report:A')
USAGE = os.path.join(HERE, 'feeds', 'usage.json')


def now():
    return dt.datetime.now(KST)


def _ts(s):
    return ledger._ts(s)


def _jl(path):
    out = []
    if os.path.exists(path):
        for line in open(path, encoding='utf-8'):
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def _append(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'a', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def share_dir():
    base = os.path.join(os.environ['RUNNER_ROOT'], 'share') if os.environ.get('RUNNER_ROOT') else os.path.join(ledger.root(), 'share')
    p = os.path.join(base, 'digest')
    os.makedirs(p, exist_ok=True)
    return p


# ── 소스 키·우선순위 ──
def src_key(e):
    """소스(끄고 켜는 단위). report는 증권사, blog는 블로그, x·youtube·telegram은 계정·채널, news는 매체."""
    k, m = e.get('kind'), e.get('metrics') or {}
    if k == 'report':
        return f'report:{m.get("broker") or "?"}'
    if k == 'blog':
        return f'blog:{m.get("blog") or "?"}'
    if k == 'hankyung' or m.get('tier') == 'hankyung_paid':
        return 'hankyung'
    who = m.get('account') or m.get('channel') or m.get('outlet') or m.get('source') or '?'
    return f'{k}:{who}'


def rank(e):
    """읽는 순서: A 장문 → 한경 유료 → B → 이웃 블로그 → C → D. 같으면 최근 것 먼저."""
    m = e.get('metrics') or {}
    if m.get('tier') == 'hankyung_paid' or e.get('kind') == 'hankyung':
        r = 1
    elif m.get('tier') == 'neighbor_blog':
        r = 3
    else:
        r = {'A': 0, 'B': 2, 'C': 4, 'D': 5}.get(e.get('grade'), 6)
    return r


def card_id(event_id):
    return f'card:{event_id}'


# ── 카드 ──
def _card_files():
    return sorted(glob.glob(os.path.join(ledger.root(), 'cards', '*.jsonl')))


def get_cards(since=None, until=None, cls=None, syms=None, asof=None, ids=None):
    """카드 목록(made_at 순). since/until은 ISO 시각 또는 날짜."""
    lo, hi, lim = _ts(since), _ts(until), _ts(asof)
    cls = set([cls] if isinstance(cls, str) else cls or [])
    syms = set([syms] if isinstance(syms, str) else syms or [])
    ids = set(ids or [])
    out = []
    for f in _card_files():
        for c in _jl(f):
            t = _ts(c.get('made_at'))
            if (lo and t < lo) or (hi and t > hi) or (lim and t > lim):
                continue
            if cls and c.get('cls') not in cls:
                continue
            if syms and not syms & set(c.get('syms') or []):
                continue
            if ids and c['id'] not in ids:
                continue
            out.append(c)
    return sorted(out, key=lambda c: c['made_at'])


def _have_cards():
    return {c['event_id'] for f in _card_files() for c in _jl(f)}


def _norm_card(c, ev=None):
    c = dict(c)
    if not c.get('event_id'):
        raise ValueError('카드에 event_id가 없음')
    ev = ev or {}
    c['id'] = card_id(c['event_id'])
    c.setdefault('kind', ev.get('kind'))
    c.setdefault('src_key', src_key(ev) if ev else c.get('src_key'))
    c.setdefault('grade', ev.get('grade'))
    c.setdefault('weight', (ev.get('metrics') or {}).get('weight'))
    c.setdefault('title', ev.get('title'))
    c.setdefault('link', ev.get('link'))
    c.setdefault('known_at', ev.get('known_at'))
    if c.get('cls') not in CLS:
        raise ValueError(f'cls는 {CLS} 중 하나: {c.get("cls")}')
    if not (c.get('claim') or '').strip():
        raise ValueError('claim(핵심 한 줄)이 비었음')
    c['nums'] = list(c.get('nums') or [])[:NUMS_MAX]
    c['syms'] = sorted(set(c.get('syms') or []))
    c['inds'] = sorted(set(c.get('inds') or []))
    c.setdefault('view', '')
    c.setdefault('valid_until', None)
    c['private'] = True
    c.setdefault('made_at', now().isoformat(timespec='seconds'))
    c.setdefault('by', 'claude')
    _brief_fields(c)
    return c


_THREAD_IDS = None


def thread_ids():
    global _THREAD_IDS
    if _THREAD_IDS is None:
        try:
            _THREAD_IDS = {t['id'] for t in json.load(open(THREADS_FILE, encoding='utf-8')).get('threads', [])}
        except (OSError, ValueError):
            _THREAD_IDS = set()
        _THREAD_IDS |= set(WINDOW_THREADS)
    return _THREAD_IDS


def _clip(v, lo=0, hi=100, default=None):
    try:
        return max(lo, min(hi, int(round(float(v)))))
    except (TypeError, ValueError):
        return default


def _brief_fields(c):
    """S2 1-1 ① type ② conf·score·axis·thr·window·stance·src·members·report 통과·검사. 제자리에서 고친다."""
    c['_type_given'] = bool(c.get('type'))
    t = c.get('type') or ('report' if c.get('kind') == 'report' else 'event')
    if t not in TYPES:
        raise ValueError(f'type은 {TYPES} 중 하나: {t}')
    c['type'] = t
    c['conf'] = _clip(c.get('conf', c.get('confidence')), default=50)
    c['score'] = _clip(c.get('score'), default=0)
    c['axis'] = [a for a in dict.fromkeys(c.get('axis') or []) if a in AXES]
    thr = c.get('thr', c.get('threads')) or []
    if isinstance(thr, str):
        thr = [thr]
    known = thread_ids()
    c['thr'] = [x for x in dict.fromkeys(thr) if x in known or (isinstance(x, str) and x.startswith('new:') and len(x) > 4)]
    w = c.get('window')
    c['window'] = w if w in WINDOW_THREADS else None
    c['stance'] = STANCES.get(c.get('stance') or 'neutral', 'neutral')
    src = c.get('src')
    if isinstance(src, dict):
        src = [src]
    if not isinstance(src, list):
        src = []
    clean = []
    for x in src:
        if isinstance(x, dict) and (x.get('name') or x.get('url') or x.get('src_key')):
            g = x.get('grade') if x.get('grade') in ('A', 'B', 'C', 'D') else None
            clean.append({'name': x.get('name') or '', 'url': x.get('url') or '', 'grade': g,
                          'src_key': x.get('src_key') or c.get('src_key') or ''})
    if not clean and c.get('src_key'):
        clean = [{'name': '', 'url': c.get('link') or '', 'grade': c.get('grade'), 'src_key': c['src_key']}]
    c['src'] = clean
    c['members'] = [m for m in dict.fromkeys(c.get('members') or []) if isinstance(m, str)]
    r = c.get('report')
    if t == 'report' or r:
        r = dict(r or {})
        v = r.get('view')
        if isinstance(v, dict):
            r['view'] = {k: VIEWS.get(str(v.get(k) or ''), 'none') for k in ('rating', 'target', 'estimate')}
        else:
            r['view'] = {'rating': VIEWS.get(str(v or ''), 'none'), 'target': 'none', 'estimate': 'none'}
        g = r.get('grade') or c.get('grade')
        r['grade'] = g if g in ('A', 'B', 'C', 'D') else 'B'
        try:
            r['target_chg_pct'] = None if r.get('target_chg_pct') in (None, '') else round(float(r['target_chg_pct']), 1)
        except (TypeError, ValueError):
            r['target_chg_pct'] = None
        for k in ('tp_from', 'tp_to'):          # 목표가 숫자는 비공개 카드에만 — 공개 판으로는 옮기지 않는다
            if k in r and r[k] in ('', None):
                r.pop(k)
        r['read'] = r.get('read') if r.get('read') in ('full', 'abstract') else ('full' if r['grade'] == 'A' else 'abstract')
        c['report'] = r
    for n in c['nums']:
        if isinstance(n, dict):
            n.setdefault('page', None)
    return c


def _cap_key(c):
    if c['type'] == 'report':
        return 'report:A' if (c.get('report') or {}).get('grade', c.get('grade')) == 'A' else 'report:B'
    return c['type']


def put_cards(cards, events_by_id=None):
    """같은 event_id는 한 번만. 더한 수."""
    have = _have_cards()
    events_by_id = events_by_id or {}
    rows = []
    used, new_thr = _today_counts()
    for c in cards:
        c = _norm_card(c, events_by_id.get(c.get('event_id')))
        if c['event_id'] in have:
            continue
        given = c.pop('_type_given', False)
        c['type_given'] = given
        if given:                                   # ④ type을 밝힌 새 카드만 하루 상한(옛 흐름은 12/10까지 그대로)
            k = _cap_key(c)
            if used.get(k, 0) >= TYPE_CAP.get(k, 10 ** 6):
                continue
            used[k] = used.get(k, 0) + 1
        keep = []
        for x in c['thr']:                          # 새 실은 하루 2개
            if x.startswith('new:') and x not in new_thr:
                if len(new_thr) >= NEW_THREADS_DAY:
                    continue
                new_thr.add(x)
            keep.append(x)
        c['thr'] = keep
        have.add(c['event_id'])
        rows.append(c)
    by_day = {}
    for c in rows:
        by_day.setdefault(_ts(c['made_at']).astimezone(KST).date().isoformat(), []).append(c)
    for day, rs in by_day.items():
        _append(os.path.join(ledger.root(), 'cards', f'{day}.jsonl'), rs)
    return len(rows)


def _today_counts():
    """오늘(KST) 만든 카드의 type별 수(type을 밝힌 것만)·오늘 나온 새 실."""
    day = now().date().isoformat()
    used, thr = {}, set()
    for c in _jl(os.path.join(ledger.root(), 'cards', f'{day}.jsonl')):
        if c.get('type_given'):
            k = _cap_key(c) if c.get('type') in TYPES else None
            if k:
                used[k] = used.get(k, 0) + 1
        thr |= {x for x in (c.get('thr') or []) if str(x).startswith('new:')}
    return used, thr


def made_today():
    day = now().date().isoformat()
    return len(_jl(os.path.join(ledger.root(), 'cards', f'{day}.jsonl')))


def queue(limit=DAILY_CAP, hours=48, kinds=KINDS):
    """아직 카드가 없는 글을 읽는 순서로. 오늘 이미 만든 수만큼 상한에서 뺀다."""
    since = (now() - dt.timedelta(hours=hours)).date().isoformat()
    have = _have_cards()
    off = set(load_usage().get('off') or [])
    evs = [e for e in ledger.get_events(kinds=list(kinds), since=since)
           if e['id'] not in have and src_key(e) not in off]
    evs.sort(key=lambda e: (rank(e), -_ts(e['known_at']).timestamp()))
    room = max(0, limit - made_today())
    return evs[:room]


# ── 묶음 ──
WINDOWS = {
    # 때: (시작 = 기준일 전날/당일 시각, 끝 = 기준일 시각) — 지시서 ③
    'am': ('-1 18:00', '0 05:50'),    # Paper·풍향계·Bridge·Picker
    'pm': ('0 05:50', '0 18:20'),     # TOP100·Active ETF·저녁 점검
    'week': ('-7 06:00', '0 06:00'),  # SEOKONOMY(토)
}


def _at(day, spec):
    off, hm = spec.split()
    d = dt.date.fromisoformat(day) + dt.timedelta(days=int(off))
    h, m = map(int, hm.split(':'))
    return dt.datetime(d.year, d.month, d.day, h, m, tzinfo=KST)


def build_digest(when='am', day=None):
    if when not in WINDOWS:
        raise ValueError('때는 am·pm·week')
    day = day or now().date().isoformat()
    lo, hi = (_at(day, s) for s in WINDOWS[when])
    cards = [c for c in get_cards(since=lo.isoformat(), until=hi.isoformat())]
    cards.sort(key=lambda c: (rank({'grade': c.get('grade'), 'kind': c.get('kind'),
                                     'metrics': {'tier': 'hankyung_paid' if c.get('src_key') == 'hankyung' else
                                                 ('neighbor_blog' if str(c.get('src_key')).startswith('blog:') else None)}}),
                              c['made_at']))
    by_cls = {k: [c['id'] for c in cards if c.get('cls') == k] for k in CLS}
    doc = {'when': when, 'date': day, 'from': lo.isoformat(), 'to': hi.isoformat(),
           'made_at': now().isoformat(timespec='seconds'), 'n': len(cards),
           'by_cls': {k: v for k, v in by_cls.items() if v}, 'cards': cards,
           '_설명': '소화 카드 묶음(비공개). 앱은 이 카드만 읽고, 발행물에 쓴 카드 id를 digest.mark_used로 남긴다. 공개 화면엔 증권사·제목·핵심 한 줄·링크만.'}
    p = os.path.join(share_dir(), f'{day}-{when}.json')
    tmp = p + '.tmp'
    json.dump(doc, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, p)
    return doc


def get_digest(when='am', day=None, rebuild=False):
    day = day or now().date().isoformat()
    p = os.path.join(share_dir(), f'{day}-{when}.json')
    if not rebuild and os.path.exists(p):
        try:
            return json.load(open(p, encoding='utf-8'))
        except ValueError:
            pass
    return build_digest(when, day)


# ── 쓰임 ──
def mark_used(card_ids, app, where=''):
    """발행물에 실제로 쓴 카드만. 같은 (카드, 앱, 곳)은 한 번."""
    at = now()
    path = os.path.join(ledger.root(), 'used', f'{at:%Y-%m}.jsonl')
    seen = {(u['card'], u['app'], u.get('where')) for u in _jl(path)}
    rows = []
    for cid in card_ids or []:
        cid = cid if str(cid).startswith('card:') else card_id(cid)
        if (cid, app, where) in seen:
            continue
        seen.add((cid, app, where))
        rows.append({'card': cid, 'app': app, 'where': where, 'at': at.isoformat(timespec='seconds')})
    if rows:
        _append(path, rows)
    return len(rows)


def used_rows():
    return [u for f in sorted(glob.glob(os.path.join(ledger.root(), 'used', '*.jsonl'))) for u in _jl(f)]


def _week(d):
    y, w, _ = d.isocalendar()
    return f'{y}-W{w:02d}'


def load_usage():
    try:
        return json.load(open(USAGE, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def usage(weeks=OFF_WEEKS, write=True):
    """소스 키마다 주별 {made, used}. 4주 연속(카드가 있었는데) 쓰인 0 → off 후보.
    예외(이웃 블로그·한경 유료·A 장문 증권사)는 off하지 않고 notify에만."""
    cards = get_cards()
    used_ids = {u['card'] for u in used_rows()}
    apps = {}
    for u in used_rows():
        apps[u['app']] = apps.get(u['app'], 0) + 1
    tab = {}
    a_brokers = set()
    for c in cards:
        k = c.get('src_key') or '?'
        w = _week(_ts(c['made_at']).astimezone(KST).date())
        row = tab.setdefault(k, {}).setdefault(w, {'made': 0, 'used': 0})
        row['made'] += 1
        row['used'] += c['id'] in used_ids
        if c.get('kind') == 'report' and c.get('grade') == 'A':
            a_brokers.add(k)
    cur = _week(now().date())
    last = sorted({_week(now().date() - dt.timedelta(weeks=i)) for i in range(1, weeks + 1)})  # 다 지난 주만
    prev = load_usage()
    off, notify = set(prev.get('off') or []), []
    for k, ws in tab.items():
        if len(ws) < weeks or any(ws.get(w, {}).get('used', 0) for w in last) or not all(w in ws for w in last):
            continue
        if k.startswith(PROTECT[:2]) or k in a_brokers:
            notify.append(k)
        else:
            off.add(k)
    off -= set(prev.get('on') or [])  # 다시 켜기 한 줄: on 목록에 넣으면 off에서 빠짐
    n_cards = len(cards)
    doc = {'at': now().isoformat(timespec='seconds'), 'week': cur,
           'cards': n_cards, 'used_cards': len(used_ids & {c['id'] for c in cards}),
           'by_app': apps, 'sources': tab, 'off': sorted(off), 'notify': sorted(set(notify)),
           'on': prev.get('on') or [],
           '_설명': ('O-hq-정보원소화: 소스별 주간 만든 카드·쓰인 카드(개수만). 4주 연속 쓰인 0이면 off(수집·읽기 줄에서 뺌), '
                    '예외(이웃 블로그·한경 유료·A 장문 증권사)는 notify — 선생님께 먼저 알림. 다시 켜기는 on 목록에 소스 키 한 줄.')}
    if write:
        os.makedirs(os.path.dirname(USAGE), exist_ok=True)
        open(USAGE, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + '\n')
    return doc


def is_off(key):
    return key in set(load_usage().get('off') or [])


# ── 시험 ──
def selftest():
    import tempfile
    tmp = tempfile.mkdtemp()
    os.environ['SEOKS_DATA_DIR'] = tmp
    os.environ.pop('RUNNER_ROOT', None)
    global USAGE
    USAGE = os.path.join(tmp, 'usage.json')
    t = now()
    evs = [
        {'id': 'report:x1', 'src': 'report', 'kind': 'report', 'known_at': (t - dt.timedelta(hours=3)).isoformat(), 'grade': 'A', 'title': '반도체 인뎁스', 'metrics': {'broker': '갑증권'}},
        {'id': 'blog:b:1', 'src': 'blog', 'kind': 'blog', 'known_at': (t - dt.timedelta(hours=2)).isoformat(), 'grade': 'C', 'title': '글', 'metrics': {'blog': 'b', 'tier': 'neighbor_blog', 'weight': 1.2}},
        {'id': 'news:n1', 'src': 'news', 'kind': 'news', 'known_at': (t - dt.timedelta(hours=1)).isoformat(), 'grade': 'C', 'title': '기사', 'metrics': {'outlet': '을일보'}},
    ]
    ledger.put_events(evs)
    q = queue()
    assert [e['id'] for e in q] == ['report:x1', 'blog:b:1', 'news:n1'], [e['id'] for e in q]
    ev = {e['id']: e for e in evs}
    n = put_cards([{'event_id': 'report:x1', 'cls': '산업', 'claim': 'HBM 공급 부족이 내년까지 이어진다', 'nums': ['a', 'b', 'c', 'd'], 'syms': ['MU']},
                   {'event_id': 'blog:b:1', 'cls': '매크로', 'claim': '금리 인하 기대가 앞서 갔다'}], ev)
    assert n == 2 and put_cards([{'event_id': 'report:x1', 'cls': '산업', 'claim': '중복'}], ev) == 0
    assert len(get_cards()[0]['nums']) == 3 and get_cards()[0]['src_key'] == 'report:갑증권'
    assert [e['id'] for e in queue()] == ['news:n1']
    for when in ('am', 'pm', 'week'):
        build_digest(when)
    tmr = (t + dt.timedelta(days=1)).date().isoformat()
    assert get_digest('week', tmr)['n'] == 2, get_digest('week', tmr)['n']
    assert mark_used(['card:report:x1'], 'bridge', 'x') == 1 and mark_used(['report:x1'], 'bridge', 'x') == 0
    u = usage()
    assert u['used_cards'] == 1 and u['by_app'] == {'bridge': 1}
    try:
        put_cards([{'event_id': 'news:n1', 'cls': '엉뚱', 'claim': 'x'}], ev)
        raise AssertionError('cls 검사 안 됨')
    except ValueError:
        pass
    # 다리(sync): 우편함 카드·쓰임 → 장부, 읽기 줄·묶음 → 저장소
    repo = os.path.join(tmp, 'ledger_repo')
    ib = os.path.join(repo, 'digest', 'inbox')
    os.makedirs(ib)
    json.dump([{'event_id': 'news:n1', 'cls': '매크로', 'claim': '고용 둔화가 숫자로 확인됐다'}], open(os.path.join(ib, 'c1.json'), 'w'))
    json.dump([{'event_id': 'news:n1', 'cls': '엉뚱', 'claim': 'x'}], open(os.path.join(ib, 'c2.json'), 'w'))
    open(os.path.join(ib, 'p.used.jsonl'), 'w').write(json.dumps({'card': 'card:blog:b:1', 'app': 'paper', 'where': 't'}) + '\n')
    r = sync(repo)
    assert r['cards_added'] == 1 and r['used_added'] == 1 and r['bad'] == ['c2.json'] and r['queue'] == 0, r
    assert os.path.exists(os.path.join(repo, 'digest', 'queue', 'latest.json'))
    assert r['digests_copied'] >= 3 and not glob.glob(os.path.join(ib, '*.json'))
    # 브리프 카드 확장(S2 1-1 ①②④)
    c = _norm_card({'event_id': 'news:n9', 'cls': '산업', 'claim': '메모리 가격이 버틴다', 'conf': 130, 'axis': ['semi', 'bio'],
                    'thr': ['memory-cycle', 'nope', 'new:hbm4'], 'stance': '긍정', 'kind': 'news'})
    assert c['type'] == 'event' and c['conf'] == 100 and c['axis'] == ['semi'] and c['thr'] == ['memory-cycle', 'new:hbm4'] and c['stance'] == 'bull'
    r = _norm_card({'event_id': 'report:r9', 'cls': '기업', 'claim': '목표가를 올린다', 'kind': 'report', 'grade': 'A',
                    'report': {'broker': '갑증권', 'view': {'rating': '유지', 'target': '상향'}, 'target_chg_pct': '12.34'}})
    assert r['type'] == 'report' and r['report']['view'] == {'rating': 'keep', 'target': 'up', 'estimate': 'none'} and r['report']['target_chg_pct'] == 12.3
    try:
        _norm_card({'event_id': 'x:1', 'cls': '산업', 'claim': 'x', 'type': 'rumor'})
        raise AssertionError('type 검사 안 됨')
    except ValueError:
        pass
    fr = [{'event_id': f'fringe:{i}', 'cls': '기타', 'claim': f'변방 {i}', 'type': 'fringe'} for i in range(7)]
    assert put_cards(fr) == 5, '변방 하루 5건 상한'
    ra = [{'event_id': f'report:a{i}', 'cls': '기업', 'claim': f'A {i}', 'type': 'report', 'report': {'grade': 'A'}} for i in range(7)]
    assert put_cards(ra) == 5, '리포트 A 하루 5편 상한'
    nt = [{'event_id': f'news:t{i}', 'cls': '산업', 'claim': f't {i}', 'type': 'event', 'thr': [f'new:x{i}']} for i in range(3)]
    put_cards(nt)
    assert sum(1 for c in get_cards() if any(str(x).startswith('new:') for x in c.get('thr') or [])) == 2, '새 실 하루 2개'
    print('digest selftest 통과 —', tmp)


# ── 서버 장부 ↔ 비공개 저장소 다리(ⓐ, 2026-12-02 A 실행기) ──
# 서버 장부(<RUNNER_ROOT>/data)는 클라우드 Claude 세션이 직접 못 닿는다. 그래서 서버 작업 digest-sync가
# 비공개 seoks-ledger의 digest/ 폴더를 우편함으로 쓴다:
#   digest/inbox/*.json        ← Claude 카드 쓰기 세션이 올린 카드 목록([{event_id, cls, claim, …}])
#   digest/inbox/*.used.jsonl  ← 클라우드 앱(Paper 등)이 남긴 쓰임 한 줄씩 {card, app, where}
#   → 서버가 put_cards·mark_used로 장부에 넣고 inbox/done/<날짜>/로 옮김(오류 난 파일은 inbox/bad/ + .err)
#   digest/queue/latest.json   → 아직 카드가 없는 글(읽기 줄, 등급 순 — 카드 쓰기 세션이 읽음)
#   digest/out/<날짜>-<때>.json → 최근 묶음 사본(클라우드 앱이 읽음, 14일 지난 것은 지움)
def sync(repo, limit=DAILY_CAP, hours=48, keep_days=14):
    base = os.path.join(repo, 'digest')
    inbox, out, qdir = (os.path.join(base, x) for x in ('inbox', 'out', 'queue'))
    for p in (inbox, out, qdir):
        os.makedirs(p, exist_ok=True)
    day = now().date().isoformat()
    done = os.path.join(inbox, 'done', day)
    bad = os.path.join(inbox, 'bad')
    evs = {e['id']: e for e in ledger.get_events(since=(now() - dt.timedelta(days=14)).date().isoformat())}
    added = used = 0
    errs = []
    for f in sorted(glob.glob(os.path.join(inbox, '*'))):
        if os.path.isdir(f) or f.endswith('.err') or os.path.basename(f).startswith('.'):
            continue
        name = os.path.basename(f)
        try:
            if name.endswith('.used.jsonl'):
                rows = _jl(f)
                by = {}
                for u in rows:
                    by.setdefault((u.get('app') or '?', u.get('where') or ''), []).append(u['card'])
                for (app, where), ids in by.items():
                    used += mark_used(ids, app, where)
            elif name.endswith('.json'):
                cards = json.load(open(f, encoding='utf-8'))
                if isinstance(cards, dict):
                    cards = cards.get('cards') or []
                added += put_cards(cards, evs)
            else:
                continue
            os.makedirs(done, exist_ok=True)
            os.replace(f, os.path.join(done, name))
        except Exception as ex:  # 한 파일이 틀려도 나머지는 넣는다
            os.makedirs(bad, exist_ok=True)
            os.replace(f, os.path.join(bad, name))
            open(os.path.join(bad, name + '.err'), 'w', encoding='utf-8').write(f'{type(ex).__name__}: {ex}\n')
            errs.append(name)
    rows = queue(limit, hours)
    q = {'made_at': now().isoformat(timespec='seconds'), 'made_today': made_today(), 'cap': DAILY_CAP, 'n': len(rows),
         'items': [{'event_id': e['id'], 'kind': e['kind'], 'src_key': src_key(e), 'grade': e.get('grade'),
                    'title': e.get('title'), 'link': e.get('link'), 'path': (e.get('metrics') or {}).get('path'),
                    'summary': e.get('summary'), 'known_at': e['known_at']} for e in rows]}
    json.dump(q, open(os.path.join(qdir, 'latest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    src = share_dir()
    cut = (now() - dt.timedelta(days=keep_days)).date().isoformat()
    copied = 0
    for f in glob.glob(os.path.join(src, '*.json')):
        name = os.path.basename(f)
        if name[:10] >= cut:
            dst = os.path.join(out, name)
            if not os.path.exists(dst) or open(f, 'rb').read() != open(dst, 'rb').read():
                open(dst, 'wb').write(open(f, 'rb').read())
                copied += 1
    for f in glob.glob(os.path.join(out, '*.json')):
        if os.path.basename(f)[:10] < cut:
            os.remove(f)
    return {'cards_added': added, 'used_added': used, 'bad': errs, 'queue': len(rows), 'digests_copied': copied}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    q = sub.add_parser('queue'); q.add_argument('--limit', type=int, default=DAILY_CAP); q.add_argument('--hours', type=int, default=48); q.add_argument('--out')
    p = sub.add_parser('put'); p.add_argument('file')
    b = sub.add_parser('build'); b.add_argument('when', choices=list(WINDOWS) + ['auto']); b.add_argument('--date')
    u = sub.add_parser('usage'); u.add_argument('--weeks', type=int, default=OFF_WEEKS)
    y = sub.add_parser('sync'); y.add_argument('repo'); y.add_argument('--hours', type=int, default=48)
    sub.add_parser('selftest')
    a = ap.parse_args()
    if a.cmd == 'queue':
        rows = queue(a.limit, a.hours)
        out = [{'event_id': e['id'], 'kind': e['kind'], 'src_key': src_key(e), 'grade': e.get('grade'), 'title': e.get('title'),
                'link': e.get('link'), 'path': (e.get('metrics') or {}).get('path'), 'summary': e.get('summary'), 'known_at': e['known_at']}
               for e in rows]
        s = json.dumps(out, ensure_ascii=False, indent=1)
        (open(a.out, 'w', encoding='utf-8').write(s) if a.out else print(s))
        print(f'읽기 줄 {len(out)}건(오늘 만든 카드 {made_today()} / 상한 {DAILY_CAP})', file=sys.stderr)
    elif a.cmd == 'put':
        cards = json.load(open(a.file, encoding='utf-8'))
        evs = {e['id']: e for e in ledger.get_events(since=(now() - dt.timedelta(days=14)).date().isoformat())}
        print('카드 더함', put_cards(cards, evs))
    elif a.cmd == 'build':
        when = a.when
        if when == 'auto':  # 서버 작업용: 토 06시대 week, 낮 12시 전 am, 뒤 pm
            n = now()
            when = 'week' if n.weekday() == 5 and n.hour == 6 else ('am' if n.hour < 12 else 'pm')
        d = build_digest(when, a.date)
        print(f'묶음 {when} {d["date"]}: 카드 {d["n"]}', json.dumps({k: len(v) for k, v in d['by_cls'].items()}, ensure_ascii=False))
    elif a.cmd == 'sync':
        r = sync(a.repo, hours=a.hours)
        print('digest-sync', json.dumps(r, ensure_ascii=False))
    elif a.cmd == 'usage':
        d = usage(a.weeks)
        print(f'카드 {d["cards"]} · 쓰인 {d["used_cards"]} · 앱별 {d["by_app"]} · off {d["off"]} · 알림 {d["notify"]}')
    else:
        selftest()


if __name__ == '__main__':
    main()
