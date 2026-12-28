#!/usr/bin/env python3
"""기업 TOP100 첫 화면 둘째 시안: 그 회사를 보는 생각이 왜 달라졌나. python3 mk.py <top100 저장소> 를 돌리면 after.html이 나온다. 자료는 공개 저장소의 값 그대로."""
import json, sys, html
from collections import defaultdict
S = sys.argv[1]
HOT = ['ORCL', 'RY', 'AVGO', 'COST', 'MU']  # 11/24 뒤 실적을 보고 한 줄 판단이 달라진 곳. top100 저장소 기록에서 찾음
FROM = '2026-11-24'
rows = json.load(open(f'{S}/data/top100.json'))['rows']
SEC = {'Technology': '기술', 'Communication Services': '커뮤니케이션', 'Consumer Cyclical': '경기소비재', 'Healthcare': '헬스케어', 'Financial': '금융', 'Industrials': '산업재', 'Consumer Defensive': '필수소비재'}
SHORT = {'RY': 'RBC', 'BRK-A': '버크셔', 'JPM': 'JP모건', 'LLY': '일라이 릴리', 'GS': '골드만삭스', 'DELL': '델', 'JNJ': 'J&J', 'ADI': 'ADI', 'APH': '암페놀', 'MS': '모건스탠리', 'BAC': 'BofA', 'SCHW': '슈왑'}
L = json.load(open(f'{S}/data/radar_link.json'))['companies']
C = []
for r in rows:
    try: d = json.load(open(f"{S}/data/{r['t']}.json"))
    except OSError: d = {}
    ln = L.get(r['t']) or {}; k = 'on' if r['t'] in HOT else 'gr' if (ln.get('call') or '') > FROM else 'lo'
    C.append(dict(t=r['t'], n=SHORT.get(r['t'], d.get('ko') or r['n']), v=r['mc'], g=None, k=k, s=SEC.get(r['sec'], '에너지·소재 등')))
N = {k: sum(c['k'] == k for c in C) for k in ('on', 'gr', 'lo')}
print(len(C), N, [c['t'] for c in C if c['k'] == 'on'])

def sq(items, x, y, w, h):
    items = sorted(items, key=lambda i: -i['v']); tot = sum(i['v'] for i in items); k = w * h / tot; out = []
    while items:
        L = min(w, h); row = []; best = 1e9
        for i in items:
            a = [j['v'] * k for j in row + [i]]; s = sum(a); m = max(max(L * L * q / s / s, s * s / L / L / q) for q in a)
            if m > best: break
            best = m; row.append(i)
        s = sum(i['v'] for i in row) * k; th = s / L; p = 0
        for i in row:
            q = i['v'] * k / th
            out.append((i, x, y + p, th, q) if w >= h else (i, x + p, y, q, th)); p += q
        if w >= h: x += th; w -= th
        else: y += th; h -= th
        items = items[len(row):]
    return out
W, H = 1324, 262
G = defaultdict(list)
for c in C: G[c['s']].append(c)
m = ''
for g, x, y, w, h in sq([dict(s=s, v=sum(c['v'] for c in l), l=l) for s, l in G.items()], 0, 0, W, H):
    on = sum(c['k'] == 'on' for c in g['l'])
    m += f'<p class="g" style="left:{x:.1f}px;top:{y:.1f}px;width:{w-6:.1f}px">{g["s"]}{f" <b>{on}곳</b>" if on else ""}</p>'
    for c, a, b, e, f in sq(g['l'], x, y + 21, w - 6, h - 25):
        L = lambda s, z: sum(z if ord(q) > 255 else z * .6 for q in s)
        n = c['n'] if L(c['n'], 14) < e - 14 else c['t']
        t = ''
        if f > 20 and L(n, 12) < e - 8:
            z = 18 if e > 120 and f > 60 and L(n, 18) < e - 12 else 14 if L(n, 15) < e - 12 else 12
            t = f'<b style="font-size:{z}px">{html.escape(n)}</b>'
            if c['g'] is not None and f > z * 1.4 + 22 and c['k'] == 'on' and e > (54 if c["g"] >= 100 else 46): t += f'<span>+{c["g"]:.0f}%</span>'
        m += f'<i class="{c["k"]}" title="{c["t"]}" style="left:{a:.1f}px;top:{b:.1f}px;width:{max(e-2,1):.1f}px;height:{max(f-2,1):.1f}px">{t}</i>'

