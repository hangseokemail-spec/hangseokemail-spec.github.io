#!/usr/bin/env python3
"""뇌 로직 월간 회차 — 판정은 한 달마다, 앞보기는 기본 2개월·최대 3개월 (D-hq-2026-12-09-5, final.md 10절).

석스님 12/9 17:09 "판정은 1달 단위로 하고 앞을 보는건 최대 3개월..어지간하면 2달이야 … 1달 1달 보면서 실제와 떨어진 기준은 수정해 가면서".

- 회차: 1회차 2027-01-13, 2회차 2027-02-12, 3회차 2027-03-12, 그 뒤 매달 12일. 동결 2026-12-15~2027-01-15(날짜 원본 core/brief/rules_by_date.json brain_freeze).
  1회차 창 = 동결 시작일(그날 포함)~1/13, 2회차부터 = 직전 판정일 다음 날~판정일. 판정일(1/13)과 동결 끝(1/15)은 따로 — 1/14·1/15는 동결 유지·고칠 후보 사전등록.
- 지표는 날마다 평균하지 않는다 — 회차 창 안 원래 분자·분모로 다시 센다(brain_metrics.brief_metrics(since=창 시작)). 장부가 없으면 창 마지막 날 기록값.
- 회차마다 '그때까지 익은 라벨'로 정식 판정:
    1회차  — '해가 없나' 중심: M1·M5·M9 정식, M2·M4·M6은 1주(y5) 라벨, M3·M7은 참고(4주 라벨 일부만 익음).
    2회차~ — 4주(Y4) 라벨 정식: M2·M3·M4·M7(4주).
    3회차~ — 8주(Y8) 라벨도 정식: M7(8주 ≤50%, 옛 '13주' 문턱을 8주로 — 13주는 '최대' 칸 기록만).
- 고치는 방식: 문턱을 못 넘은 항만, 한 회차에 최대 3항(원인 섞임 막기). 항마다 전 값·후 값·이유 한 줄 → 결정 장부.
  다음 회차는 '지난 회차에 고친 것이 나아졌나'를 먼저 본다.

    python3 core/thesis/brain_rounds.py plan [--upto 2027-06-30]       # 회차표
    python3 core/thesis/brain_rounds.py which --date 2027-02-01         # 그날 속한 회차·익은 라벨
    python3 core/thesis/brain_rounds.py report --n 1 [--date …] [--preempt L/digest/preempt.jsonl]
        → core/thesis/brain_metrics/rounds/<n>회차.md (brain_metrics/<날짜>.json 평균 + 선점 라벨 요약 + 고칠 후보 빈 표)
    python3 core/thesis/brain_rounds.py selftest

토큰 0. 화면·지면 변화 0(판정 보고만).
"""
import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
METRICS_DIR = os.path.join(HERE, 'brain_metrics')
ROUNDS_DIR = os.path.join(METRICS_DIR, 'rounds')
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'brief', 'tools'))
import edrules  # noqa: E402
_FZ = edrules.row('brain_freeze', edrules.since('brain_freeze', 'freeze')) or {}
FREEZE_START = _FZ.get('from') or '2026-12-15'     # 동결 시작(그날 포함)
FREEZE_END = _FZ.get('until') or '2027-01-15'      # 동결 끝 — 1회차 판정일(1/13)과 따로
FIRST = ['2027-01-13', '2027-02-12', '2027-03-12']   # final.md 10절 그대로, 그 뒤 매달 12일
MAX_FIX = 3
MAX_AHEAD_D = 92     # 앞보기 상한 3개월(고리 lag·면 next_check·예측 기한 공통)
DEFAULT_AHEAD_D = 61  # 기본 2개월
PUBS = ('brief', 'seokonomy')
METRICS = tuple(f'M{i}' for i in range(1, 10))

