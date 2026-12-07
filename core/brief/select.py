#!/usr/bin/env python3
"""편협 방지 선정 — 핫이슈 8(축 밖 ≥3)·변방 5건 (S2 5절, 계약 CONTRACT.md 4절).

    python3 core/brief/select.py slate --cards am.json [더 …] [--gist gist.json] [--edition 2026-12-08] [--n 8] [--out slate.json]
    python3 core/brief/select.py check <slate.json|front.json> [--n 8]        # 끝 코드 0 통과, 1 실패
    python3 core/brief/select.py fringe --merged merged.json [--cards am.json] [--out fringe.json]
    python3 core/brief/select.py selftest

slate 규칙(코드 — 문장은 쓰지 않음):
 1. 카드(type event·report·fringe) score 순(같으면 conf) 상위 n.
 2. 축 밖(axis==[]) 수가 min_off(core/brief/balance.json, 없으면 3)보다 적으면 축 안 최하위를 축 밖 후보(score ≥ 40) 상위로 바꾼다.
 3. 그래도 모자라면 창문 실(window·thr win-*) 72시간 카드 → 그래도 모자라면 '창문 메모' 자리(memo, 실 id만 — 기자가 채움).
 4. 자리마다 배정: 축 semi·ai·cyber → '축 기자 <축>', 축 밖 매크로·정책·지정학·에너지 창문 → '창문 기자 매크로·정책', 나머지 → '창문 기자 산업·소비·해외'.
fringe 규칙: 축 밖, 하·중, 상위 3 소스 밖, 산업이 서로 다르게 최대 5건(다양성 탐욕 선택).
"""
import argparse, datetime as dt, json, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
MIN_OFF_DEFAULT = 3
OFF_SCORE_MIN = 40
MACRO_WIN = {'win-macro', 'win-policy', 'win-geo', 'win-energy'}
MACRO_CLS = {'매크로', '전략'}
FRINGE_N = 5


def min_off():
    try:
        return int(json.load(open(os.path.join(HERE, 'balance.json'), encoding='utf-8')).get('min_off', MIN_OFF_DEFAULT))
    except (OSError, ValueError, TypeError):
        return MIN_OFF_DEFAULT


def load_cards(paths):
    out, seen = [], set()
    for p in paths or []:
        try:
            d = json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError):
            continue
        lst = d if isinstance(d, list) else (d.get('cards') or d.get('items') or [])
        for c in lst:
            if isinstance(c, dict) and c.get('event_id') and c['event_id'] not in seen:
                seen.add(c['event_id'])
                out.append(c)
    return out


def _win(c):
    w = c.get('window')
    if w:
        return w
    for t in c.get('thr') or []:
        if str(t).startswith('win-'):
            return t
    return None


def assign(slot):
    if slot.get('axis'):
        return f"축 기자 {slot['axis'][0]}"
    w = slot.get('window')
    if (w in MACRO_WIN) or (not w and slot.get('cls') in MACRO_CLS):
        return '창문 기자 매크로·정책'
    return '창문 기자 산업·소비·해외'


def _slot(c, memo=False):
    return {'card': c.get('event_id'), 'title': c.get('claim') or c.get('title') or '', 'axis': list(c.get('axis') or []),
            'off_axis': not c.get('axis'), 'window': _win(c), 'thr': list(c.get('thr') or []), 'cls': c.get('cls'),
            'score': c.get('score', 0), 'conf': c.get('conf', 50), 'memo': memo}


def _key(c):
    return (-(c.get('score') or 0), -(c.get('conf') or 0), str(c.get('event_id')))


def _recent(c, edition, hours=72):
    t = c.get('made_at') or c.get('known_at')
    if not t or not edition:
        return True
    try:
        tt = dt.datetime.fromisoformat(str(t))
        tt = tt if tt.tzinfo else tt.replace(tzinfo=KST)
        end = dt.datetime.combine(dt.date.fromisoformat(edition), dt.time(8, 30), KST)
        return end - dt.timedelta(hours=hours) <= tt <= end
    except ValueError:
        return True


