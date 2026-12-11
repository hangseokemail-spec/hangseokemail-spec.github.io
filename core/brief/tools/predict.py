#!/usr/bin/env python3
"""석스 브리프 예측 줄 검사 (CONTRACT 7절 · S2 1-4, 2026-12-07 B 공정).

12/8은 '형식 + 풀에 있는 계열인가'만 본다. base(persist·clim)는 시세 풀에 이력이 있으면 덧붙이고, 없으면 비워 둔다(선택 칸).
채점(grade_machine)과 기준선(base — persist·clim, 비지 않음)은 core/tools/fusion_machine.py(fusion-score --machine, 23:40)가 맡는다(O-hq-점선면 1·2, 12/8). lock --pre는 base_of로 거절 규칙만 본다.

    python3 core/brief/tools/predict.py check <파일.json|jsonl> [--ed 2026-12-08] [--asof 2026-12-04] [--fixture /tmp/pool]
        파일은 예측 줄 배열, 한 줄씩 jsonl, 또는 판(front/brief의 preds를 모두 꺼냄). 끝 코드 0 통과·1 실패.
    python3 core/brief/tools/predict.py selftest

    import predict; ok, errs, line = predict.check_line(line, ed='2026-12-08', asof='2026-12-04')
    import predict; errs = predict.check(line)        # lock.py용 짧은 이름(오류 목록)
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numfill  # noqa: E402

HUB = numfill.HUB
REQ = ('id', 'ed', 'area', 'seat', 'claim', 'horizon', 'confidence', 'check')
AREAS = ('brief-front', 'brief', 'seokonomy', 'explore', 'standby')
HORIZONS = {'1d': 1, '1w': 5, '4w': 20, '8w': 40, '13w': 65}   # 앞보기 기본 2개월(8w), 최대 3개월(13w) — final.md 10절
MAX_AHEAD_D = 92   # check.by는 판 날짜에서 3개월(92일) 안 — 넘는 새 예측은 거절(석스님 12/9 17:09)
OPS = ('>=', '<=', '>', '<', '==')
MEASURES = ('level', 'chg', 'rel')
ID_RE = re.compile(r'^P-(brief|seokonomy|explore|standby)-\d{4}-\d{2}-\d{2}-\d+$')
WORDS_ONLY_WEEK = 2  # 말로만 가릴 예측은 주 2건(S2 1-4) — series 없는 줄은 여기서 거절, 주 2건 몫은 RUN 지시로


def _universe():
    """서버 밖에서 풀 종목 목록 어림: consumers.json static + 허브 universe 파일 + series_map px."""
    u = set()
    try:
        c = json.load(open(os.path.join(HUB, 'core', 'data', 'consumers.json'), encoding='utf-8'))['consumers']
        for v in c.values():
            for s in v.get('universe', []):
                if 'static' in s:
                    u |= set(s['static'])
    except (OSError, ValueError, KeyError):
        pass
    for path, key, fld in (('chart/db/universe.json', 'list', 't'), ('stock/data/universe.json', 'items', 'y')):
        try:
            u |= {x[fld] for x in json.load(open(os.path.join(HUB, path), encoding='utf-8'))[key]}
        except (OSError, ValueError, KeyError, TypeError):
            pass
    u |= set(numfill.smap().get('px') or [])
    return u


_U = None


def in_pool(series):
    """→ (있나, 어떻게 봤나)"""
    global _U
    src, _, rest = series.partition(':')
    if src == 'px':
        import prices
        p = prices.pool_dir()
        if p:
            return os.path.exists(os.path.join(p, 'bars', prices.fname(rest) + '.csv')), 'pool'
        _U = _U if _U is not None else _universe()
        return rest in _U, 'universe'
    if src in ('fred',) or series in numfill.registry():
        if src in (numfill.smap().get('private_src') or []):
            return False, 'private'
        return True, 'registry'
    if src in ('ecos', 'json'):
        sp = numfill.spec_of(series)
        rows, _, _ = numfill.load_rows(sp['series'], '9999-12-31') if sp else ([], {}, None)
        return bool(rows), 'hub'
    return False, 'unknown'


def _px_rows(series, upto):
    sp = numfill.spec_of(series)
    if not sp:
        return []
    rows, _, _ = numfill.load_rows(sp['series'], upto)
    return rows


def _holds(op, x, value):
    return {'>=': x >= value, '<=': x <= value, '>': x > value, '<': x < value, '==': abs(x - value) < 1e-9}[op]


def _measure(chk, rows, vs_rows, i0, i1):
    a0, a1 = rows[i0][1], rows[i1][1]
    if chk.get('measure', 'level') == 'level':
        return a1
    r = (a1 / a0 - 1) * 100 if a0 else 0
    if chk.get('measure') == 'chg':
        return r
    vm = {d: v for d, v in vs_rows}
    d0, d1 = rows[i0][0], rows[i1][0]
    if d0 not in vm or d1 not in vm or not vm[d0]:
        return None
    return r - (vm[d1] / vm[d0] - 1) * 100


def base_of(line, asof):
    """persist(지금 이미 참인가) · clim(지난 3년 같은 길이 구간에서 참인 비율). 풀에 이력이 없으면 None."""
    chk = line['check']
    rows = _px_rows(chk['series'], asof)
    if len(rows) < 30:
        return None
    vs_rows = _px_rows(chk['vs'], asof) if chk.get('measure') == 'rel' and chk.get('vs') else []
    n = HORIZONS.get(line.get('horizon'), 5)
    dates = [d for d, _ in rows]
    ref = chk.get('ref') or asof
    i_ref = max([i for i, d in enumerate(dates) if d <= ref] or [len(rows) - 1])
    out = {}
    now = _measure(chk, rows, vs_rows, i_ref, len(rows) - 1)
    if now is not None:
        out['persist'] = bool(_holds(chk['op'], now, float(chk['value'])))
    hit = tot = 0
    start = max(0, len(rows) - 756 - n)
    for i in range(start, len(rows) - n):
        x = _measure(chk, rows, vs_rows, i, i + n)
        if x is None:
            continue
        tot += 1
        hit += _holds(chk['op'], x, float(chk['value']))
    if tot >= 60:
        out['clim'] = round(hit / tot, 2)
        out['clim_n'] = tot
    return out or None


def check_line(line, ed=None, asof=None, rehearsal=None, with_base=True):
    """→ (ok, errors[str], line(+base)). 형식·풀 존재만 막고, base는 덧붙이기."""
    errs = []
    if not isinstance(line, dict):
        return False, ['예측 줄이 객체가 아님'], line
    line = dict(line)
    line.setdefault('kind', 'predict')
    if line['kind'] != 'predict':
        errs.append('kind는 predict')
    for k in REQ:
        if line.get(k) in (None, '', {}):
            errs.append(f'{k} 비었음')
    pid = str(line.get('id') or '')
    if pid and not ID_RE.match(pid):
        errs.append(f'id 모양 P-brief-YYYY-MM-DD-N: {pid}')
    if ed and line.get('ed') and line['ed'] != ed:
        errs.append(f'ed가 판 날짜와 다름: {line["ed"]}≠{ed}')
    area = str(line.get('area') or '')
    is_reh = area.startswith('rehearsal:')
    if area and area.split(':')[-1] not in AREAS:
        errs.append(f'area 모름: {area}')
    if rehearsal is True and not is_reh:
        errs.append('시험 모드 예측은 area 앞에 rehearsal:')
    if rehearsal is False and is_reh:
        errs.append('실전 판에 rehearsal: 예측')
    if line.get('horizon') and line['horizon'] not in HORIZONS:
        errs.append(f'horizon은 {tuple(HORIZONS)}')
    c = line.get('confidence')
    if c is not None and not (isinstance(c, (int, float)) and 0 <= c <= 1):
        errs.append('confidence는 0~1 숫자')
    if line.get('claim') and numfill.TOK_RE.search(str(line['claim'])):
        errs.append('claim에 숫자 토큰 금지(말로, 숫자는 check에)')
    chk = line.get('check') or {}
    if isinstance(chk, dict) and chk:
        for k in ('series', 'op', 'value', 'by'):
            if chk.get(k) in (None, ''):
                errs.append(f'check.{k} 비었음')
        if chk.get('op') and chk['op'] not in OPS:
            errs.append(f'check.op는 {OPS}')
        if chk.get('value') not in (None, '') and not isinstance(chk.get('value'), (int, float)):
            errs.append('check.value는 숫자')
        m = chk.get('measure', 'level')
        if m not in MEASURES:
            errs.append(f'check.measure는 {MEASURES}')
        if m in ('chg', 'rel') and not chk.get('ref'):
            errs.append('chg·rel은 check.ref(기준일) 필요')
        if m == 'rel' and not chk.get('vs'):
            errs.append('rel은 check.vs(비교 계열) 필요')
        try:
            by = dt.date.fromisoformat(str(chk.get('by')))
            if line.get('ed') and by <= dt.date.fromisoformat(line['ed'][:10]):
                errs.append('check.by가 판 날짜보다 뒤여야 함')
            if line.get('ed') and (by - dt.date.fromisoformat(line['ed'][:10])).days > MAX_AHEAD_D:
                errs.append(f'check.by가 판 날짜에서 3개월({MAX_AHEAD_D}일) 넘음 — 앞보기는 최대 3개월, 보통 2개월')
            if chk.get('ref') and dt.date.fromisoformat(str(chk['ref'])) >= by:
                errs.append('check.ref가 by보다 앞이어야 함')
        except (TypeError, ValueError):
            errs.append('check.by·ref는 YYYY-MM-DD')
        for key in ('series', 'vs'):
            sname = chk.get(key)
            if not sname:
                continue
            sp = numfill.spec_of(sname)
            if not sp:
                errs.append(f'check.{key} 모르는 계열: {sname}')
                continue
            ok, how = in_pool(sp['series'])
            if not ok:
                errs.append(f'check.{key} 풀에 없음({how}): {sname}')
            elif key == 'series':
                chk['series'] = sp['series']  # 별칭은 원천 이름으로 적어 둠(채점이 같은 이름으로 읽게)
            else:
                chk['vs'] = sp['series']
        line['check'] = chk
    if not errs and with_base and asof and str(chk.get('series', '')).startswith('px:'):
        try:
            b = base_of(line, asof)
            if b:
                line['base'] = b
        except Exception:
            pass
    return not errs, errs, line


def check(line, ed=None, asof=None, rehearsal=None):
    """lock.py(C)가 부르는 짧은 이름 — 오류 목록(빈 목록이면 통과). base는 붙이지 않음."""
    ok, errs, _ = check_line(line, ed=ed, asof=asof, rehearsal=rehearsal, with_base=False)
    return errs


def lines_of(doc):
    """판·대기판·배열·jsonl에서 예측 줄 꺼내기 → [(경로, 줄)]"""
    if isinstance(doc, list):
        return [(f'[{i}]', x) for i, x in enumerate(doc)]
    out = []
    for part in ('front', 'brief'):
        d = doc.get(part) if isinstance(doc.get(part), dict) else (doc if part == 'front' and 'hot' in doc else doc if part == 'brief' and 'regime' in doc else None)
        if d:
            out += [(f'{part}.preds[{i}]', x) for i, x in enumerate(d.get('preds') or [])]
    if isinstance(doc.get('next'), dict):  # 석코노미 대기판 next.preds — 예전엔 0줄로 헛통과(12/11 B 시험 편지 1)
        out += [(f'next.preds[{i}]', x) for i, x in enumerate(doc['next'].get('preds') or [])]
    if not out and isinstance(doc.get('preds'), list):  # 맨 위 {"preds":[…]} 모양 — 예전엔 0줄로 헛통과(12/8 제1호 의장 편지)
        out += [(f'preds[{i}]', x) for i, x in enumerate(doc['preds'])]
    if doc.get('kind') == 'predict':
        out.append(('', doc))
    if isinstance(doc.get('pred'), dict):  # 기자 원고 hot-N.json의 예측 한 줄
        out.append(('pred', doc['pred']))
    return out


def check_doc(doc, ed=None, asof=None, rehearsal=None):
    """→ {ok, n, bad:[{path,id,errs}], lines:[고친 줄]}"""
    bad, fixed = [], []
    for path, ln in lines_of(doc):
        ok, errs, l2 = check_line(ln, ed, asof, rehearsal)
        fixed.append(l2)
        if not ok:
            bad.append({'path': path, 'id': (ln or {}).get('id') if isinstance(ln, dict) else None, 'errs': errs})
    return {'ok': not bad, 'n': len(fixed), 'bad': bad, 'lines': fixed}


def selftest():
    good = {'kind': 'predict', 'id': 'P-brief-2026-12-08-1', 'ed': '2026-12-08', 'area': 'brief-front', 'seat': '편집장', 'claim': '반도체가 시장보다 낫다',
            'axis': 'semi', 'thread': 'memory-cycle', 'horizon': '1w', 'confidence': 0.58,
            'check': {'series': 'sox', 'op': '>=', 'value': 0, 'by': '2026-12-11', 'measure': 'rel', 'ref': '2026-12-04', 'vs': 'px:^GSPC'}}
    ok, errs, l2 = check_line(good, ed='2026-12-08', with_base=False)
    assert ok, errs
    assert l2['check']['series'] == 'px:^SOX' and check(good) == []
    bad = dict(good, id='P-x', confidence=1.5, check={'series': 'px:NOPE_ZZ', 'op': '=>', 'value': '0', 'by': '2026-12-01', 'measure': 'rel'})
    ok, errs, _ = check_line(bad, ed='2026-12-08', with_base=False)
    assert not ok and len(errs) >= 6, errs
    ok, errs, _ = check_line(dict(good, check=dict(good['check'], series='dram:128gb_tlc')), with_base=False)
    assert not ok and any('풀에 없음' in e for e in errs), errs
    ok, errs, _ = check_line(dict(good, area='rehearsal:brief-front'), rehearsal=False, with_base=False)
    assert not ok
    ok, errs, _ = check_line(dict(good, check=dict(good['check'], by='2027-04-01')), ed='2026-12-08', with_base=False)
    assert not ok and any('3개월' in e for e in errs), errs          # 기한 3개월 넘는 새 예측 거절
    # base: 오르기만 하는 가짜 계열이면 chg>0은 persist·clim 1
    import tempfile
    import prices
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, 'prices', 'bars'))
    d, rows, i = dt.date(2024, 1, 1), [], 0
    while d <= dt.date(2026, 12, 4):
        if d.weekday() < 5:
            i += 1
            rows.append({'date': d.isoformat(), 'open': None, 'high': None, 'low': None, 'close': 100.0 + i, 'adjclose': 100.0 + i, 'volume': 1, 'div': 0, 'split': 0})
        d += dt.timedelta(days=1)
    prices.write_bars(os.path.join(tmp, 'prices', 'bars', 'MU.csv'), rows)
    numfill.use_fixture(tmp)
    ln = dict(good, check={'series': 'px:MU', 'op': '>', 'value': 0, 'by': '2026-12-11', 'measure': 'chg', 'ref': '2026-12-01'})
    ok, errs, l3 = check_line(ln, ed='2026-12-08', asof='2026-12-04')
    assert ok and l3['base']['persist'] is True and l3['base']['clim'] == 1.0, (errs, l3.get('base'))
    print('predict selftest 통과')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('check'); c.add_argument('file'); c.add_argument('--ed'); c.add_argument('--asof'); c.add_argument('--fixture')
    c.add_argument('--rehearsal', action='store_true'); c.add_argument('--out')
    sub.add_parser('selftest')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        return selftest()
    if a.fixture:
        numfill.use_fixture(a.fixture)
    txt = open(a.file, encoding='utf-8').read()
    try:
        doc = json.loads(txt)
    except ValueError:
        doc = [json.loads(x) for x in txt.splitlines() if x.strip()]
    r = check_doc(doc, a.ed, a.asof, True if a.rehearsal else None)
    if a.out:
        open(a.out, 'w', encoding='utf-8').write(json.dumps(r['lines'], ensure_ascii=False, indent=1) + '\n')
    for b in r['bad']:
        print(f'실패 {b["path"]} {b["id"]}: ' + ' / '.join(b['errs']))
    print(f'예측 {r["n"]}줄 · 실패 {len(r["bad"])}', file=sys.stderr)
    sys.exit(0 if r['ok'] else 1)


if __name__ == '__main__':
    main()
