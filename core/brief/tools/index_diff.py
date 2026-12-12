#!/usr/bin/env python3
"""지수 변경 놓침 막기 — 선정 때 발표 식별자 집합 보관 → 06:20·07:40 수집 뒤 차집합 (GPT 검토 반영 결정 8번, 2026-12-13).

범위(rules_by_date.json index_scope, 12/15 판부터) = '판 08:30 기준 36시간' ∪ '직전 성공 잠금(core/brief/locked/<앞 판>.json locked_at) 이후 미처리'.
미처리 = 앞 판 잠긴 글(title·fact·grid.title)이 그 발표를 다루지 않은 것(index_watch.mentions — 티커 또는 지수 이름+변경 낱말).
토요일 판 → 화요일 판처럼 36시간이 비는 휴간 구간도 '직전 잠금 이후'로 메운다.

    python3 core/brief/tools/index_diff.py scope --date D                      # 그 판 범위의 발표 목록(지수별 묶음)
    python3 core/brief/tools/index_diff.py diff  --date D --slate D/slate.json [--front H] [--out D/index-diff.json]
        # slate의 index_ids(05:40 선정 때 본 발표)와 지금 index_changes.json 범위의 차집합 → 편집 진행이 누락분만 배정
        # 끝 코드 0 = 새 발표 없음(또는 대기판이 이미 다룸) · 2 = 배정할 새 발표 있음(목록 출력)
    python3 core/brief/tools/index_diff.py late  --date D [--out …]          # 08:40 늦은 재료 감사 — 잠긴(공개) 판이 범위 발표를 다뤘나 → 낮 개정판 후보
    python3 core/brief/tools/index_diff.py selftest
코드는 순서·목록만 낸다(판단 문장 없음). 표준 라이브러리만.
"""
import argparse
import datetime as dt
import glob
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import edrules  # noqa: E402

INDEX_FILE = os.path.join(HUB, 'core', 'data', 'index_changes.json')
LOCKED = os.path.join(HUB, 'core', 'brief', 'locked')
EDITIONS = os.path.join(HUB, 'core', 'brief', 'editions')
KST = dt.timezone(dt.timedelta(hours=9))
_IX = [None]


def ix():
    if _IX[0] is None:
        spec = importlib.util.spec_from_file_location('index_watch', os.path.join(HUB, 'core', 'data', 'index_watch.py'))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _IX[0] = m
    return _IX[0]


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def texts_of(front):
    out = []
    for h in (front or {}).get('hot') or []:
        if not isinstance(h, dict):
            continue
        fact = h.get('fact')
        parts = [h.get('title')] + (list(fact) if isinstance(fact, list) else [fact])
        if isinstance(h.get('grid'), dict):
            parts.append(h['grid'].get('title'))
        out.append(' '.join(str(x) for x in parts if x))
    return out


def prev_lock(ed, locked_dir=LOCKED):
    """판 ed 앞의 마지막 성공 잠금 → (판 날짜, locked_at datetime, front) 또는 (None, None, None)."""
    names = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(locked_dir, '????-??-??.json')))
    prev = [n for n in names if n < str(ed)[:10]]
    if not prev:
        return None, None, None
    d = jload(os.path.join(locked_dir, prev[-1] + '.json'), {}) or {}
    try:
        at = dt.datetime.fromisoformat(d.get('locked_at'))
        at = at if at.tzinfo else at.replace(tzinfo=KST)
    except (TypeError, ValueError):
        at = None
    return prev[-1], at, d.get('front') or {}


def covers(g, text):
    """이 발표(묶음)를 글이 다뤘나 — 티커가 있는 발표는 티커가 글에 있어야(같은 지수의 다른 편입 기사로 대신하지 않게), 없으면 지수 이름+변경 낱말."""
    import re
    tk = g.get('tickers') or []
    if tk:
        return any(re.search(rf'(?<![A-Za-z]){re.escape(t)}(?![A-Za-z])', str(text or '')) for t in tk)
    return ix().mentions(g, text)


def _group_of(x):
    return {'index': x.get('index'), 'tickers': x.get('tickers') or [],
            'aliases': list(getattr(ix(), 'ALIASES', {}).get(x.get('index'), [x.get('index')]))}


