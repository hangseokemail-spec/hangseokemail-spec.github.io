"""한국투자증권 Open API(KIS) 조회 전용 손잡이 — 서버 수집기(core/kis/collect.py)만 쓴다.

2026-11-29 선생님 결정: 토스와 같은 방식 — 실전 앱 키(KIS_APP_KEY·KIS_APP_SECRET)는 서버 /etc/seoks/secrets.env 에만,
수집기 하나가 받아 나눠 준다. 계좌번호는 쓰지 않는다.

지키는 것
- **조회만**: GET이고 주소가 /uapi/.../quotations/ 또는 /ranking/ 이며 TR ID가 허용 목록(TR)에 있을 때만 부른다.
  주문(/trading/)·잔고·계좌 주소는 코드에서 막는다. POST는 토큰 발급(/oauth2/tokenP)뿐.
- **토큰은 하루 한 번**: 한투는 1분에 1번만 발급되고 발급할 때마다 알림이 간다. 토큰 파일 하나(600)를 잠금 안에서만 새로 받고,
  만료 10분 전까지 다시 쓴다. 새로 받는 간격은 최소 65초.
- **호출 한도**: 실전 초당 약 20건(공식 예제 0.05초 간격) — 여기서는 0.08초 간격. EGW00201(초과)이면 1초 쉬고 다시.
"""
import fcntl, json, os, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

BASE = os.environ.get('KIS_BASE', 'https://openapi.koreainvestment.com:9443')
KST = ZoneInfo('Asia/Seoul')
GAP = 0.08

# 쓰는 TR만 — 모두 시세·순위·뉴스(조회)
TR = {
    'HHDFS76300000': '/uapi/overseas-stock/v1/ranking/new-highlow',       # 해외 신고가·신저가
    'HHDFS76270000': '/uapi/overseas-stock/v1/ranking/volume-surge',      # 해외 거래량 급증
    'HHDFS76280000': '/uapi/overseas-stock/v1/ranking/volume-power',      # 해외 매수 체결강도 상위
    'HHDFS76290000': '/uapi/overseas-stock/v1/ranking/updown-rate',       # 해외 상승률·하락률(기간)
    'HHPSTH60100C1': '/uapi/overseas-price/v1/quotations/news-title',     # 해외 뉴스 종합(제목)
    'FHKST649100C0': '/uapi/domestic-stock/v1/quotations/mktfunds',       # 국내 증시자금 종합(고객예탁금·신용융자 등)
    'HHMCM000100C0': '/uapi/domestic-stock/v1/ranking/hts-top-view',      # 국내 HTS 조회 상위 20
    'FHKST01011800': '/uapi/domestic-stock/v1/quotations/news-title',     # 국내 종합 시황·공시(제목)
    'FHKST11300006': '/uapi/domestic-stock/v1/quotations/intstock-multprice',     # 국내 여러 종목 현재가(한 번에 30개, 12/23 토스 예비)
    'FHKST121600C0': '/uapi/etfetn/v1/quotations/inquire-component-stock-price',  # 국내 ETF 구성종목시세(O-etf-3 시험, 12/2)
}
DENY = ('/trading/', 'inquire-balance', 'order', 'psbl')


class KisError(Exception):
    def __init__(self, status, code, msg=''):
        super().__init__(f'{status} {code} {msg}'.strip())
        self.status, self.code = status, code


