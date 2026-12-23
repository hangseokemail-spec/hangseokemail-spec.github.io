#!/usr/bin/env python3
"""색만 바꾼 견주기 점검. python3 check.py [-v]   끝 줄이 '어긋남 0'이면 통과.
브라우저(1366×1024)에서 s1…s6.html과 index.html을 열어 잰다.
 1. 네 벌의 틀에서 색 변수를 뺀 HTML이 글자까지 같은가. 색 변수는 '--이름:#rrggbb'뿐인가
 2. 틀 안 모든 요소의 자리, 크기, 글꼴(이름, 크기, 굵기, 줄 높이, 글자 사이)이 네 벌에서 같은가
 3. 글자 대비: 글자를 지운 화면을 찍어 글자 상자 밑의 실제 바탕 화소와 견준다. 24px까지 4.5, 그보다 크면 3.
    글자 상자는 줄 상자에서 위아래를 덜어 글자 크기의 0.86배 높이만 본다(어림). 상자의 1%가 안 되는 색은 가장자리 번짐으로 보고 뺀다
 4. 보이는 글자가 11px 아래로 내려가지 않는가, 글자 상자가 틀 밖으로 나가거나 서로 겹치지 않는가
 5. 한 화면이 1366×1024에 들어가는가, 바깥 파일을 부르지 않는가, index.html의 틀이 세트 html과 같은가,
    건너뛰는 단추가 44px 이상인가, palettes.json의 값이 화면의 값과 같은가
대비 식은 study/tools/color.py의 contrast를 쓴다."""
import base64, io, json, os, re, subprocess, sys, time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(STUDY, 'tools'))
from color import contrast, oklch, WORDS  # noqa: E402
from PIL import Image  # noqa: E402

JS = r"""
const {chromium}=require('playwright');
const HIDE='.frame,.frame *{color:transparent!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important;text-decoration-color:transparent!important}.frame svg text,.frame svg tspan{fill:transparent!important;stroke:transparent!important}';
const PROBE=()=>{
 const r2=n=>Math.round(n*100)/100, out={frames:[],small:[],nav:[],sets:[],caps:[]};
 out.doc=[document.documentElement.scrollWidth,document.documentElement.scrollHeight];
 for(const s of document.querySelectorAll('.set')){const b=s.getBoundingClientRect();out.sets.push([s.id,r2(b.width),r2(b.height),s.scrollWidth,s.scrollHeight])}
 for(const a of document.querySelectorAll('.nav a')){const b=a.getBoundingClientRect();out.nav.push([r2(b.width),r2(b.height)])}
 for(const c of document.querySelectorAll('.cap .l2,.cap .l1,.hd h1,.hd p'))if(c.scrollWidth>c.clientWidth+1)out.caps.push(c.textContent.slice(0,30));
 const texts=root=>{const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),a=[];let n;
  while(n=w.nextNode()){if(!n.nodeValue.trim())continue;const e=n.parentElement,cs=getComputedStyle(e);
   if(cs.visibility==='hidden'||cs.display==='none')continue;
   const rg=document.createRange();rg.selectNodeContents(n);const rs=[...rg.getClientRects()].filter(q=>q.width>0&&q.height>0);
   if(!rs.length)continue;let op=1;for(let p=e;p&&p!==root.parentElement;p=p.parentElement)op*=+getComputedStyle(p).opacity;
   const svg=e instanceof SVGElement;
   a.push({t:n.nodeValue.trim().slice(0,24),rs:rs.map(q=>[q.left,q.top,q.width,q.height]),c:svg?cs.fill:cs.color,fs:parseFloat(cs.fontSize),fw:cs.fontWeight,op,deco:!!e.closest('[data-deco]')})}
  return a};
 for(const t of texts(document.body)){if(t.fs<11)out.small.push([t.t,t.fs])}
 for(const f of document.querySelectorAll('.frame')){
  const o=f.getBoundingClientRect(),c=f.cloneNode(true);c.removeAttribute('style');
  const els=[...f.querySelectorAll('*')].map(e=>{const b=e.getBoundingClientRect(),cs=getComputedStyle(e);
   return [e.tagName,r2(b.left-o.left),r2(b.top-o.top),r2(b.width),r2(b.height),cs.fontFamily,cs.fontSize,cs.fontWeight,cs.fontStyle,cs.lineHeight,cs.letterSpacing,cs.textAlign,cs.display,cs.borderTopWidth+' '+cs.borderLeftWidth,cs.strokeWidth,cs.opacity,cs.transform].join('|')});
  const tx=texts(f).map(t=>({...t,rs:t.rs.map(q=>[r2(q[0]-o.left),r2(q[1]-o.top),r2(q[2]),r2(q[3])])}));
  out.frames.push({set:f.closest('.set').id,style:f.getAttribute('style'),html:c.outerHTML,els,tx,box:[o.left+scrollX,o.top+scrollY,o.width,o.height]})}
 return out};
(async()=>{const [dir,...ids]=process.argv.slice(1);const b=await chromium.launch();const res={};
 await Promise.all(ids.map(async id=>{const p=await b.newPage({viewport:{width:1366,height:1024}});
  await p.goto('file://'+dir+'/'+id+'.html');await p.evaluate(()=>document.fonts.ready);
  const r=await p.evaluate(PROBE);
  if(id!=='index'){await p.addStyleTag({content:HIDE});
   for(const f of r.frames){const [x,y,w,h]=f.box;f.png=(await p.screenshot({clip:{x,y,width:w,height:h}})).toString('base64')}}
  else for(const f of r.frames){delete f.els;delete f.tx}
  res[id]=r;await p.close()}));
 await b.close();process.stdout.write(JSON.stringify(res))})();
"""

