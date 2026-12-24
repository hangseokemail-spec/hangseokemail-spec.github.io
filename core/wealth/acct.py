#!/usr/bin/env python3
"""계좌마다의 목적과 추천 — 기록·검사·채점·화면 자료 (석스님 2026-12-24 "내 계좌 목적에 맞게 … 온전히 나만의 자산관리사").

  python3 core/wealth/acct.py sync  --ledger L [--hub H] [--dry]   # 협의체가 새로 쓴 판단 파일을 검사해 추천 기록에 한 줄 더함
  python3 core/wealth/acct.py build --ledger L [--hub H] [--out F] [--no-fetch]   # 화면 자료 view.json
  python3 core/wealth/acct.py check --ledger L                     # 기록이 고쳐지지 않았나

이 코드는 추천을 만들지 않는다. 추천은 협의체(core/wealth/acct_watch.py가 열고 Fable이 정함)의 판단 파일에서만 온다. 규칙 글은 JUDGE.md 21절.
비공개 장부 wealth/acct/ — 종목·비중·계좌는 여기에만 있고, 이 코드의 출력에는 개수만 찍는다.
  purpose.json    계좌마다의 목적. 항목마다 근거와 '여쭈었나'(asked)
  log.jsonl       추천 기록. 덧붙이기만 한다. 줄마다 앞 줄의 지문(prev)과 제 지문(sha)이 있어 고치거나 지우면 check가 찾는다
  answers.jsonl   석스님이 목적의 빈칸에 답하신 것 {id, at, k, v, text, accounts[]}. sync가 purpose.json에 옮긴다
  decisions.jsonl 회의를 열었지만 그대로 두기로 한 기록
  meet/           열린 회의(acct_watch.py)
  view.json       화면이 읽는 파생본. 언제든 다시 만들 수 있다

판단 파일 wealth/judgments/<계좌>/<때>.json에서 추천으로 읽는 칸
  target[{ticker, pct, fit}]  비중(합이 100보다 작으면 나머지는 현금). fit = 왜 이 계좌에 맞는가 한 줄
  buy_day  사고파는 날(그 시장의 현지 날짜). 기록하는 시각에 아직 그날 장이 끝나지 않았어야 한다 — 지난 가격으로 산 것처럼 적을 수 없게
  cause{kind, line, num, src, ids[]}  왜 바꾸나 · alt[{on, test: below200, k}] 그날 종가가 조건에 걸리면 비중을 k배만(미리 적은 것만)
  fit{ok: 닿음|못 미침|모름, line}  이 추천이 계좌의 목적에 닿나 · wrong_before{티커: 처음 이유 가운데 사실로 틀린 것} 20거래일 안에 뒤집을 때

채점 규칙(추천·내 계좌·S&P 500 모두 같게): 원화, 배당은 다시 넣은 것으로, 사고판 금액의 0.1%를 비용으로, 세금은 셋 다 빼지 않음, 넣고 뺀 돈은 수익이 아님.
추천은 buy_day 종가에 산다. 종가가 앞 종가의 103%를 넘으면 석스님 주문 규칙(지정가)으로도 못 사므로 다음 장으로 넘긴다. 바뀐 종목만 사고팔고 분기마다 비중을 되돌리지 않는다.
"""
import argparse, datetime as dt, glob, hashlib, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'data'))
import wbase as B  # noqa: E402
import duel as D  # noqa: E402
import prices as PR  # noqa: E402

COST, CAP = D.COST, 1.03
SHORT, LONG = 63, 252      # 이 거래일 전에는 앞뒤도 말하지 않음 · 이만큼 쌓이기 전에는 '낫다'고 하지 않음
FLIP = 20                  # 이 거래일 안에 뒤집으려면 처음 이유가 사실로 틀렸다는 글이 있어야 함
MAX_ONE = 20               # 한 회사의 상한(%)
GRADES = ('변화', '해자', '실적', '주가')
MUST = ('years', 'fall', 'scope')      # 이 가운데 아직 여쭙지 않은 것이 있으면 추천은 '임시'로 표시
LEVEL = ('강함', '보통', '약함')
OK = ('답이 됨', '절반만 답이 됨', '답이 약함')
KINDS = ('첫 추천', '실적', '매크로', '시장 국면', '바꿀 신호', '정기 회의', '석스님 말씀')
CASH = '현금'


def pj(L, *a):
    return os.path.join(L, 'wealth', 'acct', *a)


def lines(L, name):
    return B.read_jsonl(pj(L, name))


