"""beats.py — 음악에서 템포·박·마디 첫 박·큰 구간 경계를 뽑고, 사진 장면을 박자에 맞춰 자른다.
numpy + ffmpeg만 쓴다(librosa 없어도 됨). 2026-12-18 계정 B, 가족 앨범 영상 부품.

  python3 beats.py song.mp3 > beats.json
  from beats import analyze, cut_plan
"""
import json, subprocess, sys
import numpy as np

SR, NFFT, HOP = 22050, 1024, 256
FPS = SR / HOP  # 약 86.13 onset 프레임/초


def load(path, sr=SR):
    """ffmpeg로 22050Hz 모노 float32 디코드."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def _stft_mag(y):
    n = 1 + max(0, (len(y) - NFFT) // HOP)
    idx = np.arange(NFFT)[None, :] + HOP * np.arange(n)[:, None]
    fr = y[idx] * np.hanning(NFFT)[None, :].astype(np.float32)
    return np.abs(np.fft.rfft(fr, axis=1)).astype(np.float32)  # (프레임, 주파수)


def onset_env(mag):
    """로그 스펙트럼 차이(올라간 쪽만) — 박을 찾는 바탕."""
    S = np.log1p(100 * mag)
    d = np.maximum(0, np.diff(S, axis=0)).mean(axis=1)
    d = np.concatenate([[0], d])
    k = np.ones(int(FPS * 1.0)) / int(FPS * 1.0)          # 1초 평균을 빼서 큰 소리 구간 치우침 제거
    d = np.maximum(0, d - np.convolve(d, k, 'same'))
    return d / (d.std() + 1e-9)


def _tempo_period(env, lo=60, hi=190, prior=120):
    """자기상관 + 120BPM 근처를 조금 더 믿는 로그정규 가중 → 박 간격(프레임)."""
    e = env - env.mean()
    n = len(e)
    if n < 8:
        return FPS / 2
    ac = np.fft.irfft(np.abs(np.fft.rfft(e, 2 * n)) ** 2)[:n]
    lags = np.arange(int(FPS * 60 / hi), int(FPS * 60 / lo) + 1)
    lags = lags[lags < n]
    bpm = 60 * FPS / lags
    w = np.exp(-0.5 * (np.log2(bpm / prior) / 0.9) ** 2)
    sc = ac[lags] * w
    # 두 배 간격 자리의 힘도 더해 반 박/두 배 박 실수를 줄인다
    sc2 = sc + 0.5 * np.interp(lags * 2, np.arange(n), ac) * w
    L = lags[int(np.argmax(sc2))]
    i = int(np.argmax(sc2))  # 포물선 보간으로 소수 간격
    if 0 < i < len(sc2) - 1:
        a, b, c = sc2[i - 1], sc2[i], sc2[i + 1]
        den = a - 2 * b + c
        if den:
            L = L + 0.5 * (a - c) / den
    return float(L)


def _local_periods(env, win_s=8.0, hop_s=2.0):
    """창마다 박 간격 → 템포가 바뀌는 곡도 따라가게."""
    W, H = int(win_s * FPS), int(hop_s * FPS)
    g = _tempo_period(env)
    if len(env) <= W:
        return np.full(len(env), g), g
    cs, ps = [], []
    for s in range(0, len(env) - W + 1, H):
        p = _tempo_period(env[s:s + W], prior=60 * FPS / g)
        # 전체 템포의 두 배/반 박으로 튀면 전체 쪽으로 접는다
        for f in (0.5, 2.0):
            if abs(p * f - g) < abs(p - g) * 0.6:
                p = p * f
        cs.append(s + W / 2); ps.append(p)
    ps = np.array(ps)
    ps = np.convolve(np.pad(ps, 1, mode='edge'), [0.25, 0.5, 0.25], 'valid')  # 살짝 다듬기
    per = np.interp(np.arange(len(env)), cs, ps)
    return per, g


def track_beats(env, per, tight=100.0):
    """Ellis(2007) 동적 계획 박 추적 — 박 간격이 시간에 따라 바뀌어도 됨."""
    n = len(env)
    score = env.astype(np.float64).copy()
    back = -np.ones(n, int)
    for t in range(n):
        p = per[t]
        lo, hi = int(t - 2 * p), int(t - p / 2)
        if hi <= 0:
            continue
        lo = max(lo, 0)
        prev = np.arange(lo, hi)
        pen = -tight * np.log((t - prev) / p) ** 2
        c = score[prev] + pen
        j = int(np.argmax(c))
        if c[j] > 0:
            score[t] += c[j]
            back[t] = prev[j]
    # 끝 근처 가장 센 곳부터 거꾸로
    tail = int(max(0, n - 2 * per[-1]))
    t = tail + int(np.argmax(score[tail:]))
    out = [t]
    while back[t] >= 0:
        t = back[t]; out.append(t)
    b = np.array(out[::-1], float)
    # 앞쪽 빈 곳은 첫 박 간격으로 채움
    while len(b) > 1 and b[0] - per[int(b[0])] > per[int(b[0])] * 0.5:
        b = np.concatenate([[b[0] - per[int(b[0])]], b])
    return b / FPS


def downbeats(beats, mag, meter=4):
    """마디 첫 박: 낮은 소리(킥·베이스) 힘이 가장 센 위상."""
    if len(beats) < meter:
        return beats[:1]
    low = mag[:, : int(200 / (SR / NFFT))].sum(axis=1)
    lowo = np.maximum(0, np.diff(np.log1p(low), prepend=0))
    allo = np.maximum(0, np.diff(np.log1p(mag.sum(axis=1)), prepend=0))
    st = []
    for b in beats:
        i = int(b * FPS)
        st.append(lowo[max(0, i - 2):i + 3].max() + 0.5 * allo[max(0, i - 2):i + 3].max() if i < len(lowo) else 0)
    st = np.array(st)
    ph = int(np.argmax([st[k::meter].mean() for k in range(meter)]))
    return beats[ph::meter]


def sections(bars, y, min_gap=4):
    """마디마다 소리 크기 → 크게 바뀌는 마디를 구간 경계로, 가장 센 8마디를 절정으로."""
    if len(bars) < 3:
        return [], None
    r = []
    for a, b in zip(bars[:-1], bars[1:]):
        seg = y[int(a * SR):int(b * SR)]
        r.append(np.sqrt(np.mean(seg ** 2)) if len(seg) else 0)
    r = 20 * np.log10(np.array(r) + 1e-6)
    rp = np.pad(r, 2, mode='edge')
    nov = np.array([abs(rp[i + 2:i + 4].mean() - rp[i:i + 2].mean()) for i in range(len(r))])   # 이 마디부터 두 마디 − 앞 두 마디
    cut, last = [], -min_gap
    thr = max(3.0, nov.mean() + nov.std())
    for i in np.argsort(-nov):
        if nov[i] < thr:
            break
        if all(abs(i - c) >= min_gap for c in cut):
            cut.append(int(i))
    cut = sorted(c for c in cut if 0 < c < len(bars) - 1)
    k = min(8, len(r))
    m = np.convolve(r, np.ones(k) / k, 'valid')
    i = int(np.argmax(m))
    return [float(bars[c]) for c in cut], [float(bars[i]), float(bars[min(i + k, len(bars) - 1)])]


def analyze(path):
    y = load(path)
    mag = _stft_mag(y)
    env = onset_env(mag)
    per, g = _local_periods(env)
    beats = track_beats(env, per)
    bars = downbeats(beats, mag)
    sec, climax = sections(bars, y)
    ibi = np.diff(beats)
    return {'duration': len(y) / SR, 'tempo': round(60 / float(np.median(ibi)), 2) if len(ibi) else None,
            'tempo_curve': [[round(float(t), 2), round(float(60 * FPS / p), 1)] for t, p in zip(np.arange(0, len(per), int(FPS * 2)) / FPS, per[::int(FPS * 2)])],
            'beats': [round(float(b), 3) for b in beats], 'downbeats': [round(float(b), 3) for b in bars],
            'sections': [round(s, 3) for s in sec], 'climax': [round(c, 3) for c in climax] if climax else None}


def _extend(bj, until):
    """곡이 영상보다 짧으면 -stream_loop처럼 이어 붙인 박 목록."""
    D = bj['duration']
    out = {k: [] for k in ('beats', 'downbeats', 'sections')}
    climax = []
    k = 0
    while k * D < until + D:
        for key in out:
            out[key] += [t + k * D for t in bj[key]]
        if bj.get('climax'):
            climax.append([bj['climax'][0] + k * D, bj['climax'][1] + k * D])
        out['downbeats'] += [k * D] if k else []   # 곡이 다시 시작하는 자리도 경계
        k += 1
    for key in out:
        out[key] = sorted(set(round(t, 3) for t in out[key]))
    return out, climax


def cut_plan(beats_json, n_shots, base=3.6, minlen=2.6, maxlen=5.2, intro=3.2, outro=6.5, bar_bonus=0.35, section_bonus=0.25):
    """장면 n개의 [{'start','dur','special'}] — 장면 바뀜이 마디 첫 박(없으면 박)에 떨어지게.
    intro: 첫 장면 길이 기준, outro: 끝 장면 길이(박에 맞추지 않음 — 음악이 afade로 끝나므로).
    bar_bonus: 마디 첫 박을 얼마나 더 좋아할지(0이면 base에 가장 가까운 박, 0.35면 base±35% 안의 마디 첫 박을 고름).
    'special': 곡 절정 구간 시작에 가장 가까운 장면 하나 True(특별한 사진을 놓을 칸)."""
    bj = beats_json if isinstance(beats_json, dict) else json.load(open(beats_json))
    if n_shots <= 0:
        return []
    rough = intro + base * max(0, n_shots - 2) + (outro if n_shots > 1 else 0)
    ext, climax = _extend(bj, rough * 1.5 + 30)
    beats, bars, secs = np.array(ext['beats']), set(ext['downbeats']), set(ext['sections'])
    if len(beats) < 2:   # 박이 없으면 고르게
        lens = [intro] + [base] * max(0, n_shots - 2) + ([outro] if n_shots > 1 else [])
        st = np.concatenate([[0], np.cumsum(lens)[:-1]])
        return [{'start': round(float(s), 3), 'dur': round(float(d), 3), 'special': False} for s, d in zip(st, lens)]

    def pick(t0, ideal, lo, hi):
        c = beats[(beats >= t0 + lo) & (beats <= t0 + hi)]
        if not len(c):
            return t0 + ideal
        sc = np.abs(c - (t0 + ideal)) / max(ideal, 1e-6)
        sc -= np.array([bar_bonus if round(x, 3) in bars else 0 for x in c])
        sc -= np.array([section_bonus if round(x, 3) in secs else 0 for x in c])
        return float(c[int(np.argmin(sc))])

    out, t = [], 0.0
    for i in range(n_shots):
        if i == n_shots - 1 and n_shots > 1:
            out.append([t, outro]); break
        ideal = intro if i == 0 else base
        lo, hi = (min(minlen, intro), max(maxlen, intro + 1.5)) if i == 0 else (minlen, maxlen)
        e = pick(t, ideal, lo, hi)
        out.append([t, e - t]); t = e
    special = None
    if climax:
        cs = [c[0] for c in climax if c[0] < t + (out[-1][1] if out else 0)]
        if cs and len(out) > 2:
            special = int(np.argmin([abs(s - cs[0]) for s, _ in out[1:-1]])) + 1
    return [{'start': round(s, 3), 'dur': round(d, 3), 'special': i == special} for i, (s, d) in enumerate(out)]


if __name__ == '__main__':
    print(json.dumps(analyze(sys.argv[1]), ensure_ascii=False))
