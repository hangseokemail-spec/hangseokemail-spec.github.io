"""기업 TOP100 첫 화면 일곱째 시안: 회사마다 그림 하나와 큰 숫자 한 줄. python3 mk.py <top100 저장소> → after.html
분기 값은 앱의 지금 자료에서 읽는다. 자료 표에 아직 없는 마지막 분기는 앱 글에 있는 값을 적고 아래에서 맞춰 본다."""
import json, sys
from pathlib import Path

REPO = Path(sys.argv[1])
WL, WS, HL, HS = 635, 414, 305, 214


def app(t):
    return json.loads((REPO / f'data/{t}.json').read_text())


def txt(x, y, s, c='', a='middle'):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" class="{c}">{s}</text>'


def line(x1, x2, y, c='ax'):
    return f'<line class="{c}" x1="{x1:.1f}" x2="{x2:.1f}" y1="{y:.1f}" y2="{y:.1f}"/>'


def rect(x, y, w, h, c):
    return f'<rect class="{c}" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}"/>'


def svg(w, h, body):
    return f'<svg width="{w}" height="{h}">{body}</svg>'


def months(ms, x, y):
    """축의 달. 해가 바뀌는 자리에만 연도를 함께 적는다. ms는 (해, 달), x는 몇째 칸의 가운데"""
    out, last = '', None
    for i, (yy, m) in enumerate(ms):
        out += txt(x(i), y, f'{m}월', 'b' if i == len(ms) - 1 else '')
        if yy != last:
            out += txt(x(i), y + 17, f'{yy % 100}년', 'yr')
        last = yy
    return out


eok = lambda v: f'{"−" if v < 0 else ""}{abs(v) * 10:.0f}억'
E4 = [(2025, 2), (2025, 5), (2025, 8), (2025, 11), (2026, 2), (2026, 5), (2026, 8), (2026, 11)]


def oracle():
    """0선 위는 매출, 아래는 투자하고 남은 현금. 같은 눈금"""
    d = app('ORCL')
    q = d['quarters'][-7:]
    rev, fcf = [a['rev'] for a in q] + [22.09], [a['fcf'] for a in q] + [-24.4]
    assert q[-1]['end'] == '2026-08-31' and d['kpis'][2][1] == '-$24.4B' and d['results']['beat'][-2][3] == 22.09
    step, bw, k, y0 = WL / 8, 52, 4.1, 120
    x = lambda i: i * step + step / 2 - 4
    o = ''
    for i, (r, f) in enumerate(zip(rev, fcf)):
        n = i == 7
        o += rect(x(i) - bw / 2, y0 - r * k, bw, r * k, 'up' if n else 'was') + rect(x(i) - bw / 2, y0 if f < 0 else y0 - f * k, bw, abs(f) * k, 'dn' if n else 'was2')
        o += txt(x(i), y0 - r * k - 7, eok(r), 'big u' if n else 'num')
        if f > 0:
            o += txt(x(i), y0 - f * k - 6, f'+{f * 10:.1f}억', 'num')
        else:
            o += txt(x(i), y0 - f * k + (27 if n else 17), eok(f), 'big d' if n else 'num')
    o += txt(0, 24, '매출', 'side', 'start') + txt(0, y0 + 22, '투자하고', 'side', 'start') + txt(0, y0 + 42, '남은 현금', 'side', 'start')
    return svg(WL, HL, o + line(0, WL, y0) + months(E4, x, HL - 20))


def columns(vals, ms, w, h, y0, bw, note=None):
    """새로 나온 마지막 값만 색을 쓰는 세로 막대. note는 (몇째, 막대 위에 덧붙일 말)"""
    step, k = w / len(vals), (y0 - 32) / max(vals)
    x = lambda i: i * step + step / 2
    o = ''
    for i, v in enumerate(vals):
        n = i == len(vals) - 1
        o += rect(x(i) - bw / 2, y0 - v * k, bw, v * k, 'up' if n else 'was') + txt(x(i), y0 - v * k - 8, eok(v), 'big u' if n else 'num')
        if note and note[0] == i:
            o += txt(x(i), y0 - v * k - 26, note[1])
    return svg(w, h, o + line(0, w, y0) + months(ms, x, y0 + 20))


def broadcom():
    d = app('AVGO')
    ai = d['mix']['parts'][0]['chart']['series'][0]['values'][-6:] + [22.3]
    assert ai[-2] == 16.7 and d['results']['beat'][-1][1:3] == [38.7, 37.2]
    h = HL - 38
    return columns(ai, [(2025, 4), (2025, 7), (2025, 10), (2026, 1), (2026, 4), (2026, 7), (2026, 10)], WL, h, h - 50, 62, (2, '1년 전'))


FLOOR = HS - 44  # 아래 세 칸이 함께 쓰는 바닥선