# ───────────── 기록 ─────────────
def sha(row):
    return hashlib.sha256(json.dumps({k: v for k, v in row.items() if k != 'sha'}, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:20]


def verify(rows):
    """→ 앞에서부터 온전한 줄 수. 전체보다 작으면 그 줄부터 고쳐졌거나 빠졌다."""
    prev = ''
    for i, r in enumerate(rows):
        if r.get('prev') != prev or r.get('sha') != sha(r) or r.get('n') != i + 1:
            return i
        prev = r['sha']
    return len(rows)


def rewound(L, rows):
    """깃에 올라간 앞 판이 지금 기록의 앞부분과 같지 않으면 True — 마지막 줄을 지우거나 옛 백업으로 되돌린 것은 지문 사슬만으로는 못 찾는다."""
    import subprocess
    try:
        r = subprocess.run(['git', '-C', L, 'show', 'HEAD:wealth/acct/log.jsonl'], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return False
    old = [json.loads(x)['sha'] for x in r.stdout.splitlines() if x.strip()] if r.returncode == 0 else []
    return old != [x.get('sha') for x in rows][:len(old)]


def market(rows):
    return 'KR' if all(D.is_kr(r['t']) for r in rows) else 'US'


def close_at(day, mk):
    d = dt.date.fromisoformat(day)
    return dt.datetime(d.year, d.month, d.day, 15, 30, tzinfo=B.KST) if mk == 'KR' else PR.us_close_kst(d)


def is_open(day, mk):
    d = dt.date.fromisoformat(day)
    return PR.us_open(d) if mk == 'US' else d.weekday() < 5 and day not in PR.calendar().get('kr', {}).get('closed', {})


def between(a, b, mk):
    """a 다음 날부터 b까지 장이 열린 날 수."""
    d, n = dt.date.fromisoformat(a), 0
    while d.isoformat() < b:
        d += dt.timedelta(days=1)
        n += is_open(d.isoformat(), mk)
    return n


# ───────────── 판단 파일 검사 ─────────────
def rows_of(j):
    return [{'t': str(x.get('ticker')), 'w': x.get('pct'), **({'fit': x['fit']} if x.get('fit') else {})} for x in j.get('target') or [] if isinstance(x, dict)]


def why_of(j):
    return {str(s.get('ticker')): s['why'] for s in j.get('stocks') or [] if isinstance(s, dict) and isinstance(s.get('why'), dict)}


def why_errors(t, y):
    bad = []
    g = y.get('grade') if isinstance(y.get('grade'), dict) else {}
    if any(g.get(k) not in LEVEL for k in GRADES):
        bad.append(f'{t}: 네 칸(변화·해자·실적·주가) 등급이 덜 참')
    if any(not str(y.get(k) or '').strip() for k in ('change', 'moat', 'now', 'size', 'sell')):
        bad.append(f'{t}: 이유 글이 빠짐')
    a = y.get('anti')
    if not (isinstance(a, list) and a and all(isinstance(x, dict) and x.get('q') and x.get('a') and x.get('ok') in OK for x in a)):
        bad.append(f'{t}: 반대와 그 답이 빠짐')
    return bad


def seats_errors(j):
    bad = []
    if 'fable' not in str(j.get('judge') or '').lower() and '페이블' not in str(j.get('judge') or ''):
        bad.append('Fable이 정한 판단이 아님')
    astra = [c for c in j.get('council') or [] if isinstance(c, dict) and re.search(r'아스트라|astra', f"{c.get('seat')} {c.get('model')}", re.I)]
    if not any(str(c.get('verdict') or '').strip() and not re.search(r'불참|빠짐|못 부', str(c['verdict'])) for c in astra):
        bad.append('아스트라 의견이 없음')
    return bad


def errors(j, kind, last, sold, now, sp500, names):
    """판단 파일 하나를 추천으로 기록해도 되나 → 막는 이유들. kind 계좌 종류, last 앞 추천 줄(없으면 None),
    sold {티커: (방향, 그 매매를 한 날)} 요즘 사고판 것, names {티커: 이름}. 하나라도 있으면 앞 추천이 그대로 남는다."""
    import judge_lint as JL
    rows = rows_of(j)
    if not rows:
        return ['비중이 비었음']
    if any(not isinstance(r['w'], (int, float)) or isinstance(r['w'], bool) or not math.isfinite(r['w']) or r['w'] <= 0 for r in rows) or len({r['t'] for r in rows}) != len(rows):
        return ['비중에 숫자가 아니거나 0 이하이거나 겹친 종목이 있음']
    bad = seats_errors(j) + JL.split_check(j)
    tot, day = sum(r['w'] for r in rows), str(j.get('buy_day') or '')
    if tot > 100.01:
        bad.append('비중 합이 100을 넘음')
    if tot < 99.99 and not str(j.get('cash_why') or '').strip():
        bad.append('현금을 남기는 이유(cash_why)가 없음')
    kr = kind != 'us'
    if any(D.is_kr(r['t']) != kr for r in rows):
        bad.append('이 계좌에서 살 수 없는 종목이 있음')
    elif kr:
        if any(not names.get(r['t']) or re.search(r'레버리지|인버스|2X', names[r['t']], re.I) for r in rows):
            bad.append('이름을 모르거나 레버리지·인버스인 상품이 있음')
        if kind == 'irp':
            safe = set(j.get('safe') or [])
            if sum(r['w'] for r in rows if r['t'] not in safe) > 70.01:
                bad.append('IRP 위험자산이 70%를 넘음(안전자산은 safe 칸에 적은 것만 셈)')
    else:
        import ports_council as PC
        co = [r for r in rows if r['t'] not in PC.ETF_LIKE | {'QQQM'}]
        if not sp500:
            bad.append('S&P 500 명단을 읽지 못함')
        elif any(r['t'].replace('.', '-') not in sp500 for r in co):
            bad.append('S&P 500 밖의 회사가 있음')
        old = {r['t']: r['w'] for r in (last or {}).get('rows') or []}
        if any(r['w'] > max(MAX_ONE, old.get(r['t'], 0)) + 0.01 for r in co):
            bad.append(f'한 회사가 {MAX_ONE}%를 넘음')
    why = why_of(j)
    for r in rows:
        bad += why_errors(r['t'], why.get(r['t']) or {})
    mk = 'KR' if kr else 'US'
    try:
        if not is_open(day, mk):
            bad.append('사는 날(buy_day)이 장이 열리는 날이 아님')
        elif close_at(day, mk) <= now:
            bad.append('사는 날(buy_day)의 장이 이미 끝남 — 지난 가격으로 산 것처럼 적을 수 없음')
        elif between(now.date().isoformat(), day, mk) > 10:
            bad.append('사는 날(buy_day)이 열흘 넘게 남음')
    except ValueError:
        bad.append('사는 날(buy_day)이 없음')
        day = ''
    c = j.get('cause') if isinstance(j.get('cause'), dict) else {}
    if last and (c.get('kind') not in KINDS or not str(c.get('line') or '').strip()):
        bad.append('바꾸는 이유(cause)가 없음')
    if last:
        a, b = {r['t']: r['w'] for r in last['rows']}, {r['t']: r['w'] for r in rows}
        for t, w in a.items():
            n = b.get(t, 0)
            if n < w - 0.01 and n > 0 and abs(n / w - 0.5) > 0.03:
                bad.append(f'{t}: 줄일 때는 전부 또는 절반')
        said = j.get('wrong_before') if isinstance(j.get('wrong_before'), dict) else {}
        for t in set(a) | set(b):
            side = (b.get(t, 0) > a.get(t, 0)) - (b.get(t, 0) < a.get(t, 0))
            was = sold.get(t)
            if side and was and was[0] == -side and day and between(was[1], day, mk) <= FLIP and len(str(said.get(t) or '').strip()) < 15:
                bad.append(f'{t}: {FLIP}거래일 안에 뒤집으면서 처음 이유의 무엇이 사실로 틀렸는지 적지 않음')
    for x in j.get('alt') or []:
        if not (isinstance(x, dict) and x.get('test') in TESTS and isinstance(x.get('k'), (int, float)) and 0 < x['k'] < 1 and str(x.get('on') or '') < (day or '9')):
            bad.append('미리 적은 조건(alt)의 모양이 다름')
        elif PR.us_close_kst(dt.date.fromisoformat(x['on'])) <= now:
            bad.append('미리 적은 조건(alt)의 종가가 이미 나옴')
    return bad


def recent_trades(rows):
    """한 계좌의 추천 줄들 → {티커: (1 삼 | -1 팖, 그날)} 마지막 매매."""
    out, prev = {}, {}
    for r in rows:
        w = {x['t']: x['w'] for x in r['rows']}
        for t in set(prev) | set(w):
            d = w.get(t, 0) - prev.get(t, 0)
            if d:
                out[t] = (1 if d > 0 else -1, r['buy_day'])
        prev = w
    return out


def take_answers(L):
    """석스님이 화면이나 대화에서 답하신 목적(answers.jsonl: {id, at, k, v, text, accounts[]})을 purpose.json에 옮긴다. 한 번의 답이 여러 계좌에 함께 들어간다 → 바뀐 답 수."""
    P, n = B.load(pj(L, 'purpose.json'), {}) or {}, 0
    done = P.setdefault('answered', [])
    for x in lines(L, 'answers.jsonl'):
        v, accts = str(x.get('v') or '').strip(), x.get('accounts') or []
        if not x.get('id') or x['id'] in done or not v or len(v) > 200 or not x.get('at'):
            continue
        for a in accts:
            for i in (P.get('accounts') or {}).get(a, {}).get('items') or []:
                if i['k'] == x.get('k'):
                    i.update(v=v, asked=True, src={'date': str(x['at'])[:10], 'by': '석스님', 'text': str(x.get('text') or v)[:300]})
        done.append(x['id'])
        n += 1
    if n:
        B.write(pj(L, 'purpose.json'), P, mode=0o644)
    return n


def names_of(L):
    out = dict((B.load(os.path.join(L, 'wealth', 'screen.json'), {}) or {}).get('names') or {})
    for v in ((B.load(os.path.join(L, 'wealth', 'db', 'holdings.json'), {}) or {}).get('accounts') or {}).values():
        for h in v.get('holdings') or []:
            out.setdefault(h['ticker'], h.get('name') or h['ticker'])
    return out | (B.load(pj(L, 'purpose.json'), {}) or {}).get('names', {})


def newest(L, a):
    """그 계좌의 비중(target)이 든 가장 새 판단 파일 → (jid, 내용) 또는 None."""
    for f in sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', a, '*.json')), reverse=True):
        j = B.load(f, {}) or {}
        if rows_of(j):
            return f'{a}/{os.path.basename(f)}', j
    return None


def sync(L, hub, now=None, dry=False):
    """→ (더한 줄, {계좌: 막힌 이유}). 막힌 판단은 held.json에 남아 화면이 '다시 보는 중'이 된다."""
    import ports_council as PC
    now = now or B.now()
    if not dry:
        take_answers(L)
    P, log = B.load(pj(L, 'purpose.json'), {}) or {}, lines(L, 'log.jsonl')
    if verify(log) != len(log) or rewound(L, log):
        return [], {'기록': ['추천 기록이 고쳐졌거나 빠짐 — 새 추천을 더하지 않음']}
    sp, names, new, held = None, names_of(L), [], {}
    for a, p in (P.get('accounts') or {}).items():
        mine, got = [r for r in log if r['account'] == a], newest(L, a)
        if not got or any(r['jid'] == got[0] for r in mine):
            continue
        jid, j = got
        if mine and jid < mine[-1]['jid']:
            continue
        if p['kind'] == 'us' and sp is None:
            sp = PC.sp500_now()
        bad = errors(j, p['kind'], mine[-1] if mine else None, recent_trades(mine), now, sp, names)
        if j.get('meet'):      # 회의에서 정한 것을 옮긴 판단 파일은 결정과 한 글자도 달라선 안 됨
            d = B.load(pj(L, 'meet', str(j['meet']), f'new_{a}.json'), {}) or {}
            if any(j.get(k) != d.get(k) for k in ('target', 'cause', 'split', 'fit', 'buy_day', 'cash_why', 'safe', 'wrong_before')) or why_of(j) != why_of(d):
                bad.append('협의체 결정과 판단 파일이 다름')
        elif any(a in (m.get('accounts') or []) for m in meetings(L)):
            bad.append('회의가 열려 있는데 회의를 거치지 않은 판단')
        if bad:
            held[a] = {'jid': jid, 'why': bad}
            continue
        rows = rows_of(j)
        c = j.get('cause') or {'kind': '첫 추천', 'line': str(j.get('changed') or j.get('headline') or '')}
        r = {'n': len(log) + 1, 'id': f"{a}-{os.path.basename(jid)[:-5]}", 'account': a, 'logged': now.isoformat(timespec='seconds'), 'jid': jid,
             'market': market(rows), 'buy_day': j['buy_day'], 'rows': rows, 'cause': c, **({'alt': j['alt']} if j.get('alt') else {}), 'prev': log[-1]['sha'] if log else ''}
        r['sha'] = sha(r)
        log.append(r)
        new.append(r)
    if not dry:
        for r in new:
            B.append_jsonl(pj(L, 'log.jsonl'), r)
        if held or os.path.exists(pj(L, 'held.json')):
            if (B.load(pj(L, 'held.json'), {}) or {}) != held:
                B.write(pj(L, 'held.json'), held, mode=0o644)
    return new, held


# ───────────── 시장 신호(현금 30%) ─────────────
def averages(px):
    """[(날짜, 종가)] → {날짜: (종가, 50일선, 200일선)}"""
    c, out = [x for _, x in px], {}
    for i in range(199, len(c)):
        out[px[i][0]] = (c[i], sum(c[i - 49:i + 1]) / 50, sum(c[i - 199:i + 1]) / 200)
    return out


def below200(ma, day):
    """그날 종가와 50일선이 모두 200일선 아래였나. 그날 종가가 아직 없으면 None."""
    v = ma.get(day)
    return None if v is None else v[0] < v[2] and v[1] < v[2]


TESTS = {'below200': below200}


def risk_off(ma):
    """주 마지막 종가로 본 현금 30% 신호의 바뀜 [(날짜, 켜짐?)] — 24·28번: 둘 다 200일선 아래로 두 주 연속이면 켜짐, 종가가 200일선 위로 두 주 연속이면 꺼짐."""
    wk = []
    for d in sorted(ma):
        x = dt.date.fromisoformat(d)
        nxt = x + dt.timedelta(days=1)
        while not PR.us_open(nxt):
            nxt += dt.timedelta(days=1)
        if nxt.isocalendar()[:2] != x.isocalendar()[:2]:      # 그 주의 마지막 거래일
            wk.append(d)
    on, out = False, []
    for a, b in zip(wk, wk[1:]):
        if not on and below200(ma, a) and below200(ma, b):
            on = True
            out.append((b, True))
        elif on and all(ma[d][0] > ma[d][2] for d in (a, b)):
            on = False
            out.append((b, False))
    return out


# ───────────── 채점 ─────────────
def weights(r, ma):
    """추천 줄의 실제 비중 — 미리 적은 조건에 걸리면 k배(나머지는 현금). 조건의 종가를 아직 모르면 None."""
    w = {x['t']: x['w'] / 100 for x in r['rows']}
    for x in r.get('alt') or []:
        hit = TESTS[x['test']](ma, x['on'])
        if hit is None:
            return None
        if hit:
            w = {t: v * x['k'] for t, v in w.items()}
    return w


def walk(evs, ticks, px, raw, fx):
    """추천 한 계좌를 날마다 따라간다. evs [(사는 날, {티커: 비중})], ticks 그 시장이 열린 날들, px 배당을 다시 넣은 종가, raw 그대로의 종가, fx {날: 원/달러 또는 1}.
    → {날: (원화 가치, {티커·현금·비용: 그날 번 돈}, {티커·현금: 비중})}. 처음 가치 = 1. 시세가 빈 날에서 멈춘다."""
    units, cash, out, want, prev, plan, k = {}, 0.0, {}, {}, None, [], 0
    for i, d in enumerate(ticks):
        if not k and evs[0][0] > d:
            continue
        got = {}
        if prev:
            for t, u in units.items():
                if d not in px.get(t, {}):
                    return out
                got[t] = u * (px[t][d] * fx[d] - px[t][prev] * fx[prev])
            got[CASH] = cash * (fx[d] - fx[prev])
        else:
            cash = 1 / fx[d]
        while k < len(evs) and evs[k][0] <= d:
            new = evs[k][1]
            for t in set(want) | set(new):
                a, b = want.get(t, 0), new.get(t, 0)
                if b < a - 1e-9 and t in units:      # 줄인 만큼만 판다
                    if d not in px.get(t, {}):
                        return out
                    u = units[t] * (1 - b / a)
                    units[t] -= u
                    if b <= 0:
                        units.pop(t)
                    v = u * px[t][d]
                    cash += v * (1 - COST)
                    got['비용'] = got.get('비용', 0) - v * COST * fx[d]
            plan = [(t, new[t] - want.get(t, 0)) for t in new if new[t] > want.get(t, 0) + 1e-9] + [x for x in plan if x[0] in new and new[x[0]] == want.get(x[0])]
            want, k = new, k + 1
        if plan:
            if any(d not in px.get(t, {}) for t in list(units) + [t for t, _ in plan]):
                return out
            nav = cash + sum(u * px[t][d] for t, u in units.items())
            spend = max(0.0, cash - nav * max(0.0, 1 - sum(want.values())))
            tot, left = sum(x for _, x in plan), []
            for t, x in plan:
                before = max((q for q in raw[t] if q < d), default=None)
                if before and raw[t][d] > raw[t][before] * CAP:      # 지정가로도 못 삼 → 다음 장에
                    left.append((t, x))
                    continue
                v = spend * x / tot
                units[t] = units.get(t, 0) + v * (1 - COST) / px[t][d]
                cash -= v
                got['비용'] = got.get('비용', 0) - v * COST * fx[d]
            plan = left
        now = {t: u * px[t][d] for t, u in units.items()} | {CASH: cash}
        out[d] = (sum(now.values()) * fx[d], got, {t: x / sum(now.values()) for t, x in now.items()})
        prev = d
    return out


def cash_said(L, a):
    """그 계좌의 현금을 석스님이 알려 주신 때와 금액 [(때, {통화: 금액})] — 없으면 빈 목록(현금을 모르는 계좌)."""
    out = []
    for p in sorted(glob.glob(os.path.join(L, 'wealth', 'db', 'daily', '*.json'))) + [os.path.join(L, 'wealth', 'db', 'holdings.json')]:
        j = B.load(p, {}) or {}
        v = (((j.get('book') or j).get('accounts') or {}).get(a)) or {}
        c = {k: float(x) for k, x in (v.get('cash') or {}).items() if isinstance(x, (int, float))}
        at = v.get('updated') or (os.path.basename(p)[:10] + 'T09:00' if p.endswith('.json') and 'daily' in p else None)
        if c and at and (not out or out[-1][1] != c):
            out.append((D.ts_of(at), c))
    return out


def real(r, said, clk, fxs):
    """장부로 본 실제 계좌 → [(칸, 그 칸의 수익률, {티커: 몫})], 현금을 아나. r은 duel.account_rows의 결과."""
    at = [dt.datetime.fromisoformat(k + 'T15:30').replace(tzinfo=B.KST) for k, _, _ in clk]
    known = [c for t, c in said if t <= at[0]]
    cash = dict(known[-1]) if known else None
    out = []
    for i in range(1, len(r['pnl']) + 1):
        f0, f1, flow, base = fxs[clk[i - 1][1]], fxs[clk[i][1]], r['flow'][i - 1], r['base'][i - 1]
        got = {t: v[i - 1] for t, v in r['by'].items() if v[i - 1]}
        add = max(0.0, flow)
        if cash is None:
            got_cash = next((c for t, c in said if at[i - 1] < t <= at[i]), None)
        else:
            usd = cash.get('USD', 0)
            base += cash.get('KRW', 0) + usd * f0
            got[CASH] = usd * (f1 - f0)
            krw = cash.get('KRW', 0) - flow
            if krw < 0:
                usd, krw = usd + krw / f1, 0
            add = max(0.0, -usd * f1)      # 현금보다 많이 샀으면 그만큼 새로 넣은 돈
            cash = {'KRW': krw, 'USD': max(0.0, usd)}
            got_cash = next((c for t, c in reversed(said) if at[i - 1] < t <= at[i]), None)
        if got_cash is not None:
            cash = dict(got_cash)
        den = base + add
        out.append((i, sum(got.values()) / den if den > 0 else 0.0, {t: x / den for t, x in got.items()} if den > 0 else {}))
    return out, bool(said)


def chain(steps):
    """[(수익률, {티커: 몫})] → (처음이 100인 줄, {티커: 더한 몫(%p)}) — 몫을 모두 더하면 마지막 값 − 100."""
    v, by = [100.0], {}
    for r, g in steps:
        for t, x in g.items():
            by[t] = by.get(t, 0) + v[-1] * x
        v.append(v[-1] * (1 + r))
    return v, by


def drop(v):
    top, low = v[0], 0.0
    for x in v:
        top = max(top, x)
        low = min(low, x / top - 1)
    return round(low * 100, 1)


def band(a, b):
    """우연히 벌어질 수 있는 폭(%p) — 두 줄의 하루 차이가 흩어진 크기 × √날 수 × 1.96. 스무 날이 안 되면 None."""
    d = [math.log(a[i] / a[i - 1]) - math.log(b[i] / b[i - 1]) for i in range(1, len(a))]
    if len(d) < 20:
        return None
    m = sum(d) / len(d)
    return round(1.96 * math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1) * len(d)) * 100, 1)