def scope_items(ed, doc=None, locked_dir=LOCKED, now=None):
    """판 범위 발표(dict 목록, id 중복 없음) — 36시간 ∪ 직전 성공 잠금 이후 미처리. 각 항목에 'why': '36h'|'since_lock'."""
    doc = doc if doc is not None else (jload(INDEX_FILE, {}) or {})
    sc = edrules.get('index_scope', ed, None) or {'hours': 36, 'since_last_lock': False}
    ref = ix().edition_ref(ed)
    lo = ref - dt.timedelta(hours=int(sc.get('hours') or 36))
    p_ed, p_at, p_front = prev_lock(ed, locked_dir) if sc.get('since_last_lock') else (None, None, None)
    p_texts = texts_of(p_front)
    out, seen = [], set()
    for x in doc.get('items') or []:
        try:
            pub = dt.datetime.fromisoformat(x.get('pub'))
        except (TypeError, ValueError):
            continue
        if not x.get('id') or x['id'] in seen or pub > ref:
            continue
        why = None
        if pub >= lo:
            why = '36h'
        elif p_at is not None and pub >= p_at and not any(covers(_group_of(x), t) for t in p_texts):
            why = 'since_lock'
        if why:
            seen.add(x['id'])
            out.append(dict(x, why=why))
    return out, {'ref': ref.isoformat(timespec='minutes'), 'lo': lo.isoformat(timespec='minutes'), 'prev_lock': p_ed,
                 'prev_lock_at': p_at.isoformat(timespec='minutes') if p_at else None}


def groups(ed, doc=None, locked_dir=LOCKED):
    """brief_select·checks가 쓰는 지수별 묶음(index_watch.for_edition 모양) — 범위만 '36시간 ∪ 직전 잠금 이후 미처리'로."""
    its, _ = scope_items(ed, doc, locked_dir)
    return ix().for_edition(ed, doc={'items': its}, hours=24 * 60)


def ids(ed, doc=None, locked_dir=LOCKED):
    return sorted(x['id'] for x in scope_items(ed, doc, locked_dir)[0])


def diff(ed, slate_doc, front=None, doc=None, locked_dir=LOCKED):
    """slate가 본 발표(index_ids) 밖의 새 발표 → 지수별 [{index, tier, kinds, ids, tickers, rep, covered}]. covered = 대기판이 이미 다룸."""
    seen = set((slate_doc or {}).get('index_ids') or [])
    its, meta = scope_items(ed, doc, locked_dir)
    new = [x for x in its if x['id'] not in seen]
    g = ix().for_edition(ed, doc={'items': new}, hours=24 * 60) if new else []
    tx = texts_of(front)
    for x in g:
        x['covered'] = any(covers(x, t) for t in tx)
    return g, dict(meta, seen=len(seen), now=len(its), new=len(new))


def late(ed, doc=None, locked_dir=LOCKED, editions=EDITIONS):
    """08:40 늦은 재료 감사 — 잠긴(공개) 판이 범위의 major 발표를 다뤘나. → (miss 묶음, meta). miss가 있으면 낮 개정판 후보."""
    e = jload(os.path.join(editions, f'{ed}.json')) or jload(os.path.join(locked_dir, f'{ed}.json')) or {}
    tx = texts_of(e.get('front'))
    g = groups(ed, doc, locked_dir)
    miss = [x for x in g if not any(covers(x, t) for t in tx)]
    revs = [r for r in e.get('revisions') or [] if isinstance(r, dict) and r.get('kind') == '개정판']
    win = edrules.get('revise_window', ed, None) or {}
    return miss, {'edition': bool(e), 'groups': len(g), 'major_miss': sum(1 for x in miss if x.get('tier') == 'major'),
                  'revised_today': len(revs), 'revise_max': win.get('max', 1), 'revise_until': win.get('until', '13:00')}


def _brief(g):
    return {k: g.get(k) for k in ('index', 'tier', 'kinds', 'ids', 'tickers', 'rep', 'covered') if k in g}


