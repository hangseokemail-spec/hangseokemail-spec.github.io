#!/usr/bin/env python3
"""텔레그램 '석학들의 마켓 (인)사이트 PRO'(@getfeed) 받아 두기 — 코드만, 토큰 0, 로그인 없음.

공개 미리보기 https://t.me/s/getfeed 를 읽어(20건씩, ?before=<번호>로 앞으로) 지난번 뒤에 올라온 글을 모두 쌓는다.
  - 글: <OUT>/getfeed/<YYYY-MM-DD>.jsonl (번호·시각·본문·링크) — 선생님 지시 11/29 "텔레그램에서 받아보자"
  - 리포트 링크(stock.naver.com/research/…): <OUT>/getfeed/links.json 에 모아 두고, --pdf 면 링크를 열어 쪽수·미국 여부를 재서
    미국 주식 리포트는 쪽수와 상관없이 원문 PDF를 <OUT>/<YYYY-MM>/ 에 보관 — 15쪽 이상은 deep_queue.jsonl(깊은 분석),
    15쪽 미만은 brief_queue.jsonl(요지 한 줄), 모델 포트가 보이면 mp_queue.jsonl (11/29 18:01·18:20 선생님)
    GDRIVE_RCLONE_TOKEN 이 있으면 보관한 원문을 드라이브 'AI/Seoks App/리포트/<YYYY-MM>/'에도 올린다(긴 보관 = 드라이브, 11/29 18:20)
  - 분석 글(리포트 링크가 아닌 블로그 요약·(In)sight·해외 속보 번역 등) 중 미국 주식 말이 있는 것: <OUT>/telegram/getfeed/analysis/<날짜>.jsonl
<OUT> = 환경 변수 REPORT_PDF_DIR(서버: 비공개 seoks-ledger/reports). 없으면 /tmp/reports.

  python3 core/reports/telegram.py          # 새 글만
  python3 core/reports/telegram.py --pdf    # 새 글 + 그 안의 네이버 리서치 원문(크롬 필요)
"""
import datetime as dt, html, json, os, re, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naver_pdf  # noqa: E402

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
        bro = dict(_brokers_of(p))
        for u in p['links']:
            m = re.search(r'stock\.naver\.com/research/(\w+)/(\d+)', u)
            if m:
                key = f'{m.group(1)}/{m.group(2)}'
                links.setdefault(key, {'cat': m.group(1), 'nid': m.group(2), 'first_post': p['id'], 'first_seen': p['kst'], 'pdf': None})
                if bro.get(m.group(2)) and not links[key].get('broker'):
                    links[key]['broker'] = bro[m.group(2)]
    analysis(new)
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
#   → 11/29 18:20 선생님 "구글 드라이브는 용량 매우 많으니 여기 넣어두면 몇년을 쓸 수 있음"(편지 20261129-1821-paper, 지휘 본부 확정):
#     미국이면 15쪽 미만도 원문 보관(kept) → brief_queue.jsonl(저녁 점검이 요지 한 줄). 미국 아님은 그대로 버림(Paper는 미국 주식만).
#     긴 보관은 드라이브 — 키(GDRIVE_RCLONE_TOKEN)가 있으면 올리고 links.json에 drive 경로를 적는다. 키 전에는 seoks-ledger가 임시 창고.
#   국내 종목분석(company) 칸은 열지 않고 뺀다.
MIN_PAGES = int(os.environ.get('TG_MIN_PAGES', '20'))   # 12/8 하루 10편 규칙 — 20쪽 이상만 후보
DEEP_Q = os.path.join(D, 'deep_queue.jsonl')
BRIEF_Q = os.path.join(D, 'brief_queue.jsonl')
DRIVE_PATH = os.environ.get('GDRIVE_REPORT_PATH', 'AI/Seoks App/리포트')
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


