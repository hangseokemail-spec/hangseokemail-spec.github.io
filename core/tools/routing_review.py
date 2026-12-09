#!/usr/bin/env python3
"""배치표 성적표·자동 교체 — 서버 routing-review(일요일 09:40, usage-weekly 10:00 앞). 코드만(토큰 0).

석스님 12/9 05:25 "주기적으로 그 일을 그 회사 그 모델이 잘하는지도 체크해서 아니다 싶으면 바로 더 잘하는 회사로 교체해".
읽는 것(최근 --days, 기본 28일):
  core/agents/tasks/out/_eval.jsonl   일감 결과(id·who·model·sec·tokens·job·slot·seat)   + out/*.err.json(실패)
  core/agents/tasks/req/*.json         job·kind·timeout_min·due(옛 줄은 kind로 job 추정 — code→code_review 등)
  core/agents/second_opinion.jsonl     동료별 판정(채택·부분·버림 — who·model·job·slot·seat)
  core/agents/gemini_eval.jsonl        Antigravity 판정(id·verdict — 위 장부에 없는 일감만)
  core/ops/ask/ledger/<월>.jsonl       Claude API 장부(rjob·slot·usd)
묶음: job × 자리(gemini:neon·gpt·claude_api:work …) → 칸(primary·alt)별 표본·채택률(채택 1·부분 0.5·버림 0)·오류율·늦음률·달러·평균 초.
교체(routing.json switch_rule): 두 칸 모두 판정 min_samples 이상이고 alt 채택률이 adopt_gap_pp 넘게 높으면, 또는 primary 오류·늦음이
error_rate_max·late_rate_max를 넘고 alt는 넘지 않으면(alt 결과 3건 이상) primary↔alt를 바꾸고 log에 한 줄.
GPT: 그 job의 until_gpt(없으면 2026-12-20)가 지나면 GPT 자리를 빼고 alt를 primary로(12/21 자동).

  python3 core/tools/routing_review.py              # 표만 보기(routing.json은 안 바꿈)
  python3 core/tools/routing_review.py --apply      # 서버: 교체·GPT 넘김을 routing.json에 쓰고 보고 파일·바뀌면 hq 편지
  python3 core/tools/routing_review.py --days 14 --today 2026-12-21
보고: core/ops/usage/routing-<YYYY>-W<주>.md (일요일 사용량 보고가 붙인다). 표준 라이브러리만.
"""
import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import routing as R  # noqa: E402

TASKS = os.path.join(ROOT, 'core', 'agents', 'tasks')
EVAL = os.path.join(TASKS, 'out', '_eval.jsonl')
SO_LOG = os.path.join(ROOT, 'core', 'agents', 'second_opinion.jsonl')
GEM_LOG = os.path.join(ROOT, 'core', 'agents', 'gemini_eval.jsonl')
LEDGER = os.path.join(ROOT, 'core', 'ops', 'ask', 'ledger')
REPORT_DIR = os.path.join(ROOT, 'core', 'ops', 'usage')
INBOX = os.path.join(ROOT, 'core', 'signal', 'hq', 'inbox')
KST = dt.timezone(dt.timedelta(hours=9))
KIND_JOB = {'code': 'code_review', 'plan': 'plan_review', 'fact': 'numbers_xcheck'}   # second_opinion.py와 같음(옛 줄 job 추정)
VSCORE = {'채택': 1.0, '부분': 0.5, '버림': 0.0}
A = sys.argv[1:]


def arg(name, d=None):
    return A[A.index(name) + 1] if name in A and A.index(name) + 1 < len(A) else d


def now():
    return dt.datetime.now(KST)


def jl(p):
    out = []
    if os.path.exists(p):
        for line in open(p, encoding='utf-8'):
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def parse_at(s):
    try:
        t = dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
        return t if t.tzinfo else t.replace(tzinfo=KST)
    except Exception:
        return None


