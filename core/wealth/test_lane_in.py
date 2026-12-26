#!/usr/bin/env python3
"""lane_in.py 시험: 임시 장부에서만 돈다. python3 core/wealth/test_lane_in.py"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_in as LI  # noqa: E402

lane = LI.lane
NOW = '2026-12-26T08:00:00+09:00'


def item(i, on, about='회사', **kw):
    return {'id': i, 'about': about, 'on': on, 'kind': '리포트', 'line': f'{i} 매출이 지난해보다 10% 늘었다.', 'why': '수요를 따져 볼 근거', 'dir': '좋음', 'sure': '의견', 'day': '2026-12-24', 'seen': '리포트 원문', 'part': '수요',
            'nums': [], 'roots': 1, 'src': [{'name': '증권사', 'ref': 'reports/cards/x.json'}], **kw}


def test():
    L = tempfile.mkdtemp()
    os.makedirs(os.path.join(L, 'wealth'))
    assert LI.take(L, 'ports', ['AAA'], NOW) == [] and not os.path.exists(lane.home(L, 'took')), '보낸 것이 없으면 아무 기록도 남기지 않는다'
    lane.put(L, 'reports', [item('rr1', ['AAA']), item('rr2', ['BBB']), item('rr3', [], '업종')], NOW)
    ids = lambda xs: sorted(x['id'] for x in xs)  # noqa: E731
    got = LI.take(L, 'ports', ['AAA'], NOW)
    assert ids(got) == ['rr1', 'rr3'] and 'src' not in got[0], got
    used = {r['id']: r for r in lane.rows(lane.home(L, 'used', 'ports.jsonl'))}
    assert list(used) == ['rr2'] and used['rr2']['did'] == '안씀' and used['rr2']['why'] == LI.FAR
    assert ids(LI.take(L, 'ports', ['AAA'], NOW)) == ['rr1', 'rr3'], '답하지 않은 것은 다시 온다'
    assert ids(LI.take(L, 'ports', ['AAA', 'BBB'], NOW)) == ['rr1', 'rr2', 'rr3'], '나중에 보게 된 회사의 것은 다시 꺼낸다'
    r2 = next(x for x in LI.take(L, 'ports', ['BBB'], NOW) if x['id'] == 'rr2')
    lane.use(L, 'ports', 'reports/rr2', r2['rev'], '참고', '', '이미 아는 내용', NOW)
    lane.use(L, 'ports', 'reports/rr3', 1, '참고', '', '이미 아는 내용', NOW)
    assert ids(LI.take(L, 'ports', ['BBB'], NOW)) == [], '제대로 답한 것은 다시 오지 않는다'
    assert ids(LI.take(L, 'ports', ['AAA'], NOW)) == ['rr1'], '앞 회의에서 멀다고 답한 것도 다시 꺼낸다'
    lane.put(L, 'reports', [{'id': 'rr2', 'off': True}, {'id': 'rr1', 'off': True}], NOW)
    assert ids(LI.take(L, 'ports', ['CCC'], NOW)) == ['rr2'], '쓴 것을 거두면 알리고, 멀다고 답한 것을 거둔 일은 알리지 않는다'
    os.environ['WEALTH_LANE'] = '0'
    try:
        assert LI.take(L, 'ports', ['AAA'], NOW) == []
    finally:
        del os.environ['WEALTH_LANE']


if __name__ == '__main__':
    test()
    print('ok')
