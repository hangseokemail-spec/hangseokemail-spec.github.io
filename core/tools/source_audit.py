#!/usr/bin/env python3
"""자료 창구 주간 점검 — 코드 몫(AI 0). 석스님 12/11 21:37 "가지고 있는 자료들 1주일에 한번 점검 … 자료가 잘 들어오는지, 들어온 자료를 사용은 하는지 …
체크 리스트 만들어두고 … 소넷으로 … 문제가 자주 발생하면 빈도를 좀 더 늘리고".

체크 리스트 원본은 core/data/WEEKLY_CHECK.md. 이 코드는 그중 기계로 셀 수 있는 칸(1~5)을 세어
core/data/audit/<날짜>.json·.md 와 history.jsonl, 빈도 상태 state.json 을 쓴다. 판단·고치기는 예약 세션(소넷)이 한다.

    python3 core/tools/source_audit.py run [--date 2026-12-12]   # 점검표 쓰기, 끝 코드 0
    python3 core/tools/source_audit.py gate                       # 수요일 회차: 빈도 올림 상태면 0, 아니면 3(건너뜀)
    python3 core/tools/source_audit.py selftest
"""
import datetime as dt
import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'core', 'data', 'audit')
KST = dt.timezone(dt.timedelta(hours=9))

# 파일마다 허용 지연(일). 'last'가 월(YYYY-MM) 자료면 달 단위로 본다.
SERIES_LAG = {'us_cot.json': 10, 'tga_daily.json': 5, 'us_short.json': 20, 'us_eia.json': 13,
              'ecos_current_account.json': 70, 'ecos_exports.json': 45, 'ecos_m2.json': 75}
UPDATED_MAX_D = 3      # 파일을 마지막으로 쓴 때(updated·at)가 이보다 오래면 '수집 멈춤 의심'
UPDATED_MAX_BY = {'us_margin.json': 8}   # 주 1회(금 10:10) 모으는 것 — 12/16 점검: 5일 전이 정상이라 오탐
STATIC = ('sent_mix.json',)   # 과거 재생으로 한 번 만든 기준값(12/20 심리 섞기 시험) — 모으는 작업이 없어 '수집 멈춤'이 아님(12/26 점검)
ESCALATE_ISSUES = 6    # 한 회차 문제 수가 이 이상이거나
ESCALATE_REPEAT = 2    # 같은 원천이 연속 이 회차 이상 걸리면 → 주 2회로
RELAX_CLEAN = 2        # 문제 2건 이하인 회차가 연속 이만큼이면 주 1회로 되돌림


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def pdate(s):
    s = str(s or '')
    m = re.match(r'(\d{4})-(\d{2})(?:-(\d{2}))?', s)
    if not m:
        return None
    return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3) or 1))


def finra_stale(today, ld):
    """FINRA 증거금(월간)은 다음 달 셋째 주에 나온다 — 25일부터는 지난달 치, 그 전에는 지지난달 치가 있어야 한다(12/23: 날수 50일 잣대가 최신 11월 치를 '오래됨'으로 셈)."""
    need = today.year * 12 + today.month - 1 - (1 if today.day >= 25 else 2)
    return ld.year * 12 + ld.month - 1 < need