def req_of(rid, cache={}):
    if rid not in cache:
        cache[rid] = jload(os.path.join(TASKS, 'req', f'{rid}.json'), {}) or {}
    return cache[rid]


def job_of(row, req):
    j = row.get('job') or req.get('job')
    if j:
        return j
    if req.get('rules') == 'review' or str(row.get('title') or '').startswith('두 번째 시각'):
        return KIND_JOB.get(req.get('kind') or row.get('kind'))
    return None


def collect(days, cfg):
    """{(job, seat): 통계} 와 {(job, slot): 통계}."""
    since = now() - dt.timedelta(days=days)
    cell = {}
    # 바꾼 뒤에는 새 표본으로만 본다 — 옛 칸 이름(primary·alt)이 바뀐 자리를 가리켜 다시 뒤집히지 않게(job별 마지막 log 시각 뒤만)
    cut = {}
    for lg in cfg.get('log') or []:
        t = parse_at(str(lg.get('at', '')).replace(' ', 'T'))
        if t and lg.get('job') and (lg['job'] not in cut or t > cut[lg['job']]):
            cut[lg['job']] = t

    def old(job, t):
        return job in cut and t.replace(microsecond=0) <= cut[job]

    def c(job, seat, slot):
        k = (job, seat)
        if k not in cell:
            cell[k] = {'job': job, 'seat': seat, 'slot': slot, 'n': 0, 'err': 0, 'late': 0, 'secs': [], 'v': [], 'usd': 0.0, 'ids': set()}
        return cell[k]

    # ① 결과(성공)
    for r in jl(EVAL):
        t = parse_at(r.get('at'))
        if not t or t < since or r.get('trial'):
            continue
        req = req_of(r.get('id'))
        job = job_of(r, req)
        if not job or old(job, t):
            continue
        seat = r.get('seat') or R.seat_of_result(r.get('who'), r.get('model'))
        slot = r.get('slot') if r.get('slot') not in (None, 'fixed') else R.slot_of(job, seat, cfg)
        x = c(job, seat, slot)
        x['n'] += 1
        x['ids'].add((r.get('id'), r.get('who')))
        if r.get('sec') is not None:
            x['secs'].append(r['sec'])
            tmo = float(req.get('timeout_min') or 20) * 60
            due = parse_at(req.get('due')) if req.get('due') and 'T' in str(req.get('due')) else None
            if r['sec'] > 0.75 * tmo or (due and t > due):
                x['late'] += 1
        x['usd'] += float(r.get('usd') or 0)
        if r.get('error'):   # 서버 코드가 직접 쓴 줄(레이더 추출 등 — 12/9 B)은 실패도 이 장부에
            x['err'] += 1
    # ② 실패(err.json — 다음 실행에서 다시 해 성공했으면 err 파일이 지워지므로 남은 것만 = 진짜 실패)
    for p in glob.glob(os.path.join(TASKS, 'out', '*.err.json')):
        e = jload(p, {}) or {}
        t = parse_at(e.get('finished') or e.get('started'))
        if not t or t < since or e.get('trial'):
            continue
        rid, who = e.get('id'), e.get('to')
        req = req_of(rid)
        job = job_of(e, req)
        if not job or not who or old(job, t):
            continue
        seat = e.get('seat') if e.get('seat') not in (None, 'gemini') else R.seat_of_result(who, e.get('model'))
        if who == 'gemini' and seat == 'gemini' and req.get('model'):
            seat = R.seat_of_gemini_name(req['model'])
        slot = e.get('slot') or req.get('slot')
        slot = slot if slot not in (None, 'fixed') else R.slot_of(job, seat, cfg)
        x = c(job, seat, slot)
        x['n'] += 1
        x['err'] += 1
    # ③ 판정(두 번째 시각 장부 → 없으면 제미나이 효과 장부)
    judged = set()
    for v in jl(SO_LOG):
        t = parse_at(v.get('at'))
        if not t or t < since or v.get('verdict') not in VSCORE:
            continue
        req = req_of(v.get('id'))
        job = v.get('job') or job_of(v, req)
        if not job or old(job, t):
            continue
        who = v.get('who') or 'gemini'
        seat = v.get('seat') or R.seat_of_result(who, v.get('model'))
        slot = v.get('slot') if v.get('slot') not in (None, 'fixed') else R.slot_of(job, seat, cfg)
        c(job, seat, slot)['v'].append(VSCORE[v['verdict']])
        judged.add((v.get('id'), who))
    ev = {(r.get('id'), r.get('who')): r for r in jl(EVAL)}
    for v in jl(GEM_LOG):
        t = parse_at(v.get('at'))
        if not t or t < since or v.get('verdict') not in VSCORE or v.get('id') is None:
            continue
        for who in ('gemini', 'claude'):
            if (v['id'], who) in judged or (v['id'], who) not in ev:
                continue
            r = ev[(v['id'], who)]
            job = job_of(r, req_of(v['id']))
            if not job or old(job, t):
                continue
            seat = r.get('seat') or R.seat_of_result(who, r.get('model'))
            slot = r.get('slot') if r.get('slot') not in (None, 'fixed') else R.slot_of(job, seat, cfg)
            c(job, seat, slot)['v'].append(VSCORE[v['verdict']])
            judged.add((v['id'], who))
    # ③-2 코드 판정(12/9 B — 레이더 추출처럼 서버 코드가 점수로 채택을 정해 _eval.jsonl에 verdict를 같이 쓴 줄)
    for r in jl(EVAL):
        t = parse_at(r.get('at'))
        if not t or t < since or r.get('verdict') not in VSCORE or (r.get('id'), r.get('who')) in judged:
            continue
        job = job_of(r, req_of(r.get('id')))
        if not job or old(job, t):
            continue
        seat = r.get('seat') or R.seat_of_result(r.get('who'), r.get('model'))
        slot = r.get('slot') if r.get('slot') not in (None, 'fixed') else R.slot_of(job, seat, cfg)
        c(job, seat, slot)['v'].append(VSCORE[r['verdict']])
        judged.add((r.get('id'), r.get('who')))
    # ④ API 장부(rjob이 있는 줄 — 일감 통로 api 줄은 ①에도 있으니 달러만 더하지 않게 app이 agent-tasks면 건너뜀)
    for p in glob.glob(os.path.join(LEDGER, '*.jsonl')):
        for r in jl(p):
            t = parse_at(r.get('at'))
            if not t or t < since or not r.get('rjob') or r.get('app') == 'agent-tasks' or old(r['rjob'], t):
                continue
            m = str(r.get('model') or '')
            seat = 'claude_api:' + ('judge' if 'opus' in m else 'fast' if 'haiku' in m else 'work')
            slot = r.get('slot') if r.get('slot') not in (None, 'fixed', 'other') else R.slot_of(r['rjob'], seat, cfg)
            x = c(r['rjob'], seat, slot)
            x['n'] += 1
            x['usd'] += float(r.get('usd') or 0)
    return cell


