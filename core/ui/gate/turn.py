#!/usr/bin/env python3
"""이번에 깃허브가 검사할 앱을 정한다. 집 PC가 같은 일을 하고 있으면 맡기고, 못 믿을 때는 깃허브가 한다.

석스님(2026-12-25 11:27): "이 컴이 켜 있으면 모든 처리 작업의 1순위는 이 자체 컴이야. 서버는 이 컴이 꺼 있을때만"
어느 쪽으로 틀려도 검사 없이 나가는 일은 없다. 배포기는 장부의 통과 표만 본다. 여기서 정하는 것은 누가 재느냐뿐이다.

앱마다 따로 정한다. 한 앱을 집에 맡겼다고 다른 앱까지 맡긴 것으로 치지 않는다(12/25 13:47 브리프를 재는 동안 노선도 새 판을 아무도 재지 않음).

쓰는 법: turn.py push|rescue|pull_request --ledger 폴더   (마지막 줄에 앱 이름 목록을 JSON으로 낸다)
        turn.py nudge   배포 작업이 끝날 때 부른다. 아무도 재지 않고 있는 앱이 있으면 화면 문을 깨운다
  push          집 PC가 켜져 있으면 선점(core/claims/gate-home-*.json)을 잡을 때까지 잠깐 기다려 보고 맡긴다
  rescue        집 PC가 맡았다가 꺼졌거나 끝까지 재지 못한 앱을 줍는다(15분마다, 또는 nudge가 깨울 때). 이미 끝까지 재서 막힌 판은 다시 재지 않는다
  pull_request  집 PC가 PR 끝 커밋에 'screen-gate/home' 상태를 남기면(core/home/gate_home.py run_pr) 그것을 따른다.
                집을 믿을 수 있으면 PR_WAIT_S까지 기다리고, 상태가 없거나 error면 깃허브가 잰다(12/25)

집 PC에 맡기는 조건(하나라도 어긋나면 깃허브가 한다)
  - 선점에 이 앱이 이 코드의 해시로 적혀 있다(또는 더 새 커밋의 판을 재고 있다)
  - 선점을 FRESH_MIN분 안에 새로 적었다. 재는 동안 6분마다 새로 적으므로, 그보다 오래됐으면 PC가 꺼진 것이다
  - 그 회차가 아직 끝나지 않았고, 시작한 지 15분(브리프는 30분)이 안 됐고, 이 앱이 든 줄(브리프, 그 밖)의 지난번 결과가 실패가 아니다
"""
import datetime as dt, json, os, subprocess, sys, time

import hold

FRESH_MIN, ALIVE_MIN, WAIT_S, BUSY_S, AGAIN_MIN = 15, 14, 180, 480, 60
LONG_MIN = {'brief': 30}     # 한 바퀴가 이보다 오래 걸리면 집이 느린 것이라 깃허브도 함께 잰다. 그 밖의 줄은 15분
KST = dt.timezone(dt.timedelta(hours=9))


def age(s):
    """몇 분 전인지. 못 읽으면 아주 오래된 것으로 본다."""
    try:
        t = dt.datetime.fromisoformat(s)
        return (dt.datetime.now(KST) - (t if t.tzinfo else t.replace(tzinfo=KST))).total_seconds() / 60
    except (TypeError, ValueError):
        return 1e9


def look(hub=hold.HUB):
    """지금 main에 적힌 집 PC의 선점, 지난 결과, 켜짐 기록. 이 작업이 받은 커밋이 아니라 새 main에서 읽는다."""
    git = lambda *a: subprocess.run(['git', *a], cwd=hub, capture_output=True, text=True, check=True, timeout=120).stdout
    git('fetch', '-q', '--depth', '1', 'origin', 'main')
    out = {}
    for k, d in dict(claims='core/claims', last='core/home/gate', alive='core/home/alive').items():
        out[k] = []
        for f in git('ls-tree', '--name-only', 'FETCH_HEAD', d + '/').split():
            if f.endswith('.json') and (k != 'claims' or f.split('/')[-1].startswith('gate-home-')):
                try:
                    out[k].append(json.loads(git('show', 'FETCH_HEAD:' + f)))
                except ValueError:
                    pass
    return out


