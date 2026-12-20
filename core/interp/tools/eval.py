#!/usr/bin/env python3
"""해석실 1달 평가 — '연산을 더 들인 해석실 방식'이 '이전 방식'보다 나아졌나 (2026-12-20 석스님).
잣대는 core/interp/EVAL.md(사전 등록, v2 — 아스트라·네온 검토 반영). 이 파일은 그 잣대를 셈만 한다.

  freeze              기준선 판 목록·해시·예측 id 모집단·EVAL.md 해시를 고정 → eval/baseline.json (있으면 안 덮음)
  report [--end D]    기준선과 시험을 같은 식으로(채점은 둘 다 --end 시점까지 다시 셈) → eval/report-<D>.json
  blind [--date D]    블라인드 짝 두 묶음(A: 기준선 10판 전수 ↔ 시험 판 길이 맞춤 / B: 같은 주 대조일 판 ↔ 해석판 받은 판)
                      → eval/blind-<D>.md(사람용) · blind-<D>-swap.md(AI용 가·나 뒤집음) · 답 key는 --key 경로(허브에 커밋하지 않음)
  agree --date D --key 경로   eval/picks-<D>.json(석스님·fable·astra·neon, AI는 정·반 두 번) → 승수·부호검정·일치율·AC1
공개 허브에는 숫자·판 날짜만. 보유·비중·계좌 0.
"""
import argparse, datetime as dt, glob, hashlib, json, math, os, random, re, sys

HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
EV = os.path.join(HUB, 'core', 'interp', 'eval')
ED = os.path.join(HUB, 'core', 'brief', 'editions')
OUT = os.path.join(HUB, 'core', 'fusion', 'outcomes.jsonl')
MISS = os.path.join(HUB, 'core', 'thesis', 'memory', 'misses.jsonl')
USE = os.path.join(HUB, 'core', 'interp', 'use.jsonl')
DONE = os.path.join(HUB, 'core', 'b', 'inbox', 'done')
EVAL_MD = os.path.join(HUB, 'core', 'interp', 'EVAL.md')
KST = dt.timezone(dt.timedelta(hours=9))
BASE = ('2026-12-08', '2026-12-19')
TRIAL = ('2026-12-22', '2027-01-16')
HOLD_NIGHTS = ('2026-12-21', '2026-12-28', '2027-01-06', '2027-01-14')   # 시드 20261220, 주마다 월~목 하나 — 이 밤 해석판은 브리프에 주지 않음
HOLD_EDS = ('2026-12-22', '2026-12-29', '2027-01-07', '2027-01-15')      # 그래서 해석판 없이 나간 판(동기간 대조)
N_A, N_B = 10, 4
AREAS = ('brief', 'brief-front', 'seokonomy')
# 문체 진단용(판정에 쓰지 않음)
CAUSE = re.compile(r'때문|까닭|그래서|뜻이다|이어져|탓')
COUNTER = re.compile(r'반대로|다만|그러나|하지만|맞수|반론')
MASKS = [(re.compile(r'\d{4}[-./]\d{1,2}[-./]\d{1,2}'), '[날짜]'), (re.compile(r'(?<![\d/])\d{1,2}/\d{1,2}(?![\d/])'), '[날짜]'),
         (re.compile(r'\d{1,2}월\s*\d{1,2}일'), '[날짜]'), (re.compile(r'\d{1,2}일\s*\((월|화|수|목|금|토|일)\)'), '[날짜]'),
         (re.compile(r'\((월|화|수|목|금|토|일)\)'), ''), (re.compile(r'(19|20)\d{2}년?'), '[해]'),
         (re.compile(r'\d{1,2}월'), '[달]'), (re.compile(r'[월화수목금토일]요일'), '[요일]'),
         (re.compile(r'연말|연초|새해|신년|성탄|크리스마스|송년|연휴|휴장|섣달|세밑|정초'), '[시기]')]


