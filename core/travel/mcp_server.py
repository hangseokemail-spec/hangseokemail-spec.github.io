#!/usr/bin/env python3
"""석스 여행 — 「우리 가족 여행 지도」가 부르는 작은 MCP 서버(2026-12-18, 석스님 "둘 다 붙이자").

한국관광공사 국문 관광정보(KorService2, 공공데이터포털 15101578)와 카카오(장소 검색·자동차 길찾기)를
읽기 전용 도구 다섯 개로 내놓는다. claude.ai 사용자 지정 커넥터 주소: https://<호스트>/mcp
- 키는 /etc/seoks/secrets.env 에만 있고(DATA_GO_KR_KEY, KAKAO_REST_KEY), 설치 스크립트가 그 두 줄만
  /run/seoks-travel/ 에 옮긴다. 키 값은 응답·로그 어디에도 내보내지 않는다.
- 카카오 길찾기 결과는 저장(캐시)하지 않는다 — 카카오모빌리티 이용 조건.
- 하루 호출 상한(도구별)과 분당 상한으로 키 할당량을 지킨다.
- 아고다 요금(agoda_rates, 12/18 석스님 "아고다 api 받을 수 있게"): 아고다 제휴 Long Tail 검색 API(Affiliate Lite API V2.0).
  AGODA_SITE_ID·AGODA_API_KEY 두 키가 다 있을 때만 도구 목록에 나온다(없으면 조용히 빠지고 앱은 관광공사·웹 검색 그대로).
  주소를 담당자가 따로 주면 AGODA_ENDPOINT에 넣는다. 아고다 약관(4.1.6)에 따라 요금은 저장하지 않는다.
- 가족 여행 지도 앱(2.0, 12/18 석스님 "카카오맵으로 바꾸고 싶으니까 그렇게 가자"): https://<호스트>/ 에 앱. 비밀번호(옛 앱과 같은
  것 — 섞은 값만 비공개 장부 travel/gate.json)로 열고 이 기기를 1년 기억(서명 쿠키). 가족 자료·사진은 --private 폴더(비공개 장부
  travel/ 사본, 공개 저장소에 없음), 새 기록·올린 사진은 --state/app 에. 코스 추천은 공용 Claude API 키(ANTHROPIC_API_KEY, _B).
- 「여행 계획 세우기」 공개판(3.0, 12/20 석스님 "여행 지도는 새로운 코스 짜기 연습용으로 … 개인정보 다 빠지면 공개로 돌려"): `--public`이면
  비밀번호 문 없이 누구나 열고, 가족 기록(seed·사진으로 찾은 여행)은 아예 내보내지 않으며 사진 길(/photos/ /video/ /tk/ /at/ /up/ /api/photo)은 닫는다
  (기록은 성장 앨범 '장소'로 옮김). 장소 찾기·길찾기 도구(/api/tool/*)만 열쇠 없이, IP마다 분당 20번. 서버 Claude(/api/ai)·함께 쓰는 기록(/api/store)·
  코스 후보(/api/cand)는 주인 열쇠(같은 비밀번호)로 연 기기만.
표준 라이브러리만 쓴다. 실행: python3 -I mcp_server.py serve --port 8850 --key-dir /run/seoks-travel --state /var/lib/seoks-travel
"""
import base64, hashlib, hmac, json, mimetypes, os, re, secrets, sys, time, threading, urllib.parse, urllib.request, urllib.error, datetime as dt
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

NAME, VERSION = 'seoks-travel', '3.0.0'
ALBUM_THUMBS = os.environ.get('TRAVEL_ALBUM_THUMBS', '/srv/album/out/thumbs')   # 앨범 미리보기(읽기만, /at/<id>.webp)
PROTOCOLS = ['2025-06-18', '2025-03-26', '2024-11-05']
TOUR = 'https://apis.data.go.kr/B551011/KorService2/'
LODGING = 'https://apis.data.go.kr/1741000/lodgings'   # 행정안전부_문화_숙박업 조회서비스(공공데이터포털 15155124), 같은 DATA_GO_KR_KEY
KAKAO_LOCAL = 'https://dapi.kakao.com/v2/local/search/keyword.json'
KAKAO_NAVI = 'https://apis-navi.kakaomobility.com/v1/directions'
KAKAO_CAT = 'https://dapi.kakao.com/v2/local/search/category.json'
KAKAO_REG = 'https://dapi.kakao.com/v2/local/geo/coord2regioncode.json'
AGODA_DEFAULT = 'https://affiliateapi7643.agoda.com/affiliateservice/lt_v1'   # Affiliate Lite API V2.0 문서의 주소(https는 담당자 요청)
AGODA_SORT = ['Recommended', 'PriceAsc', 'PriceDesc', 'StarRatingDesc', 'StarRatingAsc', 'AllGuestsReviewScore',
              'BusinessTravellerReviewScore', 'CouplesReviewScore', 'SoloTravllersReviewScore', 'FamiliesWithYoungReviewScore',
              'FamiliesWithTeenReviewScore', 'GroupsReviewScore']
TYPES = {'stay': '32', 'sight': '12', 'food': '39', 'culture': '14', 'leisure': '28', 'festival': '15', 'shop': '38', 'all': ''}
DAY_CAP = {'tour': 900, 'kakao_place': 3000, 'kakao_route': 1500, 'agoda': 500, 'lodging': 500}   # 관광공사 개발계정 1,000/일보다 아래로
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
    for k in ('DATA_GO_KR_KEY', 'KAKAO_REST_KEY', 'AGODA_SITE_ID', 'AGODA_API_KEY'):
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
            raise ToolError('rate_limited', '1분 안에 요청이 너무 많았습니다. 잠시 뒤 다시 해 주세요.')
        if _count['n'].get(bucket, 0) >= DAY_CAP[bucket]:
            raise ToolError('daily_cap', f'오늘 {bucket} 호출 상한({DAY_CAP[bucket]})을 다 썼습니다. 내일 다시 쓸 수 있습니다.')
        _minute.append(now)
        _count['n'][bucket] = _count['n'].get(bucket, 0) + 1
        _save_count()


