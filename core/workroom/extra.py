#!/usr/bin/env python3
"""작업실 상태(/api/workroom/state)에 얹는 칸들. 모두 이미 있는 기록에서 만들고 모델을 부르지 않는다.

  usage  AI마다 남은 사용량   core/ops/ai_usage*.json (core/runner/ai_usage.py가 서버와 집 PC에서 잰 값)
  map    금융 노선도          core/runner/jobs.json, core/ops/runner_status.json, 자료 폴더 workroom/now, 장부 finance-map/map.json (map_state.py)
  relay  넘기고 받는 흐름      core/design/desk/box (디자인 검수 장부의 맡긴 시각과 답한 시각)
  next   다음 일정            core/ops/fin_stop/plan.json, B가 쉬는 시간의 끝, 편지의 마감 (board.py)
  alarm  먼저 볼 것            승인실 질문, 전달 안 된 답, 정기 업무 누락, 막힌 것. 줄마다 이어받을 글(take)

칸의 모양은 디자인팀 README(core/design/review/workroom)가 정했다. 한 칸이 깨져도 나머지는 나가고, 깨진 칸은 넣지 않는다.
시험: python3 core/workroom/extra.py selftest
"""
import calendar
import datetime as dt
import glob
import hashlib
import importlib.util as _ilu
import json
import math
import os
import re
import sys
import threading
import time

KST = dt.timezone(dt.timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
SEAT = {'오퍼스': 'ca', '클로드': 'ca', '아스트라': 'astra', '네온': 'gem', '뮤즈': 'muse', '피클': 'pickle', '그록': 'grok'}
USAGE = {'claude-a': 'ca', 'claude-b': 'cb', 'astra': 'astra', 'astra-b': 'astra-b', 'neon': 'gem', 'grok': 'grok', 'muse': 'muse', 'pickle': 'pickle', 'api': 'api', 'neon-chat': 'gem-chat', 'agy-claude': 'gem-claude'}
NAMES = {'ca': '클로드 A가', 'astra': '아스트라가', 'gem': '네온이', 'grok': '그록이', 'muse': '뮤즈가', 'pickle': '피클이'}
OLD_MIN = 100     # 서버가 30분마다 잰다(12/30 석스님 "남은 용량 확인 텀은 주기가 어찌 되지?"). 긴 작업 하나에 막혀도 견디게 잡았고, 그보다 오래된 값은 '마지막 값'
HAND_MIN = 130    # 뮤즈, 피클, 제미나이 채팅은 한 시간마다(12/30 석스님 "아무리 못해도 1시간"). 한 번 거르면 흐리게
RELAY_H = 12      # 이만큼 소식 없는 흐름은 '지금 하는 일'로 보이지 않는다
SEAT_MIN = 60     # 검수 자리의 시한은 20~40분(core/design/desk/README.md)
RUN_MIN = 240     # 끝 표시를 못 남기고 죽은 작업이 계속 도는 것처럼 보이지 않게


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def ts(x):
    try:
        t = dt.datetime.fromisoformat(str(x))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=KST)


def mod(name):
    sp = _ilu.spec_from_file_location('workroom_' + name, os.path.join(HERE, name + '.py'))
    m = _ilu.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def out_of(u):
    return not u.get('old') and any(k in u and u[k]['left'] < 1 for k in ('h5', 'day', 'wk'))


def ledger_usage():
    """비공개 장부에 있는 사용량: 눈으로 보고 적은 값(told)과 뮤즈가 결과 끝에 적는 줄."""
    sp = _ilu.spec_from_file_location('workroom_meter', os.path.join(HUB, 'core', 'runner', 'ai_usage.py'))
    m = _ilu.module_from_spec(sp)
    sp.loader.exec_module(m)
    r = m.muse_line()
    return [load(m.TOLD) if m.TOLD else None, {'ais': [r] if r else []}]


def usage(files, now):
    best = {}
    for d in files:
        for r in (d or {}).get('ais') or []:
            if r.get('windows') and ts(r.get('at')) and (r['id'] not in best or ts(r['at']) > ts(best[r['id']]['at'])):
                best[r['id']] = r
    out = []
    for i, who in USAGE.items():
        r = best.get(i)
        if not r:
            continue
        o = {'who': who, 'at': r['at'], 'how': r.get('how')}
        if r.get('miss') or (now - ts(r['at'])).total_seconds() > (HAND_MIN if who in ('muse', 'pickle', 'gem-chat') else OLD_MIN) * 60:
            o['old'] = True
        for w in r['windows']:
            end = ts(w.get('reset'))
            if end and end <= now:
                continue   # 이미 다시 찼을 한도의 옛 값은 틀린 값이다
            k = {'5시간': 'h5', '하루': 'day', '주간': 'wk', '이달 예산': 'mo', '이달 한도': 'mo'}.get(w['name'])
            if k:
                o[k] = {'left': w['left_pct'], 'reset': w.get('reset')}
        if i == 'api':
            o['name'] = r['name']
            if r.get('usable') is False and 'mo' in o:
                o['usable'] = False   # 예산이 남은 것과 쓸 수 있는 키가 있는 것은 다른 사실이라 따로 싣는다
                o['note'] = '남은 것은 우리가 정한 이달 예산입니다. 지금 쓸 수 있는 키는 없습니다'
        if any(k in o for k in ('h5', 'day', 'wk', 'mo')):
            out.append(o)
    g, c = next((o for o in out if o['who'] == 'gem'), None), next((o for o in out if o['who'] == 'gem-chat'), None)
    out = [o for o in out if o is not c]
    if g:   # 네온은 안티그래비티와 제미나이 채팅의 한도가 따로다(12/29 석스님). 모르면 비워 두고 지어내지 않는다
        g['chat'] = {k: v for k, v in c.items() if k != 'who'} if c else None
        g['via'] = 'chat' if out_of(g) and not out_of(c or {}) else 'agy'
    return out


GATE = os.environ.get('SEOKS_AI_GATE_STATUS', '/srv/seoks/state/ai-gate/status.json')
PURSES = {'claude-a': '클로드 A', 'claude-b': '클로드 B', 'openai': '오픈AI', 'google': '구글'}


