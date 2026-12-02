#!/usr/bin/env python3
"""증권사 모델 포트폴리오(Street MP) 수집기 — 코드만, 토큰 0.

네이버 증권 리서치(stock.naver.com/research) 공개 화면을 브라우저(playwright)로 열어
목록을 읽고, 시리즈별 새 호의 PDF에서 종목을 뽑아 core/mp/ 에 쌓는다.

  python3 core/mp/collect.py            # 새 호만 받아 latest.json 갱신
  python3 core/mp/collect.py --dry      # 무엇을 받을지만 출력

새 호를 못 읽으면(표 모양이 바뀜 등) core/mp/review/ 에 남기고 latest.json 은 그 시리즈를 그대로 둔다.
화~토 04:20~08:45 KST(아침 정시 창)에는 아무것도 쓰지 않고 끝낸다.
"""
import asyncio, datetime as dt, json, os, re, subprocess, sys, tempfile, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)
DRY = '--dry' in sys.argv

# 시리즈 정의 — cad: Daily/Weekly/Twice/Monthly, every: 다음 호 예상 간격(일)
SERIES = {
    'shd': dict(broker='신한', name='Shinhan Daily Picks', series_ko='Daily 신한생각 · 해외 주식 추천', cad='Daily', every=1,
                cat='daily', api='market', brokerName='신한투자증권', title=r'Daily\s*신한생각'),
    'shp': dict(broker='신한', name='Shinhan Portfolio', series_ko='참신한 자산전략 · 글로벌 주식', cad='Monthly', every=30,
                cat='invest', api='invest', brokerName='신한투자증권', title=r'참신한 자산전략'),
    'im':  dict(broker='iM', name='iM Global Watch List', series_ko='해외주식 Watch List', cad='Twice', every=14,
                cat='invest', api='invest', brokerName='iM증권', title=r'\[Global Watch\s*list\]'),
    'hn':  dict(broker='하나', name='Hana Global ETF Weekly', series_ko='ETF 트렌드 & 포트폴리오', cad='Weekly', every=7,
                cat='invest', api='invest', brokerName='하나증권', title=r'\[Global ETF\]\s*ETF 트렌드'),
}

NAMES = json.load(open(os.path.join(ROOT, 'names.json'), encoding='utf-8'))


def in_quiet_window():
    t = NOW.hour * 60 + NOW.minute
    return NOW.isoweekday() in (2, 3, 4, 5, 6) and 4 * 60 + 20 <= t <= 8 * 60 + 45


# ---------- 목록 읽기 (공개 화면을 브라우저로 열어 화면이 받아 오는 목록을 그대로 읽음) ----------
async def scan(cat, api, scrolls):
    from playwright.async_api import async_playwright
    items = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(locale='ko-KR')

        async def on(r):
            if f'/researches/v2/{api}?' in r.url:
                try:
                    for it in (await r.json()).get('items', []):
                        it.pop('content', None)
                        items[it['nid']] = it
                except Exception:
                    pass
        pg.on('response', lambda r: asyncio.ensure_future(on(r)))
        await pg.goto(f'https://stock.naver.com/research/{cat}', wait_until='networkidle', timeout=60000)
        for _ in range(scrolls):
            await pg.mouse.wheel(0, 30000)
            await pg.wait_for_timeout(900)
        await pg.wait_for_timeout(1500)
        await b.close()
    return list(items.values())


async def pdf_url(cat, nid):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(locale='ko-KR')
        urls = []
        pg.on('request', lambda r: urls.append(r.url))
        await pg.goto(f'https://stock.naver.com/research/{cat}/{nid}', wait_until='networkidle', timeout=60000)
        await pg.wait_for_timeout(2500)
        await b.close()
    return next((u for u in urls if u.endswith('.pdf')), None)


def save_pdf(data, day, broker, title):
    """REPORT_PDF_DIR(서버: 비공개 seoks-ledger/reports)이 있으면 원문을 남긴다. 공개 저장소에는 두지 않는다."""
    d = os.environ.get('REPORT_PDF_DIR')
    if not d:
        return
    name = re.sub(r'[\\/:*?"<>|\s]+', '_', f'{day}_{broker}_{title}')[:120] + '.pdf'
    folder = os.path.join(d, day[:7])
    os.makedirs(folder, exist_ok=True)
    f = os.path.join(folder, name)
    if not os.path.exists(f):
        open(f, 'wb').write(data)


