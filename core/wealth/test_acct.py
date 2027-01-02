#!/usr/bin/env python3
"""acct.py 시험 — 가짜 장부·가짜 시세로(공개 저장소라 실제 보유 없음). python3 core/wealth/test_acct.py"""
import copy, datetime as dt, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import acct as A  # noqa: E402
import wbase as B  # noqa: E402

NOW = dt.datetime(2026, 12, 14, 12, 0, tzinfo=B.KST)
SP = {'AAA', 'BBB', 'CCC', 'DDD', 'EEE', 'FFF'}
OKN = []
REAL_CO = A.is_company
A.is_company = lambda t: t == 'ZZZ' or REAL_CO(t)      # 시험용 회사
A.SPX_MIN = 3


def ok(name, cond, got=''):
    OKN.append(name)
    if not cond:
        raise SystemExit(f'실패: {name} {got}')


def test_edit_cash():
    with tempfile.TemporaryDirectory() as L:
        db = A.BK._db(L)
        h = {}
        t0, t1 = '2026-12-12T10:00+09:00', '2026-12-13T10:00+09:00'
        row = {'ticker': 'AAA', 'name': 'AAA', 'cur': 'USD'}
        v = {'qty': 1, 'avg': None}
        A.BK.apply_op(h, {'account': 'a1', 'kind': 'replace', 'source': 'capture',
                          'rows': [{**row, **v}], 'cash': {'USD': 3}}, t0)
        path = os.path.join(db, 'holdings.json')
        A.BK._write(path, h)
        A.BK.daily(L, L, t0[:10])
        op = A.BK.check_post(json.dumps(dict(row, account='a1', kind='edit', was=v, now={**v, 'qty': 2})))
        ch = A.BK.apply_op(h, A.BK._resolve_edit({'holdings': h}, op), t1)[0]
        A.BK._write(path, h)
        A.BK.daily(L, L, t1[:10])
        said = A.cash_said(L, 'a1')
        ok('현금을 다시 확인한 때마다 한 번만', [t for t, c in said] == [A.D.ts_of(t0), A.D.ts_of(t1)] and not A.cash_said(L, 'a1', True))
        day = t1[:10]
        ctx = {'cells': {'US': [(day, day)], 'KR': [(day, day)]}, 'fxs': {day: 2}, 'now': NOW,
               'bars': {'AAA': {day: {'c': 4}}}, 'books': {'a1': {'steps': [(A.D.ts_of(t1),)]}}}
        ok('수량 편집 뒤 현금을 포함한 총액', A.worth(L, 'a1', ctx) == 22)
        with open(os.path.join(db, 'changes.jsonl'), 'w', encoding='utf-8') as f:
            for c in (ch, {**ch, 'eid': 'b', 'undo_of': ch['eid']}):
                print(json.dumps(c), file=f)
        ok('되돌린 두 줄은 보유 이력에서 제외', A.last_held(L, 'a1') is None and not A.had_since(L, 'a1', t0, 'AAA'))
        for p in (path, os.path.join(db, 'daily', day + '.json')):
            h['accounts']['a1'].pop('cash_at', None)
            A.BK._write(p, h)
        ok('확인 시각 없는 옛 기록은 되풀이', len(A.cash_said(L, 'a1', True)) == 2 and A.worth(L, 'a1', ctx) is None)
        h['accounts']['a1']['cash_guess'] = {'at': t1[:11] + '12:00:00+09:00', 'cash': {'USD': 0}, 'why': '시험'}
        A.BK._write(path, h)
        ok('가정한 현금으로 목표 총액을 냄', A.worth(L, 'a1', ctx) == 16 and A.guessed(L, 'a1', ctx) and not A.cash_unsaid(L, 'a1', ctx))
        ctx['books']['a1']['steps'].append((A.D.ts_of(t1[:11] + '13:00:00+09:00'),))
        ok('가정 뒤에 또 사고팔면 다시 모름', A.worth(L, 'a1', ctx) is None and A.cash_unsaid(L, 'a1', ctx))
        A.BK.apply_op(h, {'account': 'a1', 'kind': 'trades', 'source': 'message', 'trades': [], 'cash': {'USD': 5}}, t1[:11] + '14:00:00+09:00')
        ok('현금을 알려 주시면 가정은 지움', 'cash_guess' not in h['accounts']['a1'])


test_edit_cash()


def test_cash_not_said():
    """현금을 말씀하지 않은 고침이 옛 현금을 지금 현금으로 만들지 않는가."""
    BK, T = A.BK, [f'2026-12-{d}T10:00:00+09:00' for d in range(12, 20)]
    row = {'ticker': 'AAA', 'name': 'AAA', 'cur': 'USD'}
    h, log = {}, []

    def do(t, **k):
        op = BK.check_post(json.dumps({'account': 'a1', 'kind': 'edit', **k}))
        log.insert(0, BK.apply_op(h, BK._resolve_edit({'holdings': h, 'changes': log}, op), t)[0])
        return h['accounts']['a1'].get('cash_at')
    real_now, BK.now = BK.now, lambda: dt.datetime.fromisoformat(T[-1])
    try:
        BK.apply_op(h, {'account': 'a1', 'kind': 'replace', 'source': 'capture', 'rows': [{**row, 'qty': 1, 'avg': 5}], 'cash': {'USD': 3}}, T[0])
        ok('평단가만 고치면 현금 확인 시각은 그대로', do(T[1], **row, was={'qty': 1, 'avg': 5}, now={'qty': 1, 'avg': 6}) == T[0])
        BK.apply_op(h, {'account': 'a1', 'kind': 'trades', 'source': 'trades', 'trades': [{'side': 'buy', 'ticker': 'AAA', 'name': 'AAA', 'qty': 1, 'price': 6, 'cur': 'USD'}]}, T[2])
        ok('매매 뒤 평단가를 고쳐도 옛 현금은 옛것', do(T[3], **row, was={'qty': 2, 'avg': 6}, now={'qty': 2, 'avg': 7}) == T[0])
        ok('매매 뒤 수량을 고쳐도 옛 현금은 옛것', do(T[4], **row, was={'qty': 2, 'avg': 7}, now={'qty': 3, 'avg': 7}) == T[0])
        ok('현금을 고치면 그때가 확인한 때', do(T[5], cash={'cur': 'USD', 'was': 3, 'now': 9}) == T[5])
        ok('현금 고침을 되돌리면 확인한 때도 되돌림', do(T[6], undo=log[0]['eid']) == T[0] and h['accounts']['a1']['cash'] == {'USD': 3})
        g = {'at': T[6], 'cash': {'USD': 0}, 'why': '시험'}
        h['accounts']['a1']['cash_guess'] = g
        do(T[6], cash={'cur': 'USD', 'was': 3, 'now': 9})
        e = log[0]['eid']
        ok('현금을 고치면 가정은 지움', 'cash_guess' not in h['accounts']['a1'])
        do(T[6], undo=e)
        ok('그 고침을 되돌리면 가정도 돌아옴', h['accounts']['a1'].get('cash_guess') == g)
        do(T[6], cash={'cur': 'USD', 'was': 3, 'now': 8})
        e = log[0]['eid']
        do(T[6], cash={'cur': 'USD', 'was': 8, 'now': 7})
        do(T[6], undo=log[0]['eid'])
        ok('두 번 고치고 뒤의 것만 되돌리면 가정은 지운 채로', 'cash_guess' not in h['accounts']['a1'])
        do(T[6], undo=e)
        ok('앞의 것까지 되돌리면 가정도 돌아옴', h['accounts']['a1'].get('cash_guess') == g)
        do(T[5], cash={'cur': 'KRW', 'was': None, 'now': 100})
        e = log[0]['eid']
        do(T[6], cash={'cur': 'USD', 'was': 3, 'now': 8})
        e2 = log[0]['eid']
        ok('원화를 먼저 되돌리면 달러를 알려 주신 때가 남음', do(T[6], undo=e) == T[6] and 'cash_guess' not in h['accounts']['a1'])
        ok('달러까지 되돌리면 처음의 가정과 확인 시각이 돌아옴', do(T[6], undo=e2) == T[0] and h['accounts']['a1'].get('cash_guess') == g)
        log.insert(0, BK.apply_op(h, {'account': 'a1', 'kind': 'trades', 'source': 'message', 'trades': [], 'cash': {'USD': 3}}, T[6])[0])
        do(T[6], cash={'cur': 'USD', 'was': 3, 'now': 9})
        e = log[0]['eid']
        do(T[7], **row, was={'qty': 3, 'avg': 7}, now={'qty': 4, 'avg': 7})
        ok('사이에 수량만 바로잡았으면 되돌려도 현금은 맞는 채로', do(T[7], undo=e) == T[7])
        do(T[6], cash={'cur': 'USD', 'was': 3, 'now': 9})
        e = log[0]['eid']
        BK.now = lambda: dt.datetime.fromisoformat(T[6]) + dt.timedelta(days=8)
        try:
            do(T[7], undo=e)
            ok('이레가 지난 고침은 되돌리지 않음', False)
        except BK.Reject:
            ok('이레가 지난 고침은 되돌리지 않음', True)
    finally:
        BK.now = real_now


test_cash_not_said()


def us_days(a, n):
    d, out = dt.date.fromisoformat(a), []
    while len(out) < n:
        if A.is_open(d.isoformat(), 'US'):
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def why():
    return {'change': 'ㄱ', 'moat': 'ㄴ', 'now': 'ㄷ', 'size': 'ㄹ', 'sell': 'ㅁ', 'grade': dict.fromkeys(A.GRADES, '보통'), 'anti': [{'q': '반대', 'a': '답', 'ok': '답이 됨'}]}


FIT = '이 계좌의 목적에 맞는 이유 한 줄입니다'
ITEMS = [{'k': k, 'label': k, 'v': '값', 'asked': True} for k in ('goal', 'years', 'fall', 'products', 'scope')]
ETFS = {'379800': 'KODEX 미국S&P500', '456600': '안전한 채권혼합', '122630': 'KODEX 레버리지'}


PITCH = {'need': '이 계좌의 목표에 닿으려면 이익이 빨리 느는 회사가 필요합니다', 'points': ['매출이 한 해 30% 늘었습니다', '빚보다 현금이 많아 버틸 힘이 있습니다'], 'cost': '한 해에 30% 넘게 빠질 수 있습니다'}


NEON = {'seat': '네온', 'model': '네온', 'verdict': '찬성', 'answered': '2026-12-01T08:00:00+09:00'}


def J(w, buy='2026-12-14', **k):
    return {'at': '2026-12-01T09:00:00+09:00', 'judge': 'Claude Fable 5.2', 'council': [{'seat': '아스트라', 'model': 'gpt-6.3-astra', 'verdict': '찬성', 'answered': '2026-12-01T08:00:00+09:00'}] + ([] if k.get('pending') else [NEON]), 'split': [], 'headline': '시험', 'pitch': PITCH,
            'target': [{'ticker': t, 'pct': x, 'fit': FIT} for t, x in w.items()], 'fit': {'ok': '닿음', 'line': '한 줄'}, 'stocks': [{'ticker': t, 'why': why()} for t in w], 'buy_day': buy, **k}


def errs(j, last=None, sold=None, kind='us', now=NOW, safe=(), items=ITEMS):
    return A.errors(j, {'kind': kind, 'items': items, 'safe': dict.fromkeys(safe, {'src': '근거'})}, now, SP, ETFS, j.get('buy_day'), last, last, sold)


W5 = dict.fromkeys(('AAA', 'BBB', 'CCC', 'DDD', 'EEE'), 20)
base = errs(J(W5))
ok('바른 판단은 막히지 않음', base == [], base)
ok('조건에 걸려 줄인 비중은 합이 정한 몫을 넘지 않음', A.shares({'A': 20, 'B': 20, 'C': 20, 'D': 20, 'E': 10.01, 'F': 5.01, 'G': 4.98}, .7) == {'A': 14, 'B': 14, 'C': 14, 'D': 14, 'E': 7, 'F': 3.5, 'G': 3.48})
ok('만류하는 말은 조언에 쓸 수 있음', not A.advice_errors({'verdict': '총평 한 문장', 'body': '지금은 매수 시기가 아닙니다.', 'good': [], 'weak': [{'t': 'ㄱ'}], 'caution': [{'t': 'ㄴ'}], 'check': [], 'do': []}))
h_ = A.hush({'state': '있음', 'at': 'x', 'verdict': '오늘 밤 QQQ에 남은 현금의 절반을 넣으세요.', 'body': 'QQQ', 'good': [{'t': 'QQQ'}], 'weak': [{'t': 'QQQ'}], 'caution': [{'t': 'QQQ'}], 'check': [{'t': 'QQQ'}], 'do': [], 'split': ['QQQ']})
Z_ = '오늘 밤 QQQ에 남은 현금의 절반을 넣으세요'
q_ = A.quiet({'rec': {'state': '보류', 'id': 'i', 'headline': Z_, 'pitch': {'need': Z_}, 'fit': {'ok': '예', 'line': Z_}, 'split': [{'say': Z_}], 'why': {'tickers': {'AAA': {'sell': Z_}}, 'all': [Z_]}, 'rows': [{'t': 'AAA', 'w': 5, 'fit': Z_, 'memo': Z_}], 'alt': [{'k': .7, 'memo': Z_, 'rows': [{'t': 'AAA', 'w': 3, 'x': Z_}]}], 'next': {'what': 'a', 'x': Z_}, '새칸': Z_},
              'changes': [{'at': 'x', 'kind': '실적', 'result': y, 'cause': {'line': Z_, 'num': Z_, 'src': Z_}, 'means': Z_, 'why': Z_, 'split': [{'say': Z_}], 't': 'AAA', 'moves': [{'t': 'AAA', 'a': 1, 'b': 2, 'x': Z_}]} for y in ('바꿈', '그대로', '보는 중')] + [{'at': 'x', 'kind': Z_}, {'at': 'x', 'kind': '실적', 'result': '보는 중', 't': 'QQQ 지금 매수'}],
              'watch': [{'kind': '실적', 'what': 'AAA 실적', 'line': Z_, 'now': Z_}, {'kind': '매크로', 'line': '정해진 말'}, {'kind': '새 종류', 'line': Z_, 'now': Z_}], 'advice': {'state': '있음', 'verdict': Z_, 'body': Z_, 'split': [Z_]}})
