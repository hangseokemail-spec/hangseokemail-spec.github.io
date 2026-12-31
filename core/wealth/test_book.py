#!/usr/bin/env python3
"""자산관리사 2판 장부 길 시험 — 가짜 종목(AAA·BBB…)만, 임시 폴더에서.

  python3 core/wealth/test_book.py      # 모두 통과하면 '통과 N'
① 캡처(replace) → 거울·작업 줄 → 지문 바뀜 → 판단 요청(10분 미룸) → 일감 파일 ② 체결 문자(delta) 평균단가 이동평균·전량 매도 지움
③ 9종목째 경고 ④ 장부 옮기기(sync)·바뀐 기록·판단 읽기 ⑤ 하루 한 장(종가·배당) ⑥ 레이더 API를 띄워 쿠키 없이 401·쿠키로 GET/POST
⑦ 돈 계산 오차 — 소수 주식 1만 번 사고팔기가 Decimal 정답과 똑같은지
"""
import datetime as dt, hashlib, hmac, json, os, re, socket, subprocess, sys, tempfile, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import book as B  # noqa: E402

N = 0


def ok(cond, what):
    global N
    if not cond:
        raise SystemExit(f'실패: {what}')
    N += 1


def post(D, body):
    return B.apply_post(D, B.check_post(json.dumps(body).encode()))


def t_edit(tmp):
    D, L = (os.path.join(tmp, k) for k in ('edit-data', 'edit-ledger'))
    post(D, {'op': 'account', 'name': 'AAA'})
    post(D, {'op': 'account', 'name': 'BBB'})
    base = {'account': 'a1', 'kind': 'edit'}
    row = {'ticker': 'AAA', 'name': 'AAA', 'cur': 'USD'}
    v, w = {'qty': 2, 'avg': None}, {'qty': 3, 'avg': 1.23456}
    add = {**row, 'was': None, 'now': v}
    cash = {'cur': 'KRW', 'was': 0, 'now': 5}
    paths = B._paths(D)

    def edit(**kw):
        return post(D, {**base, **kw})['change']

    def reject(body, conflict=False):
        before = B._load(paths['mirror']), B._jsonl(paths['ops'])
        try:
            edit(**body)
        except B.Reject as e:
            ok(not conflict or str(e) == '다른 곳에서 먼저 바뀌었습니다. 새 값을 보고 다시 고쳐 주세요.', '충돌 안내')
            ok(before == (B._load(paths['mirror']), B._jsonl(paths['ops'])), '거절하면 거울과 작업 줄 불변')
            return
        ok(False, '잘못된 편집 거절')

    for bad in ({}, {**add, 'undo': 'a'}, {**add, 'cash': cash}, {**add, 'now': None},
                {**add, 'cur': 'EUR'}, {**add, 'eid': 'a'}, {**add, 'op': 'ack', 'id': 'a'},
                *({**add, 'now': x} for x in ({'qty': 1}, {**v, 'avg': 0}, {**v, 'qty': 0},
                                              {**v, 'qty': True}, {**v, 'avg': '2'}, {**v, 'qty': 1e-9})),
                *({'cash': {**cash, 'now': x}} for x in (None, -1, float('nan'), False))):
        reject(bad)
    first = edit(**add, source='capture')
    ok(first['source'] == 'edit' and first['edit']['after'] == v, '더하기와 출처')
    reject(add, True)
    edit(**{**add, 'ticker': 'BBB', 'name': 'BBB'})
    qty = edit(**row, was=v, now=w)
    ok(qty['diff'] == [{'ticker': 'AAA', 'before': 2, 'after': 3}], '수량 고침')
    reject({'undo': first['eid']}, True)
    reject({**row, 'was': v, 'now': None}, True)
    reject({**row, 'cur': 'KRW', 'was': w, 'now': None}, True)
    avg = edit(**{**row, 'name': 'BBB'}, was=w, now={**w, 'avg': 2})
    ok(not avg['diff'] and avg['edit']['before']['avg'] == 1.2346 and avg['edit']['name'] == 'AAA', '평단가 네 자리 비교와 이름 보존')
    reject({'undo': avg['eid'], 'account': 'a2'})
    undo = edit(undo=avg['eid'])
    ok(undo['undo_of'] == avg['eid'] and undo['edit']['after'] == avg['edit']['before'], '평단가 복원')
    reject({'undo': undo['eid']})
    reject({'undo': avg['eid']})
    removed = edit(**row, was=w, now=None)
    ok(removed['diff'][0]['after'] == 0, '빼기')
    edit(undo=removed['eid'])
    c = edit(cash=cash)
    ok(c['edit'] == {'cash': 'KRW', 'before': None, 'after': 5} and not c['diff'], '현금 없음과 0 비교')
    reject({'cash': cash}, True)
    edit(cash={'cur': 'USD', 'was': None, 'now': 4})
    edit(undo=c['eid'])
    mirror = B._load(paths['mirror'])
    a = mirror['holdings']['accounts']['a1']
    ok([r['ticker'] for r in a['holdings']] == ['AAA', 'BBB'] and a['cash'] == {'USD': 4}, '순서와 다른 통화 보존')
    ops = B._jsonl(paths['ops'])
    replay = B._empty_book()
    B._replay(replay, ops)
    ok(replay['holdings'] == mirror['holdings'] and replay['changes'] == mirror['changes'], '거울 다시 적용')
    B._replay(replay, ops[2:])
    ok(replay['holdings'] == mirror['holdings'] and replay['changes'] == mirror['changes'], '편집 일지 중복 재생')
    old = {**first, 'ts': (B.now() - dt.timedelta(days=8)).isoformat()}
    recent = B._recent_changes([{'kind': 'replace'}] * 61 + [undo, avg, old])
    ok(len(recent) == 63 and recent[-2:] == [undo, avg], '최근 60건 뒤에도 일주일 동안 편집과 되돌리기 유지')
    for op in ops:
        if op.get('kind') == 'edit':
            h = {}
            B.apply_op(h, op, op['at'])
            prev = json.dumps(h)
            B.apply_op(h, op, op['at'])
            ok(prev == json.dumps(h) and 'undo' not in op, '절대값 재적용')
    ok(B.sync(L, D)[0] == len(ops), '편집 동기화')
    db = B._db(L)
    ok(B._load(os.path.join(db, 'holdings.json')) == mirror['holdings'] and
       B._jsonl(os.path.join(db, 'changes.jsonl'))[::-1] == mirror['changes'], '장부와 거울 일치')
    day = B._load(B.daily(L, tmp)[0])['accounts']['a1']
    ok(day['cash_at'] == day['updated'] == ops[-1]['at'], '하루 한 장 현금 확인 시각')
    for side in ('buy', 'sell'):
        post(D, {'account': 'a1', 'kind': 'delta', 'trades': [{**row, 'side': side, 'qty': 1}]})
    reject({'undo': qty['eid']}, True)
    for kind in ('replace', 'delta'):
        h = {}
        op = {'account': 'a1', 'kind': kind, 'source': 'capture', 'rows': [], 'trades': []}
        B.apply_op(h, {**op, 'cash': {'USD': 4}}, '2026-12-01')
        B.apply_op(h, op, '2026-12-02')
        ok(h['accounts']['a1']['cash_at'] == '2026-12-01', '현금 없는 작업은 확인 시각 유지')


