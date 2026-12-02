#!/usr/bin/env python3
"""feed-sec — 미국 공시를 사건·지표 장부로 (새 판 3번, 2026-12-02).

1. 공통 종목 키에 CIK 채우기(SEC company_tickers.json, 하루 한 번)
2. 종목마다 submissions → 새 공시를 사건으로: 8-K(2.02 = 실적 8k_earnings), 10-Q·10-K, Form 4(내부자)
   known_at = SEC 접수 시각(acceptanceDateTime). 공시는 공공 자료라 private=False.
3. 새 10-Q·10-K·실적 8-K가 나온 회사(첫 실행은 전부)만 companyfacts → 분기 지표:
   capex·revenue·opcf·inventory·rpo. 누적값(6·9·12개월)은 빼서 3개월로 만든다. known_at = 제출일(filed).

환경: SEC_UA("이름 메일" — 없으면 멈춤). 초당 10회 안(0.12초 간격).
    python3 core/data/feed_sec.py            # 매일
    python3 core/data/feed_sec.py --facts-all # 지표 처음부터
"""
import datetime as dt
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feed  # noqa: E402
import ledger  # noqa: E402

UA = os.environ.get('SEC_UA', '').strip()
GAP = 0.12
FACTS = {  # 지표 이름: (us-gaap 개념 후보, 기간형인가)
    'capex': (['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets'], True),
    'revenue': (['RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'Revenues', 'SalesRevenueNet'], True),
    'opcf': (['NetCashProvidedByUsedInOperatingActivities'], True),
    'cogs': (['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'], True),
    'inventory': (['InventoryNet'], False),
    'rpo': (['RevenueRemainingPerformanceObligation'], False),
}
FACTS_VER = 2  # 지표 계산법을 바꾸면 올린다 → 다음 실행에 모든 회사 지표를 다시 받음(12/2 개념 합치기·원가 추가)
FORMS = {'8-K', '10-Q', '10-K', '4', '10-Q/A', '10-K/A'}


def sec(url):
    time.sleep(GAP)
    return feed.get(url, headers={'User-Agent': UA, 'Accept-Encoding': 'identity'})


def state_path():
    return os.path.join(ledger.root(), 'state', 'feed_sec.json')


def load_state():
    p = state_path()
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {'seen': {}, 'facts_at': {}}


def save_state(st):
    p = state_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(st, open(p, 'w', encoding='utf-8'))


def fill_cik(rows):
    tick = sec('https://www.sec.gov/files/company_tickers.json')
    m = {v['ticker'].upper().replace('-', '.'): str(v['cik_str']).zfill(10) for v in tick.values()}
    n = 0
    for s in rows:
        if s.get('type') == 'stock' and not s.get('cik'):
            c = m.get(s['sym'].upper().replace('-', '.'))
            if c:
                s['cik'] = c
                n += 1
    return n


def kind_of(form, items):
    if form.startswith('8-K'):
        return '8k_earnings' if '2.02' in (items or '') else '8k'
    if form == '4':
        return 'form4'
    return form.lower().replace('-', '').replace('/a', '_a')


def acc_iso(s):
    # '2026-11-19T16:05:12.000Z' 꼴
    return s.replace('.000Z', 'Z') if s else None


def filings(s, st, since):
    """새 공시 사건 목록과 지표를 다시 받을지."""
    d = sec(f'https://data.sec.gov/submissions/CIK{s["cik"]}.json')
    r = d.get('filings', {}).get('recent', {})
    seen = set(st['seen'].get(s['sym'], []))
    out, refetch = [], False
    for i, acc in enumerate(r.get('accessionNumber', [])):
        form = r['form'][i]
        if form not in FORMS or r['filingDate'][i] < since or acc in seen:
            continue
        k = kind_of(form, r.get('items', [''] * (i + 1))[i])
        cik = int(s['cik'])
        url = f'https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace("-", "")}/{r["primaryDocument"][i]}'
        out.append({'id': f'sec:{acc}', 'src': 'sec', 'kind': k, 'date': r['reportDate'][i] or r['filingDate'][i],
                    'known_at': acc_iso(r['acceptanceDateTime'][i]) or r['filingDate'][i], 'syms': [s['sym']],
                    'axis': s.get('axis') or [], 'title': f'{s["sym"]} {form}' + (' 실적' if k == '8k_earnings' else ''),
                    'url': url, 'grade': None, 'private': False, 'metrics': {'items': r.get('items', [''] * (i + 1))[i]}})
        seen.add(acc)
        if k in ('8k_earnings', '10q', '10k'):
            refetch = True
    st['seen'][s['sym']] = sorted(seen)[-400:]
    return out, refetch


def _days(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def quarterly(entries):
    """기간형 사실(start·end·val·filed) → 3개월 값 {end: (val, filed)}. 누적 6·9·12개월은 앞 누적을 빼서."""
    by = {}
    for e in entries:
        if 'start' not in e or e.get('form', '').split('/')[0] not in ('10-Q', '10-K'):
            continue
        key = (e['start'], e['end'])
        if key not in by or e['filed'] < by[key]['filed']:   # 처음 알려진 값(나중 정정은 아래에서 새 줄)
            by[key] = e
    q = {}
    starts = {}
    for (s, en), e in by.items():
        starts.setdefault(s, []).append(e)
        if 80 <= _days(s, en) <= 100:
            q[en] = (e['val'], e['filed'])
    for s, lst in starts.items():                     # 같은 시작(회계연도 첫날)의 누적끼리 빼기
        lst = sorted(lst, key=lambda e: e['end'])
        for a, b in zip(lst, lst[1:]):
            if b['end'] not in q and 80 <= _days(a['end'], b['end']) <= 100:
                q[b['end']] = (b['val'] - a['val'], max(a['filed'], b['filed']))
    return q


def facts(s):
    d = sec(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{s["cik"]}.json')
    g = d.get('facts', {}).get('us-gaap', {})
    n = 0
    for name, (concepts, duration) in FACTS.items():
        # 회사가 쓰는 개념이 해마다 바뀐다(예: 설비투자 PPE → ProductiveAssets) — 후보를 모두 읽어
        # 최근까지 이어지는 개념이 겹치는 날짜를 덮도록 합친다(12/2 카드 초안에서 2017년에 멈춘 문제).
        per = []
        for c in concepts:
            units = g.get(c, {}).get('units', {}).get('USD')
            if not units:
                continue
            if duration:
                m = {en: (v, f) for en, (v, f) in quarterly(units).items()}
            else:
                first = {}
                for e in units:
                    if e.get('form', '').split('/')[0] in ('10-Q', '10-K') and (e['end'] not in first or e['filed'] < first[e['end']]['filed']):
                        first[e['end']] = e
                m = {en: (e['val'], e['filed']) for en, e in first.items()}
            if m:
                per.append((max(m), m))
        if not per:
            continue
        merged = {}
        for _, m in sorted(per, key=lambda x: x[0]):
            merged.update(m)
        rows = [{'date': en, 'value': v, 'known_at': f} for en, (v, f) in sorted(merged.items())]
        sid = f'sec:{s["sym"]}.{name}'
        n += ledger.put_series(sid, rows)
        ledger.register(sid, src='sec', unit='USD', freq='분기', axis=s.get('axis') or [], history='companyfacts 전체',
                        note=f'{name} — 3개월 값(누적은 빼서)' if duration else f'{name} — 분기 말 잔액')
    return n


def main():
    if not UA or '@' not in UA:
        feed.report('feed-sec', False, error='SEC_UA 없음(sudo seoks-secret SEC_UA — "이름 메일")')
        return 1
    st = load_state()
    rows = feed.symbols()
    added_cik = fill_cik(rows)
    if added_cik:
        feed.save_symbols(rows)
    since = (feed.now().date() - dt.timedelta(days=120)).isoformat()   # 첫 실행은 넉 달치
    allfacts = '--facts-all' in sys.argv or st.get('facts_ver') != FACTS_VER
    ev, ser, errs, refetched = 0, 0, [], 0
    for s in rows:
        if not s.get('cik'):
            continue
        try:
            got, refetch = filings(s, st, since)
            ev += ledger.put_events(got)
            if refetch or allfacts or s['sym'] not in st['facts_at']:
                ser += facts(s)
                st['facts_at'][s['sym']] = feed.now().date().isoformat()
                refetched += 1
        except Exception as e:  # noqa — 한 종목 실패가 전체를 막지 않게
            errs.append(f'{s["sym"]}: {e}'[:120])
    st['facts_ver'] = FACTS_VER
    save_state(st)
    ok = len(errs) <= max(3, len(rows) // 10)
    feed.report('feed-sec', ok, cik_added=added_cik, events_added=ev, series_rows_added=ser, facts_refetched=refetched,
                errors=len(errs), error_sample=errs[:5])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
