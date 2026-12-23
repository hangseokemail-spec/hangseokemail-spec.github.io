"""아침빵 2026년 3분기 사업 보고 네 장. 배경은 render.py가 만든 bg-1~4.jpg.  python3 make.py → deck.pptx"""
import os
from pptx import Presentation
from pptx.util import Inches as I, Pt
from pptx.dml.color import RGBColor as C
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE as T, XL_LABEL_POSITION as LP
from pptx.enum.text import PP_ALIGN as A, MSO_ANCHOR as M
from pptx.enum.shapes import MSO_CONNECTOR
from pptx.enum.dml import MSO_LINE
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
H=os.path.dirname(os.path.abspath(__file__))
NAVY,CREAM,CORAL,GOLD='1A2143','FFF3DF','F0957F','F5AC3C'
HOT='FF7350'                             # 1·2장의 모자란 돈. 3·4장 CORAL과 같은 뜻, 더 뜨겁게
SER,BLK,MED,SB='Noto Serif KR','Pretendard Black','Pretendard Medium','Pretendard SemiBold'
Z=4.40                                   # 0의 선
# 검산
assert round(48.2/43.9*100-100,1)==9.8 and round(48.2/36.5*100-100,1)==32.1 and round(48.2/50*100,1)==96.4
assert 38400*2000*3==230_400_000 and 38400*2000==76_800_000 and round(2.304-2.1,1)==.2
assert int(38400-38400*29000/31000)==2477 and round(2477/38400*100,1)==6.5 and round(2/29*100,1)==6.9
P=Presentation();P.slide_width,P.slide_height=I(13.333),I(7.5)
def slide(n,alt):
    s=P.slides.add_slide(P.slide_layouts[6]);p=s.shapes.add_picture(f'{H}/bg-{n}.jpg',0,0,P.slide_width,P.slide_height)
    p.name='배경';p._element.nvPicPr.cNvPr.set('descr',alt);return s
def face(rPr,f):
    for t in('a:latin','a:ea'):
        for e in rPr.findall(qn(t)):rPr.remove(e)
        e=rPr.makeelement(qn(t),{'typeface':f});rPr.append(e)
def text(s,x,y,w,h,runs,sz,f=MED,c=NAVY,al='l',an='t',ls=1.2,b=False,gap=0):
    """runs: 줄바꿈이 든 글, 또는 줄마다 [(글,크기,글꼴,색)…]"""
    o=s.shapes.add_textbox(I(x),I(y),I(w),I(h));t=o.text_frame;t.word_wrap=True
    t.margin_left=t.margin_right=t.margin_top=t.margin_bottom=0;t.vertical_anchor={'t':M.TOP,'m':M.MIDDLE,'b':M.BOTTOM}[an]
    L=runs.split('\n') if isinstance(runs,str) else runs
    for i,l in enumerate(L):
        p=t.paragraphs[0] if i==0 else t.add_paragraph();p.line_spacing=ls;p.alignment={'l':A.LEFT,'c':A.CENTER,'r':A.RIGHT}[al]
        if i and gap:p.space_before=Pt(gap)
        for g in([(l,)] if isinstance(l,str) else l):
            g=tuple(g)+(None,)*(4-len(g));r=p.add_run();r.text=g[0];r.font.size=Pt(g[1] or sz);r.font.color.rgb=C.from_string(g[3] or c)
            fn=g[2] or f;r.font.bold=(fn==SER) or b;r._r.get_or_add_rPr().set('lang','ko-KR');face(r._r.rPr,fn)
    return o
def line(s,x1,y1,x2,y2,c,w=1.5,dash=True):
    l=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,I(x1),I(y1),I(x2),I(y2));l.line.color.rgb=C.from_string(c);l.line.width=Pt(w)
    l._element.remove(l._element.find(qn('p:style')))
    if dash:l.line.dash_style=MSO_LINE.DASH
    return l
