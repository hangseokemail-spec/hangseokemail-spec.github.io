#!/usr/bin/env python3
"""하루 10편 — 20쪽 이상, 미국을 설명하는 리포트만 받는다(주문 O-hq-리포트10, 2026-12-08 19:01 석스님).

  "매일 리포트를 무조건 다 받지 말고 20페이지 이상되는 미국을 설명하는 것만 10편정도 받아.. 이걸 주말 포함해서 매일 10개..
   한번 받은거 또 받아서 2번 쓰는일 없게.. 그리고 그걸 잘 정리하고 논리를 만들어보자."

  python3 core/reports/daily10.py --ledger <seoks-ledger> [--n 10] [--days 2] [--no-naver] [--no-hk] [--dry]

흐름(서버, 토큰 0)
  1) 후보 모으기 — 원문을 받아 쪽수·앞 3쪽 글을 본다(쪽수는 받아야 알 수 있음). 이미 본 것(state.seen)·이미 고른 것(state.picked)은 다시 받지 않는다.
     ① 네이버 증권 리서치 투자전략·산업·경제·채권(국내종목은 제목에 미국 단서가 있을 때만) ② 텔레그램 @getfeed가 이미 받아 둔 원문(links.json — us·pages)
     ③ 한경 컨센서스 산업 목록(서울 서버, 4초 간격 — hk_big.py와 같은 길) ④ 대기열 — 전에 조건을 넘었지만 10편에 못 든 것(주말·휴일엔 여기서 채움)
  2) 조건 — 20쪽 이상 + 미국 점수 US_MIN 이상(제목·앞 3쪽의 미국 말·미국 티커) + 정기물(데일리·모닝·코멘트) 아님.
  3) 고르기 — 관심 축 7편 · 그 밖 3편(편협 막기, SOURCES 2-7), 같은 증권사 3편·같은 축 3편까지. 순서: 미국 점수 → 쪽수 → 화자 명부 → 최신.
     증권사 다양성(12/8 석스님): 첫 바퀴는 한 증권사 1편, 최근 7일에 덜 나온 증권사에 가산, 모자라면 같은 증권사 3편까지 채움.
     같은 리포트가 두 길로 오면 '증권사 앞 두 글자 + 제목' 정규화로 하나로 본다. **한 번 고른 리포트는 다시 고르지 않는다.**
  4) 받기 — 고른 10편만 드라이브 'AI/경제 리포트함'에 올리고(drive.Box — md5 중복이면 안 올림), 전문 글을 서버 share/reports/text/<id>.txt로 뽑는다
     → 다음 단계 card.py(리포트 카드, 한 번 읽고 모두가 공유)가 읽는다.
  5) 기록(비공개 seoks-ledger) — reports/daily10/<날짜>.json(그날 10편) · reports/daily10/state.json(picked·pool·seen).
     조건을 넘지 못한 원문은 지운다(서버 임시 폴더만 — 리포트함·반영완료에서는 아무것도 지우지 않음).
공개 저장소에는 아무것도 쓰지 않는다(제목·증권사도 비공개 원장에만 — 공개 Lens 파일은 lens.py가 우리 말로 따로 만든다).
"""
import argparse, asyncio, datetime as dt, gzip, hashlib, html, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))   # 이 파일이 든 허브(비용 기록·공개 Lens를 같은 저장소에 커밋)
sys.path.insert(0, HERE)

KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)
TODAY = NOW.strftime('%Y-%m-%d')
MIN_PAGES = int(os.environ.get('PICK_MIN_PAGES', '20'))
US_MIN = int(os.environ.get('PICK_US_MIN', '16'))   # 앞 3쪽에 미국 말·티커 16번 이상(12/8 시험: 미국 비중 큰 리포트가 16~45)
STORE = os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'share', 'reports')
POOL_DAYS = 21            # 대기열은 21일까지(그보다 오래된 리포트는 고르지 않음)
SEEN_DAYS = 60
BROKER_CAP, AXIS_CAP = 3, 3
AXIS_N = 7                # 관심 축 7 · 그 밖 3

