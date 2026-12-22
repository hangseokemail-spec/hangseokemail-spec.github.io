# 말해 주는 사람 없이 혼자 읽는다. 아이패드 세로(3:4, 720x960pt). 쪽마다 '얼마나 확인됐나'를 적는다.
import math, random
from bones import *
from pptx.chart.data import XyChartData, CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE as X, XL_LABEL_POSITION as LP
B = lambda x, y, w, h, i=12: ('본문', 'body', i, x, y, w, h, 16.5, False, '본문', 'tx1')
ST = lambda x, y, w: ('확인된 정도', 'body', 11, x, y, w, 20, 13, True, '얼마나 확인됐나', 'accent1')
SR = ('출처', 'body', 13, 54, 902, 560, 32, 10.5, False, '출처', 'tx2')
D = Deck({'dk1': '1B1D1C', 'lt1': 'FFFFFF', 'dk2': '666C69', 'lt2': 'E6EBE8', 'accent1': '0A6A4C', 'accent2': 'C23B22', 'accent3': '8FB8A6', 'accent4': 'B4BBB7'}, {
 '첫 쪽': [('제목', 'title', 0, 54, 54, 612, 200, 54, True, '글 전체의 답'), B(54, 474, 396, 250), SR],
 '근거와 차트': [('제목', 'title', 0, 54, 54, 612, 84, 32, True, '주장'), ST(54, 146, 612), B(54, 186, 380, 300), SR],
 '차트 먼저': [('제목', 'title', 0, 54, 480, 612, 84, 32, True, '주장'), ST(54, 572, 612), B(54, 612, 294, 270), B(372, 612, 294, 270, 14), SR],
 '넓은 그림': [('제목', 'title', 0, 54, 54, 500, 124, 32, True, '주장'), ST(54, 186, 612), B(54, 650, 400, 230), SR],
 '세 줄': [('제목', 'title', 0, 54, 54, 612, 44, 32, True, '주장'), B(54, 108, 612, 76), ST(54, 872, 612), SR],
 '표': [('제목', 'title', 0, 54, 54, 612, 84, 32, True, '주장'), ST(54, 146, 612), B(54, 184, 612, 100), SR],
 '마주 보기': [('제목', 'title', 0, 54, 54, 612, 44, 32, True, '주장'), B(54, 108, 612, 52), SR],
 '끝': [('제목', 'title', 0, 54, 54, 612, 130, 44, True, '남는 말'), B(54, 210, 612, 100)]}, num=(642, 916))
D.p.slide_width, D.p.slide_height = E(720), E(960)
def note(z, y, head, body, x=462, w=204, h=100): text(z, '풀이 ' + head, x, y, w, h, [[(head, {'bold': True, 'color': 'a1'})], body], 12.5, 'soft', sp=1.3)
def full(c, box=(0, 0, 1, 1)):
    c._chartSpace.chart.plotArea.insert(0, parse_xml('<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="%s"/><c:y val="%s"/><c:w val="%s"/><c:h val="%s"/></c:manualLayout></c:layout>' % box))
def base(c, sz=13):
    c.has_legend = False; c.has_title = False; c.font.size = Pt(sz); c.font.name = 'Pretendard'; paint(c.font.color, 'ink')

# ── 1
z = D.slide('첫 쪽', {0: '잠든 뇌는\n낮의 기억을\n되풀이해 굳힌다', 12: ['낮에 겪은 일은 뇌의 두 곳, 해마와 겉질에 함께 적힌다. 깊은 잠이 들면 해마가 그 일을 짧게 되풀이하고, 느린 물결과 방추파와 잔물결이 겹치는 순간에 기억이 겉질에 자리 잡는다고 본다.', '되풀이는 쥐에서, 겹침은 사람에게서 직접 잰 것이다. 자리를 잡는다는 부분은 가장 널리 쓰이는 설명이고, 아직 다투는 대목도 있다. 이 글은 둘을 갈라서 적었다.'], 13: '2026년 12월 22일에 확인한 논문 초록과 전문을 바탕으로 썼다. 가운데 물결은 느린 물결을 본뜬 그림이다.'},
 '혼자 읽는 자료라 발표하지 않는다. 메일로 보낼 때는 첫 쪽 두 문단을 본문에 옮겨 적는다.')
