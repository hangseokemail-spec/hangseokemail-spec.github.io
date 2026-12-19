#!/usr/bin/env python3
"""seoks.app 배포 3중 길 — 1순위 GitHub Actions, 2순위 AWS 서버, 3순위 집 PC (2026-12-20 석스님 "어디 하나 막히면 다른쪽이 뚫어주지").

모든 길이 같은 꼬리표 seoks.app/deploy-stamp.json(배포된 저장소별 커밋, deploy_cf.py가 씀)을 본다.
지금 저장소 커밋과 꼬리표가 다르면 '아직 안 나간 것'. 앞 순위가 grace분 안에 못 내보내면 그 다음 순위가 내보낸다.

쓰는 법:
  python3 core/tools/deploy_standby.py due --tier server --grace 25 --state DIR [--cur-out F]   # 끝 코드 0 = 건너뜀(이미 나갔거나 앞 순위 기다림), 1 = 지금 배포
  python3 core/tools/deploy_standby.py kick                                       # Actions에 repository_dispatch(deploy-site) 한 번 — 가벼움
  python3 core/tools/deploy_standby.py status                                     # 지금 커밋·꼬리표 비교만 출력
토큰: GITHUB_TOKEN 또는 GH_TOKEN 또는 SRC_TOKEN(값은 출력하지 않음). 없으면 git이 가진 인증을 그대로 쓴다.
"""
import datetime as dt, hashlib, json, os, subprocess, sys, time, urllib.request

OWNER = 'hangseokemail-spec'
HUB = 'hangseokemail-spec.github.io'
# deploy-site.yml·deploy_cf.py stamp()와 같은 목록·같은 키
SPECS = [(HUB, 'main'), ('news', 'HEAD'), ('seoks', 'HEAD'), ('top100', 'HEAD'), ('top100', 'data'), ('guru13f', 'HEAD'), ('nova', 'HEAD'),
         ('bioinfo-manual', 'HEAD'), ('ai-manual', 'HEAD'), ('gyeol', 'HEAD'), ('omok', 'HEAD'), (HUB, 'stock-kr')]
STAMP_URL = 'https://seoks.app/deploy-stamp.json'
KST = dt.timezone(dt.timedelta(hours=9))
UA = 'Mozilla/5.0 (seoks deploy-standby)'


def token():
    return os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN') or os.environ.get('SRC_TOKEN') or ''


def current():
    tok, out = token(), {}
    for r, b in SPECS:
        url = f'https://x-access-token:{tok}@github.com/{OWNER}/{r}.git' if tok else f'https://github.com/{OWNER}/{r}.git'
        ref = 'HEAD' if b == 'HEAD' else f'refs/heads/{b}'
        try:
            p = subprocess.run(['git', 'ls-remote', url, ref], capture_output=True, text=True, timeout=30)
            sha = (p.stdout.split() or ['?'])[0][:12]
        except Exception:
            sha = '?'
        out[f'{r}@{b}'] = sha
    return out


def stamp():
    try:
        req = urllib.request.Request(f'{STAMP_URL}?t={int(time.time())}', headers={'User-Agent': UA, 'Cache-Control': 'no-cache'})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode())
    except Exception:
        return {}


HUB_GAP_MIN = 30   # 허브는 자료·편지 커밋이 몇 분마다 쌓인다 — 화면 푸시는 Actions push가 바로 내보내므로, 살피기에서는 꼬리표가 30분 넘었을 때만 허브 차이를 본다(서버 옛 '자료는 30분에 한 번'과 같음)


def stamp_age(st):
    try:
        return (dt.datetime.now(KST) - dt.datetime.fromisoformat(st['at'])).total_seconds() / 60
    except Exception:
        return 1e9


def same(cur, st, gap=HUB_GAP_MIN):
    src = st.get('src') or {}
    # 못 읽은 저장소('?')는 비교에서 뺀다 — 읽기 실패로 괜히 배포하지 않게
    young = stamp_age(st) < gap
    keys = [k for k, v in cur.items() if v != '?' and not (young and k == f'{HUB}@main')]
    return bool(keys) and all(src.get(k) == cur[k] for k in keys)


