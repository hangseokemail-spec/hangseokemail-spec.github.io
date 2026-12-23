# 한결포장 회사 소개 네 장. python3 make.py -> deck.pptx (바탕은 render.py가 만든 bg-1~4.jpg, over.png)
# python3 make.py ink -> 물방울 렌더에 쓸 2쪽 글자 마스크 ink.png, 1쪽 ink1.png
import sys,os
from pptx import Presentation
from pptx.util import Inches as I,Pt,Emu
from pptx.dml.color import RGBColor as C
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE,XL_LABEL_POSITION
from pptx.oxml.ns import qn
from lxml import etree
HERE=os.path.dirname(os.path.abspath(__file__)); P=lambda n:os.path.join(HERE,n)
INK,CREAM='2A160C','F6F1E7'; BH='Black Han Sans'; SB='Pretendard SemiBold'; MD='Pretendard Medium'
BIG2=[('물기',.38),('주의',3.93)]; BX,BE=5.93,302      # 2쪽 큰 글: 글자 윗변 y, 왼쪽 x, 크기
NX,NY,NE=.25,3.0,271      # 1쪽 회사 이름
CX0=5.95                   # 3쪽 첫 탑의 가운데 x
p=Presentation(); p.slide_width=I(13.333); p.slide_height=I(7.5)
def font(r,f,s,c):
    r.font.size=Pt(s); r.font.color.rgb=C.from_string(c); q=r._r.get_or_add_rPr(); q.set('lang','ko-KR')
    for k in('a:latin','a:ea'): e=etree.SubElement(q,qn(k)); e.set('typeface',f)
def T(s,x,y,t,size,f=SB,c=INK,w=None,al='l',ls=None):
    """글의 첫 줄 글자 윗변이 y에 오게 앉힌다. t는 문자열 또는 줄마다 [(글,글꼴,크기,색)]"""
    top={BH:.239}.get(f,.215)*size/72
    if ls: top=(ls-size*1.193)/72+.215*size/72 if ls>size*1.193 else (ls-size*.98)/72
    lines=t.split('\n') if isinstance(t,str) else t
    b=s.shapes.add_textbox(I(x),I(y-top),I(w or 9),I(len(lines)*(ls or size*1.2)/72)); tf=b.text_frame; tf.word_wrap=True
    tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0; tf.vertical_anchor=MSO_ANCHOR.TOP
    for i,l in enumerate(lines):
        g=tf.paragraphs[0] if i==0 else tf.add_paragraph(); g.alignment={'l':PP_ALIGN.LEFT,'r':PP_ALIGN.RIGHT,'c':PP_ALIGN.CENTER}[al]
        if ls:g.line_spacing=Pt(ls)
        for q in ([(l,f,size,c)] if isinstance(l,str) else l): r=g.add_run(); r.text=q[0]; font(r,*q[1:])
    return b
def line(s,x,y,w,h,c=INK):
    r=s.shapes.add_shape(1,I(x),I(y),I(w),I(h)); r.fill.solid(); r.fill.fore_color.rgb=C.from_string(c); r.line.fill.background(); r.shadow.inherit=False
def slide(n,alt):
    s=p.slides.add_slide(p.slide_layouts[6]); g=s.shapes.add_picture(P(f'bg-{n}.jpg'),0,0,p.slide_width+I(.02),p.slide_height+I(.02)); g._element.nvPicPr.cNvPr.set('descr',alt); return s
if sys.argv[1:]==['ink']:
    from PIL import Image,ImageDraw,ImageFont
    K=3840/13.333; im=Image.new('L',(3840,2160),0); d=ImageDraw.Draw(im); F=ImageFont.truetype('/root/.fonts/BlackHanSans.ttf',round(BE/72*K))
    for t,y in BIG2: d.text((BX*K,(y-.03*BE/72)*K),t,font=F,fill=255)
    im.save(P('ink.png'))
    im=Image.new('L',(3840,2160),0); ImageDraw.Draw(im).text((NX*K,(NY-.03*NE/72)*K),'한결포장',font=ImageFont.truetype('/root/.fonts/BlackHanSans.ttf',round(NE/72*K)),fill=255); im.save(P('ink1.png')); sys.exit()
