"""GPT·제미나이 일감 통로(서버 작업 agent-tasks — 선생님 2026-12-07 20:17 "gemini, gpt 다 연산력이 남아. 동시에 시킬 수 있는 것들은 시켜서 빠르게").

req/<id>.json 마다 out/ 에 결과가 없는 쪽(gpt·gemini)을 돌려 out/<id>.<gpt|gemini>.<json|md> 에 쓴다.
  req 모양: {"id": "20261208-gem-events", "to": "gpt"|"gemini"|"both", "title": "...", "prompt": "...",
            "want": "json"|"md", "not_before": "2026-12-08T06:20+09:00"(선택), "timeout_min": 20(선택)}
- Gemini = API + google_search(모델은 xcheck와 같은 방식으로 고름), GPT = Codex CLI 읽기 전용 + 웹 검색 + 마지막 답.
- 두 쪽을 동시에 돌리고(Gemini 줄 하나·GPT 줄 하나), 한 건이 끝날 때마다 그 자리에서 커밋·푸시한다(서버 실행기 안에서만).
- not_before 가 아직이면 건너뜀(다음 실행 — 감시·once·kick — 에서 줍는다).
- 실패하면 out/<id>.<쪽>.err.json 에 남기고 다음 실행에서 한 번 더(최대 MAX_TRY번). 성공 결과가 있으면 다시 돌리지 않는다.
  python3 core/agents/tasks/run.py          할 일 모두 돌림
  python3 core/agents/tasks/run.py --check  할 일이 없으면 0, 있으면 1(실행기 skip_if)
표준 라이브러리만. 키 값은 출력하지 않는다(환경 변수 이름만).
"""
import datetime as dt, glob, json, os, re, shutil, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
REQ, OUT = os.path.join(HERE, 'req'), os.path.join(HERE, 'out')
KST = dt.timezone(dt.timedelta(hours=9))
GEM_BASE = 'https://generativelanguage.googleapis.com/v1beta'
BUDGET_S = int(os.environ.get('AGENT_TASKS_BUDGET_S', str(36 * 60)))  # 실행기 한도 40분보다 조금 짧게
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


def full_prompt(req):
    want = req.get('want', 'json')
    if req.get('rules') == 'review':  # 두 번째 시각(2026-12-08 석스님) — core/tools/second_opinion.py
        return req['prompt'].rstrip() + RULES_REVIEW
    if req.get('rules') == 'polish':  # 석스 브리프 윤문(2026-12-08 석스님) — 조사 규칙(출처 칸 채우기) 대신
        return req['prompt'].rstrip() + RULES_POLISH
    return req['prompt'].rstrip() + RULES + (RULES_JSON if want == 'json' else RULES_MD)


# ───────────── GPT (Codex CLI) ─────────────
def run_gpt(prompt, want, timeout_s):
    """xcheck.py 와 같은 길: 읽기 전용 샌드박스 + 웹 검색 + --output-last-message(CLI가 직접 씀)."""
    work = tempfile.mkdtemp()
    subprocess.run(['git', 'init', '-q'], cwd=work)
    last = os.path.join(work, 'last.txt')
    base = ['codex', 'exec', '--skip-git-repo-check', '-s', 'read-only', '-c', 'tools.web_search=true']
    try:
        r = subprocess.run(base + ['--output-last-message', last, prompt], cwd=work, capture_output=True, text=True, timeout=timeout_s)
        if r.returncode != 0 and 'output-last-message' in (r.stderr or ''):
            r = subprocess.run(base + [prompt], cwd=work, capture_output=True, text=True, timeout=timeout_s)
        txt = open(last, encoding='utf-8').read() if os.path.exists(last) else r.stdout
        if want == 'json':
            data = jfrom(txt) or jfrom(r.stdout)
            if data is None:
                tail = [l for l in (r.stdout + r.stderr).splitlines() if 'token' not in l.lower() and 'key' not in l.lower()][-4:]
                return {'error': f'JSON 없음(rc={r.returncode}): ' + '\n'.join(tail)[-300:]}
            return {'data': data, 'model': 'codex'}
        if not (txt or '').strip():
            return {'error': f'빈 답(rc={r.returncode})'}
        return {'text': txt.strip(), 'model': 'codex'}
    except FileNotFoundError:
        return {'error': 'codex 명령 없음'}
    except subprocess.TimeoutExpired:
        return {'error': f'{timeout_s}초 넘음'}
    except Exception as e:
        return {'error': f'{type(e).__name__}: {str(e)[:200]}'}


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


