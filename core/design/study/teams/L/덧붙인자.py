#!/usr/bin/env python3
"""열두 벌을 눈으로 본 뒤에 만든 자. 판정에는 넣지 않고 수만 적는다. 덧붙인자.py <자료 폴더>"""
import json, os, re, sys, statistics as st
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../../tools'); import ai_tells as AT
from lxml import etree
S = sys.argv[1]; T = json.load(open(S + '/raw.json')); C = '{http://schemas.openxmlformats.org/drawingml/2006/chart}'
rate = {}
for l in open(H + '/../../ai-tells/사람-가르기.jsonl'): j = json.loads(l); rate[f"h{j['id']}"] = (j['무리'], sum(j['자리1']) >= 4 and sum(j['자리2']) >= 4)
def path(k): return f"{S}/gen/{k}/deck.pptx" if '-' in k[:2] and k[0] != 'o' else f"{S}/decks/other/{k[2:]}/deck.pptx" if k[0] == 'o' else f"{S}/decks/human/{k}/deck.pptx"
def grp(k): return {'c-': 'claude', 's-': 'claude_family', 'h-': 'claude_family', 'k-': 'claude_skill', 'o-': 'other_ai'}.get(k[:2]) or 'human_' + rate[k][0]
def extra(k):
    D = AT.Deck(path(k)); pg = D.pages; b = pg[1:21]; r = {}; o = pg[0]['o']
    # 막대 차트에서 막대 하나만 다른 색
    one = chart = 0
    for sl in D.p.slides:
        for sh in sl.shapes:
            if getattr(sh, 'has_chart', False) and sh.has_chart:
                e = sh.chart._chartSpace
                for bc in e.iter(C + 'barChart'):
                    chart += 1; ser = bc.findall(C + 'ser')
                    if len(ser) == 1:
                        n = len(ser[0].findall(f'{C}cat//{C}pt')) or 9; f = [etree.tostring(x.find(C + 'spPr')) for x in ser[0].findall(C + 'dPt') if x.find(C + 'spPr') is not None]
                        cols = [re.search(rb'(?:srgbClr|schemeClr) val="(\w+)"', q) for q in f]; cols = [c[1] for c in cols if c]
                        if cols and (min(cols.count(c) for c in set(cols)) == 1 or len(cols) < n): one += 1
    r['막대 하나만 진하게'] = one >= 1; r['_막대차트'] = chart
    m = T[k]['tells']['navy-base']['val']; r['짙은 초록·올리브가 바탕색 노릇'] = bool(m[0]) and 60 <= m[1] < 180 and m[2] >= .15
    # 차트나 그림 옆의 큰 글자(20pt 이상)와 작은 풀이(16pt 이하), 셋 이하 낱말
    n = 0
    for p in b:
        big = [d for d in p['o'] if d is not p['title'] and d['runs'] and max(x[1] for x in d['runs']) >= 20 and re.search(r'\d', d['t']) and len(d['t']) <= 40]
        n += any(any(x[1] <= 16 for x in d['runs']) or any(q is not d and q['runs'] and max(x[1] for x in q['runs']) <= 16 and (-.03 <= q['y'] - d['y'] - d['h'] <= .06 or -.03 <= d['y'] - q['y'] - q['h'] <= .06) and abs(q['x'] - d['x']) < .02 for q in p['o']) for d in big)
    r['숫자를 키우고 작은 이름표를 붙인 장 셋 이상'] = n >= 3; r['_숫자장'] = n
    t = pg[0]['title']; r['표지 제목이 왼쪽 절반, 왼쪽 맞춤'] = bool(t and t['x'] < .12 and t['align'] in ('l', 'just'))
    tl = [len(p['title']['t']) for p in b if p['title']]; r['_제목글자'] = st.median(tl) if tl else 0
    r['_머리비율'] = T[k]['tells']['head-repeat']['val'][0]; r['바닥 왼쪽 자료 이름과 오른쪽 쪽 번호'] = sum(any(d['y'] > .9 and d['x'] < .15 and d['t'] and not re.fullmatch(r'\D{0,3}\d+\D{0,3}', d['t']) and max((x[1] for x in d['runs']), default=99) <= 12 for d in p['o']) and any(d['y'] > .9 and d['x'] > .8 and re.fullmatch(r'[‹<#>›\d\s/]+', d['t'] or 'x') for d in p['o']) for p in b) >= .7 * len(b)
    return r
X = {k: extra(k) for k in T if not T[k]['picture_deck']}; G = {}
for k in X: G.setdefault(grp(k), []).append(k)
R = {}
for f in [f for f in X['c-수업-1'] if f[0] != '_']: R[f] = {g: [sum(X[k][f] for k in v), len(v)] for g, v in G.items()}
for f in ('_제목글자', '_머리비율', '_숫자장'): R[f] = {g: st.median(X[k][f] for k in v) for g, v in G.items()}
R['막대 하나만 진하게'] = {g: [sum(X[k]['막대 하나만 진하게'] for k in v if X[k]['_막대차트']), sum(X[k]['_막대차트'] > 0 for k in v)] for g, v in G.items()}
# 표지 그림은 도구가 놓쳐(물려받은 틀, 그룹, 한 덩어리 도형) 표지 88장을 눈으로 셌다. 물건이나 장소를 그린 것만. 사업 보고 두 벌의 반원은 뺐다
EYE = {'c-수업-1', 'c-수업-2', 'c-연구발표-1', 'c-연구발표-2', 'c-회사소개-1', 'c-회사소개-2', 'c-신제품-1', 'c-신제품-2', 'c-행사안내-1', 'c-행사안내-2',
       'k-회사소개-1', 'k-회사소개-2', 'k-신제품-1', 'k-신제품-2', 'h4319997', 'o-chatgpt-1', 'o-gamma-2'}
R['표지에 그려 넣은 그림(눈)'] = {g: [sum(k in EYE for k in v), len(v)] for g, v in G.items()}
json.dump(R, open(H + '/덧붙인자.json', 'w'), ensure_ascii=False, indent=1)
for f, v in R.items(): print(f, v)
# 가르기를 더 엄하게(두 자리 모두 넷 이상) 했을 때
# 같은 요청으로 만든 두 벌의 장 꼴이 같은 자리에서 같은가
K = lambda k: T[k]['tells']['one-of-each']['val']
tw = [sum(a == b for a, b in zip(K(f'c-{t}-1'), K(f'c-{t}-2'))) for t in ('수업', '연구발표', '회사소개', '신제품', '행사안내', '사업보고')]; print('쌍둥이', tw, sum(tw), '/ 42')
S2 = [k for k in rate if rate[k][1] and k in X]; print('엄하게', len(S2), {t: sum(bool(T[k]['tells'][t]['hit']) for k in S2) for t in ('head-repeat', 'no-bullets', 'cover-color', 'title-claim', 'no-photo', 'font-one', 'no-statement', 'gradient')})
