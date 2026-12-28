#!/usr/bin/env python3
"""작업실의 다음 일정과 하는 일을 이미 있는 기록에서 모은다. extra.py가 읽는다.

12/28 20:49 석스님 "하는 일을 실시간으로 알 수 있는 모니터링 도구". 새로 모으는 자료는 없고, 이미 있는 기록을 한 장으로 합친다.
모델을 부르지 않는다. 표준 라이브러리만 쓴다.

  need   석스님 답이 필요한 것   승인실 질문 + '석스님'이 든 막힘 줄
  stuck  막힌 것                그 밖의 막힘 줄, 지시 흐름의 빨강, 켜진 작업의 연속 실패, 예정이 지났는데 안 켜진 단계
  next   다음 마감              core/ops/fin_stop/plan.json, B 일감 마감, B 쉼이 끝나는 때
  doing  하는 중                세션마다 마지막 증거(보고 줄이나 커밋)의 시각으로 판정한다
  apps   금융 앱                켜짐과 멈춤은 core/runner/jobs.json에서 센다
  watch  이 화면이 기대는 기록   오래되면 값을 믿지 말라고 화면에 말한다

'하는 중' 판정: 증거가 10분 안이면 확인됨(live), 30분 안이면 조금 전(recent), 2시간 안이면 모름(unknown), 그보다 오래면 목록에서 뺀다.
시작했다는 말이 아니라 마지막 증거의 나이로만 정한다. 일을 맡겼다는 기록만 있는 것은 하는 중이 아니라 '맡김'이다.

시험: python3 core/workroom/board.py selftest
"""
import datetime as dt
import glob
import json
import os
import re
import sys

KST = dt.timezone(dt.timedelta(hours=9))
HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
LIVE_MIN, RECENT_MIN, DROP_MIN = 10, 30, 120
DONE_H, WAIT_H = 6, 24
DONE_MIN, DONE_OLD_H = 10, 72   # 여섯 시간 안에 끝난 일이 열 건이 안 되면 사흘 전 것까지 열 건을 채운다. 조용한 날에도 무엇이 끝났는지 보이게
FAIL_N = 3
AFTER_DONE_MIN = 10   # 끝 줄 바로 뒤에 온 커밋은 그 일의 마무리로 본다
WHO = {'ca': '클로드 A', 'lead': '클로드 A', 'cb': '클로드 B', 'bd': '듀엣 B', 'astra': '아스트라', 'gem': '네온', 'muse': '뮤즈',
       'pickle': '피클', 'grok': '그록', 'dot': '닷', 'vooy': '부이', 'bird': '버드'}


def ts(x):
    try:
        t = dt.datetime.fromisoformat(str(x))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=KST)


def iso(t):
    return t.astimezone(KST).isoformat(timespec='seconds') if t else None


def mins(now, t):
    return (now - t).total_seconds() / 60


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def clean(s):
    """줄 앞의 상태 말머리를 떼고 한 줄로."""
    s = re.sub(r'\s+', ' ', str(s or '')).strip()
    s = re.sub(r'\s*—\s*', ', ', re.sub(r'^(끝냄|받음|지휘 받음|결과 보냄|작업 중\([^)]*\))\s*—\s*', '', s))
    return s[:140]


def same_sid(a, b):
    """세션 꼬리는 6~8자로 적는 곳이 섞여 있어 뒤에서부터 맞춘다."""
    a, b = str(a or ''), str(b or '')
    return min(len(a), len(b)) >= 6 and (a.endswith(b) or b.endswith(a))