def perf(a, log, ctx, L):
    """추천·실제·S&P 500을 같은 칸에 놓는다. log는 이 계좌의 온전한 추천 줄들."""
    clk, fxs, bars, ma, books = ctx['clk'], ctx['fxs'], ctx['bars'], ctx['ma'], ctx['books']
    rules = {'fx': '셋 다 원화로 바꿔 셉니다.', 'div': '배당은 셋 다 다시 넣은 것으로 셉니다.', 'cost': '사고판 금액의 0.1%를 비용으로 뺍니다. 세금은 셋 다 빼지 않았습니다.', 'need': SHORT, 'long': LONG}
    first = log[0]['buy_day']
    wait = {'state': '시작 전', 'start': first, 'n': 0, 'days': [], 'rec': [], 'mine': [], 'spy': [], **rules}
    mk, evs = log[0]['market'], []
    for r in log:
        w = weights(r, ma)
        if w is None:
            break
        if evs and evs[-1][0] >= r['buy_day']:      # 사기 전에 다시 정한 추천은 앞 것을 대신함
            evs.pop()
        evs.append((r['buy_day'], w))
    if not evs or not clk:
        return wait
    names = {t for _, w in evs for t in w}
    px = {t: {d: b['a'] for d, b in (bars.get(t) or {}).items()} for t in names | {'SPY'}}
    raw = {t: {d: b['c'] for d, b in (bars.get(t) or {}).items()} for t in names}
    us = sorted(d for d in px['SPY'] if d in ctx['fxd'])
    last = clk[-1]
    ticks = [k for k, _, ok in clk if ok] if mk == 'KR' else [d for d in us if d <= last[1]]
    fx = {k: 1.0 for k in ticks} if mk == 'KR' else ctx['fxd']
    nav = walk(evs, ticks, px, raw, fx)
    key = (lambda c: c[0]) if mk == 'KR' else (lambda c: c[1])
    i0 = next((i for i, c in enumerate(clk) if nav and key(c) >= min(nav)), None)
    if i0 is None:
        return wait
    # 추천
    n1 = i0
    while n1 + 1 < len(clk) and key(clk[n1 + 1]) in nav:
        n1 += 1
    order, steps = sorted(nav), []
    for i in range(i0 + 1, n1 + 1):
        v0, g = nav[key(clk[i - 1])][0], {}
        for d in order:
            if key(clk[i - 1]) < d <= key(clk[i]):
                for t, x in nav[d][1].items():
                    g[t] = g.get(t, 0) + x / v0
        if i == i0 + 1:      # 첫날 사는 비용은 첫 칸에서
            c0 = nav[key(clk[i0])][1].get('비용', 0)
            g = {t: x * v0 / (v0 - c0) for t, x in g.items()}
            g['비용'] = g.get('비용', 0) + c0 / (v0 - c0)
        steps.append((sum(g.values()), g))
    rec, rby = chain(steps)
    # S&P 500
    s = [px['SPY'].get(u, 0) * fxs[u] for _, u, _ in clk[i0:n1 + 1]]
    spy = [100.0] + [100 * x / s[0] * (1 - COST) for x in s[1:]]
    out = {'start': clk[i0][0], 'buy_day': evs[0][0], 'days': [c[0] for c in clk[i0:n1 + 1]], 'rec': [round(x, 3) for x in rec], 'spy': [round(x, 3) for x in spy], 'mine': [], **rules}
    # 실제 — 산 날의 가격 차이는 첫 칸 앞에서 끝나므로 한 칸 앞에서부터 따라가 현금만 맞춘다
    mby, known = {}, False
    if a in books:
        j0 = max(0, i0 - 1)
        sub = clk[j0:n1 + 1]
        r, _ = D.account_rows(books[a], ctx['avgs'].get(a) or [], ctx['fills'], bars, sub, fxs)
        got, known = real(r, cash_said(L, a), sub, fxs)
        mine, mby = chain([(x, g) for i, x, g in got if i > i0 - j0])
        out['mine'] = [round(x, 3) for x in mine]
        e, start = r['edge'], next((x for x in (r['base'][k] + r['flow'][k] for k in range(i0 - j0 - 1, len(r['base'])) if k >= 0) if x > 0), 0)
        if start:      # 산 날의 차이는 '종가부터'라는 같은 규칙 때문에 내 수익률에 들어 있지 않고, 그 뒤 매매의 차이는 들어 있음
            out['fill'] = {'day1': round(sum(e[:i0 - j0]) / start * 100, 2), 'after': round(sum(e[i0 - j0:]) / start * 100, 2)}
        out['apart'] = apart(L, a, books[a], clk[i0:n1 + 1], fxs, bars, {key(c): nav[key(c)][2] for c in clk[i0:n1 + 1]}, key, ctx['names'])
    else:
        out['mine_why'] = '장부의 매매 기록이 지금 보유와 맞지 않아 실제 수익률을 계산하지 못했습니다.'
    n = min(len(rec), len(out['mine']) or len(rec)) - 1
    out['n'], out['cash_known'] = n, known
    nm = ctx['names']
    out['by'] = sorted(({'t': t, 'name': nm.get(t, t), 'rec': round(rby.get(t, 0), 2), 'mine': round(mby.get(t, 0), 2), 'diff': round(rby.get(t, 0) - mby.get(t, 0), 2)}
                        for t in set(rby) | set(mby) if abs(rby.get(t, 0)) + abs(mby.get(t, 0)) >= 0.005), key=lambda x: -abs(x['diff']))
    out['dd'] = {'rec': drop(rec[:n + 1]), 'spy': drop(spy[:n + 1]), 'mine': drop(out['mine'][:n + 1]) if out['mine'] else None}
    out['won100'] = {k: round(out[k][n] * 10000) for k in ('rec', 'mine', 'spy') if len(out[k]) > n}
    out['ready'] = {'short': day_after(clk, i0, SHORT), 'long': day_after(clk, i0, LONG)}
    out['band'] = {'mine': band(rec[:n + 1], out['mine'][:n + 1]) if out['mine'] else None, 'spy': band(rec[:n + 1], spy[:n + 1])}
    out['keep'] = kept_as_was(L, a, log[0]['logged'], books.get(a), clk[i0:n1 + 1], fxs, bars)
    if n >= 1 and out['mine']:      # 날마다의 차이가 추천이 움직인 크기의 10분의 1도 안 되면 추천대로 들고 계신 것
        go = [rec[i] / rec[i - 1] - 1 for i in range(1, n + 1)]
        off = [x - (out['mine'][i] / out['mine'][i - 1] - 1) for i, x in enumerate(go, 1)]
        same = sum(map(abs, off)) <= 0.1 * sum(map(abs, go)) and max(map(abs, off)) < 0.005
    else:
        same = False
    out['state'] = '같이 가는 중' if same else '기록 짧음' if n < SHORT else '앞뒤만' if n < LONG else '판정 가능'
    out['ahead'] = verdict(out, n)
    if out['ahead'].endswith('나음'):
        out['note'] = '1년 남짓의 기록으로 본 잠정 평가입니다. 3년은 지나야 실력인지 운인지 가려집니다.'
    return out


