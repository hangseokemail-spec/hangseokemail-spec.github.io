#!/usr/bin/env python3
"""시세·지표 풀을 켜진 PC로 맞추기(12/25 석스님 11:07 "켜져 있을때는 그걸 최대한 먼저 활용해").

서버 디스크의 자료 풀($RUNNER_ROOT/data, 약 600MB·9천 파일)을 비공개 장부 저장소(seoks-ledger)의 릴리스 'pool' 첨부로 주고받는다.
git 기록이 불지 않고 서버 설정도 바꾸지 않는다. 풀에는 비공개 사건이 섞여 있어 공개 허브에는 올리지 않는다.

  서버 pack:  python3 core/home/pool_sync.py pack --root "$RUNNER_ROOT" [--full]
      · 하루 첫 회차나 --full이면 전체 묶음 pool-full-<날짜>.tgz, 그 밖엔 지난 묶음 뒤 바뀐 파일만 pool-d-<시각>.tgz
      · 첨부 pool-index.json: {at, full:{name,sha,at}, deltas:[{name,sha,at}]} — 첨부마다 sha256
      · 전체 묶음을 새로 올리면 그 전 묶음·바뀐 파일 묶음은 지운다
  PC pull:    python3 core/home/pool_sync.py pull --dest <폴더>   (worker.py가 10분마다, 공개 전용 PC는 안 받음)
      · 지문이 다르거나 묶음이 30분 넘게 묵었으면 state.json ok=false → 풀을 읽는 작업은 잡지 않음(plan.take)
  상태:       python3 core/home/pool_sync.py state --dest <폴더>
"""
import datetime as dt, hashlib, io, json, os, subprocess, sys, tarfile, tempfile, time, urllib.error, urllib.request

OWNER, REPO, TAG = 'hangseokemail-spec', 'seoks-ledger', os.environ.get('POOL_TAG', 'pool')
API = f'https://api.github.com/repos/{OWNER}/{REPO}'
UP = f'https://uploads.github.com/repos/{OWNER}/{REPO}'
KST = dt.timezone(dt.timedelta(hours=9))
STALE_MIN = 30
SKIP_DIRS = {'intraday', 'tmp', '.git'}


def now():
    return dt.datetime.now(KST)


def token():
    t = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    if t:
        return t
    try:   # PC: 깃 로그인(윈도우 자격 증명)에서 — 값은 화면·파일에 쓰지 않음
        r = subprocess.run(['git', 'credential', 'fill'], input='protocol=https\nhost=github.com\n\n', capture_output=True, text=True, timeout=30,
                           env=dict(os.environ, GIT_TERMINAL_PROMPT='0'))
        for line in r.stdout.splitlines():
            if line.startswith('password='):
                return line[9:]
    except Exception:  # noqa: BLE001
        pass
    return None


def call(url, method='GET', data=None, ctype='application/json', accept='application/vnd.github+json', tries=4):
    h = {'Authorization': f'Bearer {token()}', 'Accept': accept, 'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'seoks-pool'}
    if data is not None:
        h['Content-Type'] = ctype
    if isinstance(data, str):   # 파일 경로 — 메모리에 다 올리지 않고 흘려 보냄
        h['Content-Length'] = str(os.path.getsize(data))
    for i in range(tries):
        body = open(data, 'rb') if isinstance(data, str) else data
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=h, method=method), timeout=600) as r:
                b = r.read()
                return json.loads(b) if accept.endswith('json') and b else b
        except urllib.error.HTTPError as e:
            if e.code in (404, 422) or i == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == tries - 1:
                raise
        time.sleep(3 * (i + 1))


def release():
    try:
        return call(f'{API}/releases/tags/{TAG}')
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
    return call(f'{API}/releases', 'POST', json.dumps({'tag_name': TAG, 'name': '자료 풀 묶음(서버 → PC)', 'prerelease': True,
                                                       'body': 'core/home/pool_sync.py가 씀. 손으로 고치지 않음.'}).encode())


def assets(rel):
    return {a['name']: a for a in call(f"{API}/releases/{rel['id']}/assets?per_page=100")}


def upload(rel, name, data, ctype='application/gzip'):
    old = assets(rel).get(name)
    if old:
        call(f"{API}/releases/assets/{old['id']}", 'DELETE', accept='*/*')
    return call(f"{UP}/releases/{rel['id']}/assets?name={name}", 'POST', data, ctype)


def get_asset(a):
    return call(f"{API}/releases/assets/{a['id']}", accept='application/octet-stream')


def sha(b):
    if isinstance(b, str):
        h = hashlib.sha256()
        with open(b, 'rb') as f:
            for c in iter(lambda: f.read(1 << 20), b''):
                h.update(c)
        return h.hexdigest()
    return hashlib.sha256(b).hexdigest()


