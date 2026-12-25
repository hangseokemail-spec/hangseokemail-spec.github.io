#!/usr/bin/env python3
"""실물 목록을 살피고(check) 공개용 목록을 만든다(public). 규칙은 ../실물.md
  python3 real.py check Y      한 팀 것만
  python3 real.py check        모두
  python3 real.py public       그림 없이 이름, 주소, 잰 값과 해석만 ../real.jsonl로"""
import json, os, sys, glob
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.environ.get('REAL', '/mnt/project-files/design-study/실물/')
NEED = ('id', 'team', 'work', 'name', 'maker', 'date', 'chosen', 'url', 'why', 'eye', 'files', 'parts')
SCREENS = {f'{w}/{s}' for w, v in json.load(open(os.path.join(H, 'works.json'), encoding='utf-8')).items() for s in v}


def rows(team=''):
    for p in sorted(glob.glob(os.path.join(ROOT, team or '*', '목록.jsonl'))):
        for n, line in enumerate(open(p, encoding='utf-8'), 1):
            if line.strip():
                yield p, n, json.loads(line)


def opens(u):
    import urllib.request
    try:
        q = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0', 'Accept-Language': 'ko,en'})
        return urllib.request.urlopen(q, timeout=20).status < 400
    except Exception:
        return False


def check(team):
    from PIL import Image
    from concurrent.futures import ThreadPoolExecutor
    urls = sorted({r[k] for _, _, r in rows(team) if not r.get('opened') for k in ('url', 'proof') if str(r.get(k, '')).startswith('http')})
    memo = os.path.join(ROOT, '열린주소.json')   # 한번 열린 주소는 다시 두드리지 않는다(앱스토어가 막는다)
    done = set(json.load(open(memo, encoding='utf-8'))) if os.path.exists(memo) else set()
    urls = [u for u in urls if u not in done]
    with ThreadPoolExecutor(8) as ex:
        ok = dict(zip(urls, ex.map(opens, urls)))
    json.dump(sorted(done | {u for u in urls if ok[u]}), open(memo, 'w', encoding='utf-8'), ensure_ascii=False)
    seen, bad, n = {}, 0, 0
    for p, i, r in rows(team):
        n += 1
        e = [f'{k} 없음' for k in NEED if not r.get(k)]
        e += [f'works.json에 없는 화면: {w}' for w in r.get('work', []) if w not in SCREENS]
        if r.get('id') in seen:
            e.append('이름이 겹침')
        seen[r.get('id')] = 1
        if r.get('team') in ('C', 'D', 'E') and r.get('country') != 'KR':
            e.append('한국 팀은 country에 KR을 적을 것')
        if '못 찾음' in r.get('chosen', ''):
            e.append('선택받은 근거가 없으면 들이지 않는다')
        if not str(r.get('proof', '')).startswith('http'):
            e.append('선택받은 근거 주소(proof) 없음')
        if not str(r.get('url', '')).startswith('http'):
            e.append('원본 주소 없음')
        e += [f'주소가 안 열림(브라우저로 열어 보고 opened를 적을 것): {r[k]}' for k in ('url', 'proof') if ok.get(r.get(k)) is False]
        if not 3 <= len(r.get('parts', [])) <= 5:
            e.append('요소(parts)는 셋에서 다섯')
        if any(not (x.get('what') and x.get('value') and x.get('read')) for x in r.get('parts', [])):
            e.append('요소마다 what, value(잰 값), read(해석)를 적을 것')
        for f in r.get('files', []):
            q = os.path.join(os.path.dirname(p), f)
            if not os.path.exists(q):
                e.append(f'그림 없음 {f}')
            elif max(Image.open(q).size) < (480 if '유튜브와 SNS/릴스와 쇼츠 첫 장면' in r.get('work', []) else 690):
                e.append(f'그림이 작음 {f} {Image.open(q).size}')
        bad += bool(e)
        if e:
            print(f"{r.get('id')}({i}째 줄): {', '.join(e)}")
    print(f'실물 {n}개, 문제 {bad}')


def public():
    keep = [k for k in NEED if k != 'files'] + ['country', 'proof', 'age', 'make', 'tags']
    out = [{k: r[k] for k in keep if k in r and not (k == 'country' and r['team'] == 'O' and r[k] != 'KR')} | {'n': len(r['files'])} for _, _, r in rows()]
    with open(os.path.join(H, 'real.jsonl'), 'w', encoding='utf-8') as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in out)
    print(f'real.jsonl {len(out)}줄')


if __name__ == '__main__':
    a = sys.argv[1:] or ['check']
    public() if a[0] == 'public' else check(a[1] if len(a) > 1 else '')
