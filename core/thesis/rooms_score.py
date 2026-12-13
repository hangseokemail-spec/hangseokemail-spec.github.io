#!/usr/bin/env python3
"""텔레그램 방 성적표 — D-hq-2026-12-09-6 4번(석스님 12/9 18:35 "나머진 로직으로 돌려..셀렉션에 로직이 있어야 해").

preempt(23:45) 뒤 서버 brain-preempt가 이어서 돌린다(토큰 0, 코드만).
읽기: 비공개 장부 L/digest/day/<날짜>/am|pm.json 카드 · L/digest/preempt.jsonl(선점 채점 줄) · core/thesis/lead_src.json · core/brief/pick_rooms.json
쓰기: core/thesis/rooms_score.json(공개 — 숫자만). 지정 방(pick_rooms)은 match 이름, 나머지 방은 합계 한 줄 'private:나머지'(12/9 동료 검토 — 해시 라벨 뺌).

방마다: 카드 수 · 논리 글(view 2↑) 비율 · view 3 전망(lead) 수 · 채점된 줄(라벨 익은 것) · 적중(Y4=1 사후 중요) · 선점(판정 '선점 적중') · lead_src 사후 평균.
주(월요일 시작)마다 같은 값을 쌓아, 지정 방이 4주 연속 '다른 방 평균' 적중률보다 낮으면 alert(자동으로 빼지 않음 — 석스님 지정, hq 편지는 brain-preempt가 alert를 보고 한 장).

    LEDGER_DIR=... python3 core/thesis/rooms_score.py run [--since 2026-12-01] [--until YYYY-MM-DD]
    python3 core/thesis/rooms_score.py selftest
"""
import argparse
import datetime as dt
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
    for x in [c] + [x for x in c.get('src') or [] if isinstance(x, dict)]:   # src_key가 없고 kind·이름만 있는 원천(12/9 동료 검토)
        if not x.get('src_key') and str(x.get('kind') or x.get('type') or '').lower() in ('telegram', 'tg'):
            keys.append('telegram:' + str(x.get('channel') or x.get('ch') or x.get('name') or ''))
    for k in keys:
        k = str(k or '')
        if k.startswith('telegram:') or k.startswith('tg:'):
            nm = k.split(':', 1)[1].strip()
            if nm and nm not in out:
                out.append(nm)
    return out


PRIVATE = 'private:나머지'   # 비공개 방은 공개 파일에 합계 한 줄만(12/9 동료 검토 — 4자리 해시는 사전 대조·충돌 위험)


def label_of(name, rooms):
    """(공개 라벨, 지정 방?) — 지정 방은 match, 나머지는 모두 PRIVATE."""
    f = _flat(name)
    for r in rooms:
        if any(k and _flat(k) and _flat(k) in f for k in (r.get('match'), r.get('alias'))):   # 빈 match·alias는 모든 방에 걸리지 않게
            return r['match'], True
    return PRIVATE, False


def _room_of(name, rooms):
    """주별 비교용 내부 키(메모리에서만, 파일에 안 씀) — 지정 방은 match, 나머지는 방 이름 그대로."""
    lbl, pk = label_of(name, rooms)
    return (lbl if pk else _flat(name)), pk


def week_of(day):
    d = dt.date.fromisoformat(day[:10])
    return (d - dt.timedelta(days=d.weekday())).isoformat()


def card_key(c):
    return c.get('id') or c.get('event_id') or (c.get('report') or {}).get('rid')


