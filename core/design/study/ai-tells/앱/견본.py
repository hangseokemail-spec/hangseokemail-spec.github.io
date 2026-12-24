import os,sys,json,re
D=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
T={t['id']:t for t in json.load(open(D+'ai-tells/앱/tells.json'))}
CSS='''*{box-sizing:border-box;margin:0;padding:0}html,body{width:100%;height:100%;overflow:hidden;background:#fff}
body{word-break:keep-all;font-family:Pretendard,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased;color:#15171a}
#st{position:absolute;left:0;top:0;width:1366px;height:1024px;transform-origin:0 0;background:#fff}
h2{position:absolute;top:18px;font-size:27px;font-weight:800;line-height:36px}h2.l{left:28px;color:#6d6a66}h2.r{left:716px}
.p{position:absolute;top:72px;width:678px;height:800px;overflow:hidden}.p.l{left:0}.p.r{left:688px}.p *{position:absolute;white-space:nowrap}.p svg *{position:static}
.p .f{position:static}.p span{position:static}
.n{position:absolute;left:28px;top:892px;width:640px}.n div{display:flex;align-items:center;height:36px;font-size:17px}.n b{width:128px;font-weight:600}.n svg{display:block}.n em{font-style:normal;margin-left:14px;font-weight:700}
.h{position:absolute;left:716px;top:894px;width:622px;font-size:21px;line-height:32px}'''
FIT="function fit(){const s=document.getElementById('st'),k=Math.min(innerWidth/1366,innerHeight/1024);s.style.transform=`translate(${(innerWidth-1366*k)/2}px,${(innerHeight-1024*k)/2}px) scale(${k})`}addEventListener('resize',fit);fit()"
def dots(a,n,c):
    w=10.6;return f'<svg width="{n*w:.0f}" height="20">'+''.join(f'<rect x="{i*w:.1f}" y="2" width="8" height="16" fill="{c if i<a else "#dcdad7"}"/>' for i in range(n))+'</svg>'
def page(i,tid,name,css,L,R,how):
    s=T[tid]['수'];rows=''.join(f'<div><b>{k}</b>{dots(*s[x],c)}<em>{s[x][1]}장 중 {s[x][0]}장</em></div>' for k,x,c in(('AI가 만든 앱','AI합계','#d8402a'),('잘 만든 사람','사람_잘만든','#15171a'),('평범한 사람','사람_평범한','#15171a')))
    os.makedirs(D+'elements/'+i,exist_ok=True)
    open(D+f'elements/{i}/demo.html','w').write(f'<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{name}</title>\n<style>{CSS}\n{css}</style>\n<div id="st"><h2 class="l">이래서 AI 같다</h2><h2 class="r">이렇게 바꾼다</h2>\n<div class="p l">{L}</div>\n<div class="p r">{R}</div>\n<div class="n">{rows}</div><p class="h">{how}</p></div>\n<script>{FIT}</script></html>\n')
def t(x,y,s,txt,w=400,c='',e='',a='l'):
    pos={'l':f'left:{x}px','r':f'right:{678-x}px','c':f'left:{x}px;transform:translateX(-50%)'}[a]
    return f'<div style="{pos};top:{y}px;font-size:{s}px;font-weight:{w};line-height:1.25;{"color:"+c+";" if c else ""}{e}">{txt}</div>'
