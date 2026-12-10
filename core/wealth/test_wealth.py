#!/usr/bin/env python3
"""자산관리사 비중 서버 시험 — 가짜 종목(AAA·BBB…)만. 채점·금액 거절·인증 실패·장부 옮기기·판단 재료.

  python3 core/wealth/test_wealth.py          # 모두 통과하면 '통과 N'
레이더 API(core/radar/qa_api.py --gate)를 127.0.0.1 빈 포트에 잠깐 띄워 쿠키 없이·틀린 쿠키·맞는 쿠키를 본다.
"""
import hashlib, hmac, json, os, socket, subprocess, sys, tempfile, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import score as W  # noqa: E402

N = 0


def ok(cond, what):
    global N
    if not cond:
        raise SystemExit(f'실패: {what}')
    N += 1


def rejects(body, what):
    try:
        W.check_post(json.dumps(body).encode())
    except W.Reject as e:
        ok(True, what)
        return str(e)
    raise SystemExit(f'실패(거절 안 됨): {what}')


def fake_hub(d):
    os.makedirs(os.path.join(d, 'core', 'thesis'))
    os.makedirs(os.path.join(d, 'stock', 'data'))
    os.makedirs(os.path.join(d, 'core', 'model', 'target'))
    json.dump({'ai': {'watch': ['CCC']}, 'semi': {'watch': ['AAA']}, 'cyber': {'watch': ['DDD']}}, open(os.path.join(d, 'core', 'thesis', 'axes.json'), 'w'))
    json.dump({'items': [{'k': 'BBB', 't': 'etf', 'g': '반도체', 'n': '가짜 반도체 ETF'}, {'k': 'EEE', 't': 'etf', 'g': '', 'n': '가짜 지수'},
                         {'k': 'AAA', 't': 'stock', 'g': '반도체', 'n': '가짜'}]}, open(os.path.join(d, 'stock', 'data', 'universe.json'), 'w'))
    json.dump({'date': '2026-12-08', 'portfolios': {'M1': {'stage': '경고'}}}, open(os.path.join(d, 'core', 'model', 'target', 'today.json'), 'w'))


def t_check():
    good = {'scopes': {'us': {'weights': {'AAA': 30, 'BBB': 40, 'COSTX': 10, 'USDX': 20}, 'meta': {'AAA': {'axis': 'semi', 'cls': 'stock'}}, 'asof': '2026-12-09'}}}
    r = W.check_post(json.dumps(good).encode())
    ok(r['scopes']['us']['weights']['COSTX'] == 10, '가짜 티커 COSTX·USDX(금액 낱말이 든 키)는 금액 칸으로 오인하지 않음')
    m = rejects({'scopes': {'us': {'weights': {'AAA': 50}, 'amount': 12000000}}}, '금액 칸(amount) 거절')
    ok('금액' in m, '거절 문구에 금액')
    rejects({'scopes': {'us': {'weights': {'AAA': 50}}}, 'total_krw': 1}, '맨 위 금액 칸 거절')
    rejects({'scopes': {'us': {'weights': {'AAA': 3500000}}}}, '100 넘는 값(금액) 거절')
    rejects({'scopes': {'us': {'weights': {'AAA': 70, 'BBB': 60}}}}, '합 100.5 넘음 거절')
    rejects({'scopes': {'us': {'weights': {'AAA': 50}, 'meta': {'AAA': {'value': 3}}}}}, 'meta 안 금액 칸 거절')
    rejects({'scopes': {'us': {'weights': {'AAA': {'pct': 5}}}}}, '숫자 아닌 비중 거절')
    rejects({'scopes': {'kids': {'weights': {'AAA': 50}}}}, '모르는 계좌 묶음 거절')
    rejects({'scopes': {'us': {'weights': {'AAA': 50}, 'meta': {'AAA': {'axis': 'moon'}}}}}, '틀린 axis 거절')
    rejects({'scopes': {'us': {'weights': {'A A': 50}}}}, '종목 키 모양 거절')


