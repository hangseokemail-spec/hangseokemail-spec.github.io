import copy, math, random, re, sys, zipfile
from pptx import Presentation
from pptx.util import Emu
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
PX = 9525                       # 화면은 1280×720px로 셈한다
NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
FONT = 'Pretendard'
esc = lambda s: s.replace('&', '&amp;').replace('<', '&lt;').replace('"', '&quot;')
E = lambda v: int(round(v * PX))
def mix(a, b, t): return ''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02X}' for i in (0, 2, 4))
def solid(c, al=None): return f'<a:solidFill><a:srgbClr val="{c}">' + (f'<a:alpha val="{int(al*1000)}"/>' if al is not None else '') + '</a:srgbClr></a:solidFill>'
def curve(P):                   # 점들을 지나는 매끈한 닫힌 곡선(캣멀롬 → 베지어)
    n, o = len(P), [('M', P[0])]
    for i in range(n):
        a, b, c, d = P[i-1], P[i], P[(i+1) % n], P[(i+2) % n]
        o.append(('C', (b[0]+(c[0]-a[0])/6, b[1]+(c[1]-a[1])/6), (c[0]-(d[0]-b[0])/6, c[1]-(d[1]-b[1])/6), c))
    return o + [('Z',)]
def poly(P, close=True): return [('M', P[0])] + [('L', p) for p in P[1:]] + ([('Z',)] if close else [])
def oval(x, y, rx, ry, rot=0, n=0):
    c, s, h = math.cos(rot), math.sin(rot), .5523
    q = lambda u, v: (x+rx*u*c-ry*v*s, y+rx*u*s+ry*v*c)
    return [('M', q(1, 0)), ('C', q(1, h), q(h, 1), q(0, 1)), ('C', q(-h, 1), q(-1, h), q(-1, 0)), ('C', q(-1, -h), q(-h, -1), q(0, -1)), ('C', q(h, -1), q(1, -h), q(1, 0)), ('Z',)]

class Deck:
    def __init__(s, title):
        s.P = Presentation(); s.P.slide_width, s.P.slide_height = Emu(1280*PX), Emu(720*PX)
        s.P.core_properties.title = title; s.P.core_properties.author = ''
        th = [r.target_part for r in s.P.slide_master.part.rels.values() if r.reltype.endswith('/theme')][0]
        x = th.blob.decode('utf-8')
        th._blob = re.sub(r'(<a:(?:latin|ea) typeface=")[^"]*(")', rf'\g<1>{FONT}\2', x).encode('utf-8')
        s.lay = s.P.slide_layouts[5]
        for ph in list(s.lay.placeholders):
            if ph.placeholder_format.type != 1 and ph.placeholder_format.idx: ph._element.getparent().remove(ph._element)
    def slide(s, bg, title, box, size, color, note, **k):
        z = s.P.slides.add_slide(s.lay); z.background.fill.solid()
        from pptx.dml.color import RGBColor
        z.background.fill.fore_color.rgb = RGBColor.from_string(bg)
        t = z.shapes.title; t.name = '제목'; z.notes_slide.notes_text_frame.text = note
        S = Slide(z); S.title = t
        x, y, w, h = box; t.left, t.top, t.width, t.height = E(x), E(y), E(w), E(h)
        old = t._element.txBody; new = parse_xml(S.body(title, size, color, **{'bold': True, **k})); old.getparent().replace(old, new)
        return S