NAVER_CATS = [('invest', 'invest', '투자전략'), ('industry', 'industry', '산업분석'), ('economy', 'economy', '경제분석'),
              ('debenture', 'debenture', '채권분석'), ('company', 'company', '국내종목')]
PERIODIC = re.compile(r'데일리|Daily|DAILY|모닝|Morning|MORNING|코멘트|Comment|장마감|마감\s*시황|일일|Weekly\s*Brief|주간\s*시황', re.I)
US_T = re.compile(r'미국|US\b|U\.S\.|글로벌|Global|GLOBAL|해외|S&P|나스닥|NASDAQ|연준|Fed|FOMC|빅테크|엔비디아|NVIDIA|월가|달러|트럼프|관세', re.I)
US_WORDS = ['미국', 'S&P', 'S&P500', '나스닥', 'NASDAQ', 'Nasdaq', '다우', '연준', 'FOMC', 'Fed', '파월', '월가', '빅테크', '매그니피센트',
            'M7', '하이퍼스케일러', '해외주식', '글로벌 주식', 'NYSE', 'ADR', '엔비디아', '애플', '마이크로소프트', '테슬라', '알파벳', '구글',
            '아마존', '메타', '브로드컴', '오픈AI', 'OpenAI', '트럼프', '관세', '미 국채', '달러', '실리콘밸리']
TICK = re.compile(r'\(([A-Z]{1,5})(?:\s*US)?\)|\b([A-Z]{2,5})\s+US\b|\b(?:NASDAQ|NYSE):\s*[A-Z]{1,5}')
# 관심 축(SOURCES 2-7) — 7편은 여기서, 3편은 그 밖(새 테마·돈의 흐름)
AXES = {
    'ai_infra': r'반도체|HBM|D램|DRAM|낸드|NAND|메모리|파운드리|데이터\s*센터|데이터센터|GPU|AI\s*인프라|엔비디아|NVIDIA|브로드컴|TSMC|ASML|장비|광통신|네트워킹|냉각|액침|전력기기|변압기|CXL|ASIC|하이퍼스케일',
    'energy': r'전력망|전력\s*수요|원전|원자력|SMR|가스|LNG|연료전지|에너지|유틸리티|송배전|발전',
    'defense': r'방산|방위|국방|우주|로켓|위성|드론',
    'software': r'소프트웨어|SaaS|사이버|보안|에이전트|Agent|AI\s*활용|클라우드|플랫폼',
    'health': r'헬스케어|바이오|신약|제약|비만|GLP|의료|임상',
}
AXIS_RE = {k: re.compile(v, re.I) for k, v in AXES.items()}
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'}
HK = 'https://consensus.hankyung.com'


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


def norm(s):
    return re.sub(r'[^0-9A-Za-z가-힣]', '', html.unescape(s or '')).lower()


def broker_stem(b):
    return re.sub(r'(금융)?(투자)?증권$|리서치$', '', (b or '').strip())


def same_key(broker, title):
    """두 길(네이버·텔레그램·한경·대기열)로 온 같은 리포트를 하나로 — 증권사 앞 두 글자 + 제목 앞 24글자."""
    return norm(broker_stem(broker))[:2] + ':' + norm(title)[:24]


def pdf_pages(path):
    try:
        out = subprocess.run(['pdfinfo', path], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r'^Pages:\s+(\d+)', out, re.M)
        return int(m.group(1)) if m else 0
    except Exception:
        return 0


def pdf_text(path, last=None):
    cmd = ['pdftotext', '-layout'] + (['-l', str(last)] if last else []) + [path, '-']
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=120).stdout
    except Exception:
        return ''


def us_score(title, head):
    s = (title or '') + '\n' + (head or '')
    return sum(s.count(w) for w in US_WORDS) + len(TICK.findall(head or '')) + (8 if US_T.search(title or '') else 0)