f = lambda x: 352 - 62*math.sin(x/720*2*math.pi*2.25 + .6) - 16*math.sin(x/720*2*math.pi*5 + 1)
top = [(i*4, f(i*4)) for i in range(181)]
poly(z, '느린 물결', top + [(720, 442), (0, 442)], 'a1', None, alt='쪽을 가로지르는 느린 물결')
sp = [(300 + i*.5, f(300+i*.5) - 0 + 13*math.sin(i*.5/5.2)*math.sin(math.pi*i/240)) for i in range(241)]
for i, (q, p) in enumerate([('얼마나 덜 잊나', 2), ('밤은 어떻게 흘러가나', 3), ('무엇이 되풀이되나', 4), ('언제 굳는다고 보나', 5), ('어떻게 확인했나', 6), ('아직 모르는 것은', 7), ('무엇을 하면 되나', 8)]):
    y = 470 + i*52
    line(z, f'차례 줄 {p}', 486, y+40, 666, y+40, 'pale', 1)
    t = text(z, f'차례 {p}', 486, y+6, 158, 24, q, 14.5); text(z, f'차례 쪽 {p}', 640, y+6, 26, 24, str(p), 14.5, 'a1', True, AL.RIGHT)
text(z, '한 줄 당부', 54, 790, 400, 60, [[('2~6쪽의 작은 초록 글씨는 ', {}), ('그 주장이 얼마나 확인됐는지', {'bold': True, 'color': 'a1'}), ('를 뜻한다. 바쁘면 제목과 초록 글씨만 읽어도 된다.', {})]], 13, 'soft', sp=1.4)

# ── 2
z = D.slide('근거와 차트', {0: '자고 나면 덜 잊는다.\n다만 차이는 보통이거나 작다', 11: '사람에게서 되풀이해 확인됐다', 12: ['같은 시간을 깨어서 보낸 사람보다 자고 난 사람이 덜 잊는다. 논문 177편을 모은 분석에서 그 차이는 0.44였다. 좋은 결과가 더 잘 발표되는 치우침을 바로잡자 0.28로 줄었다.', '밤을 새운 쪽도 따로 분석됐다. 배운 뒤에 새우면 배운 것을 지키는 힘이 0.28만큼, 배우기 전에 새우면 새로 외우는 힘이 0.62만큼 떨어졌다. 시험 전날의 밤샘은 다음 날 배울 것까지 깎아 먹는 셈이다.'], 13: 'Berres·Erdfelder 2021, Newbury 외 2021(배운 뒤 1,616명, 배우기 전 927명), 모두 Psychological Bulletin. 가로 선은 95% 범위. Newbury의 저자들도 발표 치우침이 있고 표본이 작다고 적었다.'},
 '숫자 0.277과 0.621은 소수 둘째 자리로 줄여 적었다. 앞의 둘은 잠의 이득, 뒤의 둘은 밤샘의 손해라 서로 빼거나 더하지 않는다.')
