#!/usr/bin/env python3
"""서버 작업 로그 끝을 허브로(12/1 O-hq-12월1일판단 — deploy-site 08:25 실패 원인 보기).
깨우기 `core/runner/kick/log-tail.txt`로 돈다. 비밀값이 섞이지 않게 긴 글자열·키 냄새 나는 줄은 가린다.
쓰는 법: logtail.py --root /srv/seoks --jobs deploy-site --out core/ops/logtail.txt [--n 80]"""
import argparse, glob, json, os, re, subprocess, datetime as dt

LONG = re.compile(r'[A-Za-z0-9_\-+/=]{28,}')
RISKY = re.compile(r'(token|secret|password|passwd|authorization|bearer|api[_-]?key|cookie)', re.I)


def clean(line):
    line = line.rstrip('\n')[:400]
    if RISKY.search(line) and ('=' in line or ':' in line):
        return '‹키 냄새 나는 줄 가림›'
    return LONG.sub('‹가림›', line)


KST = dt.timezone(dt.timedelta(hours=9))


def mtime(p):
    try:
        return dt.datetime.fromtimestamp(os.path.getmtime(p), KST).isoformat(timespec='seconds')
    except OSError:
        return '(못 읽음)'


def unit_since(u):
    """서비스가 켜진 뒤 지난 시간으로 켜진 시각을 낸다(ps etimes — 시간대 표기에 흔들리지 않게)."""
    try:
        run = lambda *a: subprocess.run(a, capture_output=True, text=True, timeout=10).stdout.strip()
        pid = run('systemctl', 'show', '-p', 'MainPID', '--value', u)
        if not pid.isdigit() or pid == '0':
            return '(꺼져 있음)'
        return (dt.datetime.now(KST) - dt.timedelta(seconds=int(run('ps', '-o', 'etimes=', '-p', pid)))).isoformat(timespec='seconds')
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        return f'(못 읽음: {e.__class__.__name__})'


def tail(p, n):
    try:
        with open(p, encoding='utf-8', errors='replace') as f:
            return [clean(x) for x in f.readlines()[-n:]]
    except OSError as e:
        return [f'(못 읽음: {e.__class__.__name__})']


