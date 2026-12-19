"""run_adapter_demo.py — 가짜 앨범(가짜 zip·가짜 index.jsonl·quality.json·skip.json)으로 album_adapter 끝까지.
  python3 run_adapter_demo.py WORK_DIR RESULT_DIR
photo_mix 한 편(기쁨) · video_only 한 편(일상) · '오늘의 한 장' short-json · 밤 분석 시간 · 4K HEVC 분석 시간 · 1.1GB 영상 흘려 꺼내기 메모리.
모두 taskset -c 0,1(2vCPU 흉내). 메모리는 프로세스 나무 전체 RSS 합을 0.25초마다 재서 최대값.
가짜 자료만 쓴다(색 그림·동그라미 얼굴·합성 소리). 이름은 첫째·둘째뿐.
"""
import json, os, random, shutil, subprocess, sys, threading, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from film2 import fake
from film2.common import save_json, load_json, ffmpeg

work, res = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
os.makedirs(work, exist_ok=True); os.makedirs(res, exist_ok=True)
FK = os.path.join(work, 'fake')
ONLY = set(filter(None, os.environ.get('ONLY', '').split(',')))   # 예: ONLY=video_only_daily — 그 편만 다시(나머지 결과는 그대로)
summary = load_json(os.path.join(work, 'adapter_summary.json'), None) if ONLY else None
summary = summary or {'runs': {}}


def tree_rss(pid):
    """pid와 그 자손들의 RSS 합(MB)."""
    kids = {}
    for d in os.listdir('/proc'):
        if d.isdigit():
            try:
                st = open(f'/proc/{d}/stat').read().rsplit(')', 1)[1].split()
                kids.setdefault(int(st[1]), []).append(int(d))
            except Exception:
                pass
    tot, todo = 0, [pid]
    while todo:
        p = todo.pop()
        try:
            for line in open(f'/proc/{p}/status'):
                if line.startswith('VmRSS:'):
                    tot += int(line.split()[1])
        except Exception:
            pass
        todo += kids.get(p, [])
    return tot / 1024


