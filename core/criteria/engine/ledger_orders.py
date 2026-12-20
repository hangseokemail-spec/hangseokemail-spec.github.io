#!/usr/bin/env python3
"""계좌별 주문 — 공개 판정(core/criteria/state.json) × 비공개 보유(seoks-ledger wealth/db/holdings.json) → 비공개 장부에만 씀 (2026-12-20 B 실행기).

    python3 "$RUNNER_HUB/core/criteria/engine/ledger_orders.py" --ledger . --hub "$RUNNER_HUB"     # 서버 작업 criteria-ledger(repo seoks-ledger)
    → <ledger>/wealth/db/criteria_orders/<asof>.json  (공개 허브에는 아무것도 쓰지 않는다 — 종목·수량·계좌가 들어 있으므로)

규칙(크기 규칙 — 전부 또는 절반 한 번에):
- 원칙 적용 계좌(accounts.json rule이 참)만. 주문 자산과 같은 티커를 그 계좌가 들고 있으면 덜기 = 전부(size 1.0) 또는 절반(0.5, 내림).
- 다시 들기 = 같은 자산을 직전에 이 스크립트가 덜기로 적은 수량 × size(내림). 기록이 없으면 수량 칸을 비우고 '직전 덜기 기록 없음'.
- 전술 진입(테마)·고변동 신규주 달력 멈춤은 계좌 수량을 정하지 않는다(후보·크기는 자산관리사 콜 몫) — 표시만.
- 판정 asof가 바뀌지 않았으면 다시 쓰지 않는다.
"""
import argparse
import glob
import json
import math
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')))
    ap.add_argument('--out')
    a = ap.parse_args()
    st = json.load(open(os.path.join(a.hub, 'core', 'criteria', 'state.json'), encoding='utf-8'))
    db = os.path.join(a.ledger, 'wealth', 'db')
    hold = json.load(open(os.path.join(db, 'holdings.json'), encoding='utf-8'))
    acc = json.load(open(os.path.join(db, 'accounts.json'), encoding='utf-8'))
    accs = acc if isinstance(acc, list) else acc.get('accounts', list(acc.values()))
    rule = {x['id']: bool(x.get('rule')) for x in accs if isinstance(x, dict) and 'id' in x}
    od = a.out or os.path.join(db, 'criteria_orders')
    os.makedirs(od, exist_ok=True)
    path = os.path.join(od, f"{st['asof']}.json")
    if os.path.exists(path) and json.load(open(path, encoding='utf-8')).get('sig') == st.get('sig'):
        print('같은 판 — 그대로')
        return 0
    # 직전 덜기 수량(자산·계좌별)
    last_trim = {}
    for f in sorted(glob.glob(os.path.join(od, '*.json'))):
        if os.path.basename(f) >= f"{st['asof']}.json":
            continue
        for r in json.load(open(f, encoding='utf-8')).get('rows', []):
            if r.get('kind') == '덜기' and r.get('qty'):
                last_trim[(r['account'], r['ticker'])] = r['qty']
    rows = []
    for o in st.get('주문', []):
        tk = o['asset']
        if tk.startswith('테마:'):
            rows.append({'kind': '전술', 'ticker': tk, 'act': o['act'], 'note': '계좌 수량은 자산관리사 콜 몫(후보 상위 3 · 1/β 크기)'})
            continue
        trim = '덜기' in o['act']
        for aid, ac in (hold.get('accounts') or {}).items():
            if not rule.get(aid, False):
                continue
            q = sum(float(h.get('qty') or 0) for h in ac.get('holdings', []) if h.get('ticker') == tk)
            if trim:
                if q <= 0:
                    continue
                n = q if o['size'] == 1.0 else math.floor(q / 2)
                rows.append({'kind': '덜기', 'account': aid, 'ticker': tk, 'act': o['act'], 'size': o['size'], 'qty': n, 'to': o.get('to'),
                             'when': f"{st.get('체결일')} 종가(조건 주문은 전날 밤)"})
            else:
                base = last_trim.get((aid, tk))
                rows.append({'kind': '다시 들기', 'account': aid, 'ticker': tk, 'act': o['act'], 'size': o['size'],
                             'qty': math.floor(base * o['size']) if base else None, 'note': None if base else '직전 덜기 기록 없음 — 수량은 석스님 판단',
                             'when': f"{st.get('체결일')} 종가"})
    out = {'asof': st['asof'], 'sig': st.get('sig'), 'criteria': st.get('criteria'), 'from': 'core/criteria/state.json', 'rows': rows,
           '미룸': [f"{x['asset']} {x['act']} — {x['why']}" for x in st.get('미룸', [])]}
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"계좌별 주문 {len(rows)}줄 → {os.path.relpath(path, a.ledger)}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
