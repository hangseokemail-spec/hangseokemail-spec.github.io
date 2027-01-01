#!/usr/bin/env python3
"""상황실 감시기: 이 컴퓨터에서 지금 실제로 도는 AI를 프로세스에서 바로 읽는다 (12/29 석스님 "한번만 완성하면 다시 손댈일이 없는데").

AI나 앱이 "시작했다"고 적어 주기를 기다리지 않는다. codex, agy, claude가 떠 있으면 보이고, 사라지면 끝난 것이다.
새 앱이나 새 작업이 생겨도 이 파일을 고칠 일이 없다. 모델은 부르지 않고, 표준 라이브러리만 쓴다.

  python3 core/workroom/watch.py once              지금 도는 것을 찍는다
  python3 watch.py loop --cloud --alone            클라우드 스레드용(환경 설정 스크립트가 ~/.bashrc에 걸어 두어 셸이 처음 열릴 때 뜬다)
  python3 core/workroom/watch.py loop [--hub 폴더]   5초마다 보고, 달라지면 바로 그대로면 1분마다 상황실로 보낸다(집 컴퓨터, 노트북)
  python watch.py loop --alone                      허브 사본이 없는 컴퓨터용(노트북, watch_setup.ps1이 5분마다 살아 있는지 봄)
                                                   30분마다 AI마다 남은 사용량도 함께 보낸다. 새 코드를 스스로 받는 것은 --update를 줄 때만(클라우드는 늘)
  시험: python3 core/workroom/test_watch.py
서버에서는 order_api.py가 이 파일을 불러 스스로 읽는다(보내는 길 없음).

일하는 중으로 보는 것
  codex exec·review, agy -p, claude -p   떠 있는 동안
  앱이나 터미널에 열어 둔 codex, claude    그 대화 기록 파일이 5분 안에 자란 때(시각과 크기만 보고 속은 읽지 않음)
클라우드 스레드(--cloud)는 일하는 동안만 컨테이너가 깨어 있고 도구를 쓸 때마다 CPU를 쓴다. 3분 안에 쓴 자국이 있으면 일하는 중이다.
스레드의 이름은 컨테이너 안에서 알 수 없어 todo.py on이 적어 둔 것(~/.seoks-thread.json)을 함께 보낸다.
보내는 것은 AI 이름, 일 이름(부른 코드의 이름이나 일감 번호), 시작 시각, 모델뿐이다. 명령 전체, 지시문, 폴더 자리는 보내지 않는다.
"""
import argparse, datetime as dt, glob, hashlib, json, os, re, socket, subprocess, sys, time, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
URL = os.environ.get('WORKROOM_SCAN_URL', 'https://seoks.app/api/workroom/scan')
STEP_S, BEAT_S, OPEN_S, CLOUD_S = 5, 60, 300, 180
CLOUD = False
RAW = 'https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/'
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
            script = next((x for x in a[1:4] if re.search(r'\.(py|js|sh)$', x) and base(x) not in AI), '')
    return label(script, hub) if script else ''


def model(args):
    for i, x in enumerate(args):
        if x in ('-m', '--model') and i + 1 < len(args):
            return re.sub(r'[^\w.-]', '', args[i + 1])[:40]
        if x.startswith('--model='):
            return re.sub(r'[^\w.-]', '', x[8:])[:40]
    return ''


_grow = {}   # 파일 -> [크기, 마지막으로 자란 때, 일하기 시작한 때, 처음 본 때의 시각]
_once = set()   # 한 번 부르는 실행(codex exec, claude -p)이 남긴 기록. 실행이 끝난 뒤 '열어 둔 대화'로 세지 않는다


_say = {}   # 대화 파일마다 마지막으로 적힌 모델


def spoke(f):
    """그 대화가 실제로 쓰는 클로드 모델. 기록 끝에서 모델 이름만 읽고 글은 보내지 않는다. 못 읽으면 빈 글(화면은 '클로드')."""
    try:
        with open(f, 'rb') as h:
            h.seek(max(0, os.path.getsize(f) - 200000))
            m = re.findall(rb'"model"\s*:\s*"(claude-[a-z0-9.-]+)"', h.read())
    except OSError:
        return ''
    return m[-1].decode() if m else ''


