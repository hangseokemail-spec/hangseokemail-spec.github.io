#!/usr/bin/env python3
"""표지 많이 재기(stat 자리).
  covers.py pick                목록(json)에서 표지를 제비뽑아 jobs.json
  covers.py get                 곳마다 1초에 한 장씩 내려받기(이미 있는 것은 건너뜀)
  covers.py measure             모두 재서 measured.json
  (파이썬에서) table(), titles(), perm(값, 가름, 층)   제호를 한 표로 보는 순열 검정. 쓰는 보기는 covers_stat.py
그림은 /home/user/zref/stat/에만 둔다. 저장소에는 CSV만."""
import csv, glob, json, os, random, re, subprocess, sys, threading, time
import numpy as np
R = '/home/user/zref/'; S = R + 'stat/'
J = lambda f: json.load(open(S + f)) if os.path.exists(S + f) else {}

# 부수 상위 50: 미국 2025-09, 영국 2024, 프랑스 2025 (en.wikipedia List of magazines by circulation, AAM·ABC·ACPM 옮김)
MASS = set('5722 7476 2145 5880 2450 4810 8355 32982 30744 4440 4526 1478 7893 4604 2820 6161 3624 1103 7376 3609 2878 8362 5883 1173 1570 2185 2882 '
           '6873 7458 3851 33289 6052 5523 5283 5520 4278 8450 4740 1420 5059 3453 5519 6686 5280 7204 '
           '8584 30057 30131 6420 6833 5410 8417 3806 3296 4993 6622'.split())
# 2026년 ASME(엘리) 디자인·사진·표지·종합 부문 수상이나 후보. 디자인으로 이름난 것은 아래 DES에 따로
AWARD = set('5580 2820 8355 3270 34899 4604 8496 1570 8125 3624 4810 3609 7072 6184 6049 6161 3287'.split())
DES = set('38428 38403 1643 3490 6334 37860 37854 5248 5002 43688 38757 4235 46077 40302 1273'.split())
KR = {'경제': '매경 Economy|한경비즈니스|이코노미스트|이코노미 조선|한경머니|포브스 코리아|포춘코리아|HBR|DBR|매경 럭스맨|이코노미 인사이트',
      '시사': '시사IN|한겨레21|시사저널|주간조선|주간경향|월간조선|신동아|주간동아|월간 중앙|빅이슈 코리아',
      '과학': '과학동아|Newton|내셔널 지오그래픽 National Geograp|BBC Science|MIT 테크', '어린이': '어린이 과학동아|초등 독서평설|과학소년|위즈키즈|고래가 그랬어|어린이 수학동아|월간 개똥이네',
      '집': '메종 Maison|행복이 가득한 집|까사리빙|전원속의', '요리': '월간식당|파티씨에|커피 Coffee|바 앤 다이닝', '여성생활': '여성동아|우먼센스|여성조선|주부생활|전원생활|좋은생각',
      '예술디자인': '디자인 Design|월간 미술|아트인컬처|퍼블릭 아트|매거진 B|보스토크|월간 사진|일러스트 ILLUST', '남성': '맥심 Maxim|모터트렌드|아레나 옴므|오토카', '연예': '씨네21|롤링스톤|더스타|재즈피플|시어터플러스',
      '운동': '베스트 일레븐|점프볼|골프 다이제스트|더발리볼|포포투', '여행': '트래비|뚜르드몽드|여행스케치|내셔널 지오그래픽 트래블러', '문학교양': '문학동네|릿터|악스트|창작과 비평|뉴필로소퍼|미스테리아|월간 샘터|현대문학'}
FJ = dict.fromkeys('1482 5766 5828x'.split(), '시사') | dict.fromkeys('1497 1783 1231860 1281679808 1281679720'.split(), '업계') | dict.fromkeys('228 1281682861 2289 1281693848 1281683055 608 1281702860'.split(), '여성생활') | \
     dict.fromkeys('2066 2445 244 5807 1281687391 884 1281682715 1281680683 1281690820 2614 1281690942'.split(), '취미') | dict.fromkeys('1224110'.split(), '연예') | {'1281704305': '어린이', '1281679771': '어린이', '1281680620': '여행', '12802992': '여행'}
