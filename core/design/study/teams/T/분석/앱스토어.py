#!/usr/bin/env python3
"""앱스토어의 같은 갈래에서 인기 앱과 평범한 앱의 소개 그림을 같은 방법으로 받는다. 분석에만 쓰고 뱅크에는 넣지 않는다.
  python3 앱스토어.py 나갈폴더 [--n 40] [--shots 3] [--cc kr|us] [--only 갈래] [--skip 앞목록.jsonl]
인기: 그 갈래의 무료 순위 1위부터 n개.
평범: 같은 갈래를 낱말로 찾은 앱 가운데, 무료·유료·매출 순위 100위 안에 없고, 한 해 안에 고친 적이 있고, 한 달 평균 평가수가 찾은 앱들의 가운데 값보다 적은 것.
      그 가운데 인기 앱 하나마다 처음 나온 날이 가장 가까운 것을 하나씩 짝짓는다(pair). 눈으로 고르지 않는다."""
import argparse, concurrent.futures as cf, datetime as dt, hashlib, json, os, re, statistics, time
import requests

# 갈래: (번호, 나라마다 찾을 낱말). 낱말은 평범한 앱을 찾는 데만 쓴다
GENRES = {
    '게임/캐주얼': (7003, {'kr': '캐주얼 게임,힐링 게임,타이쿤,고양이 게임,합치기 게임,방치형,달리기 게임,점프 게임', 'us': 'casual game,idle game,cat game,merge game,tycoon,runner game,jump game,relaxing game'}),
    '게임/퍼즐': (7012, {'kr': '퍼즐,블록 퍼즐,매치 3,스도쿠,숨은그림찾기,물 정렬,직소 퍼즐,미로', 'us': 'puzzle,block puzzle,match 3,sudoku,hidden object,water sort,jigsaw,maze'}),
    '게임/보드': (7004, {'kr': '보드 게임,오목,체스,바둑,장기,루미,주사위 게임,윷놀이', 'us': 'board game,gomoku,chess,go game,checkers,ludo,dice game,backgammon'}),
    '게임/어린이와 가족': (7009, {'kr': '어린이 게임,유아 게임,색칠 놀이,공룡 게임,아기 놀이,키즈,동물 놀이,병원 놀이', 'us': 'kids game,toddler game,coloring,dinosaur game,baby game,family game,animal game,doctor game'}),
    '게임/단어와 퀴즈': (7019, {'kr': '단어 게임,끝말잇기,십자말풀이,초성 퀴즈,낱말 퀴즈,word game,단어 퍼즐,한글 게임', 'us': 'word game,crossword,word search,spelling game,anagram,trivia,word puzzle,letters game'}),
    '교육': (6017, {'kr': '수학 공부,영어 공부,구구단,한글 공부,과학,한국사,공부 앱,받아쓰기', 'us': 'learn math,learn english,multiplication,phonics,science,history,flashcards,study app'}),
    '금융': (6015, {'kr': '주식,가계부,증권,환율,투자,은행,자산관리,배당', 'us': 'stocks,budget,portfolio,currency,investing,banking,net worth,dividend'}),
    '사진과 비디오': (6008, {'kr': '사진 앨범,사진 편집,성장 앨범,가족 앨범,필터 카메라,포토북,콜라주,영상 편집', 'us': 'photo album,photo editor,baby album,family album,camera filter,photo book,collage,video editor'}),
    '생산성': (6007, {'kr': '할 일,메모,캘린더,습관,일정 관리,타이머,플래너,AI 비서', 'us': 'to do list,notes,calendar,habit,schedule,timer,planner,ai assistant'}),
    '건강': (6013, {'kr': '운동,수면,물 마시기,걷기,명상,다이어트,요가,건강 기록', 'us': 'workout,sleep,water tracker,walking,meditation,diet,yoga,health log'}),
    '라이프스타일': (6012, {'kr': '일기,인테리어,육아,레시피,반려동물,기념일,날씨 옷,정리', 'us': 'diary,interior,parenting,recipe,pet,anniversary,outfit,home organizer'})}
S = requests.Session()