# 회차별 지표 지위 — '정식' / 'y5'(1주 라벨로 정식) / '참고' / '수집'
STATUS = {
    1: {'M1': '정식', 'M2': 'y5', 'M3': '참고', 'M4': 'y5', 'M5': '정식', 'M6': 'y5', 'M7': '참고', 'M8': '수집', 'M9': '정식'},
    2: {'M1': '정식', 'M2': '정식', 'M3': '정식', 'M4': '정식', 'M5': '정식', 'M6': '정식', 'M7': '정식(4주)', 'M8': '수집', 'M9': '정식'},
    3: {'M1': '정식', 'M2': '정식', 'M3': '정식', 'M4': '정식', 'M5': '정식', 'M6': '정식', 'M7': '정식(4주·8주)', 'M8': '수집', 'M9': '정식'},
}
THRESH = {   # final.md 5절 표(13주 → 8주, 10절)
    'M1': '1~3위 이미 알려짐 비율 ≤ 옛 − 15%p', 'M2': 'y=1 중앙 리드 > 0 & ≥ 옛 + 2거래일', 'M3': '1~3위 선점 적중률 ≥ 옛 + 0.10 & ≥ 확산순',
    'M4': '지킴 줄 P@3 ≥ 옛 − 0.05', 'M5': '빠른 트랙 거짓 통과 ≤ 0.10', 'M6': '놓침 — 옛보다 2건 이상 더 놓치면 되돌림',
    'M7': '선점 구제 헛짚음률 4주 ≤ 60%, 8주 ≤ 50%', 'M8': 'K 아래 1/3 대 위 1/3(수집만)', 'M9': '분량 ±10%·7~12건 / 월 10달러 / 작업 성공 95%',
}


def _d(s):
    return dt.date.fromisoformat(str(s)[:10])


def round_date(n):
    """n회차 판정일(YYYY-MM-DD)."""
    if n < 1:
        raise ValueError('회차는 1부터')
    if n <= len(FIRST):
        return FIRST[n - 1]
    y, m = 2027, 3 + (n - len(FIRST))
    y += (m - 1) // 12
    m = (m - 1) % 12 + 1
    return f'{y:04d}-{m:02d}-12'


def plan(upto):
    out, n = [], 1
    while round_date(n) <= upto:
        out.append(round_info(n))
        n += 1
    return out


def labels_ripe(n):
    """그 회차에 정식으로 쓰는 사후 중요도 창."""
    return ['y5'] if n == 1 else (['y5', 'Y4'] if n == 2 else ['y5', 'Y4', 'Y8'])


def round_info(n):
    st = STATUS[min(n, 3)]
    if n == 1:
        start, incl = FREEZE_START, True                 # 첫 회차는 동결 시작일 포함
    else:
        start, incl = round_date(n - 1), False           # 그 뒤는 직전 판정일 다음 날부터
    return {'n': n, 'date': round_date(n), 'window': [start, round_date(n)], 'start_incl': incl,
            'first_day': start if incl else (_d(start) + dt.timedelta(days=1)).isoformat(),
            'freeze_end': FREEZE_END if n == 1 else None,
            'focus': '해가 없나' if n == 1 else ('4주 라벨' if n == 2 else '4주·8주 라벨'),
            'labels': labels_ripe(n), 'status': st, 'max_fix': MAX_FIX, 'check_prev_fix': n > 1}


def which(date):
    """그날 판정 기준이 되는 다음 회차(동결 전이면 1회차)."""
    n = 1
    while round_date(n) < str(date)[:10]:
        n += 1
    return round_info(n)


def check_fixes(fixes):
    """고칠 후보 목록 검사 — 최대 3항, 항마다 metric·what·before·after·why. → 오류 목록."""
    errs = []
    if len(fixes) > MAX_FIX:
        errs.append(f'한 회차에 고치는 항은 최대 {MAX_FIX}개(지금 {len(fixes)})')
    for i, f in enumerate(fixes, 1):
        for k in ('metric', 'what', 'before', 'after', 'why'):
            if f.get(k) in (None, ''):
                errs.append(f'{i}번 {k} 비었음')
        if f.get('metric') and f['metric'] not in METRICS:
            errs.append(f'{i}번 metric은 M1~M9')
    return errs


def _main(v):
    """지표 칸 하나 → (대표 값, 옛 값, 통과). 칸은 dict({'new','old','pass',…}) 또는 숫자."""
    if isinstance(v, dict):
        main = v.get('new', v.get('rate'))
        return main, v.get('old'), v.get('pass')
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v, None, None
    return None, None, None


