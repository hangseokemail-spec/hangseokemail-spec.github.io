"""plan.py — 편집 계획: 재료(사진·영상 구간) + 곡 박자 + 테마 + 목표 길이 → 장면 목록 JSON.

룰 숫자는 grammar.json에서 읽는다(아스트라 답으로 바꿔 끼우기). 같은 패턴 반복을 막으려고 장면마다
'직전 5장면과 같은 종류·배치·전환·길이·움직임' 반복 점수(rep)를 매기고 낮은 쪽을 고른다.

입력 재료 한 개(items):
  {"id","path","kind":"photo"|"video","t":"2024-04-03T15:00:00","who":"첫째","portrait":bool,"score":0~1,
   "analysis": analyze.py 결과(영상만, segments 포함) | "segments":[{start,end,score,sound,human_ratio,motion}]}
곡 박자(beats): music.prepare 결과(beats·downbeats·sections_out·duration) 또는 album/beats.py 결과(beats·downbeats·sections·climax·duration)
"""
import datetime as dt
import json, math, os, random

from .common import load_json

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30

THEMES = {
    'warm_film': {'title': '필름 한 롤', 'concept': '{when}, {who}의 하루를 오래된 필름 카메라로 한 롤 찍어 다시 넘겨 보는 영상 — 따뜻한 빛과 느린 숨, 장면 사이로 빛이 샌다.',
                  'grade': 'colorbalance=rs=.05:gs=.01:bs=-.05:rm=.03:bm=-.03,eq=saturation=0.92:contrast=1.03,vignette=PI/5,noise=alls=6:allf=t',
                  'font': 'serif', 'bias': {'burn': 2.2, 'dissolve': 1.4, 'zoom': 0.5}, 'pace': 1.1, 'letterbox': False},
    'pop_energy': {'title': '통통 튀는 날', 'concept': '{when}, {who}의 웃음과 움직임을 박자에 맞춰 통통 튀게 — 후렴마다 빠른 몽타주와 줌 펀치로 들썩인다.',
                   'grade': 'eq=saturation=1.22:contrast=1.06:brightness=0.01',
                   'font': 'sans', 'bias': {'zoom': 1.8, 'flash': 1.6, 'dissolve': 0.3, 'burn': 0.2}, 'pace': 0.8, 'letterbox': False},
    'quiet_diary': {'title': '조용한 일기장', 'concept': '{when}, {who}가 한 말과 작은 소리를 일기장처럼 천천히 — 음악은 뒤로 물러나고 목소리가 이야기를 끈다.',
                    'grade': 'eq=saturation=0.8:contrast=0.97:brightness=0.02,colorbalance=bs=.03:bh=.02',
                    'font': 'serif', 'bias': {'dissolve': 2.0, 'flash': 0.2, 'zoom': 0.3}, 'pace': 1.25, 'video_boost': 0.15, 'letterbox': False},
    'documentary': {'title': '우리 집 다큐', 'concept': '{when}, {who}의 하루를 다큐멘터리 한 편처럼 — 현장 소리가 장면을 끌고 하드컷으로 또박또박 넘어간다.',
                    'grade': 'eq=saturation=0.95:contrast=1.08',
                    'font': 'sans', 'bias': {'cut': 1.4, 'match': 1.8, 'dissolve': 0.4, 'burn': 0.1}, 'pace': 1.0, 'video_boost': 0.25, 'letterbox': False},
    'cinema': {'title': '작은 영화', 'concept': '{when}, {who}가 주인공인 짧은 영화 — 넓은 화면 띠, 매치컷과 슬로 모션으로 한 장면 한 장면을 크게 본다.',
               'grade': 'colorbalance=rs=.04:bs=-.02:rh=-.02:bh=.04,eq=contrast=1.08:saturation=1.05',
               'font': 'serif', 'bias': {'match': 2.0, 'ramp': 2.0, 'flash': 0.4}, 'pace': 1.15, 'letterbox': True},
}

