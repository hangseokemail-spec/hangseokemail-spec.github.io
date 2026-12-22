# 처음 듣는 고등학생 앞에서. 낮은 노랑, 밤은 남색. 바탕색이 곧 시간이다. 모든 글자 22pt 이상(쪽 높이 4%).
import math, random
from bones import *
from pptx.chart.data import XyChartData, CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE as X, XL_LABEL_POSITION as LP
D = Deck({'dk1': '14203A', 'lt1': 'FFFFFF', 'dk2': '5E5320', 'lt2': 'F2C230', 'accent1': 'FFD84A', 'accent2': 'E4472B', 'accent3': '2C3D63', 'accent4': '9FB0D6'}, {
 '큰 문장': [('제목', 'title', 0, 56, 80, 880, 380, 150, True, '한 문장', 'tx1', 'ctr')],
 '파형': [('제목', 'title', 0, 56, 40, 850, 60, 46, True, '본 것을 한 문장으로')],
 '지도': [('제목', 'title', 0, 56, 56, 300, 220, 46, True, '더해진 한 가지'), ('덧말', 'body', 11, 56, 420, 300, 70, 24, False, '짧은 덧말', 'tx1', 'b')],
 '실험': [('제목', 'title', 0, 56, 400, 850, 100, 46, True, '실험이 말한 것', 'tx1', 'b')],
 '막대': [('제목', 'title', 0, 56, 150, 330, 180, 50, True, '차트의 결론'), ('덧말', 'body', 11, 56, 420, 330, 70, 22, False, '숫자 읽는 법', 'tx1', 'b')]}, num=None)
DAY, NIGHT = 'a1', 'ink'
def go(lay, day, fills, note):
    if not day: fills = {k: (v if isinstance(v, list) and v and isinstance(v[0], tuple) else [(v, {'color': 'bg'})]) for k, v in fills.items()}
    z = D.slide(lay, fills, note, bg=DAY if day else NIGHT); morph(z, 800); return z

# ── 1 물음
go('큰 문장', True, {0: '밤새 외울까?\n외우고 잘까?'},
 '내일이 시험이라고 해 봅시다. 손을 들어 볼까요? 밤새 외운다, 손. 외우고 잔다, 손. (센 수를 칠판에 적어 둔다.) 끝날 때 다시 물어볼게요.')

# ── 2~3 같은 자
def wave(kind, n=900, T=6.0):
    random.seed(7)
    c = [(random.uniform(15, 45), random.uniform(1.5, 4.5), random.uniform(0, 6.3)) for _ in range(9)] if kind == '깸' else [(.8, 72, .4), (1.25, 26, 2.1), (2.0, 9, 1)]
    return [(T*i/(n-1), sum(a*math.sin(2*math.pi*f*T*i/(n-1)+p) for f, a, p in c)) for i in range(n)]
def bare(c, lo, hi, x1):
    c.has_legend = False; c.has_title = False; c.font.size = Pt(22); c.font.name = 'Pretendard'
    for ax, a, b in ((c.value_axis, lo, hi), (c.category_axis, 0, x1)):
        ax.minimum_scale, ax.maximum_scale = a, b; ax.visible = False; ax.has_major_gridlines = False
    c._chartSpace.chart.plotArea.insert(0, parse_xml('<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0"/><c:y val="0"/><c:w val="1"/><c:h val="1"/></c:manualLayout></c:layout>'))
def eeg(z, kind, col, desc):
    cd = XyChartData(); s = cd.add_series(kind)
    for a, b in wave(kind): s.add_data_point(round(a, 4), round(b, 2))
    g = z.shapes.add_chart(X.XY_SCATTER_LINES_NO_MARKERS, 0, E(96), E(960), E(290), cd); g.name = '!!뇌파'; alt(g, desc)
    bare(g.chart, -120, 120, 6); l = g.chart.plots[0].series[0]; l.smooth = False; l.format.line.width = Pt(3); paint(l.format.line.color, col)
