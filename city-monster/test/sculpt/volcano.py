from sculpt import *
import sys,os
O=sys.argv[1];only=set(map(int,sys.argv[2:]));os.makedirs(O,exist_ok=True)
def bake(i,m,**k):
    if not only or i in only:m.bake(f'{O}/m{i}.bin',**k)
B4=lambda **k:k
def v(x,y,z):return(x,y,z)
# 31 불씨두꺼비
m=Mob('불씨두꺼비',{'root':(v(0,0,0),None),'body':(v(0,.3,0),'root'),'head':(v(0,.56,0),'body'),'armR':(v(.27,.45,.16),'body'),'armL':(v(-.27,.45,.16),'body'),'legR':(v(.24,.2,0),'root'),'legL':(v(-.24,.2,0),'root')})
L=lava();cr=hexc('#f3c08c');cr2=hexc('#ffe2b4')
def body31(P,N):
    c,e=L['col'](P,N);b=ss(.07,.2,P[:,2]-.55*P[:,0]**2*1.6-.02)*ss(-.05,.05,.78-P[:,1]);t=cr+(cr2-cr)*ss(.2,.6,P[:,1])[:,None];return c*(1-b[:,None])+t*b[:,None],e*(1-b)
d31=lambda P:L['disp'](P)*(1-ss(.05,.18,P[:,2]))
m.add(ell((0,.41,-.02),(.36,.35,.34)),body31,disp=d31);m.add(ell((0,.68,.03),(.33,.2,.27)),body31,'head',.12,disp=d31)
m.sym(lambda s:ell((s*.18,.83,.09),(.145,.13,.13)),L['col'],'head',k=.05,disp=lambda P:.004*fbm(P,16))
m.sym(lambda s:ell((s*.29,.6,.19),(.145,.13,.13)),two('#ff9a4e','#f07a3a',lambda P,N:ss(-.2,.8,N[:,1])),'head',k=.035)
m.add(chain([(-.13,.7,.3),(0,.635,.33),(.13,.7,.3)],[.035,.085,.035]),'#7a1420','head',.02,cut=True);m.add(ell((0,.585,.26),(.085,.04,.09),rotm(-10)),'#ff7d86','head',.02)
for s,t in((1,'R'),(-1,'L')):
    m.add(cone((s*.29,.46,.14),(s*.33,.33,.33),.085,.07),L['col'],'arm'+t,.05,disp=L['disp'])
    for a in(-.055,0,.055):m.add(ell((s*.335+a,.335+.012*(a==0),.4),(.036,.036,.04)),'#ff9a35','arm'+t,.02,emi=.25)
    m.add(ell((s*.29,.17,-.02),(.15,.16,.18)),L['col'],'leg'+t,.05,disp=L['disp']);m.add(ell((s*.29,.045,.13),(.11,.05,.13)),'#5a4448','leg'+t,.04)
    for a in(-.07,0,.07):m.add(ell((s*.3+a,.045,.25-abs(a)*.4),(.042,.042,.05)),'#ff9a35','leg'+t,.02,emi=.25)
r=np.random.default_rng(2)
for i in range(16):
    a=r.uniform(2.0,4.3);h=r.uniform(.25,.78);R=.35*np.sqrt(max(.1,1-((h-.42)/.42)**2));m.add(ell((np.sin(a)*R*.98,h,np.cos(a)*R*.95-.03),r.uniform(.04,.075)),'#574549','body',.03)
m.eyes=[dict(p=[s*.18,.85,.135],r=.118,iris='#ff9a1f',iris2='#c83a08',bone='head',dir=[s*.12,-.02,1],lid='#4a3a3f',brow=.0) for s in(1,-1)];m.x=[dict(t='fire',p=[0,.84,.0],s=.55,bone='head')]
bake(31,m)
# 18 용암도롱뇽
m=Mob('용암도롱뇽',{'root':(v(0,0,0),None),'body':(v(0,.3,-.1),'root'),'head':(v(0,.46,.12),'body'),'tail':(v(0,.3,-.4),'body'),'armR':(v(.2,.28,.12),'body'),'armL':(v(-.2,.28,.12),'body'),'legR':(v(.2,.24,-.3),'body'),'legL':(v(-.2,.24,-.3),'body')})
be=hexc('#ff9a30');be2=hexc('#ffc45a')
def c18(P,N):
    c,e=L['col'](P,N);b=ss(.1,.55,-N[:,1]+.75*N[:,2]*(P[:,1]<.42))*ss(.02,.1,.2-abs(P[:,0]))*(P[:,1]<.5);return c*(1-b[:,None])+(be+(be2-be)*ss(.1,.4,P[:,1])[:,None])*b[:,None],e*(1-b)+.35*b
