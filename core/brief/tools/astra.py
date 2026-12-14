#!/usr/bin/env python3
"""석스 브리프 아스트라(GPT 6.3) 최종 검토 — 로직·판단·해석 한 번 (RUN-front 5-1b, 12/15 판부터).

석스님 12/14 20:13 "일간지 다 나오면 아스트로 6.3한테 검토 한번만 받자.. 최종적으로~ 그거 반영해서 마무리하는 형태로",
20:21 "아스트라한테 받아야 하는건 윤문 같은게 아니라 로직, 판단, 기사를 해석하는 관점 같은거야.. 윤문은 gemini, 피클, 뮤즈 같은 애들 시켜".

흐름(07:57 → 08:10 → 08:16):
  1) req     판(hold/<날짜> front.json + brief.json)의 판단 칸을 뽑아 일감 통로 req/<YYYYMMDD>-gpt-astra-brief.json(to gpt, model gpt-6.3-astra,
             rules review, want json, timeout 12)에 올림 — --push면 그 한 장만 커밋·푸시(서버 agent-tasks가 1~2분 안에 돎)
  2) wait    out/<id>.gpt.json이 올 때까지 git pull로 기다림 — 기한(판 날짜의 astra_due, 08:10)을 넘기거나 모양이 틀리면 끝 코드 3(기다리지 않고 잠금),
             기한 뒤 도착은 4(그 지적은 RUN-front 5-1b 3 — 낮 개정판 기준만)
  3) show    지적을 중요한 순으로 펼침(편집장이 하나씩 판정)
  4) decide  편집장 판정 파일을 기록(core/brief/astra/<id>.json)하고 second_opinion.py decide --who gpt로 판정 장부에 한 줄
             (판정은 고친 뒤 `polish.py finish` — 이 도구는 판을 고치지 않는다. 숫자는 아스트라 값이 아니라 풀과 대조해서만)

    python3 core/brief/tools/astra.py req    --date 2026-12-15 [--hold core/brief/hold/2026-12-15] [--id …] [--timeout 12] [--push] [--dry]
    python3 core/brief/tools/astra.py wait   --date 2026-12-15 [--id …] [--until 08:10]
    python3 core/brief/tools/astra.py show   --date 2026-12-15 [--id …]
    python3 core/brief/tools/astra.py decide --date 2026-12-15 [--id …] --decisions D/astra-decisions.json [--dry]
    python3 core/brief/tools/astra.py prompt --date 2026-12-12 [--hold …]     (보낼 본문만 보기 — 시험)

판정 파일 모양: [{"n": 1, "verdict": "받음|버림", "note": "버리면 까닭 한 줄 · 받으면 무엇을 고쳤나"}]  (n은 show 번호 = issues 순서 1부터)
  판정 장부 verdict: 모두 받음 → 채택, 모두 버림 → 버림, 섞임 → 부분.
한 번만 — 되돌려 보내기·재검토 요청 없음. 윤문(문장)은 5-1(polish.py — 제미나이 → 뮤즈 → 피클)이 맡는다. 표준 라이브러리만.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
REQ = os.path.join(ROOT, 'core', 'agents', 'tasks', 'req')
OUT = os.path.join(ROOT, 'core', 'agents', 'tasks', 'out')
LOG = os.path.join(ROOT, 'core', 'brief', 'astra')
SO = os.path.join(ROOT, 'core', 'tools', 'second_opinion.py')
KST = dt.timezone(dt.timedelta(hours=9))
MODEL = 'gpt-6.3-astra'
MAX_ISSUES = 8
MAX_CHARS = 60000
A = sys.argv[1:]
ID_RE = re.compile(r'^[0-9A-Za-z가-힣_\-]{1,80}$')   # 경로 밖으로 못 나가게(두 번째 시각 6)

# 판단·해석이 담긴 칸만 보낸다(출처 목록·카드·숫자 줄·풀이 사전은 뺌 — 숫자는 묻지 않음)
HOT_KEEP = ('rank', 'title', 'sector', 'lead', 'axis', 'fact', 'meaning', 'link', 'wrong_if', 'conf')
FRONT_KEEP = ('summary', 'meaning', 'contra', 'debate', 'cal_look', 'desk_reads')
BRIEF_KEEP = ('regime', 'signals', 'noise', 'ifthen')

GUIDE = """너는 미국 증시 아침 신문 '석스 브리프'의 최종 검토자(아스트라)다. 판은 다 짜였고 윤문도 끝났다. 너는 한 번만 본다.
윤문·문장·맞춤법·숫자는 보지 마라(숫자는 ⟦…⟧ 자리표로 들어가 코드가 채운다 — 자리표 값을 추측하지 않는다).
다음만 본다:
① 근거에서 결론으로 건너뛴 곳(근거가 결론을 받치지 못하는 논리 비약)
② 총평(meaning.line·why)과 핫이슈 판단(meaning.stance·meaning.fork)이 근거와 맞나
③ 같은 기사를 다르게 읽을 관점·반대 해석(더 그럴듯한 다른 설명)
④ 시장이 이미 반영한 것을 새것처럼 쓴 곳
⑤ 대장 업종·순위(hot rank·sector·lead) 판단이 맞나
⑥ 빠진 큰 흐름(이 판이 놓친, 같은 날 시장을 움직인 큰 줄기)
출력: JSON 하나만, issues는 최대 8개, 중요한 순.
{"summary": "판 전체 로직·판단에 대한 총평 1~2문장",
 "issues": [{"where": "칸 id(예 meaning.line · hot.2.meaning · brief.signals.1)", "kind": "로직|판단|해석|빠진 관점",
   "problem": "무엇이 문제인가", "alt": "다른 해석·판단(구체적으로)", "why": "그렇게 보는 까닭", "severity": "고침|권함"}]}
