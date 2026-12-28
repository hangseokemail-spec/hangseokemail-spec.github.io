"""기업 TOP100 첫 화면 셋째 시안. python3 mk.py <top100 저장소> → after.html
기록 수와 다음 실적 날짜는 저장소에서 읽고, 다섯 줄의 글과 숫자는 두 때의 앱 글에서 옮겼다."""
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

# 회사, 티커, 그때 날짜와 생각, 숫자 이름, 그때 값, 지금 값, 달라진 폭, 풀이, 발표일과 지금 생각, 다음 날짜와 볼 것
ROWS = [
    ('오라클', 'ORCL', '11/25', 'AI 계약은 쌓였고, 돈이 시험대다',
     '투자하고 모자란 현금, 석 달', '54억', '244억 달러', '적자 4.5배', '데이터센터를 짓는 데 돈이 먼저 나갔다.',
     '12/14 실적', '매출은 앞당겼고, 현금 적자는 더 깊어졌다', '3/11쯤 실적', '하반기 적자가 회사 말대로 50억 달러쯤으로 줄어드는지'),
    ('캐나다 왕립은행', 'RY', '11/26', '이익은 최고, 비싼 몸값이 시험대',
     '자본시장 순이익, 1년 전보다', '+16%', '−2%', '늘다가 줄었다', '주식과 채권 발행이 줄었다.',
     '12/3 실적', '연간 최대 이익, 4분기는 자본시장이 발목', '2/25쯤 실적', '줄어든 자본시장 순이익이 돌아오는지'),
    ('브로드컴', 'AVGO', '11/24', 'AI 칩 매출은 세 배, 고객 의존은 더 깊어졌다',
     'AI 칩 매출, 석 달', '167억', '223억 달러', '1년 전의 3.5배', '회사가 내다본 217억 달러도 넘었다.',
     '12/9 실적', 'AI 칩 매출은 3.5배, 다음 분기 전망도 시장 예상을 넘었다', '3/4쯤 실적', '영업이익률이 회사 전망인 66%를 지키는지'),
    ('코스트코', 'COST', '11/24', '흔들림 없는 사업, 값은 이미 비싸다',
     '유료 회원 증가율, 1년 전보다', '3.8%', '4.0%', '다시 올랐다', '주가는 한 해 이익의 49배쯤이다.',
     '12/10 실적', '회원은 다시 늘었지만, 값은 여전히 비싸다', '1월 초 매출', '사재기로 당겨 쓴 수요가 12월 매출을 깎았는지'),
    ('마이크론', 'MU', '11/24', '사상 최대 실적, 주가는 정점을 걱정',
     '다음 분기 매출 전망이 시장 예상을 넘은 폭', '8%', '0.5%', '크게 줄었다', '매출은 636억 달러로 또 최대였다.',
     '12/17 실적', '또 사상 최대, 수요 경고에 주가는 주춤', '1/1 새 가격', '고성능 메모리 값이 회사 말대로 크게 오르는지'),
]
table = ''.join(f'''<li><div><h4>{n}</h4><small>{t}</small></div><div class="then"><small>{d0}</small><p>{a}</p></div>
<div class="num"><small>{lab}</small><p><span>{x}</span><i>→</i><b>{y}</b><em>{diff}</em></p><small class="k">{why}</small></div>
<div class="now"><small>{ev}</small><p>{b}</p></div><div><small>{w}</small><p>{chk}</p></div></li>''' for n, t, d0, a, lab, x, y, diff, why, ev, b, w, chk in ROWS)

# 다음 실적 달력: 하루에 한 칸씩, 회사마다 네모 하나
W, H, S = 1010, 232, 12
days = defaultdict(list)
for t, r in REC.items():
    if r and r[-1][2]:
        days[date.fromisoformat(r[-1][2])].append(t)
X = lambda d: (d - START).days / (LAST - START).days * (W - S)
cal = ''
for d, ts in sorted(days.items()):
    ts.sort(key=lambda t: t not in FIVE)
    for i, t in enumerate(ts):
        cal += f'<u class="{"on" if t in FIVE else ""}" style="left:{X(d):.1f}px;bottom:{30 + i * 16}px"></u>'
    own = [FIVE[t] for t in ts if t in FIVE]
    if own:
        cal += f'<b style="left:{X(d) + S / 2:.1f}px;bottom:{34 + len(ts) * 16}px">{"<br>".join(own)}</b>'
for d, s in ((date(2027, 1, 14), 'TSMC 등 6곳'), (date(2027, 1, 27), '마이크로소프트, 메타,<br>테슬라 등 11곳'), (date(2027, 2, 3), '알파벳 등 8곳'), (date(2027, 2, 10), '코카콜라 등 8곳')):
    n = len(days[d])
    if d == date(2027, 1, 27):  # 가장 높은 기둥은 왼쪽에 적는다
        cal += f'<b class="left" style="right:{W - X(d) + 8:.1f}px;bottom:{30 + (n - 2) * 16 - 6}px">{s}</b>'
    else:
        cal += f'<b class="mid" style="left:{X(d) + S / 2:.1f}px;bottom:{34 + n * 16}px">{s}</b>'
for d, s in ((date(2027, 1, 14), '1월 14일'), (date(2027, 1, 27), '27일'), (date(2027, 2, 3), '2월 3일'), (date(2027, 2, 10), '10일'), (date(2027, 2, 25), '25일'), (date(2027, 3, 11), '3월 11일'), (date(2027, 3, 24), '24일')):
    cal += f'<small style="left:{X(d) + S / 2:.1f}px">{s}</small>'
