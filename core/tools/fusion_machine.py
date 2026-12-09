#!/usr/bin/env python3
"""자동 채점기 + 결정판 성적표 (O-hq-점선면 항목 1·2·3·5, 2026-12-08 B 실행기 · 12/9 동료 검토 반영 1·2·6).

fusion_score.py --machine 이 먼저 부른다(서버 fusion-score 23:40, 토큰 0).
  grade_machine(today)  outcomes.jsonl 예측 중 기한이 지난 줄을 공동 풀(numfill.load_rows — CATALOG 읽는 법)에서 읽어 grade 줄을
                        '추가'(by: "machine"). 판정 조건은 ① 잠금 장부 core/fusion/locks.jsonl(같은 예측의 첫 줄만 — 처음 낸 조건으로 채점)
                        ② 없으면 예측 줄 check의 series·op·value·by. 둘 다 없으면 '판정 불가(말로 된 조건 — 사람 채점)'.
  상태(12/9 GPT 1·2)    기한 지난 예측은 모두 다섯 가운데 하나: 채점 완료 · 발표 대기(값이 아직 안 나옴) · 발표 지연(기한+3일 넘게 안 나옴) ·
                        자료 오류(계열이 풀에 아예 없거나 읽다 깨짐) · 판정 불가(조건이 빠짐 — 잠금 장부에 사유). 성적표 status 칸에 모두 보임.
  잠금 장부             {"kind":"lock","ref","at","period":{"from","to"},"window":"end|all","join":"all|any","conds":[{series,measure,op,value,ref?,vs?}],
                        "source","baseline","state","undecidable":[사유]}. window all = 기간 안 모든 날 참(‘까지 넘지 않는다’).
                        cond에 "undecidable":"사유"가 있으면 그 조건은 모름 — 다른 조건이 거짓이면 전체 거짓, 아니면 판정 불가.
                        잠금 시각이 기한보다 늦으면 late_lock — 적중은 세고 브라이어·skill·Murphy에서는 뺀다(사후 기준 맞추기 막음).
  기준선(항목 2)        persist(기준일 그대로면 참인가)·clim(지난 3년 같은 길이 구간 참 비율, predict.base_of). 풀 이력이 모자라거나
                        조건이 둘 이상·기간 내내면 clim 0.5(src 'flat'|'compound') — grade 줄의 base는 비지 않는다.
  claim_key(항목 3)     조건마다 series|measure|vs|op|value|by(+기간 내내) — 같은 주장은 한 번만 센다(먼저 낸 줄).
  scorecard(항목 5)     core/fusion/scorecard.json — 자리·축·seat·기간별 n·유효 n·적중·brier·brier_clim·skill·보정 구간 +
                        Murphy 분해(신뢰도 rel·해상력 res·불확실성 unc — 12/9 제미나이 6) + Newey-West 표준오차(겹치는 기간 — 같은 제미나이 6).
                        σ = '주별 평균 (기후 브라이어 − 내 브라이어)'의 평균에 대한 표준오차(sigma_basis 칸에 적음). 유효 30건·13주 전 '참고'.

    python3 core/tools/fusion_machine.py selftest
    python3 core/tools/fusion_machine.py twice              # 같은 입력으로 fusion_score --machine 두 번(가짜 풀) — 중복 없음·지연·오류 표시 확인
    python3 core/tools/fusion_machine.py verify --by 2026-12-11   # 그 기한 예측이 모두 채점(또는 판정 불가 사유)됐나(끝 코드 0/1)
    python3 core/tools/fusion_machine.py locks [--by 2026-12-11]  # 잠금 장부 점검(예측과 짝·조건 형식) — 끝 코드 0/1
"""
import datetime as dt
import json
import math
import os
import sys

HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
F = os.environ.get('FUSION_DIR') or os.path.join(HUB, 'core', 'fusion')
sys.path.insert(0, os.path.join(HUB, 'core', 'brief', 'tools'))
import numfill  # noqa: E402
import predict  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
WAIT_DAYS = 3        # by 뒤 3일 넘게 풀에 값이 없으면 '발표 지연' → pending
REF_N, REF_WEEKS = 30, 13
OFF_WEEKS = 26
BINS = ((0.5, 0.6), (0.6, 0.7), (0.7, 1.01))
STATES = ('채점 완료', '발표 대기', '발표 지연', '자료 오류', '판정 불가')
H_WEEKS = {'1d': 1, '1w': 1, '4w': 4, '8w': 8, '13w': 13}   # 예측 기간(주) — Newey-West 지연 = 가장 긴 기간 − 1
OPS = ('>=', '<=', '>', '<', '==')
RES_FLAT = 0.002     # 해상력이 이보다 작으면 '자신감이 한 값에 몰림'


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


def load_locks(path=None, rows=None):
    """→ {예측 id: 첫 잠금 줄}. 같은 예측의 뒤 줄은 무시(처음 잠근 조건으로 채점 — GPT 1)."""
    rows = rows if rows is not None else lines(path or os.path.join(F, 'locks.jsonl'))
    out = {}
    for r in rows:
        if r.get('kind') == 'lock' and r.get('ref') and r['ref'] not in out:
            out[r['ref']] = r
    return out


def due_of(p, lock=None):
    c = p.get('check') or {}
    return str((lock or {}).get('period', {}).get('to') or c.get('by') or c.get('when') or '')[:10]


