/* 자산관리사 다섯 화면: 오늘 · 계좌 · 추천 · 목표 · 성적(12/25 석스님이 시안을 보고 정하심). 자료는 data.js의 collect()가 만든 D에서만 읽는다.
   종목 이름, 금액, 가족 이야기를 이 파일에 적지 않는다(공개 저장소). 사라는 안내를 낼지는 pb.js의 orderOf가 정하고 여기서는 따르기만 한다.
   그림자 뿌리 안에 그리므로 $·클릭은 모두 root에서 찾는다. 줄 중간 // 주석 금지 */
import * as Calc from './calc.js?v=2';
import { Round } from './round.js?v=4';
import { tableOf, mdOf } from './data.js?v=8';
import { usd, md as mdD, KIND } from './cos.js?v=3';

/** root = 그림자 뿌리(안에 #main, dialog#src). env = {go, order, reason, orderOf, say, now} */
export function screen(root,env){
let D,by,PXS,top,G,R0,B0,pl,gs,need0,noAdd;
/* 이름과 괄호, 숫자와 토씨, 달과 날이 줄바꿈으로 갈라지지 않게 묶는다 */
const J='\u2060',tie=s=>s.replace(/(\S)\(/g,'$1'+J+'(').replace(/\(([^()]{1,16})\)/g,(m,x)=>'('+x.replace(/ /g,'\u00a0')+')').replace(/([)%0-9배p])(?=[가-힣(])/g,'$1'+J).replace(/([만억]) 원/g,'$1\u00a0원').replace(/(\d월) (\d)/g,'$1\u00a0$2').replace(/([−+]) ?(?=\d)/g,'$1'+J);
const deep=(o,k)=>typeof o==='string'?(/^(id|t|fam|who|when|name|nm|full|from)$/.test(k)&&!/ /.test(o)?o:tie(o)):Array.isArray(o)?o.map(v=>deep(v,k)):o&&typeof o==='object'?Object.fromEntries(Object.entries(o).map(([k,v])=>[k,deep(v,k)])):o;
const $=(q,r=root)=>r.querySelector(q),$$=(q,r=root)=>[...r.querySelectorAll(q)];
const won=v=>{const e=Math.floor(v/1e8),m=Math.round(v%1e8/1e4);return [e?e+'억':'',m||!e?m.toLocaleString()+'만':''].filter(Boolean).join(' ')+'\u00a0원'},pc=v=>(v<0?'−':'+')+Math.abs(v).toFixed(1)+'%',n1=v=>+v.toFixed(1);
let hid=!!env.hidden();
/* 금액 가리기: 원 단위 금액과 주식 수만 가린다. 비율, 주가(달러), 목표 금액(.keep)은 남긴다 */
const S0='[\\s\u2060\u00a0]*',MON=new RegExp(`(\\d[\\d,.]*${S0}억(?!${S0}(?:달러|주|명|개))(?:${S0}[\\d,]+${S0}만)?|\\d[\\d,]*${S0}만(?:(?=${S0}원)|(?![가-힣])))(${S0}원)?|\\d{2,}(?=${S0}주(?:${S0}(?:가운데|약|를|팔)))`,'g');
/* 숫자의 %와 닫는 괄호가 뒤따르는 조사와 떨어져 줄이 바뀌지 않게 붙인다 */
const glue=r=>{if(!r)return;const w=document.createTreeWalker(r,4);let n;while(n=w.nextNode())if(/[%)](?=[가-힣])/.test(n.data))n.data=n.data.replace(/([%)])(?=[가-힣])/g,'$1\u2060')};
const veil=r=>{glue(r);if(!hid||!r)return;const w=document.createTreeWalker(r,4);let n;while(n=w.nextNode())if(!n.parentElement.closest('.keep'))n.data=n.data.replace(MON,(m,x,y)=>'•••'+(x?' 원':''));r.querySelectorAll('svg[aria-label]').forEach(e=>e.setAttribute('aria-label',e.getAttribute('aria-label').replace(MON,'가림')))};
const draw=(b,s,o={})=>Round.draw(b,s,hid&&o.mid?{...o,mid:o.mid.map(x=>x.replace(MON,'•••'))}:o);
const eye=()=>`<button class="eye" data-hide aria-pressed="${hid}" aria-label="${hid?'금액 보기':'금액 가리기'}" title="${hid?'금액 보기':'금액 가리기'}"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>${hid?'<path d="M4 20 20 4"/>':''}</svg></button>`;
/* 기업은 기업 TOP100의 그 회사 자리로 */
const coA=(t,l,c='')=>top?.has(t)?`<a class="co-a ${c}" href="https://seoks.app/top100/#co-${t.toLowerCase()}" target="_blank" rel="noopener" title="기업 TOP100에서 보기">${l}</a>`:l;
const cash=a=>a.s.every(s=>s.fam==='현금'),dark=f=>Round.FAM[f][0];
let st={tab:'today',a:null,item:null,look:0,on:new Set(['all','atk','QQQ','SPY']),from:null};
const srcs=l=>(l||[]).filter(k=>D.src[k]).map(k=>`<button class="sc" data-src="${k}">자료: ${D.src[k][0]}</button>`).join('');
/* 작은 원: 조각 색은 큰 원과 같다 */
const mini=(a,s)=>{let o=0;const p=Round.paint(a.s);return `<svg class="mini" width="${s}" height="${s}" viewBox="-20 -20 40 40" aria-hidden="true">${p.map(x=>{const d=`<circle r="14" stroke="${x.c}" stroke-width="11" pathLength="100" stroke-dasharray="${Math.max(.1,x.w-(p.length>1?1.4:0))} 100" stroke-dashoffset="${-o}" transform="rotate(-90)"/>`;o+=x.w;return d}).join('')}</svg>`};
const rail=()=>`<nav class="rail" aria-label="계좌">${D.A.map(a=>`<button data-a="${a.id}"${a.id===st.a?' aria-current="true"':''}>${mini(a,34)}<span><b>${a.name}</b><small>${won(a.won)}</small></span></button>`).join('')}</nav>`;
const bars=(co,max)=>{const m=Math.max(...co.map(c=>c.w));return `<div class="co">${co.slice(0,max).map(c=>`<p>${coA(c.t,c.n)}<span>${c.d>.05?`<i style="width:${c.d/m*100}%"></i>`:''}${c.w-c.d>.05?`<i class="e" style="width:${(c.w-c.d)/m*100}%"></i>`:''}</span><b>${n1(c.w)}%</b></p>`).join('')}</div>`};
const key='<p class="key"><i></i>직접 산 주식<span><i></i>ETF 속에 든 주식</span></p>';
const look=t=>`<div class="sw"><button data-look="0" aria-pressed="${!st.look}">${t}</button><button data-look="1" aria-pressed="${st.look===1}">ETF 안의 회사까지</button></div>`;
/* 고치기는 보기 탭이 아니라 단추로 둔다. 12/31 석스님이 회색 탭으로 있던 고치기를 못 찾으셨다 */
const editBtn=a=>a.raw.server&&st.tab==='account'?`<button class="edit-btn" data-look="${st.look===2?0:2}">${st.look===2?'고치기 끝내기':'계좌 고치기'}</button>`:'';
const keys=(S,on,n=0)=>`<div class="keys">${Round.paint(S).map(s=>`<button data-id="${s.id}" class="${on?.length&&!on.includes(s.id)?'dim':''}"><i style="background:${s.c}"></i><b>${n1(s.w)}%</b><span>${s.nm}</span></button>`).join('')}${'<button tabindex="-1" aria-hidden="true" style="visibility:hidden"></button>'.repeat(Math.max(0,n-S.length))}</div>`;
const man=v=>(Math.round(v)).toLocaleString()+'만 원',eok=v=>(v/1e4).toFixed(1)+'억 원',md=n=>`${Math.floor(n/100)%100}월 ${n%100}일`.replace(' ','\u00a0'),nmOf=a=>Object.fromEntries(a.s.map(s=>[s.id,s.nm]));
/* 계산은 모두 지금 보유에서 나온다. 보유가 바뀌면 열쇠가 바뀌어 다시 셈한다 */
const memo={},calc=a=>{const S=a.s.filter(s=>s.fam!=='현금');if(!PXS||!S.length)return null;const w=Object.fromEntries(S.map(s=>[s.id,+s.w.toFixed(1)])),k=JSON.stringify(w);if(k in memo)return memo[k];if(Object.keys(memo).length>60)for(const x in memo)delete memo[x];try{return memo[k]=Calc.run(tableOf(PXS,Object.keys(w)),w)}catch(e){console.error(e);return memo[k]=null}};
const noCalc='<p class="nt">시세를 받는 중이라 과거 성과와 흔들림은 잠시 뒤에 나옵니다.</p>';
/* 보유가 바뀐 뒤 새 판단이 오기 전: 숫자로 알 수 있는 것만 코드가 적는다 */
const facts=a=>{const c=calc(a);if(!c)return[];const n=nmOf(a),W=Object.fromEntries(a.s.map(s=>[s.id,s.w])),T=a.s.filter(s=>s.fam!=='현금').map(s=>s.id),top=T.reduce((x,t)=>c.risk[t]>c.risk[x]?t:x),hit=T.reduce((x,t)=>W[t]*c.dd[t]<W[x]*c.dd[x]?t:x),[p,q,r]=c.pairs[0]||[];
 return [{t:`흔들림의 ${c.risk[top].toFixed(0)}%가 ${n[top]}`,d:`비중은 ${n1(W[top])}%인데 계좌가 흔들리는 크기의 ${c.risk[top].toFixed(0)}%를 차지합니다. 최근 1년(새로 상장한 종목은 상장 뒤)의 하루 움직임으로 계산했습니다.`,on:[top],src:['계산']},{t:`${n[hit]}: 올해만큼 내리면`,d:`${n[hit]}의 1년 최대 낙폭은 ${pc(c.dd[hit])}입니다. 같은 하락이 다시 오면 계좌가 ${(W[hit]*-c.dd[hit]/100).toFixed(1)}% 내립니다.`,on:[hit],src:['계산']},...(r>.8?[{t:`${n[p]}, ${n[q]}: 함께 움직임`,d:`둘의 상관은 ${r.toFixed(2)}입니다. 1이면 똑같이 움직인다는 뜻이라, 합친 ${n1(W[p]+W[q])}%를 하나로 보는 편이 맞습니다.`,on:[p,q],src:['계산']}]:[])]};
