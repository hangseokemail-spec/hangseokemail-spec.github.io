#!/usr/bin/env python3
"""회사별 '지금 분기' 단일 원천 — core/radar/period/<티커>.json (코드, AI 0).

석스님 12/10 11:30 결정 ①(core/council/2026-12-10-radar-merge/decision.md·final.md 5절):
TOP100 목록·실적 레이더가 같은 꼬리표 `2026 4Q (2026.12.9.)` + 깊이 `1차·콜·2차`를 쓴다.

규칙(final.md 5절)
  - 회계연도·분기: 그 분기 10-Q/10-K XBRL의 dei DocumentFiscalYearFocus·DocumentFiscalPeriodFocus
    (companyfacts dei 칸의 fy·fp — 접수번호로 맞춤)를 먼저 쓴다.
  - 값이 없으면(8-K만 나온 때) SEC submissions `fiscalYearEnd`와 분기 말 날짜로 계산.
    52/53주 회계로 1월 1~7일에 끝나면 앞 해로 친다.
  - 발표일: 8-K Item 2.02 접수 시각(acceptanceDateTime, 미 동부 날짜). 없으면 filingDate.
  - 깊이: 1차 = 실적 보도자료(8-K 2.02)가 나옴 · 콜 = 레이더 어닝콜 카드가 같은 분기 · 2차 = 10-Q/10-K 정독 카드(core/radar/tenq/<티커>-<분기>.card.json).

한 파일 모양
  {"t","fy","fq","label":"2026 4Q","end","end_est","announced","depth":["1차","콜"],"filed":"10-K 2026-12-18"|null,
   "fy_src":"dei|계산|레이더","ann_src":"8-K|레이더|일정","built"}
period/index.json = 모든 회사를 한 장에(TOP100 radar_link.py가 data/period.json으로 옮김).

  period.py --seed --site <top100 main>                 # 네트워크 없이 레이더 공개판·TOP100 meta·실적 일정으로 씨앗
  period.py --fetch --site <top100 main> --cache <폴더>  # 서버(SEC_UA): submissions + 새 정기보고서만 companyfacts dei
"""
import argparse, datetime as dt, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'period')
KST = dt.timezone(dt.timedelta(hours=9))
UA = {'User-Agent': (os.environ.get('SEC_UA') or '').strip() or 'Seoks personal research (seoks.app) hangseokemail-spec@users.noreply.github.com'}
PERIODIC = ('10-Q', '10-K', '10-Q/A', '10-K/A')


def D(s):
    return dt.date.fromisoformat(str(s)[:10])


def label(fy, fq):
    return f'{fy} {fq}Q' if fy and fq else ''


def norm_fq(s):
    """'FY2026Q4'·'FY26 4분기(…)'·'2026년 3분기' → (2026, 4)"""
    m = re.search(r'FY\s*(\d{2,4})\s*Q(\d)', str(s or '')) or re.search(r'(?:FY\s*)?(\d{2,4})\s*(?:년|회계연도)?\s*(\d)\s*분기', str(s or ''))
    if not m:
        return None
    y = int(m.group(1))
    return (2000 + y if y < 100 else y, int(m.group(2)))


def fiscal_from_end(end, fye):
    """분기 말 날짜 + fiscalYearEnd('MMDD') → (회계연도, 분기). 52/53주는 ±7일 너그럽게, 1월 1~7일 끝은 앞 해로."""
    e = D(end)
    if e.month == 1 and e.day <= 7:
        e = dt.date(e.year - 1, 12, 31)
    mm, dd = int(fye[:2]), int(fye[2:])
    if mm == 1 and dd <= 7:          # 회계연도 끝이 1월 초(52/53주) = 사실상 12월 말
        mm, dd = 12, 31
    def fy_end(y):
        try:
            return dt.date(y, mm, dd)
        except ValueError:
            return dt.date(y, mm, 28)
    y = e.year if (e - fy_end(e.year)).days <= 7 else e.year + 1
    gap = (fy_end(y) - e).days
    q = 4 - int(round(max(gap, 0) / 91.3))
    if q < 1:                         # 계산이 해를 넘으면 앞 해의 4분기
        y, q = y + 1, q + 4
    return y, max(1, min(4, q))


