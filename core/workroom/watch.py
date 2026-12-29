#!/usr/bin/env python3
"""상황실 감시기: 이 컴퓨터에서 지금 실제로 도는 AI를 프로세스에서 바로 읽는다 (12/29 석스님 "한번만 완성하면 다시 손댈일이 없는데").

AI나 앱이 "시작했다"고 적어 주기를 기다리지 않는다. codex, agy, claude가 떠 있으면 보이고, 사라지면 끝난 것이다.
새 앱이나 새 작업이 생겨도 이 파일을 고칠 일이 없다. 모델은 부르지 않고, 표준 라이브러리만 쓴다.

  python3 core/workroom/watch.py once              지금 도는 것을 찍는다
  python3 core/workroom/watch.py loop [--hub 폴더]   15초마다 보고, 달라지면 바로 그대로면 1분마다 상황실로 보낸다(집 컴퓨터, 노트북)
  시험: python3 core/workroom/test_watch.py
서버에서는 order_api.py가 이 파일을 불러 스스로 읽는다(보내는 길 없음).

일하는 중으로 보는 것
  codex exec·review, agy -p, claude -p   떠 있는 동안
  앱이나 터미널에 열어 둔 codex, claude    그 대화 기록 파일이 3분 안에 바뀐 때(파일 시각만 보고 속은 읽지 않음)
보내는 것은 AI 이름, 일 이름(부른 코드의 이름이나 일감 번호), 시작 시각, 모델뿐이다. 명령 전체, 지시문, 폴더 자리는 보내지 않는다.
"""
import argparse, datetime as dt, glob, hashlib, json, os, re, socket, sys, time, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
URL = os.environ.get('WORKROOM_SCAN_URL', 'https://seoks.app/api/workroom/scan')
STEP_S, BEAT_S, OPEN_S = 15, 60, 180
AI = {'codex': 'astra', 'agy': 'gem', 'claude': 'ca'}
NAME = {'astra': 'gpt', 'gem': 'gemini', 'ca': ''}
WORD = re.compile(r'"[^"]*"|\S+')


# ───────────── 프로세스 읽기 ─────────────
def procs_linux(base='/proc'):
    out, hz = {}, os.sysconf('SC_CLK_TCK')
    try:
        boot = next(float(l.split()[1]) for l in open(base + '/stat') if l.startswith('btime'))
    except (OSError, StopIteration):
        return out
    for d in os.listdir(base):
        if not d.isdigit():
            continue
        try:
            st = open(f'{base}/{d}/stat', encoding='utf-8', errors='replace').read()
            args = [a for a in open(f'{base}/{d}/cmdline', 'rb').read().decode('utf-8', 'replace').split('\0') if a]
        except OSError:
            continue
        r = st.rindex(')')
        f = st[r + 2:].split()
        if f[0] == 'Z' or not args:
            continue
        out[int(d)] = {'pid': int(d), 'ppid': int(f[1]), 'args': args, 'start': boot + int(f[19]) / hz}
    return out


def procs_windows():
    import ctypes
    from ctypes import wintypes as W
    k, nt = ctypes.WinDLL('kernel32', use_last_error=True), ctypes.WinDLL('ntdll')

    class PE(ctypes.Structure):
        _fields_ = [('dwSize', W.DWORD), ('cntUsage', W.DWORD), ('pid', W.DWORD), ('heap', ctypes.c_size_t), ('mod', W.DWORD), ('thr', W.DWORD),
                    ('ppid', W.DWORD), ('pri', W.LONG), ('flags', W.DWORD), ('exe', W.WCHAR * 260)]
    k.CreateToolhelp32Snapshot.restype = W.HANDLE
    k.OpenProcess.restype = W.HANDLE
    k.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    k.CloseHandle.argtypes = [W.HANDLE]
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [W.HANDLE, ctypes.POINTER(PE)]
    k.GetProcessTimes.argtypes = [W.HANDLE] + [ctypes.POINTER(W.FILETIME)] * 4
    nt.NtQueryInformationProcess.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.ULONG, ctypes.POINTER(W.ULONG)]
    out, snap, e = {}, k.CreateToolhelp32Snapshot(2, 0), PE()
    e.dwSize = ctypes.sizeof(PE)
    ok = k.Process32FirstW(snap, ctypes.byref(e))
    while ok:
        p = {'pid': e.pid, 'ppid': e.ppid, 'args': [e.exe], 'start': None}
        h = k.OpenProcess(0x1000, False, e.pid)   # PROCESS_QUERY_LIMITED_INFORMATION
        if h:
            t = [W.FILETIME() for _ in range(4)]
            if k.GetProcessTimes(h, *[ctypes.byref(x) for x in t]):
                p['start'] = ((t[0].dwHighDateTime << 32) + t[0].dwLowDateTime) / 1e7 - 11644473600
            n = W.ULONG()
            nt.NtQueryInformationProcess(h, 60, None, 0, ctypes.byref(n))   # ProcessCommandLineInformation
            if 16 <= n.value < 200000:
                buf = ctypes.create_string_buffer(n.value)
                if nt.NtQueryInformationProcess(h, 60, buf, n.value, ctypes.byref(n)) == 0:
                    ln = int.from_bytes(buf.raw[0:2], 'little')
                    off = ctypes.sizeof(ctypes.c_void_p) * 2
                    line = buf.raw[off:off + ln].decode('utf-16-le', 'replace')
                    p['args'] = [e.exe] + [w.strip('"') for w in WORD.findall(line)][1:]
            k.CloseHandle(h)
        out[e.pid] = p
        ok = k.Process32NextW(snap, ctypes.byref(e))
    k.CloseHandle(snap)
    return out


