#!/usr/bin/env python3
"""서버 AI 통로(12/30 07:17 석스님 "오픈 ai, 구글 키도 다 서버에 넣어두고 필요한것에 하나씩 쓰자.. 각 프로그램별로 각자 가지고 있지 말고").

앱은 키 없이 여기에 부탁하고, 통로가 키를 골라 회사로 보내고, 앱마다 쓴 돈과 횟수를 센다. 127.0.0.1에서만 듣는다.

  POST /v1/messages                                 Claude 모양 그대로(흘려받기 됨). 앱의 첫 회사가 openai면 같은 모양으로 바꿔 답한다
  POST /openai/v1/responses                         오픈AI 모양 그대로(흘려받기 없음)
  POST /openai/v1/embeddings                        검색용 벡터
  POST /google/v1beta/models/<모델>:generateContent  구글 모양 그대로
  GET  /health · GET /status                        살아 있나 · 남은 돈과 앱별 쓴 돈(키 값 없음)

앱 알아보기: 부른 프로그램의 서버 사용자(/proc/net/tcp의 uid). 한 사용자가 여러 앱이면 머리말 x-seoks-app.
한도에 닿으면 402와 "usage limit"이 든 글. 질문과 답은 어디에도 남기지 않는다. 앱 표는 apps.json, 읽는 법은 README.md.
"""
import calendar, datetime as dt, json, os, pwd, re, sys, threading, time, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import claude_api as CA  # noqa: E402  예산판, 등급, 클로드 가격은 이미 있는 것을 쓴다

PORT = int(os.environ.get('GATE_PORT') or 8860)
STATE = os.environ.get('GATE_STATE') or '/srv/seoks/state/ai-gate'
KEYS = os.environ.get('GATE_KEYS') or '/run/seoks-ai/keys.env'
APPS = os.environ.get('GATE_APPS') or os.path.join(HERE, 'apps.json')
UP = {'claude': os.environ.get('GATE_UP_CLAUDE') or 'https://api.anthropic.com',
      'openai': os.environ.get('GATE_UP_OPENAI') or 'https://api.openai.com',
      'google': os.environ.get('GATE_UP_GOOGLE') or 'https://generativelanguage.googleapis.com'}
MAX_BODY = 16_000_000
EMBED = 'text-embedding-3-small'
DEAD_SEC = 600          # 거절된 키는 10분 동안 건너뛴다
SEARCH_USD = 0.01       # 클로드 웹 검색 한 번
LOCK = threading.RLock()
DEAD = {}               # (키 이름, 값의 해시) → 다시 볼 시각
NO = {}                 # 같은 열쇠 → (회사가 거절한 까닭, 이 시각이 지나면 잊음). 그 키로 답을 받으면 지운다


class Stop(Exception):
    def __init__(self, code, kind, msg):
        super().__init__(msg)
        self.code, self.kind = code, kind


def cfg():
    with open(APPS, encoding='utf-8') as f:
        return json.load(f)


def keys():
    """통로만 읽는 키 파일. 값은 찍지도 돌려주지도 않는다."""
    out = {}
    try:
        with open(KEYS, encoding='utf-8') as f:
            for ln in f:
                n, eq, v = ln.strip().partition('=')
                if eq and v.strip('\'"'):
                    out[n] = v.strip('\'"')
    except OSError:
        pass
    return out


# ── 장부: <STATE>/ledger/<달>.jsonl. 금액과 토큰 수만 ──
def ledger(month):
    return os.path.join(STATE, 'ledger', month + '.jsonl')


