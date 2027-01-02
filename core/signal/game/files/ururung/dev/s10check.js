// 10번 전용 시험: 그리기 횟수와 삼각형, 다시 하기와 스테이지 옮기기 뒤 남는 물건, 그림자 규칙, 되받기, 발판에서 떨어지기
const run=require('./play');run({width:440,height:956},async({p})=>{await p.click('[data-k=gaon]');await p.click('#go');console.log(await p.evaluate(async()=>{const g=__g,{G,X}=g,out=[];const R=(s,f)=>{for(let i=0;i<s*60;i++){g.me.hurtT=1;f?.(i);g.step(1/60)}};
 const cnt=()=>{let n=0;X.scene.traverse(()=>n++);return n+'/props '+X.props.length+'/haz '+X.haz.length};
 const info=t=>{g.rn.info.autoReset=false;g.rn.info.reset();g.render();const r=g.rn.info.render;out.push(t+' 그리기 '+r.calls+' 삼각형 '+r.triangles)};
 for(let k=0;k<4;k++){g.begin('gaon');const z=g.ST.zones[k];G.zone=k-1;g.me.pos.set(g.cx(-z.a-3.5),0,-z.a-3.5);let best=0;R(4);info('싸움터'+(k+1)+' 상대 '+X.foes.length)}
 g.begin('gaon');g.me.pos.set(g.cx(-70),0,-66);G.zone=1;R(1);info('발판');
 // 발판 밖
 g.me.pos.set(g.cx(-74)+3.4,0,-73);R(1.2);out.push('떨어진 뒤 자리 u '+(-g.me.pos.z).toFixed(1)+' hp '+g.me.hp);
 const boss=()=>{g.begin('gaon');g.me.pos.z=-(g.ST.door+4);g.bossIn();R(2.9);return X.boss};
 let B=boss();info('보스1막');const sh=await import('/stages/s10shadow.js');
 B.attack('steal',5,0);R(1.6);out.push('그림자 빼앗김 '+sh.sh.foe);
 B.t=9;B.st='act';g.me.pos.set(0,0,B.pos.z+5);B.attack('lunge',5,0);let ok=0;R(2.2,i=>{const q=X.props.find(o=>o.fox);if(q&&!ok&&q.p.distanceTo(g.me.pos)<2.2){ok=1;q.strike()}});out.push('되받기 '+ok+' 상태 '+B.st+' 그림자 돌아옴 '+!sh.sh.foe);
 const cut=()=>{const c=B.pick();c.hp=1;B.st='act';B.hit(9999,g.me.pos,true);R(3)};cut();R(2);info('보스2막');B.t=9;B.st='act';B.attack('tri',5,0);let t=0;while(B.st!='down'&&t++<500)R(.05);for(let i=0;i<6;i++)B.hit(5,g.me.pos);out.push('꼬리 묶임 '+B.rope.visible);cut();info('보스3막');
 let r=0,gd=0;while(!B.over&&gd++<30){B.t=9;B.st='act';B.fn=null;B.attack('dash3',5,0);let last=null;for(let i=0;i<300&&!B.over;i++){g.me.hurtT=1;const q=X.props.find(o=>o.fox);if(q&&q!==last&&q.p.distanceTo(g.me.pos)<2.4){last=q;q.strike();r++}g.step(1/60);if(B.st=='down')break}R(1.9)}out.push('3막 되받기 '+r+'번, 끝 '+!!B.over);for(let i=0;i<400;i++)g.step(1/60);out.push('끝 '+G.mode);info('끝 장면');
 const a=[];for(let i=0;i<4;i++){g.begin('gaon');R(.5);a.push(cnt());B=boss();B.attack('steal',5,0);R(1.5);if(i%2){cut();B.t=9;B.st='act';B.attack('tri',5,0);R(1)}else{B.t=9;B.st='act';B.attack('moons',5,0);R(1.5)}}g.begin('gaon');R(.5);a.push(cnt());out.push('다시 하기 남은 수 '+a.join(' , '));
 await g.setStage(1);g.begin('gaon');R(.5);const b=cnt();await g.setStage(10);boss();R(2);await g.setStage(1);g.begin('gaon');R(.5);out.push('1번 → 10번 → 1번 '+b+' → '+cnt()+' echo '+!!X.echo);return out.join('\n')}))});