SEASON = {12: '겨울', 1: '겨울', 2: '겨울', 3: '봄', 4: '봄', 5: '봄', 6: '여름', 7: '여름', 8: '여름', 9: '가을', 10: '가을', 11: '가을'}


def load_grammar(path=None):
    g = load_json(path or os.path.join(HERE, 'grammar.json'))
    if g is None:
        raise FileNotFoundError('grammar.json 없음')
    return g


def _t(item):
    try:
        return dt.datetime.fromisoformat(item['t'][:19])
    except Exception:
        return dt.datetime(2000, 1, 1)


def _units(items):
    """장면 재료 수 = 사진 수 + 영상 구간 수."""
    n = 0
    for it in items:
        n += 1 if it['kind'] == 'photo' else len(_segments(it))
    return n


def _segments(it):
    if it['kind'] != 'video':
        return []
    segs = it.get('segments') or (it.get('analysis') or {}).get('segments') or []
    return [s for s in segs if s['end'] - s['start'] >= 1.5]


# ---------------- 재료 범위 넓히기 ----------------
def select_material(pool, anchor, grammar):
    """하루 → 그 주 → 그 달 → 같은 계절 다른 해. 장면 재료가 min_scenes에 닿는 첫 범위를 고른다."""
    a = dt.datetime.fromisoformat(anchor[:19]) if isinstance(anchor, str) else anchor
    need = grammar['min_scenes']
    wk0 = a - dt.timedelta(days=a.weekday())
    scopes = [
        ('day', lambda t: t.date() == a.date()),
        ('week', lambda t: wk0.date() <= t.date() < (wk0 + dt.timedelta(days=7)).date()),
        ('month', lambda t: (t.year, t.month) == (a.year, a.month)),
        ('season', lambda t: SEASON[t.month] == SEASON[a.month]),
    ]
    tried = []
    for name, f in scopes:
        sel = [it for it in pool if f(_t(it))]
        u = _units(sel)
        tried.append({'scope': name, 'items': len(sel), 'units': u})
        if u >= need:
            return {'ok': True, 'scope': name, 'items': sel, 'tried': tried}
    return {'ok': False, 'scope': None, 'items': [], 'tried': tried,
            'reason': f'재료 부족: 같은 계절 다른 해까지 넓혀도 장면 재료 {tried[-1]["units"]}개 < 최소 {need}개 — 이 편은 만들지 않음'}


# ---------------- 곡 박자 정리 ----------------
def norm_beats(bj, target=None):
    """music.prepare 결과든 beats.py 결과든 {beats, downbeats, sections:[{start,end,label,energy}], duration}."""
    D = float(target or bj.get('duration'))
    beats = [b for b in bj['beats'] if b <= D]
    bars = [b for b in bj['downbeats'] if b <= D]
    if bj.get('sections_out'):
        secs = [dict(s) for s in bj['sections_out']]
    else:   # beats.py 형식: 경계 + 절정만 있음 → 절정 구간은 chorus, 나머지는 verse, 처음/끝은 intro/outro
        cuts = [0.0] + [s for s in bj.get('sections', []) if 0 < s < D] + [D]
        cl = bj.get('climax') or [None, None]
        secs = []
        for i, (s, e) in enumerate(zip(cuts[:-1], cuts[1:])):
            lab = 'verse'
            if cl[0] is not None and s < cl[1] and e > cl[0]:
                lab = 'chorus'
            if i == 0 and e - s < D * 0.25:
                lab = 'intro'
            if i == len(cuts) - 2 and len(cuts) > 3:
                lab = 'outro'
            secs.append({'start': s, 'end': e, 'label': lab, 'energy': 0.9 if lab == 'chorus' else 0.5})
    if not bars:
        step = 2.0
        bars = [i * step for i in range(int(D / step) + 1)]
    if not beats:
        beats = [b for i in range(len(bars)) for b in [bars[i] + k * 0.5 for k in range(4)]]
    bar_len = (bars[-1] - bars[0]) / max(1, len(bars) - 1) if len(bars) > 1 else 2.0
    return {'beats': beats, 'downbeats': bars, 'sections': secs, 'duration': D, 'bar': bar_len,
            'beat': bar_len / 4}


