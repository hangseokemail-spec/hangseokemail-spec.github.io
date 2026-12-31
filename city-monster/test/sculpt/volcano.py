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
m.sym(lambda s:ell((s*.15,.785,.1),(.14,.125,.125)),L['col'],'head',k=.05,disp=lambda P:.004*fbm(P,16))
m.sym(lambda s:ell((s*.25,.6,.2),(.165,.145,.145)),two('#ffa565','#f08548',lambda P,N:ss(-.2,.8,N[:,1])),'head',k=.055)
m.add(chain([(-.13,.695,.3),(0,.63,.33),(.13,.695,.3)],[.05,.095,.05]),'#7a1420','head',.02,cut=True);m.add(ell((0,.575,.27),(.085,.04,.08),rotm(-10)),'#ff7d86','head',.02)
for s,t in((1,'R'),(-1,'L')):
    m.add(cone((s*.29,.46,.14),(s*.25,.36,.34),.095,.08),L['col'],'arm'+t,.05,disp=L['disp'])
    for a in(-.055,0,.055):m.add(ell((s*.245+a,.37+.014*(a==0),.41),(.036,.036,.04)),'#ff9a35','arm'+t,.02,emi=.25)
    m.add(ell((s*.29,.17,-.02),(.15,.16,.18)),L['col'],'leg'+t,.05,disp=L['disp']);m.add(ell((s*.29,.045,.13),(.11,.05,.13)),'#5a4448','leg'+t,.04)
    for a in(-.07,0,.07):m.add(ell((s*.3+a,.045,.25-abs(a)*.4),(.042,.042,.05)),'#ff9a35','leg'+t,.02,emi=.25)
r=np.random.default_rng(2)
for i in range(16):
    a=r.uniform(2.0,4.3);h=r.uniform(.25,.78);R=.35*np.sqrt(max(.1,1-((h-.42)/.42)**2));m.add(ell((np.sin(a)*R*.98,h,np.cos(a)*R*.95-.03),r.uniform(.04,.075)),'#574549','body',.03)
m.eyes=[dict(p=[s*.15,.795,.155],r=.112,iris='#ff9a1f',iris2='#c83a08',bone='head',dir=[s*.12,-.02,1],lid='#4a3a3f',brow=.0) for s in(1,-1)];m.x=[dict(t='fire',p=[0,.84,.02],s=.4,bone='head')]
bake(31,m)
# 18 용암도롱뇽
m=Mob('용암도롱뇽',{'root':(v(0,0,0),None),'body':(v(0,.3,-.1),'root'),'head':(v(0,.46,.12),'body'),'tail':(v(0,.3,-.4),'body'),'armR':(v(.2,.28,.12),'body'),'armL':(v(-.2,.28,.12),'body'),'legR':(v(.2,.24,-.3),'body'),'legL':(v(-.2,.24,-.3),'body')})
be=hexc('#ff9a30');be2=hexc('#ffc45a')
def c18(P,N):
    c,e=L['col'](P,N);b=ss(.1,.55,-N[:,1]+.75*N[:,2]*(P[:,1]<.42))*ss(.02,.1,.2-abs(P[:,0]))*(P[:,1]<.5);return c*(1-b[:,None])+(be+(be2-be)*ss(.1,.4,P[:,1])[:,None])*b[:,None],e*(1-b)+.35*b
m.add(chain([(0,.33,.06),(0,.32,-.32)],[.2,.17]),c18,disp=L['disp'])
def h18(P,N):
    c,e=L['col'](P,N);q=ss(.12,.26,P[:,2]);c=c*(1-q[:,None])+(hexc('#5f4d52')*(1+.12*fbm(P,10))[:,None])*q[:,None];e=e*(1-q);b=ss(-.01,.02,.5-P[:,1]+.9*P[:,0]**2)*ss(.1,.22,P[:,2]);return c*(1-b[:,None])+(hexc('#ffae68'))*b[:,None],e*(1-b)