m.add(chain([(0,.33,.06),(0,.32,-.32)],[.2,.17]),c18,disp=L['disp'])
def h18(P,N):
    c,e=L['col'](P,N);b=ss(-.01,.02,.475-P[:,1]+.12*P[:,0]**2)*ss(.1,.22,P[:,2]);return c*(1-b[:,None])+(hexc('#ef9a62'))*b[:,None],e*(1-b)
m.add(ell((0,.57,.2),(.32,.215,.27)),h18,'head',.08,disp=lambda P:L['disp'](P)*(1-.6*ss(.25,.4,P[:,2])));m.add(ell((0,.5,.36),(.25,.12,.18)),h18,'head',.08)
m.add(chain([(-.24,.505,.44),(-.12,.462,.535),(0,.455,.56),(.12,.462,.535),(.24,.505,.44)],[.008,.011,.011,.011,.008]),'#4a1c1c','head',.012,cut=True)
m.sym(lambda s:cone((s*.08,.69,.42),(s*.28,.775,.33),.035,.045),L['col'],'head',k=.03,disp=lambda P:.004*fbm(P,15))
for z,y,q in((.12,.79,.085),(-.02,.74,.09),(-.17,.55,.085),(-.31,.5,.07)):
    for s in(-1,1):m.add(box((s*.085,y,z),(q*.8,q*1.1,q*.8),.015,rotm(-20,25*s,-18*s)),'#5d4b4e','head' if z>-.1 else 'body',.02,disp=lambda P:.008*fbm(P,12))
m.add(chain([(0,.3,-.38),(0,.24,-.58),(.08,.3,-.7),(.13,.44,-.7)],[.15,.12,.11,.09]),L['col'],'tail',.07,disp=L['disp']);m.add(ell((.11,.52,-.67),(.11,.1,.11)),L['col'],'tail',.04,disp=L['disp'])
for s,t in((1,'R'),(-1,'L')):
    for n,z in(('arm',.14),('leg',-.3)):
        m.add(chain([(s*.19,.3,z),(s*.28,.17,z+.03),(s*.28,.07,z+.07)],[.115,.095,.085]),L['col'],n+t,.05,disp=L['disp'])
        for a in(-.065,0,.065):m.add(ell((s*.285+a,.042,z+.165-abs(a)*.4),(.04,.042,.05)),'#ff9128','%s%s'%(n,t),.02,emi=.3)
m.eyes=[dict(p=[s*.175,.615,.35],r=.118,iris='#ffb52e',iris2='#d8330a',sclera='#ffcf6a',bone='head',dir=[s*.3,-.05,1],lid='#43353a',brow=.42) for s in(1,-1)];m.x=[]
bake(18,m,hi=(.8,1.1,.8),lo=(-.8,-.05,-1))
# 7 탄빵괴물
m=Mob('탄빵괴물',{'root':(v(0,0,0),None),'body':(v(0,.2,0),'root'),'head':(v(0,.5,0),'body'),'armR':(v(.34,.5,0),'body'),'armL':(v(-.34,.5,0),'body'),'legR':(v(.15,.2,0),'root'),'legL':(v(-.15,.2,0),'root')})
t0,t1,crust,burn=map(hexc,('#f0b45a','#d98a36','#a85a1e','#2b2022'))
def toast(P,N):
    n=fbm(P,9);f=ss(.45,.85,N[:,2]);c=t0+(t1-t0)*np.clip(.5+1.5*n,0,1)[:,None];c=crust*(1-f[:,None])+c*f[:,None];b=ss(-.02,.07,P[:,1]-.86+.16*n+.1*P[:,0]**2);sp=ss(.17,.27,fbm(P+9,8))*f;b=np.clip(b+.75*sp,0,1);return c*(1-b[:,None])+burn*b[:,None]
