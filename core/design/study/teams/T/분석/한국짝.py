#!/usr/bin/env python3
"""한국에서 많이 뽑힌 것과 평범한 것을 짝으로 받는다(12/25 석스님 "한국쪽 데이터 대폭 보강하자"). 분석에만 쓰고 눈으로 고르지 않는다.
  python3 한국짝.py book|webtoon|emoticon|play|youtube 나갈폴더 [자료]
book      알라딘 갈래별 최근 36개월 판매 순위 목록. 짝받기.py의 mag와 같은 규칙(같은 석 달, 앞 4분의 1과 뒤 절반, 시리즈는 한쪽에 넷까지)
webtoon   네이버웹툰 대표 그림. 자료는 작품마다 관심 수를 받은 줄. 같은 장르에서 올라온 차례(작품 번호)가 가까운 것끼리, 관심 수가 앞 4분의 1과 뒤 절반
emoticon  카카오 이모티콘 10대 인기 순위 200위 안과, 새로 나온 것 가운데 어느 나이대 순위에도 없는 것
play      구글 플레이 한국. 자료는 앱마다 받은 줄. 같은 갈래, 나온 해가 가까운 것끼리, 설치 수 열 배 넘게 차이
youtube   자료는 앞서 만든 채널 안 짝(같은 채널, 비슷한 때, 평소의 세 배 대 평소만큼)"""
import collections, hashlib, json, re, sys, time
from 짝받기 import Out, S, TODAY, get, mag

BOOKS = {'경제경영 책 표지': 170, '만화책 표지': 2551, '초등 참고서 표지': 50246, '유아책 표지': 13789, '청소년책 표지': 1137, '소설 표지': 1, '에세이 표지': 55889}
h5 = lambda s: hashlib.md5(str(s).encode()).hexdigest()
num = lambda by, v, of, n: {'by': by, 'value': v, 'of': of, 'n': n, 'on': TODAY}


def row(i, side, group, pair, name, maker, url, pick, since, shot): return {'id': i, 'side': side, 'group': group, 'pair': pair, 'name': name, 'maker': maker, 'url': url, 'pick': pick, 'since': since, 'shot': shot, 'push': None}


def book(o, src, n=200):
    for g, c in BOOKS.items(): print('==', g, flush=True); mag(o, n, c, g, range(1, 81))


