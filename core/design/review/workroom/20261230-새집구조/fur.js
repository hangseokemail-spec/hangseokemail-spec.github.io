import * as T from 'three';
import {RoundedBoxGeometry as RB} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
// 집 그림과 같은 각도(X=x, Y=.85y-.527z)의 정사영. 빛은 왼쪽 위 앞, 그림자는 부드럽게 여러 번 겹쳐 굽는다
const S=8;  // 지도 1칸 = 8px
const tex=(w,h,f,r=[1,1])=>{const c=document.createElement('canvas');c.width=w;c.height=h;f(c.getContext('2d'),w,h);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.wrapS=t.wrapT=T.RepeatWrapping;t.repeat.set(...r);t.anisotropy=8;return t};
let sd=7;const rnd=()=>(sd=(sd*16807)%2147483647)/2147483647;
const wood=(base,dark,n=70)=>tex(1024,256,(g,w,h)=>{g.fillStyle=base;g.fillRect(0,0,w,h);for(let i=0;i<n;i++){const y=rnd()*h,a=2+rnd()*7,p=rnd()*6,l=.4+rnd()*1.8;g.strokeStyle=dark;g.globalAlpha=.05+rnd()*.16;g.lineWidth=l;g.beginPath();for(let x=0;x<=w;x+=16)g.lineTo(x,y+Math.sin(x/150+p)*a*.5+Math.sin(x/47+p)*.7);g.stroke()}g.globalAlpha=1});
const M=(o)=>new T.MeshStandardMaterial({roughness:.75,...o});
const oak=M({map:wood('#b98a5a','#5e3a1c')}),walnut=M({map:wood('#8a5a38','#3c2110')}),steel=M({color:'#2d3137',roughness:.5,metalness:.3}),paper=M({color:'#f4efe4',roughness:.95});
const box=(g,w,d,h,x,y,z,m,r=.6)=>{const o=new T.Mesh(new RB(w,h,d,3,Math.min(r,w/2.01,d/2.01,h/2.01)),m);o.position.set(x,z+h/2,y);g.add(o);return o};
const cyl=(g,r1,r2,h,x,y,z,m,s=20)=>{const o=new T.Mesh(new T.CylinderGeometry(r1,r2,h,s),m);o.position.set(x,z+h/2,y);g.add(o);return o};
const doc=(l)=>M({map:tex(128,170,(g,w,h)=>{g.fillStyle='#fbf8f0';g.fillRect(0,0,w,h);g.fillStyle='#6d6a64';for(let i=0;i<l;i++)g.fillRect(16,20+i*17,(i%4==3?50:96),5)}),roughness:.95});
const sheet=(g,x,y,z,a=0,m=doc(8),w=8.4,d=11)=>{const o=box(g,w,d,.35,x,y,z,m,.05);o.rotation.y=a;return o};
const note=(g,x,y,z,c,a=0)=>{const o=box(g,8,10.5,1.3,x,y,z,M({color:c}),.4);o.rotation.y=a;return o};
const cup=(g,x,y,z,c)=>{cyl(g,1.9,1.6,4,x,y,z,M({color:c}));cyl(g,1.5,1.5,.2,x,y,z+3.9,M({color:'#4a2c18'}))};
const pens=(g,x,y,z)=>{cyl(g,2.1,2,5.4,x,y,z,M({color:'#e7e2d6'}));['#d9822b','#3d6f9e','#4b8a5a','#c94f3d'].forEach((c,i)=>{const o=cyl(g,.35,.35,8.5,x+Math.cos(i*1.6)*.9,y+Math.sin(i*1.6)*.9,z+1,M({color:c}),8);o.rotation.z=(i-1.5)*.12})};
const plant=(g,x,y,z,s=1)=>{cyl(g,3.2*s,2.4*s,4.6*s,x,y,z,M({color:'#b5694a'}));for(let i=0;i<16;i++){const a=i*2.4,l=(5+rnd()*3)*s,o=new T.Mesh(new T.SphereGeometry(1,10,8),M({color:['#4f8a4a','#3f7540','#69a35c'][i%3]}));o.scale.set(1.7*s,.35*s,l/2);const e=.35+.75*(i/16);o.position.set(x+Math.cos(a)*l*.42*Math.cos(e),z+4.6*s+l*.45*Math.sin(e)+1,y+Math.sin(a)*l*.42*Math.cos(e));o.rotation.set(0,-a+Math.PI/2,0);o.rotateX(-e);g.add(o)}};
const lamp=(g,x,y,z)=>{cyl(g,2.4,2.6,.8,x,y,z,steel);cyl(g,.4,.4,11,x,y,z,steel,10);const o=cyl(g,2.2,4.4,4.4,x,y,z+9.5,M({color:'#f3d9a0',emissive:'#ffcf7a',emissiveIntensity:.35}))};
const books=(g,x,y,z)=>{['#3f5f7d','#c9853f','#e9e2d2','#5d7a52'].forEach((c,i)=>{const o=box(g,10,7,1.5,x+(i%2)*.6,y,z+i*1.5,M({color:c}),.25);o.rotation.y=(i-1.5)*.06})};
function table(g,W,D=36,H=25,mt=oak){box(g,W,D,2.4,W/2,D/2,H-2.4,mt,.9);for(const x of [5,W/2,W-5])for(const y of [4,D-4])box(g,2.4,2.4,H-2.4,x,y,0,steel,.4);for(const x of [5,W/2,W-5])box(g,1.8,D-8,1.6,x,D/2,H-5,steel,.3)}
// 의자: back=1이면 등받이가 보는 이 쪽(위를 보고 앉는 자리), 아니면 등받이가 뒤(앞을 보고 앉는 자리)
function chair(g,c,back){const f=M({color:c,roughness:.95}),X=13,Y=13;for(let i=0;i<5;i++){const a=i*Math.PI*2/5+.3,o=box(g,8,1.4,1.2,X+Math.cos(a)*4,Y+Math.sin(a)*4,1.4,steel,.4);o.rotation.y=-a;cyl(g,.9,.9,1.6,X+Math.cos(a)*7.6,Y+Math.sin(a)*7.6,0,steel,12)}cyl(g,1,1,8,X,Y,2,steel);box(g,18,17,3.4,X,Y,10,f,1.6);const b=box(g,17,2.8,15,X,back?Y+8.6:Y-8.6,15,f,1.4);b.rotation.x=back?.12:-.12;box(g,2.4,2,8,X,back?Y+9:Y-9,9,steel,.5)}
const LONG=v=>g=>{const W=168;table(g,W);const H=25,at=[21,61,101,141];at.forEach((x,i)=>{const k=(i+v)%4;if(k==0){sheet(g,x-5,10,H,.08);sheet(g,x+4,9,H,-.1);sheet(g,x-3,27,H,.05);cup(g,x+8,27,H,'#c96f4a')}if(k==1){note(g,x,10,H,'#3f6b5c',.12);sheet(g,x,27,H,-.06);note(g,x+9,28,H,'#d9a441',-.1)}if(k==2){books(g,x+6,9,H);sheet(g,x-6,10,H,.1);sheet(g,x-4,27,H,.03);cup(g,x+8,26,H,'#e8e2d4')}if(k==3){sheet(g,x-3,9,H,-.05);cup(g,x+8,9,H,'#4f7a8c');note(g,x-2,27,H,'#a8433a',.08)}});plant(g,v?41:121,18,H,.72);pens(g,v?121:41,18,H);lamp(g,81,18,H)};
const LONG3=v=>g=>{const W=172;table(g,W);const H=25,at=[29,86,143];at.forEach((x,i)=>{const k=(i+v)%3;if(k==0){sheet(g,x-5,10,H,.08);sheet(g,x+4,9,H,-.1);sheet(g,x-3,27,H,.05);cup(g,x+9,27,H,'#c96f4a')}if(k==1){note(g,x,10,H,'#3f6b5c',.12);sheet(g,x,27,H,-.06)}if(k==2){books(g,x+6,9,H);sheet(g,x-6,10,H,.1);sheet(g,x-4,27,H,.03)}});plant(g,v?57:115,18,H,.72);lamp(g,v?115:57,18,H)};
const bench=g=>{const f=walnut;for(const x of [3,92,181])box(g,3,20,9,x,12,0,f,.8);box(g,184,20,3,92,12,8,f,1);box(g,184,3,14,92,2,9,f,1.2);[['#8fa87f'],['#ded5bd'],['#d89a80'],['#8ea8bd']].forEach(([c],i)=>{const m=M({color:c,roughness:1});box(g,43,18,5,24+i*45.3,13,10.5,m,2.2);const b=box(g,43,4,12,24+i*45.3,5,13,m,2);b.rotation.x=-.1})};
const ITEMS={bench:[184,24,27,bench],t30:[172,36,46,LONG3(0)],t31:[172,36,46,LONG3(1)],long0:[168,36,46,LONG(0)],long1:[168,36,46,LONG(2)],
 side:[38,22,40,g=>{table2(g,38,22);sheet(g,14,11,23,.08);sheet(g,20,11,23.4,-.1);cup(g,31,8,23,'#c96f4a');note(g,31,15.5,23,'#3f6b5c',.2)}],
 cab:[34,16,46,g=>{box(g,34,16,34,17,8,0,oak,.8);for(const z of [2.5,13,23.5])for(const x of [9,25]){box(g,14.4,.8,9,x,16.2,z,M({map:wood('#c69a6a','#6b4523')}),.3);box(g,4,.8,.9,x,17,z+4,steel,.3)}books(g,9,8,34);plant(g,25,8,34,.8)}],
 shelf:[60,14,60,g=>{for(const x of [1,59])box(g,2,14,56,x,7,0,walnut,.4);for(const z of [2,19,36,54])box(g,60,14,1.8,30,7,z,walnut,.4);box(g,58,1,54,30,.6,1,M({color:'#5b3a24'}),.2);let c=['#a8433a','#3f6b5c','#e9e2d2','#3f5f7d','#d9a441','#5a4a68','#c9853f'];for(const z of [3.8,20.8,37.8]){let x=4;while(x<54){const w=1.8+rnd()*1.8,h=9.5+rnd()*4;if(rnd()<.13){x+=5;continue}box(g,w,9,h,x+w/2,8,z,M({color:c[rnd()*7|0]}),.25);x+=w+.15}}plant(g,12,7,55.8,.75);box(g,12,10,6,44,7,55.8,M({color:'#d8c6a4'}),.6)}]};