dT=lambda P:.012*fbm(P,16)-.012*ss(.12,.3,fbm(P+4,22))
m.add(box((0,.52,0),(.31,.34,.14),.06),toast,'body',.05,disp=dT);m.sym(lambda s:ell((s*.17,.83,0),(.2,.155,.145)),toast,'body',k=.06,disp=dT)
m.add(ell((0,.47,.16),(.14,.055,.07)),'#4a1210','body',.02,cut=True);m.add(chain([(.03,.45,.12),(.04,.43,.19),(.045,.34,.2)],[.055,.062,.058]),'#f2808a','body',.02)
for s in(1,-1):m.add(chain([(s*.05,.735,.165),(s*.14,.765,.17),(s*.225,.83,.15)],[.022,.03,.022]),'#3a2620','body',.01)
for s,t in((1,'R'),(-1,'L')):
    m.add(cone((s*.32,.5,0),(s*.4,.44,.05),.045,.045),'#5b372a','arm'+t,.03);m.add(ell((s*.43,.42,.08),(.085,.09,.085)),'#6b4333','arm'+t,.03)
    for a in(-.03,.01,.05):m.add(ell((s*.42+s*.02,.42+a,.155),(.05,.024,.03)),'#744a38','arm'+t,.008)
    m.add(cone((s*.15,.22,0),(s*.16,.08,0),.06,.06),'#5b372a','leg'+t,.03);m.add(ell((s*.175,.055,.05),(.095,.06,.13)),'#6b4333','leg'+t,.04)
m.eyes=[dict(p=[s*.13,.63,.115],r=.105,iris='#4a2a16',iris2='#1c0d06',bone='body',dir=[-s*.12,-.08,1],lid='#c98237',brow=.22) for s in(1,-1)];m.x=[dict(t='smoke',p=[0,.98,0],s=.5,bone='body')]
bake(7,m)
# 27 꼬마용
m=Mob('꼬마용',{'root':(v(0,0,0),None),'body':(v(0,.35,0),'root'),'head':(v(0,.62,.02),'body'),'tail':(v(0,.24,-.14),'body'),'armR':(v(.15,.46,.08),'body'),'armL':(v(-.15,.46,.08),'body'),'legR':(v(.13,.22,.02),'body'),'legL':(v(-.13,.22,.02),'body'),'wingR':(v(.1,.52,-.14),'body'),'wingL':(v(-.1,.52,-.14),'body')})
rd,rd2,cm=map(hexc,('#e0333a','#b81f30','#ffe0ac'))
def red(P,N):return rd2+(rd-rd2)*np.clip(.6+.5*N[:,1]+.5*fbm(P,10),0,1)[:,None]
def belly(P,N):
    c=red(P,N);b=ss(.35,.62,N[:,2])*ss(.0,.05,.13-abs(P[:,0]))*(P[:,1]<.58);l=1-.22*(np.abs(((P[:,1]*13)%1)-.5)>.42);return c*(1-b[:,None])+cm*l[:,None]*b[:,None]
def hd(P,N):
    c=red(P,N);b=ss(-.015,.02,.735-P[:,1]+.25*P[:,0]**2*1.5)*ss(.06,.14,P[:,2]);return c*(1-b[:,None])+cm*b[:,None]