def metrics_window(first_day, end, mdir=METRICS_DIR, ledger=None):
    """회차 창 지표 — 장부가 있으면 원래 분자·분모로 다시 셈(brain_metrics.brief_metrics(since=first_day)),
    없으면 brain_metrics/<날짜>.json 중 창 안 마지막 날 값(지표는 동결 시작부터 누적이라 1회차는 그대로 맞음). → (창 안 기록 날 수, {발행물: {M: (값, 옛, 통과)}}, 출처)"""
    days = sorted(os.path.basename(p)[:10] for p in glob.glob(os.path.join(mdir, '????-??-??.json')))
    days = [d for d in days if first_day <= d <= end]
    if ledger:
        import brain_metrics as BM
        M, _ = BM.brief_metrics(BM.Paths(ledger=ledger), end, since=first_day)
        return len(days), {'brief': {m: _main(M.get(m)) for m in METRICS}, 'seokonomy': {m: (None, None, None) for m in METRICS}}, '다시 셈'
    doc = {}
    if days:
        try:
            doc = json.load(open(os.path.join(mdir, f'{days[-1]}.json'), encoding='utf-8'))
        except (OSError, ValueError):
            doc = {}
    return len(days), {pub: {m: _main((doc.get(pub) or {}).get(m)) for m in METRICS} for pub in PUBS}, (f'{days[-1]} 기록값' if days else '기록 없음')


def preempt_ripe(recs, n):
    """선점 채점 줄 → 회차에 익은 창별 y=1 비율·채움(라벨 있는 줄 비율). 13주(max)는 세지 않음."""
    out = {}
    for w in labels_ripe(n):
        got = [r['label'].get(w) for r in recs if isinstance(r.get('label'), dict)]
        filled = [x for x in got if x is not None]
        out[w] = {'n': len(got), 'filled': round(len(filled) / len(got), 3) if got else None, 'y1': sum(1 for x in filled if x == 1)}
    return out


def rooms_lines(path=None):
    """D-hq-2026-12-09-6 5번 — 회차마다 V항(논리 글)·지정 방 성적 한 줄씩(core/thesis/rooms_score.json, brain-preempt가 씀)."""
    doc = None
    try:
        doc = json.load(open(path or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rooms_score.json'), encoding='utf-8'))
    except (OSError, ValueError):
        pass
    if not doc or not doc.get('rooms'):
        return ['## 2-1. 논리 글·지정 방', '', '- (rooms_score.json 없음 — brain-preempt 뒤 생김)', '']
    rs = doc['rooms']
    vn = [r for r in rs if r.get('logic_ratio') is not None]
    if all('view_n' in r for r in vn):   # 분모 = view가 있는 카드(12/9 동료 검토 — 전체 카드로 가중하면 12/10 전 카드 많은 방이 커짐)
        tot = sum(r['view_n'] for r in vn)
        lr = round(sum(r['logic'] for r in vn) / tot, 3) if tot else None
    else:   # 옛 rooms_score.json
        tot = sum(r['cards'] for r in vn)
        lr = round(sum(r['logic_ratio'] * r['cards'] for r in vn) / tot, 3) if tot else None
    v3 = sum(r.get('view3_lead') or 0 for r in rs)
    oth = [r for r in rs if not r['pick'] and (r.get('scored') or 0) >= 3]   # rooms_score MIN_SCORED와 같은 기준
    sc = sum(r['scored'] for r in oth)
    oavg = round(sum(r['hit_rate'] * r['scored'] for r in oth) / sc, 3) if sc else None
    pk = ' · '.join(f"{r['room']} 카드 {r['cards']}·적중 {r.get('hit_rate')}·선점 {r.get('preempt')}" for r in rs if r['pick']) or '없음'
    al = ' · '.join(f"{a['room']} {a['weeks']}주" for a in doc.get('alert') or []) or '없음'
    return ['## 2-1. 논리 글·지정 방 (D-hq-2026-12-09-6)', '',
            f'- V항: 텔레그램 카드 논리 글(view 2↑) 비율 {lr} · view 3 전망(lead) {v3}건 — 기준일 {doc.get("asof")}',
            f'- 지정 방: {pk} / 다른 방 평균 적중 {oavg} · 4주 연속 부진 {al}(자동으로 빼지 않음 — 석스님께 보고)', '']


def _ledger_series(sid):
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'data'))
    import ledger
    r = ledger.get_series([sid])
    rows = r.get(sid) if isinstance(r, dict) else None
    out = []
    for x in rows or []:
        d, v = (x.get('date'), x.get('value', x.get('v'))) if isinstance(x, dict) else (x[0], x[1])
        if d and isinstance(v, (int, float)):
            out.append((str(d)[:10], float(v)))
    return sorted(out)


