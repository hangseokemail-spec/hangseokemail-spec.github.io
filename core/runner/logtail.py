#!/usr/bin/env python3
"""서버 작업 로그 끝을 허브로(12/1 O-hq-12월1일판단 — deploy-site 08:25 실패 원인 보기).
깨우기 `core/runner/kick/log-tail.txt`로 돈다. 비밀값이 섞이지 않게 긴 글자열·키 냄새 나는 줄은 가린다.
쓰는 법: logtail.py --root /srv/seoks --jobs deploy-site --out core/ops/logtail.txt [--n 80]"""
import argparse, glob, json, os, re, subprocess, sys, datetime as dt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hide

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


def io_look(root, sec=20):
    """누가 디스크를 쓰나(12/31 — CPU가 아니라 디스크기다림이 82%였다). 이름만 적고 인자와 경로는 적지 않는다."""
    import struct, time

    def disks():
        r = {}
        for x in open('/proc/diskstats'):
            f = x.split()
            if re.fullmatch(r'(nvme\d+n\d+|xvd[a-z]|sd[a-z]|vd[a-z]|zram\d+)', f[2]):
                r[f[2]] = [int(f[i]) for i in (3, 5, 7, 9, 12)]   # 읽기 수·섹터, 쓰기 수·섹터, 바쁜 ms
        return r

    def groups():
        r = {}
        for d, sub, fs in os.walk('/sys/fs/cgroup'):
            if 'io.stat' in fs:
                try:
                    v = {}
                    for k, n in re.findall(r'(rbytes|wbytes|rios|wios)=(\d+)', open(d + '/io.stat').read()):
                        v[k] = v.get(k, 0) + int(n)
                    if v:
                        r[d[15:] or '/'] = v
                except OSError:
                    pass
            if d.count('/') > 7:
                sub[:] = []
        return r

    def procs():
        r = {}
        for d in glob.glob('/proc/[0-9]*'):
            try:
                raw = open(d + '/stat').read()
                f = raw[raw.rindex(')') + 2:].split()
                try:
                    io = dict(re.findall(r'(read_bytes|write_bytes): (\d+)', open(d + '/io').read()))
                except OSError:
                    io = {}
                r[d[6:]] = (raw[raw.index('(') + 1:raw.rindex(')')], int(f[9]), int(io.get('read_bytes', 0)), int(io.get('write_bytes', 0)), f[0])
            except (OSError, ValueError, IndexError):
                pass
        return r

    out = [f'## 디스크를 누가 쓰나({sec}초 재기)']
    try:
        a, ga, pa = disks(), groups(), procs()
        wait = {}
        for _ in range(sec):
            time.sleep(1)
            for v in procs().values():
                if v[4] == 'D':
                    wait[v[0]] = wait.get(v[0], 0) + 1
        b, gb, pb = disks(), groups(), procs()
        for k, v in b.items():
            d = [y - x for x, y in zip(a.get(k, v), v)]
            out.append(f'- {k}: 읽기 {d[0] / sec:.0f}번/초 {d[1] / 2048 / sec:.1f}MB/초 · 쓰기 {d[2] / sec:.0f}번/초 {d[3] / 2048 / sec:.1f}MB/초 · 바쁨 {d[4] / sec / 10:.0f}% · 켜진 뒤 읽기 {v[1] / 2097152:.0f}GB 쓰기 {v[3] / 2097152:.0f}GB')
        z = {k: 0 for k in ('rbytes', 'wbytes', 'rios', 'wios')}
        dg = sorted(((sum(v.get(k, 0) - ga.get(n, v).get(k, 0) for k in ('rios', 'wios')), n) for n, v in gb.items()), reverse=True)[:15]
        for t, n in dg:
            if t:
                x, y = {**z, **gb[n]}, {**z, **ga.get(n, {})}
                out.append(f'- 묶음 {clean(n)[-90:]}: {t / sec:.0f}번/초 · 읽기 {(x["rbytes"] - y["rbytes"]) / 1048576 / sec:.1f} 쓰기 {(x["wbytes"] - y["wbytes"]) / 1048576 / sec:.1f}MB/초')
        out.append('- 켜진 뒤 묶음별 GB(읽기/쓰기): ' + ' · '.join(f'{clean(n)[-50:]} {v.get("rbytes", 0) / 2**30:.0f}/{v.get("wbytes", 0) / 2**30:.0f}' for n, v in sorted(gb.items(), key=lambda x: -x[1].get('rbytes', 0) - x[1].get('wbytes', 0))[:15]))
        out.append(f'- 디스크를 기다린 프로그램({sec}번 봄): ' + ' · '.join(f'{k} {v}' for k, v in sorted(wait.items(), key=lambda x: -x[1])[:15]))
        dp = [(v[0], v[1] - pa[p][1], v[2] - pa[p][2], v[3] - pa[p][3]) for p, v in pb.items() if p in pa]
        out.append('- 디스크에서 다시 읽은 쪽(번): ' + ' · '.join(f'{x[0]} {x[1]}' for x in sorted(dp, key=lambda x: -x[1])[:10] if x[1]))
        out.append('- 프로그램별 읽기/쓰기MB(보이는 것만): ' + ' · '.join(f'{x[0]} {x[2] >> 20}/{x[3] >> 20}' for x in sorted(dp, key=lambda x: -x[2] - x[3])[:10] if x[2] + x[3]))
    except (OSError, ValueError, IndexError, KeyError) as e:
        out.append(f'- (못 읽음: {e.__class__.__name__})')
    rows = []
    for base in ('repos/all', 'repos'):
        for f in glob.glob(os.path.join(root, base, '*', '.git', 'index')):
            try:
                h = open(f, 'rb').read(12)
                rows.append((struct.unpack('>I', h[8:12])[0], os.path.basename(f[:-11])))
            except (OSError, struct.error):
                pass
    out += ['- 사본별 파일 수: ' + ' · '.join(f'{n} {c}' for c, n in sorted(set(rows), reverse=True)[:40]), '']
    return out


