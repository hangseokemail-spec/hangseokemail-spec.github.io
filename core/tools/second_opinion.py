#!/usr/bin/env python3
"""두 번째 시각 — 제미나이가 검토하고, 최종 판단은 클로드 (2026-12-08 17:09 석스님).

석스님: "제미나이를 코드 검토도 넣고.. 다양한 곳에 검증, 검토, 윤문 등에 넣어서 서로 다른 견해를 수용해서 나한테 좀 더 도움이 될 수 있도록
해줘. 최종 판단은 클로드 너가 해. 하지만 의견을 적극 검토는 해주고, 수용할 것은 빠르게 수용하고.. 둘이 싸우지는 말고.. 그냥 검토 의견 들으면
반영할거 반영하고 아닌건 무시하고 하면 됨.. 너와 다른 시각에서 바라보는 것이 필요해서 그래."

규칙(원본 core/projects/hq.md 공통 규칙 '두 번째 시각'):
- 한 번만 묻는다. 제미나이 의견 → 클로드가 하나씩 '받음·일부·버림' → 끝. 되묻거나 반박하지 않는다(사실 오류 지적만 원출처로 확인).
- 기다리느라 일을 멈추지 않는다 — 기한(--until)까지 없으면 클로드 혼자 간다.
- 보내지 않는 것: 키·비밀번호·보유 종목·비중·계좌, 법률·건강·가족 사안 본문, 비공개 저장소의 개인 기록.
- 판정은 효과 장부(core/agents/gemini_eval.py)와 core/agents/second_opinion.jsonl에 남는다 → 일요일 제미나이 주간 보고.

종류(--kind):
  code   코드 검토 — 버그·경계 조건·보안(키 노출)·더 단순한 길·기존 도구와 겹침 (--diff <git 범위> 또는 --src 파일)
  fact   사실·숫자 검증 — 틀렸거나 근거가 약한 주장, 출처와 다른 숫자, 과장 (웹 검색 허용)
  plan   계획·설계·판단 검토 — 빠진 경우, 더 싼 길, 반대 논리, 석스님께 해가 될 위험
  polish 글 윤문 — 석스 브리프는 core/brief/tools/polish.py(칸 단위·자리표 지킴), 그 밖의 글은 이것

    python3 core/tools/second_opinion.py ask  --kind code --id 20261208-gem-rv-polish --diff HEAD~2..HEAD [--note "무엇을 바꿨나"] [--until 17:40]
    python3 core/tools/second_opinion.py ask  --kind plan --id … --src 계획.md
    python3 core/tools/second_opinion.py wait --id … --until 17:40      (0 = 옴 · 3 = 기한 넘음 → 혼자 간다)
    python3 core/tools/second_opinion.py show --id …
    python3 core/tools/second_opinion.py decide --id … --verdict 채택|부분|버림 --took "받은 것 한 줄" [--left "버린 것과 까닭 한 줄"]
ask 뒤에는 허브에 커밋·푸시해야 서버 agent-tasks가 돈다(1~2분). 표준 라이브러리만.
"""
import datetime as dt
import json
import os
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
REQ = os.path.join(ROOT, 'core', 'agents', 'tasks', 'req')
OUT = os.path.join(ROOT, 'core', 'agents', 'tasks', 'out')
LOG = os.path.join(ROOT, 'core', 'agents', 'second_opinion.jsonl')
KST = dt.timezone(dt.timedelta(hours=9))
A = sys.argv[1:]
MAX_CHARS = 60000
import re  # noqa: E402
SECRET = re.compile(r'(-----BEGIN [A-Z ]*PRIVATE KEY|sk-[A-Za-z0-9_-]{20,}|sk-ant-|ghp_[A-Za-z0-9]{20,}|github_pat_|AIza[0-9A-Za-z_-]{30,}|xox[bp]-|Bearer [A-Za-z0-9._-]{20,}|(?i:password|passwd|api_key|secret)\s*[=:]\s*\S{6,})')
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
    'plan': """[계획·판단 검토] 아래 계획·설계·판단을 다른 시각에서 검토하라. 빠진 경우, 더 싸고 단순한 길, 가장 강한 반대 논리,
의뢰인(교사이자 미국 주식 투자자)에게 해가 될 위험, 이미 있는 것과 겹치는 부분을 찾는다.""",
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


def now():
    return dt.datetime.now(KST)


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return d


