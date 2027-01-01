#!/usr/bin/env python3
"""seoks.app 배포기 — 저장소 여러 개를 한 폴더로 모아 Cloudflare Pages(프로젝트 seoks)에 올린다.

2026-11-28 깃허브 계정 표시(flag)로 GitHub Pages·Actions가 멈춘 뒤 만든 길. 원본은 그대로 깃허브 저장소이고,
이 도구는 복사본을 seoks.app 에 띄울 뿐이다(지금 경로 그대로: /news/, /seoks/, /chart/ …).

쓰는 법:
  python3 core/tools/deploy_cf.py --hub <허브 저장소 폴더> --src <다른 저장소들을 받아 둔 폴더> \
      --env <열쇠 두 줄이 든 파일> [--dry]
  --src 아래에는 SUBSITES 이름 그대로 폴더가 있어야 한다(없는 것은 건너뛰고 알림).
키는 서버와 집 컴퓨터의 비밀값 파일에만 있다. 어디에도 출력·커밋하지 않는다.
"""
import argparse, os, re, shutil, subprocess, sys, tempfile

PROJECT = 'seoks'
# 허브 저장소가 맨 위(/), 나머지는 /<이름>/ — GitHub Pages 시절 주소와 같다.
SUBSITES = ['news', 'seoks', 'top100', 'guru13f', 'nova', 'bioinfo-manual', 'ai-manual', 'gyeol', 'omok']
# 다른 갈래 사본: --src 아래 폴더 → 묶음 안 경로(2026-12-01 O-top100-묵음 — TOP100 일봉·시세는 top100 data 갈래에만 있고
# raw.githubusercontent가 404라, 배포 때 /top100/gh-data/로 복사해 화면·감시가 seoks.app에서 읽는다). 없으면 알림만.
# 12/1 오후: 서버 deploy-site는 실었지만 Claude 배포 예약(클라우드)이 --src에 이 갈래 없이 올려 운영판에서 /top100/gh-data/가 사라졌다
# → --src에 없으면 공개 저장소 그 갈래를 얕게 받아 싣는다(O-hq-12월2일준비 ⑦). 받기도 실패하면 알림만.
# 2026-12-03 O-stock-국내개별주: 국내 개별 종목 시세(키움 수정주가)는 허브 저장소 stock-kr 갈래(늘 커밋 하나)에만 있어 /stock/data/kr/로 싣는다.
EXTRA = {'top100-data': ('top100/gh-data', {'README.md'}, ('top100', 'data')),
         'stock-kr': ('stock/data/kr', {'README.md', '_state.json'}, ('hangseokemail-spec.github.io', 'stock-kr'))}
SKIP_DIRS = {'.git', '.github', '__pycache__', 'node_modules'}
# 12/11 19:40 석스님 "사이트 파일도 너무 많은데": 화면이 읽지 않는 허브 안쪽 기록(편지·주문·일감·회신·실행기·코드)은 싣지 않는다.
# 화면 코드(html·js)에서 이 경로를 읽는 곳이 없음을 확인함(12/11 grep). 화면이 읽는 core/ui·brief·data·series·thesis·bridge·etf·model(s)·seokonomy·radar·fresh·reports·assets는 그대로.
HUB_INTERNAL = ['core/signal', 'core/orders', 'core/agents', 'core/b', 'core/claims', 'core/runner', 'core/council', 'core/ops',
                'core/tools', 'core/heavy', 'core/kick', 'core/decisions', 'core/projects', 'core/skills', 'core/wealth', 'core/fusion',
                'core/notify', 'core/mp', 'core/storage', 'core/factors', 'core/map',
                'core/design/study/sources']   # 12/24 디자인 연구 원자료 약 980개. Pages는 파일 2만 개까지라(12/24 묶음 18,767개) 화면이 읽지 않는 것부터 뺀다
