#!/usr/bin/env python3
"""kick 1단계: 어닝콜 전문에서 '지난 콜과 달라진 것'만 뽑는다(12/30 석스님 "변화 하나로 여러 회사를 통합해서 … 그래서 어닝콜도 전문을 보는거고").

  signals.py pack  --ledger L --since 2026-11-30 --out DIR   # 회사마다 물음 글 하나(이번 콜 전문 + 지난 콜 전문)
  signals.py check --ledger L --ans DIR --out future/kick/signals.json   # 인용과 숫자를 원문과 맞추고 통과한 것만 모음
원문과 인용은 비공개 장부에만 둔다.
"""
import argparse, glob, json, os, re

SKIP = {'RY', 'TD'}   # 캐나다 은행(석스님은 미국 주식만)
STAGE = ['talk', 'trial', 'order', 'revenue', 'profit']
ASK = """너는 미국 기업의 어닝콜 전문을 읽고 '세상에서 실제로 달라지고 있는 것'을 찾아내는 분석가다. 회사 하나를 평가하는 일이 아니다. 나중에 다른 회사 콜에서 나온 신호와 엮어 어느 산업이 커지고 누가 덕을 보는지 찾을 재료를 뽑는 일이다.
아래에 이번 콜 전문이 있고, 있으면 지난 콜 전문도 있다. 파일을 만들거나 웹을 찾지 말고 JSON만 답해라.

신호가 되는 것: 행동이 달라진 것. 계약 기간과 방식, 값, 증설, 주문, 설계 채택, 모자란 부품, 감산, 고객이 돈 쓰는 방법, 새로 돈을 내기 시작한 고객. 지난 콜에 없던 말이거나 지난 콜보다 세지거나 약해진 것.
신호가 아닌 것: 회사 자랑, 이미 다 아는 실적 숫자, '기회가 크다'는 말만 있는 것.
본업이 아닌 곁가지 말, 분석가 물음에 짧게 답한 말, 회사가 겪는 불편(무엇이 모자라다, 비싸졌다, 늦어졌다)에 다른 산업의 단서가 많다. 끝까지 읽어라.

칸
- topic: 달라진 것의 이름, 한국어 16자 이하. 회사 이름이 아니라 세상의 변화로 쓴다(예: 메모리 부족, 광통신 장기 계약).
- what: 무엇이 어떻게 달라졌나. 한국어 한 문장, 80자 이하, 숫자를 넣는다.
- why: 왜 달라졌나, 회사가 말한 까닭. 한국어 50자 이하. 말하지 않았으면 ""
- money: 누구의 매출, 원가, 이익이 어떻게 바뀌나. 한국어 60자 이하
- real: 이미 일어났으면 true, 전망이나 계획이면 false
- way: 이 회사에 up | down | mix
- side: pay(돈을 내는 쪽) | get(돈을 받는 쪽) | hurt(그 변화 때문에 손해 보는 쪽)
- stage: talk(말, 계획) | trial(시험, 설계, 샘플) | order(계약, 주문) | revenue(매출이 남) | profit(이익이 늘어남)
- num: 가장 중요한 숫자를 원문 그대로(영어), 없으면 ""
- when: 언제 돈이 되나 또는 언제까지 이어지나. 회사가 말한 그대로, 없으면 ""
- was: 지난 콜에서는 어땠나, 한국어 60자 이하. 지난 콜이 없거나 거기 없으면 "처음 나옴" 또는 "지난 콜 자료 없음"
- quote: 근거 원문 그대로 이어진 한 곳, 영어 8~45낱말. 고치거나 줄이지 않는다.
- names: 이 말로 덕을 보거나 손해 볼 다른 회사나 산업. 콜에 나온 이름만. 없으면 []
신호는 6~10개, 다른 산업에 미치는 영향이 큰 차례. 나빠지는 것을 적어도 하나 넣는다.
- sales: 이번 분기 회사 전체 매출이 1년 전 같은 분기보다 몇 % 늘거나 줄었나. {"yoy":숫자,"quote":"그 숫자가 든 원문 6낱말 이상"}. 달러 기준과 환율을 뺀 기준이 둘 다 있으면 달러 기준. 사업부, 구독, 전망 숫자는 쓰지 않는다. 콜에 없으면 null
- unknown: 회사가 모른다거나 답하지 않은 것 0~3개. {"x":"무엇을 모른다고 했나 한국어 60자 이하","quote":"원문"}

답: {"t":"티커","signals":[{"topic":"","what":"","why":"","money":"","real":true,"way":"","side":"","stage":"","num":"","when":"","was":"","quote":"","names":[]}],"sales":null,"unknown":[{"x":"","quote":""}]}
"""


