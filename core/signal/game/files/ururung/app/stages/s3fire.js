// 3번 스테이지의 불: 불똥이는 맞는 순간 폭탄이 되어 날아가 터진다. 터진 불에 다른 불똥이가 맞으면 잇따라 터진다
import * as THREE from 'three';
import {G,X,V,rnd,dirTo,fwd,angd} from '../state.js';import {S} from '../sound.js';import {ST,lim} from '../level.js';import {num,hurt,boom} from '../combat.js';import {aiming} from '../mobs.js';import {blast} from '../brains.js';
export const flame=(c,w=1)=>{X.fx.pillar(c,.55*w,3.2,'#ff7a2a',.42);X.fx.ring(c,1.5*w,'#ffd07a',.28);for(let i=0;i<5;i++)X.fx.p(c.x+rnd(-.6,.6)*w,.2,c.z+rnd(-.6,.6)*w,rnd(-1,1),rnd(3,7),rnd(-1,1),.5,.5,i%2?'#ffd84d':'#ff6a2a',-2)};
let chain=0,chT=-9;export const fireReset=()=>{chain=0;chT=-9};
const near=(m,a)=>{let b=null,s=9;for(const f of X.foes)if(f.on&&f!==m&&!f.bomb){const d=f.pos.distanceTo(m.pos),q=Math.abs(angd(dirTo(m.pos,f.pos),a));if(d<8.5&&d>1&&q<1&&d*.16+q<s){s=d*.16+q;b=f}}return b};
function pow(m){const c=m.pos.clone();m.bomb=0;m.gone_=1;chain=G.t-chT<.9?chain+1:1;chT=G.t;m.free();X.fx.ball(V(c.x,.8,c.z),2.7,'#ffb04a',.3);X.fx.star(V(c.x,1,c.z),4.4,'#fff1c0',.2);X.fx.burst(V(c.x,.8,c.z),22,['#ffd84d','#ff6a2a','#fff'],{sp:12,size:.45});X.fx.crack(c,2.4,'#ff8a3a',1);
 const b=X.boss;blast(c,3,28,{color:'#ffd84d',up:7,kb:4.5});if(chain>=2)num(V(c.x,2.6,c.z),chain>=5?'와장창 펑펑!':chain>=3?'펑! 펑! 펑!':'펑! 펑!','#ffd84d',1.25+Math.min(.6,chain*.1));if(b?.on&&b.gulp&&b.pos.distanceTo(c)<b.r+3.2)b.eat()}
export const kick=(m,yaw)=>{if(m.bomb||m.gone_)return;m.unwarn();const b=X.boss,f=b?.on&&b.gulp?b:near(m,yaw),a=f?dirTo(m.pos,f.pos):yaw,d=f?Math.max(1.5,m.pos.distanceTo(f.pos)-f.r*.6):5;m.bomb=Math.min(.75,Math.max(.22,Math.min(d,f===b&&b?12:7)/15));m.bdir=a;m.st='bomb';m.vy=4;m.y=Math.max(m.y,.1);m.sqv+=9;G.reflect++;S.whoosh();S.jar();X.fx.star(V(m.pos.x,.8,m.pos.z),2.2,'#ffd84d',.16)};
const hopTo=(m,a,d)=>{const q=Math.min(5.4,d*2);m.vy=5;m.v.set(Math.sin(a)*q,0,Math.cos(a)*q);m.sqv+=4;m.t=rnd(.35,.8)};
export const EMBER={m:'ember',hp:18,tint:'#ffffff',cr:[.2,.2,.7,-.1],take(m,d,yaw){kick(m,yaw);return false},
 think(m,dt,d,a){if(m.st=='go'){m.yaw=a;if(m.t<=0){if(d<2.5&&aiming()<Math.min(4,ST.cap||4)){m.st='aim';m.t=1.35;m.w=X.fx.warn('circle',m.pos.clone(),0,2.4,0,1.35)}else hopTo(m,a,d)}}
  else if(m.st=='aim'){m.sq=.16*Math.sin(m.t*m.t*-14);for(const q of m.mts)q.color.setScalar(1+Math.max(0,Math.sin(m.t*m.t*-14))*.8);if(m.t<=0){m.w=null;m.st='go';m.t=2.4;m.sqv-=12;boom(m.pos.clone(),2.1,.5);flame(m.pos.clone());for(const q of m.mts)q.color.setScalar(1);if(d<2.5)hurt(m.pos)}}},
 tick(m,dt){if(Math.random()<.25&&m.on)X.fx.p(m.pos.x+rnd(-.2,.2),m.y+m.sz*.9,m.pos.z,0,rnd(1,2),0,.4,.3,'#ffb04a',-1);if(!m.bomb||!m.on)return;m.bomb-=dt;m.v.copy(fwd(m.bdir,15));X.fx.p(m.pos.x,m.y+.5,m.pos.z,0,1,0,.35,.7,Math.random()<.5?'#ffd84d':'#ff6a2a',0);if(m.bomb<=0||lim(m.pos,m.r))pow(m)}};
// 우르르 달려오는 불똥이. 닿으면 터지고, 앞줄 하나를 치면 뒤가 잇따라 터진다
export const RUSH={...EMBER,hp:9,think(m,dt,d){m.yaw=0;m.v.set(Math.sin(G.t*6+m.ph)*1.6,0,m.spd||8);if(m.y<=0){m.vy=3.4;m.sqv+=3}if(d<1.05){hurt(m.pos);pow(m)}},tick(m,dt){if(m.on&&!m.bomb&&m.y>0)m.v.z=m.spd||8;EMBER.tick(m,dt);if(m.on&&m.pos.z>X.me.pos.z+8){m.on=false;m.remove()}}};