def slate(cards, n=8, need_off=None, edition=None, memo_threads=None):
    need_off = min_off() if need_off is None else need_off
    pool = sorted([c for c in cards if c.get('type', 'event') in ('event', 'report', 'fringe', None)], key=_key)
    pick = pool[:n]
    notes = []
    off = [c for c in pick if not c.get('axis')]
    if len(off) < need_off:
        cands = [c for c in pool[n:] if not c.get('axis') and (c.get('score') or 0) >= OFF_SCORE_MIN]
        if len(off) + len(cands) < need_off:   # 창문 실 72시간 카드
            extra = [c for c in pool[n:] if not c.get('axis') and c not in cands and _win(c) and _recent(c, edition)]
            cands += sorted(extra, key=_key)
        for c in cands:
            if len([x for x in pick if not x.get('axis')]) >= need_off:
                break
            ins = [x for x in pick if x.get('axis')]
            if len(pick) >= n and ins:
                low = sorted(ins, key=_key)[-1]
                pick.remove(low)
                notes.append(f"바꿈: {low.get('event_id')}(축 안 최하위) → {c.get('event_id')}(축 밖)")
            pick.append(c)
    slots = [_slot(c) for c in sorted(pick, key=_key)]
    short = need_off - sum(1 for s in slots if s['off_axis'])
    if short > 0:                               # 창문 메모 자리
        for t in (memo_threads or ['win-macro', 'win-energy', 'win-bio', 'win-consumer'])[:short]:
            ins = [s for s in slots if not s['off_axis']]
            if len(slots) >= n and ins:
                low = ins[-1]
                slots.remove(low)
                notes.append(f"바꿈: {low['card']}(축 안 최하위) → 창문 메모 {t}")
            slots.append({'card': None, 'title': '', 'axis': [], 'off_axis': True, 'window': t, 'thr': [t], 'cls': None,
                          'score': 0, 'conf': 0, 'memo': True})
            notes.append(f'창문 메모 자리: {t}(축 밖 후보 모자람)')
    for i, s in enumerate(slots, 1):
        s['rank'] = i
        s['assign'] = assign(s)
    return {'edition': edition, 'n': n, 'min_off': need_off, 'off_axis': sum(1 for s in slots if s['off_axis']),
            'slots': slots, 'notes': notes, 'made_at': dt.datetime.now(KST).isoformat(timespec='seconds')}


def check(doc, n=8, need_off=None):
    """slate.json 또는 front(hold/공개 판) 모두 받음. (통과, 문제 목록)"""
    need_off = min_off() if need_off is None else need_off
    if 'slots' in doc:
        items = doc['slots']
    else:
        front = doc.get('front', doc)
        items = front.get('hot') or []
    probs = []
    if len(items) != n:
        probs.append(f'핫이슈 {len(items)}건(기준 {n})')
    off = sum(1 for h in items if not h.get('axis'))
    if off < need_off:
        probs.append(f'축 밖 {off}건(최소 {need_off})')
    bad_flag = [h.get('rank') for h in items if bool(h.get('off_axis')) != (not h.get('axis'))]
    if bad_flag:
        probs.append(f'off_axis 표시와 axis가 어긋남: {bad_flag}')
    front = doc.get('front', doc) if 'slots' not in doc else {}
    st = front.get('street') if isinstance(front, dict) else None
    if st is not None and st and not any(s.get('same_as_us') is False for s in st) and not doc.get('checks', {}).get('street_note'):
        probs.append('증권가에 우리와 다른 시각 0편(후보 0이면 checks.street_note)')
    return (not probs), probs


def fringe(merged, cards=None, k=FRINGE_N):
    """merged(triage 결과).fringe_pool + 카드 중 type fringe·축 밖 낮은 score → 최대 k건."""
    pool = []
    for g in (merged or {}).get('fringe_pool', []):
        pool.append({'key': g.get('key'), 'line': g.get('line'), 'members': g.get('members', []), 'srcs': g.get('srcs', []),
                     'ind': (g.get('inds') or [g.get('key')])[0], 'lv': g.get('lv', 1), 'n': g.get('n', 1)})
    for c in cards or []:
        if not c.get('axis') and (c.get('type') == 'fringe' or (c.get('score') or 0) < OFF_SCORE_MIN):
            pool.append({'key': c.get('event_id'), 'line': c.get('claim', ''), 'members': [c.get('event_id')],
                         'srcs': [s.get('src_key') or s.get('name') for s in c.get('src') or []] or [c.get('src_key')],
                         'ind': (c.get('inds') or [c.get('cls')])[0], 'lv': 1, 'n': 1})
    cnt = Counter(s for p in pool for s in p['srcs'] if s)
    top3 = {s for s, _ in cnt.most_common(3)} if len(cnt) > 3 else set()
    pick, inds, srcs = [], set(), set()
    # 1차: 상위 3 소스 밖·산업 겹치지 않게, 2차: 산업만 겹치지 않게, 3차: 아무거나(모자랄 때)
    for rule in ('strict', 'ind', 'any'):
        for p in sorted(pool, key=lambda p: (p['lv'], -p['n'], str(p['key']))):
            if len(pick) >= k:
                break
            if p in pick:
                continue
            if rule == 'strict' and (set(p['srcs']) & top3 or p['ind'] in inds or set(p['srcs']) & srcs):
                continue
            if rule == 'ind' and p['ind'] in inds:
                continue
            pick.append(p)
            inds.add(p['ind'])
            srcs |= set(s for s in p['srcs'] if s)
    return {'n': len(pick), 'top3_sources': sorted(top3), 'fringe': pick}


