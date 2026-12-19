#!/usr/bin/env python3
"""각 앱 자체 발행 — 만든 쪽이 잠금·공개·올리기까지 한 번에(12/20 07:39 석스님 "각 앱이 자체적으로 올리도록 해" · "모아서 병목이 생기게 만드는 이유가 뭐지?").

  python3 core/tools/publish.py ask seokonomy [--push]               # 공개 30분 전까지: 잠금 → 전략실에 공개 요청 편지(검사 결과·지문·허락 파일 모양)
  python3 core/tools/publish.py run seokonomy [--wait 35] [--push]   # 만든 세션이 끝에서 부름: (요청 안 했으면 요청) → 허락과 공개 시각을 기다림 → 공개 → 커밋·푸시 → 배포 깨우기
  python3 core/tools/publish.py watch [--push] [--by 이름]            # 예비: 공개 시각 +10분에 결과가 없으면 대신 하거나 서버 작업을 깨우고 hq 편지 한 장
  python3 core/tools/publish.py status                                # 앱마다 이번 판이 나갔나
  python3 core/tools/publish.py selftest
끝 코드: 0 나감(또는 할 일 없음) · 1 막힘(까닭을 찍음) · 4 공개 시각 전(잠금만 올림 — 시각이 되면 다시 부르기) · 5 전략실 허락을 기다림

- 서버 정시 칸(seokonomy-lock·release, brief-lock·release)은 그대로 두되 예비다 — '이미 잠금/이미 공개됨'이면 스스로 건너뛴다.
- watch는 깃허브 예비 신호선(.github/workflows/signal-backup.yml, 20분마다)에서 돈다. 서버가 통째로 멈춰도 돌게 서버 밖에 둔다.
- **전략실 허락(core/publish/ok/<앱>-<판>.json ok:true)이 없으면 공개하지 않는다** — 12/20 07:50 석스님 "전략실 허락 받고 올려도 된다고 하면". 예비 watch도 같은 문을 지난다(core/publish/gate.py).
- 검사를 건너뛰지 않는다: 잠금 관문·숫자 대조에 막히면 공개하지 않고 까닭을 편지로(--allow·--force를 스스로 붙이지 않음).
- 브리프는 시세 풀·보유 암호 열쇠가 서버에만 있어 만든 세션이 공개까지 못 한다 → watch가 서버 작업을 깨운다.
- 사람이 정할 일이 남은 판은 core/ops/publish_hold.json {"<앱>": {"key": "<판>", "why": "…"}}에 적으면 watch가 건드리지 않는다.
"""
import datetime as dt
import glob
import json
import os
import subprocess
import sys
import time

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
LATE_MIN, WINDOW_H = 10, 6
IDENT = ['-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com']


def now():
    return dt.datetime.now(KST)


