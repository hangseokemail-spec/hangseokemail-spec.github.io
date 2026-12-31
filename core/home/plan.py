#!/usr/bin/env python3
"""어느 작업을 켜진 PC가 먼저 맡나 — 작업마다 한 줄 판정(12/25 석스님 11:07 "서버보다 이 자체 컴과 노트북이 더 좋으니까 켜져 있을때는 그걸 최대한 먼저 활용해").

기본값은 'PC 먼저'다. 아래 이유가 하나라도 있으면 서버에 남고, 그 이유를 한 줄로 적는다.
  · 작업표에 home_first: false(+home_why)나 stay_server(이유 글)가 있음
  · 배포·감시처럼 서버 한 곳이 맡기로 한 것(NEVER)
  · 30분보다 자주 도는 가벼운 감시 — 회차마다 커밋 세 번·최대 100초 늦어짐. 그보다 드문 가벼운 작업은 PC 먼저(12/25 11:27 석스님)
  · AI 답을 기다리는 작업(Claude 키) — 옮겨도 빨라지지 않음
  · 서버 디스크에만 있는 자료(시세·지표 풀, $RUNNER_ROOT·/srv)를 읽음 — 코드가 부르는 모듈을 따라가 찾음
  · 아침 발행 순서(server.morning.order)에 든 것 — 순서를 서버 한 곳에서 지킴. home_first: true면 PC
비공개(private): 비공개 장부(seoks-ledger)를 받거나 비밀값(env)을 쓰는 작업 — 공개 자료만 맡는 PC(학교 PC·이름 모르는 PC)는 잡지 않는다.

  python3 core/home/plan.py write     # core/home/plan.json 다시 씀(작업표가 바뀌면)
  python3 core/home/plan.py show      # 서버에 남는 작업과 이유
판정 함수는 서버 runner.py·PC runjobs.py가 함께 쓴다(take).
"""
import datetime as dt, json, os, re, sys

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLAN = os.path.join(HUB, 'core', 'home', 'plan.json')
NEVER = {'deploy-site': '배포는 Actions·서버·집 배포 바퀴(core/home/deploy.py)가 따로 맡음',
         'runner-log': '서버 실행기 자체 기록을 올림', 'log-tail': '서버 실행기 자체 기록을 올림', 'seat-lag': '서버 자리 밀림을 잼',
         'fresh-map': '서버 상태 폴더의 노선도 상태(health.json)를 씀', 'signal-watch': '서버 장부로 편지 깨움 중복을 막음',
         'watchdog': '서버 자체 감시', 'key-health': '서버 키 점검', 'gh-secret-put': '서버 키를 Actions로 옮김'}
HOLD = {n: '두 컴퓨터가 함께 보는 잠금(서버 이어받기 선점, 12/25)이 26일 07:20 회의를 한 번 넘길 때까지 서버 — 회의가 두 번 열리거나 저장이 부딪치지 않게(추천 포트 스레드)'
        for n in ('wealth-ports-weekly', 'wealth-ports-council', 'wealth-ports-daily')}
AI_KEYS = ('ANTHROPIC_API_KEY', 'ANTHROPIC_API_KEY_B')
PRIVATE_REPOS = {'seoks-ledger'}
ROOT_PAT = re.compile(r'RUNNER_ROOT|SEOKS_DATA_DIR|/srv/|\bledger\.root\(|^\s*(?:import ledger|from ledger import|import numfill|from numfill import)', re.M)
CMD_PY = re.compile(r'(?:^|[\s"\'/])((?:core|tools|scripts|pipeline|engine|ta|src)/[\w./-]+\.py)')
IMP = re.compile(r'^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w., ]+))', re.M)


