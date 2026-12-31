#!/usr/bin/env python3
"""화면 문의 자물쇠: 검사를 통과한 화면 코드만 seoks.app에 나가게 한다.

배포기(core/tools/deploy_cf.py)가 묶음을 만든 뒤 apply()를 부른다. 검사를 통과하지 못한 앱은 그 앱의 화면 코드(html, js, css)만
마지막으로 통과한 판으로 되돌리고, 자료(json)와 다른 앱은 그대로 내보낸다. 그래서 급한 자료 갱신은 멈추지 않는다.

장부는 허브의 screen-gate 갈래에 있다(main의 바쁜 푸시와 섞이지 않게 따로 둠).
  pass/<앱>-<해시>.json   이 화면 코드는 통과했다는 표. PR에서 통과해도 적히므로 병합하면 기다림 없이 나간다
  good/<앱>/…            마지막으로 통과한 화면 코드의 사본
  good.json              {앱: {hash, at, commit, by}}. by가 '먼저'이면 바뀐 탭만 통과해 먼저 나간 판(나머지 탭을 재는 중)
  prev/<앱>/…            먼저 내보내기 앞의 판. 나머지 탭에서 막히면 이 판으로 되돌리고, 다 통과하면 지운다. prev/<앱>.json은 그 기록
  last/<앱>.json         main의 마지막 검사 결과(걸린 곳 목록). PR의 것은 last-pr/
  seen/<앱>.json · news.json   하루 두 번 살필 때 지금까지 본 곳과, 이번에 처음 본 곳

쓰는 법: hold.py hash | need [--ledger 폴더] | record <결과 폴더> --ledger 폴더 [--main] | early <앱> --ledger 폴더 | allow <앱> --why "까닭" --ledger 폴더 | apply <묶음 폴더> [--ledger 폴더]
"""
import datetime as dt, glob, hashlib, json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
UNITS = json.load(open(os.path.join(HERE, 'units.json'), encoding='utf-8'))
REPO, BRANCH = 'https://github.com/hangseokemail-spec/hangseokemail-spec.github.io.git', 'screen-gate'
now = lambda: dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds')


def files(root, app):
    """이 앱의 화면 코드와 빌려 쓰는 코드의 경로(root 기준)."""
    out = set()
    for pat in UNITS[app]['own'] + UNITS[app]['uses']:
        out |= {os.path.relpath(p, root).replace(os.sep, '/') for p in glob.glob(os.path.join(root, pat)) if os.path.isfile(p)}
    return sorted(out)


def read(p):
    # 배포기가 묶음 안에서 옛 주소를 새 주소로 바꾸므로, 어느 쪽에서 재도 같은 해시가 나오게 맞춘다
    return open(p, 'rb').read().replace(b'hangseokemail-spec.github.io', b'seoks.app').replace(b'\r\n', b'\n')


def code_hash(root, app):
    h = hashlib.sha1()
    for f in files(root, app):
        h.update(f.encode() + b'\0' + hashlib.sha1(read(os.path.join(root, f))).digest())
    return h.hexdigest()[:16]


def load(p, d):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def save(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)


def passed(led, root, app):
    return os.path.isfile(os.path.join(led, 'pass', f'{app}-{code_hash(root, app)}.json'))


def when():
    """지금 이 사본의 커밋 시각(초). 못 읽으면 0."""
    r = subprocess.run(['git', 'log', '-1', '--format=%ct'], cwd=HUB, capture_output=True, text=True)
    return int(r.stdout.strip() or 0) if r.returncode == 0 else 0


def keep_good(led, root, app, by, commit):
    d = os.path.join(led, 'good', app)
    shutil.rmtree(d, ignore_errors=True)
    for f in files(root, app):
        os.makedirs(os.path.dirname(os.path.join(d, f)), exist_ok=True)
        shutil.copyfile(os.path.join(root, f), os.path.join(d, f))
    g = load(os.path.join(led, 'good.json'), {})
    g[app] = dict(hash=code_hash(root, app), at=now(), commit=commit, by=by, ct=when())
    save(os.path.join(led, 'good.json'), g)


def held(led, root):
    """붙잡을 앱. 붙잡힌 앱이 되돌릴 공용 파일을 함께 쓰는 앱도 같이 붙잡는다(새 화면과 옛 부품이 섞이지 않게)."""
    good = load(os.path.join(led, 'good.json'), {})
    # 먼저 나간 판은 good의 해시와 같다. 아직 통과 표가 없어도 붙잡을 것이 없다
    H = {a for a in UNITS if a in good and not passed(led, root, a) and good[a].get('hash') != code_hash(root, a)}
    grew = True
    while grew:
        grew = False
        for a in sorted(H):
            mine = os.path.join(led, 'good', a)
            here, there = set(files(root, a)), set(files(mine, a))
            moved = {f for f in here | there if f not in here or f not in there or read(os.path.join(root, f)) != read(os.path.join(mine, f))}
            for b in UNITS:
                if b not in H and b in good and moved & (set(files(root, b)) | set(files(os.path.join(led, 'good', b), b))):
                    H.add(b)
                    grew = True
    return H, good


