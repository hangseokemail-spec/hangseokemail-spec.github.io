#!/usr/bin/env python3
"""텔레그램 방 성적표 — D-hq-2026-12-09-6 4번(석스님 12/9 18:35 "나머진 로직으로 돌려..셀렉션에 로직이 있어야 해").

preempt(23:45) 뒤 서버 brain-preempt가 이어서 돌린다(토큰 0, 코드만).
읽기: 비공개 장부 L/digest/day/<날짜>/am|pm.json 카드 · L/digest/preempt.jsonl(선점 채점 줄) · core/thesis/lead_src.json · core/brief/pick_rooms.json
쓰기: core/thesis/rooms_score.json(공개 — 숫자만). 지정 방(pick_rooms)은 match 이름, 나머지 방은 'private:<번호>'(이름 해시 4자리).

방마다: 카드 수 · 논리 글(view 2↑) 비율 · view 3 전망(lead) 수 · 채점된 줄(라벨 익은 것) · 적중(Y4=1 사후 중요) · 선점(판정 '선점 적중') · lead_src 사후 평균.
주(월요일 시작)마다 같은 값을 쌓아, 지정 방이 4주 연속 '다른 방 평균' 적중률보다 낮으면 alert(자동으로 빼지 않음 — 석스님 지정, hq 편지는 brain-preempt가 alert를 보고 한 장).

    LEDGER_DIR=... python3 core/thesis/rooms_score.py run [--since 2026-12-01] [--until YYYY-MM-DD]
    python3 core/thesis/rooms_score.py selftest
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, 'rooms_score.json')
LEAD_SRC = os.path.join(HERE, 'lead_src.json')
PICK = os.path.join(HUB, 'core', 'brief', 'pick_rooms.json')
HQ_INBOX = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox')
KST = dt.timezone(dt.timedelta(hours=9))
ALERT_WEEKS = 4
MIN_SCORED = 3        # 그 주 방 적중률을 셀 최소 채점 줄


def _load(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def _flat(s):
    return ''.join(str(s or '').split())


def tg_rooms(c):
    """카드의 텔레그램 방 이름 목록(src_key 'telegram:<방>'·src[].src_key)."""
    out = []
    keys = [c.get('src_key')] + [x.get('src_key') for x in c.get('src') or [] if isinstance(x, dict)]
    for k in keys:
        k = str(k or '')
        if k.startswith('telegram:') or k.startswith('tg:'):
            nm = k.split(':', 1)[1].strip()
            if nm and nm not in out:
                out.append(nm)
    return out


def label_of(name, rooms):
    """공개 이름 — 지정 방은 match, 나머지는 private:<해시 4자리>."""
    f = _flat(name)
    for r in rooms:
        if any(k and _flat(k) in f for k in (r.get('match'), r.get('alias'))):
            return r['match'], True
    return 'private:' + str(int(hashlib.sha1(f.encode('utf-8')).hexdigest()[:8], 16) % 10000).zfill(4), False


def week_of(day):
    d = dt.date.fromisoformat(day[:10])
    return (d - dt.timedelta(days=d.weekday())).isoformat()


def card_key(c):
    return c.get('id') or c.get('event_id') or (c.get('report') or {}).get('rid')


def score(cards_by_day, recs, lead_src, rooms, asof):
    rec_by = {}
    for r in recs:
        rec_by.setdefault(r.get('card'), r)
    agg, weeks = {}, {}

    def slot(lbl, pick):
        return agg.setdefault(lbl, {'pick': pick, 'cards': 0, 'view_n': 0, 'logic': 0, 'view3_lead': 0, 'scored': 0, 'hit': 0, 'preempt': 0,
                                    'post': None})

    for day in sorted(cards_by_day):
        for c in cards_by_day[day]:
            if not isinstance(c, dict):
                continue
            names = tg_rooms(c)
            if not names:
                continue
            k = card_key(c)
            r = rec_by.get(k) or rec_by.get(c.get('event_id'))
            v = c.get('view')
            for nm in names:
                lbl, pk = label_of(nm, rooms)
                a = slot(lbl, pk)
                a['cards'] += 1
                if isinstance(v, (int, float)):
                    a['view_n'] += 1
                    a['logic'] += 1 if v >= 2 else 0
                    a['view3_lead'] += 1 if v >= 3 and isinstance(c.get('lead'), dict) else 0
                y = ((r or {}).get('label') or {}).get('Y4')
                if y is not None:
                    a['scored'] += 1
                    a['hit'] += 1 if y == 1 else 0
                    a['preempt'] += 1 if r.get('verdict') == '선점 적중' else 0
                    w = weeks.setdefault(week_of(day), {}).setdefault(lbl, [0, 0, pk])
                    w[0] += 1
                    w[1] += 1 if y == 1 else 0
                ab = (lead_src.get('src') or {}).get('telegram:' + nm)
                if ab and a['post'] is None:
                    a['post'] = round(ab[0] / (ab[0] + ab[1]), 3)
    rows = []
    for lbl, a in agg.items():
        rows.append({'room': lbl, 'pick': a['pick'], 'cards': a['cards'],
                     'logic_ratio': round(a['logic'] / a['view_n'], 3) if a['view_n'] else None,
                     'view3_lead': a['view3_lead'], 'scored': a['scored'],
                     'hit_rate': round(a['hit'] / a['scored'], 3) if a['scored'] else None,
                     'preempt': a['preempt'], 'lead_src_post': a['post']})
    rows.sort(key=lambda x: (not x['pick'], -x['cards'], x['room']))
    # 주별 — 지정 방 적중률 vs 다른 방 평균
    wk = []
    for w in sorted(weeks):
        others = [h / n for lbl, (n, h, pk) in weeks[w].items() if not pk and n >= MIN_SCORED]
        avg = round(sum(others) / len(others), 3) if others else None
        picks = {lbl: round(h / n, 3) for lbl, (n, h, pk) in weeks[w].items() if pk and n >= MIN_SCORED}
        wk.append({'week': w, 'others_avg': avg, 'pick': picks})
    alert = []
    for r in rooms:
        streak = 0
        for w in wk:
            v = w['pick'].get(r['match'])
            if v is None or w['others_avg'] is None:
                continue
            streak = streak + 1 if v < w['others_avg'] else 0
        if streak >= ALERT_WEEKS:
            alert.append({'room': r['match'], 'weeks': streak})
    return {'asof': asof, 'rooms': rows, 'weeks': wk[-12:], 'alert': alert,
            '_설명': '텔레그램 방 성적표(D-hq-2026-12-09-6) — 숫자만, 비공개 방은 private:<번호>. 적중 = 선점 채점 Y4(4주 사후 중요)=1, '
                     '선점 = 판정 "선점 적중", logic_ratio = judge view 2↑ 비율(12/10부터). alert = 지정 방이 4주 연속 다른 방 평균보다 낮음(자동으로 빼지 않음 — 석스님께 보고).'}


def hq_letter(doc):
    """alert가 있으면 그 주에 한 장만(같은 이름 파일이 있으면 안 씀)."""
    if not doc.get('alert'):
        return None
    wk = week_of(doc['asof']).replace('-', '')
    p = os.path.join(HQ_INBOX, f'{wk}-0000-rooms-지정방부진.md')
    if os.path.exists(p) or os.path.exists(os.path.join(HQ_INBOX, 'done', os.path.basename(p))):
        return None
    os.makedirs(HQ_INBOX, exist_ok=True)
    body = '\n'.join(f'- {a["room"]}: {a["weeks"]}주 연속 다른 방 평균 적중률보다 낮음' for a in doc['alert'])
    open(p, 'w', encoding='utf-8').write(
        f'# 지정 방 4주 연속 부진 — 석스님께 보고(자동으로 빼지 않음)\n- 보낸 곳: 서버 brain-preempt(rooms_score)\n- 받는 곳: hq\n- 급함: 다음 정기\n- 종류: 보고\n\n{body}\n\n'
        f'- 숫자: core/thesis/rooms_score.json · 결정 D-hq-2026-12-09-6\n- 대안: ① 그대로 둠(석스님 지정 유지) ② 가산 bonus 절반 ③ judge 자리 seats 줄이기 — 석스님 결정.\n')
    return p


def run(since, until, root):
    rooms = (_load(PICK, {}) or {}).get('rooms') or []
    cards_by_day = {}
    d = dt.date.fromisoformat(since)
    while d.isoformat() <= until:
        cs = []
        for k in ('am', 'pm'):
            x = _load(os.path.join(root, 'digest', 'day', d.isoformat(), f'{k}.json'))
            cs += (x.get('cards') if isinstance(x, dict) else x) or []
        if cs:
            cards_by_day[d.isoformat()] = cs
        d += dt.timedelta(days=1)
    recs = []
    p = os.path.join(root, 'digest', 'preempt.jsonl')
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            try:
                recs.append(json.loads(ln))
            except ValueError:
                pass
    doc = score(cards_by_day, recs, _load(LEAD_SRC, {}) or {}, rooms, until)
    json.dump(doc, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    lt = hq_letter(doc)
    print(json.dumps({'asof': until, 'rooms': len(doc['rooms']), 'pick': [r['room'] for r in doc['rooms'] if r['pick']],
                      'alert': doc['alert'], 'letter': bool(lt)}, ensure_ascii=False))
    return 0


def selftest():
    rooms = [{'match': '루팡'}, {'match': '이그전', 'alias': '이은택의 그림 전략'}]
    days = ['2026-12-01', '2026-12-08', '2026-12-15', '2026-12-22']
    cards, recs = {}, []
    for di, day in enumerate(days):
        cs = []
        for j in range(4):
            for nm, y in (('루팡', 0), ('비밀방', 1), ('이은택의 그림 전략', 1)):
                cid = f'{nm}-{di}-{j}'
                cs.append({'id': cid, 'src': [{'src_key': f'telegram:{nm}', 'name': nm}], 'view': 3 if j == 0 else 1,
                           'lead': {'from': 'a', 'to': 'b'} if j == 0 else None})
                recs.append({'card': cid, 'label': {'Y4': y}, 'verdict': '선점 적중' if y else '보통'})
        cards[day] = cs
    doc = score(cards, recs, {'src': {'telegram:루팡': [4, 2]}}, rooms, '2026-12-28')
    by = {r['room']: r for r in doc['rooms']}
    assert set(by) == {'루팡', '이그전', label_of('비밀방', rooms)[0]} and label_of('비밀방', rooms)[0].startswith('private:')
    assert '비밀방' not in json.dumps(doc, ensure_ascii=False)                    # 비공개 방 이름은 안 나감
    assert by['루팡']['cards'] == 16 and by['루팡']['logic_ratio'] == 0.25 and by['루팡']['view3_lead'] == 4 and by['루팡']['lead_src_post'] == 0.667
    assert by['이그전']['hit_rate'] == 1.0 and by['이그전']['preempt'] == 16
    assert doc['alert'] == [{'room': '루팡', 'weeks': 4}], doc['alert']           # 루팡만 4주 연속 다른 방 평균보다 낮음
    assert [r['room'] for r in doc['rooms']][:2] == ['루팡', '이그전']
    print('rooms_score selftest 통과 —', json.dumps({k: by['루팡'][k] for k in ('cards', 'hit_rate', 'logic_ratio')}, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--since', default='2026-12-01')
    r.add_argument('--until')
    sub.add_parser('selftest')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        return selftest()
    root = os.environ.get('LEDGER_DIR')
    if not root or not os.path.isdir(root):
        print('LEDGER_DIR가 없음 — 서버에서 돌린다', file=sys.stderr)
        return 2
    return run(a.since, a.until or dt.datetime.now(KST).strftime('%Y-%m-%d'), root)


if __name__ == '__main__':
    sys.exit(main())