고침 = 그대로 두면 판단이 틀리거나 근거 없이 단정됨, 권함 = 더 나은 관점. 고칠 것이 없으면 issues를 빈 배열로.
특정 종목 매수·매도를 권하지 않는다.

[판 — JSON]
"""


def arg(name, d=None):
    return A[A.index(name) + 1] if name in A and A.index(name) + 1 < len(A) else d


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(p + '.tmp', p)


def now():
    return dt.datetime.now(KST)


def git(*a, timeout=120):
    try:
        return subprocess.run(['git', '-C', ROOT, *a], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(a, 124, '', 'git 시간 넘김')


def ed_date():
    d = arg('--date')
    if not d or not re.match(r'^\d{4}-\d{2}-\d{2}$', d):
        raise SystemExit('--date <판 날짜 YYYY-MM-DD> 필요')
    dt.date.fromisoformat(d)
    return d


def rid_of(d):
    rid = arg('--id') or f'{d.replace("-", "")}-gpt-astra-brief'
    if not ID_RE.match(rid):
        raise SystemExit(f'--id 모양 틀림(영문·숫자·한글·_·- 만): {rid[:40]}')
    return rid


def due_default(d):
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import edrules
        return str(edrules.get('astra_due', d, '08:10') or '08:10')
    except Exception:  # noqa: BLE001
        return '08:10'


def material(d):
    """판에서 판단 칸만 → (본문 dict, 빠진 파일 목록)."""
    hold = arg('--hold') or os.path.join(ROOT, 'core', 'brief', 'hold', d)
    fp, bp = os.path.join(hold, 'front.json'), os.path.join(hold, 'brief.json')
    if not os.path.exists(fp):
        raise SystemExit(f'판 없음: {os.path.relpath(fp, ROOT)} — 일감을 만들지 않는다')
    front = jload(fp)
    if not isinstance(front, dict) or not (front.get('meaning') or front.get('hot')):
        raise SystemExit('front.json이 깨졌거나 총평·핫이슈가 비었음 — 일감을 만들지 않는다(한 번뿐인 검토를 헛쓰지 않게)')
    brief = jload(bp) if os.path.exists(bp) else None
    if os.path.exists(bp) and brief is None:
        raise SystemExit('brief.json이 깨짐 — 고친 뒤 다시')
    body = {k: front[k] for k in FRONT_KEEP if k in front}
    body['hot'] = [{k: h[k] for k in HOT_KEEP if k in h} for h in (front.get('hot') or []) if isinstance(h, dict)]
    miss = []
    if isinstance(brief, dict):
        body['brief'] = {k: brief[k] for k in BRIEF_KEEP if k in brief}
    else:
        miss.append('brief.json')
    return body, miss


def check_secret(text):
    """비밀값 거르기 — 검사기를 못 부르면 멈춘다(fail-closed, 두 번째 시각 3)."""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'core', 'tools'))
        import second_opinion as S
        S.check_secret(text)          # 걸리면 SystemExit
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        raise SystemExit(f'비밀값 검사를 못 함({type(e).__name__}) — 일감을 만들지 않는다')


def build_prompt(d):
    body, miss = material(d)
    txt = json.dumps(body, ensure_ascii=False, indent=0)
    if len(GUIDE) + len(txt) > MAX_CHARS:   # 길면 핫이슈 사실(fact)을 앞 400자로 줄임 — 판단 칸(meaning)은 남김
        for h in body.get('hot', []):
            if isinstance(h.get('fact'), str):
                h['fact'] = h['fact'][:400]
        txt = json.dumps(body, ensure_ascii=False, indent=0)
    if len(GUIDE) + len(txt) > MAX_CHARS:
        raise SystemExit(f'본문이 너무 김({len(GUIDE) + len(txt)}자) — 일감을 만들지 않는다')
    check_secret(txt)
    return GUIDE + txt, miss, len(body.get('hot', []))


def cmd_prompt():
    p, miss, n = build_prompt(ed_date())
    print(p)
    print(f'\n--- {len(p)}자 · 핫이슈 {n}' + (f' · 빠짐 {",".join(miss)}' if miss else ''), file=sys.stderr)
    return 0


def push_one(rel, msg):
    if os.path.exists(os.path.join(ROOT, '.git', 'rebase-merge')) or os.path.exists(os.path.join(ROOT, '.git', 'rebase-apply')):
        print('진행 중인 리베이스가 있음 — 손으로 정리 뒤 git push'); return 1
    git('add', rel)
    c = git('-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com',
            'commit', '-q', '-m', msg, '--', rel)
    if c.returncode:
        print('커밋 실패:', (c.stderr or c.stdout).strip()[-200:]); return 1
    for _ in range(4):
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


def cmd_req():
    d = ed_date()
    rid = rid_of(d)
    p = os.path.join(REQ, f'{rid}.json')
    if os.path.exists(p) and '--force' not in A:
        print(f'이미 있는 일감 {rid} — 한 판에 한 번만(시험은 --id를 바꿔서)'); return 1
    prompt, miss, n = build_prompt(d)
    req = {'id': rid, 'to': 'gpt', 'model': MODEL, 'rules': 'review', 'kind': 'final', 'job': 'brief_final',
           'want': 'json', 'timeout_min': int(arg('--timeout', '12')), 'slot': 'fixed',
           'title': f'브리프 최종 검토 — 로직·판단·해석 {d}', 'use': '석스 브리프 아스트라 최종 검토(RUN-front 5-1b) — 판정은 클로드 편집장',
           'prompt': prompt, 'edition': d, 'due': arg('--until') or due_default(d), 'made': now().isoformat(timespec='minutes')}
    if '--dry' in A:
        print(f'(시험 — 쓰지 않음) {rid} · {len(prompt)}자 · 핫이슈 {n}' + (f' · 빠짐 {",".join(miss)}' if miss else ''))
        return 0
    jsave(p, req)
    print(f'일감 {os.path.relpath(p, ROOT)} · {len(prompt)}자 · 핫이슈 {n} · 기한 {req["due"]}' + (f' · 빠짐 {",".join(miss)}' if miss else ''))
    if '--push' in A:
        return push_one(os.path.relpath(p, ROOT), f'아스트라 최종 검토 일감 {rid}')
    print('커밋·푸시하면 서버가 1~2분 안에 돌림(--push면 이 도구가 함)')
    return 0


def res_path(rid):
    return os.path.join(OUT, f'{rid}.gpt.json')


def issues_of(rid):
    """→ (총평, 지적 목록, 메타, 상태) — 상태: none(결과 없음)·bad(모양 틀림)·ok(지적 0개도 ok)."""
    if not os.path.exists(res_path(rid)):
        return '', [], {}, 'none'
    r = jload(res_path(rid))
    res = r.get('result') if isinstance(r, dict) else None
    raw = (res.get('issues') if 'issues' in res else res.get('items')) if isinstance(res, dict) else None
    if not isinstance(raw, list):
        return '', [], r if isinstance(r, dict) else {}, 'bad'
    its = [x for x in raw if isinstance(x, dict) and (x.get('problem') or x.get('issue'))][:MAX_ISSUES]
    return res.get('summary', ''), its, r, 'ok'


def cmd_wait():
    d = ed_date()
    rid = rid_of(d)
    req = jload(os.path.join(REQ, f'{rid}.json'), {}) or {}
    until = arg('--until') or req.get('due') or due_default(d)
    h, m = map(int, until.split(':'))
    # 기한 = 판 날짜의 그 시각(KST) — 저녁에 다시 돌려도 다음 날로 밀리지 않게(두 번째 시각 1). 시험(--id)은 요청 만든 날 기준
    base = dt.date.fromisoformat(str(req.get('made') or '')[:10]) if arg('--id') and req.get('made') else dt.date.fromisoformat(d)
    end = dt.datetime.combine(base, dt.time(h, m), KST)
    while True:
        left = (end - now()).total_seconds()
        g = git('pull', '-q', '--rebase', '--autostash', 'origin', 'main', timeout=max(10, min(60, int(left)) if left > 0 else 10))
        if g.returncode:
            print('git pull 실패:', (g.stderr or '').strip()[-200:])
            if os.path.exists(os.path.join(ROOT, '.git', 'rebase-merge')) or os.path.exists(os.path.join(ROOT, '.git', 'rebase-apply')):
                git('rebase', '--abort')
        summ, its, meta, st = issues_of(rid)
        if st == 'ok':
            late = str(meta.get('finished') or '') > end.isoformat(timespec='seconds')
            print(f'아스트라 결과 옴: {os.path.relpath(res_path(rid), ROOT)} · 지적 {len(its)} · 모델 {meta.get("model")}' + (' · 기한 뒤 도착' if late else ''))
            return 4 if late else 0
        if st == 'bad':
            print('아스트라 결과 모양이 틀림(result·issues 없음) — 기다리지 않고 잠근다'); return 3
        err = jload(os.path.join(OUT, f'{rid}.gpt.err.json'), {}) or {}
        if err.get('tries', 0) >= 2:
            print('아스트라 두 번 실패 — 기다리지 않고 잠근다(RUN-front 5-1b 3)'); return 3
        left = (end - now()).total_seconds()
        if left <= 0:
            print(f'{until}까지 결과 없음 — 기다리지 않고 잠근다. 늦게 온 지적 중 총평 결론 뒤집힘·숫자 오류만 낮 개정판(5-2)'); return 3
        time.sleep(min(30, max(1, left)))


def cmd_show():
    d = ed_date()
    rid = rid_of(d)
    summ, its, meta, st = issues_of(rid)
    if st != 'ok':
        print('결과 없음' if st == 'none' else '결과 모양 틀림'); return 1
    if not its:
        print(f'[총평] {summ} — 지적 없음'); return 0
    print(f'[총평] {summ}  (모델 {meta.get("model")} · route {meta.get("route")})')
    for i, x in enumerate(its, 1):
        print(f'\n{i}. [{x.get("severity", "")}·{x.get("kind", "")}] {x.get("where", "")}\n   문제: {x.get("problem", "")}'
              f'\n   다른 해석: {x.get("alt", "")}\n   까닭: {x.get("why", "")}')
    return 0


def cmd_decide():
    d = ed_date()
    rid = rid_of(d)
    dp = arg('--decisions')
    summ, its, meta, st = issues_of(rid)
    if st != 'ok':
        print('결과가 없거나 모양이 틀림 — 판정할 것 없음'); return 1
    if not its:   # 정상 무지적 — 기록만 하고 성공(두 번째 시각 4)
        if '--dry' not in A:
            jsave(os.path.join(LOG, f'{rid}.json'), {'id': rid, 'edition': d, 'model': meta.get('model'), 'summary': summ,
                                                     'decided': now().isoformat(timespec='minutes'), 'verdict': '채택', 'rows': []})
            subprocess.run([sys.executable, SO, 'decide', '--id', rid, '--who', 'gpt', '--verdict', '채택', '--took', '지적 없음'],
                           capture_output=True, text=True)
        print('지적 없음 — 기록만'); return 0
    try:
        decs = json.load(open(dp, encoding='utf-8')) if dp else []
    except Exception as e:  # noqa: BLE001
        print(f'판정 파일을 못 읽음({dp}): {type(e).__name__}'); return 1
    by_n = {}
    for x in decs if isinstance(decs, list) else []:
        try:
            n = int(x.get('n'))
        except Exception:  # noqa: BLE001
            continue
        if 1 <= n <= len(its) and x.get('verdict') in ('받음', '버림'):
            by_n[n] = x
    miss = [n for n in range(1, len(its) + 1) if n not in by_n]
    if miss:
        print(f'판정 빠짐: {",".join(map(str, miss))}번 — 지적마다 받음/버림(버리면 까닭 한 줄)'); return 1
    bad = [n for n, x in by_n.items() if x['verdict'] == '버림' and not str(x.get('note') or '').strip()]
    if bad:
        print(f'버림인데 까닭 없음: {",".join(map(str, bad))}번'); return 1
    rows = [{'n': n, 'where': its[n - 1].get('where'), 'kind': its[n - 1].get('kind'), 'severity': its[n - 1].get('severity'),
             'problem': its[n - 1].get('problem'), 'verdict': by_n[n]['verdict'], 'note': by_n[n].get('note', '')}
            for n in range(1, len(its) + 1)]
    took = [r for r in rows if r['verdict'] == '받음']
    left = [r for r in rows if r['verdict'] == '버림']
    verdict = '채택' if not left else ('버림' if not took else '부분')
    t1 = '; '.join(f'{r["n"]}.{r["where"]}' for r in took)[:280]
    l1 = '; '.join(f'{r["n"]}.{r["where"]} — {r["note"]}' for r in left)[:280]
    print(f'판정 — 받음 {len(took)} · 버림 {len(left)} → 장부 {verdict}' + (' (시험 — 쓰지 않음)' if '--dry' in A else ''))
    if '--dry' in A:
        return 0
    jsave(os.path.join(LOG, f'{rid}.json'), {'id': rid, 'edition': d, 'model': meta.get('model'), 'route': meta.get('route'),
                                             'summary': summ, 'decided': now().isoformat(timespec='minutes'),
                                             'verdict': verdict, 'rows': rows})
    r = subprocess.run([sys.executable, SO, 'decide', '--id', rid, '--who', 'gpt', '--verdict', verdict,
                        '--took', t1 or '-', '--left', l1], capture_output=True, text=True, encoding='utf-8', errors='replace')
    print((r.stdout or r.stderr).strip())
    print('받은 지적은 판을 고친 뒤 08:12 검사 고칠 것과 함께 `polish.py finish` → 08:18 마감')
    return r.returncode


def main():
    for c, fn in (('req', cmd_req), ('wait', cmd_wait), ('show', cmd_show), ('decide', cmd_decide), ('prompt', cmd_prompt)):
        if A and A[0] == c:
            return fn()
    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main())
