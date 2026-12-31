# 석스님 전용 시험 페이지 묶음: 순위 통신을 끊고 초당 장수를 띄운다. python testpage.py <city-monster> <나갈 폴더>
import sys,os,re,json,shutil
S,O=sys.argv[1],sys.argv[2];os.makedirs(O,exist_ok=True)
s=open(S+'/index.html',encoding='utf-8',newline='').read()
def r(a,b):
    global s;assert s.count(a)==1,a;s=s.replace(a,b)
r('<title>헌터 필드</title>','''<title>헌터 필드 3D 시험</title>
<meta name="claude:search" content="헌터 필드의 마법 숲과 용암 화산, 성벽 전장을 3D로 바꾼 시험판 게임. 전장을 고르고 물대포, 얼음, 불덩이로 몬스터를 맞혀 보스까지 잡는다. 왼쪽 아래에 초당 화면 수가 나온다. 순위와 기록은 저장되는 곳이 따로라 진짜 게임과 섞이지 않는다. 휴대폰과 태블릿용 몬스터 사냥 액션.">
<script>
// 시험판: 순위 서버로 아무것도 보내지 않는다
{const f=window.fetch.bind(window);window.fetch=(u,o)=>String(u&&u.url||u).includes('/api/')?Promise.resolve(new Response('{"ok":true,"list":[],"players":0}',{status:200,headers:{'Content-Type':'application/json'}})):f(u,o);
try{if(!localStorage.getItem('hf-cur')){localStorage.setItem('hf-profiles','["시험"]');localStorage.setItem('hf-cur','"시험"')}if(!localStorage.getItem('hf-last'))localStorage.setItem('hf-last','"forest"')}catch(e){}}
</script>''')
r('<link rel="manifest" href="manifest.json">','')
r("['forest','castle','space','sky','volcano','cave','snow','home'].map(f=>`<button","['forest','castle','volcano'].map(f=>`<button")
r('</title>\n<meta name="claude','</title>\n<meta name="claude')
s=s.replace('.m4a','.mp4')
s=s.replace('const nx=nextStage();',"const nx={forest:['castle'],castle:['volcano'],volcano:['forest']}[G.field]||null;")
s=s.replace("'sfx/'+n+'.mp3'","'sfx/'+n+'.mp4'")
i=s.rindex('</body>')
s=s[:i]+'''<style>#sndT{position:fixed;right:8px;top:50%;z-index:190;display:flex;flex-direction:column;gap:6px;background:#1b1830e6;border-radius:14px;padding:8px;font:700 14px/1.2 sans-serif;color:#fff;text-align:center}#sndT button{min-width:84px;min-height:46px;border:0;border-radius:10px;font:700 15px sans-serif;background:#3b3560;color:#fff}#sndT button[aria-pressed=true]{background:#ffd24a;color:#1b1830;outline:3px solid #fff}body:has(#game[style*="block"]) #sndT.min{top:auto;bottom:190px}</style>
<div id="sndT"><span>타격 소리</span><button id="sndA">새 소리</button><button id="sndB">예전 소리</button><button id="sndP">들어 보기</button></div>
<script>
// 시험판에만: 새 소리와 예전 소리를 바꿔 가며 견준다
{const f=()=>{$('sndA').setAttribute('aria-pressed',sndNew);$('sndB').setAttribute('aria-pressed',!sndNew)},go=v=>{sndNew=v;sv('hf-sndnew',v);sndReady();f();play1()},
play1=()=>{if(G)return;sndReady();const L=[['fire',0,18,1],['fire',0,11,1],['ice',0,19,1],['bomb',1,106,2]];L.forEach(([k,c,id,lv],i)=>setTimeout(()=>hitSnd(k,c,byId(id),lv),150+i*420));setTimeout(()=>winSnd(byId(11),{m:byId(11),boss:0}),2100)};
$('sndA').onclick=e=>{e.stopPropagation();go(true)};$('sndB').onclick=e=>{e.stopPropagation();go(false)};$('sndP').onclick=e=>{e.stopPropagation();play1()};f();
setInterval(()=>{const g=!!G;$('sndT').style.display=g&&!paused?'none':'flex';$('sndP').style.display=g?'none':''},300)}
</script>
<div id="fpsT" style="position:fixed;left:8px;bottom:8px;z-index:200;pointer-events:none;background:#000a;color:#fff;font:14px/1.4 sans-serif;padding:3px 9px;border-radius:9px"></div>
<script>
// 1초마다: 지금 초당 장수, 이번 판에서 가장 낮았던 값, 화면 배율
{const o=document.getElementById('fpsT');let m3='3D 받는 중';ready3(hmF).then(v=>m3=v?'3D 준비됨':'3D 안 됨');let n=0,t=performance.now(),lo=0,was=false,sk=0;const q=now=>{n++;if(now-t>=1000){const v=Math.round(n*1000/(now-t)),on=!!(window.D3&&D3.on);n=0;t=now;if(on&&!was){lo=0;sk=3}was=on;if(on&&sk>0)sk--;else if(on&&!document.hidden)lo=lo?Math.min(lo,v):v;o.textContent='초당 '+v+'장'+(on?(lo?' · 최저 '+lo:'')+' · 3D '+D3.st.dpr+'배':' · '+m3)}requestAnimationFrame(q)};requestAnimationFrame(q);document.addEventListener('visibilitychange',()=>{n=0;t=performance.now()})}
</script>
'''+s[i:]
# 게임 본문이 { } 묶음이라 시험용 코드도 그 안에 넣는다
_t=s[s.rindex('<style>#sndT'):s.rindex('</body>')];_js='\n'.join(re.findall(r'<script>([\s\S]*?)</script>',_t));_h=re.sub(r'<script>[\s\S]*?</script>\n?','',_t)
s=s.replace(_t,'');_m=re.search(r'\n\}\s*</script>\s*</body>',s);assert _m
s=s[:_m.start()]+'\n'+_js+s[_m.start():]
_k=s.rindex('<script>');s=s[:_k]+_h+s[_k:]
open(O+'/index.html','w',encoding='utf-8',newline='').write(s)
files=[{'as':'index.html','path':os.path.abspath(O+'/index.html').replace(chr(92),'/')}]
for d,_,fs in os.walk(S):
    rel=os.path.relpath(d,S).replace(chr(92),'/')
    if rel.split('/')[0] in('test','server','design'):continue
    for f in fs:
        p=f if rel=='.' else rel+'/'+f
        if p in('index.html','manifest.json') or f.endswith('.md') or f=='LICENSE' or p.startswith('video/combo_'):continue
        if p.startswith('video/') and p not in('video/boss10.mp4','video/boss06.mp4','video/boss6.mp4','video/boss7.mp4'):continue
        if p.startswith('img/') and not re.match(r'img/(m(31|18|07|7|27|19|28|11|08|8|30|22|21|01|1|09|9|16|20|23|24|25|29)_|b10_|b6_|b7_|bintro10|bintro6|bintro7|[a-z]+_(volcano|castle|forest)|dummy)',p):continue
        if p.startswith('assets/characters') and 'lava-rhino' not in p:continue
        if p.startswith('music/') and not re.search(r'/(bulgama|clock|firefly|market|moon|pixel|plane|x-)',p):continue
        if re.match(r'm3d/m\d+\.bin',p):continue
        files.append({'as':p.replace('.m4a','.mp4').replace('.mp3','.mp4'),'path':os.path.abspath(S+'/'+p).replace(chr(92),'/')})
for f in files[1:]:
    q=O+'/'+f['as'];os.makedirs(os.path.dirname(q),exist_ok=True);shutil.copyfile(f['path'],q);f['path']=os.path.abspath(q).replace(chr(92),'/')
json.dump(files,open(O+'/files.json','w'));print(len(files),sum(os.path.getsize(f['path']) for f in files)/1e6)
