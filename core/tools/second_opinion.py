#!/usr/bin/env python3
"""두 번째 시각 — GPT·제미나이 두 동료가 검토하고, 최종 판단은 클로드 (2026-12-08 17:09 · 12/9 05:17 석스님).

석스님 12/8: "제미나이를 코드 검토도 넣고.. 다양한 곳에 검증, 검토, 윤문 등에 넣어서 서로 다른 견해를 수용해서 … 최종 판단은 클로드 너가 해.
하지만 의견을 적극 검토는 해주고, 수용할 것은 빠르게 수용하고.. 둘이 싸우지는 말고"
석스님 12/9 05:17: "그 서로 다른 2가지 상위 연산 모델은 너랑 능력치가 비슷하니 그걸 기획이나 코드 검토, 아이디어 차용 … 적극 활용해봐"

규칙(원본 core/projects/hq.md 공통 규칙 '다른 두 상위 모델을 동료로'·'두 번째 시각'):
- 기본으로 GPT·제미나이 둘 다에게 보낸다(배치표 core/agents/routing.json — kind → job → primary). GPT 자리는 그 job의
  until_gpt(없으면 2026-12-20)까지 — 12/21부터는 그 job의 alt(제미나이 등)로 넘긴다. --to 로 직접 고를 수 있다.
- 약 1/3은 그 job의 alt(후보 — 예 code_review는 gemini:carbon)로 보내 비교 표본을 만든다(12/9 05:25 석스님 "그 회사 그 모델이 잘하는지
  체크해서 … 교체해"). 일감 id로 정해져 다시 물어도 같은 쪽. req·판정 장부에 job·slot·seat → 서버 routing-review(일 09:40)가 성적으로 교체.
- 한 번만 묻는다. 동료마다 의견 → 클로드가 동료별로 '채택·부분·버림' → 끝. 되묻거나 반박하지 않는다(사실 오류 지적만 원출처로 확인).
- 기다리느라 일을 멈추지 않는다 — 기한(--until)까지 온 것만으로 간다(늦은 쪽 없이도).
- 보내지 않는 것: 키·비밀번호·보유 종목·비중·계좌, 법률·건강·가족 사안 본문, 비공개 저장소의 개인 기록.
- 판정은 core/agents/second_opinion.jsonl(동료별 한 줄 — who·model·job)과 효과 장부(Antigravity 몫, core/agents/gemini_eval.py)에 남는다.

종류(--kind):
  code   코드 검토 — 버그·경계 조건·보안(키 노출)·더 단순한 길·기존 도구와 겹침 (--diff <git 범위> 또는 --src 파일)
  fact   사실·숫자 검증 — 틀렸거나 근거가 약한 주장, 출처와 다른 숫자, 과장 (웹 검색 허용)
  plan   기획·설계 검토 — 문서 경로(또는 --order <주문 id>)를 받아 '빠진 것·더 나은 길·위험·차용할 아이디어'
  polish 글 윤문 — 석스 브리프는 core/brief/tools/polish.py(칸 단위·자리표 지킴), 그 밖의 글은 이것

    python3 core/tools/second_opinion.py ask  --kind code --diff HEAD~2..HEAD [--id …] [--note "무엇을 바꿨나"] [--until 17:40] [--to gpt,gemini] [--push]
    python3 core/tools/second_opinion.py ask  --kind plan core/b/inbox/설계.md [--order O-hq-외부연산총동원] [--push]
    python3 core/tools/second_opinion.py wait --id … --until 17:40      (0 = 하나 이상 옴 · 3 = 기한까지 아무것도 안 옴 → 혼자 간다)
    python3 core/tools/second_opinion.py show --id …                    (동료별로 따로)
    python3 core/tools/second_opinion.py decide --id … [--who gpt|gemini] --verdict 채택|부분|버림 --took "받은 것 한 줄" [--left "버린 것과 까닭 한 줄"]
      (--who 없이 부르면 결과가 온 동료 모두에게 같은 판정 — 따로 남기려면 동료마다 한 번씩)
--id가 없으면 <YYYYMMDD-HHMM>-so-<kind>. ask 뒤에는 허브에 커밋·푸시해야 서버 agent-tasks가 돈다(1~2분) — --push면 이 도구가 한다.
표준 라이브러리만.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
REQ = os.path.join(ROOT, 'core', 'agents', 'tasks', 'req')
CLI_DIR = os.path.join(ROOT, 'core', 'agents', 'tasks', 'cli')   # 12/20 CLI 바로 부르기 기록(cli_now.py)
OUT = os.path.join(ROOT, 'core', 'agents', 'tasks', 'out')
LOG = os.path.join(ROOT, 'core', 'agents', 'second_opinion.jsonl')
ROUTING = os.path.join(ROOT, 'core', 'agents', 'routing.json')
ORDERS = os.path.join(ROOT, 'core', 'orders')
KIND_JOB = {'code': 'code_review', 'plan': 'plan_review', 'fact': 'numbers_xcheck', 'polish': None}  # 배치표 job 이름
GPT_LAST = '2099-12-31'  # 12/12 17:08 석스님 'gpt는 유지' — 종료일 없음(먼 날짜로 둠)
PEERS = ('gpt', 'gemini')
KST = dt.timezone(dt.timedelta(hours=9))
A = sys.argv[1:]
MAX_CHARS = 60000
SECRET = re.compile(r'(-----BEGIN [A-Z ]*PRIVATE KEY|sk-[A-Za-z0-9_-]{20,}|sk-ant-|ghp_[A-Za-z0-9]{20,}|github_pat_|AIza[0-9A-Za-z_-]{30,}|xox[bp]-|Bearer [A-Za-z0-9._-]{20,}|(?i:password|passwd|api_key|secret)\s*[=:]\s*(?!re\.|os\.|json\.|arg\(|None\b|True\b|False\b|[(\[{])[\x27"]?[^\s,)]{6,})')  # 코드 꼴 값(re.compile(·os.environ·괄호)은 뺌
SECRET_DEF = re.compile(r'^[+\- ]?\s*SECRET = re\.compile\(r')   # 거르기 정규식 정의 줄(이 파일 자신)만 예외
BLOCK_PATHS = ('seoks-ledger', '.env', '/.ssh', 'credentials', 'secrets')

COMMON = """너는 다른 AI(클로드)가 만든 결과물을 검토하는 '두 번째 시각'이다. 클로드와 다른 관점에서 보는 것이 네 몫이다.
- 칭찬·요약은 짧게, 고칠 점을 구체적으로. 고칠 필요 없는 것은 쓰지 않는다. 확신이 없으면 confidence를 낮게.
- 결정권은 클로드에게 있다. 의견만 낸다.
출력: JSON 하나만.
{"summary": "한두 문장 총평", "items": [{"where": "파일·줄·칸·문단", "issue": "무엇이 문제인가", "suggest": "어떻게 바꾸면 되나(구체적으로)",
  "severity": "high|mid|low", "confidence": 0-100}]}