def kept_as_was(L, a, at, book, clk, fxs, bars):
    """첫 추천 직전에 들고 있던 것을 그대로 두었다면(처음 = 100). 장부로 알 수 없으면 빈 목록 — '추천에 따라 바꾼 것이 도움이 되었나'의 비교 상대."""
    if not book or not clk:
        return []
    t0, q = D.ts_of(at), dict(book['first'][1])
    for st in book['steps']:
        if st[0] <= t0:
            q.update({t: n for t, (_, n) in st[2].items()})
    c = next((x for t, x in reversed(cash_said(L, a)) if t <= t0), {})

    def one(t, i, f):
        k, u, _ = clk[i]
        b = (bars.get(t) or {}).get(k if D.is_kr(t) else u)
        return b and b[f] * (1 if D.is_kr(t) else fxs[u])
    q, out = {t: n for t, n in q.items() if n > 0}, []
    for i in range(len(clk)):
        if any(not one(t, i, 'a') for t in q):
            break
        out.append(sum(n * one(t, 0, 'c') * one(t, i, 'a') / one(t, 0, 'a') for t, n in q.items()) + c.get('KRW', 0) + c.get('USD', 0) * fxs[clk[i][1]])
    return [round(100 * x / out[0], 3) for x in out] if out and out[0] > 0 else []