/* 위험 글에 계좌가 얼마나 내리는지 적혀 있으면 목록에도 그 숫자를 보인다 */
const hit=x=>{const m=x.d.replace(/\u2060/g,'').match(/계좌가 (?:약 )?([\d.~]+)% (?:빠|내)/);return m?`<em>−${m[1].split('~').pop()}%</em>`:''};
/* 첫 문장만 */
const one=d=>d.split(/(?<=다\.) /)[0];
const jo=(n,a='은',b='는')=>{const c=n.charCodeAt(n.length-1)-44032;return n+(c>=0&&c<11172?(c%28?a:b):/[LMNR013678]$/.test(n)?a:b)},ymd=n=>`${Math.floor(n/1e4)}.${Math.floor(n/100)%100}.${n%100}`;
const PER=[['all','상장 뒤'],[1,'최근 1년'],[3,'최근 3년'],[5,'최근 5년']];
/* 과거 성과 표: 줄을 누르면 곡선과 셈한 방법이 열린다 */
const past=a=>{const c=calc(a);if(!c)return noCalc;const v=(st)=>`<b>${pc(st.year??st.cum)}</b>`;return `<div class="past ru"><h2>이 비중으로 과거에 보유했다면 <small>모의 계산</small></h2><table><thead><tr><th></th><th>계산에 든</th><th colspan="2">이 계좌</th><th colspan="2"><span class="np">나스닥100 (</span>QQQ<span class="np">)</span></th></tr><tr><th></th><th>비중</th><th>수익률</th><th>최대 낙폭</th><th>수익률</th><th>최대 낙폭</th></tr></thead><tbody>${PER.filter(([k])=>c.R[k]).map(([k,l])=>{const r=c.R[k],q=r.bench.QQQ.st;return `<tr data-past="${k}" tabindex="0" role="button"><td>${k==='all'?md(r.d[0])+'부터':l}${r.st.year!=null?'<small> 연평균</small>':''}</td><td>${Math.round(100-r.offw)}%</td><td>${v(r.st)}</td><td>${pc(r.st.mdd)}</td><td>${v(q)}</td><td>${pc(q.mdd)}</td></tr>`}).join('')}</tbody></table><p class="nt">${note(a,c)}</p></div>`};
const note=(a,c)=>{const n=nmOf(a),y=c.R[1],z=c.R[5];if(!(z||y))return '상장한 지 1년이 안 된 종목뿐이라 상장 뒤만 계산했습니다.';return `그때 시세가 없던 ${(z||y).off.map(t=>n[t]).join(', ')}${(z||y).off.length?' 등은 그 기간에서 빼고':'종목 없이'} 계산했습니다.${y?.off.length?' 상장이 최근이라 흔들림 수치도 오차가 큽니다.':''} 줄을 누르면 곡선이 열립니다.`};
const curve=(r,name,W=innerWidth<=640?340:640,H=innerWidth<=640?230:270)=>{const rg=W<400?64:120;const L=[['QQQ','#0f6a78',r.bench.QQQ.v],['SPY','#77747a',r.bench.SPY.v],[name,'#1a191d',r.me]],n=r.d.length,all=L.flatMap(l=>l[2]),hi=Math.max(...all),lo=Math.min(...all),X=i=>52+(W-52-rg)*i/(n-1),Y=v=>12+(H-42)*(Math.log(hi)-Math.log(v))/(Math.log(hi)-Math.log(lo)||1),st=Math.max(1,Math.floor(n/300)),rng=hi/lo,tk=(rng<1.6?[-20,-10,-5,0,5,10,15,20,30]:[-30,-20,0,20,50,100,150,200,300]).filter(t=>1+t/100>=lo&&1+t/100<=hi);
 const tk2=tk.filter((t,i)=>!i||Y(1+tk[i-1]/100)-Y(1+t/100)>16);
 const E=L.map(l=>({l,y:Y(l[2][n-1]),h:19}));Round._spread(E,0,H-26,2);
 const xt=n<60||W<400?[0,Math.floor(n/2),n-1]:[0,1,2,3,4].map(i=>Math.round(i*(n-1)/4));
 return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${L.map(l=>l[0]+' '+pc((l[2][n-1]-1)*100)).join(', ')}">${tk2.map(t=>`<path d="M52 ${Y(1+t/100)}H${W-rg}" stroke="${t?'#e6e4e0':'#8d8a86'}"/><text x="46" y="${Y(1+t/100)+5}" text-anchor="end">${(t+'').replace('-','−')}%</text>`).join('')}${xt.map((i,j)=>`<text x="${X(i)}" y="${H-6}" text-anchor="${j?j===xt.length-1?'end':'middle':'start'}">${n<60?`${Math.floor(r.d[i]/100)%100}/${r.d[i]%100}`:`${Math.floor(r.d[i]/1e4)}.${Math.floor(r.d[i]/100)%100}`}</text>`).join('')}${L.map(([k,c,v])=>`<path d="M${v.map((y,i)=>i%st&&i!==n-1?'':X(i).toFixed(1)+' '+Y(y).toFixed(1)).filter(Boolean).join('L')}" fill="none" stroke="${c}" stroke-width="${k===name?3:1.8}" stroke-linejoin="round"/>`).join('')}${E.map(e=>`<text class="e" x="${W-rg+8}" y="${e.y+5}" style="fill:${e.l[1]}">${e.l[0]}</text>`).join('')}</svg>`};
const pastDlg=(a,k)=>{const c=calc(a),r=c.R[k],n=nmOf(a),row=(l,s)=>`<tr><td>${l}</td><td><b>${pc(s.cum)}</b></td><td>${pc(s.mdd)}</td><td>${s.year!=null?pc(s.year):''}</td><td>${ymd(s.hi)}~${ymd(s.lo)}</td></tr>`;
 return `<small>${a.name}, ${String(r.d[0]).slice(0,4)}년 ${md(r.d[0])}부터 ${String(r.d.at(-1)).slice(0,4)}년 ${md(r.d.at(-1))}까지</small><h3>${r.off.length?`${r.off.map(t=>n[t]).join(', ')} 없이`:'지금 담은 것 그대로'} 보유했다면</h3>${curve(r,'이 계좌')}<div class="scr"><table><thead><tr><th></th><th>모두</th><th>최대 낙폭</th><th>${r.me.length>260?'1년 평균':''}</th><th>내린 때</th></tr></thead><tbody>${row('이 계좌',r.st)}${row('나스닥100 (QQQ)',r.bench.QQQ.st)}${row('S&P500 (SPY)',r.bench.SPY.st)}</tbody></table></div><p>${r.off.length?`${jo(r.off.map(t=>n[t]).join(', '))} 이 기간 첫날에 시세가 없어 비중 ${n1(r.offw)}%를 뺐고, 그만큼은 남은 종목의 비중대로 나눴습니다. `:''}지금 비중을 과거에 대입한 값이라 실제로 버신 돈이 아닙니다. 이미 많이 오른 종목을 골라 놓고 되돌아본 셈이라 실제보다 좋게 나옵니다.</p><small>원화 기준, 배당 포함, 매달 비중을 되돌림. 세금과 수수료는 반영하지 않았습니다.</small><div class="f"><span></span><button data-x>닫기</button></div>`};
/* 함께 내릴 때: 계좌별 최대 낙폭의 합, 실제로 같은 날 겹친 낙폭, 그때 시세가 없던 새 종목까지 반 토막 난 경우 */
const eokF=v=>(Math.abs(v)/1e8).toFixed(1)+'억 원';
/* 지금 쓰는 글자 배율. 그림자 뿌리의 --z에 적어 두고 그림 안 글자도 같은 값을 쓴다 */
const Z=()=>+getComputedStyle(root.host).getPropertyValue('--z')||1;
let _fall;const fall=()=>{if(_fall)return _fall;const L=D.A.filter(a=>!cash(a)).map(a=>({a,r:calc(a)?.R[1]})).filter(x=>x.r);if(!L.length||!R0)return null;const sum=f=>L.reduce((t,x)=>t+f(x),0),kid=x=>x.a.id in D.goals.kid;
 const each=sum(x=>x.a.won*x.r.st.mdd/100),mine=sum(x=>kid(x)?0:x.a.won*x.r.st.mdd/100),neu=sum(x=>x.a.won*((1-x.r.offw/100)*x.r.st.mdd/100-x.r.offw/100*.5));
 const days=[...new Set(L.flatMap(x=>x.r.d))].sort((a,b)=>a-b),at=L.map(()=>0),base=sum(x=>x.a.won);let hi=0,hd=0,dd=0,from=0,to=0;
 days.forEach(d=>{let v=0;L.forEach((x,i)=>{while(at[i]+1<x.r.d.length&&x.r.d[at[i]+1]<=d)at[i]++;v+=x.a.won*x.r.me[at[i]]});if(v>hi){hi=v;hd=d}if(v/hi-1<dd){dd=v/hi-1;from=hd;to=d}});
 return _fall={L,base,each,neu,same:base*dd,dd:dd*100,from,to,done:((R0.pool+mine/1e4)/target(B0.need)*100).toFixed(0)}};
const fallDlg=()=>{const f=fall(),off=[...new Set(f.L.flatMap(x=>x.r.off.map(t=>nmOf(x.a)[t])))].join(', '),row=(l,v)=>`<tr><td>${l}</td><td><b class="dn">−${eokF(v)}</b></td><td>${pc(v/f.base*100)}</td></tr>`;
 return `<small>주식과 ETF를 담은 계좌 ${f.L.length}개, ${won(f.base)}</small><h3>한꺼번에 내리면 얼마나 줄어드나</h3><table><thead><tr><th></th><th>줄어드는&nbsp;돈</th><th>전체의</th></tr></thead><tbody>${row('계좌를 모두 합쳐 계산하면',f.same)}${row('계좌별 최대 낙폭을 더하면',f.each)}${row('새 종목까지 반 토막 나면',f.neu)}</tbody></table><p>첫 줄은 지금 비중으로 지난 1년을 보냈을 때 ${ymd(f.from)}부터 ${ymd(f.to)}까지 계좌를 모두 합친 금액이 내린 폭입니다. 둘째 줄은 계좌마다 바닥이었던 날이 달라 실제로 하루에 일어난 일은 아닙니다.</p><p>${off} 등은 1년 전에 시세가 없어 위 두 줄에서 빠졌습니다. 셋째 줄은 이 종목들이 50% 내린다고 가정했습니다.</p><small>현금 계좌는 넣지 않았습니다. 앞으로 더 크게 내릴 수도 있습니다.</small><div class="f"><span></span><button data-x>닫기</button></div>`};
/* 은퇴 셈: 추천 로직의 가정(plan)을 그대로 쓴다. 금액은 만 원 */
const GS=()=>({need:B0.need,add:B0.add,rate:B0.rate}),own=n=>pl.own(n),target=n=>pl.target(n),grow=(...x)=>pl.grow(...x),real=(...x)=>pl.real(...x),needRate=(...x)=>pl.needRate(...x),spendOf=e=>pl.spendOf(e);
/* 자료가 바뀔 때마다(5초) 부른다. 글자 묶기는 글이 바뀐 때만 */
function take(d,px,cos){hid=!!env.hidden();D={...deep({...d,A:null,L:null}),L:d.L,A:d.A.map(x=>({...deep({...x,raw:null,ap:null}),raw:x.raw,ap:x.ap}))};PXS=px;top=cos;by=Object.fromEntries(D.A.map(a=>[a.id,a]));if(!by[st.a])st.a=D.A[0]?.id;_fall=null;G=D.goals;B0=G.base;R0=G.ret&&B0?{...G.ret}:null;
 if(R0){pl=Calc.plan(B0,R0);need0=needRate(target(B0.need),B0.add,B0.months);noAdd=needRate(target(B0.need),0,B0.months);R0.done_pct=(R0.pool/target(B0.need)*100).toFixed(1);R0.need_rate=need0.toFixed(1);gs??=GS()}}

/* 제 의견 아래: 지금 값, 견줄 값, 다음 확인 날 */
const chk=a=>a.chk?`<div class="chk">${a.chk.map(([l,v,s])=>`<p><small>${l}</small><b>${v}</b><span>${s}</span></p>`).join('')}</div>`:'';
/* 계좌마다 다음에 정하는 날 [날짜, 마감 시각, 하루 중 언제]. 장부가 날짜를 적어 주지 않았거나 지났으면 날짜 없이 말한다 */
const cn=a=>D.L.councils?.[a.id]||[D.L.council,D.L.councilAt],late=a=>!(env.now()<Date.parse(cn(a)[1]||'')),due=a=>D.old?'추천은 쉬고 있습니다.':late(a)?'추천을 정하는 중입니다.':`${cn(a)[0]}에 정합니다.`,meet=a=>late(a)?'협의체에서':`${cn(a)[0]} 협의체에서`;
/* 추천을 아직 정하는 중인 계좌: 지금 구성과 지켜볼 것 */
const view=a=>{const c=calc(a),n=nmOf(a);return [`<div class="pg wr">${rail()}<div class="acc rec"><header class="say"><div><small>${a.name}, ${due(a)} 아직 주문하지 마세요${eye()}</small><h1>${a.ask}</h1></div><p class="lead">${a.rlead||'지금 구성을 바꾸는 편이 분명히 나은지 보고 있습니다. 나은 구성이 없으면 그대로 둡니다.'}</p></header><div class="rb"><section class="rl0 one ru"><div class="two"><div><h2>지금</h2><div class="fig" id="p1"></div></div></div><table class="mvt w3"><thead><tr><th></th><th>비중</th><th>흔들림에서</th><th>1년 최대 낙폭</th></tr></thead><tbody>${Round.paint(a.s).map(s=>`<tr class="z"><td><i style="background:${s.c}"></i>${coA(s.id,s.nm)}</td><td>${n1(s.w)}%</td><td>${c?c.risk[s.id].toFixed(1)+'%':''}</td><td>${c?pc(c.dd[s.id]):''}</td></tr>`).join('')}</tbody></table></section><section class="ry"><div class="ru r5"><h2>위원 의견</h2><h3>${a.my}</h3>${a.myd?`<p class="md">${a.myd}</p>`:''}${chk(a)}</div>${a.tried?`<div class="ru"><h2>따져 본 안</h2><h3 class="h4">${a.tried.t}</h3><p class="md">${a.tried.d}</p></div>`:''}<div class="ru"><h2>${a.watch||!a.why?.h?'정하기 전에 지켜볼 것':a.why.h}</h2><ol>${(a.watch||a.why?.r||[]).map(r=>`<li><b>${r.t}</b><p>${r.d}</p></li>`).join('')}</ol>${!a.watch&&a.why?.anti?`<p class="md"><b>반대 의견</b> ${a.why.anti}</p>`:''}</div><div class="fl ru"${c?.R[1]?'':' hidden'}><h2>과거 1년에 대입하면 <small>세로는 수익률</small></h2><div class="gc" id="fl"></div></div><p class="lk"><button class="sc" data-rule="1">추천이 바뀌는 방식</button><button class="sc" data-go="${a.id}">계좌 분석 보기</button>${srcs(['계산'])}</p></section></div></div></div>`,()=>{draw($('#p1'),a.s,{bare:1,mid:[String(a.s.length),'종목']});if(c?.R[1])yearFig([['이 계좌',c.R[1].me,'#43408a',3.5],['QQQ',c.R[1].bench.QQQ.v,'#0f6a78',2]],c.R[1].d)}]};
/* 엔진이 낸 추천. 지금 따라도 되는 '추천'과, 정했지만 한 의견을 기다리는 '잠정'(비중과 이유만 보이고 주문은 닫음) 둘만 보인다. 비중은 받은 그대로 쓴다 */
/* '전부 팝니다'로 끝나는 문장만 고른다. '셋 중 하나면'처럼 조건이 뒤 문장에 있으면 모두 보인다 */
const sellOf=v=>{const t=String(v),L=t.split(/(?<=다\.) /),k=L.filter(d=>/전부 팝니다\.$/.test(d));return !k.length?one(t):k.some(d=>/가운데 하나|중 하나/.test(d))?t:k.join(' ')};
function engine(a){const o=env.orderOf(a.raw),soft=!o?.r?.ok&&o?.r?.k==='stop'&&o.r.state==='잠정',r=o?.r?.ok||soft?o.r.rec:null,R=(r?.rows||[]).filter(x=>x.w>0);/* 앱에 적은 새 결정(from)보다 먼저 나온 추천은 보이지 않는다 */if(!R.length||a.from&&!(Date.parse(r.at)>=Date.parse(a.from)))return null;
 const nm=x=>D.L.names?.[x.t]||String(x.name||'').replace(/\s*\([^)]*\)\s*$/,'')||D.names[x.t]||x.t,fam=x=>D.L.fam?.[x.t]||(/^\d/.test(x.t)?'지수':'회사'),ord=Object.keys(Round.FAM),T=R.map(x=>({id:x.t,w:x.w,fam:fam(x),nm:nm(x),full:x.t}));if(r.cash>0)T.push({id:'CASH',w:r.cash,fam:'현금',nm:'현금',full:''});
 const N=Object.fromEntries(T.map(s=>[s.id,s])),empty=cash(a),O=[...(empty?[]:a.s.map(s=>({...s,w2:N[s.id]?.w||0}))),...T.filter(s=>empty||!a.s.some(x=>x.id===s.id)).map(s=>({...s,w:empty?s.w:0,w2:s.w}))].sort((p,q)=>ord.indexOf(p.fam)-ord.indexOf(q.fam)||q.w2-p.w2),P=r.pitch||{},dy=mdOf(r.order_day||r.buy_day),day=dy&&dy+(R.every(x=>!/^\d/.test(x.t))?' 밤':''),mv=s=>empty||Math.abs(s.w2-s.w)>=1.2,on=O.filter(mv).map(s=>s.id),same=!on.length,sp=(r.split||[]).length?r.split:env.splits(a.raw),col=Object.fromEntries(Round.paint(O).map(s=>[s.id,s.c])),Y=r.why?.tickers||{},mine=sp.filter(x=>/석스님 결정/.test(x.ours||'')).map(x=>(String(x.on||'').match(/\(([A-Z.]+)\)/)||[])[1]).filter(Boolean),tk=x=>(String(x.on||'').match(/\(([A-Z.]+)\)/)||[])[1],/* 석스님이 정하신 종목마다 첫 반대 하나씩, 그리고 석스님 앱의 의견 */dis=mine.length?[...new Set([...sp.filter((x,i)=>/석스님 결정/.test(x.ours||'')&&sp.findIndex(y=>tk(y)===tk(x))===i),sp.find(x=>/^석스님 앱/.test(x.who||''))])].filter(Boolean):sp.slice(0,1),rs=T.filter(x=>(empty||same||on.includes(x.id))&&(T.length<5||x.fam!=='지수')).map(x=>{const y=Y[x.id]||{},t=y.now||y.change||y.moat;return t?[x,one(String(t))]:null}).filter(Boolean),c1=empty?null:calc(a),c2=calc({s:T}),g=c2?.R[1],gf=g&&(same||rs.length<4);
 /* 구성이 그대로이고 직접 쓴 글(rlead)이 있으면 그 글을 보인다 */
 if(same&&a.rlead)return null;
 const row=s=>`<tr class="${mv(s)?s.w2<s.w&&!empty?'s':'b':'z'}"><td><i style="background:${col[s.id]}"></i>${coA(s.id,s.nm)}</td>${empty?'':`<td>${s.w?n1(s.w)+'%':'없음'}</td>`}<td><b>${s.w2?n1(s.w2)+'%':'없음'}</b></td><td>${mv(s)?`약 ${won(Math.round(Math.abs(empty?s.w2:s.w2-s.w)/100*a.won/1e5)*1e5)} ${s.w2<s.w&&!empty?'팔기':'사기'}`:'그대로'}</td></tr>`;
 return [`<div class="pg wr">${rail()}<div class="acc rec"><header class="say"><div><small>${a.name}, ${mdOf(r.date||r.at)}에 정한 ${soft?'잠정 추천입니다. 아직 주문하지 마세요':'추천'}${eye()}${empty?cashEntry(a):''}</small><h1>${r.headline&&r.headline.length<=22?r.headline:(same?'지금 구성을 그대로 둡니다':empty?'이렇게 담아 보시겠어요?':'이렇게 바꿔 보시겠어요?')}</h1></div><p class="lead">${same&&r.headline&&r.headline.length>22?r.headline+' ':''}${P.need||''}</p></header><div class="rb"><section class="rl0 ru${empty||same?' one buyq':''}"><div class="two">${empty||same?'':'<div><h2>지금</h2><div class="fig" id="p1"></div></div>'}<div><h2>${same?'그대로 둘 구성':empty?'담을 것':'추천대로 하면'}</h2><div class="fig" id="p2"></div></div></div><table class="mvt"><thead><tr><th></th>${empty?'':'<th>지금</th>'}<th>추천</th><th></th></tr></thead><tbody>${O.map(row).join('')}</tbody></table></section>
 <section class="ry">${same?'':`<div class="ru r5"><h2>사는 날</h2><h3>${day||'확정되면 알려 드립니다'}</h3><p class="md">${soft?(/네온/.test(o.r.line||'')?'잠정안입니다. 네온의 의견까지 듣고 확정하면 주식 수를 알려 드립니다.':o.r.line||''):o.show?'주식 수와 지정가가 나왔습니다. 아래 단추에서 순서대로 주문하시면 됩니다.':'주식 수는 새 종가로 계산한 뒤에 나옵니다.'}</p></div>`}${(P.points||[]).length?`<div class="ru${same?' r5':''}"><h2>${same?'그대로 두는':'이 계좌에 맞는'} 이유</h2><ol>${P.points.map(t=>`<li><p>${t}</p></li>`).join('')}</ol></div>`:''}<dl class="ru">${P.cost?`<dt>감수할 것</dt><dd>${P.cost}</dd>`:''}${dis.map((s,i)=>`<dt>${/^페이블, 아스트라, 오퍼스 1번과 2번/.test(s.who||'')?'네 위원 모두':String(s.who||'다른 의견').replace(/\s*\(.*$/,'')}</dt><dd>${s.on?String(s.on).replace(/\([A-Z.]+\)/g,'')+': ':''}${s.say||''}${s.why&&(!/^석스님 앱/.test(s.who||'')||!mine.length)?`. ${one(String(s.why))}`:/다\.?$/.test(s.say||'')?'':'고 했습니다.'}${s.not_taken&&!mine.length?`<br><small>따르지 않은 이유: ${one(String(s.not_taken))}</small>`:''}</dd>`).join('')}</dl>
 ${rs.length?`<div class="ru"><h2>종목마다 ${same?'두는':'담는'} 이유</h2><dl class="rs">${rs.map(([x,t])=>`<dt>${x.nm}</dt><dd>${t}${mine.includes(x.id)&&Y[x.id]?.sell?`<br><b>전부 파는 조건</b> ${sellOf(Y[x.id].sell)}`:''}</dd>`).join('')}</dl></div>`:''}${gf?`<div class="fl ru"><h2>과거 1년에 대입하면 <small>${g.off.length?`그때 시세가 없던 ${jo(g.off.map(t=>N[t].nm).join(', '),'을','를')} 뺌`:'세로는 수익률'}</small></h2><div class="gc" id="fl"></div></div>`:''}<p class="lk">${same||soft?'':`<button class="sc" data-order="${a.id}">주식 수와 주문 순서</button>`}<button class="sc" data-reason="${a.id}">종목마다 산 이유와 반대 의견</button><button class="sc" data-rule="1">추천이 바뀌는 방식</button></p></section></div></div></div>`,()=>{if(!empty&&!same)draw($('#p1'),O,{on,bare:1,mid:[String(a.s.length),'종목']});draw($('#p2'),O.map(s=>({...s,w:s.w2})),{on:empty||same?null:on,bare:1,mid:[String(R.length),'종목']});if(gf)yearFig([[same?'이 계좌':'추천대로',g.me,'#43408a',3.5],c1?.R[1]&&!same?['지금',c1.R[1].me,'#8d8a86',2]:['QQQ',g.bench.QQQ.v,'#0f6a78',2]],g.d)}]}
const NUMK=['','한','두','세','네','다섯','여섯','일곱','여덟','아홉','열'];
/* 종류 안에서 큰 순서대로 진한 색부터. 원형의 바깥 띠와 범례가 함께 쓴다 */
const shade=(g,i)=>{const C=Round.FAM[g.f];return g.L.length>1?C[Math.min(i,C.length-1)]:C[0]};
/* 안쪽은 종류, 바깥 띠는 그 안에 든 종목과 ETF */
const sun=(b,g)=>{const W=b.clientWidth,H=b.clientHeight;if(!W||!H)return;const z=Z(),R=Math.min(W,H)/2-2,cx=W/2,cy=H/2,T=g.reduce((n,x)=>n+x.won,0),pt=(r,a)=>`${(cx+r*Math.sin(a)).toFixed(1)} ${(cy-r*Math.cos(a)).toFixed(1)}`,arc=(r0,r1,p,q,c)=>{const l=q-p>Math.PI?1:0;return `<path d="M${pt(r1,p)}A${r1} ${r1} 0 ${l} 1 ${pt(r1,q)}L${pt(r0,q)}A${r0} ${r0} 0 ${l} 0 ${pt(r0,p)}Z" fill="${c}" stroke="#fff" stroke-width="2"/>`};
 let a=0,s='',t='';g.forEach(x=>{const q=a+x.won/T*2*Math.PI,m=(a+q)/2,C=Round.FAM[x.f],ink=x.f==='현금'||x.f==='채권혼합'?'#1a191d':'#fff';s+=arc(R*.27,R*.86,a,q,C[0]);let o=a;x.L.forEach((k,i)=>{const e=o+k.won/T*2*Math.PI;s+=arc(R*.87,R,o,e,shade(x,i));o=e});
  if(x.w>7){const [X,Y]=pt(R*.58,m).split(' ').map(Number),f=Math.max(13*z,Math.min(17*z,R*.115)),n=x.nm.replace('직접 산 ','').replace(/ ETF$/,'');t+=`<text x="${X}" y="${R>78?Y-2:Y+f*.35}" text-anchor="middle" style="fill:${ink};font-weight:800;font-size:${f}px">${x.w.toFixed(1)}%</text>${R>78?`<text x="${X}" y="${Y+f*.9}" text-anchor="middle" style="fill:${ink};font-weight:600;font-size:${Math.max(10.5,f*.74)}px">${n}</text>`:''}`}a=q});
 b.innerHTML=`<svg width="${W}" height="${H}" role="img" aria-label="${g.map(x=>x.nm+' '+x.w.toFixed(1)+'%').join(', ')}">${s}${t}</svg>`};
/* 오늘의 오른쪽: 다음에 확인할 날, 담은 회사에서 달라진 것, 돈이 몰린 곳. 글이 아니라 자료를 잇는다(cos.js) */
const usdN=m=>usd(m).replace(/ 달러/,'\u00a0달러');
const names=(L,n)=>L.slice(0,n).map(c=>c.n).join(', ')+(L.length>n?` 등 ${L.length}곳`:'');
const mv1=c=>c.d1==null?'':`지난 발표 다음 날 <span class="${c.d1<0?'dn':'up'}">${pc(c.d1)}</span>. 이번에도 그만큼 움직이면 내 자산은 약 ${won(D.S*c.w/100*Math.abs(c.d1)/100)} 달라집니다.`;
/* 매출 전망만 시장 예상 매출과 나란히 놓는다. 다른 전망(설비투자 등)은 지켜볼 것으로 내린다 */
const sales=c=>!!c.promise&&/매출/.test(c.promise.item);
const evc=c=>`<article><small class="dt">${c.next.when}, ${c.next.left}일 남음</small><h3>${c.n} 실적 발표</h3><p>${mv1(c)||`전체 돈의 ${c.w.toFixed(1)}%가 걸려 있습니다.`}</p><div class="vs">${sales(c)?`<div><small>회사가 낸 전망</small><strong class="${c.promise.value.length>11?'sm':''}">${c.promise.value}</strong><span>${c.promise.item}</span></div>`:`<div><small>지난 분기 매출</small><strong>${c.next.last?usdN(c.next.last):'모름'}</strong><span>${c.call?mdD(c.call)+' 발표':''}</span></div>`}<div><small>시장 예상 매출</small><strong>${c.next.rev?usdN(c.next.rev):'모름'}</strong><span>${!c.next.rev||!c.next.last?'비교할 값이 없습니다':sales(c)?`지난 분기 <span class="nb">${usdN(c.next.last)}</span>`:`지난 분기보다 <span class="nb">${pc((Math.round(c.next.rev/100)/Math.round(c.next.last/100)-1)*100)}</span>`}</span></div></div><p class="pk"><span>${c.promise&&!sales(c)?`<b>지켜볼 것</b> 회사 전망은 ${c.promise.item} ${c.promise.value}입니다. ${c.eye||''} `:c.eye?`<b>지켜볼 것</b> ${c.eye} `:''}</span><button class="sc" data-cos="${c.t}">${c.n} 보기</button></p></article>`;
const LEAD=['risk','down','gone','up','new'],lead=c=>LEAD.map(k=>c.changed.find(x=>x.kind===k)).find(Boolean)||c.changed[0];
const more=c=>{const n=c.changed.length-1;return n>0?` <s class="mo">${n}건 더 보기</s>`:''};
const cor=(c,m)=>`<button data-cos="${c.t}"><span class="a"><b>${c.n}</b><small class="wb" aria-hidden="true"><u style="width:${c.d/m*100}%"></u><u class="e" style="width:${(c.w-c.d)/m*100}%"></u></small><i>${c.w.toFixed(1)}%${c.day==null?'':`<s class="${c.day<0?'dn':'up'}">하루 ${pc(c.day)}</s>`}</i></span><span class="b">${c.changed.length?(x=>`<span><em class="${x.kind}">${KIND[x.kind]||'새로'}</em><span>${x.text}${more(c)}</span></span>`)(lead(c)):'실적 레이더에 아직 없는 회사입니다.'}</span><span class="c">${[c.fresh?`<b class="nw">새 실적</b> ${mdD(c.call)}`:c.next?`다음 실적 ${c.next.when}`:c.call?`지난 실적 ${mdD(c.call)}`:'',c.state?`주가 ${c.state}`:''].filter(Boolean).map(x=>`<span>${x}</span>`).join('')}</span></button>`;
/* PC와 아이패드 가로에서는 화면 높이에 드는 줄만 보인다. 넘치면 한 줄씩 줄이고, 창 크기가 바뀌면 다시 센다 */
let rn=0,rk='',rs='';const rowsN=()=>{const k=innerWidth+'x'+innerHeight;if(k!==rk){rk=k;rn=9;rs=''}return rn};
const trim=()=>{const b=$('.wt'),m=$('#main');if(!b||innerWidth<1100)return;const g=b.parentNode,cs=getComputedStyle(g),room=m.getBoundingClientRect().bottom-g.getBoundingClientRect().top-parseFloat(cs.paddingTop)-parseFloat(cs.paddingBottom),q=()=>b.querySelectorAll('.ho>button');b.style.cssText='align-self:start;height:auto';while(q().length>3&&b.offsetHeight>room)[...q()].at(-1).remove();rn=Math.min(rn,q().length);{const t=b.querySelector('.hh0 [data-cosall]'),l=D.watch?.rows.length||0;if(t&&l>q().length)t.textContent=`나머지 ${l-q().length}곳도 보기`}rs=b.offsetHeight<=room?`align-self:start;height:${Math.floor(room)}px`:'';b.setAttribute('style',rs)};
const watch=(say,do1)=>{const W=D.watch,todo=do1&&say.cls!=='stale'?`<button class="todo ${say.cls}" data-order="1"><b>${say.h}</b><span>${say.p}</span></button>`:`<p class="rest">추천이 쉬고 있어 오늘 앱이 권하는 주문은 없습니다.</p>`,late=W?.late.length?`<p class="lt">${W.late.join(', ')}.</p>`:'';
 if(!W)return `<div class="tr few"><div class="dy">${todo}${late}</div><section class="tk4 ru r5"><h2>다음에 확인할 날</h2><article class="none"><h3>${D.watching?'회사 자료를 받고 있습니다':'회사 자료를 불러오지 못했습니다'}</h3><p>${D.watching?'':'잠시 뒤 다시 열어 주세요. '}비중과 금액은 지금 값 그대로입니다.</p></article></section></div>`;
 const m=Math.max(...W.rows.map(c=>c.w),.1),n=innerWidth<1100?6:rowsN();
 return `<div class="tr wt" style="${rs}"><div class="dy">${todo}${late}</div><section class="tk4 ru r5"><h2 class="fx"><span>다음에 확인할 날${W.pick.length>1?` <small>비중이 큰 ${W.pick.length===3?'세':'두'} 곳</small>`:''}</span>${W.up.length>3?`<button class="sc" data-days>발표 날짜 ${W.up.length}곳 모두 보기</button>`:''}</h2>${W.pick.length?W.pick.map(evc).join(''):'<article class="none"><h3>날짜가 나온 발표가 없습니다</h3><p>두 달 안에 잡힌 실적 발표가 없습니다. 날짜가 나오면 여기에 뜹니다.</p></article>'}</section>
 <section class="ho ru"><div class="hh0"><h2 class="wk">담은 회사 <small><i></i>직접 <i class="e"></i>ETF 속</small></h2><h2>마지막 실적에서 달라진 것</h2><h2 class="fx"><span>날짜와 주가</span><button class="sc" data-cosall>${W.rows.length>n?`나머지 ${W.rows.length-n}곳도 보기`:'모두 보기'}</button></h2></div>${W.rows.slice(0,n).map(c=>cor(c,m)).join('')}</section></div>`};
/* 회사 하나: 실적에서 달라진 것 모두, 회사 전망, 담은 계좌, 다른 앱의 자리 */
const cosDlg=c=>{const A=D.A.map(a=>({a,w:a.co.find(x=>x.t===c.t)?.w||0})).filter(x=>x.w>=.05).sort((p,q)=>q.w-p.w),m=Math.max(...A.map(x=>x.w),.1);return `<small>전체 돈의 ${c.w.toFixed(1)}%, 직접 산 ${c.d.toFixed(1)}%와 ETF 속 ${(c.w-c.d).toFixed(1)}%</small><h3>${c.n}</h3>${c.line?`<p>${c.line}</p>`:''}${c.changed.length?`<p><b>${c.call?mdD(c.call)+' 실적에서 ':''}달라진 것</b></p><ul class="chg">${c.changed.map(x=>`<li><em class="${x.kind}">${KIND[x.kind]||'새로'}</em>${x.text}</li>`).join('')}</ul>`:c.has?'':'<p>실적 레이더에 아직 없는 회사입니다.</p>'}${c.guide.length?`<p><b>회사가 낸 전망</b></p><div class="stp gd">${c.guide.slice(0,5).map(g=>`<p><b>${g.value}</b><span>${g.item}</span></p>`).join('')}</div>`:''}${c.next?`<p><b>다음 발표</b> ${c.next.when}${c.next.rev?`, 시장 예상 매출 ${usd(c.next.rev)}`:''}. 날짜는 회사 사정으로 바뀔 수 있습니다.</p>`:''}${c.state?`<p><b>주가</b> ${c.state}${c.px?`, ${mdD(c.px)} 종가 기준`:''}</p>`:''}<p><b>각 계좌 안에서 이 회사가 차지하는 몫</b></p><div class="mdl by">${A.map(({a,w})=>`<p><span>${a.name}</span><i><u style="width:${w/m*100}%"></u></i><b>${n1(w)}%</b></p>`).join('')}</div><p class="lk">${c.url?`<a class="sc" href="${c.url}" target="_blank" rel="noopener">실적 레이더</a>`:''}${top?.has(c.t)?coA(c.t,'기업 TOP100','sc'):''}${c.state?`<a class="sc" href="https://seoks.app/tech/#${c.t}" target="_blank" rel="noopener">Seoks Call</a>`:''}</p>`};
const daysDlg=()=>`<small>발표 날짜는 ${mdD(String(D.watch.at.cal))}에 받았습니다. 회사 사정으로 바뀔 수 있습니다.</small><h3>담은 회사의 다음 실적 발표</h3><div class="lst cl">${D.watch.up.map(c=>`<button data-cos="${c.t}"><b>${c.n}</b><span>${c.next.when}</span><i>${c.w.toFixed(1)}%</i></button>`).join('')}</div>`;
const cosAll=()=>{const L=D.watch.all;return `<small>전체 돈에서 차지하는 비율. ETF 속은 구성이 공개된 만큼만 더했습니다.</small><h3>담은 회사</h3><div class="lst cl">${L.map(c=>`<button data-cos="${c.t}"><b>${c.n}</b><span>${c.state||'주가 자료 없음'}</span><i>${c.w.toFixed(1)}%</i></button>`).join('')}</div>`};
/* 편집을 시작한 시점의 수량과 평단가를 보낸다. 시세 갱신 중에도 이 값은 바뀌지 않는다. */
let draft=null,saving=false,notice=null,next=null;
const locked=()=>!!draft||saving;
const escEdit=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const numEdit=n=>Number(n).toLocaleString('ko-KR',{maximumFractionDigits:12});
const amount=(n,c)=>n==null?'—':c==='USD'?'$'+numEdit(n):numEdit(n)+'원';
const changedAmount=(n,c)=>amount(n,c)+(c==='KRW'?'으로':'로');
const decimal=s=>{
 const x=s.trim();
 if(!/^(?:(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d*)?|\.\d+)$/.test(x))return null;
 const n=Number(x.replaceAll(',',''));
 return n<=1e13?n:null;
};
const shown=(n,c)=>amount(n==null?n:c==='KRW'&&n>=100?Math.round(n):n>=1?Math.round(n*100)/100:n,c);
const position=h=>({qty:h.qty,avg:h.avg??null});
const holdingEdit=(h,was,now)=>({ticker:h.key,name:h.name||h.key,cur:h.cur,was,now});
const nameOf=(t,n)=>escEdit(D.L.names?.[t]||n||t);
function editSummary(e){
 const {before:b,after:a,cash:c,cur}=e,t=nameOf(e.ticker,e.name);
 if(c)return hid?'현금을 고쳤습니다.':`현금을 ${amount(b??0,c)}에서 ${changedAmount(a,c)} 고쳤습니다.`;
 if(!b)return `${t} 종목을 더했습니다.`;
 if(!a)return `${t} 종목을 뺐습니다.`;
 if(a.qty!==b.qty)return hid?`${t} 수량을 고쳤습니다.`:`${t} 수량을 ${numEdit(b.qty)}주에서 ${numEdit(a.qty)}주로 고쳤습니다.`;
 if(hid)return `${t} 평단가를 고쳤습니다.`;
 return `${t} 평단가를 ${b.avg==null?'':amount(b.avg,cur)+'에서 '}${changedAmount(a.avg,cur)} 고쳤습니다.`;
}
function editTable(a){
 const last=env.latestEdit(a.id),message=notice?.id===a.id?notice.text:null;
 const values=new Map(env.rowsOf(a.id).filter(r=>!r.isCash).map(r=>[r.key,r.value]));
 const button=(k,label,text)=>`<button data-cell="${k}" aria-label="${escEdit(label)}">${text}</button>`;
 const rows=a.raw.holdings.map(h=>{
  const t=h.key,v=values.get(t);
  return `<tr data-symbol="${escEdit(t)}"><td>${nameOf(t,h.name)}<small>${escEdit(t)}</small></td>
   <td>${button('qty',t+' 수량',hid?'•••':numEdit(h.qty))}</td>
   <td>${button('avg',t+' 평단가',hid?'•••':shown(h.avg,h.cur))}</td>
   <td>${hid?'•••':v>0?amount(Math.round(v),'KRW'):'<small>시세 없음<br>합계에서 뺌</small>'}</td></tr>`;
 }).join('');
 const money=['KRW','USD'].map(c=>{
  const title=c==='KRW'?'현금(원)':'현금(달러)';
  return `<tr data-currency="${c}"><td colspan="2">${title}</td><td colspan="2">${button('cash',title,hid?'•••':amount(a.raw.cash?.[c]??0,c))}</td></tr>`;
 }).join('');
 return `<p class="edit-msg" role="status">${message?escEdit(message):last?`<span>${editSummary(last.edit)}</span><button data-undo="${escEdit(last.eid)}">되돌리기</button>`:''}</p>
  <div class="edit-scroll"><table class="edit-grid"><thead><tr><th>종목</th><th>수량</th><th>평단가</th><th>평가액</th></tr></thead>
  <tbody>${rows}${money}<tr><td colspan="4" class="edit-add"><button data-add>종목 더하기</button></td></tr></tbody></table></div>`;
}
function editPanel(a,on){
 return `<section class="lf ru${st.look===2?' editing':''}"><div class="hd"><h2>지금 담은 것</h2>${editBtn(a)}${st.look===2?'':look('종목별')}</div>
 ${st.look===2?editTable(a):`<div class="fig" id="fig">${st.look?bars(a.co,10):''}</div><div>${st.look?key:keys(a.s,on)}</div>${past(a)}`}</section>`;
}
const cashEntry=editBtn;
function emptyAccount(a){
 if(st.look!==2)return engine(a)||wait(a);
 return [`<div class="pg wr has-edit">${rail()}<div class="acc an"><header class="say"><div><small>${a.name}, ${won(a.won)}${eye()}</small><h1>계좌 보유 내역</h1></div></header>
 <div class="bd">${editPanel(a)}<div class="ru"><button class="sc" data-look="0">계좌로 돌아가기</button></div></div></div></div>`,()=>{}];
}
const focusEdit=input=>{input.focus();input.select();input.scrollIntoView({block:'nearest'})};
function closeDraft(){
 const d=draft;
 draft=null;
 d?.close();
}
async function sendEdit(body,button){
 if(saving)return;
 const id=st.a;
 saving=true;
 closeDraft();
 button.setAttribute('aria-busy','true');
 button.textContent='저장 중';
 notice=null;
 try{
  await env.edit({account:id,kind:'edit',...body});
  if(body.undo)notice={id,text:'되돌렸습니다.'};
 }catch(e){
  if(st.a===id&&st.tab==='account')st.look=2;
  notice={id,text:e instanceof TypeError||!e.message||e.status>=500?'저장을 확인하지 못했습니다. 연결을 확인해 주세요.':e.message};
 }finally{
  saving=false;
  if(st.tab==='account'&&st.a===id&&root.host.isConnected){
   render();
   openNext();
  }
 }
}
const cellKey=b=>{const d=b.closest('tr').dataset;return (d.symbol||d.currency)+' '+b.dataset.cell};
/* 고치던 칸이 닫히면 줄이 움직여 다음 칸의 누름이 사라진다. 손이 닿은 칸을 기억해 두었다가 연다 */
const openNext=()=>{const k=next;next=null;if(k)setTimeout(()=>{if(st.look===2)startCell($$('[data-cell]').find(b=>cellKey(b)===k))},60)};
root.addEventListener('pointerdown',e=>{if(!locked())return;const c=e.target.closest('[data-cell]');next=c?cellKey(c):null},true);
function startCell(button){
 if(!button)return;
 if(locked())return;
 /* 가린 동안에는 입력칸에 실제 숫자가 나오므로 열지 않는다 */
 if(hid){notice={id:st.a,veil:1,text:'금액을 가린 동안에는 고칠 수 없습니다. 위의 눈 단추를 눌러 금액이 보이게 한 뒤 고쳐 주세요.'};return render()}
 const id=st.a,row=button.closest('tr'),field=button.dataset.cell,raw=by[id].raw,cur=row.dataset.currency;
 const h=cur?null:raw.holdings.find(x=>x.key===row.dataset.symbol);
 if(!h&&!cur)return;
 const was=h?position(h):raw.cash?.[cur]??null,old=h?was[field]:was??0;
 const say=n=>field==='qty'?numEdit(n)+'주':amount(n,cur||h.cur);
 const to=n=>field==='qty'?say(n)+'로':changedAmount(n,cur||h.cur);
 const input=document.createElement('input');
 input.inputMode='decimal';
 input.autocomplete='off';
 input.value=old??'';
 input.setAttribute('aria-label',button.getAttribute('aria-label'));
 button.hidden=true;
 button.after(input);
 const extra=document.createElement('tr');
 extra.className='edit-actions';
 const td=extra.insertCell();
 td.colSpan=4;
 td.innerHTML=`<p>${old==null?'':`지금 ${say(old)}. `}바깥을 누르면 저장됩니다.</p>${h?'<button class="remove">이 종목 빼기</button>':''}<button>취소</button>`;
 row.after(extra);
 /* 손가락이 이 단추에 닿으면 칸에서 벗어나도 저장하지 않는다 */
 let held=false;
 for(const b of $$('button',td)){
  b.onpointerdown=b.onmousedown=e=>{e.preventDefault();held=true};
  b.onpointercancel=b.onpointerleave=()=>{held=false};
  b.onclick=b.className==='remove'?()=>sendEdit(holdingEdit(h,was,null),button):closeDraft;
 }
 draft={close(){input.onblur=null;input.remove();extra.remove();button.hidden=false}};
 input.onkeydown=e=>{
  if(e.isComposing)return;
  if(e.key==='Escape'){e.preventDefault();closeDraft();button.focus()}
  if(e.key==='Enter'){e.preventDefault();input.blur()}
 };
 input.onblur=()=>{
  if(held)return;
  const text=input.value.trim(),n=decimal(text);
  if((n!=null&&n===old)||(old==null&&!text)){closeDraft();return openNext()}
  if(n==null||(!cur&&n<=0)){
   closeDraft();next=null;
   notice={id,text:cur?'0이나 0보다 큰 숫자를 넣어 주세요. 고치지 않았습니다.':'0보다 큰 숫자를 넣어 주세요. 고치지 않았습니다.'};
   return render();
  }
  const body=cur?{cash:{cur,was,now:n}}:holdingEdit(h,was,{...was,[field]:n});
  const big=cur&&!old&&n>=(cur==='USD'?1e5:1e8);      /* 앞 금액이 없으면 견줄 것이 없으니 큰돈일 때만 묻는다 */
  if(big||(old>0&&(n>=old*9.9||n<=old/9.9))){
   input.remove();button.hidden=false;next=null;
   td.innerHTML=`<p>${say(old)}${field==='qty'?'를':cur==='KRW'||h?.cur==='KRW'?'을':'를'} ${to(n)} 바꿀까요?</p><button>바꾸기</button><button>그대로 두기</button>`;
   const [yes,no]=$$('button',td);
   yes.onclick=()=>sendEdit(body,button);
   no.onclick=closeDraft;
   draft.ask=td;td.scrollIntoView({block:'nearest'});
  }else sendEdit(body,button);
 };
 focusEdit(input);
 extra.scrollIntoView({block:'nearest'});
}
function startAdd(button){
 if(locked())return;
 const raw=by[st.a].raw,form=document.createElement('div');
 button.hidden=true;
 button.after(form);
 draft={close(){form.remove();button.hidden=false}};
 form.innerHTML='<div class="edit-fields"><input type="search" placeholder="이름이나 티커" aria-label="이름이나 티커" autocomplete="off"><button>취소</button></div><div class="edit-options"></div>';
 const search=$('input',form),options=$('.edit-options',form);
 $('button',form).onclick=closeDraft;
 form.onkeydown=e=>{if(e.key==='Escape')closeDraft()};
 function choose(x){
  const existing=raw.holdings.find(h=>h.key.toUpperCase()===x.k.toUpperCase());
  if(existing){
   closeDraft();
   return startCell($$('[data-symbol]').find(r=>r.dataset.symbol===existing.key)?.querySelector('[data-cell="qty"]'));
  }
  const h={key:x.k,name:x.n||x.k,cur:x.cur};
  form.innerHTML=`<b>${escEdit(h.name)} · ${escEdit(h.key)}</b><div class="edit-fields"><label>수량(주)<input inputmode="decimal"></label><label>평단가${h.cur==='USD'?'($)':'(원)'}<input inputmode="decimal"></label><button>넣기</button><button>취소</button></div>`;
  const [q,p]=$$('input',form),[add,cancel]=$$('button',form);
  cancel.onclick=closeDraft;
  add.onclick=()=>{
   const qty=decimal(q.value),avg=decimal(p.value);
   if(!(qty>0))return focusEdit(q);
   if(p.value.trim()&&!(avg>0))return focusEdit(p);
   sendEdit(holdingEdit(h,null,{qty,avg}),button);
  };
  p.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)add.click()};
  q.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)focusEdit(p)};
  focusEdit(q);
 }
 search.oninput=()=>{
  const q=search.value.trim(),list=q?env.search(q).slice(0,5):[];
  if(/^[A-Za-z]{1,6}$/.test(q)&&!list.some(x=>x.k.toUpperCase()===q.toUpperCase())){
   const k=q.toUpperCase();
   list.push({k,n:k,cur:'USD',direct:true});
  }
  options.replaceChildren();
  for(const x of list){
   const b=document.createElement('button');
   b.textContent=x.direct?`${x.k} 직접 넣기 ($)`:`${x.n} · ${x.k}`;
   b.onclick=()=>choose(x);
   options.append(b);
  }
  if(list.length)options.scrollIntoView({block:'nearest'});
 };
 search.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing&&options.children.length===1)options.firstChild.click()};
 focusEdit(search);
}

