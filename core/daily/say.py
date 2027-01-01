#!/usr/bin/env python3
"""Seoks Daily 글마다 석스님의 답: 「올리기」와 「고칠 곳」(12/31 17:02 "내가 오케이 할 때 등록하면 됨.. 각 글별로").
  서버: qa_api의 POST /radar/daily/say -> save(), GET /radar/daily -> read(). 잠금이 풀린 기기만.
  새 호는 석스님께 먼저(1/1 09:04 "비공개 판으로 내게 먼저 보여줘"): 「공개하기」(id ed, op open)를 누르신 호만 누구에게나 열린다. edition()이 가르고, 앞서 공개한 호는 daily/public.json에 둔다.
  공개한 호 지키기: python3 core/daily/say.py public <서비스 자료 폴더> <장부> <새로 놓을 판>   (서버 작업 daily-put이 새 판을 놓기 바로 앞에)
  옮기기: python3 core/daily/say.py <서비스 자료 폴더> <장부> [todo]   (서버 작업 daily-say. todo는 옮길 것이 없으면 끝 코드 0)
말씀은 비공개 장부 daily/답/<날짜>.jsonl에만 두고, 화면 코드와 이 저장소에는 두지 않는다. 앞줄은 고치지 않는다."""
import datetime as dt
import glob
import json
import os
import re
import sys
import threading
import time

LOCK = threading.Lock()
KST = dt.timezone(dt.timedelta(hours=9))


class Reject(ValueError):
    pass


def lines(data, day, sub='daily-say'):
    """망가진 줄은 버리지 않고 op bad로 남긴다. 그 줄이 되돌리기나 고칠 곳이었을 수 있으니, 앞선 「공개」와 「올리기」가 살아나지 않게(1/1 다른 AI 검토)"""
    out, at = [], ''
    try:
        with open(os.path.join(data, sub, day + '.jsonl'), encoding='utf-8', errors='replace') as f:
            for x in f:
                if good(x):
                    out.append(json.loads(x))
                    at = max(at, out[-1]['at'])   # 장부의 옛 줄이 뒤에 붙어도 망가진 줄은 그때까지의 맨 뒤로 본다
                elif x.strip():
                    out.append({'id': '?', 'op': 'bad', 'at': at})
    except FileNotFoundError:
        pass
    return out


def opened(L):
    """그 호를 누구나 읽게 열었나. 마지막 줄이 open일 때만(shut은 되돌리기). 같은 때면 닫는 쪽이 이긴다"""
    L = sorted((x for x in L if x['id'] in ('ed', '?')), key=lambda x: (x['at'], x['op'] != 'open'))
    return bool(L) and L[-1].get('op') == 'open'


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def edition(data, mine):
    """(보여 줄 판, 가장 새 호를 공개했나). 석스님께는 늘 가장 새 호, 남에게는 공개한 호만. 공개한 호가 없으면 FileNotFoundError"""
    new = os.path.join(data, 'daily', 'latest.json')
    ed = load(new) if mine else peek(new)
    op = bool(ed) and opened(lines(data, str(ed.get('date'))))
    if mine or op:
        return ed, op
    was = load(os.path.join(data, 'daily', 'public.json'))
    if not opened(lines(data, str(was.get('date')))):   # 공개를 되돌린 호나 잘못 놓인 판은 여기서도 막는다
        raise FileNotFoundError('공개한 호 없음')
    return was, op


