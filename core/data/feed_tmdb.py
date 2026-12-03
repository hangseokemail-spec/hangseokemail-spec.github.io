#!/usr/bin/env python3
"""media-tmdb — TMDB(영화·드라마 정보)를 공동 데이터 풀에 (단골 책방 편지 20261203-0808, 2026-12-03).

서버가 일요일 19:30 KST 한 번(단골 책방 예약 20:41 전) 받는다.
  ① 비공개 seoks-ledger docs/dangol/video_titles.json(영상 후보) 하나하나 → TMDB id·평점·투표 수·인기도·장르·한국 볼 곳
  ② 한국 기준 이번 주 인기: trending/week(영화·드라마) 각 40편 + discover(watch_region=KR, 정액제) 각 40편, 같은 항목
  ③ 장르 풀(단골 편지 20261203-1350, 선생님 "장르별로도 10개씩 나와야지.. 풀을 충분히 늘려놔"):
     국내/해외 × 영화/드라마 네 칸 × 장르마다 discover 투표 수 상위 30 + 최근 2년 인기 상위 15 → pool
     (Kids·Reality·Talk·News·Soap 장르 작품은 뺌 — 성인용 서가). --no-pool이면 건너뜀
  ④ 덧붙임(선생님 12/3 14시 "영화는 관객수, 블로그 등의 리뷰 … 이런 정보 써"): 모든 작품 줄에
     kobis_audience(극장 누적 관객 — snap/kobis/audience.json, feed_kobis.py가 먼저 만듦) ·
     naver_blog(네이버 블로그 '"제목" 영화/드라마 후기' 글 수 — 입소문 크기, NAVER_CLIENT_ID·SECRET 있을 때만)
저장: 비공개 seoks-ledger snap/tmdb/latest.json + snap/tmdb/<YYYY-MM-DD>.json(작품 목록은 비공개에만)
      허브 core/data/tmdb/status.json(받은 수·실패 수·시각만 — 작품 이름 없음)
쓰는 곳(consumers.json sources.tmdb): 단골 책방 영상 탭 점수.

환경: TMDB_API_KEY(서버 비밀값, v3 짧은 키). 키 값은 어디에도 쓰지 않는다(오류 메시지에 섞여 오면 지움).
    python3 core/data/feed_tmdb.py --ledger <seoks-ledger 작업본> [--status core/data/tmdb/status.json] [--top 40]
"""
import argparse
import datetime as dt
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.error
import urllib.parse
import urllib.request

API = 'https://api.themoviedb.org/3/'
LANG = 'ko-KR'
KEY = ''
CALLS = {'n': 0, 'fail': 0}
LOCK = threading.Lock()

# ③ 장르 풀 — TMDB 장르 id
POOL_GENRES = {
    'movie': {28: '액션', 12: '모험', 16: '애니메이션', 35: '코미디', 80: '범죄', 99: '다큐', 18: '드라마', 10751: '가족',
              14: '판타지', 36: '역사', 9648: '미스터리', 878: 'SF', 53: '스릴러', 10752: '전쟁'},
    'tv': {10759: '액션&어드벤처', 16: '애니메이션', 35: '코미디', 80: '범죄', 99: '다큐', 18: '드라마', 9648: '미스터리',
           10765: 'SF&판타지', 10768: '전쟁&정치'},
}
POOL_CELLS = {'kr_movie': ('movie', True), 'world_movie': ('movie', False), 'kr_tv': ('tv', True), 'world_tv': ('tv', False)}
POOL_DROP_IDS = {10762, 10763, 10764, 10766, 10767}  # Kids·News·Reality·Soap·Talk
POOL_DROP_NAMES = {'Kids', 'News', 'Reality', 'Soap', 'Talk', '키즈', '뉴스', '리얼리티', '연속극', '토크'}

# TMDB KR 제공처 이름 → 한국어 이름(없으면 원래 이름 그대로)
PROVIDER_KO = [
    ('netflix', '넷플릭스'), ('disney', '디즈니+'), ('tving', '티빙'), ('wavve', '웨이브'),
    ('coupang', '쿠팡플레이'), ('apple tv', 'Apple TV+'), ('watcha', '왓챠'), ('amazon prime', '프라임 비디오'),
    ('laftel', '라프텔'), ('u+', 'U+모바일tv'), ('naver', '네이버 시리즈온'), ('google play', '구글 플레이'),
]
COUNTRY = {'한국': 'KR', '미국': 'US', '일본': 'JP', '영국': 'GB', '중국': 'CN', '대만': 'TW', '프랑스': 'FR',
           '스페인': 'ES', '독일': 'DE', '캐나다': 'CA', '호주': 'AU', '인도': 'IN', '태국': 'TH', '홍콩': 'HK'}