def apart(L, a, book, clk, fxs, bars, rec, key, nm):
    """추천과 다르게 들고 있던 때 [{t, name, side 덜 담음|더 담음, from, to(지금도면 None), avg(%p)}] — 비중 차이가 3%p를 넘은 날이 이어진 동안을 한 줄로."""
    q, steps, said, days = dict(book['first'][1]), list(book['steps']), cash_said(L, a), []
    for k, u, _ in clk:
        at = dt.datetime.fromisoformat(k + 'T15:30').replace(tzinfo=B.KST)
        while steps and steps[0][0] <= at:
            q.update({t: n for t, (_, n) in steps.pop(0)[2].items()})
        c = next((x for t, x in reversed(said) if t <= at), {})
        v = {CASH: c.get('KRW', 0) + c.get('USD', 0) * fxs[u]}
        for t, n in q.items():
            b = (bars.get(t) or {}).get(k if D.is_kr(t) else u)
            if n > 0 and not b:
                return []
            if n > 0:
                v[t] = n * b['c'] * (1 if D.is_kr(t) else fxs[u])
        tot = sum(v.values())
        r = rec[key((k, u, _))]
        days.append((k, {t: (v.get(t, 0) / tot if tot else 0) * 100 - r.get(t, 0) * 100 for t in set(v) | set(r)}))
    out = []
    for t in sorted({t for _, x in days for t in x}):
        run = None
        for k, x in days + [(None, {})]:
            d = x.get(t, 0)
            side = '더 담음' if d > 3 else '덜 담음' if d < -3 else None
            if run and side != run['side']:
                out.append({'t': t, 'name': nm.get(t, t), 'side': run['side'], 'from': run['days'][0], 'to': run['days'][-1] if k else None, 'avg': round(sum(run['v']) / len(run['v']), 1)})
                run = None
            if side:
                run = run or {'side': side, 'days': [], 'v': []}
                run['days'].append(k)
                run['v'].append(d)
    return sorted(out, key=lambda x: (x['to'] is not None, -abs(x['avg'])))


