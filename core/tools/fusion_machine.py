#!/usr/bin/env python3
"""자동 채점기 + 결정판 성적표 (O-hq-점선면 항목 1·2·3·5, 2026-12-08 B 실행기).

fusion_score.py --machine 이 먼저 부른다(서버 fusion-score 23:40, 토큰 0).
  grade_machine(today)  outcomes.jsonl 예측 중 check에 series·op·value·by가 있고 by<오늘인 줄을
                        공동 풀(numfill.load_rows — CATALOG 읽는 법)에서 읽어 grade 줄을 '추가'(by: "machine").
                        풀에 by 값이 아직 없으면 기다리고, by+3일 넘게 없으면 pending(사유 '풀에 값 없음').
  기준선(항목 2)        예측 줄에 base가 없어도 여기서 계산: persist(어제와 같음 — 기준일 그대로면 참인가)·
                        clim(지난 3년 같은 길이 구간에서 참인 비율, predict.base_of). 풀 이력이 모자라면 clim 0.5(src 'flat') —
                        grade 줄의 base는 비지 않는다.
  claim_key(항목 3)     series|measure|vs|op|value|by — 같은 주장은 한 번만 센다(먼저 낸 줄). measure·vs를 더한 까닭: 같은 종목이라도
                        '시장 대비'와 '그냥 등락'은 다른 주장.
  유효 n                같은 thread + 같은 기한 주(ISO 주)를 한 묶음으로 — 묶음 평균을 한 건으로.
  scorecard(항목 5)     core/fusion/scorecard.json — 자리(area)·축(thread)·seat·기간(horizon)별 n·유효 n·적중·brier·brier_clim·skill·
                        보정 구간(0.5/0.6/0.7). 유효 30건·13주 전에는 '참고': true. 끄는 규칙은 표시만(실제 내림은 전략실 판정).

    python3 core/tools/fusion_machine.py selftest
    python3 core/tools/fusion_machine.py verify --by 2026-12-11   # 그 기한 예측이 모두 채점됐나(끝 코드 0/1)
"""
import datetime as dt
import json
import math
import os
import sys

HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
F = os.path.join(HUB, 'core', 'fusion')
sys.path.insert(0, os.path.join(HUB, 'core', 'brief', 'tools'))
import numfill  # noqa: E402
import predict  # noqa: E402

WAIT_DAYS = 3        # by 뒤 3일 넘게 풀에 값이 없으면 pending
REF_N, REF_WEEKS = 30, 13
OFF_WEEKS = 26
BINS = ((0.5, 0.6), (0.6, 0.7), (0.7, 1.01))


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


def machine_ok(p):
    c = p.get('check') or {}
    return p.get('kind') == 'predict' and all(c.get(k) not in (None, '') for k in ('series', 'op', 'value', 'by'))


def claim_key(p):
    c = p.get('check') or {}
    return '|'.join(str(c.get(k, '')) for k in ('series', 'measure', 'vs', 'op', 'value', 'by'))


def _idx(rows, d):
    """d 이하 마지막 줄 번호(없으면 None)"""
    i = None
    for k, (dd, _) in enumerate(rows):
        if dd <= d:
            i = k
        else:
            break
    return i


def baseline(p):
    """→ {persist, clim, clim_n?, src}. 비지 않는다(항목 2)."""
    c = p['check']
    asof = str(c.get('ref') or (dt.date.fromisoformat(str(p.get('ed'))[:10]) - dt.timedelta(days=1)).isoformat())
    b = None
    try:
        b = predict.base_of(p, asof)
    except Exception:  # noqa: BLE001
        b = None
    b = dict(b or {})
    if 'persist' not in b and c.get('measure', 'level') in ('chg', 'rel'):
        b['persist'] = bool(predict._holds(c['op'], 0.0, float(c['value'])))  # 기준일 그대로면 변화 0
    if 'clim' in b:
        b['src'] = 'pool'
    else:
        b['clim'], b['src'] = 0.5, 'flat'
    return b


