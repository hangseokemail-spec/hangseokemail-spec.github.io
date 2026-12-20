#!/usr/bin/env python3
"""사건 기억 창고(에피소드) — 2023년 뒤 세상을 바꾼 일과 '그 뒤 결과'를 묶어 둔다 (2026-12-20 brief-chart, 석스님 직접 지시).

석스님 12/20: "과거 기억들 가져와~ 그래서 층을 탄탄하게" · "이거 언제 뭐랑 비슷한데를 누구보다 빠르게 꺼내고" ·
"그런 세상을 빠르게 대비하는 기업을 찾고 그 기업에 투자하고 싶어".
설계·시험 규칙: core/thesis/EPISODES.md.

  python3 core/thesis/episodes.py build [--cache DIR]   # 사건 원본(episodes/src/*.jsonl) + 시세 → episodes/outcomes.json(결과는 따로)
  python3 core/thesis/episodes.py recall --text "<오늘 일 한 줄>" [--tags a,b] [--asof YYYY-MM-DD] [--k 3]
       # 그날(asof)까지 '결과가 확정된' 사건만, 낱말·분야·유형 겹침 × 최근 가중(반감기 365일)으로 닮은 사건 → 그때 그 뒤·대비 기업
  python3 core/thesis/episodes.py index               # 편집장이 읽는 한 줄 목록(episodes/INDEX.md)

원본 칸: id·date(세상이 처음 안 날, 미국)·type·domain·what·mechanism·early_signs·who_prepared·losers·etfs·lesson·tags·src.
원본 글은 조사원(Opus)이 사후에 쓴 것이라 taint=1(뒤늦은 앎이 섞임) — 인출·학습 재료로만, 채점 증거로 쓰지 않는다.
결과(outcomes)는 코드가 시세로 계산: 사건 전날 종가 기준 1·5·20·40거래일 뒤 SPY 대비 초과수익, 사건 전 20일 이미 움직인 정도(pre20).
"""
import argparse, datetime as dt, glob, json, math, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
D = os.path.join(HERE, 'episodes')
SRC = os.path.join(D, 'src')
H_DAYS = 365
HZ = (1, 5, 20, 40)
sys.path.insert(0, HERE)


def load_src():
    ev = []
    for f in sorted(glob.glob(os.path.join(SRC, '*.jsonl'))):
        for ln in open(f, encoding='utf-8'):
            if ln.strip():
                e = json.loads(ln); e['taint'] = 1; ev.append(e)
    ev.sort(key=lambda e: e['date'])
    return ev


def _syms(ev):
    s = {'SPY'}
    for e in ev:
        for x in e.get('etfs') or []:
            s.add(x)
        for w in e.get('who_prepared') or []:
            t = (w.get('t') or '') if isinstance(w, dict) else str(w)
            if re.fullmatch(r'[A-Z.\-]{1,6}', t):
                s.add(t)
        for t in e.get('losers') or []:
            if re.fullmatch(r'[A-Z.\-]{1,6}', str(t)):
                s.add(t)
    return sorted(s)


