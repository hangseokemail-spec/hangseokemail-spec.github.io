#!/usr/bin/env python3
"""실적 레이더 — 검토 깊이 파이프라인 일감 틀 (코드, AI 0). 설계 REVIEW_PIPELINE.md.

석스님 12/10 11:30 결정 ②(core/council/2026-12-10-radar-merge/decision.md):
  1~15위  Opus(API judge, 배치 우선) 꼼꼼 검토 + 코드 검사
  16~30위 Gemini(agy) 꼼꼼 검토 + 코드 검사 — 한국어 문장 다듬기만 API(work, 배치)
  31~100위 코드 검사만, 문턱에 걸린 것만 API(work, 배치) 설명
  10-Q·10-K 정독은 30위까지.

이 파일은 '무엇을 누가 언제 할지'만 만든다(일감 파일). 실제 호출은 단계마다 적힌 기존 도구가 한다
(watch_numbers.py · api_card.py · tenq_numbers.py · 일감 통로 agents/tasks · claude_api.py).

감지: core/radar/period/<티커>.json(period.py --fetch가 8-K 2.02·10-Q/10-K로 고침)의 (fy, fq, announced, filed)가
      일감 파일이 없는 새 분기면 일감을 만든다. 등급(순위)은 만들 때 한 번 정해 그 분기 동안 고정(순위 흔들림 방지).
일감 파일: core/radar/review/jobs/<티커>-FY<fy>Q<fq>.json, 목록 core/radar/review/index.json.

  python3 core/radar/review_plan.py plan [--since 2026-12-01] [--only MU,NVDA]   # period/ 훑어 새 일감·단계 상태 갱신
  python3 core/radar/review_plan.py simulate MU 2027 1 2026-12-17                 # 아직 안 나온 분기를 미리 만들어 보기(시험 — 파일은 review/sim/)
  python3 core/radar/review_plan.py show MU                                       # 그 회사 최신 일감 요약
  python3 core/radar/review_plan.py next [--stage pr|call|deep]                   # 지금 할 수 있는 단계 목록(서버 작업이 읽음)
  python3 core/radar/review_plan.py mark MU-FY2027Q1 s1_pr done [--note …]        # 단계 상태 바꾸기
  python3 core/radar/review_plan.py cost [--month 2026-12] [--write]              # 장부(core/ops/ask/ledger)에서 review-* 달러를 회사·단계별로
  python3 core/radar/review_plan.py agy-req MU-FY2027Q1                           # 16~30위 정독 일감 req 한 장(core/agents/tasks/req/)
"""
import argparse, datetime as dt, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
PERIOD = os.path.join(HERE, 'period')
REVIEW = os.path.join(HERE, 'review')
JOBS = os.path.join(REVIEW, 'jobs')
LEDGER = os.path.join(HUB, 'core', 'ops', 'ask', 'ledger')
REQ = os.path.join(HUB, 'core', 'agents', 'tasks', 'req')
KST = dt.timezone(dt.timedelta(hours=9))

TIERS = (  # (끝 순위, 이름, 화면 낱말)
    (15, 'opus', 'Opus 꼼꼼 검토'),
    (30, 'gemini', 'Gemini 꼼꼼 검토'),
    (100, 'code', '코드 검사'),
)
BUCKET = 'earnings'           # 예산판 칸 — 실적 시즌 달 55달러, 배치 우선(final.md 7절 3)
CALL_BUCKET = 'report_card'   # 어닝콜 1차 카드는 기존대로(api_card.py)