def verdict(p, n):
    """추천이 내 계좌보다 어떤가: 모름 | 추천이 앞섬 | 내가 앞섬 | 비슷함(우연의 폭 안) | 추천이 나음 | 내가 나음. '나음'은 LONG이 지나고, 폭을 넘고, 더 깊이 떨어지지도 않은 때만."""
    if not p['mine'] or n < SHORT or p['state'] == '같이 가는 중' or p['band']['mine'] is None:
        return '모름'
    d = p['rec'][n] - p['mine'][n]
    if abs(d) <= p['band']['mine']:
        return '비슷함'
    won, lost = ('rec', 'mine') if d > 0 else ('mine', 'rec')
    sure = n >= LONG and p['cash_known'] and p['dd'][won] >= p['dd'][lost] - 1
    return ('추천' if d > 0 else '내') + ('이 ' if d > 0 else '가 ') + ('나음' if sure else '앞섬')


def day_after(clk, i0, n):
    """시작 칸에서 n거래일 뒤의 날짜."""
    if i0 + n < len(clk):
        return clk[i0 + n][0]
    return D.ahead(clk[-1][0], i0 + n - len(clk) + 1)[-1]


# ───────────── 화면 자료 ─────────────
def gap(L, a, r, w, ctx, now):
    v = (((B.load(os.path.join(L, 'wealth', 'db', 'holdings.json'), {}) or {}).get('accounts') or {}).get(a)) or {}
    clk, fxs, bars, nm = ctx['clk'], ctx['fxs'], ctx['bars'], ctx['names']
    if not clk:
        return {'asof': None, 'cash': None, 'rows': [], 'reason': '시세나 환율을 읽지 못해 지금 비중을 계산하지 못했습니다.'}
    k, u, _ = clk[-1]
    val, miss = {}, []
    for h in v.get('holdings') or []:
        t = h['ticker']
        b = bars.get(t) or {}
        d = max((x for x in b if x <= (k if D.is_kr(t) else u)), default=None)
        if d is None:
            miss.append(t)
            continue
        val[t] = val.get(t, 0) + float(h['qty']) * b[d]['c'] * (1 if D.is_kr(t) else fxs[u])
    c = v.get('cash') or {}
    cash = sum(float(x) * (fxs[u] if q == 'USD' else 1) for q, x in c.items() if q in ('KRW', 'USD'))
    tot = sum(val.values()) + cash
    if miss or tot <= 0:
        return {'asof': k, 'cash': None, 'rows': [], 'reason': '시세가 빠진 종목이 있어 지금 비중을 계산하지 못했습니다.' if miss else '보유 기록이 없습니다.'}
    now_w = {t: x / tot * 100 for t, x in val.items()}
    if c:
        now_w[CASH] = cash / tot * 100
    rec = {t: x * 100 for t, x in (w or {}).items()}
    if rec and sum(rec.values()) < 99.9:
        rec[CASH] = 100 - sum(rec.values())
    rows = [{'t': t, 'name': nm.get(t, t), 'rec': round(rec.get(t, 0), 1) if r else None, 'now': round(now_w.get(t, 0), 1),
             'diff': round(now_w.get(t, 0) - rec.get(t, 0), 1) if r else None} for t in sorted(set(rec) | set(now_w), key=lambda t: (-rec.get(t, 0), -now_w.get(t, 0)))]
    if not r:
        why = ''
    elif close_at(r['buy_day'], r['market']) > now:
        d = dt.date.fromisoformat(r['buy_day'])
        why = f'추천은 {d.month}월 {d.day}일에 사는 것입니다. 그 전이라 지금은 비중이 다릅니다.'
    elif max((abs(x['diff']) for x in rows), default=0) <= 3:
        why = '추천과 거의 같게 들고 계십니다.'
    else:
        why = '추천과 다르게 들고 계십니다. 아래 수익률은 두 쪽을 따로 셉니다.'
    return {'asof': k, 'cash': bool(c), 'rows': rows, 'reason': why}


