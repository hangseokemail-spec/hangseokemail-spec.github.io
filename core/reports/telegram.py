#!/usr/bin/env python3
"""텔레그램 '석학들의 마켓 (인)사이트 PRO'(@getfeed) 받아 두기 — 코드만, 토큰 0, 로그인 없음.

공개 미리보기 https://t.me/s/getfeed 를 읽어(20건씩, ?before=<번호>로 앞으로) 지난번 뒤에 올라온 글을 모두 쌓는다.
  - 글: <OUT>/getfeed/<YYYY-MM-DD>.jsonl (번호·시각·본문·링크) — 선생님 지시 11/29 "텔레그램에서 받아보자"
  - 리포트 링크(stock.naver.com/research/…): <OUT>/getfeed/links.json 에 모아 두고, --pdf 면 링크를 열어 쪽수·미국 여부를 재서
    미국 주식 + 15쪽 이상만 원문 PDF를 <OUT>/<YYYY-MM>/ 에 보관(deep_queue.jsonl), 모델 포트가 보이면 mp_queue.jsonl (11/29 18:01 선생님)
<OUT> = 환경 변수 REPORT_PDF_DIR(서버: 비공개 seoks-ledger/reports). 없으면 /tmp/reports.

  python3 core/reports/telegram.py          # 새 글만
  python3 core/reports/telegram.py --pdf    # 새 글 + 그 안의 네이버 리서치 원문(크롬 필요)
"""
import datetime as dt, html, json, os, re, sys, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
OUT = os.environ.get('REPORT_PDF_DIR', '/tmp/reports')
CH = 'getfeed'
D = os.path.join(OUT, 'telegram', CH)
STATE = os.path.join(D, 'state.json')
LINKS = os.path.join(D, 'links.json')
MAX_PAGES = 40  # 처음엔 최근 약 800건까지만


def fetch(before=None):
    url = f'https://t.me/s/{CH}' + (f'?before={before}' if before else '')
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept-Language': 'ko'})
    return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'ignore')


def text_of(fragment):
    s = re.sub(r'<br\s*/?>', '\n', fragment)
    s = re.sub(r'<[^>]+>', '', s)
    return html.unescape(s).strip()


def parse(page):
    posts = []
    for m in re.finditer(r'<div class="tgme_widget_message_wrap.*?(?=<div class="tgme_widget_message_wrap|\Z)', page, re.S):
        blk = m.group(0)
        pid = re.search(r'data-post="%s/(\d+)"' % CH, blk)
        if not pid:
            continue
        t = re.search(r'<time datetime="([^"]+)"', blk)
        body = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', blk, re.S)
        frag = body.group(1) if body else ''
        links = [html.unescape(h) for h in re.findall(r'<a href="([^"]+)"', frag) if '?q=' not in h]
        docs = [text_of(x) for x in re.findall(r'tgme_widget_message_document_title[^>]*>(.*?)</div>', blk, re.S)]
        posts.append({'id': int(pid.group(1)), 'time': t.group(1) if t else '', 'text': text_of(frag), 'links': links, 'docs': docs})
    return posts


