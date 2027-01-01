#!/usr/bin/env python3
"""상황실에 '지금 실제로 도는 것'을 얹는다 (order_api.py가 부름, 모델 부르지 않음, 표준 라이브러리만).

원자료 셋. 어느 것도 AI가 적어 줘야 하는 신호가 아니다.
  1. 이 서버에서 도는 codex, agy, claude  watch.py가 프로세스를 바로 읽음(물을 때마다)
  2. 집 컴퓨터, 노트북, 클라우드 스레드    그 컴퓨터의 watch.py가 1분마다, 달라지면 바로 보낸 것(scan-<기기>.json)
  3. 줄 서는 작업                        실행기가 1분마다 적는 workroom/queue.json
한 AI의 상태는 넷으로 갈린다.
  하는 중    도는 프로세스가 있음
  줄 서는 중  도는 것은 없고 서버 자리를 기다리는 작업이 있음(무엇이 막는지, 언제부터)
  끊김       일하던 컴퓨터의 소식이 끊김(마지막 시각)
  쉬는 중    세 원자료를 모두 확인했는데 아무것도 없음. 못 본 컴퓨터가 있으면 그것도 적는다
쉬던 컴퓨터가 조용해지면 고장이 아니라 꺼진 것으로 본다.
"""
import glob, importlib.util as ilu, json, os, re, threading, time
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
_sp = ilu.spec_from_file_location('workroom_watch', os.path.join(HERE, 'watch.py'))
watch = ilu.module_from_spec(_sp)
_sp.loader.exec_module(watch)
_su = ilu.spec_from_file_location('workroom_ai_usage', os.path.join(HUB, 'core', 'runner', 'ai_usage.py'))
meter = ilu.module_from_spec(_su)
_su.loader.exec_module(meter)

FRESH_S = 180          # 1분마다 오는 소식이 세 번 빠지면 끊긴 것
CHAT_S = 2 * 3600      # 채팅에 맡긴 일의 시한(track.py CHAT_LIMIT과 같음)
LOST_S = 2 * 3600      # 끊김을 보여 주는 시간. 그 뒤에는 쉬는 중에 마지막 시각만 적는다
HOLD_S = 240           # 한 작업이 AI를 여러 번 부를 때 사이 틈(그 작업이 도는 동안만)
PCS = ('집 컴퓨터', '노트북', '학교 컴퓨터')   # 12/29 21:39 석스님 "내가 접속하는 곳이 학교, 집컴퓨터, 노트북 이렇게 3개야". 아이패드와 휴대폰은 명령만 하는 곳이라 띄울 것이 없다
AIS = ('astra', 'gem')           # 프로세스가 곧 사실인 AI
DEV = re.compile(r'^(home|cloud)-[a-z0-9-]{1,48}$')
BAD = re.compile(r'(sk-[A-Za-z0-9_-]{8,}|github_pat_\w+|ghp_\w+|AKIA[0-9A-Z]{12,}|[\w.+-]+@[\w-]+\.\w+|https?://)', re.I)
_seen = {}             # (AI, 작업) -> 마지막으로 도는 것을 본 때
_cache = {'t': 0, 'run': []}
_lock = threading.Lock()
ACCT = {'01AmPJ': 'cb'}   # 스레드 번호 앞자리로 가르는 계정(order_api.py SESSION_ACCT와 같음). 나머지는 클로드 A


def acct(sid):
    return next((w for p, w in ACCT.items() if str(sid).startswith(p)), 'ca')


def clouds(L):
    """두 주 안에 소식이 온 스레드마다 한 장"""
    return [dict(d, who=acct(d.get('sid'))) for d in (load(f, {}) for f in glob.glob(os.path.join(bdir(L), 'scan-cloud-*.json'))) if d and d.get('sid')]


