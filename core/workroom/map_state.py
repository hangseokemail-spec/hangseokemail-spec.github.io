#!/usr/bin/env python3
"""상황실 금융 노선도(map). 칸과 이어진 길은 비공개 장부 finance-map/map.json에서, 도는지는 작업표(core/runner/jobs.json)와 실행기에서 읽는다.

map.json은 코드가 바뀌면 서버 작업 finance-map-daily가 스스로 고친다. 그래서 앱이나 작업이 늘거나 줄면 여기를 손대지 않아도 그림이 따라 바뀐다(12/31 석스님 "우리가 뭔가를 바꾸면 로직도 알아서 바뀌어서 들어가게").
보여 주기만 한다. 여기서 작업을 켜거나 끄지 않는다. 종목, 비중, 금액은 읽지도 쓰지도 않는다.
상태: run 도는 중, rest 켜져 있고 다음 시각을 기다림, late 정해진 차례에 안 돎, bad 마지막에 실패함. 시험: python3 core/workroom/test_map_state.py
"""
import datetime as D
import json
import os

CORE = 'core'   # 가운데 몸통: 자료를 모아 두고 살피는 일
NAME = [('tech', 'Seoks Call')]   # 가판대 목록을 못 읽을 때의 이름. 이 줄은 tech/name.py가 고친다
def shelf():   # noqa: E302
    """가판대(projects.json)에 걸린 앱 이름. 이름을 바꾸면 노선도도 따라 바뀐다."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'projects.json'), encoding='utf-8') as f:
            return {p['id']: p['name'] for p in json.load(f)['projects'] if p.get('id') and p.get('name')}
    except (OSError, ValueError, KeyError):
        return {}


OWN = [('daily-', 'daily'), ('brief-', 'brief'), ('radar-', 'radar'), ('tech-', 'tech'), ('top100-', 'top100'), ('firm-', 'top100'), ('wealth-', 'wealth'), ('pb-', 'wealth')]
SEAT = {'index-watch': 's_big', 'customs10': 's_mac'}   # 지도에서 접힌 앱에만 적힌 재료 작업
KEEP = {'finance-map': '노선도 새로 그리기', 'finance-map-daily': '노선도의 설명 고치기', 'finance-map-put': '노선도 올리기', 'fresh-map': '자료마다 기준일 살피기', 'dup-check': '겹쳐 받은 자료 찾기',
        'rise-relay': 'RISE ETF가 담은 종목 받기', 'daily-say': '기사 의견 정리하기', 'radar-gap': '이익 예상과 주가가 엇갈린 회사 찾기', 'tech-watch': '매수와 매도 사인 적고 채점하기'}   # 지도의 글보다 먼저 쓰는 쉬운 이름
BROKEN = ('fail', 'oom')   # oom = 메모리 부족으로 끊김. 고장으로 센다
BACKUP = {'top100-daily-late': 'top100-daily'}   # 예비 작업: 놓친 차례 뒤에 본 작업이 성공했으면 늦음으로 세지 않는다


# 소재함(1/1 20:51 석스님 "그거 노선도에도 공유해서"). 지도는 코드가 있는 금융 자료만 알아서 여기서 더한다. Seoks Daily는 글감으로(장부 daily/매일.md), 세 앱은 회사 화면의 「모은 소재」로 읽는다(core/daily/soje_apps.py가 soje-digest 안에서 놓고 core/ui/from-daily.js가 보임). 그 코드를 걷으면 to에서도 지운다
BOX = {'id': 's_box', 'name': '소재함', 'run': [['daily-soje', '모은 소재 받기'], ['soje-digest', '소재 읽고 정리하기']], 'to': [('daily', '그날의 소재'), *((t, '회사에 맞는 소재') for t in ('radar', 'top100', 'tech'))]}   # 1/1 20:50 "다른 곳에서는 그 정보가 의미가 있을수도 있는데"

# 공동 데이터 풀에서 다른 앱의 것을 읽는 길. 읽는 코드가 화면 쪽(core/ui/from-daily.js)이라 지도가 못 찾아 여기서 더한다. 그 코드를 걷으면 이 줄도 지운다
POOL = [('daily', t, '그 회사를 다룬 글') for t in ('radar', 'top100', 'tech')]   # 1/1 20:48 "데일리가 만든 것들이 다른 곳으로도 가야지"

# 석스님이 이으라고 하신 길 가운데 아직 읽는 코드가 없는 것. 점선으로 그린다. 지도에 길이 생기면 저절로 이어진 선이 된다
WANT = []


def boxed(m):
    """지도에 없는 것만 더한다. 지도에 이미 적힌 칸과 길은 그대로 쓴다."""
    F, i = m['frame'], BOX['id']
    have = [(e.get('f'), e.get('t')) for e in m['edges']]
    return {**m, 'frame': {**F, 'mats': F['mats'] if i in F['mats'] else [*F['mats'], i]},
            'nodes': m['nodes'] if any(n['id'] == i for n in m['nodes']) else [*m['nodes'], {k: BOX[k] for k in ('id', 'name', 'run')}],
            'edges': [*m['edges'], *({'f': i, 't': t, 'w': w, 'st': 'ok'} for t, w in BOX['to'] if (i, t) not in have),
                      *({'f': f, 't': t, 'w': w, 'st': 'ok'} for f, t, w in POOL if (f, t) not in have and {f, t} <= {n['id'] for n in m['nodes']})]}


def count(b):
    """소재함의 건수 한 줄. core/data/apps/soje.json(날짜와 건수만 든 공개 파일)에서 센다."""
    try:
        d, n, name = D.date.fromisoformat(b['day']), b.get('sent') or {}, {**dict(NAME), **shelf()}
        go = ', '.join(f"{name.get(t, t)} {int(n[t])}건" for t, _ in BOX['to'] if n.get(t) is not None)
        return f"{d.month}월 {d.day}일 소재 {int(b['in'])}건, 읽은 것 {int(b['read'])}건" + (f". 갈 곳은 {go}" if go else '')
    except (TypeError, KeyError, ValueError, AttributeError, OverflowError):   # 건수 한 줄 때문에 노선도가 통째로 빠지지 않게
        return ''


def kin(name):
    return next((s for p, s in OWN if name.startswith(p)), None)


def owners(m, jl):
    """작업 → 그림의 자리. 재료에 적힌 작업은 재료(둘에 적혔으면 둘 다), 나머지는 이름 앞말, 그다음 지도에 적힌 앱."""
    F, N = m['frame'], {n['id']: n for n in m['nodes']}
    mats, apps, own, words = F['mats'], [a['id'] for a in F['apps']], {}, {}
    for i in mats + apps:
        for r in N.get(i, {}).get('run') or []:
            own.setdefault(r[0], []).append(i)
            words.setdefault(r[0], r[1])
    out = {}
    for j in jl:
        n, L = j['name'], own.get(j['name'], [])
        src = [i for i in L if i in mats]
        got = src or ([SEAT[n]] if n in SEAT else []) or [i for i in (kin(n),) if i in apps] or [i for i in L if i in apps][:1]
        if got:
            out[n] = got
    return out, words


def build(m, jl, rs, now_files, now, missed, times, fin=(), box=None):
    """그림 한 장의 자료. now_files = {작업: {phase, start, end}}(실행기가 시작과 끝마다 적는 것). 기록(rs)보다 새것이면 그것을 따른다."""
    m = boxed(m)
    checked = D.datetime.fromisoformat(rs['checked_at'])
    T = lambda x: D.datetime.fromisoformat(x) if x else None  # noqa: E731
    all_ = jl
    jl = [j for j in jl if j.get('enabled', True) and (j.get('cron') or j.get('after') or j.get('watch'))]
    own, words = owners(m, jl)
    for j in jl:
        if j['name'] not in own and j['name'] in fin:
            own[j['name']] = [CORE]   # 지도 만들기, 겹침 검사처럼 자료를 살피는 일
    status = rs.get('jobs') or {}
    seen = [{k: v for k, v in j.items() if k not in ('skip_if', 'skip_if_pre', 'once')} for j in jl if j['name'] in own]
    done = lambda n: (status.get(n) or {}).get('last_ok')  # noqa: E731
    late = {x['name'] for x in missed(seen, status, checked)
            if not (x['name'] in BACKUP and done(BACKUP[x['name']]) and T(done(BACKUP[x['name']])) > x['slot'])}
    F, N, J = m['frame'], {n['id']: n for n in m['nodes']}, {}
    for j in jl:
        n = j['name']
        if n not in own:
            continue
        s, b = status.get(n) or {}, now_files.get(n) or {}
        st, end, t0 = s.get('last_status'), s.get('last_end') or s.get('last_ok'), None
        if b.get('phase') == 'run':
            t0 = b['start']
        elif b.get('end') and (not end or T(b['end']) > T(end)):
            st, end = b['phase'], b['end']
            late.discard(n)
        nx = min((t for e in j.get('cron') or [] for t in times(e, now, now + D.timedelta(days=8)) if t > now), default=None)
        say = (KEEP.get(n) or words.get(n) or j.get('label') or ('모은 자료 살피기' if own[n] == [CORE] else '새로 더한 일(설명 쓰는 중)')).rstrip('.')
        J[n] = {'t': say, 'at': own[n], 's': 'run' if t0 else 'bad' if st in BROKEN else 'late' if n in late else 'rest',
                'start': t0, 'end': end, 'skip': st == 'skip', 'next': nx.isoformat(timespec='minutes') if nx else None}

    def node(i, name, **k):
        L = [v for v in J.values() if i in v['at']]
        g = lambda s: [v for v in L if v['s'] == s]  # noqa: E731
        return {'id': i, 'name': name, 's': 'run' if g('run') else 'bad' if g('bad') else 'late' if g('late') else 'rest' if L else 'off',
                'n': len(L), 'bad': len(g('bad')), 'late': len(g('late')),
                'end': max((v['end'] for v in L if v['end'] and not v['skip'] and v['s'] != 'bad'), default=None),
                'next': min((v['next'] for v in L if v['next']), default=None), **k}
    src = [node(i, N[i]['name'], **({'q': count(box)} if i == BOX['id'] else {})) for i in F['mats'] if i in N]
    names = {**dict(NAME), **shelf()}
    app = [node(a['id'], names.get(a['id'], a['name']), url=N.get(a['id'], {}).get('url') or '', q=a.get('q') or '') for a in F['apps']]
    src, app = [s for s in src if s['n']], [a for a in app if a['n']]   # 작업이 모두 꺼진 칸은 그리지 않는다
    fam = {a['id']: {j['name'] for j in all_ if kin(j['name']) == a['id']} for a in app}
    app = [a for a in app if not fam[a['id']] or fam[a['id']] & set(J)]   # 제 이름의 작업이 모두 꺼진 앱(지금의 브리프)은 멈춘 앱이다
    ids = {x['id'] for x in src + app}
    edges = [[e['f'], e['t'], e.get('w') or ''] for e in m['edges'] if e['f'] in ids and e['t'] in ids and not e.get('aside') and e.get('st', 'ok') == 'ok']
    J = {n: v for n, v in J.items() if set(v['at']) & (ids | {CORE})}
    return {'at': now.isoformat(timespec='seconds'), 'live': now - checked < D.timedelta(minutes=90), 'map_last': rs['checked_at'],
            'back': [],   # 만든 것을 풀의 한 자리(core/data/apps/)에 내놓고 다른 앱이 거기서 읽게 된 앱의 id를 넣는다. 그 전에는 앱이 풀로 올려보내는 열차를 그리지 않는다(지금은 앱끼리 서로의 폴더를 바로 읽음)
            'want': [w for w in WANT if w[0] in ids and w[1] in ids and w[:2] not in [e[:2] for e in edges]],
            'core': node(CORE, '공동 데이터 풀'), 'src': src, 'app': app, 'edges': edges, 'jobs': J}
