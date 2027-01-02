#!/usr/bin/env python3
"""옛 보고서에서 매출과 이익이 왜 달라졌는지 회사가 적은 문장을 꺼낸다(SEC 원문, 열쇠 없음).
한 번 읽은 보고서는 다시 받지 않는다: 고른 문장은 장부 future/firm/past/words/<접수번호>.json에 남는다."""
import html
import json
import os
import re
import time
import urllib.request

WHY = re.compile(r'\b(due to|driven by|primarily|attributable|resulted from|as a result of|because|reflect\w*|offset)\b', re.I)
MOVE = re.compile(r'\b(increas\w+|decreas\w+|declin\w+|grew|growth|lower|higher|weak\w*|strong\w*|reduc\w+|digest\w*|inventory)\b', re.I)
WHAT = re.compile(r'\b(net revenues?|total revenues?|revenues?|net sales|sales|product revenue|operating income|gross margin|operating profit|demand|shipments?)\b', re.I)
ONCE = re.compile(r'\b(restructuring|settlement|litigation|impairment|acquisition-related|amortization|divest\w*|acquired|acquisition of|one-time|recall|53rd|14-week|extra week)\b', re.I)
CASH = re.compile(r'(?i)net of cash|tax withholding|repurchases? |cash paid|cash payment')
SKIP = re.compile(r'\b(may|could|might|would|believe|risk|forward-looking|tax rate|fair value|currency hedg)\b', re.I)


def get(url, ua):
    for n in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': ua}), timeout=60).read()
        except OSError:
            if n == 2:
                raise
            time.sleep(3 * (n + 1))


def plain(raw):
    s = raw.decode('utf-8', 'replace')
    s = re.sub(r'(?is)<ix:header.*?</ix:header>|<script.*?</script>|<style.*?</style>', ' ', s)
    s = re.sub(r'(?i)</(p|div|tr|li|h\d)>|<br\s*/?>', '\n', s)
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s)).replace('\xa0', ' ')
    return re.sub(r'[ \t]+', ' ', s)


def main_doc(cik, accn, ua):
    """본문 파일. 목록에서 가장 큰 htm(첨부 계약서보다 본문이 크다)"""
    root = f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accn.replace("-", "")}'
    it = json.loads(get(root + '/index.json', ua))['directory']['item']
    c = [(int(x['size'] or 0), x['name']) for x in it if x['name'].lower().endswith(('.htm', '.html')) and 'index' not in x['name'] and not re.match(r'(?i)(R\d+|ex)', x['name'])]
    return f'{root}/{max(c)[1]}' if c else None


def pick(text, n=24):
    """까닭을 말하는 문장을 앞에서부터. 위험 요소와 가정은 뺀다"""
    i = [m.start() for m in re.finditer(r"(?i)management.s discussion and analysis", text)]
    t = text[i[1] if len(i) > 1 else (i[0] if i else 0):]
    out, seen = [], set()
    for line in t.split('\n'):
        for s in re.split(r'(?<=[a-z\)%])\. (?=[A-Z])', line.strip()):
            s = s.strip()
            if 60 <= len(s) <= 520 and WHY.search(s) and MOVE.search(s) and WHAT.search(s) and not SKIP.search(s) and s[:60] not in seen:
                seen.add(s[:60])
                out.append(s)
                if len(out) >= n:
                    return out
    return out


def release(cik, accn, ua):
    """실적을 알린 8-K에 붙은 발표문(99번 첨부). 발표문이 둘이면 먼저 붙은 것"""
    root = f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accn.replace("-", "")}'
    it = json.loads(get(root + '/index.json', ua))['directory']['item']
    c = [x['name'] for x in it if x['name'].lower().endswith(('.htm', '.html')) and 'index' not in x['name'] and not re.match(r'R\d+\.', x['name'])]
    e = sorted(n for n in c if re.search(r'(?i)ex[-_x]*(hibit)?[-_x]*99', n))
    return f'{root}/{e[0]}' if e else None


def once(text, n=8):
    """한 번뿐인 비용이나 이익을 적은 문장. 발표문에서만 꺼낸다"""
    out = []
    for line in text.split('\n'):
        for s in re.split(r'(?<=[a-z\)%])\. (?=[A-Z])', line.strip()):
            s = s.strip()
            if 50 <= len(s) <= 420 and ONCE.search(s) and re.search(r'\d', s) and not SKIP.search(s) and not CASH.search(s) and s not in out:
                out.append(s)
    return out[:n]


def read(cik, accn, ua, keep, rel=False):
    """→ {url, lines}. keep 폴더에 있으면 그대로. rel이면 8-K에 붙은 발표문"""
    p = os.path.join(keep, accn + '.json')
    if os.path.exists(p):
        return json.load(open(p, encoding='utf-8'))
    u = (release if rel else main_doc)(cik, accn, ua)
    if not u:
        return {'url': None, 'lines': []}
    t = plain(get(u, ua))
    d = {'url': u, 'lines': list(dict.fromkeys(pick(t, 16) + once(t))) if rel else pick(t)}
    os.makedirs(keep, exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    return d
