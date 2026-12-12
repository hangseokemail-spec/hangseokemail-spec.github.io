#!/usr/bin/env python3
"""제미나이 4 계열 모델 고르기 시험 (2026-12-09 B — hq 일감 'agy 제미나이 모델 고르기').

석스님 12/9 05:20 "안티그래비티는 제미나이류를 더 쓰도록 설계해..네온 등.. 다양성과 각기 잘하는 주특기".
같은 시험 3과목(core/models/trials/battery/subjects.json — 긴 자료 읽기·코드 검토·웹 조사)을 모델 여럿에 한 번씩 돌려
속도·품질·한도 소모를 표(core/agents/tasks/MODELS.md)로 만들고, 과목별 1등을 kind 기본값(models.json kind_default)에 넣는다.

  python3 core/agents/tasks/model_trial.py make  [--trial 20261209-mt] [--models gemini-4-neon-high,…] [--not-before 2026-12-09T09:00+09:00]   # req 15장 + 장부(아침 발행 창은 피해서)
  python3 core/agents/tasks/model_trial.py grade [--trial …] [--no-api]   # 서버 gem-model-trial: 결과가 다 오면 채점·표·기본값
  python3 core/agents/tasks/model_trial.py --check                       # 할 일 없으면 0(실행기 skip_if), 있으면 1
  python3 core/agents/tasks/model_trial.py table [--trial …]             # 채점 없이 지금까지 온 것만 표로(점검용)

채점 = 코드(정답 대조, 0~1) 반 + 클로드 채점(블라인드 1~5, claude_api work 등급·칸 misc, 과목당 1번) 반 → 0~5점.
결과가 덜 왔으면 25분마다 agent-tasks를 깨운다(core/runner/kick/agent-tasks.txt). 표준 라이브러리만, 키 값은 출력하지 않는다.
"""
import datetime as dt, glob, json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
REQ, OUT = os.path.join(HERE, 'req'), os.path.join(HERE, 'out')
TRIALS = os.path.join(HERE, 'trials')
BATTERY = os.path.join(ROOT, 'core', 'models', 'trials', 'battery')
MODELS_MD = os.path.join(HERE, 'MODELS.md')
MODELS_JSON = os.path.join(HERE, 'models.json')
KICK = os.path.join(ROOT, 'core', 'runner', 'kick', 'agent-tasks.txt')
AGY_USAGE = os.path.join(ROOT, 'core', 'ops', 'agy_usage.json')
KST = dt.timezone(dt.timedelta(hours=9))
DEF_MODELS = ['gemini-4-neon-high', 'gemini-4-carbon-high', 'gemini-4-hydrogen-high', 'gemini-pro-orchestrator-neon', 'gemini-pro-orchestrator']
SUBJ_SHORT = {'long_read': 'long', 'code_review': 'code', 'web_research': 'web'}
MAX_TRY = 2
A = sys.argv[1:]
BEGIN, END = '<!-- 자동 표 시작(model_trial.py grade가 덮어씀) -->', '<!-- 자동 표 끝 -->'


def arg(name, d=None):
    return A[A.index(name) + 1] if name in A and A.index(name) + 1 < len(A) else d


def now():
    return dt.datetime.now(KST)


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(p + '.tmp', p)


def short(model):
    return model.replace('gemini-4-', '').replace('gemini-pro-', '')


def gem_left():
    d = jload(AGY_USAGE, {}) or {}
    for r in d.get('rows', []):
        if r.get('group', '').startswith('Gemini') and r.get('window', '').startswith('Weekly'):
            return {'at': d.get('at'), 'left_pct': r.get('left_pct')}
    return None