m.add(ell((0,.57,.2),(.32,.215,.27)),h18,'head',.08,disp=lambda P:L['disp'](P)*(1-ss(.12,.28,P[:,2])));m.add(ell((0,.5,.36),(.25,.12,.18)),h18,'head',.08)
m.add(chain([(-.24,.545,.43),(-.12,.482,.53),(0,.468,.56),(.12,.482,.53),(.24,.545,.43)],[.013,.017,.017,.017,.013]),'#3a1414','head',.012,cut=True)
m.sym(lambda s:cone((s*.08,.725,.42),(s*.27,.8,.31),.024,.03),'#4b3b41','head',k=.03)
for z,y,q in((.12,.79,.085),(-.02,.74,.09),(-.17,.55,.085),(-.31,.5,.07)):
    for s in(-1,1):m.add(box((s*.085,y,z),(q*.8,q*.95,q*.8),.035,rotm(-20,25*s,-18*s)),'#5d4b4e','head' if z>-.1 else 'body',.035,disp=lambda P:.008*fbm(P,12))
m.add(chain([(0,.3,-.38),(0,.24,-.58),(.08,.3,-.7),(.13,.44,-.7)],[.15,.12,.11,.09]),L['col'],'tail',.07,disp=L['disp']);m.add(ell((.11,.52,-.67),(.11,.1,.11)),L['col'],'tail',.04,disp=L['disp'])
for s,t in((1,'R'),(-1,'L')):
    for n,z in(('arm',.14),('leg',-.3)):
        m.add(chain([(s*.19,.3,z),(s*.28,.17,z+.03),(s*.28,.07,z+.07)],[.115,.095,.085]),L['col'],n+t,.05,disp=L['disp'])
        for a in(-.065,0,.065):m.add(ell((s*.285+a,.042,z+.165-abs(a)*.4),(.04,.042,.05)),'#ff9128','%s%s'%(n,t),.02,emi=.3)
m.eyes=[dict(p=[s*.165,.63,.36],r=.138,iris='#ff8a1e',iris2='#c22a08',sclera='#ffd98a',bone='head',dir=[s*.16,-.02,1],lid='#5a484d',brow=.34) for s in(1,-1)];m.x=[]
bake(18,m,cell=.0125,hi=(.8,1.1,.8),lo=(-.8,-.05,-1))
# 7 탄빵괴물
m=Mob('탄빵괴물',{'root':(v(0,0,0),None),'body':(v(0,.2,0),'root'),'head':(v(0,.5,0),'body'),'armR':(v(.34,.5,0),'body'),'armL':(v(-.34,.5,0),'body'),'legR':(v(.15,.2,0),'root'),'legL':(v(-.15,.2,0),'root')})
t0,t1,crust,burn=map(hexc,('#f0b45a','#d98a36','#a85a1e','#2b2022'))
def toast(P,N):
    n=fbm(P,9);f=ss(.45,.85,N[:,2]);c=t0+(t1-t0)*np.clip(.5+1.5*n,0,1)[:,None];c=crust*(1-f[:,None])+c*f[:,None];b=ss(-.02,.07,P[:,1]-.83+.16*n+.1*P[:,0]**2);sp=ss(.17,.27,fbm(P+9,8))*f;b=np.clip(b+.22*sp,0,1);return c*(1-b[:,None])+burn*b[:,None]
