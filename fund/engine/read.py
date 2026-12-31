#!/usr/bin/env python3
"""새 어닝콜을 두 AI에게 읽히는 일을 저절로 맡긴다(12/25 석스님 "코드로 자동화할 수 있는 곳들은 최대한 그리 해").

  read.py ask   --ledger L [--write]        가격이 맞는데 새 어닝콜을 읽지 않은 회사를 찾아 계정 B에 일감을 쓴다(서버, 어닝콜 수집 바로 뒤)
  read.py check --ledger L T …              읽은 답(장부 fund/reads/<T>-<날짜>.json)의 모양과 순서 검사
  read.py merge --ledger L T …              검사를 넘은 답을 moat.json에 넣는다. 결론(solid·split·check)은 코드가 정한다

읽고 판단하는 것은 AI, 고르고 잇고 맞추는 것은 코드다. 무엇을 어떻게 묻는지는 READ.md. 어닝콜 전문과 답 원본은 비공개 장부에만 둔다."""
import argparse
import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
KST = dt.timezone(dt.timedelta(hours=9))
MOAT, ASKED = os.path.join(HERE, 'moat.json'), os.path.join(HERE, 'read_asked.json')
BATCH, AGAIN = 6, 4                 # 한 일감에 담는 회사 수, 답이 안 오면 며칠 뒤 다시 맡기는가
SAY = ('pass', 'check', 'fail')
D = dt.date.fromisoformat