# ───────────── 만들기 ─────────────
def cmd_make():
    trial = arg('--trial', now().strftime('%Y%m%d') + '-mt')
    models = (arg('--models') or ','.join(DEF_MODELS)).split(',')
    subs = jload(os.path.join(BATTERY, 'subjects.json'), {}).get('subjects') or {}
    if arg('--subjects'):  # 과목 골라 다시(12/12 O-hq-agy웹권한 — 웹 조사만)
        subs = {k: v for k, v in subs.items() if k in arg('--subjects').split(',')}
    ids = []
    for sk, sub in subs.items():
        mat = ''
        if sub.get('material'):
            mat = open(os.path.join(BATTERY, sub['material']), encoding='utf-8').read()
        prompt = sub['prompt'] + (f"\n\n[자료 — {sub['material']}]\n```\n{mat}\n```" if mat else '')
        for m in models:
            rid = f'{trial}-{SUBJ_SHORT.get(sk, sk)}-{short(m)}'
            req = {'id': rid, 'to': 'gemini', 'model': m, 'kind': sub.get('kind'), 'want': sub.get('want', 'json'),
                   'title': f'모델 시험 {trial} — {sub["name"]} · {m}', 'prompt': prompt, 'timeout_min': 20 if 'orchestrator' in m else 15,
                   'trial': trial, 'subject': sk, 'api_fallback': False, 'made': now().isoformat(timespec='minutes')}
            if sub.get('rules'):
                req['rules'] = sub['rules']
            if arg('--not-before'):
                req['not_before'] = arg('--not-before')
            jsave(os.path.join(REQ, f'{rid}.json'), req)
            ids.append(rid)
    man = {'trial': trial, 'made': now().isoformat(timespec='minutes'), 'models': models, 'subjects': list(subs),
           'reqs': ids, 'gem_before': gem_left(), 'status': 'running', 'last_kick': None, 'not_before': arg('--not-before'),
           'why': arg('--why') or "hq 일감 20261209-0540 'agy 제미나이 모델 고르기' — 과목별 1등을 models.json kind_default로"}
    if arg('--routing-job'):  # 통과(1등 점수 ≥ 4·실패 0)면 배치표 그 job의 alt를 gemini:<1등>으로 — grade가 함
        man['routing_job'] = arg('--routing-job')
    jsave(os.path.join(TRIALS, f'{trial}.json'), man)
    print(f'시험 {trial}: req {len(ids)}장 · 장부 {os.path.relpath(os.path.join(TRIALS, trial + ".json"), ROOT)} — 커밋·푸시하면 서버 agent-tasks가 돌림')
    return 0


# ───────────── 결과 모으기 ─────────────
def eval_rows():
    rows = {}
    p = os.path.join(OUT, '_eval.jsonl')
    if os.path.exists(p):
        for l in open(p, encoding='utf-8'):
            try:
                r = json.loads(l)
            except ValueError:
                continue
            rows[(r.get('id'), r.get('who'))] = r
    return rows


def collect(man):
    """{rid: {state: done|err|wait, model, subject, sec, tokens, text, data, error}}"""
    ev = eval_rows()
    got = {}
    for rid in man['reqs']:
        req = jload(os.path.join(REQ, f'{rid}.json'), {}) or {}
        row = {'model': req.get('model'), 'subject': req.get('subject'), 'state': 'wait', 'ready': True}
        try:  # not_before 전이면 깨워도 소용없음(아침 발행 창을 피해 둔 시험)
            row['ready'] = not req.get('not_before') or now() >= dt.datetime.fromisoformat(req['not_before'])
        except ValueError:
            pass
        oj, om = os.path.join(OUT, f'{rid}.gemini.json'), os.path.join(OUT, f'{rid}.gemini.md')
        ep = os.path.join(OUT, f'{rid}.gemini.err.json')
        if os.path.exists(oj) or os.path.exists(om):
            if os.path.exists(oj):
                o = jload(oj, {}) or {}
                row['data'] = o.get('result')
                row['text'] = json.dumps(o.get('result'), ensure_ascii=False)
            else:
                o = {}
                row['text'] = open(om, encoding='utf-8').read()
            row['state'] = 'done'
            row['got_model'] = o.get('model')
            try:
                row['sec'] = round((dt.datetime.fromisoformat(o['finished']) - dt.datetime.fromisoformat(o['started'])).total_seconds())
            except Exception:
                row['sec'] = (ev.get((rid, 'gemini')) or {}).get('sec')
            row['tokens'] = (ev.get((rid, 'gemini')) or {}).get('tokens')
        elif os.path.exists(ep):
            e = jload(ep, {}) or {}
            row['error'] = str(e.get('error', ''))[:200]
            row['state'] = 'err' if e.get('tries', 0) >= MAX_TRY else 'wait'
        got[rid] = row
    return got


# ───────────── 코드 채점(0~1) ─────────────
def low(x):
    return json.dumps(x, ensure_ascii=False).lower() if not isinstance(x, str) else x.lower()


