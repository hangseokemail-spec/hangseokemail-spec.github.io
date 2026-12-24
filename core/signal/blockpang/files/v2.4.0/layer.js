/* 첫 화면 v2.4: 있던 단추를 새 자리로 옮기고(이름표 id는 그대로) 만져 볼 수 있는 놀이판을 놓음 */
(function(){
var $=function(s){return document.querySelector(s)},T=$('#title'),mk=function(c,h){var d=document.createElement('div');d.className=c;d.innerHTML=h||'';return d};
var hb=mk('hb'),bd=mk('hb-board'),g=mk('hb-g'),hint=mk('hb-hint','통통 뛰는 토끼를 위로 밀어 셋을 맞춰 보세요'),three=mk('hb-3'),day=mk('hb-day'),ln=mk('hb-l'),set=mk('hb-set');
var gear=document.createElement('button');gear.className='hb-gear';gear.id='btnHomeSet';gear.setAttribute('aria-label','소리와 진동 설정');gear.innerHTML='<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M4 7h9M19 7h1M4 17h1M11 17h9"/><circle cx="16" cy="7" r="2.6"/><circle cx="8" cy="17" r="2.6"/></svg>';
$('#btnRank b').textContent='순위';$('.topbar').append(gear);bd.append(g);three.append($('#btnFree'),$('#btnBattle'),$('#btnStickers'));day.append($('#attendBtn'),$('#btnMission'));$('#btnHelp').textContent='놀이 방법';ln.append($('#btnRank'),$('#btnDex'),$('#btnHelp'));
$('#btnBossMap small').textContent='혼자 또는 같이';
var box=document.createElement('div'),h=document.createElement('h2'),x=document.createElement('button');h.textContent='소리와 진동';x.className='big-btn';x.textContent='닫기';box.append(h,$('#title .itoggles'),x,$('#versionLine'));set.append(box);
var old=$('#title .title-inner');hb.append($('#title .topbar'),$('#title .logo'),bd,hint,$('#btnAdventure'),three,$('#btnBossMap'),day,ln);old.className='hidden';T.append(hb,set);
gear.onclick=function(){set.classList.add('on')};x.onclick=function(){set.classList.remove('on')};set.onclick=function(e){if(e.target===set)set.classList.remove('on')};
var wide=matchMedia('(orientation:landscape) and (min-width:820px)'),R,E,busy=0,s=null;
var place=function(e,r,c){e.style.setProperty('--x',c);e.style.setProperty('--y',r)};
function put(r,c,k){var e=mk('hb-f');e.k=k;e.style.setProperty('--k',k);place(e,r,c);g.append(e);E[r][c]=e;return e}
function fill(){var M=wide.matches?['0314250','2503416','4334503','0115246','3241531','5423016','2051342']:['0314250','1153416','4314503'];R=M.length;E=M.map(function(){return[]});busy=0;s=null;g.innerHTML='';g.style.setProperty('--rows',R);
M.forEach(function(m,r){[].forEach.call(m,function(k,c){var q=mk('hb-c');place(q,r,c);g.append(q)})});M.forEach(function(m,r){[].forEach.call(m,function(k,c){put(r,c,+k)})});
var a=wide.matches?[[3,1],[3,2]]:[[1,0],[1,1]],t=wide.matches?[4,3]:[2,2];a.forEach(function(p){E[p[0]][p[1]].style.setProperty('--m',2)});E[t[0]][t[1]].classList.add('h')}
function runs(){var h={};for(var r=0;r<R;r++)for(var c=0;c<7;c++)[[0,1],[1,0]].forEach(function(d){var t=[0,1,2].map(function(i){return E[r+d[0]*i]&&E[r+d[0]*i][c+d[1]*i]});if(t.every(function(e){return e&&e.k===t[0].k}))[0,1,2].forEach(function(i){h[(r+d[0]*i)*7+c+d[1]*i]=1})});return Object.keys(h).map(Number)}
var wait=function(t){return new Promise(function(r){setTimeout(r,t)})},cell=function(e){var b=g.getBoundingClientRect(),n=b.width/7;return[Math.floor((e.clientY-b.top)/n),Math.floor((e.clientX-b.left)/n)]};
function sw(a,b){var p=E[a[0]][a[1]],q=E[b[0]][b[1]];E[a[0]][a[1]]=q;E[b[0]][b[1]]=p;place(q,a[0],a[1]);place(p,b[0],b[1])}
bd.addEventListener('pointerdown',function(e){s=busy?null:cell(e)});addEventListener('pointerup',function(){s=null});
bd.addEventListener('pointermove',async function(e){if(!s||busy)return;var t=cell(e),a=s;if(Math.abs(t[0]-a[0])+Math.abs(t[1]-a[1])!==1||!E[t[0]]||!E[t[0]][t[1]]||!E[a[0]]||!E[a[0]][a[1]])return;s=null;busy=1;sw(a,t);await wait(240);var h=runs();if(!h.length){sw(a,t);busy=0;return}
hint.textContent='팡! 잘했어요';while(h.length){h.forEach(function(i){E[i/7|0][i%7].classList.add('pop')});await wait(280);h.forEach(function(i){E[i/7|0][i%7].remove();E[i/7|0][i%7]=null});
for(var c=0;c<7;c++){var w=R-1;for(var r=R-1;r>=0;r--)if(E[r][c]){var y=E[r][c];if(w!==r){E[w][c]=y;E[r][c]=null;place(y,w,c)}w--}for(;w>=0;w--){var n=put(w,c,Math.random()*7|0);n.style.setProperty('--y',w-3);n.offsetTop;place(n,w,c)}}await wait(260);h=runs()}busy=0});
fill();wide.addEventListener('change',fill);window.__hb=runs;
})();