def home(s, app, want, ct=0):
    """이 앱의 이 코드(해시 want, 커밋 시각 ct)를 누가 재나. ('맡김'|'바쁨'|'기다림'|'깃허브', 까닭)"""
    alive = {a.get('device') for a in s['alive'] if -5 < age(a.get('at')) < ALIVE_MIN and a.get('rank') == 1 and not a.get('paused')}
    held = [c for c in s['claims'] if str(c.get('by', '')).startswith('home-') and c.get('apps') and age(c.get('until')) < 0 and age(c.get('at')) < FRESH_MIN]
    who = alive | {c['by'] for c in held}
    why = '집 PC가 꺼져 있음'
    for w in sorted(who):
        r = next((r for r in s['last'] if r.get('by') == w and app in r.get('lane_apps', [])), None)
        if not r or not (r.get('ok') or r.get('ok') is None and r.get('done')):
            why = f"{w}가 {app}이 든 줄을 끝까지 재지 못함: {(r or {}).get('why', '결과 없음')[:80]}"
            continue
        mine = [c for c in held if c['by'] == w and app in LANE(c, r) and not (r.get('end') and r.get('run') == c.get('run'))]
        slow = LONG_MIN.get(r.get('lane'), 15)
        if any(took(c) > slow for c in mine):
            why = f'{w}가 {slow}분 넘게 재고 있어 깃허브도 잼'
            continue
        for c in mine:
            if c['apps'].get(app) == want or app in c['apps'] and ct and c.get('ct', 0) > ct:
                return '맡김', f"{w}가 {c.get('at')}부터 {app}을 재는 중"
        if mine:
            return '바쁨', f'{w}가 같은 줄의 다른 판을 재는 중'
        if w in alive:
            return '기다림', f'{w}가 켜져 있고 아직 잡지 않음'
    return '깃허브', why


def took(c):
    """이 회차가 시작한 지 몇 분. run은 '<커밋>-<시작 초>'다."""
    n = str(c.get('run', '')).rpartition('-')[2]
    return (time.time() - int(n)) / 60 if n.isdigit() else 0


def LANE(c, r):
    """선점 c가 결과 r과 같은 줄이면 그 줄의 앱들."""
    return r.get('lane_apps', []) if c.get('lane') == r.get('lane') else []


def need(led, root=hold.HUB, rescue=False):
    out = []
    for a in hold.UNITS:
        if hold.passed(led, root, a):
            continue
        r = hold.load(os.path.join(led, 'last', f'{a}.json'), {})
        if rescue and r.get('hash') == hold.code_hash(root, a) and (r.get('ended') or r.get('where') == 'actions' and age(r.get('at')) < AGAIN_MIN):
            continue
        out.append(a)
    return out


PR_CTX, PR_WAIT_S, PR_BUSY_S = 'screen-gate/home', 420, 780     # 집이 '재는 중'이라고 적었으면 브리프까지 끝날 만큼 더 기다린다


def pr_status(sha):
    """집 PC가 남긴 PR 검사 상태 (state, 설명) 또는 None."""
    import urllib.request
    tok, repo = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN'), os.environ.get('GITHUB_REPOSITORY')
    if not (tok and repo and sha):
        return None
    req = urllib.request.Request(f'https://api.github.com/repos/{repo}/commits/{sha}/statuses?per_page=50',
                                 headers={'Authorization': f'Bearer {tok}', 'Accept': 'application/vnd.github+json'})
    for st in json.load(urllib.request.urlopen(req, timeout=30)):   # 새것부터
        if st.get('context') == PR_CTX:
            return st['state'], st.get('description') or ''
    return None


