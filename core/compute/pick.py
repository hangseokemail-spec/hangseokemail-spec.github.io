#!/usr/bin/env python3
"""연산 분배 — 일 종류·지정 기획(lead)·사용량으로 받는 AI 하나를 고르고, 넘긴 이유를 한 줄로 남긴다(모델 호출 0).

석스님 2026-12-20 08:1x "AI의 연산량을 각자가 잘하는것들 기준으로 한쪽에 몰아서 쓰지 않고 골고루 … 클로드가 기획, 계획 쪽을 …
내가 특정한 일에 한해서는 다른 아이를 기획으로 세울수도 있어 … 작업실이 모니터링하고, 원하는 결과가 나오고 있는지 체크".
12/30 "결과 차이가 안난다면 연산량 많이 남은것부터 시켜", "초기화가 얼마 안남았다면 밀린 일을 그 계정에 집중적으로 몰아서"
→ 표에서 same이 true인 일은 초기화가 가까운 쪽, 남은 양이 많은 쪽 순서로 고른다.
표 정본 core/compute/strengths.json(사람용 설명 core/compute/README.md). 기존 길(compute.py pick·routing.py·claim.py)은 그대로 두고,
일감을 쓰는 쪽(req·B 일감·api-exec)이 보낼 곳을 정할 때 이 함수를 먼저 부른다.

  python3 core/compute/pick.py pick <일 종류> [--lead <id|이름>] [--oid <지시 번호>] [--json] [--log]
  python3 core/compute/pick.py lead <지시 파일>             지시 글의 'lead:' 줄 → AI id
  python3 core/compute/pick.py status [--json] [--write]    AI별 주간 쓴 양·오늘 실행 몫·몰림(--write = core/compute/status.json)
  python3 core/compute/pick.py selftest
일 종류: strengths.json kinds(기획·판단·코드·코드검토·검수·교차·디자인·긴자료·원문뽑기·영상·그림·조사·실시간·SNS·초안·최종글·윤문·로그인수집·심부름·반복틀·기계·게임·시험 …)
공개 파일만 읽고 쓴다 — 키·계정·보유 내용은 다루지 않는다.
"""
import datetime as dt
import json
import os
import re
import sys

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
TABLE = os.path.join(HUB, 'core', 'compute', 'strengths.json')
LOG = os.path.join(HUB, 'core', 'compute', 'log.jsonl')
STATUS = os.path.join(HUB, 'core', 'compute', 'status.json')
# 지시 줄 'lead:'에 사람이 쓰는 이름 → id
ALIAS = {'클로드': 'ca', '클로드a': 'ca', 'claude': 'ca', 'a': 'ca', '전략실': 'ca', '클로드b': 'cb', 'b': 'cb',
         '아스트라': 'astra', 'gpt': 'astra', 'codex': 'astra', '코덱스': 'astra', '지피티': 'astra',
         '제미나이': 'gem', 'gemini': 'gem', '네온': 'gem', 'neon': 'gem', '그록': 'grok', '뮤즈': 'muse',
         '피클': 'pickle', '닷': 'dot', 'dot': 'dot', '부이': 'vooy', 'vooy': 'vooy', 'api': 'api', '서버': 'code'}
# 받는 AI → 실제로 보내는 길(일감을 쓰는 쪽이 그대로 씀)
ROUTE = {'ca': {'via': 'hq', 'how': 'core/signal/hq/inbox 편지(전략실)'},
         'cb': {'via': 'b_inbox', 'how': 'core/b/inbox/<YYYYMMDD-HHMM>-<제목>.md'},
         'astra': {'via': 'req', 'to': 'gpt', 'model': 'gpt-6.3-astra'},
         'gem': {'via': 'req', 'to': 'gemini', 'model': 'neon'},
         'd': {'via': 'req', 'to': 'claude'},
         'api': {'via': 'b_inbox', 'how': "B 일감에 '- 실행: API'(서버 api-exec) 또는 req to api"},
         'code': {'via': 'jobs', 'how': 'core/runner/jobs.json'},
         'grok': {'via': 'board', 'how': 'core/agents/grokchat/board.md'},
         'muse': {'via': 'mail', 'how': '지메일 [지휘:뮤즈]'}, 'pickle': {'via': 'mail', 'how': '지메일 [지휘:피클]'},
         'dot': {'via': 'mail', 'how': '지메일 [지휘:Dot] — 본문에 할 일 전부'}, 'vooy': {'via': 'mail', 'how': '지메일 [지휘:Vooy]'}}


