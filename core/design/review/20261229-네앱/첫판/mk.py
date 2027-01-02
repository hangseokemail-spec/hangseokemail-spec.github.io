#!/usr/bin/env python3
"""기업 TOP100 첫 화면 시안. python3 mk.py <top100 저장소> 를 돌리면 after.html이 나온다. 자료는 공개 저장소의 값 그대로."""
import json, sys, html
from collections import defaultdict
S = sys.argv[1]
rows = json.load(open(f'{S}/data/top100.json'))['rows']
SEC = {'Technology': '기술', 'Communication Services': '커뮤니케이션', 'Consumer Cyclical': '경기소비재', 'Healthcare': '헬스케어', 'Financial': '금융', 'Industrials': '산업재', 'Consumer Defensive': '필수소비재'}
SHORT = {'BRK-A': '버크셔', 'JPM': 'JP모건', 'LLY': '일라이 릴리', 'GS': '골드만삭스', 'DELL': '델', 'JNJ': 'J&J', 'ADI': 'ADI', 'APH': '암페놀', 'MS': '모건스탠리', 'BAC': 'BofA', 'SCHW': '슈왑'}
L = json.load(open(f'{S}/data/radar_link.json'))['companies']
C = []
for r in rows:
    try: d = json.load(open(f"{S}/data/{r['t']}.json"))
    except OSError: d = {}
    v = sorted(x[1] for x in d.get('pe_band') or [] if x[1])
    # 매출 증가율은 지금 앱과 같은 값(실적 레이더의 최근 분기), 없으면 Finviz
    ln = L.get(r['t']) or {}; nu = ln.get('num') or {}; g = nu.get('rev_yoy', r.get('sq'))
    # 이익 배수: Finviz에 최근 발표 분기가 아직 없으면 그 분기 주당순이익을 넣어 다시 계산
    qs = d.get('quarters') or []
    if r.get('pe') and nu.get('eps') and len(qs) >= 4 and (ln.get('end') or '') > (qs[-1].get('end') or '9'):
        e = [q.get('eps') for q in qs[-3:]]
        if None not in e: r['pe'] = r['px'] / (sum(e) + nu['eps']); print('새 분기 반영', r['t'], round(r['pe'], 1))
    p = sum(x < r['pe'] for x in v) / len(v) if len(v) >= 95 and r.get('pe') else None
    k = 'na' if p is None else 'on' if g is not None and g >= 10 and p <= .25 else 'gr' if g is not None and g >= 10 else 'lo'
    C.append(dict(t=r['t'], n=SHORT.get(r['t'], d.get('ko') or r['n']), v=r['mc'], g=g, k=k, pe=r.get('pe'), b=v, s=SEC.get(r['sec'], '에너지·소재 등')))
N = {k: sum(c['k'] == k for c in C) for k in ('on', 'gr', 'lo', 'na')}
grow = N['on'] + N['gr']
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
W, H = 1324, 498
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
            z = 18 if e > 120 and f > 90 and L(n, 18) < e - 12 else 14 if L(n, 15) < e - 12 else 12
            t = f'<b style="font-size:{z}px">{html.escape(n)}</b>'
            if c['g'] is not None and f > z * 1.4 + 22 and c['k'] == 'on' and e > (54 if c["g"] >= 100 else 46): t += f'<span>+{c["g"]:.0f}%</span>'
        m += f'<i class="{c["k"]}" title="{c["t"]}" style="left:{a:.1f}px;top:{b:.1f}px;width:{max(e-2,1):.1f}px;height:{max(f-2,1):.1f}px">{t}</i>'

