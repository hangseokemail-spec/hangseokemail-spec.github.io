#!/usr/bin/env python3
"""앱별 질문하기·Claude API 사용량 모으기 (주문 O-hq-질문사용량, 2026-12-01 선생님 "어떤 앱에서 질문 소요가 크고 대략 어느 정도 사용하는지 모니터링").

서버 작업 ask-usage 가 매일 23:50 허브 폴더에서 부른다(토큰 0).
  python3 core/tools/ask_usage.py --state "$RUNNER_ROOT/state" [--day YYYY-MM-DD]

읽는 곳
  1. 서버 받는 곳(picker_api /usage)이 쓴 <state>/picker/usage/<날짜>.jsonl — 브라우저 앱(Picker 물어보기·Stock·단골 책방·가판대 요약)
  2. 허브 chart/db/api/runs/<월>/*.json — Picker 서버 판정(사요·자동·주간)
  2-1. 허브 core/radar/api/runs/<월>/*.json — 실적 레이더 API 카드기(core/radar/api_card.py, 12/8 O-hq-실적레이더-2판) → 'radar|api-card' 줄
  2-2. 공용 통로 장부 core/ops/ask/ledger/<월>.jsonl(core/tools/claude_api.py, 12/8 O-hq-API이관) — 앱 표에는 runs 파일로 이미 세는 일
       (radar api-card·monthly)을 빼고 더함, 키별(A·B) 합계 표는 장부 전부 + Picker runs(A 키 먼저 씀)로
  3. Nova 질문 서버 journal(journalctl -u nova-ask, 읽을 수 있을 때만) — '답함 … 질문 N자 답 N자' 줄을 세어 토큰을 [추정]
쓰는 곳
  core/ops/ask/<YYYY-MM>.json   {"days": {날짜: {app|feature: {n, in, out, usd, est}}}, "month": {...}}
  core/ops/ask/README.md        맨 위 '이번 달 표'(앱·기능별 횟수·토큰·달러, 큰 순)
  경보: 하루 합계 $5 넘음(Picker는 따로 $20), 또는 한 앱 이번 달 $30 넘음(Picker $90) → core/signal/hq/inbox/ 편지(급함: 즉시), 같은 경보 하루 한 번(<state>/ask_alert.json)
질문·답 내용은 어디에도 쓰지 않는다.
"""
import argparse, datetime as dt, glob, json, os, re, subprocess

KST = dt.timezone(dt.timedelta(hours=9))
HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
DAY_ALERT, MONTH_ALERT = 5.0, 30.0
# 앱별 기준(12/2 수신기 회신 제안 1 — Picker는 선생님이 정한 월 한도 $100 안에서 auto가 스스로 줄이므로 하루 $20·한 달 $90(한도의 90%))
APP_DAY = {'picker': 20.0, 'radar': 15.0, 'api-exec': 5.0}   # 레이더 몫(12/8 O-hq-실적레이더-2판): 하루 15달러·월 150달러 · api-exec = 예산판 agent_exec 칸(월 120달러)을 하루 5달러로(12/19 전략실 인계 5)
APP_MONTH = {'picker': 90.0, 'radar': 150.0, 'api-exec': 120.0}
NOVA_PRICE = (2.0, 10.0)   # work 등급(소네트) 백만 토큰당 입·출력 달러 — 추정용


def jload(p, d):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def add(bucket, key, n=1, i=0, o=0, usd=0.0, est=False):
    b = bucket.setdefault(key, {'n': 0, 'in': 0, 'out': 0, 'usd': 0.0, 'est': False})
    b['n'] += n
    b['in'] += int(i)
    b['out'] += int(o)
    b['usd'] = round(b['usd'] + float(usd), 6)
    b['est'] = b['est'] or est


def browser(state, day):
    out = {}
    p = os.path.join(state, 'picker', 'usage', day + '.jsonl')
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            add(out, f"{r.get('app')}|{r.get('feature')}", 1, r.get('in', 0) + r.get('cache_read', 0) + r.get('cache_write', 0), r.get('out', 0), r.get('usd', 0))
    return out


def picker_runs(day):
    out = {}
    for f in glob.glob(os.path.join(HUB, 'chart', 'db', 'api', 'runs', day[:7], '*.json')):
        r = jload(f, {})
        if str(r.get('at', ''))[:10] != day:
            continue
        t = r.get('tokens') or {}
        i = (t.get('in', 0) or 0) + (t.get('cache_read', 0) or 0) + (t.get('cache_write', 0) or 0)
        o = t.get('out', 0) or 0
        add(out, f"picker|{r.get('job', '?')}", 1, i, o, r.get('usd', 0))
    return out