VAR = re.compile(r'^(--[a-z0-9-]+:#[0-9a-f]{6};)+$')
BAD = []
VERB = '-v' in sys.argv


def bad(where, msg):
    BAD.append(f'{where}: {msg}')


def rgb_of(css):
    m = re.match(r'rgba?\(([^)]+)\)', css)
    if not m:
        return None, 0
    p = [float(x) for x in re.split(r'[,\s/]+', m.group(1).strip()) if x]
    return '#%02x%02x%02x' % tuple(round(x) for x in p[:3]), (p[3] if len(p) > 3 else 1)


def text_contrast(fr, where, low):
    im = Image.open(io.BytesIO(base64.b64decode(fr['png']))).convert('RGB')
    W, H = im.size
    boxes = []
    for t in fr['tx']:
        if t['deco']:
            continue
        col, a = rgb_of(t['c'])
        if col is None or a < 1 or t['op'] < 1:
            bad(where, f'글자 "{t["t"]}"가 반투명하거나 색을 읽을 수 없다({t["c"]}, opacity {t["op"]})')
            continue
        need = 3.0 if t['fs'] > 24 else 4.5
        worst = 99
        for x, y, w, h in t['rs']:
            cut = max(0, (h - 0.86 * t['fs']) / 2)  # 줄 상자가 아니라 글자가 실제로 놓이는 높이(글자 크기의 0.86배)만 본다
            y, h = y + cut, h - 2 * cut
            if x < -0.5 or y < -0.5 or x + w > W + 0.5 or y + h > H + 0.5:
                bad(where, f'글자 "{t["t"]}"가 틀 밖으로 나갔다({x},{y},{w},{h})')
            boxes.append((x, y, x + w, y + h, t['t']))
            crop = im.crop((max(0, int(x)), max(0, int(y)), min(W, int(x + w) + 1), min(H, int(y + h) + 1)))
            n = crop.size[0] * crop.size[1]
            for cnt, px in crop.getcolors(n) or []:
                if cnt >= max(2, n * 0.01):  # 상자의 1%가 넘는 바탕색만 센다(가장자리 번짐은 뺀다)
                    worst = min(worst, contrast(col, '#%02x%02x%02x' % px))
        low.append((round(worst, 2), t['t'], t['fs']))
        if worst < need:
            bad(where, f'글자 "{t["t"]}"({t["fs"]}px, {col}) 대비 {worst:.2f} < {need}')
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            if a[4] == b[4]:
                continue
            ox, oy = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
            if ox > 1.5 and oy > 3:
                bad(where, f'글자 "{a[4]}"와 "{b[4]}"가 겹친다')


