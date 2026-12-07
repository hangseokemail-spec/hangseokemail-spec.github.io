#!/usr/bin/env python3
"""실적 레이더 v2 — 문답 한국어 풀이 API(누르면 그때 Sonnet으로, 한 번 만든 풀이는 저장해 다시 안 부름).

석스님 2026-12-08 08:34: "질의응답 한글 풀이는 클릭하면 소넷 API로. 다 바꿔 놓는 건 아깝다. 시총 20위 안 회사들만 미리
해 두고 나머지는 클릭하면 API로." — 미리 만든 풀이(시총 20위+8개사)는 화면에 내장, 나머지는 이 API.

  GET /radar/qa?call=<티커>-FY<연도>Q<분기>&n=<문답 번호>   → {ok, cached, model, item:{n,topic,asker,firm,q_short,q_ko,a_by,a_role,a_ko,quote,loc}}
  GET /radar/qa/health                                         → {ok, today, used, cap}
- 입력은 콜 id·문답 번호뿐. 원문은 서버의 비공개 장부 사본(<ledger>/radar/calls_in/<id>.json)에서 읽는다. 원문은 돌려주지 않는다.
- 모델은 core/models/roles.json의 tiers.work.model(지금 Sonnet). 키는 환경 변수 ANTHROPIC_API_KEY(값은 어디에도 쓰지 않음).
- 저장: <ledger>/radar/qa_cache/<id>/<n>.json — 있으면 그대로 돌려줌. --push면 저장 뒤 장부에 커밋·푸시(묶어서).
- 하루 상한(KST) 기본 300회 — 넘으면 429. 같은 문답을 동시에 두 번 부르지 않음(잠금).
- 듣는 곳은 127.0.0.1만(공개 주소·Caddy 길은 석스님 확인 뒤 — 2026-12-08 지휘 본부).
  python3 core/radar/qa_api.py --ledger <seoks-ledger> [--port 8830] [--cap 300] [--state DIR] [--push] [--allow-origin URL]
  python3 core/radar/qa_api.py --ledger <L> --once NVDA-FY2027Q3 3     # 서버 없이 한 번(시험)
표준 라이브러리만.
"""
import argparse, datetime as dt, http.server, json, os, re, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from qa_check import quote_check, turn_index, num_check  # 인용·숫자 대조는 미리 만든 풀이와 같은 코드

KST = dt.timezone(dt.timedelta(hours=9))
KEY_RE = re.compile(r'^[A-Z][A-Z0-9.\-]{0,9}-FY20\d\dQ[1-4]$')
API = os.environ.get('ANTHROPIC_BASE_URL', 'https://api.anthropic.com').rstrip('/')

SYSTEM = """너는 미국 상장사 실적 발표 콜의 문답 하나를 한국 개인 투자자에게 풀어 주는 분석가다. 입력은 문답 덩어리 JSON(질문 turns kind=q, 답 kind=a, loc=발언 위치)이다.
지킬 것:
- 원문 문장을 한 문장씩 옮겨 번역하지 않는다(통번역 금지). 내용을 이해해 한국어로 다시 정리한 요지 풀이를 쓴다. 숫자·기간·조건·단서·전제·비교 대상·누가 무엇을 말했는지는 하나도 빠뜨리지 않는다.
- 문체: 3인칭 한다체. '우리·저희·당사' 같은 1인칭과 '~습니다·~입니다'를 쓰지 않는다. 사람은 처음에 '성(직함)'으로 한 번 밝히고 그 뒤는 성만.
- 원문의 문장 순서·표현을 따라가지 않는다. 결론(무엇을 답했나) → 근거(①②…) → 숫자·조건·단서 → 확답을 피하거나 말을 아낀 부분 순으로 다시 짠다.
- 숫자는 원문 값 그대로 한국어 단위로($390 billion → 3,900억 달러, 200 basis points → 200bp). 원문에 없는 숫자를 만들거나 계산하지 않는다.
- quote: 답(kind a) 발언에서 가장 핵심인 원문 구절을 한 글자도 바꾸지 않고 그대로, 5~14단어(15단어 미만). quote_loc은 그 발언의 loc.
- 매수·매도 권유·투자 의견·원문에 없는 추측은 쓰지 않는다.
답은 JSON 하나만(설명·코드 울타리 없이):
{"topic":"한국어 2~4자 주제","asker":"질문자 이름","firm_ko":"소속 한국어 표기","q_short":"질문 한 줄 25자 안팎",
 "q_ko":"질문 요지 1~2문장(예: '무어(모건스탠리)는 …를 물었다.')","a_by":"답한 사람(여럿이면 '이름1·이름2')","a_role":"직함 한국어",
 "a_ko":"답 요지 풀이 3~6문장(예: '크레스(임시 CEO·CFO)는 …의 근거로 ①… ②…를 들었다. …는 검토 중이라며 확답을 피했다.')",
 "quote":"원문 그대로 15단어 미만","quote_loc":"qa#3.2"}"""


