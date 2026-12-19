"""music.py — 곡을 구간(도입·벌스·후렴·브리지·끝)으로 나누고, 영상 길이에 맞춰 마디 경계에서 다시 엮는다.

- 같은 곡을 다른 편에 써야 하면 music_log.json을 보고 **덜 쓴 구간에서 시작**한다.
- 곡이 영상보다 짧으면 구간을 마디 경계에서 재배열해 이어 붙인다(같은 구간 두 번 연속 금지, 이음매는 한 박 크로스페이드).
- 결과: 엮은 소리 wav + 엮은 시간축 위의 박·마디·구간 라벨(plan.py가 그대로 씀).
  python3 -m film2.music song.mp3 --need 150 --film F1 --log music_log.json --out arranged.wav > arr.json
"""
import argparse, hashlib, json, os, sys, time
import numpy as np

from . import beats as B
from .common import ffmpeg, load_json, save_json

SR = 48000


def song_id(path):
    h = hashlib.sha1()
    with open(path, 'rb') as f:
        h.update(f.read(1 << 20))
    return h.hexdigest()[:12]


def segment(path, bj=None):
    """곡 → 구간 목록 [{i, start, end, label, energy}] (마디 경계). beats.analyze 결과를 그대로 받아도 됨."""
    bj = bj or B.analyze(path)
    y = B.load(path)
    bars = np.array(bj['downbeats'])
    D = bj['duration']
    if len(bars) < 4:
        return bj, [{'i': 0, 'start': 0.0, 'end': D, 'label': 'verse', 'energy': 0.5, 'bars': 1}]
    cuts = [0.0] + [s for s in bj['sections'] if 0 < s < D - 1] + [D]
    cuts = sorted(set(round(c, 3) for c in cuts))
    # 너무 긴 구간(16마디 넘게)은 8마디씩 쪼갬 — 재배열 자유도
    bar_len = float(np.median(np.diff(bars)))
    out = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        inner = [x for x in bars if a + 0.1 < x < b - 0.1]
        nb = len(inner) + 1
        if nb > 16:
            step = 8
            pts = [a] + [inner[k] for k in range(step - 1, len(inner), step)]
            if b - pts[-1] < 4 * bar_len:
                pts = pts[:-1]
            pts += [b]
        else:
            pts = [a, b]
        for s, e in zip(pts[:-1], pts[1:]):
            seg = y[int(s * B.SR):int(e * B.SR)]
            rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
            nbar = int(round((e - s) / bar_len)) if bar_len else 1
            out.append({'start': round(float(s), 3), 'end': round(float(e), 3), 'rms': rms, 'bars': max(1, nbar)})
    r = np.array([o['rms'] for o in out])
    en = (r - r.min()) / (r.max() - r.min() + 1e-9)
    for i, o in enumerate(out):
        o['i'] = i
        o['energy'] = round(float(en[i]), 3)
        del o['rms']
    hi = np.quantile(en, 0.7) if len(en) > 2 else 1.0
    for i, o in enumerate(out):
        if i == 0 and o['energy'] < 0.5:
            o['label'] = 'intro'
        elif i == len(out) - 1 and o['energy'] < 0.6:
            o['label'] = 'outro'
        elif o['energy'] >= hi:
            o['label'] = 'chorus'
        elif 0 < i < len(out) - 1 and o['energy'] < 0.45 and any(p['label'] == 'chorus' for p in out[:i]):
            o['label'] = 'bridge'
        else:
            o['label'] = 'verse'
    return bj, out


def _starts(log, sid):
    cnt = {}
    for e in (log or {}).get('films', []):
        if e.get('song') == sid and e.get('sections_used'):
            i = e['sections_used'][0]
            cnt[i] = cnt.get(i, 0) + 1
    return cnt


def _usage(log, sid):
    cnt = {}
    for e in (log or {}).get('films', []):
        if e.get('song') == sid:
            for i in e.get('sections_used', []):
                cnt[i] = cnt.get(i, 0) + 1
    return cnt