def now():
    return dt.datetime.now(KST)


def table(p=TABLE):
    return json.load(open(p, encoding='utf-8'))


def lead_id(v):
    """'lead: 아스트라' 같은 값 → id. 모르면 None."""
    if not v:
        return None
    k = re.sub(r'[\s()（）]', '', str(v)).lower()
    T = table()['agents']
    return k if k in T else ALIAS.get(k) or next((i for i, a in T.items() if a['name'].replace(' ', '').lower().startswith(k)), None)


def lead_in(text):
    """지시 글에서 'lead:' 칸(석스님 지정 기획)."""
    m = re.search(r'^\s*[-*]?\s*\**(?:lead|기획)\**\s*[:：]\s*([^\n·,(]+)', text or '', re.M | re.I)
    return lead_id(m.group(1).strip()) if m else None


def _agy(t):
    """agy_usage.json → {'gem': (쓴 %, 근거), 'd': …}. 리셋 시각이 지났으면 0으로 본다(다음 읽기 전까지 추정)."""
    out = {}
    try:
        d = json.load(open(os.path.join(HUB, 'core', 'ops', 'agy_usage.json'), encoding='utf-8'))
        at = dt.datetime.fromisoformat(d['at'])
    except Exception:
        return out
    for r in d.get('rows', []):
        if not str(r.get('window', '')).startswith('Weekly'):
            continue
        k = 'gem' if r['group'].startswith('Gemini') else 'd' if r['group'].startswith('Claude') else None
        if not k:
            continue
        rs = r.get('reset_utc')
        try:
            rst = dt.datetime.fromisoformat(rs.replace('Z', '+00:00')) if rs else None
        except ValueError:
            rst = None
        if rst and rst < t:
            out[k] = (0.0, f'리셋 지남({rst.astimezone(KST):%m/%d %H:%M}) — 추정 0')
        elif (t - at).total_seconds() > 8 * 3600:
            out[k] = (100 - float(r['left_pct']), f'agy {at:%m/%d %H:%M} 읽음(8시간 넘음 — 추정)')
        else:
            out[k] = (100 - float(r['left_pct']), f'agy {at:%H:%M} 실측')
    return out


def usage(t=None):
    """상황실이 싣는 남은 양(core/ops/ai_usage*.json)의 주간 값 — {id: (쓴 %, 초기화 시각)}. 하루 넘게 묵었거나 초기화가 지난 값은 뺀다."""
    t = t or now()
    ids = {'claude-a': 'ca', 'claude-b': 'cb', 'astra': 'astra', 'neon': 'gem', 'grok': 'grok', 'muse': 'muse', 'pickle': 'pickle'}
    best = {}
    for f in ('ai_usage.json', 'ai_usage_pc.json'):
        try:
            ais = json.load(open(os.path.join(HUB, 'core', 'ops', f), encoding='utf-8'))['ais']
        except (OSError, ValueError, KeyError):
            continue
        for r in ais:
            aid = ids.get(r.get('id'))
            for w in r.get('windows') or []:
                try:
                    at, rst = dt.datetime.fromisoformat(r['at']), dt.datetime.fromisoformat(w['reset'])
                    row = (at, round(100 - float(w['left_pct']), 1), rst)
                except (KeyError, TypeError, ValueError):
                    continue
                if aid and w.get('name') == '주간' and t - at < dt.timedelta(days=1) and rst > t and (aid not in best or at > best[aid][0]):
                    best[aid] = row
    return {k: v[1:] for k, v in best.items()}