def chart(s,x,w,cats,series,per,lo,hi,gap,name,stacked=False):
    """per: 1인치에 드는 값. 그림 영역이 틀을 꽉 채우므로 0이 y=Z에 온다. series: (이름,값,색,표시서식,글자크기,글자색,자리)"""
    d=CategoryChartData();d.categories=cats
    for q in series:d.add_series(q[0],q[1])
    g=s.shapes.add_chart(T.COLUMN_STACKED if stacked else T.COLUMN_CLUSTERED,I(x),I(Z-hi/per),I(w),I((hi-lo)/per),d);g.name=name;k=g.chart
    k.has_legend=False;k.has_title=False;v=k.value_axis;v.minimum_scale=lo;v.maximum_scale=hi;v.visible=False;v.has_major_gridlines=False;k.category_axis.visible=False
    pl=k.plots[0];pl.gap_width=gap;pl.overlap=100
    pa=k._chartSpace.chart.plotArea
    for e in pa.findall(qn('c:layout')):pa.remove(e)
    ns='xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
    pa.insert(0,parse_xml(f'<c:layout {ns}><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0"/><c:y val="0"/><c:w val="1"/><c:h val="1"/></c:manualLayout></c:layout>'))
    cs=k._chartSpace;sp=parse_xml(f'<c:spPr {ns}><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>');cs.chart.addnext(sp)
    for q,sr in zip(series,pl.series):
        sr.invert_if_negative=False;sr.format.fill.solid();cols=q[2] if isinstance(q[2],list) else None
        sr.format.fill.fore_color.rgb=C.from_string(cols[0] if cols else q[2])
        if cols:
            for i,c in enumerate(cols):
                f=sr.points[i].format.fill;f.solid();f.fore_color.rgb=C.from_string(c)
        if q[3]:
            l=sr.data_labels;l.show_value=True;l.number_format=q[3];l.number_format_is_linked=False;l.position=q[6]
            l.font.size=Pt(q[4]);l.font.color.rgb=C.from_string(q[5]);face(l._element.find('.//'+qn('a:defRPr')),BLK);l._element.find('.//'+qn('a:bodyPr')).set('wrap','none')
    return g
# ── 1 표지
assert round(50-48.2,1)==1.8
s=slide(1,'구이판에 열 개씩 다섯 줄로 놓인 크루아상. 마흔여덟 개와 조각 하나가 있고 끝자리가 비어 있다')
text(s,.6,4.84,5,.4,'아침빵 2026년 3분기 사업 보고',22,SB,CREAM)
text(s,.6,5.42,5,1.4,'빵 하나가 1억 원\n매출 48억 2천만 원\n목표 50억 원',22,MED,CREAM,ls=1.25)
text(s,5.0,4.68,7.73,2.4,'매출 목표까지\n1억 8천만 원',84,SER,CREAM,'r',ls=.88)
text(s,.6,7.0,4,.25,'지어낸 회사로 만든 예입니다',11,MED,CREAM)
# ── 2 가장 센 사실: 세 숫자의 키가 곧 분기 손실. 폭은 같고 높이만 손실액에 비례한다
def glyph(ch,w,H,v,t,c):
    a,b,m=(H-t)/2,(H+t)/2,H/2;e=c*.62
    return {'5':[[(0,0),(w,0),(w,t),(v,t),(v,a),(w-c,a),(w,a+c),(w,H-c),(w-c,H),(0,H),(0,H-t),(w-v,H-t),(w-v,b),(0,b)]],
     '2':[[(0,0),(w-c,0),(w,c),(w,b-c),(w-c,b),(v,b),(v,H-t),(w,H-t),(w,H),(0,H),(0,a+c),(c,a),(w-v,a),(w-v,t),(0,t)]],
     '3':[[(0,0),(w-c,0),(w,c),(w,m-e),(w-e,m),(w,m+e),(w,H-c),(w-c,H),(0,H),(0,H-t),(w-v,H-t),(w-v,b),(v*.6,b),(v*.6,a),(w-v,a),(w-v,t),(0,t)]],
     '6':[[(c,0),(w,0),(w,t),(v,t),(v,a),(w-c,a),(w,a+c),(w,H-c),(w-c,H),(c,H),(0,H-c),(0,c)],[(v,b),(v,H-t),(w-v,H-t),(w-v,b)]],
     '1':[[(c,0),(w,0),(w,H),(w-v,H),(w-v,t),(0,t),(0,c)]],
     '.':[[(0,H-t),(w,H-t),(w,H),(0,H)]]}[ch]