def t_score(hub):
    C = W.Classifier(hub)
    ok(C.axis('AAA') == 'semi' and C.axis('BBB') == 'semi' and C.axis('CASH_KRW') == 'cash' and C.axis('ZZZ') == 'other', '축 분류')
    ok(C.cls('BBB') == 'etf' and C.cls('ZZZ') == 'stock', '상품·개별주 분류')
    sc = {'asof': '2026-12-09', 'rows': [{'key': 'AAA', 'pct': 15}, {'key': 'BBB', 'pct': 10}, {'key': 'EEE', 'pct': 30}, {'key': 'CCC', 'pct': 25}, {'key': 'ZZZ', 'pct': 20}]}
    s = W.score_scope('us', sc, C)
    ok(s['axis_pct']['semi'] == 25.0, '반도체 합 25')
    ok(not s['checks']['semi_min']['ok'] and s['checks']['semi_min']['gap_pp'] == -8.3, '반도체 3분의 1 모자람 8.3%p')
    ok([o['key'] for o in s['checks']['product_max']['over']] == ['EEE'], '상품 25% 넘은 것 EEE')
    ok([o['key'] for o in s['checks']['single_max']['over']] == ['CCC'], '개별주 20% 넘은 것 CCC')
    ok(s['kept'] == 0, '세 기준 모두 못 지킴')
    S = W.score_all({'us': sc}, C)
    ok(S['family']['status'] == '입력 대기', '가족 전체 첫 입력 전 입력 대기')
    lines = W.rule_lines(S)
    txt = ' '.join(x['text'] for x in lines)
    ok('3분의 1보다 8.3%p 모자란다' in txt and '입력 대기' not in txt and '들어오지 않아' in txt, '문장')
    for bad in ('점·선·면', '기대 깨짐', '괴리 경보', '결정판', 'semi_min'):
        ok(bad not in txt, f'설계 이름 안 씀: {bad}')
    ok2 = W.score_scope('family', {'asof': '2026-12-09', 'rows': [{'key': 'AAA', 'pct': 20}, {'key': 'BBB', 'pct': 20}, {'key': 'CCC', 'pct': 20}, {'key': 'EEE', 'pct': 20}, {'key': 'ZZZ', 'pct': 20}]}, C)
    ok(ok2['kept'] == 3, '지키는 판은 3/3')


def t_load(tmp):
    p = os.path.join(tmp, 'w.json')
    json.dump({'asof': '2026-12-07', '미국 계좌': [{'ticker': 'AAA', '비중': 0.4}, {'ticker': 'BBB', '비중': 0.6}],
               '가족 전체': {'weights': [['AAA', 50], ['EEE', 50]]}}, open(p, 'w'))
    w = W.load_weights(p)
    ok(set(w) == {'us', 'family'}, '한국어 묶음 이름 읽음')
    ok(w['us']['rows'][0]['pct'] == 40.0, '0~1 비율을 %로')
    ok(w['family']['rows'][1]['key'] == 'EEE', '[[키, %]] 모양 읽음')
    json.dump({'scopes': {'us': {'weights': {'AAA': 60, 'BBB': 40}, 'meta': {'AAA': {'axis': '반도체'}}}}}, open(p, 'w'))
    ok(W.load_weights(p)['us']['rows'][0]['axis'] == '반도체', 'meta 읽음')


def t_run(tmp, hub):
    L, D = os.path.join(tmp, 'ledger'), os.path.join(tmp, 'data')
    os.makedirs(os.path.join(L, 'thesis'))
    os.makedirs(D)
    today = time.strftime('%Y-%m-%d')
    with open(os.path.join(L, 'thesis', 'alerts.jsonl'), 'w') as f:
        for sym in ('AAA', 'DDD', 'SMHX'):
            f.write(json.dumps({'axis': 'semi', 'sym': sym, 'dd': -22.4, 'peak': '2026-10-01', 'asof': today, 'questions': ['가', '나', '다']}) + '\n')
    json.dump({'axis': 'semi', 'touched': 0, 'near': 0, 'missing': 1, 'indicators': [{'name': '가짜', 'status': '멀음', 'evid_7d': {'plus': 2, 'minus': 1}}],
               'expect_break': {'etf': 'SMHX', 'status': '닿음', 'value': -0.5, 'asof': today}}, open(os.path.join(L, 'thesis', 'semi.json'), 'w'))
    W.run(L, hub, D)
    f = json.load(open(os.path.join(L, 'wealth', 'feed.json')))
    ok(f['score']['us']['status'] == '입력 대기' and f['headline'].startswith('비중이 아직'), '비중 없을 때 비워 둠')
    W.put_pending(D, W.check_post(json.dumps({'scopes': {'us': {'weights': {'AAA': 20, 'BBB': 10, 'ZZZ': 70}, 'meta': {'ZZZ': {'cls': 'stock'}}}}}).encode()))
    W.run(L, hub, D)
    lp = os.path.join(L, 'wealth', 'weights', 'latest.json')
    ok(os.path.exists(lp) and os.path.exists(os.path.join(L, 'wealth', 'weights', f'{W.iso_week()}.json')), 'latest·주 파일')
    ok(not os.path.exists(os.path.join(D, 'wealth', 'in', 'pending.json')), '받은 파일 지움')
    f = json.load(open(os.path.join(D, 'wealth', 'feed.json')))
    syms = [a['sym'] for a in f['alerts']]
    ok(syms == ['AAA', 'SMHX'], f'갖고 있는 종목·갖고 있는 축 대표 ETF 경보만(안 가진 감시 종목 DDD 뺌): {syms}')
    ok(any(x['kind'] == 'market' for x in f['lines']), '시장이 먼저 등을 돌린 줄')
    ok(f['score']['family']['status'] == '입력 대기', '가족 전체는 입력 대기 그대로')
    ok(f['defense']['stage'] == {'M1': '경고'}, '방어 단계')
    m1 = os.path.getmtime(lp)
    time.sleep(0.05)
    W.put_pending(D, W.check_post(json.dumps({'scopes': {'us': {'weights': {'AAA': 20.01, 'BBB': 10, 'ZZZ': 70}}}}).encode()))
    W.run(L, hub, D)
    ok(os.path.getmtime(lp) == m1, '같은 비중이면 장부를 다시 안 씀')
    doc = json.load(open(lp))
    doc['updated'] = '2099-01-01 00:00'
    json.dump(doc, open(lp, 'w'))
    W.put_pending(D, W.check_post(json.dumps({'scopes': {'us': {'weights': {'AAA': 50, 'ZZZ': 50}}}}).encode()))
    W.run(L, hub, D)
    ok(json.load(open(lp))['scopes']['us']['weights'].get('BBB') == 10, '전략실이 더 늦게 고친 장부는 덮지 않음')


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


