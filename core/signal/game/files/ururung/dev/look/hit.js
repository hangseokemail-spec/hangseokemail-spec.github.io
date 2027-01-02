// 맞은 순간의 졸개들
require('./play.js')({width:440,height:956},async({p})=>{await p.evaluate(()=>{for(const q of document.querySelectorAll('#title,#menu'))q.hidden=true;const g=__g;g.begin('cho');g.G.pre=0;g.me.pos.z=-94;for(let i=0;i<150;i++){g.me.inv=1;g.step(1/60)}for(const f of g.foes)f.flash=1;g.step(1/60);g.render()});await p.screenshot({path:process.argv[2],type:'jpeg',quality:90})})