def run(name, args):
    if ONLY and name not in ONLY:
        return None
    cmd = ['taskset', '-c', '0,1', sys.executable, '-m', 'film2.album_adapter'] + args
    t = time.time()
    p = subprocess.Popen(cmd, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    peak = [0.0]

    def watch():
        while p.poll() is None:
            peak[0] = max(peak[0], tree_rss(p.pid))
            time.sleep(0.25)
    th = threading.Thread(target=watch, daemon=True); th.start()
    out, err = p.communicate(); th.join()
    r = {'wall_s': round(time.time() - t, 1), 'peak_tree_rss_mb': round(peak[0], 1), 'rc': p.returncode}
    try:
        r['report'] = json.loads(out)
    except Exception:
        r['stdout_tail'] = out[-2000:]
    if p.returncode:
        r['stderr_tail'] = err[-3000:]
    summary['runs'][name] = r
    print(name, json.dumps({k: v for k, v in r.items() if k != 'report'}, ensure_ascii=False), flush=True)
    return r


# 1) 가짜 재료(1판 fake) + 영상 12개 더(video_only가 24장면을 채우게)
if not os.path.exists(os.path.join(FK, 'fake_items.json')):
    fake.make_all(FK)
d = load_json(os.path.join(FK, 'fake_items.json'))
items = d['items']
extra_p = os.path.join(FK, 'extra_items.json')
if not os.path.exists(extra_p):
    extra = []
    spec = [('voice', 1, 18), ('loud', 0, 14), ('quiet', 1, 10), ('voice', 0, 22), ('laugh', 1, 12), ('loud', 1, 16),
            ('voice', 1, 15), ('quiet', 0, 12), ('voice', 0, 20), ('loud', 0, 10), ('laugh', 0, 14), ('voice', 1, 26)]
    for i, (snd, por, dur) in enumerate(spec):
        w, h = (540, 960) if por else (960, 540)
        if snd == 'voice':
            a = fake.speech_like(dur, 200 + i) + fake.ambient(dur, 300 + i, 0.01)
        elif snd == 'laugh':
            a = fake.speech_like(dur, 200 + i, laugh=True) + fake.ambient(dur, 300 + i, 0.01)
        elif snd == 'loud':
            a = fake.ambient(dur, 300 + i, 0.03, loud=True)
        else:
            a = fake.ambient(dur, 300 + i, 0.003)
        pth = os.path.join(FK, 'videos', f'x{i:02d}.mp4')
        fake.fake_video(pth, w, h, 30, dur, a, 20 + i, label=f'가짜 영상 X{i + 1} ({snd})')
        extra.append({'id': f'x{i:02d}', 'kind': 'video', 'path': pth, 'who': random.Random(i).choice(['첫째', '둘째', '첫째·둘째']),
                      'portrait': bool(por), 'truth': snd})
    save_json(extra, extra_p)
extra = load_json(extra_p)

# 2) 가짜 앨범: zip 둘(테이크아웃 흉내) + index.jsonl + quality.json + skip.json
alb = os.path.join(work, 'album'); zdir = os.path.join(alb, 'drive'); os.makedirs(zdir, exist_ok=True)
rnd = random.Random(19)
HOME, BEACH = (35.871, 128.601), (35.158, 129.160)   # 가짜 좌표(아무 의미 없는 두 점)
recs, qual = [], {}
allv = [x for x in items if x['kind'] == 'video'] + extra
allp = [x for x in items if x['kind'] == 'photo']
zips = {'takeout-001.zip': [], 'takeout-002.zip': []}
for k, x in enumerate(allp + allv):
    year = 2019 + (k % 6)
    day = 1 + (k * 7) % 28
    hour = [8, 10, 13, 15, 17, 20][k % 6]
    ts = time.mktime(time.strptime(f'{year}-04-{day:02d} {hour:02d}:{(k * 13) % 60:02d}:00', '%Y-%m-%d %H:%M:%S'))
    zname = 'takeout-001.zip' if k % 2 == 0 else 'takeout-002.zip'
    ext = os.path.splitext(x['path'])[1]
    inner = f"Takeout/Google 포토/Photos from {year}/{x['id'].upper()}{ext}"
    zips[zname].append((x['path'], inner))
    where = HOME if k % 4 != 1 else BEACH
    who = {'첫째': ['첫째'], '둘째': ['둘째'], '첫째·둘째': ['첫째', '둘째'], '가족': ['첫째', '둘째', '어른']}[x['who']]
    if k in (5, 17, 33):
        who = []                     # 가족 얼굴 확인 안 됨 → 빠져야 함
    r = {'id': x['id'], 't': ts, 'who': who}
    if k % 7 != 6:
        r.update({'lat': round(where[0] + rnd.uniform(-.002, .002), 5), 'lng': round(where[1] + rnd.uniform(-.002, .002), 5)})
    if x['kind'] == 'photo':
        r.update({'z': zname, 'p': inner})
        qual[x['id']] = round(rnd.uniform(40, 95), 1) if k not in (8, 9) else 30.0   # 둘은 45 미만
    else:
        r.update({'video': True, 'dur': None, 'src': zname, 'path': inner})
    recs.append(r)
for zname, files in zips.items():
    zp = os.path.join(zdir, zname)
    if not os.path.exists(zp):
        with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
            for src, inner in files:
                zf.write(src, inner)
out_dir = os.path.join(alb, 'out'); os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, 'index.jsonl'), 'w', encoding='utf8') as f:
    for r in recs:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
save_json(qual, os.path.join(out_dir, 'quality.json'))
save_json(['p03', f"takeout-002.zip/{zips['takeout-002.zip'][2][1]}"], os.path.join(out_dir, 'film_skip.json'))
save_json({'skip': ['x05']}, os.path.join(out_dir, 'F2-joy.skip.json'))
song_a = d['songs'][0]['path']; song_b = d['songs'][1]['path']
common = ['--work', os.path.join(alb, 'film'), '--zips', zdir, '--index', os.path.join(out_dir, 'index.jsonl'),
          '--quality', os.path.join(out_dir, 'quality.json'), '--anchor', '2024-04-12']
www = os.path.join(alb, 'www', 'films', 'w')
log = os.path.join(alb, 'film', 'music_log.json')
if not ONLY:
    if os.path.exists(log):
        os.remove(log)
    shutil.rmtree(os.path.join(alb, 'film', 'analysis'), ignore_errors=True)

