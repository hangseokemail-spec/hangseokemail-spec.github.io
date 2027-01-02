#!/usr/bin/env python3
"""Seoks 서버 실행기 — 깃허브 Actions 대신 아마존 서버(3.34.169.45)가 시계·계산을 맡는다 (2026-11-28 선생님 결정, 주문 O-hq-7).

표준 라이브러리만 쓴다(파이썬 3.10+). 작업표는 같은 폴더의 jobs.json(지휘 본부가 고친다). 서버는 1분마다
허브 저장소를 당겨 작업표를 다시 읽고 스스로 맞춰 돈다 — 서버에 다시 들어갈 일이 없게.

  runner.py tick --lane <줄>       systemd 타이머(seoks-runner@<줄>.timer)가 1분마다 부른다. 그 줄의 차례인 작업을 하나씩.
  runner.py --dry                  지금 차례인 것·다음 시각·빠진 비밀값만 보여 줌(아무것도 안 돌림)
  runner.py --run <작업> [--no-push] [--branch 갈래]   지금 바로 한 번(잠금은 지킴). --branch면 그 갈래로만 올림(시험용)
  runner.py queue <작업>           다음 1분 안에 돌게 줄 세우기
  runner.py list                   작업표 요약
  runner.py flush-log --to <파일>  그날까지의 실행 기록을 허브 core/ops/runner_log.jsonl 에 덧붙인다(runner-log 작업이 부름)

**2GB 모드(2026-11-29 주문 O-hq-15 — 서버를 2GB로 올림, 예전 1GB 모드 O-hq-9)**: 자리 둘.
  · 큰 자리(잠금 `server`, 타이머 seoks-runner@all): 무거운 작업을 포함해 한 번에 하나.
  · 작은 자리(잠금 `light`, 타이머 seoks-runner@light): 예상 최대 메모리(`mem_mb`)가 server.light_mb(100MB) 아래인
    가벼운 작업만, 큰 자리 작업과 동시에 하나까지. `mem_mb`가 없거나 heavy면 작은 자리에서는 안 돈다.
  · 같은 저장소 폴더를 두 작업이 함께 쓰지 않게 저장소 잠금(`repo-<저장소>@<갈래>`), 같은 작업이 두 번 돌지 않게 작업 잠금,
    상태 파일은 상태 잠금(`state`) 안에서만 읽고 쓴다(돌리는 동안에는 놓고, 끝나면 다시 읽어 그 작업 칸만 고침).
'줄(lane)'은 순서·우선순위와 상태 파일 이름일 뿐이다 — 어느 타이머가 깨든 모든 줄의 차례를 함께 본다.
  · 아침 창(jobs.json server.morning, 06:00~08:45)에는 server.morning.order 순서(풍향계 → Picker → Paper 수집 → Bridge → 배포)가 먼저
  · 게임 시간(server.game_hours, 13:00~21:00)에는 `heavy: true` 작업을 시작하지 않고 21시 뒤로 미룬다(메모리 한도는 root 도우미
    seoks-memmode가 seoks.slice에 시간대별로 건다)
  · 작업마다 가장 큰 프로세스 RSS(rss_mb)와 묶음 전체 최고치(cg_mb)를 실행 기록에 남긴다
  · 메모리가 넘쳐 죽으면(OOM) 한 번 다시 돌리고, 게임 시간이면 21시 뒤로 미룬다
  · `where: "cloud"`인 작업은 서버가 돌리지 않는다(클라우드 예약이 맡음 — 지휘 본부가 정함)
  · `once: "2026-11-29T11:30"`(+ `once_until`)이면 그 시각 뒤 한 번만 돈다(성공·실패 모두 기록, once 값을 바꾸면 다시 한 번 — O-hq-13 시험 작업)
  · `nice`(0~19)가 있으면 그 작업만 그만큼 더 양보한다(서비스 기본 Nice=15보다 낮게는 못 내림)
저장소는 줄과 상관없이 한 벌씩(/srv/seoks/repos/all/<저장소>@<갈래>, server.repos의 sparse_exclude면 그 경로는 안 받음).
키 값은 어디에도 쓰지 않는다: 로그에서는 값이 *** 로 가려지고, 저장소 기록에는 작업 이름·시각·성공 여부·메모리만 남는다.
"""
import argparse, concurrent.futures, contextlib, copy, datetime as dt, fcntl, fnmatch, glob, hashlib, json, os, re, shlex, shutil, signal, subprocess, sys, threading, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pressure  # noqa: E402 — 화면과 로그인 먼저(12/30)

