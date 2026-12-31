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
    return {'numbers': nums[:80], 'guidance': guide, 'table_rows': tables, 'key': key_numbers(text)}


def _cells(line):
    return [c.strip() for c in line.split('|') if c.strip() and c.strip() not in ('$', '%')]


def _num(s):
    try:
        return float(str(s).replace(',', '').replace('$', '').strip())
    except Exception:
        return None


def key_numbers(text):
    """카드 숫자 칸을 보도자료 표에서 바로 뽑는다(코드, 12/15 리허설에서 더함 — 예전엔 줄만 모아 가이던스 표 값이 빠졌음).
    값은 보도자료 글자 그대로(value)와 계산(pct)만 — 추정 없음. 못 찾은 칸은 넣지 않는다."""
    L = text.splitlines()
    k = {}
    m = re.search(r'Revenue of \$([\d.,]+) (billion|million) versus \$([\d.,]+) (?:billion|million) for the prior quarter '
                  r'and \$([\d.,]+) (?:billion|million) for the same period last year', text)
    if m:
        cur, pq, py = (_num(m.group(i)) for i in (1, 3, 4))
        k['revenue'] = f'${m.group(1)} {m.group(2)}'
        k['revenue_prev_q'] = f'${m.group(3)} {m.group(2)}'
        k['revenue_prev_y'] = f'${m.group(4)} {m.group(2)}'
        if cur and py:
            k['revenue_yoy_pct'] = round((cur / py - 1) * 100, 1)
        if cur and pq:
            k['revenue_qoq_pct'] = round((cur / pq - 1) * 100, 1)
    for i, x in enumerate(L):
        c = _cells(x)
        # 본표: 'Gross margin | 47,047 | …' 다음 줄 'Percent of revenue | 86.8 | % | …' — 1칸 GAAP, 4칸 Non-GAAP(이번·앞 분기·전년 순서 두 묶음)
        if x.startswith('Percent of revenue') and i and len(c) >= 7:
            prev = L[i - 1].lower()
            name = 'gross_margin_pct' if prev.startswith('gross margin') else 'op_margin_pct' if prev.startswith('operating income') else None
            if name and name not in k:
                k[name] = {'gaap': _num(c[1]), 'non_gaap': _num(c[4])}
        if x.startswith('Diluted earnings per share') and len(c) >= 5 and 'eps' not in k and _num(c[1]) is not None:
            k['eps'] = {'gaap': _num(c[1]), 'non_gaap': _num(c[4])}
    # 가이던스 표(Business Outlook ~ Further information): 이름 줄 다음 값 줄 'GAAP | | Non-GAAP'
    a = next((i for i, x in enumerate(L) if x.strip() == 'Business Outlook' or x.startswith('Business Outlook')), None)
    if a is not None:
        out = {}
        for i in range(a, min(a + 30, len(L) - 1)):
            if L[i].startswith('Further information'):
                break
            nm = L[i].strip().rstrip('|').strip()
            c = _cells(L[i + 1])
            if nm in ('Revenue', 'Gross margin', 'Operating expenses', 'Diluted earnings per share') and len(c) >= 2:
                out[nm] = {'gaap': c[0], 'non_gaap': c[-1]}
        if out:
            k['outlook'] = out
            r = out.get('Revenue', {}).get('non_gaap', '')
            mm = re.match(r'\$([\d.]+) (billion|million)\s*±\s*\$([\d.]+)', r)
            if mm:
                k['guide_revenue_mid'] = f'${mm.group(1)} {mm.group(2)}'
                k['guide_revenue_range'] = f'±${mm.group(3)} {mm.group(2)}'
    # 사업부 표: 사업부 이름 줄 뒤 Revenue·Gross margin·Operating margin(첫 칸 = 이번 분기)
    units, cur = {}, None
    for i, x in enumerate(L):
        if re.search(r'Business Unit', x) and 'Financial Results' not in x:
            cur = _cells(x)[0] if _cells(x) else None
            units[cur] = {}
        elif cur and x.strip() in ('Revenue', 'Gross margin', 'Operating margin') and i + 1 < len(L):
            c = _cells(L[i + 1])
            if c:
                units[cur][x.strip()] = _num(c[0])
        elif x.startswith('Business Outlook'):
            break
    units = {u: v for u, v in units.items() if u and v}
    if units:
        k['units'] = units
    for x in L:
        mm = re.search(r'capital expenditures, net(?: \(\d\))? were \$([\d.]+) (billion|million) for the (?:first|second|third|fourth) quarter', x)
        if mm:
            k['capex'] = f'${mm.group(1)} {mm.group(2)}'
            break
    return k


