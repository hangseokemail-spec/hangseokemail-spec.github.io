// 9번 버섯 늪의 장치를 일부러 써 보는 시험: 먹이기, 뱉기, 되굴리기, 갓, 방울, 보스 입, 남는 물건. node dev/s9test.js
process.env.ST=9;const run=require('./play');run({width:440,height:956},async({p,step})=>{let bad=0;const ok=(n,v,x='')=>{console.log(v?'됨  ':'안됨',n,x);if(!v)bad++};
 const E=(f,a)=>p.evaluate(f,a),fresh=async(u,df)=>{await E(([u,df])=>{const g=__g;g.begin('gaon');if(df!=null)g.G.df=df;if(u=='boss'){g.me.pos.z=-(g.ST.door+4);g.bossIn()}else{g.me.pos.z=-u;g.me.pos.x=g.cx(-u);const i=g.ST.zones.findIndex(z=>u<z.a+3);g.G.zone=(i<0?4:i)-1}},[u,df])};
 // 죽지 않게 하고 도는 동안 조건을 본다
 const till=(cond,sec,pre='')=>E(([c,n,pre])=>{const f=new Function('g','X','G','return '+c),h=new Function('g','X','G',pre);const{X,G}=__g;for(let i=0;i<n*60;i++){X.me.hp=5;h(__g,X,G);__g.step(1/60);if(f(__g,X,G))return +(i/60).toFixed(2)}return -1},[cond,sec,pre]);
 const count=()=>E(()=>{const{X}=__g;let n=0;X.scene.traverse(()=>n++);return{n,props:X.props.length,haz:X.haz.length,foes:X.foes.length,shots:X.shots.length}});
 await p.click('[data-k=gaon]');await p.click('#go');await fresh(5);await step(.2);const c0=await count();
 // 싸움터를 비우고 원하는 짝만 남긴다
 const pair=async(z,a,b)=>{await fresh([14.9,47.9,93.9,128.9][z]);const t=await till("G.phase=='fight'&&X.foes.length>3",9);await E(([a,b])=>{const{X,G}=__g;for(const f of X.foes)f.on&&(f.on=false,f.remove());X.foes.length=0;G.left=9;},[a,b]);return t};
 ok('싸움터가 열린다',await pair(0)>=0);
 const mob=(k,x,z,s)=>E(([k,x,z,s])=>{const{X}=__g,m=new Mob(X.me.pos.x+x,X.me.pos.z+z,k,s);m.t=3;X.foes.push(m)},[k,x,z,s]);
 if(await E(async()=>!!(window.Mob=(await import('/mobs.js')).Mob))){
  await mob('nyam',0,-5,1.45);await mob('bmush',0,-2.5,1.15);await step(1.4);await E(()=>{const[n,b]=__g.X.foes;n.pos.set(__g.X.me.pos.x,0,__g.X.me.pos.z-5);n.eT=-9;b.pos.set(n.pos.x,0,n.pos.z+2.5);b.y=0;b.take(5,Math.PI,6,4)});
  ok('통통버섯을 날리면 냠냠이가 삼키고 뜬다',await till("X.foes[0].puff&&X.foes[0].y>.8",2)>=0);ok('떠 있다가 내려와 뱉는다',await till("!X.foes[0].bel&&X.foes[0].y<.1",9)>=0);ok('뱉은 버섯이 살아 있다',await E(()=>__g.X.foes[1].on&&__g.X.foes[1].g.visible));
  await pair(1);await mob('nyam',0,-5,1.45);await mob('fmush',0,-2.5,1.2);await step(1.4);await E(()=>{const[n,b]=__g.X.foes;n.pos.set(__g.X.me.pos.x,0,__g.X.me.pos.z-5);n.eT=-9;b.pos.set(n.pos.x,0,n.pos.z+2.5);b.y=0;b.take(5,Math.PI,6,4)});
  ok('불버섯을 삼킨다',await till("X.foes[0].bel?.kind=='fmush'",2)>=0);await step(.5);await E(()=>__g.X.foes[0].take(20,Math.PI,5,3));ok('세게 치면 뱉는다',await till("!X.foes[0].bel&&X.foes[1].on",.5)>=0);
  await E(()=>{const[n,b]=__g.X.foes;b.pos.copy(n.pos).x+=1.5;n.eT=-99;n.t=0});ok('배고프면 스스로 불버섯을 먹는다',await till("X.foes[0].bel",9)>=0);await E(()=>__g.X.foes[0].take(9999,0,3,3));ok('배 속에 있던 버섯도 함께 풀려난다',await till("X.foes.every(f=>!f.on||f.kind=='x')",.5)>=0);await step(3);ok('풀려난 몬스터가 화면에서 사라진다',await E(()=>__g.X.foes.length)==0||await till("!X.foes.length",3)>=0);
 }else ok('졸개를 따로 세우는 길',false,'__g.Mob 없음');
 await fresh(93.9);ok('구르는 이끼 알이 나온다',await till("X.props.some(o=>o.r==1.05&&o.on)",14)>=0);await E(()=>{const{X}=__g;X.props.find(o=>o.r==1.05&&o.on).strike()});ok('치면 되굴러 간다',await till("X.props.every(o=>o.r!=1.05||!o.on)",.1)>=0);await step(4);ok('구른 알이 치워진다',await E(()=>!__g.X.props.some(o=>o.r==1.05&&o.strike&&o.p.z>99)));
 await fresh(62.5);ok('갓을 밟으면 끝까지 튀어 간다',await till("X.me.pos.z<-84&&(X.me.y||0)<.05",9,"g.inp.x=0;g.inp.y=G.t>0&&X.me.pos.z>-67?-1:0;")>=0,await E(()=>(-__g.X.me.pos.z).toFixed(1)));
 await fresh(105);await E(()=>{__g.G.zone=2});const t=await till("X.me.pos.z<-123",16,"g.inp.x=Math.max(-.7,Math.min(.7,g.cx(X.me.pos.z-2)-X.me.pos.x));g.inp.y=-1;");ok('늪 방울은 치지 않아도 열린다',t>0,t+'초');await E(()=>{__g.inp.x=__g.inp.y=0});
 // 보스
 const boss=async df=>{await fresh('boss',df);await till("G.mode=='fight'&&X.boss?.st!='intro'",9)},gulp="if(X.boss.st=='go'&&!X.boss.fed&&!X.boss.gape&&!window.GG){window.GG=1;X.boss.attack('gulp')}";
 for(const[k,n,c]of[['bmush','통통버섯을 넣으면 떠서 어질어질',"X.boss.floaty&&X.boss.st=='down'"],['fmush','불버섯을 넣으면 불을 뿜는다',"X.boss.fed=='fmush'"]]){await boss();await E(()=>{window.GG=0;const{X}=__g;X.boss.t=1;X.boss.pat=['gulp'];X.boss.i=0});const a=await till("X.boss.gape&&X.boss.mk",25);await step(.8);await E(k=>{const{X}=__g,m=X.foes.find(f=>f.kind==k&&f.on);m?.take(5,0,5,6)},k);ok(n,a>=0&&await till(c,3)>=0)}
 await boss();await E(()=>{__g.X.boss.pat=['gulp'];__g.X.boss.i=0;__g.X.boss.t=1});await till("X.boss.gape&&X.boss.mk",25);await E(()=>{for(const f of __g.X.foes)if(f.food&&f.kind!='bmush'){f.on=false;f.remove()}});ok('먹을 것이 없으면 헛꿀꺽',await till("X.boss.st=='down'",7)>=0);
 for(const df of[0,1,2]){await boss(df);await E(()=>window.AT=[]);await till("0",70,"const b=X.boss;if(!b.hk){b.hk=1;const o=b.attack.bind(b);b.attack=(k,...a)=>{window.AT.push(k);o(k,...a)}}");console.log(['쉬움','보통','어려움'][df],'보스 공격 순서',await E(()=>AT.join(' ')))}
 // 남는 것
 await fresh(5);await step(.2);const c1=await count();ok('다시 하면 처음과 같다',c1.n<=c0.n+40&&c1.props==c0.props&&!c1.haz&&!c1.shots,JSON.stringify([c0,c1]));console.log(bad?'안 된 것 '+bad:'모두 됨')});
