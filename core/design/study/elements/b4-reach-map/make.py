from pptx import Presentation
from pptx.util import Pt
from pptx.dml.color import RGBColor as C
from pptx.enum.shapes import MSO_SHAPE as S, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN as A, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree
import os, math, random
HERE=os.path.dirname(os.path.abspath(__file__))
SANS,SERIF='Pretendard','Noto Serif KR'
P=Presentation(); P.slide_width=Pt(960); P.slide_height=Pt(540)      # 모든 자리는 960×540pt 기준
def rgb(h): return C.from_string(h.strip('#').upper())
def slide(bg):
    s=P.slides.add_slide(P.slide_layouts[5]); s.background.fill.solid(); s.background.fill.fore_color.rgb=rgb(bg); return s
def text(s,name,x,y,w,h,lines,size,color,font=SANS,bold=False,italic=False,align='l',lh=1.15,anchor='t',title=False,track=0):
    """lines: 줄 목록. 한 줄은 글이거나 [(글,{색·굵기·크기·기울임})] 조각 목록"""
    b=s.shapes.title if title else s.shapes.add_textbox(0,0,1,1)
    if title: b._element.getparent().append(b._element)      # 제목을 맨 위 겹으로
    b.left,b.top,b.width,b.height=Pt(x),Pt(y),Pt(w),Pt(h); b.name=name
    t=b.text_frame; t.word_wrap=True; t.auto_size=None
    t.margin_left=t.margin_right=t.margin_top=t.margin_bottom=0
    t.vertical_anchor={'t':MSO_ANCHOR.TOP,'m':MSO_ANCHOR.MIDDLE,'b':MSO_ANCHOR.BOTTOM}[anchor]
    for i,l in enumerate(lines):
        p=t.paragraphs[0] if i==0 else t.add_paragraph()
        p.alignment={'l':A.LEFT,'c':A.CENTER,'r':A.RIGHT}[align]; p.line_spacing=lh
        for seg in ([(l,{})] if isinstance(l,str) else l):
            r=p.add_run(); r.text=seg[0]; o=seg[1]; f=r.font
            f.size=Pt(o.get('size',size)); f.bold=o.get('bold',bold); f.italic=o.get('italic',italic); f.color.rgb=rgb(o.get('color',color))
            fn=o.get('font',font); f.name=fn; pr=r._r.get_or_add_rPr(); pr.set('lang','ko-KR')
            if track: pr.set('spc',str(int(track*100)))
            for tag in('a:ea','a:cs'):
                e=etree.SubElement(pr,qn(tag)); e.set('typeface',fn)
    return b
def flat(sh):          # 테마 그림자를 끈다
    for e in sh._element.iter(qn('a:effectRef')): e.set('idx','0')
def paint(sh,name,fill=None,line=None,w=1,alpha=None):
    sh.name=name; flat(sh)
    if fill:
        sh.fill.solid(); sh.fill.fore_color.rgb=rgb(fill)
        if alpha is not None:
            e=etree.SubElement(sh.fill._xPr.find(qn('a:solidFill'))[0],qn('a:alpha')); e.set('val',str(int(alpha*100000)))
    else: sh.fill.background()
    if line: sh.line.color.rgb=rgb(line); sh.line.width=Pt(w)
    else: sh.line.fill.background()
    return sh
def box(s,name,x,y,w,h,fill=None,line=None,lw=1,alpha=None,kind=S.RECTANGLE): return paint(s.shapes.add_shape(kind,Pt(x),Pt(y),Pt(w),Pt(h)),name,fill,line,lw,alpha)
def poly(s,name,pts,fill=None,line=None,w=1,alpha=None,close=True):
    b=s.shapes.build_freeform(int(pts[0][0]*100),int(pts[0][1]*100),scale=127.0)
    b.add_line_segments([(int(x*100),int(y*100)) for x,y in pts[1:]],close=close); return paint(b.convert_to_shape(),name,fill,line,w,alpha)
def line(s,name,x1,y1,x2,y2,color,w=1,dash=None,arrow=False):
    l=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Pt(x1),Pt(y1),Pt(x2),Pt(y2)); l.name=name; flat(l); l.line.color.rgb=rgb(color); l.line.width=Pt(w)
    ln=l.line._get_or_add_ln()
    if dash: e=etree.SubElement(ln,qn('a:prstDash')); e.set('val',dash)
    if arrow: e=etree.SubElement(ln,qn('a:tailEnd')); e.set('type','triangle')
    return l
RED,BLUE,INK='EE6A62','3E9CC4','17324A'
random.seed(7); CX,CY=600,280
# 닿는 곳 = 정류장마다 '남은 시간만큼 걸을 수 있는 원'을 그려 합친 모양
def stops(route,r0,drop,gap):
    out=[];d=0;r=random.Random(int(route[-1][0]))
    for (x1,y1),(x2,y2) in zip(route,route[1:]):
        L=math.hypot(x2-x1,y2-y1); n=max(1,round(L/gap))
        for i in range(n):
            q=r0-drop*(d+L*i/n)
            if q>5: out.append((x1+(x2-x1)*i/n+r.uniform(-7,7),y1+(y2-y1)*i/n+r.uniform(-7,7),q*r.uniform(.72,1.22)))
        d+=L
    return out
