"""analyze.py — 영상 클립 하나 → JSON(길이·회전·세로·장면마다 움직임/흔들림/얼굴·소리 구간·쓸 만한 구간 후보).

ffmpeg로 낮은 해상도(가로 160) 회색 프레임 4fps, 소리 16kHz 모노만 뽑아 흘려 읽는다(프레임을 통째로 들지 않음).
  python3 -m film2.analyze clip.mov [--yunet face_detection_yunet_2023mar.onnx] > clip.json
"""
import argparse, json, subprocess, sys
import numpy as np

from .common import probe

AFPS = 16000
VF_FPS = 4          # 분석 프레임/초
VW = 160            # 분석 가로(세로 영상이면 세로가 이보다 큼)
BLOCK = 0.5         # 요약 칸(초)
FRAME, HOPA = 512, 160   # 소리 32ms 창 · 10ms 간격


# ---------------- 그림 ----------------
def _video_stream(path, info):
    w = VW
    h = int(round(VW * info['height'] / info['width'] / 2) * 2)
    cmd = ['ffmpeg', '-v', 'error', '-nostdin', '-i', str(path), '-an',
           '-vf', f'fps={VF_FPS},scale={w}:{h}:flags=area,format=gray', '-f', 'rawvideo', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = w * h
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n:
                break
            yield np.frombuffer(b, np.uint8).reshape(h, w)
    finally:
        p.stdout.close(); p.wait()


def _faces_stream(path, info, model, every=1.0):
    """YuNet(OpenCV FaceDetectorYN)로 1초에 한 번 얼굴 수. 모델이 없으면 None."""
    try:
        import cv2
        if not model:
            return None
        w = 320
        h = int(round(320 * info['height'] / info['width'] / 2) * 2)
        det = cv2.FaceDetectorYN.create(model, '', (w, h), 0.7, 0.3, 50)
    except Exception:
        return None
    cmd = ['ffmpeg', '-v', 'error', '-nostdin', '-i', str(path), '-an',
           '-vf', f'fps={1/every},scale={w}:{h},format=bgr24', '-f', 'rawvideo', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    out = []
    n = w * h * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        img = np.frombuffer(b, np.uint8).reshape(h, w, 3)
        _, f = det.detect(img)
        out.append(0 if f is None else int(len(f)))
    p.stdout.close(); p.wait()
    return out


def video_features(path, info):
    """프레임마다: 움직임(이웃 프레임 차 평균, 0~1), 흔들림(전역 이동 크기 — 위상 상관), 선명도, 밝기."""
    import cv2
    prev, prevf = None, None
    rows = []
    win = None
    for g in _video_stream(path, info):
        f = g.astype(np.float32)
        if win is None:
            win = cv2.createHanningWindow((g.shape[1], g.shape[0]), cv2.CV_32F)
        if prev is None:
            mot, shift = 0.0, 0.0
        else:
            mot = float(np.mean(np.abs(f - prevf))) / 255.0
            (dx, dy), _ = cv2.phaseCorrelate(prevf, f, win)
            shift = float(np.hypot(dx, dy)) / g.shape[1]      # 화면 너비 대비 이동
        sharp = float(cv2.Laplacian(g, cv2.CV_32F).var())
        rows.append((mot, shift, sharp, float(f.mean()) / 255.0))
        prev, prevf = g, f
    return np.array(rows, np.float32).reshape(-1, 4)


# ---------------- 소리 ----------------
def _audio(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(path), '-vn', '-ac', '1', '-ar', str(AFPS),
                          '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32)


def audio_features(y):
    """10ms마다: 크기(dBFS), 말소리 대역(300~3400Hz) 비율, 영교차율, 유성음 정도(자기상관 80~500Hz), 스펙트럼 평탄도."""
    if len(y) < FRAME:
        return np.zeros((0, 5), np.float32)
    rows = []
    win = np.hanning(FRAME).astype(np.float32)
    freqs = np.fft.rfftfreq(FRAME, 1 / AFPS)
    band = (freqs >= 300) & (freqs <= 3400)
    lag_lo, lag_hi = AFPS // 500, AFPS // 80
    # 1초씩 묶어 계산 — 5분 영상도 메모리 수 MB
    step = HOPA * 100
    for s0 in range(0, len(y) - FRAME + 1, step):
        seg = y[s0:s0 + step + FRAME]
        n = 1 + (len(seg) - FRAME) // HOPA
        if n <= 0:
            continue
        idx = np.arange(FRAME)[None, :] + HOPA * np.arange(n)[:, None]
        fr = seg[idx]
        rms = np.sqrt(np.mean(fr ** 2, axis=1)) + 1e-9
        db = 20 * np.log10(rms)
        zcr = np.mean(np.abs(np.diff(np.signbit(fr), axis=1)), axis=1)
        X = np.abs(np.fft.rfft(fr * win, axis=1)) ** 2 + 1e-12
        br = X[:, band].sum(1) / X.sum(1)
        flat = np.exp(np.mean(np.log(X), axis=1)) / np.mean(X, axis=1)
        # 유성음: 파워 스펙트럼의 역변환 = 자기상관
        ac = np.fft.irfft(X, axis=1)[:, :lag_hi + 1]
        ac = ac / (ac[:, :1] + 1e-12)
        voi = ac[:, lag_lo:lag_hi + 1].max(1)
        rows.append(np.stack([db, br, zcr, voi, flat], 1))
    return np.concatenate(rows).astype(np.float32)


def _median(x, k):
    if len(x) < k:
        return x
    p = np.pad(x, k // 2, mode='edge')
    return np.median(np.lib.stride_tricks.sliding_window_view(p, k), axis=1)[:len(x)]


def classify_audio(F):
    """10ms 칸마다 0=조용 1=현장음 2=사람 소리(말·웃음) 3=큰 현장음.
    사람 소리 = 바닥 소음보다 10dB 위 + 말 대역 비율 0.55↑ + 영교차 0.02~0.30 + (유성 0.35↑ 또는 웃음처럼 평탄도 낮은 대역 소리)."""
    if not len(F):
        return np.zeros(0, np.int8), -90.0
    db, br, zcr, voi, flat = F.T
    floor = float(np.percentile(db, 10))
    act = db > max(floor + 10, -50)
    human = act & (br > 0.55) & (zcr > 0.02) & (zcr < 0.30) & ((voi > 0.35) | (flat < 0.08))
    loud = act & (db > -18) & ~human
    lab = np.where(act, 1, 0).astype(np.int8)
    lab[human] = 2
    lab[loud] = 3
    # 0.3초 중앙값으로 다듬고, 말 사이 0.4초 쉼은 말로 메움(문장 단위)
    lab = _median(lab.astype(np.float32), 31).round().astype(np.int8)
    runs = _runs(lab, 2, 1)
    for (s0, e0), (s1, e1) in zip(runs[:-1], runs[1:]):
        if s1 - e0 <= 40 and not (lab[int(e0):int(s1)] == 3).any():   # 앞뒤 모두 사람 소리인 0.4초 이하 틈
            lab[int(e0):int(s1)] = 2
    return lab, floor


def _runs(lab, val, step):
    out, s = [], None
    for i, v in enumerate(np.r_[lab, -1]):
        if v == val and s is None:
            s = i
        elif v != val and s is not None:
            out.append([round(s * step, 2), round(i * step, 2)]); s = None
    return out


# ---------------- 구간 후보 ----------------
def candidates(blocks, dur, faces, n_max=6, lmin=2.0, lmax=8.0):
    """0.5초 칸 요약으로 2~8초 후보. 점수 = 적당한 움직임 + 얼굴 + 사람 소리 − 흔들림 − 흐림 − 장면 바뀜 걸침."""
    nb = len(blocks['motion'])
    if nb == 0 or dur < lmin:
        return []
    mot = np.array(blocks['motion']); shk = np.array(blocks['shake']); shp = np.array(blocks['sharp'])
    hum = np.array(blocks['human']); cut = np.array(blocks['cut'])
    fac = np.zeros(nb) if faces is None else np.interp(np.arange(nb) * BLOCK, np.arange(len(faces)), faces) if len(faces) else np.zeros(nb)
    # 움직임은 0.01~0.08이 보기 좋음(가짜·실제 모두 프레임차 평균 기준). 산 모양 점수
    m_sc = np.exp(-0.5 * (np.log((mot + 1e-4) / 0.035) / 0.9) ** 2)
    s_sc = np.clip(1 - shk / 0.04, 0, 1)
    sh_n = shp / (np.percentile(shp, 90) + 1e-6)
    per = 0.35 * m_sc + 0.2 * s_sc + 0.15 * np.clip(sh_n, 0, 1) + 0.15 * np.clip(fac, 0, 2) / 2 + 0.25 * hum
    out = []
    used = np.zeros(nb, bool)
    for L in sorted({int(lmax / BLOCK), int(5 / BLOCK), int(3 / BLOCK), int(lmin / BLOCK)}, reverse=True):
        if L > nb:
            continue
        for s in range(0, nb - L + 1):
            e = s + L
            sc = per[s:e].mean() - 0.3 * cut[s + 1:e].sum()
            # 사람 소리 문장을 자르지 않게 — 시작/끝 칸이 말 한가운데면 감점
            if s > 0 and hum[s] > .5 and hum[s - 1] > .5:
                sc -= 0.15
            if e < nb and hum[e - 1] > .5 and hum[e] > .5:
                sc -= 0.15
            sc += 0.02 * (L * BLOCK)  # 조금 긴 구간을 조금 더
            out.append((sc, s, e))
    out.sort(reverse=True)
    picked = []
    for sc, s, e in out:
        if used[s:e].any():
            continue
        used[max(0, s - 1):e + 1] = True
        h = float(hum[s:e].mean())
        picked.append({'start': round(s * BLOCK, 2), 'end': round(min(e * BLOCK, dur), 2), 'score': round(float(sc), 3),
                       'motion': round(float(mot[s:e].mean()), 4), 'shake': round(float(shk[s:e].mean()), 4),
                       'faces': round(float(fac[s:e].mean()), 2), 'human_ratio': round(h, 2),
                       'loud_ratio': round(float(np.array(blocks['loud'])[s:e].mean()), 2),
                       'sound': ('voice' if h >= 0.35 else 'loud' if np.mean(blocks['loud'][s:e]) > .3
                                 else 'quiet' if np.mean(blocks['quiet'][s:e]) > .7 else 'ambient')})
        if len(picked) >= n_max:
            break
    return sorted(picked, key=lambda c: c['start'])


def analyze(path, yunet=None, n_max=None):
    info = probe(path)
    dur = info['duration']
    V = video_features(path, info)
    faces = _faces_stream(path, info, yunet)
    nb = max(1, int(np.ceil(dur / BLOCK)))
    per_b = int(VF_FPS * BLOCK)
    mot = np.zeros(nb); shk = np.zeros(nb); shp = np.zeros(nb); cut = np.zeros(nb)
    if len(V):
        d = V[:, 0]
        thr = max(0.12, float(np.median(d) * 6))
        for b in range(nb):
            seg = V[b * per_b:(b + 1) * per_b]
            if len(seg):
                mot[b], shk[b], shp[b] = seg[:, 0].mean(), seg[:, 1].mean(), seg[:, 2].mean()
                cut[b] = float((seg[:, 0] > thr).any())
    if info['has_audio']:
        F = audio_features(_audio(path))
        lab, floor = classify_audio(F)
    else:
        lab, floor = np.zeros(0, np.int8), -90.0
    per_a = int(BLOCK * 100)
    hum = np.zeros(nb); loud = np.zeros(nb); quiet = np.ones(nb)
    for b in range(nb):
        s = lab[b * per_a:(b + 1) * per_a]
        if len(s):
            hum[b] = np.mean(s == 2); loud[b] = np.mean(s == 3); quiet[b] = np.mean(s == 0)
    blocks = {'motion': mot.round(4).tolist(), 'shake': shk.round(4).tolist(), 'sharp': shp.round(1).tolist(),
              'cut': cut.tolist(), 'human': hum.round(2).tolist(), 'loud': loud.round(2).tolist(), 'quiet': quiet.round(2).tolist()}
    if n_max is None:
        n_max = int(np.clip(dur / 6, 1, 10))
    cand = candidates(blocks, dur, faces, n_max=n_max)
    return {
        'path': str(path), **info,
        'motion_mean': round(float(mot.mean()), 4), 'shake_mean': round(float(shk.mean()), 4),
        'faces_max': (max(faces) if faces else 0) if faces is not None else None,
        'sound': {'human_ratio': round(float(np.mean(lab == 2)) if len(lab) else 0.0, 3),
                  'loud_ratio': round(float(np.mean(lab == 3)) if len(lab) else 0.0, 3),
                  'quiet_ratio': round(float(np.mean(lab == 0)) if len(lab) else 1.0, 3),
                  'noise_floor_db': round(floor, 1),
                  'human': _runs(lab, 2, 0.01), 'loud': _runs(lab, 3, 0.01)},
        'block_s': BLOCK, 'blocks': blocks,
        'segments': cand,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('path'); ap.add_argument('--yunet'); ap.add_argument('--full', action='store_true', help='blocks까지 출력')
    a = ap.parse_args(argv)
    r = analyze(a.path, a.yunet)
    if not a.full:
        r.pop('blocks')
    json.dump(r, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