def _section_at(B, t):
    for s in B['sections']:
        if s['start'] - 1e-3 <= t < s['end']:
            return s
    return B['sections'][-1] if B['sections'] else {'label': 'verse', 'energy': .5, 'start': 0, 'end': B['duration']}


def _snap(grid, t, lo=None, hi=None):
    c = [g for g in grid if (lo is None or g >= lo) and (hi is None or g <= hi)]
    if not c:
        return None
    return min(c, key=lambda g: abs(g - t))


def _fr(t):
    return round(round(t * FPS) / FPS, 4)


# ---------------- 반복 점수 ----------------
def rep_score(cand, hist, g):
    """직전 window개 장면과 겹치는 정도(높을수록 뻔함). 가까운 장면일수록 무겁게."""
    R = g['repetition']
    s = 0.0
    for k, h in enumerate(reversed(hist[-R['window']:])):
        w = 1.0 - 0.15 * k
        if h['kind'] == cand['kind']:
            s += R['w_kind'] * w * 0.6
        if h['layout'] == cand['layout']:
            s += R['w_layout'] * w * 0.6
        if h['transition']['type'] == cand['transition']['type'] and cand['transition']['type'] != 'cut':
            s += R['w_transition'] * w
        if abs(h['dur'] - cand['dur']) <= R['length_same_tol'] * max(h['dur'], 0.5):
            s += R['w_length'] * w * 0.6
        if h.get('motion_cls') == cand.get('motion_cls'):
            s += R['w_motion'] * w * 0.3
    return round(s, 3)


def _pick_transition(rng, g, theme, label, hist, kind, in_montage=False):
    T = g['transitions']
    w = dict(T['weights'])
    for k, v in (T['section_bias'].get(label) or {}).items():
        w[k] = w.get(k, 0) * v
    for k, v in (theme.get('bias') or {}).items():
        w[k] = w.get(k, 0) * v
    if kind not in ('video',):
        w.pop('ramp', None)
    if in_montage:
        w = {k: w.get(k, 0) for k in ('cut', 'flash', 'zoom')}
        w['cut'] *= 2.0
    recent = [h['transition']['type'] for h in hist if not h.get('montage_inner')]
    # 같은 전환 연속 제한(max_run) + 같은 특수 전환이 직전 5장면 안에 있으면 덜 고름
    for k in list(w):
        mr = T['max_run'].get(k, T['max_run']['default'])
        run = 0
        for r in reversed(recent):
            if r == k:
                run += 1
            else:
                break
        if run >= mr and not in_montage:
            w[k] = 0
        elif k != 'cut' and k in recent[-5:]:
            w[k] *= 0.35
    tot = sum(w.values())
    if tot <= 0:
        typ = 'dissolve' if recent[-1:] == ['cut'] else 'cut'
    else:
        x, acc, typ = rng.random() * tot, 0.0, 'cut'
        for k, v in w.items():
            acc += v
            if x <= acc:
                typ = k
                break
    return {'type': typ, 'd': T['durations_s'].get(typ, 0.0)}


def _motion_cls(m):
    return 'still' if m is None or m < 0.015 else ('mid' if m < 0.06 else 'busy')


def _caption(it, label, first):
    t = _t(it)
    when = f'{t.month}월 {t.day}일'
    who = it.get('who') or ''
    if first:
        return f'{t.year}년 {SEASON[t.month]}'
    if label == 'outro':
        return f'{t.year}. {t.month}.'
    return f'{when} · {who}' if who else when


