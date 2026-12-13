#!/usr/bin/env python3
"""석코노미 v3 품질 채점 일감(judge_v3) — 코드 관문(gate_v3)이 못 재는 것(물음의 힘·원리·장면·반대 근거)을 GPT 한 자리에 맡긴다.

근거: core/council/2026-12-13-seokonomy-v3/final.md 0절(남는 것 — 물음·고친 생각·확인 거리)·2절(발행 기준 keep 넷)·
6절(셀렉션 100점 틀·탈락 기준)·7절(여덟 물음 교차 검수), 규칙-v3.md 1절 '글 규칙'. 본보기 = 1호 core/seokonomy/issues/2026-12-12.json.
채점표는 실행할 때 final.md·규칙-v3.md에서 그 절을 그대로 잘라 붙인다(문서를 고치면 채점표도 따라간다).

쓰는 법
  python3 core/seokonomy/tools/judge_v3.py ask <원고.json> [--sat 토] [--tag 2] [--out 파일]
      → core/agents/tasks/req/<토 YYYYMMDD>-gpt-석코노미판정[-tag].json 한 장(to gpt, model gpt-6.3-astra, rules review, want json)
        푸시는 하지 않는다(파일만) — 서버 agent-tasks가 req/ 푸시를 보면 돈다. 같은 id 결과가 있으면 다시 안 도니 다시 시킬 때는 --tag.
  python3 core/seokonomy/tools/judge_v3.py read [--sat 토 | --id 일감id] [--tag 2]
      → out/<id>.gpt.json을 읽어 core/seokonomy/check/judge-<토>.json {score, verdict, items, by_tab, ...}. 결과가 아직 없으면 끝 코드 1.
결과 모양(GPT에게 요구): {"score": 0-100, "items": [{"tab", "what", "fix"}], "verdict": "pass|revise|thin"}
지시문은 명령줄 인자 하나로 넘어가므로(run.py — 128KB 상한) 원고 글이 길면 탭마다 고르게 줄여 PROMPT_MAX 바이트 안에 맞춘다.
"""
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
KST = dt.timezone(dt.timedelta(hours=9))
COUNCIL = os.path.join(ROOT, 'core', 'council', '2026-12-13-seokonomy-v3')
MODEL_ISSUE = os.path.join(ROOT, 'core', 'seokonomy', 'issues', '2026-12-12.json')
REQ = os.path.join(ROOT, 'core', 'agents', 'tasks', 'req')
OUT = os.path.join(ROOT, 'core', 'agents', 'tasks', 'out')
PROMPT_MAX = 100_000   # 바이트 — run.py가 공통 규칙을 붙여도 한 인자 128KB 아래
MODEL_EXCERPT = 9_000  # 본보기 발췌 글자 상한
VERDICTS = ('pass', 'revise', 'thin')


def jload(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, p)


def arg(A, k, d=None):
    return A[A.index(k) + 1] if k in A and A.index(k) + 1 < len(A) else d


# ───────── 채점표(문서에서 잘라 옴) ─────────
def section(md, head_rx, stop_rx=r'^## '):
    lines, on, out = md.splitlines(), False, []
    for ln in lines:
        if re.match(head_rx, ln):
            on = True
            out.append(ln)
            continue
        if on and re.match(stop_rx, ln):
            break
        if on:
            out.append(ln)
    return '\n'.join(out).strip()


def rubric():
    fm = open(os.path.join(COUNCIL, 'final.md'), encoding='utf-8').read()
    rv = open(os.path.join(COUNCIL, '규칙-v3.md'), encoding='utf-8').read()
    s0 = section(fm, r'^## 0\.')
    s0 = s0.split('\n\n| 탭')[0]   # 탭 표 앞 문단(남는 것)만
    s2 = '\n'.join(l for l in section(fm, r'^## 2\.').splitlines() if '발행 기준' in l or '목적 한 줄' in l)
    s6 = section(fm, r'^## 6\.').split('**이번 주 실제 점수**')[0].strip()
    s7 = '\n'.join(section(fm, r'^## 7\.').splitlines()[:4])
    eight = next((l.strip() for l in rv.splitlines() if l.strip().startswith('- 여덟 물음')), '')
    writing = '\n'.join(l.strip() for l in section(rv, r'^\*\*글 규칙\*\*', r'^\*\*지면').splitlines()[1:] if l.strip())
    if eight and eight in writing:
        eight = ''   # 글 규칙 절에 이미 있음
    return '\n\n'.join(x for x in (s0, s2, s6, s7, eight, writing) if x)