def check_series(today):
    """칸 1 — core/series/*.json: 파일을 쓴 때와 자료 끝 날짜."""
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'core', 'series', '*.json'))):
        name = os.path.basename(p)
        if name in ('registry.json', 'late_fill_targets.json', 'source_urls.json') or name in STATIC:
            continue
        d = jl(p)
        if not isinstance(d, dict):
            out.append({'src': f'series:{name}', 'kind': '읽기 실패', 'why': 'JSON을 못 읽음'})
            continue
        up = pdate(d.get('updated') or d.get('at') or d.get('made'))   # 12/25: made만 쓰는 파일(EIA·TGA·사건 확률)은 검사에서 통째로 빠져 있었다
        if up and (today - up).days > UPDATED_MAX_BY.get(name, UPDATED_MAX_D):
            out.append({'src': f'series:{name}', 'kind': '수집 멈춤 의심', 'why': f'마지막 수집 {up} ({(today - up).days}일 전)'})
        lasts = d.get('last') or d.get('last_week')
        items = lasts.items() if isinstance(lasts, dict) else [('', lasts)] if lasts else []
        for k, v in items:
            ld = pdate(v)
            lim = SERIES_LAG.get(name, 7 if re.match(r'\d{4}-\d{2}-\d{2}$', str(v)) else 50)
            if name == 'us_margin.json' or k == 'margin':
                if ld and finra_stale(today, ld):
                    out.append({'src': f'series:{name}{":" + k if k else ""}', 'kind': '자료 끝 오래됨', 'why': f'끝 {v} — FINRA 다음 발표분이 안 들어옴'})
            elif ld and (today - ld).days > lim:
                out.append({'src': f'series:{name}{":" + k if k else ""}', 'kind': '자료 끝 오래됨', 'why': f'끝 {v} — 허용 {lim}일 넘음({(today - ld).days}일)'})
    return out


def check_flow():
    """칸 2·3 — 서버 flow-check(모음→카드→지면) 결과의 끊긴 곳·안 쓰는 자료."""
    s = jl(os.path.join(ROOT, 'core', 'data', 'flow_status.json'), {}) or {}
    out = [{'src': f.get('src'), 'kind': f.get('kind'), 'why': f.get('why', '')[:200]} for f in s.get('flags') or []]
    nu = s.get('numbers_unused')
    if isinstance(nu, list) and nu:
        nm = [x.get('id') if isinstance(x, dict) else str(x) for x in nu]
        out.append({'src': 'numbers', 'kind': '미사용', 'why': f'모으는데 지면에 안 쓰는 숫자 {len(nu)}개: {", ".join(nm[:10])}'})
    elif isinstance(nu, dict) and nu:
        out.append({'src': 'numbers', 'kind': '미사용', 'why': f'모으는데 지면에 안 쓰는 숫자 {len(nu)}개: {", ".join(list(nu)[:8])}'})
    return out, s.get('at')


def check_fresh():
    """칸 1 보조 — core/fresh/status.json 정시 감시에서 ok 아닌 것. skip은 '이번에 대조 못 함'이라 늦음으로 세지 않는다(다음 회차가 다시 봄)."""
    s = jl(os.path.join(ROOT, 'core', 'fresh', 'status.json'), {}) or {}
    return [{'src': f'fresh:{x.get("id")}', 'kind': '늦음·빠짐', 'why': f'{x.get("app")} 기대 {x.get("expected")} 실제 {x.get("actual")} {x.get("msg") or ""}'.strip()}
            for x in s.get('items') or [] if x.get('state') not in ('ok', 'skip', None)]


def runner_jobs():
    s = jl(os.path.join(ROOT, 'core', 'ops', 'runner_status.json'), {}) or {}
    return s.get('checked_at'), s.get('jobs') or {}


def disabled_jobs():
    """core/runner/jobs.json에서 끈 작업(enabled: false) — 옛 실패 횟수가 남아 있어도 문제로 세지 않는다."""
    s = jl(os.path.join(ROOT, 'core', 'runner', 'jobs.json'), {}) or {}
    return {x.get('name') for x in s.get('jobs') or [] if x.get('enabled') is False}


def check_runner(today):
    """칸 4 — 서버 실행기 상태: 상태판 자체가 오래됐는지, 연달아 실패하는 작업."""
    at, jobs = runner_jobs()
    out = []
    d = pdate(at)
    if not d or (today - d).days > 1:
        out.append({'src': 'runner_status', 'kind': '상태판 멈춤', 'why': f'core/ops/runner_status.json 마지막 {at} — 서버 상태 올리기 확인'})
    off = disabled_jobs()
    for k, v in sorted(jobs.items()):
        if k not in off and (v.get('fail_streak') or 0) >= 2:
            out.append({'src': f'job:{k}', 'kind': '연달아 실패', 'why': f'{v.get("fail_streak")}번 연속 · 마지막 성공 {str(v.get("last_ok") or "없음")[:16]}'})
    return out


