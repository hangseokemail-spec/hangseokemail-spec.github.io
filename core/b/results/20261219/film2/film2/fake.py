"""fake.py — 가짜 자료만으로 시험 재료를 만든다(실제 가족 자료 없음).

- 사진: 색 그라데이션 + 도형 + 가짜 얼굴(동그라미 눈·입) + '가짜 사진 N' 글씨, 가로/세로 섞음
- 영상: testsrc2/mandelbrot/cellauto 위에 움직이는 가짜 얼굴, 가로/세로, 30·60fps, HEVC+HLG 꼬리표 하나
- 소리: '말소리 흉내'(성대 펄스+포먼트+음절 4Hz+쉼, 웃음 흉내), '조용함'(약한 잡음), '큰 현장음'(분홍 잡음 덩어리)
- 곡: 박자 있는 합성 곡(킥·스네어·하이햇·베이스·화음, 도입-벌스-후렴-브리지-후렴-끝) 두 곡
  python3 -m film2.fake OUT_DIR
"""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from .common import ffmpeg, font_path, save_json

SR = 48000


# ---------------- 사진 ----------------
def fake_photo(path, w, h, seed, label):
    r = random.Random(seed)
    a = np.array([r.randrange(40, 220) for _ in range(3)], np.float32)
    b = np.array([r.randrange(40, 220) for _ in range(3)], np.float32)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :, None]
    t = (0.6 * yy + 0.4 * xx)
    img = Image.fromarray((a * (1 - t) + b * t).astype(np.uint8))
    d = ImageDraw.Draw(img)
    for _ in range(r.randrange(4, 9)):   # 배경 도형(창문·나무 흉내)
        x0, y0 = r.randrange(0, w), r.randrange(0, h)
        s = r.randrange(min(w, h) // 12, min(w, h) // 3)
        col = tuple(r.randrange(0, 256) for _ in range(3))
        (d.ellipse if r.random() < .5 else d.rectangle)([x0, y0, x0 + s, y0 + s], fill=col)
    for k in range(r.choice([1, 1, 2, 3])):   # 가짜 얼굴
        fs = min(w, h) // r.choice([4, 5, 6])
        cx, cy = r.randrange(fs, max(fs + 1, w - fs)), r.randrange(fs, max(fs + 1, h - fs))
        d.ellipse([cx - fs // 2, cy - fs // 2, cx + fs // 2, cy + fs // 2], fill=(250, 214, 180), outline=(80, 50, 30), width=4)
        e = fs // 8
        d.ellipse([cx - fs // 5 - e, cy - fs // 8 - e, cx - fs // 5 + e, cy - fs // 8 + e], fill=(30, 30, 30))
        d.ellipse([cx + fs // 5 - e, cy - fs // 8 - e, cx + fs // 5 + e, cy - fs // 8 + e], fill=(30, 30, 30))
        d.arc([cx - fs // 4, cy, cx + fs // 4, cy + fs // 4], 10, 170, fill=(160, 40, 40), width=5)
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(font_path(), max(28, min(w, h) // 14))
    d.text((w // 20, h - h // 9), label, font=f, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
    img.save(path, quality=90)


# ---------------- 소리 ----------------
def _formant_vowel(n, f0, formants, sr=SR, rng=None):
    """성대 펄스열 → 포먼트 공명(2차 공진기 셋)."""
    t = np.arange(n) / sr
    f0c = f0 * (1 + 0.08 * np.sin(2 * np.pi * 3.3 * t) + 0.03 * rng.standard_normal() )
    ph = np.cumsum(f0c / sr)
    src = (np.diff(np.floor(ph), prepend=0) > 0).astype(np.float32)
    src = np.convolve(src, np.exp(-np.arange(40) / 6.0), 'same')
    out = np.zeros(n, np.float32)
    for F, bw in formants:
        rr = math.exp(-math.pi * bw / sr)
        a1, a2 = -2 * rr * math.cos(2 * math.pi * F / sr), rr * rr
        y = np.zeros(n, np.float32); y1 = y2 = 0.0
        for i in range(n):   # 짧은 소리라 파이썬 반복으로 충분
            v = src[i] - a1 * y1 - a2 * y2
            y[i] = v; y2, y1 = y1, v
        out += y / (np.abs(y).max() + 1e-9)
    return out


VOWELS = [[(730, 90), (1090, 110), (2440, 160)], [(270, 60), (2290, 100), (3010, 160)],
          [(530, 70), (1840, 100), (2480, 160)], [(570, 80), (840, 100), (2410, 160)], [(300, 60), (870, 90), (2240, 160)]]


def speech_like(dur, seed, child=True, laugh=False):
    """말소리 흉내: 음절(0.12~0.28초)마다 모음 + 앞에 자음 잡음, 문장 사이 쉼. 웃음은 '하하하' 반복."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    y = np.zeros(n, np.float32)
    t = 0.2
    base = 300 if child else 180
    while t < dur - 0.3:
        words = rng.integers(3, 9)
        for _ in range(words):
            L = float(rng.uniform(0.12, 0.28)) if not laugh else 0.14
            m = int(L * SR)
            i0 = int(t * SR)
            if i0 + m >= n:
                break
            v = _formant_vowel(m, base * float(rng.uniform(0.85, 1.25)), VOWELS[int(rng.integers(0, 5))] if not laugh else VOWELS[0], rng=rng)
            env = np.sin(np.linspace(0, np.pi, m)) ** 0.7
            c = int(0.03 * SR)   # 자음(짧은 잡음)
            v[:c] += 0.4 * rng.standard_normal(c).astype(np.float32) * np.linspace(1, 0, c)
            y[i0:i0 + m] += 0.5 * v * env
            t += L + (0.06 if laugh else float(rng.uniform(0.02, 0.08)))
        t += float(rng.uniform(0.3, 0.9))
    return y


def ambient(dur, seed, level=0.01, loud=False):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    w = rng.standard_normal(n).astype(np.float32)
    # 분홍 잡음 근사(1차 저역 여러 개)
    p = np.zeros(n, np.float32)
    for a, g in ((0.99, .5), (0.95, .3), (0.8, .2)):
        p += g * _iir1(w * (1 - a), a).astype(np.float32)
    p /= (np.abs(p).max() + 1e-9)
    y = level * p
    if loud:   # 차 지나감·박수 흉내: 0.5~2초 큰 덩어리
        t = 0.5
        while t < dur - 1:
            L = rng.uniform(0.5, 2.0); i0, m = int(t * SR), int(L * SR)
            env = np.sin(np.linspace(0, np.pi, min(m, n - i0)))
            y[i0:i0 + len(env)] += 0.5 * p[i0:i0 + len(env)] * env * 8
            t += L + rng.uniform(0.5, 2.0)
    return y


def _iir1(x, a):
    out = np.empty_like(x)
    s = 0.0
    # 블록 단위 누적으로 빠르게: y[n] = a*y[n-1] + x[n]
    blk = 4096
    powers = a ** np.arange(blk, dtype=np.float64)
    for i in range(0, len(x), blk):
        seg = x[i:i + blk].astype(np.float64)
        m = len(seg)
        # 블록 안은 합성곱, 앞 블록 꼬리는 지수 감쇠로
        conv = np.convolve(seg, powers[:m])[:m]
        out[i:i + m] = conv + s * powers[:m] * a
        s = out[i + m - 1]
    return out


def write_wav(path, y, sr=SR):
    import wave
    y = np.clip(y, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((y * 32767).astype('<i2').tobytes())


# ---------------- 곡 ----------------
def fake_song(path, bpm, seed, sections=None):
    """박자 있는 합성 곡. sections = [(이름, 마디 수, 세기 0~1)]."""
    rng = np.random.default_rng(seed)
    sections = sections or [('intro', 8, .3), ('verse', 16, .55), ('chorus', 16, .95), ('verse', 8, .5),
                            ('bridge', 8, .4), ('chorus', 16, 1.0), ('outro', 8, .35)]
    spb = 60 / bpm
    bars = sum(s[1] for s in sections)
    n = int((bars * 4 * spb + 2) * SR)
    y = np.zeros(n, np.float32)
    kick = np.sin(2 * np.pi * np.cumsum(np.linspace(120, 45, int(.18 * SR))) / SR) * np.exp(-np.linspace(0, 6, int(.18 * SR)))
    snare = rng.standard_normal(int(.15 * SR)) * np.exp(-np.linspace(0, 8, int(.15 * SR)))
    hat = rng.standard_normal(int(.04 * SR)) * np.exp(-np.linspace(0, 10, int(.04 * SR)))
    hat = np.diff(hat, prepend=0)
    root = 110 * 2 ** (rng.integers(0, 7) / 12)
    prog = [0, 5, 7, 3] if seed % 2 else [0, 9, 5, 7]
    bar = 0
    for name, nb, eng in sections:
        for k in range(nb):
            t0 = (bar * 4) * spb
            semi = prog[k % 4]
            f = root * 2 ** (semi / 12)
            # 화음 패드(한 마디)
            m = int(4 * spb * SR); i0 = int(t0 * SR)
            tt = np.arange(m) / SR
            pad = sum(np.sin(2 * np.pi * f * r * 2 * tt) for r in (1, 1.26, 1.5)) / 3
            pad *= 0.12 * (0.5 + eng) * np.minimum(1, tt / 0.05) * np.minimum(1, (4 * spb - tt) / 0.1)
            y[i0:i0 + m] += pad[:len(y) - i0]
            for b in range(4):
                tb = int((t0 + b * spb) * SR)
                if eng > .35 or b == 0:
                    y[tb:tb + len(kick)] += (0.9 if b == 0 else 0.6) * kick[:len(y) - tb]
                if eng > .45 and b in (1, 3):
                    y[tb:tb + len(snare)] += 0.35 * eng * snare[:len(y) - tb]
                for h in (0, .5) if eng > .5 else (0,):
                    th = int((t0 + (b + h) * spb) * SR)
                    y[th:th + len(hat)] += 0.15 * eng * hat[:len(y) - th]
                # 베이스
                mb = int(spb * SR * .9); tb2 = np.arange(mb) / SR
                bs = np.sign(np.sin(2 * np.pi * f / 2 * tb2)) * np.exp(-tb2 * 3) * 0.12 * eng
                y[tb:tb + mb] += bs[:len(y) - tb]
            # 후렴 멜로디
            if name == 'chorus':
                for b in range(8):
                    tb = int((t0 + b * spb / 2) * SR); mb = int(spb / 2 * SR * .8)
                    fm = f * 4 * 2 ** (int(rng.choice([0, 2, 4, 7, 9])) / 12)
                    tb2 = np.arange(mb) / SR
                    y[tb:tb + mb] += (0.1 * np.sin(2 * np.pi * fm * tb2) * np.exp(-tb2 * 4))[:len(y) - tb]
            bar += 1
    y /= np.abs(y).max() + 1e-9
    y *= 0.8
    tmp = path + '.wav'
    write_wav(tmp, y)
    ffmpeg('-i', tmp, '-ac', '2', '-c:a', 'libmp3lame', '-b:a', '192k', path)
    os.remove(tmp)
    return {'path': path, 'bpm': bpm, 'sections': sections}


# ---------------- 영상 ----------------
VSRC = ['testsrc2=s={w}x{h}:r={r}', 'mandelbrot=s={w}x{h}:r={r}', 'cellauto=s={w}x{h}:r={r}:rule=110',
        'life=s={w}x{h}:r={r}:mold=10:ratio=0.1', 'gradients=s={w}x{h}:r={r}:speed=0.02', 'smptehdbars=s={w}x{h}:r={r}']


def fake_video(path, w, h, fps, dur, audio, seed, hevc_hlg=False, shake=False, label=''):
    src = VSRC[seed % len(VSRC)].format(w=w, h=h, r=fps)
    fs = min(w, h) // 4
    face = os.path.join(os.path.dirname(path), f'.face{seed}.png')
    im = Image.new('RGBA', (fs, fs), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([4, 4, fs - 4, fs - 4], fill=(250, 214, 180, 255), outline=(80, 50, 30, 255), width=4)
    d.ellipse([fs * .3 - 8, fs * .38 - 8, fs * .3 + 8, fs * .38 + 8], fill=(20, 20, 20, 255))
    d.ellipse([fs * .7 - 8, fs * .38 - 8, fs * .7 + 8, fs * .38 + 8], fill=(20, 20, 20, 255))
    d.arc([fs * .3, fs * .5, fs * .7, fs * .75], 10, 170, fill=(160, 40, 40, 255), width=5)
    im.save(face)
    aw = path + '.wav'
    write_wav(aw, audio)
    jit = "+18*sin(t*23)" if shake else ""
    fc = (f"[0:v][1:v]overlay=x='(W-w)/2+(W-w)/3*sin(t*0.9+{seed})'{jit}:y='(H-h)/2+(H-h)/4*cos(t*0.7)'{jit},"
          f"drawtext=fontfile='{font_path()}':text='{label}':x=20:y=h-th-20:fontsize={max(24, min(w, h) // 18)}:fontcolor=white:borderw=3[v]")
    enc = (['-c:v', 'libx265', '-preset', 'ultrafast', '-x265-params', 'log-level=error', '-pix_fmt', 'yuv420p10le',
            '-color_primaries', 'bt2020', '-color_trc', 'arib-std-b67', '-colorspace', 'bt2020nc', '-tag:v', 'hvc1']
           if hevc_hlg else ['-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '23', '-pix_fmt', 'yuv420p'])
    ffmpeg('-f', 'lavfi', '-t', dur, '-i', src, '-loop', '1', '-i', face, '-i', aw,
           '-filter_complex', fc, '-map', '[v]', '-map', '2:a', '-t', dur, *enc, '-c:a', 'aac', '-b:a', '128k', path)
    os.remove(aw); os.remove(face)


def make_all(out):
    os.makedirs(out, exist_ok=True)
    pd, vd, md = (os.path.join(out, x) for x in ('photos', 'videos', 'music'))
    for p in (pd, vd, md):
        os.makedirs(p, exist_ok=True)
    rnd = random.Random(7)
    items = []
    # 사진 40장: 가로 24 · 세로 16, 2024-04 한 달에 흩어 놓음(하루 → 주 → 달 넓히기 시험)
    for i in range(40):
        portrait = i % 5 in (1, 3)
        w, h = (1500, 2000) if portrait else (2400, 1600)
        p = os.path.join(pd, f'p{i:02d}.jpg')
        fake_photo(p, w, h, 100 + i, f'가짜 사진 {i + 1}')
        day = 1 + (i * 29) // 40
        items.append({'id': f'p{i:02d}', 'kind': 'photo', 'path': p, 't': f'2024-04-{day:02d}T{9 + i % 9:02d}:00:00',
                      'who': rnd.choice(['첫째', '둘째', '첫째·둘째', '가족']), 'portrait': portrait,
                      'score': round(rnd.uniform(0.3, 1.0), 2)})
    # 영상 10개: 말소리 4(웃음 1), 조용 3, 큰 현장음 2, 흔들림 1. 세로 6
    spec = [('voice', 1, 12, 30, False), ('quiet', 0, 9, 60, False), ('voice', 1, 20, 30, False), ('loud', 0, 10, 30, True),
            ('laugh', 1, 8, 30, False), ('quiet', 1, 14, 60, False), ('voice', 0, 16, 30, False), ('quiet', 1, 7, 30, False),
            ('loud', 1, 11, 30, False), ('voice', 1, 25, 30, False)]
    for i, (snd, por, dur, fps, shake) in enumerate(spec):
        w, h = (540, 960) if por else (960, 540)
        if snd == 'voice':
            a = speech_like(dur, 10 + i) + ambient(dur, 50 + i, 0.01)
        elif snd == 'laugh':
            a = speech_like(dur, 10 + i, laugh=True) + ambient(dur, 50 + i, 0.01)
        elif snd == 'loud':
            a = ambient(dur, 50 + i, 0.03, loud=True)
        else:
            a = ambient(dur, 50 + i, 0.003)
        p = os.path.join(vd, f'v{i:02d}.mp4' if i != 5 else f'v{i:02d}.mov')
        fake_video(p, w, h, fps, dur, a, i, hevc_hlg=(i == 5), shake=shake, label=f'가짜 영상 {i + 1} ({snd})')
        day = 2 + i * 3
        items.append({'id': f'v{i:02d}', 'kind': 'video', 'path': p, 't': f'2024-04-{day:02d}T15:00:00',
                      'who': rnd.choice(['첫째', '둘째', '첫째·둘째']), 'portrait': bool(por), 'score': round(rnd.uniform(0.5, 1.0), 2),
                      'truth': snd})
    songs = [fake_song(os.path.join(md, 'song_a.mp3'), 104, 1),
             fake_song(os.path.join(md, 'song_b.mp3'), 122, 2, [('intro', 4, .3), ('verse', 8, .5), ('chorus', 8, .9),
                                                                ('verse', 8, .55), ('chorus', 8, 1.0), ('outro', 4, .3)])]
    save_json({'items': items, 'songs': songs}, os.path.join(out, 'fake_items.json'))
    return items, songs


if __name__ == '__main__':
    make_all(sys.argv[1] if len(sys.argv) > 1 else 'fake')
