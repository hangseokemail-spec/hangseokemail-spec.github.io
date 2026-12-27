#!/usr/bin/env python3
"""공지·지침 변경 점검 · 문서 정리 제안 · 테스트 초안 — 서버 Claude API(work) (주문 O-hq-외부연산총동원 10번, 2026-12-09 B — 12/10 몫을 오늘로).

석스님 12/9 14:45 "Api 적극 활용하고 있어?" — 세션(A·B 구독)이 틈틈이 하던 잡일을 세션 밖으로. Antigravity 안 Claude는 쓰지 않는다(클로드는 우리 API).
코드 먼저(12/8 22:15): 바뀐 문서·코드 고르기, 문서 속 경로가 실제로 있는지, 테스트 없는 파이썬 찾기는 전부 코드. 뜻을 읽어야 하는 부분만 API 한 번.

  python3 core/tools/doc_watch.py run [--hours 24] [--dry]     # 지난 N시간 바뀐 지침·공지 → core/ops/doc_watch/<날짜>.md(+.json)
  python3 core/tools/doc_watch.py check                         # 오늘 이미 했거나 바뀐 문서가 없으면 0(skip_if)

API 몫: 예산판 칸 misc(work 등급), 한 회 입력 약 60KB 안(코드가 줄임). 결과는 제안이다 — 고치기는 그 문서 주인(전략실·각 앱)이 한다.
공개 저장소라 비밀·보유 종목은 보내지 않는다(문서 diff만, .env·seoks-ledger 경로 제외).
"""
import argparse, datetime as dt, glob, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
KST = dt.timezone(dt.timedelta(hours=9))
OUT = os.path.join(HUB, 'core', 'ops', 'doc_watch')
DOC_RE = re.compile(r'(^|/)(CLAUDE|GUIDE|SKILL|README|AGENTS|GEMINI|CHANNEL|COMPUTE_NOTICE|CONTRACT|PLAN|NOW|RUN[-_][^/]*|[^/]*RUNBOOK[^/]*)\.md$')
SKIP = ('core/b/inbox/', 'core/b/results/', 'core/signal/', 'core/agents/tasks/', 'core/claims/', 'seoks-ledger', '.env')
MAX_DIFF = 60000
PATH_RE = re.compile(r'`((?:core|brief|radar|stock|chart|desk|wealth|tools|icons)/[A-Za-z0-9_./<>*{}-]+)`')

SYS = """너는 Seoks 지휘 본부의 '지침·공지 점검' 일꾼이다. 아래는 지난 하루 바뀐 지침·공지 문서의 diff와, 코드가 미리 찾은 문제(없는 경로·테스트 없는 파이썬)다.
할 일 세 가지를 JSON 하나로 낸다(설명·코드 울타리 없이):
{"conflicts":[{"file":"","rule":"바뀐 규칙 한 줄","clash":"부딪히는 다른 규칙(파일·문구)","fix":"구체적인 고침 한 줄"}],
 "tidy":[{"file":"","what":"겹침·옛 날짜·지운 앱 이름·되풀이 등","fix":"구체적인 고침 한 줄"}],
 "tests":[{"file":"고칠 파이썬","test_file":"새 시험 파일 이름","draft":"pytest 없이 python3로 도는 짧은 시험 코드(20줄 안)"}]}
규칙: 한국어 한다체. diff에 없는 사실을 지어내지 않는다. 문제가 없으면 빈 목록. 각 목록 5개 이하, 중요한 것 먼저.
tests는 코드가 준 '테스트 없는 파이썬' 목록에서 2개까지만, 함수 이름·인자만 보고 확실한 것만 쓴다.
보유 종목·비중·키·비밀번호는 쓰지 않는다."""


def now():
    return dt.datetime.now(KST)


def git(*a):
    return subprocess.run(['git', '-C', HUB] + list(a), capture_output=True, text=True).stdout


def changed(hours):
    since = f'{hours} hours ago'
    files = [l.strip() for l in git('log', f'--since={since}', '--name-only', '--pretty=format:').splitlines() if l.strip()]
    seen, docs, pys = set(), [], []
    for f in files:
        if f in seen or any(s in f for s in SKIP) or not os.path.exists(os.path.join(HUB, f)):
            continue
        seen.add(f)
        if DOC_RE.search(f):
            docs.append(f)
        elif f.endswith('.py') and not f.endswith('_test.py') and '/test' not in f:
            pys.append(f)
    return docs, pys


def base_rev(hours):
    revs = git('rev-list', f'--since={hours} hours ago', '--reverse', 'HEAD').split()
    if not revs:
        return 'HEAD'
    ok = subprocess.run(['git', '-C', HUB, 'rev-parse', '-q', '--verify', revs[0] + '^'], capture_output=True).returncode == 0
    return revs[0] + '^' if ok else revs[0]   # 얕은 사본이면 첫 커밋부터