for t, kind, col, day, hz, nt in [
 ('깨어 있는 뇌는 잘게 떨려요', '깸', 'ink', True, '1초에 15~60번', '머리에 전극을 붙이면 이런 선이 나옵니다. 여러분 머리에서도 지금 이런 선이 나와요. 오른쪽 아래의 ㄴ 자가 자예요. 가로가 1초, 세로가 100마이크로볼트입니다. 자를 기억해 두세요. (이 선은 강의 표의 빠르기와 크기로 그린 모식도. 표: 컬럼비아 대학 SHP 신경과학 11주차)'),
 ('깊이 잠들면 크게 출렁여요', '깊', 'a1', False, '1초에 0.5~4번', '자는 앞 장과 똑같습니다. 앞뒤로 두 번 넘겨 보인다. 뇌가 꺼졌다면 선이 납작해야겠죠? 그런데 오히려 커졌어요. 수많은 세포가 함께 켜지고 함께 쉬기 때문입니다.')]:
    z = go('파형', day, {0: t}, nt); eeg(z, kind, col, t + ' (뇌파 모식도)')
    c = 'ink' if day else 'bg'
    text(z, '!!빠르기', 56, 462, 500, 50, hz, 36, c, True, anchor=AN.MIDDLE)
    u = 290*100/240; line(z, '!!자 세로', 904, 508-u, 904, 508, c, 4); line(z, '!!자 가로', 744, 508, 904, 508, c, 4)
    text(z, '!!자 높이', 744, 388, 150, 30, '100㎶', 22, c, False, AL.RIGHT); text(z, '!!자 이름', 744, 474, 150, 30, '1초', 22, c, False, AL.RIGHT)

# ── 4 문장
go('큰 문장', False, {0: [('뇌는 잘 때도\n', {'color': 'bg'}), ('일해요', {'color': 'a1'})]}, '여기서 3초 쉰다. 그럼 무슨 일을 할까요? 낮으로 잠깐 돌아가 봅시다.')

# ── 5~7 지도 하나가 자란다
CX, CY, RX, RY = 640, 262, 268, 212
def ring(k, wob=0, m=11, a0=0, a1=360, n=180, ph=0):
    o = []
    for i in range(n+1):
        t = math.radians(a0 + (a1-a0)*i/n); r = k + wob*abs(math.sin(m*t/2+ph)); s = math.sin(t)
        o.append((CX + RX*r*math.cos(t), CY - RY*r*s*(1 if s > 0 else .86)))
    return o
HX, HY, HR = 640, 322, 112
def hippo(w):
    A = [math.radians(168 - 156*i/50) for i in range(51)]
    out = [(HX+(HR+w)*math.cos(a), HY-(HR+w)*math.sin(a)) for a in A]; inn = [(HX+(HR-w)*math.cos(a), HY-(HR-w)*math.sin(a)) for a in reversed(A)]
    def cap(a, s): return [(HX+HR*math.cos(a)+w*math.cos(a+s*math.pi*j/12), HY-HR*math.sin(a)-w*math.sin(a+s*math.pi*j/12)) for j in range(1, 12)]
    return out + cap(A[-1], -1) + inn + [(HX+HR*math.cos(A[0])+w*math.cos(A[0]+math.pi-math.pi*j/12), HY-HR*math.sin(A[0])-w*math.sin(A[0]+math.pi-math.pi*j/12)) for j in range(1, 12)]
HD = [(HX+HR*math.cos(math.radians(a)), HY-HR*math.sin(math.radians(a))) for a in (160, 125, 90, 55, 20)]
CD = [(CX+RX*.83*math.cos(math.radians(a)), CY-RY*.83*math.sin(math.radians(a))) for a in (158, 124, 90, 56, 22)]
def dots(z, nm, P, r, fill, edge, lw, ln):
    for i in range(4): line(z, f'!!{nm} 이음 {i+1}', *P[i], *P[i+1], ln, lw)
    for i, (x, y) in enumerate(P): shape(z, f'!!{nm} 점 {i+1}', S.OVAL, x-r, y-r, 2*r, 2*r, fill, edge, 3)
