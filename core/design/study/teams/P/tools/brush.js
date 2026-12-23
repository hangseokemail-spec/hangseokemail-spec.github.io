/* 붓 흉내: 뼈대 점과 눌림(굵기)만 적으면 털 가닥으로 긋는다. 바깥 파일 없음, 우리가 만든 것(마음대로 씀).
   한 획 = "x,y,굵기 x,y,굵기 …"  또는 {p:"…", dry:[처음,끝], fray:끝이 갈라지는 길이, head:들머리 갈라짐, side:한쪽만 마름(-1..1), ink:먹 0..1, fade:끝으로 옅어짐}
   Brush.write(ctx, 획들, {x,y,k:배율, rot:도, slant, fat:굵기배, press:굵고 가는 차이 키우기(1 그대로, 1.5 크게), color, dpr, seed, nib:붓 자리 납작함(1 둥근 붓), ang:붓 잡은 각, pow:붓 자리 모남(2 둥긂, 5 네모남. 옛 글씨·새김), hair:털 굵기,
     rough:가장자리 떨림, wave:떨림의 길이px, wet:번짐px, grain:종이결, tone:먹의 짙고 옅음, soft:옅은 먹 그대로, wash:겹칠수록 짙어지는 묽은 먹 0..1})
   dry 0 흠뻑 / .3 줄무늬 조금 / .5 갈필 / .65 거의 마름 */