def c_watch_score(ledger_dir, start, end, series_fn=None):
    """C 변방 비공개 관찰(12/13 GPT 검토 결정 20) 채점 — L/digest/day/<작성일>/c_watch.json 전부를 보고,
    확인일 check_by가 이 회차(start < check_by ≤ end)에 든 관찰만 한 번 채점한다(작성일로 나누면 다음 회차에 빠짐 — 두 번째 시각 12/13).
    지표: 후속 계열 ind가 작성일 → check_by 사이 dir 방향으로 움직였나(맞음·틀림), 값이 없으면 미관측. 확인일이 아직이면 대기.
    업종 진입: 관찰의 sector가 확인일까지 대장 업종에 들었나는 sector_fn이 주어질 때만(없으면 '업종 미채점'으로 셈).
    스키마 오류(dir이 +/- 아님, check_by가 작성일 뒤 8주 밖·날짜 아님, ind 없음)와 파일·계열 조회 오류는 따로 센다. 숫자만 돌려준다."""
    series_fn = series_fn or _ledger_series
    out = {'n': 0, '맞음': 0, '틀림': 0, '미관측': 0, '대기': 0, '업종 미채점': 0, '스키마 오류': 0, '조회 오류': 0}
    for p in sorted(glob.glob(os.path.join(ledger_dir or '', 'digest', 'day', '????-??-??', 'c_watch.json'))):
        d = os.path.basename(os.path.dirname(p))
        if d > end:
            continue
        try:
            doc = json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError):
            out['조회 오류'] += 1
            continue
        for w in (doc if isinstance(doc, list) else [doc]):
            by = str((w or {}).get('check_by') or '')[:10] if isinstance(w, dict) else ''
            try:
                ok_by = 0 < (dt.date.fromisoformat(by) - dt.date.fromisoformat(d)).days <= 56
            except ValueError:
                ok_by = False
            if not isinstance(w, dict) or not w.get('ind') or str(w.get('dir')) not in ('+', '-') or not ok_by:
                if d > start:
                    out['스키마 오류'] += 1
                continue
            if by <= start:
                continue          # 앞 회차에서 이미 채점
            out['n'] += 1
            if by > end:
                out['대기'] += 1
                continue
            try:
                rows = series_fn(w['ind'])
            except Exception:  # noqa: BLE001
                out['조회 오류'] += 1
                continue
            a = [v for x, v in rows if x <= d]
            b = [v for x, v in rows if d < x <= by]
            if not a or not b:
                out['미관측'] += 1
            else:
                sg = -1 if w['dir'] == '-' else 1
                out['맞음' if sg * (b[-1] - a[-1]) > 0 else '틀림'] += 1
            out['업종 미채점'] += 1   # 대장 업종 이력 파일이 생기면 sector로 진입 여부를 따로 셈
    return out