def check_blocked(today, days=8):
    """칸 4 — 서버 작업 막힘 회신·실패 편지 중 처리 안 된 것(지난 8일)."""
    out = []
    since = today - dt.timedelta(days=days)
    for p in glob.glob(os.path.join(ROOT, 'core', 'orders', 'replies', '*.md')):
        name = os.path.basename(p)
        m = re.match(r'(\d{4})-?(\d{2})-?(\d{2})', name)
        if not m or dt.date(*map(int, m.groups())) < since:
            continue
        head = open(p, encoding='utf-8').read(1500)
        if re.search(r'서버 작업 .+ — 막힘|연달아 실패', head) and '처리:' not in head:
            job = (re.search(r'서버 작업 (\S+)', head) or [None, name])[1]
            st = runner_jobs()[1].get(job) or {}
            if st.get('last_status') == 'ok' or (st and not st.get('fail_streak')):
                continue   # 그 뒤 다시 성공 — 풀림
            if any(x['src'] == f'job:{job}' for x in out):
                continue
            out.append({'src': f'job:{job}', 'kind': '서버 작업 막힘', 'why': f'회신 {name} — 처리 표시 없음'})
    for p in glob.glob(os.path.join(ROOT, 'core', 'signal', 'hq', 'inbox', '*.md')):
        head = open(p, encoding='utf-8').read(1200)
        if re.search(r'실패|막힘', head[:400]) and '처리:' not in head:
            out.append({'src': f'inbox:{os.path.basename(p)[:40]}', 'kind': '실패 편지 미처리', 'why': head.splitlines()[0][:120]})
    return out