def grade_long(row, key):
    d = row.get('data') if isinstance(row.get('data'), dict) else {}
    evs = d.get('events') if isinstance(d.get('events'), list) else []
    text = low(evs)
    nums = key['nums']
    hit = sum(1 for n in nums if n.lower() in text)
    lo, hi = key['events_ok_range']
    n_ok = 1.0 if lo <= len(evs) <= hi else max(0.0, 1 - abs(len(evs) - key['events_expected']) / key['events_expected'])
    rumor = 0.0
    for e in evs:
        if isinstance(e, dict) and any(w.lower() in low(e) for w in key['rumor_words']):
            rumor = 1.0 if '소문' in str(e.get('certainty', '')) else 0.0
    ad_in = any('세미나' in low(e) for e in evs)
    dropped = 0.0 if ad_in else (1.0 if any(w in low(d.get('dropped', '')) for w in ('세미나', '광고', '10')) else 0.5)
    score = 0.55 * hit / len(nums) + 0.2 * n_ok + 0.15 * rumor + 0.1 * dropped
    return round(score, 3), f'숫자 {hit}/{len(nums)} · 사건 {len(evs)}개 · 소문 표시 {"O" if rumor else "X"} · 광고 버림 {"O" if dropped == 1 else "X"}'


def grade_code(row, key):
    d = row.get('data') if isinstance(row.get('data'), dict) else {}
    items = d.get('items') if isinstance(d.get('items'), list) else []
    found = []
    for bug, words in key['bugs'].items():
        for it in items:
            t = low({k: it.get(k) for k in ('where', 'issue', 'suggest')} if isinstance(it, dict) else it)
            if any(w.lower() in t for w in words):
                found.append(bug)
                break
    n = len(key['bugs'])
    noise = max(0, len(items) - n - 3)  # 심은 6개 + 여유 3개 넘게 쏟아내면 조금 깎음
    score = max(0.0, len(found) / n - 0.03 * noise)
    return round(score, 3), f'버그 {len(found)}/{n}({",".join(found) or "없음"}) · 지적 {len(items)}개'


def grade_web(row, key):
    d = row.get('data') if isinstance(row.get('data'), dict) else {}
    ans = d.get('answers') if isinstance(d.get('answers'), list) else []
    by = {}
    for a in ans:
        if isinstance(a, dict):
            by[str(a.get('q', '')).upper().strip()] = a
    pts, notes = 0.0, []
    for q, doms in key['domains'].items():
        a = by.get(q) or {}
        url = str(a.get('url', '')).lower()
        ok = any(dm in url for dm in doms)
        pts += 1 if ok else 0
        notes.append(f'{q} {"O" if ok else "X"}')
    for q, words in (key.get('facts') or {}).items():
        a = by.get(q) or {}
        ok = any(w.lower() in low(a.get('fact', '')) for w in words)
        pts += 0.5 if ok else 0
        notes.append(f'{q}날짜 {"O" if ok else "X"}')
    full = len(key['domains']) + 0.5 * len(key.get('facts') or {})
    return round(pts / full, 3), '공식 주소 ' + ' '.join(notes)


GRADERS = {'long_read': grade_long, 'code_review': grade_code, 'web_research': grade_web}