def t_rules(tmp):
    D = os.path.join(tmp, 'data')
    os.makedirs(D)
    try:
        post(D, {'account': 'a1', 'kind': 'replace', 'rows': []})
        ok(False, '없는 계좌 거절')
    except B.Reject:
        ok(True, '없는 계좌 거절')
    r = post(D, {'op': 'account', 'name': '가짜 계좌', 'cur': 'USD'})
    ok(r['account']['id'] == 'a1' and r['new'], '계좌 더하기 a1')
    ok(post(D, {'op': 'account', 'name': '가짜 계좌'})['new'] is False, '같은 이름이면 그 계좌')
    r = post(D, {'account': 'a1', 'kind': 'replace', 'source': 'capture', 'rows': [
        {'ticker': 'aaa', 'name': '가짜A', 'qty': 10, 'avg': 100, 'cur': 'USD'},
        {'ticker': 'BBB', 'name': '가짜B', 'qty': 5, 'avg': 50, 'cur': 'USD'},
        {'ticker': 'AAA', 'name': '가짜A', 'qty': 10, 'avg': 200, 'cur': 'USD'}], 'cash': {'USD': 12.5}})
    h = {x['ticker']: x for x in r['holdings']['holdings']}
    ok(r['changed'] and h['AAA']['qty'] == 20 and abs(h['AAA']['avg'] - 150) < 1e-9, '여러 장 같은 종목 합침·평균 가중')
    ok(r['holdings']['cash'] == {'USD': 12.5}, '현금 받음')
    req = os.path.join(D, 'wealth', 'in', 'judge_req', 'a1.json')
    ok(os.path.exists(req), '지문 바뀌면 판단 요청')
    hub = os.path.join(tmp, 'hub')
    ok(B.letters(D, hub) == [], '10분 안이면 일감 안 만듦')
    r2 = post(D, {'account': 'a1', 'kind': 'delta', 'source': 'message', 'note': '체결 문자', 'trades': [
        {'side': '매수', 'ticker': 'AAA', 'qty': 20, 'price': 250, 'cur': 'USD', 'date': '2026-12-10'},
        {'side': 'sell', 'ticker': 'BBB', 'qty': 5, 'price': 60, 'cur': 'USD'},
        {'side': 'sell', 'ticker': 'ZZZ', 'qty': 1, 'price': 1, 'cur': 'USD'}]})
    h = {x['ticker']: x for x in r2['holdings']['holdings']}
    ok(h['AAA']['qty'] == 40 and abs(h['AAA']['avg'] - 200) < 1e-9, f'이동평균 (150×20+250×20)/40=200 ({h["AAA"]})')
    ok('BBB' not in h, '전량 매도 → 지움')
    ok(any('ZZZ' in w for w in r2['warnings']), '안 가진 종목 매도 경고')
    ok(len(r2['change']['diff']) == 2, '바뀐 기록 전후 수량 2줄')
    j = json.load(open(req))
    ok(len(j['why']) == 2 and j['fp_before'] == '', '10분 안 두 번 → 요청 하나(까닭 둘)')
    rows = [{'ticker': f'T{i}', 'qty': 1, 'avg': 1, 'cur': 'KRW'} for i in range(9)]
    r3 = post(D, {'account': 'a1', 'kind': 'replace', 'rows': rows})
    ok(any('8종목' in w for w in r3['warnings']), '9종목째 경고(받기는 함)')
    ok(len(r3['holdings']['holdings']) == 9, '9종목 그대로 받음')
    for bad in ({'account': 'a1', 'kind': 'replace', 'rows': [{'ticker': 'A A', 'qty': 1}]},
                {'account': 'a1', 'kind': 'delta', 'trades': [{'side': 'hold', 'ticker': 'AAA', 'qty': 1}]},
                {'account': 'x1', 'kind': 'replace', 'rows': []},
                {'account': 'a1', 'kind': 'replace', 'rows': [{'ticker': 'AAA', 'qty': -3}]}):
        try:
            B.check_post(json.dumps(bad).encode())
            ok(False, f'거절 {bad}')
        except B.Reject:
            ok(True, '모양 틀린 입력 거절')
    # 10분 지난 것처럼
    j = json.load(open(req))
    j['last'] = (B.now() - dt.timedelta(minutes=11)).isoformat(timespec='seconds')
    json.dump(j, open(req, 'w'))
    made = B.letters(D, hub)
    ok(len(made) == 1 and made[0].startswith('core/b/inbox/') and not os.path.exists(req), '10분 지나면 일감 하나')
    txt = open(os.path.join(hub, made[0]), encoding='utf-8').read()
    ok('AAA' not in txt and not re.search(r'\bT0\b', txt) and '가짜 계좌' not in txt and 'JUDGE.md' in txt, '일감에 종목·계좌 이름 없음')
    # 12/14 수신기 판정 3: 계좌 id(a1 같은 번호)는 일감 제목·본문에 들어가는 것이 의도(B가 장부에서 그 계좌를 찾음) — 이름·종목·지문만 금지
    ok('a1' in txt and not re.search(r'[0-9a-f]{12,}', txt), '일감엔 계좌 id만(지문·이름 없음)')
    return D