ok('멈춘 화면에는 어느 칸에도 사람이 쓴 글이 없음', 'QQQ' not in str(q_) and q_['rec']['rows'][0]['w'] == 5 and 'AAA' in q_['changes'][2]['cause']['line'] and '정해진 말' not in str(q_['watch']) and q_['watch'][1]['line'], q_)
q_ = A.quiet({'rec': {'state': '준비 중', 'next': {'what': Z_, 'x': Z_}}, 'watch': [{'kind': '시장 국면', 'what': Z_, 'now': '지금 사세요 QQQ'}, {'kind': '실적', 't': Z_, 'what': Z_}, {'kind': '시장 국면', 'line': '주식을 다시 100%로 채웁니다.', 'now': '종가는 200일선보다 3.1% 위, 50일선은 2.0% 위', 'state': '닿음'}, {'kind': '매크로', 'what': '지금 사세요'}]})
ok('추천 번호가 없어도 다음 일정의 글을 거르고, 시장 국면은 숫자와 상태만', 'QQQ' not in str(q_) and '100%' not in str(q_) and '사세요' not in str(q_) and q_['watch'][2]['now'].startswith('종가는') and q_['watch'][0]['now'] == '' and q_['watch'][1]['what'] == '담은 종목 실적 발표', q_)
ok('멈춘 동안에는 사람이 쓴 문장을 모두 거둠', 'QQQ' not in str(h_) and h_['at'] == 'x' and A.hush({'state': '없음'}) == {'state': '없음'})
ok('추천의 핵심이 없거나 길거나 숫자가 없으면 막음', all(any('핵심' in x for x in errs(J(W5, pitch=v))) for v in (None, {**PITCH, 'need': '가' * 141}, {**PITCH, 'points': ['숫자가 없는 이유 한 줄입니다'] * 2}, {**PITCH, 'points': PITCH['points'][:1]}, {**PITCH, 'cost': ''})))


def blocked(name, word, *a, **k):
    e = errs(*a, **k)
    ok(name, any(word in x for x in e), e)


blocked('페이블이나 오퍼스가 아니면 막힘', '오퍼스', J(W5, judge='Claude Sonnet 5.6'))
ok('오퍼스가 정한 판단을 받음', not [e for e in A.seats_errors(J(W5, judge='Claude Opus 5.6')) if '오퍼스' in e])
blocked('아스트라가 없으면 막힘', '아스트라', J(W5, council=[{'seat': '네온', 'verdict': '찬성'}]))
only_ = [{'seat': '아스트라', 'model': 'gpt-6.3-astra', 'verdict': '찬성', 'answered': '2026-12-01T08:00:00+09:00'}]
blocked('네온이 없는데 말하지 않으면 막힘', '네온의 의견이 없음', J(W5, council=only_))
blocked('네온이 불참이라고만 적어도 막힘', '네온의 의견이 없음', J(W5, council=only_ + [{**NEON, 'verdict': '불참'}]))
ok('네온을 기다린다고 적으면 잠정으로 기록할 수 있음', errs(J(W5, council=only_, pending='네온')) == [], errs(J(W5, council=only_, pending='네온')))
blocked('네온이 답했으면 잠정이 아님', '기다리는 중', J(W5, council=only_ + [NEON], pending='네온'))
blocked('아스트라는 기다릴 수 없음', '아스트라', J(W5, council=[NEON], pending='아스트라'))
for x_ in ('답할 수 없음', '-', ['찬성'], True, '한도에 걸려 답하지 못함', '  불참  ', '응답 없음', '현재 미응답', '대기 중', '아직 답변을 받지 못함', '아직 회신이 없습니다', '답변 대기', '아직 의견이 오지 않았습니다', '네온은 아직 답하지 못했습니다. 한도가 풀리는 27일 아침에 다시 묻겠습니다'):
    blocked(f'말하지 않은 의견은 참석이 아님 {x_}', '네온의 의견이 없음', J(W5, council=only_ + [{**NEON, 'verdict': x_}]))
    blocked(f'아스트라도 같음 {x_}', '아스트라 의견이 없음', J(W5, council=[{**only_[0], 'verdict': x_}, NEON]))
ok('본문에 나오는 같은 말은 의견으로 셈', all(A.spoke(x_) for x_ in ('찬성', '반대', '바꾸는 쪽에 찬성. 실적 발표 때 회사가 전망에 답할 수 없다고 한 점은 걱정', '빠짐없이 확인했고 찬성', '경영진이 답하지 못한 수요 둔화 문제가 있어 비중을 줄이자', '실적 발표에 불참한 경영진의 태도가 걱정이라 반대', '불참한 경영진의 태도가 걱정이라 비중을 줄이는 쪽이 낫습니다', '찬성. 답 없는 위험이 하나 있음')))
for x_ in ('확인 못함', 'timeout', '비중에 이견 없음', '찬성 여부 모름', '반대 의견 없음', '찬성도 반대도 못 정함'):
    blocked(f'찬성이나 반대로 답하지 않은 것은 의견이 아님 {x_}', '네온의 의견이 없음', J(W5, council=only_ + [{**NEON, 'verdict': x_}]))
ok('찬성·반대로 시작하면 의견', all(A.said({'verdict': x_}, {}) for x_ in ('찬성. 비중 그대로', '반대. 실적 발표 대기 중', '조건부 찬성: 1월에 다시 봄', '찬성')))
h_ = tempfile.mkdtemp()
os.makedirs(h_ + '/wealth/db')
ok('보유 기록을 못 읽으면 가진 적이 있었던 것으로 봄', A.had_since(h_, 'a1', '2026-12-26T14:00:00+09:00', 'AAA'))
with open(h_ + '/wealth/db/changes.jsonl', 'w') as f_:
    f_.write(json.dumps({'ts': '2026-12-29T09:00:00+09:00', 'account': 'a1', 'diff': [{'ticker': 'AAA', 'before': 0, 'after': 10}]}) + '\n' + json.dumps({'ts': '2026-12-30T09:00:00+09:00', 'account': 'a1', 'diff': [{'ticker': 'AAA', 'before': 10, 'after': 0}]}) + '\n')
ok('샀다가 다 판 종목만 가진 적이 있음', [A.had_since(h_, *x_) for x_ in (('a1', '2026-12-26T14:00:00+09:00', 'AAA'), ('a1', '2026-12-26T14:00:00+09:00', 'BBB'), ('a2', '2026-12-26T14:00:00+09:00', 'AAA'), ('a1', '2026-12-31T00:00:00+09:00', 'AAA'))] == [True, False, False, False])
blocked('다른 모델이 답한 네온 자리는 네온이 아님', '네온의 의견이 없음', J(W5, council=only_ + [{**NEON, 'model': 'Claude Opus'}]))
blocked('아스트라도 답을 받은 때가 있어야 함', '아스트라의 답을 받은 때', J(W5, council=[{**only_[0], 'answered': None}, NEON]))
for x_ in (None, '', True, '2020-12-01T08:00:00+09:00', '2026-12-01', '2026-12-01T08:00:00', '2026-12-01T09:00:01+09:00'):
    blocked(f'네온의 답을 받은 때가 없거나 판단보다 늦으면 막힘 {x_}', '받은 때', J(W5, council=only_ + [{**NEON, 'verdict': '찬성. 비중에 동의함', 'answered': x_}]))
for s_, m_ in (('네온', 'gpt-6.3-astra'), ('아스트라', '네온'), ('아스트라·네온', '')):
    blocked(f'한 줄로 두 자리를 채우지 못함 {s_}', '의견이 없음', J(W5, council=[{**NEON, 'seat': s_, 'model': m_}]))
ok('회의는 오퍼스와 아스트라 두 자리로 정함', not A.seats_errors(J(W5, judge='Claude Opus', council=only_, meet='m')))
blocked('회의에서 정한 것은 잠정이 될 수 없음', '잠정', J(W5, council=only_, pending='네온', meet='m'))
blocked('아스트라 불참이면 막힘', '아스트라', J(W5, council=[{'seat': '아스트라', 'verdict': '불참'}]))
blocked('S&P 500 밖은 막힘', 'S&P 500 밖', J({**W5, 'EEE': 10, 'ZZZ': 10}))
blocked('한 종목 10% 미만은 막힘', '10%에 못 미침(EEE)', J({'AAA': 20, 'BBB': 20, 'CCC': 20, 'DDD': 20, 'EEE': 5, 'FFF': 15}))
ok('하한은 담는 돈 가운데의 몫으로, 두 주식을 나눠 담아도 티커마다 봄', A.small_ones({'AAA': 1000, 'BBB': 9000}) == [] and A.small_ones({'AAA': 999, 'BBB': 9001}) == ['AAA'] and A.small_ones({'AAA': 700, 'BBB': 6300}) == []
   and A.small_ones({'GOOG': 500, 'GOOGL': 500, 'BBB': 9000}) == ['GOOG', 'GOOGL'] and A.small_ones({'379810': 9500, '390390': 500}) == ['390390'])
blocked('한 회사 20% 초과는 막힘', '20%를 넘음', J({'AAA': 30}))
ALSO = {'etf': 50, 'names': ['ZZZ']}
def errs2(w, also=ALSO, **k):
    return A.errors(J(w, **k), {'kind': 'us', 'items': ITEMS, 'also': also}, NOW, SP, ETFS, '2026-12-14')
C3 = {'AAA': 20, 'BBB': 20, 'ZZZ': 10}
ok('목적에 적은 계좌는 ETF 50%와 S&P 500 밖 회사도 담음', errs2({**C3, 'QQQ': 30, 'SMH': 20}) == [], errs2({**C3, 'QQQ': 30, 'SMH': 20}))
ok('ETF 합이 상한을 넘으면 막힘', any('50%를 넘음' in x for x in errs2({'AAA': 20, 'BBB': 20, 'ZZZ': 5, 'QQQ': 55})))
ok('채권 ETF는 막힘', any('담을 수 없는 ETF' in x for x in errs2({**C3, 'CCC': 20, 'DDD': 20, 'SGOV': 10})))
ok('레버리지 ETF는 막힘', errs2({**C3, 'CCC': 20, 'DDD': 20, 'TQQQ': 10}) != [])
ok('적지 않은 회사는 여전히 막힘', any('S&P 500 밖' in x for x in errs2({**C3, 'CCC': 20, 'DDD': 20, 'YYY': 10})))
ok('허락한 회사도 20%까지', any('20%를 넘음' in x for x in errs2({'AAA': 20, 'BBB': 20, 'CCC': 20, 'ZZZ': 40})))
for bad_ in ({'etf': '잘못', 'names': ['ZZZ']}, {'etf': 40, 'names': '잘못'}, {'names': ['ZZZ', None]}, {'etf': 0}, {'etf': 101}, {'names': ['TQQQ']}, {'names': ['EDV']}, {'names': ['QQQ']}, ['글']):
    ok(f'예외가 하나라도 틀리면 통째로 무효이고 계좌가 막힘 {bad_}', A.also({'also': bad_}) == (0, set()) and A.also_errors({'also': bad_}) and any('also' in x for x in errs2(W5, also=bad_)))
ok('스페이스X는 회사로 확인됨', A.also({'also': {'names': ['SPCX', 'ANT']}}) == (0, {'SPCX', 'ANT'}))
ok('상한을 낮추면 앞 비중도 막힘', A.us_errors({'QQQ': 40, 'AAA': 20}, {'also': {'etf': 40}}, SP) == [] and A.us_errors({'QQQ': 40, 'AAA': 20}, {'also': {'etf': 10}}, SP) == ['ETF의 합이 10%를 넘음'])
ok('명단이 일부만 읽히면 없는 것으로 봄', A.full({'AAA'}) == set() and A.full(SP) == SP and A.full(['AAA'] * 9 + [None]) == set())
ok('비중 검사도 온전한 명단으로만', A.us_errors({'QQQ': 100}, {'also': {'etf': 100}}, {'AAA'}) == ['S&P 500 명단을 읽지 못함'] and A.us_ok({}, {'AAA'}) == set())
ok('상한은 100분의 1%까지만 적고 넘으면 막힘', A.also_errors({'also': {'etf': 39.9999995}}) and A.us_errors({'QQQ': 40.01, 'AAA': 20}, {'also': {'etf': 40}}, SP) != [])
import companies as CO_
get_ = CO_.get
for what_, x_, want_ in (('모르면 아님', {'etf': None, 'industry': 'X'}, False), ('업종이 없으면 아님', {'etf': False, 'industry': ''}, False), ('업종 자리에 줄만 있으면 아님', {'etf': False, 'industry': '-'}, False), ('업종 자리에 탭만 있으면 아님', {'etf': False, 'industry': '\t'}, False), ('이름이 펀드면 아님', {'etf': False, 'industry': 'Asset Management', 'name': 'ABC Secured Lending Fund'}, False), ('회사', {'etf': False, 'industry': 'X', 'name': 'Abc Inc'}, True)):
    CO_.get = lambda ts, x_=x_: {t: x_ for t in ts}
    ok('개별 회사인가: ' + what_, A.is_company('ZQX') is want_)
