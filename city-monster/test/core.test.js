// 핵심 계산 시험: node city-monster/test/core.test.js
const fs=require('fs'),path=require('path'),assert=require('assert');
const src=fs.readFileSync(path.join(__dirname,'../index.html'),'utf8'),core=src.slice(src.indexOf('/*CORE*/'),src.indexOf('/*END CORE*/'));
const {makeClock,fill4,mergeRec,unitOf,monOf,actTough}=new Function(core+';return{makeClock,fill4,mergeRec,unitOf,monOf,actTough}')();
let T=1000;const c=makeClock(()=>T);T+=500;assert.equal(c.now(),1500);c.pause(true);T+=9000;assert.equal(c.now(),1500);c.pause(false);T+=10;assert.equal(c.now(),1510);
const f=fill4(['water','ice','fire']);assert.equal(f.length,4);assert.equal(new Set(f).size,4);
const a={1:{n:3,t:{easy:3}}},b={1:{n:2,t:{easy:1,mid:1}},2:{n:1}},m=mergeRec('dex',a,b);assert.equal(m[1].n,5);assert.deepEqual(m[1].t,{easy:4,mid:1});assert.equal(m[2].n,1);assert.equal(a[1].n,3);
assert.equal(mergeRec('max',{forest:3},{forest:1,castle:2}).forest,3);assert.equal(mergeRec('sum',{x:2},{x:3}).x,5);
assert.equal(unitOf(393,852),393);assert.equal(monOf(393),1);assert.ok(monOf(unitOf(1376,1000))<=1.6);
// 초당 50을 주는 아이도, 12를 주는 아이도 다음 막은 14초쯤
for(const d of[12,30,50]){const tough=actTough(d*10,10000,330,14);assert.ok(Math.abs(330*tough/d-14)<.01,d)}
assert.equal(actTough(0,1,330,14),.2);
const hitFlash=new Function(core+';return hitFlash')(),target={},other={};
assert.ok(hitFlash(target,'water',0)&&hitFlash(other,'fire',0));
for(const t of [140,280,420,560,700,840,980,1380])assert.ok(!hitFlash(target,'water',t));
assert.ok(hitFlash(target,'water',1781));
assert.ok(!hitFlash(other,'sword',399)&&hitFlash(other,'ice',400));
assert.ok(!hitFlash(other,'water',600)&&!hitFlash(other,'water',900)&&hitFlash(other,'water',1301));
console.log('핵심 계산 시험 통과');
// 실제 명단과 각 방·전장(보스 포함)을 읽는다.
const cut=(a,b)=>src.slice(src.indexOf(a),src.indexOf(b,src.indexOf(a)));
const {ALL,ROOMS,FIELDS}=new Function(cut('const MONS=','const ALL=')+cut('const ROOMS=','const ORDER=')+';return{ALL:[...MONS,...BOSSES],ROOMS,FIELDS}')();
const {REACTS,IMPACTS,EXITS,glide,kickStep,homeGain}=new Function(core+';return{REACTS,IMPACTS,EXITS,glide,kickStep,homeGain}')();
const ids=ALL.map(m=>m.id).sort((a,b)=>a-b);
assert.equal(ids.length,45);assert.deepStrictEqual(Object.keys(REACTS).map(Number),ids);
const hits=new Set(),falls=new Set();
for(const id of ids){
 const [hit,p,y,mat,end]=REACTS[id];hits.add(hit);falls.add(end);
 assert.ok(IMPACTS[hit]&&IMPACTS[hit].length===7&&IMPACTS[hit].every(Number.isFinite),id);
 assert.ok(p>=0&&y>=0&&mat&&EXITS[end]?.length===3,id);
 assert.ok(EXITS[end].every(f=>f.length===5&&f.every(Number.isFinite)),id)}
assert.ok(hits.size>=8&&falls.size>=12);
const places=[...Object.values(ROOMS),...Object.values(FIELDS).filter(f=>f.pool)];
assert.equal(Object.keys(ROOMS).length,5);assert.equal(places.length,12);
for(const f of places){
 const exits=[...f.pool,f.boss].map(id=>JSON.stringify(EXITS[REACTS[id][4]]));
 assert.equal(new Set(exits).size,exits.length,f.name+' 퇴장 중복')}
