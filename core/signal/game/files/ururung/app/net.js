// 아이디와 순위. 서버가 있는 주소에서만 로그인하고, 없는 곳에서는 이 기기에만 기록을 남긴다
import {blank,apply} from './xp.js';
// run.score 는 난이도를 곱한 순위 점수, run.raw 는 곱하기 전 점수. 서버에는 곱하기 전 것을 보내고 서버가 곱한다
const LS={get(k,d){try{return JSON.parse(localStorage['ururung_'+k]??'null')??d}catch{return d}},set(k,v){try{localStorage['ururung_'+k]=JSON.stringify(v)}catch{}}};
export {LS};
export const Net={on:false,cur:null,users:[]};
async function call(path,body){const c=new AbortController,t=setTimeout(()=>c.abort(),8000);try{const r=await fetch('api/'+path,body?{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body),signal:c.signal}:{signal:c.signal,cache:'no-store'});const j=await r.json();if(!j.ok)throw Object.assign(new Error(j.msg||'다시 해 주세요'),{told:1});return j}catch(e){throw e.told?e:new Error('인터넷이 잠깐 끊겼어요. 다시 눌러 주세요')}finally{clearTimeout(t)}}
// 서버가 셈한 레벨과 기록, 고른 갈래를 이 기기에도 담아 둔다. 아직 못 보낸 갈래는 이 기기 것이 먼저다
const took=j=>{Net.users=j.users;Net.cur=j.users.find(u=>u.uid===j.cur)||null;if(Net.cur&&j.grow){LS.set('srv'+j.cur,j.grow);if(LS.get('pdirty',0)===j.cur)Net.pick(LS.get('pick'+j.cur,{}));else LS.set('pick'+j.cur,j.pick||{})}return j};
Net.pick=async p=>{const u=Net.cur?.uid;if(!Net.on||!u)return;try{const j=await call('pick',{uid:u,pick:p});if((!j.pick||Object.keys(p).every(h=>JSON.stringify(p[h].eq)==JSON.stringify(j.pick[h]?.eq)))&&JSON.stringify(LS.get('pick'+u,{}))==JSON.stringify(p))LS.set('pdirty',0)}catch{}};
export async function boot(){if(!document.querySelector('link[rel=manifest]'))return false;try{const j=await call('me');if(j.ururung!==1)return false;Net.on=true;took(j);send();return true}catch{return false}}
export const join=async(id,pw)=>{took(await call('join',{id,pw}));await send()},login=async(id,pw)=>{took(await call('login',{id,pw}));await send()},swap=async uid=>took(await call('switch',{uid})),leave=async uid=>took(await call('out',{uid}));
// 한 판의 기록. 서버에 닿을 때까지 이 기기에 줄 세워 둔다. 레벨은 grow.js 가 이 기록에서 센다
export function record(run){const u=Net.cur?.uid||0;if(!u){const s=LS.get('grow0',null)||blank();apply(s,run);LS.set('grow0',s)}
 if(run.grade!='Q'){const L=LS.get('runs',{}),l=(L[run.hero]||[]).filter(r=>(r.stage||1)!=run.stage),m=(L[run.hero]||[]).filter(r=>(r.stage||1)==run.stage);m.push(run);m.sort((a,b)=>b.score-a.score);L[run.hero]=[...l,...m.slice(0,10)];LS.set('runs',L)}
 const w=LS.get('wait',[]);w.push({...run,uid:u});LS.set('wait',w.slice(-60));return send()}
let going=null;export function send(){if(!Net.on||!Net.cur)return Promise.resolve(false);if(going)return going;going=(async()=>{try{const u=Net.cur.uid,w=LS.get('wait',[]).filter(r=>!r.uid||r.uid===u);if(!w.length)return true;const j=await call('save',{uid:u,plays:w.map(r=>({...r,score:r.raw??r.score}))});const t=new Set(j.took),no=new Set(w.map(r=>r.k));LS.set('wait',LS.get('wait',[]).filter(r=>!t.has(r.k)&&!no.has(r.k)));if(j.grow)LS.set('srv'+u,j.grow);if(LS.get('pdirty',0)===u)Net.pick(LS.get('pick'+u,{}));return true}catch{return false}})();const me=going;me.then(()=>{going=null});return me}
export async function rank(hero,by,span,stage){if(Net.on&&Net.cur)return call(`rank?h=${hero}&by=${by}&w=${span}&s=${stage}`);const R=LS.get('runs',{});
 if(by=='sum')return{local:1,list:[]};
 const l=(R[hero]||[]).filter(r=>(r.stage||1)==stage&&(by!='time'||r.df!==0)).sort((a,b)=>by=='time'?a.time-b.time:b.score-a.score);return{local:1,list:l.map((r,i)=>({no:i+1,name:new Date(r.ts).toLocaleDateString('ko-KR',{month:'long',day:'numeric'}),score:r.score,time:r.time,grade:r.grade,df:r.df??1}))}}