def number(s,x,y,W,H,txt,c,gap=.16,v=.59):
    """txt를 폭 W, 높이 H에 꼭 맞춘 블록 글자로. 가로획은 키를 따라 조금 두꺼워진다"""
    t=.46+.115*(H-2.26);dot=v*.92;one=v+.42
    n=sum(q in '2356' for q in txt);wd=(W-gap*(len(txt)-1)-dot-(one if '1' in txt else 0))/n;out=[]
    for q in txt:
        w={'.':dot,'1':one}.get(q,wd);f=None
        for P_ in glyph(q,w,H,v,t,.26):
            pts=[(round((x+px)*914400),round((y+py)*914400)) for px,py in P_]
            if f is None:f=s.shapes.build_freeform(*pts[0],scale=1.0)
            else:f.move_to(*pts[0])
            f.add_line_segments(pts[1:],close=True)
        o=f.convert_to_shape();o.fill.solid();o.fill.fore_color.rgb=C.from_string(c);o.line.fill.background();o._element.remove(o._element.find(qn('p:style')));o.name=q;out.append(o);x+=w+gap
    g=s.shapes.add_group_shape(out);g.name=txt;g._element.nvGrpSpPr.cNvPr.set('descr',f'영업손실 {txt}억 원');return g
s=slide(2,'아침 벽 아래 남색 새벽으로 매달린 세 분기의 영업손실')
Z=1.90;per=5.2/(7.5-Z);cw=13.333/3;WINE,PAD='5A2546',.25
chart(s,0,13.333,['1분기','2분기','3분기'],[('영업손익(억 원)',(-5.2,-3.6,-2.1),WINE,None,0,0,0)],per,-5.2,0,0,'분기 영업손실')
for i,(q,n) in enumerate((('1분기',5.2),('2분기',3.6),('3분기',2.1))):
    number(s,cw*i+PAD,Z,cw-2*PAD,n/per,str(n),HOT)
    text(s,cw*i+PAD,1.36,cw,.4,q,24,SB)
text(s,PAD,.27,12.5,.95,'적자가 두 분기 연속 줄었습니다',52,SER,ls=1.0)
text(s,2*cw+PAD,4.5,cw,.5,'영업손실, 억 원',24,SB,CREAM)
text(s,2*cw+PAD,5.38,cw-.2,1.6,'새벽 배달을\n30분 앞당긴 뒤\n해지가 줄었습니다',30,SER,CREAM,ls=1.15)
Z=4.40
# ── 3 근거: 접시 58개 = 구독자 1,000명당 2분기에 떠난 58명. 빈 접시 46, 크루아상 12
assert round(1000*.058)==58 and round(1000*.046)==46 and 58-46==12
s=slide(3,'식탁을 가득 채운 접시 쉰여덟. 빈 남색 접시 마흔여섯과 크루아상이 놓인 크림색 접시 열둘')
text(s,.6,3.44,5,.4,'떠난 손님 46명',24,SB,ls=1.0)
text(s,.54,3.62,6,2.0,'4.6%',120,BLK,ls=1.0)
text(s,.6,5.5,3.6,.9,'한 달 해지율\n구독자 1,000명 기준',20,MED,ls=1.2)
text(s,.6,6.72,3,.4,'더 남은 손님 12명',24,SB,ls=1.0)
# ── 4 정할 것: 종이를 오려 접은 2000. 경계 y4.40에서 꺾여 위는 서고 아래는 눕는다. 평평한 색면만 쓴다
import shapely.affinity
from shapely.geometry import Polygon,box as Box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
def shape(s,rings,c,name):
    f=None
    for r_ in rings:
        pts=[(round(x*914400),round(y*914400)) for x,y in r_]
        if f is None:f=s.shapes.build_freeform(*pts[0],scale=1.0)
        else:f.move_to(*pts[0])
        f.add_line_segments(pts[1:],close=True)
    o=f.convert_to_shape();o.fill.solid();o.fill.fore_color.rgb=C.from_string(c);o.line.fill.background();o._element.remove(o._element.find(qn('p:style')));o.name=name;return o