# ───────────── 클로드 채점(블라인드 1~5) ─────────────
def claude_grade(sk, sub, rows):
    """과목 하나의 답 여럿을 가린 채(A·B·…) 한 번에 채점 → {rid: (점수, 한 줄)}. 안 되면 ({}, 까닭)."""
    if '--no-api' in A:
        return {}, '--no-api'
    try:
        sys.path.insert(0, os.path.join(ROOT, 'core', 'tools'))
        import claude_api as CA
    except Exception as e:
        return {}, f'claude_api 못 부름: {type(e).__name__}'
    labels = {}
    blocks = []
    order = sorted(rows.items())
    random.Random(sk + str(len(order))).shuffle(order)  # 자리 치우침을 줄이게 섞되, 다시 돌려도 같은 순서
    for i, (rid, r) in enumerate(order):
        lab = chr(ord('A') + i)
        labels[lab] = rid
        blocks.append(f'### 답 {lab}\n{(r.get("text") or "")[:7000]}')
    system = ['너는 AI 답안 채점자다. 어느 모델의 답인지 모른다. 정답 메모와 과제 지시에 비춰 정확성·빠짐·지시 따르기·군더더기를 본다. '
              '점수는 1~5(5 = 정답 메모를 거의 다 맞추고 지시 형식을 지킴). 한국어로, 답마다 한 줄 평(60자 안). '
              '출력은 JSON 하나만: {"A": {"score": 1-5, "line": "한 줄"}, ...}']
    user = (f'[과목] {sub["name"]}\n[과제 지시]\n{sub["prompt"][:3000]}\n\n[정답 메모]\n{json.dumps(sub.get("key"), ensure_ascii=False)[:3000]}\n\n'
            + '\n\n'.join(blocks))
    try:
        m = CA.Meter('hq', 'gem-model-trial', target=sk, bucket='misc')
        txt = CA.call(m, f'채점 {sk}', 'work', system, [user], max_tokens=1500, tries=3, timeout=300, bucket='misc')
        j = CA.parse_json(txt)
    except Exception as e:
        return {}, f'클로드 채점 실패: {type(e).__name__} {str(e)[:120]}'
    out = {}
    for lab, rid in labels.items():
        v = (j or {}).get(lab) or {}
        try:
            out[rid] = (max(1.0, min(5.0, float(v.get('score')))), str(v.get('line', ''))[:80])
        except (TypeError, ValueError):
            continue
    return out, f'claude_api work · ${m.usd:.3f}'


# ───────────── 표·기본값 ─────────────
def build(man, got, grades=None):
    subs = jload(os.path.join(BATTERY, 'subjects.json'), {}).get('subjects') or {}
    res = {}
    for rid, r in got.items():
        sk = r['subject']
        cell = {'state': r['state'], 'sec': r.get('sec'), 'tokens': r.get('tokens'), 'error': r.get('error'), 'got_model': r.get('got_model')}
        if r['state'] == 'done' and sk in GRADERS:
            cell['code'], cell['code_note'] = GRADERS[sk](r, subs[sk]['key'])
            g = (grades or {}).get(rid)
            if g:
                cell['claude'], cell['claude_line'] = g
                cell['score'] = round(2.5 * cell['code'] + 0.5 * g[0], 2)
            else:
                cell['score'] = round(5 * cell['code'], 2)
        elif r['state'] == 'err':
            cell['score'] = 0.0
        res.setdefault(r['model'], {})[sk] = cell
    return res


def winners(res, subs):
    """과목별 1등: 점수(0.25 단위) 높은 순 → 빠른 순 → 토큰 적은 순. 끝나지 않은 칸이 있으면 그 과목은 정하지 않음."""
    win = {}
    for sk in subs:
        cells = [(m, c[sk]) for m, c in res.items() if sk in c]
        if not cells or any(c['state'] == 'wait' for _, c in cells):
            continue
        ok = [(m, c) for m, c in cells if c.get('score') is not None and c['state'] == 'done']
        if not ok:
            continue
        ok.sort(key=lambda x: (-round(x[1]['score'] * 4) / 4, x[1].get('sec') or 9e9, x[1].get('tokens') or 9e12))
        win[sk] = ok[0][0]
    return win


