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
  - 발행일: KST 화~토, 그리고 전날(미국 날짜)이 미국 거래일일 때. 미국 휴장 다음 날은 쉼.
  - asof: 발행일이면 전날(미국 거래일), 아니면 그 날 앞 마지막 미국 거래일.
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
WRITER = os.path.join(HUB, 'core', 'brief', 'WRITER.json')   # 글쓰는 자리를 하나로 묶는 표(12/28 금융 멈춤)
WRITE_SLOTS = ('digest', 'front', 'judge', 'weekly')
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


def is_publish(d):
    """KST 날짜 d가 브리프 발행일인가 — 화(1)~토(5) 그리고 전날 미국장이 열림."""
    return d.weekday() in (1, 2, 3, 4, 5) and us_open(d - dt.timedelta(days=1))


STUDY_FROM = dt.date(2027, 1, 2)   # 12/29 09:34 석스님 "장이 안열리는 다음날은 공부할 거리는 제공해주고.. 깊이 있게"


def kind(d):
    """그날 아침에 내는 것: 'rank'(미국 장이 열린 다음 날, 순위판) · 'study'(쉰 다음 날, 공부거리 한 편) · None"""
    return 'rank' if is_publish(d) else 'study' if d >= STUDY_FROM else None


def study_by(d):
    """공부거리를 쓰는 쪽. 일요일 오퍼스 둘, 월요일 아스트라 둘(12/29 석스님). 휴장 때문에 생긴 토요일은 아스트라, 그 밖의 평일은 오퍼스로 앞 편과 번갈아 간다"""
    return '아스트라' if d.weekday() in (0, 5) else '오퍼스'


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
    out.update({'rehearsal': False, 'date': d.isoformat(), 'publish': pub,
                'asof': last_us_before(d).isoformat(), 'write_root': 'core/brief/hold/'
                + d.isoformat() + '/'})
    np_ = next_publish(d, include=False)
    out['next'] = np_.isoformat() if np_ else None
    if not pub:
        if d.weekday() in (0, 6):
            out['why'] = '일·월은 발행 없음'
        else:
            out['why'] = f'전날 미국장 휴장({(d - dt.timedelta(days=1)).isoformat()})'
    else:
        out['why'] = f'발행 — 미국 {out["asof"]} 종가까지'

    do = pub
    if slot in (None, 'brief', 'front', 'judge', 'lock', 'release'):
        out['slot'] = slot or 'brief'
        if slot:   # 칸을 밝힌 쪽(잠금·공개·확인)만 공부거리까지 발행일로 본다
            out['kind'] = kind(d)
            if out['kind'] == 'study':
                out.update({'publish': True, 'study_by': study_by(d), 'why': '공부거리: ' + out['why']})
                do = True
    elif slot == 'digest':
        out['slot'] = 'digest'
        if now.hour < 12:
            out['digest'] = 'am' if pub else 'none'
            do = pub
        else:
            # 저녁: 월~금, 다음 발행일 판용 리포트 카드. 금요일은 주간 실 초안 포함.
            if d.weekday() <= 4 and np_:
                out['digest'] = 'pm'
                out['for'] = np_.isoformat()
                out['weekly_draft'] = d.weekday() == 4
                do = True
            else:
                out['digest'] = 'none'
                do = False
    elif slot == 'weekly':
        out['slot'] = 'weekly'
        # 12/12 석스님 "석코노미는 일요일 오전 7시에" — 제작은 토요일(B), 점검·잠금·공개는 일요일. 판 키는 그 주 토요일.
        do = d.weekday() in (5, 6)
        sat = d if d.weekday() == 5 else d - dt.timedelta(days=1)
        out['why'] = ('토요일 석코노미 제작' if d.weekday() == 5 else '일요일 석코노미 점검·공개') if do else '석코노미는 토(제작)·일(공개)만'
        # 이번 주 브리프가 한 번도 없었으면(미국 한 주 내내 휴장) 쉼
        if do and not any(is_publish(sat - dt.timedelta(days=k)) for k in range(0, 5)):
            do = False
            out['why'] = '이번 주 발행 없음'
        out['write_root'] = f'core/seokonomy/hold/{sat.isoformat()}/'
    else:
        raise SystemExit(f'모르는 칸: {slot}')
    out['do'] = do
    return out, (0 if do else 3)


# 소화 묶음 am·pm이 끝나는 시각(core/data/digest.py WINDOWS의 끝과 같게 — 바꾸면 둘 다)
DIGEST_ENDS = (('am', 5, 50), ('pm', 18, 20))


def digest_slot(now):
    """그 시각 소화 회차 판정 'am' | 'pm' | 'none' — judge(slot='digest') 그대로.
    경보(digest-build 묶음 0장·watchdog 소화카드 24시간 0장)가 발행 없는 회차(토 pm·일 am/pm·월 am·휴장 다음 날)를 세지 않게 쓴다(12/14 H9)."""
    out, _ = judge(now, None, 'digest')
    return out.get('digest') or 'none'


def digest_due_between(lo, hi):
    """(lo, hi] 안에 끝나는 소화 회차 중 카드가 있어야 하는 것 [(끝 시각, 'am'|'pm')]."""
    lo, hi = lo.astimezone(KST), hi.astimezone(KST)
    got, d = [], lo.date()
    while d <= hi.date():
        for when, h, m in DIGEST_ENDS:
            t = dt.datetime(d.year, d.month, d.day, h, m, tzinfo=KST)
            if lo < t <= hi and digest_slot(t) == when:
                got.append((t, when))
        d += dt.timedelta(days=1)
    return got


def writer_block(slot):
    """WRITER.json이 있으면 글 쓰는 칸은 그 자리(환경 변수 SEOKS_BRIEF_WRITER)만 연다. 막히면 까닭, 아니면 None."""
    if slot not in WRITE_SLOTS or not os.path.exists(WRITER):
        return None
    try:
        with open(WRITER, encoding='utf-8') as f:
            only = json.load(f)['only']
    except (OSError, ValueError, KeyError, TypeError):
        only = None   # 표가 깨졌으면 아무도 덮어쓰지 못하게 막는다
    if only and os.environ.get('SEOKS_BRIEF_WRITER') == only:
        return None
    return '금융 멈춤(12/28 석스님) — 새 브리프 스레드만 씀. 아무것도 쓰지 말고 끝낸다(core/brief/WRITER.json)'


def main():
    ap = argparse.ArgumentParser(description='석스 브리프 발행일 판정')
    ap.add_argument('--date', help='KST 날짜 YYYY-MM-DD(시험 모드 무시)')
    ap.add_argument('--now', help='KST 시각 YYYY-MM-DDTHH:MM(시험용)')
    ap.add_argument('--slot', choices=['brief', 'digest', 'front', 'judge', 'lock', 'release', 'weekly'])
    a = ap.parse_args()
    why = writer_block(a.slot)
    if why:
        print(json.dumps({'publish': False, 'slot': a.slot, 'why': why}, ensure_ascii=False))
        return 3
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