dT=lambda P:.012*fbm(P,16)-.012*ss(.12,.3,fbm(P+4,22))
m.add(box((0,.52,0),(.31,.34,.14),.06),toast,'body',.05,disp=dT);m.sym(lambda s:ell((s*.17,.83,0),(.2,.155,.145)),toast,'body',k=.06,disp=dT)
m.add(ell((0,.475,.155),(.16,.07,.08)),'#4a1210','body',.02,cut=True);m.add(chain([(.02,.46,.13),(.05,.43,.2),(.075,.35,.215)],[.055,.068,.06]),'#f2808a','body',.02)
for s in(1,-1):m.add(chain([(s*.03,.69,.225),(s*.12,.735,.24),(s*.225,.805,.19)],[.026,.034,.026]),'#3a2620','body',.01)
for s,t in((1,'R'),(-1,'L')):
    m.add(cone((s*.32,.5,0),(s*.4,.44,.05),.045,.045),'#5b372a','arm'+t,.03);m.add(ell((s*.43,.42,.08),(.085,.09,.085)),'#6b4333','arm'+t,.03)
    for a in(-.03,.01,.05):m.add(ell((s*.42+s*.02,.42+a,.155),(.05,.024,.03)),'#744a38','arm'+t,.008)
    m.add(cone((s*.15,.22,0),(s*.16,.08,0),.06,.06),'#5b372a','leg'+t,.03);m.add(ell((s*.175,.055,.05),(.095,.06,.13)),'#6b4333','leg'+t,.04)
m.eyes=[dict(p=[s*.125,.64,.125],r=.112,iris='#4a2a16',iris2='#1c0d06',bone='body',dir=[-s*.12,-.08,1],lid='#c98237',brow=.0) for s in(1,-1)];m.x=[*[dict(t='smoke',p=[x,y,0],s=q,bone='body') for x,y,q in((-.15,.93,.3),(0,.95,.42),(.15,.93,.28))]]
bake(7,m)
# 27 꼬마용
m=Mob('꼬마용',{'root':(v(0,0,0),None),'body':(v(0,.35,0),'root'),'head':(v(0,.62,.02),'body'),'tail':(v(0,.24,-.14),'body'),'armR':(v(.15,.46,.08),'body'),'armL':(v(-.15,.46,.08),'body'),'legR':(v(.13,.22,.02),'body'),'legL':(v(-.13,.22,.02),'body'),'wingR':(v(.1,.52,-.14),'body'),'wingL':(v(-.1,.52,-.14),'body')})
rd,rd2,cm=map(hexc,('#e0333a','#b81f30','#ffe0ac'))
def red(P,N):return rd2+(rd-rd2)*np.clip(.6+.5*N[:,1]+.5*fbm(P,10),0,1)[:,None]
def belly(P,N):
    c=red(P,N);b=ss(.35,.62,N[:,2])*ss(.0,.05,.13-abs(P[:,0]))*(P[:,1]<.58);l=1-.22*(np.abs(((P[:,1]*13)%1)-.5)>.42);return c*(1-b[:,None])+cm*l[:,None]*b[:,None]
def hd(P,N):
    c=red(P,N);b=ss(-.015,.02,.715-P[:,1]+.25*P[:,0]**2*1.5)*ss(.06,.14,P[:,2]);return c*(1-b[:,None])+cm*b[:,None]
m.add(ell((0,.35,0),(.19,.225,.17)),belly,'body');m.add(ell((0,.78,.04),(.235,.21,.205)),hd,'head',.06);m.add(ell((0,.7,.18),(.17,.095,.12)),hd,'head',.07)
m.add(chain([(-.11,.715,.275),(-.05,.69,.3),(0,.688,.305),(.05,.69,.3),(.12,.725,.27)],[.006,.009,.009,.009,.006]),'#5a1418','head',.01,cut=True);m.sym(lambda s:ell((s*.035,.765,.292),(.012,.009,.012)),'#7a1420','head',k=.006,cut=True)
m.add(cone((.06,.695,.29),(.062,.665,.296),.014,.003),'#ffffff','head',.004)
for s in(1,-1):
    m.add(chain([(s*.13,.93,-.0),(s*.22,1.02,-.02),(s*.22,1.13,.02)],[.064,.047,.012]),two('#fff0cf','#d8b98a',lambda P,N:ss(.95,1.12,P[:,1])),'head',.015,disp=None);m.add(cone((s*.2,.84,-.06),(s*.31,.9,-.12),.05,.012),red,'head',.04);m.add(chain([(s*.045,.885,.255),(s*.125,.91,.245),(s*.2,.945,.18)],[.02,.027,.017]),'#5a1a1c','head',.01)
