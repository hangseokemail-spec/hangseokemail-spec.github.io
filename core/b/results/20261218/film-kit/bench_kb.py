"""kenburns_fast 시험: 가짜 그림(색면·격자·글자)으로 속도·화질(SSIM)·떨림을 잰다. 2vCPU 가정은 taskset -c 0,1로 돌린다.
  taskset -c 0,1 python3 bench_kb.py > bench.txt"""
import json, math, os, subprocess, sys, tempfile, time
import numpy as np
from PIL import Image, ImageDraw
import kenburns_fast as K

T = tempfile.mkdtemp(prefix='kbb_')

def fake(i, w=4032, h=3024):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = (127 + 120 * np.sin(x / (300 + 40 * i) + i)).astype(np.uint8)
    g = (127 + 120 * np.sin(y / (260 + 30 * i))).astype(np.uint8)
    b = (127 + 120 * np.sin((x + y) / 500 + 2 * i)).astype(np.uint8)
    im = Image.fromarray(np.dstack([r, g, b]))
    d = ImageDraw.Draw(im)
    for k in range(0, w, 96): d.line([(k, 0), (k, h)], fill=(255, 255, 255), width=1)
    for k in range(0, h, 96): d.line([(0, k), (w, k)], fill=(20, 20, 20), width=1)
    for k in range(40): d.ellipse([(k * 97 % w, k * 211 % h), (k * 97 % w + 160, k * 211 % h + 160)], outline=(250, 240, 0), width=3)
    for k in range(30): d.text((k * 131 % w, k * 89 % h), f'TEST {i}-{k} 0123456789', fill=(0, 0, 0))
    p = os.path.join(T, f'f{i}.jpg'); im.save(p, quality=92); return p

IMGS = [fake(i) for i in range(3)]

def gray(f): return np.asarray(f.convert('L'), np.float32) if isinstance(f, Image.Image) else f

def ssim(a, b, k=7):
    a, b = gray(a), gray(b)
    def box(x):
        c = np.cumsum(np.cumsum(np.pad(x, ((1, 0), (1, 0))), 0), 1)
        return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    ma, mb = box(a), box(b)
    va, vb, cab = box(a * a) - ma * ma, box(b * b) - mb * mb, box(a * b) - ma * mb
    return float(np.mean(((2 * ma * mb + C1) * (2 * cab + C2)) / ((ma * ma + mb * mb + C1) * (va + vb + C2))))

def shift(a, b):
    """위상 상관으로 a→b 가로 이동(소수 px)."""
    A, B = np.fft.fft2(a), np.fft.fft2(b)
    R = A * np.conj(B); R /= np.abs(R) + 1e-9
    r = np.real(np.fft.ifft2(R))
    iy, ix = np.unravel_index(np.argmax(r), r.shape)
    def sub(v, m, i, n):
        a0, b0, c0 = m(i - 1), m(i), m(i + 1)
        den = a0 - 2 * b0 + c0
        return i + (0.5 * (a0 - c0) / den if den else 0)
    sx = sub(None, lambda j: r[iy, j % r.shape[1]], ix, r.shape[1])
    if sx > r.shape[1] / 2: sx -= r.shape[1]
    return sx

def jitter(frames):
    """천천히 가로로만 움직이는 장면에서 프레임 사이 이동의 들쭉날쭉(px, 표준편차)과 멈칫한 프레임 수."""
    g = [gray(f)[400:656, 800:1312] for f in frames]
    d = np.array([shift(g[i], g[i + 1]) for i in range(len(g) - 1)])
    sm = np.convolve(np.pad(d, 3, mode='edge'), np.ones(7) / 7, 'valid')
    return float(np.std(d - sm)), 0

def decode(path, n=None):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, K.H, K.W, 3)
    return [Image.fromarray(x) for x in (a if n is None else a[:n])]

out = {}
img = Image.open(IMGS[0]); img.load()
DUR = 4.3; N = round(DUR * K.FPS)
ZOOM = dict(z0=1.0, z1=1.18, c0=(0.45, 0.5), c1=(0.55, 0.45))
PAN = dict(z0=1.15, z1=1.15, c0=(0.47, 0.5), c1=(0.53, 0.5))   # 4.3초에 약 100px — 1프레임 0.8px 안팎

# 기준(화질 정답): 원본 전체에서 소수 상자 LANCZOS(제대로 된 줄이기)
def ref_frames(kw, idx):
    res = []
    for k in idx:
        u = k / (N - 1); x0, y0, x1, y1 = K.box_at(u, *img.size, kw['z0'], kw['z1'], kw['c0'], kw['c1'])
        res.append(img.resize((K.W, K.H), Image.LANCZOS, box=(x0, y0, x1, y1)))
    return res
