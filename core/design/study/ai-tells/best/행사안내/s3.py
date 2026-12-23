s=Sl()
HX=lambda h:2.5+(h-10)*.985
BH=[1.0,1.68,1.0];TY=[.88,3.34,5.68]
def band(t,h,seed):
    r=random.Random(seed);xs=np.linspace(.9,13.45,9)
    return [(x,t+r.uniform(-.045,.045)) for x in xs],[(x,t+h+r.uniform(-.06,.07)) for x in xs]
b=[band(t,h,i+3) for i,(t,h) in enumerate(zip(TY,BH))]
stem=Polygon([(-.1,.45),(.35,.68)]+b[0][0]+b[0][1][::-1]+[(.52,2.1),(.36,2.6),(.55,3.1)]+b[1][0]+b[1][1][::-1]+[(.6,5.14),(.48,5.33),(.64,5.55)]+b[2][0]+b[2][1][::-1]+[(.3,6.8),(-.1,7.0)])
def scene(f):return f
kid=lambda i,**k:stand(**C(i,**k))
def lectern():
    f=F();f.add(stand(**C(0,st=0)),-14,0);f.a(RED,[(16,0),(38,0),(42,54),(10,56)],name='연단');f.a(WHITE,[(12,56),(42,54),(47,62),(16,66)],name='원고');return f
def openF():
    fl=F();fl.a(INK,[(-1,-34),(2,-34),(3,20),(0,20)]).a(RED,[(3,20),(34,11),(3,0)],name='깃발');return F().add(cheer(**W_(3,st=0),item=fl),-8,0)
def night():
    f=F();f.a(WHITE,Polygon(curve([(-38,112),(-24,104),(-22,86),(-34,76),(-20,78),(-12,92),(-18,108)])).buffer(0),name='달');return f.add(stand(**C(1,st=1)),6,0)
def craft():
    f=F();f.add(stand(**C(1,st=0,b=(WHITE,BLUSH))),-24,0,.82);f.add(scissors(BLUE),34,40,1.0,rot=-12);return f
def talk():
    f=F();f.add(seat(**W_(3,stool=INK,st=1)),-34,0,.95);f.add(seat(**W_(1,stool=INK,st=3)),36,0,.95,flip=True);return f
def movie():
    f=F();f.a(INK,[(-44,0),(-39,0),(-37,40),(-41,40)]).a(INK,[(40,0),(45,0),(42,40),(38,40)]);f.a(WHITE,[(-54,30),(54,33),(52,108),(-52,104)],name='은막')
    m=bird('gull',BLUE);return f.add(m,2,42,.52)
def race():
    f=F();f.add(runner(**W_(1,st=2)),18,0,.95);f.add(runner(**W_(4,st=1)),-34,0,.62);return f
def desk():
    f=F();f.add(seat(**W_(0,stool=INK,st=1)),-35,0,.88);f.add(seat(**W_(2,stool=INK,st=0,leg=ROSE)),39,0,.88,flip=True);f.a(RED,[(-16,40),(20,41),(19,47),(-15,46)],name='책상').a(RED,[(-1,0),(5,0),(5,41),(0,41)],name='책상');f.add(book(.8),3,46);return f
def bye():
    f=F();fl=F().a(WHITE,[(0,0),(14,14),(26,4),(20,-6)],name='손수건');f.add(cheer(**W_(4,st=1),item=fl),-10,0);f.add(cheer(**W_(3,st=0)),40,0,.62);return f
EV=[(0,14,'개막식',openF,0),(0,15,'작가 강연',lectern,0),(0,19,'강변 낭독회',night,0),(1,10,'어린이 책 만들기',craft,1),(1,13,'헌책 장터',lambda:F().add(tent(),0,0,.95).add(kid(3,st=0),-6,0,.5),0),(1,16,'작가와의 대화',talk,1),(1,20,'야외 영화',movie,0),(2,10,'가족 책 읽기 달리기',race,0),(2,13,'출판사 공개 상담',desk,0),(2,16,'폐막식',bye,0)]
s.put(stem,BLUE,'세 갈래 강',edge=.012,step=.6,bow=.02,tol=.006)
s.wave(3.1,1.45,1.9,WAVE,th=.09);s.wave(10.2,6.2,1.9,DEEP,th=.09)
s.fig(bird('heron'),2.3,1.12,.98,name='왜가리')
for d,h,n,fn,ap in sorted(EV,key=lambda e:e[4]):
    x=HX(h);y=TY[d];c=LIME if ap else WHITE;kk=1.42 if ap else .66
    s.fig(fn(),x,y+.04,kk,name=n+' 그림');s.fig(hull(c),x,y+(.40 if ap else .19),1.38 if ap else .68,name=f'{h}시 배')
    if ap: s.text(x-.74,y+.5,4.2,1.2,[[(f'{h}시',{'font':BIG}),' 미리 신청'],n],36,c,sp=.92)
    elif h==14: s.text(x-2.70,y+.24,3,.75,[(f'{h}시',{'font':BIG,'size':20}),n],22,c,al='r',sp=.92)
    else: s.text(x-.36,y+.24,3,.75,[(f'{h}시',{'font':BIG,'size':20}),n],22,c,sp=.92)
for i,(d,hh,z) in enumerate(zip('금토일',[.54,1.06,.54],[20,28,20])):
    s.word(d,.42,TY[i]+(.1 if i!=1 else .14),hh);s.text(.42,TY[i]+(.68 if i!=1 else 1.23),1.2,.4,f'{14+i}일',z,WHITE)
s.text(.45,6.95,9,.4,'비가 오면 강연은 시민회관으로, 야외 영화는 취소',22)