def score(cards_by_day, recs, lead_src, rooms, asof):
    rec_by, rec_card = {}, {}
    for r in recs:   # (카드, 날짜)로 잇고, 같은 키는 뒤(최신) 줄이 이김 — card 없는 줄은 버림(12/9 동료 검토)
        k = r.get('card')
        if not k or r.get('shadow_only'):   # 비교 표본으로만 든 줄은 방 성적(채널 학습)에 넣지 않음(Astra 검토 ①)
            continue
        rec_by[(k, str(r.get('day') or '')[:10])] = r
        if ((r.get('label') or {}).get('Y4') is not None) or k not in rec_card:
            rec_card[k] = r
    agg, weeks, full = {}, {}, {}

    def slot(lbl, pick, store=None):
        return (agg if store is None else store).setdefault(lbl, {'pick': pick, 'cards': 0, 'view_n': 0, 'logic': 0, 'view3_lead': 0, 'scored': 0, 'hit': 0, 'preempt': 0,
                                    'post': None})

    for day in sorted(cards_by_day):
        for c in cards_by_day[day]:
            if not isinstance(c, dict):
                continue
            names = tg_rooms(c)
            if not names:
                continue
            k, eid = card_key(c), c.get('event_id')
            r = None
            for kk in (k, eid):
                if kk and r is None:
                    r = rec_by.get((kk, day)) or rec_card.get(kk)
            v = c.get('view')
            seen = set()
            for nm in names:
                lbl, pk = label_of(nm, rooms)
                rk, _ = _room_of(nm, rooms)
                if rk in seen:   # 한 카드에 같은 방이 match·alias로 두 번 — 한 번만 셈
                    continue
                seen.add(rk)
                lb_ = (r or {}).get('label') or {}
                # 채널 학습 입력은 방향 판정 가능 건만, 적중 = 사전 지정 대상·부호 일치(GPT 검토 결정 2, 12/13). 옛 줄(hit 칸 없음)은 Y4 그대로
                y = (lb_.get('hit') or {}).get('Y4') if isinstance(lb_.get('hit'), dict) else None   # 옛 줄(hit 없음)은 방향을 몰라 뺌 — preempt가 매번 다시 채점하니 곧 새 줄로 바뀜
                if y is not None:   # 주별은 방마다 한 번
                    w = weeks.setdefault(week_of(day), {}).setdefault(rk, [0, 0, pk])
                    w[0] += 1
                    w[1] += 1 if y == 1 else 0
                ls = lead_src.get('src') or {}
                ab = ls.get('telegram:' + nm) or (ls.get('telegram:' + lbl) if pk else None)
                for a, one in ((slot(lbl, pk), pk), (slot(rk, pk, full), True)):   # 공개(지정 방·나머지 합계) + 방마다(비공개 장부로만)
                    a['cards'] += 1
                    if isinstance(v, (int, float)):
                        a['view_n'] += 1
                        a['logic'] += 1 if v >= 2 else 0
                        a['view3_lead'] += 1 if v >= 3 and isinstance(c.get('lead'), dict) else 0
                    if y is not None:
                        a['scored'] += 1
                        a['hit'] += 1 if y == 1 else 0
                        a['preempt'] += 1 if r.get('verdict') == '선점 적중' else 0
                    if one and ab and a['post'] is None and (ab[0] + ab[1]) > 0:   # 합계 줄엔 lead_src 사후값을 안 붙임
                        a['post'] = round(ab[0] / (ab[0] + ab[1]), 3)
    def to_rows(src):
        out = []
        for lbl, a in src.items():
            out.append({'room': lbl, 'pick': a['pick'], 'cards': a['cards'],
                        'view_n': a['view_n'], 'logic': a['logic'],
                        'logic_ratio': round(a['logic'] / a['view_n'], 3) if a['view_n'] else None,
                        'view3_lead': a['view3_lead'], 'scored': a['scored'],
                        'hit_rate': round(a['hit'] / a['scored'], 3) if a['scored'] else None,
                        'preempt': a['preempt'], 'lead_src_post': a['post']})
        out.sort(key=lambda x: (not x['pick'], -x['cards'], x['room']))
        return out

    rows, full_rows = to_rows(agg), to_rows(full)
    priv = [x for x in full_rows if not x['pick']]
    for x in rows:   # 나머지 합계 줄에 방 수·방마다 적중률 평균(표본 MIN_SCORED↑)
        if x['room'] == PRIVATE:
            hr = [p['hit_rate'] for p in priv if p['scored'] >= MIN_SCORED]
            x['rooms_n'] = len(priv)
            x['hit_avg'] = round(sum(hr) / len(hr), 3) if hr else None
    # 주별 — 지정 방 적중률 vs 다른 방 평균
    wk = []
    for w in sorted(weeks):
        others = [h / n for lbl, (n, h, pk) in weeks[w].items() if not pk and n >= MIN_SCORED]
        avg = round(sum(others) / len(others), 3) if others else None
        picks = {lbl: round(h / n, 3) for lbl, (n, h, pk) in weeks[w].items() if pk and n >= MIN_SCORED}
        wk.append({'week': w, 'others_avg': avg, 'pick': picks})
    # 연속 = 달력상 이어진 월요일 — 빠진 주·표본 부족 주는 연속을 끊는다. 경보는 가장 최근 채점 주에서 끝난 연속만(12/9 동료 검토)
    alert = []
    last = wk[-1]['week'] if wk else None
    byw = {w['week']: w for w in wk}
    for r in rooms:
        streak, d = 0, last
        while d and d in byw:
            w = byw[d]
            v = w['pick'].get(r['match'])
            if v is None or w['others_avg'] is None or v >= w['others_avg']:
                break
            streak += 1
            d = (dt.date.fromisoformat(d) - dt.timedelta(days=7)).isoformat()
        if streak >= ALERT_WEEKS:
            alert.append({'room': r['match'], 'weeks': streak, 'week': last})
    return {'asof': asof, 'rooms': rows, 'weeks': wk[-12:], 'alert': alert, '_full': full_rows,
            '_설명': '텔레그램 방 성적표(D-hq-2026-12-09-6) — 숫자만, 비공개 방은 합계 한 줄 private:나머지(다른 방 평균은 방마다 따로 셈). 적중 = 선점 채점 hit.Y4(4주, 사전 지정 대상·부호 일치 — 방향 판정 가능 건만, 12/13 결정 2)=1, '
                     '선점 = 판정 "선점 적중", logic_ratio = judge view 2↑ 비율(12/10부터). alert = 지정 방이 4주 연속 다른 방 평균보다 낮음(자동으로 빼지 않음 — 석스님께 보고).'}


