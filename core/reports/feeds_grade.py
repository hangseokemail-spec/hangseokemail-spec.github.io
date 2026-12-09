#!/usr/bin/env python3
"""고정 원천 월 등급 — 12/9 석스님 "지속적으로 좋은 리포트에서 소스를 가져오는 방법.. 안정적이고.. 좋은 퀄리티,, 경제적 효율성".

  python3 core/reports/feeds_grade.py --ledger <seoks-ledger> [--days 60] [--apply]

- 토큰 0(코드만). 매달 1회(팩터 순환과 같은 리듬 — hq.md 21번) 서버가 돈다.
- 원천(feeds.json)마다 지난 N일: 받은 편수(got) · 선별 본 편수(seen) · 선별 통과(pass) · 고른 편수(pick) · 좋은 카드(good) ·
  판에 쓰임(used — 카드 used_by) · 받기 실패(fail — probe 장부 error 누적) 를 세어 등급을 매긴다.
  - 안정성 = 1 − 실패율, 품질 = 좋은 카드율(good/pick), 경제성 = 고른 편수 대비 받은 편수(받기만 하고 안 쓰이는 원천은 낮음).
- 규칙(바꾸면 이 줄과 README 같이):
  A: pick ≥ 2 그리고 good/pick ≥ 0.6 → per_run +1(최대 6)
  C: (pick ≥ 3 그리고 good/pick < 0.34) 또는 (got ≥ 10 그리고 pick = 0) 또는 (실패 3회↑ 그리고 got = 0) → status off 제안
  B: 그 밖(자료가 모자라면 '-')
- 결과: 장부 reports/feeds/grade.json(전체 표) · --apply면 feeds.json 원천 칸에 grade·per_run을 적고, C는 status를 off로(까닭을 why 끝에 한 줄).
  status probe가 got ≥ 1이고 실패가 없으면 on으로 올린다. 새 원천 찾기는 하지 않는다(월 1회 제미나이·GPT 일감 한 장이 후보를 probe로 넣음).
- 카드 비용(달러)은 카드 장부에 원천별로 남지 않아 지금은 'API 몫 전체 ÷ 카드 수'로 어림(core/reports/api/runs가 원천을 적기 시작하면 바꿈).
"""
import argparse, datetime as dt, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)


def jload(p, d):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def grade_of(r):
    pick, good, got, fail = r['pick'], r['good'], r['got'], r['fail']
    if (pick >= 3 and good / pick < 0.34) or (got >= 10 and pick == 0) or (fail >= 3 and got == 0):
        return 'C'
    if pick >= 2 and good / pick >= 0.6:
        return 'A'
    return 'B' if got or pick else '-'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--days', type=int, default=60)
    ap.add_argument('--apply', action='store_true', help='feeds.json에 grade·per_run·status를 적는다')
    a = ap.parse_args()
    cut = (NOW - dt.timedelta(days=a.days)).strftime('%Y-%m-%d')
    fp = os.path.join(HERE, 'feeds.json')
    reg = jload(fp, {})
    R = os.path.join(a.ledger, 'reports')
    items = jload(os.path.join(R, 'feeds', 'index.json'), {}).get('items', {})
    probe = jload(os.path.join(R, 'feeds', 'probe.json'), {}).get('sources', {})
    gp = os.path.join(R, 'feeds', 'grade.json')
    old = jload(gp, {})
    state = jload(os.path.join(R, 'daily10', 'state.json'), {})
    cards = jload(os.path.join(R, 'cards', 'index.json'), {}).get('cards', {})
    picks = []
    for f in sorted(glob.glob(os.path.join(R, 'daily10', '20*.json'))):
        if os.path.basename(f)[:10] >= cut:
            picks += jload(f, {}).get('picks', [])

    rows = {}
    for s in reg.get('sources', []):
        rows[s['id']] = {'got': 0, 'seen': 0, 'pass': 0, 'pick': 0, 'good': 0, 'used': 0,
                         'fail': int((old.get('sources', {}).get(s['id']) or {}).get('fail', 0)), 'status': s.get('status')}
    for k, v in items.items():
        r = rows.get(v.get('src'))
        if r is None or str(v.get('at', ''))[:10] < cut:
            continue
        r['got'] += 1
        sv = (state.get('seen') or {}).get(k)
        if sv:
            r['seen'] += 1
            r['pass'] += 1 if sv.get('ok') else 0
    for p in picks:
        src = str(p.get('src') or '')
        if not src.startswith('feed:') or src[5:] not in rows:
            continue
        r = rows[src[5:]]
        r['pick'] += 1
        c = cards.get(p.get('id')) or {}
        r['good'] += 1 if (c.get('good') or c.get('ok')) else 0
        r['used'] += 1 if c.get('used_by') else 0
    # 실패는 회차마다 누적(장부가 마지막 결과만 가짐) — 성공하면 0으로
    for sid, st in probe.items():
        if sid in rows:
            last = (old.get('seen_probe') or {}).get(sid)
            if st.get('at') != last:
                rows[sid]['fail'] = rows[sid]['fail'] + 1 if st.get('error') and not st.get('new') else 0
    out = {'about': 'core/reports/feeds_grade.py — 원천 월 등급(토큰 0). A 늘림 · B 그대로 · C 끄기 제안', 'at': NOW.isoformat(timespec='minutes'),
           'days': a.days, 'sources': {}, 'seen_probe': {k: v.get('at') for k, v in probe.items()}}
    changed = []
    for s in reg.get('sources', []):
        r = rows[s['id']]
        g = grade_of(r)
        r.update(grade=g, good_rate=round(r['good'] / r['pick'], 2) if r['pick'] else None,
                 use_rate=round(r['pick'] / r['got'], 2) if r['got'] else None)
        out['sources'][s['id']] = r
        if not a.apply or s.get('status') in ('off', 'find'):
            continue
        s['grade'] = f"{g} {NOW:%Y-%m} (받음 {r['got']}·고름 {r['pick']}·좋은 카드 {r['good']}·실패 {r['fail']})"
        if g == 'A':
            s['per_run'] = min(int(s.get('per_run') or 3) + 1, 6)
            changed.append(f"{s['id']} 몫 {s['per_run']}")
        elif g == 'C':
            s['status'] = 'off'
            s['why'] = s.get('why', '') + f" → {NOW:%Y-%m-%d} 월 등급 C로 끔(받음 {r['got']}·고름 {r['pick']}·좋은 카드 {r['good']}·실패 {r['fail']})"
            changed.append(f"{s['id']} 끔")
        elif s.get('status') == 'probe' and r['got'] >= 1 and r['fail'] == 0:
            s['status'] = 'on'
            changed.append(f"{s['id']} 시험→on")
    os.makedirs(os.path.dirname(gp), exist_ok=True)
    json.dump(out, open(gp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if a.apply and changed:
        reg['updated'] = NOW.strftime('%Y-%m-%d')
        json.dump(reg, open(fp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for sid, r in out['sources'].items():
        print(f"{sid:16s} {r['grade']} 받음 {r['got']:3d} 통과 {r['pass']:3d} 고름 {r['pick']:2d} 좋음 {r['good']:2d} 쓰임 {r['used']:2d} 실패 {r['fail']}")
    print('바뀜:', ', '.join(changed) or '없음')
    return 0


if __name__ == '__main__':
    sys.exit(main())