def kst_now():
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)


def scrub(s):
    s = str(s or '')
    return (s.replace(KEY, '<키>') if KEY else s)[:200]


def call(path, **params):
    params = {k: v for k, v in params.items() if v not in (None, '')}
    params['api_key'] = KEY
    url = API + path + '?' + urllib.parse.urlencode(params)
    err = ''
    for i in range(3):
        with LOCK:
            CALLS['n'] += 1
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'seoks-tmdb/1', 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=25) as r:
                time.sleep(0.06)  # TMDB 한도(초당 약 50)보다 훨씬 느리게(일꾼 6명이어도 한도 안)
                return json.loads(r.read().decode('utf-8', 'replace')), None
        except urllib.error.HTTPError as e:
            err = f'HTTP {e.code}'
            if e.code in (401, 403, 404):
                break
            if e.code == 429:
                time.sleep(5 + 5 * i)
                continue
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as e:
            err = type(e).__name__
        time.sleep(1.5 + 2 * i)
    with LOCK:
        CALLS['fail'] += 1
    return None, scrub(err)


def ko_provider(name):
    low = (name or '').lower()
    for k, v in PROVIDER_KO:
        if k in low:
            return v
    return name


def providers_kr(wp):
    kr = ((wp or {}).get('results') or {}).get('KR') or {}
    out = {}
    for kind in ('flatrate', 'free', 'ads', 'rent', 'buy'):
        names = []
        for p in sorted(kr.get(kind) or [], key=lambda x: x.get('display_priority', 99)):
            n = ko_provider(p.get('provider_name'))
            if n and n not in names:
                names.append(n)
        if names:
            out[kind] = names
    return out, kr.get('link')


def detail(kind, tid):
    """kind: movie | tv → 공통 항목. 한 번 부르면 장르·평점·KR 볼 곳까지(append_to_response)."""
    d, err = call(f'{kind}/{tid}', language=LANG, append_to_response='watch/providers')
    if not d:
        return None, err
    prov, link = providers_kr(d.get('watch/providers'))
    date = d.get('release_date') if kind == 'movie' else d.get('first_air_date')
    row = {
        'tmdb_id': d.get('id'), 'kind': kind,
        'tmdb_title': d.get('title') if kind == 'movie' else d.get('name'),
        'original_title': d.get('original_title') if kind == 'movie' else d.get('original_name'),
        'date': date or None, 'year': (date or '')[:4] or None,
        'vote_average': d.get('vote_average'), 'vote_count': d.get('vote_count'),
        'popularity': d.get('popularity'),
        'genres': [g.get('name') for g in d.get('genres') or [] if g.get('name')],
        'origin_country': d.get('origin_country') or [c.get('iso_3166_1') for c in d.get('production_countries') or []],
        'original_language': d.get('original_language'),
        'kr_flatrate': prov.get('flatrate', []),
        'kr_providers': prov, 'kr_link': link,
        'poster_path': d.get('poster_path'),
        'overview': (d.get('overview') or '')[:300] or None,
    }
    if kind == 'tv':
        row['seasons'] = d.get('number_of_seasons')
        row['episodes'] = d.get('number_of_episodes')
        row['status'] = d.get('status')
    else:
        row['runtime'] = d.get('runtime')
    return row, None


def pick(results, kind, year, country):
    """검색 결과에서 연도(±1)·나라가 맞는 것을 먼저, 없으면 첫째."""
    if not results:
        return None, 'none'
    cc = COUNTRY.get((country or '').strip())

    def yr(r):
        s = r.get('release_date') if kind == 'movie' else r.get('first_air_date')
        try:
            return int((s or '')[:4])
        except ValueError:
            return None

    def cty(r):
        oc = r.get('origin_country') or []
        if cc and cc in oc:
            return True
        if cc == 'KR' and r.get('original_language') == 'ko':
            return True
        return False

    try:
        y = int(str(year)[:4])
    except (TypeError, ValueError):
        y = None
    cands = results[:10]
    for cond, tag in ((lambda r: y and yr(r) == y and (not cc or cty(r)), 'year+country'),
                      (lambda r: y and yr(r) == y, 'year'),
                      (lambda r: y and yr(r) and abs(yr(r) - y) <= 1 and (not cc or cty(r)), 'year±1'),
                      (lambda r: cc and cty(r), 'country')):
        for r in cands:
            if cond(r):
                return r, tag
    return cands[0], 'first'


