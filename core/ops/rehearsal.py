"""아침 리허설(마른 실행) — O-hq-12월2일준비(12/1 선생님 16:39 "내일은 문제없게 하자"). 서버 once 작업 rehearsal-1202가 22:30 KST에 돈다.

클로드 판정 없이 코드만: ① 내일 아침 작업표(jobs.json, 03:30~08:45) 순서·켜짐·꼭 필요한 비밀값 있다/없다 ② 키 상태(core/ops/keyhealth.json)
③ GitHub 토큰으로 비공개 news-data 읽기 ④ Codex 로그인·읽기 전용 + 마지막 답 짧은 시험 ⑤ Gemini 모델 목록·짧은 답 ⑥ 수집 원천 응답 코드·마지막 봉 날짜
⑦ core/fresh/ready.py 내일 모드(--dry). 결과는 core/ops/rehearsal-<날짜>.md — 빨간 줄(🔴 대신 '빨강')만 23시대 주문서 실행기가 고친다.
키 값은 어디에도 출력하지 않는다(있다/없다·응답 코드·날짜만). 표준 라이브러리만.

  python3 core/ops/rehearsal.py --date 2026-12-02 --out core/ops/rehearsal-2026-12-02.md
"""
import datetime as dt, json, os, re, subprocess, sys, tempfile, urllib.request, urllib.error
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
KST, ET = ZoneInfo('Asia/Seoul'), ZoneInfo('America/New_York')
A = sys.argv[1:]
NOW = dt.datetime.now(KST)
D = A[A.index('--date') + 1] if '--date' in A else (NOW + dt.timedelta(days=1)).strftime('%Y-%m-%d')
OUT = A[A.index('--out') + 1] if '--out' in A else os.path.join('core', 'ops', f'rehearsal-{D}.md')
DAY = dt.date.fromisoformat(D)
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'}
rows, reds = [], []


def add(part, what, ok, detail, alt=''):
    st = '정상' if ok is True else '빨강' if ok is False else '주의'
    rows.append((part, what, st, detail, alt))
    if ok is False:
        reds.append(f'{part} · {what}: {detail}' + (f' → 대안: {alt}' if alt else ''))


def get(url, headers=None, timeout=25, data=None):
    req = urllib.request.Request(url, headers=dict(UA, **(headers or {})), data=data)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b''
    except Exception as e:
        return type(e).__name__, b''


# ───── ① 내일 아침 작업표 ─────
def cron_hits(expr, d):
    """KST 5칸 cron이 날짜 d에 도는 (시, 분) 목록."""
    def field(s, lo, hi):
        out = set()
        for part in s.split(','):
            step = 1
            if '/' in part:
                part, step = part.split('/'); step = int(step)
            if part == '*':
                a, b = lo, hi
            elif '-' in part:
                a, b = map(int, part.split('-'))
            else:
                a = b = int(part)
            out.update(range(a, b + 1, step))
        return out
    m, h, dom, mon, dow = expr.split()
    dows = {x % 7 for x in field(dow, 0, 7)}
    if d.month not in field(mon, 1, 12):
        return []
    dom_ok, dow_ok = d.day in field(dom, 1, 31), (d.isoweekday() % 7) in dows
    if dom != '*' and dow != '*':
        if not (dom_ok or dow_ok):
            return []
    elif not (dom_ok and dow_ok):
        return []
    return [(hh, mm) for hh in sorted(field(h, 0, 23)) for mm in sorted(field(m, 0, 59))]


def has(n):
    return bool(os.environ.get(n))


