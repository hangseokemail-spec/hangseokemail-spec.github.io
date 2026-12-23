#!/usr/bin/env python3
"""자동 채점(auto_act.py)·판단 검사(judge_lint.py) 시험 — 가짜 장부·가짜 종목(공개 저장소라 실제 보유 없음).
python3 core/wealth/test_auto.py"""
import datetime as dt, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import auto_act as A  # noqa: E402
import judge_lint as J  # noqa: E402
import perf as P  # noqa: E402
import wbase as B  # noqa: E402

KST = B.KST


def ledger():
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, 'wealth', 'db'))
    trs = [{'id': 't-done', 'target': 'AAA', 'side': 'buy', 'state': '발동', 'fired_at': '2026-12-08T22:00+09:00', 'account': 'a1'},
           {'id': 't-other', 'target': 'BBB', 'side': 'sell', 'state': '발동', 'fired_at': '2026-12-08T22:00+09:00', 'account': 'a2'},
           {'id': 't-none', 'target': 'CCC', 'side': 'buy', 'state': '발동', 'fired_at': '2026-12-01T22:00+09:00', 'account': 'a3'},
           {'id': 't-wait', 'target': 'DDD', 'side': 'buy', 'state': '발동', 'fired_at': '2026-12-10T22:00+09:00', 'account': 'a4'},
           {'id': 't-human', 'target': 'EEE', 'side': 'buy', 'state': '발동', 'fired_at': '2026-12-01T22:00+09:00', 'account': 'a5'},
           {'id': 't-idle', 'target': 'FFF', 'side': 'buy', 'state': '대기'}]
    json.dump({'triggers': trs}, open(os.path.join(d, 'wealth', 'triggers.json'), 'w'))
    ch = [  # 가짜 캡처·거래
        {'ts': '2026-12-08T10:00+09:00', 'account': 'a1', 'diff': [{'ticker': 'AAA', 'before': 0, 'after': 5}]},   # 발동 전 — 안 셈
        {'ts': '2026-12-09T09:00+09:00', 'account': 'a1', 'diff': []},                                             # 같은 구성 캡처
        {'ts': '2026-12-09T10:00+09:00', 'account': 'a1', 'diff': [{'ticker': 'AAA', 'before': 5, 'after': 8}]},   # 산다 → 늘림
        {'ts': '2026-12-09T11:00+09:00', 'account': 'a2', 'diff': [{'ticker': 'BBB', 'before': 4, 'after': 6},     # 줄이자인데 늘림
                                                                   {'ticker': 'ZZZ', 'before': 0, 'after': 3}]},
        {'ts': '2026-12-09T12:00+09:00', 'account': 'a5', 'diff': [{'ticker': 'EEE', 'before': 0, 'after': 1}]}]
    with open(os.path.join(d, 'wealth', 'db', 'changes.jsonl'), 'w') as f:
        for c in ch:
            f.write(json.dumps(c) + '\n')
    with open(os.path.join(d, 'wealth', 'actions.jsonl'), 'w') as f:
        f.write(json.dumps({'trigger': 't-human', 'choice': 'skip', 'at': '2026-12-02T09:00+09:00'}) + '\n')
    return d


def test_auto_three():
    d = ledger()
    now = dt.datetime(2026, 12, 12, 6, 0, tzinfo=KST)
    out = {o['trigger']: o for o in A.run(d, now=now, hol=set())}
    assert out['t-done']['choice'] == 'auto_done' and out['t-done']['detail']['after'] == 8, out
    assert out['t-other']['choice'] == 'auto_other' and out['t-other']['detail']['bought'] == ['BBB', 'ZZZ'], out
    assert out['t-none']['choice'] == 'auto_none', out           # 12/1 발동 → 12/12까지 미국 거래일 8일
    assert 't-wait' not in out and 't-human' not in out and 't-idle' not in out, out
    assert all(o['by'] == 'auto' for o in out.values())
    assert A.run(d, now=now, hol=set()) == [], '두 번 찍지 않음'
    return d


def test_perf_reads_auto():
    d = test_auto_three()
    rows = {r['id']: r for r in P._decision_rows(d)}
    assert rows['t-done']['did'] and rows['t-done']['by'] == 'auto'
    assert not rows['t-other']['did'] and rows['t-other']['other']['bought'] == ['BBB', 'ZZZ']
    assert not rows['t-none']['did'] and rows['t-human']['by'] == 'human'
    days = ['2026-12-%02d' % i for i in range(1, 32) if dt.date(2026, 12, i).weekday() < 5]
    px = P.Px({t: {k: 100 for k in days} for t in ('SPY', 'AAA', 'BBB', 'CCC', 'EEE')})
    dec = {r['id']: r for r in P.decisions(d, px, days)}
    assert dec['t-other']['other']['sold'] == [] and dec['t-other']['choice'] == 'auto_other', dec
    assert dec['t-done']['did'] and dec['t-none']['by'] == 'auto'


