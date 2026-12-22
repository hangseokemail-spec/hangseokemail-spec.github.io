#!/usr/bin/env python3
"""통합 PB 전용 텔레그램 봇. 기존 봇이나 방과 토큰을 나눠 쓰지 않는다.

환경 변수
    PB_BOT_TOKEN   BotFather가 준 토큰(서버 금고에만)
    PB_PAIR_CODE   처음 한 번 짝을 맺을 때 쓰는 코드
    PB_STATE       상태 폴더
주인 한 사람의 1:1 대화만 받는다. 짝을 맺기 전에는 코드 말고는 아무것도 하지 않는다.
"""
import concurrent.futures as cf
import datetime as dt
import hmac
import html
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import council  # noqa: E402
import pb as core  # noqa: E402
import render  # noqa: E402
import resolve  # noqa: E402

FOLLOW_AT = ('07:20', '16:10')   # 미국 장과 한국 장이 끝나고 자료가 들어온 뒤
PAIR_TRIES = 5
API = os.environ.get('PB_TELEGRAM_API', 'https://api.telegram.org')   # 시험할 때만 바꾼다
FRESH_H = 6   # 이만큼 돌았고 하던 일이 없으면 끝낸다. 서비스가 다시 켜면서 새 코드를 읽는다


class Api:
    def __init__(self, token):
        self.base = f'{API}/bot{token}/'

    def __call__(self, method, **args):
        req = urllib.request.Request(self.base + method, json.dumps(args).encode(), {'content-type': 'application/json'})
        for i in range(3):
            try:   # args의 timeout은 getUpdates가 서버에서 기다리는 시간
                with urllib.request.urlopen(req, timeout=args.get('timeout', 10) + 10) as r:
                    return json.load(r)['result']
            except urllib.error.HTTPError as e:
                body = json.loads(e.read() or b'{}')
                if e.code == 429 and i < 2:
                    time.sleep(body.get('parameters', {}).get('retry_after', 2))
                    continue
                raise RuntimeError(f'{method}: {e.code} {body.get("description", "")}') from None
            except OSError as e:   # 망이 잠깐 끊긴 것
                if i == 2:
                    raise RuntimeError(f'{method}: {type(e).__name__}') from None
                time.sleep(3 * (i + 1))


