// 캄캄한 화면에 불빛 한 자리만 켜고 천천히 다가간다. 빛이 번지면서 얼굴이 하나씩 나타난다
const P=[[.40,.70,.10,.8],[.235,.30,.20,2.6],[.80,.40,.26,4.4],[.12,.76,.24,6],[.66,.80,.2,7.2]]; // 사진 속 자리 x,y, 반지름, 켜지는 때
let M=null;
FILM({title:'캄캄한 방에서 불빛 하나로 시작한다',note:'처음 2초는 거의 까맣다. 불빛 한 자리가 켜지고, 그 빛이 번지며 식구가 한 사람씩 보인다.',dur:14,cuts:[],shots:[.7,2.2,4,6,7.8,12.5],
 beforeName:'흔한 방법: 검은 화면에서 전체가 한꺼번에 밝아진다',before:(k,t)=>k.photo('supper',{z:1+.004*t,cy:.5,a:k.u(t,0,1.2)}),
 draw:(k,t)=>{const g=k.g,z=k.lerp(1.34,1.02,k.u(t,1,11,k.bez(.4,0,.2,1))),fx=k.lerp(.42,.5,k.u(t,1,11,'soft')),fy=k.lerp(.6,.5,k.u(t,1,11,'soft'));
  const m=k.img('supper'),s=Math.max(1280/m.width,720/m.height)*z,sw=640/s,sh=360/s,cx=k.cl(fx*m.width,sw,m.width-sw),cy=k.cl(fy*m.height,sh,m.height-sh);
  k.photo('supper',{z,cx:fx,cy:fy,tone:`brightness(${1.12}) sepia(.12) saturate(1.08)`});
  M=M||document.createElement('canvas');M.width=640;M.height=360;const d=M.getContext('2d');const all=k.u(t,8,10.5,'soft');
  d.fillStyle=`rgba(6,4,3,${.985-.80*all})`;d.fillRect(0,0,640,360);d.globalCompositeOperation='destination-out';
  P.forEach(([x,y,r,at],i)=>{const u=k.u(t,at,at+(i?2.2:1.6),'soft');if(!u)return;const f=1+.018*Math.sin(t*9+i)+.012*Math.sin(t*23),X=((x*m.width-cx)*s+640)/2,Y=((y*m.height-cy)*s+360)/2,R=r*m.width*s/2*(.9+1.15*u)*f,q=d.createRadialGradient(X,Y,0,X,Y,R);[[0,.96],[.2,.88],[.4,.62],[.6,.32],[.8,.1],[1,0]].forEach(([p,v])=>q.addColorStop(p,`rgba(0,0,0,${v*u})`));d.fillStyle=q;d.fillRect(0,0,640,360)});
  d.globalCompositeOperation='source-over';g.imageSmoothingQuality='high';g.drawImage(M,0,0,1280,720);
  const X=(.40*m.width-cx)*s+640,Y=(.70*m.height-cy)*s+360;k.glow(X,Y,520,'rgba(255,170,80,.42)',k.u(t,.8,2.6,'soft')*(1-.5*all),'soft-light');k.vig(.45)}});
