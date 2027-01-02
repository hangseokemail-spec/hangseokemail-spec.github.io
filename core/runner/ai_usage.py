#!/usr/bin/env python3
"""AI마다 남은 사용량을 재서 한 파일로 모은다. 모델을 부르지 않는다(토큰 0).

  python3 core/runner/ai_usage.py read [--who astra,neon,agy-claude,grok,api] [--out core/ops/ai_usage.json]
  python3 core/runner/ai_usage.py line --out <파일>      # Claude Code 상태줄이 표준 입력으로 주는 JSON을 받아 클로드 값을 적음
  python3 core/runner/ai_usage.py home --out <파일>      # 집 PC 일꾼(core/home/worker.py)이 30분마다 뒤에서
  python3 core/runner/ai_usage.py told --who muse --window 주간 --used 51 --reset 2026-12-31T07:18 [--seen 2026-12-29T01:19]   # AI가 알려 주었거나 앱 화면에서 본 값
  python3 core/runner/ai_usage.py show [파일 …]          # 여러 컴퓨터의 파일을 합쳐 가장 새 값으로 보여 줌

값은 각 도구가 스스로 내보내는 것만 읽는다. 로그인 파일·토큰·쿠키는 열지 않고, 이메일과 요금제 이름도 적지 않는다.
  아스트라  codex app-server 의 account/rateLimits/read (openai/codex 의 app-server-protocol)
  네온      agy usage --json (석스님 컴퓨터), 서버는 core/ops/agy_usage.json
  그록      grok agent stdio 의 _x.ai/billing (xai-org/grok-build)
  클로드    claude -p "/usage" (토큰 0), 5시간 칸은 상태줄 입력의 rate_limits (code.claude.com/docs/en/statusline)
  클로드 B  다른 계정이라 장부(core/agents/usage_log.jsonl)에 적힌 마지막 값. B 세션은 `compute.py read B <쓴 %> --by "claude /usage"`
  뮤즈      자기 구독 상태를 스스로 읽음(주간, 쓴 %). 결과 끝 '사용량:' 줄(12/29부터)이 장부 command/muse/outbox에 오면 상황실이 저절로 읽는다(muse_line). 07~23시에는 한 시간마다 상황실 주소로도 보낸다(live.py SEEN)
  안티그래비티의 클로드  같은 agy usage의 둘째 묶음(Claude and GPT models). 네온과 한도가 따로다. 한쪽이 비어도 다른 쪽은 쓸 수 있다(1/2)
  네온 채팅  안티그래비티와 한도가 다르다(12/29 석스님). 공식 화면 gemini.google.com/usage 에만 나온다. 석스님 크롬의 작은 확장(core/workroom/ext)이 50분마다 읽고, 확장이 없으면 화면을 본 세션이 told --who neon-chat 으로 5시간과 주간을 한 번씩 적는다
  피클      스스로 못 봄. 앱 「나의 피클」 화면의 일일 사용량 한도(쓴 %, 매일 04:00에 다시 참)를 본 세션이 told로 적는다
  서버 API  키 검사(core/ops/keyhealth.json)와 비용 장부(core/tools/claude_api.py)
길을 찾을 때 참고한 공개 도구: steipete/CodexBar(MIT). 코드는 가져오지 않았다.

한 줄의 뜻: how 는 '공식'(도구가 준 값) 또는 '계산값'(우리 장부로 셈). at 은 그 값을 잰 때.
못 재면 앞의 값과 그 시각을 그대로 두고 miss 에 까닭을 적는다. 0이나 100으로 채우지 않는다.
"""
import datetime as dt, glob, json, os, queue, re, shutil, subprocess, sys, tempfile, threading, time

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KST = dt.timezone(dt.timedelta(hours=9))
NAME = {'astra': '아스트라', 'astra-b': '아스트라 B', 'neon': '네온', 'grok': '그록', 'claude-a': '클로드 A',
        'claude-b': '클로드 B', 'api': '서버 API', 'muse': '뮤즈', 'pickle': '피클',
        'neon-chat': '네온(제미나이 채팅)', 'agy-claude': '안티그래비티의 클로드'}