class Slide:
    def __init__(s, z): s.z, s.t, s.n = z, z.shapes._spTree, 100; s.fx = []
    def id(s): s.n += 1; return s.n
    def body(s, tx, size, color, bold=False, align='l', anchor='t', lh=1.12, sp=0):
        ps = ''
        for ln in tx.split('\n'):                      # *별표* 사이는 굵게, {색|글}은 다른 색
            rs = ''
            for part in re.split(r'(\{[0-9A-F]{6}\|[^}]*\}|\[\d+\|[^\]]*\])', ln):
                if not part: continue
                c, z, w = color, size, part
                if part[0] == '{': c, w = part[1:-1].split('|')
                if part[0] == '[': z, w = part[1:-1].split('|'); z = float(z)
                rs += f'<a:r><a:rPr lang="ko-KR" altLang="en-US" sz="{int(z*100)}" b="{int(bold)}" spc="{int(sp*100)}" dirty="0">{solid(c)}<a:latin typeface="{FONT}"/><a:ea typeface="{FONT}"/></a:rPr><a:t>{esc(w)}</a:t></a:r>'
            ps += f'<a:p><a:pPr algn="{align}"><a:lnSpc><a:spcPct val="{int(lh*100000)}"/></a:lnSpc><a:spcBef><a:spcPts val="0"/></a:spcBef><a:buNone/></a:pPr>{rs}</a:p>'
        return f'<p:txBody {NS}><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="{anchor}"><a:noAutofit/></a:bodyPr><a:lstStyle/>{ps}</p:txBody>'
    def put(s, name, geom, box, fill, line=None, lw=0, rot=0, alt='', body='', tb=False, dash=None):
        i = s.id(); x, y, w, h = box
        ln = f'<a:ln w="{max(0,E(lw))}" cap="rnd">{solid(line)}{f"""<a:prstDash val="{dash}"/>""" if dash else ""}<a:round/></a:ln>' if line else '<a:ln><a:noFill/></a:ln>'
        s.t.append(parse_xml(f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{i}" name="{esc(name)}" descr="{esc(alt)}"/><p:cNvSpPr{" txBox=%s1%s" % (chr(34), chr(34)) if tb else ""}/><p:nvPr/></p:nvSpPr>'
          f'<p:spPr><a:xfrm rot="{int(round(rot*60000)) % 21600000}"><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{max(1,E(w))}" cy="{max(1,E(h))}"/></a:xfrm>{geom}{fill or "<a:noFill/>"}{ln}</p:spPr>'
          + body + '</p:sp>'))
        return i
    def path(s, name, subs, fill, line=None, lw=0, rot=0, box=None, alt='', dash=None):
        """subs: 조각 길들. 모두 화면 px. box를 주면 도는 중심이 box의 가운데가 된다."""
        pts = [p for sub in subs for c in sub for p in c[1:]]
        x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts); x1, y1 = max(p[0] for p in pts), max(p[1] for p in pts)
        if box: x0, y0, x1, y1 = box[0], box[1], box[0]+box[2], box[1]+box[3]
        w, h = max(x1-x0, .01), max(y1-y0, .01); K = max(1, 3000/max(w, h))
        q = lambda p: f'<a:pt x="{int(round((p[0]-x0)*K))}" y="{int(round((p[1]-y0)*K))}"/>'
        d = ''
        for sub in subs:
            for c in sub:
                d += {'M': lambda: f'<a:moveTo>{q(c[1])}</a:moveTo>', 'L': lambda: f'<a:lnTo>{q(c[1])}</a:lnTo>',
                      'C': lambda: '<a:cubicBezTo>'+''.join(map(q, c[1:]))+'</a:cubicBezTo>', 'Z': lambda: '<a:close/>'}[c[0]]()
        nf = '' if fill else ' fill="none"'
        g = f'<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/><a:pathLst><a:path w="{max(1,int(round(w*K)))}" h="{max(1,int(round(h*K)))}"{nf}>{d}</a:path></a:pathLst></a:custGeom>'
        return s.put(name, g, (x0, y0, w, h), solid(fill) if fill and len(fill) == 6 else fill, line, lw, rot, alt, dash=dash)
    def pre(s, name, kind, box, fill, line=None, lw=0, rot=0, alt=''):
        return s.put(name, f'<a:prstGeom prst="{kind}"><a:avLst/></a:prstGeom>', box, solid(fill) if fill and len(fill) == 6 else fill, line, lw, rot, alt)
    def text(s, name, tx, box, size, color, rot=0, **k):
        return s.put(name, '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>', box, None, rot=rot, body=s.body(tx, size, color, **k), tb=True)
    # 움직임. 도착한 다음에 하나씩 저절로 이어진다
    def fade(s, i, ms=350, delay=0, together=False): s.fx.append(('fade', i, ms, delay, together))
    def wipe(s, i, ms=900, delay=0, together=False): s.fx.append(('wipe', i, ms, delay, together))
    def grow(s, i, ms=350, delay=0, together=False): s.fx.append(('grow', i, ms, delay, together))
    def spin(s, i, deg, ms, delay=0, together=False): s.fx.append(('spin', i, ms, delay, together, deg))
    def finish(s, ms):
        """모핑(없으면 흐려지며 바뀜) 다음에 p:timing. 차례는 clrMapOvr → transition → timing."""
        r = s.z._element
        r.append(parse_xml(f'''<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" {NS}><mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159"><p:transition spd="slow" xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" p14:dur="{ms}"><p159:morph option="byObject"/></p:transition></mc:Choice><mc:Fallback><p:transition spd="slow"><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>'''))
        if not s.fx: return
        c = [2]
        def n(): c[0] += 1; return c[0]
        groups = []
        for f in s.fx:
            if f[4] and groups: groups[-1].append(f)
            else: groups.append([f])
        o, inner, at = n(), '', 0
        for g in groups:
            gi, ef = n(), ''
            for j, f in enumerate(g):
                kind, sp, ms_, dl = f[:4]; e = n(); T = f'<p:tgtEl><p:spTgt spid="{sp}"/></p:tgtEl>'
                nt = 'afterEffect' if j == 0 else 'withEffect'
                show = lambda: f'<p:set><p:cBhvr><p:cTn id="{n()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>{T}<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
                filt = lambda a: f'<p:animEffect transition="in" filter="{a}"><p:cBhvr><p:cTn id="{n()}" dur="{ms_}"/>{T}</p:cBhvr></p:animEffect>'
                if kind == 'fade': pid, cls, sub, b = 10, 'entr', 0, show() + filt('fade')
                if kind == 'wipe': pid, cls, sub, b = 22, 'entr', 4, show() + filt('wipe(down)')
                if kind == 'grow':
                    pid, cls, sub, b = 53, 'entr', 16, show()
                    for a in ('ppt_w', 'ppt_h'):
                        b += f'<p:anim calcmode="lin" valueType="num"><p:cBhvr><p:cTn id="{n()}" dur="{ms_}" fill="hold"/>{T}<p:attrNameLst><p:attrName>{a}</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst><p:tav tm="0"><p:val><p:fltVal val="0"/></p:val></p:tav><p:tav tm="100000"><p:val><p:strVal val="#{a}"/></p:val></p:tav></p:tavLst></p:anim>'
                    b += filt('fade')
                if kind == 'spin':
                    pid, cls, sub = 8, 'emph', 0
                    b = f'<p:animRot by="{int(f[5]*60000)}"><p:cBhvr><p:cTn id="{n()}" dur="{ms_}" fill="hold"/>{T}<p:attrNameLst><p:attrName>r</p:attrName></p:attrNameLst></p:cBhvr></p:animRot>'
                ef += f'<p:par><p:cTn id="{e}" presetID="{pid}" presetClass="{cls}" presetSubtype="{sub}" fill="hold" nodeType="{nt}"><p:stCondLst><p:cond delay="{dl}"/></p:stCondLst><p:childTnLst>{b}</p:childTnLst></p:cTn></p:par>'
            inner += f'<p:par><p:cTn id="{gi}" fill="hold"><p:stCondLst><p:cond delay="{at}"/></p:stCondLst><p:childTnLst>{ef}</p:childTnLst></p:cTn></p:par>'
            at += max(f[2]+f[3] for f in g)
        r.append(parse_xml(f'''<p:timing {NS}><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst><p:par><p:cTn id="{o}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>{inner}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'''))