FL=lambda P,N:(hexc('#e8401c')+(hexc('#ffb52e')-hexc('#e8401c'))*ss(.95,1.13,P[:,1]+.4*P[:,2])[:,None],.3*np.ones(len(P)))
for a in((-.07,.94,-.02,.03),(0,1.0,-.03,.045),(.07,.93,-.05,.03)):m.add(chain([(a[0],.93,.12),(a[0]*1.3,a[1]+.06,.08),(a[0]*1.1+.02,a[1]+.1,-.02+a[2]),(a[0]+.05,a[1]+.05,-.12+a[2])],[.05,.05,.036,.008]),FL,'head',.025)
for y,z,q in((.62,-.17,.05),(.5,-.18,.05),(.38,-.18,.045)):m.add(cone((0,y,z+.02),(0,y+.05,z-.07),q,.008),'#b81f30','body',.03)
m.add(chain([(0,.25,-.1),(-.14,.17,-.24),(-.29,.2,-.29),(-.4,.32,-.26)],[.12,.08,.055,.035]),red,'tail',.06)
for s,t in((1,'R'),(-1,'L')):
    m.add(chain([(s*.15,.46,.06),(s*.215,.39,.13),(s*.17,.38,.2)],[.06,.05,.05]),red,'arm'+t,.03)
    for a in(-.028,0,.028):m.add(cone((s*.17+a,.375,.235),(s*.17+a,.35,.262),.018,.004),'#fff4de','arm'+t,.005)
    m.add(ell((s*.15,.21,.03),(.095,.115,.11)),red,'leg'+t,.04);m.add(ell((s*.15,.08,.07),(.07,.075,.1)),red,'leg'+t,.04)
    for a in(-.036,0,.036):m.add(cone((s*.15+a,.04,.15),(s*.15+a,.025,.19),.02,.005),'#fff4de','leg'+t,.005)
    m.add(chain([(s*.1,.52,-.14),(s*.3,.7,-.2),(s*.46,.68,-.17)],[.038,.03,.023]),red,'wing'+t,.03);m.add(cone((s*.3,.7,-.2),(s*.31,.76,-.2),.02,.004),'#fff4de','wing'+t,.01)
    for q in((s*.66,.46,-.1),(s*.45,.37,-.2),(s*.28,.36,-.2)):m.add(cone((s*.46,.68,-.17) if q[0]*s>.6 else (s*.3,.69,-.2),q,.018,.009),red,'wing'+t,.01)
    m.x.append(dict(t='mem',bone='wing'+t,c='#ffcf90',pts=[[s*.1,.5,-.17],[s*.3,.7,-.2],[s*.46,.68,-.17],[s*.66,.46,-.1],[s*.52,.47,-.2],[s*.45,.37,-.2],[s*.36,.44,-.2],[s*.28,.36,-.2],[s*.2,.42,-.19]]))
m.eyes=[dict(p=[s*.112,.81,.17],r=.103,iris='#d8431c',iris2='#6a1208',bone='head',dir=[s*.2,-.02,1],lid='#b81f30',brow=.0) for s in(1,-1)];m.x+=[dict(t='fire',p=[-.41,.33,-.25],s=.36,bone='tail')]
bake(27,m,cell=.0115)
# 19 바위거북
m=Mob('바위거북',{'root':(v(0,0,0),None),'body':(v(0,.35,0),'root'),'head':(v(0,.33,.3),'body'),'armR':(v(.27,.24,.22),'body'),'armL':(v(-.27,.24,.22),'body'),'legR':(v(.26,.22,-.26),'body'),'legL':(v(-.26,.22,-.26),'body')})
g0,g1,mo0,mo1=map(hexc,('#c6c2b9','#8a8883','#86c02e','#55891f'))
def shell(P,N):
    vv,i=vor(P,3.9);r=(i*7919)%97/97.;c=g1+(g0-g1)*(.35*r+.65*np.clip(N[:,1]*.8+.35,0,1))[:,None];c=c*(.72+.28*ss(.0,.1,vv))[:,None];ms=ss(-.03,.07,P[:,1]-.62+.26*fbm(P,5)+.03*np.sin(P[:,0]*23));mc=mo1+(mo0-mo1)*np.clip(.5+1.4*fbm(P,26),0,1)[:,None];return c*(1-ms[:,None])+mc*ms[:,None]