def amount(v):
    return v if type(v) in (int, float) and math.isfinite(v) and v >= 0 else None


def credit_label(s):
    return re.sub(r'[ _-]', '', str(s)).lower()


def purse(x):
    eng = x.get('engine')
    if eng == 'claude' and x.get('key') in ('A', 'B'):
        return 'claude-' + x['key'].lower()
    if eng in ('openai', 'google'):
        return eng
    label = credit_label(x.get('id')) + credit_label(x.get('name'))
    for i, pattern in (('claude-a', '클로드a|claudea'), ('claude-b', '클로드b|claudeb'),
                       ('openai', '오픈ai|openai|gpt'), ('google', '구글|google|gemini|제미나이')):
        if re.search(pattern, label):
            return i


def credit_spent(now, since, keys, folders):
    """통로와 클로드 묶음 처리 장부를 달마다 한 번씩 읽는다. key는 A/B 등 장부의 구분 이름이다."""
    if not folders:
        return {}, {}
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today, after = dict.fromkeys(PURSES, 0), dict.fromkeys(since, 0)
    month = start.date().replace(day=1)
    first = min([start, *since.values()]).date().replace(day=1)
    claude = {'A': 'claude-a', 'B': 'claude-b'}
    while month >= first:
        for folder in dict.fromkeys(folders):
            batch = folder != folders[0]
            path = os.path.join(folder, f'{month:%Y-%m}.jsonl')
            if batch and not os.path.exists(path):
                continue   # 묶음 처리가 없는 달
            try:
                with open(path, encoding='utf-8') as f:
                    for line in f:
                        if not line.strip():
                            continue
                        r = json.loads(line)
                        usd = amount(r.get('usd'))
                        if usd == 0:   # 중복이라 건너뛴 일은 키도 없다
                            continue
                        eng, key = r.get('engine', 'claude'), r.get('key')
                        if eng not in ('claude', 'openai', 'google') or batch and eng != 'claude':
                            continue
                        at = ts(r.get('at'))
                        if not at:
                            raise ValueError
                        if at > now:
                            continue
                        slot = claude.get(key) if eng == 'claude' else eng
                        if key and slot in keys and keys[slot] != key:
                            continue
                        if not slot or (not key and slot in keys):
                            usd = None   # 어느 키로 썼는지 모르면 그 회사만 비운다
                        for i in [slot] if slot else claude.values():
                            for sums, cut in ((today, start), (after, since.get(i))):
                                if cut and at >= cut and sums[i] is not None:
                                    sums[i] = sums[i] + usd if usd is not None else None
            except (OSError, ValueError, AttributeError, TypeError):
                for i in claude.values() if batch else PURSES:
                    if month.month == now.month and month.year == now.year:
                        today[i] = None
                    if i in since and since[i].date().replace(day=1) <= month:
                        after[i] = None
        month = (month - dt.timedelta(days=1)).replace(day=1)
    return today, after


def credit_pairs(plans, status):
    def same(i, p, x):
        # 통로는 회사와 장부 구분 이름을 따로 보내지 않는다. 회사만 같으면 충전금일 수도 있다.
        slot = purse(x)
        if slot and slot != i:
            return False
        if slot == i and i.startswith('claude-'):   # 클로드는 이름에 A/B가 있다
            return True
        return credit_label(p['id']) == credit_label(x['id']) or bool(p.get('name') and p['name'] == x.get('name'))

    # gate.status는 번호와 이름을 보낸다. ask_credit.purses처럼 번호가 같은 짝부터 떼어 둔다.
    rest = {k: x for k, x in status.items() if k not in plans}
    companies = {p.get('engine') for p in plans.values()}
    for k, p in plans.items():
        x = status.get(k, {})
        i = purse(p) or purse(x)
        if not i:
            continue
        companies.add(i.split('-')[0])
        if not x:
            matches = [j for j, r in rest.items() if same(i, p, r)]
            if len(matches) == 1:
                x = rest.pop(matches[0])
        yield i, p, x
    for x in rest.values():
        i = purse(x)
        if i and i.split('-')[0] not in companies:
            yield i, {}, x


def credits(d, now, plan=(), folders=()):
    """잠긴 상태에만 싣는다. 통로가 모르는 잔액은 일감 장부에서 마지막으로 본 값으로 보충한다."""
    at = ts(d.get('at')) if isinstance(d, dict) else None
    status = {x['id']: x for x in (d.get('items') or []) if isinstance(x, dict) and isinstance(x.get('id'), str)} if at else {}
    plans = {p['id']: p for p in plan if isinstance(p, dict) and isinstance(p.get('id'), str)}
    grants, since, keys = {i: [] for i in PURSES}, {}, {}
    for i, p, x in credit_pairs(plans, status):
        if p.get('key'):
            keys[i] = p['key']
        end, seen = ts(x.get('expires')) or ts(p.get('end')), ts(p.get('seen'))
        left, cur, observed = amount(x.get('left')), x.get('cur') or 'USD', (ts(x.get('at')) or at) if x else None
        # 통로는 클로드 잔액에서 쓴 돈을 빼지 않는다. 장부에 본 시각이 있으면 거기서부터 뺀다.
        manual = amount(p.get('left'))
        if manual is not None and (left is None or seen and (i.startswith('claude-') or seen > observed)):
            left, cur, observed = manual, 'USD', seen
        # ask_credit.turned와 같이 달마다 다시 차는 날부터 새로 센다.
        renewed = False
        while end and end <= now and amount(p.get('renew')):
            if not observed or observed <= end or left is None:
                left, cur, observed, renewed = p['renew'], 'USD', end, True
            y, m = end.year + end.month // 12, end.month % 12 + 1
            end = end.replace(year=y, month=m, day=min(end.day, calendar.monthrange(y, m)[1]))
        if end and end <= now:
            left = None
        if i.startswith('claude-') and left is not None and observed and cur == 'USD':
            since[i] = observed.astimezone(KST)
        grants[i].append(dict(left=left, cur=cur, seen=seen or (None if renewed else observed), end=end, renewed=renewed, usable=x.get('usable', p.get('ok')),
                              note=x.get('note'), resets=x.get('resets'), given=amount(x.get('given')) or amount(p.get('renew'))))
    if not any(grants.values()) and not folders:
        return None
    today, after = credit_spent(now, since, keys, folders)
    items = []
    for i, name in PURSES.items():
        rows = [g for g in grants[i] if not g['end'] or g['end'] > now] or grants[i]
        g = rows[0] if rows else {}
        left = sum(r['left'] for r in rows) if rows and all(r['left'] is not None and r['cur'] == g['cur'] for r in rows) else None
        if left is not None and after.get(i) is not None:
            left = max(0, left - after[i])
        end = min((r['end'] for r in rows if r['end'] and r['left'] != 0), default=g.get('end'))
        seen = min((r['seen'] for r in rows if r['seen']), default=None)
        usable = [r['usable'] for r in rows if r['usable'] is not None]
        # 끝 시각부터는 못 쓴다. 화면에는 마지막으로 쓸 수 있는 한국 날짜를 보인다.
        expires = (end.astimezone(KST) - dt.timedelta(seconds=1)).date().isoformat() if end else None
        items.append(dict(id=i, name=name, cur=g.get('cur', 'USD'), left=left, today=today.get(i),
                          expires=expires, seen=seen.isoformat() if seen else None,
                          first=len(rows) > 1, renewed=any(r['renewed'] for r in rows), given=g.get('given') if len(rows) == 1 else None,
                          usable=any(usable) if usable else None, note=g.get('note'), resets=g.get('resets')))
    return {'at': now.isoformat(timespec='seconds'), 'old': not at or (now - at).total_seconds() > 30 * 60, 'items': items}


