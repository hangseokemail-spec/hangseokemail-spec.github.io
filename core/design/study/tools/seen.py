#!/usr/bin/env python3
"""이미 본 곳인지 확인한다. 같은 것을 또 하지 않게 새 작품을 고르기 전에 돌린다.
  seen.py                요소와 틀이 본 곳을 도메인별로 묶어 보여 준다
  seen.py 비핸스 uber …  이름, 본 곳, 주소에 그 말이 든 카드·틀·방법·소스 줄
"""
import collections, glob, json, os, sys
from urllib.parse import urlsplit

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def every():
    for kind in ('elements', 'frames'):
        for p in sorted(glob.glob(os.path.join(H, kind, '*', 'card.json'))):
            try:
                yield kind, json.load(open(p, encoding='utf-8'))
            except (OSError, ValueError):  # 다른 자리가 쓰는 중
                pass
    for p in [os.path.join(H, 'methods.jsonl')] + sorted(glob.glob(os.path.join(H, 'sources', '*.jsonl'))):
        if os.path.exists(p):
            for line in open(p, encoding='utf-8'):
                if line.strip():
                    yield os.path.basename(p)[:-6], json.loads(line)


def main(words):
    if words:
        n = 0
        for kind, c in every():
            text = ' '.join(str(c.get(k, '')) for k in ('id', 'name', 'site', 'who', 'url')).lower()
            if any(w.lower() in text for w in words):
                n += 1
                print(f"{kind} [{c.get('id')}] {str(c.get('site') or c.get('who') or c.get('name'))[:70]} {str(c.get('url', ''))[:110]}")
        print(f'{n}줄' if n else '아직 아무도 안 봄')
        return
    dom = collections.defaultdict(list)
    for kind, c in every():
        if kind in ('elements', 'frames'):
            dom[urlsplit(str(c.get('url', ''))).netloc.removeprefix('www.') or '주소 없음'].append(c.get('id'))
    for d, ids in sorted(dom.items(), key=lambda x: -len(x[1])):
        print(d, len(ids), ' '.join(map(str, ids[:4])))


if __name__ == '__main__':
    main(sys.argv[1:])
