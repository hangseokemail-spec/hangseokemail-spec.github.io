#!/usr/bin/env python3
"""자산관리사 추천 포트 새 판 넷 — 공격·방어·노후·올라운드 (석스님 2026-12-11 19:48, 서버 한 번 작업, 토큰 0).

  python3 core/wealth/ports_reset.py --ledger <seoks-ledger> --spec core/wealth/ports/<날짜>.json [--dry]

- 최신 모아보기 판단(wealth/judgments/all/*.json 맨 끝)을 그대로 복사하고 `picks`·`model_ports`만 새 판으로 바꿔 새 판단 파일로 쓴다
  (계좌 판단·신호·종목 판단은 그대로 — 화면의 다른 탭이 깨지지 않게).
- spec의 포트(협의체가 정한 종목·비중·근거·백테스트)로 바꿈. spec에 올라운드가 없으면 지금 판의 '편집장 포트'를 옮기고 이름만 바꿈.
- `fill_at`(spec)으로 perf.py가 '그 시각 뒤 처음 끝나는 미국장 종가'에 산 것으로 기록 — 12/11 05:00 KST = 12/10 미국 종가.
- 출력엔 개수만(공개 저장소 규칙 — 장부 내용은 찍지 않음).
"""
import argparse
import copy
import datetime as dt
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

KST = dt.timezone(dt.timedelta(hours=9))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--spec', required=True)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    spec = json.load(open(a.spec, encoding='utf-8'))
    d = os.path.join(a.ledger, 'wealth', 'judgments', 'all')
    fs = sorted(glob.glob(os.path.join(d, '*.json')))
    if not fs:
        print('모아보기 판단이 없음 — 그만'); return 1
    last = json.load(open(fs[-1], encoding='utf-8'))
    if last.get('ports_spec') == spec.get('id'):
        print('이미 이 판으로 바꿈 — 건너뜀'); return 0
    ed = next((p for p in last.get('picks') or [] if '편집장' in str(p.get('title') or p.get('direction') or '')), None)
    edm = next((m for m in last.get('model_ports') or [] if '편집장' in str(m.get('direction') or '')), None)
    picks, mps = [], []
    for p in spec['ports']:
        card = {k: p[k] for k in ('title', 'direction', 'thesis', 'weights', 'holdings', 'backtest', 'break', 'when', 'by', 'rule') if k in p}
        card['evidence'] = p.get('evidence') or {}
        picks.append(card)
        mps.append({'direction': p['direction'], 'holdings': [{'ticker': h['ticker'], 'weight': h['weight']} for h in p['holdings']],
                    'backtest': p.get('backtest'), 'note': p.get('thesis'), 'fill_at': spec['fill_at']})
    if ed and not any(x['direction'] == spec.get('allround_name', '올라운드') for x in picks):   # spec에 올라운드가 없을 때만 옛 편집장 포트를 옮김
        a4 = copy.deepcopy(ed)
        a4['title'] = a4['direction'] = spec.get('allround_name', '올라운드')
        a4['rule'] = '옛 4번 포트 그대로(석스님 12/11 19:48 "4번은 지금 그대로")'
        picks.append(a4)
        w = a4.get('weights') or {h.get('ticker'): h.get('weight') for h in (edm or {}).get('holdings') or []}
        mps.append({'direction': a4['direction'], 'holdings': [{'ticker': t, 'weight': x} for t, x in w.items()],
                    'backtest': a4.get('backtest') or (edm or {}).get('backtest'), 'note': a4.get('thesis'), 'fill_at': spec['fill_at']})
    new = copy.deepcopy(last)
    now = dt.datetime.now(KST)
    name = now.strftime('%Y%m%d-%H%M') + '.json'
    new.update({'id': 'all/' + name, 'at': now.isoformat(timespec='minutes'), 'picks': picks, 'model_ports': mps,
                'ports_spec': spec.get('id'), 'ports_rule': spec.get('rule'), 'made_by': spec.get('by'),
                'from_judgment': os.path.basename(fs[-1])})
    # 12/12 석스님 "연동된 거 한꺼번에" — 앞 판의 headline·do_now를 베끼지 않는다(12/11 2017·12/12 0040 판이 옛 글을 들고 있었음)
    new['headline'] = '추천 포트 넷을 새 판으로 바꿨다 — 공격·방어·노후·올라운드, 보유 판단은 다음 판단에서 다시 본다'
    new['do_now'] = ['오늘 할 일 없음 — 추천 포트만 새 판으로 바뀜']
    new.pop('alternatives', None)
    new.pop('paths', None)   # '내 포트에서 가는 길'은 옛 판 기준이라 새 판에서는 뺌(석스님 '내 포트 기준하지 말고')
    import judge_lint
    _, block = judge_lint.check(new, 'all', last)
    if block:
        print('판단 검사 경고:', ', '.join(b.split(':')[0] for b in block), f'{len(block)}건 — 다음 판단에서 고쳐 쓰기')
    if a.dry:
        print('새 판(시험):', len(picks), '포트 ·', '올라운드 있음' if ed else '편집장 포트 없음'); return 0
    with open(os.path.join(d, name), 'w', encoding='utf-8') as f:
        json.dump(new, f, ensure_ascii=False, indent=1)
    print('새 판단', name, '· 포트', len(picks), '·', '올라운드 있음' if ed else '편집장 포트 없음')
    return 0


if __name__ == '__main__':
    sys.exit(main())
