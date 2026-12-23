# make.py  온담 주전자 네 장. img/의 사진(render.py가 만든다) 위에 편집되는 글을 얹어 deck.pptx를 만든다.
import os,json,io
from PIL import Image
from pptx import Presentation
from pptx.util import Inches,Pt,Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
from pptx.enum.shapes import MSO_CONNECTOR
from pptx.oxml.ns import qn
H=os.path.dirname(os.path.abspath(__file__));I=H+'/img/';J=lambda n:json.load(open(I+n+'.json'))[n]
INK,RED,DIM='2A2018','C2380F','6A5540'
prs=Presentation();prs.slide_width=Emu(12192000);prs.slide_height=Emu(6858000)
def slide(alt):
    s=prs.slides.add_slide(prs.slide_layouts[6]);s.notes_slide.notes_text_frame.text=alt;return s
def pic(s,f,alt):
    # 두 배로 키워 넣는다: 뜰 때 가장자리가 우글거리지 않는다
    im=Image.open(I+f).resize((2934,1650),Image.LANCZOS);b=io.BytesIO();im.save(b,**({'format':'PNG'} if f.endswith('png') else {'format':'JPEG','quality':90,'subsampling':0}));b.seek(0)
    p=s.shapes.add_picture(b,0,0,prs.slide_width,prs.slide_height);p._element.nvPicPr.cNvPr.set('descr',alt);return p
def T(s,x,y,w,h,lines,al='l',va='t',ls=None,name=None):
    """lines: 줄마다 [(글,크기,색,글꼴,굵게)…]"""
    b=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));f=b.text_frame;f.word_wrap=True
    f.margin_left=f.margin_right=f.margin_top=f.margin_bottom=0;f.vertical_anchor={'t':MSO_ANCHOR.TOP,'m':MSO_ANCHOR.MIDDLE,'b':MSO_ANCHOR.BOTTOM}[va]
    for i,l in enumerate(lines):
        p=f.paragraphs[0] if i==0 else f.add_paragraph();p.alignment={'l':PP_ALIGN.LEFT,'c':PP_ALIGN.CENTER,'r':PP_ALIGN.RIGHT}[al]
        if ls:p.line_spacing=ls
        for t,z,c,fn,bo in l:
            r=p.add_run();r.text=t;r.font.size=Pt(z);r.font.bold=bo;r.font.color.rgb=RGBColor.from_string(c);R=r._r.get_or_add_rPr();R.set('lang','ko-KR')
            for k in ('a:latin','a:ea'):
                e=R.makeelement(qn(k),{'typeface':fn});R.append(e)
    if name:b.name=name
    return b
def P(t,z=20,c=INK,w='Medium'):return (t,z,c,('Pretendard '+w).strip(),False)
def G(t,z,c=INK):return (t,z,c,'Hahmlet',True)
def rule(s,x,y,w,c=INK,pt=.75):
    l=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Inches(x),Inches(y),Inches(x+w),Inches(y));l.line.color.rgb=RGBColor.from_string(c);l.line.width=Pt(pt);st=l._element.find(qn('p:style'));l._element.remove(st)
# ① 표지: 바닥 사진 → 글 → 주전자와 그림자(투명)
s=slide('온담 주전자 표지. 1도 단위로 맞추고 그 온도를 12시간 지키는 전기 주전자.')
pic(s,'s1-floor.jpg','햇빛 드는 모래빛 바닥')
T(s,.35,.3,5.6,5.2,[[G('온',400,RED)]],va='m',name='온')
T(s,7.4,.3,5.6,5.2,[[G('담',400,RED)]],al='r',va='m',name='담')
pic(s,'s1-top.png','흰 온담 주전자와 긴 아침 그림자')
T(s,.7,6.1,4.6,.9,[[P('1도 단위로 맞추고',24,w='SemiBold')],[P('12시간 지키는 전기 주전자',24,w='SemiBold')]],va='b',ls=1.05)
T(s,8.6,6.1,4.03,.9,[[P('2027년 3월 2일',24,w='SemiBold')],[P('판매 시작',24,w='SemiBold')]],al='r',va='b',ls=1.05)
# ② 12시간: 그림자 일곱이 해시계처럼 돈다
s=slide('12시간 동안 70도를 그대로 지킨다. 그림자 하나가 두 시간이다.')
pic(s,'s2.jpg','주전자 하나를 두고 해를 돌려 찍은 그림자 일곱 개')
T(s,.7,.45,5,1.7,[[G('12시간',104,RED)]],va='t')
T(s,.74,2.08,4.6,.5,[[P('맞춘 온도 그대로 지킵니다',26,w='SemiBold')]])
for i,(a,b) in enumerate(J('s2')):
    T(s,b[0]-.75,b[1]-.42,1.5,.84,[[P(f'{i*2}시간',18,'FFF8EC','SemiBold')],[G('70도',28,'FFF8EC')]],al='c',va='m',ls=.95)