OUT = os.path.join(HUB, 'core/ops/ai_usage.json')
LEDGER = next((p for p in (os.environ.get('SEOKS_LEDGER_DIR'), '/srv/seoks/repos/all/seoks-ledger@main', os.path.join(os.path.dirname(HUB), 'seoks-ledger')) if p and os.path.isdir(p)), None)
TOLD = LEDGER and os.path.join(LEDGER, 'command/usage/told.json')   # 화면을 눈으로 보고 적는 값은 비공개 장부에(공개 저장소에 두지 않음, 12/29). 적은 세션이 장부 main에 올린다
NOWIN = 0x08000000 if os.name == 'nt' else 0   # 석스님 컴퓨터에 검은 창이 뜨지 않게


class Miss(Exception):
    """이번에는 못 쟀다. 글은 화면에 그대로 나갈 수 있는 짧은 까닭."""


def now():
    return dt.datetime.now(KST)


def iso(t):
    return t.isoformat(timespec='seconds')


def when(v):
    """초 단위 시각이나 ISO 글을 한국 시각으로. 비었으면 None."""
    if v in (None, ''):
        return None
    if isinstance(v, (int, float)):
        return iso(dt.datetime.fromtimestamp(v, KST))
    return iso(dt.datetime.fromisoformat(str(v).replace('Z', '+00:00')).astimezone(KST))


def pct(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 100:
        raise Miss('남은 비율이 숫자로 오지 않음')
    return round(float(v), 1)


def window(mins):
    return {300: '5시간', 10080: '주간'}.get(mins) or (f'{mins // 1440}일' if mins and mins % 1440 == 0 else f'{mins}분' if mins else '한도')


def exe(name, *more):
    for p in (shutil.which(name), *(os.path.expanduser(m) for m in more)):
        if p and os.path.exists(p):
            return p
    raise Miss(f'이 컴퓨터에 {name}가 없음')


def codex_exe():
    if os.name == 'nt':   # codex.cmd로 띄우면 끝낼 때 안쪽 프로그램이 남는다
        sys.path.insert(0, os.path.join(HUB, 'core/home'))
        import cli
        return cli.codex_exe() or exe('codex')
    return exe('codex', '~/.npm-global/bin/codex', '~/.local/bin/codex')


# ── 아스트라 ──────────────────────────────────────────────
def rpc(name, cmd, first, then, env=None, wait=25):
    """표준 입출력으로 한 줄씩 묻는 도구에 첫인사를 하고 하나를 묻는다. 사이에 끼는 알림은 넘기고, 띄운 것은 끝낸다."""
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding='utf-8', env=env,
                         cwd=tempfile.gettempdir(), creationflags=NOWIN)
    q = queue.Queue()

    def pump():
        for line in p.stdout:
            q.put(line)
        q.put(None)
    threading.Thread(target=pump, daemon=True).start()

    def ask(m, end):
        p.stdin.write(json.dumps({'jsonrpc': '2.0', **m}) + '\n')
        p.stdin.flush()
        while 'id' in m:
            try:
                line = q.get(timeout=max(0.1, end - time.time()))
            except queue.Empty:
                raise Miss(f'{name}이 시간 안에 답하지 않음')
            if line is None:
                raise Miss(f'{name}이 답 없이 끝남')
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict) and r.get('id') == m['id'] and ('result' in r or 'error' in r):
                if 'error' in r:
                    n = (r['error'] or {}).get('code') if isinstance(r['error'], dict) else None   # 물음 꼴이 틀린 것(-32602)과 로그인 풀림을 가른다
                    raise Miss(f'{name}이 한도를 주지 않음(' + (f'오류 {n}, 물음 꼴 확인)' if n in (-32600, -32601, -32602) else '로그인 확인)'))
                return r['result']
    try:
        end = time.time() + wait
        ask({'id': 1, 'method': 'initialize', 'params': first}, end)
        for m in then:
            got = ask(m, end)
        return got
    except OSError:
        raise Miss(f'{name}이 답 없이 끝남')
    finally:
        try:
            p.stdin.close()   # 입력이 닫히면 스스로 끝난다
            p.wait(5)
        except (OSError, subprocess.TimeoutExpired):
            p.kill()
            p.wait()


def codex(home=None):
    env = dict(os.environ)
    if home:
        env['CODEX_HOME'] = os.path.expanduser(home)
        if not os.path.isdir(env['CODEX_HOME']):
            raise Miss('이 컴퓨터에 두 번째 계정이 없음')
    return codex_rows(rpc('codex', [codex_exe(), 'app-server'], {'clientInfo': {'name': 'seoks-usage', 'title': 'seoks-usage', 'version': '1'}},
                          [{'method': 'initialized'}, {'id': 2, 'method': 'account/rateLimits/read'}], env))


