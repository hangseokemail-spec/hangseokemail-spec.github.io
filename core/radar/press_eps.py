#!/usr/bin/env python3
"""실적 레이더 — 보도자료(8-K EX-99.1·6-K)에서 조정 EPS·GAAP EPS·콜 분기 매출 뽑기 · B 일감 20261212-1005 3번.

까닭(12/12 B 감사 뿌리 2·§1 ①): 숫자 칸 EPS가 GAAP 하나뿐이라 시장이 보는 조정 EPS·컨센서스와 맞대지 못하고(AVGO·ADI·AMAT EPS 빔),
외국 회사 14곳은 매출 칸이 'TOP100 표(최근 분기·참고)'라 콜 분기 숫자가 아니다.

한 번 돌 때(서버 radar-press, SEC_UA·API 키는 서버에만)
  1. 공개 화면 radar/index.html의 발표함 회사(어닝콜 카드) 중 core/radar/press_numbers.json에 그 분기가 없는 곳만(--max 곳까지).
  2. SEC 제출 목록에서 콜 날짜 ±4일의 8-K(Item 2.02) 또는 6-K → 보도자료 파일(EX-99.1·press·release·results 이름 먼저) 글.
  3. 코드가 숫자 줄만 추림(매출·주당순이익·조정·non-GAAP·표 줄, 12,000자 안) → Claude API(공용 통로, work 등급, report_card 칸) 한 번 →
     고정 칸 JSON. 뽑은 EPS·매출 숫자가 원문에 그대로 있는지 코드가 다시 보고, 없으면 그 칸은 버림.
  4. press_numbers.json by[티커][회계 분기] = {eps_gaap, eps_adj, adj_label, revenue_m(달러일 때만, 백만), rev_local·rev_ccy(달러 아니면),
     rev_yoy, rev_label, period_end, form, filed, url, at} — 공개 숫자만. v2_build(advanced.press_numbers)가 숫자 칸·성적표에 씀.

  python3 core/radar/press_eps.py --hub . [--max 15] [--only AVGO,ADI] [--redo] [--dry|--check]   # --dry: 할 일만 · --check: 할 일 없으면 0
  python3 core/radar/press_eps.py selftest
"""
import argparse, datetime as D, html, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
UA = os.environ.get('SEC_UA') or 'SeoksRadar research contact@example.com'
OUT = os.path.join('core', 'radar', 'press_numbers.json')
KST = D.timezone(D.timedelta(hours=9))

SYS = """너는 실적 보도자료 숫자 추출기다. 아래 보도자료 발췌만 근거로, 지정한 분기(회사가 이번에 발표한 분기 하나)의 숫자를 JSON 하나로만 답한다(설명 없이).
칸: {"period_label": 보도자료가 쓴 분기 이름(예 "fourth quarter fiscal 2026"), "period_end": "YYYY-MM-DD" 또는 null,
 "revenue": 분기 매출(표의 숫자 그대로, 단위 적용 전) 또는 null, "revenue_unit": "thousands"|"millions"|"billions",
 "revenue_ccy": "USD"|"EUR"|"JPY"|... , "revenue_label": 보도자료가 쓴 매출 이름(예 "Net revenue", "Net sales", "Total revenues"),
 "rev_yoy_pct": 전년 같은 분기 대비 %(보도자료가 쓴 값, 없으면 null),
 "eps_gaap": 희석 GAAP(IFRS) 주당순이익 또는 null, "eps_adj": 조정(non-GAAP·adjusted·core) 희석 주당순이익 또는 null,
 "adj_label": 보도자료가 쓴 조정 EPS 이름(예 "Non-GAAP diluted EPS") 또는 null, "eps_ccy": "USD"|... ,
 "eps_per": "share"|"ADS"|"ADR",
 "gross_profit": GAAP 손익계산서의 분기 매출총이익(Gross profit/margin 금액, 매출과 같은 단위) 또는 null,
 "cost_of_revenue": GAAP 손익계산서의 분기 매출원가 합계(Cost of revenue/sales, 여러 줄이면 원문의 합계 줄) 또는 null,
 "op_income": GAAP 손익계산서의 분기 영업이익(Operating income/loss, Income from operations) 또는 null}
규칙: 분기 숫자만(연간·누적·다음 분기 전망 아님). 이익 칸은 GAAP(IFRS) 표 값만 — non-GAAP·조정 표의 값은 넣지 않는다. 원문에 없는 숫자는 null — 계산하거나 추측하지 않는다. 숫자는 원문 표기 그대로(쉼표 빼고)."""


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def get(url, raw=False):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Encoding': 'identity'})
    with urllib.request.urlopen(req, timeout=60) as r:
        b = r.read()
    time.sleep(0.3)
    return b if raw else json.loads(b)