def get(u, **p):
    for t in range(6):
        x = None
        try:
            x = S.get(u, params=p, timeout=60)
            if x.status_code == 200: return x
        except requests.RequestException: pass
        time.sleep(20 * 2 ** t)  # 403은 너무 잦다는 뜻이라 길게 쉰다
    raise SystemExit(f'못 받음 {x and x.status_code} {u}')


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('out'); a.add_argument('--n', type=int, default=40); a.add_argument('--shots', type=int, default=3); a.add_argument('--cc', default='kr', choices=['kr', 'us']); a.add_argument('--only', nargs='*'); a.add_argument('--skip', nargs='*', default=[], help='이미 받은 목록.jsonl. 거기 있는 앱은 다시 뽑지 않는다'); a.add_argument('--hot', nargs='*', default=['free'], choices=['free', 'paid', 'grossing'], help='인기로 볼 순위. 유료 앱은 유료끼리 짝짓는다'); a.add_argument('--words', default='', help='평범한 앱을 찾을 낱말을 더한다(쉼표로)'); a = a.parse_args()
    os.makedirs(f'{a.out}/그림', exist_ok=True); today = dt.date.today(); rows, jobs = [], []; seen = {json.loads(l)['id'][3:] for p in a.skip for l in open(p, encoding='utf-8')}
    chart = {}; todo = {g: v for g, v in GENRES.items() if not a.only or g in a.only}
    for g, (gid, _) in todo.items():
        for k in ('topfreeapplications', 'toppaidapplications', 'topgrossingapplications'):
            e = get(f'https://itunes.apple.com/{a.cc}/rss/{k}/limit=100/genre={gid}/json').json()['feed'].get('entry', [])
            chart[g, k] = [x['id']['attributes']['im:id'] for x in (e if isinstance(e, list) else [e])]
    charted = {i for v in chart.values() for i in v}
    for g, (gid, terms) in todo.items():
        top = list(dict.fromkeys(i for k in a.hot for i in chart[g, f'top{k}applications'])); info = {}
        for i in range(0, len(top), 50):
            for x in get('https://itunes.apple.com/lookup', id=','.join(top[i:i + 50]), country=a.cc).json()['results']: info[str(x['trackId'])] = x
        pool = {}
        for t in dict.fromkeys(filter(None, (terms[a.cc] + ',' + a.words).split(','))):
            for x in get('https://itunes.apple.com/search', term=t, country=a.cc, entity='software', limit=200).json()['results']:
                if str(gid) in x['genreIds']: pool[str(x['trackId'])] = x
            time.sleep(5)  # 1분에 20번 넘게 물으면 막힌다
        age = lambda x: max(1, (today - dt.date.fromisoformat(x['releaseDate'][:10])).days / 30.4)
        rate = {i: x.get('userRatingCount', 0) / age(x) for i, x in pool.items()}; mid = statistics.median(rate.values())
        fresh = lambda x: (today - dt.date.fromisoformat(x['currentVersionReleaseDate'][:10])).days <= 365
        plain = [i for i, x in pool.items() if i not in charted and rate[i] < mid and fresh(x) and len(x['screenshotUrls']) >= a.shots]
        hot = [i for i in top if i in info and i not in seen and len(info[i]['screenshotUrls']) >= a.shots][:a.n]
        left, mate, day = [i for i in plain if i not in seen], {}, lambda x: dt.date.fromisoformat(x['releaseDate'][:10]).toordinal()
        for h in sorted(hot, key=lambda i: hashlib.md5(i.encode()).hexdigest()):
            same = [i for i in left if bool(pool[i].get('price')) == bool(info[h].get('price'))]
            if same: m = min(same, key=lambda i: abs(day(pool[i]) - day(info[h]))); left.remove(m); mate[m] = h
        for side, ids, src in (('인기', hot, info), ('평범', list(mate), pool)):
            for i in ids:
                seen.add(i); x = src[i]; fs = [f'그림/{i}-{j + 1}.jpg' for j in range(a.shots)]
                jobs += [(re.sub(r'/\d+x\d+bb\.\w+$', '/1200x1200bb.jpg', u), f'{a.out}/{f}') for u, f in zip(x['screenshotUrls'], fs)]
                pick = [{'by': '평가수', 'value': x.get('userRatingCount', 0), 'of': f'앱스토어 {a.cc}', 'n': None, 'on': str(today)}]
                if x.get('userRatingCount'): pick.append({'by': '별점', 'value': round(x['averageUserRating'], 3), 'of': f'앱스토어 {a.cc}', 'n': None, 'on': str(today)})
                if side == '인기': pick[:0] = [{'by': '순위', 'value': chart[g, f'top{k}applications'].index(i) + 1, 'of': f"앱스토어 {a.cc} {dict(free='무료', paid='유료', grossing='매출')[k]} {g}", 'n': len(chart[g, f'top{k}applications']), 'on': str(today)} for k in a.hot if i in chart[g, f'top{k}applications']]
                rows.append({'id': f'as-{i}', 'side': side, 'group': g, 'pair': f'as-{mate.get(i, i)}', 'name': x['trackName'], 'maker': x['sellerName'], 'url': x['trackViewUrl'].split('?')[0], 'pick': pick,
                             'since': x['releaseDate'][:10], 'updated': x['currentVersionReleaseDate'][:10], 'shot': '스토어 홍보 그림', 'push': None, 'price': x.get('price'), 'files': fs})
        print(g, '찾은 앱', len(pool), '평범 후보', len(plain), '인기 후보', len(hot), flush=True)
    with open(f'{a.out}/목록.jsonl', 'w', encoding='utf-8') as f: f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)
    def down(j):
        if not os.path.exists(j[1]):
            b = get(j[0]).content
            with open(j[1], 'wb') as f: f.write(b)
    with cf.ThreadPoolExecutor(6) as e: list(e.map(down, jobs))
    print('앱', len(rows), '그림', len(jobs))


if __name__ == '__main__':
    main()