def test_holiday_wait():
    fired = dt.datetime(2026, 12, 21, 22, 0, tzinfo=KST)
    assert A.us_days_after(fired, dt.datetime(2026, 12, 31, 9, 0, tzinfo=KST), {'2026-12-25'}) == 7


def test_lint_do_now_and_scope():
    j = {'headline': '새 판', 'do_now': list('오늘 할 일 없음'), 'picks': [1], 'model_ports': [2]}
    fixed, block = J.check(j, 'a1')
    assert j['do_now'] == ['오늘 할 일 없음'] and 'picks' not in j and 'model_ports' not in j and not block, (j, fixed)
    k = {'do_now': '하나', 'picks': [1]}
    J.normalize(k, 'all')
    assert k['do_now'] == ['하나'] and k['picks'] == [1]
    assert J._do_now(['AAA 줄이기', 'BBB 담기']) == ['AAA 줄이기', 'BBB 담기']


def test_lint_old_names_and_copy():
    j = {'headline': '바벨로 간다', 'do_now': ['그대로'], 'port_changes': [{'summary': '편집장 포트에서 바꿈'}],
         'stocks': [{'ticker': 'AAA', 'mine': {'call': '유지'}}, {'ticker': 'BBB', 'mine': {'call': '유지'}}]}
    prev = {'headline': '바벨로 간다', 'do_now': '그대로', 'stocks': j['stocks']}
    _, block = J.check(j, 'all', prev)
    assert '옛 이름: 바벨' in block and not any('편집장' in b for b in block), block      # 기록 칸은 안 봄
    assert {'앞 판 베낌: headline', '앞 판 베낌: do_now', '앞 판 베낌: stocks.me'} <= set(block), block
    _, ok = J.check({'headline': '안 갖는다 1/3', 'do_now': ['할 일 없음']}, 'all', prev)
    assert ok == [], ok


def test_lint_split():
    row = {'who': '아스트라', 'on': '가짜회사 (AAA)', 'ours': '유지', 'say': '갖지 않겠다', 'why': '실적 전망이 꺾이고 있다고 봤습니다.', 'not_taken': '다른 위원 셋이 모두 보유 의견이었습니다.'}
    vote = lambda res, *vs: {'result': res, 'council': [{'vote': v} for v in vs]}   # noqa: E731
    base = {'at': '2026-12-24T09:00+09:00', 'council': [{'seat': 1}, {'seat': '아스트라', 'p_not_hold': {'AAA': 80, 'BBB': 30}}],
            'stocks': [{'ticker': 'AAA', 'hold_vote': vote('보유(안 갖는다 0/3)', '보유', '보유', '보유')}, {'ticker': 'BBB', 'hold_vote': vote('보유', '보유', '보유', '보유')}]}
    c = lambda **k: J.split_check({**base, **k})   # noqa: E731
    assert c() and 'split 칸이 없음' in c()[0]
    assert c(split=[]) == ['AAA: 아스트라가 반대했는데 split에 없음']
    assert c(split=[row]) == [], c(split=[row])
    assert c(split=[{**row, 'who': '오퍼스 1'}]) and c(split=[{**row, 'on': '가짜 (AAAB)'}])
    for k in J.SPLIT_KEYS:
        assert c(split=[{**row, k: ' '}]), k
    assert c(split=[{**row, 'not_taken': '계좌 모름'}]) and c(split='없음')
    st = [{'ticker': 'BBB', 'hold_vote': vote('안 갖는다 2/3', '안 갖는다', '보유', '보유 안 함')}]
    assert c(split=[row], stocks=st) == ['BBB: 표결이 갈렸는데 split에 없음']
    assert c(split=[], council=[{'seat': 1}, {'seat': '마지막 판단', 'not_taken': 'AAA 팔기(이르다)'}])
    assert c(split=[], council=[{'seat': 1}]) == [] and c(split=[row], council=[{'seat': '아스트라'}])
    assert J.split_check({**base, 'at': '2026-12-23T08:57+09:00'}) == [], '앞 판은 막지 않음'
    assert any('split' in b for b in J.check(dict(base), 'a1')[1]) and not any('split' in b for b in J.check(dict(base), 'all')[1])


if __name__ == '__main__':
    n = 0
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
            n += 1
    print(f'자동 채점·판단 검사 시험 {n}개 통과')
