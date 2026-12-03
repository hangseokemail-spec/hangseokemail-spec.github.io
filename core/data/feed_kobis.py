#!/usr/bin/env python3
"""media-kobis — 영화진흥위원회 KOBIS 박스오피스를 공동 데이터 풀에 (단골 책방 편지 20261203-0822, 2026-12-03).

서버가 일요일 19:30 KST 한 번(단골 책방 예약 20:41 전) 받는다.
  ① 주간 박스오피스(weekGb=0, 월~일) 최근 4주 — 순위·영화명·movieCd·개봉일·주간 관객·누적 관객(audiAcc)·한국/외국(repNationCd K 목록으로 가름)
  ② 비공개 seoks-ledger docs/dangol/video_titles.json의 영화(kind=movie)마다 searchMovieList로 movieCd·대표 국적·개봉일,
     4주 박스오피스에 있으면 누적 관객을 함께
  ③ 관객 수 장부(선생님 12/3 14시 "영화는 관객수 … 이런 정보 써"): 2004년부터 매주 주간 박스오피스 10위를
     snap/kobis/weekly_archive.json에 모아(처음 한 번 약 1,200회, 그 뒤는 빠진 주만) → 영화마다 누적 관객 최댓값·최고 순위·10위 안 주 수
     → snap/kobis/audience.json(feed_tmdb.py가 TMDB 작품에 kobis_audience로 붙임). 10위 안에 든 적 없는 작은 영화는 없음
저장: 비공개 seoks-ledger snap/kobis/latest.json + snap/kobis/<YYYY-MM-DD>.json
      허브 core/data/kobis/status.json(받은 수·실패 수·시각만 — 작품 이름 없음)
호출: 한 번에 약 8 + 영화 수(하루 3,000회 한도 안).

환경: KOBIS_API_KEY(서버 비밀값). 키 값은 어디에도 쓰지 않는다.
    python3 core/data/feed_kobis.py --ledger <seoks-ledger 작업본> [--status core/data/kobis/status.json] [--weeks 4]
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASES = ['https://www.kobis.or.kr/kobisopenapi/webservice/rest/', 'http://www.kobis.or.kr/kobisopenapi/webservice/rest/']
KEY = ''
CALLS = {'n': 0, 'fail': 0}


def kst_now():
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)


def scrub(s):
    s = str(s or '')
    return (s.replace(KEY, '<키>') if KEY else s)[:200]


def call(path, **params):
    params = {k: v for k, v in params.items() if v not in (None, '')}
    params['key'] = KEY
    qs = urllib.parse.urlencode(params)
    err = ''
    for base in BASES:
        for i in range(2):
            CALLS['n'] += 1
            try:
                req = urllib.request.Request(base + path + '?' + qs, headers={'User-Agent': 'seoks-kobis/1'})
                with urllib.request.urlopen(req, timeout=25) as r:
                    j = json.loads(r.read().decode('utf-8', 'replace'))
                time.sleep(0.15)
                if 'faultInfo' in j:
                    fi = j['faultInfo'] or {}
                    CALLS['fail'] += 1
                    return None, scrub(f"KOBIS {fi.get('errorCode')} {fi.get('message')}")
                return j, None
            except urllib.error.HTTPError as e:
                err = f'HTTP {e.code}'
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as e:
                err = type(e).__name__
            time.sleep(1.5 + 2 * i)
    CALLS['fail'] += 1
    return None, scrub(err)


def num(v):
    try:
        return int(str(v).replace(',', ''))
    except (TypeError, ValueError):
        return None


def last_sunday(today):
    """끝난 주의 일요일(오늘이 일요일이면 지난주 일요일 — 이번 주 집계는 월요일에 나옴)."""
    back = (today.weekday() + 1) % 7 or 7
    return today - dt.timedelta(days=back)


def weekly(target, nation=None):
    j, err = call('boxoffice/searchWeeklyBoxOfficeList.json', targetDt=target.strftime('%Y%m%d'), weekGb='0', repNationCd=nation)
    if not j:
        return None, err
    b = j.get('boxOfficeResult') or {}
    return b, None


ARCHIVE_FROM = dt.date(2004, 1, 4)  # 일요일


def norm_title(s):
    return ''.join(ch for ch in (s or '').lower() if ch.isalnum())


def build_archive(ledger, sun, limit):
    """주간 10위 장부를 채우고(빠진 주만, 최근부터) 영화별 관객 요약을 만든다."""
    path = os.path.join(ledger, 'snap', 'kobis', 'weekly_archive.json')
    try:
        arc = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        arc = {'about': 'KOBIS 주간 박스오피스 10위 장부(2004~, weekGb=0). 비공개. 원본 core/data/feed_kobis.py', 'weeks': {}}
    weeks = arc.setdefault('weeks', {})
    want, d = [], sun
    while d >= ARCHIVE_FROM:
        if d.isoformat() not in weeks:
            want.append(d)
        d -= dt.timedelta(days=7)
    got, errs = 0, 0
    for tgt in want[:limit]:
        b, err = weekly(tgt)
        if not b:
            errs += 1
            if errs >= 15:
                break
            continue
        weeks[tgt.isoformat()] = [[num(x.get('rank')), x.get('movieCd'), x.get('movieNm'), x.get('openDt') or None,
                                   num(x.get('audiCnt')), num(x.get('audiAcc'))] for x in b.get('weeklyBoxOfficeList') or []]
        got += 1
        if got % 100 == 0:
            print(f'관객 장부 {got}주 채움 ({CALLS["n"]}회)', flush=True)
    arc['at'] = kst_now().strftime('%Y-%m-%dT%H:%M:%S+09:00')
    arc['row'] = 'rank·movieCd·movieNm·openDt·audiCnt(주간)·audiAcc(누적)'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(arc, f, ensure_ascii=False, separators=(',', ':'))
    films = {}
    for wk, rows in weeks.items():
        for rank, cd, nm, od, wc, ac in rows:
            if not cd:
                continue
            m = films.setdefault(cd, {'movieCd': cd, 'movieNm': nm, 'openDt': od, 'audiAcc': 0, 'best_rank': rank or 99,
                                      'top10_weeks': 0, 'first_week': wk, 'last_week': wk})
            m['top10_weeks'] += 1
            if ac and ac > m['audiAcc']:
                m['audiAcc'] = ac
            if rank and rank < m['best_rank']:
                m['best_rank'] = rank
            m['first_week'] = min(m['first_week'], wk)
            m['last_week'] = max(m['last_week'], wk)
            if od and not m['openDt']:
                m['openDt'] = od
    aud = {
        'about': '영화별 극장 누적 관객(KOBIS 주간 10위 장부에서 가장 큰 누적 값 — 10위 밖으로 나간 뒤 관객은 빠져 실제보다 조금 적을 수 있음). 비공개. 원본 core/data/feed_kobis.py',
        'at': arc['at'], 'weeks_in_archive': len(weeks), 'from': ARCHIVE_FROM.isoformat(),
        'fields': 'films.<movieCd> = movieCd·movieNm·openDt·audiAcc·best_rank·top10_weeks·first_week·last_week · by_title.<정규화 제목> = [movieCd…](공백·기호 뺀 소문자)',
        'films': films, 'by_title': {},
    }
    for cd, m in films.items():
        aud['by_title'].setdefault(norm_title(m['movieNm']), []).append(cd)
    with open(os.path.join(ledger, 'snap', 'kobis', 'audience.json'), 'w', encoding='utf-8') as f:
        json.dump(aud, f, ensure_ascii=False, separators=(',', ':'))
    return {'archive_weeks': len(weeks), 'archive_new': got, 'archive_left': max(0, len(want) - got), 'films': len(films)}, films


def main():
    global KEY
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--titles', default='docs/dangol/video_titles.json')
    ap.add_argument('--status', default='core/data/kobis/status.json')
    ap.add_argument('--weeks', type=int, default=4)
    ap.add_argument('--backfill', type=int, default=400, help='한 번에 채울 빠진 주 수(최근부터, 약 5분 — 다 찰 때까지 실행마다 이어 채움)')
    a = ap.parse_args()

    KEY = (os.environ.get('KOBIS_API_KEY') or '').strip()
    started = kst_now()
    status = {'at': started.strftime('%Y-%m-%dT%H:%M:%S+09:00'), 'source': '영화진흥위원회 KOBIS 오픈API', 'key': 'KOBIS_API_KEY',
              'private': 'seoks-ledger snap/kobis/latest.json', 'by': 'core/data/feed_kobis.py(서버 media-kobis)'}

    def write_status(**kw):
        status.update(kw)
        os.makedirs(os.path.dirname(a.status) or '.', exist_ok=True)
        with open(a.status, 'w', encoding='utf-8') as f:
            json.dump(status, f, ensure_ascii=False, indent=1)

    if not KEY:
        write_status(ok=False, error='KOBIS_API_KEY 없음(서버 /etc/seoks/secrets.env)')
        print('KOBIS_API_KEY 없음')
        return 1

    # ① 주간 박스오피스 최근 N주
    sun = last_sunday(started.date())
    weeks, werr = [], {}
    acc = {}  # movieCd → 가장 최근 주의 누적 관객
    for w in range(a.weeks):
        tgt = sun - dt.timedelta(days=7 * w)
        b, err = weekly(tgt)
        if not b:
            werr[tgt.isoformat()] = err
            continue
        bk, _ = weekly(tgt, 'K')
        kset = {x.get('movieCd') for x in ((bk or {}).get('weeklyBoxOfficeList') or [])}
        lst = []
        for x in b.get('weeklyBoxOfficeList') or []:
            cd = x.get('movieCd')
            row = {'rank': num(x.get('rank')), 'movieNm': x.get('movieNm'), 'movieCd': cd, 'openDt': x.get('openDt') or None,
                   'audiCnt': num(x.get('audiCnt')), 'audiAcc': num(x.get('audiAcc')), 'salesAcc': num(x.get('salesAcc')),
                   'scrnCnt': num(x.get('scrnCnt')), 'rankInten': num(x.get('rankInten')), 'rankOldAndNew': x.get('rankOldAndNew'),
                   'repNationCd': 'K' if cd in kset else ('F' if bk else None)}
            lst.append(row)
            if cd and cd not in acc:
                acc[cd] = {'audiAcc': row['audiAcc'], 'week': tgt.isoformat()}
        weeks.append({'target': tgt.isoformat(), 'range': b.get('showRange'), 'yearWeekTime': b.get('yearWeekTime'), 'list': lst})
    if not weeks:
        write_status(ok=False, error='주간 박스오피스 못 받음: ' + '; '.join(f'{k} {v}' for k, v in werr.items())[:300])
        print('주간 박스오피스 못 받음', werr)
        return 1

    # ③ 관객 수 장부
    arc_counts, films = build_archive(a.ledger, sun, a.backfill)
    for cd, v in acc.items():
        if cd in films and not v.get('audiAcc'):
            v['audiAcc'] = films[cd]['audiAcc']

    # ② 후보 영화 → movieCd
    try:
        tj = json.load(open(os.path.join(a.ledger, a.titles), encoding='utf-8'))
        titles = tj.get('titles') if isinstance(tj, dict) else tj
        terr = None
    except (OSError, ValueError) as e:
        titles, terr = [], type(e).__name__
    rows, failed = [], []
    for t in titles or []:
        if (t.get('kind') or '').lower() not in ('movie', '영화'):
            continue
        q = (t.get('title') or '').strip()
        y = str(t.get('year') or '')[:4]
        base = {'id': t.get('id'), 'title': q, 'year_in': t.get('year'), 'country_in': t.get('country')}
        params = {'movieNm': q, 'itemPerPage': '20'}
        if y.isdigit():
            params.update(openStartDt=str(int(y) - 1), openEndDt=str(int(y) + 1))
        j, err = call('movie/searchMovieList.json', **params)
        ml = ((j or {}).get('movieListResult') or {}).get('movieList') or []
        if not ml and j and y.isdigit():  # 개봉 연도 없이 한 번 더(미개봉·재개봉)
            j, err = call('movie/searchMovieList.json', movieNm=q, itemPerPage='20')
            ml = ((j or {}).get('movieListResult') or {}).get('movieList') or []
        if not ml:
            failed.append({'id': t.get('id'), 'why': err or '검색 결과 없음'})
            rows.append(dict(base, match='none'))
            continue
        exact = [m for m in ml if (m.get('movieNm') or '').replace(' ', '') == q.replace(' ', '')]
        pool = exact or ml
        if y.isdigit():
            same = [m for m in pool if (m.get('openDt') or m.get('prdtYear') or '')[:4] == y or (m.get('prdtYear') or '') == y]
            pool = same or pool
        m = pool[0]
        cd = m.get('movieCd')
        rows.append(dict(base, match='exact' if exact else 'partial', movieCd=cd, movieNm=m.get('movieNm'),
                         movieNmEn=m.get('movieNmEn') or None, openDt=m.get('openDt') or None, prdtYear=m.get('prdtYear') or None,
                         repNationNm=m.get('repNationNm') or None, repGenreNm=m.get('repGenreNm') or None,
                         prdtStatNm=m.get('prdtStatNm') or None,
                         audiAcc=(acc.get(cd) or {}).get('audiAcc') or (films.get(cd) or {}).get('audiAcc'),
                         audiAcc_week=(acc.get(cd) or {}).get('week') or (films.get(cd) or {}).get('last_week')))

    done = kst_now()
    out = {
        'about': 'KOBIS 주간 박스오피스(최근 4주) + 단골 책방 영화 후보의 movieCd·누적 관객. 비공개. 원본 core/data/feed_kobis.py',
        'at': done.strftime('%Y-%m-%dT%H:%M:%S+09:00'),
        'fields': {
            'weeks[]': 'target(그 주 일요일)·range(YYYYMMDD~YYYYMMDD)·list[]: rank·movieNm·movieCd·openDt·audiCnt(주간 관객)·audiAcc(누적 관객)·salesAcc·scrnCnt·rankInten·rankOldAndNew·repNationCd(K 한국/F 외국)',
            'titles[]': 'id·title·year_in·country_in(후보 원본) + match(exact/partial/none)·movieCd·movieNm·movieNmEn·openDt·prdtYear·repNationNm·repGenreNm·prdtStatNm·audiAcc(최근 4주 또는 2004~ 주간 10위 장부에서, 10위에 든 적 없으면 null)·audiAcc_week',
            '관객 장부': 'snap/kobis/audience.json(영화별 누적 관객) · snap/kobis/weekly_archive.json(2004~ 주간 10위)',
        },
        'weeks': weeks, 'titles': rows, 'failed': failed,
        'counts': {'weeks': len(weeks), 'week_rows': sum(len(w['list']) for w in weeks), 'movies': len(rows),
                   'matched': sum(1 for r in rows if r.get('movieCd')), 'with_audiAcc': sum(1 for r in rows if r.get('audiAcc')),
                   'failed': len(failed), **arc_counts, 'calls': CALLS['n'], 'call_fail': CALLS['fail']},
    }
    snap = os.path.join(a.ledger, 'snap', 'kobis')
    os.makedirs(snap, exist_ok=True)
    for fn in ('latest.json', done.strftime('%Y-%m-%d') + '.json'):
        with open(os.path.join(snap, fn), 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
    write_status(ok=True, done=out['at'], seconds=round((done - started).total_seconds()), counts=out['counts'],
                 titles_error=terr, week_errors=werr or None, failed_ids=[f['id'] for f in failed][:60])
    print(json.dumps(out['counts'], ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
