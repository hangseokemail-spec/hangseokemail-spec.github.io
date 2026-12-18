#!/usr/bin/env python3
"""석스 여행 — 「우리 가족 여행 지도」가 부르는 작은 MCP 서버(2026-12-18, 석스님 "둘 다 붙이자").

한국관광공사 국문 관광정보(KorService2, 공공데이터포털 15101578)와 카카오(장소 검색·자동차 길찾기)를
읽기 전용 도구 다섯 개로 내놓는다. claude.ai 사용자 지정 커넥터 주소: https://<호스트>/mcp
- 키는 /etc/seoks/secrets.env 에만 있고(DATA_GO_KR_KEY, KAKAO_REST_KEY), 설치 스크립트가 그 두 줄만
  /run/seoks-travel/ 에 옮긴다. 키 값은 응답·로그 어디에도 내보내지 않는다.
- 카카오 길찾기 결과는 저장(캐시)하지 않는다 — 카카오모빌리티 이용 조건.
- 하루 호출 상한(도구별)과 분당 상한으로 키 할당량을 지킨다.
표준 라이브러리만 쓴다. 실행: python3 -I mcp_server.py serve --port 8850 --key-dir /run/seoks-travel --state /var/lib/seoks-travel
"""
import json, os, re, sys, time, threading, urllib.parse, urllib.request, urllib.error, datetime as dt
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

NAME, VERSION = 'seoks-travel', '1.0.0'
PROTOCOLS = ['2025-06-18', '2025-03-26', '2024-11-05']
TOUR = 'https://apis.data.go.kr/B551011/KorService2/'
KAKAO_LOCAL = 'https://dapi.kakao.com/v2/local/search/keyword.json'
KAKAO_NAVI = 'https://apis-navi.kakaomobility.com/v1/directions'
TYPES = {'stay': '32', 'sight': '12', 'food': '39', 'culture': '14', 'leisure': '28', 'festival': '15', 'shop': '38', 'all': ''}
DAY_CAP = {'tour': 900, 'kakao_place': 3000, 'kakao_route': 1500}   # 관광공사 개발계정 1,000/일보다 아래로
MIN_CAP = 60
KST = dt.timezone(dt.timedelta(hours=9))

CFG = {'key_dir': '/run/seoks-travel', 'state': None}
_lock = threading.Lock()
_count = {'day': '', 'n': {}}
_minute = []


def key(name):
    p = os.path.join(CFG['key_dir'], name)
    try:
        with open(p) as f:
            return f.read().strip()
    except OSError:
        return os.environ.get(name, '').strip()


def scrub(text):
    """응답 글에서 키 값이 섞여 나오지 않게 지운다."""
    for k in ('DATA_GO_KR_KEY', 'KAKAO_REST_KEY'):
        v = key(k)
        if v:
            text = text.replace(v, '***').replace(urllib.parse.quote(v, safe=''), '***')
    return text


def _load_count():
    if not CFG['state']:
        return
    try:
        with open(os.path.join(CFG['state'], 'count.json')) as f:
            _count.update(json.load(f))
    except Exception:
        pass


def _save_count():
    if not CFG['state']:
        return
    try:
        p = os.path.join(CFG['state'], 'count.json')
        with open(p + '.t', 'w') as f:
            json.dump(_count, f)
        os.replace(p + '.t', p)
    except Exception:
        pass


def spend(bucket):
    now = time.time()
    today = dt.datetime.now(KST).strftime('%Y-%m-%d')
    with _lock:
        if _count['day'] != today:
            _count['day'], _count['n'] = today, {}
        while _minute and now - _minute[0] > 60:
            _minute.pop(0)
        if len(_minute) >= MIN_CAP:
            raise ToolError('rate_limited', '1분 안에 너무 많이 불렀습니다. 잠시 뒤 다시 부르세요.')
        if _count['n'].get(bucket, 0) >= DAY_CAP[bucket]:
            raise ToolError('daily_cap', f'오늘 {bucket} 호출 상한({DAY_CAP[bucket]})에 닿았습니다. 내일 다시 쓸 수 있습니다.')
        _minute.append(now)
        _count['n'][bucket] = _count['n'].get(bucket, 0) + 1
        _save_count()