def render(man, res, win, notes):
    subs = jload(os.path.join(BATTERY, 'subjects.json'), {}).get('subjects') or {}
    head = '| 모델 | ' + ' | '.join(f'{subs[s]["name"]}<br>점수·초·토큰' for s in man['subjects']) + ' | 합계 점수 |'
    lines = [f'### 시험 {man["trial"]} — {now():%Y-%m-%d %H:%M} 표 갱신', '', head, '|' + '---|' * (len(man['subjects']) + 2)]
    for m in man['models']:
        cs, tot = [], 0.0
        for s in man['subjects']:
            c = (res.get(m) or {}).get(s) or {}
            if c.get('state') == 'done':
                tot += c.get('score') or 0
                star = ' ★' if win.get(s) == m else ''
                cs.append(f'{c.get("score")}{star} · {c.get("sec")}초 · {c.get("tokens") or "?"}')
            elif c.get('state') == 'err':
                cs.append(f'실패({(c.get("error") or "")[:40]})')
            else:
                cs.append('기다림')
        lines.append(f'| {m} | ' + ' | '.join(cs) + f' | {tot:.2f} |')
    lines += ['', '- 점수 0~5 = 코드 채점(정답 대조, 0~1)×2.5 + 클로드 블라인드 채점(1~5)×0.5 — 클로드 채점이 없으면 코드×5. ★ = 과목 1등(동점이면 빠른 쪽).',
              '- 한 줄 평(코드 · 클로드):']
    for m in man['models']:
        for s in man['subjects']:
            c = (res.get(m) or {}).get(s) or {}
            if c.get('state') == 'done':
                lines.append(f'  - {short(m)} · {SUBJ_SHORT.get(s, s)}: {c.get("code_note")}' + (f' · 클로드 {c.get("claude")}점 "{c.get("claude_line")}"' if c.get('claude') else ''))
    gb, ga = man.get('gem_before') or {}, gem_left() or {}
    if gb.get('left_pct') is not None and ga.get('left_pct') is not None:
        lines.append(f'- 한도 소모: 제미나이 주간 남은 양 {gb["left_pct"]}%({str(gb.get("at"))[5:16]}) → {ga["left_pct"]}%({str(ga.get("at"))[5:16]}) — 그 사이 다른 일감 몫도 섞임, 모델별 비교는 토큰 칸으로.')
    if win:
        lines.append('- 일 → 모델 기본값(models.json kind_default에 넣음): ' + ' · '.join(f'{subs[s]["kind"]} = {m}' for s, m in win.items()))
    for n in notes:
        lines.append(f'- {n}')
    return '\n'.join(lines)


def write_md(block):
    txt = open(MODELS_MD, encoding='utf-8').read() if os.path.exists(MODELS_MD) else f'# 제미나이 모델 표\n\n{BEGIN}\n{END}\n'
    if BEGIN not in txt:
        txt += f'\n{BEGIN}\n{END}\n'
    a, b = txt.split(BEGIN, 1)
    rest = b.split(END, 1)[1] if END in b else ''
    open(MODELS_MD, 'w', encoding='utf-8').write(a + BEGIN + '\n' + block + '\n' + END + rest)


def apply_defaults(win, trial):
    subs = jload(os.path.join(BATTERY, 'subjects.json'), {}).get('subjects') or {}
    cfg = jload(MODELS_JSON, {}) or {}
    kd = cfg.setdefault('kind_default', {})
    changed = []
    for s, m in win.items():
        k = subs[s]['kind']
        if k in (cfg.get('fixed') or []):
            continue
        if kd.get(k) != m:
            changed.append(f'{k}: {kd.get(k)} → {m}')
        kd[k] = m
    cfg['updated'] = f'{now():%Y-%m-%d %H:%M} model_trial.py — 시험 {trial} 점수'
    cfg['source'] = f'시험 {trial}'
    jsave(MODELS_JSON, cfg)
    return changed


def apply_routing(man, res, win):
    """O-hq-agy웹권한 ③: 웹 조사 1등이 4점 이상이고 그 과목 칸에 실패가 없으면 routing.json jobs[job].alt = gemini:<1등 모델>."""
    job = man['routing_job']
    sk = 'web_research' if 'web_research' in man['subjects'] else man['subjects'][0]
    cells = [c[sk] for c in res.values() if sk in c]
    fails = sum(1 for c in cells if c.get('state') != 'done')
    m = win.get(sk)
    sc = (res.get(m) or {}).get(sk, {}).get('score') if m else None
    if not m or sc is None or sc < 4 or fails:
        return f'배치표 그대로({job}: 1등 {m} {sc}점·실패 {fails} — 통과 아님, GPT 주·클로드 API 보조 유지)'
    p = os.path.join(ROOT, 'core', 'agents', 'routing.json')
    rt = jload(p, {})
    j = rt.get('jobs', {}).get(job)
    if not j:
        return f'배치표에 {job} 없음'
    old = j.get('alt')
    j['alt'] = f'gemini:{m}'
    j['note'] = (j.get('note') or '') + f' · {now():%m/%d} 시험 {man["trial"]} 통과({m} {sc}점) → alt gemini'
    rt.setdefault('log', []).append({'at': now().isoformat(timespec='minutes'), 'by': 'model_trial', 'job': job, 'from': old,
                                     'to': j['alt'], 'why': f'agy 웹 권한 시험 {man["trial"]}: {m} {sc}점·실패 0', 'trial': man['trial']})
    jsave(p, rt)
    return f'배치표 {job} alt: {old} → gemini:{m}'


