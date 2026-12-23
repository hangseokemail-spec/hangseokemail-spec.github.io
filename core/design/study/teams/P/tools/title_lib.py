"""제목 글씨 견본을 만드는 공용 도구: 구글 글꼴의 윤곽을 다각형으로 뜯고(polys), SVG 길로 되돌리고(path), demo.html과 demo.jpg를 쓴다(write). shapely, numpy, fonttools가 필요하다."""
import re,base64,urllib.request,urllib.parse,io,subprocess,sys,math,random,os
import numpy as np
S=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..'))
def face(fam,w,t):
    if fam=='Pretendard':
        f={100:'Thin',200:'ExtraLight',300:'Light',400:'Regular',500:'Medium',600:'SemiBold',700:'Bold',800:'ExtraBold',900:'Black'}[w]
        return subprocess.run(['python3',S+'/teams/P/tools/gf.py','--local',f'{os.path.expanduser('~')}/.fonts/Pretendard-{f}.otf','PtdS',str(w),t],capture_output=True,text=True,check=True).stdout
    return subprocess.run(['python3',S+'/teams/P/tools/gf.py',fam,str(w),t],capture_output=True,text=True,check=True).stdout
def ttf(fam,w,t):
    """옛 브라우저인 척해 ttf 조각을 받는다: 윤곽을 뜯어고칠 때"""
    from fontTools.ttLib import TTFont
    c=urllib.request.urlopen(urllib.request.Request('https://fonts.googleapis.com/css2?family=%s:wght@%s&text=%s'%(urllib.parse.quote_plus(fam),w,urllib.parse.quote(t)),headers={'User-Agent':'Mozilla/4.0'})).read().decode()
    u=re.search(r'url\((.*?)\)',c)[1]
    return TTFont(io.BytesIO(urllib.request.urlopen(u).read()))
def polys(font,ch,n=10):
    """글자 하나를 (바깥 획 덩어리) shapely 다각형 목록으로. y는 아래로."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    gs=font.getGlyphSet();g=font.getBestCmap()[ord(ch)];p=DecomposingRecordingPen(gs);gs[g].draw(p)
    U=font['head'].unitsPerEm;C=[];cur=[]
    for op,a in p.value:
        if op=='moveTo':cur=[a[0]]
        elif op=='lineTo':cur.append(a[0])
        elif op=='qCurveTo':
            pts=list(a);p0=cur[-1]
            for i in range(len(pts)-1):
                c=pts[i];e=pts[i+1] if i==len(pts)-2 else ((pts[i][0]+pts[i+1][0])/2,(pts[i][1]+pts[i+1][1])/2)
                for k in range(1,n+1):
                    s=k/n;cur.append(((1-s)**2*p0[0]+2*s*(1-s)*c[0]+s*s*e[0],(1-s)**2*p0[1]+2*s*(1-s)*c[1]+s*s*e[1]))
                p0=e
        elif op=='curveTo':
            p0=cur[-1];a1,b1,e=a
            for k in range(1,n+1):
                s=k/n;cur.append(tuple((1-s)**3*p0[i]+3*s*(1-s)**2*a1[i]+3*s*s*(1-s)*b1[i]+s**3*e[i] for i in(0,1)))
        elif op in('closePath','endPath'):C.append([(x/U,-y/U) for x,y in cur])
    from functools import reduce
    P=[Polygon(c) for c in C if len(c)>2]
    area=lambda c:sum(c[i][0]*c[(i+1)%len(c)][1]-c[(i+1)%len(c)][0]*c[i][1] for i in range(len(c)))
    big=max(C,key=lambda c:abs(area(c)));sg=1 if area(big)>0 else -1
    out=unary_union([q.buffer(0) for q,c in zip(P,C) if area(c)*sg>0])
    ho=[q.buffer(0) for q,c in zip(P,C) if area(c)*sg<0]
    if ho: out=out.difference(unary_union(ho))
    adv=font['hmtx'][g][0]/U
    return (list(out.geoms) if hasattr(out,'geoms') else [out]),adv
def path(g,d=1):
    gs=list(g.geoms) if hasattr(g,'geoms') else [g];s=''
    for q in gs:
        for r in [q.exterior]+list(q.interiors):
            c=list(r.coords)[:-1];s+='M'+'L'.join(f'{x:.{d}f} {y:.{d}f}' for x,y in c)+'Z'
    return s
def write(id,css,body,faces):
    d=f'{S}/elements/{id}';os.makedirs(d,exist_ok=True)
    h='<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>견본</title><style>'+''.join(faces)+'*{margin:0;padding:0;box-sizing:border-box}html,body{width:1366px;height:1024px;overflow:hidden}body{position:relative;word-break:keep-all;-webkit-font-smoothing:antialiased;font-synthesis:none}svg.art{position:absolute;inset:0;width:1366px;height:1024px}'+css+'</style></head><body>'+body+'</body></html>'
    open(d+'/demo.html','w').write(h)
    r=subprocess.run(['node',S+'/teams/P/tools/shot.js',d+'/demo.jpg','file://'+d+'/demo.html','1366','1024','0','500'],capture_output=True,text=True)
    print(id,len(h)//1024,'KB',r.stdout.strip()[-200:],r.stderr[-300:])