def load(p, d=None):
    try:
        with open(os.path.join(HUB, p), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def has(p):
    return os.path.exists(os.path.join(HUB, p))


# ---- 앱마다: 판 이름 · 공개 시각 · 나갔는지 · 스스로 하는 명령(없으면 서버 작업 깨우기)
def weekly_key(t):
    return (t.date() - dt.timedelta(days=1)).isoformat() if t.weekday() == 6 else None


def brief_key(t):
    if t.weekday() not in (1, 2, 3, 4, 5):
        return None
    sys.path.insert(0, os.path.join(HUB, 'core', 'brief', 'tools'))
    try:
        import today as T
        r = T.judge(t, None, 'brief')[0]
        return r['date'] if r.get('publish') and not r.get('rehearsal') else None
    except Exception:  # noqa: BLE001 — 휴장 판정이 깨지면 대기판이 있는 날만
        d = t.date().isoformat()
        return d if os.path.isdir(os.path.join(HUB, 'core', 'brief', 'hold', d)) else None


PUBS = {
    'seokonomy': {'name': '석코노미', 'key': weekly_key, 'at': (7, 0), 'open': (6, 57),
                  'ready': lambda k: has(f'core/seokonomy/hold/{k}/seokonomy.json'), 'done': lambda k: has(f'core/seokonomy/issues/{k}.json'),
                  'locked': lambda k: has(f'core/seokonomy/locked/{k}.json'),
                  'lock': ['core/brief/tools/lock.py', '--lock', '--weekly', '--date', '{k}'], 'release': ['core/brief/tools/weekly.py', 'release', '--date', '{k}'],
                  'paths': ['core/seokonomy/locked', 'core/seokonomy/check', 'core/seokonomy/issues', 'projects.json', 'core/ops/numcheck', 'core/signal/hq/inbox'],
                  'kick': ['seokonomy-lock', 'seokonomy-release']},
    'brief': {'name': '석스 브리프', 'key': brief_key, 'at': (8, 30), 'open': (8, 27),
              'ready': lambda k: os.path.isdir(os.path.join(HUB, 'core', 'brief', 'hold', k)), 'done': lambda k: has(f'core/brief/editions/{k}.json'),
              'locked': lambda k: has(f'core/brief/locked/{k}.json'), 'kick': ['brief-lock', 'brief-release']},
    'research': {'name': '하루 1장 글로벌 리서치', 'key': lambda t: t.date().isoformat(), 'at': (9, 0), 'open': (0, 0),
                 'ready': lambda k: True, 'done': lambda k: k in json.dumps(load('core/research/hub.json', {}) or {}), 'locked': lambda k: True, 'kick': ['research-hub']},
}


def sh(args):
    r = subprocess.run([sys.executable] + args, cwd=HUB, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    print(out[-1500:])
    return r.returncode, out


def push(paths, msg):
    g = lambda *x: subprocess.run(['git', *x], cwd=HUB, capture_output=True, text=True)   # noqa: E731
    g('add', '-A', '--', *[p for p in paths if has(p)])
    if g('diff', '--cached', '--quiet').returncode == 0:
        return True
    g(*IDENT, 'commit', '-q', '-m', msg)
    for _ in range(5):
        if g(*IDENT, 'pull', '-q', '--rebase', 'origin', 'main').returncode == 0 and g('push', '-q', 'origin', 'HEAD:main').returncode == 0:
            print('올림 —', msg)
            return True
        g('rebase', '--abort')
        time.sleep(4)
    print('올리기 실패 —', msg)
    return False


def kick(jobs, why):
    ps = []
    for j in jobs:
        p = f'core/runner/kick/{j}.txt'
        with open(os.path.join(HUB, p), 'a', encoding='utf-8') as f:
            f.write(f'{now().isoformat(timespec="seconds")} {why}\n')
        ps.append(p)
    return ps


def gate(app, k):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'publish'))
    import gate as G
    lk = load(f'core/seokonomy/locked/{k}.json', {}) if app == 'seokonomy' else {}
    return G.allowed(HUB, app, k, ((lk or {}).get('checks') or {}).get('hold_sha'))


def lock(app, k, do_push):
    A = PUBS[app]
    if A['locked'](k):
        return True
    c, _ = sh([x.format(k=k) for x in A['lock']])
    if do_push:
        push(A['paths'], f'{A["name"]} {k} 잠금(자체 발행)')
    return c == 0 and A['locked'](k)


def asked(app, k):
    return [p for d in ('inbox', 'inbox/done') for p in glob.glob(os.path.join(HUB, 'core', 'signal', 'hq', d, f'20*-{app}-공개요청-{k}.md'))]


def ask(app, do_push=False, t=None):
    A, t = PUBS[app], t or now()
    k = A['key'](t)
    if not k or A['done'](k) or 'release' not in A:
        print(f'{A["name"]}: 요청할 판이 없음')
        return 0
    if not lock(app, k, do_push):
        print('막힘 — 잠금 관문(요청하지 않음)')
        return 1
    if gate(app, k)[0]:
        print('이미 허락됨')
        return 0
    if asked(app, k):
        print('이미 요청함 — 허락 기다림')
        return 5
    lk = load(f'core/seokonomy/locked/{k}.json', {}) or {}
    c = lk.get('checks') or {}
    p = f'core/signal/hq/inbox/{t:%Y%m%d-%H%M}-{app}-공개요청-{k}.md'
    with open(os.path.join(HUB, p), 'w', encoding='utf-8') as f:
        f.write(f'# 공개 요청 — {A["name"]} {k}\n- 보낸 곳: {app}\n- 받는 곳: hq\n- 급함: 즉시\n- 종류: 공개요청\n- 공개 시각: {A["open"][0]:02d}:{A["open"][1]:02d}(늦어도 15분 안에 답)\n\n'
                f'- 판: core/{app}/locked/{k}.json — {lk.get("title") or ""}\n- 검사: 잠금 관문 {"통과" if c.get("ok") else "막힘"} · 경고 {len(c.get("warns") or [])} · 숫자 {len(lk.get("nums") or {})}\n'
                f'- 허락하려면 `core/publish/ok/{app}-{k}.json`에 `{{"ok": true, "by": "전략실", "at": "<시각>", "sha": "{c.get("hold_sha")}", "note": ""}}` · 고칠 것이 있으면 ok:false와 note\n')
    print('공개 요청 보냄', p)
    if do_push:
        push([p], f'{A["name"]} {k} 공개 요청')
    return 5