def radar_runs(day):
    """실적 레이더 API 카드기 비용 기록(인용·녹취 없음, 토큰·달러만)."""
    out = {}
    for f in glob.glob(os.path.join(HUB, 'core', 'radar', 'api', 'runs', day[:7], '*.json')):
        r = jload(f, {})
        if str(r.get('at', ''))[:10] != day:
            continue
        t = r.get('tokens') or {}
        i = (t.get('in', 0) or 0) + (t.get('cache_read', 0) or 0) + (t.get('cache_write', 0) or 0)
        add(out, f"radar|{r.get('job', 'api-card')}", 1, i, t.get('out', 0) or 0, r.get('usd', 0))
    return out


LEDGER_IN_RUNS = ('radar|api-card', 'radar|monthly')   # 이 일은 runs 파일로 이미 셈 — 장부 줄은 키 몫에만


def ledger_rows(day):
    out = []
    side = os.path.join(os.environ.get('RUNNER_ROOT') or '/srv/seoks', 'state', 'api-ledger')   # claude_api.SIDE_LEDGER
    for p in (os.path.join(HUB, 'core', 'ops', 'ask', 'ledger', day[:7] + '.jsonl'), os.path.join(side, day[:7] + '.jsonl')):
        if not os.path.exists(p):
            continue
        for ln in open(p, encoding='utf-8'):
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if str(r.get('at', ''))[:10] == day:
                out.append(r)
    return out


def ledger(day):
    out = {}
    for r in ledger_rows(day):
        k = f"{r.get('app')}|{r.get('job')}"
        if k.startswith(LEDGER_IN_RUNS):
            continue
        add(out, k, 1, (r.get('in') or 0) + (r.get('cw') or 0) + (r.get('cr') or 0), r.get('out') or 0, r.get('usd') or 0)
    return out


def bucket_table(CA, month):
    b = CA.budget()
    bk = b.get('buckets_usd') or {}
    if not bk:
        return ''
    out = [f"\n## 칸별 ({month}, 예산판 core/agents/api_budget.json — 통로 장부 기준)", '| 칸 | 하는 일 | 등급 | 이번 달 | 상한 | % |', '|---|---|---|---|---|---|']
    for k, v in bk.items():
        u, cap = CA.bucket_spent(k, month), float((v.get('cap_month') or {}).get(month) or v.get('cap') or 0)   # 그 달만 다른 상한이 먼저(api_exec.cap과 같게)
        out.append(f"| {k} | {v.get('what', '')} | {v.get('tier', '')}{'·batch' if v.get('batch') else ''} | ${u:.2f} | ${cap:.0f} | {(u / cap * 100 if cap else 0):.0f}% |")
    nob = round(sum(float(r.get('usd') or 0) for r in CA.rows(month) if not r.get('bucket')), 2)
    if nob:
        out.append(f'| (칸 없음) | 칸을 안 붙인 호출 — 붙여야 함 | | ${nob:.2f} | | |')
    return '\n'.join(out) + '\n'


def key_table(month):
    try:
        import sys
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import claude_api as CA
        s = CA.spent(month)
        cap = CA.KEY_CAP
        return (f"\n## 키별 ({month}, 공용 통로 claude_api.py — A {cap['A']:.0f} → B {cap['B']:.0f} → 급한 몫 예비, 합계 {CA.MONTH_TOTAL:.0f})\n"
                f"| 키 | 이번 달 | 몫 |\n|---|---|---|\n| A | ${s['A']:.2f} | ${cap['A']:.0f} |\n| B | ${s['B']:.2f} | ${cap['B']:.0f} |\n"
                f"| **합계** | **${s['total']:.2f}** | ${CA.MONTH_TOTAL:.0f} |\n" + bucket_table(CA, month))
    except Exception as e:
        return f"\n## 키별\n- 못 셈: {type(e).__name__}\n"


def nova(day):
    out = {}
    try:
        since, until = f'{day} 00:00:00', f'{day} 23:59:59'
        txt = subprocess.run(['journalctl', '-u', 'nova-ask', '--since', since, '--until', until, '-o', 'cat', '--no-pager'],
                             capture_output=True, text=True, timeout=30).stdout
    except Exception:
        return out
    for ln in txt.splitlines():
        if '답함' not in ln:
            continue
        m = re.findall(r'(\d+)\s*자', ln)
        q, a = (int(m[0]), int(m[1])) if len(m) >= 2 else (0, 0)
        # 한국어 1자 ≈ 1토큰 안팎 + 지시문·자료 약 1,500토큰(추정)
        i, o = q + 1500, a
        add(out, 'nova|ask', 1, i, o, (i * NOVA_PRICE[0] + o * NOVA_PRICE[1]) / 1e6, est=True)
    return out


def merge(*bs):
    out = {}
    for b in bs:
        for k, v in b.items():
            add(out, k, v['n'], v['in'], v['out'], v['usd'], v['est'])
    return out


