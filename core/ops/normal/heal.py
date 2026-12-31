#!/usr/bin/env python3
"""자료 정상 검사 다음에 도는 되살리기(12/28 석스님 "금융쪽은 어떤것도 포기하지마", "지속 가능한 방식으로"). 표준 라이브러리만, AI 0.

  python3 core/ops/normal/heal.py --hub <허브> --ledger <장부> --out <check.py와 같은 폴더> --repo top100=… [--dry]
  python3 core/ops/normal/test_heal.py

1. criteria.json에서 만드는 작업(job)이 적힌 파일을 하나씩 다시 재어, 고장이나 늦음이면 그 작업을 깨운다(core/runner/kick/<작업>.txt).
   하루 TRIES번까지, 사이는 GAP_H시간. 꺼 둔 작업과 발행·AI 작업은 깨우지 않는다.
2. 다시 받아도 낫지 않았거나 깨울 작업이 없는 문제가 하루 넘게 이어지면 전략실 편지 한 장(하루 한 장, 문제가 그대로면 사흘에 한 장).
기록은 <out>/heal.json. 공개 요약은 core/ops/normal_state.json(normal.json과 같은 내용에 heal 칸).
"""
import argparse
import datetime as dt
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check as K  # noqa: E402

TRIES, GAP_H, AGAIN_DAYS = 2, 2, 3


def jload(p, d):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def wakeable(j):
    """켜져 있고, 글을 내보내거나 AI를 부르지 않는 자료 작업만."""
    if not j or j.get('enabled') is False or 'release' in j['name'] or j.get('lane') in ('codex', 'paper'):
        return False
    return not any('ANTHROPIC' in e or 'OPENAI' in e for e in [*j.get('env', []), *j.get('env_opt', [])])


def sick(c, crit):
    """→ {작업: [(상태, 파일, 까닭)]}. 견줄 숫자는 check.py 몫이라 여기서는 남기지 않는다."""
    out = {}
    for x in crit:
        for f in x.get('files') or []:
            if not f.get('job'):
                continue
            it = K.Item(x['id'], x.get('name', ''))
            K.guard(it, K.c_file, c, it, f, f"{x['id']}.{f.get('path')}")
            r = it.row()
            if r['state'] in (K.BAD, K.LATE):
                out.setdefault(f['job'], []).append((r['state'], f['path'], r['why']))
    return out


def kick(jobs, bad, st, now):
    """→ 이번에 깨울 작업. st['kick'][작업] = 깨운 시각들(오늘 것만 남김)."""
    day, old, go = now.date().isoformat(), st.get('kick') or {}, []
    st['kick'] = {}
    for n in bad:
        ran = [t for t in old.get(n, []) if t[:10] == day]
        if wakeable(jobs.get(n)) and len(ran) < TRIES and (not ran or now - dt.datetime.fromisoformat(ran[-1]) >= dt.timedelta(hours=GAP_H)):
            ran.append(now.isoformat(timespec='seconds'))
            go.append(n)
        st['kick'][n] = ran
    return go


def lasting(rows, st, now):
    """하루 넘게 이어진 고장·늦음 → [행]. st['since'][id] = 처음 본 시각."""
    old = st.get('since') or {}
    st['since'] = {r['id']: old.get(r['id']) or now.isoformat(timespec='seconds') for r in rows if r['state'] in (K.BAD, K.LATE)}
    return [r for r in rows if r['id'] in st['since'] and now - dt.datetime.fromisoformat(st['since'][r['id']]) >= dt.timedelta(days=1)]


def letter_due(ids, st, now):
    last = st.get('letter') or {}
    if not ids:
        return False
    gap = now - dt.datetime.fromisoformat(last['at']) if last.get('at') else dt.timedelta(days=99)
    if gap < dt.timedelta(hours=20) or (set(ids) <= set(last.get('ids') or []) and gap < dt.timedelta(days=AGAIN_DAYS)):
        return False
    st['letter'] = {'at': now.isoformat(timespec='seconds'), 'ids': ids}
    return True


def run(hub, ledger, out, now, prices=None, repos=None, dry=False):
    st = jload(os.path.join(out, 'heal.json'), {})
    norm = jload(os.path.join(out, 'normal.json'), {})
    rows = norm.get('rows') or []
    jobs = {j['name']: j for j in jload(os.path.join(hub, 'core', 'runner', 'jobs.json'), {}).get('jobs') or []}
    with tempfile.TemporaryDirectory() as t:
        c = K.Ctx(hub, ledger, now, K.Past(os.path.join(t, 'last.json'), now), prices, repos)
        bad = sick(c, K.load(os.path.join(HERE, 'criteria.json'))['items'])
    go, long = kick(jobs, bad, st, now), lasting(rows, st, now)
    off = sorted(n for n in bad if (jobs.get(n) or {}).get('enabled') is False)
    mail = letter_due(sorted(r['id'] for r in long), st, now)
    print(f"되살리기: 깨움 {go or '없음'} · 꺼 둔 작업이라 그대로 {off or '없음'} · 하루 넘은 문제 {len(long)} · 편지 {'씀' if mail else '없음'}")
    if dry:
        return go, long, mail
    at = now.strftime('%Y-%m-%d %H:%M KST')
    for n in go:
        p = os.path.join(hub, 'core', 'runner', 'kick', n + '.txt')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'a', encoding='utf-8') as f:
            f.write(f"{at} 자료 정상 검사가 깨움: {bad[n][0][1]} {bad[n][0][0]}\n")
    if mail:
        p = os.path.join(hub, 'core', 'signal', 'hq', 'inbox', f'{now:%Y%m%d-%H%M}-서버-금융자료-정상검사.md')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            f.write('# 하루 넘게 낫지 않은 금융 자료가 있습니다\n\n- 보낸 곳: 서버 data-normal\n- 받는 곳: hq\n- 급함: 다음 정기\n'
                    '- 할 일: 아래 자료는 다시 받아도 낫지 않았거나 다시 받을 작업이 없다. 원천을 바꾸거나 다음 길을 붙여 채운다(비었다고만 보고하지 않는다).\n'
                    + ''.join(f"  - {r['id']} {r['state']}: {r['why']}\n" for r in long)
                    + (f"- 꺼 둔 작업이라 깨우지 않음: {', '.join(off)}\n" if off else '')
                    + '- 읽을 파일: core/ops/normal_state.json, core/ops/normal/README.md\n- 마감: 없음\n- 회신 받을 곳: core/signal/hq/inbox/\n')
    norm['heal'] = {'at': at, 'woke': go, 'off': off, 'lasting': [r['id'] for r in long]}
    K.write(os.path.join(hub, 'core', 'ops', 'normal_state.json'), norm)
    K.write(os.path.join(out, 'heal.json'), st)
    return go, long, mail


def main():
    ap = argparse.ArgumentParser(description='금융 자료 되살리기')
    ap.add_argument('--hub', default='.')
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--prices')
    ap.add_argument('--repo', action='append', default=[])
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    run(os.path.abspath(a.hub), a.ledger, a.out, dt.datetime.now(K.KST), a.prices, dict(r.split('=', 1) for r in a.repo), a.dry)


if __name__ == '__main__':
    main()
