#!/usr/bin/env python3
"""상황실 노선도의 길마다의 상태 시험. python3 core/workroom/test_map_state.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import map_state as M
ON = {i: 'rest' for i in ('s_text', 's_rep', 's_earn', 's_px', 's_mac', 's_big', 'brief', 'radar', 'top100')}
way = lambda **k: {b: s for a, b, s in M.links(dict(ON, **k)) if a == 'data'}   # noqa: E731
assert way() == dict(brief='on', radar='on', top100='on')
assert way(s_px='bad') == dict(brief='bad', radar='on', top100='bad')      # 주가를 안 받는 레이더의 길은 그대로
assert way(s_rep='late') == dict(brief='late', radar='on', top100='late')
assert way(s_big='bad') == way()                                            # 받는 앱이 없는 재료
assert way(s_px='bad', s_rep='late')['brief'] == 'bad'
assert way(top100='off', s_px='bad')['top100'] == 'no'                      # 쉬는 앱
assert way(s_earn='off') == dict(brief='on', radar='no', top100='on')       # 받을 재료가 모두 쉼
assert all(s == 'no' for a, b, s in M.links(ON) if a != 'data')             # 아직 잇지 않은 길
print('통과')
