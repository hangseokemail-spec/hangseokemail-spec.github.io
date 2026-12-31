"""python3 fund/tests/test_eight.py: 새 실적이 나온 회사 알아채기, 파산과 재무제표 철회 공시 가리기. 바깥 연결 없음"""
import datetime as dt, json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine'))
import eight as E

used = ['2025-12-31', '2026-03-31', '2026-06-30', '2026-09-30']
tail = ' Item 9.01 Financial Statements and Exhibits. SIGNATURES'
non = 'Item 4.02 Non-Reliance on Previously Issued Financial Statements. On December 1, 2026, the Audit Committee concluded that the financial statements for the quarter ended {} should no longer be relied upon because of errors.' + tail
assert E.judge('4.02', non.format('June 30, 2026'), 'Acme', used) == 'stop'
assert E.judge('4.02', non.format('June 30, 2019'), 'Acme', used) == 'no'                       # 계산에 쓰지 않는 기간
assert E.judge('4.02', 'Item 4.02 ' + 'The committee is reviewing certain matters. ' * 4 + tail, 'Acme', used) == 'look'
bk = 'Item 1.03 Bankruptcy or Receivership. On December 1, 2026, {} filed voluntary petitions for relief under Chapter 11 of the United States Bankruptcy Code in Delaware.' + tail
assert E.judge('1.03', bk.format('Acme Corp. and certain of its subsidiaries'), 'Acme Corp', used) == 'stop'
assert E.judge('1.03', bk.format('the Company'), 'Acme Corp', used) == 'stop'
assert E.judge('1.03', bk.format('Beta LLC, a wholly owned subsidiary of Acme Corp,'), 'Acme Corp', used) == 'look'   # 자회사의 파산을 모회사에 붙이지 않는다
assert E.judge('1.03', '', 'Acme', used) == 'look'
assert E.judge('1.03', bk.format('Acme Corp (the "Company") and its affiliates'), 'Acme Corp', used) == 'stop'
assert E.judge('1.03', bk.format('Beta LLC, a subsidiary of Acme Corp, and its affiliates'), 'Acme Corp', used) == 'look'
assert E.judge('1.03', 'Item 1.03 Bankruptcy or Receivership. The Company has not filed a petition under Chapter 11 of the Bankruptcy Code and does not expect to do so at this time.' + tail, 'Acme Corp', used) == 'look'
aud = ' The Audit Committee discussed the matters disclosed in this Item 4.02(a) with Ernst & Young LLP. See Item 2.02 of this report.'
assert E.judge('4.02', non.format('June 30, 2026').replace(tail, aud + tail), 'Acme', used) == 'stop'
assert E.judge('4.02', non.format('June 30, 2019').replace('December 1, 2026', 'September 28, 2026'), 'Acme', used) == 'no'      # 결론을 내린 날을 기간으로 읽지 않는다

E._M.clear(); E._M.update(t={'AAA': dict(name='Acme', earn=['2026-10-20', '2026-12-17'], stop=[dict(no='4.02', d='2026-12-01', url='u', text=non.format('June 30, 2026'))], fixed='2026-10-30'), 'COST': dict(earn=['2026-12-03'], stop=[])}, cal={'CAL': ['2026-12-18'], 'AAA': ['2026-12-30']})
assert E.fresh('AAA', '2026-08-31', '2026-12-25') == '2026-12-17' and E.fresh('AAA', '2026-11-30', '2026-12-25') is None
assert E.fresh('COST', '2026-11-22', '2026-12-25') is None and E.fresh('CAL', '2026-08-31', '2026-12-25') == '2026-12-18' and E.fresh('ZZZ', '2026-08-31', '2026-12-25') is None
assert E.stopped('AAA', used)['sure'] and E.stopped('COST', used) is None
assert E.fresh('COST', '2026-05-10', '2026-09-30', ['2025-08-31', '2025-11-23', '2026-02-15']) is None; E._M['t']['COST']['earn'] = ['2026-09-02', '2026-09-24']; assert E.fresh('COST', '2026-05-10', '2026-09-30', ['2025-08-31', '2025-11-23', '2026-02-15']) == '2026-09-24'      # 16주 분기의 월간 매출은 세지 않는다
B = [dict(no='1.03', d='2026-03-01', url='u', text=bk.format('the Company')), dict(no='1.03', d='2026-11-01', url='u', text='Item 1.03 Bankruptcy or Receivership. On November 1, 2026, the Plan became effective and the Company emerged from Chapter 11.' + tail)]
E._M['t']['EMG'] = dict(name='Acme', stop=B[:1]); assert E.stopped('EMG', used)['sure']; E._M['t']['EMG']['stop'] = B; assert E.stopped('EMG', used) is None      # 절차를 마치면 풀린다
E._M['t']['AAA']['fixed'] = '2026-12-20'; assert E.stopped('AAA', used) is None                  # 고친 재무제표가 나오면 풀린다

# 받기: 8-K만, 2.02와 두 항목만, 원문은 한 번만
import listed; listed.load = lambda: {}
E._M.clear(); E.OUT = tempfile.mkdtemp() + '/k.json'; E.pool.sets = lambda: {'sp500': ['AAA']}; got = []
R = dict(form=['8-K', '10-K', '8-K', '8-K'], items=['1.03,9.01', '', '2.02,9.01', '5.02'], filingDate=['2026-12-01', '2026-11-01', '2026-10-20', '2026-10-01'], accessionNumber=['1-2-3', 'b', 'c', 'd'], primaryDocument=['a.htm'] * 4)
get = lambda u: {'0': dict(ticker='AAA', cik_str=7, title='Acme Corp')} if 'tickers' in u else dict(filings=dict(recent=R))
fetch = lambda u: got.append(u) or ('<p>' + bk.format('the Company') + '</p>').encode()
for _ in range(2): E.update(fetch=fetch, get=get, today=dt.date(2026, 12, 25))
x = E.data()['AAA']; assert len(got) == 1 and x['earn'] == ['2026-10-20'] and x['stop'][0]['no'] == '1.03' and E.stopped('AAA', used)['sure'] and json.load(open(E.OUT))['t']['AAA']['annual'] == '2026-11-01'
print('맞음')