note(z, 190, '효과 크기', '두 무리의 평균 차이를 점수가 흩어진 정도로 나눈 값. 흔히 0.2쯤이면 작고 0.5쯤이면 보통, 0.8이면 크다고 부른다.', h=110)
note(z, 330, '메타분석', '같은 물음을 다룬 연구 여럿의 결과를 모아 한 값으로 다시 계산하는 방법.')
cd = CategoryChartData(); cd.categories = ['잠의 이득', '치우침을 바로잡은 값', '배운 뒤 밤샘의 손해', '배우기 전 밤샘의 손해']; cd.add_series('효과 크기', (.44, .28, .277, .621))
text(z, '차트 이름', 54, 520, 612, 22, '기억에 미친 효과 크기', 14, 'ink', True)
g = z.shapes.add_chart(X.BAR_CLUSTERED, E(54), E(546), E(612), E(330), cd); g.name = '효과 크기'; alt(g, '잠의 이득 0.44, 바로잡으면 0.28, 배운 뒤 밤샘 0.28, 배우기 전 밤샘 0.62'); c = g.chart; base(c, 14); full(c, (.27, .02, .71, .96))
c.category_axis.reverse_order = True; c.category_axis.format.line.fill.background(); c.category_axis.major_tick_mark = -4142
v = c.value_axis; v.minimum_scale, v.maximum_scale = 0, .8; v.visible = False; v.has_major_gridlines = False
p = c.plots[0]; p.gap_width = 90; p.has_data_labels = True; l = p.data_labels; l.number_format = '0.00'; l.number_format_is_linked = False; l.position = LP.INSIDE_BASE; l.font.size = Pt(22); l.font.bold = True; paint(l.font.color, 'bg')
for i, col in enumerate(('a1', 'a1', 'a2', 'a2')): q = p.series[0].points[i].format.fill; q.solid(); paint(q.fore_color, col)
x0, wd, y0, rh = 54+612*.27, 612*.71, 546+330*.02, 330*.96/4
for i, lo, hi in ((2, .177, .377), (3, .473, .769)):
    y = y0 + rh*(i+.5); line(z, f'95% 범위 {i}', x0+wd*lo/.8, y, x0+wd*hi/.8, y, 'ink', 2)
    for q in (lo, hi): line(z, f'범위 끝 {i} {q}', x0+wd*q/.8, y-7, x0+wd*q/.8, y+7, 'ink', 2)

# ── 3
z = D.slide('차트 먼저', {0: '밤의 절반은 얕은 잠이고,\n깊은 잠은 앞쪽에 몰린다', 11: '잰 값이다. 나이와 잔 시간에 따라 달라진다', 12: '잠은 한 덩어리가 아니다. 얕은 잠에서 깊은 잠으로 내려갔다가 렘수면으로 올라오는 주기가 밤새 되풀이된다. 369명의 6,064주기를 재 보니 한 주기의 가운데값은 96분이었다. 흔히 말하는 90분과 크게 다르지 않다.', 14: '깊은 잠은 앞쪽 주기에 몰리고, 렘수면은 새벽으로 갈수록 길어진다. 그래서 늦게 자고 일찍 일어나면 네 단계가 똑같이 줄지 않는다. 이 글의 주인공은 깊은 잠이다. 다음 쪽의 되풀이가 여기서 일어난다.', 13: '비율: Kishi 외 2017, Garg 외 2026(대학생 52명), USC 오스트로 위키의 값을 모두 덮는 범위. 끝값을 더해도 100%가 되지 않는다. 주기: Cajochen 외 2024. 앞뒤 몰림: USC 오스트로 위키.'},
 '한 값이 아니라 범위로 그린 이유: 세 자료의 나이와 판독 기준이 달라 하나로 못 박을 수 없다.')
text(z, '차트 이름', 54, 54, 612, 22, '하룻밤 잠에서 차지하는 비율', 14, 'ink', True)
R = [('얕은 잠 1단계', 2, 5), ('얕은 잠 2단계', 43, 55), ('깊은 잠', 13, 28), ('렘수면', 19, 25)]
cd = CategoryChartData(); cd.categories = [r[0] for r in R]; cd.add_series('아래 끝', [r[1] for r in R]); cd.add_series('범위', [r[2]-r[1] for r in R])
g = z.shapes.add_chart(X.COLUMN_STACKED, E(54), E(84), E(612), E(360), cd); g.name = '단계별 비율'; alt(g, '1단계 2~5%, 2단계 43~55%, 깊은 잠 13~28%, 렘수면 19~25%'); c = g.chart; base(c, 15); full(c, (0, .02, 1, .88))
v = c.value_axis; v.minimum_scale, v.maximum_scale = 0, 60; v.visible = False; v.has_major_gridlines = False
c.category_axis.major_tick_mark = -4142; paint(c.category_axis.format.line.color, 'a4')
p = c.plots[0]; p.gap_width = 60; p.overlap = 100; p.series[0].format.fill.solid(); paint(p.series[0].format.fill.fore_color, 'pale')
for i in range(4): q = p.series[1].points[i].format.fill; q.solid(); paint(q.fore_color, 'a1' if i == 2 else 'a4')
for i, (n, lo, hi) in enumerate(R):
    text(z, f'값 {n}', 54+153*i, 84+360*(.02+.88*(1-hi/60))-36, 153, 32, f'{lo}~{hi}%', 24, 'a1' if i == 2 else 'ink', True, AL.CENTER, AN.BOTTOM, 1)