def jl(p):
    return json.load(open(p, encoding='utf-8'))


def body(d):
    s = d['sections']
    f = lambda R: '\n'.join(f"{r['speaker']}: {r['text']}" for r in R)
    return f(s.get('prepared') or []) + '\n[문답]\n' + f(s.get('qa') or [])


def calls(L):
    by = {}
    for p in sorted(glob.glob(os.path.join(L, 'digest/calls/20??-??-??-*.json'))):
        b = os.path.basename(p)[:-5]
        by.setdefault(b[11:], []).append((b[:10], p))
    return by


def pack(a):
    os.makedirs(a.out, exist_ok=True)
    n = 0
    for t, L in sorted(calls(a.ledger).items()):
        d, p = L[-1]
        if d < a.since or t in SKIP or (a.only and t not in a.only.split(',')):
            continue
        s = ASK + f"\n\n=== {t} 이번 콜 {d} ===\n" + body(jl(p))
        if len(L) > 1:
            s += f"\n\n=== {t} 지난 콜 {L[-2][0]} (비교용) ===\n" + body(jl(L[-2][1]))
        open(os.path.join(a.out, t + '.md'), 'w', encoding='utf-8').write(s)
        n += 1
        print(t, d, len(s) // 4)
    print('회사', n)


NORM = lambda s: re.sub(r'[^a-z0-9]+', ' ', s.lower()).strip()


def parse(s):
    i, j = s.find('{'), s.rfind('}')
    return json.loads(s[i:j + 1])


def check(a):
    by, out, bad = calls(a.ledger), [], []
    for p in sorted(glob.glob(os.path.join(a.ans, '*.json')) + glob.glob(os.path.join(a.ans, '*.md'))):
        t = os.path.basename(p).split('.')[0]
        d, cp = by[t][-1]
        raw = NORM(body(jl(cp)))
        try:
            r = parse(open(p, encoding='utf-8').read())
        except ValueError as e:
            bad.append([t, 'JSON 아님', str(e)]); continue
        keep = []
        for g in r.get('signals', []):
            why = None
            if NORM(g.get('quote', '')) not in raw or len(g.get('quote', '').split()) < 6:
                why = '인용이 원문에 없음'
            elif g.get('num') and NORM(g['num']) not in raw:
                why = '숫자가 원문에 없음'
            elif g.get('stage') not in STAGE:
                why = '단계 이름이 틀림'
            if why:
                bad.append([t, why, g.get('topic'), g.get('num'), g.get('quote', '')[:80]])
            else:
                g['id'] = f'{t}{len(keep) + 1}'
                keep.append(g)
        unk = [u for u in r.get('unknown', []) if NORM(u.get('quote', '')) in raw]
        S = r.get('sales') or {}
        try:   # 회사 전체 매출 증가율: 원문에 있는 인용이고 그 안에 그 숫자가 있을 때만
            ok = NORM(S['quote']) in raw and len(S['quote'].split()) >= 5 and f"{abs(float(S['yoy'])):g}" in S['quote']
        except (KeyError, TypeError, ValueError):
            ok = False
        out.append({'t': t, 'date': d, 'signals': keep, 'unknown': unk, 'sales': {'date': d, 'yoy': float(S['yoy']), 'quote': S['quote']} if ok else None})
    json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('회사', len(out), '신호', sum(len(x['signals']) for x in out), '버림', len(bad))
    for b in bad:
        print(' ', b)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['pack', 'check'])
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--since', default='')
    ap.add_argument('--only', default='')
    ap.add_argument('--ans', default='')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    globals()[a.cmd](a)