IDX = [0, 30, 64, 100, N - 1]
REF = ref_frames(ZOOM, IDX)

if os.environ.get('PART', 'all') in ('all', 'scene'):
    rows = []
    for m in ['affine', 'int', 'box']:
        t = time.perf_counter(); fr = list(K.scene_frames(img, DUR, **ZOOM, method=m)); el = time.perf_counter() - t
        s = np.mean([ssim(fr[i], r) for i, r in zip(IDX, REF)])
        jp = list(K.scene_frames(img, DUR, **PAN, method=m)); j, st = jitter(jp)
        rows.append((m, el / N * 1000, el / N * 1800, s, j, st)); del fr, jp

    # (c) ffmpeg 필터만
    for up in (1, 2):
        p = os.path.join(T, f'c{up}.mkv'); t = time.perf_counter()
        subprocess.run(K.ffmpeg_scene_cmd(IMGS[0], DUR, p, **ZOOM, up=up), check=True); el = time.perf_counter() - t
        fr = decode(p); s = np.mean([ssim(fr[i], r) for i, r in zip(IDX, REF) if i < len(fr)])
        p2 = os.path.join(T, f'cp{up}.mkv'); subprocess.run(K.ffmpeg_scene_cmd(IMGS[0], DUR, p2, **PAN, up=up), check=True)
        j, st = jitter(decode(p2)); rows.append((f'ffmpeg crop식 ×{up}', el / N * 1000, el / N * 1800, s, j, st))

    print('## 장면 하나(4.3초·129프레임) — 프레임 만들기만, 1분(1800프레임)으로 환산')
    print('| 방법 | 프레임당 ms | 1분 환산 초 | SSIM(기준 대비) | 떨림 px(작을수록) |')
    print('|---|---|---|---|---|')
    for r in rows: print(f'| {r[0]} | {r[1]:.1f} | {r[2]:.0f} | {r[3]:.4f} | {r[4]:.3f} |')
    print('(ffmpeg 줄은 무손실 ultrafast 인코딩 시간 포함)')

if os.environ.get('PART', 'all') == 'scene':
    sys.exit()
# 1분 영상 전체: 14장면 × 5.21초(전환 1초 겹침) ≈ 60초
SC = [(IMGS[i % 3], 5.21, dict(z0=1.0, z1=1.12 + 0.02 * (i % 3), c0=(0.45 + 0.01 * (i % 5), 0.5), c1=(0.55, 0.47))) for i in range(14)]
total = sum(d for _, d, _ in SC) - 13
def seq(method, path):
    """한 프로세스: 파이썬에서 프레임·전환(smoothstep)을 다 만들고 ffmpeg 한 번(crf19 medium)."""
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{K.W}x{K.H}', '-r', '30', '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    prev_tail = None; X = 30
    for si, (ip, d, kw) in enumerate(SC):
        im = Image.open(ip); fr = K.scene_frames(im, d, **kw, method=method)
        buf = []
        for k, f in enumerate(fr):
            if prev_tail is not None and k < X:
                u = (k + 1) / (X + 1); w = u * u * (3 - 2 * u)
                f = Image.fromarray((np.asarray(prev_tail[k], np.float32) * (1 - w) + np.asarray(f, np.float32) * w).astype(np.uint8))
            nleft = round(d * 30) - k
            if si < len(SC) - 1 and nleft <= X:
                buf.append(f); continue
            p.stdin.write(f.tobytes())
        prev_tail = buf if buf else None
    p.stdin.close(); p.wait()

res = []
for name, fn in [('A식 한 프로세스 + affine(원본)', lambda o: seq('affine', o)), ('한 프로세스 + box(추천 프레임)', lambda o: seq('box', o)),
                 ('box + 2프로세스 + ffmpeg xfade (추천)', lambda o: K.render_film(SC, o, workers=2))]:
    o = os.path.join(T, f'film_{len(res)}.mp4'); t = time.perf_counter(); fn(o); el = time.perf_counter() - t
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', o], capture_output=True, text=True).stdout)
    res.append((name, el, dur, os.path.getsize(o) / 1e6))
print('\n## 1080p30 1분 영상(14장면·전환 1초) 끝까지 — CPU', os.sched_getaffinity(0).__len__(), '개')
print('| 방법 | 걸린 초 | 영상 길이 | 파일 MB |')
print('|---|---|---|---|')
for r in res: print(f'| {r[0]} | {r[1]:.0f} | {r[2]:.1f} | {r[3]:.1f} |')
