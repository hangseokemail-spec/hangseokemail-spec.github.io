#!/usr/bin/env python3
"""행동 요령 자동 채점 (석스님 12/12 05:51 "내가 계좌를 바꾸면 너가 알아서 확인하면 되는데 이걸 왜 물어봐" — 서버 코드, 토큰 0).

  python3 core/wealth/auto_act.py run --ledger <seoks-ledger> [--dry]

발동한 트리거(wealth/triggers.json state '발동'·fired_at)마다 그 뒤 장부 변화(wealth/db/changes.jsonl — 캡처·거래 모두 diff 칸)를 본다:
  auto_done   대상 종목 수량이 할 일 방향(사자=늘림·줄이자=줄임)으로 바뀜
  auto_other  보유는 바뀌었는데 대상 종목은 그 방향이 아님 — 무엇을 샀나·팔았나를 detail에
  auto_none   발동 뒤 미국 거래일 7일 동안 보유가 그대로
→ wealth/actions.jsonl에 {trigger, choice, at, by:'auto', detail} 한 줄(트리거마다 한 번). 사람이 이미 [했음]/[안 함]을 남긴 트리거는 건드리지 않음.
성적표 결정 채점(perf.py ③)이 auto_done=했음, auto_other·auto_none=안 함으로 읽고 auto_other의 detail을 r.other에 싣는다.
book.sync(계좌 바뀔 때마다)와 perf.run(매일 07:50)이 부른다. 출력에 종목·수량을 찍지 않는다(공개 로그).
"""
import argparse, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402

WAIT_DAYS = 7
HUMAN = ('done', 'skip')
AUTO = ('auto_done', 'auto_other', 'auto_none')
ROOT = os.path.dirname(os.path.dirname(HERE))


def _t(s):
    try:
        t = dt.datetime.fromisoformat(str(s))
    except ValueError:
        t = dt.datetime.fromisoformat(str(s)[:10] + 'T12:00')
    return t if t.tzinfo else t.replace(tzinfo=B.KST)


def _holidays():
    try:
        with open(os.path.join(ROOT, 'projects.json'), encoding='utf-8') as f:
            return set(json.load(f).get('usMarketClosed') or [])
    except Exception:
        return set()


def us_days_after(fired, now, hol=None):
    """발동한 날 다음부터 오늘까지 지난 미국 거래일 수(주말·휴장일 뺌)."""
    hol = _holidays() if hol is None else hol
    d, end, n = fired.date() + dt.timedelta(days=1), now.date(), 0
    while d <= end:
        if d.weekday() < 5 and d.isoformat() not in hol:
            n += 1
        d += dt.timedelta(days=1)
    return n


def side_of(x):
    s = x.get('side')
    if s in ('buy', 'sell'):
        return s
    a = str(x.get('action') or '')
    if any(k in a for k in ('→', '줄', '팔', '뺀', '정리', '절반')) and not any(k in a for k in ('담', '산다', '사기', '더 사')):
        return 'sell'
    return 'buy' if a else None


def _accounts(x):
    a = x.get('accounts') or x.get('account')
    if not a or a == 'all':
        return None
    return {a} if isinstance(a, str) else set(a)


def judge(x, changes, now, hol=None):
    """트리거 하나 → (choice, detail) 또는 None(아직 모름)."""
    fired = _t(x['fired_at'])
    tk = str(x.get('target') or '').split(':')[-1].upper()
    side = side_of(x)
    accs = _accounts(x)
    for ch in changes:
        if _t(ch.get('ts')) <= fired or (accs and ch.get('account') not in accs):
            continue
        diff = [d for d in ch.get('diff') or [] if d.get('before') != d.get('after')]
        if not diff:
            continue          # 같은 구성 캡처 — 아직 결정 아님
        mine = next((d for d in diff if str(d.get('ticker') or '').upper() == tk), None)
        if mine and side and ((side == 'buy') == (float(mine['after'] or 0) > float(mine['before'] or 0))):
            return 'auto_done', {'account': ch.get('account'), 'at': ch.get('ts'), 'ticker': tk,
                                 'before': mine['before'], 'after': mine['after'], 'source': ch.get('source')}
        bought = [d['ticker'] for d in diff if float(d.get('after') or 0) > float(d.get('before') or 0)]
        sold = [d['ticker'] for d in diff if float(d.get('after') or 0) < float(d.get('before') or 0)]
        return 'auto_other', {'account': ch.get('account'), 'at': ch.get('ts'), 'bought': bought, 'sold': sold, 'source': ch.get('source')}
    if us_days_after(fired, now, hol) >= WAIT_DAYS:
        return 'auto_none', {'days': WAIT_DAYS}
    return None


def run(L, dry=False, now=None, hol=None):
    now = now or B.now()
    tg = B.load(os.path.join(L, 'wealth', 'triggers.json'), {}) or {}
    trs = (tg.get('triggers') if isinstance(tg, dict) else tg) or []
    ap = os.path.join(L, 'wealth', 'actions.jsonl')
    seen = {a.get('trigger') for a in B.read_jsonl(ap) if a.get('choice') in HUMAN + AUTO}
    changes = sorted(B.read_jsonl(os.path.join(L, 'wealth', 'db', 'changes.jsonl')), key=lambda c: str(c.get('ts')))
    out = []
    for x in trs:
        if not isinstance(x, dict) or not x.get('id') or not x.get('fired_at') or x['id'] in seen:
            continue
        if (x.get('state') or '') not in ('발동', '해제', '만료'):
            continue
        r = judge(x, changes, now, hol)
        if r:
            out.append({'trigger': x['id'], 'choice': r[0], 'at': B.stamp(now), 'by': 'auto', 'detail': r[1]})
    if out and not dry:
        os.makedirs(os.path.dirname(ap), exist_ok=True)
        with open(ap, 'a', encoding='utf-8') as f:
            for o in out:
                f.write(json.dumps(o, ensure_ascii=False) + '\n')
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=['run'])
    p.add_argument('--ledger', required=True)
    p.add_argument('--dry', action='store_true')
    a = p.parse_args()
    out = run(os.path.realpath(a.ledger), a.dry)
    n = {k: sum(1 for o in out if o['choice'] == k) for k in AUTO}
    print(f"행동 자동 채점: 했음 {n['auto_done']} · 다른 것 {n['auto_other']} · 그대로 {n['auto_none']}{' (dry)' if a.dry else ''}")


if __name__ == '__main__':
    main()