m.add(ell((0,.35,0),(.19,.225,.17)),belly,'body');m.add(ell((0,.78,.04),(.235,.21,.205)),hd,'head',.06);m.add(ell((0,.7,.18),(.17,.095,.12)),hd,'head',.07)
m.add(chain([(-.11,.715,.275),(-.05,.69,.3),(0,.688,.305),(.05,.69,.3),(.12,.725,.27)],[.006,.009,.009,.009,.006]),'#5a1418','head',.01,cut=True);m.sym(lambda s:ell((s*.035,.765,.292),(.012,.009,.012)),'#7a1420','head',k=.006,cut=True)
m.add(cone((.06,.695,.29),(.062,.665,.296),.014,.003),'#ffffff','head',.004)
for s in(1,-1):
    m.add(chain([(s*.13,.93,-.0),(s*.21,1.03,-.02),(s*.2,1.13,.01)],[.058,.044,.012]),two('#fff0cf','#d8b98a',lambda P,N:ss(.95,1.12,P[:,1])),'head',.015,disp=lambda P:.004*np.sin(P[:,1]*120));m.add(cone((s*.2,.84,-.06),(s*.31,.9,-.12),.05,.012),red,'head',.04);m.add(chain([(s*.055,.885,.225),(s*.13,.905,.215),(s*.19,.93,.17)],[.02,.028,.018]),'#5a1a1c','head',.01)
for y,z,q in((.62,-.17,.05),(.5,-.18,.05),(.38,-.18,.045)):m.add(cone((0,y,z+.02),(0,y+.05,z-.07),q,.008),'#b81f30','body',.03)
m.add(chain([(0,.25,-.1),(-.06,.17,-.27),(-.16,.2,-.4),(-.24,.31,-.45)],[.12,.08,.055,.035]),red,'tail',.06)
for s,t in((1,'R'),(-1,'L')):
    m.add(chain([(s*.15,.46,.06),(s*.215,.39,.13),(s*.17,.38,.2)],[.06,.05,.05]),red,'arm'+t,.03)
    for a in(-.028,0,.028):m.add(cone((s*.17+a,.375,.235),(s*.17+a,.35,.262),.018,.004),'#fff4de','arm'+t,.005)
    m.add(ell((s*.15,.21,.03),(.095,.115,.11)),red,'leg'+t,.04);m.add(ell((s*.15,.08,.07),(.07,.075,.1)),red,'leg'+t,.04)
    for a in(-.036,0,.036):m.add(cone((s*.15+a,.04,.15),(s*.15+a,.025,.19),.02,.005),'#fff4de','leg'+t,.005)
    m.add(chain([(s*.1,.52,-.14),(s*.3,.7,-.2),(s*.46,.68,-.2)],[.035,.026,.02]),red,'wing'+t,.03);m.add(cone((s*.3,.7,-.2),(s*.31,.76,-.2),.02,.004),'#fff4de','wing'+t,.01)
    for q in((s*.62,.44),(s*.45,.37),(s*.28,.36)):m.add(cone((s*.44,.68,-.2) if q[0]*s>.6 else (s*.3,.69,-.2),(q[0],q[1],-.2),.018,.009),red,'wing'+t,.01)
    m.x.append(dict(t='mem',bone='wing'+t,c='#ffd79a',pts=[[s*.1,.5,-.17],[s*.3,.7,-.2],[s*.46,.68,-.2],[s*.62,.44,-.2],[s*.52,.47,-.2],[s*.45,.37,-.2],[s*.36,.44,-.2],[s*.28,.36,-.2],[s*.2,.42,-.19]]))
m.eyes=[dict(p=[s*.115,.81,.165],r=.088,iris='#d8431c',iris2='#6a1208',bone='head',dir=[s*.2,-.02,1],lid='#b81f30',brow=.3) for s in(1,-1)];m.x+=[dict(t='fire',p=[-.25,.3,-.46],s=.26,bone='tail'),dict(t='tuft',p=[0,.95,.06],bone='head',c='#ff8a1e',c2='#ffc23a',s=.17)]
bake(27,m,cell=.0125)
# 19 바위거북
m=Mob('바위거북',{'root':(v(0,0,0),None),'body':(v(0,.35,0),'root'),'head':(v(0,.33,.3),'body'),'armR':(v(.27,.24,.22),'body'),'armL':(v(-.27,.24,.22),'body'),'legR':(v(.26,.22,-.26),'body'),'legL':(v(-.26,.22,-.26),'body')})
g0,g1,mo0,mo1=map(hexc,('#c3c5c6','#878d94','#86c02e','#55891f'))
def shell(P,N):
    vv,i=vor(P,6.);r=(i*7919)%97/97.;c=g1+(g0-g1)*(.35*r+.65*np.clip(N[:,1]*.8+.35,0,1))[:,None];c=c*(.6+.4*ss(.0,.1,vv))[:,None];ms=ss(-.03,.07,P[:,1]-.68+.22*fbm(P,5)+.03*np.sin(P[:,0]*23));mc=mo1+(mo0-mo1)*np.clip(.5+1.4*fbm(P,26),0,1)[:,None];return c*(1-ms[:,None])+mc*ms[:,None]
