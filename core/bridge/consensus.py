#!/usr/bin/env python3
"""Seok's Bridge 합의 판정 (토큰 0) — COMMITTEE.md 2절 4를 코드로 (2026-11-30 리허설에서 만듦).

  python3 core/bridge/consensus.py <메모 폴더> [--state <state.json>] [--rebuild]
    메모 폴더: core/bridge/memos/<판>/ (리허설은 core/bridge/rehearsal/<판>/memos/)
    r2-A.md·r2-B.md·r2-C.md 맨 끝 ```json``` 덩어리를 읽는다.
  끝 코드 0 = 합의(당번이 집필), 2 = 의장을 부른다. 이유는 한 줄씩 출력.

해석(리허설에서 정함):
  - '반대가 있다' = 찬성과 반대가 함께 있을 때(갈림). 셋 다 반대면 합의한 취소로 본다.
  - 투표 열쇠는 기존 주문 id(m1-1126-03) 또는 '새 <모델> <티커> <비중>%' 꼴. 새 주문의 비중은 열쇠 속 첫 '<숫자>%'.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STAGES = ['공격', '확대', '중립', '축소', '방어']


def arg(name, d=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else d


def memo_json(p):
    t = open(p, encoding='utf-8').read()
    m = re.findall(r'```json\s*(\{.*?\})\s*```', t, re.S)
    return json.loads(m[-1])


def main():
    d = sys.argv[1]
    st = json.load(open(arg('--state', os.path.join(ROOT, 'core/model/state.json')), encoding='utf-8'))
    R = {r: memo_json(os.path.join(d, f'r2-{r}.md')) for r in 'ABC'}
    why = []
    # 1 국면
    ix = [STAGES.index(R[r]['stance']) for r in R]
    if max(ix) - min(ix) >= 2 or len(set(ix)) == 3:
        why.append(f"국면이 벌어짐: {[R[r]['stance'] for r in R]}")
    # 2 노출
    for m in ('m1', 'm2'):
        ex = [float(R[r][m]['exposure']) for r in R]
        if max(ex) - min(ex) > 20:
            why.append(f'{m} 목표 노출이 20%p 넘게 갈림: {ex}')
    # 3·5 주문 찬반
    wmap = {o['id']: o.get('w', 0) for m in st['models'].values() for o in m['orders'] if o.get('status') == 'open'}
    keys = set().union(*(R[r].get('votes', {}).keys() for r in R))
    for k in sorted(keys):
        v = {r: R[r].get('votes', {}).get(k) for r in R}
        con = [r for r in v if v[r] == '반대']
        pro = [r for r in v if v[r] == '찬성']
        if not con or not pro:
            continue
        w = wmap.get(k.split()[0])
        if w is None:
            m = re.search(r'(\d+(?:\.\d+)?)\s*%', k)
            w = float(m.group(1)) / 100 if m else 0
        strong = [r for r in con if R[r]['confidence'] >= 60]
        new = k.split()[0] not in wmap
        if w >= 0.05 and strong:
            why.append(f'{w:.0%} 주문 「{k}」 갈림 — 찬성 {pro}, 반대 {con}(확신 60 이상 {strong})')
        elif new and w >= 0.10:
            why.append(f'신규 10% 이상 「{k}」에 반대 {con}')
    # 4 불명료 + 바늘 엇갈림
    if any(R[r].get('unclear') for r in R):
        try:
            mt = json.load(open(os.path.join(ROOT, 'chart/data/market_turn.json')))['turn']
            wind = json.load(open(arg('--wind', '/dev/null'))) if arg('--wind') else None
            pct = wind['pct3y'][-1] if wind else None
            if pct is None or (pct >= 50) == (mt['top_score'] >= 50):
                why.append(f"'불명료' 표시 + 두 바늘 엇갈림(풍향계 {pct}백분위 · 꼭지 {mt['top_score']})")
        except Exception as x:  # noqa
            why.append(f"'불명료' 표시(바늘 확인 못 함: {x})")
    # 6 새로 짜는 날
    if '--rebuild' in sys.argv:
        why.append('모델을 새로 짜는 날')
    for w in why:
        print('의장 ·', w)
    print('판정 ·', '의장을 부른다' if why else '합의 — 당번 집필')
    sys.exit(2 if why else 0)


if __name__ == '__main__':
    main()
