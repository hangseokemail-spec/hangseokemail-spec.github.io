#!/usr/bin/env python3
"""목표 어긋남 알림 — 작업실 지시 흐름(track.py)에서 새로 빨개진 지시만 모아 전략실 편지 한 장(모델 호출 0).

석스님 12/20 08:1x "작업실이 모니터링하고, 원하는 결과가 나오고 있는지 체크하는 시스템". 빨간 표시: 실행 없음 · 시한(마감) 넘김 ·
결과 없음 · 검수 미달(agent_eval 3점 아래·버림) · 못 함. 같은 지시·같은 표시는 한 번만(core/compute/alerted.json).
편지: core/signal/hq/inbox/<YYYYMMDD-HHMM>-compute-어긋남.md (급함 다음 정기 — 석스님 지시가 빨개졌으면 즉시).

  python3 core/compute/watch.py [--dry]     새 빨강이 없으면 아무것도 안 씀(종료 0), 썼으면 경로를 찍음
  python3 core/compute/watch.py --seed      지금 빨간 것은 편지 없이 기록만(처음 켤 때 한 번)
  python3 core/compute/watch.py selftest
서버 작업으로 30분마다 부르는 것을 전략실에 제안(jobs.json 켜기는 전략실 몫). 공개 허브라 제목·번호·표시만 쓴다.
"""
import datetime as dt
import json
import os
import sys

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
SEEN = os.path.join(HUB, 'core', 'compute', 'alerted.json')
KEEP_D = 3


def fresh(rows, seen, now):
    """새로 빨개진 것만 → (새 목록, 갱신한 seen)."""
    seen = {k: v for k, v in seen.items() if now - dt.datetime.fromisoformat(v) < dt.timedelta(days=KEEP_D)}
    new = []
    for o in rows:
        f = o.get('flag')
        if not f or o.get('loose'):
            continue
        key = f"{o['id']}|{f['k']}"
        if key in seen:
            continue
        seen[key] = now.isoformat(timespec='minutes')
        new.append(o)
    return new, seen


def letter(new, now):
    urgent = any(str(o.get('by', '')).startswith('석스님') for o in new)
    L = [f'# 작업실 목표 어긋남 {len(new)}건 — {now:%m/%d %H:%M}',
         '- 보낸 곳: compute(core/compute/watch.py — 순서 코드) · 받는 곳: hq',
         f"- 급함: {'즉시' if urgent else '다음 정기'} · 종류: 알림",
         '- 무엇: 작업실 지시 흐름에서 새로 빨개진 지시. 넘길 곳은 `python3 core/compute/pick.py pick <일 종류>`로.', '']
    for o in new[:15]:
        f, g = o['flag'], o.get('goal') or {}
        runs = ', '.join(sorted({r.get('name') or r.get('who', '?') for r in o.get('runs', [])})) or '없음'
        gt = g.get('text') or o['title']
        L.append(f"- **{f['text']}** {o['title'][:80]} (`{o['id']}`)" + (f" — 목표: {gt[:70]}" if gt[:60] != o['title'][:60] else '')
                 + (f" · 마감 {g['due'][5:16].replace('T', ' ')}" if g.get('due') else '') + f" · 실행: {runs}" + (f" · 점수 {f.get('score')}" if f['k'] == 'low' else ''))
    if len(new) > 15:
        L.append(f'- 그 밖 {len(new) - 15}건 — 작업실 지시 흐름 \'빠진 줄\'')
    L += ['', '## 막힌 것', '없음 — 알림만(넘김·다시 시키기는 받는 쪽 판단)']
    return '\n'.join(L) + '\n', urgent


def run(dry=False, now=None, flows=None, seed=False):
    now = now or dt.datetime.now(KST)
    if flows is None:
        sys.path.insert(0, os.path.join(HUB, 'core', 'workroom'))
        import track
        flows = track.build(HUB, now=now)
    try:
        seen = json.load(open(SEEN, encoding='utf-8'))
    except Exception:
        seen = {}
    new, seen = fresh(flows.get('rows', []), seen, now)
    if not new:
        return None
    if seed:   # 처음 한 번 — 지금 빨간 것은 이미 작업실에 보이므로 편지 없이 기록만
        with open(SEEN, 'w', encoding='utf-8') as f:
            json.dump(seen, f, ensure_ascii=False, indent=1, sort_keys=True)
            f.write('\n')
        return print(f'기록만 {len(new)}건')
    body, _ = letter(new, now)
    p = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', f'{now:%Y%m%d-%H%M}-compute-어긋남.md')
    if dry:
        print(body)
        return p
    with open(p, 'w', encoding='utf-8') as f:
        f.write(body)
    with open(SEEN, 'w', encoding='utf-8') as f:
        json.dump(seen, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write('\n')
    print(os.path.relpath(p, HUB))
    return p


def selftest():
    now = dt.datetime(2026, 12, 20, 9, 0, tzinfo=KST)
    rows = [{'id': 'a', 'title': '가', 'by': '석스님', 'flag': {'k': 'late', 'text': '마감 넘김'}, 'goal': {'text': '가 목표', 'due': '2026-12-20T08:00+09:00'}, 'runs': []},
            {'id': 'b', 'title': '나', 'flag': {'k': 'low', 'text': '검수 미달', 'score': 2}, 'runs': [{'who': 'astra'}]},
            {'id': 'c', 'title': '다', 'flag': {'k': 'norun', 'text': '실행 없음'}, 'loose': True, 'runs': []},
            {'id': 'd', 'title': '라', 'state': 'done', 'runs': []}]
    new, seen = fresh(rows, {}, now)
    ok = [len(new) == 2, set(seen) == {'a|late', 'b|low'}]
    new2, _ = fresh(rows, seen, now + dt.timedelta(minutes=30))
    ok.append(new2 == [])
    body, urgent = letter(new, now)
    ok += [urgent, '마감 12-20 08:00' in body, '점수 2' in body]
    old = {'a|late': (now - dt.timedelta(days=4)).isoformat()}
    ok.append(len(fresh(rows, old, now)[0]) == 2)   # 3일 지난 기록은 잊음
    print('selftest', '통과' if all(ok) else f'실패 {ok}')
    return 0 if all(ok) else 1


if __name__ == '__main__':
    a = sys.argv[1:]
    sys.exit(selftest() if a[:1] == ['selftest'] else (run('--dry' in a, seed='--seed' in a) and 0) or 0)
