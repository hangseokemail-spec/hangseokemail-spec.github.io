#!/usr/bin/env python3
"""한 일은 한 곳만 — 중복 막기 장치 (석스님 12/9 15:03 "api가 하는 일 b를 비롯하여 다른 아이들이 중복해서 하지 못하게 시스템 설계해줘").

같은 일(job)·같은 대상(key — 카드 id·리포트 파일·티커·일감 파일 이름)을 두 일꾼(A 세션·B 세션·API 실행기·Claude API 통로·
제미나이·GPT·서버 코드)이 따로 하지 않게 하는 세 겹:
  ① 주인: 반복 일은 배치표 core/agents/routing.json이 key마다 주인 한 곳을 정한다(routing.pick — 같은 key면 늘 같은 곳).
     주인이 아닌 일꾼은 take가 거절한다. 배치표에 없는 일(B 일감 등)은 주인 칸 없이 ②·③만.
  ② 선점: 하는 동안 core/claims/<job>:<key> (claim.py, 기본 90분) — 다른 일꾼은 기다리거나 건너뜀.
  ③ 끝난 장부: 끝나면 core/ops/done/<job>.jsonl에 {key, by, at} — 다시 하지 않는다(--redo로만).

  python3 core/tools/owner.py take <job> <key> --by <일꾼>     # 0이면 해도 됨, 1이면 하지 말 것(이유 출력)
  python3 core/tools/owner.py done <job> <key> --by <일꾼>     # 끝 표시 + 선점 풀기
  python3 core/tools/owner.py who  <job> <key>                 # 주인·선점·끝 여부
파이썬: sys.path.insert(0,'<허브>/core/tools'); import owner; ok, why = owner.take(job, key, by); …; owner.done(job, key, by)
일꾼 이름(by)은 회사 이름으로 시작한다: claude_session(A·B) · api_exec · claude_api · gemini · gpt · server.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
DONE = os.path.join(HUB, 'core', 'ops', 'done')
KST = dt.timezone(dt.timedelta(hours=9))
sys.path.insert(0, HERE)

# 일꾼 이름 → 배치표 회사
COMPANY = (('api_exec', 'claude_api'), ('claude_api', 'claude_api'), ('gemini', 'gemini'), ('gpt', 'gpt'),
           ('claude_session', 'claude_session'), ('a ', 'claude_session'), ('b ', 'claude_session'),
           ('agy_claude', 'agy_claude'), ('server', 'server'))


def company(by):
    b = (by or '').lower()
    for pre, c in COMPANY:
        if b.startswith(pre):
            return c
    return b.split(':')[0].split(' ')[0]


def safe(s):
    return re.sub(r'[^\w가-힣.\-]+', '_', str(s))[:120]


def ckey(job, key):
    return f'{safe(job)}:{safe(key)}'


def done_path(job):
    return os.path.join(DONE, safe(job) + '.jsonl')


def is_done(job, key):
    p = done_path(job)
    if not os.path.exists(p):
        return None
    k = str(key)
    for ln in open(p, encoding='utf-8'):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if str(r.get('key')) == k:
            return r
    return None


def owner_of(job, key):
    """배치표 주인 회사 목록. 배치표에 없는 일이면 None(누구나)."""
    try:
        import routing as R
        p = R.pick(job, key)
    except Exception:  # noqa: BLE001
        return None
    if not p:
        return None
    seats = p.get('seats') or []
    cs = sorted({s.get('company') for s in seats if s.get('company')})
    return cs or None


def claim(cmd, job, key, by, ttl=90):
    args = ['python3', os.path.join(HERE, 'claim.py'), cmd, ckey(job, key), '--by', by]
    if cmd == 'take':
        args += ['--ttl', str(ttl)]
    r = subprocess.run(args, cwd=HUB, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def take(job, key, by, ttl=90, redo=False):
    if not redo:
        d = is_done(job, key)
        if d:
            return False, f"이미 끝남: {d.get('by')} {d.get('at')}"
    own = owner_of(job, key)
    me = company(by)
    if own and me not in own:
        return False, f"주인 아님: 배치표 주인 {','.join(own)} · 나 {me}"
    rc, out = claim('take', job, key, by, ttl)
    if rc != 0:
        return False, out or '선점돼 있음'
    return True, '해도 됨'


def done(job, key, by, note=''):
    os.makedirs(DONE, exist_ok=True)
    row = {'key': str(key), 'by': by, 'at': dt.datetime.now(KST).isoformat(timespec='minutes')}
    if note:
        row['note'] = note
    with open(done_path(job), 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
    claim('release', job, key, by)
    return row


def who(job, key):
    rc, out = claim('check', job, key, 'who')
    return {'owner': owner_of(job, key), 'claim': out, 'done': is_done(job, key)}


def main(argv):
    if len(argv) < 3 or argv[0] not in ('take', 'done', 'who'):
        print(__doc__)
        return 2
    cmd, job, key = argv[:3]
    by = argv[argv.index('--by') + 1] if '--by' in argv else os.environ.get('CLAIM_BY', '')
    if cmd == 'who':
        print(json.dumps(who(job, key), ensure_ascii=False))
        return 0
    if not by:
        print('--by <일꾼> 필요', file=sys.stderr)
        return 2
    if cmd == 'take':
        ok, why = take(job, key, by, int(argv[argv.index('--ttl') + 1]) if '--ttl' in argv else 90, '--redo' in argv)
        print(why)
        return 0 if ok else 1
    print(json.dumps(done(job, key, by, argv[argv.index('--note') + 1] if '--note' in argv else ''), ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
