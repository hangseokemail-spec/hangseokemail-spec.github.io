# 그믐: 흰 여우. 이마의 금빛 그믐달, 밤하늘 목도리와 달 노리개, 별밤에 담근 듯한 꼬리 끝
from sdf import *
ab=lambda p:np.abs(p*A(1,0,0))+p*A(0,1,1)
WH,SH,SB=hexc('#fbf9f6'),hexc('#c9d3ea'),hexc('#8fa3d0');NI,NB=hexc('#27306e'),hexc('#4a5cb0');GO=hexc('#f0b840');RE=hexc('#d9483f');PI=hexc('#f3a7a0')
def fur(p,d,amp,f=20,dirn=(1,.35,1),s=1):return d+amp*(np.abs(2*noise(p*A(*dirn),f,s,2)-1)-.5)
def tuft(d,p,a,b,r,k=.02):return smin(d,cone(p,a,b,r,.004),k)
def body(p):
    q=ab(p);d=ell(p,(0,.375,-.05),(.158,.150,.285));d=smin(d,ell(p,(0,.40,.12),(.150,.165,.150)),.06);d=smin(d,ell(q,(.085,.345,-.215),(.095,.145,.120)),.05);d=smin(d,cone(p,(0,.46,.15),(0,.60,.22),.115,.095),.06)
    for i in range(7): # 가슴 털
        a=(i-3)*.34;d=tuft(d,p,(np.sin(a)*.10,.42-.01*abs(i-3),.17+np.cos(a)*.06),(np.sin(a)*.150,.285+.022*abs(i-3),.225+np.cos(a)*.055),.042,.022)
    for x,y,z in((.13,.40,-.30),(.15,.30,-.32),(.11,.22,-.34),(.14,.27,.02)):d=tuft(d,q,(x*.8,y+.03,z+.05),(x*1.12,y-.03,z-.055),.035,.025)
    return fur(p,d,.008,17,(1,1,.4))
def cbody(p,N,cv):
    c=mix(WH*np.ones_like(p),SH*np.ones_like(p),.75*ss(.34,.18,p[...,1]));st=noise(p*A(1.3,1.3,.28),46,3,2);c=c*(.88+.20*st)[...,None];c=mix(c,SB,.35*ss(.62,.75,noise(p*A(1,1,.35),13,7,2)))
    q=ab(p);u=p[...,2]+.22;v=p[...,1]-.37;r=np.sqrt(u*u+v*v);th=np.arctan2(v,u);k=((r/.085*1.5-th/6.283)%1)-.5;return mix(c,NB,.85*(np.abs(k)<.12)*(r<.082)*(q[...,0]>.05))        # 엉덩이의 달무리 무늬
def head(p):
    q=ab(p);d=ell(p,(0,.70,.235),(.170,.150,.155));d=smin(d,cone(p,(0,.665,.33),(0,.640,.470),.072,.030),.05);d=smin(d,ell(q,(.095,.655,.265),(.090,.070,.085)),.04)
    e=cone(q,(.098,.79,.215),(.168,1.005,.185),.068,.012);e=smax(e,-ell(q,(.140,.870,.262),(.040,.105,.045)),.012);d=smin(d,e,.03)
    for a,b in(((.15,.66,.24),(.265,.625,.205)),((.145,.63,.24),(.235,.560,.205)),((.12,.60,.25),(.180,.505,.225)),((.145,.71,.21),(.245,.715,.165))):d=tuft(d,q,a,b,.045,.025)   # 볼 털
    d=tuft(d,p,(0,.82,.25),(0,.925,.255),.035,.02);d=tuft(d,q,(.03,.82,.24),(.055,.895,.235),.030,.02)
    d=smin(d,ell(p,(0,.660,.492),(.022,.017,.017)),.006);m=np.abs(p[...,1]-.622-.35*q[...,0])-.006;d=smax(d,-np.maximum(m,np.maximum(q[...,0]-.055,.36-p[...,2])),.006)
    return fur(p,d,.0045,22,(1,1,.5))