"""
GUIDE = {
    'code': """[코드 검토] 아래 변경을 검토하라. 볼 것: 실제로 깨질 버그·경계 조건(빈 값·날짜·시간대·인코딩), 실패할 때 조용히 넘어가는 곳,
키·비밀값이 출력·커밋될 위험, 같은 일을 하는 기존 코드와의 겹침, 더 단순한 방법, 서버 시간·메모리 한계. 스타일 지적은 하지 않는다.""",
    'fact': """[사실·숫자 검증] 아래 글의 사실 주장과 숫자를 검증하라. 필요하면 웹을 찾아 출처 이름·날짜·주소를 issue에 적는다.
틀린 숫자·날짜, 근거보다 센 단정, 인과 비약, 빠진 중요한 반대 사실을 찾는다. 확인 못 한 것은 '[추정]'이라고 밝힌다.""",
    'plan': """[기획·설계 검토] 아래 주문·설계·판단 문서를 같은 급의 동료로서 다른 시각에서 검토하라. 네 가지를 찾는다:
① 빠진 것(빠진 경우·단계·실패 때 대비) ② 더 나은 길(더 싸고 단순하거나 이미 있는 것을 다시 쓰는 길) ③ 위험(의뢰인 — 교사이자
미국 주식 투자자 — 에게 해가 될 위험, 가장 강한 반대 논리) ④ 차용할 아이디어(다른 서비스·연구·도구에서 잘 된 방식 — 어디서 본 것인지 밝힌다).
items마다 "type": "빠진 것|더 나은 길|위험|차용 아이디어" 칸을 더 넣고, 차용 아이디어는 2개 이상 낸다(마땅한 게 없으면 confidence를 낮게).""",
    'polish': """[윤문] 아래 글을 의뢰인이 한 번 읽고 바로 이해하도록 표현만 검토하라. 결론이 앞에 오는가, 문장이 너무 긴가, 압축·비유·번역투가
