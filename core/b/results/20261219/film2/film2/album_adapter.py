"""album_adapter.py — 앨범 서버 자료(테이크아웃 zip + index.jsonl + quality.json + skip.json) → film2 한 편.

  python3 -m film2.album_adapter --theme 기쁨 --mode photo_mix --out /srv/album/www/films/w/2026-W52.mp4 \
      --music /srv/album/film/songs/2026-W52.mp3 --work /srv/album/film --zips /srv/album/drive \
      --index /srv/album/out/index.jsonl --quality /srv/album/out/quality.json \
      --skip /srv/album/out/films/2026-W52.skip.json /srv/album/out/film_skip.json [--min-scenes 24 --min-sec 90]
  python3 -m film2.album_adapter ... --short-json /srv/album/www/films/today.json     # '오늘의 한 장' 추억 재생 순서만
  python3 -m film2.album_adapter --analyze-only --until 06:00 --work … --zips … --index … --quality …  # 밤 분석(캐시만 채움)

하는 일
 1. index.jsonl 읽기 — 사진 {z, p, id, t(초), lat, lng, who[]}, 영상 {id, video:true, dur, src, path, t, who}.
 2. 고르기 — 지금 앨범과 같은 기준: 가족 얼굴 확인(who가 비지 않음 또는 quality의 가족 표시)·점수 45 미만 제외·skip(편 skip.json +
    공통 film_skip.json, 사진 id 또는 'zip이름/zip안경로'·'zip안경로'). --album-code 로 앨범 코드 폴더를 주면 그 film.py의
    candidates()·week_theme()을 불러 쓰고(인자 이름을 보고 맞춰 넘김), 안 되면 아래 테마별 기본 고르기로 돈다(보고서 album_hook에 까닭).
 3. 영상 분석 — zip 안 영상을 작업폴더 tmp에 4MB씩 흘려 꺼내(메모리에 통째로 안 올림) analyze → id별 JSON 캐시
    (<work>/analysis/<id>.json). 한 번 본 영상은 다시 꺼내지 않는다. 걸린 시간은 <work>/analysis/_timing.jsonl.
 4. 계획(plan.build) → 쓴 사진·영상만 <work>/media/<film>/ 에 꺼냄 → 렌더 → <out>, <out>.json(앱 '장면 고르기'),
    접촉 시트·소리 그래프(<work>/<film>/) → 꺼낸 원본 지움.
가족 자료는 서버 밖으로 나가지 않는다(이 코드는 로컬 파일만 읽고 씀).
"""
import argparse, datetime as dt, inspect, json, os, shutil, sys, time, zipfile, importlib.util

from . import plan as P
from .analyze import analyze
from .common import load_json, save_json, peak_rss_mb
from .film import make_film, render_film

KST = dt.timezone(dt.timedelta(hours=9))
CHUNK = 4 * 1024 * 1024
PHOTO_EXT = ('.jpg', '.jpeg', '.png', '.heic', '.heif', '.webp')


