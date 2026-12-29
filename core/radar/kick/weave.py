#!/usr/bin/env python3
"""kick 2단계: 회사마다 뽑은 신호를 '같은 거래'끼리 엮어 변화로 만들고, 다른 회사 콜로 검증하고, 새로 볼 회사를 예측한다.
(12/30 08:29 석스님 "peer 그룹이 연동되거나 여기 납품하는 업체와도 연동되거나 … 검증할 수도 있고, … 이런 기업들을 새롭게 봐야 한다는 예측을 할수도 있고")

  weave.py group --signals S --out ask1.md            # 물음 1: 신호를 변화로 묶고, 다른 콜에서 찾을 영어 말을 고른다
  weave.py scan  --ledger L --signals S --groups G --out scan.json --cards DIR   # 코드가 모든 콜에서 그 말을 세고 토막을 모아 변화마다 물음 2를 만든다
  weave.py check --ledger L --ans DIR --scan scan.json --signals S --out changes.json   # 근거 번호, 숫자, 인용을 맞춘다
"""
import argparse, glob, json, os, re, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shape as SH
from signals import NORM, body, calls, jl, parse

ASK1 = """아래는 최근 한 달에 실적을 발표한 미국 기업들의 어닝콜 전문에서 뽑은 '지난 콜과 달라진 것' 목록이다(id는 신호 번호). 이것을 묶어 세상에서 일어나는 변화를 찾아라. 파일이나 웹은 쓰지 말고 JSON만 답해라.
- 같은 낱말이 아니라 같은 돈의 흐름끼리 묶는다. 한쪽이 내는 돈이 다른 쪽의 주문이 되고, 한쪽의 부족이 다른 쪽의 비용이 되는 짝을 찾는다.
- 서로 다른 회사 둘 이상에서 나온 신호만 묶는다. 서로 다른 산업이 이어질수록 좋다. 회사 하나뿐이지만 돈이 움직인 중요한 것은 solo에 둔다.
- 'AI 투자가 늘어난다'처럼 누구나 아는 것은 변화가 아니다. 그 안에서 새로 막힌 곳, 새로 돈을 내는 사람, 값이 바뀌는 곳으로 좁힌다.
- 그럴듯해도 이어지는 근거가 신호에 없으면 묶지 않는다. 설득력 있는 것만 4~8개. 나빠지는 쪽 이야기가 적어도 하나 있어야 한다.
칸: id(영어 짧은 이름), title(무엇이 어떻게 달라졌나 한국어 26자 이하), chain(돈이 흐르는 차례 한국어 한 문장 90자 이하), ids(신호 번호), against(이 묶음에 어긋나는 신호 번호), terms(다른 회사 콜에서 같은 변화를 찾을 영어 말 4~8개. 두세 낱말로 뚜렷하게. 너무 흔한 말 금지), next(이 변화를 확인하려면 콜을 봐야 할 회사 티커, 목록에 없는 미국 상장사도 됨)
답: {"changes":[{"id":"","title":"","chain":"","ids":[],"against":[],"terms":[],"next":[]}],"solo":[{"id":"신호 번호","why":"한국어 50자"}]}
"""
ASK2 = """너는 여러 회사의 어닝콜을 맞대어 보고 '무엇이 달라지고 있고, 누가 덕을 보며, 다음에 무엇을 봐야 하나'를 판단하는 미국 주식 분석가다. 아래에는 변화 하나와 그 근거가 있다. 티커로 시작하는 번호(예: MU3)는 최근 한 달 콜에서 뽑은 신호, X로 시작하는 번호는 다른 회사나 지난 분기 콜에서 코드가 찾은 원문 토막이다. 파일이나 웹은 쓰지 말고 JSON만 답해라.
'회사 숫자' 줄은 코드가 SEC 숫자로 셈한 것이다. 말과 숫자를 함께 보고 입체적으로 판단한다: 얼마나 늘거나 줄었나(크기), 그 회사 매출과 이익에서 얼마나 차지하나(의미), 성장이 느려지는지, 감소로 꺾였는지, 증가로 돌아섰는지, 감소폭이 줄어드는지(방향). 작은 사업이 두 배가 된 것과 큰 사업이 5% 는 것을 구별한다. 작년 숫자나 인수 때문에 생긴 착시는 가려서 적는다.
지킬 것: 근거 번호가 없는 주장은 쓰지 않는다. 설계 채택, 시험, 계약, 매출을 섞지 않는다. 같은 고객의 같은 주문을 두 번 세지 않는다. 숫자는 근거에 적힌 것만. 처음 보는 사람이 알아듣는 쉬운 한국어 한다체. 어려운 말은 풀어 쓴다. '까닭'은 '이유'로, 가격은 '값'이 아니라 '가격'으로, 비중은 '몫'이 아니라 '비중'으로 쓴다. 가운뎃점과 줄표를 쓰지 않는다. 주가 예상이나 사라 팔라는 말은 쓰지 않는다.
칸
- title: 무엇이 어떻게 달라졌나 28자 이하
- so: 그래서 투자자가 달리 봐야 할 것 한 문장 70자 이하
- before / now: 앞서는 어땠고 지금은 어떤가, 숫자를 넣어 각 45자 이하. 회사 이름을 대고 그 회사가 한 말로 쓴다. '몇 곳이 이 말을 했다'는 세기는 쓰지 않는다
- stage: clue(한 곳) | cross(서로 다른 두 곳 이상) | spread(다른 산업까지) | result(매출이나 이익에 찍힘)
- links: 검증. 3~6개. {"a":"티커(말한 쪽)","b":"티커(맞춰 본 쪽)","rel":"고객|납품|경쟁|피해","x":"두 회사 말이 어떻게 맞물리거나 어긋나나 60자 이하","fit":"맞음|어긋남|아직 모름","ev":["근거 번호"]}
- win: 덕을 보는 회사 1~4개, 큰 차례. {"t":"티커","name":"한글 이름","why":"왜, 숫자와 함께 60자 이하","when":"언제 돈이 되나 20자 이하","amt":"이 변화에서 오는 금액, 근거에 적힌 그대로(예: $1.2 billion), 없으면 빈칸","per":"분기|연|합계(여러 해 계약이나 주문 잔고)|빈칸","of":"매출|주문|비용|빈칸","share":"그 회사에서 차지하는 몫을 회사가 말했으면 그대로, 없으면 빈칸","acq":"인수로 늘어난 몫이 섞였으면 한마디, 없으면 빈칸","ev":["번호"]}
- lose: 손해 보는 회사나 산업 0~3개. {"t":"티커 또는 빈칸","name":"","why":"60자 이하","amt":"","per":"","of":"","share":"","ev":[]}
- fresh: 예측. 이 변화가 맞다면 새로 봐야 할 미국 상장사 1~3개. 근거에 나오지 않아도 되지만 왜 이어지는지 분명해야 한다. {"t":"티커","name":"","why":"어디에 이어지나 60자 이하","sure":"확인|추정"}
- turn: 숫자가 꺾이는 자리 1~3개. {"t":"티커","x":"매출이나 이익의 방향이 어떻게 바뀌었고 이 변화와 어떻게 이어지나 60자 이하"}. '회사 숫자' 줄에 있는 것만
- against: 반대로 볼 이유, 가장 센 것 한 문장 80자 이하
- test: 나중에 맞았는지 재는 물음 1~2개. {"t":"티커","what":"어떤 숫자","by":"YYYY-MM(그 회사의 다음 발표 달)","right":"이러면 맞다 35자 이하","wrong":"이러면 틀렸다 35자 이하"}
- score: 이 변화를 실을 만한가 0~10. 새로움, 근거의 세기, 투자에 주는 쓸모를 함께 본다. 억지로 엮였으면 4 아래.
답은 JSON 하나.
"""