def t_sync(tmp, D):
    L = os.path.join(tmp, 'ledger')
    db = os.path.join(L, 'wealth', 'db')
    os.makedirs(os.path.join(L, 'wealth', 'judgments', 'a1'))
    os.makedirs(db)
    json.dump({'v': 1, 'accounts': []}, open(os.path.join(db, 'accounts.json'), 'w'))
    json.dump({'at': '2026-12-10T14:00+09:00', 'headline': '가짜 판단', 'verdict': '괜찮음', 'fp': 'x'},
              open(os.path.join(L, 'wealth', 'judgments', 'a1', '20261210-1400.json'), 'w'))
    json.dump({'at': '2026-12-09T14:00+09:00', 'headline': '옛 판단', 'verdict': '조심'},
              open(os.path.join(L, 'wealth', 'judgments', 'a1', '20261209-1400.json'), 'w'))
    json.dump({'triggers': [{'id': 't1', 'state': '발동', 'target': '가짜'}, {'id': 't2', 'state': '만료'}]}, open(os.path.join(L, 'wealth', 'triggers.json'), 'w'))
    ok(post(D, {'op': 'ack', 'id': 't1', 'what': 'trigger'})['ack'] == 't1', '봤음 받음')
    n, _ = B.sync(L, D)
    ok(n == 5 and B.read_book(D)['acks'].get('t1'), '봤음이 장부 acks.jsonl로')
    ok([t['id'] for t in B.read_book(D)['triggers']] == ['t1'], '만료 트리거는 거울에서 뺌')
    ok(n == 5, f'작업 5건(계좌 1 + 적용 3 + 봤음 1) 장부로 ({n})')
    hold = json.load(open(os.path.join(db, 'holdings.json')))
    ok(len(hold['accounts']['a1']['holdings']) == 9, '장부 보유 = 거울 보유')
    ok(len(B._jsonl(os.path.join(db, 'changes.jsonl'))) == 3, '바뀐 기록 3줄')
    ok(not os.path.exists(os.path.join(D, 'wealth', 'in', 'book_ops.jsonl')), '작업 줄 비움')
    b = B.read_book(D)
    ok(b['judgments']['a1']['latest']['headline'] == '가짜 판단' and len(b['judgments']['a1']['history']) == 1, '판단 최신 + 지난 머리')
    ok(b['pending_ops'] == 0 and b['synced_at'], '거울 다시 만듦')
    ok(B.sync(L, D)[0] == 0, '두 번째는 할 일 없음')
    t_sync_lost(tmp)
    return L