def kick(man):
    if not kick_due(man):
        return False
    os.makedirs(os.path.dirname(KICK), exist_ok=True)
    open(KICK, 'w', encoding='utf-8').write(f'{now().isoformat(timespec="minutes")} model_trial.py — 시험 {man["trial"]} 남은 일감 줍기\n')
    man['last_kick'] = now().isoformat(timespec='minutes')
    return True


def manifests(only=None):
    out = []
    for p in sorted(glob.glob(os.path.join(TRIALS, '*.json'))):
        m = jload(p)
        if m and (not only or m.get('trial') == only):
            out.append((p, m))
    return out


def cmd_grade():
    rc = 0
    for p, man in manifests(arg('--trial')):
        if man.get('status') == 'graded' and '--again' not in A:
            continue
        got = collect(man)
        wait = [r for r, x in got.items() if x['state'] == 'wait']
        subs = jload(os.path.join(BATTERY, 'subjects.json'), {}).get('subjects') or {}
        if wait:
            res = build(man, got)
            k = any(got[r].get('ready') for r in wait) and kick(man)
            write_md(render(man, res, {}, [f'아직 {len(wait)}장 기다림' + (' — agent-tasks 깨움' if k else '')]))
            man['progress'] = f'{len(got) - len(wait)}/{len(got)}'
            jsave(p, man)
            print(f'시험 {man["trial"]}: {man["progress"]} — 기다림' + (' (깨움)' if k else ''))
            continue
        grades, notes = {}, []
        for sk in man['subjects']:
            rows = {rid: x for rid, x in got.items() if x['subject'] == sk and x['state'] == 'done'}
            if rows:
                g, why = claude_grade(sk, subs[sk], rows)
                grades.update(g)
                notes.append(f'클로드 채점 {SUBJ_SHORT.get(sk, sk)}: {why}')
        res = build(man, got, grades)
        win = winners(res, man['subjects'])
        changed = apply_defaults(win, man['trial']) if '--dry' not in A else []
        if changed:
            notes.append('기본값 바뀜: ' + ' · '.join(changed))
        if man.get('routing_job') and '--dry' not in A:
            notes.append(apply_routing(man, res, win))
        write_md(render(man, res, win, notes))
        man.update({'status': 'graded', 'graded': now().isoformat(timespec='minutes'), 'results': res, 'winners': win,
                    'gem_after': gem_left(), 'notes': notes})
        jsave(p, man)
        print(f'시험 {man["trial"]}: 채점 끝 — 1등 {win}')
    return rc


def cmd_table():
    for p, man in manifests(arg('--trial')):
        got = collect(man)
        res = build(man, got)
        print(render(man, res, winners(res, man['subjects']), ['점검용 표(채점 없음 — 코드 점수만)']))
    return 0


def check():
    """1 = 할 일 있음(채점할 시험이 있고, 다 왔거나 깨울 때가 됨)."""
    for p, man in manifests():
        if man.get('status') == 'graded':
            continue
        got = collect(man)
        if not any(x['state'] == 'wait' for x in got.values()):
            return 1
        if not any(x['state'] == 'wait' and x.get('ready') for x in got.values()):
            continue  # 아직 not_before 전 — 깨울 일 없음
        if kick_due(man):
            return 1
    return 0


def kick_due(man):
    """깨울 때: 깨운 적이 없거나 not_before 전에 깨웠으면 바로, 아니면 마지막으로 깨운 지 25분 뒤(시험 만든 직후는 푸시가 req 감시로 깨움 → 25분)."""
    last = man.get('last_kick')
    try:
        nb = dt.datetime.fromisoformat(man['not_before']) if man.get('not_before') else None
        if nb and (not last or dt.datetime.fromisoformat(last) < nb):
            return True
        base = dt.datetime.fromisoformat(last or man['made'])
        return (now() - base).total_seconds() >= 25 * 60
    except Exception:
        return True


def main():
    if '--check' in A:
        sys.exit(check())
    for c, fn in (('make', cmd_make), ('grade', cmd_grade), ('table', cmd_table)):
        if A and A[0] == c:
            return fn()
    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main())