FG = {'여성패션': '패션', '남성패션': '남성', '생활': '어린이', '예술': '예술디자인', '교육어린이': '어린이'}
CB = {'esquire': ('Esquire', '6303', '남성'), 'gq': ('GQ', '8355', '남성'), 'popular-mechanics': ('Popular Mechanics', '3067', '과학'), 'scientific-american': ('Scientific American', None, '과학'), 'smithsonian': ('Smithsonian Magazine', '8362', '과학'),
      'southern-living': ('Southern Living', '4526', '집'), 'architectural-digest': ('Architectural Digest', '1173', '예술디자인'), 'better-homes-and-gardens': ('Better Homes and Gardens', '1478', '집'), 'food-wine': ('Food & Wine', '2878', '요리'),
      'bon-appetit': ('Bon Appetit', '1570', '요리'), 'mens-health': ("Men's Health", '6977', '남성'), 'time': ('TIME Magazine', '6049', '시사'), 'vogue': ('Vogue', '3624', '패션')}


def okz(lab, i, first):
    lab = lab or ''
    if re.search(r'2026|2027|-26\b', lab): return True
    if re.search(r'dec\w* 2025|winter 2025', lab, re.I): return True
    return not re.search(r'20[12]\d', lab) and i <= 8 and (first or '') >= '2026-11'


def pick():
    rnd = random.Random(20261224); jobs = []; old_ids = {v[1] for v in CB.values()}
    Z = {}
    for f in ('zin.json', 'zin3.json', 'zin2.json'): 
        for k, v in J(f).items(): Z.setdefault(k, v)
    for k, v in Z.items():
        if v['c'] == 'JP' and k not in ('37860', '37854'): continue       # 일본은 후지산 목록으로
        c = [(x[1], x[2]) for i, x in enumerate(v['iss']) if x[2] and okz(x[1], i, v['iss'][0][3])]
        n = 4 if k in MASS | AWARD | DES | old_ids else 1
        for a, (lab, u) in enumerate(rnd.sample(c, min(n, len(c)))):
            jobs.append(dict(set='new', mag=v['name'], tid='z' + k, c=v['c'], g=v['g'], when=lab or '모름', url=u, mass=k in MASS, award=k in AWARD, des=k in DES, f=f'new/z{k}-{a}.jpg'))
    rnd = random.Random(7)
    of = {k: v for k, v in J('old_fj.json').items() if v}
    for k, v in J('fujisan.json').items():
        c = [x for x in v['iss'] if (d := re.search(r'発売日(\d{4})年(\d\d)', x[1])) and '2025-12' <= d[1] + '-' + d[2] <= '2026-12']
        for a, (u, lab) in enumerate(rnd.sample(c, min(4 if k in of else 1, len(c)))):
            jobs.append(dict(set='new', mag=v['title'].split('のバック')[0], tid='z37854' if k == '1217008' else 'f' + k, c='JP', g=FJ.get(k, FG.get(v['g'], v['g'])), when=re.search(r'発売日(\d{4}年\d\d月)', lab)[1], url=u, f=f'new/f{k}-{a}.jpg'))
    rnd = random.Random(8); A = J('aladin.json')
    for g, names in KR.items():
        for i, n in enumerate(names.split('|')):
            c = [(k, x) for k, x in A.items() if x['t'].startswith(n) and x['d'] and '2025-12' <= x['d'] <= '2026-12' and '세트' not in x['t']]
            if n == '과학동아': c = [z for z in c if z[1]['t'].startswith('과학동아')]
            for k, x in rnd.sample(c, min(1, len(c))):
                jobs.append(dict(set='new', mag=n, tid=f'k{g}{i}', c='KR', g=g, when=x['d'], url=x['img'].replace('cover200', 'cover500'), sales=x['s'], f=f'new/k{k}.jpg'))
    rnd = random.Random(9)
    for t in 'allure arena cosmo dazed elle esq gq mc mennob noble singles vogue w wwd'.split():
        p = rnd.choice(sorted(glob.glob(R + f'fash-asia/kb/{t}_*.jpg')))
        jobs.append(dict(set='new', mag=t + ' korea', tid='kb' + t, c='KR', g='남성' if t in ('arena', 'esq', 'gq', 'mennob') else '패션', when=p[-10:-4], url='교보문고(fash-asia 자리 목록)', f=p))
    for p in rnd.sample(sorted(glob.glob(R + 'econ-en/eco/*.jpg')), 4):
        d = p[-14:-6]; jobs.append(dict(set='new', mag='The Economist', tid='economist', c='GB', g='경제', when=d, url=f'https://www.economist.com/weeklyedition/{d[:4]}-{d[4:6]}-{d[6:]}', mass=True, f=p))
    for y, s in ((2026, 'new'), (2006, 'old')):
        for w in rnd.sample(range(2, 50), 5):
            jobs.append(dict(set=s, mag='Der Spiegel', tid='spiegel', c='DE', g='시사', when=f'{y}-{w}주', url=f'https://cdn.magazin.spiegel.de/EpubDelivery/image/title/sp/{y}/{w}/600', f=f'{s}/sp{y}-{w}.jpg'))
    rnd = random.Random(10)
    for k, v in J('old_cb.json').items():
        if k not in CB or not v: continue
        n, z, g = CB[k]; v = [x for x in v if 2005 <= x[2] <= 2007]
        if not z or k in ('bon-appetit', 'vogue'): continue     # 열어 보니 앞은 Cuisine at Home이고 뒤는 영국판이 섞였다
        for a, (u, lab, y) in enumerate(rnd.sample(v, min(5, len(v)))):
            jobs.append(dict(set='old', mag=n, tid='z' + z, c='US', g=g, when=lab.split(' - ')[-1][:20] if str(y) in lab.split(' - ')[-1] else str(y), url='https://www.coverbrowser.com' + u, f=f'old/{k}-{a}.jpg'))
    rnd = random.Random(11)
    for k, v in of.items():
        f = J('fujisan.json').get(k)
        if not f: continue
        for a, (u, lab) in enumerate(rnd.sample(v, min(4, len(v)))):
            jobs.append(dict(set='old', mag=f['title'].split('のバック')[0], tid='f' + k, c='JP', g=FJ.get(k, FG.get(f['g'], f['g'])), when=re.search(r'発売日(\d{4}年\d\d月)', lab)[1], url=u, f=f'old/f{k}-{a}.jpg'))
    for x in json.load(open(R + 'award/asme.json')):
        if 'cover' in x['cat'] and x.get('f') and os.path.exists(R + 'award/' + x['f']):
            jobs.append(dict(set='asme', mag=x['txt'].split(' / ')[0][:40], tid='asme' + x['txt'].split(' / ')[0][:20], c='US', g='상표지', when='2025(2026년 상)', url=x['url'], win=x['win'], f=R + 'award/' + x['f']))
    for j in jobs:                                                     # 후지산 큰 그림(_n은 폭 150뿐)
        if 'fujisan' in j['url']: j['url'] = j['url'].replace('_n.jpg', '_o.jpg'); j['f'] = j['f'].replace('/f', '/F').replace('/z37854', '/F37854')
    json.dump(jobs, open(S + 'jobs.json', 'w'), ensure_ascii=False, indent=0)
    from collections import Counter
    for s in ('new', 'old', 'asme'):
        q = [j for j in jobs if j['set'] == s]; print(s, len(q), '제호', len({j['tid'] for j in q}), Counter(j['c'] for j in q), Counter(j['g'] for j in q))
    q = [j for j in jobs if j['set'] == 'new']; print('부수', sum(bool(j.get('mass')) for j in q), '상', sum(bool(j.get('award')) for j in q), '이름난', sum(bool(j.get('des')) for j in q))