def run(app, wait=0, do_push=False, t=None):
    A, t = PUBS[app], t or now()
    k = A['key'](t)
    if not k:
        print(f'{A["name"]}: 오늘은 내는 날이 아님')
        return 0
    if A['done'](k):
        print(f'{A["name"]} {k}: 이미 공개됨')
        return 0
    if 'release' not in A:
        print(f'{A["name"]}: 공개에 서버 자료·열쇠가 필요 — 서버 작업 {"·".join(A["kick"])}을 깨움')
        ps = kick(A['kick'], f'자체 발행 — {k}')
        return 0 if not do_push or push(ps, f'{A["name"]} {k} 공개 깨우기(자체 발행)') else 1
    if not lock(app, k, do_push):
        print('막힘 — 잠금 관문')
        return 1
    ok, why = gate(app, k)
    end = time.time() + wait * 60
    if not ok:
        ask(app, do_push, t)
        while not ok and time.time() < end:
            time.sleep(60)
            subprocess.run(['git', *IDENT, 'pull', '-q', '--rebase', 'origin', 'main'], cwd=HUB)
            ok, why = gate(app, k)
        if not ok:
            print('공개하지 않음 —', why)
            return 5
    print(why)
    opens = dt.datetime.combine(t.date(), dt.time(*A['open']), tzinfo=KST)
    left = (opens - now()).total_seconds()
    if left > 0:
        if left > end - time.time():
            print(f'공개 시각 전({opens:%H:%M}) — 잠금까지 끝, 그때 다시 부르기')
            return 4
        print(f'공개 시각까지 {left / 60:.0f}분 기다림')
        time.sleep(left)
        if do_push:
            subprocess.run(['git', *IDENT, 'pull', '-q', '--rebase', 'origin', 'main'], cwd=HUB)
            if A['done'](k):
                print('그사이 공개됨')
                return 0
    c, _ = sh([x.format(k=k) for x in A['release']])
    ok = c == 0 and A['done'](k)
    if ok:
        ps = kick(['deploy-site'], f'{A["name"]} {k} 공개 — 배포')
        if do_push and not push(A['paths'] + ps, f'{A["name"]} {k} 공개(자체 발행)'):
            return 1
        return 0
    if do_push:
        push(A['paths'], f'{A["name"]} {k} 공개 막힘 기록(자체 발행)')
    print('막힘 — 공개 검사(숫자 대조 등)')
    return 1


def due(t):
    """공개 시각 +10분이 지났는데 안 나간 판 [(앱, 판)]."""
    out, hold = [], load('core/ops/publish_hold.json', {}) or {}
    for app, A in PUBS.items():
        k = A['key'](t)
        if not k or A['done'](k) or (hold.get(app) or {}).get('key') == k:
            continue
        late = (t - dt.datetime.combine(t.date(), dt.time(*A['at']), tzinfo=KST)).total_seconds() / 60
        if LATE_MIN <= late <= WINDOW_H * 60:
            out.append((app, k))
    return out


def letters(app, k):
    return [p for d in ('inbox', 'inbox/done', 'done') for p in glob.glob(os.path.join(HUB, 'core', 'signal', 'hq', d, f'20*-자체발행-{app}-{k}.md'))]


