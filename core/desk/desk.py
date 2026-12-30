"""구독 창구(서버 쪽): 비밀번호가 걸린 앱의 질문을 석스님 컴퓨터의 공식 CLI(클로드, 아스트라, 네온)로 넘기고 답을 받는다.

석스님 12/30 07:09 "비번 걸려 있는 곳은 내 구독으로.. 지금 수정해줘". 사용법과 까닭은 같은 폴더 README.md.
qa_api.py(127.0.0.1:8830)가 불러 쓴다. 표준 라이브러리만, 키 없음. 질문과 답은 메모리에만 있고 기록(log)에 찍지 않는다.

  POST /api/wealth/desk/take  {ais, kind}          컴퓨터가 일을 기다림(길게 물고 있음)
  POST /api/wealth/desk/done  {id, ok, text, …}    답을 돌려줌
  POST /api/wealth/desk/ask   {system, prompt}     서버 안의 다른 프로그램(결)이 석스님 몫을 부탁. 클로드만
  GET  /api/wealth/desk/state                      화면용(잠금 쿠키): 지금 어느 길로 답하나
앞의 셋은 Authorization: Bearer <열쇠>. 서버에는 열쇠의 sha256만 둔다(<자료 폴더>/.state/desk_keys.json, 이름마다 role work|ask).
컴퓨터가 여럿이면 rank가 작은 쪽이 먼저 집고(없으면 1), 꺼지거나 못 답하면 다음 컴퓨터가 잇는다(12/31 석스님 "노트북에서도 답하게 해줘", 순위를 정해 되는 곳이 답하게).
"""
import datetime as dt, hashlib, hmac, json, os, secrets, threading, time

KST = dt.timezone(dt.timedelta(hours=9))
HOLD_S = 20          # 일이 없을 때 물고 있는 시간
ALIVE_S = 35         # 이 안에 소식이 있으면 켜진 컴퓨터
YIELD_S = 4          # 순위가 낮은 컴퓨터가 윗 순위에게 양보하는 시간
PICK_S = 25          # 아무도 안 집으면 포기하는 시간(집은 뒤에는 timeout을 따른다)
AIS = ('claude', 'astra', 'neon')
NAME = {'claude': '오퍼스', 'astra': '아스트라', 'neon': '네온'}


class DeskError(RuntimeError):
    pass