# 안쪽 폴더 중 화면이 읽는 공개 파일 — 묶음에 남긴다(12/11 브리프 Port '운용 기록' · 12/12 15:55 석스님 "모델 포트 비공개 아니니까"로 공개한
# 추천 명세 picks.json — 여기 빠져 있어 seoks.app Port 탭이 '준비 중'만 보였음, 12/22 실제 화면 확인에서 찾음)
HUB_INTERNAL_KEEP = ['core/wealth/ports/track.json', 'core/wealth/ports/picks.json', 'core/wealth/ports/daily.json']
NO_SERVE_EXT = {'.py', '.pyc'}   # 서버·도구 코드 — 화면이 받지 않음
TEXT_EXT = {'.html', '.htm', '.js', '.mjs', '.json', '.css', '.webmanifest', '.svg', '.txt', '.xml'}
OLD = 'hangseokemail-spec.github.io'
NEW = 'seoks.app'

HEADERS = """/*
  X-Content-Type-Options: nosniff
/*.json
  Cache-Control: no-cache
/*.html
  Cache-Control: no-cache
/core/design/study/real.jsonl
  Cache-Control: no-cache
  Content-Type: application/json; charset=utf-8
/
  Cache-Control: no-cache
/gyeol/js/*
  Cache-Control: no-cache
/gyeol/css/*
  Cache-Control: no-cache
/gyeol/modum/js/*
  Cache-Control: no-cache
/gyeol/modum/css/*
  Cache-Control: no-cache
/wealth/*.js
  Cache-Control: no-cache
/wealth/*.css
  Cache-Control: no-cache
/pb/*.js
  Cache-Control: no-cache
/pb/*.css
  Cache-Control: no-cache
/ta/*.js
  Cache-Control: no-cache
/ta/*.css
  Cache-Control: no-cache
/fund/*.js
  Cache-Control: no-cache
/fund/*.css
  Cache-Control: no-cache
/regime/*.js
  Cache-Control: no-cache
/map/*.js
  Cache-Control: no-cache
/map/*.css
  Cache-Control: no-cache
/regime/*.css
  Cache-Control: no-cache
/chart/*.js
  Cache-Control: no-cache
/chart/*.css
  Cache-Control: no-cache
/stock/*.js
  Cache-Control: no-cache
/stock/*.css
  Cache-Control: no-cache
/brief/*.js
  Cache-Control: no-cache
/brief/*.css
  Cache-Control: no-cache
/radar/*.js
  Cache-Control: no-cache
/radar/*.css
  Cache-Control: no-cache
/core/ui/*.js
  Cache-Control: no-cache
/core/ui/*.css
  Cache-Control: no-cache
/core/share/*.js
  Cache-Control: no-cache
/core/share/*.css
  Cache-Control: no-cache
/home.js
  Cache-Control: no-cache
"""
# 금융 앱 js·css(2026-12-23 금융 신선도, 코디네이터 요청): 결과 같은 까닭 — 옛 가격·옛 판단 화면이 남으면 매수·매도에 바로 걸린다. 자산관리사·석스 콜·타점·저울·국면·차트·Stock·브리프·레이더와 공용 core/ui·core/share·home.js만(놀이 앱 등 다른 곳 몫은 그대로).
# 결 js·css(2026-12-23): 배포가 퍼지는 1~2분 사이 새 주소(?h=)로 옛 파일이 와서 기기에 4시간 남던 것을 막는다. 열 때마다 바뀌었는지만 묻고, 그대로면 다시 받지 않는다.

# 내린 앱(폐간): 지난 호 주소까지 닫는다. 404.html이 없으면 Pages가 없는 주소에 홈 화면을 200으로 주므로 홈으로 넘긴다(302 — 되살릴 때 브라우저에 남지 않게).
# 바이오스 2026-11-29 선생님 "지난호 주소도 다 없애줘"(O-hq-바이오스폐간-2). 저장소 hangseokemail-spec/bios는 지우지 않음.
# Seok's Question(호기심 탭) 2026-11-29 12:51 선생님 "이거 폐간"(O-hq-질문폐간). 허브 question/ 폴더는 코드 창고로 남기고 배포에서만 뺌.
CLOSED = ['bios', 'question', 'curious']
# 석스 브리프(2026-12-07 C 서버, 계약 1절 '비공개 취급'): 대기판·초안·잠근 판·검사·시험 산출·장부는 seoks.app에 싣지 않는다.
# 공개는 core/brief/editions/**·hub.json·vault/(암호문)·series_map.json, 석코노미는 core/seokonomy/issues/**만.
NOT_SERVED = ['core/brief/hold', 'core/brief/draft', 'core/brief/locked', 'core/brief/check', 'core/brief/rehearsal',
              'core/brief/sample', 'core/brief/deviation.jsonl', 'core/brief/switch.json', 'core/seokonomy/hold',
              'core/brief/down', 'core/seokonomy/down', 'core/seokonomy/locked',
              'tech/data/screen.json', 'tech/data/screen_past.json', 'tech/screen_sets.json']   # 전략실이 내린 판(core/publish/down)·허락 전 판
