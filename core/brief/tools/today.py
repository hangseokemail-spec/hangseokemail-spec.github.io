#!/usr/bin/env python3
"""석스 브리프 발행일 판정 — core/brief/CONTRACT.md 5절.

쓰는 법
  python3 core/brief/tools/today.py                 # 지금(KST) 기준
  python3 core/brief/tools/today.py --date 2026-12-08
  python3 core/brief/tools/today.py --slot digest   # am | pm | none
  python3 core/brief/tools/today.py --slot weekly --date 2026-12-12
  python3 core/brief/tools/today.py --now 2026-12-08T01:10   # 시각까지 바꿔 시험

출력: JSON 한 줄. 끝 코드 0 = 발행(또는 이 칸 할 일 있음) · 3 = 쉼 · 2 = 오류.
규칙
  - 발행일: KST 월~토(일요일만 쉼 — 2026-12-09 05:49 석스님 "잡지를 일요일날만 미발행하고 일간지를 월요일도 발행하자.. 주말에도 일은 있으니까").
  - kind: 전날(미국 날짜)이 미국 거래일이면 'daily'(새 종가 판), 아니면 'weekend'(월요판·미국 휴장 다음 날 — 새 종가 없음,
    주말·휴일 사이 일과 이번 주 볼 것 중심, 숫자는 마지막 종가 그대로). 옛 규칙(화~토·휴장 다음 날 쉼)은 2026-12-13까지.
  - asof: 그 날 앞 마지막 미국 거래일(월요판은 금요일 종가).
  - 휴장일: core/calendar.json us.closed, 없으면 projects.json usMarketClosed.
  - 시험 모드: core/brief/rehearsal/ON 이 있고 지금이 until 전(그리고 그날 03:45 KST 전)이면
    rehearsal=true, 판 날짜는 파일의 ed(없으면 다음 발행일), 쓰는 곳 core/brief/rehearsal/<판>/.
    ON 파일: JSON {"until":"2026-12-08T03:45","ed":"2026-12-08","asof":"2026-12-04"} 또는 첫 줄에 until 시각만.
    시험 asof: 파일 값 > 지금 시점에 종가가 난 마지막 미국 거래일(12/8 새벽이면 12/4).
"""
import argparse
import datetime as dt
import json
import os
import sys

