#!/usr/bin/env python3
"""옛 아티팩트 index.html → 서버 앱 틀 core/travel/app/index.html (2026-12-18 여행-후기-앱).
가족 자료(SEED)는 빼고(서버가 로그인한 사람에게만 window.__TRAVEL__로 넣음), Leaflet 대신 카카오맵 껍데기(kmap.js),
claude.use(...)는 서버 길(/api/*)로 바꾸는 작은 다리(tvbridge)를 붙인다. 옛 파일은 비공개라 저장소에 두지 않는다 —
고칠 때는 app/index.html을 직접 고친다(이 스크립트는 처음 한 번 옮길 때 쓴 것).
  python3 build_app.py 옛index.html 새index.html seed.json
"""
import json, re, subprocess, sys

src, dst, seed_out = sys.argv[1:4]
h = open(src, encoding='utf-8').read()

def cut(a, b, new, s):
    i = s.index(a); j = s.index(b, i) + len(b)
    return s[:i] + new + s[j:]

# 1) SEED(가족 자료) → seed.json, 앱에는 빈 자리
i = h.index('const P=f=>'); j = h.index('const CITIES=')
block = h[i:j]
js = block + '\nprocess.stdout.write(JSON.stringify(SEED));'
seed = subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout
seed = json.loads(seed)
for t in seed:   # 영상은 서버로 못 옮김(9MB, 아티팩트에서 꺼낼 수 없음) — 영상 탭은 숨김
    t.pop('video', None)
json.dump(seed, open(seed_out, 'w', encoding='utf-8'), ensure_ascii=False)
h = h[:i] + "const P=f=>'photos/'+f;\nconst SEED=(window.__TRAVEL__&&window.__TRAVEL__.seed)||[];\n" + h[j:]
h = re.sub(r"const CITIES=\[.*?\];\n", "const CITIES=[];   /* 카카오맵에 지명이 있어 따로 안 씀 */\n", h, count=1, flags=re.S)

# 2) Leaflet → 카카오맵
h = h.replace('<link rel="stylesheet" href="vendor/leaflet.css">\n', '')
h = h.replace('<link rel="stylesheet" href="vendor/MarkerCluster.css">\n', '')
h = h.replace('<script src="vendor/leaflet.js"></script>\n<script src="vendor/leaflet.markercluster.js"></script>\n',
              '<script src="https://dapi.kakao.com/v2/maps/sdk.js?autoload=false&appkey=__KAKAO_JS_KEY__"></script>\n'
              '<script src="/app/kmap.js?v=__V__"></script>\n<script src="/app/bridge.js?v=__V__"></script>\n')
h = h.replace('<script src="textfit.js"', '<script src="/app/textfit.js"')
h = h.replace("s.src='vendor/full.umd.js'", "s.src='/app/vendor/full.umd.js'")
h = cut('/* 첫 화면에서도 바로 카카오맵으로', 'new KmCtl().addTo(map);\n', '', h)
h = h.replace("L.map('map',{zoomControl:false,minZoom:2,maxZoom:14,", "L.map('map',{zoomControl:false,minZoom:6,maxZoom:18,")
h = h.replace('#map::after{content:"";position:absolute;inset:0;background:rgba(16,35,45,.07);pointer-events:none;z-index:450}', '')
h = h.replace('url("map/korea.jpg") center 40%/cover', 'radial-gradient(circle at 30% 30%,#2f6f8f,#0d2a40 70%)')
h = re.sub(r'<div id="foot">v[^<]*</div>', '<div id="foot">v2.0.0 · 2026.12.18 · 지도: 카카오맵</div>', h)
# 장소 이름 글씨: 밝은 카카오 지도 위라 흰 글씨 대신 진한 글씨 + 흰 테두리
h = h.replace('.pl{position:absolute;left:36px;top:7px;white-space:nowrap;font:600 12.5px/1.25 var(--sans);color:#fff;text-shadow:0 1px 2px rgba(0,0,0,.8),0 0 6px rgba(0,0,0,.5);pointer-events:none}',
              '.pl{position:absolute;left:36px;top:7px;white-space:nowrap;font:700 12.5px/1.25 var(--sans);color:#1E1D1A;text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 5px #fff;pointer-events:none}')
h = h.replace('#foot{position:fixed;left:20px;bottom:12px;z-index:700;font-size:11px;color:rgba(255,255,255,.78);text-shadow:0 1px 2px rgba(0,0,0,.7)}',
              '#foot{position:fixed;left:20px;bottom:12px;z-index:700;font-size:11px;color:#4A463F;text-shadow:0 0 3px #fff}')
h = h.replace('</style>', '.kpop-in{pointer-events:none}\n</style>', 1)