def _drive():
    """core/reports/drive.py(경제 리포트함 한 곳 — O-hq-리포트함일원화 12/1)를 같은 폴더에서 읽는다."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import drive  # noqa: E402
    return drive


def _brokers_of(post):
    try:
        return _drive().brokers_of(post)
    except Exception:
        return []


def to_box(box, f, v, day):
    """원문 한 벌을 드라이브 AI/경제 리포트함 바로 아래에 YYYYMMDD_증권사_제목.pdf로(같은 리포트면 안 올림). 드라이브 이름·'dup:…'·None."""
    if box is None:
        return None
    try:
        return box.put(f, _drive().drive_name(day, v.get('broker'), v.get('title')), '텔레그램', key=f"{v['cat']}/{v['nid']}",
                       meta={'broker': v.get('broker', ''), 'pages': v.get('pages'), 'us': v.get('us')})
    except Exception as e:
        print('리포트함 올리기 실패', v.get('nid'), type(e).__name__)
        return None


def to_drive(f, month):
    """(12/1부터 안 씀 — to_box가 대신) 예전 'AI/Seoks App/리포트/<YYYY-MM>/' 올리기."""
    import shutil, subprocess
    tok = os.environ.get('GDRIVE_RCLONE_TOKEN')
    if not tok or not shutil.which('rclone'):
        return None
    env = dict(os.environ, RCLONE_CONFIG_GDRIVE_TYPE='drive', RCLONE_CONFIG_GDRIVE_SCOPE='drive', RCLONE_CONFIG_GDRIVE_TOKEN=tok)
    if os.environ.get('GDRIVE_CLIENT_ID'):
        env.update(RCLONE_CONFIG_GDRIVE_CLIENT_ID=os.environ['GDRIVE_CLIENT_ID'],
                   RCLONE_CONFIG_GDRIVE_CLIENT_SECRET=os.environ.get('GDRIVE_CLIENT_SECRET', ''))
    dest = f'{DRIVE_PATH}/{month}'
    try:
        r = subprocess.run(['rclone', 'copy', f, f'gdrive:{dest}', '--low-level-retries', '5', '-q'], env=env,
                           capture_output=True, text=True, timeout=300)
        return f'{dest}/{os.path.basename(f)}' if r.returncode == 0 else None
    except Exception:
        return None


ANALYSIS_KINDS = [('insight', ('(In)sight', 'In)sight', 'Insight', '인사이트')), ('blog', ('블로그', 'blog.naver', 'Blog')),
                  ('news', ('속보', '번역', 'Bloomberg', 'Reuters', 'WSJ', 'CNBC', '블룸버그', '로이터'))]


def analysis(posts):
    """리포트 목록이 아닌 분석 글 중 미국 주식 말이 있는 것만 analysis/<날짜>.jsonl 로(선생님 11/29 18:20 "텔레그램에 리포트나 분석 자료들이 많으니 잘 활용").
    원문 문장은 비공개 저장소에만 두고, 지면에는 요지·출처만 쓴다(Paper 규칙)."""
    out = os.path.join(D, 'analysis')
    for p in posts:
        t = p.get('text', '')
        if not t or '📚' in t or any('stock.naver.com/research' in u for u in p['links']):
            continue
        kind = next((k for k, ws in ANALYSIS_KINDS if any(w in t for w in ws)), 'etc')
        sc = us_score('', t)
        if sc < 3:
            continue
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, f"{p['kst'][:10]}.jsonl"), 'a', encoding='utf-8') as f:
            f.write(json.dumps({'id': p['id'], 'kst': p['kst'], 'kind': kind, 'us_score': sc,
                                'text': t[:1500], 'links': p['links'][:8], 'docs': p.get('docs', [])}, ensure_ascii=False) + '\n')


def _queue(path, row):
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def save_pdfs(links, limit=int(os.environ.get("TG_PDF_LIMIT", "40"))):
    """아직 안 본 네이버 리서치 링크를 열어(크롬으로 리포트 화면을 열어 화면이 부르는 PDF 주소를 씀) 위 원문 규칙대로 가른다."""
    import asyncio, tempfile
    # 12/1 20:27 선생님 "텔레그램이나 네이버 증권 리서치에서 리포트 찾으면 구글 드라이브에 넣어주고" — 미국 아님·국내 종목도 원문을
    # 드라이브 경제 리포트함에 올린다(드라이브는 넉넉). 원장(seoks-ledger)에 남기는 원문·큐(deep/brief/mp)는 예전 규칙 그대로(미국만).
    # 국내 종목분석은 사흘 안에 처음 본 것만 연다(그 앞 것은 예전처럼 건너뜀), 미국 쪽 칸을 먼저 연다.
    cut = (dt.datetime.now(KST) - dt.timedelta(days=3)).isoformat(timespec='minutes')
    for v in links.values():
        if not v.get('pdf') and v['cat'] == 'company' and v.get('first_seen', '') < cut:
            v.update(pdf='skip', us=False, kept=False, why='국내 종목분석(사흘 지남)')
    rest = [v for v in links.values() if not v.get('pdf')]
    main_ = [v for v in rest if v['cat'] != 'company'][-limit:]
    todo = main_ + [v for v in rest if v['cat'] == 'company'][-max(0, limit - len(main_)):] if limit > len(main_) else main_
    if not todo:
        return
    try:
        box = _drive().Box(os.path.dirname(os.path.abspath(OUT)), 'tg') if _drive().remote()[0] else None
    except Exception as e:
        print('리포트함 연결 실패', type(e).__name__)
        box = None
    tmp = tempfile.mkdtemp(prefix='tgpdf-')
    now = dt.datetime.now(KST).isoformat(timespec='minutes')

    async def run():
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            b = await p.chromium.launch()
            # 12/2 O-hq-새프로젝트흐름 3: 서버 15분 시간 초과로 죽으면 links.json을 못 써서 같은 건을 매번 다시 열었다 —
            # 예산(기본 11분)이 지나면 새 건을 열지 않고 멈춰, 연 건까지 저장하고 나머지는 다음 회차로.
            t0 = time.monotonic()
            budget = int(os.environ.get('TG_PDF_BUDGET_SEC', '660'))
            for v in todo:
                if time.monotonic() - t0 > budget:
                    print(f'시간 예산 {budget}초 지남 — 남은 건은 다음 회차로')
                    break
                page_cat = 'daily' if v['cat'] in ('daily', 'market') else v['cat']
                pg = await b.new_page(locale='ko-KR')
                urls = []
                pg.on('request', lambda q: urls.append(q.url))
                try:
                    await pg.goto(f"https://stock.naver.com/research/{page_cat}/{v['nid']}", wait_until='networkidle', timeout=40000)
                    await pg.wait_for_timeout(2000)
                    title = (await pg.title()).split(' - ')[0].split(' : ')[0].strip()
                except Exception:
                    title = ''
                pdf = await naver_pdf.pdf_of(pg, urls)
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
                # 12/8 19:01 석스님 "무조건 다 받지 말고 20페이지 이상되는 미국을 설명하는 것만 10편정도" — 여기서는 후보만 남긴다.
                # 20쪽 이상·미국 = 하루 10편 후보(daily10.py가 고르고 리포트함에 올림), 모델 포트가 보이면 Street MP용으로만 남김. 나머지는 버림(리포트함에도 안 올림).
                mp_ = has_mp(_pdf_text(t))
                v['deep'] = bool(v['us'] and pages >= MIN_PAGES)
                v['kept'] = bool(v['deep'] or mp_)
                if not v['kept']:
                    v['pdf'] = 'dropped'
                    v['why'] = '20쪽 미만이거나 미국 아님 — 받지 않음(12/8 하루 10편 규칙)'
                    os.remove(t)
                    continue
                folder = os.path.join(OUT, day[:7])
                os.makedirs(folder, exist_ok=True)
                name = re.sub(r'[\\/:*?"<>|\s]+', '_', f"{day}_{v['cat']}_{v['nid']}_{v['title']}")[:120] + '.pdf'
                f = os.path.join(folder, name)
                os.replace(t, f)
                v['pdf'] = os.path.relpath(f, OUT)
                v['mp'] = mp_
                v['drive'] = None   # 리포트함 올리기는 daily10.py가 고른 10편만
                row = {'key': f"{v['cat']}/{v['nid']}", 'day': day, 'title': v['title'], 'pages': pages,
                       'pdf': v['pdf'], 'drive': None, 'mp': v['mp'], 'queued': now}
                if v['deep']:
                    _queue(DEEP_Q, row)
                if v['mp']:
                    _queue(MP_Q, row)
            await b.close()
    asyncio.run(run())
    kept = sum(1 for v in todo if v.get('kept'))
    deep = sum(1 for v in todo if v.get('deep'))
    print(f"링크 {len(todo)}건 확인 — 원문 보관(미국) {kept}건(깊은 분석 {MIN_PAGES}쪽 이상 {deep}·요지 {kept - deep}), "
          f"드라이브 리포트함 {sum(1 for v in todo if v.get('drive') and not str(v['drive']).startswith('dup:'))}건(이미 있음 {sum(1 for v in todo if str(v.get('drive') or '').startswith('dup:'))}), 모델 포트 {sum(1 for v in todo if v.get('mp'))}건, "
          f"버림 {sum(1 for v in todo if v.get('pdf') == 'dropped')}건, PDF 없음 {sum(1 for v in todo if v.get('pdf') == 'none')}건")


if __name__ == '__main__':
    main()
