#!/usr/bin/env python3
"""실적 당일 감시(서버 작업 earnings-watch, 토큰 0) — 주문 O-hq-실적레이더 '첫 가동 = MU FQ1-27'(2026-12-08).

2분마다 한 번 돌며(작업표 cron) 그날 나온 것만 모은다. 원문은 비공개 장부에만, 공개 저장소에는 아무것도 안 쓴다.
  ① SEC EDGAR: 그 회사 8-K(항목 2.02)가 그날 올라오면 → 첨부 EX-99.1(보도자료) 글 → 숫자 줄·가이던스 문장 뽑기(코드)
  ② 회사 IR 준비 원고(prepared remarks): IR 페이지에서 'prepared remarks' 링크가 보이면 받기(없으면 건너뜀)
  ③ 녹취록(Q&A)은 여기서 안 받는다 — 당일 06:00~09:00은 ROIC·Equibles가 계정 A 당일 작업 전용(core/ops/quota.json 잠금),
     그 뒤는 earnings-collect(09:40·17:10 — Equibles → Alpha Vantage)가 받는다. 시간외 주가는 공동 시세 풀에서 카드 작업이 읽는다.
결과(비공개 seoks-ledger): digest/calls/live/<날짜>-<티커>/status.json · press.json(보도자료 글·뽑은 줄) · prepared.(pdf|html)·prepared.txt
  status.json의 stage: waiting → press(보도자료 있음) → prepared(준비 원고도 있음). 카드 작성 예약(계정 A)이 이 파일을 읽고 시작한다.
바뀐 것이 없으면 아무 파일도 고치지 않는다(실행기가 커밋하지 않게).

  watch.py --ledger <seoks-ledger> --sym MU [--date 2026-12-17(미 동부 발표일, 기본 오늘 미 동부)] [--ir-page URL]
  리허설: --date 2026-09-30 → 지난 분기(FQ4) 8-K를 '오늘 나온 것'처럼 다시 돌림(결과 폴더 이름에 -rehearsal)
"""
import argparse, datetime as dt, html, json, os, re, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collect as C  # noqa: E402

IR_PAGES = {'MU': 'https://investors.micron.com/quarterly-results'}
NUM_RE = re.compile(r'(revenue|net income|gross margin|operating income|diluted (?:earnings|eps)|eps|free cash flow|capital expenditures?|capex)'
                    r'[^.]{0,120}?(\$\s?[\d,.]+\s?(?:billion|million)?|[\d.]+\s?%)', re.I)
GUIDE_RE = re.compile(r'(guidance|outlook|expects?|forecast|for the (?:first|second|third|fourth) quarter of fiscal|fiscal \d{4} (?:first|second|third|fourth) quarter)', re.I)


def get(url, binary=False, accept=None):
    h = {'User-Agent': C.SEC_UA if 'sec.gov' in url else 'Mozilla/5.0 seoks-research'}
    if accept:
        h['Accept'] = accept
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30)
        b = r.read()
        return (b if binary else b.decode('utf-8', 'replace')), r.headers.get('Content-Type', '')
    except Exception:
        return None, ''


def to_text(h):
    h = re.sub(r'(?is)<(script|style).*?</\1>', ' ', h)
    h = re.sub(r'(?i)<br\s*/?>|</p>|</tr>|</div>|</h\d>', '\n', h)
    h = re.sub(r'(?i)</t[dh]>', ' | ', h)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', h))
    return '\n'.join(re.sub(r'[ \t\xa0]+', ' ', x).strip() for x in t.splitlines() if x.strip())