const V={
today(){const co=D.all.co,F=['회사','AI·보안','반도체','바이오','지수','채권혼합','현금'],it={};
 D.A.forEach(a=>{const t=a.s.reduce((n,y)=>n+y.w,0);a.s.forEach(s=>{const k=it[s.id]??={id:s.id,fam:s.fam,nm:D.L.short?.[s.id]||s.nm,won:0,ac:[]};k.won+=a.won*s.w/t;if(s.fam==='현금')k.ac.push(a.name)})});
 const all=Object.values(it),nm={회사:'직접 산 회사','AI·보안':'AI·보안 ETF',반도체:'반도체 ETF',바이오:'바이오 ETF',채권혼합:'채권혼합 ETF',지수:all.filter(k=>k.fam==='지수').every(k=>/나스닥/.test(D.names[k.id]||k.nm))?'나스닥100':'지수 ETF',현금:'현금'};
 const G0=F.map(f=>{const L=all.filter(k=>k.fam===f).sort((p,q)=>q.won-p.won),w=L.reduce((n,k)=>n+k.won,0);return {f,nm:nm[f],won:w,w:w/D.S*100,L}}).filter(g=>g.won);
 const d=D.day,sg=v=>`<b class="${v<0?'dn':'up'}">${v<0?'−':'+'}${won(Math.abs(v))}</b>`,say=env.say(),fl=R0?fall():null,do1=say.buy||say.cls==='check'||say.cls==='stale',few=!D.now.length||!D.hold.length||!D.well.length;
 const when=(o,A)=>late(A)?'정하는 중':`${o.when||cn(A)[0]}에 결정`;
 const card=o=>{const A=by[o.go];return !A?'':A.stale?`<article><small class="dt">${A.name}</small><h3>${o.t.split(',')[0]}</h3><p>${A.name}의 보유가 바뀌어 이 물음을 내렸습니다. 새 보유로 다시 보고 있습니다.</p><div></div><p class="pk"><button class="sc" data-go="${o.go}">${A.name} 보기</button></p></article>`:`<article><small class="dt">${o.who||A.name}, ${when(o,A)}</small><h3>${o.t}</h3><p>${o.d}</p><div class="vs">${o.opts.map(p=>`<div><small>${p.n}</small><strong class="${/^−.*원/.test(p.v||'')?'dn':''}">${p.v||''}</strong><span>${p.d}</span></div>`).join('')}</div><p class="pk"><b>위원 의견</b> ${o.pick} <button class="sc" data-go="${o.go}">${A.name} 보기</button></p></article>`};
 const line=g=>`<p><i style="background:${dark(g.f)}"></i><b>${g.nm}</b><span>${won(g.won)}</span><em>${g.w.toFixed(1)}%</em></p>`,sub=g=>g.w<2||(g.L.length<2&&g.f!=='현금')?'':`<small>${g.f==='현금'?g.L[0].ac.join(', '):g.L.map((k,i)=>`<span class="nb lg"><i style="background:${shade(g,i)}"></i>${k.nm}</span>`).join('')}</small>`;
 const at=String(D.L.at||''),news=`${mdOf(at)}${+at.slice(11,13)<12?' 아침':''}까지의 소식`;
 return [`<div class="pg td"><section class="tl"><div class="sum"><h2 class="fx"><span>모든 계좌를 더하면</span><button class="sc" data-list>계좌별로 보기 ›</button></h2><strong>${won(D.S)}${eye()}</strong><p>하루 새 ${sg(d.won)} <span class="${d.won<0?'dn':'up'}">${d.pct==null?'':`(${pc(d.pct)})`}</span></p><p class="nt">주가로 ${sg(d.stock)}, 환율로 ${sg((Math.round(Math.abs(d.won)/1e4)*Math.sign(d.won)-Math.round(Math.abs(d.stock)/1e4)*Math.sign(d.stock))*1e4)}</p><p class="nt">산 값보다 ${sg(D.pl)}${d.rate?`, 1달러 ${Math.round(d.rate).toLocaleString()}원`:''}</p></div>
 ${R0?`<button class="rt0" data-tab="goal"><b><span>은퇴 목표 달성</span><span>${R0.done_pct}%</span></b><div class="pr"><i style="width:${Math.min(100,R0.done_pct)}%"></i></div><small>필요한 돈 가운데 지금까지 모은 몫입니다. 1년에 ${B0.rate}%씩 불리고 계속 넣으면 ${B0.start+Math.floor((B0.months+11)/12)}년 은퇴 뒤 매달 <span>${man(spendOf(real(grow(B0.rate,B0.add)[B0.months],B0.months)))}</span>, 목표 <span>${man(B0.need)}</span> ›</small></button>`:''}
 ${fl?`<button class="fall" data-fall><small>지난 1년의 최대 낙폭만큼 함께 내리면</small><span><b class="dn">−${eokF(fl.each)}</b> 달성률 ${fl.done}% ›</span></button>`:''}
 <div class="hd ru"><h2>담은 것</h2>${look('종류별')}</div>
 ${st.look?`<div class="fig" id="fig">${bars(co,14)}</div>${key}`:`<div class="fig" id="sun"></div><div class="fam">${[...G0.filter(g=>g.w>=2),...G0.filter(g=>g.w<2)].map(g=>`<div>${line(g)}${sub(g)}</div>`).join('')}</div>`}</section>
 ${D.old?watch(say,do1):`<div class="tr${few?' few':''}"><section class="tk4 ru r5"><h2>고민해 볼 것 <small>${do1?'':'오늘 주문할 것은 없습니다'}</small></h2>${do1?`<button class="todo ${say.cls}" data-order="1"><b>${say.h}</b><span>${say.p}</span></button>`:''}${D.now.length?D.now.map(card).join(''):`<article class="none"><h3>새 글을 쓰고 있습니다</h3><p>${D.old?'마지막으로 쓴 글이 오래되어 내렸습니다. ':''}비중과 금액은 지금 값 그대로입니다.</p></article>`}</section>
 ${D.hold.length?`<section class="ho ru"><div class="hh0"><h2>담은 것</h2><h2>생각해 볼 점</h2><h2>${news}</h2></div>${D.hold.map((h,i)=>`<button data-hold="${i}"><span class="a"><b>${h.nm}</b><small>전체의 ${h.w.toFixed(1)}%</small>${h.day==null?'':`<i class="${h.day<0?'dn':'up'}">${h.dl?`<s>${h.dl}</s> `:''}${pc(h.day)}</i>`}</span><span class="b">${h.q}</span><span class="c"><span class="xs">${h.sx||h.x}</span><span class="xl">${h.x}</span></span></button>`).join('')}</section>`:''}
 ${D.well.length?`<section class="we ru"><h2>잘하고 있는 점</h2>${D.well.map(w=>`<button ${w.go?`data-go="${w.go}"`:`data-tab="${w.tab}"`}><b>${w.t}</b><span>${w.d}</span></button>`).join('')}</section>`:''}</div>`}</div>`,
 ()=>{trim();if(!st.look){const b=$('#sun'),f=()=>sun(b,G0);f();ro?.disconnect();ro=new ResizeObserver(f);ro.observe(b)}}]},

account(){const a=by[st.a];
 if(cash(a))return emptyAccount(a);
 const c=calc(a),RK=c?.risk||{},secs=a.stale?[['calc','숫자로 본 새 구성']]:[['good','좋은 점'],['bad','아쉬운 점'],['risk','위험한 점 <small>예상 손실률</small>']];if(a.stale)a.calc=facts(a);
 const ks=[...a.s].sort((x,y)=>(RK[y.id]||0)-(RK[x.id]||0)||y.w-x.w),eng=a.stale?[...ks.slice(0,3).map(s=>({n:s.nm,ids:[s.id],d:''})),...(ks.length>3?[{n:'나머지',ids:ks.slice(3).map(s=>s.id),d:ks.slice(3).map(s=>s.nm).join(', ')}]:[])]:a.engine||[],sum=(ids,m)=>ids.reduce((s,t)=>s+(m[t]||0),0),W=Object.fromEntries(a.s.map(s=>[s.id,s.w]));
 const all={top:a.stale?{t:a.why0==='old'?'지금 값으로 계산했습니다':'보유가 바뀌었습니다',d:'비중, 흔들림, 과거 성과는 지금 구성으로 다시 계산한 값입니다. '+(a.why0==='old'?'좋은 점과 아쉬운 점은 오래된 글이라 내렸습니다.':'좋은 점과 아쉬운 점, 추천은 앞 구성으로 쓴 글이라 내렸습니다. 새로 쓰면 이 자리에 나옵니다.'),on:[],src:[],h:a.why0==='old'?'숫자로 본 계좌':'다시 분석하는 중'}:{...a.blind,h:'못 보셨을 것'}};
 secs.forEach(([k,h])=>(a[k]||[]).forEach((x,i)=>all[k+i]={...x,h}));eng.forEach((e,i)=>all['en'+i]={t:e.n,d:e.d||'',on:e.ids,src:[],h:'구성'});
 const cur=all[st.item]?st.item:'top',x=all[cur],on=(x.on||[]).filter(t=>W[t]),tot=n1(sum(on,W)),mx=Math.max(...eng.flatMap(e=>[sum(e.ids,W),sum(e.ids,RK)]));
 const ph=innerWidth<=640,xx=ph?all.top:x;
 const li=k=>`<div class="li">${a[k].map((_,i)=>`<button data-it="${k+i}" aria-pressed="${k+i===cur}"><span>${all[k+i].t}<small class="sd"><span class="xs">${one(all[k+i].d)}</span><span class="xl">${all[k+i].d}</span></small></span>${hit(all[k+i])||(k==='risk'?'<em class="no">폭 모름</em>':'')}</button>${ph&&k+i===cur?`<div class="ex"><p>${all[k+i].d}</p>${srcs(all[k+i].src)}</div>`:''}`).join('')}</div>`;
 return [`<div class="pg wr${st.look===2?' has-edit':''}">${rail()}<div class="acc an"><header class="say"><div>${st.from?`<button class="back" data-tab="today">‹ 오늘로</button>`:''}<small>${a.name}, ${won(a.won)}${a.pl!=null?`, 산 값보다 ${pc(a.pl)}`:''}${eye()}</small><h1>${a.stale?'지금 구성으로 다시 계산했습니다':a.title}</h1></div><p class="lead">${a.stale?'아래 숫자는 모두 지금 보유로 계산했습니다. 글로 쓴 분석은 새로 쓸 때까지 내려 둡니다.':a.lead}</p></header>
 <div class="bd">${editPanel(a,on)}
 <section class="ad"><div class="now r5 ru" aria-live="polite"><h2 class="fx"><span>${xx.h}</span><span class="cs">${(xx.on||[]).filter(t=>top?.has(t)).map(t=>coA(t,W[t]?nmOf(a)[t]:t,'sc')).join('')}${srcs(xx.src)}</span></h2><h3>${xx.t}</h3><p>${xx.d}</p></div>
 ${secs.map(([k,h])=>`<div class="ru${k==='calc'?' full':''}"><h2>${h}</h2>${li(k)}</div>`).join('')}
 <div class="ru en${a.stale?' full':''}"><h2>비중과 흔들림</h2>${eng.slice(0,7).map((e,i)=>`<button data-it="en${i}" aria-pressed="${'en'+i===cur}"><span>${e.n}</span><i><u style="width:${sum(e.ids,W)/mx*100}%"></u><u class="r" style="width:${sum(e.ids,RK)/mx*100}%"></u></i><b>${sum(e.ids,W).toFixed(0)}%<br>${sum(e.ids,RK).toFixed(0)}%</b></button>`).join('')}<p class="nt"><i class="k1"></i>비중 <i class="k2"></i>흔들림에서 차지하는 비율</p></div>
 <button class="lnk" data-tab="advice">이 계좌의 추천 보기 ›</button></section></div></div></div>`,
 ()=>{if(!st.look)draw($('#fig'),a.s,{on:on.length?on:null,mid:on.length?[tot+'<small style="font-size:.5em;color:inherit">%</small>',on.length>1?'강조한 종목 합계':a.s.find(s=>s.id===on[0]).nm]:[String(a.s.length),'종목'],pick:id=>{const k=Object.keys(all).filter(n=>(all[n]?.on||[]).includes(id));if(k.length){st.item=k[(k.indexOf(cur)+1)%k.length];render()}}})}]},

advice(){const a=by[st.a],e=engine(a),r0=e?null:env.orderOf(a.raw)?.r,rv=r0?.k==='stop'&&(r0.rec?.rows||[]).length?r0.line.replace(/[&<>]/g,c=>'&#'+c.charCodeAt(0)+';'):'';
 if(e)return e;
 if(cash(a))return wait(a);
 /* 정해 둔 추천이 있는데 내려 둔 것과 처음부터 쉬는 것을 가려 적는다 */
 if(a.stale)return [`<div class="pg wr">${rail()}<div class="acc"><header class="say"><div><small>${a.name}</small><h1>${rv?'추천을 잠시 내려 두었습니다':D.old?'계좌별 추천은 쉬고 있습니다':'추천을 다시 정하고 있습니다'}</h1></div><p class="lead">${rv?rv+' 다시 낼 수 있게 되면 추천 비중과 이유가 여기에 나옵니다. 아래는 지금 보유로 계산한 값입니다.':D.old?'금융 앱을 다시 짜는 동안 멈춰 두었습니다. 다시 켜기 전까지 새 추천은 나오지 않습니다. 아래는 지금 보유로 계산한 값입니다.':`${a.why0==='old'?'앞의 추천은 오래되어 내렸습니다.':'보유가 바뀌어 앞의 추천을 내렸습니다.'} ${meet(a)} 지금 보유를 기준으로 다시 정합니다.`}</p></header><div class="wait"><div class="fig" id="ring" style="height:100%;min-height:300px"></div><div class="now">${facts(a).map(f=>`<div class="ru" style="margin-bottom:18px"><h3>${f.t}</h3><p>${f.d}</p></div>`).join('')}<button class="lnk" data-tab="account">새 구성 분석 보기 ›</button></div></div></div></div>`,()=>draw($('#ring'),a.s,{mid:[String(a.s.length),'종목']})];
 if(!a.try)return view(a);
 const t=a.try,y=a.why,N=Object.fromEntries(t.s.map(s=>[s.id,s]));let O=[...a.s.map(s=>({...s,w2:N[s.id]?.w||0})),...t.s.filter(s=>!a.s.some(x=>x.id===s.id)).map(s=>({...s,w:0,w2:s.w}))];const ord=Object.keys(Round.FAM);O.sort((p,q)=>ord.indexOf(p.fam)-ord.indexOf(q.fam));
 const mv=s=>Math.abs(s.w2-s.w)>=1.2,on=O.filter(mv).map(s=>s.id),col=Object.fromEntries(Round.paint(O).map(s=>[s.id,s.c]));
 const c1=calc(a),c2=calc({s:t.s}),ok=c1?.R[1]&&c2?.R[1],rs=ok?[['1년 변동성',c1.vol,c2.vol,1],['최근 1년 수익률',c1.R[1].st.cum,c2.R[1].st.cum,0],['최대 낙폭',c1.R[1].st.mdd,c2.R[1].st.mdd,0]]:[],r1=v=>+v.toFixed(1);
 return [`<div class="pg wr">${rail()}<div class="acc rec"><header class="say"><div><small>${a.name}, ${late(a)?'정하고 있는':`${cn(a)[0]}에 정할`} 안입니다. 아직 주문하지 마세요${eye()}</small><h1>${a.ask}</h1></div><p class="lead">${t.line}</p></header>
 <div class="rb"><section class="rl0 ru"><div class="two"><div><h2>지금</h2><div class="fig" id="p1"></div></div><div><h2>이 안대로 하면</h2><div class="fig" id="p2"></div></div></div>
 <table class="mvt"><thead><tr><th></th><th>지금</th><th>이 안대로</th><th></th></tr></thead><tbody>${O.map(s=>`<tr class="${mv(s)?s.w2<s.w?'s':'b':'z'}"><td><i style="background:${col[s.id]}"></i>${coA(s.id,s.nm)}</td><td>${s.w?n1(s.w)+'%':'없음'}</td><td>${mv(s)?`<b>${s.w2?n1(s.w2)+'%':'없음'}</b>`:n1(s.w2)+'%'}</td><td>${mv(s)?`약 ${won(Math.round(Math.abs(s.w2-s.w)/100*a.won/1e5)*1e5)} ${s.w2<s.w?'팔기':'사기'}`:'그대로'}</td></tr>`).join('')}</tbody></table>${ok?'':noCalc}<table class="mvt res"${ok?'':' hidden'}><thead><tr><th>과거 1년에 대입하면</th><th>지금</th><th>이 안대로</th><th></th></tr></thead><tbody>${rs.map(([l,p,q,z])=>`<tr><td>${l}</td><td>${z?r1(p)+'%':pc(p)}</td><td><b>${z?r1(q)+'%':pc(q)}</b></td><td>${Math.abs(r1(p)-r1(q))<.1?'같음':`${Math.abs(r1(r1(q)-r1(p)))}%p ${z?(q<p?'덜 흔들림':'더 흔들림'):l==='최대 낙폭'?(q<p?'더 내림':'덜 내림'):(q<p?'낮아짐':'높아짐')}`}</td></tr>`).join('')}</tbody></table>${ok&&c1.R[1].off.length?`<p class="nt">수익률과 낙폭은 그때 시세가 없던 ${jo(c1.R[1].off.map(x=>nmOf(a)[x]).join(', '),'을','를')} 빼고 계산했습니다.</p>`:''}</section>
 <section class="ry"><div class="ru r5"><h2>위원 의견</h2><h3>${a.my}</h3>${a.myd?`<p class="md">${a.myd}</p>`:''}${chk(a)}</div><div class="ru ne"><h2>${a.why.h||'왜 필요한가'}</h2><p>${y.need}</p></div><ol>${y.r.map(r=>`<li><b>${r.t}</b><p>${r.d}</p></li>`).join('')}</ol>
 <div class="fl ru"${ok?'':' hidden'}><h2>과거 1년에 대입하면 <small>세로는 수익률</small></h2><div class="gc" id="fl"></div></div><dl class="ru">${y.if?`<dt>그대로 두면</dt><dd>${y.if}</dd>`:''}<dt>반대 이유</dt><dd>${y.anti}</dd><dt>${y.stopT||'이 안을 버릴 신호'}</dt><dd>${y.stop}</dd></dl>
 <p class="lk"><button class="sc" data-how="1">언제 어떻게 옮기나</button>${(a.split||[]).length?'<button class="sc" data-split="1">다른 의견</button>':''}<button class="sc" data-rule="1">추천이 바뀌는 방식</button>${srcs(t.why.src)}</p></section></div></div></div>`,
 ()=>{draw($('#p1'),O,{on,bare:1,mid:[String(a.s.length),'종목']});draw($('#p2'),O.map(s=>({...s,w:s.w2})),{on,bare:1,mid:[String(t.s.length),'종목']});if(ok)yearFig([['이 안대로',c2.R[1].me,'#43408a',3.5],['지금',c1.R[1].me,'#8d8a86',2]],c1.R[1].d)}]},

goal(){if(!R0)return ['<div class="pg gp"><header class="say"><div><h1>목표 자료를 불러오지 못했습니다</h1></div><p class="lead">은퇴 목표를 계산하는 자료가 아직 오지 않았습니다. 다음 갱신 때 다시 나옵니다.</p></header></div>',()=>{}];
 const M=B0.months,cp=G.copy,Y0=B0.start,yr=Y0+Math.floor((M+11)/12),B=GS(),gl=target(gs.need),run=g=>{const P=grow(g.rate,g.add),E=real(P[M],M);let i=0;while(i<481&&real(P[i]??(P[i]=P[i-1]*(1+g.rate/100)**(1/12)+(i>B0.from?g.add:0)),i)<target(g.need))i++;return {E,want:g.need,spend:spendOf(E),at:i,need:needRate(target(g.need),g.add,M)}},b=run(B),n=run(gs),ex={...B,rate:B.rate+2},same=JSON.stringify(gs)===JSON.stringify(B),[o1,o2,o3]=own(gs.need);
 const sl=(k,l,lo,hi,stp,f,e)=>`<div class="slw"><label class="sl"><span>${l}</span><b class="keep">${f(gs[k])}</b><input type="range" min="${lo}" max="${hi}" step="${stp}" value="${gs[k]}" data-g="${k}" aria-label="${l.replace(/<.*/,'')}"><s style="left:${(GS()[k]-lo)/(hi-lo)*100}%"></s></label>${e}</div>`;
 const when=i=>i>480?'닿지 않음':`${Y0+Math.floor((i+11)/12)}년 ${(i+11)%12+1}월`,df=(x,y,f,u)=>Math.abs(y-x)<u?'그대로':`<b class="${y>x?'more':'less'}">${f(Math.abs(y-x))} ${y>x?'늘어남':'줄어듦'}</b>`,mon=i=>i>=12?`${Math.floor(i/12)}년${i%12?' '+i%12+'개월':''}`:`${i}개월`;
 const cur=n,ds=Math.round(n.spend)-Math.round(b.spend),bump=(k,v)=>Math.round(run({...gs,[k]:gs[k]+v}).spend-n.spend),eR=bump('rate',1),eA=bump('add',50),mxE=Math.max(eR,eA,50),eq=Math.round(eR/eA*50/10)*10;
 const ef=(k,v,t,e)=>`<button class="ef" data-step="${k}:${v}"><i style="width:${e/mxE*46}%"></i><span>${t}</span><b>매달 <span>${e}만 원</span> ${k==='need'?'여유':'더'}</b></button>`;
 /* 막대 하나: 처음 계획까지는 진하게, 달라진 만큼은 초록(좋아짐)이나 빨강(나빠짐), 세로줄은 목표 */
 const gb=(l,val,dt,good,p,v,t,tl)=>{const c=x=>Math.max(0,Math.min(100,x*100)),lo=Math.min(c(p),c(v)),hi=Math.max(c(p),c(v));return `<div class="gb2"><p><span>${l}</span><b>${val}</b></p><div class="tr2"><i class="m" style="width:${lo}%"></i><i class="${good?'g':'r'}" style="left:${lo}%;width:${hi-lo}%"></i><u style="left:${c(t)}%"></u></div><p class="s"><em class="${same||!dt?'':good?'more':'less'}">${same||!dt?(same?'처음 계획':'처음 계획과 같음'):dt}</em><span>${tl}</span></p></div>`};
 const g0=2*target(B.need),at0=i=>Math.min(1,(i-M+121)/241),sgn=(x,f)=>Math.abs(x)<1?'':`${f(Math.abs(x))} ${x>0?'늘어남':'줄어듦'}`,left=Math.round(n.spend)-gs.need;
 const res=gb('은퇴 뒤 매달 쓸 수 있는 돈',`<span>${man(n.spend)}</span>`,ds?`매달 <span>${man(Math.abs(ds))}</span> ${ds>0?'더 씀':'덜 씀'}`:'',ds>=0,b.spend/B.need/2,n.spend/B.need/2,gs.need/B.need/2,`목표 <span>${gs.need}만 원</span>${left<0?`에 <span>${man(-left)}</span> 부족`:left>0?`보다 <span>${man(left)}</span> 많음`:'을 채움'}`)
 +gb(`${when(M)}까지 모이는 돈`,eok(n.E),sgn(n.E-b.E>500||b.E-n.E>500?n.E-b.E:0,eok),n.E>=b.E,b.E/g0,n.E/g0,gl/g0,`필요한 돈 ${eok(gl)}`)
 +gb('필요한 돈이 모이는 때',when(n.at),n.at===b.at?'':n.at>480||b.at>480?'처음 계획과 다름':`${mon(Math.abs(n.at-b.at))} ${n.at<b.at?'앞당겨짐':'늦어짐'}`,n.at<=b.at,at0(b.at),at0(n.at),at0(M),`은퇴 ${when(M)}`);
 return [`<div class="pg gp"><header class="say"><div><small>${cp.who}, 지금 ${won(R0.pool*1e4)}${eye()}</small><h1>${same?'지금대로면':'이렇게 바꾸면'} 은퇴 뒤 매달 <span>${man(n.spend)}</span></h1></div><p class="lead">${same?`목표인 매달 <span>${gs.need}만 원</span>에 <span>${Math.round(gs.need-n.spend)}만 원</span> 부족합니다. 1년에 ${B.rate}%, ${cp.addFrom}부터 매달 <span>${gs.add}만 원</span>으로 계산했습니다.`:`${ds?`처음 계획의 <span>${man(b.spend)}</span>보다 매달 <span>${man(Math.abs(ds))}</span> ${ds>0?'더':'덜'} 쓸 수 있습니다.`:'쓸 수 있는 돈은 처음 계획과 같습니다.'} 목표인 매달 <span>${gs.need}만 원</span>${n.spend>=gs.need-.5?'을 채웁니다.':`에는 <span>${Math.round(gs.need-n.spend)}만 원</span> 부족합니다.`}`} <b>금액은 모두 지금 돈의 가치</b>이고, 수익률은 계좌에 찍히는 1년 수익률입니다.${G.guess?.length?` ${G.guess.map(k=>by[k]?.name).filter(Boolean).join(', ')}의 현금은 아직 몰라 0원으로 계산했습니다.`:''}</p></header>
 <div class="gg"><section class="ru gc"><h2>${yr}년 은퇴까지 모이는 돈</h2><div class="c" id="gch"></div></section>
 <section class="gr"><div class="ru r5 gs"><h2 class="fx"><span>숫자를 바꿔 보기</span><button class="sc" data-g0="1">처음대로</button></h2><h3>수익률 1%p가 매달 <span>${eq}만 원</span> 더 넣는 것과 같습니다</h3>${sl('rate','1년 수익률',3,20,.1,v=>(+v).toFixed(1)+'%',ef('rate',1,'1%p 올리면',eR))}${sl('add',cp.addFrom+'부터 매달 넣는 돈',0,600,1,v=>v+'만 원',ef('add',50,'<span>50만 원</span> 더 넣으면',eA))}${sl('need','은퇴 뒤 매달 쓰고 싶은 돈',400,1200,10,v=>v+'만 원',ef('need',-50,'<span>50만 원</span> 줄이면',50))}</div>
 <div class="ru dif"><h2>${same?'지금 계획의 결과':'무엇이 달라지나'}</h2>${res}</div></section>
 <section class="ru gm"><h2>은퇴 뒤 매달 <span>${gs.need}만 원</span>은 어디서 나오나 <small>${cp.spansOf}</small></h2><div class="seg">${[o1,o2,o3].map((o,i)=>[cp.spans[i],o,R0.segments[i].pension]).map(([l,o,p])=>`<p><span>${l}</span><i><u style="flex:${o}">모은 돈 ${o}만</u>${p?`<u class="p" style="flex:${p}">연금 ${p}만</u>`:''}</i></p>`).join('')}</div><p class="nt">${cp.pension.replace('{p}',R0.segments[2].pension)} <button class="sc" data-as="1">계산한 방법</button></p></section>
 <section class="ru gk"><h2>${cp.kids} <small>${cp.kidsSub}</small></h2>${Object.keys(G.kid).map(k=>{const z=G.kid[k],m=by[k]?.name||'',y=+z.at.slice(0,4)-Y0;return `<button data-go="${k}"><b class="gh"><span>${m} ${z.done_pct}%</span><span>1년에 ${z.need_rate}% 필요</span></b><div class="pr"><i style="width:${z.done_pct}%"></i></div><small>1년 ${B.rate}%면 <span>${(z.pool*(1+B.rate/100)**y/1e4).toFixed(1)}억 원</span>.${z.with_gift?` ${cp.gift} ${z.with_gift}% 필요`:''}</small></button>`}).join('')}</section></div></div>`,
 ()=>{const bx=$('#gch'),dr=()=>{const W=bx.clientWidth,H=bx.clientHeight;if(!W)return;const z=Z(),L=same?[{r:5,a:gs.add},{r:12,a:gs.add},{r:gs.rate,a:gs.add,m:1}]:[{r:B.rate,a:B.add,b:1},{r:gs.rate,a:gs.add,m:1}],ln=L.map(l=>({...l,v:grow(l.r,l.a).map((v,i)=>real(v,i))})),mx=Math.max(gl*1.15,...ln.map(l=>l.v[M])),l0=52*z,r0=W-122*z,b0=H-26*z,X=i=>l0+(r0-l0)*i/M,Y=v=>10+(b0-10)*(1-v/mx),stp=mx>4e5?1e5:5e4;
  let s='';for(let v=0;v<=mx;v+=stp)s+=`<path d="M${l0} ${Y(v)}H${r0}" stroke="${v?'#e6e4e0':'#8d8a86'}"/><text x="${l0-8}" y="${Y(v)+5}" text-anchor="end">${hid?'':v/1e4+'억'}</text>`;
  {const f=Y0+1,k=W<520?2:5;for(let i=0;i<=k;i++){const q=Math.round(f+(yr-f)*i/k);s+=`<text x="${X(Math.min(M,(q-f)*12+1))}" y="${H-5}" text-anchor="${i===k?'end':i?'middle':'start'}">${q}</text>`}}
  s+=`<path d="M${l0} ${Y(gl)}H${r0}" stroke="#1a191d" stroke-width="2" stroke-dasharray="2 5"/><text class="e" x="${l0+8}" y="${Y(gl)-8}">${W<520?"목표":`매달 ${gs.need}만 원을 쓰려면`} ${eok(gl)}</text>`;
  ln.forEach(l=>{s+=`<path d="M${l.v.map((v,i)=>i%4&&i!==M?'':X(i).toFixed(1)+' '+Y(v).toFixed(1)).filter(Boolean).join('L')}" fill="none" stroke="${l.m?'#43408a':'#a3a1a8'}" stroke-width="${l.m?4:2}"/>`});
  if(!same){const [p,m]=ln,up=m.v[M]>=p.v[M],id=[...Array(Math.ceil((M+1)/4))].map((_,i)=>Math.min(M,i*4)).concat(M),pt=(L,i)=>X(i).toFixed(1)+' '+Y(L.v[i]).toFixed(1);s=`<path d="M${id.map(i=>pt(m,i)).join('L')}L${[...id].reverse().map(i=>pt(p,i)).join('L')}Z" fill="${up?'#0b8a4b':'#c0261c'}" opacity=".16"/>`+s;const df=Math.abs(m.v[M]-p.v[M]);if(df>4000&&!hid){const rc=m.v.findIndex(v=>v>=gl),c=rc>112?rc-20:158,gp=Math.abs(Y(m.v[c])-Y(p.v[c]));const T=(up?'+':'−')+eok(df),w2=T.length*7.2*z,hi=up?m:p,lw=up?p:m,di=w2/(X(1)-X(0)),bad=i=>{const l=Math.max(0,Math.round(i-di)),r=Math.min(M,Math.round(i+di)),t=Y(hi.v[l]),q=Y(lw.v[r]),y=(t+q)/2;return q-t<26*z||Math.abs(y-Y(gl))<16*z||(rc>0&&Math.abs(X(rc)-X(i))<w2+8)?0:y};let c1=0,y1=0;for(let i=Math.floor(M-di-2);i>M/2&&!y1;i-=2){y1=bad(i);c1=i}if(y1)s+=`<text x="${X(c1)}" y="${y1+7}" text-anchor="middle" class="big" style="fill:${up?'#087040':'#c0261c'}">${up?'+':'−'}${eok(df)}</text>`}}
  ln.forEach((l,k)=>{const i=l.v.findIndex(v=>v>=gl);if(i>0&&(l.m||!same)){const a=(i+11)%12+1,y0=Y0+Math.floor((i+11)/12);s+=`<circle cx="${X(i)}" cy="${Y(gl)}" r="${l.m?7:5}" fill="${l.m?'#43408a':'#8d8a86'}" stroke="#fff" stroke-width="2"/>`;if(l.m&&W>520)s+=`<path d="M${X(i)} ${Y(gl)+8}V${b0}" stroke="#43408a" stroke-dasharray="3 4"/><text class="e" x="${X(i)-8}" y="${b0-10}" text-anchor="end">${y0}년 ${a}월에 채움</text>`}});
  const E=ln.map(l=>({l,y:Y(l.v[M]),h:38*z}));Round._spread(E,0,b0,2);E.forEach(e=>{const m=e.l.m;s+=`<text class="${m?'e':''}" x="${r0+8}" y="${e.y-4*z}">${same?`연 ${e.l.r}%면`:m?'바꾼 뒤':'처음 계획'}</text><text class="${m?'e':''}" x="${r0+8}" y="${e.y+14*z}">${eok(e.l.v[M])}</text>`});
  bx.innerHTML=`<svg width="${W}" height="${H}" role="img" aria-label="은퇴까지 모이는 돈">${s}</svg>`;veil(bx)};dr();ro?.disconnect();ro=new ResizeObserver(dr);ro.observe(bx)}]},

score(){const P=D.perf;if(!P)return ['<div class="pg pf"><header class="say"><div><h1>성적 자료를 불러오지 못했습니다</h1></div><p class="lead">비교 자료는 한국 장이 끝난 뒤 새로 계산됩니다.</p></header></div>',()=>{}];const L=P.l,me=L[0],g=[['내 계좌',['me','acc']],['추천과 모델 포트',['port']],['시장',['bench']]],nm=l=>l.id==='all'?`투자한 ${NUMK[P.n]||P.n} 계좌`:l.n,far=P.days.length-1<63,d0=mdOf(P.days[0]),d9=mdOf(P.days.at(-1));
 const AC=['#935f2b','#c98b3f','#6b4119','#b26b5a','#a08b5b','#7d6a58','#8f7a2f','#5c4a3a','#c2a27a'],col={...Object.fromEntries(L.filter(l=>l.k==='acc').map((l,i)=>[l.id,AC[i%9]])),all:'#1a191d',atk:'#8a2f6e',alr:'#b8699f',def:'#7672b8',ret:'#43408a',SPY:'#77747a',QQQ:'#0f6a78'};
 const sel=L.filter(l=>st.on.has(l.id)),rows=[...sel].sort((a,b)=>b.pct-a.pct);
 return [`<div class="pg pf"><header class="say"><div><small>${d0}부터 ${d9}까지, 원화 기준</small><h1>${versus(L).h}</h1></div><p class="lead">${P.days.length-1}거래일 기록${far?'이라 어느 쪽이 나은지는 아직 말하기 이릅니다.':'입니다.'} ${P.out?`현금 계좌 ${['','하나는','둘은','셋은','넷은'][P.out]||P.out+'개는'} 뺐고, `:''}미국 주식은 한국 장이 끝난 때 기준이라 전날 종가입니다.${P.late?` 그 뒤의 종가가 아직 다 들어오지 않아 ${d9}까지만 견줍니다.`:''}</p></header>
 <div class="pg2"><div class="ck">${g.map(([h,ks])=>`<div class="ru"><h2>${h}</h2>${ks.includes('port')?`<button disabled><i></i><span>추천대로 샀다면<br><small>${recStart()}</small></span></button>`:''}${L.filter(l=>ks.includes(l.k)).map(l=>`<button data-l="${l.id}"${l.k==='port'?' data-m="1"':''} aria-pressed="${st.on.has(l.id)}" style="--c:${col[l.id]}"><i></i>${nm(l)}</button>`).join('')}</div>`).join('')}</div>
 <div class="ch ru"><h2>첫날을 0으로 놓은 수익률</h2><div class="c" id="ch"></div></div>
 <div class="tb ru r5"><h2>선택한 것 비교</h2><table><thead><tr><th>이름</th><th>수익률</th><th>최대 낙폭</th></tr></thead><tbody>${rows.map(l=>`<tr><td><i style="background:${col[l.id]}"></i>${nm(l)}</td><td><b>${pc(l.pct)}</b></td><td>${pc(l.dd)}</td></tr>`).join('')}</tbody></table><div class="ru"><h2>가로는 가장 많이 내린 폭, 세로는 수익률</h2><div class="sq" id="sq"></div></div><p class="cl">${versus(L).p}</p></div></div></div>`,
 ()=>{const b=$('#ch'),dr=()=>{const W=b.clientWidth,H=b.clientHeight;if(!W)return;const z=Z(),rgt=(W<520?98:150)*z,l0=40*z,t0=14,b0=H-30*z,vs=sel.flatMap(l=>l.line),hi=Math.ceil(Math.max(2,...vs)/2)*2,lo=Math.floor(Math.min(0,...vs)/2)*2,n=P.days.length,X=i=>l0+(W-rgt-l0)*i/(n-1),Y=v=>t0+(b0-t0)*(hi-v)/(hi-lo),stp=hi-lo>8?4:2;
  let s='';for(let v=Math.ceil(lo/stp)*stp;v<=hi;v+=stp)s+=`<path d="M${l0} ${Y(v)}H${W-rgt}" stroke="${v?'#e6e4e0':'#8d8a86'}"/><text x="${l0-8}" y="${Y(v)+5}" text-anchor="end">${(v+'').replace('-','−')}%</text>`;
  P.days.forEach((d,i)=>{if(i%(W<520?4:2)===0)s+=`<text x="${X(i)}" y="${H-6}" text-anchor="${i?'middle':'start'}">${+d.slice(5,7)}/${+d.slice(8)}</text>`});
  sel.forEach(l=>s+=`<path d="M${l.line.map((v,i)=>X(i).toFixed(1)+' '+Y(v).toFixed(1)).join('L')}" fill="none" stroke="${col[l.id]}" stroke-width="${l.id==='all'?4:2.25}" stroke-linejoin="round"/>`);
  const E=sel.map(l=>({l,y:Y(l.line[n-1]),h:19*z}));Round._spread(E,0,b0+6,2);E.forEach(e=>s+=`<path d="M${X(n-1)+4} ${Y(e.l.line[n-1])}L${X(n-1)+15} ${e.y}" stroke="${col[e.l.id]}" stroke-width="1.5"/><text class="e" x="${X(n-1)+19}" y="${e.y+5}">${W<520?nm(e.l).replace(/ \(.*| 포트|투자한 /,''):nm(e.l)}</text>`);
  b.innerHTML=`<svg width="${W}" height="${H}" role="img" aria-label="${sel.map(l=>nm(l)+' '+pc(l.pct)).join(', ')}">${s}<path id="cr" stroke="#1a191d" stroke-width="1"/></svg>`;
  b.onpointermove=e=>{const x=e.clientX-b.getBoundingClientRect().left,i=Math.max(0,Math.min(n-1,Math.round((x-l0)/(W-rgt-l0)*(n-1))));$('#cr').setAttribute('d',`M${X(i)} ${t0}V${b0}`);let t=$('.tip',b);if(!t){t=document.createElement('div');t.className='tip';b.append(t)}t.innerHTML=`${+P.days[i].slice(5,7)}월 ${+P.days[i].slice(8)}일<br>`+rows.map(l=>`${nm(l)} ${pc(l.line[i])}`).join('<br>');t.style.top=t0+'px';t.style.left=(X(i)>W/2?X(i)-t.offsetWidth-10:X(i)+10)+'px'};b.onpointerleave=()=>{$('.tip',b)?.remove();$('#cr')?.removeAttribute('d')}};
  const sq=()=>{const b=$('#sq');if(!b)return;const stepOf=r=>[1,2,4,5,10,20].find(x=>r/x<=4.5)||25,ds=stepOf(Math.max(...L.map(l=>-l.dd))),ps=stepOf(Math.max(1,...L.map(l=>l.pct))-Math.min(0,...L.map(l=>l.pct))),dmx=Math.max(...L.map(l=>-l.dd))*1.12||1,pmx=Math.max(1,...L.map(l=>l.pct))*1.1,pmn=Math.min(0,...L.map(l=>l.pct))*1.1,tick=(a,b,s)=>{const o=[];for(let v=Math.ceil(a/s)*s;v<=b;v+=s)o.push(v);return o},W=b.clientWidth,H=b.clientHeight,z=Z(),l0=44*z,b0=H-24*z,X=v=>l0+8+(W-l0-24)*(-v)/dmx,Y=v=>14+(b0-14)*(pmx-v)/(pmx-pmn);
  let s=tick(pmn,pmx,ps).map(v=>`<path d="M${l0} ${Y(v)}H${W}" stroke="${v?'#e6e4e0':'#8d8a86'}"/><text x="${l0-6}" y="${Y(v)+5}" text-anchor="end">${v}%</text>`).join('')+tick(ds,dmx,ds).map(v=>`<text x="${X(-v)}" y="${H-4}" text-anchor="middle">−${v}%</text>`).join('');
  /* 고른 점이 회색 점의 흰 테두리에 가리지 않게 나중에 그린다 */
  [...L].sort((a,b)=>st.on.has(a.id)-st.on.has(b.id)).forEach(l=>{const o=st.on.has(l.id);s+=`<circle cx="${X(l.dd)}" cy="${Y(l.pct)}" r="${o?7:4}" fill="${o?col[l.id]:'#d5d3cf'}" stroke="#fff" stroke-width="2"><title>${nm(l)} 수익 ${pc(l.pct)}, 낙폭 ${pc(l.dd)}</title></circle>`});b.innerHTML=`<svg width="${W}" height="${H}" role="img" aria-label="가로는 최대 낙폭, 세로는 수익률">${s}</svg>`};
  const both=()=>{dr();sq()};both();ro?.disconnect();ro=new ResizeObserver(both);ro.observe(b)}]}
};
let ro;
/* 현금뿐인 계좌: 권고 포트가 정해졌으면 그 원, 아니면 정해지는 날과 고르는 조건. 다 사면 a.s가 바뀌어 다른 계좌와 같은 화면이 된다 */
const recStart=()=>{const d=D.A.map(a=>a.ap?.perf?.start).filter(Boolean).sort()[0];if(D.old)return '추천이 쉬는 동안은 그리지 않습니다';return d?(D.perf?.days.at(-1)<d||D.perf?.late?`${mdOf(d)} 종가가 들어오면 그립니다`:`${mdOf(d)}부터 그립니다`):'추천이 정해지면 그립니다'};
/* 내 계좌와 공격형 포트를 견준 말. 숫자가 비슷하면(0.3%포인트 안) 비슷하다고 말한다 */
const versus=L=>{const m=L[0],k=L.find(l=>l.id==='atk');if(!k)return{h:`${pc(m.pct)} 수익, 최대 낙폭 ${pc(m.dd)}`,p:''};const u=m.pct-k.pct,w=k.dd-m.dd,q=v=>Math.abs(v)<.3?0:Math.abs(v)<1.5?1:2,big=['','조금 ',''];
 return{h:`공격형${q(u)||q(w)?'보다':'과'} ${q(u)?`${big[q(u)]}${u>0?'더':'덜'} 벌고`:'비슷하게 벌고'} ${q(w)?`${big[q(w)]}${w>0?'더':'덜'} 흔들림`:'비슷하게 흔들림'}`,p:`수익은 공격형 ${pc(k.pct)}${q(u)?`보다 ${big[q(u)]}${u>0?'높았습니다':'낮았습니다'}`:'와 비슷했습니다'}. 최대 낙폭은 ${pc(m.dd)}로 공격형 ${pc(k.dd)}${q(w)?`보다 ${big[q(w)]}${w>0?'컸습니다':'작았습니다'}`:'와 비슷했습니다'}.${D.perf.days.length-1<63?` ${D.perf.days.length-1}거래일뿐이라 우열을 말하기에는 이릅니다.`:''}`}};
