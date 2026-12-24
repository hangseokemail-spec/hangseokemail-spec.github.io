#!/usr/bin/env python3
"""계좌마다의 추천을 다시 볼 신호 → 협의체 → 추천 반영 (석스님 2026-12-24 "실적 발표나거나 어떤 매크로의 변화가 있다면 이것들이 연동되어 추천 종목이 바뀌는 형태로").

  python3 core/wealth/acct_watch.py scan --ledger L [--hub H]                 # 새 신호를 찾아 회의를 연다. 문(acct_gate.json)이 닫혀 있으면 찾은 것만 적는다
  python3 core/wealth/acct_watch.py tick --ledger L [--hub H]                 # 열린 회의를 다음 단계로
  python3 core/wealth/acct_watch.py run  --ledger L [--hub H]                 # 서버 작업 하나로: 기록(sync) → scan → tick → 화면 자료(build)
  python3 core/wealth/acct_watch.py open --ledger L --accounts a1,a5 --why "…" [--kind "첫 추천"]   # 손으로 여는 회의(문과 상관없음)

이 코드는 답을 정하지 않는다. 신호는 '회의를 연다'까지만 하고, 사고팔지는 Fable이 아스트라의 의견을 받은 뒤 정한다(JUDGE.md 21절).
바로 여는 것: 담긴 종목의 실적과 그 정정 · 현금 30% 신호의 켜짐과 꺼짐 · S&P 500에서 빠짐 · 하루 15% 넘는 하락(사실 확인) · 대세 협의체의 답이 바뀜 · 계좌 목적이 바뀜 · 미리 적은 예외에 걸려 남은 몫
토요일 정기 회의로 모으는 것: CPI·PCE·고용·FOMC · 시장국면 이름. 신호가 없어도 토요일마다 추천이 아직 맞는지 본다.
다른 앱의 답은 회의 자료로만 넣는다. 원천을 못 읽은 때는 '소식 없음'으로 치지 않고 status.json에 남긴다.

회의 순서(장부 wealth/acct/meet/<이름>/): ask.json·dossier.json → 아스트라·네온이 따로 답함 → Fable이 draft.json → 바꾸는 계좌가 있으면 아스트라가 그 초안을 검토
  → Fable이 decision.json(초안에서 비중을 고치면 다시 검토) → 그대로면 기록만, 바꾸면 Opus가 판단 파일을 씀 → acct.py sync가 검사해 기록 → applied.json
아스트라가 답하지 않으면 추천은 바뀌지 않고 그 계좌는 '다시 보는 중'으로 남는다.
공개 허브에 쓰는 일감에는 장부 경로만 적는다(종목·비중·계좌 없음).
"""
import argparse, datetime as dt, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402
import acct as A  # noqa: E402
import ports_council as PC  # noqa: E402

PR, D = A.PR, A.D


def _share_facts():
    """core/share/facts.py — 같은 이름의 파일이 다른 폴더에도 있어 자리를 짚어 읽는다."""
    import importlib.util as iu
    sp = iu.spec_from_file_location('share_facts', os.path.join(HERE, '..', 'share', 'facts.py'))
    m = iu.module_from_spec(sp)
    keep = list(sys.path)
    sp.loader.exec_module(m)
    sys.path[:] = keep
    return m


F = _share_facts()
CRASH = -15                         # 하루 이만큼(%) 떨어지면 무슨 일인지 확인하는 회의
WAIT_H = 3                          # 네온을 기다리는 시간. 아스트라는 올 때까지
AGAIN_H, STUCK_H = 4, 12            # 아스트라에게 다시 묻는 간격 · 이만큼 멈춰 있으면 고장 편지
WEEK_AT = 8                         # 토요일 이 시각부터 정기 회의
BUY_H = 6                           # 결정이 기록되고 이만큼 뒤에 끝나는 첫 장에서 사고팖(석스님이 보실 시간)


def p(L, *a):
    return A.pj(L, *a)