def doc_diffs(docs, hours):
    base, out, n = base_rev(hours), [], 0
    for f in docs:
        d = git('diff', '--unified=1', base, 'HEAD', '--', f)
        if not d.strip():
            continue
        d = '\n'.join(l for l in d.splitlines() if not l.startswith(('index ', '--- ', '+++ ')))
        if n + len(d) > MAX_DIFF:
            d = d[:max(0, MAX_DIFF - n)] + '\n…(잘림)'
        out.append(f'### {f}\n{d}')
        n += len(d)
        if n >= MAX_DIFF:
            break
    return '\n\n'.join(out)


def missing_paths(docs):
    """문서의 `경로`가 저장소에 없는 것(코드 점검) — 틀 글자(<날짜>·*·{})가 든 경로는 건너뜀."""
    bad = []
    for f in docs:
        try:
            txt = open(os.path.join(HUB, f), encoding='utf-8').read()
        except Exception:
            continue
        for p in sorted(set(PATH_RE.findall(txt))):
            if re.search(r'[<>*{}]', p):
                continue
            if not os.path.exists(os.path.join(HUB, p.rstrip('/'))):
                bad.append({'file': f, 'path': p})
    return bad[:40]


def skill_problems():
    """스킬 원본 점검(core/tools/skill_check.py, 모델 0) — 어긋나도 이 작업을 멈추지 않는다."""
    try:
        import skill_check
        return skill_check.check()
    except Exception as e:  # noqa: BLE001
        return [f'skill_check 실패: {type(e).__name__}']


def untested(pys):
    out = []
    for f in pys:
        stem = f[:-3]
        if any(os.path.exists(os.path.join(HUB, c)) for c in (stem + '_test.py', os.path.join(os.path.dirname(f), 'test_' + os.path.basename(f)))):
            continue
        try:
            src = open(os.path.join(HUB, f), encoding='utf-8').read()
        except Exception:
            continue
        sigs = re.findall(r'^def ([a-z_][a-z0-9_]*\([^)]*\))', src, re.M)[:12]
        if sigs:
            out.append({'file': f, 'defs': sigs})
    return out[:6]


def salvage(text):
    """끊긴 답에서 다 닫힌 항목({…})만 목록별로 건진다. 건질 것이 없으면 빈 dict."""
    out, dec = {}, json.JSONDecoder()
    for key in ('conflicts', 'tidy', 'tests'):
        m = re.search(r'"%s"\s*:\s*\[' % key, text or '')
        if not m:
            continue
        i, items = m.end(), []
        while True:
            while i < len(text) and text[i] in ' \r\n\t,':
                i += 1
            if i >= len(text) or text[i] != '{':
                break
            try:
                obj, i = dec.raw_decode(text, i)
            except ValueError:
                break
            items.append(obj)
        if items:
            out[key] = items
    return out


def done_today():
    return os.path.exists(os.path.join(OUT, now().strftime('%Y-%m-%d') + '.json'))


def cmd_check(a):
    if done_today():
        return 0
    docs, _ = changed(a.hours)
    return 1 if docs else 0


def render(day, docs, res, miss, cost, by='서버 Claude API(work)'):
    L = [f'# 지침·공지 점검 {day} — {by} · core/tools/doc_watch.py', '',
         f'바뀐 문서 {len(docs)}개: ' + ', '.join(f'`{d}`' for d in docs), '']
    if miss:
        L += ['## 없는 경로(코드 점검)', ''] + [f"- `{m['file']}` → `{m['path']}`" for m in miss] + ['']
    sk = skill_problems()
    if sk:
        L += ['## 스킬 원본 점검(코드)', ''] + [f'- {x}' for x in sk[:30]] + ['']
    for key, title in (('conflicts', '부딪히는 규칙'), ('tidy', '문서 정리'), ('tests', '테스트 초안')):
        items = res.get(key) or []
        L += [f'## {title} ({len(items)})', '']
        for it in items:
            if key == 'tests':
                L += [f"- `{it.get('file')}` → `{it.get('test_file')}`", '```python', str(it.get('draft') or '').strip(), '```']
            elif key == 'conflicts':
                L.append(f"- `{it.get('file')}` — {it.get('rule')} ↔ {it.get('clash')} → **{it.get('fix')}**")
            else:
                L.append(f"- `{it.get('file')}` — {it.get('what')} → **{it.get('fix')}**")
        L.append('')
    if res.get('partial'):
        L.append('답이 두 번 끊겨 다 닫힌 항목만 실음.')
    if cost:
        L.append(f"비용: 호출 {cost.get('calls')} · ${cost.get('usd', 0):.3f}")
    return '\n'.join(L) + '\n'