def chead(p,N,cv):
    q=ab(p);x,y,z=q[...,0],p[...,1],p[...,2];c=mix(WH*np.ones_like(p),SH*np.ones_like(p),.6*ss(.62,.52,y)+.5*ss(.12,.02,z));c=c*(.90+.17*noise(p*A(1,1,.35),50,3,2))[...,None]
    c=mix(c,PI,.95*ss(.012,-.006,ell(q,(.140,.870,.262),(.040,.105,.045)))*(z>.19));c=mix(c,NI,ss(.945,.985,y)*(x>.1))                            # 귀 끝은 밤빛
    c=mix(c,hexc('#2b2236'),ss(.006,.0,ell(p,(0,.660,.492),(.022,.017,.018))));c=mix(c,hexc('#5b2f3c'),(np.abs(y-.622-.35*x)<.007)*(x<.055)*(z>.36)*.9)
    # 눈가의 붉은 화장과 이마의 그믐달
    lu=x-.092;lv=y-.715;c=mix(c,RE,.95*(np.abs(lv-.55*lu-.002)<.0125*np.clip(1-(lu-.055)/.05,0,1))*(lu>.028)*(lu<.105)*(z>.2));c=mix(c,PI,.55*ss(.035,.012,np.sqrt((x-.105)**2+(y-.645)**2))*(z>.25))
    a=np.sqrt(p[...,0]**2+(y-.795)**2)-.034;b=np.sqrt((p[...,0]-.014)**2+(y-.801)**2)-.030;c=mix(c,GO,(np.maximum(a,-b)<0)*(z>.25)*1.)
    for k in(-1,1):c=mix(c,RE,(np.sqrt((x-.052)**2+(y-.785)**2)<.0085)*(z>.25)*.9)
    return c
def eyes(p):
    q=ab(p);R=rot('z',18);return ell(q,(.086,.707,.340),(.050,.044,.036),R)
def ceyes(p,N,cv):
    s=np.sign(p[...,0]);x=np.abs(p[...,0])-.083;y=p[...,1]-.707;c=GO*np.ones_like(p);r=np.sqrt(x*x+y*y);c=mix(c,hexc('#ffe89a'),ss(.0,-.02,y)*.8);c=mix(c,hexc('#2a1c3a'),ss(.0285,.0245,np.sqrt((x*1.10)**2+(y*.92)**2)));c=mix(c,A(1,1,1),np.maximum(ss(.0118,.0092,np.sqrt((x+.008*s)**2+(y-.011)**2)),ss(.0062,.0044,np.sqrt((x-.010*s)**2+(y+.012)**2))));return mix(c,hexc('#2a2040'),ss(.0195,.024,y-.34*x))
def scarf(p):
    r=np.sqrt((p[...,0]/1.05)**2+((p[...,2]-.185)/1.0)**2);y=p[...,1]-.515-.18*(p[...,2]-.185);th=np.arctan2(p[...,0],p[...,2]-.185);d=np.sqrt((np.maximum(np.abs(r-.128)-.008,0))**2+(np.maximum(np.abs(y)-.022,0))**2)-.018+.005*np.sin(th*9+y*60)
    d=smin(d,sph(p,(0,.478,.318),.030),.015);d=smin(d,smax(cone(p,(0,.505,.055),(.05,.40,-.12),.030,.055),np.abs((p-A(.02,.45,-.03))@A(.25,.86,-.45))-.014,.01),.02) # 등 뒤로 날리는 자락
    return d
def cscarf(p,N,cv):
    c=mix(NI*np.ones_like(p),NB*np.ones_like(p),noise(p,14,3,3));g=L((p*46)%1-.5);c=mix(c,A(1,.95,.75),(g<.17)*(noise(np.floor(p*46),1.7,5,1)>.55)*1.);y=p[...,1]-.515-.18*(p[...,2]-.185);c=mix(c,GO,(np.abs(np.abs(y)-.034)<.0045)*1.);return mix(c,GO*1.05,ss(.035,.030,L(p-A(0,.478,.318))))
def orn(p): # 달 노리개
    x,y,z=p[...,0],p[...,1]-.395,p[...,2]-.352;a=np.sqrt(x*x+y*y)-.040;b=np.sqrt((x-.014)**2+(y-.006)**2)-.031;d=smax(np.maximum(a,-b),np.abs(z)-.010,.006);d=smin(d,cone(p,(0,.455,.335),(0,.43,.350),.008,.008),.006);t=cone(p,(-.004,.352,.355),(-.004,.275,.362),.010,.021);return np.minimum(d,smax(t,.280-p[...,1],.004))
