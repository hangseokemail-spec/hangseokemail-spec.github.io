#!/usr/bin/env python3
"""영상 보기 — 영상에서 장면을 뽑아 클로드가 Read로 볼 수 있게 만든다.

    python3 watch.py 영상.mp4                      # 장면이 바뀌는 곳 위주로 최대 24장 + 모아보기판
    python3 watch.py 영상.mp4 --start 0 --end 3    # 첫 3초만 (시선 끌기 분석)
    python3 watch.py 영상.mp4 --fps 4 --start 10 --end 15   # 구간을 촘촘히 (자막·전환 타이밍)
    python3 watch.py 영상.mp4 --width 1024         # 작은 글자를 읽어야 할 때
    python3 watch.py https://… (주소)              # yt-dlp가 있는 곳(서버)에서만

결과: <out>/frames/f_<초>.jpg, <out>/sheet_N.jpg(3×3 모아보기, 장 수를 아낌), <out>/index.json
- 먼저 sheet를 Read로 보고, 자세히 볼 장면만 frames에서 연다.
- 자막 트랙이 영상 안에 있으면 <out>/subs.srt 로 함께 뽑는다(음성 받아쓰기는 하지 않음 — 키를 쓰지 않는다).
외부 코드를 받아 실행하지 않는다. 필요한 것: ffmpeg·ffprobe(영상 안), yt-dlp(주소일 때만), Pillow(모아보기판).
"""
import argparse, json, os, shutil, subprocess, sys, tempfile


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def ts(s):
    """'1:05' '65' '1:02:03' → 초"""
    if s is None:
        return None
    parts = [float(p) for p in str(s).split(':')]
    v = 0.0
    for p in parts:
        v = v * 60 + p
    return v


def probe(path):
    r = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_type,width,height,r_frame_rate',
             '-of', 'json', path])
    if r.returncode:
        sys.exit(f'영상을 못 읽음: {r.stderr.strip()[:200]}')
    j = json.loads(r.stdout)
    v = next((s for s in j.get('streams', []) if s.get('codec_type') == 'video'), {})
    subs = any(s.get('codec_type') == 'subtitle' for s in j.get('streams', []))
    return float(j['format'].get('duration', 0) or 0), v.get('width'), v.get('height'), subs


def fetch(url, work):
    if not shutil.which('yt-dlp'):
        sys.exit('주소 영상은 yt-dlp가 있는 곳(서버)에서만 됩니다. 파일로 받아 경로를 주세요.')
    out = os.path.join(work, 'src.%(ext)s')
    r = run(['yt-dlp', '-f', 'mp4/bestvideo[height<=720]+bestaudio/best[height<=720]', '--merge-output-format', 'mp4',
             '--write-subs', '--write-auto-subs', '--sub-langs', 'ko,en', '--convert-subs', 'srt', '-o', out, url])
    if r.returncode:
        sys.exit(f'받기 실패: {r.stderr.strip()[-300:]}')
    vids = [f for f in os.listdir(work) if f.startswith('src.') and f.endswith('.mp4')]
    return os.path.join(work, vids[0])


def frame_at(path, t, width, dst):
    run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', path, '-frames:v', '1',
         '-vf', f'scale={width}:-2', '-q:v', '3', dst])
    return os.path.exists(dst)


def scene_times(path, start, end, thresh):
    """장면이 바뀐 시각(ffmpeg scene 점수)"""
    cmd = ['ffmpeg', '-v', 'info', '-ss', f'{start:.3f}', '-to', f'{end:.3f}', '-i', path,
           '-vf', f"scale=320:-2,select='gt(scene,{thresh})',showinfo", '-an', '-f', 'null', '-']
    r = run(cmd)
    out = []
    for line in r.stderr.splitlines():
        if 'pts_time:' in line:
            try:
                out.append(start + float(line.split('pts_time:')[1].split()[0]))
            except ValueError:
                pass
    return out


