#!/usr/bin/env python3
"""예측 장부 — '이렇다면 이렇게 돼야 한다'를 적고 코드가 채점한다 (2026-12-20 brief-chart, 석스님 직접 지시).

석스님 12/20: "이렇다면 이렇게 되야 하는데 같은 추론을 통해 예측 성공률을 크게 키우는" · "그런 세상을 빠르게 대비하는 기업을
찾고 그 기업에 투자하고 싶어" · "앗.. 위험한데.. 앗.. 지금 사야하는데.. 같은 초감각도 결국 오감 위에 경험과 장기기억이 합쳐져서".
규칙: core/thesis/PREDICT.md. 화면 없음(장부만). 보유·비중과 무관.

  python3 core/thesis/predict.py add --ed 2026-12-22 --cond "<무엇이 관측됐나/되면>" --target SMH --dir + --hz 20 --p 0.6 \
        --why "<기전 한 줄>" [--prep "VRT:수주잔고 2배(10/22 실적)" --prep "ETN:…"] [--sense 실물 --sense 기업] [--ep E-…] \
        --by "브리프 편집장" --model claude-opus-5-6
  ※ 기존 판 예측(front.preds P-brief-…, core/fusion 채점)은 시장·사건 예측. 이 장부는 '변화 → 먼저 대비한 기업 바구니'만(겹치지 않게).
  python3 core/thesis/predict.py score [--cache DIR]     # 만기 된 줄 채점 → predict/score.json
  python3 core/thesis/predict.py list [--open]

감각 계통(--sense, Fable 2차 '네 계통'): 실물(풀 숫자·수출·현물값) · 기업(어닝콜·공시·수주·가이던스 — 회사의 말과 행동) ·
사람(정책·정치·규범·젊은 세대·소비) · 가격(주가·추정치·포지션). 육감 꼬리표는 코드가 붙인다(사람이 붙이지 않음):
  가격 말고 서로 다른 계통 2개 이상 & 대상의 사건 전 20일 SPY 대비 |움직임| ≤ 3%p(아직 조용함) → sixth = 'risk'(dir −) | 'chance'(dir +).
검증 전에는 '참고'. 30건 뒤 육감 줄 vs 나머지 줄 첫 비교(PREDICT.md 4절).
"""
import argparse, datetime as dt, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'predict')
LEDGER = os.path.join(D, 'ledger.jsonl')
KST = dt.timezone(dt.timedelta(hours=9))
SYS = ('실물', '기업', '사람', '가격')
QUIET = 0.03
sys.path.insert(0, HERE)


def _rows():
    if not os.path.exists(LEDGER):
        return []
    return [r for r in (json.loads(x) for x in open(LEDGER, encoding='utf-8') if x.strip()) if r.get('kind') != 'skip']


SKIPS = os.path.join(D, 'skips.jsonl')


def cmd_skip(a):
    """그날 줄을 안 적은 이유 한 줄(12/22 첫 판: 0줄이 '안 봄'인지 '볼 게 없었음'인지 구별이 안 됐음)."""
    os.makedirs(D, exist_ok=True)
    with open(SKIPS, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'ed': a.ed, 'why': a.why, 'by': a.by, 'at': dt.datetime.now().isoformat(timespec='minutes')}, ensure_ascii=False) + '\n')
    print('건너뜀 기록')


def _px(syms, cache=None):
    import analog as AN
    px = AN.load_px(sorted(set(syms) | {'SPY'}), cache, since='2025-06-01')
    cal = AN.calendar(px)
    return AN, cal, AN.aligned(px, cal)


def _p0(cal, ed):
    """판 날짜(KST 아침) 기준 마지막으로 아는 미국 종가 = ed 보다 이른 마지막 거래일."""
    k = [i for i, d in enumerate(cal) if d < ed]
    return k[-1] if k else None


