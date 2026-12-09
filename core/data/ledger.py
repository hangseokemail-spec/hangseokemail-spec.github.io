#!/usr/bin/env python3
"""공동 데이터 풀 — 지표(series)·사건(events)·일정(calendar) 장부와 읽는 함수 (새 판 2번, 2026-12-02).

시세(bars)는 이미 core/data/prices.py가 맡는다. 이 파일은 나머지 두 장부와 일정표를 맡는다.
앱은 원천을 직접 부르지 않고 아래 함수만 쓴다 — 같은 조사를 두 번 하지 않기 위해서다.

    import sys, os; sys.path.insert(0, '<허브>/core/data'); import ledger
    ledger.get_series(['fred:DGS10'], since='2025-01-01', asof='2026-12-01T06:00:00+09:00')
    ledger.get_events(kinds=['8k_earnings'], syms=['NVDA'], axis='semi', grade='A')
    ledger.get_calendar(days=7)

규칙(최종안 2절)
- 모든 값에 known_at(원천이 공개한 시각). 과거 시점 판단은 asof로 그때 알던 값만 본다.
- 수정치는 덮어쓰지 않고 새 줄(rev+1). 13F는 분기 말이 아니라 접수일이 known_at.
- 사건의 private 기본값은 True. 공개 허용 원천(PUBLIC_SRC)만 False — 공개 화면·허브에는 private=False만 나간다.
- 출처 등급 A(인뎁스·증권사 장문)·B(일반 리포트)·C(기사)·D(SNS)는 고정, 주가 반응으로 옮기지 않는다.

두는 곳: 서버 $SEOKS_DATA_DIR → $RUNNER_ROOT/data → (서버 밖) 허브 core/data/store (시험·대화용).
    <root>/series/<src>_<id>.csv   date,value,known_at,got_at,src,rev
    <root>/events/<YYYY-MM-DD>.jsonl   (known_at의 KST 날짜)
    <root>/calendar/upcoming.json   앞으로 일정(실적·지표 발표) — feed가 통째로 다시 씀

손으로: python3 core/data/ledger.py status | symbols | selftest
"""
import csv
import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
PUBLIC_SRC = {'sec', 'fred', 'nasdaq', 'twse', 'tpex', 'customs', 'federalregister', 'cftc', 'cboe', 'nyfed', 'fiscaldata', 'eia', 'prices'}
GRADES = ('A', 'B', 'C', 'D')
SERIES_COLS = ['date', 'value', 'known_at', 'got_at', 'src', 'rev']


def root():
    for p in (os.environ.get('SEOKS_DATA_DIR'),
              os.path.join(os.environ['RUNNER_ROOT'], 'data') if os.environ.get('RUNNER_ROOT') else None,
              os.path.join(HERE, 'store')):
        if p:
            return p


def _now():
    return dt.datetime.now(KST).isoformat(timespec='seconds')


def _ts(s):
    """known_at 비교용: ISO 문자열 → aware datetime(날짜만이면 그날 0시 KST)."""
    if not s:
        return None
    s = str(s).replace('Z', '+00:00')
    try:
        d = dt.datetime.fromisoformat(s)
    except ValueError:
        d = dt.datetime.fromisoformat(s[:10])
    return d if d.tzinfo else d.replace(tzinfo=KST)


# ── 지표(series) ──
def _spath(sid):
    src, _, name = sid.partition(':')
    if not name:
        raise ValueError(f'지표 id는 "원천:이름" 모양: {sid}')
    safe = name.replace('/', '_').replace(' ', '_').replace(':', '_')  # 12/9 customs:8542:CN 같은 두 겹 id
    return os.path.join(root(), 'series', f'{src}_{safe}.csv'), src


