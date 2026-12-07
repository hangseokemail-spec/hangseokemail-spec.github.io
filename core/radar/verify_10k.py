#!/usr/bin/env python3
"""실적 레이더 — 선 후보의 '공시 근거'를 코드로 확인(AI 0).

Gemini 등이 뽑은 10-K 고객·공급처 후보(links)를 10-K 원문에서 이름으로 다시 찾는다.
찾으면 어느 절(Item 1·1A·7·8)에 몇 번 나오는지 적고, 못 찾으면 verified=false로 둔다.
신뢰도 점수의 공시 35점(주요 고객·공급처) / 15점(위험 요인에만)은 이 확인을 통과한 것만 준다.

  python3 core/radar/verify_10k.py --links <gemini 결과 json> --cache <원문 폴더> --out <결과 json>
"""
import argparse, html, json, os, re, time, urllib.request

UA = os.environ.get('SEC_UA') or 'SeoksRadarPreview research contact@example.com'
ALIAS = {  # 10-K에 실제로 쓰이는 이름(짧은 꼴)
    'Taiwan Semiconductor Manufacturing Company Limited': ['TSMC', 'Taiwan Semiconductor'],
    'Samsung Electronics Co., Ltd.': ['Samsung'], 'SK Hynix Inc.': ['SK Hynix', 'SK hynix'],
    'Micron Technology, Inc.': ['Micron'], 'Hon Hai Precision Industry Co., Ltd.': ['Hon Hai', 'Foxconn'],
    'Wistron Corporation': ['Wistron'], 'Fabrinet': ['Fabrinet'],
    'Amazon.com NV Investment Holdings LLC': ['Amazon'], 'NVIDIA': ['NVIDIA'], 'Cisco': ['Cisco'], 'Microsoft': ['Microsoft'],
}


def text_of(url, cache):
    fn = os.path.join(cache, re.sub(r'[^A-Za-z0-9._-]', '_', url.split('/')[-1]) + '.txt')
    if os.path.exists(fn):
        return open(fn).read()
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    b = urllib.request.urlopen(req, timeout=120).read().decode('utf-8', 'ignore')
    time.sleep(0.3)
    b = re.sub(r'(?is)<(script|style).*?</\1>', ' ', b)
    b = re.sub(r'(?is)<ix:header>.*?</ix:header>', ' ', b)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', b))
    t = re.sub(r'\s+', ' ', t)
    open(fn, 'w').write(t)
    return t


def sections(t):
    """Item 1 / 1A / 7 / 8 시작 위치(목차 뒤 본문 기준 — 마지막으로 나온 머리를 씀)."""
    marks = {}
    for item, pat in [('Item 1', r'Item\s*1\.\s*Business'), ('Item 1A', r'Item\s*1A\.\s*Risk\s*Factors'),
                      ('Item 7', r'Item\s*7\.\s*Management'), ('Item 8', r'Item\s*8\.\s*Financial\s*Statements')]:
        ms = [m.start() for m in re.finditer(pat, t, re.I)]
        if ms:
            marks[item] = ms[1] if len(ms) > 1 else ms[0]
    return sorted(marks.items(), key=lambda x: x[1])


def where(pos, secs):
    cur = '앞부분'
    for name, p in secs:
        if pos >= p:
            cur = name
    return cur


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--links', required=True)
    ap.add_argument('--cache', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)
    src = json.load(open(a.links))
    src = src.get('result', src)
    urls = {f['ticker']: f['url'] for f in src['filings']}
    texts = {tk: text_of(u, a.cache) for tk, u in urls.items()}
    out = []
    for l in src['links']:
        t = texts.get(l['ticker'])
        names = ALIAS.get(l['counterparty'], [l['counterparty']])
        hit = {}
        if t and not l['counterparty'].startswith(('익명', 'U.S.')):
            secs = sections(t)
            for nm in names:
                for m in re.finditer(re.escape(nm), t):
                    w = where(m.start(), secs)
                    hit[w] = hit.get(w, 0) + 1
        anon = l['counterparty'].startswith('익명')
        r = dict(l)
        r['verified'] = bool(hit) or anon
        r['found_in'] = hit
        r['filing_url'] = urls.get(l['ticker'])
        # 공시 점수: 주요 고객·공급처 절(Item 1·7·8)에 있으면 35, 위험 요인에만 있으면 15
        if hit:
            r['disclosure_pts'] = 35 if any(k in hit for k in ('Item 1', 'Item 7', 'Item 8')) else 15
        else:
            r['disclosure_pts'] = 35 if (anon and l.get('share_pct')) else 0
        out.append(r)
        print(l['ticker'], '→', l['counterparty'], r['verified'], hit, r['disclosure_pts'])
    json.dump({'source': a.links, 'links': out}, open(a.out, 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
