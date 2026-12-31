#!/usr/bin/env python3
"""real.jsonl을 읽어 디자인 뱅크 화면(../index.html)이 쓰는 가벼운 목록 ../show.json을 맞춘다.
새로 들어온 작품만 그림을 열어 보고, 빠진 작품은 목록에서도 뺀다. 그림 파일은 저장하지 않고 주소와 잰 값만 남긴다.
  python3 show.py                 새 작품 더하고 빠진 작품 빼기(.github/workflows/design-bank.yml이 저절로 돌린다)
  python3 show.py --sheet 본.jpg   이번에 새로 걸린 그림을 한 장에 모아 눈으로 보기(저장소 밖에 둔다)
  python3 show.py --hide id …     로고나 QR만 나오는 작품을 이름 목록으로 내리기
  python3 show.py --redo id …     주소가 바뀐 작품을 다시 재기"""
import argparse, collections, colorsys, html, io, json, os, re, time, urllib.parse as up, urllib.request as ur
from concurrent.futures import ThreadPoolExecutor

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOW, REAL = os.path.join(H, 'show.json'), os.path.join(H, 'real.jsonl')
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36',
      'Accept-Language': 'ko,en;q=0.8'}


def quote(u):
    p = up.urlsplit(u)
    return up.urlunsplit((p.scheme, p.netloc.encode('idna').decode(), up.quote(p.path, safe="/:@!$&'()*+,;=~-._%"),
                          up.quote(p.query, safe='=&%/:+,;@?~-._!$()*'), ''))


def get(u, limit=900_000, **head):
    with ur.urlopen(ur.Request(quote(u), headers={**UA, **head}), timeout=15) as r:
        return r.headers.get('content-type', ''), r.read(limit), r.geturl()


def pictures(url):
    """작품 주소에서 (갈래, 그림 주소들). 갈래는 img, yt, app, page"""
    host = up.urlsplit(url).netloc
    yt = re.search(r'(?:v=|youtu\.be/|shorts/|embed/)([\w-]{11})', url)
    if 'youtu' in host:
        return 'yt', [f'https://i.ytimg.com/vi/{yt[1]}/hqdefault.jpg'] if yt else []
    if 'apps.apple.com' in host:
        app, land = re.search(r'id(\d+)', url), re.search(r'com/(\w\w)/', url)
        found = json.loads(get(f'https://itunes.apple.com/lookup?id={app[1]}&country={land[1] if land else "us"}')[1])['results']
        return 'app', (found[0].get('screenshotUrls') or found[0].get('ipadScreenshotUrls') or [])[:2] if found else []
    if re.search(r'\.(jpe?g|png|webp|gif|avif)($|\?)', url, re.I):
        return 'img', [url]
    kind, body, final = get(url)
    if kind.startswith('image'):
        return 'img', [url]
    out = []
    for tag in re.findall(r'<meta[^>]+>', body.decode('utf8', 'ignore')):
        if re.search(r'(og:image|twitter:image)["\']', tag):
            c = re.search(r'content=["\']([^"\']+)', tag)
            if c:
                out.append(up.urljoin(final, html.unescape(c[1])))
    return 'page', list(dict.fromkeys(out))[:1]


def box(im, u):
    """흰 여백이나 유튜브의 검은 띠를 뺀 자리 [왼쪽, 위, 폭, 높이]"""
    from PIL import Image, ImageChops
    if 'ytimg' in u:
        return [0, .125, 1, .75]
    w, h = im.size
    c = im.getpixel((0, 0))
    dark = max(c) < 12
    if min(c) < 246 and not dark:
        return None
    b = ImageChops.difference(im, Image.new('RGB', im.size, c)).convert('L').point(lambda v: 255 * (v > 14)).getbbox()
    if not b:
        return None
    if dark:   # 검은 바탕 디자인은 두고, 네모난 그림 둘레의 검은 띠만 뺀다
        g = im.crop(b).convert('L').point(lambda v: 255 * (v > 14))
        W, H = g.size
        if min(W, H) < 40 or min(sum(g.crop(e).resize((50, 50)).histogram()[128:]) for e in ((0, 2, W, 5), (0, H - 5, W, H - 2), (2, 0, 5, H), (W - 5, 0, W - 2, H))) < 2100:
            return None
        return [round(v, 3) for v in (b[0] / w, b[1] / h, (b[2] - b[0]) / w, (b[3] - b[1]) / h)]
    x0, y0, x1, y1 = max(0, b[0] / w - .03), max(0, b[1] / h - .03), min(1, b[2] / w + .03), min(1, b[3] / h + .03)
    return [round(v, 3) for v in (x0, y0, x1 - x0, y1 - y0)] if (x1 - x0) * (y1 - y0) < .72 else None