class Desk:
    def __init__(self, state):
        self.p = os.path.join(state, 'desk_keys.json')
        self.cv = threading.Condition()
        self.jobs, self.seen = {}, {}
        self.wake = None      # 컴퓨터가 막 켜졌을 때 부를 것(기다리던 질문 이어 하기)

    # ── 열쇠
    def who(self, header, role):
        """열쇠가 맞으면 이름, 아니면 None. 파일을 매번 읽어 등록과 취소가 바로 먹는다."""
        tok = (header or '')[7:].strip() if (header or '').startswith('Bearer ') else ''
        if len(tok) < 40:
            return None
        h, hit = hashlib.sha256(tok.encode()).hexdigest(), None
        try:
            with open(self.p, encoding='utf-8') as f:
                keys = json.load(f)
        except (OSError, ValueError):
            return None
        for name, k in keys.items():
            if hmac.compare_digest(h, str(k.get('sha256') or '')) and k.get('role') == role:
                hit = name
        return hit

    def rank(self, name):
        try:
            with open(self.p, encoding='utf-8') as f:
                return int(json.load(f)[name].get('rank') or 1)
        except (OSError, ValueError, KeyError, TypeError):
            return 9

    # ── 켜진 컴퓨터와 남은 연산
    def _live(self):
        t = time.time()
        return {d: v for d, v in self.seen.items() if t - v['t'] < ALIVE_S}

    def ais(self):
        """{ai: 점수} 지금 부를 수 있는 AI. 점수는 남은 %를 초기화까지 남은 날로 나눈 것(많이 남았거나 곧 새로 차는 쪽이 큼)."""
        with self.cv:
            out = {}
            for v in self._live().values():
                for a, x in v['ais'].items():
                    if x.get('ok'):
                        out[a] = max(out.get(a, 0), float(x.get('score') or 0))
            return out

    def _can(self, j, ai):
        """그 일을 맡을 수 있는 켜진 컴퓨터(이미 못 답한 곳은 뺌)."""
        return {d: v for d, v in self._live().items() if d not in j['no'] and v['ais'].get(ai, {}).get('ok')}

    def order(self, skip=()):
        a = self.ais()
        return sorted((x for x in a if x not in skip), key=lambda x: -a[x])

    def state(self):
        with self.cv:
            live = self._live()
            return {'online': bool(live), 'where': sorted({v['kind'] for v in live.values()}),
                    'ais': [NAME[a] for a in AIS if any(v['ais'].get(a, {}).get('ok') for v in live.values())]}

    # ── 일
    def ask(self, ai, system, prompt, timeout=150, images=None):
        """(글, {ai, model, sec, device}). 컴퓨터가 없거나 실패하면 DeskError. 부른 쪽이 기다린다."""
        if ai not in self.ais():
            raise DeskError(f'{NAME.get(ai, ai)}를 부를 수 있는 컴퓨터가 없음')
        jid = secrets.token_hex(8)
        j = {'id': jid, 'ai': ai, 'system': system, 'prompt': prompt, 'timeout': int(timeout), 'images': images or [], 'dev': None, 'res': None,
             'no': set(), 'at': time.time()}
        t0 = time.time()
        with self.cv:
            self.jobs[jid] = j
            self.cv.notify_all()
            try:
                while True:
                    r, dev, t = j['res'], j['dev'], time.time() - j['at']
                    if r and r.get('ok') and str(r.get('text') or '').strip():
                        break
                    if r:
                        bad = f"{NAME[ai]}: {str(r.get('error') or '빈 답')[:200]}"
                    elif dev is None and t > PICK_S:
                        raise DeskError('컴퓨터가 일을 집지 않음')
                    elif t > timeout + PICK_S:
                        raise DeskError('시간 넘김')
                    elif dev and dev not in self._live():
                        bad = '답하던 컴퓨터가 꺼짐'
                    else:
                        self.cv.wait(1)
                        continue
                    j['no'].add(dev)         # 다음 순위 컴퓨터에 넘김. 앞 컴퓨터가 뒤늦게 답해도 받지 않아 답은 하나뿐
                    if not self._can(j, ai) or time.time() - t0 > timeout * 0.6:
                        raise DeskError(bad)
                    j.update(dev=None, res=None, at=time.time())
                    self.cv.notify_all()
            finally:
                self.jobs.pop(jid, None)
        return r['text'], {'ai': ai, 'model': str(r.get('model') or '')[:60], 'sec': round(time.time() - t0, 1), 'device': j['dev']}

    def take(self, dev, body, hold=HOLD_S):
        rank = self.rank(dev)
        ais = {a: x for a, x in (body.get('ais') or {}).items() if a in AIS and isinstance(x, dict)}
        busy = body.get('busy') is True          # 자리가 다 찼다는 살아 있음 알림
        with self.cv:
            fresh = dev not in self._live()
            self.seen[dev] = {'t': time.time(), 'ais': ais, 'rank': rank, 'kind': str(body.get('kind') or '컴퓨터')[:20]}
        if fresh and self.wake:
            threading.Thread(target=self.wake, daemon=True).start()
        end = time.time() + (0 if busy else hold)
        with self.cv:
            while not busy:
                for j in self.jobs.values():
                    if j['dev'] is None and dev not in j['no'] and ais.get(j['ai'], {}).get('ok'):
                        if time.time() - j['at'] < YIELD_S and any(v['rank'] < rank for v in self._can(j, j['ai']).values()):
                            continue
                        j['dev'] = dev
                        self.seen[dev]['t'] = time.time()
                        return {k: j[k] for k in ('id', 'ai', 'system', 'prompt', 'timeout', 'images')}
                left = end - time.time()
                if left <= 0:
                    break
                self.cv.wait(min(left, 1 if any(j['dev'] is None for j in self.jobs.values()) else 5))
                self.seen[dev]['t'] = time.time()
        return None

    def done(self, dev, body):
        with self.cv:
            j = self.jobs.get(str(body.get('id') or ''))
            if not j or j['dev'] != dev:
                return False
            j['res'] = {k: body.get(k) for k in ('ok', 'text', 'model', 'error')}
            self.cv.notify_all()
            return True


def http(desk, path, header, body):
    """(상태 코드, 응답). 열쇠가 필요한 길 셋."""
    what = path.rstrip('/').rsplit('/', 1)[-1]
    who = desk.who(header, 'ask' if what == 'ask' else 'work')
    if not who:
        return 401, {'ok': False, 'error': '등록된 열쇠가 아님'}
    if what == 'take':
        return 200, {'ok': True, 'job': desk.take(who, body)}
    if what == 'done':
        return 200, {'ok': desk.done(who, body)}
    if what == 'ask':
        try:
            t, m = desk.ask('claude', str(body.get('system') or '')[:16000], str(body.get('prompt') or '')[:30000], timeout=150)
            return 200, {'ok': True, 'text': t, 'model': m['model']}
        except DeskError as e:
            return 503, {'ok': False, 'error': str(e)}
    return 404, {'ok': False, 'error': '없는 길'}
