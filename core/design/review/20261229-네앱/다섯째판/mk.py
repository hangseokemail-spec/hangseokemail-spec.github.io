"""기업 TOP100 첫 화면 다섯째 시안: 회사마다 그래프 하나. python3 mk.py <top100 저장소> → after.html
기록 수와 다음 실적 날짜는 저장소에서 읽고, 그래프의 분기 값은 지금 판의 자료, 글은 두 때의 앱 글에서 옮겼다."""
import json, subprocess, sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

REPO = Path(sys.argv[1])
FIVE = {'ORCL': '오라클', 'RY': '캐나다 왕립은행', 'AVGO': '브로드컴', 'COST': '코스트코', 'MU': '마이크론'}
START, LAST = date(2027, 1, 9), date(2027, 3, 27)


def git(*a):
    return subprocess.run(['git', '-C', str(REPO), *a], capture_output=True, text=True).stdout


def first_and_last(t):
    """한 줄 판단이 처음 적힌 날과 그때의 분기, 지금 분기, 다음 실적 날짜"""
    recs = []
    for line in git('log', '--reverse', '--format=%h %cs', '--', f'data/{t}.json').splitlines():
        c, day = line.split()
        d = json.loads(git('show', f'{c}:data/{t}.json'))
        if (d.get('verdict') or {}).get('title'):
            recs.append((day, d['meta'].get('fq'), d['meta'].get('next_earn')))
    return t, recs


top = json.loads((REPO / 'data/top100.json').read_text())
rows = next(v for v in top.values() if isinstance(v, list) and len(v) > 50)
with ThreadPoolExecutor(4) as pool:
    REC = dict(pool.map(first_and_last, [r['t'] for r in rows]))
new_q = {t for t, r in REC.items() if r and r[0][1] != r[-1][1]}
assert new_q == set(FIVE), new_q
none = sum(not r for r in REC.values())
dec = sum(bool(r) and r[0][0] >= '2026-12-01' for r in REC.values())
wait = len(REC) - none - dec - len(FIVE)



def app(t):
    return json.loads((REPO / f'data/{t}.json').read_text())


def txt(x, y, s, c='', a='middle'):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" class="{c}">{s}</text>'


def bars(vals, labs, w, h, fmt, ghost=None, show=2, call=None):
    """세로 막대. 0에서 시작하고 아래로도 그린다. ghost는 회사 전망(빗금 테두리)"""
    data = vals + ([ghost[0]] if ghost else [])
    hi, lo = max(0, *data), min(0, *data)
    top, bot = 34 if hi > 0 else 26, h - 26 - (12 if lo < 0 else 0)
    k = (bot - top) / (hi - lo)
    y0, step = top + hi * k, w / len(data)
    bw, out = min(step * .66, 74), ''
    for i, v in enumerate(data):
        x, g = i * step + (step - bw) / 2, ghost and i == len(vals)
        cls = 'gh' if g else 'now' if i == len(vals) - 1 else 'was'
        y, hh = (y0 - v * k, v * k) if v >= 0 else (y0, -v * k)
        out += f'<rect class="{cls}" x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{max(hh, 1.5):.1f}"/>'
        if i >= len(vals) - show or g:
            ty = y - 9 if v >= 0 else y + hh + (32 if cls == 'now' else 20)
            out += txt(min(x + bw / 2, w - 50) if cls == 'now' and v < 0 else x + bw / 2, ty, fmt(v), 'big' if cls == 'now' else 'mid')
        lab = ghost[1] if g else labs[i]
        out += txt(x + bw / 2, h - 5 if lo == 0 else (y0 - 8), lab, 'lab' + (' b' if cls == 'now' else ''))
    if call:
        cx, cy, a, b = call
        out += txt(cx, cy, b, 'cl', 'start') + txt(cx, cy + 38, a, 'cn', 'start')
    return f'<svg width="{w}" height="{h}">{out}<line class="ax" x1="0" x2="{w}" y1="{y0:.1f}" y2="{y0:.1f}"/></svg>'