def hq_letter(doc):
    """alert가 있으면 그 주에 한 장만(같은 이름 파일이 있으면 안 씀)."""
    if not doc.get('alert'):
        return None
    wk = (doc['alert'][0].get('week') or week_of(doc['asof'])).replace('-', '')   # 경보를 만든 채점 주 — 새 채점 없으면 다시 안 씀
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
    bad = []
    d, end = dt.date.fromisoformat(since), dt.date.fromisoformat(until)
    while d <= end:
        cs = []
        for k in ('am', 'pm'):
            fp = os.path.join(root, 'digest', 'day', d.isoformat(), f'{k}.json')
            x = _load(fp)
            if x is None and os.path.exists(fp):   # 있는데 못 읽음 — 없는 판(아직 안 만든 날)과 구분
                bad.append(f'{d.isoformat()}/{k}')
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
                if ln.strip():
                    bad.append('preempt')
    if len(bad) > 3:   # 입력이 많이 빠졌으면 옛 성적표를 덮지 않고 실패
        print(json.dumps({'fail': '입력 읽기 오류', 'n': len(bad), 'sample': bad[:5]}, ensure_ascii=False), file=sys.stderr)
        return 1
    doc = score(cards_by_day, recs, _load(LEAD_SRC, {}) or {}, rooms, until)
    doc['read_errors'] = len(bad)
    full = doc.pop('_full')
    fp = os.path.join(root, 'thesis', 'rooms_score_full.json')   # 방마다(비공개 방 이름 포함) — 비공개 장부에만(brain-preempt 장부 커밋)
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    json.dump({'asof': until, 'rooms': full, 'weeks': doc['weeks']}, open(fp + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(fp + '.tmp', fp)
    tmp = OUT + '.tmp'
    json.dump(doc, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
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
                recs.append({'card': cid, 'label': {'Y4': y, 'hit': {'Y4': y}}, 'verdict': '선점 적중' if y else '보통'})
        cards[day] = cs
    doc = score(cards, recs, {'src': {'telegram:루팡': [4, 2]}}, rooms, '2026-12-28')
    by = {r['room']: r for r in doc['rooms']}
    assert set(by) == {'루팡', '이그전', label_of('비밀방', rooms)[0]} and label_of('비밀방', rooms)[0].startswith('private:')
    full = doc.pop('_full')
    assert '비밀방' not in json.dumps(doc, ensure_ascii=False)                    # 비공개 방 이름은 공개 문서에 안 나감
    assert any(r['room'] == '비밀방' for r in full)                              # 방마다는 비공개 장부 몫에만
    assert by[PRIVATE]['rooms_n'] == 1 and by[PRIVATE]['hit_avg'] == 1.0 and by[PRIVATE]['lead_src_post'] is None
    assert by['루팡']['cards'] == 16 and by['루팡']['logic_ratio'] == 0.25 and by['루팡']['view3_lead'] == 4 and by['루팡']['lead_src_post'] == 0.667
    assert by['이그전']['hit_rate'] == 1.0 and by['이그전']['preempt'] == 16
    assert doc['alert'] == [{'room': '루팡', 'weeks': 4, 'week': '2026-12-21'}], doc['alert']   # 루팡만 4주 연속 다른 방 평균보다 낮음
    assert [r['room'] for r in doc['rooms']][:2] == ['루팡', '이그전']
    # 빈 주가 끼면 연속이 끊김(12/1·12/8·12/22·12/29 — 12/15 빠짐)
    c2 = {('2026-12-29' if d == '2026-12-15' else d): cs for d, cs in cards.items()}
    assert score(c2, [dict(r) for r in recs], {}, rooms, '2027-01-04')['alert'] == []
    # card 없는 채점 줄이 엉뚱한 카드에 붙지 않음 · 같은 카드 다른 날은 그날 줄
    d3 = score({'2026-12-01': [{'event_id': None, 'src': [{'src_key': 'telegram:루팡'}]}]}, [{'label': {'Y4': 1}}], {}, rooms, '2026-12-01')
    assert d3['rooms'][0]['scored'] == 0
    d4 = score({'2026-12-01': [{'id': 'x', 'src': [{'src_key': 'telegram:루팡'}]}], '2026-12-08': [{'id': 'x', 'src': [{'src_key': 'telegram:루팡'}]}]},
               [{'card': 'x', 'day': '2026-12-01', 'label': {'Y4': 1, 'hit': {'Y4': 1}}}, {'card': 'x', 'day': '2026-12-08', 'label': {'Y4': 0, 'hit': {'Y4': 0}}}], {}, rooms, '2026-12-08')
    assert d4['rooms'][0]['hit_rate'] == 0.5, d4['rooms']
    # 12/13 결정 2: 포착만 되고 방향이 틀린 줄(hit 0)은 적중 아님, 옛 줄(hit 없음)·방향 미판정(hit None)은 분모에서 뺌
    d6 = score({'2026-12-01': [{'id': 'z', 'src': [{'src_key': 'telegram:루팡'}]}, {'id': 'o', 'src': [{'src_key': 'telegram:루팡'}]}, {'id': 'n', 'src': [{'src_key': 'telegram:루팡'}]}]},
               [{'card': 'z', 'day': '2026-12-01', 'label': {'Y4': 1, 'hit': {'Y4': 0}}}, {'card': 'o', 'day': '2026-12-01', 'label': {'Y4': 1}},
                {'card': 'n', 'day': '2026-12-01', 'label': {'Y4': 1, 'hit': {'Y4': None}}}], {}, rooms, '2026-12-01')
    assert d6['rooms'][0]['scored'] == 1 and d6['rooms'][0]['hit_rate'] == 0.0, d6['rooms']
    # match·alias 두 원천 → 한 번만, kind·name만 있는 원천도 읽음
    d5 = score({'2026-12-01': [{'id': 'y', 'src': [{'src_key': 'telegram:이그전'}, {'kind': 'telegram', 'name': '이은택의 그림 전략'}]}]}, [], {}, rooms, '2026-12-01')
    assert d5['rooms'][0]['cards'] == 1, d5['rooms']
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