def outline(cs,g=4):            # 원들의 합집합 테두리를 따라간다(마칭 스퀘어)
    f=lambda x,y:max(r-math.hypot(x-a,y-b) for a,b,r in cs)
    V={}; F=lambda i,j:V.setdefault((i,j),f(300+i*g,j*g)); nxt={}
    for i in range(170):
        for j in range(-2,140):
            c=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]; v=[F(*k) for k in c]; cross=[]
            for k in range(4):
                a,b=v[k],v[(k+1)%4]
                if (a>0)!=(b>0):
                    t=a/(a-b); p,q=c[k],c[(k+1)%4]; cross.append((a>0,(tuple(sorted((p,q)))),(300+g*(p[0]+(q[0]-p[0])*t),g*(p[1]+(q[1]-p[1])*t))))
            outs=[e for e in cross if e[0]]; ins=[e for e in cross if not e[0]]
            for e,h in zip(outs,ins): nxt[e[1]]=(h[1],e[2])
    loops=[]
    while nxt:
        k=next(iter(nxt)); L=[]
        while k in nxt: k,p=nxt.pop(k); L.append(p)
        if len(L)>8: loops.append(L)
    return loops
HERE_=(CX,CY)
NOWR=[[HERE_,(585,215),(610,150),(590,90)],[HERE_,(560,330),(575,390),(545,450)],[HERE_,(650,300),(660,345),(720,350)],[HERE_,(540,262),(520,215),(470,225)]]
NEWR=[[HERE_,(606,190),(640,120),(632,30)],[HERE_,(590,370),(612,440),(604,505)],[HERE_,(700,262),(790,276),(905,240)],[HERE_,(500,296),(430,280),(345,318)],
      [(640,120),(720,96),(800,120)],[HERE_,(520,210),(470,130),(400,96)],[HERE_,(690,360),(760,400),(830,392)],[HERE_,(510,370),(450,430)],[(700,262),(760,190),(850,168)],[(430,280),(392,220)]]
NOWB=outline([c for r in NOWR for c in stops(r,64,.235,17)])
NEWB=outline([(CX,CY,112)]+[c for r in NEWR for c in stops(r,60 if r[0]==HERE_ else 40,.11,24)])
def reach(s,name,loops,col,al):
    for i,L in enumerate(loops): poly(s,name+(' %d'%(i+1) if i else ''),L,col,col,1.2,al)
def base(s):
    for k in range(13): line(s,'길',330+k*56,-5,300+k*56+(k%3)*22,545,'E3E6E8',1.1 if k%4 else 2.4)
    for k in range(10): line(s,'길',300,20+k*56,965,2+k*56+(k%2)*26,'E3E6E8',1.1 if k%3 else 2.4)
    riv=[(300+i*24,440+26*math.sin(i*.42)) for i in range(29)]; poly(s,'강',riv+[(x,y+24+5*math.sin(x)) for x,y in riv[::-1]],'D3E2EA')
def person(s):
    box(s,'사람 머리',CX-5,CY-22,10,10,INK,kind=S.OVAL); box(s,'사람 몸',CX-5.5,CY-10,11,20,INK,kind=S.ROUNDED_RECTANGLE); text(s,'있는 곳',CX+12,CY-14,90,18,['버들대학 앞'],13,INK,bold=True)
def left(s,head,body):
    box(s,'글 바탕',0,0,300,540,'FFFFFF')
    text(s,'제목',44,92,250,190,head,34,INK,bold=True,lh=1.2,title=True)
    text(s,'설명',44,424,240,60,body,16,'4B5C69',lh=1.45); text(s,'출처',44,500,240,16,['지어낸 도시와 숫자'],11,'74808A')
s=slide('FFFFFF'); base(s); reach(s,'지금 닿는 곳',NOWB,RED,.62); person(s); left(s,['지금','45분이면','여기까지 간다'],['걷기와 버스를 더한 45분'])
s=slide('FFFFFF'); base(s); reach(s,'바꾼 뒤 닿는 곳',NEWB,BLUE,.62); person(s); left(s,['노선을','바꾸면','여기까지 간다'],['버스 대수는 그대로다'])
s=slide('FFFFFF'); base(s); reach(s,'바꾼 뒤 닿는 곳',NEWB,BLUE,.55); reach(s,'지금 닿는 곳',NOWB,RED,.62); person(s)
left(s,['같은 45분에'],['파랑만 있는 곳은 새로 닿고','빨강만 있는 곳은 멀어진다'])
text(s,'큰 숫자',44,140,170,110,['2.3'],96,BLUE,bold=True,lh=1); text(s,'큰 숫자 단위',186,192,60,50,['배'],40,BLUE,bold=True,lh=1); text(s,'숫자 풀이',44,258,240,60,['더 많은 일자리에','갈 수 있다'],24,INK,bold=True,lh=1.25)
P.save(os.path.join(HERE,'demo.pptx'))