CO_.get = lambda ts: {t: {'etf': True, 'industry': 'X'} for t in ts}
ok('ETF로 적혀 있으면 나스닥100 명단에 있어도 아님', A.is_company('AAPL') is False)
CO_.get = get_
ok('예외에 모르는 칸이 있으면 무효', A.also_errors({'also': {'etf': 50, 'namez': ['ZZZ']}}) and not A.also_errors({'also': {'etf': 50, 'src': {'by': '석스님'}}}))
ok('같은 회사를 여러 모양으로 적어 명단을 채울 수 없음', A.full(['MSFT' + ' ' * i for i in range(481)]) == set())
ok('소수 셋째 자리로도 상한을 못 넘음', A.us_errors({'QQQ': 40.004}, {'also': {'etf': 40}}, SP) != [] and A.us_errors({'QQQ': 13.4, 'SPY': 13.3, 'SMH': 13.3}, {'also': {'etf': 40}}, SP) == [])
t_ = {'QQQ': 39.99, 'GOOG': 10.06, 'GOOGL': 9.94, 'AAPL': 15.01, 'MSFT': 15.0, 'NVDA': 10.0}
ok('화면으로 나가는 비중이 검사한 비중과 같음', A.cents(t_) == t_ and A.cents({'a': 100 * .1 * 3}) == {'a': 30.0})
SAFE_ = {k: {'src': '근거'} for k in ('S1', 'S2', 'S3')}
KR_ = {'R1': 35.05, 'R2': 34.95, 'S1': 10.03, 'S2': 10.03, 'S3': 9.94}
ok('안전자산의 근거가 사라지면 앞서 통과한 IRP 추천도 막힘', A.kr_errors(KR_, 'irp', SAFE_, dict.fromkeys(KR_, 'ㄱ')) == [] and '70%' in A.kr_errors(KR_, 'irp', {}, dict.fromkeys(KR_, 'ㄱ'))[0] and A.kr_errors(KR_, 'isa', {}, {}) != [])
ok('명단은 티커의 모양인 것만 셈', A.full([f'!{i}' for i in range(500)]) == set() and A.names_in(['BRK.B', 'A', '', None, 'a b']) == {'BRK-B', 'A'})
ok('오래된 명단은 쓰지 않음', A.listed(B.now().date()) and not A.listed('2020-01-01') and not A.listed(None))
RV_ = {'verdict': '총평 한 문장', 'body': '두세 문장으로', 'good': [], 'weak': [{'t': '아쉬움'}], 'caution': [{'t': '주의'}], 'check': [], 'do': []}
for say_ in ('TQQQ를 지금 추가 매수하세요.', '비중을 줄이시는 것이 좋습니다.', '반도체를 더 담으세요.', '지금은 팔아야 합니다.', '지금이 살 때입니다.', '일부 매도를 권합니다.'):
    ok('총평에 사고팔라는 말은 못 씀: ' + say_, A.advice_errors({**RV_, 'body': say_}) and A.advice_errors({**RV_, 'weak': [{'t': say_}]}))
for say_ in ('구글은 검색 광고의 비중이 큽니다.', '회사가 자사주를 사들이는 속도가 줄었습니다.', '주가가 1년 최고가에서 20% 떨어졌습니다. 이익 전망은 그대로입니다.', '투자한 돈이 매출로 돌아오는지 2월 실적에서 봅니다.', '기관이 많이 산 종목이라 한꺼번에 팔릴 때 흔들림이 큽니다.'):
    ok('사실을 적은 글은 막지 않음: ' + say_, A.advice_errors({**RV_, 'body': say_}) == [])
with tempfile.TemporaryDirectory() as d_:
    ok('약정 폴더가 통째로 없어도 멈춤', '멈춰 있어' in A.unpledged(d_, 'a1', NOW))
    os.makedirs(d_ + '/wealth/why')
    os.makedirs(d_ + '/wealth/turn')
    ok('약정을 잰 기록이 없으면 멈춤', '멈춰 있어' in A.unpledged(d_, 'a1', NOW))
    for h_, row_, want_ in ((1, {}, ''), (4, {}, '멈춰 있어'), (-1, {}, '멈춰 있어'), (1, {'blind': True}, '비어 있어'), (1, {'blind': True, 'handled': {'by': 'x'}}, ''), (1, {'blind': True, 'accounts': ['a2']}, '')):
        json.dump({'v': 2, 'at': (NOW - dt.timedelta(hours=h_)).isoformat(), 'rows': [{'accounts': ['a1'], **row_}], 'bad': []}, open(d_ + '/wealth/turn/pledge_state.json', 'w'))
        got_ = A.unpledged(d_, 'a1', NOW)
        ok(f'약정 감시와 매수 안내 {h_} {row_}', want_ in got_ if want_ else got_ == '', got_)
    st_ = lambda **k: json.dump({'v': 2, 'at': NOW.isoformat(), 'rows': [], 'bad': [], **k}, open(d_ + '/wealth/turn/pledge_state.json', 'w'))   # noqa: E731
    st_(bad=[{'ticker': 'AAA', 'blind': True, 'accounts': ['a1']}])
    ok('깨진 약정 파일도 그 종목을 든 계좌만 멈춤', '비어 있어' in A.unpledged(d_, 'a1', NOW) and A.unpledged(d_, 'a2', NOW) == '')
    st_(v=1)
    ok('앞 모양의 상태는 믿지 않음', '멈춰 있어' in A.unpledged(d_, 'a1', NOW))
    st_()
    B.append_jsonl(d_ + '/wealth/turn/pledge_hits.jsonl', {'hit': 'h1', 'id': 'p', 'ticker': 'AAA', 'at': '2026-12-20T10:00+09:00', 'accounts': ['a1']})
    ok('닿았는데 회의 줄에 아직 없으면 멈춤', '닿은 종목' in A.unpledged(d_, 'a1', NOW) and A.unpledged(d_, 'a1', NOW, {'a1|pledge:h1': {}}) == '' and A.unpledged(d_, 'a2', NOW) == '')
    open(d_ + '/wealth/turn/pledge_hits.jsonl', 'a').write('{깨짐\n')
    ok('닿은 기록이 깨지면 모두 멈춤', '멈춰 있어' in A.unpledged(d_, 'a2', NOW))
ok('예외의 모양이 다르면 예외 없음', A.also({'also': {'etf': '50', 'names': 'ZZZ'}}) == (0, set()) and A.also({}) == (0, set()))
ok('명단을 못 읽으면 예외도 없음', A.us_ok({'also': ALSO}, set()) == set() and {'ZZZ', 'QQQ', 'AAA'} <= A.us_ok({'also': ALSO}, SP))
blocked('미국 계좌에 ETF는 막힘', 'ETF가 들어', J({**dict.fromkeys(('AAA', 'BBB', 'CCC', 'DDD'), 20), 'SPY': 20}))
blocked('주식 종류만 다른 같은 회사는 합쳐서 셈', '20%를 넘음', J({**dict.fromkeys(('AAA', 'BBB', 'CCC'), 20), 'GOOG': 20, 'GOOGL': 20}))
AT = [{'on': '2026-12-14', 'test': 'below200', 'k': 0.7}]
blocked('조건은 첫 추천에만', '첫 추천에만', J(W5, buy='2026-12-15', alt=AT, cause={'kind': '실적', 'line': 'ㄱ'}), {'rows': [{'t': t, 'w': 20} for t in W5]})
ok('의견 글에 오류라는 말이 있다고 불참은 아님', errs(J(W5, council=[{'seat': '아스트라', 'verdict': '찬성. 오류는 발견되지 않음, 빠짐없이 봄', 'answered': '2026-12-01T08:00:00+09:00'}, NEON])) == [])
ok('조건에 걸리면 현금 30%', errs(J(W5, buy='2026-12-15', alt=AT)) == [], errs(J(W5, buy='2026-12-15', alt=AT)))
blocked('조건으로 현금 90%를 남기지는 못함', '25~35%', J(W5, buy='2026-12-15', alt=[{**AT[0], 'k': 0.1}]))
blocked('지난 날에 산 것처럼 적으면 막힘', '이미 끝남', J(W5, buy='2026-12-11'))
blocked('사는 날이 없으면 막힘', 'buy_day)이 없음', J(W5, buy=''))
blocked('쉬는 날은 막힘', '열리는 날이 아님', J(W5, buy='2026-12-19'))
blocked('현금 이유가 없으면 막힘', 'cash_why', J({'AAA': 20}))
W35 = {**dict.fromkeys(('AAA', 'BBB', 'CCC'), 20), 'DDD': 10}
OFF = {'cash_kind': '대세 하락', 'cash_why': '신호가 켜짐'}
ok('대세 하락이면 현금 30%', errs(J(W35, **OFF)) == [], errs(J(W35, **OFF)))
blocked('평소처럼 10%를 현금으로 두면 막힘', '25~35%', J({**W5, 'EEE': 10}, **OFF))
blocked('나눠 사기는 남은 몫을 정할 날이 있어야 함', 'rest_on', J(dict.fromkeys(W5, 10), cash_kind='나눠 사기', cash_why='첫 몫'))
ok('나눠 사기', errs(J(dict.fromkeys(W5, 10), cash_kind='나눠 사기', cash_why='첫 몫', rest_on='2027-01-08')) == [])
blocked('100을 아주 조금 넘어도 막힘', '잘게', J({**W5, 'EEE': 20.005}))
blocked('같은 회사를 두 이름으로 적으면 막힘', '두 번', J({'BRK.B': 20, 'BRK-B': 20, 'AAA': 20, 'BBB': 20, 'CCC': 20}))
blocked('이 계좌에 맞는 이유가 없으면 막힘', 'fit', J(W5, target=[{'ticker': t, 'pct': 20} for t in W5]))
blocked('목적에 닿는지가 없으면 막힘', '목적에 닿는지', J(W5, fit=None))
blocked('목적이 비어 있으면 막힘', '빈 항목', J(W5), items=ITEMS[1:])
blocked('종가까지 여섯 시간이 안 남으면 막힘', '주문할 시간', J(W5), now=dt.datetime(2026, 12, 15, 0, 30, tzinfo=B.KST))
blocked('조건을 두 번 겹쳐 적으면 막힘', '하나만', J(W5, buy='2026-12-15', alt=[{'on': '2026-12-14', 'test': 'below200', 'k': 0.7}] * 2))
for name, x in {'글자 비중': {'target': [{'ticker': 'AAA', 'pct': '20'}]}, '목록이 아닌 이유': {'stocks': 'x'}, '숫자 회의': {'council': 3}, '글로 적은 원인': {'cause': '실적'}, '조건이 글': {'alt': ['x']}}.items():
    ok(f'모양이 달라도 멈추지 않고 막음: {name}', errs({**J(W5), **x}) != [])
ok('휴장일 표가 없는 해는 막음', not A.cal_ok('2031-01-02', 'US'))
blocked('이유가 덜 차면 막힘', '이유 글이 빠짐', J(W5, stocks=[{'ticker': t, 'why': {**why(), 'sell': ''}} for t in W5]))
blocked('이미 나온 종가로 조건을 걸면 막힘', '이미 나옴', J(W5, alt=[{'on': '2026-12-11', 'test': 'below200', 'k': 0.7}]))
blocked('국내 계좌에 미국 종목은 막힘', '살 수 없는', J(W5), kind='pension')
blocked('IRP 위험자산 70% 초과는 막힘', '70%를 넘음', J({'379800': 80, '456600': 20}), kind='irp', safe=['456600'])
blocked('안전자산으로 확인하지 않은 상품은 위험자산으로 셈', '70%를 넘음', J({'379800': 60, '456600': 40}, safe=['456600']), kind='irp')
ok('IRP 70% 안', errs(J({'379800': 70, '456600': 30}, buy='2026-12-15'), kind='irp', safe=['456600']) == [], errs(J({'379800': 70, '456600': 30}), kind='irp', safe=['456600']))
blocked('국내 개별 주식은 막힘', 'ETF가 아니거나', J({'005930': 100}), kind='pension')
blocked('레버리지 상품은 막힘', 'ETF가 아니거나', J({'122630': 100}), kind='isa')
last = {'rows': [{'t': t, 'w': 20} for t in W5]}
MORE = {'CCC': 20, 'DDD': 20, 'EEE': 20}
cause = {'kind': '실적', 'line': '시험'}
blocked('이유 없이 바꾸면 막힘', 'cause', J({'AAA': 20, 'FFF': 20, **MORE}), last)
blocked('어중간하게 줄이면 막힘', '전부 또는 절반', J({'AAA': 15, 'BBB': 20, 'FFF': 5, **MORE}, cause=cause), last)
q_ = {**last, 'rows': [{'t': 'QQQM', 'w': 40}, {'t': 'AAA', 'w': 20}, {'t': 'BBB', 'w': 20}, {'t': 'CCC', 'w': 20}]}
half_ = lambda w: [x for x in errs(J(w, cause=cause), q_) if '전부 또는 절반' in x]      # noqa: E731
ok('QQQM은 덜어 낸 만큼 다른 종목을 살 때만 일부를 팔 수 있음', not half_({'QQQM': 30, 'AAA': 20, 'BBB': 20, 'CCC': 20, 'DDD': 10}) and half_({'QQQM': 30, 'AAA': 20, 'BBB': 20, 'CCC': 20}) and half_({'QQQM': 40, 'AAA': 15, 'BBB': 20, 'CCC': 20, 'DDD': 5}))
blocked('절반 비슷하게도 막힘', '전부 또는 절반', J({'AAA': 10.5, 'BBB': 20, 'FFF': 9.5, **MORE}, cause=cause), last)
ok('절반으로 줄이기는 됨', errs(J({'AAA': 10, 'BBB': 20, 'FFF': 10, **MORE}, cause=cause), last) == [])
SWAP = {'AAA': 20, 'FFF': 20, **MORE}
blocked('스무 날 안에 뒤집으면 막힘', '뒤집으면서', J(SWAP, cause=cause), last, {'BBB': (1, '2026-12-10')})
blocked('글만 길고 근거가 없으면 뒤집기 막힘', '뒤집으면서', J(SWAP, cause=cause, wrong_before={'BBB': {'was': '계약이 이어진다고 봄', 'fact': '회사가 그 계약의 해지를 공시함'}}), last, {'BBB': (1, '2026-12-10')})
ok('사실로 틀렸다는 근거가 있으면 뒤집기 됨', errs(J(SWAP, cause=cause, wrong_before={'BBB': {'was': '계약이 이어진다고 봄', 'fact': '회사가 그 계약의 해지를 공시함', 'src': 'https://x.y'}}), last, {'BBB': (1, '2026-12-10')}) == [])
RR = lambda d, *t: {'buy_day': d, 'market': 'US', 'rows': [{'t': x, 'w': 20} for x in t]}   # noqa: E731
ok('사기 전에 바꾼 추천은 매매로 세지 않음', A.recent_trades([RR('2026-12-01', 'AAA'), RR('2026-12-10', 'BBB'), RR('2026-12-10', 'AAA', 'CCC')]) == {'AAA': (1, '2026-12-01'), 'CCC': (1, '2026-12-10')})