def find(t):
    kind = 'tv' if (t.get('kind') or '').lower() in ('tv', 'drama', '드라마', 'series') else 'movie'
    q = (t.get('title') or '').strip()
    if not q:
        return None, kind, 'none', '제목 없음'
    yk = 'year' if kind == 'movie' else 'first_air_date_year'
    res, err = call(f'search/{kind}', query=q, language=LANG, include_adult='false', **{yk: str(t.get('year') or '')[:4]})
    rs = (res or {}).get('results') or []
    if not rs and not err:  # 연도 빼고 한 번 더(연도 표기가 다를 때)
        res, err = call(f'search/{kind}', query=q, language=LANG, include_adult='false')
        rs = (res or {}).get('results') or []
    if not rs and not err:  # 영화/드라마 구분이 틀렸을 수도
        other = 'movie' if kind == 'tv' else 'tv'
        res2, _ = call(f'search/{other}', query=q, language=LANG, include_adult='false')
        rs2 = (res2 or {}).get('results') or []
        if rs2:
            r, tag = pick(rs2, other, t.get('year'), t.get('country'))
            return r, other, tag + '(종류 바뀜)', None
    if err:
        return None, kind, 'none', err
    r, tag = pick(rs, kind, t.get('year'), t.get('country'))
    return r, kind, tag, None if r else '검색 결과 없음'


def top_list(path, n, **params):
    out, errs = [], []
    page = 1
    while len(out) < n and page <= 5:
        d, err = call(path, language=LANG, page=page, **params)
        if not d:
            errs.append(err)
            break
        for r in d.get('results') or []:
            if r.get('id') and r['id'] not in out:
                out.append(r['id'])
        if page >= (d.get('total_pages') or 1):
            break
        page += 1
    return out[:n], errs


def pool_discover(kind, kr, gid, n, recent_from=None, max_pages=4):
    """discover 한 갈래 → 조건 맞는 id 목록(최대 n). 해외는 결과에서 한국 작품을 뺌(TMDB에 '나라 제외' 칸이 없음)."""
    params = {'with_genres': gid, 'include_adult': 'false', 'without_genres': ','.join(str(x) for x in sorted(POOL_DROP_IDS)) if kind == 'tv' else None}
    if kr:
        params['with_origin_country'] = 'KR'
    if recent_from:
        params['sort_by'] = 'popularity.desc'
        params['primary_release_date.gte' if kind == 'movie' else 'first_air_date.gte'] = recent_from
        params['vote_count.gte'] = 5
    else:
        params['sort_by'] = 'vote_count.desc'
        params['vote_count.gte'] = 30
    out, err, page = [], None, 1
    while len(out) < n and page <= max_pages:
        d, err = call(f'discover/{kind}', language=LANG, page=page, **params)
        if not d:
            break
        for r in d.get('results') or []:
            if not r.get('id') or r['id'] in out:
                continue
            if set(r.get('genre_ids') or []) & POOL_DROP_IDS:
                continue
            is_kr = 'KR' in (r.get('origin_country') or []) or r.get('original_language') == 'ko'
            if not kr and is_kr:
                continue
            out.append(r['id'])
        if page >= (d.get('total_pages') or 1):
            break
        page += 1
    return out[:n], err