def build(items, beats, theme='warm_film', grammar=None, target=None, seed=0, cold_open=None, film_id=None,
          song=None, scope=None, short=False):
    """장면 계획. cold_open = {'item': 영상 재료, 'seg': 구간} 이면 0초에 원음 콜드 오픈, 음악은 그 뒤에서 시작."""
    g = grammar or load_grammar()
    th = THEMES[theme] if isinstance(theme, str) else theme
    theme_name = theme if isinstance(theme, str) else th.get('name', 'custom')
    rng = random.Random(seed)
    _last_move['m'] = None
    L = g['lengths']
    if short:
        S = g['short']
        g = dict(g, transitions=dict(g['transitions'], weights=S['transitions']))
        L = dict(L, photo_bars={k: S['photo_bars'] for k in L['photo_bars']}, video_s=S['video_s'], video_voice_max_s=S['video_s'][1] + 1,
                 last_scene_bars=S.get('last_scene_bars', 1.5))
    # 재료 펼치기
    photos = [it for it in items if it['kind'] == 'photo']
    vids = []
    for it in items:
        for j, s in enumerate(_segments(it)):
            vids.append({'item': it, 'seg': s, 'key': f"{it['id']}#{j}"})
    order = sorted(items, key=_t)
    rank = {it['id']: i / max(1, len(order) - 1) for i, it in enumerate(order)}
    used_p, used_v, used_clip_t = set(), set(), {}
    scenes, hist = [], []
    music_off = 0.0
    # 콜드 오픈
    if cold_open and g['cold_open']['use'] and not short:
        it, sg = cold_open['item'], cold_open['seg']
        d = max(g['cold_open']['min_s'], min(g['cold_open']['max_s'], sg['end'] - sg['start']))
        d = _fr(d)
        sc = _video_scene(it, sg, 0.0, d, {'type': 'cut', 'd': 0.0}, 'intro', g, cold=True)
        sc['caption'] = None
        scenes.append(sc); hist.append(sc)
        used_v.add(cold_open.get('key') or f"{it['id']}#0")
        used_clip_t.setdefault(it['id'], []).append(sg['start'])
        music_off = d
    B = norm_beats(beats, target)
    D = B['duration']
    bar, beat = B['bar'] * th.get('pace', 1.0), B['beat']
    grid_bar = B['downbeats']; grid_beat = B['beats']
    ratio_p = g['photo_video_ratio'][0] - th.get('video_boost', 0.0)
    cur = 0.0
    last_section = None
    montage_cool = 0
    first_music = True
    while cur < D - 0.5 * B['bar']:
        sec = _section_at(B, cur)
        label = sec['label']
        progress = cur / D
        remaining = D - cur
        new_section = sec is not last_section
        last_section = sec
        # ---- 끝 장면
        if remaining <= L['last_scene_bars'] * B['bar'] * 1.3 or (not (set(p['id'] for p in photos) - used_p) and not [v for v in vids if v['key'] not in used_v]):
            left = [p for p in photos if p['id'] not in used_p] or photos
            it = max(left, key=lambda p: p.get('score', 0.5) - abs(rank[p['id']] - 1.0) * 0.3)
            tr = {'type': 'dissolve', 'd': g['transitions']['durations_s']['dissolve']}
            sc = _photo_scene([it], 'full' if not it.get('portrait') else 'blur', music_off + cur, music_off + D, tr, 'outro', g, rng)
            sc['caption'] = _caption(it, 'outro', False)
            sc['rep'] = rep_score(sc, hist, g)
            scenes.append(sc); hist.append(sc); used_p.add(it['id'])
            cur = D
            break
        # ---- 몽타주(후렴)
        M = L['montage']
        left_p = [p for p in photos if p['id'] not in used_p]
        if (label in M['sections'] and montage_cool <= 0 and len(left_p) >= M['min_shots'] and rng.random() < M['chance']
                and remaining > 4 * B['bar']):
            n = rng.randint(M['min_shots'], min(M['max_shots'], len(left_p)))
            # 시간순 근처 사진들
            left_p.sort(key=lambda p: abs(rank[p['id']] - progress) - 0.2 * p.get('score', .5))
            shots = left_p[:n]
            shots.sort(key=_t)
            t = cur
            for k, it in enumerate(shots):
                nb = rng.choice(M['beats_per_shot'])
                e = _snap(grid_beat, t + nb * beat, lo=t + 0.3 * beat) or (t + nb * beat)
                if e >= sec['end'] - 0.05 and k >= M['min_shots'] - 1:
                    e = min(e, sec['end'])
                tr = _pick_transition(rng, g, th, label, hist, 'photo', in_montage=(k > 0)) if k > 0 else \
                    _pick_transition(rng, g, th, label, hist, 'photo')
                sc = _photo_scene([it], 'full' if not it.get('portrait') else 'blur', music_off + t, music_off + e, tr, label, g, rng, quick=True)
                sc['montage'] = True; sc['montage_inner'] = k > 0
                sc['caption'] = None
                sc['rep'] = rep_score(sc, hist, g) if k == 0 else 0.0
                scenes.append(sc); hist.append(sc); used_p.add(it['id'])
                t = e
                if t >= sec['end'] - 0.05:
                    break
            # 몽타주 끝은 마디 첫 박에 맞춤
            e2 = _snap(grid_bar, t, lo=t - 0.01)
            if e2 and e2 > t and e2 - t < 2 * B['bar']:
                scenes[-1]['t1'] = _fr(music_off + e2); scenes[-1]['dur'] = _fr(scenes[-1]['t1'] - scenes[-1]['t0'])
                t = e2
            cur = t
            montage_cool = 6
            continue
        montage_cool -= 1
        # ---- 후보 만들기
        cands = []
        n_p = sum(1 for s in scenes if s['kind'] == 'photo')
        n_v = sum(1 for s in scenes if s['kind'] == 'video')
        share_p = n_p / max(1, n_p + n_v)
        lo_b, hi_b = L['photo_bars'].get(label, L['photo_bars']['verse'])
        land = [p for p in left_p if not p.get('portrait')]
        port = [p for p in left_p if p.get('portrait')]

        def near(lst, k=3):
            return sorted(lst, key=lambda p: abs(rank[p['id']] - progress) - 0.25 * p.get('score', .5))[:k]

        def photo_end(nbars):
            tgt = cur + nbars * bar
            grid = grid_bar if nbars >= 1 else grid_beat
            return _snap(grid, tgt, lo=cur + 0.45 * beat * 2, hi=min(D, cur + 3.5 * bar))
        for nbars in sorted({lo_b, (lo_b + hi_b) / 2, hi_b}):
            e = photo_end(nbars)
            if not e or e <= cur:
                continue
            for it in near(land, 2):
                cands.append(('photo', 'full', [it], e))
            pl = th.get('layouts') or g['layouts']['portrait_photo']
            if len(port) >= 3 and nbars >= 1:
                cands.append(('photo', 'split3', near(port, 3), e))
            if len(port) >= 2 and nbars >= 1:
                cands.append(('photo', 'split2', near(port, 2), e))
            for it in near(port, 1):
                cands.append(('photo', 'blur', [it], e))
            if len(land) >= 2 and nbars >= 1 and len(land) > len(port):
                cands.append(('photo', 'split2', near(land, 2), e))
        left_v = [v for v in vids if v['key'] not in used_v
                  and all(abs(v['seg']['start'] - s0) > 4 for s0 in used_clip_t.get(v['item']['id'], []))]
        for v in sorted(left_v, key=lambda v: abs(rank[v['item']['id']] - progress) - 0.3 * v['seg']['score'])[:4]:
            sg = v['seg']
            nat = sg['end'] - sg['start']
            vmax = L['video_voice_max_s'] if sg.get('sound') == 'voice' else L['video_s'][1]
            want = max(L['video_s'][0], min(vmax, nat))
            e = _snap(grid_beat, cur + want, lo=cur + L['video_s'][0] * 0.9, hi=min(D, cur + min(vmax, nat) + 0.01))
            if not e:
                continue
            lay = 'blur' if v['item'].get('portrait') else 'full'
            cands.append(('video', lay, [v], e))
            if v['item'].get('portrait'):
                mates = [w for w in left_v if w is not v and w['item'].get('portrait') and w['item']['id'] != v['item']['id']]
                if mates and sg.get('sound') != 'voice':
                    cands.append(('video', 'split2', [v, mates[0]], _snap(grid_bar, cur + 2 * bar, lo=cur + 1.5, hi=cur + min(nat, mates[0]['seg']['end'] - mates[0]['seg']['start']) + 0.01) or e))
        if not cands:
            # 사진이 바닥나면 쓴 사진을 다른 배치로 다시(드물게)
            it = rng.choice(photos)
            cands.append(('photo', 'full' if not it.get('portrait') else 'blur', [it], photo_end(lo_b) or min(D, cur + bar)))
        # ---- 점수
        best = None
        for kind, lay, src, e in cands:
            if e is None or e <= cur + 0.2:
                continue
            tr = _pick_transition(rng, g, th, label, hist, kind)
            if first_music and music_off:
                tr = {'type': 'flash', 'd': g['transitions']['durations_s']['flash']} if hist[-1]['transition']['type'] != 'flash' else tr
            if new_section and tr['type'] == 'cut' and label in ('bridge', 'outro'):
                tr = {'type': 'dissolve', 'd': g['transitions']['durations_s']['dissolve']}
            if kind == 'photo':
                sc = _photo_scene([x for x in src], lay, music_off + cur, music_off + e, tr, label, g, rng)
                base = sum(x.get('score', .5) for x in src) / len(src)
                chron = sum(abs(rank[x['id']] - progress) for x in src) / len(src)
            else:
                v = src[0]
                sc = _video_scene(v['item'], v['seg'], music_off + cur, music_off + e, tr, label, g,
                                  mate=(src[1] if len(src) > 1 else None))
                base = 0.5 * v['item'].get('score', .5) + 0.5 * min(1.0, v['seg']['score'])
                chron = abs(rank[v['item']['id']] - progress)
                if v['seg'].get('sound') == 'voice':
                    base += 0.25 if label in ('verse', 'bridge', 'intro') else -0.15   # 목소리는 음악이 낮은 곳에
            want_p = ratio_p
            bal = (want_p - share_p) * (2.0 if kind == 'photo' else -2.0)
            rep = rep_score(sc, hist, g)
            # 재료 압박: 남은 시간 ÷ 남은 재료 = 알맞은 장면 길이. 재료가 모자라면 길게, 넉넉하면 짧게
            units_left = max(1, len(left_p) + len(left_v))
            ideal = min(3 * B['bar'], max(0.5 * B['bar'], remaining / units_left))
            press = -0.6 * abs(math.log(max(0.2, sc['dur']) / ideal))
            total = base + bal - 0.8 * chron - 0.45 * rep + press + 0.15 * rng.random()
            if lay in ('split2', 'split3'):
                total += 0.12
            sc['rep'] = rep
            if best is None or total > best[0]:
                best = (total, sc, kind, src)
        _, sc, kind, src = best
        if new_section or first_music:
            sc['caption'] = _caption(src[0] if kind == 'photo' else src[0]['item'], label, first_music)
        scenes.append(sc); hist.append(sc)
        for x in src:
            if kind == 'photo':
                used_p.add(x['id'])
            else:
                used_v.add(x['key']); used_clip_t.setdefault(x['item']['id'], []).append(x['seg']['start'])
        cur = sc['t1'] - music_off
        first_music = False
    for i, s in enumerate(scenes):
        s['i'] = i
    total = scenes[-1]['t1'] if scenes else 0
    reps = [s.get('rep', 0) for s in scenes if not s.get('montage_inner')]
    kinds = {}
    for s in scenes:
        k = f"{s['kind']}/{s['layout']}"
        kinds[k] = kinds.get(k, 0) + 1
    trs = {}
    for s in scenes:
        trs[s['transition']['type']] = trs.get(s['transition']['type'], 0) + 1
    whos = sorted({(it.get('who') or '') for it in items} - {''})
    t0 = min((_t(it) for it in items), default=dt.datetime(2000, 1, 1))
    when = f'{t0.year}년 {SEASON[t0.month]}' + (f' {t0.month}월' if scope in ('day', 'week', 'month') else '')
    who = '·'.join(w for w in ('첫째', '둘째') if any(w in x for x in whos)) or '우리 가족'
    min_sc = g['short']['min_scenes'] if short else g['min_scenes']
    min_s = g['short']['min_s'] if short else g['min_seconds']
    ok = len(scenes) >= min_sc and total >= min_s - 0.01
    plan = {
        'concept': th['concept'].format(when=when, who=who),
        'film': film_id, 'theme': theme_name, 'title': th['title'], 'grade': th['grade'], 'font': th['font'],
        'letterbox': th.get('letterbox', False), 'grammar': g.get('version'), 'seed': seed, 'short': short,
        'song': song, 'music_offset': round(music_off, 4), 'duration': round(total, 3), 'scope': scope,
        'ok': ok, 'reason': None if ok else f'장면 {len(scenes)}개·{total:.1f}초 — 최소 {min_sc}개·{min_s}초 못 채움',
        'stats': {'scenes': len(scenes), 'photo_share': round(sum(1 for s in scenes if s['kind'] == 'photo') / max(1, len(scenes)), 2),
                  'layouts': kinds, 'transitions': trs, 'rep_mean': round(sum(reps) / max(1, len(reps)), 3), 'rep_max': max(reps or [0]),
                  'max_same_transition_run': _max_run([s['transition']['type'] for s in scenes if not s.get('montage_inner')])},
        'scenes': scenes,
    }
    return plan