def load(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def ts(x):
    try:
        t = datetime.fromisoformat(str(x))
        return t if t.tzinfo else t.replace(tzinfo=KST)
    except ValueError:
        return None


def pc(kind):
    return next((x for x in PCS if x[0] == str(kind or '')[:1]), kind or '컴퓨터')


def neun(w):
    return w + ('은' if '가' <= w[-1] <= '힣' and (ord(w[-1]) - 0xac00) % 28 else '는')


def hm(t, now=None):
    now = now or datetime.now(KST)
    return t.astimezone(KST).strftime('%H:%M' if t.astimezone(KST).date() == now.date() else '%m/%d %H:%M')


def bdir(L):
    d = os.path.join(L, 'workroom-beats')
    os.makedirs(d, exist_ok=True)
    return d


def write(p, obj):
    tmp = f'{p}.{os.getpid()}.{threading.get_ident()}.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(tmp, p)


def note(L, now, dev, old, new):
    """달라진 것(시작, 끝)을 하루 기록에 남긴다. AI가 적지 않아도 남는 일지이고, '방금 끝냄'과 검사가 읽는다."""
    a, b = {r['key']: r for r in old}, {r['key']: r for r in new}
    rows = [('start', b[k]) for k in b if k not in a] + [('end', a[k]) for k in a if k not in b]
    if rows:
        with open(os.path.join(bdir(L), f'run-{now:%Y%m%d}.jsonl'), 'a', encoding='utf-8') as f:
            for ev, r in rows:
                f.write(json.dumps({'at': now.isoformat(timespec='seconds'), 'ev': ev, 'dev': dev, **{k: r.get(k) for k in ('who', 'task', 'since', 'key', 'job')}}, ensure_ascii=False) + '\n')
        for f in sorted(glob.glob(os.path.join(bdir(L), 'run-*.jsonl')))[:-7]:
            os.remove(f)


def use_row(r, ids=('astra', 'neon', 'claude-a')):
    """남은 사용량 한 줄(core/runner/ai_usage.py 모양). 아는 칸만 옮긴다."""
    w = [{'name': x['name'], 'left_pct': float(x['left_pct']), 'reset': x['reset'] if ts(x.get('reset')) else None} for x in r.get('windows') or []
         if x.get('name') in ('5시간', '하루', '주간') and isinstance(x.get('left_pct'), (int, float)) and 0 <= x['left_pct'] <= 100]
    t = ts(r.get('at'))
    if r.get('id') not in ids or not w or not t or t > datetime.now(KST) + timedelta(minutes=5):
        return None
    return {'id': r['id'], 'how': '공식', 'at': t.isoformat(timespec='seconds'), 'windows': w, **({'miss': {'at': None, 'why': ''}} if r.get('miss') else {})}


# 컴퓨터가 아니라 AI 하나의 사용량만 보내는 곳: 제미나이 채팅은 석스님 크롬의 확장(core/workroom/ext), 뮤즈는 스스로 한 시간마다, 피클은 앱 화면을 읽는 쪽
SEEN = {'web-gemini': 'neon-chat', 'self-muse': 'muse', 'self-pickle': 'pickle'}


def save_scan(L, body):
    """기기가 보낸 한 장을 받는다. 모양이 틀리면 ValueError."""
    dev = str(body.get('device') or '')
    if dev in SEEN:
        r = use_row(body.get('seen') or {}, (SEEN[dev],))
        if not r:
            raise ValueError('사용량 모양이 틀림')
        write(os.path.join(bdir(L), f'usage-{dev}.json'), {'at': datetime.now(KST).isoformat(timespec='seconds'), 'ais': [r]})
        return {'ok': True}
    if not DEV.match(dev) or not isinstance(body.get('run'), list):
        raise ValueError('기기 이름이나 모양이 틀림')
    now, run = datetime.now(KST), []
    for r in body['run'][:40]:
        who = str(r.get('who') or '')
        if who not in ('astra', 'gem', 'ca', 'cb'):
            continue
        task = re.sub(r'[\x00-\x1f\ufffd<>]+', ' ', str(r.get('task') or '')).strip()[:80]
        t = ts(r.get('since')) or now
        run.append({'who': who, 'task': '' if BAD.search(task) else task, 'since': min(t, now).isoformat(timespec='seconds'),
                    'model': re.sub(r'[^\w.-]', '', str(r.get('model') or ''))[:40], 'key': re.sub(r'[^\w-]', '', str(r.get('key') or ''))[:40]})
    p = os.path.join(bdir(L), f'scan-{dev}.json')
    with _lock:
        old = load(p, {}) or {}
        d = {'device': dev, 'kind': re.sub(r'[^\w ]', '', str(body.get('kind') or ''))[:20], 'sid': re.sub(r'\W', '', str(body.get('sid') or ''))[:40],
             'at': now.isoformat(timespec='seconds'), 'run': run}
        if dev.startswith('cloud-'):   # 스레드의 이름과 마지막으로 일한 때. 컨테이너가 잠들거나 새로 떠도 앞의 것을 지킨다
            th = body.get('thread') if isinstance(body.get('thread'), dict) else {}
            t = re.sub(r'[\x00-\x1f\ufffd<>]+', ' ', str(th.get('t') or '')).strip()[:60]
            d['t'] = t if t and not BAD.search(t) else old.get('t') or ''
            if isinstance(th.get('prs'), int):
                d['prs'] = min(max(th['prs'], 0), 99)   # 아직 합치지 않은 것의 수. 모르면 앞의 값
            elif 'prs' in old:
                d['prs'] = old['prs']
            did = re.sub(r'[\x00-\x1f\ufffd<>]+', ' ', str(th.get('did') or '')).strip()[:60]
            d['did'] = did if did and not BAD.search(did) else old.get('did') or ''   # 이름을 모를 때만 쓰는, 마지막에 올린 것의 제목
            s, sa = th.get('st') if th.get('st') in ('on', 'ask', 'off') else None, ts(th.get('at'))
            d['st'], d['st_at'] = (s, min(sa, now).isoformat(timespec='seconds')) if s and sa else (old.get('st') or '', old.get('st_at'))
            d['ran'] = d['at'] if run else old.get('ran')
            for r in run:
                r.update(who=acct(d['sid']), task=d['t'] or r['task'])
        note(L, now, dev, old.get('run') or [], run)
        write(p, d)
    if dev.startswith('home-') and isinstance(body.get('usage'), list):
        u = [x for x in map(use_row, body['usage'][:6]) if x]
        if u:
            u, lane = meter.by_lane(u)
            write(os.path.join(bdir(L), f'usage-{dev}.json'), {'at': now.isoformat(timespec='seconds'), 'ais': u, 'acct': lane})
    if dev.startswith('cloud-'):
        for f in glob.glob(os.path.join(bdir(L), 'scan-cloud-*.json')):
            if time.time() - os.path.getmtime(f) > 14 * 86400:   # 멈춘 일은 끝났다고 알리거나 내리실 때까지 보인다
                os.remove(f)
    return {'ok': True, 'n': len(run), 'at': now.isoformat(timespec='seconds')}


def jobs_run(L):
    """실행기가 지금 돌리는 작업 {이름: 시작}."""
    out = {}
    for f in glob.glob(os.path.join(L, 'workroom', 'now', '*.json')):
        b = load(f, {}) or {}
        t = ts(b.get('start'))
        if b.get('phase') == 'run' and t and datetime.now(KST) - t < timedelta(hours=4):
            out[b.get('job')] = t
    return out


def beats(L, now):
    """서버 작업의 시작과 끝 소식: 지금 도는 것과 10분 안에 끝난 것. 실행기가 그때마다 바로 적는다. 금융 노선도가 이것으로 움직인다."""
    out = []
    for f in glob.glob(os.path.join(L, 'workroom', 'now', '*.json')):
        b = load(f, {}) or {}
        t = ts(b.get('end') if b.get('phase') != 'run' else b.get('start'))
        if b.get('job') and b.get('phase') not in (None, 'say', 'skip') and t and (now - t).total_seconds() < (4 * 3600 if b['phase'] == 'run' else 600):
            out.append({**{k: b.get(k) for k in ('job', 'start', 'end')}, 'phase': b['phase'] if b['phase'] in ('run', 'ok') else 'fail'})
    return sorted(out, key=lambda b: str(b['end'] or b['start']), reverse=True)[:40]


_cmds = {'t': 0, 'v': {}}


def cmds():
    if time.time() - _cmds['t'] > 300:
        js = (load(os.path.join(HUB, 'core', 'runner', 'jobs.json'), {}) or {}).get('jobs') or []
        _cmds.update(t=time.time(), v={j.get('name'): json.dumps(j.get('cmd') or '', ensure_ascii=False) for j in js})
    return _cmds['v']


def server_run(L, ps=None):
    """이 서버에서 도는 AI와 그것을 부른 작업 이름. 4초 안에 다시 물으면 앞의 답."""
    if ps is None and time.time() - _cache['t'] < 4:
        return _cache['run']
    run, jr = watch.scan(ps=ps, hub=HUB, talks=[]), jobs_run(L)
    for r in run:
        ch = r.pop('chain', '')
        s = set(re.findall(r'[\w.-]+\.(?:py|js|sh)\b', ch))
        hit = [j for j in jr if j and (f'/{j}-' in ch or f'"{j}"' in ch or any(x in cmds().get(j, '') for x in s))]
        r['job'] = max(hit, key=lambda j: jr[j]) if hit else ''
    if ps is None:
        with _lock:
            p = os.path.join(bdir(L), 'scan-server.json')
            old = load(p, {}) or {}
            note(L, datetime.now(KST), 'server', old.get('run') or [], run)
            write(p, {'device': 'server', 'kind': '서버', 'at': datetime.now(KST).isoformat(timespec='seconds'), 'run': run})
        _cache.update(t=time.time(), run=run)
    return run


def asking(L):
    """서버의 아스트라가 지금 답하는 물음의 이름(core/daily/ask.py가 시작할 때 적고 끝나면 지움)."""
    d = load(os.path.join(bdir(L), 'asking.json'), {}) or {}
    t = ts(d.get('at'))
    return f"물음에 답하기: {str(d.get('t'))[:50]}" if d.get('t') and t and datetime.now(KST) - t < timedelta(minutes=80) else ''


def title(r, label, L=''):
    if L and r.get('job') == 'daily-ask' and asking(L):
        return asking(L)
    return label(r['job']) if r.get('job') else r.get('task') or '이름을 남기지 않은 일'


CODE = [r'\([^()가-힣]*[A-Za-z_][^()가-힣]*\)', r'\b\d{8}(?:[-_]\w+)*(?:-\w+)*', r'\b(?!seoks\.app\b)[a-z][a-z0-9]*(?:[-_.][a-z0-9]+)+\b', r'\[[^\[\]가-힣]*\]']   # 영문 괄호, 날짜로 시작하는 번호, 이어 붙인 영문 이름


def plain(t):
    """화면에 나가는 일 이름에서 코드 이름을 뺀다(12/30 석스님 "뭐 하는지만 딱 얘기해줘"). 한글이 한 글자도 안 남으면 지어내지 않고 '맡은 일'로 적는다."""
    head = re.match(r'(?:방금 |작업 중\([^)]*\) — )?(?:(?:끝냄|막힘|받음|시작|진행|끝\(무소식\))\s*[—:]\s*)?', t).group(0)
    b = t[len(head):]
    for c in CODE:
        b = re.sub(c, ' ', b, flags=re.A if c.startswith(r'\b') else 0)
    b = re.sub(r'\s+([,.)])', r'\1', re.sub(r'\s{2,}', ' ', b))
    b = re.sub(r'(?:\s*—\s*){2,}', ' — ', b).strip(' —:|,')
    return head + (b if re.search('[가-힣]', b) else '맡은 일')


def plain_all(st):
    """사람, 소식, 일감 카드, 넘기는 흐름까지 화면에 나가는 일 이름을 한곳에서 거른다(order_api.py가 상태를 다 모은 끝에 부른다)."""
    for m in (st.get('members') or {}).values():
        for x in [m] + (m.get('also') or []):
            if x.get('task'):
                x['task'] = plain(str(x['task']))
    for k, xs in [('text', st.get('events') or [])] + [('t', p.get('steps') or []) for p in st.get('projects') or []]:
        for x in xs:
            if x.get(k):
                x[k] = plain(str(x[k]))


def chat_run(now, hub=None):
    """제미나이 채팅에 맡겨 아직 답을 받지 않은 일(두 시간까지). 안티그래비티(agy)와 한도가 따로라, 그쪽이 차면 여기로 이어 간다(12/29 석스님)."""
    d = load(os.path.join(hub or HUB, 'core', 'agents', 'gemchat', 'state.json'), {}) or {}
    out = []
    for k, v in (d.get('pushed') or {}).items():
        t = ts(v.get('at'))
        if t and k not in (d.get('got') or {}) and 0 <= (now - t).total_seconds() < CHAT_S:
            out.append({'who': 'gem', 'task': str(v.get('title') or k)[:80], 'since': t.isoformat(timespec='seconds'), 'model': '', 'key': 'chat-' + re.sub(r'[^\w-]', '', k)[-34:],
                        'dev': 'chat', 'where': '제미나이 채팅', 'via': 'chat'})
    return out


def collect(L, label=lambda j: j, now=None, ps=None):
    """세 원자료를 한 장으로: {'run': [...], 'lost': [...], 'wait': [...], 'links': [...]}"""
    now = now or datetime.now(KST)
    run, lost, links = [], [], []
    here = [dict(r, dev='server', where='서버', task=title(r, label, L)) for r in server_run(L, ps)]
    jr = jobs_run(L)
    for r in here:
        if r['job']:   # 한 작업이 아스트라와 네온을 번갈아 불러도 시작 시각은 그 AI가 실제로 부름을 받은 때
            o = _seen.get((r['who'], r['job']))
            r['since'] = o[1]['since'] if o and time.time() - o[0] <= HOLD_S else r['since']
            _seen[(r['who'], r['job'])] = (time.time(), r)
    for (who, j), (t, r) in list(_seen.items()):   # 한 작업이 AI를 이어 부르는 사이 틈
        if j not in jr or time.time() - t > HOLD_S:
            _seen.pop((who, j))
        elif not any(x['who'] == who and x['job'] == j for x in here):
            here.append(r)
    for r in here:
        if r['job'] in jr:
            r['key'] = 'job-' + r['job']
    one = {}
    for r in here:   # 한 작업이 같은 AI를 여럿 불러도 한 줄
        one.setdefault((r['who'], r['key']), r)
    run += one.values()
    run += chat_run(now)
    links.append({'dev': 'server', 'name': '서버', 'at': now.isoformat(timespec='seconds'), 'state': 'on'})
    for f in glob.glob(os.path.join(bdir(L), 'scan-*.json')):
        d = load(f, {}) or {}
        t, dev = ts(d.get('at')), str(d.get('device') or '')
        if not t or dev == 'server':
            continue
        cloud, age = dev.startswith('cloud-'), (now - t).total_seconds()
        where = '스레드' if cloud else pc(d.get('kind'))
        ac = {} if cloud else (load(os.path.join(bdir(L), f'usage-{dev}.json'), {}) or {}).get('acct') or {}
        if ac.get('claude') == 'b':   # 그 컴퓨터의 클로드가 지금 계정 B로 로그인돼 있다
            d['run'] = [dict(r, who='cb') if r.get('who') == 'ca' else r for r in d.get('run') or []]
        rs = [dict(r, dev=dev, where=where, task=r.get('task') or '이름을 남기지 않은 일', at=d['at'], **({'sid': d.get('sid') or ''} if cloud else {})) for r in d.get('run') or []]
        if age <= FRESH_S:
            run += rs
        elif not cloud and age < LOST_S:   # 스레드는 일이 끝나면 컨테이너가 잠들므로 끊김이 아니다
            lost += [dict(r, at=d['at']) for r in rs]
        if not cloud:
            links.append({'dev': dev, 'name': where, 'at': d['at'], 'state': 'on' if age <= FRESH_S else 'lost' if rs and age < LOST_S else 'off',
                          'acct': {w: (ac.get(k) or '').upper() or None for w, k in (('ca', 'claude'), ('astra', 'astra'), ('gem', 'neon'))}})   # 일하다 끊긴 지 두 시간이 지나면 꺼진 것으로 본다
    links += [{'dev': '', 'name': x, 'at': None, 'state': 'none'} for x in PCS if all(y['name'] != x for y in links)]   # 아직 소식을 받은 적 없는 컴퓨터도 자리를 비워 보인다
    links.sort(key=lambda x: PCS.index(x['name']) + 1 if x['name'] in PCS else 0 if x['dev'] == 'server' else 9)
    q = load(os.path.join(L, 'workroom', 'queue.json'), {}) or {}
    qt = ts(q.get('at'))
    ok = bool(qt and (now - qt).total_seconds() < 600)
    links.append({'dev': 'queue', 'name': '서버 줄', 'at': q.get('at'), 'state': 'on' if ok else 'lost'})
    busy = {r['job'] for r in run if r.get('job')}
    wait = [w for w in (q.get('wait') or []) if w.get('job') not in busy and w.get('job') not in jr] if ok else []
    big = max(((t, j) for j, t in jr.items() if j in set(q.get('big') or [])), default=None)
    for x in links:   # 컴퓨터마다 지금 도는 일의 수. 화면이 일 이름을 세지 않게(also는 여섯까지만 실림)
        x['n'] = {w: k for w in ('astra', 'gem', 'ca', 'cb') if (k := sum(r['who'] == w and r['dev'] == x['dev'] for r in run))}
    return {'run': sorted(run, key=lambda r: r['since']), 'lost': lost, 'wait': wait, 'links': links,
            'hold': {'job': big[1], 'since': big[0].isoformat(timespec='seconds')} if big else None}


def recent_end(L, now):
    """AI마다 30분 안에 끝낸 마지막 일."""
    out = {}
    try:
        rows = open(os.path.join(bdir(L), f'run-{now:%Y%m%d}.jsonl'), encoding='utf-8').readlines()[-200:]
    except OSError:
        return out
    for ln in rows:
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        t = ts(r.get('at'))
        if r.get('ev') == 'end' and t and (now - t).total_seconds() < 1800:
            out[r['who']] = r
    return out


def apply(L, st, jobmap, label, guess, now=None, ps=None):
    """화면 상태(st)에 얹는다. 아스트라와 네온은 이 결과가 다른 모든 기록을 이긴다."""
    now = now or datetime.now(KST)
    c, mem = collect(L, label, now, ps), st.setdefault('members', {})
    iso = now.isoformat(timespec='seconds')
    ended = recent_end(L, now)
    off = [x for x in c['links'] if x['state'] != 'on' and x['dev'] != 'queue']
    row = lambda r: {'state': 'work', 'kind': guess(r['task']), 'task': f"{r['task']} ({r['where']})", 'project': r['where'] + '에서 하는 일',
                     'since': r['since'], 'last': iso, 'model': r.get('model') or '', 'sid': (r.get('sid') or r['key'])[-8:], **({'via': r.get('via') or 'agy'} if r['who'] == 'gem' else {})}
    CLR = ('via', 'live', 'also', 'stale', 'hold_min', 'ask', 'asker', 'doing', 'result', 'goal', 'why', 'waiting_on', 'limit', 'late', 'project', 'repo', 'files', 'sid', 'rid')
    for who in AIS:
        old = mem.get(who) or {}
        mine = sorted((r for r in c['run'] if r['who'] == who), key=lambda r: r.get('via') == 'chat')   # 지금 프로그램이 도는 것을 먼저
        wait = sorted((w for w in c['wait'] if (jobmap.get(w.get('job')) or {}).get('who') == who), key=lambda w: str(w.get('since')))
        lost = [r for r in c['lost'] if r['who'] == who]
        asked = old if old.get('state') in ('work', 'wait') and str(old.get('src') or '').startswith('일감 통로') else None
        m = {k: v for k, v in old.items() if k not in CLR}
        if mine:
            m.update(row(mine[0]), live=True, src='제미나이 채팅에 맡긴 기록' if mine[0].get('via') else '프로그램이 도는 것을 직접 확인')
            m['also'] = [row(r) for r in mine[1:7]]
        elif wait or asked:
            w = [{'state': 'wait', 'kind': guess(label(x['job'])), 'task': label(x['job']), 'since': x['since'], 'last': iso, 'why': '줄 서는 중'} for x in wait]
            if asked:
                w.append({'state': 'wait', 'kind': asked.get('kind') or 'code', 'task': asked.get('task') or '', 'since': asked.get('since') or iso, 'last': iso, 'why': '줄 서는 중'})
            h = c['hold']
            m.update(w[0], src='서버 실행기의 차례 기록', waiting_on=f"서버 큰 자리({hm(ts(h['since']), now)}부터 {label(h['job'])})" if h else '서버 차례')
            m['task'] += f' 외 {len(w) - 1}건' if len(w) > 1 else ''
        elif lost:
            r = lost[-1]
            m.update(row(r), state='wait', why='끊김', last=r['at'], since=r['at'], waiting_on=f"{r['where']} 소식({hm(ts(r['at']), now)}에 끊김)", src='마지막으로 온 소식')
        else:
            e = ended.get(who)
            t = f"방금 끝냄: {label(e['job']) if e.get('job') else e.get('task') or '맡은 일'}" if e else '쉬는 중'
            t += ''.join(f", {neun(x['name'])} {hm(ts(x['at']), now)} 뒤로 {'소식 끊김' if x['state'] == 'lost' else '꺼짐'}" for x in off if ts(x['at']) and (now - ts(x['at'])).total_seconds() < 86400)
            t += '' if any(x['dev'] == 'queue' and x['state'] == 'on' for x in c['links']) else ', 서버 줄 기록은 확인하지 못함'
            m.update(state='rest', kind='rest', task=t, since=e['at'] if e else old.get('since') if old.get('state') == 'rest' and old.get('since') else iso, last=iso,
                     src='도는 프로그램도 기다리는 작업도 없는 것을 확인')
        mem[who] = m
    ev = st.setdefault('events', [])
    for who, e in ended.items():
        ev.append({'at': e['at'], 'who': who, 'text': '끝냄: ' + (label(e['job']) if e.get('job') else e.get('task') or '맡은 일')})
    st['links'] = c['links']
    return st


def check(L, st):
    """잠금 없는 확인: 화면이 말하는 상태와 프로세스에서 바로 본 것. 일 이름은 내보내지 않는다."""
    c = collect(L)
    n = {w: sum(r['who'] == w for r in c['run']) for w in ('astra', 'gem', 'ca', 'cb')}
    shown = {w: {'state': (st['members'].get(w) or {}).get('state'), 'why': (st['members'].get(w) or {}).get('why'),
                 'n': ((st['members'].get(w) or {}).get('state') in ('work', 'meet')) + sum(a.get('state') in ('work', 'meet') for a in (st['members'].get(w) or {}).get('also') or [])} for w in n}
    n_ = st.get('now') or {}
    bad = [w for w in AIS if bool(n[w]) != (shown[w]['state'] == 'work')] + [w for w in ('ca', 'cb') if n[w] and shown[w]['state'] not in ('work', 'meet', 'sleep')]
    return {'ok': not bad, 'at': datetime.now(KST).isoformat(timespec='seconds'), 'real': n, 'shown': shown, 'bad': bad, 'waiting': len(c['wait']),
            'links': [{k: x[k] for k in ('name', 'at', 'state', 'n')} for x in c['links']],
            'now': {'v': n_.get('v'), 'at': n_.get('at'), 'n': n_.get('n'), 'todo': len(n_.get('todo') or []), 'bad': len(n_.get('bad') or []),
                    'threads': {r['id']: [r['st'], r['since'], not r['t'].startswith('이름을 아직 모르는 일')] for r in n_.get('work') or [] if r.get('where') == '스레드'}},   # 스레드 번호 끝자리와 상태만. 이름과 물음은 잠금 뒤에서만
            'web_at': (load(os.path.join(bdir(L), 'usage-web-gemini.json'), {}) or {}).get('at'),   # 크롬 확장의 마지막 소식(시각만, 값은 잠긴 화면에서만)
            'self_at': {w: (load(os.path.join(bdir(L), f'usage-{d}.json'), {}) or {}).get('at') for d, w in SEEN.items() if w != 'neon-chat'}}   # 뮤즈와 피클이 마지막으로 보낸 시각
