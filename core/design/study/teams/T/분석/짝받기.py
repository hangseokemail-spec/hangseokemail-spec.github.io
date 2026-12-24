#!/usr/bin/env python3
"""선택받은 것과, 같은 표에서 뒤쪽인 평범한 것을 짝으로 받는다. 분석에만 쓰고 뱅크에는 넣지 않는다. 눈으로 고르지 않는다.
  python3 짝받기.py movie|deck|site|mag 나갈폴더 [--n 420]
movie  영화진흥위원회 월별 박스오피스(누적 관객). 인기: 해마다 관객이 많은 차례. 평범: 같은 해 관객이 가운데 아래이면서 상영관 30곳을 넘긴 영화 가운데 개봉일이 가장 가까운 것
deck   Speaker Deck 갈래별 목록. 목록 한 쪽(같은 갈래, 비슷한 날) 안에서 조회가 가장 많은 것과 가운데 것. 다섯 배 넘게 벌어진 쪽만
site   CSS Design Awards 후보 목록. 목록 한 쪽(비슷한 날) 안에서 심사 점수가 가장 높은 것과 가장 낮은 것. 낮은 것도 후보에 오른 것이라 아주 나쁜 디자인은 아니다
mag    알라딘 잡지(최근 36개월)를 판매량 차례로 늘어놓은 목록. 같은 석 달에 나온 것 안에서 앞 4분의 1과 뒤 절반. 신앙지와 문제집은 뺀다. 한 잡지는 한쪽에 넷까지
       robots.txt가 정한 대로 3초씩 쉰다"""
import argparse, collections, datetime as dt, hashlib, html, json, os, re, statistics, time
import requests

S = requests.Session(); S.headers['User-Agent'] = 'Mozilla/5.0'
TODAY = str(dt.date.today())


def get(u, data=None):
    for t in range(6):
        try:
            x = S.post(u, data=data, timeout=180) if data else S.get(u, timeout=60)
            if x.status_code == 200: time.sleep(.25); return x
            if x.status_code == 404: return None
        except requests.RequestException: pass
        time.sleep(5 * 2 ** t)
    raise SystemExit(f'못 받음 {u}')


def num(s): return int(re.sub(r'\D', '', s) or 0)


class Out:
    def __init__(o, d): o.d = d; os.makedirs(f'{d}/그림', exist_ok=True); o.p = f'{d}/목록.jsonl'; o.done = {json.loads(l)['id'] for l in open(o.p, encoding='utf-8')} if os.path.exists(o.p) else set()
    def pair(o, rows):
        """둘 다 받아졌을 때만 적는다. rows: (줄, 그림 주소들) 둘"""
        got = []
        for r, us in rows:
            r['files'] = [f"그림/{r['id']}-{i + 1}.jpg" for i in range(len(us))]
            for f, u in zip(r['files'], us):
                x = get(u)
                if x is None or len(x.content) < 3000: return False
                got.append((f, x.content))
        for f, b in got:
            with open(f'{o.d}/{f}', 'wb') as h: h.write(b)
        with open(o.p, 'a', encoding='utf-8') as h: h.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r, _ in rows)
        return True