def digest(o):
    return hashlib.sha256(json.dumps(o, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def ts(s):
    return D.ts_of(s)


# ───────────── 신호 ─────────────
def last_recs(L):
    log = A.lines(L, 'log.jsonl')
    return {r['account']: r for r in log[:A.verify(log)]}


def moved(a, b):
    """앞서 본 값과 1% 넘게 달라진 칸이 있나 — 정정 공시. 새로 채워진 칸은 정정이 아님."""
    return [k for k, v in (b or {}).items() if isinstance(v, (int, float)) and isinstance((a or {}).get(k), (int, float)) and abs(v - a[k]) > max(abs(a[k]) * 0.01, 0.005)]


def signals(L, hub, now, facts, recs, seen, ctx, purpose, board, inside):
    """→ [(바로|토요일, 이름, 값, 신호)] 아직 회의에 올리지 않은 것. 신호 = {kind, line, num, src, t, accounts}."""
    out, held = [], {}
    for a, r in recs.items():
        for x in r['rows']:
            held.setdefault(x['t'], []).append(a)

    def add(when, key, val, kind, line, accts, num='', src='', t=None):
        if accts and seen.get(key) != val:
            out.append((when, key, val, {'key': key, 'kind': kind, 'line': line, 'num': num, 'src': src, 't': t, 'accounts': sorted(accts)}))
    for f in facts.get('facts') or []:
        if f.get('state') != F.ACTUAL or not f.get('in_at'):
            continue
        accts = held.get(f['on'], []) if f['kind'] == 'earn' else list(recs) if f['kind'] == 'macro' else []
        # 추천을 기록하기 전에 나온 것은 그 회의가 이미 본 것
        accts = [a for a in accts if ts(f['in_at']) > ts(recs[a]['logged']) and f['day'] >= (ts(recs[a]['logged']) - dt.timedelta(days=1)).date().isoformat()]
        if not accts:
            continue
        old, v = seen.get(f['id']), f.get('v') or {}
        line, src = F.words(f), f.get('url') or ''
        if f['kind'] == 'macro':
            add('week', f['id'], v if old is None or moved(old, v) else old, '매크로', line, accts, src=src)
        elif old is None:
            add('now', f['id'], v, '실적', line, accts, num=f"{v['rev_yoy']:+g}%" if v.get('rev_yoy') is not None else '', src=src, t=f['on'])
        elif moved(old, v):
            add('now', f['id'], v, '실적', line + ' (앞서 나온 숫자가 고쳐짐)', accts, src=src, t=f['on'])
    ma, us = ctx['ma'], [a for a, r in recs.items() if r['market'] == 'US']
    sw = A.risk_off(ma) if ma else []
    if sw and us:
        day, on = sw[-1]
        fresh = [a for a in us if A.close_at(day, 'US') > ts(recs[a]['logged'])]
        add('now', 'cash30', [day, on], '시장 국면', 'S&P 500의 한 주 마지막 종가와 50일선이 2주 연속 200일선 아래입니다. 현금을 30%로 늘릴지 정합니다.' if on else 'S&P 500의 한 주 마지막 종가가 2주 연속 200일선 위입니다. 현금을 다시 주식으로 채울지 정합니다.', fresh, num=day)
    if inside:
        for t, accts in held.items():
            if not D.is_kr(t) and t not in PC.ETF_LIKE | {'QQQM'} and t.replace('.', '-') not in inside:
                add('now', f'sp500:{t}', 'out', '바꿀 신호', f'{ctx["names"].get(t, t)}: S&P 500에서 빠졌습니다.', accts, t=t)
    for t, accts in held.items():
        s = sorted((d, b['a']) for d, b in (ctx['bars'].get(t) or {}).items() if A.close_at(d, 'KR' if D.is_kr(t) else 'US') <= now)[-6:]
        for (_, x), (d, y) in zip(s, s[1:]):
            fresh = [a for a in accts if A.close_at(d, recs[a]['market']) > ts(recs[a]['logged'])]
            if x and (y / x - 1) * 100 <= CRASH:
                add('now', f'crash:{t}:{d}', 1, '바꿀 신호', f'{ctx["names"].get(t, t)}: 하루에 {abs(y / x - 1) * 100:.0f}% 떨어졌습니다. 회사에 무슨 일이 있었는지 확인합니다.', fresh, num=f'{(y / x - 1) * 100:.0f}%', t=t)
    for a, r in recs.items():
        w = A.weights(r, ma) if r.get('alt') else None
        if w is not None and sum(w.values()) < sum(x['w'] for x in r['rows']) / 100 - 1e-6:
            add('now', f"rest:{r['id']}", 1, '바꿀 신호', '미리 정한 예외에 걸려 일부만 샀습니다. 남은 몫을 언제 살지 정합니다.', [a])
    for n in board.get('notes') or []:
        if n.get('on') == 'MARKET' and n.get('app') in ('stance', 'regime') and n.get('at'):
            fresh = [a for a, r in recs.items() if str(n.get('since') or '') > r['logged'][:10]]
            who = {'stance': '대세 협의체', 'regime': '시장국면'}[n['app']]
            add('now' if n['app'] == 'stance' else 'week', 'app:' + n['app'], n['k'], '시장 국면', f'{who}의 답이 바뀌었습니다: {n["k"]}', fresh)
    for a, x in (purpose.get('accounts') or {}).items():
        d = digest([[i['k'], i['v']] for i in x.get('items') or []])
        if a in recs and seen.get(f'purpose:{a}') is None:
            seen[f'purpose:{a}'] = d          # 처음 본 목적은 기준으로만 삼음
        add('now', f'purpose:{a}', d, '석스님 말씀', '이 계좌의 목적이 바뀌었습니다.', [a] if a in recs else [])
    return out


def problems(facts, ctx, inside, log_ok, now):
    """이번에 믿을 수 없는 원천 → 화면이 '모름'으로 보일 근거."""
    bad = F.stale(facts, now.isoformat()) if facts else ['사실 파일을 읽지 못함']
    if not ctx['ma'] or max(ctx['ma']) < PR.last_us_session(now).isoformat():
        bad.append('S&P 500 종가가 늦음')
    if not inside:
        bad.append('S&P 500 명단을 읽지 못함')
    if not log_ok:
        bad.append('추천 기록이 고쳐졌거나 빠짐')
    return bad


def scan(L, hub, now=None, fetch=True, ctx=None, facts=None, board=None, inside=None):
    now = now or B.now()
    gate = (B.load(os.path.join(hub, 'core', 'wealth', 'acct_gate.json'), {}) or {}).get('open') is True
    log = A.lines(L, 'log.jsonl')
    whole = A.verify(log) == len(log) and not A.rewound(L, log)
    recs, purpose = last_recs(L), B.load(p(L, 'purpose.json'), {}) or {}
    facts = facts if facts is not None else B.load(os.path.join(hub, 'core', 'share', 'facts.json'), {}) or {}
    board = board if board is not None else B.load(os.path.join(hub, 'core', 'share', 'board.json'), {}) or {}
    inside = PC.sp500_now() if inside is None else inside
    inside = inside if len(inside) > 480 or inside == {'시험'} else set()
    ctx = ctx or A.context(L, hub, log[:A.verify(log)], now, fetch)
    seen = B.load(p(L, 'seen.json'), {}) or {}
    got = signals(L, hub, now, facts, recs, seen, ctx, purpose, board, inside)
    bad = problems(facts, ctx, inside, whole, now)
    B.write(p(L, 'status.json'), {'at': B.stamp(now), 'open': gate, 'bad': bad, 'waiting': [s for _, _, _, s in got]}, mode=0o644)
    if not whole:
        B.alarm(hub, '계좌별추천-기록어긋남', '계좌별 추천 기록이 고쳐졌거나 빠져 새 추천과 회의를 멈춤', 'python3 core/wealth/acct.py check로 어긋난 줄을 찾아 장부의 앞 판에서 되살림', now)
        return None
    if not gate:
        return None
    busy = {a for m in A.meetings(L) for a in m['accounts']}
    sat = now.weekday() == 5 and now.hour >= WEEK_AT
    week = f"{PC.week_key(now.date())}" if sat else None
    weekly = bool(week) and not os.path.exists(p(L, 'meet', week, 'ask.json'))
    take, accounts = [], set()
    for when, key, val, s in got:
        if when == 'week' and not weekly:
            continue
        free = [a for a in s['accounts'] if a not in busy]
        if set(free) != set(s['accounts']):      # 열린 회의가 끝난 뒤 한 번에 — 일부만 먼저 본 것으로 치지 않게
            continue
        take.append((key, val, s))
        accounts |= set(free)
    if weekly:
        accounts |= {a for a in purpose.get('accounts') or {} if a not in busy}
    if not accounts:
        B.write(p(L, 'seen.json'), seen, mode=0o644)
        return None
    key = week if weekly else f'{now:%Y%m%d-%H%M}'
    sig = [s for _, _, s in take] + ([] if take or not weekly else [{'key': 'week', 'kind': '정기 회의', 'line': '새 신호는 없습니다. 추천이 아직 맞는지 다시 봅니다.', 'num': '', 'src': '', 't': None, 'accounts': sorted(accounts)}])
    open_meeting(L, hub, key, sorted(accounts), sig, now, ctx, bad)
    seen.update({k: v for k, v, _ in take})
    B.write(p(L, 'seen.json'), seen, mode=0o644)
    return key


# ───────────── 회의 ─────────────
FRAME = {'accounts': [{'account': 'a1', 'result': '그대로|바꿈|첫 추천', 'target': [{'ticker': 'XXX', 'pct': 20}], 'why': '이유 두세 문장, 숫자와 함께', 'against': '이 답에 대한 가장 센 반대', 'wrong_if': '틀렸다고 볼 신호(숫자·날짜)', 'p_not_hold': {'XXX': 0}}]}
REVIEW = {'accounts': [{'account': 'a1', 'ok': '찬성|반대', 'against': '반대하는 것(찬성이면 가장 걱정되는 것)', 'why': '근거 숫자', 'fix': '고친다면'}]}
RULES = """석스님 기준(어기면 반영되지 않는다)
- 앞으로 올 변화를 먼저 읽고, 해자와 실적으로 확인하고, 지금 주가가 그 값을 하는지 본다. 하루 가격으로 답을 뒤집지 않는다. 기계적 손절은 없다.
- 미국 계좌: S&P 500 안의 회사, 한 회사 20%까지. 국내 계좌(연금·ISA·IRP): 국내 상장 ETF만, 레버리지·인버스 없음. IRP는 위험자산 70%까지.
- 평소 주식 100%. 대세 하락이나 쇼크가 사실로 확인된 때만 현금 25~35%. 팔 때는 전부 또는 절반을 한 번에. 살 때는 첫 몫으로 최종의 절반을 사는 것이 석스님의 기본이다. 한 번에 다 사는 추천이면 그 이유를 size에 적는다.
- 스무 거래일 안에 산 것을 팔거나 판 것을 다시 사려면 처음 이유의 무엇이 사실로 틀렸는지 있어야 한다.
- 계좌의 목적(목표·기간·견딜 하락·담을 수 있는 것)에 맞춘다. asked가 false인 항목은 아직 석스님께 여쭙지 못한 짐작이니 그것에 기대어 위험을 키우지 않는다.
- 다른 앱의 답은 자료일 뿐이다. 답이 바뀌었다는 사실만으로 추천을 바꾸지 않는다. 바꾸지 않는 것도 이유가 있어야 한다.
- 자료의 bad에 있는 원천은 읽지 못한 것이다. 소식이 없는 것으로 치지 않는다."""


def dossier(L, hub, accounts, sig, now, ctx, bad):
    import subprocess
    log = A.lines(L, 'log.jsonl')
    recs, P = last_recs(L), B.load(p(L, 'purpose.json'), {}) or {}
    out, tick = {}, set()
    for a in accounts:
        r = recs.get(a)
        j = B.load(os.path.join(L, 'wealth', 'judgments', r['jid']), {}) or {} if r else {}
        w = A.weights(r, ctx['ma']) if r else None
        g = A.gap(L, a, r, w, ctx, now)
        tick |= {x['t'] for x in (r or {}).get('rows') or []} | ({x['t'] for x in g['rows'] if x['t'] != A.CASH})
        out[a] = {'kind': P['accounts'][a]['kind'], 'purpose': {k: P['accounts'][a].get(k) for k in ('line', 'items')}, 'rec': r and {k: r.get(k) for k in ('id', 'buy_day', 'rows', 'alt', 'cause')},
                  'why': A.why_of(j), 'now': g, 'trades': [[t, *v] for t, v in A.recent_trades([x for x in log if x['account'] == a]).items()]}
    look = ''
    try:
        look = subprocess.run([sys.executable, os.path.join(hub, 'core', 'share', 'board.py'), 'look', *sorted(tick), 'MARKET'], capture_output=True, text=True, timeout=120, cwd=hub).stdout[:60000]
    except (OSError, subprocess.TimeoutExpired):
        bad = bad + ['다른 앱의 자료를 읽지 못함']
    return {'at': B.stamp(now), 'accounts': out, 'signals': sig, 'bad': bad, 'ports': [{'port': x['port'], 'holdings': [[h['ticker'], h['weight']] for h in x['holdings']]} for x in PC.ports_of(L, hub)[0]], 'look': look}


def request(L, rid, who, prompt):
    B.write(os.path.join(L, 'wealth', 'council-req', rid + '.json'), {'id': rid, 'to': who, 'kind': 'council', 'want': 'json', 'prompt': prompt}, mode=0o644)


def answer(L, rid, who, sha):
    """통로가 넣어 준 답 → {accounts: […]} 또는 None. 다른 일감의 답이나 다른 판을 보고 한 답은 받지 않는다."""
    j = B.load(os.path.join(L, 'wealth', 'council-out', f'{rid}.{who}.json'))
    if not isinstance(j, dict) or j.get('id') not in (None, rid):
        return None
    for box in ('result', 'data'):
        if box in j and not j.get('accounts'):
            j = PC._parse(j[box]) or j
    rows = [x for x in j.get('accounts') or [] if isinstance(x, dict) and x.get('account')] if isinstance(j.get('accounts'), list) else []
    return {'accounts': rows, 'sha': sha} if rows and j.get('sha') == sha else None


def open_meeting(L, hub, key, accounts, sig, now, ctx, bad):
    d = dossier(L, hub, accounts, sig, now, ctx, bad)
    sha = digest(d)
    B.write(p(L, 'meet', key, 'dossier.json'), d, mode=0o644)
    q = (f'너는 개인 자산관리 협의체의 한 자리다. 아래 자료만 보고 계좌마다 추천을 그대로 둘지 바꿀지 독립으로 답하라. 다른 자리의 답은 보지 못한다.\n{RULES}\n'
         '계좌마다 답하고, 바꾸거나 첫 추천이면 target을 합 100으로(현금을 남기면 그만큼 적게) 적는다. 지금 답에 반대할 가장 센 이유도 꼭 쓴다.\n'
         f'답은 JSON 하나로만: {json.dumps({"sha": sha, **FRAME}, ensure_ascii=False)}\nsha는 그대로 돌려준다.\n\n# 자료\n{json.dumps(d, ensure_ascii=False)}')
    ids = {w: f'acct-{key.lower()}-{n}' for w, n in (('gpt', 'astra'), ('gemini', 'neon'))}
    for w, rid in ids.items():
        request(L, rid, w, q)
    B.write(p(L, 'meet', key, 'ask.json'), {'key': key, 'at': B.stamp(now), 'step': '의견', 'since': B.stamp(now), 'asked': B.stamp(now), 'accounts': accounts, 'signals': sig, 'sha': sha, 'ids': ids}, mode=0o644)


def names_in(rows):
    return {str(x.get('ticker')): x.get('pct') for x in rows or [] if isinstance(x, dict)}


def plan_errors(L, m, dec):
    """초안·결정의 모양. 하나라도 있으면 다음 단계로 가지 않는다."""
    rows = dec.get('accounts') if isinstance(dec, dict) else None
    rows = [x for x in rows if isinstance(x, dict)] if isinstance(rows, list) else []
    recs, bad = last_recs(L), []
    if dec.get('sha') != m['sha']:
        bad.append('다른 자료를 보고 쓴 결정')
    if 'fable' not in str(dec.get('by') or '').lower():
        bad.append('Fable이 정한 것이 아님')
    if sorted(str(x.get('account')) for x in rows) != sorted(m['accounts']):
        bad.append('계좌가 빠졌거나 겹침')
    for i, x in enumerate(rows, 1):
        r = recs.get(x.get('account'))
        if x.get('result') not in ('그대로', '바꿈', '첫 추천', '보류'):
            bad.append(f'{i}번째 계좌: 답이 그대로·바꿈·첫 추천·보류가 아님')
        elif not str(x.get('why') or '').strip() or not str(x.get('means') or '').strip():
            bad.append(f'{i}번째 계좌: 이유(why)나 이 계좌에 주는 뜻(means)이 없음')
        elif x['result'] in ('바꿈', '첫 추천') and not names_in(x.get('target')):
            bad.append(f'{i}번째 계좌: 새 비중이 없음')
        elif (x['result'] == '첫 추천') != (r is None) and x['result'] in ('바꿈', '첫 추천'):
            bad.append(f'{i}번째 계좌: 첫 추천인지 바꾸는 것인지 어긋남')
        elif x['result'] == '그대로' and r is None:
            bad.append(f'{i}번째 계좌: 추천이 없는데 그대로라고 함')
        if x.get('split') and __import__('judge_lint').split_shape(x['split']):
            bad.append(f'{i}번째 계좌: 갈린 의견(split)이 덜 채워짐')
    return bad


def changing(dec):
    return {x['account']: names_in(x.get('target')) for x in dec.get('accounts') or [] if x.get('result') in ('바꿈', '첫 추천')}


DEC = {'sha': '<ask.json의 sha>', 'by': 'fable', 'at': '…', 'accounts': [{'account': '…', 'result': '그대로|바꿈|첫 추천|보류', 'cause': {'kind': '|'.join(A.KINDS), 'line': '무엇이 달라졌나', 'num': '숫자', 'src': '주소', 'ids': ['신호 key']},
       'means': '그것이 이 계좌에 주는 뜻 한 문장', 'why': '결론의 이유 두세 문장', 'target': [{'ticker': '…', 'pct': 20, 'fit': '왜 이 계좌에 맞는가 한 줄(계좌마다 달라야 함)'}], 'cash_why': '현금을 남길 때만', 'safe': ['IRP에서 안전자산으로 분류된 종목코드'],
       'fit': {'ok': '닿음|못 미침|모름', 'line': '목적에 닿는지 한 문장'}, 'wrong_before': {'티커': '스무 거래일 안에 뒤집을 때 처음 이유의 틀린 사실'},
       'stocks': [{'ticker': '…', 'why': {'w': 20, 'grade': {'변화': '강함|보통|약함', '해자': '', '실적': '', '주가': ''}, 'change': '', 'moat': '', 'now': '', 'size': '', 'anti': [{'q': '가장 센 반대', 'a': '답', 'ok': '답이 됨|절반만 답이 됨|답이 약함'}], 'sell': '틀렸다고 볼 신호'}}],
       'split': [{'who': '아스트라|네온', 'on': '무엇을', 'ours': '우리 결정', 'say': '그 자리의 의견', 'why': '근거', 'not_taken': '채택하지 않은 이유'}], 'confidence': 0}]}


def task(L, hub, key, what, todo, model, now):
    rel = f'wealth/acct/meet/{key}'
    title = f'계좌별 추천 {what} {key}'
    return B.task_file(hub, 'b', title, f'# {title} (자동, 서버 core/wealth/acct_watch.py)\n- 보낸 곳: hq(서버 코드)\n- 받는 곳: b\n- 급함: 즉시\n- 할 때: 바로\n- 모델: {model}\n- 상한: 계정 B 사용량 약 6% 안 · API 0\n'
                       f'- 참조(비공개 장부): `{rel}/`\n- 할 일: {todo.format(rel=rel)}\n- 지킬 것: 이 일감과 결과 편지에 종목·비중·계좌를 쓰지 않는다. 정본 core/wealth/JUDGE.md 21절.\n', now)


def save(L, m):
    B.write(p(L, 'meet', m['key'], 'ask.json'), m, mode=0o644)


def step(L, m, name, now):
    m.update(step=name, since=B.stamp(now))
    save(L, m)


def again(L, m, now):
    """아스트라가 답하지 않으면 새 번호로 다시 묻는다. 옛 번호로 늦게 온 답도 같은 자료(sha)면 받는다."""
    if now - ts(m['asked']) < dt.timedelta(hours=AGAIN_H):
        return
    old = m['ids']['gpt']
    q = B.load(os.path.join(L, 'wealth', 'council-req', old + '.json'))
    if q:
        n = m.get('again', 0) + 1
        new = re.sub(r'-r\d+$', '', old) + f'-r{n}'
        B.write(os.path.join(L, 'wealth', 'council-req', new + '.json'), {**q, 'id': new}, mode=0o644)
        m.setdefault('old', []).append(old)
        m['ids']['gpt'], m['again'], m['asked'] = new, n, B.stamp(now)
        save(L, m)


def astra(L, m, sha):
    return next((a for rid in [m['ids']['gpt']] + m.get('old', []) for a in [answer(L, rid, 'gpt', sha)] if a), None)


def advance(L, hub, m, now):
    """한 회의를 한 단계 나아가게 한다 → 지금 단계 이름."""
    key, d = m['key'], lambda n: p(L, 'meet', m['key'], n)
    if m['step'] == '의견':
        a = astra(L, m, m['sha'])
        if not a:
            again(L, m, now)
            return m['step']
        n = answer(L, m['ids']['gemini'], 'gemini', m['sha'])
        if not n and now - ts(m['at']) < dt.timedelta(hours=WAIT_H):
            return m['step']
        B.write(d('seat_astra.json'), a, mode=0o644)
        B.write(d('seat_neon.json'), n or {'state': '불참'}, mode=0o644)
        task(L, hub, key, '초안', '`core/future/MOTTO.md`와 JUDGE.md 21절을 읽고 Fable 자리가 정한다. 장부 `{rel}/`의 dossier.json(목적·지금 추천·실제 보유·신호·다른 앱 자료)과 seat_astra.json·seat_neon.json을 읽고, 중요한 숫자는 원문(공시·회사 발표)에서 확인한 뒤 '
             '`{rel}/draft.json` **한 파일만** 쓴다. 사는 날은 쓰지 않는다(코드가 정함). 자리 의견과 다르면 split에 적는다. 자료를 믿을 수 없으면 result를 보류로. 모양: ' + json.dumps(DEC, ensure_ascii=False).replace('{', '{{').replace('}', '}}'), 'top', now)
        step(L, m, '초안', now)
    elif m['step'] in ('초안', '다시 검토'):
        name = 'draft.json'
        dec = B.load(d(name))
        if not dec or digest(dec) == m.get('reviewed_raw'):
            return m['step']
        bad = plan_errors(L, m, dec) or rule_errors(L, m, dec, now)
        if bad:
            return stop(L, hub, m, bad, now, dec, 'draft.json')
        ch = changing(dec)
        if not ch:
            B.write(d('decision.json'), dec, mode=0o644)
            return finish(L, hub, m, dec, now)
        sha = digest(ch)
        rid = f'acct-{key.lower()}-review{m.get("round", 0) + 1}'
        request(L, rid, 'gpt', f'아래는 네가 의견을 낸 회의의 최종안 초안이다. 바뀌는 계좌마다 이 비중과 이유에 구멍이 있는지 반박하라. 숫자가 틀렸거나 규칙을 어기거나 더 나은 답이 분명하면 반대, 아니면 찬성.\n{RULES}\n답은 JSON 하나로만: '
                f'{json.dumps({"sha": sha, **REVIEW}, ensure_ascii=False)}\nsha는 그대로 돌려준다.\n\n# 초안\n{json.dumps([x for x in dec["accounts"] if x["account"] in ch], ensure_ascii=False)}\n\n# 자료\n{json.dumps(B.load(d("dossier.json")), ensure_ascii=False)}')
        m.update(ids={**m['ids'], 'gpt': rid}, old=[], again=0, asked=B.stamp(now), round=m.get('round', 0) + 1, review_sha=sha, reviewed_raw=digest(dec))
        step(L, m, '검토', now)
    elif m['step'] == '검토':
        r = astra(L, m, m['review_sha'])
        if not r or {x['account'] for x in r['accounts']} < set(changing(B.load(d('draft.json')) or {})):
            again(L, m, now)
            return m['step']
        B.write(d('review.json'), r, mode=0o644)
        if all(str(x.get('ok')) == '찬성' for x in r['accounts']):
            B.write(d('decision.json'), B.load(d('draft.json')), mode=0o644)
            step(L, m, '결정', now)
            return advance(L, hub, m, now)
        task(L, hub, key, f'결정 {m["round"]}차', '아스트라가 초안에 반대했다. Fable 자리가 장부 `{rel}/`의 draft.json과 review.json을 읽고 최종으로 정해 `{rel}/decision.json` **한 파일만** draft.json과 같은 모양으로 쓴다. 반대를 받아들이지 않으면 split에 아스트라의 의견·근거·채택하지 않은 이유를 적는다. '
             '비중을 고치면 코드가 아스트라에게 다시 검토를 부탁한다.', 'top', now)
        step(L, m, '결정', now)
    elif m['step'] == '결정':
        dec = B.load(d('decision.json'))
        if not dec:
            return m['step']
        bad = plan_errors(L, m, dec) or rule_errors(L, m, dec, now)
        r = B.load(d('review.json'), {}) or {}
        said = {x['account'] for x in r.get('accounts') or [] if str(x.get('ok')) != '찬성'}
        for x in dec.get('accounts') or []:
            if x.get('account') in said and x.get('result') in ('바꿈', '첫 추천') and not any('아스트라' in str(s.get('who')) for s in x.get('split') or [] if isinstance(s, dict)):
                bad.append('아스트라가 반대한 계좌인데 split에 없음')
        if bad:
            return stop(L, hub, m, bad, now, dec, 'decision.json')
        ch, seen = changing(dec), changing(B.load(d('draft.json')) or {})
        if any(seen.get(a) != w for a, w in ch.items()):      # 아스트라가 보지 못한 비중 → 다시 검토
            if m['round'] >= 3:
                return stop(L, hub, m, ['세 번 고쳐도 합의한 비중이 없음'], now, dec, 'decision.json')
            B.write(d('draft.json'), dec, mode=0o644)
            os.remove(d('decision.json'))
            step(L, m, '다시 검토', now)
            return advance(L, hub, m, now)
        return finish(L, hub, m, dec, now)
    elif m['step'] == '반영':
        new, held = A.sync(L, hub, now)
        done = {r['account'] for r in A.lines(L, 'log.jsonl') if r['cause'].get('meet') == key}
        if set(m['change']) <= done:
            close(L, m, now)
    return m['step']


def stop(L, hub, m, bad, now, dec, name):
    """결정이 규칙에 어긋남 — 반영하지 않고 어긋난 곳을 장부에 적어 Fable에게 돌려보낸다. 같은 파일로 두 번 묻지 않고, 세 번째부터는 고장 편지."""
    sig = digest(dec)
    if m.get('stopped') != sig:
        m.update(stopped=sig, stops=m.get('stops', 0) + 1)
        save(L, m)
        B.write(p(L, 'meet', m['key'], 'errors.json'), {'at': B.stamp(now), 'file': name, 'errors': bad}, mode=0o644)
        if m['stops'] <= 3:
            task(L, hub, m['key'], f"고침 {m['stops']}차", f'Fable 자리가 쓴 `{{rel}}/{name}`이 규칙에 어긋나 멈췄다. 어긋난 곳은 `{{rel}}/errors.json`. 규칙을 피하려고 사실을 지어내지 말고, 규칙을 지키면서 다시 정해 같은 파일을 고쳐 쓴다. 지킬 수 없으면 result를 그대로나 보류로 한다.', 'top', now)
        else:
            B.alarm(hub, f"계좌별추천-멈춤-{m['key']}", f"계좌별 추천 회의 {m['key']}의 결정이 네 번 규칙에 어긋나 반영을 멈춤", f"장부 wealth/acct/meet/{m['key']}/errors.json을 보고 {name}을 고치면 이어서 반영됨", now)
    return '멈춤'


def buy_day(kind, now):
    """결정 뒤 BUY_H 시간이 지나 끝나는 첫 장 — 사람이 유리한 날을 고르지 못하게 코드가 정한다."""
    mk, d = 'US' if kind == 'us' else 'KR', now.date() - dt.timedelta(days=1)
    while not (A.is_open(d.isoformat(), mk) and A.close_at(d.isoformat(), mk) >= now + dt.timedelta(hours=BUY_H)):
        d += dt.timedelta(days=1)
    return d.isoformat()


def skeleton(L, m, x, kind, now):
    """결정 한 계좌 → 판단 파일의 뼈대."""
    of = lambda n: next((y for y in (B.load(p(L, 'meet', m['key'], n), {}) or {}).get('accounts') or [] if y['account'] == x['account']), {})   # noqa: E731
    said, first = of('review.json'), of('seat_astra.json')
    return {'at': B.stamp(now), 'account': x['account'], 'judge': 'Claude Fable', 'meet': m['key'], 'target': x['target'], 'buy_day': buy_day(kind, now), 'cause': {**(x.get('cause') or {}), 'means': x['means'], 'meet': m['key']},
            'fit': x.get('fit') or {'ok': '모름', 'line': ''}, 'stocks': x.get('stocks') or [], 'split': x.get('split') or [], 'why_all': [], 'chair': x['why'], 'confidence': x.get('confidence'), **{k: x[k] for k in ('cash_why', 'safe', 'wrong_before') if x.get(k)},
            'council': [{'seat': 1, 'model': '아스트라', 'verdict': f"{said.get('ok') or ''} {said.get('against') or first.get('why') or ''}".strip() or '의견 냄', 'p_not_hold': first.get('p_not_hold') or {}}, {'seat': 2, 'model': 'Fable', 'verdict': x['why']}]}


def rule_errors(L, m, dec, now):
    """바꾸는 계좌가 반영 때 걸릴 규칙을 미리 본다 — 결정이 끝난 뒤에 막히지 않게."""
    log, P, bad = A.lines(L, 'log.jsonl'), (B.load(p(L, 'purpose.json')) or {})['accounts'], []
    ch = [x for x in dec['accounts'] if x['result'] in ('바꿈', '첫 추천')]
    inside = PC.sp500_now() if any(P[x['account']]['kind'] == 'us' for x in ch) else set()
    for x in ch:
        mine = [r for r in log if r['account'] == x['account']]
        k = P[x['account']]['kind']
        bad += [f"{x['account']}: {e}" for e in A.errors(skeleton(L, m, x, k, now), k, mine[-1] if mine else None, A.recent_trades(mine), now, inside, A.names_of(L))]
    return bad


def finish(L, hub, m, dec, now):
    """그대로·보류는 기록만, 바꾸는 계좌는 판단 파일의 뼈대를 코드가 쓰고 Opus가 앱 문구만 채운다."""
    key, kinds = m['key'], {a: x['kind'] for a, x in (B.load(p(L, 'purpose.json')) or {}).get('accounts', {}).items()}
    had = {(x['account'], x.get('meet')) for x in A.lines(L, 'decisions.jsonl')}
    ch = [x for x in dec['accounts'] if x['result'] in ('바꿈', '첫 추천')]
    for x in dec['accounts']:
        if x in ch or (x['account'], key) in had:
            continue
        c = x.get('cause') or {}
        B.append_jsonl(p(L, 'decisions.jsonl'), {'account': x['account'], 'at': B.stamp(now), 'meet': key, 'kind': c.get('kind') or '정기 회의', 'cause': c, 'means': x['means'], 'why': x['why'], 'split': x.get('split') or [], 'held': x['result'] == '보류'})
    if not ch:
        close(L, m, now)
        return m['step']
    for x in ch:
        B.write(p(L, 'meet', key, f"new_{x['account']}.json"), skeleton(L, m, x, kinds[x['account']], now), mode=0o644)
    m['change'] = [x['account'] for x in ch]
    task(L, hub, key, '반영', '장부 `{rel}/new_*.json`은 협의체 결정을 코드가 옮긴 판단 파일의 뼈대다. Opus가 계좌마다 `wealth/judgments/<계좌>/<YYYYMMDD-HHMM>.json`을 만든다: 뼈대의 칸은 **한 글자도 바꾸지 말고** 그대로 두고, 앱이 쓰는 나머지 칸(headline·verdict·changed·stocks의 name·call·line·me·next_check 등, JUDGE.md 2절)만 결정에 맞춰 채운다. '
         '글은 core/polish/STYLE.md. `python3 core/wealth/judge_lint.py check <파일> --fix`를 통과시킨 뒤 장부에 올린다. 숫자가 틀려 보이면 고치지 말고 hq 편지로 되묻는다.', 'judge', now)
    step(L, m, '반영', now)
    return m['step']


def close(L, m, now):
    B.write(p(L, 'meet', m['key'], 'applied.json'), {'at': B.stamp(now), 'change': m.get('change') or []}, mode=0o644)
    step(L, m, '끝', now)


def tick(L, hub, now=None):
    now, out = now or B.now(), []
    for m in A.meetings(L):
        if not m.get('step'):
            continue
        was = m['step']
        s = advance(L, hub, m, now)
        out.append(s)
        if s == was and now - ts(m['since']) >= dt.timedelta(hours=STUCK_H):
            B.alarm(hub, f"계좌별추천-늦음-{m['key']}", f"계좌별 추천 회의 {m['key']}가 '{s}' 단계에서 {STUCK_H}시간 넘게 멈춰 있음", '아스트라 통로(장부 council-req·council-out)와 계정 B 일감함을 확인. 그동안 그 계좌는 화면에 다시 보는 중으로 나옴', now)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run', 'scan', 'tick', 'open'])
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--accounts', default='')
    ap.add_argument('--why', default='')
    ap.add_argument('--kind', default='정기 회의', choices=A.KINDS)
    ap.add_argument('--no-fetch', action='store_true')
    a = ap.parse_args()
    L, hub, now = os.path.realpath(a.ledger), os.path.realpath(a.hub), B.now()
    if a.cmd == 'run':
        new, held = A.sync(L, hub, now)
        key, s = scan(L, hub, now, fetch=not a.no_fetch), tick(L, hub, now)
        v = A.build(L, hub, B.now(), fetch=not a.no_fetch)
        old = B.load(p(L, 'view.json'), {}) or {}
        if {**old, 'made': 0} != {**v, 'made': 0}:
            B.write(p(L, 'view.json'), v, mode=0o644)
        print(f"계좌별 추천: 새 기록 {len(new)} · 막힘 {len(held)} · 새 회의 {key or '없음'} · 열린 회의 {len(s)}")
    elif a.cmd == 'tick':
        s = tick(L, hub, now)
        print(f'열린 회의 {len(s)}: ' + ', '.join(s))
    elif a.cmd == 'scan':
        key = scan(L, hub, now, fetch=not a.no_fetch)
        st = B.load(p(L, 'status.json'), {}) or {}
        print(f"새 회의 {key or '없음'} · 기다리는 신호 {len(st.get('waiting') or [])} · 못 읽은 원천 {len(st.get('bad') or [])}" + ('' if st.get('open') else ' · 문 닫힘'))
    else:
        accts = [x for x in a.accounts.split(',') if x]
        known = (B.load(p(L, 'purpose.json'), {}) or {}).get('accounts') or {}
        busy = {x for m in A.meetings(L) for x in m['accounts']}
        if not accts or not a.why or any(x not in known or x in busy for x in accts):
            sys.exit('계좌와 이유가 있어야 하고, 이미 회의 중인 계좌는 열 수 없음')
        ctx = A.context(L, hub, A.lines(L, 'log.jsonl'), now, not a.no_fetch)
        facts = B.load(os.path.join(hub, 'core', 'share', 'facts.json'), {}) or {}
        key = f'{now:%Y%m%d-%H%M}'
        open_meeting(L, hub, key, sorted(accts), [{'key': 'hand', 'kind': a.kind, 'line': a.why, 'num': '', 'src': '', 't': None, 'accounts': sorted(accts)}], now, ctx, problems(facts, ctx, PC.sp500_now(), True, now))
        print(f'회의 {key} 열림 · 계좌 {len(accts)}')


if __name__ == '__main__':
    main()
