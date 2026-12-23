#!/usr/bin/env python3
"""AI가 만든 PPT의 특징을 센다. 규칙은 core/design/study/ai-tells/규칙.md(세기 전에 정함).

  python3 core/design/study/tools/ai_tells.py 자료.pptx            걸린 특징과 쪽, 대신 쓸 것
  python3 core/design/study/tools/ai_tells.py 자료.pptx --json     특징마다 값 전부
받은 파일을 볼 때는 python3 -I 로 부른다. 매크로는 돌리지 않고 XML만 읽는다."""
import collections, colorsys, json, os, re, statistics as st, sys
from pptx import Presentation

A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
P = '{http://schemas.openxmlformats.org/presentationml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
BOX = {'rect', 'roundRect', 'round1Rect', 'round2SameRect'}
TOC = r'목차|차례|순서|개요|요약|한눈에|핵심|오늘|\bAgenda\b|\bContents\b|\bOverview\b|\bOutline\b|\bSummary\b|\bAt a glance\b|\bKey\b'
END = r'다음|앞으로|향후|계획|일정|로드맵|정리|결론|맺음|마무리|요약|제안|요청|\bNext\b|\bRoadmap\b|\bSummary\b|\bConclusions?\b|\bTakeaways?\b|\bAsk\b'
THX = r'감사합니다|Thank|Q&A|질문'
NAB = r"아니라|아닌 |가 아니다|not just|not only|rather than|isn['’]t about|\bnot\b[^.!?]*\bbut\b"
CUT = r':| — | – | - '
NUM = r'^[약+\-−]?\s*[\d][\d,.\s]*\s*(%p|%|[^\d\s]{1,5})?$'
# id: (이름, 갈래, 대신 할 것)
T = {
 'card-round': ('둥근 네모 카드', '도형', '상자를 지우고 줄 맞춤과 간격으로 묶는다. 꼭 나눠야 하면 가는 줄 하나'),
 'card-stripe': ('카드 왼쪽의 색 띠', '도형', '띠를 지운다. 강조할 하나만 글자 크기나 색으로 올린다'),
 'num-circle': ('원 안의 번호나 아이콘', '도형', '차례가 있으면 숫자를 글자로 크게, 없으면 번호를 뺀다'),
 'pill': ('알약 이름표', '도형', '본문 첫 낱말을 굵게 하거나 표의 칸 이름으로 옮긴다'),
 'title-rule': ('제목 밑의 짧은 색 줄', '도형', '지운다. 제목과 본문은 간격으로 나눈다'),
 'deco-circle': ('뜻 없는 꾸밈 원', '도형', '지운다. 표지에는 내용이 보이는 사진이나 자료 하나를 크게'),
 'card-grid': ('같은 크기 상자 셋 이상', '배치', '중요한 것을 크게, 나머지는 줄글이나 표로. 값이 있으면 차트로'),
 'two-col': ('두 칸 견줌', '배치', '한 표에 줄을 맞춰 놓고 차이를 셋째 칸에 적는다'),
 'chart-side': ('차트 왼쪽, 글 칸 오른쪽', '배치', '차트를 가득 키우고 풀이는 가리키는 점 옆에 붙인다'),
 'head-repeat': ('머리 꼴 되풀이', '배치', '셋 가운데 하나는 제목 자리나 크기를 바꾼다. 내용이 바뀌는 곳에서'),
 'foot-takeaway': ('바닥의 한 줄 결론', '배치', '그 문장을 제목으로 올리고 바닥은 비운다'),
 'no-bullets': ('글머리표 본문이 없음', '배치', '나란한 짧은 항목은 상자 대신 그냥 줄로 적는다'),
 'no-statement': ('쉬어 가는 장이 없음', '배치', '여덟 장에 하나는 문장 하나나 사진 하나만 둔다'),
 'exact-align': ('한 치도 안 어긋난 줄 맞춤', '배치', '그대로 둔다. 굳이 어긋나게 할 이유가 없다'),
 'toc-2nd': ('둘째 장이 요약이나 목차', '차례', '여덟 장이면 목차를 빼고 가장 센 사실로 바로 들어간다'),
 'end-next': ('끝 장이 정리나 다음 할 일', '차례', '정할 것 하나, 연락처, 첫 장의 물음에 대한 답 가운데 하나로 끝낸다'),
 'one-of-each': ('장마다 다른 꼴을 하나씩', '차례', '견줄 내용은 같은 꼴을 두세 장 잇고, 힘줄 곳에서만 바꾼다'),
 'cover-color': ('색 바탕 표지에 밝은 본문', '색감', '표지도 본문과 같은 바탕으로, 또는 사진으로'),
 'dark-bookend': ('처음과 끝만 어두움', '색감', '끝 장은 본문 바탕으로 둔다'),
 'navy-base': ('짙은 남색이 바탕색 노릇', '색감', '내용에서 색을 가져온다(물건, 장소, 상표의 색)'),
 'one-accent': ('강조색이 꼭 하나', '색감', '뜻이 둘이면 색도 둘. 색마다 가리키는 것을 정한다'),
 'tint-card': ('바탕과 거의 같은 옅은 카드', '색감', '옅은 바탕을 지운다. 강조할 칸만 또렷한 색으로'),
 'text-offblack': ('검정을 안 쓰는 글자', '색감', '본문은 검정이나 바탕과 가장 먼 색으로. 회색 글은 줄인다'),
 'gradient': ('그라데이션', '색감', '단색으로'),
 'font-one': ('글꼴이 하나뿐', '글꼴', '제목이나 숫자에 다른 글꼴 하나를 쓴다'),
 'big-number': ('큰 숫자와 작은 이름표', '글꼴', '숫자를 문장 안에 넣거나 견줄 값과 함께 그린다'),
 'title-claim': ('문장으로 쓴 결론 제목', '글', '셋 가운데 하나는 "3분기 매출"처럼 짧은 이름으로 둔다'),
 'title-colon': ('콜론이나 줄표로 자른 제목', '글', '한쪽만 남긴다'),
 'kicker': ('제목 위의 작은 이름표', '글', '지운다. 어디쯤인지는 쪽 번호로'),
 'not-a-but-b': ('"A가 아니라 B"', '글', 'B만 쓴다'),
 'no-photo': ('사진이 한 장도 없음', '그림', '실제 물건, 장소, 사람 사진을 한 장이라도 넣는다'),
 'shape-drawn': ('기본 도형으로 그린 그림', '그림', '사진이나 제대로 그린 그림으로 바꾸거나 뺀다'),
}