/* 선그래프 하나. L = [{n 이름, e 끝 값, c 색, w 굵기, v 값}], o = {st 눈금 간격, lo, hi, x 가로 글자, f 눈금 글자, goal 목표선, gt 그 글자} */
const lines=(b,L,o)=>{const W=b.clientWidth,H=b.clientHeight;if(!W||!H)return;const z=Z(),l0=50*z,r0=W-(W<420?96:118)*z,b0=H-26*z,n=L[0].v.length,all=L.flatMap(l=>l.v).concat(o.goal||[]),hi=o.hi||Math.max(...all)*1.08,lo=o.lo??0,X=i=>l0+(r0-l0)*i/(n-1),Y=v=>12+(b0-12)*(hi-v)/(hi-lo);
 let s='';for(let v=Math.ceil(lo/o.st)*o.st;v<=hi;v+=o.st)s+=`<path d="M${l0} ${Y(v)}H${r0}" stroke="${Math.abs(v)<1e-9?'#8d8a86':'#e6e4e0'}"/><text x="${l0-8}" y="${Y(v)+5}" text-anchor="end">${o.f(v)}</text>`;
 o.x.forEach(([i,t])=>s+=`<text x="${X(i)}" y="${H-5}" text-anchor="${i===0?'start':i===n-1?'end':'middle'}">${t}</text>`);
 if(o.goal)s+=`<path d="M${l0} ${Y(o.goal)}H${r0}" stroke="#1a191d" stroke-width="2" stroke-dasharray="2 5"/><text class="e" x="${l0+8}" y="${Y(o.goal)-8}">${o.gt}</text>`;
 L.forEach(l=>s+=`<path d="M${l.v.map((v,i)=>X(i).toFixed(1)+' '+Y(v).toFixed(1)).join('L')}" fill="none" stroke="${l.c}" stroke-width="${l.w}" stroke-linejoin="round"/>`);
 const E=L.map(l=>({l,y:Y(l.v[n-1]),h:38*z}));Round._spread(E,0,b0+8,2);E.forEach(({l,y})=>s+=`<text class="e" x="${r0+8}" y="${y-3*z}" style="fill:${l.c}">${l.n}</text><text x="${r0+8}" y="${y+15*z}">${l.e}</text>`);
 b.innerHTML=`<svg width="${W}" height="${H}" role="img" aria-label="${L.map(l=>l.n+' '+l.e).join(', ')}">${s}</svg>`;veil(b)};