def slim(g):
    k = ('id', 'topic', 'what', 'why', 'money', 'real', 'way', 'side', 'stage', 'num', 'when', 'was', 'names')
    return {x: g.get(x) for x in k if g.get(x) not in (None, '', [])}


def group(a):
    L = []
    for c in jl(a.signals):
        L.append(f"[{c['t']} {c['date']}]")
        L += [json.dumps(slim(g), ensure_ascii=False) for g in c['signals']]
        L += [f"  모른다고 한 것: {u['x']}" for u in c.get('unknown', [])]
    open(a.out, 'w', encoding='utf-8').write(ASK1 + '\n' + '\n'.join(L))


def quarter(d):
    y, m = int(d[:4]), int(d[5:7])
    return f"{y}-{(m - 1) // 3 + 1}"


def scan(a):
    by, S = calls(a.ledger), {g['id']: (c, g) for c in jl(a.signals) for g in c['signals']}
    G = jl(a.groups) if a.groups.endswith('.json') else parse(open(a.groups, encoding='utf-8').read())
    texts = [(t, d, [(r['speaker'], s) for sec in ('prepared', 'qa') for r in (jl(p)['sections'].get(sec) or []) for s in re.split(r'(?<=[.?!])\s+', r['text'])])
             for t, L in by.items() for d, p in L if d >= '2026-01-01']
    os.makedirs(a.cards, exist_ok=True)
    H = SH.load(a.ledger)
    out = []
    for ch in G['changes']:
        rx = re.compile('|'.join(re.escape(x).replace(r'\ ', r'[\s-]+') for x in ch['terms']), re.I)
        q, base, hit = defaultdict(set), defaultdict(set), []
        for t, d, sent in texts:
            base[quarter(d)].add(t)
            idx = [i for i, (_, s) in enumerate(sent) if rx.search(s)]
            if idx:
                q[quarter(d)].add(t)
                hit.append((d, t, len(idx), ' '.join(s for _, s in sent[max(0, idx[0] - 1):idx[0] + 2])[:600],
                            ' '.join(s for _, s in sent[max(0, idx[-1] - 1):idx[-1] + 2])[:600] if len(idx) > 1 else ''))
        mine = {S[i][0]['t'] for i in ch['ids'] if i in S}
        want = set(ch.get('next', []))
        latest = {t: L[-1][0] for t, L in by.items()}
        now = [h for h in hit if latest[h[1]] == h[0] and h[1] not in mine]
        now.sort(key=lambda h: (h[1] in want, h[2]), reverse=True)
        first = sorted(hit)[:2]
        X = {}
        for h in now[:12] + first:
            for s in h[3:]:
                if s and s not in [v['q'] for v in X.values()]:
                    X[f'X{len(X) + 1}'] = {'t': h[1], 'd': h[0], 'q': s}
        spread = {k: [len(q[k]), len(base[k])] for k in sorted(base)}
        rec = {**ch, 'spread': spread, 'first': first[0][:2] if first else None, 'X': X}
        out.append(rec)
        L = [ASK2, f"변화: {ch['title']}\n돈의 흐름(처음 짐작): {ch['chain']}", '분기마다 이 말을 한 회사 수와 콜을 가진 회사 수: ' + json.dumps(spread)]
        for i in ch['ids'] + ch.get('against', []):
            if i in S:
                c, g = S[i]
                L.append(f"{i} [{c['t']} {c['date']}]{' (어긋남)' if i in ch.get('against', []) else ''} " + json.dumps(slim(g), ensure_ascii=False) + ' 원문: ' + g['quote'])
        L += [f"{k} [{v['t']} {v['d']}] {v['q']}" for k, v in X.items()]
        who = sorted(mine | {v['t'] for v in X.values()} | want)
        L.append('회사 숫자\n' + '\n'.join(f'{t}: {SH.words(H.get(t))}' for t in who))
        open(os.path.join(a.cards, ch['id'] + '.md'), 'w', encoding='utf-8').write('\n\n'.join(L))
        print(ch['id'], ch['title'], spread, 'X', len(X))
    json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