TODO_DONE = 'todo-done.json'   # 석스님이 화면에서 누른 줄 {번호: 누른 시각}. 자료 폴더에만 둔다
_todo_lock = threading.Lock()


def todo_done(L, body):
    """완료 시각을 기록한다. 되돌릴 때는 같은 번호의 더 새 완료 기록을 지우지 않는다."""
    i = str((body or {}).get('id') or '')[:60]
    if not i:
        return {'ok': False, 'error': '번호가 없음'}
    p = os.path.join(L, 'workroom-beats', TODO_DONE)
    with _todo_lock:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        d = load(p, {}) or {}
        if body.get('undo') is True:
            if i in d and body.get('stamp') and body['stamp'] != d[i]:
                return {'ok': False, 'error': '다른 완료 기록이 있음'}
            d.pop(i, None)
        else:
            d[i] = dt.datetime.now(KST).isoformat(timespec='microseconds')
        tmp = p + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(dict(sorted(d.items(), key=lambda x: x[1])[-100:]), f, ensure_ascii=False)
        os.replace(tmp, p)
        _cache['t'] = 0
        return {'ok': True, 'id': i, 'stamp': d.get(i)}


def did(x, L, gate):
    """하셨는지 서버가 스스로 아는 일. check 칸: 'key:openai'(그 키로 답이 옴), 'wealth' 또는 'wealth:one,council'(적은 뒤 자산관리사에 그렇게 물어 답을 받음), 'ask:<번호>'(카드에 답함). 모르면 False."""
    k, _, v = str(x.get('check') or '').partition(':')
    if k == 'key':
        return any(v and v in (g.get('id'), g.get('name')) and g.get('usable') is True for g in (gate or {}).get('items') or [])
    if k == 'wealth':
        got = {str(a.get('mode')) for a in (load(p, {}) for p in glob.glob(os.path.join(L, 'wealth', 'ask', '2*.json'))) if isinstance(a, dict) and a.get('status') == '답함' and str(a.get('at') or '') and (ts(a['at']) or ts(x['at'])) > ts(x['at'])}
        return bool(got) and set(filter(None, v.split(','))) <= got
    if k == 'ask':
        return any(isinstance(a, dict) and a.get('id') == v and a.get('state') == 'answered' for a in (load(p, {}) for p in glob.glob(os.path.join(L, 'workroom-asks', '*.json'))))
    return False


def todo(d, now, L='', gate=None):
    """석스님이 하실 일: 프로젝트 스레드에서 기다리는 것. 비공개 장부 command/workroom/todo.json {"items": [{id, t, url, where, at}]}.
    show(보일 때)가 아직 안 된 줄은 내보내지 않고, 되면 그때 새로 적은 것으로 친다.
    끝난 것은 목록에서 지운다. 사흘 동안 아무도 다시 적지 않은 것(at)은 이미 끝났을 수 있어 보이지 않는다."""
    out, tap = [], load(os.path.join(L, 'workroom-beats', TODO_DONE), {}) if L else {}
    for x in (d or {}).get('items') or []:
        at, show = ts(x.get('at')), ts(x.get('show'))
        if show and show > now:
            continue
        at = max(at, show) if at and show else at
        if at and ((ts((tap or {}).get(str(x.get('id')))) or at) > at or did(x, L, gate)):
            continue
        if x.get('t') and at and 0 <= (now - at).total_seconds() + 300 < 3 * 86400:
            out.append({'id': str(x.get('id') or x['t']), 't': str(x['t'])[:80], 'at': at.isoformat(timespec='seconds') if show else x['at'], **({'url': x['url']} if str(x.get('url') or '').startswith('https://') else {}), **({'where': str(x['where'])[:40]} if x.get('where') else {}), **({'sid': str(x['sid'])[:40]} if x.get('sid') else {})})
    return out[:12]


def todo_file(L, api):
    """장부가 바뀌면 서버 작업 workroom-todo가 1분 안에 놓는 사본과 서버의 장부 가운데 나중에 바뀐 것(장부 사본은 긴 작업이 쥐고 있으면 늦는다)."""
    F = [os.path.join(L, 'workroom-beats', 'todo.json'), os.path.join(api._LEDGER, 'command', 'workroom', 'todo.json')]
    return max(F, key=lambda f: os.path.getmtime(f) if os.path.exists(f) else 0)


def todo_now(L, api):
    """하실 일을 지금 읽는다. 누르신 것과 답하신 것이 다음 물음(3초)에 바로 빠지게 묵혀 두지 않는다."""
    return todo(load(todo_file(L, api)), dt.datetime.now(KST), L, load(GATE))