def rows(month):
    out = []
    try:
        with open(ledger(month), encoding='utf-8') as f:
            for ln in f:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def write(row):
    with LOCK:
        os.makedirs(os.path.join(STATE, 'ledger'), exist_ok=True)
        with open(ledger(row['at'][:7]), 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')


def cycle(day, t=None):
    """크레딧이 새로 차는 날부터의 시작 시각."""
    t = t or CA.now()
    y, m = t.year, t.month
    d = min(day, calendar.monthrange(y, m)[1])
    if t.day < d:
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
        d = min(day, calendar.monthrange(y, m)[1])
    return t.replace(year=y, month=m, day=d, hour=0, minute=0, second=0, microsecond=0)


def spent_since(engine, start):
    t = CA.now()
    months = sorted({start.strftime('%Y-%m'), t.strftime('%Y-%m')})
    s = start.isoformat(timespec='seconds')
    return sum(r.get('usd') or 0 for m in months for r in rows(m) if r.get('engine') == engine and r['at'] >= s)


def who(port, c, want):
    """부른 쪽 포트 → 서버 사용자 → 앱 이름. 표에 없으면 403."""
    uid = None
    for p in ('/proc/net/tcp', '/proc/net/tcp6'):
        try:
            with open(p) as f:
                next(f)
                for ln in f:
                    x = ln.split()
                    if int(x[1].rsplit(':', 1)[1], 16) == port and int(x[2].rsplit(':', 1)[1], 16) == PORT:
                        uid = int(x[7])
        except OSError:
            pass
    try:
        user = pwd.getpwuid(uid).pw_name if uid is not None else ''
    except KeyError:
        user = ''
    mine = {n: a for n, a in c['apps'].items() if user in a['users']}
    if want:
        if want not in mine:
            raise Stop(403, 'permission_error', f'앱 {want[:20]}은 이 사용자의 표에 없음')
        return want
    if len(mine) > 1:
        mine = {n: a for n, a in mine.items() if a.get('default')}
    if len(mine) != 1:
        raise Stop(403, 'permission_error', '통로 표에 없는 프로그램')
    return next(iter(mine))


def check_app(name, a):
    if not a.get('on'):
        raise Stop(402, 'billing_error', f'usage limit: 앱 {name}은 통로에서 꺼 둠')
    t = CA.now()
    mine = [r for r in rows(t.strftime('%Y-%m')) if r.get('app') == name]
    if sum(r.get('usd') or 0 for r in mine) >= a['month_usd']:
        raise Stop(402, 'billing_error', f'usage limit: 앱 {name}의 이달 몫을 다 씀')
    if a.get('day_usd') and sum(r.get('usd') or 0 for r in mine if r['at'][:10] == t.strftime('%Y-%m-%d')) >= a['day_usd']:
        raise Stop(402, 'billing_error', f'usage limit: 앱 {name}의 오늘 돈을 다 씀')
    if sum(1 for r in mine if r['at'][:10] == t.strftime('%Y-%m-%d')) >= a['day_calls']:
        raise Stop(402, 'billing_error', f'usage limit: 앱 {name}의 오늘 횟수를 다 씀')


def engine_keys(engine, c):
    """지금 써도 되는 [(이름, 값)]. 돈 한도를 넘었거나 키가 없으면 빈 목록."""
    e = c['engines'][engine]
    if not e.get('on'):
        return []
    have = keys()
    if engine == 'claude':
        CA.budget()
        s = CA.spent()
        cand = [(n, have.get(env)) for n, env in CA.KEYS if s[n] < CA.KEY_CAP[n]]
    else:
        if spent_since(engine, cycle(e['cycle_day'])) >= e['cap_usd']:
            return []
        cand = [(n, have.get(n)) for n in e['keys']]
    return [(n, v) for n, v in cand if v and DEAD.get((n, hash(v)), 0) < time.time()]


def next_key(code, body):
    """다른 키로 넘길 오류인가. 넘기면 그 키는 잠깐 쉰다."""
    return code in (401, 402, 403) or CA._credit_error(code, body) or (code == 429 and 'quota' in (body or '').lower())


def refused(code, body, engine=''):
    """회사가 거절한 까닭(사람 말)과 그 말을 믿을 끝 시각. 달 한도는 다음 달 1일, 그 밖은 하루."""
    t, low = CA.now(), (body or '').lower()
    if code == 401:
        why = '키가 무효라고 함'
    elif 'spending cap' in low or 'usage limit' in low:   # 클로드는 세계 표준시 1일 0시(한국 9시)에 풀림. 답 글에 날짜가 있으면 그날
        m = re.search(r'regain access on (\d{4}-\d\d-\d\d)', low)
        z = ZoneInfo('America/Los_Angeles') if engine == 'google' else dt.timezone.utc   # 구글의 달 한도는 미국 서부 1일 0시(한국 17시, 여름 16시)에 풀림
        nxt = dt.datetime.fromisoformat(m[1]) if m else (t.astimezone(z).replace(day=1) + dt.timedelta(days=32)).replace(day=1)
        nxt = nxt.replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=z)
        return '회사에 걸어 둔 이달 한도를 다 썼다고 함', nxt.timestamp()
    elif 'credit' in low or 'quota' in low or code == 402:
        why = '크레딧이나 할당량이 모자란다고 함'
    else:
        why = f'회사가 거절함({code})'
    return why, time.time() + 86400


