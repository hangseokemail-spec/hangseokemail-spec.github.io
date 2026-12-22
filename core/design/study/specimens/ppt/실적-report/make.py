# 실적 보고(회의, 이미 아는 사람들). 숫자는 facts/실적.json에서 읽고, 뺄셈과 나눗셈도 여기서 한다.
import json, os
from bones import *
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE as X, XL_LABEL_POSITION as LP, XL_TICK_LABEL_POSITION as TL, XL_LEGEND_POSITION as LG
os.chdir(os.path.dirname(os.path.abspath(__file__)))
F = json.load(open('../../../facts/실적.json')); Q = F['분기별']
REV, OP, NI = ([q[k]['값'] for q in Q] for k in ('매출', '영업이익', '순이익'))
jo = lambda v: v / 10000
f1 = lambda v: f'{jo(v):.1f}'
R3 = {r['항목']: r['값'] for r in F['보도']['2026년 3분기']}
FX, INV, NON = R3['외환 관련 손실'], R3['보유 투자자산 평가손실'], R3['영업외손익(순영업외비용)']
ETC = NON - FX - INV; TAX = NI[4] - OP[4] - NON
GAP = [n - o for n, o in zip(NI, OP)]
dR = [REV[i] - REV[i-1] for i in range(1, 5)]; dO = [OP[i] - OP[i-1] for i in range(1, 5)]
assert (f1(dO[3]), f1(NI[3]-NI[4]), f1(GAP[4]), round(dO[3]/dR[3]*100), f1(ETC), f1(TAX)) == ('22.8', '54.1', '-43.6', 90, '1.9', '-10.9')
assert .5 < INV / GAP[4] < .55 and NI[4] / OP[4] < .5
QN = ['25년 3분기', '25년 4분기', '26년 1분기', '26년 2분기', '26년 3분기']
SRC = '자료: SK하이닉스 뉴스룸 분기별 실적 발표. 연결 K-IFRS 잠정치, 회계검토 전.'
SR = ('출처', 'body', 13, 48, 508, 820, 16, 11, False, '출처', 'tx2')
D = Deck({'dk1': '14202B', 'lt1': 'FFFFFF', 'dk2': '56626E', 'lt2': 'EFF2F5', 'accent1': '1F4E8C', 'accent2': 'C2452D', 'accent3': 'BCCDE3', 'accent4': 'F3DAD2'}, {
 '표로 여는 장': [('제목', 'title', 0, 48, 34, 864, 92, 36, True, '바뀐 것 두 가지를 두 줄로'), ('표', 'tbl', 14, 48, 150, 864, 290, 16, False, '표'), ('이어질 말', 'body', 15, 48, 458, 864, 26, 16, False, '이어질 말'), SR],
 '막대와 큰 수': [('제목', 'title', 0, 48, 34, 864, 40, 28, True, '한 줄 제목'), ('단위', 'body', 12, 48, 80, 500, 20, 14, False, '단위', 'tx2'), ('차트', 'chart', 14, 48, 108, 600, 256, 14, False, '차트'), ('큰 수', 'body', 16, 690, 150, 222, 112, 88, True, '00%', 'accent1'), ('뜻', 'body', 15, 690, 276, 222, 130, 18, False, '큰 수의 뜻'), SR],
 '제목 기둥': [('제목', 'title', 0, 48, 48, 270, 210, 34, True, '왼쪽에 네다섯 줄로 세우는 제목'), ('풀이', 'body', 15, 48, 300, 262, 190, 17, False, '풀이'), ('단위', 'body', 12, 372, 50, 540, 20, 14, False, '단위', 'tx2'), ('차트', 'chart', 14, 372, 84, 540, 330, 14, False, '차트'), SR],
 '문장': [('제목', 'title', 0, 120, 140, 760, 140, 46, False, '넘어가는 한 문장'), ('받치는 줄', 'body', 15, 120, 318, 700, 70, 21, False, '받치는 줄', 'tx2')],
 '그림 아래 제목': [('단위', 'body', 12, 48, 34, 700, 20, 14, False, '단위', 'tx2'), ('차트', 'chart', 14, 48, 60, 864, 290, 14, False, '차트'), ('제목', 'title', 0, 48, 404, 864, 88, 32, True, '그림이 먼저, 제목은 아래에'), SR],
 '다리': [('제목', 'title', 0, 48, 34, 864, 40, 30, True, '한 줄 제목'), ('단위', 'body', 12, 48, 82, 864, 20, 14, False, '단위', 'tx2'), ('차트', 'chart', 14, 48, 108, 864, 286, 14, False, '차트'), SR],
 '옆판': [('제목', 'title', 0, 40, 48, 262, 190, 34, True, '판 안의 제목', 'bg1'), ('풀이', 'body', 15, 40, 300, 256, 190, 17, False, '풀이', 'bg1'), ('단위', 'body', 12, 388, 50, 524, 20, 14, False, '단위', 'tx2'), ('차트', 'chart', 14, 388, 78, 524, 414, 14, False, '차트'), ('출처', 'body', 13, 388, 508, 480, 16, 11, False, '출처', 'tx2')],
 '맺는 표': [('제목', 'title', 0, 48, 40, 864, 56, 42, True, '다음에 할 일 한 줄'), ('표', 'tbl', 14, 48, 124, 864, 360, 16, False, '표'), SR]})