def report(n, date=None, preempt_path=None, mdir=METRICS_DIR, fixes=None, rooms_path=None):
    """회차 보고 한 장(마크다운)."""
    ri = round_info(n)
    end = str(date or ri['date'])[:10]
    days, mm, src = metrics_window(ri['first_day'], end, mdir, os.environ.get('LEDGER_DIR') if mdir == METRICS_DIR else None)
    recs = []
    if preempt_path and os.path.exists(preempt_path):
        for ln in open(preempt_path, encoding='utf-8'):
            try:
                recs.append(json.loads(ln))
            except ValueError:
                pass
    recs = [r for r in recs if not r.get('shadow_only') and (not r.get('ed') or ri['first_day'] <= str(r['ed'])[:10] <= end)]   # 이 회차 창에 고른 줄만(규칙판 귀속)
    pr = preempt_ripe(recs, n) if recs else {}
    cw = c_watch_score(os.environ.get('LEDGER_DIR'), (_d(ri['first_day']) - dt.timedelta(days=1)).isoformat(), end) if os.environ.get('LEDGER_DIR') else None
    L = [f'# 뇌 로직 {n}회차 판정 — {ri["date"]} ({ri["focus"]})', '',
         f'- 기간: {ri["first_day"]} ~ {end}(양끝 포함) · 지표 기록한 날 {days}일 · 지표 출처 {src} · 정식 라벨 {", ".join(ri["labels"])} (13주는 기록만)'
         + (f' · 동결은 {ri["freeze_end"]}까지 유지(판정일과 따로)' if ri.get('freeze_end') else ''),
         f'- 원칙(final.md 10절): 문턱 못 넘은 항만, 최대 {MAX_FIX}항, 전후 값·이유를 결정 장부에. 앞보기 기본 2개월·최대 3개월.', '']
    if ri['check_prev_fix']:
        L += ['## 0. 지난 회차에 고친 것 — 나아졌나(먼저 본다)', '', '| 항 | 고친 내용 | 지난 값 | 이번 값 | 나아짐? |', '|---|---|---|---|---|', '| | | | | |', '']
    L += ['## 1. 지표', '', '| 지표 | 지위 | 문턱 | 브리프(새) | 브리프(옛) | 통과 | 석코노미 |', '|---|---|---|---|---|---|---|']
    fmt = lambda v: '' if v is None else v
    for m in METRICS:
        (bn, bo, bp), (sn, _, _) = mm['brief'][m], mm['seokonomy'][m]
        L.append(f'| {m} | {ri["status"][m]} | {THRESH[m]} | {fmt(bn)} | {fmt(bo)} | {"" if bp is None else ("통과" if bp else "못 넘음")} | {fmt(sn)} |')
    L.append('')
    if pr:
        L += ['## 2. 선점 라벨(익은 창만)', '', '| 창 | 줄 | 채움 | y=1 |', '|---|---|---|---|']
        L += [f'| {w} | {v["n"]} | {v["filled"]} | {v["y1"]} |' for w, v in pr.items()]
        L.append('')
    L += rooms_lines(rooms_path)
    if cw is not None:
        L += ['- C 변방 비공개 관찰(결정 20): ' + ' · '.join(f'{k} {v}' for k, v in cw.items()), '']
    L += [f'## 3. 고칠 후보 (최대 {MAX_FIX}항)', '', '| # | 지표 | 고칠 것(무게·문턱·고리 trigger·lag) | 전 값 | 후 값 | 이유 |', '|---|---|---|---|---|---|']
    fx = fixes or []
    for i in range(MAX_FIX):
        f = fx[i] if i < len(fx) else {}
        L.append(f'| {i + 1} | {f.get("metric", "")} | {f.get("what", "")} | {f.get("before", "")} | {f.get("after", "")} | {f.get("why", "")} |')
    L += ['', '- 고친 항은 `core/decisions/2026-MM.jsonl`에 한 줄씩(전후 값·이유), 다음 회차 0절에서 먼저 본다.', '']
    if fx:
        errs = check_fixes(fx)
        if errs:
            L += ['> 고칠 후보 오류: ' + ' · '.join(errs), '']
    return '\n'.join(L)


