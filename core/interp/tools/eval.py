#!/usr/bin/env python3
"""해석실 1달 평가 — '연산을 더 들인 해석실 방식'이 '이전 방식'보다 나아졌나 (2026-12-20 석스님).
잣대는 core/interp/EVAL.md에 결과 보기 전에 적어 두었다(사전 등록). 이 파일은 그 잣대를 셈만 한다.

  freeze              기준선(시험 전 판·예측·놓침)을 지금 값으로 고정 → core/interp/eval/baseline.json (이미 있으면 안 덮음)
  report [--end D]    시험 기간을 같은 식으로 세어 기준선과 나란히 → core/interp/eval/report-<D>.json + 표 출력
  agree --date D            심사 넷(석스님·fable·astra·neon) 답 eval/picks-D.json 을 답 key와 맞춰 시험 쪽 고른 수·서로 일치·카파
  blind [--n 6] [--seed N]   1/17 블라인드 짝(이전 판 총평 vs 시험 판 총평, 이름 가림) → eval/blind-<D>.md, 답은 eval/blind-<D>.key.json
공개 허브에는 숫자·판 날짜만. 보유·비중·계좌 0.
"""
import argparse, datetime as dt, glob, hashlib, json, os, random, re, sys

HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
EV = os.path.join(HUB, 'core', 'interp', 'eval')
ED = os.path.join(HUB, 'core', 'brief', 'editions')
OUT = os.path.join(HUB, 'core', 'fusion', 'outcomes.jsonl')
MISS = os.path.join(HUB, 'core', 'thesis', 'memory', 'misses.jsonl')
USE = os.path.join(HUB, 'core', 'interp', 'use.jsonl')
DONE = os.path.join(HUB, 'core', 'b', 'inbox', 'done')
KST = dt.timezone(dt.timedelta(hours=9))
BASE = ('2026-12-08', '2026-12-19')     # 시험 전 판(브리프 창간 ~ 시험 첫날 아침 판)
TRIAL = ('2026-12-22', '2027-01-16')    # 해석판을 읽기 시작하는 판 ~ 판정 전날
CAUSE = re.compile(r'때문|까닭|그래서|뜻이다|이어진|이어져|탓')
COUNTER = re.compile(r'반대로|다만|그러나|하지만|맞수|반론')
DATED = re.compile(r'\d{1,2}/\d{1,2}')
COND = re.compile(r'면[ ,]|라면|틀리려면|깨지면|넘으면|밑돌면')


def jl(p):
    if not os.path.exists(p):
        return []
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]


def text_of(e):
    f = e.get('front') or {}
    m = f.get('meaning') or {}
    return ' '.join(str(x) for x in (f.get('summary', ''), m.get('line', ''), m.get('why', '')))


def per1k(rx, t):
    return round(len(rx.findall(t)) / max(len(t), 1) * 1000, 2)


def editions(a, b):
    out = []
    for p in sorted(glob.glob(os.path.join(ED, '20*.json'))):
        d = os.path.basename(p)[:10]
        if a <= d <= b:
            try:
                e = json.load(open(p, encoding='utf-8'))
            except ValueError:
                continue
            if e.get('rehearsal') or e.get('sample'):
                continue
            out.append((d, p, e))
    return out


def depth(eds):
    rows = []
    for d, p, e in eds:
        t = text_of(e)
        br = e.get('brief') or {}
        rows.append({'date': d, 'chars': len(t), 'cause': per1k(CAUSE, t), 'counter': per1k(COUNTER, t),
                     'dated': per1k(DATED, t), 'cond': per1k(COND, t),
                     'ifthen': len(br.get('ifthen') or []), 'preds': len(br.get('preds') or [])})
    if not rows:
        return {'n': 0, 'rows': []}
    avg = {k: round(sum(r[k] for r in rows) / len(rows), 2) for k in ('chars', 'cause', 'counter', 'dated', 'cond', 'ifthen', 'preds')}
    return {'n': len(rows), 'avg': avg, 'rows': rows}


def preds(a, b, areas=('brief', 'brief-front', 'seokonomy')):
    rows = jl(OUT)
    pr = {r['id']: r for r in rows if r['kind'] == 'predict' and r.get('area') in areas and a <= (r.get('at') or r.get('date') or '')[:10] <= b}
    gr = {}
    for r in rows:
        if r['kind'] == 'grade' and r.get('ref') in pr:
            gr[r['ref']] = r
    g = [gr[k] for k in pr if k in gr and gr[k].get('brier') is not None]
    if not g:
        return {'n': len(pr), 'graded': 0}
    br = sum(x['brier'] for x in g) / len(g)
    cl = sum(x.get('brier_clim', 0.25) for x in g) / len(g)
    return {'n': len(pr), 'graded': len(g), 'hit': round(sum(1 for x in g if x.get('score') == 1) / len(g), 3),
            'brier': round(br, 4), 'brier_clim': round(cl, 4), 'skill': round(1 - br / cl, 3) if cl else None,
            'ids': sorted(pr)}