def req(url, data=None, cookie=None, method=None):
    h = {'content-type': 'application/json'}
    if cookie:
        h['Cookie'] = cookie
    r = urllib.request.Request(url, data=data, headers=h, method=method or ('POST' if data is not None else 'GET'))
    try:
        with urllib.request.urlopen(r, timeout=10) as x:
            return x.status, json.loads(x.read().decode()), x.headers.get('Set-Cookie')
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or '{}'), e.headers.get('Set-Cookie')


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
        body = json.dumps({'scopes': {'us': {'weights': {'AAA': 60, 'BBB': 40}}}}).encode()
        c, _, _ = req(base + '/wealth/weights', body)
        ok(c == 401, f'쿠키 없이 POST → 401 ({c})')
        c, _, _ = req(base + '/wealth/feed')
        ok(c == 401, f'쿠키 없이 GET → 401 ({c})')
        exp = str(int(time.time()) + 3600)
        c, _, _ = req(base + '/wealth/weights', body, cookie=f'radar_auth={exp}.{"0" * 64}')
        ok(c == 401, f'서명 틀린 쿠키 → 401 ({c})')
        c, _, _ = req(base + '/radar/login', json.dumps({'pw': 'wrong-password'}).encode())
        ok(c == 401, f'틀린 비밀번호 → 401 ({c})')
        secret = open(os.path.join(st, 'cookie_secret')).read().strip().encode()
        good = f'{exp}.{hmac.new(secret, exp.encode(), hashlib.sha256).hexdigest()}'
        ck = f'radar_auth={good}'
        c, j, sc = req(base + '/radar/me', cookie=ck)
        ok(c == 200 and j['unlocked'] and sc and 'Path=/api;' in sc and good in sc, '옛 쿠키를 /api 전체로 다시 심음')
        c, j, _ = req(base + '/wealth/weights', json.dumps({'scopes': {'us': {'weights': {'AAA': 60}, 'value_krw': 5}}}).encode(), cookie=ck)
        ok(c == 400 and '금액' in j['error'], f'로그인해도 금액 칸은 400 ({c})')
        c, j, _ = req(base + '/wealth/weights', json.dumps({'scopes': {'us': {'weights': {'AAA': 12000000}}}}).encode(), cookie=ck)
        ok(c == 400, f'로그인해도 금액 값은 400 ({c})')
        c, _, _ = req(base + '/wealth/feed', cookie=ck)
        ok(c == 404, f'판단 재료 전 → 404 ({c})')
        c, j, _ = req(base + '/wealth/weights', body, cookie=ck)
        ok(c == 202 and j['scopes'] == ['us'], f'맞는 쿠키 + 비중 → 202 ({c})')
        pend = json.load(open(os.path.join(D, 'wealth', 'in', 'pending.json')))
        ok(pend['scopes']['us']['weights'] == {'AAA': 60.0, 'BBB': 40.0}, '받은 비중이 자료 폴더에')
        W._write(os.path.join(D, 'wealth', 'feed.json'), {'v': 1, 'headline': '가짜'})
        c, j, _ = req(base + '/wealth/feed', cookie=ck)
        ok(c == 200 and j['feed']['headline'] == '가짜', '판단 재료 GET')
        c, _, _ = req(base + '/radar/qa?call=AAA-FY2026Q3&n=1')
        ok(c == 401, '레이더 문답도 쿠키 없이는 그대로 401')
    finally:
        p.terminate()
        p.wait(5)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        hub = os.path.join(tmp, 'hub')
        fake_hub(hub)
        t_check()
        t_score(hub)
        t_load(tmp)
        t_run(tmp, hub)
        t_http(tmp)
        import test_alerts   # 2판 ② 알림·방아쇠·성적표·웹 푸시(12/10)
        add = test_alerts.run(tmp)
    print(f'통과 {N + add}')


if __name__ == '__main__':
    main()