def _max_run(seq):
    best, run, prev = 0, 0, None
    for x in seq:
        run = run + 1 if x == prev else 1
        prev = x
        best = max(best, run)
    return best


MOVES = ('zin', 'zout', 'pan_l', 'pan_r', 'rise')
_last_move = {'m': None}


def _photo_scene(its, layout, t0, t1, tr, label, g, rng, quick=False):
    """켄 번스 움직임 5가지(줌 인·줌 아웃·왼쪽·오른쪽·위로) — 직전 사진 장면과 같은 움직임은 고르지 않음."""
    K = g['kenburns']
    p = K['pan']
    mv = rng.choice([m for m in MOVES if m != _last_move['m']])
    zr = rng.uniform(*K['zoom'])
    if mv == 'zin':
        z0, z1, c0, c1 = 1.0, zr, (.5, .5), (.5 + rng.uniform(-p, p) / 2, .5 + rng.uniform(-p, p) / 2)
    elif mv == 'zout':
        z0, z1, c0, c1 = zr, 1.0, (.5 + rng.uniform(-p, p) / 2, .45), (.5, .5)
    elif mv in ('pan_l', 'pan_r'):
        s_ = -1 if mv == 'pan_l' else 1
        z0 = z1 = max(1.08, zr)
        c0, c1 = (.5 - s_ * p * 1.5, .5), (.5 + s_ * p * 1.5, .5)
    else:
        z0 = z1 = max(1.08, zr)
        c0, c1 = (.5, .5 + p * 1.5), (.5, .5 - p * 1.5)
    if quick:
        z0, z1 = 1.0, 1.06
        c0 = c1 = (.5, .5)
        mv = 'zin'
    _last_move['m'] = mv
    t0, t1 = _fr(t0), _fr(t1)
    return {'kind': 'photo', 'layout': layout, 'src': [it['path'] for it in its], 'ids': [it['id'] for it in its],
            't0': t0, 't1': t1, 'dur': _fr(t1 - t0), 'section': label, 'transition': tr,
            'kb': {'z0': round(z0, 3), 'z1': round(z1, 3), 'c0': [round(c, 3) for c in c0], 'c1': [round(c, 3) for c in c1]},
            'punch': tr['type'] == 'zoom', 'motion_cls': mv, 'move': mv,
            'sound': {'mode': 'music'}, 'caption': None}


