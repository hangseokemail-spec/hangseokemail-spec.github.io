#!/usr/bin/env python3
"""융합 운영 — 결과로 채점하고 과목 신뢰도를 다시 매긴다 (주문 O-hq-융합, 선생님 12/1 "실제로 일어나는 일을 가지고 판단").

서버 작업 fusion-score 가 매일 23:40 허브 폴더에서 부른다(토큰 0).
  python3 core/tools/fusion_score.py [--today YYYY-MM-DD] [--machine]
  --machine  먼저 fusion_machine.grade_machine — series 있는 예측을 공동 풀에서 자동 채점(grade by "machine",
             brier·brier_clim·기준선) → 그 뒤 아래 신뢰도 계산 → core/fusion/scorecard.json(결정판 성적표). O-hq-점선면(12/8).

읽는 곳(추가 전용 장부만 읽는다)
  core/fusion/outcomes.jsonl   예측 {"kind":"predict","id","at","subject","area","claim","check":{"what","when","success"},"confidence"}
                               채점 {"kind":"grade","ref":예측 id,"at","score":1|0.5|0,"why","by"}
  chart/db/grades.json         Picker 판정 성적(최근 13주 '모델' edge5 — 같은 종목군 동일가중 대비 %p, 12/8 sell_hit에서 바꿈)
  core/decisions/scoreboard.json  앱 결정 채점(stats — 앱별 적중, 있으면)
쓰는 곳
  core/fusion/trust.json       과목×분야 배수 0.5~1.5 = 0.5 + 베타 사후 평균(사전 10:10 → 표본 적으면 1.0 근처)
  core/fusion/pending.json     채점할 때가 지난 예측(말로 된 결과 — 일요일 브리핑의 top 등급이 판정해 grade 줄을 단다)
  core/fusion/trust_log.jsonl  배수가 0.05 넘게 바뀐 기록(추가만, 30일 뒤 '바꾼 게 맞았나' 채점 재료)
"""
import argparse, datetime as dt, json, os

KST = dt.timezone(dt.timedelta(hours=9))
HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
F = os.path.join(HUB, 'core', 'fusion')
A0 = B0 = 10.0   # 사전 — 적중 0.5에 표본 20건 무게


def jload(p, d):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def lines(p):
    out = []
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            ln = ln.strip()
            if ln:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    pass
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--today', default=dt.datetime.now(KST).strftime('%Y-%m-%d'))
    ap.add_argument('--machine', action='store_true')
    A = ap.parse_args()
    today = A.today
    wait = []
    if A.machine:
        import fusion_machine as FM
        new, wait = FM.grade_machine(today)
        print(f'{today}: 자동 채점 {len(new)}줄 · 풀 값 기다림(3일↑) {len(wait)}')
    since = (dt.date.fromisoformat(today) - dt.timedelta(days=90)).isoformat()
    tally = {}   # (subject, area) -> [hits, n]

    def put(s, a, h, n):
        t = tally.setdefault((s, a), [0.0, 0.0])
        t[0] += h
        t[1] += n

    rows = lines(os.path.join(F, 'outcomes.jsonl'))
    preds = {r['id']: r for r in rows if r.get('kind') == 'predict' and r.get('id')}
    graded = {}
    for r in rows:
        if r.get('kind') == 'grade' and r.get('ref') in preds:
            graded[r['ref']] = r
    for pid, g in graded.items():
        p = preds[pid]
        if str(g.get('at', ''))[:10] >= since:
            put(p.get('subject', '?'), p.get('area', 'all'), float(g.get('score', 0)), 1)
    pending = [p for pid, p in preds.items() if pid not in graded and str((p.get('check') or {}).get('when', '9999'))[:10] <= today
               and not (A.machine and (p.get('check') or {}).get('series'))]   # series 줄은 기계 몫(3일 넘게 값 없으면 machine-wait로)
    # Picker 판정 성적
    gr = jload(os.path.join(HUB, 'chart', 'db', 'grades.json'), {})
    m = ((gr.get('by_src') or {}).get('최근13주') or {}).get('모델') or {}
    if m.get('n5') and m.get('edge5') is not None:   # 적중률(sell_hit) → 실제 우위 edge5(O-hq-점선면 4)
        n = min(int(m['n5']), 200)   # 한 출처가 전체를 덮지 않게 200건 무게까지만
        h = 0.5 + max(-2.0, min(2.0, float(m['edge5']))) / 4.0   # ±2%p에서 0·1
        put('lab', '단기판정', n * h, n)
    # 앱 결정 채점
    sb = jload(os.path.join(HUB, 'core', 'decisions', 'scoreboard.json'), {})
    for k, v in (sb.get('stats') or {}).items():
        if isinstance(v, dict) and v.get('n') and v.get('hit') is not None:
            app = k.split('|')[0] if '|' in k else k
            put({'paper': 'paper', 'seokonomy': 'paper', 'seoks': 'seoks', 'picker': 'lab', 'stock': 'lab', 'top100': 'top100', 'guru13f': 'top100', 'model_book': 'invest', 'editorial': 'invest', 'hq': 'ai-ops'}.get(app, app),
                '결정', float(v['hit']) * float(v['n']), float(v['n']))
    old = jload(os.path.join(F, 'trust.json'), {})
    W = old.get('weights', {})
    changes = []
    for (s, a), (h, n) in tally.items():
        mult = round(0.5 + (h + A0) / (n + A0 + B0), 3)
        prev = (W.get(s) or {}).get(a)
        W.setdefault(s, {})[a] = mult
        W[s]['n'] = int(max(W[s].get('n', 0), n)) if a != 'all' else int(n)
        if prev is None or abs(prev - mult) > 0.05:
            changes.append({'at': today, 'subject': s, 'area': a, 'from': prev, 'to': mult, 'n': int(n), 'hit': round(h / n, 3) if n else None})
    old.update({'about': old.get('about', '과목×분야 신뢰도 배수'), 'updated': today, 'weights': W})
    json.dump(old, open(os.path.join(F, 'trust.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if wait:
        pending += [dict(w, kind='machine-wait') for w in wait]
    if A.machine:
        import fusion_machine as FM
        sc = FM.scorecard(today, picker=FM.picker_cell(gr))
        json.dump(sc, open(os.path.join(F, 'scorecard.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'updated': today, 'pending': pending}, open(os.path.join(F, 'pending.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if changes:
        with open(os.path.join(F, 'trust_log.jsonl'), 'a', encoding='utf-8') as f:
            for c in changes:
                f.write(json.dumps(c, ensure_ascii=False) + '\n')
    print(f'{today}: 칸 {len(tally)} · 바뀜 {len(changes)} · 채점 대기 {len(pending)}')


if __name__ == '__main__':
    main()
