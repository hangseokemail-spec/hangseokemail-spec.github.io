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


def choose_theme(log, prefer=None, theme=None):
    """보이는 모양(LOOKS) — 이야기 테마가 어울린다고 적은 모양 중 직전 4편이 안 쓴 것."""
    recent = [e.get('look') or e.get('theme') for e in (log or {}).get('films', [])][-4:]
    if prefer and prefer not in recent[-1:]:
        return prefer
    order = list(P.THEMES)
    if theme:
        order = P.load_stories()['themes'][P.theme_id(theme)].get('looks', []) + order
    for name in order:
        if name in P.THEMES and name not in recent:
            return name
    return next(n for n in order if n in P.THEMES and n != (recent[-1] if recent else None))


def recent_films(log, n):
    return [e for e in (log or {}).get('films', []) if e.get('ids') is not None or e.get('story')][-n:]


def make_film(pool, anchor, songs, out_dir, film_id, log, theme=None, grammar=None, seed=None, short=False,
              cache_dir=None, yunet=None, w=1920, h=1080, mode='photo_mix', story_theme=None, story=None, concept=None,
              min_scenes=None, min_sec=None, render=True):
    """한 편. theme=보이는 모양(없으면 이야기 테마에 맞춰 고름), story_theme=시간·성장·장소·기쁨·일상, mode=photo_mix|video_only.
    music_log.json 한 파일이 곡 구간 기록 + 편 기록(이야기·컨셉·모양·도입·끝·쓴 재료 id)을 함께 맡는다."""
    t0 = time.time()
    g = json.loads(json.dumps(grammar or P.load_grammar()))
    if min_scenes:
        g['min_scenes'] = int(min_scenes)
    if min_sec:
        g['min_seconds'] = float(min_sec)
    H = g.get('history', {})
    stid = P.theme_id(story_theme) or 'daily'
    os.makedirs(out_dir, exist_ok=True)
    seed = seed if seed is not None else abs(hash(film_id)) % 10000
    lg0 = load_json(log, {'films': []})
    rec = [e for e in recent_films(lg0, H.get('recent_films', 8)) if e.get('film') != film_id]
    # 최근 4편에 쓴 사진·영상은 빼고(모자라면 그대로)
    used = set()
    for e in rec[-H.get('exclude_assets_films', 4):]:
        used.update(e.get('ids') or [])
    fresh = [it for it in pool if it['id'] not in used]
    pool2 = fresh if P._units(fresh, mode) >= g['min_scenes'] or short else pool
    sel = P.select_material(pool2, anchor, g, mode) if not short and anchor else {'ok': True, 'scope': 'given', 'items': pool2, 'tried': []}
    if not sel['ok']:
        res = {'film': film_id, 'ok': False, 'reason': sel['reason'], 'tried': sel['tried'], 'mode': mode, 'theme': stid}
        save_json(res, os.path.join(out_dir, 'plan.json'))
        return res
    items = ensure_analysis(sel['items'], cache_dir, yunet)
    song = choose_song(songs, lg0)
    reused = any(e.get('song') == music.song_id(song) and e.get('film') != film_id for e in lg0.get('films', []))
    if reused and not H.get('song_reuse', True) and not H.get('song_reuse_fallback', True):
        res = {'film': film_id, 'ok': False, 'reason': '새 곡 없음 — 곡 재사용 금지(grammar.history.song_reuse=false)', 'mode': mode}
        save_json(res, os.path.join(out_dir, 'plan.json'))
        return res
    th = theme or choose_theme(lg0, theme=stid)
    story = story or P.choose_story(stid, [e.get('story') for e in rec[-3:]], seed=seed)
    concept = concept or P.choose_concept(stid, [e.get('concept') for e in rec])
    prev = rec[-1] if rec else {}
    avoid_open = prev.get('opening') if H.get('avoid_same_open_and_end') else None
    co = None if short else P.pick_cold_open(items, avoid=avoid_open)
    cold = 0.0
    if co:
        cold = max(g['cold_open']['min_s'], min(g['cold_open']['max_s'], co['seg']['end'] - co['seg']['start']))
    target = P.estimate_target(items, g, short=short, mode=mode)
    mw = os.path.join(out_dir, 'music.wav')
    tries = []
    for _ in range(3):
        arr = music.prepare(song, target - cold, film_id, log, mw, seed=seed)
        pl = P.build(items, arr, th, g, target - cold, seed=seed, cold_open=co, film_id=film_id,
                     song={'name': arr['song'], 'id': arr['song_id'], 'reused': arr['reused_song'], 'sequence': arr['sequence'],
                           'start_section': arr['start_section'], 'start_s': arr['sections_src'][arr['start_section']]['start']},
                     scope=sel['scope'], short=short, mode=mode, story_theme=stid, story=story, concept=concept)
        tries.append({'target': round(target, 1), 'scenes': pl['stats']['scenes'], 'duration': pl['duration'], 'ok': pl['ok']})
        n = pl['stats']['scenes']
        # 시간은 찼는데 장면이 모자라면(말소리 장면이 길어서) 목표 길이를 늘려 다시 — 240초까지
        if pl['ok'] or short or n == 0 or pl['duration'] < g['min_seconds'] or target >= 240:
            break
        target = min(240.0, target * (g['min_scenes'] + 2) / n)
    pl['target_tries'] = tries
    pl['material'] = {'scope': sel['scope'], 'tried': sel['tried'], 'excluded_recent': len(pool) - len(pool2)}
    if arr['reused_song']:
        pl['warnings'] = pl.get('warnings', []) + ['새 곡이 없어 예전 곡을 다른 구간부터 다시 씀 — 이번 주 곡 고르기를 확인']
    save_json(pl, os.path.join(out_dir, 'plan.json'))
    # 편 기록: 다음 편이 다른 이야기·컨셉·모양·도입·끝·재료를 고르게
    lg = load_json(log, {'films': []})
    ids = sorted({i for s in pl['scenes'] for i in s.get('ids', [])})
    for e in lg['films']:
        if e.get('film') == film_id:
            e.update({'theme': stid, 'look': th, 'story': story, 'concept': concept, 'mode': mode,
                      'opening': pl.get('opening'), 'ending': pl.get('ending'), 'ids': ids if pl['ok'] else []})
    save_json(lg, log)
    if not pl['ok']:
        return {'film': film_id, 'ok': False, 'reason': pl['reason'], 'mode': mode, 'theme': stid}
    if not render:
        return {'film': film_id, 'ok': True, 'plan': pl, 'rendered': False}
    rep = render_film(pl, mw, os.path.join(out_dir, f'{film_id}.mp4'), g, short=short, w=w, h=h, work=os.path.join(out_dir, '_work'),
                      sheets_dir=out_dir)
    rep.update({'film': film_id, 'ok': True, 'mode': mode, 'theme': stid, 'look': th, 'story': pl['story'], 'concept': pl['concept'],
                'song': pl['song'], 'stats': pl['stats'], 'music_brief': pl['music_brief'], 'wall_s': round(time.time() - t0, 1)})
    save_json(rep, os.path.join(out_dir, 'report.json'))
    return rep


def render_film(pl, music_wav, out_mp4, g, short=False, w=1920, h=1080, work=None, sheets_dir=None):
    """계획 → mp4 + 접촉 시트·소리 그래프(sheets_dir). 작업 조각은 끝나면 지움."""
    import shutil
    work = work or out_mp4 + '_work'
    sheets_dir = sheets_dir or os.path.dirname(os.path.abspath(out_mp4))
    cap = g['short']['caption_scale'] if short else 1.0
    versions = (('', True), ('_music_only', False)) if short else (('', True),)
    rep = R.render(pl, music_wav, out_mp4, g, work=work, w=w, h=h, cap_scale=cap, audio_versions=versions, keep=True)
    R.contact_sheet(rep['outputs'][0], os.path.join(sheets_dir, 'contact.png'), every=4 if not short else 2)
    R.sound_graph(rep['outputs'][0], os.path.join(sheets_dir, 'sound.png'), rep['audio_map'], pl)
    shutil.rmtree(work, ignore_errors=True)
    rep.pop('audio_map', None)
    return rep