def material():
    parts = []
    if arg('--diff'):
        kw = dict(capture_output=True, text=True, encoding='utf-8', errors='replace')
        r = subprocess.run(['git', '-C', ROOT, 'diff', '--stat', arg('--diff')], **kw)
        d = subprocess.run(['git', '-C', ROOT, 'diff', '-U3', arg('--diff')], **kw)
        if r.returncode or d.returncode or not d.stdout.strip():
            raise SystemExit(f'git diff 실패·빈 변경({arg("--diff")}): {(d.stderr or r.stderr).strip()[-200:]}')
        parts.append(f'## 변경 요약\n{r.stdout}\n## 변경(diff)\n{d.stdout}')
    for p in args_after('--src'):
        ap = os.path.abspath(p)
        if not ap.startswith(ROOT + os.sep) or any(b in ap for b in BLOCK_PATHS):
            raise SystemExit(f'보내지 않음: {p} — 공개 허브 밖·비공개 경로(키·보유·개인 기록 규칙)')
        try:
            parts.append(f'## 파일 {os.path.relpath(ap, ROOT)}\n' + open(p, encoding='utf-8').read())
        except (OSError, UnicodeDecodeError) as e:
            raise SystemExit(f'읽기 실패 {p}: {type(e).__name__}')
    text = '\n\n'.join(parts)
    m = SECRET.search(text)
    if m:
        raise SystemExit(f'비밀값처럼 보이는 글자가 있어 보내지 않음(…{m.group(0)[:6]}…) — 그 줄을 빼고 다시')
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + '\n\n…(길어서 여기까지 — 앞부분만 검토)'
    return text


def cmd_ask():
    rid, kind = arg('--id'), arg('--kind')
    if not rid or kind not in GUIDE:
        print('--id 와 --kind(code|fact|plan|polish) 필요'); return 1
    body = material()
    if not body.strip():
        print('검토할 자료 없음(--diff 또는 --src)'); return 1
    note = arg('--note')
    req = {'id': rid, 'to': 'gemini', 'rules': 'review', 'kind': kind, 'want': 'json', 'timeout_min': int(arg('--timeout', '15')),
           'title': f'두 번째 시각({kind}) {rid}', 'use': '클로드 결과물 검토 — 최종 판단은 클로드',
           'prompt': COMMON + GUIDE[kind] + (f'\n\n[클로드가 한 일 한 줄] {note}' if note else '') + '\n\n' + body,
           'due': arg('--until'), 'made': now().isoformat(timespec='minutes')}
    os.makedirs(REQ, exist_ok=True)
    p = os.path.join(REQ, f'{rid}.json')
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(req, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)
    print(f'일감 {os.path.relpath(p, ROOT)} · {len(body)}자 — 커밋·푸시하면 서버가 1~2분 안에 제미나이로 돌림')
    return 0


def res_path(rid):
    return os.path.join(OUT, f'{rid}.gemini.json')


def cmd_wait():
    rid, until = arg('--id'), arg('--until')
    end = None
    if until:
        h, m = map(int, until.split(':'))
        end = now().replace(hour=h, minute=m, second=0, microsecond=0)
        if end < now() - dt.timedelta(hours=12):
            end += dt.timedelta(days=1)
    while True:
        g = subprocess.run(['git', '-C', ROOT, 'pull', '-q', '--rebase', '--autostash'], capture_output=True, text=True, encoding='utf-8', errors='replace')
        if g.returncode:
            print('git pull 실패:', (g.stderr or '').strip()[-200:])
            subprocess.run(['git', '-C', ROOT, 'rebase', '--abort'], capture_output=True)
        if os.path.exists(res_path(rid)):
            print('제미나이 의견 옴'); return 0
        err = jload(os.path.join(OUT, f'{rid}.gemini.err.json'), {}) or {}
        if err.get('tries', 0) >= 2 or end is None or now() >= end:
            print('의견 없음(기한·실패) — 클로드 혼자 간다'); return 3
        time.sleep(30)


def cmd_show():
    r = jload(res_path(arg('--id')), {}) or {}
    res = r.get('result') if isinstance(r.get('result'), dict) else {}
    if not res:
        print('결과 없음'); return 1
    print(f'[총평] {res.get("summary", "")}  (route {r.get("route")})')
    its = [x for x in (res.get('items') or []) if isinstance(x, dict)]
    for i, x in enumerate(sorted(its, key=lambda x: {'high': 0, 'mid': 1, 'low': 2}.get(x.get('severity'), 3))):
        print(f'\n{i + 1}. [{x.get("severity")}·{x.get("confidence")}] {x.get("where")}\n   문제: {x.get("issue")}\n   제안: {x.get("suggest")}')
    return 0


def cmd_decide():
    rid, verdict = arg('--id'), arg('--verdict')
    if not rid:
        print('--id 필요'); return 1
    if verdict not in ('채택', '부분', '버림'):
        print('--verdict 채택|부분|버림'); return 1
    row = {'at': now().isoformat(timespec='minutes'), 'id': rid, 'verdict': verdict, 'took': arg('--took', ''), 'left': arg('--left', '')}
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
    ev = os.path.join(ROOT, 'core', 'agents', 'gemini_eval.py')
    if os.path.exists(ev):
        subprocess.run([sys.executable, ev, 'verdict', rid, verdict, (row['took'] + (' / 버림: ' + row['left'] if row['left'] else ''))[:300]])
    print(f'판정 {verdict} — {os.path.relpath(LOG, ROOT)}에 한 줄')
    return 0


def main():
    for c, fn in (('ask', cmd_ask), ('wait', cmd_wait), ('show', cmd_show), ('decide', cmd_decide)):
        if A and A[0] == c:
            return fn()
    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main())