def axis_of(title, head):
    s = (title or '') + ' ' + (title or '') + ' ' + (head or '')[:4000]
    hits = {k: len(r.findall(s)) for k, r in AXIS_RE.items()}
    k, n = max(hits.items(), key=lambda x: x[1])
    return k if n >= 3 else 'other'


def speakers():
    sp = jload(os.path.join(HUB, 'core', 'voices', 'speakers.json'), {}).get('speakers', [])
    return [x for x in sp if x.get('org') and x.get('name') and x.get('group') in ('kr_best', 'watch', 'global_guru')]


def speaker_hit(sp, broker, head):
    b = broker_stem(broker)
    return [x['name'] for x in sp if broker_stem(x['org']) and broker_stem(x['org']) in (b or '') and x['name'] in (head or '')[:6000]]


def fetch(url, timeout=60, headers=None):
    req = urllib.request.Request(url, headers=headers or UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# ───────────────────────── 후보 ─────────────────────────
class Cand(dict):
    pass


def examine(path, meta, sp):
    """받은 원문 하나 → 후보 dict(조건을 넘었나 ok 포함). 원문은 지우지 않는다(부른 쪽이 정함)."""
    pages = meta.get('pages') or pdf_pages(path)
    head = pdf_text(path, last=3) if pages >= MIN_PAGES else ''
    sc = us_score(meta.get('title'), head) if head else 0
    c = Cand(meta)
    c.update(pages=pages, us=sc, axis=axis_of(meta.get('title'), head) if head else 'other',
             periodic=bool(PERIODIC.search(meta.get('title') or '')), at=NOW.isoformat(timespec='minutes'))
    if head:
        who = speaker_hit(sp, meta.get('broker'), head)
        if who:
            c['speakers'] = who
    c['ok'] = bool(pages >= MIN_PAGES and sc >= US_MIN and not c['periodic'])
    if meta.get('cat') == '국내종목' and sc < US_MIN * 2:   # 국내 종목 리포트는 미국 비중이 아주 클 때만
        c['ok'] = False
    return c


def from_backlog(ledger, st):
    """report-keep(12/8까지)·지난 회차가 서버에 받아 둔 20쪽 이상 원문 — 대기열 후보(새로 받지 않음)."""
    idx = jload(os.path.join(ledger, 'reports', 'keep', 'index.json'), {}).get('kept', {})
    cut = (NOW - dt.timedelta(days=POOL_DAYS)).strftime('%Y-%m-%d')
    out = []
    for key, r in idx.items():
        if (r.get('pages') or 0) < MIN_PAGES or str(r.get('date', '')) < cut or not r.get('server_pdf'):
            continue
        out.append({'key': key, 'title': r.get('title'), 'broker': r.get('broker'), 'date': r.get('date'), 'cat': r.get('cat'),
                    'pages': r.get('pages'), 'url': r.get('url'), 'src': 'naver(보관)',
                    'path': os.path.join(STORE, 'keep', r['server_pdf']), 'drive': r.get('drive')})
    return out


def from_telegram(ledger):
    L = jload(os.path.join(ledger, 'reports', 'telegram', 'getfeed', 'links.json'), {})
    cut = (NOW - dt.timedelta(days=POOL_DAYS)).strftime('%Y-%m-%d')
    out = []
    for v in L.values():
        p = v.get('pdf')
        if not v.get('us') or (v.get('pages') or 0) < MIN_PAGES or not p or p in ('skip', 'none', 'dropped') or str(v.get('day', '')) < cut:
            continue
        ko = {c[0]: c[2] for c in NAVER_CATS}
        out.append({'key': f"{v['cat']}/{v['nid']}", 'title': v.get('title'), 'broker': v.get('broker'), 'date': v.get('day'),
                    'cat': ko.get(v['cat'], v['cat']), 'pages': v.get('pages'), 'src': 'telegram',
                    'url': f"https://stock.naver.com/research/{'daily' if v['cat'] == 'market' else v['cat']}/{v['nid']}",
                    'path': os.path.join(ledger, 'reports', p), 'drive': v.get('drive')})
    return out


def from_naver(st, days, tmp, limit=60):
    """네이버 목록 → 아직 안 본 것 중 받을 만한 것의 원문 받기(쪽수는 받아야 앎)."""
    import keep  # 같은 폴더 — scan·pdf_urls(헤드리스 크롬, SOURCES 2-1)
    since = (NOW - dt.timedelta(days=days)).strftime('%Y-%m-%d')
    rows = []
    for page_cat, api, cat_ko in NAVER_CATS:
        try:
            for it in asyncio.run(keep.scan(page_cat, api, since, 6)):
                key = f"{page_cat}/{it['nid']}"
                t = (it.get('title') or '').strip()
                if key in st['seen'] or key in st['picked'] or PERIODIC.search(t):
                    continue
                if page_cat == 'company' and not US_T.search(t):
                    continue
                rows.append({'key': key, 'nid': str(it['nid']), 'title': t, 'broker': it.get('brokerName', ''), 'date': str(it.get('writeDate')),
                             'cat': cat_ko, 'url': f'https://stock.naver.com/research/{page_cat}/{it["nid"]}', 'src': 'naver'})
        except Exception as e:  # noqa: BLE001
            print(f'네이버 {cat_ko}: 목록 실패 {type(e).__name__}')
    rows.sort(key=lambda r: (0 if US_T.search(r['title']) else 1, r['date']), reverse=False)
    rows = rows[:limit]
    urls = asyncio.run(keep.pdf_urls(rows)) if rows else {}
    out = []
    for r in rows:
        u = urls.get(r['nid'])
        if not u:
            st['seen'][r['key']] = {'at': TODAY, 'why': 'PDF 없음'}
            continue
        p = os.path.join(tmp, re.sub(r'\W', '_', r['key']) + '.pdf')
        try:
            open(p, 'wb').write(fetch(u))
        except Exception:  # noqa: BLE001
            continue
        r['path'], r['pdf_url'] = p, u
        out.append(r)
    return out


def from_hk(st, days, tmp, limit=14):
    """한경 컨센서스 산업(IN)·시장(MA) 목록 → 미국 단서가 있는 제목만 원문 받기(4초 간격, 403·429 두 번이면 멈춤)."""
    import hk_big
    sd, ed = (NOW - dt.timedelta(days=days)).strftime('%Y-%m-%d'), TODAY
    out, blocked = [], 0
    for rt in ('IN', 'MA'):
        try:
            q = {'sdate': sd, 'edate': ed, 'now_page': 1, 'search_value': '', 'report_type': rt, 'pagenum': 80, 'search_text': '', 'business_code': ''}
            page = hk_big.get(HK + '/analysis/list?' + urllib.parse.urlencode(q))
        except hk_big.Blocked:
            print('한경 목록 막힘'); return out
        except Exception as e:  # noqa: BLE001
            print('한경 목록 실패', rt, type(e).__name__); continue
        time.sleep(hk_big.GAP)
        for idx, _n1, _n2, title in hk_big.rows_of(page):
            key = f'hk:{idx}'
            if key in st['seen'] or key in st['picked'] or not title or PERIODIC.search(title) or not US_T.search(title):
                continue
            if len(out) >= limit:
                break
            near = page[page.find(f'report_idx={idx}'):][:1500]
            bro = re.search(r'<td[^>]*>\s*([가-힣A-Za-z&]+(?:증권|투자|리서치))\s*</td>', near)
            day = re.search(r'(20\d\d[-.]\d\d[-.]\d\d)', page[max(0, page.find(f'report_idx={idx}') - 600):page.find(f'report_idx={idx}')])
            p = os.path.join(tmp, f'hk_{idx}.pdf')
            try:
                b = hk_big.get(f'{HK}/analysis/downpdf?report_idx={idx}', binary=True)
                blocked = 0
            except hk_big.Blocked:
                blocked += 1
                if blocked >= 2:
                    print('한경 원문 막힘 — 멈춤'); return out
                time.sleep(hk_big.GAP * 4); continue
            except Exception:  # noqa: BLE001
                continue
            time.sleep(hk_big.GAP)
            if not b.startswith(b'%PDF'):
                continue
            open(p, 'wb').write(b)
            out.append({'key': key, 'title': title, 'broker': bro.group(1) if bro else '', 'date': (day.group(1).replace('.', '-') if day else TODAY),
                        'cat': '산업분석' if rt == 'IN' else '투자전략', 'url': f'{HK}/analysis/downpdf?report_idx={idx}', 'src': 'hankyung', 'path': p})
    return out


# ───────────────────────── 고르기 ─────────────────────────
def recent_brokers(D, days=7):
    """최근 7일 하루 10편에 든 증권사(앞 두 글자)별 편수 — 덜 나온 증권사를 먼저 고르려고(12/8 석스님 증권사 다양성)."""
    cnt = {}
    for i in range(1, days + 1):
        day = (NOW - dt.timedelta(days=i)).strftime('%Y-%m-%d')
        for r in jload(os.path.join(D, f'{day}.json'), {}).get('picks', []):
            b = broker_stem(r.get('broker'))[:2]
            if b:
                cnt[b] = cnt.get(b, 0) + 1
    return cnt


def rank(c, recent=None):
    rec = 1.0 if str(c.get('date', '')) >= (NOW - dt.timedelta(days=3)).strftime('%Y-%m-%d') else 0.0
    # 증권사 다양성(12/8 석스님 "각 증권사마다 각자의 뷰가 있으니.. 다양성을 위해서"): 최근 7일에 덜 나온 증권사에 가산
    seen_n = (recent or {}).get(broker_stem(c.get('broker'))[:2], 0)
    div = 1.0 if seen_n == 0 else 0.5 if seen_n <= 2 else 0.0
    return (rec, min(c['us'], 80) / 80 * 3 + min(c['pages'], 80) / 80 * 1.5 + (1.0 if c.get('speakers') else 0) + rec * 2 + div,
            str(c.get('date', '')))


def choose(cands, n, recent=None):
    cands = sorted(cands, key=lambda c: rank(c, recent), reverse=True)
    picks, by_b, by_a, seen = [], {}, {}, set()
    cap = [1]   # 첫 바퀴는 한 증권사 1편, 모자라면 BROKER_CAP까지

    def can(c, axis_quota):
        b = broker_stem(c.get('broker'))[:2]
        if c['same'] in seen or by_b.get(b, 0) >= cap[0]:
            return False
        if c['axis'] != 'other' and by_a.get(c['axis'], 0) >= AXIS_CAP:
            return False
        if axis_quota == 'axis' and c['axis'] == 'other':
            return False
        if axis_quota == 'other' and c['axis'] != 'other':
            return False
        return True

    def take(c):
        picks.append(c); seen.add(c['same'])
        b = broker_stem(c.get('broker'))[:2]
        by_b[b] = by_b.get(b, 0) + 1
        by_a[c['axis']] = by_a.get(c['axis'], 0) + 1

    n_axis = round(n * AXIS_N / 10)
    for cap[0] in (1, BROKER_CAP):
        for quota, k in (('axis', n_axis), ('other', n - n_axis)):
            for c in cands:
                if sum(1 for p in picks if (p['axis'] != 'other') == (quota == 'axis')) >= k:
                    break
                if can(c, quota):
                    take(c)
    for c in cands:   # 한쪽이 모자라면 다른 쪽으로 채움
        if len(picks) >= n:
            break
        if can(c, None):
            take(c)
    return picks


def pick_id(c):
    h = hashlib.md5((c.get('key') or c['same']).encode()).hexdigest()[:6]
    return f"{str(c.get('date', TODAY)).replace('-', '')[:8]}-{h}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--n', type=int, default=10)
    ap.add_argument('--days', type=int, default=2)
    ap.add_argument('--no-naver', action='store_true')
    ap.add_argument('--no-hk', action='store_true')
    ap.add_argument('--dry', action='store_true', help='고르기까지만(올리기·글 뽑기·기록 안 함)')
    ap.add_argument('--check', action='store_true', help='오늘 10편을 이미 골랐으면 0(skip_if)')
    a = ap.parse_args()
    D = os.path.join(a.ledger, 'reports', 'daily10')
    day_p = os.path.join(D, f'{TODAY}.json')
    if a.check:
        sys.exit(0 if len(jload(day_p, {}).get('picks', [])) >= a.n else 1)
    st = jload(os.path.join(D, 'state.json'), {'about': 'core/reports/daily10.py — picked(고른 것, 다시 안 고름)·pool(조건 넘은 대기열)·seen(본 것)',
                                             'picked': {}, 'pool': {}, 'seen': {}})
    for k in ('picked', 'pool', 'seen'):
        st.setdefault(k, {})
    picked_same = {v.get('same') for v in st['picked'].values()}
    done_today = jload(day_p, {}).get('picks', [])
    need = a.n - len(done_today)
    if need <= 0:
        print(f'오늘 {len(done_today)}편 이미 고름 — 할 일 없음'); return
    sp = speakers()
    tmp = tempfile.mkdtemp(prefix='pick-')
    cands = {}

    def add(c, keep_file):
        c['same'] = same_key(c.get('broker'), c.get('title'))
        if c['key'] in st['picked'] or c['same'] in picked_same:
            return
        if c.get('ok'):
            c['keep_file'] = keep_file
            old = cands.get(c['same'])
            if not old or (c.get('src') != 'hankyung' and old.get('src') == 'hankyung'):
                cands[c['same']] = c

    # ④ 대기열(지난 회차가 조건을 넘긴 것) — 원문이 서버에 남아 있을 때만
    for k, c in list(st['pool'].items()):
        if str(c.get('date', '')) < (NOW - dt.timedelta(days=POOL_DAYS)).strftime('%Y-%m-%d') or not os.path.exists(c.get('path') or ''):
            st['pool'].pop(k, None); continue
        add(Cand(c), True)
    # 보관분·텔레그램 원문(이미 받아 둠 — 새로 안 받음, 미국 점수만 다시)
    for meta in from_backlog(a.ledger, st) + from_telegram(a.ledger):
        if meta['key'] in st['seen'] or meta['key'] in st['picked'] or not os.path.exists(meta['path']):
            continue
        c = examine(meta['path'], meta, sp)
        st['seen'][meta['key']] = {'at': TODAY, 'pages': c['pages'], 'us': c['us'], 'ok': c['ok']}
        add(c, True)
    # ①③ 새로 받기
    fresh = []
    if not a.no_naver:
        fresh += from_naver(st, a.days, tmp)
    if not a.no_hk:
        fresh += from_hk(st, a.days, tmp)
    for meta in fresh:
        c = examine(meta['path'], meta, sp)
        st['seen'][meta['key']] = {'at': TODAY, 'pages': c['pages'], 'us': c['us'], 'ok': c['ok']}
        if c['ok']:   # 대기열에 둘 수 있게 서버 보관 폴더로 옮김
            dst = os.path.join(STORE, 'pick', TODAY[:7], re.sub(r'\W', '_', meta['key']) + '.pdf')
            if not a.dry:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.move(meta['path'], dst)
                c['path'] = dst
        add(c, True)

    chosen = choose(list(cands.values()), need, recent_brokers(D))
    print(f"후보(조건 넘음) {len(cands)} · 새로 받은 원문 {len(fresh)} · 고름 {len(chosen)}/{need}")
    for c in chosen:
        print(f"  [{c['axis']}] {c.get('date')} {c.get('broker')} {str(c.get('title'))[:46]} ({c['pages']}쪽, 미국 {c['us']}, {c.get('src')})")
    if a.dry:
        shutil.rmtree(tmp, ignore_errors=True); return

    import drive
    try:
        box = drive.Box(a.ledger, 'pick') if drive.remote()[0] else None
    except Exception as e:  # noqa: BLE001
        print('리포트함 연결 실패', type(e).__name__); box = None
    out = []
    for c in chosen:
        pid = pick_id(c)
        txt = pdf_text(c['path'])
        tp = os.path.join(STORE, 'text', TODAY[:7], pid + '.txt')
        os.makedirs(os.path.dirname(tp), exist_ok=True)
        open(tp, 'w', encoding='utf-8').write(txt)
        dname = c.get('drive')
        if box is not None and not (dname and not str(dname).startswith('dup:') and str(dname) not in ('None', '')):
            try:
                dname = box.put(c['path'], drive.drive_name(c.get('date'), c.get('broker'), c.get('title')), '하루 10편',
                                key=c['key'], meta={'broker': c.get('broker', ''), 'pages': c['pages'], 'us': c['us'], 'pick': pid})
            except Exception as e:  # noqa: BLE001
                print('리포트함 올리기 실패', pid, type(e).__name__)
        row = {'id': pid, 'key': c['key'], 'same': c['same'], 'title': c.get('title'), 'broker': c.get('broker'), 'date': c.get('date'),
               'cat': c.get('cat'), 'pages': c['pages'], 'us': c['us'], 'axis': c['axis'], 'src': c.get('src'), 'url': c.get('url'),
               'speakers': c.get('speakers', []), 'drive': dname, 'pdf': c['path'], 'text': os.path.relpath(tp, STORE),
               'chars': len(txt), 'picked_at': NOW.isoformat(timespec='minutes')}
        out.append(row)
        st['picked'][c['key']] = {'id': pid, 'same': c['same'], 'date': TODAY, 'title': c.get('title')}
        st['pool'].pop(c['key'], None)
    # 조건은 넘었지만 못 든 것 → 대기열(주말·휴일 몫)
    for c in cands.values():
        if c['key'] not in st['picked'] and c.get('path') and os.path.exists(c['path']):
            st['pool'][c['key']] = {k: c.get(k) for k in ('key', 'title', 'broker', 'date', 'cat', 'pages', 'us', 'axis', 'src', 'url', 'path', 'speakers', 'drive', 'ok')}
    cut = (NOW - dt.timedelta(days=SEEN_DAYS)).strftime('%Y-%m-%d')
    st['seen'] = {k: v for k, v in st['seen'].items() if v.get('at', '') >= cut}
    st['updated'] = NOW.isoformat(timespec='minutes')
    jsave(os.path.join(D, 'state.json'), st)
    rec = jload(day_p, {'date': TODAY, 'about': '그날 고른 리포트(20쪽↑·미국) — card.py가 카드를 만들고 lens.py가 논리 장부에 넣는다', 'picks': []})
    rec['picks'] = done_today + out
    rec['pool_left'] = len(st['pool'])
    rec['updated'] = NOW.isoformat(timespec='minutes')
    jsave(day_p, rec)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"오늘 {len(rec['picks'])}편 · 대기열 {len(st['pool'])}편" + (f" · 리포트함 {box.n}" if box is not None else ' · 드라이브 연결 없음'))
    if len(rec['picks']) < a.n:   # 모자라면 알림(대안: 조건 낮추기 대신 다음 회차·대기열)
        print(f'주의: {a.n}편에 못 미침({len(rec["picks"])}편) — 후보가 모자람')
    gho = os.environ.get('GITHUB_OUTPUT')
    if gho:
        open(gho, 'a').write(f"picked={len(out)}\n")


if __name__ == '__main__':
    main()
