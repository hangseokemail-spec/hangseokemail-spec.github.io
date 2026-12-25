#!/usr/bin/env python3
"""걸어 둔 트리거의 할 일 글과 조건을 맞춰 보고 도장을 찍는 도구(12/23 — JUDGE.md 9절).

글은 사람이 읽는 말이라 코드가 다 읽을 수 없다. 장을 쓴 쪽이 아닌 자리가 한 장씩 읽고 같은 뜻일 때만 `ok`를 남긴다.
도장(지문)이 장의 지금 글·조건과 다르면 서버는 매매 글을 내지 않는다(cond_check.unread).

  list --ledger <장부>            아직 안 읽은 장(코드가 스스로 낼 수 있는 모양만)
  show <id> --ledger <장부>       할 일 글과 조건을 나란히
  ok   <id> --by <자리> --ledger <장부>
"""
import argparse, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'data')]
import cond_check as CC  # noqa: E402
import wbase as B  # noqa: E402

DONE = ('해제', '만료', '대체됨', '닫음')
OPS = {'<': '미만(아래)', '<=': '이하', '>': '초과(위)', '>=': '이상'}


def plain(v, pad='  '):
    """조건 하나를 말로."""
    ty, k = v.get('type'), v.get('ticker') or v.get('series') or ''
    if ty in ('any', 'all'):
        return pad + ('아래 중 하나:' if ty == 'any' else '아래 모두:') + ''.join('\n' + plain(z, pad + '  ') for z in v.get('of') or [])
    if ty == 'close':
        s = f"{k} 종가 {v.get('value')} {OPS.get(v.get('op'), '방향 모름')}, {int(v.get('days') or 1)}거래일 연속"
        return pad + s + (f", {v['since']}부터" if v.get('since') else '') + (f", {v['until']}까지" if v.get('until') else '')
    if ty in ('held', 'not_held'):
        return pad + f"{k} {'보유 중' if ty == 'held' else '보유하지 않음'}"
    return pad + json.dumps(v, ensure_ascii=False)


def load(L):
    raw = B.load(os.path.join(L, 'wealth', 'triggers.json'), None)
    trs = raw.get('triggers') if isinstance(raw, dict) else raw
    if not isinstance(trs, list):
        sys.exit('트리거 장부를 못 읽음')
    return [x for x in trs if isinstance(x, dict)]


def stamp(L, tid, by, now=None):
    """도장 한 장. 쓴 쪽이 스스로 찍거나, 같은 이름의 장이 둘이거나, 코드가 못 내는 모양이면 막음."""
    xs = [x for x in load(L) if str(x.get('id')) == tid]
    if len(xs) != 1:
        return f'{tid}: 장이 {len(xs)}개'
    x = xs[0]
    if x.get('state') in DONE:
        return f'{tid}: 이미 끝난 장'
    if not str(x.get('by') or '').strip():
        return f'{tid}: 쓴 쪽(by)이 비어 있어 다른 자리가 읽었는지 알 수 없음 — by를 적은 뒤 다시'
    if not str(by or '').strip() or str(by).strip() == str(x.get('by') or '').strip():
        return f'{tid}: 쓴 쪽이 아닌 자리가 읽어야 함'
    path = os.path.join(L, 'wealth', 'trigger_read.json')
    book = B.load(path, {}) if os.path.exists(path) else {}
    if not isinstance(book, dict):
        return '도장 장부가 깨짐 — 고친 뒤 다시'
    if CC.hand_why(x, {'market': {}, 'read': {tid: {'sig': CC.read_sig(x)}}}):
        return f"{tid}: 코드가 내는 모양이 아님({CC.hand_why(x, {'market': {}, 'read': {tid: {'sig': CC.read_sig(x)}}})})"
    if CC.lint(x):
        return f'{tid}: 린트에 걸림 — {CC.lint(x)[0]}'
    book[tid] = {'sig': CC.read_sig(x), 'by': str(by).strip(), 'at': (now or dt.datetime.now(B.KST)).isoformat(timespec='minutes')}
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(book, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(path + '.tmp', path)
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('do', choices=('list', 'show', 'ok'))
    ap.add_argument('id', nargs='?')
    ap.add_argument('--by')
    ap.add_argument('--ledger', required=True)
    a = ap.parse_args(argv)
    if a.do == 'ok':
        bad = stamp(a.ledger, a.id or '', a.by)
        print(bad or f'{a.id}: 도장 찍음')
        return 1 if bad else 0
    F = {'market': {}, 'read': B.load(os.path.join(a.ledger, 'wealth', 'trigger_read.json'), {}) or {}}
    for x in load(a.ledger):
        if a.do == 'list' and x.get('state') not in DONE and x.get('verify') and CC.hand_why(x, F) == CC.UNREAD:
            print(x.get('id'))
        if a.do == 'show' and str(x.get('id')) == a.id:
            print(f"[글] {x.get('account') or x.get('accounts')} · {x.get('target')} · {x.get('side')}\n  할 일: {x.get('action')}\n  이름: {x.get('label')}\n  말: {json.dumps(x.get('say'), ensure_ascii=False)}")
            print('[조건 — 모두 맞아야 울림]\n' + '\n'.join(plain(v) for v in x.get('verify') or []))
            print('[풀림 — 하나라도 닿으면 닫힘]\n' + ('\n'.join(plain(v) for v in CC._rel_items(x)) or '  없음'))
            print(f"[글에 함께 나가는 말] 비중 {x.get('from_pct')} → {x.get('to_pct')} · 나눠 담기 {json.dumps(x.get('legs'), ensure_ascii=False)} · 세기 {x.get('level')}\n  이유: {x.get('basis')}\n  안 하면: {x.get('if_not')}")
            hold = B.holdings(a.ledger)
            print('[지금 보유] ' + ' · '.join(f"{ac} {k} {(hold.get(ac) or {}).get(k, {}).get('qty', '없음') if ac in hold else '보유 자료 없음'}" for ac in CC.accounts_of(x) for k in sorted(CC.ticks_of(x))))
            print(f"[화면용 선{'(뜻은 위 조건이 담음)' if x.get('cond_role') == 'screen' else ''}] {json.dumps(x.get('cond'), ensure_ascii=False)}\n[대세] {x.get('stance_gate')}\n[판단] {x.get('made')} [기한] {x.get('until')} [상태] {x.get('state')} [쓴 쪽] {x.get('by')}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
