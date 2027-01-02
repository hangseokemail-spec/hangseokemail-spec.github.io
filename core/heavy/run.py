#!/usr/bin/env python3
"""깃허브 Actions 무거운 계산 실행기(core/heavy/README.md) — req/*.json 중 out/에 결과가 없는 것을 allow.json대로 돌린다.
출력은 기록에 찍지 않고(공개 저장소) 파일로만 받아 out/<id>.json에 끝 3줄·코드·걸린 시간만 남긴다.

겹침 막기(12/14 H9 — 12/13 brief-chart 2312 편지: req 두 장을 따로 푸시하면 두 번째 실행이 첫 req까지 다시 돌려 결과 rebase 충돌)
  ① 집는 것 = 이 실행의 커밋(체크아웃)에 있는 req 중, 원격 main 최신에도 out이 없는 것만 — 앞 실행이 이미 올린 req는 건너뜀.
  ② 올리는 것 = req마다 실제로 바뀐 파일만(paths 폴더 통째 아님) — out/<id>.json 'files'에 적고 .paths로 넘김.
     명령에는 HEAVY_ID=<req id>가 환경으로 간다(결과 파일 이름을 id별로 나누고 싶은 도구용).

집 PC 먼저(12/19 석스님 "이 컴이 켜 있을 때 무거운 작업은 여기서 돌리자" — core/home/README.md)
  ③ Actions에서는 HOME_WAIT초(기본 90) 기다렸다가 원격을 다시 보고, 집 일꾼이 선점(core/claims/heavy-<id>.json, by 'home-…')한
     req는 건너뛴다. 집 PC가 꺼져 있으면 선점이 없으니 90초 늦게 지금처럼 돈다. 집에서 실패하면 req에 home_failed를 적어 다시 푸시 → 여기서 돈다.
  ④ 집 일꾼은 HEAVY_ONLY=<id>(그 req만)·HEAVY_BASH=<bash 경로>(cmd를 bash -c로 — 윈도우 Git Bash)로 부른다."""
import datetime as dt, glob, json, os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))


def remote_done(fetch=True):
    """원격 main 최신의 out/ 이름 모음(앞 실행이 이미 올린 req). 못 보면 None(그때는 로컬 out만 봄)."""
    try:
        if fetch:
            r = subprocess.run(['git', 'fetch', '-q', '--depth', '1', 'origin', 'main'], cwd=ROOT, capture_output=True, text=True, timeout=120)
            if r.returncode:
                return None
        r = subprocess.run(['git', 'ls-tree', '--name-only', 'FETCH_HEAD', 'core/heavy/out/'], cwd=ROOT, capture_output=True, text=True, timeout=60)
        if r.returncode:
            return None
        return {os.path.splitext(os.path.basename(x))[0] for x in r.stdout.split()}
    except Exception:  # noqa: BLE001
        return None


def home_claimed(rid):
    """원격(FETCH_HEAD) core/claims/heavy-<rid>.json 이 살아 있고 집 일꾼 것이면 True."""
    try:
        r = subprocess.run(['git', 'show', f'FETCH_HEAD:core/claims/heavy-{rid}.json'], cwd=ROOT, capture_output=True, text=True, timeout=60)
        if r.returncode:
            return False
        c = json.loads(r.stdout)
        return str(c.get('by', '')).startswith('home') and dt.datetime.fromisoformat(c['until']) > dt.datetime.now(KST)
    except Exception:  # noqa: BLE001
        return False


def snap(paths):
    """paths(저장소 맨 위 기준) 아래 파일 → (크기, 수정 시각)."""
    got = {}
    for rel in paths:
        a = os.path.join(ROOT, rel)
        walk = [(os.path.dirname(a), [], [os.path.basename(a)])] if os.path.isfile(a) else os.walk(a)
        for d, _, fs in walk:
            for f in fs:
                fp = os.path.join(d, f)
                try:
                    st = os.stat(fp)
                except OSError:
                    continue
                got[os.path.relpath(fp, ROOT)] = (st.st_size, st.st_mtime_ns)
    return got


def changed(before, after):
    return sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))