def bad_rows(al, jobs, rs, label, now):
    """막힌 것: 코드가 스스로 아는 것만. 차례에 안 돈 정기 작업, 이어서 실패하는 작업, 전달되지 않은 답, 끊긴 기록. AI가 적은 줄은 넣지 않는다."""
    out, st = [], rs.get('jobs') or {}
    for r in al.get('rows') or []:
        if r['kind'] == 'undelivered':
            out.append({'id': r['id'], 't': '고르신 답이 맡은 쪽에 전달되지 않음', 'why': '전달 안 됨', 'since': r['since'], 'who': r.get('who') or ''})
        if r['kind'] == 'miss' and (not ts(r.get('last')) or (now - ts(r['last'])).total_seconds() > 30 * 3600):   # 하루에 두 번 거는 작업은 앞 차례가 되면 뒤 차례를 건너뛴다. 그날 한 번 됐으면 막힌 것이 아니다
            out.append({'id': r['id'], 't': label(r['id'][4:]), 'why': '정해진 때에 안 돎', 'since': r['since'], 'who': ''})
    for j in jobs:
        s = st.get(j.get('name')) or {}
        if j.get('enabled', True) and j.get('cron') and (s.get('fail_streak') or 0) >= 2 and ts(s.get('last_end')) and (now - ts(s['last_end'])).total_seconds() < 3 * 86400:
            out.append({'id': 'fail-' + j['name'], 't': label(j['name']), 'why': f"이어서 {s['fail_streak']}번 실패", 'since': s['last_end'], 'who': ''})
    if not al.get('jobs_ok'):
        out.insert(0, {'id': 'jobs', 't': '서버 작업 기록', 'why': '소식이 끊겨 실패를 알 수 없음', 'since': al.get('jobs_at'), 'who': ''})
    return out[:12]


def bad_now(L, api):
    return get(L, api, 30).get('bad') or []


def now_files(folder, now):
    """실행기가 작업의 시작과 끝마다 적는 파일 → {작업: {phase, start, end}}. 시작만 남고 오래된 것은 죽은 작업이라 뺀다."""
    out = {}
    for p in glob.glob(os.path.join(folder, '*.json')):
        b = load(p, {})
        t = ts(b.get('start')) if isinstance(b, dict) else None
        if t and (b.get('phase') != 'run' or 0 <= (now - t).total_seconds() < RUN_MIN * 60):
            out[os.path.basename(p)[:-5]] = b
    return out


def relay_one(d, now=None):
    """검수 장부 한 장 → 만든 이, 이번 바퀴에 본 이들, 다음에 쥘 이. 차례는 적힌 시각만으로 정한다."""
    who = lambda s: SEAT.get(re.split(r'[\s(]', str(s or ''))[0])  # noqa: E731
    maker = who(d.get('maker'))
    seats = sorted([s for s in d.get('seats') or [] if s.get('round') == d.get('round') and who(s.get('seat')) and s.get('asked')], key=lambda s: s['asked'])
    if now:   # 시한을 훌쩍 넘긴 자리는 지금 쥐고 있는 것이 아니다
        seats = [s for s in seats if s.get('at') or not ts(s['asked']) or (now - ts(s['asked'])).total_seconds() < SEAT_MIN * 60]
    if not maker or not seats:
        return None
    fixed = [f['at'] for f in d.get('fixed') or [] if f.get('at')]
    steps = [{'who': maker, 'do': '고치기' if fixed else '만들기', 'from': fixed[-1] if fixed else d['opened'], 'to': seats[0]['asked']}]
    steps += [{'who': who(s['seat']), 'do': '살피기', 'from': s['asked'], **({'to': s['at']} if s.get('at') else {})} for s in seats]
    if all(s.get('at') for s in seats):
        last, team = max(s['at'] for s in seats), next((t for t in d.get('team') or [] if t.get('round') == d.get('round')), None)
        if any(s.get('result') == '반려' for s in seats) or team and team.get('result') == '반려':
            steps.append({'who': maker, 'do': '고치기', 'from': max(last, (team or {}).get('at') or last)})
        elif team:
            steps.append({'who': 'ca', 'as': '디자인팀', 'do': '확인', 'from': last, 'to': max(last, team['at'])})
        elif not now or not ts(last) or (now - ts(last)).total_seconds() < SEAT_MIN * 60:   # 답을 장부에 안 적은 채 시한이 지난 확인을 '하는 중'으로 세지 않는다
            steps.append({'who': 'ca', 'as': '디자인팀', 'do': '확인', 'from': last})
    return {'id': d['id'], 'title': d.get('app') or d['id'], 'app': d.get('app') or '', 'steps': steps}


def relay(box, now):
    rows = []
    for d in box:
        try:
            r = relay_one(d, now)
        except (KeyError, TypeError):
            continue
        if r:
            last = max(x for s in r['steps'] for x in (s.get('from'), s.get('to')) if x)
            if ts(last) and (now - ts(last)).total_seconds() < RELAY_H * 3600:
                rows.append((last, r))
    same = {}
    for last, r in sorted(rows, key=lambda x: x[0], reverse=True):   # 한꺼번에 맡겨 같은 길을 가는 것들은 한 줄로
        same.setdefault(json.dumps([[s['who'], s['do'], str(s.get('from'))[:15], 'to' in s] for s in r['steps']]), []).append(r)
    rows = [{**g[0], 'title': f"{g[0]['title']} 외 {len(g) - 1}개"} if len(g) > 1 else g[0] for g in same.values()]
    rows.sort(key=lambda r: -len({s['who'] for s in r['steps']}))   # 여러 AI가 오간 일부터
    done = lambda r: all(s.get('to') for s in r['steps'])  # noqa: E731
    return [r for r in rows if not done(r)] + [r for r in rows if done(r)][:3]