def price(engine, model, u, c):
    p = CA.PRICES.get(model) if engine == 'claude' else c['prices'].get(model)
    if engine == 'claude':
        i, o = u.get('input_tokens') or 0, u.get('output_tokens') or 0
        cw, cr = u.get('cache_creation_input_tokens') or 0, u.get('cache_read_input_tokens') or 0
        extra = SEARCH_USD * ((u.get('server_tool_use') or {}).get('web_search_requests') or 0)
    elif engine == 'openai' and model == EMBED:
        i = u.get('prompt_tokens') or u.get('total_tokens') or 0
        o = cw = cr = extra = 0
    elif engine == 'openai':
        d = u.get('input_tokens_details') or {}
        cr, cw = d.get('cached_tokens') or 0, d.get('cache_write_tokens') or 0
        i, o, extra = max(0, (u.get('input_tokens') or 0) - cr - cw), u.get('output_tokens') or 0, 0
    else:
        cr, cw, extra = u.get('cachedContentTokenCount') or 0, 0, 0
        i = max(0, (u.get('promptTokenCount') or 0) - cr) + (u.get('toolUsePromptTokenCount') or 0)   # 연 주소의 글도 읽은 값으로 셈
        o = (u.get('candidatesTokenCount') or 0) + (u.get('thoughtsTokenCount') or 0)
    return i, o, cw, cr, (i * p['in'] + o * p['out'] + cw * p['cw'] + cr * p['cr']) / 1e6 + extra


def log(app, engine, key, model, u, c):
    i, o, cw, cr, usd = price(engine, model, u or {}, c)
    write({'at': CA.now().isoformat(timespec='seconds'), 'app': app, 'job': 'gate', 'label': 'gate', 'engine': engine, 'model': model,
           'key': key, 'bucket': 'gyeol-ai' if app == 'gyeol' else 'ask', 'batch': False, 'in': i, 'out': o, 'cw': cw, 'cr': cr, 'usd': round(usd, 8 if model == EMBED else 6)})


def open_up(engine, path, body, headers, c):
    """키를 차례로 써서 회사에 보낸다. (응답, 키 이름). 쓸 키가 없으면 Stop."""
    last = None
    for name, val in engine_keys(engine, c):
        h = {'content-type': 'application/json'}
        if engine == 'claude':
            h.update({'x-api-key': val, 'anthropic-version': headers.get('anthropic-version') or CA.VER})
            if headers.get('anthropic-beta'):
                h['anthropic-beta'] = headers['anthropic-beta']
        else:
            h.update({'authorization': 'Bearer ' + val} if engine == 'openai' else {'x-goog-api-key': val})
        try:
            r = urllib.request.urlopen(urllib.request.Request(UP[engine] + path, data=json.dumps(body).encode(), headers=h, method='POST'), timeout=300)
            NO.pop((name, hash(val)), None)
            return r, name
        except urllib.error.HTTPError as e:
            msg = e.read(4000).decode('utf-8', 'replace')
            last = (e.code, msg)
            if not next_key(e.code, msg):
                raise Stop(e.code, 'api_error', re.sub(r'(sk-|AIza)[\w-]+', '키', msg)[:400])
            DEAD[(name, hash(val))] = time.time() + DEAD_SEC
            NO[(name, hash(val))] = refused(e.code, msg, engine)
            print(f'{engine} 키 {name} 거절 {e.code}', file=sys.stderr, flush=True)
        except OSError as e:
            raise Stop(504, 'api_error', f'{engine}에 닿지 못함({type(e).__name__})')
    raise Stop(402, 'billing_error', f'usage limit: {engine}에 지금 쓸 키가 없음' + (f'(마지막 오류 {last[0]})' if last else ''))