def next_end(last_end, ann):
    """마지막 정기보고서 분기 말에서 발표일 직전 분기 말을 어림(달 말이면 석 달씩, 아니면 13주씩)."""
    e = D(last_end)
    month_end = (e + dt.timedelta(days=1)).day == 1
    cur = e
    while True:
        if month_end:
            m = cur.month + 3
            y = cur.year + (m - 1) // 12
            m = (m - 1) % 12 + 1
            nx = dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)
        else:
            nx = cur + dt.timedelta(days=91)
        if nx >= D(ann):
            return cur.isoformat()
        cur = nx


def acc_et_date(acc, fd):
    """acceptanceDateTime(UTC 'Z') → 미 동부 날짜. 없으면 filingDate."""
    if not acc:
        return fd
    try:
        u = dt.datetime.fromisoformat(acc.replace('Z', '+00:00'))
        y = u.year
        # 미 동부 일광 절약(3월 둘째 일 ~ 11월 첫째 일) — 표준 라이브러리만
        def nth_sun(m, n):
            d = dt.date(y, m, 1)
            d += dt.timedelta(days=(6 - d.weekday()) % 7)
            return d + dt.timedelta(days=7 * (n - 1))
        dst = nth_sun(3, 2) <= u.date() < nth_sun(11, 1)
        return (u - dt.timedelta(hours=4 if dst else 5)).date().isoformat()
    except Exception:
        return fd


def load_radar():
    p = os.path.join(HUB, 'radar', 'index.html')
    try:
        html = open(p, encoding='utf-8').read()
        m = re.search(r'const R\s*=\s*', html)
        R, _ = json.JSONDecoder().raw_decode(html[m.end():])
        return R.get('companies') or {}
    except Exception:
        return {}


def depth_of(t, fy, fq, R):
    dep = ['1차']
    c = R.get(t) or R.get(t.replace('-', '.')) or {}
    if c.get('status') == 'reported' and c.get('card') != 'code' and norm_fq(c.get('fq')) == (fy, fq):
        dep.append('콜')
    if os.path.isfile(os.path.join(HERE, 'tenq', f'{t}-FY{fy}Q{fq}.card.json')):
        dep.append('2차')
    return dep