def shrink(f):
    z = zipfile.ZipFile(f); d = [(n, z.read(n)) for n in z.namelist() if 'thumbnail' not in n]; z.close()
    with zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as o:
        for n, b in d: o.writestr(n, re.sub(rb'<Relationship [^>]*thumbnail[^>]*/>', b'', b) if n == '_rels/.rels' else b)
def check(f):
    """파워포인트가 '고치겠다'고 할 만한 것을 찾는다. 하나라도 있으면 멈춘다."""
    bad, prev = [], None
    for k, z in enumerate(Presentation(f).slides, 1):
        r = z._element; tags = [c.tag.split('}')[1] for c in r]
        order = ['cSld', 'clrMapOvr', 'AlternateContent', 'timing', 'extLst']
        if [order.index(t) for t in tags] != sorted(order.index(t) for t in tags): bad.append(f'{k}장: 묶음 차례 {tags}')
        ids = [e.get('id') for e in r.iter(qn('p:cNvPr'))]; nm = [e.get('name') for e in r.iter(qn('p:cNvPr'))]
        if len(ids) != len(set(ids)): bad.append(f'{k}장: 도형 id 겹침')
        m = [n for n in nm if n.startswith('!!')]
        if len(m) != len(set(m)): bad.append(f'{k}장: 모핑 이름 겹침 {[n for n in set(m) if m.count(n) > 1]}')
        tn = [e.get('id') for e in r.iter(qn('p:cTn'))]
        if len(tn) != len(set(tn)): bad.append(f'{k}장: 시간 id 겹침')
        for e in r.iter(qn('p:spTgt')):
            if e.get('spid') not in ids: bad.append(f'{k}장: 없는 도형을 가리킴 {e.get("spid")}')
        for e in r.iter(qn('a:off'), qn('a:ext')):
            if any(abs(int(e.get(a, 0))) > 2**31-1 for a in ('x', 'y', 'cx', 'cy')): bad.append(f'{k}장: 자리가 너무 큼')
        big = max([int(e.get('cx', 0)) for e in r.iter(qn('a:ext'))]+[int(e.get('cy', 0)) for e in r.iter(qn('a:ext'))])/914400
        if big > 169: bad.append(f'{k}장: 도형이 169인치를 넘음({big:.0f})')
        if any(p.tag == qn('p:pic') for p in r.iter()): bad.append(f'{k}장: 통그림')
        print(f'{k}장 도형 {len(ids)}, 앞 장과 이어지는 것 {len(set(m) & (prev or set()))}, 가장 큰 도형 {big:.0f}인치'); prev = set(m)
    print('검사 문제', len(bad), *bad, sep='\n' if bad else ' ')
    if bad: sys.exit(1)