def procs():
    return procs_windows() if os.name == 'nt' else procs_linux()


# ───────────── 무엇이 도나 ─────────────
def base(a):
    return re.sub(r'\.(exe|cmd|js|py)$', '', re.split(r'[\\/]', a)[-1].lower())


def tool(p):
    """codex, agy, claude 가운데 무엇인가. node나 sh로 감싼 것은 안쪽의 진짜 하나만 센다."""
    b = base(p['args'][0])
    return b if b in AI else None


def busy(t, args):
    """한 번 부르고 끝나는 실행인가(그러면 떠 있는 동안 일하는 중)."""
    a = args[1:]
    if t == 'codex':
        sub = next((x for x in a if not x.startswith('-')), '')
        return sub in ('exec', 'e', 'review') or 'exec' in a[:12]
    if t == 'agy':
        return any(x in ('-p', '--print', '--prompt') or x.startswith(('--prompt=', '--print=')) for x in a) and (a or [''])[0] != 'usage'
    return any(x in ('-p', '--print') for x in a) and not any(x.startswith('--input-format') for x in a)


def chain(ps, p):
    seen, out = set(), []
    while p and p['pid'] not in seen and len(out) < 14:
        seen.add(p['pid'])
        out.append(p)
        q = ps.get(p['ppid'])
        if q and q.get('start') and p.get('start') and q['start'] > p['start'] + 2:   # 윈도우: 부모가 끝난 뒤 번호를 다시 쓴 남
            q = None
        p = q
    return out


_doc = {}


def label(script, hub):
    """부른 코드의 이름: 그 파일 첫 설명 줄의 앞 토막. 새 코드가 생겨도 저절로 붙는다."""
    s = script.replace('\\', '/')
    i = s.rfind('/core/')
    rel = s[i + 1:] if i >= 0 else s
    if rel in _doc:
        return _doc[rel]
    out = os.path.splitext(os.path.basename(s))[0]
    for f in (os.path.join(hub or '', rel), script):
        try:
            m = re.search(r'"""\s*(.+)', open(f, encoding='utf-8').read(3000))
        except (OSError, UnicodeDecodeError):
            continue
        if m:
            t = re.split(r'\s[—–:(]|[:(—]|\. ', m.group(1).strip().rstrip('"'))[0].strip()
            out = t[:60] if 3 < len(t) else out
            break
    _doc[rel] = out
    return out


def task(hub, rid):
    try:
        t = json.load(open(os.path.join(hub or '', 'core', 'agents', 'tasks', 'req', rid + '.json'), encoding='utf-8')).get('title')
    except (OSError, ValueError, AttributeError):
        t = None
    return str(t or rid)[:80]


def title(ch, hub):
    """일 이름: 가까운 부모부터 일감 번호, 부른 코드. 없으면 빈 글."""
    script = ''
    for p in ch[1:]:
        a = p['args']
        for i, x in enumerate(a):
            m = re.search(r'([\w.-]+)\.(?:gpt|gemini)\.json$', x)
            if m:
                return task(hub, re.split(r'[\\/]', m.group(1))[-1])
            if x == '--id' and i + 1 < len(a) or x.startswith('--id='):
                return task(hub, re.sub(r'[^\w.가-힣-]', '', x[5:] if '=' in x else a[i + 1])[:60])
        if not script and re.match(r'(python|pythonw|node|bash|sh)[\d.]*$', base(a[0])):
            script = next((x for x in a[1:4] if re.search(r'\.(py|js|sh)$', x)), '')
    return label(script, hub) if script else ''


def model(args):
    for i, x in enumerate(args):
        if x in ('-m', '--model') and i + 1 < len(args):
            return re.sub(r'[^\w.-]', '', args[i + 1])[:40]
        if x.startswith('--model='):
            return re.sub(r'[^\w.-]', '', x[8:])[:40]
    return ''