# ── 4  시간 비율을 그대로 그린다: 2초 : 100ms = 20 : 1
z = D.slide('넓은 그림', {0: '낮에 켜진 순서가\n깊은 잠에서 약 20배\n빠르게 다시 켜진다', 11: '쥐에서 확인됐다. 사람의 값이 아니다', 12: ['쥐가 길을 달리면 자리마다 다른 해마 세포가 차례로 켜진다. 1994년 연구는 그때 함께 켜진 세포들이 뒤이은 잠에서도 함께 켜지는 것을 보았다. 2002년 연구는 순서까지 같다는 것을 밝혔다.', '한 번의 되풀이는 약 0.1초다. 위 그림은 그 비율을 지켜 그렸다. 낮의 2초가 잠에서는 세로 띠 하나만큼으로 줄어든다. 잠이 이어지면 이 되풀이는 차츰 뜸해졌다.'], 13: 'Wilson·McNaughton 1994, Science(쥐 3마리). Lee·Wilson 2002, Neuron. 세포 다섯과 켜진 때는 지어낸 예이고, 낮과 잠의 길이 비율만 논문의 값이다.'},
 '낮의 2초는 0.1초에 20을 곱한 값이다.')
gx, gw = 132, 534
for lab, y in (('낮에\n달릴 때', 240), ('뒤이은\n깊은 잠', 440)):
    text(z, '때 ' + lab.replace('\n', ' '), 54, y+40, 74, 50, lab, 14, 'ink', True)
    for k in range(5): line(z, f'세포 줄 {y} {k+1}', gx, y+30*k+15, gx+gw, y+30*k+15, 'pale', 1)
def ticks(y, x, w, col, lw):
    for k in range(5):
        for j in range(4): px = x + w*(k*.2 + .03 + j*.045); line(z, f'켜짐 {y} {k+1}-{j+1}', px, y+30*k+4, px, y+30*k+26, col, lw)
ticks(240, gx, gw, 'ink', 3)
sx, sw = gx+gw*.44, gw/20
shape(z, '되풀이 띠', S.RECTANGLE, sx, 436, sw, 158, 'a3', None, alt='약 0.1초짜리 되풀이')
ticks(440, sx, sw, 'a1', 1)
line(z, '낮 길이', gx, 402, gx+gw, 402, 'ink', 1.5); text(z, '낮 길이 이름', gx+gw-200, 406, 200, 20, '2초', 13, 'ink', True, AL.RIGHT)
text(z, '되풀이 길이', sx+sw+12, 566, 200, 26, '약 0.1초', 18, 'a1', True)
note(z, 654, '해마', '귀 안쪽 깊은 곳에 있는 굽은 부분. 새 일을 빨리 적지만 잠깐만 맡는다.', 490, 176)
note(z, 756, '겉질', '뇌의 바깥층. 천천히 배우고 오래 맡는다. 낮에도 해마와 함께 적는다.', 490, 176)

# ── 5 세 물결
z = D.slide('세 줄', {0: '세 물결이 겹칠 때 굳는다고 본다', 12: '느린 물결의 오르막에 방추파가 올라타고, 방추파의 골마다 해마의 잔물결이 들어간다. 이때 기억이 겉질에 자리 잡는다고 본다. 세로로 옅게 칠한 때가 그 순간이다.', 11: '겹침은 사람의 뇌 안에서 쟀다. 그때 기억이 옮겨 간다는 것은 저자도 가설이라고 적었다', 13: 'Staresina 외 2015, Nature Neuroscience(뇌전증 환자 12명). 방추파: Purcell 외 2017(11,630명). 파형은 빠르기만 맞춘 모식도이고 높이는 견줄 수 없다.'},
 '방추파의 빠르기는 논문마다 경계가 달라 10~16Hz 안에서 흔들린다. 오르막에 맞는 것은 빠른 방추파뿐이다(Mölle 외 2011).')