def pdf_text(url, day='', broker='', title=''):
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'r.pdf')
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        data = urllib.request.urlopen(req, timeout=60).read()
        open(f, 'wb').write(data)
        save_pdf(data, day, broker, title)
        subprocess.run(['pdftotext', '-layout', f, f + '.txt'], check=True)
        return open(f + '.txt', encoding='utf-8', errors='ignore').read()


# ---------- 시리즈별 종목 뽑기 ----------
def map_names(names):
    out, miss = [], []
    for n in names:
        n = n.strip().strip(',').strip()
        if not n:
            continue
        t = NAMES.get(n) or NAMES.get(n.replace(' ', ''))
        (out if t else miss).append(t or n)
    return out, miss


def parse_shd(txt):
    i = txt.find('해외 주식 및 ETF 추천 종목')
    if i < 0:
        raise ValueError('추천 종목 칸 없음')
    lines, started = [], False
    for l in txt[i:].split('\n')[1:12]:
        if not l.strip():
            if started:
                break
            continue
        if re.match(r'^ {6,}', l):      # 오른쪽 칸(국내 추천)만 있는 줄
            continue
        started = True
        lines.append(re.split(r' {6,}', l.strip())[0])
    names = []
    for part in re.findall(r'\[(?:주식|ETF)\]([^\[]*)', ' '.join(lines)):
        names += part.split(',')
    return map_names(names)


def parse_shp(txt, issued):
    i = txt.find('포트폴리오: ② 글로벌 주식')
    if i < 0:
        raise ValueError('② 글로벌 주식 칸 없음')
    lines = txt[i:].split('\n')
    names, dates, on = [], {}, False
    for l in lines[:90]:
        if '미국/선진' in l:
            on = True
            continue
        if not on:
            continue
        left = re.split(r' {4,}', l.strip())
        if not left or not left[0]:
            continue
        if left[0].startswith(('ETF', 'Compliance', '자료')):
            break
        if left[0] in ('중국/신흥',):
            continue
        m = re.match(r'^(.+?)\s{2,}\(?[-\d.,]+\)?', l.strip())
        nm = (m.group(1) if m else left[0]).strip()
        d = re.search(r'(20\d\d-\d\d-\d\d)', l[:110])
        if re.search(r'[가-힣A-Za-z]', nm) and d:
            names.append(nm)
            dates[nm] = d.group(1)
    hold, miss = map_names(names)
    recent = (dt.date.fromisoformat(issued) - dt.timedelta(days=35)).isoformat()
    added = [NAMES.get(n, n) for n, d in dates.items() if d >= recent and NAMES.get(n)]
    return hold, miss, added


def parse_im(txt):
    i = txt.find('해외주식 Watch List\n')
    j = txt.find('주2:', i)
    if i < 0 or j < 0:
        raise ValueError('Watch List 표 없음')
    seen = []
    for t in re.findall(r'\(([A-Z]{1,5})\)', txt[i:j]):
        if t not in seen:
            seen.append(t)
    return seen, []


def parse_hn(txt):
    L = txt.split('\n')
    s = next(k for k, l in enumerate(L) if '편입일' in l)
    e = next(k for k in range(s, len(L)) if '주1)' in L[k])
    out = []
    for l in L[s:e]:
        m = re.match(r'\s+([A-Z]{2,5})(\s{3,}|$)', l)
        if m and m.group(1) not in out:
            out.append(m.group(1))
    if len(out) < 3:
        raise ValueError('ETF 표 없음')
    return out, []


# ---------- 쌓기 ----------
def prev_issue(sid, before):
    d = os.path.join(ROOT, sid)
    files = sorted(f for f in os.listdir(d) if f.endswith('.json') and f[:-5] < before) if os.path.isdir(d) else []
    return json.load(open(os.path.join(d, files[-1]), encoding='utf-8')) if files else None


def next_date(sid, issued):
    s = SERIES[sid]
    d = dt.date.fromisoformat(issued) + dt.timedelta(days=s['every'])
    while d.isoweekday() > 5:
        d += dt.timedelta(days=1)
    return d.isoformat()