def spec_of(p, lock=None):
    """→ {'conds','join','window','from','by','lock'} 또는 None(말로 된 조건)."""
    if lock and lock.get('conds') is not None:
        per = lock.get('period') or {}
        return {'conds': lock['conds'], 'join': lock.get('join', 'all'), 'window': lock.get('window', 'end'),
                'from': str(per.get('from') or '')[:10], 'by': due_of(p, lock), 'lock': True}
    if machine_ok(p):
        c = p['check']
        cd = {k: c[k] for k in ('series', 'measure', 'vs', 'op', 'value', 'ref') if c.get(k) not in (None, '')}
        return {'conds': [cd], 'join': 'all', 'window': 'end', 'from': '', 'by': str(c['by'])[:10], 'lock': False}
    return None


def claim_key(p, spec=None):
    spec = spec or spec_of(p)
    if not spec:
        return None
    ks = ['|'.join(str(cd.get(k, '')) for k in ('series', 'measure', 'vs', 'op', 'value')) for cd in spec['conds']]
    return '&'.join(sorted(ks)) + f'|{spec["by"]}' + ('|all' if spec['window'] == 'all' else '') + ('|any' if spec['join'] == 'any' else '')


def _idx(rows, d):
    """d 이하 마지막 줄 번호(없으면 None)"""
    i = None
    for k, (dd, _) in enumerate(rows):
        if dd <= d:
            i = k
        else:
            break
    return i


def eval_cond(cd, by, window='end', frm='', upto=None):
    """→ (참|거짓|None, 상태, {x, date} 또는 사유). 상태: '채점 가능' · '발표 대기' · '자료 오류' · '판정 불가'."""
    if cd.get('undecidable'):
        return None, '판정 불가', str(cd['undecidable'])
    if cd.get('op') not in OPS or cd.get('value') is None or not cd.get('series'):
        return None, '판정 불가', '조건 형식(series·op·value) 빠짐'
    upto = upto or by
    m = cd.get('measure', 'level')
    try:
        rows, _, _ = numfill.load_rows(cd['series'], upto)
    except Exception as e:  # noqa: BLE001
        return None, '자료 오류', f'{cd["series"]} 읽기 깨짐 {type(e).__name__}'
    if not rows:
        return None, '자료 오류', f'{cd["series"]} 풀에 없음'
    if rows[-1][0] < by:
        return None, '발표 대기', f'{cd["series"]} 마지막 값 {rows[-1][0]} < {by}'
    v = float(cd['value'])
    if m == 'level':
        if window == 'all':
            frm = frm or str(cd.get('ref') or '')[:10]
            vals = [(d, x) for d, x in rows if frm <= d <= by] if frm else []
            if not vals:
                return None, '판정 불가', f'{cd["series"]} 기간 내내 조건인데 시작일 없음·기간 값 없음'
            bad = [(d, x) for d, x in vals if not predict._holds(cd['op'], x, v)]
            worst = bad[0] if bad else (max(vals, key=lambda t: t[1]) if cd['op'] in ('<=', '<') else min(vals, key=lambda t: t[1]))
            return (not bad), '채점 가능', {'x': worst[1], 'date': worst[0], 'n_days': len(vals)}
        i1 = _idx(rows, by)
        return predict._holds(cd['op'], rows[i1][1], v), '채점 가능', {'x': rows[i1][1], 'date': rows[i1][0]}
    i0 = _idx(rows, str(cd.get('ref') or '')[:10])
    if i0 is None:
        return None, '자료 오류', f'{cd["series"]} 기준일 {cd.get("ref")} 값 없음'
    vs = []
    if m == 'rel':
        try:
            vs, _, _ = numfill.load_rows(cd['vs'], upto)
        except Exception as e:  # noqa: BLE001
            return None, '자료 오류', f'{cd.get("vs")} 읽기 깨짐 {type(e).__name__}'
        if not vs:
            return None, '자료 오류', f'{cd.get("vs")} 풀에 없음'
        if vs[-1][0] < by:
            return None, '발표 대기', f'{cd["vs"]} 마지막 값 {vs[-1][0]} < {by}'
    i1 = _idx(rows, by)
    x = predict._measure(cd, rows, vs, i0, i1)
    if x is None:
        return None, '자료 오류', f'{cd.get("vs")} 날짜 안 맞음'
    return predict._holds(cd['op'], x, v), '채점 가능', {'x': x, 'date': rows[i1][0]}


def eval_spec(spec, upto):
    """→ (1|0|None, 상태, [조건별 결과]). 세 값 논리: all에서 거짓 하나면 0, any에서 참 하나면 1."""
    res = [eval_cond(cd, spec['by'], spec['window'], spec['from'], upto) for cd in spec['conds']]
    vals = [r[0] for r in res]
    if spec['join'] == 'any':
        if any(x is True for x in vals):
            return 1, '채점 가능', res
        if all(x is False for x in vals):
            return 0, '채점 가능', res
    else:
        if any(x is False for x in vals):
            return 0, '채점 가능', res
        if all(x is True for x in vals):
            return 1, '채점 가능', res
    st = [r[1] for r in res if r[0] is None]
    for s in ('판정 불가', '자료 오류', '발표 대기'):
        if s in st:
            return None, s, res
    return None, '자료 오류', res


