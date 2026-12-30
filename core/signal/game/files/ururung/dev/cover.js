// cover.js <이름> <초점 영웅>: 싸우는 동안 보스 몸이 영웅을 얼마나 가리는지(보이는 픽셀 몫)
const run=require('./play'),name=process.argv[2];run({width:956,height:440},async({p,step})=>{await p.click('[data-k=gaon]');await p.click('#go');await p.evaluate(()=>{const g=__g;g.me.pos.z=-(g.ST.door+4);g.bossIn()});await step(4.6);
const out=[];for(let i=0;i<34;i++)out.push(await p.evaluate(()=>{const g=__g,X=g.X;for(let k=0;k<50;k++){X.me.hp=5;X.me.inv=9;const b=X.boss,dx=b.pos.x-X.me.pos.x,dz=b.pos.z-X.me.pos.z,l=Math.hypot(dx,dz);g.inp.x=l>2?dx/l:0;g.inp.y=l>2?dz/l:0;g.inp.atk=k%8<3;if(k%8==0)g.inp.atkT=g.G.t;g.step(1/60)}
 const gl=g.rn.getContext(),W=gl.drawingBufferWidth,H=gl.drawingBufferHeight,shot=()=>{g.render();const a=new Uint8Array(W*H*4);gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,a);return a};
 const top=o=>{while(o.parent&&o.parent!==g.scene)o=o.parent;return o},hr=top(X.me.body),bs=new Set([top(X.boss.body)]);for(const c of X.boss.cr)if(c.on)bs.add(top(c.m));for(const k in X.boss){const v=X.boss[k];for(const o of Array.isArray(v)?v:[v]){const q=o&&(o.isObject3D?o:o.body||o.m||o.mesh);if(q&&q.isObject3D){const t=top(q);if(t.parent===g.scene&&t!==hr)bs.add(t)}}}
 const df=(a,b)=>{let n=0;for(let i=0;i<a.length;i+=4)if(Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2])>24)n++;return n};
 const vis=f=>{const s=[...bs].map(o=>o.visible);if(!f)bs.forEach(o=>o.visible=false);const a=shot();hr.visible=false;const b=shot();hr.visible=true;[...bs].forEach((o,i)=>o.visible=s[i]);return df(a,b)};
 return[vis(1),vis(0)]}));
const r=out.filter(e=>e[1]>50).map(e=>Math.min(1,e[0]/e[1])).sort((a,b)=>a-b);console.log(name,'ST',process.env.ST,'잰 장면',r.length,'30% 미만',r.filter(v=>v<.3).length,'60% 미만',r.filter(v=>v<.6).length,'가장 적게',r[0]?.toFixed(2),'가운데',r[r.length>>1]?.toFixed(2))})
