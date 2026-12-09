#!/usr/bin/env python3
"""판단 장부(면 장부) 시나리오 `rule` 채점 — 12/9 제미나이 기획 검토 4 채택(core/thesis/FRAMES.md 1절 rule 칸).

말로 된 시나리오는 채점이 안 된다. 시나리오마다 코드가 판정할 식 `rule`을 두고, 다음 확인일(next_check)이 지나면
서버가 공동 풀에서 값을 읽어 참·거짓을 가린 뒤 브라이어로 채점한다(토큰 0).

rule 문법(한 줄):
  항 = 이름 부등호 수 | chg(이름) 부등호 수 | rel(이름, 기준이름) 부등호 수
       이름 = numfill 계열(별칭 us10y·hy_oas, 원천:이름 px:MU·fred:DGS10·twse:rev_watch_yoy …)
              또는 논리 카드 지표 id(core/thesis/indicators.json — ai.capex_ocf: 카드의 지금 값, 지난 값 없음)
       chg = 면을 고친 날(updated, 없으면 born) 대비 % 변화 · rel = chg(이름) − chg(기준이름) (%p)
     | line(L-…) 부등호 수 | line(L-…)   — 연결 고리 상태(core/thesis/lines_status.json, lines.py): 켜짐=1·꺼짐·쉼=0·자료 없음=판정 불가
                                            (부등호 없이 쓰면 ==1. 12/9 D-hq-2026-12-09-2)
  식 = 항 & 항 … | 항 & 항 …      (& 가 | 보다 먼저)        예: "twse:rev_watch_yoy>30 & ai.capex_ocf<1.0"
채점: 시나리오마다 따로 예·아니오(브라이어 (p−o)²) + 참이 정확히 하나면 여러 갈래 브라이어 Σ(p−o)².
      참이 0개(빈틈)·2개 이상(겹침)이면 여러 갈래 점수는 비우고 note에 적는다(GPT 검토: 셋이 모든 결과를 덮고 합이 1이어야).
      rule 빈칸·모르는 이름·값 없음은 그 시나리오 '판정 불가' — 사유를 남긴다.

    python3 core/thesis/frame_score.py run  --dir <seoks-ledger>/frames [--today D]   # 확인일 지난 면 채점 → frames/scores.jsonl(추가만)
    python3 core/thesis/frame_score.py seed --dir <seoks-ledger>/frames               # 씨앗 면의 시나리오에 빈 rule 칸 넣기(한 번)
    python3 core/thesis/frame_score.py check "<rule>"                                 # 식 문법만 검사
    python3 core/thesis/frame_score.py selftest
공개 쪽(허브 scorecard.json frames 칸)에는 public_summary()의 숫자만 — 면 이름·주장·rule은 비공개 장부에만.
"""
import datetime as dt
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'brief', 'tools'))
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
KST = dt.timezone(dt.timedelta(hours=9))
NAME = r'[A-Za-z0-9_:\.\^=\-]+'
TERM = re.compile(rf'^\s*(?:(chg|rel|level)\(\s*({NAME})\s*(?:,\s*({NAME})\s*)?\)|({NAME}))\s*(>=|<=|>|<|==)\s*(-?\d+(?:\.\d+)?)\s*$')
LINE_TERM = re.compile(r'^\s*line\(\s*(L-[A-Za-z0-9\-]+)\s*\)\s*(?:(>=|<=|>|<|==)\s*(-?\d+(?:\.\d+)?))?\s*$')
LINES_STATUS = os.path.join(HERE, 'lines_status.json')
OPS = {'>=': lambda a, b: a >= b, '<=': lambda a, b: a <= b, '>': lambda a, b: a > b, '<': lambda a, b: a < b, '==': lambda a, b: abs(a - b) < 1e-9}


def parse(rule):
    """→ [[항,…](그리고),…](또는). 항 = {f, name, vs, op, value}. 틀리면 ValueError."""
    if not rule or not str(rule).strip():
        raise ValueError('rule 빈칸')
    out = []
    for grp in str(rule).split('|'):
        terms = []
        for t in grp.split('&'):
            lm = LINE_TERM.match(t)
            if lm:
                terms.append({'f': 'line', 'name': lm.group(1), 'vs': None, 'op': lm.group(2) or '==', 'value': float(lm.group(3) or 1)})
                continue
            m = TERM.match(t)
            if not m:
                raise ValueError(f'읽을 수 없는 항: {t.strip()}')
            f, n1, vs, n2, op, v = m.groups()
            f = f or 'level'
            if f == 'rel' and not vs:
                raise ValueError(f'rel에는 기준 이름이 필요: {t.strip()}')
            terms.append({'f': f, 'name': n1 or n2, 'vs': vs, 'op': op, 'value': float(v)})
        out.append(terms)
    return out


