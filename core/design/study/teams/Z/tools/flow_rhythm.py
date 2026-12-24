#!/usr/bin/env python3
"""flow.py가 잰 쪽값으로 호의 박자를 센다.  python3 flow_rhythm.py <쪽값 폴더> → 표준출력 + 폴더/rhythm.json
일거리 = 글 몫 + 큰 덩이에 들지 않은 잔 그림 몫(눈이 하나씩 챙겨야 하는 넓이, %)
큰 사진 면 = 이어진 그림 덩이가 쪽의 60% 이상 · 글 면 = 글 45% 이상이고 큰 그림 25% 아래
견줄 값은 같은 쪽들을 2,000번 섞은 가운데값(차례가 우연이면 나올 값)."""
import json, sys
import numpy as np


def R(s):
    o = set()
    for a in s.replace(' ', '').split(','):
        if a:
            b = a.split('-'); o |= set(range(int(b[0]), int(b[-1]) + 1))
    return o


# n=실제 쪽(되풀이된 표지 뺌), ad=온 쪽 광고(다른 회사·제 회사·덧붙인 광고 묶음), half=반쪽 광고, sec=(앞, 가운데, 뒤)의 첫 쪽, lead=표지 첫째 약속이 나오는 쪽, also=곁말의 쪽
M = {
 'elle': dict(t='ELLE México', d='2026-12', kind='패션', n=172, ad='3-21,23,25,27,28,31-34,43,45,47,49,53,55,57,59,61,63,66,85,98,128,151,155,156,161,169,171,172', half='', sec=(1, 67, 129), lead=88, also=[46, 68]),
 'cultured': dict(t='Cultured', d='2026-12', kind='미술', n=112, ad='2-45,47-49,55-57,59,61,63,65,69-71,73-75,77,79,81,83,86,87,89-91,97,99,111,112', half='', sec=(1, 84, 110), lead=98, also=[]),
 'boods': dict(t='Boodschappen', d='2026-12', kind='요리', n=180, ad='2,3,6,10,11,14,15,22,24,25,30,32,38-40,46-48,54-56,62,66,72-74,76,78-80,88-91,94-96,102,103,106-108,114,116,122,130-132,138-140,146-149,154,156,157,160-163,168-172,174,178-180', half='31,115,123,155,173', sec=None, lead=92, also=[109, 133]),
 'migros': dict(t='Migros-Magazin', d='2026-12', kind='생활 주간', n=72, ad='2-4,6,14,16,18,19,24,28,32,38,40,42,44-48,50,51,58,60,64,66,68,70,72', half='5,25,61', sec=(1, 22, 66), lead=56, also=[20, 30, 34, 52]),
 'freccia': dict(t='La Freccia', d='2026-12', kind='여행', n=116, ad='2,3,12,15,21,37,41,51,55,66,69,72,75,82,85,98,100,102,111,115,116', half='', sec=(1, 16, 83), lead=16, also=[22, 26, 42, 44, 46, 64, 70, 76]),
 'paperjam': dict(t='Paperjam', d='2027-01', kind='경제', n=152, ad='2,4,6,8-11,15,17,19,21,23,25,27,31,39,41-43,73,77,81,83,85,89,91,93,97,99,103,105,117,119,127,135,139,141,149-152', half='', sec=(1, 44, 108), lead=44, also=[50]),
 'nara': dict(t='나라경제', d='2026-12', kind='경제', n=72, ad='', half='', sec=(1, 8, 34), lead=8, also=[24, 41]),
 'mpr': dict(t='Max Planck Research', d='2026-11', kind='과학', n=76, ad='2,55,71', half='', sec=(1, 22, 73), lead=22, also=[50, 56, 62]),
 'fluter': dict(t='fluter', d='2026-12', kind='시사', n=52, ad='2,51', half='', sec=(1, 5, 50), lead=5, also=[]),
 'wpb': dict(t='Whizz Pop Bang', d='2024-11', kind='어린이', n=36, ad='', half='36', sec=(1, 6, 30), lead=6, also=[18, 20, 22]),
 'lincoln': dict(t='Lincoln Kids', d='2026-12', kind='어린이', n=40, ad='2,3,10,14,18,29,36,37,39,40', half='', sec=None, lead=6, also=[]),
 'popmech': dict(t='Popular Mechanics', d='1991-06', kind='과학', n=138, ad='2-4,7,9,11,13,15-18,20,21,25,27,28,44,45,52,56,79,81,88,89,95,113,115,117-135,137,138', half='8,71,72,91,92,97,100-102,104,105,107-109,111', sec=(1, 29, 81), lead=29, also=[37, 41, 48, 64]),
 'newyork': dict(t='New York', d='1985-02', kind='시사 주간', n=156, ad='2-4,7,9-12,14,15,18,20,21,23-25,27,29,55,58,63-92,94,101,103,143-153,155,156', half='22,26,56,57,59,96,98,99,102,104-106,108-114,129,131,132,134,137,138,142', sec=(1, 34, 93), lead=34, also=[42, 48]),
 'life': dict(t='LIFE', d='1972-03', kind='사진', n=80, ad='2-4,15,17,19,21-23,27,28,30,39,47,51,53,54,57,59,60,65,73,74,79,80', half='20', sec=(1, 32, 75), lead=6, also=[]),
}
rng = np.random.default_rng(1)