def measure_at(p, upto):
    """by 날짜의 측정값 → (x, data_date) 또는 (None, 사유)"""
    c = p['check']
    by = str(c['by'])[:10]
    rows, _, _ = numfill.load_rows(c['series'], upto)
    if not rows or rows[-1][0] < by:
        return None, 'no-data'
    i1 = _idx(rows, by)
    m = c.get('measure', 'level')
    if m == 'level':
        return rows[i1][1], rows[i1][0]
    i0 = _idx(rows, str(c['ref'])[:10])
    if i0 is None:
        return None, 'no-ref'
    vs = []
    if m == 'rel':
        vs, _, _ = numfill.load_rows(c['vs'], upto)
        if not vs or vs[-1][0] < by:
            return None, 'no-data'
    x = predict._measure(c, rows, vs, i0, i1)
    if x is None:
        return None, 'no-vs-date'
    return x, rows[i1][0]


def grade_machine(today, rows=None, out_path=None, write=True):
    """→ (새 grade 줄들, 기다림 pending 줄들)"""
    out_path = out_path or os.path.join(F, 'outcomes.jsonl')
    rows = rows if rows is not None else lines(out_path)
    preds = [r for r in rows if r.get('kind') == 'predict' and r.get('id')]
    graded = {r.get('ref') for r in rows if r.get('kind') == 'grade'}
    seen_keys = {}
    for r in rows:
        if r.get('kind') == 'grade' and r.get('claim_key'):
            seen_keys[r['claim_key']] = r.get('ref')
    new, wait = [], []
    for p in preds:
        if p['id'] in graded or not machine_ok(p) or str(p.get('area', '')).startswith(('rehearsal:', 'standby')):
            continue
        c = p['check']
        by = str(c['by'])[:10]
        if by >= today:
            continue
        ck = claim_key(p)
        try:
            x, dd = measure_at(p, today)
        except Exception as e:  # noqa: BLE001
            x, dd = None, f'err:{type(e).__name__}'
        if x is None:
            late = (dt.date.fromisoformat(today) - dt.date.fromisoformat(by)).days > WAIT_DAYS
            if late:
                wait.append({'id': p['id'], 'why': f'풀에 값 없음({dd}) — {c["series"]} {by}', 'series': c['series'], 'by': by})
            continue
        hit = 1 if predict._holds(c['op'], x, float(c['value'])) else 0
        b = baseline(p)
        conf = p.get('confidence')
        g = {'kind': 'grade', 'ref': p['id'], 'at': today, 'score': hit, 'by': 'machine',
             'why': f'{c["series"]} {c.get("measure", "level")} {c["op"]} {c["value"]}: {round(x, 4)} ({dd})',
             'x': round(x, 6), 'data_date': dd, 'claim_key': ck,
             'base': {k: b[k] for k in ('persist', 'clim', 'clim_n', 'src') if k in b},
             'brier_clim': round((b['clim'] - hit) ** 2, 4), 'persist_hit': int(bool(b.get('persist')) == bool(hit))}
        if isinstance(conf, (int, float)):
            g['brier'] = round((float(conf) - hit) ** 2, 4)
        if ck in seen_keys:
            g['dup_of'] = seen_keys[ck]  # 같은 주장 — 성적표에서 한 번만
        else:
            seen_keys[ck] = p['id']
        new.append(g)
    if write and new:
        with open(out_path, 'a', encoding='utf-8') as fh:
            for g in new:
                fh.write(json.dumps(g, ensure_ascii=False) + '\n')
    return new, wait


# ── 성적표 ──
def _week(d):
    y, w, _ = dt.date.fromisoformat(d[:10]).isocalendar()
    return f'{y}-W{w:02d}'


