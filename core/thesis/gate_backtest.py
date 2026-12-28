#!/usr/bin/env python3
"""장기기억이 저절로 굳는 문턱 넷을 지난 자료로 돌려 견주기 (2026-12-25 a-takeover, 편지 a-takeover/inbox/20261225-1054).

실제 core/thesis/memory·lines.json은 건드리지 않는다 — memory.P·lines.LINES·요청·석코노미 후보 경로를 임시 폴더로 바꿔
하루씩 scan → decay → replay(밤 재생 몸통)를 돌린다. 공동 풀만 읽음(rows_of(name, asof)가 그날까지만 자름).

조합(--cfg):
  now      지금 문턱(REPLAY_S 3·날 3·출처 1·SINGLE_SRC_FORMAL) + 같은 바구니 쌍 그대로(12/25 고침 전)
  days2    날 2(나머지 now)
  shadow1  출처 한 갈래도 그림자 문턱(SINGLE_SRC_FORMAL 끔)
  nobasket 지금 문턱 + ETF·구성종목(같은 바구니) 통계 쌍 뺌(12/25 고침 = 지금 코드)

    LEDGER_DIR=… python3 core/thesis/gate_backtest.py run --cfg now --since 2025-06-01 --until 2026-12-20 --out /tmp/gb-now.json
    python3 core/thesis/gate_backtest.py report /tmp/gb-*.json --md core/b/results/2026-12-25/brain-gate-backtest.md --json core/b/results/2026-12-25/brain-gate-backtest.json
    python3 core/thesis/gate_backtest.py selftest

뒤 8주 적중(gate 판정 기준의 간이판): 통과일 다음 날부터 56일 동안 날마다 x의 20관측 변화 부호 × 고리 부호가
y의 '시차 관측 뒤' 변화 부호와 같으면 적중. 표본이 8개 미만이거나 끝이 자료 끝을 넘으면 '덜 익음'.
거짓 통과율: 무작위 쌍 M5(core/thesis/memory/m5.json, 실제 풀 무관 쌍 1,000개) — 그림자 문턱 0.088, 공식 문턱 0.05를
그 조합에서 시험 간 흔적의 출처 갈래 비율로 섞는다(같은 문이라 다시 재지 않음).
"""
import argparse
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import memory as M  # noqa: E402
import lines as L  # noqa: E402

CFGS = {
    'now': dict(days=3, single_formal=True, basket=True),
    'days2': dict(days=2, single_formal=True, basket=True),
    'shadow1': dict(days=3, single_formal=False, basket=True),
    'nobasket': dict(days=3, single_formal=True, basket=False),
}
LABEL = {'now': '지금(날 3·출처 1·한 갈래 공식 p≤0.05)', 'days2': '날 2', 'shadow1': '한 갈래도 그림자 문턱(p≤0.09)',
         'nobasket': '지금 + ETF·구성종목 쌍 뺌'}
FOLLOW_D = 56


def _sandbox(tmp):
    M.P = {k: os.path.join(tmp, os.path.basename(v)) for k, v in M.P.items()}
    M.REQ_DIR, M.OUT_DIR = os.path.join(tmp, 'req'), os.path.join(tmp, 'out')
    M.SEOKONOMY_CAND = os.path.join(tmp, 'cand')
    src = L.LINES
    L.LINES = os.path.join(tmp, 'lines.json')
    L.STATUS = os.path.join(tmp, 'lines_status.json')
    doc = L.load_json(src, {}) or {}
    doc['lines'] = [ln for ln in doc.get('lines') or [] if ln.get('origin') != 'memory']   # 기억이 낸 고리는 빼고 시작
    json.dump(doc, open(L.LINES, 'w'), ensure_ascii=False)


