#!/usr/bin/env python3
"""여행 사진함 → 여행 후보 (2026-12-18 여행-후기-앱, 석스님 "아이폰으로 한다면 2주에 한번 하자").

드라이브 두 곳을 읽는다(서버 rclone 원격 seoks-drive:, seoks 사용자로 돈다).
  1) AI/여행 사진함/        아이폰 단축어가 2주마다 올리는 JPEG(위치·찍은 시각 메타데이터 그대로)
  2) Takeout/               처음 한 번 구글 테이크아웃으로 내보낸 구글 포토 압축(.zip, 사진마다 .json 메타)
사진 머리(EXIF)·.json에서 찍은 시각과 위치만 읽어 색인하고, '집에서 30km 넘게 떨어진 곳에서 같은 날 여러 장'이면
여행 날로 보고 이어진 날을 한 여행으로 묶는다. 여행마다 사진 몇 장만 내려받아 줄여 둔다(전부 내려받지 않음).
결과: OUT/auto_trips.json(앱 여행 모양, 장소 이름은 비움 — 여행 서버가 카카오로 채움), OUT/photos/<키>.jpg.
가족 사진·위치는 이 서버 OUT 폴더에만 두고 공개 저장소에 쓰지 않는다. 드라이브 파일은 지우지 않는다.
12/19부터: 성장 앨범이 /srv/album/share/trips.json을 내면 그것만 읽는다(album_trips) — 아래 1)·2)는 그 전까지만.
실행: python3 -I photo_inbox.py [--out /var/lib/seoks-travel-inbox] [--dry]
"""
import datetime as dt, hashlib, io, json, math, os, re, shutil, struct, subprocess, sys, tempfile, time, urllib.parse, zipfile

REMOTE = os.environ.get('TRAVEL_DRIVE', 'seoks-drive:')
INBOX = 'AI/여행 사진함'
TAKEOUT = 'Takeout'
KST = dt.timezone(dt.timedelta(hours=9))
IMG = ('.jpg', '.jpeg')
HEIC = ('.heic', '.heif')
HOME_KM, STOP_KM, TRIP_KM = 30, 2.0, 200
DAY_MIN = 5          # 집 밖에서 같은 날 이만큼 찍으면 여행 날
PER_STOP, PER_TRIP, MAX_PHOTOS = 3, 30, 4000


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def rc(*args, check=True, **kw):
    r = subprocess.run(['rclone', *args], capture_output=True, **kw)
    if check and r.returncode:
        raise RuntimeError('rclone ' + args[0] + ' 실패: ' + r.stderr.decode(errors='replace')[-300:])
    return r


def lsjson(path):
    r = rc('lsjson', '-R', '--files-only', REMOTE + path, check=False)
    if r.returncode:
        return []
    try:
        return json.loads(r.stdout or b'[]')
    except ValueError:
        return []


# ── EXIF(JPEG 머리만) ──
def exif(b):
    """JPEG 앞부분에서 (찍은 시각 epoch, 위도, 경도). 없으면 None."""
    if b[:2] != b'\xff\xd8':
        return None, None, None
    i = 2
    while i + 4 <= len(b):
        if b[i] != 0xFF:
            return None, None, None
        mk, ln = b[i + 1], struct.unpack('>H', b[i + 2:i + 4])[0]
        if mk == 0xE1 and b[i + 4:i + 10] == b'Exif\0\0':
            return _tiff(b[i + 10:i + 2 + ln])
        if mk == 0xDA:
            break
        i += 2 + ln
    return None, None, None


