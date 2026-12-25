#!/usr/bin/env python3
"""SEC 묶음 자료에 빠진 보고서를 원본에서 메우는 길. 네트워크를 쓰지 않는다: python3 fund/tests/test_collect.py
되살린 고장(2026-12-25): 모회사와 자회사가 함께 낸 분기 보고서를 SEC가 자회사 번호에만 붙여, 모회사 번호로 받으면 그 분기가 통째로 없다.
AEP 등 14곳이 2026-03-31에 멈췄고, DOW·ED·EIX·URI는 가운데 2분기만 비었다."""
import datetime as dt, json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine'))
import capex, collect, cover, extra, pool, sec
sys.path.append(pool.HUB + '/stock/tools'); import fetch_fund as ff
CIK, SUB_CIK, NOW = 4904, 81027, dt.date(2026, 12, 25)
Q = [('2024-07-01', '2024-09-30', '2024-10-29'), ('2024-10-01', '2024-12-31', '2025-02-13'), ('2025-01-01', '2025-03-31', '2025-05-06'), ('2025-04-01', '2025-06-30', '2025-07-30'),
     ('2025-07-01', '2025-09-30', '2025-10-29'), ('2025-10-01', '2025-12-31', '2026-02-12'), ('2026-01-01', '2026-03-31', '2026-05-05'), ('2026-04-01', '2026-06-30', '2026-07-30'), ('2026-07-01', '2026-09-30', '2026-10-28')]
REV = {e: 5000 + 100 * i for i, (_, e, _) in enumerate(Q)}
accn = lambda e: f'0000004904-{e[2:4]}-0000{e[5:7]}'
SUB = {'sic': '4911', 'filings': {'recent': {'form': ['10-Q'] * len(Q) + ['8-K', '10-K/A'], 'reportDate': [q[1] for q in Q] + ['2026-10-28', '2025-12-31'], 'filingDate': [q[2] for q in Q] + ['2026-10-28', '2026-04-20'],
       'accessionNumber': [accn(q[1]) for q in Q] + ['x-8k', 'x-10ka'], 'primaryDocument': [f'aep-{q[1].replace("-", "")}.htm' for q in Q] + ['a.htm', 'old.txt'], 'isInlineXBRL': [1] * len(Q) + [1, 0]}}}


def bulk(skip=()):
    """companyfacts 모양. skip에 든 분기 끝날의 보고서는 통째로 없다(SEC가 다른 번호에 붙인 것)."""
    G = {}
    def put(ns, t, u, s, e, v, f): G.setdefault(ns, {}).setdefault(t, {'units': {}})['units'].setdefault(u, []).append({**({'start': s} if s else {}), 'end': e, 'val': v, 'accn': accn(e), 'form': '10-Q', 'filed': f})
    for s, e, f in Q:
        if e in skip: continue
        put('us-gaap', 'Revenues', 'USD', s, e, REV[e], f); put('us-gaap', 'NetIncomeLoss', 'USD', s, e, 900, f); put('us-gaap', 'Assets', 'USD', None, e, 117000, f)
        put('us-gaap', 'WeightedAverageNumberOfDilutedSharesOutstanding', 'shares', s, e, 540, f); put('us-gaap', 'EarningsPerShareDiluted', 'USD/shares', s, e, 1.67, f); put('dei', 'EntityCommonStockSharesOutstanding', 'shares', None, e, 541, f)
    return {'entityName': 'AEP', 'facts': G}


def report(s, e):
    """그 분기 보고서의 원본. 본사 값 곁에 자회사 값과 반올림한 본문 값이 함께 있다."""
    C = lambda i, a, b, seg='', who=CIK: f'<context id="{i}"><entity><identifier scheme="x">{who:010d}</identifier>{seg}</entity><period>' + (f'<startDate>{a}</startDate><endDate>{b}</endDate>' if a else f'<instant>{b}</instant>') + '</period></context>'
    seg = '<segment><xbrldi:explicitMember dimension="dei:LegalEntityAxis">aep:AEPTexas</xbrldi:explicitMember></segment>'
    F = lambda t, c, v, u='u', d='-6', ns='us-gaap': f'<{ns}:{t} contextRef="{c}" unitRef="{u}" decimals="{d}">{v}</{ns}:{t}>'
    return ('<?xml version="1.0"?><xbrl xmlns="http://www.xbrl.org/2003/instance" xmlns:dei="http://xbrl.sec.gov/dei/2026" xmlns:us-gaap="http://fasb.org/us-gaap/2026" xmlns:iso="http://i" xmlns:xbrldi="http://xbrl.org/2006/xbrldi">'
            + C('q', s, e) + C('i', None, e) + C('sub', s, e, seg) + C('other', s, e, who=SUB_CIK)
            + '<unit id="u"><measure>iso:USD</measure></unit><unit id="s"><measure>shares</measure></unit><unit id="e"><divide><unitNumerator><measure>iso:USD</measure></unitNumerator><unitDenominator><measure>shares</measure></unitDenominator></divide></unit>'
            + F('Revenues', 'q', REV[e]) + F('Revenues', 'sub', 9999) + F('Revenues', 'other', 8888) + F('NetIncomeLoss', 'q', 900) + F('NetIncomeLoss', 'sub', 77)
            + F('Assets', 'i', 121900, d='-8') + F('Assets', 'i', 121891) + F('Assets', 'i', 121900, d='-8')
            + F('WeightedAverageNumberOfDilutedSharesOutstanding', 'q', 540, 's', 'INF') + F('EarningsPerShareDiluted', 'q', '1.67', 'e', '2') + F('EntityCommonStockSharesOutstanding', 'i', 541, 's', 'INF', 'dei') + '</xbrl>').encode()


