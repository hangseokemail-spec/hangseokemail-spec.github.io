// 8번 스테이지 장치 시험과 사진: node dev/s8.js 나갈폴더 [장면,장면…]
// 장치를 일부러 써 보고 결과를 글로 적는다. 사진은 440×956
const run=require('./play'),fs=require('fs');process.env.ST=8;const out=process.argv[2]||'/tmp/s8',only=(process.argv[3]||'').split(',').filter(Boolean);fs.mkdirSync(out,{recursive:true});
run({width:440,height:956},async({p,step,snap})=>{await p.click(`[data-k=${process.env.HERO||'gaon'}]`);await p.click('#go');const ev=(f,a)=>p.evaluate(f,a),ok=(n,v,x='')=>console.log(v?'됨':'안됨',n,x);
 await ev(()=>{const g=__g;window.at=u=>{g.me.pos.z=-u;g.me.pos.x=g.cx(-u);const i=g.ST.zones.findIndex(z=>u<z.b);g.G.zone=(i<0?4:i)-1};window.god=1;const s=g.step;window.stp=n=>{for(let i=0;i<n;i++){if(god){g.me.hurtT=.5}s(1/60)}}});
 const st=n=>ev(n=>stp(n),Math.round(n*60)),sc={
 async z0(){await ev(()=>at(18));await st(4.6);await snap(out+'/z0.jpg')},
 async bob(){await ev(()=>{at(30.5);__g.G.zone=0;__g.G.phase='walk'});await st(1);await snap(out+'/bob.jpg')},
 async z1(){await ev(()=>at(50));await st(5);await snap(out+'/z1.jpg');const r=await ev(()=>{const g=__g,d=g.ST.D[1];const q=g.X.foes.filter(f=>f.on);q.forEach((f,i)=>{f.pos.set(d.c.x+Math.sin(i)*2.5,0,d.c.z+Math.cos(i)*2.5);f.hp=200});d.cd=0;const h=q.map(f=>f.hp);d.keys[0].o.strike(g.me.pos);stp(12);return{n:q.length,w:d.w,hurt:q.filter((f,i)=>f.hp<h[i]).length}});await snap(out+'/z1flip.jpg');await st(1);ok('태엽을 치면 거꾸로 돌고 위의 적이 날아감',r.hurt==r.n&&r.n>0,JSON.stringify(r))},
 async gate(){await ev(()=>{at(64);__g.G.zone=1;__g.G.phase='walk'});await st(2.1);await snap(out+'/gate.jpg');const r=await ev(()=>{const g=__g,q=g.ST.gt[0];for(let i=0;i<300&&q.k<.9;i++)stp(1);const shut=q.k;g.me.pos.z=-(q.u-1.2);for(let i=0;i<20;i++){g.me.pos.z-=.1;stp(1)}const u=-g.me.pos.z;const o=g.X.props.find(o=>o.p&&Math.abs(o.p.z+q.u)<.01);o.strike();stp(30);return{shut,u,open:q.k}});ok('톱니 문이 막고, 치면 열림',r.shut>.8&&r.u<67&&r.open<.2,JSON.stringify(r))},
 async bridge(){await ev(()=>{at(107.5);__g.G.zone=2;__g.G.phase='walk'});await st(2.6);await snap(out+'/bridge.jpg');const r=await ev(()=>{const g=__g;at(110);for(let i=0;i<60;i++){g.me.pos.z-=.1;stp(1)}const u=-g.me.pos.z;g.ST.call();stp(60);return{u,a:Math.abs(Math.sin(g.ST.br.rotation.y))}});ok('다리가 돌아와 이어짐',r.a<.05,JSON.stringify(r));await snap(out+'/bridge2.jpg')},
 async z2(){await ev(()=>at(97));await st(3.9);await snap(out+'/z2.jpg')},
 async z3(){await ev(()=>at(131));await st(3.6);await snap(out+'/z3.jpg')},
 async mobs(){for(const k of['cmouse','ctop','cbell','cmoth']){const r=await ev(k=>{const g=__g;for(const f of g.X.foes)f.remove?.();g.X.foes.length=0;return k},k)}},
 async boss(){const at=async k=>{await ev(k=>{const b=__g.X.boss;b.calmDown();b.st='walk';b.t=9;b.fn=null;b.fresh=k;b.t=0},k)};await ev(()=>{__g.me.pos.z=-(__g.ST.door+4);__g.bossIn()});await st(3.5);
  for(const[k,t]of[['spin',3.4],['roll',2.2],['stomp',1],['steam',1.35],['shots',1.6],['rain',1.9],['cogs',2.2]]){if(only.length>1&&!only.includes(k))continue;await ev(()=>{const g=__g;g.me.pos.set(1.5,0,g.X.boss.pos.z+5)});await at(k);await st(t);await snap(`${out}/b_${k}.jpg`);
   if(k=='spin'){const r=await ev(()=>{const g=__g,d=g.ST.D.at(-1),k=d.keys[0];g.me.pos.set(k.p.x*1.1,0,k.p.z+1.4);k.o.strike(g.me.pos);stp(40);return{st:g.X.boss.st,ov:g.X.boss.ov}});await snap(out+'/b_tip.jpg');ok('태엽을 치면 째깍이 뒤집힘',r.st=='down'&&r.ov>.7,JSON.stringify(r));await st(3.5)}else await st(3)}}};
 for(const k in sc)if(!only.length||only.includes(k))try{await sc[k]()}catch(e){console.log('탈',k,e.message.split('\n')[0])}});