def movie(o, n):
    K = 'https://www.kobis.or.kr'; page = get(K + '/kobis/business/stat/boxs/findMonthlyBoxOfficeList.do', {'loadEnd': '0', 'searchType': 'search', 'sSearchYearFrom': '2022', 'sSearchMonthFrom': '01'}).text; M = {}
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', page, re.S):
        m = re.search(r"mstView\('movie','(\w+)'\);return false;\" title=\"([^\"]*)\"", tr)
        if not m: continue
        td = [re.sub(r'<[^>]*>|\s+', ' ', x).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)]
        q = M.setdefault(m[1], {'name': html.unescape(m[2]), 'open': td[2], 'aud': 0, 'scr': 0}); q['aud'] = max(q['aud'], num(td[7])); q['scr'] = max(q['scr'], num(td[8]))
    years = range(2022, 2027); by = collections.defaultdict(list)
    for c, q in M.items():
        if re.match(r'\d{4}-\d\d-\d\d$', q['open']) and int(q['open'][:4]) in years and q['scr'] >= 30 and q['open'] < TODAY[:8]: by[q['open'][:4]].append(c)
    print({y: len(v) for y, v in sorted(by.items())}, flush=True)
    day = lambda c: dt.date.fromisoformat(M[c]['open']).toordinal()
    def poster(c):
        t = get(K + '/kobis/business/mast/mvie/searchMovieDtl.do', {'code': c, 'titleYN': 'Y', 'isOuterReq': 'false'}).text
        m = re.search(r'class="fl thumb"[^>]*href="(/common/mast/movie/[^"]+)"', t, re.I)
        kv = {k.strip(): re.sub(r'<[^>]*>|\s+', ' ', v).strip() for k, v in re.findall(r'<dt>(.*?)</dt>\s*<dd>(.*?)</dd>', t, re.S)}
        return m and K + re.sub(r'/([^/]+)\.\w+$', r'/thumb_x640/thn_\1.jpg', m[1]), next((v for k, v in kv.items() if '요약' in k), None)
    k = 0
    for i in range(max(map(len, by.values()))):
        for y in sorted(by, reverse=True):
            v = sorted(by[y], key=lambda c: -M[c]['aud'])
            if k >= n or i >= len(v) // 4 or f'mv-{v[i]}' in o.done: continue
            mid = M[v[len(v) // 2]]['aud']; h = v[i]; pool = M[h].setdefault('_', None) or [c for c in v if M[c]['aud'] < mid and not M[c].get('used')]
            hu, hi = poster(h)
            if not hu: continue
            for c in sorted(pool, key=lambda c: abs(day(c) - day(h)))[:4]:
                M[c]['used'] = 1; cu, ci = poster(c)
                if not cu: continue
                R = [({'id': f'mv-{a}', 'side': s, 'group': '영화 포스터', 'pair': f'mv-{h}', 'name': M[a]['name'], 'maker': None, 'url': K + '/kobis/business/mast/mvie/searchMovieDtl.do?code=' + a, 'info': inf,
                       'pick': [{'by': '관객', 'value': M[a]['aud'], 'of': f'영화진흥위원회 {y}년 개봉작 누적', 'n': len(v), 'on': TODAY}, {'by': '관객 순위', 'value': v.index(a) + 1, 'of': f'{y}년 개봉작(상영관 30곳 이상)', 'n': len(v), 'on': TODAY}],
                       'since': M[a]['open'], 'shot': '포스터', 'push': f"가장 많을 때 상영관 {M[a]['scr']}곳"}, [u]) for a, s, u, inf in ((h, '인기', hu, hi), (c, '평범', cu, ci))]
                if o.pair(R): k += 1; break
            if k % 40 == 0: print('짝', k, flush=True)
    print('짝', k)


def deck(o, n, first=12):
    C = ['design', 'business', 'education', 'technology', 'science', 'research', 'marketing-seo', 'how-to-diy']; k = 0; seen = set()
    for pg in range(first, 760, 8):
        for c in C:
            if k >= n: break
            x = get(f'https://speakerdeck.com/c/{c}?page={pg}')
            if x is None: continue
            L = []
            for b in x.text.split('class="card deck-preview"')[1:]:
                i, cnt = re.search(r'data-id="(\w+)" data-slide-count="(\d+)"', b).groups(); a = re.search(r'deck-preview-link" href="([^"]+)" title="([^"]*)"', b); v = re.search(r'title="([\d,]+) views?"', b)
                if a and v and int(cnt) >= 8 and i not in seen: L.append({'i': i, 'n': int(cnt), 'u': a[1], 't': html.unescape(a[2]), 'v': num(v[1])})
            if len(L) < 8: continue
            L.sort(key=lambda q: -q['v']); h, m = L[0], L[len(L) // 2]
            if f"sd-{h['i']}" in o.done or h['v'] < 5 * max(1, m['v']) or h['v'] < 500: continue
            seen |= {h['i'], m['i']}; R = []
            for q, s in ((h, '인기'), (m, '평범')):
                t = get('https://speakerdeck.com' + q['u'])
                if t is None: break
                d = re.search(r'((?:January|February|March|April|May|June|July|August|September|October|November|December) \d{2}, \d{4})', t.text)
                R.append(({'id': f"sd-{q['i']}", 'side': s, 'group': f'발표/{c}', 'pair': f"sd-{h['i']}", 'name': q['t'], 'maker': q['u'].split('/')[1], 'url': 'https://speakerdeck.com' + q['u'],
                           'pick': [{'by': '조회', 'value': q['v'], 'of': f'Speaker Deck {c} {pg}쪽', 'n': len(L), 'on': TODAY}], 'since': str(dt.datetime.strptime(d[1], '%B %d, %Y').date()) if d else None, 'slides': q['n'], 'shot': '발표 장', 'push': None},
                          [f"https://files.speakerdeck.com/presentations/{q['i']}/slide_{j}.jpg" for j in (0, q['n'] // 3, q['n'] * 2 // 3)]))
            if len(R) == 2 and o.pair(R):
                k += 1
                if k % 20 == 0: print('짝', k, '쪽', pg, flush=True)
    print('짝', k)


def site(o, n):
    k = 0
    for pg in range(8, 740):  # 앞 쪽은 심사가 덜 끝났을 수 있어 뺀다
        if k >= n: break
        x = get(f'https://www.cssdesignawards.com/wotd-award-nominees?page={pg}'); L = []
        for b in x.text.split('<article class="single-project">')[1:]:
            im, a = re.search(r'<img src="(/cdasites/\d{4}/\d{6}/(\d{8})[^"]*)"', b), re.search(r'single-project__title"><a href="(/sites/[^/]+/(\d+)/)">(.*?)</a>', b, re.S)
            w = re.search(r'<a href="(http[^"]+)"[^>]*class="sp__project-link"', b)
            if im and a: L.append({'i': a[2], 'u': a[1], 't': html.unescape(a[3]).strip(), 'im': im[1], 'd': im[2], 'w': w and w[1]})
        if any(f"cd-{q['i']}" in o.done for q in L): k += 1; continue
        L.sort(key=lambda q: hashlib.md5(q['i'].encode()).hexdigest()); V = []
        for q in L[:8]:  # 점수는 작품 쪽에만 있다. 한 쪽 18개 가운데 해시 차례로 여덟만 연다
            t = get('https://www.cssdesignawards.com' + q['u'])
            if t is None: continue
            t = t.text.split('all-scores__modal')[0]; v = [float(m) for m in re.findall(r'judge__total-score">\s*(\d+(?:\.\d+)?)', t)]
            if len(v) >= 3: V.append(q | {'s': statistics.mean(v), 'k': len(v)})
        if pg == 8: print('첫 쪽', len(L), len(V), [round(q['s'], 2) for q in V], flush=True)
        if len(V) < 5: continue
        V.sort(key=lambda q: -q['s']); h, m = V[0], V[-1]
        if h['s'] - m['s'] < .4: continue
        R = [({'id': f"cd-{q['i']}", 'side': s, 'group': '웹사이트', 'pair': f"cd-{h['i']}", 'name': q['t'], 'maker': None, 'url': 'https://www.cssdesignawards.com' + q['u'], 'site': q['w'],
               'pick': [{'by': '심사점수', 'value': round(q['s'], 3), 'of': f"CSS Design Awards 심사위원 {q['k']}명 평균(10점)", 'n': len(V), 'on': TODAY}],
               'since': f"{q['d'][:4]}-{q['d'][4:6]}-{q['d'][6:]}", 'shot': '실제 화면', 'push': None}, ['https://www.cssdesignawards.com' + q['im']]) for q, s in ((h, '인기'), (m, '평범'))]
        if o.pair(R):
            k += 1
            if k % 20 == 0: print('짝', k, '쪽', pg, flush=True)
    print('짝', k)


def kid(o, n):
    mag(o, n, 1108, '어린이책 표지', [*range(1, 61), *range(190, 390, 3)])


def mag(o, n, cid=2913, group='잡지 표지', pages=range(1, 400)):
    S.headers['User-Agent'] = 'Mozilla/5.0 (compatible; Claude-User/1.0)'; P, seen = [], set()
    for pg in pages:
        t = get(f'https://www.aladin.co.kr/shop/wbrowse.aspx?BrowseTarget=List&ViewRowCount=50&ViewType=Detail&PublishMonth=36&Stockstatus=1&SortOrder=2&page={pg}&CID={cid}').content.decode('utf-8', 'ignore'); time.sleep(2.8); new = 0
        for j, b in enumerate(re.split(r'class="ss_book_box"\s+itemId=', t)[1:], 1):
            i = re.match(r'"(\d+)"', b); im = re.search(r'(https://image\.aladin\.co\.kr/product/[^"]+?)/cover\d+/([^"]+)"[^>]*front_cover', b) or re.search(r'(https://image\.aladin\.co\.kr/product/[^"]+?)/cover\d+/([^"]+)"', b)
            a, d, pr = re.search(r'class="bo3">(.*?)</a>', b, re.S), re.search(r'(\d{4})년 (\d+)월', b), re.search(r'([\d,]+)</span>원', b)
            if not (i and im and a and d) or i[1] in seen: continue
            seen.add(i[1]); new += 1; P.append({'i': i[1], 'at': (pg - 1) * 50 + j, 't': html.unescape(re.sub(r'<[^>]*>', '', a[1])).strip(), 'im': f'{im[1]}/cover500/{im[2]}', 'y': int(d[1]), 'm': int(d[2]), 'won': pr and num(pr[1])})
        if pg % 20 == 0: print('목록', pg, '쪽', len(P), flush=True)
        if not new: break
    N = len(P)
    for r, q in enumerate(P, 1): q['r'] = q.pop('at'); q['b'] = re.sub(r'[\d.:()\[\]].*$|\b[A-F]형.*$|\bNo\b.*$|\bVol\b.*$', '', q['t'], flags=re.I).strip()[:14]
    P = [q for q in P if not re.search(r'성경|묵상|큐티|QT|생명의 삶|신앙|선교|교회|말씀|기도|가톨릭|불교|법보|모의고사|문제|워크북|한자|파닉스|세트|기출|수능|시험', q['t'])]
    Q = collections.defaultdict(list)
    for q in P: Q[q['y'], (q['m'] - 1) // 3].append(q)
    k = 0; ch, cp = collections.Counter(), collections.Counter()
    h5 = lambda q: hashlib.md5(q['i'].encode()).hexdigest()
    for key in Q: v = Q[key]; Q[key] = (sorted(v[:len(v) // 4], key=lambda q: q['r']), sorted(v[len(v) // 2:], key=h5), len(v))
    for i in range(400):
        for (y, qt), (hot, plain, size) in Q.items():
            if k >= n or i >= len(hot) or f"al-{hot[i]['i']}" in o.done or ch[hot[i]['b']] >= 4: continue
            h = hot[i]; m = next((p for p in plain if cp[p['b']] < 4 and p['b'] != h['b'] and not p.get('used')), None)
            if not m: continue
            m['used'] = 1
            R = [({'id': f"al-{q['i']}", 'side': s, 'group': group, 'pair': f"al-{h['i']}", 'name': q['t'], 'maker': q['b'], 'url': 'https://www.aladin.co.kr/shop/wproduct.aspx?ItemId=' + q['i'],
                   'pick': [{'by': '판매 순위', 'value': q['r'], 'of': f'알라딘 {group[:-3]} 최근 36개월(최근 판매에 무게)', 'n': N, 'on': TODAY}], 'since': f"{q['y']}-{q['m']:02d}", 'price': q['won'], 'shot': '표지', 'push': None}, [q['im']]) for q, s in ((h, '인기'), (m, '평범'))]
            if o.pair(R):
                k += 1; ch[h['b']] += 1; cp[m['b']] += 1
                if k % 40 == 0: print('짝', k, flush=True)
    print('짝', k, '목록', N)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('kind', choices=['movie', 'deck', 'site', 'mag', 'kid']); p.add_argument('out'); p.add_argument('--n', type=int, default=420); p.add_argument('--first', type=int, default=12, help='deck에서 처음 볼 쪽. 모자라면 16으로 한 번 더'); a = p.parse_args()
    f = {'movie': movie, 'deck': deck, 'site': site, 'mag': mag, 'kid': kid}[a.kind]; f(Out(a.out), a.n, **({'first': a.first} if a.kind == 'deck' else {}))
