#!/usr/bin/env python3
"""chat_in.py 시험 — 가짜 장부로 질문 기록·캡처 교체·체결 더하기."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import book, chat_in  # noqa: E402

L = tempfile.mkdtemp()
db = os.path.join(L, 'wealth', 'db'); os.makedirs(db)
json.dump({'accounts': [{'id': 'a1', 'name': '시험'}]}, open(os.path.join(db, 'accounts.json'), 'w'))
q1 = chat_in.qa(L, {'q': '물음', 'answer': {'conclusion': '유지', 'line': '답'}})
q2 = chat_in.qa(L, {'q': '물음2'})
assert q1 != q2 and book._qa(L)[0]['status'] in ('답함', '대기')
ch, w, moved = chat_in.capture(L, {'account': 'a1', 'rows': [{'ticker': 'AAA', 'name': 'a', 'qty': 10, 'avg': 5, 'cur': 'USD'}]})
assert moved and ch['diff'] == [{'ticker': 'AAA', 'before': 0, 'after': 10}]
ch, w, moved = chat_in.capture(L, {'account': 'a1', 'trades': [{'side': '매도', 'ticker': 'AAA', 'qty': 4, 'price': 6, 'cur': 'USD'}]})
assert ch['kind'] == 'delta' and ch['diff'][0]['after'] == 6
try:
    chat_in.capture(L, {'account': 'a9', 'rows': []}); raise SystemExit('없는 계좌를 받음')
except book.Reject:
    pass
print('chat_in 시험 통과')