def palette(im):
    from PIL import Image
    q = im.resize((80, 80)).quantize(24, method=Image.Quantize.MEDIANCUT).convert('RGB')
    out = []
    for n, c in sorted(q.getcolors(6400), reverse=True):
        near = next((o for o in out if sum((a - b) ** 2 for a, b in zip(o[0], c)) < 1700), None)
        if near:
            near[1] += n
        else:
            out.append([c, n])
    out.sort(key=lambda o: -o[1])
    return [['#%02x%02x%02x' % c, round(n / 64)] for c, n in out[:6] if n >= 64]


def bucket(pal):
    """색 열두 칸 가운데 어디에 넣을까"""
    score = collections.Counter()
    for hx, area in pal:
        r, g, b = (int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5))
        hue, light, _ = colorsys.rgb_to_hls(r, g, b)
        hue, chroma = hue * 360, max(r, g, b) - min(r, g, b)
        if chroma < .13:
            k = 'white' if light > .86 else 'black' if light < .2 else 'gray'
            score[k] += area * (.4 if k == 'gray' else .55)
            continue
        if light < .13:
            score['black'] += area * .55
            continue
        k = next((n for top, n in ((14, 'red'), (40, 'orange'), (66, 'yellow'), (165, 'green'), (204, 'sky'), (250, 'blue'),
                                   (292, 'violet'), (345, 'pink')) if hue < top), 'red')
        if k in ('orange', 'red') and light < .45 and chroma < .42 or k == 'orange' and chroma < .3:
            k = 'brown'
        if k == 'pink' and light < .3:
            k = 'violet'
        score[k] += area * (1 + 2 * chroma)
    return score.most_common(1)[0][0] if score else 'gray'


def small(im):
    """바탕 한 색에 작은 무늬 하나뿐이면 대개 누리집 로고다. 눈으로 고른 로고 106장 가운데 25장을 가려냈다"""
    from PIL import Image, ImageChops
    s = im.resize((100, 100))
    top = max(s.quantize(16).convert('RGB').getcolors(10000))[1]
    b = ImageChops.difference(s, Image.new('RGB', s.size, top)).convert('L').point(lambda v: 255 * (v > 28)).getbbox()
    return not b or (b[2] - b[0]) * (b[3] - b[1]) < 3000


def measure(r):
    """작품 하나의 그림을 열어 재기. 못 열면 까닭을 돌려준다"""
    from PIL import Image
    try:
        kind, urls = pictures(r['url'])
        if not urls:
            return None, '그림 없음', None
        im = Image.open(io.BytesIO(get(urls[0], 15_000_000, Referer=r['url'])[1]))
        if min(im.size) < 180 or max(im.size) / min(im.size) >= 4:
            return None, f'그림 크기 {im.size}', None
        im.draft('RGB', (1000, 1000))
        im = im.convert('RGBA')
        white = Image.new('RGBA', im.size, 'white')
        white.alpha_composite(im)
        im = white.convert('RGB')
        im.thumbnail((560, 560))
    except Exception as e:
        return None, f'{type(e).__name__} {e}'[:80], None
    if kind == 'page' and small(im):
        return None, '로고로 보임', None
    x, cut, (w, h) = box(im, urls[0]), im, im.size
    if x:
        cut = im.crop((int(x[0] * w), int(x[1] * h), int((x[0] + x[2]) * w), int((x[1] + x[3]) * h)))
    pal = palette(cut)
    d = dict(u=urls[0], a=round(cut.width / cut.height, 3), c=pal, b=bucket(pal), s=round(min(min(im.size) / 900 + .6 * (r.get('country') == 'KR'), 8.9), 2))
    if x:
        d['x'] = x
    if kind == 'app' and len(urls) > 1:
        d['u2'] = urls[1]
    return d, kind, cut


