const fs=require('fs');const src=fs.readFileSync(process.argv[2],'utf8');
const grab=n=>{const i=src.indexOf('function '+n+'(');let d=0,j=src.indexOf('{',i);for(let k=j;;k++){if(src[k]=='{')d++;if(src[k]=='}'){d--;if(!d)return src.slice(i,k+1);}}};
const cst=src.split('\n').filter(l=>/^const (MLR|MB) =/.test(l)).join('\n').replace(/^const /gm,'globalThis.');eval(cst);
eval(grab('sunAt')+';'+grab('moonAt')+';globalThis.sunAt=sunAt;globalThis.moonAt=moonAt;');
const ref=JSON.parse(fs.readFileSync('ref.json'));const TH=-0.833;
const out=[];let worst={sun:0,moon:0};
for(const day in ref){const t0=Date.parse(day+'T00:00:00+09:00');const r={};
 for(const [nm,f] of [['sun',sunAt],['moon',moonAt]]){let p=f(new Date(t0)).el;
  for(let s=10;s<=86400;s+=10){const e=f(new Date(t0+s*1000)).el;
   if(p<TH&&e>=TH&&!r[nm+'rise'])r[nm+'rise']=t0+s*1000; if(p>=TH&&e<TH&&!r[nm+'set'])r[nm+'set']=t0+s*1000;p=e;}}
 const row=[day];for(const k of ['sunrise','sunset','moonrise','moonset']){const a=r[k],b=ref[day][k]?Date.parse(ref[day][k]):null;
  const hm=t=>t?new Date(t+9*3600e3).toISOString().slice(11,16):'--:--';
  const dm=a&&b?(a-b)/60000:null; if(dm!=null){const nm=k.startsWith('sun')?'sun':'moon';worst[nm]=Math.max(worst[nm],Math.abs(dm));}
  row.push(`${k} 기준 ${hm(b)} 우리 ${hm(a)} ${dm==null?'':(dm>=0?'+':'')+dm.toFixed(1)+'분'}`);}
 out.push(row.join(' | '));}
console.log(out.join('\n'));console.log('최대 차이(분)',JSON.stringify(worst));