def by_slot(cell):
    out = {}
    for (job, seat), x in cell.items():
        k = (job, x['slot'])
        o = out.setdefault(k, {'n': 0, 'err': 0, 'late': 0, 'v': [], 'usd': 0.0, 'secs': [], 'seats': []})
        for f in ('n', 'err', 'late'):
            o[f] += x[f]
        o['v'] += x['v']
        o['usd'] += x['usd']
        o['secs'] += x['secs']
        o['seats'].append(seat)
    for o in out.values():
        o['adopt'] = sum(o['v']) / len(o['v']) if o['v'] else None
        o['err_rate'] = o['err'] / o['n'] if o['n'] else None
        o['late_rate'] = o['late'] / (o['n'] - o['err']) if o['n'] - o['err'] > 0 else None
        o['sec'] = round(sum(o['secs']) / len(o['secs'])) if o['secs'] else None
    return out


def decide(job, slots, rule):
    """(바꿀지, 까닭)."""
    p, a = slots.get((job, 'primary')), slots.get((job, 'alt'))
    if not p or not a:
        return False, '표본 없음(한쪽)'
    ms = int(rule.get('min_samples') or 6)
    gap = float(rule.get('adopt_gap_pp') or 15) / 100
    emax, lmax = float(rule.get('error_rate_max') or 0.2), float(rule.get('late_rate_max') or 0.2)
    if len(p['v']) >= ms and len(a['v']) >= ms and a['adopt'] - p['adopt'] > gap:
        return True, f"채택률 alt {a['adopt']:.0%} > primary {p['adopt']:.0%} (+{(a['adopt'] - p['adopt']) * 100:.0f}%p, 판정 {len(p['v'])}·{len(a['v'])}건)"
    if p['n'] >= ms and a['n'] - a['err'] >= 3:
        if p['err_rate'] is not None and p['err_rate'] > emax and (a['err_rate'] or 0) <= emax:
            return True, f"오류율 primary {p['err_rate']:.0%} > {emax:.0%} (alt {a['err_rate']:.0%}, 결과 {p['n']}·{a['n']}건)"
        if p['late_rate'] is not None and p['late_rate'] > lmax and (a['late_rate'] or 0) <= lmax:
            return True, f"늦음률 primary {p['late_rate']:.0%} > {lmax:.0%} (alt {a['late_rate']:.0%})"
    need = []
    if len(p['v']) < ms or len(a['v']) < ms:
        need.append(f"판정 {len(p['v'])}·{len(a['v'])}/{ms}")
    return False, '그대로' + (f"({', '.join(need)})" if need else '')