def early(led, app, commit):
    """바뀐 탭을 모든 크기와 두 엔진에서 통과한 새 화면을 먼저 내보낸다(12/27 석스님). 나머지 탭은 이어서 잰다. 통과 표(pass/)는 아직 주지 않으므로 끝까지 재는 일은 그대로 남는다."""
    if app not in load(os.path.join(led, 'good.json'), {}):
        return False
    d, old = os.path.join(led, 'prev', app), os.path.join(led, 'good', app)
    if not os.path.isfile(d + '.json'):      # 먼저 나간 판이 이미 있으면 그 앞의 다 통과한 판을 그대로 둔다
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(old, d)
        save(d + '.json', load(os.path.join(led, 'good.json'), {})[app])
    keep_good(led, HUB, app, '먼저', commit)
    return True


def close_early(led, app, ok):
    """나머지 탭까지 다 쟀다. 통과면 앞의 판을 버리고, 막혔으면 앞의 판으로 되돌린다. 먼저 나간 판이 지금 잰 판이 아니면 건드리지 않는다."""
    d, p = os.path.join(led, 'prev', app), os.path.join(led, 'good.json')
    good = load(p, {})
    if not os.path.isfile(d + '.json') or good.get(app, {}).get('hash') != code_hash(HUB, app):
        return
    if ok:
        good[app]['by'] = '검사'
    else:
        g = os.path.join(led, 'good', app)
        shutil.rmtree(g, ignore_errors=True)
        shutil.copytree(d, g)
        good[app] = load(d + '.json', {})
        print(app, '나머지 탭에서 막혀 앞 화면으로 되돌림')
    save(p, good)
    shutil.rmtree(d, ignore_errors=True)
    os.remove(d + '.json')


def fetch(dst):
    subprocess.run(['git', 'clone', '-q', '--depth', '1', '-b', BRANCH, REPO, dst], check=True, capture_output=True, text=True, timeout=120)
    return dst


def apply(site, led=None):
    """묶음(site)에서 통과하지 못한 앱의 화면 코드를 마지막으로 통과한 판으로 되돌린다. 장부를 못 읽으면 되돌리지 않고 알린다."""
    if os.path.exists(os.path.join(HERE, 'OFF')):
        print('::warning::화면 문: 꺼 둠(core/ui/gate/OFF)')
        return set()
    tmp = None
    try:
        if not led:
            tmp = tempfile.mkdtemp(prefix='seoks-gate-')
            led = fetch(os.path.join(tmp, 'led'))
        H, good = held(led, site)
        for a in sorted(H, key=lambda a: good[a]['at']):  # 나중에 통과한 판이 위에 온다
            d = os.path.join(led, 'good', a)
            for f in files(d, a):
                os.makedirs(os.path.dirname(os.path.join(site, f)), exist_ok=True)
                with open(os.path.join(site, f), 'wb') as o:
                    o.write(open(os.path.join(d, f), 'rb').read().replace(b'://hangseokemail-spec.github.io', b'://seoks.app'))
        save(os.path.join(site, 'screen-gate.json'), dict(at=now(), held={a: dict(name=UNITS[a]['name'], since=good[a]['at']) for a in sorted(H)}))
        if H:
            print('::warning::화면 문: 검사를 통과하지 못해 앞 화면을 그대로 둔 앱 ' + ', '.join(UNITS[a]['name'] for a in sorted(H)))
        else:
            print('화면 문: 모두 통과')
        return H
    except Exception as e:  # noqa: BLE001  배포 자체를 멈추지는 않는다
        print(f'::warning::화면 문: 장부를 읽지 못해 검사 없이 내보냄({type(e).__name__}: {str(e)[:120]})')
        return set()
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def record(results, led, main):
    """검사 결과 폴더들(result.json)을 모아 장부에 적는다. 한 앱의 모든 조각이 막음 0이고 끝까지 돌았을 때만 통과."""
    R, L, E = {}, {}, {}
    if os.environ.get('GATE_APP'):   # 한 앱만 적는 자리. 조각이 하나도 안 왔어도 '끝까지 못 잼'으로 적는다
        R[os.environ['GATE_APP']], L[os.environ['GATE_APP']] = [], []
    for p in glob.glob(os.path.join(results, '**', 'result.json'), recursive=True):
        r = load(p, None)
        if not r:
            continue
        for a, x in r['apps'].items():
            R.setdefault(a, []).append(x['block'] == 0 and x['screens'] > 0 and not r['infra'] and not r['broken'])
            E.setdefault(a, []).append(not r['infra'] and not r['broken'])
            L.setdefault(a, []).extend(dict(engine=r['engine'], lv=g['lv'], k=g['k'], a=g['a'], b=g['b'], n=g['n'], known=g['known'], sizes=g['sizes'], ex=g['ex'][:1]) for g in r['list'] if g['app'] == a)
    want, commit = int(os.environ.get('GATE_PARTS', '1')), os.environ.get('GITHUB_SHA', '')[:12]
    for a in sorted(R):
        ok = len(R[a]) >= want and all(R[a])
        # main이 아닌 갈래의 결과는 따로 둔다. 섞이면 main의 막힌 판을 이미 쟀는지 알 수 없다
        save(os.path.join(led, 'last' if main else 'last-pr', f'{a}.json'), dict(at=now(), main=main, commit=commit, hash=code_hash(HUB, a), ok=ok, parts=len(R[a]), ended=len(R[a]) >= want and all(E.get(a, [])), where='actions' if os.environ.get('GITHUB_ACTIONS') else 'home', list=L[a]))
        if ok:
            save(os.path.join(led, 'pass', f'{a}-{code_hash(HUB, a)}.json'), dict(at=now(), by='검사', commit=commit))
        print(a, '통과' if ok else f'통과 못 함(조각 {len(R[a])}/{want})')
        if main and (ok or len(R[a]) >= want and all(E.get(a, []))):   # 끝까지 못 잰 것은 막힌 것이 아니다. 다시 잴 때까지 그대로 둔다
            close_early(led, a, ok)
    if main and os.environ.get('WATCH') == 'true':
        save(os.path.join(led, 'news.json'), news(led, R))
    if main:
        settle(led, commit)