const yearFig=(L,d)=>{const b=$('#fl');if(!b)return;const box=b.parentNode,f=()=>{box.style.visibility=box.clientHeight<118?'hidden':'';if(box.clientHeight<118)return;const n=Math.min(d.length,...L.map(l=>l[1].length)),V=L.map(l=>l[1].slice(0,n).map(v=>(v-1)*100)),A=V.flat(),lo=Math.floor(Math.min(...A)/10)*10,hi=Math.ceil(Math.max(...A)/10)*10;lines(b,L.map((l,i)=>({n:l[0],e:pc(V[i][n-1]),c:l[2],w:l[3],v:V[i]})),{st:hi-lo>50?20:10,lo,hi,x:(innerWidth<=640?[0,1]:[0,.5,1]).map(t=>{const i=Math.round(t*(n-1));return [i,`${Math.floor(d[i]/1e4)}.${Math.floor(d[i]/100)%100}`]}),f:v=>String(v).replace('-','−')+'%'})};f();ro?.disconnect();ro=new ResizeObserver(f);ro.observe(box)};
/* 현금 계좌가 견줄 것: 목표 금액이 있는 계좌는 거기까지의 길, 나머지는 지수의 최근 1년 */
const road=a=>{const z=G.kid?.[a.id];
 if(z){const y1=+z.at.slice(0,4),y0=B0?.start||new Date(env.now()).getFullYear(),y=y1-y0,r=B0?.rate||8,[gm,gy]=B0?.gift||[],g=(q,gift)=>[...Array(y+1)].map((_,i)=>z.pool*(1+q/100)**i+(gift&&i>=gy?gm*(1+q/100)**(i-gy):0)),A=g(z.need_rate),B=g(r),C=gm&&z.with_gift?g(r,1):null;
  return {h:(G.copy?.road||'{y}년에 {g}까지').replace('{y}',y1).replace('{g}',won(z.goal*1e4)),f:b=>lines(b,[{n:`1년 ${z.need_rate}%`,e:eok(A[y]),c:'#43408a',w:4,v:A},...(C?[{n:`${r}%, 증여 포함`,e:eok(C[y]),c:'#935f2b',w:2.5,v:C}]:[]),{n:`1년 ${r}%`,e:eok(B[y]),c:'#77747a',w:2,v:B}],{st:z.goal/4,goal:z.goal,gt:`목표 ${won(z.goal*1e4)}`,x:[[0,y0],[Math.round(y/2),y0+Math.round(y/2)],[y,y1]],f:v=>hid?'':v?(v/1e4).toFixed(1)+'억':'0'})}}
 const r=PXS&&calc({s:[{id:'QQQ',w:100,fam:'지수'}]})?.R[1];if(!r)return null;
 const m=v=>v.map(x=>(x-1)*100),q=m(r.bench.QQQ.v),p=m(r.bench.SPY.v),k=r.d.length,x=(innerWidth<=640?[0,1]:[0,.33,.66,1]).map(t=>{const i=Math.round(t*(k-1));return [i,`${Math.floor(r.d[i]/1e4)}.${Math.floor(r.d[i]/100)%100}`]}),all=[...q,...p],lo=Math.floor(Math.min(...all)/10)*10,hi=Math.ceil(Math.max(...all)/10)*10;
 return {h:'이겨야 할 QQQ, 최근 1년',f:b=>lines(b,[{n:'QQQ',e:pc(q[k-1]),c:'#0f6a78',w:3.5,v:q},{n:'S&P500',e:pc(p[k-1]),c:'#77747a',w:2,v:p}],{st:10,lo,hi,x,f:v=>String(v).replace('-','−')+'%'})}};
