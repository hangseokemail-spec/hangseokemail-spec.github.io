"""기업 TOP100 첫 화면 여섯째 시안: 지금 생각의 앞뒤 마디를 그림 하나씩으로. python3 mk.py <top100 저장소> → after.html
분기 값은 앱의 지금 자료에서 읽는다. 자료 표에 아직 없는 마지막 분기는 앱 글에 있는 값을 적고 아래에서 맞춰 본다."""
import json, sys
from pathlib import Path

REPO = Path(sys.argv[1])
WL, WS, HL, HS = 635, 414, 305, 272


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
        o += rect(x(i) - bw / 2, y0 - r * k, bw, r * k, 'up' if n else 'was') + rect(x(i) - bw / 2, y0 if f < 0 else y0 - 1, bw, max(abs(f) * k, 1), 'dn' if n else 'was2')
        o += txt(x(i), y0 - r * k - 7, eok(r), 'big u' if n else 'num')
        o += txt(x(i), y0 + max(-f, 0) * k + (27 if n else 17), eok(f), 'big d' if n else 'num')
    return svg(WL, HL, o + line(0, WL, y0) + months(E4, x, HL - 20))


def broadcom():
    """막대는 전체 매출, 그 안의 짙은 칸이 AI 칩. 마지막은 회사 전망과 시장 예상"""
    d = app('AVGO')
    q = d['quarters'][-6:]
    rev = [a['rev'] for a in q] + [35.44]
    ai = d['mix']['parts'][0]['chart']['series'][0]['values'][-6:] + [22.3]
    b = d['results']['beat']
    assert ai[-2] == 16.7 and b[-2][3] == 35.44 and b[-1][1:3] == [38.7, 37.2]
    step, bw, y0 = WL / 8, 68, HL - 42
    k = (y0 - 34) / 38.7
    x = lambda i: i * step + step / 2 - 4
    o = ''
    for i, (r, a) in enumerate(zip(rev, ai)):
        n = i == 6
        o += rect(x(i) - bw / 2, y0 - r * k, bw, (r - a) * k, 'lite') + rect(x(i) - bw / 2, y0 - a * k, bw, a * k, 'up' if n else 'was')
        o += txt(x(i), y0 - a * k + 26 if n else y0 - a * k - 6 if i < 2 else y0 - a * k + 18, eok(a), 'in' if n else 'num')
    # 지난해 같은 분기에서 이번 분기로 이어지는 선
    ya, yb = y0 - ai[2] * k, y0 - ai[6] * k
    o += f'<path class="link" d="M{x(2):.1f} {ya:.1f}V58H{x(6) - bw / 2 - 12:.1f}V{yb:.1f}H{x(6) - bw / 2 - 2:.1f}"/>' + txt(x(2) + 10, 48, '1년 새 AI 칩 매출 +245%', 'call', 'start')
    g = x(7)
    o += rect(g - bw / 2, y0 - 38.7 * k, bw, 38.7 * k, 'gh') + rect(g - bw / 2, y0 - 26 * k, bw, 26 * k, 'gh') + txt(g, y0 - 26 * k + 18, '260억', 'num')
    o += line(g - bw / 2 - 8, g + bw / 2 + 8, y0 - 37.2 * k, 'mark')
    o += txt(g + 40, y0 - 38.7 * k - 8, '회사 전망 387억', 'b', 'end') + txt(g, y0 - 37.2 * k + 19, '예상 372억', 'b tight')
    ms = [(2025, 4), (2025, 7), (2025, 10), (2026, 1), (2026, 4), (2026, 7), (2026, 10)]
    return svg(WL, HL, o + line(0, WL, y0) + months(ms, x, HL - 22) + txt(g, HL - 22, '다음 분기'))


def pair(a, b, ca, cb, c=''):
    return f'<div class="pr {c}"><div><small>{ca}</small>{a}</div><div><small>{cb}</small>{b}</div></div>'


HP, WP = HS - 24, 194