def tgz(base, since=None):
    """묶음을 임시 파일로 — (경로, 파일 수)."""
    fd, out = tempfile.mkstemp(suffix='.tgz')
    os.close(fd)
    n = 0
    with tarfile.open(out, mode='w:gz', compresslevel=6) as tf:
        for d, ds, fs in os.walk(base):
            ds[:] = [x for x in ds if x not in SKIP_DIRS]
            for f in fs:
                p = os.path.join(d, f)
                try:
                    if since is None or os.path.getmtime(p) > since:
                        tf.add(p, arcname=os.path.relpath(p, base))
                        n += 1
                except OSError:
                    pass
    return out, n


def pack(root, full=False, delta=False):
    base = os.path.join(root, 'data')
    st_p = os.path.join(root, 'state', 'pool_pack.json')
    st = json.load(open(st_p)) if os.path.exists(st_p) else {}
    t0, t_start, rel = now(), time.time(), release()
    A = assets(rel)
    idx = json.loads(get_asset(A['pool-index.json'])) if 'pool-index.json' in A else {}
    if delta and (not idx.get('full') or not st.get('t')):
        print('전체 묶음이 아직 없음 — 전체 회차(pool-pack-full)를 기다림')
        return 0
    full = full or (not delta and (not idx.get('full') or idx['full']['at'][:10] != t0.date().isoformat() or not st.get('t')))
    since = None if full else st['t'] - 5
    data, n = tgz(base, since)
    if not full and n == 0:
        os.remove(data)
        idx['at'] = t0.isoformat(timespec='seconds')   # 바뀐 것이 없어도 '지금까지 맞음'을 알림 — PC가 묵었다고 보지 않게
        upload(rel, 'pool-index.json', json.dumps(idx, ensure_ascii=False, indent=1).encode(), 'application/json')
        print('바뀐 파일 없음 — 묶음 시각만 고침')
        return 0
    name = f"pool-{'full' if full else 'd'}-{t0:%Y%m%d%H%M}.tgz"
    upload(rel, name, data)
    ent = {'name': name, 'sha': sha(data), 'at': t0.isoformat(timespec='seconds'), 'files': n, 'bytes': os.path.getsize(data)}
    os.remove(data)
    if full:
        drop = [k for k in A if k.startswith('pool-') and k.endswith('.tgz') and k != name]
        idx = {'full': ent, 'deltas': []}
    else:
        drop = []
        idx.setdefault('deltas', []).append(ent)
    idx['at'] = ent['at']
    upload(rel, 'pool-index.json', json.dumps(idx, ensure_ascii=False, indent=1).encode(), 'application/json')
    for k in drop:
        call(f"{API}/releases/assets/{A[k]['id']}", 'DELETE', accept='*/*')
    os.makedirs(os.path.dirname(st_p), exist_ok=True)
    json.dump({'t': t_start, 'last': ent}, open(st_p, 'w'))
    print(f"{'전체' if full else '바뀐 것'} {n}개 {ent['bytes'] // 1024}KB 올림 · 지운 옛 묶음 {len(drop)}")
    return 0


def safe_extract(data, dest):
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as tf:
        for m in tf.getmembers():
            p = os.path.realpath(os.path.join(dest, m.name))
            if not p.startswith(os.path.realpath(dest) + os.sep) or not (m.isfile() or m.isdir()):
                raise RuntimeError(f'묶음 안 경로가 이상함: {m.name}')
        tf.extractall(dest)