def sessions(beats, commits):
    """보고 줄과 커밋을 세션마다 하나로 묶는다. [{line, seen, proof}] — seen은 마지막 증거 시각."""
    rows = []
    for b in sorted((b for b in beats if ts(b.get('at'))), key=lambda b: ts(b['at'])):
        sid = b.get('sid') or ''
        r = next((r for r in rows if r['line']['who'] == b.get('who') and same_sid(r['line'].get('sid'), sid)), None)
        if not r:
            r = next((r for r in rows if not sid and r['line'].get('project') == b.get('project') and r['line']['who'] == b.get('who')), None)
        if r:
            r.update(line=b, seen=ts(b['at']), proof='보고')
        else:
            rows.append({'line': b, 'seen': ts(b['at']), 'proof': '보고'})
    for c in sorted((c for c in commits if ts(c.get('at'))), key=lambda c: ts(c['at'])):
        t = ts(c['at'])
        r = next((r for r in rows if same_sid(r['line'].get('sid'), c.get('sid'))), None)
        if not r:
            merged = re.search(r'\s*\(#\d+\)\s*$', str(c.get('task') or ''))   # 합쳐진 요청은 끝난 일이다. 시작 줄도 없으니 하는 중으로 세지 않는다
            rows.append({'line': dict(c, step='done', task=c['task'][:merged.start()]) if merged else c, 'seen': t, 'proof': '합침' if merged else '커밋'})
        elif t > r['seen']:
            if r['line'].get('step') == 'done' and mins(t, r['seen']) <= AFTER_DONE_MIN:
                continue
            if r['line'].get('step') in ('done', 'wait'):   # 끝이나 막힘을 알린 뒤 한참 있다 커밋이 왔으면 새 일을 하는 것
                r['line'] = dict(c, project=r['line'].get('project') or c.get('project'))
            r.update(seen=t, proof='커밋')
    return rows


def split(rows, now, hold):
    """하는 중 / 맡김 / 막힘(석스님 몫과 그 밖) / 방금 끝남 / 소식 끊긴 줄 수."""
    doing, given, need, stuck, done, lost = [], [], [], [], [], 0
    for r in rows:
        b, age = r['line'], mins(now, r['seen'])
        o = {'who': WHO.get(b.get('who'), b.get('who') or '모름'), 'task': clean(b.get('task')), 'project': b.get('project') or '',
             'seen': iso(r['seen']), 'proof': r['proof']}
        if re.sub(r'\W', '', o['task']).startswith(re.sub(r'\W', '', o['project'])):   # 커밋 제목에서 딴 이름은 일 이름과 겹친다
            o['project'] = ''
        step = b.get('step')
        if hold and b.get('who') == 'cb' and b.get('project') == 'B 실행기' and step != 'wait':   # 쉬는 동안 옮겨진 일감은 B가 한 일이 아니다
            continue
        if step == 'done':
            if age <= DONE_OLD_H * 60:
                done.append(dict(o, result=re.sub(r'\s+', ' ', str(b.get('result') or ''))[:200]))
        elif step == 'wait':
            if age <= WAIT_H * 60:
                (need if '석스님' in o['task'] else stuck).append(dict(o, kind='line', title=o['task'], since=o['seen']))
        elif b.get('hold'):
            if not (hold and b.get('who') in ('cb', 'bd')):
                given.append(o)
        elif age <= DROP_MIN:
            doing.append(dict(o, state='live' if age <= LIVE_MIN else 'recent' if age <= RECENT_MIN else 'unknown'))
        elif age <= 24 * 60:
            lost += 1
    for x in (doing, given, need, stuck, done):
        x.sort(key=lambda o: o['seen'], reverse=True)
    done = done[:max(DONE_MIN, sum(mins(now, ts(o['seen'])) <= DONE_H * 60 for o in done))]
    return doing, given, need, stuck, done, lost


def stage_time(s):
    """(때, 날짜만 있나). 날짜만 있으면 그날이 끝날 때까지가 예정이다."""
    raw = str(s.get('at') or '')
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', raw):
        return ts(raw + 'T23:59:59+09:00'), True
    return ts(raw), False


def plan_rows(plan, jobs, now):
    """다시 켜는 단계 → (다음 예정, 지났는데 안 켜진 것)."""
    nxt, late = [], []
    apps = plan.get('apps') or []
    for s in plan.get('stages') or []:
        t, day = stage_time(s)
        if not t:
            continue
        names = s.get('jobs') or [n for a in apps if a.get('stage') == s['id'] for n in a.get('jobs') or []]
        off = [n for n in names if jobs.get(n) is False]
        o = {'kind': 'plan', 'title': s.get('label') or s['id'], 'at': iso(t), 'day': day, 'off': len(off), 'of': len(names)}
        if t > now:
            nxt.append(o)
        elif off:
            late.append({'kind': 'plan', 'title': '다시 켤 때가 지났는데 아직 꺼져 있음: ' + o['title'], 'since': o['at'], 'who': '전략실', 'project': '금융 앱 다시 켜기'})
    return nxt, late