def arrange(segs, need, used=None, intro_ok=True, seed=0, starts=None):
    """need초를 채우는 구간 순서. 규칙: 같은 구간 연속 금지, 덜 쓴 구간 먼저, 시작은 (도입이 안 쓰였으면) 도입,
    아니면 가장 덜 쓴 벌스/후렴, 마지막은 끝 구간이나 후렴(페이드)."""
    used = used or {}
    rng = np.random.default_rng(seed)
    if not segs:
        return []
    total_once = segs[-1]['end'] - segs[0]['start']
    first_film = not used
    if first_film and total_once >= need:
        # 처음 쓰는 곡이고 충분히 길면: 처음부터 순서대로(끝은 페이드)
        seq, t = [], 0.0
        for s in segs:
            seq.append(s['i']); t += s['end'] - s['start']
            if t >= need:
                break
        return seq
    # 시작 구간: 덜 쓴 것 중 도입 > 벌스 > 후렴 순
    pref = {'intro': 0, 'verse': 1, 'bridge': 2, 'chorus': 3, 'outro': 4}
    starts = starts or {}
    start = min([s for s in segs if s['label'] != 'outro'] or segs, key=lambda s: (starts.get(s['i'], 0), used.get(s['i'], 0), pref[s['label']] if intro_ok else -s['energy'], rng.random()))
    seq, t = [start['i']], start['end'] - start['start']
    cur = start['i']
    times = dict(used)
    times[cur] = times.get(cur, 0) + 1
    while t < need:
        # 바로 다음 구간이 있으면 자연스러움 점수 +, 덜 쓴 구간 +, 같은 구간 연속 금지, 같은 라벨 3연속 금지
        cands = []
        for s in segs:
            if s['i'] == cur or s['label'] in ('intro',):
                continue
            sc = -1.2 * times.get(s['i'], 0)
            if s['i'] == cur + 1:
                sc += 1.0
            if len(seq) >= 2 and segs[seq[-1]]['label'] == segs[seq[-2]]['label'] == s['label']:
                sc -= 5
            if s['label'] == 'outro' and need - t > (s['end'] - s['start']):
                sc -= 6     # 끝 구간은 끝에서만
            if need - t < (s['end'] - s['start']) and s['label'] in ('outro', 'chorus'):
                sc += 0.6   # 끝맺기 좋은 구간
            sc += 0.05 * rng.random()
            cands.append((sc, s['i']))
        if not cands:
            break
        _, cur = max(cands)
        seq.append(cur); times[cur] = times.get(cur, 0) + 1
        t += segs[cur]['end'] - segs[cur]['start']
    return seq