def hue_name(h):
    """채도가 있는 색이 정해진 뜻의 네 색상 가운데 어디에 드는가(oklch 색상 각, 우리가 정한 구간)."""
    L, C, H = oklch(h)
    if C < 0.05:
        return None
    for name, a, b in (('빨강', 0, 50), ('빨강', 345, 360), ('노랑', 70, 115), ('초록', 120, 170), ('파랑', 225, 275)):
        if a <= H <= b:
            return name
    return None


def meaning(pal):
    """s1, s4: 오름·증가는 빨강, 내림·감소는 파랑. s4는 꾸밈에 빨강, 파랑, 초록, 노랑을 쓰지 않는다. 일부러 넣은 실패는 실제로 어겨야 한다."""
    for sid in ('s1', 's4'):
        if sid not in pal:
            continue
        for v in pal[sid]['variants']:
            c = {x['var']: x['hex'] for x in v['roles']}
            wrong = []
            if hue_name(c['up']) != '빨강':
                wrong.append(f'up {c["up"]}')
            if hue_name(c['down']) != '파랑':
                wrong.append(f'down {c["down"]}')
            if sid == 's4':
                wrong += [f'{k} {x}={hue_name(x)}' for k, x in c.items() if k not in ('up', 'down', 'wait', 'on-wait') and hue_name(x)]
                if hue_name(c['wait']) != '노랑':
                    wrong.append(f'wait {c["wait"]}')
            w = f'{sid}.{v["no"]}'
            if v['fail'] and not wrong:
                bad(w, '일부러 넣은 실패인데 정해진 뜻을 어긴 곳이 없다')
            if not v['fail'] and wrong:
                bad(w, f'정해진 색 뜻을 어겼다: {wrong}')
            if v['fail']:
                print(f'{w} 일부러 넣은 실패가 어긴 곳: {", ".join(wrong)}')