def table(month):
    rows = sorted(month.items(), key=lambda kv: -kv[1]['usd'])
    lines = ['| 앱 | 기능 | 횟수 | 입력 토큰 | 출력 토큰 | 달러 |', '|---|---|---|---|---|---|']
    for k, v in rows:
        a, f = (k.split('|', 1) + [''])[:2]
        lines.append(f"| {a} | {f} | {v['n']} | {v['in']:,} | {v['out']:,} | {'~' if v['est'] else ''}${v['usd']:.2f} |")
    tot = sum(v['usd'] for v in month.values())
    lines.append(f"| **합계** | | {sum(v['n'] for v in month.values())} | | | **${tot:.2f}** |")
    return '\n'.join(lines), tot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--state', default=os.environ.get('RUNNER_ROOT', '/srv/seoks') + '/state')
    ap.add_argument('--day', default=dt.datetime.now(KST).strftime('%Y-%m-%d'))
    A = ap.parse_args()
    day = A.day
    d = merge(browser(A.state, day), picker_runs(day), radar_runs(day), ledger(day), nova(day))
    os.makedirs(os.path.join(HUB, 'core', 'ops', 'ask'), exist_ok=True)
    mp = os.path.join(HUB, 'core', 'ops', 'ask', day[:7] + '.json')
    M = jload(mp, {'about': '앱·기능별 Claude API 사용량(주문 O-hq-질문사용량). ~ 표시는 추정(Nova).', 'days': {}})
    M['days'][day] = d
    M['month'] = merge(*M['days'].values())
    M['updated'] = dt.datetime.now(KST).isoformat(timespec='minutes')
    json.dump(M, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    tbl, tot = table(M['month'])
    rp = os.path.join(HUB, 'core', 'ops', 'ask', 'README.md')
    head = f"# 질문하기·Claude API 사용량 (core/ops/ask)\n\n서버 작업 ask-usage가 매일 23:50 고친다(`core/tools/ask_usage.py`). 주문 O-hq-질문사용량(12/1). ~ = 추정.\n\n## 이번 달 표 ({day[:7]}, {M['updated']} 기준)\n{tbl}\n" + key_table(day[:7])
    old = open(rp, encoding='utf-8').read() if os.path.exists(rp) else ''
    tail = old.split('\n## 읽는 법', 1)[1] if '\n## 읽는 법' in old else '\n- 브라우저 앱: Picker 물어보기·Stock AI·단골 책방·가판대 요약(서버 /usage) · 서버 판정: chart/db/api/runs · Nova: 질문 서버 journal 추정.\n- 경보: 하루 $5·한 앱 한 달 $30(Picker는 하루 $20·한 달 $90) 넘으면 전략실 편지(즉시).\n'
    open(rp, 'w', encoding='utf-8').write(head + '\n## 읽는 법' + tail)
    # 경보
    ap_ = os.path.join(A.state, 'ask_alert.json')
    sent = jload(ap_, {})
    msgs = []
    dsum = sum(v['usd'] for v in d.values())
    day_app = {}
    for k, v in d.items():
        day_app[k.split('|')[0]] = day_app.get(k.split('|')[0], 0) + v['usd']
    rest = sum(u for a, u in day_app.items() if a not in APP_DAY)
    over = [f'{a} ${u:.2f}(기준 ${APP_DAY[a]:.0f})' for a, u in day_app.items() if a in APP_DAY and u > APP_DAY[a]]
    if rest > DAY_ALERT:
        over.append(f'그 밖의 앱 합계 ${rest:.2f}(기준 ${DAY_ALERT:.0f})')
    if over and sent.get('day') != day:
        msgs.append(f'오늘({day}) Claude API 합계 ${dsum:.2f} — 하루 기준 넘음: ' + ', '.join(over))
        sent['day'] = day
    by_app = {}
    for k, v in M['month'].items():
        by_app[k.split('|')[0]] = by_app.get(k.split('|')[0], 0) + v['usd']
    for a, u in by_app.items():
        tag = f'{day[:7]}:{a}'
        lim = APP_MONTH.get(a, MONTH_ALERT)
        if u > lim and tag not in sent.get('month', []):
            msgs.append(f'{a} 이번 달 ${u:.2f} — 한 달 기준 ${lim:.0f} 넘음')
            sent.setdefault('month', []).append(tag)
    if msgs:
        stamp = dt.datetime.now(KST).strftime('%Y%m%d-%H%M')
        p = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', f'{stamp}-API사용량-경보.md')
        open(p, 'w', encoding='utf-8').write('# API 사용량 경보\n\n- 보낸 곳: ask-usage(서버)\n- 받는 곳: hq\n- 급함: 즉시\n- 할 일: 어느 앱·기능인지 core/ops/ask/README.md 표를 보고 줄일지 판단(확신 80 미만이면 선생님께)\n\n' + '\n'.join('- ' + m for m in msgs) + '\n')
        os.makedirs(A.state, exist_ok=True)
        json.dump(sent, open(ap_, 'w'), ensure_ascii=False)
    print(f'{day}: {len(d)}칸 ${dsum:.2f} · 이번 달 ${tot:.2f}' + (f' · 경보 {len(msgs)}' if msgs else ''))


if __name__ == '__main__':
    main()