def missed(jl, status, checked):
    """켜 둔 서버 작업 가운데 정해진 차례가 지났는데 돈 기록이 없는 것. 실행기가 마지막으로 살핀 때(checked)를 기준으로만 말한다.
    조건이 맞아 스스로 건너뛰는 작업(skip_if)은 건너뛴 기록이 남지 않아 누락과 가릴 수 없으므로 세지 않는다."""
    out = []
    for j in jl:
        s = status.get(j.get('name')) or {}
        if not j.get('enabled', True) or not j.get('cron') or j.get('skip_if') or j.get('skip_if_pre') or j.get('once'):
            continue
        lim = j.get('late_ok_min') or 90
        end = checked - dt.timedelta(minutes=lim)
        due = [t for e in j['cron'] for t in cron_times(e, end - dt.timedelta(days=2), end)]
        last = ts(s.get('last_end'))
        if j.get('daily') and last and last.date() == checked.date():
            continue
        if j.get('daily') and due and done_for(ts(s.get('last_ok')), due, lim):   # 그날 몫을 이미 했으면 뒤의 예비 차례는 늦음이 아니다(1/1 듀엣 점검)
            continue
        if due and last and last < max(due):   # 돈 기록이 아예 없으면 막 더해진 작업일 수 있다
            out.append({'name': j['name'], 'slot': max(due), 'last': last})
    return out


def done_for(ok, due, lim):
    """마지막 성공이 놓친 차례와 같은 날의 몫인가. 앞날 차례를 줍는 창 안에서 자정 넘어 성공한 것은 앞날 몫이다."""
    if not ok or ok.date() != max(due).date():
        return False
    prev = [t for t in due if t.date() < ok.date()]
    return not (prev and ok - max(prev) <= dt.timedelta(minutes=lim))


def cron_times(expr, start, end):
    if HUB not in sys.path:
        sys.path.insert(0, HUB)
    from core.tools.catalog import cron_times as f
    return f(expr, start, end)


def take(i, title, since, look):
    """다른 AI에게 그대로 붙여 넣는 인계 글. 이미 끝났는지부터 보게 해 같은 일을 두 번 하지 않는다."""
    return '\n'.join([f'이어받을 일: {title}', f'번호: {i}', f"언제부터: {since or '모름'}", f'볼 곳: {look}',
                      f'순서: 1) 맡은 이가 있는지 보고 python3 core/tools/claim.py take {i} --by "이름" 2) 결과가 이미 나왔는지 확인 3) 없을 때만 이어서 하기 4) 결과를 확인한 근거를 남기기',
                      '이미 보냈거나 올렸는지 알 수 없으면 다시 보내지 말고 석스님께 여쭙기'])


def dry(us, now):
    """한도가 바닥나 지금 답하지 못하는 AI. 쉬기로 정한 클로드 B와 서버 API는 뺀다."""
    out = []
    for u in us:
        k = next((k for k in ('h5', 'day', 'wk') if k in u and u[k]['left'] < 1), None)
        if k and u['who'] not in ('cb', 'api') and not u.get('old') and u.get('via') != 'chat':   # 네온은 안티그래비티가 차도 채팅으로 이어 가므로 막힌 것이 아니다
            end = ts(u[k].get('reset'))
            out.append({'kind': 'limit', 'title': f"{NAMES.get(u['who'], u['who'])} 한도를 다 써서 {f'{end:%m/%d %H:%M}까지 ' if end else ''}답하지 못함", 'since': u['at'],
                        'who': '', 'project': '한도', 'why': '급한 물음은 그 AI의 채팅창에 직접 쓰거나 다른 AI에게. 네온은 python3 core/agents/cli_now.py left'})
    return out


def alarm(b, asks, jl, rs, now):
    """먼저 볼 것: 석스님 답을 기다리는 것(ask, wait) → 답이 전달되지 않은 것(undelivered) → 정기 업무 누락(miss) → 막힌 것(stuck).
    서버 기록이 90분 넘게 오래되면 jobs_ok가 false. 그때 누락이 비어 있어도 '없음'이 아니라 '모름'이다."""
    rows, checked = [], ts(rs.get('checked_at'))
    for n in b.get('need') or []:
        rows.append({'kind': 'ask' if n.get('kind') == 'ask' else 'wait', 'id': n.get('id') or '', 't': n['title'][:120], 'since': n.get('since'), 'who': n.get('who') or ''})
    for a in asks:
        if a.get('state') == 'answered' and a.get('relayed') is False:
            t = '답은 받았는데 담당에게 전달되지 않음: ' + (a.get('q') or '')[:80]
            rows.append({'kind': 'undelivered', 'id': a['id'], 't': t, 'since': a.get('answered_at'), 'who': a.get('who') or '',
                         'take': take(a['id'], t, a.get('answered_at'), '작업실 승인실의 같은 번호. 석스님께 다시 묻지 않는다')})
    ok = bool(checked and (now - checked).total_seconds() < 90 * 60 and jl)
    for m in missed(jl, rs.get('jobs') or {}, checked) if ok else []:
        at, last = m['slot'].isoformat(timespec='seconds'), m['last'].isoformat(timespec='seconds')
        t = f"정기 업무 {m['name']} {m['slot']:%m/%d %H:%M} 차례에 안 돎"
        rows.append({'kind': 'miss', 'id': 'job-' + m['name'], 't': t, 'since': at, 'last': last, 'who': '',
                     'take': take('job-' + m['name'], t, at, f"core/runner/jobs.json의 {m['name']}, core/ops/runner_log.jsonl, 마지막으로 돈 때 {last}")})
    for x in b.get('stuck') or []:
        i = x.get('kind', '') + '-' + hashlib.sha1((x.get('project', '') + x['title']).encode()).hexdigest()[:8]
        rows.append({'kind': 'stuck', 'id': i, 't': x['title'][:120], 'since': x.get('since'), 'who': x.get('who') or '',
                     'take': take(i, x['title'][:120], x.get('since'), ', '.join(v for v in (x.get('project'), x.get('why')) if v) or '작업실 막힘 줄')})
    return {'rows': rows, 'jobs_at': rs.get('checked_at'), 'jobs_ok': ok, 'bad': b.get('bad') or []}


def short(t, n=30):
    """길면 낱말 사이에서 줄인다. '저장소에 올'처럼 낱말 가운데서 끊기지 않게"""
    return t if len(t) <= n else (t[:n].rsplit(' ', 1)[0] if ' ' in t[:n] else t[:n - 1]).rstrip(' ,.') + '…'


