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
# 큰 그림 한 장을 실제 길이(µm)로 그려 두고, 장마다 카메라(가운데 x, y, 보이는 폭)만 바꾼다.
# 모든 도형이 같은 셈으로 함께 커지고 옮겨 가니 모핑이 카메라처럼 보인다.
D = Deck('이산화탄소 한 알을 따라 잎 속으로')
def noise(r, a): return 1 + r.uniform(-a, a)
class Cam:
    def __init__(s, S, cx, cy, w): s.S, s.k, s.ox, s.oy = S, 1280/w, 640-cx*1280/w, 360-cy*1280/w
    def p(s, q): return (s.ox+q[0]*s.k, s.oy+q[1]*s.k)
    def draw(s, name, subs, fill, line=None, um=0, lo=.5, hi=9, **k):
        S2 = [[(c[0],)+tuple(map(s.p, c[1:])) for c in sub] for sub in subs]
        return s.S.path(name, S2, fill, line, min(hi, max(lo, um*s.k)), **k)
def clip(P, a, b, c):                      # ax+by<=c 쪽만 남긴다
    o = []
    for i in range(len(P)):
        p, q = P[i-1], P[i]; dp, dq = a*p[0]+b*p[1]-c, a*q[0]+b*q[1]-c
        if (dp <= 0) != (dq <= 0): t = dp/(dp-dq); o.append((p[0]+(q[0]-p[0])*t, p[1]+(q[1]-p[1])*t))
        if dq <= 0: o.append(q)
    return o
