#!/usr/bin/env python3
"""실적 레이더 정답표 검사 — 파이썬 엔진 (12/20 a-takeover 「석스 금융 앱 정보 연계 점검」, 석스님 "1,2번만 넣자").

같은 정답표(golden.json)와 같은 규칙을 두 엔진이 따로 돌린다:
  파이썬  core/radar/golden/check.py   — 서버·빌드(events.py·render.py)와 같은 쪽
  자바스크립트 core/radar/golden/check.mjs — 화면(radar/v3/c/<티커>.html)의 f0·pct 함수를 그 페이지에서 그대로 꺼내 씀(브라우저와 같은 엔진)
두 결과가 다르면 한쪽 계산·글자 만들기가 어긋난 것. 기법 출처: OpenTick(https://github.com/RitOnchain/opentick, MIT) — 방식만 빌림.

  python3 core/radar/golden/check.py run  [--hub .] [--out core/ops/radar_golden.json]   # 두 엔진 다 돌리고 맞대 봄(node 필요)
  python3 core/radar/golden/check.py py   [--hub .]                                     # 파이썬 엔진만(JSON 한 줄)
  python3 core/radar/golden/check.py selftest
끝 코드: 0 모두 맞음 · 1 틀린 곳 있음 · 2 엔진끼리 다름·엔진 실패. 토큰 0, 표준 라이브러리만. 공개 파일만 읽는다.
"""
import argparse, datetime as dt, glob, json, math, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))


def page_data(path):
    s = open(path, encoding='utf-8').read()
    m = re.search(r'const D=(\{.*?\});\n', s, re.S)
    return json.loads(m.group(1)) if m else None


def js_round(v):
    """자바스크립트 Math.round — .5는 위로."""
    return math.floor(v + 0.5)


def js_fixed1(v):
    """Number.prototype.toFixed(1) — 크기로 반올림하고 같으면 큰 쪽(파이썬 round의 짝수 맞춤과 다름), 부호는 따로."""
    if v < 0:
        r = js_fixed1(-v)
        return r if r == '0.0' else '-' + r
    n = math.floor(v * 10)
    lo, hi = n / 10, (n + 1) / 10
    pick = hi if abs(hi - v) <= abs(v - lo) else lo
    return f'{pick:.1f}'


def f0(v):
    if v is None:
        return ''
    if abs(v) < 100 and js_round(v) != v:
        return js_fixed1(v)
    return f'{js_round(v):,}'


def pct(v):
    if v is None:
        return ''
    return ('+' if v > 0 else '') + js_fixed1(v) + '%'