def b(x,y,w,h,bg,r=0,e='',inn=''):return f'<div style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:{bg};border-radius:{r}px;{e}">{inn}</div>'
def svg(s,e=''):return f'<svg style="left:0;top:0;{e}" width="678" height="800" viewBox="0 0 678 800">{s}</svg>'
X={}
# 1 작은 회색 글: 오늘 수업
def tiny():
    P=[('1','09:00','2학년 4반','세포 호흡','생물실, 현미경 여섯 대'),('2','10:00','2학년 1반','세포 호흡','생물실, 효모와 설탕물'),('3','11:00','1학년 3반','물질대사','교실, 활동지 스물여덟 장'),('4','12:00','2학년 6반','광합성','생물실, 시금치와 거름종이'),('6','14:40','3학년 2반','유전 문제 풀이','교실, 오답 모음')]
    def one(big):
        g='#9aa3ad' if not big else '#15171a';o=b(0,0,678,800,'#f1f4f6')
        o+=t(40,36,30,'목요일 수업',800)+t(638,46 if not big else 40,12 if not big else 22,'12월 24일, 다섯 시간',500,g,a='r')
        for i,(n,h,c,s,d) in enumerate(P):
            y=106+i*136;now=i==2
            if now:o+=b(0,y-1,678,137,'#ffd21f')
            elif i!=3:o+=b(40,y-1,598,2,'#cfd6dc')
            o+=t(40,y+(24 if big else 32),64 if big else 52,n,800,e='letter-spacing:-2px')
            gc='#6b5a10' if now and not big else g
            if big:o+=t(128,y+16,34,c,800)+t(128,y+62,23,s,600)+t(128,y+94,19,d,500)+t(638,y+20,28,h,600,a='r')
            else:o+=t(128,y+38,18,c,700)+t(128,y+64,12,s,500,gc)+t(128,y+83,11,d,500,gc)+t(638,y+58,12,h,500,gc,a='r')
            if now:o+=t(638,y+(72 if big else 80),22 if big else 11,'지금 수업 중',700,'#15171a' if big else gc,a='r')
        return o
    return one(0),one(1)
X['ai-app-tiny-gray']=('tiny-gray','작은 회색 글',tiny,'교실 뒤에서도 읽히게 키운다. 가장 작은 글이 19px이고 회색을 쓰지 않는다. 비워 두었던 자리를 글자가 채운다.')
# 2 카드로 덮인 화면: 날씨
def skin():
    H=[(9,-1),(11,2),(13,5),(15,6),(17,3),(19,0),(21,-2)];W=[('금',-4,3),('토',-6,1),('일',-3,5),('월',0,8)]
    sun=lambda x,y,r:f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffcf33"/>'
    c=lambda x,y,w,h:b(x,y,w,h,'#fff',22,'box-shadow:0 6px 22px rgba(30,60,110,.10)')
    L=b(0,0,678,800,'#e6eef8')+c(28,28,622,226)+c(28,274,622,226)+c(28,520,301,252)+c(349,520,301,252)
    L+=t(58,54,20,'대구, 오후 1시',600)+t(56,88,104,'5°',800,e='letter-spacing:-4px')+t(58,214,18,'맑고 바람이 약하다',500)+svg(sun(552,140,52))
    pts=[(80+i*86,430-v*9) for i,(h,v) in enumerate(H)]
    L+=t(58,294,20,'시간마다',700)+svg('<polyline fill="none" stroke="#1d5fd1" stroke-width="4" points="'+' '.join(f'{x},{y}' for x,y in pts)+'"/>'+''.join(f'<circle cx="{x}" cy="{y}" r="6" fill="#1d5fd1"/>' for x,y in pts))
    for (x,y),(h,v) in zip(pts,H):L+=t(x,y-36,19,f'{v}°',700,a='c')+t(x,464,16,f'{h}시',500,a='c')
    L+=t(58,540,20,'나흘',700)
    for i,(d,lo,hi) in enumerate(W):L+=t(58,580+i*44,20,d,600)+t(210,580+i*44,20,f'{lo}°',500,'#1d5fd1',a='r')+t(299,580+i*44,20,f'{hi}°',700,a='r')
    L+=t(379,540,20,'해',700)+svg('<path d="M392 690A108 100 0 0 1 608 690" fill="none" stroke="#c4d2e6" stroke-width="4"/>'+sun(520,592,13))+t(392,704,18,'07:33',600,a='l')+t(608,704,18,'17:17',600,a='r')
    # 바꾼 쪽: 하늘 하나, 온도 선이 땅
    pp=[(0,-2)]+[(56+i*94.5,v) for i,(h,v) in enumerate(H)]+[(678,-3)];Y=lambda v:470-v*15;q=[(x,Y(v)) for x,v in pp]
    d=f'M{q[0][0]} {q[0][1]}'+''.join(f'C{(q[i][0]+q[i+1][0])/2} {q[i][1]} {(q[i][0]+q[i+1][0])/2} {q[i+1][1]} {q[i+1][0]} {q[i+1][1]}' for i in range(len(q)-1))
    R=b(0,0,678,800,'#8fc1f2')+svg('<path d="M-12 430A230 240 0 0 1 447 430" fill="none" stroke="#fff" stroke-width="3" stroke-dasharray="2 9" stroke-linecap="round"/>'+sun(245,192,58)+f'<path d="{d}V800H0Z" fill="#143a78"/>')
    R+=t(40,30,22,'대구, 오후 1시',700)+t(652,34,190,'5°',800,a='r',e='letter-spacing:-8px')+t(638,262,24,'맑고 바람이 약하다',600,a='r')
    for (x,v),(h,_) in zip(pp[1:-1],H):R+=t(x,Y(v)+14,23,f'{v}°',800,'#fff',a='c')+t(x,Y(v)+44,17,f'{h}시',500,'#fff',a='c')
    R+=t(456,346,19,'해 짐 17:17',700)+t(24,346,19,'해 뜸 07:33',700)
    for i,(dd,lo,hi) in enumerate(W):
        x=40+i*158;R+=t(x,620,22,dd,700,'#fff')+t(x-2,648,56,f'{hi}°',800,'#ffcf33',e='letter-spacing:-2px')+t(x,722,24,f'{lo}°',600,'#a9cdf8')
    return L,R