def main():
    n = 0
    def ok(c, m):
        nonlocal n
        assert c, m
        n += 1
    urls = []
    def fetch(u): urls.append(u); d = u.split('aep-')[1][:8]; e = f'{d[:4]}-{d[4:6]}-{d[6:]}'; return report(*next(q[:2] for q in Q if q[1] == e))
    # 1. 마지막 두 분기가 통째로 없는 회사(AEP)
    j = bulk(('2026-06-30', '2026-09-30')); log = []
    ok([x['end'] for x in collect.absent(j, SUB, NOW)] == ['2026-06-30', '2026-09-30'], '묶음 자료에 없는 보고서를 접수번호로 찾는다')
    ok(collect.fill(j, CIK, SUB, log, NOW, fetch) == ['2026-06-30', '2026-09-30'] and not log, '두 분기를 채운다')
    ok(urls[0] == 'https://www.sec.gov/Archives/edgar/data/4904/000000490426000006/aep-20260630_htm.xml', urls)
    g = j['facts']['us-gaap']; last = lambda t, u: [x['val'] for x in g[t]['units'][u] if x['end'] == '2026-09-30']
    ok(last('Revenues', 'USD') == [REV['2026-09-30']], '자회사 값과 다른 회사 값은 버린다')
    ok(last('Assets', 'USD') == [121891], '같은 칸이 두 번 적혔으면 더 정밀한 값')
    ok(last('WeightedAverageNumberOfDilutedSharesOutstanding', 'shares') == [540] and last('EarningsPerShareDiluted', 'USD/shares') == [1.67], '주식 수와 주당 값도 읽는다')
    ok(j['facts']['dei']['EntityCommonStockSharesOutstanding']['units']['shares'][-1]['val'] == 541, '표지 주식 수')
    ok(collect.fill(j, CIK, SUB, [], NOW, lambda u: 1 / 0) == [], '다 있으면 원본을 묻지 않는다')
    # 2. 가운데 분기만 없는 회사(DOW). 마지막 분기 날짜만 보면 놓친다
    j = bulk(('2026-06-30',)); ok(collect.fill(j, CIK, SUB, [], NOW, fetch) == ['2026-06-30'], '가운데 빈 분기도 채운다')
    # 3. 원본을 못 받으면 값은 그대로, 기록에 남는다
    j = bulk(('2026-09-30',)); b = json.dumps(j); log = []
    ok(collect.fill(j, CIK, SUB, log, NOW, lambda u: None) == [] and json.dumps(j) == b and len(log) == 1, '못 받으면 짐작해 채우지 않는다')
    j = bulk(('2026-09-30',)); ok(collect.fill(j, CIK, SUB, [], NOW, lambda u: b'<html') == [], '깨진 원본')
    # 4. 날마다 도는 extra.update를 처음부터 끝까지. 옛 코드는 여기서 2026-03-31에 멈춘다
    box = dict(skip=('2026-06-30', '2026-09-30'), fetch=fetch)
    get = lambda u, **k: bulk(box['skip']) if 'companyfacts' in u else SUB if 'submissions' in u else {'0': dict(ticker='AEP', cik_str=CIK)}
    w = [[(dt.date(2024, 1, 1) + dt.timedelta(days=7 * i)).isoformat(), 100, 100] for i in range(155)]
    class Day(dt.date):
        @classmethod
        def today(cls): return cls(2026, 12, 25)
    class Mod: date, datetime, timedelta, timezone = Day, dt.datetime, dt.timedelta, dt.timezone
    with tempfile.TemporaryDirectory() as d:
        old = (collect.get, collect.yahoo, ff.get_archive, extra.want, extra.prices, capex.update, cover.update, pool.EXTRA, collect.dt, extra.dt, sec.raw)
        try:
            collect.get, collect.yahoo, ff.get_archive, extra.want, extra.prices, capex.update, cover.update, pool.EXTRA = get, lambda t: dict(w=w, splits=[]), lambda u: box['fetch'](u), lambda: ['AEP'], lambda T: {}, lambda: None, lambda: None, d
            collect.dt = extra.dt = Mod
            read = lambda: json.load(open(d + '/AEP.json')); I = extra.COLS.index
            def again():   # 사흘이 지난 것으로 해 두고 다시 돌린다
                x = read(); x['at'] = '2026-12-20'; x.pop('tried', None); json.dump(x, open(d + '/AEP.json', 'w')); extra.update(80); return read()
            extra.update(80); x = read()
            ok(x['rows'][-1][:2] == ['2026-09-30', '2026-10-28'] and x['rows'][-1][I('rev')] == REV['2026-09-30'], f"마지막 분기 {x['rows'][-1][:2]}")
            ok(max(x['b']['q']) == '2026-09-30', '같은 기준 매출 표도 새 분기까지')
            box['fetch'] = lambda u: None; ok(again()['rows'] == x['rows'], '원본을 못 받은 날에 메운 분기가 도로 사라지지 않는다')
            box['skip'] = ('2026-06-30',); z = again(); cut = lambda y: [r[:I('ta')] + r[I('ta') + 1:] for r in y['rows']]; ok(cut(z) == cut(x) and '2026-06-30' in z['b']['q'], '가운데 분기를 못 받은 날에도 있던 줄을 지킨다')
            y = read(); r = y['rows'][-2]; r[2:] = [None] * len(r[2:]); r[I('gap')] = True; json.dump(y, open(d + '/AEP.json', 'w'))
            box['fetch'] = fetch; ok(again()['rows'][-2][I('rev')] == REV['2026-06-30'], '이미 비어 있던 가운데 분기를 찾아 채운다')
        finally: collect.get, collect.yahoo, ff.get_archive, extra.want, extra.prices, capex.update, cover.update, pool.EXTRA, collect.dt, extra.dt, sec.raw = old
    row = lambda e, gap=None, rev=1.: [e, e, None, gap, rev] + [None] * 10; mk = lambda *r: dict(rows=list(r), cols=extra.COLS)
    ok(extra.lost(mk(row('2026-06-30'), row('2026-09-30', True)), mk(row('2026-06-30'), row('2026-09-30'))) and not extra.lost(mk(row('2026-09-30'), row('2026-12-31')), mk(row('2026-07-31'), row('2026-10-31'))), '빈 분기가 늘면 거절, 회계연도 끝이 바뀐 것은 받는다')
    ok(extra.keep(mk(row('2026-09-30', rev=None)), mk(row('2026-09-30')))['rows'][0][I('rev')] == 1, '있던 칸이 비면 앞 값을 지킨다')
    k = dict(facts={'us-gaap': {}, 'dei': {'EntityCommonStockSharesOutstanding': {'units': {'shares': [dict(accn=s['accn'], end='x', val=1) for s in collect.absent(dict(facts={}), SUB, NOW)]}}}}); ok(len(collect.absent(k, SUB, NOW)) == len(collect.absent(dict(facts={}), SUB, NOW)) > 0, '표지 숫자만 있는 보고서도 빠진 것으로 본다')
    ok(collect.absent(dict(facts={}), SUB, dt.date(2026, 7, 1)) and all(s['filed'] <= '2026-07-01' for s in collect.absent(dict(facts={}), SUB, dt.date(2026, 7, 1))), '아직 나오지 않은 보고서는 보지 않는다')
    two = report('2026-07-01', '2026-09-30').replace(b'</xbrl>', b'<us-gaap:NetIncomeLoss contextRef="q" unitRef="u" decimals="0">900</us-gaap:NetIncomeLoss><us-gaap:NetIncomeLoss contextRef="q" unitRef="u" decimals="0">1200</us-gaap:NetIncomeLoss></xbrl>'); ok('NetIncomeLoss' not in ff.instance_facts(two, CIK, '10-Q', 'x'), '서로 다른 값이 둘이면 어느 쪽도 쓰지 않는다')
    y = dict(rows=[['2026-11-30'] + [None] * 14], cols=extra.COLS); ok(not extra.hole(y), '빈 분기가 없으면 날마다 다시 받지 않는다')
    print(f'통과 {n}')


if __name__ == '__main__': main()