class ToolError(Exception):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def http_json(url, headers=None, timeout=12, body=None):
    req = urllib.request.Request(url, data=body, headers={'User-Agent': 'seoks-travel/1.0', **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            if r.headers.get('Content-Encoding') == 'gzip':
                import gzip
                raw = gzip.decompress(raw)
            body = raw.decode('utf-8', 'replace')
            status = r.status
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', 'replace')
        status = e.code
    except Exception as e:
        raise ToolError('upstream_unreachable', scrub(f'상대 서버에 연결하지 못했습니다: {type(e).__name__}'))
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
                else ' — 카카오모빌리티 길찾기 권한이 아직 없는 것일 수 있습니다. 앱은 직선거리로 추정합니다.')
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
    out = {'source': '카카오모빌리티 길찾기(자동차, 지금 교통 기준)', 'minutes': round((s.get('duration') or 0) / 60),
           'km': round((s.get('distance') or 0) / 1000, 1), 'toll_won': (s.get('fare') or {}).get('toll', 0), 'legs': legs,
           'at': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M KST')}
    if a.get('path'):   # 지도에 실제 도로를 그리려고 — 구간마다 [위도, 경도] 목록, 너무 길면 솎는다
        paths = []
        for sec in (r.get('sections') or []):
            v = [c for road in (sec.get('roads') or []) for c in (road.get('vertexes') or [])]
            pts = [[round(v[i + 1], 5), round(v[i], 5)] for i in range(0, len(v) - 1, 2)]
            step = max(1, len(pts) // 100)
            paths.append(pts[::step] + ([pts[-1]] if pts and (len(pts) - 1) % step else []))
        out['paths'] = paths
    return out


# ───────── 행정안전부 숙박업 인허가(영업 중인지) ─────────
LODGING_OPS = ['/info', '', '/getInfo']   # 문서에 작업 주소가 없어 차례로 시도하고, 맞은 것을 기억한다
_lodging_op = {'v': None}
_PICK = {
    'name': ['BPLC_NM', 'bplcNm', 'bplcnm'],
    'status': ['DTL_SALS_STTS_NM', 'SALS_STTS_NM', 'dtlStateNm', 'trdStateNm', 'SALS_STTS_CD'],
    'addr': ['ROAD_NM_ADDR', 'rdnWhlAddr', 'LOTNO_ADDR', 'siteWhlAddr'],
    'lot_addr': ['LOTNO_ADDR', 'siteWhlAddr'],
    'permit': ['LCPMT_YMD', 'apvPermYmd'],
    'closed': ['CLSBIZ_YMD', 'dcbYmd'],
    'tel': ['TELNO', 'siteTel'],
    'kind': ['BZSTAT_SE_NM', 'uptaeNm', 'CULT_BZTP_NM'],
    'rooms_single': ['KSRM_CNT'], 'rooms_double': ['WSRM_CNT'],
    'updated': ['DAT_UPDT_PNT', 'lastModTs'],
}


def _pick(it, names):
    for n in names:
        v = it.get(n)
        if v not in (None, ''):
            return str(v).strip()
    return ''


def _find_rows(data):
    """응답 모양이 문서에 없어, 사업장명(BPLC_NM)이 든 사전 목록을 찾아 돌려준다."""
    stack = [data]
    while stack:
        x = stack.pop()
        if isinstance(x, list):
            if x and all(isinstance(r, dict) for r in x) and any(_pick(r, _PICK['name']) for r in x):
                return x
            stack.extend(x)
        elif isinstance(x, dict):
            if _pick(x, _PICK['name']):
                return [x]
            stack.extend(x.values())
    return []


def lodging_call(params):
    k = key('DATA_GO_KR_KEY')
    if not k:
        raise ToolError('no_key', '공공데이터 키(DATA_GO_KR_KEY)가 서버에 없습니다.')
    spend('lodging')
    sk = k if '%' in k else urllib.parse.quote(k, safe='')
    q = urllib.parse.urlencode({'pageNo': 1, 'numOfRows': 100, 'returnType': 'json', **params})
    last = ''
    for op in ([_lodging_op['v']] if _lodging_op['v'] is not None else LODGING_OPS):
        status, data, raw = http_json(LODGING + op + '?serviceKey=' + sk + '&' + q)
        if status == 200 and isinstance(data, (dict, list)):
            head = (data.get('response') or {}).get('header') or data.get('header') or {} if isinstance(data, dict) else {}
            code = str(head.get('resultCode') or '')
            if code not in ('', '0', '00', '0000', 'INFO-000'):
                last = f"{code} {head.get('resultMsg', '')}"
                continue
            _lodging_op['v'] = op
            return _find_rows(data)
        m = re.search(r'<returnAuthMsg>([^<]+)|<resultMsg>([^<]+)|<errMsg>([^<]+)', raw)
        last = f'HTTP {status} ' + next((g for g in (m.groups() if m else ()) if g), raw[:80])
    hint = ' — 공공데이터포털에서 「행정안전부_문화_숙박업 조회서비스」 활용신청 승인(보통 1~2시간)이 났는지 확인하세요.' if ('SERVICE' in last.upper() or 'HTTP 40' in last) else ''
    raise ToolError('lodging_error', scrub(f'숙박업 인허가 응답 오류: {last}{hint}'))


def tool_lodging_status(a):
    name = str(a.get('name') or '').strip()
    if len(name) < 2:
        raise ToolError('bad_input', '숙소 이름(name)을 두 글자 이상 넣으세요.')
    rows = lodging_call({'cond[BPLC_NM::LIKE]': name})
    hint = str(a.get('addr_hint') or '').strip()
    out = []
    for it in rows:
        r = {k: _pick(it, v) for k, v in _PICK.items()}
        if hint and hint not in (r['addr'] + ' ' + r['lot_addr']):
            continue
        st = r['status']
        r['open'] = None if not st else (('영업' in st or '정상' in st or st in ('01', '1')) and '폐업' not in st and '휴업' not in st)
        out.append({k: v for k, v in r.items() if v not in ('', None)})
    if a.get('open_only', True):
        out = [r for r in out if r.get('open') is not False]
    return {'source': '행정안전부 숙박업 인허가(공공데이터포털) — 지자체 인허가 대장 기준, 실제 영업과 다를 수 있음',
            'query': name, 'items': out[:20], 'total': len(out)}


# ───────── 아고다(제휴 Long Tail 검색 API) ─────────
def agoda_ready():
    return bool(key('AGODA_SITE_ID') and key('AGODA_API_KEY'))


def _day(v, label):
    try:
        return dt.date.fromisoformat(str(v)[:10])
    except ValueError:
        raise ToolError('bad_input', f'{label}는 YYYY-MM-DD 날짜여야 합니다.')


def tool_agoda_rates(a):
    if not agoda_ready():
        raise ToolError('no_key', '아고다 제휴 키(AGODA_SITE_ID·AGODA_API_KEY)가 서버에 없습니다.')
    cin, cout = _day(a.get('check_in'), 'check_in'), _day(a.get('check_out'), 'check_out')
    today = dt.datetime.now(KST).date()
    if cin < today or cout <= cin or (cout - cin).days > 30:
        raise ToolError('bad_input', '날짜를 확인하세요: 오늘 이후 체크인, 체크아웃은 체크인 뒤 30박 안.')
    adults = max(1, min(int(a.get('adults') or 2), 10))
    ages = [max(0, min(int(x), 17)) for x in (a.get('child_ages') or [])][:6]
    kids = int(a.get('children') if a.get('children') not in (None, '') else len(ages))
    if kids != len(ages):
        raise ToolError('bad_input', 'children 수와 child_ages 길이가 같아야 합니다(아이 나이를 모두 넣으세요).')
    add = {'currency': str(a.get('currency') or 'KRW')[:3].upper(), 'language': str(a.get('language') or 'ko-kr')[:5],
           'occupancy': {'numberOfAdult': adults, 'numberOfChildren': kids, **({'childrenAges': ages} if ages else {})}}
    crit = {'checkInDate': cin.isoformat(), 'checkOutDate': cout.isoformat(), 'additional': add}
    hids = [int(x) for x in (a.get('hotel_ids') or [])][:30]
    if hids:
        crit['hotelId'] = hids
    elif a.get('city_id') not in (None, ''):
        crit['cityId'] = int(a['city_id'])
        add['maxResult'] = max(1, min(int(a.get('max_result') or 10), 30))
        add['sortBy'] = a.get('sort') if a.get('sort') in AGODA_SORT else 'Recommended'
        if a.get('min_star') not in (None, ''):
            add['minimumStarRating'] = max(0, min(float(a['min_star']), 5))
        if a.get('min_review') not in (None, ''):
            add['minimumReviewScore'] = max(1, min(float(a['min_review']), 10))
        if a.get('max_daily_rate') not in (None, ''):
            add['dailyRate'] = {'minimum': 0, 'maximum': max(1, float(a['max_daily_rate']))}
    else:
        raise ToolError('bad_input', 'city_id(아고다 도시 번호)나 hotel_ids(아고다 숙소 번호) 가운데 하나가 필요합니다.')
    spend('agoda')
    url = key('AGODA_ENDPOINT') or AGODA_DEFAULT
    if not url.startswith('https://'):
        raise ToolError('insecure', '아고다 주소가 https가 아니라 키를 보내지 않았습니다(AGODA_ENDPOINT를 https로).')
    h = {'Authorization': key('AGODA_SITE_ID') + ':' + key('AGODA_API_KEY'), 'Content-Type': 'application/json',
         'Accept-Encoding': 'gzip'}
    status, data, raw = http_json(url, h, timeout=20, body=json.dumps({'criteria': crit}).encode())
    if isinstance(data, dict) and data.get('error'):
        e = data['error']
        if str(e.get('id')) == '911':
            return {'source': '아고다 제휴 검색(Long Tail API)', 'items': [], 'note': '이 조건에 빈방이 없습니다.'}
        raise ToolError('agoda_error', scrub(f"아고다 오류 {e.get('id')}: {e.get('message', '')}"))
    if status != 200 or not isinstance(data, dict):
        hint = {401: ' — 사이트 ID·API 키가 맞는지, 서버 IP(3.34.169.45)가 허용됐는지 담당자에게 확인하세요.',
                403: ' — 약관 위반이나 호출 한도 초과로 막혔습니다. 아고다 담당자에게 문의하세요.'}.get(status, '')
        raise ToolError('agoda_error', scrub(f'아고다 응답 오류(HTTP {status}){hint}'))
    out = []
    for r in data.get('results') or []:
        out.append({'agoda_id': r.get('hotelId'), 'name': r.get('hotelName'), 'room': r.get('roomtypeName') or '',
                    'star': r.get('starRating'), 'review': r.get('reviewScore'), 'review_count': r.get('reviewCount'),
                    'currency': r.get('currency'), 'nightly': r.get('dailyRate'), 'was': r.get('crossedOutRate'),
                    'discount_pct': r.get('discountPercentage'), 'breakfast': bool(r.get('includeBreakfast')),
                    'wifi': bool(r.get('freeWifi')), 'image': r.get('imageURL') or '', 'url': r.get('landingURL') or ''})
    return {'source': '아고다 제휴 검색(Long Tail API) — 세금·봉사료 빼기 전 1박 값, 예약 화면 값과 다를 수 있음',
            'at': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M KST'), 'nights': (cout - cin).days, 'items': out}


POINT = {'type': 'object', 'properties': {'lat': {'type': 'number'}, 'lng': {'type': 'number'}}, 'required': ['lat', 'lng']}
TYPE_ENUM = {'type': 'string', 'enum': list(TYPES), 'description': 'stay 숙박, sight 관광지, food 음식점, culture 문화시설, leisure 레포츠, festival 행사, shop 쇼핑, all 전체'}
TOOLS = [
    ('tour_near', '좌표 주변의 관광공사 등록 장소(숙박·관광지·음식점 등)를 가까운 순으로. 좌표·주소·전화 포함.', tool_tour_near,
     {'type': 'object', 'properties': {'lat': {'type': 'number'}, 'lng': {'type': 'number'}, 'radius_m': {'type': 'integer', 'description': '최대 20000'},
                                       'type': TYPE_ENUM, 'rows': {'type': 'integer', 'description': '최대 50'}}, 'required': ['lat', 'lng']}),
    ('tour_search', '이름이나 낱말로 관광공사 등록 장소 찾기.', tool_tour_search,
     {'type': 'object', 'properties': {'keyword': {'type': 'string'}, 'type': TYPE_ENUM, 'rows': {'type': 'integer'}}, 'required': ['keyword']}),
    ('tour_detail', '관광공사 장소 한 곳의 소개·운영 시간·쉬는 날·주차, 숙박이면 체크인 시간과 객실 인원·비수기 최저가.', tool_tour_detail,
     {'type': 'object', 'properties': {'id': {'type': 'string', 'description': 'tour_near·tour_search의 id'}}, 'required': ['id']}),
    ('kakao_place', '카카오 장소 검색 — 이름으로 정확한 좌표·도로명 주소·전화. lat·lng를 주면 그 주변에서 찾는다.', tool_kakao_place,
     {'type': 'object', 'properties': {'query': {'type': 'string'}, 'lat': {'type': 'number'}, 'lng': {'type': 'number'},
                                       'radius_m': {'type': 'integer'}, 'size': {'type': 'integer'}}, 'required': ['query']}),
    ('kakao_route', '카카오모빌리티 자동차 길찾기 — 걸리는 분·거리·통행료, 들르는 곳(최대 5)마다 구간 시간. 결과는 저장하지 않는다.', tool_kakao_route,
     {'type': 'object', 'properties': {'origin': POINT, 'destination': POINT, 'waypoints': {'type': 'array', 'items': POINT, 'maxItems': 5}, 'path': {'type': 'boolean', 'description': 'true면 실제 도로 좌표(구간별)를 함께'}},
      'required': ['origin', 'destination']}),
    ('lodging_status', '행정안전부 숙박업 인허가 — 숙소 이름으로 영업 중인지(영업·휴업·폐업), 인허가일, 도로명 주소, 전화. addr_hint로 시군 이름을 주면 그 주소만. 기본은 폐업 뺌.', tool_lodging_status,
     {'type': 'object', 'properties': {'name': {'type': 'string'}, 'addr_hint': {'type': 'string', 'description': '예: 통영, 서귀포시'},
                                       'open_only': {'type': 'boolean', 'description': '기본 true'}}, 'required': ['name']}),
]
AGODA_TOOL = ('agoda_rates', '아고다 실시간 1박 요금·할인·조식 여부(제휴 Long Tail API). 도시 번호(city_id)로 최대 30곳, 또는 숙소 번호(hotel_ids) 목록으로. 요금은 저장하지 않는다.',
              tool_agoda_rates,
              {'type': 'object', 'properties': {
                  'check_in': {'type': 'string', 'description': 'YYYY-MM-DD'}, 'check_out': {'type': 'string', 'description': 'YYYY-MM-DD'},
                  'city_id': {'type': 'integer', 'description': '아고다 도시 번호'}, 'hotel_ids': {'type': 'array', 'items': {'type': 'integer'}, 'maxItems': 30},
                  'adults': {'type': 'integer'}, 'children': {'type': 'integer'}, 'child_ages': {'type': 'array', 'items': {'type': 'integer'}},
                  'currency': {'type': 'string', 'description': '기본 KRW'}, 'language': {'type': 'string', 'description': '기본 ko-kr'},
                  'max_result': {'type': 'integer', 'description': '도시 검색 1~30'}, 'sort': {'type': 'string', 'enum': AGODA_SORT},
                  'min_star': {'type': 'number'}, 'min_review': {'type': 'number'}, 'max_daily_rate': {'type': 'number'}},
               'required': ['check_in', 'check_out']})


def active_tools():
    return TOOLS + ([AGODA_TOOL] if agoda_ready() else [])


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
            'instructions': '한국 여행 자료(관광공사 TourAPI·카카오·행안부 숙박업 인허가, 키가 있으면 아고다 요금). 모두 읽기 전용. 관광공사 값은 실시간이 아니고, 아고다 agoda_rates만 실시간 요금이다.'}}
    if method == 'ping':
        return {'jsonrpc': '2.0', 'id': mid, 'result': {}}
    if method == 'tools/list':
        return {'jsonrpc': '2.0', 'id': mid, 'result': {'tools': [
            {'name': n, 'description': d, 'inputSchema': s, 'annotations': {'readOnlyHint': True, 'openWorldHint': True}} for n, d, _, s in active_tools()]}}
    if method == 'tools/call':
        t = {x[0]: x for x in active_tools()}.get(params.get('name'))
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


def _photo_status():
    """사진 타이머 상태(photo_inbox.py status.json) — 숫자·낱말만."""
    try:
        with open(os.path.join(CFG.get('inbox') or '', 'status.json')) as f:
            d = json.load(f)
        return {k: d[k] for k in ('mode', 'album_index', 'album_index_geo', 'album_trips', 'built', 'written', 'share_write', 'trips', 'build_error', 'at') if k in d}
    except (OSError, ValueError, TypeError):
        return None


def health(probe=False):
    h = {'ok': True, 'name': NAME, 'version': VERSION, 'tour_key': bool(key('DATA_GO_KR_KEY')), 'kakao_key': bool(key('KAKAO_REST_KEY')),
         'agoda_key': agoda_ready(), 'kakao_js_key': bool(key('KAKAO_JS_KEY')),
         'ai_key': bool(_ai_keys()), 'ai_keys': len(_ai_keys()), 'ai_last': dict(_ai_last), 'public': bool(CFG.get('public')), 'app_seed': 0 if CFG.get('public') else len(_seed()), 'auto_trips': 0 if CFG.get('public') else len(_auto_trips(_seed())), 'photos': _photo_status(), 'album_thumbs': os.access(ALBUM_THUMBS, os.R_OK | os.X_OK), 'app_gate': _gate() is not None,
         'today': dict(_count.get('n') or {})}
    if probe:   # 각 도구를 한 번씩 — 결과는 됨/안 됨과 짧은 까닭만(키 값은 나오지 않음)
        tests = [('tour', tool_tour_search, {'keyword': '성산일출봉', 'rows': 1}),
                 ('kakao_place', tool_kakao_place, {'query': '성산일출봉', 'size': 1}),
                 ('lodging', tool_lodging_status, {'name': '해비치', 'addr_hint': '서귀포', 'open_only': False}),
                 ('kakao_route', tool_kakao_route, {'origin': {'lat': 33.4996, 'lng': 126.5312}, 'destination': {'lat': 33.4614, 'lng': 126.9349}})]
        h['probe'] = {}
        for name, fn, arg in tests:
            try:
                r = fn(arg)
                h['probe'][name] = 'ok' + (f" ({r.get('minutes')}분)" if 'minutes' in r else f" ({len(r.get('items') or [])}건)")
            except ToolError as e:
                h['probe'][name] = f'{e.code}: {e}'
    return h



# ───────── 가족 여행 지도 앱(2.0) ─────────
APP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app')
COOKIE = 'tv_auth'
AUTH_DAYS = 365
AI_DAY_CAP = 200          # 하루 Claude 부르기 상한(코스 5개 = 5번, 숙소·시간표 각 1번)
AI_MODEL = 'claude-opus-5-6'
_fail = {}                # ip -> [실패 시각들](하루치)
_fail_lock, _pw_lock = threading.Lock(), threading.Lock()
NEW_PW_MIN = 8            # 새로 정하는 비밀번호부터. 지금 쓰는 짧은 비밀번호로도 계속 들어간다
_ai = {'day': '', 'n': 0}
_store_lock = threading.Lock()


def _appdir():
    d = os.path.join(CFG['state'] or '/tmp/seoks-travel', 'app')
    os.makedirs(os.path.join(d, 'up'), exist_ok=True)
    return d


def _secret():
    p = os.path.join(_appdir(), 'cookie.key')
    try:
        with open(p, 'rb') as f:
            k = f.read()
            if len(k) >= 32:
                return k
    except OSError:
        pass
    k = secrets.token_bytes(32)
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'wb') as f:
        f.write(k)
    return k


def _gate():
    """비밀번호 섞은 값 {salt, it, h}. 바꾼 것(state) > 장부 사본(private). 없으면 None."""
    for p in (os.path.join(_appdir(), 'gate.json'), os.path.join(CFG.get('private') or '', 'gate.json')):
        try:
            with open(p, encoding='utf-8') as f:
                g = json.load(f)
            if g.get('h') and g.get('salt'):
                return g
        except (OSError, ValueError):
            continue
    return None


def _pw_ok(pw, g):
    d = hashlib.pbkdf2_hmac('sha256', pw.encode(), base64.b64decode(g['salt']), int(g.get('it') or 150000), 32)
    return hmac.compare_digest(base64.b64encode(d).decode(), g['h'])


def _token(g=None):
    """g는 비밀번호를 확인할 때 쓴 기록. 그사이 바뀌었으면 이 쿠키는 열리지 않는다."""
    g = g or _gate() or {}
    exp = int(time.time()) + AUTH_DAYS * 86400 - secrets.randbelow(86400)   # 하루 안에서 흩어 기기마다 다른 값
    gv = hashlib.sha256((g.get('h') or '').encode()).hexdigest()[:8]   # 비밀번호를 바꾸면 옛 기기 기억이 풀린다
    msg = f'{exp}.{gv}'
    sig = hmac.new(_secret(), msg.encode(), hashlib.sha256).hexdigest()
    return f'{msg}.{sig}'


def _authed(handler):
    c = handler.headers.get('Cookie') or ''
    m = re.search(COOKIE + r'=([0-9]+\.[0-9a-f]{8}\.[0-9a-f]{64})', c)
    if not m:
        return False
    exp, gv, sig = m.group(1).split('.')
    want = hmac.new(_secret(), f'{exp}.{gv}'.encode(), hashlib.sha256).hexdigest()
    g = _gate() or {}
    return hmac.compare_digest(sig, want) and int(exp) > time.time() and gv == hashlib.sha256((g.get('h') or '').encode()).hexdigest()[:8]


def _ip(handler):
    return (handler.headers.get('X-Forwarded-For') or handler.client_address[0]).split(',')[0].strip()


def _who(handler):
    """틀린 횟수를 셀 칸. 전에 비밀번호로 들어왔던 기기(지금 비밀번호와 달라도)는 그 기기만 따로, 나머지는 주소마다."""
    m = re.search(COOKIE + r'=(([0-9]+)\.[0-9a-f]{8})\.([0-9a-f]{64})', handler.headers.get('Cookie') or '')
    if m and int(m.group(2)) > time.time() and hmac.compare_digest(m.group(3), hmac.new(_secret(), m.group(1).encode(), hashlib.sha256).hexdigest()):
        return 'dev:' + hashlib.sha256(m.group(3).encode()).hexdigest()[:16]
    return _ip(handler)


def _slow_down(who):
    """비밀번호를 보기 전에 부른다. 막혀 있으면 남은 초, 아니면 먼저 한 번 틀린 것으로 적고 0(맞으면 _passed가 지움). 8번째부터 5분, 여덟 번마다 두 배(하루까지). 처음 보는 기기 전체는 10분에 40번, 하루 200번까지."""
    now = time.time()
    with _fail_lock:
        for k in list(_fail):
            _fail[k] = [t for t in _fail[k] if now - t < 86400]
            if not _fail[k]:
                del _fail[k]
        lst = _fail.get(who, [])
        left = lst[-1] + min(86400, 300 * 2 ** (len(lst) // 8 - 1)) - now if len(lst) >= 8 else 0
        if not who.startswith('dev:'):
            every = sorted(t for v in _fail.values() for t in v)
            for n, win in ((40, 600), (200, 86400)):
                if len(every) >= n:
                    left = max(left, every[-n] + win - now)
        if left <= 0:
            _fail.setdefault(who, []).append(now)
        return max(0, left)


def _passed(who):
    with _fail_lock:
        _fail.pop(who, None)


def _wait_msg(sec):
    m = max(1, int(-(-sec // 60)))
    return f'여러 번 틀려 막혔습니다. {m}분 뒤에 다시 해 주세요.' if m < 60 else f'여러 번 틀려 막혔습니다. {-(-m // 60)}시간 뒤에 다시 해 주세요.'


def _store_path():
    return os.path.join(_appdir(), 'store.json')


def _store_read():
    try:
        with open(_store_path(), encoding='utf-8') as f:
            d = json.load(f)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        raise ToolError('store_broken', '기록 파일을 읽지 못했습니다(백업에서 되살려야 함)')
    if not isinstance(d, dict):
        raise ToolError('store_broken', '기록 파일 형식이 올바르지 않습니다')
    return d


def _store_write(d):
    p = _store_path()
    t = p + '.tmp'
    with open(t, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(t, p)
    # 날마다 한 벌 남김(14일) — 실수로 지워도 되살릴 수 있게
    day = dt.datetime.now(KST).strftime('%Y%m%d')
    b = os.path.join(_appdir(), 'backup')
    os.makedirs(b, exist_ok=True)
    bp = os.path.join(b, f'store-{day}.json')
    if not os.path.exists(bp):
        with open(bp, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False)
        olds = sorted(x for x in os.listdir(b) if x.startswith('store-'))
        for x in olds[:-14]:
            try:
                os.remove(os.path.join(b, x))
            except OSError:
                pass


def _seed():
    try:
        with open(os.path.join(CFG.get('private') or '', 'seed.json'), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


# ───────── 사진으로 찾은 여행(photo_inbox.py가 만든 --inbox/auto_trips.json) ─────────
_auto = {'m': None, 'trips': []}
_names_busy = threading.Lock()


def _llkey(ll):
    return f'{ll[0]:.3f},{ll[1]:.3f}'


def _names_path():
    return os.path.join(_appdir(), 'auto_names.json')


def _names():
    try:
        with open(_names_path(), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _short_region(n):
    n = (n or '').strip()
    return n[:-1] if len(n) > 2 and n[-1] in '시군구' else n


def _name_one(ll):
    """좌표 → {name, kind, region}. 가까운 관광명소·문화시설, 없으면 동네 이름."""
    h = kakao_headers()
    lat, lng = ll
    out = {'name': '', 'kind': '', 'region': ''}
    spend('kakao_place')
    st, d, _ = http_json(KAKAO_REG + '?' + urllib.parse.urlencode({'x': lng, 'y': lat}), h)
    if st == 200 and isinstance(d, dict):
        r = next((x for x in d.get('documents') or [] if x.get('region_type') == 'H'), None) or (d.get('documents') or [{}])[0]
        out['region'] = _short_region(r.get('region_2depth_name')) or _short_region(r.get('region_1depth_name'))
        out['name'] = ' '.join(x for x in (r.get('region_2depth_name'), r.get('region_3depth_name')) if x)
    for cat, kind, rad in (('AT4', '명소', 500), ('CT1', '문화', 400), ('AD5', '숙소', 150)):
        spend('kakao_place')
        st, d, _ = http_json(KAKAO_CAT + '?' + urllib.parse.urlencode({'category_group_code': cat, 'x': lng, 'y': lat, 'radius': rad, 'sort': 'distance', 'size': 1}), h)
        doc = (d.get('documents') or [None])[0] if st == 200 and isinstance(d, dict) else None
        if doc:
            out.update(name=doc.get('place_name') or out['name'], kind=kind)
            break
    return out


def _name_all(keys):
    if not _names_busy.acquire(blocking=False):
        return
    try:
        names = _names()
        for k in keys[:150]:
            if k in names:
                continue
            try:
                names[k] = _name_one([float(x) for x in k.split(',')])
            except ToolError:
                break        # 키 없음·하루 한도 — 다음 번에
            except Exception:
                names[k] = {'name': '', 'kind': '', 'region': ''}
        tmp = _names_path() + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(names, f, ensure_ascii=False)
        os.replace(tmp, _names_path())
    finally:
        _names_busy.release()


def _auto_trips(seed):
    """사진으로 찾은 여행 — 이미 적어 둔 여행(씨앗·앱에서 만든 여행)과 날짜가 겹치면 뺀다."""
    p = os.path.join(CFG.get('inbox') or '', 'auto_trips.json')
    try:
        m = os.path.getmtime(p)
        if _auto['m'] != m:
            with open(p, encoding='utf-8') as f:
                _auto.update(m=m, trips=json.load(f).get('trips') or [])
    except (OSError, ValueError, AttributeError):
        return []
    have = [(t.get('start'), t.get('end') or t.get('start'), t.get('id')) for t in seed]
    try:
        with _store_lock:
            docs = _store_read()
        for k, v in docs.items():
            if k.startswith('trip_'):
                try:
                    u = json.loads((v or {}).get('json') or '{}')
                    have.append((u.get('start'), u.get('end') or u.get('start'), u.get('id')))
                except ValueError:
                    pass
    except ToolError:
        pass
    names, miss, out = _names(), [], []
    for t in _auto['trips']:
        if any(t['id'] == i or (a and a <= t['end'] and t['start'] <= b) for a, b, i in have):
            continue
        t = json.loads(json.dumps(t))
        reg = (names.get(_llkey(t['anchor'])) or {}).get('region', '')
        if _llkey(t['anchor']) not in names:
            miss.append(_llkey(t['anchor']))
        for d in t['days']:
            for s in d['stops']:
                nm = names.get(_llkey(s['ll']))
                if nm is None and not s.get('name'):
                    miss.append(_llkey(s['ll']))
                nm = nm or {}
                s['name'] = s.get('name') or nm.get('name') or '이름 찾는 중'   # 앨범이 준 장소 이름이 먼저
                s['kind'] = s.get('kind') or nm.get('kind') or ''
                s['rv'] = f"사진 {s.get('n', 0)}장"
            d['title'] = ' · '.join(dict.fromkeys(s['name'] for s in d['stops']))[:40]
        y, mo = t['start'][:4], int(t['start'][5:7])
        nts = t.get('nights') or 0
        span = f'{nts}박 {nts + 1}일' if nts else '당일'
        reg = reg or _short_region(t.get('place') or '')
        t.update(region=reg or '어딘가', country='한국', title=f"{reg or '사진 속'} {span}", tag=f'{y}.{mo} {reg} {span}'.replace('  ', ' '),
                 season='겨울' if mo in (12, 1, 2) else '봄' if mo < 6 else '여름' if mo < 9 else '가을',
                 intro=(f"성장 앨범의 사진 {t.get('count', 0)}장으로 찾은 여행입니다. 사진은 같은 서버에 두 번 저장하지 않으려고 앨범에만 두었습니다. 위 '앨범에서 사진 보기'로 보세요." if t.get('album') else
                        f"휴대폰 사진 {t.get('count', 0)}장의 찍은 날짜와 위치로 찾은 여행입니다. 장소 이름은 카카오 지도에서 가장 가까운 곳을 붙였습니다."))
        ph = [x for d in t['days'] for s in d['stops'] for x in s.get('ph') or []]
        if ph:
            t['cover'] = ph[0]
        out.append(t)
    if miss:
        threading.Thread(target=_name_all, args=(list(dict.fromkeys(miss)),), daemon=True).start()
    return out


AI_GATE = os.environ.get('SEOKS_AI_GATE', 'http://127.0.0.1:8860').rstrip('/')   # 서버 AI 통로(core/ai_gate)가 먼저. 빈 값을 주면 옛 길(키로 직접)
_ai_last = {'via': None, 'ok': None}   # /health에 보이는 마지막 부름의 길과 됐는지(누구나 보는 주소라 시각과 물음은 넣지 않음)


def _ai_keys():
    out = ['gate'] if AI_GATE else []
    for n in ('ANTHROPIC_API_KEY', 'ANTHROPIC_API_KEY_B'):
        v = key(n)
        if v and v not in out:
            out.append(v)
    return out


def _ai_call(prompt, tier, web):
    """Claude 한 번(웹 검색 켜면 서버 쪽 검색 도구). (글, 잘렸나). 키 A가 거절·한도면 B로."""
    keys = _ai_keys()
    if not keys:
        raise ToolError('no_key', '서버에 Claude API 키가 없습니다')
    with _lock:
        day = dt.datetime.now(KST).strftime('%Y-%m-%d')
        cp = os.path.join(_appdir(), 'ai_count.json')
        if not _ai['day']:
            try:
                with open(cp) as f:
                    _ai.update(json.load(f))
            except (OSError, ValueError):
                pass
        if _ai['day'] != day:
            _ai.update(day=day, n=0)
        if _ai['n'] >= AI_DAY_CAP:
            raise ToolError('rate_limited', f'오늘 추천 상한({AI_DAY_CAP}번)을 다 썼습니다. 내일 다시 해 주세요')
        _ai['n'] += 1
        try:
            with open(cp + '.tmp', 'w') as f:
                json.dump({'day': _ai['day'], 'n': _ai['n']}, f)
            os.replace(cp + '.tmp', cp)
        except OSError:
            pass
    body = {'model': AI_MODEL, 'max_tokens': 16000,
            'output_config': {'effort': 'medium' if tier == 'complex' else 'low'},
            'fallbacks': 'default',
            'messages': [{'role': 'user', 'content': prompt[:60000]}]}
    if web:
        body['tools'] = [{'type': 'web_search_20260318', 'name': 'web_search', 'max_uses': 6,
                          'user_location': {'type': 'approximate', 'country': 'KR', 'timezone': 'Asia/Seoul'}}]
    last, why = None, ''
    for i, kv in enumerate(keys):
        gate = bool(AI_GATE) and i == 0
        _ai_last.update(via='gate' if gate else 'direct', ok=False)
        plain = False   # 400이면 베타(fallbacks) 없이 한 번 더
        while True:
            try:
                b = dict(body)
                h = {'content-type': 'application/json', 'x-api-key': kv, 'anthropic-version': '2023-06-01'}
                if plain:
                    b.pop('fallbacks', None)
                else:
                    h['anthropic-beta'] = 'server-side-fallback-2026-07-01'
                texts, stop, acc = [], '', []
                for _ in range(4):   # 웹 검색이 길면 pause_turn — 받은 데까지 이어서 다시
                    req = urllib.request.Request((AI_GATE if gate else 'https://api.anthropic.com') + '/v1/messages', data=json.dumps(b).encode(), method='POST', headers=h)
                    with urllib.request.urlopen(req, timeout=280) as r:
                        res = json.loads(r.read().decode())
                    stop = res.get('stop_reason') or ''
                    acc += res.get('content') or []
                    if stop == 'pause_turn':   # 받은 것 전부를 그대로 돌려줘 이어 쓰게
                        b['messages'] = b['messages'][:1] + [{'role': 'assistant', 'content': acc}]
                        continue
                    texts = [x.get('text', '') for x in acc if x.get('type') == 'text']
                    break
                if stop == 'pause_turn':
                    raise ToolError('ai_error', '검색이 길어 답을 끝내지 못했습니다. 한 번 더 눌러 주세요')
                if stop == 'refusal':
                    raise ToolError('refusal', 'Claude가 이 요청에 답하지 않았습니다')
                _ai_last['ok'] = True
                return ''.join(texts), stop == 'max_tokens'
            except urllib.error.HTTPError as e:
                last = e
                try:
                    why = str((json.loads(e.read().decode() or '{}').get('error') or {}).get('message') or '')[:200]
                except Exception:
                    why = ''
                print(f'ai http {e.code} plain={plain}: {why}', file=sys.stderr, flush=True)
                if e.code == 400 and 'usage limit' in why.lower():
                    break   # 이 키는 이번 달 한도 — 다음 키로
                if e.code == 400 and not plain:
                    plain = True
                    continue
                break
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
                if gate and len(keys) > 1 and isinstance(getattr(e, 'reason', None), ConnectionRefusedError):
                    last, why = None, 'gate down'   # 통로가 꺼져 있을 때만 옛 길로. 통로가 한도로 거절한 것은 돌아가지 않는다
                    print('ai gate down - direct key', file=sys.stderr, flush=True)
                    break
                raise ToolError('ai_error', 'Claude API 답을 받지 못했습니다(시간 초과·끊김)')
        if gate and why == 'gate down':
            continue
        if i < len(keys) - 1 and not gate and (getattr(last, 'code', 0) in (401, 402, 403, 429, 529) or 'usage limit' in why.lower()):
            continue
        if getattr(last, 'code', 0) == 429:
            raise ToolError('rate_limited', '잠시 뒤 다시 해 주세요(요청이 많음)')
        break
    raise ToolError('ai_error', f'Claude API 오류 {getattr(last, "code", "")} {why}'.strip())


def _file(handler, path, ctype=None, cache='no-store'):
    try:
        with open(path, 'rb') as f:
            b = f.read()
    except OSError:
        return handler._send(404, {'error': 'not found'})
    handler.send_response(200)
    handler.send_header('Content-Type', ctype or (mimetypes.guess_type(path)[0] or 'application/octet-stream'))
    handler.send_header('Content-Length', str(len(b)))
    handler.send_header('Cache-Control', cache)
    handler.send_header('X-Content-Type-Options', 'nosniff')
    handler.end_headers()
    handler.wfile.write(b)


def _safe_join(root, rel):
    rel = urllib.parse.unquote(rel)
    if not root or '..' in rel.split('/') or rel.startswith('/') or '\\\\' in rel:
        return None
    p = os.path.realpath(os.path.join(root, rel))
    return p if p.startswith(os.path.realpath(root) + os.sep) else None


def _home():
    """주인 출발지 {name, lat, lng} — 비공개 장부 travel/home.json 사본. 로그인한 기기에만 넣는다(없으면 앱이 서울)."""
    try:
        with open(os.path.join(CFG.get('private') or '', 'home.json'), encoding='utf-8') as f:
            o = json.load(f)
        return {'name': str(o.get('name') or '')[:20], 'lat': round(float(o['lat']), 4), 'lng': round(float(o['lng']), 4)}
    except (OSError, ValueError, KeyError, TypeError):
        return None


_anon = {}


def _anon_ok(ip, cap=20):
    """열쇠 없는 기기의 도구 부름 — IP마다 분당 cap번."""
    now = time.time()
    with _lock:
        lst = [t for t in _anon.get(ip, []) if now - t < 60]
        if len(lst) >= cap:
            _anon[ip] = lst
            return False
        lst.append(now)
        _anon[ip] = lst
        if len(_anon) > 5000:
            for k in [k for k, v in _anon.items() if not v or now - v[-1] > 60]:
                _anon.pop(k, None)
        return True


def app_page(handler):
    ok = _authed(handler)
    try:
        with open(os.path.join(APP_DIR, 'index.html'), encoding='utf-8') as f:
            html = f.read()
    except OSError:
        return handler._send(404, {'error': 'app missing'})
    pub = bool(CFG.get('public'))
    data = {'authed': ok, 'noGate': _gate() is None, 'public': pub}
    if ok and not pub:
        seed = _seed()
        data['seed'] = seed + _auto_trips(seed)
    if ok:
        h_ = _home()
        if h_:
            data['home'] = h_
    js = re.sub(r'[^0-9A-Za-z]', '', key('KAKAO_JS_KEY'))
    inj = '<script>window.__TRAVEL__=' + json.dumps(data, ensure_ascii=False).replace('</', '<\\/') + ';</script>\n'
    html = html.replace('__KAKAO_JS_KEY__', js).replace('__V__', VERSION).replace('<body>', '<body>\n' + inj, 1)
    b = html.encode()
    handler.send_response(200)
    handler.send_header('Content-Type', 'text/html; charset=utf-8')
    handler.send_header('Content-Length', str(len(b)))
    handler.send_header('Cache-Control', 'no-store')
    handler.send_header('Referrer-Policy', 'strict-origin')
    handler.send_header('X-Frame-Options', 'DENY')
    handler.end_headers()
    handler.wfile.write(b)


def app_get(handler, path):
    """앱 GET 길. 처리했으면 True."""
    if path in ('/', '/index.html'):
        app_page(handler); return True
    if path.startswith('/app/'):
        p = _safe_join(APP_DIR, path[5:])
        if not p or p.endswith('index.html'):
            handler._send(404, {'error': 'not found'}); return True
        _file(handler, p, cache='public, max-age=600'); return True
    if path == '/logout':
        handler.send_response(302)
        handler.send_header('Set-Cookie', f'{COOKIE}=; Max-Age=0; Path=/; Secure; HttpOnly; SameSite=Lax')
        handler.send_header('Location', '/')
        handler.send_header('Content-Length', '0')
        handler.end_headers(); return True
    for pre, root in (('/photos/', 'photos'), ('/video/', 'video'), ('/up/', None), ('/tk/', 'tk'), ('/at/', 'album')):
        if path.startswith(pre):
            if CFG.get('public'):   # 공개판: 가족 사진은 이 서버에서 내보내지 않는다(성장 앨범으로 옮김)
                handler._send(404, {'error': 'not found'}); return True
            if not _authed(handler):
                handler._send(401, {'error': 'login'}); return True
            if root == 'album':   # 12/19 B: 앨범 미리보기를 복사 없이 읽어 보내기만(사진은 앨범 한 곳 — 전략실 결정)
                if not re.fullmatch(r'[A-Za-z0-9_\-]{1,80}\.webp', path[len(pre):]):
                    handler._send(404, {'error': 'not found'}); return True
                p = _safe_join(ALBUM_THUMBS, path[len(pre):])
                if not p:
                    handler._send(404, {'error': 'not found'}); return True
                _file(handler, p, ctype='image/webp', cache='private, max-age=86400'); return True
            base = (os.path.join(_appdir(), 'up') if root is None else os.path.join(CFG.get('inbox') or '', 'photos') if root == 'tk'
                    else os.path.join(CFG.get('private') or '', root))
            p = _safe_join(base, path[len(pre):])
            if not p:
                handler._send(404, {'error': 'not found'}); return True
            _file(handler, p, cache='private, max-age=86400'); return True
    if path.startswith('/preview/'):   # 코스 후보 미리보기 주소 → 앱이 #cand=로 열어 보여 줌
        rid = path[len('/preview/'):].strip('/')
        if not re.fullmatch(r'[A-Za-z0-9_\-]{1,60}', rid):
            handler._send(404, {'error': 'not found'}); return True
        handler.send_response(302)
        handler.send_header('Location', '/#cand=' + rid)
        handler.send_header('Content-Length', '0')
        handler.end_headers(); return True
    if path.startswith('/api/cand/'):
        if not _authed(handler):
            handler._send(401, {'error': 'login', 'message': '다시 로그인해 주세요'}); return True
        rid = path[len('/api/cand/'):]
        p = os.path.join(CFG.get('courses') or '', 'cand', 'cand_' + rid + '.json')
        if not re.fullmatch(r'[A-Za-z0-9_\-]{1,60}', rid) or not os.path.isfile(p):
            handler._send(404, {'error': 'not found', 'message': '아직 그 후보를 받지 못했습니다'}); return True
        try:
            with open(p, encoding='utf-8') as f:
                o = json.load(f)
            if isinstance(o, dict) and isinstance(o.get('json'), str):
                o = json.loads(o['json'])
        except (OSError, ValueError):
            handler._send(500, {'error': 'bad file'}); return True
        handler._send(200, o); return True
    if path == '/api/store':
        if not _authed(handler):
            handler._send(401, {'error': 'login', 'message': '다시 로그인해 주세요'}); return True
        try:
            with _store_lock:
                _merge_results()
                docs = _store_read()
            _refire_pending(docs)
        except ToolError as e:
            handler._send(503, {'error': e.code, 'message': str(e)}); return True
        handler._send(200, {'docs': docs})
        return True
    return False


def _course_file(k, v):
    """저장한 코스 한 묶음을 --courses 폴더에 파일로(서버 seoks 사용자가 30분마다 드라이브로 복사). 실패해도 기록은 그대로."""
    base = CFG.get('courses')
    if not base or not os.path.isdir(base):
        return
    p = os.path.join(base, k + '.json')
    try:
        if v is None:
            if os.path.exists(p):
                os.remove(p)
            return
        o = json.loads((v or {}).get('json') or '{}')
        with open(p + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(o, f, ensure_ascii=False, indent=1)
        os.replace(p + '.tmp', p)
    except (OSError, ValueError):
        pass


ROUTINE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'server', 'routine.json')
# 앱 요청(crq_)으로 예약 작업을 깨울지(12/18 잠깐 껐다가 석스님이 앱 코스 추천을 그대로 두자고 해 다시 켬)
ROUTINE_ON = True
_fired = {}
_tries = {}
# 예약 작업의 지침 칸이 짧아도 되게, 깨울 때 할 일을 통째로 함께 보낸다(12/18 석스님이 API로 깨우는 예약 작업을 새로 만듦)
ROUTINE_HOWTO = """[여행 코스 요청 <id>] 석스님 「여행 계획 세우기」(travel.seoks.app)의 코스 요청 하나를 처리한다. 한국어로만 생각하고 쓰고, 묻지 말고 끝까지 한다.
1. 아래 [요청 JSON]의 prompt 칸(조건·규칙·출력 형식·숙소)을 그대로 따른다. angles 칸의 다섯 성격마다 코스 한 개씩, 모두 다섯 개를 짜고 다섯 코스끼리 장소가 겹치지 않게 한다. 장소가 지금 영업하는지·운영 시간은 웹 검색으로 확인하고, 확실하지 않은 곳은 넣지 않는다. 좌표는 소수 4자리. 하루에 3~4곳(마지막 날은 2~3곳)을 넣어 하루가 비지 않게 한다. 출발지(집)는 요청 cond.from(좌표 cond.from_lat·from_lng)으로 본다. 운전은 한 번에 최대 2시간이다 — 출발지에서 2시간이 넘는 곳이면 2시간 안쪽에 놀거나 밥 먹을 곳을 넣어 쉬었다 가게 하고(가는 날·오는 날 모두), stops에 그곳도 넣는다. 숙소는 평점을 반드시 반영한다 — 네이버 지도·구글·아고다·야놀자 중 리뷰가 가장 많은 곳의 평점(5점 만점)과 리뷰 수를 웹에서 확인해 rating·rating_n·rating_src에 적고, 4.0 아래·리뷰 30건 미만은 고르지 않는다(못 찾은 평점은 지어내지 말고 다른 곳으로). 하루 운전 합계는 4시간을 절대 넘지 않는다(kakao_route로 확인, 넘으면 장소를 빼거나 일정을 나눈다). 장소마다 관광공사 tour_search로 사진 주소(image)를 찾아 img 칸에, 숙소도 image 칸에 넣는다(https로, 못 찾으면 빈칸). Seoks MCP 연결(관광공사 tour_*, 카카오 kakao_place·kakao_route, 행안부 lodging_status)이 있으면 장소 좌표·이동 시간·숙소 확인에 쓴다.
2. 결과는 JSON 하나: {"id":"<id>","region":"<요청 region>","nights":<요청 nights>,"courses":[{"title":"","area":"","why":"","days":[{"day":1,"stops":[{"name":"","lat":0,"lng":0,"note":"","drive_min":0,"img":""}]}],"tip":"","stay":"","stays":[{"night":1,"name":"","tour_id":null,"kind":"","addr":"","room":"","why":"","check":"","price":"","rating":0,"rating_n":0,"rating_src":"","lat":0,"lng":0,"url":"","image":""}]}, … 5개]}. JSON이 올바른지 스스로 확인한다.
3. 구글 드라이브 연결로 폴더 「AI/여행 지도/코스 결과」를 search_files로 찾고(없으면 「AI」 폴더 아래에 「여행 지도」, 그 아래 「코스 결과」 폴더를 create_file로 만든다), create_file로 그 폴더(parentId)에 제목 res_<id>.json, contentMimeType application/json, disableConversionToGoogleType true, textContent에 그 JSON을 올린다. 같은 이름이 이미 있으면 다시 만들지 않는다. 드라이브 연결이 없으면 "드라이브 연결 없음"이라고만 남기고 끝낸다.
4. 가족 기록·사진·이름은 결과 파일 말고 다른 곳(깃허브, 메일, 다른 폴더)에 쓰지 않는다. 드라이브 파일은 지우지 않는다. 키·비밀번호는 어디에도 쓰지 않는다. 끝나면 요청 id와 코스 제목만 한 줄로 남긴다."""


def _refire_pending(docs):
    """결과가 70분 넘게 안 온 요청은 다시 깨운다(요청마다 세 번까지)."""
    if not ROUTINE_ON:
        return
    now = time.time()
    for k, v in list((docs or {}).items()):
        if not k.startswith('crq_'):
            continue
        rid = k[4:]
        if _tries.get(rid, 0) >= 3 or now - _fired.get(rid, 0) < 4200:
            continue
        try:
            at = json.loads((v or {}).get('json') or '{}').get('at') or 0
        except ValueError:
            continue
        if _fired.get(rid) or now - at / 1000 > 4200:
            threading.Thread(target=_fire_routine, args=(rid, v), daemon=True).start()


def _fire_routine(rid, v):
    """코스 요청(crq_)이 오면 Claude 예약 작업 「여행 코스 짜기」를 바로 깨운다(구독 세션 — API 사용료 아님).
    토큰 TRAVEL_ROUTINE_TOKEN(석스님이 예약 작업 설정에서 만들어 금고에 넣음)이 없으면 아무것도 안 하고, 1시간마다 도는 실행이 줍는다."""
    tok = key('TRAVEL_ROUTINE_TOKEN')
    try:
        with open(ROUTINE_FILE, encoding='utf-8') as f:
            r = json.load(f).get('routine_id') or ''
    except (OSError, ValueError):
        r = ''
    if not tok or not r or time.time() - _fired.get(rid, 0) < 600:
        return
    _fired[rid] = time.time()
    _tries[rid] = _tries.get(rid, 0) + 1
    try:
        q = json.loads((v or {}).get('json') or '{}')
    except ValueError:
        return
    text = (ROUTINE_HOWTO.replace('<id>', rid) + '\n\n[요청 JSON]\n' + json.dumps(q, ensure_ascii=False))[:60000]
    body = json.dumps({'text': text}).encode()
    try:
        req = urllib.request.Request(f'https://api.anthropic.com/v1/claude_code/routines/{r}/fire', data=body, method='POST', headers={
            'Authorization': 'Bearer ' + tok, 'anthropic-version': '2023-06-01', 'anthropic-beta': 'experimental-cc-routine-2026-04-01',
            'content-type': 'application/json'})
        with urllib.request.urlopen(req, timeout=20) as resp:
            print('routine fired', rid, resp.status, flush=True)
    except Exception as e:
        print('routine fire failed', rid, type(e).__name__, getattr(e, 'code', ''), flush=True)


def _seen(d):
    try:
        return set(json.loads((d.get('meta_crsseen') or {}).get('json') or '[]'))
    except ValueError:
        return set()


def _seen_put(d, seen):
    d['meta_crsseen'] = {'json': json.dumps(sorted(seen))}


def _merge_results():
    """드라이브 「코스 결과」에서 내려받은 res_<id>.json → 저장 코스 crs_<id>로 옮기고 요청 crq_<id>를 지운다. _store_lock 안에서 부른다."""
    base = os.path.join(CFG.get('courses') or '', 'res')
    try:
        names = [x for x in os.listdir(base) if x.startswith('res_') and x.endswith('.json')]
    except OSError:
        return
    d, changed = None, []
    for n in names:
        rid = n[4:-5]
        if not re.fullmatch(r'[A-Za-z0-9_\-]{1,60}', rid):
            continue
        if d is None:
            d = _store_read()
            seen = _seen(d)
        # 한 번 옮긴 결과는 다시 넣지 않는다 — res/ 파일이 남아 있어, 앱에서 지운 코스가 다음 새로고침에 되살아났다(12/22 고침)
        if 'crs_' + rid in d or rid in seen:
            continue
        try:
            with open(os.path.join(base, n), encoding='utf-8') as f:
                res = json.load(f)
            cs = [c for c in (res.get('courses') or []) if isinstance(c, dict) and c.get('days')][:5]
        except (OSError, ValueError, AttributeError):
            continue
        if not cs:
            continue
        try:
            q = json.loads((d.get('crq_' + rid) or {}).get('json') or '{}')
        except ValueError:
            q = {}
        st = {'id': rid, 'at': int(time.time() * 1000), 'region': q.get('region') or res.get('region') or '', 'nights': q.get('nights') or res.get('nights') or 0,
              'purpose': q.get('purpose') or '', 'by': '예약 작업', 'courses': cs}
        d['crs_' + rid] = {'json': json.dumps(st, ensure_ascii=False)}
        d.pop('crq_' + rid, None)
        seen.add(rid)
        _seen_put(d, seen)
        changed.append(rid)
    # 드라이브 「저장한 코스」에 다른 대화가 직접 넣은 crs_*.json(서버가 in/으로 내려받음) — 처음 보는 id만 더한다.
    # 앱에서 지운 코스가 드라이브 사본 때문에 되살아나지 않게, 한 번 본 id는 meta_crsseen에 적어 둔다.
    inn = os.path.join(CFG.get('courses') or '', 'in')
    try:
        ins = [x for x in os.listdir(inn) if x.startswith('crs_') and x.endswith('.json')]
    except OSError:
        ins = []
    if ins:
        if d is None:
            d = _store_read()
        seen = _seen(d)
        seen0 = set(seen)
        seen |= {k[4:] for k in d if k.startswith('crs_')}
        for n in ins:
            rid = n[4:-5]
            if not re.fullmatch(r'[A-Za-z0-9_\-]{1,60}', rid) or rid in seen:
                continue
            seen.add(rid)
            try:
                with open(os.path.join(inn, n), encoding='utf-8') as f:
                    o = json.load(f)
                if isinstance(o, dict) and isinstance(o.get('json'), str):
                    o = json.loads(o['json'])
                cs = [c for c in (o.get('courses') or []) if isinstance(c, dict) and c.get('days')][:5]
            except (OSError, ValueError, AttributeError):
                continue
            if not cs:
                continue
            o['courses'] = cs
            o['id'] = rid
            o.setdefault('at', int(time.time() * 1000))
            o.setdefault('by', '드라이브')
            d['crs_' + rid] = {'json': json.dumps(o, ensure_ascii=False)}
            changed.append(rid)
        if seen != seen0:
            _seen_put(d, seen)
            if not changed:
                _store_write(d)
    if changed:
        _store_write(d)
        for rid in changed:
            _course_file('crs_' + rid, d['crs_' + rid])
            _course_file('crq_' + rid, None)


def _body(handler, cap):
    n = int(handler.headers.get('Content-Length') or 0)
    if n <= 0 or n > cap:
        return None
    return handler.rfile.read(n)


def _change_pw(handler, who, old, new):
    g = _gate()
    if not g:
        _passed(who)   # 틀린 것이 아님
        handler._send(503, {'error': 'no_gate', 'message': '비밀번호 기록이 서버에 아직 없습니다.'}); return True
    if not (_authed(handler) and _pw_ok(old, g)):
        handler._send(403, {'error': 'wrong', 'message': '지금 비밀번호가 맞지 않습니다.'}); return True
    if len(new) < NEW_PW_MIN:
        _passed(who)
        handler._send(400, {'error': 'short', 'message': '여덟 자 이상으로 정해 주세요.'}); return True
    salt = secrets.token_bytes(16)
    it = 150000
    rec = {'v': 1, 'salt': base64.b64encode(salt).decode(), 'it': it,
           'h': base64.b64encode(hashlib.pbkdf2_hmac('sha256', new.encode(), salt, it, 32)).decode(), 'at': int(time.time() * 1000)}
    p = os.path.join(_appdir(), 'gate.json')
    fd = os.open(p + '.tmp', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f:
        json.dump(rec, f)
    os.replace(p + '.tmp', p)
    _passed(who)
    b = json.dumps({'ok': True}).encode()
    handler.send_response(200)
    handler.send_header('Content-Type', 'application/json; charset=utf-8')
    handler.send_header('Set-Cookie', f'{COOKIE}={_token(rec)}; Max-Age={AUTH_DAYS * 86400}; Path=/; Secure; HttpOnly; SameSite=Lax')
    handler.send_header('Content-Length', str(len(b)))
    handler.send_header('Cache-Control', 'no-store')
    handler.end_headers(); handler.wfile.write(b); return True


def app_write(handler, method, path):
    """앱 POST/PUT/DELETE 길. 처리했으면 True."""
    if method == 'POST' and path == '/api/login':
        who = _who(handler)
        left = _slow_down(who)
        if left:
            handler._send(429, {'error': 'slow', 'message': _wait_msg(left)}); return True
        raw = _body(handler, 4000)
        try:
            pw = str(json.loads(raw or b'{}').get('pw') or '')
        except ValueError:
            pw = ''
        g = _gate()
        if not g:
            _passed(who)
            handler._send(503, {'error': 'no_gate', 'message': '비밀번호 기록을 읽지 못했습니다. 잠시 뒤 다시 해 주세요.'}); return True
        if not pw or not _pw_ok(pw, g):
            handler._send(403, {'error': 'wrong', 'message': '비밀번호가 맞지 않습니다.'}); return True
        _passed(who)
        b = json.dumps({'ok': True}).encode()
        handler.send_response(200)
        handler.send_header('Content-Type', 'application/json; charset=utf-8')
        handler.send_header('Set-Cookie', f'{COOKIE}={_token(g)}; Max-Age={AUTH_DAYS * 86400}; Path=/; Secure; HttpOnly; SameSite=Lax')
        handler.send_header('Content-Length', str(len(b)))
        handler.send_header('Cache-Control', 'no-store')
        handler.end_headers(); handler.wfile.write(b); return True
    if method == 'POST' and path == '/api/passwd':
        who = _who(handler)
        left = _slow_down(who)
        if left:
            handler._send(429, {'error': 'slow', 'message': _wait_msg(left)}); return True
        try:
            a = json.loads(_body(handler, 4000) or b'{}')
        except ValueError:
            a = {}
        old, new = str(a.get('old') or ''), str(a.get('pw') or '')
        with _pw_lock:   # 확인부터 저장까지 한 번에 하나
            return _change_pw(handler, who, old, new)
    if not (path.startswith('/api/store/') or path.startswith('/api/tool/') or path in ('/api/ai', '/api/photo')):
        return False
    if CFG.get('public') and path == '/api/photo':
        handler._send(404, {'error': 'not found'}); return True
    if CFG.get('public') and path.startswith('/api/tool/') and not _authed(handler):
        if method != 'POST':
            handler._send(405, {'error': 'method'}); return True
        if not _anon_ok(_ip(handler)):
            handler._send(429, {'error': 'rate_limited', 'message': '잠시 뒤 다시 해 주세요'}); return True
    elif not _authed(handler):
        handler._send(401, {'error': 'login', 'message': '다시 로그인해 주세요'}); return True
    if path.startswith('/api/store/'):
        k = urllib.parse.unquote(path[len('/api/store/'):])
        if not re.fullmatch(r'[A-Za-z0-9_\-]{1,80}', k) or k == 'gate':
            handler._send(400, {'error': 'bad key'}); return True
        if method == 'PUT':
            try:
                v_in = json.loads(_body(handler, 2_000_000) or b'null')
            except ValueError:
                v_in = None
        try:
          with _store_lock:
            d = _store_read()
            if method == 'DELETE':
                d.pop(k, None)
                if k.startswith('crs_'):
                    _seen_put(d, _seen(d) | {k[4:]})
            elif method == 'PUT':
                v = v_in
                if not isinstance(v, dict):
                    handler._send(400, {'error': 'bad body'}); return True
                d[k] = v
            else:
                handler._send(405, {'error': 'method'}); return True
            _store_write(d)
            if k.startswith(('crs_', 'crq_')):
                _course_file(k, d.get(k))
            if k.startswith('crq_') and method == 'PUT' and ROUTINE_ON:
                threading.Thread(target=_fire_routine, args=(k[4:], d.get(k)), daemon=True).start()
        except ToolError as e:
            handler._send(503, {'error': e.code, 'message': str(e)}); return True
        handler._send(200, {'ok': True}); return True
    if method != 'POST':
        handler._send(405, {'error': 'method'}); return True
    if path == '/api/photo':
        raw = _body(handler, 8_000_000)
        if not raw or not (raw[:3] == b'\xff\xd8\xff' or raw[:8] == b'\x89PNG\r\n\x1a\n'):
            handler._send(400, {'error': 'bad image', 'message': 'JPEG·PNG 사진만 받습니다'}); return True
        name = secrets.token_hex(8) + ('.jpg' if raw[:2] == b'\xff\xd8' else '.png')
        with open(os.path.join(_appdir(), 'up', name), 'wb') as f:
            f.write(raw)
        handler._send(200, {'url': '/up/' + name}); return True
    if int(handler.headers.get('Content-Length') or 0) > 200_000:
        handler._send(413, {'error': 'too_big', 'message': '요청이 너무 큽니다'}); return True
    try:
        a = json.loads(_body(handler, 200_000) or b'{}')
    except ValueError:
        handler._send(400, {'error': 'bad body'}); return True
    if not isinstance(a, dict):
        handler._send(400, {'error': 'bad body'}); return True
    if path == '/api/ai':
        if not str(a.get('prompt') or '').strip():
            handler._send(400, {'error': 'empty', 'message': '물을 내용이 비었습니다'}); return True
        try:
            text, cut = _ai_call(str(a.get('prompt') or ''), a.get('tier') or 'default', bool(a.get('web')))
            handler._send(200, {'text': text, 'truncated': cut})
        except ToolError as e:
            handler._send(429 if e.code == 'rate_limited' else 502, {'error': e.code, 'message': str(e)})
        return True
    name = urllib.parse.unquote(path[len('/api/tool/'):])
    t = {x[0]: x for x in active_tools()}.get(name)
    if not t:
        handler._send(404, {'error': 'unknown tool', 'message': '없는 도구'}); return True
    try:
        handler._send(200, t[2](a if isinstance(a, dict) else {}))
    except ToolError as e:
        handler._send(502, {'error': e.code, 'message': str(e)})
    except (KeyError, ValueError, TypeError) as e:
        handler._send(400, {'error': 'bad_input', 'message': f'입력을 읽지 못했습니다: {type(e).__name__}'})
    except Exception as e:
        handler._send(500, {'error': 'internal', 'message': scrub(f'서버 오류: {type(e).__name__}')})
    return True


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
        if path in ('/map', '/map/'):   # 카카오맵 큰 화면(핀은 주소 # 뒤에만 — 서버로 오지 않음). JS 키는 금고 KAKAO_JS_KEY
            try:
                with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'map.html'), encoding='utf-8') as f:
                    html = f.read()
            except OSError:
                return self._send(404, {'error': 'map page missing'})
            js = re.sub(r'[^0-9A-Za-z]', '', key('KAKAO_JS_KEY'))
            b = html.replace('__KAKAO_JS_KEY__', js).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(b)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Referrer-Policy', 'strict-origin')
            self.end_headers()
            self.wfile.write(b)
            return
        if path == '/health':
            return self._send(200, health(probe='probe=1' in self.path))
        if app_get(self, path):
            return
        if path in ('/mcp', '/mcp/'):
            self.send_response(405); self.send_header('Allow', 'POST'); self.send_header('Content-Length', '0'); self.end_headers(); return
        self._send(404, {'error': 'not found'})

    def do_DELETE(self):
        if app_write(self, 'DELETE', self.path.split('?')[0]):
            return
        self._send(405 if self.path.startswith('/mcp') else 404, None)

    def do_PUT(self):
        if app_write(self, 'PUT', self.path.split('?')[0]):
            return
        self._send(404, {'error': 'not found'})

    def do_POST(self):
        if self.path.split('?')[0] not in ('/mcp', '/mcp/'):
            if app_write(self, 'POST', self.path.split('?')[0]):
                return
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
    CFG['private'] = get('--private', '/var/lib/seoks-travel/private')
    CFG['inbox'] = get('--inbox', '/var/lib/seoks-travel-inbox')
    CFG['courses'] = get('--courses', '/var/lib/seoks-travel-courses')
    CFG['public'] = '--public' in a or os.environ.get('TRAVEL_PUBLIC') == '1'
    if CFG['state']:
        os.makedirs(CFG['state'], exist_ok=True)
    _load_count()
    srv = ThreadingHTTPServer((get('--host', '127.0.0.1'), int(get('--port', '8850'))), H)
    srv.daemon_threads = True
    srv.serve_forever()


if __name__ == '__main__':
    main()