def rcell(x0, y0, x1, y1, r, R, j=.8):       # 모서리가 둥글고 조금씩 삐뚤한 긴 세포
    P = []
    for cx, cy, a0 in ((x1-r, y0+r, -90), (x1-r, y1-r, 0), (x0+r, y1-r, 90), (x0+r, y0+r, 180)):
        P += [(cx+r*math.cos(math.radians(a0+t)), cy+r*math.sin(math.radians(a0+t))) for t in (0, 45, 90)]
    out = []
    for i, p in enumerate(P):
        out.append(p); q = P[(i+1) % len(P)]; L = math.hypot(q[0]-p[0], q[1]-p[1])
        for m in range(1, int(L//14)+1): t = m/(int(L//14)+1); out.append((p[0]+(q[0]-p[0])*t+R.uniform(-j, j), p[1]+(q[1]-p[1])*t))
    return out
def along(P, step, inset, R, skip=.0):       # 벽을 따라 줄지어 붙는 엽록체 자리
    n = len(P); cx, cy = sum(p[0] for p in P)/n, sum(p[1] for p in P)/n; out, d = [], step*.5
    for i in range(n):
        a, b = P[i], P[(i+1) % n]; L = math.hypot(b[0]-a[0], b[1]-a[1])
        while d < L:
            t = d/L; x, y = a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t; ux, uy = (b[0]-a[0])/L, (b[1]-a[1])/L
            if R.random() >= skip: out.append((x-uy*inset, y+ux*inset, math.atan2(uy, ux)))
            d += step
        d -= L
    keep = []
    for q in out:                          # 서로 겹치면 뒤의 것을 뺀다
        if all(math.hypot(q[0]-u[0], q[1]-u[1]) > step*.78 for u in keep): keep.append(q)
    return keep

def glow(c, a, b): return f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{solid(a)[13:-14]}</a:gs><a:gs pos="55000">{solid(c)[13:-14]}</a:gs><a:gs pos="100000">{solid(b)[13:-14]}</a:gs></a:gsLst><a:path path="circle"><a:fillToRect l="50000" t="50000" r="50000" b="50000"/></a:path><a:tileRect/></a:gradFill>'
AIR, WALL, CELL, GREEN, SKIN, SKINL, RED, NUC, INK, HOT = 'F4F1F7', '17877B', 'CDEBDD', '2C9A4B', 'F6C3D6', 'B4286C', 'D61C50', '7A4FB0', '241029', 'FF4B12'
ROUTE = [(40, 226), (40, 191), (41, 160), (52, 122), (57, 98), (57, 63), (65.6, 60)]
def leaf():
    """(이름, 조각 길, 채움, 선, 선 굵기µm, 주인공인가)"""
    R, L = random.Random(11), []
    # 위 겉껍질과 아래 겉껍질
    for tag, y0, y1 in (('위', 0, 19), ('아래', 181, 199)):
        x, i = -340, 0
        while x < 340:
            w = R.uniform(34, 52); x1 = x+w
            if tag == '아래' and x < 18 < x1+16: x1 = 18
            if tag == '아래' and x == 18: x = 62; x1 = x+w
            L.append((f'!!{tag} 겉껍질 {i}', [curve(rcell(x+.5, y0+R.uniform(-.8, .8), x1-.5, y1+R.uniform(-1, 1), 6, R))], SKIN, SKINL, .9, 0))
            if (i % 3 == 1 and x1 < 18) or x == 62 or (tag == '위' and i % 4 == 2) or (x > 62 and i % 3 == 0): L.append((f'!!{tag} 겉껍질 핵 {i}', [oval(x1-9, (y0+y1)/2+3, 4.2, 3.1, -.3)], NUC, None, 0, 0))
            x = x1; i += 1
    # 울타리 세포. 주인공 세포는 62~96
    x, i, pal = -338, 0, []
    while x < 340:
        w = R.uniform(20, 26)
        if x < 52 and -8 < 52-(x+w) < 16: pal += [(x, 52, i), (62, 97, i+1)]; x = 98; i += 2; continue   # 공기 틈 하나와 주인공 세포
        pal.append((x, x+w, i)); x += w+R.choice([.8, 1, 1.4, 3.5]); i += 1
    for a, b, i in pal:
        hero = a == 62
        P = rcell(a, 21+R.uniform(0, 1.5), b, (103 if hero else 98+R.uniform(-7, 7)), 9.5, R, .5)
        L.append((f'!!울타리 세포 {i}', [curve(P)], CELL, WALL, .8, hero))
        ch = [c for c in along(P, 9.3, 3.1, R, 0 if hero else .06)]
        if hero:
            ch = [c for c in ch if not (c[0] < 72 and 39 < c[1] < 83)]
            ch += [(65.3, 47.6, math.pi/2), (65.3, 74, math.pi/2)]
            L.append(('!!주인공 세포의 엽록체', [oval(x, y, 3.9, 2.2, t) for x, y, t in ch], GREEN, mix(GREEN, INK, .45), .22, 1))
            g = []
            for x, y, t in ch:
                for m in (-2.1, -.7, .8, 2.1):
                    for o in (-.75, 0, .75): c, s = math.cos(t), math.sin(t); q = lambda u, v: (x+u*c-v*s, y+u*s+v*c); v = o*(1-abs(m)*.18); g.append(poly([q(m-.45, v-.2), q(m+.45, v-.2), q(m+.45, v+.2), q(m-.45, v+.2)]))
            L.append(('!!주인공 세포 엽록체 속', g, mix(GREEN, INK, .5), None, 0, 1))
        else:
            L.append((f'!!엽록체 {i}', [oval(x, y, 3.8*noise(R, .12), 2.1, t) for x, y, t in ch], GREEN, '1B7436', .3, 0))
            if i % 3 == 0: L.append((f'!!핵 {i}', [oval((a+b)/2, 60+R.uniform(-20, 20), 4, 4.8)], NUC, None, 0, 0))
    # 해면 세포: 흩뿌린 점의 보로노이를 줄여 둥글린다
    pts = []
    for r_, y in enumerate((112, 137, 163)):
        for c in range(-11, 11): pts.append((c*31+(r_ % 2)*15+R.uniform(-6, 6), y+R.uniform(-5, 5)))
    room = lambda x, y: (6 < x < 88 and y > 128) or (34 < x < 74)
    vein = lambda x, y: math.hypot((x+128)/1.15, y-128) < 41
    for i, (x, y) in enumerate(pts):
        if room(x, y) or vein(x, y) or (R.random() < .12 and abs(x-60) > 60): continue
        P = [(x-24, y-20), (x+24, y-20), (x+24, y+20), (x-24, y+20)]
        for u, v in pts:
            if (u, v) != (x, y) and math.hypot(u-x, v-y) < 60: P = clip(P, u-x, v-y, (u*u+v*v-x*x-y*y)/2)
        P = clip(clip(P, 0, 1, 179), 0, -1, -106); n = len(P); cx, cy = sum(p[0] for p in P)/n, sum(p[1] for p in P)/n
        Q = []
        for t in range(12):                              # 가운데에서 쏘아 벽까지 거리를 재고 팔처럼 들쭉날쭉하게
            a = t*math.pi/6; dx, dy = math.cos(a), math.sin(a); far = 60
            for m in range(n):
                p, q = P[m-1], P[m]; ex, ey = q[0]-p[0], q[1]-p[1]; det = dx*ey-dy*ex
                if abs(det) > 1e-9:
                    u = ((p[0]-cx)*ey-(p[1]-cy)*ex)/det; w = ((p[0]-cx)*dy-(p[1]-cy)*dx)/det
                    if u > 0 and -1e-6 <= w <= 1.000001: far = min(far, u)
            far = min(far*(.95 if t % 2 else .84), 21); Q.append((cx+dx*far, cy+dy*far))
        L.append((f'!!해면 세포 {i}', [curve(Q)], CELL, WALL, .8, 0))
        L.append((f'!!해면 엽록체 {i}', [oval(a, b, 3.5, 2, t) for a, b, t in along(Q, 10.5, 3.4, R, .12)], GREEN, '1B7436', .3, 0))
        if i % 4 == 1: L.append((f'!!해면 핵 {i}', [oval(cx, cy, 4.3, 3.8)], NUC, None, 0, 0))
    # 잎맥: 물이 오는 붉은 관(위)과 당이 나가는 관(아래)
    vx, vy = -128, 128
    L.append(('!!잎맥 집', [oval(vx+math.cos(t)*36, vy+math.sin(t)*31, 6.6, 6, t) for t in (k*math.pi*2/17 for k in range(17))], 'E3F2D9', WALL, .8, 0))
    X = [(vx+(c-2)*9.4+(r_ % 2)*4.7, vy-19+r_*8.6, 4.3-r_*.35) for r_ in range(3) for c in range(5) if not (r_ == 0 and c in (0, 4))]
    L.append(('!!물관', [oval(x, y, r_, r_*1.05) for x, y, r_ in X], 'FFF3F5', RED, 1.7, 0))
    F = [(vx+(c-3)*6.4+(r_ % 2)*3.2, vy+9+r_*5.8, 2.7) for r_ in range(3) for c in range(7-r_)]
    L.append(('!!체관', [oval(x, y, r_, r_) for x, y, r_ in F], 'BFD9F2', '3563A8', .5, 0))
    # 기공의 문지기 세포 둘
    for sg, tag in ((-1, '왼'), (1, '오른')):
        q = [(4.6, 185.5), (6, 191), (4.8, 197.5), (9.5, 200.5), (17, 198), (20.5, 190), (16, 182.5), (8, 181)]
        L.append((f'!!문지기 세포 {tag}쪽', [curve([(40+sg*x, y) for x, y in q])], 'F08FB4', SKINL, .9, 1))
        L.append((f'!!문지기 두꺼운 벽 {tag}쪽', [curve([(40+sg*x, y) for x, y in ((4.6, 185.5), (6, 191), (4.8, 197.5), (7.4, 196), (8.6, 191), (7.2, 186.5))])], SKINL, None, 0, 1))
        L.append((f'!!문지기 엽록체 {tag}쪽', [oval(40+sg*x, y, 2.3, 1.4, .5*sg) for x, y in ((11, 186), (15.5, 190), (11.5, 195.5))], GREEN, None, 0, 1))
    # 주인공 엽록체. 벽에 붙어 세로로 서 있다
    hx, hy = 65.6, 60.5
    L.append(('!!엽록체 겉막', [oval(hx, hy, 2.75, 5.3, 0, 12)], 'BFE59A', '1C7A3A', .16, 1))
    L.append(('!!엽록체 속막', [oval(hx, hy, 2.5, 5.04, 0, 12)], None, '1C7A3A', .06, 1))
    G = [(-.85, -3.1), (.75, -2.3), (-1.15, -.7), (1.05, .35), (-.75, 1.75), (.8, 2.9)]; disc, lam = [], []
    for k, (gx, gy) in enumerate(G):
        for m in range(5):
            x = hx+gx+(m-2)*.24; h = .52-.04*abs(m-2); disc.append(curve([(x-.075, hy+gy-h), (x+.075, hy+gy-h), (x+.085, hy+gy), (x+.075, hy+gy+h), (x-.075, hy+gy+h), (x-.085, hy+gy)]))
    for a, b in ((0, 2), (2, 4), (1, 3), (3, 5), (0, 1), (4, 5)):
        p, q = G[a], G[b]; lam.append([('M', (hx+p[0], hy+p[1])), ('C', (hx+p[0], hy+(p[1]+q[1])/2), (hx+q[0], hy+(p[1]+q[1])/2), (hx+q[0], hy+q[1]))])
    L.append(('!!원반을 잇는 막', lam, None, '1C7A3A', .1, 1)); L.append(('!!초록 원반 더미', disc, '15803B', None, 0, 1))
    L.append(('!!녹말 알갱이', [oval(hx+.1, hy-4.05, .62, .36), oval(hx-.05, hy+4.1, .5, .32)], 'FFFFFF', 'A9C98B', .05, 1))
    return L
def gut():
    """작은창자 안벽. 폭 150, 높이 600µm 융털이 늘어서고 겉에 세포가 한 줄로 붙는다."""
    R, L = random.Random(4), []; PINK, PL, CORE, PUR = 'F59CBC', 'B01E5E', 'FBD9DF', '5B3C9E'
    base = 330
    for k in range(8):
        a, b = -1600+400*k, -1195+400*k; f = lambda x: base+165+14*math.sin(x/170)
        L.append((f'!!근육층 {k}', [poly([(a+(b-a)*t/12, f(a+(b-a)*t/12)) for t in range(13)]+[(b, base+560), (a, base+560)])], 'E9648C', None, 0, 0))
    for k in range(8):
        a, b = -1600+400*k, -1195+400*k; f = lambda x: base+165+14*math.sin(x/170)
        L.append((f'!!점막 밑 {k}', [poly([(a, base+20), (b, base+20)]+[(b+(a-b)*t/12, f(b+(a-b)*t/12)) for t in range(13)])], 'FFE8EC', None, 0, 0))
    xs = [-1480, -1235, -1010, -770, -540, -310, -55, 262, 500, 745, 985, 1230, 1470]
    def finger(x, h, w, lean, d=0):
        w2 = w/2-d; top = base-h+d
        return [(x-w2-16, base+60), (x-w2, base-40), (x-w2*.94+lean*.4, base-h*.45), (x-w2*.9+lean*.8, base-h*.8), (x-w2*.6+lean, top+w2*.32), (x+lean, top), (x+w2*.6+lean, top+w2*.32), (x+w2*.9+lean*.8, base-h*.8), (x+w2*.94+lean*.4, base-h*.45), (x+w2, base-40), (x+w2+16, base+60)]
    for i, x in enumerate(xs):
        hero = x == 262; h, w, ln = (600, 160, 0) if hero else (R.uniform(500, 640), R.uniform(135, 168), R.uniform(-40, 40))
        if x == -55: ln = -34; h = 560
        o, inn = finger(x, h, w, ln), finger(x, h, w, ln, 26)
        L.append((f'!!융털 {i}', [curve(o)], PINK, PL, 1.6, hero)); L.append((f'!!융털 속 {i}', [curve(inn)], CORE, mix(CORE, PL, .5), 1, hero))
        pts, md = [], finger(x, h, w, ln, 15)
        for a, b in zip(md[1:-2], md[2:-1]):
            n = max(1, int(math.hypot(b[0]-a[0], b[1]-a[1])//9))
            pts += [(a[0]+(b[0]-a[0])*k/n, a[1]+(b[1]-a[1])*k/n, math.atan2(b[1]-a[1], b[0]-a[0])) for k in range(n)]
        sep = []                                       # 세포와 세포 사이의 벽. 가까이 볼 세포 열 말고도 모든 융털에 긋는다
        for (a, b, t), (a2, b2, _) in zip(pts, pts[1:]):
            mx, my, u, v = (a+a2)/2, (b+b2)/2, -math.sin(t)*11.5, math.cos(t)*11.5
            if not (hero and mx < 262 and -143 < my < -57): sep.append([('M', (mx-u, my-v)), ('L', (mx+u, my+v))])
        L.append((f'!!세포 사이 벽 {i}', sep, None, mix(PINK, PL, .55), .55, hero))
        if hero: pts = [p for p in pts if not (p[0] < 262 and -141 < p[1] < -59)]
        L.append((f'!!세포핵 {i}', [oval(a, b, 5.2, 2.7, t+math.pi/2, 6) for a, b, t in pts], PUR, None, 0, hero))
        L.append((f'!!핏줄 {i}', [[('M', (x-9, base+90)), ('C', (x-14, base-h*.4), (x-20+ln, base-h*.6), (x-15+ln, base-h+66)), ('C', (x-6+ln, base-h+44), (x+10+ln, base-h+44), (x+17+ln, base-h+66)), ('C', (x+22+ln, base-h*.6), (x+14, base-h*.4), (x+13, base+90))]], None, 'D3163F', 6.5, hero))
    # 주인공 융털 왼쪽 벽의 세포 열과 그 겉의 솔. 세포 폭 8, 솔 길이 1, 굵기 0.1µm로 자에 맞춘다
    wall = lambda y: 190.2-(y+150)*.0157
    for m in range(10):
        y = -140+m*8; X0 = wall(y+4)-2.3; L.append((f'!!벽 세포 {m}', [curve(rcell(X0, y+.1, X0+25, y+7.9, 1.3, R, .1))], 'F5A5C0', PL, .16, 1))
        L.append((f'!!벽 세포핵 {m}', [oval(X0+16.5, y+4, 4.8, 2.7)], PUR, mix(PUR, INK, .4), .12, 1))
        br = []
        for q in range(44): yy = y+.3+q*.172; br.append(poly([(X0+.1, yy-.055), (X0-.95, yy-.055), (X0-1.02, yy), (X0-.95, yy+.055), (X0+.1, yy+.055)]))
        L.append((f'!!벽 세포의 솔 {m}', br, 'E0457F', None, 0, 1))
    return L

def mote(S, x, y, r, kind):                        # 따라가는 알갱이. 크기는 화면에서 일정하다
    if kind == '이산화탄소':
        for s_, n in ((-1, '왼쪽'), (1, '오른쪽')): S.pre(f'!!산소 {n}', 'ellipse', (x+s_*r*1.35-r*.86, y-r*.86, r*1.72, r*1.72), HOT, 'FFFFFF', max(1, r*.09), alt='산소 원자')
        S.pre('!!탄소', 'ellipse', (x-r, y-r, 2*r, 2*r), INK, 'FFFFFF', max(1, r*.09), alt='탄소 원자')
    else:
        S.path('!!포도당', [poly([(x+r*1.25*math.cos(math.radians(60*k)), y+r*1.25*math.sin(math.radians(60*k))) for k in range(6)])], 'FFC400', INK, max(1.5, r*.12), alt='포도당 한 알')
SOFT = {CELL: ('E9F8F0', 'A9DCC8'), SKIN: ('FDE6EE', 'F0A9C4'), 'F08FB4': ('F9BBD2', 'E56C9B'), 'F5A5C0': ('F9C3D4', 'EE8AAC'), 'BFE59A': ('DDF4BE', '9FD477')}
for _p in list(SOFT): SOFT[mix(_p, AIR, .8)] = tuple(mix(q, AIR, .8) for q in SOFT[_p])
def minimap(S, cam, at=None):
    """작은 잎 그림. 붉은 네모가 지금 보는 자리. at을 주면 세포를 덮지 않는 빈 곳에 놓는다"""
    w, h = 176, 99; (x, y), k = at or (1280-w-28, 720-h-28), w/520; X = lambda u: x+w/2+u*k; Y = lambda v: y+h/2+(v-78)*k
    S.pre('!!작은 지도 바탕', 'rect', (x, y, w, h), AIR, INK, 2, alt='잎 전체에서 지금 보는 자리')
    S.path('!!작은 지도 겉껍질', [poly([(x+1, Y(a)), (x+w-1, Y(a)), (x+w-1, Y(b)), (x+1, Y(b))]) for a, b in ((0, 19), (181, 199))], SKIN, None)
    S.path('!!작은 지도 울타리', [poly([(X(u), Y(22)), (X(u+19), Y(22)), (X(u+19), Y(98)), (X(u), Y(98))]) for u in range(-254, 240, 25) if not 45 < u+10 < 62], mix(CELL, GREEN, .45), None)
    S.path('!!작은 지도 해면', [oval(X(u), Y(v), 13*k, 11*k) for v in (118, 142, 166) for u in range(-240+(v % 4)*4, 250, 31) if not (6 < u < 88 and v > 128 or 34 < u < 74)], mix(CELL, GREEN, .3), None)
    ww = max(12, cam[2]*k); hh = max(12, cam[2]*k*9/16)
    S.pre('!!작은 지도 자리', 'rect', (X(cam[0])-ww/2, min(Y(cam[1])-hh/2, y+h-hh-2), ww, hh), None, HOT, 3.5)
def stop(world, bg, cam, title, box, size, color, note, m, say=None, bar=None, kind='이산화탄소', pale=False, route=False, tags=(), ms=1800, mapat=None, **k):
    S = D.slide(bg, title, box, size, color, note, **k); C = Cam(S, *cam)
    ttl = S.title._element; S.t.remove(ttl)
    for name, subs, f, l, um, hero in world:
        if pale and not hero: f, l = f and mix(f, bg, .8), l and mix(l, bg, .7)
        if len(subs) == 1 and f in SOFT: f = glow(f, *SOFT[f])          # 세포 하나는 가운데가 밝은 물빛
        C.draw(name, subs, f, l, um)
    fx = []
    if route:
        a = C.draw('지나온 길', [[('M', ROUTE[0])]+[('L', p) for p in ROUTE[1:]]], None, HOT, 0, lo=5, dash='sysDot', alt='이산화탄소가 지나온 길'); fx.append(('wipe', a, 1300))
    if bg in (AIR, CELL) and cam[2] < 500: minimap(S, cam, mapat)
    mote(S, *C.p(m[:2]), m[2], kind)
    S.t.append(ttl)
    fx.append(('fade', ttl.nvSpPr.cNvPr.get('id'), 350)) if say or route else None
    if say: fx.append(('fade', S.text('풀이', say[0], say[1], say[2] if len(say) > 2 else 26, color, lh=1.3), 350))
    for n, (tx, bx, al) in enumerate(tags): fx.append(('fade', S.text(f'이름표 {n+1}', tx, bx, 24, INK, bold=True, align=al, anchor='ctr'), 250))
    if bar:
        um, tx, x, y = bar; w = um*C.k
        S.pre('자', 'rect', (x, y, w, 5), color, alt=f'실제 길이 {tx}'); S.text('자의 길이', tx, (x, y+12, 260, 30), 20, color, bold=True)
    for f in fx: getattr(S, f[0])(f[1], f[2])
    S.finish(ms)

W = leaf()
stop(W, AIR, (0, 78, 520), '이산화탄소 한 알은 잎 속 어디까지 들어갈까', (60, 36, 1180, 76), 50, INK,
     '잎을 얇게 썰어 물들인 그림이다. 아래쪽 작은 알갱이가 이산화탄소. 어디로 들어갈지 학생이 먼저 가리키게 한다. 누르면 카메라가 그 알갱이를 따라간다.',
     (40, 213, 14), bar=(100, '0.1mm', 60, 668))
stop(W, AIR, (62, 199, 88), '기공은 잎의 문이다', (500, 430, 720, 80), 58, INK,
     '기공. 두 문지기 세포가 물을 머금어 부풀면 벌어진다. 안쪽 벽이 두껍고 벽 속 섬유가 가로로 둘러 있어 바깥으로 휘는 것을 짚는다. 물 수백 알은 대학 생물 교재 Morris 외 29장의 어림이다.',
     (40, 207, 23), ('이산화탄소 한 알이 들어올 때\n물은 수백 알이 빠져나간다', (500, 545, 720, 100), 30), (20, '0.02mm', 60, 650))
stop(W, AIR, (46, 143, 150), '문 안쪽은 빈방', (385, 190, 520, 80), 58, INK,
     '세포 사이 빈틈으로 공기가 지난다. 빽빽한 위쪽과 성긴 아래쪽을 견주게 한다.',
     (41, 163, 23), ('성긴 세포 사이로\n공기가 돌아다닌다', (385, 302, 520, 100), 30), (20, '0.02mm', 740, 596), mapat=(966, 572))
stop(W, AIR, (77, 60.5, 58), '엽록체는\n벽에 붙어 선다', (490, 170, 400, 160), 52, INK,
     '울타리 세포 하나. 가운데는 물주머니라 비어 보인다. 엽록체가 바깥 벽에 붙을수록 이산화탄소가 물속을 지나는 거리가 짧다.',
     (58.6, 60.5, 27), ('공기와 가까울수록\n빨리 받는다', (490, 358, 400, 100), 30), (10, '0.01mm', 490, 510), mapat=(490, 593))
stop(W, CELL, (71.2, 60.5, 19), '여기서 당이 된다', (650, 170, 600, 84), 62, INK,
     '초록 원반 더미가 빛을 받아 ATP와 NADPH를 만들고, 이산화탄소는 원반 바깥의 맑은 바탕에서 당으로 묶인다.',
     (65.53, 60.77, 16), ('빛은 초록 원반이 받고\n당은 그 둘레 맑은 곳에서\n만들어진다', (650, 296, 600, 190), 32), (2, '0.002mm', 650, 530))
stop(W, AIR, (0, 78, 520), '들어온 길은 0.2mm도 안 된다', (60, 36, 1160, 76), 50, INK,
     '처음 그림으로 물러난다. 지나온 길이 아래부터 그려진다. 네 곳의 이름을 가리고 다시 물어도 좋다.',
     (65.6, 60.5, 13), bar=(100, '0.1mm', 60, 668), pale=True, route=True, ms=2200,
     tags=(('기공', (796, 640, 120, 36), 'l'), ('빈방', (596, 508, 120, 36), 'r'), ('울타리 세포', (892, 330, 200, 36), 'l'), ('엽록체', (620, 296, 130, 36), 'r')))
G = gut(); BG = 'F3F6F4'; IN2 = '2B0B1E'
stop(G, BG, (0, 60, 2500), '30m²가 배 속에 접혀 있다', (60, 30, 1160, 76), 50, IN2,
     '다른 그림으로 바꿔도 같은 틀이다. 작은창자 안벽을 썬 그림. 노란 육각형이 포도당이다. 30은 평균 어림이다(BioNumbers 111126).',
     (128, -262, 13), bar=(500, '0.5mm', 60, 650), kind='포도당')
stop(G, BG, (150, -218, 900), '손가락처럼 솟아 6.5배', (60, 34, 900, 84), 58, IN2,
     '융털 하나로 다가간다. 가운데 붉은 줄은 핏줄. 포도당이 어디로 들어갈지 묻는다.',
     (122, -120, 24), ('융털 덕에 안벽이 여섯 배 넘게 넓어진다', (60, 142, 900, 50), 30), (100, '0.1mm', 470, 650), kind='포도당')
stop(G, BG, (184.5, -100, 56), '세포마다 솔이 나서\n다시 13배', (60, 130, 640, 170), 58, IN2,
     '세포 하나의 겉에 난 솔이 미세융털. 포도당은 이 솔 사이로 들어간다. 솔 하나는 길이 0.001mm, 굵기 0.0001mm쯤이고 아래 자에 맞춰 그렸다.',
     (183.2, -91, 30), ('포도당은 이 솔 사이에서\n세포로 들어간다', (60, 342, 560, 100), 30), (10, '0.01mm', 60, 500), kind='포도당')
D.P.save('demo.pptx'); shrink('demo.pptx'); check('demo.pptx')