def find_8k(sym, day):
    cik = C.cik_of(sym)
    if not cik:
        return None, 'CIK 없음'
    d, err = C.http_json(f'https://data.sec.gov/submissions/CIK{cik}.json', {'User-Agent': C.SEC_UA})
    if not d:
        return None, f'SEC {err}'
    r = d.get('filings', {}).get('recent', {})
    for i, f in enumerate(r.get('form', [])):
        if f in ('8-K', '6-K') and r['filingDate'][i] == day and (f == '6-K' or '2.02' in (r['items'][i] or '')):
            acc = r['accessionNumber'][i]
            return {'cik': int(cik), 'acc': acc, 'form': f, 'filed': r['filingDate'][i],
                    'accepted': (r.get('acceptanceDateTime') or [''] * (i + 1))[i],
                    'dir': f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/"}, None
    return None, '아직 없음'


def press_text(f):
    idx, _ = get(f['dir'] + 'index.json', accept='application/json')
    try:
        items = json.loads(idx)['directory']['item']
    except Exception:
        return None, None
    names = [x['name'] for x in items if x['name'].lower().endswith(('.htm', '.html', '.txt'))]
    ex = [n for n in names if re.search(r'ex-?99|ex99|exhibit99|pressrelease', n.lower())] or \
         [n for n in names if not re.search(r'index|^r\d|\.xml', n.lower())]
    if not ex:
        return None, None
    h, _ = get(f['dir'] + ex[0])
    return (to_text(h) if h else None), f['dir'] + ex[0]


def extract(text):
    lines = [x for x in text.splitlines() if len(x) > 3]
    nums = []
    for x in lines:
        for m in NUM_RE.finditer(x):
            nums.append({'what': m.group(1).lower(), 'value': m.group(2).strip(), 'line': x[:240]})
    guide = [x[:400] for x in lines if GUIDE_RE.search(x) and re.search(r'\$|%|\d', x)][:30]
    tables = [x[:300] for x in lines if x.count('|') >= 3 and re.search(r'\d', x)][:120]
    return {'numbers': nums[:80], 'guidance': guide, 'table_rows': tables}


def prepared(sym, page, outdir):
    if not page:
        return None
    h, _ = get(page)
    if not h:
        return {'state': 'IR 페이지 못 읽음', 'page': page}
    links = re.findall(r'href="([^"]+)"[^>]*>([^<]{0,160})', h, re.I)
    hit = [(u, t) for u, t in links if re.search(r'prepared|remarks', u + ' ' + t, re.I)]
    if not hit:
        return {'state': '아직 없음', 'page': page}
    u = urllib.request.urljoin(page, html.unescape(hit[0][0]))
    b, ct = get(u, binary=True)
    if not b:
        return {'state': '링크는 있으나 못 받음', 'url': u}
    ext = 'pdf' if (b[:4] == b'%PDF' or 'pdf' in ct) else 'html'
    with open(os.path.join(outdir, f'prepared.{ext}'), 'wb') as fh:
        fh.write(b)
    txt = ''
    if ext == 'html':
        txt = to_text(b.decode('utf-8', 'replace'))
    else:
        try:
            import subprocess
            txt = subprocess.run(['pdftotext', '-layout', os.path.join(outdir, 'prepared.pdf'), '-'], capture_output=True, text=True, timeout=60).stdout
        except Exception:
            txt = ''
    if txt:
        open(os.path.join(outdir, 'prepared.txt'), 'w', encoding='utf-8').write(txt)
    return {'state': 'ok', 'url': u, 'title': hit[0][1].strip()[:120], 'type': ext, 'chars': len(txt)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--sym', required=True)
    ap.add_argument('--date', default='', help='미 동부 발표일(기본 오늘 미 동부)')
    ap.add_argument('--ir-page', default='')
    a = ap.parse_args()
    sym = a.sym.upper()
    et_today = (dt.datetime.now(C.UTC) - dt.timedelta(hours=5)).date().isoformat()
    day = a.date or et_today
    rehearsal = bool(a.date) and a.date < et_today
    outdir = os.path.join(a.ledger, 'digest', 'calls', 'live', f'{day}-{sym}' + ('-rehearsal' if rehearsal else ''))
    os.makedirs(outdir, exist_ok=True)
    sp = os.path.join(outdir, 'status.json')
    st = C.jload(sp, {'sym': sym, 'day_et': day, 'rehearsal': rehearsal, 'stage': 'waiting', 'checks': 0})
    before = json.dumps({k: v for k, v in st.items() if k not in ('checks', 'last_check')}, sort_keys=True, ensure_ascii=False)
    now = dt.datetime.now(C.UTC).isoformat(timespec='seconds')

    if 'press' not in st:
        f, why = find_8k(sym, day)
        if f:
            text, url = press_text(f)
            if text:
                ex = extract(text)
                C.jsave(os.path.join(outdir, 'press.json'), {'sym': sym, 'filing': f, 'url': url, 'got_at': now, 'text': text, **ex})
                st['press'] = {'got_at': now, 'url': url, 'accepted': f.get('accepted'), 'numbers': len(ex['numbers']),
                               'guidance': len(ex['guidance']), 'table_rows': len(ex['table_rows'])}
                st['stage'] = 'press'
            else:
                st['press_note'] = '8-K는 있으나 첨부 글을 못 읽음'
        else:
            st['press_note'] = why
    if 'prepared' not in st or st['prepared'].get('state') != 'ok':
        p = prepared(sym, a.ir_page or IR_PAGES.get(sym, ''), outdir)
        if p:
            if p.get('state') == 'ok':
                p['got_at'] = now
                st['stage'] = 'prepared' if 'press' in st else st['stage']
            st['prepared'] = p
    after = json.dumps({k: v for k, v in st.items() if k not in ('checks', 'last_check')}, sort_keys=True, ensure_ascii=False)
    if after != before or not os.path.exists(sp):
        st['checks'] = st.get('checks', 0) + 1
        st['last_check'] = now
        C.jsave(sp, st)
    print(json.dumps({k: st.get(k) for k in ('stage', 'press_note')} | {'prepared': (st.get('prepared') or {}).get('state')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
