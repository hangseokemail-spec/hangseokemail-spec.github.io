"""합성 음으로 beats.py 시험: 120·90 BPM 클릭, 90→128 템포 바뀜, 조용-셈-조용 곡. 정답과 ±70ms로 비교."""
import json, os, subprocess, sys, tempfile
import numpy as np
from beats import SR, analyze, cut_plan

rng = np.random.default_rng(7)

def tone(f, dur, decay):
    t = np.arange(int(dur * SR)) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t / decay)

def kick():
    k = tone(55, .25, .07); k[:int(.05 * SR)] += 0.5 * tone(110, .05, .02); return k
def hat(): n = int(.04 * SR); return rng.standard_normal(n) * np.exp(-np.arange(n) / (.008 * SR)) * .3
def snare(): n = int(.15 * SR); return rng.standard_normal(n) * np.exp(-np.arange(n) / (.04 * SR)) * .6

def render(beat_times, dur, loud=lambda t: 1.0, meter=4):
    y = np.zeros(int((dur + 1) * SR))
    def put(s, t, g):
        i = int(t * SR); y[i:i + len(s)] += g * s[:len(y) - i]
    for k, t in enumerate(beat_times):
        L = loud(t)
        put(hat(), t, 1.0)
        if L > .5:
            if k % meter == 0: put(kick(), t, 1.0 * L)
            elif k % meter == 2: put(snare(), t, .8 * L); put(kick(), t, .5 * L)
            else: put(snare(), t, .25 * L)
            put(tone(82.4 if (k // meter) % 2 else 98, .4, .3), t, .4 * L)   # 베이스
        elif k % meter == 0:
            put(kick(), t, .35)
    tt = np.arange(len(y)) / SR   # 화음 패드(소리 크기는 구간 따라)
    pad = sum(np.sin(2 * np.pi * f * tt) for f in (220, 277.2, 329.6)) * .03
    y += pad * np.array([loud(x) for x in tt[::SR]]).repeat(SR)[:len(y)]
    return (y / np.abs(y).max() * .8).astype(np.float32)[:int(dur * SR)]

def save(y, path):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-b:a', '160k', path], input=y.tobytes(), check=True)

def fmeas(est, ref, tol=.07):
    est, ref = np.array(est), np.array(ref)
    hit = sum(np.any(np.abs(est - r) <= tol) for r in ref)
    p = hit / max(1, len(est)); r = hit / max(1, len(ref))
    return 2 * p * r / max(1e-9, p + r)

def grid(bpm, t0, t1, start=0.0):
    return list(np.arange(start, t1, 60 / bpm)[np.arange(start, t1, 60 / bpm) >= t0])

cases = []
cases.append(('120BPM 클릭', grid(120, 0, 60, .5), 60, lambda t: 1.0, None))
cases.append(('90BPM 클릭', grid(90, 0, 60, .5), 60, lambda t: 1.0, None))
b1 = grid(90, 0, 30, .5); last = b1[-1]; b2 = list(np.arange(last + 60 / 128, 60, 60 / 128))
cases.append(('90→128BPM 바뀜', b1 + b2, 60, lambda t: 1.0, None))
cases.append(('100BPM 조용-셈-조용', grid(100, 0, 75, .6), 75, lambda t: 1.0 if 24 <= t < 52 else .3, (24, 52)))

rows = []
with tempfile.TemporaryDirectory() as d:
    for name, ref, dur, loud, sec in cases:
        p = os.path.join(d, 'x.mp3'); save(render(ref, dur, loud), p)
        bj = analyze(p)
        f = fmeas(bj['beats'], ref)
        refdb = ref[::4]
        fd = fmeas(bj['downbeats'], refdb, .1)
        secinfo = ''
        if sec:
            near = [min([abs(s - x) for x in bj['sections']] or [99]) for s in sec]
            secinfo = f"경계 {bj['sections']} (정답 {list(sec)}, 오차 {[round(x,2) for x in near]}초) · 절정 {bj['climax']}"
        plan = cut_plan(bj, 14)
        onbeat = np.mean([min(abs(np.array(ref) - (s['start'])) ) <= .07 for s in plan[1:]])
        onbar = np.mean([min(abs(np.array(refdb) - (s['start']))) <= .1 for s in plan[1:]])
        lens = [s['dur'] for s in plan]
        rows.append((name, bj['tempo'], round(f, 3), round(fd, 3), round(onbeat, 2), round(onbar, 2), f"{min(lens[1:-1]):.2f}~{max(lens[1:-1]):.2f}", next((i for i, s in enumerate(plan) if s['special']), '-'), secinfo))
        if name.startswith('100'):
            json.dump({'beats': bj, 'plan': plan}, open('sample_plan.json', 'w'), ensure_ascii=False, indent=1)

print('| 곡 | 찾은 템포 | 박 F(±70ms) | 마디 첫 박 F(±100ms) | 장면 바뀜이 박 위 | 마디 첫 박 위 | 가운데 장면 길이 | 특별 장면 | 구간 |')
print('|---|---|---|---|---|---|---|---|---|')
for r in rows:
    print('| ' + ' | '.join(str(x) for x in r) + ' |')