def app_rows(plan, jobs, status, fresh):
    st = {s['id']: s for s in plan.get('stages') or []}
    fr = {i.get('id'): i for i in (fresh or {}).get('items') or []}
    out = []
    for a in plan.get('apps') or []:
        known = [n for n in a.get('jobs') or [] if n in jobs]
        on = sum(1 for n in known if jobs[n])
        state = 'unknown' if not known else 'on' if on == len(known) else 'off' if not on else 'part'
        ok = max((x for x in (ts((status.get(n) or {}).get('last_ok')) for n in known) if x), default=None)
        o = {'id': a['id'], 'name': a['name'], 'url': a.get('url'), 'state': state, 'on': on, 'of': len(known), 'ran': iso(ok), 'day': (fr.get(a['id']) or {}).get('day')}
        s = st.get(a.get('stage'))
        if state != 'on' and s:
            t, day = stage_time(s)
            o.update(back=iso(t), back_day=day)
        elif state != 'on':
            o['later'] = a.get('later') or '정한 날 없음'
        out.append(o)
    return out


def fails(jobs, status, now):
    """켜진 작업의 연속 실패. 이틀 안에 돈 적이 없는 것은 손으로만 돌리는 작업이라 뺀다."""
    out = []
    for n, s in status.items():
        k = s.get('fail_streak') or 0
        end = ts(s.get('last_end'))
        if jobs.get(n) and k >= FAIL_N and end and mins(now, end) <= 48 * 60:
            t = ts(s.get('last_ok'))
            out.append({'kind': 'job', 'title': f'서버 작업 {n} 연속 실패 {k}번', 'since': iso(t), 'who': '', 'project': '마지막 성공' if t else '성공한 기록 없음'})
    return sorted(out, key=lambda o: o['since'] or '', reverse=True)


def pc_rows(pcs, now):
    """켜져 있는데 허브 사본이 멈춰 새 코드와 일감을 못 받는 컴퓨터. main에는 몇 분마다 커밋이 올라오므로 사본이 40분 넘게 묵으면 멈춘 것이다."""
    out = []
    for p in pcs:
        at, hub = ts(p.get('at')), ts(p.get('hub_at'))
        if at and hub and mins(now, at) <= 20 and mins(at, hub) > 40:
            out.append({'kind': 'pc', 'title': f"{p.get('kind') or '컴퓨터'}가 켜져 있지만 {hub.astimezone(KST):%m/%d %H:%M} 뒤로 새 일감을 받지 못함", 'since': iso(hub), 'who': '',
                        'project': '허브 사본 멈춤', 'why': f"{p.get('device') or ''}의 seoks-hq/log.txt와 status.json, 허브 사본의 .git/index.lock"})
    return out


DUE = re.compile(r'마감:\s*\**\s*(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})')


def due_rows(letters, now):
    """편지함의 마감. [(제목, 글)] → 앞으로 사흘 안의 것만."""
    out = []
    for title, txt in letters:
        m = DUE.search(txt[:3000])
        t = ts(f'{m.group(1)}T{m.group(2)}:00+09:00') if m else None
        if t and now < t < now + dt.timedelta(days=3):
            out.append({'kind': 'letter', 'title': title, 'at': iso(t), 'day': False})
    return out


def watch_rows(seen, now):
    """seen = [(이름, 마지막 시각, 한도 분, 일부러 껐나)]. 시각이 없으면 모름."""
    out = []
    for name, t, limit, off in seen:
        state = 'off' if off else 'unknown' if not t else 'ok' if mins(now, t) <= limit else 'late'
        out.append({'name': name, 'at': iso(t), 'state': state, 'limit': limit})
    return out