def pr_turn(apps):
    """(앱 목록, 끝 코드) — 집 결과를 따르거나 깃허브가 잼."""
    sha, t0 = os.environ.get('PR_SHA', ''), time.time()
    while True:
        try:
            r = pr_status(sha)
        except Exception as e:  # noqa: BLE001
            print(f'깃허브: 집 PC 상태를 못 읽음({type(e).__name__})')
            return apps, 0
        if r and r[0] == 'success':
            print(f'집 PC가 잼: {r[1]}')
            return [], 0
        if r and r[0] == 'failure':
            print(f'집 PC가 잼: {r[1]} — 이 PR은 화면 문을 통과하지 못함(자세한 그림은 집 PC 결과, 다시 재려면 커밋을 더 올림)')
            return [], 1
        if r and r[0] == 'error':
            print(f'깃허브: {r[1]}')
            return apps, 0
        try:
            s = look()
            turn, why = next((t for t in (home(s, a, '') for a in apps) if t[0] == '깃허브'), ('기다림', ''))
        except (subprocess.SubprocessError, OSError) as e:
            turn, why = '깃허브', f'집 PC 기록을 못 읽음: {type(e).__name__}'
        if turn == '깃허브' or time.time() - t0 > (cap := PR_BUSY_S if r and r[0] == 'pending' else PR_WAIT_S):
            print(f'깃허브: {why if turn == "깃허브" else f"집 PC가 {cap // 60}분 안에 결과를 남기지 않음"}')
            return apps, 0
        time.sleep(30)


def who_measures(led, rescue):
    """깃허브가 잴 앱. 집이 잡을 때까지 WAIT_S(같은 줄이 바쁘면 BUSY_S) 기다리고, 그래도 안 잡으면 깃허브가 한다."""
    t0, ct = time.time(), hold.when()
    while True:
        apps = need(led, hold.HUB, rescue=rescue or time.time() - t0 > 15)      # 기다리는 사이 집이 끝까지 재서 막은 판은 다시 재지 않는다
        if not apps:
            return []
        try:
            s = look()
            T = {a: home(s, a, hold.code_hash(hold.HUB, a), ct) for a in apps}
        except (subprocess.SubprocessError, OSError) as e:
            T = {a: ('깃허브', f'집 PC 기록을 못 읽음: {type(e).__name__}') for a in apps}
        gone = time.time() - t0
        if not any(t == '기다림' and gone < WAIT_S or t == '바쁨' and gone < BUSY_S for t, _ in T.values()):
            for a, (t, why) in T.items():
                print(f"{a} {'맡김' if t == '맡김' else '깃허브'}: {why}")
            return [a for a in apps if T[a][0] != '맡김']
        time.sleep(20)
        if os.path.isdir(os.path.join(led, '.git')):   # 기다리는 사이 통과한 앱은 뺀다
            for x in (['fetch', '-q', '--depth', '1', 'origin', hold.BRANCH], ['reset', '-q', '--hard', 'FETCH_HEAD']):
                if subprocess.run(['git', '-C', led, *x], capture_output=True, timeout=120).returncode:
                    break


def nudge():
    """통과 표가 없는데 집도 깃허브도 재지 않는 앱이 있으면 화면 문(rescue)을 깨운다.
    깃허브 예약(15분 줍기)은 낮에 몇 시간씩 빠지므로, 늘 도는 배포 작업이 대신 살핀다. 깨어난 쪽이 집을 한 번 더 기다려 보고 잰다."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        led = hold.fetch(os.path.join(d, 'led'))
        apps = need(led, rescue=True)
        s = look() if apps else None
        apps = [a for a in apps if home(s, a, hold.code_hash(hold.HUB, a), hold.when())[0] != '맡김']
    if not apps:
        return print('화면 문: 기다리는 앱마다 재는 곳이 있음')
    gh = lambda *a: subprocess.run(['gh', 'api', *a], capture_output=True, text=True, check=True, timeout=60).stdout
    W = f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/screen-gate.yml"
    if any(r['status'] != 'completed' and r['event'] != 'pull_request' for r in json.loads(gh(f'{W}/runs?per_page=40'))['workflow_runs']):
        return print('화면 문: 이미 도는 중이거나 차례를 기다림', apps)
    gh('-X', 'POST', f'{W}/dispatches', '-f', 'ref=main', '-f', 'inputs[rescue]=yes')
    print('화면 문을 깨움', apps)


def main():
    ev = sys.argv[1]
    if ev == 'nudge':
        return nudge()
    led = sys.argv[sys.argv.index('--ledger') + 1]
    if ev == 'pull_request':
        apps, code = need(led), 0
        if apps:
            apps, code = pr_turn(apps)
        print(json.dumps(apps))
        sys.exit(code)
    print(json.dumps(who_measures(led, ev == 'rescue')))


if __name__ == '__main__':
    main()