T = 2.4; so = lambda t: -math.cos(2*math.pi*.75*t); c0 = (.36, 1.69)
def env(t, w=.30): return sum(math.exp(-((t-a-.18)/w*2)**2) for a in c0)
def spin(t): return env(t)*math.sin(2*math.pi*13*t)
def rip(t):
    s = math.sin(2*math.pi*13*t); return (max(0, -s)**4)*env(t, .22)*math.sin(2*math.pi*90*t)
CWX, CW = 54, 400
for a in c0: shape(z, f'겹친 때 {a}', S.RECTANGLE, CWX+CW*(a+.18-.22)/T, 200, CW*.44/T, 640, 'pale', None, alt='세 물결이 겹친 때')
for i, (nm, fn, n, col, lw, hz, tx) in enumerate([('느린 물결', so, 300, 'ink', 2.5, '1초에 약 0.75번', '겉질 전체가 함께 쉬었다가 함께 켜진다. 오르막은 세포가 켜질 채비를 하는 때다.'), ('방추파', spin, 900, 'a1', 1.75, '1초에 11~15번', '0.5초에서 2초쯤 이어지는 짧은 떨림. 부풀었다 잦아드는 모양이 실패를 닮아 붙은 이름이다.'), ('해마 잔물결', rip, 2600, 'a2', 1, '1초에 80~100번', '해마에서 나오는 아주 빠른 떨림. 낮의 일이 되풀이되는 때로 본다. 쥐에서는 약 200번이다.')]):
    y = 204 + i*214; cd = XyChartData(); s = cd.add_series(nm)
    for k in range(n): t = T*k/(n-1); s.add_data_point(round(t, 5), round(fn(t), 4))
    g = z.shapes.add_chart(X.XY_SCATTER_LINES_NO_MARKERS, E(CWX), E(y), E(CW), E(204), cd); g.name = nm; alt(g, f'{nm} 모식도, {hz}'); c = g.chart; base(c); full(c)
    for ax, lo, hi in ((c.value_axis, -1.25, 1.25), (c.category_axis, 0, T)): ax.minimum_scale, ax.maximum_scale = lo, hi; ax.visible = False; ax.has_major_gridlines = False
    q = c.plots[0].series[0]; q.smooth = False; q.format.line.width = Pt(lw); paint(q.format.line.color, col)
    text(z, f'{nm} 설명', 478, y+26, 188, 150, [[(nm, {'size': 20, 'bold': True, 'color': col})], [(hz, {'size': 14, 'bold': True})], [(tx, {'color': 'soft'})]], 13, 'ink', sp=1.35)
line(z, '1초 자', CWX, 846, CWX+CW/T, 846, 'ink', 2); text(z, '1초 이름', CWX+CW/T+8, 837, 60, 18, '1초', 12.5, 'ink', True)

# ── 6 표
z = D.slide('표', {0: '되풀이를 막으면 나빠지고,\n도우면 좋아졌다', 11: '원인을 직접 건드린 실험이다. 넷 가운데 셋은 쥐와 생쥐에서 했다', 12: '함께 일어난다고 해서 원인인 것은 아니다. 원인인지 알려면 한쪽을 건드려 보아야 한다. 연구자들은 잠든 동안 물결을 막거나, 박자를 맞추거나, 배울 때 맡은 냄새를 다시 맡게 했다.', 13: 'Girardeau 외 2009와 Maingret 외 2016, Nature Neuroscience. Boyce 외 2016과 Rasch 외 2007, Science. 네 논문 모두 초록에서 확인했고, 초록에는 대상 수가 없다.'},
 '표에서 한 줄만 읽는다면 맨 아래, 사람에게 한 실험이다.')