X['ai-app-card-skin']=('card-share','카드로 덮인 화면',skin,'상자를 걷고 자료가 바탕이 되게 한다. 온도 선이 땅이 되고 해가 지나는 길이 하늘이 된다. 묶음은 색과 거리로 가른다.')
# 3 상자 속 상자: 여행 셈
def nest():
    G=[('가는 길',[('기차 네 자리','198,400'),('렌터카 이틀','146,000')],'344,400'),('자는 곳',[('바닷가 한옥','230,000')],'230,000'),('먹기',[('첫날 저녁','92,000'),('둘째 날 점심','61,000')],'153,000')]
    L=b(0,0,678,800,'#fdeee7')+b(28,28,622,744,'#fff',26,'border:1px solid #f0d8cc')+t(60,54,24,'강릉 이틀',800)+b(442,46,176,46,'#fdeee7',14)+t(530,55,20,'727,400원',800,a='c');y=112
    for g,it,s in G:
        h=70+len(it)*78;L+=b(52,y,574,h,'#fff7f3',20,'border:1px solid #f0d8cc')+t(74,y+16,19,g,700)+b(486,y+12,120,34,'#fff',10,'border:1px solid #f0d8cc')+t(546,y+18,17,s,700,a='c')
        for k,(n,m) in enumerate(it):L+=b(68,y+62+k*76,542,66,'#fff',12,'border:1px solid #f0d8cc')+t(88,y+83+k*76,18,n,500)+t(590,y+83+k*76,18,m,600,a='r')
        y+=h+16
    R=b(0,0,678,800,'#ff6b3d')+t(40,34,30,'강릉 이틀',800)+t(638,22,92,'727,400<span style="font-size:34px;letter-spacing:0;margin-left:8px">원</span>',800,a='r',e='letter-spacing:-4px');y=172
    for g,it,s in G:
        R+=b(40,y,598,4,'#15171a')+t(40,y+18,30,g,800)+t(638,y+16,34,s,800,a='r')
        for k,(n,m) in enumerate(it):R+=t(200,y+76+k*48,22,n,500)+t(638,y+76+k*48,22,m,500,a='r')
        y+=92+len(it)*48+24
    return L,R