def _read_series(sid):
    p, _ = _spath(sid)
    if not os.path.exists(p):
        return []
    with open(p, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def put_series(sid, rows):
    """rows: [{date, value, known_at[, src]}]. 같은 날짜의 마지막 값과 같으면 건너뛰고, 다르면 rev+1로 새 줄. 더한 줄 수를 돌려준다."""
    p, src = _spath(sid)
    have = _read_series(sid)
    last = {}
    for r in have:
        last[r['date']] = r
    new = []
    for r in rows:
        d, v = str(r['date'])[:10], r.get('value')
        if v is None or v == '':
            continue
        v = str(v)
        old = last.get(d)
        if old and old['value'] == v:
            continue
        rev = int(old['rev']) + 1 if old else 0
        line = {'date': d, 'value': v, 'known_at': r.get('known_at') or _now(), 'got_at': _now(),
                'src': r.get('src') or src, 'rev': rev}
        new.append(line)
        last[d] = {k: str(x) for k, x in line.items()}
    if new:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        fresh = not os.path.exists(p)
        with open(p, 'a', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=SERIES_COLS)
            if fresh:
                w.writeheader()
            w.writerows(new)
    return len(new)


def get_series(ids, since=None, asof=None):
    """{id: [{date, value(float|str), known_at, rev}]} — 날짜마다 asof까지 알려진 마지막 수정치 하나."""
    lim = _ts(asof) if asof else None
    out = {}
    for sid in ([ids] if isinstance(ids, str) else ids):
        best = {}
        for r in _read_series(sid):
            if since and r['date'] < since:
                continue
            if lim and _ts(r['known_at']) > lim:
                continue
            b = best.get(r['date'])
            if b is None or int(r['rev']) >= int(b['rev']):
                best[r['date']] = r
        rows = []
        for d in sorted(best):
            r = best[d]
            try:
                val = float(r['value'])
            except ValueError:
                val = r['value']
            rows.append({'date': d, 'value': val, 'known_at': r['known_at'], 'rev': int(r['rev'])})
        out[sid] = rows
    return out


# ── 사건(events) ──
def _norm_event(e):
    e = dict(e)
    for k in ('id', 'src', 'kind', 'known_at'):
        if not e.get(k):
            raise ValueError(f'사건에 {k}가 없음: {e.get("id")}')
    e.setdefault('date', str(e['known_at'])[:10])
    e['syms'] = sorted(set(e.get('syms') or []))
    e['axis'] = sorted(set(e.get('axis') or []))
    if e.get('grade') and e['grade'] not in GRADES:
        raise ValueError(f'등급은 A~D: {e["grade"]}')
    if 'private' not in e:
        e['private'] = e['src'] not in PUBLIC_SRC
    e.setdefault('got_at', _now())
    return e


def _event_ids(day_file):
    ids = set()
    if os.path.exists(day_file):
        for line in open(day_file, encoding='utf-8'):
            try:
                ids.add(json.loads(line)['id'])
            except (ValueError, KeyError):
                pass
    return ids


def put_events(events):
    """같은 id는 한 번만. 더한 수를 돌려준다."""
    n, cache = 0, {}
    for e in events:
        e = _norm_event(e)
        day = _ts(e['known_at']).astimezone(KST).date().isoformat()
        f = os.path.join(root(), 'events', f'{day}.jsonl')
        if f not in cache:
            cache[f] = _event_ids(f)
        if e['id'] in cache[f]:
            continue
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, 'a', encoding='utf-8') as fh:
            fh.write(json.dumps(e, ensure_ascii=False) + '\n')
        cache[f].add(e['id'])
        n += 1
    return n


def get_events(kinds=None, syms=None, axis=None, grade=None, since=None, until=None, asof=None, public_only=False):
    """조건에 맞는 사건 목록(known_at 순). grade='B'면 A·B까지. since/until은 KST 날짜(YYYY-MM-DD)."""
    lim = _ts(asof) if asof else None
    kinds = set([kinds] if isinstance(kinds, str) else kinds or [])
    syms = set([syms] if isinstance(syms, str) else syms or [])
    axes = set([axis] if isinstance(axis, str) else axis or [])
    gmax = GRADES.index(grade) if grade else None
    out = []
    for f in sorted(glob.glob(os.path.join(root(), 'events', '*.jsonl'))):
        day = os.path.basename(f)[:10]
        if (since and day < since) or (until and day > until):
            continue
        for line in open(f, encoding='utf-8'):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if kinds and e.get('kind') not in kinds:
                continue
            if syms and not syms & set(e.get('syms') or []):
                continue
            if axes and not axes & set(e.get('axis') or []):
                continue
            if gmax is not None and (not e.get('grade') or GRADES.index(e['grade']) > gmax):
                continue
            if public_only and e.get('private', True):
                continue
            if lim and _ts(e['known_at']) > lim:
                continue
            out.append(e)
    return sorted(out, key=lambda e: str(e['known_at']))