def is_fresh(issued):
    # 전날 Bridge 발행(07:50, 주말이면 금요일) 뒤에 들어온 호 = 오늘 Brief의 '새로 나온 호'
    d = NOW.date() - dt.timedelta(days=1)
    while d.isoweekday() > 5:
        d -= dt.timedelta(days=1)
    return issued >= d.isoformat()


def main():
    if in_quiet_window():
        print('아침 정시 창이라 쓰지 않고 끝냅니다.')
        return 0
    latest_p = os.path.join(ROOT, 'latest.json')
    latest = json.load(open(latest_p, encoding='utf-8')) if os.path.exists(latest_p) else {'series': []}
    cur = {s['id']: s for s in latest.get('series', [])}
    lists = {}
    report = []
    for sid, s in SERIES.items():
        key = (s['cat'], s['api'])
        if key not in lists:
            lists[key] = asyncio.run(scan(s['cat'], s['api'], 8 if s['api'] == 'market' else 40))
        cand = sorted([x for x in lists[key] if x.get('brokerName') == s['brokerName'] and re.search(s['title'], x.get('title', ''), re.I)],
                      key=lambda x: (x['writeDate'], int(x['nid'])), reverse=True)
        if not cand:
            report.append(f'{sid}: 목록에 새 호 없음')
            continue
        top = cand[0]
        issued = top['writeDate']
        if sid in cur and cur[sid].get('issued', '') >= issued:
            report.append(f'{sid}: 그대로({issued})')
            continue
        url = f"https://stock.naver.com/research/{s['cat']}/{top['nid']}"
        if DRY:
            report.append(f'{sid}: 새 호 {issued} {top["title"]}')
            continue
        try:
            txt = pdf_text(asyncio.run(pdf_url(s['cat'], top['nid'])), issued, s['broker'], top['title'])
            added_hint = None
            if sid == 'shd':
                hold, miss = parse_shd(txt)
            elif sid == 'shp':
                hold, miss, added_hint = parse_shp(txt, issued)
            elif sid == 'im':
                hold, miss = parse_im(txt)
            else:
                hold, miss = parse_hn(txt)
            old = prev_issue(sid, issued)
            if miss or len(hold) < 3 or (old and abs(len(hold) - len(old['holdings'])) > max(6, len(old['holdings']) // 2)):
                raise ValueError(f'확인 필요 — 못 바꾼 이름 {miss}, 종목 수 {len(hold)}')
        except Exception as e:
            os.makedirs(os.path.join(ROOT, 'review'), exist_ok=True)
            json.dump({'id': sid, 'issued': issued, 'url': url, 'title': top['title'], 'error': str(e)},
                      open(os.path.join(ROOT, 'review', f'{sid}-{issued}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            report.append(f'{sid}: 읽기 실패 {issued} — {e}')
            continue
        old = prev_issue(sid, issued)
        if added_hint is not None and not old:
            added, dropped = added_hint, []
        else:
            oh = old['holdings'] if old else []
            added = [t for t in hold if t not in oh] if old else []
            dropped = [t for t in oh if t not in hold]
        rec = {'id': sid, 'issued': issued, 'holdings': hold, 'added': added, 'dropped': dropped, 'url': url}
        os.makedirs(os.path.join(ROOT, sid), exist_ok=True)
        json.dump(rec, open(os.path.join(ROOT, sid, f'{issued}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        cur[sid] = {'id': sid, **{k: s[k] for k in ('broker', 'name', 'series_ko', 'cad')}, 'issued': issued,
                    'next': next_date(sid, issued), **{k: rec[k] for k in ('holdings', 'added', 'dropped', 'url')}}
        report.append(f'{sid}: 새 호 {issued} — {len(hold)}종목, 편입 {len(added)}, 편출 {len(dropped)}')
    if DRY:
        print('\n'.join(report))
        return 0
    for sid, x in cur.items():
        x['fresh'] = is_fresh(x['issued'])
        if sid in SERIES and not x.get('next'):
            x['next'] = next_date(sid, x['issued'])
    order = list(SERIES)
    latest = {'updated': NOW.isoformat(timespec='minutes'), 'series': sorted(cur.values(), key=lambda x: order.index(x['id']) if x['id'] in order else 99)}
    json.dump(latest, open(latest_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'at': NOW.isoformat(timespec='minutes'), 'report': report}, open(os.path.join(ROOT, 'last_run.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\n'.join(report))
    return 0


if __name__ == '__main__':
    sys.exit(main())