# 그때와 지금의 한 줄은 앱에 실린 제목 그대로. 숫자는 앱과 실적 레이더. 조건은 앱의 '앞으로 확인할 것'을 줄인 잠정 문장
ROWS = [
 ('더 조심', '오라클 <i>ORCL</i>', '12/14 실적', '11/25', 'AI 계약은 쌓였고, 돈이 시험대다', '석 달 동안 모자란 현금', 54, 244, '54억 달러', '244억 달러', '매출은 앞당겼고, 현금 적자는 더 깊어졌다', '3월 실적', '하반기 적자가 50억 달러 안팎으로 줄면 걱정을 던다.'),
 ('더 조심', '캐나다 왕립은행 <i>RY</i>', '12/3 실적', '11/26', '이익은 최고, 비싼 몸값이 시험대', '분기 자기자본이익률', 17.9, 16.9, '17.9%', '16.9%', '연간 최대 이익, 4분기는 자본시장이 발목', '2월 말 실적', '자본시장 이익이 돌아와 17%를 되찾으면 되돌린다.'),
 ('더 좋게', '브로드컴 <i>AVGO</i>', '12/9 실적', '11/24', 'AI 칩 매출은 세 배, 고객 의존은 더 깊어졌다', '회사가 본 내년 AI 매출', 1150, 1250, '1,150억 달러', '1,250억 달러', 'AI 칩 매출은 3.5배, 다음 분기 전망도 시장 예상을 넘었다', '3월 초 실적', '1분기 영업이익률이 66%에 못 미치면 되돌린다.'),
 ('더 좋게', '코스트코 <i>COST</i>', '12/10 실적', '11/24', '흔들림 없는 사업, 값은 이미 비싸다', '문 연 지 1년 넘은 매장의 매출 증가', 6.7, 7.7, '6.7%', '7.7%', '회원은 다시 늘었지만, 값은 여전히 비싸다', '1월 초 매출', '사재기가 끝나고 12월 매출이 꺾이면 되돌린다.'),
 ('엇갈림', '마이크론 <i>MU</i>', '12/17 실적', '11/24', '사상 최대 실적, 주가는 정점을 걱정', '올해 물량 가운데 미리 팔린 몫', 75, 80, '75% 넘게', '80%', '또 사상 최대, 수요 경고에 주가는 주춤', '1월 1일 가격', '고성능 메모리 값이 오르지 않으면 정점으로 본다.'),
]
rr = ''
for tag, n, ev, d0, a, lab, x, y, xs, ys, b, w, cond in ROWS:
    q = max(x, y)
    rr += f'''<li><div><em>{tag}</em><h4>{n}</h4></div><div class="then"><small>{d0}</small><p>{a}</p></div><div class="num"><small>{lab}</small><p><s><u style="width:{x/q*100:.1f}%"></u></s>{xs}</p><p class="n"><s><u style="width:{y/q*100:.1f}%"></u></s>{ys}</p></div><div class="now"><small>{ev}</small><p>{b}</p></div><div class="if"><small>{w}</small><p>{cond}</p></div></li>'''
