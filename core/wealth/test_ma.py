#!/usr/bin/env python3
"""이평선 가격표 시험(12/14 석스님 — 값·부호·반올림·오래된 종가·거래일 모자람·이상값·두 번 끼우기·화면 JS와 같은 글).
  python3 core/wealth/test_ma.py   → 실패가 있으면 끝 코드 1"""
import datetime as dt, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ma_levels as M  # noqa: E402

FAIL = []


def ok(c, what):
    if not c:
        FAIL.append(what)
        print('실패:', what)


def bars(vals, d0=dt.date(2026, 1, 1)):
    return [{'date': (d0 + dt.timedelta(days=i)).isoformat(), 'close': v} for i, v in enumerate(vals)]


def t_values():
    # 50개 1..50 뒤 현재가 60 → 50일선 = (2..50 + 60)/50
    v = [float(100 + i) for i in range(1, 51)] + [160.0]
    r = M.compute('AAA', bars(v), False)
    lv = (sum(range(102, 151)) + 160) / 50   # 126.68
    m = r['ma']['50']
    ok(m['level'] == 126.68, f'50일선 값 ({m["level"]} vs {lv})')
    ok(m['diff'] == -33.32 and m['diff'] < 0, f'차이 = 선 − 현재가, 선이 아래면 음수 ({m["diff"]})')
    ok(m['pct'] == -20.8, f'퍼센트 = 선/현재가 − 1, 한 자리 ({m["pct"]})')
    ok(M.hround(2.675, 2) == 2.68 and M.hround(0.125, 2) == 0.13 and M.hround(-1.25, 1) == -1.3 and M.hround(2.5, 0) == 3, '사사오입(0.5는 0에서 먼 쪽)')
    lv = 126.68
    ok(r['ma']['200'] is None and r['ma']['20'] is not None, '거래일 모자라면 그 선만 계산 불가')
    p = M.phrase(50, r)
    ok(p == '50일선(126.68달러, 2/20 종가보다 −33.32달러 · −20.8%)', f'문구 틀·부호·반올림 ({p})')
    ok(M.phrase(200, r) == '200일선(계산 불가 — 거래일 모자람)', '계산 불가 문구')
    up = M.compute('BBB', bars([100.0] * 49 + [90.0]), False)
    ok(up['ma']['50']['diff'] > 0 and '종가보다 +' in M.phrase(50, up), '선이 위면 + 부호')


def t_kr_round():
    r = M.compute('069500', bars([10000.0 + i for i in range(60)]), False)
    ok(r['cur'] == 'KRW', '국내 6자리는 원화')
    p = M.phrase(50, r)
    ok(p == '50일선(10,035원, 3/1 종가보다 −24원 · −0.2%)', f'원화는 원 단위 사사오입 ({p})')


def t_stale():
    r = M.compute('AAA', bars([100.0] * 60), expect='2026-03-15')
    ok(r['fresh'] is False and 'stale' in r['warn'], '기준일이 마지막 거래일보다 앞서면 묵음')
    ok(M.phrase(50, r) == '50일선(종가 갱신 전 — 기준 2026-03-01)', f'묵은 종가는 숫자 대신 갱신 전 ({M.phrase(50, r)})')
    r2 = M.compute('AAA', bars([100.0] * 60), expect='2026-03-01')
    ok(r2['fresh'] is True, '기준일이 같으면 신선')
    r3 = M.compute('AAA', bars([100.0] * 60))
    ok(r3['fresh'] is False and M.phrase(50, r3) == '50일선(기준일 확인 못 함 — 숫자 안 보임)', '달력 조회 실패면 숫자 막음')
    r4 = M.compute('AAA', bars([100.0] * 60), expect='2026-02-20')
    ok(r4['fresh'] is False and 'future' in r4['warn'], '기준일이 미래면 거부')
    bad = bars([100.0] * 55) + [{'date': '2026-02-25', 'close': 'x'}, {'date': 'bad', 'close': 1}, {'date': '2026-02-26', 'close': float('nan')},
                                 {'date': '2026-02-27', 'close': -5}, {'date': '2026-02-24', 'close': 100.0}]
    r5 = M.compute('AAA', bad, False)
    ok(r5['ma']['50']['level'] == 100.0 and r5['asof'] == '2026-02-24', f'깨진 종가·날짜·NaN·음수·중복 날짜 걸러냄 ({r5["asof"]})')
    ok(M.phrase(50, {'missing': True}) == '50일선(시세 없음)', '시세 없음 문구')


def t_gap():
    v = [100.0] * 30 + [50.0] * 30   # 하루 −50% (분할 의심)
    r = M.compute('AAA', bars(v), False)
    ok('gap' in r['warn'] and r.get('gap_at') == '2026-01-31', f'이상값 틈 표시 ({r.get("gap_at")})')
    ok(M.phrase(50, r).endswith('· 이상값 의심)'), '이상값 문구')
    ok('gap' not in M.compute('AAA', bars([100.0 + i for i in range(60)]), False)['warn'], '보통 값은 이상값 아님')


