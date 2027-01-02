import {load} from './joy.js';
import {Actor,Painter} from '/home/user/hangseokemail-spec.github.io/workroom/motion/actor.js';
import {Doer,ACT,mindOf} from '/home/user/hangseokemail-spec.github.io/workroom/motion/mind.js';
import {glbBody} from '/home/user/hangseokemail-spec.github.io/workroom/motion/glb.js';
window.go=async()=>{const c=await load('cat.glb'),B=await glbBody('cat.glb',{name:'claude_a',mat:()=>c.m.material}),x=document.getElementById('c').getContext('2d'),P=new Painter(400);
 const L=[['stand'],['stand',{yaw:.7}],['think'],['write'],['stand',{walk:1,yaw:.7}],['stand',{walk:1,yaw:2.4}],['stand',{sit:1}],['sip',{sit:1}],['stand',{sit:1,yaw:1.2}],['sleep',{sit:1}],['lie',{t:3}],['lie',{t:3,cut:1}]];
 L.forEach(([n,o={}],i)=>{const A=new Actor(B,mindOf('claude_a'));A.yaw=o.yaw||0;A.flat=1;const D=new Doer(A);D.set(n,null);for(let s=0;s<(o.t||1.6);s+=1/60){if(o.walk){A.vx=33*Math.sin(A.yaw)*1.2;A.vy=33*Math.cos(A.yaw)*1.2}D.tick(1/60,{sit:!!o.sit,walk:!!o.walk});A.step(1/60)}
  x.drawImage(P.draw(A),i%6*340-30,(i/6|0)*400);x.font='20px sans-serif';x.fillText(n+JSON.stringify(o),i%6*340+60,(i/6|0)*400+390)})
 // 속도: 여럿
 const N=12,Z=[...Array(N)].map(()=>new Actor(B,mindOf('claude_a')));const Q=new Painter(136);const t0=performance.now();for(let f=0;f<20;f++)for(const A of Z){A.step(1/30);Q.draw(A)}return ((performance.now()-t0)/20).toFixed(1)+'ms/12'}