def part_jobs():
    js = json.load(open(os.path.join(ROOT, 'core', 'runner', 'jobs.json'), encoding='utf-8'))['jobs']
    slots = []
    for j in js:
        if j.get('where', 'server') != 'server':
            continue
        for c in (j.get('cron') or []):
            for hh, mm in cron_hits(c, DAY):
                if (3, 30) <= (hh, mm) <= (8, 45):
                    slots.append((hh, mm, j))
        if str(j.get('once') or '').startswith(D):
            t = dt.datetime.fromisoformat(j['once'])
            slots.append((t.hour, t.minute, j))
    slots.sort(key=lambda x: (x[0], x[1]))
    order, times, byname = [], {}, {}
    for hh, mm, j in slots:
        n = j['name']
        if n not in times:
            order.append(n); times[n] = []; byname[n] = j
        times[n].append(f'{hh:02d}:{mm:02d}')
    names = os.environ.get('REHEARSAL_ENV_NAMES', '').split(',')
    for n in order:
        j, t = byname[n], times[n]
        off = j.get('enabled') is False
        env = j.get('env') or []
        need = [e for e in env if not (has(e) or has((j.get('env_map') or {}).get(e, '')))]
        known = all(e in names for e in env)
        when = (', '.join(t) if len(t) <= 4 else f'{t[0]}~{t[-1]} {len(t)}번')
        detail = when + (' · 꺼짐' if off else '')
        if need and known and not off:
            add('작업표', n, False, detail + f" · 꼭 필요한 비밀값 없음({', '.join(need)})", '서버 비밀값 파일에 이름 확인(값은 선생님만) — 그 작업은 skip-secret')
        else:
            add('작업표', n, None if off else True, detail + ('' if known or not env else ' · 비밀값은 이 리허설에서 못 봄'))


# ───── ② 키 상태 ─────
def part_keys():
    k = json.load(open(os.path.join(ROOT, 'core', 'ops', 'keyhealth.json'), encoding='utf-8'))
    at = k.get('checked_at', '')
    for n, v in (k.get('keys') or {}).items():
        s = v.get('status')
        if s in ('ok', 'skip'):
            continue
        add('키 상태', n, False, f"{s} ({at[:16]}){' — ' + v['why'][:80] if v.get('why') else ''}",
            '그 키를 쓰는 작업의 대체 원천으로 — GitHub 토큰이면 ready.py가 공개 주소 먼저 읽음, 새 키는 선생님만')
    add('키 상태', 'keyhealth.json', True, f"검사 {at[:16]} · 문제 아닌 키 {sum((v.get('status') in ('ok', 'skip')) for v in (k.get('keys') or {}).values())}개")


# ───── ③ GitHub 토큰 ─────
def part_github():
    tok = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    if not tok:
        add('GitHub', '토큰', False, '없음', '준비표 비공개 news-data 항목은 unknown — 공개 news 주소로 대신')
        return
    c, _ = get('https://api.github.com/repos/hangseokemail-spec/news-data/commits?per_page=1',
               {'Authorization': f'Bearer {tok}', 'Accept': 'application/vnd.github+json'})
    add('GitHub', '비공개 news-data 읽기', c == 200, f'응답 {c}', '실행기 저장소 받기(git)는 되면 그쪽으로 — 준비표는 공개 주소 먼저')


# ───── ④ Codex ─────
def part_codex():
    load = os.path.join(os.environ.get('RUNNER_TMP', tempfile.gettempdir()), 'codex_load')
    ld = open(load).read().strip() if os.path.exists(load) else '없음'
    add('Codex', '인증 불러오기', ld == 'ok', ld, 'nd-codex-login 깨우기로 다시 로그인(선생님 기기 확인 한 번)')
    try:
        v = subprocess.run(['codex', '--version'], capture_output=True, text=True, timeout=30)
        add('Codex', '판', v.returncode == 0, (v.stdout or v.stderr).strip()[:60])
    except Exception as e:
        add('Codex', '판', False, f'codex 실행 못 함 {type(e).__name__}', 'GPT 조사원·레딧·xcheck GPT 빠짐 — Gemini 쪽으로')
        return
    s = subprocess.run(['codex', 'login', 'status'], capture_output=True, text=True, timeout=30)
    txt = s.stdout + s.stderr
    add('Codex', '로그인 상태', s.returncode == 0 and 'logged in' in txt.lower(), f'rc={s.returncode} · ' + ('로그인됨' if 'logged in' in txt.lower() else '로그인 아님'),
        'nd-codex-login 깨우기(선생님 기기 코드 확인)')
    work = tempfile.mkdtemp()
    subprocess.run(['git', 'init', '-q'], cwd=work)
    last = os.path.join(work, 'last.txt')
    t0 = dt.datetime.now()
    try:
        r = subprocess.run(['codex', 'exec', '--skip-git-repo-check', '-s', 'read-only', '--output-last-message', last,
                            'Reply with exactly the single word: OK'], cwd=work, capture_output=True, text=True, timeout=240)
        ans = open(last, encoding='utf-8').read().strip() if os.path.exists(last) else ''
        sec = (dt.datetime.now() - t0).seconds
        tail = [l for l in (r.stdout + r.stderr).splitlines() if 'token' not in l.lower() and 'key' not in l.lower()][-2:]
        add('Codex', '읽기 전용 + 마지막 답', 'OK' in ans.upper(), f'rc={r.returncode} · 답 {ans[:20]!r} · {sec}초' + ('' if 'OK' in ans.upper() else ' · ' + ' / '.join(tail)[:160]),
            'GPT 쪽(조사원·레딧·xcheck)이 빠져도 발행은 그대로 — xcheck는 Gemini 먼저')
    except subprocess.TimeoutExpired:
        add('Codex', '읽기 전용 + 마지막 답', False, '240초 넘음', 'GPT 쪽 빠져도 발행 그대로 — xcheck는 Gemini 먼저')