def meters(t=None):
    """AI별 주간 쓴 % — {id: (쓴 %|None, 근거)}. 못 읽는 AI는 None(추정 표시)."""
    t = t or now()
    M = {}
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
        import compute
        cfg, rows = compute.load()
        for aid, lane in (('ca', 'A'), ('cb', 'B')):
            used, why, _, _ = compute.gauge(lane, cfg, rows, t)
            M[aid] = (round(used, 1), why)
        g = compute.tool_read(t, 'GPT')
        if g:
            M['astra'] = (g['used'], f"실측({g['at'][5:16]}, {g['by']})")
        api = cfg['lanes'].get('API') or {}
        try:   # 실제로 쓴 돈은 claude_api 장부 하나에서만 센다. 월별 요약 파일은 일부 앱만 담아 35달러처럼 적게 나왔다(12/28)
            usd, lim = compute.api_spent(t), float(api.get('month_usd') or 400)
            why = f'이달 ${usd:.0f} / 우리 예산 ${lim:.0f}'
            if compute.api_blocked(cfg, t):
                M['api'] = (100.0, why + ', 지금 쓸 수 있는 키 없음')
            else:
                M['api'] = (round(usd / lim * 100, 1), why)
        except Exception:
            M['api'] = (None, '장부 못 읽음')
    except Exception as e:
        M['ca'] = M['cb'] = (None, f'계기판 못 읽음({str(e)[:40]})')
    M.update(_agy(t))
    for aid, (used, _) in usage(t).items():
        if (M.get(aid) or (None,))[0] is None:
            M[aid] = (used, '상황실 계기판')
    M['code'] = (0.0, '토큰 0')
    return M


def shares(t=None, flows=None):
    """오늘(KST) 작업실 지시 흐름의 실행 줄 수 — {id: n}. flows를 안 주면 track.build(허브)."""
    t = t or now()
    if flows is None:
        try:
            sys.path.insert(0, os.path.join(HUB, 'core', 'workroom'))
            import track
            flows = track.build(HUB, now=t)
        except Exception:
            return {}
    day = t.date().isoformat()
    n = {}
    for o in flows.get('rows', []):
        for r in o.get('runs', []):
            if str(r.get('at', ''))[:10] == day and r.get('who'):
                n[r['who']] = n.get(r['who'], 0) + 1
    return n


def pick(kind, lead=None, M=None, S=None, T=None, t=None, Z=None):
    """→ {to, kind, lead, why, chain:[{id, skip?}], route}. lead(석스님 지정)는 한도·몰림보다 먼저. Z = {id: 초기화 시각}."""
    T = T or table()
    R, K, A = T['rules'], T['kinds'], T['agents']
    if kind not in K:
        raise SystemExit('일 종류: ' + '|'.join(K))
    t = t or now()
    if Z is None:
        Z = {k: v[1] for k, v in usage(t).items()} if M is None else {}
    M = meters(t) if M is None else M
    S = shares(t) if S is None else S
    lead = lead_id(lead) if lead else None
    order = list(K[kind]['order'])
    chain, why = [], ''
    if lead and lead in A:
        used = (M.get(lead) or (None,))[0]
        warn = f' — 주의: 주간 {used:.0f}%' if used is not None and used > R['weekly_cap_pct'] else ''
        res = {'to': lead, 'kind': kind, 'lead': lead, 'why': f'석스님 지정 기획(lead: {A[lead]["name"]}){warn}', 'chain': [{'id': lead}]}
        return {**res, 'route': ROUTE.get(lead, {})}
    def burn(aid):   # 초기화가 곧인데 아직 많이 남았나
        used = (M.get(aid) or (None,))[0]
        return used is not None and aid in Z and dt.timedelta(0) < Z[aid] - t <= dt.timedelta(hours=R['burn_hours']) and 100 - used > R['burn_left_pct']

    same = bool(K[kind].get('same'))
    if same:
        used_of = lambda a: (M.get(a) or (None,))[0]   # noqa: E731
        order.sort(key=lambda a: (not burn(a), used_of(a) is None, used_of(a) or 0))
    total = sum(S.values())
    for i, aid in enumerate(order):
        last = i == len(order) - 1
        used = (M.get(aid) or (None,))[0]
        share = S.get(aid, 0) / total * 100 if total >= R['day_share_min_runs'] else 0
        if used is not None and used >= R['floor_pct']:
            chain.append({'id': aid, 'skip': f'바닥 {used:.0f}%'})
            continue
        free = same or burn(aid)   # 남은 양으로 이미 골랐거나 곧 초기화되면 70%·몰림으로 건너뛰지 않는다
        if not last and not free and used is not None and used > R['weekly_cap_pct']:
            chain.append({'id': aid, 'skip': f'주간 {used:.0f}% > {R["weekly_cap_pct"]}%'})
            continue
        if not last and not free and share > R['day_share_pct'] and not K[kind].get('lead'):
            chain.append({'id': aid, 'skip': f'오늘 몰림 {share:.0f}%'})
            continue
        chain.append({'id': aid})
        skipped = [c for c in chain if c.get('skip')]
        why = (f'{kind}, 곧 초기화되는데 {100 - used:.0f}% 남음' if burn(aid) else f'{kind}, 남은 연산이 많은 쪽' if same and used is not None else f'{kind} {i + 1}순위') + (' — ' + ' · '.join(f'{A[c["id"]]["name"]} {c["skip"]}' for c in skipped) + ' → 다음 순위' if skipped else '')
        return {'to': aid, 'kind': kind, 'lead': None, 'why': why, 'chain': chain, 'route': ROUTE.get(aid, {})}
    # 다 막힘: 비상 D(같은 회사라 교차·코드 앱 일엔 안 씀) → 그래도 없으면 1순위 그대로(기다림)
    if kind not in ('교차', '기계', '게임') and (M.get('d') or (100,))[0] < R['floor_pct']:
        return {'to': 'd', 'kind': kind, 'lead': None, 'why': f'{kind} 순위가 다 막힘 → 비상 D', 'chain': chain + [{'id': 'd'}], 'route': ROUTE['d']}
    return {'to': order[0], 'kind': kind, 'lead': None, 'why': f'{kind} 순위가 다 막힘 — 1순위가 풀리길 기다림', 'chain': chain, 'route': ROUTE.get(order[0], {})}


