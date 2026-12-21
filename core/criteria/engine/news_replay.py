#!/usr/bin/env python3
"""뉴스 가점(news_weights) 그림자 재비교 — 판마다 그날 정보로 깃발 끔/켬 slate를 다시 돌려 무엇이 바뀌는지 잰다(12/21 금융 프로젝트 「새 로직 한 달 평가」).

    python3 core/criteria/engine/news_replay.py --root <seoks-ledger> --dates 2026-12-08,2026-12-09,... [--cur <current.json>] [--out /tmp/r.json]

- state.json은 판마다 judge.py --asof <전 미국 거래일>로 새로 만든다(그날까지 자료만 — 미래값 없음). 파일은 임시 폴더에만 쓴다.
- current.json은 --cur(기본 지금 판). 12/20 전 판에는 current.json이 없었으므로 watchlist(대기 후보)는 그 뒤 정보가 섞인다 — 'nowl'(후보 없이) 변형으로 범위를 함께 본다.
- 변형: off(깃발 끔) · on5d(지금 안: scale 0.5, 5일 안 울림=30) · today(대안 A: 오늘 울림만 30) · nowl(대기 후보 없이).
- 판 품질 대리 지표: 들어온·나간 카드의 뇌 중요도 I(imp.json). 허브·장부에 아무것도 쓰지 않는다(slate()만 부르고 freeze·merge_day는 부르지 않음).
공개 허브 — 종목 비중·계좌 없음.
"""
import argparse
import copy
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'brief', 'tools'))
sys.path.insert(0, HERE)
import brief_select as B  # noqa: E402
import news_bonus as N  # noqa: E402


def prev_us_day(d):
    x = dt.date.fromisoformat(d) - dt.timedelta(days=1)
    while x.weekday() >= 5:
        x -= dt.timedelta(days=1)
    return x.isoformat()   # 휴장일이면 judge가 그 앞 마지막 종가를 쓴다


def run(root, dates, cur):
    tmp = tempfile.mkdtemp(prefix='news_replay_')
    c0 = json.load(open(cur, encoding='utf-8'))
    nowl = dict(copy.deepcopy(c0), watchlist=[])
    p_nowl = os.path.join(tmp, 'cur_nowl.json')
    json.dump(nowl, open(p_nowl, 'w', encoding='utf-8'), ensure_ascii=False)
    V = {'off': (cur, {'on': False}), 'on5d': (cur, {'on': True, 'scale': 0.5}),
         'today': (cur, {'on': True, 'scale': 0.5, 'hot_mode': 'today'}), 'nowl': (p_nowl, {'on': True, 'scale': 0.5})}
    led = B._load(os.path.join(root, 'digest', 'threads', 'ledger.json'), {})
    rows = []
    for D in dates:
        st = os.path.join(tmp, f'state-{D}.json')
        subprocess.run([sys.executable, os.path.join(HERE, 'judge.py'), '--asof', prev_us_day(D), '--no-notify', '--out', st],
                       check=True, capture_output=True)   # judge는 지금 current.json 규칙으로 그날 종가까지만 본다
        cards, _ = B.read_input(os.path.join(root, 'digest', 'day', D, 'am.json'))
        recent = [c for c in B.recent_cards(root, D) if c not in cards]
        B.attach_imp(root, D, cards, recent)
        I = {c.get('event_id'): (c.get('imp') or {}).get('I') for c in cards + recent if isinstance(c, dict)}
        row = {'D': D, 'cands': len(cards)}
        N.STATE = st
        for k, (cp, fl) in V.items():
            fp = os.path.join(tmp, 'flag.json')
            json.dump(fl, open(fp, 'w'))
            N.CUR, N.FLAG = cp, fp
            N._C.clear()
            out = B.slate(copy.deepcopy(cards), D, None, copy.deepcopy(recent), led)
            row[k] = [s.get('card') or f"memo:{s.get('why')}" for s in out['items']]
            if k == 'on5d':
                row['bonus'] = {c['event_id']: N.bonus(c)[0] for c in cards if isinstance(c, dict) and c.get('event_id')}
        o = row['off']
        row['cmp'] = {}
        for k in ('on5d', 'today', 'nowl'):
            v = row[k]
            ins, outs = [x for x in v if x not in o], [x for x in o if x not in v]
            row['cmp'][k] = {'ins': ins, 'outs': outs, 'moved': sum(1 for x in v if x in o and v.index(x) != o.index(x)),
                             'top3_same': v[:3] == o[:3], 'I_in': [I.get(x) for x in ins], 'I_out': [I.get(x) for x in outs]}
        rows.append(row)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True)
    ap.add_argument('--dates', required=True)
    ap.add_argument('--cur', default=N.CUR)
    ap.add_argument('--out')
    a = ap.parse_args()
    rows = run(a.root, [d.strip() for d in a.dates.split(',') if d.strip()], a.cur)
    for r in rows:
        b = r['bonus']
        sat = sum(1 for x in b.values() if x >= 30) / max(1, len(b))
        print(r['D'], f"후보 {r['cands']} · 30점 {sat:.0%}", {k: (len(c['ins']), c['moved'], c['top3_same']) for k, c in r['cmp'].items()})
    if a.out:
        json.dump(rows, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