def pick_times(path, start, end, n, fps, thresh):
    span = max(end - start, 0.1)
    if fps:
        k = max(1, int(span * fps))
        return [start + i / fps for i in range(k)]
    cuts = scene_times(path, start, end, thresh)
    base = [start + span * (i + 0.5) / max(n // 2, 1) for i in range(max(n // 2, 1))]  # 고르게 절반
    times = sorted(set(round(t, 2) for t in [start + 0.05] + cuts + base))
    if len(times) > n:  # 너무 많으면 고르게 솎음
        step = len(times) / n
        times = [times[int(i * step)] for i in range(n)]
    return times


def sheets(files, out, cols=3):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return []
    made = []
    per = cols * cols
    for si in range(0, len(files), per):
        group = files[si:si + per]
        ims = [Image.open(f).convert('RGB') for f, _ in group]
        w, h = ims[0].size
        rows = (len(ims) + cols - 1) // cols
        board = Image.new('RGB', (w * cols, (h + 22) * rows), 'white')
        d = ImageDraw.Draw(board)
        for i, (im, (_, t)) in enumerate(zip(ims, group)):
            x, y = (i % cols) * w, (i // cols) * (h + 22)
            board.paste(im.resize((w, h)), (x, y + 22))
            d.text((x + 6, y + 4), f'{int(t // 60)}:{t % 60:05.2f}', fill='black')
        dst = os.path.join(out, f'sheet_{si // per + 1}.jpg')
        board.save(dst, quality=85)
        made.append(dst)
    return made


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('--start')
    ap.add_argument('--end')
    ap.add_argument('--n', type=int, default=24, help='최대 장 수(장면 모드)')
    ap.add_argument('--fps', type=float, help='구간을 초당 N장으로 촘촘히')
    ap.add_argument('--width', type=int, default=512)
    ap.add_argument('--scene', type=float, default=0.3, help='장면 바뀜 문턱(낮을수록 많이)')
    ap.add_argument('--out', default='/tmp/watch')
    a = ap.parse_args()

    os.makedirs(a.out, exist_ok=True)
    work = tempfile.mkdtemp(prefix='watch_')
    src = fetch(a.src, work) if a.src.startswith(('http://', 'https://')) else a.src
    dur, w, h, has_subs = probe(src)
    start = ts(a.start) or 0.0
    end = min(ts(a.end) or dur, dur) if dur else (ts(a.end) or 0)
    if a.fps and (end - start) * a.fps > 120:
        sys.exit(f'{(end - start) * a.fps:.0f}장은 너무 많음 — 구간을 줄이거나 fps를 낮추세요(최대 120장).')

    fdir = os.path.join(a.out, 'frames')
    shutil.rmtree(fdir, ignore_errors=True)
    os.makedirs(fdir)
    got = []
    for t in pick_times(src, start, end, a.n, a.fps, a.scene):
        dst = os.path.join(fdir, f'f_{t:08.2f}.jpg')
        if frame_at(src, t, a.width, dst):
            got.append((dst, t))

    subs = None
    srt = [f for f in os.listdir(work) if f.endswith('.srt')]
    if srt:
        subs = os.path.join(a.out, 'subs.srt'); shutil.copy(os.path.join(work, srt[0]), subs)
    elif has_subs:
        subs = os.path.join(a.out, 'subs.srt')
        if run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-map', '0:s:0', subs]).returncode:
            subs = None

    made = sheets(got, a.out)
    info = {'src': a.src, 'duration': round(dur, 2), 'size': [w, h], 'range': [round(start, 2), round(end, 2)],
            'frames': [{'t': round(t, 2), 'file': f} for f, t in got], 'sheets': made, 'subs': subs}
    with open(os.path.join(a.out, 'index.json'), 'w') as fp:
        json.dump(info, fp, ensure_ascii=False, indent=1)
    shutil.rmtree(work, ignore_errors=True)
    print(f'길이 {dur:.1f}초 · {w}×{h} · 구간 {start:.1f}~{end:.1f}초 · 장면 {len(got)}장 · 모아보기 {len(made)}장'
          + (f' · 자막 {subs}' if subs else ''))
    for m in made:
        print('모아보기:', m)
    print('목록:', os.path.join(a.out, 'index.json'))


if __name__ == '__main__':
    main()