def selftest():
    import tempfile
    tmp = tempfile.mkdtemp()
    ld = os.path.join(tmp, 'locked')
    os.makedirs(ld)
    # 12/12(토) 판 잠금 08:20, 다음 판 12/15(화) — 36시간 창(12/13 20:30~12/15 08:30) 밖 12/12 09:00 발표는 since_lock으로 들어와야 함
    json.dump({'locked_at': '2026-12-12T08:20+09:00', 'front': {'hot': [{'title': '엔비디아 실적', 'fact': ['가']}]}},
              open(os.path.join(ld, '2026-12-12.json'), 'w'))
    doc = {'items': [
        {'id': 'ix:a', 'index': 'S&P 500', 'tier': 'major', 'kind': '편입', 'title': 'X joins S&P 500', 'src': 'PR Newswire', 'pub': '2026-12-12T09:00+09:00', 'tickers': ['XYZ']},
        {'id': 'ix:b', 'index': 'Nasdaq-100', 'tier': 'major', 'kind': '편입', 'title': 'Y joins Nasdaq-100', 'src': 'GlobeNewswire', 'pub': '2026-12-14T22:00+09:00', 'tickers': ['YY']},
        {'id': 'ix:c', 'index': 'Russell 2000', 'tier': 'minor', 'kind': '정기 변경', 'title': 'Russell rebalance', 'src': 'x', 'pub': '2026-12-11T09:00+09:00', 'tickers': []},
        {'id': 'ix:d', 'index': 'S&P 500', 'tier': 'major', 'kind': '편출', 'title': 'Z leaves S&P 500', 'src': 'x', 'pub': '2026-12-15T07:50+09:00', 'tickers': ['ZZ']},
    ]}
    its, meta = scope_items('2026-12-15', doc, ld)
    got = {x['id']: x['why'] for x in its}
    assert got == {'ix:a': 'since_lock', 'ix:b': '36h', 'ix:d': '36h'}, got   # ix:c는 잠금 전 → 범위 밖
    # 05:40 slate가 본 것: a·b → 07:40 뒤 d가 새로 → 차집합 d 하나
    g, m = diff('2026-12-15', {'index_ids': ['ix:a', 'ix:b']}, {'hot': [{'title': 'S&P 500 편입 X', 'fact': ['XYZ 편입']}]}, doc, ld)
    assert [x['ids'] for x in g] == [['ix:d']] and g[0]['covered'] is False and m['new'] == 1, (g, m)
    g2, _ = diff('2026-12-15', {'index_ids': ['ix:a', 'ix:b']}, {'hot': [{'title': 'Z S&P 500 편출', 'fact': ['ZZ 빠짐']}]}, doc, ld)
    assert g2[0]['covered'] is True
    # 앞 판이 이미 다룬 발표는 since_lock으로 다시 안 들어옴
    json.dump({'locked_at': '2026-12-12T08:20+09:00', 'front': {'hot': [{'title': 'XYZ S&P 500 편입', 'fact': ['가']}]}},
              open(os.path.join(ld, '2026-12-12.json'), 'w'))
    assert 'ix:a' not in {x['id'] for x in scope_items('2026-12-15', doc, ld)[0]}
    # 12/14 판 이전 규칙(index_scope 없음) → 36시간만
    assert {x['id'] for x in scope_items('2026-12-14', doc, ld)[0]} <= {'ix:b', 'ix:c', 'ix:a'}
    print('index_diff selftest 통과 — 36시간 ∪ 직전 잠금 이후 미처리 · 차집합 · 대기판이 다룬 것 표시')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['scope', 'diff', 'late', 'selftest'])
    ap.add_argument('--date')
    ap.add_argument('--slate')
    ap.add_argument('--front')
    ap.add_argument('--out')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        selftest()
        return 0
    if not a.date:
        print('--date 필요')
        return 1
    rc = 0
    if a.cmd == 'scope':
        its, meta = scope_items(a.date)
        out = {'ed': a.date, **meta, 'ids': [x['id'] for x in its], 'groups': [_brief(g) for g in groups(a.date)]}
    elif a.cmd == 'diff':
        sl = jload(a.slate, {}) if a.slate else {}
        fr = jload(a.front, {}) if a.front else None
        if isinstance(fr, dict) and 'front' in fr:
            fr = fr['front']
        g, meta = diff(a.date, sl, fr)
        todo = [x for x in g if not x.get('covered')]
        out = {'ed': a.date, 'at': dt.datetime.now(KST).isoformat(timespec='minutes'), **meta, 'new': [_brief(x) for x in g], 'todo': len(todo),
               '_설명': '05:40 slate 뒤 새로 들어온 지수 발표 — covered=false만 편집 진행이 배정(기존 기사 갱신 또는 새 건). RUN-front 2·5절'}
        rc = 2 if todo else 0
        print(f"지수 차집합 {a.date} — 선정 때 {meta['seen']} · 지금 {meta['now']} · 새로 {meta['new']} · 배정할 것 {len(todo)}", file=sys.stderr)
    else:
        miss, meta = late(a.date)
        out = {'ed': a.date, 'at': dt.datetime.now(KST).isoformat(timespec='minutes'), **meta, 'miss': [_brief(x) for x in miss]}
        rc = 2 if meta['major_miss'] and meta['revised_today'] < meta['revise_max'] else 0
        print(f"늦은 재료 감사 {a.date} — 범위 {meta['groups']} · 빠짐 {len(miss)}(major {meta['major_miss']}) · 개정판 {meta['revised_today']}/{meta['revise_max']}", file=sys.stderr)
    s = json.dumps(out, ensure_ascii=False, indent=1)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        open(a.out, 'w', encoding='utf-8').write(s + '\n')
    else:
        print(s)
    return rc


if __name__ == '__main__':
    sys.exit(main())
