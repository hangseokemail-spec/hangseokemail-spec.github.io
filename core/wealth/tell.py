#!/usr/bin/env python3
"""자산관리사의 판단이 바뀌면 텔레그램에 자세히 (2026-12-31 석스님 "추천이 바뀌거나 하는 게 생기거나 뭘 사라 마라 하는 게 생기면 자세히 안내").

  python3 core/wealth/tell.py run --ledger <seoks-ledger>     서버 작업 wealth-tell. 장부 wealth/acct/view.json을 읽기만 한다. AI를 부르지 않는다
      계좌마다 추천이 바뀐 줄(changes)에서 아직 안 알린 것을 gate.py '추천' 칸으로 옮겨 석스님 1:1 대화로 보낸다. 처음 켤 때 있던 것은 본 것으로 친다.

판단을 새로 만들지 않는다. 판단하는 작업이 멈춰 있으면 알릴 것도 생기지 않는다. 종목과 비중은 1:1 대화에만 가고 저장소와 작업 기록에는 건수만 남는다."""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'notify'))
import gate  # noqa: E402


def num(x):
    return f'{float(x or 0):g}%'


def act(m):
    a, b = float(m.get('a') or 0), float(m.get('b') or 0)
    n = m.get('name') or m.get('t')
    return f'{n} 새로 사기({num(b)})' if not a else f'{n} 모두 팔기' if not b else f'{n} {"더 사기" if b > a else "줄이기"}({num(a)}에서 {num(b)}로)'


def card(name, c, rec):
    """바뀐 줄 하나 → 칸. 사고팔 것이 없으면 None(그대로 두기로 한 회의는 상황실과 앱에만)."""
    mv = [m for m in c.get('moves') or [] if float(m.get('a') or 0) != float(m.get('b') or 0)]
    if not mv:
        return None
    cause = c.get('cause') or {}
    sp = [f"{s.get('who')}: {s.get('say')}" + (f" (따르지 않은 까닭: {s['not_taken']})" if s.get('not_taken') else '') for s in c.get('split') or [] if s.get('say')]
    nx = (rec or {}).get('next') or {}
    return {'종목': ', '.join(m.get('name') or m.get('t') for m in mv), '계좌': name,
            '앞 판단': '\n'.join(f"{m.get('name') or m.get('t')} {num(m.get('a')) if float(m.get('a') or 0) else '담지 않음'}" for m in mv),
            '새 판단': '\n'.join(map(act, mv)) if len(mv) > 1 else act(mv[0]),
            '이유': '\n'.join(dict.fromkeys(filter(None, [cause.get('line'), c.get('why'), c.get('means')]))),
            '숫자': ' '.join(filter(None, [str(cause.get('num') or ''), f"(출처: {cause['src']})" if cause.get('src') and cause.get('num') else ''])) or '이 판단에는 숫자가 적혀 있지 않습니다. 근거를 더 보신 뒤 움직이시기를 권합니다.',
            '반대': '\n'.join(sp[:3]) or '반대 의견이 적혀 있지 않습니다.',
            '다시 볼 때': ' '.join(filter(None, [nx.get('date'), nx.get('what')])) or '정해 두지 않았습니다.'}


def rows(L):
    """[(열쇠, 계좌 이름, 바뀐 줄, 지금 추천)]"""
    v = gate._load(os.path.join(L, 'wealth', 'acct', 'view.json'), {}) or {}
    A = gate._load(os.path.join(L, 'wealth', 'db', 'accounts.json'), {}) or {}
    names = {a.get('id'): a.get('name') for a in (A.get('accounts') if isinstance(A, dict) else A) or []}
    return [(f"{a}|{c.get('at')}|{c.get('kind')}", names.get(a) or a, c, d.get('rec')) for a, d in (v.get('accounts') or {}).items() for c in d.get('changes') or []]


def run(L):
    R = rows(L)
    with gate.state() as s:
        first = 'wealth' not in s
        seen = set(s.setdefault('wealth', []))
        if first:
            s['wealth'] = [k for k, *_ in R]
    if first:
        print(f'처음 켬. 지금까지의 {len(R)}건은 본 것으로 침')
        return 0
    n = bad = 0
    for k, name, c, rec in R:
        if k in seen:
            continue
        f = card(name, c, rec)
        if f:
            r = gate.post('추천', 'wealth-' + k, f)
            if r.startswith('실패'):
                bad += 1
                continue
            n += r == 'ok'
        with gate.state() as s:
            s['wealth'] = (s.get('wealth') or [])[-400:] + [k]
    print(f'자산관리사 판단 알림 {n}건, 못 보냄 {bad}건')
    return 1 if bad else 0


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=['run'])
    p.add_argument('--ledger', default='.')
    sys.exit(run(os.path.abspath(p.parse_args().ledger)))