# ───────── 여기부터 그림 ─────────
# 바퀴의 이름, 땅에서 솟은 줄, 달리는 점은 모두 '바퀴 한가운데를 가운데로 둔 큰 상자'다.
# 그래서 모핑은 도는 각도만 바꾸면 되고, 도중에도 원둘레를 벗어나지 않는다.
D = Deck('심장은 얼마나 빨리 뛸까')
CX, R = 640, 1180                      # 바퀴 가운데와 반지름(px)
STEP, PUSH, OUT = 9.8, 5.2, 9          # 이름 사이 각도, 고른 이름이 옆을 미는 각도, 둘째부터 화면 밖으로 더 미는 각도
H = 142                                # 맥박 하나의 높이
HALF = 32                              # 화면에 보이는 땅의 반쪽 각도. 온 폭 64도가 한 창
def wheel(S, top, names, at, pick, c, big=64):
    cy = top+R; hub = (CX-R, top, 2*R, 2*R)
    S.pre('!!바퀴', 'ellipse', hub, c['wheel'], alt='이름이 적힌 바퀴')
    for i, nm in enumerate(names):
        d = i-at; side = (d > 0)-(d < 0); a = d*STEP+side*((PUSH if pick else 0)+(OUT if abs(d) >= (2 if pick else 3) else 0))
        if abs(a) > 178: a = math.copysign(178, a)
        on = pick and d == 0; w = 620; y = 34 if on else 62
        S.text(f'!!이름 {nm}', nm, (CX-w/2, top+y, w, 2*(R-y)), big if on else 28, c['on'] if on else c['off'], rot=a, bold=True, align='ctr')
def beats(S, top, per, n, c, h=H):
    """per: 창 하나(64도)에 들어가는 수. 줄 하나가 한 번이다. 모자라면 화면 밖 땅속으로 보낸다."""
    cy = top+R; gap = 2*HALF/per if per else 999; wd = min(58, gap*20.6*1.02)
    for k in range(n):
        s_ = (k+1)//2*(1 if k % 2 else -1); a = s_*gap
        if per < 2 and s_: a = math.copysign(min(150, 60+abs(s_)*2), s_)     # 막이 열리듯 양옆으로 물러난다
        a = max(-175, min(175, a))
        hh = h*(1 if s_ % 2 == 0 or per < 30 else .78)
        b, y = wd/2, top+7                               # 아래는 땅에 이어지고 위로 갈수록 가늘다
        p = [('M', (CX-b, y)), ('C', (CX-b*.45, y-5), (CX-b*.2-1, top-hh*.35), (CX-1.6, top-hh)), ('L', (CX+1.6, top-hh)), ('C', (CX+b*.2+1, top-hh*.35), (CX+b*.45, y-5), (CX+b, y)), ('Z',)]
        S.path(f'!!한 번 {k:02d}', [p], c['beat'], None, 0, rot=a, box=(CX-R-h, top-h, 2*(R+h), 2*(R+h)))