def dS(P):
    vv,i=vor(P,6.);ms=ss(-.03,.07,P[:,1]-.68+.22*fbm(P,5));return (-.03*(1-ss(0,.2,vv))+.02*((i*31)%7/7.-.5))*(1-.7*ms)+ms*(.02+.022*fbm(P,24))
m.add(ell((0,.48,-.03),(.46,.42,.45)),shell,'body',disp=dS);m.add(box((0,.12,-.03),(.6,.17,.6),.02),'#6a5a42','body',.03,cut=True);m.add(ell((0,.27,0),(.37,.14,.38)),'#c9b183','body',.03)
g2,g3=hexc('#93bb4a'),hexc('#6f9a30')
def skin(P,N):vv,i=vor(P,10.);q=ss(.1,.2,vv)*((i*37)%5>2);return g2+(g3-g2)*np.clip(q*.8+.25-.35*N[:,1],0,1)[:,None]
def hs(P,N):b=ss(-.01,.03,.36-P[:,1])*ss(.4,.5,P[:,2]);return (g2+(g3-g2)*np.clip(.3-.4*N[:,1]+.4*fbm(P,9),0,1)[:,None])*(1-b[:,None])+hexc('#d8dc8e')*b[:,None]
m.add(cone((0,.3,.2),(0,.38,.42),.14,.14),skin,'head',.05);m.add(ell((0,.43,.5),(.23,.2,.19)),hs,'head',.06);m.add(ell((0,.37,.6),(.18,.105,.12)),hs,'head',.07)
m.add(chain([(-.14,.375,.67),(-.07,.345,.705),(0,.34,.715),(.07,.345,.705),(.14,.375,.67)],[.006,.009,.009,.009,.006]),'#33501a','head',.01,cut=True)
for s,t in((1,'R'),(-1,'L')):
    for n,z in(('arm',.24),('leg',-.28)):
        m.add(chain([(s*.27,.26,z),(s*.36,.1,z+.05)],[.13,.115]),skin,n+t,.05)
        for a in(-.065,0,.065):m.add(ell((s*.365+a,.042,z+.155-abs(a)*.35),(.034,.04,.04)),'#fff3d8',n+t,.01)
fl=[((-.13,.86,.17),.07),((-.33,.62,.27),.055)]
for c,q in fl:
    n=nrm(A(c)-A((0,.4,0)))
    e1=nrm(np.cross(n,(0,1,.2)));e2=np.cross(n,e1)
    for a in range(5):w=a*2*np.pi/5;m.add(ell(A(c)+n*.02+(e1*np.cos(w)+e2*np.sin(w))*q*.62,(q*.38,q*.38,q*.3)),'#ffffff','body',.006)
    m.add(ell(A(c)+n*.04,q*.27),'#ffc93a','body',.006)