def dots(pts, n, lo, hi, w, h, labs, goal=None):
    """점과 선. pts는 (몇째 분기, 값). 빈 분기를 건너는 선은 점선. 눈금은 0에서 시작하지 않는다"""
    top, bot, step = 42, h - 40, (w - 90) / (n - 1)
    X, Y = (lambda i: 40 + i * step), (lambda v: bot - (v - lo) / (hi - lo) * (bot - top))
    out = ''
    if goal:
        gy = Y(goal[0])
        out += f'<rect class="under" x="0" y="{gy:.1f}" width="{w}" height="{h - 26 - gy:.1f}"/><line class="goal" x1="0" x2="{w}" y1="{gy:.1f}" y2="{gy:.1f}"/>' + txt(0, gy + 19, goal[1], 'lab', 'start')
    for (i, a), (j, b) in zip(pts, pts[1:]):
        out += f'<line class="ln{" gap" if j - i > 1 else ""}" x1="{X(i):.1f}" y1="{Y(a):.1f}" x2="{X(j):.1f}" y2="{Y(b):.1f}"/>'
    for m, (i, v) in enumerate(pts):
        now = m == len(pts) - 1
        out += f'<circle class="{"now" if now else "was"}" cx="{X(i):.1f}" cy="{Y(v):.1f}" r="{10 if now else 7}"/>'
        under = now and goal and Y(v) + 36 < h - 28
        out += txt(X(i), Y(v) + 35 if under else Y(v) - 17, f'{v}%', 'big' if now else 'mid')
    out += ''.join(txt(X(i), h - 5, l, 'lab' + (' b' if i == n - 1 else '')) for i, l in enumerate(labs) if l)
    return f'<svg width="{w}" height="{h}">{out}<line class="ax" x1="0" x2="{w}" y1="{h - 26}" y2="{h - 26}"/></svg>'


eok = lambda v: f'{"−" if v < 0 else ""}{abs(v) * 10:.0f}억'
WL, WS = 635, 414

fcf = [q['fcf'] for q in app('ORCL')['quarters']][-7:]
assert fcf[-1] == -5.396 and app('ORCL')['kpis'][2][1] == '-$24.4B'
g_orcl = bars(fcf + [-24.4], ['12~2월', '3~5월', '6~8월', '9~11월', '12~2월', '3~5월', '6~8월', '9~11월'], WL, 214, eok, call=(10, 150, '4.5배', '석 달 만에 모자란 현금이'))
ai = app('AVGO')['mix']['parts'][0]['chart']['series'][0]['values']
assert ai[-1] == 16.7
g_avgo = bars(ai[-6:] + [22.3], ['2~4월', '5~7월', '8~10월', '11~1월', '2~4월', '5~7월', '8~10월'], WL, 214, eok, (26.0, '회사 전망'), call=(10, 70, '3.5배', '지난해 같은 분기의'))
g_ry = dots([(0, 17.6), (1, 17.2), (2, 17.9), (3, 16.9)], 4, 16.3, 18.1, WS, 158, ['11~1월', '2~4월', '5~7월', '8~10월'], (17, '회사 목표 17%, 올해 처음 아래로'))
g_cost = dots([(0, 5.2), (3, 3.8), (4, 4.0)], 5, 3.5, 5.3, WS, 158, ['9~11월', '', '', '5~8월', '9~11월'])
beat = [(a / f - 1) * 100 for _, f, _, a in app('MU')['results']['beat'] if a and f][-4:]
g_mu = bars(beat, ['12~2월', '3~5월', '6~8월', '9~12월'], WS, 158, lambda v: f'+{v:.0f}%', show=4)

ROWS = [
    ('오라클', 'ORCL', '11/25', 'AI 계약은 쌓였고, 돈이 시험대다', '12/14', '매출은 앞당겼고, 현금 적자는 더 깊어졌다',
     '투자하고 남은 현금, 석 달마다, 달러', g_orcl, '3/11쯤 실적', '하반기에 모자란 현금이 회사 말대로 50억 달러쯤으로 주는지'),
    ('브로드컴', 'AVGO', '11/24', 'AI 칩 매출은 세 배, 고객 의존은 더 깊어졌다', '12/9', 'AI 칩 매출은 3.5배, 다음 분기 전망도 시장 예상을 넘었다',
     'AI 칩 매출, 석 달마다, 달러', g_avgo, '3/4쯤 실적', '영업이익률이 회사 전망인 66%를 지키는지'),
    ('캐나다 왕립은행', 'RY', '11/26', '이익은 최고, 비싼 몸값이 시험대', '12/3', '연간 최대 이익, 4분기는 자본시장이 발목',
     '주주 돈으로 번 이익의 비율</span><span>자본시장 순이익 16% 증가 → 2% 감소', g_ry, '2/25쯤 실적', '줄어든 자본시장 순이익이 돌아오는지'),
    ('코스트코', 'COST', '11/24', '흔들림 없는 사업, 값은 이미 비싸다', '12/10', '회원은 다시 늘었지만, 값은 여전히 비싸다',
     '유료 회원 증가율, 1년 전보다</span><span>주가는 한 해 이익의 49배쯤', g_cost, '1월 초 월매출', '사재기로 당겨 쓴 수요가 12월 매출을 깎았는지'),
    ('마이크론', 'MU', '11/24', '사상 최대 실적, 주가는 정점을 걱정', '12/17', '또 사상 최대, 수요 경고에 주가는 주춤',
     '매출이 회사 전망을 넘은 폭</span><span>매출은 636억 달러로 또 최대', g_mu, '1/1 새 가격', '고성능 메모리 가격이 회사 말대로 크게 오르는지'),
]
cards = ''.join(f"""<article class="{'l' if i < 2 else ''}"><header><h2>{n}</h2><small>{t}</small></header>
<p class="was"><b>{d0}</b>{a}</p><p class="now"><b>{d1}</b><span>{b}</span></p><small class="m"><span>{m}</span></small>{g}<p class="nx"><b>{w}</b>{chk}</p></article>""" for i, (n, t, d0, a, d1, b, m, g, w, chk) in enumerate(ROWS))