def _tiff(t):
    try:
        e = '<' if t[:2] == b'II' else '>'
        def u16(o): return struct.unpack(e + 'H', t[o:o + 2])[0]
        def u32(o): return struct.unpack(e + 'I', t[o:o + 4])[0]
        def ifd(o):
            out = {}
            for k in range(u16(o)):
                p = o + 2 + 12 * k
                tag, typ, cnt = u16(p), u16(p + 2), u32(p + 4)
                out[tag] = (typ, cnt, p + 8)
            return out
        def val(ent):
            typ, cnt, p = ent
            size = {2: 1, 3: 2, 4: 4, 5: 8}.get(typ, 1) * cnt
            o = p if size <= 4 else u32(p)
            if typ == 2:
                return t[o:o + cnt].split(b'\0')[0].decode(errors='replace')
            if typ == 5:
                return [u32(o + 8 * k) / (u32(o + 8 * k + 4) or 1) for k in range(cnt)]
            if typ == 3:
                return u16(o)
            if typ == 4:
                return u32(o)
            return None
        i0 = ifd(u32(4))
        ts = lat = lng = None
        if 0x8769 in i0:
            ex = ifd(val(i0[0x8769]))
            s = val(ex[0x9003]) if 0x9003 in ex else (val(i0[0x0132]) if 0x0132 in i0 else None)
            off = val(ex[0x9011]) if 0x9011 in ex else None
            if s and s[:4].isdigit():
                d = dt.datetime.strptime(s[:19], '%Y:%m:%d %H:%M:%S')
                tz = KST
                if off and len(off) >= 6:
                    sg = -1 if off[0] == '-' else 1
                    tz = dt.timezone(sg * dt.timedelta(hours=int(off[1:3]), minutes=int(off[4:6])))
                ts = int(d.replace(tzinfo=tz).timestamp())
        if 0x8825 in i0:
            g = ifd(val(i0[0x8825]))
            if 2 in g and 4 in g:
                la, lo = val(g[2]), val(g[4])
                lat = la[0] + la[1] / 60 + la[2] / 3600
                lng = lo[0] + lo[1] / 60 + lo[2] / 3600
                if 1 in g and val(g[1]) == 'S':
                    lat = -lat
                if 3 in g and val(g[3]) == 'W':
                    lng = -lng
        return ts, lat, lng
    except Exception:
        return None, None, None