(function(G){
function rnd(s){return function(){s|=0;s=s+0x6D2B79F5|0;var t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function h2(x,y,s){var n=Math.imul(x,374761393)+Math.imul(y,668265263)+Math.imul(s,1274126177)|0;n=Math.imul(n^n>>>13,1274126177);return((n^n>>>16)>>>0)/4294967296}
function noise(x,y,s){var a=Math.floor(x),b=Math.floor(y),u=x-a,v=y-b;u=u*u*(3-2*u);v=v*v*(3-2*v);
 return (h2(a,b,s)*(1-u)+h2(a+1,b,s)*u)*(1-v)+(h2(a,b+1,s)*(1-u)+h2(a+1,b+1,s)*u)*v}
function parse(p){return typeof p==='string'?p.trim().split(/\s+/).map(function(q){return q.split(',').map(Number)}):p}
/* 센트리페탈 캣멀롬: 모서리에서 부풀지 않는다 */
function spline(P,step){var o=[],i,n=P.length;
 for(i=0;i<n-1;i++){var a=P[Math.max(0,i-1)],b=P[i],c=P[i+1],d=P[Math.min(n-1,i+2)],L=Math.hypot(c[0]-b[0],c[1]-b[1]),m=Math.max(2,Math.ceil(L/Math.max(step,Math.min(b[2],c[2])/28)));
  var d1=Math.sqrt(Math.hypot(b[0]-a[0],b[1]-a[1]))||1e-3,d2=Math.sqrt(L)||1e-3,d3=Math.sqrt(Math.hypot(d[0]-c[0],d[1]-c[1]))||1e-3;
  var T=[0,1].map(function(k){return[
   d2*((b[k]-a[k])/d1*(d1>.01?1:0)-(c[k]-a[k])/(d1+d2)+(c[k]-b[k])/d2),
   d2*((c[k]-b[k])/d2-(d[k]-b[k])/(d2+d3)+(d[k]-c[k])/d3*(d3>.01?1:0))]});
  for(var j=0;j<m+(i===n-2?1:0);j++){var t=j/m,t2=t*t,t3=t2*t,q=[];
   for(var k=0;k<2;k++)q[k]=(2*t3-3*t2+1)*b[k]+(t3-2*t2+t)*T[k][0]+(-2*t3+3*t2)*c[k]+(t3-t2)*T[k][1];
   var e=t*t*(3-2*t);q[2]=b[2]+(c[2]-b[2])*e;o.push(q)}}
 return o}
/* 점마다 붓 자리(타원)를 찍으며, 그 자리가 붓의 몇째 털(c)이 몇 걸음째(s) 지난 곳인지 적는다. 마름은 털마다 결정된다. */
function stroke(B,cw,ch,st,o,seed,M){
 if(typeof st==='string'||Array.isArray(st))st={p:st};
 var D=o.dpr,k=o.K,P=parse(st.p).map(function(q){var x=q[0]-(o.slant||0)*q[1],y=q[1];return[M[4]+(M[0]*x-M[1]*y)*k,M[5]+(M[1]*x+M[0]*y)*k,(o.press?Math.max(2.6,14*Math.pow(q[2]/14,o.press)):q[2])*k*(o.fat||1)]});
 var S=spline(P,1.3*D),n=S.length,i,W=0,s=[0],x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;
 for(i=0;i<n;i++){var w=S[i][2]=Math.max(.6*D,S[i][2]);W=Math.max(W,w);if(i)s[i]=s[i-1]+Math.hypot(S[i][0]-S[i-1][0],S[i][1]-S[i-1][1]);
  x0=Math.min(x0,S[i][0]-w*.75);x1=Math.max(x1,S[i][0]+w*.75);y0=Math.min(y0,S[i][1]-w*.75);y1=Math.max(y1,S[i][1]+w*.75)}
 x0=Math.max(0,Math.floor(x0)-2);y0=Math.max(0,Math.floor(y0)-2);x1=Math.min(cw,Math.ceil(x1)+2);y1=Math.min(ch,Math.ceil(y1)+2);var bw=x1-x0,bh=y1-y0;if(bw<1||bh<1)return;
 var A=new Float32Array(bw*bh),E=new Float32Array(bw*bh),L=s[n-1]||1,g=function(a,b){return st[a]!=null?st[a]:o[a]!=null?o[a]:b};
 var d=g('dry',0);if(typeof d==='number')d=[d*.3,d];
 var fr=g('fray',0)*k,hd=g('head',0)*k,side=g('side',0),sq=g('nib',.72),an=g('ang',-42)*Math.PI/180,ro=g('rough',.06),wv=g('wave',24),pw=g('pow',2),ca=Math.cos(an),sa=Math.sin(an),ink=g('ink',1),fade=g('fade',0),edge=g('edge',0),hs=g('hair',3.2)*D;
 for(i=0;i<n;i++){var a=S[Math.max(0,i-4)],b=S[Math.min(n-1,i+4)],q=Math.hypot(b[0]-a[0],b[1]-a[1])||1,tx=(b[0]-a[0])/q,ty=(b[1]-a[1])/q,X=S[i][0],Y=S[i][1],h=S[i][2]/2;
  var ed1=1+ro*2*(noise(s[i]/(wv*D),3,seed)-.5)+ro*.8*(noise(s[i]/(5*D),4,seed)-.5),ed2=1+ro*2*(noise(s[i]/(wv*D),9,seed)-.5)+ro*.8*(noise(s[i]/(5*D),8,seed)-.5),hm=h*(1+ro*1.5)*(pw>2?1.42:1);
  var ya=Math.max(y0,Math.floor(Y-hm)),yb=Math.min(y1-1,Math.ceil(Y+hm)),xa=Math.max(x0,Math.floor(X-hm)),xb=Math.min(x1-1,Math.ceil(X+hm));
  for(var y=ya;y<=yb;y++)for(var x=xa;x<=xb;x++){var ex=x-X,ey=y-Y,u=ex*ca+ey*sa,v=(-ex*sa+ey*ca)/sq,cr=(-ex*ty+ey*tx),rr=(pw===2?Math.sqrt(u*u+v*v):Math.pow(Math.pow(Math.abs(u),pw)+Math.pow(Math.abs(v),pw),1/pw))/(h*(cr>0?ed1:ed2));
   if(rr>=1)continue;var al=s[i]+ex*tx+ey*ty,c=cr/h,r=al<0?0:al>L?1:al/L,dd=d[0]+(d[1]-d[0])*r,z=1,e=Math.min(1,(1-rr)*h/(1.1*D));
   if(dd>.02){dd+=.16*c*c*c*c+side*c*.4;var hc=c*W*.5,no=.55*noise(hc/(hs*2.6)+50,al/(230*D),seed+5)+.3*noise(hc/hs+90,al/(120*D),seed+6)+.15*noise(x/(1.8*D),y/(1.8*D),77),t=(no-dd*.92)/.07+.5;if(t<=0)z=0;else if(t<1)z*=t}
   if(fr&&al>L-fr*(noise(c*W*.5/(hs*1.7),2,seed+8)*1.1))z=0;if(hd&&al<hd*noise(c*W*.5/(hs*1.7),5,seed+9)-h*.5)z=0;
   if(z&&(fade||edge||ink<1))z*=ink*(1-fade*r)*(1-edge*(1-c*(side<0?-1:1))*.5);
   var I=(y-y0)*bw+x-x0;A[I]=z;if(e>E[I])E[I]=e}}
 var wash=o.wash;for(var y=0;y<bh;y++)for(var x=0;x<bw;x++){var v=A[y*bw+x]*E[y*bw+x];if(v){var q=(y+y0)*cw+x+x0;B[q]=wash?1-(1-B[q])*(1-v*wash):Math.max(B[q],v)}}}
function write(ctx,list,o){o=o||{};var D=o.dpr=o.dpr||1;o.K=(o.k||1)*D;var cw=ctx.canvas.width,ch=ctx.canvas.height,B=new Float32Array(cw*ch),t=(o.rot||0)*Math.PI/180;
 var M=[Math.cos(t),Math.sin(t),0,0,(o.x||0)*D,(o.y||0)*D];
 list.forEach(function(s,i){stroke(B,cw,ch,s,o,(o.seed||1)*101+i*17,M)});
 var bl=document.createElement('canvas');bl.width=cw;bl.height=ch;var b=bl.getContext('2d',{willReadFrequently:true}),im=b.createImageData(cw,ch),a=im.data,i;for(i=0;i<B.length;i++)a[i*4+3]=B[i]*255;b.putImageData(im,0,0);
 var wet=o.wet!=null?o.wet:.7;if(wet){var b2=document.createElement('canvas');b2.width=cw;b2.height=ch;var c2=b2.getContext('2d',{willReadFrequently:true});c2.filter='blur('+wet*D+'px)';c2.drawImage(bl,0,0);bl=b2;b=c2;im=b.getImageData(0,0,cw,ch);a=im.data;b.filter='none'}
 var m=/^#(..)(..)(..)$/.exec(o.color||'#17140f'),r=m.slice(1).map(function(h){return parseInt(h,16)}),tone=o.tone||0,gr=o.grain!=null?o.grain:.3,soft=o.wash||o.soft;
 for(var y=0,k=0;y<ch;y++)for(var x=0;x<cw;x++,k+=4){var v=a[k+3]/255;if(!v)continue;var g=noise(x/(1.5*D),y/(1.5*D),31)-.5;
  if(soft)v*=(1+g*gr)*(1-tone*noise(x/(80*D),y/(80*D),12));else{v=(v+g*gr-.34)/.3;v=v<0?0:v>1?1:v;if(tone)v*=1-tone*(.2+.8*noise(x/(70*D),y/(120*D),12))-tone*.3*(g+.5)}
  a[k]=r[0];a[k+1]=r[1];a[k+2]=r[2];a[k+3]=Math.min(1,v)*255}
 b.clearRect(0,0,cw,ch);b.putImageData(im,0,0);ctx.save();ctx.setTransform(1,0,0,1,0,0);ctx.globalCompositeOperation=o.mix||'source-over';ctx.drawImage(bl,0,0);ctx.restore()}
/* 튄 먹 */
function spatter(ctx,x,y,rad,n,o){o=o||{};var D=o.dpr||1,R=rnd(o.seed||5);ctx.fillStyle=o.color||'#17140f';for(var i=0;i<n;i++){var a=R()*6.283,d=Math.pow(R(),.6)*rad,z=Math.pow(R(),4)*(o.max||6)+.6;ctx.beginPath();ctx.ellipse((x+Math.cos(a)*d*(o.sx||1))*D,(y+Math.sin(a)*d)*D,z*D,z*D*(.7+.3*R()),a,0,7);ctx.fill()}}
/* ㅇ: 가운데, 반지름, 시작 각(도), 굵기 [처음,왼쪽,아래,오른쪽,끝] — 처음과 끝을 겹쳐 이음매를 숨긴다 */
function ring(cx,cy,rx,ry,a,w,tilt){var o=[],i,n=16,t=(tilt||0)*Math.PI/180;for(i=0;i<=n+1;i++){var h=(a-i*360/n)*Math.PI/180,f=Math.min(1,i/n)*4,k=Math.min(3,Math.floor(f)),x=Math.cos(h)*rx,y=Math.sin(h)*ry;o.push([cx+x*Math.cos(t)-y*Math.sin(t),cy+x*Math.sin(t)+y*Math.cos(t),w[k]+(w[k+1]-w[k])*(f-k)])}return o}
G.Brush={ring:ring,write:write,spatter:spatter,noise:noise,rnd:rnd};
})(typeof window!=='undefined'?window:globalThis);