def run_gemini_cli(prompt, want, timeout_s, model=None):
    work = tempfile.mkdtemp()
    env = {k: v for k, v in os.environ.items() if k not in ('GEMINI_API_KEY', 'GEMINI_RESEARCH_KEY', 'GOOGLE_API_KEY')}
    exe = shutil.which('agy') or os.path.expanduser('~/.local/bin/agy')
    if not os.path.exists(exe):
        return {'error': 'agy 명령 없음', 'why': 'none'}
    try:  # 키를 빼야 API 키가 아니라 구글 계정(구독) 로그인으로 돈다
        args = ['-p', prompt, '--output-format', 'json', '--print-timeout', f'{max(60, timeout_s - 30)}s'] + (['--model', model] if model else [])
        r = subprocess.run(agy_cmd(args),
                           cwd=work, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return {'error': f'agy {timeout_s}초 넘음', 'why': 'timeout'}
    low = (r.stderr or '').lower() + (r.stdout or '').lower()[-2000:]
    txt, usage = r.stdout or '', None
    try:
        j = json.loads(txt)
        if isinstance(j, dict):
            usage = j.get('usage')
            model = j.get('model') or model
            txt = j.get('result') or j.get('response') or j.get('text') or j.get('output') or ''
            if isinstance(txt, (dict, list)):
                txt = json.dumps(txt, ensure_ascii=False)
            if j.get('error') or j.get('is_error'):
                low += json.dumps(j, ensure_ascii=False).lower()[:2000]
    except ValueError:
        pass
    if r.returncode != 0 or not str(txt).strip():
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


AGY_CLAUDE = os.environ.get('AGY_CLAUDE_MODEL', 'claude-opus-5-5-high')
GPT_END = '2026-12-21'


def run_claude(prompt, want, timeout_s):
    """Antigravity 구독 안의 Claude 몫(12/8 16:58 확인 — Opus·Sonnet 5.5). 구독 A·B와 따로 도는 연산(D 줄)."""
    res = run_gemini_cli(prompt, want, timeout_s, model=AGY_CLAUDE)
    if not res.get('error'):
        res['route'] = 'agy-claude'
    return res


def run_gemini(prompt, want, timeout_s):
    if os.environ.get('GEMINI_ROUTE', 'cli') != 'api':
        res = run_gemini_cli(prompt, want, min(timeout_s, max(120, int(left()) - 90)))
        if not res.get('error'):
            return res
        cli_err = res['error']
        if left() < 90:
            return {'error': cli_err + ' / API로 넘길 시간 없음'}
    else:
        cli_err = 'GEMINI_ROUTE=api'
    res = run_gemini_api(prompt, want, timeout_s)
    if not res.get('error'):
        res['route'] = f'api(CLI 안 됨: {cli_err[:120]})'
    return res


# ───────────── 쓰기·올리기 ─────────────
def out_path(rid, who, want):
    return os.path.join(OUT, f'{rid}.{who}.{"json" if want == "json" else "md"}')


def err_path(rid, who):
    return os.path.join(OUT, f'{rid}.{who}.err.json')


def write_result(req, who, res, t_start):
    rid, want = req['id'], req.get('want', 'json')
    meta = {'id': rid, 'to': who, 'title': req.get('title'), 'model': res.get('model'), 'route': res.get('route'),
            'started': t_start.isoformat(timespec='seconds'), 'finished': now().isoformat(timespec='seconds')}
    if res.get('error'):
        ep = err_path(rid, who)
        old = json.load(open(ep, encoding='utf-8')) if os.path.exists(ep) else {}
        json.dump(dict(meta, error=res['error'], tries=old.get('tries', 0) + 1), open(ep, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        return f'{rid}.{who} 실패: {res["error"][:160]}'
    if want == 'json':
        body = dict(meta, grounding=res.get('grounding'), queries=res.get('queries'), result=res['data'])
        json.dump(body, open(out_path(rid, who, want), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    else:
        head = (f'<!-- 일감 {rid} · {who} · 모델 {meta["model"]} · {meta["started"]} → {meta["finished"]} -->\n'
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
        with open(os.path.join(OUT, '_eval.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
    except Exception:
        pass
    return f'{rid}.{who} 끝'


def push_now(msg):
    """서버(실행기 안)에서만: 한 건이 끝나면 다른 쪽을 기다리지 않고 바로 올린다. 실패해도 계속(마지막 커밋은 실행기가)."""
    if not os.environ.get('RUNNER_JOB'):
        return
    with GIT_LOCK:
        g = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, timeout=120)
        br = (g('symbolic-ref', '--short', 'HEAD').stdout or '').strip() or 'main'
        g('add', '-A', 'core/agents/tasks/out')
        if g('diff', '--cached', '--quiet').returncode == 0:
            return
        g('commit', '-qm', msg)
        for _ in range(3):
            g('pull', '--rebase', '--autostash', '-q', 'origin', br)
            if g('push', '-q', 'origin', f'HEAD:{br}').returncode == 0:
                print('올림:', msg)
                return
            time.sleep(5)
        print('바로 올리기 실패(마지막에 실행기가 올림):', msg)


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
        if not req.get('prompt'):
            print(req['id'], '프롬프트 없음 — 건너뜀')
            continue
        if req.get('not_before'):
            try:
                if now() < parse_time(req['not_before']):
                    print(req['id'], '아직 때가 아님(not_before', req['not_before'] + ')')
                    continue
            except ValueError:
                print(req['id'], 'not_before 형식 틀림 — 그냥 돌림')
        to = req.get('to', 'both')
        for who in (['gpt', 'gemini'] if to == 'both' else [to]):
            if who not in ('gpt', 'gemini', 'claude'):
                continue
            if os.path.exists(out_path(req['id'], who, req.get('want', 'json'))):
                continue
            ep = err_path(req['id'], who)
            if os.path.exists(ep) and json.load(open(ep, encoding='utf-8')).get('tries', 0) >= MAX_TRY:
                continue
            items.append((req, who))
    return items


def lane(who, jobs):
    fn = {'gpt': run_gpt, 'gemini': run_gemini, 'claude': run_claude}[who]
    for req in jobs:
        tmo = int(req.get('timeout_min', 20)) * 60
        if left() < min(tmo, 300):
            print(req['id'], who, '시간 예산이 모자라 다음 실행으로 미룸')
            continue
        t_start = now()
        res = fn(full_prompt(req), req.get('want', 'json'), int(min(tmo, left() - 30)))
        if who == 'gpt' and res.get('error') and (now().date().isoformat() > GPT_END or 'codex' in res['error'].lower() or '인증' in res['error']):
            res = run_gemini_cli(full_prompt(req), req.get('want', 'json'), int(min(tmo, max(60, left() - 30))))
            if not res.get('error'):
                res['route'] = f'agy-gemini(GPT 대신 — GPT 구독 {GPT_END}까지)'
        msg = write_result(req, who, res, t_start)
        print(msg)
        push_now(f'일감 통로: {msg} {now().strftime("%m/%d %H:%M")}')


def main():
    os.makedirs(OUT, exist_ok=True)
    items = todo()
    if '--check' in sys.argv:  # 실행기 skip_if: 할 일이 없으면 0(건너뜀), 있으면 1
        sys.exit(1 if items else 0)
    if not items:
        print('할 일 없음')
        return
    by = {k: [r for r, w in items if w == k] for k in ('gpt', 'gemini', 'claude')}
    ths = [threading.Thread(target=lane, args=(w, js)) for w, js in by.items() if js]
    for t in ths:
        t.start()
    for t in ths:
        t.join()


if __name__ == '__main__':
    main()
