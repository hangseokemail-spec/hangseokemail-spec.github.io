"""GPT·제미나이·Claude(D줄) 일감 통로(서버 작업 agent-tasks — 선생님 2026-12-07 20:17 "gemini, gpt 다 연산력이 남아. 동시에 시킬 수 있는 것들은 시켜서 빠르게").

req/<id>.json 마다 out/ 에 결과가 없는 쪽(gpt·gemini·claude)을 돌려 out/<id>.<gpt|gemini|claude>.<json|md> 에 쓴다.
  req 모양: {"id": "20261208-gem-events", "to": "gpt"|"gemini"|"claude"|"grok"|"muse"|"both"|["gemini","claude"], "title": "...", "prompt": "...",
            "want": "json"|"md", "not_before": "2026-12-08T06:20+09:00"(선택), "timeout_min": 20(선택)}
  제미나이 줄: "model": "neon"|"carbon"|"hydrogen"|"orchestrator"|"gemini-4-…"(선택 — 없으면 kind로 models.json 기본값), "effort": "low"|"medium"|"high"|"xhigh"(선택),
            "kind": "summary"|"code"|"web"|"research"…(선택), "api_fallback": false(선택 — CLI가 안 돼도 API로 안 넘김, 모델 시험용)
  배치표: "job": "code_review"|"digest_classify"|…(core/agents/routing.json) — to가 없거나 "auto"면 배치표가 to·model을 정한다(약 1/3은 후보 alt,
            결과·장부에 job·slot·seat). claude_api 자리는 to "api"(서버 Claude API, core/tools/claude_api.py — 칸 bucket은 job으로).
  D줄(to: claude)만: "model": "opus"|"sonnet"|"claude-…"(선택, 기본 Opus high), "effort": "low"|"medium"|"high"(선택),
            "files": ["허브 기준 상대 경로", …](선택 — 읽기 전용 사본 폴더에 복사·짧으면 본문도 붙임), "fallback": false(선택 — 제미나이로 안 넘김)
- Gemini = agy CLI 먼저(모델은 req model > kind 기본값 core/agents/tasks/models.json — 12/9 석스님 '제미나이 4 계열을 일마다'), 안 되면 API + google_search. GPT = Codex CLI 읽기 전용 + 웹 검색 + 마지막 답.
  Claude = agy --model claude-…(Antigravity 구독 안 Claude, 12/9 B), 읽기 전용 사본 폴더 — 저장소에 쓰거나 커밋하지 않는다.
- 쪽마다 줄 하나씩 동시에 돌리고, 한 건이 끝날 때마다 그 자리에서 결과(out/)만 커밋·푸시한다(서버 실행기 안에서만).
- not_before 가 아직이면 건너뜀(다음 실행 — 감시·once·kick — 에서 줍는다).
- 실패하면 out/<id>.<쪽>.err.json 에 남기고 다음 실행에서 한 번 더(최대 MAX_TRY번). 성공 결과가 있으면 다시 돌리지 않는다.
- 중복 막기(owner.py, 12/9 석스님 15:03): req에 "job"과 "key"(대상 — 카드 원천 id·리포트 파일·티커+분기)가 있으면 돌리기 전에
  owner.take(job, key) — 이미 끝났거나·남이 잡았거나·배치표 주인이 아니면 돌리지 않고 err.json에 'skip:중복'(다시 안 돌림).
  끝나면 owner.done(장부 core/ops/done/<job>.jsonl), 실패면 선점만 푼다. 배치표 자리도 key로 고른다(주인 판정과 같게).
  쪽이 둘 이상인 교차 일감은 일부러 겹치는 것이라 막지 않는다. "redo": true면 끝난 것도 다시.
  python3 core/agents/tasks/run.py          할 일 모두 돌림
  python3 core/agents/tasks/run.py --check  할 일이 없으면 0, 있으면 1(실행기 skip_if)
  python3 core/agents/tasks/run.py --council <seoks-ledger> [--check]  자산관리사 협의체 제미나이 자리(비공개 줄, council.py)
표준 라이브러리만. 키 값은 출력하지 않는다(환경 변수 이름만).
"""
import datetime as dt, functools, glob, json, os, re, shutil, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'core', 'tools'))  # routing.py(배치표)·claude_api.py
REQ, OUT = os.path.join(HERE, 'req'), os.path.join(HERE, 'out')
KST = dt.timezone(dt.timedelta(hours=9))
GEM_BASE = 'https://generativelanguage.googleapis.com/v1beta'
BUDGET_S = int(os.environ.get('AGENT_TASKS_BUDGET_S', str(36 * 60)))  # 실행기 한도 40분보다 조금 짧게
START_S = int(os.environ.get('AGENT_TASKS_START_S', '0'))  # 이만큼 지나면 새 일감을 시작하지 않고 다음 회차로(하던 것은 끝까지, 0이면 끔) — 12/22 큰 자리 오래 쥐기 막기
LATER = []  # 다음 회차로 넘긴 일감
MAX_TRY = 2
T0 = time.time()
GIT_LOCK = threading.Lock()

RULES = """

[공통 규칙 — 반드시 지킬 것]
- 한국어로 쓴다(고유명사·지표 이름은 원어 병기 가능).
- 사실마다 출처를 단다: 출처 이름·발표/기사 날짜·주소(URL). 출처를 못 찾은 내용은 쓰지 않거나 [추정]이라 밝힌다.
- 추정·전망·해석은 [추정] 표시. 숫자는 출처에 있는 그대로 옮긴다.
- 특정 종목의 매수·매도를 권하지 않는다.
- 석스님(의뢰인)의 보유 종목·비중은 언급하거나 추측하지 않는다.
- 시각은 미국 일정이면 미국 동부 시각과 함께 한국 시각(KST)도 적는다."""
RULES_JSON = '\n- 마지막 답으로 JSON 하나만 출력한다(설명·코드 울타리 없이). 항목마다 출처 칸을 채운다.'
RULES_MD = '\n- 마크다운으로 쓰고, 맨 끝에 "## 출처" 목록(이름·날짜·주소)을 둔다.'


def now():
    return dt.datetime.now(KST)


def left():
    return BUDGET_S - (time.time() - T0)


def parse_time(s):
    t = dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
    return t if t.tzinfo else t.replace(tzinfo=KST)


def jfrom(text):
    """답에서 JSON 하나를 꺼낸다(코드 울타리·앞뒤 설명이 있어도)."""
    t = re.sub(r'```(?:json)?', '', text or '').strip()
    try:
        return json.loads(t)
    except Exception:
        pass
    dec = json.JSONDecoder()
    for i, ch in enumerate(t):
        if ch in '{[':
            try:
                return dec.raw_decode(t[i:])[0]
            except Exception:
                continue
    return None


RULES_POLISH = """

[공통 규칙 — 윤문 일감(rules: polish)]
- 한국어로 쓴다. 웹 검색은 하지 않는다 — 받은 문장만 다듬는다.
- 사실·숫자·자리표(⟦…⟧·{{n…}})·주장의 세기를 바꾸지 않고, 원문에 없는 정보를 더하지 않는다.
- 특정 종목의 매수·매도를 권하지 않는다. 석스님의 보유 종목·비중은 언급하거나 추측하지 않는다.
- 마지막 답으로 JSON 하나만 출력한다(설명·코드 울타리 없이)."""


RULES_REVIEW = """

[공통 규칙 — 검토 일감(rules: review, 두 번째 시각)]
- 한국어로 쓴다. 웹 검색은 사실·숫자 검증(kind: fact)이 필요할 때만 하고, 찾은 근거는 출처 이름·날짜·주소를 적는다.
- 고칠 점만 구체적으로. 확신이 낮으면 confidence를 낮게 적는다. 최종 판단은 의뢰한 쪽(클로드)이 한다.
- 특정 종목의 매수·매도를 권하지 않는다. 석스님의 보유 종목·비중은 언급하거나 추측하지 않는다.
- 마지막 답으로 JSON 하나만 출력한다(설명·코드 울타리 없이)."""


RULES_WORK = """

[공통 규칙 — 작업 일감(rules: work — 초안·정리·코드 검토)]
- 한국어로 쓴다. 받은 자료(지시문·함께 준 파일) 안에서 일하고, 자료에 없는 사실은 쓰지 않거나 [추정]이라 밝힌다.
- 특정 종목의 매수·매도를 권하지 않는다. 석스님의 보유 종목·비중은 언급하거나 추측하지 않는다."""


def say_guide():
    """말투 기준(core/polish/plain.py, 12/23 석스님 "첨부터 이렇게 안쓰면 되는데") — 못 읽으면 빈 글."""
    try:
        import importlib.util
        sp = importlib.util.spec_from_file_location('seoks_plain', os.path.join(ROOT, 'core', 'polish', 'plain.py'))
        m = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(m)
        return '\n\n' + m.guide()
    except Exception:  # noqa: BLE001
        return ''


def full_prompt(req, extra=''):
    """일감 지시문 + (extra: D줄이 붙이는 파일 본문) + 말투 기준 + 공통 규칙 — 규칙이 맨 끝에 오게."""
    want = req.get('want', 'json')
    body = req['prompt'].rstrip() + (('\n\n' + extra.strip()) if extra else '')
    if req.get('rules') != 'review':
        body += say_guide()
    if req.get('rules') == 'review':  # 두 번째 시각(2026-12-08 석스님) — core/tools/second_opinion.py
        return body + RULES_REVIEW
    if req.get('rules') == 'polish':  # 석스 브리프 윤문(2026-12-08 석스님) — 조사 규칙(출처 칸 채우기) 대신
        return body + RULES_POLISH
    if req.get('rules') == 'work':  # 초안·정리·코드 검토(웹 출처 규칙 없이 — 주로 D줄, 12/9 B)
        return body + RULES_WORK + ('\n- 마지막 답으로 JSON 하나만 출력한다(설명·코드 울타리 없이).' if want == 'json' else '\n- 마크다운으로 쓴다.')
    return body + RULES + (RULES_JSON if want == 'json' else RULES_MD)


# ───────────── GPT (Codex CLI) ─────────────
sys.path.insert(0, os.path.join(ROOT, 'core', 'tools'))
import seoks_codex as SC  # noqa: E402 — 12/13 GPT 작성 난이도별 모델 자동 선택(codex exec 대신)


def gpt_task(req):
    """req "gpt_task"(deep·code·analysis·simple·default) > 지시문 본문(공통 규칙 빼고) 자동 분류."""
    t = str(req.get('gpt_task') or '').strip().lower()
    return t if t in (*SC.MODELS, 'default') else SC.classify(req.get('prompt') or '')


