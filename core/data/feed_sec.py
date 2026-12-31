#!/usr/bin/env python3
"""feed-sec — 미국 공시를 사건·지표 장부로 (새 판 3번, 2026-12-02).

1. 공통 종목 키에 CIK 채우기(SEC company_tickers.json, 하루 한 번)
2. 종목마다 submissions → 새 공시를 사건으로: 8-K(2.02 = 실적 8k_earnings), 10-Q·10-K, Form 4(내부자)
   known_at = SEC 접수 시각(acceptanceDateTime). 공시는 공공 자료라 private=False.
3. 새 10-Q·10-K·실적 8-K가 나온 회사(첫 실행은 전부)만 companyfacts → 분기 지표:
   capex·revenue·opcf·inventory·rpo + (12/9 FACTS_VER 3, O-hq-실적풀) eps_dil·opinc·netinc·gross·shares_dil.
   누적값(6·9·12개월)은 빼서 3개월로 만든다. known_at = 제출일(filed).
   함정 처리(12/9): 회사별 매출 개념 고정표 REV_FIX · 연간값과 4분기 합 검사(재작성 뒤 4분기 역산 — JNJ 2021Q4 꼴) ·
   EPS·주식 수는 같은 기간 가장 나중 값(주식분할 뒤 다시 낸 값)으로, known_at은 처음 알려진 날 ·
   10-Q가 늦으면 그 분기 실적 8-K(2.02) 접수일로 known_at 앞당김(EARN_FACTS만).
   실적 트래킹(earnings)은 별도 earn-pack 없이 여기 장부를 읽는다: ledger.get_series(['sec:<티커>.<지표>']).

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
import once  # noqa: E402

UA = os.environ.get('SEC_UA', '').strip()
GAP = 0.12
FACTS = {  # 지표 이름: (us-gaap 개념 후보, 기간형인가[, 단위]) — 단위 없으면 USD
    'capex': (['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets'], True),
    'revenue': (['RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'Revenues', 'SalesRevenueNet'], True),
    'opcf': (['NetCashProvidedByUsedInOperatingActivities'], True),
    'cogs': (['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'], True),
    'inventory': (['InventoryNet'], False),
    'rpo': (['RevenueRemainingPerformanceObligation'], False),
    # 12/9 O-hq-실적풀 — 실적 트래킹 earn_pipeline 개념 목록과 같은 몫(그쪽은 읽기만 참고)
    'eps_dil': (['EarningsPerShareDiluted', 'EarningsPerShareBasicAndDiluted'], True, 'USD/shares'),
    'opinc': (['OperatingIncomeLoss'], True),
    'netinc': (['NetIncomeLoss', 'ProfitLoss', 'NetIncomeLossAvailableToCommonStockholdersBasic'], True),
    'gross': (['GrossProfit'], True),
    'shares_dil': (['WeightedAverageNumberOfDilutedSharesOutstanding', 'WeightedAverageNumberOfShareOutstandingBasicAndDiluted'], True, 'shares'),
}
FACTS_VER = 3  # 지표 계산법을 바꾸면 올린다 → 다음 실행에 모든 회사 지표를 다시 받음(12/2 개념 합치기·원가 추가, 12/9 실적 지표 5개·함정 처리)
# 회사별 매출 개념 고정표 — 후보를 합치면 다른 뜻의 매출이 섞이는 회사(카드사는 'Revenues'가 리베이트 뺀 순매출)
REV_FIX = {'MA': ['Revenues'], 'V': ['Revenues']}
# 비율·평균이라 누적을 빼면 안 되는 지표(직접 3개월 값만, 4분기는 아래 규칙)
NO_SUB = {'eps_dil', 'shares_dil'}
# 실적 보도자료(8-K 2.02)에 같이 나오는 지표 — 10-Q보다 먼저 알려진 날로 known_at을 앞당김
EARN_FACTS = {'revenue', 'opinc', 'netinc', 'gross', 'eps_dil', 'cogs'}
LATEST = {'eps_dil', 'shares_dil'}  # 같은 기간이면 가장 나중 제출 값(분할 보정)
FORMS = {'8-K', '10-Q', '10-K', '4', '10-Q/A', '10-K/A'}


def sec(url, max_age=0):
    """max_age초 안에 filings-pull·earnings-collect가 받은 같은 원문이 있으면 그것을 쓴다(0이면 새로 받음)."""
    def direct():
        time.sleep(GAP)
        b = feed.get(url, headers={'User-Agent': UA, 'Accept-Encoding': 'identity'}, raw=True)
        json.loads(b)   # 깨진 응답은 함께 쓰는 자리에 두지 않는다
        return b
    return json.loads(once.fetch(url, direct, max_age) if max_age else direct())


def state_path():
    return os.path.join(ledger.root(), 'state', 'feed_sec.json')


def load_state():
    p = state_path()
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {'seen': {}, 'facts_at': {}}


def save_state(st):
    p = state_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'   # 원자 저장(12/9 두 번째 시각) — 쓰다 끊겨도 앞 상태가 남게
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f)
    os.replace(tmp, p)


def fill_cik(rows):
    tick = sec('https://www.sec.gov/files/company_tickers.json', 86400)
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
    d = sec(f'https://data.sec.gov/submissions/CIK{s["cik"]}.json', 600)
    r = d.get('filings', {}).get('recent', {})
    seen = set(st['seen'].get(s['sym'], []))
    out, refetch = [], False
    s['_earn8k'] = sorted({r['filingDate'][i] for i, f in enumerate(r.get('form', []))
                           if f == '8-K' and '2.02' in (r.get('items', [''] * (i + 1))[i] or '')})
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
        if k in ('8k_earnings', '10q', '10k') or form in ('10-Q/A', '10-K/A'):   # 수정 공시도 지표 다시 받기(12/9)
            refetch = True
    st['seen'][s['sym']] = sorted(seen)[-400:]
    return out, refetch


def _days(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def quarterly(entries, latest=False, sub=True):
    """기간형 사실(start·end·val·filed) → 3개월 값 {end: (val, filed)}. 누적 6·9·12개월은 앞 누적을 빼서.
    latest=True면 같은 기간의 가장 나중 값(주식분할 뒤 다시 낸 EPS)을 쓰고 filed는 처음 알려진 날. sub=False면 빼기 없이 직접 3개월만."""
    by, first = {}, {}
    for e in entries:
        if 'start' not in e or e.get('form', '').split('/')[0] not in ('10-Q', '10-K'):
            continue
        key = (e['start'], e['end'])
        first[key] = min(first.get(key, e['filed']), e['filed'])
        if key not in by or (e['filed'] > by[key]['filed'] if latest else e['filed'] < by[key]['filed']):
            by[key] = e   # 기본은 처음 알려진 값(나중 정정은 새 줄)
    if latest:   # 값이 처음 값과 같으면 처음 알려진 날, 다르면(분할 뒤 다시 낸 값) 그 값이 나온 날 — 미리 보기 막음(12/9 두 번째 시각)
        firstv = {}
        for e in entries:
            if 'start' in e and e.get('form', '').split('/')[0] in ('10-Q', '10-K'):
                k = (e['start'], e['end'])
                if e['filed'] == first.get(k):
                    firstv[k] = e['val']
        by = {k: (dict(e, filed=first[k]) if firstv.get(k) is not None and abs(e['val'] - firstv[k]) <= abs(firstv[k]) * 0.005 else e)
              for k, e in by.items()}
    q = {}
    starts = {}
    for (s, en), e in by.items():
        starts.setdefault(s, []).append(e)
        if 80 <= _days(s, en) <= 100:
            q[en] = (e['val'], e['filed'])
    if not sub:
        return q
    for s, lst in starts.items():                     # 같은 시작(회계연도 첫날)의 누적끼리 빼기
        lst = sorted(lst, key=lambda e: e['end'])
        for a, b in zip(lst, lst[1:]):
            if b['end'] not in q and 80 <= _days(a['end'], b['end']) <= 100:
                q[b['end']] = (b['val'] - a['val'], max(a['filed'], b['filed']))
    return q


def annual_check(units, q, latest=False):
    """연간(330~380일) 값과 그 해 4분기 합이 1% 넘게 다르면 4분기 = 연간 − 앞 3분기로 고친다(재작성 뒤 역산).
    EPS·주식 수(latest)는 빼기를 하지 않는다 — 기간마다 희석 주식 수가 달라 4분기 직접 값이 없으면 빈 칸(12/9 두 번째 시각). 고친 수를 돌려준다."""
    if latest:
        return 0
    fixed = 0
    ann = {}
    for e in units:
        if 'start' in e and e.get('form', '').split('/')[0] == '10-K' and 330 <= _days(e['start'], e['end']) <= 380:
            k = (e['start'], e['end'])
            if k not in ann or (e['filed'] > ann[k]['filed'] if latest else e['filed'] < ann[k]['filed']):
                ann[k] = e
    for (st_, en), e in ann.items():
        qs = sorted(k for k in q if st_ < k <= en)
        prev = [k for k in qs if k != en]
        if len(prev) != 3:
            continue
        p3 = sum(q[k][0] for k in prev)
        known = max([e['filed']] + [q[k][1] for k in prev])   # 넣은 값 모두가 알려진 날
        if en in q:
            tot = p3 + q[en][0]
            if e['val'] and abs(tot - e['val']) / abs(e['val']) > 0.01:
                q[en] = (e['val'] - p3, max(q[en][1], known)); fixed += 1
        else:
            q[en] = (e['val'] - p3, known); fixed += 1
    return fixed


def facts(s):
    d = sec(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{s["cik"]}.json')
    g = d.get('facts', {}).get('us-gaap', {})
    n = 0
    s['_checks'] = 0
    e8 = s.get('_earn8k') or []
    for name, spec in FACTS.items():
        concepts, duration = spec[0], spec[1]
        unit = spec[2] if len(spec) > 2 else 'USD'
        if name == 'revenue' and s['sym'] in REV_FIX:
            concepts = REV_FIX[s['sym']]
        # 회사가 쓰는 개념이 해마다 바뀐다(예: 설비투자 PPE → ProductiveAssets) — 후보를 모두 읽어
        # 최근까지 이어지는 개념이 겹치는 날짜를 덮도록 합친다(12/2 카드 초안에서 2017년에 멈춘 문제).
        per = []
        for c in concepts:
            units = g.get(c, {}).get('units', {}).get(unit)
            if not units:
                continue
            if duration:
                m = quarterly(units, latest=name in LATEST, sub=name not in NO_SUB)
                if name != 'shares_dil':
                    s['_checks'] += annual_check(units, m, latest=name in LATEST)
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
        rows = []
        for en, (v, f) in sorted(merged.items()):
            if name in EARN_FACTS and e8:   # 10-Q보다 먼저 나온 실적 8-K(분기 끝 뒤 100일 안)
                early = [d for d in e8 if en < d < f and _days(en, d) <= 75]   # 그 분기 실적 보도 창(12/9 100→75일)
                if early:
                    f = early[0]
            rows.append({'date': en, 'value': v, 'known_at': f})
        sid = f'sec:{s["sym"]}.{name}'
        n += ledger.put_series(sid, rows)
        ledger.register(sid, src='sec', unit=unit, freq='분기', axis=s.get('axis') or [], history='companyfacts 전체',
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
    ev, ser, errs, refetched, checks = 0, 0, [], 0, 0
    for s in rows:
        if not s.get('cik'):
            continue
        try:
            got, refetch = filings(s, st, since)
            ev += ledger.put_events(got)
            if refetch or allfacts or s['sym'] not in st['facts_at']:
                ser += facts(s)
                checks += s.get('_checks', 0)
                st['facts_at'][s['sym']] = feed.now().date().isoformat()
                refetched += 1
        except Exception as e:  # noqa — 한 종목 실패가 전체를 막지 않게
            errs.append(f'{s["sym"]}: {e}'[:120])
    st['facts_ver'] = FACTS_VER
    save_state(st)
    ok = len(errs) <= max(3, len(rows) // 10)
    feed.report('feed-sec', ok, cik_added=added_cik, events_added=ev, series_rows_added=ser, facts_refetched=refetched,
                errors=len(errs), error_sample=errs[:5], facts_ver=FACTS_VER, q4_fixed=checks)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