page = f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>기업 TOP100 첫 화면 시안</title><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@900&display=swap"><style>
/* 색, 글자, 선은 새 브리프의 고정값(PR 593 base.css)과 같다 */
:root{{--bg:#f7f3ea;--ink:#14232e;--mute:#5f5a4f;--rule:#d8cfbd;--green:#1f5c4a;--sand:#b9ae97;--track:#ebe3d2;--serif:"Noto Serif KR",serif}}
*{{box-sizing:border-box;margin:0;padding:0;min-width:0}}body{{background:var(--bg);color:var(--ink);font:16px/1.55 "Pretendard Variable",Pretendard,sans-serif;word-break:keep-all;font-variant-numeric:tabular-nums}}
.top{{height:60px;border-bottom:3px solid var(--green);display:flex;align-items:center;gap:20px;padding:0 24px;font-size:14px;font-weight:700}}.top em{{font:900 22px var(--serif)}}.top .s{{margin-left:auto;border:1px solid var(--rule);background:#fff;border-radius:8px;padding:0 14px;line-height:42px;width:250px;color:var(--mute);font-weight:400}}.top .a{{line-height:44px;color:var(--green)}}
main{{width:1366px;padding:14px 24px 0}}h1{{font:900 40px/1.26 var(--serif);letter-spacing:-.03em}}.hd p{{font-size:18px;line-height:1.55;margin:2px 0 12px}}
ol{{list-style:none;border-top:3px solid var(--green)}}li{{display:grid;grid-template-columns:132px 230px 336px 290px 1fr;gap:0 26px;border-bottom:1px solid var(--rule);height:96px;align-items:center}}li.h{{height:30px;font-size:14px;font-weight:700;color:var(--green)}}li em{{font-style:normal;font-size:14px;font-weight:700}}h4 i{{font:500 14px/1 "Pretendard Variable";color:var(--mute)}}h4{{font-size:18px;line-height:1.35}}small{{font-size:14px;line-height:1.45;color:var(--mute);display:block}}li p{{font-size:16px;line-height:1.45}}.then p{{color:var(--mute)}}.now p,.then p{{text-wrap:balance}}.now p{{font:900 18px/1.4 var(--serif);letter-spacing:-.02em}}
.num p{{display:grid;grid-template-columns:1fr 92px;gap:10px;align-items:center;font-size:14px;line-height:22px;color:var(--mute)}}.num s{{display:block;text-decoration:none}}.num u{{display:block;height:16px;background:var(--sand)}}.num .n{{color:var(--green);font-weight:800}}.num .n u{{background:var(--green)}}
.bar{{display:flex;align-items:center;gap:22px;height:42px;font-size:14px;color:var(--mute)}}.bar a{{line-height:44px}}.bar a.x{{color:var(--ink);font-weight:700;box-shadow:inset 0 -3px var(--green)}}.lg{{margin-left:auto;display:flex;gap:16px}}.lg span::before{{content:"";display:inline-block;width:12px;height:12px;margin-right:6px;vertical-align:-1px;background:var(--c)}}.lg .h::before{{background:repeating-linear-gradient(135deg,#d8cfbd 0 2px,#f7f3ea 2px 5px)}}
.map{{position:relative;margin-top:6px;height:{H}px;width:{W}px}}.map i{{position:absolute;display:flex;flex-direction:column;align-items:center;justify-content:center;font-style:normal;overflow:hidden;line-height:1.3;white-space:nowrap}}.map i b{{font-weight:600}}.on{{background:var(--ink);color:#fff}}.on span{{font-size:14px}}.map .on b{{font-weight:800}}.gr{{background:var(--sand)}}.lo{{background:var(--track);color:var(--mute)}}.na{{background:repeating-linear-gradient(135deg,#e4dccb 0 2px,#f7f3ea 2px 6px);color:var(--mute)}}.g{{position:absolute;font-size:14px;line-height:20px;white-space:nowrap;color:var(--mute)}}.g b{{color:var(--ink)}}
.src{{font-size:12px;line-height:1.5;color:var(--mute);border-top:1px solid var(--rule);margin-top:6px;padding-top:4px}}
</style></head><body><header class="top"><span>가판대</span><em>기업 TOP100</em><span class="s">기업 이름이나 티커</span><span class="a">98곳 표로 보기</span></header><main>
<div class="hd"><h1>한 달 새 다섯 회사를 보는 생각이 달라졌다</h1><p>실적을 보고 오라클과 캐나다 왕립은행은 더 조심스럽게, 브로드컴과 코스트코는 더 좋게 보게 됐다. 마이크론은 엇갈린다. 사거나 팔라는 뜻은 아니다.</p></div>
<ol><li class="h"><span>회사</span><span>그때 생각</span><span>생각을 바꾼 숫자</span><span>지금 생각</span><span>다시 바꿀 조건 (잠정)</span></li>{rr}</ol>
<div class="bar"><a class="x">달라진 생각</a><a>오늘 주가</a><a>올해 주가</a><a>매출 성장</a><a>회사 전망</a><span class="lg"><span style="--c:var(--ink)">생각이 달라짐 {N['on']}곳</span><span style="--c:var(--sand)">실적이 나왔지만 그대로 {N['gr']}곳</span><span style="--c:var(--track)">새 실적 없음 {N['lo']}곳</span></span></div>
<div class="map">{m}</div>
<p class="src">11월 24일부터 12월 23일까지의 기록. 칸 넓이는 시가총액이고, 칸을 누르면 그 회사를 보는 생각의 기록이 열린다. 미국 증시에 상장된 큰 회사 98곳이고 외국 회사도 들어 있다.</p>
</main></body></html>'''
open('after.html', 'w').write(page)
