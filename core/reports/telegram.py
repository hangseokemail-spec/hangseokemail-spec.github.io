#!/usr/bin/env python3
"""텔레그램 '석학들의 마켓 (인)사이트 PRO'(@getfeed) 받아 두기 — 코드만, 토큰 0, 로그인 없음.

공개 미리보기 https://t.me/s/getfeed 를 읽어(20건씩, ?before=<번호>로 앞으로) 지난번 뒤에 올라온 글을 모두 쌓는다.
  - 글: <OUT>/getfeed/<YYYY-MM-DD>.jsonl (번호·시각·본문·링크) — 선생님 지시 11/29 "텔레그램에서 받아보자"
  - 리포트 링크(stock.naver.com/research/…): <OUT>/getfeed/links.json 에 모아 두고, --pdf 면 원문 PDF를 <OUT>/<YYYY-MM>/ 에 받는다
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


def save_pdfs(links, limit=int(os.environ.get("TG_PDF_LIMIT", "40"))):
    """아직 안 받은 네이버 리서치 원문을 받는다(크롬으로 리포트 화면을 열어 화면이 부르는 PDF 주소를 씀)."""
    import asyncio
    todo = [v for v in links.values() if not v.get('pdf')][-limit:]
    if not todo:
        return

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
                if not pdf:
                    v['pdf'] = 'none'
                    continue
                day = re.search(r'/(\d{8})_', pdf)
                day = f'{day.group(1)[:4]}-{day.group(1)[4:6]}-{day.group(1)[6:]}' if day else v['first_seen'][:10]
                folder = os.path.join(OUT, day[:7])
                os.makedirs(folder, exist_ok=True)
                name = re.sub(r'[\\/:*?"<>|\s]+', '_', f"{day}_{v['cat']}_{v['nid']}_{title}")[:120] + '.pdf'
                f = os.path.join(folder, name)
                try:
                    if not os.path.exists(f):
                        data = urllib.request.urlopen(urllib.request.Request(pdf, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
                        open(f, 'wb').write(data)
                    v['pdf'] = os.path.relpath(f, OUT)
                    v['title'] = title
                except Exception as e:
                    print('원문 받기 실패', v['nid'], e)
            await b.close()
    asyncio.run(run())
    print('원문 받음', sum(1 for v in todo if v.get('pdf') not in (None, 'none')), '/', len(todo))


if __name__ == '__main__':
    main()