def gpt_handover(cfg, day):
    """until_gpt 지난 job의 GPT 자리 → alt로. [(job, 전, 후, 까닭)]"""
    out = []
    for job, j in (cfg.get('jobs') or {}).items():
        last = R.gpt_last(j)
        if day <= last or not (R.has_gpt(j.get('primary')) or R.has_gpt(j.get('alt'))):
            continue
        before = {'primary': j.get('primary'), 'alt': j.get('alt')}
        if R.has_gpt(j.get('primary')):
            rest = R.strip_gpt(j.get('primary'))
            alt_ok = j.get('alt') and not R.has_gpt(j.get('alt'))
            j['primary'] = j['alt'] if alt_ok else (rest or 'gemini:neon')
            j['alt'] = rest if (alt_ok and rest and rest != j['primary']) else R.gpt_free_alt(j['primary'])
        if R.has_gpt(j.get('alt')):
            j['alt'] = R.strip_gpt(j['alt']) or R.gpt_free_alt(j['primary'])
            if j['alt'] == j['primary']:
                j['alt'] = R.gpt_free_alt(j['primary'])
        j['gpt_handover'] = day
        out.append((job, before, {'primary': j['primary'], 'alt': j['alt']}, f'GPT 구독 끝(until {last}) — GPT 자리를 alt로 넘김'))
    return out


def pct(x):
    return '-' if x is None else f'{x:.0%}'