# 3) 밤 분석(캐시 채우기) — 영상 22개
run('analyze_night', common + ['--analyze-only'])
# 4) photo_mix 한 편(기쁨) · video_only 한 편(일상) · short-json(시간)
run('photo_mix_joy', common + ['--theme', '기쁨', '--mode', 'photo_mix', '--out', os.path.join(www, 'F2-joy.mp4'), '--music', song_b,
                               '--skip', os.path.join(out_dir, 'F2-joy.skip.json'), os.path.join(out_dir, 'film_skip.json'), '--seed', '7'])
run('video_only_daily', common + ['--theme', '일상', '--mode', 'video_only', '--out', os.path.join(www, 'F3-daily-video.mp4'), '--music', song_a,
                                  '--skip', os.path.join(out_dir, 'film_skip.json'), '--seed', '11'])
run('short_json_time', common + ['--theme', '시간', '--short-json', os.path.join(alb, 'www', 'films', 'today.json')])

# 5) 4K HEVC 60fps 10초(아이폰 흉내) 분석 시간 — 2코어
k4 = os.path.join(work, 'k4.mov')
if ONLY:
    pass
elif not os.path.exists(k4):
    ffmpeg('-f', 'lavfi', '-t', 10, '-i', 'testsrc2=size=2160x3840:rate=60', '-f', 'lavfi', '-t', 10, '-i', 'sine=f=220:sample_rate=48000',
           '-c:v', 'libx265', '-preset', 'ultrafast', '-x265-params', 'log-level=error', '-pix_fmt', 'yuv420p10le',
           '-color_trc', 'arib-std-b67', '-tag:v', 'hvc1', '-c:a', 'aac', k4)
if not ONLY:
  t = time.time()
  p = subprocess.run(['taskset', '-c', '0,1', sys.executable, '-m', 'film2.analyze', k4], cwd=HERE, capture_output=True, text=True)
  summary['k4_hevc_10s'] = {'analyze_s': round(time.time() - t, 1), 'rc': p.returncode, 'size_mb': round(os.path.getsize(k4) / 1e6, 1)}
  print('k4', summary['k4_hevc_10s'], flush=True)

# 6) 1.1GB 영상(가짜 바이트)을 zip에서 흘려 꺼낼 때 메모리
big = os.path.join(work, 'bigzip'); os.makedirs(big, exist_ok=True)
bz = os.path.join(big, 'big.zip')
if not ONLY and not os.path.exists(bz):
    with zipfile.ZipFile(bz, 'w', zipfile.ZIP_STORED) as zf, zf.open('Takeout/big.mov', 'w', force_zip64=True) as f:
        blk = os.urandom(8 * 1024 * 1024)
        for _ in range(140):          # 1.17GB
            f.write(blk)
code = ("import sys,time,resource;sys.path.insert(0,%r);from film2.album_adapter import extract;t=time.time();"
        "p=extract({'id':'big','kind':'video','zip':%r,'inner':'Takeout/big.mov'},%r);"
        "import os;print(round(time.time()-t,1),round(os.path.getsize(p)/1e9,2),round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1));os.remove(p)") % (HERE, bz, os.path.join(big, 'tmp'))
if not ONLY:
    p = subprocess.run(['taskset', '-c', '0,1', sys.executable, '-c', code], capture_output=True, text=True)
    s_, gb, mb = p.stdout.split()
    summary['stream_extract_1_17gb'] = {'seconds': float(s_), 'gb': float(gb), 'peak_rss_mb': float(mb)}
    print('big', summary['stream_extract_1_17gb'], flush=True)
    os.remove(bz)

save_json(summary, os.path.join(work, 'adapter_summary.json'))
# 결과 폴더로(영상 mp4는 크기 때문에 빼고 계획·장면 목록·보고·접촉 시트·소리 그래프)
for fid in ('F2-joy', 'F3-daily-video'):
    src = os.path.join(alb, 'film', fid)
    dst = os.path.join(res, fid); os.makedirs(dst, exist_ok=True)
    for f in ('plan.json', 'adapter_report.json', 'contact.png', 'sound.png'):
        if os.path.exists(os.path.join(src, f)):
            shutil.copy(os.path.join(src, f), dst)
    sj = os.path.join(www, fid + '.mp4.json')
    if os.path.exists(sj):
        shutil.copy(sj, dst)
for f in (os.path.join(alb, 'www', 'films', 'today.json'), log, os.path.join(work, 'adapter_summary.json'),
          os.path.join(alb, 'film', 'analysis', '_timing.jsonl')):
    if os.path.exists(f):
        shutil.copy(f, res)