def cpu_look(sec=15):
    """누가 CPU를 쓰나, 구름 쪽이 얼마나 빼앗나(12/31 — 12/30 09:30부터 5초짜리 작업이 80초씩 걸려 줄이 밀림).
    steal이 크면 버스트 몫(크레딧)이 바닥난 것. 프로그램 이름과 스크립트 파일 이름만 적고 인자는 적지 않는다."""
    import time
    tick = os.sysconf('SC_CLK_TCK')

    def snap():
        tot = list(map(int, open('/proc/stat').readline().split()[1:9]))
        ps = {}
        for d in glob.glob('/proc/[0-9]*'):
            try:
                raw = open(d + '/stat').read()
                f = raw[raw.rindex(')') + 2:].split()
                ps[d[6:]] = (raw[raw.index('(') + 1:raw.rindex(')')], int(f[11]) + int(f[12]))
            except (OSError, ValueError, IndexError):
                pass
        return tot, ps

    def script(pid):
        try:
            for a in open(f'/proc/{pid}/cmdline', 'rb').read().decode('utf-8', 'replace').split('\0')[1:4]:
                if re.fullmatch(r'[\w./-]+\.(py|js|mjs|sh)', a):
                    return ' ' + os.path.basename(a)
        except OSError:
            pass
        return ''

    out = [f'## 서버가 눌린 정도({sec}초 재기)']
    try:
        a, pa = snap()
        time.sleep(sec)
        b, pb = snap()
        d = [y - x for x, y in zip(a, b)]
        n = sum(d) or 1
        out.append('- CPU %: ' + ' · '.join(f'{k} {100 * v / n:.1f}' for k, v in zip(('일반', '낮은순위', '시스템', '쉼', '디스크기다림', '인터럽트', '소프트', '빼앗김(steal)'), d)))
        t0 = list(map(int, open('/proc/stat').readline().split()[1:9]))
        out.append(f'- 켜진 뒤 모두: 빼앗김 {100 * t0[7] / (sum(t0) or 1):.1f}% · 쉼 {100 * t0[3] / (sum(t0) or 1):.1f}% · 켜진 지 {float(open("/proc/uptime").read().split()[0]) / 86400:.1f}일')
        out.append('- 부하 ' + open('/proc/loadavg').read().strip() + f' · CPU {os.cpu_count()}개')
        top = sorted(((v[1] - pa.get(p, (v[0], 0 if p not in pa else v[1]))[1], p, v[0]) for p, v in pb.items()), reverse=True)[:12]
        out += [f'- {100 * t / tick / sec:.1f}% {name}{script(p)}' for t, p, name in top if t > 0]
        old = sorted(((v[1], p, v[0]) for p, v in pb.items()), reverse=True)[:12]
        out += ['- 켜진 뒤 가장 많이 쓴 프로그램(초): ' + ' · '.join(f'{name}{script(p)} {t // tick}' for t, p, name in old)]
    except (OSError, ValueError, IndexError) as e:
        out.append(f'- (못 읽음: {e.__class__.__name__})')
    for k in ('cpu', 'io', 'memory'):
        try:
            out.append(f'- 막힘 {k}: ' + ' / '.join(x.strip() for x in open(f'/proc/pressure/{k}')))
        except OSError:
            pass
    try:
        mem = dict(re.findall(r'(MemTotal|MemAvailable|SwapTotal|SwapFree):\s+(\d+)', open('/proc/meminfo').read()))
        out.append('- 메모리(MB): ' + ' · '.join(f'{k} {int(v) // 1024}' for k, v in mem.items()))
    except OSError:
        pass
    use = []
    for f in glob.glob('/sys/fs/cgroup/*/cpu.stat') + glob.glob('/sys/fs/cgroup/*/*/cpu.stat'):
        try:
            use.append((int(re.search(r'usage_usec (\d+)', open(f).read())[1]) // 1000000, f.split('/')[-2]))
        except (OSError, TypeError):
            pass
    out += ['- 서비스별 켜진 뒤 CPU 초: ' + ' · '.join(f'{n} {t}' for t, n in sorted(use, reverse=True)[:20]), '']
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='/srv/seoks')
    ap.add_argument('--jobs', default='deploy-site')
    ap.add_argument('--out', default='core/ops/logtail.txt')
    ap.add_argument('--n', type=int, default=80)
    A = ap.parse_args()
    out = [f'# 서버 작업 로그 끝 — {dt.datetime.now(KST).isoformat(timespec="seconds")}', '']
    # 상태 파일이 언제 쓰였나(12/18 수신기 판정 0943-0950 ① — stance-decide가 안 돈 날, state-quick이 멈춰 있었나 함께 보기)
    out += ['## 실행기 상태 파일 쓰인 시각(KST)']
    for f in sorted(glob.glob(os.path.join(A.root, 'state', 'state-*.json'))):
        out.append(f'- {os.path.basename(f)}: {mtime(f)}')
    out.append('')
    out += cpu_look()
    # 작업실·레이더 API가 새 코드로 다시 켜졌나(12/22 B — 잠금 밖에서 볼 길이 없어서). 시각만, 내용은 안 읽는다
    # 지금 도는 작업 전부(12/23 금융 신선도 — 목록 밖 작업이 허브 잠금을 쥐어 ta-build·regime-daily가 밀린 것을 보려고)
    run = []
    for f in sorted(glob.glob(os.path.join(A.root, 'state', 'state-*.json'))):
        try:
            jobs = json.load(open(f, encoding='utf-8')).get('jobs') or {}
        except (OSError, ValueError):
            continue
        for n, js in jobs.items():
            st, en = str(js.get('last_start') or ''), str(js.get('last_end') or '')
            if st and (not en or en < st):
                run.append(f'- {n} ({os.path.basename(f)}) 시작 {st[:19]}')
    out += ['## 지금 도는 작업(상태 파일 기준)', *(run or ['- 없음']), '']
    # 쥐인 잠금(flock을 잠깐 시험만 — 잡히면 바로 놓음)과 자리별 마지막 차례(12/23 금융 신선도 — 08:35 뒤 큰 작업이 하나도 안 돈 까닭 보기)
    import fcntl
    held = []
    for f in sorted(glob.glob(os.path.join(A.root, 'state', 'locks', '*.lock'))):
        try:
            with open(f, 'a') as fh:
                try:
                    fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    fcntl.flock(fh, fcntl.LOCK_UN)
                except BlockingIOError:
                    held.append(f'- {os.path.basename(f)[:-5]} (파일 시각 {mtime(f)})')
        except OSError:
            pass
    out += ['## 지금 쥐인 잠금', *(held or ['- 없음']), '']
    for n in ('sched.json', 'light_pass.json'):
        try:
            js = json.load(open(os.path.join(A.root, 'state', n), encoding='utf-8'))
            js = {k: v for k, v in js.items() if not isinstance(v, (dict, list))} if isinstance(js, dict) else js
            out += [f'## {n} (파일 시각 {mtime(os.path.join(A.root, "state", n))}, 글자·숫자 칸만)', clean(json.dumps(js, ensure_ascii=False))[:1200], '']
        except (OSError, ValueError):
            out += [f'## {n}: 없음', '']
    out += ['## 작업실 상태 서버(시각만, KST)', f'- seoks-radar-api 켜진 시각: {unit_since("seoks-radar-api")}',
            f'- 서버 order_api.py: {mtime(os.path.join(A.root, "hub/core/workroom/order_api.py"))}',
            f'- 작업실 state.json: {mtime(os.path.join(A.root, "state/radar-data/workroom/state.json"))}', '']
    for j in A.jobs.split(','):
        out += [f'## {j}.log (끝 {A.n}줄)', *tail(os.path.join(A.root, 'logs', f'{j}.log'), A.n), '']
        # 실행기 상태 칸(시작했나·미룸·줄 대기)과 오늘·어제 실행 기록(12/2 picker 편지 — chart-intraday 23:47 회차 확인)
        keep = ('pending', 'last_slot', 'last_start', 'last_end', 'last_status', 'last_ok', 'fail_streak', 'runs_day', 'oom_retry', 'init')
        for f in sorted(glob.glob(os.path.join(A.root, 'state', 'state-*.json'))):
            try:
                js = (json.load(open(f, encoding='utf-8')).get('jobs') or {}).get(j)
            except (OSError, ValueError):
                js = None
            if js:
                out += [f'## 상태 {os.path.basename(f)} · {j} (파일 쓰인 시각 {mtime(f)})', clean(json.dumps({k: js[k] for k in keep if k in js}, ensure_ascii=False)), '']
        q = os.path.join(A.root, 'state', 'queue', j)
        out += [f'## 줄 대기 표시(state/queue/{j}): {"있음" if os.path.exists(q) else "없음"}', '']
        rows = []
        for f in sorted(glob.glob(os.path.join(A.root, 'state', 'log', '*.jsonl')))[-2:]:
            rows += [clean(x) for x in open(f, encoding='utf-8', errors='replace') if f'"job": "{j}"' in x]
        out += [f'## 실행 기록(state/log 최근 이틀) · {j} {len(rows)}줄', *rows[-20:], '']
    # wrangler 자체 기록(배포 실패 메모가 가리키는 곳) — 최근 3개의 오류 둘레만
    homes = {os.path.expanduser('~'), os.path.join(A.root, 'home')}
    logs = sorted({p for h in homes for p in glob.glob(os.path.join(h, '.config', '.wrangler', 'logs', '*.log'))}, key=os.path.getmtime)[-3:]
    for p in logs:
        rows = tail(p, 400)
        hit = [i for i, x in enumerate(rows) if re.search(r'(✘|error|ERROR|Error|fail|429|limit|exceed)', x)]
        pick = sorted({k for i in hit for k in range(max(0, i - 2), min(len(rows), i + 3))})[-60:]
        out += [f'## wrangler {os.path.basename(p)} (오류 둘레 {len(pick)}줄)', *[rows[k] for k in pick], '']
    os.makedirs(os.path.dirname(A.out) or '.', exist_ok=True)
    open(A.out, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print('썼음', A.out, len(out), '줄')


if __name__ == '__main__':
    main()