REDIRECTS = ''.join(f'/{n} / 302\n/{n}/* / 302\n' for n in CLOSED)
# 지운 파일도 Cloudflare가 며칠 동안 옛 사본을 내줄 수 있어(12/25 확인), 비공개로 옮긴 파일은 넘김으로 바로 막는다. 넘김은 파일보다 먼저 걸린다.
GONE = {'dangol': ('shelf.json', 'vault.json', 'FEEDBACK.md', 'HANDOVER.md', 'README.md'),
        'tech/data': ('screen.json', 'screen_past.json'), 'tech': ('screen_sets.json',)}   # 조건으로 고르기: 석스님만(1/1 17:01). 화면은 /api/radar/screen으로 읽는다
REDIRECTS += ''.join(f'/{d}/{n} /{d.split("/")[0]}/ 302\n' for d, ns in GONE.items() for n in ns)

# 옮긴 앱(2026-12-08 석스 브리프 창간 — S1 6-2): 옛 주소의 index.html만 묶음 안에서 넘김 쪽(JS location.replace + noscript)으로 덮는다.
# 저장소 파일은 그대로. 302를 쓰지 않는 이유: 해시(#wind 등)는 JS로만 잇고, /seoks/*·/chart/*에 302를 걸면 새 앱이 읽는
# data/까지 막히며, 넘김 쪽은 200이라 deploy-site 점검(/ /news/ /seoks/ /desk/ /chart/ 200)이 그대로 통과한다.
# need: 묶음에 이 파일들이 있을 때만 넘긴다(새 화면이 아직 없으면 옛 화면을 그대로 둠 — 빈 주소로 보내지 않게).
# hash: 옛 해시 첫 마디 → 새 해시, default: 그 밖 · prefix: 옛 해시를 그대로 '<prefix>/<옛 해시>'로(Picker #티커 → #chart/티커).
MOVED = {
    'desk': {'need': ['brief/index.html'], 'to': '/brief/', 'default': 'front',
             'hash': {'brief': 'brief', 'wind': 'wind', 'model': 'models', 'etf': 'models/etf'}},
    'news': {'need': ['brief/index.html'], 'to': '/brief/', 'default': 'front'},
    'news/seokonomy': {'need': ['seokonomy/index.html'], 'to': '/seokonomy/'},
    'seoks': {'need': ['brief/index.html'], 'to': '/brief/', 'default': 'wind'},
    'chart': {'need': ['brief/index.html', 'chart/view.html'], 'to': '/brief/', 'default': 'chart', 'prefix': 'chart'},
    # 12/10 석스님 결정 ④(실적 레이더 합치기) — 자료실 카드 내림, 옛 /shelf/는 실적 레이더로(TOP100·13F는 각자 주소 그대로)
    'shelf': {'need': ['radar/index.html'], 'to': '/radar/'},
}


def moved_page(spec):
    """옛 주소 index.html 자리에 둘 넘김 쪽(안내 문구 없이 바로 넘김)."""
    import json as _j
    to, dflt = spec['to'], spec.get('default', '')
    js = ('(function(){var M=%s,P=%s,D=%s,h=location.hash.replace(/^#/,""),s=h.split("/")[0],t=D;'
          'if(P&&h)t=P+"/"+h;else if(s&&M[s])t=M[s];'
          'location.replace(%s+(t?"#"+t:""));})();') % (
        _j.dumps(spec.get('hash', {})), _j.dumps(spec.get('prefix', '')), _j.dumps(dflt), _j.dumps(to))
    noscript = to + ('#' + dflt if dflt else '')
    return ('<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="robots" content="noindex">'
            f'<title>석스</title><script>{js}</script>'
            f'<noscript><meta http-equiv="refresh" content="0;url={noscript}"></noscript></head>'
            f'<body><noscript><a href="{noscript}">{noscript}</a></noscript></body></html>\n')