# ---------------- 읽기 ----------------
def load_index(path):
    out = []
    with open(path, encoding='utf8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def load_quality(path):
    """{id: 62} | {id: {score|s|q, family|fam|faces}} | {"items": {...}} | [{id, score}] 모두 받음 → {id: {'score', 'family'}}."""
    q = load_json(path, {}) if path else {}
    if isinstance(q, dict) and isinstance(q.get('items'), (dict, list)):
        q = q['items']
    out = {}
    rows = q.items() if isinstance(q, dict) else ((r.get('id'), r) for r in q if isinstance(r, dict))
    for k, v in rows:
        if k is None:
            continue
        if isinstance(v, (int, float)):
            out[str(k)] = {'score': float(v), 'family': None}
        elif isinstance(v, dict):
            sc = next((v[x] for x in ('score', 's', 'q', 'quality') if isinstance(v.get(x), (int, float))), None)
            fam = next((v[x] for x in ('family', 'fam', 'faces', 'family_faces') if x in v), None)
            out[str(k)] = {'score': None if sc is None else float(sc), 'family': (bool(fam) if fam is not None else None)}
    return out


def load_skips(paths):
    s = set()
    for p in paths or []:
        j = load_json(p, [])
        if isinstance(j, dict):
            j = j.get('skip') or j.get('ids') or j.get('items') or []
        for x in j:
            if isinstance(x, dict):
                x = x.get('id') or x.get('p') or x.get('path')
            if x:
                s.add(str(x))
    return s


def _who(lst):
    lst = [w for w in (lst or []) if w]
    kids = [w for w in ('첫째', '둘째') if w in lst]
    if len(kids) == 2:
        return '첫째·둘째'
    if kids and len(lst) > 1:
        return '가족'
    if kids:
        return kids[0]
    return '가족' if lst else ''


def norm(rec, zips_dir):
    """index 레코드 → film2 재료(경로는 아직 zip 안)."""
    video = bool(rec.get('video')) or rec.get('kind') == 'video'
    z = rec.get('z') or rec.get('src')
    inner = rec.get('p') or rec.get('path')
    if not inner:
        return None
    direct = inner if os.path.isabs(inner) and os.path.exists(inner) else None
    zp = None
    if not direct:
        if not z:
            return None
        zp = z if os.path.isabs(z) else os.path.join(zips_dir, z)
    t = rec.get('t')
    try:
        tt = dt.datetime.fromtimestamp(float(t), KST) if isinstance(t, (int, float)) or str(t).replace('.', '', 1).isdigit() \
            else dt.datetime.fromisoformat(str(t)[:19])
    except Exception:
        tt = dt.datetime(2000, 1, 1)
    who_l = rec.get('who') if isinstance(rec.get('who'), list) else ([rec['who']] if rec.get('who') else [])
    return {'id': str(rec['id']), 'kind': 'video' if video else 'photo', 'zip': zp, 'inner': inner, 'direct': direct,
            'z': z, 't': tt.strftime('%Y-%m-%dT%H:%M:%S'), 'ts': tt.timestamp(), 'who': _who(who_l), 'who_list': who_l,
            'lat': rec.get('lat'), 'lng': rec.get('lng') if rec.get('lng') is not None else rec.get('lon'),
            'dur': rec.get('dur'), 'path': None}


def is_skipped(it, skips):
    keys = {it['id'], it['inner'], f"{it.get('z')}/{it['inner']}", os.path.basename(it['inner'])}
    return bool(keys & skips)


def family_ok(it, q):
    qq = q.get(it['id']) or {}
    if qq.get('family') is not None:
        return bool(qq['family'])
    return bool(it['who_list'])


# ---------------- zip에서 꺼내기(흘려 쓰기) ----------------
def extract(it, dst_dir):
    """zip 안 파일 하나를 4MB씩 흘려 dst_dir에 꺼냄(1GB 넘는 영상도 메모리 그대로). 돌려줌: 경로."""
    if it.get('direct'):
        return it['direct']
    os.makedirs(dst_dir, exist_ok=True)
    ext = os.path.splitext(it['inner'])[1].lower() or ('.mp4' if it['kind'] == 'video' else '.jpg')
    out = os.path.join(dst_dir, f"{it['id']}{ext}")
    if os.path.exists(out):
        return out
    tmp = out + '.part'
    with zipfile.ZipFile(it['zip']) as zf, zf.open(it['inner']) as src, open(tmp, 'wb') as dst:
        shutil.copyfileobj(src, dst, CHUNK)
    os.replace(tmp, out)
    return out


def photo_size(it, meta):
    """사진 크기·세로 여부 — zip 안에서 머리만 읽음(캐시)."""
    m = meta.get(it['id'])
    if m:
        return m
    try:
        from PIL import Image, ImageOps
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
        except Exception:
            pass
        if it.get('direct'):
            with Image.open(it['direct']) as im:
                ex, (w, h) = im.getexif(), im.size
        else:
            with zipfile.ZipFile(it['zip']) as zf, zf.open(it['inner']) as f, Image.open(f) as im:
                ex, (w, h) = im.getexif(), im.size
        if ex and ex.get(0x0112) in (5, 6, 7, 8):
            w, h = h, w
        m = {'w': w, 'h': h}
    except Exception:
        m = {'w': None, 'h': None}
    meta[it['id']] = m
    return m


# ---------------- 앨범 코드(film.py) 갈고리 ----------------
def album_hook(code_dir):
    if not code_dir:
        return None, 'album-code 없음(기본 고르기)'
    p = os.path.join(code_dir, 'film.py')
    if not os.path.exists(p):
        p = os.path.join(code_dir, 'album', 'film.py')
    if not os.path.exists(p):
        return None, f'film.py 없음: {code_dir}'
    try:
        sys.path.insert(0, os.path.dirname(p))
        spec = importlib.util.spec_from_file_location('album_film', p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod, 'ok'
    except Exception as e:
        return None, f'film.py 불러오기 실패: {e}'


def _call(fn, avail):
    """함수 인자 이름을 보고 아는 것만 넘김(앨범 film.py 쪽 인자 이름을 몰라도 붙게)."""
    sig = inspect.signature(fn)
    kw = {k: v for k, v in avail.items() if k in sig.parameters}
    return fn(**kw)


# ---------------- 테마별 기본 고르기 ----------------
def _cell(it):
    if it.get('lat') is None or it.get('lng') is None:
        return None
    return (round(float(it['lat']), 2), round(float(it['lng']), 2))


def _doy_gap(t, a):
    d = abs(dt.datetime.fromisoformat(t[:19]).timetuple().tm_yday - a.timetuple().tm_yday)
    return min(d, 366 - d)


def pick_pool(items, theme, anchor, who=None, photo_cap=160, video_cap=48):
    """앨범 film.py가 없을 때의 고르기. 테마마다 '이야기가 되는 묶음'을 만든다(시간순 한 주가 아니라)."""
    th = P.theme_id(theme)
    a = anchor
    cells = {}
    for it in items:
        c = _cell(it)
        if c:
            cells[c] = cells.get(c, 0) + 1
    home = max(cells, key=cells.get) if cells else None
    why = ''
    if th == 'time':   # 같은 철 다른 해: 기준일 앞뒤 날짜를 해마다
        for win in (10, 20, 45):
            sel = [it for it in items if _doy_gap(it['t'], a) <= win]
            if len({it['t'][:4] for it in sel}) >= 2 and len(sel) >= 40:
                break
        why = f'해마다 {a.month}월 {a.day}일 앞뒤 {win}일'
    elif th == 'growth':
        kid = who or ('첫째' if a.isocalendar()[1] % 2 == 0 else '둘째')
        sel = [it for it in items if kid in it['who_list'] or kid in it['who']]
        why = f'{kid}가 나온 것, 해마다 고르게'
    elif th == 'place':
        cand = {}
        for it in items:
            c = _cell(it)
            if c and c != home:
                cand.setdefault(c, set()).add(it['t'][:4])
        best = max(cand, key=lambda c: (len(cand[c]), cells[c])) if cand else None
        sel = [it for it in items if best and _cell(it) and abs(_cell(it)[0] - best[0]) <= 0.011 and abs(_cell(it)[1] - best[1]) <= 0.011]
        why = f'집이 아닌 곳 중 가장 여러 해 간 곳({len(cand.get(best, []))}해)' if best else '위치 없음'
        if len(sel) < 30:
            sel, why = items, why + ' — 모자라 전체'
    elif th == 'joy':
        sel = [it for it in items if it['kind'] == 'video' or len(it['who_list']) >= 2 or it['who'] in ('첫째·둘째', '가족')]
        why = '함께 나온 사진 + 영상'
    elif th == 'all':
        sel, why = items, '전체'
    else:   # daily
        sel = [it for it in items if home is None or _cell(it) in (None, home)]
        why = '집 근처·위치 없는 평범한 날'
    photos = sorted([it for it in sel if it['kind'] == 'photo'], key=lambda x: -x.get('score', .5))
    vids = sorted([it for it in sel if it['kind'] == 'video'], key=lambda x: -x.get('score', .5))
    # 해마다 고르게(한 해가 다 차지하지 않게)
    def spread(lst, cap):
        by = {}
        for it in lst:
            by.setdefault(it['t'][:4], []).append(it)
        out, k = [], 0
        while len(out) < cap and any(by.values()):
            for y in sorted(by):
                if by[y]:
                    out.append(by[y].pop(0))
                    if len(out) >= cap:
                        break
            k += 1
        return out
    return spread(photos, photo_cap) + spread(vids, video_cap), why


# ---------------- 영상 분석(캐시) ----------------
def analyze_cached(it, work, yunet=None):
    cdir = os.path.join(work, 'analysis')
    cp = os.path.join(cdir, f"{it['id']}.json")
    a = load_json(cp)
    if a is not None:
        return a, False
    t0 = time.time()
    path = extract(it, os.path.join(work, 'tmp'))
    t1 = time.time()
    try:
        a = analyze(path, yunet)
    finally:
        if not it.get('direct'):
            try:
                os.remove(path)
            except OSError:
                pass
    a.pop('blocks', None)
    a.pop('path', None)
    save_json(a, cp)
    with open(os.path.join(cdir, '_timing.jsonl'), 'a', encoding='utf8') as f:
        f.write(json.dumps({'id': it['id'], 'dur': a['duration'], 'w': a['width'], 'h': a['height'], 'codec': a.get('codec'),
                            'extract_s': round(t1 - t0, 2), 'analyze_s': round(time.time() - t1, 2), 'at': time.time()}) + '\n')
    return a, True


def night_estimate(work, hours=5.0):
    rows = []
    p = os.path.join(work, 'analysis', '_timing.jsonl')
    if os.path.exists(p):
        rows = [json.loads(x) for x in open(p, encoding='utf8') if x.strip()]
    if not rows:
        return None
    per_s = sum(r['extract_s'] + r['analyze_s'] for r in rows) / max(1e-6, sum(r['dur'] for r in rows))
    return {'measured_clips': len(rows), 'cost_s_per_clip_s': round(per_s, 3),
            'clips_per_night_at_avg_30s': int(hours * 3600 / max(1e-6, per_s * 30)),
            'clips_per_night_at_avg_60s': int(hours * 3600 / max(1e-6, per_s * 60))}


# ---------------- 재료 ----------------
def gather(a):
    recs = load_index(a.index)
    q = load_quality(a.quality)
    skips = load_skips(a.skip)
    meta_p = os.path.join(a.work, 'photo_meta.json')
    meta = load_json(meta_p, {})
    items, drop = [], {'skip': 0, 'family': 0, 'score': 0, 'bad': 0}
    for r in recs:
        it = norm(r, a.zips)
        if it is None:
            drop['bad'] += 1
            continue
        if is_skipped(it, skips):
            drop['skip'] += 1
            continue
        if not family_ok(it, q):
            drop['family'] += 1
            continue
        sc = (q.get(it['id']) or {}).get('score')
        if it['kind'] == 'photo':
            if sc is None and not a.allow_unscored:
                drop['score'] += 1
                continue
            if sc is not None and sc < a.min_score:
                drop['score'] += 1
                continue
        elif sc is not None and sc < a.min_score:
            drop['score'] += 1
            continue
        it['score'] = round((sc if sc is not None else 60.0) / 100.0, 3)
        items.append(it)
    return items, q, meta, meta_p, drop


def to_film_items(pool, a, meta):
    out = []
    for it in pool:
        x = {k: it[k] for k in ('id', 'kind', 't', 'who', 'score')}
        x['path'] = f"zip:{it['id']}"   # 렌더 직전에 꺼낸 경로로 바꿈
        if it['kind'] == 'photo':
            m = photo_size(it, meta)
            x['w'], x['h'] = m['w'], m['h']
            x['portrait'] = bool(m['h'] and m['w'] and m['h'] > m['w'])
        else:
            an, _ = analyze_cached(it, a.work, a.yunet)
            x['analysis'] = an
            x['duration'] = an['duration']
            x['portrait'] = an['portrait']
            x['hdr'] = an.get('hdr')
        out.append(x)
    return out


def materialize(plan, by_id, media_dir):
    """계획에 쓴 원본만 꺼내 경로를 바꿈."""
    need = {}
    for sc in plan['scenes']:
        for i in sc.get('ids', []):
            need[i] = None
    for i in need:
        need[i] = extract(by_id[i], media_dir)
    for sc in plan['scenes']:
        sc['src'] = [need[i] for i in sc['ids']]
    return need


def scene_list(plan, made, kind='w'):
    """앱 '장면 고르기'가 읽는 형식 {kind,title,made,scenes:[{id,cap}]} + concept·story(그리고 장면마다 종류·시각·막)."""
    sc_out = []
    for sc in plan['scenes']:
        for j, i in enumerate(sc['ids']):
            row = {'id': i, 'cap': sc.get('caption') if j == 0 else None, 'kind': sc['kind'], 'layout': sc['layout'],
                   't0': sc['t0'], 't1': sc['t1'], 'act': sc.get('act')}
            if sc['kind'] == 'video':
                ss = sc['ss'][j] if j < len(sc['ss']) else sc['ss'][0]
                row['seg'] = [round(ss, 2), round(ss + sc['dur'], 2)]
            sc_out.append(row)
    return {'kind': kind, 'title': plan['title'], 'made': made, 'engine': 'film2', 'mode': plan.get('mode'),
            'theme': plan.get('theme'), 'concept': plan['concept'], 'story': plan['story'], 'duration': plan['duration'],
            'music_brief': plan.get('music_brief'), 'scenes': sc_out}


def short_json(items, theme, story=None, n_min=24, n_max=40, g=None, seed=0):
    """'오늘의 한 장' 추억 재생: 사진만 이야기 순서로(막마다 그 막에 맞는 사진, 막 안에서는 시간순)."""
    g = g or P.load_grammar()
    ST = P.load_stories()
    stid = P.theme_id(theme)
    sid = story or P.choose_story(stid, stories=ST, seed=seed)
    SD = ST['stories'][sid]
    TH = ST['themes'][stid]
    photos = [it for it in items if it['kind'] == 'photo']
    if len(photos) < n_min:
        return {'kind': 'short', 'ok': False, 'reason': f'사진 {len(photos)}장 < 최소 {n_min}장'}
    N = min(n_max, len(photos))
    order = sorted(photos, key=P._t)
    rank = {it['id']: i / max(1, len(order) - 1) for i, it in enumerate(order)}
    tot = sum(x['share'] for x in SD['acts'])
    left = list(photos)
    scenes, ps = [], g.get('short_json', {}).get('photo_s', [2.5, 4.5])
    for k, act in enumerate(SD['acts']):
        n = N - len(scenes) if k == len(SD['acts']) - 1 else max(2, int(round(act['share'] / tot * N)))
        left.sort(key=lambda p: -(P.act_fit(act, 'photo', [p], None, rank) + 0.3 * p.get('score', .5)))
        pick = sorted(left[:n], key=P._t)
        left = left[n:]
        for j, p in enumerate(pick):
            cap = None
            if j == 0:
                cap = TH['title'] if k == 0 else (TH['copies'][(k - 1) % len(TH['copies'])] if k < len(SD['acts']) - 1 else None)
            if k == len(SD['acts']) - 1 and j == len(pick) - 1:
                cap = TH.get('ending')
            # 막 끝 사진은 길게, 단체 사진은 얼굴 볼 시간, 나머지는 점수에 따라 조금씩 다르게(같은 길이 되풀이 막기)
            d = ps[1] if j == len(pick) - 1 else (ps[0] + (ps[1] - ps[0]) * (0.55 if _fam(p) else 0.15 + 0.3 * p.get('score', .5)))
            scenes.append({'id': p['id'], 'cap': cap, 'act': act['id'], 'dur': round(d, 2)})
    return {'kind': 'short', 'ok': True, 'title': TH['title'], 'theme': stid, 'concept': TH['concept'],
            'story': {'id': sid, 'name': SD['name'], 'acts': [{'id': x['id'], 'name': x['name'], 'role': x['role']} for x in SD['acts']]},
            'scenes': scenes}


def _fam(p):
    return P._who_ok('family', p.get('who'))


# ---------------- 명령 ----------------
def main(argv=None):
    ap = argparse.ArgumentParser(description='앨범 서버 자료 → film2 한 편')
    ap.add_argument('--theme', default='auto', help='시간|성장|장소|기쁨|일상 (time|growth|place|joy|daily) 또는 auto(앨범 week_theme)')
    ap.add_argument('--mode', default='photo_mix', choices=['photo_mix', 'video_only'])
    ap.add_argument('--out', help='결과 mp4 경로(옆에 <mp4>.json)')
    ap.add_argument('--music', help='이번 편 곡(mp3/wav)')
    ap.add_argument('--work', required=True, help='작업 폴더(분석 캐시·곡 기록·임시)')
    ap.add_argument('--zips', required=True, help='테이크아웃 zip 폴더')
    ap.add_argument('--index', required=True); ap.add_argument('--quality')
    ap.add_argument('--skip', nargs='*', default=[], help='편 skip.json + 공통 film_skip.json')
    ap.add_argument('--min-scenes', type=int, default=24); ap.add_argument('--min-sec', type=float, default=90)
    ap.add_argument('--min-score', type=float, default=45); ap.add_argument('--allow-unscored', action='store_true')
    ap.add_argument('--anchor', help='기준 날짜 YYYY-MM-DD(기본 오늘 KST)'); ap.add_argument('--who', help='성장 편의 아이(첫째|둘째)')
    ap.add_argument('--story'); ap.add_argument('--look', help='보이는 모양(warm_film·pop_energy·quiet_diary·documentary·cinema)')
    ap.add_argument('--film-id'); ap.add_argument('--seed', type=int)
    ap.add_argument('--log', help='곡·편 기록(기본 <work>/music_log.json — 한 곳에 고정)')
    ap.add_argument('--yunet', help='face_detection_yunet_2023mar.onnx 경로(없으면 얼굴 점수 없이)')
    ap.add_argument('--album-code', help='앨범 코드 폴더(film.py의 candidates·week_theme을 씀)')
    ap.add_argument('--photo-cap', type=int, default=160); ap.add_argument('--video-cap', type=int, default=48)
    ap.add_argument('--short-json', help="'오늘의 한 장' 추억 재생 순서 JSON만 쓰고 끝(렌더 안 함)")
    ap.add_argument('--analyze-only', action='store_true', help='영상 분석 캐시만 채움(밤 01~06시용)')
    ap.add_argument('--until', help='--analyze-only 멈출 시각 HH:MM(KST)')
    ap.add_argument('--size', default='1920x1080')
    a = ap.parse_args(argv)
    T0 = time.time()
    os.makedirs(a.work, exist_ok=True)
    rep = {'started': dt.datetime.now(KST).isoformat(timespec='seconds'), 'phases': {}}
    items, q, meta, meta_p, drop = gather(a)
    rep['index'] = {'kept': len(items), 'dropped': drop, 'photos': sum(1 for i in items if i['kind'] == 'photo'),
                    'videos': sum(1 for i in items if i['kind'] == 'video')}
    rep['phases']['gather_s'] = round(time.time() - T0, 1)
    if a.analyze_only:
        stop = None
        if a.until:
            hh, mm = map(int, a.until.split(':'))
            now = dt.datetime.now(KST)
            stop = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if stop <= now:
                stop += dt.timedelta(days=1)
        n_new = 0
        for it in sorted((i for i in items if i['kind'] == 'video'), key=lambda x: -x['ts']):
            if stop and dt.datetime.now(KST) >= stop:
                break
            _, new = analyze_cached(it, a.work, a.yunet)
            n_new += int(new)
        rep.update({'analyzed_new': n_new, 'night': night_estimate(a.work), 'wall_s': round(time.time() - T0, 1)})
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        return rep
    anchor = dt.datetime.fromisoformat(a.anchor) if a.anchor else dt.datetime.now(KST).replace(tzinfo=None)
    mod, hook = album_hook(a.album_code)
    theme = a.theme
    if theme == 'auto':
        theme = None
        if mod is not None and hasattr(mod, 'week_theme'):
            try:
                theme = P.theme_id(str(_call(mod.week_theme, {'date': anchor.date(), 'day': anchor.date(), 'anchor': anchor, 'today': anchor.date()})))
            except Exception as e:
                hook = f'week_theme 실패: {e}'
        theme = theme if theme in P.load_stories()['themes'] else ['time', 'growth', 'place', 'joy', 'daily'][anchor.isocalendar()[1] % 5]
    theme = P.theme_id(theme)
    pool, why = None, ''
    if mod is not None and hasattr(mod, 'candidates'):
        try:
            got = _call(mod.candidates, {'theme': theme, 'week_theme': theme, 'anchor': anchor, 'date': anchor.date(),
                                         'index': a.index, 'index_path': a.index, 'quality': a.quality, 'quality_path': a.quality,
                                         'skip': a.skip, 'skips': a.skip, 'zips': a.zips, 'zip_dir': a.zips})
            ids = {str(r.get('id') if isinstance(r, dict) else r) for r in (got or [])}
            pool = [it for it in items if it['id'] in ids or it['kind'] == 'video']
            why = f'앨범 candidates() {len(ids)}개 + 영상'
            hook = 'ok: candidates()'
        except Exception as e:
            hook = f'candidates() 실패 → 기본 고르기: {e}'
    if pool is None:
        pool, why = pick_pool(items, theme, anchor, a.who, a.photo_cap, a.video_cap)
    rep['album_hook'] = hook
    rep['pool'] = {'why': why, 'photos': sum(1 for i in pool if i['kind'] == 'photo'), 'videos': sum(1 for i in pool if i['kind'] == 'video')}
    t1 = time.time()
    fitems = to_film_items(pool, a, meta)
    g0 = P.load_grammar()
    uses = g0['repetition'].get('video_only_item_max_uses', 3) if a.mode == 'video_only' else 1
    units = (0 if a.mode == 'video_only' else sum(1 for x in fitems if x['kind'] == 'photo')) + \
        sum(min(uses, len(P._segments(x))) for x in fitems if x['kind'] == 'video')
    if units < a.min_scenes + 4 and not a.short_json:   # 테마 묶음이 모자라면 전체에서(해마다 고르게) — 이야기 틀은 그대로
        pool2, _ = pick_pool(items, 'all', anchor, a.who, a.photo_cap, a.video_cap)
        if sum(1 for i in pool2 if i['kind'] == 'video' or a.mode != 'video_only') > sum(1 for i in pool if i['kind'] == 'video' or a.mode != 'video_only'):
            pool, why = pool2, why + f' — 장면 재료 {units}개라 전체로 넓힘'
            fitems = to_film_items(pool, a, meta)
    rep['pool'] = {'why': why, 'photos': sum(1 for i in pool if i['kind'] == 'photo'), 'videos': sum(1 for i in pool if i['kind'] == 'video')}
    save_json(meta, meta_p)
    rep['phases']['prepare_s'] = round(time.time() - t1, 1)
    by_id = {it['id']: it for it in pool}
    g = P.load_grammar()
    if a.short_json:
        sj = short_json(fitems, theme, a.story, n_min=g.get('short_json', {}).get('min_photos', 24), g=g, seed=a.seed or 0)
        sj['made'] = dt.datetime.now(KST).isoformat(timespec='seconds')
        save_json(sj, a.short_json)
        rep.update({'short_json': a.short_json, 'ok': sj['ok'], 'photos': len(sj.get('scenes', [])), 'wall_s': round(time.time() - T0, 1)})
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        return rep
    if not a.out or not a.music:
        ap.error('--out 과 --music 이 필요합니다(또는 --short-json·--analyze-only)')
    fid = a.film_id or os.path.splitext(os.path.basename(a.out))[0]
    fdir = os.path.join(a.work, fid)
    log = a.log or os.path.join(a.work, 'music_log.json')
    w, h = map(int, a.size.split('x'))
    t2 = time.time()
    res = make_film(fitems, None, [a.music], fdir, fid, log, theme=a.look, seed=a.seed, mode=a.mode, story_theme=theme,
                    story=a.story, min_scenes=a.min_scenes, min_sec=a.min_sec, render=False, w=w, h=h)
    if not res.get('ok') and len(pool) < len(items):   # 실제로 짜 보니 모자라면 전체에서 한 번 더(이야기 틀·테마는 그대로)
        pool2, _ = pick_pool(items, 'all', anchor, a.who, a.photo_cap, a.video_cap)
        nv = lambda P_: sum(1 for i in P_ if i['kind'] == 'video' or a.mode != 'video_only')
        if nv(pool2) > nv(pool):
            rep['pool_first'] = {'why': why, 'reason': res.get('reason')}
            pool, why = pool2, why + ' — 짜 보니 모자라 넓힘'
            by_id = {it['id']: it for it in pool}
            fitems = to_film_items(pool, a, meta)
            rep['pool'] = {'why': why, 'photos': sum(1 for i in pool if i['kind'] == 'photo'), 'videos': sum(1 for i in pool if i['kind'] == 'video')}
            res = make_film(fitems, None, [a.music], fdir, fid, log, theme=a.look, seed=a.seed, mode=a.mode, story_theme=theme,
                            story=a.story, min_scenes=a.min_scenes, min_sec=a.min_sec, render=False, w=w, h=h)
    rep['phases']['plan_s'] = round(time.time() - t2, 1)
    if not res.get('ok'):
        rep.update({'ok': False, 'reason': res.get('reason'), 'tried': res.get('tried'), 'wall_s': round(time.time() - T0, 1)})
        save_json(rep, os.path.join(fdir, 'adapter_report.json'))
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        return rep
    pl = res['plan']
    media = os.path.join(a.work, 'media', fid)
    t3 = time.time()
    got = materialize(pl, by_id, media)
    rep['phases']['extract_used_s'] = round(time.time() - t3, 1)
    rep['extracted'] = {'files': len(got), 'mb': round(sum(os.path.getsize(p) for p in got.values() if os.path.exists(p)) / 1e6, 1)}
    save_json(pl, os.path.join(fdir, 'plan.json'))
    gg = json.loads(json.dumps(g)); gg['min_scenes'] = a.min_scenes; gg['min_seconds'] = a.min_sec
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    t4 = time.time()
    rr = render_film(pl, os.path.join(fdir, 'music.wav'), a.out, gg, w=w, h=h, work=os.path.join(fdir, '_work'), sheets_dir=fdir)
    rep['phases']['render_s'] = round(time.time() - t4, 1)
    shutil.rmtree(media, ignore_errors=True)
    made = dt.datetime.now(KST).isoformat(timespec='seconds')
    save_json(scene_list(pl, made), a.out + '.json')
    rss = peak_rss_mb()
    rep.update({'ok': True, 'out': a.out, 'scenes_json': a.out + '.json', 'film': fid, 'mode': a.mode, 'theme': theme,
                'story': pl['story']['id'], 'look': pl['look'], 'concept': pl['concept'], 'duration': pl['duration'],
                'stats': pl['stats'], 'contact': os.path.join(fdir, 'contact.png'), 'sound': os.path.join(fdir, 'sound.png'),
                'peak_rss_mb_self': rss[0], 'peak_rss_mb_child_max': rss[1], 'night': night_estimate(a.work),
                'wall_s': round(time.time() - T0, 1)})
    save_json(rep, os.path.join(fdir, 'adapter_report.json'))
    print(json.dumps({k: rep[k] for k in rep if k not in ('stats',)}, ensure_ascii=False, indent=1))
    return rep


if __name__ == '__main__':
    main()
