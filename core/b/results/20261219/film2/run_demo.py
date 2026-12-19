"""run_demo.py — 가짜 자료로 끝까지: 본편 2편(다른 곡·다른 테마) + 같은 곡 재사용 계획 + 짧은 판 + 재료 부족 편.
  taskset -c 0,1 python3 run_demo.py WORK_DIR RESULT_DIR     (2vCPU 흉내)
"""
import json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from film2 import fake, music, plan as P
from film2.film import make_film, ensure_analysis
from film2.short import make_short
from film2.common import save_json, load_json

work, res = sys.argv[1], sys.argv[2]
os.makedirs(work, exist_ok=True); os.makedirs(res, exist_ok=True)
t = time.time()
fj = os.path.join(work, 'fake', 'fake_items.json')
if not os.path.exists(fj):
    fake.make_all(os.path.join(work, 'fake'))
d = load_json(fj)
items, songs = d['items'], [s['path'] for s in d['songs']]
log = os.path.join(work, 'music_log.json')
if os.path.exists(log):
    os.remove(log)
cache = os.path.join(work, 'analysis')
ensure_analysis(items, cache)
summary = {'fake_s': round(time.time() - t, 1), 'runs': []}
only = set(sys.argv[3:])
for fid, anchor in (('F1', '2024-04-12T10:00:00'), ('F2', '2024-04-20T10:00:00')):
    if only and fid not in only:
        continue
    r = make_film([dict(x) for x in items], anchor, songs, os.path.join(work, fid), fid, log, cache_dir=cache)
    summary['runs'].append(r)
    print(fid, json.dumps({k: r.get(k) for k in ('ok', 'theme', 'concept', 'wall_s', 'seconds_total', 'film_seconds', 'scenes', 'peak_rss_mb_child_max', 'stats')}, ensure_ascii=False), flush=True)
# 같은 곡을 세 번째 편에 또 써야 할 때(곡이 하나뿐) — 계획만: 다른 구간에서 시작하는지
arr = music.prepare(songs[0], 120, 'F3', log, os.path.join(work, 'F3_music.wav'))
summary['reuse_check'] = {'song': arr['song'], 'reused': arr['reused_song'], 'sequence': arr['sequence'],
                          'start_s': arr['sections_src'][arr['start_section']]['start'],
                          'earlier': [(e['film'], e['sections_used'][:3]) for e in load_json(log)['films']]}
print('F3 재사용', summary['reuse_check'], flush=True)
if not only or 'S1' in only:
    pool = [dict(x) for x in items if x['t'] < '2024-04-15']
    r = make_short(pool, songs, os.path.join(work, 'S1'), 'S1', log, cache_dir=cache)
    summary['runs'].append(r)
    print('S1', json.dumps({k: r.get(k) for k in ('ok', 'concept', 'wall_s', 'film_seconds', 'scenes', 'outputs')}, ensure_ascii=False), flush=True)
# 재료 부족: 가짜 자료는 2024년 4월뿐 → 가을 기준이면 같은 계절 다른 해에도 없음
r = make_film([dict(x) for x in items], '2023-10-05T10:00:00', songs, os.path.join(work, 'F_none'), 'F_none', log)
summary['runs'].append(r)
print('F_none', r, flush=True)
summary['total_s'] = round(time.time() - t, 1)
save_json(summary, os.path.join(work, 'demo_summary.json'))
# 결과 폴더로: 계획·보고·접촉 시트·소리 그래프(영상 mp4는 크기 때문에 올리지 않음)
for fid in ('F1', 'F2', 'S1', 'F_none'):
    src = os.path.join(work, fid)
    if not os.path.isdir(src):
        continue
    dst = os.path.join(res, fid); os.makedirs(dst, exist_ok=True)
    for f in ('plan.json', 'report.json', 'contact.png', 'sound.png'):
        if os.path.exists(os.path.join(src, f)):
            shutil.copy(os.path.join(src, f), dst)
shutil.copy(log, os.path.join(res, 'music_log.json'))
shutil.copy(os.path.join(work, 'demo_summary.json'), res)