assert.equal(new Set(ALL.filter(m=>m.boss).map(m=>REACTS[m.id][4])).size,12);
// 프레임 경계를 넘긴 경우도 남은 거리만 이동한다.
const near=(x,y)=>assert.ok(Math.abs(x-y)<1e-8,x+' != '+y);
for(const fps of [30,60,120]){
 const k={t:0,T:.086,x:0,y:0,dx:-64,dy:-19.2};
 for(let i=1;i<=fps;i++){kickStep(k,1/fps);near(k.x,-64*glide(i/fps,k.T))}
 near(k.x,-64);near(k.y,-19.2)}
near(homeGain(0),1);assert.ok(homeGain(.3)<.35&&homeGain(.3)>.25);
// 실제 이동 함수에 가상의 시계와 좌표를 넣어 멈춤·연타·3D·감소 설정을 확인한다.
function motion(calm=false){
 return new Function('CALM',core+`
 const G={hitStop:90},UM=1,innerWidth=400,innerHeight=800,WP={x:0,z:0};
 const hdist=w=>Math.hypot(w.x,w.z),clamp=(x,l,h)=>Math.min(h,Math.max(l,x));
 `+cut('function kick(e,','function bodyPose(')+';return{kick,moveKick}')(calm)}
function run(fps,kind,lv=2,calm=false,id=13,again=false){
 const {kick,moveKick}=motion(calm),e={m:{id},ox:0,anc:{kind,z:100,w:{x:3,z:4}}};
 kick(e,lv,1,'soak',0);near(e.anc.z,100);near(e.anc.w.x,3);
 const out=[];
 for(let i=1;i<=fps;i++){
  if(e.kick)moveKick(e,1000*i/fps);
  if(i===fps/10&&again)kick(e,lv,1,'soak',100);
  if(i%(fps/10)===0)out.push(e.kx||0)}
 return [...out,e.anc.z,e.anc.w.x,e.anc.w.z]}
for(const kind of ['dir','w3','f3d'])for(const again of [false,true]){
 const base=run(60,kind,2,false,13,again);
 for(const fps of [30,120])run(fps,kind,2,false,13,again).forEach((v,i)=>near(v,base[i]))}
near(run(60,'f3d',1)[10],120);near(run(60,'w3',1)[11],3.3);near(run(60,'w3',1)[12],4.4);
near(run(60,'f3d',1,false,13,true)[10],140);
for(const lv of [1,2,3])assert.ok(run(60,'dir',lv)[1]>run(60,'dir',lv-1)[1]);
assert.ok(run(60,'dir',2,true)[1]<run(60,'dir')[1]*.4);
assert.ok(run(60,'dir',2,false,19)[1]<run(60,'dir')[1]*.25);
near(run(60,'dir',2,false,28)[1],0);
// 브라우저 없이 자세·재타격·얼음·퇴장 키프레임과 조각 수를 확인한다.
let pieces=0,delayed=0;
const stub=()=>{pieces++;return {style:{},animate(path,opt){if(opt.delay){delayed++;assert.equal(opt.fill,'both');assert.ok(opt.delay+opt.duration<=1160);assert.equal(path[0].opacity,0)}}}};
const body=new Function('put','rnd','gnow',core+cut('const ICUT=','function iceBreak(')+cut('function impactTime(','const REACT=')+
 ';const CALM=false,G={};return {feel,poseStep,fall,G}')(stub,(a,b)=>(a+b)/2,()=>1000);
