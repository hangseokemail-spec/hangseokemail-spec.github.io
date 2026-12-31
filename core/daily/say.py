#!/usr/bin/env python3
"""Seoks Daily 글마다 석스님의 답: 「올리기」와 「고칠 곳」(12/31 17:02 "내가 오케이 할 때 등록하면 됨.. 각 글별로").
  서버: qa_api의 POST /radar/daily/say -> save(), GET /radar/daily -> read(). 잠금이 풀린 기기만.
  옮기기: python3 core/daily/say.py <서비스 자료 폴더> <장부> [todo]   (서버 작업 daily-say. todo는 옮길 것이 없으면 끝 코드 0)
말씀은 비공개 장부 daily/답/<날짜>.jsonl에만 두고, 화면 코드와 이 저장소에는 두지 않는다. 앞줄은 고치지 않는다."""
import datetime as dt
import glob
import json
import os
import re
import sys
import threading

LOCK = threading.Lock()
KST = dt.timezone(dt.timedelta(hours=9))


class Reject(ValueError):
    pass


def lines(data, day):
    try:
        with open(os.path.join(data, 'daily-say', day + '.jsonl'), encoding='utf-8') as f:
            return [json.loads(x) for x in f if x.strip()]
    except FileNotFoundError:
        return []


def read(data, day):
    """{글 번호: {ok: 올리기로 하셨나, fix: [말씀]}}"""
    out = {}
    for x in lines(data, day) if re.fullmatch(r'20\d\d-\d\d-\d\d', str(day)) else []:
        o = out.setdefault(x['id'], {'ok': False, 'fix': []})
        if x['op'] == 'fix':
            o['fix'].append(x['text'])
        else:
            o['ok'] = x['op'] == 'ok'
    return out


def save(data, body):
    day, key, op, text = (str(body.get(k) or '').strip() for k in ('date', 'id', 'op', 'text'))
    try:
        with open(os.path.join(data, 'daily', 'latest.json'), encoding='utf-8') as f:
            ed = json.load(f)
    except (OSError, ValueError):
        raise Reject('오늘 판을 읽지 못함')
    L = {'a': ed.get('articles'), 'r': ed.get('res')}.get(key[:1]) or []
    if day != ed.get('date') or not re.fullmatch(r'[ar][1-9]', key) or int(key[1]) > len(L):
        raise Reject('새 호가 나왔습니다. 화면을 다시 열어 주세요')
    if op not in ('ok', 'undo', 'fix') or (op != 'fix' and key[0] != 'a'):
        raise Reject('보낸 모양이 틀림')
    if op == 'fix' and not text:
        raise Reject('고칠 곳을 적어 주세요')
    if len(text) > 3000:
        raise Reject('3,000자까지 보낼 수 있습니다')
    row = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'id': key, 'h': L[int(key[1]) - 1].get('h'), 'op': op}
    if op == 'fix':
        row['text'] = text
    with LOCK:
        had = lines(data, day)
        if len(had) >= 200:
            raise Reject('오늘은 더 받을 수 없습니다')
        if not (had and op == 'fix' and any(x['id'] == key and x.get('text') == text for x in had)):   # 두 번 눌러도 한 번만
            os.makedirs(os.path.join(data, 'daily-say'), exist_ok=True)
            with open(os.path.join(data, 'daily-say', day + '.jsonl'), 'a', encoding='utf-8') as f:
                f.write(json.dumps(row, ensure_ascii=False) + '\n')
    return {'ok': True, 'say': read(data, day)}


def move(data, ledger, todo):
    n = 0
    for p in glob.glob(os.path.join(data, 'daily-say', '*.jsonl')):
        to = os.path.join(ledger, 'daily', '답', os.path.basename(p))
        had = ''
        if os.path.exists(to):
            with open(to, encoding='utf-8') as f:
                had = f.read()
        with open(p, encoding='utf-8') as f:
            new = [x for x in f.read().splitlines() if x.strip() and x not in had.splitlines()]
        if not new:
            continue
        n += len(new)
        if not todo:   # 장부에는 채팅으로 하신 말씀과 fixed 줄도 있으니 덮지 않고 없는 줄만 더한다
            os.makedirs(os.path.dirname(to), exist_ok=True)
            with open(to, 'a', encoding='utf-8') as f:
                f.write(('\n' if had and not had.endswith('\n') else '') + '\n'.join(new) + '\n')
    print('옮길 것' if todo else '옮김', n)
    return n


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, 'daily'))
        with open(os.path.join(d, 'daily', 'latest.json'), 'w', encoding='utf-8') as f:
            json.dump({'date': '2027-01-01', 'articles': [{'h': '가'}] * 3, 'res': [{'h': '나'}]}, f)
        s = lambda **k: save(d, {'date': '2027-01-01', **k})
        assert s(id='a1', op='ok')['say']['a1']['ok']
        s(id='a1', op='fix', text='둘째 문장\n어색함'), s(id='a1', op='fix', text='둘째 문장\n어색함')
        assert s(id='a1', op='undo')['say'] == {'a1': {'ok': False, 'fix': ['둘째 문장\n어색함']}}
        for bad in ({'id': 'a4', 'op': 'ok'}, {'id': 'r1', 'op': 'ok'}, {'id': 'a1', 'op': 'fix'}, {'id': '../x', 'op': 'ok'}, {'id': 'a1', 'op': 'fix', 'text': '가' * 3001}, {'id': 'a1', 'op': 'ok', 'date': '2026-12-31'}):
            try:
                s(**bad)
            except Reject:
                continue
            raise AssertionError(bad)
        g = os.path.join(d, 'g')
        assert move(d, g, True) == 1 and move(d, g, False) == 1 and move(d, g, True) == 0
    print('selftest 통과')


if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']:
        selftest()
    else:
        t = sys.argv[3:] == ['todo']
        n = move(sys.argv[1], sys.argv[2], t)
        sys.exit(1 if t and n else 0)
