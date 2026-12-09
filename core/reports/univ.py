#!/usr/bin/env python3
"""대학 투자학회 리서치 → 드라이브 경제 리포트함 (2026-12-08 석스님 "이 3곳도 좋은 리포트들 나오는 곳이니 반영할것들 반영해주면 되").

- 성균관대 S.T.A.R  http://starskku.com/board/board_list?code=research  (게시판 1쪽 → board_view → 첨부 PDF)
- 고려대 KUVIC      https://www.kuvic.com/research                      (Wix 목록의 Download PDF 직링크·작성일)
- 서울대 SMIC       http://snusmic.com/research/ — 사이트가 자바스크립트 쿠키 확인(봇 차단)을 걸어 두어 이 코드는 읽지 않는다.
  우회하지 않는다. 석스님 컴퓨터 브라우저(Claude in Chrome)로 받거나 석스님이 리포트함에 넣는다.

4판(12/9 19:13 석스님 "국내용이면 아예 모으지 마"): 새 글의 PDF를 리포트함에 바로 올리지 않고 서버 share/reports/univ/에 받아 두기만 한다.
하루 1~4편 문(daily10.py — 코드 거르기 + 앞 3쪽 국내·글로벌 판정)이 증권사 리포트와 같이 고르고, 고른 것만 리포트함에 올린다.
(옛 3판: 리포트함 바로 아래에 `YYYYMMDD_<학회>_<제목>.pdf` — 국내 종목 보고서가 대부분이라 쓰이지 못하고 쌓였다.)
본 글은 장부 reports/univ/index.json(학회·글 키 → 날짜·제목·쪽수·드라이브 이름).

    python3 core/reports/univ.py --ledger <seoks-ledger> [--since-days 90] [--dry]
"""
import argparse, datetime as dt, html, json, os, re, subprocess, sys, tempfile, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drive  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)
UA = {'User-Agent': 'Mozilla/5.0 (seoks-report-keep; +https://hangseokemail-spec.github.io/)'}
STAR = 'http://starskku.com'
KUVIC = 'https://www.kuvic.com/research'


def get(url, binary=False, timeout=40):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read()
    return b if binary else b.decode('utf-8', 'ignore')


def text(s):
    s = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', s, flags=re.S)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def star_list():
    s = get(f'{STAR}/board/board_list?code=research')
    out = []
    for no, raw in re.findall(r'href="/board/board_view\?code=research&(?:amp;)?no=(\d+)"[^>]*>(.*?)</a>', s, flags=re.S):
        t = text(raw)
        m = re.search(r'\(\s*발간일\s*:\s*(\d{6})\s*\)', t)
        date = f'20{m.group(1)[:2]}-{m.group(1)[2:4]}-{m.group(1)[4:]}' if m else None
        title = re.sub(r'\(\s*발간일\s*:.*?\)', '', t).strip()
        out.append({'club': '성균관대STAR', 'key': f'star:{no}', 'no': no, 'title': title, 'date': date,
                    'url': f'{STAR}/board/board_view?code=research&no={no}'})
    return out


def star_pdf(it):
    s = get(it['url'])
    m = re.search(r'href="(/fileRequest/download\?[^"]+)"', s)
    if not m:
        return None
    if not it.get('date'):  # 발간일이 제목에 없으면 올린 날
        d = re.search(r'/\s*(\d{4}-\d{2}-\d{2})\s', text(s))
        it['date'] = d.group(1) if d else None
    return STAR + html.unescape(m.group(1))


def kuvic_list():
    s = get(KUVIC)
    out = []
    for u in dict.fromkeys(re.findall(r'https://www\.kuvic\.com/_files/ugd/[0-9a-f_]+\.pdf', s)):
        j = s.find(u)
        seg = s[max(0, j - 6000):j]
        seg = text(seg[seg.find('>') + 1:seg.rfind('<a')])   # 잘린 앞 태그·링크 태그 떼고
        m = re.search(r'(?:(\S+(?: \S+){0,3}) )?\d{4}년 \d학기 제 ?목\s*(.{1,80}?)\s*작성자\s*(.{0,30}?)\s*작성일\s*(\d{4})\.(\d{2})\.(\d{2})$', seg)
        if not m:
            continue
        name = (m.group(1) or '').split(' ')[-1]   # 목록의 종목 이름(학기 표시 바로 앞 낱말)
        title = m.group(2).strip(' “”"')
        out.append({'club': '고려대KUVIC', 'key': 'kuvic:' + u.rsplit('/', 1)[1], 'title': title, 'name': name,
                    'date': f'{m.group(4)}-{m.group(5)}-{m.group(6)}', 'pdf': u, 'url': KUVIC})
    return out


def pages_of(path):
    try:
        o = subprocess.run(['pdfinfo', path], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r'Pages:\s+(\d+)', o)
        return int(m.group(1)) if m else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--since-days', type=int, default=90, help='이보다 오래된 글은 받지 않음(처음 돌 때 옛 글로 큐가 차지 않게)')
    ap.add_argument('--dry', action='store_true', help='목록만 보고 받거나 올리지 않음')
    a = ap.parse_args()
    ip = os.path.join(a.ledger, 'reports', 'univ', 'index.json')
    idx = json.load(open(ip, encoding='utf-8')) if os.path.exists(ip) else {'seen': {}}
    cut = (NOW - dt.timedelta(days=a.since_days)).date().isoformat()
    items, errs = [], []
    for fn in (star_list, kuvic_list):
        try:
            items += fn()
        except Exception as e:  # 한 곳이 막혀도 다른 곳은 받는다
            errs.append(f'{fn.__name__}: {type(e).__name__} {str(e)[:120]}')
    store = os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'share', 'reports')
    up = 0
    for it in items:
        if it['key'] in idx['seen'] or (it.get('date') and it['date'] < cut):
            continue
        if a.dry:
            print('새 글', it['club'], it.get('date'), it['title'][:50], it.get('name', ''))
            continue
        try:
            pdf = it.get('pdf') or star_pdf(it)
            if not pdf:
                errs.append(f"{it['key']}: 첨부 PDF 없음")
                continue
            if it.get('date') and it['date'] < cut:
                continue
            rel = os.path.join('univ', NOW.strftime('%Y-%m'), re.sub(r'\W', '_', it['key']) + '.pdf')
            f = os.path.join(store, rel)
            os.makedirs(os.path.dirname(f), exist_ok=True)
            open(f, 'wb').write(get(pdf, binary=True, timeout=120))
            pg = pages_of(f)
            title = (it.get('name') + ' ' if it.get('name') and it['name'] not in it['title'] else '') + it['title']
            if pg < 20:   # 20쪽 미만은 문에 들 수 없으니 보관하지 않음
                os.remove(f); rel = None
            idx['seen'][it['key']] = {'at': NOW.strftime('%Y-%m-%d %H:%M'), 'club': it['club'], 'date': it.get('date'),
                                      'title': title, 'pages': pg, 'server_pdf': rel, 'url': it['url']}
            up += 1
        except Exception as e:
            errs.append(f"{it['key']}: {type(e).__name__} {str(e)[:120]}")
    if not a.dry:
        os.makedirs(os.path.dirname(ip), exist_ok=True)
        idx['at'] = NOW.isoformat(timespec='minutes')
        idx['last'] = {'listed': len(items), 'kept': up, 'errors': errs[:20]}
        json.dump(idx, open(ip, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'대학 리서치: 목록 {len(items)} · 서버에 받아 둠 {up}(고르기는 report-pick) · 문제 {len(errs)}')
    for e in errs:
        print('  ', e)
    return 0


if __name__ == '__main__':
    sys.exit(main())