def royal():
    q = {a['l']: a['ni'] for a in app('RY')['quarters']}
    ys = (2024, 2025, 2026)
    ni = [sum(q[f'{y} Q{i}'] for i in (1, 2, 3, 4)) for y in ys]
    assert round(ni[-1], 1) == 23.1
    y0, bw = HP - 24, 48
    k = (y0 - 40) / ni[-1]
    x = lambda i: 30 + i * 66
    a = ''.join(rect(x(i) - bw / 2, y0 - v * k, bw, v * k, 'up' if i == 2 else 'was') + txt(x(i), y0 - v * k - 8, f'{v * 10:.0f}억', 'big u' if i == 2 else 'num') + txt(x(i), HP - 5, f'{y}', 'b' if i == 2 else '') for i, (y, v) in enumerate(zip(ys, ni)))
    m0 = 172
    b = rect(22, m0 - 16 * 7.6, 62, 16 * 7.6, 'was') + txt(53, m0 - 16 * 7.6 - 8, '+16%', 'mid') + rect(110, m0, 62, 2 * 7.6, 'dn') + txt(141, m0 + 2 * 7.6 + 30, '−2%', 'big d')
    return pair(svg(WP, HP, a + line(0, WP, y0)), svg(WP, HP, b + line(0, WP, m0) + txt(53, HP - 5, '3분기') + txt(141, HP - 5, '4분기', 'b')), '한 해 순이익, 캐나다 달러', '자본시장 순이익, 1년 전보다')


def costco():
    d = app('COST')
    assert '46~58배' in d['val']['lede'] and '약 49배' in d['val']['lede']
    y0, k, bw = HP - 42, 32, 36
    x = lambda i: 21 + i * 46
    a = ''
    for i, v in enumerate((5.2, None, None, 3.8, 4.0)):
        if v is None:
            continue
        n = i == 4
        a += rect(x(i) - bw / 2, y0 - v * k, bw, v * k, 'up' if n else 'was') + txt(x(i) + (4 if n else -2), y0 - v * k - 8, f'{v}%', 'big u' if n else 'mid')
    a += txt((x(1) + x(2)) / 2, y0 - 26, '자료', '') + txt((x(1) + x(2)) / 2, y0 - 9, '없음', '')
    a += line(0, 226, y0) + months([(2025, 11), (2026, 2), (2026, 5), (2026, 8), (2026, 11)], x, HP - 24)
    pe = {p['t']: p['pe'] for p in d['peers']}
    rows, b = [('코스트코', 49, 'ink'), ('월마트', pe['WMT'], 'was'), ("BJ's", pe['BJ'], 'was'), ('타깃', pe['TGT'], 'was')], ''
    for i, (n, v, c) in enumerate(rows):
        y = 12 + i * 60
        b += txt(0, y + 6, n, 'b' if i == 0 else '', 'start') + rect(0, y + 12, v * 2.1, 20, c) + txt(v * 2.1 + 6, y + 29, f'{v:.0f}배', 'big' if i == 0 else 'mid', 'start')
    return pair(svg(226, HP, a), svg(162, HP, b), '유료 회원, 1년 전보다', '주가는 한 해 이익의 몇 배', 'co')


def micron():
    d = app('MU')
    b = d['results']['beat'][-6:]
    assert b[-2] == ['FY27 Q1', 61.5, 62.16, 63.613] and b[-1][1] == 68.0
    w, y0, bw = 268, HP - 42, 34
    k = (y0 - 34) / 68
    x = lambda i: 21 + i * 45
    a = ''
    for i, (_, f, c, r) in enumerate(b):
        n = i == 4
        if r:
            a += rect(x(i) - bw / 2, y0 - r * k, bw, r * k, 'up' if n else 'was') + line(x(i) - bw / 2 - 4, x(i) + bw / 2 + 4, y0 - f * k, 'mark')
            a += txt(x(i) - (10 if n else 0), y0 - max(r, f) * k - 8, eok(r), 'big u' if n else 'num')
        else:
            a += rect(x(i) - bw / 2, y0 - f * k, bw, f * k, 'gh') + txt(x(i) + 5, y0 - f * k - 8, eok(f), 'num')
    a += line(0, w, y0) + months([(2025, 11), (2026, 2), (2026, 5), (2026, 9), (2026, 12)], x, HP - 24) + txt(x(5), HP - 24, '전망')
    w2, m0 = 120, 118
    c = rect(6, m0 - 7.2 * 9.5, 44, 7.2 * 9.5, 'up') + txt(28, m0 - 7.2 * 9.5 - 8, '+7%', 'mid u')
    c += rect(68, m0, 44, 28.5, 'dn') + rect(68, m0 + 28.5, 44, 28.5, 'dn2') + txt(90, m0 + 57 + 20, '−3~6%', 'mid d')
    c += line(0, w2, m0) + txt(28, HP - 24, '발표 전') + txt(90, HP - 24, '발표 뒤', 'b') + txt(28, HP - 7, '정규장', 'yr') + txt(90, HP - 7, '시간외', 'yr')
    return f'<div class="pr mu"><div><small>매출과 <i></i>회사 전망, 달러</small>{svg(w, HP, a)}</div><div><small>12월 17일 주가</small>{svg(w2, HP, c)}</div></div>'


