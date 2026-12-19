"""render.py — 계획 JSON → mp4(1080p30).

장면마다 짧은 조각(같은 인코딩 설정)을 차례로 만들고 concat(복사)로 잇는다. 전환은 조각 머리에서 굽는다:
  dissolve/burn/match = 앞 조각 마지막 프레임을 얹어 사라지게, flash = 흰빛에서 들어옴, zoom = 줌 펀치, ramp = 슬로 모션.
소리는 numpy로 한 번에 섞는다(음악 + 영상 원음, 말소리면 음악을 내리거나 끔, 페이드 300~500ms) → loudnorm -16 LUFS.
메모리: 사진 장면은 프레임 한 장씩 만들어 ffmpeg stdin으로 흘림. 영상 장면은 ffmpeg 필터만. 소리 배열은 4분에 약 100MB.
  python3 -m film2.render plan.json music.wav out.mp4 [--work DIR]
"""
import argparse, json, math, os, shutil, subprocess, sys, tempfile, time, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .common import ENC, FPS, H, W, ffmpeg, font_path, has_filter, load_json, peak_rss_mb, probe

SR = 48000
SERIF = ['/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc']
GAP = 8


# ---------------- 글자 ----------------
def _font(kind, size):
    pref = SERIF[0] if kind == 'serif' and os.path.exists(SERIF[0]) else None
    return ImageFont.truetype(font_path(pref), size)