def run(cfg, since, until, out, step=1):
    c = CFGS[cfg]
    tmp = tempfile.mkdtemp(prefix=f'gb-{cfg}-')
    _sandbox(tmp)
    M.REPLAY_DAYS = c['days']
    M.SINGLE_SRC_FORMAL = c['single_formal']
    if c['basket']:
        M.same_basket = lambda a, b: False   # 12/25 고침 전처럼 같은 바구니 쌍도 흔적으로
    d, end = dt.date.fromisoformat(since), dt.date.fromisoformat(until)
    passed, tests, errs, t0, n = [], [], [], time.time(), 0
    while d <= end:
        D = d.isoformat()
        try:
            M.init_long(D)
            M.scan(D)
            M.decay(D)
            buf0 = {t['key']: t for t in M.load_short()}
            rp = M.replay(D)
            for k in rp.get('tested') or []:
                tr = buf0.get(k) or {}
                srcs = sorted({x for _, x in tr.get('hits') or []})
                tests.append({'day': D, 'key': k, 'srcs': srcs, 'basket': _basket(tr)})
            doc = L.load_json(L.LINES, {})
            for lid in rp.get('passed') or []:
                ln = next((x for x in doc.get('lines') or [] if x.get('id') == lid), None)
                if ln:
                    passed.append({'id': lid, 'day': D, 'from': ln['from'], 'to': ln['to'], 'sign': ln.get('sign'), 'lag': ln.get('lag'),
                                   'p': ((ln.get('memory') or {}).get('gate') or {}).get('p'),
                                   'sources': (ln.get('memory') or {}).get('sources'),
                                   'basket': _basket({'a': ln['from'], 'b': ln['to']})})
        except Exception as e:  # noqa: BLE001 — 하루 실패가 전체를 끊지 않게, 셈에 남김
            errs.append({'day': D, 'err': f'{type(e).__name__}: {str(e)[:120]}'})
        n += 1
        if n % 5 == 0 or d >= end:   # 중간 저장 — 시간 초과로 끊겨도 거기까지는 셈에 씀(12/25 15→5: 서버 12분에 다 못 감)
            print(f'[{cfg}] {D} 시험 {len(tests)} 통과 {len(passed)} 오류 {len(errs)} {time.time() - t0:.0f}초', flush=True)
            json.dump({'cfg': cfg, 'label': LABEL[cfg], 'since': since, 'until': D, 'step': step, 'sec': round(time.time() - t0),
                       'tests': tests, 'passed': passed, 'errors': errs[:50], 'n_errors': len(errs), 'partial': d < end},
                      open(out, 'w'), ensure_ascii=False, indent=1)
        d += dt.timedelta(days=step)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'[{cfg}] 끝 — 시험 {len(tests)} 통과 {len(passed)} 오류 {len(errs)}', flush=True)


_ORIG_BASKET = M.same_basket


def _basket(tr):
    return bool(tr.get('a') and tr.get('b') and _ORIG_BASKET(tr['a'], tr['b']))


LAG_OBS = {'1주': 5, '4주': 20, '8주': 40, '3개월': 60}


def follow_hit(ln, asof):
    """통과 뒤 56일 간이 적중 → (적중 수, 표본 수) 또는 None(덜 익음·자료 없음)."""
    lag = LAG_OBS.get(ln.get('lag'), None)
    if lag is None:
        try:
            lag = int(str(ln.get('lag')).replace('영업일', ''))
        except ValueError:
            return None
    rx, ry = L.rows_of(ln['from'], asof), L.rows_of(ln['to'], asof)
    if not rx or not ry:
        return None
    dx, dy = L.is_diff(ln['from']), L.is_diff(ln['to'])
    sg = 1 if ln.get('sign') == '+' else -1
    d0 = ln['day']
    d1 = (dt.date.fromisoformat(d0) + dt.timedelta(days=FOLLOW_D)).isoformat()
    hit = tot = 0
    for i in range(M.TEST_CHG, len(rx)):
        d, v = rx[i]
        if not (d0 < d <= d1):
            continue
        b0 = rx[i - M.TEST_CHG][1]
        xv = v - b0 if dx else (v / b0 - 1 if b0 else None)
        y0 = L._last_le(ry, d)
        yi = next((k for k, r in enumerate(ry) if r[0] > d), None)
        if xv is None or not xv or y0 is None or yi is None or yi + lag - 1 >= len(ry):
            continue
        y1 = ry[yi + lag - 1][1]
        yv = y1 - y0[1] if dy else (y1 / y0[1] - 1 if y0[1] else None)
        if not yv:
            continue
        tot += 1
        hit += (xv * sg > 0) == (yv > 0)
    # 12/25 아스트라: 56일 신호 창 + 마지막 신호의 시차 결과까지 자료가 있어야 익음(창이 asof를 넘으면 덜 익음)
    last_need = (dt.date.fromisoformat(d1) + dt.timedelta(days=int(lag * M.DAILY_GAP) + 3)).isoformat()
    if last_need > asof or not ry or ry[-1][0] < last_need:
        return None
    return (hit, tot) if tot >= 8 else None


