"""제미나이 CLI 먼저 → 안 되면 API (news-data tools/ 에 그대로 넣는 한 파일).

석스님 2026-12-08 14:06 "제미나이 일은 가능하다면 cli로 쓰도록 해" — 구독(Gemini 계정 C) 몫을 먼저,
CLI가 없거나·로그인이 안 됐거나·한도·형식 오류면 각 파일이 원래 쓰던 API 함수로 넘어간다.
허브 core/agents/tasks/run.py 의 run_gemini_cli·run_gemini 꼴을 옮긴 것(시간 예산 left()만 뺌).

쓰는 법(각 파일에 세 줄):
    from gemini_cli_first import cli_first
    res, route = cli_first(prompt, lambda: <원래 API 부르는 식>, want='text'|'json', need_sources=True|False)
    <결과 기록>['route'] = route          # 'cli' 또는 'api(CLI 안 됨: …)'
환경: GEMINI_ROUTE=api 면 CLI를 건너뛴다. GEMINI_CLI_TIMEOUT(초, 기본 300).
"""
import json, os, re, shutil, subprocess, tempfile

KEY_ENVS = ('GEMINI_API_KEY', 'GEMINI_RESEARCH_KEY', 'GOOGLE_API_KEY')
CLI_QUOTA = ('429', 'quota', 'resource_exhausted', 'rate limit', 'ratelimit', 'exhausted')
CLI_AUTH = ('login', 'auth', 'credential', 'oauth', 'sign in', 'unauthenticated', 'permission_denied')
SRC_LINE = '\n\n근거 주소(URL)를 함께 적어 줘 — 답 끝에 "출처:" 아래 한 줄에 하나씩.'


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


def sources_from(text):
    """CLI는 grounding 칸이 없으니 답 속 주소를 근거로 모은다."""
    seen, out = set(), []
    for u in re.findall(r'https?://[^\s)\]>"\']+', text or ''):
        u = u.rstrip('.,;')
        if u not in seen:
            seen.add(u)
            out.append({'title': None, 'uri': u})
    return out


def run_cli(prompt, want='text', timeout_s=300):
    work = tempfile.mkdtemp()
    env = {k: v for k, v in os.environ.items() if k not in KEY_ENVS}  # 키를 빼야 구독 로그인으로 돈다
    exe = shutil.which('gemini', path=env.get('PATH')) or os.path.expanduser('~/.local/bin/gemini')
    try:
        r = subprocess.run([exe, '-p', prompt, '-o', 'json'], cwd=work, env=env,
                           capture_output=True, text=True, timeout=timeout_s)
    except FileNotFoundError:
        return {'error': 'gemini 명령 없음', 'why': 'none'}
    except subprocess.TimeoutExpired:
        return {'error': f'CLI {timeout_s}초 넘음', 'why': 'timeout'}
    finally:
        shutil.rmtree(work, ignore_errors=True)
    low = (r.stderr or '').lower() + (r.stdout or '').lower()[-2000:]
    txt, stats = r.stdout or '', {}
    try:
        j = json.loads(txt)
        txt, stats = j.get('response') or '', j.get('stats') or {}
        if j.get('error'):
            low += json.dumps(j['error']).lower()
    except ValueError:
        pass
    if r.returncode != 0 or not txt.strip():
        why = 'quota' if any(w in low for w in CLI_QUOTA) else 'auth' if any(w in low for w in CLI_AUTH) else 'fail'
        tail = [l for l in (r.stderr or '').splitlines() if 'token' not in l.lower() and 'key' not in l.lower()][-3:]
        return {'error': f'CLI rc={r.returncode} {why}: ' + ' | '.join(tail)[-240:], 'why': why}
    models = list(((stats.get('models') or {}) if isinstance(stats, dict) else {}).keys())
    extra = {'model': 'gemini-cli' + (f':{models[0]}' if models else ''), 'route': 'cli',
             'grounding': sources_from(txt)}
    if want == 'json':
        data = jfrom(txt)
        if data is None:
            return {'error': 'CLI: JSON 없음', 'why': 'format'}
        return dict(extra, data=data)
    return dict(extra, text=txt.strip())


def cli_first(prompt, api_call, want='text', need_sources=False, timeout_s=None):
    """CLI 먼저. 성공이면 (CLI 결과 dict, 'cli'), 아니면 (api_call() 그대로, 'api(CLI 안 됨: …)').
    CLI 결과 dict: text 또는 data, model, grounding(답 속 주소), route."""
    if os.environ.get('GEMINI_ROUTE', 'cli') == 'api':
        return api_call(), 'api(GEMINI_ROUTE=api)'
    t = timeout_s or int(os.environ.get('GEMINI_CLI_TIMEOUT', '300'))
    res = run_cli(prompt + (SRC_LINE if need_sources else ''), want, t)
    if not res.get('error'):
        return res, 'cli'
    return api_call(), f'api(CLI 안 됨: {res["error"][:120]})'