def baseline(p, spec=None):
    """→ {persist, clim, clim_n?, src}. 비지 않는다(항목 2)."""
    spec = spec or spec_of(p)
    single = spec and len(spec['conds']) == 1 and spec['window'] == 'end'
    b = {}
    if single:
        cd = spec['conds'][0]
        asof = str(cd.get('ref') or (dt.date.fromisoformat(str(p.get('ed') or p.get('at'))[:10]) - dt.timedelta(days=1)).isoformat())
        line = dict(p, check=dict(cd, by=spec['by']))
        try:
            b = dict(predict.base_of(line, asof) or {})
        except Exception:  # noqa: BLE001
            b = {}
    if 'persist' not in b and spec:
        # 기준일 그대로면 참인가: chg·rel은 변화 0, level은 기준일(또는 기간 시작) 값으로
        ok = []
        for cd in spec['conds']:
            if cd.get('undecidable') or cd.get('op') not in OPS:
                continue
            if cd.get('measure', 'level') in ('chg', 'rel'):
                ok.append(bool(predict._holds(cd['op'], 0.0, float(cd['value']))))
            else:
                d0 = spec['from'] or str(cd.get('ref') or '')[:10]
                if d0:
                    t, _, _ = eval_cond(dict(cd), d0, 'end', '', d0)
                    if t is not None:
                        ok.append(bool(t))
        if ok:
            b['persist'] = all(ok) if spec['join'] == 'all' else any(ok)
        else:
            b['persist'] = False
    if 'clim' in b:
        b['src'] = 'pool'
    else:
        b['clim'], b['src'] = 0.5, ('flat' if single else 'compound')
    return b


def measure_at(p, upto):
    """(옛 이름 — 호환) by 날짜의 측정값 → (x, data_date) 또는 (None, 사유)"""
    spec = spec_of(p)
    t, st, info = eval_cond(spec['conds'][0], spec['by'], 'end', '', upto)
    if t is None:
        return None, info
    return info['x'], info['date']


def grade_machine(today, rows=None, out_path=None, write=True, locks=None, status=None):
    """→ (새 grade 줄들, 기다림 pending 줄들). status(dict)를 주면 기한 지난 예측마다 {state, why, by}를 채운다."""
    out_path = out_path or os.path.join(F, 'outcomes.jsonl')
    rows = rows if rows is not None else lines(out_path)
    locks = locks if locks is not None else load_locks()
    status = status if status is not None else {}
    preds = [r for r in rows if r.get('kind') == 'predict' and r.get('id')]
    graded = {r.get('ref') for r in rows if r.get('kind') == 'grade'}
    seen_keys = {}
    for r in rows:
        if r.get('kind') == 'grade' and r.get('claim_key'):
            seen_keys.setdefault(r['claim_key'], r.get('ref'))
    new, wait = [], []
    for p in preds:
        if str(p.get('area', '')).startswith(('rehearsal:', 'standby')):
            continue
        lk = locks.get(p['id'])
        by = due_of(p, lk)
        if not by or by >= today:
            continue
        if p['id'] in graded:
            status[p['id']] = {'state': '채점 완료', 'by': by}
            continue
        spec = spec_of(p, lk)
        late = (dt.date.fromisoformat(today) - dt.date.fromisoformat(by)).days > WAIT_DAYS
        if not spec:
            status[p['id']] = {'state': '판정 불가', 'by': by, 'why': '말로 된 조건(잠금 없음) — 일요일 사람 채점'}
            continue
        try:
            hit, st, res = eval_spec(spec, today)
        except Exception as e:  # noqa: BLE001
            hit, st, res = None, '자료 오류', [(None, '자료 오류', f'채점기 오류 {type(e).__name__}: {e}'[:160])]
        if hit is None:
            why = ' · '.join(str(r[2]) for r in res if r[0] is None)[:300]
            if st == '발표 대기' and late:
                st = '발표 지연'
            status[p['id']] = {'state': st, 'by': by, 'why': why}
            if late or st == '판정 불가':
                wait.append({'id': p['id'], 'why': f'{st}: {why}', 'state': st, 'series': ','.join(cd.get('series', '') for cd in spec['conds']), 'by': by})
            continue
        ck = claim_key(p, spec)
        b = baseline(p, spec)
        conf = p.get('confidence')
        xs = [r[2] for r in res if isinstance(r[2], dict)]
        g = {'kind': 'grade', 'ref': p['id'], 'at': today, 'score': hit, 'by': 'machine',
             'why': ' & '.join(f'{cd.get("series")} {cd.get("measure", "level")} {cd.get("op")} {cd.get("value")}'
                               + (f': {round(r[2]["x"], 4)} ({r[2]["date"]})' if isinstance(r[2], dict) else f': 모름({r[1]})')
                               for cd, r in zip(spec['conds'], res)) + (' [기간 내내]' if spec['window'] == 'all' else ''),
             'x': round(xs[0]['x'], 6) if xs else None, 'data_date': max((x['date'] for x in xs), default=None), 'claim_key': ck,
             'base': {k: b[k] for k in ('persist', 'clim', 'clim_n', 'src') if k in b},
             'brier_clim': round((b['clim'] - hit) ** 2, 4), 'persist_hit': int(bool(b.get('persist')) == bool(hit))}
        if spec['lock']:
            g['lock'] = True
            if str(lk.get('at', ''))[:10] > by:
                g['late_lock'] = True
        if isinstance(conf, (int, float)):
            g['brier'] = round((float(conf) - hit) ** 2, 4)
        if ck in seen_keys:
            g['dup_of'] = seen_keys[ck]  # 같은 주장 — 성적표에서 한 번만
        else:
            seen_keys[ck] = p['id']
        status[p['id']] = {'state': '채점 완료', 'by': by}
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