T(s,.74,5.7,4.2,.4,[[P('이전 제품은 4시간',22,w='SemiBold')]])
T(s,.74,6.1,4.2,.87,[[P('12시간 보온에 전기 0.21kWh',20)],[P('이전 제품은 0.38kWh',20)]],va='b',ls=1.15)
# ③ 90도에서 95도까지 한 토막. 이전 제품은 양 끝 둘뿐이고 그 사이에 온담의 1도 눈금이 솟는다
CR='FFF1DC'
s=slide('온담은 1도씩, 이전 제품은 5도씩 고른다. 핸드드립 92도는 이전 제품의 90도와 95도 눈금 사이에 있다.')
pic(s,'s3.jpg','눈금을 크게 당겨 본 그림. 짙은 호의 양 끝에 90도와 95도 굵은 눈금, 그 사이에 1도 눈금 넷이 있고 붉은 92도 선이 화면을 꿰뚫는다')
p=J('s3')
T(s,6.4,.0,6.6,2.75,[[G('92도',190,CR)]],va='m');T(s,8.55,2.5,3.65,.7,[[P('핸드드립',40,CR,'ExtraBold')]],al='r',va='m')
x,y=p['90'][3];T(s,.7,y-.33,2,.6,[[G('90도',34,CR)]],va='m')
x,y=p['95'][3];T(s,x-.55,y-.78,1.7,.6,[[G('95도',34,CR)]],va='m');T(s,x-.53,y-.27,1.7,.4,[[P('홍차',22,CR,'SemiBold')]],va='m')
for k in ('91','93','94'):
    x,y=p[k][0];T(s,x-.5,y-.22,1,.44,[[G(k,24,CR)]],al='c',va='m')
T(s,.7,5.12,4.3,2.1,[[G('온담은',72)],[G('1도씩',72)]],ls=.88)
T(s,5.65,6.14,4.6,1.0,[[P('이전 제품은 5도씩이라',28,w='SemiBold')],[P('92도를 못 맞춥니다',28,w='SemiBold')]],ls=1.05)
# ④ 값이 바닥에 찍혀 있고 세 색이 크기를 달리해 그 앞에 선다. 바닥 → 값 → 주전자와 그림자
s=slide('온담 주전자 12만 9천 원. 2027년 2월 9일부터 예약하면 10% 할인해 116,100원(129,000×0.9). 3월 2일 판매 시작. 색은 흰색, 검정, 올리브.')
pic(s,'s4-floor.jpg','저녁 햇빛이 드는 모래빛 바닥')
T(s,4.7,-.25,8.4,3.9,[[G('12만',212,RED)]],va='m',name='값 윗줄')
T(s,4.7,2.55,8.4,3.9,[[G('9천',212,RED)]],va='m',name='값 아랫줄')
pic(s,'s4-top.png','크게 잘린 올리브, 그 오른쪽의 흰색과 작은 검정 주전자. 긴 저녁 그림자가 값을 가로지른다')
T(s,4.85,6.12,5,.55,[[P('2월 9일 예약  ',28,w='SemiBold'),P('11만 6,100원',28,RED,'ExtraBold')]],va='m')
T(s,4.85,6.63,5,.4,[[P('3월 2일 판매 시작',22,w='SemiBold')]],va='m')
T(s,4.85,7.08,3,.25,[[P('지어낸 예',11,DIM)]])
prs.save(H+'/deck.pptx')