def checks(G, D, H):
    """한 회사 화면 자료 D(+ 넘김 묶음 H 한 줄)를 규칙대로 — [{t, rule, key, ok, got, want}]."""
    t, Q, U = D.get('t'), D.get('Q') or [], D.get('U') or '억 달러'
    tol = G['tol']
    out = []

    def add(rule, key, ok, got, want):
        out.append({'t': t, 'rule': rule, 'key': key, 'ok': bool(ok), 'got': got, 'want': want})
    by = {q.get('fq'): q for q in Q}
    for a in G.get('anchors', []):
        if a['t'] == t:
            q = by.get(a['fq'])
            add('anchor', a['fq'], q is not None and q.get('rev') is not None and abs(q['rev'] - a['rev']) < 0.051, q and q.get('rev'), a['rev'])
    for d in G.get('defs', []):   # 매출 정의를 정한 회사(12/20 NEE·TTE) — 화면에 그 정의 한 줄, 성장률은 그 정의로
        if d['t'] == t:
            q = by.get(d['fq'])
            add('rdef', d['fq'], d['has'] in str(D.get('src_note') or '') and q is not None and q.get('yoy') is not None and abs(q['yoy'] - d['yoy']) < 0.051,
                [str(D.get('src_note') or '')[:30], q and q.get('yoy')], [d['has'], d['yoy']])
    for i, q in enumerate(Q):
        if i >= 4 and q.get('yoy') is not None and q.get('rev') is not None and Q[i - 4].get('rev'):
            a, b = q['rev'], Q[i - 4]['rev']
            w = round((a / b - 1) * 100, 1)
            # 화면 매출은 소수 한 자리 반올림 — 그 반올림이 만들 수 있는 최대 흔들림 + 0.1%p(두 엔진 같은 식)
            lim = max(0.15, 100 * ((abs(a) + 0.05) / max(abs(b) - 0.05, 1e-9) - abs(a) / abs(b))) + 0.1
            if q.get('yfq') or Q[i - 4].get('yfq'):
                lim += 1.0   # 한쪽이 두 번째 출처(Yahoo)로 채운 분기 — 매출 정의가 조금 다를 수 있음
            add('yoy', q.get('fq'), abs(q['yoy'] - w) <= lim, q['yoy'], w)
        if None not in (q.get('fcf'), q.get('ocf'), q.get('capex')):
            w = round(q['ocf'] - q['capex'], 1)
            add('fcf', q.get('fq'), abs(q['fcf'] - w) <= tol['fcf'], q['fcf'], w)
    # seq — 분기 줄이 빈 칸 없이 이어지나(끝 날짜 사이 75~115일 — 코스트코·펩시 4분기는 16주(112일)), 마지막 확정 분기가 콜 날짜 200일 안인가(12/20 C·NEE: 2~3분기 묵은 줄 뒤에 이번 분기를 붙여 그래프·성장률이 어긋남)
    ends = [(q.get('fq'), q.get('end')) for q in Q if re.match(r'\d{4}-\d\d-\d\d$', str(q.get('end') or ''))]
    for (fa, ea), (fb, eb) in zip(ends, ends[1:]):
        gap = (dt.date.fromisoformat(eb) - dt.date.fromisoformat(ea)).days
        add('seq', fb, 75 <= gap <= 115, gap, '75~115일')
    cd = str(D.get('call_date') or '')
    if ends and re.match(r'\d{4}-\d\d-\d\d$', cd) and any(not re.match(r'\d{4}-', str(q.get('end') or '')) for q in Q[-1:]):
        lag = (dt.date.fromisoformat(cd) - dt.date.fromisoformat(ends[-1][1])).days
        add('seq', 'last-closed', lag <= 200, lag, '콜 날짜 200일 안')
    kt = (D.get('kt') or [''])[0]
    last = Q[-1] if Q else None
    if last and last.get('rev') is not None and kt.startswith('매출 '):
        w = f"매출 {f0(last['rev'])}{U}, 1년 전보다 {pct(last.get('yoy'))}" if last.get('yoy') is not None else f"매출 {f0(last['rev'])}{U}"
        add('kt', last.get('fq'), kt.startswith(w), kt[:len(w) + 4], w)
    if H and U == '억 달러' and last and H.get('fq') == last.get('fq'):
        n = H.get('numbers') or {}
        if n.get('revenue') is not None and last.get('rev') is not None:
            add('handoff', 'revenue', abs(n['revenue'] / 100 - last['rev']) <= tol['rev_handoff'], last['rev'], round(n['revenue'] / 100, 1))
        if n.get('rev_yoy') is not None and last.get('yoy') is not None:
            add('handoff', 'rev_yoy', abs(n['rev_yoy'] - last['yoy']) <= 0.051, last['yoy'], n['rev_yoy'])
    for k in D.get('kpi') or []:
        if k.get('id') == 'g' and k.get('ser') and len(k['ser']) >= 2:
            m = re.search(r'\(([+-−]?\d+(?:\.\d+)?)%\)', k.get('sub') or '')
            cur, nxt = k['ser'][-2][1], k['ser'][-1][1]
            if m and cur:
                w = round((nxt / cur - 1) * 100, 1)
                got = float(m.group(1).replace('−', '-'))
                add('guide', k['ser'][-1][0], abs(got - w) <= tol['guide_pp'], got, w)
    return out


def engine_py(hub):
    G = json.load(open(os.path.join(HERE, 'golden.json'), encoding='utf-8'))
    hand = {}
    try:
        for it in json.load(open(os.path.join(hub, 'radar', 'handoff.json'), encoding='utf-8')).get('items') or []:
            hand[it.get('t')] = it
    except (OSError, ValueError):
        pass
    res = []
    for p in sorted(glob.glob(os.path.join(hub, 'radar', 'v3', 'c', '*.html'))):
        D = page_data(p)
        if D:
            res += checks(G, D, hand.get(D.get('t')))
    return res


def key(r):
    return (r['t'], r['rule'], str(r['key']))