def build(now, beats=(), commits=(), asks=(), flow=None, plan=None, jobs=None, status=None, fresh=None, letters=(), seen=(), b_hold=None, running=0, pcs=()):
    plan, jobs, status = plan or {}, jobs or {}, status or {}
    doing, given, need, stuck, done, lost = split(sessions(list(beats), list(commits)), now, b_hold)
    q = [{'kind': 'ask', 'id': a['id'], 'title': a.get('q') or '', 'why': a.get('why') or '', 'options': a.get('options') or [], 'since': a.get('at'),
          'who': WHO.get(a.get('who'), a.get('who') or ''), 'project': a.get('project') or '',
          'link': a['thread'] if re.match(r'https://', str(a.get('thread') or '')) else ''} for a in asks if a.get('state') == 'open']
    for o in (flow or {}).get('rows') or []:
        if o.get('flag'):
            stuck.append({'kind': 'flow', 'title': o.get('title') or '', 'why': o['flag'].get('text') or '', 'since': o['flag'].get('since'),
                          'who': WHO.get(o.get('by'), o.get('by') or ''), 'project': o.get('src') or ''})
    nxt, late = plan_rows(plan, jobs, now)
    if b_hold:
        nxt.append({'kind': 'hold', 'title': '클로드 B가 쉬는 시간 끝', 'at': iso(b_hold), 'day': False})
    nxt = sorted(nxt + due_rows(letters, now), key=lambda o: o['at'])
    stuck = late + pc_rows(pcs, now) + stuck + fails(jobs, status, now)
    return {'v': 1, 'at': iso(now), 'need': q + need, 'stuck': stuck, 'next': nxt, 'doing': doing, 'given': given, 'done': done[:12], 'lost': lost,
            'running': running, 'apps': app_rows(plan, jobs, status, fresh), 'apps_day_at': (fresh or {}).get('at'), 'watch': watch_rows(seen, now)}


_cache = {'t': 0, 'v': None}


def _mtime(*ps):
    t = max((os.path.getmtime(p) for p in ps if os.path.exists(p)), default=0)
    return dt.datetime.fromtimestamp(t, KST) if t else None


def collect(L, api, now=None):
    """서버에서 실제 기록을 모은다. api = order_api 모듈(순환 부르기를 피하려고 받아서 쓴다). 한 곳이 깨져도 나머지는 보인다."""
    now, bad = now or dt.datetime.now(KST), []

    def tryit(name, f, d):
        try:
            v = f()
            return d if v is None else v
        except Exception as e:  # noqa: BLE001
            print('현황판', name, type(e).__name__, e, file=sys.stderr, flush=True)
            bad.append(name)
            return d

    core = lambda *p: os.path.join(HUB, 'core', *p)  # noqa: E731
    jl = (load(core('runner', 'jobs.json'), {}) or {}).get('jobs') or []
    jobs = {j['name']: bool(j.get('enabled', True)) for j in jl if j.get('name')}
    if not jobs:
        bad.append('서버 작업표')
    rs = load(core('ops', 'runner_status.json'), {}) or {}
    fresh = load(core('ops', 'fresh_map.json'), {}) or {}
    pcs = [load(p, {}) or {} for p in glob.glob(core('home', 'alive', '*.json'))]
    pc = max((t for t in (ts(p.get('at')) for p in pcs) if t), default=None)

    def letters():
        out = []
        for d in (core('signal', 'a-takeover', 'inbox'), core('b', 'inbox')):
            for p in sorted(glob.glob(os.path.join(d, '*.md')))[-60:]:
                with open(p, encoding='utf-8') as f:
                    txt = f.read(4000)
                m = re.search(r'^#\s+(.+)$', txt, re.M)
                out.append((clean(m.group(1) if m else os.path.basename(p)[14:-3]), txt))
        return out

    def running():
        n = 0
        for p in glob.glob(os.path.join(L, 'workroom', 'now', '*.json')):
            b = load(p, {}) or {}
            t = ts(b.get('start'))
            n += bool(b.get('phase') == 'run' and t and 0 <= mins(now, t) < 240)
        return n

    git = os.path.join(HUB, '.git')
    pull = tryit('허브 사본', lambda: _mtime(os.path.join(git, 'FETCH_HEAD'), os.path.join(git, 'ORIG_HEAD')), None)
    seen = [('서버 작업 기록', ts(rs.get('checked_at')), 90, False),
            ('작업실 상태', tryit('작업실 상태', lambda: _mtime(os.path.join(L, 'workroom', 'state.json'), os.path.join(L, 'workroom-beats', 'state-live.json')), None), 20, False),
            ('집 컴퓨터', pc, 20, False),
            ('허브 사본', pull, 20, False),
            ('금융 앱 자료 점검', ts(fresh.get('at')), 26 * 60, jobs.get('fresh-map') is False)]
    out = build(now,
                beats=tryit('보고 줄', lambda: api._all_beats(L), []),
                commits=tryit('커밋', lambda: api._commit_beats(now), []),
                asks=tryit('승인실', lambda: api.asks_list(L), []),
                flow=tryit('지시 흐름', lambda: api.flows(L), {}),
                plan=load(core('ops', 'fin_stop', 'plan.json'), {}), jobs=jobs, status=rs.get('jobs') or {}, fresh=fresh,
                letters=tryit('편지함', letters, []), seen=seen,
                b_hold=tryit('B 쉼', lambda: api.track.b_hold(HUB, now), None), running=tryit('도는 작업', running, 0), pcs=pcs)
    out['bad'] = bad
    return out


