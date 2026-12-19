import {events,sky} from './wonju.mjs'
import fs from 'node:fs'
const rows=JSON.parse(fs.readFileSync('reference.json'))
const result=[]
for(const [date,vals] of Object.entries(rows)){
 let row=[date]
 for (const [y,x] of [[37.34,127.92],[37.35,127+55/60]]){
 const ev=events(date,y,x)
 const diff=ev.map((t,i)=>{const v=vals[i];if(v==='—')return t==null?null:99999
 const [h,m]=v.split(':').map(Number);return t==null?99999:Math.round(t-h*3600-m*60)})
 row.push(ev.map(x=>x==null?null:Math.round(x)),diff)
 }
 result.push(row)
}
fs.writeFileSync('checks.json',JSON.stringify(result))
for(let i of [2,4])console.log([0,1,2,3].map(k=>Math.max(...result.map(a=>Math.abs(a[i][k])))),result.filter(a=>a[i].some(x=>Math.abs(x)>120)))
for(let h of ['07:20','12:30','17:05','21:00'])console.log(h,sky(Date.parse('2026-12-20T'+h+':00+09:00')))
if(result.some(a=>[2,4].some(i=>a[i].some(v=>Math.abs(v)>120))))process.exitCode=1
