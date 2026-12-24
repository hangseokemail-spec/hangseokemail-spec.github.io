// 물음은 하나, 답은 사람 수만큼. 이름표는 제 임자의 머리 위에 딱 붙고 움직이지 않는다
const S=640/618,X=177,Y=40;   // 사진 원본 px → 화면
const T=[[1.2,405,214,'소방관',42,30],[2.3,40,248,'제일 큰 빵집 주인',30,0],[2.75,296,152,'기관사',32,72],[3.15,872,208,'아버지처럼 농부',32,0],[3.5,148,214,'가수',30,40],[3.8,706,262,'선생님',38,105],[5,562,266,'그냥 우리 엄마',35,0]];
const tag=(k,[,px,py,s,z,up])=>{const g=k.g,x=X+px*S,y=Y+(py-up)*S;g.save();if(up){g.fillStyle='#fffdf6';g.fillRect(x-1.5,y-8,3,up*S+8)}g.font=`700 ${z}px Pretendard,"Apple SD Gothic Neo","Noto Sans KR",sans-serif`;const w=g.measureText(s).width+z*.9,h=z*1.5;g.shadowColor='rgba(0,0,0,.45)';g.shadowBlur=10;g.fillStyle='#fffdf6';g.beginPath();g.roundRect(x-w/2,y-h-12,w,h,h*.28);g.moveTo(x-9,y-13);g.lineTo(x+9,y-13);g.lineTo(x,y+3);g.fill();g.shadowBlur=0;g.fillStyle='#1d1b18';g.textAlign='center';g.textBaseline='middle';g.fillText(s,x,y-12-h/2+1);g.restore()};
const pic=k=>k.photo('kids-sing',{box:[X,Y,894*S,640]});
FILM({title:'여럿이 찍힌 사진에서 한 사람마다 제 말을 붙인다',note:'커서 무엇이 되고 싶으냐는 물음 하나에 답이 저마다 다르다. 첫 답 뒤에 1.1초 쉬고, 나머지는 점점 빨리, 마지막 답만 다시 1.2초 늦게 뜬다.',dur:8.6,cuts:T.map(q=>q[0]),shots:[.8,1.6,2.9,3.7,4.6,6],
 beforeName:'흔한 방법: 아래에 한 줄로 묶어 쓰기',before:(k,t)=>{pic(k);k.g.save();k.g.font='600 40px Pretendard,sans-serif';k.g.textAlign='center';k.g.shadowColor='#000';k.g.shadowBlur=12;k.g.globalAlpha=k.u(t,1.2,1.6);k.g.fillStyle='#fff';k.g.fillText('꿈이 많던 아이들',640,640);k.g.restore()},
 draw:(k,t)=>{pic(k);T.forEach(q=>t>=q[0]&&tag(k,q))},
 sound:T.map((q,i)=>i<6?{t:q[0],type:'tick',v:.45}:{t:q[0],type:'chime',f:523,v:.45})});
