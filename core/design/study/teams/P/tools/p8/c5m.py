import subprocess,c5
from lib import *
T='/home/user/hangseokemail-spec.github.io/core/design/study/teams/P/tools'
W,H=1366,1024;S=[]
menu=[('묵','4.0','#f6f1e4','#17408b'),('국밥','8.5','#d3222a','#fff8ea'),('만둣국','8.0','#ffc421','#14213d'),('잔치국수','6.5','#17408b','#fff8ea'),('도토리묵밥','7.5','#f6f1e4','#d3222a'),('열무비빔국수','7.0','#0d7a55','#ffe9a8')]
bw=190;gap=(W-6*bw)/7;top=70;bh=880
f=subprocess.run(['python3',T+'/gf.py','Do Hyeon','400','0123456789.'],capture_output=True,text=True).stdout
S.append(f'<rect width="{W}" height="{H}" fill="#8cc4da"/>')
for i,(t,p,bg,fg) in enumerate(menu):
    x=gap+i*(bw+gap);n=len(t)
    S.append(f'<g transform="translate({x:.1f} {top})"><rect x="14" y="16" width="{bw}" height="{bh}" fill="#5f9fb9"/><rect width="{bw}" height="{bh}" fill="{bg}"/>')
    c5.Hh=[0,36,30,25,21,18,15][n];c5.V=[0,38,33,31,30,29,28][n]
    c5.ci.__defaults__=(c5.V,c5.Hh)
    y0=40;y1=bh-108;g=[0,0,34,28,24,21,18][n];h=(y1-y0-g*(n-1))/n;m=22
    for k,ch in enumerate(t):S.append(P(c5.syl(ch,m,y0+k*(h+g),bw-2*m,h),fg))
    S.append(f'<rect x="{m}" y="{bh-86}" width="{bw-2*m}" height="4" fill="{fg}"/><text x="{bw/2}" y="{bh-26}" font-size="54" text-anchor="middle" fill="{fg}" font-family="Do Hyeon">{p}</text></g>')
    for q in(34,bw-34):S.append(f'<path d="M{x+q:.1f} 30v52" stroke="#22313a" stroke-width="7"/>')
S.append(f'<rect y="34" width="{W}" height="16" fill="#6d4a2c"/><rect y="46" width="{W}" height="5" fill="#4b3019"/>')
open('c5.html','w').write(f'<!doctype html><html lang="ko"><meta charset="utf-8"><title>오늘 되는 것 여섯</title><style>{f}html,body{{margin:0;background:#8cc4da}}svg{{display:block;width:100vw;height:100vh}}</style><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">'+''.join(S)+'</svg></html>')