def t_annotate():
    r = M.compute('AAA', bars([100.0 + i * 0.1 for i in range(210)]), False)
    s = '50일선에 닿으면 줄이고, 200일 이동평균선 아래로 3거래일이면 판다. S&P500 50일선 위 비율은 따로'
    a = M.annotate(s, r)
    ok(a.count('종가보다') == 2 and 'S&P500 50일선 위' in a, f'대상 종목 선마다 끼우고 지수 선은 그대로 ({a})')
    ok(M.annotate(a, r) == a, '두 번 돌려도 같음(이미 괄호 붙은 곳은 그대로)')
    ok(M.annotate('150일 고점', r) == '150일 고점', '선이 아닌 글은 그대로')
    ok(M.annotate(s, None) == s, '가격표 없으면 그대로')


def t_run():
    d = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(d, 'wealth', 'db'))
        json.dump({'asof': None, 'accounts': {'a1': [{'ticker': 'AAA', 'qty': 1}, {'ticker': '069500', 'qty': 1}]}}, open(os.path.join(d, 'wealth', 'db', 'holdings.json'), 'w'))
        json.dump({'triggers': [{'id': 'x', 'target': 'BBB', 'cond': {'type': 'manual', 'text': '50일선'}}, {'id': 'y', 'target': 'vix'}]},
                  open(os.path.join(d, 'wealth', 'triggers.json'), 'w'))
        data = {'AAA': bars([100.0] * 60), 'BBB': bars([50.0] * 60), 'SPY': bars([1.0] * 60), 'QQQ': bars([1.0] * 60)}
        doc, code = M.run(d, d, dry=True, data=data)
        ok(set(doc['tickers']) == {'AAA', 'BBB', 'SPY', 'QQQ', '069500'} and doc['tickers']['069500'].get('missing') and doc['check']['missing'] == 1, f'대상 = 보유 + 트리거 + 지수, 시세 없음 셈 ({doc["check"]})')
        ok(code == 0, '하나라도 계산되면 끝 코드 0')
        _, code2 = M.run(d, d, dry=True, data={})
        ok(code2 == 1, '하나도 못 내면 끝 코드 1(조용히 넘기지 않음)')
        # 실패 경보: 장부 알림 + 공개 hq 편지(종목 이름 없이)
        hub = os.path.join(d, 'hub')
        M.warn(d, hub, doc['check'], ['069500'], dt.datetime(2026, 12, 14, 8, 0, tzinfo=M.B.KST))
        fs = os.listdir(os.path.join(hub, 'core', 'signal', 'hq', 'inbox'))
        body = open(os.path.join(hub, 'core', 'signal', 'hq', 'inbox', fs[0])).read() if fs else ''
        ok(len(fs) == 1 and '069500' not in body and not re.search(r'\d+\s*·', body.split('\n', 3)[-1][:200]), '공개 편지엔 종목 이름·개수 없음')
        al = M.B.read_jsonl(os.path.join(d, 'wealth', 'alerts.jsonl'))
        ok(len(al) == 1 and '069500' in al[0].get('tg', ''), '장부 알림(텔레그램 길)엔 이름')
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_js_same():
    """화면(wealth/book.js maPhrase)과 파이썬 phrase가 같은 글을 내는지."""
    node = shutil.which('node')
    if not node:
        print('건너뜀: node 없음')
        return
    recs = {'us': M.compute('AAA', bars([100.0 + i * 0.37 for i in range(210)]), False),
            'kr': M.compute('069500', bars([30000.0 - i * 13 for i in range(210)]), False),
            'stale': M.compute('AAA', bars([10.0] * 60), expect='2026-12-31'), 'miss': {'missing': True},
            'gap': M.compute('AAA', bars([100.0] * 30 + [40.0] * 30), False)}
    want = {k: [M.phrase(n, r) for n in (20, 50, 200)] for k, r in recs.items()}
    js = os.path.join(M.B.HUB, 'wealth', 'book.js')
    code = f"import('{js}').then(m=>{{const R={json.dumps(recs)};const o={{}};for(const k in R)o[k]=[20,50,200].map(n=>m.maPhrase(n,R[k],false));console.log(JSON.stringify(o));}})"
    try:
        out = subprocess.run([node, '-e', code], capture_output=True, text=True, timeout=30)
        got = json.loads(out.stdout.strip().splitlines()[-1])
    except Exception as e:  # noqa: BLE001
        ok(False, f'JS 불러오기 실패 ({type(e).__name__})')
        return
    for k in want:
        ok(got.get(k) == want[k], f'화면 JS와 같은 글 [{k}] py={want[k]} js={got.get(k)}')


if __name__ == '__main__':
    for f in (t_values, t_kr_round, t_stale, t_gap, t_annotate, t_run, t_js_same):
        f()
    print('이평선 가격표 시험:', '통과' if not FAIL else f'실패 {len(FAIL)}')
    sys.exit(1 if FAIL else 0)