def apply_moved(site):
    """MOVED를 묶음에 적용. (넘긴 목록, 건너뛴 목록)."""
    done, skipped = [], []
    for old, spec in MOVED.items():
        idx = os.path.join(site, old, 'index.html')
        lack = [n for n in spec['need'] if not os.path.isfile(os.path.join(site, n))]
        if lack or not os.path.isfile(idx):
            skipped.append(f'/{old}/(' + (f'받는 쪽 없음: {", ".join(lack)}' if lack else '옛 index.html 없음') + ')')
            continue
        open(idx, 'w', encoding='utf-8').write(moved_page(spec))
        t = spec.get('prefix') and f"#{spec['prefix']}/…" or (f"#{spec['default']}" if spec.get('default') else '')
        done.append(f'/{old}/ → {spec["to"]}{t}' + (' (' + ','.join(f'#{a}→#{b}' for a, b in spec.get('hash', {}).items()) + ')' if spec.get('hash') else ''))
    return done, skipped


def write_stamp(site, hub, src):
    """12/20 배포 3중 길(core/tools/deploy_standby.py): seoks.app/deploy-stamp.json = 이 배포에 실린 저장소별 커밋.
    Actions가 미리 hub/deploy-stamp.json을 두었으면(ls-remote 기준) 그것을 그대로 쓰고, 없으면(서버·집 PC) 받은 사본에서 읽는다."""
    import datetime as dt, json
    out = os.path.join(site, 'deploy-stamp.json')
    if os.path.exists(os.path.join(hub, 'deploy-stamp.json')):   # 주소 바꾸기(rewrite)가 키 이름을 바꾸지 않게 원본으로 다시 덮음
        shutil.copy2(os.path.join(hub, 'deploy-stamp.json'), out)
        return
    def head(d):
        try:
            return subprocess.run(['git', '-C', d, 'rev-parse', 'HEAD'], capture_output=True, text=True, timeout=20).stdout.strip()[:12] or '?'
        except Exception:
            return '?'
    dirs = {'hangseokemail-spec.github.io@main': hub, 'top100@data': os.path.join(src, 'top100-data'),
            'hangseokemail-spec.github.io@stock-kr': os.path.join(src, 'stock-kr')}
    for n in ('news', 'seoks', 'top100', 'guru13f', 'nova', 'bioinfo-manual', 'ai-manual', 'gyeol', 'omok'):
        dirs[f'{n}@HEAD'] = os.path.join(src, n)
    by = os.environ.get('DEPLOY_BY') or ('home' if os.environ.get('RUNNER_WHERE') == 'home' else 'server')
    kst = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'at': kst, 'by': by, 'src': {k: head(d) if os.path.isdir(d) else '?' for k, d in dirs.items()}}, f, ensure_ascii=False)


def live_newer(site, hub):
    """12/25 집 PC·Actions·서버가 같이 배포할 때 늦게 끝난 옛 판이 새 판을 덮지 않게: 지금 seoks.app에 나간 허브 커밋이
    이번 판보다 뒤(이번 판이 그 조상)면 그 커밋을 돌려줌. 못 읽으면 None(배포는 그대로)."""
    import json, urllib.request
    key = 'hangseokemail-spec.github.io@main'
    try:
        ours = json.load(open(os.path.join(site, 'deploy-stamp.json'), encoding='utf-8'))['src'][key]
        req = urllib.request.Request('https://seoks.app/deploy-stamp.json', headers={'User-Agent': 'Mozilla/5.0 (seoks deploy)', 'Cache-Control': 'no-cache'})
        live = json.loads(urllib.request.urlopen(req, timeout=10).read())['src'][key]
    except Exception:  # noqa: BLE001
        return None
    if not live or live in ('?', ours) or ours == '?':
        return None
    g = lambda *x: subprocess.run(['git', '-C', hub, *x], capture_output=True, text=True, timeout=120)
    if g('cat-file', '-e', live + '^{commit}').returncode:
        g('fetch', '-q', '--depth', '200', 'origin', 'main')
    return live if g('merge-base', '--is-ancestor', ours, live).returncode == 0 else None