# ───── ⑤ Gemini ─────
def part_gemini():
    for n in ('GEMINI_API_KEY', 'GEMINI_RESEARCH_KEY'):
        key = os.environ.get(n)
        if not key:
            add('Gemini', n, None, '이 리허설에 없음')
            continue
        c, b = get(f'https://generativelanguage.googleapis.com/v1beta/models?pageSize=200&key={key}')
        names = []
        if c == 200:
            names = [m['name'].split('/', 1)[1] for m in json.loads(b).get('models', []) if 'generateContent' in (m.get('supportedGenerationMethods') or [])]
        add('Gemini', f'{n} 모델 목록', c == 200, f'응답 {c} · 모델 {len(names)}개', '다른 Gemini 키로(GEMINI_API_KEY ↔ GEMINI_RESEARCH_KEY)')
        fl = sorted([x for x in names if 'flash' in x and 'lite' not in x and not any(w in x for w in ('image', 'tts', 'audio', 'live'))], reverse=True)[:1]
        if fl:
            body = json.dumps({'contents': [{'parts': [{'text': 'Reply with exactly: OK'}]}], 'generationConfig': {'maxOutputTokens': 20}}).encode()
            c2, b2 = get(f'https://generativelanguage.googleapis.com/v1beta/models/{fl[0]}:generateContent?key={key}',
                         {'Content-Type': 'application/json'}, data=body, timeout=60)
            add('Gemini', f'{n} 짧은 답({fl[0]})', c2 == 200, f'응답 {c2}', '한도면 다른 키·다음 모델')


# ───── ⑤-2 텔레그램 중계 ─────
def part_notify():
    import shutil
    exe = shutil.which('seoks-notify') or ('/usr/local/bin/seoks-notify' if os.path.exists('/usr/local/bin/seoks-notify') else None)
    add('텔레그램', 'seoks-notify', bool(exe and os.access(exe, os.X_OK)), exe or '없음', '07:20 아침 요약은 hq 즉시 편지 예비 길(앱 알림, 08:45 뒤)')
    env = '/home/seoks-agent/.claude/channels/telegram/.env'
    ok = os.access(env, os.R_OK)
    add('텔레그램', '봇 토큰 파일 읽기(실행기 사용자)', ok, '읽힘' if ok else '못 읽음(12/1 17:20 PermissionError와 같음)',
        '서버 한 번: setfacl -m u:seoks:x(폴더 넷)·u:seoks:r(.env) — core/notify/README.md. 그 전엔 hq 즉시 편지 예비 길')


# ───── ⑥ 수집 원천 ─────
def last_kr_day(d):
    x = d - dt.timedelta(days=1)
    while x.weekday() >= 5:
        x -= dt.timedelta(days=1)
    return x


