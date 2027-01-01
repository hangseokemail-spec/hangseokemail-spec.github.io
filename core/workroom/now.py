#!/usr/bin/env python3
"""상황실의 한 줄기 자료 `now`(1/1 석스님 "너가 노력하지 않아도 실시간으로 탁탁 표시가 되게 구조를 짜서 넣어봐").

집 그림, 하는 일, 하실 일, 막힌 것, 금융 노선도가 모두 이것 하나를 읽는다. 모델을 부르지 않고, AI가 상태를 적어 줄 필요도 없다.
  GET /api/workroom/tick (잠금 뒤)   화면이 3초마다 묻는다. 값이 달라지면 v가 달라지고, 그때만 무거운 /state를 다시 읽는다
  {"v": 값의 지문, "at": 만든 때,
   "work": [{id, who, t, where, st, since, seen, q?}],   하는 일 한 줄에 하나. 멈춘 것, 하는 중, 석스님 기다림, 차례 기다림, 조용함, 끝남 차례
   "todo": [{id, t, at, url?, where?}],                  석스님이 하실 일
   "bad":  [{id, t, why, since, who}],                   막힌 것. 코드가 스스로 아는 것만
   "jobs": [{job, phase(run, ok, fail), start, end}],   서버 작업의 시작과 끝(도는 것과 10분 안에 끝난 것). v에는 안 들어감. 금융 노선도가 읽음
   "n":    {work, ask, line, quiet, done, noname}, "links": 컴퓨터마다 이어졌나}
st는 코드가 정한다
  work   그 컴퓨터나 스레드에서 지금 일한 자국이 있음(live.py)          lost  일하던 컴퓨터의 소식이 끊김
  ask    석스님께 여쭙고 멈춰 있음                                    line  서버 자리를 기다림
  quiet  조용한데 올려 두고 안 합친 것이 있음(끝나지 않은 것이 확실)      done  스스로 끝났다고 알림
  unk    조용하고 남은 것도 안 보임. 끝났는지 코드가 모르므로 「멈춤」에 세지 않고 접어 둔다
사람이 읽는 이름은 스레드가 처음 한 번 `todo.py on "제목"`으로 알린 것이다. 알리지 않은 스레드도 빠뜨리지 않고 「이름을 아직 모르는 일」로 세고, 그 스레드가 마지막에 올린 것의 제목을 코드가 찾아 함께 보인다.
시험: python3 core/workroom/now.py
"""
import hashlib, json
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
NONAME = '이름을 아직 모르는 일'
OLD_H, DONE_H, ASK_H = 3, 2, 72       # 멈춘 일은 끝났다고 알리거나 석스님이 내리실 때까지 남긴다(1/1 디자인팀). 세 시간이 지난 것은 old로 적어 화면이 한 줄로 접는다
NOJOB = '무슨 일인지 모름'
ORDER = {'lost': 0, 'work': 1, 'ask': 2, 'line': 3, 'quiet': 4, 'done': 5, 'unk': 6}


def ts(x):
    try:
        t = datetime.fromisoformat(str(x))
        return t if t.tzinfo else t.replace(tzinfo=KST)
    except ValueError:
        return None


def thread(d, c_run, asked, now, down=None):
    """스레드 한 장(scan-cloud-*.json) → 한 줄. 보일 것이 없으면 None. c_run: 지금 일하는 중인 줄, asked: 이 스레드가 여쭌 하실 일. down: 석스님이 목록에서 내리신 때. 그 뒤 다시 일하면 다시 나온다."""
    sid, mine = str(d.get('sid') or ''), next((r for r in c_run if r.get('sid') == d.get('sid')), None)
    ran, said = ts(d.get('ran')) or ts(d.get('at')), ts(d.get('st_at'))
    o = {'id': sid[-8:], 'who': d.get('who') or 'ca', 't': d.get('t') or (f"{NONAME}(마지막에 올린 것: {d['did']})" if d.get('did') else NONAME), 'where': '스레드', 'seen': ran.isoformat(timespec='seconds') if ran else None}
    hours = (now - ran).total_seconds() / 3600 if ran else 99
    if mine and not (d.get('st') == 'off' and said and ts(mine['since']) <= said):   # 끝났다고 알린 뒤 새로 시작했으면 다시 하는 중
        return dict(o, st='work', since=mine['since'], seen=d['at'])
    if asked:
        return dict(o, st='ask', since=asked['at'], q=asked['t'])
    if d.get('st') == 'off' and said:
        return dict(o, st='done', since=d['st_at']) if (now - said).total_seconds() < DONE_H * 3600 else None
    if d.get('st') == 'ask' and hours < ASK_H:
        return dict(o, st='ask', since=d.get('st_at') or o['seen'])
    if not ran or down and down >= ran:
        return None
    return dict(o, st='quiet' if d.get('prs') else 'unk', since=o['seen'], **({'old': True} if hours >= OLD_H else {}))