def upcoming(b, now):
    rows = []
    for x in b.get('next') or []:
        t = ts(x.get('at'))
        if t and t > now and not x.get('day'):   # 시각이 정해지지 않은 일을 밤 11시 59분으로 보이지 않는다
            rows.append({'at': x['at'], 't': short(re.split(r'[:：]', x['title'])[0].strip() if x.get('kind') == 'letter' else x['title'])})
    return rows[:3]


_cache = {'t': 0, 'v': {}}


def get(L, api, keep=10):
    if time.time() - _cache['t'] < keep and _cache['v']:
        return _cache['v']
    now, out = dt.datetime.now(KST), {}
    core = lambda *p: os.path.join(HUB, 'core', *p)  # noqa: E731
    b = mod('board').collect(L, api, now)
    jobs, rs = (load(core('runner', 'jobs.json')) or {}).get('jobs') or [], load(core('ops', 'runner_status.json')) or {}
    gate = load(GATE)
    folders = (os.environ.get('GATE_LEDGER') or os.path.join(os.path.dirname(GATE), 'ledger'), core('ops', 'ask', 'ledger'))
    for k, f in (('usage', lambda: usage([load(p) for p in glob.glob(core('ops', 'ai_usage*.json')) + glob.glob(os.path.join(L, 'workroom-beats', 'usage-*.json'))] + ledger_usage(), now)),
                 ('credits', lambda: credits(gate, now, (load(os.path.join(api._LEDGER, 'command', 'credit', '일감.json')) or {}).get('credits') or [], folders)),
                 ('map', lambda: mod('map_state').build(load(os.path.join(api._LEDGER, 'finance-map', 'map.json')), jobs, rs, now_files(os.path.join(L, 'workroom', 'now'), now), now, missed, cron_times, {x['name'] for x in (load(core('ops', 'fin_stop', '20261228.json')) or {}).get('server') or []}, load(core('data', 'apps', 'soje.json')))),
                 ('relay', lambda: relay([d for d in (load(p) for p in glob.glob(core('design', 'desk', 'box', '*.json'))) if isinstance(d, dict)], now)),
                 ('todo', lambda: todo(load(todo_file(L, api)), now, L, gate)),
                 ('next', lambda: upcoming(b, now)),
                 ('alarm', lambda: alarm({**b, 'stuck': dry(out.get('usage') or [], now) + (b.get('stuck') or [])}, api.asks_list(L), jobs, rs, now)),
                 ('bad', lambda: bad_rows(out.get('alarm') or {}, jobs, rs, lambda j: api.live.plain(api._label(j)) if api.live else api._label(j), now))):
        try:
            out[k] = f()
        except Exception as e:  # noqa: BLE001
            print('작업실 칸', k, type(e).__name__, e, file=sys.stderr, flush=True)
    if out.get('credits'):   # 크레딧 칸이 오면 우리가 정한 예산만 보이던 옛 '서버 API' 칸을 대신한다
        out['usage'] = [u for u in out.get('usage') or [] if u['who'] != 'api']
    _cache.update(t=time.time(), v=out)
    return out