# 단계: id, 이름, 언제 열림(gate), 누가(tier별), 기존 도구, 예상 달러(회사 1곳, 배치 값 — 실측으로 고침)
STEPS = [
    ('s0_detect', '감지', 'announced', {'*': 'code'}, 'period.py --fetch(8-K 2.02)', {'*': 0}),
    ('s1_pr', '1차 숫자(보도자료)', 'announced', {'*': 'code+api'}, 'watch_numbers.py --auto(코드 → 못 찾은 문장만 API)', {'*': 0.01}),
    ('s2_code', '코드 검사(공식 자료 칸·문턱)', 'announced', {'*': 'code'}, 'watch_numbers 문턱 + review_fields.json 칸(sec_numbers·sec_ixbrl)', {'*': 0}),
    ('s3_call', '어닝콜 카드', 'call', {'opus': 'api', 'gemini': 'api', 'code': 'skip'}, 'api_card.py(녹취 → 카드, report_card 칸)', {'opus': 0.13, 'gemini': 0.13, 'code': 0}),
    ('s4_deep', '10-Q·10-K 정독', 'filed', {'opus': 'api:judge:batch', 'gemini': 'agy', 'code': 'skip'}, 'tenq_numbers.py(숫자) → 정독(Opus 배치 / agy req)', {'opus': 0.45, 'gemini': 0, 'code': 0}),
    ('s5_explain', '설명 문장(왜 중요한지·전과 뭐가 다른지)', 'filed', {'opus': 'api:judge:batch', 'gemini': 'api:work:batch', 'code': 'api:work:batch:flagged'}, 'claude_api.batch — 숫자는 자리표, 글만(WRITING.md)', {'opus': 0.15, 'gemini': 0.05, 'code': 0.02}),
    ('s6_check', '검수·발행', 'explained', {'*': 'code+hq'}, 'tenq_cards.py --check(손 숫자·쪽) → 전략실 발행 결정', {'*': 0}),
]


def now():
    return dt.datetime.now(KST).strftime('%Y-%m-%dT%H:%M+09:00')


def jl(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, p)


def ranks():
    u = jl(os.path.join(HERE, 'universe.json'), {}) or {}
    return {e['ticker']: e for e in u.get('entries', []) if e.get('rank')}


def tier_of(rank):
    if not rank:
        return None
    for end, name, _ in TIERS:
        if rank <= end:
            return name
    return None


def fields_for(t, rank):
    F = jl(os.path.join(HERE, 'review_fields.json'), {}) or {}
    c = (F.get('companies') or {}).get(t)
    if c is not None:
        return {'cells': c.get('cells', []), 'why': c.get('why', ''), 'filer': c.get('filer', 'sec'), 'note': c.get('note', '')}
    if rank and rank <= 30:   # 1~30위인데 아직 안 고른 회사 — 기본 묶음 + 고르기 요청 표시
        return {'cells': F.get('default', []), 'why': '아직 회사별로 고르지 않음 — 기본 묶음(다음 회차에 고를 것)', 'filer': 'sec', 'note': 'pick'}
    return {'cells': F.get('default', []), 'why': F.get('default_why', ''), 'filer': 'sec', 'note': ''}


def key_of(t, fy, fq):
    return f'{t}-FY{fy}Q{fq}'


def gate_open(gate, job):
    p = job['period']
    if gate == 'announced':
        return bool(p.get('announced'))
    if gate == 'call':
        return '콜' in (p.get('depth') or [])
    if gate == 'filed':
        f = p.get('filed') or ''
        return f[:4] in ('10-Q', '10-K') and f[-10:] >= (p.get('announced') or '')
    if gate == 'explained':
        return job['steps'].get('s5_explain', {}).get('state') == 'done'
    return False


