#!/usr/bin/env python3
"""실적 레이더 — SEC 공식 자료 받기(코드, AI 0).

회사마다 최근 실적 8-K(Item 2.02)의 보도자료(EX-99.1)와 최근 10-K·10-Q·NT 10-Q 목록을 받아
텍스트로 바꿔 둔다. 원문은 비공개 자리(작업 폴더·seoks-ledger)에만 두고 공개 허브에는 올리지 않는다.

  python3 core/radar/sec_docs.py --out <폴더> NVDA:1045810 ...
결과: <폴더>/<티커>/<접수번호>-<파일>.txt 와 <폴더>/docs.json(목록·주소·sha256)
"""
import argparse, hashlib, html, json, os, re, sys, time, urllib.request

UA = os.environ.get('SEC_UA') or 'SeoksRadarPreview research contact@example.com'


def get(url, raw=False):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        b = r.read()
    time.sleep(0.25)
    return b if raw else json.loads(b)


def to_text(b):
    s = b.decode('utf-8', 'ignore')
    s = re.sub(r'(?is)<(script|style).*?</\1>', ' ', s)
    s = re.sub(r'(?i)<br\s*/?>|</p>|</div>|</tr>', '\n', s)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    s = re.sub(r'[ \t\xa0]+', ' ', s)
    return re.sub(r'\n\s*\n+', '\n', s).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--n8k', type=int, default=2, help='실적 8-K 몇 개(최근부터)')
    ap.add_argument('pairs', nargs='+')
    a = ap.parse_args()
    listing = {}
    for p in a.pairs:
        tk, cik = p.split(':')
        cik = int(cik)
        sub = get(f'https://data.sec.gov/submissions/CIK{cik:010d}.json')['filings']['recent']
        rows = list(zip(sub['form'], sub['filingDate'], sub['accessionNumber'], sub.get('items', [''] * len(sub['form'])), sub['primaryDocument']))
        out = os.path.join(a.out, tk)
        os.makedirs(out, exist_ok=True)
        docs = []
        n8k = 0
        for form, dt, accn, items, prim in rows:
            if form == '8-K' and '2.02' in (items or '') and n8k < a.n8k:
                n8k += 1
                base = f'https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace("-", "")}'
                idx = get(base + '/index.json')['directory']['item']
                for it in idx:
                    nm = it['name']
                    if nm.lower().endswith(('.htm', '.html')) and not nm.startswith(accn) and 'index' not in nm and nm != prim and not nm.startswith('R'):
                        b = get(f'{base}/{nm}', raw=True)
                        t = to_text(b)
                        fn = f'{accn}-{nm}.txt'
                        open(os.path.join(out, fn), 'w').write(t)
                        docs.append({'form': '8-K EX', 'filed': dt, 'accn': accn, 'file': fn, 'url': f'{base}/{nm}',
                                     'sha256': hashlib.sha256(b).hexdigest(), 'chars': len(t)})
            elif form in ('10-K', '10-Q', 'NT 10-Q', 'NT 10-K', '20-F', '6-K'):
                docs.append({'form': form, 'filed': dt, 'accn': accn,
                             'url': f'https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace("-", "")}/{prim}'})
        listing[tk] = docs[:14]
        print(tk, [(d['form'], d['filed']) for d in docs[:8]])
    path = os.path.join(a.out, 'docs.json')
    old = json.load(open(path)) if os.path.exists(path) else {}
    old.update(listing)
    json.dump(old, open(path, 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