def get():
    jobs = [j for j in json.load(open(S + 'jobs.json')) if not j['f'].startswith('/')]; H = {}
    for j in jobs: H.setdefault(j['url'].split('/')[2], []).append(j)
    def run(h, js):
        bad = 0
        for j in js:
            p = S + j['f']
            if os.path.exists(p) and os.path.getsize(p) > 4000: continue
            t0 = time.time(); subprocess.run(['curl', '-sfL', '-m', '40', '-A', 'Mozilla/5.0', '-o', p, j['url']]); time.sleep(max(0, t0 + 1.05 - time.time()))
            ok = os.path.exists(p) and os.path.getsize(p) > 4000; bad = 0 if ok else bad + 1
            if not ok: print('못 받음', j['f'], j['url'][:110], flush=True)
            if bad >= 6: print('물러남', h, flush=True); return
        print('끝', h, len(js), flush=True)
    T = [threading.Thread(target=run, args=a) for a in H.items()]; [t.start() for t in T]; [t.join() for t in T]


def oklch(a):
    """sRGB 0~1 배열 -> L, C, h(도)"""
    a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    m = a @ np.array([[.4122214708, .2119034982, .0883024619], [.5363325363, .6806995451, .2817188376], [.0514459929, .1073969566, .6299787005]])
    x = np.cbrt(m) @ np.array([[.2104542553, 1.9779984951, .0259040371], [.7936177850, -2.4285922050, .7827717662], [-.0040720468, .4505937099, -.8086757660]])
    return x[..., 0], np.hypot(x[..., 1], x[..., 2]), np.degrees(np.arctan2(x[..., 2], x[..., 1])) % 360, x