def new_job(t, P, info):
    rank = info.get('rank')
    tier = tier_of(rank)
    fld = fields_for(t, rank)
    if fld['filer'] in ('private', 'krx'):
        tier = 'none'
    steps = {}
    for sid, name, gate, who, tool, usd in STEPS:
        w = who.get(tier, who.get('*', 'skip')) if tier != 'none' else 'skip'
        if fld['filer'] == '20-F' and sid == 's4_deep' and w != 'skip':
            w, tool = w, '6-K 실적 자료 정독(10-Q 없음) — 20-F는 연 1회'
        steps[sid] = {'name': name, 'gate': gate, 'who': w, 'tool': tool,
                      'est_usd': usd.get(tier, usd.get('*', 0)) if w != 'skip' else 0,
                      'state': 'skip' if w == 'skip' else 'wait'}
    return {
        'key': key_of(t, P['fy'], P['fq']), 't': t, 'name': info.get('name', ''), 'label': P.get('label', ''),
        'rank_at_open': rank, 'tier': tier, 'tier_word': next((w for e, n, w in TIERS if n == tier), '검토 밖'),
        'filer': fld['filer'], 'cells': fld['cells'], 'cells_why': fld['why'], 'note': fld['note'],
        'bucket': BUCKET, 'call_bucket': CALL_BUCKET, 'batch_first': True,
        'period': {k: P.get(k) for k in ('fy', 'fq', 'end', 'announced', 'filed', 'depth')},
        'steps': steps, 'opened': now(), 'updated': now(),
        'ledger': {'app': 'radar', 'job': f'review-{tier}', 'label': key_of(t, P['fy'], P['fq']) + ':<단계 id>', 'bucket': BUCKET},
    }


def refresh(job, P):
    job['period'] = {k: P.get(k) for k in ('fy', 'fq', 'end', 'announced', 'filed', 'depth')}
    for sid, st in job['steps'].items():
        if st['state'] == 'wait' and gate_open(st['gate'], job):
            st['state'] = 'ready'
    job['est_usd'] = round(sum(s['est_usd'] for s in job['steps'].values()), 3)
    job['updated'] = now()
    return job


def write_index():
    rows = []
    for p in sorted(glob.glob(os.path.join(JOBS, '*.json'))):
        j = jl(p, {})
        if not j:
            continue
        rows.append({'key': j['key'], 'rank': j.get('rank_at_open'), 'tier': j['tier'], 'announced': j['period'].get('announced'),
                     'ready': [s for s, v in j['steps'].items() if v['state'] == 'ready'],
                     'done': [s for s, v in j['steps'].items() if v['state'] == 'done'], 'est_usd': j.get('est_usd', 0)})
    rows.sort(key=lambda r: (r['announced'] or '', r['rank'] or 999))
    jsave(os.path.join(REVIEW, 'index.json'), {'_note': '검토 깊이 일감 목록 — review_plan.py plan이 고침', 'updated': now(), 'jobs': rows})
    return rows


def cmd_plan(a):
    R = ranks()
    only = set(a.only.split(',')) if a.only else None
    made = touched = 0
    for p in sorted(glob.glob(os.path.join(PERIOD, '*.json'))):
        t = os.path.basename(p)[:-5]
        if t == 'index' or (only and t not in only) or t not in R:
            continue
        P = jl(p, {}) or {}
        if not (P.get('fy') and P.get('fq') and P.get('announced')) or P['announced'] < a.since:
            continue
        jp = os.path.join(JOBS, key_of(t, P['fy'], P['fq']) + '.json')
        job = jl(jp)
        if job is None:
            job, made = new_job(t, P, R[t]), made + 1
        refresh(job, P)
        jsave(jp, job)
        touched += 1
    rows = write_index()
    print(f'검토 일감: 새로 {made} · 갱신 {touched} · 전체 {len(rows)}')


def cmd_simulate(a):
    R = ranks()
    info = R.get(a.t) or {'rank': None}
    P = {'fy': a.fy, 'fq': a.fq, 'announced': a.announced, 'label': f'{a.fy} {a.fq}Q', 'depth': ['1차'], 'filed': None, 'end': None}
    job = refresh(new_job(a.t, P, info), P)
    job['simulated'] = True
    out = os.path.join(REVIEW, 'sim', job['key'] + '.json')
    jsave(out, job)
    print(json.dumps({k: job[k] for k in ('key', 'rank_at_open', 'tier', 'tier_word', 'cells', 'est_usd')}, ensure_ascii=False))
    for sid, s in job['steps'].items():
        print(f"  {sid:11s} {s['state']:5s} {s['who']:24s} ${s['est_usd']:<5} {s['tool']}")
    print('→', os.path.relpath(out, HUB))


def latest(t):
    c = sorted(glob.glob(os.path.join(JOBS, f'{t}-FY*.json')))
    return jl(c[-1]) if c else None