# ── Claude 모양 ↔ 오픈AI 모양(글만) ──
def text_only(b):
    ok = lambda x: isinstance(x, str) or (isinstance(x, list) and all(p.get('type') == 'text' for p in x))  # noqa: E731
    return not b.get('stream') and not b.get('tools') and ok(b.get('system') or '') and all(ok(m.get('content')) for m in b['messages'])


def flat(x):
    return x if isinstance(x, str) else '\n\n'.join(p['text'] for p in x or [])


def to_openai(b, e):
    # 생각하는 몫도 길이에 들어가므로 넉넉히 준다. 답 길이는 지시문이 정한다
    return {'model': e['model'], 'instructions': flat(b.get('system') or ''), 'store': False, 'reasoning': {'effort': e['effort']},
            'max_output_tokens': int(b.get('max_tokens') or 1000) + 3000,
            'input': [{'role': m['role'], 'content': flat(m['content'])} for m in b['messages']]}


def from_openai(r):
    txt = ''.join(p.get('text', '') for o in r.get('output') or [] if o.get('type') == 'message' for p in o.get('content') or [] if p.get('type') == 'output_text')
    u = r.get('usage') or {}
    return {'id': r.get('id'), 'type': 'message', 'role': 'assistant', 'model': r.get('model'), 'content': [{'type': 'text', 'text': txt}],
            'stop_reason': 'end_turn' if r.get('status') == 'completed' else 'max_tokens',
            'usage': {'input_tokens': u.get('input_tokens') or 0, 'output_tokens': u.get('output_tokens') or 0}}


def health(env):
    """열쇠 확인(core/ops/keyhealth.json)이 막혔다고 한 (까닭, 풀리는 날 또는 None). 괜찮거나 기록이 없으면 ('', None)."""
    try:
        with open(os.environ.get('GATE_HEALTH') or os.path.join(CA.HUB, 'core', 'ops', 'keyhealth.json'), encoding='utf-8') as f:
            r = json.load(f)['keys'].get(env) or {}
    except (OSError, ValueError, KeyError):
        return '', None
    if r.get('status') not in ('bad', 'blocked') or (r.get('until') and dt.datetime.fromisoformat(r['until']) <= CA.now()):
        return '', None
    return r.get('why') or '막힘', (r.get('until') or '')[:10] or None