def part_sources():
    cal = json.load(open(os.path.join(ROOT, 'core', 'calendar.json'), encoding='utf-8'))['us']
    closed = cal.get('closed') or {}
    u = DAY - dt.timedelta(days=1)
    while u.weekday() >= 5 or u.isoformat() in closed:
        u -= dt.timedelta(days=1)
    today_us = NOW.astimezone(ET).date()
    # 리허설은 전날 밤이라 '지금 있어야 할' 미국 봉은 지금 미국 날짜 직전 개장일(장중이면 오늘 봉이 생기기도 함)
    want_us = today_us - dt.timedelta(days=1)
    while want_us.weekday() >= 5 or want_us.isoformat() in closed:
        want_us -= dt.timedelta(days=1)
    kr_want = NOW.date() if NOW.hour >= 16 and NOW.weekday() < 5 else last_kr_day(NOW.date())
    for sym, lab, kind in (('^GSPC', 'S&P 500', 'us'), ('^VIX', 'VIX', 'us'), ('^TNX', '10년물(^TNX)', 'us'),
                           ('^KS11', '코스피', 'kr'), ('^KQ11', '코스닥', 'kr'), ('KRW=X', '원/달러', 'fx'),
                           ('CL=F', 'WTI', 'fx'), ('GC=F', '금', 'fx'), ('BTC-USD', '비트코인', 'fx')):
        c, b = get(f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(sym)}?range=10d&interval=1d')
        if c != 200:
            add('원천', f'야후 {lab}', False, f'응답 {c}', '공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기')
            continue
        try:
            r = json.loads(b)['chart']['result'][0]
            tz = ZoneInfo(r['meta'].get('exchangeTimezoneName') or 'UTC')
            ts = [t for t, cl in zip(r['timestamp'], r['indicators']['quote'][0]['close']) if cl is not None]
            last = dt.datetime.fromtimestamp(ts[-1], tz).date()
        except Exception as e:
            add('원천', f'야후 {lab}', False, f'모양 다름 {type(e).__name__}', '대체 원천으로')
            continue
        if kind == 'kr':
            ok = last >= kr_want
            add('원천', f'야후 {lab}', ok, f'응답 200 · 마지막 봉 {last} (있어야 할 날 {kr_want})',
                '12/1 사고와 같은 꼴 — Paper collect_markets.py가 날짜 검사로 버리고 풍향계·한투 값으로(주문 ①)')
        elif kind == 'us':
            ok = last >= want_us
            add('원천', f'야후 {lab}', ok if ok else None, f'응답 200 · 마지막 봉 {last} (지금 기대 {want_us}, 내일 판은 {u})')
        else:
            add('원천', f'야후 {lab}', True, f'응답 200 · 마지막 봉 {last}')
    c, b = get('https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10')
    last = (b.decode(errors='ignore').strip().splitlines() or [''])[-1].split(',')[0] if c == 200 else ''
    add('원천', 'FRED 10년물 CSV', c == 200, f'응답 {c} · 마지막 {last}', '^TNX 값 + 실제 관측일 표기(주문 ③)')
    fk = os.environ.get('FRED_KEY')
    if fk:
        c, _ = get(f'https://api.stlouisfed.org/fred/series/observations?series_id=DGS10&api_key={fk}&file_type=json&limit=1&sort_order=desc')
        add('원천', 'FRED API(키)', c == 200, f'응답 {c}', 'CSV 길로')
    c, b = get('https://production.dataviz.cnn.io/index/fearandgreed/graphdata/', {'Referer': 'https://edition.cnn.com/', 'Origin': 'https://edition.cnn.com'})
    fg = ''
    if c == 200:
        try:
            x = json.loads(b)['fear_and_greed']
            fg = f"값 {round(x['score'])} · {str(x.get('timestamp'))[:16]}"
        except Exception:
            fg = '모양 다름'
    add('원천', 'CNN 공포·탐욕', c == 200, f'응답 {c} · {fg}', '06:25까지 그날 값이 없으면 전날 값(날짜 표기)으로 굳힘(주문 ④)')
    c, b = get('https://m.stock.naver.com/api/index/KOSPI/basic')
    nv = ''
    if c == 200:
        try:
            x = json.loads(b); nv = f"{x.get('closePrice')} · {str(x.get('localTradedAt'))[:10]}"
        except Exception:
            nv = '모양 다름'
    add('원천', '네이버 코스피', c == 200, f'응답 {c} · {nv}', '한투·토스(core/toss/read.py)')
    for url, lab in (('https://finviz.com/', 'Finviz'), ('https://seoks.app/', 'seoks.app'), ('https://seoks.app/news/', 'seoks.app/news'),
                     ('https://www.reddit.com/r/stocks/.json?limit=1', '레딧 공개 JSON')):
        c, _ = get(url)
        add('원천', lab, c == 200 if lab != '레딧 공개 JSON' else (True if c == 200 else None), f'응답 {c}',
            '' if lab != 'Finviz' else 'Finviz 막히면 Paper는 야후·공동 시세 풀로')


