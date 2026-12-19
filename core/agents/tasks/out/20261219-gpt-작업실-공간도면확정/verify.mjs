// node verify.mjs · 작업실 정적 도면 연결성 검사 (외부 패키지 없음)
import fs from 'node:fs'
import assert from 'node:assert/strict'
const m=JSON.parse(fs.readFileSync(new URL('./workroom-house.json',import.meta.url)))
const C=m.cell, W=m.size[0]/C,H=m.size[1]/C, N=W*H,r=m.clearance/C
const key=([x,y])=>Math.floor(y/C)*W+Math.floor(x/C)
const fill=(a,[x,y,X,Y],v)=>{for(let j=Math.floor(y/C);j<Math.ceil(Y/C);j++)a.fill(v,j*W+Math.floor(x/C),j*W+Math.ceil(X/C))}
const masks={}
function grid(skip=''){
 const raw=new Uint8Array(N),g=new Uint8Array(N)
 for(const [id,...box] of m.floor)fill(raw,box,1)
 for(const [id,...box] of m.block)if(id!==skip)fill(raw,box,0)
 for(let y=r;y<H-r;y++)for(let x=r;x<W-r;x++){
  let i=y*W+x
  if(!raw[i])continue
  g[i]=1
  scan:for(let j=-r;j<=r;j++)for(let k=-r;k<=r;k++)if(!raw[i+j*W+k]){g[i]=0;break scan}
 }
 return g
}
const g=grid()
function flood(a,from){
 const seen=new Uint8Array(N),q=[key(from)]
 assert(a[q[0]],'시작점 '+from)
 seen[q[0]]=1
 for(let n=0;n<q.length;n++)for(const d of [-1,1,-W,W]){const i=q[n]+d;if(a[i]&&!seen[i]){seen[i]=1;q.push(i)}}
 return seen
}
const all=flood(g,m.doors.gate.inside)
let errs=0
function check(t,...s){if(!t){console.log(...s);errs++}}
function line(a,p,q,id){
 const dx=q[0]-p[0],dy=q[1]-p[1],n=Math.max(1,Math.abs(dx),Math.abs(dy))
 check(!dx||!dy,'직교 선분 필요',id)
 for(let i=0;i<=n;i++){const v=[p[0]+dx*i/n,p[1]+dy*i/n];if(!a[key(v)]){check(false,'경로 막힘',id,v);return}}
}
for(const [k,d] of Object.entries(m.doors)){
 line(all,d.inside,d.outside,k)
 const a=g.slice();fill(a,d.rect,0)
 check(!flood(a,d.inside)[key(d.outside)],'우회 누수',k)
}
for(const s of m.seats){
 check(all[key(s.approach)],'접근 불가',s.id,s.approach)
 if(s.face!=='S'){check(!g[key(s.foot)],'의자 개방 오류',s.id);line(grid(s.id),s.approach,s.foot,s.id)}
}
for(const [id,path] of Object.entries(m.routes))for(let i=1;i<path.length;i++)line(all,path[i-1],path[i],id)
for(const v of m.pickup)check(all[key(v)],'인계점',v)
for(const [i,s] of m.seats.entries())for(const t of m.seats.slice(i+1))check(Math.hypot(s.foot[0]-t.foot[0],s.foot[1]-t.foot[1])>=24,'자리 간격',s.id,t.id)
const a=g.slice()
for(const s of m.seats.filter(s=>s.face==='S')){const [x,y]=s.foot;fill(a,[x-14,y-14,x+14,y+14],0)}
const f=flood(a,m.doors.gate.inside)
for(const s of m.seats.filter(s=>s.face!=='S'))check(f[key(s.approach)],'입석 점유 중 막힘',s.id)
for(const [id,d] of Object.entries(m.doors))check(f[key(d.inside)]&&f[key(d.outside)],'입석 점유 중 문 막힘',id)
const count=m.seats.length
console.log({errors:errs,rooms:Object.keys(m.rooms).length,seats:count,sitting:m.seats.filter(s=>s.face!=='S').length,windows:m.windows.length,doors:Object.keys(m.doors).length,connected:all.reduce((s,i)=>s+i),free:g.reduce((s,i)=>s+i),directedPairs:errs?null:count*(count-1)})
if(errs)process.exitCode=1
for (const v of m.pickup)check(f[key(v)],'입석 점유 중 인계 막힘',v)
for(const [k,d] of Object.entries(m.doors)){
 const a=g.slice();fill(a,d.rect,0)
 for(const [n,h] of Object.entries(m.doors))if(n!==k && !(k==='D3'&&n==='post'))check(flood(a,h.inside)[key(h.outside)],'다른 문 영향',n)
}
if(errs)process.exitCode=1
if(process.argv.includes('--map'))fs.writeFileSync('free.bin',all)