def run_gpt(prompt, want, timeout_s, model=None, task='auto'):
    """xcheck.py 와 같은 길: 읽기 전용 샌드박스 + 웹 검색 + --output-last-message(CLI가 직접 씀) — seoks_codex.py를 거쳐 부른다.
    model(선택, 12/13 전략실): req "model"(예 gpt-6.3-astra) 직접 지정이 최우선 — 안 되면 난이도 자동 선택(task)으로,
    그것도 안 되면 Codex 기본 모델로 한 번 더(note에 남김)."""
    work = tempfile.mkdtemp()
    subprocess.run(['git', 'init', '-q'], cwd=work)
    last = os.path.join(work, 'last.txt')
    ex = ['--skip-git-repo-check', '-s', 'read-only', '-c', 'tools.web_search=true']
    if task == 'auto':
        task = SC.classify(prompt)
    tries = ([('model', model)] if model else []) + [('task', task)] + ([('task', 'default')] if task != 'default' else [])
    notes = []
    try:
        for i, (k, v) in enumerate(tries):
            pre = SC.argv(model=v) if k == 'model' else SC.argv(task=v)
            used = v if k == 'model' else SC.pick(v)
            r = subprocess.run(pre + ex + ['--output-last-message', last, prompt], cwd=work, capture_output=True, text=True, timeout=timeout_s)
            if r.returncode != 0 and 'output-last-message' in (r.stderr or ''):
                r = subprocess.run(pre + ex + [prompt], cwd=work, capture_output=True, text=True, timeout=timeout_s)
            if r.returncode == 0 or (os.path.exists(last) and open(last, encoding='utf-8').read().strip()) or i == len(tries) - 1:
                break
            notes.append(f'모델 {used or "기본"} 실패(rc={r.returncode}) → 다음: ' + (r.stderr or '')[-160:].replace('\n', ' '))
        model = used
        note = ' / '.join(notes) or None
        txt = open(last, encoding='utf-8').read() if os.path.exists(last) else r.stdout
        tag = 'codex' + (f':{model}' if model else '')
        if want == 'json':
            data = jfrom(txt) or jfrom(r.stdout)
            if data is None:
                tail = [l for l in (r.stdout + r.stderr).splitlines() if 'token' not in l.lower() and 'key' not in l.lower()][-4:]
                return {'error': f'JSON 없음(rc={r.returncode}): ' + '\n'.join(tail)[-300:]}
            return {'data': data, 'model': tag, 'note': note}
        if not (txt or '').strip():
            return {'error': f'빈 답(rc={r.returncode})'}
        return {'text': txt.strip(), 'model': tag, 'note': note}
    except FileNotFoundError:
        return {'error': 'codex 명령 없음'}
    except subprocess.TimeoutExpired:
        return {'error': f'{timeout_s}초 넘음'}
    except Exception as e:
        return {'error': f'{type(e).__name__}: {str(e)[:200]}'}


# ───────────── 그록 (Grok Build CLI, 구독 로그인 — O-hq-그록CLI 12/12) ─────────────
GROK_TOOLS = os.environ.get('GROK_TOOLS', 'web_search,web_fetch,x_search')


def grok_exe():
    for p in (shutil.which('grok'), os.path.expanduser('~/.grok/bin/grok'), os.path.expanduser('~/.local/bin/grok'),
              os.path.expanduser('~/.npm-global/bin/grok')):
        if p and os.path.exists(p):
            return p
    return None


def grok_ready():
    """서버 probe(core/ops/probe_grok.json — grok-install·grok-login)가 로그인 됨이라 적었고 실행 파일이 있을 때만."""
    try:
        ok = json.load(open(os.path.join(ROOT, 'core', 'ops', 'probe_grok.json'), encoding='utf-8')).get('logged_in')
    except Exception:
        ok = False
    return bool(ok) and bool(grok_exe())


def run_grok(prompt, want, timeout_s, approve=False):
    """Codex와 같은 꼴: 빈 임시 폴더에서 `grok -p` 한 번. 도구는 검색 셋만(--tools), 셸 뺌. 읽기 전용 — 파일을 주지 않는다.
    approve: req "grok_approve": true일 때만 --always-approve(검색 도구 목록 안에서만 승인)."""
    x = grok_exe()
    if not x:
        return {'error': 'grok 명령 없음'}
    work = tempfile.mkdtemp()
    args = [x, '-p', prompt, '--tools', GROK_TOOLS, '--disallowed-tools', 'bash,run_terminal_cmd'] + (['--always-approve'] if approve else [])
    try:
        keep = ('HOME', 'PATH', 'LANG', 'LC_ALL', 'USER', 'LOGNAME', 'SHELL', 'TZ', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME', 'XDG_CACHE_HOME',
                'HTTPS_PROXY', 'HTTP_PROXY', 'NO_PROXY', 'SSL_CERT_FILE', 'NODE_EXTRA_CA_CERTS')
        r = subprocess.run(args, cwd=work, capture_output=True, text=True, timeout=timeout_s, stdin=subprocess.DEVNULL,
                           env={k: v for k, v in os.environ.items() if k in keep})  # 비밀값 환경 변수는 넘기지 않음
        txt = (r.stdout or '').strip()
        if r.returncode != 0:  # 종료 코드가 0이 아니면 stdout이 있어도 실패(부분 답 막기 — 12/12 두 번째 시각)
            tail = [l for l in (r.stderr or '').splitlines() if 'token' not in l.lower() and 'key' not in l.lower()][-4:]
            return {'error': f'grok rc={r.returncode}: ' + '\n'.join(tail)[-300:]}
        if want == 'json':
            data = jfrom(txt)
            return {'data': data, 'model': 'grok'} if data is not None else {'error': f'JSON 없음(rc={r.returncode})'}
        return {'text': txt, 'model': 'grok'} if txt else {'error': f'빈 답(rc={r.returncode})'}
    except subprocess.TimeoutExpired:
        return {'error': f'{timeout_s}초 넘음'}
    except Exception as e:
        return {'error': f'{type(e).__name__}: {str(e)[:200]}'}
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ───────────── Gemini (API + google_search) ─────────────
def gem_req(url, body=None, timeout=300):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def gem_models(key):
    try:
        ms = gem_req(f'{GEM_BASE}/models?pageSize=200&key={key}', timeout=30).get('models', [])
        names = [m['name'].split('/', 1)[1] for m in ms if 'generateContent' in (m.get('supportedGenerationMethods') or [])]
    except Exception:
        names = []

    def score(n):  # xcheck와 같음: pro → flash(lite 아님) → 나머지, 숫자 큰 판 먼저
        v = re.findall(r'(\d+(?:\.\d+)?)', n)
        ver = float(v[0]) if v else 0
        tier = 0 if 'pro' in n else 1 if ('flash' in n and 'lite' not in n) else 2
        bad = any(w in n for w in ('image', 'tts', 'audio', 'embedding', 'live', 'thinking-exp', 'learnlm', 'gemma'))
        return (bad, tier, -ver)
    return sorted([n for n in names if n.startswith('gemini')], key=score)[:4] or ['gemini-2.5-pro', 'gemini-2.5-flash']


def run_gemini_api(prompt, want, timeout_s):
    if not gemini_api_allowed():
        return {'error': '제미나이 API 막음(core/agents/gemini_policy.json — agy·제미나이 채팅만)'}
    key = os.environ.get('GEMINI_RESEARCH_KEY') or os.environ.get('GEMINI_API_KEY')
    if not key:
        return {'error': 'Gemini 키 없음(GEMINI_RESEARCH_KEY·GEMINI_API_KEY)'}
    err = ''
    for model in gem_models(key):
        if left() < 60:
            return {'error': (err + ' / ' if err else '') + '시간 예산 다 씀'}
        try:
            body = {'contents': [{'parts': [{'text': prompt}]}], 'tools': [{'google_search': {}}],
                    'generationConfig': {'temperature': 0.2, 'maxOutputTokens': 32768}}
            res = gem_req(f'{GEM_BASE}/models/{model}:generateContent?key={key}', body, timeout=min(timeout_s, max(60, int(left()))))
            cand = (res.get('candidates') or [{}])[0]
            txt = ''.join(p.get('text', '') for p in (cand.get('content') or {}).get('parts', []))
            gm = cand.get('groundingMetadata') or {}
            grounding = [{'title': (c.get('web') or {}).get('title'), 'uri': (c.get('web') or {}).get('uri')}
                         for c in gm.get('groundingChunks', []) if c.get('web')]
            extra = {'model': model, 'grounding': grounding, 'queries': gm.get('webSearchQueries', [])}
            if want == 'json':
                data = jfrom(txt)
                if data is not None:
                    return dict(extra, data=data)
                err = f'{model}: JSON 없음'
            elif txt.strip():
                return dict(extra, text=txt.strip())
            else:
                err = f'{model}: 빈 답'
        except urllib.error.HTTPError as e:
            err = f'{model}: HTTP {e.code}'
        except Exception as e:
            err = f'{model}: {type(e).__name__}'
    return {'error': err}


# ───────────── Gemini: CLI 먼저(구독 몫), 안 되면 API ─────────────
# 석스님 2026-12-08 14:06 "제미나이 일은 가능하다면 cli로 쓰도록 해" — 구독(Gemini 계정 C) 한도를 먼저 쓰고,
# CLI가 없거나·로그인이 안 됐거나·한도에 걸리면 API 키로 넘어간다. 결과 meta의 route 칸에 cli|api(+넘어간 까닭).
CLI_QUOTA = ('429', 'quota', 'resource_exhausted', 'rate limit', 'ratelimit', 'exhausted')
CLI_AUTH = ('login', 'auth', 'credential', 'oauth', 'sign in', 'unauthenticated', 'permission_denied')


def agy_cmd(args):
    """Antigravity CLI(agy) — 구글이 6/18부터 제미나이 CLI 구독 로그인을 닫아 구독 몫은 agy로만(12/8 확인).
    서버엔 데스크톱 키링이 없어 dbus 세션 + gnome-keyring(빈 암호)을 띄운 채 돌린다(석스님 12/8 15:53 "키링 설정까지")."""
    exe = shutil.which('agy') or os.path.expanduser('~/.local/bin/agy')
    if shutil.which('dbus-run-session') and shutil.which('gnome-keyring-daemon'):
        return ['dbus-run-session', '--', 'sh', '-c',
                'printf "" | gnome-keyring-daemon --unlock --components=secrets >/dev/null 2>&1; exec "$@"', 'agy', exe, *args]
    return [exe, *args]


SECRET_ENV = re.compile(r'KEY|TOKEN|SECRET|PASS|HASH|CRED|AUTH|_ID$', re.I)


AGY_WEB_ALLOW = os.path.join(ROOT, 'core', 'agents', 'agy_web_allow.json')
WEB_OK_RULE = '\n- 웹 검색·웹 페이지 읽기 도구는 써도 된다(허용 목록에 있음) — 터미널 명령·파일 쓰기는 여전히 금지.'


def agy_web_allow():
    """서버 agy-webperm(core/runner/agy_webperm.py)이 통과로 적은 웹 도구 허용 목록 — 없거나 실패면 []. O-hq-agy웹권한 12/12."""
    try:
        j = json.load(open(AGY_WEB_ALLOW, encoding='utf-8'))
        return [str(t) for t in (j.get('allow') or []) if j.get('ok')]
    except Exception:
        return []


