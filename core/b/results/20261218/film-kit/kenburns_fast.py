"""kenburns_fast.py — 사진 한 장 → 켄 번스(천천히 확대·이동) 프레임을 빠르고 떨림 없이.
2026-12-18 계정 B, 가족 앨범 영상 부품. Pillow + numpy + ffmpeg만.

핵심: 자르는 상자를 '소수 좌표'로 두고 Image.resize(box=…)로 한 번에 자르기+줄이기
(정수로 반올림해 자르면 천천히 움직일 때 1px씩 덜덜 떨린다).
그림은 장면마다 한 번, 가장 크게 확대될 때도 출력 해상도가 나올 만큼만 미리 줄여 둔다.
"""
import math, os, subprocess, tempfile
from concurrent.futures import ProcessPoolExecutor
from PIL import Image

W, H, FPS = 1920, 1080, 30


def ease(u):
    """켄 번스 움직임 곡선(처음·끝이 부드러운 사인 꼴)."""
    u = min(1.0, max(0.0, u))
    return 0.5 - 0.5 * math.cos(math.pi * u)


def cover_box(iw, ih, ow=W, oh=H):
    """출력 비율로 사진을 꽉 채우는 가장 큰 상자(가운데)."""
    r = ow / oh
    if iw / ih > r:
        cw, ch = ih * r, ih
    else:
        cw, ch = iw, iw / r
    return cw, ch


def box_at(u, iw, ih, z0=1.0, z1=1.12, c0=(0.5, 0.5), c1=(0.5, 0.5), ow=W, oh=H):
    """u(0~1)일 때 원본 좌표의 소수 상자 (x0, y0, x1, y1). z=확대(1=꽉 채움), c=가운데(0~1 비율)."""
    e = ease(u)
    z = z0 + (z1 - z0) * e
    cx = c0[0] + (c1[0] - c0[0]) * e
    cy = c0[1] + (c1[1] - c0[1]) * e
    cw, ch = cover_box(iw, ih, ow, oh)
    w, h = cw / z, ch / z
    x0 = min(max(cx * iw - w / 2, 0.0), iw - w)
    y0 = min(max(cy * ih - h / 2, 0.0), ih - h)
    return (x0, y0, x0 + w, y0 + h)


def prescale(img, z_max, ow=W, oh=H, margin=1.3):
    """가장 크게 확대될 때 상자 폭이 출력 폭×margin이 되도록 한 번만 줄인다. 반환: (그림, 배율).
    margin 1.0(딱 1:1)이면 bilinear가 소수 위치마다 선명도가 달라져 천천히 움직일 때 반짝이며 떨린다(시험에서 0.21px) — 1.3이면 0.014px."""
    cw, _ = cover_box(*img.size, ow, oh)
    need = ow * margin / (cw / z_max)          # 원본 1px이 출력에서 몇 px이어야 하나
    if need >= 1.0:
        return img, 1.0
    s = need
    small = img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS, reducing_gap=3.0)
    return small, small.width / img.width


def scene_frames(img, dur, fps=FPS, z0=1.0, z1=1.12, c0=(0.5, 0.5), c1=(0.5, 0.5), ow=W, oh=H, method='box'):
    """장면 하나의 프레임(PIL RGB)을 차례로 낸다.
    method: 'box'(추천 — 미리 줄이기 + 소수 상자 resize) · 'affine'(기준선 — 원본에 매 프레임 affine) · 'int'(정수 자르기 — 떨림 비교용)"""
    img = img.convert('RGB')
    n = max(1, round(dur * fps))
    if method == 'box':
        src, s = prescale(img, max(z0, z1), ow, oh)
    else:
        src, s = img, 1.0
    iw, ih = img.size
    for k in range(n):
        u = k / max(1, n - 1)
        x0, y0, x1, y1 = box_at(u, iw, ih, z0, z1, c0, c1, ow, oh)
        if method == 'affine':
            a = (x1 - x0) / ow
            yield src.transform((ow, oh), Image.AFFINE, (a, 0, x0, 0, a, y0), Image.BILINEAR)
        elif method == 'int':
            yield src.crop((round(x0), round(y0), round(x1), round(y1))).resize((ow, oh), Image.BILINEAR)
        else:
            yield src.resize((ow, oh), Image.BILINEAR, box=(x0 * s, y0 * s, x1 * s, y1 * s), reducing_gap=None)