def selftest():
    def card(i, score, axis=(), win=None, cls='산업'):
        return {'event_id': f'e{i}', 'claim': f'c{i}', 'type': 'event', 'score': score, 'conf': 80,
                'axis': list(axis), 'window': win, 'cls': cls, 'thr': []}
    # 축 밖 2건짜리 가짜 입력 → 3건으로 고쳐져야 한다
    cards = [card(1, 95, ['semi']), card(2, 90, ['ai']), card(3, 88, ['semi']), card(4, 85, ['cyber']),
             card(5, 80, ['ai']), card(6, 78, ['semi']), card(7, 75, [], 'win-macro', '매크로'), card(8, 70, [], 'win-bio'),
             card(9, 50, [], 'win-energy'), card(10, 30, [])]
    s = slate(cards, n=8, need_off=3)
    assert len(s['slots']) == 8 and s['off_axis'] == 3, s
    assert 'e6' not in [x['card'] for x in s['slots']] and 'e9' in [x['card'] for x in s['slots']], s['notes']
    ok, probs = check(s, n=8, need_off=3)
    assert ok, probs
    assert [x['assign'] for x in s['slots'] if x['card'] == 'e7'] == ['창문 기자 매크로·정책']
    # 축 밖 후보가 모자라면 창문 메모 자리
    s2 = slate(cards[:7], n=6, need_off=3)
    assert s2['off_axis'] == 3 and sum(1 for x in s2['slots'] if x['memo']) == 2, s2
    ok, probs = check({'front': {'hot': [{'rank': 1, 'axis': ['ai'], 'off_axis': False}] * 8}}, n=8, need_off=3)
    assert not ok and any('축 밖 0건' in p for p in probs)
    merged = {'fringe_pool': [{'key': f'k{i}', 'line': f'l{i}', 'members': [f'm{i}'], 'srcs': [src], 'inds': [ind], 'lv': 1, 'n': 1}
                              for i, (src, ind) in enumerate([('a', 'food'), ('a', 'ship'), ('a', 'steel'), ('b', 'food'), ('c', 'bio'),
                                                              ('d', 'auto'), ('e', 'game'), ('f', 'toy'), ('b', 'ship')])]}
    f = fringe(merged)
    assert f['n'] == 5 and len({p['ind'] for p in f['fringe']}) == 5, f
    print('select.py selftest 통과')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['slate', 'check', 'fringe', 'selftest'])
    ap.add_argument('path', nargs='?')
    ap.add_argument('--cards', nargs='*')
    ap.add_argument('--gist')
    ap.add_argument('--merged')
    ap.add_argument('--edition')
    ap.add_argument('--n', type=int, default=8)
    ap.add_argument('--min-off', type=int)
    ap.add_argument('--out')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        return selftest()
    if a.cmd == 'check':
        ok, probs = check(json.load(open(a.path, encoding='utf-8')), n=a.n, need_off=a.min_off)
        print('선정 검사 통과' if ok else '선정 검사 실패: ' + ' / '.join(probs))
        sys.exit(0 if ok else 1)
    if a.cmd == 'slate':
        doc = slate(load_cards(a.cards), n=a.n, need_off=a.min_off, edition=a.edition)
        msg = f"핫이슈 {len(doc['slots'])}(축 밖 {doc['off_axis']}/최소 {doc['min_off']}), 바꿈·메모 {len(doc['notes'])}"
    else:
        merged = json.load(open(a.merged, encoding='utf-8')) if a.merged else {}
        doc = fringe(merged, load_cards(a.cards))
        msg = f"변방 {doc['n']}건(상위 소스 제외 {doc['top3_sources']})"
    s = json.dumps(doc, ensure_ascii=False, indent=1)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        open(a.out, 'w', encoding='utf-8').write(s + '\n')
    else:
        print(s)
    print(msg, file=sys.stderr)


if __name__ == '__main__':
    main()