peak = len(days[date(2027, 1, 27)]) + len(days[date(2027, 1, 28)])

page = f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>기업 TOP100</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@900&display=swap"><style>
:root{{--ink:#14232e;--mute:#5f5a4f;--rule:#d8cfbd;--green:#1f5c4a;--sand:#b9ae97;--serif:"Noto Serif KR",serif}}
*{{box-sizing:border-box;margin:0;padding:0}}body{{background:#f7f3ea;color:var(--ink);font:16px/1.45 "Pretendard Variable";word-break:keep-all;font-variant-numeric:tabular-nums}}
.top{{display:flex;align-items:center;gap:20px;height:60px;padding:0 24px;border-bottom:3px solid var(--green);font-size:14px;font-weight:600}}.top em{{font:900 22px/1 var(--serif)}}.top .s{{margin-left:auto;width:250px;height:44px;line-height:42px;padding:0 14px;border:1px solid var(--rule);border-radius:8px;background:#fff;font-weight:400;color:var(--mute)}}.top .a{{color:var(--green)}}
main{{width:1366px;padding:12px 24px 0}}h1{{font:900 40px/1.26 var(--serif);letter-spacing:-.03em}}.lede{{font-size:18px;line-height:1.55;margin:2px 0 10px}}
small{{font-size:14px;line-height:1.45;color:var(--mute);display:block}}
ol{{list-style:none;border-top:3px solid var(--green)}}li{{display:grid;grid-template-columns:128px 216px 366px 288px 1fr;gap:0 24px;border-bottom:1px solid var(--rule);height:102px;align-items:center}}li.h{{height:30px;font-size:14px;font-weight:700;color:var(--green)}}
h4{{font-size:18px;line-height:1.35}}.then p{{color:var(--mute);text-wrap:balance}}.now p{{font:900 18px/1.4 var(--serif);letter-spacing:-.02em;text-wrap:balance}}
.num p{{display:flex;align-items:baseline;gap:9px;line-height:36px;white-space:nowrap}}.num span{{font-size:22px;color:var(--mute)}}.num i{{font-style:normal;color:var(--mute)}}.num b{{font-size:30px;font-weight:800;letter-spacing:-.02em}}.num em{{font-style:normal;font-weight:700;margin-left:auto}}.num .k{{color:var(--ink)}}
.low{{display:grid;grid-template-columns:264px {W}px;gap:44px;margin-top:14px}}h2{{font:900 22px/1.35 var(--serif);letter-spacing:-.02em}}
dl{{margin-top:8px;border-bottom:1px solid var(--rule)}}.src{{margin-top:10px;border-top:1px solid var(--rule);padding-top:6px}}dl div{{display:flex;justify-content:space-between;align-items:center;border-top:1px solid var(--rule);height:50px}}dd{{font-size:22px;font-weight:800}}
.cal{{position:relative;height:{H}px;width:{W}px;margin-top:2px}}.cal::after{{content:"";position:absolute;left:0;right:0;bottom:26px;border-top:1px solid var(--ink)}}.cal u{{position:absolute;width:{S}px;height:15px;background:var(--sand)}}.cal u.on{{background:var(--ink)}}.cal b{{position:absolute;transform:translateX(-50%);font-size:14px;line-height:1.3;white-space:nowrap;text-align:center}}.cal b.left{{transform:none;text-align:right}}.cal b.mid,.cal b.left{{font-weight:500}}.cal small{{position:absolute;bottom:0;transform:translateX(-50%);white-space:nowrap}}
</style></head><body><header class="top"><span>가판대</span><em>기업 TOP100</em><span class="s">기업 이름이나 티커</span><span class="a">98곳 지도와 표</span></header><main>
<h1>한 달 새 다섯 회사를 보는 생각이 달라졌다</h1><p class="lede">새 실적이 나올 때마다 이 앱에 적어 둔 생각을 고친다. 그때와 지금 사이에 달라진 숫자를 나란히 놓았다. 사거나 팔라는 뜻은 아니다.</p>
<ol><li class="h"><span>회사</span><span>그때 생각</span><span>생각을 바꾼 숫자</span><span>지금 생각</span><span>다음에 확인할 것</span></li>{table}</ol>
<section class="low"><div><h2>98곳의 기록</h2><dl><div><dt>새 실적을 보고 생각을 고침</dt><dd>{len(FIVE)}</dd></div><div><dt>다음 실적을 기다림</dt><dd>{wait}</dd></div><div><dt>12월에 처음 적음</dt><dd>{dec}</dd></div><div><dt>아직 적지 않음</dt><dd>{none}</dd></div></dl></div>
<div><h2>1월 27일과 28일에 {peak}곳의 실적이 몰린다</h2><div class="cal">{cal}</div></div></section>
<small class="src">네모 하나가 한 회사의 다음 실적이고, 검은 네모는 위의 다섯 곳이다. 날짜는 대부분 예상이다. 디어와 TD은행은 실적이 나온 뒤에 처음 적어 견줄 앞 기록이 없다. 기록은 11월 24일부터.</small>
</main></body></html>'''
Path(__file__).with_name('after.html').write_text(page)
print(len(REC), dict(five=len(FIVE), wait=wait, dec=dec, none=none), 'peak', peak, 'days', sum(map(len, days.values())))
