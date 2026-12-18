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
표준 라이브러리만 쓴다. 실행: python3 -I mcp_server.py serve --port 8850 --key-dir /run/seoks-travel --state /var/lib/seoks-travel
"""
import json, os, re, sys, time, threading, urllib.parse, urllib.request, urllib.error, datetime as dt
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

NAME, VERSION = 'seoks-travel', '1.2.0'
PROTOCOLS = ['2025-06-18', '2025-03-26', '2024-11-05']
TOUR = 'https://apis.data.go.kr/B551011/KorService2/'
LODGING = 'https://apis.data.go.kr/1741000/lodgings'   # 행정안전부_문화_숙박업 조회서비스(공공데이터포털 15155124), 같은 DATA_GO_KR_KEY
KAKAO_LOCAL = 'https://dapi.kakao.com/v2/local/search/keyword.json'
KAKAO_NAVI = 'https://apis-navi.kakaomobility.com/v1/directions'
AGODA_DEFAULT = 'http://affiliateapi7643.agoda.com/affiliateservice/lt_v1'   # Affiliate Lite API V2.0 문서의 주소(https는 담당자 요청)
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


def health(probe=False):
    h = {'ok': True, 'name': NAME, 'version': VERSION, 'tour_key': bool(key('DATA_GO_KR_KEY')), 'kakao_key': bool(key('KAKAO_REST_KEY')),
         'agoda_key': agoda_ready(), 'kakao_js_key': bool(key('KAKAO_JS_KEY')),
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
