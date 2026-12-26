// 레벨 셈. 기록에서 언제나 똑같이 다시 셀 수 있다. 서버의 run.js 에도 같은 셈이 있고, 서버 시험이 둘을 맞대어 본다
export const TEAM=['gaon','woong','cho'],MAXL=30,need=l=>175+19*(l-1);
const G4={S:30,A:20,B:10,C:0};
export const gain=r=>r.grade=='Q'?15*Math.min(4,r.zones||0):170+(r.stage||1)*5+(G4[r.grade]||0);
export const blank=()=>({xp:{gaon:0,woong:0,cho:0},clr:{gaon:{},woong:{},cho:{}}});
// 한 판을 더한다. 이 스테이지를 이 영웅으로 처음 깨면 40을 더 받고, 쉬던 두 영웅도 3할을 나눠 받는다
export function apply(s,r){const c=s.clr[r.hero],n=r.stage||1,b=c[n],first=r.grade!='Q'&&!b,g=gain(r)+(first?40:0);for(const h of TEAM)s.xp[h]+=h==r.hero?g:Math.round(g*.3);
 if(r.grade!='Q')c[n]={score:Math.max(r.score,b?.score||0),time:Math.min(r.time,b?.time||1e9),grade:!b||r.score>b.score?r.grade:b.grade};return g}
export function level(xp){let l=1;while(l<MAXL&&xp>=need(l)){xp-=need(l);l++}return l<MAXL?{lv:l,in:xp,of:need(l)}:{lv:l,in:1,of:1}}