X['ai-app-box-in-box']=('card-nest','상자 속 상자',nest,'상자는 하나도 남기지 않는다. 굵은 줄 하나가 묶음을 열고, 들여쓰기가 속한 것을 알린다. 숫자는 오른쪽 끝에 맞춘다.')
# 4 옅은 네모 속 아이콘
def tile():
    I=[('물','다섯 잔','여덟 잔까지 세 잔','#dff0ff','#2b7fd6','<path d="M20 6C27 15 31 20 31 26A11 11 0 0 1 9 26C9 20 13 15 20 6Z" fill="none" stroke="#2b7fd6" stroke-width="3"/>'),('걸음','7,420','만 걸음까지 2,580','#e3f5e4','#2e9a48','<path d="M8 30L16 14L23 24L32 9" fill="none" stroke="#2e9a48" stroke-width="3"/>'),('잠','6시간 30분','23:40에 자서 06:10에 깸','#ebe6fb','#6a4fd0','<path d="M27 26A13 13 0 1 1 17 8A11 11 0 0 0 27 26Z" fill="none" stroke="#6a4fd0" stroke-width="3"/>'),('책','140쪽','320쪽 가운데','#fdecd8','#d87a1a','<path d="M20 11C15 7 10 7 6 9V31C10 29 15 29 20 33C25 29 30 29 34 31V9C30 7 25 7 20 11ZV33" fill="none" stroke="#d87a1a" stroke-width="3"/>')]
    L=b(0,0,678,800,'#eef1f3')+t(40,34,30,'오늘 하루',800);R=L
    for i,(n,v,d,bg,c,ic) in enumerate(I):
        y=104+i*172
        if i:L+=b(40,y,598,2,'#cfd5d9');R+=b(40,y,598,2,'#15171a')
        L+=b(40,y+54,64,64,bg,18)+f'<svg style="left:52px;top:{y+66}px" width="40" height="40">{ic}</svg>'+t(132,y+40,20,n,600)+t(132,y+66,36,v,800)+t(132,y+114,18,d,500)
        R+=t(40,y+30,22,n,700)+t(38,y+56,46,v,800,e='letter-spacing:-1px')+t(40,y+118,18,d,500)
    s=''
    for k in range(8):
        x=334+k*39;f=k<5;s+=f'<path d="M{x} {150}h31l-4 82h-23z" fill="{"#cfe6fb" if f else "none"}" stroke="#15171a" stroke-width="2.5"/>'+(f'<path d="M{x+1.4} 172h28.2l-3 58h-22.2z" fill="#2b7fd6"/>' if f else '')
    for k in range(10):
        x=352+k*30;y=372+(14 if k%2 else -14);f=k<7;s+=f'<g transform="translate({x} {y}) rotate(90)" fill="{"#2e9a48" if f else "#c3cace"}"><path d="M-9 -9C-9 -19 -4 -23 1 -23C8 -23 11 -16 9 -8C8 -3 7 0 6 4H-6C-6 0 -9 -4 -9 -9Z"/><path d="M-6 8H6V12A6 7 0 0 1 -6 12Z"/></g>'
    X0=334;U=304/12;A=X0+(23+40/60-21)*U;B=X0+(30+10/60-21)*U
    s+=f'<rect x="{X0}" y="500" width="304" height="70" fill="#ffd64a"/><rect x="{X0+U*.0:.1f}" y="500" width="{B-X0:.1f}" height="70" fill="#a9b7e8"/><rect x="{A:.1f}" y="500" width="{B-A:.1f}" height="70" fill="#1c2560"/><circle cx="{(A+B)/2:.1f}" cy="535" r="19" fill="#ffd64a"/><circle cx="{(A+B)/2+10:.1f}" cy="528" r="17" fill="#1c2560"/>'
    s+='<rect x="334" y="716" width="304" height="10" fill="#15171a"/>'
    for k in range(32):s+=f'<rect x="{334+k*9.5:.1f}" y="{656 if k<14 else 672}" width="6" height="{60 if k<14 else 44}" fill="{"#d87a1a" if k<14 else "#c9cfd3"}"/>'
    R+=svg(s)+t(A,574,17,'23:40',600,a='c')+t(B,574,17,'06:10',600,a='c')
    return L,R