def murphy(pairs):
    """pairs [(f, o)] → Murphy(1973) 분해. 예보값을 0.05 칸으로 묶음: BS = rel − res + unc (+ 칸 안 흩어짐 resid)."""
    n = len(pairs)
    if not n:
        return None
    ob = sum(o for _, o in pairs) / n
    bins = {}
    for f, o in pairs:
        bins.setdefault(round(round(f / 0.05) * 0.05, 2), []).append((f, o))
    rel = res = 0.0
    for v in bins.values():
        fk = sum(f for f, _ in v) / len(v)
        ok = sum(o for _, o in v) / len(v)
        rel += len(v) * (fk - ok) ** 2
        res += len(v) * (ok - ob) ** 2
    rel, res, unc = rel / n, res / n, ob * (1 - ob)
    bs = sum((f - o) ** 2 for f, o in pairs) / n
    fs = [f for f, _ in pairs]
    fm = sum(fs) / n
    spread = math.sqrt(sum((f - fm) ** 2 for f in fs) / n)
    out = {'rel': round(rel, 4), 'res': round(res, 4), 'unc': round(unc, 4), 'resid': round(bs - (rel - res + unc), 4),
           'bins': len(bins), 'conf_sd': round(spread, 3), 'conf_55': round(sum(1 for f in fs if 0.5 <= f < 0.6) / n, 3)}
    if res < RES_FLAT or spread < 0.03:
        out['flag'] = '해상력 없음 — 자신감이 한 값에 몰려 맞은 것과 틀린 것을 가르지 못함'
    return out


def newey_west_se(xs, lag):
    """xs(시간 순) 평균의 Newey-West 표준오차(Bartlett 가중). 길이 2 미만이면 None."""
    T = len(xs)
    if T < 2:
        return None
    m = sum(xs) / T
    e = [x - m for x in xs]
    lag = max(0, min(lag, T - 1))
    s = sum(v * v for v in e) / T
    for k in range(1, lag + 1):
        w = 1 - k / (lag + 1)
        s += 2 * w * sum(e[t] * e[t - k] for t in range(k, T)) / T
    s = max(s, 0.0)
    return math.sqrt(s / T)


def _cell(items):
    """items: [{hit, conf?, brier?, brier_clim, persist_hit, cluster, week, h_weeks, late?}] → 통계"""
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
    late = sum(1 for it in items if it.get('late'))
    if late:
        out['late_lock_n'] = late
    bs = [it for it in items if it.get('brier') is not None and not it.get('late')]   # 사후 잠금은 점수에서 뺌
    if bs:
        br = sum(it['brier'] for it in bs) / len(bs)
        bc = sum(it['brier_clim'] for it in bs) / len(bs)
        out['brier'], out['brier_clim'] = round(br, 4), round(bc, 4)
        out['skill'] = round(1 - br / bc, 3) if bc > 0 else None
        out['murphy'] = murphy([(it['conf'], it['hit']) for it in bs])
        # 묶음별 skill 차이(brier_clim − brier) — 평균은 묶음(축×주) 기준, σ는 주별 시계열의 Newey-West(겹치는 기간 보정)
        diffs = []
        for v in cl.values():
            vb = [it for it in v if it.get('brier') is not None and not it.get('late')]
            if vb:
                diffs.append(sum(it['brier_clim'] - it['brier'] for it in vb) / len(vb))
        byw = {}
        for it in bs:
            byw.setdefault(it['week'], []).append(it['brier_clim'] - it['brier'])
        wser = [sum(v) / len(v) for _, v in sorted(byw.items())]
        hmax = max((it.get('h_weeks', 1) for it in bs), default=1)
        T = len(wser)
        lag = max(hmax - 1, int(4 * (T / 100) ** (2 / 9)) if T else 0)
        if len(diffs) >= 2:
            m = sum(diffs) / len(diffs)
            sd = math.sqrt(sum((d - m) ** 2 for d in diffs) / (len(diffs) - 1))
            se_iid = sd / math.sqrt(len(diffs))
            se_nw = newey_west_se(wser, lag)
            se = max(se_iid, se_nw or 0.0)   # 둘 중 큰 쪽(보수적으로)
            out['edge'], out['se'], out['se_iid'] = round(m, 4), round(se, 4), round(se_iid, 4)
            if se_nw is not None:
                out['se_nw'] = round(se_nw, 4)
            out['nw_lag'] = lag
            out['n_indep'] = round(T / (hmax if hmax > 1 else 1), 1)   # 겹치지 않는 기간으로 센 독립 표본 어림
            out['sigma_basis'] = (f'주별 평균(기후 브라이어 − 내 브라이어) {T}주의 평균에 대한 표준오차 — Newey-West 지연 {lag}주'
                                  f'(가장 긴 예측 {hmax}주), 묶음 iid 표준오차와 큰 쪽')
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