def runs(m):
    best = c = 0
    for v in m: c = c + 1 if v else 0; best = max(best, c)
    return best


def stat(P):
    w = np.array([p['일'] for p in P]); g = np.array([p['그림'] for p in P]); b = np.array([p['밝기'] * 100 for p in P]); e = np.array([p['빈'] for p in P])
    big = np.array([p['큰그림'] >= 60 for p in P]); txt = np.array([p['글'] >= 45 and p['큰그림'] < 25 for p in P]); X = np.stack([w, g, b], 1); I = np.arange(len(P))
    hop = lambda i: np.abs(np.diff(w[i])).mean()
    sh = [rng.permutation(I) for _ in range(2000)]; G = np.diff(np.flatnonzero(big))
    return dict(쪽=len(P), 글=w_(P, '글'), 그림=w_(P, '그림'), 빈=w_(P, '빈'), 밝기=round(b.mean()), 일거리=round(w.mean(), 1), 일거리폭=round(float(np.percentile(w, 90) - np.percentile(w, 10)), 1),
                옆쪽차=round(float(hop(I)), 1), 섞은차=round(float(np.median([hop(i) for i in sh])), 1), 차례확률=round(float(np.mean([hop(i) <= hop(I) for i in sh])), 3),
                큰사진=int(big.sum()), 큰사진몫=round(100 * float(big.mean())), 큰사진사이=float(np.median(G)) if len(G) else None, 큰사진없는줄=runs(~big), 섞은없는줄=float(np.median([runs(~big[i]) for i in sh])),
                큰사진잇달아=runs(big), 글면=int(txt.sum()), 글면잇달아=runs(txt), 밝기옆차=round(float(np.abs(np.diff(b)).mean()), 1), 빈옆차=round(float(np.abs(np.diff(e)).mean()), 1))


def w_(P, k): return round(float(np.mean([p[k] for p in P])), 1)


def load(d, n, N=None):
    P = json.load(open(f'{d}/{n}.json'))[:N]
    for p in P: p['일'] = round(p['글'] + p['그림'] - p['큰그림'], 1)
    return P


if __name__ == '__main__':
    d = sys.argv[1]; out = {}
    for k, m in M.items():
        P = load(d, k, m['n']); ad = R(m['ad']); E = [p for p in P if p['p'] not in ad]; s = stat(E); a = [p for p in P if p['p'] in ad]
        s.update(온쪽=m['n'], 광고쪽=len(ad), 반쪽광고=len(R(m['half'])), 약속쪽=m['lead'], 약속몫=round(100 * m['lead'] / m['n']))
        if a: s['광고일거리'] = round(np.mean([p['일'] for p in a]), 1); s['광고큰사진몫'] = round(100 * np.mean([p['큰그림'] >= 60 for p in a]))
        if m['sec']:
            _, x, y = m['sec']; seg = [[p for p in E if a0 <= p['p'] < b0] for a0, b0 in ((1, x), (x, y), (y, 999))]
            s['몫'] = [round(100 * len(q) / len(E)) for q in seg]; s['구역일거리'] = [round(np.mean([p['일'] for p in q]), 1) for q in seg]; s['구역큰사진'] = [round(100 * np.mean([p['큰그림'] >= 60 for p in q])) for q in seg]
        in_ = [p for p in E if 1 < p['p'] < m['n']]; lo = sorted(in_, key=lambda p: p['일']); s['조용'] = [(p['p'], p['일']) for p in lo[:3]]; s['시끄'] = [(p['p'], p['일']) for p in lo[-3:]]
        s['조용자리'] = round(100 * float(np.median([p['p'] for p in lo[:max(3, len(lo) // 10)]])) / m['n']); s['시끄자리'] = round(100 * float(np.median([p['p'] for p in lo[-max(3, len(lo) // 10):]])) / m['n'])
        out[k] = s; print(m['t'], json.dumps(s, ensure_ascii=False))
    D = [stat(load(f'{d}/decks', f'd{i}')[1:]) for i in range(1, 13)]                    # 지침 없는 클로드 열두 벌(teams/L/벌/c-*), 표지 뺌
    keys = ['일거리', '일거리폭', '옆쪽차', '밝기옆차', '빈옆차', '큰사진몫']
    print('AI 열두 벌 가운데값', {k: float(np.median([x[k] for x in D])) for k in keys}, '범위', {k: (min(x[k] for x in D), max(x[k] for x in D)) for k in keys})
    print('잡지 가운데값', {k: float(np.median([s[k] for s in out.values()])) for k in keys + ['큰사진사이', '큰사진없는줄', '섞은없는줄', '글면잇달아', '약속몫']})
    json.dump(dict(mag=out, ai=D), open(f'{d}/rhythm.json', 'w'), ensure_ascii=False)