def to_text(b):
    s = b.decode('utf-8', 'ignore')
    s = re.sub(r'(?is)<(script|style).*?</\1>', ' ', s)
    s = re.sub(r'(?i)</t[dh]>', ' | ', s)
    s = re.sub(r'(?i)<br\s*/?>|</p>|</div>|</tr>', '\n', s)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    s = re.sub(r'[ \t\xa0]+', ' ', s)
    s = re.sub(r'(\|\s*){2,}', '| ', s)
    return re.sub(r'\n\s*\n+', '\n', s).strip()


KEY = re.compile(r'revenue|net sales|total sales|turnover|per share|per diluted|\bEPS\b|diluted|non-gaap|adjusted|core earnings|per ADS|per ADR|quarter', re.I)


def excerpt(text, limit=12000):
    """머리(분기 이름·요약 문단) + 숫자 키워드가 있는 줄(앞뒤 한 줄)만."""
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    keep = set(range(min(len(lines), 25)))
    for i, l in enumerate(lines):
        if KEY.search(l) and re.search(r'\d', l):
            keep.update((i - 1, i, i + 1))
    out = '\n'.join(lines[i] for i in sorted(keep) if 0 <= i < len(lines))
    return out[:limit]


def reported(hub):
    """공개 화면의 발표함 회사(어닝콜·코드 카드 모두) → [(티커, fq, 콜 날짜, 숫자 출처)]."""
    sys.path.insert(0, HERE)
    import events
    R = events.read_R(os.path.join(hub, 'radar', 'index.html')) or {}
    out = []
    for tk, c in (R.get('companies') or {}).items():
        if c.get('status') == 'reported' and c.get('fq') and c.get('call_date'):
            out.append((tk, c['fq'], c['call_date'][:10], (c.get('numbers') or {}).get('src') or '', (c.get('numbers') or {})))
    return out


def ciks(hub, cache):
    p = os.path.join(cache, 'company_tickers.json')
    d = jl(p)
    if not d or time.time() - os.path.getmtime(p) > 7 * 86400:
        d = get('https://www.sec.gov/files/company_tickers.json')
        os.makedirs(cache, exist_ok=True)
        json.dump(d, open(p, 'w'))
    return {v['ticker'].upper().replace('.', '-'): int(v['cik_str']) for v in d.values()}


def find_release(cik, call_date, days=4):
    sub = get(f'https://data.sec.gov/submissions/CIK{cik:010d}.json')['filings']['recent']
    cd = D.date.fromisoformat(call_date)
    rows = zip(sub['form'], sub['filingDate'], sub['accessionNumber'], sub.get('items', [''] * len(sub['form'])), sub['primaryDocument'])
    cands = []
    for form, fd, accn, items, prim in rows:
        gap = abs((D.date.fromisoformat(fd) - cd).days)
        if gap > days:
            continue
        if form == '8-K' and '2.02' in (items or ''):
            cands.append((0, gap, form, fd, accn, prim))
        elif form == '6-K':
            cands.append((1, gap, form, fd, accn, prim))
    for _, _, form, fd, accn, prim in sorted(cands):
        base = f'https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace("-", "")}'
        idx = get(base + '/index.json')['directory']['item']
        names = [it['name'] for it in idx if it['name'].lower().endswith(('.htm', '.html', '.txt')) and 'index' not in it['name'].lower()
                 and not it['name'].startswith(accn) and not re.match(r'R\d+\.htm', it['name'])]
        def score(nm):
            l = nm.lower()
            return (0 if re.search(r'ex-?99[._-]?0?1|ex991|press|release|earnings|results', l) else 1 if '99' in l else 2 if nm == prim else 3, nm)
        for nm in sorted(names, key=score)[:3]:
            t = to_text(get(f'{base}/{nm}', raw=True))
            if form == '6-K' and not re.search(r'revenue|net sales|turnover', t, re.I):
                continue   # 6-K는 실적이 아닌 공지가 많다
            if re.search(r'per share|EPS|per ADS', t, re.I):
                return {'form': form, 'filed': fd, 'url': f'{base}/{nm}', 'text': t}
    return None