for(const m of ALL){
 const classList={add(){},remove(){}},bw={classList,style:{},animate(frames,opt){
  assert.ok(frames.every(f=>!(/NaN|undefined/.test(f.transform))),m.name);
  assert.ok(frames.every(f=>f.opacity==null));assert.equal(opt.duration,m.boss?930:510);assert.equal(frames.length,4)}};
 const e={m,boss:m.boss,im:{style:{}},el:{classList},bw,size:150};
 const {G,feel,poseStep,fall}=body;G.stopT=G.hitStop=0;delete G.chipT;
 feel(e,2,1,1000,false);poseStep(e,1023);const old=e.pose.slice();
 poseStep(e,1079);assert.deepStrictEqual(e.pose,old);
 feel(e,3,-1,1080,false);assert.deepStrictEqual(e.pose,old);poseStep(e,2000);assert.equal(e.pose,null);
 feel(e,3,1,2100,true);poseStep(e,2124);assert.deepStrictEqual(e.pose.slice(3,5),[1,1]);
 pieces=delayed=0;fall(e);assert.ok(delayed>0&&pieces>delayed&&pieces+6<=(e.boss?40:16));
 const total=pieces;pieces=delayed=0;e.splash=true;fall(e);assert.ok(delayed>0&&pieces<total)}
// 재질음까지 더한 초기 게인, 겹침 제한, 음소거. 스피커 없이 Web Audio 호출만 기록한다.
const sound=new Function(core+`
 let time=1000,sndOn=true,hits=[],ac={},G={},calls=[];
 const performance={now:()=>time},rnd=()=>1,tone=(...a)=>calls.push(a[3]),noise=tone;
 const setTimeout=f=>f(),SFX={win:()=>calls.push('win')};
 `+cut('const MAT={','function beep(')+`
 return {calls,hitSnd,winSnd,MAT,BODY_SND,reset(){hits=[];calls.length=0},
 tick(n){time+=n},mute(){sndOn=false},count:()=>hits.length}`)();
assert.equal(new Set(ids.map(id=>REACTS[id][6])).size,8);
for(const m of ALL){
 assert.ok(sound.BODY_SND[REACTS[m.id][6]]);
 sound.reset();sound.winSnd(m);assert.ok(sound.calls[0]>0&&sound.calls[0]<.07);assert.equal(sound.calls[1],'win')}
for(const k of Object.keys(sound.MAT)){
 const gain=m=>{sound.reset();sound.hitSnd(k,true,m);return sound.calls.reduce((a,b)=>a+b,0)};
 assert.ok(gain(ALL[0])<=gain(null),k)}
sound.reset();const hit=()=>sound.hitSnd('water',false,ALL[0]);hit();sound.tick(39);hit();assert.equal(sound.count(),1);
sound.tick(1);hit();assert.equal(sound.count(),2);
for(let i=0;i<5;i++){sound.tick(40);hit()}assert.equal(sound.count(),6);
const before=sound.calls.length;sound.tick(20);hit();assert.ok(sound.calls.length>before);
sound.reset();sound.mute();hit();sound.winSnd(ALL[0]);assert.equal(sound.calls.length,0);
// 방 보스도 포함하고, 전장을 바꾸면 이전 이미지 참조를 남기지 않는다.
class FakeImage{decode(){this.decoded=true;return Promise.reject(new Error('decode'))}}
const warm=new Function('ROOMS','FIELDS','byId','Image',cut('const INK=','const MELEE=')+cut('const FACES=','const ROOMS=')+
 cut('let fieldFaces=','async function play(')+';return (f,r)=>{warmFaces(f,r);return fieldFaces}')(ROOMS,FIELDS,id=>ALL.find(m=>m.id===id),FakeImage);
const INKM=Object.keys(new Function(cut('const INK=','const panoUrl=')+';return INK.mon')()).map(Number);
let previous=[];
for(const [field,room] of [...Object.keys(ROOMS).map(r=>['home',r]),...Object.keys(FIELDS).filter(f=>f!=='home').map(f=>[f])]){
 const list=warm(field,room),zone=room?ROOMS[room]:FIELDS[field];
 assert.ok(list.every(im=>im.decoded&&!previous.includes(im)));
 const want=[...zone.pool,zone.boss].flatMap(id=>{
  const m=ALL.find(o=>o.id===id),base=(INKM.includes(m.id)?'ink/':'')+(m.boss?'b'+(id-100):'m'+String(id).padStart(2,'0'));
  return (m.faces?['hurt','dead']:['hurt']).map(f=>'img/'+base+'_'+f+'.webp')});
 assert.deepStrictEqual(list.map(im=>im.src),want);previous=list}
console.log('피격 시험 통과',ids.length+'마리',places.length+'곳','30/60/120fps');
