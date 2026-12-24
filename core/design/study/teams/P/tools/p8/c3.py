# 북위체 칼맛: 돌에 새긴 획을 각진 다각형으로
from lib import *
import random,math,sys
U=unary_union
def sm(p,r=1.2):return Polygon(p).buffer(0).buffer(-r).buffer(2*r,quad_segs=3).buffer(-r)
def q(p0,m,p1,n=9):
    c=(2*m[0]-(p0[0]+p1[0])/2,2*m[1]-(p0[1]+p1[1])/2)
    return [((1-i/n)**2*p0[0]+2*i/n*(1-i/n)*c[0]+(i/n)**2*p1[0],(1-i/n)**2*p0[1]+2*i/n*(1-i/n)*c[1]+(i/n)**2*p1[1]) for i in range(n+1)]
def heng(x0,x1,y,t,up=.09,head=1.0,tail=1.0):
    """가로획: 왼쪽 머리는 칼로 비스듬히 끊고, 가운데가 가늘고, 오른쪽 끝은 세모로 눌러 끝낸다"""
    L=x1-x0;f=lambda x:y-(x-x0)*up
    return sm([(x0-t*.10,f(x0)-t*.58*head)]+q((x0+t*.50,f(x0)-t*.50),(x0+L*.5,f(x0+L*.5)-t*.40),(x1-t*.95,f(x1)-t*.46))+[(x1-t*.52,f(x1)-t*.86*tail),(x1+t*.30,f(x1)+t*.10)]+q((x1-t*.10,f(x1)+t*.52*tail),(x0+L*.5,f(x0+L*.5)+t*.42),(x0+t*.7,f(x0)+t*.52))+[(x0+t*.20,f(x0)+t*.74*head)])
def shu(x,y0,y1,t,lean=0,foot=1,hook=0):
    """세로획: 머리는 오른쪽 위가 솟은 모난 꼴, 허리가 들어가고 발은 비껴 자른다"""
    m=(y0+y1)/2;Q=lambda y:x+(y-y0)*lean
    p=[(Q(y0)-t*.70,y0-t*.06),(Q(y0)-t*.22,y0-t*.40),(Q(y0)+t*.60,y0+t*.10)]
    p+=q((Q(y0)+t*.50,y0+t*.60),(Q(m)+t*.43,m),(Q(y1)+t*.54,y1-t*.45*foot))
    p+=[(Q(y1)+t*.02,y1+t*.42),(Q(y1)-t*.56,y1+t*.10)]
    p+=q((Q(y1)-t*.52,y1-t*.3),(Q(m)-t*.43,m),(Q(y0)-t*.46,y0+t*.55))
    return sm(p)
def pie(x0,y0,x1,y1,t,bow=.16):
    """삐침: 두꺼운 네모 머리에서 시작해 휘며 칼끝처럼 빠진다"""
    dx,dy=x1-x0,y1-y0;L=math.hypot(dx,dy);n=(-dy/L,dx/L);o=[];i2=[]
    for i in range(15):
        a=i/14;b=bow*4*a*(1-a)*L*.5;w=t*(.52-.10*math.sin(a*math.pi)+.16*a**2) 
        cx,cy=x0+dx*a-n[0]*b*-1,y0+dy*a-n[1]*b*-1
        o.append((cx+n[0]*w,cy+n[1]*w));i2.append((cx-n[0]*w,cy-n[1]*w))
    tip=(x1+dx/L*t*.75+n[0]*t*.5,y1+dy/L*t*.75+n[1]*t*.5) 
    return sm(o+[tip]+i2[::-1]+[(x0-dx/L*t*.35-n[0]*t*.2,y0-dy/L*t*.35-n[1]*t*.2)])