# ── 일정(calendar) ──
def put_calendar(items, src):
    """그 원천의 앞으로 일정을 통째로 바꾼다. items: [{date, time?, kind:'earnings'|'macro'|…, title, syms?, est?}]"""
    p = os.path.join(root(), 'calendar', 'upcoming.json')
    cur = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {'items': []}
    keep = [i for i in cur.get('items', []) if i.get('src') != src]
    for i in items:
        keep.append(dict(i, src=src))
    cur = {'updated': _now(), 'items': sorted(keep, key=lambda i: (i['date'], i.get('time') or ''))}
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(cur, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return len(items)


def get_calendar(days=7, kinds=None, today=None):
    p = os.path.join(root(), 'calendar', 'upcoming.json')
    if not os.path.exists(p):
        return []
    t0 = today or dt.datetime.now(KST).date().isoformat()
    t1 = (dt.date.fromisoformat(t0) + dt.timedelta(days=days)).isoformat()
    kinds = set([kinds] if isinstance(kinds, str) else kinds or [])
    return [i for i in json.load(open(p, encoding='utf-8')).get('items', [])
            if t0 <= i['date'] <= t1 and (not kinds or i.get('kind') in kinds)]


# ── 등록부·공통 키 ──
def register(sid, **kw):
    """core/series/registry.json에 지표 한 줄(있으면 고침). kw: src, unit, freq, axis, expect, stage, history, note"""
    p = os.path.join(HUB, 'core', 'series', 'registry.json')
    reg = json.load(open(p, encoding='utf-8'))
    rows = [r for r in reg.get('series', []) if r.get('id') != sid]
    rows.append(dict({'id': sid, 'stage': '관찰'}, **kw))
    reg['series'] = sorted(rows, key=lambda r: r['id'])
    open(p, 'w', encoding='utf-8').write(json.dumps(reg, ensure_ascii=False, indent=1) + '\n')


def build_symbols():
    """core/data/symbols.json — 앱들이 함께 쓰는 종목 키. cik는 feed-sec이 채운다(3번)."""
    p = os.path.join(HERE, 'symbols.json')
    old = {s['sym']: s for s in json.load(open(p, encoding='utf-8')).get('symbols', [])} if os.path.exists(p) else {}
    idx = json.load(open(os.path.join(HUB, 'chart', 'data', 'index.json'), encoding='utf-8')).get('list', [])
    etf = json.load(open(os.path.join(HUB, 'core', 'model', 'universe.json'), encoding='utf-8')).get('etf', [])
    out = {}
    for x in idx:
        if not x.get('top'):
            continue
        s = old.get(x['t'], {})
        out[x['t']] = {'sym': x['t'], 'name': x.get('n'), 'type': 'stock', 'sector': x.get('s'),
                       'cik': s.get('cik'), 'axis': s.get('axis', []), 'industry': s.get('industry'),
                       'toss': s.get('toss'), 'kis': s.get('kis'), 'name_ko': s.get('name_ko')}
    for t in etf:
        s = old.get(t, {})
        out.setdefault(t, {'sym': t, 'type': 'etf', 'axis': s.get('axis', []), 'name': s.get('name'), 'name_ko': s.get('name_ko')})
    for t, s in old.items():   # 손으로 더한 감시 종목은 지우지 않는다
        out.setdefault(t, s)
    doc = {'_설명': '공통 종목 키(새 판 2번). 시총 100위(Picker top) + 모델 ETF + 손으로 더한 감시 종목. axis는 ai|semi|cyber — 논리 카드(4번)에서 정한다. cik는 feed-sec(3번)이 채운다.',
           'updated': _now()[:10], 'symbols': sorted(out.values(), key=lambda s: s['sym'])}
    open(p, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    return len(out)


def status():
    r = root()
    ser = glob.glob(os.path.join(r, 'series', '*.csv'))
    ev = glob.glob(os.path.join(r, 'events', '*.jsonl'))
    n_ev = sum(1 for f in ev for _ in open(f, encoding='utf-8'))
    cal = os.path.join(r, 'calendar', 'upcoming.json')
    return {'root': r, 'series_files': len(ser), 'event_days': len(ev), 'events': n_ev,
            'calendar_items': len(json.load(open(cal)).get('items', [])) if os.path.exists(cal) else 0}


def selftest():
    import tempfile
    os.environ['SEOKS_DATA_DIR'] = tempfile.mkdtemp()
    assert put_series('fred:TEST', [{'date': '2026-11-01', 'value': 1.0, 'known_at': '2026-11-02T08:30:00-05:00'}]) == 1
    assert put_series('fred:TEST', [{'date': '2026-11-01', 'value': 1.0}]) == 0           # 같은 값 → 건너뜀
    assert put_series('fred:TEST', [{'date': '2026-11-01', 'value': 1.2, 'known_at': '2026-12-01T08:30:00-05:00'}]) == 1  # 수정치
    assert get_series('fred:TEST')['fred:TEST'][0]['value'] == 1.2
    assert get_series('fred:TEST', asof='2026-11-15')['fred:TEST'][0]['value'] == 1.0   # 그때 알던 값
    e = {'id': 'sec:0001', 'src': 'sec', 'kind': '8k_earnings', 'known_at': '2026-11-20T16:05:00-05:00', 'syms': ['NVDA'], 'axis': ['semi', 'ai'], 'grade': 'A', 'title': 't'}
    assert put_events([e, e]) == 1
    assert get_events(kinds='8k_earnings', axis='semi')[0]['private'] is False
    assert put_events([{'id': 'tg:1', 'src': 'telegram', 'kind': 'report', 'known_at': '2026-11-21T09:00:00+09:00', 'grade': 'B'}]) == 1
    assert len(get_events(public_only=True)) == 1 and len(get_events(grade='A')) == 1
    put_calendar([{'date': '2099-01-02', 'kind': 'earnings', 'title': 'x', 'syms': ['NVDA']}], 'nasdaq')
    assert get_calendar(days=3, today='2099-01-01')[0]['src'] == 'nasdaq'
    print('selftest 통과')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'status'
    if cmd == 'selftest':
        selftest()
    elif cmd == 'symbols':
        print('공통 종목 키', build_symbols(), '개')
    else:
        print(json.dumps(status(), ensure_ascii=False))
