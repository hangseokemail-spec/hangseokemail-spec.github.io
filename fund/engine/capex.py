#!/usr/bin/env python3
"""설비투자 칸이 빈 회사를 SEC의 다른 항목 이름으로 채운다.
  update()  서버에서 날마다. 새 분기가 나온 회사만 다시 받아 fund/extra/_capex.json에 둔다 {t: {항목: [[시작, 끝, 값, 공시일]]}}
  fill(t, R)  pool.rows가 부른다. 빈 분기에 실제 값을 넣고 capex_src를 남긴다
표(TAG)에 없는 회사는 SEC 공통 항목에 값이 없어(회사가 만든 이름으로 적음) 지금처럼 매출 비율로 어림한다."""
import datetime as dt, json, os
import collect, pool
OUT = pool.EXTRA + '/_capex.json'
OTHER, SOFT = 'PaymentsToAcquireOtherProductiveAssets', 'PaymentsToDevelopSoftware'
TAG = dict(AJG=['PaymentsForCapitalImprovements'], BAX=[OTHER], DAL=['PaymentsForFlightEquipment', OTHER], DOW=['PaymentsToAcquireMachineryAndEquipment'], ED=['PaymentsForConstructionInProcess'],
           EQIX=['PaymentsToAcquireOtherPropertyPlantAndEquipment'], FDX=['PaymentsToAcquireProductiveAssets'], HOOD=[OTHER, SOFT], INCY=[OTHER], LLY=['PaymentsToAcquireOtherPropertyPlantAndEquipment'],
           PEP=['PaymentsToAcquireProductiveAssets'], ROP=[OTHER, SOFT], TWLO=[OTHER, SOFT], VZ=[OTHER])
D = dt.date.fromisoformat
gap = lambda a, b: (D(b) - D(a)).days


def quarter(L, end):
    """그 분기 석 달치. 석 달짜리 값이 있으면 그것을, 없으면 누계에서 앞 누계를 뺀다."""
    E = [x for x in L if abs(gap(x[1], end)) <= 3]
    for s, e, v, _ in E:
        if 75 <= gap(s, e) <= 100: return v
    for s, e, v, _ in E:
        p = [x for x in L if x[0] == s and 75 <= gap(x[1], e) <= 120]
        if p: return v - max(p, key=lambda x: x[3])[2]
    return None

_C = {}
def data():
    if not _C: _C['v'] = json.load(open(OUT))['t'] if os.path.exists(OUT) else {}
    return _C['v']

def fill(t, R):
    X = data().get(t)
    if not X: return
    for r in R:
        if r['capex'] is not None: continue
        v = [quarter(X.get(k, []), r['end']) for k in TAG[t]]
        if v[0] is not None: r['capex'] = float(sum(abs(x) for x in v if x is not None)); r['capex_src'] = 'sec'

def update():
    old = data(); today = dt.date.today(); o = dict(old); M = None; err = []
    for t in TAG:
        last = max((x[1] for L in old.get(t, {}).values() for x in L), default=None); end = (pool.rows(t) or [{}])[-1].get('end')
        if last and (not end or last >= (D(end) - dt.timedelta(days=3)).isoformat()): continue
        try:
            M = M or {v['ticker'].upper().replace('.', '-'): v['cik_str'] for v in collect.get('https://www.sec.gov/files/company_tickers.json').values()}
            G = ((collect.get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{int(M[t]):010d}.json') or {}).get('facts') or {}).get('us-gaap', {}); q = {}
            for k in TAG[t]:
                z = {}
                for x in sorted((G.get(k) or {}).get('units', {}).get('USD', []), key=lambda x: x['filed']):
                    if x.get('start') and x['end'] >= '2014': z[x['start'], x['end']] = [x['start'], x['end'], x['val'], x['filed']]
                q[k] = list(z.values())
            if any(q.values()): o[t] = q
        except Exception as e: err.append(f'{t}: {e}'[:120])
    if o != old: json.dump(dict(at=today.isoformat(), t=o), open(OUT, 'w'), separators=(',', ':')); _C.clear()
    print('설비투자 실제 값', len(o), '곳, 오류', err[:5])

if __name__ == '__main__': update()