def dS(P):
    vv,i=vor(P,3.9);ms=ss(-.03,.07,P[:,1]-.62+.26*fbm(P,5));return (-.03*(1-ss(0,.2,vv))+.02*((i*31)%7/7.-.5))*(1-.7*ms)+ms*(.02+.022*fbm(P,24))
m.add(ell((0,.48,-.03),(.46,.42,.45)),shell,'body',disp=dS);m.add(box((0,.12,-.03),(.6,.17,.6),.02),'#6a5a42','body',.03,cut=True);m.add(ell((0,.27,0),(.37,.14,.38)),'#c9b183','body',.03)
g2,g3=hexc('#93bb4a'),hexc('#6f9a30')
def skin(P,N):vv,i=vor(P,10.);q=ss(.1,.2,vv)*((i*37)%5>2);return g2+(g3-g2)*np.clip(q*.8+.25-.35*N[:,1],0,1)[:,None]
def hs(P,N):b=ss(-.01,.03,.36-P[:,1])*ss(.4,.5,P[:,2]);return (g2+(g3-g2)*np.clip(.3-.4*N[:,1]+.4*fbm(P,9),0,1)[:,None])*(1-b[:,None])+hexc('#d8dc8e')*b[:,None]
m.add(cone((0,.3,.2),(0,.38,.42),.14,.14),skin,'head',.05);m.add(ell((0,.43,.5),(.23,.2,.19)),hs,'head',.06);m.add(ell((0,.37,.6),(.18,.105,.12)),hs,'head',.07)
m.add(chain([(-.15,.395,.66),(-.07,.35,.71),(0,.34,.722),(.07,.35,.71),(.15,.395,.66)],[.01,.013,.013,.013,.01]),'#33501a','head',.01,cut=True)
for s,t in((1,'R'),(-1,'L')):
    for n,z in(('arm',.24),('leg',-.28)):
        m.add(chain([(s*.27,.26,z),(s*.36,.1,z+.05)],[.13,.115]),skin,n+t,.05)
        for a in(-.065,0,.065):m.add(ell((s*.365+a,.042,z+.155-abs(a)*.35),(.034,.04,.04)),'#fff3d8',n+t,.01)
fl=[((-.13,.86,.17),.095),((-.33,.62,.27),.08)]
for c,q in fl:
    n=nrm(A(c)-A((0,.4,0)))
    e1=nrm(np.cross(n,(0,1,.2)));e2=np.cross(n,e1)
    for a in range(5):w=a*2*np.pi/5;m.add(ell(A(c)+n*.02+(e1*np.cos(w)+e2*np.sin(w))*q*.62,(q*.38,q*.38,q*.3)),'#ffffff','body',.006)
    m.add(ell(A(c)+n*.04,q*.27),'#ffc93a','body',.006)