def cap(P,N):vv,i=vor(P,14.);return hexc('#fff3e6')*(vv>.42)[:,None]+hexc('#e23a3a')*(vv<=.42)[:,None]
for c,q in(((.17,.88,.02),1.),((.31,.8,.07),.6)):m.add(cone(c,A(c)+(0.02,.12*q,0),.032*q,.03*q),'#fff0d8','body',.02);m.add(ell(A(c)+(.02,.14*q,0),(.11*q,.07*q,.11*q)),cap,'body',.006)
for a,b in(((-.02,.93,-.05),(-.09,1.03,-.02)),((-.02,.93,-.05),(.05,1.05,-.03)),((.42,.55,.17),(.5,.62,.22)),((-.4,.62,.1),(-.49,.7,.14))):m.add(cone(a,b,.012,.012),'#4c7f1c','body',.01);m.add(ell(b,(.065,.04,.05),rotm(0,0,35)),'#74c234','body',.008)
m.eyes=[dict(p=[s*.115,.49,.6],r=.09,iris='#8a4a1c',iris2='#3a1a08',bone='head',dir=[s*.18,-.05,1],lid='#86ad3e',brow=.0,half=.33) for s in(1,-1)]
bake(19,m,hi=(.8,1.2,.9))
# 28 장판두더지 (땅에서 솟음: 아래는 땅속)
m=Mob('장판두더지',{'root':(v(0,0,0),None),'body':(v(0,.1,0),'root'),'head':(v(0,.45,0),'body'),'armR':(v(.3,.2,.1),'body'),'armL':(v(-.3,.2,.1),'body')})
F=fur('#74452f','#b0714c');F2=fur('#dcb58c','#f3d9b4')
def mole(P,N):
    a=F['col'](P,N);b=F2['col'](P,N);w=ss(.2,.3,P[:,2])*(ss(0,.05,.18-np.hypot(P[:,0]*.8,(P[:,1]-.42)*1.15))+ss(0,.06,.13-abs(P[:,0]))*(P[:,1]<.36));w=np.clip(w,0,1)[:,None];return a*(1-w)+b*w
m.add(ell((0,.3,0),(.38,.5,.32)),mole,'body',disp=F['disp']);m.add(ell((0,.6,.02),(.29,.27,.26)),mole,'head',.1,disp=F['disp']);m.sym(lambda s:ell((s*.09,.46,.25),(.115,.085,.09)),mole,'head',k=.04,disp=F2['disp'])
m.add(ell((0,.545,.33),(.085,.065,.065)),'#ff8d9c','head',.01);m.add(chain([(-.1,.42,.31),(0,.37,.33),(.1,.42,.31)],[.025,.062,.025]),'#6a1420','head',.02,cut=True)
m.add(box((0,.405,.315),(.052,.045,.02),.012),'#fffaf0','head',.006);m.add(box((0,.4,.337),(.003,.05,.012),.001),'#c9b9a0','head',.002,cut=True);m.add(chain([(-.04,.35,.27),(-.05,.33,.335),(-.055,.27,.345)],[.045,.05,.045]),'#ff7f8c','head',.01)
for a in(-.05,0,.05):m.add(chain([(a*.5,.84,0),(a*1.2,.93,-.01),(a*2+.02,.99,.02)],[.035,.026,.006]),'#7a4a33','head',.02)
for s,t in((1,'R'),(-1,'L')):
    m.add(chain([(s*.08,.795,.24),(s*.15,.82,.22),(s*.2,.81,.18)],[.018,.024,.014]),'#3d2218','head',.01)
    m.add(ell((s*.33,.13,.14),(.14,.17,.15)),F['col'],'arm'+t,.05,disp=F['disp']);m.add(ell((s*.33,.09,.28),(.13,.08,.1)),F['col'],'arm'+t,.05,disp=F['disp'])
    for a in(-.075,-.02,.035,.09):m.add(chain([(s*.33+a,.1,.35),(s*.33+a,.075,.43),(s*.33+a,.01,.455)],[.026,.024,.007]),'#fff2dc','arm'+t,.01)
    for y,z in((.02,.1),(-.01,.0),(-.04,-.09)):m.x.append(dict(t='rod',a=[s*.16,.47+y*.6,.3],b=[s*.4,.47+z*1.1,.3],r=.0045,c='#fff6e6',bone='head'))
m.eyes=[dict(p=[s*.12,.685,.19],r=.108,iris='#8a4a20',iris2='#2c1206',bone='head',dir=[-s*.18,-.12,1],lid='#7a4a33',brow=0) for s in(1,-1)]
bake(28,m)
# 110 용암뿔 코뿔소
m=Mob('용암뿔 코뿔소',{'root':(v(0,0,0),None),'body':(v(0,.45,-.1),'root'),'head':(v(0,.55,.25),'body'),'jaw':(v(0,.45,.32),'head'),'armR':(v(.32,.45,.12),'body'),'armL':(v(-.32,.45,.12),'body'),'legR':(v(.26,.3,-.42),'body'),'legL':(v(-.26,.3,-.42),'body')})
L=lava('#40343c','#6f5d64',n=6.,wd=.09)
def b110(P,N):
    c,e=L['col'](P,N);b=ss(.2,.5,N[:,2]-.3*N[:,1])*ss(0,.06,.2-abs(P[:,0]))*(P[:,1]<.46);l=1-.3*(np.abs(((P[:,1]*11)%1)-.5)>.4);return c*(1-b[:,None])+hexc('#8f5a48')*l[:,None]*b[:,None],e*(1-b)
