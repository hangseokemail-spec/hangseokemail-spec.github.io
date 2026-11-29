"""토스증권 Open API 조회 전용 손잡이 — 서버 수집기(collect.py)만 쓴다.

2026-11-29 선생님 결정: 토스증권 키는 아마존 서버 한 곳(/etc/seoks/secrets.env 의 TOSS_CLIENT_ID·TOSS_CLIENT_SECRET)에만 두고,
수집기 하나가 받아 나눠 준다. 앱은 토스에 직접 가지 않는다(core/toss/README.md).

지키는 것
- **조회만**: GET 허용 목록(아래 ALLOW)만 부른다. 주문·정정·취소·조건주문·매수가능금액 같은 주문 쪽 주소는 코드에서 막는다.
  토큰 발급(POST /oauth2/token) 말고 POST·DELETE는 아예 없다.
- **토큰 하나**: 토스는 클라이언트당 유효한 토큰이 1개라 다시 발급하면 앞 토큰이 바로 끊긴다. 그래서 토큰을 서버 파일 한 곳에
  두고(600) 잠금(flock) 안에서만 새로 받는다. 만료 5분 전까지 같은 토큰을 다시 쓴다.
- **호출 한도**: 그룹별 초당 한도(문서 2026-11 기준)보다 조금 느리게. 429면 Retry-After만큼 쉬고 다시.
- 비밀값·토큰은 화면·로그·파일 어디에도 찍지 않는다(토큰 파일만 예외 — 600).
"""
import fcntl, json, os, sys, time, urllib.error, urllib.parse, urllib.request

BASE = os.environ.get('TOSS_BASE', 'https://openapi.tossinvest.com')
UA = 'seoks-toss/1.0'

# 경로 머리 → (한도 그룹, 초당 횟수). 주문 쪽(orders·conditional-orders·buying-power·sellable-quantity·commissions)은 없음 = 금지.
ALLOW = [
    ('/api/v1/orderbook', 'MARKET_DATA', 15), ('/api/v1/prices', 'MARKET_DATA', 15),
    ('/api/v1/trades', 'MARKET_DATA', 15), ('/api/v1/price-limits', 'MARKET_DATA', 15),
    ('/api/v1/candles', 'MARKET_DATA_CHART', 20),
    ('/api/v1/stocks/all', 'STOCK_ALL', 1), ('/api/v1/stocks', 'STOCK', 5),
    ('/api/v1/exchange-rate', 'MARKET_INFO', 3), ('/api/v1/market-calendar', 'MARKET_INFO', 3),
    ('/api/v1/rankings/investor-trading', 'RANKING', 5), ('/api/v1/rankings', 'RANKING', 5),
    ('/api/v1/market-indicators/prices', 'MARKET_INDICATOR_PRICE', 10),
    ('/api/v1/market-indicators/', 'MARKET_INDICATOR', 5),
    ('/api/v1/sectors/rankings', 'SECTOR_RANKING', 5), ('/api/v1/sectors', 'SECTOR', 5),
]
# 계좌(본인 보유·거래내역)는 allow_account=True일 때만 — 결과는 비공개 원장에만 둔다.
ALLOW_ACCOUNT = [('/api/v1/accounts', 'ACCOUNT', 1), ('/api/v1/holdings', 'ASSET', 5),
                 ('/api/v1/transactions', 'TRANSACTION', 5)]
DENY = ('/api/v1/orders', '/api/v1/conditional-orders', '/api/v1/buying-power',
        '/api/v1/sellable-quantity', '/api/v1/commissions')


class TossError(Exception):
    def __init__(self, status, code, msg=''):
        super().__init__(f'{status} {code} {msg}'.strip())
        self.status, self.code = status, code