def cmd_show(a):
    j = latest(a.t)
    if not j:
        print('일감 없음'); return
    print(json.dumps(j, ensure_ascii=False, indent=1))


def cmd_next(a):
    for p in sorted(glob.glob(os.path.join(JOBS, '*.json'))):
        j = jl(p, {})
        for sid, s in j.get('steps', {}).items():
            if s['state'] == 'ready' and (not a.stage or a.stage in sid):
                print(f"{j['key']}\t{j['tier']}\t{sid}\t{s['who']}\t{s['tool']}")


def cmd_mark(a):
    jp = os.path.join(JOBS, a.key + '.json')
    j = jl(jp)
    if not j or a.step not in j['steps']:
        sys.exit('일감·단계 없음')
    j['steps'][a.step]['state'] = a.state
    if a.note:
        j['steps'][a.step]['note'] = a.note
    j['updated'] = now()
    jsave(jp, j)
    write_index()


def done_for(t, date, steps, note='', days=7):
    """다른 도구(watch_numbers·api_card)가 회사 하나를 끝냈을 때 부르는 한 줄 — 그 회사 일감 가운데 발표일이 date에서
    days일 안인 것의 steps를 done으로. 일감이 없으면 아무것도 안 함(None). 실패해도 부르는 쪽을 멈추지 않는다.
      from review_plan import done_for; done_for('MU', '2026-12-17', ['s1_pr'], 'watch_numbers')"""
    try:
        d0 = dt.date.fromisoformat(str(date)[:10])
        best = None
        for p in glob.glob(os.path.join(JOBS, f'{t}-FY*.json')):
            j = jl(p, {}) or {}
            an = (j.get('period') or {}).get('announced')
            if not an:
                continue
            gap = abs((dt.date.fromisoformat(an[:10]) - d0).days)
            if gap <= days and (best is None or gap < best[0]):
                best = (gap, p, j)
        if not best:
            return None
        _, p, j = best
        changed = False
        for s in steps:
            st = j['steps'].get(s)
            if st and st['state'] not in ('skip', 'done'):
                st['state'] = 'done'
                st['done_at'] = now()
                if note:
                    st['note'] = note
                changed = True
        if changed:
            j['updated'] = now()
            jsave(p, j)
            write_index()
        return j['key']
    except Exception as e:  # 검토 일감 표시는 곁가지 — 본 작업을 멈추지 않는다
        print(f'  (검토 일감 표시 못 함: {type(e).__name__} {str(e)[:120]})', file=sys.stderr)
        return None


def cmd_cost(a):
    month = a.month or dt.datetime.now(KST).strftime('%Y-%m')
    agg, tot = {}, 0.0
    try:
        f = open(os.path.join(LEDGER, f'{month}.jsonl'), encoding='utf-8')
    except OSError:
        f = []
    for line in f:
        try:
            r = json.loads(line)
        except Exception:
            continue
        if r.get('app') != 'radar' or not str(r.get('job', '')).startswith('review'):
            continue
        lab = str(r.get('label') or '?')   # 라벨 규칙 '<일감 키>:<단계>' (예 MU-FY2027Q1:s5_explain)
        k = (lab.split(':')[0], f"{r.get('job')}:{lab.split(':')[1] if ':' in lab else '?'}", 'batch' if r.get('batch') else 'std')
        agg[k] = agg.get(k, 0.0) + float(r.get('usd') or 0)
        tot += float(r.get('usd') or 0)
    for (tg, job, b), usd in sorted(agg.items()):
        print(f'{tg}\t{job}\t{b}\t${usd:.4f}')
    print(f'합계 ${tot:.4f} ({month}, 칸 {BUCKET} 상한은 core/agents/api_budget.json)')
    if a.write:
        jsave(os.path.join(REVIEW, f'cost-{month}.json'), {'month': month, 'updated': now(), 'usd': round(tot, 4),
              'rows': [{'target': k[0], 'job': k[1], 'mode': k[2], 'usd': round(v, 4)} for k, v in sorted(agg.items())]})


