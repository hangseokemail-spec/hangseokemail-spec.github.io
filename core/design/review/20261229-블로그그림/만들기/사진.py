"""저작권을 포기한 사진(CC0, 퍼블릭 도메인)을 플리커에서 찾고, 받고, 오린다.
python3 사진.py 찾기 <폴더> "gas ship" "lng tanker"     번호가 적힌 한눈 보기(찾은것.jpg)가 나온다. 영어로 찾는다.
python3 사진.py 받기 <폴더> 12 이름                      원본과 작가, 허락을 적은 사진목록.json. 허락이 다르면 받지 않는다.
python3 사진.py 오리기 받은.jpg 오린.webp x0 y0 x1 y1    네모 안의 물건을 오린다. 분홍 바탕 확인.jpg를 꼭 본다.
    배경이 남으면 뒤에 붙인다. 점은 원래 사진의 x,y이고 ;로 잇는다.
    빼기=x,y;x,y;x,y      그 안은 배경이다(하늘, 바닥). 여러 번 써도 된다.
    살리기=x,y;x,y;x,y    그 안은 물건이다.
    둘레=x,y;x,y;x,y      물건을 빙 두른 선. 바깥은 모두 버린다.
"""
import io, json, re, subprocess, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
UA = 'Mozilla/5.0 (X11; Linux x86_64) Chrome/125'
def get(u): return subprocess.run(['curl', '-sL', '-m', '40', '-A', UA, u], capture_output=True).stdout
def b58(n):
    A = '123456789abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ'; s = ''
    while n: n, r = divmod(n, 58); s = A[r] + s
    return s
def find(folder, *words):
    F = Path(folder); F.mkdir(parents=True, exist_ok=True); L = []
    for q in words:   # license 8 미국 정부, 9 CC0, 10 퍼블릭 도메인 표시
        h = get('https://www.flickr.com/search/?' + urllib.parse.urlencode({'text': q, 'license': '8,9,10', 'sort': 'relevance'})).decode('utf8', 'ignore'); n = 0
        for m in re.finditer(r'live\.staticflickr\.com(?:\\?/)(\d+)(?:\\?/)(\d+)_([0-9a-f]+)', h):
            if m[2] not in [x[1] for x in L] and n < 16: L.append(m.groups()); n += 1
        print(q, n)
    if not L: sys.exit('하나도 없다. 더 쉬운 영어 낱말로 바꾸거나, 플리커가 막혔는지 본다.')
    with ThreadPoolExecutor(6) as e: P = list(e.map(lambda t: get(f'https://live.staticflickr.com/{t[0]}/{t[1]}_{t[2]}_n.jpg'), L))
    S = Image.new('RGB', (1600, (len(L) + 7) // 8 * 190), 'white'); d = ImageDraw.Draw(S)
    for i, b in enumerate(P):
        x, y = i % 8 * 200, i // 8 * 190
        try: a = Image.open(io.BytesIO(b)).convert('RGB'); a.thumbnail((196, 160)); S.paste(a, (x, y))
        except Exception: pass
        d.text((x, y + 163), str(i), fill='black', font=ImageFont.load_default(20))
    S.save(F / '찾은것.jpg'); (F / '찾은것.json').write_text(json.dumps(L)); print('볼 것:', F / '찾은것.jpg')
def take(folder, no, name):
    F = Path(folder); i = json.loads((F / '찾은것.json').read_text())[int(no)][1]
    o = json.loads(get('https://www.flickr.com/services/oembed/?format=json&url=https://flic.kr/p/' + b58(int(i))))
    lic = f"{o.get('license')} {o.get('license_url')}"; print(o.get('title'), '|', o.get('author_name'), '|', lic, '|', o.get('web_page'))
    if not re.search(r'publicdomain|CC0|public domain|usgov|United States Government', lic, re.I): sys.exit('저작권을 포기한 사진이 아니다. 다른 번호를 고른다.')
    p = get(o['web_page']).decode('utf8', 'ignore').replace('\\/', '/')
    s = {re.search(r'_([a-z0-9]+)\.\w+$', x)[1]: x for x in set(re.findall(rf'live\.staticflickr\.com/\d+/{i}_[0-9a-f]+(?:_\w+)?\.(?:jpg|png)', p))}
    u = next((s[z] for z in ('4k', '3k', 'k', 'h', 'o', 'b') if z in s), None)
    if not u: sys.exit('큰 사진을 못 찾았다. 다른 번호를 고른다.')
    (F / f'{name}.jpg').write_bytes(get('https://' + u)); print(F / f'{name}.jpg', Image.open(F / f'{name}.jpg').size)
    J = F / '사진목록.json'; L = json.loads(J.read_text()) if J.exists() else {}
    L[name] = {'작가': o.get('author_name'), '허락': lic, '주소': o['web_page']}; J.write_text(json.dumps(L, ensure_ascii=False, indent=1))
def cutout(src, dst, *a):
    r = a[:4]; more = [x.split('=') for x in a[4:]]
    im = cv2.imdecode(np.fromfile(src, np.uint8), 1); k = min(1, 1600 / max(im.shape[:2])); im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    x0, y0, x1, y1 = [int(int(v) * k) for v in r]; m = np.zeros(im.shape[:2], np.uint8)
    m[y0:y1, x0:x1] = cv2.GC_PR_FGD
    for name, v in more:
        q = np.int32([[float(t) * k for t in p.split(',')] for p in v.split(';')])
        if name == '둘레': o = np.zeros_like(m); cv2.fillPoly(o, [q], 1); m[o == 0] = cv2.GC_BGD
        elif name in ('빼기', '살리기'): cv2.fillPoly(m, [q], cv2.GC_BGD if name == '빼기' else cv2.GC_FGD)
        else: sys.exit(f'모르는 말: {name}. 둘레, 빼기, 살리기만 쓴다.')
    cv2.grabCut(im, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 8, cv2.GC_INIT_WITH_MASK)
    a = np.isin(m, (1, 3)).astype(np.uint8); n, l, s, _ = cv2.connectedComponentsWithStats(a)
    if n < 2: sys.exit('물건을 못 찾았다. 네모를 넓힌다.')
    a = np.isin(l, [i for i in range(1, n) if s[i, 4] > .05 * s[1:, 4].max()]).astype(np.uint8); a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    A = cv2.GaussianBlur(a * 255, (0, 0), 1); ys, xs = np.where(a); c = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    rgb = cv2.cvtColor(im, cv2.COLOR_BGR2RGB); o = Image.fromarray(np.dstack([rgb, A])[c]); o.save(dst, quality=90)
    b = Image.new('RGB', o.size, '#ff78c8'); b.paste(o, (0, 0), o); v = Path(dst).with_name('확인.jpg'); b.save(v); print(dst, o.size, '볼 것:', v)
if __name__ == '__main__':
    f = {'찾기': find, '받기': take, '오리기': cutout}.get(sys.argv[1] if len(sys.argv) > 1 else '')
    f(*sys.argv[2:]) if f else print(__doc__)