def moves(prev, r, nm):
    a, b = {x['t']: x['w'] for x in (prev or {}).get('rows') or []}, {x['t']: x['w'] for x in r['rows']}
    return [{'t': t, 'name': nm.get(t, t), 'a': a.get(t, 0), 'b': b.get(t, 0)} for t in list(b) + [t for t in a if t not in b] if a.get(t, 0) != b.get(t, 0)]


def earn_days(hub, names, today):
    """담긴 종목의 다음 실적 발표일 {티커: (날짜, 장 전·장 뒤)}."""
    out = {}
    for f in ('earnings_cal.json', 'earnings_cal_ahead.json'):
        d = B.load(os.path.join(hub, 'core', 'data', f), {}) or {}
        c = d.get('cols') or []
        for x in d.get('rows') or []:
            x = dict(zip(c, x))
            if x.get('symbol') in names and x.get('date', '') >= today and x['date'] < out.get(x['symbol'], ('9',))[0]:
                out[x['symbol']] = (x['date'], (d.get('hour_codes') or {}).get(x.get('hour'), '미정'))
    return out


def watch(L, hub, r, j, ctx, now):
    """이 추천을 바꿀 수 있는 다음 일정과 바꾸는 기준."""
    out, nm = [], ctx['names']
    if not r:
        return out
    why, held = why_of(j), [x['t'] for x in r['rows']]
    blind = any(re.match('calendar|radar|press|사실', x) for x in (B.load(pj(L, 'status.json'), {}) or {}).get('bad') or [])      # 실적 원천을 못 읽은 동안은 '아직'이라 하지 않음
    days = earn_days(hub, set(held), now.date().isoformat())
    for t in held:
        d = days.get(t)
        out.append({'date': d and d[0], 'kind': '실적', 't': t, 'what': f'{nm.get(t, t)} 실적 발표' + (f' ({d[1]})' if d and d[1] != '미정' else ''), 'line': (why.get(t) or {}).get('sell') or '',
                    'th': None, 'now': (why.get(t) or {}).get('now') or '', 'asof': r['logged'][:10], 'state': '아직' if d and not blind else '모름'})
    ma = ctx['ma']
    if ma and r['market'] == 'US':
        d = max(ma)
        c, m50, m200 = ma[d]
        sw = risk_off(ma)
        on = bool(sw and sw[-1][1])
        pct = lambda x: f"{abs(x / m200 - 1) * 100:.1f}% {'위' if x >= m200 else '아래'}"   # noqa: E731
        out.append({'date': None, 'kind': '시장 국면', 't': None, 'what': '현금을 30%로 늘리는 신호',
                    'line': 'S&P 500의 한 주 마지막 종가와 50일선이 모두 200일선 아래인 상태가 2주 이어지면 켜집니다.' if not on else 'S&P 500의 한 주 마지막 종가가 2주 연속 200일선 위로 오면 꺼지고, 주식을 다시 100%로 채웁니다.',
                    'th': '200일선', 'now': f'종가는 200일선보다 {pct(c)}, 50일선은 {pct(m50)}', 'asof': d, 'state': '닿음' if on else '가까움' if min(c, m50) < m200 * 1.01 else '아직'})
    for e in (B.load(os.path.join(L, 'wealth', 'cal.json'), {}) or {}).get('events') or []:
        if e.get('kind') == 'macro' and e.get('date', '') >= now.date().isoformat():
            out.append({'date': e['date'], 'kind': '매크로', 't': None, 'what': e.get('title') or '', 'line': '숫자가 나오면 다음 회의에서 이 추천에 주는 뜻을 따집니다.', 'th': None, 'now': '', 'asof': None, 'state': '아직'})
    return sorted(out, key=lambda x: x['date'] or '9')


def context(L, hub, log, now, fetch=True, bars=None):
    """시세·시계·장부를 한 번만 읽는다."""
    books, bad = D.load_books(L, sold_out=True)
    for a, b in books.items():
        b['id'] = a
    names = {t for b in books.values() for t in b['first'][1]} | {t for b in books.values() for s in b['steps'] for t in s[2]} | {x['t'] for r in log for x in r['rows']} | {'SPY', 'KRW=X'}
    start = min([r['buy_day'] for r in log] + [now.date().isoformat()])
    d0 = (dt.date.fromisoformat(start) - dt.timedelta(days=10)).isoformat()
    since = (dt.date.fromisoformat(d0) - dt.timedelta(days=15)).isoformat()
    if bars is None:
        bars = D.load_bars(hub, names, since, fetch)
        g = PR.get_daily(['^GSPC'], since=(now.date() - dt.timedelta(days=800)).isoformat(), app='wealth-acct', allow_fetch=fetch).get('^GSPC') or []
        us = PR.last_us_session(now).isoformat()
        idx = [(b['date'], b['close']) for b in g if b.get('close') and b['date'] <= us]
        # 시세 창고가 비었거나 늦으면 허브가 따로 모아 둔 환율·지수로 — 둘 다 같은 원천의 확정 종가
        fx2, sp2 = D._px_raw(hub, 'FX_USDKRW') or {}, D._px_raw(hub, 'IDX_GSPC') or {}
        if fx2 and max(fx2) > max(bars.get('KRW=X') or {'': 0}):
            bars['KRW=X'] = {d: {'c': c, 'a': c, 'o': c, 'lo': c, 'hi': c} for d, c in fx2.items() if d >= since} | (bars.get('KRW=X') or {})
        if sp2 and max(sp2) > (idx[-1][0] if idx else ''):
            idx = sorted(({d: c for d, c in sp2.items() if d <= us} | dict(idx)).items())
    else:
        idx = sorted((d, b['c']) for d, b in (bars.get('^GSPC') or {}).items())
    fxd, rate, last = {}, bars.get('KRW=X') or {}, None
    for d in sorted(set(rate) | set(bars.get('SPY') or {})):
        last = (d, rate[d]['c']) if d in rate else last
        if last and (dt.date.fromisoformat(d) - dt.date.fromisoformat(last[0])).days <= 4:
            fxd[d] = last[1]
    clk = []
    for c in D.clock(d0, now):
        if c[1] not in fxd or c[1] not in (bars.get('SPY') or {}):
            break
        clk.append(c)
    return {'books': books, 'bad': bad, 'bars': bars, 'clk': clk, 'fxs': fxd, 'fxd': fxd, 'ma': averages(idx), 'names': names_of(L), 'avgs': D.load_avgs(L),
            'fills': B.read_jsonl(os.path.join(L, 'wealth', 'db', 'fills.jsonl'))}