# 옆판의 짙은 바탕은 배치에 둔다
ly = D.L['옆판'].shapes._spTree
ly.insert(2, parse_xml(f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="80" name="옆판 바탕"/><p:cNvSpPr/><p:nvPr userDrawn="1"/></p:nvSpPr><p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{E(340)}" cy="{E(540)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:schemeClr val="accent1"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="ko-KR"/></a:p></p:txBody></p:sp>'))


def full(c):                                              # 그림 영역을 틀에 꽉 맞춘다(아래 표의 열과 막대를 맞추려고)
    pa = c._chartSpace.chart.plotArea
    for l in pa.findall(qn('c:layout')): pa.remove(l)
    pa.insert(0, parse_xml('<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0"/><c:y val="0"/><c:w val="1"/><c:h val="1"/></c:manualLayout></c:layout>'))

def chart(z, kind, cats, series, lo, hi, gap, desc, fmt='0.0', overlap=None, size=15, name='차트', fit=False):
    cd = CategoryChartData(number_format=fmt); cd.categories = cats
    for n, v in series: cd.add_series(n, v)
    ph = next(q for q in z.placeholders if q.placeholder_format.idx == 14)
    g = ph.insert_chart(kind, cd); g.name = name; alt(g, desc); c = g.chart
    c.has_legend = c.has_title = False; c.font.size = Pt(size); c.font.color.theme_color = THEME['ink']
    v = c.value_axis; v.visible = False; v.has_major_gridlines = False; v.minimum_scale, v.maximum_scale = lo, hi
    a = c.category_axis; a.has_major_gridlines = False; a.major_tick_mark = -4142; a.format.line.color.theme_color = THEME['soft']
    p = c.plots[0]; p.gap_width = gap
    if overlap is not None: p.overlap = overlap
    if fit: a.tick_label_position = TL.NONE; full(c)
    return c

def fill(o, col):
    o.format.fill.solid(); paint(o.format.fill.fore_color, col)

def labels(s, size, col, pos, bold=True, fmt='0.0'):
    d = s.data_labels; d.show_value = True; d.number_format = fmt; d.number_format_is_linked = False; d.position = pos
    d.font.size = Pt(size); d.font.bold = bold; paint(d.font.color, col)

def table(z, name, x, y, cols, rows, heights, desc, ph=True):
    """rows의 칸 = (글, {size,color,bold,fill}) 또는 글. 밑줄만 긋는다."""
    if ph:
        q = next(q for q in z.placeholders if q.placeholder_format.idx == 14); g = q.insert_table(len(rows), len(cols))
    else: g = z.shapes.add_table(len(rows), len(cols), E(x), E(y), E(sum(cols)), E(sum(heights)))
    g.left, g.top, g.width, g.height = E(x), E(y), E(sum(cols)), E(sum(heights)); g.name = name; alt(g, desc); t = g.table
    pr = t._tbl.tblPr
    for k in list(pr.attrib): del pr.attrib[k]
    pr.set('firstRow', '1')
    for e in list(pr): pr.remove(e)
    for c, w in zip(t.columns, cols): c.width = E(w)
    for r, h in zip(t.rows, heights): r.height = E(h)
    for i, row in enumerate(rows):
        for j, cell in enumerate(row):
            s, o = cell if isinstance(cell, tuple) else (cell, {})
            k = t.cell(i, j); k.margin_top = k.margin_bottom = E(2); k.margin_left = E(o.get('pad', 0)); k.margin_right = E(o.get('padr', 6)); k.vertical_anchor = AN.MIDDLE
            rich(k.text_frame, s, o.get('size', 16), o.get('color', 'ink'), o.get('bold', False), o.get('align', AL.LEFT), 1.15)
            tc = k._tc.get_or_add_tcPr()
            for e in ('L', 'R', 'T'): tc.append(parse_xml(f'<a:ln{e} {NS} w="0"><a:noFill/></a:ln{e}>'))
            lw = o.get('line', .75)
            tc.append(parse_xml(f'<a:lnB {NS} w="{E(lw)}">' + (f'<a:solidFill><a:schemeClr val="{o.get("lc", "accent3")}"/></a:solidFill>' if lw else '<a:noFill/>') + '</a:lnB>'))
            tc.append(parse_xml(f'<a:solidFill {NS}><a:schemeClr val="{o["fill"]}"/></a:solidFill>' if o.get('fill') else f'<a:noFill {NS}/>'))
    return t

C = lambda t, **o: (t, {'align': AL.CENTER, 'padr': 0, **o})

# 1 ─ 바뀐 것부터
V = F['2026년 3분기 비교표(원문 그대로)']['표']
z = D.slide('표로 여는 장', {0: '영업이익은 22.8조 원 늘었는데\n순이익은 54.1조 원 줄었다', 14: None, 15: '먼저 영업을 두 장, 그다음 순이익이 줄어든 이유를 세 장으로 봅니다.', 13: SRC},
 '다들 실적 발표는 보셨으니 바뀐 것만 말씀드리겠습니다. 영업이익은 지난 분기 60.5조에서 83.3조로 22.8조 늘었습니다. 순이익은 93.9조에서 39.8조로 54.1조 줄었습니다. 두 숫자가 반대로 간 이유가 오늘 이야기의 절반입니다.')
Rr = AL.RIGHT; hd = {'size': 14, 'color': 'soft', 'line': 1.5, 'lc': 'tx1'}
def row(k, name, last=False):
    v = V[k]; pct = '률' in k; u = lambda s: s if pct else f"{int(s.replace(',', ''))/10000:.1f}조"
    sg = lambda s: s.replace('-', '−') if s.startswith('-') else '+' + s
    dn = v['전분기 대비'].startswith('-'); hot = k in ('영업이익', '당기순이익')
    return [(name, {'size': 20, 'bold': hot}), (u(v['이번']), {'size': 24, 'bold': True, 'align': Rr}), (u(v['전분기']), {'size': 20, 'color': 'soft', 'align': Rr}),
            (sg(v['전분기 대비']), {'size': 32 if hot else 24, 'bold': True, 'color': 'a2' if dn else 'a1', 'align': Rr}), (sg(v['전년 동기 대비']), {'size': 20, 'color': 'soft', 'align': Rr})]
table(z, '3분기 비교표', 48, 146, [190, 160, 160, 180, 174],
      [[('', hd)] + [(h, {**hd, 'align': Rr}) for h in ('26년 3분기', '26년 2분기', '지난 분기보다', '지난해 3분기보다')],
       row('매출액', '매출'), row('영업이익', '영업이익'), row('영업이익률', '영업이익률'), row('당기순이익', '순이익')], [34, 64, 68, 64, 68], '매출, 영업이익, 영업이익률, 순이익을 지난 분기와 지난해 같은 분기에 견준 표')

# 2 ─ 막대를 표의 열 위에
z = D.slide('막대와 큰 수', {0: '매출 증가율은 32%로 낮아졌지만 이익률은 80%까지 올랐다', 12: '분기 매출, 조 원', 14: None, 16: '80%', 15: [[('영업이익률', {'bold': True})], '지난 분기 76%,\n지난해 3분기 47%였다.'], 13: SRC + ' 증가율은 발표 값으로 계산.'},
 '매출은 100조를 넘었다는 말보다 증가율을 보시면 좋겠습니다. 60%, 51%, 32%로 두 분기째 낮아졌습니다. 그런데 영업이익률은 한 번도 꺾이지 않고 80%까지 왔습니다.')
c = chart(z, X.COLUMN_CLUSTERED, QN, [('매출', [jo(v) for v in REV])], 0, 116, 24, '다섯 분기 매출. 24.4, 32.8, 52.6, 79.3, 104.6조 원', fit=True)
s = c.plots[0].series[0]; fill(s, 'a3'); fill(s.points[4], 'a1'); labels(s, 20, 'ink', LP.OUTSIDE_END)
gr = ['–'] + [f'+{(REV[i]/REV[i-1]-1)*100:.0f}%' for i in range(1, 5)]
table(z, '분기별 비율', 48, 368, [120]*5 + [264],
      [[C(q, size=15, bold=i == 4, line=0) for i, q in enumerate(QN)] + [('', {'line': 0})],
       [C(g, size=20, bold=i in (2, 4), color='a1' if i in (2, 4) else 'soft') for i, g in enumerate(gr)] + [('매출 증가율(지난 분기보다)', {'size': 14, 'color': 'soft', 'pad': 10})],
       [C(f"{q['영업이익률']['값']}%", size=20, bold=i == 4, color='a1' if i == 4 else 'soft') for i, q in enumerate(Q)] + [('영업이익률', {'size': 14, 'color': 'soft', 'pad': 10})]], [28, 46, 42], '막대와 같은 열에 놓은 매출 증가율과 영업이익률', ph=False)

# 3 ─ 왼쪽 제목 기둥
z = D.slide('제목 기둥', {0: '늘어난 매출\n100원 가운데\n90원이\n영업이익으로\n남았다', 14: None, 12: [[('지난 분기보다 늘어난 금액, 조 원     ', {}), ('■ ', {'color': 'a3'}), ('매출   ', {}), ('■ ', {'color': 'a1'}), ('영업이익', {})]],
  15: ['매출이 25.3조 원 늘 때 영업이익은 22.8조 원 늘었다.', '2분기에는 100원에 86원이었으니 매출이 덜 늘었어도 남긴 비율은 올랐다.'], 13: SRC + ' 증가액은 계산.'},
 '이익률이 왜 계속 오르는지 보여 주는 장입니다. 새로 늘어난 매출만 떼어 보면 100원에 90원이 영업이익이 됐습니다. 앞선 분기는 93원, 93원, 86원이었습니다. 전체 이익률 80%보다 높으니 평균이 계속 올라갑니다.')
c = chart(z, X.COLUMN_CLUSTERED, QN[1:], [('늘어난 매출', [jo(v) for v in dR]), ('늘어난 영업이익', [jo(v) for v in dO])], 0, 29, 45, '분기마다 늘어난 매출과 영업이익. 26년 3분기는 25.3조와 22.8조 원', overlap=0, size=15, fit=True)
C3 = [135]*4
table(z, '100원에 남긴 돈', 372, 416, C3, [[C(q, size=15, bold=i == 3, line=0) for i, q in enumerate(QN[1:])], [C(f'100원에 {o/r*100:.0f}원', size=18, bold=i == 3, color='a1' if i == 3 else 'soft', line=0) for i, (r, o) in enumerate(zip(dR, dO))]], [30, 38], '늘어난 매출 100원에 영업이익으로 남은 돈. 93, 93, 86, 90원', ph=False)
for s, col in zip(c.plots[0].series, ('a3', 'a1')): fill(s, col); labels(s, 17, 'ink', LP.OUTSIDE_END)

# 4 ─ 문장
z = D.slide('문장', {0: [[('그런데 순이익은\n영업이익의 ', {}), ('절반이 안 된다', {'bold': True, 'color': 'a2'})]], 15: '영업이익 83.3조 원에 순이익 39.8조 원.\n지난 분기에는 거꾸로 순이익이 33.4조 원 더 많았다.'},
 '여기서 잠깐 멈춥니다. 영업은 좋았습니다. 그런데 순이익은 영업이익의 48%입니다. 지난 분기에는 순이익이 영업이익보다 많았습니다. 무엇이 뒤집혔는지 보겠습니다.', bg='pale')

# 5 ─ 그림 먼저, 제목은 아래
z = D.slide('그림 아래 제목', {12: '순이익에서 영업이익을 뺀 값(영업외손익과 법인세를 합친 것), 조 원', 14: None, 0: '영업 바깥에서 2분기에는 33.4조 원이 더해졌고\n3분기에는 43.6조 원이 빠졌다', 13: SRC + ' 차이는 계산.'},
 '영업이익과 순이익 사이에 있는 돈만 떼어 그렸습니다. 지난해 3분기부터 올해 1분기까지는 4조 안쪽이었습니다. 2분기에 33.4조가 더해졌다가 3분기에 43.6조가 빠졌습니다. 순이익이 준 데에는 3분기가 나빴던 것과 2분기가 유난히 좋았던 것이 함께 들어 있습니다.')
c = chart(z, X.COLUMN_CLUSTERED, QN, [('영업 바깥', [jo(v) for v in GAP])], -52, 42, 40, '영업이익과 순이익의 차이. +1.2, −3.9, +2.7, +33.4, −43.6조 원', fmt='+0.0;−0.0', size=15, fit=True)
table(z, '분기 이름', 48, 356, [172.8]*5, [[C(q, size=15, bold=i > 2, line=0) for i, q in enumerate(QN)]], [28], '막대마다 분기 이름', ph=False)
s = c.plots[0].series[0]; s.invert_if_negative = False; fill(s, 'a3'); labels(s, 20, 'ink', LP.OUTSIDE_END, fmt='+0.0;−0.0'); fill(s.points[3], 'a1'); fill(s.points[4], 'a2')

# 6 ─ 다리
z = D.slide('다리', {0: '빠진 돈의 절반 남짓은 보유 투자자산 평가손실이다', 12: '26년 3분기 영업이익에서 순이익까지, 조 원', 14: None,
  13: '자료: SK하이닉스 뉴스룸, 비즈워치 2026.10.28 보도. 회사 보도자료에는 영업외손익과 법인세 내역이 없다. 계산은 두 자료의 값을 빼고 더한 것.'},
 '43.6조 가운데 22.9조가 보유 투자자산 평가손실, 11.6조가 외환 손실입니다. 이 둘은 회사 보도자료가 아니라 비즈워치 보도에 나온 값입니다. 법인세 등 10.9조는 보도 값을 넣어 거꾸로 계산한 것이라 확정 값이 아닙니다.')
steps = [('영업이익', OP[4]), ('투자자산 평가손실', INV), ('외환 손실', FX), ('그 밖의 영업외이익', ETC), ('법인세 등', TAX), ('순이익', NI[4])]
base, bar, lv, cur = [], [], [], 0
for i, (n, v) in enumerate(steps):
    if i in (0, 5): base.append(0); bar.append(jo(v)); cur = v
    else: base.append(jo(min(cur, cur + v))); bar.append(jo(abs(v))); cur += v
    lv.append(jo(cur))
assert abs(lv[4] - jo(NI[4])) < 1e-9
c = chart(z, X.COLUMN_STACKED, [n for n, _ in steps], [('받침', base), ('금액', bar), ('이름표', [14]*6)], 0, 101, 38, '83.3조에서 평가손실 22.9, 외환 손실 11.6, 법인세 등 10.9가 빠지고 1.9가 더해져 39.8조가 되는 다리', overlap=100, fit=True)
b, m, t = c.plots[0].series
for s in (b, t): s.format.fill.background(); s.format.line.fill.background()
for i, col in enumerate(('a1', 'a2', 'a2', 'a3', 'a2', 'a1')): fill(m.points[i], col)
for i, (n, v) in enumerate(steps):
    dl = t.points[i].data_label; dl.position = LP.INSIDE_BASE; words = f1(v) if i in (0, 5) else ('+' if v > 0 else '−') + f1(abs(v))
    dl.font.size = Pt(28 if i in (0, 1, 5) else 22); dl.font.bold = True; paint(dl.font.color, 'a2' if i == 1 else 'ink')
    dl._dLbl.find(qn('c:idx')).addnext(parse_xml(f'<c:numFmt xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" formatCode="&quot;{words}&quot;" sourceLinked="0"/>'))      # 이름표 막대의 값 대신 보일 글
W, bw = 864 / 6, 864 / 6 / 1.38; yy = lambda v: 108 + 286 * (1 - v / 101)
for i in range(5): line(z, f'이음선 {i+1}', 48 + W*i + (W+bw)/2, yy(lv[i]), 48 + W*(i+1) + (W-bw)/2, yy(lv[i]), 'soft', 1, dash='dash')
who = ['회사 발표', '비즈워치 보도', '비즈워치 보도', '계산', '계산', '회사 발표']
table(z, '항목과 근거', 48, 398, [144]*6, [[C(n, size=16, bold=True, line=0) for n, _ in steps], [C(w, size=14, color='soft', line=0) for w in who]], [44, 28], '막대마다 항목 이름과 숫자의 출처', ph=False)

# 7 ─ 끝까지 닿는 옆판
A, B = F['현금과 차입금']['2026년 2분기 말'], F['현금과 차입금']['2026년 3분기 말']; K = ['현금성 자산', '차입금', '순현금']
assert round(B['순현금']['값'] - A['순현금']['값'], 1) == 29.3
z = D.slide('옆판', {0: '순이익은\n줄었어도\n순현금은\n29.3조 원\n늘었다', 14: None, 12: [[('분기 말 잔액, 조 원     ', {}), ('■ ', {'color': 'a3'}), ('2분기 말   ', {}), ('■ ', {'color': 'a1'}), ('3분기 말', {})]], 15: ['현금이 26.5조 원 늘고\n빚이 2.8조 원 줄었다.', '줄어든 순이익만 보고 자금 사정이 나빠졌다고 읽으면 틀린다.'], 13: '자료: SK하이닉스 뉴스룸 2026년 2분기, 3분기 실적 발표.'},
 '순이익이 줄었다고 돈이 마른 것은 아닙니다. 현금성 자산은 88조에서 114.5조로, 차입금은 18.6조에서 15.8조로 움직여 순현금이 98.7조가 됐습니다.')
c = chart(z, X.BAR_CLUSTERED, K, [('2분기 말', [A[k]['값'] for k in K]), ('3분기 말', [B[k]['값'] for k in K])], 0, 132, 55, '현금성 자산 88.0에서 114.5, 차입금 18.6에서 15.8, 순현금 69.4에서 98.7조 원', overlap=-6, size=17)
c.category_axis.reverse_order = True
for s, col in zip(c.plots[0].series, ('a3', 'a1')): fill(s, col); labels(s, 20, 'ink', LP.OUTSIDE_END)

# 8 ─ 다음 분기에 볼 것
z = D.slide('맺는 표', {0: '4분기 보고는 영업과 영업 바깥을 나누자', 14: None, 13: SRC + ' −43.6조 원은 계산.'},
 '제안은 하나입니다. 다음 분기부터 순이익 한 줄로 묶지 말고 영업과 영업 바깥을 나눠 보고하겠습니다. 오늘 정해 주시면 분기보고서가 나오는 대로 평가손실과 외환, 법인세를 회사 값으로 바꿔 놓겠습니다.')
P = lambda t, col='a1': (t, {'size': 30, 'bold': True, 'color': col, 'align': AL.CENTER, 'fill': 'bg2', 'padr': 0, 'lc': 'bg1', 'line': 2})
N = lambda t: (t, {'size': 20, 'bold': True}); M = lambda t: (t, {'size': 17, 'pad': 24})
h2 = {'size': 14, 'color': 'soft', 'line': 0}
table(z, '4분기에 볼 것', 48, 116, [210, 190, 464],
      [[('볼 것', h2), ('3분기 값', {**h2, 'align': AL.CENTER, 'padr': 0}), ('4분기에 확인할 것', {**h2, 'pad': 24})],
       [N('매출 증가율'), P('32%'), M('60%, 51%, 32%로 낮아졌다. 한 번 더 낮아지는가.')],
       [N('영업이익률'), P('80%'), M('네 분기 연달아 올랐다. 매출이 덜 늘어도 버티는가.')],
       [N('영업 바깥'), P('−43.6조', 'a2'), M('평가손실, 외환, 법인세를 분기보고서의 회사 값으로 바꾼다.')],
       [N('확정 여부'), P('잠정'), M('회계검토가 끝난 값이 나오면 이 자료의 숫자와 맞춰 본다.')]], [30, 82, 82, 82, 82], '4분기에 볼 네 가지와 3분기 값, 확인할 것')
D.save('deck.pptx')