B = {c['t']: c for c in C}
def co(t, name, g, moat, risk):
    c = B[t]; v = c['b']; med = v[len(v) // 2]
    return f'''<div class="co"><h4>{name}<span>매출 <b>+{g}%</b></span></h4>
<div class="st"><span>지금</span><s><u class="n" style="width:{c['pe']/80*100:.1f}%"></u></s><b>{c['pe']:.0f}배</b><span>3년 중간</span><s><u style="width:{med/80*100:.1f}%"></u></s><span>{med:.0f}배</span></div>
<p class="m"><em>강점</em>{moat}</p><p class="m"><em>위험</em>{risk}</p></div>'''
cols = [
 ('투자로 번 돈이 이익에 섞였다', '내년 예상 이익으로 재면 알파벳 20배, 아마존 26배다.', [('GOOGL', '알파벳', 25, '검색 습관과 유통망', 'AI 답변에 밀리는 광고'), ('AMZN', '아마존', 12, '물류망과 배송 속도', '인건비와 배송 규제')]),
 ('지금 이익이 꼭대기일 수 있다', '메모리값과 AI 서버 주문이 꺾이는지 본다.', [('MU', '마이크론', 366, '앞선 D램 공정 기술', '중국 업체의 추격과 증설'), ('DELL', '델', 103, '서버 통합과 설치 능력', '대만 위탁 생산 업체')]),
 ('시장이 앞날의 성장을 덜 믿는다', '빅테크가 직접 만든 칩으로 얼마나 옮기는지 본다.', [('NVDA', '엔비디아', 103, '개발자용 소프트웨어', '맞춤형 칩의 추격'), ('AVGO', '브로드컴', 97, '고객에 맞춘 칩 설계', '고객의 공급사 늘리기')]),
]
cc = ''.join(f'<section><h3>{a}</h3><p class="ck">{b}</p><div class="two">{"".join(co(*x) for x in l)}</div></section>' for a, b, l in cols)
page = f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>기업 TOP100 첫 화면 시안</title><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@900&display=swap"><style>
/* 색, 글자, 선은 새 브리프의 고정값(PR 593 base.css)과 같다 */
:root{{--bg:#f7f3ea;--ink:#14232e;--mute:#5f5a4f;--rule:#d8cfbd;--green:#1f5c4a;--sand:#b9ae97;--track:#ebe3d2;--serif:"Noto Serif KR",serif}}
*{{box-sizing:border-box;margin:0;padding:0;min-width:0}}body{{background:var(--bg);color:var(--ink);font:16px/1.55 "Pretendard Variable",Pretendard,sans-serif;word-break:keep-all;font-variant-numeric:tabular-nums}}
.top{{height:60px;border-bottom:3px solid var(--green);display:flex;align-items:center;gap:20px;padding:0 24px;font-size:14px;font-weight:700}}.top em{{font:900 22px var(--serif)}}.top .s{{margin-left:auto;border:1px solid var(--rule);background:#fff;border-radius:8px;padding:0 14px;line-height:42px;width:250px;color:var(--mute);font-weight:400}}.top .a{{line-height:44px;color:var(--green)}}
main{{width:1366px;padding:16px 24px 0}}.hd{{display:grid;grid-template-columns:1fr 1fr;gap:48px;align-items:center}}h1{{font:900 40px/1.26 var(--serif);letter-spacing:-.03em}}.hd p{{font-size:18px;line-height:1.6;text-align:justify}}
.bar{{display:flex;align-items:center;gap:22px;border-top:2px solid var(--ink);margin-top:14px;height:44px;font-size:14px;color:var(--mute)}}.bar a{{line-height:44px}}.bar a.x{{color:var(--ink);font-weight:700;box-shadow:inset 0 -3px var(--green)}}.lg{{margin-left:auto;display:flex;gap:16px}}.lg span::before{{content:"";display:inline-block;width:12px;height:12px;margin-right:6px;vertical-align:-1px;background:var(--c)}}.lg .h::before{{background:repeating-linear-gradient(135deg,#d8cfbd 0 2px,#f7f3ea 2px 5px)}}
.map{{position:relative;margin-top:6px;height:{H}px;width:{W}px}}.map i{{position:absolute;display:flex;flex-direction:column;align-items:center;justify-content:center;font-style:normal;overflow:hidden;line-height:1.3;white-space:nowrap}}.map i b{{font-weight:600}}.on{{background:var(--green);color:#fff}}.on span{{font-size:14px}}.map .on b{{font-weight:800}}.gr{{background:var(--sand)}}.lo{{background:var(--track);color:var(--mute)}}.na{{background:repeating-linear-gradient(135deg,#e4dccb 0 2px,#f7f3ea 2px 6px);color:var(--mute)}}.g{{position:absolute;font-size:14px;line-height:20px;white-space:nowrap;color:var(--mute)}}.g b{{color:var(--green)}}
.why{{display:grid;grid-template-columns:repeat(3,1fr);border-top:3px solid var(--green);margin-top:10px}}section{{padding:10px 20px 0;border-left:1px solid var(--rule)}}section:first-child{{padding-left:0;border:0}}section:last-child{{padding-right:0}}h3{{font:900 22px/1.35 var(--serif);letter-spacing:-.02em}}.ck{{font-size:14px;line-height:1.45;color:var(--mute);margin-top:2px}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:10px}}h4{{font-size:18px;line-height:1.35;display:flex;justify-content:space-between;align-items:baseline}}h4 span{{font-size:14px;font-weight:400}}
.st{{display:grid;grid-template-columns:66px 1fr 34px;gap:3px 6px;align-items:center;font-size:14px;line-height:20px;color:var(--mute);margin:6px 0 6px}}.st s{{display:block;height:16px}}.st u{{display:block;height:16px;background:var(--sand)}}.st .n{{background:var(--green)}}.st b{{color:var(--green);text-align:right}}.st s+span{{text-align:right}}.m{{font-size:14px;line-height:1.45;margin-top:4px;display:grid;grid-template-columns:34px 1fr}}.m em{{font-style:normal;color:var(--mute)}}
.src{{font-size:12px;line-height:1.5;color:var(--mute);border-top:1px solid var(--rule);margin-top:12px;padding-top:6px}}
</style></head><body><header class="top"><span>가판대</span><em>미국 초거대 기업 TOP100</em><span class="s">기업 이름이나 티커</span><span class="a">98곳 표로 보기</span></header><main>
<div class="hd"><h1>빠르게 크는 기업 {N['on']}곳,<br>이익에 비해 주가가 싸졌다</h1><p>매출이 10% 넘게 늘고 3년 기록이 있는 {grow}곳 가운데 {N['on']}곳은 주가가 지난 3년보다 싼 편이다. 다만 싸 보이는 이유는 저마다 다르다. 이유를 모르고 사면 싼 것이 아니다.</p></div>
<div class="bar"><a class="x">성장과 값</a><a>오늘 주가</a><a>올해 주가</a><a>매출 성장</a><a>회사 전망</a><span class="lg"><span style="--c:var(--green)">크는데 싼 편 {N['on']}곳</span><span style="--c:var(--sand)">크지만 싸지 않음 {N['gr']}곳</span><span style="--c:var(--track)">매출 증가 10% 안 됨 {N['lo']}곳</span><span class="h">3년 기록 없음 {N['na']}곳</span></span></div>
<div class="map">{m}</div>
<div class="why">{cc}</div>
<p class="src">칸 넓이는 시가총액, 초록 칸의 숫자는 최근 분기 매출 증가율(1년 전 대비). 막대는 주가가 1년 이익의 몇 배인지(눈금 0~80배), 3년 중간은 가운뎃값. ‘싼 편’은 지난 3년 가운데 낮은 4분의 1. 12/24 종가, Finviz와 실적 발표. 사라는 뜻이 아니다.</p>
</main></body></html>'''
open('after.html', 'w').write(page)