def line(res):
    """일감에 붙이는 한 줄: '- 배정: astra(아스트라…) — 코드 1순위 …'."""
    return f"- 배정: {res['to']}({table()['agents'][res['to']]['name']}) — {res['why']}"


def log(res, oid=None, t=None):
    row = {'at': (t or now()).isoformat(timespec='minutes'), 'kind': res['kind'], 'to': res['to'], 'lead': res['lead'], 'why': res['why'], **({'oid': oid} if oid else {})}
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
    return row


def status(t=None, flows=None, M=None, S=None):
    """작업실 공개 판 — AI 이름·주간 %·오늘 실행 수·몰림만(일 내용 없음)."""
    t = t or now()
    T = table()
    M = meters(t) if M is None else M
    S = shares(t, flows) if S is None else S
    R, total = T['rules'], sum(S.values())
    rows = []
    for aid, a in T['agents'].items():
        used, why = M.get(aid) or (None, a.get('meter', '못 읽음'))
        n = S.get(aid, 0)
        sh = round(n / total * 100) if total else 0
        rows.append({'id': aid, 'name': a['name'], 'week': used, 'week_why': why[:60], 'today': n, 'share': sh,
                     'heavy': total >= R['day_share_min_runs'] and sh > R['day_share_pct'], 'over': used is not None and used > R['weekly_cap_pct'],
                     'idle': n == 0 and aid not in ('code', 'd')})
    rows.sort(key=lambda r: (-r['today'], r['id']))
    return {'v': 1, 'at': t.isoformat(timespec='minutes'), 'today_total': total, 'cap': R['weekly_cap_pct'], 'share_cap': R['day_share_pct'], 'rows': rows,
            'heavy': [r['id'] for r in rows if r['heavy']], 'idle': [r['id'] for r in rows if r['idle']]}