def _num_in(text, v):
    """뽑은 숫자가 원문에 있는지(0.57 ↔ 0.57·.57, 35,442 ↔ 35442)."""
    if v is None:
        return True
    flat = text.replace(',', '')
    s = f'{v}'.rstrip('0').rstrip('.') if isinstance(v, float) else str(v)
    cands = {s, s.lstrip('0') if s.startswith('0.') else s, f'{v:.2f}' if isinstance(v, (int, float)) else s}
    return any(c and re.search(r'(?<![\d.])' + re.escape(c) + r'(?!\d)', flat) for c in cands)


def to_row(ex, rel, text):
    unit = {'thousands': 1e-3, 'millions': 1.0, 'billions': 1e3}.get((ex.get('revenue_unit') or '').lower(), None)
    rev = ex.get('revenue')
    row = {'form': rel['form'], 'filed': rel['filed'], 'url': rel['url'], 'at': D.datetime.now(KST).isoformat(timespec='minutes'),
           'period_end': ex.get('period_end'), 'rev_label': ex.get('revenue_label'), 'adj_label': ex.get('adj_label')}
    eps_ok = (ex.get('eps_ccy') or 'USD') == 'USD'
    for k in ('eps_gaap', 'eps_adj'):
        v = ex.get(k)
        if isinstance(v, (int, float)) and eps_ok and _num_in(text, v):
            row[k] = round(float(v), 4)
    if isinstance(rev, (int, float)) and unit and _num_in(text, rev):
        if (ex.get('revenue_ccy') or 'USD') == 'USD':
            row['revenue_m'] = round(rev * unit, 1)
        else:
            row['rev_local'], row['rev_ccy'] = round(rev * unit, 1), ex['revenue_ccy']
    if isinstance(ex.get('rev_yoy_pct'), (int, float)) and _num_in(text, abs(ex['rev_yoy_pct'])):
        row['rev_yoy'] = ex['rev_yoy_pct']
    # 12/12 석스님 "매출총이익률 같은 기본지표" — 10-Q 전에도 GAAP 마진(같은 표·같은 단위라 통화와 무관한 비율)
    if isinstance(rev, (int, float)) and rev and _num_in(text, rev):
        gp, cost, op = ex.get('gross_profit'), ex.get('cost_of_revenue'), ex.get('op_income')
        if isinstance(gp, (int, float)) and _num_in(text, abs(gp)):
            row['gm'] = round(100 * gp / rev, 1)
        elif isinstance(cost, (int, float)) and _num_in(text, abs(cost)):
            row['gm'] = round(100 * (rev - abs(cost)) / rev, 1)
        if isinstance(op, (int, float)) and _num_in(text, abs(op)):
            row['op_margin'] = round(100 * op / rev, 1)
        if row.get('gm') is not None and not (-50 <= row['gm'] <= 100):
            row.pop('gm')
    row['v'] = 2
    if not any(k in row for k in ('eps_gaap', 'eps_adj', 'revenue_m', 'rev_local', 'gm')):
        return None
    return row