# 다음 실적 달력: 하루에 한 칸씩, 회사마다 네모 하나
W, H, S = 1010, 158, 12
days = defaultdict(list)
for t, r in REC.items():
    if r and r[-1][2]:
        days[date.fromisoformat(r[-1][2])].append(t)
X = lambda d: (d - START).days / (LAST - START).days * (W - S)
cal = ''
for d, ts in sorted(days.items()):
    ts.sort(key=lambda t: t not in FIVE)
    for i, t in enumerate(ts):
        cal += f'<u class="{"on" if t in FIVE else ""}" style="left:{X(d):.1f}px;bottom:{30 + i * 8}px"></u>'
    own = [FIVE[t] for t in ts if t in FIVE]
    if own:
        cal += f'<b style="left:{X(d) + S / 2:.1f}px;bottom:{34 + len(ts) * 8}px">{"<br>".join(own)}</b>'
for d, s in ((date(2027, 1, 14), 'TSMC 등 6곳'), (date(2027, 1, 27), '마이크로소프트, 메타,<br>테슬라 등 11곳'), (date(2027, 2, 3), '알파벳 등 8곳'), (date(2027, 2, 10), '코카콜라 등 8곳')):
    n = len(days[d])
    if d == date(2027, 1, 27):  # 가장 높은 기둥은 왼쪽에 적는다
        cal += f'<b class="next" style="left:{X(d) + 19:.1f}px;bottom:{34 + 8 * 8 + 20}px">28일 애플 등 8곳</b>'
        cal += f'<b class="left" style="right:{W - X(d) + 8:.1f}px;bottom:{30 + (n - 2) * 8 - 6}px">{s}</b>'
    else:
        cal += f'<b class="mid" style="left:{X(d) + S / 2 + (12 if d.month == 2 and d.day == 10 else 0):.1f}px;bottom:{34 + n * 8}px">{s}</b>'
for d, s in ((date(2027, 1, 14), '1월 14일'), (date(2027, 1, 27), '27일'), (date(2027, 2, 3), '2월 3일'), (date(2027, 2, 10), '10일'), (date(2027, 2, 25), '25일'), (date(2027, 3, 4), '3월 4일'), (date(2027, 3, 11), '11일'), (date(2027, 3, 24), '24일')):
    cal += f'<small style="left:{X(d) + S / 2:.1f}px">{s}</small>'
peak = len(days[date(2027, 1, 27)]) + len(days[date(2027, 1, 28)])

