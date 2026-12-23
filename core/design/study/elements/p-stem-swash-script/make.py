import sys,os,subprocess;H=os.path.dirname(os.path.abspath(__file__));T=H+'/../../teams/P/tools';sys.path.insert(0,T)
from letter import *
from shapely.ops import transform
# 점마다 (x,y,굵기). 내려긋는 획은 굵게, 옮겨 가는 획은 가늘게. 마지막 ㅣ가 꼬리가 되어 낱말 밑을 받친다
K=88
C=lambda g,x,y,a=-24:chop(g,x,y,a,R=170)
G=[
 # 소
 C(silk([(372,150,K),(368,240,K),(318,350,K-8),(236,432,52),(150,470,10)]),372,196),
 silk([(330,322,30),(376,390,K-14),(440,446,K),(520,446,46),(580,394,8)]),
 silk([(342,486,54),(338,540,66),(332,600,66)],8),
 silk([(128,668,8),(190,612,50),(300,604,74),(420,618,70),(530,580,34),(604,470,14),(640,392,20)]),
 # 나
 silk([(616,440,14),(652,362,56),(662,400,K),(646,500,K),(676,584,72),(748,576,34),(820,484,14),(850,400,14)],13),
 C(silk([(872,150,K),(872,300,K),(858,480,K),(858,590,K-14),(888,640,8)]),872,196),
 # 기
 silk([(868,440,40),(926,430,38),(976,384,20),(1022,322,44),(1090,306,66),(1172,300,70),(1190,350,K),(1160,470,K),(1084,580,54),(980,640,8)],13),
 # ㅣ와 꼬리
 C(silk([(1318,150,K),(1318,320,K),(1306,480,K),(1282,630,K),(1200,752,66),(1050,800,42),(860,772,38),(640,728,62),(420,752,84),(250,832,66),(196,900,30),(240,934,12),(284,912,6)],24),1318,196),
]
g=U(G);g=g.buffer(6).buffer(-11).buffer(5)      # 획이 만나는 구석에 먹이 고이게
g=A.affine_transform(g,[.84,-.18,0,.93,136,2])
paper,ink,sh='#f2a7b5','#0d4a3c','#fff3dc'
svg=f'<rect width="1366" height="1024" fill="{paper}"/>'
svg+=path(sweep(g,13,15).buffer(.5),sh,.2)+path(g,ink,.2)
fnt=subprocess.run([sys.executable,T+'/gf.py','Do Hyeon','400','레몬 소다 여름 한정 355'],capture_output=True,text=True).stdout
svg+=f'<text x="1176" y="884" text-anchor="end" font-family="DH" font-size="78" letter-spacing="3" fill="{ink}">레몬 소다</text>'
open(H+'/demo.html','w').write(page(svg,fnt.replace('Do Hyeon','DH'),title='소나기 소다',bg=paper))