def meetings(L):
    """열려 있는 회의 [{key, at, accounts, signals}]."""
    out = []
    for p in sorted(glob.glob(pj(L, 'meet', '*', 'ask.json'))):
        if not os.path.exists(os.path.join(os.path.dirname(p), 'applied.json')):
            out.append(B.load(p, {}) or {})
    return out


def build(L, hub, now=None, fetch=True, bars=None):
    now = now or B.now()
    P, log = B.load(pj(L, 'purpose.json'), {}) or {}, lines(L, 'log.jsonl')
    good = verify(log)
    safe, ctx = log[:good], None
    ctx = context(L, hub, safe, now, fetch, bars)
    nm, held, kept, opened = ctx['names'], B.load(pj(L, 'held.json'), {}) or {}, lines(L, 'decisions.jsonl'), meetings(L)
    out = {}
    for a, p in (P.get('accounts') or {}).items():
        mine = [r for r in safe if r['account'] == a]
        r = mine[-1] if mine else None
        j = B.load(os.path.join(L, 'wealth', 'judgments', r['jid']), {}) or {} if r else {}
        w = weights(r, ctx['ma']) if r else None
        here = [m for m in opened if a in (m.get('accounts') or [])]
        ch = [{'at': x['logged'], 'kind': x['cause'].get('kind'), 'cause': {k: x['cause'].get(k) or '' for k in ('line', 'num', 'src')}, 'result': '바꿈', 'status': '반영함', 'means': x['cause'].get('means') or '',
               'moves': moves(q, x, nm), 'why': jj.get('headline') or '', 'split': jj.get('split') or []}
              for q, x in zip([None] + mine, mine) for jj in [B.load(os.path.join(L, 'wealth', 'judgments', x['jid']), {}) or {}]]
        ch += [{'at': x['at'], 'kind': x.get('kind'), 'cause': x.get('cause') or {}, 'result': '그대로', 'status': '반영했고 그대로', 'means': x.get('means') or '', 'moves': [], 'why': x.get('why') or '', 'split': x.get('split') or []}
               for x in kept if x.get('account') == a]
        ch += [{'at': m['at'], 'kind': s.get('kind'), 'cause': {k: s.get(k) or '' for k in ('line', 'num', 'src')}, 'result': '보는 중', 'status': '아직 반영 전', 'means': '', 'moves': [], 'why': '', 'split': []}
               for m in here for s in m.get('signals') or [] if a in s.get('accounts', [a])]
        rec = {'state': '준비 중'}
        if r:
            hit = [s for m in here for s in m.get('signals') or [] if a in s.get('accounts', [a])]
            state = '다시 보는 중' if hit or a in held or good != len(log) else '추천'   # alt 조건의 종가를 기다리는 것은 다시 보는 것이 아님
            y = why_of(j)
            rows = [{'t': x['t'], 'name': nm.get(x['t'], x['t']), 'w': round((w or {}).get(x['t'], x['w'] / 100) * 100, 1), 'fit': x.get('fit') or (y.get(x['t']) or {}).get('fit') or '', 'hit': any(x['t'] == s.get('t') for s in hit)} for x in r['rows']]
            days = [x for x in watch(L, hub, r, j, ctx, now) if x['date'] and x['kind'] == '실적']
            rec = {'state': state, 'id': r['id'], 'jid': r['jid'], 'at': r['logged'], 'date': r['logged'][:10], 'buy_day': r['buy_day'], 'conf': j.get('confidence'), 'headline': j.get('headline') or '',
                   'fit': j.get('fit') or {'ok': '모름', 'line': ''}, 'rows': rows, 'cash': round(100 - sum(x['w'] for x in rows), 1), 'why': {'tickers': y, 'all': j.get('why_all') or []}, 'split': j.get('split') or [],
                   'stop': state == '다시 보는 중', 'unasked': [x['label'] for x in p.get('items') or [] if x.get('k') in MUST and not x.get('asked')],
                   'alt': r.get('alt') or [], 'next': {'date': days[0]['date'], 'what': days[0]['what']} if days else None}
        jid = r['jid'] if r else (sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', a, '*.json'))) or [''])[-1].replace(os.path.join(L, 'wealth', 'judgments', ''), '')
        day = re.search(r'/(\d{4})(\d\d)(\d\d)', jid)      # 모든 탭이 함께 읽을 판단 한 건 — 추천이 있으면 추천이 된 판단, 없으면 가장 새 판단
        out[a] = {'judged': {'jid': jid or None, 'date': '-'.join(day.groups()) if day else None}, 'purpose': {k: p.get(k) for k in ('line', 'items')}, 'rec': rec, 'gap': gap(L, a, r, w, ctx, now), 'changes': sorted(ch, key=lambda x: x['at'], reverse=True)[:40],
                  'watch': watch(L, hub, r, j, ctx, now), 'perf': perf(a, mine, ctx, L) if mine else {'state': '시작 전', 'start': None, 'n': 0, 'days': [], 'rec': [], 'mine': [], 'spy': []}}
    return {'v': 1, 'made': B.stamp(now), 'accounts': out, **({'broken': '추천 기록이 고쳐졌거나 빠졌습니다. 그 뒤의 추천과 채점은 확인이 끝날 때까지 멈춥니다.'} if good != len(log) else {})}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['sync', 'build', 'check'])
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--out')
    ap.add_argument('--no-fetch', action='store_true')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    L, hub = os.path.realpath(a.ledger), os.path.realpath(a.hub)
    if a.cmd == 'check':
        log = lines(L, 'log.jsonl')
        n = verify(log)
        back = rewound(L, log)
        print(f'추천 기록 {len(log)}줄 · ' + ('앞서 올린 기록보다 줄었거나 다름' if back else '온전함' if n == len(log) else f'{n + 1}번째 줄부터 어긋남'))
        sys.exit(back or n != len(log))
    if a.cmd == 'sync':
        new, held = sync(L, hub, dry=a.dry)
        print(f'추천 기록: 더함 {len(new)} · 막힘 {len(held)}')
        for x in held.values() if a.dry else []:
            print('  ' + ' / '.join(x['why'] if isinstance(x, dict) else x))
        return
    v = build(L, hub, fetch=not a.no_fetch)
    p = a.out or pj(L, 'view.json')
    old = B.load(p, {}) or {}
    if {**old, 'made': 0} != {**v, 'made': 0}:
        B.write(p, v, mode=0o644)
    print(f"계좌별 추천 자료: 계좌 {len(v['accounts'])} · 추천 있음 {sum(x['rec']['state'] != '준비 중' for x in v['accounts'].values())}")


if __name__ == '__main__':
    main()