def build_pool(cache, top=30, recent=15, workers=6):
    since = (kst_now() - dt.timedelta(days=730)).strftime('%Y-%m-%d')
    cells, errs = {}, {}
    jobs = [(cell, kind, kr, gid, gname) for cell, (kind, kr) in POOL_CELLS.items() for gid, gname in POOL_GENRES[kind].items()]

    def one(j):
        cell, kind, kr, gid, gname = j
        a, e1 = pool_discover(kind, kr, gid, top)
        b, e2 = pool_discover(kind, kr, gid, recent, recent_from=since, max_pages=2)
        return j, a, b, e1 or e2

    with ThreadPoolExecutor(workers) as ex:
        found = list(ex.map(one, jobs))
    need = set()
    for (cell, kind, kr, gid, gname), a, b, e in found:
        ids = list(dict.fromkeys(a + b))
        cells.setdefault(cell, {})[str(gid)] = {'genre': gname, 'top': a, 'recent': [x for x in b if x not in a], 'ids': ids}
        if e and not ids:
            errs[f'{cell}:{gid}'] = e
        need.update((kind, x) for x in ids)
    todo = [k for k in need if k not in cache]

    def det(k):
        return k, detail(*k)[0]

    with ThreadPoolExecutor(workers) as ex:
        for k, row in ex.map(det, todo):
            cache[k] = row
    items, dropped = {}, set()
    for kind, tid in need:
        row = cache.get((kind, tid))
        if not row:
            continue
        if set(row.get('genres') or []) & POOL_DROP_NAMES:
            dropped.add(f'{kind}:{tid}')
            continue
        items[f'{kind}:{tid}'] = row
    for cell, (kind, kr) in POOL_CELLS.items():
        for g in cells.get(cell, {}).values():
            keep = []
            for x in g['ids']:
                row = items.get(f'{kind}:{x}')
                if not row:
                    continue
                oc = row.get('origin_country') or []
                is_kr = 'KR' in oc or (not oc and row.get('original_language') == 'ko')
                if kr == is_kr:
                    keep.append(x)
            g['top'] = [x for x in g['top'] if x in keep]
            g['recent'] = [x for x in g['recent'] if x in keep]
            g['ids'] = keep
            g['n'] = len(keep)
    used = {f'{POOL_CELLS[c][0]}:{x}' for c, gs in cells.items() for g in gs.values() for x in g['ids']}
    items = {k: v for k, v in items.items() if k in used}
    counts = {c: {g['genre']: g['n'] for g in gs.values()} for c, gs in cells.items()}
    return {'since_recent': since, 'cells': cells, 'items': items}, counts, errs, len(dropped)


def norm_title(s):
    return ''.join(ch for ch in (s or '').lower() if ch.isalnum())