def report(files, md, js, asof):
    m5 = L.load_json(os.path.join(HERE, 'memory', 'm5.json'), {}) or {}
    # 12/25 아스트라: 두 스키마(m5_real·gate.m5) 다 읽고, 없으면 조용히 기본값 대신 '없음'을 표에 남김
    f_sh = (m5.get('adopted_p_shadow_0.09') or {}).get('mean') or m5.get('new_shadow_pass')
    f_fo = m5.get('formal_p0.05_halves') or m5.get('new_formal_p_pass')
    m5_src = 'memory/m5.json' if f_sh is not None and f_fo is not None else '없음 — 기본값 0.088·0.05'
    f_sh, f_fo = f_sh if f_sh is not None else 0.088, f_fo if f_fo is not None else 0.05
    rows = []
    for f in files:
        r = json.load(open(f, encoding='utf-8'))
        c = CFGS[r['cfg']]
        tests, passed = r['tests'], r['passed']
        single = sum(1 for t in tests if len(t.get('srcs') or []) < 2)
        share = single / len(tests) if tests else 0
        fpr = share * (f_fo if c['single_formal'] else f_sh) + (1 - share) * f_sh
        uniq = {(p['from'], p['to']) for p in passed}
        hits = [follow_hit(p, asof) for p in passed]
        ripe = [h for h in hits if h]
        hr = sum(h for h, _ in ripe) / sum(t for _, t in ripe) if ripe else None
        lab = r['label'] + (f" (중간까지 {r['until']})" if r.get('partial') else '')
        rows.append({'cfg': r['cfg'], 'label': lab, 'tests': len(tests), 'single_src_share': round(share, 3), 'passed': len(passed), 'passed_unique': len(uniq),
                     'passed_unique_nonbasket': len({(p['from'], p['to']) for p in passed if not p.get('basket')}),
                     'complete': not r.get('partial') and r['n_errors'] == 0,
                     'passed_basket': sum(1 for p in passed if p.get('basket')), 'ripe': len(ripe),
                     'follow8w_hit': None if hr is None else round(hr, 3), 'false_pass_est': round(fpr, 4), '_fpr': fpr,
                     'errors': r['n_errors'], 'sec': r['sec'], 'lines': passed})
    # 12/25 아스트라: 반올림 전 값으로 판정, 완주·오류 0만 후보, 고유 쌍(바구니 뺀)으로 셈
    ok = [x for x in rows if x['_fpr'] <= 0.05 and x['complete']]
    best = max(ok, key=lambda x: (x['passed_unique_nonbasket'], x['follow8w_hit'] or 0)) if ok else None
    if best:
        rec = f"거짓 통과 5% 안에서 굳는 고리를 가장 많이 내는 것: {best['label']}(고유 쌍 {best['passed_unique']}, 바구니 뺀 {best['passed_unique_nonbasket']})"
    else:
        near = sorted([x for x in rows if x['complete']], key=lambda x: (x['_fpr'], -x['passed_unique_nonbasket']))
        rec = ('거짓 통과 5% 안에 드는 완주 조합 없음 — 출처 둘 이상 흔적은 어느 조합이든 그림자 문턱(M5 0.088)이라 섞으면 5%를 넘음. '
               + (f"가장 가까운 것: {near[0]['label']}(추정 {near[0]['_fpr']:.2%}, 고유 쌍 바구니 뺀 {near[0]['passed_unique_nonbasket']})" if near else '완주한 조합도 없음'))
    for x in rows:
        x.pop('_fpr', None)
    out = {'m5_src': m5_src, 'made': dt.datetime.now(M.KST).isoformat(timespec='minutes'), 'asof': asof, 'm5': {'shadow': f_sh, 'formal': f_fo},
           'rows': rows, 'recommend': rec}
    if js:
        os.makedirs(os.path.dirname(js), exist_ok=True)
        json.dump(out, open(js, 'w'), ensure_ascii=False, indent=1)
    lines = ['# 장기기억 굳는 문턱 넷 — 지난 자료로 견주기 (a-takeover, 편지 20261225-1054)', '',
             f"기간 {rows[0]['label'] and json.load(open(files[0]))['since']}~{json.load(open(files[0]))['until']} · 하루씩 scan→decay→replay(임시 폴더, 실제 기억 안 건드림) · 공동 풀만.", '',
             '| 조합 | 시험 간 수 | 한 갈래 비율 | 통과(번) | 고유 쌍 | 바구니 뺀 고유 쌍 | 뒤 8주 익은 수 | 뒤 8주 같은 방향 비율 | 거짓 통과(추정) | 완주 |',
             '|---|---|---|---|---|---|---|---|---|---|']
    for x in rows:
        lines.append(f"| {x['label']} | {x['tests']} | {x['single_src_share']:.0%} | {x['passed']} | {x['passed_unique']} | {x['passed_unique_nonbasket']} | {x['ripe']} | "
                     f"{'—' if x['follow8w_hit'] is None else format(x['follow8w_hit'], '.0%')} | {x['false_pass_est']:.2%} | {'예' if x['complete'] else '아니오(오류 ' + str(x['errors']) + ')'} |")
    lines += ['', f'**권고**: {rec}', '',
              f"- 거짓 통과는 무작위 쌍 M5(memory/m5.json: 그림자 {f_sh}, 공식 {f_fo})를 그 조합의 한 갈래 비율로 섞은 추정 — 다시 재지 않음.",
              '- 뒤 8주 적중은 간이판(20관측 변화 부호 × 고리 부호 = 시차 뒤 변화 부호, 날마다, 표본 8 미만·자료 끝 넘으면 덜 익음). 동전 50%가 기준.',
              '- **한계(아스트라 반론 12/25, 이번 표에 못 고침)**: ① 통과 = 그림자 후보 첫 통과까지 — 모의에 기전·맞수 한 줄 채우기가 없어 공식 승격은 못 셈. ② 사람 고리·판(frames)·종목 모집단은 지금 것을 과거에 씀(수치만 그날까지 자름) — 역사 성능이 아니라 지금 틀로 지난 수치를 다시 돈 것. ③ 카드·탐사 흔적이 7일 창에서 같은 자료를 날마다 다시 세어 날 2·3의 차이가 독립 증거 날수보다 실행 횟수에 가까울 수 있음. ④ 거짓 통과는 단발 문 M5를 섞은 추정 — scan 선별·반복 시험까지 포함한 전체 절차의 귀무 모의는 아님. ⑤ 뒤 8주는 20관측 변화 부호 간이판(고리의 tf·trigger 안 씀), 겹치는 표본이라 독립 8개가 아님.',
              '- 그래서 이 표는 **문턱을 바꿀 근거가 아니라 다음 검증의 출발점**: 바꾸기 전 ③ 독립 증거 날수(사건 id·관측일로 한 번만), ④ 전체 절차 귀무 모의를 먼저.',
              '- 문턱은 바꾸지 않음(A가 아스트라 검증과 함께 적용). 종목 비중·계좌 없음.']
    if md:
        os.makedirs(os.path.dirname(md), exist_ok=True)
        open(md, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


def selftest():
    tests = [{'srcs': ['comove']}, {'srcs': ['card', 'comove']}]
    tmp = tempfile.mkdtemp()
    for cfg in ('now', 'shadow1'):
        json.dump({'cfg': cfg, 'label': LABEL[cfg], 'since': '2025-06-01', 'until': '2025-06-02', 'sec': 0, 'tests': tests,
                   'passed': [], 'n_errors': 0}, open(os.path.join(tmp, cfg + '.json'), 'w'))
    report([os.path.join(tmp, 'now.json'), os.path.join(tmp, 'shadow1.json')], os.path.join(tmp, 'r.md'), os.path.join(tmp, 'r.json'), '2026-12-24')
    r = json.load(open(os.path.join(tmp, 'r.json')))
    now, sh = r['rows']
    assert abs(now['false_pass_est'] - (0.5 * 0.05 + 0.5 * 0.088)) < 1e-3, now
    assert abs(sh['false_pass_est'] - 0.088) < 1e-3, sh
    shutil.rmtree(tmp, ignore_errors=True)
    print('gate_backtest selftest 통과')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd')
    a = sub.add_parser('run')
    a.add_argument('--cfg', required=True, choices=list(CFGS))
    a.add_argument('--since', default='2025-06-01')
    a.add_argument('--until', default='2026-12-20')
    a.add_argument('--step', type=int, default=1)
    a.add_argument('--out', required=True)
    b = sub.add_parser('report')
    b.add_argument('files', nargs='+')
    b.add_argument('--md')
    b.add_argument('--json')
    b.add_argument('--asof', default=dt.date.today().isoformat())
    sub.add_parser('selftest')
    x = ap.parse_args()
    if x.cmd == 'run':
        run(x.cfg, x.since, x.until, x.out, x.step)
    elif x.cmd == 'report':
        report(x.files, x.md, x.json, x.asof)
    else:
        selftest()