def t_sync_lost(tmp):
    """12/22 — 장부 올리기가 실패하거나 도중에 죽어도 화면 입력이 사라지지 않고, 두 번 더해지지도 않는다."""
    import shutil
    D, L = os.path.join(tmp, 'd2'), os.path.join(tmp, 'l2')
    os.makedirs(os.path.join(D, 'wealth', 'in')); os.makedirs(os.path.join(L, 'wealth', 'db'))
    json.dump({'v': 1, 'accounts': [{'id': 'a1', 'name': '가짜'}]}, open(os.path.join(L, 'wealth', 'db', 'accounts.json'), 'w'))
    json.dump({'v': 1, 'accounts': {}}, open(os.path.join(L, 'wealth', 'db', 'holdings.json'), 'w'))
    ops = B._paths(D)['ops']
    buy = lambda n: {'op': 'apply', 'account': 'a1', 'kind': 'delta', 'source': '시험', 'at': '2026-12-22T10:00:00', 'trades': [{'side': 'buy', 'ticker': 'AAA', 'name': 'A', 'qty': float(n), 'price': 10.0, 'cur': 'USD'}]}
    qty = lambda: sum(h['qty'] for h in (json.load(open(os.path.join(L, 'wealth', 'db', 'holdings.json')))['accounts'].get('a1') or {}).get('holdings') or [])
    remote = os.path.join(tmp, 'remote')
    shutil.copytree(L, remote)
    def fetch():
        shutil.rmtree(L); shutil.copytree(remote, L)
    B._append(ops, buy(3)); B.sync(L, D)
    ok(qty() == 3, f'처음 넣음 ({qty()})')
    fetch()                                   # 올리기 실패 → 다음 회차가 옛 장부를 받음
    B._append(ops, buy(2)); B.sync(L, D)
    ok(qty() == 5, f'올리기가 실패하면 다시 넣음 ({qty()})')
    shutil.rmtree(remote); shutil.copytree(L, remote); fetch()     # 이번엔 올라감
    B.sync(L, D)
    ok(qty() == 5 and not B._jsonl(ops + '.applied'), f'올라간 작업은 두 번 더하지 않음 ({qty()})')
    B._append(ops, buy(1)); os.replace(ops, ops + '.take-20261222100000-1')     # 옮긴 직후 죽음
    B.sync(L, D)
    ok(qty() == 6, f'옮기다 죽은 줄도 넣음 ({qty()})')
    B._append(ops, {'op': 'apply', 'account': 'a1', 'kind': 'delta', 'trades': [{'side': 'buy', 'ticker': 'AAA', 'qty': 'x'}]}); B.sync(L, D)
    ok(len(B._jsonl(ops + '.bad')) == 1 and os.path.exists(os.path.join(L, 'wealth', 'turn', 'alarm_book.json')), '못 넣은 작업은 남기고 경보')
    # 읽기가 한 번 실패 — 지우지 않고 다음 회차에 그대로 넣음(작업 줄·옮긴 줄·일지 셋 다)
    was, real = qty(), B.open if hasattr(B, 'open') else open
    for what in ('.take-', '.applied'):
        shutil.rmtree(remote); shutil.copytree(L, remote)
        B._append(ops, buy(1))
        if what == '.applied':
            B.sync(L, D); fetch()                                  # 일지에만 남은 상태(올리기 실패)
        def boom(p, *a, _w=what, **k):
            if _w in str(p) and (a[0] if a else k.get('mode', 'r')).startswith('r'):
                raise OSError('시험')
            return real(p, *a, **k)
        B.open = boom
        try:
            n = B.sync(L, D)[0]
        finally:
            B.open = real
        ok(n == 0 and qty() == was, '못 읽은 회차는 쉼')
        B.sync(L, D); was += 1
        ok(qty() == was, f'다음 회차에 그대로 넣음 {what} ({qty()} / {was})')
    with open(ops, 'a') as f_:
        f_.write('{깨진 줄\n')
    B._append(ops, buy(1)); B.sync(L, D)
    ok(qty() == was + 1 and any('깨진 줄' in str(z.get('raw')) for z in B._jsonl(ops + '.bad')), '깨진 줄은 남기고 멀쩡한 줄은 넣음')
    jobs = {j['name']: j for j in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runner', 'jobs.json'), encoding='utf-8'))['jobs']}
    want = {'wealth/db', 'wealth/qa', 'wealth/acks.jsonl', 'wealth/actions.jsonl', 'wealth/alerts.jsonl', 'wealth/turn/alarm_book.json', 'wealth/acct/answers.jsonl', 'wealth/acct/fills.jsonl'}
    ok(want <= set(jobs['wealth-book']['commit']['paths']), '장부가 쓰는 파일이 모두 올리는 경로에 있음')


def t_acct(tmp):
    """12/24 새 화면 — 목적의 답·주문 진행·남은 현금만 바꾸기. 숫자와 종목은 모두 지어낸 것."""
    import acct as AC
    D, L = os.path.join(tmp, 'd3'), os.path.join(tmp, 'l3')
    os.makedirs(os.path.join(D, 'wealth', 'in')); os.makedirs(os.path.join(L, 'wealth', 'db')); os.makedirs(os.path.join(L, 'wealth', 'acct'))
    dump = lambda o, *p: json.dump(o, open(os.path.join(L, 'wealth', *p), 'w'), ensure_ascii=False)
    dump({'v': 1, 'accounts': [{'id': 'a1', 'name': '가짜1'}, {'id': 'a2', 'name': '가짜2'}]}, 'db', 'accounts.json')
    row = {'ticker': 'AAA', 'name': 'A', 'qty': 3, 'avg': 10.0, 'cur': 'USD'}
    dump({'v': 1, 'accounts': {'a1': {'holdings': [row], 'cash': {'KRW': 700, 'USD': 5}, 'fp': B.fp_of([row]), 'updated': None, 'source': None}}}, 'db', 'holdings.json')
    item = lambda: {'k': 'years', 'label': '기간', 'v': '', 'src': {}, 'asked': False}
    dump({'accounts': {'a1': {'items': [item()]}, 'a2': {'items': [item()]}}}, 'acct', 'purpose.json')
    B.sync(L, D)
    P = lambda b: B.apply_post(D, B.check_post(json.dumps(b)))
    r = P({'op': 'answer', 'k': 'years', 'v': ' 15년  뒤 ', 'text': '15', 'accounts': ['a2', 'a1', 'a1']})
    ok(r['ok'] and r['answer']['v'] == '15년 뒤' and r['answer']['accounts'] == ['a1', 'a2'] and r['answer']['id'] and '+09:00' in r['answer']['at'], '답 하나에 id·시각·계좌가 붙음')
    ok(len(B.read_book(D)['answers']) == 1, '보낸 답이 거울에 바로 보임')
    B.sync(L, D); B.sync(L, D)
    ok([x['id'] for x in B._jsonl(os.path.join(L, 'wealth', 'acct', 'answers.jsonl'))] == [r['answer']['id']] and len(B.read_book(D)['answers']) == 1, '장부에 한 번만 적히고 거울에도 남음')
    ok(all(a['items'][0]['v'] == '15년 뒤' and a['items'][0]['asked'] for a in AC.take_answers(L)['accounts'].values()), '엔진이 두 계좌의 목적에 옮김')
    P({'op': 'answer', 'k': 'years', 'v': '20년 뒤', 'accounts': ['a1']}); B.sync(L, D)
    A = AC.take_answers(L)['accounts']
    ok(A['a1']['items'][0]['v'] == '20년 뒤' and A['a2']['items'][0]['v'] == '15년 뒤', '고친 답은 뒤의 것이 이기고 다른 계좌는 그대로')
    f = {'op': 'fill', 'account': 'a2', 'rec': 'a2-x', 'paid': True, 'done': {'AAA': 2}}
    P(f); r = P({**f, 'fx': True, 'done': {'AAA': 2, 'BBB': 0}}); B.sync(L, D)
    ok(r['fills']['a2']['done'] == {'AAA': 2, 'BBB': 0} and B.read_book(D)['fills']['a2']['fx'] and B.read_book(D)['holdings']['accounts'].get('a2') is None, '주문 진행은 마지막 것이 남고 보유는 바꾸지 않음')
    h0 = B.read_book(D)['holdings']['accounts']['a1']
    r = P({'account': 'a1', 'kind': 'delta', 'source': 'message', 'trades': [], 'cash': {'KRW': 0}})
    h = r['holdings']
    ok(h['holdings'] == h0['holdings'] and h['cash'] == {'KRW': 0, 'USD': 5} and not r['changed'], f'현금만 바꿈 — 주식은 그대로, 0도 0으로 ({h["cash"]})')
    ok(not os.path.exists(os.path.join(B._paths(D)['req'], 'a1.json')), '현금만 바뀌면 판단 요청 없음')
    B.sync(L, D)
    ok(json.load(open(os.path.join(L, 'wealth', 'db', 'holdings.json')))['accounts']['a1']['cash'] == {'KRW': 0, 'USD': 5}, '장부에도 현금 0이 0으로 남음')
    for bad in ({'op': 'answer', 'k': 'years', 'v': '', 'accounts': ['a1']}, {'op': 'answer', 'k': 'years', 'v': 'x' * 201, 'accounts': ['a1']}, {'op': 'answer', 'k': '../x', 'v': '1', 'accounts': ['a1']},
                {'op': 'answer', 'k': 'years', 'v': '1', 'accounts': []}, {'op': 'answer', 'k': 'years', 'v': '1', 'accounts': ['a9']}, {'op': 'fill', 'account': 'a1', 'rec': 'x', 'done': {'AAA': -1}},
                {'account': 'a1', 'kind': 'delta', 'trades': []}, {'account': 'a1', 'kind': 'delta', 'trades': [], 'cash': {}}, {'account': 'a1', 'kind': 'delta', 'trades': [], 'cash': {'USD': -1}}):
        try:
            P(bad); ok(False, f'거절해야 함 {bad}')
        except B.Reject:
            ok(True, '틀린 모양은 거절')


def t_daily(tmp, L):
    hub = os.path.join(tmp, 'hub')
    os.makedirs(os.path.join(hub, 'stock', 'data', 'px'), exist_ok=True)
    json.dump({'k': 'T0', 'd0': '2025-12-01', 'dd': [1, 1, 300], 'c': [10, 11, 12, 20], 'dv': [['2026-06-01', 0.5], ['2024-01-01', 9]]},
              open(os.path.join(hub, 'stock', 'data', 'px', 'T0.json'), 'w'))
    p, msg = B.daily(L, hub, '2026-12-10')
    d = json.load(open(p))
    r = d['accounts']['a1']['holdings'][0]
    ok(r['close'] == 20 and r['div_ttm_ps'] == 0.5 and r['div_even_ps'] == 0.5 and r['yield_pct'] == 2.5, f'종가·1년 배당·수익률 ({r})')
    ok('시세 없는 종목 8개' in msg, '없는 시세는 세기만')
    h = json.load(open(os.path.join(L, 'wealth', 'db', 'holdings.json')))['accounts']['a1']
    ok(h.get('updated') and d['accounts']['a1'].get('updated') == h['updated'], '하루 한 장에도 보유·현금을 넣은 때가 남음(산 뒤에 알려 주신 현금을 옛것으로 버리지 않게)')
    # 12/22 다13 — 실제 px 파일의 숫자 날짜·경계·미래·해마다 앞당겨지는 배당락일
    day = B.dt.date(2026, 12, 18)
    dv = lambda *x: round(B._div_1y([[d, a] for d, a in x], day), 6)   # noqa: E731
    ok(dv((20250320, 9), (20260320, 1), ('2026-06-18', 1)) == 2, '숫자·글자 날짜 섞여도 1년만')
    ok(dv((20251218, 9), (20261218, 1), (20261219, 9)) == 1, '365일 전 당일·기준일 뒤 배당은 빼고 기준일 당일은 넣음')
    ev = lambda *x: round(B._div_1y([[d, a] for d, a in x], day, even=True), 6)   # noqa: E731
    spy = ((20251219, 1.993), (20260320, 1.797), (20260618, 1.904), (20260918, 1.889), (20261218, 2.337))
    ok(dv(*spy) == 9.92 and ev(*spy) == 7.927, '1년 합은 실제 지급 다섯 번 모두, 고른 한 해치는 네 번(배당락일이 하루 앞당겨진 해)')
    mon = ((20251219, 1), *[(int(f'2026{m:02d}15'), 1) for m in range(1, 13)])
    ok(dv(*mon) == 13 and ev(*mon) == 12, '달마다 배당 — 1년 합 열세 번·고른 한 해치 열두 번')
    # 12/22 다13 두 번째(아스트라·dot) — 실제 지급건을 지우지 않는다
    ok(dv((20251218, 9), (20251219, 1), (20261218, 2), (20261219, 9)) == 3, '경계: 2025-12-18 제외·2025-12-19 포함·2026-12-18 포함·2026-12-19 제외')
    sp = ((20251222, 2), (20260320, 1), (20260618, 1), (20260918, 1), (20261218, 1))
    ok(dv(*sp) == 6 and ev(*sp) == 4, '특별배당 2 + 정기 1×4 → 1년 합 6(전엔 4)')
    ok(dv((20251224, 100), (20261215, 100)) == 200 and ev((20251224, 100), (20261215, 100)) == 100, '연 1회·356일 간격 → 1년 합은 둘 다, 고른 한 해치는 한 번')
    ok(dv((20260102, 1), (20261218, 1)) == 2 and dv((20251228, 1), (20260625, 1), (20261215, 1)) == 3, '350일 간격·횟수 바뀐 해도 1년 합은 그대로')
    wk = [(int((day - B.dt.timedelta(days=9 * i)).strftime('%Y%m%d')), 1) for i in range(41)]
    ok(dv(*wk[:40]) == 40 and dv(*wk) == 41, '40번·41번을 넘어갈 때 1년 합이 튀지 않음(전엔 39·40)')
    ok(B._ymd('2026-1-15') is None and B._ymd('26-12-18') is None and B._ymd(202612180) is None, '여덟 자리가 아닌 날짜는 못 읽음으로(전엔 2026-1-15 → 11월 5일)')
    ok(B._ymd(20261218) == day and B._ymd('2026-12-18T09:00') == day and B._ymd('2026/12/18') == day and B._ymd(20261218.0) == day, '숫자·글자·시각 붙은 날짜')
    ok(dv((20251230, 1), (20260330, 1), (20260629, 1), (20260929, 1)) == 4, '이번 차례 배당 전이면 지난 네 번')
    ok(dv((20260230, 1), ('', 1)) == 0 and B._div_1y(None, day) == 0, '못 읽는 날짜·배당 없음')
    # 12/22 다13 세 번째(아스트라) — 풀 종가가 더 새것이면 배당 두 합계도 그 날짜 기준으로
    json.dump({'k': 'T1', 'd0': '2026-12-16', 'dd': [1], 'c': [10, 20], 'dv': [[20251219, 1.0], [20260618, 2.0], [20261218, 4.0]]},
              open(os.path.join(hub, 'stock', 'data', 'px', 'T1.json'), 'w'))
    pool = B._pool_close
    try:
        B._pool_close = lambda h, t: None
        ok(B._px(hub, 'T1') == ('2026-12-17', 20.0, 3.0, 3.0), 'px 파일만 — 12/17 기준 1년(2025-12-19·2026-06-18)')
        B._pool_close = lambda h, t: ('2026-12-21', 25.0, False)
        ok(B._px(hub, 'T1') == ('2026-12-21', 25.0, 6.0, 6.0), f'풀이 더 새것 — 12/21 기준 1년(2026-06-18·12-18), 전엔 옛 기준 3.0 ({B._px(hub, "T1")})')
        load, n = B._load, []
        try:   # 네 번째(아스트라) — 파일을 두 번 읽다 둘째만 실패하면 배당이 0이 되던 것: 한 번만 읽는다
            B._load = lambda p: (n.append(p), load(p) if len(n) == 1 else None)[1]
            ok(B._px(hub, 'T1') == ('2026-12-21', 25.0, 6.0, 6.0) and len(n) == 1, f'px 파일은 한 번만 읽음({len(n)}번)')
        finally:
            B._load = load
        B._pool_close = lambda h, t: ('2026-12-16', 25.0, False)
        ok(B._px(hub, 'T1') == ('2026-12-17', 20.0, 3.0, 3.0), '풀이 더 옛것이면 날짜·종가·배당 모두 px 파일 기준')
        B._pool_close = lambda h, t: ('2026-12-21', 25.0, False)
        ok(B._px(hub, 'NONE') == ('2026-12-21', 25.0, 0, 0), 'px 파일이 없으면 배당 0 그대로')
        B._pool_close = lambda h, t: ('2026-12-17', 25.0, False)
        ok(B._px(hub, 'T1') == ('2026-12-17', 20.0, 3.0, 3.0), '풀이 같은 날이면 px 파일 그대로')
    finally:
        B._pool_close = pool
    ok(B._px_file(hub, 'T1', 'x') == B._px_file(hub, 'T1'), '못 읽는 기준일은 파일 마지막 봉으로')


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


def req(url, data=None, cookie=None):
    h = {'content-type': 'application/json'}
    if cookie:
        h['Cookie'] = cookie
    r = urllib.request.Request(url, data=data, headers=h, method='POST' if data is not None else 'GET')
    try:
        with urllib.request.urlopen(r, timeout=10) as x:
            return x.status, json.loads(x.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or '{}')


def t_http(tmp):
    D, st = os.path.join(tmp, 'svc'), os.path.join(tmp, 'svc_state')
    os.makedirs(D)
    port = free_port()
    p = subprocess.Popen([sys.executable, os.path.join(HUB, 'core', 'radar', 'qa_api.py'), '--ledger', D, '--port', str(port), '--state', st, '--gate'],
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env={**os.environ, 'ANTHROPIC_API_KEY': ''})
    base = f'http://127.0.0.1:{port}/api'
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(base + '/radar/health', timeout=1)
                break
            except Exception:
                time.sleep(0.1)
        c, _ = req(base + '/wealth/book')
        ok(c == 401, f'쿠키 없이 GET book → 401 ({c})')
        c, _ = req(base + '/wealth/book', b'{}')
        ok(c == 401, f'쿠키 없이 POST book → 401 ({c})')
        exp = str(int(time.time()) + 3600)
        secret = open(os.path.join(st, 'cookie_secret')).read().strip().encode()
        ck = f'radar_auth={exp}.{hmac.new(secret, exp.encode(), hashlib.sha256).hexdigest()}'
        c, j = req(base + '/wealth/book', cookie=ck)
        ok(c == 200 and j['book']['holdings']['accounts'] == {}, '빈 장부 GET')
        c, j = req(base + '/wealth/book', json.dumps({'op': 'account', 'name': '가짜'}).encode(), cookie=ck)
        ok(c == 200 and j['account']['id'] == 'a1', '계좌 POST')
        c, j = req(base + '/wealth/book', json.dumps({'account': 'a1', 'kind': 'replace', 'rows': [{'ticker': 'AAA', 'qty': 3, 'avg': 1, 'cur': 'USD'}]}).encode(), cookie=ck)
        ok(c == 200 and j['changed'], '캡처 POST → 바뀜')
        c, j = req(base + '/wealth/book', json.dumps({'account': 'a1', 'kind': 'bogus'}).encode(), cookie=ck)
        ok(c == 400, '틀린 kind 400')
        c, j = req(base + '/wealth/book', cookie=ck)
        ok(c == 200 and j['book']['pending_ops'] == 2 and j['book']['changes'][0]['account'] == 'a1', '거울에 바로 보임')
    finally:
        p.terminate()
        p.wait(5)


def t_import(tmp):
    D = os.path.join(tmp, 'imp')
    os.makedirs(D)
    for nm in ('가짜 해외 (1)', '가짜 연금 A', '가짜 연금 B'):
        post(D, {'op': 'account', 'name': nm})
    rows = [{'ticker': 'AAA', 'qty': 2, 'avg': 1, 'cur': 'USD'}]
    r = post(D, {'op': 'import', 'name': '가짜해외', 'rows': rows})
    ok(r['how'] == 'replace' and r['account'] == 'a1', f'공백·괄호·번호 무시 같은 이름 → 교체 ({r["how"]})')
    r = post(D, {'op': 'import', 'name': '가짜 ISA', 'rows': [{'ticker': 'DDD', 'qty': 5, 'avg': 1, 'cur': 'KRW'}]})
    ok(r['how'] == 'new' and r['account'] == 'a4', '없으면 새 계좌')
    r = post(D, {'op': 'import', 'name': '가짜 연금', 'rows': rows})
    ok(r['how'] == 'review' and r['change'].get('needs_review'), '후보 둘 → 새 계좌 + 검토')
    rows2 = [{'ticker': 'BBB', 'qty': 7, 'avg': 2, 'cur': 'USD'}, {'ticker': 'CCC', 'qty': 1, 'avg': 3, 'cur': 'USD'}]
    r = post(D, {'op': 'import', 'name': '가짜해외', 'rows': rows2})
    ok(r['how'] == 'replace' and r['account'] == 'a1', '같은 이름은 지문 상관없이 교체')
    r = post(D, {'op': 'import', 'name': '전혀 다른 이름', 'rows': [dict(x, avg=9) for x in rows2]})
    ok(r['how'] == 'review' and r['change'].get('candidates') == ['a1'] and r['change'].get('review_why') == 'fp',
       f'이름 다르고 지문 같음 → 검토 ({r["how"]})')
    hub = os.path.join(tmp, 'hub_imp')
    made = B.letters(D, hub, wait_min=-1)
    rv = [m for m in made if '계좌검토' in m]
    txt = ''.join(open(os.path.join(hub, m), encoding='utf-8').read() for m in rv)
    ok(len(rv) == 2 and '가짜' not in txt and '전혀' not in txt and '지문' in txt, f'검토 편지 두 장(이름 없음, 지문 까닭) {len(rv)}')
    L = os.path.join(tmp, 'ledger_imp')
    os.makedirs(os.path.join(L, 'wealth', 'db'))
    n, _ = B.sync(L, D)
    accs = json.load(open(os.path.join(L, 'wealth', 'db', 'accounts.json')))['accounts']
    ok(n == 8 and len(accs) == 6, f'장부도 같은 합치기 ({n}, {len(accs)})')


def t_qa(tmp):
    D = os.path.join(tmp, 'qa')
    os.makedirs(D)
    L = os.path.join(tmp, 'ledger_qa')
    os.makedirs(os.path.join(L, 'wealth', 'judgments', 'a1'))
    os.makedirs(os.path.join(L, 'wealth', 'db'))
    json.dump({'at': '2026-12-09T10:00', 'verdict': '조심'}, open(os.path.join(L, 'wealth', 'judgments', 'a1', '20261209-1000.json'), 'w'))
    B.sync(L, D)
    ok(not os.path.exists(os.path.join(L, 'wealth', 'alerts.jsonl')), '처음엔 지금 판단을 본 것으로만(알림 없음)')
    r = post(D, {'op': 'qa', 'text': '가짜 종목 AAA 살까?'})
    qid = r['qa']['id']
    ok(r['qa']['status'] == '대기' and B.read_book(D)['qa'][0]['id'] == qid, '질문 → 거울에 대기')
    hub = os.path.join(tmp, 'hub_qa')
    made = B.letters(D, hub)
    ok(len(made) == 1 and '질문' in made[0] and made[0].startswith('core/b/inbox/'), '질문은 미루지 않고 B inbox 편지')
    ok('받는 곳: b' in open(os.path.join(hub, made[0]), encoding='utf-8').read(), '편지 받는 곳 b')
    ok(B.letters(D, hub) == [], '15분 전엔 다시 깨우지 않음')
    ok(B.qa_rewake(D, hub, B.now() + B.dt.timedelta(minutes=16)) == [], '25분 전엔 다시 깨우지 않음')
    later = B.now() + B.dt.timedelta(minutes=26)
    again = B.qa_rewake(D, hub, later)
    ok(len(again) == 1 and again[0].endswith('-다시.md'), '25분 넘게 대기면 B 한 번 더 깨움')
    ok(B.qa_rewake(D, hub, later + B.dt.timedelta(minutes=30)) == [], '다시 깨움은 한 번만')
    ok('AAA' not in open(os.path.join(hub, made[0]), encoding='utf-8').read(), '공개 편지에 질문 내용 0')
    B.sync(L, D)
    qp = os.path.join(L, 'wealth', 'qa', f'{qid}.json')
    ok(os.path.exists(qp), '질문이 장부 wealth/qa로')
    j = json.load(open(qp))
    j.update({'status': '답함', 'answer': {'conclusion': '기다린다', 'confidence': 60, 'line': '가짜 답'}})
    json.dump(j, open(qp, 'w'))
    json.dump({'at': '2026-12-10T14:20', 'verdict': '괜찮음', 'headline': '가짜 새 판단'}, open(os.path.join(L, 'wealth', 'judgments', 'a1', '20261210-1420.json'), 'w'))
    B.sync(L, D)
    al = B._jsonl(os.path.join(L, 'wealth', 'alerts.jsonl'))
    ok(sorted(a['kind'] for a in al) == ['judgment', 'qa'], f'새 판단·답 → 알림 줄 둘 ({[a["kind"] for a in al]})')
    b = B.read_book(D)
    ok(b['qa'][0]['answer']['conclusion'] == '기다린다', '답이 거울에')
    lt = b['judgments']['a1']['latest']
    ok(lt['id'] == 'a1/20261210-1420.json' and '조심 → 괜찮음' in lt.get('changed_auto', ''), '판단 id·달라진 점 자동')
    B.sync(L, D)
    ok(len(B._jsonl(os.path.join(L, 'wealth', 'alerts.jsonl'))) == 2, '두 번 알리지 않음')
    ok(post(D, {'op': 'ack', 'id': 'a1/20261210-1420.json', 'what': 'judgment'})['ack'], '판단 봤음(/ 들어간 id)')
    r = post(D, {'op': 'action', 'trigger': 't20261210-x', 'choice': '했음'})
    ok(r['action']['choice'] == 'done' and B.read_book(D)['actions'][0]['trigger'] == 't20261210-x', '발동 띠 [했음] → 거울')
    try:
        post(D, {'op': 'action', 'trigger': 't1', 'choice': 'maybe'})
        ok(False, '틀린 choice 막기')
    except B.Reject:
        ok(True, '틀린 choice 막기')
    B.sync(L, D)
    acts = B._jsonl(os.path.join(L, 'wealth', 'actions.jsonl'))
    ok(len(acts) == 1 and acts[0]['choice'] == 'done' and B.read_book(D)['actions'][0]['trigger'] == 't20261210-x', '장부 wealth/actions.jsonl + 거울 다시 만들어도 남음')


def t_money_exact():
    """⑦ 돈 계산 오차 — 소수 주식 사고팔기 1만 번을 Decimal 정답(수량 6자리·평균단가 4자리)과 견줌.
    12/20 석스님 "1,2번만 넣자" — OpenTick(MIT, github.com/RitOnchain/opentick)의 '돈은 정수 단위로' 생각을 검사로 들임.
    지금 장부는 저장할 때마다 수량 6자리·평균단가 4자리로 맞춰 오차가 쌓이지 않으므로, 그 약속이 깨지면 여기서 잡는다."""
    import random
    from decimal import Decimal as Dc, ROUND_HALF_EVEN
    rnd = random.Random(7)
    worst_q = worst_a = Dc(0)
    for _ in range(200):
        h, eq, ea = {'accounts': {}}, Dc(0), None
        for _ in range(50):
            side = 'buy' if eq == 0 or rnd.random() < 0.6 else 'sell'
            q, p = Dc(str(round(rnd.uniform(0.001, 5), 3))), Dc(str(round(rnd.uniform(10, 900), 2)))
            if side == 'sell':
                q = min(q, eq)
            if q == 0:
                continue
            B.apply_op(h, {'account': 'a1', 'kind': 'delta', 'source': 't', 'trades': [
                {'side': side, 'ticker': 'AAA', 'name': 'A', 'qty': float(q), 'price': float(p), 'cur': 'USD'}]}, '2026-12-20T00:00:00')
            if side == 'buy':
                ea = p if ea is None or eq == 0 else (ea * eq + p * q) / (eq + q)
                eq += q
            else:
                eq -= q
            eq = eq.quantize(Dc('0.000001'))
            ea = ea.quantize(Dc('0.0001'), ROUND_HALF_EVEN) if ea is not None and eq > 0 else None
            rows = h['accounts']['a1']['holdings']
            worst_q = max(worst_q, abs((Dc(str(rows[0]['qty'])) if rows else Dc(0)) - eq))
            if rows and ea is not None:
                worst_a = max(worst_a, abs(Dc(str(rows[0]['avg'])) - ea))
    ok(worst_q == 0, f'소수 주식 1만 번 뒤 수량 오차 0 (지금 {worst_q})')
    ok(worst_a == 0, f'평균단가 오차 0 (지금 {worst_a})')


def main():
    with tempfile.TemporaryDirectory() as tmp:
        t_edit(tmp)
        t_import(tmp)
        t_qa(tmp)
        D = t_rules(tmp)
        L = t_sync(tmp, D)
        t_acct(tmp)
        t_daily(tmp, L)
        t_http(tmp)
    t_money_exact()
    print(f'통과 {N}')


if __name__ == '__main__':
    main()