def one(p, wide=420, FD=[], TD=[]):
    import cv2
    im = cv2.imread(p)
    if im is None: return None
    h0, w0 = im.shape[:2]; h = round(480 * h0 / w0)
    if not .8 < h0 / w0 < 1.9: return None
    if w0 > wide: im = cv2.resize(im, (wide, round(wide * h0 / w0)), interpolation=cv2.INTER_AREA)   # 받은 곳마다 다른 크기를 맞춘다
    s = cv2.resize(im, (480, h), interpolation=cv2.INTER_AREA); r = s[..., ::-1] / 255.
    q = cv2.resize(s, (120, h // 4), interpolation=cv2.INTER_AREA)[..., ::-1] / 255.
    L, C, H, X = oklch(q); v = X.reshape(-1, 3).astype(np.float32)
    cv2.setRNGSeed(1); _, lab, cen = cv2.kmeans(v, 16, None, (3, 20, .001), 2, cv2.KMEANS_PP_CENTERS)
    n = np.bincount(lab.ravel(), minlength=16); g = []
    for i in np.argsort(-n):                                   # oklab 거리 0.09 안은 한 색
        for e in g:
            if np.linalg.norm(e[0] - cen[i]) < .09: e[1] += n[i]; break
        else: g.append([cen[i], int(n[i])])
    g.sort(key=lambda e: -e[1]); t = sum(e[1] for e in g)
    big = [(e[0][0], float(np.hypot(e[0][1], e[0][2])), float(np.degrees(np.arctan2(e[0][2], e[0][1])) % 360), e[1] / t) for e in g[:2]]
    if len(big) < 2: big += [(big[0][0], big[0][1], big[0][2], 0.)]
    y = cv2.cvtColor(s, cv2.COLOR_BGR2GRAY); b = 12; Hh, W = h // b * b, 480
    sd = y[:Hh].reshape(Hh // b, b, W // b, b).astype(float).std(axis=(1, 3))
    ed = cv2.Canny(cv2.GaussianBlur(y, (3, 3), 0), 60, 140) > 0
    jpg = len(cv2.imencode('.jpg', cv2.resize(s, (360, round(360 * h / 480))), [1, 75])[1]) * 8 / (360 * round(360 * h / 480))
    if not FD: FD.append(cv2.FaceDetectorYN.create(S + 'm/yunet.onnx', '', (480, h), .75, .3, 50))
    FD[0].setInputSize((480, h)); _, F = FD[0].detect(s); F = [] if F is None else [f for f in F if f[3] / h > .04]
    F = sorted(F, key=lambda f: -f[3])
    if not TD:
        m = cv2.dnn_TextDetectionModel_DB(S + 'm/text_detection_en_ppocrv3_2023may.onnx'); m.setBinaryThreshold(.3); m.setPolygonThreshold(.5); m.setMaxCandidates(300); m.setUnclipRatio(1.6)
        m.setInputParams(1 / 255., (736, 960), (122.67891434, 116.66876762, 104.00698793)); TD.append(m)
    B, _ = TD[0].detect(cv2.resize(im, (736, 960))); M = np.zeros((960, 736), np.uint8); hs = []
    for bx in B:
        bx = np.array(bx, np.int32); cv2.fillPoly(M, [bx], 1); hs.append(min(np.linalg.norm(bx[0] - bx[1]), np.linalg.norm(bx[1] - bx[2])) / 960)
    hs = sorted(hs, reverse=True); f = F[0] if F else None; col = C > .1
    warm = col & ((H < 110) | (H > 330)); wid = max(1, col.sum())
    return {'세로비': h0 / w0, '색수': sum(e[1] / t >= .03 for e in g), '색1_L': big[0][0], '색1_C': big[0][1], '색1_h': big[0][2], '색1_몫': big[0][3] * 100, '색2_L': big[1][0], '색2_C': big[1][1], '색2_h': big[1][2], '색2_몫': big[1][3] * 100,
            '두색_몫': (big[0][3] + big[1][3]) * 100, '두색_밝기차': abs(big[0][0] - big[1][0]), '평균밝기': float(L.mean()), '평균채도': float(C.mean()), '진한색': float((C > .12).mean() * 100), '빨강몫': float(((C > .12) & ((H < 42) | (H > 350))).mean() * 100), '따뜻한몫': float(warm.sum() / wid * 100),
            '빈자리': float((sd < 4).mean() * 100), '가장자리': float(ed.mean() * 100), '압축': jpg,
            '얼굴수': len(F), '얼굴높이': float(f[3] / h * 100) if F else 0., '얼굴x': float((f[0] + f[2] / 2) / 480 * 100) if F else None, '얼굴y': float((f[1] + f[3] / 2) / h * 100) if F else None,
            '글덩이': len(hs), '글넓이': float(M.mean() * 100), '큰글높이': hs[0] * 100 if hs else 0., '글크기비': hs[0] / np.median(hs) if hs else 1.}


def measure():
    import cv2, hashlib; cv2.setNumThreads(3); out = []; seen = set()
    old = {x['f']: x for x in J('measured.json') or []}   # 재는 법을 바꾸면 measured.json을 지운다
    for j in json.load(open(S + 'jobs.json')):
        p = j['f'] if j['f'].startswith('/') else S + j['f']
        if not os.path.exists(p): continue
        m = hashlib.md5(open(p, 'rb').read()).hexdigest()
        if m in seen: print('같은 그림', j['mag'], j['f']); continue
        seen.add(m); o = old.get(j['f'])
        if o and o.get('md5') == m: out.append({**o, **j}); continue
        r = one(p)
        if r is None: print('못 잼', j['mag'], j['f']); continue
        out.append({**j, 'md5': m, **{k: round(float(v), 3) if v is not None else None for k, v in r.items()}})
    OT = {j['tid'] for j in out if j['set'] == 'old' and j['c'] == 'JP'}         # 일본 옛 표지는 폭 300이라 짝도 300으로 다시 잰다
    for j in [j for j in out if j['set'] == 'new' and j['tid'] in OT]:
        o = old.get('300:' + j['f']); out.append(o if o else {**j, 'set': 'new300', 'f': '300:' + j['f'], **{k: round(float(v), 3) if v is not None else None for k, v in one(S + j['f'], 300).items()}})
    json.dump(out, open(S + 'measured.json', 'w'), ensure_ascii=False, default=float); print(len(out))


KEY = '색수 두색_몫 두색_밝기차 평균밝기 평균채도 진한색 빨강몫 빈자리 가장자리 압축 얼굴있음 얼굴높이 글덩이 글넓이 큰글높이 글크기비'.split()


def table(f=S + 'measured.json'):
    import pandas as pd
    d = pd.DataFrame(json.load(open(f))); d['얼굴있음'] = (d['얼굴높이'] > 0) * 100.
    d.loc[d['얼굴높이'] == 0, '얼굴높이'] = np.nan                        # 얼굴 높이는 얼굴이 있는 표지끼리만
    for k in ('mass', 'award', 'des'): d[k] = d[k].fillna(False).astype(bool) if k in d else False
    return d


def titles(d, by=['tid', 'c', 'g', 'mass', 'award', 'des']):
    return d.groupby(by, as_index=False)[KEY].mean()                   # 제호 하나가 한 표


def perm(x, a, strata=None, n=10000, seed=1):
    """a가 참인 쪽과 거짓인 쪽의 평균 차이. strata 안에서만 이름표를 섞는다. (차이, 양쪽 p, 표준편차로 나눈 차이)"""
    x = np.asarray(x, float); a = np.asarray(a, bool); ok = ~np.isnan(x); x, a = x[ok], a[ok]
    s = np.zeros(len(x), int) if strata is None else np.unique(np.asarray(strata)[ok], return_inverse=True)[1]
    xr = x.copy(); keep = np.zeros(len(x), bool)
    for k in np.unique(s):
        i = s == k
        if a[i].any() and (~a[i]).any(): keep |= i
        xr[i] -= x[i].mean()
    xr, a, s = xr[keep], a[keep], s[keep]
    if a.sum() < 3 or (~a).sum() < 3: return (np.nan,) * 3
    W = lambda b: xr[b].mean() - xr[~b].mean()
    d = W(a); r = np.random.default_rng(seed); G = [np.where(s == k)[0] for k in np.unique(s)]; c = 0; b = a.copy()
    for _ in range(n):
        for g in G: b[g] = a[g][r.permutation(len(g))]
        c += abs(W(b)) >= abs(d) - 1e-12
    return d, (c + 1) / (n + 1), d / (x.std() + 1e-9)


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); q = np.empty(len(p)); m = 0
    for r, i in enumerate(o): m = max(m, min(1, p[i] * (len(p) - r))); q[i] = m
    return q


if __name__ == '__main__':
    c = (sys.argv + [''])[1]
    if c in ('pick', 'get', 'measure'): globals()[c](*sys.argv[2:])
    else: print(__doc__)