def brain(z, day, step):
    cort = 'pale' if day else ('a3')
    dk = 'D9A81E' if day else '3B4F7C'
    poly(z, '!!뇌줄기', [(690, 400), (752, 392), (772, 450), (778, 512), (728, 512), (722, 460)], dk, None, alt='뇌줄기')
    shape(z, '!!소뇌', S.OVAL, 748, 366, 142, 92, dk, None, alt='소뇌')
    for k in range(3): line(z, f'!!소뇌 주름 {k+1}', 790+k*4, 424+k*10, 872-k*12, 414+k*12, cort, 2.5)
    poly(z, '!!겉질', ring(.95, .06), cort, None, alt='옆에서 본 뇌의 약도, 바깥이 겉질')
    poly(z, '!!속', ring(.66), 'FFE68F' if day else '1D2B4E', None, alt='뇌 안쪽')
    poly(z, '!!해마', hippo(27), 'a2' if step != 3 else 'a2', None, alt='해마. 활처럼 굽은 부분')
    if step == 3:
        for i in range(5):
            (x1, y1), (x2, y2) = HD[i], CD[i]; d = math.hypot(x2-x1, y2-y1); q = (d-22)/d
            line(z, f'되풀이 길 {i+1}', x1, y1, x1+(x2-x1)*q, y1+(y2-y1)*q, 'bg', 3, True)
    if step == 1: dots(z, '겉질 기억', CD, 11, 'pale', 'soft', 1.5, 'soft')
    if step == 2: dots(z, '겉질 기억', CD, 11, 'a3', 'a4', 1.5, 'a4')
    if step == 3: dots(z, '겉질 기억', CD, 15, 'a1', 'a1', 5, 'a1')
    dots(z, '해마 기억', HD, 12, 'bg', 'bg', 4, 'bg')
    c = 'ink' if day else 'bg'
    text(z, '!!해마 이름', HX-70, HY-46, 140, 34, '해마', 28, c, True, AL.CENTER)
    text(z, '!!겉질 이름', 846, 30, 90, 34, '겉질', 28, c, True, AL.RIGHT)
    return c
z = go('지도', True, {0: '낮에는\n두 곳에\n적혀요', 11: '점 다섯이 오늘 겪은\n일 하나예요'}, '흔히 해마에만 적힌다고 하는데, 낮에도 해마와 겉질에 함께 적힙니다. 해마는 빨리 배우는 대신 잠깐 맡고, 겉질은 천천히 배우는 대신 오래 맡아요. 그래서 겉질의 선은 아직 가늡니다. (Feld·Diekelmann 2015. 위치와 크기는 뜻만 나타낸 약도)')
brain(z, True, 1); text(z, '해마 풀이', HX-70, HY-10, 140, 60, '빨리,\n잠깐', 22, 'ink', align=AL.CENTER); text(z, '겉질 풀이', 836, 66, 100, 60, '천천히,\n오래', 22, 'ink', align=AL.RIGHT)
z = go('지도', False, {0: '깊이 자면\n해마가\n다시 틀어요', 11: '빠르게 틀어요.\n쥐에서 잰 값이에요'}, '쥐가 길을 달릴 때 켜진 해마 세포들이, 뒤이은 깊은 잠에서 같은 차례로 다시 켜졌습니다. 빠르기는 약 20배, 한 번에 0.1초쯤이에요. 영상을 빨리 돌려 보는 것과 비슷하죠. 사람이 아니라 쥐에서 잰 값이라고 꼭 말한다. (Wilson·McNaughton 1994, Lee·Wilson 2002)')
brain(z, False, 2); text(z, '빠르기', 56, 262, 290, 110, [[('약 ', {'size': 32}), ('20배', {'size': 92})]], 92, 'a1', True, anchor=AN.MIDDLE, sp=1)
z = go('지도', False, {0: '되풀이하면\n겉질에 자리\n잡는다고 봐요', 11: '여기부터는 설명이에요.\n직접 잰 건 되풀이까지'}, '해마가 되풀이할 때 겉질의 가는 선이 굵어집니다. 느린 물결이 그 박자를 맞춰 준다고 봐요. 여기까지가 가장 널리 쓰이는 설명입니다. 되풀이와 박자는 직접 잰 것이고, 자리를 잡는다는 부분은 아직 설명입니다. 그럼 정말인지 어떻게 확인할까요?')
brain(z, False, 3)

