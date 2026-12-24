#!/usr/bin/env python3
"""견본 캐릭터가 나오는 demo.html을 파일 하나로 묶는다(바깥 파일 없이 열리게).
  embed.py 원고.html 나갈곳.html
원고 안의 `<!--RIG motions=a-walk,s-slash faces=joy,sad chars=nari,mongto-->` 자리에 틀과 자료를 넣는다.
넣은 뒤 쓸 수 있는 것: DATA.motions, DATA.faces, DATA.chars, RigCore, RigDraw.scene(g,움직임,캐릭터,초), RigDraw.bust(g,캐릭터,표정,초)."""
import json, os, re, sys
R = os.path.dirname(os.path.abspath(__file__)); M = os.path.dirname(R)
rd = lambda p: open(os.path.join(M, p), encoding='utf-8').read()
def put(m):
    a = dict(x.split('=', 1) for x in m[1].split() if '=' in x); pick = lambda k: [x for x in a.get(k, '').split(',') if x]
    ms = [json.loads(rd(f'motions/{i}.json')) for i in pick('motions')]
    for x in ms: [x.pop(k, None) for k in ('src', 'point', 'wrong', 'vary', 'timing', 'seen')]
    need = {k['face'] for x in ms for k in x['keys']} | set(pick('faces')) | {'neutral'}
    keep = 'id name browIn browOut browSkew lidU lidL pupil look mouthW mouthOpen mouthCurve mouthSkew teeth tongue tilt fx eyeShape mouthShape'.split()
    fs = [{k: f[k] for k in keep if k in f} for f in json.loads(rd('faces/faces.json')) if f['id'] in need]
    ck = 'id name headW headH torso arm leg hand foot shoulder hip totalH palette walk_vary'.split()
    cs = [{k: c[k] for k in ck if k in c} for c in json.loads(rd('charm/proportions.json')) if not pick('chars') or c['id'] in pick('chars')]
    js = lambda s: s.replace('</script', '<\\/script')
    return f"<script>{js(rd('rig/rig.js'))}\n{js(rd('rig/draw.js'))}\nwindow.DATA={js(json.dumps({'motions': ms, 'faces': fs, 'chars': cs}, ensure_ascii=False, separators=(',', ':')))};RigCore.setFaces(DATA.faces);</script>"
s = open(sys.argv[1], encoding='utf-8').read(); s, n = re.subn(r'<!--RIG(.*?)-->', put, s)
assert n == 1, 'RIG 자리가 하나 있어야 한다'
open(sys.argv[2], 'w', encoding='utf-8').write(s); print(sys.argv[2], len(s))