def run_gemini_cli(prompt, want, timeout_s, model=None, cwd=None, extra_args=(), clean_env=False):
    """agy -p 한 번. cwd·extra_args·clean_env는 D줄(run_claude)용 — 읽기 전용 사본 폴더, 덧붙일 인자, 비밀 이름 환경 변수 빼기.
    웹 도구 허용 목록(agy_web_allow)이 있으면 --settings(그 세션에만)로 붙인다 — 셸·쓰기 도구는 목록에 없음."""
    wa = agy_web_allow()
    if wa and '--settings' not in extra_args:
        extra_args = list(extra_args) + ['--settings', json.dumps({'permissions': {'allow': wa}})]
    work = cwd or tempfile.mkdtemp()
    env = {k: v for k, v in os.environ.items() if k not in ('GEMINI_API_KEY', 'GEMINI_RESEARCH_KEY', 'GOOGLE_API_KEY')
           and not (clean_env and SECRET_ENV.search(k))}
    exe = shutil.which('agy') or os.path.expanduser('~/.local/bin/agy')
    if not os.path.exists(exe):
        return {'error': 'agy 명령 없음', 'why': 'none'}
    try:  # 키를 빼야 API 키가 아니라 구글 계정(구독) 로그인으로 돈다
        args = ['-p', prompt, '--output-format', 'json', '--print-timeout', f'{max(60, timeout_s - 30)}s'] + (['--model', model] if model else []) + list(extra_args)
        for n in range(3):   # 12/29 20:26 서버: 여덟 번이 곧바로 '파일 없음'으로 끝나고 몇 분 뒤엔 됨 → 잠깐 쉬고 다시
            try:
                r = subprocess.run(agy_cmd(args),
                                   cwd=work, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout_s)
                break
            except FileNotFoundError:
                if n == 2:
                    raise
                time.sleep(20)
    except subprocess.TimeoutExpired:
        return {'error': f'agy {timeout_s}초 넘음', 'why': 'timeout'}
    except OSError as e:  # 프롬프트가 인자 한도(128KB)를 넘는 경우 등
        return {'error': f'agy 실행 못 함: {type(e).__name__} {getattr(e, "errno", "")} {os.path.basename(str(getattr(e, "filename", "") or ""))[:40]}', 'why': 'fail'}
    low = (r.stderr or '').lower() + (r.stdout or '').lower()[-2000:]
    txt, usage, bad = r.stdout or '', None, False
    try:
        j = json.loads(txt)
        if isinstance(j, dict):
            usage = j.get('usage')
            model = j.get('model') or model
            txt = j.get('result') or j.get('response') or j.get('text') or j.get('output') or ''
            if isinstance(txt, (dict, list)):
                txt = json.dumps(txt, ensure_ascii=False)
            bad = bool(j.get('error') or j.get('is_error') or (j.get('status') and str(j['status']).upper() != 'SUCCESS'))  # agy json: {"status":"SUCCESS","response":…}
            if j.get('error') or j.get('is_error') or bad:
                low += json.dumps(j, ensure_ascii=False).lower()[:2000]
    except ValueError:
        pass
    if r.returncode != 0 or bad or not str(txt).strip():
        why = ('auth' if any(w in low for w in ('authentication', 'log in', 'login', 'sign in', 'oauth')) else
               'quota' if any(w in low for w in CLI_QUOTA) else 'fail')
        tail = [l for l in (r.stderr or r.stdout or '').splitlines() if l.strip() and 'token' not in l.lower() and 'key' not in l.lower() and 'http' not in l.lower()][-3:]
        return {'error': f'agy rc={r.returncode} {why}: ' + ' | '.join(tail)[-240:], 'why': why}
    extra = {'model': 'agy' + (f':{model}' if model else ''), 'route': 'cli', 'usage': usage}
    if want == 'json':
        data = jfrom(str(txt))
        if data is None:
            return {'error': 'agy: JSON 없음', 'why': 'format'}
        return dict(extra, data=data)
    return dict(extra, text=str(txt).strip())


GPT_END = '2099-12-31'  # 12/12 17:08 석스님 'gpt는 유지' — 종료일 없음(먼 날짜로 둠)

# ───────────── Claude (Antigravity 안 — D줄) ─────────────
# 12/8 16:58 서버 확인(core/ops/agy_models.json): agy models 목록에 claude-{opus,sonnet}-5-5-{low,medium,high},
# `agy -p … --model claude-opus-5-5-low --output-format json` rc 0. 구독 A·B와 따로 도는 연산(D줄, 남은 양은 core/ops/agy_usage.json
# 'Claude and GPT models' 줄). 결과는 out/<id>.claude.{json,md}만 — agy는 읽기 전용 사본 폴더에서 돌고 저장소에 쓰거나 커밋하지 않는다.
AGY_CLAUDE = os.environ.get('AGY_CLAUDE_MODEL') or 'claude-opus-5-5-high'
CLAUDE_FAMILY = {'opus': 'claude-opus-5-5', 'sonnet': 'claude-sonnet-5-5'}
CLAUDE_EFFORT = ('low', 'medium', 'high')
ARG_BYTES = 90000          # 리눅스 인자 한 개 한도(128KB) 안쪽 — 넘으면 프롬프트를 작업 폴더 prompt.md로
GPT_INLINE = 112000         # GPT 줄 files 본문 한도(명령줄 인자 하나 128KB 아래)
INLINE_BYTES = 60000       # files 본문을 프롬프트에 함께 붙이는 한도(넘는 파일은 작업 폴더 사본만)
FILE_BLOCK = ('.env', '.git/', '/.ssh', 'credentials', 'secrets', 'seoks-ledger', 'codex_auth')
RULES_CLAUDE = """
- [D줄 작업 규칙] 작업 폴더는 읽기 전용 사본이다. 파일을 만들거나 고치지 말고, 명령으로 무엇을 바꾸거나 커밋·푸시하지 않는다.
- 터미널 명령(셸·ls·cat·grep·python 등)은 쓰지 않는다 — 머리 없는(headless) 실행이라 권한 요청이 자동 거부되고 일 전체가 실패한다. 파일이 더 필요하면 파일 읽기 도구로만 읽는다.
- 결과는 마지막 답으로만 낸다."""
# 12/9 05:23 서버 첫 시험: Claude가 터미널 명령을 쓰려다 '권한 자동 거부'로 실패 → 위 규칙 + 이런 실패면 한 번 더(더 센 문구)
RULES_CLAUDE_STRICT = """
- [다시 시킴] 앞선 시도가 터미널 명령 권한 거부로 실패했다. 이번에는 어떤 도구도 쓰지 말고, 위에 붙인 본문만 보고 바로 답하라."""
RULES_NO_SHELL = """
- [다시 시킴] 앞선 시도가 터미널 명령 권한 거부로 실패했다. 터미널 명령(셸·git·ls·cat·grep·python 등)과 파일 쓰기는 쓰지 말고, 위에 붙인 본문과 (필요하면) 웹 검색만으로 마지막 답을 바로 내라."""
DENIED = ('auto-denied', 'permission that headless', 'permissions.allow', 'dangerously-skip-permissions')


def claude_model(req):
    """req의 model(opus|sonnet|claude-…|빈칸)·effort(low|medium|high) → agy 모델 이름. 기본 AGY_CLAUDE(Opus high)."""
    m = str(req.get('model') or '').strip().lower()
    eff = str(req.get('effort') or '').strip().lower()
    if m.startswith('claude-') and re.search(r'-(low|medium|high)$', m):
        return m
    base = CLAUDE_FAMILY.get(m) or (m if m.startswith('claude-') else re.sub(r'-(low|medium|high)$', '', AGY_CLAUDE))
    if eff not in CLAUDE_EFFORT:
        eff = AGY_CLAUDE.rsplit('-', 1)[-1] if AGY_CLAUDE.endswith(CLAUDE_EFFORT) else 'high'
    return f'{base}-{eff}'


def claude_workspace(req, limit=None):
    """읽기 전용 사본 폴더 — req의 files(허브 기준 상대 경로)만 복사하고 쓰기 권한을 뺀다. (폴더, 프롬프트에 붙일 본문, 빠진 파일)"""
    work = tempfile.mkdtemp(prefix='agy-claude-')
    inline, skipped, used = [], [], 0
    root = os.path.realpath(ROOT)
    files = req.get('files') or []
    for rel in ([files] if isinstance(files, str) else files):
        rel = str(rel).strip()
        src = os.path.realpath(os.path.join(root, rel.lstrip('/')))
        canon = os.path.relpath(src, root).replace(os.sep, '/')  # '..'·링크를 푼 저장소 안 경로 — 사본도 이 경로로만(작업 폴더 밖으로 못 나감)
        low = '/' + canon.lower()
        if (canon.startswith('..') or any(b.lower().rstrip('/') in low for b in FILE_BLOCK)
                or not os.path.isfile(src) or os.path.getsize(src) > 2_000_000):
            skipped.append(rel)
            continue
        dst = os.path.join(work, canon)
        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
            size = os.path.getsize(src)
            body = open(src, encoding='utf-8', errors='replace').read() if used + size <= (limit or INLINE_BYTES) else None
        except OSError:
            skipped.append(rel)
            continue
        if body is not None:
            inline.append(f'### {canon}\n```\n{body}\n```')
            used += size
        else:
            inline.append(f'### {canon}\n(길어서 본문은 붙이지 않음 — 작업 폴더의 같은 경로 사본을 읽어라)')
    return work, '\n\n'.join(inline), skipped


def lock_ro(work):
    """격리 수준(12/9 검토 반영 — OS 격리는 아님): agy는 같은 사용자로 돈다. 막는 것은 ① 머리 없는 실행의 권한 자동 거부
    (12/9 05:23 서버 실측: 터미널 명령이 거부됨 — 쓰기·명령 도구는 승인 없이는 못 씀), ② 저장소 밖 임시 사본 폴더, ③ 규칙 문구, ④ 비밀 이름 환경 변수 빼기.
    --dangerously-skip-permissions는 절대 붙이지 않는다. 사본 파일·하위 폴더는 읽기 전용. 맨 위 폴더만 쓰기를 남긴다 — agy가 cwd에 자기 상태 파일을 둘 수 있어서
    (사본은 저장소 밖 임시 폴더라 무엇을 써도 저장소엔 닿지 않고, 끝나면 통째로 지운다)."""
    for d, ds, fs in os.walk(work):
        for f in fs:
            os.chmod(os.path.join(d, f), 0o444)
        if d != work:
            os.chmod(d, 0o555)


def drop_dir(work):
    for d, ds, fs in os.walk(work):
        os.chmod(d, 0o755)
    shutil.rmtree(work, ignore_errors=True)


HELP_SAVED = []


