#!/usr/bin/env python3
"""설비투자 칸이 빈 회사가 SEC에 어떤 항목 이름으로 적는지 찾는다. 결과 fund/extra/_capex_probe.json, 30일에 한 번.
회사마다 항목 이름이 달라 매출 비율로 어림하던 칸을 실제 값으로 바꾸기 위한 재료다."""
import datetime as dt, json, os
import collect, pool
OUT = pool.EXTRA + '/_capex_probe.json'
HAS = ('Property', 'Productive', 'Capital', 'RealEstate', 'Equipment', 'Software', 'OilAndGas', 'Construction', 'Rental', 'Mining')
CASH = ('Payment', 'Purchase', 'Expenditure', 'Addition', 'Acquisition', 'Acquire')
NOT = ('Repurchase', 'Accrued', 'Incurred', 'NotYetPaid', 'Noncash', 'Depreciation', 'Proceeds', 'StockIssued', 'ProForma', 'Tax', 'Lease', 'Percent')


def short(): return [t for t in sorted(pool.sets()['sp500']) if (pool.rows(t) or [{}])[-1].get('capex_est')]

def probe():
    if os.path.exists(OUT) and json.load(open(OUT)).get('at', '') > (dt.date.today() - dt.timedelta(days=30)).isoformat(): return
    M = {v['ticker'].upper().replace('.', '-'): v['cik_str'] for v in collect.get('https://www.sec.gov/files/company_tickers.json').values()}; o = {}; err = []
    since = (dt.date.today() - dt.timedelta(days=760)).isoformat()
    for t in short():
        try:
            F = (collect.get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{int(M[t]):010d}.json') or {}).get('facts') or {}; o[t] = {}
            for n, G in F.items():
                for k, v in G.items():
                    if k == 'NetCashProvidedByUsedInOperatingActivities' or any(w in k for w in HAS) and any(w in k for w in CASH) and not any(w in k for w in NOT):
                        r = [[x['start'], x['end'], x['val'], x['filed'], x['form']] for L in v.get('units', {}).values() for x in L if x.get('start') and x['end'] >= since]
                        if r: o[t][f'{n}:{k}'] = r
        except Exception as e: err.append(f'{t}: {e}'[:120])
    json.dump(dict(at=dt.date.today().isoformat(), t=o, err=err), open(OUT, 'w'), separators=(',', ':')); print('설비투자 항목 찾기', len(o), '곳, 오류', err[:5])

if __name__ == '__main__': probe()