function table2(g,W,D){box(g,W,D,2.2,W/2,D/2,20.8,oak,.8);for(const x of [3,W-3])for(const y of [3,D-3])box(g,2,2,20.8,x,y,0,steel,.4)}
for(const [n,c] of Object.entries({gray:'#7d858f',green:'#5f8a6a',clay:'#c0714f',mustard:'#c99a3f',blue:'#5a7fa0'}))for(const b of [0,1])ITEMS[`chair-${n}-${b?'b':'f'}`]=[26,26,32,g=>chair(g,c,b)];
const bed=c=>g=>{const wd=walnut;box(g,42,3,30,21,1.5,0,wd,1);for(const x of [2,40])box(g,3.4,3.6,33,x,1.8,0,wd,1);box(g,42,2.6,13,21,72,0,wd,1);for(const x of [2,40])box(g,3.2,3.2,15,x,72,0,wd,1);box(g,40,68,6,21,37,3,wd,.8);box(g,37,66,6,21,37,8.6,M({color:'#f3f0ea',roughness:1}),2.4);const p=box(g,25,12,5,21,10,13.6,M({color:'#fbfaf7',roughness:1}),2.4);p.scale.y=.9;const bl=M({color:c,roughness:1});box(g,41.5,46,8.6,21,48,8.4,bl,3.2);box(g,42.5,9,3.4,21,26,14.6,M({color:c,roughness:1}),1.6)};
for(const [n,c] of Object.entries({green:'#93ab86',cream:'#e2d8bf',pink:'#dba48b',blue:'#8ea8bd'}))ITEMS['bed-'+n]=[42,74,36,bed(c)];
window.LIST=Object.keys(ITEMS);
const R=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true});R.shadowMap.enabled=true;R.shadowMap.type=T.PCFShadowMap;R.outputColorSpace=T.LinearSRGBColorSpace;R.toneMapping=T.NoToneMapping;
window.bake=(k,N=40)=>{const [W,D,H,f]=ITEMS[k],pad=16,sc=new T.Scene(),g=new T.Group();sd=k.length*31+7;f(g);g.traverse(o=>{if(o.isMesh)o.castShadow=o.receiveShadow=true});sc.add(g);
 const pw=(W+2*pad),y0=-pad*.85-H*.527,y1=(D+pad)*.85,ph=y1-y0,w=Math.round(pw*S),h=Math.round(ph*S);R.setSize(w,h,false);
 const cam=new T.OrthographicCamera(-pw/2,pw/2,ph/2,-ph/2,1,2000),e=Math.asin(.85),cy=(y0+y1)/2;  // 화면 가운데의 바닥점
 const c=new T.Vector3(W/2,0,cy/.85),dir=new T.Vector3(0,Math.sin(e),Math.cos(e));cam.position.copy(c).addScaledVector(dir,600);cam.up.set(0,1,0);cam.lookAt(c);
 const L=new T.DirectionalLight('#fff',1);L.castShadow=true;L.shadow.mapSize.set(1024,1024);const q=Math.max(W,D)*.8+30;Object.assign(L.shadow.camera,{left:-q,right:q,top:q,bottom:-q,near:1,far:900});L.shadow.bias=-.0006;L.shadow.normalBias=.35;sc.add(L,L.target);L.target.position.set(W/2,8,D/2);
 const fl=new T.Mesh(new T.PlaneGeometry(900,900),new T.MeshStandardMaterial({color:'#fff',roughness:1}));fl.rotation.x=-Math.PI/2;fl.receiveShadow=true;sc.add(fl);
 const gl=R.getContext(),buf=new Uint8Array(w*h*4),A=new Float32Array(w*h*3),B=new Float32Array(w*h*3);let wt=0;
 const go=(acc)=>{R.render(sc,cam);gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,buf);for(let i=0,j=0;i<buf.length;i+=4,j+=3){acc[j]+=buf[i];acc[j+1]+=buf[i+1];acc[j+2]+=buf[i+2]}};
 const lit=[];for(let i=0;i<N;i++){const u=(i+.5)/N,a=i*2.399963;if(i%5<2){const r=.34*Math.sqrt(u);lit.push([-.62+r*Math.cos(a),1.25,-.42+r*Math.sin(a),2.1,'#fff1dc'])}else{const y=.25+.75*u,r=Math.sqrt(1-y*y);lit.push([r*Math.cos(a),y,r*Math.sin(a)+.25,1.55,'#eef2fa'])}}
 for(const [x,y,z,I,c2] of lit){const v=new T.Vector3(x,y,z).normalize();L.position.copy(L.target.position).addScaledVector(v,300);L.color.set(c2);L.intensity=I;go(A)}
 // 물건만 있는 알파
 sc.remove(fl);R.setClearColor(0,0);const al=new Uint8Array(w*h*4);R.render(sc,cam);gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,al);
 const gm=v=>Math.round(255*Math.min(1,Math.pow(Math.max(0,v),1/2.2)));
 let ref=0;for(let x=0;x<w;x++)ref=Math.max(ref,A[x*3+1]);
 const mk=fn=>{const cv=document.createElement('canvas');cv.width=w;cv.height=h;const x=cv.getContext('2d'),d=x.createImageData(w,h);for(let y=0;y<h;y++)for(let i=0;i<w;i++){const s=(h-1-y)*w+i,t=(y*w+i)*4;fn(s,d.data,t)}x.putImageData(d,0,0);return cv.toDataURL()};
 const K=1/255/N*2.15;
 return{pad,w,h,S,H,obj:mk((s,d,t)=>{const a=al[s*4+3]/255;for(let c=0;c<3;c++)d[t+c]=gm(A[s*3+c]*K);d[t+3]=Math.round(a*255)}),sh:mk((s,d,t)=>{const r=A[s*3+1]/ref;d[t]=20;d[t+1]=16;d[t+2]=14;d[t+3]=Math.round(255*Math.max(0,Math.min(.62,(1-r)*.85)))})}};
window.ready=1;