def royal():
    q = {a['l']: a['ni'] for a in app('RY')['quarters']}
    year = [sum(q[f'{y} Q{i}'] for i in (1, 2, 3, 4)) for y in (2024, 2025, 2026)]
    assert round(year[-1], 1) == 23.1 == round(max(year), 1)
    k, bw, a, b = (FLOOR - 30) / 16, 120, 110, 300
    o = rect(a - bw / 2, FLOOR - 16 * k, bw, 16 * k, 'was') + txt(a, FLOOR - 16 * k - 8, '+16%', 'mid') + txt(a, FLOOR + 20, '3분기')
    o += rect(b - bw / 2, FLOOR, bw, 2 * k, 'dn') + txt(b, FLOOR + 2 * k + 21, '−2%', 'big d') + txt(b, FLOOR - 8, '4분기', 'b')
    return svg(WS, HS, o + line(0, WS, FLOOR))


def costco():
    d = app('COST')
    assert '지난 3년 대부분 주가가 이익의 46~58배' in d['val']['lede'] and '약 49배' in d['val']['lede']
    pe = {p['t']: p['pe'] for p in d['peers']}
    rows = [('코스트코', 49, 'ink'), ('월마트', pe['WMT'], 'was'), ("BJ's", pe['BJ'], 'was'), ('타깃', pe['TGT'], 'was')]
    x0, k, bh, gap = 64, 5.1, 26, 42
    o = ''
    for i, (n, v, c) in enumerate(rows):
        y = FLOOR - bh - (3 - i) * gap
        if i == 0:
            o += rect(x0 + 46 * k, y - 8, 12 * k, bh + 16, 'band') + txt(x0 + 58 * k, y - 13, '지난 3년 대부분 46~58배', '', 'end')
        o += rect(x0, y, v * k, bh, c) + txt(0, y + 18, n, 'b' if i == 0 else '', 'start')
        if i == 0:
            o += f'<path class="edge" d="M{x0 + 46 * k:.1f} {y - 8}v{bh + 16}"/>'
        o += txt(x0 + min(v, 45) * k - 8, y + 20, f'{v:.0f}배', 'big w' if i == 0 else 'mid', 'end')
    return svg(WS, HS, o)


def micron():
    b = app('MU')['results']['beat']
    v = [r[3] for r in b if r[3]]
    assert b[-2] == ['FY27 Q1', 61.5, 62.16, 63.613] and len(v) == 7
    return columns(v, [(2025, 5), (2025, 8), (2025, 11), (2026, 2), (2026, 5), (2026, 9), (2026, 12)], WS, HS, FLOOR, 42)


def stat(n, words, c=''):
    return f'<p class="st"><strong class="{c}">{n}</strong>{words}</p>'


cap = lambda s: f'<small class="m">{s}</small>'
ROWS = [
    ('오라클', 'ORCL', '11/25', 'AI 계약은 쌓였고, 돈이 시험대다', '12/14', '매출은 앞당겼고, 현금 적자는 더 깊어졌다',
     cap('석 달 합계, 달러') + oracle(), '3/11쯤', '모자란 현금이 하반기에 50억 달러쯤으로 주는지'),
    ('브로드컴', 'AVGO', '11/24', 'AI 칩 매출은 세 배, 고객 의존은 더 깊어졌다', '12/9', 'AI 칩 매출은 3.5배, 다음 분기 전망도 시장 예상을 넘었다',
     cap('AI 칩 매출, 석 달 합계, 달러') + broadcom() + stat('387억', '다음 분기 전체 매출 전망. 시장 예상은 372억 달러'), '3/4쯤', '영업이익률이 회사 전망인 66%를 지키는지'),
    ('캐나다 왕립은행', 'RY', '11/26', '이익은 최고, 비싼 몸값이 시험대', '12/3', '연간 최대 이익, 4분기는 자본시장이 발목',
     cap('자본시장 순이익 증가율, 1년 전보다') + royal() + stat('231억', '한 해 순이익, 캐나다 달러. 최대', 'r'), '2/25쯤', '자본시장 순이익이 돌아오는지'),
    ('코스트코', 'COST', '11/24', '흔들림 없는 사업, 값은 이미 비싸다', '12/10', '회원은 다시 늘었지만, 값은 여전히 비싸다',
     cap('주가는 한 해 이익의 몇 배') + costco() + stat('4.0%', '1년 전보다 유료 회원 증가율. 앞 분기는 3.8%', 'r'), '1월 초', '사재기가 12월 매출을 당겨 썼는지'),
    ('마이크론', 'MU', '11/24', '사상 최대 실적, 주가는 정점을 걱정', '12/17', '또 사상 최대, 수요 경고에 주가는 주춤',
     cap('매출, 석 달 합계, 달러') + micron() + stat('▼ 3~6%', '발표 뒤 시간외 거래의 주가', 'bl'), '1/1', '고성능 메모리 새 가격이 크게 오르는지'),
]
cards = ''.join(f"""<article class="{'l' if i < 2 else ''}"><header><h2>{n}</h2><small>{t}</small></header>
<p class="was"><b>{d0}</b>{a}</p><p class="now"><b>{d1}</b><span>{b}</span></p>{g}<p class="nx"><b>{w} 확인</b>{chk}</p></article>""" for i, (n, t, d0, a, d1, b, g, w, chk) in enumerate(ROWS))

