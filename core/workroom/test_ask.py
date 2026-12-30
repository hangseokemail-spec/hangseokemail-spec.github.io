"""승인실 공개 답과 비공개 장부를 가짜 자료로 대조한다. python core/workroom/test_ask.py"""
import shutil
import sys
import unittest
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ask_in
import order_api


class AskTest(unittest.TestCase):
    def setUp(self):
        tmp = HERE / ('ask-test-' + uuid.uuid4().hex)
        tmp.mkdir()
        self.addCleanup(shutil.rmtree, tmp)
        self.data = tmp / 'radar-data'
        self.ledger = tmp / 'ledger'
        self.args = SimpleNamespace(data=self.data, ledger=self.ledger, out=None)
        inbox = self.ledger / ask_in.IN
        ask_in.save(str(inbox / 'sample.json'), {'who': 'ca', 'q': '무슨 색으로 할까요?', 'options': ['빨강', '파랑']})
        self.run_inbox()
        self.aid = ask_in.load(inbox / 'done' / 'sample.json')['ask_id']

    def run_inbox(self):
        with patch.object(ask_in, 'W', return_value=order_api), patch.object(order_api, 'push_ask'), patch.object(ask_in, 'print'):
            ask_in.cmd_run(self.args)

    def check_answer(self, choice, note, expected):
        order_api.answer(self.data, {'id': self.aid, 'choice': choice, 'note': note})
        public = order_api.ask_get(self.data, self.aid)
        self.assertEqual(public, {'ok': True, 'id': self.aid, 'state': 'answered', **expected})
        self.run_inbox()
        private = ask_in.load(self.ledger / ask_in.OUT / (self.aid + '.json'))
        self.assertEqual(private['state'], public['state'])
        self.assertEqual(private['note'], note)
        self.assertEqual(private['choice'], public.get('choice', ''))
        self.assertEqual(private['choice_text'], public.get('text', ''))
        code, body = order_api.handle(self.data, 'GET', '/api/workroom/asks', '')
        self.assertEqual(code, 200)
        self.assertEqual(body['asks'][0]['note'], note)

    def test_choice_with_note(self):
        self.check_answer('B', '테두리는 흰색으로', {'choice': 'B', 'text': '파랑'})

    def test_note_only(self):
        self.check_answer('', '다른 색으로 해 주세요', {'has_note': True})

    def test_choice_only(self):
        self.check_answer('A', '', {'choice': 'A', 'text': '빨강'})

    def test_open_and_stale(self):
        for state in ('open', 'stale'):
            path = self.data / 'workroom-asks' / (self.aid + '.json')
            ask_in.save(str(path), {**ask_in.load(path), 'state': state, 'note': '비공개'})
            self.assertEqual(order_api.ask_get(self.data, self.aid), {'ok': True, 'id': self.aid, 'state': state})


if __name__ == '__main__':
    unittest.main()