def _fq(sym, day):
    """보고일 → (회계연도, 분기). 지금은 MU만(8월 말 결산 — 9월 보고 = 그해 4분기, 12월 = 다음 해 1분기)."""
    y, mth = int(day[:4]), int(day[5:7])
    if sym == 'MU':
        return {12: (y + 1, 1), 1: (y, 1), 3: (y, 2), 4: (y, 2), 6: (y, 3), 7: (y, 3), 9: (y, 4), 10: (y, 4)}.get(mth, (None, None))
    return None, None


# IR 페이지가 자바스크립트로 그려져(Q4 플랫폼) 링크 긁기가 '아직 없음'만 내는 회사 — 문서 저장소(CDN) 주소를 차례로 직접 물어본다.
# 12/15 리허설: FQ4-26 준비 원고가 있었는데 IR 페이지 긁기는 못 찾음 → 이 길을 더함(주소 틀은 FQ4-26 실제 문서 이름 기준, 이름이 바뀌면 다음 후보로).
# 12/18 MU FQ1-27 실전: 실제 이름이 Q1FY27-Prepared-Remarks.pdf(하이픈 없음 — GPT 대조 결과 출처 주소)라 세 틀 모두 빗나가 09:00까지 못 받음 → 하이픈 없는 틀을 맨 앞에.
PREPARED_CDN = {'MU': ['https://s25.q4cdn.com/621799436/files/doc_financials/{fy}/q{q}/Q{q}FY{yy}-Prepared-Remarks.pdf',
                       'https://s25.q4cdn.com/621799436/files/doc_financials/{fy}/q{q}/Q{q}-FY{yy}-Prepared-Remarks.pdf',
                       'https://s25.q4cdn.com/621799436/files/doc_financials/{fy}/q{q}/Q{q}-{yy}-Prepared-Remarks.pdf',
                       'https://s25.q4cdn.com/621799436/files/doc_financials/{fy}/q{q}/FQ{q}-{yy}-Prepared-Remarks.pdf']}


def prepared(sym, page, outdir, day=''):
    if not page:
        return None
    h, _ = get(page)
    links = re.findall(r'href="([^"]+)"[^>]*>([^<]{0,160})', h or '', re.I)
    hit = [(u, t) for u, t in links if re.search(r'prepared|remarks', u + ' ' + t, re.I)]
    b = ct = None
    if hit:
        u = urllib.request.urljoin(page, html.unescape(hit[0][0]))
        b, ct = get(u, binary=True)
    else:
        fy, q = _fq(sym, day) if day else (None, None)
        tried = []
        for pat in (PREPARED_CDN.get(sym) or []) if fy else []:
            u = pat.format(fy=fy, q=q, yy=str(fy)[2:])
            tried.append(u)
            b, ct = get(u, binary=True)
            if b and (b[:4] == b'%PDF' or 'pdf' in (ct or '')):
                hit = [(u, 'Prepared Remarks (CDN 직접)')]
                break
            b = None
        if not hit:
            return {'state': '아직 없음' if h else 'IR 페이지 못 읽음', 'page': page, 'cdn_tried': len(tried)}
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
    ap.add_argument('--latest', action='store_true', help='녹취가 안 나온 지난 발표: 가장 최근 8-K 2.02의 보도자료를 받는다')
    a = ap.parse_args()
    sym = a.sym.upper()
    et_today = (dt.datetime.now(C.UTC) - dt.timedelta(hours=5)).date().isoformat()
    fq = None
    if a.latest:
        cs, why = C.sec_calls(sym, 0, '')
        if not cs or cs[0]['date_src'] != 'SEC 8-K 2.02':
            print(sym, '보도자료 날짜 못 찾음', why or '')
            return
        a.date, fq = cs[0]['call_date'], cs[0]['fiscal_q']
    day = a.date or et_today
    rehearsal = bool(a.date) and a.date < et_today and not a.latest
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
                C.jsave(os.path.join(outdir, 'press.json'), {'sym': sym, 'filing': f, 'url': url, 'got_at': now, 'text': text, **({'fiscal_q': fq} if fq else {}), **ex})
                st['press'] = {'got_at': now, 'url': url, 'accepted': f.get('accepted'), 'numbers': len(ex['numbers']),
                               'guidance': len(ex['guidance']), 'table_rows': len(ex['table_rows']),
                               'key': sorted(ex['key'])}
                st['stage'] = 'press'
            else:
                st['press_note'] = '8-K는 있으나 첨부 글을 못 읽음'
        else:
            st['press_note'] = why
    if 'prepared' not in st or st['prepared'].get('state') != 'ok':
        p = prepared(sym, a.ir_page or IR_PAGES.get(sym, ''), outdir, day)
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
