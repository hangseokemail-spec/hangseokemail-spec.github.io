// 문장은 앞 사진에서 쓰고 마지막 낱말 자리만 비운다. 답은 사진이 바뀐 뒤에 채운다
const R=[
 {s:'아버지가 먼저 덜어 준',w:'한 입',a:['father-feed2',{cx:.5,cy:.42}],b:['father-feed',{cx:.5,cy:.3}]},
 {s:'우리끼리만 알던',w:'비밀',a:['siblings',{cy:.42}],b:['boys-truck',{cy:.42}]},
 {s:'그 집에 가득하던',w:'노래',a:['old-house',{z:2,cx:.58,cy:.36}],b:['kids-sing',{cy:.62}]}],L=4.6,CUT=2.4;
const font=g=>{g.font='600 54px "Noto Serif KR","Nanum Myeongjo",serif';g.letterSpacing='5px';g.textBaseline='alphabetic';g.textAlign='left';g.shadowColor='rgba(0,0,0,.6)';g.shadowBlur=14;g.fillStyle='#fff'};
const shade=k=>{const q=k.g.createLinearGradient(0,470,0,720);q.addColorStop(0,'rgba(0,0,0,0)');q.addColorStop(1,'rgba(0,0,0,.72)');k.g.fillStyle=q;k.g.fillRect(0,470,1280,250)};
const line=(k,r,t)=>{const g=k.g;g.save();font(g);const m=x=>g.measureText(x).width,full=`${r.s} [ ${r.w} ]`,x=640-m(full)/2,y=640,open=`${r.s} [`,n=[...open],p=(t-.4)/.7*n.length;
  n.forEach((c,i)=>{g.globalAlpha=k.cl(p-i);g.fillText(c,x+m(n.slice(0,i).join('')),y)});
  g.globalAlpha=k.cl(p-n.length);g.fillText(']',x+m(`${r.s} [ ${r.w} `),y);
  g.globalAlpha=k.u(t,CUT+.35,CUT+.65,'out');g.fillText(r.w,x+m(`${r.s} [ `),y);g.restore()};
FILM({title:'마지막 낱말을 비워 두고 다음 사진에서 채운다',note:'빈 괄호가 뜬 채로 사진이 바뀐다. 답은 바뀐 사진을 0.35초 본 뒤에 나온다. 글자 자리는 움직이지 않는다.',dur:13.8,cuts:[2.4,4.6,7,9.2,11.6],shots:[2,3.6,6.5,8.2,11.2,13],
 beforeName:'흔한 방법: 문장을 다 띄우고 사진을 넘기기',before:(k,t)=>{const i=Math.min(2,Math.floor(t/L)),r=R[i],u=t-i*L,q=u<CUT?r.a:r.b;k.photo(q[0],q[1]);if(u<CUT){shade(k);const g=k.g;g.save();font(g);g.textAlign='center';g.globalAlpha=k.u(u,.4,.8);g.fillText(`${r.s} ${r.w}`,640,640);g.restore()}},
 draw:(k,t)=>{const i=Math.min(2,Math.floor(t/L)),r=R[i],u=t-i*L,q=u<CUT?r.a:r.b;k.photo(q[0],q[1]);shade(k);line(k,r,u)},
 sound:[0,1,2].flatMap(i=>[{t:i*L+.4,type:'pad',f:196,d:2.3,v:.22},{t:i*L+2.75,type:'chime',f:[392,440,523][i],v:.4}])});