def save_agy_help(err):
    """Claude 쪽이 안 될 때 단서를 남긴다 — agy --help·agy models(토큰·키 줄 뺌) → out/_agy_help.txt(실행기가 함께 올림).
    한 실행에 한 번만, 각 15초 안 — agy가 멈춰서 실패한 경우(시간 초과)·남은 시간이 모자라면 생략(제미나이로 넘길 시간을 지킨다)."""
    if HELP_SAVED or '초 넘음' in err or left() < 240:
        return
    HELP_SAVED.append(1)
    lines = [f'# {now().isoformat(timespec="seconds")} D줄(run_claude) 실패: {err[:300]}']
    for args in (['--help'], ['models']):
        try:
            r = subprocess.run(agy_cmd(args), capture_output=True, text=True, timeout=15, stdin=subprocess.DEVNULL, cwd=tempfile.gettempdir(),
                               env={k: v for k, v in os.environ.items() if not SECRET_ENV.search(k)})
            out = (r.stdout or '') + (r.stderr or '')
        except Exception as e:
            out = f'{type(e).__name__}'
        lines += [f'\n## agy {" ".join(args)}'] + [l for l in out.splitlines() if l.strip() and 'token' not in l.lower() and 'key' not in l.lower()][:120]
    try:
        open(os.path.join(OUT, '_agy_help.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    except Exception:
        pass


def run_claude(req, want, timeout_s):
    """D줄 — agy로 Claude(Opus·Sonnet 5.5)를 골라 읽기 전용 사본 폴더에서 돌린다. 안 되면 도움말을 남기고 제미나이로 넘긴다
    (req의 fallback: false면 넘기지 않고 실패로 남겨 다음 실행에서 한 번 더)."""
    model = claude_model(req)
    work, inline, skipped = claude_workspace(req)
    extra = ''
    if inline:
        extra += '[함께 준 파일 — 작업 폴더에도 같은 경로로 읽기 전용 사본이 있다]\n' + inline
    if skipped:
        extra += '\n\n(못 붙인 파일: ' + ', '.join(skipped)[:300] + ')'
    prompt = full_prompt(req, extra)
    try:
        body = prompt + RULES_CLAUDE + (WEB_OK_RULE if agy_web_allow() else '')
        if len(body.encode('utf-8')) > ARG_BYTES:
            open(os.path.join(work, 'prompt.md'), 'w', encoding='utf-8').write(body)
            body = '작업 폴더의 prompt.md를 끝까지 읽고 거기 적힌 일을 그대로 하라. 결과는 prompt.md가 정한 형식의 마지막 답으로만 낸다.' + RULES_CLAUDE + (WEB_OK_RULE if agy_web_allow() else '')
        lock_ro(work)
        t0 = time.time()
        res = run_gemini_cli(body, want, timeout_s, model=model, cwd=work, extra_args=['--disable-slash-commands'], clean_env=True)
        if res.get('error') and any(w in res['error'] for w in DENIED) and left() > 300:
            first = res['error']
            res = run_gemini_cli(body + RULES_CLAUDE_STRICT, want, int(max(60, min(timeout_s - (time.time() - t0), left() - 120))),
                                 model=model, cwd=work, extra_args=['--disable-slash-commands'], clean_env=True)
            if res.get('error'):
                res['error'] = f'권한 거부 뒤 다시 시켜도 안 됨: {res["error"][:200]} (처음: {first[:120]})'
    finally:
        drop_dir(work)
    if not res.get('error'):
        res['route'] = 'agy-claude'
        res['model'] = 'agy:' + model
        return res
    err = res['error']
    save_agy_help(err)
    if req.get('fallback') is False or left() < 120:
        return {'error': f'Claude({model}) 안 됨: {err}' + ('' if req.get('fallback') is False else ' / 제미나이로 넘길 시간 없음')}
    res = run_gemini(prompt, want, int(min(timeout_s, max(60, left() - 30))), model=gemini_model(req))
    if not res.get('error'):  # route에 'claude'를 넣지 않는다 — 효과 장부(gemini_eval.lane_of)가 D줄로 잘못 셈
        res['route'] = f"{res.get('route') or 'cli'} · D줄 대신"
        res['note'] = f'D줄({model}) 안 됨 → 제미나이: {err[:200]}'
    else:
        res['error'] = f'Claude({model}) 안 됨: {err[:160]} / 제미나이도 안 됨: {res["error"][:160]}'
    return res


# ───────────── 제미나이 모델 고르기 (12/9 B — hq 일감 'agy 제미나이 모델 고르기') ─────────────
# 석스님 12/9 05:20 "안티그래비티는 제미나이류를 더 쓰도록 설계해..네온 등.. 다양성과 각기 잘하는 주특기".
# req model(짧은 이름 neon·carbon·hydrogen·orchestrator 또는 전체 이름) > kind 기본값(models.json kind_default — model_trial.py가 시험 점수로 채움) > agy 기본.
MODELS_JSON = os.path.join(HERE, 'models.json')
GEM_EFFORT = ('low', 'medium', 'high', 'xhigh')


def gem_cfg():
    try:
        return json.load(open(MODELS_JSON, encoding='utf-8'))
    except Exception:
        return {}


def gemini_model(req):
    """req → agy 제미나이 모델 이름(없으면 None = agy 기본). 클로드 이름은 받지 않는다(Antigravity는 제미나이만 — 클로드는 D줄 to: claude)."""
    cfg = gem_cfg()
    m = str(req.get('model') or '').strip().lower()
    eff = str(req.get('effort') or '').strip().lower()
    if m.startswith('claude'):
        m = ''
    if not m:
        kind = str(req.get('kind') or '').strip().lower()
        kind = (cfg.get('kind_alias') or {}).get(kind, kind)
        m = (cfg.get('kind_default') or {}).get(kind) or ''
        if not m:
            return None
    m = (cfg.get('aliases') or {}).get(m, m)
    if not m.startswith('gemini-'):
        m = 'gemini-4-' + m if re.fullmatch(r'(neon|carbon|hydrogen)(-(low|medium|high|xhigh))?', m) else m
    fam = re.fullmatch(r'(gemini-4-(?:neon|carbon|hydrogen))(?:-(low|medium|high|xhigh))?', m)
    if fam:  # 4 계열은 effort 꼬리를 req effort로 바꾸거나 없으면 high
        m = f"{fam.group(1)}-{eff if eff in GEM_EFFORT else (fam.group(2) or 'high')}"
        names = cfg.get('names') or []
        if names and m not in names and m.endswith('-xhigh'):
            m = m[:-len('-xhigh')] + '-high'   # xhigh가 없는 계열(carbon)
    return m if m.startswith('gemini-') else None


def gemini_api_allowed():
    """core/agents/gemini_policy.json api가 true일 때만 제미나이 API를 부른다(없거나 못 읽으면 막음)."""
    try:
        return json.load(open(os.path.join(HERE, '..', 'gemini_policy.json'), encoding='utf-8')).get('api') is True
    except Exception:
        return False


def run_gemini(prompt, want, timeout_s, model=None, api_ok=True, strict=False):
    """제미나이: agy CLI(모델 지정 가능) → 안 되면 API. model을 줬는데 그 모델로 일반 실패(fail)면 agy 기본 모델로 한 번 더
    (strict면 안 함 — 모델 시험). api_ok False면 API로 넘기지 않는다(시험이 다른 모델 답으로 섞이지 않게)."""
    if not gemini_api_allowed():  # 12/10 02:41 석스님 "안티그래비티 cli, 제미나이 채팅으로만 … api 호출 하지마" — API 넘김 없음
        api_ok = False
    if os.environ.get('GEMINI_ROUTE', 'cli') != 'api' or not api_ok:
        res = run_gemini_cli(prompt, want, min(timeout_s, max(120, int(left()) - 90)), model=model)
        if res.get('error') and model and not strict and res.get('why') == 'fail' and left() > 300:
            first = res['error']
            denied = any(w in first for w in DENIED)   # 12/10 아침 검토 일감 넷이 터미널 명령 권한 거부로 실패 → 같은 모델로 명령 쓰지 말라고 한 번 더
            res = run_gemini_cli(prompt + (RULES_NO_SHELL if denied else ''), want, min(timeout_s, max(120, int(left()) - 90)), model=model if denied else None)
            if not res.get('error'):
                res['note'] = f'권한 거부 → 명령 없이 다시: {first[:120]}' if denied else f'{model} 안 됨 → agy 기본 모델: {first[:160]}'
        if not res.get('error'):
            return res
        cli_err = res['error']
        if not api_ok:
            return {'error': cli_err + ' / API로 넘기지 않음(api_fallback false)'}
        if left() < 90:
            return {'error': cli_err + ' / API로 넘길 시간 없음'}
    else:
        cli_err = 'GEMINI_ROUTE=api'
        if not api_ok:
            return {'error': 'GEMINI_ROUTE=api인데 api_fallback false'}
    res = run_gemini_api(prompt, want, timeout_s)
    if not res.get('error'):
        res['route'] = f'api(CLI 안 됨: {cli_err[:120]})'
    return res


# ───────────── 서버 Claude API 줄(to: "api" — 배치표 claude_api 자리, 12/9 B) ─────────────
def run_api(req, want, timeout_s):
    """claude_api.call 한 번(등급 req api_tier, 칸 req bucket 또는 job → routing.bucket). 키·예산은 claude_api가 지킨다."""
    try:
        import claude_api as CA
        import routing as R
    except Exception as e:
        return {'error': f'claude_api 못 부름: {type(e).__name__}'}
    tier = req.get('api_tier') or 'work'
    bucket = req.get('bucket') or (R.bucket(req['job']) if req.get('job') else 'misc')
    m = CA.Meter('agent-tasks', req.get('job') or 'task', target=req['id'], bucket=bucket)
    m.route = {'rjob': req.get('job'), 'slot': req.get('slot')}
    try:
        txt = CA.call(m, (req.get('title') or req['id'])[:60], tier, ['너는 Seoks 일감 통로의 일꾼이다. 지시와 규칙을 그대로 따르고, 마지막 답만 낸다.'],
                      [full_prompt(req)], max_tokens=int(req.get('max_tokens') or 8000), tries=3, timeout=int(min(timeout_s, 900)), bucket=bucket)
    except Exception as e:
        return {'error': f'API {type(e).__name__}: {str(e)[:200]}'}
    model = m.calls[-1]['model'] if m.calls else tier
    extra = {'model': f'claude_api:{model}', 'route': f'api({tier}·{bucket})', 'usd': m.usd,
             'usage': {'total_tokens': sum((c.get('in') or 0) + (c.get('out') or 0) for c in m.calls)}}
    if want == 'json':
        data = jfrom(txt)
        return dict(extra, data=data) if data is not None else {'error': 'API: JSON 없음'}
    return dict(extra, text=txt.strip()) if (txt or '').strip() else {'error': 'API: 빈 답'}


def route_req(req):
    """job이 있고 to가 없거나 "auto"면 배치표로 to·model·api 등급을 정한다(같은 id면 늘 같은 쪽). 결과 메타에 slot·target."""
    try:
        import routing as R
        p = R.pick(req['job'], req.get('key') or req['id'], only_runnable=True)
    except Exception as e:
        p = None
        req['route_why'] = f'배치표 못 읽음({type(e).__name__})'
    if not p or not p.get('seats'):
        req['to'] = 'gemini'
        req['route_why'] = req.get('route_why') or f"배치표에 돌릴 자리 없음(job {req['job']}) → 제미나이"
        return req
    to = []
    for st in p['seats']:
        c = st['company']
        if c == 'gpt':
            to.append('gpt')
        elif c == 'gemini':
            to.append('gemini')
            if st.get('model') and not req.get('model'):
                req['model'] = st['model']
        elif c == 'claude_api':
            to.append('api')
            req.setdefault('api_tier', st.get('model') or 'work')
        elif c == 'agy_claude':
            to.append('claude')
        elif c == 'grok':
            to.append('grok')
    req.update({'to': list(dict.fromkeys(to)) or 'gemini', 'slot': p['slot'], 'target': p['target'], 'route_why': p['why']})
    return req


# ───────────── 쓰기·올리기 ─────────────
def out_path(rid, who, want):
    return os.path.join(OUT, f'{rid}.{who}.{"json" if want == "json" else "md"}')


def err_path(rid, who):
    return os.path.join(OUT, f'{rid}.{who}.err.json')


def write_result(req, who, res, t_start):
    rid, want = req['id'], req.get('want', 'json')
    meta = {'id': rid, 'to': who, 'title': req.get('title'), 'model': res.get('model'), 'route': res.get('route'), 'note': res.get('note'),
            'kind': req.get('kind'), 'trial': req.get('trial'), 'job': req.get('job'), 'slot': req.get('slot'), 'target': req.get('target'),
            'seat': seat_name(who, res.get('model') or ('agy:' + (gemini_model(req) or '') if who == 'gemini' else None)) if req.get('job') else None, 'usd': res.get('usd'),
            'started': t_start.isoformat(timespec='seconds'), 'finished': now().isoformat(timespec='seconds'), 'where': res.get('where'), 'usage': res.get('usage') if req.get('count') else None}
    meta = {k: v for k, v in meta.items() if v is not None or k in ('model', 'route', 'note')}
    if res.get('error'):
        ep = err_path(rid, who)
        old = json.load(open(ep, encoding='utf-8')) if os.path.exists(ep) else {}
        json.dump(dict(meta, error=res['error'], tries=MAX_TRY if res.get('chat') else old.get('tries', 0) + 1,
                       **(({'muse': 'm-' + rid} if str(res.get('route') or '').startswith('muse') else {'chat': 't-' + rid}) if res.get('chat') else {})),
                  open(ep, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        return f'{rid}.{who} 실패: {res["error"][:160]}'
    if want == 'json':
        body = dict(meta, grounding=res.get('grounding'), queries=res.get('queries'), result=res['data'])
        json.dump(body, open(out_path(rid, who, want), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    else:
        head = (f'<!-- 일감 {rid} · {who} · 모델 {meta["model"]} · {meta["started"]} → {meta["finished"]}{" · " + meta["where"] if meta.get("where") else ""} -->\n'
                f'# {req.get("title") or rid}\n\n')
        tail = ''
        if res.get('grounding'):
            tail = '\n\n## 검색 근거(Gemini grounding)\n' + '\n'.join(f'- {g.get("title")} — {g.get("uri")}' for g in res['grounding'])
        open(out_path(rid, who, want), 'w', encoding='utf-8').write(head + res['text'] + tail + '\n')
    ep = err_path(rid, who)
    if os.path.exists(ep):
        os.remove(ep)
    try:  # 제미나이 효과 장부(석스님 12/8 16:54 "제미나이의 효과를 잘 기록해줘 … 쓰임이 괜찮으면 구독량을 늘리려고") — 판정은 core/agents/gemini_eval.py
        u = res.get('usage') or {}
        row = {'at': meta['finished'], 'id': rid, 'who': who, 'route': res.get('route'), 'model': res.get('model'),
               'sec': round((now() - t_start).total_seconds()), 'tokens': u.get('total_tokens'), 'kind': req.get('kind'), 'title': req.get('title')}
        if res.get('where'):
            row['where'] = res['where']
        if req.get('trial'):
            row['trial'] = req['trial']
        if req.get('job'):  # 배치표 성적표(core/tools/routing_review.py)가 job×자리로 묶는다
            row.update({'job': req['job'], 'slot': req.get('slot') or 'fixed', 'seat': meta.get('seat'), 'usd': res.get('usd')})
        with open(os.path.join(OUT, '_eval.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
    except Exception:
        pass
    return f'{rid}.{who} 끝'


def seat_name(who, model):
    try:
        import routing as R
        return R.seat_of_result(who, model)
    except Exception:
        return None


def push_now(msg):
    """서버(실행기 안)에서만: 한 건이 끝나면 다른 쪽을 기다리지 않고 바로 올린다. 실패해도 계속(마지막 커밋은 실행기가)."""
    if not os.environ.get('RUNNER_JOB'):
        return
    with GIT_LOCK:
        g = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, timeout=120)
        br = (g('symbolic-ref', '--short', 'HEAD').stdout or '').strip() or 'main'
        # 없는 길이 하나라도 섞이면 git add 전체가 실패해 아무것도 안 올라감(12/20 test_tasks '겹쳐도 서버 결과' 실패 원인) — 있는 길만
        g('add', '-A', '--', *[q for q in ('core/agents/tasks/out', 'core/agents/gemchat/req', 'core/agents/agent_eval.jsonl') if os.path.exists(os.path.join(ROOT, q))])
        new = [f for f in POLISH_NEW if os.path.exists(f)]  # 윤문 대체 길이 이번 실행에 만든 일감 파일만(폴더째 담지 않음 — 12/12 두 번째 시각)
        if new:
            g('add', '--', *new)
        if g('diff', '--cached', '--quiet').returncode == 0:
            return
        g('commit', '-qm', msg)
        for _ in range(3):
            # -X ours: 집 PC가 같은 결과를 먼저 올렸으면 그쪽을 남긴다(충돌로 이 실행 결과 전체가 막히지 않게 — 장부 _eval.jsonl은 .gitattributes union)
            if g('pull', '--rebase', '--autostash', '-q', '-X', 'ours', 'origin', br).returncode:
                g('rebase', '--abort')
            if g('push', '-q', 'origin', f'HEAD:{br}').returncode == 0:
                print('올림:', msg)
                return
            time.sleep(5)
        print('바로 올리기 실패(마지막에 실행기가 올림):', msg)


MORNING_KEEP = ('polish', 'brief', 'front', 'judge', 'seokonomy', 'wind', 'fg', 'fresh')


def morning_hold(req):
    """아침 발행 창(화~토 04:40~08:45)에는 발행에 쓰는 일감(윤문·브리프·수치)만 돌린다 — 긴 조사·탐사가 서버 큰 자리를 쥐어
    06시 수집·08:20 잠금이 밀린 일(12/9: 05:46~06:26 큰 자리 막힘 → 미국 마감·시세 풀·풍향계 늦음) 막기.
    req에 "morning": true 를 주면 창 안에서도 돈다."""
    t = now()
    if t.weekday() not in (1, 2, 3, 4, 5):   # 화~토
        return False
    hm = t.hour * 60 + t.minute
    if not (4 * 60 + 40 <= hm < 8 * 60 + 45):   # 12/9 밤: 05:21에 시작한 일감이 05:42까지 큰 자리를 쥐어 04:40부터(일감 최대 40분 → 05:20 전에 끝남)
        return False
    if req.get('morning'):
        return False
    key = (str(req.get('id', '')) + ' ' + str(req.get('title', ''))).lower()
    words = set(re.split(r'[^a-z0-9가-힣]+', key))      # 낱말 단위(config·window·refresh에 걸리지 않게)
    return not any(k in words for k in MORNING_KEEP)


def todo():
    """(req, who) 목록 — 결과가 없고, not_before가 지났고, 실패 횟수가 남은 것."""
    items = []
    for p in sorted(glob.glob(os.path.join(REQ, '*.json'))):
        try:
            req = json.load(open(p, encoding='utf-8'))
        except Exception as e:
            print(os.path.basename(p), '읽기 실패:', type(e).__name__)
            continue
        req.setdefault('id', os.path.splitext(os.path.basename(p))[0])
        if req.get('job') and req.get('to') in (None, '', 'auto'):
            route_req(req)
        if not req.get('prompt'):
            print(req['id'], '프롬프트 없음 — 건너뜀')
            continue
        if morning_hold(req):
            print(req['id'], '아침 발행 창(화~토 04:40~08:45) — 발행에 안 쓰는 일감이라 08:50 뒤로 미룸')
            continue
        if req.get('not_before'):
            try:
                if now() < parse_time(req['not_before']):
                    print(req['id'], '아직 때가 아님(not_before', req['not_before'] + ')')
                    continue
            except ValueError:
                print(req['id'], 'not_before 형식 틀림 — 그냥 돌림')
        sub = req.get('sub') if isinstance(req.get('sub'), dict) else None   # 12/20 workroom-stall: 통로가 멈춘 동안 API 실행기에 넘긴 일감 — 시한까지, 또는 클로드 답이 왔으면 건너뜀
        if sub:
            try:
                if glob.glob(os.path.join(OUT, glob.escape(req['id']) + '.claude.*')) or now() < parse_time(sub.get('until') or ''):
                    print(req['id'], '통로 멈춤 때 API 실행기로 넘김 — 건너뜀')
                    continue
            except ValueError:
                pass
        to = req.get('to', 'both')
        for who in (['gpt', 'gemini'] if to == 'both' else list(dict.fromkeys(to)) if isinstance(to, list) else [to]):
            if who not in ('gpt', 'gemini', 'claude', 'api', 'grok', 'muse'):
                print(req['id'], f'to 값 모름({who}) — 건너뜀')
                continue
            if os.path.exists(out_path(req['id'], who, req.get('want', 'json'))):
                continue
            if who == 'grok' and not grok_ready():  # 로그인 전에는 돌지 않음(실패 횟수도 안 셈) — O-hq-그록CLI
                print(req['id'], 'grok 로그인 전(core/ops/probe_grok.json) — 건너뜀')
                continue
            ep = err_path(req['id'], who)
            if os.path.exists(ep) and json.load(open(ep, encoding='utf-8')).get('tries', 0) >= MAX_TRY:
                continue
            items.append((req, who))
    return items


COMP = {'gpt': 'gpt', 'gemini': 'gemini', 'claude': 'agy_claude', 'api': 'claude_api', 'grok': 'grok', 'muse': 'muse'}


def _owner():
    try:
        import owner
        return owner
    except Exception:
        return None


def own_gate(req, who):
    """(True, None) 해도 됨 · (False, 이유) 하지 말 것 · 막을 대상이 아니면 (True, None)."""
    job, key, O = req.get('job'), req.get('key'), _owner()
    if not job or key in (None, '') or not O or req.get('redo'):
        return True, None
    to = req.get('to')
    if to == 'both' or (isinstance(to, list) and len(to) > 1):
        return True, None   # 교차 확인 — 일부러 둘 다
    ok, why = O.take(job, key, f"{COMP.get(who, who)}:agent-tasks", own=bool(req.get('slot')), local=True)
    return ok, why


def own_end(req, who, ok):
    job, key, O = req.get('job'), req.get('key'), _owner()
    if not job or key in (None, '') or not O or req.get('redo'):
        return
    to = req.get('to')
    if to == 'both' or (isinstance(to, list) and len(to) > 1):
        return
    try:
        (O.done if ok else O.release)(job, key, f"{COMP.get(who, who)}:agent-tasks", local=True)
    except Exception:
        pass


def lane(who, jobs):
    fn = {'gpt': run_gpt, 'gemini': run_gemini, 'claude': run_claude, 'api': run_api,
          'grok': lambda p, w, t, _r=None: run_grok(p, w, t), 'muse': None}[who]
    for i, req in enumerate(jobs):
        tmo = int(req.get('timeout_min', 20)) * 60
        if START_S and time.time() - T0 > START_S:
            LATER.extend(f"{r['id']}.{who}" for r in jobs[i:])
            print(who, f'시작 {START_S // 60}분 지남 — 남은 {len(jobs) - i}건은 다음 회차로')
            break
        if left() < min(tmo, 300):
            print(req['id'], who, '시간 예산이 모자라 다음 실행으로 미룸')
            continue
        if home_took(req, who):
            print(req['id'], who, '건너뜀 — 집 PC가 돌리는 중이거나 이미 끝냄')
            continue
        t_start = now()
        ok, why = own_gate(req, who)
        if not ok:
            if str(why).startswith(('이미 끝남', '주인 아님')):   # 다시 돌릴 까닭이 없는 것만 영구 건너뜀
                with open(err_path(req['id'], who), 'w', encoding='utf-8') as f:
                    json.dump({'id': req['id'], 'to': who, 'job': req.get('job'), 'key': req.get('key'), 'error': f'skip:중복 — {why}', 'tries': MAX_TRY},
                              f, ensure_ascii=False, indent=1)
                push_now(f'일감 통로: {req["id"]}.{who} 건너뜀(중복) {now().strftime("%m/%d %H:%M")}')
            print(req['id'], who, '건너뜀(중복 막기):', why, '' if str(why).startswith(('이미 끝남', '주인 아님')) else '— 다음 실행에 다시 봄')
            continue
        res = None
        try:
            res = _run_one(who, fn, req, tmo)
        except Exception as e:
            res = {'error': f'{type(e).__name__}: {str(e)[:200]}'}
        try:
            msg = write_result(req, who, res, t_start)
            own_end(req, who, not res.get('error'))   # 결과를 쓴 뒤에 끝 표시
        except Exception:
            own_end(req, who, False)
            raise
        if res.get('error'):
            hand = handoff_next(req, who, res)
            if hand:
                msg += ' · ' + hand
        elif req.get('handoff_of'):
            ev_row(who, req['id'], None, round((now() - t_start).total_seconds() / 60, 1),
                   f"넘겨받아 끝냄({req.get('handoff_from')}→{who}) — 채택·부분·버림은 쓰는 쪽이 채움")
        print(msg)
        push_now(f'일감 통로: {msg} {now().strftime("%m/%d %H:%M")}')


# ───────────── 총동원·넘김(12/19 전략실 — routing.json handoff_rule, core/agents/handoff.py) ─────────────
# 한 쪽이 한도·로그인·안전 점검 거절이거나 두 번 실패하면 사슬 다음 줄로 같은 일감을 한 번 다시 낸다(req/<원래id>-to-<다음>.json).
# 사람에게 묻지 않고, AI끼리 되묻지 않는다. 결과(err) 파일에 '넘김: A→B 까닭' 한 줄. req "handoff": false 면 넘기지 않음(모델 시험 등).
RUNNABLE = {'gpt': 'gpt', 'gemini': 'gemini', 'muse': 'muse', 'grok': 'grok', 'claude_api': 'api', 'api': 'api'}
WHO_CHAIN = {'api': 'claude_api', 'claude': 'claude_api'}


def _H():
    sys.path.insert(0, os.path.join(ROOT, 'core', 'agents'))
    import handoff as H
    return H


def ev_row(who, rid, verdict, minutes, note):
    try:
        _H().eval_row(who, rid, verdict, minutes, note)
    except Exception:
        pass


def handoff_next(req, who, res):
    """넘길 까닭이 있으면 다음 줄 일감을 쓰고 '넘김: …' 글을 돌려준다. 없으면 None."""
    if res.get('chat') or req.get('trial') or req.get('handoff') is False or req.get('fallback') is False:
        return None   # 이미 다른 통로(채팅·뮤즈·윤문 대체)로 넘겼거나 시험 일감
    if req.get('job') and req.get('key') not in (None, ''):
        return None   # 중복 막기 일감은 배치표(route_req) alt가 맡음
    try:
        H = _H()
    except Exception as e:
        print('handoff.py 못 부름:', type(e).__name__)
        return None
    ep = err_path(req['id'], who)
    try:
        tries = json.load(open(ep, encoding='utf-8')).get('tries', 0)
    except (OSError, ValueError):
        tries = 0
    why = H.hard_why(res.get('error')) or ('두 번 실패' if tries >= MAX_TRY else None)
    if not why:
        return None
    tried = list(req.get('handoff_tried') or []) + [WHO_CHAIN.get(who, who)]
    skip = ['gpt'] if req.get('rules') == 'polish' else []   # 윤문은 GPT에 넘기지 않음(12/14)
    nxt = H.next_agent(WHO_CHAIN.get(who, who), tried=tried + skip, runnable=set(RUNNABLE))
    if not nxt:
        ev_row(who, req['id'], '안 옴', None, f'{why} — 사슬에 남은 줄 없음: {res["error"][:120]}')
        return None
    base, _, tier = nxt.partition(':')
    to = RUNNABLE[base]
    orig = req.get('handoff_of') or req['id']
    nid = f"{orig}-to-{to}"
    p = os.path.join(REQ, nid + '.json')
    if not os.path.exists(p):
        n = {k: v for k, v in req.items() if k not in ('to', 'model', 'effort', 'slot', 'seat', 'target', 'route_why', 'api_tier')}
        n.update(id=nid, to=to, handoff_of=orig, handoff_from=who, handoff_tried=tried + [nxt], handoff_why=why,
                 title=(req.get('title') or orig)[:70] + f' (넘김 {who}→{to})')
        if to == 'api':
            n['api_tier'] = tier or 'work'
        tmp = p + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(n, f, ensure_ascii=False, indent=1)
        os.replace(tmp, p)
        POLISH_NEW.append(p)
    line = f'넘김: {who}→{to} 까닭 {why}'
    try:
        e = json.load(open(ep, encoding='utf-8'))
        e.update(tries=MAX_TRY, handoff=line, handoff_req=nid)
        json.dump(e, open(ep, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    except (OSError, ValueError):
        pass
    ev_row(who, req['id'], '안 옴', None, f'{line} — {res["error"][:120]}')
    return line


def agy_gpt_model():
    """Antigravity 'Claude and GPT models' 줄의 GPT 모델(서버 agy models 목록 core/ops/agy_models.json — agy-models 작업이 채움).
    없으면 None. 석스님 12/10 02:53 "안티그래비티 gpt 라인도 사용하고"."""
    try:
        names = json.load(open(os.path.join(ROOT, 'core', 'ops', 'agy_models.json'), encoding='utf-8')).get('names') or []
    except Exception:
        return None
    g = [n for n in names if 'gpt' in n.lower()]
    return (sorted(g, key=lambda n: (0 if n.endswith('-high') else 1 if 'medium' in n else 2, n))[:1] or [None])[0]


CHAT_REQ = os.path.join(ROOT, 'core', 'agents', 'gemchat', 'req')
AGY_FLOOR = int(os.environ.get('AGY_GEM_FLOOR', '25'))  # 제미나이 주간 남은 % — 이 아래면 일감 통로는 채팅으로(아침 발행·xcheck 몫 남김)
AGY_POLISH_FLOOR = 2  # 윤문은 남겨 둔 몫을 쓰는 쪽이다. 12/21~22 다른 일이 주간 몫을 다 써 12/23~25 아침 윤문이 하나도 안 돌았다(12/27 석스님 "윤문 제대로 돌리고 있는거야?") → 다른 일은 25%에서 멈추고 윤문만 끝까지


def agy_gem_low(req=None):
    """core/ops/agy_usage.json(서버 agy-usage 3시간마다)의 Gemini Models 주간 남은 양이 AGY_FLOOR 아래면 True. 못 읽으면 False."""
    try:
        rows = json.load(open(os.path.join(ROOT, 'core', 'ops', 'agy_usage.json'), encoding='utf-8')).get('rows') or []
        w = [r for r in rows if r.get('group') == 'Gemini Models' and 'Weekly' in (r.get('window') or '')]
        return bool(w) and w[0].get('left_pct') is not None and float(w[0]['left_pct']) < (AGY_POLISH_FLOOR if (req or {}).get('rules') == 'polish' else AGY_FLOOR)
    except Exception:
        return False


def to_gemchat(req, why):
    """제미나이 2순위 — agy가 안 되면 같은 일감을 제미나이 채팅 통로로(석스님 12/10 02:53 "1순위 안티그래비티 cli, 2순위 gemini 채팅").
    결과는 gemchat pull이 out/<id>.gemini.md(·.json)로 되돌려 놓는다(채팅 일감 번호 t-<id>). 이미 넘겼으면 그 번호."""
    cid = 't-' + req['id']
    p = os.path.join(CHAT_REQ, cid + '.md')
    if not os.path.exists(p):
        os.makedirs(CHAT_REQ, exist_ok=True)
        shape = 'JSON' if req.get('want', 'json') == 'json' else '마크다운'
        body = full_prompt(req).replace('\r', '')
        open(p, 'w', encoding='utf-8').write(
            f"# {req.get('title') or req['id']}\n- 제목: {req.get('title') or req['id']}\n- 급함: 다음 예약\n"
            f"- 깊이: {'Deep Research' if req.get('kind') == 'research' else '보통'}\n- 결과 모양: {shape}\n"
            f"- 할 일: 아래 지시 그대로(일감 통로 {req['id']} — Antigravity가 못 해서 넘어옴: {why[:80]})\n"
            f"- 하지 않을 것: 매수·매도 권유, 보유 종목 언급, 키·비밀번호\n\n## 지시\n{body}\n")
    return cid


MUSE_REQ = os.path.join(ROOT, 'core', 'agents', 'muse', 'req')
MUSE_TRIAL_END = '2026-12-19'  # O-hq-뮤즈통로 ④ 1주 시험 — agy 한도 아낌 때 research(유튜브 아님)는 제미나이 채팅 대신 뮤즈로


def muse_ok():
    """서버 agent-post-sync(core/agents/muse/sync.py)가 우편함 저장소에 닿았다고 적었을 때만(state.json post == ok)."""
    try:
        return json.load(open(os.path.join(ROOT, 'core', 'agents', 'muse', 'state.json'), encoding='utf-8')).get('post') == 'ok'
    except Exception:
        return False


def to_muse(req, why):
    """뮤즈 일감 파일만 쓰고 끝 — 결과는 sync가 core/agents/muse/out/<id>.md로(일감 통로 out/에는 안 옴). 번호 m-<id>."""
    mid = 'm-' + req['id']
    p = os.path.join(MUSE_REQ, mid + '.md')
    if not os.path.exists(p):
        os.makedirs(MUSE_REQ, exist_ok=True)
        open(p, 'w', encoding='utf-8').write(
            f"# {req.get('title') or req['id']} — 뮤즈 {mid}\n- 제목: {req.get('title') or req['id']}\n- 급함: 다음 예약\n"
            f"- 마감: {req.get('deadline') or '받은 뒤 24시간 안'}\n- 깊이: {'깊은 조사' if req.get('kind') == 'research' else '보통'}\n"
            f"- 결과 모양: {'JSON' if req.get('want', 'json') == 'json' else '마크다운'}\n- 할 일: 아래 지시 그대로(일감 통로 {req['id']} — {why[:80]})\n"
            f"- 하지 않을 것: 매수·매도 권유, 보유 종목 언급, 키·비밀번호\n\n## 지시\n{full_prompt(req).replace(chr(13), '')}\n")
    return mid


ROUTING = os.path.join(ROOT, 'core', 'agents', 'routing.json')
GPT_CHECK_HEAD = ('[GPT 검수 — 윤문 대체 길(routing.json polish): 아래 같은 지시의 초고를 논리·숫자·중복·표현 기준으로 검수한다. '
                  '고칠 곳마다 원문·고친 문장·까닭을 낸다. 문장 전체 다듬기는 뮤즈가 따로 한다]\n\n')
GPT_CHECK_TAIL = ('\n\n[GPT 검수 자리 — 위 지시가 문장 전체를 다시 쓰라고 해도 너는 다시 쓰지 않는다. 고칠 곳 목록(원문·고친 문장·까닭)만 낸다]')
POLISH_NEW = []  # 이번 실행에 대체 길이 만든 파일(push_now가 이것만 담음)
GPT_CHECK_DROP = ('to', 'job', 'slot', 'seat', 'model', 'effort', 'key', 'redo', 'trial', 'not_before', 'chat_fallback', 'api_fallback')


def polish_alt_on(req):
    """윤문 일감(rules: polish)이고 배치표 polish.alt에 gpt·muse가 다 있으면 True — 12/12 21:06 석스님
    "안티그래비티 있을 때는 그걸로 하고 없으면 gpt, 뮤즈 써"(제미나이 채팅 대신)."""
    if req.get('rules') != 'polish':
        return False
    try:
        alt = json.load(open(ROUTING, encoding='utf-8')).get('jobs', {}).get('polish', {}).get('alt')
    except (OSError, ValueError) as e:
        print('배치표 polish 못 읽음 — 윤문 대체 길 끔:', type(e).__name__)
        return False
    parts = set(re.findall(r'[a-z_]+', alt.lower())) if isinstance(alt, str) else set()
    return {'gpt', 'muse'} <= parts


def to_polish_alt(req, why):
    """윤문 대체 길: 같은 지시로 GPT 검수 일감(req/<id>-gpt-check.json, 다음 실행에서 돎) + 뮤즈 윤문 일감(muse/req/m-<id>.md).
    이미 만들었으면 그 번호. 뮤즈 우편함이 아직 안 닿았어도(state post != ok) 파일은 써 둔다 — sync가 닿으면 보냄."""
    gid = req['id'] + '-gpt-check'
    p = os.path.join(REQ, gid + '.json')
    if not os.path.exists(p):
        g = {k: v for k, v in req.items() if k not in GPT_CHECK_DROP}
        g.update(id=gid, to='gpt', title=(req.get('title') or req['id']) + ' — GPT 검수(윤문 대체)',
                 prompt=GPT_CHECK_HEAD + req['prompt'] + GPT_CHECK_TAIL, polish_alt_of=req['id'], why=why[:160])
        os.makedirs(REQ, exist_ok=True)
        tmp = p + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:  # 끝까지 쓴 뒤 바꿔 넣음 — 잘린 파일이 남아 다음 실행이 건너뛰지 않게
            json.dump(g, f, ensure_ascii=False, indent=1)
        os.replace(tmp, p)
        POLISH_NEW.append(p)
    mid = to_muse(req, '윤문 대체 길(뮤즈 윤문) — ' + why)
    POLISH_NEW.append(os.path.join(MUSE_REQ, mid + '.md'))
    return gid, mid


def polish_alt_res(req, why, prev=None):
    gid, mid = to_polish_alt(req, why)
    msg = f'{why} → 윤문 대체 길: GPT 검수 {gid} + 뮤즈 윤문 {mid}' + ('' if muse_ok() else '(뮤즈 우편함 아직 안 닿음 — 닿으면 보냄)')
    return dict(prev or {}, error=msg, chat=True, route='muse+gpt(윤문 대체)')


def _run_one(who, fn, req, tmo):
    if who == 'gpt':  # 12/13 GPT 모델 지정(예 gpt-6.3-astra)이 최우선, 없으면 난이도 자동 선택(seoks_codex.py)
        fn = functools.partial(run_gpt, model=req.get('model') or None, task=gpt_task(req))
    if True:
        if who == 'claude':  # D줄은 req 통째로(모델 고르기·files 사본·규칙 순서)
            res = run_claude(req, req.get('want', 'json'), int(min(tmo, left() - 30)))
        elif who == 'muse':  # 뮤즈(O-hq-뮤즈통로 ④) — 파일만 쓰고 끝, 결과는 agent-post-sync가 core/agents/muse/out으로
            res = {'error': f'뮤즈 우편함으로 넘김(일감 {to_muse(req, "to: muse")}) — 결과는 core/agents/muse/out', 'chat': True, 'route': 'muse'}
        elif who == 'grok':  # 그록 CLI(검색 도구만) — req grok_approve면 그 목록 안에서 자동 승인
            res = run_grok(full_prompt(req), req.get('want', 'json'), int(min(tmo, left() - 30)), approve=bool(req.get('grok_approve')))
        elif who == 'api':  # 배치표 claude_api 자리
            res = run_api(req, req.get('want', 'json'), int(min(tmo, left() - 30)))
        elif who == 'gemini' and not req.get('trial') and req.get('chat_fallback', True) is not False and agy_gem_low(req) and polish_alt_on(req):
            res = polish_alt_res(req, f'agy 제미나이 주간 {AGY_FLOOR}% 아래')
        elif who == 'gemini' and not req.get('trial') and req.get('chat_fallback', True) is not False and agy_gem_low(req) and req.get('rules') == 'polish':
            # 윤문은 GPT(아스트라)에 보내지 않는다(12/14 석스님). 뮤즈 우편함은 뮤즈가 읽지 않아(보냄 31, 받음 0) 12/27부터 제미나이 채팅으로 — 늦게 와도 나간 판을 고치는 데 쓴다.
            # 뮤즈·피클은 polish_round.py의 원고 자리를 스스로 읽는다.
            res = {'error': f'agy 제미나이 주간 {AGY_POLISH_FLOOR}% 아래 → 제미나이 채팅으로 넘김(일감 {to_gemchat(req, "agy 주간 한도 — 윤문")})', 'chat': True, 'route': 'gemchat(윤문)'}
        elif who == 'gemini' and not req.get('trial') and req.get('chat_fallback', True) is not False and agy_gem_low(req):
            # 주간 한도가 바닥 가까우면 agy를 아껴 아침 발행·교차 확인 몫을 남긴다.
            # 12/12 17:08 석스님 "gpt는 유지 … 앞으로도 gpt 활용해": 채팅 통로는 느려(5분~1시간) 협의체·검토 마감을 놓쳤으므로
            # 깊은 조사(research)·유튜브가 아닌 일감은 GPT(Codex)로 먼저 돌리고, GPT도 안 되면 채팅으로.
            slow_ok = req.get('kind') == 'research' or 'youtu' in (req.get('prompt') or '')
            r_g = None if slow_ok else run_gpt(full_prompt(req), req.get('want', 'json'), int(min(tmo, left() - 30)), model=req.get('model') or None, task=gpt_task(req))
            if r_g and not r_g.get('error'):
                res = dict(r_g, route=f'gpt(agy 제미나이 주간 {AGY_FLOOR}% 아래 — 채팅 대신 GPT, 12/12 석스님 GPT 유지)')
            elif (req.get('kind') == 'research' and 'youtu' not in (req.get('prompt') or '') and muse_ok()
                  and now().date().isoformat() <= MUSE_TRIAL_END):
                # O-hq-뮤즈통로 ④ 1주 시험: 깊은 조사(유튜브 아님)는 제미나이 채팅 대신 뮤즈 우편함으로 — route에 표시
                res = {'error': f'agy 제미나이 주간 {AGY_FLOOR}% 아래 → 뮤즈로 넘김(일감 {to_muse(req, "agy 주간 한도 아낌 — 뮤즈 1주 시험")}, '
                                f'결과는 core/agents/muse/out)', 'chat': True, 'route': 'muse(1주 시험)'}
            else:
                res = {'error': f'agy 제미나이 주간 남은 양 {AGY_FLOOR}% 아래 → 제미나이 채팅으로 넘김(일감 {to_gemchat(req, "agy 주간 한도 아낌")})', 'chat': True}
        elif who == 'gemini':  # 모델 고르기(req model > kind 기본값)
            res = run_gemini(full_prompt(req), req.get('want', 'json'), int(min(tmo, left() - 30)), model=gemini_model(req),
                             api_ok=req.get('api_fallback') is not False, strict=bool(req.get('trial')))
        elif who == 'gpt' and req.get('files'):
            # 12/12 20:30 — Codex 읽기 전용 샌드박스는 셸이 막혀(bwrap) 파일을 못 읽는다 → files 본문을 지시문에 붙인다.
            # 지시문은 명령줄 인자 하나라 한 인자 상한(128KB) 아래로: GPT_INLINE.
            wdir, inl, skipped = claude_workspace(req, limit=GPT_INLINE)
            shutil.rmtree(wdir, ignore_errors=True)
            extra = ('[함께 준 파일 — 원본 그대로. 셸·저장소는 열 수 없으니 이 본문만 근거로]\n' + inl) if inl else ''
            if skipped:
                extra += '\n(빠진 파일: ' + ', '.join(skipped) + ')'
            res = fn(full_prompt(req, extra), req.get('want', 'json'), int(min(tmo, left() - 30)))
        else:
            res = fn(full_prompt(req), req.get('want', 'json'), int(min(tmo, left() - 30)))
        if who == 'gpt' and res.get('error') and (now().date().isoformat() > GPT_END or 'codex' in res['error'].lower() or '인증' in res['error']):
            gm = agy_gpt_model()  # 12/10 석스님 "안티그래비티 gpt 라인도" — 같은 GPT 계열이 있으면 그것 먼저
            if gm:
                r2 = run_gemini_cli(full_prompt(req), req.get('want', 'json'), int(min(tmo, max(60, left() - 30))), model=gm)
                if not r2.get('error'):
                    r2['route'] = f'agy-gpt({gm} — Codex 대신)'
                    return r2
            res = run_gemini_cli(full_prompt(req), req.get('want', 'json'), int(min(tmo, max(60, left() - 30))), model=gemini_model(req))
            if not res.get('error'):
                res['route'] = f'agy-gemini(GPT 대신 — GPT 구독 {GPT_END}까지)'
            elif left() > 180:  # 12/10 03:03 석스님 "여차하면 이거 바로바로 써" — Antigravity 'Claude and GPT' 줄의 Claude
                r3 = run_claude(req, req.get('want', 'json'), int(min(tmo, left() - 30)))
                if not r3.get('error'):
                    r3['route'] = 'agy-claude(GPT·agy 제미나이 다 안 됨)'
                    return r3
        if who == 'gemini' and res.get('error') and not req.get('trial') and req.get('chat_fallback', True) is not False:
            ep = err_path(req['id'], 'gemini')
            tries = (json.load(open(ep, encoding='utf-8')).get('tries', 0) if os.path.exists(ep) else 0) + 1
            hard = any(w in res['error'] for w in (' auth', ' quota', 'agy 명령 없음'))
            if (hard or tries >= MAX_TRY) and polish_alt_on(req):
                res = polish_alt_res(req, res['error'][:200], res)
            elif hard or tries >= MAX_TRY:
                res = dict(res, error=res['error'] + f' → 제미나이 채팅으로 넘김(일감 {to_gemchat(req, res["error"])})', chat=True)
        return res


# ───────────── 집 PC 먼저(core/home/README.md 2단계, 12/19 석스님) ─────────────
HOME_PICK_S = 40   # 집 일꾼은 req 커밋 뒤 이 안에서만 잡는다
HOME_LATE_S = 600  # 이만큼 지나도 결과가 없으면 서버가 밀린 것 — 집이 목록 뒤에서부터 비운다(서버는 앞에서부터)
HOME_WAIT_S = 55   # 서버는 req 커밋 뒤 이때까지 집 선점을 기다린다(실행 한 번에 한 번)
HOME_DIR = os.path.join(ROOT, 'core', 'home')


def home_on():
    try:
        return json.load(open(os.path.join(HOME_DIR, 'config.json'), encoding='utf-8')).get('tasks') is True
    except (OSError, ValueError):
        return False


def morning_word(req):
    words = set(re.split(r'[^a-z0-9가-힣]+', (str(req.get('id', '')) + ' ' + str(req.get('title', ''))).lower()))
    return bool(req.get('morning')) or any(k in words for k in MORNING_KEEP)


def home_ok(req, who):
    """집 PC가 맡아도 되는 (일감, 쪽) — gpt·gemini만, 아침 발행 일감·where: server·중복 막기(job+key) 일감·이미 한 번 실패한 것은 서버."""
    return (who in ('gpt', 'gemini') and req.get('where') != 'server' and not morning_word(req)
            and not (req.get('job') and req.get('key') not in (None, '')) and os.path.exists(os.path.join(REQ, req['id'] + '.json'))
            and not os.path.exists(err_path(req['id'], who)))


def req_age(rid):
    """req 파일이 마지막으로 커밋된 뒤 지난 초. 얕은 사본의 맨 끝 커밋이면(진짜 시각을 모름) 오래된 것으로 본다."""
    try:
        g = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', timeout=60).stdout.strip()
        ct, sha = g('log', '-1', '--format=%ct %H', '--', f'core/agents/tasks/req/{rid}.json').split()
        sh = os.path.join(ROOT, g('rev-parse', '--git-path', 'shallow'))
        if os.path.exists(sh) and sha in open(sh).read():
            return 1e9
        return time.time() - int(ct)
    except Exception:
        return 1e9


def home_key(rid, who):
    return f'agent-task-run-{rid}-{who}'


def home_claimed(req, who):
    """집 일꾼(by home-…)의 살아 있는 선점이 지금 사본에 있으면 True."""
    try:
        import claim as C
        c = C.load(home_key(req['id'], who), open(os.path.join(ROOT, 'core', 'claims', C.safe_key(home_key(req['id'], who)) + '.json'), encoding='utf-8').read())
        return bool(c) and str(c.get('by', '')).startswith('home') and C.alive(c)
    except Exception:
        return False


def home_took(req, who):
    """서버가 한 건을 시작하기 직전: 원격 최신에 집 선점이나 결과가 있으면 True(밀린 일감을 집이 뒤에서부터 비우므로). 못 보면 False."""
    if not os.environ.get('RUNNER_JOB') or not home_on() or not home_ok(req, who):
        return False
    try:
        import claim as C
        with GIT_LOCK:
            g = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', timeout=120)
            if g('fetch', '-q', 'origin', '+refs/heads/main:refs/seoks/home').returncode:
                return False
            rel = os.path.relpath(out_path(req['id'], who, req.get('want', 'json')), ROOT).replace(os.sep, '/')
            if g('cat-file', '-e', 'refs/seoks/home:' + rel).returncode == 0:
                return True
            c = C.load('', g('show', f"refs/seoks/home:core/claims/{C.safe_key(home_key(req['id'], who))}.json").stdout)
        return bool(c) and str(c.get('by', '')).startswith('home') and C.alive(c)
    except Exception:
        return False


def home_wait(items):
    """서버 짝: 집이 맡을 수 있는 새 일감이면 커밋 뒤 55초까지 한 번 기다렸다가 원격을 다시 받아, 집이 잡은(또는 이미 끝낸) 쪽을 뺀다.
    집 PC가 꺼져 있으면 선점이 없으니 55초 늦게 예전처럼. 아침 발행 일감만 있으면 기다리지 않는다."""
    if not os.environ.get('RUNNER_JOB') or not home_on() or not any(home_ok(r, w) for r, w in items):
        return items
    first = {(r['id'], w) for r, w in items}
    if any(not home_ok(r, w) and morning_word(r) for r, w in items):
        print('아침 발행 일감이 섞여 있어 집 PC를 기다리지 않음')
    else:
        s = max([0] + [HOME_WAIT_S - req_age(r['id']) for r, w in items if home_ok(r, w)])
        if s > 0:
            print(f'집 PC 먼저 — {min(s, HOME_WAIT_S):.0f}초 기다림')
            time.sleep(min(s, HOME_WAIT_S))
    for a in (['fetch', '-q', 'origin', 'main'], ['merge', '-q', '--ff-only', 'FETCH_HEAD']):
        try:
            subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, timeout=120)
        except Exception as e:
            print('집 선점 확인용 허브 받기 실패(가진 것으로 봄):', type(e).__name__)
            break
    out = []
    for r, w in todo():
        if home_claimed(r, w):
            print(r['id'], w, '건너뜀 — 집 PC가 돌리는 중')
        elif (r['id'], w) in first:   # 기다리는 사이 새로 올라온 것은 다음 실행(감시)이 — 집이 먼저 볼 틈을 준다
            out.append((r, w))
    return out


OVERDUE_GRACE_MIN = 10   # 작업실 '멈춤 의심'과 같은 기준(시한+10분, build_state STUCK_GRACE_MIN)
STALE_H = 24             # 12/21 석스님 채택 — 받은 지 하루 넘게 결과 없는 일감은 not_before·집 PC 선점과 상관없이 오류로 닫음
PARK_DAYS = 30           # not_before가 이만큼 넘게 먼 날(예: 2099 — 석스님 PC CLI로 돌린다는 '세워 둠')이면 미루기로 보지 않음


def close_overdue():
    """12/19 작업실 점검 ② — 시한(timeout_min)+10분이 지나도 결과·실패 기록이 없는 일감을 err.json(까닭: 시한 넘김)으로 닫는다.
    네온 주간 한도 바닥 때 out에도 err에도 없이 몇 시간 '멈춤 의심'으로 남던 것. 집 PC가 살아 있는 선점으로 돌리는 중이면 두고,
    아침 발행 창에는 닫지 않으며(그 창에 미뤄진 일감은 08:45부터 다시 셈), not_before가 있으면 그 뒤부터 센다. 닫은 것은 다시 안 돈다(tries=MAX_TRY)."""
    closed = []
    t = now()
    for p in sorted(glob.glob(os.path.join(REQ, '*.json'))):
        try:
            req = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        rid = req.get('id') or os.path.splitext(os.path.basename(p))[0]
        req['id'] = rid
        if morning_hold(req):
            continue
        got, unsure = None, False
        try:
            got = parse_time(req['made']) if req.get('made') else None
        except Exception:
            got = None
        if got is None:
            age = req_age(rid)
            if age < 1e9:
                got = t - dt.timedelta(seconds=age)
            else:   # 얕은 사본 등으로 커밋 시각을 모르면 id 앞 날짜·시각으로(시각이 없으면 그다음 날 0시 — 늦게 잡아 일찍 닫지 않게)
                m = re.match(r'(20\d{6})(?:-(\d{4})(?!\d))?', rid)
                if not m:
                    continue
                got = dt.datetime.strptime(m.group(1) + (m.group(2) or '0000'), '%Y%m%d%H%M').replace(tzinfo=t.tzinfo)
                if not m.group(2):
                    got += dt.timedelta(days=1)
                    unsure = True
        made, parked = got, unsure
        try:
            nb = parse_time(req['not_before']) if req.get('not_before') else None
            if nb and nb - t >= dt.timedelta(days=PARK_DAYS):
                parked = True   # 세워 둔 일감 — 시한으로는 안 닫고 하루 규칙만
            elif nb:
                got = max(got, nb)
        except Exception:
            pass
        stale = t - made >= dt.timedelta(hours=STALE_H)
        if got.weekday() in (1, 2, 3, 4, 5) and 4 * 60 + 40 <= got.hour * 60 + got.minute < 8 * 60 + 45 and not req.get('morning'):
            got = got.replace(hour=8, minute=45, second=0, microsecond=0)   # 아침 창에 받은 일감은 창이 끝난 뒤부터
        tmo = int(req.get('timeout_min') or 20)
        if not stale and (parked or t - got < dt.timedelta(minutes=tmo + OVERDUE_GRACE_MIN)):
            continue
        to = req.get('to', 'both')
        for who in (['gpt', 'gemini'] if to == 'both' else list(dict.fromkeys(to)) if isinstance(to, list) else [to]):
            if who not in ('gpt', 'gemini', 'claude', 'api', 'grok', 'muse'):
                continue
            if os.path.exists(out_path(rid, who, req.get('want', 'json'))) or os.path.exists(err_path(rid, who)) or (home_claimed(req, who) and not stale):
                continue
            over = int((t - got).total_seconds() // 60)
            json.dump({'id': rid, 'to': who, 'title': req.get('title'), 'job': req.get('job'), 'kind': req.get('kind'),
                       'error': (f'하루 넘김 — 받은 뒤 {int((t - made).total_seconds() // 3600)}시간 동안 결과 없음(not_before·선점과 상관없이 {STALE_H}시간)' if stale and (parked or req.get('not_before') or home_claimed(req, who))
                                 else f'시한 넘김 — 받은 뒤 {over}분 동안 결과 없음(시한 {tmo}분+{OVERDUE_GRACE_MIN}분)'), 'why': 'stale' if stale else 'timeout',
                       'tries': MAX_TRY, 'finished': t.isoformat(timespec='seconds')},
                      open(err_path(rid, who), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            closed.append(f'{rid}.{who}')
    if closed:
        print('시한 넘김으로 닫음:', ', '.join(closed))
        push_now(f'일감 통로: 시한 넘김 {len(closed)}건 닫음 {t.strftime("%m/%d %H:%M")}')
    return closed


def main():
    if '--council' in sys.argv:  # 자산관리사 협의체 제미나이 자리 — 비공개 장부 wealth/council-req → council-out(12/10, council.py)
        import council
        return council.main(sys.argv)
    os.makedirs(OUT, exist_ok=True)
    if '--check' not in sys.argv:
        close_overdue()   # 12/19 작업실 점검 ② ⑴
    items = [(r, w) for r, w in todo() if not home_claimed(r, w)]
    if '--check' in sys.argv:  # 실행기 skip_if: 할 일이 없으면(집 PC가 돌리는 중인 것 빼고) 0(건너뜀), 있으면 1
        sys.exit(1 if items else 0)
    if not items:
        print('할 일 없음')
        return
    items = home_wait(items)
    by = {k: [r for r, w in items if w == k] for k in ('gpt', 'gemini', 'claude', 'api', 'grok', 'muse')}
    ths = [threading.Thread(target=lane, args=(w, js)) for w, js in by.items() if js]
    for t in ths:
        t.start()
    for t in ths:
        t.join()
    requeue()


def requeue():
    """다음 회차로 넘긴 일감이 있으면 실행기 줄에 다시 세운다(감시는 req가 바뀔 때만 깨우므로 안 세우면 다음 정시까지 멈춤)."""
    root, job = os.environ.get('RUNNER_ROOT'), os.environ.get('RUNNER_JOB')
    if not LATER or not root or not job:
        return False
    try:
        os.makedirs(os.path.join(root, 'state', 'queue'), exist_ok=True)
        with open(os.path.join(root, 'state', 'queue', job), 'w') as f:
            f.write(now().isoformat())
        print('줄에 다시 세움:', ', '.join(LATER))
        return True
    except OSError as e:
        print('줄 세우기 실패(다음 정시에 이어서):', type(e).__name__)
        return False


if __name__ == '__main__':
    main()
