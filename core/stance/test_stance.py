#!/usr/bin/env python3
"""대세 협의체 시험 — 문(stance_gate)·카드 글·텔레그램 나누기·결정 모양 점검. python3 core/stance/test_stance.py"""
import os, sys, json, tempfile
HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'wealth'))
sys.path.insert(0, os.path.join(HUB, 'core', 'stance'))
import trigger_watch as TW  # noqa
import push as PU  # noqa
import stance as S  # noqa

cur = {'day': '2026-12-17', 'phase': '중간(반등/조정)', 'direction': '중립', 'conf': 55}
assert TW.gate_ok({'stance_gate': ['공격', '중립']}, cur) is True
assert TW.gate_ok({'stance_gate': ['공격']}, cur) is False
assert TW.gate_ok({'stance_gate': '중간(반등/조정)'}, cur) is True
assert TW.gate_ok({}, cur) is None and TW.gate_ok({'stance_gate': ['공격']}, {}) is None
t = S.card_text({**cur, 'changed': '유지', 'why': {'fund': 'f', 'senti': 's', 'macro': 'm'},
                 'invalid_if': [{'what': 'SPY', 'op': '<', 'value': 600, 'text': 'SPY 600 아래'}]},
                {'rows': [{'account': '기동', 'ticker': 'QQQ', 'from_pct': 20, 'to_pct': 30, 'shares': 3, 'price': 500, 'why': 'w'}]})
assert '기동 — QQQ 20%→30% · 3주 · 가격선 500' in t, t
assert all(len(c) <= 4100 for c in PU.tg_chunks('\n\n'.join(['가' * 3900] * 3)))
assert '앱에서 확인' not in PU.tg_text([{'kind': 'trigger', 'loud': True, 'title': '발동', 'push': 'QQQ 500 — 할 일 산다'}])
with tempfile.TemporaryDirectory() as h:
    os.makedirs(os.path.join(h, 'core', 'stance', 'log'))
    json.dump({**cur, 'invalid_if': [{'what': 'SPY', 'op': '<', 'value': 600}]}, open(os.path.join(h, 'core', 'stance', 'current.json'), 'w'))
    json.dump(cur, open(os.path.join(h, 'core', 'stance', 'log', '2026-12-17.json'), 'w'))
    assert S.lint(h, '2026-12-17') == 0
print('대세 시험 통과')
