#!/usr/bin/env python3
"""공개 소장품 찾기와 받기(W팀). 열쇠 없이 된다. 사용 허락 칸을 함께 보여 준다.
  get.py met "moon jar Korea" [-n 8]       메트로폴리탄(퍼블릭 도메인만)
  get.py cma "Korean celadon"              클리블랜드(CC0만)
  get.py aic "textile Peru"                시카고(퍼블릭 도메인만)
  get.py wm  "Chrysochroa fulgidissima"    위키미디어 공용(파일마다 허락 표시)
  get.py save <그림 주소> <저장.jpg> [긴 변 px]   받아서 줄여 저장
"""
import io, json, sys, time, urllib.parse as up, urllib.request as ur
UA = {'User-Agent': 'design-study/1.0 (research script)'}


def raw(u):
    for i in range(4):
        try:
            return ur.urlopen(ur.Request(u, headers=UA), timeout=40).read()
        except Exception as e:
            if i == 3:
                raise
            time.sleep(3 * (i + 1) if '429' in str(e) else 1)


def j(u):
    return json.loads(raw(u))


def met(q, n):
    ids = (j(f'https://collectionapi.metmuseum.org/public/collection/v1.1/search?hasImages=true&isPublicDomain=true&limit={min(n * 3, 80)}&q=' + up.quote(q)).get('objectIDs') or [])[:n * 3]
    for i in ids:
        if n <= 0:
            break
        try:
            o = j(f'https://collectionapi.metmuseum.org/public/collection/v1/objects/{i}')
        except Exception:
            continue
        if o.get('isPublicDomain') and o.get('primaryImage'):
            n -= 1
            print(f"{o['title']} | {o['culture']} | {o['objectDate']} | {o['medium'][:60]} | {o['dimensions'][:80]} | CC0\n  {o['objectURL']}\n  {o['primaryImage']}")


def cma(q, n):
    for o in j(f'https://openaccess-api.clevelandart.org/api/artworks/?cc0=1&has_image=1&limit={n}&q=' + up.quote(q))['data']:
        print(f"{o['title']} | {(o.get('culture') or [''])[0]} | {o['creation_date']} | {(o.get('technique') or '')[:60]} | {(o.get('measurements') or '')[:80]} | CC0\n  {o['url']}\n  {o['images']['web']['url']}")


def aic(q, n):
    r = j(f'https://api.artic.edu/api/v1/artworks/search?query[term][is_public_domain]=true&limit={n}&fields=id,title,date_display,image_id,place_of_origin,medium_display,dimensions&q=' + up.quote(q))
    for o in r['data']:
        print(f"{o['title']} | {o['place_of_origin']} | {o['date_display']} | {(o['medium_display'] or '')[:60]} | {(o['dimensions'] or '')[:80]} | CC0\n  https://www.artic.edu/artworks/{o['id']}\n  https://www.artic.edu/iiif/2/{o['image_id']}/full/1686,/0/default.jpg")


def wm(q, n):
    for t in range(4):  # 붐비면 busy 오류가 온다
        r = _wm(q, n)
        if 'error' not in r:
            break
        time.sleep(4 * (t + 1))
    else:
        sys.exit('위키미디어 찾기가 붐빔: 잠시 뒤 다시')
    _wm_show(r)


def _wm(q, n):
    return j('https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&prop=imageinfo&iiprop=url|extmetadata&iiurlwidth=1280'
          f'&gsrlimit={n}&gsrsearch=' + up.quote(q + ' filetype:bitmap'))


def _wm_show(r):
    for o in (r.get('query') or {'pages': {}})['pages'].values():
        i = o['imageinfo'][0]
        m = i.get('extmetadata', {})
        print(f"{o['title']} | {m.get('LicenseShortName', {}).get('value')} | {m.get('DateTimeOriginal', {}).get('value', '')[:40]}\n  {i['descriptionurl']}\n  {i.get('thumburl') or i['url']}")


def save(u, f, w=1400):
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw(u)))).convert('RGB')
    im.thumbnail((int(w), int(w)))
    im.save(f, quality=82)
    print(f, im.size)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == 'save':
        save(*a[1:])
    else:
        n = 8
        if '-n' in a:
            k = a.index('-n')
            n = int(a[k + 1])
            del a[k:k + 2]
        {'met': met, 'cma': cma, 'aic': aic, 'wm': wm}[a[0]](' '.join(a[1:]), n)