def _video_scene(it, sg, t0, t1, tr, label, g, cold=False, mate=None):
    S = g['sound']
    t0, t1 = _fr(t0), _fr(t1)
    d = _fr(t1 - t0)
    nat = sg['end'] - sg['start']
    # 구간 안에서 가운데 쪽으로(말소리면 앞에서부터 — 문장 머리를 살림)
    off = 0.0 if sg.get('sound') == 'voice' or cold else max(0.0, (nat - d) / 2)
    speed = 1.0
    ramp = tr['type'] == 'ramp'
    snd = sg.get('sound', 'ambient')
    hr = sg.get('human_ratio', 0)
    if cold:
        sound = {'mode': 'voice', 'orig_db': S['voice_orig_db'], 'music_db': None}
    elif snd == 'voice' and not ramp:
        sound = {'mode': 'voice', 'orig_db': S['voice_orig_db'],
                 'music_db': None if hr >= S['voice_music_off_ratio'] else S['voice_music_db']}
    elif ramp:
        sound = {'mode': 'music'}
    else:
        sound = {'mode': snd, 'orig_db': S.get(f'{snd}_orig_db', S['ambient_orig_db'])}
    src_len = d if not ramp else d * 0.6 + d * 0.4 * 0.5
    ss = sg['start'] + off
    if ss + src_len > it.get('duration', (it.get('analysis') or {}).get('duration', 1e9)):
        ss = max(0.0, it.get('duration', 1e9) - src_len)
    sc = {'kind': 'video', 'layout': ('split2' if mate else ('blur' if it.get('portrait') else 'full')),
          'src': [it['path']] + ([mate['item']['path']] if mate else []), 'ids': [it['id']] + ([mate['item']['id']] if mate else []),
          'ss': [round(ss, 3)] + ([round(mate['seg']['start'], 3)] if mate else []),
          'hdr': bool((it.get('analysis') or {}).get('hdr') or it.get('hdr')),
          't0': t0, 't1': t1, 'dur': d, 'section': label, 'transition': tr, 'speed': speed,
          'ramp': {'slow_from': 0.6, 'factor': 0.5} if ramp else None, 'punch': tr['type'] == 'zoom',
          'motion_cls': _motion_cls(sg.get('motion')), 'sound': sound, 'seg_sound': snd, 'cold_open': cold, 'caption': None}
    return sc