# ── 거리·묶기 ──
def km(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    d = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 12742 * math.asin(math.sqrt(min(1, d)))


def kday(ts):
    return dt.datetime.fromtimestamp(ts, KST).strftime('%Y-%m-%d')


def home_of(pts):
    cell = {}
    for p in pts:
        c = (round(p['lat'] / 0.05), round(p['lng'] / 0.05))
        cell.setdefault(c, set()).add(kday(p['ts']))
    if not cell:
        return None
    c = max(cell, key=lambda k: len(cell[k]))
    return (c[0] * 0.05, c[1] * 0.05)


def plan(index, per_stop=PER_STOP):
    """색인 → 여행 목록(사진 키 포함)."""
    pts = [dict(v, k=k) for k, v in index.items() if v.get('lat') and v.get('ts')]
    home = home_of(pts)
    away = [p for p in pts if not home or km(home, (p['lat'], p['lng'])) > HOME_KM]
    byday = {}
    for p in away:
        byday.setdefault(kday(p['ts']), []).append(p)
    days = {d: sorted(v, key=lambda p: p['ts']) for d, v in byday.items() if len(v) >= DAY_MIN}
    trips, cur = [], None
    for d in sorted(days):
        c = (sum(p['lat'] for p in days[d]) / len(days[d]), sum(p['lng'] for p in days[d]) / len(days[d]))
        if cur and (dt.date.fromisoformat(d) - dt.date.fromisoformat(cur['days'][-1]['date'])).days <= 2 and km(cur['c'], c) < TRIP_KM:
            cur['days'].append({'date': d, 'pts': days[d]})
        else:
            cur = {'c': c, 'days': [{'date': d, 'pts': days[d]}]}
            trips.append(cur)
    out = []
    for t in trips:
        tdays, want = [], []
        for n, d in enumerate(t['days'], 1):
            stops = []
            for p in d['pts']:   # 그날 이미 나온 곳에서 2km 안이면 같은 곳
                near = next((s for s in stops if km(s['c'], (p['lat'], p['lng'])) < STOP_KM), None)
                if near:
                    near['pts'].append(p)
                else:
                    stops.append({'c': (p['lat'], p['lng']), 'pts': [p]})
            stops = [s for s in stops if len(s['pts']) >= 2] or stops[:1]
            stops = sorted(sorted(stops, key=lambda s: -len(s['pts']))[:6], key=lambda s: s['pts'][0]['ts'])
            js = []
            for k, s in enumerate(stops):
                ps = s['pts']
                m = min(per_stop, len(ps))
                pick = [ps[i] for i in sorted({round(j * (len(ps) - 1) / max(1, m - 1)) for j in range(m)})]
                want += [p['k'] for p in pick]
                la = sum(p['lat'] for p in ps) / len(ps); lo = sum(p['lng'] for p in ps) / len(ps)
                js.append({'id': f'a{n}_{k}', 'name': '', 'kind': '', 'll': [round(la, 4), round(lo, 4)],
                           'time': dt.datetime.fromtimestamp(ps[0]['ts'], KST).strftime('%H:%M'),
                           'ph': [p['k'] for p in pick], 'n': len(ps)})
            w = '월화수목금토일'[dt.date.fromisoformat(d['date']).weekday()]
            tdays.append({'n': n, 'date': d['date'], 'w': w, 'title': '', 'stops': js})
        start, end = tdays[0]['date'], tdays[-1]['date']
        out.append({'id': 'auto' + start.replace('-', ''), 'auto': True, 'start': start, 'end': end,
                    'nights': (dt.date.fromisoformat(end) - dt.date.fromisoformat(start)).days,
                    'anchor': [round(t['c'][0], 4), round(t['c'][1], 4)], 'count': sum(len(d['pts']) for d in t['days']),
                    'days': tdays, '_want': want[:PER_TRIP]})
    return out, home


# ── 성장 앨범이 낸 여행 묶음(12/19 전략실 답·석스님 06:13 결정) ──
# 사진 원본과 색인은 성장 앨범 한 곳이 만든다. 앨범이 같은 서버에 trips.json(id·날짜·장소·대표 좌표·사진 번호, 사진 파일 없음)을
# 내면 여행 지도는 그것만 읽고, 테이크아웃 압축·사진함은 더 읽지 않는다. 사진은 앨범 화면(album.seoks.app/#trip=<id>)에서 본다.
ALBUM_TRIPS = os.environ.get('TRAVEL_ALBUM_TRIPS', '/srv/album/share/trips.json')
ALBUM_URL = 'https://album.seoks.app/#trip='
ALBUM_PER_STOP = 6      # 장소마다 앨범 미리보기 최대 장 수(12/19 — /at/<id>.webp로 복사 없이 보여 줌)
_PID = re.compile(r'[A-Za-z0-9_\-]{1,80}')


def _at(ids, n=ALBUM_PER_STOP):
    """앨범 사진 번호 → 여행 서버가 복사 없이 보내 주는 미리보기 주소(/at/<id>.webp). 이상한 번호는 뺀다."""
    out = []
    for x in ids if isinstance(ids, list) else []:
        x = str(x.get('id') if isinstance(x, dict) else x)
        if _PID.fullmatch(x) and '/at/' + x + '.webp' not in out:
            out.append('/at/' + x + '.webp')
        if len(out) >= n:
            break
    return out


def _f(v):
    try:
        return round(float(v), 4)
    except (TypeError, ValueError):
        return None


def _ll(x):
    """{lat,lng} · {ll:[a,b]} · {center:[a,b]} · {loc:{lat,lng}} 어느 모양이든 [위도, 경도]."""
    if not isinstance(x, dict):
        return None
    for k in ('ll', 'center', 'latlng', 'coord'):
        v = x.get(k)
        if isinstance(v, (list, tuple)) and len(v) >= 2 and _f(v[0]) is not None and _f(v[1]) is not None:
            return [_f(v[0]), _f(v[1])]
    for k in ('loc', 'location', 'geo'):
        if isinstance(x.get(k), dict):
            r = _ll(x[k])
            if r:
                return r
    a, b = _f(x.get('lat')), _f(x.get('lng', x.get('lon')))
    return [a, b] if a is not None and b is not None else None


def _day(v):
    v = str(v or '')[:10]
    try:
        dt.date.fromisoformat(v)
        return v
    except ValueError:
        return ''


def album_trips(path=ALBUM_TRIPS):
    """앨범 trips.json → 앱 여행 모양 목록. 파일이 없거나 못 읽으면 None(그러면 예전 방식 그대로)."""
    try:
        with open(path, encoding='utf-8') as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return None
    items = raw.get('trips') if isinstance(raw, dict) else raw
    if not isinstance(items, list):
        return None
    out = []
    for t in items:
        if not isinstance(t, dict) or not t.get('id'):
            continue
        dr = t.get('dates') if isinstance(t.get('dates'), (list, tuple)) else []
        start = _day(t.get('start') or t.get('from') or t.get('date_from') or (dr[0] if dr else ''))
        end = _day(t.get('end') or t.get('to') or t.get('date_to') or (dr[-1] if dr else '')) or start
        anchor = _ll(t)
        if not start or not anchor:
            continue
        if end < start:
            start, end = end, start
        phs = t.get('photos') or t.get('photo_ids') or []
        count = int(t.get('count') or (len(phs) if isinstance(phs, list) else 0) or 0)
        place = str(t.get('place') or t.get('name') or t.get('title') or '').strip()
        days = []
        for n, d in enumerate([d for d in (t.get('days') or []) if isinstance(d, dict)], 1):
            date = _day(d.get('date')) or start
            stops = []
            for k, x in enumerate([x for x in (d.get('stops') or d.get('places') or []) if isinstance(x, dict)]):
                ll = _ll(x)
                if not ll:
                    continue
                xp = x.get('photos') or x.get('photo_ids') or []
                stops.append({'id': f'b{n}_{k}', 'name': str(x.get('name') or x.get('place') or '').strip(), 'kind': '',
                              'll': ll, 'time': str(x.get('time') or '')[:5], 'ph': _at(xp),
                              'n': int(x.get('count') or (len(xp) if isinstance(xp, list) else 0) or 0)})
            if stops:
                days.append({'n': len(days) + 1, 'date': date, 'title': '', 'stops': stops})
        if not days:     # 날짜별 자리가 없으면 첫날 한 곳(대표 좌표)만
            days = [{'n': 1, 'date': start, 'title': '', 'stops': [{'id': 'b1_0', 'name': place, 'kind': '', 'll': anchor,
                                                                     'time': '', 'ph': _at(phs), 'n': count}]}]
        sts = [x for d in days for x in d['stops']]
        empty = [x for x in sts if not x['ph']]
        if phs and empty:   # 사진 번호가 없는 장소는 여행 사진(아직 안 쓴 것)을 앞에서부터 나눠 담음
            used = {p for x in sts for p in x['ph']}
            rest = [p for p in _at(phs, 10 ** 6) if p not in used]
            per = max(1, min(ALBUM_PER_STOP, len(rest) // len(empty)))
            for i, x in enumerate(empty):
                x['ph'] = rest[i * per:(i + 1) * per]
        cover = next((x['ph'][0] for x in sts if x['ph']), '')
        for d in days:
            d['w'] = '월화수목금토일'[dt.date.fromisoformat(d['date']).weekday()]
        aid = re.sub(r'[^0-9A-Za-z_-]', '', str(t['id']))[:40] or start.replace('-', '')
        out.append({'id': 'alb' + aid, 'auto': True, 'album': ALBUM_URL + urllib.parse.quote(str(t['id']), safe='') + f'&from={start}&to={end}',
                    'place': place, 'start': start, 'end': end,
                    'nights': (dt.date.fromisoformat(end) - dt.date.fromisoformat(start)).days,
                    'anchor': anchor, 'count': count, 'days': days, **({'cover': cover} if cover else {})})
    return out


def album_mode(out, dry, trips):
    """앨범 묶음만 쓴다 — 드라이브는 읽지 않고, 예전에 만든 사진 사본·색인은 지운다(사진은 앨범에만, 전략실 답 2항)."""
    if not dry:
        shutil.rmtree(os.path.join(out, 'photos'), ignore_errors=True)
        os.makedirs(os.path.join(out, 'photos'), exist_ok=True)
        for x in ('index.json', 'done.json'):
            try:
                os.remove(os.path.join(out, x))
            except OSError:
                pass
        with open(os.path.join(out, 'auto_trips.json.tmp'), 'w') as f:
            json.dump({'at': int(time.time()), 'src': 'album', 'trips': trips, 'photos': sum(t['count'] for t in trips)}, f, ensure_ascii=False)
        os.replace(os.path.join(out, 'auto_trips.json.tmp'), os.path.join(out, 'auto_trips.json'))
    log(f'앨범 여행 묶음 {len(trips)}개를 읽음(테이크아웃·사진함은 앨범 몫이라 건너뜀)')


# ── trips.json 첫 판을 여행 지도가 대신 만든다(12/19 12:37 전략실 답 ①) ──
# 앨범 색인(/srv/album/out/index.jsonl — 줄마다 {id, t(초), lat, lng, …})을 읽기만 해서, 같은 규칙(집에서 30km 밖, 같은 날 5장 이상)으로
# 여행 묶음을 골라 약속한 모양으로 쓴다. 앨범이 자기 판(by가 travel-map이 아닌 것)을 내면 손대지 않는다. 사진 파일은 건드리지 않는다.
ALBUM_INDEX = os.environ.get('TRAVEL_ALBUM_INDEX', '/srv/album/out/index.jsonl')
MINE = 'travel-map'


def build_from_album(out, dry, st):
    if os.path.exists(ALBUM_TRIPS):
        try:
            with open(ALBUM_TRIPS, encoding='utf-8') as f:
                by = (json.load(f) or {}).get('by')
        except (OSError, ValueError, AttributeError):
            by = None
        if by != MINE:
            st['album_trips'] = 'album_own'      # 앨범이 낸 판 — 여행 지도는 손을 뗀다
            return
    if not os.path.exists(ALBUM_INDEX):
        st['album_index'] = 'missing'; return
    try:
        m = os.path.getmtime(ALBUM_INDEX)
        index = {}
        with open(ALBUM_INDEX, encoding='utf-8') as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                t, ll = r.get('t'), _ll(r)
                if not r.get('id') or not t or not ll or (ll[0] == 0 and ll[1] == 0):
                    continue
                t = float(t)
                if t > 1e11:            # 밀리초로 적힌 경우
                    t /= 1000
                index[str(r['id'])] = {'ts': t, 'lat': ll[0], 'lng': ll[1]}
    except OSError as e:
        st['album_index'] = 'unreadable:' + e.__class__.__name__; return
    st['album_index'] = 'ok'; st['album_index_geo'] = len(index)
    trips, home = plan(index, ALBUM_PER_STOP)
    res = []
    for t in trips:
        days, allph = [], []
        for d in t['days']:
            stops = [{'lat': s['ll'][0], 'lng': s['ll'][1], 'time': s.get('time', ''), 'photos': s['ph'], 'count': s.get('n', 0)} for s in d['stops']]
            allph += [k for s in d['stops'] for k in s['ph']]
            days.append({'date': d['date'], 'stops': stops})
        res.append({'id': t['id'], 'start': t['start'], 'end': t['end'], 'lat': t['anchor'][0], 'lng': t['anchor'][1],
                    'place': '', 'count': t['count'], 'photos': allph[:300], 'days': days})
    body = {'by': MINE, 'at': int(time.time()), 'index_mtime': int(m), 'rule': '집에서 30km 밖, 같은 날 5장 이상, 이틀 안에 이어진 날은 한 여행',
            'trips': res}
    st['built'] = len(res)
    if dry or not res:      # 묶음이 하나도 없으면 쓰지 않는다(빈 판으로 바뀌어 지도가 비지 않게)
        return
    for path in (ALBUM_TRIPS, os.path.join(out, 'trips_from_album.json')):
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path + '.tmp', 'w', encoding='utf-8') as f:
                json.dump(body, f, ensure_ascii=False)
            os.replace(path + '.tmp', path)
            st['written'] = 'share' if path == ALBUM_TRIPS else 'local'
            return
        except OSError as e:
            st['share_write'] = 'fail:' + e.__class__.__name__


def write_status(out, st):
    """여행 서버 /health에 실리는 상태 — 숫자·낱말만(장소·날짜·사진 번호 없음)."""
    try:
        with open(os.path.join(out, 'status.json.tmp'), 'w') as f:
            json.dump(dict(st, at=int(time.time())), f)
        os.replace(os.path.join(out, 'status.json.tmp'), os.path.join(out, 'status.json'))
    except OSError:
        pass


# ── 사진 줄이기 ──
def heic2jpg(raw):
    """HEIC(아이폰 원본)이면 heif-dec/heif-convert(libheif-examples)로 JPEG로. 없으면 None."""
    if raw[4:8] != b'ftyp' or raw[8:12] not in (b'heic', b'heix', b'mif1', b'msf1', b'hevc'):
        return raw
    tool = shutil.which('heif-dec') or shutil.which('heif-convert')
    if not tool:
        return None
    with tempfile.TemporaryDirectory() as d:
        i, o = os.path.join(d, 'a.heic'), os.path.join(d, 'a.jpg')
        open(i, 'wb').write(raw)
        subprocess.run([tool, i, o], capture_output=True, timeout=120)
        return open(o, 'rb').read() if os.path.exists(o) else None


def shrink(raw, dst):
    raw = heic2jpg(raw)
    if not raw:
        return False
    try:
        from PIL import Image, ImageOps   # 있으면 긴 변 1600px로
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw)))
        im.thumbnail((1600, 1600))
        im.convert('RGB').save(dst, 'JPEG', quality=82)
        return True
    except Exception:
        pass
    if len(raw) <= 8_000_000:
        with open(dst, 'wb') as f:
            f.write(raw)
        return True
    return False