# ───────── 원고를 읽는 글로 ─────────
def reader_tabs(doc):
    sys.path.insert(0, HERE)
    import gate_v3 as G
    nums = doc.get('nums') or {}
    out = []
    for t in doc.get('tabs') or []:
        if not isinstance(t, dict):
            continue
        ls = [f"## [{t.get('id')}] {t.get('name')} — {t.get('title')}", str(t.get('dek') or '')]
        for b in t.get('blocks') or []:
            bt = b.get('t')
            if bt == 'h':
                ls.append(f"### {G.resolve(b.get('text'), nums)}")
            elif bt == 'table':
                ls.append('[표] ' + ' | '.join(str(c) for c in b.get('cols') or []))
                ls += ['  ' + ' | '.join(G.resolve(str(c), nums) for c in r) for r in b.get('rows') or [] if isinstance(r, list)]
            elif bt == 'watch':
                ls.append('[앞으로 볼 것]')
                for r in b.get('rows') or []:
                    if isinstance(r, dict):
                        ls.append('  - ' + ' / '.join(f"{k}: {G.resolve(str(r.get(k) or ''), nums)}" for k in ('what', 'when', 'if', 'else')))
            elif bt == 'src':
                continue
            else:
                tag = {'est': '[추정] ', 'box': '[상자] ', 'flow': '[흐름] ', 'pair': '[달라진 것] ', 'quote': '[인용] ', 'list': '[목록] '}.get(bt, '')
                for _, s in G.block_texts(b):
                    ls.append(tag + G.resolve(s, nums))
        out.append((t.get('id'), '\n'.join(x for x in ls if x)))
    return out


def fit(tabs, budget_chars):
    """탭 글을 합쳐 budget_chars 안으로 — 넘으면 긴 탭부터 같은 비율로 줄이고 '(뒤 줄임)'을 단다."""
    total = sum(len(s) for _, s in tabs)
    if total <= budget_chars:
        return '\n\n'.join(s for _, s in tabs), False
    ratio = budget_chars / total
    out = []
    for tid, s in tabs:
        n = max(1200, int(len(s) * ratio))
        out.append(s if len(s) <= n else s[:n].rsplit('\n', 1)[0] + f'\n(… [{tid}] 뒤 줄임 — 원문 길이 {len(s):,}자)')
    return '\n\n'.join(out), True


def model_excerpt(doc_model):
    """본보기 1호: 탭마다 제목·첫 줄·소제목과 소제목 다음 첫 문단 앞머리 — 모양과 결만 보이게."""
    tabs = reader_tabs(doc_model)
    out = []
    for tid, s in tabs:
        ls = s.splitlines()
        keep = ls[:2]
        for i, l in enumerate(ls[2:], 2):
            if l.startswith('### '):
                keep.append(l)
                if i + 1 < len(ls):
                    keep.append(ls[i + 1][:220])
        out.append('\n'.join(keep))
    s = '\n\n'.join(out)
    return s[:MODEL_EXCERPT]


def gate_brief(doc, sat):
    try:
        import gate_v3 as G
        g = G.check(doc, sat)
        lines = [f"코드 관문 gate_v3: {'통과' if g['ok'] else '실패'} · 실패 {len(g['fails'])} · 경고 {len(g['warns'])}"]
        lines += [f"- {x['rule']} {x['where']}: {x['why']}"[:200] for x in (g['fails'] + g['warns'])[:20]]
        return '\n'.join(lines)
    except Exception as e:  # noqa: BLE001
        return f'코드 관문을 못 돌림({type(e).__name__})'


def req_id(sat, tag=None):
    return f"{sat.replace('-', '')}-gpt-석코노미판정" + (f'-{tag}' if tag else '')