def hsl(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    a, l, s = colorsys.rgb_to_hls(r, g, b)
    return a * 360, s, l


def chroma(h):
    _, s, l = hsl(h)
    return s >= .15 and .12 <= l <= .92


class Theme:
    def __init__(self, master):
        self.c, self.f, self.grad = {}, {}, []
        self.map = dict(master._element.find(P + 'clrMap').attrib) if master._element.find(P + 'clrMap') is not None else {}
        from lxml import etree
        for r in master.part.rels.values():
            if r.reltype.endswith('/theme'):
                t = etree.fromstring(r.target_part.blob)
                for e in (t.find(f'.//{A}clrScheme') if t.find(f'.//{A}clrScheme') is not None else []):
                    if len(e): self.c[e.tag.split('}')[1]] = (e[0].get('val') if e[0].tag == A + 'srgbClr' else e[0].get('lastClr') or 'FFFFFF').upper()
                for k, n in (('mj', 'majorFont'), ('mn', 'minorFont')):
                    e = t.find(f'.//{A}{n}')
                    if e is not None:
                        for s in ('latin', 'ea'):
                            q = e.find(A + s); self.f[f'+{k}-{"lt" if s == "latin" else "ea"}'] = q.get('typeface') if q is not None else ''
                        q = [x.get('typeface') for x in e.findall(A + 'font') if x.get('script') == 'Hang']
                        if q and not self.f.get(f'+{k}-ea'): self.f[f'+{k}-ea'] = q[0]
                e = t.find(f'.//{A}fillStyleLst')
                self.grad = [x.tag == A + 'gradFill' for x in e] if e is not None else []

    def color(self, e, ph=None):
        """색 요소 하나 → (hex, alpha) / 모르면 None"""
        n = e.tag.split('}')[1]
        if n == 'srgbClr': h = e.get('val').upper()
        elif n == 'sysClr': h = (e.get('lastClr') or ('FFFFFF' if e.get('val') == 'window' else '000000')).upper()
        elif n == 'schemeClr':
            v = e.get('val')
            if v == 'phClr':
                if not ph: return None
                h = ph
            else: h = self.c.get(self.map.get(v, v))
        elif n == 'prstClr': h = {'black': '000000', 'white': 'FFFFFF', 'red': 'FF0000', 'blue': '0000FF', 'green': '008000', 'yellow': 'FFFF00'}.get(e.get('val'))
        else: h = None
        if not h or len(h) != 6: return None
        a = 1.0; H, S, L = hsl(h)
        for m in e:
            k, v = m.tag.split('}')[1], float(m.get('val', '0')) / 1e5
            if k == 'alpha': a = v
            elif k == 'lumMod': L *= v
            elif k == 'lumOff': L += v
            elif k == 'satMod': S *= v
            elif k == 'shade': L *= v
            elif k == 'tint': L = L * v + 1 - v
        if len(e): h = ''.join(f'{round(max(0, min(1, x)) * 255):02X}' for x in colorsys.hls_to_rgb(H / 360, max(0, min(1, L)), max(0, min(1, S))))
        return h, a

    def fill(self, pr, style=None):
        """→ ('none'|'solid'|'grad'|'pic'|'?'|None, hex, alpha)"""
        for e in (pr if pr is not None else []):
            n = e.tag.split('}')[1]
            if n == 'noFill': return 'none', None, 1
            if n == 'solidFill':
                c = self.color(e[0]) if len(e) else None
                return ('solid', *c) if c else ('?', None, 1)
            if n == 'gradFill':
                g = e.find(f'.//{A}gs'); c = self.color(g[0]) if g is not None and len(g) else None
                return ('grad', *c) if c else ('grad', None, 1)
            if n in ('blipFill', 'pattFill'): return 'pic', None, 1
            if n == 'grpFill': return '?', None, 1
        ref = style.find(A + 'fillRef') if style is not None else None
        if ref is not None and ref.get('idx') != '0':
            c = self.color(ref[0]) if len(ref) else None; i = int(ref.get('idx')) - 1
            g = i < len(self.grad) and self.grad[i]
            return ('grad' if g else 'solid', *c) if c else ('?', None, 1)
        return None, None, 1


def leaves(tree, f=lambda x, y, w, h: (x, y, w, h)):
    for e in tree:
        n = e.tag.split('}')[-1] if isinstance(e.tag, str) else ''
        if n == 'grpSp':
            x = e.find(f'{P}grpSpPr/{A}xfrm')
            if x is None: yield from leaves(e, f); continue
            g = lambda t, a, b: tuple(int(x.find(A + t).get(k)) for k in (a, b)) if x.find(A + t) is not None else (0, 0)
            (ox, oy), (ew, eh), (cx, cy), (cw, ch) = g('off', 'x', 'y'), g('ext', 'cx', 'cy'), g('chOff', 'x', 'y'), g('chExt', 'cx', 'cy')
            sx, sy = (ew / cw if cw else 1), (eh / ch if ch else 1)
            yield from leaves(e, lambda X, Y, W, H, f=f, ox=ox, oy=oy, cx=cx, cy=cy, sx=sx, sy=sy: f(ox + (X - cx) * sx, oy + (Y - cy) * sy, W * sx, H * sy))
        elif n in ('sp', 'pic', 'cxnSp', 'graphicFrame'): yield e, n, f
        elif n == 'AlternateContent':
            c = e.find('{http://schemas.openxmlformats.org/markup-compatibility/2006}Choice')
            if c is not None: yield from leaves(c, f)


def phof(e):
    q = e.find(f'.//{P}nvPr/{P}ph')
    return None if q is None else (q.get('type', 'obj'), q.get('idx', '0'))


def findph(part, ph):
    if part is None or ph is None: return None
    s = part._element.find(f'.//{P}spTree'); C = [(e, phof(e)) for e, n, _ in leaves(s) if n == 'sp' and phof(e)]
    alt = {'ctrTitle': 'title', 'subTitle': 'body', 'obj': 'body'}
    for e, q in C:
        if q[1] == ph[1] and ph[1] != '0': return e
    for t in (ph[0], alt.get(ph[0])):
        for e, q in C:
            if t and q[0] == t: return e
    return None


class Deck:
    def __init__(self, path):
        self.p = Presentation(path); self.W, self.H = self.p.slide_width, self.p.slide_height
        self.th = {}; self.pages = [self.page(s, i + 1) for i, s in enumerate(self.p.slides)]

    def page(self, s, no):
        lay, mas = s.slide_layout, s.slide_layout.slide_master
        th = self.th.setdefault(id(mas._element), None) or Theme(mas); self.th[id(mas._element)] = th
        W, H = self.W, self.H; out = []; vis = [(s, 'slide')]
        if s._element.get('showMasterSp') != '0':
            vis.append((lay, 'layout'))
            if lay._element.get('showMasterSp') != '0': vis.append((mas, 'master'))
        for part, src in reversed(vis):
            for e, n, f in leaves(part._element.find(f'.//{P}spTree')):
                ph = phof(e)
                if ph and src != 'slide': continue
                hid = e.find(f'.//{P}cNvPr')
                if hid is not None and hid.get('hidden') == '1': continue
                chain = [e] + ([x for x in (findph(lay, ph), findph(mas, ph)) if x is not None] if ph else [])
                x = None
                for c in chain:
                    x = c.find(f'{P}spPr/{A}xfrm') if n != 'graphicFrame' or c is not e else c.find(P + 'xfrm')
                    if x is not None and x.find(A + 'ext') is not None: break
                    x = None
                if x is None: continue
                o, q = x.find(A + 'off'), x.find(A + 'ext'); b = f(int(o.get('x')), int(o.get('y')), int(q.get('cx')), int(q.get('cy')))
                d = dict(n=n, src=src, ph=ph, x=b[0] / W, y=b[1] / H, w=b[2] / W, h=b[3] / H, asp=b[2] / b[3] if b[3] else 99, e=e)
                sp, sty = e.find(P + 'spPr'), e.find(P + 'style')
                g = sp.find(A + 'prstGeom') if sp is not None else None
                d['geom'] = g.get('prst') if g is not None else ('custom' if sp is not None and sp.find(A + 'custGeom') is not None else ('rect' if n == 'sp' else None))
                a = g.find(f'.//{A}gd') if g is not None else None
                d['adj'] = int(a.get('fmla').split()[-1]) / 1e5 if a is not None and a.get('fmla', '').startswith('val') else .16667
                F = (None, None, 1)
                for c in chain:
                    F = th.fill(c.find(P + 'spPr'), c.find(P + 'style'))
                    if F[0]: break
                d['fill'], d['c'], d['alpha'] = F[0] or 'none', F[1], F[2]
                ln = sp.find(A + 'ln') if sp is not None else None; L = th.fill(ln)
                if L[0] is None and sty is not None and sty.find(A + 'lnRef') is not None and sty.find(A + 'lnRef').get('idx') != '0':
                    r = sty.find(A + 'lnRef'); c = th.color(r[0]) if len(r) else None; L = ('solid', *(c or (None, 1)))
                d['line'], d['lc'] = L[0] in ('solid', 'grad', '?'), L[1]
                d['runs'], d['paras'], d['align'] = self.text(e, ph, chain, mas, th, sty) if n == 'sp' else ([], [], None)
                d['t'] = '\n'.join(p for p, _, _ in d['paras']).strip()
                if ph and not d['t'] and n == 'sp': continue
                if n == 'graphicFrame':
                    u = e.find(f'.//{A}graphicData').get('uri', '')
                    d['kind'] = 'chart' if 'chart' in u else 'table' if 'table' in u else 'other'
                    d['tt'] = ' '.join(t.text or '' for t in e.iter(A + 't'))
                if n == 'pic':
                    bl = e.find(f'.//{A}blip'); rid = bl.get(R + 'embed') if bl is not None else None
                    try: ext = str(part.part.related_part(rid).partname).lower().rsplit('.', 1)[-1] if rid else ''
                    except KeyError: ext = ''
                    d['raster'] = ext in ('jpg', 'jpeg', 'png', 'gif', 'bmp', 'tif', 'tiff')
                out.append(d)
        bg = (None, None, 1)
        for part in (s, lay, mas):
            q = part._element.find(f'{P}cSld/{P}bg')
            if q is None: continue
            pr, ref = q.find(P + 'bgPr'), q.find(P + 'bgRef')
            if pr is not None: bg = th.fill(pr)
            elif ref is not None: c = th.color(ref[0]) if len(ref) else None; bg = ('solid', *c) if c else ('?', None, 1)
            break
        if bg[0] is None: bg = ('solid', th.c.get(th.map.get('bg1', 'lt1'), 'FFFFFF'), 1)
        for d in [d for d in out if d['w'] * d['h'] > .9 and d['fill'] in ('solid', 'grad', 'pic') and not d['t']][:1]:
            bg = (d['fill'], d['c'], 1); d['isbg'] = True
        for d in out:
            if d['n'] == 'pic' and d['w'] * d['h'] > .9 and d['src'] != 'slide': bg = ('pic', None, 1); d['isbg'] = True
        out = [d for d in out if not d.get('isbg')]
        txt = [d for d in out if d['t']]
        tt = next((d for d in txt if d['ph'] and d['ph'][0] in ('title', 'ctrTitle')), None)
        if not tt:
            C = [d for d in txt if d['y'] < .25 and d['runs'] and d['src'] == 'slide']; tt = max(C, key=lambda d: max(r[1] for r in d['runs']), default=None)
        chars = sum(len(d['t']) for d in txt if d['src'] == 'slide') + sum(len(d.get('tt', '')) for d in out)
        pic = any(d['n'] == 'pic' and d['w'] * d['h'] > .6 for d in out) and chars < 30
        return dict(no=no, o=out, bg=bg, title=tt, chars=chars, pic=pic)

    def text(self, e, ph, chain, mas, th, sty):
        tb = e.find(P + 'txBody'); runs, paras, al0 = [], [], None
        if tb is None: return runs, paras, None
        af = None
        for c in chain:
            q = c.find(f'{P}txBody/{A}bodyPr/{A}normAutofit')
            if q is not None: af = q; break
        k = int(af.get('fontScale', '100000').rstrip('%')) / 1e5 if af is not None else 1
        kind = 'titleStyle' if ph and ph[0] in ('title', 'ctrTitle') else 'bodyStyle' if ph and ph[0] in ('body', 'obj', 'subTitle') else 'otherStyle'
        ts = mas._element.find(f'{P}txStyles/{P}{kind}'); dts = self.p.part._element.find(P + 'defaultTextStyle')
        ref = sty.find(A + 'fontRef') if sty is not None else None
        for p in tb.findall(A + 'p'):
            pp = p.find(A + 'pPr'); lv = int(pp.get('lvl', 0)) + 1 if pp is not None else 1
            lp = [c.find(f'{P}txBody/{A}lstStyle/{A}lvl{lv}pPr') for c in chain] + [x.find(f'{A}lvl{lv}pPr') if x is not None else None for x in (ts, dts)]
            lp = [x for x in lp if x is not None]
            al = next((x.get('algn') for x in ([pp] if pp is not None else []) + lp if x.get('algn')), 'l'); al0 = al0 or al
            s = ''; big = 0; bold = False
            for r in p:
                if r.tag == A + 'br': s += ' '; continue
                if r.tag not in (A + 'r', A + 'fld'): continue
                tx = r.findtext(A + 't') or ''; s += tx
                if not tx.strip(): continue
                rp = [x for x in [r.find(A + 'rPr')] + [x.find(A + 'defRPr') for x in lp] if x is not None]
                sz = next((int(x.get('sz')) / 100 for x in rp if x.get('sz')), 18) * k
                col = None; q = None
                for i, x in enumerate(rp):
                    q = x.find(A + 'solidFill')
                    if i == 1 - (r.find(A + 'rPr') is None) and q is None and ref is not None and len(ref): col = th.color(ref[0]); break
                    if q is not None: col = th.color(q[0]) if len(q) else None; break
                if col is None and q is None and ref is not None and len(ref): col = th.color(ref[0])
                if col is None and q is None: col = (th.c.get(th.map.get('tx1', 'dk1'), '000000'), 1)
                fn = {}
                for t, dk in (('latin', 'lt'), ('ea', 'ea')):
                    v = next((x.find(A + t).get('typeface') for x in rp if x.find(A + t) is not None), None) or ('+mj-' if kind == 'titleStyle' else '+mn-') + dk
                    fn[dk] = th.f.get(v, v) if v.startswith('+') else v
                b = next((x.get('b') for x in rp if x.get('b')), '0') in ('1', 'true'); spc = next((int(x.get('spc')) for x in rp if x.get('spc')), 0)
                runs.append((tx, sz, col[0] if col else None, b, fn, spc)); big = max(big, sz); bold = bold or b
            if s.strip(): paras.append((s.strip(), big, bold))
        return runs, paras, al0


def isbox(d, hmin=.10, hmax=9):
    g = d['geom'] or ''
    return d['n'] == 'sp' and (g in BOX or g.startswith('snip')) and (d['fill'] not in ('none',) or d['line']) and d['w'] >= .12 and hmin <= d['h'] <= hmax and d['w'] * d['h'] <= .6


def near(a, b, t): return abs(a - b) <= t
def same(a, b): return near(a['w'], b['w'], .05 * max(a['w'], b['w'])) and near(a['h'], b['h'], .05 * max(a['h'], b['h']))
def inside(b, a): return a['x'] <= b['x'] + b['w'] / 2 <= a['x'] + a['w'] and a['y'] <= b['y'] + b['h'] / 2 <= a['y'] + a['h']


def grid(bs):
    for a in bs:
        g = [b for b in bs if same(a, b)]
        row = [b for b in g if near(b['y'], a['y'], .01)]
        if len(row) >= 3: return True
        ys, xs = [], []
        for b in g:
            if not any(near(b['y'], v, .01) for v in ys): ys.append(b['y'])
            if not any(near(b['x'], v, .01) for v in xs): xs.append(b['x'])
        if len(g) >= 4 and len(ys) >= 2 and len(xs) >= 2 and len(g) >= len(ys) * len(xs) - 1: return True
    return False


def pair(o):
    bs = [d for d in o if isbox(d)]; big = [d for d in bs if .30 <= d['w'] <= .48]
    if len(big) == 2 and len([b for b in bs if same(b, big[0])]) == 2 and same(*big) and near(big[0]['y'], big[1]['y'], .01) and abs(big[0]['x'] - big[1]['x']) > .3: return True
    tb = [d for d in o if d['t'] and .30 <= d['w'] <= .48 and len(d['paras']) >= 2 and ((d['paras'][0][2] and not d['paras'][1][2]) or d['paras'][0][1] >= d['paras'][1][1] + 2)]
    return len(tb) == 2 and same(*tb) and near(tb[0]['y'], tb[1]['y'], .01) and abs(tb[0]['x'] - tb[1]['x']) > .3


def words(s): return len(s.split())


def side(o):
    for a in o:
        if (a.get('kind') in ('chart', 'table') or (a['n'] == 'pic' and a['w'] * a['h'] >= .15)) and a['x'] + a['w'] / 2 < .5:
            R_ = [d for d in o if d is not a and d['n'] == 'sp' and d['x'] >= a['x'] + a['w'] - .02]
            for d in R_:
                t = d['t'] or ' '.join(q['t'] for q in R_ if q is not d and inside(q, d))
                ov = min(a['y'] + a['h'], d['y'] + d['h']) - max(a['y'], d['y'])
                if words(t) >= 8 and ov >= .5 * min(a['h'], d['h']): return True
    return False


def bullets(p):
    tot = p['chars'] or 1
    return any(len(d['paras']) >= 3 and len(d['t']) > tot / 2 for d in p['o'] if d['n'] == 'sp' and d['src'] == 'slide')


def statement(p):
    o = p['o']; own = [d for d in o if d['src'] == 'slide']
    if any(d['n'] in ('graphicFrame', 'pic') or isbox(d) for d in own): return False
    t = ' '.join(d['t'] for d in own if d['t'] and not (d['ph'] and d['ph'][0] in ('sldNum', 'dt', 'ftr')))
    return 0 < words(t) <= 20 and max((r[1] for d in own for r in d['runs']), default=0) >= 28


def per(p, o):
    """한 쪽이 걸리는 특징들. o = 볼 도형(보이는 것 전부 또는 직접 그린 것)"""
    r = set(); tt = p['title']; bs = [d for d in o if isbox(d)]; tx = [d for d in o if d['t']]
    if sum((d['geom'] or '').startswith('round') for d in bs) >= 2: r.add('card-round')
    if grid(bs): r.add('card-grid')
    if pair(o): r.add('two-col')
    if side(o): r.add('chart-side')
    for d in o:
        solid = d['fill'] in ('solid', 'grad') and d['c']
        if d['n'] == 'sp' and d['geom'] in BOX and solid and chroma(d['c']) and d['w'] <= .015 and d['h'] >= .08 and not d['t']:
            if any(abs(b['x'] - d['x']) <= .005 and .9 <= d['h'] / b['h'] <= 1.05 and abs(b['y'] - d['y']) <= .05 for b in bs) or \
               any(0 <= b['x'] - d['x'] <= .02 + d['w'] and min(b['y'] + b['h'], d['y'] + d['h']) - max(b['y'], d['y']) >= .5 * min(b['h'], d['h']) for b in tx): r.add('card-stripe')
        if d['n'] == 'sp' and ((d['geom'] == 'roundRect' and d['adj'] >= .4) or d['geom'] == 'flowChartTerminator') and d['h'] <= .07 and d['asp'] >= 2 and d['w'] <= .25:
            t = d['t'] or next((q['t'] for q in tx if q is not d and inside(q, d) and q['h'] <= .1), '')
            if 1 <= len(t) <= 14: r.add('pill')
        thin = d['n'] == 'cxnSp' or d['geom'] == 'line'
        if tt and (thin and d['h'] <= .01 or d['n'] == 'sp' and d['geom'] in BOX and d['h'] <= .01 and solid) and .03 <= d['w'] <= .20:
            c = d['lc'] if thin else d['c']
            if c and chroma(c) and -.005 <= d['y'] - tt['y'] - tt['h'] <= .06 and abs(d['x'] - tt['x']) <= .02: r.add('title-rule')
        if d['geom'] in ('ellipse', 'arc', 'donut', 'blockArc') and d['n'] == 'sp' and not d['t'] and d['w'] >= .12:
            off = d['x'] < -.001 or d['y'] < -.001 or d['x'] + d['w'] > 1.001 or d['y'] + d['h'] > 1.001
            if (off or (d['fill'] == 'solid' and d['alpha'] < 1) or (d['fill'] == 'none' and d['line'])) and not any(inside(q, d) for q in o if q is not d and (q['t'] or q['n'] == 'pic')): r.add('deco-circle')
        if d['fill'] == 'grad' and d['w'] * d['h'] >= .03 and d['n'] == 'sp': r.add('gradient')
        if d['y'] >= .78 and d['w'] >= .55 and d['n'] == 'sp' and not (d['ph'] and d['ph'][0] in ('sldNum', 'dt', 'ftr')) and d['src'] == 'slide':
            q = d if d['t'] else next((q for q in tx if q is not d and inside(q, d) and .04 <= d['h'] <= .16 and isbox(d, .04, .16)), None)
            if q and len(q['paras']) == 1 and 10 <= len(q['t']) <= 90 and not re.match(r'\(?(출처|자료|Source|주:|©)', q['t']): r.add('foot-takeaway')
        if tt and d['t'] and d is not tt and d['runs'] and tt['runs'] and -.001 <= tt['y'] - d['y'] - d['h'] <= .05 and len(d['t']) <= 20:
            s = max(x[1] for x in d['runs']); c = d['runs'][0][2]
            if s <= .55 * max(x[1] for x in tt['runs']) and (d['t'].isupper() or d['runs'][0][5] > 0 or (c and chroma(c))) and d['x'] < tt['x'] + tt['w'] and d['x'] + d['w'] > tt['x']: r.add('kicker')
        if d['t'] and re.search(NAB, d['t']): r.add('not-a-but-b')
        if re.search(NAB, d.get('tt', '')): r.add('not-a-but-b')
    if p['bg'][0] == 'grad': r.add('gradient')
    ci = [d for d in o if d['geom'] == 'ellipse' and d['n'] == 'sp' and .9 <= d['asp'] <= 1.1 and .025 <= d['w'] <= .10 and d['fill'] != 'none'
          and (1 <= len(d['t']) <= 3 or not d['t'] and any(inside(q, d) and (q['n'] == 'pic' and q['w'] <= d['w'] * 1.1 or 1 <= len(q['t']) <= 3) for q in o if q is not d))]
    if len(ci) >= 2: r.add('num-circle')
    bl = hsl(p['bg'][1])[2] if p['bg'][0] == 'solid' and p['bg'][1] else None
    if bl is not None and bl > .85:
        n = [d for d in bs if d['fill'] == 'solid' and d['c'] and d['c'] != p['bg'][1] and hsl(d['c'])[2] > .85 and abs(hsl(d['c'])[2] - bl) <= .1 and (not d['line'] or (d['lc'] and hsl(d['lc'])[2] > .8))]
        if len(n) >= 2: r.add('tint-card')
    sz = [x[1] for d in o if d is not tt for x in d['runs'] for _ in x[0]]
    if sz:
        m = st.median(sz)
        for d in tx:
            if d is tt: continue
            for x in d['runs']:
                if x[1] >= 32 and x[1] >= 2 * m and re.match(NUM, x[0].strip()):
                    lab = any(y[1] <= 16 for y in d['runs']) or any(q is not d and q['runs'] and min(y[1] for y in q['runs']) <= 16 and -.03 <= q['y'] - d['y'] - d['h'] <= .08 and q['x'] < d['x'] + d['w'] and q['x'] + q['w'] > d['x'] for q in tx)
                    if lab: r.add('big-number')
    # 도형으로 그린 그림 후보
    lf = [d for d in o if d['n'] in ('sp', 'cxnSp') and not d['t'] and d['src'] == 'slide' and not any(q['t'] and inside(q, d) for q in o if q is not d)]
    if len(lf) >= 8 and sum(isbox(d) for d in lf) < len(lf) / 2:
        x0, y0 = min(d['x'] for d in lf), min(d['y'] for d in lf); x1, y1 = max(d['x'] + d['w'] for d in lf), max(d['y'] + d['h'] for d in lf)
        if (x1 - x0) * (y1 - y0) <= .35: r.add('shape-drawn')
    return r


COVER = {'title-rule', 'deco-circle', 'gradient', 'kicker'}
RULE = {'card-round': (.25, 2), 'card-stripe': (0, 2), 'num-circle': (0, 2), 'pill': (0, 2), 'title-rule': (0, 2), 'deco-circle': (0, 1), 'card-grid': (.25, 2),
        'two-col': (0, 2), 'chart-side': (0, 2), 'foot-takeaway': (.25, 2), 'tint-card': (.25, 2), 'gradient': (0, 1), 'big-number': (0, 2), 'title-claim': (.5, 1),
        'title-colon': (.25, 2), 'kicker': (.25, 2), 'not-a-but-b': (0, 2), 'shape-drawn': (0, 1)}


def measure(path):
    D = Deck(path); pg = D.pages; last = pg[-1]; body0 = pg[1:21]; body = [p for p in body0 if not p['pic']]; B = len(body) or 1
    allp = [pg[0]] + body; res = {}; hit = collections.defaultdict(list); own = collections.defaultdict(list)
    for p in allp:
        for k in per(p, p['o']): hit[k].append(p['no'])
        for k in per(p, [d for d in p['o'] if d['src'] == 'slide']): own[k].append(p['no'])
    tit = lambda p: p['title']['t'].replace('\n', ' ') if p['title'] else ''
    for p in allp:
        t = tit(p); u = re.sub(r'\d:\d', '', t)
        if re.search(CUT, u) and re.search(r'\S\s*(' + CUT + r')\s*\S', u): hit['title-colon'].append(p['no'])
        if p['no'] > 1 and t:
            ko = bool(re.search('[가-힣]', t)); num = bool(re.search(r'\d', t)); w = words(t)
            if (ko and (re.search(r'(다|다\.|요|까\?)$', t) or num and len(t) >= 18)) or (not ko and (w >= 8 or num and w >= 5)): hit['title-claim'].append(p['no'])
    for k, (pc, n) in RULE.items():
        h = [x for x in hit[k] if x > 1 or k in COVER or k == 'title-colon']
        res[k] = dict(pages=h, B=B, hit=len(h) >= n and len(h) >= pc * B - 1e-9, own=[x for x in own[k] if x > 1 or k in COVER])
    def deck(k, ok, val=None, **kw): res[k] = dict(pages=[], B=B, hit=None if ok is None else bool(ok), val=val, **kw)
    sig = collections.Counter()
    for p in body:
        t = p['title']
        if t: sig[(round(t['x'] * 100), round(t['y'] * 100), round(max((r[1] for r in t['runs']), default=18)), t['align'])] += 1
    (s, n) = sig.most_common(1)[0] if sig else ((99, 99, 0, ''), 0)
    deck('head-repeat', n / B >= .9 and s[3] in ('l', 'just') and s[0] <= 8 and s[1] <= 14, [round(n / B, 2), *s])
    b = [p['no'] for p in body if bullets(p)]; deck('no-bullets', len(b) <= .1 * B, len(b), seen=b)
    b = [p['no'] for p in body if p is not last and statement(p)]; deck('no-statement', not b, len(b), seen=b)
    can = ok = 0
    for p in body:
        o = [d for d in p['o'] if d['src'] == 'slide' and not d['ph']]
        if len(o) < 3: continue
        can += 1; g = bad = 0
        for i, a in enumerate(o):
            for c in o[:i]:
                for u, v in ((abs(a['x'] - c['x']), .004), (abs(a['y'] - c['y']) * D.H / D.W, .004)):
                    if u < 1e-7: g += 1
                    elif u < v: bad += 1
        ok += g >= 3 and not bad
    deck('exact-align', can > 0 and ok >= 3 and ok / can >= .8, [ok, can])
    deck('toc-2nd', bool(len(pg) > 1 and re.search(TOC, tit(pg[1]), re.I)), tit(pg[1])[:40] if len(pg) > 1 else '')
    thx = [p['no'] for p in pg for t in [' '.join(d['t'] for d in p['o'] if d['src'] == 'slide')] if re.search(THX, t, re.I) and words(t) <= 8]
    lt = ' '.join(d['t'] for d in last['o']); e = bool(re.search(END, tit(last), re.I))
    deck('end-next', e and not thx, '정리' if e else '감사' if re.search(THX, lt, re.I) else '연락처' if re.search(r'@|문의|연락|Contact', lt) else '그 밖', title=tit(last)[:40])
    kinds = []
    for p in body:
        o = p['o']; k = {d.get('kind') for d in o}
        kinds.append('차트' if 'chart' in k else '표' if 'table' in k else '상자들' if grid([d for d in o if isbox(d)]) else '두 칸' if pair(o) else '글머리' if bullets(p) else '문장' if statement(p) else '그 밖')
    seq = sum(a == c for a, c in zip(kinds, kinds[1:])); deck('one-of-each', None if B < 6 else len(set(kinds)) >= .6 * B and seq <= 1, kinds)
    lum = lambda p: hsl(p['bg'][1])[2] if p['bg'][0] == 'solid' and p['bg'][1] else None
    c, bl = lum(pg[0]), [x for x in map(lum, body) if x is not None]; cc = c is not None and bl and c < .6 and st.median(bl) > .85
    deck('cover-color', cc, [pg[0]['bg'][1], round(c, 2) if c is not None else pg[0]['bg'][0]], deep=c is not None and c < .35)
    el = lum(last); mid = [x for p in body if p is not last for x in [lum(p)] if x is not None]
    deck('dark-bookend', cc and el is not None and el < .6 and sum(x < .6 for x in mid) <= .15 * B, last['bg'][1])
    dark, hue, black, grey, n = collections.Counter(), collections.Counter(), 0, 0, 0
    if c is not None and c < .3: dark[pg[0]['bg'][1]] += 1
    unk = 0
    for p in allp:
        for d in p['o']:
            if d['fill'] == 'solid' and d['n'] == 'sp':
                if not d['c']: unk += 1; continue
                a = max(0, min(1, d['w'] * d['h']))
                if hsl(d['c'])[2] < .3: dark[d['c']] += a
                if p['no'] > 1 and chroma(d['c']): hue[int(hsl(d['c'])[0] // 30) % 12] += a
            for tx, s, col, *_ in d['runs']:
                if not col: unk += 1; continue
                a = len(tx) * (s * 12700) ** 2 * .5 / (D.W * D.H); L = hsl(col)[2]
                if L < .3: dark[col] += a
                if p['no'] > 1:
                    if chroma(col): hue[int(hsl(col)[0] // 30) % 12] += a
                    if (lum(p) or 0) > .85: n += len(tx); black += len(tx) * (col == '000000'); grey += len(tx) * (.4 <= L <= .7 and hsl(col)[1] < .3)
    m = dark.most_common(1)[0][0] if dark else None; h = hsl(m) if m else (0, 0, 0)
    deck('navy-base', bool(m) and 200 <= h[0] <= 260 and h[1] >= .25, [m, round(h[0]), round(h[1], 2)], unknown=unk)
    dk = int(h[0] // 30) % 12 if m and h[1] >= .15 else None; tot = sum(hue.values()) or 1
    g = {k * 30: round(v / tot, 2) for k, v in hue.most_common() if v / tot >= .05}; deck('one-accent', len([k for k in g if k != (dk * 30 if dk is not None else None)]) == 1, g)
    deck('text-offblack', n > 0 and black / n <= .1 and grey / n >= .05, [round(black / n, 2), round(grey / n, 2)] if n else None)
    fk, fo = collections.Counter(), collections.Counter()
    for p in allp:
        for d in p['o']:
            for tx, s, col, bb, fn, spc in d['runs']:
                k = len(re.findall('[가-힣]', tx)); fk[fn['ea'] or fn['lt']] += k; fo[fn['lt']] += len(tx) - k
    big = lambda C: [k for k, v in C.most_common() if v and v >= .02 * sum(C.values())]
    deck('font-one', len(big(fk)) <= 1 and len(big(fo)) <= 1, [big(fk), big(fo)])
    ph = [p['no'] for p in allp for d in p['o'] if d['n'] == 'pic' and d.get('raster') and d['src'] == 'slide' and d['w'] * d['h'] >= .02]
    deck('no-photo', not ph, len(ph))
    return dict(file=os.path.basename(path), slides=len(pg), B=B, picture_pages=[p['no'] for p in body0 if p['pic']], picture_deck=sum(p['pic'] for p in body0) > len(body0) / 2, tells={k: res[k] for k in T})


def main(a):
    if not a: print(__doc__); return 1
    r = measure(a[0])
    if '--json' in a: print(json.dumps(r, ensure_ascii=False, indent=1)); return 0
    J = {}; q = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ai-tells', 'tells.json')
    if os.path.exists(q): J = {t['id']: t['판정'] for t in json.load(open(q, encoding='utf-8'))}
    hits = [k for k in T if r['tells'][k]['hit']]
    hits = sorted([k for k in hits if J.get(k, '빼기') in ('빼기', '줄이기')], key=lambda k: J.get(k) != '빼기')
    print(f"{r['file']}: {r['slides']}쪽, 고칠 특징 {len(hits)}개")
    for k in hits:
        t = r['tells'][k]; print(f"- [{J.get(k, '?')}] {T[k][0]}{' (' + ', '.join(map(str, t['pages'])) + '쪽)' if t['pages'] else ''}\n    대신: {T[k][2]}")
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