def now():
    return dt.datetime.now(KST)


def model_name():
    try:
        r = json.load(open(os.path.join(HUB, 'core', 'models', 'roles.json'), encoding='utf-8'))
        return r['tiers']['work']['model']
    except Exception:
        return 'claude-sonnet-5-5'


def jfrom(t):
    t = re.sub(r'```(?:json)?', '', t or '').strip()
    try:
        return json.loads(t)
    except Exception:
        i = t.find('{')
        if i < 0:
            return None
        try:
            return json.JSONDecoder().raw_decode(t[i:])[0]
        except Exception:
            return None


class Store:
    def __init__(self, ledger, state, cap, push):
        self.L, self.state, self.cap, self.push = os.path.realpath(ledger), state, cap, push
        os.makedirs(state, exist_ok=True)
        self.lock = threading.Lock()
        self.busy = {}
        self.dirty = []
        self.git_lock = threading.Lock()

    # 하루 사용량(KST 날짜)
    def _count_path(self):
        return os.path.join(self.state, f'radar_qa_count_{now():%Y-%m-%d}.json')

    def used(self):
        try:
            return json.load(open(self._count_path())).get('n', 0)
        except Exception:
            return 0

    def give_back(self):
        with self.lock:
            n = self.used()
            if n > 0:
                json.dump({'n': n - 1, 'at': now().isoformat(timespec='seconds')}, open(self._count_path(), 'w'))

    def take(self):
        with self.lock:
            n = self.used()
            if n >= self.cap:
                return False
            json.dump({'n': n + 1, 'at': now().isoformat(timespec='seconds')}, open(self._count_path(), 'w'))
            return True

    def cache_path(self, key, n):
        return os.path.join(self.L, 'radar', 'qa_cache', key, f'{n}.json')

    def call(self, key):
        p = os.path.join(self.L, 'radar', 'calls_in', key + '.json')
        return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None

    def save(self, key, n, doc):
        p = self.cache_path(key, n)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + '.tmp'
        json.dump(doc, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        os.replace(tmp, p)
        if self.push:
            with self.lock:
                self.dirty.append(os.path.relpath(p, self.L))

    def flush(self):
        """모인 저장분을 장부에 커밋·푸시(묶어서). 실패해도 다음 번에 다시."""
        with self.lock:
            paths, self.dirty = self.dirty, []
        if not paths:
            return
        with self.git_lock:
            g = lambda *a: subprocess.run(['git', *a], cwd=self.L, capture_output=True, text=True, timeout=120)
            g('add', *paths)
            if g('diff', '--cached', '--quiet').returncode == 0:
                return
            g('commit', '-qm', f'레이더 문답 풀이 저장 {len(paths)}건 {now():%m/%d %H:%M}(서버 qa_api)')
            for _ in range(3):
                g('pull', '--rebase', '--autostash', '-q', 'origin', 'main')
                if g('push', '-q', 'origin', 'HEAD:main').returncode == 0:
                    return
                time.sleep(3)
            with self.lock:
                self.dirty = paths + self.dirty


def claude(block, model, timeout=90):
    key = os.environ.get('ANTHROPIC_API_KEY', '').strip()
    if not key:
        raise RuntimeError('ANTHROPIC_API_KEY 없음')
    body = {'model': model, 'max_tokens': 2500, 'system': SYSTEM,
            'messages': [{'role': 'user', 'content': '[문답 덩어리 JSON]\n' + json.dumps(block, ensure_ascii=False)}]}
    req = urllib.request.Request(API + '/v1/messages', data=json.dumps(body).encode(),
                                 headers={'content-type': 'application/json', 'x-api-key': key, 'anthropic-version': '2023-06-01'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        res = json.loads(r.read().decode())
    txt = ''.join(c.get('text', '') for c in res.get('content', []) if c.get('type') == 'text')
    return jfrom(txt), res.get('usage') or {}


def explain(store, key, n, model=None):
    """(상태 코드, 응답 dict)."""
    if not KEY_RE.match(key or '') or not (1 <= n <= 80):
        return 400, {'ok': False, 'error': '콜 id나 문답 번호가 틀림'}
    cp = store.cache_path(key, n)
    if os.path.exists(cp):
        d = json.load(open(cp, encoding='utf-8'))
        return 200, {'ok': True, 'cached': True, 'model': d.get('model'), 'item': d['item']}
    c = store.call(key)
    if not c:
        return 404, {'ok': False, 'error': '그 콜 없음'}
    b = next((x for x in c.get('qa', []) if x.get('n') == n), None)
    if not b:
        return 404, {'ok': False, 'error': '그 문답 없음'}
    with store.lock:  # 같은 문답 동시 호출 막기
        ev = store.busy.get((key, n))
        mine = ev is None
        if mine:
            ev = store.busy[(key, n)] = threading.Event()
    if not mine:
        ev.wait(120)
        if os.path.exists(cp):
            d = json.load(open(cp, encoding='utf-8'))
            return 200, {'ok': True, 'cached': True, 'model': d.get('model'), 'item': d['item']}
        return 503, {'ok': False, 'error': '다른 요청이 만드는 중 — 잠시 뒤 다시'}
    try:
        if not store.take():
            return 429, {'ok': False, 'error': f'오늘 한도 {store.cap}회를 다 씀'}
        model = model or model_name()
        block = {'ticker': c.get('ticker'), 'fq': c.get('fq'), 'call_date': c.get('call_date'), 'n': n, 'asker': b['asker'], 'firm': b['firm'],
                 'turns': [{'loc': f"{b['loc']}.{i}", 'kind': t['kind'], 'speaker': t['speaker'], 'role': t.get('role') or '', 'text': t['text']}
                           for i, t in enumerate(b['turns'])]}
        t0 = time.time()
        try:
            out, usage = claude(block, model)
        except urllib.error.HTTPError as e:
            store.give_back()
            return 502, {'ok': False, 'error': f'모델 호출 실패 HTTP {e.code}'}
        except Exception as e:
            store.give_back()
            return 502, {'ok': False, 'error': f'모델 호출 실패 {type(e).__name__}'}
        if not isinstance(out, dict) or not out.get('a_ko'):
            return 502, {'ok': False, 'error': '모델 답 모양이 틀림'}
        tb, alln = turn_index(c)
        locs = [f"{b['loc']}.{i}" for i, t in enumerate(b['turns']) if t['kind'] == 'a']
        qc = quote_check(out.get('quote', ''), out.get('quote_loc', ''), tb, alln, locs)
        src = ' '.join(t['text'] for t in b['turns'])
        extra, cover = num_check((out.get('a_ko') or '') + ' ' + (out.get('q_ko') or ''), src)
        item = {'n': n, 'topic': out.get('topic'), 'asker': out.get('asker') or b['asker'], 'firm': out.get('firm_ko') or b['firm'],
                'q_short': out.get('q_short'), 'q_ko': out.get('q_ko'), 'a_by': out.get('a_by'), 'a_role': out.get('a_role'),
                'a_ko': out.get('a_ko'), 'quote': out.get('quote') if (qc['match'] and qc['len_ok']) else None, 'loc': f'qa#{n}'}
        doc = {'key': key, 'n': n, 'model': model, 'made_at': now().isoformat(timespec='seconds'), 'sec': round(time.time() - t0, 1),
               'usage': {k: usage.get(k) for k in ('input_tokens', 'output_tokens')}, 'src': c.get('src'),
               'check': {'quote': qc, 'num_extra': extra, 'num_cover': list(cover)}, 'item': item}
        store.save(key, n, doc)
        return 200, {'ok': True, 'cached': False, 'model': model, 'sec': doc['sec'], 'item': item}
    finally:
        with store.lock:
            store.busy.pop((key, n), None)
        ev.set()


def serve(store, port, allow_origin):
    class H(http.server.BaseHTTPRequestHandler):
        def _send(self, code, obj):
            b = json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            if allow_origin:
                self.send_header('Access-Control-Allow-Origin', allow_origin)
            self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(u.query)
            if u.path.rstrip('/').endswith('/radar/qa/health'):
                return self._send(200, {'ok': True, 'today': f'{now():%Y-%m-%d}', 'used': store.used(), 'cap': store.cap, 'model': model_name()})
            if u.path.rstrip('/').endswith('/radar/qa'):
                try:
                    n = int((q.get('n') or ['0'])[0])
                except ValueError:
                    n = 0
                code, obj = explain(store, (q.get('call') or [''])[0], n)
                return self._send(code, obj)
            return self._send(404, {'ok': False, 'error': '없는 길'})

        def log_message(self, fmt, *args):  # 요청 기록은 짧게(키·원문 없음)
            sys.stderr.write(f'{now():%H:%M:%S} {self.address_string()} {fmt % args}\n')

    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), H)
    if store.push:
        def loop():
            while True:
                time.sleep(60)
                store.flush()
        threading.Thread(target=loop, daemon=True).start()
    print(f'레이더 문답 API 127.0.0.1:{port} (모델 {model_name()}, 하루 {store.cap}회)', flush=True)
    try:
        srv.serve_forever()
    finally:
        store.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--port', type=int, default=8830)
    ap.add_argument('--cap', type=int, default=300)
    ap.add_argument('--state', default=os.environ.get('RADAR_QA_STATE') or os.path.join(os.path.expanduser('~'), '.radar_qa'))
    ap.add_argument('--push', action='store_true')
    ap.add_argument('--allow-origin', default='')
    ap.add_argument('--once', nargs=2, metavar=('CALL', 'N'))
    a = ap.parse_args()
    store = Store(a.ledger, a.state, a.cap, a.push)
    if a.once:
        code, obj = explain(store, a.once[0], int(a.once[1]))
        print(code, json.dumps(obj, ensure_ascii=False, indent=1))
        store.flush()
        return
    serve(store, a.port, a.allow_origin)


if __name__ == '__main__':
    main()
