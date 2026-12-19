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

THEMES = {   # 보이는 모양(색·글꼴·전환 취향). 2판부터 이야기 테마와 따로 고른다(LOOKS)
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


def _units(items, mode='photo_mix'):
    """장면 재료 수 = 사진 수 + 영상 구간 수(video_only면 영상 구간만)."""
    n = 0
    for it in items:
        if it['kind'] == 'photo':
            n += 0 if mode == 'video_only' else 1
        else:
            n += len(_segments(it))
    return n


def _segments(it):
    if it['kind'] != 'video':
        return []
    segs = it.get('segments') or (it.get('analysis') or {}).get('segments') or []
    return [s for s in segs if s['end'] - s['start'] >= 1.5]


# ---------------- 재료 범위 넓히기 ----------------
def select_material(pool, anchor, grammar, mode='photo_mix'):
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
        u = _units(sel, mode)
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

# ---------------- 이야기 틀 ----------------
LOOKS = THEMES   # 2판: THEMES(옛 이름)는 '보이는 모양'(색·글꼴·전환 취향). 이야기 테마(시간·성장·장소·기쁨·일상)는 stories.json
THEME_KO = {'시간': 'time', '성장': 'growth', '장소': 'place', '기쁨': 'joy', '일상': 'daily'}


def load_stories(path=None):
    s = load_json(path or os.path.join(HERE, 'stories.json'))
    if s is None:
        raise FileNotFoundError('stories.json 없음')
    return s


def theme_id(name):
    if not name:
        return None
    return THEME_KO.get(name, name)


def choose_story(theme, recent=None, stories=None, seed=0):
    """테마에 어울리는 이야기 틀 중 최근 편이 안 쓴 것 먼저."""
    S = stories or load_stories()
    th = S['themes'][theme_id(theme)]
    recent = [r for r in (recent or []) if r]
    for sid in th['stories']:
        if sid not in recent:
            return sid
    return th['stories'][seed % len(th['stories'])]


def choose_concept(theme, recent=None, stories=None):
    """같은 테마도 매주 다른 한 문장(아스트라 0.2절) — 최근에 쓴 컨셉은 피함."""
    S = stories or load_stories()
    th = S['themes'][theme_id(theme)]
    opts = [th['concept']] + th.get('variants', [])
    recent = set(recent or [])
    for c in opts:
        if c not in recent:
            return c
    return opts[0]


def make_acts(story_def, B):
    """막을 곡 시간축에 펼침 — 경계는 가까운 마디 첫 박에."""
    D = B['duration']
    acts, acc = [], 0.0
    tot = sum(a['share'] for a in story_def['acts'])
    for k, a in enumerate(story_def['acts']):
        t0 = acc
        acc += a['share'] / tot * D
        t1 = D if k == len(story_def['acts']) - 1 else (_snap(B['downbeats'], acc) or acc)
        acts.append(dict(a, t0=round(t0, 3), t1=round(t1, 3)))
        acc = t1
    return acts


def _act_at(acts, t):
    for a in acts:
        if a['t0'] - 1e-3 <= t < a['t1']:
            return a
    return acts[-1]


def music_brief(theme, story_def, concept, acts=None, duration=None):
    """곡 요청문(수노 등)에 그대로 넘길 칸 — 분위기·템포·악기·막마다 강약."""
    S = load_stories()
    th = S['themes'][theme_id(theme)]
    mb = dict(th['music_brief'])
    ac = acts or story_def['acts']
    mb['acts'] = [{'name': a['name'], 'role': a['role'], 'energy': a.get('energy', .5),
                   **({'t0': a['t0'], 't1': a['t1']} if 't0' in a else {'share': a['share']})} for a in ac]
    if duration:
        mb['length_s'] = [int(duration), int(duration) + 20]
    lo, hi = mb['bpm']
    flow = ' → '.join(f"{a['name']}({'강' if a.get('energy', .5) >= .75 else '중' if a.get('energy', .5) >= .45 else '약'})" for a in ac)
    mb['prompt'] = (f"{th['name']} — {concept} {mb['mood']}, {lo}~{hi} BPM, {mb['instruments']}, 보컬: {mb['vocal']}. "
                    f"흐름: {flow}. 아이 목소리가 들어갈 자리를 비워 두는 여백 있는 편곡, 매번 새 곡.")
    return mb


# ---------------- 반복 점수 ----------------
def rep_score(cand, hist, g):
    """직전 window개 장면과 겹치는 정도(높을수록 뻔함). 가까운 장면일수록 무겁게. + 아스트라 1.7절 연속 제한."""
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
    hs = [h for h in hist if not h.get('montage_inner') and not h.get('cold_open')]
    pen = R.get('run_penalty', 2.0)

    def run(pred):
        n = 0
        for h in reversed(hs):
            if pred(h):
                n += 1
            else:
                break
        return n
    if run(lambda h: (h['kind'], h['layout']) == (cand['kind'], cand['layout'])) >= R.get('same_layout_run_max', 99):
        s += pen
    if run(lambda h: abs(h['dur'] - cand['dur']) <= R['length_same_tol'] * max(h['dur'], 0.5)) >= R.get('same_length_run_max', 99):
        s += pen
    if cand.get('_t') is not None:
        gap = R.get('event_gap_min', 30) * 60
        if run(lambda h: h.get('_t') is not None and abs(h['_t'] - cand['_t']) <= gap) >= R.get('same_event_run_max', 99):
            s += pen * 0.75
    if cand.get('who1'):
        if run(lambda h: h.get('who1') == cand['who1']) >= R.get('same_face_run_max', 99):
            s += pen * 0.5
    return round(s, 3)


def _tr_state():
    return {'count': {}, 'last': {}, 'flashy_n': 0, 'flashy_last': -1e9}


def _pick_transition(rng, g, theme, label, hist, kind, in_montage=False, now=0.0, st=None, voice=False, scale=1.0, flashy_max=None):
    T = g['transitions']
    if in_montage:   # 몽타주 안은 하드컷만(효과 남발 방지)
        return {'type': 'cut', 'd': 0.0}
    w = dict(T['weights'])
    for k, v in (T['section_bias'].get(label) or {}).items():
        w[k] = w.get(k, 0) * v
    for k, v in (theme.get('bias') or {}).items():
        w[k] = w.get(k, 0) * v
    if kind not in ('video',):
        w.pop('ramp', None)
    recent = [h['transition']['type'] for h in hist if not h.get('montage_inner')]
    flashy = set(T.get('flashy', []))
    st = st or _tr_state()
    fmax = flashy_max if flashy_max is not None else max(1, int(round(T.get('flashy_max_per_150s', 99) * scale)))
    for k in list(w):
        mr = T['max_run'].get(k, T['max_run']['default'])
        run = 0
        for r in reversed(recent):
            if r == k:
                run += 1
            else:
                break
        if run >= mr:
            w[k] = 0
        elif k != 'cut' and k in recent[-5:]:
            w[k] *= 0.35
        cap = (T.get('caps_per_150s') or {}).get(k)
        if cap is not None and st['count'].get(k, 0) >= max(1, int(round(cap * scale))):
            w[k] = 0
        if k in flashy:
            if (voice and T.get('no_flashy_in_voice')) or st['flashy_n'] >= fmax \
                    or now - st['flashy_last'] < T.get('flashy_min_gap_s', 0) \
                    or now - st['last'].get(k, -1e9) < T.get('same_effect_min_gap_s', 0) \
                    or (recent and recent[-1] in flashy):
                w[k] = 0
    tot = sum(w.values())
    if tot <= 0:
        typ = 'cut'
    else:
        x, acc, typ = rng.random() * tot, 0.0, 'cut'
        for k, v in w.items():
            acc += v
            if x <= acc:
                typ = k
                break
    return {'type': typ, 'd': T['durations_s'].get(typ, 0.0)}


def _commit_tr(st, g, tr, now):
    k = tr['type']
    st['count'][k] = st['count'].get(k, 0) + 1
    st['last'][k] = now
    if k in set(g['transitions'].get('flashy', [])):
        st['flashy_n'] += 1
        st['flashy_last'] = now


def _motion_cls(m):
    return 'still' if m is None or m < 0.015 else ('mid' if m < 0.06 else 'busy')


def _season_year(it):
    t = _t(it)
    return f'{t.year}년 {SEASON[t.month]}'


def _who_ok(want, who):
    who = who or ''
    if want == 'both':
        return '·' in who or '가족' in who
    if want == 'one':
        return who in ('첫째', '둘째')
    if want == 'family':
        return '가족' in who or '·' in who
    return False


def act_fit(act, kind, its, seg, rank):
    """막의 역할에 맞는 재료일수록 높게(시간순 나열 대신 이야기 순서)."""
    w = act.get('want') or {}
    s = 0.0
    if w.get('kind'):
        s += 0.3 if kind == w['kind'] else -0.1
    if w.get('time') is not None:
        s -= 0.9 * sum(abs(rank[x['id']] - w['time']) for x in its) / len(its)
    if w.get('hour'):
        lo, hi = w['hour']
        s += sum(0.3 if lo <= _t(x).hour < hi else -0.05 for x in its) / len(its)
    if w.get('sound'):
        if seg is not None:
            s += 0.4 if seg.get('sound') in w['sound'] else -0.05
        else:
            s -= 0.1
    if w.get('motion'):
        mc = _motion_cls(seg.get('motion')) if seg is not None else 'still'
        s += 0.2 if mc == w['motion'] else 0.0
    if w.get('who'):
        s += sum(0.2 if _who_ok(w['who'], x.get('who')) else 0.0 for x in its) / len(its)
    if w.get('music') == 'low' and seg is not None and seg.get('sound') == 'voice':
        s += 0.2
    return s


def build(items, beats, theme='warm_film', grammar=None, target=None, seed=0, cold_open=None, film_id=None,
          song=None, scope=None, short=False, mode='photo_mix', story_theme=None, story=None, concept=None):
    """장면 계획. theme = 보이는 모양(LOOKS), story_theme = 이야기 테마(time·growth·place·joy·daily), story = 이야기 틀 id.
    mode = photo_mix(사진 사이사이 영상) | video_only(영상만 — 원음 중심, 음악은 틈에만).
    cold_open = {'item': 영상 재료, 'seg': 구간} 이면 0초에 원음 콜드 오픈, 음악은 그 뒤에서 시작."""
    g = grammar or load_grammar()
    ST = load_stories()
    th = LOOKS[theme] if isinstance(theme, str) else theme
    look_name = theme if isinstance(theme, str) else th.get('name', 'custom')
    stid = theme_id(story_theme) or 'daily'
    TH = ST['themes'][stid]
    sid = story or choose_story(stid, stories=ST, seed=seed)
    SD = ST['stories'][sid]
    concept = concept or TH['concept']
    video_only = mode == 'video_only'
    rng = random.Random(seed)
    _last_move['m'] = None; _last_move['run'] = 0
    L = g['lengths']
    if short:
        S = g['short']
        g = dict(g, transitions=dict(g['transitions'], weights=S['transitions']))
        L = dict(L, photo_bars={k: S['photo_bars'] for k in L['photo_bars']}, video_s=S['video_s'], video_voice_max_s=S['video_s'][1] + 2,
                 last_scene_bars=S.get('last_scene_bars', 1.5), montage=dict(L['montage'], chance=0.0))
    # 재료 펼치기
    photos = [] if video_only else [it for it in items if it['kind'] == 'photo']
    vids = []
    for it in items:
        for j, s in enumerate(_segments(it)):
            vids.append({'item': it, 'seg': s, 'key': f"{it['id']}#{j}"})
    order = sorted(items, key=_t)
    rank = {it['id']: i / max(1, len(order) - 1) for i, it in enumerate(order)}
    used_p, used_v, used_clip_t = set(), set(), {}
    scenes, hist = [], []
    music_off = 0.0
    trs = _tr_state()
    pre, post = L.get('voice_pad_s', [0.0, 0.0])
    # 콜드 오픈
    if cold_open and g['cold_open']['use'] and not short:
        it, sg = cold_open['item'], cold_open['seg']
        d = max(g['cold_open']['min_s'], min(g['cold_open']['max_s'], sg['end'] - sg['start']))
        d = _fr(d)
        sc = _video_scene(it, sg, 0.0, d, {'type': 'cut', 'd': 0.0}, 'intro', g, cold=True, video_only=video_only)
        sc['caption'] = None; sc['act'] = 'cold'
        scenes.append(sc); hist.append(sc)
        used_v.add(cold_open.get('key') or f"{it['id']}#0")
        used_clip_t.setdefault(it['id'], []).append(sg['start'])
        music_off = d
    B = norm_beats(beats, target)
    D = B['duration']
    scale = (D + music_off) / 150.0
    acts = make_acts(SD, B)
    bar, beat = B['bar'] * th.get('pace', 1.0), B['beat']
    tempo = 60.0 / max(0.2, B['beat'])
    band = next((b for b in L.get('photo_s_by_tempo', []) if b[0] <= tempo < b[1]), None)
    grid_bar = B['downbeats']; grid_beat = B['beats']
    want_p = 0.0 if video_only else g.get('ratio_by_theme', {}).get(stid, g['photo_video_ratio'][0])
    tol = g.get('ratio_tolerance', 0.0)
    C = g['captions']
    n_copy_max = 2 if short else max(C['copy_per_150s'][0], int(round(C['copy_per_150s'][1] * scale)))
    copies = list(TH.get('copies', []))
    n_caps, n_dates = 0, 0
    cur = 0.0
    last_section, last_act = None, None
    montage_cool, montages = 0, 0
    first_music = True
    sub1 = {'n': 0}
    Rr = g['repetition']

    def _max_uses(it):
        d_ = it.get('duration') or (it.get('analysis') or {}).get('duration') or 0
        if video_only:   # 영상만 편은 클립 하이라이트 — 한 클립에서 여러 순간(붙여 놓지는 않음)
            return Rr.get('video_only_item_max_uses', 3)
        return Rr.get('long_video_max_uses', 2) if d_ >= Rr.get('long_video_s', 60) else Rr.get('video_item_max_uses', 99)
    off_s = {'s': 0.0}
    mute_cap = (g['sound'].get('video_only_music_off_max_share' if video_only else 'music_off_max_share', 1.0)) * (D + music_off)
    st_short = g['short'].get('flashy_max') if short else None

    def _tag(sc, its):
        sc['_t'] = _t(its[0]).timestamp()
        w1 = its[0].get('who') or ''
        sc['who1'] = w1 if w1 in ('첫째', '둘째') else None
        return sc

    def screen_time(kind):
        return sum(s['dur'] * (1.0 if s['kind'] == kind else 0.0) for s in scenes if not s.get('cold_open'))

    def tail_run_s(kind):
        t = 0.0
        for s in reversed(scenes):
            if s['kind'] != kind:
                break
            t += s['dur']
        return t

    while cur < D - 0.5 * B['bar']:
        sec = _section_at(B, cur)
        label = sec['label']
        act = _act_at(acts, cur)
        progress = cur / D
        remaining = D - cur
        new_section = sec is not last_section
        new_act = act is not last_act
        last_section, last_act = sec, act
        left_p = [p for p in photos if p['id'] not in used_p]
        left_v = [v for v in vids if v['key'] not in used_v
                  and all(abs(v['seg']['start'] - s0) > 4 for s0 in used_clip_t.get(v['item']['id'], []))
                  and len(used_clip_t.get(v['item']['id'], [])) < _max_uses(v['item'])
                  and not (scenes and v['item']['id'] in scenes[-1].get('ids', []))]
        allow_mute = off_s['s'] < mute_cap
        # ---- 끝 장면
        if remaining <= L['last_scene_bars'] * B['bar'] * 1.3 or (not left_p and not left_v):
            tr = {'type': 'dissolve', 'd': g['transitions']['durations_s']['dissolve']}
            fin = None
            act = acts[-1]   # 끝 장면은 언제나 마지막 막(여운) — 재료가 일찍 끝나도 이야기는 맺음
            if (video_only or not left_p) and (left_v or (video_only and vids)):
                pool = left_v or vids
                v = max(pool, key=lambda v: v['seg']['score'] + act_fit(act, 'video', [v['item']], v['seg'], rank))
                nat = v['seg']['end'] - v['seg']['start'] + (post if v['seg'].get('sound') == 'voice' else 0)
                e = min(D, cur + max(L['video_s'][0], min(nat, remaining)))
                fin = _video_scene(v['item'], v['seg'], music_off + cur, music_off + e, tr, 'outro', g, video_only=video_only,
                                   pad=(pre if v['seg'].get('sound') == 'voice' else 0), allow_mute=allow_mute)
                _tag(fin, [v['item']]); used_v.add(v['key'])
                cur = e
            elif photos:
                left = left_p or photos
                it = max(left, key=lambda p: p.get('score', 0.5) + act_fit(act, 'photo', [p], None, rank))
                e = min(D, cur + max(L['last_scene_bars'] * B['bar'], L.get('photo_max_s', 8)))
                fin = _photo_scene([it], 'full' if not it.get('portrait') else 'blur', music_off + cur, music_off + e, tr, 'outro', g, rng, final=True)
                _tag(fin, [it]); used_p.add(it['id'])
                cur = e
            if fin is None:
                break
            fin['caption'] = TH.get('ending') if not short or n_caps < n_copy_max else None
            fin['act'] = act['id']
            fin['rep'] = rep_score(fin, hist, g)
            _commit_tr(trs, g, tr, music_off + fin['t0'])
            scenes.append(fin); hist.append(fin)
            break
        # ---- 몽타주(후렴 또는 '짧게 모은' 막)
        M = L['montage']
        want_m = bool((act.get('want') or {}).get('montage'))
        if ((label in M['sections'] or want_m) and montage_cool <= 0 and montages < M.get('max_per_film', 99) and len(left_p) >= M['min_shots']
                and (want_m or rng.random() < M['chance']) and remaining > 4 * B['bar'] and not short):
            n = rng.randint(M['min_shots'], min(M['max_shots'], len(left_p)))
            left_p.sort(key=lambda p: -act_fit(act, 'photo', [p], None, rank) - 0.2 * p.get('score', .5))
            shots = left_p[:n]
            shots.sort(key=_t)
            t = cur
            run1 = 0
            lim = sec['end'] if not want_m else act['t1']
            for k, it in enumerate(shots):
                nb = rng.choice(M['beats_per_shot'])
                if nb * beat < 1.0 and (sub1['n'] >= L.get('sub1s_max', 99) or run1 >= L.get('sub1s_run', 99)):
                    nb = max(nb, int(math.ceil(1.0 / beat)))
                e = _snap(grid_beat, t + nb * beat, lo=t + 0.3 * beat) or (t + nb * beat)
                if e >= lim - 0.05 and k >= M['min_shots'] - 1:
                    e = min(e, lim)
                tr = {'type': 'cut', 'd': 0.0} if k > 0 else _pick_transition(rng, g, th, label, hist, 'photo', now=music_off + t, st=trs, scale=scale, flashy_max=st_short)
                sc = _photo_scene([it], 'full' if not it.get('portrait') else 'blur', music_off + t, music_off + e, tr, label, g, rng, quick=True)
                _tag(sc, [it])
                sc['montage'] = True; sc['montage_inner'] = k > 0
                sc['caption'] = None; sc['act'] = act['id']
                sc['rep'] = rep_score(sc, hist, g) if k == 0 else 0.0
                if sc['dur'] < 1.0:
                    sub1['n'] += 1; run1 += 1
                else:
                    run1 = 0
                if k == 0:
                    _commit_tr(trs, g, tr, music_off + t)
                scenes.append(sc); hist.append(sc); used_p.add(it['id'])
                t = e
                if t >= lim - 0.05:
                    break
            e2 = _snap(grid_bar, t, lo=t - 0.01)
            if e2 and e2 > t and e2 - t < 2 * B['bar']:
                scenes[-1]['t1'] = _fr(music_off + e2); scenes[-1]['dur'] = _fr(scenes[-1]['t1'] - scenes[-1]['t0'])
                t = e2
            cur = t
            montage_cool = M.get('cool', 6)
            montages += 1
            continue
        montage_cool -= 1
        # ---- 후보 만들기
        cands = []
        pt, vt = screen_time('photo'), screen_time('video')
        share_p = pt / max(0.1, pt + vt) if g.get('ratio_by_screen_time') else \
            sum(1 for s in scenes if s['kind'] == 'photo') / max(1, len(scenes))
        lo_b, hi_b = L['photo_bars'].get(label, L['photo_bars']['verse'])
        land = [p for p in left_p if not p.get('portrait')]
        port = [p for p in left_p if p.get('portrait')]

        def near(lst, k=3):
            return sorted(lst, key=lambda p: -act_fit(act, 'photo', [p], None, rank) - 0.25 * p.get('score', .5) + 0.1 * rng.random())[:k]

        def photo_end(nbars, group=False):
            tgt = nbars * bar
            if band and not short:
                tgt = max(band[2], min(band[3], tgt))
            if group:
                tgt = max(tgt, L.get('photo_group_min_s', 0))
            tgt = min(tgt, L.get('photo_max_s', 99))
            tgt += cur
            grid = grid_bar if nbars >= 1 else grid_beat
            return _snap(grid, tgt, lo=cur + 0.9 * beat, hi=min(D, cur + max(3.5 * bar, L.get('photo_max_s', 8))))
        n_split3 = sum(1 for s in scenes if s['layout'] == 'split3')
        for nbars in sorted({lo_b, (lo_b + hi_b) / 2, hi_b}):
            for it in near(land, 2):
                e = photo_end(nbars, _who_ok('family', it.get('who')))
                if e and e > cur:
                    cands.append(('photo', 'full', [it], e))
            e = photo_end(nbars)
            if not e or e <= cur:
                continue
            if len(port) >= 3 and nbars >= 1 and n_split3 < g['layouts'].get('split3_max_per_film', 99):
                cands.append(('photo', 'split3', near(port, 3), photo_end(max(nbars, 2), True) or e))
            if len(port) >= 2 and nbars >= 1:
                cands.append(('photo', 'split2', near(port, 2), photo_end(nbars, True) or e))
            for it in near(port, 1):
                cands.append(('photo', 'blur', [it], e))
            if len(land) >= 2 and nbars >= 1 and len(land) > len(port):
                cands.append(('photo', 'split2', near(land, 2), photo_end(nbars, True) or e))
        for v in sorted(left_v, key=lambda v: -act_fit(act, 'video', [v['item']], v['seg'], rank) - 0.3 * v['seg']['score'])[:5]:
            sg = v['seg']
            voice = sg.get('sound') == 'voice'
            nat = sg['end'] - sg['start'] + ((pre + post) if voice else 0.0)
            vmax = L['video_voice_max_s'] if voice else L['video_s'][1]
            want = max(L['video_s'][0], min(vmax, nat))
            if voice:   # 문장을 끝까지 — 박자보다 말 우선(아스트라 1.3절)
                e = cur + min(vmax, nat)
                e = _snap(grid_beat, e, lo=e - 0.01, hi=e + beat) or e
            else:
                e = _snap(grid_beat, cur + want, lo=cur + min(L['video_s'][0], nat) * 0.9, hi=min(D, cur + min(vmax, nat) + 0.01))
            if not e:
                continue
            e = min(e, D)
            lay = 'blur' if v['item'].get('portrait') else 'full'
            cands.append(('video', lay, [v], e))
            if v['item'].get('portrait') and not voice:
                mates = [w for w in left_v if w is not v and w['item'].get('portrait') and w['item']['id'] != v['item']['id']]
                if mates:
                    cands.append(('video', 'split2', [v, mates[0]], _snap(grid_bar, cur + 2 * bar, lo=cur + 1.5, hi=cur + min(nat, mates[0]['seg']['end'] - mates[0]['seg']['start']) + 0.01) or e))
        if not cands:
            if photos:
                it = rng.choice(photos)
                cands.append(('photo', 'full' if not it.get('portrait') else 'blur', [it], photo_end(lo_b) or min(D, cur + bar)))
            elif vids:
                v = rng.choice(vids)
                cands.append(('video', 'blur' if v['item'].get('portrait') else 'full', [v], min(D, cur + L['video_s'][0])))
            else:
                break
        # ---- 점수
        best = None
        for kind, lay, src, e in cands:
            if e is None or e <= cur + 0.2:
                continue
            voice = kind == 'video' and src[0]['seg'].get('sound') == 'voice'
            tr = _pick_transition(rng, g, th, label, hist, kind, now=music_off + cur, st=trs, voice=voice, scale=scale, flashy_max=st_short)
            if first_music and music_off and not voice and trs['flashy_n'] == 0:
                tr = {'type': 'flash', 'd': g['transitions']['durations_s']['flash']}
            if (new_section or new_act) and tr['type'] == 'cut' and (label in ('bridge', 'outro') or act['role'] == '여운') \
                    and trs['count'].get('dissolve', 0) < max(1, int(round(g['transitions']['caps_per_150s'].get('dissolve', 4) * scale))):
                tr = {'type': 'dissolve', 'd': g['transitions']['durations_s']['dissolve']}
            if kind == 'photo':
                sc = _photo_scene([x for x in src], lay, music_off + cur, music_off + e, tr, label, g, rng,
                                  group=any(_who_ok('family', x.get('who')) for x in src), dry=True)
                its = src
                base = sum(x.get('score', .5) for x in src) / len(src)
                fit = act_fit(act, 'photo', src, None, rank)
            else:
                v = src[0]
                sc = _video_scene(v['item'], v['seg'], music_off + cur, music_off + e, tr, label, g,
                                  mate=(src[1] if len(src) > 1 else None), video_only=video_only,
                                  pad=(pre if v['seg'].get('sound') == 'voice' else 0.0), allow_mute=allow_mute)
                its = [v['item']]
                base = 0.5 * v['item'].get('score', .5) + 0.5 * min(1.0, v['seg']['score'])
                fit = act_fit(act, 'video', its, v['seg'], rank)
            _tag(sc, its)
            bal = 0.0
            if not video_only:
                gap = want_p - share_p
                if abs(gap) > tol * 0.5:
                    bal = gap * (4.0 if kind == 'photo' else -4.0)
                if kind == 'photo' and tail_run_s('photo') + sc['dur'] > g['run_limits_s']['photo_only'] and left_v:
                    bal -= 1.2
                if kind == 'video' and tail_run_s('video') + sc['dur'] > g['run_limits_s']['video_only'] and not voice and left_p:
                    bal -= 1.0
            rep = rep_score(sc, hist, g)
            units_left = max(1, len(left_p) + len(left_v))
            ideal = min(3 * B['bar'], max(0.5 * B['bar'], remaining / units_left))
            press = -0.6 * abs(math.log(max(0.2, sc['dur']) / ideal))
            total = base + bal + fit - 0.45 * rep + press + 0.15 * rng.random()
            if lay in ('split2', 'split3'):
                total += 0.12
            sc['rep'] = rep
            if best is None or total > best[0]:
                best = (total, sc, kind, src, lay, e, tr)
        if best is None:
            break
        _, sc, kind, src, lay, e, tr = best
        if kind == 'photo':   # 고른 뒤에 움직임 확정(후보마다 움직임 기록이 바뀌지 않게)
            sc = _photo_scene(src, lay, music_off + cur, music_off + e, tr, label, g, rng,
                              group=any(_who_ok('family', x.get('who')) for x in src))
            _tag(sc, src); sc['rep'] = best[1]['rep']
        _commit_tr(trs, g, tr, music_off + cur)
        it0 = src[0] if kind == 'photo' else src[0]['item']
        cap = None
        if first_music:
            cap = TH['title'] if not short else (copies[0] if copies else None)
            n_caps += 1
        elif new_act and copies and n_caps < n_copy_max and not short:
            k_ = acts.index(act)
            cap = copies[k_] if 0 < k_ < len(copies) and copies[k_] != TH['title'] else None
            if cap:
                n_caps += 1
        elif stid in ('time', 'growth', 'place') and not short and n_dates < 4 and hist:
            prev_t = hist[-1].get('_t')
            if prev_t is not None and abs(_t(it0).year - dt.datetime.fromtimestamp(prev_t).year) >= 1:
                cap = _season_year(it0); n_dates += 1
        sc['caption'] = cap
        sc['act'] = act['id']
        scenes.append(sc); hist.append(sc)
        for x in src:
            if kind == 'photo':
                used_p.add(x['id'])
            else:
                used_v.add(x['key']); used_clip_t.setdefault(x['item']['id'], []).append(x['seg']['start'])
        if sc['dur'] < 1.0:
            sub1['n'] += 1
        if kind == 'video' and (sc.get('sound') or {}).get('mode') not in (None, 'music') and 'music_db' in sc['sound'] and sc['sound']['music_db'] is None:
            off_s['s'] += sc['dur']
        cur = sc['t1'] - music_off
        first_music = False
    for i, s in enumerate(scenes):
        s['i'] = i
        s.pop('_t', None); s.pop('who1', None)
    total = scenes[-1]['t1'] if scenes else 0
    reps = [s.get('rep', 0) for s in scenes if not s.get('montage_inner')]
    kinds, trc = {}, {}
    for s in scenes:
        k = f"{s['kind']}/{s['layout']}"
        kinds[k] = kinds.get(k, 0) + 1
        trc[s['transition']['type']] = trc.get(s['transition']['type'], 0) + 1
    pt = sum(s['dur'] for s in scenes if s['kind'] == 'photo')
    whos = sorted({(it.get('who') or '') for it in items} - {''})
    t0 = min((_t(it) for it in items), default=dt.datetime(2000, 1, 1))
    min_sc = g['short']['min_scenes'] if short else g['min_scenes']
    min_s = g['short']['min_s'] if short else g['min_seconds']
    ok = len(scenes) >= min_sc and total >= min_s - 0.01
    flashy = set(g['transitions'].get('flashy', []))
    story_out = {'id': sid, 'name': SD['name'],
                 'acts': [{'id': a['id'], 'name': a['name'], 'role': a['role'], 't0': round(a['t0'] + music_off, 2), 't1': round(a['t1'] + music_off, 2),
                           'scenes': sum(1 for s in scenes if s.get('act') == a['id'])} for a in acts]}
    plan = {
        'concept': concept,
        'story': story_out,
        'film': film_id, 'mode': mode, 'theme': stid, 'theme_name': TH['name'], 'look': look_name,
        'title': TH['title'], 'grade': th['grade'], 'font': th['font'],
        'letterbox': th.get('letterbox', False), 'grammar': g.get('version'), 'stories': ST.get('version'), 'seed': seed, 'short': short,
        'music_brief': music_brief(stid, SD, concept, acts, D),
        'song': song, 'music_offset': round(music_off, 4), 'duration': round(total, 3), 'scope': scope,
        'ok': ok, 'reason': None if ok else f'장면 {len(scenes)}개·{total:.1f}초 — 최소 {min_sc}개·{min_s}초 못 채움',
        'opening': (scenes[0].get('seg_sound') or 'video') if scenes and scenes[0].get('cold_open') else (scenes[0]['kind'] if scenes else None),
        'ending': (scenes[-1]['kind'] + '/' + (scenes[-1].get('move') or scenes[-1].get('seg_sound') or '')) if scenes else None,
        'stats': {'scenes': len(scenes), 'photo_share': round(sum(1 for s in scenes if s['kind'] == 'photo') / max(1, len(scenes)), 2),
                  'photo_time_share': round(pt / max(0.1, total), 2), 'target_photo_time_share': want_p,
                  'layouts': kinds, 'transitions': trc, 'cut_share': round(trc.get('cut', 0) / max(1, len(scenes)), 2),
                  'flashy': sum(v for k, v in trc.items() if k in flashy), 'sub1s': sum(1 for s in scenes if s['dur'] < 1.0),
                  'still_photos': sum(1 for s in scenes if s.get('move') == 'still'),
                  'captions': sum(1 for s in scenes if s.get('caption')),
                  'music_off_s': round(sum(s['dur'] for s in scenes if (s.get('sound') or {}).get('mode') not in (None, 'music') and (s.get('sound') or {}).get('music_db', 0) is None), 1),
                  'rep_mean': round(sum(reps) / max(1, len(reps)), 3), 'rep_max': max(reps or [0]),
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


MOVES = ('still', 'zin', 'zout', 'pan_l', 'pan_r', 'rise')
_last_move = {'m': None, 'run': 0}


def _photo_scene(its, layout, t0, t1, tr, label, g, rng, quick=False, group=False, final=False, dry=False):
    """사진 움직임(아스트라 1.6절): 정지 35%·느린 확대 20%·느린 축소 10%·좌우/위 이동 10%. 같은 움직임 연속 2번까지,
    단체 사진은 정지 쪽으로, 해상도가 모자라면 확대하지 않음. dry=True면 후보 평가용(움직임 기록을 안 바꿈)."""
    K = g['kenburns']
    wts = dict(K.get('motion_weights') or {m: 1.0 for m in MOVES[1:]})
    if group:
        wts['still'] = wts.get('still', 0) * K.get('group_still_boost', 1.0)
    if layout in ('split2', 'split3'):
        wts = {'still': 0.5, 'zin': 0.5}
    small = any(min(it.get('w') or 9999, it.get('h') or 9999) < 1150 for it in its)
    if small:
        wts = {'still': 1.0}
    if _last_move['m'] in wts and _last_move['run'] >= K.get('same_move_run_max', 1):
        wts[_last_move['m']] = 0.0
    tot = sum(wts.values()) or 1.0
    x, acc, mv = rng.random() * tot, 0.0, 'still'
    for k, v in wts.items():
        acc += v
        if x <= acc:
            mv = k
            break
    pmin, pmax = K.get('pan', [0.03, 0.06]) if isinstance(K.get('pan'), list) else (K['pan'] / 2, K['pan'])
    p = rng.uniform(pmin, pmax)
    if final:
        mv = 'zout'
    if mv == 'still':
        z0 = z1 = 1.0; c0 = c1 = (.5, .5)
    elif mv == 'zin':
        z0, z1 = K.get('zin', [1.0, 1.06]); c0, c1 = (.5, .5), (.5 + rng.uniform(-p, p) / 2, .5 + rng.uniform(-p, p) / 2)
    elif mv == 'zout':
        z0, z1 = K.get('zout', [1.07, 1.0]); c0, c1 = (.5 + rng.uniform(-p, p) / 2, .47), (.5, .5)
    elif mv in ('pan_l', 'pan_r'):
        s_ = -1 if mv == 'pan_l' else 1
        z0 = z1 = K.get('pan_zoom', 1.08)
        c0, c1 = (.5 - s_ * p, .5), (.5 + s_ * p, .5)
    else:
        z0 = z1 = K.get('pan_zoom', 1.08)
        c0, c1 = (.5, .5 + p), (.5, .5 - p)
    if quick:
        z0, z1 = 1.0, 1.04
        c0 = c1 = (.5, .5)
        mv = 'zin'
    if not dry:
        _last_move['run'] = _last_move['run'] + 1 if mv == _last_move['m'] else 1
        _last_move['m'] = mv
    t0, t1 = _fr(t0), _fr(t1)
    return {'kind': 'photo', 'layout': layout, 'src': [it['path'] for it in its], 'ids': [it['id'] for it in its],
            't0': t0, 't1': t1, 'dur': _fr(t1 - t0), 'section': label, 'transition': tr,
            'kb': {'z0': round(z0, 3), 'z1': round(z1, 3), 'c0': [round(c, 3) for c in c0], 'c1': [round(c, 3) for c in c1]},
            'punch': tr['type'] == 'zoom', 'motion_cls': mv, 'move': mv,
            'sound': {'mode': 'music'}, 'caption': None}


def _duck(g, key):
    S = g['sound']
    d = (S.get('duck') or {}).get(key)
    if d:
        return dict(d)
    return {'music_db': S.get('voice_music_db') if key.startswith('voice') else None, 'orig_db': S.get(f'{key}_orig_db', S['ambient_orig_db'])}


def _video_scene(it, sg, t0, t1, tr, label, g, cold=False, mate=None, video_only=False, pad=0.0, allow_mute=True):
    S = g['sound']
    t0, t1 = _fr(t0), _fr(t1)
    d = _fr(t1 - t0)
    nat = sg['end'] - sg['start']
    # 구간 안에서 가운데 쪽으로(말소리면 말 시작 0.35초 전부터 — 문장 머리를 살림)
    off = -pad if sg.get('sound') == 'voice' or cold else max(0.0, (nat - d) / 2)
    speed = 1.0
    ramp = tr['type'] == 'ramp'
    snd = sg.get('sound', 'ambient')
    hr = sg.get('human_ratio', 0)
    off_ratio = S.get('video_only_voice_off_ratio', S['voice_music_off_ratio']) if video_only else S['voice_music_off_ratio']
    if ramp:
        sound = {'mode': 'music'}
    else:
        if cold or (snd == 'voice' and hr >= off_ratio and allow_mute):
            key = 'voice_main'
        elif snd == 'voice':
            key = 'voice_short'
        elif sg.get('laugh'):
            key = 'laugh'
        else:
            key = snd if snd in (S.get('duck') or {}) else 'ambient'
        dk = _duck(g, key)
        mode = 'voice' if key.startswith('voice') or key == 'laugh' else snd
        if video_only and mode != 'voice' and dk.get('music_db') is not None:
            dk['music_db'] = min(dk['music_db'], S.get('video_only_music_db', dk['music_db']))
            dk['orig_db'] = max(dk.get('orig_db', -20), -12)
        sound = {'mode': mode, 'key': key, **dk}
    src_len = d if not ramp else d * 0.6 + d * 0.4 * 0.5
    ss = max(0.0, sg['start'] + off)
    dur_all = it.get('duration', (it.get('analysis') or {}).get('duration', 1e9))
    if ss + src_len > dur_all:
        ss = max(0.0, dur_all - src_len)
    sc = {'kind': 'video', 'layout': ('split2' if mate else ('blur' if it.get('portrait') else 'full')),
          'src': [it['path']] + ([mate['item']['path']] if mate else []), 'ids': [it['id']] + ([mate['item']['id']] if mate else []),
          'ss': [round(ss, 3)] + ([round(mate['seg']['start'], 3)] if mate else []),
          'hdr': bool((it.get('analysis') or {}).get('hdr') or it.get('hdr')),
          't0': t0, 't1': t1, 'dur': d, 'section': label, 'transition': tr, 'speed': speed,
          'ramp': {'slow_from': 0.6, 'factor': 0.5} if ramp else None, 'punch': tr['type'] == 'zoom',
          'motion_cls': _motion_cls(sg.get('motion')), 'sound': sound, 'seg_sound': snd, 'cold_open': cold, 'caption': None}
    return sc


def pick_cold_open(items, avoid=None):
    """콜드 오픈: 사람 소리가 가장 차 있는 영상 구간(없으면 점수 가장 높은 영상 구간). avoid=직전 편 도입 소리(같은 도입 연속 피함)."""
    best = None
    for it in items:
        for j, s in enumerate(_segments(it)):
            sc = s['score'] + (1.0 if s.get('sound') == 'voice' else 0.3 if s.get('sound') == 'loud' else 0)
            if avoid and s.get('sound') == avoid:
                sc -= 0.8
            if best is None or sc > best[0]:
                best = (sc, {'item': it, 'seg': s, 'key': f"{it['id']}#{j}"})
    return best[1] if best else None


def estimate_target(items, g, song_len=None, short=False, mode='photo_mix'):
    """재료로 채울 수 있는 길이(90~240초). 영상은 클립마다 쓸 수 있는 횟수까지만 센다."""
    if short:
        return float(g['short'].get('target_s', g['short']['max_s'] - 6))
    n_p = 0 if mode == 'video_only' else sum(1 for it in items if it['kind'] == 'photo')
    R = g['repetition']

    def uses(it):
        d_ = it.get('duration') or (it.get('analysis') or {}).get('duration') or 0
        if mode == 'video_only':
            return R.get('video_only_item_max_uses', 3)
        return R.get('long_video_max_uses', 2) if d_ >= R.get('long_video_s', 60) else R.get('video_item_max_uses', 99)
    n_v = sum(min(len(_segments(it)), uses(it)) for it in items if it['kind'] == 'video')
    # 사진은 분할 화면에 2~3장씩도 들어가므로 1장당 약 2.4초, 영상 구간은 말소리 덕에 약 5.5초
    est = n_p * 2.4 + n_v * 5.5
    hi = min(song_len * 1.6 if song_len else 240, 240)
    return float(max(g['min_seconds'], min(est, hi)))


if __name__ == '__main__':
    import argparse, sys
    ap = argparse.ArgumentParser()
    ap.add_argument('items'); ap.add_argument('beats'); ap.add_argument('--theme', default='warm_film', help='보이는 모양(LOOKS)')
    ap.add_argument('--story-theme', default='daily', help='time|growth|place|joy|daily 또는 시간·성장·장소·기쁨·일상')
    ap.add_argument('--story'); ap.add_argument('--mode', default='photo_mix', choices=['photo_mix', 'video_only'])
    ap.add_argument('--target', type=float); ap.add_argument('--grammar'); ap.add_argument('--seed', type=int, default=0)
    a = ap.parse_args()
    its = load_json(a.items)
    its = its['items'] if isinstance(its, dict) else its
    p = build(its, load_json(a.beats), a.theme, load_grammar(a.grammar), a.target, a.seed, cold_open=pick_cold_open(its),
              mode=a.mode, story_theme=a.story_theme, story=a.story)
    json.dump(p, sys.stdout, ensure_ascii=False, indent=1)