UNIT = {'trillion': 1e12, 'billion': 1e9, 'million': 1e6, 'b': 1e9, 'm': 1e6}


def usd(s):
    m = re.search(r'\$\s?([\d,.]*\d)\s*(trillion|billion|million|b|m)\b', str(s or ''), re.I)
    return float(m[1].replace(',', '')) * UNIT[m[2].lower()] if m else None


def weigh(x, H):
    """크기와 의미: 말한 금액이 그 회사 매출에서 차지하는 몫을 코드가 셈한다"""
    h, v = H.get(x.get('t')), usd(x.get('amt'))
    if not h or not v or x.get('per') not in ('분기', '연', '합계'):
        return
    base = h['q_rev'] if x['per'] == '분기' else h['y_rev']
    if base:
        r = v / base
        x['pct'] = round(r * 100, 1)
        x['mean'] = (f"최근 네 분기 매출의 {r:.1f}배" if r >= 1 else f"최근 네 분기 매출의 {r * 100:.0f}%") if x['per'] != '분기' else f"분기 매출의 {r * 100:.0f}%"


def check(a):
    H = SH.load(a.ledger)
    S = {g['id']: (c, g) for c in jl(a.signals) for g in c['signals']}
    out = []
    for r in jl(a.scan):
        p = os.path.join(a.ans, r['id'] + '.json')
        if not os.path.exists(p):
            print('답 없음', r['id']); continue
        c = parse(open(p, encoding='utf-8').read())
        ids = set(r['ids']) | set(r.get('against', [])) | set(r['X'])
        src = NORM(' '.join([json.dumps(S[i][1], ensure_ascii=False) for i in ids if i in S] + [v['q'] for v in r['X'].values()]))
        n0 = len(c['links']) + len(c['win']) + len(c.get('lose', []))
        for k in ('links', 'win', 'lose'):
            c[k] = [x for x in c.get(k, []) if x.get('ev') and set(x['ev']) <= ids]
        for x in c['win'] + c['lose']:
            if x.get('amt') and NORM(x['amt']) not in src:
                x['amt'] = ''
            weigh(x, H)
            x['shape'] = {k: (H.get(x.get('t')) or {}).get(k) for k in ('end', 'rev', 'op', 'margin')} if H.get(x.get('t')) else None
        nums = set(re.findall(r'\d[\d,.]*\d|\d', json.dumps([c['before'], c['now'], c['links'], [x['why'] for x in c['win'] + c['lose']]], ensure_ascii=False)))
        odd = [n for n in nums if NORM(n) not in src and len(n) > 1]
        out.append({**c, 'id': r['id'], 'spread': r['spread'], 'first': r['first'], 'ids': r['ids'], 'odd': odd})
        print(r['id'], c['score'], c['title'], '근거 없는 줄 뺌', n0 - len(c['links']) - len(c['win']) - len(c['lose']), '원문에 없는 숫자', odd)
    out.sort(key=lambda x: -x['score'])
    json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['group', 'scan', 'check'])
    for k in ('ledger', 'signals', 'groups', 'cards', 'ans', 'scan', 'out'):
        ap.add_argument('--' + k)
    a = ap.parse_args()
    globals()[a.cmd](a)