def J(p, default=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(p, d):
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def calls(L):
    """{티커: (날짜, 장부 안 경로)}. 받아 둔 어닝콜 전문 가운데 가장 새 것"""
    out = {}
    for d in ('digest/calls', 'fund/digest/calls'):
        for p in glob.glob(os.path.join(L, d, '20??-??-??-*.json')):
            day, t = os.path.basename(p)[:10], os.path.basename(p)[11:-5]
            if t not in out or day > out[t][0]:
                out[t] = (day, os.path.relpath(p, L))
    return out


def need(hub=HUB, moat=None):
    """가격이 맞아 어닝콜 확인이 답을 정하는 회사 → {티커: (이름, 앞서 읽은 날 또는 None, 새 분기를 기다리는가)}"""
    M = moat if moat is not None else (J(MOAT) or {}).get('t') or {}
    rows = (J(os.path.join(hub, 'fund', 'index.json')) or {}).get('rows') or []
    return {r['t']: (r['n'], (M.get(r['t']) or {}).get('call'), r.get('rk') in ('none', 'old')) for r in rows if r.get('st') == 'ok' and (r.get('why') == 'moat' or r.get('entry') == 'buy')}


def due(L, hub=HUB, moat=None):
    """(맡길 것 {티커: (이름, 날짜, 경로)}, 읽어야 하는데 전문이 없는 티커)"""
    have, go, miss = calls(L), {}, []
    for t, (n, was, stale) in need(hub, moat).items():
        c = have.get(t)
        if c and (not was or (D(c[0]) - D(was)).days > 20):
            go[t] = (n, *c)
        elif stale:
            miss.append(t)
    return go, sorted(miss)


LETTER = """# 펀더멘털 저울: 새 어닝콜 {n}곳을 두 AI가 읽기 ({ts})

- 마감: {end} KST
- 보낸 곳: 서버 코드 fund/engine/read.py
- 모델: 클로드 자리는 judge 등급, 아스트라 자리는 스킬 seoks-cli-agents 순서로 부른 GPT
- 결과: 비공개 장부 seoks-ledger `fund/reads/<티커>-<날짜>.json`. 어닝콜 전문과 답 원본은 공개 저장소에 올리지 않는다

## 할 일
`fund/engine/READ.md`를 먼저 끝까지 읽고 그대로 한다. 회사와 장부 안의 어닝콜 전문:
{rows}

1. 회사마다 클로드의 답을 먼저 쓰고 시각과 함께 장부에 커밋한 다음 아스트라의 답을 받는다.
2. `python3 fund/engine/read.py check --ledger <장부> {ts2}`가 모두 '맞음'이면 `merge`로 바꿔 한 번 더 돌린다.
3. `python3 fund/tests/test_when.py`를 돌리고 `fund/engine/moat.json`만 커밋한다. 화면은 다음 fund-daily가 만든다.
"""


def ask(L, now, write=False, hub=HUB):
    go, miss = due(L, hub)
    old = J(ASKED) or {}
    new = {t: v for t, v in go.items() if not ((o := old.get(t)) and o['call'] == v[1] and (now.date() - D(o['at'][:10])).days < AGAIN)}
    part = sorted(new, key=lambda t: new[t][1])[:BATCH]                      # 오래 기다린 것부터
    if part and write:
        p = os.path.join(hub, 'core/signal/a-takeover/inbox', f'{now:%Y%m%d-%H%M}-금융-어닝콜-읽기.md')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(LETTER.format(n=len(part), ts=', '.join(part), ts2=' '.join(part), end=f'{now + dt.timedelta(days=1):%Y-%m-%d %H:%M}', rows='\n'.join(f'- {new[t][0]}({t}): {new[t][1]} · `{new[t][2]}`' for t in part)))
        save(ASKED, {**{t: o for t, o in old.items() if (now.date() - D(o['at'][:10])).days < 120}, **{t: {'call': new[t][1], 'at': now.isoformat(timespec='minutes')} for t in part}})
    return part, sorted(set(new) - set(part)), miss


# ── 답 맞추기 ──
def answers(r, k):
    x = r.get(k) or {}
    return [q.get('a') for q in x.get('q') or []]


def bad(r):
    """읽은 답 한 장의 틀린 곳"""
    out = []
    try:
        D(r['call'])
        at = {k: dt.datetime.fromisoformat(r[k]['at']) for k in ('me', 'as_')}
        if not at['me'] < at['as_']:
            out.append('클로드의 답을 잠근 시각이 아스트라의 답보다 늦다')
    except (KeyError, TypeError, ValueError):
        return ['call, me.at, as_.at이 있어야 한다']
    for k in ('me', 'as_'):
        a = answers(r, k)
        if len(a) != 3 or any(x not in SAY for x in a):
            out.append(f'{k}: 세 물음에 {" · ".join(SAY)} 가운데 하나씩')
    if out:
        return out
    if solid(r, ''):
        if not r.get('brief'):
            out.append('둘 다 통과면 가장 센 반대 brief를 적는다')
        for k in ('me2', 'as_2'):
            if len(answers(r, k)) != 3 or any(x not in SAY for x in answers(r, k)):
                out.append(f'{k}: 둘 다 통과면 가장 센 반대를 보고 한 번 더 답한다')
    s = r.get('say') or {}
    if len(s.get('q') or []) != 3 or any(not q.get('text') for q in s.get('q') or []):
        out.append('say.q: 화면에 쓸 세 문장')
    out += [f'say.{k} 빔' for k in ('line', 'against', 'up') if not s.get(k)]
    g = s.get('signal') or {}
    if not (g.get('what') and g.get('by') and isinstance(g.get('p'), int) and 0 <= g['p'] <= 100):
        out.append('say.signal: what, by, p(0~100)')
    return out


def solid(r, n):
    return all(answers(r, k + n) == ['pass'] * 3 for k in ('me', 'as_'))


def entry(r):
    """moat.json 한 칸. 결론은 여기서만 정한다"""
    two = solid(r, '')                                                       # 첫 답이 모두 통과면 두 번째 답이 마지막 답이다
    me, as_ = (answers(r, k + ('2' if two else '')) for k in ('me', 'as_'))
    ok = {'클로드': me == ['pass'] * 3, '아스트라': as_ == ['pass'] * 3}
    a = 'solid' if all(ok.values()) else 'split' if any(ok.values()) else 'check'
    s = r['say']
    one = lambda x, y: x if x == y else 'split' if 'pass' in (x, y) else 'check'  # noqa: E731
    return {'call': r['call'], 'a': a, 'who': next((k for k, v in ok.items() if v), None) if a == 'split' else None, 'line': s['line'],
            'q': [{'a': one(x, y), 'me': x, 'as_': y, 'text': q['text'], 'src': q.get('src'), 'other': q.get('other') if x != y else None} for x, y, q in zip(me, as_, s['q'])],
            'against': s['against'], 'signal': {k: s['signal'][k] for k in ('what', 'by', 'p')}, 'up': s['up'], 'brief': r.get('brief'),
            **({'first': {'me': answers(r, 'me'), 'as_': answers(r, 'as_')}} if two else {}), 'at': r['as_']['at'][:16]}   # 'seen'은 상대의 결론을 먼저 전해 들은 답에만 쓴다(SCORING.md)


def found(L, t):
    fs = sorted(glob.glob(os.path.join(L, 'fund/reads', f'{t}-20??-??-??.json')))
    return J(fs[-1]) if fs else None


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('do', choices=('ask', 'check', 'merge'))
    a.add_argument('t', nargs='*')
    a.add_argument('--ledger', required=True)
    a.add_argument('--write', action='store_true')
    x = a.parse_args()
    if x.do == 'ask':
        part, rest, miss = ask(x.ledger, dt.datetime.now(KST), x.write)
        print(f"맡김 {', '.join(part) or '없음'} · 다음 회차 {', '.join(rest) or '없음'} · 전문을 기다림 {', '.join(miss) or '없음'}")
        return
    M, no = J(MOAT), 0
    for t in x.t:
        r = found(x.ledger, t)
        b = bad(r) if r else ['읽은 답이 없음']
        was = (M['t'].get(t) or {}).get('call')
        if not b and was and r['call'] < was:
            b = [f'이미 더 새 어닝콜({was})을 읽었다']
        print(f"{t}: {' / '.join(b) or '맞음'}")
        no += bool(b)
        if x.do == 'merge' and not b:
            M['t'][t] = entry(r)
    if x.do == 'merge':
        save(MOAT, M)
    sys.exit(bool(no))


if __name__ == '__main__':
    main()