def open_talks(home=None, now=None):
    """앱이나 터미널에 열어 둔 대화 가운데 지금 쓰는 것: [(AI, 열쇠, 폴더 이름)]. 파일 시각만 본다."""
    home, now, out = home or os.path.expanduser('~'), now or time.time(), []
    day = [dt.datetime.fromtimestamp(now - 86400 * i) for i in range(2)]
    pats = [('astra', os.path.join(home, '.codex', 'sessions', f'{d:%Y}', f'{d:%m}', f'{d:%d}', '*.jsonl')) for d in day]
    pats.append(('ca', os.path.join(home, '.claude', 'projects', '*', '*.jsonl')))
    for who, pat in pats:
        for f in glob.glob(pat):
            try:
                if now - os.stat(f).st_mtime < OPEN_S:   # 목록의 시각은 윈도우에서 늦으므로 파일을 직접 잰다
                    out.append((who, hashlib.sha1(os.path.basename(f).encode()).hexdigest()[:8], f))
            except OSError:
                pass
    return out


def iso(t):
    return dt.datetime.fromtimestamp(t, KST).isoformat(timespec='seconds')


def scan(ps=None, hub=None, talks=None, now=None):
    now = now or time.time()
    ps = procs() if ps is None else ps
    run, live = [], set()
    for p in ps.values():
        t = tool(p)
        if not t:
            continue
        live.add(AI[t])
        ch = chain(ps, p)
        if any(tool(q) == t for q in ch[1:]) or not busy(t, p['args']):   # 같은 AI가 갈라 낸 자식은 세지 않음
            continue
        run.append({'who': AI[t], 'task': title(ch, hub), 'since': iso(p['start'] or now), 'model': model(p['args']) or NAME[AI[t]],
                    'key': f"{p['pid']}-{int(p['start'] or 0)}", 'pids': [q['pid'] for q in ch]})
    n = {}
    for r in run:
        n[r['who']] = n.get(r['who'], 0) + 1
    seen = {}
    for who, key, f in (open_talks(now=now) if talks is None else talks):
        seen[who] = seen.get(who, 0) + 1
        if who not in live or seen[who] <= n.get(who, 0):   # 한 번 부르는 실행도 기록 파일을 남기므로 그 수만큼은 뺀다
            continue
        try:
            t0 = max(os.path.getctime(f), now - 6 * 3600)
        except OSError:
            t0 = now
        run.append({'who': who, 'task': '열어 둔 대화에서 일하는 중', 'since': iso(t0), 'model': NAME[who], 'key': key, 'open': 1})
    return sorted(run, key=lambda r: (r['since'], r['key']))[:40]


# ───────────── 보내기 ─────────────
def device():
    return 'home-' + socket.gethostname().lower()


def send(run, kind=''):
    body = {'device': device(), 'kind': kind, 'run': [{k: v for k, v in r.items() if k != 'pids'} for r in run]}
    req = urllib.request.Request(URL, json.dumps(body, ensure_ascii=False).encode(), {'content-type': 'application/json', 'User-Agent': 'Mozilla/5.0 (seoks-watch/1)'})
    return json.loads(urllib.request.urlopen(req, timeout=10).read() or b'{}').get('ok') is True


def stamp():
    import tempfile
    return os.path.join(tempfile.gettempdir(), 'seoks-watch.stamp')


def alive():
    try:
        return time.time() - os.path.getmtime(stamp()) < 90
    except OSError:
        return False


def loop(hub, kind):
    """새 코드가 오면 스스로 끝나고, 일꾼(worker.py)이 다음 바퀴에 새 코드로 다시 띄운다. 도장이 90초 묵어도 다시 띄운다."""
    if alive():
        return
    me = os.path.getmtime(os.path.abspath(__file__))
    last, sent = None, 0.0
    while True:
        try:
            open(stamp(), 'w').close()
            if os.path.getmtime(os.path.abspath(__file__)) != me:
                os.remove(stamp())
                return
        except OSError:
            pass
        try:
            run = scan(hub=hub)
            sig = [(r['who'], r['key']) for r in run]
            if sig != last or time.time() - sent >= BEAT_S:
                if send(run, kind):
                    last, sent = sig, time.time()
        except Exception as e:  # noqa: BLE001 인터넷이 끊겨도 다음 바퀴에 다시
            print(type(e).__name__, str(e)[:120], file=sys.stderr)
        time.sleep(STEP_S)


def main():
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, 'reconfigure'):
            f.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['once', 'loop'])
    ap.add_argument('--hub', default=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    ap.add_argument('--kind', default='')
    a = ap.parse_args()
    if a.cmd == 'loop':
        return loop(a.hub, a.kind)
    t = time.time()
    print(json.dumps({'device': device(), 'run': scan(hub=a.hub), 'ms': int((time.time() - t) * 1000)}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