def open_talks(home=None, now=None):
    """앱이나 터미널에 열어 둔 대화 가운데 지금 쓰는 것: [(AI, 열쇠, 시작, 파일이 생긴 때)]. 윈도우에서는 파일 시각이 멈춰 있을 때가 있어 크기도 본다."""
    home, now, out = home or os.path.expanduser('~'), now or time.time(), []
    pats = [('astra', os.path.join(home, '.codex', 'sessions', f'{d:%Y}', f'{d:%m}', f'{d:%d}', '*.jsonl'))
            for d in (dt.datetime.fromtimestamp(now - 86400 * i) for i in range(2))]
    pats.append(('ca', os.path.join(home, '.claude', 'projects', '*', '*.jsonl')))
    for who, pat in pats:
        for f in glob.glob(pat):
            try:
                st = os.stat(f)
            except OSError:
                continue
            g = _grow.get(f)
            if g is None:
                g = _grow[f] = [st.st_size, st.st_mtime, st.st_mtime, st.st_mtime]
            else:
                hit = now if st.st_size != g[0] else st.st_mtime
                if hit > g[1]:
                    if hit - g[1] > OPEN_S:   # 쉬다가 다시 쓰기 시작
                        g[2] = hit
                    g[1] = hit
                g[0] = st.st_size
            if now - g[1] < OPEN_S:
                k = hashlib.sha1(os.path.basename(f).encode()).hexdigest()[:8]
                _say[k] = spoke(f) if who == 'ca' else ''
                out.append((who, k, g[2], getattr(st, 'st_birthtime', None) or g[3]))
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
        if not busy(t, p['args']) or any(tool(q) == t and busy(t, q['args']) for q in ch[1:]):   # 같은 AI가 갈라 낸 자식은 세지 않음
            continue
        run.append({'who': AI[t], 'task': title(ch, hub), 'since': iso(p['start'] or now), 'model': model(p['args']) or NAME[AI[t]],
                    'key': f"{p['pid']}-{int(p['start'] or 0)}", 'chain': ' '.join(x for q in ch[1:] for x in q['args'][:6])[:4000]})
    left = {}   # AI마다, 아직 제 기록 파일을 못 찾은 실행의 시작 시각
    for r in run:
        left.setdefault(r['who'], []).append(int(r['key'].split('-')[-1]))
    talks = [t if len(t) > 3 else (*t, t[2]) for t in (open_talks(now=now) if talks is None else talks)]
    for who, key, _, born in talks:
        hit = next((s for s in sorted(left.get(who, []), reverse=True) if s and s - 2 <= born <= s + 60), None)
        if hit is not None:
            left[who].remove(hit)
            _once.add(key)
    seen = {}
    for who, key, t0, _ in talks:
        if key in _once:
            continue
        seen[who] = seen.get(who, 0) + 1
        if who not in live or seen[who] <= len(left.get(who, [])):   # 제 기록을 못 찾은 실행의 수만큼은 뺀다
            continue
        run.append({'who': who, 'task': '열어 둔 대화에서 일하는 중', 'since': iso(t0), 'model': _say.get(key) or NAME[who], 'key': key, 'open': 1})
    return sorted(run, key=lambda r: (r['since'], r['key']))[:40]


# ───────────── 클라우드 스레드 ─────────────
def cloud_id():
    return re.sub(r'\W', '', re.sub(r'^(cse|session)_', '', os.environ.get('CLAUDE_CODE_REMOTE_SESSION_ID', '')))[:40]


class Cloud:
    """도구를 쓴 자국: 이 컨테이너의 claude 프로그램이 쓴 CPU 시간. 가만히 있으면 15초에 1~4칸, 도구를 한 번 부르면 10칸 넘게 는다. 5초마다 보므로 셋을 이어 본다.
    시킨 명령이 도는 동안에는 claude가 CPU를 거의 안 쓰므로(1/1: 도는 스레드 열 가운데 셋이 조용한 것으로 나옴) 명령이 떠 있는지도 본다. 켜 두고 잊은 서버는 30분이 지나면 세지 않는다."""
    def __init__(self):
        self.last, self.t0, self.hit, self.t = None, 0.0, 0.0, 0.0

    def ticks(self):
        n = 0
        for p in procs_linux().values():
            if base(p['args'][0]) == 'claude':
                try:
                    f = open(f"/proc/{p['pid']}/stat").read().rsplit(')', 1)[1].split()
                    n += sum(int(x) for x in f[11:15])
                except (OSError, ValueError):
                    pass
        return n

    def busy(self, ps=None, now=None):
        ps, now = procs_linux() if ps is None else ps, now or time.time()
        return any('shell-snapshots/' in ' '.join(p['args']) and base(ps[p['ppid']]['args'][0]) == 'claude' and now - p['start'] < 1800 for p in ps.values() if p['ppid'] in ps)

    def run(self, now=None, ticks=None, busy=None):
        now, n = now or time.time(), self.ticks() if ticks is None else ticks
        if (self.busy() if busy is None else busy) or self.last is None or n < self.last or n - self.last > 6:
            if now - self.hit > CLOUD_S:
                self.t0 = now
            self.hit, self.last, self.t = now, n, now
        elif now - self.t >= 15:
            self.last, self.t = n, now
        if now - self.hit > CLOUD_S:
            return []
        return [{'who': 'ca', 'task': '스레드에서 일하는 중', 'since': iso(self.t0), 'model': spoke(max(glob.glob(os.path.expanduser('~/.claude/projects/*/*.jsonl')), key=os.path.getmtime, default='')), 'key': cloud_id()[-8:]}]


