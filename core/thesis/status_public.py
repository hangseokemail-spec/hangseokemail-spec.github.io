#!/usr/bin/env python3
"""논리 카드 공개판 — 축 상태 낱말만(2026-12-08 석스 자산관리사).

cards.py 머리말의 원칙 그대로: 조건 숫자 확정본은 비공개 seoks-ledger thesis/<축>.json,
공개 쪽은 '축 상태만'. 여기서는 지표 이름과 상태(멀음·근처·닿음·자료 없음)만 옮긴다 —
값·깨짐 조건 숫자·보유 여부는 쓰지 않는다.

    python3 core/thesis/status_public.py --ledger <seoks-ledger> [--out core/thesis/status.json]
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--out', default=os.path.join(HERE, 'status.json'))
    a = ap.parse_args()
    out = {'_설명': '논리 카드 축 상태(공개판 — 이름·상태만). 원본·숫자는 비공개 장부. core/thesis/status_public.py', 'axes': {}}
    made = []
    for ax in ('ai', 'semi', 'cyber'):
        p = os.path.join(a.ledger, 'thesis', f'{ax}.json')
        if not os.path.exists(p):
            continue
        c = json.load(open(p, encoding='utf-8'))
        made.append(c.get('made') or '')
        out['axes'][ax] = {
            'thesis': c.get('thesis'),
            'made': c.get('made'),
            'touched': c.get('touched', 0), 'near': c.get('near', 0), 'missing': c.get('missing', 0),
            'indicators': [{'id': i.get('id'), 'name': i.get('name'), 'status': i.get('status')} for i in c.get('indicators') or []],
            'expect': (c.get('expect_break') or {}).get('status'),  # 축 ETF÷SPY 26주 저점 — 상태 낱말만(12/8 점선면-3)
        }
    out['made'] = max(made) if made else None
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(f"축 {len(out['axes'])}개 → {a.out}")


if __name__ == '__main__':
    main()