def misses(a, b):
    m = [r for r in jl(MISS) if a <= r.get('day', '') <= b]
    days = len({r['day'] for r in m}) or 1
    return {'n': len(m), 'uncovered': sum(1 for r in m if not r.get('covered')), 'days': days}


def cost(a, b):
    n, tools, web = 0, 0, 0
    for p in glob.glob(os.path.join(DONE, '*-해석실-*.md')):
        d = os.path.basename(p)[:8]
        d = f'{d[:4]}-{d[4:6]}-{d[6:]}'
        if not (a <= d <= b):
            continue
        t = open(p, encoding='utf-8').read()
        n += 1
        m = re.search(r'도구 호출 약 (\d+)', t)
        tools += int(m.group(1)) if m else 0
        m = re.search(r'웹 검색 (\d+)', t)
        web += int(m.group(1)) if m else 0
    return {'runs': n, 'tool_calls': tools, 'web': web}


def use_split(a, b):
    """시험 안에서: 해석판을 읽고 무언가 받은 판(use·part) vs 안 읽거나 버린 판 — 같은 기간 견주기."""
    got = {}
    for u in jl(USE):
        w = u.get('where', '')
        if w.startswith('brief:') and '소급' not in u.get('by', ''):
            d = w.split(':', 1)[1][:10]
            got.setdefault(d, set()).add(u['verdict'])
    eds = editions(a, b)
    took = [x for x in eds if got.get(x[0], set()) & {'use', 'part'}]
    rest = [x for x in eds if x not in took]
    return {'took': depth(took).get('avg'), 'took_n': len(took), 'rest': depth(rest).get('avg'), 'rest_n': len(rest)}


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main(a):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('freeze')
    r = sp.add_parser('report'); r.add_argument('--end')
    bl = sp.add_parser('blind'); bl.add_argument('--n', type=int, default=6); bl.add_argument('--seed', type=int, default=20270117)
    ag = sp.add_parser('agree'); ag.add_argument('--date', required=True)
    x = ap.parse_args(a)
    os.makedirs(EV, exist_ok=True)
    bp = os.path.join(EV, 'baseline.json')
    if x.cmd == 'freeze':
        if os.path.exists(bp):
            sys.exit('기준선이 이미 있음 — 덮지 않는다(사전 등록)')
        eds = editions(*BASE)
        base = {'frozen_at': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M'), 'window': BASE,
                'eval_md_sha256': sha(os.path.join(HUB, 'core', 'interp', 'EVAL.md')),
                'editions': {d: sha(p) for d, p, _ in eds},
                'depth': depth(eds), 'preds': preds(*BASE), 'misses': misses('2026-12-01', BASE[1])}
        json.dump(base, open(bp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f"기준선 고정: 판 {len(eds)} · 예측 {base['preds'].get('n')}(채점 {base['preds'].get('graded')}) · 놓침 {base['misses']['n']}")
    elif x.cmd == 'report':
        base = json.load(open(bp, encoding='utf-8'))
        end = min(x.end or dt.datetime.now(KST).strftime('%Y-%m-%d'), TRIAL[1])
        tr = {'window': [TRIAL[0], end], 'depth': depth(editions(TRIAL[0], end)), 'preds': preds(TRIAL[0], end),
              'misses': misses(TRIAL[0], end), 'cost': cost('2026-12-21', end), 'split': use_split(TRIAL[0], end)}
        bad = [d for d, h in base['editions'].items() if os.path.exists(os.path.join(ED, d + '.json')) and sha(os.path.join(ED, d + '.json')) != h]
        rep = {'at': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M'), 'base': {k: base[k] for k in ('window', 'depth', 'preds', 'misses')},
               'trial': tr, 'baseline_changed': bad}
        rp = os.path.join(EV, f'report-{end}.json')
        json.dump(rep, open(rp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        b, t = base['depth'].get('avg', {}), tr['depth'].get('avg', {})
        print(f'해석실 평가 — 이전 {BASE[0]}~{BASE[1]} ({base["depth"]["n"]}판) vs 시험 {TRIAL[0]}~{end} ({tr["depth"]["n"]}판)')
        for k, ko in (('cause', '까닭 잇는 말/1000자'), ('counter', '반대 짚기/1000자'), ('cond', '조건문/1000자'), ('dated', '날짜 박힌 확인/1000자'), ('ifthen', '갈림길 수/판'), ('preds', '예측 수/판'), ('chars', '총평 글자')):
            print(f'  {ko}: {b.get(k)} → {t.get(k)}')
        bp_, tp = base['preds'], tr['preds']
        print(f"  예측: 이전 채점 {bp_.get('graded')} 적중 {bp_.get('hit')} 기량 {bp_.get('skill')} → 시험 채점 {tp.get('graded')} 적중 {tp.get('hit')} 기량 {tp.get('skill')}")
        print(f"  놓침(하루당): {round(base['misses']['n']/base['misses']['days'],2)} → {round(tr['misses']['n']/tr['misses']['days'],2)}")
        print(f"  같은 기간 견주기: 해석판 받은 판 {tr['split']['took_n']} {tr['split']['took']} / 안 받은 판 {tr['split']['rest_n']} {tr['split']['rest']}")
        print(f"  비용: 회차 {tr['cost']['runs']} · 도구 호출 약 {tr['cost']['tool_calls']} · 웹 검색 {tr['cost']['web']}")
        if bad:
            print(f'  ⚠ 기준선 판이 고정 뒤 바뀜: {bad}')
        print(f'  씀: {rp}')
    elif x.cmd == 'agree':
        key = json.load(open(os.path.join(EV, f'blind-{x.date}.key.json'), encoding='utf-8'))
        picks = json.load(open(os.path.join(EV, f'picks-{x.date}.json'), encoding='utf-8'))
        side = {}   # 심사자 → 짝 → '시험'|'이전'
        for who, ans in picks.items():
            side[who] = {}
            for pair, v in ans.items():
                pk = v['pick'] if isinstance(v, dict) else v
                if pair in key and pk in key[pair]:
                    side[who][pair] = key[pair][pk].split()[0]
        pairs = sorted(key)
        res = {'trial_wins': {w: sum(1 for p_ in pairs if side[w].get(p_) == '시험') for w in side},
               'dated': {w: sum(1 for v in picks[w].values() if isinstance(v, dict) and v.get('dated')) for w in picks}}
        def kappa(a_, b_):
            ps = [p_ for p_ in pairs if p_ in side[a_] and p_ in side[b_]]
            if not ps:
                return None, 0
            po = sum(1 for p_ in ps if side[a_][p_] == side[b_][p_]) / len(ps)
            pa = sum(1 for p_ in ps if side[a_][p_] == '시험') / len(ps)
            pb = sum(1 for p_ in ps if side[b_][p_] == '시험') / len(ps)
            pe = pa * pb + (1 - pa) * (1 - pb)
            return (round((po - pe) / (1 - pe), 2) if pe < 1 else None), sum(1 for p_ in ps if side[a_][p_] == side[b_][p_])
        ws = list(side)
        res['pairwise'] = {f'{a_}~{b_}': dict(zip(('kappa', 'same'), kappa(a_, b_))) for i, a_ in enumerate(ws) for b_ in ws[i + 1:]}
        res['all_same'] = sum(1 for p_ in pairs if len({side[w].get(p_) for w in ws}) == 1)
        boss = '석스님' if '석스님' in side else None
        if boss:
            n = res['trial_wins'][boss]
            res['verdict'] = '차이 있음' if n >= 5 else '약한 차이' if n == 4 else '차이 없음'
            res['split_pairs'] = [p_ for p_ in pairs if sum(1 for w in ws if w != boss and side[w].get(p_) != side[boss].get(p_)) >= 2]
        json.dump({'date': x.date, 'side': side, **res}, open(os.path.join(EV, f'agree-{x.date}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        end = dt.datetime.now(KST).strftime('%Y-%m-%d')
        rnd = random.Random(x.seed)
        b = editions(*BASE); t = editions(TRIAL[0], TRIAL[1])
        rnd.shuffle(b); rnd.shuffle(t)
        pairs, key = [], {}
        for i in range(min(x.n, len(b), len(t))):
            sides = [('이전', b[i]), ('시험', t[i])]
            rnd.shuffle(sides)
            key[f'짝{i+1}'] = {'가': f'{sides[0][0]} {sides[0][1][0]}', '나': f'{sides[1][0]} {sides[1][1][0]}'}
            pairs.append((i + 1, text_of(sides[0][1][2]), text_of(sides[1][1][2])))
        md = ['# 해석실 블라인드 비교 — 어느 총평이 더 깊은가 (날짜·이름 가림)', '',
              '짝마다 가·나 중 하나를 고르고 까닭 한 줄. 기준: 까닭을 이어 설명했나 · 반대도 짚었나 · 다음에 확인할 것이 분명한가. 숫자 자리 {{…}}는 무시.', '']
        for i, ga, na in pairs:
            md += [f'## 짝 {i}', '', '**가**', '', ga, '', '**나**', '', na, '', '고른 것: ___  까닭: ___', '']
        open(os.path.join(EV, f'blind-{end}.md'), 'w', encoding='utf-8').write('\n'.join(md))
        json.dump(key, open(os.path.join(EV, f'blind-{end}.key.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'블라인드 짝 {len(pairs)}개: eval/blind-{end}.md (답 eval/blind-{end}.key.json — 고르기 전에 열지 않는다)')


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
