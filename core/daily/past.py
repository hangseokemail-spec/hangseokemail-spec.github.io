#!/usr/bin/env python3
"""Seoks Daily & Weekly의 지난 호(1/2 06:50 석스님 "daily, weekly 각각 과월호 보기 버튼을 만들어줘").
  python3 core/daily/past.py keep <서비스 자료 폴더/daily>   놓인 판(latest.json)을 past/<날짜>.json으로도 남긴다. 서버 작업 daily-put이 부른다
  python3 core/daily/past.py selftest
공개한 호만 latest.json에 놓이므로 past/에도 공개한 호만 있다. 목록과 읽기는 past/만 보고 비공개 장부의 준비 중인 판은 보지 않는다.
낸 날의 탭과 숫자를 그대로 둔다. 같은 날짜를 고쳐 다시 놓으면 그 호만 새것으로 바뀐다."""
import json
import os
import re
import sys

DAY = re.compile(r'20\d\d-\d\d-\d\d')


def keep(d):
    with open(os.path.join(d, 'latest.json'), encoding='utf-8') as f:
        ed = json.load(f)
    day = str(ed.get('date') or '')
    if not DAY.fullmatch(day):
        raise SystemExit('판에 날짜가 없다')
    os.makedirs(os.path.join(d, 'past'), exist_ok=True)
    to = os.path.join(d, 'past', day + '.json')
    with open(to + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(ed, f, ensure_ascii=False)
    os.replace(to + '.tmp', to)
    return day


def one(d, day):
    """그 날짜의 호. 없거나 날짜 모양이 아니면 None"""
    if not DAY.fullmatch(str(day)):
        return None
    try:
        with open(os.path.join(d, 'past', day + '.json'), encoding='utf-8') as f:
            ed = json.load(f)
    except FileNotFoundError:
        return None
    # 파일 이름과 안쪽 날짜가 다르거나 모양이 깨진 호는 목록에도 읽기에도 내지 않는다
    if not isinstance(ed, dict) or ed.get('date') != day:
        return None
    arts, ind = ed.get('articles'), ed.get('ind')
    if not isinstance(arts, list) or not arts or not all(isinstance(a, dict) and isinstance(a.get('h'), str) for a in arts):
        return None
    if ind is not None:
        cards = ind.get('cards') if isinstance(ind, dict) else None
        if not isinstance(cards, list) or not all(isinstance(c, dict) for c in cards):
            return None
        for c in cards:   # 화면에 쓰지 않는 셈 자료
            c.pop('stat', None)
    return ed


def head(ed):
    return {'date': ed['date'], 'week': bool(ed.get('week')), 'h': [a['h'] for a in ed.get('articles') or []]}


def issues(d):
    """새것부터. 못 읽는 호 하나가 목록 전체를 막지 않는다"""
    out = []
    for n in sorted(os.listdir(os.path.join(d, 'past')) if os.path.isdir(os.path.join(d, 'past')) else [], reverse=True):
        try:
            ed = one(d, n[:-5]) if n.endswith('.json') else None
            if ed:
                out.append(head(ed))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return out


def now(d):
    try:
        with open(os.path.join(d, 'latest.json'), encoding='utf-8') as f:
            return json.load(f).get('date')
    except (OSError, ValueError, AttributeError):
        return None


def previous(d, day=None):
    """지난 호 목록, 날짜를 주면 그 호. 지금 걸려 있는 호는 지난 호가 아니다"""
    at = now(d)
    if day:
        return None if day == at else one(d, day)
    return [x for x in issues(d) if x['date'] != at]


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        assert issues(d) == [] and one(d, '2027-01-01') is None
        for day, week in (('2027-01-01', 0), ('2027-01-02', 1)):
            with open(os.path.join(d, 'latest.json'), 'w', encoding='utf-8') as f:
                json.dump({'date': day, 'week': week, 'articles': [{'h': day}], 'ind': {'cards': [{'n': 1, 'stat': 9}]}}, f)
            assert keep(d) == day
        with open(os.path.join(d, 'past', '2027-01-03.json'), 'w') as f:
            f.write('깨짐')
        for day in ('2027-01-04', '2027-01-05'):   # 날짜가 숫자이거나 파일 이름과 다름
            with open(os.path.join(d, 'past', day + '.json'), 'w') as f:
                json.dump({'date': 20270104, 'articles': [{'h': 'x'}]}, f)
            assert one(d, day) is None
        assert [x['date'] for x in previous(d)] == ['2027-01-01'] and previous(d, '2027-01-02') is None and previous(d, '2027-01-01')
        with open(os.path.join(d, 'past', '2027-01-04.json'), 'w') as f:
            json.dump({'date': '2027-01-04', 'articles': [{'h': 'x'}], 'ind': {'cards': {}}}, f)
        assert one(d, '2027-01-04') is None
        assert [(x['date'], x['week'], x['h']) for x in issues(d)] == [('2027-01-02', True, ['2027-01-02']), ('2027-01-01', False, ['2027-01-01'])]
        assert 'stat' not in one(d, '2027-01-01')['ind']['cards'][0]
        assert one(d, '../latest') is None and one(d, '2027-01-01\n') is None and one(d, '2026-12-31') is None
    print('selftest 통과')


if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']:
        selftest()
    elif len(sys.argv) == 3 and sys.argv[1] == 'keep':
        print('지난 호에 남김', keep(sys.argv[2]))
    else:
        raise SystemExit(__doc__)