m.add(ell((0,.52,-.02),(.36,.33,.34)),b110,'body',disp=L['disp']);m.add(ell((0,.5,-.36),(.32,.28,.32)),L['col'],'body',.15,disp=L['disp']);m.sym(lambda s:ell((s*.31,.62,.07),(.2,.21,.2)),L['col'],'arm',k=.08,disp=L['disp'])
def vol(P,N):c,e=L['col'](P,N);t=ss(1.0,1.045,P[:,1])*ss(-.2,.6,N[:,1]);return c*(1-t[:,None])+hexc('#ffb52e')*t[:,None],np.maximum(e,t)
m.add(cone((0,.7,-.22),(0,.98,-.24),.27,.12),vol,'body',.08,disp=L['disp']);m.add(ell((0,1.1,-.24),(.09,.08,.09)),lambda P,N:(np.tile(hexc('#ffc23a'),(len(P),1)),np.ones(len(P))),'body',.02,cut=True)
m.add(ell((0,.6,.36),(.24,.2,.24)),L['col'],'head',.08,disp=L['disp']);m.add(ell((0,.53,.56),(.19,.125,.17)),L['col'],'head',.08,disp=lambda P:.6*L['disp'](P));m.add(ell((0,.42,.5),(.18,.07,.19)),'#8f5a48','jaw',.02)
m.add(ell((0,.465,.6),(.16,.03,.14)),'#5a0f10','head',.02,cut=True)
hn=lambda P,N:(hexc('#d8340c')+(hexc('#ffb02e')-hexc('#d8340c'))*ss(.6,.88,P[:,1])[:,None],.7*np.ones(len(P)))
m.add(chain([(0,.57,.68),(0,.66,.79),(0,.78,.85),(0,.9,.84)],[.075,.058,.036,.008]),hn,'head',.03,disp=lambda P:.006*fbm(P,16))
for s,t in((1,'R'),(-1,'L')):
    m.sym(lambda q:cone((q*.05,.765,.54),(q*.24,.85,.41),.035,.045),L['col'],'head',k=.02) if s==1 else None
    m.add(cone((s*.19,.74,.27),(s*.29,.9,.2),.06,.015),L['col'],'head',.03);m.add(ell((s*.075,.56,.725),(.022,.018,.02)),'#1c1014','head',.01,cut=True)
    m.add(chain([(s*.145,.43,.57),(s*.165,.5,.64),(s*.155,.585,.66)],[.038,.032,.007]),'#fff0d2','jaw',.01)
    for x,z in((.05,.68),(.1,.655)):m.add(cone((s*x,.44,z),(s*x,.505,z+.01),.02,.005),'#fff0d2','jaw',.006)
    m.add(chain([(s*.36,.5,.1),(s*.41,.28,.14),(s*.4,.1,.18)],[.17,.15,.14]),L['col'],'arm'+t,.06,disp=L['disp']);m.add(chain([(s*.27,.38,-.44),(s*.33,.2,-.46),(s*.33,.09,-.42)],[.17,.13,.12]),L['col'],'leg'+t,.06,disp=L['disp'])
    for n,x,z in(('arm',.4,.3),('leg',.33,-.31)):
        for a in(-.085,0,.085):m.add(ell((s*x+a,.05,z-abs(a)*.35),(.045,.05,.055)),'#c79a8c',n+t,.012)
    for p,q,n in(((s*.46,.74,.07),(s*.6,.88,.04),'arm'),((s*.52,.36,.14),(s*.66,.42,.14),'arm'),((s*.36,.62,-.4),(s*.5,.74,-.46),'body')):m.add(cone(p,q,.065,.01),lambda P,N:(hexc('#e8401c')+(hexc('#ff9a3c')-hexc('#e8401c'))*np.clip(N[:,1],0,1)[:,None],.25*np.ones(len(P))),n+t if n=='arm' else n,.015)
    for y,z,q in((.93,.02,.06),(.86,.16,.055)):m.add(cone((s*.12,y-.08,z),(s*.17,y+.06,z-.05),q,.01),'#54464c','body',.02)
