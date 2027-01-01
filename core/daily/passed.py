#!/usr/bin/env python3
"""대조를 지난 글만 내보낸다(1/1 19:39 석스님 "내일부터는 나한테 보여주기 전에 크로스체크해서 이런일 안생기게").
  python3 core/daily/passed.py daily/latest.json     판의 글이 통과 기록(장부 daily/통과/<날짜>.json)과 한 글자라도 다르면 끝 코드 1
  python3 core/daily/passed.py selftest
기록은 장부의 daily/문장.py pass만 적는다. 서버 daily-put이 판을 놓기 전에 부르고, 막히면 앞의 판이 그대로 남는다."""
import hashlib
import json
import os
import sys

START = '2027-01-02'   # 창간호(1/1)는 이 기록이 생기기 전에 나갔다


def mark(art):
    return hashlib.sha256(json.dumps(art, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:16]


def wrong(ed, rec):
    bad = []
    for k, arts in (('a', ed.get('articles') or []), ('r', ed.get('res') or [])):
        for i, art in enumerate(arts, 1):
            c = rec.get(f'{k}{i}')
            if not isinstance(c, dict) or not c.get('글'):
                bad.append(f'{k}{i}: 통과 기록이 없음')
            elif c['글'] != mark(art):
                bad.append(f'{k}{i}: 통과한 뒤에 글이 바뀜')
    return bad


def main(path):
    with open(path, encoding='utf-8') as f:
        ed = json.load(f)
    day = str(ed.get('date') or '')
    if len(day) == 10 and day < START:
        return 0
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(path)), '통과', day + '.json'), encoding='utf-8') as f:
            rec = json.load(f)
    except (OSError, ValueError):
        rec = {}
    bad = wrong(ed, rec)
    print('\n'.join('막음 · ' + b for b in bad) or f'{day}: 글마다 통과 기록과 같음')
    return 1 if bad else 0


def selftest():
    a, r = {'h': '하나'}, {'h': '둘'}
    ed = {'articles': [a], 'res': [r]}
    ok = {'a1': {'글': mark(a)}, 'r1': {'글': mark(r)}}
    assert wrong(ed, ok) == []
    assert len(wrong(ed, {})) == 2
    assert wrong({'articles': [{'h': '하나.'}], 'res': [r]}, ok) == ['a1: 통과한 뒤에 글이 바뀜']
    print('selftest 통과')
    return 0


if __name__ == '__main__':
    sys.exit(selftest() if sys.argv[1] == 'selftest' else main(sys.argv[1]))