def _cell(items):
    """items: [{hit, conf?, brier?, brier_clim, persist_hit, cluster, week}] → 통계"""
    n = len(items)
    if not n:
        return {'n': 0, 'n_eff': 0, '참고': True}
    cl = {}
    for it in items:
        cl.setdefault(it['cluster'], []).append(it)
    weeks = sorted({it['week'] for it in items})
    span = 0
    if weeks:
        a = dt.date.fromisocalendar(int(weeks[0][:4]), int(weeks[0][6:]), 1)
        z = dt.date.fromisocalendar(int(weeks[-1][:4]), int(weeks[-1][6:]), 1)
        span = (z - a).days // 7 + 1
    out = {'n': n, 'n_eff': len(cl), 'weeks': span,
           'hit': round(sum(it['hit'] for it in items) / n, 3),
           'persist_hit': round(sum(it['persist_hit'] for it in items) / n, 3)}
    bs = [it for it in items if it.get('brier') is not None]
    if bs:
        br = sum(it['brier'] for it in bs) / len(bs)
        bc = sum(it['brier_clim'] for it in bs) / len(bs)
        out['brier'], out['brier_clim'] = round(br, 4), round(bc, 4)
        out['skill'] = round(1 - br / bc, 3) if bc > 0 else None
        # 묶음별 skill 차이(brier_clim − brier)의 표준오차 — 끄는 규칙 표시용
        diffs = []
        for v in cl.values():
            vb = [it for it in v if it.get('brier') is not None]
            if vb:
                diffs.append(sum(it['brier_clim'] - it['brier'] for it in vb) / len(vb))
        if len(diffs) >= 2:
            m = sum(diffs) / len(diffs)
            sd = math.sqrt(sum((d - m) ** 2 for d in diffs) / (len(diffs) - 1))
            se = sd / math.sqrt(len(diffs))
            out['edge'], out['se'] = round(m, 4), round(se, 4)
            flag = None
            if se > 0:
                if m < -2 * se and span >= OFF_WEEKS:
                    flag = '끔 후보(26주·−2σ)'
                elif m < -se:
                    flag = '내림 후보(−1σ)'
                elif m > 2 * se:
                    flag = '올림 후보(+2σ)'
            out['rule'] = flag  # 표시만 — 실제 내림·끔은 전략실 판정
        cal = []
        for lo, hi in BINS:
            v = [it for it in bs if lo <= it['conf'] < hi]
            if v:
                cal.append({'bin': f'{lo:.1f}~{min(hi, 1):.1f}', 'n': len(v), 'conf': round(sum(it['conf'] for it in v) / len(v), 3),
                            'hit': round(sum(it['hit'] for it in v) / len(v), 3)})
        out['calib'] = cal
    out['참고'] = len(cl) < REF_N or span < REF_WEEKS
    return out