def na(x0,y0,x1,y1,t):
    """파임: 가늘게 들어가 삼분의 이에서 가장 굵고, 밑을 평평하게 깎아 뺀다"""
    dx,dy=x1-x0,y1-y0;L=math.hypot(dx,dy);n=(-dy/L,dx/L)
    c=lambda a:(x0+dx*a,y0+dy*(a**1.15));off=lambda a,w:(c(a)[0]+n[0]*t*w,c(a)[1]+n[1]*t*w)
    W=lambda a:.32+.44*min(1,a/.70)**2.2
    up=[off(i/16*.80,-W(i/16*.80)*.72) for i in range(17)]
    dn=[off(i/14*.70,W(i/14*.70)*1.05) for i in range(14,-1,-1)]
    return sm(up+[(x1+t*.95,y1-t*.18),(x1+t*.60,y1+t*.30)]+dn)
def dot(x,y,t,a=0):
    """점: 물방울이 아니라 모난 세모돌"""
    return affinity.rotate(sm([(x-t*.75,y-t*.62),(x+t*.05,y-t*.72),(x+t*.72,y+t*.30),(x+t*.35,y+t*.78),(x-t*.35,y+t*.30)]),a,origin=(x,y))
def loop(x,y,w,h,t):
    """동그라미 대신 모서리를 친 여덟모꼴 고리"""
    o=Polygon([(x-w*.5,y-h*.10),(x-w*.27,y-h*.46),(x+w*.22,y-h*.53),(x+w*.5,y-h*.16),(x+w*.47,y+h*.22),(x+w*.16,y+h*.53),(x-w*.26,y+h*.47),(x-w*.48,y+h*.2)])
    i=Polygon([(x-w*.5+t*.95,y-h*.05),(x-w*.16,y-h*.5+t*.72),(x+w*.18,y-h*.5+t*.64),(x+w*.5-t*.98,y-h*.12),(x+w*.5-t*1.05,y+h*.16),(x+w*.10,y+h*.5-t*.70),(x-w*.18,y+h*.5-t*.78)])
    return sm(list(o.exterior.coords)[:-1]).difference(i)
def mirror(g,x):return affinity.scale(g,-1,1,origin=(x,0))
t=54
def tuk(x0,x1,y,h):
    '''짧은 곁줄기: 돌을 쪼듯 세모로 튀어나온 쐐기'''
    return sm([(x0-9,y-h*.30),(x0+(x1-x0)*.45,y-h*.40),(x1-h*.30,y-h*.86),(x1+h*.12,y-h*.02),(x1-h*.22,y+h*.46),(x0-9,y+h*.42)])

def fr(x0,y0,x1,y1,t,k=.05,top=0):
    """ㅁ: 네 획을 따로 얹지 않고 한 덩어리로 끊는다. 바깥은 여덟 칼, 속은 네 칼"""
    w=x1-x0;f=lambda x:-(x-x0)*k
    o=[(x0-3,y0+8),(x0+t*.30,y0-t*.24),(x0+w*.5,y0+f(x0+w*.5)+2),(x1-t*.5,y0+f(x1)-t*.10),(x1-t*.2,y0+f(x1)-t*.42),(x1+t*.30,y0+f(x1)+t*.20),(x1+2,(y0+y1)/2),(x1+t*.16,y1-t*.18),(x1-t*.30,y1+t*.34),(x1-t*.72,y1),(x0+t*.8,y1+1),(x0+t*.28,y1+t*.34),(x0-t*.14,y1-t*.10),(x0+4,(y0+y1)/2)]
    i=[(x0+t*.92,y0+t*.56),(x1-t*.92,y0+t*.56+f(x1)*.8),(x1-t*.98,y1-t*.60),(x0+t*.98,y1-t*.56)]
    return sm(o).difference(Polygon(i).buffer(2))
def bi(x0,y0,x1,y1,t):
    """ㅂ: 두 기둥과 두 가로를 이은 한 덩어리"""
    m=y0+(y1-y0)*.47;v=t*.92
    o=[(x0-t*.06,y0+4),(x0+t*.34,y0-t*.32),(x0+v+4,y0+t*.12),(x0+v-3,m-t*.30),(x1-v+3,m-t*.38),(x1-v-3,y0-6),(x1-v+t*.36,y0-12-t*.32),(x1+t*.10,y0-12+t*.12),(x1-3,(y0+y1)/2),(x1+t*.12,y1-t*.16),(x1-t*.30,y1+t*.36),(x1-t*.70,y1),(x0+t*.76,y1+2),(x0+t*.28,y1+t*.36),(x0-t*.12,y1-t*.10),(x0+4,(y0+y1)/2)]
    i=[(x0+v-2,m+t*.34),(x1-v+2,m+t*.28),(x1-v,y1-t*.56),(x0+v,y1-t*.52)]
    return sm(o).difference(Polygon(i).buffer(2))