def main():
    os.makedirs(D, exist_ok=True)
    st = json.load(open(STATE)) if os.path.exists(STATE) else {'last_id': 0}
    got, before = {}, None
    for _ in range(MAX_PAGES):
        ps = parse(fetch(before))
        if not ps:
            break
        for p in ps:
            if p['id'] > st['last_id']:
                got[p['id']] = p
        low = min(p['id'] for p in ps)
        if low <= st['last_id'] + 1 or (st['last_id'] == 0 and len(got) >= 300):
            break
        before = low
    new = [got[k] for k in sorted(got)]
    links = json.load(open(LINKS)) if os.path.exists(LINKS) else {}
    for p in new:
        kst = dt.datetime.fromisoformat(p['time']).astimezone(KST) if p['time'] else dt.datetime.now(KST)
        p['kst'] = kst.isoformat(timespec='minutes')
        with open(os.path.join(D, f'{kst.date().isoformat()}.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps(p, ensure_ascii=False) + '\n')
        for u in p['links']:
            m = re.search(r'stock\.naver\.com/research/(\w+)/(\d+)', u)
            if m:
                key = f'{m.group(1)}/{m.group(2)}'
                links.setdefault(key, {'cat': m.group(1), 'nid': m.group(2), 'first_post': p['id'], 'first_seen': p['kst'], 'pdf': None})
    if new:
        st['last_id'] = new[-1]['id']
    st['at'] = dt.datetime.now(KST).isoformat(timespec='minutes')
    json.dump(st, open(STATE, 'w'), ensure_ascii=False, indent=1)
    json.dump(links, open(LINKS, 'w'), ensure_ascii=False, indent=1)
    print(f'새 글 {len(new)}건, 리포트 링크 누적 {len(links)}건')
    if '--pdf' in sys.argv:
        save_pdfs(links)
        json.dump(links, open(LINKS, 'w'), ensure_ascii=False, indent=1)


# ── 원문 규칙(선생님 지시 11/29 18:01 "15페이지 이상 되는거면 일단 저장소에 다운 받고 그거 분석하자. 미국 주식 얘기만..
#    모델 포트 있는거 보면 분석실에게 전달하면 브리핑에 쓸거야" — 편지 20261129-1805-paper, 지휘 본부 확정)
#   링크마다 PDF를 열어 쪽수(pages)·미국 주식 여부(us)·모델 포트 여부(mp)를 적고,
#   15쪽 이상 + 미국이면 원문을 <OUT>/<YYYY-MM>/ 에 보관(kept: true) → deep_queue.jsonl(Paper 깊은 분석),
#   모델 포트가 보이면 mp_queue.jsonl(Bridge Street MP·Brief). 나머지는 쪽수·제목만 적고 PDF는 지운다.
#   국내 종목분석(company) 칸은 열지 않고 뺀다.
MIN_PAGES = int(os.environ.get('TG_MIN_PAGES', '15'))
DEEP_Q = os.path.join(D, 'deep_queue.jsonl')
MP_Q = os.path.join(D, 'mp_queue.jsonl')
US_WORDS = ['미국', 'S&P', 'S&P500', 'S&P 500', '나스닥', 'NASDAQ', 'Nasdaq', '다우', '연준', 'FOMC', 'Fed', '파월', '월가',
            '빅테크', '매그니피센트', 'M7', '해외주식', '해외 주식', '글로벌 주식', 'US ', 'NYSE', 'ADR', '엔비디아', '애플',
            '마이크로소프트', '테슬라', '알파벳', '아마존', '메타', '브로드컴', 'NVDA', 'AAPL', 'MSFT', 'TSLA', 'GOOGL', 'AMZN', 'META', 'AVGO']
TICKER = re.compile(r'\(([A-Z]{1,5})(?:\s*US)?\)|\b([A-Z]{2,5})\s+US\b')
MP_WORDS = ['모델 포트폴리오', '모델포트폴리오', 'Model Portfolio', 'MODEL PORTFOLIO', '추천 포트폴리오', '추천포트폴리오',
            'Top Pick', 'TOP PICK', 'Top Picks', '탑픽', 'Watch List', 'Watchlist', '관심 종목', 'MP 전략', '5050 MP']
MP_TABLE = ['편입', '편출', '비중', '신규 편입', 'Weight']


def _pdf_pages(f):
    import subprocess
    try:
        out = subprocess.run(['pdfinfo', f], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r'^Pages:\s+(\d+)', out, re.M)
        if m:
            return int(m.group(1))
    except Exception:
        pass
    t = _pdf_text(f)
    return t.count('\f') + (1 if t.strip() else 0) if t else 0


def _pdf_text(f, last=None):
    import subprocess
    cmd = ['pdftotext', '-layout'] + (['-l', str(last)] if last else []) + [f, '-']
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout
    except Exception:
        return ''


def us_score(title, text):
    """제목과 앞 2쪽 글에 미국 주식 말이 얼마나 나오나(국내·미국이 섞인 전략 리포트도 기준을 넘으면 미국으로 본다)."""
    s = title + '\n' + text
    words = sum(s.count(w) for w in US_WORDS)
    ticks = len(TICKER.findall(text))
    return words + ticks + (5 if any(w in title for w in ('미국', '글로벌', '해외', 'US', 'Global', 'S&P', '나스닥')) else 0)


def has_mp(text):
    return any(w in text for w in MP_WORDS) and sum(text.count(w) for w in MP_TABLE) >= 2


def _queue(path, row):
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def save_pdfs(links, limit=int(os.environ.get("TG_PDF_LIMIT", "40"))):
    """아직 안 본 네이버 리서치 링크를 열어(크롬으로 리포트 화면을 열어 화면이 부르는 PDF 주소를 씀) 위 원문 규칙대로 가른다."""
    import asyncio, tempfile
    todo = [v for v in links.values() if not v.get('pdf')][-limit:]
    for v in todo:  # 국내 종목분석은 열지 않는다(미국 주식만)
        if v['cat'] == 'company':
            v.update(pdf='skip', us=False, kept=False, why='국내 종목분석')
    todo = [v for v in todo if not v.get('pdf')]
    if not todo:
        return
    tmp = tempfile.mkdtemp(prefix='tgpdf-')
    now = dt.datetime.now(KST).isoformat(timespec='minutes')

    async def run():
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            b = await p.chromium.launch()
            for v in todo:
                page_cat = 'daily' if v['cat'] in ('daily', 'market') else v['cat']
                pg = await b.new_page(locale='ko-KR')
                urls = []
                pg.on('request', lambda q: urls.append(q.url))
                try:
                    await pg.goto(f"https://stock.naver.com/research/{page_cat}/{v['nid']}", wait_until='networkidle', timeout=60000)
                    await pg.wait_for_timeout(2000)
                    title = (await pg.title()).split(' - ')[0].split(' : ')[0].strip()
                except Exception:
                    title = ''
                pdf = next((u for u in urls if u.endswith('.pdf')), None)
                await pg.close()
                v['title'] = title or v.get('title', '')
                if not pdf:
                    v['pdf'] = 'none'
                    continue
                day = re.search(r'/(\d{8})_', pdf)
                day = f'{day.group(1)[:4]}-{day.group(1)[4:6]}-{day.group(1)[6:]}' if day else v['first_seen'][:10]
                t = os.path.join(tmp, f"{v['nid']}.pdf")
                try:
                    data = urllib.request.urlopen(urllib.request.Request(pdf, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
                    open(t, 'wb').write(data)
                except Exception as e:
                    print('원문 받기 실패', v['nid'], e)
                    continue
                pages = _pdf_pages(t)
                head = _pdf_text(t, last=2)
                score = us_score(v['title'], head)
                v.update(pages=pages, us=score >= 6, us_score=score, day=day, checked=now)
                v['kept'] = bool(v['us'] and pages >= MIN_PAGES)
                if not v['kept']:
                    v['pdf'] = 'dropped'
                    v['why'] = '미국 아님' if not v['us'] else f'{pages}쪽(<{MIN_PAGES})'
                    os.remove(t)
                    continue
                folder = os.path.join(OUT, day[:7])
                os.makedirs(folder, exist_ok=True)
                name = re.sub(r'[\\/:*?"<>|\s]+', '_', f"{day}_{v['cat']}_{v['nid']}_{v['title']}")[:120] + '.pdf'
                f = os.path.join(folder, name)
                os.replace(t, f)
                v['pdf'] = os.path.relpath(f, OUT)
                v['mp'] = has_mp(_pdf_text(f))
                row = {'key': f"{v['cat']}/{v['nid']}", 'day': day, 'title': v['title'], 'pages': pages,
                       'pdf': v['pdf'], 'mp': v['mp'], 'queued': now}
                _queue(DEEP_Q, row)
                if v['mp']:
                    _queue(MP_Q, row)
            await b.close()
    asyncio.run(run())
    kept = sum(1 for v in todo if v.get('kept'))
    print(f"링크 {len(todo)}건 확인 — 원문 보관(미국·{MIN_PAGES}쪽 이상) {kept}건, 모델 포트 {sum(1 for v in todo if v.get('mp'))}건, "
          f"버림 {sum(1 for v in todo if v.get('pdf') == 'dropped')}건, PDF 없음 {sum(1 for v in todo if v.get('pdf') == 'none')}건")


if __name__ == '__main__':
    main()