def ruler(S, top, color, tx):
    """점이 달리는 길이자 화면 폭의 길이를 알리는 자. 바퀴와 한가운데가 같은 둥근 선"""
    r = R+H+21; P = lambda a, q=r: (CX+q*math.sin(math.radians(a)), top+R-q*math.cos(math.radians(a)))
    S.path('!!자', [[('M', P(-28))]+[('L', P(a)) for a in range(-27, 29)]], None, color, 2.5, dash='sysDot', alt=f'{tx}를 나타내는 자')
    S.text('!!자의 길이', tx, (CX-170, top+R-r-56, 340, 2*(r+56)), 28, color, rot=19, bold=True, align='ctr')
def page(names, at, c, num=None, unit='', say='', q='', per=0, note='', n=65, top=505, big=64, ms=2000, run=True, numsize=250, start=None, wide='화면 폭 3초', wait=None):
    if num:
        w = sum(.62 if ch.isdigit() else .3 for ch in num)*numsize*1.333
        S = D.slide(c['bg'], num, (44, -24 if numsize > 270 else 0, 1230, 400 if numsize > 270 else 350), numsize, c['num'], note, lh=.95, sp=-6)
    else: S = D.slide(c['bg'], q, (56, 18, 1100, 240), 76, c['num'], note, lh=1.15)
    beats(S, top, per, n, c); wheel(S, top, names, at, bool(num), c, big)
    t = S.title._element; S.t.remove(t); S.t.append(t)
    if not num:                          # 가시 하나의 뜻을 첫 장에서 알린다
        S.path('가시 하나를 가리키는 선', [[('M', (CX+12, top-H+6)), ('L', (CX+64, top-H-36))]], None, c['num'], 3)
        S.text('가시 하나의 뜻', '솟은 줄 하나가 심장 한 번', (CX+76, top-H-58, 420, 46), 28, c['num'], bold=True)
    if num:
        ruler(S, top, c['num'], wide)
        dot = S.pre('달리는 점', 'ellipse', (0, 0, 10, 10), c['run'], alt='3초 동안 왼쪽 끝에서 오른쪽 끝까지 달리는 점')
        S.t.remove(S.t[-1]); h = H+34
        dot = S.path('달리는 점', [oval(CX, top-h+13, 13, 13)], c['run'], None, 0, rot=-HALF, box=(CX-R-h, top-h, 2*(R+h), 2*(R+h)), alt='창 하나를 달리는 점')
        S.grow(t.nvSpPr.cNvPr.get('id'), 320)
        uy, us, ss = (84, 40, 30) if num == '1,260' else (34, 48, 34) if numsize > 270 else (116, 40, 30)
        S.fade(S.text('단위', unit, (44+w+34, uy, 1190-w, 80), us, c['num'], bold=True), 250)
        S.fade(S.text('풀이', say, (44+w+34, uy+us*2.05, 1190-w, 130), ss, c['num'], lh=1.22), 300)
        if wait:                         # 다음 한 번까지 기다리는 시간. 진한 토막이 화면 폭 3초
            x, y, ww = 44+w+34, 274, 1236-(44+w+34); S.fade(S.pre('기다림', 'rect', (x, y, ww, 26), mix(c['bg'], c['wheel'], .35), alt=f'다음 한 번까지 {wait}초'), 200)
            S.fade(S.pre('기다림 속 3초', 'rect', (x, y, ww*3/wait, 26), c['run']), 200, together=True)
            S.fade(S.text('3초', '3초', (x, y+30, 90, 40), 24, c['num'], bold=True), 200, together=True)
            S.fade(S.text('끝', f'{wait}초', (x+ww-120, y+30, 120, 40), 24, c['num'], bold=True, align='r'), 200, together=True)
        if run: S.fade(dot, 100); S.spin(dot, 2*HALF, run, together=False)
    S.finish(ms)

