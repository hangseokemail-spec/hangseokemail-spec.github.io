// wr.js에서 공중에 뜨는 것 셋을 뺀다. 자리를 못 찾으면 멈춘다
module.exports=s=>{const R=(a,b)=>{if(s.split(a).length!==2)throw Error('자리 없음: '+a);s=s.replace(a,()=>b)};
 // 1 색종이: 끝난 방의 이름표가 초록 「끝냄」으로 6초 바뀜
 R("burst(...roomMid(c.room), 14);","roomDone(c.room);");
 R("if (E.burst) setTimeout(() => { if (!c.el.hidden) burst(c.x, c.y - SZ * .6, E.burst); }, 350);","");
 R("burst(GATE.x, GATE.y - 50);","");
 R("function burst(x, y, n = 26) {","function roomDone(id) { const t = RM[id]?.tl; if (!t) return; t.classList.add('did'); clearTimeout(t.did); t.did = setTimeout(() => t.classList.remove('did'), 6000); }\nfunction burst(x, y, n = 26) {");
 // 2 편지: 미끄러지지 않고 손이나 책상에 바로 놓임
 R("(d <= v || ((p.st === 'hand' || p.st === 'bag') && d < 12) ? [T[0], T[1]] : [p.x + dx / d * v, p.y + dy / d * v])","[T[0], T[1]]");
 // 3 늘 떠 있던 둘: 바닥에 섬(고개 갸웃과 숨은 그대로)
 R("bob = (hop ? bob : 0) - 10 + Math.sin(t * 2.2) * 7 + Math.sin(t * 5.3) * 1.5;","bob = hop ? bob : 0;");
 R("bob = (hop ? bob * .5 : 0) - 14 + Math.sin(t * 1.8) * 6;","bob = hop ? bob * .5 : 0;");
 return s};
// me.js: 점선을 따라 4초마다 되풀이해 날던 쪽지를 뺀다. 점선과 화살촉은 그대로라 누가 누구에게 넘겼는지 읽힌다
module.exports.me=s=>{const a=s.indexOf('<g><g transform="scale(${small'),e='calcMode="spline"',z=s.indexOf('/></g>',s.indexOf('<animateMotion',a));if(a<0||z<0||!s.slice(a,z).includes(e))throw Error('쪽지 자리 없음');return s.slice(0,a)+s.slice(z+6)};