def resumed(x, scans, run):
    """여쭌 뒤 그 스레드가 새로 일하기 시작했나. 답을 받은 것이므로 일하는 동안 하실 일에서 뺀다. 답이 아니었으면 멈춘 뒤 다시 나온다."""
    at = ts(x.get('at'))
    return any(x.get('sid') and r.get('sid') == x['sid'] and at and ts(r['since']) and ts(r['since']) > at for r in run)


def build(c, scans, todo, bad, label, jobwho, now=None, taps=None):
    """c: live.collect의 답, scans: scan-cloud 장들, todo: 하실 일(sid 칸이 있을 수 있음), bad: 막힌 것, taps: 석스님이 누르신 때 {번호: 시각}(멈춘 일을 내린 것은 'thread:번호')."""
    now = now or datetime.now(KST)
    todo = [x for x in todo if not resumed(x, scans, c['run'])]
    asks, work = {}, []
    for x in todo:
        asks.setdefault(x.get('sid') or '', x)
    for d in scans:
        r = thread(d, c['run'], asks.get(d.get('sid') or '-'), now, ts((taps or {}).get('thread:' + str(d.get('sid') or '')[-8:])))
        if r:
            work.append(r)
    for r in c['run']:
        if not r.get('sid'):
            work.append({'id': r['key'][-12:], 'who': r['who'], 't': r['task'], 'where': r['where'], 'st': 'work', 'since': r['since'], 'seen': r.get('at') or now.isoformat(timespec='seconds'), **({'via': r['via']} if r.get('via') else {})})
    for r in c['lost']:
        work.append({'id': r['key'][-12:], 'who': r['who'], 't': r['task'], 'where': r['where'], 'st': 'lost', 'since': r['at'], 'seen': r['at']})
    for w in c['wait']:
        if jobwho(w.get('job')) in ('astra', 'gem', 'ca', 'cb'):
            work.append({'id': 'line-' + str(w['job'])[:24], 'who': jobwho(w['job']), 't': label(w['job']), 'where': '서버', 'st': 'line', 'since': w.get('since'), 'seen': w.get('since')})
    for r in work:
        if r['t'] in ('맡은 일', ''):
            r['t'] = NOJOB
    work.sort(key=lambda r: str(r['since']), reverse=True)   # 새로 시작한 일이 위
    work.sort(key=lambda r: ORDER[r['st']])
    n = {k: sum(r['st'] == k for r in work) for k in ORDER}
    n['noname'] = sum(r['t'].startswith(NONAME) for r in work)
    out = {'work': work[:80], 'todo': [{k: v for k, v in x.items() if k != 'sid'} for x in todo], 'bad': bad, 'n': n, 'links': [{k: x[k] for k in ('name', 'state')} for x in c['links']]}
    sig = {**out, 'work': [{k: v for k, v in r.items() if k != 'seen'} for r in out['work']]}
    return {'v': hashlib.sha1(json.dumps(sig, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12], 'at': now.isoformat(timespec='seconds'), **out,
            'links': [{k: x.get(k) for k in ('name', 'state', 'at')} for x in c['links']]}


def members(now_, mem, iso, guess, models):
    """집 그림의 클로드 둘은 이 줄기에서만 만든다(끝난 일을 커밋에서 짐작하던 길은 1/1에 없앰)."""
    for who in ('ca', 'cb'):
        old, rows = mem.get(who) or {}, [r for r in now_['work'] if r['who'] == who and r['st'] in ('work', 'lost')]
        one = lambda r: {'state': 'work' if r['st'] == 'work' else 'wait', 'kind': guess(r['t']), 'task': r['t'] if r['where'] == '스레드' else f"{r['t']} ({r['where']})", 'project': r['where'] + '에서 하는 일', 'since': r['since'], 'last': iso, 'sid': r['id'][-8:],  # noqa: E731
                         'model': models.get(r['id']) or '', **({} if r['st'] == 'work' else {'why': '끊김', 'waiting_on': r['where'] + ' 소식'})}
        keep = {k: old[k] for k in ('model', 'use') if old.get(k)}
        if rows:
            mem[who] = dict(keep, **one(rows[0]), live=True, src='지금 일한 자국을 직접 확인', also=[one(r) for r in rows[1:12]])
        else:
            last = next((r for r in now_['work'] if r['who'] == who and r['st'] == 'done'), None)
            mem[who] = dict(keep, state='rest', kind='rest', task='방금 끝냄: ' + last['t'] if last else '쉬는 중', since=last['since'] if last else iso, last=iso, src='일한 자국이 없는 것을 확인')


def selftest():
    N = datetime(2027, 1, 1, 10, 0, tzinfo=KST)
    at = lambda m: (N - timedelta(minutes=m)).isoformat(timespec='seconds')  # noqa: E731
    S = lambda i, **k: {'sid': '01AmPJ' + i, 'who': 'cb', 't': '일 ' + i, 'at': at(0), 'ran': at(0), **k}  # noqa: E731
    run = [{'who': 'cb', 'sid': '01AmPJa', 'since': at(4), 'key': 'a', 'task': '', 'where': '스레드'}, {'who': 'cb', 'sid': '01AmPJe', 'since': at(1), 'key': 'e', 'task': '', 'where': '스레드'},
           {'who': 'astra', 'since': at(2), 'key': 'job-x', 'task': '표지', 'where': '서버'}]
    scans = [S('a'), S('b', ran=at(30), prs=1), S('c', ran=at(30), st='off', st_at=at(30)), S('d', ran=at(300)), S('e', t=''), S('f', ran=at(20))]
    todo = [{'id': '1', 't': '고르기', 'at': at(20), 'sid': '01AmPJf'}, {'id': '2', 't': '답하신 것', 'at': at(10), 'sid': '01AmPJa'}, {'id': '3', 't': '로그인', 'at': at(9)}]
    c = {'run': run, 'lost': [], 'wait': [{'job': 'j', 'since': at(3)}], 'links': [{'name': '서버', 'state': 'on', 'at': at(0)}]}
    o = build(c, scans, todo, [], lambda j: '기다리는 작업', lambda j: 'gem', N)
    assert [(r['t'], r['st']) for r in o['work']] == [(NONAME, 'work'), ('표지', 'work'), ('일 a', 'work'), ('일 f', 'ask'), ('기다리는 작업', 'line'), ('일 b', 'quiet'), ('일 c', 'done'), ('일 d', 'unk')], o['work']
    assert [x['id'] for x in o['todo']] == ['1', '3'] and 'sid' not in o['todo'][0] and o['n']['work'] == 3 and o['n']['noname'] == 1   # 답을 받아 움직이는 물음은 빠짐
    later = build(c, scans, todo, [], lambda j: '기다리는 작업', lambda j: 'gem', N + timedelta(seconds=5))
    assert later['v'] == o['v'] and later['at'] != o['at']                                            # 달라진 것이 없으면 지문도 그대로
    assert build({**c, 'run': run[1:]}, scans, todo, [], lambda j: '', lambda j: 'gem', N)['v'] != o['v']
    assert '2' in [x['id'] for x in build({**c, 'run': run[1:]}, scans, todo, [], lambda j: '', lambda j: 'gem', N)['todo']]   # 다시 멈췄는데 물음이 남아 있으면 다시 보임
    again = [S('c', st='off', st_at=at(5))]
    r = dict(run[0], sid='01AmPJc')
    assert thread(again[0], [dict(r, since=at(9))], None, N)['st'] == 'done' and thread(again[0], [dict(r, since=at(1))], None, N)['st'] == 'work'
    assert thread(S('d', ran=at(300)), [], None, N)['old'] and thread(S('d', ran=at(300)), [], None, N, N) is None and thread(S('d', ran=at(300)), [], None, N, N - timedelta(hours=9))['st'] == 'unk'
    assert 'd' not in [r['id'][-1] for r in build(c, scans, todo, [], lambda j: '', lambda j: 'gem', N, {'thread:01AmPJd': at(0)})['work']]
    m = {'ca': {'state': 'work', 'task': '옛일'}}
    members(o, m, N.isoformat(), lambda t: 'code', {})
    assert thread(S('g', t='', did='표 고침'), [], None, N)['t'] == NONAME + '(마지막에 올린 것: 표 고침)'
    assert m['ca']['state'] == 'rest' and m['cb']['state'] == 'work' and len(m['cb']['also']) == 1
    print('통과')


if __name__ == '__main__':
    selftest()
