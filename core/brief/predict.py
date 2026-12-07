#!/usr/bin/env python3
"""예측 줄 검사기 (계약 CONTRACT.md 7절, S2 1-4).

    python3 core/brief/predict.py check <파일.json|.jsonl> [--asof 2026-12-04] [--write] [--fetch]
    python3 core/brief/predict.py selftest

- 파일 안의 예측 줄을 모두 찾는다(front.preds·brief.preds·preds·목록·jsonl 한 줄씩).
- 형식: kind=predict, id, ed, area, check.series·op·value·by 필수. op는 > >= < <=, measure는 level|chg|rel(rel이면 vs).
  by는 ed보다 뒤. horizon 1d|1w|4w|13w(없으면 by로 짐작). confidence 0~1. area 'explore'만 check 없이 허용(주 2건은 사람이 셈).
- 풀: series(·vs)가 시세 풀·지표 장부·json에 있어야 한다(numfill과 같은 읽기). 없으면 거절.
- base: persist(지금 이미 참인가)·clim(지난 3년 같은 기한 창에서 참인 비율)·clim_n — 코드가 넣는다(--write면 파일에 씀).
끝 코드: 0 모두 통과, 1 거절 있음.
"""
import argparse, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numfill  # noqa: E402

AREAS = ('brief-front', 'brief', 'seokonomy', 'explore', 'standby')
OPS = {'>': lambda a, b: a > b, '>=': lambda a, b: a >= b, '<': lambda a, b: a < b, '<=': lambda a, b: a <= b}
MEASURES = ('level', 'chg', 'rel')
HORIZON_DAYS = {'1d': 1, '1w': 5, '4w': 20, '13w': 65}


def find_preds(doc):
    """(경로, 예측 dict) 목록."""
    out = []

    def walk(n, path):
        if isinstance(n, dict):
            if n.get('kind') == 'predict':
                out.append((path, n))
                return
            for k, v in n.items():
                if k in ('nums', 'checks'):
                    continue
                walk(v, path + (k,))
        elif isinstance(n, list):
            for i, v in enumerate(n):
                walk(v, path + (i,))
    walk(doc, ())
    return out


def _bdays(a, b):
    a, b = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    n, d = 0, a
    while d < b:
        d += dt.timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return n


def _chg(x0, x1, rate):
    if rate:
        return (x1 - x0) * 100.0
    return (x1 / x0 - 1) * 100.0 if x0 else 0.0


def base_of(c, rows, vs_rows, rate, vs_rate, h):
    """persist·clim·clim_n — 행이 모자라면 None 칸."""
    op, val, meas = OPS[c['op']], float(c['value']), c.get('measure', 'level')
    if not rows:
        return {'persist': None, 'clim': None, 'clim_n': 0}
    if meas == 'level':
        persist = op(rows[-1][1], val)
    else:
        persist = op(0.0, val)          # ref 시점엔 변화 0
    xs = [v for _, v in rows[-(756 + h):]]
    hits = n = 0
    if meas == 'rel':
        vmap = dict(vs_rows or [])
        pairs = [(d, v, vmap.get(d)) for d, v in rows[-(756 + h):] if vmap.get(d) is not None]
        for i in range(len(pairs) - h):
            a = _chg(pairs[i][1], pairs[i + h][1], rate) - _chg(pairs[i][2], pairs[i + h][2], vs_rate)
            n += 1
            hits += op(a, val)
    else:
        for i in range(len(xs) - h):
            a = xs[i + h] if meas == 'level' else _chg(xs[i], xs[i + h], rate)
            n += 1
            hits += op(a, val)
    return {'persist': bool(persist), 'clim': round(hits / n, 3) if n else None, 'clim_n': n}