def status():
    """상황실이 읽는 남은 돈. credits.json(서버에만 둠)에 적은 '그때 남은 돈'에서 그 뒤로 센 쓴 돈을 뺀 계산값. 모르면 null.
    credits.json 한 줄: {id, name, engine, key, cur, given, left, seen_at, expires, free, rate(1달러에 몇 원, KRW만)}"""
    c, t = cfg(), CA.now()
    CA.budget()
    try:
        with open(os.path.join(STATE, 'credits.json'), encoding='utf-8') as f:
            given = json.load(f)
    except (OSError, ValueError):
        given = []
    have, s, items, debt = keys(), CA.spent(), [], {}
    for g in given:
        eng, rate = g['engine'], g.get('rate') or 1
        env = dict(CA.KEYS).get(g['key']) if eng == 'claude' else g['key']
        month = s[g['key']] if eng == 'claude' else spent_since(eng, cycle(1, t))
        gone = bool(g.get('expires')) and dt.date.fromisoformat(g['expires']) <= t.date()
        left = g.get('left')
        if left is not None and eng != 'claude':   # 같은 회사의 크레딧이 여럿이면 적은 순서대로 쓴 것으로 셈(먼저 사라지는 것부터 적는다)
            if eng not in debt:
                debt[eng] = spent_since(eng, dt.datetime.fromisoformat(g['seen_at'])) * rate
            take = min(left, debt[eng]); debt[eng] -= take
            left = None if gone else round(left - take, 2)   # 사라진 뒤에는 새로 받은 값을 적기 전까지 모른다
        elif left is not None and dt.datetime.fromisoformat(g['seen_at']).date() != t.date():
            left = None
        no = NO.get((g['key'], hash(have.get(env))), ('', 0))
        # resets: 다시 쓸 수 있게 되는 날(한국 날짜). 모르거나 사람이 키를 고쳐야 풀리면 null
        resets = None
        if not have.get(env):
            why = '서버에 키가 없음'
        elif no[1] > time.time():
            why = no[0]
            resets = dt.datetime.fromtimestamp(no[1], t.tzinfo).date().isoformat() if '이달 한도' in why else None
        else:
            why, resets = health(env)
            why = why or ('' if engine_keys(eng, c) else '통로 한도에 닿음')
        items.append({'id': g['id'], 'name': g['name'], 'cur': g['cur'], 'left': left, 'given': g.get('given'), 'used_month': round(month * rate, 2),
                      'expires': g.get('expires'), 'how': '계산값', 'at': t.isoformat(timespec='seconds'), 'free': g['free'], 'usable': not why, 'note': why, 'resets': resets})
    R = rows(t.strftime('%Y-%m'))
    return {'at': t.isoformat(timespec='seconds'), 'items': items, 'by_app': [
        {'app': n, 'used_month': round(sum(r['usd'] for r in R if r['app'] == n), 4), 'limit_month': a['month_usd'], 'on': a['on']} for n, a in c['apps'].items()]}