def copy_tree(src, dst):
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        rel = os.path.relpath(root, src)
        out = os.path.join(dst, rel) if rel != '.' else dst
        os.makedirs(out, exist_ok=True)
        for f in files:
            shutil.copy2(os.path.join(root, f), os.path.join(out, f))


def rewrite(site):
    """복사본 안에서만 옛 주소를 새 주소로(저장소는 그대로). 저장소 주소 github.com/…/hangseokemail-spec.github.io 는 건드리지 않는다."""
    n = 0
    pat1 = re.compile(r'://' + re.escape(OLD))
    pat2 = re.compile(r"(['\"])" + re.escape(OLD) + r"(['\"])")
    for root, _, files in os.walk(site):
        for f in files:
            if os.path.splitext(f)[1].lower() not in TEXT_EXT:
                continue
            p = os.path.join(root, f)
            try:
                s = open(p, encoding='utf-8').read()
            except (UnicodeDecodeError, OSError):
                continue
            t = pat2.sub(r'\1' + NEW + r'\2', pat1.sub('://' + NEW, s))
            if t != s:
                open(p, 'w', encoding='utf-8').write(t)
                n += 1
    return n


def load_env(path):
    env = {}
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            k, v = line.split('=', 1)
            env[k.strip()] = v.strip()
    for k in ('CLOUDFLARE_API_TOKEN', 'CLOUDFLARE_ACCOUNT_ID'):
        if not env.get(k):
            sys.exit(f'{path} 에 {k} 가 없다')
    return env


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', required=True)
    ap.add_argument('--src', required=True)
    ap.add_argument('--env', required=True)
    ap.add_argument('--dry', action='store_true', help='모으기·주소 바꾸기까지만, 올리지 않음')
    ap.add_argument('--out', help='모은 폴더를 남길 곳(기본: 임시 폴더)')
    a = ap.parse_args()

    # O-hq-배포임시폴더(12/3): 임시 폴더(seoks-site-·seoks-extra-)는 끝나면 반드시 지운다 — 배포마다 약 258MB가 /tmp에 쌓여 디스크 90%가 됐다
    tmpdirs = []
    if a.out:
        site = a.out
        if os.path.exists(site):
            shutil.rmtree(site)
    else:
        site = tempfile.mkdtemp(prefix='seoks-site-')
        tmpdirs.append(site)
    try:
        build_and_deploy(a, site, tmpdirs)
    finally:
        for d in tmpdirs:
            shutil.rmtree(d, ignore_errors=True)
        if tmpdirs and a.dry:
            print(f'임시 폴더 지움: {", ".join(tmpdirs)} (남기려면 --out)')