class Toss:
    def __init__(self, state_dir, allow_account=False):
        self.cid = (os.environ.get('TOSS_CLIENT_ID') or '').strip()
        self.sec = (os.environ.get('TOSS_CLIENT_SECRET') or '').strip()
        if not self.cid or not self.sec:
            raise SystemExit('토스 비밀값(TOSS_CLIENT_ID·TOSS_CLIENT_SECRET)이 없어요 — sudo seoks-secret 으로 넣어 주세요')
        self.dir = state_dir
        os.makedirs(state_dir, exist_ok=True)
        self.tok_path = os.path.join(state_dir, 'token.json')
        self.allow = ALLOW + (ALLOW_ACCOUNT if allow_account else [])
        self.last = {}          # 그룹 → 마지막 호출 시각
        self.calls = {}         # 그룹 → 횟수(사용량 장부용)
        self.errors = 0
        self.token = None

    # ── 토큰 ──
    def _read_tok(self):
        try:
            t = json.load(open(self.tok_path))
            if t.get('cid') == self.cid[-6:] and t.get('exp', 0) - 300 > time.time():
                return t['access_token']
        except (OSError, ValueError, KeyError):
            pass
        return None

    def _issue(self, bad=None):
        """잠금 안에서: 파일 토큰이 쓸 만하고(그리고 방금 실패한 그 토큰이 아니면) 그대로, 아니면 새로 받는다."""
        with open(os.path.join(self.dir, 'token.lock'), 'w') as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            t = self._read_tok()
            if t and t != bad:
                return t
            body = urllib.parse.urlencode({'grant_type': 'client_credentials',
                                           'client_id': self.cid, 'client_secret': self.sec}).encode()
            req = urllib.request.Request(BASE + '/oauth2/token', data=body, method='POST', headers={
                'Content-Type': 'application/x-www-form-urlencoded', 'User-Agent': UA})
            self.calls['AUTH'] = self.calls.get('AUTH', 0) + 1
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    j = json.loads(r.read())
            except urllib.error.HTTPError as e:
                try:
                    j = json.loads(e.read())
                except ValueError:
                    j = {}
                hint = {401: '아이디·비밀 문구가 틀렸어요(앞뒤 빈칸 확인)', 403: '허용 IP에 서버 3.34.169.45 를 넣어 주세요'}.get(e.code, '')
                raise TossError(e.code, j.get('error', 'token'), hint)
            except (urllib.error.URLError, OSError, ValueError) as e:
                raise TossError(-1, 'network', 'token ' + type(e).__name__)
            tok = j['access_token']
            exp = time.time() + int(j.get('expires_in', 86400))
            tmp = self.tok_path + '.tmp'
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, 'w') as f:
                json.dump({'access_token': tok, 'exp': exp, 'cid': self.cid[-6:]}, f)
            os.replace(tmp, self.tok_path)
            return tok

    # ── 부르기 ──
    def _group(self, path):
        if any(path.startswith(d) for d in DENY):
            raise TossError(0, 'blocked', f'조회 전용 손잡이라 {path} 는 부르지 않아요')
        for head, g, tps in self.allow:
            if path.startswith(head):
                return g, tps
        raise TossError(0, 'not-allowed', f'허용 목록에 없는 주소 {path}')

    def get(self, path, params=None, account=None, tries=4):
        g, tps = self._group(path)
        q = urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v is not None}, safe=',')
        url = BASE + path + ('?' + q if q else '')
        if self.token is None:
            self.token = self._read_tok() or self._issue()
        for n in range(tries):
            gap = 1.0 / tps * 1.15
            wait = self.last.get(g, 0) + gap - time.time()
            if wait > 0:
                time.sleep(wait)
            self.last[g] = time.time()
            self.calls[g] = self.calls.get(g, 0) + 1
            hdr = {'Authorization': 'Bearer ' + self.token, 'User-Agent': UA, 'Accept': 'application/json'}
            if account is not None:
                hdr['X-Tossinvest-Account'] = str(account)
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=30) as r:
                    return json.loads(r.read()).get('result')
            except urllib.error.HTTPError as e:
                try:
                    err = (json.loads(e.read()) or {}).get('error') or {}
                except ValueError:
                    err = {}
                code = err.get('code', '') if isinstance(err, dict) else str(err)
                if e.code == 401 and n < tries - 1:
                    self.token = self._issue(bad=self.token)       # 다른 곳이 다시 받았거나 만료
                    continue
                if e.code == 429 and n < tries - 1:
                    time.sleep(min(10, float(e.headers.get('Retry-After') or 1)))
                    continue
                if e.code >= 500 and n < tries - 1:
                    time.sleep(2 * (n + 1))
                    continue
                self.errors += 1
                raise TossError(e.code, code, err.get('message', '') if isinstance(err, dict) else '')
            except (urllib.error.URLError, OSError, ValueError) as e:
                if n < tries - 1:
                    time.sleep(2 * (n + 1))
                    continue
                self.errors += 1
                raise TossError(-1, 'network', type(e).__name__)


if __name__ == '__main__':
    # 시험: python3 toss.py <상태 폴더>  → 토큰을 받고 환율 한 번(값은 환율만 찍음)
    t = Toss(sys.argv[1] if len(sys.argv) > 1 else '/tmp/toss-state')
    r = t.get('/api/v1/exchange-rate', {'baseCurrency': 'USD', 'quoteCurrency': 'KRW'})
    print('토스 연결 됨 — USD/KRW', (r or {}).get('rate'), (r or {}).get('validFrom'))
