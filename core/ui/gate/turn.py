#!/usr/bin/env python3
"""이번에 깃허브가 검사할 앱을 정한다. 집 PC가 같은 일을 하고 있으면 맡기고, 못 믿을 때는 깃허브가 한다.

석스님(2026-12-25 11:27): "이 컴이 켜 있으면 모든 처리 작업의 1순위는 이 자체 컴이야. 서버는 이 컴이 꺼 있을때만"
어느 쪽으로 틀려도 검사 없이 나가는 일은 없다. 배포기는 장부의 통과 표만 본다. 여기서 정하는 것은 누가 재느냐뿐이다.

쓰는 법: turn.py push|rescue|pull_request --ledger 폴더   (마지막 줄에 앱 이름 목록을 JSON으로 낸다)
  push          집 PC가 켜져 있으면 선점(core/claims/gate-home-*.json)을 잡을 때까지 잠깐 기다려 보고 맡긴다
  rescue        15분마다. 집 PC가 맡았다가 꺼졌거나 끝까지 재지 못한 앱을 줍는다. 이미 끝까지 재서 막힌 판은 다시 재지 않는다
  pull_request  집 PC가 PR 끝 커밋에 'screen-gate/home' 상태를 남기면(core/home/gate_home.py run_pr) 그것을 따른다.
                집을 믿을 수 있으면 PR_WAIT_S까지 기다리고, 상태가 없거나 error면 깃허브가 잰다(12/25)

집 PC를 믿는 조건(하나라도 어긋나면 깃허브가 한다)
  - 25분 안에 잡은 선점이 있다. 선점의 원래 시한은 50분이지만 PC가 꺼져도 그대로 남는다
  - 풀지 않은 선점이 하나뿐이다. 집은 한 번에 하나만 재므로 둘이 남아 있으면 앞의 것은 중간에 죽은 것이다
  - 지난번 결과(core/home/gate/<기기>.json)가 실패가 아니다. 한 번도 끝까지 재지 못한 PC에는 맡기지 않는다
"""
import datetime as dt, json, os, subprocess, sys, time

import hold

FRESH_MIN, ALIVE_MIN, WAIT_S, AGAIN_MIN = 25, 14, 180, 60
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


def home(s):
    """('맡김'|'기다림'|'깃허브', 까닭)"""
    alive = {a.get('device') for a in s['alive'] if -5 < age(a.get('at')) < ALIVE_MIN and a.get('rank') == 1 and not a.get('paused')}
    held = [c for c in s['claims'] if str(c.get('by', '')).startswith('home-') and age(c.get('until')) < 0]
    who = {c['by'] for c in held} or alive
    if not who:
        return '깃허브', '집 PC가 꺼져 있음'
    last = {r.get('by'): r for r in s['last']}
    for w in sorted(who):
        mine = [c for c in held if c['by'] == w]
        r = last.get(w)
        if not r or r.get('ok') is False or not (r.get('ok') or r.get('done')):
            why = f"{w}가 아직 끝까지 재지 못함: {(r or {}).get('why', '결과 없음')[:80]}"
        elif mine and str(r.get('sha', ''))[:8] == str(mine[0].get('key', '')).split('-')[-1] and (r.get('end') or r.get('deploy') is not None and set(r.get('done') or []) >= set(r.get('apps') or [1])):
            why = f'{w}의 {mine[0].get("key")} 회차는 이미 끝남(선점만 남음)'   # 12/25 13:47 풀기가 실패해 14:20까지 '맡김'으로 막힘
        elif len(mine) > 1:
            why = f'{w}의 풀리지 않은 선점이 {len(mine)}개라 중간에 죽은 것으로 봄'
        elif mine and age(mine[0].get('at')) > FRESH_MIN:
            why = f'{w}가 잡은 지 {FRESH_MIN}분이 넘음'
        elif mine:
            return '맡김', f"{w}가 {mine[0].get('at')}부터 재는 중"
        else:
            return '기다림', f'{w}가 켜져 있고 아직 잡지 않음'
    return '깃허브', why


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


PR_CTX, PR_WAIT_S = 'screen-gate/home', 420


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
            turn, why = home(look())
        except (subprocess.SubprocessError, OSError) as e:
            turn, why = '깃허브', f'집 PC 기록을 못 읽음: {type(e).__name__}'
        if turn == '깃허브' or time.time() - t0 > PR_WAIT_S:
            print(f'깃허브: {why if turn == "깃허브" else f"집 PC가 {PR_WAIT_S // 60}분 안에 결과를 남기지 않음"}')
            return apps, 0
        time.sleep(30)


def main():
    ev, led = sys.argv[1], sys.argv[sys.argv.index('--ledger') + 1]
    apps = need(led, rescue=ev == 'rescue')
    if apps and ev == 'pull_request':
        apps, code = pr_turn(apps)
        print(json.dumps(apps))
        sys.exit(code)
    if apps and ev != 'pull_request':
        t0 = time.time()
        while True:
            try:
                turn, why = home(look())
            except (subprocess.SubprocessError, OSError) as e:
                turn, why = '깃허브', f'집 PC 기록을 못 읽음: {type(e).__name__}'
            if turn != '기다림' or ev == 'rescue' or time.time() - t0 > WAIT_S:
                break
            time.sleep(20)
        print(f'{turn}: {why}')
        if turn == '맡김':
            apps = []
        elif time.time() - t0 > 20 and os.path.isdir(os.path.join(led, '.git')):   # 기다리는 사이 통과한 앱은 뺀다
            g = lambda *a: subprocess.run(['git', '-C', led, *a], capture_output=True, timeout=120).returncode == 0
            if g('fetch', '-q', '--depth', '1', 'origin', hold.BRANCH) and g('reset', '-q', '--hard', 'FETCH_HEAD'):
                apps = need(led, rescue=ev == 'rescue')
    print(json.dumps(apps))


if __name__ == '__main__':
    main()