def sheet(items, path):
    from PIL import Image, ImageDraw
    cols, cw, ch = 8, 200, 190
    s = Image.new('RGB', (cols * cw, -(-len(items) // cols) * ch), 'white')
    d = ImageDraw.Draw(s)
    for n, (i, im) in enumerate(items):
        x, y = n % cols * cw, n // cols * ch
        im.thumbnail((cw - 8, ch - 24))
        s.paste(im, (x + 4, y + 18))
        d.text((x + 4, y + 2), i[:32].encode('ascii', 'replace').decode(), fill='red')
    s.save(path, quality=80)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--sheet')
    p.add_argument('--hide', nargs='+', default=[])
    p.add_argument('--redo', nargs='+', default=[])
    a = p.parse_args()
    show = json.load(open(SHOW, encoding='utf-8'))
    real = [json.loads(x) for x in open(REAL, encoding='utf-8') if x.strip()]
    old = {w['id']: w for w in show['works']}
    todo = [r for r in real if r['id'] not in old or r['id'] in a.redo]
    with ThreadPoolExecutor(8) as ex:
        got = dict(zip([r['id'] for r in todo], ex.map(measure, todo)))
    used = collections.Counter(d['u'] for i, (d, *_) in got.items() if d) + collections.Counter(w['u'] for w in old.values() if 'u' in w and w['id'] not in got)
    room = lambda t: show['map'].get(t) or show['top'].get(t.split('/')[0], 'goods')
    # 대표 그림이 늘 로고였던 누리집은 새로 들어와도 이름만 둔다
    host = lambda r: up.urlsplit(r['url']).netloc
    sites = collections.defaultdict(list)
    for r in real:
        if r['id'] in old and r['id'] not in got:
            sites[host(r)].append('u' in old[r['id']])
    out, new, now = [], [], int(time.time() // 60)
    for r in real:
        i, was = r['id'], old.get(r['id'], {})
        d = dict(id=i, n=r['name'], m=r['maker'], d=r['date'], r=list(dict.fromkeys(room(t) for t in r['work'])), t=r['work'],
                 k=int(r.get('country') in ('KR', '한국')))
        d['in'] = was.get('in', now)   # 들어온 때(분)
        d['r'] += [k for k in was.get('r', []) if k not in d['r'] and i in show['reps'].get(k, [])]
        pic = was
        if i in got:
            pic, why, im = got[i]
            if pic and why == 'page' and used[pic['u']] > 1:   # 여러 작품이 함께 쓰는 대표 그림은 대개 로고다
                pic, why = None, '여럿이 같은 그림'
            if pic and why == 'page' and len(sites[host(r)]) > 1 and not any(sites[host(r)]):
                pic, why = None, '이 누리집은 늘 로고'
            if pic:
                new.append((i, im))
            else:
                print(f'이름만: {i} ({why})')
        if pic and i not in a.hide:
            d.update({k: pic[k] for k in ('u', 'u2', 'a', 'c', 'b', 'x', 's') if k in pic})
        out.append(d)
    gone = set(old) - {r['id'] for r in real}
    show['works'] = out
    with open(SHOW + '.new', 'w', encoding='utf-8') as f:
        json.dump(show, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(SHOW + '.new', SHOW)
    if a.sheet and new:
        sheet(new, a.sheet)
    print(f"show.json {len(out)}점, 그림 {sum('u' in d for d in out)}점. 새로 {len(todo)}점(그림 {len(new)}점), 뺀 것 {len(gone)}점")


if __name__ == '__main__':
    main()
