#!/usr/bin/env python3
"""오늘이 석스 브리프·석코노미 차례인지 정한다 (계약 core/brief/CONTRACT.md 0절, 실행서 판정 18).

    python3 core/brief/today.py [--slot digest|front|judge|weekly|lock] [--json] [--now "2026-12-08 04:50"]

- 판(edition) = 공개 KST 날짜. 화~토, 그 전날(미국 날짜)이 미국 휴장이면 쉼(core/calendar.json us.closed).
- digest: 12시 전이면 am(그날이 판이어야 함), 12시 뒤면 pm(월~금, 다음 판 날짜를 target으로; 금요일은 weekly_draft).
- front·judge·lock: 그날이 판이어야 함.
- weekly: 토요일, 2026-12-12(1호)부터.
- 시험 모드: core/brief/rehearsal/ON 이 있고 지금이 그 until 전이면(그리고 판 날짜 03:45 전이면) 요일과 관계없이 차례,
  mode=rehearsal, 쓰는 곳 core/brief/rehearsal/<판>/. ON 내용은 JSON {"until":"2026-12-08T03:45","edition":"2026-12-08"}
  또는 한 줄 "until 2026-12-08T03:45". edition이 없으면 until 날짜를 판으로. 03:45가 지나면 파일이 있어도 무시한다.
끝 코드: 0 차례, 3 차례 아님. 출력 첫 줄은 사람이 읽는 한 줄, --json이면 JSON 한 줄.
"""
import argparse, datetime as dt, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
FIRST_WEEKLY = dt.date(2026, 12, 12)
CUTOFF = dt.time(3, 45)
WD = '월화수목금토일'


def closed_us():
    try:
        cal = json.load(open(os.path.join(HUB, 'core', 'calendar.json'), encoding='utf-8'))
        return set(cal.get('us', {}).get('closed', {}).keys())
    except Exception:
        return set()


def is_edition(d, closed=None):
    """d(KST 날짜)가 브리프 판인가: 화~토이고 전날(미국 날짜)이 휴장 아님."""
    closed = closed_us() if closed is None else closed
    if d.weekday() not in (1, 2, 3, 4, 5):
        return False
    return (d - dt.timedelta(days=1)).isoformat() not in closed


def next_edition(d, closed=None):
    """d 다음(d 제외) 첫 판 날짜."""
    closed = closed_us() if closed is None else closed
    x = d + dt.timedelta(days=1)
    for _ in range(14):
        if is_edition(x, closed):
            return x
        x += dt.timedelta(days=1)
    return None


def asof_of(ed):
    """판의 미국 마감 날짜 = 전날."""
    return ed - dt.timedelta(days=1)


def rehearsal(now):
    p = os.path.join(HERE, 'rehearsal', 'ON')
    if not os.path.exists(p):
        return None
    raw = open(p, encoding='utf-8').read().strip()
    info = {}
    try:
        info = json.loads(raw)
    except Exception:
        m = re.search(r'(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})', raw)
        if m:
            info = {'until': f'{m.group(1)}T{m.group(2)}'}
    try:
        until = dt.datetime.fromisoformat(str(info['until'])[:16]).replace(tzinfo=KST)
    except Exception:
        return None
    ed = dt.date.fromisoformat(info.get('edition') or until.date().isoformat())
    hard = dt.datetime.combine(ed, CUTOFF, KST)  # 03:45 넘으면 무시
    if now >= min(until, hard):
        return None
    return {'edition': ed, 'until': min(until, hard).isoformat(timespec='minutes'), 'info': info}