def cap(P,N):vv,i=vor(P,14.);return hexc('#fff3e6')*(vv>.33)[:,None]+hexc('#e23a3a')*(vv<=.33)[:,None]
for c,q in(((.17,.88,.02),1.),((.31,.8,.07),.6)):m.add(cone(c,A(c)+(0.02,.12*q,0),.032*q,.03*q),'#fff0d8','body',.02);m.add(ell(A(c)+(.02,.14*q,0),(.11*q,.07*q,.11*q)),cap,'body',.006)
for a,b in(((-.02,.93,-.05),(-.1,1.0,-.02)),((-.02,.93,-.05),(.06,1.02,-.03)),((.42,.55,.17),(.5,.62,.22)),((-.4,.62,.1),(-.49,.7,.14))):m.add(cone(a,b,.012,.012),'#4c7f1c','body',.01);m.add(ell(b,(.088,.03,.055),rotm(0,0,35)),'#86d63e','body',.008)
m.eyes=[dict(p=[s*.11,.485,.595],r=.108,iris='#8a4a1c',iris2='#3a1a08',bone='head',dir=[s*.18,-.05,1],lid='#86ad3e',brow=.0,half=.27) for s in(1,-1)]
bake(19,m,cell=.0125,hi=(.8,1.2,.9))
# 28 장판두더지 (땅에서 솟음: 아래는 땅속)
m=Mob('장판두더지',{'root':(v(0,0,0),None),'body':(v(0,.1,0),'root'),'head':(v(0,.45,0),'body'),'armR':(v(.3,.2,.1),'body'),'armL':(v(-.3,.2,.1),'body')})
F=fur('#6f4533','#8a5a42',amp=.002);F2=fur('#e2c09a','#f0d8b6',amp=.0015)
def mole(P,N):
    a=F['col'](P,N);b=F2['col'](P,N);w=ss(.2,.3,P[:,2])*(ss(0,.05,.18-np.hypot(P[:,0]*.8,(P[:,1]-.42)*1.15))+ss(0,.06,.13-abs(P[:,0]))*(P[:,1]<.36));w=np.clip(w,0,1)[:,None];return a*(1-w)+b*w
m.add(ell((0,.24,0),(.43,.44,.35)),mole,'body',disp=F['disp']);m.add(ell((0,.57,.02),(.34,.29,.28)),mole,'head',.1,disp=F['disp']);m.sym(lambda s:ell((s*.105,.45,.26),(.13,.095,.1)),mole,'head',k=.04,disp=F2['disp'])
m.add(ell((0,.545,.36),(.112,.08,.082)),'#ff84a0','head',.01);m.add(chain([(-.15,.435,.33),(0,.37,.35),(.15,.435,.33)],[.03,.072,.03]),'#6a1420','head',.02,cut=True)
m.add(box((0,.405,.345),(.064,.052,.024),.014),'#fffaf0','head',.006);m.add(box((0,.4,.372),(.006,.055,.014),.002),'#c9b9a0','head',.002,cut=True);m.add(chain([(-.04,.35,.3),(-.05,.32,.365),(-.06,.255,.375)],[.045,.05,.045]),'#ff7f8c','head',.01)
for a,q in((-.04,.05),(.01,.1),(.06,.035)):m.add(chain([(a*.6,.83,0),(a,.9+q*.5,-.02),(a*1.4+.05,.9+q,-.01),(a*1.6+.1,.89+q,.01)],[.04,.036,.026,.007]),'#7a4a33','head',.02)
for s,t in((1,'R'),(-1,'L')):
    m.add(chain([(s*.09,.82,.235),(s*.16,.835,.22),(s*.225,.8,.18)],[.017,.023,.014]),'#4a2a1c','head',.01)
    m.add(ell((s*.33,.13,.14),(.14,.17,.15)),F['col'],'arm'+t,.05,disp=F['disp']);m.add(ell((s*.31,.1,.3),(.15,.1,.12)),F['col'],'arm'+t,.05,disp=F['disp'])
    for a in(-.08,0,.08):m.add(chain([(s*.31+a,.11,.39),(s*.31+a,.08,.47),(s*.31+a,.0,.49)],[.035,.031,.01]),'#fff2dc','arm'+t,.01)
    for y,z in((.02,.1),(-.01,.0),(-.04,-.09)):m.x.append(dict(t='rod',a=[s*.16,.47+y*.6,.3],b=[s*.42,.47+z*.9,.32],r=.007,c='#fff6e6',bone='head'))
