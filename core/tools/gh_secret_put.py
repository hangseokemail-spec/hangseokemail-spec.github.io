#!/usr/bin/env python3
"""서버가 가진 비밀값을 깃허브 저장소 Actions 비밀값으로 옮긴다(석스님 12/10 03:27 "되면 진행해") — 사람이 토큰을 다시 찾지 않게.
쓰는 법: python3 core/tools/gh_secret_put.py <비밀값 이름>... [--repo hangseokemail-spec/hangseokemail-spec.github.io]
- 값은 지금 비밀값 파일에서(없으면 실행기가 넣은 환경 변수) 읽고, 저장소 공개 키로 봉인(libsodium sealed box)해 PUT 한다. 값은 어디에도 출력·기록하지 않는다.
- 결과(이름·HTTP 코드·저장소 비밀값 목록에 그 이름이 보이는지)만 core/ops/gh_secret_put.json 에.
- 키 건강 검사(core/ops/keyhealth.json)가 bad로 본 키는 옮기지 않는다 — 거부된 키로 Actions의 멀쩡한 값을 덮지 않게(12/21 석스님 "모든 api키를 서버 키로").
- 필요: GITHUB_TOKEN에 저장소 비밀값 쓰기 권한(클래식 repo 범위 또는 세분 토큰 Secrets: write), PyNaCl(없으면 한 번 설치 시도).
"""
import base64, datetime as dt, json, os, shlex, subprocess, sys, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'core', 'ops', 'gh_secret_put.json')


def api(method, path, tok, body=None):
    req = urllib.request.Request('https://api.github.com' + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Authorization': 'Bearer ' + tok, 'Accept': 'application/vnd.github+json',
                                          'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'seoks-gh-secret-put'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            t = r.read().decode() or '{}'
            return r.status, json.loads(t) if t.strip() else {}
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode() or '{}')
        except ValueError:
            return e.code, {}
    except Exception as e:
        return 0, {'error': type(e).__name__}


def nacl():
    try:
        from nacl import encoding, public  # noqa
        return True
    except ImportError:
        r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'pynacl'], capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--user', 'pynacl'], capture_output=True, text=True, timeout=300)
        try:
            import importlib, site
            importlib.invalidate_caches()
            sys.path.append(site.getusersitepackages())
            from nacl import encoding, public  # noqa
            return True
        except Exception:
            return False


def bad_keys():
    """키 건강 검사에서 거부(bad)로 나온 이름들 — 읽지 못하면 빈 집합."""
    try:
        d = json.load(open(os.path.join(ROOT, 'core', 'ops', 'keyhealth.json'), encoding='utf-8'))
        return {k for k, v in (d.get('keys') or {}).items() if (v or {}).get('status') == 'bad'}
    except Exception:
        return set()


def now_value(name, path=None):
    """지금 비밀값 파일에 든 값. 실행기는 켜질 때 한 번만 읽으므로, 그 뒤에 바꾼 열쇠가 환경 변수에는 옛것으로 남는다(2027-01-01). 파일에 없으면 환경 변수."""
    try:
        for line in open(path or os.environ.get('SEOKS_SECRETS_FILE') or '/etc/seoks/secrets.env', encoding='utf-8'):
            k, eq, v = line.strip().partition('=')
            if eq and k.strip() == name and v.strip():
                v = v.strip()
                try:
                    return shlex.split(v)[0] if v[0] in '\'"' else v
                except (ValueError, IndexError):
                    return v.strip('"').strip("'")
    except OSError:
        pass
    return os.environ.get(name, '')


def main(a):
    repo = 'hangseokemail-spec/hangseokemail-spec.github.io'
    if '--repo' in a:
        i = a.index('--repo'); repo = a[i + 1]; a = a[:i] + a[i + 2:]
    names = [x for x in a if not x.startswith('-')]
    res = {'at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds'), 'repo': repo, 'items': {}}
    tok = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    if not tok:
        res['error'] = 'GITHUB_TOKEN 없음'
    elif not nacl():
        res['error'] = 'PyNaCl 설치 못 함'
    else:
        from nacl import encoding, public
        code, key = api('GET', f'/repos/{repo}/actions/secrets/public-key', tok)
        res['public_key_http'] = code
        if code != 200:
            res['error'] = f'공개 키 못 받음(HTTP {code}) — 토큰에 비밀값 권한이 없을 수 있음'
        else:
            pk = public.PublicKey(key['key'].encode(), encoding.Base64Encoder())
            bad = bad_keys()
            for n in names:
                if n in bad:
                    res['items'][n] = {'ok': False, 'why': '키 건강 검사 bad — 옮기지 않음(Actions 값 그대로)'}
                    continue
                v = now_value(n)
                if not v:
                    res['items'][n] = {'ok': False, 'why': '서버에 값 없음'}
                    continue
                enc = base64.b64encode(public.SealedBox(pk).encrypt(v.encode())).decode()
                c, _ = api('PUT', f'/repos/{repo}/actions/secrets/{n}', tok, {'encrypted_value': enc, 'key_id': key['key_id']})
                res['items'][n] = {'ok': c in (201, 204), 'http': c}
            c, lst = api('GET', f'/repos/{repo}/actions/secrets?per_page=100', tok)
            have = {s.get('name') for s in (lst.get('secrets') or [])} if c == 200 else set()
            for n in names:
                res['items'].setdefault(n, {})['listed'] = n in have
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1:])
