// 점수. 빨리 깨기, 덜 맞기, 길게 잇기, 연속기를 맞히기가 고루 들어간다. 가장 높은 점수는 33,500점
// 항아리와 별은 하트와 필살기로만 돌려준다. 점수로 치면 길에서 시간을 끄는 쪽이 이득이 된다
import {G} from './state.js';import {ST} from './level.js';
const cap=(v,m)=>Math.min(m,Math.round(v)),up=(n,k,a,b)=>Math.min(n,k)*a+Math.max(0,n-k)*b;
export function tally(){const g=G,rows=[['깨는 데 걸린 시간',Math.max(0,cap(((ST.par||300)+(g.plus||0)-g.time)*60,12000)),'time'],['덜 맞기',Math.max(0,6000-g.hurt*450),g.hurt?g.hurt+'번 맞음':'한 번도 안 맞음'],['쭉 맞힌 기록',cap(up(g.best,50,40,10),3000),g.best+'번'],['3연속 끝까지 맞히기',cap(up(g.chains,20,150,50)+g.tricks*100,4000),g.chains+'번'+(g.tricks?', 딱 맞게 '+g.tricks+'번':'')],['아슬아슬 피하기',cap(g.perfects*350,3500),g.perfects+'번'],['싸움터 넷 지나기',2000,g.kills+'마리와 친구'],['보스 빈틈 만들기',cap(g.answers*800+Math.min(7,g.reflect)*200,3000),g.answers||g.reflect?`빈틈 ${g.answers}번, 받아치기 ${g.reflect}번`:'이번엔 없어요']];
 let score=rows.reduce((a,r)=>a+r[1],0);if(g.falls){rows.push(['쓰러짐',-cap(g.falls*1500,6000),g.falls+'번']);score-=cap(g.falls*1500,6000)}score=Math.max(500,score);return{rows,score,grade:GR.find(r=>score>=r[1])[0]}}
export const GR=[['S',27000],['A',22000],['B',15000],['C',0]];