KST = dt.timezone(dt.timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
REHEARSAL_ON = os.path.join(HUB, 'core', 'brief', 'rehearsal', 'ON')
HARD_STOP = dt.time(3, 45)


def us_closed():
    """미국 휴장일 집합(날짜 문자열)."""
    try:
        with open(os.path.join(HUB, 'core', 'calendar.json'), encoding='utf-8') as f:
            cal = json.load(f)
        closed = cal.get('us', {}).get('closed', {})
        if closed:
            return set(closed)
    except Exception:
        pass
    try:
        with open(os.path.join(HUB, 'projects.json'), encoding='utf-8') as f:
            return set(json.load(f).get('usMarketClosed', []))
    except Exception:
        return set()


CLOSED = us_closed()


def us_open(d):
    return d.weekday() < 5 and d.isoformat() not in CLOSED


def last_us_before(d):
    """d 앞(d 제외) 마지막 미국 거래일."""
    x = d - dt.timedelta(days=1)
    while not us_open(x):
        x -= dt.timedelta(days=1)
    return x


MON_FROM = dt.date(2026, 12, 14)  # 월요판 첫 호(12/9 석스님 결정) — 그 전은 옛 규칙


def is_publish(d):
    """KST 날짜 d가 브리프 발행일인가 — 월~토(일요일만 쉼). 2026-12-14 전은 옛 규칙(화~토·전날 미국장 열림)."""
    if d < MON_FROM:
        return d.weekday() in (1, 2, 3, 4, 5) and us_open(d - dt.timedelta(days=1))
    return d.weekday() != 6


def kind_of(d):
    """'daily' = 전날 미국장 새 종가 판 · 'weekend' = 월요판·휴장 다음 날(새 종가 없음)."""
    return 'daily' if us_open(d - dt.timedelta(days=1)) else 'weekend'


def next_publish(d, include=True):
    x = d if include else d + dt.timedelta(days=1)
    for _ in range(30):
        if is_publish(x):
            return x
        x += dt.timedelta(days=1)
    return None


def parse_dt(s):
    s = s.strip()
    t = dt.datetime.fromisoformat(s)
    if t.tzinfo is None:
        t = t.replace(tzinfo=KST)
    return t.astimezone(KST)


def rehearsal(now):
    """시험 모드면 {'until','ed'}, 아니면 None. 03:45(그날 KST)가 지나면 무시."""
    if not os.path.exists(REHEARSAL_ON):
        return None
    try:
        raw = open(REHEARSAL_ON, encoding='utf-8').read().strip()
        try:
            o = json.loads(raw)
            if not isinstance(o, dict):
                o = {'until': str(o)}
        except ValueError:
            o = {'until': raw.splitlines()[0] if raw else ''}
        until = parse_dt(o['until'])
    except Exception:
        return None
    cap = dt.datetime.combine(until.date(), HARD_STOP, tzinfo=KST)
    if until > cap:
        until = cap
    if now >= until:
        return None
    return {'until': until.isoformat(timespec='minutes'), 'ed': o.get('ed'), 'asof': o.get('asof')}


def last_closed_us(now):
    """now(KST) 시점에 종가가 난 마지막 미국 거래일. 미국 마감 16:00 ET ≈ 06:00 KST(겨울)·05:00(여름) — 넉넉히 06:15로 본다."""
    d = now.date()
    us_today = d - dt.timedelta(days=1)  # KST 아침의 미국 날짜
    if now.time() < dt.time(6, 15):
        us_today -= dt.timedelta(days=1)
    x = us_today
    while not us_open(x):
        x -= dt.timedelta(days=1)
    return x


def judge(now, date_arg=None, slot=None):
    d = date_arg or now.date()
    reh = None if date_arg else rehearsal(now)
    out = {'now': now.isoformat(timespec='minutes'), 'tz': 'Asia/Seoul'}
    if reh:
        ed = dt.date.fromisoformat(reh['ed']) if reh.get('ed') else next_publish(d)
        out.update({'rehearsal': True, 'until': reh['until'], 'date': ed.isoformat(),
                    'publish': True,
                    'asof': reh.get('asof') or min(last_us_before(ed), last_closed_us(now)).isoformat(),
                    'write_root': f'core/brief/rehearsal/{ed.isoformat()}/',
                    'slot': slot or 'brief', 'do': True, 'why': '시험 모드(rehearsal/ON)'})
        if slot == 'digest':
            out['digest'] = 'pm' if now.hour >= 12 else 'am'
        return out, 0

    pub = is_publish(d)
    out.update({'rehearsal': False, 'date': d.isoformat(), 'publish': pub, 'kind': kind_of(d) if pub else None,
                'asof': last_us_before(d).isoformat(), 'write_root': 'core/brief/hold/'
                + d.isoformat() + '/'})
    np_ = next_publish(d, include=False)
    out['next'] = np_.isoformat() if np_ else None
    if not pub:
        if d.weekday() == 6:
            out['why'] = '일요일은 발행 없음'
        elif d.weekday() == 0:
            out['why'] = '월요판은 2026-12-14부터'
        else:
            out['why'] = f'전날 미국장 휴장({(d - dt.timedelta(days=1)).isoformat()})'
    elif out['kind'] == 'weekend':
        out['why'] = f'발행(월요판·휴장 다음 날) — 새 종가 없음, 숫자는 미국 {out["asof"]} 종가'
    else:
        out['why'] = f'발행 — 미국 {out["asof"]} 종가까지'

    do = pub
    if slot in (None, 'brief', 'front', 'judge', 'lock', 'release'):
        out['slot'] = slot or 'brief'
    elif slot == 'digest':
        out['slot'] = 'digest'
        if now.hour < 12:
            out['digest'] = 'am' if pub else 'none'
            do = pub
        else:
            # 저녁: 다음 날이 발행일이면(월~금 + 월요판 앞 일요일) 그 판용 리포트 카드. 금요일은 주간 실 초안 포함.
            if np_ and np_ == d + dt.timedelta(days=1) and d.weekday() != 5:
                out['digest'] = 'pm'
                out['for'] = np_.isoformat()
                out['weekly_draft'] = d.weekday() == 4
                do = True
            else:
                out['digest'] = 'none'
                do = False
    elif slot == 'weekly':
        out['slot'] = 'weekly'
        do = d.weekday() == 5
        out['why'] = '토요일 석코노미' if do else '석코노미는 토요일만'
        # 이번 주 브리프가 한 번도 없었으면(미국 한 주 내내 휴장) 쉼
        if do and not any(us_open(d - dt.timedelta(days=k)) for k in range(1, 6)):
            do = False
            out['why'] = '이번 주 발행 없음'
        out['write_root'] = f'core/seokonomy/hold/{d.isoformat()}/'
    else:
        raise SystemExit(f'모르는 칸: {slot}')
    out['do'] = do
    return out, (0 if do else 3)


def main():
    ap = argparse.ArgumentParser(description='석스 브리프 발행일 판정')
    ap.add_argument('--date', help='KST 날짜 YYYY-MM-DD(시험 모드 무시)')
    ap.add_argument('--now', help='KST 시각 YYYY-MM-DDTHH:MM(시험용)')
    ap.add_argument('--slot', choices=['brief', 'digest', 'front', 'judge', 'lock', 'release', 'weekly'])
    a = ap.parse_args()
    try:
        now = parse_dt(a.now) if a.now else dt.datetime.now(KST)
        d = dt.date.fromisoformat(a.date) if a.date else None
        out, code = judge(now, d, a.slot)
    except SystemExit:
        raise
    except Exception as e:
        print(json.dumps({'error': str(e)}, ensure_ascii=False))
        return 2
    print(json.dumps(out, ensure_ascii=False))
    return code


if __name__ == '__main__':
    sys.exit(main())
