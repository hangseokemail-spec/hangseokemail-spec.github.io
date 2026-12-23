s=Sl()
X=[1.1,4.9,8.7,10.6];V=[6,11,18,24];CY=[2.35,2.62,3.05,3.30]
T=[c-v*.1 for c,v in zip(CY,V)];B=[c+v*.1 for c,v in zip(CY,V)]
s.fig(leafy(seed=3),3.35,1.72,.95,name='나무');s.fig(leafy('#D42E74',seed=4),7.35,1.42,.72,name='나무')
riv=Polygon([(.08,2.3)]+list(zip(X,T))+[(13.45,.88),(13.45,5.72)]+list(zip(X,B))[::-1])
s.put(riv,BLUE,'강. 폭 0.2인치가 1천 명',edge=.012,step=.7,bow=.012,jit=.002,tol=.004)
for x,y,L,c in [(1.75,2.05,.7,DEEP),(3.55,2.35,.9,WAVE),(5.6,3.55,1.3,WAVE),(7.0,1.85,1.0,DEEP),(7.0,4.1,1.3,DEEP),(9.05,1.7,1.0,WAVE),(9.1,4.6,1.1,WAVE),(11.2,1.35,1.6,WAVE),(11.3,4.95,1.7,WAVE),(9.2,3.0,.9,DEEP)]:s.wave(x,y,L,c)
MEAS=[]
for i,(x,t,b) in enumerate(zip(X,T,B)):
    w=.30+.05*i;g=s.put(Polygon([(x-w,t),(x+w,t),(x+w*.94,b),(x-w*.96,b)]),WHITE,f'다리 {V[i]}천 명',jit=0,bow=.008);MEAS.append(g.bounds[3]-g.bounds[1])
    y=t+.16
    while y<b-.1:
        s.put(Polygon([(x-w*.98,y),(x+w*.98,y+R.uniform(-.02,.02)),(x+w*.98,y+.028),(x-w*.98,y+.03)]),BLUSH,'널빤지 틈',jit=.004,bow=.004);y+=R.uniform(.17,.24)
    for y in np.arange(t+.35,b-.2,.62):
        for sd in(-1,1):s.put(Polygon([(x+sd*w,y),(x+sd*(w+.1),y+.01),(x+sd*(w+.1),y+.09),(x+sd*w,y+.1)]),WHITE,'다리 기둥',jit=.005)
k=0
for i,ys in enumerate([[2.75],[2.35,3.35],[2.15,3.15,4.2],[1.85,2.85,3.85,4.95]]):
    for j,y in enumerate(ys):
        f=[walk(**W_([1,4,3,0][k%4],leg=INK,st=k%3)),stand(**C([3,1,4][k%3],leg=INK,b=(BLUSH,BLUSH),st=(k+1)%3)),runner(**W_(1,leg=INK,st=2))][[0,1,0,2,1,0,1,0,1,2][k]]
        s.fig(f,X[i]+(-.04 if j%2 else .02),y,.78,flip=(j%2==1),name='다리를 건너는 사람');k+=1
for i,(l,v,z) in enumerate([('첫해','6천',36),('3회','1만 1천',38),('5회','1만 8천',44)]):
    hh=z/72*1.12;s.text(X[i]-1.5,T[i]-hh-.06,3,hh,v,z,WHITE,BIG,al='c');s.text(X[i]-1,T[i]-hh-.44,2,.4,l,24,INK,al='c')
s.text(X[3]-1,.42,2,.4,'작년',26,INK,al='c')
s.text(11.2,1.75,2.2,2.6,['2만',['4천',(' 명',{'size':40})]],88,WHITE,BIG,sp=.9)
s.fig(sit(**C(2,st=1)),2.35,1.86,.95,name='앉아 읽는 사람')
s.fig(lie(**C(1)),6.5,1.57,.8,name='엎드려 읽는 사람')
s.word('첫해의',.55,4.35,.62);s.word('네 배가 왔어요',.55,5.16,1.4,space=.12)
s.text(.58,6.86,7,.4,'사흘 동안 온 사람 수를 강폭으로 그렸다',20);s.text(4.75,6.96,2,.3,'지어낸 예',12)
s.fig(bird('egret'),10.5,7.2,1.2,name='백로');s.fig(stand(**C(0,st=1)),11.65,7.2,1.3,name='서서 읽는 사람');s.fig(walk(**W_(5,st=0)),12.35,7.2,.9,name='아이');s.fig(bird('dog',INK),12.95,7.2,.42,flip=True,name='개')
s.fig(bird('duck',INK,leg=WHITE),12.4,5.45,.3,name='물새')
s.fig(paperboat(),3.0,2.75,.95,name='종이배');s.fig(paperboat(),6.75,3.35,1.35,rot=3,name='종이배')
s.fig(bird('duck'),6.0,2.15,.3,flip=True,name='물새');s.fig(bird('duck',INK,leg=WHITE),7.6,2.3,.26,name='물새')