def build_prompt(doc, sat):
    keep = doc.get('keep') or {}
    head = (
        "너는 석코노미(개인 투자자 석스님을 위한 일요일 주간 경제 잡지, 한국어) 발행 전 품질 채점관이다. 칭찬은 쓰지 않는다. "
        "아래 채점표(협의체 결정문에서 그대로 자른 것)로 이번 호 원고를 재고, 본보기(1호)와 견줘 이 호가 같은 품질인지 판정하라.\n\n"
        "재는 순서:\n"
        "1) '남는 것 넷' — 원고 밖 칸 keep의 q(다른 산업에도 쓸 물음)·fix(고친 생각)·checks(날짜 박힌 확인 거리 2~3)·new(일간지에 없던 사실 3↑)가 "
        "본문에서 실제로 뒷받침되나. keep에 적혔는데 본문에 근거가 없으면 items에 적는다.\n"
        "2) 여덟 물음 — 탭마다 ①독자가 알던 것 ②새로 확인된 사실 ③왜 중요한가 ④경제 원리·산업 구조 ⑤누가 얻고 누가 치르나 ⑥고칠 생각 "
        "⑦반대 근거 ⑧판단을 바꿀 자료. '없음'이면 반드시 items, '약함'은 가장 약한 셋만.\n"
        "3) 셀렉션 100점 틀(새로움 20·옮겨 쓰기 20·확인 가능성 20·판가름 15·석스님 산업 15·반대 근거 10)로 칼럼·깊이·겹쳐 읽기 주제를 재고, "
        "탈락 기준 다섯에 걸리는 주제가 있으면 맨 앞 items에.\n"
        "4) 글 — 숫자 바로 뒤 '그래서', 장면 예시(깊이), 흐름 단계가 문장인가, 말한 것·계산한 것·추정의 구분, 비유·압축 제목, 독자가 모를 내부 말.\n"
        "코드 관문이 이미 잰 것(분량·일간지 겹침·숫자 자리표·금지 말)은 다시 적지 않는다 — 아래 요약을 참고만 하라.\n\n"
        "점수(score): 0~100 — 1호 본보기를 80으로 놓고 견준 이 호 전체 품질. "
        "verdict: pass(그대로 내도 됨 — 70점 이상이고 '없음' 0) · revise(고치면 낼 수 있음 — items를 고치면 됨) · "
        "thin(70점 넘는 주제가 하나뿐이라 얇은 호로 — 한 주 탭과 길목 표만 내야 함).\n"
        "items: 고칠 곳만, 중요한 순서, 최대 12개. 각 항목 {\"tab\": \"week|depth|cross|core|next|calls|keep|all\", "
        "\"what\": \"무엇이 왜 문제인가(어느 문단·문장인지 알 수 있게)\", \"fix\": \"어떻게 고치나 — 구체적으로, 새 사실을 지어내지 말 것\"}.\n"
        "출력: JSON 하나 {\"score\": 0-100, \"items\": [{\"tab\", \"what\", \"fix\"}], \"verdict\": \"pass|revise|thin\"}\n")
    rb = rubric()
    gb = gate_brief(doc, sat)
    kp = json.dumps({k: keep.get(k) for k in ('q', 'q_also', 'fix', 'checks', 'new', 'pick') if k in keep}, ensure_ascii=False, indent=1)
    same = str(doc.get('date'))[:10] == '2026-12-12'
    mdl = '' if same else model_excerpt(jload(MODEL_ISSUE, {}) or {})
    fixed = (f"{head}\n# 채점표\n{rb}\n\n# 코드 관문 결과(참고)\n{gb}\n\n# 이번 호 keep(원고 밖 칸)\n{kp}\n\n"
             + (f"# 본보기 1호(2026-12-12) — 모양과 결 발췌\n{mdl}\n\n" if mdl else "# 본보기\n이 원고가 본보기 1호 자체다 — 본보기와 견주지 말고 채점표로만 재라.\n\n")
             + f"# 채점할 원고 — 제{doc.get('issue')}호 {doc.get('date')} ({doc.get('range')})\n표지 제목: {doc.get('title')}\n가판대 한 문장: {doc.get('summary')}\n\n")
    room = (PROMPT_MAX - len(fixed.encode('utf-8'))) // 3
    body, cut = fit(reader_tabs(doc), max(4000, room))
    return fixed + body, cut


