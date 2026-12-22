#!/usr/bin/env python3
"""규칙과 자료가 어긋나지 않는지 본다. 파이썬 표준 라이브러리만 쓴다. python3 tests/test_fund.py (약 20초)"""
import glob, math, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
import engine, pool, report

L = engine.library(); T = sorted(pool.fund()['t']); bad = []; n = q = 0
plain = lambda s: re.sub(r'[^a-z0-9.%$]+', '', s.lower())

def check(ok, *a):
    if not ok: bad.append(a)

for t in T:
    o = engine.analyze(t, lib=L); s = report.signal(o, None)
    check(s['status'] != 'error', t, 'error')
    if 'er' not in o: check(o.get('entry') is None, t, '값이 없는데 판정'); continue
    n += 1; e = o['entry']; er = o['er']
    check(all(math.isfinite(o[k]) for k in ('er', 'er_lo', 'er_hi', 'buy_px', 'avoid_px')), t, '유한하지 않은 값')
    check(o['er_lo'] <= er + 1e-6 <= o['er_hi'] + 2e-6, t, '범위 밖')
    check(e != 'buy' or er >= engine.BUY - 1e-9 and o['price'] <= o['buy_px'] * 1.001, t, '사세요인데 살 값보다 비쌈')
    check(e != 'avoid' or er < engine.AVOID + 1e-9, t, '비쌉니다인데 기대수익이 높음')
    check(o['buy_px'] < o['avoid_px'], t, '값의 순서')
    check(o['filed'] <= o['price_d'] or o.get('late'), t, '공시보다 이른 가격')
    c = (o.get('said') or {}); files = glob.glob(f'{pool.LEDGER}/digest/calls/20*-{t}.json')
    if files:
        txt = plain(' '.join(open(f).read().replace('\\n', ' ').replace('\\u2019', "'") for f in files))
        for x in [y['quote'] for k in ('guide', 'changed', 'facts') for y in c.get(k) or [] if y.get('quote')]:
            q += 1; check(all(plain(p) in txt for p in re.split(r'\.\.\.|…', x)), t, '원문에 없는 인용', x[:80])

# 매출 기준이 섞이지 않는다 (basis.py)
import basis, model
F = {'Revenues': [['2025-01-01', '2025-03-31', 100, '2025-05-01', '10-Q'], ['2025-01-01', '2025-06-30', 200, '2025-08-01', '10-Q'], ['2025-04-01', '2025-06-30', 100, '2025-08-01', '10-Q'], ['2025-01-01', '2025-09-30', 300, '2025-11-01', '10-Q'], ['2025-07-01', '2025-09-30', 100, '2025-11-01', '10-Q'],
                  ['2024-01-01', '2024-12-31', 390, '2025-02-01', '10-K'], ['2024-01-01', '2024-12-31', 310, '2026-02-01', '10-K'], ['2025-01-01', '2025-12-31', 320, '2026-02-01', '10-K']]}
s = basis.snap(F, '2026-03-01'); check('2025-12-31' not in s['q'] and s['brk'] == ['2026-02-01'], '연간(새 기준) - 9개월(옛 기준)을 뺐음', s)
F['Revenues'] += [['2025-01-01', '2025-09-30', 240, '2026-11-01', '10-Q'], ['2025-07-01', '2025-09-30', 80, '2026-11-01', '10-Q']]
s = basis.snap(F, '2026-12-01'); check(s['q']['2025-12-31'][0] == 80 and s['q']['2025-12-31'][3] == 0 and s['q']['2025-03-31'][3] == 1, '같은 기준끼리 뺀 4분기가 틀림', s)
for t in T:
    R = pool.rows(t); o = engine.analyze(t, lib=L)
    if 'er' in o and o['kind'] == 'normal': check(not any(r.get('old') or r.get('mix') for r in R[-8:]), t, '기준이 섞인 분기로 판정')

# 과거 날짜로 돌릴 때 그 뒤에 공시된 분기를 쓰지 않는다
for t in ('NVDA', 'AAPL', 'JPM', 'MU'):
    o = engine.analyze(t, '2024-05-20', lib=L); check(o['filed'] <= '2024-05-20' and o['price_d'] <= '2024-05-20', t, '앞날을 봄')
print(f'{len(T)}곳, 판정 {n}곳, 인용 {q}개 확인, 어긋남 {len(bad)}'); [print(*b) for b in bad[:20]]; sys.exit(bool(bad))
