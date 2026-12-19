"""common.py — ffmpeg/ffprobe 부르기, 글꼴 찾기, JSON 읽고 쓰기. 표준 라이브러리만."""
import json, os, shutil, subprocess, functools

W, H, FPS = 1920, 1080, 30
ENC = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p',
       '-r', str(FPS), '-g', str(FPS * 2), '-bf', '2', '-threads', '2', '-video_track_timescale', '15360']

FONT_CANDIDATES = [
    # 서버(Ubuntu 24.04): sudo apt install fonts-noto-cjk fonts-noto-cjk-extra
    '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/truetype/noto/NotoSansKR-Bold.ttf',
    '/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf',
    '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',   # 시험 상자에만 있던 대체 글꼴
]


def run(cmd, **kw):
    """ffmpeg 실패 시 마지막 줄들을 붙여 예외."""
    p = subprocess.run(cmd, capture_output=True, **kw)
    if p.returncode != 0:
        tail = (p.stderr or b'').decode('utf8', 'replace').strip().splitlines()[-6:]
        raise RuntimeError('명령 실패: ' + ' '.join(map(str, cmd[:6])) + ' …\n' + '\n'.join(tail))
    return p


def ffmpeg(*args, **kw):
    return run(['ffmpeg', '-hide_banner', '-nostdin', '-y', '-v', 'error', *map(str, args)], **kw)


@functools.lru_cache(None)
def has_filter(name):
    out = subprocess.run(['ffmpeg', '-hide_banner', '-filters'], capture_output=True, text=True).stdout
    return any(line.split()[1:2] == [name] for line in out.splitlines() if len(line.split()) > 1)


def font_path(prefer=None):
    for p in ([prefer] if prefer else []) + FONT_CANDIDATES:
        if p and os.path.exists(p):
            return p
    fc = shutil.which('fc-match')
    if fc:
        p = subprocess.run([fc, '-f', '%{file}', ':lang=ko'], capture_output=True, text=True).stdout.strip()
        if p and os.path.exists(p):
            return p
    raise FileNotFoundError('한국어 글꼴 없음 — fonts-noto-cjk를 설치하세요')


def probe(path):
    """길이·크기·회전·fps·HDR·소리 유무. 회전은 화면에 보이는 방향 기준으로 w/h를 바꿔 준다."""
    p = run(['ffprobe', '-v', 'error', '-print_format', 'json', '-show_streams', '-show_format', str(path)])
    j = json.loads(p.stdout)
    v = next((s for s in j['streams'] if s['codec_type'] == 'video'), None)
    a = next((s for s in j['streams'] if s['codec_type'] == 'audio'), None)
    if v is None:
        raise ValueError(f'영상 줄 없음: {path}')
    rot = 0
    for sd in v.get('side_data_list', []) or []:
        if 'rotation' in sd:
            rot = int(round(float(sd['rotation'])))
    if 'rotate' in (v.get('tags') or {}):
        rot = -int(v['tags']['rotate'])
    rot %= 360
    w, h = int(v['width']), int(v['height'])
    if rot in (90, 270):
        w, h = h, w
    num, den = (v.get('avg_frame_rate') or '30/1').split('/')
    fps = float(num) / float(den) if float(den) else 30.0
    trc = v.get('color_transfer', '') or ''
    dur = float(j['format'].get('duration') or v.get('duration') or 0)
    return {'duration': round(dur, 3), 'width': w, 'height': h, 'rotation': rot, 'portrait': h > w,
            'fps': round(fps, 3), 'codec': v.get('codec_name'), 'transfer': trc,
            'hdr': trc in ('smpte2084', 'arib-std-b67'), 'pix_fmt': v.get('pix_fmt'),
            'has_audio': a is not None}


def load_json(path, default=None):
    if path and os.path.exists(path):
        with open(path, encoding='utf8') as f:
            return json.load(f)
    return default


def save_json(obj, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def peak_rss_mb():
    import resource
    self_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    child_kb = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return round(self_kb / 1024, 1), round(child_kb / 1024, 1)
