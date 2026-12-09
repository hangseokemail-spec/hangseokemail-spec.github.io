#!/usr/bin/env python3
"""고정 원천에서 리포트 원문 받아 두기 — 12/9 19:40 석스님 "대안1,2 동시에 진행하자.. 어느정도 틀이 잡히면 거기서 지속적으로 얻으면
될것 같아. 지금처럼 뭐 할때마다 사방을 찾는게 아니라".

  python3 core/reports/feeds.py --ledger <seoks-ledger> [--only <id>] [--probe]

- 원천 목록은 core/reports/feeds.json 하나(틀). 이 코드는 그 목록만 돈다 — 새 원천을 찾으러 다니지 않는다.
- 새 원문 PDF만 서버 share/reports/feeds/<id>/<YYYY-MM>/에 받고 장부 seoks-ledger reports/feeds/index.json에 적는다(토큰 0).
  리포트함에는 올리지 않는다 — report-pick(daily10.py from_feeds)이 같은 선별(코드 → 앞 3쪽 판정 → 하루 1~2편)로 고른다.
- kind: html(목록 쪽 → PDF 링크, follow_re면 한 단계 더) · fixed(고정 주소 PDF — md5가 바뀌면 새 호) · rss(항목 링크에서 PDF).
- 원천마다 결과(찾은 링크 수·새로 받음·실패 까닭)를 reports/feeds/probe.json에 남긴다 — status probe·find 원천이 붙는지 여기서 본다.
- 예의: 같은 곳 요청 사이 3초, 원천당 한 회 새 원문 3편까지(원천 칸 per_run이 있으면 그만큼 — 월 등급이 정함), 처음 보는 원천은 가장 최근 2편만(옛 호를 한꺼번에 받지 않음).
"""
import argparse, datetime as dt, hashlib, html, json, os, re, subprocess, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)
TODAY = NOW.strftime('%Y-%m-%d')
STORE = os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'share', 'reports')
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36',
      'Accept-Language': 'ko,en;q=0.8'}
GAP, PER_SRC, FIRST_N = 3.0, 3, 2


