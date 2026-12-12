#!/usr/bin/env python3
"""Lens 1~5호 다시 쓰기(2026-12-12 12:46 석스님 "1~5호 렌즈 다 다시써.. 지금 즉시 반영해" · 12:45 "동일한 리포트는 렌즈에서 2번 사용하지 마").
판마다 서로 다른 리포트만(그 판 날짜까지 나온 카드), 한 리포트는 한 판에만. 내용은 카드의 우리 말·확인된 숫자(lens.alt_items) — 모델 0.
    python3 core/reports/lens_rebuild.py --ledger <seoks-ledger>
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lens as Lz  # noqa: E402

# 전략실 배정(12/12) — 그 판 날짜까지 나온 카드 중 미국을 설명하는 깊은 것, 판마다 다른 주제
PLAN = {
    '2026-12-08': ['20261207-14c63e', '20261207-72750f'],                       # 1호: AI 불안 지속(신한 주간 가이드) · 사우디 OSP 할인과 232조(하나)
    '2026-12-09': ['20261130-b5bcbb', '20261201-17ac4a', '20261130-4ea064'],    # 2호: 조정의 끝자락(대신 400쪽) · 페트로달러→칩(iM) · 미국의 다음 타깃 OPEC(하나)
    '2026-12-10': ['20261209-e61ece', '20260710-a6f66d'],                       # 3호: JP모건 Guide to the Markets · 연준 통화정책 보고서
    '2026-12-11': ['20261209-d934ce', '20261113-e01028'],                       # 4호: EIA 단기 에너지 전망 · 연준 금융안정 보고서
    '2026-12-12': ['20261208-6e377e', '20261201-ddc2e8', '20261202-a6b0b1'],    # 5호: 미국 전력시장(유진) · 2027 의료기기(키움) · 친환경차·2차전지(하나)
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--hub', default=Lz.HUB)
    a = ap.parse_args()
    cards = Lz.load_cards(a.ledger, 400)
    flat = [c for v in PLAN.values() for c in v]
    assert len(flat) == len(set(flat)), '한 리포트가 두 판에'
    used = {'_설명': 'Lens에 낸 리포트 목록 — 한 번 낸 리포트는 다시 안 냄(석스님 12/12 12:45). lens.py가 쓰고 거른다. 원문 아님, 카드 id·제목만.',
            'updated': Lz.NOW.isoformat(timespec='minutes'), 'cards': {}}
    for ed, ids in PLAN.items():
        miss = [i for i in ids if i not in cards]
        assert not miss, (ed, miss)
        late = [i for i in ids if str(cards[i].get('date')) > ed]
        assert not late, ('판 날짜 뒤 리포트', ed, late)
        sub = {i: cards[i] for i in ids}
        items = sorted(Lz.alt_items(sub, set()), key=lambda x: ids.index(x['id']))
        for it in items:
            it['kind'] = '오늘의 리포트'
        doc = {'_설명': 'Lens 오늘의 리포트(판 날짜별) — 12/12 다시 씀(lens_rebuild.py), 카드의 우리 말·확인 숫자만', 'date': ed, 'mode': 'reports',
               'updated': Lz.NOW.isoformat(timespec='minutes'), 'items': items, 'folder': '드라이브 AI/경제 리포트함/브리프 선정 리포트'}
        Lz.jsave(os.path.join(a.hub, 'core', 'brief', 'lens', 'day', f'{ed}.json'), {'date': ed, 'bundle': doc, 'deep': {'date': ed, 'items': []}})
        for it in items:
            used['cards'][it['id']] = {'date': ed, 'where': '오늘의 리포트', 'title': it.get('title'), 'broker': it.get('broker')}
        if ed == max(PLAN):
            Lz.jsave(os.path.join(a.hub, 'core', 'brief', 'lens', 'bundle.json'), doc)
            Lz.jsave(os.path.join(a.hub, 'core', 'brief', 'lens', 'deep.json'), {'date': ed, 'updated': doc['updated'], 'items': []})
        print(ed, ' / '.join(f"{it.get('broker')}「{str(it.get('title'))[:24]}」" for it in items))
    Lz.jsave(os.path.join(a.hub, 'core', 'brief', 'lens', 'used.json'), used)


if __name__ == '__main__':
    main()