def caption_layer(text, w, h, kind='sans', scale=1.0):
    """자막 RGBA 한 장(왼쪽 아래, 그늘 띠 + 테두리)."""
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if not text:
        return im
    size = int(h * 0.055 * scale)
    f = _font(kind, size)
    d = ImageDraw.Draw(im)
    x0, y0 = int(w * 0.06), int(h * (0.86 if scale <= 1.2 else 0.80))
    bb = d.textbbox((x0, y0), text, font=f, stroke_width=3)
    pad = int(size * 0.45)
    band = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle([0, bb[1] - pad, w, min(h, bb[3] + pad)], fill=(0, 0, 0, 70))
    band = band.filter(ImageFilter.GaussianBlur(pad))
    im.alpha_composite(band)
    d = ImageDraw.Draw(im)
    d.text((x0, y0), text, font=f, fill=(255, 255, 255, 255), stroke_width=max(2, size // 18), stroke_fill=(0, 0, 0, 200))
    return im


# ---------------- 사진 장면 ----------------
def _ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _prep(path, box_w, box_h, zmax):
    """사진을 칸(box)에 덮이게 한 번만 줄여 둠(최대 확대 × 1.3 여유)."""
    im = Image.open(path)
    try:
        from PIL import ImageOps
        im = ImageOps.exif_transpose(im)
    except Exception:
        pass
    im = im.convert('RGB')
    s = max(box_w / im.width, box_h / im.height) * zmax * 1.3
    if s < 1:
        im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    return im


def _kb_frame(im, bw, bh, z, cx, cy):
    """소수 좌표 box로 자르기+줄이기 한 번(떨림 없음 — film-kit 1판 방식)."""
    base = min(im.width / bw, im.height / bh)
    cw, ch = bw * base / z, bh * base / z
    cw, ch = min(cw, im.width), min(ch, im.height)
    x = max(0.0, min(max(cx * im.width - cw / 2, 0), im.width - cw))
    y = max(0.0, min(max(cy * im.height - ch / 2, 0), im.height - ch))
    return im.resize((bw, bh), Image.BILINEAR, box=(x, y, x + cw, y + ch))


def photo_frames(sc, w, h, n, rng_seed=0):
    kb = sc['kb']
    lay = sc['layout']
    zmax = max(kb['z0'], kb['z1'], 1.0)
    if lay == 'full':
        ims = [_prep(sc['src'][0], w, h, zmax)]
        boxes = [(0, 0, w, h)]
    elif lay in ('split2', 'split3'):
        k = 2 if lay == 'split2' else 3
        pw = (w - GAP * (k - 1)) // k
        boxes = [(i * (pw + GAP), 0, pw, h) for i in range(k)]
        ims = [_prep(p, pw, h, zmax) for p in sc['src'][:k]]
    else:  # blur: 흐린 배경 + 세로 사진 가운데
        src = _prep(sc['src'][0], w, h, 1.0)
        bg = _kb_frame(src, w // 8, h // 8, 1.0, .5, .5).filter(ImageFilter.GaussianBlur(6)).resize((w, h), Image.BILINEAR)
        bg = Image.blend(bg, Image.new('RGB', (w, h), (0, 0, 0)), 0.35)
        im0 = Image.open(sc['src'][0])
        try:
            from PIL import ImageOps
            im0 = ImageOps.exif_transpose(im0)
        except Exception:
            pass
        fh = h
        fw = min(w, int(round(im0.width * fh / im0.height / 2) * 2))
        fg = im0.convert('RGB').resize((int(fw * zmax * 1.1), int(fh * zmax * 1.1)), Image.LANCZOS)
        ims = [fg]
        boxes = [((w - fw) // 2, 0, fw, fh)]
    static = kb['z0'] == kb['z1'] and kb['c0'] == kb['c1']
    still_fr = None
    for f in range(n):
        if static and still_fr is not None:
            yield still_fr.copy()
            continue
        p = f / max(1, n - 1)
        e = _ease(p)
        z = kb['z0'] + (kb['z1'] - kb['z0']) * e
        cx = kb['c0'][0] + (kb['c1'][0] - kb['c0'][0]) * e
        cy = kb['c0'][1] + (kb['c1'][1] - kb['c0'][1]) * e
        if lay == 'blur':
            fr = bg.copy()
        else:
            fr = Image.new('RGB', (w, h), (12, 12, 12))
        for j, (im, (x, y, bw, bh)) in enumerate(zip(ims, boxes)):
            # 칸마다 조금씩 다르게 흐름(분할 화면이 한 덩어리로 안 보이게)
            dz = 1 + (z - 1) * (1 - 0.3 * j)
            dx = (cx - .5) * (1 if j % 2 == 0 else -1) + .5
            fr.paste(_kb_frame(im, bw, bh, max(1.0, dz), dx, cy), (x, y))
        if static:
            still_fr = fr
        yield fr


# ---------------- 전환(조각 머리) ----------------
def _burn_layer(w, h, seed):
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h // 8, 0:w // 8].astype(np.float32)
    cx, cy = r.uniform(0, w // 8), r.uniform(0, h // 8)
    g = np.exp(-(((xx - cx) / (w / 14)) ** 2 + ((yy - cy) / (h / 10)) ** 2))
    a = np.stack([255 * g, 150 * g, 60 * g], -1).clip(0, 255).astype(np.uint8)
    return Image.fromarray(a).resize((w, h), Image.BILINEAR)


def apply_head(fr, k, sc, prev_last, burn):
    """사진 프레임 k번째에 전환 효과를 얹음."""
    tr = sc['transition']
    d = int(round(tr.get('d', 0) * FPS))
    if d <= 0 or k >= d:
        return fr
    a = 1 - (k + 1) / (d + 1)
    t = tr['type']
    if t in ('dissolve', 'match') and prev_last is not None:
        return Image.blend(fr, prev_last, a)
    if t == 'burn':
        base = Image.blend(fr, prev_last, a) if prev_last is not None else fr
        return Image.fromarray(np.minimum(255, np.asarray(base, np.uint16) + (np.asarray(burn, np.uint16) * a * 1.4).astype(np.uint16)).astype(np.uint8))
    if t == 'flash':
        return Image.blend(fr, Image.new('RGB', fr.size, (255, 255, 255)), a)
    return fr


def _punch(fr, k, zmax):
    n = int(0.25 * FPS)
    if k >= n:
        return fr
    z = 1 + (zmax - 1) * (1 - _ease(k / n))
    return _kb_frame(fr, fr.width, fr.height, z, .5, .5)


def render_photo(sc, out, plan, g, prev_last, w=W, h=H, cap_scale=1.0):
    n = max(1, int(round(sc['dur'] * FPS)))
    cap = caption_layer(sc.get('caption'), w, h, plan.get('font', 'sans'), cap_scale) if sc.get('caption') else None
    hold = g['captions']['hold_s'] * FPS
    burn = _burn_layer(w, h, sc['i']) if sc['transition']['type'] == 'burn' else None
    vf = _post_vf(plan, w, h)
    p = subprocess.Popen(['ffmpeg', '-hide_banner', '-nostdin', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                          '-s', f'{w}x{h}', '-r', str(FPS), '-i', '-', '-vf', vf, *ENC, '-an', out], stdin=subprocess.PIPE)
    last = None
    try:
        for k, fr in enumerate(photo_frames(sc, w, h, n)):
            if sc.get('punch'):
                fr = _punch(fr, k, g['kenburns']['punch_zoom'])
            fr = apply_head(fr, k, sc, prev_last, burn)
            if cap is not None and k < hold + 12:
                al = min(1.0, k / 9.0) * min(1.0, max(0.0, (hold + 12 - k) / 12.0))
                c = cap if al >= 1 else Image.fromarray((np.asarray(cap) * np.array([1, 1, 1, al])).astype(np.uint8))
                fr = fr.convert('RGBA'); fr.alpha_composite(c); fr = fr.convert('RGB')
            p.stdin.write(fr.tobytes())
            last = fr
    finally:
        p.stdin.close(); p.wait()
    if p.returncode:
        raise RuntimeError(f'사진 장면 {sc["i"]} 인코딩 실패')
    return last


def _post_vf(plan, w, h):
    vf = [plan.get('grade') or 'null']
    if plan.get('letterbox'):
        bh = int((h - w / 2.39) / 2)
        vf.append(f'drawbox=x=0:y=0:w={w}:h={bh}:color=black:t=fill,drawbox=x=0:y={h - bh}:w={w}:h={bh}:color=black:t=fill')
    vf.append('format=yuv420p')
    return ','.join(vf)


# ---------------- 영상 장면 ----------------
def _tonemap(info):
    if not info.get('hdr'):
        return ''
    if has_filter('zscale') and has_filter('tonemap'):
        tin = info.get('transfer') or 'arib-std-b67'
        return (f'zscale=tin={tin}:min=bt2020nc:pin=bt2020:t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,'
                f'tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,')
    # zscale이 없으면 톤맵 없이 안전하게: 색만 8비트로 낮추고 대비·채도를 살짝 내림(너무 진하게 뜨는 것 막기)
    return 'format=yuv420p,eq=contrast=0.92:saturation=0.85:gamma=1.05,'


def _layout_chain(lay, i, w, h):
    if lay == 'full':
        return f'[v{i}]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1[L{i}]'
    if lay == 'blur':
        return (f'[v{i}]split[a{i}][b{i}];[a{i}]scale={w // 8}:{h // 8}:force_original_aspect_ratio=increase,crop={w // 8}:{h // 8},'
                f'boxblur=6:2,scale={w}:{h},eq=brightness=-0.1[bg{i}];[b{i}]scale=-2:{h}[fg{i}];'
                f'[bg{i}][fg{i}]overlay=(W-w)/2:0,setsar=1[L{i}]')
    raise ValueError(lay)


def render_video(sc, out, plan, g, prev_last_png, work, w=W, h=H, cap_scale=1.0):
    n = max(1, int(round(sc['dur'] * FPS)))
    dur = n / FPS
    ramp = sc.get('ramp')
    src_len = dur if not ramp else dur * ramp['slow_from'] + dur * (1 - ramp['slow_from']) * ramp['factor']
    args, fc = [], []
    srcs = sc['src'][:2] if sc['layout'] == 'split2' else sc['src'][:1]
    for j, (src, ss) in enumerate(zip(srcs, sc['ss'])):
        info = probe(src)
        args += ['-threads', '2', '-ss', f'{ss:.3f}', '-t', f'{src_len + 0.5:.3f}', '-i', src]   # 4K HEVC 디코드 메모리 묶기(약 480MB)
        chain = f'[{j}:v]' + _tonemap(info)
        if ramp:
            a1 = dur * ramp['slow_from']
            chain += (f'split[r{j}a][r{j}b];[r{j}a]trim=0:{a1:.3f},setpts=PTS-STARTPTS[r{j}x];'
                      f'[r{j}b]trim={a1:.3f}:{src_len:.3f},setpts=(PTS-STARTPTS)/{ramp["factor"]}[r{j}y];'
                      f'[r{j}x][r{j}y]concat=n=2:v=1:a=0,')
        chain += f'fps={FPS},tpad=stop_mode=clone:stop_duration=2[v{j}]'
        fc.append(chain)
    if sc['layout'] == 'split2':
        pw = (w - GAP) // 2
        for j in range(2):
            fc.append(f'[v{j}]scale={pw}:{h}:force_original_aspect_ratio=increase,crop={pw}:{h},setsar=1[s{j}]')
        fc.append(f'[s0]pad={pw + GAP}:{h}:0:0:color=0x0c0c0c[s0p];[s0p][s1]hstack=inputs=2,scale={w}:{h},setsar=1[L]')
    else:
        fc.append(_layout_chain(sc['layout'], 0, w, h).replace('[L0]', '[L]'))
    cur = 'L'
    if sc.get('punch'):
        z = g['kenburns']['punch_zoom']
        fc.append(f"[{cur}]zoompan=z='if(lt(on,{int(.25 * FPS)}),{z}-({z}-1)*on/{int(.25 * FPS)},1)':d=1:"
                  f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={FPS}[P]")
        cur = 'P'
    fc.append(f'[{cur}]{_post_vf(plan, w, h).replace(",format=yuv420p", "")}[G]')
    cur = 'G'
    k = len(srcs)
    tr = sc['transition']
    d = tr.get('d', 0)
    if sc.get('caption'):
        cp = os.path.join(work, f'cap{sc["i"]}.png')
        caption_layer(sc['caption'], w, h, plan.get('font', 'sans'), cap_scale).save(cp)
        hold = g['captions']['hold_s']
        args += ['-loop', '1', '-t', f'{dur:.3f}', '-i', cp]
        fc.append(f'[{k}:v]format=rgba,fade=t=in:st=0:d=0.3:alpha=1,fade=t=out:st={hold:.2f}:d=0.4:alpha=1[cap]')
        fc.append(f'[{cur}][cap]overlay=0:0:eof_action=pass[C]')
        cur = 'C'; k += 1
    if tr['type'] in ('dissolve', 'match', 'burn') and prev_last_png and d > 0:
        args += ['-loop', '1', '-t', f'{d + 0.1:.3f}', '-i', prev_last_png]
        fc.append(f'[{k}:v]format=rgba,fade=t=out:st=0:d={d:.3f}:alpha=1[pl]')
        fc.append(f'[{cur}][pl]overlay=0:0:eof_action=pass[X]')
        cur = 'X'; k += 1
        if tr['type'] == 'burn':
            fc.append(f'color=c=0xFF9440:s={w}x{h}:r={FPS}:d={d:.3f},format=rgba,fade=t=out:st=0:d={d:.3f}:alpha=1,'
                      f'colorchannelmixer=aa=0.55[bn];[{cur}][bn]overlay=0:0:eof_action=pass[Y]')
            cur = 'Y'
    elif tr['type'] == 'flash' and d > 0:
        fc.append(f'[{cur}]fade=t=in:st=0:d={d:.3f}:color=white[F]')
        cur = 'F'
    fc.append(f'[{cur}]format=yuv420p[out]')
    ffmpeg(*args, '-filter_complex', ';'.join(fc), '-map', '[out]', '-frames:v', n, *ENC, '-an', out)


def last_frame(path, png):
    ffmpeg('-sseof', '-0.2', '-i', path, '-update', '1', '-q:v', '2', png)
    return png


# ---------------- 소리 ----------------
def _read_audio(src, ss, dur, speed=1.0):
    raw = ffmpeg('-ss', f'{ss:.3f}', '-t', f'{dur:.3f}', '-i', src, '-vn', '-ac', '2', '-ar', SR, '-f', 'f32le', '-').stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)


def _read_wav(path):
    raw = ffmpeg('-i', path, '-ac', '2', '-ar', SR, '-f', 'f32le', '-').stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)


def mix_audio(plan, music_wav, out_wav, g, with_orig=True):
    """음악 + 원음. 장면마다 음악 크기(dB)를 정하고 duck_fade_ms로 부드럽게 잇는다. 그래프용 자료도 돌려줌."""
    S = g['sound']
    total = plan['duration']
    N = int(round(total * SR)) + SR // 10
    mix = np.zeros((N, 2), np.float32)
    off = plan.get('music_offset', 0.0)
    # 음악 크기 곡선(100Hz)
    R = 100
    gain = np.full(int(total * R) + 2, 10 ** (S['music_db'] / 20), np.float32)
    gain[:int(off * R)] = 0.0
    lanes = []
    # 장면마다 음악 감쇠 목표(dB). 말이 시작되기 down_ms 전부터 내리고, 끝난 뒤 hold_ms 기다렸다 up_ms 동안 올림(아스트라 2.2~2.3절).
    base_db = S['music_db']
    tgt = np.full(len(gain), base_db, np.float32)
    up_ms = np.zeros(len(gain), np.float32)
    FLOOR = -60.0
    for sc in plan['scenes']:
        snd = sc.get('sound') or {}
        if sc['kind'] != 'video' or not with_orig or snd.get('mode') in (None, 'music') or 'music_db' not in snd and snd.get('mode') != 'voice':
            continue
        md = snd.get('music_db', S.get('voice_music_db'))
        lvl = FLOOR if md is None else base_db + md
        dn = snd.get('down_ms', S['duck_fade_ms']) / 1000
        hold = snd.get('hold_ms', 0) / 1000
        a = max(0, int((sc['t0'] - dn) * R)); b = min(len(tgt), int((sc['t1'] + hold) * R))
        tgt[a:b] = np.minimum(tgt[a:b], lvl)
        up_ms[a:b] = np.maximum(up_ms[a:b], snd.get('up_ms', S['duck_fade_ms']))
        lanes.append((sc['t0'], sc['t1'], snd['mode']))
    # 다음 말까지 keep_low_gap_s 안이면 낮은 채로(문장 사이마다 음악을 올리지 않음)
    gap = int(S.get('keep_low_gap_s', 0) * R)
    if gap:
        low = tgt < base_db - 0.5
        i = 0
        while i < len(tgt):
            if low[i]:
                j = i
                while j < len(tgt) and low[j]:
                    j += 1
                k = j
                while k < len(tgt) and not low[k] and k - j <= gap:
                    k += 1
                if k < len(tgt) and low[k] and k - j <= gap:
                    tgt[j:k] = np.maximum(tgt[j - 1], tgt[k]); up_ms[j:k] = up_ms[j - 1]
                i = j if j > i else i + 1
            else:
                i += 1
    # 비대칭 이동: 내릴 때 빠르게(앞당겨 놓은 down 구간 안에서), 올릴 때 up_ms 동안
    cur, out = base_db, np.empty(len(tgt), np.float32)
    last_up = float(S['duck_fade_ms'])
    span = base_db - FLOOR
    for i in range(len(tgt)):
        t_ = tgt[i]
        if up_ms[i] > 0:
            last_up = float(up_ms[i])
        if t_ < cur:
            cur = max(t_, cur - span / max(1.0, 0.2 * R))
        elif t_ > cur:
            cur = min(t_, cur + span / max(1.0, last_up / 1000 * R))
        out[i] = cur
    gain_s = np.where(out <= FLOOR + 0.5, 0.0, 10 ** (out / 20)).astype(np.float32)
    if off > 0:   # 콜드 오픈 뒤 음악 들어올 때
        fi = int(g['cold_open']['music_in_fade_s'] * R)
        s0 = int(off * R)
        gain_s[:s0] = 0
        gain_s[s0:s0 + fi] *= np.linspace(0, 1, min(fi, len(gain_s) - s0))
    m = _read_wav(music_wav)
    s0 = int(off * SR)
    L = min(len(m), N - s0)
    env = np.interp(np.arange(L) / SR + off, np.arange(len(gain_s)) / R, gain_s).astype(np.float32)
    mix[s0:s0 + L] += m[:L] * env[:, None]
    del m, env
    # 원음
    if with_orig:
        for sc in plan['scenes']:
            snd = sc.get('sound') or {}
            if sc['kind'] != 'video' or snd.get('mode') in (None, 'music'):
                continue
            a = _read_audio(sc['src'][0], sc['ss'][0], sc['dur'])
            if not len(a):
                continue
            gdb = snd.get('orig_db', 0) - (6 if sc['layout'] == 'split2' else 0)
            a = a * (10 ** (gdb / 20))
            fl = int((0.15 if snd['mode'] == 'voice' else 0.3) * SR)
            fl = min(fl, len(a) // 3)
            if fl > 0:
                ramp = np.linspace(0, 1, fl, dtype=np.float32)[:, None]
                a[:fl] *= ramp; a[-fl:] *= ramp[::-1]
            i0 = int(sc['t0'] * SR)
            n = min(len(a), N - i0)
            mix[i0:i0 + n] += a[:n]
    fo = int(S['end_fade_s'] * SR)
    mix[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
    pk = float(np.abs(mix).max()) + 1e-9
    mix *= min(1.0, 0.89 / pk)
    with wave.open(out_wav, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype('<i2').tobytes())
    return {'gain': gain_s[::5].round(3).tolist(), 'gain_rate': R / 5, 'lanes': lanes}


# ---------------- 한 편 ----------------
def render(plan, music_wav, out, g, work=None, w=W, h=H, cap_scale=1.0, audio_versions=(('', True),), keep=False):
    t_start = time.time()
    own = work is None
    work = work or tempfile.mkdtemp(prefix='film2_')
    os.makedirs(work, exist_ok=True)
    segs, prev_img, prev_png = [], None, None
    timing = []
    for sc in plan['scenes']:
        t0 = time.time()
        seg = os.path.join(work, f'seg{sc["i"]:03d}.mp4')
        if sc['kind'] == 'photo':
            prev_img = render_photo(sc, seg, plan, g, prev_img, w, h, cap_scale)
            prev_png = None
        else:
            if prev_png is None and prev_img is not None:
                prev_png = os.path.join(work, f'last{sc["i"]:03d}.png'); prev_img.save(prev_png)
            render_video(sc, seg, plan, g, prev_png, work, w, h, cap_scale)
            prev_img = None
            prev_png = last_frame(seg, os.path.join(work, f'last{sc["i"]:03d}.png'))
            prev_img = Image.open(prev_png).convert('RGB')
        segs.append(seg)
        timing.append((sc['kind'], sc['layout'], sc['dur'], round(time.time() - t0, 2)))
    lst = os.path.join(work, 'list.txt')
    with open(lst, 'w') as f:
        for s in segs:
            f.write(f"file '{s}'\n")
    vid = os.path.join(work, 'video.mp4')
    ffmpeg('-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', vid)
    t_video = time.time() - t_start
    S = g['sound']
    outs, info = [], None
    for suffix, with_orig in audio_versions:
        mixw = os.path.join(work, f'mix{suffix}.wav')
        info_v = mix_audio(plan, music_wav, mixw, g, with_orig)
        info = info or info_v
        o = out if not suffix else out.replace('.mp4', f'{suffix}.mp4')
        ffmpeg('-i', vid, '-i', mixw, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
               '-af', f"loudnorm=I={S['lufs']}:TP={S['true_peak']}:LRA=11,aresample={SR}", '-c:a', 'aac', '-b:a', '192k',
               '-movflags', '+faststart', '-shortest', o)
        outs.append(o)
    rss = peak_rss_mb()
    rep = {'outputs': outs, 'seconds_total': round(time.time() - t_start, 1), 'seconds_video': round(t_video, 1),
           'film_seconds': plan['duration'], 'scenes': len(plan['scenes']), 'peak_rss_mb_self': rss[0],
           'peak_rss_mb_child_max': rss[1], 'per_scene': timing, 'audio_map': info}
    if own and not keep:
        shutil.rmtree(work, ignore_errors=True)
    return rep


def contact_sheet(mp4, png, every=4, cols=8, width=240):
    d = probe(mp4)['duration']
    n = max(1, int(math.ceil(d / every)))
    rows = int(math.ceil(n / cols))
    ffmpeg('-i', mp4, '-vf', f'fps=1/{every},scale={width}:-2,tile={cols}x{rows}:padding=4:margin=4:color=0x202020',
           '-frames:v', 1, '-update', 1, png)


def sound_graph(mp4, png, audio_map, plan, width=1600):
    """위: 최종 소리 파형(showwavespic). 아래: 음악 크기 곡선 + 원음 띠(말=빨강·현장=초록·큰소리=주황·조용=회색) + 장면 경계."""
    wav_png = png + '.w.png'
    ffmpeg('-i', mp4, '-filter_complex', f'aformat=channel_layouts=mono,showwavespic=s={width}x240:colors=0x3a7bd5', '-frames:v', 1, wav_png)
    top = Image.open(wav_png).convert('RGB')
    os.remove(wav_png)
    hb = 200
    im = Image.new('RGB', (width, 240 + hb), (250, 250, 250))
    im.paste(top, (0, 0))
    d = ImageDraw.Draw(im)
    T = plan['duration']
    sx = width / T
    for sc in plan['scenes']:
        x = int(sc['t0'] * sx)
        d.line([x, 240, x, 240 + hb], fill=(210, 210, 210))
    col = {'voice': (220, 50, 50), 'ambient': (60, 160, 80), 'loud': (240, 140, 30), 'quiet': (150, 150, 150)}
    for a, b, m in audio_map['lanes']:
        d.rectangle([int(a * sx), 240 + hb - 40, int(b * sx), 240 + hb - 10], fill=col.get(m, (100, 100, 100)))
    gn = audio_map['gain']; r = audio_map['gain_rate']
    pts = [(int(i / r * sx), int(240 + 20 + (1 - min(1, v)) * (hb - 80))) for i, v in enumerate(gn)]
    d.line(pts, fill=(40, 80, 200), width=2)
    f = ImageFont.truetype(font_path(), 18)
    d.text((8, 244), '음악 크기(파랑) · 원음: 말소리 빨강 / 현장음 초록 / 큰 소리 주황 / 조용 회색 · 세로줄 = 장면 경계', font=f, fill=(30, 30, 30))
    im.save(png)


def main(argv=None):
    from .plan import load_grammar
    ap = argparse.ArgumentParser()
    ap.add_argument('plan'); ap.add_argument('music'); ap.add_argument('out'); ap.add_argument('--work'); ap.add_argument('--grammar')
    a = ap.parse_args(argv)
    rep = render(load_json(a.plan), a.music, a.out, load_grammar(a.grammar), a.work)
    rep.pop('audio_map', None)
    json.dump(rep, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