def due(a):
    tier = a[a.index('--tier') + 1] if '--tier' in a else 'server'
    grace = float(a[a.index('--grace') + 1]) if '--grace' in a else 25
    sdir = a[a.index('--state') + 1] if '--state' in a else '.'
    os.makedirs(sdir, exist_ok=True)
    sf = os.path.join(sdir, f'deploy_standby_{tier}.json')
    cur, st = current(), stamp()
    if '--cur-out' in a:
        json.dump(cur, open(a[a.index('--cur-out') + 1], 'w'))
    now = dt.datetime.now(KST)
    # 12/20 07:55 B: Actions에 Cloudflare 비밀값이 아직 없어 '성공'으로 끝나면서 한 번도 안 내보냄 — 1순위가 실제로 내보낸 꼬리표를 볼 때까지는 서버가 기다리지 않는다
    okf = os.path.join(sdir, 'deploy_actions_ok.json')
    if st.get('by') == 'actions':
        json.dump({'at': st.get('at')}, open(okf, 'w'))
    if tier == 'server':
        try:
            t_ok = dt.datetime.fromisoformat(json.load(open(okf))['at'])
            alive = (now - t_ok).total_seconds() < 24 * 3600
        except Exception:
            alive = False
        if not alive:
            grace = 0
    if same(cur, st, HUB_GAP_MIN if tier != 'server' or alive else 25):   # 1순위가 죽어 있어도 허브 변화는 25분에 한 번 — 8분으로 두니 CPU 바닥인 서버에서 배포가 작은 자리를 계속 쥐어 다른 작업이 1시간 섬(12/20 08:26)
        try:
            os.remove(sf)
        except OSError:
            pass
        print(f'이미 나감({st.get("by")} {st.get("at")}) — 건너뜀')
        return 0
    key = hashlib.sha1(json.dumps(cur, sort_keys=True).encode()).hexdigest()[:12]
    try:
        s = json.load(open(sf))
    except Exception:
        s = {}
    if s.get('first') is None:   # 처음 본 '안 나간 변화' 시각 — 새 커밋이 와도 처음 시각은 그대로(계속 밀리면 앞 순위가 막힌 것)
        s = {'first': now.isoformat(timespec='seconds')}
    s['key'], s['seen'] = key, now.isoformat(timespec='seconds')
    json.dump(s, open(sf, 'w'))
    wait = (now - dt.datetime.fromisoformat(s['first'])).total_seconds() / 60
    if wait < grace:
        print(f'안 나간 변화 {wait:.0f}분째 — 앞 순위를 {grace:.0f}분까지 기다림(꼬리표 {st.get("by")} {st.get("at")})')
        return 0
    print(f'안 나간 변화 {wait:.0f}분째(기다림 {grace:.0f}분 넘김) — {tier}가 배포')
    return 1


def kick():
    tok = token()
    if not tok:
        print('토큰 없음 — 깨우기 못 함'); return 1
    req = urllib.request.Request(f'https://api.github.com/repos/{OWNER}/{HUB}/dispatches', method='POST',
                                 data=json.dumps({'event_type': 'deploy-site'}).encode(),
                                 headers={'Authorization': 'Bearer ' + tok, 'Accept': 'application/vnd.github+json', 'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            print(f'Actions 깨움 HTTP {r.status}'); return 0
    except urllib.error.HTTPError as e:
        print(f'Actions 깨우기 실패 HTTP {e.code}'); return 1
    except Exception as e:
        print(f'Actions 깨우기 실패 {type(e).__name__}'); return 1


def main(a):
    if not a or a[0] not in ('due', 'kick', 'status'):
        print(__doc__); return 2
    if a[0] == 'due':
        return due(a[1:])
    if a[0] == 'kick':
        return kick()
    cur, st = current(), stamp()
    print(json.dumps({'same': same(cur, st), 'now': cur, 'stamp': st}, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    import urllib.error  # noqa
    sys.exit(main(sys.argv[1:]))