def compare(a, b):
    """두 엔진 결과가 같은 판정인지 — 다른 줄 목록."""
    A, B = {key(r): r['ok'] for r in a}, {key(r): r['ok'] for r in b}
    return sorted([{'k': list(k), 'py': A.get(k), 'js': B.get(k)} for k in set(A) | set(B) if A.get(k) != B.get(k)], key=lambda x: x['k'])


def cmd_run(A):
    hub = os.path.abspath(A.hub)
    py = engine_py(hub)
    js, err = None, None
    try:
        r = subprocess.run(['node', os.path.join(HERE, 'check.mjs'), hub], capture_output=True, text=True, timeout=120)
        js = json.loads(r.stdout) if r.returncode == 0 else None
        err = None if js is not None else (r.stderr or '')[-300:]
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        err = str(e)[:300]
    diff = compare(py, js) if js is not None else None
    bad = [r for r in py if not r['ok']]
    out = {'v': 1, 'at': dt.datetime.now(KST).isoformat(timespec='minutes'),
           'about': 'core/radar/golden — 실적 레이더 화면 숫자를 정답표로 두 엔진(파이썬·자바스크립트)이 검사',
           'n': len(py), 'bad': bad[:80], 'n_bad': len(bad),
           'engines': {'py': len(py), 'js': len(js) if js is not None else None, 'js_err': err},
           'engine_diff': diff[:40] if diff else [], 'n_engine_diff': len(diff) if diff else 0,
           'state': 'bad' if (err or diff) else 'warn' if bad else 'ok'}
    if A.out:
        p = os.path.join(hub, A.out)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump(out, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        os.replace(p + '.tmp', p)
    by = {}
    for r in bad:
        by.setdefault(r['rule'], []).append(f"{r['t']} {r['key']}")
    print(f"정답표 검사 {len(py)}건 · 틀림 {len(bad)} · 엔진끼리 다름 {out['n_engine_diff']}" + (f' · 자바스크립트 엔진 실패 {err}' if err else ''))
    for k, v in by.items():
        print(f'  {k}: {len(v)} — {", ".join(v[:8])}')
    return 2 if (err or diff) else 1 if bad else 0


def selftest():
    assert js_fixed1(0.25) == '0.3' and js_fixed1(366.25) == '366.3' and js_fixed1(2.45) == '2.5' and f0(636.1) == '636' and f0(63.61) == '63.6' and js_fixed1(-2.45) == '-2.5' and f0(1056.5) == '1,057' and f0(83.0) == '83' and f0(1144.7) == '1,145' and f0(50) == '50'
    assert pct(-6.2) == '-6.2%' and pct(3.0) == '+3.0%'
    G = json.load(open(os.path.join(HERE, 'golden.json'), encoding='utf-8'))
    D = {'t': 'MU', 'U': '억 달러', 'Q': [{'fq': 'FY2025Q2', 'rev': 80.5, 'ocf': 39.4, 'capex': 40.5, 'fcf': -1.1}, {'fq': 'q2', 'rev': 1}, {'fq': 'q3', 'rev': 1},
                                         {'fq': 'q4', 'rev': 1}, {'fq': 'q5', 'rev': 161.0, 'yoy': 100.0}],
         'kt': ['매출 161억 달러, 1년 전보다 +100.0%(…)'], 'kpi': [{'id': 'g', 'ser': [['a', 100.0], ['b', 110.0]], 'sub': '이번 분기 100 → 전망 110 (+10.0%)'}]}
    r = {(x['rule'], x['key']): x['ok'] for x in checks(G, D, {'fq': 'q5', 'numbers': {'revenue': 16100.0, 'rev_yoy': 100.0}})}
    assert r[('anchor', 'FY2025Q2')] and r[('fcf', 'FY2025Q2')] and r[('yoy', 'q5')] and r[('kt', 'q5')] and r[('guide', 'b')], r
    assert r[('handoff', 'revenue')] and not r[('anchor', 'FY2025Q3')]
    assert compare([{'t': 'a', 'rule': 'x', 'key': 1, 'ok': True}], [{'t': 'a', 'rule': 'x', 'key': 1, 'ok': False}])
    print('통과 4')
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run', 'py', 'selftest'])
    ap.add_argument('--hub', default='.')
    ap.add_argument('--out')
    A = ap.parse_args()
    if A.cmd == 'selftest':
        sys.exit(selftest())
    if A.cmd == 'py':
        print(json.dumps(engine_py(os.path.abspath(A.hub)), ensure_ascii=False))
        sys.exit(0)
    sys.exit(cmd_run(A))