# ───────────── 보내기 ─────────────
def device():
    if CLOUD:
        return 'cloud-' + cloud_id().lower()
    n = socket.gethostname().lower()   # 한글 이름(학교 컴퓨터)은 그대로 보내지 않고 번호로 바꾼다
    return 'home-' + (n if re.fullmatch(r'[a-z0-9-]{1,48}', n) else 'pc-' + hashlib.sha1(n.encode()).hexdigest()[:10])


THREAD = os.path.expanduser('~/.seoks-thread.json')


def thread():
    """todo.py가 남긴 이 스레드의 이름과 상태. 다른 스레드의 것이 남아 있으면 쓰지 않는다."""
    try:
        d = json.load(open(THREAD, encoding='utf-8'))
        return {k: d.get(k) for k in ('t', 'st', 'at')} if d.get('sid') == cloud_id() else None
    except (OSError, ValueError, AttributeError):
        return None


def last_commit(roots=None, since=None):
    """이 컨테이너에서 마지막으로 올린 것의 제목. 이름을 알리지 않은 스레드도 무슨 일인지 코드가 스스로 알게 한다. 받기만 한 남의 커밋은 reflog에 commit으로 남지 않는다."""
    best = (0, '')
    for p in roots if roots is not None else glob.glob('/home/user/*/.git/logs/HEAD'):
        try:
            with open(p, 'rb') as f:
                f.seek(max(0, os.path.getsize(p) - 20000))
                for ln in f.read().decode('utf-8', 'ignore').splitlines():
                    m = re.search(r'> (\d+) [+-]\d{4}\tcommit(?: \(\w+\))?: (.+)$', ln)
                    if m and int(m[1]) >= best[0]:
                        best = (int(m[1]), m[2].strip()[:60])
        except OSError:
            pass
    return best[1]


def open_prs(roots=None, sid=None, ask=None):
    """이 스레드가 올려 두고 아직 합치지 않은 것의 수. 남아 있으면 끝나지 않은 일이 확실하다. 물어보지 못했으면 None."""
    sid, n, ok = sid or cloud_id(), 0, False
    ask = ask or (lambda repo: json.loads(subprocess.run(['gh', 'api', f'repos/{repo}/pulls?state=open&per_page=100'], capture_output=True, timeout=15, check=True).stdout))
    for d in roots if roots is not None else glob.glob('/home/user/*/.git'):
        try:
            repo = re.search(r'url = \S*?([\w.-]+/[\w.-]+?)(?:\.git)?\s*$', open(d + '/config', encoding='utf-8').read(), re.M)[1]
            mine = open(d + '/HEAD', encoding='utf-8').read().strip().removeprefix('ref: refs/heads/')
            n += sum('session_' + sid in (p.get('body') or '') or mine.startswith('claude/') and p['head']['ref'] == mine for p in ask(repo) if not p['head']['ref'].startswith('claude/todo-'))
            ok = True
        except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
            pass
    return n if ok else None


_prs = {'at': 0.0, 'n': None}


def prs_now():
    """5분마다 한 번만 묻는다."""
    if time.time() - _prs['at'] > 300:
        _prs.update(at=time.time(), n=open_prs())
    return _prs['n']


def send(run, kind='', more=None):
    th = dict(thread() or {}, prs=prs_now()) if CLOUD else None
    if CLOUD and not (th or {}).get('t'):
        th = dict(th or {}, did=last_commit())
    body = {'device': device(), 'sid': cloud_id() if CLOUD else '', **({'thread': th} if th else {}), 'kind': kind, 'run': [{k: v for k, v in r.items() if k != 'chain'} for r in run], **(more or {})}
    req = urllib.request.Request(URL, json.dumps(body, ensure_ascii=False).encode(), {'content-type': 'application/json', 'User-Agent': 'Mozilla/5.0 (seoks-watch/1)'})
    return json.loads(urllib.request.urlopen(req, timeout=10).read() or b'{}').get('ok') is True


def stamp():
    import tempfile
    return os.path.join(tempfile.gettempdir(), 'seoks-watch.stamp')


def rise(rc=None, me=None):
    """컨테이너가 쉬었다 다시 켜지면 파일은 남고 감시기만 꺼진다(1/1 두 스레드가 그랬음). 셸이 처음 열릴 때 다시 뜨도록 한 줄을 걸어 둔다."""
    rc, me = rc or os.path.expanduser('~/.bashrc'), me or os.path.abspath(__file__)
    try:
        old = open(rc, encoding='utf-8', errors='surrogateescape').read() if os.path.exists(rc) else ''
        if 'loop --cloud' not in old:
            with open(rc + '.seoks', 'w', encoding='utf-8', errors='surrogateescape') as f:   # 대화형이 아니면 일찍 끝나는 줄이 있으므로 맨 위에 둔다
                f.write(f"[ -f '{me}' ] && (setsid nohup python3 '{me}' loop --cloud --alone >/dev/null 2>&1 &)\n" + old)
            os.replace(rc + '.seoks', rc)
    except OSError:
        pass