def run(today):
    os.makedirs(OUT, exist_ok=True)
    flow, flow_at = check_flow()
    issues = check_series(today) + flow + check_fresh() + check_runner(today)
    issues += [x for x in check_blocked(today) if x['src'] not in {y['src'] for y in issues}]
    hist_p = os.path.join(OUT, 'history.jsonl')
    hist = [json.loads(x) for x in open(hist_p, encoding='utf-8')] if os.path.exists(hist_p) else []
    prev = hist[-1] if hist else {}
    prev_srcs = set(prev.get('srcs') or [])
    for x in issues:
        x['repeat'] = x['src'] in prev_srcs
    srcs = sorted({x['src'] for x in issues})
    st = jl(os.path.join(OUT, 'state.json'), {'twice_weekly': False}) or {'twice_weekly': False}
    repeats = [x['src'] for x in issues if x['repeat']]
    clean_run = len(issues) <= 2
    recent_clean = [h.get('n', 99) <= 2 for h in hist[-(RELAX_CLEAN - 1):]] + [clean_run] if RELAX_CLEAN > 1 else [clean_run]
    if len(issues) >= ESCALATE_ISSUES or len(repeats) >= 1 and any(h.get('srcs') and set(repeats) & set(h['srcs']) for h in hist[-(ESCALATE_REPEAT - 1):]):
        if not st.get('twice_weekly'):
            st = {'twice_weekly': True, 'since': str(today), 'why': f'문제 {len(issues)}건 · 연속 걸린 원천 {", ".join(sorted(set(repeats))[:6]) or "없음"}'}
    elif st.get('twice_weekly') and len(recent_clean) >= RELAX_CLEAN and all(recent_clean):
        st = {'twice_weekly': False, 'since': str(today), 'why': f'문제 2건 이하 {RELAX_CLEAN}회 연속 — 주 1회로'}
    rep = {'date': str(today), 'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'flow_at': flow_at,
           'n': len(issues), 'issues': issues, 'freq': '주 2회(토·수)' if st.get('twice_weekly') else '주 1회(토)'}
    json.dump(rep, open(os.path.join(OUT, f'{today}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(st, open(os.path.join(OUT, 'state.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(hist_p, 'a', encoding='utf-8') as fh:
        fh.write(json.dumps({'date': str(today), 'n': len(issues), 'srcs': srcs, 'twice_weekly': st.get('twice_weekly')}, ensure_ascii=False) + '\n')
    md = [f'# 자료 창구 점검 {today} — 코드 몫(칸 1~4)', '', f'문제 {len(issues)}건 · 점검 빈도 {rep["freq"]}' + (f' — {st.get("why")}' if st.get('why') else ''), '',
          '| 원천 | 종류 | 내용 | 지난 회차에도 |', '|---|---|---|---|']
    md += [f'| {x["src"]} | {x["kind"]} | {x["why"].replace("|", "/")} | {"예" if x["repeat"] else ""} |' for x in issues]
    md += ['', '칸 5~7(검색 낭비·안 쓰는 자료 정리·고침)은 예약 세션이 `core/data/WEEKLY_CHECK.md` 대로 채운다.']
    open(os.path.join(OUT, f'{today}.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')
    print('\n'.join(md))
    return rep


def gate():
    st = jl(os.path.join(OUT, 'state.json'), {}) or {}
    wd = dt.datetime.now(KST).weekday()   # 토=5, 수=2
    if wd == 5 or st.get('twice_weekly'):
        print('점검함' + (' (주 2회 상태)' if wd != 5 else ''))
        return 0
    print('주 1회 상태 — 수요일 회차 건너뜀')
    return 3


def selftest():
    """저장소의 그날 자료에 기대지 않고 꾸민 자료로 잰다(옛 시험은 자료가 새로 들어오면 깨졌다)."""
    import tempfile
    global ROOT
    assert pdate('2026-10') == dt.date(2026, 10, 1) and pdate('2026-12-11 19:19 KST') == dt.date(2026, 12, 11)
    t = dt.date(2026, 12, 23)
    assert not finra_stale(t, dt.date(2026, 11, 1)) and not finra_stale(t, dt.date(2026, 10, 1))
    assert finra_stale(t, dt.date(2026, 9, 1)) and finra_stale(dt.date(2026, 12, 26), dt.date(2026, 10, 1))
    keep = ROOT
    with tempfile.TemporaryDirectory() as tmp:
        def put(rel, obj):
            p = os.path.join(tmp, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as fh:
                fh.write(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False))
        ROOT = tmp
        try:
            put('core/series/us_margin.json', {'updated': '2026-12-18', 'last': '2026-09-01'})
            put('core/series/sent_mix.json', {'updated': '2026-12-01'})
            put('core/runner/jobs.json', {'jobs': [{'name': 'a'}, {'name': 'b', 'enabled': False}]})
            put('core/ops/runner_status.json', {'checked_at': '2026-12-23', 'jobs': {'a': {'fail_streak': 3}, 'b': {'fail_streak': 19}}})
            put('core/fresh/status.json', {'items': [{'id': 'x', 'state': 'skip'}, {'id': 'y', 'state': 'warn'}]})
            put('core/orders/replies/20261220-1000-서버.md', '# 서버 작업 c — 막힘\n')
            assert [x['src'] for x in check_series(t)] == ['series:us_margin.json']
            assert [x['src'] for x in check_runner(t)] == ['job:a']
            assert [x['src'] for x in check_fresh()] == ['fresh:y']
            assert [x['src'] for x in check_blocked(t)] == ['job:c']
        finally:
            ROOT = keep
    print('source_audit selftest 통과')


if __name__ == '__main__':
    a = sys.argv[1:]
    cmd = a[0] if a else 'run'
    if cmd == 'selftest':
        selftest()
    elif cmd == 'gate':
        sys.exit(gate())
    else:
        d = a[a.index('--date') + 1] if '--date' in a else dt.datetime.now(KST).date().isoformat()
        run(dt.date.fromisoformat(d))