def codex_rows(r):
    s = (r.get('rateLimitsByLimitId') or {}).get('codex') or r.get('rateLimits') or {}
    rows = [{'name': window(w.get('windowDurationMins')), 'left_pct': round(100 - pct(w.get('usedPercent')), 1), 'reset': when(w.get('resetsAt'))}
            for w in (s.get('primary'), s.get('secondary')) if w]
    if not rows:
        raise Miss('codex 답에 한도 칸이 없음')
    return {'windows': rows}


# ── 네온 ─────────────────────────────────────────────────
GROUP = {'neon': ('gemini-', 'Gemini', '제미나이'), 'agy-claude': ('3p-', 'Claude', '클로드')}   # agy가 따로 세는 두 몫: JSON의 id 머리, 글의 묶음 이름


def neon(who='neon'):
    try:
        return agy_json(who)
    except Miss:
        return agy_file(who)


def agy_json(who='neon'):
    """세션이 있는 컴퓨터에서는 agy가 직접 준다. remaining_fraction은 남은 비율이다(codex·클로드는 쓴 비율)."""
    if os.name != 'nt':
        raise Miss('서버는 agy-usage 작업이 적은 파일로 읽음')
    try:
        r = subprocess.run([exe('agy'), 'usage', '--json'], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding='utf-8', timeout=60,
                           cwd=tempfile.gettempdir(), creationflags=NOWIN)
        return agy_rows(json.loads(r.stdout), who)
    except (subprocess.TimeoutExpired, ValueError):
        raise Miss('agy가 한도를 주지 않음')


def agy_rows(d, who='neon'):
    head, _, ko = GROUP[who]
    found = []

    def walk(x):
        if isinstance(x, dict):
            if str(x.get('id', '')).startswith(head) and 'remaining_fraction' in x:
                found.append({'name': {'weekly': '주간', '5h': '5시간'}.get(x.get('window'), '한도'), 'left_pct': round(pct(x['remaining_fraction'] * 100), 1),
                              'reset': when(x.get('reset_time'))})
            x = list(x.values())
        for y in x if isinstance(x, list) else ():
            walk(y)
    walk(d)
    if not found:
        raise Miss(f'agy 답에 {ko} 칸이 없음')
    return {'windows': found}


def agy_file(who='neon'):
    _, head, ko = GROUP[who]
    p = os.path.join(HUB, 'core/ops/agy_usage.json')
    d = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    if not d.get('ok'):
        raise Miss('서버의 agy가 한도를 주지 않음')
    rows = [{'name': '주간' if 'Week' in x['window'] else '5시간', 'left_pct': pct(x['left_pct']), 'reset': when(x.get('reset_utc'))}
            for x in d['rows'] if x['group'].startswith(head)]
    if not rows:
        raise Miss(f'agy 답에 {ko} 칸이 없음')
    return {'windows': rows, 'at': when(d['at'])}


# ── 그록 ─────────────────────────────────────────────────
def grok():
    """그록 CLI의 공개 코드(xai-org/grok-build extensions/billing.rs)가 화면에 쓰는 통로. `grok usage <대화>`는 쓴 토큰이라 남은 한도가 아니다."""
    try:
        return grok_rpc()
    except Miss as e:   # 통합 CLI에서는 위 통로가 없어지고 grok usage --json이 쓴 비율을 준다고 함(steipete/CodexBar docs/grok.md, MIT)
        try:
            r = subprocess.run([exe('grok', '~/.grok/bin/grok', '~/.local/bin/grok'), 'usage', '--json'], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding='utf-8',
                               timeout=20, cwd=tempfile.gettempdir(), creationflags=NOWIN)
            return grok_cmd(json.loads(r.stdout))
        except (Miss, subprocess.TimeoutExpired, ValueError, OSError):
            raise e


def grok_cmd(d):
    if not isinstance(d, dict) or d.get('status') != 'ok' or d.get('partialFailure') is not None or d.get('period') != 'weekly':
        raise Miss('grok 답에 쓴 비율이 없음')
    return {'windows': [{'name': '주간', 'left_pct': round(100 - pct(d.get('usedPercent')), 1), 'reset': when(d.get('resetsAt'))}]}