def webtoon(o, src, n=320):
    R = [json.loads(l) for l in open(src, encoding='utf-8')]; R = [r for r in R if r['favoriteCount'] and r['g']]; G = collections.defaultdict(list)
    for r in R: G[r['g'][0]].append(r)
    k = 0
    for g, v in G.items():
        if len(v) < 24: continue
        v.sort(key=lambda r: -r['favoriteCount']); hot, plain, used = v[:len(v) // 4], v[len(v) // 2:], set()
        for h in sorted(hot, key=lambda r: h5(r['titleId'])):
            c = [p for p in plain if p['titleId'] not in used]
            if not c: break
            p = min(c, key=lambda r: abs(r['titleId'] - h['titleId'])); used.add(p['titleId'])
            if f"nw-{h['titleId']}" in o.done: continue
            k += o.pair([(row(f"nw-{q['titleId']}", s, '웹툰 대표 그림', f"nw-{h['titleId']}", q['titleName'], None, f"https://comic.naver.com/webtoon/list?titleId={q['titleId']}", [num('관심 수', q['favoriteCount'], f'네이버웹툰 {g}', len(v))], None, '대표 그림') | {'genre': g, 'age': (q['age'] or {}).get('type')}, [q['thumbnailUrl']]) for q, s in ((h, '인기'), (p, '평범'))])
    print('짝', k)


def emoticon(o, src):
    U = 'https://e.kakao.com/api/items/'; L = lambda a: [x for p in range(1, 5) for x in get(f'{U}hot?ageBand={a}&miniOnly=false&page={p}&size=50').json()['items'] or []]
    H = {a: L(a) for a in ('TEENS', 'TWENTIES', 'THIRTIES', 'FORTIES', '')}; hot = H['TEENS']; allhot = {x['slug'] for v in H.values() for x in v}; ip = {x['ipId'] for v in H.values() for x in v}
    new = [x for p in range(1, 5) for x in get(f'{U}new?size=50&page={p}&miniOnly=false').json().get('items') or []]; new = [x for x in {x['slug']: x for x in new}.values() if x['slug'] not in allhot and x['ipId'] not in ip]
    seen, k = set(), 0; new.sort(key=lambda x: h5(x['slug'])); print(len(hot), len(allhot), len(new))
    for r, h in enumerate(hot, 1):
        c = [x for x in new if x['isMini'] == h['isMini']]
        if h['ipId'] in seen or not c: continue
        seen.add(h['ipId']); p = c[0]; new.remove(p)
        k += o.pair([(row(f"ke-{q['slug']}", s, '이모티콘', f"ke-{h['slug']}", q['title'], q['creatorName'], f"https://e.kakao.com/t/{q['slug']}", [num('10대 순위', rk, '카카오 이모티콘샵 10대 인기 200위(없으면 순위 밖)', 200)], None, '대표 그림'), [q['stillImageUrl']]) for q, s, rk in ((h, '인기', r), (p, '평범', None))])
    print('짝', k)


def play(o, src, n=400):
    R = [json.loads(l) for l in open(src, encoding='utf-8')]; G = collections.defaultdict(list); k = 0; m1, m2 = collections.Counter(), collections.Counter()
    for r in R:
        if r['installs'] and r['genre'] != '맞춤 설정' and len(r['shots']) >= 3 and re.search('[가-힣]', r['title']) and r['year']: G[r['kid'], r['genre']].append(r)
    for (kid, g), v in G.items():
        v.sort(key=lambda r: -r['installs']); hot = v[:len(v) // 3]; used = set()
        for h in hot:
            c = [p for p in v[len(v) // 2:] if p['id'] not in used and p['installs'] * 10 <= h['installs'] and abs(p['year'] - h['year']) <= 2 and p['dev'] != h['dev'] and m2[p['dev']] < 4]
            if not c or m1[h['dev']] >= 4: continue
            p = min(c, key=lambda p: (abs(p['year'] - h['year']), h5(p['id']))); used.add(p['id'])
            if o.pair([(row('gp-' + q['id'], s, '어린이 앱' if kid else '앱', 'gp-' + h['id'], q['title'], q['dev'], f"https://play.google.com/store/apps/details?id={q['id']}&hl=ko&gl=KR", [num('설치 수', q['installs'], f'구글 플레이 {g}', len(v))], str(q['year']), '소개 화면') | {'genre': g, 'country': q.get('country')}, [u + '=w1280-h1280' for u in q['shots'][:3]]) for q, s in ((h, '인기'), (p, '평범'))]): k += 1; m1[h['dev']] += 1; m2[p['dev']] += 1
    print('짝', k)


def youtube(o, src, n=500):
    P = [p for p in json.load(open(src, encoding='utf-8')) if p['zone'].startswith('kr')]; print(len(P), collections.Counter(p['zone'] for p in P)); k = 0
    for p in P:
        g = '유튜브 섬네일(어린이)' if 'kids' in p['zone'] else '유튜브 섬네일'
        k += o.pair([(row('yt-' + q['id'], s, g, 'yt-' + p['hit']['id'], q['t'], p['name'], 'https://www.youtube.com/watch?v=' + q['id'], [num('조회', q['v'], f"같은 채널 앞뒤 16편 가운데 값의 {q['r']:.2f}배", 16)], time.strftime('%Y-%m', time.gmtime(q['ts'])), '섬네일') | {'channel_id': p['ch']}, [f"https://i.ytimg.com/vi/{q['id']}/hqdefault.jpg"]) for q, s in ((p['hit'], '인기'), (p['plain'], '평범'))])
    print('짝', k)


if __name__ == '__main__':
    S.headers['User-Agent'] = 'Mozilla/5.0 (compatible; Claude-User/1.0)'
    globals()[sys.argv[1]](Out(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else None)