def scorecard(today, rows=None, picker=None):
    rows = rows if rows is not None else lines(os.path.join(F, 'outcomes.jsonl'))
    preds = {r['id']: r for r in rows if r.get('kind') == 'predict' and r.get('id')}
    items = []
    seen = set()
    for g in rows:
        if g.get('kind') != 'grade' or g.get('ref') not in preds or g.get('dup_of'):
            continue
        if g['ref'] in seen:
            continue
        seen.add(g['ref'])
        p = preds[g['ref']]
        c = p.get('check') or {}
        by = str(c.get('by') or c.get('when') or g.get('at'))[:10]
        conf = p.get('confidence')
        hit = float(g.get('score', 0))
        it = {'hit': hit, 'area': str(p.get('area') or p.get('subject') or '?'), 'seat': p.get('seat') or '-',
              'axis': p.get('thread') or p.get('axis') or '-', 'horizon': p.get('horizon') or '-', 'week': _week(by),
              'persist_hit': g.get('persist_hit', 0), 'brier_clim': g.get('brier_clim', (0.5 - hit) ** 2)}
        it['cluster'] = f'{it["axis"]}|{it["week"]}' if it['axis'] != '-' else f'{p["id"]}'
        if isinstance(conf, (int, float)):
            it['conf'] = float(conf)
            it['brier'] = g.get('brier', round((float(conf) - hit) ** 2, 4))
        items.append(it)

    def place(a):
        a = a.split(':')[-1]
        return {'brief-front': '브리프', 'brief': '브리프', 'seokonomy': '석코노미', 'paper': '브리프(옛 Paper)', 'bridge': '브리프(옛 Bridge)',
                'picker': 'Picker', 'cond': '조건판', 'logic': '논리 카드'}.get(a, a)

    def group(key):
        d = {}
        for it in items:
            d.setdefault(key(it), []).append(it)
        return {k: _cell(v) for k, v in sorted(d.items())}

    out = {'about': '결정판 성적표(O-hq-점선면 5) — 유효 30건·13주 전은 참고. rule은 표시만, 내림·끔은 전략실 판정',
           'updated': today, 'all': _cell(items),
           'place': group(lambda it: place(it['area'])), 'axis': group(lambda it: it['axis']),
           'seat': group(lambda it: it['seat']), 'horizon': group(lambda it: it['horizon'])}
    for k in ('조건판', '논리 카드'):
        out['place'].setdefault(k, {'n': 0, 'n_eff': 0, '참고': True, 'note': '아직 채점할 줄 없음'})
    if picker:
        out['place']['Picker'] = picker
    return out


def picker_cell(gr):
    """Picker — 같은 종목군 동일가중 대비 우위 edge5(%p)를 쓴다(항목 4, 적중률 sell_hit 대신)."""
    m = ((gr.get('by_src') or {}).get('최근13주') or {}).get('모델') or {}
    if m.get('edge5') is None or not m.get('n5'):
        return None
    return {'n': int(m['n5']), 'edge5': m['edge5'], 'avg_ex5': m.get('avg_ex5'), 'hit5': m.get('hit5'),
            '참고': True, 'note': 'chart/db/grades.json 최근13주 모델 — 5일 뒤 같은 종목군 동일가중 대비(%p)'}


def edge_to_hit(edge5):
    """trust 입력: edge5 %p → 0~1(±2%p에서 끝, 0이면 0.5)"""
    return max(0.0, min(1.0, 0.5 + float(edge5) / 4.0))


def verify(by, rows=None):
    rows = rows if rows is not None else lines(os.path.join(F, 'outcomes.jsonl'))
    graded = {r.get('ref') for r in rows if r.get('kind') == 'grade'}
    due = [r for r in rows if machine_ok(r) and str(r['check']['by'])[:10] == by and not str(r.get('area', '')).startswith(('rehearsal:', 'standby'))]
    miss = [r['id'] for r in due if r['id'] not in graded]
    return len(due), miss