def status_cell(status):
    cnt = {s: 0 for s in STATES}
    items = []
    for pid, s in sorted(status.items(), key=lambda kv: (kv[1].get('by', ''), kv[0])):
        cnt[s['state']] = cnt.get(s['state'], 0) + 1
        if s['state'] != '채점 완료':
            items.append({'id': pid, 'by': s.get('by'), 'state': s['state'], 'why': s.get('why', '')})
    return {'total': sum(cnt.values()), 'count': cnt, 'open': items,
            'about': '기한 지난 예측 전부 — 채점 완료·발표 대기(값 안 나옴)·발표 지연(기한+3일↑)·자료 오류(풀에 없음·깨짐)·판정 불가(조건 빠짐, 사람 채점)'}


def scorecard(today, rows=None, picker=None, status=None, locks=None):
    rows = rows if rows is not None else lines(os.path.join(F, 'outcomes.jsonl'))
    locks = locks if locks is not None else load_locks()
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
        by = due_of(p, locks.get(g['ref'])) or str(g.get('at'))[:10]
        conf = p.get('confidence')
        hit = float(g.get('score', 0))
        it = {'hit': hit, 'area': str(p.get('area') or p.get('subject') or '?'), 'seat': p.get('seat') or '-',
              'axis': p.get('thread') or p.get('axis') or '-', 'horizon': p.get('horizon') or '-', 'week': _week(by),
              'h_weeks': H_WEEKS.get(p.get('horizon'), 1), 'late': bool(g.get('late_lock')),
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

    out = {'about': '결정판 성적표(O-hq-점선면 5) — 유효 30건·13주 전은 참고. rule은 표시만, 내림·끔은 전략실 판정. '
                    'murphy: rel 작을수록 자신감이 맞음·res 클수록 맞은 것과 틀린 것을 가름(0이면 몰림)·unc는 문제 자체의 어려움',
           'updated': today, 'all': _cell(items),
           'place': group(lambda it: place(it['area'])), 'axis': group(lambda it: it['axis']),
           'seat': group(lambda it: it['seat']), 'horizon': group(lambda it: it['horizon'])}
    if status is not None:
        out['status'] = status_cell(status)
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


def verify(by, rows=None, locks=None, status=None):
    """그 기한 예측(조건이 있는 줄) 중 채점도 '판정 불가' 잠금도 없는 것 → miss.
    status(scorecard.json status)를 주면 '발표 대기'(기한+3일 안, 값이 아직 안 나옴 — 예: FRED 금요일 값은 월요일)는 miss에서 뺀다."""
    wait_ok = {x['id'] for x in (status or {}).get('open', []) if x.get('state') == '발표 대기'}
    rows = rows if rows is not None else lines(os.path.join(F, 'outcomes.jsonl'))
    locks = locks if locks is not None else load_locks()
    graded = {r.get('ref') for r in rows if r.get('kind') == 'grade'}
    due = [r for r in rows if r.get('kind') == 'predict' and r.get('id') and (machine_ok(r) or r['id'] in locks)
           and due_of(r, locks.get(r['id'])) == by and not str(r.get('area', '')).startswith(('rehearsal:', 'standby'))]
    miss = [r['id'] for r in due if r['id'] not in graded and r['id'] not in wait_ok and (locks.get(r['id']) or {}).get('state') != '판정 불가']
    return len(due), miss


def check_locks(rows=None, lrows=None, by=None):
    """잠금 장부 점검 → [문제 문장]. 예측과 짝·조건 형식·series 예측과 조건이 같은지."""
    rows = rows if rows is not None else lines(os.path.join(F, 'outcomes.jsonl'))
    lrows = lrows if lrows is not None else lines(os.path.join(F, 'locks.jsonl'))
    preds = {r['id']: r for r in rows if r.get('kind') == 'predict' and r.get('id')}
    probs = []
    first = load_locks(rows=lrows)
    for r in lrows:
        if r.get('kind') != 'lock':
            continue
        if first.get(r.get('ref')) is not r:
            probs.append(f'{r.get("ref")}: 같은 예측의 두 번째 잠금 — 무시됨(처음 조건으로 채점)')
            continue
        p = preds.get(r.get('ref'))
        if not p:
            probs.append(f'{r.get("ref")}: 결과 장부에 예측 줄 없음')
            continue
        for k in ('at', 'period', 'conds', 'source', 'state'):
            if k not in r:
                probs.append(f'{r["ref"]}: {k} 칸 빠짐')
        for cd in r.get('conds') or []:
            if not cd.get('undecidable') and (cd.get('op') not in OPS or cd.get('value') is None or not cd.get('series')):
                probs.append(f'{r["ref"]}: 조건 형식 틀림 {cd}')
            if cd.get('measure') in ('chg', 'rel') and not cd.get('ref') and not cd.get('undecidable'):
                probs.append(f'{r["ref"]}: chg·rel 조건에 기준일 ref 없음')
        if r.get('state') == '판정 불가' and not r.get('undecidable'):
            probs.append(f'{r["ref"]}: 판정 불가인데 사유 없음')
        if machine_ok(p):
            want = claim_key(p, spec_of(p))
            got = claim_key(p, spec_of(p, r))
            if want != got:
                probs.append(f'{r["ref"]}: 예측 줄 check와 잠금 조건이 다름 ({want} ≠ {got})')
    if by:
        for pid, p in preds.items():
            if due_of(p) == by and pid not in first and not machine_ok(p):
                probs.append(f'{pid}: 기한 {by} 말로 된 예측인데 잠금 없음')
    return probs


def selftest():
    import tempfile
    import prices
    import ledger
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, 'prices', 'bars'))

    def bars(sym, f, end=dt.date(2026, 12, 12)):
        d, rs, i = dt.date(2023, 6, 1), [], 0
        while d <= end:
            if d.weekday() < 5:
                i += 1
                v = f(i)
                rs.append({'date': d.isoformat(), 'open': None, 'high': None, 'low': None, 'close': v, 'adjclose': v, 'volume': 1, 'div': 0, 'split': 0})
            d += dt.timedelta(days=1)
        prices.write_bars(os.path.join(tmp, 'prices', 'bars', prices.fname(sym) + '.csv'), rs)
    bars('MU', lambda i: 100.0 + i)          # 오르기만
    bars('SMH', lambda i: 100.0 + 0.5 * i)   # 더 천천히
    bars('^GSPC', lambda i: 7000.0 + i)
    numfill.use_fixture(tmp)
    ledger.put_series('fred:BAMLH0A0HYM2', [{'date': d, 'value': v, 'known_at': d + 'T23:00:00+09:00'} for d, v in
                                           (('2026-12-02', '3.50'), ('2026-12-03', '3.60'), ('2026-12-04', '3.80'), ('2026-12-07', '3.70'),
                                            ('2026-12-08', '3.70'), ('2026-12-09', '3.70'), ('2026-12-10', '3.70'), ('2026-12-11', '3.70'))])
    P = lambda n, **c: {'kind': 'predict', 'id': f'P-brief-2026-12-08-{n}', 'ed': '2026-12-08', 'area': 'brief-front', 'seat': '축-semi',
                        'thread': 'memory-cycle', 'horizon': '1w', 'confidence': 0.6,
                        'check': dict({'series': 'px:MU', 'by': '2026-12-11', 'ref': '2026-12-07'}, **c)}
    rows = [P(1, op='<=', value=0, measure='rel', vs='px:SMH'),       # MU가 SMH보다 잘함 → 틀림
            P(2, op='>', value=0, measure='chg'),                       # 오름 → 맞음
            P(3, op='>', value=0, measure='chg'),                       # 같은 주장 → dup
            P(4, op='>', value=0, measure='chg', by='2026-12-20'),      # 기한 전
            P(5, op='>=', value=10, measure='level', series='px:NOPE'),  # 풀에 없음 → 자료 오류, 3일 뒤 pending
            {'kind': 'predict', 'id': 'P-paper-2026-12-03-1', 'confidence': 0.55, 'check': {'what': '말', 'when': '2026-12-03'}},
            {'kind': 'predict', 'id': 'P-bridge-2026-12-03-1', 'confidence': 0.59, 'check': {'what': '하이일드', 'when': '2026-12-11'}},
            {'kind': 'predict', 'id': 'P-paper-2026-12-04-1', 'confidence': 0.6, 'check': {'what': '고용·10년물', 'when': '2026-12-04'}}]
    rows[4]['check']['by'] = '2026-12-02'
    locks = load_locks(rows=[
        {'kind': 'lock', 'ref': 'P-bridge-2026-12-03-1', 'at': '2026-12-09T06:30+09:00', 'period': {'from': '2026-12-03', 'to': '2026-12-11'},
         'window': 'all', 'conds': [{'series': 'fred:BAMLH0A0HYM2', 'op': '<=', 'value': 3.77}], 'source': 'FRED', 'state': '채점 가능'},
        {'kind': 'lock', 'ref': 'P-paper-2026-12-04-1', 'at': '2026-12-09T06:30+09:00', 'period': {'from': '2026-12-04', 'to': '2026-12-04'},
         'conds': [{'undecidable': '비농업 취업자 수(PAYEMS) 풀에 없음'}, {'series': 'px:^GSPC', 'op': '>=', 'value': 99999}],
         'source': '-', 'state': '일부 판정 불가', 'undecidable': ['PAYEMS 없음']},
        {'kind': 'lock', 'ref': 'P-bridge-2026-12-03-1', 'at': '2026-12-10', 'conds': []}])   # 두 번째 잠금 — 무시
    st = {}
    new, wait = grade_machine('2026-12-12', rows=rows, write=False, locks=locks, status=st)
    got = {g['ref']: g for g in new}
    assert set(got) == {'P-brief-2026-12-08-1', 'P-brief-2026-12-08-2', 'P-brief-2026-12-08-3', 'P-bridge-2026-12-03-1', 'P-paper-2026-12-04-1'}, got.keys()
    assert got['P-brief-2026-12-08-1']['score'] == 0 and got['P-brief-2026-12-08-2']['score'] == 1
    assert got['P-brief-2026-12-08-3'].get('dup_of') == 'P-brief-2026-12-08-2'
    assert got['P-bridge-2026-12-03-1']['score'] == 0 and '3.8' in got['P-bridge-2026-12-03-1']['why'], got['P-bridge-2026-12-03-1']   # 12/4 3.80 > 3.77 → 기간 내내 깨짐
    assert got['P-paper-2026-12-04-1']['score'] == 0 and got['P-paper-2026-12-04-1'].get('lock')   # 모르는 조건이 있어도 다른 조건 거짓이면 0
    assert got['P-paper-2026-12-04-1'].get('late_lock') is True   # 기한 12/4 뒤에 잠금
    assert all(g['base'].get('clim') is not None and 'persist' in g['base'] for g in new)
    assert got['P-brief-2026-12-08-2']['base']['clim'] == 1.0 and abs(got['P-brief-2026-12-08-2']['brier'] - 0.16) < 1e-9
    assert [w['id'] for w in wait] == ['P-brief-2026-12-08-5'] and wait[0]['state'] == '자료 오류', wait
    assert st['P-paper-2026-12-03-1']['state'] == '판정 불가' and st['P-brief-2026-12-08-5']['state'] == '자료 오류', st
    assert 'P-brief-2026-12-08-4' not in st
    sc = scorecard('2026-12-12', rows=rows + new, status=st, locks=locks)
    assert sc['all']['n'] == 4 and sc['all']['late_lock_n'] == 1 and sc['all']['참고'] is True, sc['all']
    assert sc['status']['total'] == 7 and sc['status']['count']['판정 불가'] == 1 and sc['status']['count']['자료 오류'] == 1, sc['status']
    assert sc['place']['브리프']['n'] == 2 and '조건판' in sc['place'] and sc['all'].get('murphy')
    n, miss = verify('2026-12-11', rows=rows + new, locks=locks)
    assert n == 4 and miss == [], (n, miss)
    n, miss = verify('2026-12-11', rows=rows, locks=locks, status={'open': [{'id': 'P-brief-2026-12-08-1', 'state': '발표 대기'}]})
    assert 'P-brief-2026-12-08-1' not in miss and 'P-brief-2026-12-08-2' in miss, miss
    assert edge_to_hit(-0.011) < 0.5 and edge_to_hit(5) == 1.0
    # 발표 대기 → 지연
    st2 = {}
    grade_machine('2026-12-13', rows=[P(9, op='>', value=0, measure='chg', series='px:MU', by='2026-12-09')], write=False, locks={}, status=st2)
    bars('LATE', lambda i: 50.0, end=dt.date(2026, 12, 4))
    numfill._CACHE.clear()
    st3 = {}
    _, w3 = grade_machine('2026-12-12', rows=[P(10, op='>', value=0, measure='chg', series='px:LATE', by='2026-12-10'),
                                            P(11, op='>', value=0, measure='chg', series='px:LATE', by='2026-12-08')], write=False, locks={}, status=st3)
    assert st3['P-brief-2026-12-08-10']['state'] == '발표 대기' and st3['P-brief-2026-12-08-11']['state'] == '발표 지연', st3
    assert [w['id'] for w in w3] == ['P-brief-2026-12-08-11']
    # Murphy: 0.55에 몰린 예보 → 해상력 없음 표시, 고른 예보 → 분해식 맞음
    mu = murphy([(0.55, 1), (0.55, 0), (0.55, 1), (0.55, 0)])
    assert mu['res'] == 0 and 'flag' in mu, mu
    mu2 = murphy([(0.9, 1), (0.9, 1), (0.1, 0), (0.1, 1)])
    bs = (0.01 + 0.01 + 0.01 + 0.81) / 4
    assert abs(mu2['rel'] - mu2['res'] + mu2['unc'] + mu2['resid'] - bs) < 1e-3 and mu2['res'] > 0.05 and 'flag' not in mu2, mu2
    # Newey-West: 양의 자기상관(겹치는 기간)이면 iid보다 커야
    xs = [1, 1, 1, 1, -1, -1, -1, -1, 1, 1, 1, 1, -1, -1, -1, -1]
    iid = math.sqrt(sum((x - sum(xs) / len(xs)) ** 2 for x in xs) / len(xs)) / math.sqrt(len(xs))
    assert newey_west_se(xs, 3) > iid * 1.3, (newey_west_se(xs, 3), iid)   # 4주 덩어리 → 약 1.35배
    assert abs(newey_west_se(xs, 0) - iid) < 1e-9
    probs = check_locks(rows=rows, lrows=[{'kind': 'lock', 'ref': 'P-brief-2026-12-08-1', 'at': 'x', 'period': {}, 'source': 's', 'state': '채점 가능',
                                           'conds': [{'series': 'px:MU', 'measure': 'rel', 'vs': 'px:SMH', 'op': '<=', 'value': 1, 'ref': '2026-12-07'}]}])
    assert any('다름' in p for p in probs), probs
    print('fusion_machine selftest 통과')