def alive():
    try:
        return time.time() - os.path.getmtime(stamp()) < 90
    except OSError:
        return False


def only():
    """셸이 한꺼번에 여럿 열리면 감시기도 여럿 뜬다(1/1 다시 켜진 컨테이너에서 다섯). 먼저 잡은 하나만 남는다. 프로그램이 끝나면 자물쇠도 저절로 풀린다."""
    try:
        import fcntl
        f = open(stamp() + '.lock', 'w')
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except ImportError:
        return True
    except OSError:
        return None


def fresh_code(d):
    """허브의 새 코드를 받는다. 이 파일이 바뀌었으면 참. 받은 것이 파이썬으로 읽히지 않으면 앞의 것을 그대로 쓴다."""
    new = False
    for rel in ('workroom/watch.py', 'runner/ai_usage.py', 'home/cli.py'):
        p = os.path.join(d, os.path.basename(rel))
        try:
            b = urllib.request.urlopen(urllib.request.Request(RAW + rel, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20).read()
            compile(b, p, 'exec')
            if not os.path.exists(p) or open(p, 'rb').read() != b:
                with open(p + '.new', 'wb') as f:
                    f.write(b)
                os.replace(p + '.new', p)
                new = new or rel.endswith('watch.py')
        except (OSError, SyntaxError, ValueError):
            pass
    return new


def start_usage(d):
    """남은 사용량을 뒤에서 잰다(모델을 부르지 않음). 결과는 usage.json."""
    code = ("import sys;sys.path.insert(0,sys.argv[1]);import ai_usage as A;p=sys.argv[2];o={r['id']:r for r in A.load(p).get('ais') or []};"
            "A.save(p,[A.take(o.get(w),w,A.READ[w]) for w in ('astra','neon','claude-a')])")
    subprocess.Popen([sys.executable, '-c', code, d, os.path.join(d, 'usage.json')], cwd=d, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     env=dict(os.environ, PYTHONUTF8='1'), **({'creationflags': 0x08000000} if os.name == 'nt' else {}))


def usage_of(d):
    try:
        return {'usage': json.load(open(os.path.join(d, 'usage.json'), encoding='utf-8')).get('ais') or []}
    except (OSError, ValueError, AttributeError):
        return None


def loop(hub, kind, alone=False, update=False):
    """새 코드가 오면 스스로 끝나고, 일꾼(worker.py)이 다음 바퀴에 새 코드로 다시 띄운다. 도장이 90초 묵어도 다시 띄운다."""
    if alive():
        return
    lock = only() if CLOUD else True
    if not lock:
        return
    me = os.path.getmtime(os.path.abspath(__file__))
    if CLOUD and alone:
        rise()
    last, sent, cloud = None, 0.0, Cloud() if CLOUD else None
    here, got, used = os.path.dirname(os.path.abspath(__file__)), 0.0, 0.0
    while True:
        if alone:
            try:
                if (cloud or update) and time.time() - got > 600:
                    got = time.time()
                    if fresh_code(here):
                        os.remove(stamp())
                        if hasattr(lock, 'close'):
                            lock.close()
                        subprocess.Popen([sys.executable] + sys.argv, cwd=here, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                         **({'creationflags': 0x08000000 | 0x200} if os.name == 'nt' else {'start_new_session': True}))
                        return
                if not cloud and time.time() - used > 1800:
                    used = time.time()
                    start_usage(here)
            except OSError:
                pass
        try:
            open(stamp(), 'w').close()
            if os.path.getmtime(os.path.abspath(__file__)) != me:
                os.remove(stamp())
                return
        except OSError:
            pass
        try:
            run = cloud.run() if cloud else scan(hub=hub)
            sig = [(r['who'], r['key']) for r in run] + ([thread()] if cloud else [])
            if sig != last or time.time() - sent >= BEAT_S:
                if send(run, kind, usage_of(here) if alone and not cloud else None):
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
    ap.add_argument('--cloud', action='store_true')
    ap.add_argument('--alone', action='store_true')
    ap.add_argument('--update', action='store_true')
    a = ap.parse_args()
    global CLOUD
    CLOUD = a.cloud
    if CLOUD and not cloud_id():
        return
    if a.cmd == 'loop':
        return loop(a.hub, a.kind, a.alone, a.update)
    t = time.time()
    print(json.dumps({'device': device(), 'run': scan(hub=a.hub), 'ms': int((time.time() - t) * 1000)}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