function wait(a){const c=(G.want||{})[a.id]||[],w=G.when||[],o=env.orderOf(a.raw),bd=o?.r?.rec?.buy_day,buy=G.buy||[],R=road(a),L=late(a),[day,,part]=cn(a),row=([t,d,e])=>`<dt>${t}</dt><dd><span>${d.replace('{day}',mdOf(bd)||'정해지면 알려 드림,')}${e?`<small>${e}</small>`:''}</span></dd>`;
 return [`<div class="pg wr">${rail()}<div class="acc"><header class="say"><div>${st.from?`<button class="back" data-tab="today">‹ 오늘로</button>`:''}<small>${a.name}, 현금 ${won(a.won)}${eye()}${cashEntry(a)}</small><h1>${D.old?'계좌별 추천은 쉬고 있습니다':L?'추천 포트를 정하고 있습니다':`추천은 ${day}${part?' '+part:''}에 나옵니다`}</h1></div><p class="lead">${D.old?"새 추천은 다시 켜기 전까지 나오지 않습니다.":"말씀하신 조건으로 종목과 비중을 고르고 있습니다. 아직 주문하지 마세요."} 현금을 다 쓰시면 이 자리가 계좌 분석으로 바뀝니다.</p></header>
 <div class="wait wt2"><div>${R?`<h2 class="ru">${R.h}</h2>`:''}<div class="fig gc" id="ring"></div>${w.length&&!L?`<h2 class="ru">정해지는 순서</h2><div class="stp">${w.map(([d,t])=>`<p><b>${d}</b><span>${t}</span></p>`).join('')}</div>`:o?.r?.line?`<p class="nt">${o.r.line}</p>`:''}</div><div class="ru r5">${c.length?`<h2>고르는 조건</h2><dl>${c.map(row).join('')}</dl>`:''}${buy.length?`<h2 class="ru by0">사실 때</h2><dl>${buy.map(row).join('')}</dl>`:''}<p class="lk"><button class="sc" data-rule="1">추천이 바뀌는 방식</button>${a.id in (G.kid||{})?`<button class="sc" data-tab="goal">${won(G.kid[a.id].goal*1e4)} 목표 보기</button>`:''}</p></div></div></div></div>`,
 ()=>{const b=$('#ring');if(!R)return draw(b,a.s,{bare:1,mid:['현금',won(a.won)]});const f=()=>R.f(b);f();ro?.disconnect();ro=new ResizeObserver(f);ro.observe(b)}]}