for x,y in((-.07,.33),(.05,.3),(.11,.35)):m.add(chain([(x,.45,.66),(x,y,.665)],[.022,.014]),lambda P,N:(np.tile(hexc('#ffa52a'),(len(P),1)),np.ones(len(P))),'jaw',.02);m.add(ell((x,y,.665),.022),lambda P,N:(np.tile(hexc('#ffc03a'),(len(P),1)),np.ones(len(P))),'jaw',.01)
m.eyes=[dict(p=[s*.145,.7,.49],r=.08,iris='#ffe27a',iris2='#ff8a12',sclera='#ff9a1c',bone='head',dir=[s*.25,-.02,1],lid='#3a2f36',brow=.5,glow=1) for s in(1,-1)];m.x=[dict(t='fire',p=[0,.8,.82],s=.34,bone='head'),dict(t='fire',p=[0,1.0,-.24],s=.34,bone='body'),dict(t='smoke',p=[0,1.15,-.24],s=.9,bone='body',c='#3a2f38')]
bake(110,m,cell=.0165,lo=(-.9,-.05,-.95),hi=(.9,1.35,1))
# 900 손에 든 장난감 총(앞이 -z)
m=Mob('장난감 총',{'root':(v(0,0,0),None),'body':(v(0,.5,0),'root')})
te,te2,og,dk,wh='#1fb3a6','#12766f','#ff8a2a','#2b3442','#f4efe2'
m.add(box((0,.55,.0),(.12,.13,.27),.07),te,'body',.02);m.add(box((0,.665,.04),(.05,.045,.2),.03),wh,'body',.012)
cyl=lambda z0,z1,r:(lambda P:np.maximum(np.hypot(P[:,0],P[:,1]-.57)-r,np.abs(P[:,2]-(z0+z1)/2)-abs(z1-z0)/2) if P.ndim==2 else np.maximum(np.hypot(P[...,0],P[...,1]-.57)-r,np.abs(P[...,2]-(z0+z1)/2)-abs(z1-z0)/2))
m.add(cyl(-.2,-.5,.085),dk,'body',.02)
for z in(-.3,-.38):m.add(cyl(z,z-.035,.112),og,'body',.02)
m.add(cyl(-.46,-.58,.125),og,'body',.025);m.add(cyl(-.5,-.7,.08),'#1a1016','body',.012,cut=True)
m.add(box((0,.36,.12),(.055,.14,.07),.04,rotm(18)),dk,'body',.03);m.sym(lambda s:box((s*.125,.55,.03),(.018,.05,.13),.016),og,'body',k=.008);m.sym(lambda s:ell((s*.128,.6,-.16),(.02,.032,.032)),wh,'body',k=.008)
gl=lambda P,N:hexc('#3a4a66')*(1-.25*(fbm(P,24)[:,None]))
m.add(ell((.0,.36,.16),(.125,.115,.13)),gl,'body',.02)
for i in range(4):m.add(chain([(-.1,.43-i*.058,.13),(-.115,.43-i*.058,.03),(.0,.425-i*.058,-.005)],[.038,.04,.034]),gl,'body',.012)
m.add(chain([(.09,.42,.2),(.1,.5,.13),(.085,.52,.05)],[.05,.045,.036]),gl,'body',.015)
m.add(cone((0,.33,.25),(.08,.16,.62),.105,.15),'#ff7a22','body',.02,disp=lambda P:.008*np.sin(P[...,2]*70+P[...,1]*20));m.add(cone((.005,.325,.27),(.018,.3,.33),.125,.13),wh,'body',.015)
m.eyes=[];m.x=[];bake(900,m,cell=.0075,hi=(.5,1,.9))