def courses_to_drive(src='/var/lib/seoks-travel-courses'):
    """코스 대기열·저장 코스(서버 파일) → 드라이브 AI/여행 지도/저장한 코스, 드라이브 AI/여행 지도/코스 결과 → 서버 res/.
    2분마다(타이머). 드라이브 쪽 파일은 지우지 않는다(보관)."""
    up, down = REMOTE + 'AI/여행 지도/저장한 코스', REMOTE + 'AI/여행 지도/코스 결과'
    if not os.path.isdir(src):
        log('코스 폴더 없음'); return
    mark = os.path.join(src, 'res', '.made2')   # 폴더를 실제로 만든 뒤에만 표시(12/18 rclone 설정을 못 읽어 실패했는데도 표시되던 것 고침)
    if not os.path.exists(mark):
        a, b = rc('mkdir', up, check=False), rc('mkdir', down, check=False)
        if a.returncode or b.returncode:
            log('드라이브 폴더 만들기 실패', (a.stderr + b.stderr).decode(errors='replace')[-200:])
        else:
            os.makedirs(os.path.dirname(mark), exist_ok=True); open(mark, 'w').close()
    if any(x.endswith('.json') for x in os.listdir(src)):
        r = rc('copy', src, up, '--max-depth', '1', '--include', '*.json', check=False)
        if r.returncode:
            log('올리기 실패', r.stderr.decode(errors='replace')[-200:])
    r = rc('copy', down, os.path.join(src, 'res'), '--include', 'res_*.json', '--ignore-existing', check=False)
    if r.returncode:
        log('결과 받기 실패', r.stderr.decode(errors='replace')[-200:])
    # 다른 대화(코스 추천 스레드)가 드라이브 「저장한 코스」에 바로 넣은 crs_*.json도 내려받는다 → 서버가 처음 보는 것만 앱에 더함
    r = rc('copy', up, os.path.join(src, 'in'), '--max-depth', '1', '--include', 'crs_*.json', '--ignore-existing', check=False)
    if r.returncode:
        log('저장 코스 받기 실패', r.stderr.decode(errors='replace')[-200:])
    # 코스 추천 대화가 올리는 후보 cand_*.json(미리보기 travel.seoks.app/preview/<id>) — 고쳐 올리면 새것으로
    r = rc('copy', REMOTE + 'AI/여행 지도/코스 후보', os.path.join(src, 'cand'), '--max-depth', '1', '--include', 'cand_*.json', check=False)
    if r.returncode:
        log('코스 후보 받기 실패', r.stderr.decode(errors='replace')[-200:])


