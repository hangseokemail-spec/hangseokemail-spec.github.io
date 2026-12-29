#!/usr/bin/env python3
"""각 앱 자체 발행 — 만든 쪽이 잠금·보고·공개·올리기까지 한 번에. 허락·멈춤·내리기는 전략실(12/20 07:39 석스님 "각 앱이 자체적으로 올리도록 해",
08:09 "공개전에 전략실에 보고 필수.. 전략실 허락 없이 올리는건 안됨.. 허락해서 올렸더라도 내리라는 판단도 전략실의 몫이야"). 규칙 core/publish/README.md.

  python3 core/tools/publish.py ask <앱> [--textfit N] [--push]       # 잠금 → 보고(core/publish/req/<앱>-<판>.json). ok는 쓰지 않는다 — 전략실 승인기가 1~2분 안에 봄
  python3 core/tools/publish.py run <앱> [--wait 35] [--push]         # 만든 세션이 끝에서 부름: (보고 안 했으면 보고) → 허락과 공개 시각을 기다림 → 공개 → 커밋·푸시 → 배포 깨우기
  python3 core/tools/publish.py down [--check] [--push]               # 전략실 내리기(core/publish/down/) 맞추기 — 내릴 판은 내리고, 표시가 풀린 판은 되올림. --check는 할 일 없으면 0
  python3 core/tools/publish.py watch [--push] [--by 이름]            # 예비: 공개 시각 +10분에 결과가 없으면 대신 하거나 서버 작업을 깨우고 hq 편지 한 장 · 내리기도 맞춤
  python3 core/tools/publish.py status                                # 앱마다 이번 판이 나갔나
  python3 core/tools/publish.py selftest
끝 코드: 0 나감(또는 할 일 없음) · 1 막힘(까닭을 찍음) · 4 공개 시각 전(시각이 되면 다시 부르기) · 5 전략실 허락을 기다림·보류 · 6 전략실이 멈추거나 내린 판

- 서버 정시 칸(seokonomy-lock·release, brief-lock·release)은 예비다 — '이미 잠금/이미 공개됨'이면 스스로 건너뛴다.
- watch는 깃허브 예비 신호선(.github/workflows/signal-backup.yml, 20분마다)에서 돈다. 서버가 통째로 멈춰도 돌게 서버 밖에 둔다.
- 앱 코드는 ok·stop·down을 쓰거나 지우지 않는다. 공개 문은 core/publish/gate.py 하나 — 공개 코드(weekly.py·release.py)가 직접 부르니 이 파일을 거치지 않아도 막힌다.
- 검사를 건너뛰지 않는다: 잠금 관문·숫자 대조에 막히면 공개하지 않고 까닭을 편지로(--allow·--force를 스스로 붙이지 않음).
- 브리프는 시세 풀·보유 암호 열쇠가 서버에만 있어 만든 세션이 공개까지 못 한다 → 서버 brief-release가 08:20 잠금 직후 보고·승인을 끝내고 08:27에 냄.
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
sys.path.insert(0, os.path.join(HUB, 'core', 'publish'))
import gate as G  # noqa: E402 — 공개 문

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
                  'down': ['core/brief/tools/weekly.py', 'unpublish', '--date', '{k}'], 'up': ['core/brief/tools/weekly.py', 'republish', '--date', '{k}'],
                  'paths': ['core/seokonomy/locked', 'core/seokonomy/check', 'core/seokonomy/issues', 'core/seokonomy/down', 'projects.json', 'core/ops/numcheck', 'core/signal/hq/inbox',
                            'core/publish/req', 'core/publish/log.jsonl', 'core/notify/out'],
                  'kick': ['seokonomy-lock', 'seokonomy-release']},
    'brief': {'name': '석스 브리프', 'key': brief_key, 'at': (8, 30), 'open': (8, 27),
              'ready': lambda k: os.path.isdir(os.path.join(HUB, 'core', 'brief', 'hold', k)), 'done': lambda k: has(f'core/brief/editions/{k}.json'),
              'locked': lambda k: has(f'core/brief/locked/{k}.json'),
              'down': ['core/brief/tools/release.py', '--unpublish', '{k}'], 'up': ['core/brief/tools/release.py', '--republish', '{k}'],
              'paths': ['core/brief/editions', 'core/brief/down', 'core/brief/hub.json', 'core/publish/req', 'core/publish/log.jsonl'], 'kick': ['brief-lock', 'brief-release']},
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
    return G.allowed(HUB, app, k)


def halted(app, k):
    """전략실이 멈추거나 내린 판이면 까닭."""
    for f in (G.stopped, G.downed):
        yes, why = f(HUB, app, k)
        if yes:
            return why
    return ''


def lock(app, k, do_push):
    A = PUBS[app]
    if A['locked'](k):
        return True
    if 'lock' not in A:
        return False
    c, _ = sh([x.format(k=k) for x in A['lock']])
    if do_push:
        push(A['paths'], f'{A["name"]} {k} 잠금(자체 발행)')
    return c == 0 and A['locked'](k)


def textfit(app, k):
    """잠근 판을 임시 사본 화면에 넣고 core/ui/audit_textfit.py로 들쭉 상자를 센다. 못 재면 None(서버에서는 메모리 때문에 재지 않음).
    먼저 같은 글을 미리 잰 값(core/seokonomy/check/textfit-<판>.json, 글 지문이 같을 때만)이 있으면 그 값을 쓴다."""
    if app == 'seokonomy':
        sys.path.insert(0, os.path.join(HUB, 'core', 'seokonomy', 'tools'))
        import textfit_hold
        n = textfit_hold.measured(HUB, k, load(f'core/seokonomy/locked/{k}.json'))
        if n is not None:
            return n
    if app != 'seokonomy' or os.environ.get('RUNNER_ROOT') or os.environ.get('RUNNER_TMP'):
        return None
    import re
    import tempfile
    T = tempfile.mkdtemp()
    link = lambda a, b, skip: [os.symlink(os.path.join(a, x), os.path.join(b, x)) for x in os.listdir(a) if x not in skip]   # noqa: E731
    try:
        S = os.path.join(T, 'core', 'seokonomy')
        I = os.path.join(S, 'issues')
        os.makedirs(I)
        link(HUB, T, ('core', '.git'))
        link(os.path.join(HUB, 'core'), os.path.join(T, 'core'), ('seokonomy',))
        link(os.path.join(HUB, 'core', 'seokonomy'), S, ('issues',))
        link(os.path.join(HUB, 'core', 'seokonomy', 'issues'), I, ('index.json', f'{k}.json'))
        with open(os.path.join(I, f'{k}.json'), 'w', encoding='utf-8') as f:
            json.dump(load(f'core/seokonomy/locked/{k}.json'), f, ensure_ascii=False)
        ix = load('core/seokonomy/issues/index.json', {}) or {}
        with open(os.path.join(I, 'index.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(ix, issues=[{'issue': 0, 'date': k, 'headline': '', 'summary': '', 'v': 3}] + [x for x in ix.get('issues') or [] if x.get('date') != k]), f, ensure_ascii=False)
        r = subprocess.run([sys.executable, 'core/ui/audit_textfit.py', '--root', T, '--url', '/seokonomy/', '--sizes', '세로,가로,폰'], cwd=HUB, capture_output=True, text=True, timeout=300)
        m = re.search(r'합계 들쭉 (\d+)상자', r.stdout)
        if m and m.group(1) != '0':
            print(r.stdout[-1500:])
        return int(m.group(1)) if m else None
    except Exception as e:  # noqa: BLE001
        print(f'글자 맞춤을 못 잼: {type(e).__name__}: {str(e)[:160]}')
        return None
    finally:
        import shutil
        shutil.rmtree(T, ignore_errors=True)


def ask(app, do_push=False, t=None, fit=None):
    """보고(요청)만 쓴다 — 허락은 전략실 승인기(core/publish/approver.py)나 전략실 채팅."""
    A, t = PUBS[app], t or now()
    k = A['key'](t)
    if not k or A['done'](k) or app not in G_APPS:
        print(f'{A["name"]}: 보고할 판이 없음')
        return 0
    why = halted(app, k)
    if why:
        print(why)
        return 6
    if not lock(app, k, do_push):
        print('막힘 — 잠금 관문(보고하지 않음)')
        return 1
    if gate(app, k)[0]:
        print('이미 허락됨')
        return 0
    sha = G.sha_of(HUB, app, k)
    rp = f'core/publish/req/{app}-{k}.json'
    old = load(rp, {}) or {}
    if old.get('sha') == sha and (fit is None or old.get('textfit') == fit) and old.get('textfit', 0) is not None:
        print('이미 보고함 —', gate(app, k)[1])
        return 5
    if app == 'seokonomy' and fit is None:
        fit = textfit(app, k)
    lk = load(f'core/{app}/locked/{k}.json', {}) or {}
    c = lk.get('checks') or {}
    if old.get('sha') == sha and old.get('textfit') == fit:
        print('이미 보고함 —', gate(app, k)[1])
        return 5
    os.makedirs(os.path.join(HUB, 'core', 'publish', 'req'), exist_ok=True)
    m = (lk.get('front') or {}).get('meaning')
    title = lk.get('title') or (m.get('line') if isinstance(m, dict) else '')
    with open(os.path.join(HUB, rp), 'w', encoding='utf-8') as f:
        json.dump({'app': app, 'key': k, 'sha': sha, 'path': f'core/{app}/locked/{k}.json', 'title': title or '', 'opens': f'{t.date()} {A["open"][0]:02d}:{A["open"][1]:02d}',
                   'at': t.isoformat(timespec='seconds'), 'checks': {'lock': bool(c.get('ok')), 'warns': len(c.get('warns') or []), 'nums': len(lk.get('nums') or {})},
                   **({'textfit': fit} if app == 'seokonomy' else {})}, f, ensure_ascii=False, indent=1)
        f.write('\n')
    okp = load(f'core/publish/ok/{app}-{k}.json')
    G.log(HUB, app, k, '보고', '다시' if okp else '')
    print('전략실에 보고함', rp, f'· 글자 맞춤 들쭉 {fit}' if app == 'seokonomy' else '')
    if do_push:
        push([rp, 'core/publish/log.jsonl'], f'{A["name"]} {k} 공개 보고(전략실 승인 기다림)')
    return 5


G_APPS = ('seokonomy', 'brief')


def run(app, wait=0, do_push=False, t=None):
    A, t = PUBS[app], t or now()
    k = A['key'](t)
    if not k:
        print(f'{A["name"]}: 오늘은 내는 날이 아님')
        return 0
    if A['done'](k):
        print(f'{A["name"]} {k}: 이미 공개됨')
        return 0
    why = halted(app, k)
    if why:
        print(why)
        G.log(HUB, app, k, '멈춤(전략실)', why)
        if do_push:
            push(['core/publish/log.jsonl'], f'{A["name"]} {k} 공개 안 함 — 전략실 멈춤')
        return 6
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
        while not ok and time.time() < end and '보류' not in why and not halted(app, k):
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
    why = halted(app, k)   # 기다리는 사이 전략실이 멈췄으면(공개 코드도 한 번 더 봄)
    c, _ = sh([x.format(k=k) for x in A['release']])
    ok = c == 0 and A['done'](k)
    if ok:
        ps = kick(['deploy-site'], f'{A["name"]} {k} 공개 — 배포')
        if do_push and not push(A['paths'] + ps, f'{A["name"]} {k} 공개(자체 발행)'):
            return 1
        return 0
    if do_push:
        push(A['paths'], f'{A["name"]} {k} 공개 막힘 기록(자체 발행)')
    if why:
        print(why)
        return 6
    print('막힘 — 공개 검사(숫자 대조 등)')
    return 1


def down_todo():
    """[(앱, 판, 'down'|'up')] — 전략실 내리기 표시와 실제 상태가 다른 판."""
    out = []
    for p in sorted(glob.glob(os.path.join(HUB, 'core', 'publish', 'down', '*.json'))):
        app, _, k = os.path.basename(p)[:-5].partition('-')
        A = PUBS.get(app) or {}
        if 'down' in A and k and A['done'](k) and G.downed(HUB, app, k)[0]:
            out.append((app, k, 'down'))
    for app, A in PUBS.items():
        if 'up' in A:
            for p in sorted(glob.glob(os.path.join(HUB, 'core', app, 'down', '20*.json'))):
                k = os.path.basename(p)[:-5]
                if not G.downed(HUB, app, k)[0] and not G.stopped(HUB, app, k)[0] and not A['done'](k):
                    out.append((app, k, 'up'))
    return out


def down(do_push=False, by='서버'):
    L = down_todo()
    if not L:
        print('내리거나 되올릴 판 없음')
        return 0
    bad, paths = 0, ['core/signal/hq/inbox', 'core/publish/log.jsonl', 'core/notify/out']
    for app, k, what in L:
        A = PUBS[app]
        c, out = sh([x.format(k=k) for x in A[what]])
        good = c == 0 and A['done'](k) == (what == 'up')
        word = '내림' if what == 'down' else '되올림'
        G.log(HUB, app, k, word if good else word + ' 실패', G.downed(HUB, app, k)[1] or by)
        if not good:
            bad += 1
            G.tell(HUB, f'{now():%Y%m%d}-{word}실패-{app}-{k}', f'{A["name"]} {k} {word} 실패 — 전략실 편지함을 봐 주세요')
            with open(os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', f'{now():%Y%m%d}-0000-{word}실패-{app}-{k}.md'), 'w', encoding='utf-8') as f:
                f.write(f'# {A["name"]} {k} — {word} 실패\n- 보낸 곳: {by}(core/tools/publish.py down)\n- 받는 곳: hq\n- 급함: 즉시\n- 종류: 경보\n\n- 찍힌 까닭: {out[-400:]}\n')
        paths += A['paths']
        print(A['name'], k, word, '됨' if good else '실패')
    if bad < len(L):
        paths += kick(['deploy-site'], '전략실 내리기·되올리기 — 배포')
    if do_push and not push(paths, f'전략실 내리기 맞춤 {now():%Y-%m-%d %H:%M}({by})'):
        return 1
    return 1 if bad else 0


def paused(A):
    """서버 작업으로만 나가는 앱인데 그 작업이 모두 금융 멈춤(fin_stop)으로 꺼져 있으면 늦음이 아니다. 다시 켜면 저절로 다시 본다."""
    if 'release' in A:
        return False
    jobs = {j.get('name'): j for j in (load('core/runner/jobs.json', {}) or {}).get('jobs', [])}
    return all(jobs.get(n, {}).get('enabled') is False and jobs[n].get('fin_stop') for n in A['kick'])


def due(t):
    """공개 시각 +10분이 지났는데 안 나간 판 [(앱, 판)]."""
    out, hold = [], load('core/ops/publish_hold.json', {}) or {}
    for app, A in PUBS.items():
        k = A['key'](t)
        if not k or A['done'](k) or (hold.get(app) or {}).get('key') == k or halted(app, k) or paused(A):
            continue
        late = (t - dt.datetime.combine(t.date(), dt.time(*A['at']), tzinfo=KST)).total_seconds() / 60
        if LATE_MIN <= late <= WINDOW_H * 60:
            out.append((app, k))
    return out


def letters(app, k):
    return [p for d in ('inbox', 'inbox/done', 'done') for p in glob.glob(os.path.join(HUB, 'core', 'signal', 'hq', d, f'20*-자체발행-{app}-{k}.md'))]


def watch(do_push=False, by='예비', t=None):
    t = t or now()
    down(do_push, by)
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
            if c == 5 and any(os.environ.get(e) for e in ('ANTHROPIC_API_KEY', 'ANTHROPIC_API_KEY_B')):   # 서버가 죽어 승인기가 못 본 요청 — 여기서 승인기를 돌림
                sh(['core/publish/approver.py', 'run', '--only', app, '--by', by] + (['--push'] if do_push else []))
                c = run(app, 0, do_push, t)
            how = '예비 길이 대신 공개함' if c == 0 else f'전략실 허락이 없어 공개하지 않음({gate(app, k)[1]}) — core/publish/ok/{app}-{k}.json이 올라오면 서버나 다음 예비 차례가 바로 냄' if c == 5 else '예비 길도 막힘 — 잠금 관문이나 숫자 대조. 까닭은 core/seokonomy/check·core/ops/numcheck'
        else:
            kick(A['kick'], f'{A["name"]} {k} 공개 늦음({by})')
            how = f'서버 작업 {"·".join(A["kick"])}을 깨움'
        p = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', f'{t:%Y%m%d-%H%M}-자체발행-{app}-{k}.md')
        with open(p, 'w', encoding='utf-8') as f:
            f.write(f'# {A["name"]} {k} — 공개 시각 {A["at"][0]:02d}:{A["at"][1]:02d}에 안 나감\n- 보낸 곳: {by}(core/tools/publish.py watch)\n- 받는 곳: hq\n- 급함: 즉시\n- 종류: 경보\n\n- 한 일: {how}\n- 만든 쪽이 끝에서 `python3 core/tools/publish.py run {app} --push`를 불렀는지 확인\n')
        print(A['name'], k, how)
    if do_push:
        push(['core/signal/hq/inbox', 'core/runner/kick', 'core/publish/log.jsonl'], f'공개 늦음 예비 {t:%Y-%m-%d %H:%M}({by})')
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
    w('core/runner/jobs.json', {'jobs': [{'name': 'research-hub', 'enabled': False, 'fin_stop': 'x'}]})
    ok.append(due(S(21, 9, 20)) == [])
    w('core/runner/jobs.json', {'jobs': [{'name': 'research-hub'}]})
    ok.append(due(S(21, 9, 20)) == [('research', '2026-12-21')])
    os.remove(os.path.join(HUB, 'core/runner/jobs.json'))
    os.remove(os.path.join(HUB, 'core/seokonomy/issues/2026-12-19.json'))   # 공개 문: 보고만으로는 안 나가고, 멈추면 늦음 경보도 없음
    for d in ('core/publish/req', 'core/publish/ok', 'core/publish/stop', 'core/publish/down', 'core/seokonomy/locked', 'core/seokonomy/down'):
        os.makedirs(os.path.join(HUB, d))
    w('core/publish/gate.json', {'on': ['seokonomy']})
    w('core/seokonomy/locked/2026-12-19.json', {'title': 'x', 'checks': {'ok': True, 'hold_sha': 'h'}})
    t = S(20, 7, 12)
    ok += [ask('seokonomy', t=t, fit=0) == 5, load('core/publish/req/seokonomy-2026-12-19.json')['sha'] == 'h', not has('core/publish/ok/seokonomy-2026-12-19.json'), run('seokonomy', t=t) == 5]
    w('core/publish/stop/seokonomy.json', {'stop': True})
    ok += [run('seokonomy', t=t) == 6, due(t) == [], '멈춤(전략실)' in open(os.path.join(HUB, 'core/publish/log.jsonl')).read()]
    os.remove(os.path.join(HUB, 'core/publish/stop/seokonomy.json'))
    w('core/publish/down/seokonomy-2026-12-12.json', {'down': True})
    ok.append(down_todo() == [])
    w('core/seokonomy/issues/2026-12-12.json', {})
    ok.append(down_todo() == [('seokonomy', '2026-12-12', 'down')])
    os.rename(os.path.join(HUB, 'core/seokonomy/issues/2026-12-12.json'), os.path.join(HUB, 'core/seokonomy/down/2026-12-12.json'))
    ok.append(down_todo() == [])
    w('core/publish/down/seokonomy-2026-12-12.json', {'down': False})
    ok.append(down_todo() == [('seokonomy', '2026-12-12', 'up')])
    print('통과 %d' % len(ok) if all(ok) else ('틀림', ok))
    return 0 if all(ok) else 1


def main(a):
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d   # noqa: E731
    if a[:1] == ['selftest']:
        return selftest()
    if a[:1] == ['run'] and len(a) > 1 and a[1] in PUBS:
        return run(a[1], float(opt('--wait', 0)), '--push' in a)
    if a[:1] == ['ask'] and len(a) > 1 and a[1] in PUBS:
        return ask(a[1], '--push' in a, fit=int(opt('--textfit')) if opt('--textfit') else None)
    if a[:1] == ['down']:
        if '--check' in a:
            L = down_todo()
            print(L or '내리거나 되올릴 판 없음')
            return 1 if L else 0
        return down('--push' in a, opt('--by', '서버'))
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