def twice(today='2026-12-12'):
    """같은 입력으로 fusion_score.py --machine 을 두 번(가짜 풀·실제 결과 장부 사본) — 12/9 GPT 2."""
    import shutil
    import subprocess
    import tempfile
    import prices
    import ledger
    tmp = tempfile.mkdtemp()
    fdir = os.path.join(tmp, 'fusion')
    os.makedirs(fdir)
    for f in ('outcomes.jsonl', 'locks.jsonl', 'trust.json'):
        if os.path.exists(os.path.join(F, f)):
            shutil.copy(os.path.join(F, f), os.path.join(fdir, f))
    pool = os.path.join(tmp, 'pool')
    os.makedirs(os.path.join(pool, 'prices', 'bars'))

    def bars(sym, step, end):
        d, rs, i = dt.date(2023, 6, 1), [], 0
        while d <= end:
            if d.weekday() < 5:
                i += 1
                rs.append({'date': d.isoformat(), 'open': None, 'high': None, 'low': None, 'close': 100 + step * i, 'adjclose': 100 + step * i,
                           'volume': 1, 'div': 0, 'split': 0})
            d += dt.timedelta(days=1)
        prices.write_bars(os.path.join(pool, 'prices', 'bars', prices.fname(sym) + '.csv'), rs)
    full = dt.date.fromisoformat(today)
    for s, k in (('SPY', 0.30), ('QQQ', 0.35), ('SMH', 0.40), ('NVDA', 0.45), ('ORCL', 0.20), ('MU', 0.50), ('IWM', 0.25), ('RSP', 0.31),
                 ('^GSPC', 3.0), ('^SOX', 2.0)):
        bars(s, k, full)
    bars('TSLA', 0.4, dt.date(2026, 12, 4))   # 일부러 12/4에서 끊김 → 12/11 기한은 '발표 지연'
    # CL=F 는 일부러 넣지 않음 → '자료 오류'
    numfill.use_fixture(pool)
    for sid, v in (('fred:DGS2', 4.0), ('fred:DGS10', 4.9), ('fred:BAMLH0A0HYM2', 3.5)):
        d, rs = dt.date(2026, 11, 1), []
        while d <= full - dt.timedelta(days=1):
            if d.weekday() < 5:
                rs.append({'date': d.isoformat(), 'value': f'{v:.2f}', 'known_at': d.isoformat() + 'T23:00:00+09:00'})
            d += dt.timedelta(days=1)
        ledger.put_series(sid, rs)
    env = dict(os.environ, FUSION_DIR=fdir)
    cmd = [sys.executable, os.path.join(HUB, 'core', 'tools', 'fusion_score.py'), '--machine', '--today', today]
    outs = [subprocess.run(cmd, env=env, capture_output=True, text=True) for _ in range(2)]
    for o in outs:
        if o.returncode:
            raise SystemExit(f'fusion_score 실패: {o.stderr[-800:]}')
    rows = lines(os.path.join(fdir, 'outcomes.jsonl'))
    grades = [r for r in rows if r.get('kind') == 'grade']
    refs = [g['ref'] for g in grades]
    dup = sorted({r for r in refs if refs.count(r) > 1})
    sc = json.load(open(os.path.join(fdir, 'scorecard.json'), encoding='utf-8'))
    pend = json.load(open(os.path.join(fdir, 'pending.json'), encoding='utf-8'))['pending']
    res = {'run1': outs[0].stdout.strip().splitlines(), 'run2': outs[1].stdout.strip().splitlines(), 'grades': len(grades), 'dup_refs': dup,
           'status': sc.get('status', {}).get('count'), 'open': sc.get('status', {}).get('open'),
           'pending_ids': [p.get('id') for p in pend], 'last_ok': sc.get('last_ok')}
    shutil.rmtree(tmp, ignore_errors=True)
    return res