def main(fetch=True):
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    allow = json.load(open(os.path.join(HERE, 'allow.json'), encoding='utf-8'))['items']
    done_paths = []
    on_actions = fetch and os.environ.get('GITHUB_ACTIONS') == 'true'
    if on_actions and int(os.environ.get('HOME_WAIT', '90')) > 0:
        time.sleep(int(os.environ.get('HOME_WAIT', '90')))   # 집 PC가 켜져 있으면 그사이 선점한다
    remote = remote_done(fetch)
    only = os.environ.get('HEAVY_ONLY', '')
    for p in sorted(glob.glob(os.path.join(HERE, 'req', '*.json'))):
        rid = os.path.splitext(os.path.basename(p))[0]
        if only and rid != only:
            continue
        op = os.path.join(HERE, 'out', rid + '.json')
        if os.path.exists(op):
            continue
        if remote is not None and rid in remote:
            print(rid, '건너뜀 — 앞 실행이 이미 올림')
            continue
        if on_actions and remote is not None and home_claimed(rid):
            print(rid, '건너뜀 — 집 PC가 돌리는 중')
            continue
        try:
            req = json.load(open(p, encoding='utf-8'))
        except Exception as e:
            json.dump({'id': rid, 'ok': False, 'why': f'req 못 읽음 {type(e).__name__}'}, open(op, 'w', encoding='utf-8'), ensure_ascii=False)
            continue
        it = allow.get(req.get('name', ''))
        if it and it.get('home_only') and os.environ.get('GITHUB_ACTIONS') == 'true':
            print(rid, '건너뜀 — 집 PC에서만 도는 일')   # 로그인이 필요한 일은 집 PC가 켜질 때까지 남겨 둔다
            continue
        res = {'id': rid, 'name': req.get('name'), 'by': req.get('by'), 'where': os.environ.get('HEAVY_WHERE', 'actions'), 'start': dt.datetime.now(KST).isoformat(timespec='seconds')}
        if not it:
            res.update(ok=False, why='allow.json에 없는 이름 — 돌리지 않음')
        else:
            cwd = ROOT
            if it.get('private'):
                tok = os.environ.get(it['private'].get('token', 'SRC_TOKEN'), '')
                if not tok:
                    res.update(ok=False, why='비공개 저장소 토큰(깃허브 비밀값) 없음')
                    json.dump(res, open(op, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                    continue
                priv = os.path.join(ROOT, 'priv')
                subprocess.run(['git', 'clone', '-q', '--depth', '1',
                                f"https://x-access-token:{tok}@github.com/hangseokemail-spec/{it['private']['repo']}.git", priv],
                               capture_output=True, text=True, timeout=600)
            log = tempfile.NamedTemporaryFile('w+', delete=False, suffix='.log')
            cmd = it['cmd'] + ((' ' + req['args']) if req.get('args') else '')
            t0 = time.time()
            before = snap(it.get('paths', []))
            try:
                bash = os.environ.get('HEAVY_BASH')
                r = subprocess.run([bash, '-c', cmd] if bash else cmd, shell=not bash, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, timeout=60 * int(it.get('timeout_min', 60)),
                                   env=dict(os.environ, HEAVY_ID=rid))
                code = r.returncode
            except subprocess.TimeoutExpired:
                code = 'timeout'
            log.seek(0)
            tail = [l.rstrip() for l in log.read().splitlines() if l.strip() and not any(w in l.lower() for w in ('token', 'key', 'secret', 'password'))][-3:]
            files = changed(before, snap(it.get('paths', [])))
            res.update(ok=code == 0, code=code, sec=round(time.time() - t0), tail=tail, paths=it.get('paths', []), files=files)
            done_paths += files
        res['end'] = dt.datetime.now(KST).isoformat(timespec='seconds')
        json.dump(res, open(op, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(rid, '끝' if res.get('ok') else '실패', res.get('sec', ''), '초')
    open(os.path.join(HERE, '.paths'), 'w').write(''.join(x + '\n' for x in sorted(set(done_paths))))  # 끝 줄바꿈 — heavy.yml `while read`가 마지막 줄을 놓치지 않게(12/13)


def selftest():
    import shutil
    global HERE, ROOT
    keep = HERE, ROOT
    tmp = tempfile.mkdtemp()
    try:
        ROOT = tmp
        HERE = os.path.join(tmp, 'core', 'heavy')
        for d in ('req', 'out'):
            os.makedirs(os.path.join(HERE, d))
        os.makedirs(os.path.join(tmp, 'res'))
        open(os.path.join(tmp, 'res', 'old.json'), 'w').write('{}')
        json.dump({'items': {'w': {'cmd': 'python3 -c "import os;open(\'res/\'+os.environ[\'HEAVY_ID\']+\'.json\',\'w\').write(\'1\')"',
                                   'paths': ['res'], 'timeout_min': 1}}}, open(os.path.join(HERE, 'allow.json'), 'w'))
        for rid in ('a1', 'b2'):
            json.dump({'name': 'w', 'by': 'test'}, open(os.path.join(HERE, 'req', rid + '.json'), 'w'))
        main(fetch=False)   # 저장소 아님 → 원격 못 봄 → 로컬 out만
        A = json.load(open(os.path.join(HERE, 'out', 'a1.json')))
        assert A['ok'] and A['files'] == ['res/a1.json'], A          # req마다 바뀐 파일만(old.json·b2.json 안 섞임)
        assert open(os.path.join(HERE, '.paths')).read() == 'res/a1.json\nres/b2.json\n'
        assert changed({'x': (1, 1)}, {'x': (1, 1), 'y': (2, 2)}) == ['y'] and changed({'x': (1, 1)}, {}) == ['x']
        # 원격에 이미 out이 있으면 건너뜀
        global remote_done
        rd = remote_done
        remote_done = lambda fetch=True: {'c3'}
        try:
            json.dump({'name': 'w', 'by': 'test'}, open(os.path.join(HERE, 'req', 'c3.json'), 'w'))
            main(fetch=False)
            assert not os.path.exists(os.path.join(HERE, 'out', 'c3.json')) and not os.path.exists(os.path.join(tmp, 'res', 'c3.json'))
        finally:
            remote_done = rd
        print('heavy run selftest 통과')
    finally:
        HERE, ROOT = keep
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    selftest() if sys.argv[1:2] == ['selftest'] else main()
