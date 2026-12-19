"""film.py — 한 편 전체: 재료 범위 고르기 → 영상 분석 → 곡·테마 고르기(편마다 새 곡·다른 컨셉) → 곡 엮기 → 계획 → 렌더.

  from film2.film import make_film
  rep = make_film(pool, anchor='2024-04-12', songs=[...mp3], out_dir='out/F1', film_id='F1', log='music_log.json')
"""
import json, os, time

from . import music, plan as P, render as R
from .analyze import analyze
from .common import load_json, save_json


def ensure_analysis(items, cache_dir=None, yunet=None):
    for it in items:
        if it['kind'] != 'video' or it.get('analysis'):
            continue
        cp = os.path.join(cache_dir, f"{it['id']}.json") if cache_dir else None
        a = load_json(cp) if cp else None
        if a is None:
            a = analyze(it['path'], yunet)
            a.pop('blocks', None)
            if cp:
                save_json(a, cp)
        it['analysis'] = a
        it['duration'] = a['duration']
        it['portrait'] = a['portrait']
    return items


def choose_song(songs, log):
    """아직 어느 편에도 안 쓴 곡 먼저. 다 썼으면 가장 덜 쓴 곡(music.py가 다른 구간에서 시작)."""
    used = {}
    for e in (log or {}).get('films', []):
        used[e.get('song')] = used.get(e.get('song'), 0) + 1
    return min(songs, key=lambda s: (used.get(music.song_id(s), 0), songs.index(s)))


def choose_theme(log, prefer=None):
    """직전 편들과 다른 테마(같은 컨셉 반복 막기)."""
    recent = [e.get('theme') for e in (log or {}).get('films', [])][-4:]
    if prefer and prefer not in recent[-1:]:
        return prefer
    for name in P.THEMES:
        if name not in recent:
            return name
    return next(n for n in P.THEMES if n != (recent[-1] if recent else None))


def make_film(pool, anchor, songs, out_dir, film_id, log, theme=None, grammar=None, seed=None, short=False,
              cache_dir=None, yunet=None, w=1920, h=1080):
    t0 = time.time()
    g = grammar or P.load_grammar()
    os.makedirs(out_dir, exist_ok=True)
    seed = seed if seed is not None else abs(hash(film_id)) % 10000
    sel = P.select_material(pool, anchor, g) if not short else {'ok': True, 'scope': 'given', 'items': pool, 'tried': []}
    if not sel['ok']:
        res = {'film': film_id, 'ok': False, 'reason': sel['reason'], 'tried': sel['tried']}
        save_json(res, os.path.join(out_dir, 'plan.json'))
        return res
    items = ensure_analysis(sel['items'], cache_dir, yunet)
    lg = load_json(log, {'films': []})
    song = choose_song(songs, lg)
    th = theme or choose_theme(lg)
    co = None if short else P.pick_cold_open(items)
    cold = 0.0
    if co:
        cold = max(g['cold_open']['min_s'], min(g['cold_open']['max_s'], co['seg']['end'] - co['seg']['start']))
    target = P.estimate_target(items, g, short=short)
    mw = os.path.join(out_dir, 'music.wav')
    arr = music.prepare(song, target - cold, film_id, log, mw, seed=seed)
    pl = P.build(items, arr, th, g, target - cold, seed=seed, cold_open=co, film_id=film_id,
                 song={'name': arr['song'], 'id': arr['song_id'], 'reused': arr['reused_song'], 'sequence': arr['sequence'],
                       'start_section': arr['start_section'], 'start_s': arr['sections_src'][arr['start_section']]['start']},
                 scope=sel['scope'], short=short)
    pl['material'] = {'scope': sel['scope'], 'tried': sel['tried']}
    save_json(pl, os.path.join(out_dir, 'plan.json'))
    # 테마도 로그에 남겨 다음 편이 다른 컨셉을 고르게
    lg = load_json(log, {'films': []})
    for e in lg['films']:
        if e.get('film') == film_id:
            e['theme'] = th
    save_json(lg, log)
    if not pl['ok']:
        return {'film': film_id, 'ok': False, 'reason': pl['reason']}
    cap = g['short']['caption_scale'] if short else 1.0
    versions = (('', True), ('_music_only', False)) if short else (('', True),)
    rep = R.render(pl, mw, os.path.join(out_dir, f'{film_id}.mp4'), g, work=os.path.join(out_dir, '_work'), w=w, h=h,
                   cap_scale=cap, audio_versions=versions)
    R.contact_sheet(rep['outputs'][0], os.path.join(out_dir, 'contact.png'), every=4 if not short else 2)
    R.sound_graph(rep['outputs'][0], os.path.join(out_dir, 'sound.png'), rep['audio_map'], pl)
    import shutil
    shutil.rmtree(os.path.join(out_dir, '_work'), ignore_errors=True)
    rep.pop('audio_map', None)
    rep.update({'film': film_id, 'ok': True, 'theme': th, 'concept': pl['concept'], 'song': pl['song'], 'stats': pl['stats'],
                'wall_s': round(time.time() - t0, 1)})
    save_json(rep, os.path.join(out_dir, 'report.json'))
    return rep