def run(a):
    hub = os.path.abspath(a.hub)
    p = os.path.join(hub, OUT)
    book = jl(p, {}) or {}
    by = book.setdefault('by', {})
    only = set(x.strip().upper() for x in (a.only or '').split(',') if x.strip())
    todo = []
    for tk, fq, cd, src, n in reported(hub):
        if only and tk not in only:
            continue
        if not a.redo and fq in (by.get(tk) or {}) and (by[tk][fq].get('v') or 1) >= 2:   # v1(12/12 오전, 마진 칸 없음)은 한 번 더
            continue
        if (by.get(tk) or {}).get(fq + ':miss') and not a.redo:
            continue
        foreign = src.startswith('TOP100')
        todo.append((0 if foreign or n.get('eps') is None else 1, cd, tk, fq))
    todo.sort(key=lambda x: x[1], reverse=True)   # 새 콜 먼저
    todo.sort(key=lambda x: x[0])                 # 그중 외국 회사·EPS 빈 곳 먼저
    todo = todo[:a.max]
    print(f'할 일 {len(todo)}곳:', ' '.join(f'{t}:{q}' for _, _, t, q in todo))
    if a.check:
        return 1 if todo else 0   # 서버 skip_if: 0 = 할 일 없음
    if a.dry or not todo:
        return 0
    sys.path.insert(0, os.path.join(hub, 'core', 'tools'))
    import claude_api as CA
    cmap = ciks(hub, a.cache)
    done = 0
    for _, cd, tk, fq in todo:
        cik = cmap.get(tk)
        try:
            rel = find_release(cik, cd) if cik else None
        except Exception as e:  # noqa: BLE001
            print(tk, 'SEC 못 받음:', type(e).__name__, str(e)[:120])
            continue
        if not rel:
            by.setdefault(tk, {})[fq + ':miss'] = D.date.today().isoformat()
            print(tk, fq, '보도자료 못 찾음(8-K 2.02·6-K ±4일)')
            continue
        m = CA.Meter('radar', 'press-eps', target=tk)
        try:   # 12/12 12:15 '답이 끊김' 한 곳 때문에 전체가 멈추고 아무것도 안 남던 것 — 회사마다 따로 받고 따로 저장
            txt = CA.call(m, '보도자료 숫자', 'work', [SYS], [excerpt(rel['text']), f'회사 {tk} · 레이더 회계 분기 {fq} · 콜 날짜 {cd}. JSON 하나만.'],
                          max_tokens=1400, bucket='report_card')
            ex = CA.parse_json(txt) if txt else None
        except Exception as e:  # noqa: BLE001
            print(tk, fq, '추출 실패:', type(e).__name__, str(e)[:100])
            continue
        row = to_row(ex, rel, rel['text']) if isinstance(ex, dict) else None
        if not row:
            print(tk, fq, '숫자 못 뽑음(원문 대조 실패 포함)')
            by.setdefault(tk, {})[fq + ':miss'] = D.date.today().isoformat()
            continue
        by.setdefault(tk, {})[fq] = row
        by[tk].pop(fq + ':miss', None)
        done += 1
        _save(p, book)
        print(tk, fq, {k: row.get(k) for k in ('eps_gaap', 'eps_adj', 'revenue_m', 'rev_local', 'rev_ccy')})
    book.update(at=D.datetime.now(KST).isoformat(timespec='minutes'), source='SEC 8-K EX-99.1·6-K 보도자료(공개) → 숫자만 Claude API 추출·원문 대조',
                note='레이더 숫자 칸·시장 예상 대비 성적표의 조정 EPS·외국 회사 콜 분기 매출. revenue_m은 백만 달러. core/radar/press_eps.py')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(book, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)
    print(f'보도자료 숫자 {done}곳 새로')
    return 0


def _save(p, book):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(book, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def selftest():
    t = 'Fourth Quarter Fiscal 2026\nNet revenue | $35,442 | $18,015\nGAAP diluted EPS | $3.22\nNon-GAAP diluted EPS | $3.91\nrevenue grew 97% year over year'
    assert 'Non-GAAP' in excerpt(t)
    ex = {'revenue': 35442, 'revenue_unit': 'millions', 'revenue_ccy': 'USD', 'eps_gaap': 3.22, 'eps_adj': 3.91, 'adj_label': 'Non-GAAP diluted EPS', 'rev_yoy_pct': 97}
    r = to_row(ex, {'form': '8-K', 'filed': '2026-12-09', 'url': 'u'}, t)
    assert r['revenue_m'] == 35442.0 and r['eps_adj'] == 3.91 and r['eps_gaap'] == 3.22 and r['rev_yoy'] == 97, r
    r = to_row(dict(ex, eps_adj=4.05), {'form': '8-K', 'filed': '', 'url': ''}, t)   # 원문에 없는 숫자는 버림
    assert 'eps_adj' not in r
    r = to_row(dict(ex, revenue_ccy='EUR', revenue=9081, revenue_unit='millions'), {'form': '6-K', 'filed': '', 'url': ''}, t + '\nRevenue €9,081 million')
    assert r['rev_ccy'] == 'EUR' and 'revenue_m' not in r
    r = to_row(dict(ex, gross_profit=24502, op_income=21000), {'form': '8-K', 'filed': '', 'url': ''}, t + '\nGross profit 24,502\nOperating income 21,000')
    assert r['gm'] == 69.1 and r['op_margin'] == 59.3, r
    print('selftest ok')


def main():
    if sys.argv[1:2] == ['selftest']:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--max', type=int, default=15)
    ap.add_argument('--only')
    ap.add_argument('--redo', action='store_true')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--check', action='store_true', help='할 일이 없으면 0(서버 skip_if)')
    ap.add_argument('--cache', default=os.path.join(os.environ.get('RUNNER_CACHE') or '/tmp', 'radar_press'))
    return run(ap.parse_args())


if __name__ == '__main__':
    sys.exit(main() or 0)