def selftest():
    import tempfile
    assert [round_date(i) for i in (1, 2, 3, 4, 13)] == ['2027-01-13', '2027-02-12', '2027-03-12', '2027-04-12', '2028-01-12']
    assert which('2026-12-20')['n'] == 1 and which('2027-01-13')['n'] == 1 and which('2027-01-14')['n'] == 2
    assert labels_ripe(1) == ['y5'] and 'Y8' in labels_ripe(3) and all('Y13' not in labels_ripe(k) for k in range(1, 6))
    assert round_info(1)['status']['M3'] == '참고' and round_info(2)['status']['M3'] == '정식'
    assert len(plan('2027-06-30')) == 6
    ok = [{'metric': 'M1', 'what': 'K 문턱', 'before': 0.7, 'after': 0.65, 'why': 'M1 문턱 못 넘음'}]
    assert check_fixes(ok) == [] and check_fixes(ok * 4) and check_fixes([{'metric': 'M10'}])
    assert FREEZE_START == '2026-12-15' and FREEZE_END == '2026-12-21'   # 12/20 석스님 동결 해제
    r1, r2 = round_info(1), round_info(2)
    assert r1['first_day'] == '2026-12-15' and r1['start_incl'] and r1['freeze_end'] == '2026-12-21'   # 첫 회차는 동결 첫날 포함(Astra 검토 ③)
    assert r2['first_day'] == '2027-01-14' and not r2['start_incl']
    td = tempfile.mkdtemp()
    for d, v in (('2026-12-15', {'new': 0.1, 'old': 0.5, 'pass': True}), ('2027-01-03', {'new': 0.2, 'old': 0.4, 'pass': True}), ('2026-12-01', 9)):
        json.dump({'date': d, 'brief': {'M1': v}, 'seokonomy': {'M1': None}}, open(os.path.join(td, f'{d}.json'), 'w'))
    days, mm, src = metrics_window(r1['first_day'], '2027-01-13', td)
    assert days == 2 and mm['brief']['M1'] == (0.2, 0.4, True) and mm['seokonomy']['M1'] == (None, None, None) and '2027-01-03' in src, (days, mm)   # dict 지표를 읽음(누적값 = 마지막 날)
    pp = os.path.join(td, 'p.jsonl')
    with open(pp, 'w') as f:
        for lb in ({'y5': 1, 'Y4': None, 'Y8': None, 'max': {'Y13': None}}, {'y5': 0, 'Y4': 1, 'Y8': None, 'max': {'Y13': None}}):
            f.write(json.dumps({'label': lb}) + '\n')
    md = report(2, date='2027-02-12', preempt_path=pp, mdir=td, fixes=ok)
    assert '고칠 후보 (최대 3항)' in md and '| Y4 | 2 | 0.5 | 1 |' in md and '지난 회차에 고친 것' in md and 'Y13 |' not in md
    assert '| M1 | 정식 |' in report(1, date='2027-01-13', mdir=td) and '0.2 | 0.4 | 통과' in report(1, date='2027-01-13', mdir=td)
    assert '지난 회차' not in report(1, mdir=td)
    # 결정 20: C 변방 관찰 채점 — 오름 맞음 · 내림 틀림 · 값 없음 미관측 · 확인일 전 대기
    lg = tempfile.mkdtemp()
    os.makedirs(os.path.join(lg, 'digest', 'day', '2026-12-20'))
    json.dump([{'card': 'c1', 'ind': 'S:UP', 'dir': '+', 'check_by': '2027-01-10'}, {'card': 'c2', 'ind': 'S:UP', 'dir': '-', 'check_by': '2027-01-10'},
               {'card': 'c3', 'ind': 'S:NONE', 'dir': '+', 'check_by': '2027-01-10'}, {'card': 'c4', 'ind': 'S:UP', 'dir': '+', 'check_by': '2027-02-10'}],
              open(os.path.join(lg, 'digest', 'day', '2026-12-20', 'c_watch.json'), 'w'))
    fs = lambda sid: [('2026-12-19', 1.0), ('2027-01-05', 2.0)] if sid == 'S:UP' else []
    r1 = c_watch_score(lg, '2026-12-14', '2027-01-13', fs)
    assert (r1['n'], r1['맞음'], r1['틀림'], r1['미관측'], r1['대기'], r1['스키마 오류']) == (4, 1, 1, 1, 1, 0), r1
    r2 = c_watch_score(lg, '2027-01-13', '2027-02-12', fs)   # 확인일 2/10짜리는 다음 회차에 채점(작성일로 나누면 빠지던 것)
    assert (r2['n'], r2['맞음'], r2['대기']) == (1, 1, 0), r2
    assert c_watch_score(lg, '2027-02-12', '2027-03-12', fs)['n'] == 0      # 다시 세지 않음
    json.dump([{'card': 'c5', 'ind': 'S:UP', 'dir': '', 'check_by': '2027-01-10'}, {'card': 'c6', 'ind': 'S:UP', 'dir': '+', 'check_by': '2027-06-01'}],
              open(os.path.join(lg, 'digest', 'day', '2026-12-20', 'c_watch.json'), 'w'))
    assert c_watch_score(lg, '2026-12-14', '2027-01-13', fs)['스키마 오류'] == 2   # 방향 빔 · 8주 밖 확인일
    print('brain_rounds selftest 통과 — 1회차', round_date(1), '· 2회차', round_date(2), '· 3회차', round_date(3))
    return 0


def main(a):
    opt = (lambda k, d=None: a[a.index(k) + 1] if k in a else d)
    if a[:1] == ['plan']:
        print(json.dumps(plan(opt('--upto', '2027-06-30')), ensure_ascii=False, indent=1))
    elif a[:1] == ['which']:
        print(json.dumps(which(opt('--date', dt.date.today().isoformat())), ensure_ascii=False))
    elif a[:1] == ['report']:
        n = int(opt('--n', '1'))
        md = report(n, opt('--date'), opt('--preempt'))
        os.makedirs(ROUNDS_DIR, exist_ok=True)
        p = os.path.join(ROUNDS_DIR, f'{n}회차.md')
        open(p, 'w', encoding='utf-8').write(md)
        print(p)
    elif a[:1] == ['selftest']:
        return selftest()
    else:
        print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