AGY_PROMPT = """너는 실적 레이더의 정독 검토자다(시총 16~30위 회사). 회사: {name}({t}), 분기: {label}, 보고서: {filed}.
읽을 것: 이 분기 10-Q/10-K 전문과 직전 같은 보고서(SEC EDGAR 원문). 숫자는 XBRL 값만, 원문 쪽·절 이름을 함께.
볼 칸(회사마다 고른 공식 자료 칸 — 고른 까닭: {why}):
{cells}
할 일: ① 칸마다 이번 값·직전 값·바뀐 까닭이 적힌 원문 절 ② 직전 보고서와 같은 절끼리 새로 생기거나 바뀐 문장(숫자만 바뀐 문장은 빼고), 특히 '~할 수 있다'가 '~했다'로 바뀐 곳 ③ 의혹 후보(최대 3) — 지표식·지금 값·문턱 제안.
출력 JSON: {{"cells":[{{"id","now","prev","unit","where","note"}}],"changed":[{{"section","old","new","kind":"new|changed|may_to_did|did_to_may","why_matters"}}],"concerns":[{{"q","metric","now","up","down"}}]}}
한국어로, 원문 인용은 15단어 안. 추정은 [추정]. 매수·매도 의견 금지."""


def cmd_agy_req(a):
    jp = os.path.join(JOBS, a.key + '.json')
    j = jl(jp) or jl(os.path.join(REVIEW, 'sim', a.key + '.json'))
    if not j:
        sys.exit('일감 없음')
    if j['tier'] != 'gemini':
        sys.exit(f"{j['key']}는 {j['tier']} 등급 — agy 정독은 16~30위만")
    F = jl(os.path.join(HERE, 'review_fields.json'), {})
    cells = '\n'.join(f"- {c}: {F['cells'][c]['name']} ({F['cells'][c]['src']}; {', '.join(F['cells'][c]['tags'][:3])})" for c in j['cells'])
    rid = f"{dt.datetime.now(KST):%Y%m%d}-gem-레이더정독-{j['key']}"
    req = {'id': rid, 'to': 'gemini', 'job': 'long_doc_extract', 'model': 'orchestrator', 'effort': 'high', 'rules': 'work',
           'want': 'json', 'timeout_min': 40, 'title': f"레이더 정독 {j['key']}",
           'prompt': AGY_PROMPT.format(name=j['name'], t=j['t'], label=j['label'], filed=j['period'].get('filed') or '아직(나오면 다시)',
                                       why=j['cells_why'], cells=cells)}
    out = os.path.join(REQ, rid + '.json')
    if a.dry:
        print(json.dumps(req, ensure_ascii=False, indent=1)); return
    jsave(out, req)
    print('→', os.path.relpath(out, HUB), '(올리기 전 claim.py take agent-task-<id>)')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('plan'); p.add_argument('--since', default='2026-12-01'); p.add_argument('--only'); p.set_defaults(f=cmd_plan)
    p = sp.add_parser('simulate'); p.add_argument('t'); p.add_argument('fy', type=int); p.add_argument('fq', type=int); p.add_argument('announced'); p.set_defaults(f=cmd_simulate)
    p = sp.add_parser('show'); p.add_argument('t'); p.set_defaults(f=cmd_show)
    p = sp.add_parser('next'); p.add_argument('--stage'); p.set_defaults(f=cmd_next)
    p = sp.add_parser('mark'); p.add_argument('key'); p.add_argument('step'); p.add_argument('state', choices=['wait', 'ready', 'doing', 'done', 'skip', 'fail']); p.add_argument('--note'); p.set_defaults(f=cmd_mark)
    p = sp.add_parser('cost'); p.add_argument('--month'); p.add_argument('--write', action='store_true'); p.set_defaults(f=cmd_cost)
    p = sp.add_parser('agy-req'); p.add_argument('key'); p.add_argument('--dry', action='store_true'); p.set_defaults(f=cmd_agy_req)
    a = ap.parse_args()
    a.f(a)


if __name__ == '__main__':
    main()