MINOR = ('갈라짐', '문장 부호', '두 줄', '띄어쓰기')   # 읽을 수는 있는 것. 자료 때문에 생긴 것은 알리지 않는다


def news(led, apps):
    """살피기에서 자료가 바뀌어 새로 생긴 곳. 전에 본 적 없는 것만 센다. 처음 살핀 날은 바탕만 적는다."""
    out = {}
    for a in sorted(apps):
        L = {'|'.join((g['k'], g['a'], g['b'])): g for g in load(os.path.join(led, 'last', f'{a}.json'), {}).get('list', []) if g['lv'] == '막음' and not any(m in g['k'] for m in MINOR)}
        p = os.path.join(led, 'seen', f'{a}.json')
        seen = load(p, None)
        if seen is not None and set(L) - set(seen):
            out[a] = [L[k] for k in sorted(set(L) - set(seen))]
        save(p, sorted(set(seen or []) | set(L)))
    return out


def settle(led, commit):
    """main에 있는 화면 코드 가운데 통과한 것을 '마지막으로 통과한 판'으로 삼는다."""
    H, good = held(led, HUB)
    ct = when()
    for a in UNITS:   # 문을 처음 세울 때(또는 새 앱을 더할 때) 이미 나가 있던 판
        if a not in load(os.path.join(led, 'good.json'), {}):
            save(os.path.join(led, 'pass', f'{a}-{code_hash(HUB, a)}.json'), dict(at=now(), by='처음 나가 있던 판'))
            keep_good(led, HUB, a, '처음 나가 있던 판', commit)
    for a in UNITS:
        # 오래 걸린 검사가 끝나며 옛 사본으로 적을 때, 그 사이 새로 통과한 다른 앱의 판을 옛것으로 되돌리지 않는다(12/25)
        if ct and good.get(a, {}).get('ct', 0) > ct:
            continue
        if a not in H and passed(led, HUB, a) and load(os.path.join(led, 'good.json'), {}).get(a, {}).get('hash') != code_hash(HUB, a):
            keep_good(led, HUB, a, '검사', commit)
            print(a, '새 판을 통과한 판으로 삼음')


def main():
    A = sys.argv[1:]
    opt = lambda k, d=None: A[A.index('--' + k) + 1] if '--' + k in A else d
    led = opt('ledger')
    if A[0] == 'hash':
        print(json.dumps({a: code_hash(HUB, a) for a in UNITS}))
    elif A[0] == 'need':
        print(json.dumps([a for a in UNITS if not passed(led, HUB, a)]))
    elif A[0] == 'record':
        record(A[1], led, '--main' in A)
    elif A[0] == 'early':
        print(A[1], '바뀐 탭 통과, 먼저 내보냄' if early(led, A[1], os.environ.get('GITHUB_SHA', '')[:12]) else '견줄 앞 판이 없음')
    elif A[0] == 'settle':
        settle(led, os.environ.get('GITHUB_SHA', '')[:12])
    elif A[0] == 'allow':   # 급한 고침: 검사 없이 이 화면 코드를 내보낸다. 까닭이 장부에 남는다
        if not opt('why'):
            sys.exit('--why "까닭"을 적는다')
        save(os.path.join(led, 'pass', f'{A[1]}-{code_hash(HUB, A[1])}.json'), dict(at=now(), by='급함', why=opt('why')))
        keep_good(led, HUB, A[1], '급함', os.environ.get('GITHUB_SHA', '')[:12])
    elif A[0] == 'apply':
        apply(A[1], led)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