hae=U([dot(92,8,t*.86,4),heng(8,164,86,t*.80),loop(90,198,140,150,t*.88), shu(216,40,262,t*.86),shu(288,-14,326,t),tuk(226,276,146,38)])
nam=U([shu(42,8,112,t*.96),heng(30,184,128,t*.88,.10), shu(240,-18,166,t),tuk(260,322,76,46),
       fr(52,226,272,318,t)])
bae=U([bi(6,14,170,240,t), shu(224,34,264,t*.86),shu(296,-14,326,t),tuk(236,284,146,38)])
chu=U([dot(150,-22,t*.84,6),heng(36,266,44,t*.84,.06),pie(150,52,24,160,t*.84),na(150,64,256,148,t*.82), heng(-10,312,248,t*.92,.03,1.0,.80),sm([(128,246),(182,246),(178,286),(183,318),(158,344),(127,326),(131,286)])])
if __name__=='__main__':
    W,H=1366,1024;S=[];R=random.Random(4)
    teal='#0f7f86'
    # 짐칸 골판: 세로 골 24줄
    S.append(f'<defs><linearGradient id="r" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#0a6a72"/><stop offset=".10" stop-color="#17939a"/><stop offset=".5" stop-color="#138a91"/><stop offset=".62" stop-color="#0f7d84"/><stop offset=".72" stop-color="#07545c"/><stop offset=".80" stop-color="#0c7078"/><stop offset="1" stop-color="#0e7980"/></linearGradient><linearGradient id="v" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".16"/><stop offset=".45" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#012a30" stop-opacity=".22"/></linearGradient><pattern id="p" width="62" height="1024" patternUnits="userSpaceOnUse"><rect width="62.5" height="1024" fill="url(#r)"/></pattern><pattern id="sh" width="62" height="1024" patternUnits="userSpaceOnUse"><rect x="38" width="10" height="1024" fill="#00262b" opacity=".17"/><rect x="2" width="8" height="1024" fill="#fff" opacity=".13"/></pattern></defs>')
    S.append(f'<rect width="{W}" height="{H}" fill="url(#p)"/>')
    g=[];x=46;s=.955
    for a in (hae,nam,bae,chu):
        a=affinity.scale(a,s,s*1.72,origin=(0,0));b=a.bounds;g.append(affinity.translate(a,x-b[0],132));x+=b[2]-b[0]+13
    big=U(g);b=big.bounds;print(b);k=(W-92)/(b[2]-b[0]);big=affinity.scale(big,k,k,origin=(46,132))
    S.append(P(affinity.translate(big,10,12),'#083c44'));S.append(P(big,'#ffd21f'))
    import subprocess
    T='/home/user/hangseokemail-spec.github.io/core/design/study/teams/P/tools'
    line='밭에서 새벽 도매시장까지 하룻밤에 달립니다'
    f=subprocess.run(['python3',T+'/gf.py','Black Han Sans','400',line],capture_output=True,text=True).stdout
    S.append(f'<rect y="852" width="{W}" height="104" fill="#ffd21f"/><text x="46" y="927" font-family="Black Han Sans" font-size="67" textLength="{W-92}" fill="#b81f1a">{line}</text>')
    open(sys.argv[1],'w').write(S and f'<!doctype html><html lang="ko"><meta charset="utf-8"><title>해남배추</title><style>{f}html,body{{margin:0;background:{teal}}}svg{{display:block;width:100vw;height:100vh}}</style><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">'+''.join(S)+f'<rect width="{W}" height="{H}" fill="url(#sh)"/><rect width="{W}" height="{H}" fill="url(#v)"/></svg></html>')