def render_arrangement(path, bj, segs, seq, need, out_wav, xfade_beats=1.0, fade_out=4.0):
    """구간들을 마디 경계에서 자르고 한 박 크로스페이드로 이어 붙여 need초 wav로. 엮은 시간축 박·마디도 돌려줌."""
    beat = 60.0 / (bj.get('tempo') or 120)
    xf = round(beat * xfade_beats, 3)
    pieces, tl, t = [], [], 0.0
    for k, i in enumerate(seq):
        s = segs[i]
        a, b = s['start'], s['end']
        # 이음매 겹침만큼 앞 조각 끝을 늘림(곡 끝을 넘지 않게)
        ext = xf if k < len(seq) - 1 else 0.0
        b2 = min(b + ext, bj['duration'])
        pieces.append((a, b2))
        tl.append({'section': i, 'label': s['label'], 'energy': s['energy'], 'src_start': a, 'src_end': b,
                   'out_start': round(t, 3), 'out_end': round(t + (b - a), 3)})
        t += b - a
    # 곡을 한 번 풀어(48k 스테레오 float32 — 3분 ≈ 70MB) numpy로 조각을 잇는다. ffmpeg 그래프에서 같은 입력을
    # 여러 번 atrim하면 순서가 뒤바뀐 조각에서 잘리는 일이 있어 이 방법으로 바꿈.
    raw = ffmpeg('-i', path, '-ac', '2', '-ar', SR, '-f', 'f32le', '-').stdout
    y = np.frombuffer(raw, np.float32).reshape(-1, 2)
    N = int(round(need * SR))
    out = np.zeros((N + SR, 2), np.float32)
    pos = 0
    for k, (a, b) in enumerate(pieces):
        seg = y[int(a * SR):int(b * SR)]
        if k > 0:
            prev_ext = pieces[k - 1][1] - segs[seq[k - 1]]['end']   # 앞 조각을 실제로 늘린 만큼만 겹침
            d = int(max(0.0, min(prev_ext, len(seg) / SR / 2)) * SR)
            if d > 0 and pos >= d:
                pos -= d
                ramp = np.linspace(0, 1, d, dtype=np.float32)[:, None]
                out[pos:pos + d] *= (1 - ramp)       # 앞 조각 꼬리 내림
                seg = seg.copy(); seg[:d] *= ramp    # 새 조각 머리 올림
        m = min(len(seg), len(out) - pos)
        if m <= 0:
            break
        out[pos:pos + m] += seg[:m]
        pos += m
        if pos >= N:
            break
    out = out[:N]
    fo = int(max(0.5, min(fade_out, need * 0.1)) * SR)
    out[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
    import wave
    with wave.open(out_wav, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(out, -1, 1) * 32767).astype('<i2').tobytes())
    del y, out
    # 엮은 시간축 박·마디
    ob, odb = [], []
    for seg in tl:
        sh = seg['out_start'] - seg['src_start']
        ob += [round(x + sh, 3) for x in bj['beats'] if seg['src_start'] - 1e-3 <= x < seg['src_end'] - 1e-3]
        odb += [round(x + sh, 3) for x in bj['downbeats'] if seg['src_start'] - 1e-3 <= x < seg['src_end'] - 1e-3]
        if not odb or abs(odb[-1] - seg['out_start']) > 0.05:
            odb.append(round(seg['out_start'], 3))
    ob = sorted(set(b for b in ob if b <= need)); odb = sorted(set(b for b in odb if b <= need))
    return {'timeline': tl, 'beats': ob, 'downbeats': odb, 'tempo': bj.get('tempo'), 'duration': round(need, 3),
            'sections_out': [{'start': s['out_start'], 'end': min(s['out_end'], need), 'label': s['label'], 'energy': s['energy']}
                             for s in tl if s['out_start'] < need]}


def prepare(song, need, film_id, log_path, out_wav, beats_json=None, allow_reuse=True, seed=0, commit=True):
    """곡 하나 → 엮은 소리 + 시간축. music_log에 남겨 다음 편이 피하게 한다."""
    sid = song_id(song)
    log = load_json(log_path, {'films': []})
    used = _usage({'films': [e for e in log['films'] if e.get('film') != film_id]}, sid)
    reused = any(e.get('song') == sid and e.get('film') != film_id for e in log['films'])
    if reused and not allow_reuse:
        raise ValueError(f'곡 재사용 금지: {os.path.basename(song)}는 이미 다른 편에 씀')
    bj = load_json(beats_json) if beats_json else None
    bj, segs = segment(song, bj)
    seq = arrange(segs, need, used, seed=seed, starts=_starts({'films': [e for e in log['films'] if e.get('film') != film_id]}, sid))
    arr = render_arrangement(song, bj, segs, seq, need, out_wav)
    arr.update({'song': os.path.basename(song), 'song_id': sid, 'reused_song': reused, 'sections_src': segs,
                'sequence': seq, 'start_section': seq[0] if seq else None})
    if commit:
        log['films'] = [e for e in log['films'] if e.get('film') != film_id] + [
            {'film': film_id, 'song': sid, 'song_name': os.path.basename(song), 'sections_used': seq,
             'start': segs[seq[0]]['start'] if seq else 0, 'at': time.strftime('%Y-%m-%dT%H:%M:%S')}]
        save_json(log, log_path)
    return arr


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('song'); ap.add_argument('--need', type=float, required=True); ap.add_argument('--film', required=True)
    ap.add_argument('--log', default='music_log.json'); ap.add_argument('--out', required=True); ap.add_argument('--beats')
    ap.add_argument('--no-reuse', action='store_true')
    a = ap.parse_args(argv)
    r = prepare(a.song, a.need, a.film, a.log, a.out, a.beats, allow_reuse=not a.no_reuse)
    json.dump(r, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