def jload(p, d):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def jsave(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    json.dump(o, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def get(url, binary=False, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read()
        return b if binary else b.decode(r.headers.get_content_charset() or 'utf-8', 'replace')


def pages_of(path):
    try:
        out = subprocess.run(['pdfinfo', path], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r'^Pages:\s+(\d+)', out, re.M)
        return int(m.group(1)) if m else 0
    except Exception:  # noqa: BLE001
        return 0


def pdf_title(path):
    try:
        out = subprocess.run(['pdfinfo', path], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r'^Title:\s+(.+)$', out, re.M)
        return m.group(1).strip() if m else ''
    except Exception:  # noqa: BLE001
        return ''


def links(page, base, pattern):
    """쪽 안 href·src에서 pattern에 맞는 주소(절대 주소, 나온 순서, 중복 없이)와 그 링크 글자."""
    rx = re.compile(pattern)
    out = {}
    for m in re.finditer(r'<a\b([^>]*?)href\s*=\s*(["\'])(.*?)\2([^>]*)>(.*?)</a>', page, re.S | re.I):
        href = html.unescape(m.group(3))
        hit = rx.search(href)
        if hit:
            # javascript:downConfirm('…pdf') 같은 href는 맞은 부분만 주소로(미래에셋 12/9 시험)
            u = urllib.parse.urljoin(base, hit.group(0) if href.lower().startswith('javascript') else href)
            text = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html.unescape(m.group(5)))).strip()
            if not text:   # 그림 단추면 title 속성(예 "20261209_Market Issue.pdf(새창열기)")
                t = re.search(r'title\s*=\s*["\']([^"\']+)', m.group(1) + m.group(4))
                text = html.unescape(t.group(1)).strip() if t else ''
            text = re.sub(r'\.pdf\b.*$', '', text, flags=re.I | re.S).strip()   # "…pdf(새창열림)" 꼬리 떼기
            out.setdefault(u, text[:160])
    for m in rx.finditer(page):   # a 태그 밖(스크립트·JSON)에 든 주소도
        u = urllib.parse.urljoin(base, html.unescape(m.group(0)))
        out.setdefault(u, '')
    return list(out.items())


def date_of(s):
    m = re.search(r'(20\d\d)[-_.]?(\d\d)[-_.]?(\d\d)', s or '')
    if m and 1 <= int(m.group(2)) <= 12 and 1 <= int(m.group(3)) <= 31:
        return f'{m.group(1)}-{m.group(2)}-{m.group(3)}'
    m = re.search(r'(20\d\d)(\d\d)(?!\d)', s or '')
    if m and 1 <= int(m.group(2)) <= 12:
        return f'{m.group(1)}-{m.group(2)}-01'
    return TODAY


def candidates(src):
    """원천 하나 → [(PDF 주소, 링크 글자)] 새 것부터."""
    kind = src.get('kind')
    if kind == 'fixed':
        return [(src['url'], '')]
    if not src.get('url'):
        raise RuntimeError('목록 주소 없음(status find — 일감 통로 결과 대기)')
    page = get(src['url'])
    if kind == 'rss':
        items = re.findall(r'<link>([^<]+)</link>', page)[1:] + re.findall(r'<enclosure[^>]+url="([^"]+)"', page)
        rx = re.compile(src.get('pdf_re') or r'\.pdf')
        return [(u, '') for u in items if rx.search(u)]
    if src.get('follow_re'):
        out = []
        for u, _t in links(page, src['url'], src['follow_re'])[:int(src.get('follow_max') or 1)]:
            time.sleep(GAP)
            sub = get(u)
            out += links(sub, u, src['pdf_re'])
        return out
    return links(page, src['url'], src['pdf_re'])


def run(src, idx, probe):
    st = {'id': src['id'], 'at': NOW.isoformat(timespec='minutes'), 'status': src.get('status'), 'found': 0, 'new': 0, 'error': None}
    try:
        cands = candidates(src)
    except Exception as e:  # noqa: BLE001
        st['error'] = f'{type(e).__name__}: {str(e)[:160]}'
        return st
    # 새 것부터 — 연준 베이지북처럼 쪽이 옛 호부터 늘어놓는 원천이 있음(12/9 시험: 1월·3월 호를 먼저 집음). 날짜 없는 건 받은 날로 보고 앞에
    cands = sorted(cands, key=lambda c: date_of(c[0] + ' ' + (c[1] or '')), reverse=True)
    st['found'] = len(cands)
    st['sample'] = [u for u, _ in cands[:3]]
    seen_src = [k for k, v in idx.items() if v.get('src') == src['id']]
    limit = FIRST_N if not seen_src else int(src.get('per_run') or PER_SRC)   # per_run = 등급(feeds_grade.py)이 늘리는 몫
    for u, text in cands:
        if st['new'] >= limit:
            break
        key = f"{src['id']}:{u}" if src.get('kind') != 'fixed' else None
        if key and key in idx:
            continue
        time.sleep(GAP)
        try:
            b = get(u, binary=True, timeout=120)
        except Exception as e:  # noqa: BLE001
            st['error'] = f'받기 실패 {type(e).__name__}: {str(e)[:120]}'
            continue
        if not b.startswith(b'%PDF'):
            st['error'] = 'PDF가 아님(로그인·안내 화면일 수 있음)'
            continue
        md5 = hashlib.md5(b).hexdigest()
        if src.get('kind') == 'fixed':   # 고정 주소 — 내용이 바뀌었을 때만 새 호
            if any(v.get('md5') == md5 for v in idx.values() if v.get('src') == src['id']):
                continue
            key = f"{src['id']}:{md5[:10]}"
        rel = os.path.join('feeds', src['id'], NOW.strftime('%Y-%m'), re.sub(r'\W', '_', key.split(':', 1)[1])[-60:] + '.pdf')
        f = os.path.join(STORE, rel)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, 'wb').write(b)
        pg = pages_of(f)
        # date_from fetch: 주소 숫자가 날짜가 아닌 원천(ECB eb202606 = 2026년 6호)은 받은 날로
        d = date_of(u + ' ' + (text or '')) if src.get('kind') != 'fixed' and src.get('date_from') != 'fetch' else TODAY
        t = text or pdf_title(f) or f"{src['title']} {d[:7]}"
        idx[key] = {'src': src['id'], 'org': src['org'], 'title': f"{src['title']} — {t}" if src['title'] not in t else t, 'date': d,
                    'pages': pg, 'url': u, 'server_pdf': rel, 'md5': md5, 'global': bool(src.get('global')),
                    'min_pages': src.get('min_pages', 20), 'lang': src.get('lang'), 'at': NOW.isoformat(timespec='minutes')}
        st['new'] += 1
    return st


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--only')
    ap.add_argument('--probe', action='store_true', help='status probe·find 원천도 돈다(기본은 on·probe)')
    a = ap.parse_args()
    reg = jload(os.path.join(HERE, 'feeds.json'), {}).get('sources', [])
    D = os.path.join(a.ledger, 'reports', 'feeds')
    ip = os.path.join(D, 'index.json')
    idx = jload(ip, {'about': 'core/reports/feeds.py가 받은 원문(서버 share/reports/feeds/) — report-pick이 후보로 읽음', 'items': {}})
    pr = jload(os.path.join(D, 'probe.json'), {'about': '원천별 마지막 결과 — 붙었나(found·new)·왜 안 되나(error)', 'sources': {}})
    for src in reg:
        if a.only and src['id'] != a.only:
            continue
        if src.get('status') == 'off' or (src.get('status') == 'find' and not a.probe):
            continue
        st = run(src, idx['items'], a.probe)
        pr['sources'][src['id']] = st
        print(f"{src['id']:15s} 찾음 {st['found']:3d} · 새로 {st['new']} · {st['error'] or '좋음'}")
    idx['updated'] = pr['updated'] = NOW.isoformat(timespec='minutes')
    jsave(ip, idx)
    jsave(os.path.join(D, 'probe.json'), pr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
