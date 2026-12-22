#!/usr/bin/env python3
"""통합 개인 PB: 질문 하나 → 세 앱 → 규칙 → 협의체 → 한마디.

    python3 core/pb/pb.py ask "엔비디아 사 말아?" [--no-council] [--state 폴더]
    python3 core/pb/pb.py follow --state 폴더      # 기다리라고 한 종목을 다시 보고, 바뀐 것만 출력
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board  # noqa: E402
import council  # noqa: E402
import engines  # noqa: E402
import note  # noqa: E402
import policy  # noqa: E402
import render  # noqa: E402
import resolve  # noqa: E402
import sp500  # noqa: E402
import watch  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))


def load_config(path=None):
    path = path or os.environ.get('PB_CONFIG') or os.path.join(HERE, 'config.json')
    with open(path, encoding='utf-8') as f:
        cfg = json.load(f)
    cfg['cwd'] = os.path.join(os.path.dirname(os.path.abspath(path)), cfg['cwd'])
    return cfg


class Journal:
    """낸 답을 모두 남긴다. 나중에 맞았는지 채점하고, 기다리라고 한 것을 다시 보는 데 쓴다.
    보유 사실이 드러날 수 있으므로 서버 안 폴더에만 두고 저장소에 올리지 않는다."""

    def __init__(self, root):
        self.root, self.lock = root, threading.RLock()
        os.makedirs(root, mode=0o700, exist_ok=True)

    def _path(self, name):
        return os.path.join(self.root, name)

    def add(self, row):
        with self.lock, open(self._path('answers.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')

    def count_today(self, now):
        try:
            with open(self._path('answers.jsonl'), encoding='utf-8') as f:
                return len({r['id'] for r in map(json.loads, f) if r['at'][:10] == now.date().isoformat()})
        except FileNotFoundError:
            return 0

    def council_of(self, key):
        """같은 자료로 이미 모은 의견. 없거나 그때 모델이 실패했으면 None"""
        try:
            with open(self._path('answers.jsonl'), encoding='utf-8') as f:
                got = [r['council'] for r in map(json.loads, f) if r.get('key') == key and r['council']['by'] != 'rule']
        except FileNotFoundError:
            return None
        return got[-1] if got else None

    def waits(self):
        try:
            with open(self._path('waits.json'), encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return {}

    def set_wait(self, key, value):
        with self.lock:
            w = self.waits()
            if value is None:
                w.pop(key, None)
            else:
                w[key] = value
            tmp = self._path('waits.json.tmp')
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(w, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self._path('waits.json'))


def outside(subject):
    """S&P 500에 없는 미국 회사인가. 명단을 못 읽으면 말하지 않는다"""
    if subject['type'] != 'stock' or subject['ticker'].endswith(('.KS', '.KQ')):
        return False
    try:
        return subject['ticker'] not in sp500.members()[0]
    except (OSError, ValueError, KeyError):
        return False


class PB:
    def __init__(self, cfg, uni, journal, ask=None, clock=None, board_path=board.BOARD):
        self.cfg, self.uni, self.journal, self.ask, self.board_path = cfg, uni, journal, ask, board_path
        self.now = clock or (lambda: dt.datetime.now(KST))

    @staticmethod
    def _shower(subject, state, on_progress):
        def done(n, ok):
            state[n] = ok
            if on_progress:
                on_progress(render.progress(subject, state))
        return done

    def answer_single(self, subject, engine, kinds, qid, on_progress=None):
        """한 앱만 물었을 때. 그 앱의 답을 고치거나 줄이지 않고 온전히 전한다."""
        signals, errs = engines.run_all(subject, self.cfg, on_done=self._shower(subject, {engine: None}, on_progress), only=engine)
        now, s = self.now(), signals[engine]
        r = policy.read(s, now)
        self.journal.add({'id': qid, 'at': now.isoformat(timespec='seconds'), 'subject': subject, 'only': engine, 'kinds': kinds,
                          'signals': {engine: s}, 'engine_errors': errs})
        return render.single(subject, engine, s, r, kinds)

    def answer_one(self, subject, kinds, qid, on_progress=None):
        """→ [{kind, decision, council, text}]"""
        state = dict.fromkeys(engines.needed(subject))
        signals, errs = engines.run_all(subject, self.cfg, on_done=self._shower(subject, state, on_progress))
        if self.ask and on_progress and any(signals.values()):
            on_progress(render.progress(subject, {**state, 'council': True}))
        out, now = [], self.now()
        subject = {**subject, 'outside': outside(subject)}
        table = board.load(now, self.board_path)
        for kind in kinds:
            d = policy.decide(signals, kind, now, subject['type'], subject.get('stock_market', True))
            key = council.key(subject, signals, d) if self.ask else None
            c = (self.journal.council_of(key) or council.hold(subject, signals, d, self.ask, self.cfg)) if self.ask else {**council.fallback(subject, signals, d), 'seats': {}, 'errors': {}}
            out.append({'kind': kind, 'decision': d, 'council': c, 'text': render.answer(subject, signals, d, c, board.standing(table, signals, d),
                                                                                      watch.ahead(signals, d, now, subject['type'], subject.get('stock_market', True)))})
            self.journal.add({'id': qid, 'at': now.isoformat(timespec='seconds'), 'subject': subject, 'kind': kind, 'key': key, 'pick': c['pick'],
                              'decision': d, 'council': c, 'signals': signals, 'engine_errors': errs})
            if kind == 'entry':
                name = subject['ticker']
                wait = c['pick'] == 'wait' and d['recheck']
                self.journal.set_wait(name, {'subject': subject, 'since': now.isoformat(timespec='seconds'), 'recheck': d['recheck'],
                                            'lead': d['lead']} if wait else None)
        return out

    def handle(self, text, on_progress=None):
        """질문 글 → 보낼 글 목록"""
        jotted = note.take(text, self.uni)      # "엔비디아 샀어, 실적이 좋아서"는 물음이 아니라 매매 일기다
        if jotted:
            return jotted
        q = resolve.parse(text, self.uni)
        if q.get('list'):
            return [render.ranking(board.load(self.now(), self.board_path), q['list'], q['set'], q['only'])]
        if not q['subjects']:
            return [render.UNKNOWN if resolve.ENTRY.search(text) or resolve.HOLDER.search(text) else render.HELP]
        now = self.now()
        if self.journal.count_today(now) >= self.cfg['daily_limit']:
            return [f'오늘 답할 수 있는 {self.cfg["daily_limit"]}번을 모두 썼습니다. 내일 다시 물어봐 주세요.']
        out = []
        for i, s in enumerate(q['subjects']):
            qid = f'{now:%Y%m%d-%H%M%S}-{i}'
            if q['only']:
                out.append(self.answer_single(s, q['only'], q['kinds'], qid, on_progress))
            else:
                out += [x['text'] for x in self.answer_one(s, q['kinds'], qid, on_progress)]
        if q['extra']:
            out.append(f'한 번에 세 종목까지 봅니다. 나머지 {q["extra"]}개는 따로 물어봐 주세요.')
        return out

    def follow(self):
        """기다리라고 한 것을 다시 돌린다. 답이 바뀌었거나 약속한 날이 됐을 때만 글을 돌려준다."""
        out = []
        for key, w in list(self.journal.waits().items()):
            now = self.now()
            signals, _ = engines.run_all(w['subject'], self.cfg)
            d = policy.decide(signals, 'entry', now, w['subject']['type'], w['subject'].get('stock_market', True))
            due = now.date().isoformat() >= w['recheck']
            if d['answer'] == 'unknown' or (d['answer'] == 'wait' and not due):
                continue
            head = '기다리시던 때가 왔는지 다시 봤습니다.' if d['answer'] == 'buy' else '약속한 날이 되어 다시 봤습니다.' if due else '기다리시던 종목의 답이 바뀌었습니다.'
            res = self.answer_one(w['subject'], ['entry'], f'{now:%Y%m%d-%H%M%S}-f-{key}')
            out += [f'{head}\n\n{x["text"]}' for x in res]
        return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('ask')
    a.add_argument('text')
    f = sub.add_parser('follow')
    for p in (a, f):
        p.add_argument('--state', default=os.environ.get('PB_STATE', os.path.expanduser('~/.pb')))
        p.add_argument('--config')
        p.add_argument('--no-council', action='store_true')
    o = ap.parse_args()
    cfg = load_config(o.config)
    pb = PB(cfg, resolve.Universe.load(), Journal(o.state), None if o.no_council else council.server_ask(cfg))
    for t in (pb.handle(o.text) if o.cmd == 'ask' else pb.follow()):
        print(html.unescape(re.sub(r'<[^>]+>', '', t)), end='\n\n')


if __name__ == '__main__':
    main()
