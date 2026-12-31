"""키 건강 검사 — 외부 API 키가 만료·거부되면 선생님 휴대폰으로 알린다(O-hq-키알림).

선생님 2026-11-29 17:36: "다양한 api를 넣었는데 마감 일자가 달라서.. 혹시 api가 마감되어 정보가 더 안들어오면 나한테 알림줘. 다시 발급받아 넣게"

서버 작업 key-health(매일 19:05 KST — 저녁에 컴퓨터를 켜 두시는 시간, 07:50 예비)가 부른다.
  python3 core/runner/keyhealth.py [--dry]
하는 일
  1) 키마다 가장 싼 확인 요청 한 번(값은 어디에도 안 찍음). 결과: ok · bad(만료·거부 — 다시 발급 필요) · warn(곧 만료) · skip(확인 길 없음) · err(일시 오류)
     만료일을 알려 주는 키(깃허브 토큰 — 응답 머리, Cloudflare — 토큰 확인)와 선생님이 적은 만료일(core/runner/key_expiry.json)은 3일 전에 한 번.
  2) 서버 작업 기록에서 키를 쓰는 작업이 2번 넘게 연달아 실패했으면 '키 문제일 수 있음'으로 함께 적는다.
  3) **3일 넘게 이어질 때만**(선생님 11/29 18:03 "한 3일정도 연속으로 정보가 안오면 얘기해") — 거부가 3일째이거나, 키를 쓰는 작업이 3일 넘게 성공이 없으면 허브 core/signal/hq/inbox/에 '급함: 즉시' 편지 → 서버 감시가 신호 수신기를 깨우고,
     수신기가 휴대폰에 한 줄 알림(core/signal/README.md 8절). 공개 요약 core/ops/keyhealth.json(이름·상태·만료일만).
"""
import datetime as dt, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