def _mods(path, seen, depth=0):
    """이 파일과 같은 폴더·core/data·core/* 에서 부르는 모듈을 따라감(허브 안 파일만, 5단계까지)."""
    if path in seen or depth > 5 or not os.path.exists(path):
        return
    seen.add(path)
    try:
        src = open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return
    here = os.path.dirname(path)
    names = set()
    for a, b in IMP.findall(src):
        for n in (a or b).split(','):
            n = n.strip().split(' as ')[0].strip()
            if n:
                names.add(n.split('.')[0])
                names.add(n.replace('.', '/'))
    for n in names:
        for base in (here, os.path.join(HUB, 'core', 'data'), os.path.join(HUB, 'core')):
            for cand in (os.path.join(base, n + '.py'), os.path.join(base, n, '__init__.py')):
                if os.path.exists(cand):
                    _mods(cand, seen, depth + 1)


POOL_LIBS = {'core/data/ledger.py', 'core/data/prices.py', 'core/data/numfill.py'}
LEDGER_PAT = re.compile(r'seoks-ledger|\bLEDGER(?:_DIR)?\b|SEOKS_LEDGER|repos/all/')
STATE_PAT = re.compile(r'RUNNER_ROOT|SEOKS_DATA_DIR|/srv/')
WRITE_PAT = re.compile(r'\b(?:put_series|put_events|put_calendar|write_bars)\(')
LEDGER_WRITE = re.compile(r'\b(?:put_series|put_events|put_calendar|put_cards)\(')   # 서버 장부에 씀(소화 카드 포함)
HUB_PY = re.compile(r'(?:RUNNER_HUB|/hub)[}"]*/(core/[\w./-]+\.py)')


SUB_STATE = re.compile(r"""['"/](state|repos|radar-data|share|cache|tmp)['"/]""")


def state_lines(src):
    """RUNNER_ROOT·/srv 를 쓰는 줄 가운데 data/ 밖(state·repos·share 등)을 가리키는 첫 하위 폴더 — 없으면 ''(풀 data/만 읽음)."""
    for line in src.splitlines():
        if STATE_PAT.search(line):
            m = SUB_STATE.search(line)
            if m:
                return m.group(1)
    return ''