def who_look(sec=60):
    """어떤 명령이 디스크를 기다리나: sec초 동안 1초마다. git은 무슨 일(fetch, log 등)인지와 사본 이름, 부른 프로그램까지만. 다른 인자는 적지 않는다."""
    import time

    def name(pid):
        try:
            v = open(f'/proc/{pid}/cmdline', 'rb').read().decode('utf-8', 'replace').split('\0')
        except OSError:
            return ''
        b = os.path.basename(v[0])
        if b == 'git':
            at, i, sub = '', 1, ''
            while i < len(v):
                if v[i] == '-C':
                    at = os.path.basename(v[i + 1].rstrip('/')) if i + 1 < len(v) else ''
                    i += 2
                elif v[i] == '-c':
                    i += 2
                elif v[i].startswith('-') or not v[i]:
                    i += 1
                else:
                    sub = v[i]
                    break
            if not at:
                try:
                    at = os.path.basename(os.readlink(f'/proc/{pid}/cwd'))
                except OSError:
                    pass
            return f'git {sub if re.fullmatch(r"[a-z-]+", sub) else "?"} [{at}]'
        for a in v[1:4]:
            if re.fullmatch(r'[\w./-]+\.(py|js|mjs|sh)', a):
                return f'{b} {os.path.basename(a)}'
        return b
    seen, wait, flt = {}, {}, {}
    try:
        for _ in range(sec):
            for d in glob.glob('/proc/[0-9]*'):
                pid = d[6:]
                try:
                    raw = open(d + '/stat').read()
                except OSError:
                    continue
                f = raw[raw.rindex(')') + 2:].split()
                key = (pid, f[19])
                if key not in seen:
                    seen[key] = [None, int(f[9]) if _ == 0 else 0, f[1]]
                o = seen[key]
                if f[0] == 'D' or int(f[9]) > o[1]:
                    if o[0] is None:
                        me, up = name(pid), name(f[1])
                        try:   # 어느 서비스가 띄웠나
                            unit = open(d + '/cgroup').read().strip().split('/')[-1]
                        except OSError:
                            unit = ''
                        o[0] = (f'({unit}) ' if unit.endswith('.service') and 'runner' not in unit else '') + (me or raw[raw.index('(') + 1:raw.rindex(')')]) + (f' ← {up}' if up and up not in ('systemd', 'init') else '')
                    if f[0] == 'D':
                        wait[o[0]] = wait.get(o[0], 0) + 1
                    flt[o[0]] = flt.get(o[0], 0) + int(f[9]) - o[1]
                    o[1] = int(f[9])
            time.sleep(1)
    except (OSError, ValueError, IndexError) as e:
        return [f'- (못 읽음: {e.__class__.__name__})', '']
    row = lambda d: [f'- {clean(k)[:150]}: {v}' for k, v in sorted(d.items(), key=lambda x: -x[1])[:22]]
    return [f'## 누가 디스크를 기다리나({sec}번 봄, 본 횟수)', *row(wait), '', '## 디스크에서 읽어 온 쪽(번)', *row(flt), '']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='/srv/seoks')
    ap.add_argument('--jobs', default='deploy-site')
    ap.add_argument('--out', default='core/ops/logtail.txt')
    ap.add_argument('--n', type=int, default=80)
    A = ap.parse_args()
    pat = hide.words(A.root)   # 못 읽으면(None) 작업 로그의 내용은 싣지 않는다
    out = [f'# 서버 작업 로그 끝 — {dt.datetime.now(KST).isoformat(timespec="seconds")}', '']
    # 상태 파일이 언제 쓰였나(12/18 수신기 판정 0943-0950 ① — stance-decide가 안 돈 날, state-quick이 멈춰 있었나 함께 보기)
    out += ['## 실행기 상태 파일 쓰인 시각(KST)']
    for f in sorted(glob.glob(os.path.join(A.root, 'state', 'state-*.json'))):
        out.append(f'- {os.path.basename(f)}: {mtime(f)}')
    out.append('')
    out += cpu_look() + io_look(A.root) + who_look()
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
        out += [f'## {j}.log (끝 {A.n}줄)', *hide.drop(tail(os.path.join(A.root, 'logs', f'{j}.log'), A.n), pat), '']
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
        out += [f'## 실행 기록(state/log 최근 이틀) · {j} {len(rows)}줄', *hide.drop(rows[-20:], pat), '']
    # wrangler 자체 기록(배포 실패 메모가 가리키는 곳) — 최근 3개의 오류 둘레만
    homes = {os.path.expanduser('~'), os.path.join(A.root, 'home')}
    logs = sorted({p for h in homes for p in glob.glob(os.path.join(h, '.config', '.wrangler', 'logs', '*.log'))}, key=os.path.getmtime)[-3:]
    for p in logs:
        rows = tail(p, 400)
        hit = [i for i, x in enumerate(rows) if re.search(r'(✘|error|ERROR|Error|fail|429|limit|exceed)', x)]
        pick = sorted({k for i in hit for k in range(max(0, i - 2), min(len(rows), i + 3))})[-60:]
        out += [f'## wrangler {os.path.basename(p)} (오류 둘레 {len(pick)}줄)', *hide.drop([rows[k] for k in pick], pat), '']
    if pat:   # 상태 칸과 프로그램 이름까지 마지막으로 한 번 더
        out = hide.drop('\n'.join(out).split('\n'), pat)
    os.makedirs(os.path.dirname(A.out) or '.', exist_ok=True)
    open(A.out, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print('썼음', A.out, len(out), '줄')


if __name__ == '__main__':
    main()