if __name__ == '__main__':
    if sys.argv[1:2] == ['selftest']:
        selftest()
    elif sys.argv[1:2] == ['twice']:
        r = twice(sys.argv[sys.argv.index('--today') + 1] if '--today' in sys.argv else '2026-12-12')
        print(json.dumps(r, ensure_ascii=False, indent=1))
        ok = not r['dup_refs'] and r['status'] and r['status'].get('발표 지연') and r['status'].get('자료 오류')
        print('두 번 돌리기:', '통과' if ok else '실패')
        sys.exit(0 if ok else 1)
    elif sys.argv[1:2] == ['locks']:
        by = sys.argv[sys.argv.index('--by') + 1] if '--by' in sys.argv else None
        pr = check_locks(by=by)
        print('\n'.join(pr) or '잠금 장부 이상 없음')
        sys.exit(1 if pr else 0)
    elif sys.argv[1:2] == ['verify']:
        by = sys.argv[sys.argv.index('--by') + 1]
        scp = os.path.join(F, 'scorecard.json')
        sst = (json.load(open(scp, encoding='utf-8')).get('status') if os.path.exists(scp) else None)
        n, miss = verify(by, status=sst)
        print(f'기한 {by}: 예측 {n} · 미채점 {len(miss)} {" ".join(miss)}')
        sys.exit(1 if miss or not n else 0)
    elif sys.argv[1:2] == ['letter']:   # verify 실패 때 서버가 부름 → hq 편지
        by = sys.argv[sys.argv.index('--by') + 1]
        now = dt.datetime.now(KST)
        sc = json.load(open(os.path.join(F, 'scorecard.json'), encoding='utf-8')) if os.path.exists(os.path.join(F, 'scorecard.json')) else {}
        n, miss = verify(by, status=sc.get('status'))
        why = {x['id']: f'{x["state"]} — {x.get("why", "")}' for x in (sc.get('status') or {}).get('open', [])}
        body = '\n'.join(f'- {m}: {why.get(m, "까닭 모름(fusion-score 로그 확인)")}' for m in miss) or '- 그 기한 예측 0줄'
        path = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', now.strftime('%Y%m%d-%H%M') + '-fusion-채점빠짐.md')
        open(path, 'w', encoding='utf-8').write(
            f'# 점선면 — {by} 기한 예측 자동 채점 빠짐 {len(miss)}/{n}\n\n- 보낸 곳: 서버(fusion-verify)\n- 받는 곳: hq\n- 급함: 즉시\n- 종류: 결과\n'
            f'- 할 일: 발표 대기·지연이면 하루 뒤 fusion-score가 다시 채점(손 없음), 자료 오류면 계열이 풀에 있는지(feed-macro·시세 풀) 확인, '
            f'판정 불가면 사람 grade 줄로 채점\n\n{body}\n')
        print(path)
    else:
        print(__doc__)