def selftest():
    import tempfile
    import prices
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, 'prices', 'bars'))

    def bars(sym, f):
        d, rs, i = dt.date(2023, 6, 1), [], 0
        while d <= dt.date(2026, 12, 12):
            if d.weekday() < 5:
                i += 1
                v = f(i)
                rs.append({'date': d.isoformat(), 'open': None, 'high': None, 'low': None, 'close': v, 'adjclose': v, 'volume': 1, 'div': 0, 'split': 0})
            d += dt.timedelta(days=1)
        prices.write_bars(os.path.join(tmp, 'prices', 'bars', sym + '.csv'), rs)
    bars('MU', lambda i: 100.0 + i)          # 오르기만
    bars('SMH', lambda i: 100.0 + 0.5 * i)   # 더 천천히
    numfill.use_fixture(tmp)
    P = lambda n, **c: {'kind': 'predict', 'id': f'P-brief-2026-12-08-{n}', 'ed': '2026-12-08', 'area': 'brief-front', 'seat': '축-semi',
                        'thread': 'memory-cycle', 'horizon': '1w', 'confidence': 0.6,
                        'check': dict({'series': 'px:MU', 'by': '2026-12-11', 'ref': '2026-12-07'}, **c)}
    rows = [P(1, op='<=', value=0, measure='rel', vs='px:SMH'),       # MU가 SMH보다 잘함 → 틀림
            P(2, op='>', value=0, measure='chg'),                       # 오름 → 맞음
            P(3, op='>', value=0, measure='chg'),                       # 같은 주장 → dup
            P(4, op='>', value=0, measure='chg', by='2026-12-20'),      # 기한 전
            P(5, op='>=', value=10, measure='level', series='px:NOPE'),  # 풀에 없음 → 3일 뒤 pending
            {'kind': 'predict', 'id': 'P-paper-2026-12-03-1', 'check': {'what': '말', 'when': '2026-12-03'}}]
    rows[4]['check']['by'] = '2026-12-02'
    new, wait = grade_machine('2026-12-12', rows=rows, write=False)
    got = {g['ref']: g for g in new}
    assert set(got) == {'P-brief-2026-12-08-1', 'P-brief-2026-12-08-2', 'P-brief-2026-12-08-3'}, got.keys()
    assert got['P-brief-2026-12-08-1']['score'] == 0 and got['P-brief-2026-12-08-2']['score'] == 1
    assert got['P-brief-2026-12-08-3'].get('dup_of') == 'P-brief-2026-12-08-2'
    assert all(g['base'].get('clim') is not None and 'persist' in g['base'] for g in new)
    assert got['P-brief-2026-12-08-2']['base']['clim'] == 1.0 and abs(got['P-brief-2026-12-08-2']['brier'] - 0.16) < 1e-9
    assert [w['id'] for w in wait] == ['P-brief-2026-12-08-5'], wait
    sc = scorecard('2026-12-12', rows=rows + new)
    assert sc['all']['n'] == 2 and sc['all']['n_eff'] == 1 and sc['all']['참고'] is True, sc['all']
    assert sc['place']['브리프']['n'] == 2 and '조건판' in sc['place']
    n, miss = verify('2026-12-11', rows=rows + new)
    assert n == 3 and miss == [], (n, miss)
    assert edge_to_hit(-0.011) < 0.5 and edge_to_hit(5) == 1.0
    print('fusion_machine selftest 통과')


if __name__ == '__main__':
    if sys.argv[1:2] == ['selftest']:
        selftest()
    elif sys.argv[1:2] == ['verify']:
        by = sys.argv[sys.argv.index('--by') + 1]
        n, miss = verify(by)
        print(f'기한 {by}: 예측 {n} · 미채점 {len(miss)} {" ".join(miss)}')
        sys.exit(1 if miss or not n else 0)
    elif sys.argv[1:2] == ['letter']:   # verify 실패 때 서버가 부름 → hq 편지
        by = sys.argv[sys.argv.index('--by') + 1]
        n, miss = verify(by)
        now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
        wait = {w['id']: w['why'] for w in json.load(open(os.path.join(F, 'pending.json'), encoding='utf-8')).get('pending', []) if isinstance(w, dict) and w.get('kind') == 'machine-wait'} if os.path.exists(os.path.join(F, 'pending.json')) else {}
        body = '\n'.join(f'- {m}: {wait.get(m, "까닭 모름(fusion-score 로그 확인)")}' for m in miss) or '- 그 기한 예측 0줄'
        path = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', now.strftime('%Y%m%d-%H%M') + '-fusion-채점빠짐.md')
        open(path, 'w', encoding='utf-8').write(
            f'# 점선면 — {by} 기한 예측 자동 채점 빠짐 {len(miss)}/{n}\n\n- 보낸 곳: 서버(fusion-verify)\n- 받는 곳: hq\n- 급함: 즉시\n- 종류: 결과\n'
            f'- 할 일: 빠진 줄의 계열이 풀에 있는지(feed-macro·시세 풀) 보고 fusion-score를 다시 돌리거나, 풀에 없는 계열이면 사람 grade 줄로 채점\n\n{body}\n')
        print(path)
    else:
        print(__doc__)