class Kis:
    def __init__(self, state_dir):
        self.key = (os.environ.get('KIS_APP_KEY') or '').strip()
        self.sec = (os.environ.get('KIS_APP_SECRET') or '').strip()
        if not self.key or not self.sec:
            raise SystemExit('한투 비밀값(KIS_APP_KEY·KIS_APP_SECRET)이 없어요 — sudo seoks-secret 으로 넣어 주세요')
        self.dir = state_dir
        os.makedirs(state_dir, exist_ok=True)
        self.tok_path = os.path.join(state_dir, 'token.json')
        self.token = None
        self.last = 0.0
        self.calls = {}
        self.errors = 0

    def _read_tok(self):
        try:
            t = json.load(open(self.tok_path))
            if t.get('kid') == self.key[-6:] and t.get('exp', 0) - 600 > time.time():
                return t['access_token']
        except (OSError, ValueError, KeyError):
            pass
        return None

    def _issue(self, bad=None):
        with open(os.path.join(self.dir, 'token.lock'), 'w') as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            t = self._read_tok()
            if t and t != bad:
                return t
            try:
                last = json.load(open(self.tok_path)).get('issued', 0)
            except (OSError, ValueError):
                last = 0
            wait = last + 65 - time.time()
            if wait > 0:
                time.sleep(wait)
            body = json.dumps({'grant_type': 'client_credentials', 'appkey': self.key, 'appsecret': self.sec}).encode()
            req = urllib.request.Request(BASE + '/oauth2/tokenP', data=body, method='POST',
                                         headers={'content-type': 'application/json; charset=utf-8'})
            self.calls['AUTH'] = self.calls.get('AUTH', 0) + 1
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    j = json.loads(r.read())
            except urllib.error.HTTPError as e:
                try:
                    j = json.loads(e.read())
                except ValueError:
                    j = {}
                raise KisError(e.code, j.get('error_code', 'token'), j.get('error_description', ''))
            except (urllib.error.URLError, OSError, ValueError) as e:
                raise KisError(-1, 'network', 'token ' + type(e).__name__)
            tok = j['access_token']
            try:
                exp = datetime.strptime(j['access_token_token_expired'], '%Y-%m-%d %H:%M:%S').replace(tzinfo=KST).timestamp()
            except (KeyError, ValueError):
                exp = time.time() + int(j.get('expires_in', 86400))
            tmp = self.tok_path + '.tmp'
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, 'w') as f:
                json.dump({'access_token': tok, 'exp': exp, 'issued': time.time(), 'kid': self.key[-6:]}, f)
            os.replace(tmp, self.tok_path)
            return tok

    def get(self, tr_id, params, tr_cont='', tries=4):
        path = TR.get(tr_id)
        if not path or any(d in path for d in DENY):
            raise KisError(0, 'not-allowed', f'허용 목록에 없는 TR {tr_id}')
        url = BASE + path + '?' + urllib.parse.urlencode(params)
        if self.token is None:
            self.token = self._read_tok() or self._issue()
        for n in range(tries):
            w = self.last + GAP - time.time()
            if w > 0:
                time.sleep(w)
            self.last = time.time()
            self.calls[tr_id] = self.calls.get(tr_id, 0) + 1
            hdr = {'content-type': 'application/json; charset=utf-8', 'authorization': 'Bearer ' + self.token,
                   'appkey': self.key, 'appsecret': self.sec, 'tr_id': tr_id, 'custtype': 'P', 'tr_cont': tr_cont}
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=30) as r:
                    j = json.loads(r.read())
                    nxt = r.headers.get('tr_cont', '')
            except urllib.error.HTTPError as e:
                try:
                    j = json.loads(e.read())
                except ValueError:
                    j = {}
                code = j.get('msg_cd') or j.get('error_code') or ''
                if code == 'EGW00201' and n < tries - 1:
                    time.sleep(1)
                    continue
                if (e.code == 401 or code in ('EGW00123', 'EGW00121')) and n < tries - 1:
                    self.token = self._issue(bad=self.token)
                    continue
                if e.code >= 500 and n < tries - 1:
                    time.sleep(2 * (n + 1))
                    continue
                self.errors += 1
                raise KisError(e.code, code, j.get('msg1', ''))
            except (urllib.error.URLError, OSError, ValueError) as e:
                if n < tries - 1:
                    time.sleep(2 * (n + 1))
                    continue
                self.errors += 1
                raise KisError(-1, 'network', type(e).__name__)
            if j.get('rt_cd') not in ('0', None):
                code = j.get('msg_cd', '')
                if code == 'EGW00201' and n < tries - 1:
                    time.sleep(1)
                    continue
                if code in ('EGW00123', 'EGW00121') and n < tries - 1:
                    self.token = self._issue(bad=self.token)
                    continue
                self.errors += 1
                raise KisError(200, code, j.get('msg1', ''))
            j['_next'] = nxt
            return j
