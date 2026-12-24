// 점수. 빨리 깰수록, 덜 맞을수록, 길게 이을수록 높다
import {G} from './state.js';
const cap=(v,m)=>Math.min(m,Math.round(v));
export function tally(){const g=G,rows=[['깨는 데 걸린 시간',Math.max(0,cap((420-g.time)*60,20000)),'time'],['가장 긴 연속',cap(g.best*30,6000),g.best+'번'],['3단 연속기 완성',cap(g.chains*150,6000),g.chains+'번'],['덜 맞기',Math.max(0,5000-g.hurt*400),g.hurt?g.hurt+'번 맞음':'한 번도 안 맞음'],['아슬아슬 피하기',cap(g.perfects*250,4000),g.perfects+'번'],['친구가 된 몬스터',cap(g.kills*30,4000),g.kills+'마리']];
 const x=g.reflect*150+g.jars*80+(g.stars||0)*60+g.answers*500;if(x)rows.push(['깜짝 점수',cap(x,5000),[g.answers&&'보스 답 '+g.answers,g.reflect&&'되받기 '+g.reflect,g.jars&&'항아리 '+g.jars].filter(Boolean).join(', ')||'별 '+g.stars]);
 let score=rows.reduce((a,r)=>a+r[1],0);if(g.falls){rows.push(['쓰러짐',-cap(g.falls*1500,6000),g.falls+'번']);score-=cap(g.falls*1500,6000)}score=Math.max(500,score);return{rows,score,grade:GR.find(r=>score>=r[1])[0]}}
export const GR=[['S',36000],['A',28000],['B',19000],['C',0]];