def build_and_deploy(a, site, tmpdirs):
    copy_tree(a.hub, site)
    # 화면 문(12/24 석스님 "내보내기 전에 점검해"): 겹침·잘림 검사를 통과하지 못한 앱은 화면 코드만 앞 판으로 둔다. 자료는 그대로 나간다
    sys.path.insert(0, os.path.join(a.hub, 'core/ui/gate'))
    try:
        import hold
        hold.apply(site)
    except Exception as e:  # noqa: BLE001
        print(f'::warning::화면 문을 돌리지 못함(배포는 계속): {type(e).__name__}')
    # 석스 브리프 Chart 탭 종목 창: Picker 원본을 view.html로 복사(MOVED가 /chart/index.html을 넘김 쪽으로 덮기 전에 — 12/7 지휘 본부)
    _cv = os.path.join(site, 'chart', 'index.html')
    if os.path.isfile(_cv):
        shutil.copy2(_cv, os.path.join(site, 'chart', 'view.html'))
    missing = []
    for name in SUBSITES:
        src = os.path.join(a.src, name)
        if not os.path.isdir(src):
            missing.append(name)
            continue
        dst = os.path.join(site, name)
        if os.path.exists(dst):
            shutil.rmtree(dst)
        copy_tree(src, dst)
    extra_note = []
    for name, (dst_rel, skip, (repo, branch)) in EXTRA.items():
        src = os.path.join(a.src, name)
        if not os.path.isdir(src):
            tmp = tempfile.mkdtemp(prefix='seoks-extra-')
            tmpdirs.append(tmp)
            src = os.path.join(tmp, name)
            r = subprocess.run(['git', 'clone', '-q', '--depth', '1', '-b', branch, f'https://github.com/hangseokemail-spec/{repo}.git', src],
                               capture_output=True, text=True, timeout=300)
            if r.returncode != 0 or not os.path.isdir(src):
                extra_note.append(f'{name} 없음(받기 실패)')
                continue
            extra_note.append(f'{name} 직접 받음')
        dst = os.path.join(site, dst_rel)
        shutil.rmtree(dst, ignore_errors=True)
        copy_tree(src, dst)
        for f in skip:
            if os.path.exists(os.path.join(dst, f)):
                os.remove(os.path.join(dst, f))
        extra_note.append(f'{name} → {dst_rel}')
    print('다른 갈래 사본: ' + ', '.join(extra_note))
    open(os.path.join(site, '_headers'), 'w').write(HEADERS)
    for n in CLOSED:  # --src에 남아 있어도 싣지 않음
        shutil.rmtree(os.path.join(site, n), ignore_errors=True)
    keep = {}
    for k in HUB_INTERNAL_KEEP:
        kp = os.path.join(site, *k.split('/'))
        if os.path.isfile(kp):
            keep[kp] = open(kp, 'rb').read()
    for n in HUB_INTERNAL:   # 허브 안쪽 기록(12/11) — 묶음에서만 뺌, 저장소는 그대로
        shutil.rmtree(os.path.join(site, *n.split('/')), ignore_errors=True)
    for kp, b in keep.items():
        os.makedirs(os.path.dirname(kp), exist_ok=True)
        open(kp, 'wb').write(b)
    design = os.path.join(site, 'core', 'design', 'study')   # 연구 카드·기록 글은 화면이 읽지 않음(12/24 파일 2만 개 한도). real.jsonl만 디자인 뱅크 화면이 읽는다(12/25)
    out = {'뺀것', '뺀-것', '버린것', '미완', '견주기'}   # 팀이 거르며 뺀 견본. 어느 화면도 부르지 않는다
    for root, _, files in os.walk(site):
        for f in files:
            if os.path.splitext(f)[1].lower() in NO_SERVE_EXT or (root.startswith(design) and (f in ('card.json', 'spec.json') or f.endswith('.md') or (f.endswith('.jsonl') and f != 'real.jsonl') or out & set(root.split(os.sep)))):
                os.remove(os.path.join(root, f))
    for n in NOT_SERVED:
        q = os.path.join(site, *n.split('/'))
        shutil.rmtree(q, ignore_errors=True) if os.path.isdir(q) else (os.path.exists(q) and os.remove(q))
    open(os.path.join(site, '_redirects'), 'w').write(REDIRECTS)
    mv, mv_skip = apply_moved(site)
    print('옛 주소 넘김: ' + ('; '.join(mv) if mv else '없음') + (' · 건너뜀: ' + '; '.join(mv_skip) if mv_skip else ''))
    changed = rewrite(site)
    write_stamp(site, a.hub, a.src)
    nfiles = sum(len(fs) for _, _, fs in os.walk(site))
    print(f'모음: {site} · 파일 {nfiles}개 · 주소 바꾼 파일 {changed}개 · 빠진 저장소 {missing or "없음"}')
    if a.dry:
        return
    newer = live_newer(site, a.hub)
    if newer:
        print(f'더 새 판이 이미 나가 있음({newer}) — 옛 판으로 되돌리지 않게 이번 배포는 건너뜀')
        return
    env = dict(os.environ, **load_env(a.env))
    # 1GB 서버(O-hq-9): 깔아 둔 wrangler를 바로 부른다 — npx를 거치면 메모리가 두 배(잰 값 묶음 166MB ↔ 308MB 이상)
    wr = shutil.which('wrangler', path=env.get('PATH'))
    # Pages 함수(2026-12-08 실적 레이더 — seoks.app/api/radar/* 만 서버로 넘김): 허브 core/radar/cf_functions → <임시>/functions.
    # wrangler는 실행 위치의 functions/를 읽으므로, 함수가 있으면 모음 폴더 밖 임시 폴더에서 돌린다(정적 파일·_headers·_redirects는 그대로).
    run_dir = site
    fsrc = os.path.join(a.hub, 'core', 'radar', 'cf_functions')
    if os.path.isdir(fsrc):
        run_dir = tempfile.mkdtemp(prefix='seoks-fn-')
        tmpdirs.append(run_dir)
        shutil.copytree(fsrc, os.path.join(run_dir, 'functions'))
        print('Pages 함수 실음: ' + ', '.join(sorted(os.path.relpath(os.path.join(r, f), fsrc) for r, _, fs in os.walk(fsrc) for f in fs)))
    keep_secret([wr] if wr else ['npx', '--yes', 'wrangler@4'], env, run_dir, a.env)
    cmd = ([wr] if wr else ['npx', '--yes', 'wrangler@4']) + ['pages', 'deploy', os.path.abspath(site), '--project-name', PROJECT,
                                                             '--branch', 'main', '--commit-dirty=true']
    # 12/11 19:30 전략실: 파일이 1만 4천 개를 넘자 256MB 힙에서 wrangler가 JSON.stringify 중 죽음(V8 heap) → 13:35 뒤 배포가 조용히 멈춤.
    # 768MB로 올림(밤 한도 1400M 안, 게임 시간 700M에서 넘치면 실행기가 21시 뒤로 다시 돌림).
    env.setdefault('NODE_OPTIONS', '--max-old-space-size=768')
    # Cloudflare 쪽 일시 오류(12/1 08:25 'Failed to publish your Function. Got error: Unknown internal error occurred.')는
    # 25초 쉬고 한 번만 다시 올린다(O-hq-12월1일판단 ⑤). 다른 오류(인증·파일)는 바로 실패.
    import time
    for attempt in (1, 2):
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=run_dir)
        out = (r.stdout + r.stderr)
        tail = out.strip().splitlines()[-6:]
        print('\n'.join(l for l in tail if 'TOKEN' not in l))
        if r.returncode == 0 or attempt == 2 or not re.search(r'internal error|Unknown internal|5\d\d|timed? ?out|ECONNRESET|fetch failed', out, re.I):
            break
        print('Cloudflare 일시 오류로 보임 — 25초 뒤 한 번 더')
        time.sleep(25)
    if r.returncode == 0 and 'Deployment complete' not in out:   # 12/11: 죽었는데 0으로 끝나는 일 막기
        print('wrangler가 "Deployment complete"를 내지 않음 — 실패로 봄')
        sys.exit(1)
    if r.returncode == 0:
        api_check()
    sys.exit(r.returncode)