def state(dest):
    try:
        s = json.load(open(os.path.join(dest, '.pool_state.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return {'ok': False, 'why': '아직 안 받음'}
    try:
        age = (now() - dt.datetime.fromisoformat(s['index_at'])).total_seconds() / 60
    except (KeyError, ValueError, TypeError):
        age = 1e9
    if s.get('ok') and age > STALE_MIN:
        s.update(ok=False, why=f'서버 묶음이 {age:.0f}분 묵음')
    return s


def pull(dest):
    os.makedirs(dest, exist_ok=True)
    sp = os.path.join(dest, '.pool_state.json')
    old = state(dest)
    s = {'at': now().isoformat(timespec='seconds'), 'ok': False}
    try:
        rel = call(f'{API}/releases/tags/{TAG}')
        A = assets(rel)
        idx = json.loads(get_asset(A['pool-index.json']))
        todo = []
        if old.get('full') != idx['full']['name']:
            todo.append(idx['full'])
            done = set()
        else:
            done = set(old.get('applied') or [])
        todo += [d for d in idx.get('deltas', []) if d['name'] not in done]
        applied = [] if todo and todo[0] is idx['full'] else list(done)
        for e in todo:
            b = get_asset(A[e['name']])
            if sha(b) != e['sha']:
                raise RuntimeError(f"{e['name']} 지문이 다름")
            safe_extract(b, dest)
            applied.append(e['name'])
        s.update(ok=True, full=idx['full']['name'], applied=applied, index_at=idx['at'], got=len(todo))
    except Exception as e:  # noqa: BLE001
        s.update(why=f'{type(e).__name__}: {str(e)[:200]}', full=old.get('full'), applied=old.get('applied'), index_at=old.get('index_at'))
    json.dump(s, open(sp, 'w', encoding='utf-8'), ensure_ascii=False)
    return s


PW_CDN = 'https://cdn.playwright.dev/dbazure/download/playwright'


def pw_mirror(ver, engines=('webkit', 'chromium'), plat='win64'):
    """playwright 공식 CDN에서 윈도우 엔진 묶음을 받아 릴리스 첨부 pw-<엔진>-<판>-<플랫폼>.zip으로 올림(12/25 집 회선이 MS CDN에서 10분 넘게 끊김).
    PC(gate_home.ensure_pw)는 공식 길이 막힐 때만 이 첨부를 sha256로 확인한 뒤 PLAYWRIGHT_DOWNLOAD_HOST로 씀 — 내용은 공식 파일 그대로."""
    bj = json.loads(urllib.request.urlopen(urllib.request.Request(f'https://cdn.jsdelivr.net/npm/playwright-core@{ver}/browsers.json',
                                                                  headers={'User-Agent': 'seoks-pool'}), timeout=60).read())
    revs = {b['name']: b['revision'] for b in bj['browsers']}
    want = []
    for e in engines:
        if e == 'chromium':
            want += [('chromium', revs['chromium'], f'chromium-{plat}.zip'), ('chromium', revs['chromium'], f'chromium-headless-shell-{plat}.zip')]
        else:
            want.append((e, revs[e], f'{e}-{plat}.zip'))
    if 'winldd' in revs:
        want.append(('winldd', revs['winldd'], f'winldd-{plat}.zip'))
    rel = release()
    have = assets(rel)
    out = []
    for eng, rev, fn in want:
        name = f'pw-{eng}-{rev}-{fn.replace(eng + "-", "", 1) if fn.startswith(eng + "-") else fn}'
        if name in have and name + '.sha256' in have:
            out.append({'name': name, 'have': True})
            continue
        fd, tmp = tempfile.mkstemp(suffix='.zip')
        os.close(fd)
        try:
            with urllib.request.urlopen(urllib.request.Request(f'{PW_CDN}/builds/{eng}/{rev}/{fn}', headers={'User-Agent': 'seoks-pool'}), timeout=900) as r, open(tmp, 'wb') as f:
                while True:
                    c = r.read(1 << 20)
                    if not c:
                        break
                    f.write(c)
            h = sha(tmp)
            upload(rel, name, tmp, 'application/zip')
            upload(rel, name + '.sha256', json.dumps({'sha': h, 'path': f'builds/{eng}/{rev}/{fn}', 'ver': ver}).encode(), 'application/json')
            out.append({'name': name, 'mb': round(os.path.getsize(tmp) / 1e6, 1), 'sha': h[:12]})
        except urllib.error.HTTPError as e:
            out.append({'name': name, 'skip': e.code})     # 그 판에 없는 묶음(예: headless-shell)은 건너뜀
        finally:
            os.remove(tmp)
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if a[:1] == ['pack']:
        sys.exit(pack(opt('--root', os.environ.get('RUNNER_ROOT', '/srv/seoks')), '--full' in a, '--delta' in a))
    if a[:1] == ['pull']:
        r = pull(opt('--dest'))
        print(json.dumps(r, ensure_ascii=False))
        sys.exit(0 if r.get('ok') else 1)
    if a[:1] == ['probe']:   # 릴리스를 만들고 작은 첨부 하나를 올렸다 지울 수 있는지만(권한 확인)
        rel = release()
        up = upload(rel, 'probe.txt', f'probe {now().isoformat()}'.encode(), 'text/plain')
        back = get_asset(up)
        call(f"{API}/releases/assets/{up['id']}", 'DELETE', accept='*/*')
        print(json.dumps({'ok': back.startswith(b'probe'), 'release': rel.get('id'), 'tag': TAG}))
        sys.exit(0)
    if a[:1] == ['pw-mirror']:
        print(json.dumps(pw_mirror(opt('--ver', '1.63.0')), ensure_ascii=False))
        sys.exit(0)
    if a[:1] == ['state']:
        print(json.dumps(state(opt('--dest')), ensure_ascii=False))
        sys.exit(0)
    print(__doc__)
    sys.exit(2)
