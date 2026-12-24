"""'AI 잘 쓰는 법' 표지(icons/tile/aimanual.webp)를 그린다. 번호가 붙은 카드 선반을 AI 작업실의 고양이가 하나씩 오르는 장면.
    pip install bpy pillow
    python tools/cover/aimanual.py          # 800x2000. 시험할 때는 뒤에 0.4 같은 배율
선반과 사다리, 빛은 Blender로, 고양이는 AI 작업실 그림(workroom/img/ch/claude_a*.webp)을 그대로 쓴다."""
import math, sys
from pathlib import Path
import bpy
from bpy_extras.object_utils import world_to_camera_view as view
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
K = float(sys.argv[1]) if len(sys.argv) > 1 else 1
W, H = int(800 * K), int(2000 * K)
TILT = math.radians(13)
WALL, CARD, WOOD = '#8fc4b7', '#fdf6e8', '#b9793f'
MARK = ['#e2574c', '#2f7fbf', '#2c9a72', '#8a63c7', '#e2574c']
TOPS = [1.5, 4.55, 7.6, 10.65, 13.7]
CATS = [('claude_a-b', 10), ('claude_a-b', 6), ('claude_a', 9), ('claude_a-c', 8), ('claude_a-b', 8)]  # 고민하고, 적고, 시키고, 받고, 기뻐한다
SIDE = [-1, 1, -1, 1, -1]


def lin(h):
    f = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)) + (1,)


def mat(c, rough=.55, grain=0):
    m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = lin(c); p.inputs['Roughness'].default_value = rough
    if grain:  # 나뭇결
        t, s, n, r = (nt.nodes.new(k) for k in ('ShaderNodeTexCoord', 'ShaderNodeMapping', 'ShaderNodeTexNoise', 'ShaderNodeValToRGB'))
        s.inputs['Scale'].default_value = (.35, 6, 9); n.inputs['Scale'].default_value = 3; n.inputs['Detail'].default_value = 6
        nt.links.new(t.outputs['Object'], s.inputs[0]); nt.links.new(s.outputs[0], n.inputs[0]); nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], p.inputs['Base Color'])
        d = lin(c); r.color_ramp.elements[0].color = tuple(v * .55 for v in d[:3]) + (1,); r.color_ramp.elements[1].color = tuple(min(1, v * 1.35) for v in d[:3]) + (1,)
        r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .7
    return m


def box(c, s, m, bev=.06, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot); o = bpy.context.object; o.scale = s
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(m)
    b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 4
    for f in o.data.polygons: f.use_smooth = True
    return o


def rod(a, b, r, m):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(a + b) / 2, rotation=d.to_track_quat('Z', 'Y').to_euler(), vertices=32)
    o = bpy.context.object; o.data.materials.append(m)
    for f in o.data.polygons: f.use_smooth = True


def light(loc, to, power, size, col=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc); o = bpy.context.object; o.data.energy = power; o.data.size = size; o.data.color = col
    o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; card, wood = mat(CARD, .6), mat(WOOD, .5, 1)
box((0, 1.6, 10), (30, .2, 50), mat(WALL, .9), .01)
for i, z in enumerate(TOPS):
    x, col = SIDE[i] * 1.55, mat(MARK[i], .45)
    box((x, .35, z - .16), (5.6, 2.3, .32), card, .07)          # 카드 한 장
    box((x, .4, z - .5), (5.6, 2.2, .34), wood, .05)            # 받치는 나무 선반
    px = x + SIDE[i] * 1.4
    bpy.ops.mesh.primitive_cylinder_add(radius=.52, depth=.16, location=(px, -.86, z - .34), rotation=(math.pi / 2, 0, 0), vertices=96)
    o = bpy.context.object; o.data.materials.append(col); b = o.modifiers.new('b', 'BEVEL'); b.width = .05; b.segments = 4; b.limit_method = 'ANGLE'
    bpy.ops.object.text_add(location=(px, -.97, z - .34), rotation=(math.pi / 2, 0, 0)); t = bpy.context.object
    t.data.body = str(i + 1); t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = .82; t.data.extrude = .015; t.data.offset = .018; t.data.materials.append(card)
    if i < 4:  # 다음 카드로 오르는 사다리
        lx, n = SIDE[i] * -.55, 6; a, b = (z, -.25), (TOPS[i + 1] - .02, -.95)
        for s in (-.42, .42): rod((lx + s, a[1], a[0]), (lx + s, b[1], b[0] + .35), .075, wood)
        for k in range(1, n + 1): q = k / (n + .6); rod((lx - .42, a[1] + (b[1] - a[1]) * q, a[0] + (b[0] + .35 - a[0]) * q), (lx + .42, a[1] + (b[1] - a[1]) * q, a[0] + (b[0] + .35 - a[0]) * q), .055, wood)
light((-7, -9, 23), (0, 0, 9), 1500, 5, (1, .93, .82)); light((9, -12, 8), (0, 0, 7), 480, 9, (.86, .93, 1))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, .96, .9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
bpy.ops.object.camera_add(rotation=(math.pi / 2 - TILT, 0, 0)); cam = bpy.context.object; sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = 20
cam.location = Vector((0, 0, 9.55)) + Vector((0, -math.cos(TILT), math.sin(TILT))) * 30
sc.render.engine = 'CYCLES'; sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'
sc.render.filepath = '/tmp/aimanual.png'; bpy.ops.render.render(write_still=True); bpy.context.view_layer.update()

im = Image.open('/tmp/aimanual.png').convert('RGBA')
for i, (name, n) in enumerate(CATS):
    s = Image.open(ROOT / f'workroom/img/ch/{name}.webp').convert('RGBA').crop((n * 160, 0, n * 160 + 160, 160))
    if i == 0: s.paste((0, 0, 0, 0), (118, 0, 160, 42))  # 선반에 가리는 물음표는 뺀다
    s = s.crop(s.getbbox())
    s.putalpha(s.getchannel('A').point(lambda v: max(0, min(255, int((v - 70) * 1.5)))))  # 흰 테를 깎는다
    k = 2.55 / 20 * H / 142; s = s.resize((round(s.width * k), round(s.height * k)), Image.LANCZOS)
    v = view(sc, cam, Vector((SIDE[i] * 1.95, -.1, TOPS[i]))); x, y = v.x * W, (1 - v.y) * H
    sh, e = Image.new('RGBA', im.size), Image.new('L', (round(s.width * .8), round(26 * K)), 0)
    ImageDraw.Draw(e).ellipse((0, 0, e.width - 1, e.height - 1), fill=120); sh.paste((70, 40, 15, 255), (round(x - e.width / 2), round(y - e.height * .62)), e)
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(7 * K))); lay = Image.new('RGBA', im.size); lay.paste(s, (round(x - s.width / 2), round(y - s.height + 5 * K))); im = Image.alpha_composite(im, lay)
im = im.convert('RGB')
if K == 1:
    im.save(ROOT / 'icons/tile/aimanual.webp', quality=88)
    im.crop((0, 880, 800, 1480)).save(ROOT / 'icons/tile/aimanual-w.webp', quality=88)  # 휴대폰의 눕힌 칸: 둘째와 셋째 카드
else:
    im.save('/tmp/aimanual-small.png')