뜻을 흐리는가, 전문 용어 풀이가 필요한가. 사실·숫자·주장 세기는 바꾸지 않는다. suggest에 고친 문장 전체를 넣는다.""",
}


def arg(name, d=None):
    return A[A.index(name) + 1] if name in A and A.index(name) + 1 < len(A) else d


def args_after(name):
    out = []
    if name in A:
        for x in A[A.index(name) + 1:]:
            if x.startswith('--'):
                break
            out.append(x)
    return out


FLAGS = ('--push',)   # 값 없는 옵션


def positional():
    """ask 뒤 옵션 값이 아닌 낱말 = 문서 경로(ask --kind plan 설계.md)."""
    out = []
    for i, x in enumerate(A[1:], 1):
        prev = A[i - 1]
        if not x.startswith('--') and (not prev.startswith('--') or prev in FLAGS) and x not in out:
            out.append(x)
    return out


def now():
    return dt.datetime.now(KST)


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return d


def git(*a):
    try:
        return subprocess.run(['git', '-C', ROOT, *a], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=90)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(a, 124, '', 'git 90초 넘음')


def order_text(oid):
    """core/orders/*.md 에서 '## <oid> ' 절 하나(다음 '## '까지)."""
    for fn in sorted(os.listdir(ORDERS)):
        if not fn.endswith('.md'):
            continue
        t = open(os.path.join(ORDERS, fn), encoding='utf-8').read()
        m = re.search(r'^## ' + re.escape(oid) + r'(?=[\s\[]).*?(?=^## |\Z)', t, re.M | re.S)
        if m:
            return f'## 주문 {oid} (core/orders/{fn})\n' + m.group(0)
    raise SystemExit(f'주문 {oid}를 core/orders/*.md에서 못 찾음')


def material():
    parts = []
    if arg('--order'):
        parts.append(order_text(arg('--order')))
    if arg('--diff'):
        names = git('diff', '--name-status', '-M', arg('--diff')).stdout.split()
        bad = [n for n in names if any(b in n for b in BLOCK_PATHS)]
        if bad:
            raise SystemExit(f'보내지 않음: 변경에 비공개·비밀 경로가 있음({bad[0]}) — 범위를 좁혀 다시')
        r = git('diff', '--stat', arg('--diff'))
        d = git('diff', '-U3', arg('--diff'))
        if r.returncode or d.returncode or not d.stdout.strip():
            raise SystemExit(f'git diff 실패·빈 변경({arg("--diff")}): {(d.stderr or r.stderr).strip()[-200:]}')
        parts.append(f'## 변경 요약\n{r.stdout}\n## 변경(diff)\n{d.stdout}')
    for p in list(dict.fromkeys(args_after('--src') + positional())):
        ap, rp = os.path.abspath(p), os.path.realpath(p)
        if any(not x.startswith(os.path.realpath(ROOT) + os.sep) and not x.startswith(ROOT + os.sep) for x in (ap, rp)) \
                or any(b in x for b in BLOCK_PATHS for x in (ap, rp)):
            raise SystemExit(f'보내지 않음: {p} — 공개 허브 밖·비공개 경로(키·보유·개인 기록 규칙)')
        try:
            parts.append(f'## 파일 {os.path.relpath(ap, ROOT)}\n' + open(p, encoding='utf-8').read(MAX_CHARS * 2))
        except (OSError, UnicodeDecodeError) as e:
            raise SystemExit(f'읽기 실패 {p}: {type(e).__name__}')
    text = '\n\n'.join(parts)
    check_secret(text)
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + '\n\n…(길어서 여기까지 — 앞부분만 검토)'
    return text


def check_secret(text):
    """보내기 직전 검사(자료·메모 모두). 걸리면 멈추고 줄 번호만 알림(값은 안 보임)."""
    for i, l in enumerate(text.splitlines(), 1):
        if not SECRET_DEF.search(l) and SECRET.search(l):
            raise SystemExit(f'비밀값처럼 보이는 글자가 {i}번째 줄에 있어 보내지 않음 — 그 줄을 빼고 다시')


def seats(text):
    """배치표 칸 글('both:gpt+gemini'·'gemini:carbon'·'gpt x1-3 + gemini x1-3') → 동료 목록."""
    t = str(text or '').lower()
    return [w for w in PEERS if w in t]


def peers(kind, today=None):
    """kind → 배치표 job → 보낼 동료. 기본 GPT·제미나이 둘 다, GPT는 until_gpt까지(지나면 alt로)."""
    today = today or now().date().isoformat()
    job = KIND_JOB.get(kind)
    j = ((jload(ROUTING, {}) or {}).get('jobs') or {}).get(job) or {}
    who = seats(j.get('primary')) or list(PEERS)
    if 'gpt' in who and today > (j.get('until_gpt') or GPT_LAST):
        who = [w for w in who if w != 'gpt'] + [w for w in seats(j.get('alt')) if w != 'gpt' and w not in who]
    return job, (who or ['gemini'])


def route_peers(kind, key):
    """배치표 pick(core/tools/routing.py — 약 1/3 후보) → (job, 동료, slot, target, 제미나이 모델). 배치표가 없으면 peers()."""
    job = KIND_JOB.get(kind)
    p = None
    if job:
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import routing as R
            p = R.pick(job, key, only_runnable=True)
        except Exception:  # noqa: BLE001
            p = None
    who = [st['company'] for st in (p or {}).get('seats') or [] if st['company'] in PEERS]
    if not p or not who:
        job, who = peers(kind)
        return job, who, None, None, None
    model = next((st['model'] for st in p['seats'] if st['company'] == 'gemini' and st.get('model')), None)
    return job, list(dict.fromkeys(who)), p['slot'], p['target'], model


def push_req(p, rid):
    """--push: 일감 한 장만 커밋·올림(다른 바뀐 파일은 건드리지 않음)."""
    rel = os.path.relpath(p, ROOT)
    git('add', rel)
    c = git('-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com',
            'commit', '-q', '-m', f'두 번째 시각 일감 {rid}', '--', rel)
    if c.returncode:
        print('커밋 실패:', (c.stderr or c.stdout).strip()[-200:]); return 1
    for _ in range(3):
        pl = git('pull', '-q', '--rebase', '--autostash', 'origin', 'main')
        if pl.returncode:
            git('rebase', '--abort')
            print('pull 실패 — 손으로 맞춘 뒤 git push:', (pl.stderr or '').strip()[-160:]); return 1
        ahead = git('rev-list', '--count', 'origin/main..HEAD').stdout.strip()
        if ahead != '1':
            print(f'올리지 않음: origin/main보다 앞선 커밋이 {ahead}개(이 일감 한 장만 올려야 함) — 손으로 확인 뒤 git push'); return 1
        if git('push', '-q', 'origin', 'HEAD:main').returncode == 0:
            print('올림 — 서버 agent-tasks가 1~2분 안에 돈다'); return 0
        time.sleep(5)
    print('올리기 실패 — 손으로 git push'); return 1


def cmd_ask():
    kind = arg('--kind')
    if kind not in GUIDE:
        print('--kind(code|fact|plan|polish) 필요'); return 1
    rid = arg('--id') or f'{now().strftime("%Y%m%d-%H%M%S")}-so-{kind}'
    body = material()
    if not body.strip():
        print('검토할 자료 없음(--diff · --src · 문서 경로 · --order)'); return 1
    job, who, slot, target, gmodel = route_peers(kind, rid)
    if arg('--to'):
        who = [w for w in arg('--to').replace(' ', '').split(',') if w in PEERS + ('claude',)] or who
        slot, target, gmodel = 'fixed', None, None
    note = arg('--note')
    if note:
        check_secret(note)
    req = {'id': rid, 'to': who, 'rules': 'review', 'kind': kind, 'job': job, 'want': 'json', 'timeout_min': int(arg('--timeout', '15')),
           'slot': slot or 'fixed', 'target': target,
           'title': f'두 번째 시각({kind}) {rid}', 'use': '클로드 결과물 검토 — 최종 판단은 클로드',
           'prompt': COMMON + GUIDE[kind] + (f'\n\n[클로드가 한 일 한 줄] {note}' if note else '') + '\n\n' + body,
           'due': arg('--until'), 'made': now().isoformat(timespec='minutes')}
    if gmodel:
        req['gmodel'] = gmodel  # 제미나이 자리 모델(예 carbon) — cli_now가 agy 모델로
    req = {k: v for k, v in req.items() if v is not None}
    # 12/20 10:54 석스님 "gpt, 제미나이는 무조건 cli로 불러" — 서버 일감 통로(tasks/req)로 보내지 않고 이 컴퓨터 CLI로 바로
    if os.path.exists(os.path.join(REQ, f'{rid}.json')) or os.path.exists(os.path.join(CLI_DIR, f'{rid}.json')):
        print(f'이미 있는 일감 {rid} — 새 --id로'); return 1
    sys.path.insert(0, os.path.join(ROOT, 'core', 'agents'))
    import cli_now
    h = cli_now.have()
    run_who = [w for w in who if w in h and h[w]]
    miss = [w for w in who if w not in run_who and w != 'claude']
    print(f'CLI로 바로 · {len(body)}자 · 동료 {"+".join(who)}(job {job or "-"} · {req.get("slot")}{" " + target if target else ""})')
    if not run_who:
        print(cli_now.NO_CLI.format(miss='·'.join({'gpt': 'codex', 'gemini': 'agy'}.get(w, w) for w in miss), args='core/tools/second_opinion.py ' + ' '.join(A)))
        return 2
    for w, m in cli_now.run(req, run_who, push='--push' in A).items():
        print(f'  {w}: {m}')
    if miss:
        print('  CLI 없어 못 부른 쪽: ' + '+'.join(miss) + ' — 석스님 PC에서 다시(서버로 보내지 않음)')
    return 0


def res_path(rid, who='gemini'):
    return os.path.join(OUT, f'{rid}.{who}.json')


def asked(rid):
    """그 일감이 보낸 동료 목록(옛 일감은 'to'가 'gemini' 글자)."""
    to = (jload(os.path.join(CLI_DIR, f'{rid}.json'), None) or jload(os.path.join(REQ, f'{rid}.json'), {}) or {}).get('to') or 'gemini'
    return list(PEERS) if to == 'both' else ([to] if isinstance(to, str) else list(dict.fromkeys(to)))


def arrived(rid):
    """읽을 수 있는 결과(result가 dict)가 온 동료."""
    return [w for w in asked(rid) if isinstance((jload(res_path(rid, w), {}) or {}).get('result'), dict)]


def gave_up(rid, w):
    return ((jload(os.path.join(OUT, f'{rid}.{w}.err.json'), {}) or {}).get('tries', 0)) >= 2


def cmd_wait():
    rid, until = arg('--id'), arg('--until')
    end = None
    if until:
        h, m = map(int, until.split(':'))
        end = now().replace(hour=h, minute=m, second=0, microsecond=0)
        if end < now() - dt.timedelta(hours=12):
            end += dt.timedelta(days=1)
    while True:
        g = git('pull', '-q', '--rebase', '--autostash')
        if g.returncode:
            print('git pull 실패:', (g.stderr or '').strip()[-200:])
            git('rebase', '--abort')
        want, got = asked(rid), arrived(rid)
        waiting = [w for w in want if w not in got and not gave_up(rid, w)]
        if not waiting or end is None or now() >= end:
            if got:
                miss = [w for w in want if w not in got]
                print(f'의견 옴: {"+".join(got)}' + (f' · 안 옴: {"+".join(miss)}(그대로 간다)' if miss else ''))
                return 0
            print('의견 없음(기한·실패) — 클로드 혼자 간다'); return 3
        time.sleep(30)


def cmd_show():
    rid = arg('--id')
    shown = 0
    for w in asked(rid):
        r = jload(res_path(rid, w), {}) or {}
        res = r.get('result') if isinstance(r.get('result'), dict) else {}
        if not res:
            print(f'\n=== {w}: 결과 없음' + (' (실패 2번 — 포기)' if gave_up(rid, w) else ''))
            continue
        shown += 1
        print(f'\n=== {w} [총평] {res.get("summary", "")}  (모델 {r.get("model")} · route {r.get("route")})')
        its = [x for x in (res.get('items') or []) if isinstance(x, dict)]
        for i, x in enumerate(sorted(its, key=lambda x: {'high': 0, 'mid': 1, 'low': 2}.get(x.get('severity'), 3))):
            typ = f'{x.get("type")}·' if x.get('type') else ''
            print(f'\n{i + 1}. [{typ}{x.get("severity")}·{x.get("confidence")}] {x.get("where")}\n   문제: {x.get("issue")}\n   제안: {x.get("suggest")}')
    if not shown:
        print('결과 없음'); return 1
    return 0


def seat_name(who, model):
    """판정 장부 자리 이름(예 gemini:carbon·gpt) — 배치표 성적표(core/tools/routing_review.py)가 job×자리로 묶는다."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import routing as R
        return R.seat_of_result(who, model)
    except Exception:  # noqa: BLE001
        return who


def cmd_decide():
    rid, verdict = arg('--id'), arg('--verdict')
    if not rid:
        print('--id 필요'); return 1
    if verdict not in ('채택', '부분', '버림'):
        print('--verdict 채택|부분|버림'); return 1
    who, got = arg('--who'), arrived(rid)
    if who and who not in got:
        print(f'{who}: 이 일감에 결과가 온 동료가 아님(온 동료: {"+".join(got) or "없음"})'); return 1
    targets = [who] if who else got
    if not targets:
        print('결과가 온 동료가 없음 — 판정할 것 없음'); return 1
    req = jload(os.path.join(CLI_DIR, f'{rid}.json'), None) or jload(os.path.join(REQ, f'{rid}.json'), {}) or {}
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    ev = os.path.join(ROOT, 'core', 'agents', 'gemini_eval.py')
    for w in targets:
        meta = jload(res_path(rid, w), {}) or {}
        row = {'at': now().isoformat(timespec='minutes'), 'id': rid, 'who': w, 'model': meta.get('model'), 'route': meta.get('route'),
               'kind': req.get('kind'), 'job': req.get('job'), 'slot': req.get('slot'), 'seat': seat_name(w, meta.get('model')),
               'verdict': verdict, 'took': arg('--took', ''), 'left': arg('--left', '')}
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
        if w != 'gpt' and os.path.exists(ev):  # 효과 장부는 Antigravity 몫(제미나이·Claude)만 — GPT는 위 장부의 who로 센다
            subprocess.run([sys.executable, ev, 'verdict', rid, verdict, (row['took'] + (' / 버림: ' + row['left'] if row['left'] else ''))[:300]])
        print(f'판정 {w} {verdict} — {os.path.relpath(LOG, ROOT)}에 한 줄')
    return 0


def main():
    for c, fn in (('ask', cmd_ask), ('wait', cmd_wait), ('show', cmd_show), ('decide', cmd_decide)):
        if A and A[0] == c:
            return fn()
    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main())
