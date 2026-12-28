#!/usr/bin/env python3
"""기준판 watchlist(대기 후보)를 마지막 확정 종가로 다시 뽑는다 — 주간 회의 ②가 쓴다(2026-W52부터).

    python3 core/criteria/weekly/watchlist.py [--asof 2026-12-24] [--out /tmp/w.json]

계산은 첫 판과 같은 core/council/2026-12-19-speed/bt/flow_board.py 그대로(새 식 없음). 여기서는 칸 이름만 기준판 틀로 옮기고,
판정 엔진(judge.py)의 '저항 돌파'가 켜진 테마를 detectors_on에 함께 적는다. 이 파일은 기준판을 고치지 않는다.
첫 판(12/18)은 장 막판 값(live.json)으로 뽑아 값이 없는 종목이 많았고, 남은 종목이 넷이 안 되는 테마는 후보가 비었다.
그래서 확정 종가만 쓰고, 값이 빠진 종목이 있으면 missing 칸에 적는다.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
COLS = {'rebound_top': '반등 때 더 오를', 'breakout_top': '돌파 때 이어 갈', 'trim_first': '이탈 때 먼저 덜'}
BETA = {'rebound_top': [('beta_up', '상방베타'), ('beta_dn', '하방베타')], 'breakout_top': [], 'trim_first': [('beta_dn', '하방베타')]}


def build(asof=None):
    os.chdir(HUB)
    os.environ.pop('FLOW_LIVE', None)      # 잠정 값은 쓰지 않는다
    if asof:
        os.environ['FLOW_END'] = asof
    sys.path[:0] = [os.path.join(HUB, 'core', 'council', '2026-12-19-speed', 'bt'), os.path.join(HUB, 'core', 'criteria', 'engine')]
    import flow_board as F
    import judge as J
    day = str(F.DATES[F.i])
    if asof and day != asof:
        raise SystemExit(f'{asof} 종가가 없음(마지막 {day})')
    s = J.judge_v1(day)
    s = s[0] if isinstance(s, tuple) else s
    fired = {x['테마'] for x in s['테마'] if x['돌파(오늘)']}
    rows = F.board()
    order = ['급락 뒤 반등 중', '순환매 유입 시작', '고점 근처(돌파 대기)', '급락 중(반등 대기)', '자금 이탈 경계', '조용']
    rows.sort(key=lambda r: (order.index(r['장면']), -r['상대5']))
    out = []
    for r in rows:
        w = {'theme': r['테마'], 'scene': r['장면'],
             'detectors_on': [x['감지기'] for x in r['켜진감지기']] + (['저항 돌파'] if r['테마'] in fired else []),
             'd5': r['d5'], 'd20': r['d20'], 'from_high20': r['고점20대비']}
        for k, n in COLS.items():
            w[k] = [{'ticker': c['종목'], 'score': c['점수'], **{new: c[old] for new, old in BETA[k]}} for c in r['후보'].get(n, [])[:3]]
        if r['빠진종목']:
            w['missing'] = r['빠진종목']
        out.append(w)
    return day, out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--asof')
    ap.add_argument('--out')
    a = ap.parse_args()
    day, w = build(a.asof)
    txt = json.dumps({'asof': day, 'watchlist': w}, ensure_ascii=False, indent=1)
    if a.out:
        open(a.out, 'w', encoding='utf-8').write(txt)
    for x in w:
        print(x['theme'], '|', x['scene'], '|', ','.join(x['detectors_on']) or '–', '|', ' / '.join(','.join(c['ticker'] for c in x[k]) or '비어 있음' for k in COLS), x.get('missing', ''))
    print('기준', day)
