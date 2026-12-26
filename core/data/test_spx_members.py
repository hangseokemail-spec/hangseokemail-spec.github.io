#!/usr/bin/env python3
"""S&P 500 명단 날마다 고치기 시험(네트워크 없음).  python3 core/data/test_spx_members.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import macro_more as M  # noqa: E402

row = lambda t, k, d: f'<tr><th scope="row">{t}<small>{k}</small></th><td>{d}</td><td>+2<!-- -->%</td></tr>'
html = '<table><thead><tr><th>Stock</th><th>Effective</th></tr></thead><tbody>' + ''.join([
    row('FUT', 'Added', 'Jan 4, 2027'), row('LNG', 'Added', 'Dec 21, 2026'), row('ARE', 'Removed', 'Dec 21, 2026'),
    row('BRK.B', 'Added', 'Dec 2, 2026'), row('AES', 'Removed', 'Dec 2, 2026'), row('OKTA', 'Added', 'Nov 4, 2026')]) + '</tbody></table>'
ch = M.parse_spx_changes(html)
assert len(ch) == 6 and ch[1] == ('2026-12-21', 'LNG', True) and ch[3][1] == 'BRK-B', ch
base = [f'T{i}' for i in range(500)] + ['ARE', 'AES']
got, d = M.spx_members(base, '2026-12-02', ch, '2026-12-22')
assert d == '2026-12-22' and {'LNG', 'BRK-B'} <= set(got) and not {'ARE', 'AES', 'FUT', 'OKTA'} & set(got), '그 뒤 시행된 것만, 앞날·옛것은 빼고'
assert M.spx_members(got, d, ch, '2026-12-22') == (got, d), '다시 해도 같음'
assert M.spx_members(base, '2026-12-02', [], '2026-12-22') == (base, '2026-12-02'), '못 받은 날은 지난 값과 날짜 그대로'
assert M.spx_members(base, '2026-10-01', ch, '2026-12-22')[1] == '2026-10-01', '표가 그때까지 닿지 않으면 그대로'
assert M.spx_members(base[:400], '2026-12-02', ch, '2026-12-22')[1] == '2026-12-02', '개수가 이상하면 그대로'
import json  # noqa: E402
import tempfile  # noqa: E402
with tempfile.TemporaryDirectory() as d:
    os.makedirs(f'{d}/core/data')
    put = lambda v: json.dump({'sp500': v, 'sp500_asof': '2026-12-25'}, open(f'{d}/core/data/index_members.json', 'w'))
    assert M._universe_spx(d) == [], '명단 파일이 없으면 빈 목록'
    put([f'T{i}' for i in range(502)] + ['BRK.B'])
    assert len(M._universe_spx(d)) == 503 and 'BRK-B' in M._universe_spx(d)
    put([f'T{i}' for i in range(400)])
    M.spx_today, M._universe_ndx = (lambda *a: ([], '')), (lambda: [])
    r = M.breadth(d)
    assert not r['ok'] and not os.path.exists(f'{d}/core/series/us_breadth.json'), '명단이 이상하면 앞 값을 지키고 멈춘다'
print('통과')