def keep_secret(base, env, run_dir, env_path):
    """12/19 '이 기기 기억' 1년(Pages 함수 /api/keep): 서버 비밀 KEEP_SECRET을 처음 한 번 만들어 Pages 비밀로 넣는다.
    비밀 원본은 서버 state 폴더($SEOKS_ROOT/state, 없으면 env 파일 옆)의 keep_secret(0600), 넣은 표시는 keep_secret.put — 표시가 있으면 아무것도 안 한다.
    (12/19 B: 서버는 --env 를 <(…) 로 넘겨 옆 폴더가 /dev/fd 라 매번 저장에 실패했고, /etc/seoks 는 seoks 사용자가 못 쓴다 → state 로)
    비밀을 바꾸려면(모든 기기 한 번 다시 묻기) 두 파일을 지우고 다음 배포를 기다린다. 값은 어디에도 찍지 않는다."""
    import secrets
    d = os.path.join(os.environ.get('SEOKS_ROOT', '/srv/seoks'), 'state')
    if not os.path.isdir(d):
        d = os.path.dirname(os.path.abspath(env_path))
    f, mark = os.path.join(d, 'keep_secret'), os.path.join(d, 'keep_secret.put')
    if os.path.exists(mark):
        return
    try:
        if not os.path.exists(f):
            fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'w') as fh:
                fh.write(secrets.token_urlsafe(48))
        val = open(f, encoding='utf-8').read().strip()
        r = subprocess.run(base + ['pages', 'secret', 'put', 'KEEP_SECRET', '--project-name', PROJECT],
                           input=val + '\n', env=env, capture_output=True, text=True, cwd=run_dir, timeout=120)
        if r.returncode == 0:
            open(mark, 'w').write('ok\n')
            print('이 기기 기억 비밀(KEEP_SECRET): Pages에 넣음')
        else:
            last = ((r.stdout + r.stderr).strip().splitlines() or [''])[-1]
            print('이 기기 기억 비밀 넣기 실패(배포는 계속, /api/keep은 503으로 꺼진 채): ' + ('' if 'TOKEN' in last else last[:160]))
    except Exception as e:  # noqa: BLE001
        print(f'이 기기 기억 비밀 준비 못 함(배포는 계속): {type(e).__name__}')