# 기록
log, prev = [], ''
for i in range(3):
    r = {'n': i + 1, 'x': i, 'prev': prev}
    r['sha'] = prev = A.sha(r)
    log.append(r)
ok('온전한 기록', A.verify(log) == 3)
bad = copy.deepcopy(log); bad[1]['x'] = 9
ok('고친 줄부터 멈춤', A.verify(bad) == 1)
ok('빠진 줄부터 멈춤', A.verify([log[0], log[2]]) == 1)

# 따라가기
T0, *T = us_days('2026-12-11', 6)
flat = dict.fromkeys([T0] + T, 1.0)


def go(evs, raw, fx=flat):
    raw = {t: {T0: next(iter(v.values())), **v} for t, v in raw.items()}
    return A.walk(evs, [T0] + T, raw, raw, {T0: 1.0, **fx})


P = {'AAA': dict(zip(T, (10, 11, 12, 12, 12))), 'BBB': dict(zip(T, (100, 100, 100, 110, 121)))}
n = go([(T[0], {'AAA': 1.0})], P)
ok('사고 오른 만큼 번다', abs(n[T[2]][0] - 0.999 * 1.2) < 1e-9, n[T[2]][0])
n = go([(T[0], {'AAA': 0.7})], P)
ok('70%만 사면 나머지는 현금', abs(n[T[2]][0] - (0.3 + 0.7 * 0.999 * 1.2)) < 1e-9, n[T[2]][0])
J3 = {'AAA': dict(zip(T, (10, 11, 11.1, 12, 12)))}
n = go([(T[1], {'AAA': 1.0})], J3)
ok('종가가 3% 넘게 뛰면 다음 장에 삼', abs(n[T[1]][0] - 1) < 1e-12 and abs(n[T[3]][0] - 0.999 * 12 / 11.1) < 1e-9, n)
n = go([(T[0], {'AAA': 0.5, 'BBB': 0.5}), (T[2], {'BBB': 1.0})], P)
a = 0.5 * 0.999 * 1.2 * 0.999      # AAA를 판 돈
b = 0.5 * 0.999
ok('판 돈으로 바꿔 삼', abs(n[T[4]][0] - (b * 1.21 + a * 0.999 * 1.21)) < 1e-9, n[T[4]][0])
ok('날마다 번 돈의 합 = 가치의 변화', all(abs(n[y][0] - n[x][0] - sum(n[y][1].values())) < 1e-12 for x, y in zip(T, T[1:])))
n = go([(T[0], {'AAA': 1.0}), (T[2], {'AAA': 0.5})], P)
ok('절반 팔면 절반이 현금', abs(n[T[2]][0] - 0.999 * 1.2 * (1 - 0.0005)) < 1e-9, n[T[2]][0])
n = go([(T[0], {'AAA': 0.5})], P, dict(zip(T, (1000, 1100, 1100, 1100, 1100))))
ok('환율이 오르면 달러 현금도 오름', n[T[1]][1][A.CASH] > 0 and abs(n[T[1]][0] - 1.1 * (0.5 + 0.5 * 0.999 * 1.1)) < 1e-9)
ok('시세가 빈 날에서 멈춤', max(go([(T[0], {'AAA': 1.0})], {'AAA': {T[0]: 10, T[1]: 11}})) == T[1])
S5 = lambda *v: dict(zip(T, v))   # noqa: E731
n = go([(T[0], {'AAA': 0.2, 'BBB': 0.8}), (T[1], {'AAA': 0.1, 'BBB': 0.8})], {'AAA': {T0: 100, **S5(104, 104, 114.4, 114.4, 114.4)}, 'BBB': S5(*[100] * 5)})
ok('못 산 몫을 줄여도 남은 주문은 이어짐', abs(n[T[1]][2]['AAA'] - 0.1) < 0.001, n[T[1]][2])
n = go([(T[0], {'AAA': 0.2, 'BBB': 0.8}), (T[1], {'AAA': 0.3, 'BBB': 0.6, 'CCC': 0.1})], {'AAA': {T0: 100, **S5(104, 104, 104, 104, 104)}, 'BBB': S5(*[100] * 5), 'CCC': S5(*[100] * 5)})
ok('기다리던 종목과 새 종목을 추천 비중대로 삼', all(abs(n[T[1]][2][t] - w) < 0.002 for t, w in (('AAA', .3), ('BBB', .6), ('CCC', .1))), n[T[1]][2])
FIVE = dict.fromkeys(('AAA', 'BBB', 'CCC', 'DDD', 'EEE'), 0.2)
n = go([(T[0], FIVE), (T[2], {**{t: .2 for t in FIVE if t != 'AAA'}, 'FFF': .2})], {'AAA': S5(100, 200, 200, 200, 200), **{t: S5(*[100] * 5) for t in ('BBB', 'CCC', 'DDD', 'EEE', 'FFF')}})
ok('새로 담는 종목은 그때 가치의 추천 비중까지만, 남는 돈은 모자란 종목으로', all(abs(n[T[2]][2][t] - 0.2) < 0.002 for t in ('BBB', 'FFF')) and n[T[2]][2][A.CASH] < 0.002, n[T[2]][2])
ok('바로 앞 거래일 종가를 모르면 체결을 정하지 않음', A.walk([(T[1], {'AAA': 1.0})], [T0] + T, {'AAA': {T[1]: 120, T0: 100}}, {'AAA': {T[1]: 120, T0: 100}}, flat) == {})
n = go([(T[0], FIVE), (T[2], {'BBB': .1, 'CCC': .2, 'DDD': .2, 'EEE': .2}, True)], {**{t: S5(100, 50, 50, 50, 50) for t in ('AAA', 'BBB')}, **{t: S5(*[100] * 5) for t in ('CCC', 'DDD', 'EEE')}})
ok('대세 하락의 현금 30%는 채점에서도 30%', abs(n[T[2]][2][A.CASH] - 0.3) < 0.001, n[T[2]][2])
v, by = A.chain([(0.1, {'x': 0.06, 'y': 0.04}), (-0.05, {'x': -0.05})])
ok('몫을 더하면 전체 수익률', abs(sum(by.values()) - (v[-1] - 100)) < 1e-9)
ok('가장 깊은 하락', abs(A.drop([100, 120, 90, 130]) + 25) < 1e-9)

# 현금 30% 신호
D260 = us_days('2025-10-01', 300)
up = [(d, 100 + i * .1) for i, d in enumerate(D260[:260])]
ok('오르는 시장에서는 꺼짐', A.risk_off(A.averages(up)) == [])
ok('거래일 하나가 빠지면 200일선을 셈하지 않음', set(A.averages(up[:220])) == {d for d, _ in up[199:220]} and not set(A.averages(up[:100] + up[101:220])))
sat = up[:215] + [('2026-08-08', 3000.0)] + up[215:260]
ok('장이 쉰 날의 줄이 끼면 셈하지 않음', dt.date(2026, 8, 8).weekday() == 5 and '2026-08-08' not in A.averages(sorted(sat)) and not [d for d in A.averages(sorted(sat)) if d > '2026-08-08'])
zero = [(up[0][0], 0.0)] + up[1:230]
ok('맨 앞의 틀린 값도 그 값이 든 200일을 버림', min(A.averages(zero)) == up[200][0])
dn = up + [(d, 90 - i * .5) for i, d in enumerate(D260[260:])]
sw = A.risk_off(A.averages(dn))
ok('두 주 연속 아래면 켜짐', len(sw) == 1 and sw[0][1] is True, sw)
Wk = lambda *d: {x: (90, 95, 100) for x in d}   # noqa: E731
ok('가운데 주가 빠지면 두 주 연속으로 세지 않고 모름', A.risk_off(Wk('2027-01-08', '2027-01-22')) == [] and not A.risk_known(Wk('2027-01-08', '2027-01-22')) and len(A.risk_off(Wk('2027-01-08', '2027-01-15'))) == 1)

# 판정
V = lambda n, ahead=20.0, wide=3.0, dd=(-5, -9), known=True, slack=0.0, same=False: A.verdict(n, ahead, wide, {'rec': dd[0], 'mine': dd[1]}, known, slack, same)[0]   # noqa: E731
ok('석 달 전에는 모름', V(62) == '모름')
ok('석 달 뒤에는 앞섬까지만', V(63) == '추천이 앞섬')
ok('일 년 뒤에야 나음', V(252) == '추천이 나음')
ok('내가 이기면 그렇게 말함', V(252, -20.0, dd=(-9, -5)) == '내가 나음')
ok('우연의 폭 안이면 비슷함', V(252, wide=25) == '비슷함')
ok('조금이라도 더 깊이 떨어졌으면 나음이라 하지 않음', V(252, dd=(-10.9, -10.0)) == '추천이 앞섬')
ok('현금을 모르면 앞뒤를 말하지 않음', V(252, known=False) == '모름')
ok('판 값을 몰라 뒤집힐 수 있으면 모름', V(252, 5.0, slack=20.0) == '모름' and V(252, 3.0, 2.0, slack=2.0) == '모름' and V(252, 1.0, 3.0, slack=0.5) == '비슷함')
import math  # noqa: E402
sway = [100.0]
for i in range(252):
    sway.append(sway[-1] * math.exp(0.011 if i % 2 == 0 else -0.009))
