"""공개 주소(GitHub Pages·raw)가 안 열릴 때 GitHub API로 같은 파일을 읽는 대비 길.

2026-11-28 깃허브 계정 표시로 Pages·raw가 404가 됐을 때를 위해 만들었다(주문 O-hq-5).
- https://hangseokemail-spec.github.io/<앱>/<경로>  → 저장소 hangseokemail-spec/<앱> 의 <경로>,
  없으면 허브 저장소의 <앱>/<경로> (기본 갈래)
- https://raw.githubusercontent.com/<주인>/<저장소>/<갈래>/<경로> → 그 저장소·갈래의 <경로>
토큰은 환경 변수 GITHUB_TOKEN 또는 GH_TOKEN(값은 출력하지 않는다).

  from ghfetch import get_bytes, get_json      # core/tools 를 sys.path 에 넣고
  python3 core/tools/ghfetch.py <주소>          # 시험: 받은 바이트 수만 출력
"""
import json, os, sys, urllib.request, urllib.error, urllib.parse

OWNER = 'hangseokemail-spec'
HUB = 'hangseokemail-spec.github.io'


def _token():
    return os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN') or ''


def _api(repo, path, ref=None, anon=False):
    u = f'https://api.github.com/repos/{OWNER}/{repo}/contents/{urllib.parse.quote(path)}'
    if ref:
        u += '?ref=' + urllib.parse.quote(ref)
    hdr = {'Accept': 'application/vnd.github.raw', 'User-Agent': 'seoks-ghfetch'}
    if _token() and not anon:
        hdr['Authorization'] = 'Bearer ' + _token()
    with urllib.request.urlopen(urllib.request.Request(u, headers=hdr), timeout=60) as r:
        return r.read()


def candidates(url):
    """공개 주소 → (저장소, 경로, 갈래) 후보 목록."""
    p = urllib.parse.urlsplit(url)
    path = urllib.parse.unquote(p.path).lstrip('/')
    if p.netloc == f'{OWNER}.github.io':
        if not path or path.endswith('/'):
            path += 'index.html'
        seg, _, rest = path.partition('/')
        out = []
        if rest:
            out.append((seg, rest, None))
        out.append((HUB, path, None))
        return out
    if p.netloc == 'raw.githubusercontent.com':
        parts = path.split('/', 3)
        if len(parts) == 4 and parts[0] == OWNER:
            return [(parts[1], parts[3], parts[2])]
    return []


def seoks_app(url):
    """github.io 주소 → 같은 경로의 seoks.app 주소(2026-12-01 O-hq-신선도읽기: github.io·raw가 404라 서버 감시가 다 '읽기 실패')."""
    p = urllib.parse.urlsplit(url)
    if p.netloc != f'{OWNER}.github.io':
        return None
    return urllib.parse.urlunsplit(('https', 'seoks.app', p.path, p.query, ''))


def _open(url, timeout, headers):
    hdr = dict(headers or {})
    # seoks.app(Cloudflare)은 파이썬 기본 User-Agent를 403으로 막는다(11/29 tools/latest.py와 같은 원인)
    if not hdr.get('User-Agent') or hdr['User-Agent'].startswith('Python-urllib'):
        hdr['User-Agent'] = 'seoks-ghfetch'
    with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=timeout) as r:
        body = r.read()
    # 없는 파일에 첫 화면(HTML)을 돌려주는 경우는 실패로 본다
    if urllib.parse.urlsplit(url).path.endswith('.json') and body.lstrip()[:1] == b'<':
        raise urllib.error.URLError('json 자리에 html')
    return body


def get_bytes(url, timeout=30, headers=None):
    """seoks.app(github.io 주소일 때) → 공개 주소 → GitHub API 순서. 모두 안 되면 처음 오류를 낸다."""
    first = None
    for u in [x for x in (seoks_app(url), url) if x]:
        try:
            return _open(u, timeout, headers)
        except (urllib.error.URLError, OSError) as e:
            first = first or e
    for repo, path, ref in candidates(url):
        try:
            return _api(repo, path, ref)
        except urllib.error.HTTPError as e:
            # 토큰이 거절되면 토큰 없이 한 번 더(공개 저장소). 범위가 좁은 토큰은 못 보는 저장소에 404를 주므로 404도(2026-12-01 O-top100-묵음 — 감시 TOP100 장중 가격 읽기 실패)
            if e.code in (401, 403, 404) and _token():
                try:
                    return _api(repo, path, ref, anon=True)
                except Exception:  # noqa
                    pass
            continue
        except Exception:  # noqa — 다음 후보
            continue
    raise first


def get_json(url, timeout=30, headers=None):
    return json.loads(get_bytes(url, timeout, headers).decode('utf-8'))


if __name__ == '__main__':
    for u in sys.argv[1:]:
        try:
            print(len(get_bytes(u)), u)
        except Exception as e:  # noqa
            print('실패', type(e).__name__, u)