def keep_check():
    """배포 뒤 /api/keep 이 켜졌는지(on) 한 줄만 찍는다 — 실패여도 배포는 성공으로 둔다."""
    import urllib.request, json as _j
    try:
        req = urllib.request.Request('https://seoks.app/api/keep', headers={'User-Agent': 'Mozilla/5.0 (deploy-site keep_check)', 'Accept': 'application/json'})
        with urllib.request.urlopen(req, timeout=15) as res:
            print('이 기기 기억(/api/keep): ' + ('켜짐' if _j.loads(res.read().decode()).get('on') else '비밀 없음 — 503으로 꺼진 채'))
    except Exception as e:  # noqa: BLE001
        print(f'이 기기 기억(/api/keep) 확인 못 함: {type(e).__name__}')


def api_check():
    """12/12 B 제안(레이더 원문 'Unexpected token <'): 함수가 빠진 배포면 /api/radar/*가 루트 index.html(200 text/html)로 떨어진다.
    배포 뒤 health가 JSON인지 한 번 보고, 아니면 전략실 편지를 남긴다(배포 자체는 실패로 치지 않음 — 정적 화면은 정상이므로)."""
    import time, urllib.request, datetime as dt
    time.sleep(20)
    ct, code = '', 0
    for _ in range(3):
        try:
            req = urllib.request.Request('https://seoks.app/api/radar/qa/health', headers={'User-Agent': 'Mozilla/5.0 (deploy-site api_check)', 'Accept': 'application/json'})  # 12/12 기본 Python-urllib 머리는 Cloudflare가 403 text/plain으로 막음
            with urllib.request.urlopen(req, timeout=15) as res:
                code, ct = res.status, res.headers.get('Content-Type', '')
        except Exception as e:  # noqa: BLE001
            code, ct = getattr(e, 'code', 0), str(getattr(e, 'headers', {}) and e.headers.get('Content-Type', '') or e)
        if 'json' in ct:
            print(f'레이더 API 확인: {code} {ct}')
            keep_check()
            return
        time.sleep(15)
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    hub = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    f = os.path.join(hub, 'core/signal/hq/inbox', now.strftime('%Y%m%d-%H%M') + '-배포-레이더API-JSON아님.md')
    open(f, 'w', encoding='utf-8').write(f"# 배포 뒤 레이더 API가 JSON이 아님 ({code} {ct[:80]})\n- 보낸 곳: deploy-site(deploy_cf.py)\n- 받는 곳: hq\n- 급함: 즉시\n- 종류: 문제\n\n"
        f"seoks.app/api/radar/qa/health가 JSON을 내지 않는다 — Pages 함수가 빠진 배포일 수 있음(원문·번역이 'Unexpected token <'로 깨짐).\n\n"
        f"## 대안\n- deploy-site를 한 번 더 돌리고 로그의 'Pages 함수 실음' 줄을 본다. 5xx text/html이면 함수 예외, 502 빈 본문이면 seoks-radar-api 재시작.\n")
    print('레이더 API가 JSON이 아님 — 전략실 편지 남김')


if __name__ == '__main__':
    main()