def pick_cold_open(items):
    """콜드 오픈: 사람 소리가 가장 차 있는 영상 구간(없으면 점수 가장 높은 영상 구간)."""
    best = None
    for it in items:
        for j, s in enumerate(_segments(it)):
            sc = s['score'] + (1.0 if s.get('sound') == 'voice' else 0.3 if s.get('sound') == 'loud' else 0)
            if best is None or sc > best[0]:
                best = (sc, {'item': it, 'seg': s, 'key': f"{it['id']}#{j}"})
    return best[1] if best else None


def estimate_target(items, g, song_len=None, short=False):
    if short:
        return float(g['short']['max_s'] - 6)
    n_p = sum(1 for it in items if it['kind'] == 'photo')
    n_v = sum(len(_segments(it)) for it in items)
    est = n_p * 2.4 + n_v * 3.8
    hi = min(song_len * 1.6 if song_len else 240, 240)
    return float(max(g['min_seconds'], min(est, hi)))


if __name__ == '__main__':
    import argparse, sys
    ap = argparse.ArgumentParser()
    ap.add_argument('items'); ap.add_argument('beats'); ap.add_argument('--theme', default='warm_film')
    ap.add_argument('--target', type=float); ap.add_argument('--grammar'); ap.add_argument('--seed', type=int, default=0)
    a = ap.parse_args()
    its = load_json(a.items)
    its = its['items'] if isinstance(its, dict) else its
    p = build(its, load_json(a.beats), a.theme, load_grammar(a.grammar), a.target, a.seed, cold_open=pick_cold_open(its))
    json.dump(p, sys.stdout, ensure_ascii=False, indent=1)