rows = [('누구', '잠든 동안 한 일', '그 뒤의 기억'), ('쥐', '해마 잔물결만 골라 없앴다', '길 찾기를 더 못했다'), ('생쥐', '렘수면 동안 특정 세포의 활동을 껐다', '기억이 제대로 굳지 않았다'), ('쥐', '잔물결, 느린 파, 방추파의 박자를 맞췄다', '다음 날 더 잘 떠올렸다'), ('사람', '배울 때 맡은 냄새를 깊은 잠에 다시 풍겼다', '외운 것이 더 남았다. 렘수면이나 깨어 있을 때는 효과가 없었다')]
tb = z.shapes.add_table(5, 3, E(54), E(306), E(612), E(400)); tb.name = '실험 넷'; t = tb.table; alt(tb, '잠을 건드린 실험 넷의 대상, 한 일, 결과')
tp = t._tbl.tblPr; [tp.remove(q) for q in list(tp)]; tp.set('bandRow', '0'); tp.set('firstRow', '1')
for i, w in enumerate((84, 268, 260)): t.columns[i].width = E(w)
for i, r in enumerate(rows):
    t.rows[i].height = E((34, 80, 80, 80, 126)[i])
    for j, s in enumerate(r):
        q = t.cell(i, j); q.margin_left = E(12 if i == 4 or j else 0) if not (i != 4 and j == 0) else 0; q.margin_right = E(14); q.vertical_anchor = AN.MIDDLE
        last = i == 4; col = 'soft' if i == 0 else 'bg' if last else ('a2' if j == 2 and i < 3 else 'a1' if j == 2 else 'ink')
        rich(q.text_frame, s, 13 if i == 0 else 17 if last else 16, col, i > 0 and j != 1, sp=1.25)
        if last: q.fill.solid(); paint(q.fill.fore_color, 'a1')
        else: q.fill.background()
        pr = q._tc.get_or_add_tcPr(); k = 0
        for side in ('lnL', 'lnR', 'lnT', 'lnB'):
            on = (side == 'lnB' and i < 4) or last; pr.insert(k, parse_xml(f'<a:{side} {NS} w="{9525 if i else 19050}">' + (f'<a:solidFill><a:schemeClr val="{"tx1" if i == 0 else "accent1" if last else "accent4"}"/></a:solidFill>' if on else '<a:noFill/>') + f'</a:{side}>')); k += 1
text(z, '맺음', 54, 740, 612, 130, ['사람 실험이 특히 중요하다. 냄새는 기억을 새로 가르치지 않는다. 배울 때의 단서를 다시 건넸을 뿐인데, 깊은 잠이라는 때를 맞췄을 때만 효과가 있었다.', '다만 좋아진 것은 해마가 맡는, 말로 떠올릴 수 있는 기억이었다. 손에 익히는 기술 같은 기억은 달라지지 않았다.'], 15, 'ink', sp=1.4)

# ── 7 마주 보기
z = D.slide('마주 보기', {0: '아직 결론이 나지 않은 세 가지', 12: '교과서처럼 매끈한 이야기에도 어긋나는 결과가 있다. 왼쪽만 읽으면 과장하게 되고, 오른쪽만 읽으면 앞 쪽의 실험을 놓친다.', 13: '1: Marshall 외 2006, Ngo 외 2013, Henin 외 2019. 2: Helfrich 외 2018, Ackermann 외 2015. 3: Feld·Diekelmann 2015, de Vivo 외 2017, Klinzing 외 2019.'},
 '셋째는 한쪽이 이긴 싸움이 아니라 요즘 종설이 함께 일어난다고 보는 경우다.')
Q = [('느린 물결을 키우면\n기억이 좋아지나', '좋아졌다', '약한 전기나 박자를 맞춘 소리로 느린 물결을 키우자 외운 것이 더 남았다. 2006년과 2013년의 연구다.', '그대로였다', '2019년에 12명과 19명에게 한 두 실험에서는 물결이 커졌는데도 기억은 나아지지 않았다.'),
 ('잘 자는 사람이\n더 잘 기억하나', '그렇다', '52명을 재 보니 느린 물결과 방추파가 잘 맞물리는 사람일수록 밤새 기억이 더 남았다.', '찾지 못했다', '929명에게 그림을 외우게 한 연구에서는 잠과 기억 사이에 뚜렷한 관계가 없었다.'),
 ('자는 동안 신경의 연결은\n굵어지나, 가늘어지나', '굵어진다', '되풀이가 겉질의 연결을 다져서 기억을 오래 남긴다는 설명이다.', '가늘어진다', '생쥐의 시냅스 6,920개를 재 보니 자고 난 뒤 맞닿은 넓이가 약 18% 작았다. 큰 시냅스는 줄지 않았다.')]