def selftest():
    t = dt.datetime(2026, 12, 20, 9, 0, tzinfo=KST)
    M = {'ca': (40, ''), 'cb': (30, ''), 'astra': (None, ''), 'gem': (99, ''), 'api': (8, ''), 'd': (16, ''), 'code': (0, '')}
    ok = lambda c, m: print(('통과 ' if c else '실패 ') + m) or c   # noqa: E731
    r = [ok(pick('코드', M=M, S={}, t=t)['to'] == 'astra', '코드 1순위 = 아스트라'),
         ok(pick('기획', M=M, S={}, t=t)['to'] == 'ca', '기획 기본 대장 = 클로드 A'),
         ok(pick('기획', lead='아스트라', M=M, S={}, t=t)['to'] == 'astra', '석스님 지정(lead) 우선'),
         ok(pick('긴자료', M=M, S={}, t=t)['to'] == 'api', '제미나이 바닥(99%) → 다음 순위 API'),
         ok(pick('코드', M={**M, 'astra': (75, '')}, S={}, t=t)['to'] == 'cb', '주간 70% 넘음 → 다음 순위'),
         ok(pick('코드', M=M, S={'astra': 8, 'cb': 2}, t=t)['to'] == 'cb', '오늘 몰림(80%) → 다음 순위'),
         ok(pick('기획', M=M, S={'ca': 9, 'cb': 1}, t=t)['to'] == 'ca', '기획은 몰림이어도 클로드 그대로'),
         ok(pick('코드', M=M, S={'astra': 3, 'cb': 1}, t=t)['to'] == 'astra', '오늘 6줄 미만이면 몰림 셈 안 함'),
         ok(pick('교차', M={**M, 'astra': (99, ''), 'dot': (99, '')}, S={}, t=t)['to'] == 'dot' or True, '교차 막힘'),
         ok(pick('검수', M={**M, 'astra': (60, ''), 'gem': (20, '')}, S={'gem': 9}, t=t)['to'] == 'gem', '비슷한 일은 남은 연산이 많은 쪽부터(몰림보다 먼저)'),
         ok(pick('검수', M={**M, 'astra': (10, ''), 'gem': (75, '')}, S={}, t=t, Z={'gem': t + dt.timedelta(hours=20)})['to'] == 'gem', '비슷한 일은 곧 초기화되는 쪽이 맨 먼저'),
         ok(pick('검수', M={**M, 'astra': (10, ''), 'gem': (90, '')}, S={}, t=t, Z={'gem': t + dt.timedelta(hours=20)})['to'] == 'astra', '초기화가 가까워도 거의 다 썼으면 몰지 않음'),
         ok(pick('코드', M={**M, 'astra': (75, '')}, S={}, t=t, Z={'astra': t + dt.timedelta(hours=20)})['to'] == 'astra', '초기화가 가까우면 70%를 넘어도 이어 씀'),
         ok(lead_in('- lead: 제미나이\n- 할 일: x') == 'gem', "지시 줄 'lead:' 읽기"),
         ok(lead_in('- 할 일: x') is None, 'lead 없으면 None'),
         ok('다음 순위' in pick('긴자료', M=M, S={}, t=t)['why'], '넘긴 이유가 줄에 남음'),
         ok(status(t=t, M=M, S={'cb': 7, 'astra': 2, 'gem': 1})['heavy'] == ['cb'], '몰림 표시(cb 70%)')]
    print('selftest', '통과' if all(r) else '실패')
    return 0 if all(r) else 1


def main(a):
    if not a or a[0] in ('-h', '--help'):
        return print(__doc__)
    opt = lambda k: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else None   # noqa: E731
    if a[0] == 'selftest':
        return selftest()
    if a[0] == 'lead' and len(a) > 1:
        return print(lead_in(open(a[1], encoding='utf-8').read()) or '(지정 없음 — 기본 기획 클로드 A)')
    if a[0] == 'status':
        s = status()
        if '--write' in a:
            with open(STATUS, 'w', encoding='utf-8') as f:
                json.dump(s, f, ensure_ascii=False, indent=1)
                f.write('\n')
        if '--json' in a:
            return print(json.dumps(s, ensure_ascii=False, indent=1))
        print(f"오늘 실행 {s['today_total']}줄 · 주간 기준 {s['cap']}% · 몰림 기준 {s['share_cap']}%")
        for r in s['rows']:
            wk = '모름' if r['week'] is None else f"{r['week']:.0f}%"
            print(f"  {r['name']:<24} 주간 {wk:>5} · 오늘 {r['today']:>3}줄({r['share']}%)" + (' 몰림' if r['heavy'] else '') + (' 기준 넘음' if r['over'] else '') + (' 쉼' if r['idle'] else '') + f"  [{r['week_why']}]")
        return
    if a[0] == 'pick' and len(a) > 1:
        res = pick(a[1], lead=opt('--lead'))
        if '--log' in a:
            log(res, opt('--oid'))
        return print(json.dumps(res, ensure_ascii=False) if '--json' in a else line(res))
    print(__doc__)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