class ToolError(Exception):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def http_json(url, headers=None, timeout=12):
    req = urllib.request.Request(url, headers={'User-Agent': 'seoks-travel/1.0', **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode('utf-8', 'replace')
            status = r.status
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', 'replace')
        status = e.code
    except Exception as e:
        raise ToolError('upstream_unreachable', scrub(f'상대 서버에 닿지 못했습니다: {type(e).__name__}'))
    try:
        data = json.loads(body)
    except Exception:
        data = None
    return status, data, scrub(body[:300])


# ───────── 한국관광공사 ─────────
def tour_call(op, params):
    k = key('DATA_GO_KR_KEY')
    if not k:
        raise ToolError('no_key', '관광공사 키(DATA_GO_KR_KEY)가 서버에 없습니다.')
    spend('tour')
    q = {'MobileOS': 'ETC', 'MobileApp': 'SeoksTravel', '_type': 'json', **{a: str(b) for a, b in params.items() if b not in (None, '')}}
    sk = k if '%' in k else urllib.parse.quote(k, safe='')   # 일반 인증키(Encoding)는 그대로, (Decoding)은 한 번 인코딩
    url = TOUR + op + '?serviceKey=' + sk + '&' + urllib.parse.urlencode(q)
    status, data, raw = http_json(url)
    if not isinstance(data, dict):
        m = re.search(r'<returnAuthMsg>([^<]+)|<resultMsg>([^<]+)|<errMsg>([^<]+)', raw)
        msg = next((g for g in (m.groups() if m else ()) if g), raw[:120])
        hint = ' — 공공데이터포털에서 「한국관광공사_국문 관광정보 서비스_GW」 활용신청이 되었는지 확인하세요.' if 'SERVICE' in msg.upper() or status in (401, 403) else ''
        raise ToolError('tour_error', f'관광공사 응답 오류(HTTP {status}): {msg}{hint}')
    head = (data.get('response') or {}).get('header') or {}
    if head.get('resultCode') not in ('0000', '00', None):
        raise ToolError('tour_error', f"관광공사 응답 오류: {head.get('resultCode')} {head.get('resultMsg', '')}")
    body = (data.get('response') or {}).get('body') or {}
    items = ((body.get('items') or {}) if isinstance(body.get('items'), dict) else {}).get('item') or []
    if isinstance(items, dict):
        items = [items]
    return items, int(body.get('totalCount') or len(items))


def _num(v):
    try:
        return round(float(v), 6)
    except (TypeError, ValueError):
        return None


def tour_item(it):
    rev = {v: k for k, v in TYPES.items() if v}
    out = {
        'id': it.get('contentid'), 'type': rev.get(str(it.get('contenttypeid')), str(it.get('contenttypeid') or '')),
        'name': it.get('title'), 'addr': ' '.join(x for x in (it.get('addr1'), it.get('addr2')) if x).strip(),
        'lat': _num(it.get('mapy')), 'lng': _num(it.get('mapx')), 'tel': it.get('tel') or '',
        'image': it.get('firstimage') or '',
    }
    if it.get('dist') not in (None, ''):
        out['dist_m'] = int(float(it['dist']))
    return out


def tool_tour_near(a):
    lat, lng = float(a['lat']), float(a['lng'])
    radius = max(100, min(int(a.get('radius_m') or 10000), 20000))
    typ = TYPES.get(a.get('type') or 'all', '')
    rows = max(1, min(int(a.get('rows') or 20), 50))
    items, total = tour_call('locationBasedList2', {'mapX': lng, 'mapY': lat, 'radius': radius, 'contentTypeId': typ,
                                                    'numOfRows': rows, 'pageNo': 1, 'arrange': 'E'})
    return {'source': '한국관광공사 국문 관광정보(TourAPI)', 'total': total, 'items': [tour_item(x) for x in items]}


def tool_tour_search(a):
    kw = str(a.get('keyword') or '').strip()[:40]
    if not kw:
        raise ToolError('bad_input', 'keyword가 비었습니다.')
    typ = TYPES.get(a.get('type') or 'all', '')
    rows = max(1, min(int(a.get('rows') or 20), 50))
    items, total = tour_call('searchKeyword2', {'keyword': kw, 'contentTypeId': typ, 'numOfRows': rows, 'pageNo': 1, 'arrange': 'O'})
    return {'source': '한국관광공사 국문 관광정보(TourAPI)', 'total': total, 'items': [tour_item(x) for x in items]}


INTRO_KEEP = {
    '32': ['checkintime', 'checkouttime', 'roomcount', 'roomtype', 'accomcount', 'parkinglodging', 'subfacility',
           'refundregulation', 'reservationlodging', 'infocenterlodging', 'chkcooking', 'pickup', 'barbecue', 'sauna', 'fitness'],
    '12': ['usetime', 'restdate', 'expagerange', 'expguide', 'parking', 'chkbabycarriage', 'infocenter', 'useseason'],
    '39': ['firstmenu', 'treatmenu', 'opentimefood', 'restdatefood', 'kidsfacility', 'parkingfood', 'reservationfood', 'infocenterfood'],
    '14': ['usetimeculture', 'restdateculture', 'usefee', 'parkingculture', 'chkbabycarriageculture', 'infocenterculture', 'spendtime'],
    '28': ['usetimeleports', 'restdateleports', 'expagerangeleports', 'usefeeleports', 'parkingleports', 'infocenterleports', 'reservation'],
}


def _clean(v):
    v = re.sub(r'<br\s*/?>', ' / ', str(v or ''), flags=re.I)
    return re.sub(r'<[^>]+>', '', v).replace('&nbsp;', ' ').strip()


def tool_tour_detail(a):
    cid = re.sub(r'\D', '', str(a.get('id') or ''))
    if not cid:
        raise ToolError('bad_input', 'id(관광공사 contentid)가 필요합니다.')
    items, _ = tour_call('detailCommon2', {'contentId': cid})
    if not items:
        raise ToolError('not_found', '그 id의 정보가 없습니다.')
    c = items[0]
    out = tour_item(c)
    out['homepage'] = re.sub(r'.*?href="([^"]+)".*', r'\1', c.get('homepage') or '') if 'href' in (c.get('homepage') or '') else _clean(c.get('homepage'))
    out['overview'] = _clean(c.get('overview'))[:600]
    out['modified'] = c.get('modifiedtime') or ''
    typ = str(c.get('contenttypeid') or '')
    if typ in INTRO_KEEP:
        try:
            intro, _ = tour_call('detailIntro2', {'contentId': cid, 'contentTypeId': typ})
            if intro:
                out['intro'] = {k: _clean(intro[0].get(k)) for k in INTRO_KEEP[typ] if _clean(intro[0].get(k))}
        except ToolError as e:
            out['intro_error'] = str(e)
    if typ == '32':
        try:
            rooms, _ = tour_call('detailInfo2', {'contentId': cid, 'contentTypeId': '32'})
            out['rooms'] = [{k: _clean(r.get(k)) for k in ('roomtitle', 'roombasecount', 'roommaxcount', 'roomoffseasonminfee1', 'roompeakseasonminfee1', 'roomsize2') if _clean(r.get(k))} for r in rooms[:8]]
        except ToolError:
            pass
    out['source'] = '한국관광공사 국문 관광정보(TourAPI)'
    return out


# ───────── 카카오 ─────────
def kakao_headers():
    k = key('KAKAO_REST_KEY')
    if not k:
        raise ToolError('no_key', '카카오 REST API 키(KAKAO_REST_KEY)가 서버에 없습니다.')
    return {'Authorization': 'KakaoAK ' + k}


def kakao_err(status, data, raw, what):
    msg = (data or {}).get('message') or (data or {}).get('msg') or raw[:120]
    code = (data or {}).get('code') or (data or {}).get('errorType') or ''
    hint = ''
    if status in (401, 403) or str(code) in ('-401', '-3', 'NotAuthorizedError', 'AccessDeniedError'):
        hint = (' — 카카오 디벨로퍼스 앱에서 「카카오맵」 사용 설정이 켜져 있는지 확인하세요.' if what == 'place'
                else ' — 카카오모빌리티 길찾기 권한이 아직 없는 것일 수 있습니다. 앱은 직선거리로 어림합니다.')
    raise ToolError('kakao_error', scrub(f'카카오 {what} 오류(HTTP {status}, {code}): {msg}{hint}'))


def tool_kakao_place(a):
    q = str(a.get('query') or '').strip()[:60]
    if not q:
        raise ToolError('bad_input', 'query가 비었습니다.')
    h = kakao_headers()
    spend('kakao_place')
    p = {'query': q, 'size': max(1, min(int(a.get('size') or 5), 15))}
    if a.get('lat') not in (None, '') and a.get('lng') not in (None, ''):
        p.update({'y': float(a['lat']), 'x': float(a['lng']), 'radius': max(100, min(int(a.get('radius_m') or 20000), 20000)), 'sort': 'accuracy'})
    status, data, raw = http_json(KAKAO_LOCAL + '?' + urllib.parse.urlencode(p), h)
    if status != 200 or not isinstance(data, dict):
        kakao_err(status, data, raw, 'place')
    out = []
    for d in data.get('documents') or []:
        out.append({'name': d.get('place_name'), 'category': d.get('category_name'), 'addr': d.get('road_address_name') or d.get('address_name'),
                    'lat': _num(d.get('y')), 'lng': _num(d.get('x')), 'tel': d.get('phone') or '', 'url': d.get('place_url') or '',
                    **({'dist_m': int(d['distance'])} if d.get('distance') else {})})
    return {'source': '카카오 로컬(장소 검색)', 'items': out}


def _pt(p, label):
    try:
        return float(p['lng']), float(p['lat'])
    except Exception:
        raise ToolError('bad_input', f'{label}에 lat·lng 숫자가 필요합니다.')


def tool_kakao_route(a):
    ox, oy = _pt(a.get('origin') or {}, 'origin')
    dx, dy = _pt(a.get('destination') or {}, 'destination')
    wps = [_pt(w, 'waypoints') for w in (a.get('waypoints') or [])[:5]]
    h = kakao_headers()
    spend('kakao_route')
    p = {'origin': f'{ox},{oy}', 'destination': f'{dx},{dy}', 'priority': 'RECOMMEND', 'summary': 'false'}
    if wps:
        p['waypoints'] = '|'.join(f'{x},{y}' for x, y in wps)
    status, data, raw = http_json(KAKAO_NAVI + '?' + urllib.parse.urlencode(p, safe=',|'), h)
    if status != 200 or not isinstance(data, dict):
        kakao_err(status, data, raw, 'route')
    r = (data.get('routes') or [{}])[0]
    if r.get('result_code', 0) != 0:
        raise ToolError('no_route', f"길을 찾지 못했습니다: {r.get('result_msg', '')}")
    s = r.get('summary') or {}
    legs = [{'minutes': round((x.get('duration') or 0) / 60), 'km': round((x.get('distance') or 0) / 1000, 1)} for x in (r.get('sections') or [])]
    return {'source': '카카오모빌리티 길찾기(자동차, 지금 교통 기준)', 'minutes': round((s.get('duration') or 0) / 60),
            'km': round((s.get('distance') or 0) / 1000, 1), 'toll_won': (s.get('fare') or {}).get('toll', 0), 'legs': legs,
            'at': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M KST')}


POINT = {'type': 'object', 'properties': {'lat': {'type': 'number'}, 'lng': {'type': 'number'}}, 'required': ['lat', 'lng']}
TYPE_ENUM = {'type': 'string', 'enum': list(TYPES), 'description': 'stay 숙박, sight 관광지, food 음식점, culture 문화시설, leisure 레포츠, festival 행사, shop 쇼핑, all 전체'}
TOOLS = [
    ('tour_near', '좌표 둘레의 관광공사 등록 장소(숙박·관광지·음식점 등)를 가까운 순으로. 좌표·주소·전화 포함.', tool_tour_near,
     {'type': 'object', 'properties': {'lat': {'type': 'number'}, 'lng': {'type': 'number'}, 'radius_m': {'type': 'integer', 'description': '최대 20000'},
                                       'type': TYPE_ENUM, 'rows': {'type': 'integer', 'description': '최대 50'}}, 'required': ['lat', 'lng']}),
    ('tour_search', '이름이나 낱말로 관광공사 등록 장소 찾기.', tool_tour_search,
     {'type': 'object', 'properties': {'keyword': {'type': 'string'}, 'type': TYPE_ENUM, 'rows': {'type': 'integer'}}, 'required': ['keyword']}),
    ('tour_detail', '관광공사 장소 한 곳의 소개·운영 시간·쉬는 날·주차, 숙박이면 체크인 시간과 객실 인원·비수기 최저가.', tool_tour_detail,
     {'type': 'object', 'properties': {'id': {'type': 'string', 'description': 'tour_near·tour_search의 id'}}, 'required': ['id']}),
    ('kakao_place', '카카오 장소 검색 — 이름으로 정확한 좌표·도로명 주소·전화. lat·lng를 주면 그 둘레에서 찾는다.', tool_kakao_place,
     {'type': 'object', 'properties': {'query': {'type': 'string'}, 'lat': {'type': 'number'}, 'lng': {'type': 'number'},
                                       'radius_m': {'type': 'integer'}, 'size': {'type': 'integer'}}, 'required': ['query']}),
    ('kakao_route', '카카오모빌리티 자동차 길찾기 — 걸리는 분·거리·통행료, 들르는 곳(최대 5)마다 구간 시간. 결과는 저장하지 않는다.', tool_kakao_route,
     {'type': 'object', 'properties': {'origin': POINT, 'destination': POINT, 'waypoints': {'type': 'array', 'items': POINT, 'maxItems': 5}},
      'required': ['origin', 'destination']}),
]
TOOL_MAP = {t[0]: t for t in TOOLS}


def rpc(msg):
    mid, method, params = msg.get('id'), msg.get('method'), msg.get('params') or {}
    if mid is None:   # 알림(notifications/*) — 답 없음
        return None
    if method == 'initialize':
        want = params.get('protocolVersion')
        return {'jsonrpc': '2.0', 'id': mid, 'result': {
            'protocolVersion': want if want in PROTOCOLS else PROTOCOLS[0],
            'capabilities': {'tools': {'listChanged': False}},
            'serverInfo': {'name': NAME, 'version': VERSION},
            'instructions': '한국 여행 자료(관광공사 TourAPI·카카오). 모두 읽기 전용. 값과 빈방은 실시간 예약 정보가 아니다.'}}
    if method == 'ping':
        return {'jsonrpc': '2.0', 'id': mid, 'result': {}}
    if method == 'tools/list':
        return {'jsonrpc': '2.0', 'id': mid, 'result': {'tools': [
            {'name': n, 'description': d, 'inputSchema': s, 'annotations': {'readOnlyHint': True, 'openWorldHint': True}} for n, d, _, s in TOOLS]}}
    if method == 'tools/call':
        t = TOOL_MAP.get(params.get('name'))
        if not t:
            return {'jsonrpc': '2.0', 'id': mid, 'error': {'code': -32602, 'message': 'unknown tool'}}
        try:
            out = t[2](params.get('arguments') or {})
            return {'jsonrpc': '2.0', 'id': mid, 'result': {'content': [{'type': 'text', 'text': json.dumps(out, ensure_ascii=False)}],
                                                             'structuredContent': out, 'isError': False}}
        except ToolError as e:
            err = {'error': e.code, 'message': str(e)}
        except (KeyError, ValueError, TypeError) as e:
            err = {'error': 'bad_input', 'message': f'입력을 읽지 못했습니다: {type(e).__name__}'}
        except Exception as e:
            err = {'error': 'internal', 'message': scrub(f'서버 오류: {type(e).__name__}')}
        return {'jsonrpc': '2.0', 'id': mid, 'result': {'content': [{'type': 'text', 'text': json.dumps(err, ensure_ascii=False)}],
                                                         'structuredContent': err, 'isError': True}}
    return {'jsonrpc': '2.0', 'id': mid, 'error': {'code': -32601, 'message': 'method not found'}}


def health(probe=False):
    h = {'ok': True, 'name': NAME, 'version': VERSION, 'tour_key': bool(key('DATA_GO_KR_KEY')), 'kakao_key': bool(key('KAKAO_REST_KEY')),
         'today': dict(_count.get('n') or {})}
    if probe:   # 각 도구를 한 번씩 — 결과는 됨/안 됨과 짧은 까닭만(키 값은 나오지 않음)
        tests = [('tour', tool_tour_search, {'keyword': '성산일출봉', 'rows': 1}),
                 ('kakao_place', tool_kakao_place, {'query': '성산일출봉', 'size': 1}),
                 ('kakao_route', tool_kakao_route, {'origin': {'lat': 33.4996, 'lng': 126.5312}, 'destination': {'lat': 33.4614, 'lng': 126.9349}})]
        h['probe'] = {}
        for name, fn, arg in tests:
            try:
                r = fn(arg)
                h['probe'][name] = 'ok' + (f" ({r.get('minutes')}분)" if 'minutes' in r else f" ({len(r.get('items') or [])}건)")
            except ToolError as e:
                h['probe'][name] = f'{e.code}: {e}'
    return h


class H(BaseHTTPRequestHandler):
    server_version = 'seoks-travel'
    sys_version = ''

    def log_message(self, fmt, *args):   # 주소 줄에 키가 없으니 짧게만
        sys.stderr.write('%s %s\n' % (self.command, self.path.split('?')[0]))

    def _send(self, code, obj=None, ctype='application/json'):
        b = b'' if obj is None else json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        if obj is not None:
            self.send_header('Content-Type', ctype + '; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        if b:
            self.wfile.write(b)

    def do_GET(self):
        path = self.path.split('?')[0]
        if path == '/health':
            return self._send(200, health(probe='probe=1' in self.path))
        if path in ('/mcp', '/mcp/'):
            self.send_response(405); self.send_header('Allow', 'POST'); self.send_header('Content-Length', '0'); self.end_headers(); return
        self._send(404, {'error': 'not found'})

    def do_DELETE(self):
        self._send(405 if self.path.startswith('/mcp') else 404, None)

    def do_POST(self):
        if self.path.split('?')[0] not in ('/mcp', '/mcp/'):
            return self._send(404, {'error': 'not found'})
        n = int(self.headers.get('Content-Length') or 0)
        if n <= 0 or n > 64000:
            return self._send(413 if n > 64000 else 400, {'error': 'bad body'})
        try:
            msg = json.loads(self.rfile.read(n))
        except Exception:
            return self._send(400, {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'parse error'}})
        if isinstance(msg, list):
            outs = [o for o in (rpc(m) for m in msg if isinstance(m, dict)) if o]
            return self._send(200, outs) if outs else self._send(202)
        if not isinstance(msg, dict):
            return self._send(400, {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32600, 'message': 'invalid request'}})
        out = rpc(msg)
        return self._send(200, out) if out else self._send(202)


def main():
    a = sys.argv[1:]
    if not a or a[0] != 'serve':
        print(__doc__); return
    get = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    CFG['key_dir'] = get('--key-dir', CFG['key_dir'])
    CFG['state'] = get('--state')
    if CFG['state']:
        os.makedirs(CFG['state'], exist_ok=True)
    _load_count()
    srv = ThreadingHTTPServer((get('--host', '127.0.0.1'), int(get('--port', '8850'))), H)
    srv.daemon_threads = True
    srv.serve_forever()


if __name__ == '__main__':
    main()