const close='<div class="f"><span></span><button data-x>닫기</button></div>';
const DLG={
 how:a=>`<small>${a.name}, 검토 중인 안</small><h3>언제 어떻게 옮기나</h3><p>${a.try.how}</p><p>이 안에 대한 확신은 100점에 ${a.try.conf}점입니다. 정해지기 전에는 주문하지 마세요.</p>`,
 split:a=>`<small>${a.name}</small><h3>다른 의견</h3>${a.split.map(s=>`<p><b>${s.who}</b> ${s.say} ${s.why}<br><b>따르지 않은 이유</b> ${s.not}</p>`).join('')}`,
 rule:()=>`<small>모든 계좌에 같은 방식</small><h3>추천은 이럴 때만 바뀝니다</h3><div class="stp">${G.rule.map(([d,t])=>`<p><b>${d}</b><span>${t}</span></p>`).join('')}</div>`,
 as:()=>`<small>${B0.start}년 물가 기준</small><h3>은퇴 목표를 계산한 방법</h3><div class="stp">${G.how.map(([d,t])=>`<p><b>${d}</b><span>${t}</span></p>`).join('')}</div>`};
const listDlg=()=>`<small>${D.asof}</small><h3>계좌별로 보기</h3><div class="lst">${D.A.map(a=>`<button data-go="${a.id}">${mini(a,38)}<b>${a.name}</b><span>${won(a.won)}</span><i class="${a.dayp<0?'dn':'up'}">${a.dayp!=null?pc(a.dayp):'<small>현금</small>'}</i></button>`).join('')}</div>`;
/* 담은 것 하나: 어느 계좌에 얼마나, 소식, 생각해 볼 점, 기업 자리 */
const holdDlg=h=>{const A=D.A.map(a=>({a,w:a.s.filter(s=>h.t.includes(s.id)).reduce((t,s)=>t+s.w,0)})).filter(x=>x.w);const m=Math.max(...A.map(x=>x.w));return `<small>전체 돈의 ${h.w.toFixed(1)}%${h.co&&h.w-h.big>.25?`, 직접 산 ${h.big.toFixed(1)}%와 ETF 속 ${(h.w-h.big).toFixed(1)}%`:''}</small><h3>${h.nm}</h3><p>${h.x}</p><p><b>생각해 볼 점</b><br>${h.q}</p><div class="mdl">${A.map(({a,w})=>`<p><span>${a.name}</span><i><u style="width:${w/m*100}%"></u></i><b>${n1(w)}%</b></p>`).join('')}</div><p class="lk">${h.cos.map(t=>coA(t,(D.all.co.find(c=>c.t===t)||{n:D.names[t]||t}).n+' TOP100','sc')).join('')}${srcs(h.src)}</p>`};
const model=m=>{const x=D.model[m],mx=Math.max(...x.s.map(s=>s.w));return `<small>${x.at}</small><h3>${x.name}</h3><p>${x.d}</p><div class="mdl">${x.s.map(s=>`<p><span>${s.n} <small>${s.t}</small></span><i><u style="width:${s.w/mx*100}%"></u></i><b>${s.w}%</b></p>`).join('')}</div>${x.chg?`<p>${x.chg}</p>`:''}`};