def grok_rpc():
    return grok_rows(rpc('grok', [exe('grok', '~/.grok/bin/grok', '~/.local/bin/grok'), 'agent', 'stdio'],
                         {'protocolVersion': 1, 'clientCapabilities': {}}, [{'id': 2, 'method': '_x.ai/billing', 'params': {}}]))


def grok_rows(r):
    c = (r or {}).get('config') or {}
    if c.get('creditUsagePercent') is None:
        raise Miss('grok 답에 쓴 비율이 없음')   # 칸이 빠진 것을 0으로 읽지 않는다
    t = c.get('currentPeriod') or {}
    a, b = t.get('start') or c.get('billingPeriodStart'), t.get('end') or c.get('billingPeriodEnd')
    day = (dt.datetime.fromisoformat(when(b)) - dt.datetime.fromisoformat(when(a))).total_seconds() / 86400 if a and b else 0
    return {'windows': [{'name': '주간' if 6.5 < day < 7.5 else '이달 한도' if 27 < day < 32 else '한도',
                         'left_pct': round(100 - pct(c['creditUsagePercent']), 1), 'reset': when(b)}]}


# ── 클로드 ───────────────────────────────────────────────
def claude(conf=None):
    """`claude -p "/usage"` 는 모델을 부르지 않고 화면의 사용량 글을 준다. Git Bash에서는 /usage가 경로로 바뀌므로 셸을 거치지 않는다."""
    env = {k: v for k, v in os.environ.items() if not k.startswith('ANTHROPIC_')}   # 키가 있으면 구독이 아닌 쪽을 재게 된다
    if conf:
        env['CLAUDE_CONFIG_DIR'] = os.path.expanduser(conf)   # 한 컴퓨터에 다른 계정을 나란히 로그인해 두는 공식 자리
    try:
        r = subprocess.run([exe('claude', '~/.local/bin/claude'), '-p', '/usage'], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           encoding='utf-8', timeout=60, env=env, cwd=tempfile.gettempdir(), creationflags=NOWIN)
    except subprocess.TimeoutExpired:
        raise Miss('claude가 시간 안에 답하지 않음')
    return claude_text(r.stdout)


def claude_text(text):
    rows = []
    for m in re.finditer(r'^\s*Current (session|week)( \([^)]*\))?: (\d+(?:\.\d+)?)% used(.*)$', text, re.M):
        kind, what, used, rest = m.groups()
        what = (what or '').strip(' ()')
        name = '5시간' if kind == 'session' else '주간' if what in ('', 'all models') else f'주간 {what}'
        t = re.search(r'resets (.+?) \(([\w/+-]+)\)', rest)
        rows.append({'name': name, 'left_pct': round(100 - pct(float(used)), 1), 'reset': claude_when(*t.groups()) if t else None})
    if not rows:
        raise Miss('claude가 한도를 주지 않음(로그인 확인)')
    return {'windows': rows}


