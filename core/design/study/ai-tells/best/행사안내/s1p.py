def dye(f,m):
    o=F();o.p=[[m.get(c,c),g,n] for c,g,n in f.p];return o
# 샘가: 마주 앉아 발을 담근 두 사람
s.fig(bigreader(),3.42,2.99,1.36,flip=True,name='샘에 발을 담그고 읽는 사람')
s.fig(dye(bigreader(),{INK:RED,RED:INK,'#D93308':'#33294F'}),1.22,2.97,1.02,name='마주 앉은 아이')
s.wave(1.78,3.17,.55,WAVE,th=.045,amp=.025);s.wave(2.3,3.24,.6,WAVE,th=.045,amp=.025)
# 변에서 강을 건너는 책 다리
LX,SX,RX=8.12,10.2,12.42;ly,sy,ry=3.32,3.80,3.36
deck=lambda x:ip(x,[LX,SX,RX],[ly,sy,ry])
s.put(Polygon([(LX-.06,ly+.12),(SX,sy+.12),(RX+.06,ry+.12),(RX+.05,ry+.27),(SX,sy+.29),(LX-.05,ly+.27)]),RED,'책 다리 표지',tol=.004,bow=.006)
s.put(Polygon([(LX,ly),(8.9,3.44),(9.7,3.65),(SX,sy),(SX,sy+.2),(9.6,3.86),(8.8,3.66),(LX,ly+.18)]),WHITE,'책 다리 왼쪽',tol=.004,bow=.006)
s.put(Polygon([(RX,ry),(11.6,3.46),(10.7,3.64),(SX,sy),(SX,sy+.2),(10.8,3.84),(11.7,3.66),(RX,ry+.18)]),'#FFE3EE','책 다리 오른쪽',tol=.004,bow=.006)
for q in(.07,.125):
    s.put(Polygon([(LX+.03,ly+q),(SX-.03,sy+q),(SX-.03,sy+q+.014),(LX+.03,ly+q+.014)]),BLUSH,'책장 결',tol=.002,bow=.002,jit=.001)
    s.put(Polygon([(SX+.03,sy+q),(RX-.03,ry+q),(RX-.03,ry+q+.014),(SX+.03,sy+q+.014)]),BLUSH,'책장 결',tol=.002,bow=.002,jit=.001)
s.fig(walk(**W_(1,st=1,leg=INK)),9.05,3.52,.80,name='책 다리를 건너는 사람')
s.fig(runner(**W_(4,st=2,leg=RED,coat=WHITE,arm=BLUSH)),10.95,3.60,.74,name='책 다리를 뛰어가는 아이')
s.fig(stand(**C(1,st=0,leg=INK)),11.95,3.44,.88,name='서서 읽는 사람',flip=True)
# 변의 받침에 엎드린 사람
s.fig(lie(**C(1,leg=INK)),6.32,3.04,.80,name='엎드려 읽는 사람')