def ffmpeg_scene_cmd(path, dur, out, fps=FPS, z0=1.0, z1=1.12, c0=(0.5, 0.5), c1=(0.5, 0.5), ow=W, oh=H, up=2):
    """(c) ffmpeg 필터만으로 한 장면: 그림을 출력의 up배로 키운 뒤 crop(식)→scale. crop 좌표가 정수라 up이 작으면 떨린다."""
    d = f'(0.5-0.5*cos(PI*min(t/{dur},1)))'
    z = f'({z0}+({z1}-{z0})*{d})'
    cw, ch = ow * up, oh * up
    vf = (f"scale={cw}:{ch}:force_original_aspect_ratio=increase,crop={cw}:{ch},"
          f"crop=w='{cw}/{z}':h='{ch}/{z}':x='max(0,min(iw-ow,({c0[0]}+({c1[0]}-{c0[0]})*{d})*iw-ow/2))':"
          f"y='max(0,min(ih-oh,({c0[1]}+({c1[1]}-{c0[1]})*{d})*ih-oh/2))',scale={ow}:{oh}:flags=bilinear,setsar=1,format=yuv420p")
    return ['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(fps), '-t', str(dur), '-i', str(path),
            '-vf', vf, '-c:v', 'libx264', '-preset', 'ultrafast', '-qp', '0', str(out)]


def _encode_scene(job):
    """(d) 한 프로세스가 장면 하나를 무손실 중간 파일로."""
    path, dur, kw, out, fps = job
    img = Image.open(path)
    ow, oh = kw.get('ow', W), kw.get('oh', H)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{ow}x{oh}', '-r', str(fps),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'ultrafast', '-qp', '0', '-pix_fmt', 'yuv444p', out], stdin=subprocess.PIPE)
    for f in scene_frames(img, dur, fps, **kw):
        p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
    return out


def render_film(scenes, out, xfade=1.0, fps=FPS, workers=2, crf=19, preset='medium', audio=None, tmpdir=None, post_vf=None):
    """추천 렌더: 장면을 프로세스 workers개로 나눠 무손실 중간 파일로 만든 뒤, ffmpeg xfade로 한 번에 이어 붙여 최종 인코딩.
    scenes: [(그림 경로, 길이초, {z0,z1,c0,c1} 또는 None)] — 길이는 전환 1초를 포함한 화면에 보이는 시간.
    post_vf: 따뜻한 색·비네팅·자막 같은 뒤처리 필터 문자열(예 'eq=…,vignette=PI/5')."""
    tmp = tmpdir or tempfile.mkdtemp(prefix='kb_')
    jobs = [(p, d, (kw or {}), os.path.join(tmp, f's{i:03d}.mkv'), fps) for i, (p, d, kw) in enumerate(scenes)]
    with ProcessPoolExecutor(workers) as ex:
        parts = list(ex.map(_encode_scene, jobs))
    cmd = ['ffmpeg', '-v', 'error', '-y']
    for p in parts:
        cmd += ['-i', p]
    if audio:
        cmd += ['-stream_loop', '-1', '-i', audio]
    fc, last, t = [], '[0:v]', 0.0
    for i in range(1, len(parts)):
        t += scenes[i - 1][1] - xfade
        lab = f'[x{i}]'
        fc.append(f'{last}[{i}:v]xfade=transition=fade:duration={xfade}:offset={t:.3f}{lab}')
        last = lab
    total = sum(d for _, d, _ in scenes) - xfade * (len(scenes) - 1)
    fc.append(f'{last}{post_vf + "," if post_vf else ""}format=yuv420p[v]')
    cmd += ['-filter_complex', ';'.join(fc), '-map', '[v]']
    if audio:
        cmd += ['-map', f'{len(parts)}:a', '-af', f'afade=t=in:d=1.5,afade=t=out:st={max(0, total - 3):.2f}:d=3,loudnorm=I=-16', '-c:a', 'aac', '-b:a', '192k']
    cmd += ['-t', f'{total:.3f}', '-c:v', 'libx264', '-preset', preset, '-crf', str(crf), '-r', str(fps), '-movflags', '+faststart', out]
    subprocess.run(cmd, check=True)
    return out