KST = ZoneInfo('Asia/Seoul')
HUB = os.environ.get('RUNNER_HUB', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ROOT = os.environ.get('RUNNER_ROOT', '/srv/seoks')
# 결과는 작업 폴더(서버가 커밋하는 허브 작업본)에 쓴다 — RUNNER_HUB는 실행기 자신의 사본이라 거기 쓰면 안 올라감(11/29 19:05 첫 정기에서 겪음)
OUT = os.getcwd() if os.path.isdir(os.path.join(os.getcwd(), 'core', 'signal')) else HUB
UA = 'seoks-keyhealth/1.0'
WARN_DAYS = (3,)          # 만료일을 아는 키만, 3일 전 한 번
REMIND_DAYS = 3
QUIET_DAYS = 3            # 선생님 11/29 18:03 "한 3일정도 연속으로 정보가 안오면 얘기해" — 이만큼 이어져야 알림

# 키 이름 → (보여 줄 이름, 다시 넣는 명령, 어디서 다시 받나)
INFO = {
    'GITHUB_TOKEN': ('깃허브 토큰(Seoks Server)', 'sudo seoks-set-token', '깃허브 Settings > Developer settings > Fine-grained tokens > Regenerate'),
    'CLOUDFLARE_API_TOKEN': ('Cloudflare 배포 토큰', 'sudo seoks-secret CLOUDFLARE_API_TOKEN', 'Cloudflare 대시보드 > My Profile > API Tokens(seoks-ledger secrets/cloudflare.env도 같이)'),
    'FINVIZ_API_KEY': ('Finviz Elite 토큰', 'sudo seoks-secret FINVIZ_API_KEY (FINVIZ_AUTH도 같은 값)', 'Finviz Elite > Settings > API'),
    'FINVIZ_AUTH': ('Finviz Elite 토큰(풍향계)', 'sudo seoks-secret FINVIZ_AUTH', 'Finviz Elite > Settings > API'),
    'FINVIZ_KEY': ('Finviz Elite 토큰(얼리기)', 'sudo seoks-secret FINVIZ_KEY', 'Finviz Elite > Settings > API'),
    'FRED_KEY': ('FRED API 키', 'sudo seoks-secret FRED_KEY', 'fredaccount.stlouisfed.org > API Keys'),
    'GEMINI_API_KEY': ('Gemini API 키(무료)', 'sudo seoks-secret GEMINI_API_KEY', 'aistudio.google.com > API keys'),
    'GEMINI_RESEARCH_KEY': ('Gemini API 키(유료)', 'sudo seoks-secret GEMINI_RESEARCH_KEY', 'aistudio.google.com > API keys'),
    'YOUTUBE_API_KEY': ('YouTube Data API 키', 'sudo seoks-secret YOUTUBE_API_KEY', 'console.cloud.google.com > 사용자 인증 정보'),
    'ANTHROPIC_API_KEY': ('Claude API 키', 'sudo seoks-secret ANTHROPIC_API_KEY', 'console.anthropic.com > API Keys'),
    'ANTHROPIC_API_KEY_B': ('Claude API 키(둘째 울트라 계정 — 월 크레딧, 12/8)', 'sudo seoks-secret ANTHROPIC_API_KEY_B', '둘째 계정 claude.ai 설정 > 결제 > API 크레딧에 연결한 Console 조직 > API Keys'),
    'OPENAI_API_KEY': ('오픈AI API 키', 'sudo seoks-secret OPENAI_API_KEY', 'platform.openai.com/api-keys'),
    'DART_API_KEY': ('DART 오픈API 키', 'sudo seoks-secret DART_API_KEY', 'opendart.fss.or.kr > 인증키 신청·관리'),
    'TOSS': ('토스증권 Open API', 'sudo seoks-secret TOSS_CLIENT_ID · TOSS_CLIENT_SECRET', '토스증권 WTS > 설정 > Open API(허용 IP 3.34.169.45 확인)'),
    'KIWOOM': ('키움증권 REST API(조회 전용)', 'sudo seoks-secret KIWOOM_APP_KEY · KIWOOM_APP_SECRET', 'openapi.kiwoom.com > 앱키 관리(허용 IP 3.34.169.45 확인, 실전)'),
    'ALPACA': ('알파카 시세 data API(조회 전용)', 'sudo seoks-secret ALPACA_API_KEY_ID · ALPACA_API_SECRET', 'alpaca.markets > Paper 계정 > API Keys(Regenerate)'),
    'KIS': ('한국투자증권 Open API', 'sudo seoks-secret KIS_APP_KEY · KIS_APP_SECRET', 'apiportal.koreainvestment.com > 앱 관리'),
    'ONESIGNAL_KEY': ('OneSignal 알림 키(풍향계)', 'sudo seoks-secret ONESIGNAL_KEY', 'OneSignal 대시보드 > Settings > Keys & IDs'),
    'DATA_GO_KR_KEY': ('공공데이터포털 키(관세청 수출입·증권상품시세)', 'sudo seoks-secret DATA_GO_KR_KEY', 'data.go.kr > 마이페이지 > 일반 인증키(Decoding) — 새 키는 등록까지 1시간~하루 걸릴 수 있음'),
    'ALPHAVANTAGE_KEY': ('Alpha Vantage 무료 키(실적 콜 녹취)', 'sudo seoks-secret ALPHAVANTAGE_KEY', 'alphavantage.co > Get Free API Key'),
    'EQUIBLES_KEY': ('Equibles 무료 키(어닝콜 녹취 — 하루 100회, MCP와 같은 통)', 'sudo seoks-secret EQUIBLES_KEY', 'equibles.com > Dashboard > API keys(전체 키를 만들 때 복사)'),
    'ROIC_KEY': ('ROIC.AI 키(새 어닝콜 녹취 — 무료는 회사당 최근 2콜)', 'sudo seoks-secret ROIC_KEY', 'roic.ai > API'),
    'SEC_UA': ('SEC 접속 이름(이름 + 메일)', 'sudo seoks-secret SEC_UA', '"Seoks Research 메일주소" 형식 — 키 아님'),
    'NAVER': ('네이버 검색 API(뉴스·블로그, 앱 「Seoks App」)', 'sudo seoks-secret NAVER_CLIENT_ID · NAVER_CLIENT_SECRET', 'NAVER API HUB(네이버 클라우드 플랫폼 콘솔) > 인증 키 — ID 10자·Secret 40자'),
    'TMDB_API_KEY': ('TMDB API 키(v3, 단골 책방 영상)', 'sudo seoks-secret TMDB_API_KEY', 'themoviedb.org > 설정 > API > API 키(짧은 v3 키)'),
    'KOBIS_API_KEY': ('KOBIS 오픈API 키(영화진흥위원회, 단골 책방 영상)', 'sudo seoks-secret KOBIS_API_KEY', 'kobis.or.kr/kobisopenapi > 키 발급/조회'),
    'TELEGRAM_BOT_TOKEN': ('텔레그램 봇 토큰(알림·카드)', 'sudo seoks-secret TELEGRAM_BOT_TOKEN', '텔레그램 @BotFather > /mybots > API Token'),
    'TELEGRAM_HQ': ('텔레그램 봇 토큰(전략실)', 'sudo seoks-secret TELEGRAM_HQ', '텔레그램 @BotFather > /mybots > API Token'),
    'TIPRANKS_API_KEY': ('TipRanks API 키', 'sudo seoks-secret TIPRANKS_API_KEY', 'TipRanks 계정 > API'),
    'TG': ('텔레그램 세션(Paper 수집)', 'Paper 편집국에 다시 로그인 요청', 'news-data config/tg_session.enc'),
}
# 키를 쓰는 서버 작업(연속 실패를 키 문제 후보로 볼 때)
JOB_KEYS = {'nd-telegram': 'TG', 'keys-work-auto': 'FINVIZ_AUTH',
            'freeze': 'FINVIZ_KEY', 'deploy-site': 'CLOUDFLARE_API_TOKEN', 'stock-fund': 'DART_API_KEY',
            'chart-api-sayo-auto': 'ANTHROPIC_API_KEY',
            'toss-us-close': 'TOSS', 'toss-master': 'TOSS', 'kis-us-close': 'KIS', 'kis-kr-funds': 'KIS',
            'etf-kiwoom-nav': 'KIWOOM', 'kiwoom-kr': 'KIWOOM', 'kiwoom-us': 'KIWOOM',
            'media-tmdb': 'TMDB_API_KEY', 'media-kobis': 'KOBIS_API_KEY',
            'alpaca-daily': 'ALPACA', 'alpaca-live': 'ALPACA', 'alpaca-news': 'ALPACA'}


def now():
    return dt.datetime.now(KST)


def http(url, headers=None, data=None, timeout=25):
    req = urllib.request.Request(url, headers=dict({'User-Agent': UA}, **(headers or {})), data=data)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read(200000)
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read(20000)
    except (urllib.error.URLError, OSError) as e:
        return -1, {}, type(e).__name__.encode()


def days_left(iso):
    try:
        d = dt.datetime.fromisoformat(iso.replace('Z', '+00:00').replace(' UTC', '+00:00'))
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return (d - now()).total_seconds() / 86400, d.astimezone(KST).strftime('%Y-%m-%d')
    except (ValueError, AttributeError):
        return None, None


def by_status(code, ok_codes=(200,), bad_codes=(400, 401, 403)):
    if code in ok_codes:
        return 'ok'
    if code in bad_codes:
        return 'bad'
    return 'err'


# ── 키마다 확인 ──
def c_github(v):
    code, h, _ = http('https://api.github.com/repos/hangseokemail-spec/seoks-ledger',
                      {'Authorization': 'Bearer ' + v, 'Accept': 'application/vnd.github+json'})
    st = by_status(code, bad_codes=(401, 403, 404))
    exp = h.get('github-authentication-token-expiration') or h.get('Github-Authentication-Token-Expiration')
    return st, exp


def c_cloudflare(v):
    acc = os.environ.get('CLOUDFLARE_ACCOUNT_ID', '')
    for u in ('https://api.cloudflare.com/client/v4/user/tokens/verify',
              f'https://api.cloudflare.com/client/v4/accounts/{acc}/tokens/verify' if acc else None):
        if not u:
            continue
        code, _, b = http(u, {'Authorization': 'Bearer ' + v})
        try:
            j = json.loads(b)
        except ValueError:
            j = {}
        if code == 200 and j.get('success'):
            r = j.get('result') or {}
            return ('ok' if r.get('status') == 'active' else 'bad'), r.get('expires_on')
    return ('bad' if code in (400, 401, 403) else 'err'), None


def c_finviz(v):
    tok = v.split('auth=')[-1].split('&')[0].strip()
    code, _, b = http('https://elite.finviz.com/export.ashx?v=111&f=idx_dji&auth=' + urllib.parse.quote(tok))
    if code == 200 and (b[:40].lower().find(b'ticker') >= 0 or b[:3] == b'"No' or b[:2] == b'No'):
        return 'ok', None
    if code in (200, 401, 403) and b'<html' in b[:2000].lower():
        return 'bad', None
    return by_status(code), None


def c_datagokr(v):  # 12/2 관세청 품목별 수출입실적(반도체 HS 8542) · 12/3 증권상품시세(O-hq-증권상품시세) — 키는 하나, 활용신청은 API마다
    k = v if '%' in v else urllib.parse.quote(v, safe='')
    got = {}
    for name, url in (('관세청', 'https://apis.data.go.kr/1220000/Itemtrade/getItemtradeList?serviceKey=' + k
                       + '&strtYymm=202509&endYymm=202509&hsSgn=8542'),
                      ('증권상품시세', 'https://apis.data.go.kr/1160100/GetSecuritiesProductInfoService_V2/getETFPriceInfo_V2?serviceKey=' + k
                       + '&resultType=json&numOfRows=1&pageNo=1')):
        code, _, b = http(url)
        t = b.decode('utf-8', 'ignore')
        if '<resultCode>00' in t or '"resultCode":"00"' in t:
            got[name] = 'ok'
        elif 'NOT_REGISTERED' in t or 'SERVICE_KEY' in t or code in (401, 403):
            got[name] = 'bad'
        else:
            got[name] = 'err'
    why = ' · '.join(f'{n} {s}' for n, s in got.items())
    if 'ok' in got.values():   # 키 자체는 살아 있음 — 못 쓰는 API는 활용신청·승인 문제
        return 'ok', why
    return ('bad' if 'bad' in got.values() else 'err'), why


def c_alphav(v):  # 12/2 실적 콜 녹취 시험용(무료 하루 25회 — 확인은 1회)
    code, _, b = http('https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol=IBM&apikey=' + urllib.parse.quote(v))
    t = b.decode('utf-8', 'ignore')
    if 'Global Quote' in t and '"01. symbol"' in t:
        return 'ok', None
    if 'Invalid API' in t or 'apikey is invalid' in t:
        return 'bad', None
    return 'err', None  # 'Note'·'Information'(한도)은 err


def c_equibles(v):  # 12/8 O-hq-어닝콜보조길 — 확인 1회(하루 100회 통에서 1)
    code, _, _ = http('https://api.equibles.com/v1/stocks/AAPL/prices?limit=1', {'Authorization': 'Bearer ' + v})
    return by_status(code, bad_codes=(401, 403)), None


def c_roic(v):  # 12/8 — 목록 1건만(무료 분당 5회)
    code, _, _ = http('https://api.roic.ai/v3.0.0/company-events?identifier=NASDAQ:AAPL&limit=1&apikey=' + urllib.parse.quote(v))
    return by_status(code, bad_codes=(401, 403)), None


def c_secua(v):  # 12/2 SEC는 키 대신 접속 이름(이름 + 메일)을 요구
    if '@' not in v:
        return 'bad', None
    code, _, _ = http('https://data.sec.gov/submissions/CIK0000320193.json', {'User-Agent': v})
    return by_status(code, bad_codes=(403,)), None


def c_naver():  # 12/2 네이버 검색 — 하루 1번(저녁 회차)만 뉴스 검색 1회, 셈은 core/data/naver.py 장부(본부 상한 1,000/일)
    sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
    import naver
    shape = naver.key_shape()          # ID 10자·Secret 40자(API HUB 발급분) — 값은 안 찍음
    if shape:
        return 'bad', shape
    ok, why = naver._take('keyhealth')
    if not ok:
        return 'skip', '네이버 검색 상한·예산 — ' + str(why)
    code, _, _ = http(naver.URL['news'] + '?query=' + urllib.parse.quote('코스피') + '&display=1',
                      naver.headers(os.environ['NAVER_CLIENT_ID'].strip(), os.environ['NAVER_CLIENT_SECRET'].strip()))
    if code == 429:
        return 'skip', '하루 한도 초과(429)'
    return by_status(code), None


def c_fred(v):
    code, _, _ = http('https://api.stlouisfed.org/fred/series?series_id=GNPCA&file_type=json&api_key=' + urllib.parse.quote(v))
    return by_status(code), None


GATE = os.environ.get('SEOKS_AI_GATE', 'http://127.0.0.1:8860')


def by_gate():
    """오픈AI와 구글 키는 서버 AI 통로(core/ai_gate)만 갖고 있다. 통로에 가장 짧은 물음 한 번씩 보내고(둘 합쳐 0.001달러도 안 됨), 통로가 아는 까닭과 풀리는 날을 적는다. 금액은 적지 않는다."""
    ask = {'OPENAI_API_KEY': ('openai', '/openai/v1/embeddings', 'search', {'model': 'text-embedding-3-small', 'input': '.'}),
           'GEMINI_API_KEY': ('google', '/google/v1beta/models/gemini-4-hydrogen:generateContent', 'hq', {'contents': [{'role': 'user', 'parts': [{'text': '.'}]}], 'generationConfig': {'maxOutputTokens': 1}})}
    got = {}
    for k, (eng, path, app, body) in ask.items():
        code, _, txt = http(GATE + path, {'content-type': 'application/json', 'x-seoks-app': app}, data=json.dumps(body).encode(), timeout=60)
        got[k] = (eng, code, txt)
    _, _, txt = http(GATE + '/status')
    try:
        items = json.loads(txt)['items']
    except (TypeError, ValueError, KeyError):
        items = []
    return {k: gate_says(code, txt, [x for x in items if str(x.get('id') or '').startswith(eng)]) for k, (eng, code, txt) in got.items()}


def gate_says(code, txt, items):
    txt = txt.decode('utf-8', 'replace') if isinstance(txt, bytes) else txt or ''
    if code == 200:
        return {'status': 'ok', 'expires': None}
    x = next((x for x in items if x.get('usable') is False), {})
    why = x.get('note') or ''
    if not why or '통로 한도' in why or '통로에서 꺼 둠' in txt or '몫을 다 씀' in txt:
        return {'status': 'err', 'expires': None, 'why': f'통로가 답하지 않음({code})' if not why else why}
    out = {'status': 'blocked' if '한도' in why else 'bad', 'expires': None, 'why': why}
    if out['status'] == 'blocked' and x.get('resets'):
        out['until'] = x['resets'] + 'T09:00+09:00'
    return out


def c_youtube(v):
    code, _, _ = http('https://www.googleapis.com/youtube/v3/i18nRegions?part=snippet&hl=ko&key=' + urllib.parse.quote(v))
    return by_status(code), None


def _anth_err(body):
    try:
        e = (json.loads(body) or {}).get('error') or {}
        return str(e.get('type') or ''), str(e.get('message') or '')
    except (TypeError, ValueError, AttributeError):
        return '', ''


def c_anthropic(v):
    """12/21 석스님 "계정 a의 api키가 여전히 거부야?" — 거부 까닭(키 폐기·권한·잔액)을 why에 남긴다(값·메시지 원문은 안 남김)."""
    h = {'x-api-key': v, 'anthropic-version': '2023-06-01'}
    code, _, body = http('https://api.anthropic.com/v1/models?limit=1', h)
    st = by_status(code)
    if st == 'bad':
        typ, _ = _anth_err(body)
        why = {401: '키 무효·폐기(401)', 403: '권한·조직 막힘(403)'}.get(code, f'HTTP {code}')
        return st, why + (f' {typ}' if typ else '')
    if st != 'ok':
        return st, None
    # 목록 조회는 잔액을 안 봄 — 가장 싼 모델에 1토큰 한 번으로 잔액·사용 한도만 확인(실패해도 '잔액'일 때만 bad)
    req = json.dumps({'model': 'claude-haiku-5-5', 'max_tokens': 1, 'messages': [{'role': 'user', 'content': '.'}]}).encode()
    c2, _, b2 = http('https://api.anthropic.com/v1/messages', dict(h, **{'content-type': 'application/json'}), data=req)
    typ, msg = _anth_err(b2)
    low = msg.lower()
    if c2 == 400 and ('credit balance' in low or 'billing' in low):
        return 'bad', '잔액 부족(400 credit)'
    if month_cap(c2, low):
        # 키는 살아 있고 콘솔 월 상한(석스님이 정한 값)만 찬 것 — 다시 발급할 일은 아님. 그래도 이 키로는 호출이 안 되니 'blocked'(다음 달 1일까지)로 적는다.
        # 12/22엔 'ok'로 적어서 12/25 A·B가 둘 다 막혔는데도 keyhealth.json이 둘 다 ok로 보였다(12/25 계정 A 편지 1925)
        return 'blocked', '이번 달 사용 한도 도달 — 다음 달 1일 풀림'
    if c2 in (401, 403):
        return 'bad', f'보내기 거부({c2}) {typ}'.strip()
    return 'ok', None


def c_tmdb(v):  # 12/3 단골 책방 — 설정 조회 한 번(가장 쌈)
    code, _, _ = http('https://api.themoviedb.org/3/configuration?api_key=' + urllib.parse.quote(v))
    return by_status(code, bad_codes=(401, 403)), None


def c_kobis(v):  # 12/3 단골 책방 — 2주 전 주간 박스오피스 한 번. 키가 틀리면 200에 faultInfo
    tgt = (now() - dt.timedelta(days=14)).strftime('%Y%m%d')
    code, _, body = http('https://www.kobis.or.kr/kobisopenapi/webservice/rest/boxoffice/searchWeeklyBoxOfficeList.json?weekGb=0&targetDt='
                         + tgt + '&key=' + urllib.parse.quote(v))
    if code != 200:
        return by_status(code), None
    try:
        j = json.loads(body)
    except (TypeError, ValueError):
        return 'err', None
    if 'faultInfo' in j:
        return 'bad', 'KOBIS 오류 ' + str((j.get('faultInfo') or {}).get('errorCode'))
    return ('ok' if 'boxOfficeResult' in j else 'err'), None


def c_dart(v):
    import re
    raw = v
    m = re.search(r'[0-9a-fA-F]{40}', v)
    v = m.group(0) if m else v
    # 값은 안 찍고 모양만(길이·40자 16진수인지) — 11/29 상태 100 원인 찾기
    shape = f"길이 {len(raw)}자, {'40자 16진수 있음' if m else '40자 16진수 없음'}{'(앞뒤에 다른 글자 섞임)' if m and v != raw else ''}"
    code, _, b = http('https://opendart.fss.or.kr/api/list.json?page_count=1&crtfc_key=' + urllib.parse.quote(v))  # 공시 목록 1건(기업개황은 상태 100이 나옴)
    try:
        s = json.loads(b).get('status')
    except ValueError:
        return by_status(code), f'답이 JSON 아님(HTTP {code}) · {shape}'
    return ('ok' if s in ('000', '013', '020') else 'bad' if s in ('010', '011', '012', '901') else 'err'), f'DART 상태 {s} · {shape}'


def c_telegram(v):  # 12/24 금융 신선도: 매일 열쇠 확인에 텔레그램이 빠져 있던 것 — getMe 한 번(보내는 것 없음)
    if not re.match(r'^\d+:[\w-]{30,}$', v):
        return 'skip', '봇 토큰 모양이 아님(채팅 번호 등) — 확인 안 함'
    try:
        code, _h, _b = http(f"https://api.telegram.org/bot{v}/getMe")
    except Exception:  # noqa
        return 'err', None
    return by_status(code, bad_codes=(401, 404)), None


def c_toss():
    sys.path.insert(0, os.path.join(HUB, 'core', 'toss'))
    from toss import Toss, TossError
    try:
        Toss(os.path.join(ROOT, 'state', 'toss')).get('/api/v1/exchange-rate', {'baseCurrency': 'USD', 'quoteCurrency': 'KRW'})
        return 'ok', None
    except TossError as e:
        return ('bad' if e.status in (401, 403) else 'err'), None


def c_kis():
    sys.path.insert(0, os.path.join(HUB, 'core', 'kis'))
    from kis import Kis, KisError
    try:
        Kis(os.path.join(ROOT, 'state', 'kis')).get('HHMCM000100C0', {})
        return 'ok', None
    except KisError as e:
        bad = e.status in (401, 403) or str(e.code).startswith('EGW0010') or e.code in ('EGW00103', 'EGW00105')
        return ('bad' if bad else 'err'), None


def c_kiwoom():
    """O-hq-키움풀(12/3): 토큰(au10001, 캐시 먼저) + ETF일별추이 한 건(ka40003 KODEX 200) — 키·허용 IP·모드를 한 번에 본다."""
    sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
    import kiwoom
    c = kiwoom.Client()
    if not c.token():
        ti = c.token_info
        return ('bad' if ti.get('http') in (401, 403) or str(ti.get('rc')) not in ('None', '') else 'err'), ('토큰 실패 ' + str(ti.get('rc')) + ' ' + str(ti.get('msg', ''))[:60])
    r = c.call('ka40003', {'stk_cd': '069500'}, list_key='etfdaly_trnsn')
    if r.ok:
        return 'ok', None
    return ('bad' if str(r.rc) in ('3', '8005', '8030', '8050', '8052') else 'err'), f'ka40003 {r.rc} {r.msg[:60]}'


def c_alpaca():
    """O-hq-알파카(12/3): 시세 data API 일봉 한 건(SPY, IEX) — 주문·계좌 주소는 부르지 않음."""
    sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
    import alpaca
    c = alpaca.Client()
    code, j = c.get('/v2/stocks/bars', {'symbols': 'SPY', 'timeframe': '1Day', 'limit': 1, 'feed': 'iex'}, tries=1)
    if code == 200:
        return 'ok', None
    return ('bad' if code in (401, 403) else 'err'), f'bars {code}'


def used_keys():
    """켜져 있는 작업이 실제로 쓰는 키만 검사(꺼 둔 기능의 키로 헛알림 안 가게 — 11/29 유튜브 수집 끈 뒤 YouTube 키가 거부로 나옴)."""
    try:
        d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'jobs.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return None
    used = set()
    for j in d.get('jobs', []):
        if j.get('name') == 'key-health' or not j.get('enabled', True) or j.get('where', 'server') == 'cloud' or not j.get('cron'):  # 손으로만 도는 시험 작업도 뺌
            continue
        used.update(j.get('env', []) + j.get('env_opt', []) + list((j.get('env_map') or {}).values()))
    if 'GH_TOKEN' in used:
        used.add('GITHUB_TOKEN')
    return used


def run_checks():
    env = os.environ
    out, seen_vals = {}, {}
    used = used_keys()
    plan = [('GITHUB_TOKEN', c_github), ('CLOUDFLARE_API_TOKEN', c_cloudflare), ('FINVIZ_API_KEY', c_finviz),
            ('FINVIZ_AUTH', c_finviz), ('FINVIZ_KEY', c_finviz), ('FRED_KEY', c_fred),
            ('YOUTUBE_API_KEY', c_youtube), ('ANTHROPIC_API_KEY', c_anthropic), ('ANTHROPIC_API_KEY_B', c_anthropic),
            ('DART_API_KEY', c_dart), ('DATA_GO_KR_KEY', c_datagokr), ('ALPHAVANTAGE_KEY', c_alphav), ('EQUIBLES_KEY', c_equibles), ('ROIC_KEY', c_roic), ('SEC_UA', c_secua),
            ('TMDB_API_KEY', c_tmdb), ('KOBIS_API_KEY', c_kobis)]
    ALWAYS = {'ANTHROPIC_API_KEY', 'ANTHROPIC_API_KEY_B', 'DATA_GO_KR_KEY', 'ALPHAVANTAGE_KEY', 'SEC_UA', 'EQUIBLES_KEY', 'ROIC_KEY'}  # 12/2 새로 받은 키 — 쓰는 작업이 붙기 전에도 확인
    for name, fn in plan:
        v = (env.get(name) or '').strip()
        if not v or (used is not None and name not in used and name not in ALWAYS):
            continue
        if v in seen_vals:                      # 같은 값(Finviz 셋 등)은 한 번만 묻고 결과를 나눠 씀
            out[name] = dict(out[seen_vals[v]], same_as=seen_vals[v])
            continue
        st, exp = 'err', None
        for attempt in range(2):                # '거부'는 30초 뒤 한 번 더 물어 맞을 때만(잠깐의 막힘으로 헛알림 안 가게)
            try:
                st, exp = fn(v)
            except Exception as e:  # noqa — 확인 코드 오류는 err
                st, exp = 'err', None
                print(name, '확인 코드 오류', type(e).__name__)
            if st != 'bad' or attempt:
                break
            time.sleep(30)
        if exp and not str(exp)[:4].isdigit():
            out[name] = {'status': st, 'expires': None, 'why': exp}
        else:
            out[name] = {'status': st, 'expires': exp}
        if st == 'blocked':
            out[name]['until'] = next_month()
        seen_vals[v] = name
        time.sleep(0.3)
    try:
        out.update(by_gate())
    except Exception as e:  # noqa — 통로가 멈춘 것은 outage의 몫
        print('통로 확인 못 함', type(e).__name__)
        out['OPENAI_API_KEY'] = out['GEMINI_API_KEY'] = {'status': 'err', 'expires': None, 'why': f'통로 확인 못 함({type(e).__name__})'}
    if env.get('TOSS_CLIENT_ID') and env.get('TOSS_CLIENT_SECRET'):
        try:
            out['TOSS'] = dict(zip(('status', 'expires'), c_toss()))
        except Exception as e:  # noqa
            out['TOSS'] = {'status': 'err', 'expires': None, 'why': type(e).__name__}
    if env.get('KIS_APP_KEY') and env.get('KIS_APP_SECRET'):
        try:
            out['KIS'] = dict(zip(('status', 'expires'), c_kis()))
        except Exception as e:  # noqa
            out['KIS'] = {'status': 'err', 'expires': None, 'why': type(e).__name__}
    if env.get('KIWOOM_APP_KEY') and env.get('KIWOOM_APP_SECRET'):
        try:
            st, why = c_kiwoom()
            out['KIWOOM'] = {'status': st, 'expires': None, **({'why': why} if why else {})}
        except Exception as e:  # noqa
            out['KIWOOM'] = {'status': 'err', 'expires': None, 'why': type(e).__name__}
    if env.get('ALPACA_API_KEY_ID') and env.get('ALPACA_API_SECRET'):
        try:
            st, why = c_alpaca()
            out['ALPACA'] = {'status': st, 'expires': None, **({'why': why} if why else {})}
        except Exception as e:  # noqa
            out['ALPACA'] = {'status': 'err', 'expires': None, 'why': type(e).__name__}
    if env.get('NAVER_CLIENT_ID') and env.get('NAVER_CLIENT_SECRET'):
        if now().hour < 12:                     # 하루 1번 — 저녁 19:05 회차만(아침 07:50은 건너뜀)
            out['NAVER'] = {'status': 'skip', 'expires': None, 'why': '하루 1번(저녁 회차)만 확인'}
        else:
            try:
                st, why = c_naver()
                out['NAVER'] = {'status': st, 'expires': None, **({'why': why} if why else {})}
            except Exception as e:  # noqa
                out['NAVER'] = {'status': 'err', 'expires': None, 'why': type(e).__name__}
    for name in ('TELEGRAM_BOT_TOKEN', 'TELEGRAM_HQ'):
        v = (env.get(name) or '').strip()
        if v and v not in seen_vals:
            try:
                st, why = c_telegram(v)
            except Exception as e:  # noqa
                st, why = 'err', type(e).__name__
            out[name] = {'status': st, 'expires': None, **({'why': why} if why else {})}
            seen_vals[v] = name
    for name in ('TIPRANKS_API_KEY', 'TIPRANKS_KEY'):
        if (env.get(name) or '').strip():
            out[name] = {'status': 'skip', 'expires': None, 'why': '공개된 확인 주소가 없어 값이 있는지만 봄 — TipRanks 자료가 비면 확인'}
            break
    if env.get('ONESIGNAL_KEY') and (used is None or 'ONESIGNAL_KEY' in used):
        out['ONESIGNAL_KEY'] = {'status': 'skip', 'expires': None, 'why': '앱 아이디 없이 확인 길 없음 — 풍향계 알림이 안 오면 확인'}
    return out


def month_cap(code, low):
    """콘솔 월 상한 오류인가. 공용 통로(core/tools/claude_api.py)가 키 소진으로 보는 것과 같은 문구"""
    return (code == 400 and ('usage limit' in low or 'usage limits' in low)) or (code == 429 and 'spend' in low)


def next_month(t=None):
    # 클로드 한도는 세계 표준시 1일 0시(한국 9시)에 풀린다. 거절 글이 "regain access on <1일> at 00:00 UTC"
    t = (t or now()).astimezone(dt.timezone.utc)
    return dt.datetime(t.year + (t.month == 12), t.month % 12 + 1, 1, tzinfo=dt.timezone.utc).astimezone(KST).isoformat(timespec='minutes')


def apply_expiry(res):
    """서버가 알려 준 만료일 + 선생님이 적은 만료일(key_expiry.json) → warn."""
    try:
        manual = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'key_expiry.json'), encoding='utf-8'))
    except (OSError, ValueError):
        manual = {}
    for k, v in manual.items():
        if k.startswith('_'):
            continue
        res.setdefault(k, {'status': 'skip', 'expires': None})
        if not res[k].get('expires'):
            res[k]['expires'] = v + 'T23:59:00+09:00'
            res[k]['expires_src'] = '선생님 기록'
    for k, r in res.items():
        if r.get('expires'):
            left, day = days_left(r['expires'])
            r['expires_kst'] = day
            if left is not None:
                r['days_left'] = round(left, 1)
                if left < 0 and r['status'] in ('ok', 'skip'):
                    r['status'] = 'bad'
                elif left <= WARN_DAYS[0] and r['status'] in ('ok', 'skip'):
                    r['status'] = 'warn'


