#!/usr/bin/env python3
"""소스 창고 거르기. check.py [--links index.json …] — 문제가 있으면 1로 끝난다."""
import collections, json, os, sys
from urllib.parse import urlsplit

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sources.jsonl')
NEED = ('id', 'kind', 'url', 'name', 'country', 'era', 'zone', 'why', 'license', 'by')
DULL = ('깔끔', '세련', '예쁘', '모던', '심플')


def key(u):
    s = urlsplit(u)
    return s.netloc.lower().removeprefix('www.') + s.path.rstrip('/') + ('?' + s.query if s.query else '')


def main(a):
    rows = [json.loads(x) for x in open(P, encoding='utf-8') if x.strip()]
    if a[:1] == ['--links']:
        got = {key(i['url']): i for f in a[1:] for i in json.load(open(f, encoding='utf-8')) if i.get('kind') == 'link'}
        for r in rows:
            i = got.get(key(r['url']))
            if i:
                r['checked'] = {'at': i['at'][:10], 'status': i.get('status'), 'ok': i['ok']}
        with open(P, 'w', encoding='utf-8') as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)
    bad, seen, ids = [], {}, set()
    dom = collections.Counter(urlsplit(r.get('url', '')).netloc.removeprefix('www.') for r in rows)
    for r in rows:
        w = r.get('id', '?')
        miss = [k for k in NEED if not r.get(k)]
        if miss:
            bad.append(f'{w}: 빈칸 {miss}')
        if w in ids:
            bad.append(f'{w}: 같은 id')
        ids.add(w)
        k = key(r.get('url', ''))
        if k in seen:
            bad.append(f'{w}: {seen[k]}와 같은 주소')
        seen[k] = w
        if r.get('kind') == 'use' and not r.get('license_url'):
            bad.append(f'{w}: 허락 조건 주소 없음')
        if len(r.get('why', '')) < 15 or (len(r['why']) < 30 and any(d in r['why'] for d in DULL)):
            bad.append(f'{w}: 왜 쿨한지가 흐림')
        if (r.get('checked') or {}).get('status') in (404, 410):
            bad.append(f'{w}: 사라진 주소')
    bad += [f'{d}: 한 도메인 {n}줄' for d, n in dom.items() if n > 10]
    print(f'{len(rows)}줄, 도메인 {len(dom)}')
    for k in ('country', 'era', 'zone', 'field', 'kind'):
        c = collections.Counter(str(r.get(k)) for r in rows)
        print(k, ', '.join(f'{x} {n}' for x, n in c.most_common(12)))
    us = sum(r.get('country') == 'US' and r.get('field') == 'app' for r in rows)
    if len(rows) >= 100 and us > len(rows) / 5:
        bad.append(f'미국 앱·사이트가 {us}줄로 다섯에 하나를 넘음')
    print('\n'.join(bad) or '문제 0')
    return bool(bad)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
