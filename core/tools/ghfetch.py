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


def _api(repo, path, ref=None):
    u = f'https://api.github.com/repos/{OWNER}/{repo}/contents/{urllib.parse.quote(path)}'
    if ref:
        u += '?ref=' + urllib.parse.quote(ref)
    hdr = {'Accept': 'application/vnd.github.raw', 'User-Agent': 'seoks-ghfetch'}
    if _token():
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


def get_bytes(url, timeout=30, headers=None):
    """먼저 공개 주소, 안 되면 GitHub API. 둘 다 안 되면 처음 오류를 그대로 낸다."""
    try:
        req = urllib.request.Request(url, headers=headers or {'User-Agent': 'seoks-ghfetch'})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except (urllib.error.URLError, OSError) as first:
        for repo, path, ref in candidates(url):
            try:
                return _api(repo, path, ref)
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
