import os,sys;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../teams/P/tools'))
from title_lib import *
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter,map_coordinates
from shapely.affinity import translate,scale
from shapely.ops import unary_union
f=ttf('Black Han Sans',400,'막이오르면')
WW,HH=1366,1024
m=Image.new('L',(WW*2,HH*2),0);dr=ImageDraw.Draw(m)
def put(txt,x0,y1,wid,h,gap=22):
    x=x0
    for c,w in zip(txt,wid):
        if c==' ':x+=w;continue
        g=unary_union(polys(f,c)[0]);b=g.bounds;g=scale(translate(g,-b[0],-b[3]),w/(b[2]-b[0]),h/(b[3]-b[1]),origin=(0,0));g=translate(g,x,y1)
        for q in(g.geoms if hasattr(g,'geoms') else [g]):
            dr.polygon([(a*2,b*2) for a,b in q.exterior.coords],fill=255)
            for r in q.interiors: dr.polygon([(a*2,b*2) for a,b in r.coords],fill=0)
        x+=w+gap
put('막이',62,436,[372,270],384,26);put('오르면',402,846,[290,284,300],366)
M=np.asarray(m.resize((WW,HH)),float)/255
D=gaussian_filter(M,3.2)
P=11.0;ys=np.arange(-6,955,6)
hem=lambda x:905+58*np.cos((x/WW-.5)*2*np.pi*3)*0-0
def col(x0,w0,w1,color):
    """세로 주름 하나: 글자 안에서는 반 칸 밀리고 굵어진다"""
    v=map_coordinates(D,[np.clip(ys,0,HH-1),np.full(len(ys),min(max(x0,0),WW-1))],order=1)
    cx=x0+v*P*.5+1.2*np.sin(ys/210+x0*.011);w=w0+(w1-w0)*v
    L=np.c_[cx-w/2,ys];R=np.c_[cx+w/2,ys][::-1]
    def simp(A):
        k=[0]+[i for i in range(1,len(A)-1) if abs(A[i-1,0]-2*A[i,0]+A[i+1,0])>.06 or i%12==0]+[len(A)-1];return A[k]
    return 'M'+'L'.join(f'{a:.1f} {b:.0f}' for a,b in np.vstack([simp(L),simp(R)]))+'Z'
dk=lt=''
for i in range(-1,int(WW/P)+2):
    x=i*P;dk+=col(x,1.7,9.0,'');lt+=col(x+P*.5,1.7,1.7,'')
hem='M0 1024V912'
for i in range(0,int(WW/P)+2):
    x=i*P;y=912+7*math.sin(x/WW*math.pi*4);hem+=f'Q{x+P/2:.1f} {y+13:.1f} {x+P:.1f} {y:.1f}'
hem+='V1024Z'
svg=f'''<svg class="art" viewBox="0 0 {WW} {HH}"><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e0244f"/><stop offset=".6" stop-color="#ea3352"/><stop offset="1" stop-color="#ff6a4a"/></linearGradient><filter id="bb"><feGaussianBlur stdDeviation="8"/></filter><linearGradient id="gl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd27a" stop-opacity="0"/><stop offset="1" stop-color="#ffd27a" stop-opacity=".55"/></linearGradient><linearGradient id="st" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fffbe6"/><stop offset="1" stop-color="#ffd98a"/></linearGradient><linearGradient id="d" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2c0320"/><stop offset="1" stop-color="#3c0426"/></linearGradient><linearGradient id="l" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff8f7a"/><stop offset="1" stop-color="#ffe3a0"/></linearGradient></defs><rect width="{WW}" height="{HH}" fill="url(#g)"/><path d="{dk}" fill="url(#d)"/><path d="{lt}" fill="url(#l)"/><rect y="700" width="1366" height="240" fill="url(#gl)"/><path d="{hem}" fill="#2c0320" opacity=".35" filter="url(#bb)" transform="translate(0 0)"/><path d="{hem}" fill="url(#st)"/></svg>'''
t='무대 뒤에서만 스무 해를 노래한 사람';t2='창작 음악극, 3월 14일 첫 공연'
css='.a{position:absolute;font-family:"Gothic A1";font-weight:800;color:#3a0428;bottom:24px;font-size:33px;letter-spacing:-.02em}.t1{left:62px}.t2{right:62px}'
write('p-curtain-pleat-title',css,svg+f'<p class="a t1">{t}</p><p class="a t2">{t2}</p>',[face('Gothic A1',800,t+t2)])
p=S+'/elements/p-curtain-pleat-title/demo.html';h=open(p).read().replace('<title>견본','<title>막이 오르면');open(p,'w').write(h)
