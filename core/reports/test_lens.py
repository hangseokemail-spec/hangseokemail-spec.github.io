#!/usr/bin/env python3
"""lens.py 묶음 시험 — 지어낸 카드와 답으로. AI를 부르지 않는다."""
import json
import os
import sys
import tempfile
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lens as N  # noqa: E402


def card(i):
    return {'id': f'c{i}', 'title': f'제목 {i}', 'broker': '증권사', 'date': N.TODAY, 'pages': 20, 'thesis': '가', 'nums': []}


def setup(answers):
    L, hub, asked, box = tempfile.mkdtemp(), tempfile.mkdtemp(), [], {'c1': card(1), 'c2': card(2)}

    def call(m, step, tier, system, user, **k):
        asked.append((system, user))
        return answers.pop(0)
    sys.modules['claude_api'] = types.SimpleNamespace(Meter=lambda *a, **k: types.SimpleNamespace(usd=0), call=call, parse_json=json.loads)
    sys.modules['motto'] = types.SimpleNamespace(guide=lambda who: '')
    N.load_cards = lambda *a, **k: dict(box)
    N.C.budget_ok, N.C.save_cost = lambda *a: True, lambda *a: None
    N.alt_items = lambda *a: []
    N.jsave(os.path.join(hub, 'core', 'brief', 'lens', 'bundle.json'), {'date': '2026-01-01', 'items': []})
    return L, hub, asked, box


def test_same_cards_asked_once():
    L, hub, asked, box = setup(['{"items": []}'] * 5)
    for _ in range(3):
        N.write_bundle(L, hub)
    assert len(asked) == 1, '카드가 그대로면 하루에 한 번만 묻는다'
    box['c3'] = card(3)
    N.write_bundle(L, hub)
    assert len(asked) == 2, '새 카드가 오면 다시 묻는다'
    box['c1']['thesis'] = '나'
    N.write_bundle(L, hub)
    assert len(asked) == 3, '카드 내용이 바뀌어도 다시 묻는다'
    os.environ['LENS_REASK'] = '1'
    try:
        N.write_bundle(L, hub)
    finally:
        del os.environ['LENS_REASK']
    assert len(asked) == 4, '스위치를 켜면 옛 방식'
    N.write_bundle(L, hub, force=True)
    assert len(asked) == 5
    assert N.jload(os.path.join(hub, 'core', 'brief', 'lens', 'bundle.json'), {})['checked'] == N.TODAY


def test_only_clear_none_is_kept():
    L, hub, asked, _ = setup(['깨진 답', '{"items": [{"title": "근거 없는 묶음", "sides": []}]}', '{"why": "칸이 없음"}', '{"items": []}'])
    sys.modules['claude_api'].parse_json = lambda s: json.loads(s)
    for _ in range(5):
        N.write_bundle(L, hub)
    assert len(asked) == 4, '못 읽은 답과 검사에서 떨어진 묶음은 다음 회차에 다시 묻는다'


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
    print('ok')
