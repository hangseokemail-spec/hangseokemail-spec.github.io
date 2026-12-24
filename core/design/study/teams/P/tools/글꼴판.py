#!/usr/bin/env python3
"""글꼴 고르는 화면의 자료와 견본을 만든다.
쓰는 법: python3 글꼴판.py <원본 글꼴 폴더>   (파일 이름은 id-굵기)
fonts/p1.jsonl, p2.jsonl, p2-짝.jsonl, 널리쓰는.py를 읽어 fonts/data.js 와 fonts/pack.js 를 쓴다.
견본은 284개라 pack.js 한 파일에 묶는다(누리집 묶음의 파일 2만 개 한도).
고쳐도 되는 글꼴은 견본 글자만 추린 조각으로, 고칠 수 없거나 모르는 글꼴은 원본으로 찍은 그림으로 만든다."""
import base64, io, json, os, sys, glob
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(HERE, '..', 'fonts')
sys.path.insert(0, F)
import 널리쓰는 as W

RAW = sys.argv[1]
PACK = {'pic': {}, 'cut': {}}
keep = lambda kind, name, b: PACK[kind].__setitem__(name, base64.b64encode(b.getvalue()).decode())
SAY = {
    '제목': '겨울 바다에 닿은 편지',
    '긴 글': '창가에 앉아 오래된 편지를 읽었다. 글씨는 바랬지만 말투는 그대로였다. 밖에는 눈이 내렸고 주전자는 천천히 끓었다. 나는 마지막 줄을 두 번 읽고 나서야 불을 껐다. 답장은 봄에 쓰기로 했다.',
    '발표': '올해 가장 많이 팔린 것은 우산이었다',
    '앱': '오늘 걸은 거리 7.4km, 어제보다 조금 더',
    '게임': '용사여, 불꽃의 문을 열어라!',
    '수업': '잎은 왜 가을에 붉게 물들까?',
    '영상': '그날 밤, 눈은 그치지 않았다',
    '숫자': '1,284,500원 +3.7% 2026.12.24',
}
MORE = '가나다라마바사아자차카타파하읽값닭뷁ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,!?%+-–·:;()\'"‘’“”₩$'
CHARS = ''.join(sorted(set(''.join(SAY.values()) + MORE)))
SKIN = {'명조': '명조', '고딕': '고딕', '둥근': '둥근', '손글씨': '손글씨', '붓': '손글씨', '장식': '장식', '도트': '도트', '고정폭': '고딕'}


def load(path, weight):
    f = TTFont(path)
    f.flavor = None
    if 'fvar' in f:
        f = instantiateVariableFont(f, {a.axisTag: weight if a.axisTag == 'wght' else a.defaultValue for a in f['fvar'].axes})
    b = io.BytesIO(); f.save(b); return b.getvalue()


def measure(data):
    im = ImageFont.truetype(io.BytesIO(data), 1000)
    b = im.getbbox('밤', anchor='ls')
    return b[3] - b[1], round(im.getlength('가나다라마바사아') / 8)


def cut(data, fid, w):
    f = TTFont(io.BytesIO(data))
    o = subset.Options(); o.flavor = 'woff2'; o.name_IDs = [0, 1, 2, 4, 6, 7, 8, 9, 10, 11, 13, 14]; o.hinting = False
    o.layout_features = ['kern', 'liga', 'calt', 'ccmp', 'mark', 'tnum']; o.notdef_outline = True; o.drop_tables += ['DSIG', 'meta']
    s = subset.Subsetter(o); s.populate(text=CHARS); s.subset(f)
    for n in f['name'].names:                       # 고친 조각이므로 예약된 이름을 쓰지 않는다
        if n.nameID in (1, 4): n.string = 'Sample ' + fid
        if n.nameID == 6: n.string = 'Sample-' + fid
    if 'CFF ' in f:
        c = f['CFF '].cff; c.fontNames = ['Sample-' + fid]; t = c.topDictIndex[0]
        for a in ('FullName', 'FamilyName'):
            if hasattr(t, a): setattr(t, a, 'Sample ' + fid)
    f.flavor = 'woff2'; b = io.BytesIO(); f.save(b); keep('cut', f'{fid}-{w}', b)