page = f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>기업 TOP100</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@900&display=swap"><style>
:root{{--ink:#14232e;--mute:#5f5a4f;--rule:#d8cfbd;--green:#1f5c4a;--sand:#b9ae97;--serif:"Noto Serif KR",serif}}
*{{box-sizing:border-box;margin:0;padding:0}}body{{background:#f7f3ea;color:var(--ink);font:16px/1.45 "Pretendard Variable";word-break:keep-all;font-variant-numeric:tabular-nums}}
.top{{display:flex;align-items:center;gap:20px;height:60px;padding:0 24px;border-bottom:3px solid var(--green);font-size:14px;font-weight:600}}.top em{{font:900 22px/1 var(--serif)}}.top .s{{margin-left:auto;width:250px;height:44px;line-height:42px;padding:0 14px;border:1px solid var(--rule);border-radius:8px;background:#fff;font-weight:400;color:var(--mute)}}.top .a{{color:var(--green)}}
main{{width:1366px;padding:12px 24px 0}}h1{{font:900 40px/1.26 var(--serif);letter-spacing:-.03em}}.lede{{font-size:18px;line-height:1.55;margin:2px 0 10px}}
small{{font-size:14px;line-height:1.45;color:var(--mute);display:block}}
h2{{font:900 22px/1.3 var(--serif);letter-spacing:-.02em}}
.g{{display:grid;grid-template-columns:repeat(6,1fr);column-gap:38px;border-top:3px solid var(--green)}}article{{grid-column:span 2;padding:10px 0 8px;border-bottom:1px solid var(--rule)}}article.l{{grid-column:span 3}}article header{{display:flex;align-items:baseline;gap:8px}}
article p{{display:flex;gap:10px;line-height:1.45}}article p b{{flex:0 0 44px;font-weight:600;font-size:14px;line-height:23px;color:var(--mute)}}.was{{color:var(--mute)}}.now span{{font:900 18px/1.4 var(--serif);letter-spacing:-.02em}}.now b{{color:var(--ink)!important}}
.m{{margin-top:6px;display:flex;justify-content:space-between}}.m span+span{{color:var(--ink);font-weight:600}}text.cl{{font-size:16px;fill:var(--ink)}}text.cn{{font-size:40px;font-weight:800;fill:var(--ink);letter-spacing:-.03em}}svg{{display:block;overflow:visible}}.nx{{font-size:14px;margin-top:6px}}.nx b{{flex:none!important;line-height:20px!important;color:var(--green)!important}}
rect.was,circle.was{{fill:var(--sand)}}rect.now,circle.now{{fill:var(--ink)}}rect.gh{{fill:none;stroke:var(--ink);stroke-width:1.5;stroke-dasharray:4 4}}.ax{{stroke:var(--ink);stroke-width:1}}.ln{{stroke:var(--sand);stroke-width:4}}.gap{{stroke-dasharray:3 7}}.goal{{stroke:var(--green);stroke-width:2}}.under{{fill:#ebe3d2}}
text{{font:400 14px "Pretendard Variable";fill:var(--mute)}}text.b{{fill:var(--ink);font-weight:700}}text.mid{{font-size:16px;font-weight:600}}text.big{{font-size:30px;font-weight:800;fill:var(--ink);letter-spacing:-.02em}}
.low{{display:grid;grid-template-columns:264px 1fr;gap:44px;margin-top:10px}}.lg{{font-size:14px;display:flex;align-items:center;gap:6px;margin:8px 0 6px}}.lg u{{width:12px;height:12px;background:var(--sand)}}.lg u+u,.lg u:nth-child(2){{margin-left:12px}}.lg u.on{{background:var(--ink)}}.lg span{{margin-left:14px;color:var(--ink);font-weight:700}}.cal{{position:relative;height:{H}px;width:{W}px;margin-top:2px}}.cal::after{{content:"";position:absolute;left:0;right:0;bottom:26px;border-top:1px solid var(--ink)}}.cal u{{position:absolute;width:{S}px;height:7px;background:var(--sand)}}.cal u.on{{background:var(--ink)}}.cal b{{position:absolute;transform:translateX(-50%);font-size:14px;line-height:1.3;white-space:nowrap;text-align:center}}.cal b.left{{transform:none;text-align:right}}.cal b.next{{transform:none}}.cal b.mid,.cal b.next,.cal b.left{{font-weight:500}}.cal small{{position:absolute;bottom:0;transform:translateX(-50%);white-space:nowrap}}
</style></head><body><header class="top"><span>가판대</span><em>기업 TOP100</em><span class="s">기업 이름이나 티커</span><span class="a">98곳 지도와 표</span></header><main>
<h1>한 달 새 다섯 회사를 보는 생각이 달라졌다</h1><p class="lede">11월에 생각을 적어 둔 뒤 새 실적이 나온 다섯 곳이다. 검은색이 새로 나온 숫자다. 사거나 팔라는 뜻은 아니다.</p>
<section class="g">{cards}</section>
<section class="low"><div><h2>1월 27일과 28일에<br>{peak}곳의 실적이 몰린다</h2><p class="lg"><u class="on"></u>위의 다섯 곳<u></u>나머지 회사</p><small>실적 발표일이고 대부분 예상이다. 아직 쓰지 않은 화이자는 뺐다.</small></div><div class="cal">{cal}</div></section>
</main></body></html>'''
Path(__file__).with_name('after.html').write_text(page)
print(len(REC), dict(five=len(FIVE), wait=wait, dec=dec, none=none), 'peak', peak, 'days', sum(map(len, days.values())))
