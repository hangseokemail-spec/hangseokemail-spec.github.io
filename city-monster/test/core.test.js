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
console.log('핵심 계산 시험 통과');