# ── 8 실험
z = go('실험', False, {0: '깊은 잠에 맡은 냄새만\n기억을 도왔어요'}, '사람에게 한 실험입니다. 냄새를 맡으면서 외우게 하고, 잠든 뒤 같은 냄새를 다시 맡게 했어요. 깊은 잠일 때만 더 잘 기억했습니다. 꿈꾸는 잠이나 깨어 있을 때 맡게 하면 차이가 없었어요. 같은 냄새라도 어떤 잠에 맡았느냐가 갈랐습니다. (Rasch 외 2007, Science)')
text(z, '언제', 56, 40, 420, 34, '같은 냄새를 다시 맡은 때', 24, 'a4')
text(z, '결과 이름', 560, 40, 350, 34, '외운 것은', 24, 'a4')
for i, (a, b, on) in enumerate([('깊은 잠', '더 남았어요', 1), ('꿈꾸는 잠', '그대로예요', 0), ('깨어 있을 때', '그대로예요', 0)]):
    y = 84 + i*88; c = 'a1' if on else 'a4'
    text(z, f'때 {a}', 56, y, 400, 76, a, 54, c, bool(on), anchor=AN.MIDDLE, sp=1)
    text(z, f'결과 {a}', 560, y, 350, 76, b, 54, c, bool(on), anchor=AN.MIDDLE, sp=1)
    if on:
        for k in range(3):
            pts = [(400 + j*2.0, y+22+k*16+7*math.sin(j/7+k*.5)) for j in range(66)]; poly(z, f'냄새 {k+1}', pts, None, 'a1', 4, close=False, alt='냄새를 뜻하는 물결')
    else: line(z, f'이음 {a}', 400, y+38, 530, y+38, 'a3', 4)

# ── 9 막대
z = go('막대', True, {0: '밤을 새우면\n두 번\n손해예요', 11: '숫자는 떨어진 크기\n(효과 크기)예요'}, '여러 연구를 모아 계산한 값입니다. 외운 뒤에 밤을 새우면 외운 것이 덜 남아요. 그리고 밤을 새운 다음 날에는 새로 외우는 힘이 떨어지는데, 이쪽이 더 큽니다. 0.2쯤이면 작고 0.5쯤이면 보통이라고들 해요. 연구마다 차이가 있고 저자들도 결과가 큰 쪽이 더 많이 발표됐을 수 있다고 적었습니다. (Newbury 외 2021, 0.621과 0.277)')
cd = CategoryChartData(); cd.categories = ['외운 것 지키기', '다음 날 새로 외우기']; cd.add_series('떨어진 크기', (0.277, 0.621))
g = z.shapes.add_chart(X.COLUMN_CLUSTERED, E(420), E(40), E(500), E(460), cd); g.name = '밤샘 손해'; alt(g, '밤을 새웠을 때 떨어진 크기. 외운 것 지키기 0.28, 다음 날 새로 외우기 0.62')
c = g.chart; c.has_legend = False; c.has_title = False; c.font.size = Pt(24); c.font.name = 'Pretendard'; paint(c.font.color, 'ink')
v = c.value_axis; v.minimum_scale, v.maximum_scale = 0, .7; v.visible = False; v.has_major_gridlines = False
a = c.category_axis; paint(a.format.line.color, 'ink'); a.format.line.width = Pt(2); a.major_tick_mark = 2 and -4142
p = c.plots[0]; p.gap_width = 45; p.has_data_labels = True; l = p.data_labels; l.number_format = '0.00'; l.number_format_is_linked = False; l.position = LP.OUTSIDE_END; l.font.size = Pt(48); l.font.bold = True; paint(l.font.color, 'ink')
for i, col in enumerate(('ink', 'a2')): f = p.series[0].points[i].format.fill; f.solid(); paint(f.fore_color, col)

# ── 10 답: 1장과 같은 자리
go('큰 문장', True, {0: [('밤새 외울까?\n', {'color': 'D9A81E'}), ('외우고 자요.', {})]}, '첫 장과 같은 자리다. 처음에 센 손을 다시 세어 본다. 하나만 조심합시다. 깊은 잠을 억지로 늘리면 성적이 오른다는 뜻은 아니에요. 929명에게 그림을 외우게 한 연구에서는 잠과 기억 사이에 뚜렷한 관계가 나오지 않았습니다. 할 수 있는 말은 여기까지예요. 외웠으면, 자요. (Ackermann 외 2015)')
D.save('deck.pptx')