def picture(data, fid, key, text, h):
    """그림 견본. 글자 자리만 남긴 투명 그림이라 화면에서 색을 입힌다."""
    long = key == '긴 글'
    px = round((40 if long else 96) * 857 / h)
    im = ImageFont.truetype(io.BytesIO(data), px)
    gap = px * .28 if 32 not in TTFont(io.BytesIO(data), lazy=True).getBestCmap() else 0   # 빈칸 글자가 없는 글꼴(쿠키런, 잘난체)
    wide_of = lambda s: sum(im.getlength(v) for v in s.split(' ')) + gap * s.count(' ') if gap else im.getlength(s)
    lines = [text]
    if long:                                        # 한 줄 22자쯤, 줄 높이 1.85
        lines, cur, wide = [], '', 40 * 22
        for word in text.split(' '):
            t = (cur + ' ' + word).strip()
            if wide_of(t) > wide and cur: lines.append(cur); cur = word
            else: cur = t
        lines.append(cur)
    lh = 74 if long else 124
    w = int(max(map(wide_of, lines))) + 12
    I = Image.new('L', (w, lh * len(lines)), 0); d = ImageDraw.Draw(I)
    for i, t in enumerate(lines):
        x = 4
        for v in (t.split(' ') if gap else [t]):
            d.text((x, lh * i + (52 if long else 92)), v, font=im, fill=255, anchor='ls'); x += im.getlength(v) + gap
    out = Image.new('RGBA', I.size, (0, 0, 0, 0)); out.putalpha(I)
    b = io.BytesIO(); out.save(b, 'WEBP', lossless=True); keep('pic', f'{fid}-{list(SAY).index(key)}', b)
    return [w, I.size[1]]


def rows():
    for l in open(os.path.join(F, 'p1.jsonl')):
        r = json.loads(l); L = r['license']; p = r['id'] != 'a2z'
        yield r['id'], dict(name=r['name'].split(' (')[0], maker=r['maker'], skin=r['style'], wt=r['weights'], mood=r['mood'].replace(' ', ', ') if ',' not in r['mood'] else r['mood'],
            avoid=r['avoid'], get=r['get'], css=r['css'],
            lic=dict(name=L['name'], print=L['print'], web=L['web'], app=L['app_embed'], video=L['video'], modify=L['modify'], share=L['redistribute'], note=L['note'],
                     proof='원문' if p else '글꼴 파일', url=r['license_url']))
    for k, (nm, mk, st, wt, li, lu, get, mood, av) in W.NEW.items():
        a = W.LIC[li]
        yield k, dict(name=nm, maker=mk, skin=st, wt=wt, mood=mood, avoid=av, get=get, css='',
            lic=dict(name=a[0], print=a[1], web=a[2], app=a[3], video=a[4], modify=a[5], share=a[6], note=a[7], proof=a[8], url=lu))


out, seen = [], set()
for fid, r in rows():
    assert fid not in seen, fid; seen.add(fid)
    fs = sorted(glob.glob(os.path.join(RAW, fid + '-[0-9]*')), key=lambda p: int(p.rsplit('-', 1)[1]))
    assert fs, fid
    r.update(id=fid, skin=SKIN[r['skin']], use=[u for u, s in W.USE.items() if fid in s.split()], pair=W.PAIR[fid], body=fid in W.BODY)
    f0 = TTFont(fs[0], lazy=True); r['n'] = sum(0xAC00 <= c <= 0xD7A3 for c in f0.getBestCmap())
    r['w'] = []; ok = r['lic']['modify'] is True
    if not ok: fs = fs[:1] if len(fs) == 1 else [fs[0] if r['body'] else fs[-1]]
    for p in fs:
        w = int(p.rsplit('-', 1)[1]); data = load(p, w); h, adv = measure(data); r['w'].append(w)
        if p == fs[0]: r['h'], r['adv'] = h, adv
        if ok: cut(data, fid, w)
        else: r['pic'] = [picture(data, fid, k, t, h) for k, t in SAY.items()]
    out.append(r)
order = ' '.join(W.USE.values()).split()
out.sort(key=lambda r: order.index(r['id']))
paid = [dict(name=r['name'], maker=r['maker'], price=r['price'], mood=r['mood'], use=r['for'], get=r['get'], note=r['license']['note'])
        for r in map(json.loads, open(os.path.join(F, 'p2.jsonl')))]
mix = [dict(ko=r['ko'], kw=r['ko_weight'], la=r['latin'], lw=r['latin_weight'], s=r['scale_used'], mode=r['mode'], use=r['use'].replace(' 본문은 24번','').replace(' 표에는 font-variant-numeric:lining-nums',' 표에는 안 맞는다'), **{'for': r['for']})
       for r in map(json.loads, open(os.path.join(F, 'p2-짝.jsonl')))]
D = dict(say=SAY, top=W.TOP, fonts=out, paid=paid, mix=mix, cdn=W.CDN)
open(os.path.join(F, 'data.js'), 'w').write('window.FONTS=' + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + ';\n')
LOAD = '''
for(const [k,v] of Object.entries(PACK.cut)){const i=k.lastIndexOf('-');document.fonts.add(new FontFace('c-'+k.slice(0,i),Uint8Array.from(atob(v),c=>c.charCodeAt(0)),{weight:k.slice(i+1)}))}
'''
open(os.path.join(F, 'pack.js'), 'w').write('window.PACK=' + json.dumps(PACK, separators=(',', ':')) + ';' + LOAD)
print(len(out), '종, 그림', sum('pic' in r for r in out), '종, 원문 확인', sum(r['lic']['proof'] == '원문' for r in out), '글꼴 파일', sum(r['lic']['proof'] == '글꼴 파일' for r in out), '옮긴 글', sum(r['lic']['proof'] == '옮긴 글' for r in out))
