#!/usr/bin/env python3
"""네 무리를 규칙대로 세어 ai-tells/tells.json을 만든다. 세기.py <자료 폴더>  (폴더: gen/, decks/human/, decks/other/, blind-*)"""
import glob, json, math, os, sys, collections
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../../tools'); import ai_tells as AT
S = sys.argv[1]; OUT = H + '/../../ai-tells/'
def meas(f):
    try: return AT.measure(f)
    except Exception as e: print('못 읽음', f, repr(e)[:90]); return None
def fisher(a, n, b, m):
    k = a + b; return sum(math.comb(n, i) * math.comb(m, k - i) for i in range(a, min(n, k) + 1) if k - i <= m) / math.comb(n + m, k)
# 사람 가르기
key = json.load(open(S + '/blind-key.json')); R = [{j['n']: j for j in map(json.loads, open(f'{S}/blind-rate-{i}.jsonl'))} for i in (1, 2)]
L = {x['id']: x for x in json.load(open(S + '/decks/human/list.json'))}; kind = {}; agree = 0
side = lambda s: 'good' if s >= 4 else 'plain' if s <= 2 else 'mid'
with open(OUT + '사람-가르기.jsonl', 'w') as f:
    for n, i in sorted(key['key'].items()):
        a, b = (sum(r[n]['s']) for r in R); u, v = side(a), side(b); agree += (a >= 4) == (b >= 4)
        g = u if u == v and u != 'mid' else ({u, v} - {'mid'}).pop() if 'mid' in (u, v) and u != v else 'plain'
        kind[i] = g; f.write(json.dumps({'n': n, 'id': i, '자리1': R[0][n]['s'], '자리2': R[1][n]['s'], '무리': g}, ensure_ascii=False) + '\n')
raw = {}
for d in sorted(glob.glob(S + '/gen/*/deck.pptx')): raw[d.split('/')[-2]] = meas(d)
for i in kind: raw[f'h{i}'] = meas(f'{S}/decks/human/h{i}/deck.pptx')
O = {x['id']: x for x in json.load(open(S + '/decks/other/list.json'))}
for i, x in O.items():
    if not x.get('weak'): raw['o-' + i] = meas(x['path'])
raw = {k: v for k, v in raw.items() if v}
picd = [k for k, v in raw.items() if v['picture_deck']]
G = {'claude': [k for k in raw if k[:2] == 'c-'], 'human_good': [k for k in raw if k[0] == 'h' and k[1:].isdigit() and kind[int(k[1:])] == 'good'],
     'human_plain': [k for k in raw if k[0] == 'h' and k[1:].isdigit() and kind[int(k[1:])] == 'plain'], 'other_ai': [k for k in raw if k[:2] == 'o-'],
     'claude_family': [k for k in raw if k[:2] in ('s-', 'h-')], 'claude_skill': [k for k in raw if k[:2] == 'k-']}
G = {g: [k for k in v if k not in picd] for g, v in G.items()}
drawn = json.load(open(H + '/눈-그림.json')) if os.path.exists(H + '/눈-그림.json') else None
T = []
for t, (name, area, alt) in AT.T.items():
    n = {}; who = {}
    for g, v in G.items():
        q = [k for k in v if raw[k]['tells'][t]['hit'] is not None]
        w = [k for k in q if raw[k]['tells'][t]['hit'] and (t != 'shape-drawn' or drawn is None or drawn.get(k))]
        n[g] = [len(w), len(q)]; who[g] = w
    r = {g: a / b if b else 0 for g, (a, b) in n.items()}; top = len({k.split('-')[1] for k in who['claude']}); p = fisher(*n['claude'], *n['human_good'])
    T.append(dict(id=t, 이름=name, 갈래=area, 수=n, 비율={g: round(x, 2) for g, x in r.items()}, 주제수=top, p=round(p, 4), 대신=alt, 걸린벌=who, _r=r))
front = list(AT.T)[:24]
def bh(ts):
    ts = sorted(ts, key=lambda t: t['p']); m = 0
    for i, t in enumerate(ts, 1):
        if t['p'] <= .10 * i / len(ts): m = i
    return {t['id'] for t in ts[:m]}
ok = bh([t for t in T if t['id'] in front]) | bh([t for t in T if t['id'] not in front])
for t in T:
    r, n = t.pop('_r'), t['수']; c = r['claude'] >= .5 and t['주제수'] >= 4; hg = r['human_good']; why = ''
    gs = [g for g in ('claude', 'human_plain', 'human_good', 'other_ai') if n[g][1] >= 8]
    if min(n[g][1] for g in ('claude', 'human_plain', 'human_good')) < 8: j, why = '모른다', '벌 수가 모자람'
    elif hg >= .5: j = 'PPT가 원래 그렇다' if c and all(r[g] >= .5 for g in gs) else '둬도 된다'
    elif not c: j, why = '모른다', '클로드에 흔하지 않음'
    elif hg <= .2 and r['claude'] - hg >= .4: j, why = ('빼기', '') if t['id'] in ok else ('모른다', '차이가 우연일 수 있음')
    elif .2 < hg < .5 and r['claude'] - hg >= .3: j = '줄이기'
    else: j, why = '모른다', '차이가 작음'
    t['판정'] = j; t['까닭'] = why
    t['평범한사람도'] = j == '빼기' and r['human_plain'] >= .5
    t['클로드만'] = None if n['other_ai'][1] < 8 or not c else '클로드만' if r['other_ai'] <= .2 and r['claude'] - r['other_ai'] >= .4 else 'AI 모두' if r['other_ai'] >= .5 else '가르지 못함'
    f, s = n['claude_family'][0], n['claude_skill'][0]; t['계열'] = '클로드 계열이 함께' if f >= 3 else ''
    base = {k.split('-')[1] for k in t['걸린벌']['claude']} & {'회사소개', '신제품'}
    t['스킬'] = '스킬이 만든 버릇' if s >= 3 and not base else ''
    t['써도되는때'] = ''; t['견본'] = ''
json.dump(T, open(S + '/tells-raw.json', 'w'), ensure_ascii=False, indent=1); json.dump(raw, open(S + '/raw.json', 'w'), ensure_ascii=False)
print('무리', {g: len(v) for g, v in G.items()}, '그림 벌', picd, '두 자리 같음', f'{agree}/{len(key["key"])}')
for t in T: print(f"{t['id']:14}", *(f"{a}/{b}" for a, b in t['수'].values()), t['주제수'], t['p'], t['판정'], t['까닭'], t['클로드만'] or '', t['계열'], t['스킬'])