def polys(g):return [q for q in getattr(g,'geoms',[g]) if q.geom_type=='Polygon' and q.area>1e-6]
def rings(q):q=orient(q);return [list(q.exterior.coords)[:-1]]+[list(h.coords)[:-1] for h in q.interiors]
def sweep(g,dx,dy):
    """면을 (dx,dy)로 밀 때 보이는 옆면을 가로 모서리와 세로 모서리 둘로 나눠 돌려준다"""
    flat,up=[],[]
    for q in polys(g):
        for r_ in rings(q):
            for (x1,y1),(x2,y2) in zip(r_,r_[1:]+r_[:1]):
                if (y2-y1)*dx-(x2-x1)*dy>1e-9:(flat if abs(x2-x1)>abs(y2-y1) else up).append(Polygon([(x1,y1),(x2,y2),(x2+dx,y2+dy),(x1+dx,y1+dy)]))
    f,u=unary_union(flat).difference(g),unary_union(up).difference(g) if up else Polygon()
    return f.difference(u),u
def fold(s):
    V,TT,CH,W,GAP=.86,.80,.42,2.72,.30;UP,LOW=3.14,1.82;SK=.50      # 선 부분 높이, 누운 부분 길이, 눕는 기울기
    X0=1.13;top=Z-UP;bot=Z+LOW;up,low=[],[]
    for i in range(4):
        x=X0+i*(W+GAP);P=lambda *p:Polygon([(x+px,py) for px,py in p])
        if i==0:
            m2=Z-.36;m1=m2-TT                                      # 2의 가운데 획은 접는 선 위에
            g=P((0,top),(W-CH,top),(W,top+CH),(W,m2-CH),(W-CH,m2),(V,m2),(V,bot-TT),(W,bot-TT),(W,bot),(0,bot),(0,m1+CH),(CH,m1),(W-V,m1),(W-V,top+TT),(0,top+TT))
        else:
            g=P((CH,top),(W-CH,top),(W,top+CH),(W,bot-CH),(W-CH,bot),(CH,bot),(0,bot-CH),(0,top+CH)).difference(P((V,top+TT),(W-V,top+TT),(W-V,bot-TT),(V,bot-TT)))
        up.append(g.intersection(Box(-9,-9,30,Z)));low.append(g.intersection(Box(-9,Z,30,30)))
    lie=unary_union(low);lie=shapely.affinity.affine_transform(lie,[1,-SK,0,1,SK*Z,0])
    f,u=sweep(lie,0,.22);o=[]
    for q in polys(unary_union([f,u]).buffer(.0005,join_style=2)):o.append(shape(s,rings(q),DEEP,'누운 옆면'))
    for q in polys(lie):o.append(shape(s,rings(q),HOT,'누운 면'))
    for g in up:
        f,u=sweep(g,.16,-.30)
        for q in polys(f):o.append(shape(s,rings(q),HOT,'선 윗면'))
        for q in polys(u):o.append(shape(s,rings(q),DEEP,'선 옆면'))
    for g in up:
        for q in polys(g):o.append(shape(s,rings(q),GOLD,'선 앞면'))
    k=s.shapes.add_group_shape(o);k.name='접힌 2000';k._element.nvGrpSpPr.cNvPr.set('descr','구독료를 2000원 올릴까요? 종이를 오려 접은 숫자 2000. 위는 크림색 아침에 서고 아래는 남색 바닥에 눕는다')
DEEP='A8323A'
s=P.slides.add_slide(P.slide_layouts[6])
for y0,y1,c,n in((0,Z,'FBE3B8','아침'),(Z,7.5,NAVY,'새벽')):shape(s,[[(0,y0),(13.3334,y0),(13.3334,y1),(0,y1)]],c,n)
fold(s)
text(s,.6,.24,6,.7,'구독료를',36,BLK,ls=1.0)
text(s,7.73,.24,5,.7,'올린다면 언제',36,BLK,al='r',ls=1.0)
text(s,.6,6.5,6,.9,'원 올릴까요?',54,BLK,CREAM,ls=1.0)
text(s,5.2,6.78,7.53,.4,'해지가 늘지 않으면 석 달에 2.3억, 3분기 적자 2.1억을 메웁니다',20,SB,CREAM,al='r',ls=1.0)
P.core_properties.title='아침빵 2026년 3분기 사업 보고';P.core_properties.author='아침빵(지어낸 회사)'
P.save(f'{H}/deck.pptx')