def load_audience(ledger):
    try:
        return json.load(open(os.path.join(ledger, 'snap', 'kobis', 'audience.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return None


def match_audience(row, aud):
    if not aud or row.get('kind') != 'movie':
        return None
    films, bt = aud.get('films') or {}, aud.get('by_title') or {}
    try:
        y = int(str(row.get('year') or '')[:4])
    except ValueError:
        y = None
    for t in (row.get('tmdb_title'), row.get('original_title')):
        cds = bt.get(norm_title(t)) or []
        best = None
        for cd in cds:
            f = films.get(cd) or {}
            try:
                fy = int((f.get('openDt') or f.get('first_week') or '')[:4])
            except ValueError:
                fy = None
            if y and fy and abs(fy - y) > 1:
                continue
            if not y and len(cds) > 1:
                continue
            if not best or (f.get('audiAcc') or 0) > (best.get('audiAcc') or 0):
                best = f
        if best:
            return {k: best.get(k) for k in ('movieCd', 'audiAcc', 'best_rank', 'top10_weeks', 'openDt')}
    return None


NAVER = {'id': '', 'secret': ''}


def naver_blog(row):
    title = (row.get('tmdb_title') or '').strip()
    if not title or not NAVER['id']:
        return None
    q = f'"{title}" ' + ('영화 후기' if row.get('kind') == 'movie' else '드라마 후기')
    url = 'https://openapi.naver.com/v1/search/blog.json?' + urllib.parse.urlencode({'query': q, 'display': 1})
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={'X-Naver-Client-Id': NAVER['id'], 'X-Naver-Client-Secret': NAVER['secret'],
                                                       'User-Agent': 'seoks-tmdb/1'})
            with urllib.request.urlopen(req, timeout=15) as r:
                time.sleep(0.12)
                return json.loads(r.read().decode('utf-8', 'replace')).get('total')
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                return None
            time.sleep(2 + 3 * i)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
            time.sleep(1.5 + 2 * i)
    return None


def main():
    global KEY
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True, help='seoks-ledger 작업본(쓰기)')
    ap.add_argument('--titles', default='docs/dangol/video_titles.json', help='ledger 안 상대 경로')
    ap.add_argument('--status', default='core/data/tmdb/status.json', help='허브 공개 상태 파일')
    ap.add_argument('--top', type=int, default=40)
    ap.add_argument('--no-pool', action='store_true', help='③ 장르 풀 건너뜀')
    ap.add_argument('--pool-top', type=int, default=30)
    ap.add_argument('--pool-recent', type=int, default=15)
    a = ap.parse_args()

    KEY = (os.environ.get('TMDB_API_KEY') or '').strip()
    started = kst_now()
    status = {'at': started.strftime('%Y-%m-%dT%H:%M:%S+09:00'), 'source': 'TMDB(themoviedb.org)', 'key': 'TMDB_API_KEY',
              'private': 'seoks-ledger snap/tmdb/latest.json', 'by': 'core/data/feed_tmdb.py(서버 media-tmdb)'}

    def write_status(**kw):
        status.update(kw)
        os.makedirs(os.path.dirname(a.status) or '.', exist_ok=True)
        with open(a.status, 'w', encoding='utf-8') as f:
            json.dump(status, f, ensure_ascii=False, indent=1)

    if not KEY:
        write_status(ok=False, error='TMDB_API_KEY 없음(서버 /etc/seoks/secrets.env)')
        print('TMDB_API_KEY 없음')
        return 1

    cfg, err = call('configuration')
    if not cfg:
        write_status(ok=False, error=f'키 확인 실패: {err}')
        print('키 확인 실패:', err)
        return 1
    img_base = ((cfg.get('images') or {}).get('secure_base_url') or 'https://image.tmdb.org/t/p/') + 'w342'

    # ① 후보 영상
    try:
        tj = json.load(open(os.path.join(a.ledger, a.titles), encoding='utf-8'))
        titles = tj.get('titles') if isinstance(tj, dict) else tj
    except (OSError, ValueError) as e:
        titles, terr = [], type(e).__name__
    else:
        terr = None
    cache = {}
    rows, failed = [], []
    for t in titles or []:
        hit, kind, tag, ferr = find(t)
        base = {'id': t.get('id'), 'title': t.get('title'), 'kind_in': t.get('kind'), 'year_in': t.get('year'), 'country_in': t.get('country')}
        if not hit:
            failed.append({'id': t.get('id'), 'why': ferr or '못 찾음'})
            rows.append(dict(base, match='none', error=ferr))
            continue
        key = (kind, hit['id'])
        if key not in cache:
            cache[key], derr = detail(kind, hit['id'])
            if not cache[key]:
                failed.append({'id': t.get('id'), 'why': f'상세 실패 {derr}'})
        d = cache[key] or {'tmdb_id': hit['id'], 'kind': kind}
        rows.append(dict(base, match=tag, **d))

    # ② 이번 주 인기(한국 기준)
    trend = {}
    lists = {
        'trending_movie': ('trending/movie/week', {}),
        'trending_tv': ('trending/tv/week', {}),
        'kr_movie': ('discover/movie', {'watch_region': 'KR', 'with_watch_monetization_types': 'flatrate', 'sort_by': 'popularity.desc', 'region': 'KR'}),
        'kr_tv': ('discover/tv', {'watch_region': 'KR', 'with_watch_monetization_types': 'flatrate', 'sort_by': 'popularity.desc'}),
    }
    list_err = {}
    for name, (path, params) in lists.items():
        ids, errs = top_list(path, a.top, **params)
        kind = 'tv' if name.endswith('_tv') else 'movie'
        items = []
        for rank, tid in enumerate(ids, 1):
            key = (kind, tid)
            if key not in cache:
                cache[key], _ = detail(kind, tid)
            if cache[key]:
                items.append(dict(rank=rank, **cache[key]))
        trend[name] = items
        if errs:
            list_err[name] = errs[0]

    # ③ 장르 풀
    pool, pool_counts, pool_err, pool_dropped = None, None, None, 0
    if not a.no_pool:
        pool, pool_counts, pool_err, pool_dropped = build_pool(cache, a.pool_top, a.pool_recent)

    # ④ 관객 수·블로그 후기 수 덧붙임
    NAVER['id'] = (os.environ.get('NAVER_CLIENT_ID') or '').strip()
    NAVER['secret'] = (os.environ.get('NAVER_CLIENT_SECRET') or '').strip()
    aud = load_audience(a.ledger)
    all_rows = [r for r in rows if r.get('tmdb_id')] + [r for v in trend.values() for r in v] + list(((pool or {}).get('items') or {}).values())
    uniq = {}
    for r in all_rows:
        uniq.setdefault((r.get('kind'), r.get('tmdb_id')), r)
    extra = {k: {'kobis_audience': match_audience(r, aud)} for k, r in uniq.items()}
    if NAVER['id']:
        with ThreadPoolExecutor(4) as ex:
            for k, n in zip(uniq.keys(), ex.map(naver_blog, uniq.values())):
                extra[k]['naver_blog'] = n
    for r in all_rows:
        r.update(extra.get((r.get('kind'), r.get('tmdb_id'))) or {})
    with_aud = sum(1 for v in extra.values() if v.get('kobis_audience'))
    with_blog = sum(1 for v in extra.values() if v.get('naver_blog') is not None)

    done = kst_now()
    out = {
        'about': 'TMDB 영화·드라마 정보(단골 책방 영상 후보 + 한국 기준 이번 주 인기). 비공개 — 작품 목록은 여기에만. 원본 core/data/feed_tmdb.py',
        'at': done.strftime('%Y-%m-%dT%H:%M:%S+09:00'), 'language': LANG, 'watch_region': 'KR',
        'image_base': img_base,
        'fields': {
            'titles[]': 'id·title·kind_in·year_in·country_in(후보 원본) + match(year+country/year/year±1/country/first/none) + 아래 공통',
            '공통': 'tmdb_id·kind(movie|tv)·tmdb_title·original_title·date·year·vote_average(0~10)·vote_count·popularity·genres[]·origin_country[]·original_language·kr_flatrate[](한국 정액제: 넷플릭스·디즈니+·티빙·웨이브·쿠팡플레이·Apple TV+·왓챠…)·kr_providers{flatrate,free,ads,rent,buy}·kr_link·poster_path(image_base 뒤에 붙임)·overview(300자)·tv: seasons·episodes·status / movie: runtime',
            'trending.<목록>[]': 'rank + 공통 — trending_movie·trending_tv(TMDB 주간 인기, 전 세계) · kr_movie·kr_tv(한국에서 정액제로 볼 수 있는 인기순)',
            '덧붙임': 'kobis_audience{movieCd·audiAcc(극장 누적 관객)·best_rank·top10_weeks·openDt} — 영화만, KOBIS 주간 10위에 든 적 있을 때(없으면 null) · naver_blog = 네이버 블로그 \'"제목" 영화/드라마 후기\' 글 수(입소문 크기 — 평점 아님, 흔한 제목은 부풀 수 있음)',
            'pool': '장르 풀 — cells.<칸>.<TMDB 장르 id> = {genre(한국어 이름)·top[](투표 수 상위, vote_count≥30)·recent[](최근 2년 인기, top과 겹치면 뺌)·ids[](합친 순서)·n} · 칸: kr_movie(국내 영화)·world_movie(해외 영화)·kr_tv(국내 드라마)·world_tv(해외 드라마) · items."<kind>:<tmdb_id>" = 공통 필드(한 작품은 한 번만, 여러 장르에 걸침) · Kids·Reality·Talk·News·Soap 장르 작품은 뺌 · since_recent = 최근 기준일',
        },
        'titles': rows, 'trending': trend, 'pool': pool, 'failed': failed,
        'counts': {'titles': len(titles or []), 'matched': sum(1 for r in rows if r.get('tmdb_id')), 'failed': len(failed),
                   **{k: len(v) for k, v in trend.items()}, 'pool_items': len((pool or {}).get('items') or {}),
                   'pool_dropped': pool_dropped, 'with_audience': with_aud, 'with_blog': with_blog,
                   'audience_file': bool(aud), 'calls': CALLS['n'], 'call_fail': CALLS['fail']},
    }
    snap = os.path.join(a.ledger, 'snap', 'tmdb')
    os.makedirs(snap, exist_ok=True)
    for fn in ('latest.json', done.strftime('%Y-%m-%d') + '.json'):
        with open(os.path.join(snap, fn), 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)

    ok = bool(out['counts']['matched']) or not titles
    write_status(ok=ok, done=out['at'], seconds=round((done - started).total_seconds()),
                 counts=out['counts'], pool_counts=pool_counts, pool_errors=pool_err or None,
                 titles_error=terr, list_errors=list_err or None,
                 failed_ids=[f['id'] for f in failed][:60])
    print(json.dumps(out['counts'], ensure_ascii=False))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
