// 실제 화면: a 첫 화면, b 세 번째 치기, c 모아치기 3단, d 내려찍기, e 필살기
const [,,out,part]=process.argv;const play=require('./play.js');
play({width:440,height:956},async({p,step})=>{const st=`const g=__g;for(const q of document.querySelectorAll('#title,#menu'))q.hidden=true;g.begin('woong');g.G.pre=0;g.G.zone=9;g.G.lo=-999;g.me.pos.z=-14;for(let i=0;i<40;i++)g.step(1/60);g.me.yaw=g.me.tyaw=2.7;`;
 const T={a:[`__g.title('woong')`,[.5,.6,.65,.72,.85,1.1,1.6,2.6]],
 b:[st+`g.inp.atkT=g.G.t;g.me.n=1;g.me.st='atk';g.me.did=1;g.me.sT=.001;g.me.len=1;g.me.hitAt=0;`,[.15,.2,.24,.3,.4,.6,1,1.5]],
 c:[st+`g.me.st='chg';g.me.ct=1;g.me.lv=3;g.me.pfT=0;g.inp.atk=false;`,[.05,.1,.15,.2,.3,.45,.8,1.4]],
 d:[st+`g.G.ex=0;const d=0;g.skill(0);g.me.sl[0].i=2;`,[.3,.42,.48,.52,.58,.7,.9,1.3]],
 e:[st+`g.G.ult=1;g.skill(2);`,[1.1,1.3,1.4,1.5,1.7,2,2.4,3]]}[part];
 if(part=='d')await p.evaluate(st+`g.me.sl[0].i=2;g.me.sl[0].win=9;g.skill(0)`);else await p.evaluate(T[0]);let t=0,i=0;
 for(const q of T[1]){const r=await p.evaluate(n=>{for(let i=0;i<n;i++)__g.step(1/60);__g.render();const m=__g.me||__g.heroes.woong;return[m.cur,m.st,__g.rn.info.render.calls]},Math.round((q-t)*60));t=q;await p.screenshot({path:`${out}/${part}-${i++}.jpg`,type:'jpeg',quality:86});console.log(part,q,r.join(' '))}})