def selftest():
    now = dt.datetime(2026, 12, 29, 2, 0, tzinfo=KST)
    U = [{'ais': [{'id': 'neon', 'how': '공식', 'at': '2026-12-29T01:26:00+09:00', 'windows': [
            {'name': '주간', 'left_pct': 68.9, 'reset': '2027-01-03T08:29:11+09:00'}, {'name': '5시간', 'left_pct': 0.0, 'reset': '2026-12-29T01:09:25+09:00'}]}]},
         {'ais': [{'id': 'neon', 'how': '공식', 'at': '2026-12-28T21:35:00+09:00', 'windows': [{'name': '주간', 'left_pct': 79, 'reset': None}]},
                  {'id': 'grok', 'how': '공식', 'miss': {'why': 'x'}},
                  {'id': 'api', 'name': '서버 API', 'how': '계산값', 'usable': False, 'at': '2026-12-29T01:59:00+09:00',
                   'windows': [{'name': '이달 예산', 'left_pct': 41.2, 'reset': '2027-01-01T00:00:00+09:00'}]}]}]
    u = usage(U, now)
    assert [x['who'] for x in u] == ['gem', 'api'], u                       # 잰 적 없는 그록은 지어내지 않음
    assert u[0]['wk']['left'] == 68.9 and 'h5' not in u[0] and 'old' not in u[0], u   # 새 값, 이미 풀린 5시간 0%는 뺌
    assert u[1]['mo']['left'] == 41.2 and u[1]['usable'] is False and u[1]['note'], u
    assert usage(U[:1], now + dt.timedelta(hours=3))[0]['old']

    T = {'items': [{'t': '가', 'at': '2026-12-29T01:00:00+09:00', 'url': 'http://x'}, {'t': '나', 'at': '2026-12-25T01:00:00+09:00'}, {'at': 'x'}]}
    assert [(x['t'], x.get('url')) for x in todo(T, now)] == [('가', None)] and todo(None, now) == []
    D = {'items': [{'id': 'd', 't': '그날 일', 'at': '2026-12-20T01:00:00+09:00', 'show': '2026-12-29T09:00:00+09:00'}]}   # 그날이 되어야 보이고, 오래전에 걸어 두었어도 그때부터 사흘
    V = lambda s: [x['at'] for x in todo(D, ts(s))]  # noqa: E731
    assert V('2026-12-29T08:59:59+09:00') == [] and V('2026-12-29T09:00:00+09:00') == V('2027-01-01T08:00:00+09:00') == ['2026-12-29T09:00:00+09:00'] and V('2027-01-01T10:00:00+09:00') == []
    with __import__('tempfile').TemporaryDirectory() as L:   # 누르면 빠지고, 키가 답하거나 물어보시면 저절로 빠지고, 다시 적으면 다시 보인다
        os.makedirs(os.path.join(L, 'workroom-beats')); os.makedirs(os.path.join(L, 'wealth', 'ask'))
        at, W = '2026-12-29T01:00:00+09:00', lambda **k: {'items': [{'id': 'a', 't': '가', 'at': k.pop('at', at), **k}]}  # noqa: E731
        n = lambda d, g=None: len(todo(d, now, L, g))  # noqa: E731
        assert n(W(check='key:openai')) == 1 == n(W(check='key:openai'), {'items': [{'id': 'openai', 'usable': False}]}) and n(W(check='key:openai'), {'items': [{'id': 'openai', 'usable': True}]}) == 0
        json.dump({'mode': 'one', 'status': '답함', 'at': '2026-12-29T01:30:00+09:00'}, open(os.path.join(L, 'wealth', 'ask', '20261229-013000-aa.json'), 'w'))
        assert n(W(check='wealth')) == 0 and n(W(check='wealth:one,council')) == 1 == n(W(check='wealth', at='2026-12-29T01:40:00+09:00'))
        assert todo_done(L, {'id': 'a'})['ok'] and n(W()) == 0 and n(W(at='2099-01-01T00:00:00+09:00')) == 0 and not todo_done(L, {})['ok']
        todo_done(L, {'id': 'b'})
        stamp = todo_done(L, {'id': 'a'})['stamp']
        assert not todo_done(L, {'id': 'a', 'undo': True, 'stamp': 'old'})['ok'] and n(W()) == 0
        assert todo_done(L, {'id': 'a', 'undo': True, 'stamp': stamp})['ok'] and n(W()) == 1
        assert set(load(os.path.join(L, 'workroom-beats', TODO_DONE))) == {'b'}
        assert todo_done(L, {'id': 'a', 'undo': True})['ok'] and n(W(check='wealth')) == 0

    # 크레딧과 통로 기록은 모두 지어낸 표본 값
    gate = {'at': '2026-12-29T01:58:00+09:00', 'items': [{'id': 'o', 'name': '오픈AI', 'cur': 'USD', 'left': 5, 'given': 10, 'usable': True}, {'id': 'c', 'name': '클로드 A', 'cur': 'USD', 'left': None, 'usable': False, 'note': '한도'}]}
    c = credits(gate, now)
    assert not c['old'] and c['items'][2]['left'] == 5 and c['items'][0]['left'] is None and credits(None, now) is None and credits({'at': 'x'}, now) is None
    plan = [{'id': 'c', 'engine': 'claude', 'key': 'A', 'left': 14, 'seen': '2026-12-28', 'end': '2027-01-07'},
            {'id': 'b', 'engine': 'claude', 'key': 'B', 'left': 0, 'seen': '2026-11-29', 'end': '2026-12-29', 'renew': 12},
            {'id': 'o', 'engine': 'openai', 'key': '표본', 'left': 17, 'end': '2027-02-01'},
            {'id': 'g', 'engine': 'google', 'left': None, 'how': '표본'}]
    with __import__('tempfile').TemporaryDirectory() as L:
        folders = (L, os.path.join(L, 'batch'))
        os.mkdir(folders[1])
        assert all(x['today'] is None for x in credits(gate, now, plan, folders)['items'])
        def write_rows(folder, rows):
            with open(os.path.join(folder, '2026-12.jsonl'), 'w', encoding='utf-8') as f:
                for r in rows:
                    print(json.dumps({'at': '2026-12-29T00:05:00+09:00', **r}), file=f)
        write_rows(L, [{'engine': 'claude', 'key': 'A', 'usd': 2, 'at': '2026-12-28T14:59:59+00:00'},
                       {'engine': 'claude', 'key': 'B', 'usd': 3, 'at': '2026-12-28T15:00:00+00:00'},
                       {'engine': 'openai', 'key': '표본', 'usd': .25}, {'engine': 'openai', 'key': '다른 표본', 'usd': 1}])
        write_rows(folders[1], [{'key': 'A', 'usd': .5}, {'key': '-', 'usd': 0}])
        a, b, o, g = credits(gate, now, plan, folders)['items']
        assert [x['name'] for x in (a, b, o, g)] == list(PURSES.values())
        assert (a['left'], a['today'], a['expires'], a['usable']) == (11.5, .5, '2027-01-06', False)
        assert a['seen'].startswith('2026-12-28') and b['renewed'] and (b['left'], b['today'], b['expires']) == (9, 3, '2027-01-28')
        assert (o['left'], o['today'], o['expires']) == (5, .25, '2027-01-31') and (g['left'], g['today']) == (None, 0)
        assert all('key' not in x and 'how' not in x for x in (a, b, o, g))
        write_rows(L, [{'engine': 'google', 'usd': False}])
        assert credits(None, now, plan, folders)['items'][3]['today'] is None
        write_rows(L, [{'engine': 'claude', 'usd': 1}])
        a, b, o, g = credits(None, now, plan, folders)['items']
        assert a['today'] is b['today'] is None and o['today'] == g['today'] == 0
        more = {'id': 'openai-top', 'cur': 'USD', 'left': 3, 'expires': '2027-02-07'}
        both = {**gate, 'items': gate['items'] + [more]}
        o = credits(both, now, plan)['items'][2]
        assert (o['left'], o['first'], o['expires'], o['given']) == (5, False, '2027-01-31', 10)
        o = credits(both, now, plan[:2])['items'][2]   # 일감에 회사가 없으면 통로의 둘 다
        assert (o['left'], o['first'], o['expires']) == (8, True, '2027-02-06')
        assert credits(both, now, plan + [{'id': more['id'], 'engine': 'openai'}])['items'][2]['left'] == 8
        other = {**gate, 'items': [{'id': '다른 번호', 'name': '클로드 A', 'usable': False}, {'id': 'claude-b', 'left': 7}]}
        a, b = credits(other, now, plan[:1])['items'][:2]
        assert a['usable'] is False and not a['first'] and b['left'] is None
        alias = {**plan[2], 'id': '다른 번호', 'name': '오픈AI'}
        assert credits(both, now, [alias])['items'][2]['left'] == 5
        assert credits({**gate, 'items': [more]}, now, [alias])['items'][2]['left'] == 17
        sub = {**gate['items'][0], 'id': 'openai-sub'}
        d = {**gate, 'items': [more, sub]}
        assert credits(d, now, [{**plan[2], 'id': 'OpenAI_Sub'}])['items'][2]['left'] == 5
        assert credits({**gate, 'items': [sub, gate['items'][0]]}, now, [alias])['items'][2]['left'] == 17   # 이름만으로 둘 중 하나를 고르지 않는다

        # 한국 자정 직전까지 잔액은 그대로, 자정부터 만료. 낮에 끝나면 그날까지다.
        midnight = ts('2027-01-01')
        for end in ('2027-01-01', '2027-01-01T00:00:00+09:00', '2026-12-31T15:00:00+00:00'):
            d = {**gate, 'items': [{**gate['items'][0], 'expires': end}]}
            o = credits(d, midnight - dt.timedelta(seconds=1))['items'][2]
            assert (o['left'], o['expires']) == (5, '2026-12-31')
            assert credits(d, midnight)['items'][2]['left'] is None
        assert credits(gate, now, [{**plan[2], 'end': '2027-01-01T12:00:00+09:00'}])['items'][2]['expires'] == '2027-01-01'

    assert short('구구탑 2층부터 5층까지 만든 3D 원본을 저장소에 올리기') == '구구탑 2층부터 5층까지 만든 3D 원본을 저장소에…' and short('짧은 글') == '짧은 글'
    zero = [{'who': 'gem', 'at': 'x', 'h5': {'left': 0.0, 'reset': '2026-12-29T03:00:00+09:00'}, 'wk': {'left': 69, 'reset': None}}, {'who': 'astra', 'at': 'x', 'wk': {'left': 93, 'reset': None}},
            {'who': 'cb', 'at': 'x', 'wk': {'left': 0, 'reset': None}}, {'who': 'muse', 'at': 'x', 'old': True, 'wk': {'left': 0, 'reset': None}}]
    assert [x['title'] for x in dry(zero, now)] == ['네온이 한도를 다 써서 12/29 03:00까지 답하지 못함'], dry(zero, now)

    d = {'id': 'a', 'app': '새 신문', 'maker': '오퍼스', 'opened': '2026-12-29T00:00:00+09:00', 'round': 1, 'seats': []}
    assert relay_one(d) is None                                              # 아직 아무에게도 안 맡김
    d['seats'] = [{'seat': '아스트라', 'round': 1, 'asked': '2026-12-29T00:30:00+09:00', 'by': ''}]
    s = relay_one(d)['steps']
    assert [(x['who'], x['do'], 'to' in x) for x in s] == [('ca', '만들기', True), ('astra', '살피기', False)], s
    d['seats'][0].update(at='2026-12-29T00:50:00+09:00', result='반려')
    assert relay_one(d)['steps'][-1] == {'who': 'ca', 'do': '고치기', 'from': '2026-12-29T00:50:00+09:00'}
    d['seats'][0]['result'] = '통과'
    assert relay_one(d)['steps'][-1]['as'] == '디자인팀' and 'to' not in relay_one(d)['steps'][-1]
    d['team'] = [{'round': 1, 'result': '통과', 'at': '2026-12-29T01:00:00+09:00'}]
    assert all(x.get('to') for x in relay_one(d)['steps'])
    assert relay([d, {**d, 'id': 'b', 'app': '오목'}], now)[0]['title'] == '새 신문 외 1개'
    assert len(relay([d, {}, {'id': 'b'}], now)) == 1 and not relay([d], now + dt.timedelta(hours=20))

    J = [{'name': 'a', 'cron': ['0 */3 * * *'], 'late_ok_min': 60}, {'name': 'b', 'cron': ['0 1 * * *'], 'late_ok_min': 30, 'enabled': False},
         {'name': 'c', 'cron': ['0 1 * * *'], 'late_ok_min': 30, 'skip_if': 'x'}, {'name': 'd', 'cron': ['0 1 * * *']}, {'name': 'e', 'cron': ['0 1 * * *'], 'late_ok_min': 30}]
    S = {k: {'last_end': '2026-12-28T20:00:00+09:00'} for k in 'abcde'}
    rs = {'checked_at': '2026-12-29T01:50:00+09:00', 'jobs': S}
    assert [(m['name'], m['slot'].hour) for m in missed(J, S, ts(rs['checked_at']))] == [('a', 0), ('e', 1)]   # d는 아직 봐주는 시간 안
    B = {'need': [{'kind': 'ask', 'id': 'q1', 'title': '묻기', 'since': 'x', 'who': ''}], 'stuck': [{'kind': 'line', 'title': '막힘', 'project': '가', 'who': ''}]}
    A = [{'id': 'q2', 'q': '답함', 'state': 'answered', 'relayed': False}, {'id': 'q3', 'state': 'answered', 'relayed': True}]
    o = alarm(B, A, J, rs, now)
    assert [r['kind'] for r in o['rows']] == ['ask', 'undelivered', 'miss', 'miss', 'stuck'] and o['jobs_ok'], o
    assert 'take' not in o['rows'][0] and all('claim.py take ' + r['id'] in r['take'] for r in o['rows'][1:])
    old = alarm(B, A, J, {**rs, 'checked_at': '2026-12-28T23:00:00+09:00'}, now)
    assert not [r for r in bad_rows(o, [], {}, str, now) if r['why'] == '정해진 때에 안 돎']   # 서른 시간 안에 한 번 됐으면 막힌 것이 아니다
    o = {**o, 'rows': [{**r, 'last': '2026-12-27T01:00:00+09:00'} if r['kind'] == 'miss' else r for r in o['rows']]}
    b2 = bad_rows(o, [{'name': 'z', 'cron': ['x']}], {'jobs': {'z': {'fail_streak': 3, 'last_end': now.isoformat()}}}, lambda j: '작업 ' + j, now)
    assert [(r['t'], r['why']) for r in b2] == [('고르신 답이 맡은 쪽에 전달되지 않음', '전달 안 됨'), ('작업 a', '정해진 때에 안 돎'), ('작업 e', '정해진 때에 안 돎'), ('작업 z', '이어서 3번 실패')], b2
    assert bad_rows(old, [], {}, str, now)[0]['id'] == 'jobs'
    assert not old['jobs_ok'] and 'miss' not in [r['kind'] for r in old['rows']]   # 기록이 끊기면 누락 없음이 아니라 모름
    print('통과')


if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']:
        selftest()
    else:
        sys.path.insert(0, HERE)
        import order_api
        print(json.dumps(get(sys.argv[1] if len(sys.argv) > 1 else '/nonexistent', order_api), ensure_ascii=False, indent=1))