def save_status():
    p = os.path.join(STATE, 'status.json')
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(status(), f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'

    def log_message(self, *a):
        pass

    def send(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('content-type', 'application/json; charset=utf-8')
        self.send_header('content-length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path == '/health':
            return self.send(200, {'ok': True})
        if self.path == '/status':
            return self.send(200, status())
        self.send(404, {'error': '없는 길'})

    def do_POST(self):
        try:
            self.work()
        except Stop as e:
            self.send(e.code, {'type': 'error', 'error': {'type': e.kind, 'message': str(e)}})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:  # noqa: BLE001
            print(f'통로 오류 {type(e).__name__}: {e}', file=sys.stderr, flush=True)
            self.send(500, {'type': 'error', 'error': {'type': 'api_error', 'message': f'통로 오류({type(e).__name__})'}})

    def work(self):
        c = cfg()
        app = who(self.client_address[1], c, self.headers.get('x-seoks-app') or '')
        a = c['apps'][app]
        n = int(self.headers.get('content-length') or 0)
        if not 0 < n <= MAX_BODY:
            raise Stop(413, 'invalid_request_error', '길이가 틀림')
        try:
            body = json.loads(self.rfile.read(n))
        except ValueError:
            raise Stop(400, 'invalid_request_error', '보낸 모양이 틀림')
        g = re.fullmatch(r'/google(/v1beta/models/([\w.-]+):generateContent)', self.path)
        check_app(app, a)
        embed = self.path == '/openai/v1/embeddings'
        allowed = a.get('allowed_models_by_path')
        if (allowed is None and embed) or (allowed is not None and self.path not in allowed):
            raise Stop(403, 'permission_error', f'앱 {app}이 쓸 수 없는 길')
        if not isinstance(body, dict):
            raise Stop(400, 'invalid_request_error', '보낸 모양이 틀림')
        model = g[2] if g else body.get('model')
        if embed != (model == EMBED):
            raise Stop(400, 'invalid_request_error', '길과 모델이 맞지 않음')
        if allowed is not None and model not in allowed[self.path]:
            raise Stop(403, 'permission_error', f'앱 {app}이 이 길에서 쓸 수 없는 모델')
        if self.path == '/v1/messages':
            return self.messages(c, app, a, body)
        if embed:
            engine, path = 'openai', '/v1/embeddings'
        elif self.path == '/openai/v1/responses':
            engine, path = 'openai', '/v1/responses'
            if body.get('stream') or body.get('background'):
                raise Stop(400, 'invalid_request_error', '오픈AI 길은 흘려받기와 뒤에서 돌리기를 받지 않음')
            body['store'] = False
        elif g:
            engine, path = 'google', g[1]
        else:
            raise Stop(404, 'not_found_error', '없는 길')
        if engine not in a['engines']:
            raise Stop(403, 'permission_error', f'앱 {app}은 {engine}을 쓰지 않음')
        if model not in c['prices']:
            raise Stop(400, 'invalid_request_error', f'가격표에 없는 모델 {model}')
        r, k = open_up(engine, path, body, self.headers, c)
        with r:
            d = json.loads(r.read())
        log(app, engine, k, model, d.get('usage') or d.get('usageMetadata'), c)
        self.send(200, d)

    def messages(self, c, app, a, body):
        if not isinstance(body.get('messages'), list):
            raise Stop(400, 'invalid_request_error', 'messages가 없음')
        last = None
        for engine in a['engines']:
            try:
                if engine == 'openai' and text_only(body):
                    e = c['engines']['openai']
                    only = a.get('allowed_models_by_path')
                    if only is not None and e['model'] not in only.get('/openai/v1/responses', []):   # 클로드가 막혔다고 표에 없는 비싼 모델로 넘기지 않는다(1/1)
                        continue   # 앞 회사의 오류를 그대로 돌려준다
                    r, k = open_up('openai', '/v1/responses', to_openai(body, e), self.headers, c)
                    with r:
                        d = json.loads(r.read())
                    log(app, 'openai', k, e['model'], d.get('usage'), c)
                    d = from_openai(d)
                    if not d['content'][0]['text'].strip():
                        raise Stop(502, 'api_error', '오픈AI 답이 비었음')
                    return self.send(200, d)
                if engine == 'claude':
                    return self.claude(c, app, body)
            except Stop as e:
                last = e
                print(f'{app}: {engine} 안 됨 {e.code}', file=sys.stderr, flush=True)
        raise last or Stop(402, 'billing_error', 'usage limit: 쓸 수 있는 회사가 없음')

    def claude(self, c, app, body):
        body['model'] = CA.tier(body.get('model') or 'work')
        if body['model'] not in CA.PRICES or body['model'] == CA.tier('top'):
            raise Stop(400, 'invalid_request_error', f"쓸 수 없는 모델 {body['model']}")
        r, k = open_up('claude', '/v1/messages', body, self.headers, c)
        with r:
            if not body.get('stream'):
                d = json.loads(r.read())
                log(app, 'claude', k, body['model'], d.get('usage'), c)
                return self.send(200, d)
            u = {}
            try:
                self.send_response(200)
                self.send_header('content-type', 'text/event-stream; charset=utf-8')
                self.send_header('cache-control', 'no-store')
                self.end_headers()
                for ln in r:
                    if ln.startswith(b'data:') and b'"usage"' in ln:
                        try:
                            ev = json.loads(ln[5:])
                            u.update({x: v for x, v in (ev.get('usage') or (ev.get('message') or {}).get('usage') or {}).items() if v is not None})
                        except ValueError:
                            pass
                    self.wfile.write(ln)
                    self.wfile.flush()
            finally:   # 듣는 쪽이 끊어도 쓴 만큼은 적는다
                log(app, 'claude', k, body['model'], u, c)


def keep_status():
    while True:
        try:
            save_status()
        except Exception as e:  # noqa: BLE001
            print(f'남은 돈 적기 실패 {type(e).__name__}: {e}', file=sys.stderr, flush=True)
        time.sleep(300)


if __name__ == '__main__':
    os.umask(0o022)
    threading.Thread(target=keep_status, daemon=True).start()
    ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