up2 = [100 * 2 ** (i / 252) for i in range(253)]
two = [x * y / 100 for x, y in zip(sway, up2)]
ok('시장이 두 배가 되어도 앞선 크기와 폭이 같음', abs(A.lead(sway, [100.0] * 253) - A.lead(two, up2)) < 1e-6 and abs(A.band(sway, [100.0] * 253) - A.band(two, up2)) < 1e-6)
ok('날마다 같은 작은 차이에도 폭은 0이 아님', A.band([100 * 1.0001 ** i for i in range(253)], [100.0] * 253) == A.BAND_MIN)
hug = [100.0]
for i in range(252):
    hug.append(hug[-1] * math.exp(0.01 if i // 10 % 2 == 0 else -0.01))
ok('차이가 여러 날 이어지면 폭이 넓어짐', A.band(hug, [100.0] * 253) > 1.5 * 196 * 0.01 * math.sqrt(252))

# 실제 계좌의 현금과 환율
CK = [('2027-01-05', '2027-01-04', True), ('2027-01-06', '2027-01-05', True), ('2027-01-07', '2027-01-06', True)]
FX = {'2027-01-04': 1000.0, '2027-01-05': 1000.0, '2027-01-06': 1100.0}
RW = lambda **k: {'base': [0, 0], 'flow': [0, 0], 'usd': [0, 0], 'pnl': [0, 0], 'lo': [0, 0], 'hi': [0, 0], 'by': {}, **k}   # noqa: E731
kst = lambda d, h=9: dt.datetime(2027, 1, d, h, tzinfo=B.KST)   # noqa: E731
g = A.real(RW(base=[100_000, 0], flow=[-100_000, 0], usd=[-100, 0]), [(kst(4), {'KRW': 0})], CK, FX)
ok('달러로 판 돈은 달러 현금으로 남아 환율을 따라감', abs(g[1]['r'] - 0.1) < 1e-9 and g[1]['known'], g)
g = A.real(RW(base=[100, 110], pnl=[10, 0], by={'AAA': [10, 0]}), [(kst(7), {'KRW': 900})], CK, FX)
ok('나중에 안 현금으로 앞을 안다고 하지 않음', [x['known'] for x in g] == [False, False])
g = A.real(RW(base=[100, 0], pnl=[10, 0], by={'AAA': [10, 0]}), [(kst(4), {'KRW': 900}), (kst(6), {'KRW': 0})], CK, dict.fromkeys(FX, 1.0))
ok('장 전에 뺐다면 달라졌을 만큼을 폭으로 셈', abs(g[0]['slack'] - math.log(1.1 / 1.01)) < 1e-9, g)
g = A.real(RW(base=[100_000, 0], flow=[-100_000, 0], lo=[-10_000, 0], hi=[10_000, 0]), [(kst(4), {'KRW': 900_000}), (kst(6), {'KRW': 100_000})], CK, dict.fromkeys(FX, 1.0))
ok('판 값도 뺀 돈도 모르면 판정하지 못할 만큼 넓힘', g[0]['slack'] >= 9)
g = A.real(RW(), [(kst(4), {'KRW': 100_000}), (kst(7), {'USD': 100 * 0.99, 'KRW': 0})], CK, {'2027-01-04': 1000.0, '2027-01-05': 1100.0, '2027-01-06': 1100.0})
ok('언제 환전했는지 모르면 그동안의 환율 차이를 폭에 넣음', g[1]['slack'] >= 0.099, g)
AG = [(kst(4), {'KRW': 100}), (kst(6), {'KRW': 100})]
g = A.real(RW(base=[0, 100], flow=[100, 0]), AG[:1], CK, dict.fromkeys(FX, 1.0), AG[1:])
ok('산 뒤에도 옛 현금이 그대로 적혀 있으면 확정하지 않음', g[0]['doubt'] is True or g[1]['doubt'] is True, g)
g = A.real(RW(base=[0, 100], flow=[100, 0], pnl=[0, 10], by={'AAA': [0, 10]}, blind=[True, False]), AG[:1], CK, dict.fromkeys(FX, 1.0))
ok('판 값도 가격 범위도 모르면 안다고 하지 않음', [x['known'] for x in g] == [False, True], g)
ok('근거의 모양이 다르면 안전자산으로 세지 않음', A.safe_why({'1': '근거 글'}, '1') == '' == A.safe_why('x', '1') and A.safe_why({'1': {'src': 'ㄱ'}}, '1') == 'ㄱ')
bk = {'id': 'a1', 'first': (kst(1), {'AAA': 1.0}), 'steps': []}
br = {'AAA': {'2027-01-04': {'c': 100, 'a': 50, 'lo': 100, 'hi': 100, 'o': 100}, '2027-01-05': {'c': 110, 'a': 55, 'lo': 110, 'hi': 110, 'o': 110}}}
one = dict.fromkeys(FX, 1.0)
g = A.real(A.D.account_rows(bk, [], [], br, CK[:2], one, raw=True)[0], [(kst(1), {'KRW': 100})], CK[:2], one)
ok('배당을 되돌린 주가로 현금 비중을 어그러뜨리지 않음', abs(g[0]['r'] - 0.05) < 1e-9, g)

A.sp500 = lambda: SP
# 처음부터 끝까지: 전액 현금 계좌가 추천대로 산 경우 → 같이 가는 중
L = tempfile.mkdtemp()
A.PLEDGE_H = 24 * 400      # 약정을 재는 일이 멈췄을 때는 위에서 봤음
B.write(L + '/wealth/turn/pledge_state.json', {'v': 2, 'at': '2026-12-01T00:00:00+09:00', 'rows': [], 'bad': []})


def wr(f, o):
    f = os.path.join(L, 'wealth', f)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'w') as h:
        h.write(o if isinstance(o, str) else json.dumps(o, ensure_ascii=False))


days = us_days('2026-12-01', 22)
bar = lambda c: {'c': float(c), 'a': float(c), 'o': float(c), 'lo': float(c), 'hi': float(c)}   # noqa: E731
BR = {'KRW=X': {d: bar(1000) for d in days}, 'SPY': {d: bar(100 + i * .1) for i, d in enumerate(days)}, 'AAA': {d: bar(10 * 1.01 ** i) for i, d in enumerate(days)}, 'BBB': {d: bar(20 * 0.995 ** i) for i, d in enumerate(days)},
      '^GSPC': {d: bar(5000 + i) for i, d in enumerate(us_days('2026-01-02', 251))}}
END = dt.datetime(2026, 12, 29, 16, 0, tzinfo=B.KST)
buy = '2026-12-14'


def world(trade, paid=1.0):
    """12/14 종가로 trade {티커: 원}만큼 산 계좌. 처음엔 원화 1천만 원."""
    c0 = 10_000_000
    held = {t: w / (BR[t][buy]['c'] * 1000) for t, w in trade.items()}
    left = c0 - sum(trade.values())
    wr('db/accounts.json', {'accounts': [{'id': 'a1'}]})
    wr('db/daily/2026-12-10.json', {'date': '2026-12-10', 'accounts': {'a1': {'holdings': [], 'cash': {'KRW': c0}, 'updated': '2026-12-10T09:00+09:00'}}})
    wr('db/changes.jsonl', json.dumps({'ts': '2026-12-15T08:00+09:00', 'account': 'a1', 'fp_after': 'x', 'diff': [{'ticker': t, 'before': 0, 'after': q} for t, q in held.items()]}))
    after = {'a1': {'holdings': [{'ticker': t, 'qty': q, 'avg': BR[t][buy]['c'] * paid, 'cur': 'USD'} for t, q in held.items()], 'cash': {'KRW': left}, 'updated': '2026-12-15T08:00+09:00'}}
    wr('db/daily/2026-12-15.json', {'date': '2026-12-15', 'accounts': after})
    wr('db/holdings.json', {'accounts': after})
    wr('db/fills.jsonl', '')
    wr('acct/purpose.json', {'accounts': {'a1': {'kind': 'us', 'line': '시험', 'items': []}}})
    j = J({'AAA': 50, 'BBB': 50})
    r = {'n': 1, 'id': 'a1-x', 'account': 'a1', 'logged': '2026-12-14T12:00:00+09:00', 'jid': 'a1/20261214-1200.json', 'market': 'US', 'buy_day': buy,
         'jsha': A.digest(j), 'rows': [{'t': 'AAA', 'w': 50}, {'t': 'BBB', 'w': 50}], 'cause': {'kind': '첫 추천', 'line': ''}, 'prev': ''}
    r['sha'] = A.sha(r)
    wr('acct/log.jsonl', json.dumps(r, ensure_ascii=False) + '\n')
    wr('judgments/' + r['jid'], j)
    wr('acct/judged/a1-x.json', j)
    return A.build(L, B.HUB, now=END, bars=BR)['accounts']['a1']


READ_, A.READ_D = A.READ_D, 99      # 아래 시험의 추천은 보름 전 것
x = world({'AAA': 5_000_000, 'BBB': 5_000_000})
q = x['perf']
ok('추천대로 사면 같이 가는 중', q['state'] == '같이 가는 중', (q['state'], q['rec'][-3:], q['mine'][-3:]))
ok('추천대로 산 실제 계좌도 같은 비용을 냄(판에 박은 듯 같은 성적)', abs(q['rec'][-1] - q['mine'][-1]) < 0.01, (q['rec'], q['mine']))
ok('칸은 미국 거래일', q['days'][0] == buy and q['days'] == [d for d in days if buy <= d < '2026-12-29'], q['days'])
want = 100 * 0.999 * (0.5 * BR['AAA'][q_d := max(d for d in days if d < '2026-12-29')]['c'] / BR['AAA'][buy]['c'] + 0.5 * BR['BBB'][q_d]['c'] / BR['BBB'][buy]['c'])
ok('추천의 수익률이 손으로 센 값과 같음', abs(q['rec'][-1] - want) < 0.01, (q['rec'][-1], want))
x = world({'AAA': 2_000_000})
q = x['perf']
ok('덜 사면 현금까지 넣어 셈', abs(q['mine'][-1] - 100 * (0.8 + 0.2 * 0.999 * BR['AAA'][q_d]['c'] / BR['AAA'][buy]['c'])) < 0.05, q['mine'][-1])
ok('종목별 몫의 합 = 추천과 실제의 차이', abs(sum(y['diff'] for y in q['by']) - (q['rec'][-1] - q['mine'][-1])) < 0.05, (q['by'], q['rec'][-1], q['mine'][-1]))
ok('기록이 짧으면 앞뒤를 말하지 않음', q['state'] == '기록 짧음' and q['ahead'] == '모름', (q['state'], q['n'], q['rec'], q['mine']))
ok('처음 그대로 두었다면(전액 현금)은 제자리', set(q['keep']) == {100.0}, q['keep'])
ok('지금 비중과의 차이', next(y for y in x['gap']['rows'] if y['t'] == 'BBB')['diff'] == -50.0)
ok('다르게 든 기간이 나옴', {(y['t'], y['side'], y['to']) for y in q['apart']} == {('AAA', '덜 담음', None), ('BBB', '덜 담음', None), (A.CASH, '더 담음', None)}, q['apart'])
ok('종가에 샀으면 산 값의 차이는 0', q['fill'] == {'day1': 0.0, 'after': 0.0}, q.get('fill'))
q2 = world({'AAA': 2_000_000}, 1.01)['perf']
ok('종가보다 1% 비싸게 산 것은 따로 적고 내 수익률은 그대로', abs(q2['fill']['day1'] + 1.0) < 0.03 and q2['mine'] == q['mine'], q2['fill'])
wr('acct/purpose.json', {'accounts': {a: {'kind': 'us', 'line': '시험', 'items': [{'k': 'years', 'label': '기간', 'v': '10년', 'asked': False}]} for a in ('a1', 'a2')}})
wr('acct/answers.jsonl', json.dumps({'id': 'x1', 'at': '2026-12-25T09:00+09:00', 'k': 'years', 'v': '20년', 'text': '20년', 'accounts': ['a1', 'a2']}, ensure_ascii=False))
ok('한 번의 답이 여러 계좌에 들어가고 한 번만 반영', A.take_answers(L) == A.take_answers(L) and len(B.load(A.pj(L, 'purpose.json'))['answered']) == 1 and all(x['items'][0]['v'] == '20년' and x['items'][0]['asked'] for x in B.load(A.pj(L, 'purpose.json'))['accounts'].values()))

# 잠정: 비중과 이유는 보이고 매수 안내는 닫힘. 확정한 새 줄이 들어오면 열림
def line_(n, i, j, prev, when, **k):
    r = {'n': n, 'id': f'a1-{i}', 'account': 'a1', 'logged': when, 'jid': f'a1/{i}.json', 'market': 'US', 'buy_day': '2026-12-28', 'jsha': A.digest(j), 'rows': [{'t': 'AAA', 'w': 50}, {'t': 'BBB', 'w': 50}], 'cause': {'kind': '정기 회의', 'line': 'ㄱ'}, 'prev': prev, **k}
    r['sha'] = A.sha(r)
    wr(f'acct/judged/a1-{i}.json', j)
    return r


keep_ = {n: open(os.path.join(L, 'wealth/acct', n)).read() for n in ('log.jsonl',)}
old_ = json.loads(keep_['log.jsonl'].splitlines()[0])
jp_ = J({'AAA': 50, 'BBB': 50}, buy='2026-12-28', pending='네온', headline='잠정의 이유')
p_ = line_(2, 'p', jp_, old_['sha'], '2026-12-26T14:00:00+09:00', pending='네온')
f_ = line_(3, 'f', J({'AAA': 50, 'BBB': 50}, buy='2026-12-28', headline='확정의 이유'), p_['sha'], '2026-12-27T10:00:00+09:00')
put_ = lambda *r: wr('acct/log.jsonl', ''.join(json.dumps(y, ensure_ascii=False) + '\n' for y in r))      # noqa: E731
SAT, SUN = dt.datetime(2026, 12, 26, 15, tzinfo=B.KST), dt.datetime(2026, 12, 27, 11, tzinfo=B.KST)
put_(old_, p_)
v = A.build(L, B.HUB, now=SAT, bars=BR)['accounts']['a1']
ok('잠정은 비중과 이유를 보이고 매수 안내는 닫음', v['rec']['state'] == '잠정' and v['rec']['stop'] is True and v['rec']['headline'] == '잠정의 이유' and v['rec']['pitch'] and v['rec']['why']['tickers'] and v['rec']['order_day'] is None and v['rec']['since'] is None and '12월 28일' in v['rec']['stop_why'], v['rec'])
ok('잠정은 산 것으로 세지 않음', A.bought([old_, p_], END)['id'] == 'a1-x' and [y['id'] for y in A.effective([old_, p_, f_])] == ['a1-x', 'a1-f'] and A.effective([p_]) == [])
LATE = dt.datetime(2026, 12, 29, 1, tzinfo=B.KST)
v = A.build(L, B.HUB, now=LATE, bars=BR)['accounts']['a1']['rec']
ok('그날 장에 늦은 잠정은 그날 안내가 열린다고 말하지 않음', v['state'] == '잠정' and v['stop'] and '사지 않습니다' in v['stop_why'], v['stop_why'])
only1_ = J({'AAA': 50, 'BBB': 50}, buy='2026-12-28', council=only_)
put_(old_, line_(2, 'q', only1_, old_['sha'], '2026-12-26T14:00:00+09:00'))
v = A.build(L, B.HUB, now=SAT, bars=BR)['accounts']['a1']['rec']
ok('검사가 생기기 전에 네온 없이 기록된 추천도 안내하지 않음', v['state'] == '보류' and v['stop'] and not v['headline'] and '세 자리' in v['stop_why'], v)
put_(old_, line_(2, 'q', jp_, old_['sha'], '2026-12-26T14:00:00+09:00'))
ok('기록과 판단의 잠정이 다르면 안내하지 않음', A.build(L, B.HUB, now=SAT, bars=BR)['accounts']['a1']['rec']['state'] == '보류')
put_(old_, p_)
v = A.build(L, B.HUB, now=END, bars=BR)['accounts']['a1']
ok('확정하지 못한 채 사는 날이 지나도 안내를 열지 않음', v['rec']['stop'] is True and v['rec']['order_day'] is None and '사지 않습니다' in v['rec']['stop_why'], v['rec'])
put_(old_)
A.READ_D = READ_
v = A.build(L, B.HUB, now=END, bars=BR)['accounts']['a1']['rec']
ok('열흘 넘게 다시 보지 않은 추천으로는 새로 사시라고 하지 않음', v['state'] == '보류' and v['stop'] and '다시 본 지' in v['stop_why'], v)
B.append_jsonl(A.pj(L, 'decisions.jsonl'), {'account': 'a1', 'at': '2026-12-26T10:00:00+09:00', 'result': '그대로', 'why': '다시 봄'})
v = A.build(L, B.HUB, now=END, bars=BR)['accounts']['a1']['rec']
ok('그대로 두기로 다시 봤으면 안내가 이어짐', v['state'] == '추천', v)
os.remove(A.pj(L, 'decisions.jsonl'))
A.READ_D = 99
w0_ = B.load(L + '/wealth/db/holdings.json')
P_ = B.load(A.pj(L, 'purpose.json'))
at_ = lambda: A.check_for(L, B.HUB, 'a1', P_, [old_], END, SP, '2026-12-29')      # noqa: E731
wr('db/holdings.json', {'accounts': {'a1': {'holdings': [{'ticker': 'AAA', 'qty': 3}]}}})
ok('가진 것이 있으면 앞 추천에 견줌', at_()['base']['id'] == 'a1-x' and at_()['sold'])
wr('db/holdings.json', {'accounts': {'a1': {'holdings': []}}})
ok('샀다가 다 파신 계좌는 비어 있어도 앞 추천을 산 것으로 봄', at_()['base']['id'] == 'a1-x' and at_()['sold'], at_()['base'])
c0_ = open(L + '/wealth/db/changes.jsonl').read()
wr('db/changes.jsonl', json.dumps({'ts': '2026-12-13T09:00+09:00', 'account': 'a1', 'fp_before': 'x', 'fp_after': ''}))
ok('기록한 뒤로 가진 것이 한 번도 없으면 앞 추천을 산 것으로 치지 않음', at_()['base'] is None and at_()['sold'] == {} and at_()['last']['id'] == 'a1-x', at_()['base'])
ok('사는 날 바로 뒤에는 장부가 늦을 수 있어 산 것으로 봄', A.unbought(L, 'a1', [old_], {}, dt.datetime(2026, 12, 18, 9, tzinfo=B.KST)) == [])
os.remove(L + '/wealth/db/changes.jsonl')
ok('보유 변화 기록을 못 읽으면 산 것으로 봄', at_()['base'])
wr('db/changes.jsonl', c0_)
n_ = [{'id': 'A', 'buy_day': '2026-12-01', 'market': 'US', 'rows': [{'t': 'AAA', 'w': 100}]}, {'id': 'B', 'buy_day': '2026-12-10', 'market': 'US', 'rows': [{'t': 'BBB', 'w': 100}], 'unbought': ['A']}]
ok('사지 않은 추천은 다음 추천을 산 뒤에도 되살아나지 않음', A.recent_trades(n_) == {'BBB': (1, '2026-12-10')} and A.bought(n_, END)['id'] == 'B' and len(A.effective(n_)) == 2)
ok('첫 추천이 잠정이면 확정이 첫 추천임', A.check_for(L, B.HUB, 'a1', P_, [p_], SUN, SP, '2026-12-28')['last'] is None)
wr('db/holdings.json', w0_)
put_(old_, p_, f_)
wr('acct/purpose.json', {'accounts': {'a1': {**P_['accounts']['a1'], 'watch': '지켜보기만 합니다'}}})
wr('acct/held.json', {'a1': {'jid': 'x', 'why': ['멈춘 이유']}})
v = A.build(L, B.HUB, now=SUN, bars=BR)['accounts']['a1']['rec']
A.sync(L, B.HUB, SUN)
ok('추천이 있던 계좌도 지켜보기로 하면 안내가 닫히고, 멈춘 이유가 남음', v['stop'] and v['watch'] and not v.get('order_day') and B.load(A.pj(L, 'held.json')).get('a1'), v)
os.remove(A.pj(L, 'held.json'))
wr('acct/purpose.json', P_)
v = A.build(L, B.HUB, now=SUN, bars=BR)['accounts']['a1']
ok('확정하면 그날의 매수 안내가 열림', v['rec']['state'] == '추천' and v['rec']['stop'] is False and v['rec']['order_day'] == '2026-12-28' and v['rec']['headline'] == '확정의 이유', v['rec'])
put_(line_(1, 'p', jp_, '', '2026-12-26T14:00:00+09:00', pending='네온'))
v = A.build(L, B.HUB, now=SAT, bars=BR)
ok('첫 추천이 잠정이어도 화면이 만들어짐', not v.get('wrong') and v['accounts']['a1']['perf']['start'] == '2026-12-28', v.get('wrong'))
ok('살 것이 있는 잠정은 매수 안내를 열 날을 말함', '매수 안내를 엽니다' in v['accounts']['a1']['rec']['stop_why'], v['accounts']['a1']['rec']['stop_why'])
js_ = J({'AAA': 50, 'BBB': 50}, buy='2026-12-28', pending='네온', headline='그대로 두는 이유', was={'AAA': 50, 'BBB': 50})
put_(line_(1, 's', js_, '', '2026-12-26T14:00:00+09:00', pending='네온'))
v = A.build(L, B.HUB, now=SAT, bars=BR)
ok('지금 비중 그대로인 잠정은 거래가 없다고 말함', '거래가 없습니다' in v['accounts']['a1']['rec']['stop_why'], v['accounts']['a1']['rec']['stop_why'])
wr('acct/log.jsonl', keep_['log.jsonl'])
v = A.build(L, B.HUB, now=END, bars={})
ok('시세가 없어도 화면 자료는 나옴', v['accounts']['a1']['gap']['rows'] == [] and v['accounts']['a1']['perf']['state'] == '시작 전')
wr('acct/log.jsonl', open(os.path.join(L, 'wealth/acct/log.jsonl')).read().replace('"w": 50', '"w": 40'))
v = A.build(L, B.HUB, now=END, bars=BR)
ok('기록이 고쳐지면 알리고 멈춤', v.get('broken') and v['accounts']['a1']['rec']['state'] == '준비 중')
world({'AAA': 2_000_000})
wr('judgments/a1/20261214-1200.json', {'headline': '나중에 고친 글'})
v = A.build(L, B.HUB, now=END, bars=BR)['accounts']['a1']['rec']
ok('판단 파일을 나중에 고쳐도 화면의 이유는 그대로', v['headline'] == '시험' and v['state'] == '추천' and not v['stop'], v['state'])
wr('acct/judged/a1-x.json', {'headline': '고친 글'})
v = A.build(L, B.HUB, now=END, bars=BR)['accounts']['a1']['rec']
ok('굳혀 둔 판단이 기록과 다르면 매수 안내를 멈춤', v['stop'] and v['state'] == '다시 보는 중')
world({'AAA': 2_000_000})
with open(os.path.join(L, 'wealth/acct/log.jsonl'), 'a') as h:
    h.write('{"n": 2, "id"')
v = A.build(L, B.HUB, now=END, bars=BR)
ok('마지막 줄이 반만 적혀도 모든 매수 안내를 멈춤', v.get('broken') and v['accounts']['a1']['rec']['stop'] and A.sync(L, B.HUB, NOW)[0] == [])

c = A.context(L, B.HUB, [], dt.datetime(2027, 1, 2, 9, tzinfo=B.KST), bars=BR)['cells']
ok('국내 장이 쉬는 날에도 미국 거래일은 한 칸', '2026-12-31' in [x[1] for x in c['US']] and '2026-12-31' not in [x[0] for x in c['KR']] and len({x[1] for x in c['US']}) == len(c['US']), c)

# 기록하기: 회의 밖의 판단은 하나씩 넣은 것만
world({'AAA': 2_000_000})
wr('acct/log.jsonl', '')
wr('acct/purpose.json', {'accounts': {a: {'kind': 'us', 'line': '시험', 'items': ITEMS} for a in ('a1', 'a2')}})
jj = {**J(W5), 'account': 'a1', 'at': '2026-12-14T11:00+09:00', 'fp': A.held_now(L, 'a1')[0]}
jj['council'] = [{**x, 'answered': '2026-12-14T10:00+09:00'} for x in jj['council']]
wr('judgments/a1/20261214-1300.json', jj)
new, held = A.sync(L, B.HUB, NOW)
ok('회의를 거치지 않은 판단은 기록하지 않음', new == [] and '회의를 거치지 않은 판단' in held['a1']['why'], held)
B.append_jsonl(A.pj(L, 'allow.jsonl'), {'jid': 'a1/20261214-1300.json', 'jsha': A.digest(jj)})
wr('judgments/a1/20261214-1300.json', {**jj, 'headline': '넣은 뒤에 고침'})
ok('넣은 뒤에 내용을 고치면 기록하지 않음', A.sync(L, B.HUB, NOW)[0] == [])
wr('judgments/a1/20261214-1300.json', jj)
def allowed(x, **k):
    B.append_jsonl(A.pj(L, 'allow.jsonl'), {'jid': 'a1/20261214-1300.json', 'jsha': A.digest(x), **k})
    wr('judgments/a1/20261214-1300.json', x)
    return A.sync(L, B.HUB, NOW, dry=True)


for name, word, x, k in (('다른 계좌의 판단은 넣어도 막힘', '다른 계좌', {**jj, 'account': 'a2'}, {}), ('판단한 때가 없으면 막힘', '판단한 때', {k: v for k, v in jj.items() if k != 'at'}, {}),
                         ('아직 오지 않은 때면 막힘', '판단한 때', {**jj, 'at': '2026-12-20T11:00+09:00'}, {}), ('사흘 지난 판단은 막힘', '사흘', {**jj, 'at': '2026-12-10T11:00+09:00'}, {}),
                         ('늦은 날을 고르면 이유가 있어야 함', '첫 장보다 늦은', {**jj, 'buy_day': '2026-12-17'}, {})):
    n_, h_ = allowed(x, **k)
    ok(name, n_ == [] and word in h_['a1']['why'][0], h_)
jw_ = {**jj, 'council': [x for x in jj['council'] if '네온' not in str(x.get('model'))], 'pending': '네온'}
n_, h_ = allowed(jw_)
ok('네온을 기다리는 판단은 allow 뒤 잠정으로 기록됨', len(n_) == 1 and n_[0]['pending'] == '네온', h_)
w_ = [{**n_[0], 'cut': '2026-12-14T10:30:00+09:00'}]
B.append_jsonl(A.pj(L, 'allow.jsonl'), {'jid': 'a1/x.json', 'jsha': A.digest(jj)})
se_ = lambda log: A.source_errors(L, 'a1', 'a1/x.json', jj, log, [], 'us', NOW)[0]      # noqa: E731
ok('잠정보다 먼저 받은 네온의 답으로는 확정하지 못함', '앞섬' in str(se_(w_)) and se_([{**w_[0], 'cut': '2026-12-14T09:30:00+09:00', 'logged': '2026-12-14T23:00:00+09:00'}]) == [], se_(w_))      # 기록이 한 시간 늦어도 정한 때보다 뒤의 답이면 됨
nx_ = next(c for c in jj['council'] if '네온' in str(c.get('model')))
two_ = {**jj, 'council': [c for c in jj['council'] if c is not nx_] + [{**nx_, 'answered': '2026-12-14T08:00:00+09:00'}, {**nx_, 'verdict': '이번에는 불참'}]}
B.append_jsonl(A.pj(L, 'allow.jsonl'), {'jid': 'a1/x.json', 'jsha': A.digest(two_)})
ok('앞서 받은 의견과 뒤에 온 불참을 섞어 확정하지 못함', '앞섬' in str(A.source_errors(L, 'a1', 'a1/x.json', two_, [{**w_[0], 'cut': '2026-12-14T09:30:00+09:00'}], [], 'us', NOW)[0]))
ok('이유를 적으면 늦은 날도 됨', len(allowed({**jj, 'buy_day': '2026-12-17'}, day_why='석스님이 그날 환전해 사신다고 하심')[0]) == 1)
wr('judgments/a1/20261214-1300.json', jj)
wr('judgments/a2/20261214-1300.json', '{"target": [')
w_ = B.load(L + '/wealth/db/holdings.json')
for x_, what_ in ((None, '파일이 없음'), ({'accounts': {'a1': {'cash': {}}}}, '보유 칸이 없음'), ({'accounts': {'a1': {'holdings': [{'ticker': 'AAA', 'qty': '두 주'}]}}}, '수량이 글자'),
                  *(({'accounts': {'a1': {'holdings': [{'ticker': 'AAA', 'qty': 10}, y_]}}}, f'이상한 줄 {y_}') for y_ in ({'ticker': 'AAA', 'qty': -3}, {'ticker': 'AAA', 'qty': -10}, {'ticker': 'BBB'}, {'ticker': 'BBB', 'qty': None}, {'ticker': 'BBB', 'qty': 'nan'}))):
    os.remove(L + '/wealth/db/holdings.json') if x_ is None else wr('db/holdings.json', x_)
    n_, h_ = A.sync(L, B.HUB, NOW)
    ok(f'보유를 모르면 추천을 기록하지 않음({what_})', n_ == [] and '읽지 못해 기록하지' in h_['a1']['why'][0] and not A.read_log(L)[0], h_)
for x_, w2_ in (([], {}), ([{'ticker': 'AAA', 'qty': '0'}, {'ticker': 'BBB', 'qty': '2'}], {'BBB': 2.0})):
    wr('db/holdings.json', {'accounts': {'a1': {'holdings': x_}}})
    ok(f'판단한 뒤 보유가 바뀌었으면 기록하지 않음 {w2_}', '지금 보유가 다름' in A.sync(L, B.HUB, NOW, dry=True)[1]['a1']['why'][0])
    ok(f'정한 때의 보유를 함께 적음 {w2_}', allowed({**jj, 'fp': A.held_now(L, 'a1')[0]})[0][0]['own'] == w2_)
wr('db/holdings.json', w_)
wr('judgments/a1/20261214-1300.json', jj)
hq_ = {'val': 1, 'state': '대기', 'when': 'now', 'found': '2026-12-14T10:00+09:00', 'sig': {'key': 'hold', 'vid': 'v1'}}
wr('acct/queue.json', {'items': {'a1|purpose': {**hq_, 'state': '끝'}, 'a2|purpose': {**hq_, 'state': '끝'}, 'a1|hold': hq_}})
ok('읽지 않은 보유 변화가 있으면 기록하지 않음', '읽지 않은 보유 변화' in str(A.sync(L, B.HUB, NOW, dry=True)[1]['a1']['why']), A.sync(L, B.HUB, NOW, dry=True))
ok('읽었다고 적으면 기록', len(allowed(jj, saw=[['hold', 'v1']])[0]) == 1)
os.remove(A.pj(L, 'queue.json'))
new, held = A.sync(L, B.HUB, NOW)
ok('깨진 파일은 그 계좌만 멈춤', [r['account'] for r in new] == ['a1'] and '읽지 못함' in held['a2']['why'][0] and new[0]['cut'].startswith('2026-12-14T11:00'), held)
ok('같은 판단을 두 번 기록하지 않음', A.sync(L, B.HUB, NOW)[0] == [] and len(A.read_log(L)[0]) == 1)
ja_ = {**jj, 'at': '2026-12-14T11:20+09:00', 'cause': {'kind': '정기 회의', 'line': '다시 보고 그대로 둠', 'num': '3', 'src': '시험'}}
wr('judgments/a1/20261214-1310.json', ja_)
ok('비중이 같은 판단은 저절로 기록하지 않음', A.sync(L, B.HUB, NOW, dry=True)[0] == [])
B.append_jsonl(A.pj(L, 'allow.jsonl'), {'jid': 'a1/20261214-1310.json', 'jsha': A.digest(ja_)})
ok('협의체가 그대로 두기로 해 넣으면 비중이 같아도 기록', len(A.sync(L, B.HUB, NOW, dry=True)[0]) == 1, A.sync(L, B.HUB, NOW, dry=True))
aa_ = {**ja_, 'alt': [{'on': '2026-12-18', 'test': 'below200', 'k': 0.7}]}
wr('judgments/a1/20261214-1310.json', aa_)
B.append_jsonl(A.pj(L, 'allow.jsonl'), {'jid': 'a1/20261214-1310.json', 'jsha': A.digest(aa_)})
ok('줄어든 뒤 같은 원안과 조건을 다시 넣어도 100%로 돌아가지 않음(조건은 첫 추천에만)', A.sync(L, B.HUB, NOW, dry=True)[0] == [] and '첫 추천에만' in str(A.sync(L, B.HUB, NOW, dry=True)[1]['a1']['why']))
os.remove(L + '/wealth/judgments/a1/20261214-1310.json')
# 가진 종목에 대한 조언
REV = {'verdict': '반도체에 쏠려 있습니다', 'body': '세 종목이 같은 때에 오르내립니다', 'good': [{'t': '이익이 빠르게 늠', 'on': ['AAA']}], 'weak': [{'t': '한 산업에 몰림'}], 'caution': [{'t': '실적 발표'}], 'check': [], 'do': [{'t': '새 돈은 다른 산업에'}]}
ok('조언의 모양', A.advice_errors(REV) == [] and A.advice_errors({**REV, 'weak': []}) and A.advice_errors({**REV, 'do': ['글']}) and A.advice_errors(None))
hold = lambda q: wr('db/holdings.json', {'accounts': {'a1': {'holdings': [{'ticker': 'AAA', 'qty': q}]}}})   # noqa: E731
H9 = tempfile.mkdtemp()
fact = lambda *f: B.write(H9 + '/core/share/facts.json', {'facts': list(f)})   # noqa: E731
mine_ = []
adv = lambda d=15, **k: A.advice(L, H9, 'a1', k.pop('kept', []), dt.datetime(2026, 12, d, 12, 0, tzinfo=B.KST), mine_, **k)   # noqa: E731
fact()
hold(0)
ok('현금뿐이면 조언이 없음', adv() == {'state': '없음'}, adv())
hold(3)
ok('조언이 아직 없음', adv() == {'state': '아직'}, adv())
rj = {**jj, 'at': '2026-12-14T11:30+09:00', 'review': REV, 'fp': A.held_now(L, 'a1')[0]}
wr('judgments/a1/20261214-1330.json', rj)
ok('추천으로 기록되지 않은 판단의 조언은 싣지 않음', adv() == {'state': '아직'})
rr = {'n': 1, 'id': 'zz', 'jid': 'a1/20261214-1330.json', 'jsha': A.digest(rj), 'logged': '2026-12-14T11:40:00+09:00'}
wr('acct/judged/zz.json', {**rj, 'headline': '고침'})
mine_.append(rr)
ok('기록과 다른 사본의 조언도 싣지 않음', adv() == {'state': '아직'})
wr('acct/judged/zz.json', rj)
ok('보유가 같으면 조언을 보이되 사람이 쓴 권고안은 보내지 않음', adv()['stale'] is False and adv()['do'] == [] and adv()['weak'] == REV['weak'], adv())
mine_.append({'n': 2, 'id': 'yy', 'jid': 'a1/20261214-1500.json', 'jsha': 'x', 'logged': rr['logged']})
ok('같은 초에 새 추천이 나와도 앞 조언은 낡음', adv()['stale'] and '새로 정해' in adv()['why'][0])
mine_.pop()
k_ = [{'account': 'a1', 'rec_n': 1, 'at': '2026-12-14T21:00:00+09:00', 'review': {**REV, 'fp': rj['fp'], 'seen': '2026-12-14T19:00:00+09:00'}}]
fact({'kind': 'earn', 'on': 'AAA', 'state': '발표됨', 'in_at': '2026-12-14T20:00+09:00'})
ok('회의가 자료를 본 뒤에 나온 실적은 못 본 것으로 침', '실적' in adv(kept=k_)['why'][0])
fact()
ok('열흘이 지나면 낡음', adv(26)['stale'])
aft_ = {**rj, 'review_after': {**REV, 'verdict': '산 뒤의 총평'}}
wr('acct/judged/zz.json', aft_)
rr['jsha'] = A.digest(aft_)
hold(5)
ok('추천대로 다 사면 미리 적어 둔 총평이 바로 새 보유 기준으로 보임', adv(done=True)['verdict'] == '산 뒤의 총평' and not adv(done=True)['stale'], adv(done=True))
r_ = {'id': 'r1', 'market': 'US', 'buy_day': '2026-12-11'}
g_ = lambda *v: {'cash': 1, 'rows': [{'t': t, 'now': n, 'diff': d} for t, n, d in v]}   # noqa: E731
w_, t_ = {'AAA': .98, 'BBB': .02}, NOW
ok('작은 몫이라도 아직 안 산 종목이 있거나 추천 밖의 종목이 있으면 다 산 것이 아님', not A.all_bought(r_, w_, g_(('AAA', 100, 2), ('BBB', 0, -2)), 'f', None, t_) and not A.all_bought(r_, w_, g_(('AAA', 96, -2), ('BBB', 2, 0), ('CCC', 2, 2)), 'f', None, t_))
ok('다 산 뒤에는 주가만 움직여도 다 산 것, 수량이 바뀌면 다시 셈', A.all_bought(r_, w_, g_(('AAA', 98, 0), ('BBB', 2, 0)), 'f', None, t_) and A.all_bought(r_, w_, g_(('AAA', 90, -8), ('BBB', 10, 8)), 'f', ('r1', 'f'), t_) and not A.all_bought(r_, w_, g_(('AAA', 90, -8), ('BBB', 10, 8)), 'g', ('r1', 'f'), t_))
ok('추천과 다르면 앞 총평이 낡았다고 보임', adv()['verdict'] == REV['verdict'] and any('보유' in x for x in adv()['why']))
ok('산 뒤의 총평도 모양을 갖춰야 함', any('추천대로 산 뒤의' in x for x in errs(J(W5, review_after={**REV, 'weak': []}))))
hold(3)
far_ = {**rj, 'review': {**REV, 'seen': '2026-12-31T09:00:00+09:00'}}
wr('acct/judged/zz.json', far_)
rr['jsha'] = A.digest(far_)
fact({'kind': 'earn', 'on': 'AAA', 'state': '발표됨', 'in_at': '2026-12-14T20:00+09:00'})
ok('회의 밖 판단이 적은 본 때(seen)는 믿지 않음', '실적' in adv()['why'][0] and any('열흘' in y or '10일' in y for y in adv(26)['why']), adv(26))
wr('acct/judged/zz.json', rj)
rr['jsha'] = A.digest(rj)
ok('앞날에 봤다고 적힌 회의 기록은 낡은 것', adv(kept=[{**k_[0], 'review': {**k_[0]['review'], 'seen': '2026-12-31T09:00:00+09:00'}}])['stale'])
fact({'kind': 'earn', 'on': 'AAA', 'state': '발표됨', 'in_at': '2026-12-14T20:00+09:00'})
ok('담은 회사의 실적이 나오면 낡음', '실적' in adv()['why'][0])
fact({'kind': 'earn', 'on': 'BBB', 'state': '발표됨', 'in_at': '2026-12-14T20:00+09:00'})
ok('갖지 않은 회사의 실적은 상관없음', not adv()['stale'])
hold(4)
ok('추천을 정할 때의 보유를 적고, 장부를 못 읽으면 빈 것으로 적지 않음', A.own_qty(L, 'a1') == {'AAA': 4} and A.own_qty(L, '없는 계좌') is None and A.own_qty(L + '/없음', 'a1') is None, A.own_qty(L, 'a1'))
ok('보유가 바뀌면 낡음', adv()['stale'] and adv()['weak'] == REV['weak'])
B.write(A.pj(L, 'sv.json'), {'accounts': {'a1': {'rec': {}, 'advice': {'state': '있음', 'stale': False, 'why': [], 'do': REV['do']}}, 'a2': {'rec': {}, 'advice': {'state': '있음', 'why': 1, 'do': REV['do']}}, 'a3': 3}})
A.stop_view(A.pj(L, 'sv.json'), '고장', NOW)
x = B.load(A.pj(L, 'sv.json'))['accounts']['a1']['advice']
y = B.load(A.pj(L, 'sv.json'))['accounts']['a2']
ok('화면을 못 만들면 권고안도 멈추고, 앞 자료가 깨져 있어도 멈춤을 적음', x['stale'] and x['do'] == [] and x['why'] and y['rec']['stop'] and y['advice']['do'] == [])
os.remove(A.pj(L, 'sv.json'))
os.remove(A.pj(L, 'judged', 'zz.json'))
os.remove(os.path.join(L, 'wealth', 'judgments', 'a1', '20261214-1330.json'))
ALT = {'id': 'z', 'alt': [{'on': '2026-12-11', 'test': 'below200', 'k': 0.7}], 'rows': [{'t': 'AAA', 'w': 100}]}
ok('조건의 결과를 모르면 비중을 정하지 않음', A.weights(ALT, {}) is None)
A.settle_alts(L, [ALT], {'2026-12-11': (90, 95, 100)})
ok('조건의 결과는 한 번 적으면 뒤의 시세로 바뀌지 않음', A.weights(ALT, A.settle_alts(L, [ALT], {})) == {'AAA': 0.7} == A.weights(ALT, A.settle_alts(L, [ALT], {'2026-12-11': (110, 95, 100)})))
rows = [json.loads(x) for x in open(A.pj(L, 'alt.jsonl'))]
ok('조건의 결과는 지문으로 이어짐', A.read_alts(L, [ALT])[1] and not A.unsound(L, [ALT]))
for name, x in (('답만 고치면', {'hit': False}), ('종가를 고치면', {'close': 101})):
    wr('acct/alt.jsonl', json.dumps({**rows[0], **x}) + '\n')
    ok(f'조건의 결과에서 {name} 찾아냄', A.unsound(L, [ALT]) == ['alt.jsonl'] and A.settle_alts(L, [ALT], {'2026-12-11': (90, 95, 100)}) == {})
x = {**rows[0], 'hit': False}
wr('acct/alt.jsonl', json.dumps({**x, 'sha': A.sha(x)}) + '\n')
ok('지문까지 맞춰 고쳐도 숫자와 답이 어긋나면 찾아냄', not A.read_alts(L, [ALT])[1])
os.remove(A.pj(L, 'alt.jsonl'))
A.settle_alts(L, [ALT], {'2026-12-11': (90, 95, 100)}, dry=True)
ok('멈춤 칸이 켜지면 조건의 결과도 적지 않음', not os.path.exists(A.pj(L, 'alt.jsonl')))
R0 = {'rows': [{'t': 'AAA', 'w': 50}, {'t': 'BBB', 'w': 50}], 'alt': ALT['alt'], 'id': 'z'}
T2 = lambda *w, **k: {'target': [{'ticker': t, 'pct': x} for t, x in w], **k}   # noqa: E731
hit = {'z': {'hit': True}}
L2 = [{'n': i + 1, 'id': str(i), 'account': 'a1', 'market': 'US', 'buy_day': d, 'rows': [{'t': 'AAA', 'w': w}]} for i, (d, w) in enumerate((('2026-12-01', 10), ('2026-12-14', 20)))]
cb = lambda day: A.check_for(L, B.HUB, 'a1', {'accounts': {'a1': {'kind': 'us', 'items': ITEMS}}}, L2, NOW, SP, day)['base']['rows'][0]['w']   # noqa: E731
ok('오늘 밤 살 것도 내일 추천의 견줄 상대가 되고, 같은 날이면 대신함', cb('2026-12-15') == 20 and cb('2026-12-14') == 10)
ok('차례만 다른 것은 같은 추천', A.same_as(T2(('BBB', 50), ('AAA', 50), alt=ALT['alt']), R0, hit))
ok('줄어든 뒤에 원래 비중을 내면 다른 추천', not A.same_as(T2(('AAA', 50), ('BBB', 50)), R0, hit) and A.same_as(T2(('AAA', 35), ('BBB', 35)), R0, hit))
LG = [{**R0, 'n': 1, 'account': 'a1', 'market': 'US', 'buy_day': '2026-12-14', 'id': 'z'}]
A.read_alts, keep = (lambda L, log: (hit, True)), A.read_alts
c = A.check_for(L, B.HUB, 'a1', {'accounts': {'a1': {'kind': 'us', 'items': ITEMS}}}, LG, dt.datetime(2026, 12, 16, tzinfo=B.KST), SP)
ok('조건에 걸려 덜 산 것을 기준으로 절반을 셈', c['base']['rows'] == [{'t': 'AAA', 'w': 35.0}, {'t': 'BBB', 'w': 35.0}], c['base'])
A.read_alts = lambda L, log: ({}, True)
ok('조건의 결과를 모르면 바꾸지 못함', '아직 없어' in A.errors(J(W5), **A.check_for(L, B.HUB, 'a1', {'accounts': {'a1': {'kind': 'us', 'items': ITEMS}}}, LG, dt.datetime(2026, 12, 16, tzinfo=B.KST), SP))[0])
A.read_alts = keep
H = tempfile.mkdtemp()
ok('문 파일이 없으면 멈춘 것으로 봄', A.paused(H))
os.makedirs(H + '/core/wealth')
for t, want in (('{"open":false,"paused":tru', True), ('{"open": false}', True), ('{}', True), ('{"open": false, "paused": false}', False), ('{"open": false, "paused": "true"}', True)):
    with open(H + '/core/wealth/acct_gate.json', 'w') as h:
        h.write(t)
    ok(f'문 파일 {t}', A.paused(H) is want)
avg = lambda *v: [{'AAA': x} for x in v]   # noqa: E731
ok('같은 수량 변화가 두 번이고 값이 다르면 산 값을 모름', A.D.buy_price(avg((1, 100), (2, 100), (1, 100), (2, 110)), 'AAA', 1, 2) is None and A.D.buy_price(avg((1, 100), (2, 110)), 'AAA', 1, 2) == 120)
world({'AAA': 2_000_000})
for f, o in (('decisions.jsonl', '{"account": "a1", "held"'), ('held.json', '{'), ('queue.json', '[1,'), ('meet/x/ask.json', '{"key"'), ('queue.json', '{"items": [1]}'), ('queue.json', '{"items": {"a1|x": 1}}'), ('meet/x/applied.json', 'null'), ('held.json', '[]')):
    wr('acct/' + f, o)
    v = A.build(L, B.HUB, now=END, bars=BR)
    ok(f'깨진 {f}를 없는 것으로 치지 않음', v['accounts']['a1']['rec']['stop'] and v.get('broken') and A.sync(L, B.HUB, NOW)[0] == [])
    os.remove(A.pj(L, f))
ok('고치면 다시 나옴', not A.build(L, B.HUB, now=END, bars=BR)['accounts']['a1']['rec']['stop'])
SG = {'val': 1, 'found': 'x', 'sig': {'key': 'x', 'vid': 'v'}}
wr('acct/queue.json', {'items': {'a1|x': {**SG, 'state': '대기', 'when': 'now'}, 'a1|y': {'val': 1, 'found': 'x', 'state': '끝', 'when': 'now'}}})
v = A.build(L, B.HUB, now=END, bars=BR)['accounts']['a1']['rec']
ok('급한 소식이 기다리는 동안은 매수 안내를 멈춤', v['stop'] and v['state'] == '다시 보는 중')
wr('acct/queue.json', {'items': {'a1|x': {**SG, 'state': '대기', 'when': 'week'}}})
ok('토요일에 볼 소식은 안내를 멈추지 않음', not A.build(L, B.HUB, now=END, bars=BR)['accounts']['a1']['rec']['stop'])
wr('acct/purpose.json', {'accounts': {'a1': {'kind': 'us', 'items': [{'k': 'years', 'v': '1', 'asked': False}]}, 'a2': 'x'}})
v = A.build(L, B.HUB, now=END, bars=BR)
ok('목적 자료가 이상한 계좌만 멈추고 나머지는 나옴', v['accounts']['a2']['rec']['stop'] and v['wrong'] and v['accounts']['a1']['rec']['id'] == 'a1-x' and v['accounts']['a1']['rec']['unasked'][0] == 'years')
v = A.build(L, B.HUB, now=dt.datetime(2027, 1, 8, 9, tzinfo=B.KST), bars=BR)['accounts']['a1']
ok('시세가 멈추면 멈췄다고 말하고 지금 비중을 내지 않음', '멈춰' in v['perf']['cut'] and v['gap']['rows'] == [], v['perf'].get('cut'))
world({'AAA': 2_000_000})
wr('acct/purpose.json', {'accounts': {'a1': {'kind': 'us', 'items': ITEMS}}})
base = json.loads(open(A.pj(L, 'log.jsonl')).read())
lr = {**base, 'alt': [{'on': '2026-12-11', 'test': 'below200', 'k': 0.7}], 'cause': {'kind': '첫 추천', 'line': '글 속의\u2028줄 나눔'}}
wr('acct/log.jsonl', json.dumps({**lr, 'sha': A.sha(lr)}, ensure_ascii=False) + '\n')
ok('글 속의 다른 줄 나눔 글자에 기록이 끊기지 않음', A.read_log(L)[1])
G2 = {**BR, '^GSPC': {d: bar(300 - i * .5) for i, d in enumerate(us_days('2026-01-02', 251))}}
wr('acct/queue.json', '{"items"')
v = A.build(L, B.HUB, now=END, bars=G2)
ok('다른 파일이 깨져 있으면 조건의 결과도 적지 않음', v.get('broken') and not os.path.exists(A.pj(L, 'alt.jsonl')))
os.remove(A.pj(L, 'queue.json'))
v = A.build(L, B.HUB, now=END, bars=G2)['accounts']['a1']
ok('고치면 조건의 결과를 적고 줄인 비중을 보임', v['rec']['alt'][0]['state'] == '걸림' and v['rec']['rows'][0]['w'] == 35.0 and v['changes'][0]['moves'][0]['b'] == 35.0, v['rec'])
os.remove(A.pj(L, 'alt.jsonl'))
world({'AAA': 2_000_000})
if os.path.exists(A.pj(L, 'view.json')):
    os.remove(A.pj(L, 'view.json'))
hh = lambda h, m=0, d=14: dt.datetime(2026, 12, d, h, m, tzinfo=B.KST)   # noqa: E731
v = A.build(L, B.HUB, now=hh(23), bars=BR)
ok('여섯 시간 넘게 남았으면 보여 드림', not v['accounts']['a1']['rec']['stop'])
B.write(A.pj(L, 'view.json'), v)
ok('일찍 보여 드린 것은 장이 끝날 때까지 그대로', not A.build(L, B.HUB, now=hh(3, 0, 15), bars=BR)['accounts']['a1']['rec']['stop'])
os.remove(A.pj(L, 'view.json'))
v = A.build(L, B.HUB, now=hh(0, 30, 15), bars=BR)['accounts']['a1']['rec']
ok('늦게 나왔으면 그 장에는 사라고 하지 않음', v['stop'] and '여섯 시간' in v['stop_why'])
ok('그 장이 끝나면 다시 보여 드림', not A.build(L, B.HUB, now=hh(7, 0, 15), bars=BR)['accounts']['a1']['rec']['stop'])
v = A.build(L, B.HUB, now=hh(2, 0, 17), bars=BR)['accounts']['a1']['rec']
ok('사는 날이 지난 뒤에 풀려도 마감 네 시간 전이면 멈춤', v['stop'] and '여섯 시간' in v['stop_why'], v['stop_why'])
for x in ({'accounts': {'a1': None}}, {'accounts': {'a1': {'rec': {'id': 'a1-x', 'since': '어제'}}}}, [1]):
    B.write(A.pj(L, 'view.json'), x)
    ok('앞 화면 자료가 이상해도 새로 만듦', not A.build(L, B.HUB, now=hh(7, 0, 15), bars=BR)['accounts']['a1']['rec']['stop'])
os.remove(A.pj(L, 'view.json'))
for x in (set(), SP - {'AAA'}):
    A.sp500 = lambda: x
    ok('명단에서 추천 종목을 확인하지 못하면 멈춤', '담을 수 있는 범위' in A.build(L, B.HUB, now=hh(7, 0, 15), bars=BR)['accounts']['a1']['rec']['stop_why'])
A.sp500 = lambda: SP
late = lambda t, n=1: {**BR, t: {d: x for d, x in BR[t].items() if d < A.shift('2026-12-15', 'US', 1 - n)}}   # noqa: E731
at7 = lambda br, d=16, **k: A.build(L, B.HUB, now=hh(7, 0, d), bars=br, **k)['accounts']['a1']['rec']   # noqa: E731
ok('시세가 다 있으면 보여 드림', not at7(BR)['stop'])
m_, A.holdings_mark = A.holdings_mark, lambda L: ''
ok('보유 장부의 지문을 못 읽으면 그 계좌를 멈춤', at7(BR)['stop'])
i_ = iter(range(99))
A.holdings_mark = lambda L: str(next(i_))
ok('장부가 계속 바뀌면 멈춤', at7(BR)['stop'])
A.holdings_mark = m_
v = at7(BR)
ok('사는 날이 지났으면 지금 주문할 장의 날짜와 끝나는 때를 냄', (v['buy_day'], v['order_day'], v['order_close'][:16]) == ('2026-12-14', '2026-12-16', '2026-12-17T06:00'), v)
ok('장이 끝나자마자 종가가 없으면 멈춤', A.build(L, B.HUB, now=hh(6, 5, 16), bars=late('AAA'))['accounts']['a1']['rec']['stop'])
ok('담긴 종목의 새 종가가 없으면 멈춤', '추천 종목의 새 종가' in at7(late('AAA'))['stop_why'])
ok('지수의 새 종가가 없으면 멈춤', 'S&P 500의 새 종가' in at7(late('^GSPC'))['stop_why'])
v = A.build(L, B.HUB, now=hh(16), bars=BR)
B.write(A.pj(L, 'view.json'), v)
ok('아홉 시간 쉬었다 돌아오면 처음 보여 드리는 것으로 셈', '여섯 시간' in A.build(L, B.HUB, now=hh(1, 0, 15), bars=BR)['accounts']['a1']['rec']['stop_why'])
v = A.build(L, B.HUB, now=hh(23, 45).replace(microsecond=500000), bars=BR)
B.write(A.pj(L, 'view.json'), v)
ok('멈춘 화면의 때는 이어받지 않음', v['accounts']['a1']['rec']['since'] is None and A.build(L, B.HUB, now=hh(0, 45, 15), bars=BR)['accounts']['a1']['rec']['stop'])
B.write(A.pj(L, 'view.json'), A.build(L, B.HUB, now=hh(7, 0, 15), bars=BR))
A.stop_view(A.pj(L, 'view.json'), '고장', hh(8, 0, 15))
v = B.load(A.pj(L, 'view.json'))
ok('새 화면을 못 만들면 앞 화면을 멈춤', v['broken'] == '고장' and v['accounts']['a1']['rec']['stop'] and v['accounts']['a1']['rec']['rows'])
B.write(A.pj(L, 'view.json'), [1])
A.stop_view(A.pj(L, 'view.json'), '고장', hh(8, 0, 15))
ok('앞 화면을 못 읽어도 멈춘 화면을 적음', B.load(A.pj(L, 'view.json'))['broken'] == '고장')
os.remove(A.pj(L, 'view.json'))
for x in ({}, {'items': {}}, {'items': {'a1|x': SG}}):
    wr('acct/status.json', {'at': 'x', 'ran': True})
    wr('acct/queue.json', x)
    ok('신호 줄이 비워지면 멈춤', A.build(L, B.HUB, now=hh(7, 0, 15), bars=BR).get('broken'))
os.remove(A.pj(L, 'queue.json'))
wr('acct/status.json', {'at': 'x', 'ran': False})
ok('첫 실행이 다른 까닭으로 멈췄던 것은 줄이 없어진 것이 아님', not A.build(L, B.HUB, now=hh(7, 0, 15), bars=BR).get('broken'))
wr('acct/status.json', {'at': 'x'})
ok('돌기 시작한 뒤 신호 줄이 없어지면 멈춤', A.build(L, B.HUB, now=hh(7, 0, 15), bars=BR).get('broken'))
os.remove(A.pj(L, 'status.json'))
ok('첫 추천이어도 이미 가진 계좌면 전 비중과 견줌', A.moves(None, {'rows': [{'t': 'AAA', 'w': 22}, {'t': 'BBB', 'w': 78}], 'alt': []}, {}, {}, A.was_held_of({'was': {'AAA': 20, 'BBB': 78, 'CCC': 2}})) == [{'t': 'AAA', 'name': 'AAA', 'a': 20, 'b': 22}, {'t': 'CCC', 'name': 'CCC', 'a': 2, 'b': 0}])
ok('전 비중이 숫자가 아니면 쓰지 않음', A.was_held_of({'was': {'AAA': '20'}}) == A.was_held_of(None) == A.was_held_of({'was': [1]}) == {})
import subprocess  # noqa: E402
G = tempfile.mkdtemp()
os.makedirs(G + '/wealth/acct')
g = lambda *a: subprocess.run(['git', '-C', G, '-c', 'user.name=t', '-c', 'user.email=t@t', *a], check=True, capture_output=True)   # noqa: E731
with open(G + '/wealth/acct/log.jsonl', 'w') as h:
    h.writelines(json.dumps(r) + '\n' for r in log)
g('init'), g('add', '-A'), g('commit', '-m', 'x')
ok('마지막 줄을 지우면 찾아냄', A.rewound(G, log[:2]) and not A.rewound(G, log) and not A.rewound(G, log + [{'sha': 'y'}]))
with open(G + '/wealth/acct/goals.json', 'w') as h:
    h.write('{}')
VP, V0 = G + '/wealth/acct/view.json', {'made': '옛날', 'accounts': {'a1': {'rec': 1}}, 'goals': {'retire': {'reason': '모름'}}}
B.write(VP, V0, mode=0o644)
_gn, A.goals_now = A.goals_now, lambda L, c: {'retire': {'pool': 1}}
A.save_goals(G, G, VP, ctx={'x': 1})
A.goals_now = _gn
ok('목표만 새로 적고 추천 칸과 만든 때는 그대로', B.load(VP) == {**V0, 'goals': {'retire': {'pool': 1}}})
ok('화면 자료가 없으면 목표만으로 만들지 않음', A.save_goals(G, G, G + '/없음.json', ctx={'x': 1}) is None and not os.path.exists(G + '/없음.json'))
print(f'계좌별 추천 시험 {len(OKN)}개 통과')
