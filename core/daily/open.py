#!/usr/bin/env python3
"""허락받은 호를 정해진 날 아침에 저절로 연다(1/2 08:38 석스님 "만들어놓고 못 올릴것 같으면"). AI를 부르지 않는다.
  python3 core/daily/open.py go <장부>     오늘 호에 허락이 있으면 daily/latest.json에 놓는다. 서버 daily-open이 06:58과 그 뒤 몇 번 부른다
  python3 core/daily/open.py late <장부>   06:30에 오늘 호를 보실 주소가 아직 없으면 끝 코드 1(고장 알림으로 간다)
  python3 core/daily/open.py mark <장부> <날짜>     보여 드리는 판의 지문. 보여 드릴 때 daily/보실곳/<날짜>.json에 {"url","지문"}으로 적어 둔다
  python3 core/daily/open.py ok <장부> <날짜> <그 말씀을 하실 때 보신 판의 지문> <메시지 번호 cmsg_…> "<하신 말씀 그대로>"   석스님이 올리라고 하신 뒤에만 부른다. 보신 판과 지금 판이 같아야 적힌다
  python3 core/daily/open.py ok <장부> <날짜> 미리 <메시지 번호 cmsg_…> "<하신 말씀 그대로>" "<왜 보신 판과 다른가>"   마무리되면 내보내라고 미리 말씀하셨거나, 보신 뒤 대조에서 나온 틀린 곳만 바로잡았을 때. 무엇이 달라졌는지가 허락 파일에 남는다
  python3 core/daily/open.py selftest
허락 파일은 비공개 장부 daily/예약/<날짜>.json이다. 지우면 열리지 않는다. 허락한 뒤 판이 한 글자라도 바뀌면 열지 않는다."""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KST = datetime.timezone(datetime.timedelta(hours=9))
AHEAD = ('2027-01-03', '2027-01-04')      # 미리 주신 허락을 받는 호. 석스님이 말씀하신 날짜만 더한다
MSG = re.compile(r'cmsg_[0-9A-Za-z]+')