KST = dt.timezone(dt.timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
OWNER = 'hangseokemail-spec'
HUB_REPO = 'hangseokemail-spec.github.io'
AUTHORS = {  # 저장소별 커밋 신원(작업에 author가 있으면 그쪽)
    'news-data': ('seoks-paper-bot', 'seoks-paper-bot@users.noreply.github.com'),
    'news': ('seoks-paper-bot', 'seoks-paper-bot@users.noreply.github.com'),
}
DEFAULT_AUTHOR = ('hangseokemail-spec', 'hangseokemail-spec@users.noreply.github.com')

A = None  # 명령줄 설정


# ───────────────────────── 기본 도구 ─────────────────────────
def now_kst():
    if A and A.now:
        return dt.datetime.fromisoformat(A.now).astimezone(KST)
    return dt.datetime.now(KST)


def root(*p):
    return os.path.join(A.root, *p)


def jload(p, default=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def jdump(o, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def say(*a):
    print(now_kst().strftime('%m-%d %H:%M:%S'), *a, flush=True)


PROCS = set()   # 지금 떠 있는 아래 프로세스(묶음 우두머리 pid) — 하드 한도로 끝낼 때 같이 끝냄


def git(args, cwd, check=True, quiet=True, timeout=600):
    p = subprocess.Popen(['git'] + args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True,
                         env=dict(os.environ, GIT_TERMINAL_PROMPT='0'))
    PROCS.add(p.pid)
    try:
        out, err = p.communicate(timeout=timeout)
    except BaseException:   # 시간 초과·TickTimeout — git이 띄운 전송 도우미까지 같이 끝낸다(남으면 다음 차례와 같은 사본을 만짐)
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.wait()
        raise
    finally:
        PROCS.discard(p.pid)
    r = subprocess.CompletedProcess(['git'] + args, p.returncode, out, err)
    if check and r.returncode != 0:
        last = ((r.stderr or r.stdout).strip().splitlines() or [''])[-1]
        raise RuntimeError(f"git {' '.join(args[:2])} 실패: {mask(last)}")
    return r


class TickTimeout(BaseException):
    """잠금을 쥔 채 너무 오래 걸림(12/19 — tick이 상태·저장소 잠금을 쥐고 15분 멈춰 배포가 4시간 섬).
    BaseException이라 작업별 `except Exception`에 삼켜지지 않는다."""


@contextlib.contextmanager
def time_limit(sec, what=''):
    """이 묶음이 sec초를 넘으면 TickTimeout — 잠금 기다림·git 멈춤도 끊긴다(SIGALRM, 큰 실 줄기에서만)."""
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    def boom(*_):
        raise TickTimeout(f'{what} {sec}초 넘음')
    old = signal.signal(signal.SIGALRM, boom)
    signal.alarm(int(sec))
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)


class TickHard(BaseException):
    """tick 전체 하드 한도(TickGuard) — 작업별로 `except TickTimeout`에 삼켜지지 않게 따로 둔다."""


HELD = {}   # 이 tick이 쥔 잠금 {이름: 잡은 때} — 하드 한도 기록에 남김


class TickGuard:
    """tick 하드 시간 한도(12/22 — 잠금을 쥔 채 멈춘 tick이 자리를 끝없이 막지 않게).
    단계마다 phase(이름, 초)로 마감을 새로 적는다. 넘으면 ① 쥔 잠금을 기록하고 ② 큰 줄기에 TickHard를 던져 정리하며 끝내고
    ③ 그래도 GRACE초 안에 단계가 안 바뀌면 아래 프로세스를 끊고 프로세스를 바로 끝낸다(flock은 운영체제가 풂)."""
    GRACE = 60

    def __init__(self, lane):
        self.lane, self.n, self.fired, self.what, self.end = lane, 0, None, '', None
        self.mu = threading.Lock()
        self.stop = threading.Event()
        self.old = signal.signal(signal.SIGUSR1, self._boom)
        threading.Thread(target=self._watch, daemon=True).start()

    def phase(self, what, sec):
        with self.mu:
            self.n, self.what, self.sec, self.end, self.t0 = self.n + 1, what, sec, time.monotonic() + sec, now_kst()

    def close(self):
        with self.mu:
            self.n, self.end = self.n + 1, None
        self.stop.set()
        signal.signal(signal.SIGUSR1, self.old or signal.SIG_DFL)

    def _boom(self, *_):
        if self.fired == self.n:   # 신호가 오는 사이 다음 단계로 넘어갔으면 무시
            raise TickHard(f'tick 하드 한도 — {self.what} {self.sec:.0f}초 넘음')

    def _watch(self):
        while not self.stop.wait(0.5):
            with self.mu:
                late = time.monotonic() - self.end if self.end else -1
                if late < 0:
                    continue
                first = self.fired != self.n
                self.fired = self.n
            if first:
                self._note()
                os.kill(os.getpid(), signal.SIGUSR1)
            elif late > self.GRACE:
                say(f'tick 하드 한도 — {self.what}: 정리도 {self.GRACE}초 넘게 멈춰 바로 끝냄')
                for pid in list(PROCS):
                    try:
                        os.killpg(pid, signal.SIGKILL)
                    except OSError:
                        pass
                os._exit(75)

    def _note(self):
        try:
            held = {k: v for k, v in list(HELD.items())}
            say(f'tick 하드 한도 — {self.lane} · {self.what} {self.sec:.0f}초 넘음 · 쥔 잠금 {held}')
            with open(root('state', 'tick_guard.jsonl'), 'a', encoding='utf-8') as f:
                f.write(json.dumps({'at': now_kst().isoformat(timespec='seconds'), 'lane': self.lane, 'what': self.what, 'limit_s': self.sec,
                                    'since': self.t0.isoformat(timespec='seconds'), 'held': held, 'pid': os.getpid()}, ensure_ascii=False) + '\n')
        except Exception as e:  # noqa: BLE001 — 기록 실패가 한도를 막지 않게
            say('하드 한도 기록 실패', type(e).__name__)


class Lock:
    """flock 잠금. 못 잡으면 ok=False(기다리지 않음). wait=True면 끝까지, 숫자면 그 초만큼만 기다림."""
    def __init__(self, name, wait=False):
        os.makedirs(root('state', 'locks'), exist_ok=True)
        self.name = name
        self.f = open(root('state', 'locks', name + '.lock'), 'w')
        end = time.time() + (wait if not isinstance(wait, bool) else 0)
        while True:
            try:
                fcntl.flock(self.f, fcntl.LOCK_EX | (0 if wait is True else fcntl.LOCK_NB))
                self.ok = True
                HELD[name] = now_kst().strftime('%H:%M:%S')
            except BlockingIOError:
                self.ok = False
                if time.time() < end:
                    time.sleep(0.3)
                    continue
            break

    def release(self):
        if self.ok:
            HELD.pop(self.name, None)
        try:
            fcntl.flock(self.f, fcntl.LOCK_UN)
            self.f.close()
        except OSError:
            pass


def repo_keys(job):
    ks = [f"{job.get('repo', HUB_REPO)}@{job.get('branch', 'main')}" + (f"+{job['own_clone']}" if job.get('own_clone') else '')]
    ks += [f"{c['repo']}@{c.get('branch', 'main')}" + (f"+{c['own']}" if c.get('own') else '') for c in job.get('checkouts', [])]
    return sorted(set(ks))


def take_locks(names):
    """여러 잠금을 한꺼번에(기다리지 않음). 하나라도 못 잡으면 다 놓고 None."""
    got = []
    for n in names:
        lk = Lock(n)
        if not lk.ok:
            lk.release()
            for g in got:
                g.release()
            return None
        got.append(lk)
    return got


def drop_locks(got):
    for g in got or []:
        g.release()


def job_locks(job):
    return take_locks(['job-' + job['name']] + ['repo-' + k.replace('/', '_') for k in repo_keys(job)])


def is_light(job):
    """작은 자리에서 돌 수 있나: heavy가 아니고 예상 최대 메모리(mem_mb)가 server.light_mb 아래."""
    lim = SERVER.get('light_mb', 100)
    return not job.get('heavy') and isinstance(job.get('mem_mb'), (int, float)) and job['mem_mb'] < lim


# ───────────────────────── 비밀값 ─────────────────────────
_SECRETS = None


def secrets():
    global _SECRETS
    if _SECRETS is None:
        _SECRETS = {}
        try:
            for line in open(A.secrets, encoding='utf-8'):
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    v = v.strip()
                    if len(v) > 1 and v[0] == v[-1] == "'" and "'\\''" in v:   # seoks-secret가 작은따옴표로 감싼 값(안의 ' 는 '\'' — 12/12)
                        try:
                            import shlex
                            v = shlex.split(v)[0]
                        except ValueError:
                            v = v.strip("'")
                    else:
                        v = v.strip('"').strip("'")
                    if v:
                        _SECRETS[k.strip()] = v
        except OSError as e:
            if os.path.exists(A.secrets):
                print(f'비밀값 파일을 못 읽음({e.__class__.__name__}) — seoks-fixperm 확인', file=sys.stderr)
        for k, v in os.environ.items():  # 시험용: SEOKS_SECRET_<이름> 환경 변수
            if k.startswith('SEOKS_SECRET_') and v:
                _SECRETS[k[len('SEOKS_SECRET_'):]] = v
        # 깃허브 토큰: 구구탑이 GITHUB_TOKEN 한 줄로 관리(seoks-set-token). 둘 다 있으면 GITHUB_TOKEN이 이긴다
        # (토큰을 바꿀 때 예전 GH_TOKEN 줄이 남아 어긋나지 않게). 작업표의 GH_TOKEN 이름은 그대로 통한다.
        tok = _SECRETS.get('GITHUB_TOKEN') or _SECRETS.get('GH_TOKEN')
        if tok:
            _SECRETS['GITHUB_TOKEN'] = _SECRETS['GH_TOKEN'] = tok
        # 제미나이 API 막음(2026-12-10 02:41 석스님 "안티그래비티 cli, 제미나이 채팅으로만 쓰고 유료 api 호출 하지마..즉시 전환").
        # core/agents/gemini_policy.json 의 api가 true가 아니면 어떤 작업에도 제미나이 키를 넘기지 않는다 — 코드 어디서 API를
        # 부르려 해도 키가 없어 못 부른다(제미나이 일은 agy CLI·제미나이 채팅 통로로만).
        if not gemini_api_allowed():
            for k in GEMINI_KEYS:
                _SECRETS.pop(k, None)
    return _SECRETS


GEMINI_KEYS = ('GEMINI_API_KEY', 'GEMINI_RESEARCH_KEY', 'GOOGLE_API_KEY')


def gemini_api_allowed():
    """제미나이 API 허용 여부 — 정책 파일이 없거나 못 읽어도 막는 쪽(False)."""
    try:
        pol = json.load(open(os.path.join(HERE, '..', 'agents', 'gemini_policy.json'), encoding='utf-8'))
        return pol.get('api') is True
    except Exception:
        return False


# 서버에 꼭 있어야 할 비밀값 이름(2026-11-29 지휘 본부 13개 + 배포·깃허브) — 값은 어디에도 안 씀
SECRET_NAMES = ['GITHUB_TOKEN', 'CLOUDFLARE_API_TOKEN', 'CLOUDFLARE_ACCOUNT_ID',
                'FINVIZ_API_KEY', 'FINVIZ_AUTH', 'FINVIZ_KEY', 'FRED_KEY', 'ONESIGNAL_KEY', 'TG_API_ID', 'TG_API_HASH',
                'YOUTUBE_API_KEY', 'DART_API_KEY', 'ANTHROPIC_API_KEY', 'SEC_UA',
                'TOSS_CLIENT_ID', 'TOSS_CLIENT_SECRET', 'KIS_APP_KEY', 'KIS_APP_SECRET']


# 대체 이름(O-hq-키대체, 2026-11-29): 서버 비밀값 파일에 왼쪽 이름이 없으면 오른쪽 이름의 값을 그 작업 환경에만
# 왼쪽 이름으로 넣어 준다(_SECRETS는 바꾸지 않음 — 상태 보고에 '대체(이름)'으로 보이게). 값은 출력·기록하지 않는다.
# 쓰임이 같은 값일 때만 둔다: FINVIZ_KEY(얼리기 finviz_snap)·FINVIZ_API_KEY(Paper)·FINVIZ_AUTH(풍향계)는 모두
# elite.finviz.com 내보내기의 auth= 토큰(한 계정 한 토큰) — Paper 쪽은 주소째 넣어도 되게 토큰만 꺼낸다(finviz).
# GEMINI_RESEARCH_KEY는 대체하지 않는다: 무료 GEMINI_API_KEY와 다른 유료 프로젝트(과금·할당량 분리)이고, 코드가 이미
# 없으면 무료 키로 넘어간다 — 무료 키를 유료 이름으로 넣으면 유튜브 12편·6일꾼·60분 같은 유료 설정이 무료 키에 걸리고
# api_log가 무료 사용을 유료로 적는다.
ALIASES = {'FINVIZ_KEY': [('FINVIZ_API_KEY', 'finviz'), ('FINVIZ_AUTH', 'finviz')]}
# 없어도 되는 이름(대체하지 않음) — 상태 보고에 이유만 붙인다
SECRET_NOTES = {}  # 제미나이 키 두 개는 12/10부터 쓰지 않음(gemini_policy.json) — 꼭 있어야 할 목록에서도 뺐다
_ALIAS_VALS = set()


def _norm(v, how):
    if how == 'finviz':
        m = re.search(r'auth=([^&\s]+)', v) or re.search(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}', v)
        return (m.group(1) if m.groups() else m.group(0)) if m else v.strip()
    return v


def resolve_secret(name, sec=None):
    """(값, 대체한 이름) — 직접 있으면 (값, None), 대체로 채우면 (값, 원래 이름), 없으면 (None, None)."""
    sec = secrets() if sec is None else sec
    if name in sec:
        return sec[name], None
    for src, how in ALIASES.get(name, []):
        if src in sec:
            v = _norm(sec[src], how)
            if v:
                _ALIAS_VALS.add(v)
                return v, src
    return None, None


def has_secret(name, sec=None):
    return resolve_secret(name, sec)[0] is not None


def missing_env(job, sec=None):
    """꼭 필요한 비밀값(env) 가운데 없는 이름 — env_map으로 대신 들어오는 것은 있는 셈."""
    sec = secrets() if sec is None else sec
    return [n for n in job.get('env', []) if not has_secret(n, sec) and not (n in job.get('env_map', {}) and job['env_map'][n] in sec)]


def mask(s):
    for v in list(secrets().values()) + list(_ALIAS_VALS):
        if len(v) >= 6:
            s = s.replace(v, '***')
    return re.sub(r'(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-ant-[A-Za-z0-9_-]{10,})', '***', s)


# ───────────────────────── 시각표(cron, KST) ─────────────────────────
def _field(spec, lo, hi):
    out = set()
    for part in spec.split(','):
        step = 1
        if '/' in part:
            part, s = part.split('/')
            step = int(s)
        if part == '*':
            a, b = lo, hi
        elif '-' in part:
            a, b = map(int, part.split('-'))
        else:
            a = b = int(part)
        out.update(range(a, b + 1, step))
    return out


def cron_parse(expr):
    m, h, dom, mon, dow = expr.split()
    dows = _field(dow, 0, 7)
    if 7 in dows:
        dows.add(0)
    return (_field(m, 0, 59), _field(h, 0, 23), _field(dom, 1, 31), _field(mon, 1, 12), dows, dom != '*', dow != '*')


def cron_match(c, t):
    mi, ho, dom, mon, dow, rdom, rdow = c
    if t.minute not in mi or t.hour not in ho or t.month not in mon:
        return False
    d_ok, w_ok = t.day in dom, ((t.weekday() + 1) % 7) in dow
    if rdom and rdow:
        return d_ok or w_ok
    return d_ok and w_ok


def last_slot(job, start, end):
    """[start, end] 안에서 가장 늦은 시각표 시각(분 단위)."""
    cs = [cron_parse(e) for e in (job.get('cron') or [])]
    if not cs:
        return None
    t = end.replace(second=0, microsecond=0)
    while t >= start:
        if any(cron_match(c, t) for c in cs):
            return t
        t -= dt.timedelta(minutes=1)
    return None


def next_slots(job, n=2):
    cs = [cron_parse(e) for e in (job.get('cron') or [])]
    out, t = [], now_kst().replace(second=0, microsecond=0) + dt.timedelta(minutes=1)
    for _ in range(60 * 24 * 8):
        if any(cron_match(c, t) for c in cs):
            out.append(t.strftime('%a %m-%d %H:%M'))
            if len(out) >= n:
                break
        t += dt.timedelta(minutes=1)
    return out


# ───────────────────────── 작업표·상태 ─────────────────────────
def load_jobs():
    p = A.jobs or os.path.join(HERE, 'jobs.json')
    d = jload(p)
    if not d:
        sys.exit(f'작업표를 못 읽음: {p}')
    for j in d['jobs']:   # 빈값(null) 칸 하나가 매분 차례와 runner-log를 통째로 끊은 일(12/19 workroom-assign env_opt) 막기 — 없는 칸과 같게
        for k in ('env', 'env_opt', 'env_map'):
            if k in j and j[k] is None:
                del j[k]
    jobs = {j['name']: j for j in d['jobs']}
    JOBS.clear()
    JOBS.update(jobs)
    SERVER.clear()
    SERVER.update(d.get('server') or {})
    return d, jobs


JOBS = {}    # 이름 → 작업(load_jobs가 채움) — 뒤잇기가 앞 작업의 지금 줄을 찾을 때
SERVER = {}  # jobs.json 'server' 칸(2GB 모드 설정)
# skip_if를 보는 실행 이유 기본값 — 12/11 검수 12: once 잡이 skip_if를 평가하지 않아 04:05 안전장치가 오작동(상대 경로 탓이 아니었음).
SKIP_ON_DEFAULT = ['cron', 'after', 'queue', 'once']


SKIP_IF_TIMEOUT = 60   # skip_if 검사 제한 시간(초) — 멈춘 검사가 자리를 잡고 있지 않게(GPT 9·Astra 검토 ⑤). 잡마다 skip_if_timeout으로 바꿈


def skip_check(job, cwd, env, logf):
    """skip_if 실행 → 0(건너뜀) · 1(돌림) · None(엄격 잡의 검사 오류). 엄격 잡(skip_if_strict)은 반환값 0=생략, 1=실행, 나머지·시간 초과=오류.
    엄격이 아닌 잡은 예전처럼 0이 아니면 돌리되, 시간 초과도 돌림으로 읽는다."""
    strict = bool(job.get('skip_if_strict'))
    try:
        r = subprocess.run(['bash', '-c', job['skip_if']], cwd=cwd, env=env, stdout=logf, stderr=subprocess.STDOUT,
                           timeout=job.get('skip_if_timeout', SKIP_IF_TIMEOUT))
        rc = r.returncode
    except subprocess.TimeoutExpired:
        logf.write(f"skip_if 시간 초과({job.get('skip_if_timeout', SKIP_IF_TIMEOUT)}초)\n")
        return None if strict else 1
    if rc == 0:
        return 0
    if rc == 1 or not strict:
        return 1
    logf.write(f'skip_if 끝 코드 {rc}(엄격 잡 — 0 생략·1 실행만 정상)\n')
    return None


def skip_if_warnings(jobs):
    """skip_if가 있는데 그 잡이 실제로 도는 이유(once·cron·after)에서는 평가되지 않는 잡 — 잡 검사 경고(12/11 검수 12)."""
    out = []
    for j in jobs.values():
        if not j.get('skip_if') or not j.get('enabled', True):
            continue
        on = j.get('skip_on', SKIP_ON_DEFAULT)
        ways = [w for w, k in (('once', 'once'), ('cron', 'cron'), ('after', 'after')) if j.get(k)]
        miss = [w for w in ways if w not in on]
        if ways and len(miss) == len(ways):
            out.append(f"{j['name']}: skip_if가 있는데 실행 이유 {'/'.join(ways)}에서 평가 안 됨(skip_on {on})")
    return out


def _hm(t):
    h, m = map(int, t.split(':'))
    return h * 60 + m


def in_window(now, frm, to):
    x, a, b = now.hour * 60 + now.minute, _hm(frm), _hm(to)
    return a <= x < b if a <= b else (x >= a or x < b)


def game_time(now):
    g = SERVER.get('game_hours')
    return bool(g) and in_window(now, g[0], g[1])


def game_end(now):
    """게임 시간이 끝나는 시각(오늘 21:00 등)."""
    h, m = map(int, SERVER.get('game_hours', ['13:00', '21:00'])[1].split(':'))
    t = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return t if t > now else t + dt.timedelta(days=1)


def hold_until(job, now):
    """지금 시작하면 안 되는 작업이면 풀리는 시각: 무거운 작업은 게임 시간 끝, not_during 창이면 그 창 끝."""
    if job.get('heavy') and game_time(now):
        return game_end(now)
    for a, b in job.get('not_during', []):
        if in_window(now, a, b):
            h, m = map(int, b.split(':'))
            t = now.replace(hour=h, minute=m, second=0, microsecond=0)
            return t if t > now else t + dt.timedelta(days=1)
    return brief_hold(job, now)


def brief_hold(job, now):
    """브리프 잠금 창(12/10 B 실행기 — 08:20·08:23·08:26 brief-lock이 허브 저장소 잠금을 못 잡아 10분 늦음):
    server.brief_window의 요일에, 오래 걸릴 수 있는 작업(est_min, 없으면 min(timeout_min, est_cap))이
    lock 시각 전에 끝나지 못할 때부터 to까지는 시작하지 않는다 — 허브 저장소 잠금을 brief-lock·release에 비워 둔다.
    exempt_prefix·allow 작업과 짧은 작업(short_min 이하)은 그대로.
    12/13 W50: 같은 규칙을 server.hold_windows(목록)에도 — 석코노미 일 06:40~07:00(12/13 잠금 18분 밀림).
    창마다 locked(판 파일 틀, {date}) · locked_days_back(판 키가 며칠 앞인가 — 석코노미는 토요일 키라 1)."""
    for bw in [SERVER.get('brief_window')] + list(SERVER.get('hold_windows') or []):
        t = _window_hold(job, now, bw)
        if t:
            return t
    return None


def _window_hold(job, now, bw):
    if not bw or now.weekday() not in bw.get('weekdays', [1, 2, 3, 4, 5]):
        return None
    nj = JOBS.get(bw.get('needs_job') or '')
    if nj is not None and not nj.get('enabled', True):   # 12/31: 지키려는 발행 작업이 꺼져 있으면 창도 쉼 — 멈춘 브리프의 판을 09:30까지 기다리느라 스무 개가 한꺼번에 밀렸다
        return None
    name = job['name']
    if name in bw.get('allow', []) or any(name.startswith(p) for p in bw.get('exempt_prefix', ['brief-'])):
        return None
    hub_key = f'{HUB_REPO}@main'
    # 허브 저장소 잠금과 안 부딪히는 작업은 막지 않음(동료 검토 12/10) — 단 큰 자리 작업은 저장소와 상관없이 막는다:
    # 12/22 etf-us-changes-kick(news-data, 큰 자리 8분)이 08:15에 시작해 brief-lock(큰 자리)이 08:20 → 08:23으로 밀림(A 신선도)
    if hub_key not in repo_keys(job) and (is_light(job) or bw.get('seat_hold') is False):
        return None
    est = job.get('est_min', min(job.get('timeout_min', 30), bw.get('est_cap', 25)))
    if est <= bw.get('short_min', 4):
        return None
    lk = _hm(bw.get('lock', '08:20'))
    x = now.hour * 60 + now.minute
    if lk - est <= x < _hm(bw.get('to', '08:35')):
        h, m = map(int, bw.get('to', '08:35').split(':'))
        return now.replace(hour=h, minute=m, second=0, microsecond=0)
    # to가 지나도 오늘 판이 아직 안 잠겼으면 max_to까지 3분씩 더 미룸(긴 작업이 복구 회차를 막지 않게)
    if _hm(bw.get('to', '08:35')) <= x < _hm(bw.get('max_to', '09:30')):
        key = (now.date() - dt.timedelta(days=bw.get('locked_days_back', 0))).isoformat()
        locked = os.path.join(root('hub'), *bw.get('locked', 'core/brief/locked/{date}.json').format(date=key).split('/'))
        if not os.path.exists(locked):
            mx = now.replace(hour=_hm(bw.get('max_to', '09:30')) // 60, minute=_hm(bw.get('max_to', '09:30')) % 60, second=0, microsecond=0)
            return min(now.replace(second=0, microsecond=0) + dt.timedelta(minutes=3), mx)   # max_to를 넘기지 않음(GPT 검토 12/13)
    return None


def heavy_cut(job, now):
    """아침 창 보호(12/19 — chart-daily가 42분 큰 자리를 쥠): server.heavy_guard 창에 시작한 heavy 작업은 (최대 분, 미룰 시각들). 아니면 None.
    미룰 시각은 작업의 defer_to가 있으면 그것, 없으면 heavy_guard의 것 — 글자 하나나 목록(12/22: ["08:45", "21:00"])."""
    g = SERVER.get('heavy_guard') or {}
    if not job.get('heavy'):
        return None
    for w in g.get('windows', []):
        if ((now.weekday() + 1) % 7) in cron_parse('0 0 * * ' + w['days'])[4] and in_window(now, w['from'], w['to']):
            return float(g.get('max_min', 30)), job.get('defer_to') or g.get('defer_to', '21:00')
    return None


def defer_time(at, t):
    """미룰 시각 목록에서 '지금+10분보다 뒤인 같은 날 첫 시각'. 남은 시각이 없으면 다음 날로 넘기지 않고 10분 뒤
    (12/22: 꺼진 게임 시간에 맞춘 21:00 하나뿐이라 아침에 끊긴 chart-daily가 11시간 밀림)."""
    soon = t + dt.timedelta(minutes=10)
    for hm in sorted([at] if isinstance(at, str) else at):
        h, m = map(int, hm.split(':'))
        x = t.replace(hour=h, minute=m, second=0, microsecond=0)
        if x > soon:
            return x
    return soon


def mem_free_mb():
    """남은 메모리(MB, /proc/meminfo MemAvailable). 못 읽으면 0 — 작은 자리 둘째는 쉰다."""
    try:
        for line in open('/proc/meminfo'):
            if line.startswith('MemAvailable:'):
                return int(line.split()[1]) // 1024
    except OSError:
        pass
    return 0


def guard_cfg(now):
    """화면과 로그인 먼저(pressure.py) 값. 없거나 off거나 아침 발행 창이면 None."""
    g = SERVER.get('guard') or {}
    if not g or g.get('off'):
        return None
    for w in (SERVER.get('heavy_guard') or {}).get('windows', []):
        if ((now.weekday() + 1) % 7) in cron_parse('0 0 * * ' + w['days'])[4] and in_window(now, w['from'], w['to']):
            return None
    return g


def guard_hold(job, g, busy):
    """지금 시작하면 화면이 느려질 큰 작업인가. busy = pressure.tight(g)."""
    if not g or is_light(job) or job['name'] in g.get('allow', []) or job['name'].startswith(('brief-', 'seokonomy-')):
        return False
    return busy or mem_free_mb() < min(job.get('mem_mb') or 100, g.get('need_max_mb', 400)) + g.get('reserve_mb', 150)


def big_busy():
    """큰 자리가 지금 작업을 돌리는 중인가(잠금만 시험하고 바로 놓음)."""
    k = Lock('server')
    k.release()
    return not k.ok


def light_pass(job, js, sched, now, second=False):
    """큰 작업이라도 작은 자리에서 돌려도 되나(작업표 light_if, 12/19 배포): 큰 자리가 지금 차 있고 — 그 상태로 big_busy_min분 넘게 차례를 못 봤거나
    (긴 작업·멈춤) 이 작업의 마지막 성공이 stale_min분을 넘었고 — 남은 메모리가 free_mb 이상일 때만. 큰 자리가 비어 있으면 거기서 돈다."""
    c = job.get('light_if')
    if not c or (second and not c.get('second')):   # 1/2: 둘째 자리는 light_if.second를 켠 몇 초짜리만(남은 사용량 재기 20초가 긴 작업 둘 뒤에서 한 시간 넘게 밀림)
        return False
    def old(t, m):
        try:
            return now - dt.datetime.fromisoformat(t) > dt.timedelta(minutes=m)
        except (TypeError, ValueError):
            return False
    sv = Lock('server')
    idle = sv.ok
    sv.release()
    if idle or not (old(sched.get('last_tick') or sched.get('last_eval'), c.get('big_busy_min', 20)) or old(js.get('last_ok'), c.get('stale_min', 60))):
        return False
    free = mem_free_mb()
    return free is not None and free >= c.get('free_mb', 900)


def passing():
    """작은 자리에서 큰 작업(light_if)이 도는 중이면 그 이름 — 그동안 큰 자리는 heavy_mb 이상 작업을 새로 시작하지 않는다."""
    p = jload(root('state', 'light_pass.json')) or {}
    if not p.get('job'):
        return None
    lk = Lock('job-' + p['job'])
    free = lk.ok
    lk.release()
    return None if free else p['job']


def morning_rank(now, name):
    mo = SERVER.get('morning') or {}
    if not mo or not in_window(now, mo.get('from', '06:00'), mo.get('to', '08:45')):
        return 0
    order = mo.get('order', [])
    return order.index(name) if name in order else len(order)


def installed_lanes():
    p = root('state', 'lanes.txt')
    try:
        return set(open(p).read().split())
    except OSError:
        return None


def lane_of(job):
    lane = job.get('lane', 'main')
    inst = installed_lanes()
    if inst is not None and lane not in inst:
        return 'main'  # 타이머가 없는 새 줄은 main 줄이 맡는다(bootstrap을 다시 돌리면 제 줄이 생김)
    return lane


def state_path(lane):
    return root('state', f'state-{lane}.json')


def read_state(lane):
    return jload(state_path(lane), None)


def job_states(jobs):
    """{작업: 상태} — 줄을 옮긴 작업은 옛 줄 상태 파일에도 칸이 남아 있다(12/22: brief-lock이 돌았는데 빈 칸이 덮음).
    작업표에 있는 작업은 지금 줄(lane_of)의 것만, 작업표에 없는 옛 작업은 가장 늦게 끝난 것."""
    out = {}
    for f in sorted(os.listdir(root('state'))) if os.path.isdir(root('state')) else []:
        if f.startswith('state-') and f.endswith('.json'):
            for n, v in ((jload(root('state', f), {}) or {}).get('jobs') or {}).items():
                if n in jobs:
                    if f == f'state-{lane_of(jobs[n])}.json':
                        out[n] = v
                elif n not in out or str(v.get('last_end') or '') > str(out[n].get('last_end') or ''):
                    out[n] = v
    return out


def all_job_state(name, jobs=None):
    job = (jobs or {}).get(name)
    if job:
        return ((read_state(lane_of(job)) or {}).get('jobs') or {}).get(name, {})
    return job_states({}).get(name, {})


# ───────────────────────── 저장소 ─────────────────────────
def repo_url(repo):
    return f'https://github.com/{OWNER}/{repo}.git'


def repo_dir(lane, repo, branch, own=None):
    # 저장소마다 한 벌(news-data 세 벌 → 한 벌). 두 자리가 같은 폴더를 함께 쓰지 않게 저장소 잠금(repo_locks)
    # own(작업표 own_clone, 12/19): 그 작업만 쓰는 따로 한 벌 — 배포가 긴 작업(chart-daily 등)의 허브 잠금을 기다리지 않게
    return root('repos', 'all', f'{repo}@{branch}' + (f'+{own}' if own else ''))


def drop_stale_locks(d):
    """시간 한도로 끊긴 git이 남긴 잠금 파일을 치움 — 저장소(조종) 잠금을 쥔 쪽만 부른다(안 치우면 그 사본이 계속 실패)."""
    g = os.path.join(d, '.git')
    for n in [os.path.join(g, x) for x in ('index.lock', 'shallow.lock', 'HEAD.lock', 'FETCH_HEAD.lock', 'config.lock', 'packed-refs.lock')] \
            + [os.path.join(w, f) for w, _, fs in os.walk(os.path.join(g, 'refs')) for f in fs if f.endswith('.lock')]:
        try:
            os.remove(n)
        except OSError:
            pass


def link_or_copy(src, dst):
    """사본 베끼기: git 객체(한번 쓰면 안 바뀜)는 하드 링크로 나눠 쓰고, 나머지는 복사(12/24 디스크 90%)."""
    sep = os.sep
    if f'{sep}.git{sep}objects{sep}' in src and f'{sep}objects{sep}info{sep}' not in src:
        try:
            os.link(src, dst)
            return dst
        except OSError:
            pass
    return shutil.copy2(src, dst)


def ahead(d):
    """아직 못 올린 내 커밋 수(원격 갈래 기준). 모르면 0."""
    r = git(['rev-list', '--count', 'FETCH_HEAD..HEAD'], cwd=d, check=False)
    try:
        return int((r.stdout or '0').strip() or 0)
    except ValueError:
        return 0


def lost_alternate(d):
    """백업 거울의 객체를 빌려 쓰는 사본(disk.py share, 12/24)인데 그 거울이 사라졌나 — 그러면 사본을 새로 받아야 한다."""
    try:
        with open(os.path.join(d, '.git', 'objects', 'info', 'alternates'), encoding='utf-8') as f:
            return any(p.strip() and not os.path.isdir(p.strip()) for p in f)
    except OSError:
        return False


def own_sparse(d, repo, own):
    """작업용 따로 사본(own_clone)에는 큰 그림 파일을 펼치지 않는다(12/24 디스크 90%). own_full 에 적힌 사본(배포)은 전부 펼침.
    own_only[<사본>]이 있으면 그 폴더들만 펼친다(1/1 — 장부 sask 사본은 물음 폴더와 크레딧 일감만)."""
    conf = (SERVER.get('repos') or {}).get(repo) or {}
    ex, base = conf.get('own_sparse_exclude') or [], conf.get('sparse_exclude') or []
    only = (conf.get('own_only') or {}).get(own)
    if only:   # 1/1 수신기 판정: 자주 도는 작업의 사본은 그 작업이 읽고 쓰는 폴더만(맨 위 파일은 둠)
        want = ['/*', '!/*/'] + list(only) + ['!' + x for x in base + ex]
    elif ex and own not in conf.get('own_full', []):
        want = ['/*'] + ['!' + x for x in base + ex]
    elif base:
        want = ['/*'] + ['!' + x for x in base]
    else:
        want = None
    on = (git(['config', '--get', 'core.sparseCheckout'], cwd=d, check=False).stdout or '').strip() == 'true'
    if want is None:   # 목록에서 빠졌으면 다시 다 펼친다(펼치지 않은 채 남으면 작업이 파일을 못 찾음)
        if on:
            git(['sparse-checkout', 'disable'], cwd=d, timeout=1800)
        return
    try:   # disable 뒤에도 규칙 파일은 남으므로 켜져 있을 때만 같다고 본다
        with open(os.path.join(d, '.git', 'info', 'sparse-checkout'), encoding='utf-8') as f:
            if on and f.read().split() == want:
                return
    except OSError:
        pass
    git(['sparse-checkout', 'set', '--no-cone', *want], cwd=d, timeout=1800)


def ensure_repo(lane, repo, branch='main', fresh=True, own=None, timeout=1800, keep=False):
    """keep(12/24 계좌별 추천 wealth-acct): 한 번 적으면 고치지 않는 기록을 쓰는 사본 — 올리기가 실패해 남은 내 커밋을 버리지 않고
    원격 위에 다시 얹는다(옛 장부로 돌아가 다른 값을 적지 않게). 얹다 부딪히면 사본을 그대로 두고 멈춘다(사람이 봐야 함)."""
    d = repo_dir(lane, repo, branch, own)
    base = repo_dir(lane, repo, branch)
    if lost_alternate(d):
        say(f'{os.path.basename(d)}: 빌려 쓰던 백업 거울이 없어 새로 받음')
        shutil.rmtree(d, ignore_errors=True)
    if own and not os.path.isdir(os.path.join(d, '.git')) and os.path.isdir(os.path.join(base, '.git')) and not lost_alternate(base):
        # 처음 한 번은 이미 받아 둔 사본의 .git을 베낌(새로 받기보다 싸다) — 아래 fetch·reset이 최신으로 맞춤
        tmp = d + '.new'
        shutil.rmtree(tmp, ignore_errors=True)
        bl = Lock('repo-' + f'{repo}@{branch}'.replace('/', '_'))
        try:
            if not bl.ok:
                raise RuntimeError('다른 작업이 쓰는 중')
            shutil.copytree(os.path.join(base, '.git'), os.path.join(tmp, '.git'), symlinks=True, ignore=shutil.ignore_patterns('*.lock', 'rebase-*', 'tmp_*'),
                            copy_function=link_or_copy)
            git(['rev-parse', '--verify', '-q', 'HEAD^{tree}'], cwd=tmp)
            shutil.rmtree(d, ignore_errors=True)
            os.rename(tmp, d)
        except (OSError, shutil.Error, RuntimeError) as e:   # 베끼는 사이 다른 작업이 고침 — 아래에서 새로 받는다
            say(f'사본 베끼기 안 함({type(e).__name__}: {str(e)[:80]}) — 새로 받음')
            shutil.rmtree(tmp, ignore_errors=True)
        finally:
            bl.release()
    if not os.path.isdir(os.path.join(d, '.git')):
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.rmtree(d, ignore_errors=True)
        ex = ((SERVER.get('repos') or {}).get(repo) or {}).get('sparse_exclude')
        ref = ['--reference-if-able', root('backup', 'mirror', repo + '.git')]   # 처음부터 백업 거울의 객체를 빌려 써 새로 쌓지 않는다(12/24)
        if ex:  # 쓰지 않는 큰 폴더는 안 받는다(비원뿔 sparse — 나머지는 그대로)
            git(['clone', '-q', *ref, '--depth', '1', '--no-checkout', '-b', branch, repo_url(repo), d], cwd=root(), timeout=1800)
            git(['sparse-checkout', 'set', '--no-cone', '/*'] + ['!' + x for x in ex], cwd=d)
            git(['checkout', '-q', branch], cwd=d, timeout=1800)
        else:
            git(['clone', '-q', *ref, '--depth', '1', '-b', branch, repo_url(repo), d], cwd=root(), timeout=1800)
        if own:
            own_sparse(d, repo, own)
    elif fresh:
        drop_stale_locks(d)
        still = take_still(d)
        git(['rebase', '--abort'], cwd=d, check=False)
        if own:
            own_sparse(d, repo, own)
        # 깊이 없이 받으면 가진 커밋까지만 이어 받아 pull --rebase가 성립한다
        git(['fetch', '-q', 'origin', branch], cwd=d, timeout=timeout)
        if keep and ahead(d):
            git(['reset', '-q', '--hard', 'HEAD'], cwd=d)   # 커밋 안 된 찌꺼기만 버림
            git(['clean', '-qfd'], cwd=d)
            if not keep_rebase(d, repo):
                raise RuntimeError(f'{repo}: 못 올린 기록이 원격과 부딪힘 — 사본을 그대로 둠(버리지 않음)')
            say(f'{repo}: 못 올린 커밋 {ahead(d)}개를 원격 위에 다시 얹음')
            return d
        if still and at_fetched(d, branch, still):
            return d
        to_fetched(d, branch)
        if not still:
            git(['clean', '-qfd'], cwd=d)
    return d


STILL_MIN = 20


def mark_still(d):
    """방금 맞춘 사본에서 할 일이 없어 그냥 끝났다는 표시(작업표 skip_clean 작업만). 다음 회차가 폴더 천여 개를 다시 훑는 clean을 거른다.
    12/31: 2분마다 도는 살펴보기가 회차마다 사본 둘을 통째로 다시 읽어(허브 약 2,800번, 장부 4,200번) 디스크를 가장 많이 붙잡았다."""
    try:
        head = git(['rev-parse', 'HEAD'], cwd=d, check=False).stdout.strip()
        if head:
            with open(os.path.join(d, '.git', 'seoks-still'), 'w', encoding='utf-8') as f:
                f.write(head)
    except OSError:
        pass


def take_still(d):
    """표시를 읽고 바로 지운다(이번 작업이 사본을 어지럽힐 수 있으니). 20분 넘은 것은 안 믿는다(쉬는 사본은 disk.py가 비운다)."""
    p = os.path.join(d, '.git', 'seoks-still')
    try:
        with open(p, encoding='utf-8') as f:
            head = f.read().strip()
        fit = 0 <= time.time() - os.path.getmtime(p) < STILL_MIN * 60
        os.remove(p)
        return head if fit else ''
    except OSError:
        return ''


def at_fetched(d, branch, head):
    r = git(['rev-parse', 'HEAD', 'FETCH_HEAD', '--symbolic-full-name', 'HEAD'], cwd=d, check=False)
    return not r.returncode and r.stdout.split() == [head, head, f'refs/heads/{branch}']


def to_fetched(d, branch):
    """사본을 막 받은 판(FETCH_HEAD)으로. reset --hard와 결과는 같은데, reset은 파일 목록을 통째로 다시 읽어(허브 한 번에 64MB) 디스크를 막는다.
    checkout은 바뀐 폴더만 읽는다(27MB, 12/31에 잼). 안 되면 예전대로 reset."""
    if git(['checkout', '-q', '-f', '--no-track', '-B', branch, 'FETCH_HEAD'], cwd=d, check=False, timeout=1800).returncode:
        git(['reset', '-q', '--hard', 'FETCH_HEAD'], cwd=d)


def keep_rebase(d, repo):
    """못 올린 내 커밋을 원격 위에 다시 얹는다. 부딪히면 버리지 않고 풀어 본다(12/26 08:0x wealth-acct가 새벽 내내 부딪혀 멈춤):
    먼저 내 커밋을 패치로 상태 폴더에 남기고(rescue/), .jsonl(한 번 적으면 고치지 않는 기록)은 원격 줄 + 내 새 줄로 합치고,
    그 밖의 파일은 원격 판을 둔다 — 다음 회차가 합친 기록에서 다시 계산한다. 그래도 안 되면 False(사본 그대로)."""
    stamp = time.strftime('%Y%m%d-%H%M%S')
    try:
        bk = root('state', 'rescue', f'{repo}-{stamp}')
        os.makedirs(bk, exist_ok=True)
        git(['format-patch', '-q', '-o', bk, 'FETCH_HEAD..HEAD'], cwd=d, check=False)
    except OSError:
        pass
    env_editor = dict(os.environ, GIT_EDITOR='true', GIT_TERMINAL_PROMPT='0')
    r = git(['rebase', '-q', 'FETCH_HEAD'], cwd=d, check=False)
    for _ in range(50):
        if not r.returncode:
            return True
        bad = [x for x in (git(['diff', '--name-only', '--diff-filter=U'], cwd=d, check=False).stdout or '').split('\n') if x]
        if not bad:
            break
        for f in bad:
            ours = git(['show', f':2:{f}'], cwd=d, check=False)    # 원격(얹을 바탕)
            theirs = git(['show', f':3:{f}'], cwd=d, check=False)  # 내 커밋
            if f.endswith('.jsonl') and not ours.returncode and not theirs.returncode:
                have = ours.stdout.splitlines()
                seen = set(have)
                body = have + [ln for ln in theirs.stdout.splitlines() if ln not in seen]
                with open(os.path.join(d, f), 'w', encoding='utf-8') as fh:
                    fh.write('\n'.join(body) + '\n')
                git(['add', '--', f], cwd=d, check=False)
            elif not ours.returncode:
                git(['checkout', '--ours', '--', f], cwd=d, check=False)
                git(['add', '--', f], cwd=d, check=False)
            else:
                git(['rm', '-q', '--', f], cwd=d, check=False)
        say(f'{repo}: 부딪힌 파일 {len(bad)}개 풀어 얹음(.jsonl 합침, 나머지 원격 판) — 내 커밋 사본 state/rescue/{repo}-{stamp}')
        p = subprocess.run(['git', '-c', 'core.editor=true', 'rebase', '--continue'], cwd=d, capture_output=True, text=True, env=env_editor, timeout=600)
        if p.returncode and 'nothing to commit' in (p.stdout + p.stderr):
            p = subprocess.run(['git', 'rebase', '--skip'], cwd=d, capture_output=True, text=True, env=env_editor, timeout=600)
        r = p
    git(['rebase', '--abort'], cwd=d, check=False)
    return False


def remote_heads(jobs):
    """감시하는 저장소들의 원격 커밋을 상태 잠금을 잡기 전에 한꺼번에(8개씩 동시에). 못 본 것은 None — 이번 차례는 건너뜀."""
    ks = {(w.get('repo', j.get('repo', HUB_REPO)), w.get('branch', 'main')) for j in jobs for w in j.get('watch', [])}
    heads = {'_t': time.time()}
    ctl = None if A.no_pull else control_head()
    if ctl:    # 허브는 방금 당긴 조종 사본이 곧 최신
        heads[f'{HUB_REPO}@main'] = ctl
        ks.discard((HUB_REPO, 'main'))

    def one(k):
        try:
            return remote_head(*k)
        except Exception:
            return None
    if ks:
        ex = concurrent.futures.ThreadPoolExecutor(8)
        fs = {ex.submit(one, k): k for k in sorted(ks)}
        ok = concurrent.futures.wait(fs, timeout=60).done     # 전체 60초 — 못 본 것은 다음 차례에
        ex.shutdown(wait=False, cancel_futures=True)
        heads.update({f'{k[0]}@{k[1]}': f.result() if f in ok else None for f, k in fs.items()})
    return heads


def first_clones(jobs):
    """감시가 파일을 봐야 하는데 아직 안 받은 저장소는 상태 잠금을 잡기 전에 받아 둔다(차례 보기 한도 안에서는 못 끝남)."""
    for repo, branch in sorted({(w.get('repo', j.get('repo', HUB_REPO)), w.get('branch', 'main')) for j in jobs for w in j.get('watch', [])
                                if w.get('paths', ['**']) != ['**'] or w.get('exclude')}):
        if (repo, branch) == (HUB_REPO, 'main') or os.path.isdir(os.path.join(repo_dir('', repo, branch), '.git')):
            continue
        rl = take_locks(['repo-' + f'{repo}@{branch}'.replace('/', '_')])
        if rl is None:
            continue
        try:
            ensure_repo('', repo, branch)
        except Exception as e:
            say('처음 받기 실패', repo, mask(str(e)))
        finally:
            drop_locks(rl)


def remote_head(repo, branch='main'):
    r = git(['ls-remote', repo_url(repo), f'refs/heads/{branch}'], cwd=root(), check=False, timeout=40)
    return r.stdout.split()[0] if r.returncode == 0 and r.stdout.strip() else None


def control_head():
    """허브 조종 사본(root/hub — tick마다 최신으로 당김)의 지금 커밋. 없으면 None."""
    r = git(['rev-parse', 'HEAD'], cwd=root('hub'), check=False, timeout=30) if os.path.isdir(root('hub', '.git')) else None
    return r.stdout.strip() if r is not None and r.returncode == 0 else None


def control_has(head):
    """조종 사본에 그 커밋이 있나(다른 자리가 그사이 더 새로 당겼어도 객체는 남아 있다)."""
    return git(['cat-file', '-e', head + '^{tree}'], cwd=root('hub'), check=False, timeout=30).returncode == 0


def tree_list(d, rev='HEAD'):
    """작업 폴더의 rev(기본 HEAD)에 있는 파일 [(경로, blob 해시)], 경로 차례.
    1/1: 커밋이 하나 들어올 때마다 폴더 수천 개를 다시 읽어 차례 보기 하나에 몇 분이 걸렸다(디스크 기다림 86%) —
    지난번 목록을 state/trees에 두고 그 뒤 바뀐 폴더만 git diff-tree로 읽는다. 무엇이든 어긋나면 예전처럼 통째로."""
    c = ''
    try:
        c = git(['rev-parse', '--verify', '-q', rev + '^{commit}'], cwd=d, timeout=60).stdout.strip()
        f = root('state', 'trees', re.sub(r'[^\w.@+-]', '_', os.path.basename(os.path.normpath(d))) + '.txt')
        got = tree_grow(d, f, c)
    except Exception:
        f, got = None, None
    if got is None:
        # -z: 한글 등 ASCII 밖 파일 이름이 따옴표·8진수로 바뀌지 않게(그러면 글롭에 안 맞아 감시가 못 봄 — O-hq-16에서 찾음)
        r = git(['ls-tree', '-r', '-z', c or rev], cwd=d, timeout=120)
        got = []
        for line in r.stdout.split('\0'):
            if '\t' in line:
                meta, path = line.split('\t', 1)
                got.append((path, meta.split()[2]))
    if f and c:
        try:
            os.makedirs(os.path.dirname(f), exist_ok=True)
            tmp = f'{f}.{os.getpid()}'
            with open(tmp, 'w', encoding='utf-8', errors='surrogateescape', newline='') as h:
                body = '\0'.join(b + ' ' + p for p, b in got)
                h.write('\0'.join([c, tree_sum(body), body]))
            os.replace(tmp, f)
        except (OSError, ValueError):
            pass
    return got


def tree_sum(body):
    return hashlib.sha1(body.encode('utf-8', 'surrogateescape')).hexdigest()


def tree_grow(d, f, c):
    """지난 목록(f)에 그 뒤 바뀐 것만 더한 목록. 지난 목록이 없거나 깨졌거나 그 커밋이 사본에 없으면 None(통째로 읽게)."""
    try:
        with open(f, encoding='utf-8', errors='surrogateescape', newline='') as h:
            was, n, body = h.read().split('\0', 2)
    except (OSError, ValueError):
        return None
    if n != tree_sum(body):
        return None
    rows = body.split('\0') if body else []
    if was == c:
        return [(x[41:], x[:40]) for x in rows]
    r = git(['diff-tree', '-r', '-z', '--raw', '--no-abbrev', '--no-renames', was, c], cwd=d, check=False, timeout=120)
    if r.returncode:
        return None
    have = {x[41:]: x[:40] for x in rows}
    it = r.stdout.split('\0')
    for meta, path in zip(it[::2], it[1::2]):
        m = meta.split()
        if len(m) != 5 or not m[0].startswith(':'):
            return None
        if m[4] == 'D':
            have.pop(path, None)
        else:
            have[path] = m[3]
    return sorted(have.items())


def watch_tree(lane, repo, branch):
    """감시만 하려고 받을 때는 작업 파일을 펼치고 훑지 않는다(1/1) — 받기만 하고 받은 판의 목록을 본다."""
    d = repo_dir(lane, repo, branch)
    if not os.path.isdir(os.path.join(d, '.git')) or lost_alternate(d):
        return tree_list(ensure_repo(lane, repo, branch, timeout=40))
    drop_stale_locks(d)
    git(['fetch', '-q', 'origin', branch], cwd=d, timeout=40)
    return tree_list(d, 'FETCH_HEAD')


def tree_sig(d, paths, exclude=(), rev='HEAD', files=None):
    """rev에서 paths(글롭)에 맞는 파일들의 blob 해시를 묶은 지문. files(tree_list 결과)를 주면 git을 다시 부르지 않는다."""
    h = hashlib.sha1()
    lit, pre = set(paths), tuple(p.rstrip('/') + '/' for p in paths)
    glob_ = [re.compile(fnmatch.translate(p)).match for p in paths if any(c in p for c in '*?[')]   # 별표 없는 경로는 정규식을 안 돌림
    # 폴더 이름만 쓴 감시(예 'core/notify/out')는 그 아래 파일 전부 — 12/1 notify-relay·xcheck가 이 구멍으로 한 번도 안 돎(O-hq-12월2일준비 ⑩⑪)
    for path, blob in tree_list(d, rev) if files is None else files:
        if (path in lit or path.startswith(pre) or any(g(path) for g in glob_)) and not any(fnmatch.fnmatch(path, x) for x in exclude):
            h.update((path + blob).encode())
    return h.hexdigest()[:16]


# ───────────────────────── 차례 판단 ─────────────────────────
def watch_check(lane, job, js, heads):
    """감시하는 저장소·경로가 바뀌었으면 바뀐 경로 목록을, 처음이면 기록만."""
    # 12/21 B 실행기: 허브 커밋이 바뀔 때마다 감시 120개가 저마다 ls-tree를, 장부·news-data 감시 30여 개가 저마다 fetch·reset을 되풀이해
    # 차례 보기가 EVAL_SOFT(120초)를 넘고 시간당 처리량이 100~200건 → 30건으로 떨어졌다. 같은 커밋의 파일 목록은 heads 안에 한 번만 두고 나눠 쓴다.
    trees, bad = heads.setdefault('_trees', {}), heads.setdefault('_bad', set())
    changed = []
    sigs = js.setdefault('watch', {})
    for w in job.get('watch', []):
        repo, branch = w.get('repo', job.get('repo', HUB_REPO)), w.get('branch', 'main')
        key = f"{repo}@{branch}:{','.join(w.get('paths', ['**']))}"
        hk = f'{repo}@{branch}'
        if hk not in heads:
            heads[hk] = remote_head(repo, branch)
        head = heads[hk]
        if not head:
            continue
        old = sigs.get(key)
        if old and (old.get('head') == head or old.get('t', 0) > heads.get('_t', time.time())):
            continue   # 그대로이거나, 내가 원격을 본 뒤에 다른 자리가 더 새로 적음(옛 커밋으로 되돌리지 않게)
        paths = w.get('paths', ['**'])
        if paths == ['**'] and not w.get('exclude'):
            sig = head
        elif hk == f'{HUB_REPO}@main' and not A.no_pull and os.path.isdir(root('hub', '.git')):
            if (hk, head) not in trees and not control_has(head):
                continue   # 조종 사본이 아직 못 따라옴 — 상태 잠금 안에서는 당기지 않고 다음 차례에
            # 허브는 조종 사본으로 본다 — 작업용 사본의 잠금·fetch·reset이 필요 없어, 긴 작업이 허브를 쥐고 있어도 감시가 산다(12/19)
            if (hk, head) not in trees:
                trees[(hk, head)] = tree_list(root('hub'), head)
            sig = tree_sig(None, paths, w.get('exclude', []), files=trees[(hk, head)])
        elif (hk, head) in trees:
            sig = tree_sig(None, paths, w.get('exclude', []), files=trees[(hk, head)])
        elif (hk, head) in bad:
            continue   # 이번 차례에 이미 받기 실패·멈춤 — 감시마다 되풀이해 기다리지 않고 다음 차례에
        else:
            rl = take_locks(['repo-' + hk.replace('/', '_')])
            if rl is None:
                continue  # 다른 자리의 작업이 그 저장소 폴더를 쓰는 중 — 다음 1분에 다시
            bad.add((hk, head))   # 받기가 끝나면 지움(TickTimeout으로 끊겨도 남게 먼저 적음)
            try:
                trees[(hk, head)] = watch_tree(lane, repo, branch)
                bad.discard((hk, head))
                sig = tree_sig(None, paths, w.get('exclude', []), files=trees[(hk, head)])
            finally:
                drop_locks(rl)
        if old is None:
            sigs[key] = {'head': head, 'sig': sig, 't': time.time()}  # 처음 본 것은 기록만(설치 때 한꺼번에 돌지 않게)
            continue
        if old.get('sig') != sig:
            changed.append(key)
        sigs[key] = {'head': head, 'sig': sig, 't': time.time()}
    return changed


def fast_active(job, now):
    """정시 창 빠른 감시(주문 O-hq-액션서버, 11/29): 지금 열린 fast_watch 칸들.
    칸 = {repo, days(cron 요일, 예 "2-6"), from, to, every_s(기본 30), offset_s(기본 5)}."""
    out = []
    for w in job.get('fast_watch', []):
        if w.get('days') and ((now.weekday() + 1) % 7) not in cron_parse('0 0 * * ' + w['days'])[4]:
            continue
        if in_window(now, w['from'], w['to']):
            out.append(w)
    return out


def fast_once(job, ws, seat):
    """빠른 감시 한 번: 그 칸의 저장소만 보고(ls-remote 하나), 바뀌었거나 감시로 미뤄 둔 몫이 있으면 곧바로 돌린다."""
    repos = {w['repo'] for w in ws}
    jf = dict(job, watch=[w for w in job.get('watch', []) if w.get('repo', job.get('repo', HUB_REPO)) in repos])
    if not jf['watch']:
        return False
    lane, name, now = lane_of(job), job['name'], now_kst()
    pick, heads = None, {'_t': time.time()}
    for w in jf['watch']:      # 원격은 상태 잠금을 잡기 전에 본다
        k = (w.get('repo', job.get('repo', HUB_REPO)), w.get('branch', 'main'))
        if f'{k[0]}@{k[1]}' not in heads:
            heads[f'{k[0]}@{k[1]}'] = remote_head(*k)
    if heads.get(f'{HUB_REPO}@main') and not A.no_pull and not control_has(heads[f'{HUB_REPO}@main']):
        pull_control(force=True)
    sl = Lock('state', wait=20)
    if not sl.ok:
        sl.release()
        return False
    try:
        st = read_state(lane)
        if st is None:
            return False  # 그 줄의 첫 기록은 tick이 만든다
        js = st['jobs'].setdefault(name, {'init': now.isoformat(), 'last_slot': now.isoformat()})
        snap = copy.deepcopy(js)
        try:
            with time_limit(60, '빠른 감시'):
                ch = watch_check(lane, jf, js, heads)
        except TickTimeout:
            js.clear()
            js.update(snap)
            raise
        p = js.get('pending') or {}
        if ch or p.get('why') == 'watch':
            changed = sorted(set(ch + p.get('changed', [])))
            lk = job_locks(job)
            if lk is None:  # 같은 작업·저장소를 다른 자리가 쓰는 중 — 미뤄 두면 다음 확인이나 1분 tick이 돌림
                js['pending'] = {'why': 'watch', 'changed': changed, 'at': now.isoformat()}
            else:
                t0 = rec_start(st, job, None)
                pick = (lk, t0, changed)
        jdump(st, state_path(lane))
    finally:
        sl.release()
    if not pick:
        return False
    lk, t0, changed = pick
    say(f'시작 {name} (정시 창 빠른 감시: {", ".join(sorted(repos))}) — {seat}')
    try:
        res = run_job(lane, job, 'fast', None, changed, A.no_push)
    finally:
        drop_locks(lk)
    res['seat'] = 'fast-' + seat
    rec_finish(lane, job, 'fast', None, changed, res, t0)
    return True


def fast_loop(jobs, seat):
    """정시 창(예 화~토 06:55~07:05 news)에는 1분 tick 사이에도 every_s(30초)마다 그 저장소를 본다.
    두 자리 중 먼저 깬 쪽 하나만(잠금 fast), 한 tick 안에서 50초까지 — 다음 tick을 막지 않게."""
    def active():
        now = now_kst()
        return [(j, ws) for j in jobs.values() if runnable(j) and j.get('fast_watch') for ws in [fast_active(j, now)] if ws]
    act = active()
    if not act:
        return
    fl = Lock('fast')
    if not fl.ok:
        return
    try:
        t_stop = time.time() + 50
        every = min(int(w.get('every_s', 30)) for _, ws in act for w in ws)
        off = min(int(w.get('offset_s', 5)) for _, ws in act for w in ws)
        while True:
            if not A.now:  # 시험(--now)에서는 기다리지 않고 한 번만
                t = time.time()
                nxt = (int(t - off) // every + 1) * every + off
                if nxt > t_stop:
                    break
                time.sleep(max(0, nxt - t))
            for job, ws in act:
                try:
                    fast_once(job, ws, seat)
                except (Exception, TickTimeout) as e:
                    say('빠른 감시 실패', job['name'], mask(str(e)))
            if A.now or time.time() > t_stop:
                break
            act = active()
            if not act:
                break
    finally:
        fl.release()


def once_times(job):
    """일회성 작업의 (시작, 끝 또는 None) — 시간대가 없으면 KST."""
    def p(s):
        t = dt.datetime.fromisoformat(s)
        return t if t.tzinfo else t.replace(tzinfo=KST)
    return p(job['once']), (p(job['once_until']) if job.get('once_until') else None)


def pending_gap(job, p):
    """밀린 감시의 최소 간격(분) — 감시 칸에 gap_min이 있으면 그 칸은 그 값(12/19 배포: 자료만 바뀐 것은 30분, 화면은 5분). 여럿이면 가장 짧은 것."""
    g = [w.get('gap_min', job.get('min_gap_min')) for w in job.get('watch', [])
         if f"{w.get('repo', job.get('repo', HUB_REPO))}@{w.get('branch', 'main')}:{','.join(w.get('paths', ['**']))}" in p.get('changed', [])] if p.get('why') == 'watch' else []
    return min([x or 0 for x in g]) if g else job.get('min_gap_min')


def light_wants(job, second=False):
    """작은 자리가 이 작업(light_if)의 원격까지 봐야 하나 — 잠금 없이 어림으로(평소엔 안 봐서 git 호출을 아낌)."""
    sched = jload(root('state', 'sched.json')) or {}
    js = ((jload(state_path(lane_of(job))) or {}).get('jobs') or {}).get(job['name'], {})
    return light_pass(job, js, sched, now_kst(), second)


def slot_day_ok(job, js, now):
    """오늘 정시 칸이 있고 마지막 성공이 36시간 안이면 참 — 그날 자료는 정시 칸(skip_if가 '이미 됨'을 봄)이 맡으니 코드 푸시는 밤으로.
    12/26 토(미국 휴장 다음 날): 밀린 정시 칸이 '오늘 성공'을 못 남긴 채 10:13 코드 푸시가 와서 chart-daily가 새 종가 없이 22분을 다시 돎."""
    m = minutes_since(js.get('last_ok'), now)
    if m is None or m > 36 * 60:
        return False
    d0 = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return last_slot(job, d0, d0 + dt.timedelta(hours=23, minutes=59)) is not None


def watch_night(job, js, now):
    """watch_after_ok("21:00")가 있는 작업이 오늘 이미 성공했으면, 코드 푸시 감시는 그 시각까지 미룬다(그 시각을 넘겼으면 None = 바로).
    12/22 chart-daily가 10:16~10:57 코드 푸시로 다시 돌아 큰 자리를 쥐고 다른 작업이 50분 밀림."""
    hm = job.get('watch_after_ok')
    if not hm or not (js.get('last_ok_date') == now.date().isoformat() or slot_day_ok(job, js, now)):
        return None
    h, m = map(int, hm.split(':'))
    t = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return t if t > now else None


def cron_due(job, js, now, since=None):
    """정시 칸 차례면 ('cron', 칸 시각, []), 아니면 None."""
    if job.get('cron'):
        if job.get('daily'):
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            if 'late_ok_min' in job:  # 12/19 O-hq-편지묶음-1219 7: 밤 늦은 시각(23:40 fusion-score)이 자정을 넘겨 밀리면 줍지 못하던 구멍 — 적어 둔 한도만큼은 어제 시각도 줍는다
                start = min(start, now - dt.timedelta(minutes=job['late_ok_min']))
        else:
            start = now - dt.timedelta(minutes=job.get('late_ok_min', 90))
            if since:  # 다른 작업이 서버를 쓰는 동안 지나간 시각도 한 번 줍는다(최대 12시간)
                start = max(min(start, since), now - dt.timedelta(hours=12))
        if starved(job, js, now):  # 12/23 O-hq-실행기밀림-1223 2: 줍는 창(late_ok_min)이 지나 칸이 사라지면 굶은 작업(starve_min)이 후보조차 되지 않던 빈틈 — 마지막으로 돈 뒤의 칸을 이틀까지 되짚어 한 번 줍는다
            try:
                start = min(start, max(dt.datetime.fromisoformat(js.get('last_end') or js.get('init')), now - dt.timedelta(hours=48)))
            except (TypeError, ValueError):
                pass
        s = last_slot(job, start, now)
        if s and s.isoformat() > js.get('last_slot', js.get('init', '')):
            if job.get('daily') and js.get('last_ok_date') == now.date().isoformat() and not job.get('daily_recheck'):
                js['last_slot'] = s.isoformat()  # 오늘 이미 성공 — 예비 시각은 건너뜀
                return None
            # daily_recheck(12/1 O-hq-재발방지): 오늘 이미 성공했어도 정시 시각에는 돌려 skip_if가 '정말 됐나'를 다시 본다
            # (12/1 chart-daily: 05:01 코드 푸시로 돈 장중 판이 '오늘 성공'으로 잡혀 06:35·07:45 종가 판이 모두 건너뛰어짐)
            return ('cron', s, [])
    return None


def pinned_days(job):
    """정시 칸이 모두 날짜(일·월)를 박은 작업이면 그 날짜 모음 {(월, 일)}, 아니면 None.
    12/25 stance-recheck-1227(정시 '40 8 27 12 *')이 after prices-daily 때문에 25일에 먼저 돈 일 — 날짜가 박힌 작업은 그날만 after로 돈다."""
    days = set()
    for c in job.get('cron') or []:
        f = c.split()
        if len(f) != 5 or not re.fullmatch(r'[\d,]+', f[2]) or not re.fullmatch(r'[\d,]+', f[3]):
            return None
        days |= {(int(m), int(d)) for m in f[3].split(',') for d in f[2].split(',')}
    return days or None


def pinned_ok(job, now):
    d = pinned_days(job)
    return d is None or (now.month, now.day) in d


def keep_since(new, old):
    """기다리는 동안 새 변화가 와서 pending을 새로 쓸 때 처음 기다리기 시작한 때를 물려받는다(12/26: at이 매번 지금으로 바뀌어 자주 바뀌는 작업이 밀린 줄도 모름).
    밤으로 미뤄 둔 것(night)은 기다린 것이 아니라 물려받지 않는다."""
    old = old or {}
    if old.get('night'):
        return
    now = now_kst()
    ts = [x for x in (old.get('since') or old.get('at'), old.get('not_before')) if minutes_since(x, now) is not None]
    if ts:   # 일부러 미뤄 둔 시간(메모리 재시도·막는 시간)은 기다린 것이 아니므로 둘 가운데 늦은 때
        new['since'] = min(ts, key=lambda x: minutes_since(x, now))


def due(lane, job, js, heads, now, since=None):
    """(이유, 시각표 시각, 바뀐 감시 목록) 또는 None. since = 실행기가 마지막으로 차례를 본 시각(그 뒤 놓친 시각도 줍는다)."""
    name = job['name']
    if os.path.exists(root('state', 'queue', name)):
        return ('queue', None, [])
    if job.get('wake_dir'):  # 깨우기 표시 폴더(O-picker-받는곳 11/29): 다른 서비스(picker 받는 곳)가 파일을 두면 줄 세움 — 작업이 집으면서 지움
        try:  # 마지막 시작보다 새 표시만(작업이 깨져 표시가 남아도 1분마다 되풀이하지 않게 — 남은 것은 그 작업의 cron 예비가 줍는다)
            wd = root(job['wake_dir'])
            ls = js.get('last_start', '')
            for f in os.listdir(wd):
                if not f.startswith('.'):
                    mt = dt.datetime.fromtimestamp(os.path.getmtime(os.path.join(wd, f)), KST).isoformat()
                    if not ls or mt > ls:
                        return ('queue', None, [])
        except OSError:
            pass
    ch =watch_check(lane, job, js, heads) if job.get('watch') else []
    if ch:
        old = js.get('pending') or {}
        keep = old.get('changed', []) if old.get('why') == 'watch' else []  # 한도로 밀린 몫과 합침(급한 감시 표시를 잃지 않게)
        js['pending'] = {'why': 'watch', 'changed': sorted(set(keep + ch)), 'at': now.isoformat()}
        if old.get('home_tried'):  # 12/25 신선도 B: 집 PC에서 넘겨받은 작업은 새 변화가 와도 다시 집에 넘기지 않음(finance-map 넘겨받자마자 다시 넘김 되풀이)
            js['pending'].update({k: old[k] for k in ('home_tried', 'took_back', 'back_why') if k in old})
        keep_since(js['pending'], old)
        night = watch_night(job, js, now)
        left = minutes_since(old.get('not_before'), now) if old.get('night') else None
        if not night and left is not None and left < 0:   # 이미 밤으로 미뤄 둔 감시는 새 푸시가 와도 그 시각까지 기다린다
            night = dt.datetime.fromisoformat(old['not_before'])
        if night:
            js['pending'].update(not_before=night.isoformat(), night=True)
            if old and not old.get('night') and old.get('why') != 'watch':   # 기다리던 정시·뒤잇기 몫을 밤으로 끌고 가지 않는다(그 회차가 새 코드로 돌면 밤 몫은 rec_finish가 버리고, '이미 됨'이면 되살림)
                js['night_watch'], js['pending'] = js['pending'], old
    for a in job.get('after', []):
        need_change = a.endswith(':changed')
        an = a.split(':')[0]
        s = all_job_state(an, JOBS)
        ok_at = s.get('last_pushed' if need_change else 'last_ok')
        if ok_at and ok_at > js.get('after_seen', {}).get(an, js.get('init', '')):
            skip_why = s.get('last_ok_why') in job.get('after_skip_why', [])  # 앞 작업이 이 이유로 돌았으면 따라 돌지 않음(11/29 Picker 편지 — 코드 푸시(watch)로 돈 chart-daily 뒤 Claude API 판정 막기)
            if dt.datetime.fromisoformat(ok_at) > now - dt.timedelta(hours=6) and not skip_why and pinned_ok(job, now):
                op = js.get('pending') or {}
                js['pending'] = {'why': 'after', 'changed': [an], 'at': now.isoformat()}
                if op.get('home_tried'):  # 위와 같은 까닭 — 넘겨받은 표시를 잃지 않게
                    js['pending'].update({k: op[k] for k in ('home_tried', 'took_back', 'back_why') if k in op})
                keep_since(js['pending'], op)
            js.setdefault('after_seen', {})[an] = ok_at
    if js.get('pending'):
        nb = js['pending'].get('not_before')
        if nb and dt.datetime.fromisoformat(nb) > now:
            # 게임 시간·메모리 넘침으로 미뤄 둔 것은 기다림. 밤으로 미룬 코드 감시(night)는 정시 칸을 막지 않는다
            return cron_due(job, js, now, since) if js['pending'].get('night') else None
        fast = bool(fast_active(job, now))  # 정시 창(fast_watch)에는 간격·하루 횟수 한도를 보지 않음
        # bypass_cap 감시(12/1 O-hq-12월1일판단): 수정판·발행 푸시(news·허브 desk)가 바꾼 것이면 창 밖이어도 간격·하루 한도를 보지 않고 바로
        urgent = {f"{w.get('repo', job.get('repo', HUB_REPO))}@{w.get('branch', 'main')}:{','.join(w.get('paths', ['**']))}"
                  for w in job.get('watch', []) if w.get('bypass_cap')}
        if urgent and js['pending'].get('why') == 'watch' and urgent & set(js['pending'].get('changed', [])):
            fast = True
        gap = pending_gap(job, js['pending'])
        if gap and not fast and js.get('last_start') and dt.datetime.fromisoformat(js['last_start']) > now - dt.timedelta(minutes=gap):
            return None
        cap = job.get('max_per_day')
        if cap and not fast and js.get('runs_day', {}).get('d') == now.date().isoformat() and js['runs_day'].get('n', 0) >= cap:
            return None
        p = js['pending']
        return (p['why'], dt.datetime.fromisoformat(p['slot']) if p.get('slot') else None, p.get('changed', []))
    if job.get('once'):  # 일회성(O-hq-13 시험 작업): 그 시각 뒤 한 번, once_until 지나면 안 돎
        t1, tu = once_times(job)
        if now >= t1 and js.get('once_done') != job['once'] and (tu is None or now <= tu):
            return ('once', t1, [])
    return cron_due(job, js, now, since)


# ───────────────────────── 실행 ─────────────────────────
def fill(t, ctx):
    def rep(m):
        k = m.group(1)
        if k.startswith('out:'):
            name, _, dflt = k[4:].partition('|')
            return ctx['out'].get(name) or dflt
        return str(ctx.get(k, m.group(0)))
    return re.sub(r'\{([a-z_]+(?::[A-Za-z0-9_]+(?:\|[^}]*)?)?)\}', rep, t)


def read_outputs(p):
    out = {}
    try:
        for line in open(p, encoding='utf-8'):
            if '=' in line:
                k, v = line.rstrip('\n').split('=', 1)
                out[k] = v
    except OSError:
        pass
    return out


def cg_dir():
    """이 실행기가 든 메모리 묶음(cgroup v2면 이 서비스 묶음, v1이면 memory 묶음) 폴더 — 없으면 None."""
    try:
        for line in open('/proc/self/cgroup'):
            hid, ctl, path = line.rstrip('\n').split(':', 2)
            if hid == '0' and os.path.exists('/sys/fs/cgroup/cgroup.controllers'):
                # 2GB 모드: 자리가 둘이라 slice 전체가 아니라 이 실행기 서비스 묶음(seoks-runner@all/light.service)만 잰다
                return os.path.join('/sys/fs/cgroup', *path.strip('/').split('/'))
            if 'memory' in ctl.split(','):
                return os.path.join('/sys/fs/cgroup/memory', path.strip('/'))
    except OSError:
        pass
    return None


def cg_read(name):
    d = cg_dir()
    if not d:
        return None
    for n in ([name] if name != 'current' else ['memory.current', 'memory.usage_in_bytes']):
        p = os.path.join(d, n)
        if os.path.exists(p):
            try:
                return open(p).read()
            except OSError:
                return None
    return None


def oom_kills():
    t = cg_read('memory.events') or ''
    m = re.search(r'^oom_kill (\d+)', t, re.M)
    if m:
        return int(m.group(1))
    t = cg_read('memory.oom_control') or ''
    m = re.search(r'^oom_kill (\d+)', t, re.M)
    return int(m.group(1)) if m else None


def _nicer(want):
    """작업 nice를 want까지 올리는 preexec 함수(내릴 수는 없음) — 없으면 None."""
    if want is None:
        return None
    def f():
        try:
            cur = os.nice(0)
            if int(want) > cur:
                os.nice(min(19, int(want)) - cur)
        except (OSError, ValueError):
            pass
    return f


def _cpu_sample(pgid, seen):
    """프로세스 묶음 pgid에 든 프로세스마다 utime+stime(틱)의 가장 큰 값을 seen에 둔다 — /proc만, 실패해도 조용히."""
    try:
        for d in os.listdir('/proc'):
            if not d.isdigit():
                continue
            try:
                with open(f'/proc/{d}/stat') as f:
                    rest = f.read().rsplit(')', 1)[1].split()
            except (OSError, IndexError):
                continue
            if len(rest) > 12 and rest[2] == str(pgid):
                t = int(rest[11]) + int(rest[12])
                if t > seen.get(d, 0):
                    seen[d] = t
    except Exception:  # noqa: BLE001 — 재기가 작업을 막지 않게
        pass


def run_script(lines, cwd, env, timeout_min, logf, mem=None, nice=None, guard=None, cap_mb=None):
    """(끝 상태, 마지막 줄들). mem(dict)이 있으면 rss_mb(가장 큰 프로세스)·cg_mb(묶음 전체 최고치)를 채운다."""
    script = 'set -eo pipefail\n' + '\n'.join(lines) + '\n'
    p = subprocess.Popen(['bash', '-c', script], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         start_new_session=True, text=True, errors='replace', preexec_fn=_nicer(nice))
    PROCS.add(p.pid)
    tail = []
    peak = [0]
    stop = threading.Event()

    watch = pressure.Watch(guard, p.pid, cg_dir(), cap_mb) if guard else None
    over = []

    cpu_seen = {}   # pid → 본 가장 큰 utime+stime(틱) — 같은 프로세스 묶음(pgid = 작업 bash)만

    def sample():  # 묶음 전체 메모리(작업 + 실행기) 최고치 — 2초마다
        while not stop.is_set():
            v = cg_read('current')
            if v and v.strip().isdigit():
                peak[0] = max(peak[0], int(v))
            _cpu_sample(p.pid, cpu_seen)
            if watch and not over:
                try:
                    if watch.step() == 'cap':
                        over.append(watch.peak)
                except Exception as e:  # noqa: BLE001 — 지키기가 작업을 망치지 않게
                    say('작업 지키기 건너뜀', str(e)[:120])
            stop.wait(2)
        if watch:
            watch.resume()
    sm = threading.Thread(target=sample, daemon=True)
    sm.start()

    def pump():
        for line in p.stdout:
            line = mask(line)
            logf.write(line)
            logf.flush()
            if line.strip():
                tail.append(line.strip())
                del tail[:-5]
    th = threading.Thread(target=pump, daemon=True)
    th.start()
    end, rc, ru = time.time() + timeout_min * 60, None, None
    try:
        while rc is None:  # wait4: 끝난 작업과 그 아래 프로세스 중 가장 큰 RSS까지 받는다
            pid, status, ru = os.wait4(p.pid, os.WNOHANG)
            if pid:
                rc = p.returncode = os.waitstatus_to_exitcode(status)
                break
            if over or time.time() > end + (watch.paused if watch else 0):
                if watch:
                    watch.resume()
                os.killpg(p.pid, signal.SIGTERM)
                time.sleep(10)
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                pid, status, ru = os.wait4(p.pid, 0)
                p.returncode = os.waitstatus_to_exitcode(status)
                rc = 124
                tail.append(f'메모리 {over[0]}MB로 한도 {cap_mb}MB를 넘어 끊음' if over else f'시간 초과({timeout_min}분)')
                if over and mem is not None:
                    mem['over_cap'] = True
                break
            time.sleep(0.5)
    except BaseException:   # TickHard 등 — 작업이 뒤에 남아 다음 차례와 겹치지 않게 묶음째 끝냄
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        stop.set()
        raise
    finally:
        PROCS.discard(p.pid)
    th.join(timeout=5)
    stop.set()
    sm.join(timeout=3)
    if watch and watch.times:
        logf.write(f'로그인이 느려져 {watch.times}번, 모두 {int(watch.paused)}초 세웠다가 이어 돌림\n')
    if mem is not None:
        if watch:
            mem.update({k: v for k, v in (('used_mb', watch.peak), ('paused_s', int(watch.paused))) if v})
        if ru is not None:
            mem['rss_mb'] = max(mem.get('rss_mb', 0), int(ru.ru_maxrss / 1024))
            got = ru.ru_utime + ru.ru_stime
            # 12/22 A 신선도: 시간 초과로 끊으면 bash 아래 프로세스(python 등)는 우리가 거두지 않아 ru에 안 잡혀 0으로 적혔다
            # (pb-board·chart-daily·etf-us-changes '계산 없이 기다림' 오판) — 2초마다 본 묶음 CPU 합이 더 크면 그 값
            smp = sum(cpu_seen.values()) / (os.sysconf('SC_CLK_TCK') or 100)
            if smp > got:
                got = smp
                mem['cpu_from'] = 'sampled'
            mem['cpu_s'] = round(mem.get('cpu_s', 0) + got, 1)   # 서버 CPU 크레딧을 무엇이 쓰나(12/19)
        if peak[0]:
            mem['cg_mb'] = max(mem.get('cg_mb', 0), int(peak[0] / 1048576))
    return rc, tail


def commit_one(d, spec, ctx, author):
    """spec.paths에서 바뀐 것만 커밋(올리지는 않음). 커밋했으면 True."""
    for p in spec.get('paths', ['.']):
        git(['add', '-A', '--', p], cwd=d, check=False)
    # API 비용 장부(claude_api가 호출마다 한 줄)는 작업표에 안 적어도 늘 같이 싣는다 — 빠지면 pull --rebase가 막힘(12/12 radar-weekly)
    if spec.get('paths') and os.path.isdir(os.path.join(d, 'core', 'ops', 'ask', 'ledger')):
        git(['add', '-A', '--', 'core/ops/ask/ledger'], cwd=d, check=False)
    if git(['diff', '--cached', '--quiet'], cwd=d, check=False).returncode == 0:
        return False
    msg = fill(spec.get('message', '서버 작업 {name} {kst_date} {kst_hm}'), ctx)
    if spec.get('message_cmd'):
        r = subprocess.run(['bash', '-c', spec['message_cmd']], cwd=d, capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            msg = r.stdout.strip().splitlines()[0]
    env = dict(os.environ, GIT_AUTHOR_NAME=author[0], GIT_AUTHOR_EMAIL=author[1],
               GIT_COMMITTER_NAME=author[0], GIT_COMMITTER_EMAIL=author[1])
    subprocess.run(['git', 'commit', '-q', '-m', msg + '\n\n(서버 실행기 core/runner)'], cwd=d, env=env, check=True)
    return True


def commit_push(d, specs, ctx, author, push_branch, no_push, logf):
    """바뀐 것만 커밋하고 pull --rebase 뒤 올린다. (올렸나, 메모)
    specs: 커밋 칸 하나 또는 같은 저장소·같은 갈래·같은 theirs인 칸 여럿 — 먼저 모두 커밋한 뒤 한 번에 올린다.
    (12/24 브리프: 첫 칸만 커밋하고 당기면 둘째 칸 파일이 --autostash에 들어가 원격과 부딪히고, -X theirs가 안 먹어 5번 다 실패 → 공개 판이 버려짐)"""
    specs = [specs] if isinstance(specs, dict) else specs
    first = specs[0]
    specs = [x for x in specs if commit_one(d, x, ctx, author)]
    if not specs:
        if not (first.get('keep_local') and ahead(d)):
            return False, '바뀐 것 없음'
        specs = [first]   # 새로 바뀐 것은 없어도 지난번에 못 올린 커밋이 남음 — 올린다
    spec = specs[0]
    env = dict(os.environ, GIT_AUTHOR_NAME=author[0], GIT_AUTHOR_EMAIL=author[1],
               GIT_COMMITTER_NAME=author[0], GIT_COMMITTER_EMAIL=author[1])
    branch = spec.get('branch') or ctx['branch']
    if no_push:
        logf.write(git(['log', '--stat', '--format=%s', f'-{len(specs)}'], cwd=d).stdout[:3000])
        return False, '커밋만(--no-push)'
    if push_branch:  # 시험용: 다른 갈래로만
        git(['push', '-q', '--no-thin', '-f', 'origin', f'HEAD:refs/heads/{push_branch}'], cwd=d)
        return True, f'{push_branch} 갈래로 올림'
    for i in range(5):
        pull = ['pull', '-q', '--rebase', '--autostash'] + (['-X', 'theirs'] if spec.get('theirs') else []) + ['origin', branch]
        r1 = git(pull, cwd=d, check=False)
        # --no-thin(12/31): 얕은 사본은 올릴 때 원격의 갈래와 PR 천여 개의 파일 목록을 거울에서 다 읽었다(한 번 316MB, 53초 → 24MB)
        r2 = git(['push', '-q', '--no-thin', 'origin', f'HEAD:{branch}'], cwd=d, check=False) if r1.returncode == 0 else None
        if r2 is not None and r2.returncode == 0:
            for c in [c for x in specs for c in x.get('post', [])]:
                subprocess.run(['bash', '-c', fill(c, ctx)], cwd=d, env=env, stdout=logf, stderr=subprocess.STDOUT)
            return True, '올림'
        bad = r1 if r1.returncode else r2
        logf.write(f'올리기 {i + 1}번째 실패: ' + mask(((bad.stderr or '') + (bad.stdout or '')).strip()[-400:]) + '\n')
        logf.write(git(['status', '--short'], cwd=d, check=False).stdout[:800])
        git(['rebase', '--abort'], cwd=d, check=False)
        time.sleep(10 * (i + 1))
    raise RuntimeError('올리기 5번 실패(부딪힘 — 까닭은 작업 로그)')


def run_job(lane, job, why, slot, changed, no_push=False, push_branch=None):
    name = job['name']
    t0 = now_kst()
    ctx = {'name': name, 'kst_date': t0.strftime('%Y-%m-%d'), 'kst_hm': t0.strftime('%H:%M'),
           'utc': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
           'utc_date': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d'),
           'slot': slot.strftime('%H:%M') if slot else '', 'slot_date': slot.astimezone(KST).strftime('%Y-%m-%d') if slot else '', 'branch': job.get('branch', 'main'), 'out': {}}
    sec = secrets()
    env_names = list(job.get('env', [])) + list(job.get('env_opt', []))
    missing = [n for n in job.get('env', []) if not has_secret(n, sec) and not (n in job.get('env_map', {}) and job['env_map'][n] in sec)]
    os.makedirs(root('logs'), exist_ok=True)
    logp = root('logs', f'{name}.log')
    with open(logp, 'a', encoding='utf-8') as logf:
        logf.write(f'\n===== {t0:%Y-%m-%d %H:%M:%S} KST {name} ({why}{" " + ctx["slot"] if slot else ""}) =====\n')
        if missing:
            logf.write(f'비밀값 없음: {", ".join(missing)} — 건너뜀\n')
            return {'ok': None, 'status': 'skip-secret', 'note': '비밀값 없음: ' + ','.join(missing), 'pushed': False}
        # skip_if_pre(12/18 수신기 판정 0943-0950 ②): 매분 잡이 저장소(ensure_repo — git fetch·reset)를 맞추기 전에 skip_if부터 본다.
        # 검사가 $RUNNER_HUB·$RUNNER_ROOT만 쓰는 잡용 — cwd는 허브, 비밀값은 넣지 않는다. 0이면 저장소를 건드리지 않고 건너뜀.
        if job.get('skip_if_pre') and job.get('skip_if') and why in job.get('skip_on', SKIP_ON_DEFAULT):
            env0 = {'PATH': ':'.join([root('venv', 'bin'), root('node', 'bin'), '/usr/local/bin', '/usr/bin', '/bin']),
                    'HOME': root('home'), 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'TZ': 'UTC', 'PYTHONUNBUFFERED': '1',
                    'RUNNER_HUB': root('hub'), 'RUNNER_ROOT': root(), 'RUNNER_WHY': why, 'RUNNER_SLOT': ctx['slot'], 'RUNNER_SLOT_DATE': ctx.get('slot_date', ''),
                    'RUNNER_LANE': lane, 'RUNNER_JOB': name, 'GIT_TERMINAL_PROMPT': '0'}
            env0.update({k: str(v) for k, v in job.get('vars', {}).items()})
            rc_p = skip_check(job, root('hub') if os.path.isdir(root('hub')) else root(), env0, logf)
            if rc_p == 0:
                logf.write('건너뜀(skip_if_pre — 저장소 맞추기 전)\n')
                return {'ok': True, 'status': 'skip', 'note': '이미 됨', 'pushed': False}
            if rc_p is None:
                logf.write('skip_if_pre 검사 오류·시간 초과 — 엄격 잡이라 실패로 남김\n')
                return {'ok': False, 'status': 'fail', 'note': 'skip_if 검사 오류', 'pushed': False}
            job = dict(job, skip_if=None)   # 아래에서 같은 검사를 두 번 돌리지 않게
        tmp = root('tmp', f'{name}-{t0:%H%M%S}')
        os.makedirs(tmp, exist_ok=True)
        try:
            repo = job.get('repo', HUB_REPO)
            d = ensure_repo(lane, repo, job.get('branch', 'main'), own=job.get('own_clone'), keep=bool(job.get('keep_local')))
            links = {}
            for c in job.get('checkouts', []):
                cd = ensure_repo(lane, c['repo'], c.get('branch', 'main'), own=c.get('own'), keep=bool(c.get('keep_local')))
                link = fill(c['link'], {'tmp': tmp})
                link = link if os.path.isabs(link) else os.path.join(d, link)
                os.makedirs(os.path.dirname(link), exist_ok=True)
                if os.path.lexists(link):
                    os.remove(link)
                os.symlink(cd, link)
                links[c['link']] = (cd, c)
            out_file = os.path.join(tmp, 'github_output')
            open(out_file, 'w').close()
            env = {
                'PATH': ':'.join([root('venv', 'bin'), root('node', 'bin'), '/usr/local/bin', '/usr/bin', '/bin']),
                'HOME': root('home'), 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'TZ': 'UTC', 'CI': 'true',
                'PYTHONUNBUFFERED': '1', 'PIP_DISABLE_PIP_VERSION_CHECK': '1',
                'GITHUB_WORKSPACE': d, 'GITHUB_OUTPUT': out_file, 'GITHUB_ENV': os.path.join(tmp, 'github_env'),
                'GITHUB_REPOSITORY': f'{OWNER}/{repo}',
                'GITHUB_EVENT_NAME': {'cron': 'schedule', 'watch': 'push'}.get(why, 'workflow_dispatch'),
                'RUNNER_HUB': root('hub'), 'RUNNER_ROOT': root(), 'RUNNER_TMP': tmp, 'RUNNER_CACHE': root('cache'),
                'TMPDIR': tmp,  # O-hq-서버공간(12/3): 작업의 tempfile도 작업 임시 폴더에 — 끝나면 아래 finally가 지움(/tmp 38GB 재발 막기)
                'RUNNER_WHY': why, 'RUNNER_SLOT': ctx['slot'], 'RUNNER_SLOT_DATE': ctx.get('slot_date', ''), 'RUNNER_DOW': str(t0.isoweekday()),
                'RUNNER_CHANGED': ' '.join(changed), 'RUNNER_LANE': lane, 'RUNNER_JOB': name,
                'GIT_TERMINAL_PROMPT': '0',
            }
            au = tuple(job['author']) if job.get('author') else AUTHORS.get(repo, DEFAULT_AUTHOR)
            env.update(GIT_AUTHOR_NAME=au[0], GIT_AUTHOR_EMAIL=au[1], GIT_COMMITTER_NAME=au[0], GIT_COMMITTER_EMAIL=au[1])
            env.update({k: str(v) for k, v in job.get('vars', {}).items()})
            subst = []
            for n in env_names:
                v, src = resolve_secret(n, sec)
                if v is not None:
                    env[n] = v
                    if src:
                        subst.append(f'{n}←{src}')
            if subst:
                logf.write('대체 이름으로 넣음(값은 안 씀): ' + ', '.join(subst) + '\n')
            for dst, src in job.get('env_map', {}).items():
                if src in sec:
                    env[dst] = sec[src]
            cwd = os.path.join(d, job.get('cwd', ''))
            if job.get('skip_if') and why in job.get('skip_on', SKIP_ON_DEFAULT):
                rc_s = skip_check(job, cwd, env, logf)
                if rc_s == 0:
                    logf.write('건너뜀(skip_if — 이미 됨)\n')
                    if job.get('skip_clean') and all(os.path.isabs(fill(k, {'tmp': tmp})) for k in links):   # 사본 안에 이음줄을 만든 작업은 빼고
                        for x in [d] + [v[0] for v in links.values()]:
                            mark_still(x)
                    return {'ok': True, 'status': 'skip', 'note': '이미 됨', 'pushed': False}
                if rc_s is None:   # 엄격 잡(skip_if_strict): 검사 오류·시간 초과는 본 작업으로 읽지 않고 실패(Astra 검토 ⑤)
                    logf.write('skip_if 검사 오류·시간 초과 — 엄격 잡이라 본 작업을 돌리지 않고 실패로 남김\n')
                    return {'ok': False, 'status': 'fail', 'note': 'skip_if 검사 오류', 'pushed': False}
            mem, ok0 = {}, oom_kills()
            cut, gd = heavy_cut(job, t0), guard_cfg(t0)
            cut = cut if cut and cut[0] < job.get('timeout_min', 30) else None
            rc, tail = run_script(job['cmd'], cwd, env, cut[0] if cut else job.get('timeout_min', 30), logf, mem, job.get('nice'), gd, job.get('mem_cap_mb') or (gd or {}).get('cap_mb'))
            ok1 = oom_kills()
            capped = mem.pop('over_cap', False)
            oom = (ok0 is not None and ok1 is not None and ok1 > ok0) or rc in (137, -9) or capped
            if oom and not capped:
                tail.append('메모리 넘침(OOM)으로 끝남')
            if job.get('finally'):
                run_script(job['finally'], cwd, env, 10, logf)
            ctx['out'] = read_outputs(out_file)
            pushed, cnote, groups = False, '', {}
            for spec in ([job['commit']] if isinstance(job.get('commit'), dict) else job.get('commit') or []):
                if rc != 0 and not spec.get('always'):
                    continue
                target = d
                if spec.get('checkout'):
                    target = links[spec['checkout']][0]
                    c = links[spec['checkout']][1]
                    spec = dict(spec, branch=c.get('branch', 'main'), keep_local=bool(c.get('keep_local')))
                else:
                    spec = dict(spec, keep_local=bool(job.get('keep_local')))
                groups.setdefault((target, spec.get('branch'), bool(spec.get('theirs'))), []).append(spec)
            # 버리면 안 되는 기록(keep_local)을 먼저 커밋·올림 — 다른 칸이 올리다 멈춰도 커밋은 남아 다음 차례가 이어 올린다
            for (target, _, _), specs in sorted(groups.items(), key=lambda kv: not kv[1][0].get('keep_local')):
                p, cnote = commit_push(target, specs, ctx, au, push_branch, no_push, logf)
                pushed = pushed or p
            ok = rc == 0
            note = '' if ok else (tail[-1] if tail else f'끝 상태 {rc}')[:160]
            logf.write(f'----- 끝: {"성공" if ok else "실패"} rc={rc} {cnote} 메모리 {mem}\n')
            if ok and job.get('tidy') and all(os.path.isabs(fill(k, {'tmp': tmp})) for k in links):   # 1/1: 읽기만 하거나 올리는 파일만 쓰는 작업(작업표 tidy) — 다음 회차가 폴더 수천 개를 다시 훑지 않게
                for x in [d] + [v[0] for v in links.values()]:
                    mark_still(x)
            return {'ok': ok, 'status': 'ok' if ok else ('oom' if oom else 'fail'), 'rc': rc, 'note': note,
                    'pushed': pushed, 'mem': mem, 'oom': oom, 'capped': capped, **({'defer_to': cut[1]} if cut and rc == 124 and tail and tail[-1].startswith('시간 초과') else {})}
        except Exception as e:  # 저장소 받기·올리기 실패 등
            logf.write(f'----- 실행기 오류: {mask(str(e))}\n')
            return {'ok': False, 'status': 'fail', 'rc': -1, 'note': mask(str(e))[:160], 'pushed': False}
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


def write_log(rec):
    p = root('state', 'log', rec['start'][:10] + '.jsonl')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')


def fail_reply(lane, job, js, res):
    """연달아 실패하면 지휘 본부 회신함에 한 장."""
    n = js.get('fail_streak', 0)
    if n != job.get('fail_reply_after', 2) and not (js.get('fail_reply_due') and n > job.get('fail_reply_after', 2)):
        return
    rl = take_locks([f'repo-{HUB_REPO}@main'])
    if rl is None:
        say('회신은 다음에(허브 폴더를 다른 작업이 쓰는 중)', job['name'])
        js['fail_reply_due'] = True
        return
    try:
        js.pop('fail_reply_due', None)
        d = ensure_repo(lane, HUB_REPO, 'main')
        t = now_kst()
        p = os.path.join(d, 'core', 'orders', 'replies', f'{t:%Y-%m-%d-%H%M}-hq-서버-{job["name"]}.md')
        body = (f'# hq 서버 작업 {job["name"]} — 막힘\n'
                f'- 누가: 서버 실행기(core/runner, 줄 {lane})  · 언제: {t:%Y-%m-%d %H:%M} KST\n'
                f'- 한 일: {n}번 연달아 실패. 마지막 메모: {res.get("note", "")}\n'
                f'- 막힌 곳과 대안: 서버 로그 /srv/seoks/logs/{job["name"]}.log 를 구구탑 프로젝트가 보거나, 지휘 본부가 클라우드에서 `runner.py --run {job["name"]} --no-push`로 재현\n'
                f'- 선생님 할 일: {"비밀값 확인" if "비밀값" in res.get("note", "") else "없음"}\n'
                f'- 지휘 본부 판단 필요: 있음 — 고칠 곳 정하기\n')
        open(p, 'w', encoding='utf-8').write(body)
        commit_push(d, {'paths': [os.path.relpath(p, d)], 'message': f'서버 실행기: {job["name"]} 연달아 실패 회신'},
                    {'branch': 'main'}, DEFAULT_AUTHOR, None, A.no_push, open(os.devnull, 'w'))
    except Exception as e:
        say('회신 쓰기 실패', mask(str(e)))
    finally:
        drop_locks(rl)


def retry_plan(job, js, res, why, slot, changed, t1, rec):
    """재시도 장치(O-hq-군살빼기 ④, 12/3): 작업표 `retry: {times, every_min, until}`.
    실패하면 every_min분 뒤 다시(최대 times번, until "HH:MM" KST 그날 시각까지). 성공하면 횟수를 0으로.
    끝까지 안 되면 True — 부르는 쪽이 hq 편지함에 편지 한 장(fail_letter). 클로드가 재시험 회신을 되풀이해 쓰지 않게."""
    rt = job.get('retry')
    if not rt:
        return False
    if res['ok']:
        js.pop('retry_n', None)
        return False
    if res['ok'] is not False or js.get('pending'):  # 건너뜀·비밀값 없음·OOM 재시도 중이면 손대지 않음
        return False
    n = js.get('retry_n', 0)
    nb = t1 + dt.timedelta(minutes=int(rt.get('every_min', 30)))
    ok_time = True
    if rt.get('until'):
        try:
            hh, mm = (int(x) for x in str(rt['until']).split(':'))
            ok_time = nb <= t1.replace(hour=hh, minute=mm, second=0, microsecond=0)
        except ValueError:
            pass
    if n < int(rt.get('times', 3)) and ok_time:
        js['retry_n'] = n + 1
        js['fail_streak'] = max(0, js.get('fail_streak', 1) - 1)  # 다시 돌릴 것이니 연달아 실패로 세지 않음
        js['pending'] = {'why': why, 'changed': changed, 'at': t1.isoformat(), 'retry': f'retry {n + 1}', 'not_before': nb.isoformat()}
        if slot:
            js['pending']['slot'] = slot.isoformat()
        rec['retry_at'] = nb.isoformat(timespec='minutes')
        return False
    js['retry_n'] = 0
    rec['retry_gave_up'] = n
    return True


def fail_letter(lane, job, js, res):
    """재시도를 다 쓰고도 안 되면 hq 편지함에 편지 한 장(다음 정기 — 실행기 정기 실행이 줍는다)."""
    rl = take_locks([f'repo-{HUB_REPO}@main'])
    if rl is None:
        say('편지는 못 씀(허브 폴더를 다른 작업이 쓰는 중) — 다음 실패 때', job['name'])
        return
    try:
        d = ensure_repo(lane, HUB_REPO, 'main')
        t = now_kst()
        rt = job.get('retry') or {}
        p = os.path.join(d, 'core', 'signal', 'hq', 'inbox', f'{t:%Y-%m-%d-%H%M}-서버-{job["name"]}-재시도끝.md')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        body = (f'# 서버 작업 {job["name"]} — 재시도 {rt.get("times", 3)}번 뒤에도 실패\n\n'
                f'- 보낸 곳: 서버 runner(줄 {lane})\n- 받는 곳: hq\n- 급함: 다음 정기\n'
                f'- 할 일: {job["name"]}이(가) {rt.get("every_min", 30)}분 간격 재시도를 다 썼다. 마지막 메모: {res.get("note", "")[:300]}'
                f' — 원인(키·원천·코드)을 보고 고치거나, 선생님 손이 필요하면 "이것만 해 주세요"로 묶는다.\n'
                f'- 읽을 파일: core/runner/jobs.json({job["name"]}), core/ops/runner_log.jsonl\n'
                f'- 마감: 없음\n- 회신 받을 곳: core/orders/replies/\n\n'
                f'{job.get("note", "")[:400]}\n')
        open(p, 'w', encoding='utf-8').write(body)
        commit_push(d, {'paths': [os.path.relpath(p, d)], 'message': f'서버 실행기: {job["name"]} 재시도 끝 — hq 편지'},
                    {'branch': 'main'}, DEFAULT_AUTHOR, None, A.no_push, open(os.devnull, 'w'))
    except Exception as e:
        say('편지 쓰기 실패', mask(str(e)))
    finally:
        drop_locks(rl)


def job_model(job):
    """작업실 보고용 모델 이름(12/19 석스님 "오퍼스 a, 페이블 b 이런 형태로"): jobs.json 작업의 model 칸, 없으면 'api'."""
    m = (job or {}).get('model')
    return str(m).strip()[:60] if m else 'api'


def wr_beat(name, phase, t0, t1=None, note=None, model=None):
    """AI 작업실 실시간(12/18 석스님 "언제나 실시간으로"): 작업 시작·끝을 자료 폴더 workroom/now/<작업>.json에 바로 남김.
    작업실 화면이 잠금 뒤 /api/workroom/state로 몇 초마다 읽는다. 실패해도 실행기에는 아무 영향 없음.
    model 칸(12/19): 작업마다 모델 이름(job_model) — 작업실이 '오퍼스 A1·페이블 B'처럼 분신을 세우는 데 씀."""
    try:
        d = os.environ.get('WORKROOM_NOW') or root('state', 'radar-data', 'workroom', 'now')
        if not os.path.isdir(os.path.dirname(d)):
            return
        os.makedirs(d, exist_ok=True)
        rec = {'job': name, 'phase': phase, 'start': t0.isoformat(timespec='seconds'),
               'model': model or 'api'}
        if t1:
            rec['end'] = t1.isoformat(timespec='seconds')
        if note:
            rec['note'] = str(note)[:160]
        tmp = os.path.join(d, '.' + name + '.tmp')
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(rec, f, ensure_ascii=False)
        os.chmod(tmp, 0o664)
        os.replace(tmp, os.path.join(d, name + '.json'))
    except Exception:
        pass


def wr_queue(jobs):
    """줄 서는 작업을 상황실 자료 폴더 workroom/queue.json에(작은 자리가 1분마다, 읽기만). 12/29 석스님 "상황실에는 안움직이고 있는데?":
    자리가 없어 기다리는 것과 쉬는 것이 화면에서 같아 보였다. 큰 자리가 도는 동안에는 큰 자리의 차례 보기가 멈추므로 여기서 대신 본다."""
    try:
        d = root('state', 'radar-data', 'workroom')
        if not os.path.isdir(d):
            return
        now, sts, wait = now_kst(), job_states(jobs), []
        for n, j in jobs.items():
            if not runnable(j):
                continue
            js = copy.deepcopy(sts.get(n) or {})
            ran = max(js.get('last_start') or '', js.get('last_end') or '')
            pd = js.get('pending') or {}
            q = root('state', 'queue', n)
            since = why = None
            if pd.get('at') and (pd.get('since') or pd['at']) > ran and (pd.get('not_before') or '') <= now.isoformat():
                since, why = pd.get('since') or pd['at'], pd.get('why') or ''
            elif os.path.exists(q):
                since, why = dt.datetime.fromtimestamp(os.path.getmtime(q), now.tzinfo).isoformat(), 'queue'
            elif not is_light(j) and js:
                r = cron_due(j, js, now)
                if r and not hold_until(j, now):
                    since, why = r[1].isoformat(), 'cron'
            if since and not js.get('home_run'):
                wait.append({'job': n, 'since': since[:19] + since[-6:], 'why': why, 'seat': 'light' if is_light(j) else 'big'})
        jdump({'at': now.isoformat(timespec='seconds'), 'wait': sorted(wait, key=lambda w: w['since'])[:60],
               'big': [n for n, j in jobs.items() if runnable(j) and not is_light(j)]}, os.path.join(d, 'queue.json'))
        os.chmod(os.path.join(d, 'queue.json'), 0o664)
    except Exception as e:  # noqa: BLE001 화면 자료가 실행기를 막지 않게
        say('줄 기록 실패', type(e).__name__, mask(str(e))[:120])


def night_back(js, why, status):
    """밤으로 미룬 코드 감시: 새 코드로 돌아 끝났으면 버리고, 아니면 되살린다. 재시도가 잡혀 있으면 지우지 않고 그 회차가 끝날 때 다시 본다."""
    if status == 'ok' or why == 'watch':
        js.pop('night_watch', None)
    elif js.get('night_watch') and not js.get('pending'):
        js['pending'] = js.pop('night_watch')


def rec_start(st, job, slot):
    """시작 표시(부르는 쪽이 상태 잠금 안에서 부르고 상태를 쓴다)."""
    name = job['name']
    js = st['jobs'].setdefault(name, {})
    t0 = now_kst()
    js['last_start'] = t0.isoformat()
    wr_beat(name, 'run', t0, model=job_model(job))
    if slot:
        js['last_slot'] = slot.isoformat()
    p = js.pop('pending', None) or {}
    if p.get('night'):
        js['night_watch'] = p   # 이 회차가 '이미 됨'으로 건너뛰거나 실패하면 rec_finish가 되살림
    try:
        os.remove(root('state', 'queue', name))
    except OSError:
        pass
    day = t0.date().isoformat()
    rd = js.get('runs_day', {})
    js['runs_day'] = {'d': day, 'n': (rd.get('n', 0) if rd.get('d') == day else 0) + 1}
    return t0


def rec_finish(lane, job, why, slot, changed, res, t0):
    """끝 기록: 상태 잠금 안에서 상태를 다시 읽어 이 작업 칸만 고친다(다른 자리가 그동안 쓴 것을 지우지 않게)."""
    name = job['name']
    sl = Lock('state', wait=True)
    try:
        st = read_state(lane) or {'init': t0.isoformat(), 'jobs': {}}
        js = st['jobs'].setdefault(name, {})
        day = t0.date().isoformat()
        if job.get('daily') and slot and slot.date() < t0.date():
            day = slot.date().isoformat()  # 어제 시각을 자정 넘어 주운 회차는 어제 몫 — 오늘 정시를 '이미 성공'으로 건너뛰지 않게
        t1 = now_kst()
        if why == 'once' or (job.get('once') and why == 'manual'):
            js['once_done'] = job['once']  # 성공·실패·비밀값 없음 모두 한 번으로 침(결과는 기록에)
        js['last_end'] = t1.isoformat()
        js['last_status'] = res['status']
        if res['ok']:
            js['last_ok'] = t1.isoformat()
            js['last_ok_date'] = day
            js['last_ok_why'] = why  # after_skip_why가 읽음
            js['fail_streak'] = 0
        elif res['ok'] is False:
            js['fail_streak'] = js.get('fail_streak', 0) + 1
        if res.get('pushed'):
            js['last_pushed'] = t1.isoformat()
        rec = {'job': name, 'lane': lane, 'why': why, 'slot': slot.strftime('%H:%M') if slot else None,
               'start': t0.isoformat(timespec='seconds'), 'end': t1.isoformat(timespec='seconds'),
               'sec': int((t1 - t0).total_seconds()), 'status': res['status'], 'pushed': res.get('pushed', False),
               'seat': res.get('seat', 'big')}
        if res.get('note'):
            rec['note'] = res['note']
        rec.update(res.get('mem') or {})
        if res.get('mem'):
            js['mem'] = res['mem']
            pk = js.setdefault('mem_peak', {})  # 지금까지 가장 컸던 값(작업표 mem_mb를 고칠 때 봄)
            for k in ('rss_mb', 'cg_mb'):
                if res['mem'].get(k):
                    pk[k] = max(pk.get(k, 0), res['mem'][k])
        if res.get('oom'):  # 메모리 넘침: 한 번 다시(게임 시간이면 21시 뒤로)
            if js.get('oom_retry', 0) < SERVER.get('oom_retry', 1):
                js['oom_retry'] = js.get('oom_retry', 0) + 1
                js['fail_streak'] = max(0, js.get('fail_streak', 1) - 1)  # 다시 돌릴 것이니 실패로 세지 않음
                nb = defer_time((SERVER.get('guard') or {}).get('retry_at', '21:00'), t1) if res.get('capped') else game_end(t1) if game_time(t1) else t1
                js['pending'] = {'why': why, 'changed': changed, 'at': t1.isoformat(), 'retry': 'oom', 'not_before': nb.isoformat()}
                if slot:
                    js['pending']['slot'] = slot.isoformat()
                rec['retry_at'] = nb.isoformat(timespec='minutes')
            else:
                js['oom_retry'] = 0
        elif res['ok'] is not None:
            js['oom_retry'] = 0
        if res.get('defer_to'):  # 아침 창 heavy 30분 넘김 — 끊고 밤으로(실패로 세지 않음)
            nb = defer_time(res['defer_to'], t1)
            js['fail_streak'] = max(0, js.get('fail_streak', 1) - 1)
            js['pending'] = {'why': why, 'changed': changed, 'at': t1.isoformat(), 'deferred': True, 'not_before': nb.isoformat()}
            if slot:
                js['pending']['slot'] = slot.isoformat()
            rec['retry_at'] = nb.isoformat(timespec='minutes')
            rec['deferred'] = True   # watchdog이 hq에 한 줄(실패로 세지 않아 알림이 없던 것)
        gave_up = retry_plan(job, js, res, why, slot, changed, t1, rec)  # 재시도 장치(O-hq-군살빼기 ④)
        night_back(js, why, res['status'])
        if not (res['status'] == 'skip' and job.get('log_skip') is False):  # 자주 도는 감시(신호줄)는 '건너뜀'을 기록에 안 남김
            write_log(rec)
        try:
            with time_limit(60, '실패 편지 쓰기'):   # 상태 잠금을 쥔 채라 오래 걸리면 놓는다
                if gave_up:
                    fail_letter(lane, job, js, res)
                elif res['ok'] is False and not js.get('pending') and not job.get('retry'):
                    fail_reply(lane, job, js, res)
        except TickTimeout as e:
            say('실패 편지는 다음에 —', e)
        jdump(st, state_path(lane))
    finally:
        sl.release()
    wr_beat(name, res['status'], t0, now_kst(), res.get('note'), model=job_model(job))
    say(f'끝 {name} {res["status"]} {rec["sec"]}초 {res.get("note", "")} {res.get("mem") or ""}')
    return res


def run_and_record(lane, job, st, why, slot, changed, no_push=False, push_branch=None, seat='big'):
    """손으로 한 번(--run): 작업·저장소 잠금을 잡고 돌린 뒤 기록."""
    name = job['name']
    lk = job_locks(job)
    if lk is None:
        return {'ok': None, 'status': 'busy', 'note': '같은 작업이나 같은 저장소를 다른 자리가 쓰는 중', 'pushed': False}
    sl = Lock('state', wait=True)
    try:
        st = read_state(lane) or st
        t0 = rec_start(st, job, slot)
        jdump(st, state_path(lane))
    finally:
        sl.release()
    say(f'시작 {name} ({why}{" " + slot.strftime("%H:%M") if slot else ""})')
    try:
        res = run_job(lane, job, why, slot, changed, no_push, push_branch)
    finally:
        drop_locks(lk)
    res['seat'] = seat
    return rec_finish(lane, job, why, slot, changed, res, t0)


def init_state(lane, jobs, now):
    st = {'init': now.isoformat(), 'jobs': {}}
    heads = {}
    for j in jobs.values():
        if lane_of(j) != lane:
            continue
        js = st['jobs'].setdefault(j['name'], {'init': now.isoformat(), 'last_slot': now.isoformat()})
        try:
            if j.get('watch'):
                watch_check(lane, j, js, heads)
        except Exception as e:
            say('감시 첫 기록 실패', j['name'], mask(str(e)))
    return st


def pull_control(force=False):
    """허브(작업표·실행기 코드)를 당긴다 — 여러 줄이 동시에 당기지 않게, 50초에 한 번(force면 바로)."""
    if A.no_pull:
        return
    stamp = root('state', 'control.stamp')
    lk = Lock('control', wait=90)
    if not lk.ok:
        lk.release()
        return say('허브 당기기는 다음에(다른 자리가 당기는 중)')
    try:
        if not force and os.path.exists(stamp) and time.time() - os.path.getmtime(stamp) < 50:
            return
        h = root('hub')
        drop_stale_locks(h)
        git(['fetch', '-q', '--depth', '1', 'origin', 'main'], cwd=h, timeout=240)
        to_fetched(h, 'main')
        open(stamp, 'w').write(now_kst().isoformat())
        sync_requirements(h)
    except Exception as e:
        say('허브 당기기 실패(지난 작업표로 계속)', mask(str(e)))
    finally:
        lk.release()


def sync_requirements(h):
    req = os.path.join(h, 'core', 'runner', 'requirements.txt')
    if not os.path.exists(req) or not os.path.exists(root('venv', 'bin', 'pip')):
        return
    sha = hashlib.sha1(open(req, 'rb').read()).hexdigest()
    mark = root('state', 'requirements.sha')
    if os.path.exists(mark) and open(mark).read().strip() == sha:
        return
    say('패키지 목록이 바뀜 — 설치')
    r = subprocess.run([root('venv', 'bin', 'pip'), 'install', '-q', '-r', req], capture_output=True, text=True)
    if r.returncode == 0:
        open(mark, 'w').write(sha)
    else:
        say('패키지 설치 실패', mask(r.stderr[-300:]))


def runnable(j):
    return j.get('enabled', True) and j.get('cmd') and j.get('where', 'server') != 'cloud'


# ───────────── 집 PC 먼저(작업표 home_first — core/home/README.md 3단계, 12/19 석스님 "이 컴이 켜져 있으면 서버 대용으로") ─────────────
HOME_ASK_S = 100   # 깨우기 표시를 올린 뒤 집 선점을 기다리는 시간 — 이 사이 잠금도 자리도 쥐지 않는다


def home_window(now):
    """집 PC가 켜져 있을 만한 때인가(core/home/config.json runner·on_hours)."""
    cfg = jload(root('hub', 'core', 'home', 'config.json')) or {}
    if cfg.get('runner') is not True:
        return False
    return any(in_window(now, a, b) for a, b in (cfg.get('on_hours') or {}).get('weekend' if now.weekday() >= 5 else 'weekday', []))


ALIVE_MIN = 14   # PC가 core/home/alive/<기기>.json을 이만큼 안에 올렸으면 켜진 것(6분마다 올림)


def home_alive(now):
    """켜진 PC 목록 [{device, public_only, secrets, free, paused …}] — 없으면 []."""
    out = []
    for p in glob.glob(root('hub', 'core', 'home', 'alive', '*.json')):
        a = jload(p) or {}
        try:
            if now - dt.datetime.fromisoformat(a['at']) < dt.timedelta(minutes=ALIVE_MIN) and not a.get('paused'):
                out.append(a)
        except (KeyError, ValueError, TypeError):
            pass
    return out


_PLAN = {'t': 0, 'p': {}}
_QUIET = {'at': None, 'on': False}


def home_note(d):
    """넘김 기록 한 줄 — 어느 작업을 집이 안 잡아 서버가 이어받았나(노선도 devices·하루 집계가 읽음)"""
    try:
        with open(root('state', 'log', 'home-takeback.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps(d, ensure_ascii=False) + '\n')
    except OSError:
        pass


def home_quiet(now):
    """켜졌다는 기록은 있는데 잡지 않는 때(12/27: 07~09시에 86번 묻고 되찾느라 아침 작업이 세 시간 밀림).
    최근 60분 안에 잇달아 세 번 안 잡았으면, 마지막으로 되찾은 때부터 home_quiet_min(기본 30)분은 묻지 않고 서버가 바로 돈다."""
    if _QUIET['at'] and abs((now - _QUIET['at']).total_seconds()) < 20:
        return _QUIET['on']
    rows = []
    try:
        with open(root('state', 'log', 'home-takeback.jsonl'), 'rb') as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 4096))
            for x in f.read().decode('utf-8', 'ignore').splitlines()[-4:]:
                try:
                    d = json.loads(x)
                    rows.append((d['why'], (now - dt.datetime.fromisoformat(d['took_back'])).total_seconds() / 60))
                except (ValueError, KeyError, TypeError):
                    pass
    except OSError:
        pass
    last = rows[-3:]
    on = len(last) == 3 and all(w == 'no_claim' and 0 <= m <= 60 for w, m in last) and last[-1][1] < SERVER.get('home_quiet_min', 30)
    _QUIET.update(at=now, on=on)
    return on


def home_wanted(job, now):
    """이 작업을 켜진 PC에 먼저 물을까(12/25 석스님 11:07 "켜져 있을때는 그걸 최대한 먼저 활용해").
    PC가 켜졌다는 기록(alive)이 하나라도 있으면 core/home/plan.json 판정 + 그 PC가 잡을 수 있는지(공개 전용·비밀값)로,
    아직 아무 PC도 alive를 안 올렸으면 예전처럼 home_first 작업만 시간 창(on_hours)으로."""
    if not home_window(now) or home_quiet(now):
        return False
    alive = home_alive(now)
    if not alive:
        return bool(job.get('home_first'))
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), 'core', 'home'))
    import plan as HP
    if time.time() - _PLAN['t'] > 120:
        _PLAN.update(t=time.time(), p=HP.load())
    return any(HP.take(job, _PLAN['p'], a, set(a.get('secrets') or []))[0] for a in alive)


def home_key(name, stamp):
    return f'runner-{name}-{stamp}'


def home_ask(name, stamp, r):
    """깨우기 표시 core/home/run/<작업>-<시각>.json 을 허브에 푸시(작업 폴더·저장소 잠금을 안 씀)."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), 'core', 'home'))
    import tasks as HT
    body = {'job': name, 'why': r[0], 'slot': r[1].strftime('%H:%M') if r[1] else '', 'slot_date': r[1].astimezone(KST).strftime('%Y-%m-%d') if r[1] else '', 'changed': r[2], 'at': now_kst().isoformat(timespec='seconds')}
    # 12/25 main이 아니라 기계 갈래 home-run에(넘김 표시·선점·끝 표시 커밋 셋이 main을 붐비게 해 서버 커밋이 밀리던 것)
    return HT.push_files({f'core/home/run/{name}-{stamp}.json': json.dumps(body, ensure_ascii=False, indent=1).encode()}, f'집 PC 먼저: {name} {stamp}(서버)',
                         url=repo_url(HUB_REPO), repo=root('repos', 'home-push.git'), tries=3, branch=HT.HR)


_HR = {'t': 0.0, 'files': {}}


def hr_view(now_s=None):
    """home-run 갈래의 넘김 표시·선점(20초마다 한 번 받음, 못 받으면 앞의 것). 상태 잠금 안에서 불리므로 짧게."""
    t = now_s or time.time()
    if t - _HR['t'] > 20:
        _HR['t'] = t
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), 'core', 'home'))
            import tasks as HT
            with time_limit(30, '집 갈래 읽기'):
                f = HT.branch_files(['core/home/run', 'core/claims'], url=repo_url(HUB_REPO), repo=root('repos', 'home-view.git'), timeout=20)
            if f is not None:
                _HR['files'] = f
        except (Exception, TickTimeout) as e:  # noqa: BLE001
            say('집 갈래 읽기 실패(앞의 것으로)', mask(str(e)))
    return _HR['files']


def hr_json(rel):
    """home-run 갈래에서 먼저, 없으면 main 사본에서(갈래로 옮기기 전 표시)."""
    b = hr_view().get(rel)
    if b is not None:
        try:
            return json.loads(b)
        except ValueError:
            return None
    return jload(root('hub', *rel.split('/')))


def server_take(name, stamp, job, now):
    """집 선점 자리(core/claims/runner-<작업>-<시각>.json)를 서버 몫으로 씀 — 원격에 이미 있으면 'dup'(집이 먼저). 못 밀면 그대로 진행(서버가 한다)."""
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), 'core', 'home'))
        import tasks as HT
        key = home_key(name, stamp)
        body = {'key': key, 'by': 'server', 'at': now.isoformat(timespec='seconds'),
                'until': (now + dt.timedelta(minutes=int(job.get('timeout_min', 30)) + 15)).isoformat(timespec='seconds'), 'why': '집 PC가 안 잡아 서버가 이어받음'}
        with time_limit(60, '서버 이어받기 선점'):
            return HT.push_files({f'core/claims/{key}.json': json.dumps(body, ensure_ascii=False, indent=1).encode()}, f'서버가 이어받음: {name} {stamp}',
                                 unless=f'core/claims/{key}.json', url=repo_url(HUB_REPO), repo=root('repos', 'home-push.git'), tries=3)
    except (Exception, TickTimeout) as e:   # noqa: BLE001
        say('서버 이어받기 선점 실패(그대로 서버가 돎)', mask(str(e)))
        return 'err'


def home_check(job, js, now):
    """집에 물어본 작업의 지금 — 'wait'(집이 도는 중·답 기다림) · 'done'(집에서 끝남, 기록 옮김) · 'back'(서버가 한다)."""
    hr, name = js['home_run'], job['name']
    mk = hr_json(f"core/home/run/{name}-{hr['stamp']}.json") or {}
    if mk.get('done'):
        js.pop('home_run')
        js['last_end'], js['last_status'] = mk['done'], mk.get('status', 'ok')
        js['last_ok'], js['last_ok_date'], js['last_ok_why'], js['fail_streak'] = mk['done'], hr['asked'][:10], hr['why'], 0
        if mk.get('pushed'):
            js['last_pushed'] = mk['done']
        night_back(js, hr['why'], mk.get('status', 'ok'))   # 밤으로 미룬 코드 감시 — rec_finish와 같게
        write_log({'job': name, 'lane': lane_of(job), 'why': hr['why'], 'slot': (hr.get('slot') or '')[11:16] or None, 'start': mk.get('start', hr['asked']), 'end': mk['done'],
                   'sec': mk.get('sec'), 'status': mk.get('status', 'ok'), 'pushed': bool(mk.get('pushed')), 'seat': mk.get('where', 'home')})
        home_note({'job': name, 'asked': hr['asked'], 'took_back': now.isoformat(timespec='seconds'), 'why': 'home_done'})   # 잡아서 끝냈다. 잇달아 안 잡은 셈을 끊는다
        return 'done'
    c = hr_json(f"core/claims/{home_key(name, hr['stamp'])}.json") or {}
    try:
        held = str(c.get('by', '')).startswith('home') and dt.datetime.fromisoformat(c['until']) > now
    except (KeyError, ValueError):
        held = False
    if not mk.get('home_failed') and (held or now < dt.datetime.fromisoformat(hr['asked']) + dt.timedelta(seconds=HOME_ASK_S)):
        return 'wait'
    # (12/25 11:50 되돌림) 원격 선점 푸시를 여기서 하면 상태 잠금을 쥔 채 작업마다 최대 60초 — 차례 보기가 통째로 멈춤.
    # 두 컴퓨터 잠금은 PC 쪽이 맡음: runjobs는 HOME_TAKE_S 안의 표시만 잡는다(서버 이어받기보다 먼저 끝남).
    js.pop('home_run')
    say(f'집 PC가 {HOME_ASK_S}초 안에 안 잡음 — 서버가 이어받음: {name}')
    home_note({'job': name, 'asked': hr['asked'], 'took_back': now.isoformat(timespec='seconds'), 'why': 'home_failed' if mk.get('home_failed') else 'no_claim'})
    js['pending'] = {'why': hr['why'], 'changed': hr.get('changed', []), 'at': now.isoformat(), 'home_tried': True, 'took_back': now.isoformat(timespec='seconds'),
                     'back_why': 'home_failed' if mk.get('home_failed') else 'no_claim', **({'slot': hr['slot']} if hr.get('slot') else {}), **({'since': hr['since']} if hr.get('since') else {})}
    return 'back'


def took_back_min(js, now):
    """집 PC에서 되찾은 지 몇 분(되찾은 표시가 없으면 None)."""
    p = js.get('pending') or {}
    t = p.get('took_back') or (p.get('at') if p.get('home_tried') else None)   # 12/25 21:20: 뒤잇기·미룸으로 pending이 새로 쓰이며 took_back을 잃은 옛 표시는 pending.at으로
    try:
        return (now - dt.datetime.fromisoformat(t)).total_seconds() / 60
    except (TypeError, ValueError):
        return None


def home_blocked(js, now):
    """집 PC에 다시 묻지 않을 때 — 12/25 신선도 B(큰 자리 진단): home_tried에 기한이 없어 11:3x에 되찾은 작업 스무 개가 몇 시간 서버 큰 자리 뒤에 갇힘.
    집 PC가 답하지 않은 것(no_claim)은 되찾은 지 server.home_retry_min(기본 30)분 뒤 다시 묻는다. 집 PC에서 실패한 것(home_failed)은 서버에 둔다."""
    p = js.get('pending') or {}
    if not p.get('home_tried'):
        return False
    if p.get('back_why') == 'home_failed':   # 이유가 없는 옛 표시는 안 잡은 것으로 보고 다시 묻는다(실패하면 이번엔 이유가 적힘)
        return True
    # 12/26 듀엣 A: 켜졌다는 기록(alive)이 있는 PC가 하나도 없으면 다시 묻지 않는다 — home_first 작업(macro-eia·tg-getfeed·pb-live 등)이 꺼진 PC에
    # 30분마다 되물으며 took_back이 새로 적혀 took_back_starve_min(120분)에 닿지 못하던 것(macro-eia 12/25 21:07~12/26 03:12 열두 번)
    if not home_alive(now):
        return True
    # 12/26: 되물을 때마다 took_back이 새로 적혀 켜져 있어도 안 잡는 PC에 끝없이 되묻던 것 — 처음 기다린 때(since)부터 재서 넘으면 서버가 맡는다
    s = minutes_since(p.get('since'), now)
    if s is not None and s > SERVER.get('took_back_starve_min', 120):
        return True
    m = took_back_min(js, now)
    # 이미 굶은 차례(되찾은 지 took_back_starve_min 넘음)면 다시 집에 넘기지 않고 서버가 맨 앞에서 돈다(다시 묻다 안 잡으면 기다림이 처음부터 다시 셈)
    return m is None or m < SERVER.get('home_retry_min', 30) or m > SERVER.get('took_back_starve_min', 120)


EVAL_SOFT = 120   # 한 번에 차례 보기(상태 잠금을 쥔 채)를 이만큼만 — 넘으면 남은 작업은 다음 차례에
EVAL_HARD = 45    # 작업 하나의 차례 보기(감시 git 등) 한도 — 감시 하나마다 10초 더


def starved(job, js, now):
    """starve_min 칸이 있는 작업이 그 분을 넘게 한 번도 안 돌았으면 참 — 배포가 연달아 큰 자리를 잡아도 한 번은 먼저(12/19: api-exec가 05:54 뒤 차례 0).
    한 번 돌면(건너뜀 포함) last_end가 새로 적혀 다시 보통 차례로 돌아간다. 아침 발행 순서(morning_rank)가 늘 앞."""
    tb = took_back_min(js, now)   # 12/25 신선도 B: 집 PC에서 되찾은 작업이 server.took_back_starve_min(기본 120)분 넘게 서버에서도 못 돌면 굶은 작업과 같은 차례
    if tb is not None and tb > SERVER.get('took_back_starve_min', 120):
        return True
    m = job.get('starve_min')
    if not m:
        return False
    last = js.get('last_end') or js.get('init')
    try:
        return not last or (now - dt.datetime.fromisoformat(last)).total_seconds() > m * 60
    except (TypeError, ValueError):
        return False


def cron_aged(job, slot, now):
    """정시 칸이 오래 밀렸나(12/20 a-takeover 금융 연계 점검): cron 칸은 감시·뒤잇기·줄세움(0)보다 늘 뒤(1)라, 자리가 계속 차 있으면
    late_ok_min이 지나 그날 칸이 기록 없이 사라졌다(12/17~19 ports-track·beta·turn·top100-earn-watch·research-hub 등 2일 37곳).
    server.cron_age_boost.frac(기본 0.5) × late_ok_min(없으면 90)분 넘게 밀린 칸은 감시·줄세움과 같은 차례(0)로 올려 우선(priority)으로 겨룬다 — 사라지기 전에 한 번은 돈다.
    (처음엔 starve와 같은 −1이었으나, 밀린 정시 칸 무더기가 깨우기(kick)·감시를 통째로 막을 수 있어 0으로 — 12/20 10:35)
    아침 발행 순서(morning_rank)는 그대로 앞. server.cron_age_boost가 없거나 off면 예전대로.
    late_ok_min이 10분 이하인 잦은 작업(*/2 등)은 다음 칸이 곧 오므로 일부러 올리지 않는다(바닥 min_min).
    잘못된 값(null·문자열·시간대 없는 시각)은 False — tick 전체가 끊기지 않게(12/20 아스트라·네온 CLI 검토 ①)."""
    try:
        cb = SERVER.get('cron_age_boost') or {}
        if not slot or not cb or cb.get('off'):
            return False
        v = job.get('late_ok_min')
        base = 90.0 if v is None else float(v)
        if slot.tzinfo is None:
            slot = slot.replace(tzinfo=KST)
        lim = base * float(cb.get('frac', 0.5))
        lim = max(float(cb.get('min_min', 10)), min(lim, float(cb.get('max_min', 240))))
        return (now - slot).total_seconds() >= lim * 60
    except (TypeError, ValueError, AttributeError) as e:
        try:
            say('cron_aged 건너뜀', job.get('name'), str(e)[:120])
        except Exception:  # noqa: BLE001 — 기록 실패로 tick을 끊지 않음
            pass
        return False


def minutes_since(t, now):
    """시각 글자(또는 시각)부터 몇 분 — 못 읽으면 None."""
    try:
        t = dt.datetime.fromisoformat(t) if isinstance(t, str) else t
        return (now - (t if t.tzinfo else t.replace(tzinfo=KST))).total_seconds() / 60
    except (TypeError, ValueError, AttributeError):
        return None


def waited(job, js, r, now):
    """돌 수 있게 된 뒤 자리를 못 잡고 기다린 분(12/26 큰 자리 밀림). r = due()의 (이유, 칸, 바뀐 것).
    깨움은 줄 세움 파일 시각, 감시·뒤잇기·미룬 칸은 pending의 since(없으면 at), 정시는 칸 시각. 일부러 미룬 시간(not_before)·최소 간격·이미 시작한 뒤는 빼고 잰다."""
    p, ts = js.get('pending') or {}, []
    if r[0] == 'queue':
        if not (p.get('home_tried') and p.get('why') == 'queue'):   # 집 PC에서 되찾은 깨움은 파일이 이미 지워져 pending이 처음 기다린 때를 갖고 있다
            p = {}   # 깨움은 따로 미뤄 둔 몫의 시각을 물려받지 않는다
        try:
            ts.append(dt.datetime.fromtimestamp(os.path.getmtime(root('state', 'queue', job['name'])), KST))
        except OSError:
            pass
    asked = p.get('home_tried') and p.get('since')
    floors = [] if asked else [js.get('last_start')]   # 집 PC에 물어본 것은 시작이 아니다(물을 때마다 last_start가 지금이 되어 기다린 시간이 줄던 것)
    if p and not (p.get('night') and r[0] == 'cron'):
        ts.append(p.get('since') or p.get('at'))
        floors.append(p.get('not_before'))
        gap = pending_gap(job, p)
        if gap and not asked and js.get('last_start'):
            m = minutes_since(js['last_start'], now)
            if m is not None:
                floors.append(now - dt.timedelta(minutes=m - gap))
        if job.get('max_per_day'):
            floors.append(now.replace(hour=0, minute=0, second=0, microsecond=0))
    elif r[0] == 'cron' and r[1]:
        ts.append(first_missed(job, js, r[1], now))
    ts = [m for m in (minutes_since(t, now) for t in ts) if m is not None]
    fl = [m for m in (minutes_since(t, now) for t in floors if t) if m is not None]
    return max(0.0, min([max(ts)] + fl)) if ts else 0.0


def first_missed(job, js, slot, now):
    """자주 도는 정시 작업은 칸이 계속 새것으로 바뀌어 기다린 시간이 늘 짧아 보인다 — 마지막으로 맡은 칸·끝난 때 뒤의 첫 칸(여섯 시간까지 되짚음)."""
    if slot.tzinfo is None:
        slot = slot.replace(tzinfo=KST)
    fm = front_min(job)
    ms = [m for m in (minutes_since(js.get('last_end') or js.get('init'), now), minutes_since(js.get('last_slot'), now)) if m is not None]
    if not fm or not ms or min(ms) < fm:
        return slot
    cs = [cron_parse(e) for e in (job.get('cron') or [])]
    t = now.replace(second=0, microsecond=0) - dt.timedelta(minutes=int(min(min(ms), 360)) - 1)
    try:
        window = dt.timedelta(minutes=max(60.0, float(job.get('late_ok_min', 90))))   # 한 시간 안에 되풀이되는 칸은 이어진 기다림으로 본다
    except (TypeError, ValueError):
        window = dt.timedelta(minutes=90)
    first = prev = None
    while t < slot:
        if any(cron_match(c, t) for c in cs):
            if prev is None or (not job.get('daily') and t - prev > window):   # 앞 칸이 줍는 창을 넘겨 사라졌으면 그 사이는 기다린 것이 아니다
                first = t
            prev = t
        t += dt.timedelta(minutes=1)
    if prev is None or (not job.get('daily') and slot - prev > window):
        return slot
    return first


def front_min(job):
    """앞줄로 올릴 기다림(분). server.cron_age_boost.front_min이 없거나 off면 None(앞줄 없음)."""
    try:
        cb = SERVER.get('cron_age_boost') or {}
        return float(cb['front_min']) if cb.get('front_min') and not cb.get('off') else None
    except (TypeError, ValueError, AttributeError):
        return None


def front_due(job, js, r, now):
    """앞줄에 세울 만큼 밀렸나 → 기다린 분, 아니면 None.
    정시 칸은 줍는 창(late_ok_min)이 지나면 사라지므로, 창이 front_min보다 짧으면 창의 8할에서(창이 30분 아래인 잦은 작업은 front_min 그대로)."""
    lim = front_min(job)
    if lim is None:
        return None
    w = waited(job, js, r, now)
    if r[0] == 'cron' and r[1] and (not js.get('pending') or js['pending'].get('night')):   # 밤으로 미룬 코드 감시는 정시 칸과 다른 몫
        try:
            v = job.get('late_ok_min')
            v = 90.0 if v is None else float(v)
            if v >= 30:
                lim = min(lim, v * 0.8)
        except (TypeError, ValueError):
            pass
    return w if w >= lim else None


def cand_key(job, js, r, now, light, turn):
    """차례 정렬 키: (아침 순서, 단계, 우선 …). 단계 -1 굶음 · 0 감시·뒤잇기·깨움·오래된 정시 · 1 정시.
    12/26 앞줄: 그래도 우선 낮은 작업은 끝까지 밀려(토 09:28~13:10 스무 개, 넉 시간) front_min 넘게 기다린 것을 -2에 세우되,
    한 자리에서 앞줄(turn)과 보통 차례를 번갈아 내보내 밀린 무더기가 감시·깨움·굶은 작업을 통째로 막지 않게 한다. 앞줄끼리는 오래 기다린 것부터.
    브리프·석코노미 발행 작업(front_yield)은 앞줄 차례에도 그 앞(-3). 큰 자리는 큰 자리에서만 돌 수 있는 작업을 먼저(가벼운 것은 작은 자리 둘이 있음)."""
    mr = morning_rank(now, job['name'])
    slot = r[1].isoformat() if r[1] else ''
    if turn and front_min(job) is not None:
        if turn != 'aged' and job['name'] in ((SERVER.get('cron_age_boost') or {}).get('front_yield') or []):
            return (mr, -3, -(job.get('priority') or 0), slot, job['name'])
        try:
            w = front_due(job, js, r, now)
        except Exception as e:  # noqa: BLE001 — 잘못된 칸 하나가 차례 보기 전체를 끊지 않게
            say('앞줄 셈 건너뜀', job['name'], str(e)[:120])
            w = None
        if w is not None:
            return (mr, -2, -w + (100000 if not light and is_light(job) else 0), slot, job['name'])
    tier = -1 if starved(job, js, now) else 0 if r[0] != 'cron' or cron_aged(job, r[1], now) else 1
    return (mr, tier, -(job.get('priority') or 0), slot, job['name'])


def eval_order(jobs, start):
    """차례 볼 순서: 아침 순서 목록(발행 작업)과 배포가 먼저, 그다음 나머지. 지난번에 끊겼으면 끊긴 작업부터 한 바퀴(굶는 작업이 없게)."""
    first = [n for n in dict.fromkeys(list((SERVER.get('morning') or {}).get('order', [])) + ['deploy-site']) if n in jobs]
    names = first + [n for n in jobs if n not in first]
    k = names.index(start) if start in names else 0
    return names[k:] + names[:k]


PHASE_S = 300        # 작업 밖 단계(당기기·원격 보기·차례 보기·끝 기록) 하나의 하드 한도
PULL_S = 1500        # 허브 당기기 — 잠금 90초 + 받기 240초, 패키지 목록이 바뀐 날은 pip 설치까지(중간에 끊으면 venv가 깨짐)
LIGHT_CHAIN_S = 300  # 작은 자리는 tick이 이만큼 지나면 뒤 작업을 잇지 않고 끝냄(다음 1분에 새 tick)


def job_limit(job):
    """작업 하나의 하드 한도(초): timeout_min + 5분. finally(최대 10분)가 있거나 저장소를 처음 받아야 하면(최대 30분) 그만큼 더."""
    ks = [(job.get('repo', HUB_REPO), job.get('branch', 'main'), job.get('own_clone'))] + [(c['repo'], c.get('branch', 'main'), c.get('own')) for c in job.get('checkouts', [])]
    new = any(not os.path.isdir(os.path.join(repo_dir('', *k), '.git')) for k in ks)
    return (job.get('timeout_min', 30) + 5 + (10 if job.get('finally') else 0) + (30 if new else 0)) * 60


def tick(lane):
    """하드 한도(TickGuard)를 걸고 한 차례."""
    g = TickGuard(lane)
    try:
        return _tick(lane, g)
    except TickHard as e:
        say('이번 차례를 접음 —', e)
    finally:
        g.close()


def _tick(lane, guard):
    """타이머가 1분마다 부른다. lane이 'light'면 작은 자리(가벼운 작업만), 그 밖은 큰 자리(무엇이든 하나).
    두 자리 모두 모든 줄의 차례를 본다 — 상태는 상태 잠금 안에서만 읽고 쓴다(2GB 모드)."""
    light = lane in ('light', 'light2')
    second = lane == 'light2'   # 작은 자리 둘째(12/25 석스님 10:50 "병렬로 동시에 빠르게") — light_slots 2이고 남은 메모리가 넉넉할 때만
    t_tick = time.monotonic()
    guard.phase('허브 당기기', PULL_S)
    pull_control()
    _, jobs = load_jobs()
    if lane == 'light':
        wr_queue(jobs)
    if light and SERVER.get('light_slots', 1) < (2 if second else 1):
        return
    if second and mem_free_mb() < SERVER.get('light2_min_free_mb', 450):
        return   # 큰 자리가 무거운 작업을 돌리는 중 — 둘째 자리는 쉼
    # 정시 창에는 이 안에서 작업을 바로 돌리기도 한다(fast_once) — 그 작업 한도만큼(50초 안에 두 번까지) 더
    guard.phase('빠른 감시', PHASE_S + 2 * sum(job_limit(j) for j in jobs.values() if runnable(j) and j.get('fast_watch')))
    if not second:
        fast_loop(jobs, 'light' if light else 'big')  # 정시 창이면 30초 감시(창 밖이면 바로 지나감)
    glk = Lock(lane if light else 'server')
    if not glk.ok:
        return  # 이 자리에서 다른 작업이 도는 중 — 다음 1분에 다시
    ev_key = ('last_eval_' + lane) if light else 'last_eval'
    nx_key = ('eval_next_' + lane) if light else 'eval_next'
    try:
        for n_loop in range(12):  # 한 번 부를 때 최대 12개(뒤 작업 잇기 포함)
            if n_loop:
                if light and time.monotonic() - t_tick > LIGHT_CHAIN_S:
                    break
                guard.phase('허브 당기기', PULL_S)
                pull_control()
            pick = None
            guard.phase('원격 보기', PHASE_S)
            watched = [j for j in jobs.values() if runnable(j) and (not light or is_light(j) or light_wants(j, second))]
            if not n_loop or time.time() - heads['_t'] > 20:    # 짧은 작업이 이어질 때 같은 것을 되묻지 않게
                heads = remote_heads(watched)
            if not n_loop:
                guard.phase('처음 받기', 2100)   # 새 저장소를 처음 받을 때만 길다(보통 0초)
                first_clones(watched)
            guard.phase('차례 보기', PHASE_S + 60)   # 상태 잠금 90초 + EVAL_SOFT 120초 + 마지막 작업 하나
            sl = Lock('state', wait=90)
            if not sl.ok:
                sl.release()
                say('상태 잠금을 90초 못 잡음 — 이번 차례는 넘김')
                break
            try:
                lanes = sorted({lane_of(j) for j in jobs.values()})
                sts, now = {}, now_kst()
                for ln in lanes:
                    st = read_state(ln)
                    if st is None:
                        st = init_state(ln, jobs, now)
                        jdump(st, state_path(ln))
                        say(f'줄 {ln} 처음 시작 — 지난 시각은 줍지 않고 기록만')
                        if ln == lane_of(jobs.get('runner-log', {})) and 'runner-log' in jobs:
                            queue('runner-log')  # 서버가 섰다는 첫 기록을 허브에
                    sts[ln] = st
                sched = jload(root('state', 'sched.json'), {}) or {}
                if not light or big_busy():   # 1/1: 큰 자리가 30분짜리 작업을 도는 동안 깨우기를 아무도 안 봐 log-tail 같은 작은 작업까지 기다렸다
                    # 지휘 본부(클라우드)가 서버에 들어가지 않고 작업을 깨우는 길: 허브 core/runner/kick/<작업>.txt 내용을 바꿔 푸시
                    kd = os.path.join(root('hub'), 'core', 'runner', 'kick')
                    kicks = sched.setdefault('kicks', {})
                    for ln in lanes:  # 예전 판(줄마다 따로) 기록을 물려받음
                        kicks.update({k: v for k, v in sts[ln].pop('kicks', {}).items() if k not in kicks})
                    for f in sorted(os.listdir(kd)) if os.path.isdir(kd) else []:
                        n = f[:-4] if f.endswith('.txt') else None
                        if n in jobs:
                            h = hashlib.sha1(open(os.path.join(kd, f), 'rb').read()).hexdigest()
                            # 12/20 CLI 검토: 처음 생긴 깨우기 파일도 한 번 깨움 — 기준값(kicks_ready)을 한 번 적은 뒤부터만(서버 처음 설 때 옛 파일이 줄줄이 돌지 않게)
                            if (n in kicks and kicks[n] != h) or (sched.get('kicks_ready') and n not in kicks):
                                queue(n)
                                say(f'깨우기 파일로 줄 세움: {n}')
                            kicks[n] = h
                    sched['kicks_ready'] = True
                cands, asks = [], []
                front_turn = {True: False, 'pub': 'aged'}.get((sched.get('front_last') or {}).get(lane if light else 'big'), True)   # 발행 작업이 앞을 썼으면 다음은 오래 밀린 작업 차례. 앞줄에서 하나 내보냈으면 다음 하나는 보통 차례
                since = dt.datetime.fromisoformat(sched[ev_key]) if sched.get(ev_key) else None
                t_soft, names, full = time.time() + EVAL_SOFT, eval_order(jobs, sched.get(nx_key)), True
                cut_at = None
                busy_light = None if light else passing()
                g_on, g_busy, held = guard_cfg(now), None, []
                g_since = sched.get('guard_since')
                if g_since and now - dt.datetime.fromisoformat(g_since) > dt.timedelta(minutes=(g_on or {}).get('hold_min', 20)):
                    g_on = None     # 큰 작업을 안 돌려도 풀리지 않으면 작업 탓이 아님 — 하나는 내보냄
                for name in names:
                    j = jobs[name]
                    ln = lane_of(j)
                    if not runnable(j) or (light and not is_light(j) and not light_pass(j, sts[ln]['jobs'].get(name, {}), sched, now, second)):
                        continue
                    if busy_light and busy_light != name and (j.get('mem_mb') or 0) >= SERVER.get('heavy_mb', 200):
                        full = False
                        continue   # 작은 자리에서 배포가 도는 동안 무거운 작업을 겹쳐 시작하지 않음(차례는 남아 다음 1분에)
                    if time.time() > t_soft:   # 차례 보기가 길어지면(서버가 느림) 잠금을 놓고 남은 작업은 다음 차례에 이어서
                        sched[nx_key], full, cut_at = name, False, name
                        say(f'차례 보기 {EVAL_SOFT}초 넘음 — {name}부터는 다음에')
                        break
                    js = sts[ln]['jobs'].setdefault(j['name'], {'init': now.isoformat(), 'last_slot': now.isoformat()})
                    if js.get('home_run') and home_check(j, js, now) == 'wait':
                        continue
                    snap = copy.deepcopy(js)
                    try:
                        with time_limit(EVAL_HARD + 10 * len(j.get('watch', [])), f'{name} 차례 보기'):
                            r = due(ln, j, js, heads, now, since)
                    except TickTimeout as e:   # 멈춘 git 하나가 상태 잠금을 붙들지 않게 — 그 작업만 원래대로 두고 다음으로
                        say('차례 판단 끊음', e)
                        js.clear()
                        js.update(snap)
                        r, full = None, False
                    except Exception as e:
                        say('차례 판단 실패', j['name'], mask(str(e)))
                        js.clear()     # 감시 여럿 중 하나만 적히고 작업은 안 도는 일(변화를 잃음) 막기
                        js.update(snap)
                        r, full = None, False
                    if not r:
                        continue
                    if missing_env(j):  # 12/18 수신기 판정 ③: 꼭 필요한 비밀값이 없으면 자리를 잡기 전에 건너뜀(매분 잡이 자리를 집지 않게)
                        if r[1]:
                            js['last_slot'] = r[1].isoformat()
                        js.pop('pending', None)
                        js['skip_secret'] = now.isoformat()
                        if r[0] == 'queue':
                            try:
                                os.remove(root('state', 'queue', j['name']))
                            except OSError:
                                pass
                        continue
                    hu = hold_until(j, now)
                    if hu:  # 게임 시간에는 무거운 작업을 시작하지 않음 → 21시 뒤(not_during 창이면 그 창 끝)
                        first = not (js.get('pending') or {}).get('deferred')
                        js['pending'] = {'why': r[0], 'changed': r[2], 'at': now.isoformat(), 'deferred': True,
                                         'not_before': hu.isoformat()}
                        if r[1]:
                            js['pending']['slot'] = r[1].isoformat()
                            js['last_slot'] = r[1].isoformat()
                        if r[0] == 'queue':  # 줄 세움 파일은 미룸 기록으로 바꿈(1분마다 다시 걸리지 않게)
                            try:
                                os.remove(root('state', 'queue', j['name']))
                            except OSError:
                                pass
                        if first:
                            say(f'{"게임 시간" if game_time(now) else "막는 시간"} — {j["name"]}은 {hu:%H:%M} 뒤로 미룸')
                        continue
                    if not home_blocked(js, now) and home_wanted(j, now):
                        stamp = now.strftime('%Y%m%d%H%M')
                        w = waited(j, js, r, now)
                        js['home_run'] = {'stamp': stamp, 'why': r[0], 'slot': r[1].isoformat() if r[1] else None, 'changed': r[2], 'asked': now.isoformat(),
                                          'since': (now - dt.timedelta(minutes=w)).isoformat(timespec='seconds')}
                        js['last_start'] = now.isoformat()
                        op = js.pop('pending', None) or {}
                        if op.get('home_tried') and op.get('since'):   # 다시 물어도 처음 기다린 때는 그대로
                            js['home_run']['since'] = op['since']
                        if op.get('night'):
                            js['night_watch'] = op   # rec_start와 같게 — 집에서 '이미 됨'이면 home_check가 되살림
                        if r[1]:
                            js['last_slot'] = r[1].isoformat()
                        if r[0] == 'queue':
                            try:
                                os.remove(root('state', 'queue', j['name']))
                            except OSError:
                                pass
                        asks.append((j['name'], stamp, r))
                        continue
                    if g_on and not is_light(j):
                        g_busy = pressure.tight(g_on) if g_busy is None else g_busy
                        if guard_hold(j, g_on, g_busy):   # 로그인이 느리거나 메모리가 모자람 — 줄에 그대로 두고 다음 1분에
                            js.clear()
                            js.update(snap)
                            held.append(name)
                            full = False
                            continue
                    cands.append(cand_key(j, js, r, now, light, front_turn) + (r,))
                if held:
                    sched.setdefault('guard_since', now.isoformat())
                    say(f'화면 먼저 — 큰 작업 {len(held)}개를 다음 차례로 미룸: ' + ', '.join(held[:5]))
                elif g_since and not light:
                    sched.pop('guard_since', None)
                if not light:
                    sched['last_tick'] = now.isoformat()     # 큰 자리가 살아서 차례를 본 때(light_pass가 봄)
                if full:     # 다 본 때만 — 못 본 작업의 지나간 시각을 다음에 줍게
                    sched[ev_key] = now.isoformat()
                if not cut_at:
                    sched.pop(nx_key, None)
                cands.sort()
                for c in cands:  # 앞에서부터, 작업·저장소 잠금을 잡을 수 있는 첫 작업(다른 자리가 쓰는 저장소는 건너뜀)
                    name = c[4]
                    lk = job_locks(jobs[name])
                    if lk is not None:
                        ln = lane_of(jobs[name])
                        why, slot, changed = c[5]
                        t0 = rec_start(sts[ln], jobs[name], slot)
                        pick = (ln, jobs[name], why, slot, changed, lk, t0)
                        sched.setdefault('front_last', {})[lane if light else 'big'] = {-3: 'pub', -2: True}.get(c[1], False)
                        if light and not second and not is_light(jobs[name]):   # 상태 잠금 안에서 적어야 큰 자리가 틈 없이 본다
                            jdump({'job': name, 'at': t0.isoformat()}, root('state', 'light_pass.json'))
                        break
                for ln in lanes:
                    jdump(sts[ln], state_path(ln))
                jdump(sched, root('state', 'sched.json'))
            finally:
                sl.release()
                heads.pop('_trees', None)   # 작업이 도는 동안 파일 목록을 메모리에 쥐고 있지 않게
            guard.phase('집 PC 깨우기', PHASE_S)
            for a in asks:   # 잠금을 놓은 뒤에 — 못 올려도 HOME_ASK_S 뒤 서버가 그대로 돈다
                try:
                    with time_limit(90, '집 PC 깨우기'):
                        say(f'집 PC 먼저: {a[0]} — 표시 올림 {home_ask(*a)}')
                except (Exception, TickTimeout) as e:
                    say('집 PC 깨우기 실패(서버가 돎)', a[0], mask(str(e)))
            if not pick:
                break
            ln, job, why, slot, changed, lk, t0 = pick
            say(f'시작 {job["name"]} ({why}{" " + slot.strftime("%H:%M") if slot else ""}) — {"작은" if light else "큰"} 자리')
            big_in_light = light and not is_light(job)
            hard = None
            guard.phase(f'작업 {job["name"]}', job_limit(job))
            try:
                res = run_job(ln, job, why, slot, changed, A.no_push)
            except TickHard as e:
                hard, res = e, {'ok': False, 'status': 'fail', 'rc': 124, 'note': str(e)[:160], 'pushed': False}
            finally:
                drop_locks(lk)
                if big_in_light and not second:   # 둘째 자리는 적지 않았으니 첫째 자리의 기록을 지우지 않는다
                    jdump({}, root('state', 'light_pass.json'))
            res['seat'] = lane if light else 'big'
            guard.phase('끝 기록', PHASE_S)
            rec_finish(ln, job, why, slot, changed, res, t0)
            if hard:
                break
    finally:
        glk.release()


def queue(name):
    os.makedirs(root('state', 'queue'), exist_ok=True)
    open(root('state', 'queue', name), 'w').write(now_kst().isoformat())


# ───────────────────────── 명령 ─────────────────────────
def cmd_dry():
    _, jobs = load_jobs()
    sec = secrets()
    now = now_kst()
    g = SERVER.get('game_hours')
    print(f'지금 {now:%Y-%m-%d %H:%M} KST · 작업 {len(jobs)}개 · 비밀값 {len(sec)}개 들어 있음(값은 안 보임) · 2GB 모드(큰 자리 하나 + 작은 자리 하나 — 작은 자리는 mem_mb < ' + str(SERVER.get('light_mb', 100)) + 'MB)'
          f"{' · 게임 시간(' + '~'.join(g) + ', 무거운 작업 미룸)' if game_time(now) else ''}{' · 아침 창(순서 우선)' if morning_rank(now, '') else ''}")
    for w in skip_if_warnings(jobs):
        print('  경고 ' + w)
    for j in sorted(jobs.values(), key=lambda x: (lane_of(x), x['name'])):
        if not j.get('enabled', True) or j.get('where') == 'cloud':
            print(f"  [{'꺼짐' if not j.get('enabled', True) else '클라우드'}] {j['name']:24s} {j.get('note', '')[:60]}")
            continue
        lane = lane_of(j)
        st = (read_state(lane) or {'jobs': {}})['jobs'].get(j['name'], {})
        miss = [n for n in j.get('env', []) if not has_secret(n, sec) and n not in [k for k, v in j.get('env_map', {}).items() if v in sec]]
        nx = ', '.join(next_slots(j)) if j.get('cron') else '-'
        if j.get('once'):
            o1, ou = once_times(j)
            nx = ('한 번 ' + o1.strftime('%m-%d %H:%M') + ('~' + ou.strftime('%H:%M') if ou else '')
                  + (' (했음)' if st.get('once_done') == j['once'] else ' (지남)' if ou and now > ou else ''))
        trig = []
        if j.get('watch'):
            trig.append('감시')
        if j.get('after'):
            trig.append('뒤:' + '/'.join(j['after']))
        if j.get('fast_watch'):
            trig.append('정시창' + ('(지금)' if fast_active(j, now) else ''))
        d0 = now.replace(hour=0, minute=0)
        if j.get('daily') and 'late_ok_min' in j:
            d0 = min(d0, now - dt.timedelta(minutes=j['late_ok_min']))
        s = last_slot(j, d0 if j.get('daily') else now - dt.timedelta(minutes=j.get('late_ok_min', 90)), now)
        now_due = s and st and s.isoformat() > st.get('last_slot', '') and not (j.get('daily') and st.get('last_ok_date') == now.date().isoformat())
        if j.get('once'):
            o1, ou = once_times(j)
            now_due = now >= o1 and (ou is None or now <= ou) and st.get('once_done') != j['once']
        print(f"  {lane:12s} {j['name']:24s} 다음 {nx:32s} {' '.join(trig):28s}"
              f"{' 지금 차례' if now_due else ''}{' 빠진 비밀값: ' + ','.join(miss) if miss else ''}"
              f"{' 마지막 ' + st.get('last_status', '') if st.get('last_status') else ''}"
              f"{(' 집 먼저(' + ('지금 창 안 — 100초 기다림' if home_window(now) else '창 밖 — 바로') + ')') if j.get('home_first') else ''}{' 무거움' if j.get('heavy') else ''}{' 작은자리' if is_light(j) else ''}{' 예상 ' + str(j['mem_mb']) + 'MB' if j.get('mem_mb') else ''}{' 메모리 ' + str(st['mem']) if st.get('mem') else ''}"
              f"{' 미룸→' + st['pending']['not_before'][11:16] if (st.get('pending') or {}).get('not_before') else ''}")


def cmd_run(name):
    _, jobs = load_jobs()
    if name not in jobs:
        sys.exit(f'작업표에 없음: {name}')
    j = jobs[name]
    lane = lane_of(j)
    seat = 'light' if is_light(j) else 'big'
    lk = Lock('light' if seat == 'light' else 'server', wait=A.wait)
    if not lk.ok:
        sys.exit(f'서버의 {"작은" if seat == "light" else "큰"} 자리에서 다른 작업이 도는 중 — 잠시 뒤 다시, --wait, 또는 runner.py queue {name}')
    try:
        st = read_state(lane) or {'init': now_kst().isoformat(), 'jobs': {}}
        res = run_and_record(lane, j, st, 'manual', None, [], A.no_push, A.branch, seat)
        print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if res['ok'] is not False else 1)
    finally:
        lk.release()


LOG_KEEP_D, LOG_SPLIT_D = 8, 9   # 본 파일에 두는 날 · 가장 옛 줄이 이만큼 묵으면 나눔(하루 한 번쯤만 달 파일을 고치게)


def split_log(to, now):
    """본 기록 파일에서 8일 넘은 줄을 달마다 한 파일(<본 파일 이름>/2026-12.jsonl)로 옮긴다(12/22 — 9.8MB를 매시 다시 올리던 것).
    달 파일을 먼저 쓰고 본 파일을 줄인다. 이미 옮긴 줄은 다시 붙이지 않는다. 옛 기록까지 볼 때는 core/tools/runner_log.py."""
    with open(to, encoding='utf-8') as f:
        rows = f.read().splitlines()

    def day(l):
        try:
            return str(json.loads(l)['start'])[:10]
        except (ValueError, KeyError, TypeError):
            return None   # 깨진 줄은 본 파일에 그대로
    days = [day(l) for l in rows]
    old = [d for d in days if d]
    if not old or min(old) >= (now - dt.timedelta(days=LOG_SPLIT_D)).date().isoformat():
        return 0
    cut = (now - dt.timedelta(days=LOG_KEEP_D)).date().isoformat()
    month, keep = {}, []
    for l, d in zip(rows, days):
        if d and d < cut:
            month.setdefault(d[:7], []).append(l)
        else:
            keep.append(l)
    box = os.path.splitext(to)[0]
    os.makedirs(box, exist_ok=True)
    for m, ls in month.items():
        p = os.path.join(box, m + '.jsonl')
        have = set(open(p, encoding='utf-8').read().splitlines()) if os.path.exists(p) else set()
        with open(p, 'a', encoding='utf-8') as f:
            f.writelines(l + '\n' for l in ls if l not in have)
    tmp = to + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.writelines(l + '\n' for l in keep)
    os.replace(tmp, to)
    return sum(map(len, month.values()))


def cmd_flush(to):
    """허브 작업 폴더(지금 폴더) 안의 to 파일에 아직 안 옮긴 기록을 덧붙인다."""
    d = root('state', 'log')
    done = jload(root('state', 'flushed.json'), {}) or {}
    lines = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        p = os.path.join(d, f)
        rows = open(p, encoding='utf-8').read().splitlines()
        lines += rows[done.get(f, 0):]
        done[f] = len(rows)
    status = {}
    jobs = load_jobs()[1]
    for k, v in job_states(jobs).items():
        status[k] = {x: v.get(x) for x in ('last_status', 'last_ok', 'last_end', 'fail_streak', 'mem', 'mem_peak') if v.get(x) is not None}
    # 비밀값은 '들어 있나'만(이름 → 참·거짓, 값·길이 없음) — 지휘 본부가 서버에 안 들어가고 빠진 이름을 안다(O-hq-액션서버)
    want = set(SECRET_NAMES)
    for j in jobs.values():
        if j.get('enabled', True) and j.get('where', 'server') != 'cloud':
            want.update(j.get('env', []))
            want.update(j.get('env_opt', []))
            want.update(j.get('env_map', {}).values())
    sec = secrets()
    have = {}
    for n in sorted(want):
        src = resolve_secret(n, sec)[1] if n not in sec else None
        have[n] = True if n in sec else (f'대체({src})' if src else False)
    jdump({'checked_at': now_kst().isoformat(timespec='seconds'), 'secrets_present': have,
           'secrets_missing': [n for n, v in have.items() if not v],
           'secrets_note': {n: t for n, t in SECRET_NOTES.items() if have.get(n) is False}, 'jobs': status},
          os.path.abspath('core/ops/runner_status.json'))
    os.makedirs(os.path.dirname(os.path.abspath(to)), exist_ok=True)
    with open(to, 'a', encoding='utf-8') as f:
        for l in lines:
            f.write(l + '\n')
    moved = split_log(to, now_kst())
    if moved:
        print(f'묵은 기록 {moved}줄은 달 파일로')
    jdump(done, root('state', 'flushed.json'))
    print(f'기록 {len(lines)}줄 옮김, 상태 {len(status)}개 작업')


def cmd_list():
    d, jobs = load_jobs()
    for j in jobs.values():
        print(f"{'○' if j.get('enabled', True) else '×'} {j.get('lane', 'main'):12s} {j['name']:24s} {j.get('repo', HUB_REPO):30s} "
              f"{';'.join(j.get('cron') or []):40s} {j.get('note', '')[:50]}")


def main():
    global A
    ap = argparse.ArgumentParser(description='Seoks 서버 실행기')
    ap.add_argument('what', nargs='?', default='tick', choices=['tick', 'list', 'queue', 'flush-log'],
                    help='tick | list | queue | flush-log (12/23: 모르는 낱말이면 tick으로 돌지 않고 멈춤 — 시험 컨테이너에서 lint를 줬다가 한 차례 돈 일)')
    ap.add_argument('arg', nargs='?')
    ap.add_argument('--lane', default='main')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--run')
    ap.add_argument('--no-push', action='store_true')
    ap.add_argument('--wait', action='store_true', help='--run: 서버 잠금이 풀릴 때까지 기다림')
    ap.add_argument('--no-pull', action='store_true', help='허브(작업표)를 당기지 않음 — 시험용')
    ap.add_argument('--branch', help='--run 결과를 이 갈래로만 올림(시험용, 예: wip/runner-test)')
    ap.add_argument('--to')
    ap.add_argument('--root', default=os.environ.get('SEOKS_ROOT', '/srv/seoks'))
    ap.add_argument('--secrets', default=os.environ.get('SEOKS_SECRETS', '/etc/seoks/secrets.env'))
    ap.add_argument('--jobs', help='작업표 파일(기본: 이 폴더의 jobs.json)')
    ap.add_argument('--now', help='시험용 지금 시각(ISO, 예 2026-12-01T06:35+09:00)')
    A = ap.parse_args()
    # 사본들이 백업 거울의 객체를 빌려 쓰는데(disk.py share_objects), git이 받을 때마다 거울의 갈래와 PR 천여 개(12/31 허브 1,094개)를 하나씩 디스크에서 읽는다.
    # 우리 사본은 제 갈래만 보면 되므로 그 훑기를 끈다. 빌린 객체는 그대로 쓴다.
    os.environ.setdefault('GIT_CONFIG_COUNT', '1')
    os.environ.setdefault('GIT_CONFIG_KEY_0', 'core.alternateRefsCommand')
    os.environ.setdefault('GIT_CONFIG_VALUE_0', 'true')
    os.makedirs(root('state'), exist_ok=True)
    if A.dry:
        return cmd_dry()
    if A.run:
        return cmd_run(A.run)
    if A.what == 'list':
        return cmd_list()
    if A.what == 'queue':
        queue(A.arg)
        return print(f'줄 세움: {A.arg}')
    if A.what == 'flush-log':
        return cmd_flush(A.to or 'core/ops/runner_log.jsonl')
    return tick(A.lane)


if __name__ == '__main__':
    main()