def main():
    a = sys.argv[1:]
    if '--courses' in a:
        courses_to_drive(); return
    out = a[a.index('--out') + 1] if '--out' in a else '/var/lib/seoks-travel-inbox'
    dry = '--dry' in a
    os.makedirs(os.path.join(out, 'photos'), exist_ok=True)
    if not dry:   # 앨범 모드는 아래에서 일찍 끝나므로 여기서 치운다(12/23 — 2.1GB가 남아 있었음)
        for x in os.listdir(out):   # 지난번에 끊겨 남은 압축 임시 폴더(한 번에 하나만 돌므로 안전)
            if x.startswith('.zip-'):
                shutil.rmtree(os.path.join(out, x), ignore_errors=True)
    st = {}
    try:
        build_from_album(out, dry, st)
    except Exception as e:          # 대신 만들기가 깨져도 지금 방식은 계속 돈다
        st['build_error'] = e.__class__.__name__
    at = album_trips()
    if at is None:
        at = album_trips(os.path.join(out, 'trips_from_album.json'))
    if at is not None:
        st.update(mode='album', trips=len(at))
        write_status(out, st)
        album_mode(out, dry, at); return
    st['mode'] = 'takeout'
    write_status(out, st)
    ip, dp = os.path.join(out, 'index.json'), os.path.join(out, 'done.json')
    index = json.load(open(ip)) if os.path.exists(ip) else {}
    done = set(json.load(open(dp))) if os.path.exists(dp) else set()
    def save():
        for p, v in ((ip, index), (dp, sorted(done))):
            with open(p + '.tmp', 'w') as f:
                json.dump(v, f, ensure_ascii=False)
            os.replace(p + '.tmp', p)

    if not dry:
        rc('mkdir', REMOTE + INBOX, check=False)   # 단추가 고를 폴더가 처음부터 보이게
    # 1) 사진함 JPEG — 머리 256KB만 읽어 색인
    loose = [f for f in lsjson(INBOX) if f['Path'].lower().endswith(IMG)]
    heic = [f for f in lsjson(INBOX) if f['Path'].lower().endswith(HEIC)]
    new = 0
    for f in loose:
        sig = f"{INBOX}/{f['Path']}|{f.get('Size')}"
        if sig in done:
            continue
        r = rc('cat', '--count', '262144', f"{REMOTE}{INBOX}/{f['Path']}", check=False)
        ts, lat, lng = exif(r.stdout or b'')
        if ts:
            k = hashlib.sha1(f"{os.path.basename(f['Path'])}|{ts}".encode()).hexdigest()[:16]
            index.setdefault(k, {'ts': ts, 'lat': lat, 'lng': lng, 'src': 'loose', 'path': f['Path']})
            new += 1
        done.add(sig)
    log(f'사진함 JPEG {len(loose)}장(새로 색인 {new}), HEIC {len(heic)}장은 건너뜀')
    save()

    # 2) 테이크아웃 압축 — 먼저 .json(찍은 시각·위치)만 색인하고, 고른 사진이 든 압축만 다시 받아 꺼낸다
    zips = [f for f in lsjson(TAKEOUT) if f['Path'].lower().endswith('.zip')]
    def fetch(f, work):
        if shutil.disk_usage(out).free < (f.get('Size') or 0) + 3_000_000_000:
            log('자리가 모자라 압축을 건너뜀:', f['Path']); return None
        tmp = tempfile.mkdtemp(dir=out, prefix='.zip-')
        try:
            z = os.path.join(tmp, 'a.zip')
            log('압축 받는 중', f['Path'], f.get('Size'))
            rc('copyto', f"{REMOTE}{TAKEOUT}/{f['Path']}", z)
            with zipfile.ZipFile(z) as zf:
                return work(zf)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    for f in zips:
        sig = f"{TAKEOUT}/{f['Path']}|{f.get('Size')}"
        if sig in done or dry:
            continue
        def idx(zf):
            names, n0 = set(zf.namelist()), len(index)
            for n in names:
                if not n.endswith('.json'):
                    continue
                try:
                    m = json.loads(zf.read(n))
                except Exception:
                    continue
                title = m.get('title') or ''
                ts = int((m.get('photoTakenTime') or {}).get('timestamp') or 0)
                g = m.get('geoData') or {}
                if not g.get('latitude'):
                    g = m.get('geoDataExif') or {}
                media = os.path.join(os.path.dirname(n), title)
                if not ts or not title.lower().endswith(IMG + HEIC) or media not in names:
                    continue
                k = hashlib.sha1(f'{title}|{ts}'.encode()).hexdigest()[:16]
                index.setdefault(k, {'ts': ts, 'lat': g.get('latitude') or None, 'lng': g.get('longitude') or None})
                index[k].update(src='zip', zip=f['Path'], member=media)
            n = len(index) - n0
            # 지금까지 색인으로 고른 사진 중 이 압축에 든 것은 바로 꺼내 둔다(나중에 다시 받는 일을 줄임)
            trips, _ = plan(index)
            for k in {k for t in trips for k in t['_want']}:
                v, dst = index.get(k) or {}, os.path.join(out, 'photos', k + '.jpg')
                if v.get('zip') == f['Path'] and not os.path.exists(dst) and len(os.listdir(os.path.join(out, 'photos'))) < MAX_PHOTOS:
                    try:
                        shrink(zf.read(v['member']), dst)
                    except KeyError:
                        pass
            return n
        r = fetch(f, idx)
        if r is not None:
            done.add(sig)
            log('압축 색인', f['Path'], '새 사진', r)
            save()
    if not dry:
        trips, _ = plan(index)
        want = {k for t in trips for k in t['_want'] if not os.path.exists(os.path.join(out, 'photos', k + '.jpg'))}
        for f in zips:
            mine = [k for k in want if (index.get(k) or {}).get('zip') == f['Path']]
            if not mine:
                continue
            def ext(zf):
                got = 0
                for k in mine:
                    if len(os.listdir(os.path.join(out, 'photos'))) >= MAX_PHOTOS:
                        break
                    try:
                        got += shrink(zf.read(index[k]['member']), os.path.join(out, 'photos', k + '.jpg'))
                    except KeyError:
                        pass
                return got
            log('압축에서 사진 꺼냄', f['Path'], fetch(f, ext))

    # 3) 묶고, 사진함 쪽 고른 사진 내려받기
    trips, home = plan(index)
    for t in trips:
        for k in t['_want']:
            v = index.get(k) or {}
            dst = os.path.join(out, 'photos', k + '.jpg')
            if v.get('src') == 'loose' and not os.path.exists(dst) and not dry:
                r = rc('cat', f"{REMOTE}{INBOX}/{v['path']}", check=False)
                if r.returncode == 0 and r.stdout:
                    shrink(r.stdout, dst)
    have = set(x[:-4] for x in os.listdir(os.path.join(out, 'photos')))
    res = []
    for t in trips:
        for d in t['days']:
            for s in d['stops']:
                s['ph'] = ['/tk/' + k + '.jpg' for k in s['ph'] if k in have]
        t.pop('_want', None)
        if any(s['ph'] for d in t['days'] for s in d['stops']):
            res.append(t)
    save()
    if not dry:
        with open(os.path.join(out, 'auto_trips.json.tmp'), 'w') as f:
            json.dump({'at': int(time.time()), 'trips': res, 'photos': len(index), 'heic_skipped': len(heic)}, f, ensure_ascii=False)
        os.replace(os.path.join(out, 'auto_trips.json.tmp'), os.path.join(out, 'auto_trips.json'))
    log(f'색인 사진 {len(index)}장 · 여행 후보 {len(res)}개 · 집 {"찾음" if home else "모름"}')


if __name__ == '__main__':
    main()