def cmd_add(a):
    if a.dir not in ('+', '-'):
        sys.exit('dir은 + 또는 -')
    if not (0.5 <= a.p <= 0.95):
        sys.exit('p는 0.5~0.95(방향 확률)')
    if a.hz != 20:
        sys.exit('hz는 20(거래일 = 한 달) — 석스님 12/20 "40거래일 너무 길고 1달에 한 번"')
    for s in a.sense or []:
        if s not in SYS:
            sys.exit(f'감각 계통은 {SYS} 중')
    rows = _rows()
    key = (a.ed, a.target, a.dir, a.hz)
    if any((r['ed'], r['target'], r['dir'], r['hz']) == key for r in rows):
        sys.exit('같은 판·대상·방향·시차가 이미 있음(중복 금지)')
    if len(a.prep or []) < 2:
        sys.exit('대비 기업(--prep "티커:행동·날짜") 2개 이상 — 이 장부는 변화 → 먼저 대비한 기업 바구니(시장 예측은 기존 P-brief preds)')
    prep = []
    for x in a.prep or []:
        t, _, why = x.partition(':')
        prep.append({'t': t.strip().upper(), 'act': why.strip()})
    pre20 = None
    try:
        AN, cal, A = _px([a.target], a.cache)
        i = _p0(cal, a.ed)
        if i is not None and i >= 20 and A.get(a.target):
            pre20 = round(AN._lr(A[a.target][i], A[a.target][i - 20]) - AN._lr(A['SPY'][i], A['SPY'][i - 20]), 4)
    except Exception:
        pass
    nonprice = {s for s in (a.sense or []) if s != '가격'}
    sixth = None
    if len(nonprice) >= 2 and pre20 is not None and abs(pre20) <= QUIET:
        sixth = 'chance' if a.dir == '+' else 'risk'
    row = {'id': f"P-{a.ed.replace('-', '')}-{len([r for r in rows if r['ed'] == a.ed]) + 1}", 'ed': a.ed,
           'made': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M'), 'cond': a.cond, 'target': a.target.upper(), 'dir': a.dir,
           'hz': a.hz, 'p': a.p, 'why': a.why, 'prep': prep, 'senses': a.sense or [], 'episodes': a.ep or [],
           'pre20': pre20, 'sixth': sixth, 'link': a.link, 'by': a.by, 'model': a.model, 'ver': 'predict-2026-12-20.1'}
    os.makedirs(D, exist_ok=True)
    with open(LEDGER, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
    print(json.dumps(row, ensure_ascii=False))


def cmd_score(a):
    rows = _rows()
    syms = {r['target'] for r in rows} | {p['t'] for r in rows for p in r.get('prep') or []}
    AN, cal, A = _px(syms, a.cache)
    out, done = [], 0
    for r in rows:
        i = _p0(cal, r['ed'])
        if i is None or i + r['hz'] >= len(cal):
            out.append({'id': r['id'], 'state': '열림'})
            continue
        def rel(s):
            x = A.get(s)
            if not x or x[i] is None or x[i + r['hz']] is None:
                return None
            return AN._lr(x[i + r['hz']], x[i]) - AN._lr(A['SPY'][i + r['hz']], A['SPY'][i])
        y = rel(r['target'])
        if y is None:
            out.append({'id': r['id'], 'state': '자료 없음'})
            continue
        hit = (y > 0) == (r['dir'] == '+')
        pv = [v for v in (rel(p['t']) for p in r.get('prep') or []) if v is not None]
        sgn = 1 if r['dir'] == '+' else -1
        out.append({'id': r['id'], 'state': '채점', 'rel': round(y, 4), 'hit': hit, 'brier': round((r['p'] - hit) ** 2, 4),
                    'prep_rel': round(sum(pv) / len(pv) * sgn, 4) if pv else None,
                    'pick_edge': round((sum(pv) / len(pv) - y) * sgn, 4) if pv else None, 'sixth': r.get('sixth'), 'model': r.get('model')})
        done += 1
    sc = [x for x in out if x['state'] == '채점']
    def summ(v):
        if not v:
            return None
        return {'n': len(v), 'hit': round(sum(x['hit'] for x in v) / len(v), 3), 'brier': round(sum(x['brier'] for x in v) / len(v), 4),
                'brier_coin': 0.25}
    res = {'asof': cal[-1], 'all': summ(sc), 'sixth': summ([x for x in sc if x.get('sixth')]),
           'rest': summ([x for x in sc if not x.get('sixth')]), 'open': len(out) - done, 'rows': out,
           'pick': (lambda v: {'n': len(v), 'mean_edge': round(sum(v) / len(v), 4), 'pos': round(sum(x > 0 for x in v) / len(v), 3)} if v else None)(
               [x['pick_edge'] for x in sc if x.get('pick_edge') is not None]),
           'note': '30건 전엔 참고. 세상 변화 = hit·brier(대상 ETF 방향), 기업 고르기 = pick(바구니 − 대상 ETF), 육감 꼬리표는 그림자 비교만. 판정 규칙 PREDICT.md 4절.'}
    os.makedirs(D, exist_ok=True)
    json.dump(res, open(os.path.join(D, 'score.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({k: res[k] for k in ('asof', 'all', 'pick', 'sixth', 'rest', 'open')}, ensure_ascii=False))


def cmd_list(a):
    for r in _rows():
        print(r['id'], r['ed'], r['target'], r['dir'], r['hz'], r['p'], r.get('sixth') or '', r['cond'][:60])


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd')
    q = sp.add_parser('add')
    for k in ('ed', 'cond', 'target', 'dir', 'why', 'by', 'model'):
        q.add_argument('--' + k, required=k not in ('model',))
    q.add_argument('--hz', type=int, default=20); q.add_argument('--p', type=float, required=True)
    q.add_argument('--prep', action='append'); q.add_argument('--sense', action='append'); q.add_argument('--ep', action='append')
    q.add_argument('--cache'); q.add_argument('--link', help='같은 판 기존 예측 id(P-brief-…)')
    s = sp.add_parser('score'); s.add_argument('--cache')
    l = sp.add_parser('list'); l.add_argument('--open', action='store_true')
    k = sp.add_parser('skip'); k.add_argument('--ed', required=True); k.add_argument('--why', required=True); k.add_argument('--by', default='편집장')
    a = ap.parse_args()
    {'add': cmd_add, 'score': cmd_score, 'list': cmd_list, 'skip': cmd_skip}.get(a.cmd, lambda _: ap.print_help())(a)