def main():
    days = int(arg('--days', '28'))
    day = arg('--today') or now().date().isoformat()
    cfg = R.load()
    rule = cfg.get('switch_rule') or {}
    cell = collect(days, cfg)
    slots = by_slot(cell)
    changes = []
    for job, j in (cfg.get('jobs') or {}).items():
        sw, why = decide(job, slots, rule)
        j_note = why
        if sw and j.get('alt') and not str(j.get('alt')).startswith('claude_session'):
            before = {'primary': j.get('primary'), 'alt': j.get('alt')}
            j['primary'], j['alt'] = j['alt'], j['primary']
            changes.append((job, before, {'primary': j['primary'], 'alt': j['alt']}, why))
            j_note = '교체 — ' + why
        j.setdefault('_review', None)
        j['_review'] = j_note
    changes += gpt_handover(cfg, day)
    # 보고 파일
    iso = dt.date.fromisoformat(day).isocalendar()
    week = f'{iso[0]}-W{iso[1]:02d}'
    lines = [f'# 배치표 성적표 {week} ({day}, 최근 {days}일) — core/tools/routing_review.py',
             '', '석스님 12/9 05:25 "그 회사 그 모델이 잘하는지 체크해서 아니다 싶으면 바로 더 잘하는 회사로 교체". 규칙 routing.json switch_rule '
             f"(판정 {rule.get('min_samples')}건↑·채택률 {rule.get('adopt_gap_pp')}%p·오류·늦음 {rule.get('error_rate_max')}).", '',
             '| job | 칸 | 자리 | 결과 | 채택률(판정) | 오류 | 늦음 | 평균 초 | 달러 |', '|---|---|---|---|---|---|---|---|---|']
    for job in (cfg.get('jobs') or {}):
        for slot in ('primary', 'alt', 'other'):
            o = slots.get((job, slot))
            if not o:
                continue
            lines.append(f"| {job} | {slot} | {', '.join(sorted(set(o['seats'])))} | {o['n']} | {pct(o['adopt'])}({len(o['v'])}) | {pct(o['err_rate'])} | "
                         f"{pct(o['late_rate'])} | {o['sec'] or '-'} | {o['usd']:.2f} |")
    lines += ['', '## 판정']
    for job, j in (cfg.get('jobs') or {}).items():
        lines.append(f"- {job}: {j.get('_review')} (지금 primary {j.get('primary')} · alt {j.get('alt')})")
    lines += ['', '## 바꾼 것' if changes else '## 바꾼 것 — 없음']
    for job, b, a, why in changes:
        lines.append(f"- {job}: {b['primary']} / {b['alt']} → {a['primary']} / {a['alt']} — {why}")
    loose = [k for k, x in cell.items() if x['slot'] == 'other']
    if loose:
        lines.append(f"- 배치표 칸에 안 맞는 자리 {len(loose)}개(other — 직접 to를 정한 일감 등): " + ', '.join(f'{j}:{s}' for j, s in loose[:12]))
    report = '\n'.join(lines) + '\n'
    print(report)
    for j in (cfg.get('jobs') or {}).values():
        j.pop('_review', None)
    if '--apply' not in A:
        return 0
    os.makedirs(REPORT_DIR, exist_ok=True)
    open(os.path.join(REPORT_DIR, f'routing-{week}.md'), 'w', encoding='utf-8').write(report)
    if changes:
        stamp = now().strftime('%Y-%m-%d %H:%M')
        cfg.setdefault('log', [])
        for job, b, a, why in changes:
            cfg['log'].append({'at': now().isoformat(timespec='seconds'), 'job': job, 'from': b, 'to': a, 'why': why, 'by': 'routing-review'})
        cfg['updated'] = f'{stamp} routing-review(서버) — 성적 교체'
        tmp = R.ROUTING + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, ensure_ascii=False, indent=1)
            f.write('\n')
        os.replace(tmp, R.ROUTING)
        os.makedirs(INBOX, exist_ok=True)
        body = ['# 배치표 자동 교체 — routing-review', '- 보낸 곳: 서버 routing-review', '- 받는 곳: hq', '- 급함: 다음 정기', '- 종류: 알림', '']
        body += [f"- {job}: {b['primary']} / {b['alt']} → {a['primary']} / {a['alt']} — {why}" for job, b, a, why in changes]
        body += ['', f'성적표 core/ops/usage/routing-{week}.md · 되돌리려면 core/agents/routing.json primary·alt를 고치고 log에 한 줄.']
        open(os.path.join(INBOX, f"{now():%Y%m%d-%H%M}-routing-교체.md"), 'w', encoding='utf-8').write('\n'.join(body) + '\n')
        print(f'routing.json 바꿈 {len(changes)}건 + hq 편지')
    return 0


if __name__ == '__main__':
    sys.exit(main())