def read(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def write(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def mark(ed):
    return hashlib.sha256(json.dumps(ed, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:16]


def check(path):
    """발행 전 검사 둘. 하나라도 막으면 열지 않는다"""
    return all(subprocess.run([sys.executable, os.path.join(HERE, n), path]).returncode == 0 for n in ('final.py', 'passed.py'))


def ok(d, day, saw, msg, said, now, check=check, why=''):
    ed = read(f'{d}/daily/{day}.json')
    see = read(f'{d}/daily/보실곳/{day}.json') or {}
    if not ed or ed.get('date') != day or len(said.strip()) < 2:
        raise SystemExit('그 날짜의 판이 없거나 하신 말씀이 비었다')
    if not MSG.fullmatch(msg):
        raise SystemExit('허락하신 메시지 번호가 있어야 한다')
    ahead = saw == '미리'      # 1/2 10:51 석스님 "끝까지 마무리하고 4일날 내보내"
    if ahead and day not in AHEAD:
        raise SystemExit('미리 주신 허락을 받는 날짜가 아니다')
    if ahead and len(why.strip()) < 10:
        raise SystemExit('보신 판과 왜 다른지, 무엇이 바뀌었는지 적는다')
    if not ahead and not saw == see.get('지문') == mark(ed):      # saw는 석스님이 그 말씀을 하실 때 보고 계시던 판의 지문
        raise SystemExit('석스님이 보신 판과 지금 판이 다르다. 다시 보여 드린 뒤에 적는다')
    if not check(f'{d}/daily/{day}.json'):
        raise SystemExit('검사를 지나지 못한 판이라 허락을 적지 않는다')
    write(f'{d}/daily/예약/{day}.json', {'말씀': said.strip(), '메시지': msg, '지문': mark(ed), '적은때': now.isoformat(timespec='minutes'), **({'미리': why.strip()} if ahead else {})})
    print('허락 적음', day)
    return 0


def go(d, now, check=check):
    day = now.date().isoformat()
    if not 410 <= now.hour * 60 + now.minute < 720:
        print('06:50~12:00에만 연다')
        return 0
    b = read(f'{d}/daily/예약/{day}.json')
    cur = read(f'{d}/daily/latest.json') or {}
    if not b or not str(b.get('말씀') or '').strip() or not MSG.fullmatch(str(b.get('메시지') or '')):
        print(day, '허락이 아직 없어 열지 않음')
        return 0
    if str(cur.get('date') or '') >= day:
        print(day, '이미 열림')
        return 0
    ed = read(f'{d}/daily/{day}.json')
    if not ed or ed.get('date') != day or mark(ed) != b.get('지문'):
        print(day, '막음: 판이 없거나 허락하신 뒤에 바뀜')
        return 1
    if not check(f'{d}/daily/{day}.json'):
        return 1
    log = f'{d}/daily/답/{day}.jsonl'      # 답부터 적는다. 여기서 끊겨도 다음 회차가 판을 놓고, 답은 두 번 적지 않는다
    os.makedirs(os.path.dirname(log), exist_ok=True)
    had = open(log, encoding='utf-8').read() if os.path.exists(log) else ''
    with open(log, 'a', encoding='utf-8') as f:
        for i, a in enumerate(ed.get('articles') or [], 1):
            n = json.dumps({'id': f'a{i}', 'h': a['h'], 'op': 'ok', 'by': '석스님 말씀 「' + b['말씀'] + '」'}, ensure_ascii=False)[1:]
            if n not in had:
                f.write('{' + json.dumps('at') + ': ' + json.dumps(now.isoformat(timespec='seconds')) + ', ' + n + '\n')
    if read(f'{d}/daily/예약/{day}.json') != b:
        print(day, '그사이 허락이 바뀌어 열지 않음')
        return 1
    write(f'{d}/daily/latest.json', ed)
    print(day, '엶')
    return 0


def late(d, now):
    day = now.date().isoformat()
    cur = read(f'{d}/daily/latest.json') or {}
    see = read(f'{d}/daily/보실곳/{day}.json') or {}
    if str(cur.get('date') or '') >= day or str(see.get('url') or '').startswith('https://'):
        print(day, '보실 판이 있음')
        return 0
    print(day, 'Seoks Daily를 07:00에 보여 드릴 판이 아직 없음')
    return 1


def selftest():
    import tempfile
    d = tempfile.mkdtemp()
    now = datetime.datetime(2027, 1, 3, 6, 58, tzinfo=KST)
    ed = {'date': '2027-01-03', 'articles': [{'h': '하나'}]}
    write(d + '/daily/2027-01-03.json', ed)
    write(d + '/daily/latest.json', {'date': '2027-01-02'})
    yes = lambda p: True
    assert late(d, now) == 1
    assert go(d, now, yes) == 0 and read(d + '/daily/latest.json')['date'] == '2027-01-02'      # 허락 전
    write(d + '/daily/예약/2027-01-03.json', {'말씀': '올려', '메시지': 'cmsg_1a', '지문': 'x'})
    assert go(d, now, yes) == 1 and read(d + '/daily/latest.json')['date'] == '2027-01-02'      # 허락 뒤 바뀜
    write(d + '/daily/예약/2027-01-03.json', {'말씀': '올려', '지문': mark(ed)})
    assert go(d, now, yes) == 0 and read(d + '/daily/latest.json')['date'] == '2027-01-02'      # 메시지 번호가 없으면 안 엶
    write(d + '/daily/예약/2027-01-03.json', {'말씀': '올려', '메시지': 'cmsg_1a', '지문': mark(ed)})
    assert go(d, now, lambda p: False) == 1 and read(d + '/daily/latest.json')['date'] == '2027-01-02'
    assert go(d, now - datetime.timedelta(days=1), yes) == 0 and read(d + '/daily/latest.json')['date'] == '2027-01-02'   # 전날에는 안 엶
    assert go(d, now, yes) == 0 and read(d + '/daily/latest.json') == ed
    assert go(d, now, yes) == 0 and len(open(d + '/daily/답/2027-01-03.jsonl', encoding='utf-8').readlines()) == 1        # 두 번 안 엶
    assert late(d, now) == 0
    write(d + '/daily/latest.json', {'date': '2027-01-02'})
    assert go(d, now.replace(hour=23), yes) == 0 and read(d + '/daily/latest.json')['date'] == '2027-01-02'                # 아침에만
    assert go(d, now, yes) == 0 and len(open(d + '/daily/답/2027-01-03.jsonl', encoding='utf-8').readlines()) == 1        # 다시 열어도 답은 한 줄
    for see, saw, msg, want in (({'지문': 'x'}, 'x', 'cmsg_1', 0), ({'지문': mark(ed)}, mark(ed), 'cmsg_', 0), ({'지문': mark(ed)}, 'x', 'cmsg_1', 0), ({'지문': mark(ed)}, mark(ed), 'cmsg_1', 1)):    # 보신 판과 다르거나 번호가 없으면 못 적음
        write(d + '/daily/보실곳/2027-01-03.json', see)
        os.path.exists(d + '/daily/예약/2027-01-03.json') and os.remove(d + '/daily/예약/2027-01-03.json')
        try:
            ok(d, '2027-01-03', saw, msg, '올려', now, yes)
        except SystemExit:
            pass
        assert os.path.exists(d + '/daily/예약/2027-01-03.json') == bool(want)
    for why, msg, chk, want in (('짧음', 'cmsg_1', yes, 0), ('대조에서 나온 표 세 칸만 바로잡음', 'x', yes, 0), ('대조에서 나온 표 세 칸만 바로잡음', 'cmsg_1', lambda p: False, 0), ('대조에서 나온 표 세 칸만 바로잡음', 'cmsg_1', yes, 1)):    # 미리 주신 허락도 까닭, 메시지 번호, 검사가 모두 있어야 적힘
        os.path.exists(d + '/daily/예약/2027-01-03.json') and os.remove(d + '/daily/예약/2027-01-03.json')
        try:
            ok(d, '2027-01-03', '미리', msg, '올려', now, chk, why)
        except SystemExit:
            pass
        assert os.path.exists(d + '/daily/예약/2027-01-03.json') == bool(want)
    assert read(d + '/daily/예약/2027-01-03.json')['미리'].startswith('대조')
    write(d + '/daily/2027-01-05.json', dict(ed, date='2027-01-05'))
    try:
        ok(d, '2027-01-05', '미리', 'cmsg_1', '올려', now, yes, '대조에서 나온 표 세 칸만 바로잡음')
        raise AssertionError('날짜를 적지 않은 호가 열림')
    except SystemExit:
        pass
    print('selftest 통과')
    return 0


if __name__ == '__main__':
    a, t = sys.argv[1:], datetime.datetime.now(KST)
    sys.exit(selftest() if a[0] == 'selftest' else ok(a[1], a[2], a[3], a[4], a[5], t, why=' '.join(a[6:7])) if a[0] == 'ok' else print(mark(read(f'{a[1]}/daily/{a[2]}.json'))) if a[0] == 'mark' else {'go': go, 'late': late}[a[0]](a[1], t))
