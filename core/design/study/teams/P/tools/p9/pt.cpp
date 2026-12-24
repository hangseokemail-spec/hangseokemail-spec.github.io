// 직접 짠 광선 추적기. 세모꼴, 해나 둥근 등 하나, 하늘빛, 다섯 재질(무광, 종이, 유리와 얼음, 금속, 실).
// pt 장면.txt 세모.bin 나갈.pfm 가로 세로 표본수
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;typedef float F;
struct V{F x,y,z;V(F a=0):x(a),y(a),z(a){}V(F a,F b,F c):x(a),y(b),z(c){}V operator+(V o)const{return{x+o.x,y+o.y,z+o.z};}V operator-(V o)const{return{x-o.x,y-o.y,z-o.z};}V operator*(V o)const{return{x*o.x,y*o.y,z*o.z};}V operator*(F a)const{return{x*a,y*a,z*a};}F operator[](int i)const{return(&x)[i];}};
F dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}F len(V a){return sqrtf(dot(a,a));}V nz(V a){return a*(1/max(len(a),1e-20f));}V vmin(V a,V b){return{min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};}V vmax(V a,V b){return{max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}F mx(V a){return max(a.x,max(a.y,a.z));}
struct Tri{V a,b,c,na,nb,nc,col;int m;};struct Fast{V a,e1,e2;};
struct R{uint64_t s;F operator()(){s^=s<<13;s^=s>>7;s^=s<<17;return min(.99999994f,(s>>40)*(1.f/16777216.f));}};
struct Mat{int t=0;F rough=.5,ior=1.31,bs=0,ba=0,bs2=0,ba2=0,tr=0,sheen=0;V ab=0;};
struct Node{V lo,hi;int l,n;};
vector<Tri> T;vector<Fast> Q;vector<Node> B;map<string,vector<F>> P;vector<Mat> M;
int rec(int s,int e,vector<V>&ce){int id=B.size();B.push_back({});V lo(1e9),hi(-1e9),cl(1e9),ch(-1e9);for(int i=s;i<e;i++){auto&t=T[i];for(V p:{t.a,t.b,t.c}){lo=vmin(lo,p);hi=vmax(hi,p);}V c=(t.a+t.b+t.c)*(1/3.f);cl=vmin(cl,c);ch=vmax(ch,c);}
 B[id].lo=lo;B[id].hi=hi;auto cen=[](const Tri&t,int a){return (t.a[a]+t.b[a]+t.c[a])/3;};auto area=[](V l,V h){V d=h-l;return d.x*d.y+d.y*d.z+d.z*d.x;};
 if(e-s<=4){B[id].l=s;B[id].n=e-s;return id;}int ba=-1,bb=0;F best=1e30;const int K=12;
 for(int a=0;a<3;a++){F w=ch[a]-cl[a];if(w<1e-7)continue;V L[K],H[K];int n[K]={};for(int k=0;k<K;k++)L[k]=V(1e9),H[k]=V(-1e9);for(int i=s;i<e;i++){int k=min(K-1,int((cen(T[i],a)-cl[a])/w*K));n[k]++;for(V p:{T[i].a,T[i].b,T[i].c}){L[k]=vmin(L[k],p);H[k]=vmax(H[k],p);}}
  F ra[K];int rn[K];V l(1e9),h(-1e9);int c=0;for(int k=K-1;k>0;k--){l=vmin(l,L[k]);h=vmax(h,H[k]);c+=n[k];ra[k]=c?area(l,h):0;rn[k]=c;}l=V(1e9);h=V(-1e9);c=0;for(int k=0;k<K-1;k++){l=vmin(l,L[k]);h=vmax(h,H[k]);c+=n[k];if(!c||!rn[k+1])continue;F q=area(l,h)*c+ra[k+1]*rn[k+1];if(q<best)best=q,ba=a,bb=k;}}
 int m;if(ba<0)m=(s+e)/2;else{F w=ch[ba]-cl[ba];m=partition(T.begin()+s,T.begin()+e,[&](const Tri&t){return min(K-1,int((cen(t,ba)-cl[ba])/w*K))<=bb;})-T.begin();}if(m==s||m==e)m=(s+e)/2;
 rec(s,m,ce);int r=rec(m,e,ce);B[id].l=r;B[id].n=0;return id;}
inline bool box(const Node&n,V o,V i,F t){F a=(n.lo.x-o.x)*i.x,b=(n.hi.x-o.x)*i.x,l=min(a,b),h=max(a,b);a=(n.lo.y-o.y)*i.y;b=(n.hi.y-o.y)*i.y;l=max(l,min(a,b));h=min(h,max(a,b));a=(n.lo.z-o.z)*i.z;b=(n.hi.z-o.z)*i.z;l=max(l,min(a,b));h=min(h,max(a,b));return h>=max(l,0.f)&&l<t;}
struct Hit{F t=1e9,u=0,v=0;int i=-1;};
Hit isect(V o,V d,F tm,bool any=false){Hit h;h.t=tm;V inv(1/(fabsf(d.x)<1e-9?1e-9f:d.x),1/(fabsf(d.y)<1e-9?1e-9f:d.y),1/(fabsf(d.z)<1e-9?1e-9f:d.z));int st[64],sp=0;st[sp++]=0;while(sp){int k=st[--sp];const Node&n=B[k];if(!box(n,o,inv,h.t))continue;if(n.n){for(int i=n.l;i<n.l+n.n;i++){const Fast&f=Q[i];V p=cross(d,f.e2);F det=dot(f.e1,p);if(fabsf(det)<1e-14)continue;F q=1/det;V s=o-f.a;F u=dot(s,p)*q;if(u<0||u>1)continue;V r=cross(s,f.e1);F v=dot(d,r)*q;if(v<0||u+v>1)continue;F t=dot(f.e2,r)*q;if(t>1e-5&&t<h.t){h={t,u,v,i};if(any)return h;}}}else{V c0=(B[k+1].lo+B[k+1].hi)-(B[n.l].lo+B[n.l].hi);if(dot(c0,d)>0){st[sp++]=k+1;st[sp++]=n.l;}else{st[sp++]=n.l;st[sp++]=k+1;}}}return h;}
F h3(int x,int y,int z){uint32_t n=x*374761393u+y*668265263u+z*2147483647u*3u+z*1274126177u;n=(n^(n>>13))*1274126177u;return ((n^(n>>16))&0xffffff)/16777216.f;}
F noise(V p){F fx=floorf(p.x),fy=floorf(p.y),fz=floorf(p.z);int i=fx,j=fy,k=fz;F u=p.x-fx,v=p.y-fy,w=p.z-fz;u=u*u*(3-2*u);v=v*v*(3-2*v);w=w*w*(3-2*w);auto L=[](F a,F b,F t){return a+(b-a)*t;};return L(L(L(h3(i,j,k),h3(i+1,j,k),u),L(h3(i,j+1,k),h3(i+1,j+1,k),u),v),L(L(h3(i,j,k+1),h3(i+1,j,k+1),u),L(h3(i,j+1,k+1),h3(i+1,j+1,k+1),u),v),w);}
F fbm(V p){return noise(p)*.5+noise(p*2.03+V(7))*.27+noise(p*4.1+V(19))*.15+noise(p*8.3+V(31))*.08;}
V bump(V n,V p,F s,F a){if(a<=0)return n;F e=.35f/s,c=fbm(p*s);V g((fbm((p+V(e,0,0))*s)-c)/e,(fbm((p+V(0,e,0))*s)-c)/e,(fbm((p+V(0,0,e))*s)-c)/e);g=g-n*dot(g,n);return nz(n-g*a);}
void basis(V n,V&t,V&b){t=nz(fabsf(n.x)>.7?cross(n,V(0,1,0)):cross(n,V(1,0,0)));b=cross(n,t);}
V toW(V n,F x,F y,F z){V t,b;basis(n,t,b);return t*x+b*y+n*z;}
V cosd(V n,R&r){F a=6.2831853f*r(),u=r(),s=sqrtf(u);return toW(n,s*cosf(a),s*sinf(a),sqrtf(1-u));}
V refl(V d,V n){return d-n*(2*dot(d,n));}
V p3(string k,V d=0){auto i=P.find(k);if(i==P.end())return d;return V(i->second[0],i->second[1],i->second[2]);}F p1(string k,F d=0){auto i=P.find(k);return i==P.end()?d:i->second[0];}
V sund,sunc,Lc,Lrad,Ln,Et,Eh,Eb,Sd,Sc,cloudc;F suna,Lr,Ss;bool hasL;
vector<F> G;int gx,gy,gz;V glo,ghi;F gmax=0;
F dens(V p){F a=(p.x-glo.x)/(ghi.x-glo.x)*(gx-1),b=(p.y-glo.y)/(ghi.y-glo.y)*(gy-1),c=(p.z-glo.z)/(ghi.z-glo.z)*(gz-1);if(a<0||b<0||c<0||a>=gx-1||b>=gy-1||c>=gz-1)return 0;int i=a,j=b,k=c;a-=i;b-=j;c-=k;auto g=[&](int x,int y,int z){return G[(size_t(z)*gy+y)*gx+x];};auto l=[](F p,F q,F t){return p+(q-p)*t;};return l(l(l(g(i,j,k),g(i+1,j,k),a),l(g(i,j+1,k),g(i+1,j+1,k),a),b),l(l(g(i,j,k+1),g(i+1,j,k+1),a),l(g(i,j+1,k+1),g(i+1,j+1,k+1),a),b),c);}
V env(V d){V c=d.z>0?Eh+(Et-Eh)*powf(d.z,.55f):Eh+(Eb-Eh)*powf(-d.z,.4f);F q=dot(d,Sd);if(Ss>0){F s=(q-Ss)/.03f;c=c+Sc*max(0.f,min(1.f,s));}return c;}
int CN=0;F cx0,cy0,cs;vector<V> CA; // 바닥에 모인 빛
V caus(V p){if(!CN||fabsf(p.z)>.02f)return 0;F a=(p.x-cx0)/cs*CN-.5f,b=(p.y-cy0)/cs*CN-.5f;if(a<0||b<0||a>=CN-1||b>=CN-1)return 0;int i=a,j=b;a-=i;b-=j;return (CA[j*CN+i]*(1-a)+CA[j*CN+i+1]*a)*(1-b)+(CA[(j+1)*CN+i]*(1-a)+CA[(j+1)*CN+i+1]*a)*b;}
V toLight(V p,R&r,F&tm,V&rad){if(hasL){F a=6.2831853f*r(),s=Lr*sqrtf(r());V q=Lc+toW(Ln,s*cosf(a),s*sinf(a),0)-p;F d=len(q);tm=d*.999f;q=q*(1/d);rad=Lrad*(max(0.f,-dot(q,Ln))*3.14159f*Lr*Lr/(d*d));return q;}tm=1e8;F a=6.2831853f*r(),s=suna*sqrtf(r());rad=sunc;return nz(toW(sund,s*cosf(a),s*sinf(a),1));}
// 그림자 선. 얼음 속에서 나간 선은 껍질을 그대로 지난다
V vis(V p,V d,F tm,bool inside){V w=1;for(int k=0;k<12;k++){Hit h=isect(p,d,tm);if(h.i<0)return w;Mat&m=M[T[h.i].m];if(m.t!=2||!inside)return 0;w=w*.95f;p=p+d*(h.t+1e-4f);tm-=h.t;}return 0;}
void shade(const Hit&h,V o,V d,V&p,V&ng,V&n){const Tri&t=T[h.i];p=o+d*h.t;ng=nz(cross(t.b-t.a,t.c-t.a));n=nz(t.na*(1-h.u-h.v)+t.nb*h.u+t.nc*h.v);if(dot(n,ng)<0)ng=ng*-1;}
F fres(F c,F e){F g=e*e-1+c*c;if(g<0)return 1;g=sqrtf(g);F a=(g-c)/(g+c),b=(c*(g+c)-1)/(c*(g-c)+1);return .5f*a*a*(1+b*b);}
V ggx(V n,F r,R&q){F a=r*r,u=q(),ph=6.2831853f*q(),c=sqrtf((1-u)/(1+(a*a-1)*u)),s=sqrtf(max(0.f,1-c*c));return toW(n,s*cosf(ph),s*sinf(ph),c);}
V trace(V o,V d,R&r,int maxd){V L=0,w=1;bool spec=true,in=false;V ab=0;int diff=0;
 for(int k=0;k<maxd;k++){Hit h=isect(o,d,1e8);
  if(in&&gmax>0){F t=0,te=h.i<0?0:h.t;for(;;){t-=logf(1-r())/gmax;if(t>=te)break;V p=o+d*t;if(r()<dens(p)/gmax){V a(expf(-ab.x*t),expf(-ab.y*t),expf(-ab.z*t));w=w*a*cloudc;F tm;V ra;V l=toLight(p,r,tm,ra);L=L+w*ra*vis(p,l,tm,true)*(1/12.566f);F z=1-2*r(),f=6.2831853f*r(),s=sqrtf(max(0.f,1-z*z));o=p;d=V(s*cosf(f),s*sinf(f),z);spec=false;goto next;}}}
  if(h.i<0){if(spec&&!hasL&&dot(d,sund)>cosf(suna)&&k){L=L+w*sunc*min(60.f,1/(3.14159f*suna*suna));}L=L+w*env(d);return L;}
  {if(hasL&&spec){F c=dot(d,Ln);if(c<0){F t=dot(Lc-o,Ln)/c;if(t>0&&t<h.t&&len(o+d*t-Lc)<Lr)L=L+w*vmin(Lrad,V(40));}}
  V p,ng,n;shade(h,o,d,p,ng,n);const Tri&t=T[h.i];Mat&m=M[t.m];
  if(m.t==2){bool en=dot(d,ng)<0;V nn=bump(n,p,m.bs,m.ba);nn=bump(nn,p,m.bs2,m.ba2);if(!en){nn=nn*-1;ng=ng*-1;w=w*V(expf(-m.ab.x*h.t),expf(-m.ab.y*h.t),expf(-m.ab.z*h.t));}if(m.rough>0)nn=ggx(nn,m.rough,r);F c=-dot(d,nn);if(c<.001f){nn=ng;c=max(.001f,-dot(d,ng));}F e=en?m.ior:1/m.ior,f=fres(c,e);if(r()<f){d=refl(d,nn);if(dot(d,ng)<0)d=refl(d,ng);o=p+ng*1e-4f;in=!en;}else{F q=1/e;d=nz(d*q+nn*(q*c-sqrtf(max(0.f,1-q*q*(1-c*c)))));if(dot(d,ng)>0)d=nz(d-ng*(2*dot(d,ng)));o=p-ng*1e-4f;in=en;}ab=m.ab;continue;}
  if(dot(n,d)>0)n=n*-1;if(dot(ng,d)>0)ng=ng*-1;if(dot(n,ng)<0)n=ng;
  if(m.t==3){V nn=ggx(bump(bump(n,p,m.bs,m.ba),p,m.bs2,m.ba2),m.rough,r);F c=max(0.f,-dot(d,nn));d=refl(d,nn);if(dot(d,ng)<=0)d=refl(d,ng);w=w*(t.col+(V(1)-t.col)*powf(1-c,5));o=p+ng*1e-4f;continue;}
  V nb=bump(bump(n,p,m.bs,m.ba),p,m.bs2,m.ba2);V al=t.col;
  if(m.t==4){F c=fres(max(0.f,-dot(d,nb)),1.5f);if(r()<c){V nn=ggx(nb,m.rough,r);d=refl(d,nn);if(dot(d,ng)<=0)return L;o=p+ng*1e-4f;spec=false;continue;}}
  L=L+w*al*caus(p);{F tm;V ra;V l=toLight(p,r,tm,ra);F c=dot(l,nb);bool back=dot(l,ng)<0;if(back&&m.tr>0)L=L+w*al*al*ra*vis(p-ng*1e-4f,l,tm,false)*(m.tr*fabsf(c)/3.14159f);else if(c>0&&!back){F sh=1+m.sheen*powf(1-max(0.f,-dot(d,nb)),3)*2;L=L+w*al*ra*vis(p+ng*1e-4f,l,tm,false)*(c*sh*(1-m.tr)/3.14159f);}}
  spec=false;if(m.tr>0&&r()<m.tr){w=w*al*al;d=cosd(ng*-1,r);o=p-ng*1e-4f;}else{w=w*al;d=cosd(nb,r);if(dot(d,ng)<=0)d=d-ng*(2*dot(d,ng));o=p+ng*1e-4f;}diff++;}
  next:;if(diff>=5)return L;if(k>4){F q=min(.95f,mx(w));if(r()>q)return L;w=w*(1/q);}}
 return L;}
int main(int c,char**v){ifstream f(v[1]);string l;while(getline(f,l)){istringstream s(l);string k;s>>k;vector<F> a;F x;while(s>>x)a.push_back(x);if(k=="mat"){Mat m;a.resize(12);m.t=a[0];m.rough=a[1];m.ior=a[2];m.bs=a[3];m.ba=a[4];m.bs2=a[5];m.ba2=a[6];m.tr=a[7];m.sheen=a[8];m.ab=V(a[9],a[10],a[11]);M.push_back(m);}else if(a.size())P[k]=a;}
 {FILE*q=fopen(v[2],"rb");int n;fread(&n,4,1,q);vector<F> b(size_t(n)*22);fread(b.data(),4,b.size(),q);T.resize(n);for(int i=0;i<n;i++){F*z=&b[size_t(i)*22];auto g=[&](int k){return V(z[k*3],z[k*3+1],z[k*3+2]);};T[i]={g(0),g(1),g(2),g(3),g(4),g(5),g(6),int(z[21])};}int h[3];if(fread(h,4,3,q)==3){gx=h[0];gy=h[1];gz=h[2];F e[6];fread(e,4,6,q);glo=V(e[0],e[1],e[2]);ghi=V(e[3],e[4],e[5]);G.resize(size_t(gx)*gy*gz);fread(G.data(),4,G.size(),q);for(F x:G)gmax=max(gmax,x);}fclose(q);}
 vector<V> ce;B.reserve(T.size());rec(0,T.size(),ce);Q.resize(T.size());for(size_t i=0;i<T.size();i++)Q[i]={T[i].a,T[i].b-T[i].a,T[i].c-T[i].a};fprintf(stderr,"tri %zu node %zu\n",T.size(),B.size());
 sund=nz(p3("sun",V(0,0,1)));sunc=p3("sunc");suna=p1("suna",.01);hasL=P.count("light");if(hasL){Lc=p3("light");Lr=p1("lr",1);Lrad=p3("lrad");Ln=nz(p3("lto")-Lc);}Et=p3("top");Eh=p3("hor");Eb=p3("bot");Sd=nz(p3("box",V(0,0,1)));Ss=p1("boxs",0);Sc=p3("boxc");cloudc=p3("cloud",V(.97));
 int W=atoi(v[4]),H=atoi(v[5]),N=atoi(v[6]);V e=p3("eye"),a=p3("to"),up=p3("up",V(0,1,0)),fw=nz(a-e),rt=nz(cross(fw,up)),u=cross(rt,fw);F ro=p1("roll",0);{V r2=rt*cosf(ro)+u*sinf(ro);u=u*cosf(ro)-rt*sinf(ro);rt=r2;}F fo=p1("fov",.4),ap=p1("ap",0),fd=p1("fd",len(a-e));
 if(P.count("caus")){auto q=P["caus"];cx0=q[0];cy0=q[1];cs=q[2];int K=q[3];CN=q[4];CA.assign(CN*CN,V(0));V lo=p3("clo"),hi=p3("chi");V d0=hasL?nz(p3("lto")-Lc):sund*-1;V tb,bb;basis(d0,tb,bb);
  // 빛 쪽에서 본 유리 상자의 넓이
  F a0=1e9,a1=-1e9,b0=1e9,b1=-1e9;for(int i=0;i<8;i++){V p(i&1?hi.x:lo.x,i&2?hi.y:lo.y,i&4?hi.z:lo.z);p=p-(hi+lo)*.5f;a0=min(a0,dot(p,tb));a1=max(a1,dot(p,tb));b0=min(b0,dot(p,bb));b1=max(b1,dot(p,bb));}
  F area=(a1-a0)*(b1-b0);int nt=omp_get_max_threads();vector<vector<V>> A(nt,vector<V>(CN*CN,V(0)));
  #pragma omp parallel for schedule(dynamic)
  for(int c=0;c<64;c++){R r{uint64_t(c+1)*0x9E3779B97F4A7C15ull};for(int i=0;i<9;i++)r();auto&D=A[omp_get_thread_num()];for(int i=0;i<K/64;i++){V q=(hi+lo)*.5f+tb*(a0+(a1-a0)*r())+bb*(b0+(b1-b0)*r());F an=6.2831853f*r(),s=suna*sqrtf(r());V d=nz(toW(d0,s*cosf(an),s*sinf(an),1)),o=q-d*20;V w=sunc*(area/K);bool g=false,in=false;V ab=0;
   for(int k=0;k<14;k++){Hit h=isect(o,d,1e8);if(h.i<0)break;V p,ng,n;shade(h,o,d,p,ng,n);Mat&m=M[T[h.i].m];if(in&&gmax>0){F tt=0;bool sc=false;for(;;){tt-=logf(1-r())/gmax;if(tt>=h.t)break;if(r()<dens(o+d*tt)/gmax){sc=true;break;}}if(sc){o=o+d*tt;F z=1-2*r(),f=6.2831853f*r(),s=sqrtf(max(0.f,1-z*z));d=V(s*cosf(f),s*sinf(f),z);continue;}}
    if(m.t!=2){if(g&&fabsf(p.z)<.02f){int x=(p.x-cx0)/cs*CN,y=(p.y-cy0)/cs*CN;if(x>=0&&y>=0&&x<CN&&y<CN)D[y*CN+x]=D[y*CN+x]+w;}break;}
    g=true;bool en=dot(d,ng)<0;V nn=bump(bump(n,p,m.bs,m.ba),p,m.bs2,m.ba2);if(!en){nn=nn*-1;ng=ng*-1;w=w*V(expf(-m.ab.x*h.t),expf(-m.ab.y*h.t),expf(-m.ab.z*h.t));}if(m.rough>0)nn=ggx(nn,m.rough,r);F c=-dot(d,nn);if(c<.001f){nn=ng;c=max(.001f,-dot(d,ng));}F e=en?m.ior:1/m.ior;if(r()<fres(c,e)){d=refl(d,nn);o=p+ng*1e-4f;in=!en;}else{F q=1/e;d=nz(d*q+nn*(q*c-sqrtf(max(0.f,1-q*q*(1-c*c)))));o=p-ng*1e-4f;in=en;}}}}
  F ca=cs*cs/CN/CN;for(auto&D:A)for(int i=0;i<CN*CN;i++)CA[i]=CA[i]+D[i]*(1/(ca*3.14159f));for(int it=0;it<int(p1("cblur",1));it++)for(int st:{1,CN}){auto Z=CA;for(int i=CN;i<CN*CN-CN;i++)CA[i]=(Z[i-st]+Z[i]*2+Z[i+st])*.25f;}}
 vector<F> O(W*H*3);F clampv=p1("clamp",12);
 #pragma omp parallel for schedule(dynamic,4)
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){R r{(uint64_t(y)*W+x+1)*0x9E3779B97F4A7C15ull};for(int i=0;i<6;i++)r();V s=0;F ox=r(),oy=r();for(int i=0;i<N;i++){F a1=fmodf(ox+i*.7548777f,1.f),b1=fmodf(oy+i*.5698403f,1.f);F px=(x+a1-W*.5f)/W*fo*2,py=-(y+b1-H*.5f)/W*fo*2;V d=nz(fw+rt*px+u*py),o=e;if(ap>0){V q=e+d*(fd/dot(d,fw));F an=6.2831853f*r(),rr=ap*sqrtf(r());o=e+rt*(rr*cosf(an))+u*(rr*sinf(an));d=nz(q-o);}V c=trace(o,d,r,24);F m=mx(c);if(!(m<1e9))continue;if(m>clampv)c=c*(clampv/m);s=s+c;}s=s*(1.f/N);O[(y*W+x)*3]=s.x;O[(y*W+x)*3+1]=s.y;O[(y*W+x)*3+2]=s.z;}
 FILE*q=fopen(v[3],"wb");fwrite(O.data(),4,O.size(),q);fclose(q);}