def write_all(recs, src):
    os.makedirs(OUT, exist_ok=True)
    changed = 0
    for t, r in sorted(recs.items()):
        p = os.path.join(OUT, f'{t}.json')
        old = None
        try:
            old = json.load(open(p, encoding='utf-8'))
        except Exception:
            pass
        if old and {k: v for k, v in old.items() if k != 'built'} == {k: v for k, v in r.items() if k != 'built'}:
            recs[t] = old
            continue
        json.dump(r, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        changed += 1
    idx = {'built': dt.datetime.now(KST).strftime('%Y-%m-%dT%H:%M+09:00'), 'src': src, 'n': len(recs),
           'about': 'core/radar/period.py — 회사별 지금 분기 단일 원천(석스님 12/10 결정 ①). 꼬리표 = label + (announced), 깊이 = depth',
           'companies': {t: {k: r.get(k) for k in ('label', 'fy', 'fq', 'end', 'announced', 'depth', 'filed', 'fy_src')} for t, r in sorted(recs.items())}}
    ip = os.path.join(OUT, 'index.json')
    try:
        old = json.load(open(ip, encoding='utf-8'))
        if old.get('companies') == idx['companies']:
            print(f'period: 바뀐 것 없음({len(recs)}곳)')
            return
    except Exception:
        pass
    json.dump(idx, open(ip, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'period: {len(recs)}곳 · 고친 파일 {changed}')


def tickers_of(site):
    tl = json.load(open(os.path.join(site, 'data', 'top100.json'), encoding='utf-8'))
    return [r['t'] for r in tl['rows']]


def top100_meta(site, t):
    try:
        return json.load(open(os.path.join(site, 'data', f'{t}.json'), encoding='utf-8')).get('meta') or {}
    except Exception:
        return {}


def seed(site):
    """네트워크 없이 — 레이더 공개판(fq·period_end·call_date·next_date) + TOP100 meta(fq·fq_end) + 실적 일정(finnhub 공동 풀)."""
    R = load_radar()
    today = dt.datetime.now(KST).date().isoformat()
    cal = {}
    try:
        E = json.load(open(os.path.join(HUB, 'core', 'data', 'earnings_cal.json'), encoding='utf-8'))
        cols = E.get('cols') or []
        for row in E.get('rows') or E.get('items') or []:
            x = dict(zip(cols, row)) if isinstance(row, list) else row
            if x.get('date') and x.get('date') <= today and (x.get('epsActual') is not None or x.get('revenueActual') is not None):
                cal[str(x.get('symbol')).upper()] = max(cal.get(str(x.get('symbol')).upper(), ''), x['date'])
    except Exception:
        pass
    recs = {}
    for t in tickers_of(site):
        c = R.get(t) or R.get(t.replace('-', '.')) or {}
        m = top100_meta(site, t)
        rfq, rend = norm_fq(c.get('fq')), c.get('period_end')
        tfq, tend = norm_fq(m.get('fq')), m.get('fq_end')
        fy = fq = end = ann = None
        fy_src = ann_src = ''
        if rfq and rend and c.get('status') == 'reported':
            (fy, fq), end, ann = rfq, rend, c.get('call_date')
            fy_src, ann_src = '레이더', '레이더'
        if tfq and tend and (not end or tend > end):
            (fy, fq), end = tfq, tend
            fy_src = 'TOP100'
            nd = c.get('next_date')
            ann = cal.get(t) or (nd if nd and nd <= today and nd > tend else None)
            ann_src = '일정' if ann else ''
        if not (fy and fq):
            continue
        recs[t] = {'t': t, 'fy': fy, 'fq': fq, 'label': label(fy, fq), 'end': end, 'end_est': False, 'announced': ann,
                   'depth': depth_of(t, fy, fq, R), 'filed': None, 'fy_src': fy_src, 'ann_src': ann_src,
                   'built': dt.datetime.now(KST).strftime('%Y-%m-%dT%H:%M+09:00'), 'seed': True}
    write_all(recs, 'seed(레이더 공개판·TOP100 meta·실적 일정) — 서버 SEC 판이 덮어씀')


def get(url):
    for i in range(3):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
            time.sleep(0.15)
            return json.loads(b)
        except Exception:
            time.sleep(2 + 3 * i)
    return None


def dei_of(cik, accn, cache):
    """정기보고서 접수번호 → (fy, fp). companyfacts dei 칸(회사당 한 번, 새 접수번호일 때만)."""
    cp = os.path.join(cache, 'dei.json')
    memo = json.load(open(cp)) if os.path.exists(cp) else {}
    if accn in memo:
        return memo[accn]
    cf = get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json')
    if not cf:
        return None
    for tax in ('dei', 'us-gaap'):
        for fact in (cf.get('facts', {}).get(tax) or {}).values():
            for unit in (fact.get('units') or {}).values():
                for x in unit:
                    if x.get('accn') and x.get('fy') and x.get('fp'):
                        memo.setdefault(x['accn'], [x['fy'], x['fp']])
        if accn in memo:
            break
    json.dump(memo, open(cp, 'w'))
    return memo.get(accn)


def fetch(site, cache):
    os.makedirs(cache, exist_ok=True)
    R = load_radar()
    cp = os.path.join(cache, 'cik.json')
    cmap = json.load(open(cp)) if os.path.exists(cp) else {}
    if not cmap:
        raw = get('https://www.sec.gov/files/company_tickers.json') or {}
        for v in raw.values():
            cmap.setdefault(v['ticker'].upper(), v['cik_str'])
        json.dump(cmap, open(cp, 'w'))
    recs, miss = {}, []
    prev = {}
    try:
        prev = json.load(open(os.path.join(OUT, 'index.json'), encoding='utf-8')).get('companies') or {}
    except Exception:
        pass
    for t in tickers_of(site):
        cik = cmap.get(t) or cmap.get(t.replace('-', '.'))
        s = get(f'https://data.sec.gov/submissions/CIK{int(cik):010d}.json') if cik else None
        if not s:
            miss.append(t)
            continue
        fye = s.get('fiscalYearEnd') or '1231'
        r = s['filings']['recent']
        n = len(r['form'])
        col = lambda k: r.get(k) or [''] * n
        per = [(col('reportDate')[i], r['form'][i], col('filingDate')[i], col('accessionNumber')[i]) for i in range(n)
               if r['form'][i] in PERIODIC and col('reportDate')[i]]
        ann8 = [(acc_et_date(col('acceptanceDateTime')[i], col('filingDate')[i]), col('reportDate')[i]) for i in range(n)
                if r['form'][i] == '8-K' and '2.02' in (col('items')[i] or '')]
        per.sort(reverse=True)
        ann8.sort(reverse=True)
        last = per[0] if per else None
        rec = None
        if ann8 and last and ann8[0][0] > last[2] and (D(ann8[0][0]) - D(last[0])).days > 45:
            # 보도자료만 나온 새 분기 — 분기 말은 어림, 회계연도·분기는 fiscalYearEnd로 계산
            end = next_end(last[0], ann8[0][0])
            fy, fq = fiscal_from_end(end, fye)
            rec = {'end': end, 'end_est': True, 'fy': fy, 'fq': fq, 'announced': ann8[0][0], 'filed': None, 'fy_src': '계산', 'ann_src': '8-K'}
        elif last:
            dv = dei_of(cik, last[3], cache)
            fy, fq = (None, None)
            if dv and re.match(r'Q[1-4]|FY', str(dv[1])):
                fy, fq = int(dv[0]), (4 if dv[1] == 'FY' else int(dv[1][1]))
                src = 'dei'
            else:
                fy, fq = fiscal_from_end(last[0], fye)
                src = '계산'
            ann = next((a for a, _ in ann8 if a > last[0] and a <= last[2]), None) or next((a for a, _ in ann8 if a > last[0]), None)
            rec = {'end': last[0], 'end_est': False, 'fy': fy, 'fq': fq, 'announced': ann or None, 'filed': f'{last[1]} {last[2]}',
                   'fy_src': src, 'ann_src': '8-K' if ann else ''}
        if not rec:
            miss.append(t)
            continue
        # 앞 판(dei)에서 같은 분기 말이면 회계연도 라벨을 이어받음(8-K만 나온 때 계산보다 회사 라벨 우선)
        pv = prev.get(t) or {}
        if rec['fy_src'] == '계산' and pv.get('fy_src') == 'dei' and pv.get('end') == rec['end']:
            rec['fy'], rec['fq'], rec['fy_src'] = pv['fy'], pv['fq'], 'dei'
        rec.update({'t': t, 'label': label(rec['fy'], rec['fq']), 'depth': depth_of(t, rec['fy'], rec['fq'], R),
                    'built': dt.datetime.now(KST).strftime('%Y-%m-%dT%H:%M+09:00')})
        recs[t] = rec
    if len(miss) > len(recs):
        raise SystemExit(f'period: SEC를 거의 못 읽음(못 읽음 {len(miss)}) — 파일 그대로')
    # 못 읽은 회사는 앞 판 그대로
    for t in miss:
        p = os.path.join(OUT, f'{t}.json')
        if os.path.isfile(p):
            recs[t] = json.load(open(p, encoding='utf-8'))
    write_all(recs, 'SEC(submissions·companyfacts dei)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', required=True, help='top100 화면 저장소(main) — data/top100.json·data/<티커>.json')
    ap.add_argument('--seed', action='store_true')
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--cache', default=os.path.expanduser('~/.cache/radar_period'))
    a = ap.parse_args()
    if a.fetch:
        fetch(a.site, a.cache)
    else:
        seed(a.site)


if __name__ == '__main__':
    main()