const M0=()=>$('#main'),phone=()=>innerWidth<=640;
function render(keep){
 if(draft)return;
 const [h,f]=V[st.tab](),m=M0(),y=m.scrollTop,scroll=$('.edit-scroll')?.scrollTop||0;
 m.innerHTML=h;f();veil(m);
 if(keep!==0){
  m.scrollTop=y;
  const table=$('.edit-scroll');
  if(table)table.scrollTop=scroll;
 }
 const c=$('.rail [aria-current]');
 if(c&&phone())c.parentNode.scrollLeft=c.offsetLeft-40;
}
/* 시세가 바뀔 때(5초): 틀이 같으면 바뀐 글자와 속성만 갈아 끼운다. 그래프는 비중이 0.1%포인트 넘게 바뀌었을 때만 다시 그린다 */
const CH='.fig,.c,.sq,.fl';
function patch(o,n){if(o.nodeType!==n.nodeType||o.nodeName!==n.nodeName)return false;if(o.nodeType===3){if(o.data!==n.data)o.data=n.data;return true}if(o.nodeType!==1)return true;
 if(o.matches(CH))return true;if(o.childNodes.length!==n.childNodes.length)return false;for(const k of o.getAttributeNames())if(!n.hasAttribute(k))o.removeAttribute(k);for(const k of n.getAttributeNames())if(o.getAttribute(k)!==n.getAttribute(k))o.setAttribute(k,n.getAttribute(k));for(let i=0;i<o.childNodes.length;i++)if(!patch(o.childNodes[i],n.childNodes[i]))return false;return true}
const shape=()=>JSON.stringify([st,D.A.map(a=>a.s.map(s=>[s.id,n1(s.w)])),!!PXS,hid,innerWidth<=640]);let drawn='';
function tick(){if(locked()||M0().matches(':active')||$('input:active'))return;const [h,f]=V[st.tab](),t=document.createElement('div');t.innerHTML=h;veil(t);const m=M0(),k=shape();if(k!==drawn||m.childNodes.length!==t.childNodes.length||![...m.childNodes].every((o,i)=>patch(o,t.childNodes[i]))){render();drawn=k;even()}}
const shut=()=>{const g=$('#src');if(g.open)g.close()};
const go=(tab,a)=>{if(a)st.a=a;if(tab===st.tab){show(tab);return}env.go(tab)};
function show(tab,a){
 if(tab!==st.tab||$('.rail [aria-current]')?.dataset.a!==(a||st.a)){closeDraft();notice=null}
 if(st.look===2&&(tab!=='account'||!by[a||st.a]?.raw.server))st.look=0;
 st.tab=V[tab]?tab:'today';if(a&&by[a])st.a=a;st.item=null;shut();render(0);even();drawn=shape();M0().scrollTop=0;if(phone())root.host.scrollTop=0}
const open=(h,w)=>{const g=$('#src');g.innerHTML=h;g.className=w||'';veil(g);if(!g.open)g.showModal();g.scrollTop=0;g.tabIndex=-1;g.focus()};
root.addEventListener('click',e=>{const g=$('#src');if(e.target===g)return g.close();const r=e.target.closest('[data-past]');if(r)return open(pastDlg(by[st.a],r.dataset.past),'wide');if(e.target.closest('[data-fall]'))return open(fallDlg(),'wide');
 const b=e.target.closest('button,path[data-id]');if(!b)return;const d=b.dataset;
 if(d.look==='0'&&draft?.ask)return draft.ask.scrollIntoView({block:'center'});
 if(d.cell)return startCell(b);
 if('add' in d)return startAdd(b);
 if(d.undo){if(!locked())sendEdit({undo:d.undo},b);return}
 if(d.id&&b.closest('.keys')&&st.tab==='account'&&!st.look&&by[st.a].raw.server){
  st.look=2;render();
  const row=$$('[data-symbol]').find(x=>x.dataset.symbol===d.id)||$('[data-currency]');
  const cell=$('[data-cell]',row);
  cell.focus({preventScroll:true});cell.scrollIntoView({block:'center'});
  return;
 }
 if(d.order){shut();return env.order(d.order==='1'?null:d.order)}if(d.reason){shut();return env.reason(d.reason)}
 if(d.tab){st.from=null;go(d.tab)}else if(d.go){st.from=1;st.look=0;go('account',d.go)}else if(d.a){st.from=null;go(st.tab,d.a)}
 else if(d.it){closeDraft();st.item=d.it;st.look=0;render()}else if(d.look){closeDraft();notice=null;st.look=+d.look;render()}else if(d.l){const on=st.on.has(d.l);if(d.m&&!d.off){st.on.add(d.l);render();if(D.model[d.l])open(model(d.l)+`<div class="f"><button data-l="${d.l}" data-m="1" data-off="1">그래프에서 빼기</button><button data-x>닫기</button></div>`)}else{on?st.on.size>1&&st.on.delete(d.l):st.on.add(d.l);shut();render()}}
 else if('hide' in d){closeDraft();if(notice?.veil)notice=null;hid=!hid;env.hide(hid);render();$('.eye')?.focus()}
 else if('list' in d)open(listDlg()+close)
 else if('days' in d)open(daysDlg()+close)
 else if('cosall' in d)open(cosAll()+close)
 else if(d.cos){const c=D.watch?.all.find(x=>x.t===d.cos);if(c)open(cosDlg(c)+close,'wide')}
 else if(d.hold)open(holdDlg(D.hold[d.hold])+close,'wide')
 else if(d.g0){gs=GS();tune()}
 else if(d.step){const [k,v]=d.step.split(':'),r=$(`[data-g="${k}"]`);gs[k]=Math.max(+r.min,Math.min(+r.max,+(gs[k]+ +v).toFixed(1)));tune()}
 else if(d.src){const s=D.src[d.src];if(s)open(`<small>${s[1]}</small><h3>${s[0]}</h3><p>${s[2]}</p><div class="f">${s[3]?`<a href="${s[3]}" target="_blank" rel="noopener">자료 열기 ›</a>`:'<span></span>'}<button data-x>닫기</button></div>`)}
 else{const k=['how','split','rule','as'].find(k=>k in d);if(k)open(DLG[k](by[st.a])+close);else if('x' in d)shut()}drawn=shape()});
root.addEventListener('keydown',e=>{if(e.key!=='Enter')return;const r=e.target.closest('[data-past]');if(r)open(pastDlg(by[st.a],r.dataset.past),'wide')});
/* 막대를 끌거나 단추로 바꾸면 그 자리에서 달라진 글자와 폭만 맞춘다(막대를 새로 그리면 끌던 손을 놓친다) */
const sync=(x,y)=>{const p=[...x.childNodes],q=[...y.childNodes];if(p.length!==q.length||p.some((n,i)=>n.nodeName!==q[i].nodeName)){x.innerHTML=y.innerHTML;return}p.forEach((n,i)=>{const m=q[i];if(n.nodeType===3){if(n.data!==m.data)n.data=m.data;return}if(n.nodeType!==1)return;for(const k of ['class','style','data-step'])if(n.getAttribute(k)!==m.getAttribute(k))m.hasAttribute(k)?n.setAttribute(k,m.getAttribute(k)):n.removeAttribute(k);if(n.tagName==='INPUT'){if(n.value!==m.getAttribute('value'))n.value=m.getAttribute('value')}else sync(n,m)})};
const tune=()=>{const [h,f]=V.goal(),t=document.createElement('div');t.innerHTML=h;veil(t);for(const c of ['.say','.gs','.dif','.gm'])sync($(c),$(c,t));f()};
root.addEventListener('input',e=>{const g=e.target.dataset.g;if(!g)return;gs[g]=+e.target.value;tune()});
/* 글자 배율. 아이패드 앱이 글자를 키워 보이면(최대 1.6배) 그만큼, 창이 낮으면 0.88배까지 줄여 한 화면에 담는다 */
const HS=root.host.style,setZ=v=>HS.setProperty('--z',v.toFixed(3)),grow0=()=>{const s=document.createElement('span');s.style.cssText='position:absolute;visibility:hidden;white-space:nowrap;font:400 20px sans-serif;letter-spacing:0';s.textContent='가나다라마바사아자차';$('#pb').append(s);const c=document.createElement('canvas').getContext('2d');c.font='400 20px sans-serif';const g=s.getBoundingClientRect().width/c.measureText(s.textContent).width;s.remove();return g>1.02&&g<1.6?g:1},scale=()=>{const w=innerWidth,g=grow0();setZ(w<900?Math.min(1,1.02/g):w<1100?1:Math.max(.88,Math.min(1,root.host.clientHeight/((w>=1900?900:872)*g))))};
/* 창보다 긴 탭이 있으면 모든 탭의 끝을 가장 긴 탭에 맞춘다(12/25 석스님: 탭별 세로 길이 통일). 창 크기나 구성이 바뀔 때만 다시 잰다 */
const evKey=()=>JSON.stringify([innerWidth,root.host.clientHeight,HS.getPropertyValue('--z'),document.fonts?.status,!!PXS,!!D.perf,!!R0,D.old,D.A.map(a=>[a.id,a.stale,a.s.map(s=>s.id)])]);
let evK='',ready=false;function even(){if(st.look===2||locked())return;const m=M0(),w=innerWidth;if(!ready||!m.clientHeight)return;const k=evKey();if(k===evK)return;evK=k;if(w<641){HS.removeProperty('--ph');return render()}
 const tab=st.tab,ac=st.a,y=m.scrollTop,all=()=>{HS.setProperty('--ph','0px');let mx=0;for(const t of LOOKS)for(const id of t==='account'||t==='advice'?D.A.map(a=>a.id):[ac]){st.tab=t;st.a=id;render(0);mx=Math.max(mx,m.scrollHeight)}return mx};
 let mx=all();for(let i=0;i<5&&w>=1100&&mx>m.clientHeight&&mx<m.clientHeight*1.08&&Z()>.861;i++){setZ(Z()*Math.max(.86/Z(),Math.min(.99,m.clientHeight/mx)));mx=all()}
 st.tab=tab;st.a=ac;HS.setProperty('--ph',mx>m.clientHeight?mx+'px':'0px');evK=evKey();render(0);m.scrollTop=y}
const LOOKS=['today','goal','score','account','advice'];
/* 모양 파일이 온 뒤에 한 번, 창 크기와 글꼴이 바뀔 때마다 */
const fit=()=>{ready=true;scale();render();even();drawn=shape()};
let evT;addEventListener('resize',()=>{clearTimeout(evT);evT=setTimeout(()=>{if(ready&&root.host.isConnected)fit()},150)});document.fonts?.ready.then(()=>{if(ready)fit()});
/* 메뉴와 옛 계좌 화면에서 바로 고치기로 */
const edit=id=>{if(id&&by[id])st.a=id;if(!by[st.a]?.raw.server)return;closeDraft();notice=null;st.look=2;render();drawn=shape();M0().scrollTop=0;if(phone())root.host.scrollTop=0};
return {take,show,tick,render,fit,st,edit,busy:locked};
}