def claude_when(s, zone):
    """'Jan 4, 2027, 8pm' · 'Jan 4, 8:30pm' · '8pm'. 모르는 꼴이면 시각만 비운다."""
    from zoneinfo import ZoneInfo
    try:
        n = dt.datetime.now(ZoneInfo(zone) if zone != 'Asia/Seoul' else KST)
    except Exception:
        return None
    m = re.fullmatch(r'(?:([A-Z][a-z]{2}) (\d+)(?:, (\d{4}))?(?:,| at) )?(\d+)(?::(\d\d))?(am|pm)', s)
    if not m:
        return None
    mon, day, year, h, mi, ap = m.groups()
    t = n.replace(hour=int(h) % 12 + (12 if ap == 'pm' else 0), minute=int(mi or 0), second=0, microsecond=0)
    if mon:
        t = t.replace(year=int(year or n.year), month='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split().index(mon) + 1, day=int(day))
        if not year and t < n - dt.timedelta(days=1):
            t = t.replace(year=t.year + 1)
    elif t < n:
        t += dt.timedelta(days=1)
    return iso(t.astimezone(KST))


# ── 클로드(상태줄, 5시간 칸까지 줌) ────────────────────────────────────────
def claude_line(d):
    rl = d.get('rate_limits') or {}
    rows = [{'name': n, 'left_pct': round(100 - pct(rl[k].get('used_percentage')), 1), 'reset': when(rl[k].get('resets_at'))}
            for k, n in (('five_hour', '5시간'), ('seven_day', '주간')) if rl.get(k)]
    if not rows:
        raise Miss('상태줄 입력에 한도 칸이 없음')
    return {'windows': rows}


CLAUDE_B = '~/.claude-b'


def claude_b():
    """계정 B는 이 계정의 컴퓨터에서 못 잰다. 장부(usage_log.jsonl)에 B가 스스로, 또는 석스님이 적은 마지막 값을 쓴다. 초기화가 지난 값은 버린다."""
    sys.path.insert(0, os.path.join(HUB, 'core/tools'))
    import compute
    cfg, rows = compute.load()
    lr = compute.last_reset(cfg['lanes']['B']['reset'], now())
    r = [x for x in rows if x.get('lane') == 'B' and x.get('type') == 'read' and x['at'] >= iso(lr)]
    if not r:
        raise Miss('초기화 뒤 B가 아직 적지 않음')
    r = max(r, key=lambda x: x['at'])
    return {'how': '공식' if r.get('by') == 'claude /usage' else '계산값', 'at': iso(dt.datetime.fromisoformat(r['at'])),
            'windows': [{'name': '주간', 'left_pct': round(100 - pct(r['used']), 1), 'reset': iso(lr + dt.timedelta(days=7))}]}


# ── 서버 API ─────────────────────────────────────────────
def api():
    """돈으로 센다. 키가 막혔으면 장부에 돈이 남아 보여도 쓸 수 없는 것이다."""
    sys.path.insert(0, os.path.join(HUB, 'core/tools'))
    import claude_api as C
    b, s = C.budget(), C.spent()
    k = json.load(open(os.path.join(HUB, 'core/ops/keyhealth.json'), encoding='utf-8'))
    keys = []
    for i, x in enumerate(b.get('keys') or []):
        h = (k.get('keys') or {}).get(x['env']) or {}
        keys.append({'key': 'AB'[i], 'state': {'ok': '됨', 'blocked': '한도', 'bad': '무효'}.get(h.get('status'), '모름'),
                     'until': h.get('until'), 'used_usd': round(s['AB'[i]], 2)})
    total = float(b['month_usd'])
    return {'how': '계산값', 'usable': any(x['state'] == '됨' for x in keys), 'keys': keys, 'keys_at': k.get('checked_at'),
            'windows': [{'name': '이달 예산', 'left_pct': round(max(0, 100 - s['total'] / total * 100), 1), 'used_usd': round(s['total'], 2),
                         'limit_usd': total, 'reset': iso((now().replace(day=28) + dt.timedelta(days=4)).replace(day=1, hour=0, minute=0, second=0))}]}


# ── 어느 계정의 값인가 ─────────────────────────────────────
def lane(row, hub=None):
    """컴퓨터에서 잰 한 줄이 어느 계정 것인지 → 'a' · 'b' · None(모름). 메일이나 로그인 파일은 보지 않는다(12/29 석스님 "계정이 달라지면 안되나?").
    주간 한도가 다시 차는 때는 계정마다 다르다. 클로드는 정해진 요일과 시각(core/agents/usage.json), 아스트라와 네온은 서버가 계정마다 따로 잰 값(core/ops/ai_usage.json)과 견준다."""
    hub, kind = hub or HUB, {'claude-a': 'claude', 'claude-b': 'claude', 'astra': 'astra', 'astra-b': 'astra', 'neon': 'neon'}.get(row.get('id'))
    end = next((w.get('reset') for w in row.get('windows') or [] if w.get('name') == '주간'), None)
    if not kind or not end:
        return None
    end = dt.datetime.fromisoformat(end).astimezone(KST)
    if kind == 'claude':
        lanes = load(os.path.join(hub, 'core/agents/usage.json')).get('lanes') or {}
        for k in 'AB':
            z = (lanes.get(k) or {}).get('reset') or {}
            if z.get('dow') is not None and z.get('time'):
                h, m = map(int, z['time'].split(':'))
                gap = ((end.weekday() - z['dow']) * 1440 + (end.hour - h) * 60 + end.minute - m) % 10080
                if min(gap, 10080 - gap) <= 30:
                    return k.lower()
        return None
    for r in load(os.path.join(hub, 'core/ops/ai_usage.json')).get('ais') or []:
        if r.get('id') in (kind, kind + '-b'):
            z = next((w.get('reset') for w in r.get('windows') or [] if w.get('name') == '주간'), None)
            if z and abs((dt.datetime.fromisoformat(z) - end).total_seconds()) <= 300:
                return 'b' if r['id'].endswith('-b') else 'a'
    return None


def by_lane(rows, hub=None):
    """(계정에 맞게 이름을 고친 줄, {'claude': 'a'|'b'|None, …}). 어느 계정인지 모르는 값은 A라고 적지 않고 뺀다."""
    out, seen = [], {}
    for r in rows:
        base = r['id'].split('-')[0]
        if not r.get('windows'):
            out.append(r)
            continue
        if r['id'] == 'agy-claude':   # 네온과 한 계정이라 네온의 계정을 따른다(안 쓴 동안에는 다시 차는 때가 비어 있음)
            if any(lane(x, hub) == 'a' for x in rows if x['id'] == 'neon'):
                out.append(r)
            continue
        seen[base] = k = lane(r, hub)
        if k:
            i = 'claude-' + k if base == 'claude' else base + ('-b' if k == 'b' else '')
            out.append({**r, 'id': i, 'name': NAME.get(i, i)})
    return out, seen


READ = {'astra': codex, 'astra-b': lambda: codex('~/.codex-b'), 'neon': neon, 'agy-claude': lambda: neon('agy-claude'), 'claude-a': claude, 'claude-b': claude_b, 'grok': grok, 'api': api}


def load(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def take(old, who, fn):
    """잰 값으로 바꾸거나, 못 재면 앞의 값을 두고 까닭만 더한다."""
    base = {'id': who, 'name': NAME[who], 'how': '공식'}
    try:
        return {**base, 'at': iso(now()), **fn()}
    except Miss as e:
        why = str(e)
    except Exception as e:
        why = f'읽는 중 고장({type(e).__name__})'
    return {**base, **(old or {}), 'miss': {'at': iso(now()), 'why': why}}


def save(p, rows):
    d = {'at': iso(now()), 'ais': rows}
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    tmp = f'{p}.{os.getpid()}'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, p)
    return d


def muse_line(ledger=None):
    """뮤즈가 결과 끝에 스스로 적는 줄: '사용량: 주간 쓴 비율 62% | 다시 차는 때 12/31 07:18 | 본 시각 21:14'. 가장 새것 하나. 모양이 다르면 읽지 않는다."""
    best = None
    for p in sorted(glob.glob(os.path.join(ledger or LEDGER or '-', 'command/muse/outbox/20[0-9]*.md')), key=os.path.basename)[-60:]:
        day = re.match(r'(\d{4})(\d\d)(\d\d)', os.path.basename(p))
        try:
            m = re.findall(r'^사용량: 주간 쓴 비율 (\d+(?:\.\d+)?)% \| 다시 차는 때 (\d\d?)/(\d\d?) (\d\d):(\d\d) \| 본 시각 (\d\d):(\d\d)\s*$', open(p, encoding='utf-8').read(), re.M)
            if not m or not day:
                continue
            used, mo, dd, h, mi, h2, mi2 = m[-1]
            at = dt.datetime(*map(int, day.groups()), int(h2), int(mi2), tzinfo=KST)
            end = dt.datetime(at.year + (int(mo) < at.month), int(mo), int(dd), int(h), int(mi), tzinfo=KST)
            r = {'id': 'muse', 'name': NAME['muse'], 'how': '공식', 'at': iso(at), 'windows': [{'name': '주간', 'left_pct': round(100 - pct(float(used)), 1), 'reset': iso(end)}]}
        except (OSError, ValueError, Miss):
            continue
        if at <= now() + dt.timedelta(minutes=5) and (not best or r['at'] > best['at']):
            best = r
    return best


def merge(files):
    """여러 컴퓨터가 잰 것 가운데 AI마다 가장 새로 잰 줄. 잰 적 없는 줄은 잰 줄에 진다."""
    best = {}
    for p in files:
        for r in load(p).get('ais') or []:
            o = best.get(r['id'])
            if not o or (r.get('at') or '') > (o.get('at') or ''):
                best[r['id']] = r
    return [best[i] for i in NAME if i in best]


def home(p):
    """집 PC 일꾼이 뒤에서 부른다. 재서 PC 폴더에 두고, 값이 바뀌었거나 한 시간이 지났으면 허브에 올린다."""
    sent = load(p + '.sent')
    old = {r['id']: r for r in load(p).get('ais') or []}
    rows = [take(old.get(w), w, READ[w]) for w in ('astra', 'neon', 'agy-claude', 'claude-a')]
    if os.path.isdir(os.path.expanduser(CLAUDE_B)):   # 석스님이 그 자리에 클로드 B로 한 번 로그인해 두시면 둘 다 잰다. 어느 쪽이 어느 계정인지는 by_lane이 가른다
        rows.append(take(old.get('claude-b'), 'claude-b', lambda: claude(CLAUDE_B)))
    d = save(p, rows)
    d = {**d, 'ais': one_each(by_lane(d['ais'])[0])}   # 이 컴퓨터에 어느 계정이 로그인돼 있는지는 바뀔 수 있다
    if value(d) == value(sent) and dt.datetime.fromisoformat(sent['at']) > now() - dt.timedelta(minutes=55):
        return
    sys.path.insert(0, os.path.join(HUB, 'core/home'))
    import tasks
    body = (json.dumps(d, ensure_ascii=False, indent=1) + '\n').encode()
    why = tasks.push_files({'core/ops/ai_usage_pc.json': body}, f'AI 남은 사용량 {now():%m/%d %H:%M}(집 PC)', tries=3)
    if why == 'ok':
        open(p + '.sent', 'wb').write(body)
    print(why)


def one_each(rows):
    """두 자리가 같은 계정이면 한 줄만. 잰 줄이 못 잰 줄을 이긴다."""
    best = {}
    for r in rows:
        if r['id'] not in best or r.get('windows') and not best[r['id']].get('windows'):
            best[r['id']] = r
    return list(best.values())


def value(d):
    return [(r['id'], bool(r.get('miss')), [(w['name'], round(w['left_pct'])) for w in r.get('windows') or []]) for r in d.get('ais') or []]


def main(a):
    def opt(k, d):
        return a[a.index(k) + 1] if k in a else d
    p = opt('--out', OUT)
    old = {r['id']: r for r in load(p).get('ais') or []}
    if a[0] == 'read':
        for who in opt('--who', 'astra,astra-b,neon,agy-claude,claude-b,grok,api').split(','):
            old[who] = take(old.get(who), who, READ[who])
        print(json.dumps(save(p, [old[i] for i in NAME if i in old]), ensure_ascii=False))
    elif a[0] == 'line':
        who = opt('--who', 'claude-a')
        try:
            got = claude_line(json.load(sys.stdin))
        except (Miss, ValueError):
            return   # 첫 답이 오기 전에는 한도 칸이 없다. 고장이 아니므로 앞의 값을 그대로 둔다
        old[who] = {'id': who, 'name': NAME[who], 'how': '공식', 'at': iso(now()), **got}
        save(p, [old[i] for i in NAME if i in old])
        print(' · '.join(f"{w['name']} {w['left_pct']:.0f}% 남음" for w in got['windows']))
    elif a[0] == 'home':
        home(p)
    elif a[0] == 'told':
        p, who = opt('--out', TOLD), opt('--who', '')
        if not p:
            sys.exit('비공개 장부 seoks-ledger 사본이 없어 적지 못했습니다. SEOKS_LEDGER_DIR로 자리를 알려 주세요')
        old = {r['id']: r for r in load(p).get('ais') or []}
        t = lambda v: iso(dt.datetime.fromisoformat(v).replace(tzinfo=KST)) if v else None  # noqa: E731
        name, at = opt('--window', '주간'), t(opt('--seen', '')) or iso(now())
        keep = [w for w in (old.get(who) or {}).get('windows') or [] if w['name'] != name and (old[who].get('at') or '')[:13] == at[:13]]   # 같은 때 본 다른 칸은 둔다
        old[who] = {'id': who, 'name': NAME[who], 'how': '공식', 'at': at,
                    'windows': keep + [{'name': opt('--window', '주간'), 'left_pct': round(100 - pct(float(opt('--used', 'nan'))), 1), 'reset': t(opt('--reset', ''))}]}
        save(p, [old[i] for i in NAME if i in old])
    elif a[0] == 'show':
        for r in merge([x for x in a[1:] if not x.startswith('--')] or [OUT]):
            print(r['name'], r.get('how'), r.get('at'), '; '.join(f"{w['name']} {w['left_pct']}% 초기화 {w['reset']}" for w in r.get('windows') or []), r.get('miss') or '')


if __name__ == '__main__':
    main(sys.argv[1:] or ['show'])