page = f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>기업 TOP100</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@900&display=swap"><style>
:root{{--ink:#14232e;--mute:#5f5a4f;--rule:#d8cfbd;--green:#1f5c4a;--sand:#b9ae97;--up:#c8202f;--dn:#1f55c4;--serif:"Noto Serif KR",serif}}
*{{box-sizing:border-box;margin:0;padding:0}}body{{background:#f7f3ea;color:var(--ink);font:16px/1.45 "Pretendard Variable";word-break:keep-all;font-variant-numeric:tabular-nums}}
.top{{display:flex;align-items:center;gap:20px;height:60px;padding:0 24px;border-bottom:3px solid var(--green);font-size:14px;font-weight:600}}.top em{{font:900 22px/1 var(--serif)}}.top .s{{margin-left:auto;width:250px;height:44px;line-height:42px;padding:0 14px;border:1px solid var(--rule);border-radius:8px;background:#fff;font-weight:400;color:var(--mute)}}.top .a{{color:var(--green)}}
main{{width:1366px;padding:12px 24px 0}}h1{{font:900 40px/1.26 var(--serif);letter-spacing:-.03em}}.lede{{font-size:18px;line-height:1.55;margin:2px 0 10px}}
small{{font-size:14px;line-height:1.45;color:var(--mute);display:block}}
h2{{font:900 22px/1.3 var(--serif);letter-spacing:-.02em}}
.g{{display:grid;grid-template-columns:repeat(6,1fr);column-gap:38px;border-top:3px solid var(--green)}}article{{grid-column:span 2;padding:10px 0 8px;border-bottom:1px solid var(--rule)}}article.l{{grid-column:span 3}}article header{{display:flex;align-items:baseline;gap:8px}}
  .r{{color:var(--up)}}.bl{{color:var(--dn)}}
article p{{display:flex;gap:10px;line-height:1.45}}article p b{{flex:0 0 44px;font-weight:600;font-size:14px;line-height:23px;color:var(--mute)}}.now span{{font:900 18px/1.4 var(--serif);letter-spacing:-.02em}}.now b{{color:var(--ink)!important}}p.was{{color:var(--mute)}}
.m{{margin-top:4px}}svg{{display:block;overflow:visible}}.st{{align-items:baseline;gap:10px;height:36px;margin-top:2px}}.st strong{{font-size:30px;font-weight:800;line-height:36px;letter-spacing:-.02em}}
.nx{{font-size:14px;margin-top:4px}}.nx b{{flex:none!important;line-height:20px!important;color:var(--green)!important}}
.up{{fill:var(--up)}}.dn{{fill:var(--dn)}}.ink{{fill:var(--ink)}}rect.was{{fill:var(--sand)}}.was2{{fill:#8f8673}}.band{{fill:#e2d9c7;stroke:var(--ink);stroke-width:1;stroke-dasharray:3 3}}.side{{font-size:16px;font-weight:700;fill:var(--ink)}}.ax{{stroke:var(--ink);stroke-width:1}}
text{{font:400 14px "Pretendard Variable";fill:var(--mute)}}.b{{fill:var(--ink);font-weight:700}}.num{{font-weight:500;fill:var(--ink)}}.yr{{font-size:12px}}.mid{{font-size:16px;font-weight:700;fill:var(--ink)}}.big{{font-size:22px;font-weight:800;fill:var(--ink);letter-spacing:-.02em}}.w{{fill:#fff}}.edge{{stroke:#fff;stroke-width:2;stroke-dasharray:3 3}}.u{{fill:var(--up)}}.d{{fill:var(--dn)}}
</style></head><body><header class="top"><span>가판대</span><em>기업 TOP100</em><span class="s">기업 이름이나 티커</span><span class="a">98곳 지도와 표</span></header><main>
<h1>한 달 새 다섯 회사를 보는 생각이 달라졌다</h1><p class="lede">새로 나온 숫자가 오르면 <b class="r">빨강</b>, 내리면 <b class="bl">파랑</b>이다. 좋고 나쁨이나 사고팔라는 뜻은 아니다.</p>
<section class="g">{cards}</section>
</main></body></html>'''
Path(__file__).with_name('after.html').write_text(page)