ROWS = [
    ('오라클', 'ORCL', '11/25', 'AI 계약은 쌓였고, 돈이 시험대다', '12/14', '매출은 앞당겼고, 현금 적자는 더 깊어졌다',
     '<small class="m">위는 매출, 아래는 투자하고 남은 현금. 석 달 합계, 달러</small>' + oracle(), '3/11쯤', '모자란 현금이 하반기에 50억 달러쯤으로 주는지'),
    ('브로드컴', 'AVGO', '11/24', 'AI 칩 매출은 세 배, 고객 의존은 더 깊어졌다', '12/9', 'AI 칩 매출은 3.5배, 다음 분기 전망도 시장 예상을 넘었다',
     '<small class="m">막대는 전체 매출, 짙은 칸은 AI 칩. 석 달 합계, 달러</small>' + broadcom(), '3/4쯤', '영업이익률이 회사 전망인 66%를 지키는지'),
    ('캐나다 왕립은행', 'RY', '11/26', '이익은 최고, 비싼 몸값이 시험대', '12/3', '연간 최대 이익, 4분기는 자본시장이 발목',
     royal(), '2/25쯤', '자본시장 순이익이 돌아오는지'),
    ('코스트코', 'COST', '11/24', '흔들림 없는 사업, 값은 이미 비싸다', '12/10', '회원은 다시 늘었지만, 값은 여전히 비싸다',
     costco(), '1월 초', '사재기가 12월 매출을 당겨 썼는지'),
    ('마이크론', 'MU', '11/24', '사상 최대 실적, 주가는 정점을 걱정', '12/17', '또 사상 최대, 수요 경고에 주가는 주춤',
     micron(), '1/1', '고성능 메모리 새 가격이 크게 오르는지'),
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
.m{{margin-top:4px}}svg{{display:block;overflow:visible}}.pr{{display:grid;grid-template-columns:194px 194px;gap:26px;margin-top:4px}}.pr.co{{grid-template-columns:226px 162px}}.pr.mu{{grid-template-columns:268px 120px}}.pr i{{display:inline-block;width:18px;border-top:3px solid var(--ink);vertical-align:4px;margin-right:4px}}
.nx{{font-size:14px;margin-top:4px}}.nx b{{flex:none!important;line-height:20px!important;color:var(--green)!important}}
.up{{fill:var(--up)}}.dn{{fill:var(--dn)}}.dn2{{fill:var(--dn);opacity:.35}}.ink{{fill:var(--ink)}}rect.was{{fill:var(--sand)}}.was2{{fill:#8f8673}}.lite{{fill:#e2d9c7}}.gh{{fill:none;stroke:var(--ink);stroke-width:1.5;stroke-dasharray:4 4}}.ax{{stroke:var(--ink);stroke-width:1}}.mark{{stroke:var(--ink);stroke-width:3}}.link{{fill:none;stroke:var(--up);stroke-width:2}}
text{{font:400 14px "Pretendard Variable";fill:var(--mute)}}.b{{fill:var(--ink);font-weight:700}}.num{{font-weight:500;fill:var(--ink)}}.yr{{font-size:12px}}.mid{{font-size:16px;font-weight:700;fill:var(--ink)}}.big{{font-size:22px;font-weight:800;fill:var(--ink);letter-spacing:-.02em}}.in{{font-size:18px;font-weight:800;fill:#fff}}.call{{font-size:18px;font-weight:800;fill:var(--up)}}.tight{{letter-spacing:-.05em}}.u{{fill:var(--up)}}.d{{fill:var(--dn)}}
</style></head><body><header class="top"><span>가판대</span><em>기업 TOP100</em><span class="s">기업 이름이나 티커</span><span class="a">98곳 지도와 표</span></header><main>
<h1>한 달 새 다섯 회사를 보는 생각이 달라졌다</h1><p class="lede">새로 나온 숫자가 오르면 <b class="r">빨강</b>, 내리면 <b class="bl">파랑</b>이다. 좋고 나쁨이나 사고팔라는 뜻은 아니다.</p>
<section class="g">{cards}</section>
</main></body></html>'''
Path(__file__).with_name('after.html').write_text(page)
