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
  (take·done에 --local = 파일만, take에 --any = 주인 칸 안 봄, --redo = 끝난 것도 다시)
파이썬: sys.path.insert(0,'<허브>/core/tools'); import owner; ok, why = owner.take(job, key, by); …; owner.done(job, key, by)
  own=False   — 주인 칸을 보지 않음(제미나이 먼저→API처럼 배치표 자리를 스스로 고르는 지휘 코드: 레이더 카드·리포트 카드·소화 덩이)
  local=True  — 선점을 파일로만(claim.py --no-git). 한 서버 안 여러 프로세스(통로·실행기)용 — 일마다 커밋·푸시하지 않게.
                환경 OWNER_LOCAL=1이면 기본이 local. 끝난 장부는 부른 쪽의 평소 커밋에 실려 간다.
장부가 크면(OWNER_ROTATE_KB, 기본 512KB) 지난 줄을 <job>.<YYYY-MM>.jsonl로 옮긴다(지우지 않음, is_done은 둘 다 본다).
일꾼 이름(by)은 회사 이름으로 시작한다: claude_session(A·B) · api_exec · claude_api · gemini · gpt · server.
"""
import contextlib
import datetime as dt
import fcntl
import glob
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


ROTATE_KB = int(os.environ.get('OWNER_ROTATE_KB', '512'))


def done_files(job):
    """지금 장부 + 달별로 나눈 장부(새것 먼저)."""
    base = safe(job)
    olds = sorted(glob.glob(os.path.join(DONE, base + '.[0-9][0-9][0-9][0-9]-[0-9][0-9].jsonl')), reverse=True)
    return [done_path(job)] + olds


def is_done(job, key):
    k = str(key)
    for p in done_files(job):
        if not os.path.exists(p):
            continue
        for ln in open(p, encoding='utf-8'):
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if str(r.get('key')) == k:
                return r
    return None


def rotate(job, limit_kb=None):
    """장부가 limit_kb를 넘으면 이번 달이 아닌 줄을 그 달 파일(<job>.<YYYY-MM>.jsonl)로 옮긴다. 지우지 않는다."""
    p = done_path(job)
    lim = (ROTATE_KB if limit_kb is None else limit_kb) * 1024
    if not os.path.exists(p) or os.path.getsize(p) <= lim:
        return 0
    this = dt.datetime.now(KST).strftime('%Y-%m')
    try:   # 맨 앞 줄이 이번 달이면 옮길 줄이 없다 — 매번 통째로 읽지 않게
        with open(p, encoding='utf-8') as f:
            if str(json.loads(f.readline() or '{}').get('at', ''))[:7] == this:
                return 0
    except ValueError:
        pass
    keep, move = [], {}
    for ln in open(p, encoding='utf-8'):
        if not ln.strip():
            continue
        try:
            m = str(json.loads(ln).get('at', ''))[:7]
        except ValueError:
            m = ''
        if re.fullmatch(r'\d{4}-\d{2}', m) and m != this:
            move.setdefault(m, []).append(ln if ln.endswith('\n') else ln + '\n')
        else:
            keep.append(ln if ln.endswith('\n') else ln + '\n')
    if not move:
        return 0
    for m, lns in move.items():
        with open(os.path.join(DONE, f'{safe(job)}.{m}.jsonl'), 'a', encoding='utf-8') as f:
            f.writelines(lns)
    tmp = f'{p}.{os.getpid()}.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.writelines(keep)
    os.replace(tmp, p)
    return sum(len(v) for v in move.values())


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


def _local(local):
    return os.environ.get('OWNER_LOCAL') == '1' if local is None else bool(local)


def claim(cmd, job, key, by, ttl=90, local=None):
    args = ['python3', os.path.join(HERE, 'claim.py'), cmd, ckey(job, key), '--by', by]
    if cmd == 'take':
        args += ['--ttl', str(ttl)]
    if cmd != 'check' and _local(local):
        args.append('--no-git')
    try:
        r = subprocess.run(args, cwd=HUB, capture_output=True, text=True, timeout=20 if _local(local) else 120)
    except subprocess.TimeoutExpired:
        return 9, '선점 오류: claim.py 시간 넘김'
    return r.returncode, (r.stdout + r.stderr).strip()


@contextlib.contextmanager
def _lock():
    """한 기계 안 동시 take를 한 줄로 세운다(파일 선점은 '보고 쓰기'라 그사이 끼어들 수 있어서)."""
    import tempfile
    with open(os.path.join(tempfile.gettempdir(), 'seoks-owner.lock'), 'w') as f:   # 기계마다 하나(저장소에 안 남게)
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def take(job, key, by, ttl=90, redo=False, own=True, local=None):
    with _lock():
        return _take(job, key, by, ttl, redo, own, local)


def _take(job, key, by, ttl, redo, own, local):
    if not redo:
        d = is_done(job, key)
        if d:
            return False, f"이미 끝남: {d.get('by')} {d.get('at')}"
    if own:
        ow = owner_of(job, key)
        me = company(by)
        if ow and me not in ow:
            return False, f"주인 아님: 배치표 주인 {','.join(ow)} · 나 {me}"
    rc, out = claim('take', job, key, by, ttl, local)
    if rc != 0:
        return False, out or '선점돼 있음'
    return True, '해도 됨'


def done(job, key, by, note='', local=None):
    with _lock():   # 회전·덧붙이기·풀기를 한 구역에서(동시 done이 줄을 잃지 않게)
        return _done(job, key, by, note, local)


def _done(job, key, by, note, local):
    os.makedirs(DONE, exist_ok=True)
    try:
        rotate(job)
    except OSError:
        pass
    row = {'key': str(key), 'by': by, 'at': dt.datetime.now(KST).isoformat(timespec='minutes')}
    if note:
        row['note'] = note
    with open(done_path(job), 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
    claim('release', job, key, by, local=local)
    return row


def release(job, key, by, local=None):
    """끝내지 못하고 놓을 때(실패) — 장부에 적지 않고 선점만 푼다(다음에 다시 할 수 있게)."""
    with _lock():
        return claim('release', job, key, by, local=local)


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
        ok, why = take(job, key, by, int(argv[argv.index('--ttl') + 1]) if '--ttl' in argv else 90, '--redo' in argv,
                       own='--any' not in argv, local=True if '--local' in argv else None)
        print(why)
        return 0 if ok else 1
    print(json.dumps(done(job, key, by, argv[argv.index('--note') + 1] if '--note' in argv else '',
                          local=True if '--local' in argv else None), ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