def check_one(p, reader):
    """(통과, 문제 목록, base 또는 None)"""
    probs = []
    for k in ('id', 'ed', 'area', 'claim'):
        if not p.get(k):
            probs.append(f'{k} 없음')
    if p.get('area') and p['area'] not in AREAS:
        probs.append(f"area 모름({p['area']})")
    conf = p.get('confidence')
    if conf is not None and not (isinstance(conf, (int, float)) and 0 <= conf <= 1):
        probs.append('confidence는 0~1')
    c = p.get('check')
    if not c:
        if p.get('area') == 'explore':
            return (not probs), probs, None
        probs.append('check 없음(말로만 가릴 예측은 area explore로)')
        return False, probs, None
    for k in ('series', 'op', 'value', 'by'):
        if c.get(k) in (None, ''):
            probs.append(f'check.{k} 없음')
    if probs:
        return False, probs, None
    if c['op'] not in OPS:
        probs.append(f"op 모름({c['op']})")
    meas = c.get('measure', 'level')
    if meas not in MEASURES:
        probs.append(f'measure 모름({meas})')
    if meas == 'rel' and not c.get('vs'):
        probs.append('measure rel인데 vs 없음')
    try:
        float(c['value'])
    except (TypeError, ValueError):
        probs.append('value가 수가 아님')
    try:
        if dt.date.fromisoformat(c['by']) <= dt.date.fromisoformat(p['ed']):
            probs.append('by가 판 날짜보다 앞섬')
    except ValueError:
        probs.append('by·ed 날짜 모양')
    if p.get('horizon') and p['horizon'] not in HORIZON_DAYS:
        probs.append(f"horizon 모름({p['horizon']})")
    if probs:
        return False, probs, None
    sid, _, rate = numfill.resolve(c['series'])
    rows, note = reader.rows(sid)
    if not rows:
        probs.append(f'풀에 없는 계열({sid})')
    vs_rows, vs_rate = None, False
    if c.get('vs'):
        vsid, _, vs_rate = numfill.resolve(c['vs'])
        vs_rows, _ = reader.rows(vsid)
        if not vs_rows:
            probs.append(f'풀에 없는 비교 계열({vsid})')
    if probs:
        return False, probs, None
    h = HORIZON_DAYS.get(p.get('horizon')) or max(1, _bdays(c.get('ref') or reader.asof.isoformat(), c['by']))
    return True, [], base_of(c, rows, vs_rows, rate, vs_rate, h)


def check_doc(doc, asof, fetch=False):
    reader = numfill.Reader(asof, fetch=fetch)
    res = []
    for path, p in find_preds(doc):
        ok, probs, base = check_one(p, reader)
        if ok and base is not None:
            p['base'] = base
        res.append({'path': '.'.join(map(str, path)), 'id': p.get('id'), 'ok': ok, 'probs': probs, 'base': p.get('base')})
    return res


def selftest():
    rows = [(f'2026-{m:02d}-{d:02d}', 100.0 + i) for i, (m, d) in enumerate((m, d) for m in range(1, 13) for d in range(1, 29))]
    b = base_of({'op': '>', 'value': 0, 'measure': 'chg'}, rows, None, False, False, 5)
    assert b['clim'] == 1.0 and b['persist'] is False and b['clim_n'] > 0, b
    good = {'kind': 'predict', 'id': 'P-1', 'ed': '2026-12-08', 'area': 'brief', 'claim': 'x', 'confidence': 0.6,
            'check': {'series': 'px:ZZZ_NONE', 'op': '>', 'value': 0, 'by': '2026-12-15'}}
    ok, probs, _ = check_one(good, numfill.Reader('2026-12-04'))
    assert not ok and any('풀에 없는' in x for x in probs), probs
    bad = dict(good, check={'series': 'px:SPY', 'op': '=>', 'value': 'a', 'by': '2026-12-01', 'measure': 'rel'})
    ok, probs, _ = check_one(bad, numfill.Reader('2026-12-04'))
    assert not ok and len(probs) >= 3, probs
    ok, probs, _ = check_one({'kind': 'predict', 'id': 'P-2', 'ed': '2026-12-08', 'area': 'explore', 'claim': 'y'}, numfill.Reader('2026-12-04'))
    assert ok, probs
    assert len(find_preds({'front': {'preds': [good]}, 'brief': {'preds': [good, bad]}})) == 3
    print('predict.py selftest 통과')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['check', 'selftest'])
    ap.add_argument('path', nargs='?')
    ap.add_argument('--asof')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--fetch', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        return selftest()
    if a.path.endswith('.jsonl'):
        doc = [json.loads(x) for x in open(a.path, encoding='utf-8') if x.strip()]
    else:
        doc = json.load(open(a.path, encoding='utf-8'))
    asof = a.asof or (doc.get('asof') if isinstance(doc, dict) else None) or (dt.date.today() - dt.timedelta(days=1)).isoformat()
    res = check_doc(doc, asof, fetch=a.fetch or os.environ.get('NUMFILL_FETCH') == '1')
    for r in res:
        if r['ok']:
            b = r['base'] or {}
            print(f"통과 {r['id']}: persist={b.get('persist')} clim={b.get('clim')} n={b.get('clim_n')}")
        else:
            print(f"거절 {r['id']} ({r['path']}): {' / '.join(r['probs'])}")
    print(f"예측 {len(res)}줄, 거절 {sum(1 for r in res if not r['ok'])}")
    if a.write and isinstance(doc, dict):
        open(a.path, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    sys.exit(0 if all(r['ok'] for r in res) else 1)


if __name__ == '__main__':
    main()