def job_hints():
    hints = {}
    for f in os.listdir(os.path.join(ROOT, 'state')) if os.path.isdir(os.path.join(ROOT, 'state')) else []:
        if not (f.startswith('state-') and f.endswith('.json')):
            continue
        try:
            jobs = json.load(open(os.path.join(ROOT, 'state', f))).get('jobs') or {}
        except (OSError, ValueError):
            continue
        for name, js in jobs.items():
            k = JOB_KEYS.get(name)
            if not k or js.get('fail_streak', 0) < 2:
                continue
            try:
                quiet = (now() - dt.datetime.fromisoformat(js['last_ok'])).total_seconds() / 86400 if js.get('last_ok') else 99
            except ValueError:
                quiet = 99
            if quiet >= QUIET_DAYS:             # 3일 넘게 한 번도 성공 못 함
                hints.setdefault(k, []).append(f"{name} {js['fail_streak']}번 연속 실패(마지막 성공 {js.get('last_ok', '없음')[:10]})")
    return hints


def main():
    dry = '--dry' in sys.argv
    res = run_checks()
    apply_expiry(res)
    for k, h in job_hints().items():
        res.setdefault(k, {'status': 'skip', 'expires': None})
        res[k]['job_fail'] = h
        if res[k]['status'] in ('ok', 'skip'):
            res[k]['status'] = 'suspect'
    stamp = now()
    pub = {'checked_at': stamp.isoformat(timespec='seconds'), 'about': 'core/runner/keyhealth.py — 키 이름·상태·만료일만(값 없음)',
           'keys': {k: {x: r[x] for x in ('status', 'expires_kst', 'days_left', 'same_as', 'job_fail', 'why', 'until') if r.get(x) is not None}
                    for k, r in sorted(res.items())}}
    for k, r in sorted(res.items()):
        print(f"{k:22} {r['status']:7} {r.get('expires_kst') or ''} {r.get('days_left', '')} {'; '.join(r.get('job_fail') or [])}")
    if dry:
        return 0
    # 알림 장부(서버): 같은 상태는 3일에 한 번만 다시 알림, 미리 알림은 14·7·3·1일 칸마다 한 번
    sp = os.path.join(ROOT, 'state', 'keyhealth_seen.json')
    try:
        seen = json.load(open(sp))
    except (OSError, ValueError):
        seen = {}
    alert = []
    t = stamp.timestamp()
    for k, r in res.items():
        st = r['status']
        prev = seen.get(k) or {}
        if st not in ('bad', 'warn', 'suspect'):
            seen.pop(k, None)
            continue
        first = prev.get('first', t)
        r['bad_days'] = round((t - first) / 86400, 1)
        due = (st == 'suspect'                                   # 작업 쪽은 이미 3일 넘게 성공 없음을 확인함
               or st == 'warn'                                   # 만료 3일 전(만료일을 아는 키만)
               or (t - first) >= QUIET_DAYS * 86400 - 3600)      # 거부가 3일 이어짐(검사 시각 오차 1시간)
        recent = (t - prev.get('at', 0)) < REMIND_DAYS * 86400
        if due and not (recent and prev.get('band') == st):
            alert.append(k)
            seen[k] = {'first': first, 'band': st, 'at': t}
        else:
            seen[k] = dict(prev, first=first)
    os.makedirs(os.path.dirname(sp), exist_ok=True)
    json.dump(seen, open(sp, 'w'))
    os.makedirs(os.path.join(OUT, 'core', 'ops'), exist_ok=True)
    with open(os.path.join(OUT, 'core', 'ops', 'keyhealth.json'), 'w', encoding='utf-8') as f:
        json.dump(pub, f, ensure_ascii=False, indent=1)
    if alert:
        lines, short = [], []
        for k in alert:
            r = res[k]
            nm, cmd, where = INFO.get(k, (k, f'sudo seoks-secret {k}', ''))
            what = {'bad': f"만료·거부가 {r.get('bad_days')}일째 — 이 키로 자료가 안 들어옴", 'suspect': '키를 쓰는 작업이 연달아 실패 — 키 문제일 수 있음',
                    'warn': f"{r.get('expires_kst')} 만료 예정({r.get('days_left')}일 남음)"}[r['status']]
            lines.append(f'- **{nm}**(`{k}`): {what}' + (f" ({'; '.join(r['job_fail'])})" if r.get('job_fail') else '')
                         + f'\n  - 다시 받는 곳: {where}\n  - 넣는 법: 서버 터미널 `{cmd}`')
            short.append(f"{nm} {'만료' if r['status'] == 'bad' else '곧 만료' if r['status'] == 'warn' else '의심'}")
        fn = os.path.join(OUT, 'core', 'signal', 'hq', 'inbox', f"{stamp:%Y%m%d-%H%M}-키알림-{len(alert)}개.md")
        os.makedirs(os.path.dirname(fn), exist_ok=True)
        with open(fn, 'w', encoding='utf-8') as f:
            f.write(f"""# 키 알림: {', '.join(short)}

- 보낸 곳: 서버 key-health
- 받는 곳: hq
- 급함: 즉시
- 할 일: 선생님 휴대폰에 한 줄 알림을 보낸다 — "키 알림: {', '.join(short)} → 다시 발급해 서버에 넣어 주세요(편지에 받는 곳·명령)". 키 값은 묻지도 쓰지도 않는다. 선생님이 넣었다고 하시면 지휘 본부가 다음 수집으로 확인.
- 읽을 파일: core/ops/keyhealth.json
- 마감: 없음
- 회신 받을 곳: 없음(알림만)

{chr(10).join(lines)}

(선생님 11/29 17:36 "api가 마감되어 정보가 더 안들어오면 나한테 알림줘. 다시 발급받아 넣게" — core/runner/keyhealth.py)
""")
        print('알림 편지', fn)
    return 0


if __name__ == '__main__':
    sys.exit(main())