m.eyes=[dict(p=[s*.125,.69,.21],r=.115,iris='#8a4a20',iris2='#2c1206',bone='head',dir=[-s*.05,.0,1],lid='#8a5438',brow=0) for s in(1,-1)]
bake(28,m,cell=.0125)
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
hn=lambda P,N:(hexc('#d8340c')+(hexc('#ffb02e')-hexc('#d8340c'))*ss(.66,.95,P[:,1])[:,None],1.*np.ones(len(P)))
m.add(chain([(0,.62,.66),(0,.68,.74),(0,.745,.77),(0,.81,.76)],[.058,.044,.027,.007]),hn,'head',.03,disp=lambda P:.006*fbm(P,16))
for s,t in((1,'R'),(-1,'L')):
    m.sym(lambda q:cone((q*.05,.735,.56),(q*.25,.83,.42),.042,.052),L['col'],'head',k=.02) if s==1 else None
    m.add(cone((s*.19,.74,.27),(s*.29,.9,.2),.06,.015),L['col'],'head',.03);m.add(ell((s*.075,.56,.725),(.022,.018,.02)),'#1c1014','head',.01,cut=True)
    m.add(chain([(s*.145,.43,.6),(s*.165,.5,.69),(s*.15,.6,.71)],[.044,.038,.008]),'#fff0d2','jaw',.01)
    for x,z in((.05,.68),(.1,.655)):m.add(cone((s*x,.44,z),(s*x,.505,z+.01),.02,.005),'#fff0d2','jaw',.006)
    m.add(chain([(s*.36,.5,.1),(s*.41,.28,.14),(s*.4,.1,.18)],[.17,.15,.14]),L['col'],'arm'+t,.06,disp=L['disp']);m.add(chain([(s*.27,.38,-.44),(s*.33,.2,-.46),(s*.33,.09,-.42)],[.17,.13,.12]),L['col'],'leg'+t,.06,disp=L['disp'])
    for n,x,z in(('arm',.4,.3),('leg',.33,-.31)):
        for a in(-.085,0,.085):m.add(ell((s*x+a,.05,z-abs(a)*.35),(.045,.05,.055)),'#c79a8c',n+t,.012)
    for p,q,n in(((s*.46,.74,.07),(s*.56,.83,.05),'arm'),((s*.52,.36,.14),(s*.61,.4,.14),'arm'),((s*.36,.62,-.4),(s*.45,.7,-.43),'body')):m.add(cone(p,q,.08,.014),lambda P,N:(hexc('#e8401c')+(hexc('#ff9a3c')-hexc('#e8401c'))*np.clip(N[:,1],0,1)[:,None],.25*np.ones(len(P))),n+t if n=='arm' else n,.015)
    for y,z,q in((.93,.02,.06),(.86,.16,.055)):m.add(cone((s*.12,y-.08,z),(s*.17,y+.06,z-.05),q,.01),'#54464c','body',.02)
for x,y in((-.07,.33),(.05,.3),(.11,.35)):m.add(chain([(x,.45,.66),(x,y,.665)],[.016,.01]),lambda P,N:(np.tile(hexc('#ff7a1a'),(len(P),1)),np.ones(len(P))),'jaw',.02);m.add(ell((x,y,.665),.017),lambda P,N:(np.tile(hexc('#ffc03a'),(len(P),1)),np.ones(len(P))),'jaw',.01)
m.eyes=[dict(p=[s*.15,.7,.5],r=.09,iris='#ffe27a',iris2='#ff6a08',sclera='#ff8a14',bone='head',dir=[s*.25,-.02,1],lid='#3a2f36',brow=.6,glow=1) for s in(1,-1)];m.x=[dict(t='fire',p=[0,.8,.4],s=.52,bone='head'),dict(t='fire',p=[0,1.0,-.24],s=.2,bone='body'),dict(t='smoke',p=[0,1.15,-.24],s=.9,bone='body',c='#3a2f38')]
bake(110,m,cell=.0145,lo=(-.9,-.05,-.95),hi=(.9,1.35,1))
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