def corn(p,N,cv):return mix(GO*np.ones_like(p)*(.85+.3*noise(p,60,2,2))[...,None],RE*(.75+.5*noise(p*A(1,.15,1),140,4,1))[...,None],(p[...,1]<.350)*1.)
def leg(p): # 앞다리 하나. 엉덩이 관절이 원점, 아래로 .34
    d=cone(p,(0,.0,0),(0,-.16,.010),.062,.044);d=smin(d,cone(p,(0,-.16,.010),(0,-.285,.0),.040,.036),.03);d=smin(d,ell(p,(0,-.300,.022),(.050,.036,.064)),.02)
    for x in(-.024,.0,.024):d=smin(d,ell(p,(x*1.15,-.308,.072),(.0165,.022,.020)),.005)
    d=tuft(d,p,(0,-.13,-.03),(0,-.19,-.080),.026,.02);return smax(d,-.334-p[...,1],.006)
def cleg(p,N,cv):
    y=p[...,1];c=WH*np.ones_like(p)*(.88+.18*noise(p*A(1,.3,1),44,3,2))[...,None];c=mix(c,NI,ss(-.215,-.255,y+.02*np.sin(np.arctan2(p[...,0],p[...,2])*7)));c=mix(c,NB,.6*ss(-.215,-.255,y)*noise(p,30,2,2));return mix(c,GO,(np.abs(y+.205+.0*y)<.0065)*1.)
def tail(p): # 뿌리가 원점, 위로 1
    y=np.clip(p[...,1],0,1);r=np.sqrt(p[...,0]**2+(p[...,2]*1.12)**2);th=np.arctan2(p[...,0],p[...,2]);R=.030+.135*np.clip(np.sin(np.clip(y,0,1)**1.15*np.pi),0,1)**.85*(1-.12*y);R=R*(1+.10*np.abs(np.sin(th*3.5+y*5.5))*ss(.1,.5,y));d=(r-R)*.75;d=smax(d,p[...,1]-.995,.03);d=smax(d,-p[...,1]-.0,.02);return d
def ctail(p,N,cv):
    y=p[...,1];th=np.arctan2(p[...,0],p[...,2]);r=np.sqrt(p[...,0]**2+p[...,2]**2);w=y+.045*np.sin(th*5+1)+.03*np.sin(th*11);c=mix(WH*np.ones_like(p),SH*np.ones_like(p),.7*ss(.45,-.0,y));st=.5+.5*np.sin(th*22+y*30+noise(p,9,3,2)*9);c=c*(.88+.14*st)[...,None];c=mix(c,SB,ss(.58,.66,w)*.85);c=mix(c,NB,ss(.65,.72,w));c=mix(c,NI,ss(.74,.84,w))
    g=(p*34);f=L(g%1-.5);c=mix(c,A(1,.96,.8),(f<.20)*(noise(np.floor(g),1.7,5,1)>.52)*ss(.68,.74,w));return mix(c,GO,(np.abs(w-.585)<.007)*1.)
P=dict(body=(body,cbody,.0080,(-.24,.10,-.46),(.24,.74,.36),1500,1),head=(head,chead,.0062,(-.31,.46,.04),(.31,1.05,.54),2600,1.35),eyes=(eyes,ceyes,.0036,(-.16,.64,.26),(.16,.78,.40),220,2.2),scarf=(scarf,cscarf,.0062,(-.20,.34,-.22),(.20,.62,.39),900,1),orn=(orn,corn,.0042,(-.055,.26,.32),(.055,.48,.40),260,1.1),leg=(leg,cleg,.0062,(-.09,-.36,-.11),(.09,.09,.11),620,.8),tail=(tail,ctail,.0095,(-.24,-.03,-.22),(.24,1.03,.22),900,.8))
OPT=dict(many=('eyes','orn'),grp=dict(head='head',eyes='head',leg='leg',tail='tail'),cool=(.52,.50,.36),gy=.0,br=.05)
