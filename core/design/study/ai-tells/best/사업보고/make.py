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
# ── 4 정할 것: 가격표 하나가 화면이다. 글상자는 render.py의 TAG와 같은 각도
import math
TAG={'new':(8.10,3.62,12.8,4.9,3),'old':(8.75,1.90,11.2,2.9,-3)}
def ontag(s,k,dx,dy,w,h,t,sz,c,al='l'):
    """가격표 가운데에서 (dx,dy)만큼 떨어진 곳에 글상자의 가운데가 온다"""
    cx,cy,_,_,ro=TAG[k];a=math.radians(-ro);x=cx+dx*math.cos(a)-dy*math.sin(a);y=cy+dx*math.sin(a)+dy*math.cos(a)
    o=text(s,x-w/2,y-h/2,w,h,t,sz,BLK,c,al,'m',ls=1.0);o.rotation=-ro;return o
s=slide(4,'화면을 채운 금색 가격표. 뒤에 옛 가격표가 있고 끈이 왼쪽 위 크루아상으로 이어진다')
ontag(s,'old',-1.6,-.93,6,.8,'2만 9천 원',44,NAVY)
ontag(s,'new',.65,-1.33,9.6,1.5,'3만 1천 원으로',86,NAVY)
ontag(s,'new',.6,.68,9.6,2.7,'올릴까요?',158,NAVY)
text(s,.6,6.62,4,.6,'올린다면 언제',32,BLK,CREAM,ls=1.0)
text(s,4.2,6.52,9,.8,'해지가 늘지 않으면 석 달에 2억 3천만 원, 3분기 적자 2억 1천만 원을 메웁니다\n2,477명이 더 떠나면 효과가 사라집니다',20,SB,CREAM,ls=1.2)
P.core_properties.title='아침빵 2026년 3분기 사업 보고';P.core_properties.author='아침빵(지어낸 회사)'
P.save(f'{H}/deck.pptx')