def reads_root(job):
    """서버 디스크 자료를 쓰는가 — (참/거짓, 걸린 파일, 'pool'|'state'|'write').
    pool: 시세·지표 풀(ledger.root·prices.pool_dir)을 읽기만 함 → 풀을 받은 PC가 맡을 수 있음(pool_sync.py).
    state: 실행기 상태 폴더·/srv 경로를 직접 봄 · write: 풀에 씀 → 서버 한 곳."""
    txt = ' '.join(job.get('cmd', [])) + ' ' + (job.get('skip_if') or '')
    if STATE_PAT.search(txt):
        st = state_lines(txt)
        if st or not re.search(r'(RUNNER_ROOT|/srv/seoks)/data\b', txt):
            return True, '명령' + (f': {st}' if st else ''), 'state'
    if job.get('repo', 'hangseokemail-spec.github.io') != 'hangseokemail-spec.github.io':
        # 12/26: 다른 저장소가 기본인 작업도 허브 코드를 부름($RUNNER_HUB/…·$RUNNER_TMP/hub/…). 그 파일이 서버 장부·풀에 쓰면 서버 한 곳
        # (12/25 19:16 digest-sync가 집 PC에서 돌아 소화 카드 11장이 서버 카드 장부에 안 들어감)
        for p in HUB_PY.findall(txt):
            try:
                src = open(os.path.join(HUB, p), encoding='utf-8', errors='replace').read()
            except OSError:
                continue
            if LEDGER_WRITE.search(src):
                return True, p, 'write'
        return (True, 'cmd', 'pool') if ROOT_PAT.search(txt) else (False, '', '')
    seen = set()
    for p in CMD_PY.findall(txt):
        _mods(os.path.join(HUB, p), seen)
    hit, kind = '', ''
    for p in sorted(seen):
        rel = os.path.relpath(p, HUB)
        if rel in POOL_LIBS:
            continue
        try:
            src = open(p, encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        st = state_lines(src)
        if st:
            return True, f'{rel}: {st}', 'state'
        if WRITE_PAT.search(src):
            hit, kind = rel, 'write'
        elif ROOT_PAT.search(src) and not kind:
            hit, kind = rel, 'pool'
    if not kind and any(os.path.relpath(p, HUB) in POOL_LIBS for p in seen):
        hit, kind = 'core/data', 'pool'
    return (True, hit, kind) if kind else (False, '', '')


def reads_ledger(job):
    """따로 받지 않은 비공개 장부를 읽는가(명령·따라간 모듈에 장부 자리) — 참이면 PC는 장부 사본을 받아야만 돌림(runjobs.ledger_ro, 못 받으면 서버로)."""
    if any(c.get('repo') == 'seoks-ledger' for c in job.get('checkouts', [])) or job.get('repo') == 'seoks-ledger':
        return False
    txt = ' '.join(job.get('cmd', []))
    if LEDGER_PAT.search(txt):
        return True
    seen = set()
    for p in CMD_PY.findall(txt):
        _mods(os.path.join(HUB, p), seen)
    for p in seen:
        try:
            if LEDGER_PAT.search(open(p, encoding='utf-8', errors='replace').read()):
                return True
        except OSError:
            pass
    return False


def private(job):
    reps = {job.get('repo', '')} | {c.get('repo', '') for c in job.get('checkouts', [])}
    return bool(job.get('private') or job.get('env') or job.get('env_opt') or reps & PRIVATE_REPOS)


def busy(job):
    """30분보다 자주 도나 — 정시 칸이 하루 48번 넘거나, 빠른 감시(fast_watch)거나, min_gap_min < 30인 watch."""
    if job.get('fast_watch'):
        return True
    n = 0
    for c in job.get('cron') or []:
        f = c.split()
        if len(f) < 5:
            continue
        cnt = lambda x, top: (top // int(x.split('/')[1]) if '/' in x else len(x.split(',')) if x != '*' else top)
        try:
            n = max(n, cnt(f[0], 60) * (cnt(f[1], 24) if '-' not in f[1] else int(f[1].split('-')[1]) - int(f[1].split('-')[0].split('/')[0]) + 1))
        except ValueError:
            n = max(n, 48)
    if n > 48:
        return True
    return bool(job.get('watch')) and (job.get('min_gap_min') or 0) < 30 and not job.get('cron')


def explicit_light(job):
    return job.get('home_first') is True


def decide(job, morning=()):
    """(PC 먼저인가, 서버에 남는 이유 또는 '')."""
    n = job['name']
    if job.get('enabled') is False:
        return False, '꺼진 작업'
    if n in NEVER:
        return False, NEVER[n]
    if n in HOLD:
        return False, HOLD[n]
    if job.get('stay_server'):
        return False, str(job['stay_server'])
    if 'seoks-drive' in ' '.join([*(job.get('cmd') or []), str(job.get('where_why') or '')]):   # 12/30 결과 그림 정리가 집 PC로 넘어가 40분 매달림
        return False, '드라이브 연결(rclone seoks-drive:)이 서버에만 있음'
    if job.get('home_first') is False:
        return False, job.get('home_why') or '작업표에서 서버로 정함'
    explicit = job.get('home_first') is True
    rr, where, kind = reads_root(job)
    if rr and kind == 'state':
        return False, f'서버 실행기 상태 폴더·/srv 경로를 직접 봄({where})'
    if rr and kind == 'write':
        return False, f'시세·지표 풀에 씀({where}) — 풀의 원본은 서버 한 곳'
    if explicit:
        return True, ''
    if n in morning:
        return False, '아침 발행 순서(server.morning.order)는 서버 한 곳에서 지킴'
    if set(job.get('env') or []) & set(AI_KEYS) and not job.get('heavy'):
        return False, 'AI 답을 기다리는 작업 — Claude 키·원문이 서버에 있고 계산은 몇 초라 옮겨도 빨라지지 않음'
    # (12/25 13:4x) 가벼운 작업도 PC 먼저 — 넘김 표시·선점·끝 표시를 main이 아닌 기계 갈래 home-run으로 옮겨 main 커밋 몰림이 없어짐
    if (job.get('mem_mb') or 0) < 100 and not job.get('heavy') and busy(job):
        return False, '30분보다 자주 도는 가벼운 감시 — PC에 넘기면 회차마다 최대 100초 늦어짐이 일보다 큼'
    if job.get('workflow') and not job.get('cmd'):
        return False, 'Actions 작업'
    return True, ''


def build(jobs_path=None):
    d = json.load(open(jobs_path or os.path.join(HUB, 'core', 'runner', 'jobs.json'), encoding='utf-8'))
    morning = set((d.get('server', {}).get('morning') or {}).get('order') or [])
    out = {}
    for j in d['jobs']:
        h, why = decide(j, morning)
        rr, _, kind = reads_root(j) if h else (False, '', '')
        led = h and reads_ledger(j)
        out[j['name']] = {'pc': h, 'why': why, 'private': private(j) or kind == 'pool' or led, **({'pool': True} if kind == 'pool' else {}), **({'ledger': True} if led else {})}
    return {'_설명': 'core/home/plan.py가 쓴 판정 — pc 참이면 켜진 PC가 먼저, 거짓이면 why가 서버에 남는 이유. private 참이면 공개 자료 전용 PC(학교 PC 등)는 안 잡음',
            'at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes'),
            'n_pc': sum(v['pc'] for v in out.values()), 'n_server': sum(not v['pc'] for v in out.values()), 'jobs': out}


def load():
    try:
        return json.load(open(PLAN, encoding='utf-8')).get('jobs') or {}
    except (OSError, ValueError):
        return {}


def dev_cfg(cfg, me):
    """이 PC의 설정: devices[me] 위에 기본값. 이름이 없는 PC는 공개 자료 전용·2순위(실수로 비공개를 잡지 않게)."""
    d = dict((cfg.get('devices') or {}).get(me) or {})
    known = me in (cfg.get('devices') or {})
    d.setdefault('rank', 2)
    d.setdefault('public_only', not known)
    d.setdefault('ac_only', not known)
    return d


def take(job, plan, dev, secret_names):
    """이 PC가 이 작업을 잡아도 되나 — (참/거짓, 이유)."""
    p = plan.get(job['name']) or {}
    if not (p.get('pc') or job.get('home_first') is True):
        return False, p.get('why') or '서버 작업'
    if dev.get('public_only') and p.get('private', private(job)):
        return False, '비공개 자료·키를 쓰는 작업 — 공개 자료 전용 PC는 안 잡음'
    if p.get('pool') and not dev.get('pool_ok'):
        return False, '자료 풀을 읽는 작업 — 이 PC의 풀 사본이 없거나 30분 넘게 묵음(pool_sync.py)'
    miss = [k for k in job.get('env') or [] if k not in secret_names]
    if miss:
        return False, '이 PC에 없는 비밀값 ' + ', '.join(miss)
    return True, ''


if __name__ == '__main__':
    a = sys.argv[1:2] or ['show']
    b = build()
    if a == ['write']:
        old = load()
        json.dump(b, open(PLAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('PC 먼저', b['n_pc'], '· 서버', b['n_server'], '· 바뀐 작업', sum(1 for k, v in b['jobs'].items() if (old.get(k) or {}).get('pc') != v['pc']))
    else:
        from collections import Counter
        c = Counter(v['why'].split('(')[0] for v in b['jobs'].values() if not v['pc'])
        print('PC 먼저', b['n_pc'], '· 서버', b['n_server'])
        for k, v in c.most_common():
            print(f'  {v:3d}  {k}')
        print('PC 먼저 작업:', ', '.join(k for k, v in b['jobs'].items() if v['pc']))