def cmd_build(a):
    import analog as AN
    ev = load_src()
    px = AN.load_px(_syms(ev), a.cache)
    cal = AN.calendar(px)
    A = AN.aligned(px, cal)
    out = {}
    for e in ev:
        i = next((k for k, d in enumerate(cal) if d >= e['date']), None)
        if i is None or i < 21:
            continue
        p = i - 1   # 사건 전날 종가(그날 아침엔 이것까지만 앎)
        def rel(s, j0, j1):
            x, b = A.get(s), A['SPY']
            if x is None or j1 >= len(cal) or x[j0] is None or x[j1] is None:
                return None
            return round(AN._lr(x[j1], x[j0]) - AN._lr(b[j1], b[j0]), 4)
        row = {'d0': cal[p], 'known': {}, 'etf': {}, 'prep': {}, 'lose': {}}
        for grp, names in (('etf', e.get('etfs') or []),
                           ('prep', [w.get('t') for w in e.get('who_prepared') or [] if isinstance(w, dict)]),
                           ('lose', e.get('losers') or [])):
            for s in names:
                if s in A:
                    row[grp][s] = {'pre20': rel(s, p - 20, p), **{f'h{h}': rel(s, p, p + h) for h in HZ}}
        row['spy'] = {f'h{h}': (round(AN._lr(A['SPY'][p + h], A['SPY'][p]), 4) if p + h < len(cal) else None) for h in HZ}
        row['done'] = {f'h{h}': (cal[p + h] if p + h < len(cal) else None) for h in HZ}   # 결과가 확정된 날
        out[e['id']] = row
    os.makedirs(D, exist_ok=True)
    json.dump({'made': dt.datetime.now().isoformat(timespec='minutes'), 'asof': cal[-1], 'n': len(out), 'rows': out},
              open(os.path.join(D, 'outcomes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'사건 {len(ev)} · 결과 {len(out)} · 시세 마지막 {cal[-1]}')


def _toks(s):
    return {w for w in re.findall(r'[가-힣A-Za-z0-9]{2,}', (s or '').lower())}


def recall(text, tags=(), asof=None, k=3, ev=None, oc=None, hz='h40'):
    ev = ev if ev is not None else load_src()
    oc = oc if oc is not None else json.load(open(os.path.join(D, 'outcomes.json'), encoding='utf-8'))['rows']
    asof = asof or dt.date.today().isoformat()
    q = _toks(text) | {t.lower() for t in tags}
    res = []
    for e in ev:
        o = oc.get(e['id'])
        if not o or not o['done'].get(hz) or o['done'][hz] >= asof:   # 그날까지 결과가 확정된 것만(시점 가림)
            continue
        bag = _toks(' '.join([e.get('type', ''), e.get('what', ''), e.get('mechanism', ''), ' '.join(e.get('domain') or []), ' '.join(e.get('tags') or [])]))
        j = len(q & bag) / (len(q | bag) or 1)
        if j <= 0:
            continue
        age = (dt.date.fromisoformat(asof) - dt.date.fromisoformat(e['date'])).days
        res.append((j * 0.5 ** (age / H_DAYS), j, e, o))
    res.sort(key=lambda r: -r[0])
    return res[:k]


def cmd_recall(a):
    for s, j, e, o in recall(a.text, [t for t in (a.tags or '').split(',') if t], a.asof, a.k):
        print(json.dumps({'id': e['id'], 'date': e['date'], 'type': e['type'], 'sim': round(j, 3), 'score': round(s, 3),
                          'lesson': e.get('lesson'), 'prepared': [w.get('t') for w in e.get('who_prepared') or []],
                          'after': {'etf': o['etf'], 'prep': o['prep']}}, ensure_ascii=False))


def cmd_index(a):
    ev = load_src()
    oc = json.load(open(os.path.join(D, 'outcomes.json'), encoding='utf-8'))['rows']
    L = ['# 사건 기억 창고 — 한 줄 목록 (자동, episodes.py index)', '',
         '숫자는 사건 전날 종가 기준 40거래일 뒤 SPY 대비(%p). 대비 = 먼저 준비한 기업(사후 기록 — 참고). 원본 episodes/src/, 결과 outcomes.json.', '',
         '| 날짜 | 유형 | 무슨 일 | 대비 기업(40일 뒤) | 교훈(조건→결과) |', '|---|---|---|---|---|']
    for e in ev:
        o = oc.get(e['id'], {})
        pr = []
        for w in (e.get('who_prepared') or [])[:3]:
            t = w.get('t') if isinstance(w, dict) else w
            v = ((o.get('prep') or {}).get(t) or {}).get('h40')
            pr.append(f"{t}({v*100:+.0f})" if v is not None else str(t))
        L.append(f"| {e['date']} | {e['type']} | {e['what'][:70]} | {' '.join(pr)} | {(e.get('lesson') or '')[:80]} |")
    open(os.path.join(D, 'INDEX.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print(len(ev))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd')
    b = sp.add_parser('build'); b.add_argument('--cache')
    r = sp.add_parser('recall'); r.add_argument('--text', required=True); r.add_argument('--tags'); r.add_argument('--asof'); r.add_argument('--k', type=int, default=3)
    sp.add_parser('index')
    a = ap.parse_args()
    {'build': cmd_build, 'recall': cmd_recall, 'index': cmd_index}.get(a.cmd, lambda _: ap.print_help())(a)