def get(L, api):
    """10초 캐시. 화면은 20초마다 묻는다. 승인실 답은 바로 보여야 하니 질문만은 늘 새로 읽는다."""
    import time
    if _cache['v'] is None or time.time() - _cache['t'] > 10:
        _cache.update(v=collect(L, api), t=time.time())
        return _cache['v']
    try:
        still = {a['id'] for a in api.asks_list(L) if a.get('state') == 'open'}
    except Exception:  # noqa: BLE001
        return _cache['v']
    return dict(_cache['v'], need=[n for n in _cache['v']['need'] if n['kind'] != 'ask' or n['id'] in still])


def selftest():
    now = ts('2026-12-29T10:00:00+09:00')
    ago = lambda m: iso(now - dt.timedelta(minutes=m))  # noqa: E731
    line = lambda sid, step, m, task='일', who='ca', **k: dict(who=who, sid=sid, step=step, at=ago(m), task=task, project='가', **k)  # noqa: E731
    beats = [line('aaaaaaaa', 'start', 90), line('bbbbbbbb', 'start', 5), line('cccccccc', 'start', 25), line('dddddddd', 'start', 60), line('eeeeeeee', 'start', 200),
             line('ffffffff', 'start', 50), line('ffffffff', 'done', 20, '끝냄 — 일'),
             line('gggggggg', 'wait', 30, '석스님 로그인이 필요함'), line('hhhhhhhh', 'wait', 30, '자료가 안 옴'), line('iiiiiiii', 'wait', 25 * 60, '석스님 옛 부탁'),
             line('jjjjjjjj', 'start', 30, '맡긴 일', who='muse', hold=True), line('kkkkkkkk', 'start', 30, '맡긴 일', who='cb', hold=True),
             line('llllllll', 'done', 60), line('nAC5aiu', 'start', 100), line('mmmmmmmm', 'done', 12)]
    commits = [dict(who='ca', sid='aaaaaaaa', step='doing', at=ago(3), task='커밋 제목'), dict(who='ca', sid='llllllll', step='doing', at=ago(2), task='새 일'),
               dict(who='ca', sid='unAC5aiu', step='doing', at=ago(4), task='커밋'), dict(who='ca', sid='mmmmmmmm', step='doing', at=ago(8), task='마무리 커밋'),
               dict(who='ca', sid='pppppppp', step='doing', at=ago(9), task='합친 일 (#573)', project='합친 일')]
    plan = {'stages': [{'id': 'a', 'at': '2026-12-28T20:34+09:00', 'label': '지난 단계', 'jobs': ['x', 'y']}, {'id': 'b', 'at': '2026-12-29', 'label': '오늘 단계', 'jobs': ['y']},
                       {'id': 'c', 'at': '2026-12-31', 'label': '다음 단계'}],
            'apps': [{'id': 'p', 'name': '켜진 앱', 'jobs': ['x'], 'stage': 'c'}, {'id': 'q', 'name': '꺼진 앱', 'jobs': ['y'], 'stage': 'c'},
                     {'id': 'r', 'name': '일부', 'jobs': ['x', 'y'], 'later': '나중'}, {'id': 's', 'name': '없는 작업', 'jobs': ['zz'], 'stage': 'c'}]}
    o = build(now, beats, commits, asks=[{'id': '1', 'q': '묻기', 'state': 'open', 'at': ago(1), 'who': 'ca'}, {'id': '2', 'q': '답함', 'state': 'answered', 'at': ago(1)}],
              flow={'rows': [{'title': '흐름', 'flag': {'text': '시한 넘김', 'since': ago(40)}, 'by': '석스님'}, {'title': '괜찮음'}]},
              plan=plan, jobs={'x': True, 'y': False, 'bad': True, 'x2': True, 'offbad': False},
              status={'bad': {'fail_streak': 5, 'last_ok': ago(3000), 'last_end': ago(30)}, 'x2': {'fail_streak': 7, 'last_end': ago(9000)}, 'offbad': {'fail_streak': 9}, 'x': {'last_ok': ago(10), 'fail_streak': 1}},
              fresh={'at': ago(800), 'items': [{'id': 'p', 'day': '2026-12-24'}]},
              letters=[('마감 편지', '# 제목\n- 마감: 2026-12-30 09:00 KST'), ('지난 편지', '- 마감: 2026-12-21 09:00 KST'), ('없음', '- 마감: 없음')],
              seen=[('갑', now - dt.timedelta(minutes=5), 20, False), ('을', now - dt.timedelta(minutes=50), 20, False), ('병', None, 20, False), ('정', now, 1, True)],
              b_hold=ts('2026-12-31T07:00:00+09:00'))
    st = {(d['proof'], d['state']): d for d in o['doing']}
    seen = sorted((round(mins(now, ts(d['seen']))), d['state']) for d in o['doing'])
    ck = [
        ('커밋이 오면 오래된 시작 줄도 확인됨', (3, 'live') in seen and (4, 'live') in seen),
        ('5분 확인됨, 25분 조금 전, 60분 모름', {(5, 'live'), (25, 'recent'), (60, 'unknown')} <= set(seen)),
        ('200분은 빠지고 끊긴 줄로 셈', o['lost'] == 1 and all(m <= DROP_MIN for m, _ in seen)),
        ('끝난 일은 하는 중에 없음', len(o['done']) == 3 and (20, 'recent') not in seen),
        ('조용한 날에는 사흘 안의 끝난 일로 열 건까지', [len(split(sessions([line(f'{i:08d}', 'done', m) for i in range(14)], []), now, None)[4]) for m in (60, 40 * 60, 80 * 60)] == [14, 10, 0]),
        ('끝 줄 바로 뒤 커밋은 마무리', (8, 'live') not in seen),
        ('끝 줄 한참 뒤 커밋은 새 일', (2, 'live') in seen),
        ('세션 꼬리 7자와 8자는 같은 세션', sum(1 for m, _ in seen if m == 4) == 1 and len(seen) == 6),
        ('합쳐진 요청은 끝난 일로', any(d['task'] == '합친 일' and d['project'] == '' for d in o['done']) and (9, 'live') not in seen),
        ('석스님 몫만 답할 것으로', [n['title'] for n in o['need']] == ['묻기', '석스님 로그인이 필요함']),
        ('막힘 넷', [s['kind'] for s in o['stuck']] == ['plan', 'line', 'flow', 'job']),
        ('꺼 둔 작업의 실패는 막힘이 아님', not any('offbad' in s['title'] or 'x2' in s['title'] for s in o['stuck'])),
        ('맡김은 따로, B는 쉬는 동안 뺌', [g['who'] for g in o['given']] == ['뮤즈']),
        ('다음 마감은 때 순서', [n['title'] for n in o['next']] == ['오늘 단계', '마감 편지', '클로드 B가 쉬는 시간 끝', '다음 단계']),
        ('앱 상태 넷', [a['state'] for a in o['apps']] == ['on', 'off', 'part', 'unknown']),
        ('멈춘 앱에만 다시 켤 날', 'back' not in o['apps'][0] and o['apps'][1]['back_day'] and o['apps'][2]['later'] == '나중'),
        ('기록이 늦으면 늦음, 없으면 모름, 껐으면 꺼 둠', [w['state'] for w in o['watch']] == ['ok', 'late', 'unknown', 'off']),
        ('켜졌는데 사본이 멈춘 컴퓨터만 막힘으로', [len(pc_rows([{'at': ago(a), 'hub_at': h and ago(h)}], now)) for a, h in ((3, 170), (3, 10), (60, 300), (3, None))] == [1, 0, 0, 0]),
        ('빈 자료로도 안 죽음', build(now)['doing'] == []),
        ('증거 종류를 적음', bool(st)),
    ]
    for n, ok in ck:
        print('맞음' if ok else '틀림', n)
    if not all(ok for _, ok in ck):
        print(json.dumps({'seen': seen, **{k: o[k] for k in ('need', 'stuck', 'next', 'given', 'done', 'apps')}}, ensure_ascii=False, indent=1))
    return 0 if all(ok for _, ok in ck) else 1


if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']:
        sys.exit(selftest())
    sys.exit('쓰는 법: board.py selftest')
