# 세로 길이만 늘고 줄며 획 굵기는 그대로인 한글: 같은 높이의 천 여섯 장
from lib import *
V=30;Hh=19  # 기둥, 가로획
def ci(c,x,y,w,h,v=V,k=Hh):
    v=min(v,w*.33);k=min(k,h*(.2 if c in 'ㄹㅌㅎ' else .25))
    U=unary_union;r=lambda a,b,e,f:box(x+a,y+b,x+e,y+f)
    if c=='ㄱ':return U([r(0,0,w,k),r(w-v,0,w,h)])
    if c=='ㄴ':return U([r(0,0,v,h),r(0,h-k,w,h)])
    if c=='ㄷ':return U([r(0,0,w,k),r(0,0,v,h),r(0,h-k,w,h)])
    if c=='ㄹ':return U([r(0,0,w,k),r(w-v,0,w,h/2),r(0,h/2-k/2,w,h/2+k/2),r(0,h/2,v,h),r(0,h-k,w,h)])
    if c=='ㅁ':return U([r(0,0,w,h).difference(r(v,k,w-v,h-k))])
    if c=='ㅂ':return U([r(0,0,v,h),r(w-v,0,w,h),r(0,h-k,w,h),r(0,h*.40-k/2,w,h*.40+k/2)])
    if c in 'ㅅㅈㅊ':
        o=[];t=0
        if c=='ㅊ':
            q=max(k,min(h*.16,26));o.append(r(w/2-24,0,w/2+24,q-3 if q>k+3 else k));t=(q if q>k+3 else k)+h*.05
        if c!='ㅅ':o.append(r(0,t,w,t+k));t+=k*.6
        def leg(a):
            p=[(w/2-v*.42,t),(w/2+v*.42,t),(w/2+v*.42,t+(h-t)*.32)] 
            return Polygon([(x+w/2-v*.42,y+t),(x+w/2+v*.42,y+t),(x+w/2+v*.42,y+t+(h-t)*.18),(x+v*1.02,y+h),(x-1,y+h)])
        L=leg(0);R=affinity.scale(L,-1,1,origin=(x+w/2,0));o+=[L,R];return U(o)
    if c=='ㅇ':
        def se(a,b,e,f,n=2.35):
            cx,cy,A,B=(a+e)/2,(b+f)/2,(e-a)/2,(f-b)/2
            return Polygon([(x+cx+A*math.copysign(abs(math.cos(i/60*math.pi))**(2/n),math.cos(i/60*math.pi)),y+cy+B*math.copysign(abs(math.sin(i/60*math.pi))**(2/n),math.sin(i/60*math.pi))) for i in range(120)])
        return se(0,0,w,h).difference(se(v,k,w-v,h-k))
    if c=='ㅋ':return U([r(0,0,w,k),r(w-v,0,w,h),r(0,h*.5-k/2,w-4,h*.5+k/2)])
    if c=='ㅌ':return U([r(0,0,w,k),r(0,0,v,h),r(0,h/2-k/2,w-4,h/2+k/2),r(0,h-k,w,h)])
    if c=='ㅍ':return U([r(0,0,w,k),r(0,h-k,w,h),r(w*.2,0,w*.2+v*.9,h),r(w*.8-v*.9,0,w*.8,h)])
    if c=='ㅎ':
        a=max(k,h*.12);return U([r(w/2-24,0,w/2+24,k),r(0,k+h*.07,w,2*k+h*.07),affinity.translate(ci('ㅇ',0,0,w-6,h-(2*k+h*.13),v,k),x+3,y+2*k+h*.13)])
V1={'ㅏ','ㅑ','ㅓ','ㅕ','ㅣ','ㅐ','ㅔ'}
def syl(s,x,y,w,h):
    n=ord(s)-0xac00;I='ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'[n//588];M='ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'[n%588//28];F=' ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ'[n%28]
    v,k=V,Hh;o=[];g=max(9,min(h*.05,20));bh=0
    if F!=' ':bh=h*(.36 if M in V1 else .33)
    T=h-(bh+g if bh else 0)
    if M in V1:
        d2=M in 'ㅐㅔ';vw={'ㅣ':v,'ㅏ':v+21,'ㅓ':v+21,'ㅑ':v+21,'ㅕ':v+21,'ㅐ':2*v+24,'ㅔ':2*v+40}[M]
        cw=w-vw-11;sx=x+w-vw;bx=box
        o.append(ci(I,x,y,cw,T-(0 if bh else h*.04)))
        if M=='ㅣ':o.append(bx(sx,y-2,sx+v,y+T))
        if M in 'ㅏㅑ':
            o.append(bx(sx,y-2,sx+v,y+T));ys=[.5] if M=='ㅏ' else [.33,.67]
            o+=[bx(sx,y+T*q-k/2,x+w+2,y+T*q+k/2) for q in ys]
        if M in 'ㅓㅕ':
            o.append(bx(x+w-v,y-2,x+w,y+T));ys=[.5] if M=='ㅓ' else [.33,.67]
            o+=[bx(sx-7,y+T*q-k/2,x+w,y+T*q+k/2) for q in ys]
        if M=='ㅐ':o+=[bx(sx,y-2,sx+v*.92,y+T),bx(x+w-v,y-2,x+w,y+T),bx(sx,y+T*.5-k/2,x+w,y+T*.5+k/2)]
        if M=='ㅔ':o+=[bx(x+w-2*v-14,y-2,x+w-v-16,y+T),bx(x+w-v,y-2,x+w,y+T),bx(sx-6,y+T*.45-k/2,x+w-2*v,y+T*.45+k/2)]
        if bh:o.append(ci(F,x+(8 if F!='ㄴ' else 4),y+T+g,w-(8 if F!='ㄴ' else 4),bh))
    else:
        st_=max(T*.17,16);ch=T-k-(st_ if M!='ㅡ' else 0)-(g*.7 if M in 'ㅜㅠㅡ' else g*.35)
        ins=w*.10;o.append(ci(I,x+ins,y,w-2*ins,ch))
        by=y+T-k-(st_ if M in 'ㅜㅠ' else 0);o.append(box(x,by,x+w,by+k))
        c=x+w/2
        if M=='ㅗ':o.append(box(c-v/2,by-st_-g*.35,c+v/2,by+2))
        if M=='ㅛ':o+=[box(c+q-v/2,by-st_-g*.35,c+q+v/2,by+2) for q in(-w*.19,w*.19)]
        if M=='ㅜ':o.append(box(c-v/2,by,c+v/2,by+k+st_))
        if M=='ㅠ':o+=[box(c+q-v/2,by,c+q+v/2,by+k+st_) for q in(-w*.19,w*.19)]
        if bh:o.append(ci(F,x+ins*.6,y+T+g,w-1.2*ins,bh))
    return unary_union(o).buffer(-2.2,join_style='mitre').buffer(4.4,quad_segs=6).buffer(-2.2,join_style='mitre')