# ───── ⑦ 준비표 내일 모드 ─────
def part_ready():
    try:
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'core', 'fresh', 'ready.py'), '--date', D, '--dry'],
                           cwd=ROOT, capture_output=True, text=True, timeout=240)
    except subprocess.TimeoutExpired:
        add('준비표', 'ready.py --dry', False, '240초 넘음', '04:50 첫 회차 전 지휘 본부가 고침')
        return ''
    out = r.stdout.strip()
    add('준비표', f'ready.py --date {D} --dry', r.returncode == 0, f'rc={r.returncode}' + ('' if r.returncode == 0 else ' · ' + r.stderr.strip().splitlines()[-1][:160] if r.stderr.strip() else ''),
        '04:50 첫 회차 전 고침 — 안 되면 Paper·Bridge는 판 머리 날짜로 직접 확인')
    bad = [l for l in out.splitlines() if l.startswith('bad') and ('읽기 실패' in l or 'Error' in l)]
    for l in bad:
        add('준비표', '읽기 실패 줄', False, l[:200], '그 항목의 읽는 주소를 고침(아침엔 missing이 정상 — 읽기 실패만 빨강)')
    return out


def main():
    ready_out = ''
    for f in (part_jobs, part_keys, part_github, part_codex, part_gemini, part_notify, part_sources):
        try:
            f()
        except Exception as e:
            add('리허설', f.__name__, False, f'스크립트 오류 {type(e).__name__}: {str(e)[:120]}', '주문서 실행기가 rehearsal.py를 고쳐 kick으로 다시')
    try:
        ready_out = part_ready()
    except Exception as e:
        add('리허설', 'part_ready', False, f'스크립트 오류 {type(e).__name__}', '')
    L = [f'# 아침 리허설(마른 실행) — {D} 아침 대비 · {NOW.strftime("%Y-%m-%d %H:%M")} KST 서버', '',
         'O-hq-12월2일준비. 클로드 판정 없이 코드만 — 키 값은 없음(있다/없다·응답 코드·날짜만). 빨간 줄은 23시대 주문서 실행기가 고치거나 대체 길을 켬(편지 core/signal/hq/inbox/20261201-2235-리허설-확인.md).', '',
         f'## 한 줄 결론', f'- 빨강 {len(reds)} · 주의 {sum(r[2] == "주의" for r in rows)} · 정상 {sum(r[2] == "정상" for r in rows)}', '']
    if reds:
        L += ['## 빨간 줄(고칠 것)'] + [f'- {x}' for x in reds] + ['']
    L += ['## 전체', '| 묶음 | 항목 | 상태 | 내용 | 대안 |', '|---|---|---|---|---|']
    L += [f'| {a} | {b} | {c} | {d.replace("|", "/")} | {e.replace("|", "/")} |' for a, b, c, d, e in rows]
    L += ['', f'## ready.py --date {D} --dry 출력(전날 밤이라 missing은 정상)', '```', ready_out[:6000], '```', '']
    os.makedirs(os.path.dirname(os.path.join(ROOT, OUT)), exist_ok=True)
    open(os.path.join(ROOT, OUT), 'w', encoding='utf-8').write('\n'.join(L))
    print(f'리허설 {D}: 빨강 {len(reds)} · 행 {len(rows)} → {OUT}')


if __name__ == '__main__':
    main()