def main():
    t0 = time.time()
    ids = sorted(f[:-5] for f in os.listdir(HERE) if re.fullmatch(r's[1-6]\.html', f))
    P = json.load(open(f'{HERE}/palettes.json'))
    pal = {S['id']: S for S in P['sets']}
    # 바깥 파일
    for i in ids + ['index']:
        src = open(f'{HERE}/{i}.html').read()
        for pat in (r'<link\b', r'<script\b', r'@import', r'url\(', r'\bsrc=', r'<iframe', r'currentColor'):
            if re.search(pat, src, re.I):
                bad(i + '.html', f'쓰면 안 되는 것: {pat}')
        for h in re.findall(r'href="([^"]+)"', src):
            if not re.fullmatch(r'#s[1-6]|s[1-6]\.html', h):
                bad(i + '.html', f'바깥 주소 {h}')
    env = dict(os.environ, NODE_PATH=os.environ.get('NODE_PATH', '/opt/node-tools/node_modules'))
    r = subprocess.run(['node', '-e', JS, HERE] + ids + ['index'], capture_output=True, text=True, env=env, timeout=55)
    if r.returncode:
        print(r.stderr[-800:])
        sys.exit(2)
    R = json.loads(r.stdout)
    for i in ids:
        D = R[i]
        if D['doc'] != [1366, 1024]:
            bad(i, f'한 화면 크기가 {D["doc"]}')
        for s in D['sets']:
            if s[1:] != [1366, 1024, 1366, 1024]:
                bad(i, f'세트 칸이 넘친다 {s}')
        for s in D['small']:
            bad(i, f'11px보다 작은 글자 "{s[0]}" {s[1]}px')
        for c in D['caps']:
            bad(i, f'설명 줄이 잘린다 "{c}"')
        F = D['frames']
        if len(F) != 4:
            bad(i, f'틀이 {len(F)}개')
            continue
        low = []
        for n, f in enumerate(F):
            w = f'{i}.{n+1}'
            if not VAR.match(f['style'] or ''):
                bad(w, '틀의 style에 색 변수 말고 다른 것이 있다')
            if f['html'] != F[0]['html']:
                bad(w, '색을 뺀 문서 구조나 글이 1번과 다르다')
            if f['els'] != F[0]['els']:
                d = [(a, b) for a, b in zip(f['els'], F[0]['els']) if a != b][:2]
                bad(w, f'요소의 자리, 크기, 글꼴이 1번과 다르다 {d}')
            if [(t['t'], t['rs'], t['fs'], t['fw']) for t in f['tx']] != [(t['t'], t['rs'], t['fs'], t['fw']) for t in F[0]['tx']]:
                bad(w, '글자 상자가 1번과 다르다')
            if f['box'][2:] != [P['frame_px'][0], P['frame_px'][1]]:
                bad(w, f'틀 크기 {f["box"][2:]}')
            got = dict(x.split(':') for x in f['style'].strip(';').split(';'))
            want = {'--' + x['var']: x['hex'] for x in pal[i]['variants'][n]['roles']}
            if got != want:
                bad(w, 'palettes.json의 값과 화면의 값이 다르다')
            text_contrast(f, w, low)
        if len({f['style'] for f in F}) != 4:
            bad(i, '색이 같은 벌이 있다')
        # index.html의 틀이 세트 html과 같은가
        G = [f for f in R['index']['frames'] if f['set'] == i]
        if [(f['style'], f['html']) for f in G] != [(f['style'], f['html']) for f in F]:
            bad(i, 'index.html의 틀이 세트 html과 다르다')
        low.sort()
        print(f'{i}: 네 벌 같음, 요소 {len(F[0]["els"])}개 × 4, 글자 {len(F[0]["tx"])}곳 × 4, 가장 낮은 대비 {low[0][0]} ("{low[0][1]}" {low[0][2]}px)')
        if VERB:
            for x in low[:6]:
                print('   ', x)
    X = R['index']
    if X['doc'][0] != 1366 or X['doc'][1] != 1024 * len(ids):
        bad('index', f'문서 크기 {X["doc"]}, 세트 {len(ids)}개')
    for s in X['sets']:
        if s[1:] != [1366, 1024, 1366, 1024]:
            bad('index', f'세트 칸이 넘친다 {s}')
    if [s[0] for s in X['sets']] != ids:
        bad('index', f'세트 차례 {[s[0] for s in X["sets"]]}')
    for a in X['nav'] + [a for i in ids for a in R[i]['nav']]:
        if min(a) < 44:
            bad('건너뛰는 단추', f'{a} < 44px')
    for s in X['small']:
        bad('index', f'11px보다 작은 글자 "{s[0]}" {s[1]}px')
    meaning(pal)
    for S in P['sets']:  # 환경, 이미지, 맥락은 정해진 낱말만
        for v in S['variants']:
            for k in ('env', 'image', 'context'):
                for x in v[k]:
                    if x not in WORDS[k]:
                        bad(f'{S["id"]}.{v["no"]}', f'{k}에 정해지지 않은 낱말 "{x}"')
    for b in BAD:
        print('X', b)
    print(f'어긋남 {len(BAD)} · 세트 {len(ids)}개 · {time.time()-t0:.1f}초')
    sys.exit(1 if BAD else 0)


if __name__ == '__main__':
    main()