def watch(do_push=False, by='예비', t=None):
    t = t or now()
    L = due(t)
    D = [(a, k) for a, k in L if not letters(a, k)]   # 편지는 한 판에 한 번
    for app, k in L:   # 편지 뒤에 허락이 온 판은 바로 냄
        if (app, k) not in D and 'release' in PUBS[app] and gate(app, k)[0] and PUBS[app]['ready'](k):
            run(app, 0, do_push, t)
    if not D:
        print('늦은 공개 없음')
        return 0
    for app, k in D:
        A, how = PUBS[app], ''
        if not A['ready'](k):
            how = '대기판이 없음 — 만드는 쪽이 못 끝냄(휴간인지 확인)'
        elif 'release' in A:
            c = run(app, 0, do_push, t)
            how = '예비 길이 대신 공개함' if c == 0 else '전략실 허락이 없어 공개하지 않음 — 공개 요청 편지에 답하면 만든 쪽이나 다음 예비 차례가 바로 냄' if c == 5 else '예비 길도 막힘 — 잠금 관문이나 숫자 대조. 까닭은 core/seokonomy/check·core/ops/numcheck'
        else:
            kick(A['kick'], f'{A["name"]} {k} 공개 늦음({by})')
            how = f'서버 작업 {"·".join(A["kick"])}을 깨움'
        p = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', f'{t:%Y%m%d-%H%M}-자체발행-{app}-{k}.md')
        with open(p, 'w', encoding='utf-8') as f:
            f.write(f'# {A["name"]} {k} — 공개 시각 {A["at"][0]:02d}:{A["at"][1]:02d}에 안 나감\n- 보낸 곳: {by}(core/tools/publish.py watch)\n- 받는 곳: hq\n- 급함: 즉시\n- 종류: 경보\n\n- 한 일: {how}\n- 만든 쪽이 끝에서 `python3 core/tools/publish.py run {app} --push`를 불렀는지 확인\n')
        print(A['name'], k, how)
    if do_push:
        push(['core/signal/hq/inbox', 'core/runner/kick'], f'공개 늦음 예비 {t:%Y-%m-%d %H:%M}({by})')
    return 0


def selftest():
    global HUB
    import tempfile
    HUB = tempfile.mkdtemp()
    S = lambda *a: dt.datetime(2026, 12, *a, tzinfo=KST)   # noqa: E731
    for d in ('core/signal/hq/inbox', 'core/runner/kick', 'core/ops', 'core/seokonomy/issues', 'core/research'):
        os.makedirs(os.path.join(HUB, d))
    w = lambda p, o: json.dump(o, open(os.path.join(HUB, p), 'w'))   # noqa: E731
    w('core/research/hub.json', {'date': '2026-12-20'})
    ok = [weekly_key(S(20, 7, 0)) == '2026-12-19', weekly_key(S(19, 7, 0)) is None, due(S(20, 7, 5)) == [], due(S(20, 7, 12)) == [('seokonomy', '2026-12-19')]]
    w('core/ops/publish_hold.json', {'seokonomy': {'key': '2026-12-19', 'why': 'x'}})
    ok.append(due(S(20, 7, 12)) == [])
    os.remove(os.path.join(HUB, 'core/ops/publish_hold.json'))
    watch(False, '시험', S(20, 7, 12))
    ok += [len(letters('seokonomy', '2026-12-19')) == 1, '대기판이 없음' in open(letters('seokonomy', '2026-12-19')[0]).read()]
    n = len(os.listdir(os.path.join(HUB, 'core/signal/hq/inbox')))
    watch(False, '시험', S(20, 7, 32))
    ok.append(len(os.listdir(os.path.join(HUB, 'core/signal/hq/inbox'))) == n)
    w('core/seokonomy/issues/2026-12-19.json', {})
    ok += [due(S(20, 7, 12)) == [], run('seokonomy', t=S(20, 7, 12)) == 0, due(S(21, 9, 20)) == [('research', '2026-12-21')]]
    print('통과 %d' % len(ok) if all(ok) else ('틀림', ok))
    return 0 if all(ok) else 1


def main(a):
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d   # noqa: E731
    if a[:1] == ['selftest']:
        return selftest()
    if a[:1] == ['run'] and len(a) > 1 and a[1] in PUBS:
        return run(a[1], float(opt('--wait', 0)), '--push' in a)
    if a[:1] == ['ask'] and len(a) > 1 and a[1] in PUBS:
        return ask(a[1], '--push' in a)
    if a[:1] == ['watch']:
        return watch('--push' in a, opt('--by', '예비'))
    if a[:1] == ['status']:
        for app, A in PUBS.items():
            k = A['key'](now())
            print(A['name'], '—', '오늘은 내는 날이 아님' if not k else f'{k} ' + ('나감' if A['done'](k) else '아직'))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