def public(data, ledger, new):
    """새 판(new)이 놓이면 남에게 보일 것은 그보다 앞서 공개한 가장 새 호다. 글은 장부의 그 날짜 판에서(공개 뒤 고친 것도 따라온다), 코드가 끼운 유동성 칸은 그날 것을 지킨다"""
    to, N = os.path.join(data, 'daily', 'public.json'), load(new)
    now = N['date']
    if dt.date.fromisoformat(now).isoformat() != now:
        raise SystemExit('날짜 모양이 틀림')
    heads = lambda e: {a.get('h') for a in e.get('articles') or [] if isinstance(a, dict) and a.get('h')}
    if opened(lines(data, now)):   # 공개한 날짜를 그대로 둔 채 다른 호를 놓으면 바로 새어 나간다. 앞서 보이던 그 날짜의 판과 견주고, 견줄 판이 없으면 놓지 않는다
        had = next((x for x in (peek(os.path.join(data, 'daily', 'latest.json')), peek(to)) if x and x.get('date') == now and heads(x)), None)
        if not had or not heads(had) & heads(N):
            raise SystemExit(f'{now} 호는 이미 공개했는데 ' + ('기사 제목이 모두 다르다. 날짜를 확인할 것' if had else '견줄 판이 없다. 사람이 확인할 것'))
    days = {os.path.basename(p)[:-6] for r in (os.path.join(data, 'daily-say'), os.path.join(ledger, 'daily', '답')) for p in glob.glob(os.path.join(r, '20*.jsonl'))}
    L = {d: lines(data, d) + lines(ledger, d, 'daily/답') for d in days if d < now}
    day = max((d for d, x in L.items() if opened(x)), default=None)
    if not day:
        print('앞서 공개한 호 없음')
        return
    was = [x for x in (peek(os.path.join(data, 'daily', 'latest.json')), peek(to)) if x and x.get('date') == day]
    ed = peek(os.path.join(ledger, 'daily', day + '.json'))
    if not ed or ed.get('date') != day:   # 파일 이름과 속의 날짜가 다르면 쓰지 않는다
        ed = was[0] if was else None
    if not ed:
        raise SystemExit(f'공개한 {day} 호의 판을 찾지 못함')
    if was and was[0].get('flow'):
        ed['flow'] = was[0]['flow']
    with open(to + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(ed, f, ensure_ascii=False)
    os.replace(to + '.tmp', to)
    print('누구나 보는 호', day)


def peek(p):
    try:
        return load(p)
    except (OSError, ValueError):
        return None


def read(data, day):
    """{글 번호: {ok: 지금 올려도 되나, fix: [아직 안 고친 말씀], again: 고친 글을 다시 보실 차례인가}}
    올리기는 그 글의 마지막 줄이 ok일 때만이다. 고칠 곳이 오면 앞선 ok는 사라지고, 고친 글(fixed)을 보시고 다시 누르셔야 산다."""
    out = {}
    L = lines(data, day) if re.fullmatch(r'20\d\d-\d\d-\d\d', str(day)) else []
    for x in sorted((x for x in L if x['id'] != 'ed'), key=lambda x: str(x.get('at', ''))):   # 장부에서 되받은 줄은 뒤에 붙으므로 때로 줄 세운다
        if x['op'] == 'bad':
            for o in out.values():
                o['ok'] = False
            continue
        o = out.setdefault(x['id'], {'ok': False, 'fix': [], 'again': False})
        if x['op'] == 'fix':
            o['fix'].append(x.get('text', ''))
            o['ok'] = o['again'] = False
        elif x['op'] == 'fixed':
            o.update(ok=False, fix=[], again=True)
        else:
            o['ok'] = x['op'] == 'ok' and not o['fix']
    return out


def save(data, body):
    day, key, op, text = (str(body.get(k) or '').strip() for k in ('date', 'id', 'op', 'text'))
    try:
        with open(os.path.join(data, 'daily', 'latest.json'), encoding='utf-8') as f:
            ed = json.load(f)
    except (OSError, ValueError):
        raise Reject('오늘 판을 읽지 못함')
    L = {'a': ed.get('articles'), 'r': ed.get('res')}.get(key[:1]) or []
    late = op == 'fix' and re.fullmatch(r'20\d\d-\d\d-\d\d', day) and 0 < (dt.date.fromisoformat(str(ed.get('date'))) - dt.date.fromisoformat(day)).days <= 7   # 밤에 적다 새 호가 나와도 말씀은 받는다
    if key == 'ed':
        if op not in ('open', 'shut'):
            raise Reject('보낸 모양이 틀림')
        if day != ed.get('date'):
            raise Reject('새 호가 나왔습니다. 화면을 다시 열어 주세요')
        with LOCK:
            had = lines(data, day)
            if opened(had) != (op == 'open'):   # 두 번 눌러도 한 번만
                if len(had) >= 200:
                    raise Reject('오늘은 더 받을 수 없습니다')
                time.sleep(.002)   # 열고 닫은 때가 겹치지 않게
                add(data, day, {'at': dt.datetime.now(KST).isoformat(timespec='milliseconds'), 'id': key, 'op': op})
        return {'ok': True, 'say': read(data, day), 'open': op == 'open'}
    if not re.fullmatch(r'[ar][1-9]', key):
        raise Reject('보낸 모양이 틀림')
    if not late and (day != ed.get('date') or int(key[1]) > len(L)):
        raise Reject('새 호가 나왔습니다. 화면을 다시 열어 주세요')
    if op not in ('ok', 'undo', 'fix') or (op != 'fix' and key[0] != 'a'):
        raise Reject('보낸 모양이 틀림')
    if op == 'fix' and not text:
        raise Reject('고칠 곳을 적어 주세요')
    if len(text) > 3000:
        raise Reject('3,000자까지 보낼 수 있습니다')
    row = {'at': dt.datetime.now(KST).isoformat(timespec='milliseconds'), 'id': key, 'h': str(body.get('h') or '')[:200] if late else L[int(key[1]) - 1].get('h'), 'op': op}
    if op == 'fix':
        row['text'] = text
    with LOCK:
        had = lines(data, day)
        if len(had) >= 200:
            raise Reject('오늘은 더 받을 수 없습니다')
        if op == 'ok' and read(data, day).get(key, {}).get('fix'):
            raise Reject('고친 글을 보신 뒤에 올리기를 눌러 주세요')
        if not (had and op == 'fix' and text in read(data, day).get(key, {}).get('fix', [])):   # 두 번 눌러도 한 번만
            add(data, day, row)
    return {'ok': True, 'say': read(data, day)}


def add(data, day, row):
    os.makedirs(os.path.join(data, 'daily-say'), exist_ok=True)
    p = os.path.join(data, 'daily-say', day + '.jsonl')
    tail(p, [json.dumps(row, ensure_ascii=False)])


def tail(p, rows):
    """쓰다 끊긴 줄에 이어 붙지 않게 줄을 더한다"""
    cut = False
    if os.path.exists(p):
        with open(p, 'rb') as f:
            t = f.read()
            cut = bool(t) and not t.endswith(b'\n')
    with open(p, 'a', encoding='utf-8') as f:
        f.write(('\n' if cut else '') + '\n'.join(rows) + '\n')


def good(x):
    try:
        o = json.loads(x)
        return isinstance(o, dict) and all(isinstance(o.get(k), str) for k in ('id', 'op', 'at'))
    except ValueError:
        return False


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
        with open(p, encoding='utf-8') as f:
            mine = f.read().splitlines()
        back = [x for x in had.splitlines() if x not in mine and good(x)]   # 고쳤다는 줄(fixed)과 채팅 말씀을 화면에도 보인다
        n += len(new) + len(back)
        if back and not todo:
            try:
                tail(p, back)
            except OSError as e:   # 되돌려 적지 못해도 새 답은 옮긴다
                print('화면 쪽에 되돌려 적지 못함', e)
        if new and not todo:   # 장부에는 채팅으로 하신 말씀과 fixed 줄도 있으니 덮지 않고 없는 줄만 더한다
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
        assert s(id='a1', op='undo')['say'] == {'a1': {'ok': False, 'fix': ['둘째 문장\n어색함'], 'again': False}}
        for bad in ({'id': 'a4', 'op': 'ok'}, {'id': 'r1', 'op': 'ok'}, {'id': 'a1', 'op': 'fix'}, {'id': '../x', 'op': 'ok'}, {'id': 'a1', 'op': 'fix', 'text': '가' * 3001}, {'id': 'a1', 'op': 'ok', 'date': '2026-12-31'}, {'id': 'a1', 'op': 'ok'}, {'id': 'a1', 'op': 'fix', 'text': '가', 'date': '2026-12-20'}):
            try:
                s(**bad)
            except Reject:
                continue
            raise AssertionError(bad)
        g = os.path.join(d, 'g')
        assert move(d, g, True) == 3 and move(d, g, False) == 3 and move(d, g, True) == 0
        s(id='a2', op='ok')
        assert s(id='a2', op='fix', text='숫자')['say']['a2'] == {'ok': False, 'fix': ['숫자'], 'again': False}
        with open(os.path.join(g, 'daily', '답', '2027-01-01.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps({'at': '2099-01-01T00:00:00+09:00', 'id': 'a2', 'op': 'fixed'}) + '\n망가진 줄\n')
        assert move(d, g, True) == 3 and move(d, g, False) == 3 and move(d, g, True) == 0 and read(d, '2027-01-01')['a2'] == {'ok': False, 'fix': [], 'again': True}
        s(id='a1', op='fix', text='어제 글', date='2026-12-31', h='어제 제목')
        assert lines(d, '2026-12-31')[0]['h'] == '어제 제목'
        put = lambda p, o: (os.makedirs(os.path.dirname(p), exist_ok=True), open(p, 'w', encoding='utf-8').write(json.dumps(o)))
        D, new = os.path.join(d, 'daily', 'latest.json'), os.path.join(d, 'new.json')
        def anon():
            try:
                return edition(d, False)[0]['date']
            except FileNotFoundError:
                return None
        assert anon() is None and edition(d, True)[0]['date'] == '2027-01-01'
        had = read(d, '2027-01-01')
        assert s(id='ed', op='open')['open'] and s(id='ed', op='open')['open'] and anon() == '2027-01-01' and read(d, '2027-01-01') == had
        assert not s(id='ed', op='shut')['open'] and anon() is None and s(id='ed', op='open')['open']
        led = os.path.join(g, 'daily', '답', '2027-01-01.jsonl')
        left = open(led, encoding='utf-8').read().replace('망가진 줄\n', '')
        open(led, 'w', encoding='utf-8').write(left)
        put(D, {**load(D), 'flow': {'key': '첫날'}}), put(os.path.join(g, 'daily', '2027-01-01.json'), {'date': '2027-01-01', 'articles': ['고친 글']})
        put(new, {'date': '2027-01-02'}), public(d, g, new), os.replace(new, D)
        assert anon() == '2027-01-01' and edition(d, True) == ({'date': '2027-01-02'}, False)
        assert load(os.path.join(d, 'daily', 'public.json')) == {'date': '2027-01-01', 'articles': ['고친 글'], 'flow': {'key': '첫날'}}
        put(new, {'date': '2027-01-03'}), public(d, g, new), os.replace(new, D)   # 2일 호는 말씀이 없었으니 끝내 열리지 않는다
        assert anon() == '2027-01-01' and load(os.path.join(d, 'daily', 'public.json'))['flow'] == {'key': '첫날'}
        # 1/1 다른 AI가 짚은 길
        say = os.path.join(d, 'daily-say', '2027-01-01.jsonl')
        keep = open(say, encoding='utf-8').read()
        open(say, 'a', encoding='utf-8').write('{"at": "2099-01-01T00:00:00+09:00", "id": "ed", "op": "sh')   # 끊긴 되돌리기
        assert anon() is None
        add(d, '2027-01-01', {'at': '2099-01-01T00:00:01+09:00', 'id': 'ed', 'op': 'open'})
        assert anon() == '2027-01-01'
        open(say, 'w', encoding='utf-8').write(keep)
        led = {'at': '2027-01-01T01:00:00+09:00', 'id': 'a9', 'op': 'ok'}   # 되받은 옛 줄 뒤에서 끊겨도
        open(say, 'a', encoding='utf-8').write(json.dumps(led) + '\n{"op": "sh')
        assert anon() is None and not any(v['ok'] for v in read(d, '2027-01-01').values())
        tail(say, [json.dumps(led)])
        assert lines(d, '2027-01-01')[-1] == led
        open(say, 'w', encoding='utf-8').write(keep)
        E = lambda op: {'at': '2027-01-01T09:00:00+09:00', 'id': 'ed', 'op': op}
        assert not opened([E('open'), E('shut')]) and not opened([E('shut'), E('open')])
        add(d, '2027-01-02', {**E('open'), 'at': '2027-01-03T00:00:00+09:00'})
        put(os.path.join(g, 'daily', '2027-01-02.json'), {'date': '2027-01-03', 'articles': ['아직 안 연 글']})   # 이름과 속의 날짜가 다른 판
        put(new, {'date': '2027-01-04'})
        try:
            public(d, g, new)
            raise AssertionError('날짜가 다른 판을 받음')
        except SystemExit:
            pass
        assert anon() == '2027-01-01'
        add(d, '2027-01-01', {**E('shut'), 'at': '2100-01-01T00:00:00+09:00'})
        assert anon() is None   # public.json이 남아 있어도 되돌린 호는 안 보인다
        add(d, '2027-01-01', {**E('open'), 'at': '2100-01-02T00:00:00+09:00'})
        open(D, 'w').write('{'), put(new, {'date': '2027-01-01', 'articles': [{'h': '다른 글'}]})
        assert anon() == '2027-01-01'   # 새 판이 깨져도 앞서 공개한 호는 열린다
        for one in ({'date': '2026-12-31'}, {'date': '2027-01-01', 'articles': [{'h': '가'}]}):
          put(D, one)
          try:
            public(d, g, new)
            raise AssertionError('공개한 날짜에 다른 호')
          except SystemExit:
            pass
        put(new, {'date': '2027-01-01', 'articles': [{'h': '가', 'dek': '고침'}]}), public(d, g, new)   # 같은 호를 고친 것은 놓인다
        f = lambda: save(d, {'date': '2027-01-01', 'id': 'a1', 'op': 'fix', 'text': '같은 말씀'})['say']['a1']['fix'].count('같은 말씀')   # 고친 뒤 다시 하신 같은 말씀은 새로 받는다
        assert f() == 1 and f() == 1
        add(d, '2027-01-01', {'at': dt.datetime.now(KST).isoformat(timespec='milliseconds'), 'id': 'a1', 'op': 'fixed'})
        time.sleep(.002)
        assert read(d, '2027-01-01')['a1']['again'] and f() == 1
    print('selftest 통과')


if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']:
        selftest()
    elif sys.argv[1:2] == ['public']:
        public(*sys.argv[2:5])
    else:
        t = sys.argv[3:] == ['todo']
        n = move(sys.argv[1], sys.argv[2], t)
        sys.exit(1 if t and n else 0)