def jl(p):
    if not os.path.exists(p):
        return []
    out = []
    for l in open(p, encoding='utf-8'):
        if l.strip():
            try:
                out.append(json.loads(l))
            except ValueError:
                pass
    return out


def text_of(e):
    f = e.get('front') or {}
    m = f.get('meaning') or {}
    return '\n\n'.join(str(x) for x in (f.get('summary', ''), m.get('line', ''), m.get('why', '')) if x)


def mask(t):
    for rx, rep in MASKS:
        t = rx.sub(rep, t)
    return t


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def editions(a, b, only=None):
    out, seen = [], set()
    for p in sorted(glob.glob(os.path.join(ED, '20??-??-??.json'))):
        d = os.path.basename(p)[:10]
        if not (a <= d <= b) or (only is not None and d not in only) or d in seen:
            continue
        try:
            e = json.load(open(p, encoding='utf-8'))
        except ValueError:
            print(f'⚠ 읽기 실패(빼고 셈): {p}', file=sys.stderr)
            continue
        if e.get('rehearsal') or e.get('sample') or not text_of(e).strip():
            continue
        seen.add(d)
        out.append((d, p, e))
    return out


def style(eds):
    """문체 진단 — 판정에 쓰지 않는다(EVAL 3절)."""
    rows = []
    for d, p, e in eds:
        t = text_of(e)
        rows.append({'date': d, 'chars': len(t), 'cause': round(len(CAUSE.findall(t)) / max(len(t), 1) * 1000, 2),
                     'counter': round(len(COUNTER.findall(t)) / max(len(t), 1) * 1000, 2)})
    if not rows:
        return {'n': 0}
    med = lambda k: sorted(r[k] for r in rows)[len(rows) // 2]
    return {'n': len(rows), 'median': {k: med(k) for k in ('chars', 'cause', 'counter')}, 'rows': rows}


def pred_ids(a, b):
    return sorted({r['id'] for r in jl(OUT) if r.get('kind') == 'predict' and r.get('area') in AREAS
                   and a <= (r.get('at') or r.get('date') or '')[:10] <= b})


def grade(ids, upto):
    """고정 모집단 ids를 upto 시점까지 들어온 채점으로. 같은 ref는 upto 안의 마지막 채점."""
    last = {}
    for r in jl(OUT):
        if r.get('kind') == 'grade' and r.get('ref') in ids and (r.get('at') or '')[:10] <= upto:
            last[r['ref']] = r
    g = list(last.values())
    hit = [x for x in g if x.get('score') in (0, 1)]
    br = [x for x in g if isinstance(x.get('brier'), (int, float)) and isinstance(x.get('brier_clim'), (int, float))]
    res = {'n': len(ids), 'graded': len(g), 'hit_n': len(hit), 'brier_n': len(br), 'ungraded': len(ids) - len(g)}
    if hit:
        res['hit'] = round(sum(x['score'] for x in hit) / len(hit), 3)
    if br:
        b, c = sum(x['brier'] for x in br) / len(br), sum(x['brier_clim'] for x in br) / len(br)
        res.update({'brier': round(b, 4), 'brier_clim': round(c, 4), 'skill': round(1 - b / c, 3) if c else None})
    return res


def misses(eds_dates):
    """판이 나간 날을 분모로(놓침 0인 날 포함). 기록이 하나도 없으면 미산출."""
    days = set(eds_dates)
    m = [r for r in jl(MISS) if r.get('day') in days]
    if not days:
        return {'days': 0}
    return {'days': len(days), 'rows': len(m), 'uncovered': sum(1 for r in m if r.get('covered') is False),
            'uncovered_per_day': round(sum(1 for r in m if r.get('covered') is False) / len(days), 3),
            'note': '놓침 점검이 세지면 발견량 자체가 늘 수 있음(참고)'}


def cost(a, b):
    runs, tools, web, missing = 0, 0, 0, 0
    for p in glob.glob(os.path.join(DONE, '????????-*-해석실-*.md')):
        n = os.path.basename(p)[:8]
        d = f'{n[:4]}-{n[4:6]}-{n[6:]}'
        if not (a <= d <= b):
            continue
        runs += 1
        line = next((l for l in open(p, encoding='utf-8') if l.startswith('소모:') or l.startswith('- 소모:')), '')
        if not line:
            missing += 1
            continue
        m = re.search(r'도구 호출\s*약?\s*(\d+)', line); tools += int(m.group(1)) if m else 0
        m = re.search(r'웹 검색\s*(\d+)', line); web += int(m.group(1)) if m else 0
    return {'runs': runs, 'tool_calls': tools, 'web': web, 'no_cost_line': missing}


def interp_funnel(upto):
    led = [r for r in jl(os.path.join(HUB, 'core', 'interp', 'ledger.jsonl')) if r['date'] >= '2026-12-21' and r['date'] <= upto]
    uses = [u for u in jl(USE) if '소급' not in (u.get('by') or '')]
    last = {}
    for u in uses:
        last[u['id']] = u.get('verdict')
    offered = [r for r in led if not r.get('hold')]
    read = [r for r in offered if r['id'] in last]
    took = [r for r in read if last[r['id']] in ('use', 'part')]
    due = [r for r in led if r.get('check') and r['check'] <= upto]
    return {'written': len(led), 'offered': len(offered), 'read': len(read), 'took': len(took),
            'read_rate': round(len(read) / len(offered), 3) if offered else None,
            'take_rate': round(len(took) / len(read), 3) if read else None, 'check_due': len(due)}


def sign_p(k, n):
    """단측 정확 부호검정 P(X>=k), X~Bin(n, .5)."""
    return round(sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n, 4) if n else None


def verdict(k, n):
    if n < 8:
        return f'판단 유보(동점 뺀 짝 {n} < 8)'
    p = sign_p(k, n)
    if p <= 0.05:
        return f'차이 있음(시험 {k}/{n}, p={p})'
    if sign_p(n - k, n) <= 0.05:
        return f'반대로 차이(이전 {n - k}/{n})'
    if k / n >= 0.7:
        return f'약한 신호(시험 {k}/{n}, p={p})'
    return f'차이 없음(시험 {k}/{n}, p={p})'


def main(a):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('freeze')
    r = sp.add_parser('report'); r.add_argument('--end')
    bl = sp.add_parser('blind'); bl.add_argument('--date'); bl.add_argument('--seed', type=int, default=20270117); bl.add_argument('--key', required=True)
    ag = sp.add_parser('agree'); ag.add_argument('--date', required=True); ag.add_argument('--key', required=True)
    x = ap.parse_args(a)
    os.makedirs(EV, exist_ok=True)
    bp = os.path.join(EV, 'baseline.json')
    if x.cmd == 'freeze':
        if os.path.exists(bp):
            sys.exit('기준선이 이미 있음 — 덮지 않는다(사전 등록)')
        eds = editions(*BASE)
        base = {'frozen_at': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M'), 'window': BASE, 'eval_md_sha256': sha(EVAL_MD),
                'editions': {d: sha(p) for d, p, _ in eds}, 'pred_ids': pred_ids(*BASE),
                'hold_nights': HOLD_NIGHTS, 'hold_editions': HOLD_EDS, 'n_a': N_A, 'n_b': N_B,
                'style_at_freeze': style(eds), 'grade_at_freeze': grade(set(pred_ids(*BASE)), dt.datetime.now(KST).strftime('%Y-%m-%d'))}
        json.dump(base, open(bp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f"기준선 고정: 판 {len(eds)} · 예측 모집단 {len(base['pred_ids'])} · EVAL.md {base['eval_md_sha256'][:12]}")
        return 0
    base = json.load(open(bp, encoding='utf-8'))
    probs = []
    if sha(EVAL_MD) != base['eval_md_sha256']:
        probs.append('EVAL.md가 고정 뒤 바뀜 — 6절 바꿈 기록과 대조할 것')
    for d, h in base['editions'].items():
        p = os.path.join(ED, d + '.json')
        if not os.path.exists(p):
            probs.append(f'기준선 판 없어짐: {d}')
        elif sha(p) != h:
            probs.append(f'기준선 판 바뀜: {d}')
    if x.cmd == 'report':
        end = min(x.end or dt.datetime.now(KST).strftime('%Y-%m-%d'), TRIAL[1])
        b_eds = editions(*BASE, only=set(base['editions']))
        t_eds = editions(TRIAL[0], end)
        hold = [e for e in t_eds if e[0] in HOLD_EDS]
        rep = {'at': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M'), 'end': end, 'problems': probs,
               'base': {'editions': len(b_eds), 'grade': grade(set(base['pred_ids']), end), 'misses': misses([d for d, _, _ in b_eds]),
                        'style': style(b_eds)},
               'trial': {'editions': len(t_eds), 'hold_editions': [d for d, _, _ in hold],
                         'grade': grade(set(pred_ids(TRIAL[0], end)), end), 'misses': misses([d for d, _, _ in t_eds]),
                         'style': style(t_eds), 'cost': cost('2026-12-21', end), 'funnel': interp_funnel(end)}}
        rp = os.path.join(EV, f'report-{end}.json')
        json.dump(rep, open(rp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        B, T = rep['base'], rep['trial']
        print(f"해석실 평가 셈(판정 아님) — 이전 {BASE[0]}~{BASE[1]} {B['editions']}판 / 시험 {TRIAL[0]}~{end} {T['editions']}판(대조일 {len(hold)})")
        print(f"  예측(같은 시점 {end}까지 채점): 이전 {B['grade']} / 시험 {T['grade']}")
        print(f"  놓침(판 나간 날 분모): 이전 {B['misses']} / 시험 {T['misses']}")
        print(f"  해석판 흐름: {T['funnel']} · 비용: {T['cost']}")
        print(f"  문체 진단(판정 아님) 중앙값: 이전 {B['style'].get('median')} / 시험 {T['style'].get('median')}")
        for p_ in probs:
            print('  ⚠', p_)
        print(f'  씀: {rp}')
    elif x.cmd == 'blind':
        d0 = x.date or dt.datetime.now(KST).strftime('%Y-%m-%d')
        md = os.path.join(EV, f'blind-{d0}.md')
        if os.path.exists(md) or os.path.exists(x.key):
            sys.exit('이미 만든 짝이 있음 — 덮지 않는다')
        if probs:
            sys.exit('기준선 검사 실패 — 짝을 만들지 않는다: ' + '; '.join(probs))
        rnd = random.Random(x.seed)
        b_eds = editions(*BASE, only=set(base['editions']))
        t_all = [e for e in editions(TRIAL[0], TRIAL[1]) if e[0] not in HOLD_EDS]
        hold = editions(TRIAL[0], TRIAL[1], only=set(HOLD_EDS))
        if len(b_eds) < N_A or len(t_all) < N_A:
            sys.exit(f'A묶음 판 모자람: 이전 {len(b_eds)} 시험 {len(t_all)} (필요 {N_A})')
        # A: 기준선 10판 전수 — 시험 판 가운데 글 길이가 가장 가까운 것(겹치지 않게, ±15% 밖이면 표시)
        pool, pairs = list(t_all), []
        for e in sorted(b_eds, key=lambda e: len(text_of(e[2]))):
            L = len(text_of(e[2]))
            pool.sort(key=lambda t: (abs(len(text_of(t[2])) - L), rnd.random()))
            t = pool.pop(0)
            pairs.append(('A', e, t, abs(len(text_of(t[2])) - L) / L > 0.15))
        # B: 같은 주 — 대조일 판(해석판 없음) ↔ 같은 주 해석판 받은 판
        rest = [e for e in t_all if e not in [p_[2] for p_ in pairs]] + [p_[2] for p_ in pairs]
        for h in hold[:N_B]:
            hd = dt.date.fromisoformat(h[0]); wk = hd.isocalendar()[:2]
            same = [t for t in rest if dt.date.fromisoformat(t[0]).isocalendar()[:2] == wk]
            if not same:
                continue
            L = len(text_of(h[2]))
            t = min(same, key=lambda t: (abs(len(text_of(t[2])) - L), rnd.random()))
            pairs.append(('B', h, t, abs(len(text_of(t[2])) - L) / L > 0.15))
        rnd.shuffle(pairs)
        key, A, S = {}, ['# 해석실 블라인드 비교 — 짝마다 더 깊은 쪽 (날짜·시기 가림)', ''], ['# 해석실 블라인드 비교 — AI 두 번째 판(가·나 뒤집음)', '']
        intro = '질문은 `eval/blind-judge-prompt.md` 그대로. 숫자 자리 {{…}}·[날짜]·[달]·[시기]는 가린 자리다.'
        A += [intro, '']; S += [intro, '']
        for i, (grp, old, new, far) in enumerate(pairs, 1):
            lab_old, lab_new = ('이전' if grp == 'A' else '대조'), '시험'
            sides = [(lab_old, old), (lab_new, new)]
            rnd.shuffle(sides)
            pid = f'짝{i:02d}'
            key[pid] = {'group': grp, '가': f'{sides[0][0]} {sides[0][1][0]}', '나': f'{sides[1][0]} {sides[1][1][0]}', 'len_far': far}
            ga, na = mask(text_of(sides[0][1][2])), mask(text_of(sides[1][1][2]))
            A += [f'## {pid}', '', '**가**', '', ga, '', '**나**', '', na, '', '고른 것(가·나·같음): ___  까닭: ___  날짜를 알아봄(예·아니오): ___', '']
            S += [f'## {pid}', '', '**가**', '', na, '', '**나**', '', ga, '']
        left = [l for l in '\n'.join(A).split('\n') if re.search(r'(?<![\d/{])\d{1,2}/\d{1,2}(?![\d/])|20\d\d', l)]
        open(md, 'w', encoding='utf-8').write('\n'.join(A))
        open(os.path.join(EV, f'blind-{d0}-swap.md'), 'w', encoding='utf-8').write('\n'.join(S))
        json.dump({'seed': x.seed, 'made': dt.datetime.now(KST).isoformat(), 'md_sha256': sha(md), 'pairs': key},
                  open(x.key, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'짝 {len(pairs)}개(A {sum(1 for p_ in pairs if p_[0]=="A")} · B {sum(1 for p_ in pairs if p_[0]=="B")}) → {md} · 뒤집은 판 · key {x.key}(허브에 커밋 금지)')
        if left:
            print(f'⚠ 가림 뒤에도 날짜처럼 보이는 줄 {len(left)}개 — 손으로 확인')
    else:  # agree
        K = json.load(open(x.key, encoding='utf-8'))
        if K.get('md_sha256') and os.path.exists(os.path.join(EV, f'blind-{x.date}.md')) and sha(os.path.join(EV, f'blind-{x.date}.md')) != K['md_sha256']:
            probs.append('짝 파일이 만든 뒤 바뀜')
        key = K['pairs']
        picks = json.load(open(os.path.join(EV, f'picks-{x.date}.json'), encoding='utf-8'))
        need = ['석스님', 'fable', 'astra', 'neon']
        miss_j = [w for w in need if w not in picks]
        pairs = sorted(key)

        def side_of(pair, pk, swapped=False):
            if pk == '같음':
                return '같음'
            if pk not in ('가', '나'):
                return None
            if swapped:
                pk = '나' if pk == '가' else '가'
            return '시험' if key[pair][pk].startswith('시험') else '이전'
        side, bad, dated, why = {}, {}, {}, {}
        for w, ans in picks.items():
            side[w], bad[w], dated[w], why[w] = {}, [], set(), {}
            first = ans.get('정', ans) if isinstance(ans, dict) else {}
            second = ans.get('반') if isinstance(ans, dict) else None
            for p_ in pairs:
                v = first.get(p_)
                if not isinstance(v, dict):
                    bad[w].append(p_); continue
                s1 = side_of(p_, v.get('pick'))
                if s1 is None:
                    bad[w].append(p_); continue
                if second is not None:
                    v2 = second.get(p_)
                    s2 = side_of(p_, v2.get('pick'), swapped=True) if isinstance(v2, dict) else None
                    if s2 != s1:
                        s1 = '같음'   # 순서 따라 바뀐 판정은 무효(같음)로
                side[w][p_] = s1
                why[w][p_] = v.get('why', '')
                if v.get('dated'):
                    dated[w].add(p_)

        def tally(w, grp=None, drop_dated=False):
            ps = [p_ for p_ in pairs if (grp is None or key[p_]['group'] == grp) and p_ in side[w] and not (drop_dated and p_ in dated[w])]
            k = sum(1 for p_ in ps if side[w][p_] == '시험'); l = sum(1 for p_ in ps if side[w][p_] == '이전')
            return {'win': k, 'lose': l, 'tie': len(ps) - k - l, 'p': sign_p(k, k + l), 'verdict': verdict(k, k + l)}

        def ac1(a_, b_):
            ps = [p_ for p_ in pairs if side[a_].get(p_) in ('시험', '이전') and side[b_].get(p_) in ('시험', '이전')]
            if not ps:
                return {'n': 0}
            po = sum(1 for p_ in ps if side[a_][p_] == side[b_][p_]) / len(ps)
            pi = (sum(1 for p_ in ps if side[a_][p_] == '시험') + sum(1 for p_ in ps if side[b_][p_] == '시험')) / (2 * len(ps))
            pe = 2 * pi * (1 - pi)
            return {'n': len(ps), 'same': sum(1 for p_ in ps if side[a_][p_] == side[b_][p_]), 'agree': round(po, 2),
                    'ac1': round((po - pe) / (1 - pe), 2) if pe < 1 else None}
        ws = [w for w in need if w in side]
        res = {'problems': probs + [f'심사자 없음: {miss_j}'] * bool(miss_j), 'bad_answers': {w: v for w, v in bad.items() if v},
               'by_judge': {w: {'all': tally(w), 'A': tally(w, 'A'), 'B': tally(w, 'B'), 'not_dated': tally(w, 'A', True),
                                'dated_n': len(dated[w])} for w in ws},
               'pairwise': {f'{a_}~{b_}': ac1(a_, b_) for i, a_ in enumerate(ws) for b_ in ws[i + 1:]},
               'all4_same': sum(1 for p_ in pairs if all(side[w].get(p_) in ('시험', '이전') for w in ws) and len({side[w][p_] for w in ws}) == 1),
               'ai3_same': sum(1 for p_ in pairs if all(side[w].get(p_) in ('시험', '이전') for w in ws if w != '석스님') and len({side[w].get(p_) for w in ws if w != '석스님'}) == 1)}
        if '석스님' in side:
            res['verdict_A'] = res['by_judge']['석스님']['A']['verdict']
            res['verdict_A_not_dated'] = res['by_judge']['석스님']['not_dated']['verdict']
            res['verdict_B'] = res['by_judge']['석스님']['B']
            res['split_with_boss'] = [{'pair': p_, 'boss': side['석스님'].get(p_), **{w: [side[w].get(p_), why[w].get(p_, '')] for w in ws}}
                                      for p_ in pairs if sum(1 for w in ws if w != '석스님' and side[w].get(p_) not in (None, side['석스님'].get(p_))) >= 2]
        json.dump({'date': x.date, 'side': side, **res}, open(os.path.join(EV, f'agree-{x.date}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