_IND = None


def indicators():
    global _IND
    if _IND is None:
        try:
            _IND = json.load(open(os.path.join(HERE, 'indicators.json'), encoding='utf-8')).get('ids') or {}
        except (OSError, ValueError):
            _IND = {}
    return _IND


def _card_value(name, cards_dir):
    ax, _, iid = name.partition('.')
    try:
        c = json.load(open(os.path.join(cards_dir, f'{ax}.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return None, '카드 파일 없음'
    for i in c.get('indicators') or []:
        if i.get('id') == iid:
            v = i.get('value')
            return (float(v), str(c.get('made', ''))[:10]) if isinstance(v, (int, float)) else (None, '카드 값 없음')
    return None, '카드에 지표 없음'


def series_rows(name, upto):
    import numfill
    sp = numfill.spec_of(name)
    if not sp:
        return None
    rows, _, _ = numfill.load_rows(sp['series'], upto)
    return rows


def _at(rows, d):
    v = [x for x in rows if x[0] <= d]
    return v[-1] if v else None


_LS = None


def line_states():
    global _LS
    if _LS is None:
        try:
            _LS = json.load(open(LINES_STATUS, encoding='utf-8')).get('lines') or {}
        except (OSError, ValueError):
            _LS = {}
    return _LS


def line_value(lid, states=None):
    """켜짐 1 · 꺼짐·쉼 0 · 자료 없음·모름 None"""
    st = ((states if states is not None else line_states()).get(lid) or {}).get('state')
    return 1.0 if st == '켜짐' else (0.0 if st in ('꺼짐', '쉼') else None)


def eval_line_rule(rule, states=None):
    """line(L-…) 항만으로 된 식을 고리 상태로 판정 → 참|거짓|None(세 값 논리). 다른 항이 섞이면 그 항은 판정 불가."""
    try:
        tree = parse(rule)
    except ValueError:
        return None
    groups = []
    for terms in tree:
        vals = []
        for t in terms:
            v = line_value(t['name'], states) if t['f'] == 'line' else None
            vals.append(None if v is None else OPS[t['op']](v, t['value']))
        groups.append(False if any(v is False for v in vals) else (True if all(v is True for v in vals) else None))
    if any(g is True for g in groups):
        return True
    if all(g is False for g in groups):
        return False
    return None


def eval_term(t, day, ref, cards_dir=None):
    """→ (참|거짓|None, 사유 또는 값)"""
    if t['f'] == 'line':
        v = line_value(t['name'])
        if v is None:
            return None, f'{t["name"]}: 고리 상태 자료 없음'
        return OPS[t['op']](v, t['value']), v
    if t['name'] in indicators():
        if t['f'] != 'level':
            return None, f'{t["name"]}: 카드 지표는 지금 값만(chg·rel 안 됨)'
        if not cards_dir:
            return None, f'{t["name"]}: 논리 카드 위치 모름'
        v, why = _card_value(t['name'], cards_dir)
        if v is None:
            return None, f'{t["name"]}: {why}'
        if why < day:
            return None, f'{t["name"]}: 카드가 {why} 것(확인일 {day}보다 옛것)'
        return OPS[t['op']](v, t['value']), round(v, 4)
    rows = series_rows(t['name'], day)
    if rows is None:
        return None, f'{t["name"]}: 모르는 이름'
    if not rows:
        return None, f'{t["name"]}: 풀에 값 없음'
    if rows[-1][0] < day and t['f'] != 'level':
        return None, f'{t["name"]}: {day} 값 아직 없음'
    last = _at(rows, day)
    if t['f'] == 'level':
        return OPS[t['op']](last[1], t['value']), round(last[1], 4)
    r0 = _at(rows, ref)
    if not r0 or not r0[1]:
        return None, f'{t["name"]}: 기준일 {ref} 값 없음'
    x = (last[1] / r0[1] - 1) * 100
    if t['f'] == 'rel':
        vr = series_rows(t['vs'], day)
        if not vr:
            return None, f'{t["vs"]}: 모르는 이름·값 없음'
        a, b = _at(vr, ref), _at(vr, day)
        if not a or not b or not a[1]:
            return None, f'{t["vs"]}: 날짜 값 없음'
        x -= (b[1] / a[1] - 1) * 100
    return OPS[t['op']](x, t['value']), round(x, 4)


def eval_rule(rule, day, ref, cards_dir=None):
    """→ (참|거짓|None, 사유). 세 값 논리 — 그리고에서 거짓 하나면 거짓, 또는에서 참 하나면 참."""
    try:
        tree = parse(rule)
    except ValueError as e:
        return None, str(e)
    groups = []
    whys = []
    for terms in tree:
        vals = []
        for t in terms:
            ok, info = eval_term(t, day, ref, cards_dir)
            vals.append(ok)
            whys.append(f'{t["f"]}({t["name"]}{"," + t["vs"] if t["vs"] else ""}){t["op"]}{t["value"]:g}: {info}')
        groups.append(False if any(v is False for v in vals) else (True if all(v is True for v in vals) else None))
    if any(g is True for g in groups):
        return True, ' · '.join(whys)
    if all(g is False for g in groups):
        return False, ' · '.join(whys)
    return None, ' · '.join(whys)


MAX_AHEAD_D = 92   # 면 확인일 상한 3개월(final.md 10절 — 석스님 12/9 17:09, 기본 2개월)


def horizon_err(fr):
    """next_check가 기준일(updated·born)에서 3개월 넘게 앞이면 거부 사유, 아니면 None."""
    day = str(fr.get('next_check') or '')[:10]
    ref = str(fr.get('updated') or fr.get('born') or '')[:10]
    try:
        gap = (dt.date.fromisoformat(day) - dt.date.fromisoformat(ref)).days
    except ValueError:
        return None
    return f'next_check {day}가 기준일 {ref}에서 {gap}일 — 앞보기 상한 3개월({MAX_AHEAD_D}일) 넘음(거부, 3개월 안으로 다시 잡을 것)' if gap > MAX_AHEAD_D else None


def score_frame(fr, today, cards_dir=None):
    """확인일이 지났으면 채점 줄 하나(dict), 아니면 None. 확인일이 3개월 넘게 앞인 면은 채점하지 않고 거부 줄."""
    day = str(fr.get('next_check') or '')[:10]
    if not day or fr.get('state') == '버림':
        return None
    ref = str(fr.get('updated') or fr.get('born') or '')[:10]
    err = horizon_err(fr)
    if err:
        return {'kind': 'frame-reject', 'frame': fr.get('id'), 'rev': fr.get('rev'), 'next_check': day, 'ref': ref, 'at': today, 'why': err}
    if day >= today:
        return None
    rows = []
    for sc in fr.get('scenarios') or []:
        p = sc.get('p')
        rule = sc.get('rule') or ''
        if not rule.strip():
            rows.append({'s': sc.get('s'), 'p': p, 'truth': None, 'state': '판정 불가', 'why': 'rule 빈칸'})
            continue
        t, why = eval_rule(rule, day, ref, cards_dir)
        r = {'s': sc.get('s'), 'p': p, 'truth': t, 'state': '채점 완료' if t is not None else '판정 불가', 'why': why[:300]}
        if t is not None and isinstance(p, (int, float)):
            r['brier'] = round((float(p) - (1 if t else 0)) ** 2, 4)
        rows.append(r)
    out = {'kind': 'frame-score', 'frame': fr.get('id'), 'rev': fr.get('rev'), 'next_check': day, 'ref': ref, 'at': today, 'scenarios': rows}
    ps = [r['p'] for r in rows if isinstance(r.get('p'), (int, float))]
    if ps and abs(sum(ps) - 1) > 0.02:
        out['note'] = f'확률 합 {sum(ps):.2f} — 1이 아님(갈래가 결과를 다 덮지 않거나 겹침)'
    truths = [r['truth'] for r in rows]
    if rows and all(t is not None for t in truths):
        k = sum(1 for t in truths if t)
        if k == 1 and len(ps) == len(rows):
            out['brier_multi'] = round(sum((r['p'] - (1 if r['truth'] else 0)) ** 2 for r in rows), 4)
        else:
            out['note'] = (out.get('note', '') + ' · ' if out.get('note') else '') + ('참인 갈래 없음(빈틈)' if k == 0 else f'참인 갈래 {k}개(겹침)') + ' — 여러 갈래 점수 비움'
    return out


def run(fdir, today=None, write=True):
    today = today or dt.datetime.now(KST).strftime('%Y-%m-%d')
    path = os.path.join(fdir, 'scores.jsonl')
    done = set()
    if os.path.exists(path):
        for ln in open(path, encoding='utf-8'):
            try:
                r = json.loads(ln)
                done.add((r.get('frame'), r.get('next_check')))
            except ValueError:
                pass
    cards_dir = os.path.join(os.path.dirname(os.path.abspath(fdir)), 'thesis')
    new = []
    for p in sorted(glob.glob(os.path.join(fdir, '*.json'))):
        try:
            fr = json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if not isinstance(fr, dict) or not fr.get('id'):
            continue
        r = score_frame(fr, today, cards_dir)
        if r and (r['frame'], r['next_check']) not in done:
            new.append(r)
            done.add((r['frame'], r['next_check']))
    if write and new:
        with open(path, 'a', encoding='utf-8') as fh:
            for r in new:
                fh.write(json.dumps(r, ensure_ascii=False) + '\n')
    return new


def seed(fdir):
    """씨앗 면 시나리오에 빈 rule 칸('' — 첫 인뎁스가 채움). 이미 있으면 그대로. → 고친 파일 수"""
    n = 0
    for p in sorted(glob.glob(os.path.join(fdir, '*.json'))):
        try:
            fr = json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if not isinstance(fr, dict) or not isinstance(fr.get('scenarios'), list):
            continue
        ch = False
        for sc in fr['scenarios']:
            if isinstance(sc, dict) and 'rule' not in sc:
                sc['rule'] = ''
                ch = True
        if ch:
            json.dump(fr, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            n += 1
    return n


def public_summary(fdir):
    """공개 성적표용 숫자만(이름·주장 없음). 장부가 없으면 None."""
    path = os.path.join(fdir, 'scores.jsonl')
    frames = [p for p in glob.glob(os.path.join(fdir, '*.json'))]
    if not frames and not os.path.exists(path):
        return None
    rows = []
    if os.path.exists(path):
        for ln in open(path, encoding='utf-8'):
            try:
                rows.append(json.loads(ln))
            except ValueError:
                pass
    rej = {r.get('frame') for r in rows if r.get('kind') == 'frame-reject'}
    rows = [r for r in rows if r.get('kind') != 'frame-reject']
    sc = [s for r in rows for s in r.get('scenarios') or []]
    bb = [s['brier'] for s in sc if s.get('brier') is not None]
    bm = [r['brier_multi'] for r in rows if r.get('brier_multi') is not None]
    no_rule = 0
    for p in frames:
        try:
            fr = json.load(open(p, encoding='utf-8'))
            no_rule += sum(1 for s in fr.get('scenarios') or [] if not str(s.get('rule') or '').strip())
        except (OSError, ValueError, AttributeError):
            pass
    return {'frames': len(frames), 'checks': len(rows), 'rejected_horizon': len(rej), 'scenarios_scored': len(bb), 'undecidable': sum(1 for s in sc if s.get('truth') is None),
            'brier_binary': round(sum(bb) / len(bb), 4) if bb else None, 'brier_multi': round(sum(bm) / len(bm), 4) if bm else None,
            'gap_or_overlap': sum(1 for r in rows if 'note' in r and ('빈틈' in r['note'] or '겹침' in r['note'])),
            'rule_blank': no_rule, '참고': True,
            'about': '판단 장부 시나리오 rule 채점(비공개 장부의 숫자만). rule_blank = 아직 식이 없는 시나리오 수(채점 불가)'}


def selftest():
    import tempfile
    import numfill
    import prices
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, 'prices', 'bars'))

    def bars(sym, f):
        d, rs, i = dt.date(2026, 6, 1), [], 0
        while d <= dt.date(2026, 12, 31):
            if d.weekday() < 5:
                i += 1
                rs.append({'date': d.isoformat(), 'open': None, 'high': None, 'low': None, 'close': f(i), 'adjclose': f(i), 'volume': 1, 'div': 0, 'split': 0})
            d += dt.timedelta(days=1)
        prices.write_bars(os.path.join(tmp, 'prices', 'bars', prices.fname(sym) + '.csv'), rs)
    bars('MU', lambda i: 100.0 + i)
    bars('SMH', lambda i: 100.0 + 0.2 * i)
    numfill.use_fixture(tmp)
    assert len(parse('px:MU>1 & chg(px:MU)>0 | rel(px:MU,px:SMH)<0')) == 2
    assert parse('line(L-mem-1)')[0][0] == {'f': 'line', 'name': 'L-mem-1', 'vs': None, 'op': '==', 'value': 1.0}
    st = {'L-a': {'state': '켜짐'}, 'L-b': {'state': '꺼짐'}, 'L-c': {'state': '자료 없음'}}
    assert eval_line_rule('line(L-a)==1 & line(L-b)==0', st) is True
    assert eval_line_rule('line(L-c)==1 | line(L-b)==1', st) is None
    assert eval_line_rule('line(L-b) | line(L-a)==0', st) is False
    for bad in ('', 'px:MU >> 3', 'rel(px:MU)>0'):
        try:
            parse(bad)
            raise AssertionError(bad)
        except ValueError:
            pass
    ok, why = eval_rule('chg(px:MU)>0 & rel(px:MU,px:SMH)>0', '2026-12-18', '2026-12-11')
    assert ok is True, why
    ok, why = eval_rule('chg(px:MU)<0 | px:NOPE>1', '2026-12-18', '2026-12-11')
    assert ok is None and ('모르는 이름' in why or '값 없음' in why), why
    ok, _ = eval_rule('chg(px:MU)<0 & px:NOPE>1', '2026-12-18', '2026-12-11')
    assert ok is False
    fdir = os.path.join(tmp, 'ledger', 'frames')
    os.makedirs(fdir)
    os.makedirs(os.path.join(tmp, 'ledger', 'thesis'))
    json.dump({'axis': 'ai', 'made': '2026-12-18T06:45+09:00', 'indicators': [{'id': 'capex_ocf', 'value': 0.8}]},
              open(os.path.join(tmp, 'ledger', 'thesis', 'ai.json'), 'w'))
    fr = {'id': 'F-x', 'rev': 1, 'updated': '2026-12-11', 'next_check': '2026-12-18', 'state': '살아 있음',
          'scenarios': [{'s': '기본', 'p': 0.55, 'rule': 'chg(px:MU)>0 & ai.capex_ocf<1.0'},
                        {'s': '강세', 'p': 0.25, 'rule': 'chg(px:MU)>20'},
                        {'s': '깨짐', 'p': 0.20, 'rule': 'chg(px:MU)<=0'}]}
    json.dump(fr, open(os.path.join(fdir, 'F-x.json'), 'w'))
    json.dump({'id': 'F-seed', 'scenarios': [{'s': '기본'}, {'s': '깨짐', 'rule': 'x>1'}]}, open(os.path.join(fdir, 'F-seed.json'), 'w'))
    assert seed(fdir) == 1 and seed(fdir) == 0
    assert json.load(open(os.path.join(fdir, 'F-seed.json')))['scenarios'][0]['rule'] == ''
    new = run(fdir, today='2026-12-19')
    r = [x for x in new if x['frame'] == 'F-x'][0]
    assert [s['truth'] for s in r['scenarios']] == [True, False, False], r
    assert abs(r['brier_multi'] - ((0.45) ** 2 + 0.25 ** 2 + 0.2 ** 2)) < 1e-6, r
    assert run(fdir, today='2026-12-20') == []   # 같은 확인일은 한 번만
    s = public_summary(fdir)
    assert s['frames'] == 2 and s['checks'] == 1 and s['rule_blank'] == 1, s
    far = {'id': 'F-far', 'rev': 1, 'updated': '2026-12-11', 'next_check': '2027-06-01', 'scenarios': []}
    r = score_frame(far, '2026-12-12')
    assert r and r['kind'] == 'frame-reject' and '3개월' in r['why'], r          # 확인일 3개월 넘음 → 거부
    assert horizon_err(dict(far, next_check='2027-02-10')) is None                 # 2개월 = 기본, 통과
    print('frame_score selftest 통과')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['selftest']:
        selftest()
    elif a[:1] == ['check']:
        try:
            print(json.dumps(parse(a[1]), ensure_ascii=False))
        except ValueError as e:
            print('틀림:', e)
            sys.exit(1)
    elif a[:1] in (['run'], ['seed']):
        d = a[a.index('--dir') + 1]
        if not os.path.isdir(d):
            print(f'{d} 없음 — 할 일 없음')
            sys.exit(0)
        if a[0] == 'seed':
            print('빈 rule 칸 넣은 면', seed(d))
        else:
            new = run(d, a[a.index('--today') + 1] if '--today' in a else None)
            print('채점한 면', len(new), json.dumps(public_summary(d), ensure_ascii=False))
    else:
        print(__doc__)