for i, (q, a, at, b, bt) in enumerate(Q):
    y = 186 + i*236
    line(z, f'가름 {i+1}', 54, y, 666, y, 'ink', 1.5)
    text(z, f'물음 {i+1}', 54, y+14, 612, 60, q.replace('\n', ' '), 21, 'ink', True)
    for x, h, tx, col in ((54, a, at, 'a1'), (372, b, bt, 'a2')):
        text(z, f'{i+1} {h}', x, y+58, 294, 160, [[(h, {'size': 26, 'bold': True, 'color': col})], tx], 15, 'ink', sp=1.35)

# ── 8 끝
z = D.slide('끝', {0: '외웠으면\n그날 밤은 잔다', 12: '지금까지의 근거로 이 말은 할 수 있다. 밤을 새우면 외운 것을 지키는 힘도, 다음 날 새로 외우는 힘도 떨어진다. 그러나 근거가 받쳐 주지 않는 말도 많다. 아래는 이 글을 옮길 때 지킬 선이다.'},
 '참고 자료의 주소는 facts/수면.json에 있다.', bg='pale')
for x, h, col, L in ((54, '해도 되는 말', 'a1', ['자고 나면 덜 잊는다.', '깊은 잠에 낮의 일이 되풀이된다. 쥐에서 쟀다.', '밤샘은 다음 날 새로 외우는 힘을 더 크게 깎는다.']), (372, '아직 못 하는 말', 'a2', ['깊은 잠을 늘리면 성적이 오른다.', '소리나 전기로 기억력을 키울 수 있다.', '기억이 해마에서 겉질로 옮겨 가는 것을 보았다.'])):
    text(z, h, x, 336, 294, 34, h, 22, col, True)
    for i, s in enumerate(L):
        y = 380 + i*62; line(z, f'{h} 줄 {i+1}', x, y, x+294, y, col, 1); text(z, f'{h} {i+1}', x, y+9, 290, 50, s, 15.5, sp=1.3)
text(z, '자료 이름', 54, 612, 612, 24, '더 읽을 자료', 15, 'ink', True)
text(z, '자료 1', 54, 642, 294, 260, [[('처음 읽는다면', {'bold': True, 'color': 'ink'})], 'Feld·Diekelmann 2015, Frontiers in Psychology. 전문이 무료로 열려 있다.', 'Klinzing 외 2019, Nature Neuroscience. 되풀이와 시냅스 축소를 함께 다룬 종설.', [('반대쪽을 읽는다면', {'bold': True, 'color': 'ink'})], 'Cordi·Rasch 2021, Current Opinion in Neurobiology. 잠의 효과가 생각보다 작고 과제에 따라 다르다고 본다.'], 13, 'soft', sp=1.4)
text(z, '자료 2', 372, 642, 294, 260, [[('숫자를 확인한다면', {'bold': True, 'color': 'ink'})], 'Berres·Erdfelder 2021, Psychological Bulletin. 논문 177편을 모은 분석.', 'Newbury 외 2021, Psychological Bulletin. 밤샘 연구를 모은 분석.', 'Cajochen 외 2024, Sleep Health. 잠의 주기 6,064개를 쟀다.', [('원본은 열지 못한 것', {'bold': True, 'color': 'ink'})], 'Jenkins·Dallenbach 1924. 잠과 망각을 처음 견준 연구로 꼽히지만 다른 논문을 거쳐 읽었다.'], 13, 'soft', sp=1.4)
for z in D.p.slides:
    for b in z.shapes:
        if b.has_text_frame and b.name.startswith(('본문', '맺음', '자료 ')):
            for q in b.text_frame.paragraphs[1:]: q.space_before = Pt(4 if b.name.startswith('자료') else 9)
D.save('deck.pptx')