X['ai-app-icon-tile']=('icon-tile','옅은 네모 속 아이콘',tile,'아이콘이 앉던 자리에 양이 보이는 그림을 놓는다. 물은 잔으로, 걸음은 발자국으로, 잠은 밤의 길이로, 책은 넘긴 두께로 보인다.')
# 5 똑같은 상자 한 줄: 구구단 결과
def row():
    ink='#fff';L=b(0,0,678,800,'#0f7a5a')+t(40,34,30,'구구단 끝!',800,ink)
    K=[('맞힌 문제','42개'),('걸린 시간','3분 10초'),('이어 맞히기','11번'),('다시 볼 단','7단')]
    for i,(n,v) in enumerate(K):
        x=28+i*157;L+=b(x,110,149,150,'#fff',16)+t(x+18,130,17,n,600)+t(x+18,178,31,v,800,e='letter-spacing:-1px')
    def grid(x0,y0,w,h,fs,lw):
        s='';o='';bad={4,6,7,8,9}
        for k in range(1,10):
            i,j=(k-1)%3,(k-1)//3;x,y=x0+i*(w+10),y0+j*(h+10);z=k in bad
            o+=b(x,y,w,h,'#ffd21f' if z else '#0b6248')+t(x+w/2,y+h/2-fs*.62,fs,f'7×{k}',800 if z else 600,'#15171a' if z else '#fff',a='c')
        return o
    L+=t(40,296,22,'7단에서 다섯 번 틀렸다',700,ink)+grid(40,344,192.6,92,34,0)+b(40,690,598,72,'#ffd21f',16)+t(339,707,28,'7단만 다시',800,a='c')
    R=b(0,0,678,800,'#0f7a5a')+t(40,34,30,'구구단 끝!',800,ink)+t(26,46,290,'7단',800,'#ffd21f',e='letter-spacing:-18px;line-height:1.1')
    R+=t(638,250,24,'에서 다섯 번 틀렸다',700,ink,a='r')
    R+=grid(40,372,192.6,68,30,0)
    R+=t(40,620,22,'42개 맞힘 &nbsp; 3분 10초 &nbsp; 11번 이어 맞힘',600,ink)
    R+=b(40,690,598,72,'#ffd21f',16)+t(339,707,28,'7단만 다시',800,a='c')
    return L,R
X['ai-app-equal-row']=('equal-row','똑같은 상자 한 줄',row,'넷 가운데 지금 할 일을 정하는 하나만 아홉 배로 키운다. 나머지 셋은 상자 없이 한 줄로 내린다.')
# 6 번진 빛: 집중 시계
def glow():
    from math import sin,cos,pi
    def ring(r,a,w,c):
        x,y=339+r*sin(a),372-r*cos(a);return f'<path d="M339 {372-r}A{r} {r} 0 {1 if a>pi else 0} 1 {x:.1f} {y:.1f}" fill="none" stroke="{c}" stroke-width="{w}"/>'
    a=2*pi*17/25;top=t(40,34,30,'글쓰기',800,'#fff')+t(638,40,22,'세 번째 25분',600,'#fff',a='r')
    L=b(0,0,678,800,'#10162b')+b(129,162,420,420,'#ff5c7a',210,'filter:blur(70px);opacity:.55')+top+svg('<circle cx="339" cy="372" r="190" fill="#10162b"/><circle cx="339" cy="372" r="190" fill="none" stroke="#2a3355" stroke-width="22"/>'+ring(190,a,22,'#ff5c7a'))+t(339,308,100,'17:00',800,'#fff',a='c',e='letter-spacing:-4px')
    L+=b(189,668,300,76,'#ff5c7a',38,'box-shadow:0 14px 44px rgba(255,92,122,.65)')+t(339,687,28,'멈추기',800,'#10162b',a='c')
    x,y=339+262*sin(a),372-262*cos(a);s='<circle cx="339" cy="372" r="262" fill="#2a3355"/>'+f'<path d="M339 372V110A262 262 0 1 1 {x:.1f} {y:.1f}Z" fill="#ff5c7a"/>'
    for k in range(25):
        q=2*pi*k/25;r1=262;r0=236 if k%5 else 214;s+=f'<path d="M{339+r0*sin(q):.1f} {372-r0*cos(q):.1f}L{339+r1*sin(q):.1f} {372-r1*cos(q):.1f}" stroke="#10162b" stroke-width="{4 if k%5 else 7}"/>'
    R=b(0,0,678,800,'#10162b')+top+svg(s)+t(438,300,128,'17',800,'#10162b',a='c',e='letter-spacing:-6px')+t(438,446,26,'분 남음',800,'#10162b',a='c')
    R+=b(189,668,300,76,'#ff5c7a',38)+t(339,687,28,'멈추기',800,'#10162b',a='c')
    return L,R
X['ai-app-glow']=('glow','번진 빛',glow,'빛을 번지게 하는 대신 색 면을 넓힌다. 남은 시간이 통째로 분홍 조각이 되어 멀리서도 얼마나 남았는지 보인다.')
if __name__=='__main__':
    for i,(tid,name,f,how) in X.items():
        l,r=f();page(i,tid,name,'',l,r,how)