ANI = '땃쥐 벌새 생쥐 참새 햄스터 비둘기 토끼 고양이 여우 개 사람 사자 말 기린 하마 코끼리 대왕고래'.split()   # 가벼운 쪽에서 무거운 쪽으로
C0 = dict(bg='FFD9C7', wheel='E5341D', beat='E5341D', num='2A0A08', on='FFFFFF', off='FFE0D6', run='2A0A08')
C1 = dict(bg='FFC93C', wheel='E5341D', beat='E5341D', num='2A0A08', on='FFFFFF', off='FFE0D6', run='2A0A08')
C2 = dict(bg='BFE3EC', wheel='0E4C6D', beat='0E4C6D', num='06263A', on='FFFFFF', off='B7DCEA', run='E5341D')
C3 = dict(bg='FFD9C7', wheel='B3123A', beat='B3123A', num='2A0A08', on='FFFFFF', off='FFD0DA', run='2A0A08')
page(ANI, 8, C0, q='벌새의 심장은\n1분에 몇 번 뛸까', per=12, note='가벼운 동물부터 무거운 동물까지 한 줄로 바퀴에 적었다. 숫자를 하나씩 적게 한 다음 넘긴다. 땅에 솟은 줄 하나가 심장 한 번이라고 미리 말한다.')
page(ANI, 1, C1, '1,260', '1분에 뛰는 횟수', '가장 빠를 때 기록.\n솟은 줄은 3초 치', per=63, run=3000, numsize=215, note='파란목벌새, 1초에 21번까지 뛴다(미국야생동물연맹). 쉬거나 잠잘 때는 훨씬 느리다. 점이 3초에 화면을 지나가는 동안 줄 63개를 넘는다. 세어 보라고 하면 포기한다.')
page(ANI, 16, C2, '2', '1분에 뛰는 횟수', '깊이 잠수했을 때 가장 느린 값.\n다음 한 번은 30초 뒤에 온다', per=.1, run=3000, numsize=298, wait=30, note='대왕고래, 잠수 중 가장 낮은 값 2번. 물 위에서는 25~37번까지 오른다(Goldbogen 외 2019, PNAS). 점이 다 지나도록 줄이 하나뿐이다. 그대로 잠깐 조용히 둔다.')
page(ANI, 10, C3, '70', '1분에 뛰는 횟수', '가만히 앉아 있을 때.\n손목을 짚고 점과 견줘 보자', per=3.5, run=3000, note='사람이 쉴 때는 대개 1분에 60~100번이다. 70은 그 안의 한 값. 손목을 짚고 3초에 몇 번인지 세게 한다.')
BUG = '유산균 고초균 대장균 포도상구균 콜레라균 살모넬라 효모 아메바 짚신벌레 유글레나 클로렐라 붉은빵곰팡이 결핵균'.split()
K1 = dict(bg='D6F0B2', wheel='14613C', beat='14613C', num='0B2A1A', on='FFFFFF', off='BFE6CB', run='E0218A')
K2 = dict(bg='FBE3A6', wheel='9A4A12', beat='9A4A12', num='2E1504', on='FFFFFF', off='F6D9BE', run='14613C')
K3 = dict(bg='C9D6DB', wheel='26343B', beat='26343B', num='10181C', on='FFFFFF', off='B9CAD2', run='E5341D')
page(BUG, 2, K1, '72', '하루에 나뉘는 횟수', '먹이가 넉넉하면 20분마다 나뉜다.\n이번에는 화면 폭이 하루', per=72, n=73, wide='화면 폭 하루', run=2400, note='같은 틀에 다른 내용. 대장균이 먹이가 넉넉하고 따뜻할 때의 값이고 장 속에서는 훨씬 느리다. 바퀴의 이름은 순서 없이 늘어놓았다. 줄 하나가 한 번 나뉨이다. 이번에는 화면 폭이 24시간.')
page(BUG, 6, K2, '16', '하루에 나뉘는 횟수', '먹이가 넉넉하면\n한 시간 반에 한 번꼴로 나뉜다', per=16, n=73, wide='화면 폭 하루', run=2400, note='효모는 70~140분에 한 번(Key Numbers for Cell Biologists). 90분으로 셈하면 하루 16번이다.')
page(BUG, 12, K3, '1', '하루에 나뉘는 횟수', '한 번 나뉘는 데 18~24시간.\n약도 여섯 달쯤 먹는다', per=1.33, n=73, wide='화면 폭 하루', numsize=298, run=2400, note='결핵균은 먹이가 넉넉해도 18~24시간에 한 번(Logsdon과 Aldridge 2018). 느리게 나뉘는 균은 약이 듣는 때도 드물다. 약이 듣는 결핵은 대개 여섯 달 치료하고 처방에 따라 넉 달이나 아홉 달도 있다(미국 질병통제예방센터).')
D.P.save('demo.pptx'); shrink('demo.pptx'); check('demo.pptx')