# 1 윗면
s=slide(1,'겉종이가 뜯겨 물결 모양 심이 드러난 판지 상자')
T(s,NX,NY,'한결포장',NE,BH,w=13)
s.shapes.add_picture(P('over1.png'),0,0,p.slide_width,I(4))._element.nvPicPr.cNvPr.set('descr','뜯긴 겉종이가 말려 올라가고 글자 윗부분이 함께 뜯겨 나갔다')
T(s,.46,6.5,'종이 포장재 회사 소개',34,BH)
T(s,3.91,6.53,'식품 용기, 택배 상자, 완충재',28,w=9,al='r')
# 2 옆면
s=slide(2,'판지 상자의 옆면')
for t,y in BIG2: T(s,BX,y,t,BE,BH,w=7.3)
s.shapes.add_picture(P('over.png'),0,0,p.slide_width,p.slide_height)._element.nvPicPr.cNvPr.set('descr','글자 위에 붙인 흰 종이테이프와 스며들지 않고 맺힌 물방울')
T(s,.46,.46,'비닐 코팅 없이\n물을 막는 종이를\n직접 개발했습니다',38,SB,ls=54,w=5)
for y,a,b in((4.55,'3건','방수 종이 특허'),(5.95,'97%','쓰고 남은 종이를\n다시 쓰는 비율')):
    T(s,.46,y,a,60,BH); T(s,2.45,y+(.02 if '\n' in b else .24),b,22,ls=32)
# 3 매출 탑
def over(s,n,alt): s.shapes.add_picture(P(n),0,0,p.slide_width,p.slide_height)._element.nvPicPr.cNvPr.set('descr',alt)
s=slide(3,'어두운 벽 앞에 선 골판지 상자 탑 넷. 상자 하나가 매출 10억 원이다')
T(s,.33,.45,'337억',214,BH,CREAM)
over(s,'over3.png','골판지 상자 탑 넷. 2022년 212억, 2023년 248억, 2024년 291억, 2025년 337억 원 높이')
T(s,.46,3.2,'2025년 매출입니다.\n3년 새 59% 늘었습니다',28,SB,CREAM,ls=40)
T(s,.46,4.62,'230곳',44,BH,CREAM); T(s,2.3,4.6,'거래처 가운데\n41곳은 10년 넘게',22,SB,CREAM,ls=31)
T(s,.46,5.72,'6일',44,BH,CREAM); T(s,2.3,5.7,'주문에서 납품까지\n걸리는 평균 날수',22,SB,CREAM,ls=31)
T(s,.46,6.96,'상자 하나가 10억 원',20,SB,CREAM)
d=CategoryChartData(); d.categories=['2022','2023','2024','2025']; d.add_series('매출(억 원)',(212,248,291,337))
PT,PB,PL,PR=.35,6.72,CX0-.96,CX0+3*1.92+.96     # 그림 영역. 0은 탑 밑, 1인치에 10/.189억
G=(PL,.2,PR-PL,7.25)
g=s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,*[I(q) for q in G],d); ch=g.chart; ch.has_legend=False; ch.has_title=False
v=ch.value_axis; v.visible=False; v.has_major_gridlines=False; v.minimum_scale=0; v.maximum_scale=(PB-PT)/.189*10
def cf(o,f,sz,c):
    o.size=Pt(sz); o.color.rgb=C.from_string(c); q=o._rPr
    for k in('a:latin','a:ea'): e=etree.SubElement(q,qn(k)); e.set('typeface',f)
a=ch.category_axis; a.format.line.fill.background(); a.major_tick_mark=-4142; cf(a.tick_labels.font,SB,22,CREAM)
pl=ch.plots[0]; pl.gap_width=32; pl.has_data_labels=True; l=pl.data_labels; l.position=XL_LABEL_POSITION.INSIDE_BASE; l.show_value=True; cf(l.font,BH,34,INK)
pl.series[0].format.fill.background(); pl.series[0].format.line.fill.background()
pa=ch._chartSpace.chart.plotArea; lo=pa.find(qn('c:layout'))
if lo is None: lo=etree.Element(qn('c:layout')); pa.insert(0,lo)
ml=etree.SubElement(lo,qn('c:manualLayout'))
for k,q in(('layoutTarget','inner'),('xMode','edge'),('yMode','edge'),('x',0),('y',(PT-G[1])/G[3]),('w',1),('h',(PB-PT)/G[3])): etree.SubElement(ml,qn('c:'+k)).set('val',str(q))
# 4 견본. 상자의 "3일"에 이어 읽는다. 덩어리는 상자와 글 둘
s=slide(4,'왼쪽을 가득 채운 거대한 골판지 상자. 왼쪽 면에 3, 오른쪽 면에 일이 찍혀 있다')
C4=CREAM; X4,B4,E4=9.27,5.83,50     # 글의 왼쪽 선, "일" 받침의 밑선, 크기
for i,t in enumerate(('이면 견본이','나옵니다')): T(s,X4-.03,B4-.76*E4/72-(1-i)*.76,t,E4,BH,C4,w=4.3)
for i,t in enumerate(('상담, 견본, 시험 납품, 정기 납품','031-000-0000','sales@example.com')): T(s,X4,6.22+i*.39,t,20,SB,C4,w=4.3)
T(s,11.9,7.07,'지어낸 예',11,SB,C4,w=.97,al='r')
p.save(P('deck.pptx'))