def decide(slot='front', now=None):
    now = now or dt.datetime.now(KST)
    d = now.date()
    closed = closed_us()
    r = rehearsal(now)
    out = {'slot': slot, 'now': now.isoformat(timespec='minutes'), 'mode': 'live', 'turn': False}
    if r:
        ed = r['edition']
        out.update(mode='rehearsal', turn=True, edition=ed.isoformat(), asof=asof_of(ed).isoformat(),
                   until=r['until'], write_to=f'core/brief/rehearsal/{ed.isoformat()}/')
        if slot == 'digest':
            # 판정 20: 시험 밤 00:10 소화 = 그 판용 pm 실전 한 번 + am 축소 시험
            out['sub'] = r['info'].get('digest', 'pm,am')
            out['note'] = 'pm은 실전(digest/day/<판>/pm.json), am은 시험(rehearsal/<판>/ 아래)'
        if slot == 'weekly':
            out['issue_date'] = ed.isoformat()
        return out
    if slot == 'digest':
        if now.hour < 12:
            out['sub'] = 'am'
            if is_edition(d, closed):
                out.update(turn=True, edition=d.isoformat(), asof=asof_of(d).isoformat())
        else:
            out['sub'] = 'pm'
            if d.weekday() <= 4:
                ne = next_edition(d, closed)
                out.update(turn=True, edition=ne.isoformat(), asof=asof_of(ne).isoformat(),
                           weekly_draft=(d.weekday() == 4))
    elif slot == 'weekly':
        if d.weekday() == 5 and d >= FIRST_WEEKLY:
            out.update(turn=True, issue_date=d.isoformat(), no=(d - FIRST_WEEKLY).days // 7 + 1)
    else:
        if is_edition(d, closed):
            out.update(turn=True, edition=d.isoformat(), asof=asof_of(d).isoformat())
    if out['turn'] and out.get('edition'):
        out['write_to'] = f"core/brief/hold/{out['edition']}/"
    return out


def line(o):
    wd = WD[dt.date.fromisoformat(o['now'][:10]).weekday()]
    if not o['turn']:
        why = '판 아님(화~토, 미국 휴장 다음 날 쉼)' if o['slot'] != 'weekly' else '석코노미 발행일 아님(토, 12/12부터)'
        if o.get('sub') == 'pm':
            why = '저녁 소화 없음(월~금만)'
        return f"차례 아님: {o['slot']}{'·' + o['sub'] if o.get('sub') else ''} {o['now'][:16]}({wd}) — {why}. 바로 끝낸다."
    tgt = o.get('edition') or o.get('issue_date')
    s = f"차례: {o['slot']}{'·' + o['sub'] if o.get('sub') else ''} 판 {tgt}"
    if o.get('asof'):
        s += f" (미국 마감 {o['asof']})"
    if o.get('weekly_draft'):
        s += ' + 주간 실 초안'
    if o['mode'] == 'rehearsal':
        s += f" — 시험 모드(~{o['until'][11:16]}), 쓰는 곳 {o['write_to']}"
    elif o.get('write_to'):
        s += f" — 대기판 {o['write_to']}"
    return s


def selftest():
    c = closed_us()
    assert is_edition(dt.date(2026, 12, 8), c)          # 화
    assert not is_edition(dt.date(2026, 12, 7), c)      # 월
    assert not is_edition(dt.date(2026, 12, 13), c)     # 일
    assert is_edition(dt.date(2026, 12, 12), c)         # 토(금 미국장)
    assert not is_edition(dt.date(2026, 12, 26), c)     # 성탄 다음 날
    assert next_edition(dt.date(2026, 12, 11), c) == dt.date(2026, 12, 12)
    assert next_edition(dt.date(2026, 12, 24), c) == dt.date(2026, 12, 25)  # 12/24 반일장은 판
    assert next_edition(dt.date(2026, 12, 25), c) == dt.date(2026, 12, 29)  # 12/25 휴장 → 12/26 쉼 → 화
    n = lambda s: dt.datetime.fromisoformat(s).replace(tzinfo=KST)
    if not os.path.exists(os.path.join(HERE, 'rehearsal', 'ON')):
        assert decide('digest', n('2026-12-08T04:50'))['sub'] == 'am'
        assert decide('digest', n('2026-12-07T18:50'))['edition'] == '2026-12-08'
        assert decide('digest', n('2026-12-11T18:50'))['weekly_draft'] is True
        assert decide('front', n('2026-12-07T05:40'))['turn'] is False
        assert decide('weekly', n('2026-12-05T08:35'))['turn'] is False
        assert decide('weekly', n('2026-12-12T08:35'))['no'] == 1
    print('today.py selftest 통과')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--slot', default='front', choices=['digest', 'front', 'judge', 'weekly', 'lock'])
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--now', help='시험용 "YYYY-MM-DD HH:MM" (KST)')
    ap.add_argument('cmd', nargs='?')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        return selftest()
    now = dt.datetime.strptime(a.now, '%Y-%m-%d %H:%M').replace(tzinfo=KST) if a.now else None
    o = decide(a.slot, now)
    print(json.dumps(o, ensure_ascii=False) if a.json else line(o))
    sys.exit(0 if o['turn'] else 3)


if __name__ == '__main__':
    main()