def write(day, docs, res, miss, nt, cost, by):
    os.makedirs(OUT, exist_ok=True)
    json.dump({'date': day, 'made_at': now().isoformat(timespec='minutes'), 'by': by, 'docs': docs, 'missing_paths': miss, 'untested': nt,
               'partial': bool(res.get('partial')), **{k: res.get(k) or [] for k in ('conflicts', 'tidy', 'tests')}, 'cost': cost},
              open(os.path.join(OUT, day + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(os.path.join(OUT, day + '.md'), 'w', encoding='utf-8').write(render(day, docs, res, miss, cost, by))
    print(f"지침 점검 {day}: 문서 {len(docs)} · 충돌 {len(res.get('conflicts') or [])} · 정리 {len(res.get('tidy') or [])} · 테스트 {len(res.get('tests') or [])} · {by}")


# 서버 키가 달 한도로 막힌 동안에는 아스트라에게 묻는다(12/27 석스님 "연산 부족하면 다른애를 활용해서 일을 끝까지 마무리 해"). 지침과 공지는 공개 글이라 일감 통로를 쓴다
TASKS = os.path.join(HUB, 'core', 'agents', 'tasks')


def ask_astra(day, docs, miss, nt, user):
    rid = f"{day.replace('-', '')}-gpt-지침점검"
    json.dump({'id': rid, 'to': 'gpt', 'title': '지침과 공지 하루치 점검', 'rules': 'work', 'want': 'json', 'timeout_min': 20, 'job': 'doc-watch',
               'side': {'day': day, 'docs': docs, 'miss': miss, 'nt': nt}, 'prompt': SYS + '\n\n' + user},
              open(os.path.join(TASKS, 'req', rid + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'서버 키가 막혀 아스트라에게 맡김: {rid}. 답은 다음 회차가 받는다')


def collect():
    """앞서 아스트라에게 맡긴 답을 받아 그날 점검으로 쓴다"""
    for p in sorted(glob.glob(os.path.join(TASKS, 'req', '*-gpt-지침점검.json')))[-7:]:
        try:
            s = json.load(open(p, encoding='utf-8'))['side']
            if os.path.exists(os.path.join(OUT, s['day'] + '.json')):
                continue
            res = json.load(open(os.path.join(TASKS, 'out', os.path.basename(p)[:-5] + '.gpt.json'), encoding='utf-8'))['result']
        except (OSError, ValueError, KeyError):
            continue
        if isinstance(res, dict):
            write(s['day'], s['docs'], res, s['miss'], s['nt'], {}, '아스트라')


def cmd_run(a):
    if not a.dry:
        collect()
    day = now().strftime('%Y-%m-%d')
    docs, pys = changed(a.hours)
    if not docs:
        print('바뀐 지침·공지 없음')
        return 0
    diff = doc_diffs(docs, a.hours)
    miss, nt = missing_paths(docs), untested(pys)
    user = (f'[바뀐 문서 diff — 지난 {a.hours}시간]\n{diff}\n\n[코드가 찾은 없는 경로]\n{json.dumps(miss, ensure_ascii=False)}\n\n'
            f'[테스트 없는 파이썬(함수 머리)]\n{json.dumps(nt, ensure_ascii=False)}')
    if a.dry:
        print(f'문서 {len(docs)} · diff {len(diff)}자 · 없는 경로 {len(miss)} · 테스트 없음 {len(nt)} · 스킬 문제 {len(skill_problems())}')
        return 0
    sys.path.insert(0, os.path.join(HUB, 'core', 'agents'))
    import api_down
    if api_down.live():
        ask_astra(day, docs, miss, [x['file'] for x in nt], user)
        return 0
    import claude_api as CA
    m = CA.Meter('hq', 'doc-watch', target=day, bucket='misc')
    m.route = {'rjob': 'doc_watch', 'slot': 'fixed'}
    # 12/18 22:15 '답이 끊김'으로 3번 실패 → 상한 6000→12000, 그래도 끊기면 시험 초안 없이 짧게 한 번 더(12/19 전략실)
    raw = CA.call(m, '지침·공지 점검', 'work', [SYS], [user], max_tokens=12000, tries=3, bucket='misc')
    try:
        res = CA.parse_json(raw) or {}
    except ValueError:
        short = SYS + '\n이번에는 tests를 빈 목록으로 두고, 각 목록 3개 이하·한 줄씩 짧게.'
        raw2 = CA.call(m, '지침·공지 점검(짧게)', 'work', [short], [user], max_tokens=6000, tries=2, bucket='misc')
        try:
            res = CA.parse_json(raw2) or {}
        except ValueError:   # 두 번 다 끊겨도 실패로 끝내지 않고 닫힌 항목만 살린다(12/19 B — 더 묻지 않음)
            res = salvage(raw2) or salvage(raw)
            res['partial'] = True
    cost = {'calls': len(m.calls), 'usd': m.usd}
    write(day, docs, res, miss, [x['file'] for x in nt], cost, '서버 Claude API(work)')
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--hours', type=int, default=24); r.add_argument('--dry', action='store_true')
    c = sub.add_parser('check'); c.add_argument('--hours', type=int, default=24)
    a = ap.parse_args()
    sys.exit({'run': cmd_run, 'check': cmd_check}[a.cmd](a))


if __name__ == '__main__':
    main()