def cmd_ask(A):
    paths = [a for i, a in enumerate(A) if not a.startswith('--') and (i == 0 or A[i - 1] not in ('--sat', '--tag', '--out'))]
    if not paths:
        print('원고 경로가 필요하다: judge_v3.py ask <원고.json>')
        return 2
    doc = jload(paths[0])
    if not isinstance(doc, dict):
        print(f'원고를 못 읽음: {paths[0]}')
        return 2
    sat = arg(A, '--sat') or str(doc.get('date'))[:10]
    rid = req_id(sat, arg(A, '--tag'))
    prompt, cut = build_prompt(doc, sat)
    req = {'id': rid, 'to': 'gpt', 'model': 'gpt-6.3-astra', 'rules': 'review', 'kind': 'review', 'want': 'json', 'timeout_min': 30,
           'title': f'석코노미 {sat} 발행 전 품질 판정(본보기 1호·채점표 대조)',
           'use': f"석코노미 v3 판정 — judge_v3.py read --sat {sat} → core/seokonomy/check/judge-{sat}.json. 원고 {os.path.relpath(os.path.abspath(paths[0]), ROOT)}",
           'shape': {'score': '0-100', 'items': [{'tab': '', 'what': '', 'fix': ''}], 'verdict': 'pass|revise|thin'},
           'prompt': prompt}
    out = arg(A, '--out') or os.path.join(REQ, f'{rid}.json')
    jsave(out, req)
    print(f"판정 일감 · {os.path.relpath(out, ROOT) if out.startswith(ROOT) else out} · 지시문 {len(prompt.encode('utf-8')):,}바이트"
          + (' (원고 글을 줄여 맞춤)' if cut else '') + ' · 푸시는 하지 않음')
    return 0


def norm(result):
    if isinstance(result, str):
        try:
            result = json.loads(re.sub(r'^```(?:json)?|```$', '', result.strip()).strip())
        except ValueError:
            return None
    if not isinstance(result, dict):
        return None
    try:
        score = max(0, min(100, int(round(float(result.get('score'))))))
    except (TypeError, ValueError):
        score = None
    verdict = str(result.get('verdict') or '').strip().lower()
    items = [{'tab': str(x.get('tab') or 'all'), 'what': str(x.get('what') or ''), 'fix': str(x.get('fix') or '')}
             for x in (result.get('items') or []) if isinstance(x, dict)]
    return {'score': score, 'verdict': verdict if verdict in VERDICTS else None, 'items': items}


def cmd_read(A):
    sat = arg(A, '--sat')
    rid = arg(A, '--id') or (req_id(sat, arg(A, '--tag')) if sat else None)
    if not rid:
        print('--sat 또는 --id가 필요하다')
        return 2
    sat = sat or re.sub(r'^(\d{4})(\d{2})(\d{2}).*', r'\1-\2-\3', rid)
    p, ep = os.path.join(OUT, f'{rid}.gpt.json'), os.path.join(OUT, f'{rid}.gpt.err.json')
    res = jload(p)
    if not isinstance(res, dict):
        err = jload(ep)
        print(f"판정 결과 아직 없음({os.path.relpath(p, ROOT)})" + (f" — 실패 기록: {str((err or {}).get('error'))[:160]}" if err else ''))
        return 1
    n = norm(res.get('result'))
    if n is None:
        print(f'판정 결과 모양이 다름 — {os.path.relpath(p, ROOT)} result를 직접 본다')
        return 1
    by = {}
    for x in n['items']:
        by.setdefault(x['tab'], []).append(x)
    out = {'sat': sat, 'id': rid, 'model': res.get('model'), 'finished': res.get('finished'), 'score': n['score'], 'verdict': n['verdict'],
           'n_items': len(n['items']), 'by_tab': {k: len(v) for k, v in by.items()}, 'items': n['items'],
           'read_at': dt.datetime.now(KST).isoformat(timespec='minutes'),
           'use': "pass면 그대로, revise면 items를 고친 뒤 gate_v3 다시, thin이면 한 주·길목만 얇은 호로(final.md 5절). 받지 않은 항목은 까닭 한 줄을 revisions에"}
    if n['verdict'] is None or n['score'] is None:
        out['warn'] = 'score 또는 verdict가 정한 모양이 아님'
    dst = os.path.join(ROOT, 'core', 'seokonomy', 'check', f'judge-{sat}.json')
    jsave(dst, out)
    print(f"판정 {sat} · 점수 {n['score']} · {n['verdict']} · 고칠 곳 {len(n['items'])}({', '.join(f'{k} {v}' for k, v in out['by_tab'].items())}) → {os.path.relpath(dst, ROOT)}")
    return 0


def main(A=None):
    A = list(sys.argv[1:] if A is None else A)
    if A and A[0] == 'ask':
        return cmd_ask(A[1:])
    if A and A[0] == 'read':
        return cmd_read(A[1:])
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main())