# 3) 비밀번호 문 → 서버 로그인(같은 비밀번호, 섞은 값은 서버만)
i = h.index('/* ───────── 비밀번호 문', h.index('<script>\n{\n')); j = h.index('gLoad();\n', i) + len('gLoad();\n')
gate = r'''/* ───────── 비밀번호 문 — 서버가 확인하고 이 기기를 1년 기억(값은 어디에도 남기지 않음) ───────── */
const GATE={mode:'wait'};
function gMode(m,msg,err){
  GATE.mode=m;
  $('#gp0').hidden=m!=='change';$('#gp1').hidden=!['enter','set','change'].includes(m);$('#gp2').hidden=!['set','change'].includes(m);
  $('#gp1').placeholder=m==='enter'?'비밀번호':'새 비밀번호';
  $('#gbtn').textContent=m==='enter'?'열기':m==='set'?'정하고 열기':m==='change'?'바꾸기':'다시 해 보기';
  $('#gbtn').disabled=m==='wait';
  $('#gchg').hidden=!(m==='change');$('#gchg').textContent='돌아가기';
  const p=$('#gmsg');p.textContent=msg;p.classList.toggle('err',!!err);
  ['#gp0','#gp1','#gp2'].forEach(k=>$(k).value='');
  const first=['#gp0','#gp1'].map(k=>$(k)).find(e=>!e.hidden);if(first)setTimeout(()=>first.focus(),60);
}
function gOpen(){$('#gate').classList.add('off');window.TextFit&&TextFit.run&&TextFit.run()}
function gLoad(){
  const T=window.__TRAVEL__||{};
  if(T.authed)return gOpen();
  if(T.noGate)return gMode('set','처음 여는 날이에요. 이 앱을 열 때 쓸 비밀번호를 정해 주세요. 네 자리 이상이면 됩니다.');
  gMode('enter','비밀번호를 넣어 주세요. 한 번 열면 이 기기는 1년 동안 기억합니다.');
}
window.tvChangePw=()=>{$('#gate').classList.remove('off');gMode('change','지금 비밀번호와 새 비밀번호를 넣어 주세요.')};
$('#gchg').addEventListener('click',()=>{if((window.__TRAVEL__||{}).authed)gOpen();else gLoad()});
$('#gform').addEventListener('submit',async e=>{
  e.preventDefault();const m=GATE.mode,a=$('#gp0').value,b=$('#gp1').value,c=$('#gp2').value;
  if(m==='wait')return;
  if((m==='set'||m==='change')&&b.length<4)return gMode(m,'네 자리 이상으로 정해 주세요.',true);
  if((m==='set'||m==='change')&&b!==c)return gMode(m,'두 칸이 서로 다릅니다. 다시 넣어 주세요.',true);
  $('#gbtn').disabled=true;
  try{
    const r=await fetch(m==='enter'?'/api/login':'/api/passwd',{method:'POST',headers:{'content-type':'application/json'},credentials:'same-origin',
      body:JSON.stringify(m==='enter'?{pw:b}:{old:a,pw:b})});
    const j=await r.json().catch(()=>({}));
    if(r.ok){if(m==='change'){toast('비밀번호를 바꿨습니다');return gOpen()}location.reload();return}
    gMode(m,j.message||'비밀번호가 맞지 않습니다.',true);
  }catch{gMode(m,'서버에 닿지 못했습니다. 잠시 뒤 다시 해 주세요.',true)}
  finally{$('#gbtn').disabled=GATE.mode==='wait'}
});
gLoad();
'''
h = h[:i] + gate + h[j:]

# 4) 브랜드 아래 작은 줄: 비밀번호 바꾸기·나가기
h = h.replace('<p id="brandsub">', '<p id="brandsub">', 1)
h = h.replace('</header>', '  <p class="acct"><a href="#" onclick="tvChangePw();return false">비밀번호 바꾸기</a> · <a href="/logout">이 기기에서 나가기</a></p>\n</header>', 1)
h = h.replace('</style>', '#brand .acct{margin:6px 0 0;font-size:11.5px}#brand .acct a{color:var(--muted)}body.open #brand .acct,body.sheet #brand .acct{display:none}\n</style>', 1)

# 5) 카카오 지도는 SDK를 다 받은 뒤에 앱을 시작
i = h.index('<script>\n{\n')
h = h[:i] + '<script>\nkakao.maps.load(()=>{\n' + h[i + len('<script>\n{\n'):]
k = h.rindex('connect();\n}\n</script>')
h = h[:k] + 'connect();\n});\n</script>' + h[k + len('connect();\n}\n</script>'):]

assert 'SEED=[{' not in h and '아빠' in h
# 공개 저장소에 들어가니 가족 기록에서 온 예시 문구는 일반 예시로 바꾼다
for a, b in [('블로그에는 동네국수 세트 값만 적혀 있어서 나머지는 비어 있습니다.', '적힌 값만 보입니다.'),
             ('예: 신화관 1박', '예: 숙소 1박'),
             ('예: 큰아이가 첨성대 보고 싶대', '예: 아이가 보고 싶다는 곳'),
             ('예: 10살, 7살', '예: 초등학생 둘')]:
    h = h.replace(a, b)
open(dst, 'w', encoding='utf-8').write(h)
print('ok', len(h), 'seed trips', len(seed))