class Bot:
    def __init__(self, api, pb, state, code):
        self.api, self.pb, self.code = api, pb, code
        self.path = os.path.join(state, 'telegram.json')
        self.lock = threading.RLock()
        self.pool = cf.ThreadPoolExecutor(1)   # 질문은 차례대로. 서버 메모리가 작다
        try:
            with open(self.path, encoding='utf-8') as f:
                self.st = json.load(f)
        except FileNotFoundError:
            self.st = {'owner': None, 'offset': 0, 'tries': 0, 'followed': '', 'pending': []}
        left = self.st.get('pending', [])
        self.save(pending=[])
        for q in left:   # 답하다가 꺼졌던 질문. 한 번만 다시 하고, 또 꺼지면 알린다
            if q['tries'] < 2:
                self.take(q['id'], q['text'], q['tries'] + 1)
            else:
                self.pool.submit(self.send, f'질문 하나를 두 번 답하다가 멈췄습니다. 다시 물어봐 주세요: {html.escape(q["text"][:100])}')

    def save(self, **kw):
        with self.lock:
            self.st.update(kw)
            with open(self.path + '.tmp', 'w', encoding='utf-8') as f:
                json.dump(self.st, f)
            os.replace(self.path + '.tmp', self.path)

    def take(self, uid, text, tries=1):
        """질문을 적어 두고 차례에 넣는다. 답을 보낸 뒤에만 지운다."""
        with self.lock:
            if any(q['id'] == uid for q in self.st['pending']):
                return
            self.save(pending=self.st['pending'] + [{'id': uid, 'text': text, 'tries': tries}])

        def work():
            try:
                self.reply(text)
            finally:
                with self.lock:
                    self.save(pending=[q for q in self.st['pending'] if q['id'] != uid])
        self.pool.submit(work)

    def send(self, text):
        return self.api('sendMessage', chat_id=self.st['owner'], text=text, parse_mode='HTML', link_preview_options={'is_disabled': True})

    def pair(self, who, text):
        if self.st['tries'] >= PAIR_TRIES or not self.code:
            return
        if hmac.compare_digest(text.removeprefix('/start').strip().encode(), self.code.encode()):
            self.save(owner=who, tries=0)
            self.send('연결됐습니다. ' + render.HELP)
        else:
            self.save(tries=self.st['tries'] + 1)

    def on_update(self, u):
        m = u.get('message') or {}
        who, text = (m.get('from') or {}).get('id'), (m.get('text') or '').strip()
        if not who or not text or m['chat'].get('type') != 'private':
            return
        if self.st['owner'] is None:
            self.pair(who, text)
        elif who == self.st['owner']:
            if text.startswith('/'):
                self.send(render.HELP)
            else:
                self.take(u['update_id'], text)

    def reply(self, text):
        mid, last = None, None

        def show(t):
            nonlocal mid, last
            if t == last:
                return
            last = t
            try:
                if mid is None:
                    mid = self.send(t)['message_id']
                else:
                    self.api('editMessageText', chat_id=self.st['owner'], message_id=mid, text=t, parse_mode='HTML')
            except Exception as e:  # noqa: BLE001 - 진행 표시가 실패해도 답은 보낸다
                print('진행 표시 실패:', e, file=sys.stderr)
        try:
            self.api('sendChatAction', chat_id=self.st['owner'], action='typing')
            out = self.pb.handle(text, show)
        except Exception as e:  # noqa: BLE001
            print('질문 처리 실패:', type(e).__name__, e, file=sys.stderr)
            out = ['답을 만들다가 문제가 생겼습니다. 이 질문에는 아직 답하지 않은 것으로 봐 주세요.']
        if mid is not None:   # 진행 글은 지우고 답을 새 글로 보내야 휴대폰 알림이 울린다
            try:
                self.api('deleteMessage', chat_id=self.st['owner'], message_id=mid)
            except Exception as e:  # noqa: BLE001
                print('진행 글 지우기 실패:', e, file=sys.stderr)
        for t in out:
            self.send(t)

    def follow(self):
        now = dt.datetime.now(core.KST)
        due = [t for t in FOLLOW_AT if t <= f'{now:%H:%M}']
        slot = f'{now:%Y-%m-%d} {due[-1]}' if due else ''
        if self.st['owner'] and slot and slot != self.st['followed']:
            self.save(followed=slot)
            self.pool.submit(self._follow)

    def _follow(self):
        try:
            for t in self.pb.follow():
                self.send(t)
        except Exception as e:  # noqa: BLE001
            print('다시 보기 실패:', type(e).__name__, e, file=sys.stderr)

    def step(self, wait=50):
        for u in self.api('getUpdates', offset=self.st['offset'], allowed_updates=['message'], timeout=wait):
            self.on_update(u)
            self.save(offset=u['update_id'] + 1)
        self.follow()


def main():
    token = os.environ.pop('PB_BOT_TOKEN', None)   # 세 앱과 모델 명령에 물려주지 않는다
    if not token:
        sys.exit('PB_BOT_TOKEN이 없습니다.')
    state = os.environ.get('PB_STATE') or sys.exit('PB_STATE가 없습니다.')
    cfg = core.load_config()
    bot = Bot(Api(token), core.PB(cfg, resolve.Universe.load(), core.Journal(state), council.server_ask(cfg)), state, os.environ.pop('PB_PAIR_CODE', ''))
    born = time.monotonic()
    while time.monotonic() - born < FRESH_H * 3600 or bot.st['pending']:
        try:
            bot.step()
        except Exception as e:  # noqa: BLE001 - 망이 잠깐 끊겨도 봇은 살아 있어야 한다
            print('받기 실패:', type(e).__name__, str(e).replace(token, '[가림]'), file=sys.stderr)
            time.sleep(5)


if __name__ == '__main__':
    main()
