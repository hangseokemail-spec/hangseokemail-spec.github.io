#!/usr/bin/env python3
"""실적 레이더 v2 — 문답 한국어 풀이 API(누르면 그때 Sonnet으로, 한 번 만든 풀이는 저장해 다시 안 부름).

석스님 2026-12-08 08:34: "질의응답 한글 풀이는 클릭하면 소넷 API로. 다 바꿔 놓는 건 아깝다. 시총 20위 안 회사들만 미리
해 두고 나머지는 클릭하면 API로." — 미리 만든 풀이(시총 20위+8개사)는 화면에 내장, 나머지는 이 API.

  GET /radar/qa?call=<티커>-FY<연도>Q<분기>&n=<문답 번호>   → {ok, cached, model, item:{n,topic,asker,firm,q_short,q_ko,a_by,a_role,a_ko,quote,loc}}
  GET /radar/qa/src?call=<id>&n=<번호>  → (잠금) 문답 원문 {turns:[{loc,kind,speaker,role,text}], has_tr} — 12/10 「질의응답 보기」
  GET /radar/qa/tr?call=<id>&n=<번호>   → (잠금) '번역 보기' 한국어 번역 {turns:[{loc,ko}]} — 서버 키 금고 길, qa_cache/<id>/<n>.tr.json에 저장
  GET /radar/call/full?call=<id>     → (잠금) 어닝콜 전문 {turns:[{i,sec:'prepared'|'qa',qn?,speaker,role,loc,en,ko?,part,cont?,closing?}], parts, tr_cached:[k…]} — 12/15 전문 팝업
  GET /radar/call/tr?call=<id>&part=<k> → (잠금) 전문 k번째 조각(약 6,000자) 한국어 {part, turns:[{i,ko}]} — qa_cache/<id>/full.<k>.tr.json에 저장
  GET /radar/dangol → (잠금) 단골집 서가 자료 · POST /radar/dangol/sync {endpoint, token} → (잠금) 시트 연결 정보 맡기기(12/25)
  GET /radar/qa/health                                         → {ok, today, used, cap}
  GET /radar/prepared?call=<id>   → 준비 발언 주제별 요지(미리 만든 곳만) · GET /radar/me → {unlocked}
  POST /radar/login {"pw": …}     → 맞으면 서명 쿠키 1년(Path=/api — 12/9부터, HttpOnly·Secure) — 기기마다 기억
  GET/POST /radar/opt {"key"?, "model"?, "clear_key"?} (잠금 풀린 기기만) → 설정 금고: Claude API 키·풀이 모델을 서버에 하나만 둔다
       (12/9 20:46 석스님 "어디서든 옵션에 api키 넣으면 되게 하고.. 비번만 맞추면 볼 수 있게"). 값은 <state>/radar_opt.json(0600, 서비스만)
       에만 — 화면에는 끝 네 글자만, 기록·저장소·응답 어디에도 키 값 없음. /radar/qa는 이 키·모델을 쓴다(머리글 X-Claude-Key가 오면 그것 먼저).
  (12/10 자산관리사 알림) GET /wealth/push/key → VAPID 공개 키 · POST /wealth/push/subscribe {PushSubscription.toJSON()} · POST /wealth/push/unsubscribe {endpoint} · POST /wealth/ack {id}('봤음')
  (12/11 브리프 Port 탭) GET /wealth/pick → 모아보기 최신 판단·성적·ETF 속만(가벼운 판)
  (12/17 공용 키) POST /wealth/claude — 자산관리사 화면의 Claude 부르기를 서버 공용 키로(화면에 키 안 넣음)
  (12/17 공용 키) POST /ai/claude {app: stock|chart|dangol|bioinfo, …} — 누구나 여는 앱의 Claude 부르기(앱·IP 하루 상한, work 등급)
  (12/11 물어보기 API) POST /wealth/ask {q, scope} → {id, status:'생각 중'} · GET /wealth/ask/<id> → 상태·위원 진행·답(core/wealth/ask_api.py)
  (12/10 자산관리사 2판) GET /wealth/book → 장부 거울(계좌·보유·바뀐 기록·판단·알림·성적표·물어보기) · POST /wealth/book → core/wealth/book.py 규칙으로 적용 · GET·POST /wealth/qa {text} → 물어보기
  (12/9 자산관리사, 같은 쿠키) POST /wealth/weights {"scopes":{"us"|"family":{"weights":{종목:%},"meta":{종목:{axis,cls}},"asof"}}}
       → 202, 금액·수량 칸·100 넘는 값은 400 · GET /wealth/feed → 판단 재료(core/wealth/score.py가 만든 것) · /radar/me는 옛 쿠키를 /api로 다시 심음
  (앞에 /api가 붙어도 같음 — seoks.app/api/radar/* 를 Cloudflare Pages 함수가 이 서버로 넘김)
- 입력은 콜 id·문답 번호뿐. 원문은 서버의 비공개 장부 사본(<ledger>/radar/calls_in/<id>.json)에서 읽는다. 원문은 잠금 풀린 기기의 /radar/qa/src·/radar/call/full에만 돌려준다.
- 모델은 core/models/roles.json의 tiers.work.model(지금 Sonnet). 키는 환경 변수 ANTHROPIC_API_KEY(값은 어디에도 쓰지 않음).
- 저장: <ledger>/radar/qa_cache/<id>/<n>.json — 있으면 그대로 돌려줌. --push면 저장 뒤 장부에 커밋·푸시(묶어서).
- 하루 상한(KST) 기본 300회 — 넘으면 429. 같은 문답을 동시에 두 번 부르지 않음(잠금).
- 듣는 곳은 127.0.0.1만 — 밖에서는 Caddy(radar.3-34-169-45.sslip.io) → seoks.app/radar/·/api/radar/(Cloudflare Pages 함수가 넘김).
- --gate: 비밀번호 문지기(석스님 12/8 08:40~46). 입력값 sha256을 PW_SHA256과 비교 → 맞으면 서명 쿠키 30일, 틀리면 비밀번호 화면만,
  5번 틀리면 10분, 더 틀리면 두 배씩 막음. 비밀번호를 바꾸면 모든 기기가 다시 로그인. /radar/ 화면(비공개 장부 radar/v2/index.html)과 /api/radar/qa 둘 다 쿠키 없이는 안 내줌(401).
  python3 core/radar/qa_api.py --ledger <seoks-ledger> [--port 8830] [--cap 300] [--state DIR] [--push] [--allow-origin URL]
  python3 core/radar/qa_api.py --ledger <L> --once NVDA-FY2027Q3 3     # 서버 없이 한 번(시험)
표준 라이브러리만.
"""
import argparse, datetime as dt, http.server, ipaddress, json, os, re, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import plan_pub  # 「지금 사?」에 내보낼 칸
from qa_check import quote_check, turn_index, num_check  # 인용·숫자 대조는 미리 만든 풀이와 같은 코드
sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
try:
    import claude_api as CA  # 공용 통로
except Exception as _e:  # 통로가 없어도 자기 키 길은 돈다
    print(f'[qa_api] 공용 통로 못 읽음: {type(_e).__name__} {_e}', file=sys.stderr)
    CA = None
# 자산관리사 비중 받기·판단 재료(12/9 B 일감 '비중 서버로 간단히') — 같은 잠금 쿠키로 /api/wealth/*
try:
    import importlib.util as _ilu
    _sp = _ilu.spec_from_file_location('wealth_score', os.path.join(HUB, 'core', 'wealth', 'score.py'))
    WEALTH = _ilu.module_from_spec(_sp)
    _sp.loader.exec_module(WEALTH)
except Exception as _e:  # 없으면 /api/wealth만 503, 레이더는 그대로
    print(f'[qa_api] 자산관리사 모듈 못 읽음: {type(_e).__name__} {_e}', file=sys.stderr)
    WEALTH = None
# 자산관리사 웹 푸시 구독(12/10 2판 ② — core/wealth/push.py) · GET /wealth/push/key · POST /wealth/push/subscribe|unsubscribe
try:
    _sp2 = _ilu.spec_from_file_location('wealth_push', os.path.join(HUB, 'core', 'wealth', 'push.py'))
    WPUSH = _ilu.module_from_spec(_sp2)
    _sp2.loader.exec_module(WPUSH)
except Exception as _e:
    print(f'[qa_api] 자산관리사 푸시 모듈 못 읽음: {type(_e).__name__} {_e}', file=sys.stderr)
    WPUSH = None
# 자산관리사 2판 장부 길(12/10 B 일감 '2판 ① 장부·입력·화면') — GET·POST /api/wealth/book, 같은 쿠키
try:
    _sp3 = _ilu.spec_from_file_location('wealth_book', os.path.join(HUB, 'core', 'wealth', 'book.py'))
    BOOK = _ilu.module_from_spec(_sp3)
    _sp3.loader.exec_module(BOOK)
except Exception as _e:  # 없으면 /api/wealth/book만 503
    print(f'[qa_api] 자산관리사 장부 모듈 못 읽음: {type(_e).__name__} {_e}', file=sys.stderr)
    BOOK = None

# 자산관리사 물어보기 API 협의체(12/11 22:18 석스님 "오퍼스 2명 협의체로 바로 답하게") — POST /api/wealth/ask · GET /api/wealth/ask/<id>
try:
    _sp4 = _ilu.spec_from_file_location('wealth_ask', os.path.join(HUB, 'core', 'wealth', 'ask_api.py'))
    ASK = _ilu.module_from_spec(_sp4)
    _sp4.loader.exec_module(ASK)
except Exception as _e:  # 없으면 /api/wealth/ask만 503(화면은 예전 길로)
    print(f'[qa_api] 자산관리사 물어보기 모듈 못 읽음: {type(_e).__name__} {_e}', file=sys.stderr)
    ASK = None

# Seoks Daily 글마다 석스님의 답(12/31 17:02 "각 글별로"): POST /api/radar/daily/say, 같은 쿠키
try:
    _sp6 = _ilu.spec_from_file_location('daily_say', os.path.join(HUB, 'core', 'daily', 'say.py'))
    SAY = _ilu.module_from_spec(_sp6)
    _sp6.loader.exec_module(SAY)
except Exception as _e:  # 없으면 답 칸만 503, 신문은 그대로 열린다
    print(f'[qa_api] Daily 답 모듈 못 읽음: {type(_e).__name__} {_e}', file=sys.stderr)
    SAY = None

# 소재함 소재를 회사 화면에(1/2 06:17 "소재가 저기로 가는 길"): GET /api/radar/soje, 같은 쿠키
try:
    _sp7 = _ilu.spec_from_file_location('soje_apps', os.path.join(HUB, 'core', 'daily', 'soje_apps.py'))
    SOJE = _ilu.module_from_spec(_sp7)
    _sp7.loader.exec_module(SOJE)
except Exception as _e:  # 없으면 그 칸만 안 나오고 나머지는 그대로
    print(f'[qa_api] 소재 모듈 못 읽음: {type(_e).__name__} {_e}', file=sys.stderr)
    SOJE = None
# Seoks Daily와 Weekly의 지난 호(1/2 06:50 석스님): GET /api/radar/daily/past, /api/radar/daily/past/<날짜>. 공개한 호만
try:
    _sp7 = _ilu.spec_from_file_location('daily_past', os.path.join(HUB, 'core', 'daily', 'past.py'))
    PAST = _ilu.module_from_spec(_sp7)
    _sp7.loader.exec_module(PAST)
except Exception as _e:  # 없으면 지난 호만 503
    print(f'[qa_api] Daily 지난 호 모듈 못 읽음: {type(_e).__name__} {_e}', file=sys.stderr)
    PAST = None

# AI 작업실 명령 받기(12/18 06:27 석스님 "거기 글로 치면 바로 연락이 닿아야지") — /api/workroom/*, 같은 잠금 쿠키
try:
    _sp5 = _ilu.spec_from_file_location('workroom_order', os.path.join(HUB, 'core', 'workroom', 'order_api.py'))
    WORKROOM = _ilu.module_from_spec(_sp5)
    _sp5.loader.exec_module(WORKROOM)
except Exception as _e:  # 없으면 /api/workroom만 503
    print(f'[qa_api] 작업실 명령 모듈 못 읽음: {type(_e).__name__} {_e}', file=sys.stderr)
    WORKROOM = None

# 구독 창구(12/30 07:09 석스님 "비번 걸려 있는 곳은 내 구독으로") — 잠금 뒤 질문은 석스님 컴퓨터의 CLI가 먼저, 안 되면 API. core/desk/README.md
try:
    _sp6 = _ilu.spec_from_file_location('seoks_desk', os.path.join(HUB, 'core', 'desk', 'desk.py'))
    DESKMOD = _ilu.module_from_spec(_sp6)
    _sp6.loader.exec_module(DESKMOD)
except Exception as _e:  # 없으면 예전처럼 API만
    print(f'[qa_api] 구독 창구 모듈 못 읽음: {type(_e).__name__} {_e}', file=sys.stderr)
    DESKMOD = None
DESK = None              # serve()가 만든다
ONLY_JSON = '\n\n다른 말과 코드 울타리 없이 위에서 말한 JSON 객체 하나만 답한다. answer 도구는 없다.'


def desk_text(system, user, timeout, images=None):
    """구독으로 답을 받으면 (글, 모델), 아무도 못 하면 None. 잠금 뒤 길에서만 부른다. 질문과 답은 찍지 않음."""
    if DESK is None:
        return None
    end, order = time.time() + timeout, DESK.order()
    if images:
        order = [a for a in ('claude', 'astra') if a in order]
    for a in order[:2]:
        left = end - time.time()
        if left < 20:
            break
        try:
            t, m = DESK.ask(a, system, user, timeout=left, images=images)
            return t, m['model']
        except DESKMOD.DeskError as e:
            print(f'[desk] {e}', file=sys.stderr)
    return None


KST = dt.timezone(dt.timedelta(hours=9))
KEY_RE = re.compile(r'^[A-Z][A-Z0-9.\-]{0,9}-FY20\d\dQ[1-4]$')
API = os.environ.get('ANTHROPIC_BASE_URL', 'https://api.anthropic.com').rstrip('/')

SYSTEM = """너는 미국 상장사 실적 발표 콜의 문답 하나를 한국 개인 투자자에게 풀어 주는 분석가다. 입력은 문답 덩어리 JSON(질문 turns kind=q, 답 kind=a, loc=발언 위치)이다.
지킬 것:
- 원문 문장을 한 문장씩 옮겨 번역하지 않는다(통번역 금지). 내용을 이해해 한국어로 다시 정리한 요지 풀이를 쓴다. 숫자·기간·조건·단서·전제·비교 대상·누가 무엇을 말했는지는 하나도 빠뜨리지 않는다.
- 문체: 3인칭 한다체. '우리·저희·당사' 같은 1인칭과 '~습니다·~입니다'를 쓰지 않는다. 사람은 처음에 '성(직함)'으로 한 번 밝히고 그 뒤는 성만.
- 원문의 문장 순서·표현을 따라가지 않는다. 결론(무엇을 답했나) → 근거(①②…) → 숫자·조건·단서 → 확답을 피하거나 말을 아낀 부분 순으로 다시 짠다.
- 숫자는 원문 값 그대로 한국어 단위로($390 billion → 3,900억 달러, 200 basis points → 200bp). 원문에 없는 숫자를 만들거나 계산하지 않는다.
- quote: 답(kind a) 발언에서 가장 핵심인 원문 구절을 한 글자도 바꾸지 않고 그대로, 5~14단어(15단어 미만). quote_loc은 그 발언의 loc.
- 매수·매도 권유·투자 의견·원문에 없는 추측은 쓰지 않는다.
답은 JSON 하나만(설명·코드 울타리 없이):
{"topic":"한국어 2~4자 주제","asker":"질문자 이름","firm_ko":"소속 한국어 표기","q_short":"질문 한 줄 25자 안팎",
 "q_ko":"질문 요지 1~2문장(예: '무어(모건스탠리)는 …를 물었다.')","a_by":"답한 사람(여럿이면 '이름1·이름2')","a_role":"직함 한국어",
 "a_ko":"답 요지 풀이 3~6문장(예: '크레스(임시 CEO·CFO)는 …의 근거로 ①… ②…를 들었다. …는 검토 중이라며 확답을 피했다.')",
 "quote":"원문 그대로 15단어 미만","quote_loc":"qa#3.2"}"""


ACK_LOCK = threading.Lock()


def now():
    return dt.datetime.now(KST)


def model_name():
    try:
        r = json.load(open(os.path.join(HUB, 'core', 'models', 'roles.json'), encoding='utf-8'))
        return r['tiers']['work']['model']
    except Exception:
        return 'claude-sonnet-5-6'


def jfrom(t):
    t = re.sub(r'```(?:json)?', '', t or '').strip()
    try:
        return json.loads(t)
    except Exception:
        i = t.find('{')
        if i < 0:
            return None
        try:
            return json.JSONDecoder().raw_decode(t[i:])[0]
        except Exception:
            return None


class Store:
    def __init__(self, ledger, state, cap, push):
        self.L, self.state, self.cap, self.push = os.path.realpath(ledger), state, cap, push
        os.makedirs(state, exist_ok=True)
        self.lock = threading.Lock()
        self.busy = {}
        self.dirty = []
        self.git_lock = threading.Lock()

    # 하루 사용량(KST 날짜)
    def _count_path(self):
        return os.path.join(self.state, f'radar_qa_count_{now():%Y-%m-%d}.json')

    def used(self):
        try:
            return json.load(open(self._count_path())).get('n', 0)
        except Exception:
            return 0

    def give_back(self):
        with self.lock:
            n = self.used()
            if n > 0:
                json.dump({'n': n - 1, 'at': now().isoformat(timespec='seconds')}, open(self._count_path(), 'w'))

    def take(self):
        with self.lock:
            n = self.used()
            if n >= self.cap:
                return False
            json.dump({'n': n + 1, 'at': now().isoformat(timespec='seconds')}, open(self._count_path(), 'w'))
            return True

    def cache_path(self, key, n):
        return os.path.join(self.L, 'radar', 'qa_cache', key, f'{n}.json')

    def pre(self, key):
        """미리 만든 요지(radar/calls_ko/<키>.json — 시총 20위+8개사, 3인칭 검사 통과분). 없으면 None."""
        p = os.path.join(self.L, 'radar', 'calls_ko', key + '.json')
        if not os.path.exists(p):
            return None
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception:
            return None
        return d

    def call(self, key):
        p = os.path.join(self.L, 'radar', 'calls_in', key + '.json')
        return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None

    def save(self, key, n, doc):
        p = self.cache_path(key, n)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + '.tmp'
        json.dump(doc, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        os.replace(tmp, p)
        if self.push:
            with self.lock:
                self.dirty.append(os.path.relpath(p, self.L))

    def flush(self):
        """모인 저장분을 장부에 커밋·푸시(묶어서). 실패해도 다음 번에 다시."""
        with self.lock:
            paths, self.dirty = self.dirty, []
        if not paths:
            return
        with self.git_lock:
            g = lambda *a: subprocess.run(['git', *a], cwd=self.L, capture_output=True, text=True, timeout=120)
            g('add', *paths)
            if g('diff', '--cached', '--quiet').returncode == 0:
                return
            g('commit', '-qm', f'레이더 문답 풀이 저장 {len(paths)}건 {now():%m/%d %H:%M}(서버 qa_api)')
            for _ in range(3):
                g('pull', '--rebase', '--autostash', '-q', 'origin', 'main')
                if g('push', '-q', 'origin', 'HEAD:main').returncode == 0:
                    return
                time.sleep(3)
            with self.lock:
                self.dirty = paths + self.dirty


KEY_FILE = None


def api_key():
    if KEY_FILE and os.path.exists(KEY_FILE):
        return open(KEY_FILE).read().strip()
    return os.environ.get('ANTHROPIC_API_KEY', '').strip()


class NoKey(RuntimeError):
    pass


def server_keys():
    """[(이름, 값)] — A(ANTHROPIC_API_KEY) 먼저, 그다음 B(ANTHROPIC_API_KEY_B). 키 파일(옛 설치)이 있으면 그것이 A.
    서비스는 install.sh가 secrets.env에서 이 두 줄만 뽑은 keys.env를 EnvironmentFile로 읽는다. 값은 어디에도 찍지 않음."""
    out, seen = [], set()
    a = api_key()
    b = os.environ.get('ANTHROPIC_API_KEY_B', '').strip()
    for n, v in (('A', a), ('B', b)):
        if v and v not in seen:
            out.append((n, v))
            seen.add(v)
    return out


def _switch_key(code, body):
    """다음 키로 넘길 오류인가 — 401·403(키 거절)·429(한도)·잔액 부족(402, 400 credit/billing)·달 사용 한도(400 usage limits — 12/23 이것이 빠져 앱 물어보기가 모두 막힘)."""
    b = (body or '').lower()
    return code in (401, 402, 403, 429) or (code == 400 and ('credit' in b or 'billing' in b or 'usage limit' in b))


def post_messages(body, timeout=300):
    """(응답 dict, 쓴 키 이름). A가 401·403·429·잔액 부족이면 B로. 둘 다 안 되면 마지막 HTTPError(msg_body 붙임)."""
    keys = server_keys()
    if not keys:
        raise NoKey('ANTHROPIC_API_KEY 없음')
    last = None
    for i, (kname, kval) in enumerate(keys):
        req = urllib.request.Request(API + '/v1/messages', data=json.dumps(body).encode(),
                                     headers={'content-type': 'application/json', 'x-api-key': kval, 'anthropic-version': '2023-06-01'})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode()), kname
        except urllib.error.HTTPError as e:
            e.msg_body = e.read().decode('utf-8', 'replace')[:600]
            last = e
            if i < len(keys) - 1 and _switch_key(e.code, e.msg_body):
                print(f'  공용 키 {kname} 오류 {e.code} — 다음 키로', file=sys.stderr, flush=True)
                continue
            raise
    raise last


# 누구나 여는 앱의 서버 길(POST /api/ai/claude) — 앱마다 하루 상한, 주소(IP)마다 하루 상한(KST). 12/17 B 일감 공용키 옮기기.
OPEN_APPS = {'stock': 200, 'chart': 100, 'dangol': 100, 'bioinfo': 100}
OPEN_IP_CAP = 30
# 바이오인포는 수업에서 씀 — 학교는 한 반이 주소(IP) 하나라 30회면 한 시간에 막힘. 주소 몫은 앱 하루 몫과 같게, 다른 앱 몫과 따로 셈(12/23)
OPEN_IP_CAPS = {'bioinfo': 100}


class OpenMeter:
    """<state>/ai_open.json {date, app:{이름:n}, ip:{주소:n}} — 서비스 사용자만 읽음. 질문·답 내용은 두지 않음."""
    def __init__(self, state):
        self.p = os.path.join(state, 'ai_open.json') if state else None
        self.lock = threading.Lock()

    def take(self, app, ip):
        """넘었으면 까닭 글, 아니면 '' (하나 셈)."""
        with self.lock:
            today = f'{now():%Y-%m-%d}'
            d = {}
            try:
                d = json.load(open(self.p, encoding='utf-8')) if self.p else {}
            except Exception:
                d = {}
            if d.get('date') != today:
                d = {'date': today, 'app': {}, 'ip': {}}
            cap = OPEN_IP_CAPS.get(app, OPEN_IP_CAP)
            ipk = f'{app}|{ip}' if app in OPEN_IP_CAPS else ip
            na, ni = d['app'].get(app, 0), d['ip'].get(ipk, 0)
            if na >= OPEN_APPS.get(app, 0):
                return f'오늘 이 앱 공용 몫({OPEN_APPS.get(app, 0)}회)을 다 씀 — 내일 다시'
            if ni >= cap:
                return f'오늘 이 기기 몫({cap}회)을 다 씀 — 내일 다시'
            d['app'][app] = na + 1
            d['ip'][ipk] = ni + 1
            if self.p:
                try:
                    tmp = self.p + '.tmp'
                    with open(tmp, 'w', encoding='utf-8') as f:
                        json.dump(d, f)
                    os.replace(tmp, self.p)
                except OSError:
                    pass
            return ''


def claude(block, model, timeout=90, ukey=None, system=None, max_tokens=4500):
    system = system or SYSTEM
    user = '[문답 덩어리 JSON]\n' + json.dumps(block, ensure_ascii=False)
    if not ukey and not KEY_FILE:   # 구독 먼저. 답이 JSON이 아니면 API로
        t0 = time.time()
        got = desk_text(system + ONLY_JSON, user, min(timeout, 70))
        if got:
            try:
                return jfrom(got[0]), {'input_tokens': 0, 'output_tokens': 0, 'model': got[1]}
            except ValueError:
                pass
        timeout = max(20, timeout - int(time.time() - t0))
    if not ukey and not KEY_FILE:   # 서버 키 — 공용 통로(O-hq-API이관 12/8: 키 나눔·장부·경보)
        if CA is None or not CA._keys():
            raise RuntimeError('ANTHROPIC_API_KEY 없음')
        m = CA.Meter('radar', 'qa', bucket='ask')
        txt = CA.call(m, 'qa', model, [system], [user], max_tokens=max_tokens, tries=1, timeout=timeout)  # 실시간 — 예전처럼 한 번(모양이 틀리면 explain이 한 번 더)
        c = m.calls[-1]
        return jfrom(txt), {'input_tokens': c['in'] + c['cache_write'] + c['cache_read'], 'output_tokens': c['out']}
    key = ukey or api_key()   # 보는 사람 자기 키(또는 시험용 키 파일) — 서버 몫·장부와 무관, 예전 그대로
    if not key:
        raise RuntimeError('ANTHROPIC_API_KEY 없음')
    body = {'model': model, 'max_tokens': max_tokens, 'system': system,
            'messages': [{'role': 'user', 'content': user}]}
    req = urllib.request.Request(API + '/v1/messages', data=json.dumps(body).encode(),
                                 headers={'content-type': 'application/json', 'x-api-key': key, 'anthropic-version': '2023-06-01'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        res = json.loads(r.read().decode())
    txt = ''.join(c.get('text', '') for c in res.get('content', []) if c.get('type') == 'text')
    return jfrom(txt), res.get('usage') or {}


def explain(store, key, n, model=None, ukey=None):
    """(상태 코드, 응답 dict)."""
    if not KEY_RE.match(key or '') or not (1 <= n <= 80):
        return 400, {'ok': False, 'error': '콜 id나 문답 번호가 틀림'}
    pre = store.pre(key)
    if pre and pre.get('qa_style_ok') and pre.get('pre_qa'):
        it = next((x for x in pre.get('qa') or [] if x.get('n') == n), None)
        if it:
            item = {k: it.get(k) for k in ('n', 'topic', 'asker', 'q_short', 'q_ko', 'a_by', 'a_role', 'a_ko', 'quote')}
            item['firm'], item['loc'] = it.get('firm_ko') or it.get('firm'), f'qa#{n}'
            return 200, {'ok': True, 'cached': True, 'pre': True, 'model': pre.get('model'), 'item': item}
    cp = store.cache_path(key, n)
    if os.path.exists(cp):
        d = json.load(open(cp, encoding='utf-8'))
        return 200, {'ok': True, 'cached': True, 'model': d.get('model'), 'item': d['item']}
    c = store.call(key)
    if not c:
        return 404, {'ok': False, 'error': '그 콜 없음'}
    b = next((x for x in c.get('qa', []) if x.get('n') == n), None)
    if not b:
        return 404, {'ok': False, 'error': '그 문답 없음'}
    with store.lock:  # 같은 문답 동시 호출 막기
        ev = store.busy.get((key, n))
        mine = ev is None
        if mine:
            ev = store.busy[(key, n)] = threading.Event()
    if not mine:
        ev.wait(120)
        if os.path.exists(cp):
            d = json.load(open(cp, encoding='utf-8'))
            return 200, {'ok': True, 'cached': True, 'model': d.get('model'), 'item': d['item']}
        return 503, {'ok': False, 'error': '다른 요청이 만드는 중 — 잠시 뒤 다시'}
    try:
        if not ukey and not store.take():   # 내 키로 부르면 서버 하루 한도에서 빼지 않음
            return 429, {'ok': False, 'error': f'오늘 한도 {store.cap}회를 다 씀'}
        model = model or model_name()
        block = {'ticker': c.get('ticker'), 'fq': c.get('fq'), 'call_date': c.get('call_date'), 'n': n, 'asker': b['asker'], 'firm': b['firm'],
                 'turns': [{'loc': f"{b['loc']}.{i}", 'kind': t['kind'], 'speaker': t['speaker'], 'role': t.get('role') or '', 'text': t['text']}
                           for i, t in enumerate(b['turns'])]}
        t0 = time.time()
        try:
            out, usage = claude(block, model, ukey=ukey)
            if not isinstance(out, dict) or not out.get('a_ko'):  # 잘리거나 모양이 틀리면 한 번 더(12/8 시험 KO n=2)
                out, usage = claude(block, model, ukey=ukey)
            model = usage.get('model') or model
        except urllib.error.HTTPError as e:
            if not ukey: store.give_back()
            return 502, {'ok': False, 'error': f'모델 호출 실패 HTTP {e.code}'}
        except Exception as e:
            if not ukey: store.give_back()
            return 502, {'ok': False, 'error': f'모델 호출 실패 {type(e).__name__}'}
        if not isinstance(out, dict) or not out.get('a_ko'):
            return 502, {'ok': False, 'error': '모델 답 모양이 틀림'}
        tb, alln = turn_index(c)
        locs = [f"{b['loc']}.{i}" for i, t in enumerate(b['turns']) if t['kind'] == 'a']
        qc = quote_check(out.get('quote', ''), out.get('quote_loc', ''), tb, alln, locs)
        src = ' '.join(t['text'] for t in b['turns'])
        extra, cover = num_check((out.get('a_ko') or '') + ' ' + (out.get('q_ko') or ''), src)
        item = {'n': n, 'topic': out.get('topic'), 'asker': out.get('asker') or b['asker'], 'firm': out.get('firm_ko') or b['firm'],
                'q_short': out.get('q_short'), 'q_ko': out.get('q_ko'), 'a_by': out.get('a_by'), 'a_role': out.get('a_role'),
                'a_ko': out.get('a_ko'), 'quote': out.get('quote') if (qc['match'] and qc['len_ok']) else None, 'loc': f'qa#{n}'}
        doc = {'key': key, 'n': n, 'model': model, 'made_at': now().isoformat(timespec='seconds'), 'sec': round(time.time() - t0, 1),
               'usage': {k: usage.get(k) for k in ('input_tokens', 'output_tokens')}, 'src': c.get('src'),
               'check': {'quote': qc, 'num_extra': extra, 'num_cover': list(cover)}, 'item': item}
        store.save(key, n, doc)
        return 200, {'ok': True, 'cached': False, 'model': model, 'sec': doc['sec'], 'item': item}
    finally:
        with store.lock:
            store.busy.pop((key, n), None)
        ev.set()


# ───────────── 질의응답 보기(석스님 12/10 11:30 결정 1 — 자유 질문 없음) ─────────────
# 화면 「어닝콜 질의응답 보기」: 질문을 누르면(잠금 풀린 기기만) 그 문답의 원문(질문·답 발언)을 보여 주고,
# '번역 보기'를 누를 때만 이 서버 키 금고 길로 한국어 번역 — 한 번 만든 번역은 qa_cache/<id>/<n>.tr.json에 두고 다시 안 부름.
TR_SYSTEM = """너는 미국 상장사 실적 발표 콜의 질의응답 한 덩어리를 한국어로 옮기는 번역가다. 입력은 JSON(turns: loc·kind(q 질문/a 답)·speaker·role·text)이다.
지킬 것:
- 발언마다 빠짐없이 옮긴다. 요약·생략·덧붙임을 하지 않는다. 숫자·단위·기간·조건·단서는 원문 그대로($390 billion → 3,900억 달러, 200 basis points → 200bp).
- 자연스러운 한국어 문어체(합니다체가 아닌 '~다'체). 회사·제품·사람 이름은 처음 한 번 원어를 괄호로.
- 원문에 없는 해석·평가·매수·매도 권유를 쓰지 않는다.
답은 JSON 하나만(설명·코드 울타리 없이): {"turns":[{"loc":"qa#3.0","ko":"번역"}, …]}  — 입력 turns와 같은 수·같은 순서."""


def qa_block(store, key, n):
    """(문답 덩어리, 콜) 또는 (None, 오류)."""
    if not KEY_RE.match(key or '') or not (1 <= n <= 80):
        return None, (400, {'ok': False, 'error': '콜 id나 문답 번호가 틀림'})
    c = store.call(key)
    if not c:
        return None, (404, {'ok': False, 'error': '그 콜 없음'})
    b = next((x for x in c.get('qa', []) if x.get('n') == n), None)
    turns = [t for t in (b or {}).get('turns') or [] if isinstance(t, dict) and (t.get('text') or '').strip()]
    if not b or not turns:
        return None, (404, {'ok': False, 'error': '그 문답 없음'})
    loc = b.get('loc') or f'qa#{n}'
    return {'ticker': c.get('ticker'), 'fq': c.get('fq'), 'call_date': c.get('call_date'), 'n': n, 'asker': b.get('asker'), 'firm': b.get('firm'),
            'turns': [{'loc': f"{loc}.{i}", 'kind': t.get('kind') or 'a', 'speaker': t.get('speaker') or '', 'role': t.get('role') or '', 'text': t['text']}
                      for i, t in enumerate(turns)]}, None


def qa_source(store, key, n):
    """원문(잠금 풀린 기기만 — 공개 저장소·공개판에는 두지 않음)."""
    block, err = qa_block(store, key, n)
    if err:
        return err
    tp = store.cache_path(key, n)[:-5] + '.tr.json'
    tr = None
    if os.path.exists(tp):
        try:
            tr = json.load(open(tp, encoding='utf-8')).get('turns')
        except Exception:
            tr = None
    return 200, {'ok': True, 'call': key, 'n': n, 'asker': block['asker'], 'firm': block['firm'], 'turns': block['turns'],
                 'has_tr': bool(tr), 'tr': tr}


def qa_translate(store, key, n, model=None, ukey=None):
    block, err = qa_block(store, key, n)
    if err:
        return err
    tp = store.cache_path(key, n)[:-5] + '.tr.json'
    if os.path.exists(tp):
        d = json.load(open(tp, encoding='utf-8'))
        return 200, {'ok': True, 'cached': True, 'model': d.get('model'), 'turns': d['turns']}
    bk = ('tr', key, n)
    with store.lock:
        ev = store.busy.get(bk)
        mine = ev is None
        if mine:
            ev = store.busy[bk] = threading.Event()
    if not mine:
        ev.wait(150)
        if os.path.exists(tp):
            d = json.load(open(tp, encoding='utf-8'))
            return 200, {'ok': True, 'cached': True, 'model': d.get('model'), 'turns': d['turns']}
        return 503, {'ok': False, 'error': '다른 요청이 번역하는 중 — 잠시 뒤 다시'}
    try:
        if not ukey and not store.take():
            return 429, {'ok': False, 'error': f'오늘 한도 {store.cap}회를 다 씀'}
        model = model or model_name()
        t0 = time.time()
        locs = [t['loc'] for t in block['turns']]
        ok = lambda o: (isinstance(o, dict) and isinstance(o.get('turns'), list)
                        and all(isinstance(x, dict) and isinstance(x.get('ko'), str) and x['ko'].strip() for x in o['turns'])
                        and [x.get('loc') for x in o['turns']] == locs)
        try:
            mt = min(8000, 1500 + sum(len(t['text']) for t in block['turns']))   # 영어 글자 수 ≈ 번역 토큰 상한(모델 출력 상한 8천 안)
            out, usage = claude(block, model, timeout=85, ukey=ukey, system=TR_SYSTEM, max_tokens=mt)   # Pages 함수 앞단 100초 안
            if not ok(out) and time.time() - t0 < 40:   # 모양이 틀리면 시간이 남을 때만 한 번 더
                u0 = usage
                out, usage = claude(block, model, timeout=55, ukey=ukey, system=TR_SYSTEM, max_tokens=mt)
                last = usage.get('model')
                usage = {k: (u0.get(k) or 0) + (usage.get(k) or 0) for k in ('input_tokens', 'output_tokens')} | {'model': last}
            model = usage.get('model') or model
        except urllib.error.HTTPError as e:
            if not ukey: store.give_back()
            return 502, {'ok': False, 'error': f'모델 호출 실패 HTTP {e.code}'}
        except Exception as e:
            if not ukey: store.give_back()
            return 502, {'ok': False, 'error': f'모델 호출 실패 {type(e).__name__}'}
        if not ok(out):
            return 502, {'ok': False, 'error': '번역 모양이 틀림(발언 수가 다름)'}
        src = ' '.join(t['text'] for t in block['turns'])
        extra, cover = num_check(' '.join(x['ko'] for x in out['turns']), src)
        turns = [{'loc': x['loc'], 'ko': x['ko']} for x in out['turns']]
        doc = {'key': key, 'n': n, 'kind': 'translate', 'model': model, 'made_at': now().isoformat(timespec='seconds'), 'sec': round(time.time() - t0, 1),
               'usage': {k: usage.get(k) for k in ('input_tokens', 'output_tokens')}, 'check': {'num_extra': extra, 'num_cover': list(cover)}, 'turns': turns}
        os.makedirs(os.path.dirname(tp), exist_ok=True)
        json.dump(doc, open(tp + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        os.replace(tp + '.tmp', tp)
        if store.push:
            with store.lock:
                store.dirty.append(os.path.relpath(tp, store.L))
        return 200, {'ok': True, 'cached': False, 'model': model, 'sec': doc['sec'], 'turns': turns}
    finally:
        with store.lock:
            store.busy.pop(bk, None)
        ev.set()


# ───────────── 어닝콜 전문 보기(12/15 — 잠금 풀린 기기만) ─────────────
# 화면 radar/v3/c/<T>.html 팝업: 준비 발언·문답·맺음말 전체 턴을 순서대로(원문), 한국어는 약 6,000자 조각(part)마다
# 누를 때만 번역해 qa_cache/<id>/full.<k>.tr.json에 둔다(한 번 만든 조각은 다시 안 부름 — 하루 상한도 안 씀).
FULL_PART_CHARS = 6000   # 한 조각 영어 글자 수(Pages 함수 100초 안에 번역이 끝나는 크기)
FULL_PIECE_CHARS = 3000  # 이보다 긴 발언(준비 발언은 1만~2만 자도 있음)은 문장 경계에서 나눠 이어지는 턴(cont)으로
FULL_TR_SYSTEM = """너는 미국 상장사 실적 발표 콜(준비 발언·질의응답)의 받아쓰기 원문을 한국어로 옮기는 번역가다. 입력은 JSON(turns: i·sec·speaker·role·en)이다.
지킬 것:
- 발언마다 빠짐없이 옮긴다. 요약·생략·덧붙임을 하지 않는다. 숫자·단위·기간·조건·단서는 원문 그대로($390 billion → 3,900억 달러, 200 basis points → 200bp).
- 받아쓰기(음성 인식) 오류로 보이는 낱말은 앞뒤 문맥으로 바로잡아 옮긴다. 확신이 없으면 원문 뜻대로 둔다.
- 회사·제품·사람 이름 표기는 처음부터 끝까지 하나로 통일한다(처음 한 번만 원어를 괄호로). 발언이 문장 중간에서 끊겨 이어지면 끊긴 그대로 자연스럽게 잇는다.
- 자연스러운 한국어 문어체(합니다체가 아닌 '~다'체). 원문에 없는 해석·평가·매수·매도 권유를 쓰지 않는다.
답은 JSON 하나만(설명·코드 울타리 없이): {"turns":[{"i":0,"ko":"번역"}, …]}  — 입력 turns와 같은 수·같은 순서·같은 i."""


def _pieces(text, size=FULL_PIECE_CHARS):
    """긴 발언을 문장 경계(없으면 빈칸)에서 size 안팎으로 나눔 — 원문 글자는 그대로(공백만 정리)."""
    text = text.strip()
    if len(text) <= size:
        return [text]
    sents = re.split(r'(?<=[.!?])\s+', text)
    out, cur = [], ''
    for s in sents:
        while len(s) > size:   # 마침표 없는 아주 긴 문장 — 빈칸에서 자름
            cut = s.rfind(' ', 0, size)
            cut = cut if cut > size // 2 else size
            head, s = s[:cut].strip(), s[cut:].strip()
            if cur:
                out.append(cur); cur = ''
            out.append(head)
        if cur and len(cur) + 1 + len(s) > size:
            out.append(cur); cur = s
        else:
            cur = (cur + ' ' + s).strip()
    if cur:
        out.append(cur)
    return out


def full_turns(c):
    """콜 → 전문 턴 [{i, sec, qn?, speaker, role, loc, en, cont?, closing?}] (준비 발언 → 문답 → 맺음말 순서)."""
    raw = []
    for t in c.get('prepared') or []:
        if isinstance(t, dict) and (t.get('text') or '').strip():
            raw.append(({'sec': 'prepared'}, t, t.get('loc') or 'prepared'))
    for b in c.get('qa') or []:
        if not isinstance(b, dict):
            continue
        bl = b.get('loc') or f"qa#{b.get('n')}"
        ts = [t for t in b.get('turns') or [] if isinstance(t, dict) and (t.get('text') or '').strip()]
        for j, t in enumerate(ts):   # loc는 qa_block과 같은 규칙(qa#3.0, qa#3.1 …)
            raw.append(({'sec': 'qa', 'qn': b.get('n')}, t, f'{bl}.{j}'))
    for t in c.get('closing') or []:
        if isinstance(t, dict) and (t.get('text') or '').strip():
            raw.append(({'sec': 'qa', 'closing': True}, t, t.get('loc') or 'closing'))
    out = []
    for head, t, loc in raw:
        for p, en in enumerate(_pieces(t['text'])):
            d = {'i': len(out), **head, 'speaker': t.get('speaker') or '', 'role': t.get('role') or '', 'loc': loc, 'en': en}
            if head.get('qn') is None:
                d.pop('qn', None)
            if p:
                d['cont'] = True   # 앞 턴과 같은 발언이 이어짐(긴 발언을 나눈 것)
            out.append(d)
    return out


def full_parts(turns, size=FULL_PART_CHARS):
    """턴을 순서대로 약 size자씩 조각 → [[i…], …] (한 턴은 쪼개지 않음)."""
    parts, cur, n = [], [], 0
    for t in turns:
        if cur and n + len(t['en']) > size:
            parts.append(cur); cur, n = [], 0
        cur.append(t['i']); n += len(t['en'])
    if cur:
        parts.append(cur)
    return parts


def _full_tr_path(store, key, k):
    return os.path.join(store.L, 'radar', 'qa_cache', key, f'full.{k}.tr.json')


def _full_tr_read(store, key, k, ids):
    """그 조각의 저장된 번역 {i: ko} — 원문이 바뀌어 턴 번호가 안 맞으면 None(다시 만듦)."""
    p = _full_tr_path(store, key, k)
    if not os.path.exists(p):
        return None
    try:
        d = json.load(open(p, encoding='utf-8'))
        m = {int(x['i']): x['ko'] for x in d.get('turns') or []}
    except Exception:
        return None
    return m if sorted(m) == sorted(ids) else None


def _full_load(store, key):
    if not KEY_RE.match(key or ''):
        return None, (400, {'ok': False, 'error': '콜 id가 틀림'})
    c = store.call(key)
    if not c:
        return None, (404, {'ok': False, 'error': '그 콜 없음'})
    turns = full_turns(c)
    if not turns:
        return None, (404, {'ok': False, 'error': '그 콜에 원문 발언이 없음'})
    return (c, turns, full_parts(turns)), None


def call_full(store, key):
    """전문(원문 턴 전체 + 이미 만든 한국어) — 잠금 풀린 기기만."""
    got, err = _full_load(store, key)
    if err:
        return err
    c, turns, parts = got
    cached = []
    for k, ids in enumerate(parts):
        m = _full_tr_read(store, key, k, ids)
        if m:
            cached.append(k)
            for i in ids:
                turns[i]['ko'] = m[i]
    for k, ids in enumerate(parts):
        for i in ids:
            turns[i]['part'] = k
    return 200, {'ok': True, 'call': key, 'ticker': c.get('ticker'), 'fq': c.get('fq'), 'call_date': c.get('call_date'),
                 'source_name': c.get('source_name'), 'turns': turns, 'parts': len(parts), 'tr_cached': cached}


def call_full_translate(store, key, k, model=None, ukey=None):
    got, err = _full_load(store, key)
    if err:
        return err
    c, turns, parts = got
    if not (0 <= k < len(parts)):
        return 400, {'ok': False, 'error': f'조각 번호가 틀림(0~{len(parts) - 1})'}
    ids = parts[k]
    m = _full_tr_read(store, key, k, ids)
    if m:
        return 200, {'ok': True, 'cached': True, 'part': k, 'parts': len(parts), 'turns': [{'i': i, 'ko': m[i]} for i in ids]}
    bk = ('full', key, k)
    with store.lock:
        ev = store.busy.get(bk)
        mine = ev is None
        if mine:
            ev = store.busy[bk] = threading.Event()
    if not mine:
        ev.wait(150)
        m = _full_tr_read(store, key, k, ids)
        if m:
            return 200, {'ok': True, 'cached': True, 'part': k, 'parts': len(parts), 'turns': [{'i': i, 'ko': m[i]} for i in ids]}
        return 503, {'ok': False, 'error': '다른 요청이 번역하는 중 — 잠시 뒤 다시'}
    try:
        if not ukey and not store.take():
            return 429, {'ok': False, 'error': f'오늘 한도 {store.cap}회를 다 씀'}
        model = model or model_name()
        t0 = time.time()
        block = {'ticker': c.get('ticker'), 'fq': c.get('fq'), 'part': k, 'parts': len(parts),
                 'turns': [{'i': i, 'sec': turns[i]['sec'], 'speaker': turns[i]['speaker'], 'role': turns[i]['role'], 'en': turns[i]['en']} for i in ids]}
        ok = lambda o: (isinstance(o, dict) and isinstance(o.get('turns'), list)
                        and all(isinstance(x, dict) and isinstance(x.get('ko'), str) and x['ko'].strip() for x in o['turns'])
                        and [x.get('i') for x in o['turns']] == ids)
        try:
            mt = min(8000, 1500 + sum(len(turns[i]['en']) for i in ids))
            out, usage = claude(block, model, timeout=85, ukey=ukey, system=FULL_TR_SYSTEM, max_tokens=mt)   # Pages 함수 앞단 100초 안
            if not ok(out) and time.time() - t0 < 30:   # 모양이 틀리면 시간이 남을 때만 한 번 더
                u0 = usage
                out, usage = claude(block, model, timeout=55, ukey=ukey, system=FULL_TR_SYSTEM, max_tokens=mt)
                last = usage.get('model')
                usage = {x: (u0.get(x) or 0) + (usage.get(x) or 0) for x in ('input_tokens', 'output_tokens')} | {'model': last}
            model = usage.get('model') or model
        except urllib.error.HTTPError as e:
            if not ukey: store.give_back()
            return 502, {'ok': False, 'error': f'모델 호출 실패 HTTP {e.code}'}
        except Exception as e:
            if not ukey: store.give_back()
            return 502, {'ok': False, 'error': f'모델 호출 실패 {type(e).__name__}'}
        if not ok(out):
            return 502, {'ok': False, 'error': '번역 모양이 틀림(발언 수가 다름)'}
        src = ' '.join(turns[i]['en'] for i in ids)
        extra, cover = num_check(' '.join(x['ko'] for x in out['turns']), src)
        tr = [{'i': x['i'], 'ko': x['ko']} for x in out['turns']]
        doc = {'key': key, 'part': k, 'parts': len(parts), 'kind': 'full-translate', 'model': model, 'made_at': now().isoformat(timespec='seconds'),
               'sec': round(time.time() - t0, 1), 'usage': {x: usage.get(x) for x in ('input_tokens', 'output_tokens')},
               'check': {'num_extra': extra, 'num_cover': list(cover)}, 'turns': tr}
        tp = _full_tr_path(store, key, k)
        os.makedirs(os.path.dirname(tp), exist_ok=True)
        json.dump(doc, open(tp + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        os.replace(tp + '.tmp', tp)
        if store.push:
            with store.lock:
                store.dirty.append(os.path.relpath(tp, store.L))
        return 200, {'ok': True, 'cached': False, 'model': model, 'sec': doc['sec'], 'part': k, 'parts': len(parts), 'turns': tr}
    finally:
        with store.lock:
            store.busy.pop(bk, None)
        ev.set()


# ───────────── 문지기(석스님 12/8 08:40~46: 비밀번호로 입장 — 해시만 둠, 평문 없음) ─────────────
PW_SHA256 = None  # 12/12: 공개 저장소에 해시를 두지 않음 — 비밀번호는 비공개 장부 radar/gate.json(소금+PBKDF2)만
GATE_DIR = None   # main()이 --ledger로 채움
COOKIE = 'radar_auth'
COOKIE_DAYS = 365   # 석스님 08:49 '기기 기억하게' — 기기마다 1년
FAIL_MAX, FAIL_WIN, BLOCK_S, FAIL_ALL = 5, 600, 600, 30   # 10분 안 전체 30번 틀리면 처음 보는 기기는 10분 막음
DAY, FAIL_DAY = 86400, 200   # 한 사람은 5번째부터 다섯 번마다 두 배씩(10분 → 하루까지), 처음 보는 기기 전체는 하루 200번까지
NEW_PW_MIN = 8   # 새로 정하는 비밀번호부터. 지금 쓰는 짧은 비밀번호로도 계속 들어간다
# 앞단(Cloudflare Pages 함수)이 적어 준 주소는 Cloudflare에서 온 요청일 때만 믿는다 — https://www.cloudflare.com/ips (2027-01-01)
CF_NETS = [ipaddress.ip_network(x) for x in (
    '173.245.48.0/20 103.21.244.0/22 103.22.200.0/22 103.31.4.0/22 141.101.64.0/18 108.162.192.0/18 190.93.240.0/20 188.114.96.0/20 '
    '197.234.240.0/22 198.41.128.0/17 162.158.0.0/15 104.16.0.0/13 104.24.0.0/14 172.64.0.0/13 131.0.72.0/22 '
    '2400:cb00::/32 2606:4700::/32 2803:f800::/32 2405:b500::/32 2405:8100::/32 2a06:98c0::/29 2c0f:f248::/32').split()]


def client_ip(headers, peer):
    """누가 보냈나. Caddy는 실제로 붙은 상대를 X-Forwarded-For에 적고(바깥이 적은 값은 버림), 같은 서버 안의 요청에는 그 머리글이 없다."""
    said = (headers.get('X-Radar-Client-IP') or '').strip()
    via = (headers.get('X-Forwarded-For') or '').split(',')[-1].strip()
    try:
        a = ipaddress.ip_address(via or peer)
        inside = not via and a.is_loopback
        if said and (inside or any(a in n for n in CF_NETS)):
            b = ipaddress.ip_address(said)
            return str(ipaddress.ip_network((b, 64), strict=False)) if b.version == 6 else str(b)   # IPv6는 한 집이 /64를 통째로 씀
    except ValueError:
        pass
    return via or peer


def org_mark(L):
    import hashlib
    try:
        with open(os.path.join(L, 'org', 'index.html'), 'rb') as f:
            return hashlib.sha256(f.read()).hexdigest()[:12]
    except OSError:
        return None


class Gate:
    def __init__(self, state):
        import hashlib, hmac, secrets
        self.h, self.hmac, self.secrets = hashlib, hmac, secrets
        p, past = os.path.join(state, 'cookie_secret'), os.path.join(state, 'cookie_secret_old')
        mask = os.umask(0o077)
        try:
            if not os.path.exists(past):   # 2027-01-01 서명 값을 한 번 바꾼다. 옛 판으로 되돌려도 전에 받은 쿠키가 다시 열리지 않게. 옛 값은 쓰던 기기를 알아보는 데만
                if os.path.exists(p):
                    os.replace(p, past)
                else:
                    with open(past, 'w') as f:
                        f.write(secrets.token_hex(32))
            if not os.path.exists(p):
                with open(p, 'w') as f:
                    f.write(secrets.token_hex(32))
        finally:
            os.umask(mask)
        with open(p) as f, open(past) as o:
            self.secret, self.old = f.read().strip().encode(), o.read().strip().encode()
        self.pw_lock = threading.Lock()
        self.lock = threading.Lock()
        self.fp, self.ver = os.path.join(state, 'login_fails.json'), None
        try:   # 다시 켜져도 센 것을 잊지 않게
            with open(self.fp, encoding='utf-8') as f:
                self.fails = {str(k): [float(t) for t in v] for k, v in json.load(f).items()}
        except Exception:  # noqa: BLE001
            self.fails = {}

    def pw_ver(self):
        """지금 비밀번호의 판. 쿠키 서명에 섞어, 비밀번호를 바꾸면 모든 기기가 다시 로그인하게 한다.
        바꾸는 순간이라 못 읽으면 마지막으로 읽은 판을 쓰고, 한 번도 못 읽었으면 None(아무도 열지 않음)."""
        if not GATE_DIR:   # 자료 폴더 없이 켠 시험
            return ''
        p = os.path.join(GATE_DIR or '', 'radar', 'gate.json')
        try:
            st = os.stat(p)
            at = (p, st.st_mtime_ns, st.st_ino, st.st_size)
            if not self.ver or self.ver[0] != at:
                with open(p, encoding='utf-8') as f:
                    g = json.load(f)
                self.ver = (at, self.h.sha256(f"{g['salt']}.{g['hash']}".encode()).hexdigest()[:16])
        except Exception:  # noqa: BLE001
            pass
        return self.ver[1] if self.ver else None

    def _sig(self, exp, ver, key=None):
        return self.hmac.new(key or self.secret, (f'{exp}.{ver}' if ver else exp).encode(), self.h.sha256).hexdigest()

    def check_pw(self, pw):
        """넣은 그대로, 아니면 앞뒤 빈칸을 떼고 전각 글자를 바꿔 한 번 더(12/24 — 아이패드 입력에서 빈칸이 붙는 일)."""
        import unicodedata
        pw = pw if isinstance(pw, str) else ''
        clean = unicodedata.normalize('NFKC', pw).strip()
        return self._check(pw) or (bool(clean) and clean != pw and self._check(clean))

    def _check(self, pw):
        # 12/10 석스님 비밀번호 바꿈 — 비공개 장부 radar/gate.json(소금+PBKDF2 해시, 평문 없음)이 있으면 그것, 없으면 옛 해시.
        # 서버 radar-sync가 장부 → 자료 폴더(<ledger>)로 복사. 매번 읽으니 파일만 바뀌면 다시 켤 필요 없음.
        g = None
        try:
            g = json.load(open(os.path.join(GATE_DIR or '', 'radar', 'gate.json'), encoding='utf-8')) if GATE_DIR else None
        except Exception:
            g = None
        if g and g.get('algo') == 'pbkdf2_sha256' and g.get('salt') and g.get('hash'):
            d = self.h.pbkdf2_hmac('sha256', (pw or '').encode('utf-8'), bytes.fromhex(g['salt']), int(g.get('iter') or 200000)).hex()
            return self.hmac.compare_digest(d, g['hash'])
        return bool(PW_SHA256) and self.hmac.compare_digest(self.h.sha256((pw or '').encode('utf-8')).hexdigest(), PW_SHA256)

    def setup_ok(self, k):
        """비밀번호를 잊었을 때의 1회용 링크 — gate.json setup {sha256, until}. 새 비밀번호를 정하면 set_pw가 지운다."""
        try:
            s = json.load(open(os.path.join(GATE_DIR, 'radar', 'gate.json'), encoding='utf-8')).get('setup') or {}
            return (isinstance(k, str) and len(k) >= 40 and dt.datetime.fromisoformat(s['until']) > now()
                    and self.hmac.compare_digest(self.h.sha256(k.encode()).hexdigest(), s['sha256']))
        except Exception:  # noqa: BLE001
            return False

    def has_setup(self):
        try:
            return bool(json.load(open(os.path.join(GATE_DIR, 'radar', 'gate.json'), encoding='utf-8')).get('setup'))
        except Exception:  # noqa: BLE001
            return False

    def set_pw(self, pw):
        """새 비밀번호의 소금+해시만 자료 폴더 radar/gate.json에(평문 없음). 서버 작업 radar-sync가 비공개 장부로 옮겨 보관한다."""
        salt = self.secrets.token_bytes(16)
        d = {'algo': 'pbkdf2_sha256', 'iter': 310000, 'salt': salt.hex(),
             'hash': self.h.pbkdf2_hmac('sha256', pw.encode('utf-8'), salt, 310000).hex(),
             'set': now().isoformat(timespec='seconds'), 'by': 'window', 'note': '금융 앱 비밀번호 창에서 바꿈 — 평문은 어디에도 없음'}
        p = os.path.join(GATE_DIR, 'radar', 'gate.json')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        fd = os.open(p + '.new', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o640)
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False)
        os.chmod(p + '.new', 0o640)
        os.replace(p + '.new', p)

    def make(self, ver):
        """ver는 비밀번호를 확인하기 전에 읽은 판. 그사이 비밀번호가 바뀌었으면 이 쿠키는 열리지 않는다."""
        exp = str(int(time.time()) + COOKIE_DAYS * 86400 - self.secrets.randbelow(86400))   # 하루 안에서 흩어 기기마다 다른 값
        v = f'{exp}.{self._sig(exp, ver)}'
        return f'{v}.{self._sig(exp, "known")}'   # 뒤쪽은 '전에 들어온 적 있는 기기' 표시일 뿐, 이것만으로는 열리지 않는다

    def valid(self, cookie_header):
        """맞는 쿠키 값(exp.sig)을 돌려줌, 없으면 None — 같은 이름 쿠키가 길(Path)마다 여럿 와도 하나만 맞으면 됨."""
        ver = self.pw_ver()
        if ver is None:
            return None
        for part in (cookie_header or '').split(';'):
            k, _, v = part.strip().partition('=')
            if k == COOKIE and '.' in v:
                exp, sig = v.split('.')[:2]
                if exp.isdigit() and int(exp) > time.time() and self.hmac.compare_digest(sig.encode(), self._sig(exp, ver).encode()):
                    return v
        return None

    def known(self, cookie_header):
        """전에 비밀번호로 들어왔던 기기면 그 기기만의 셈 칸 이름, 아니면 ''. 남이나 같은 집 사람이 틀려 막혀도 이 기기는 따로 센다."""
        for part in (cookie_header or '').split(';'):
            k, _, v = part.strip().partition('=')
            x = v.split('.')
            if k == COOKIE and len(x) in (2, 3) and x[0].isdigit() and int(x[0]) > time.time():
                if self.hmac.compare_digest(x[-1].encode(), (self._sig(x[0], 'known') if len(x) == 3 else self._sig(x[0], '', self.old)).encode()):
                    return 'dev:' + self.h.sha256(x[-1].encode()).hexdigest()[:16]
        return ''

    def ok(self, cookie_header):
        return self.valid(cookie_header) is not None

    def enter(self, ip):
        """비밀번호를 보기 전에 부른다. 막혀 있으면 남은 초, 아니면 먼저 한 번 틀린 것으로 적고 0(동시에 몰려와도 셈을 피하지 못하게). 맞으면 passed()가 지운다."""
        with self.lock:
            left = self._left(ip)
            if not left:
                self.fails.setdefault(ip, []).append(time.time())
                self._keep()
            return left

    def blocked(self, ip):
        """막혀 있으면 남은 초, 아니면 0. ip는 주소이거나 known()이 준 기기 칸."""
        with self.lock:
            return self._left(ip)

    def _left(self, ip):
        t = time.time()
        self.fails = {k: y for k, v in self.fails.items() if (y := [x for x in v if t - x < DAY])}
        xs = self.fails.get(ip, [])
        left = xs[-1] + min(DAY, BLOCK_S * 2 ** (len(xs) // FAIL_MAX - 1)) - t if len(xs) >= FAIL_MAX else 0
        if not ip.startswith('dev:'):   # 주소를 바꿔 가며 두드리는 경우
            allf = sorted(x for v in self.fails.values() for x in v)
            for n, win in ((FAIL_ALL, FAIL_WIN), (FAIL_DAY, DAY)):
                if len(allf) >= n:
                    left = max(left, allf[-n] + win - t)
        return max(0, left)

    def passed(self, ip):
        """맞게 넣었으면 그 사람의 틀린 횟수는 지운다."""
        with self.lock:
            if self.fails.pop(ip, None):
                self._keep()

    def _keep(self):
        try:
            with open(self.fp + '.new', 'w', encoding='utf-8') as f:
                json.dump(self.fails, f)
            os.replace(self.fp + '.new', self.fp)
        except OSError:
            pass


def wait_msg(sec):
    m = max(1, int(-(-sec // 60)))
    return f'여러 번 틀려서 막혔어요. {m}분 뒤에 다시 해 주세요' if m < 60 else f'여러 번 틀려서 막혔어요. {-(-m // 60)}시간 뒤에 다시 해 주세요'


AUTH_URL = os.environ.get('SEOKS_AUTH_URL', 'http://127.0.0.1:8840/check')


def research_opens(pw, ip):
    """글로벌 리서치 문(seoks-auth)에 새 비밀번호를 실제로 넣어 본다 → 'ok' | 'wrong' | 'unknown'."""
    import base64
    req = urllib.request.Request(AUTH_URL, headers={'Host': 'research.seoks.app', 'X-Forwarded-Uri': '/', 'X-Forwarded-For': ip or '127.0.0.1',
                                                    'Authorization': 'SeoksLogin ' + base64.b64encode(pw.encode('utf-8')).decode()})
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            j = json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:   # 로그인 성공도 401 + {"ok": true}로 옴(forward_auth)
        try:
            j = json.loads(e.read() or b'{}')
        except ValueError:
            j = {}
    except Exception:  # noqa: BLE001
        j = {}
    return 'ok' if j.get('ok') else 'wrong' if j.get('wrong') else 'unknown'


def cookie_hdr(v):
    """쿠키를 /api 전체에 — 같은 잠금으로 /api/radar와 /api/wealth(12/9)를 함께 연다. 남은 날짜 그대로(늘리지 않음)."""
    left = max(0, int(v.split('.', 1)[0]) - int(time.time()))
    return f'{COOKIE}={v}; Path=/api; Max-Age={left}; HttpOnly; Secure; SameSite=Lax'





# ───────────── 설정 금고(12/9 20:46 석스님 "어디서든 옵션에 api키 넣으면 되게 … 비번만 맞추면 볼 수 있게") ─────────────
UKEY_RE = re.compile(r'^sk-ant-[A-Za-z0-9_\-]{20,}$')


def allowed_models():
    try:
        return {t.get('model') for t in json.load(open(os.path.join(HUB, 'core', 'models', 'roles.json'), encoding='utf-8'))['tiers'].values()}
    except Exception:
        return set()


def check_key(key):
    """키가 Anthropic에서 받아들여지는지(토큰 안 드는 모델 목록 요청). True/False, 확인 못 하면 None. 키 값은 출력하지 않음."""
    req = urllib.request.Request(API + '/v1/models?limit=1', headers={'x-api-key': key, 'anthropic-version': '2023-06-01'})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status == 200
    except urllib.error.HTTPError as e:
        return False if e.code in (401, 403) else None
    except Exception:
        return None


class Vault:
    """<state>/radar_opt.json — {key, model}. state 폴더는 서비스 사용자만(2700), 파일은 0600."""
    def __init__(self, state):
        self.p = os.path.join(state, 'radar_opt.json')
        self.lock = threading.Lock()

    def get(self):
        try:
            d = json.load(open(self.p, encoding='utf-8'))
            return d if isinstance(d, dict) else {}
        except Exception:
            return {}

    def put(self, d):
        with self.lock:
            old = os.umask(0o077)
            try:
                tmp = self.p + '.tmp'
                with open(tmp, 'w', encoding='utf-8') as f:
                    json.dump(d, f)
                os.chmod(tmp, 0o600)
                os.replace(tmp, self.p)
            finally:
                os.umask(old)

    def view(self):
        d = self.get()
        k = d.get('key') or ''
        return {'ok': True, 'key_set': bool(k), 'key_tail': k[-4:] if k else '', 'model': (CA.tier(d['model']) if CA is not None and d.get('model') else d.get('model')) or model_name()}


def ref_key(state, new=None):
    """석코노미 원문 링크 열쇠(32바이트 base64) — 12/24 석스님 "비번 하나로": 잠금이 풀린 기기만 넣고 꺼낸다. <state>/seokonomy_refkey(0600), 값은 찍지 않음."""
    p = os.path.join(state, 'seokonomy_refkey')
    if new is not None:
        if not re.fullmatch(r'[A-Za-z0-9+/]{43}=', str(new)):
            return False
        old = os.umask(0o077)
        try:
            with open(p + '.tmp', 'w') as f:
                f.write(new)
            os.replace(p + '.tmp', p)
        finally:
            os.umask(old)
        return True
    try:
        return open(p).read().strip() or None
    except OSError:
        return None


class Dangol:
    """단골집 서가(12/25 석스님 "로그인해야 열리게"). 자료는 비공개 장부 docs/dangol/에만 있고, 서버 작업 dangol-put이 <자료>/dangol/에 놓는다.
    sync(시트 연결 정보)는 로그인한 기기가 한 번 풀어 맡기면 <state>/dangol_sync.json(0600)에 두고 로그인한 기기에만 돌려준다. 값은 찍지 않음."""
    EP_RE = re.compile(r'https://script\.google\.com/macros/s/[A-Za-z0-9_-]{20,200}/exec')

    def __init__(self, data, state):
        self.dir, self.p = os.path.join(data, 'dangol'), os.path.join(state, 'dangol_sync.json')

    def _read(self, p):
        try:
            with open(p, encoding='utf-8') as f:
                t = f.read()
            return t if isinstance(json.loads(t), dict) else None
        except (OSError, ValueError):
            return None

    def get(self):
        shelf = self._read(os.path.join(self.dir, 'shelf.json'))
        if shelf is None:
            return None
        return '{"ok":true,"shelf":%s,"vault":%s,"sync":%s}' % (shelf, self._read(os.path.join(self.dir, 'vault.json')) or 'null', self._read(self.p) or 'null')

    def put_sync(self, d):
        ep, tok = (d.get('endpoint'), d.get('token')) if isinstance(d, dict) else (None, None)
        if not (isinstance(ep, str) and self.EP_RE.fullmatch(ep) and isinstance(tok, str) and re.fullmatch(r'[A-Za-z0-9_-]{16,128}', tok)):
            return False
        fd = os.open(self.p + '.new', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump({'endpoint': ep, 'token': tok}, f)
        os.replace(self.p + '.new', self.p)
        return True


# 12/30 13:12 석스님 "상황실 로그인이 잘 안되고 있음": 느린 요청이 640개 쌓여 로그인까지 답을 못 했다.
# 로그인 길은 늘 자리를 두고, 나머지는 한꺼번에 MAX_BUSY까지만 받고 넘치면 바로 503(화면이 스스로 다시 묻는다)
MAX_BUSY, MAX_ALL = 24, 80
DOOR = ('/radar/login', '/radar/me', '/radar/passwd', '/radar/health')


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64

    def __init__(self, *a):
        self.room = threading.BoundedSemaphore(MAX_ALL)
        super().__init__(*a)

    def process_request(self, request, client_address):
        if not self.room.acquire(blocking=False):
            return self.shutdown_request(request)
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.room.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.room.release()


def guarded(H):
    busy = threading.BoundedSemaphore(MAX_BUSY)

    class G(H):
        timeout = 30   # 끊긴 상대를 붙들고 있지 않게(소켓 읽고 쓰기에만)

        def _in(self, go):
            if self.path.split('?')[0].rstrip('/').endswith(DOOR):
                return go()
            if not busy.acquire(blocking=False):
                return self._send(503, {'ok': False, 'retry': True, 'error': '서버가 바빠 잠시 뒤 다시 시도'}, {'Retry-After': '10'})
            try:
                return go()
            finally:
                busy.release()

        def do_GET(self):
            return self._in(super().do_GET)

        def do_POST(self):
            return self._in(super().do_POST)
    return G


def few_arenas():
    """스레드마다 메모리 창고를 따로 두지 않게(glibc). 작은 서비스 한도 안에서 덜 부풀게 한다."""
    try:
        import ctypes
        ctypes.CDLL(None).mallopt(-8, 2)
    except Exception:  # noqa: BLE001
        pass


def serve(store, port, allow_origin, gate=None, vault=None):
    vault = vault or Vault(store.state)
    open_meter = OpenMeter(store.state)
    dangol = Dangol(store.L, store.state)
    asker = None
    global DESK
    DESK = DESKMOD.Desk(store.state) if DESKMOD is not None and gate is not None else None
    if ASK is not None and BOOK is not None:
        def ask_key():   # 서버 금고 키 먼저, 없으면 설정 금고(석스님이 넣은 키) — 값은 어디에도 찍지 않음
            k = api_key()
            if not k:
                v = vault.get().get('key') or ''
                k = v if UKEY_RE.match(v) else ''
            return k
        asker = ASK.Asker(store.L, BOOK, ask_key, desk=DESK)

        def again():     # 다시 켜지며 끊긴 질문과 막혔던 질문을 스스로 이음
            pause = 20      # 새 코드로 막 켜졌으면 바로 한 번
            while True:
                time.sleep(pause)
                pause = 300
                try:
                    asker.resume(due=True)
                except Exception as e:  # noqa: BLE001
                    print(f'[ask] 이어 하기 실패 {type(e).__name__}', file=sys.stderr)
        threading.Thread(target=again, daemon=True).start()
    class H(http.server.BaseHTTPRequestHandler):
        def _ip(self):
            return client_ip(self.headers, self.client_address[0])

        def _raw(self, code, body, ctype, extra=None):
            b = body if isinstance(body, bytes) else body.encode('utf-8')
            self.send_response(code)
            self.send_header('Content-Type', ctype)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Robots-Tag', 'noindex')
            if allow_origin:
                self.send_header('Access-Control-Allow-Origin', allow_origin)
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def _send(self, code, obj, extra=None):
            self._raw(code, json.dumps(obj, ensure_ascii=False), 'application/json; charset=utf-8', extra)

        def _authed(self):
            return gate is None or gate.ok(self.headers.get('Cookie'))

        def _workroom(self, path, method):
            """/api/workroom/* — AI 작업실 명령 칸(core/workroom/order_api.py). 잠금 풀린 기기만, 자료 폴더에만 씀."""
            if method == 'GET' and path.rstrip('/').endswith('/workroom/beat-check') and WORKROOM is not None:
                return self._send(200, WORKROOM.beat_check(store.L))
            if WORKROOM is not None and getattr(WORKROOM, 'live', None) and path.rstrip('/').endswith(('/workroom/scan', '/workroom/live-check')):
                # 12/29 지금 도는 것(core/workroom/watch.py): 받기(POST scan)와 화면과 맞는지 확인(GET live-check). 일 이름은 잠금 뒤에서만
                try:
                    if method == 'GET':
                        return self._send(200, WORKROOM.live_check(store.L))
                    n = min(int(self.headers.get('Content-Length') or 0), 20000)
                    body = json.loads(self.rfile.read(n).decode('utf-8', 'replace') or '{}') or {}
                    return self._send(200, WORKROOM.scan_in(store.L, body, self._ip()))
                except WORKROOM.Busy:
                    return self._send(503, {'ok': False, 'retry': True, 'error': '서버가 바빠 잠시 뒤 다시 시도'})
                except Exception as e:  # noqa: BLE001
                    return self._send(400, {'ok': False, 'error': str(e)[:80] if isinstance(e, WORKROOM.Reject) else f'받지 못함({type(e).__name__})'})
            if method == 'POST' and path.rstrip('/').endswith('/workroom/beat') and WORKROOM is not None:
                # 잠금 없는 한 줄 보고(모든 계정·세션) — order_api.beat가 이름표·글자 수·키 모양·IP당 횟수를 거른다
                n = min(int(self.headers.get('Content-Length') or 0), 2000)
                try:
                    body = json.loads(self.rfile.read(n).decode('utf-8', 'replace') or '{}') or {}
                    return self._send(200, WORKROOM.beat(store.L, body, self._ip()))
                except WORKROOM.Reject as e:
                    return self._send(400, {'ok': False, 'error': str(e)})
                except Exception as e:  # noqa: BLE001
                    return self._send(400, {'ok': False, 'error': f'받지 못함({type(e).__name__})'})
            if WORKROOM is not None and hasattr(WORKROOM, 'ask') and path.split('?')[0].rstrip('/').endswith('/workroom/ask'):
                # 잠금 없이 묻기(POST)·답 확인(GET ?id=). 메모 본문은 아래 잠금 검사를 거친 /asks·/state에서 읽는다.
                try:
                    if method == 'POST':
                        n = min(int(self.headers.get('Content-Length') or 0), 4000)
                        body = json.loads(self.rfile.read(n).decode('utf-8', 'replace') or '{}') or {}
                        return self._send(200, WORKROOM.ask(store.L, body, self._ip()))
                    q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                    return self._send(200, WORKROOM.ask_get(store.L, (q.get('id') or [''])[0]))
                except WORKROOM.Reject as e:
                    return self._send(400, {'ok': False, 'error': str(e)})
                except Exception as e:  # noqa: BLE001
                    return self._send(400, {'ok': False, 'error': f'받지 못함({type(e).__name__})'})
            if gate is None or not self._authed():
                return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
            if WORKROOM is None:
                return self._send(503, {'ok': False, 'error': '작업실 명령 코드가 아직 없음'})
            raw = ''
            if method == 'POST':
                n = min(int(self.headers.get('Content-Length') or 0), 8000)
                raw = self.rfile.read(n).decode('utf-8', 'replace')
            try:
                code, obj = WORKROOM.handle(store.L, method, path, raw)
            except Exception as e:  # noqa: BLE001
                code, obj = 500, {'ok': False, 'error': f'작업실 명령 저장 실패({type(e).__name__})'}
            return self._send(code, obj)

        def _wealth_post(self):
            """POST /api/wealth/weights — 비중(종목→%)만. 금액·수량 칸이나 100 넘는 값은 거절. 받은 것은 서비스 자료 폴더에만 두고
            실행기 작업 wealth-score가 비공개 장부로 옮긴다(이 서비스는 장부에 직접 쓰지 않음)."""
            if gate is None or not self._authed():
                return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
            if WEALTH is None:
                return self._send(503, {'ok': False, 'error': '받는 코드가 아직 없음'})
            n = int(self.headers.get('Content-Length') or 0)
            if n > WEALTH.MAX_BODY:
                return self._send(413, {'ok': False, 'error': '너무 큼'})
            try:
                rec = WEALTH.check_post(self.rfile.read(n))
            except WEALTH.Reject as e:
                return self._send(400, {'ok': False, 'error': str(e)})
            got = WEALTH.put_pending(store.L, rec)
            return self._send(202, {'ok': True, 'scopes': got})

        def _push_post(self, off):
            """POST /api/wealth/push/subscribe|unsubscribe — 브라우저 PushSubscription.toJSON() 그대로. 구독은 자료 폴더 wealth/push/subs.json."""
            if gate is None or not self._authed():
                return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
            if WPUSH is None:
                return self._send(503, {'ok': False, 'error': '알림 코드가 아직 없음'})
            n = int(self.headers.get('Content-Length') or 0)
            if n > 4096:
                return self._send(413, {'ok': False, 'error': '너무 큼'})
            raw = self.rfile.read(n)
            try:
                if off:
                    ep = str((json.loads(raw.decode('utf-8') or '{}') or {}).get('endpoint') or '')
                    return self._send(200, {'ok': True, 'removed': WPUSH.del_sub(store.L, ep)})
                sub = WPUSH.check_sub(raw)
            except WPUSH.Reject as e:
                return self._send(400, {'ok': False, 'error': str(e)})
            except Exception:
                return self._send(400, {'ok': False, 'error': '보낸 모양이 틀림'})
            return self._send(200, {'ok': True, 'devices': WPUSH.add_sub(store.L, sub)})
        def _book_post(self):
            """POST /api/wealth/book — 캡처(replace)·거래(delta)·계좌 더하기. 자료 폴더 거울을 바로 고치고, 장부는 서버 작업 wealth-book이 옮긴다."""
            if gate is None or not self._authed():
                return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
            if BOOK is None:
                return self._send(503, {'ok': False, 'error': '장부 코드가 아직 없음'})
            n = int(self.headers.get('Content-Length') or 0)
            if n > BOOK.MAX_BODY:
                return self._send(413, {'ok': False, 'error': '너무 큼'})
            try:
                op = BOOK.check_post(self.rfile.read(n))
                out = BOOK.apply_post(store.L, op)
            except BOOK.Reject as e:
                return self._send(400, {'ok': False, 'error': str(e)})
            return self._send(200, out)

        def _ack_post(self):
            """POST /api/wealth/ack {id} — 앱에서 '봤음'. 걸어 둔 트리거 다시 알림(하루 한 번·3일)을 멈춘다(자료 폴더 wealth/push/ack.json)."""
            if gate is None or not self._authed():
                return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
            n = min(int(self.headers.get('Content-Length') or 0), 1000)
            try:
                rid = str((json.loads(self.rfile.read(n).decode('utf-8') or '{}') or {}).get('id') or '')
            except Exception:
                rid = ''
            if not re.match(r'^[0-9A-Za-z_.:\-]{1,96}$', rid) or WPUSH is None:
                return self._send(400, {'ok': False, 'error': 'id가 틀림'})
            p = os.path.join(store.L, 'wealth', 'push', 'ack.json')
            WPUSH.subs_path(store.L)   # 폴더(그룹 seoks-rq) 보장
            with ACK_LOCK:   # 두 기기가 함께 눌러도 한쪽이 사라지지 않게
                return self._ack_save(p, rid)

        def _ack_save(self, p, rid):
            try:
                cur = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else []
                assert isinstance(cur, list)
            except Exception:   # 못 읽었는데 새로 쓰면 지난 봤음이 모두 사라짐
                return self._send(503, {'ok': False, 'error': '지금은 적지 못했어요 — 잠시 뒤 다시 눌러 주세요'})
            # 같은 트리거를 다시 누르면 누른 때를 새로 — 다음 울림의 '봤음'과 지난 울림의 것을 가름(12/22)
            cur = ([a for a in cur if isinstance(a, dict) and a.get('id') != rid] + [{'id': rid, 'at': now().isoformat(timespec='seconds')}])[-500:]
            WPUSH.B.write(p, cur)
            return self._send(200, {'ok': True})

        def _opt_post(self):
            if gate is None or not self._authed():
                return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요 — 비밀번호를 먼저'})
            n = min(int(self.headers.get('Content-Length') or 0), 4000)
            try:
                body = json.loads(self.rfile.read(n).decode('utf-8', 'replace') or '{}')
                assert isinstance(body, dict)
            except Exception:
                return self._send(400, {'ok': False, 'error': '보낸 모양이 틀림'})
            d = vault.get()
            note = ''
            if body.get('clear_key'):
                d.pop('key', None)
            k = str(body.get('key') or '').strip()
            if k:
                if not UKEY_RE.match(k):
                    return self._send(400, {'ok': False, 'error': '키 모양이 아니에요 — sk-ant-로 시작하는 Claude API 키를 넣어 주세요'})
                ok = check_key(k)
                if ok is False:
                    return self._send(400, {'ok': False, 'error': 'Anthropic이 이 키를 받지 않아요 — 콘솔에서 키를 다시 확인해 주세요'})
                if ok is None:
                    note = '키 확인을 못 했지만 저장했어요(풀이 때 다시 확인)'
                d['key'] = k
            if 'model' in body:
                m = str(body.get('model') or '')
                if m and m not in allowed_models():
                    return self._send(400, {'ok': False, 'error': '고를 수 없는 모델'})
                if m:
                    d['model'] = m
                else:
                    d.pop('model', None)
            d['at'] = now().isoformat(timespec='seconds')
            vault.put(d)
            out = vault.view()
            if note:
                out['note'] = note
            return self._send(200, out)

        def _ask_post(self):
            if gate is None or not self._authed():
                return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
            if asker is None:
                return self._send(503, {'ok': False, 'error': '물어보기 협의체 코드가 아직 없음'})
            try:
                n = int(self.headers.get('Content-Length') or 0)
            except ValueError:
                n = -1
            if n < 0:
                return self._send(400, {'ok': False, 'error': '길이가 틀림'})
            if n > 8000:
                return self._send(413, {'ok': False, 'error': '너무 큼'})
            try:
                body = json.loads(self.rfile.read(n).decode('utf-8') or '{}')
            except (ValueError, UnicodeDecodeError):
                return self._send(400, {'ok': False, 'error': '보낸 모양이 틀림'})
            q = body.get('q', body.get('text')) if isinstance(body, dict) else None
            if not isinstance(q, str) or not isinstance(body.get('scope', 'all'), (str, type(None))):
                return self._send(400, {'ok': False, 'error': '보낸 모양이 틀림'})
            try:
                return self._send(200, asker.start(q, body.get('scope'), body.get('mode')))
            except ValueError as e:
                return self._send(400, {'ok': False, 'error': str(e) or '보낸 모양이 틀림'})

        def _claude_post(self, open_app=None):
            """POST /api/wealth/claude — 자산관리사 화면의 Claude 부르기(캡처·글 읽기, 화면 판단)를 서버 공용 키로 대신 보냄.
            석스님 12/17 20:19 "AI 키 공용 방식은 앞으로 만드는 모든 곳에 적용" — 화면에 키를 넣지 않아도 되게. 잠금 쿠키 필수.
            POST /api/ai/claude {"app": "stock|chart|dangol|bioinfo", …messages 몸통} — 누구나 여는 앱(12/17 B 일감 공용키 옮기기):
            쿠키 없이도 받되 앱마다·주소(IP)마다 하루 상한(OPEN_APPS·OPEN_IP_CAP), 모델은 work 등급·답 길이 4000까지(잠금 풀린 기기는 자산관리사와 같게).
            몸통은 Anthropic messages 모양 그대로(model은 roles.json 등급의 모델만, stream 없음). 키 값·내용은 어디에도 찍지 않음.
            키는 A(ANTHROPIC_API_KEY) → 401·403·429·잔액 부족이면 B(ANTHROPIC_API_KEY_B) — post_messages()."""
            authed = gate is not None and self._authed()
            if open_app is None and not authed:
                return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
            try:
                n = int(self.headers.get('Content-Length') or 0)
            except ValueError:
                n = -1
            if n <= 0:
                return self._send(400, {'ok': False, 'error': '길이가 틀림'})
            if n > (15_000_000 if authed else 8_000_000):
                return self._send(413, {'ok': False, 'error': '너무 큼(캡처를 줄여 주세요)'})
            try:
                body = json.loads(self.rfile.read(n).decode('utf-8') or '{}')
            except (ValueError, UnicodeDecodeError):
                return self._send(400, {'ok': False, 'error': '보낸 모양이 틀림'})
            if not isinstance(body, dict) or not isinstance(body.get('messages'), list):
                return self._send(400, {'ok': False, 'error': '보낸 모양이 틀림'})
            app = 'wealth'
            if open_app is not None:
                app = str(body.get('app') or '')
                if app not in OPEN_APPS:
                    return self._send(400, {'ok': False, 'error': '등록되지 않은 앱'})
                if not authed:
                    why = open_meter.take(app, self._ip())
                    if why:
                        return self._send(429, {'ok': False, 'error': why, 'fallback': True})
            waited = False
            if open_app is None:
                waited, done = self._claude_desk(body)
                if done:
                    return None
            out = self._tail if waited else self._send      # 기다리는 동안 이미 200을 보냈으면 몸통만
            allowed = set()
            try:
                t = json.load(open(os.path.join(HUB, 'core', 'models', 'roles.json')))['tiers']
                allowed = {v['model'] for v in t.values()}
                judge = t['judge']['model']
                work = t['work']['model']
            except Exception:
                judge, work = 'claude-opus-5-6', 'claude-sonnet-5-6'
            if authed:
                model = body.get('model') if body.get('model') in allowed else judge
            else:
                model = work   # 누구나 여는 앱은 work 등급만
            note = ''
            if CA is not None:
                try:
                    model, note = CA.plan_call(model, 'ask')   # 예산판 — top은 judge로, ask 칸 상한이면 work로
                except Exception as e:
                    return out(503, {'ok': False, 'error': f'이번 달 API 몫이 찼어요 — {str(e)[:80]}', 'fallback': True})
            keep = ('system', 'messages', 'tools', 'tool_choice', 'thinking', 'temperature') if authed else ('system', 'messages', 'temperature')
            b = {k: body[k] for k in keep if k in body}
            b['model'] = model
            b['max_tokens'] = max(256, min(int(body.get('max_tokens') or 8000), 32000 if authed else 4000))
            try:
                res, kname = post_messages(b, timeout=300)
            except NoKey:
                return out(503, {'ok': False, 'error': '서버 공용 키가 아직 없음', 'fallback': True})
            except urllib.error.HTTPError as e:
                return out(e.code if e.code in (400, 429, 500, 502, 503, 529) else 502,
                                  {'ok': False, 'error': f'Claude 오류 {e.code}', 'detail': getattr(e, 'msg_body', '')[:300], 'fallback': True})
            except Exception as e:
                return out(504, {'ok': False, 'error': f'Claude에 닿지 못함({type(e).__name__})', 'fallback': True})
            if CA is not None:
                try:
                    m = CA.Meter(app, 'screen', bucket='ask')
                    m.add(model, res.get('usage') or {}, f'{app}-screen', key=kname)
                except Exception:
                    pass
            res['_via'] = 'server'
            if note:
                res['_note'] = note
            return out(200, res)

        def _claude_desk(self, body):
            """구독으로 먼저 답한다. (이미 머리글을 보냈나, 끝났나). 앞단이 100초면 끊으므로 기다리는 동안 빈칸을 흘려 이어 둔다(JSON 앞 빈칸은 무시됨)."""
            if DESK is None or not DESK.ais():
                return False, False
            text, images = [], []
            for m in body['messages']:
                c = m.get('content') if isinstance(m, dict) else None
                for x in ([{'type': 'text', 'text': c}] if isinstance(c, str) else c or []):
                    if x.get('type') == 'text':
                        text.append(str(x.get('text') or ''))
                    elif x.get('type') == 'image' and (x.get('source') or {}).get('type') == 'base64':
                        images.append({'type': 'image', 'source': {k: x['source'].get(k) for k in ('type', 'media_type', 'data')}})
                    else:
                        return False, False       # 글과 그림만 넘긴다
            sysm = body.get('system') or ''
            if isinstance(sysm, list):
                sysm = '\n\n'.join(str(x.get('text') or '') for x in sysm if isinstance(x, dict))
            box = {}
            th = threading.Thread(target=lambda: box.update(r=desk_text(sysm + (ONLY_JSON if body.get('tools') else ''), '\n\n'.join(text), 240, images)), daemon=True)
            th.start()
            self.send_response(200)
            for k, v in (('Content-Type', 'application/json; charset=utf-8'), ('Cache-Control', 'no-store'), ('X-Robots-Tag', 'noindex'), ('Connection', 'close')):
                self.send_header(k, v)
            self.end_headers()
            self.close_connection = True
            while th.is_alive():
                th.join(10)
                self.wfile.write(b' ')
                self.wfile.flush()
            if not box.get('r'):
                return True, False
            t, model = box['r']
            self._tail(200, {'content': [{'type': 'text', 'text': t}], 'stop_reason': 'end_turn', 'model': model, '_via': 'sub'})
            return True, True

        def _tail(self, code, obj, extra=None):
            self.wfile.write(json.dumps(obj, ensure_ascii=False).encode('utf-8'))

        def _desk_post(self, path):
            """석스님 컴퓨터와 결이 부르는 길(열쇠). 모르는 열쇠는 몸통을 읽기 전에 돌려보낸다."""
            if DESK is None:
                return self._send(503, {'ok': False, 'error': '구독 창구가 아직 없음'})
            head = self.headers.get('Authorization')
            if not (DESK.who(head, 'work') or DESK.who(head, 'ask')):
                return self._send(401, {'ok': False, 'error': '등록된 열쇠가 아님'})
            try:
                n = int(self.headers.get('Content-Length') or 0)
                assert 0 < n <= 400_000
                body = json.loads(self.rfile.read(n).decode('utf-8'))
                assert isinstance(body, dict)
            except (ValueError, AssertionError):
                return self._send(400, {'ok': False, 'error': '보낸 모양이 틀림'})
            return self._send(*DESKMOD.http(DESK, path, head, body))

        def _passwd_post(self):
            """POST /api/radar/passwd {pw, cur?} — 금융 앱 비밀번호 창(/password/, 12/24 석스님). 새 값이 지금 값과 같으면 그대로 통과,
            다르면 1회용 링크 값(k) · 잠금이 풀린 기기(쿠키) · 지금 비밀번호(cur) 가운데 하나가 맞아야 바꾼다(12/24 19:58 석스님 "지금 비번 무시하고"). 틀린 시도는 로그인과 같은 몫으로 센다. 받은 값은 어디에도 찍지 않음."""
            ip = self._ip()
            try:
                b = json.loads(self.rfile.read(min(int(self.headers.get('Content-Length') or 0), 2000)).decode('utf-8')) or {}
                pw, cur = b.get('pw') or '', b.get('cur') or ''
                assert isinstance(pw, str) and isinstance(cur, str) and 4 <= len(pw) <= 100
            except Exception:  # noqa: BLE001
                return self._send(400, {'ok': False, 'error': '새 비밀번호를 확인해 주세요'})
            trusted = gate.setup_ok(b.get('k')) or self._authed()
            who = gate.known(self.headers.get('Cookie')) or ip
            left = 0 if trusted else gate.enter(who)
            if left:
                return self._send(429, {'ok': False, 'left': int(left), 'error': wait_msg(left)})
            with gate.pw_lock:   # 확인부터 바꾸기까지 한 번에 하나
                trusted = trusted and (gate.setup_ok(b.get('k')) or self._authed())   # 기다리는 사이 다른 기기가 바꿨을 수 있음
                same = gate.check_pw(pw)
                if same and gate.setup_ok(b.get('k')):   # 링크는 한 번 쓰면 끝
                    gate.set_pw(pw)
                if not same:
                    if not trusted and not gate.check_pw(cur):
                        return self._send(401, {'ok': False, 'need': 'cur', 'error': '지금 비밀번호가 달라요' if cur else '지금 비밀번호가 필요해요'})
                    if len(pw) < NEW_PW_MIN:
                        gate.passed(who)
                        return self._send(400, {'ok': False, 'need': 'long', 'error': f'새 비밀번호는 {NEW_PW_MIN}자 이상으로 정해 주세요'})
                    try:
                        gate.set_pw(pw)
                        assert gate.check_pw(pw)
                    except Exception as e:  # noqa: BLE001
                        return self._send(500, {'ok': False, 'error': f'서버에 저장하지 못했어요({type(e).__name__})'})
                ver = gate.pw_ver()
            gate.passed(who)
            return self._send(200, {'ok': True, 'already': same, 'research': research_opens(pw, ip)}, {'Set-Cookie': cookie_hdr(gate.make(ver))})

        def do_POST(self):
            u = urllib.parse.urlparse(self.path)
            if '/workroom/' in u.path:
                return self._workroom(u.path, 'POST')
            if '/wealth/desk/' in u.path:
                return self._desk_post(u.path)
            if u.path.rstrip('/').endswith('/wealth/claude'):
                return self._claude_post()
            if u.path.rstrip('/').endswith('/ai/claude'):
                return self._claude_post(open_app=True)
            if u.path.rstrip('/').endswith('/wealth/ask'):
                return self._ask_post()
            if u.path.rstrip('/').endswith('/wealth/weights'):
                return self._wealth_post()
            if u.path.rstrip('/').endswith('/wealth/push/subscribe'):
                return self._push_post(False)
            if u.path.rstrip('/').endswith('/wealth/push/unsubscribe'):
                return self._push_post(True)
            if u.path.rstrip('/').endswith('/wealth/ack'):
                return self._ack_post()
            if u.path.rstrip('/').endswith('/wealth/book'):
                return self._book_post()
            if u.path.rstrip('/').endswith('/wealth/qa'):   # 12/10 물어보기 — 질문 글 → 같은 장부 길(op qa)
                n = int(self.headers.get('Content-Length') or 0)
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                if BOOK is None:
                    return self._send(503, {'ok': False, 'error': '장부 코드가 아직 없음'})
                try:
                    body = json.loads(self.rfile.read(min(n, 8000)).decode('utf-8') or '{}')
                    out = BOOK.apply_post(store.L, BOOK.check_post(json.dumps({'op': 'qa', 'text': (body or {}).get('text')})))
                except BOOK.Reject as e:
                    return self._send(400, {'ok': False, 'error': str(e)})
                except Exception:
                    return self._send(400, {'ok': False, 'error': '보낸 모양이 틀림'})
                return self._send(200, out)
            if u.path.rstrip('/').endswith('/radar/opt'):
                return self._opt_post()
            if u.path.rstrip('/').endswith('/radar/refkey'):
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                try:
                    k = (json.loads(self.rfile.read(min(int(self.headers.get('Content-Length') or 0), 500)).decode('utf-8') or '{}') or {}).get('k')
                except Exception:  # noqa: BLE001
                    k = None
                ok = bool(k) and ref_key(store.state, k)
                return self._send(200 if ok else 400, {'ok': bool(ok)})
            if u.path.rstrip('/').endswith('/radar/daily/say'):
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                if SAY is None:
                    return self._send(503, {'ok': False, 'error': '답 받는 코드가 아직 없음'})
                try:
                    body = json.loads(self.rfile.read(min(int(self.headers.get('Content-Length') or 0), 20000)).decode('utf-8') or '{}')
                    return self._send(200, SAY.save(store.L, body if isinstance(body, dict) else {}))
                except SAY.Reject as e:
                    return self._send(400, {'ok': False, 'error': str(e)})
                except ValueError:
                    return self._send(400, {'ok': False, 'error': '보낸 모양이 틀림'})
                except OSError:
                    return self._send(503, {'ok': False, 'error': '저장하지 못함'})
            if u.path.rstrip('/').endswith('/radar/dangol/sync'):
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                try:
                    ok = dangol.put_sync(json.loads(self.rfile.read(min(int(self.headers.get('Content-Length') or 0), 1000)).decode('utf-8')))
                except (ValueError, OSError):
                    ok = False
                return self._send(200 if ok else 400, {'ok': ok})
            if gate is not None and u.path.rstrip('/').endswith('/radar/passwd'):
                return self._passwd_post()
            if gate is None or not u.path.rstrip('/').endswith('/radar/login'):
                return self._send(404, {'ok': False, 'error': '없는 길'})
            ip = self._ip()
            who = gate.known(self.headers.get('Cookie')) or ip
            left = gate.enter(who)
            if left:
                return self._send(429, {'ok': False, 'left': int(left), 'error': wait_msg(left)})
            n = min(int(self.headers.get('Content-Length') or 0), 2000)
            raw = self.rfile.read(n).decode('utf-8', 'replace')
            pw = ''
            try:
                pw = (json.loads(raw) or {}).get('pw', '')
            except Exception:
                pw = (urllib.parse.parse_qs(raw).get('pw') or [''])[0]
            ver = gate.pw_ver()
            if ver is None:
                gate.passed(who)
                return self._send(503, {'ok': False, 'retry': True, 'error': '서버가 비밀번호 확인 자료를 아직 못 읽었어요. 잠시 뒤 다시 해 주세요'})
            if gate.check_pw(pw):
                gate.passed(who)
                return self._send(200, {'ok': True, 'days': COOKIE_DAYS}, {'Set-Cookie': cookie_hdr(gate.make(ver))})
            return self._send(401, {'ok': False, 'error': '비밀번호가 달라요'})

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(u.query)
            path = u.path.rstrip('/')
            if path.endswith('/workroom/beat') and WORKROOM is not None:
                # 셸 없는 채팅(웹 가져오기만 되는 곳)도 주소 한 번으로 보고 — ?who=ca&phase=start&project=..&text=..
                try:
                    body = {k: v[0] for k, v in q.items() if v}
                    return self._send(200, WORKROOM.beat(store.L, body, self._ip()))
                except WORKROOM.Reject as e:
                    return self._send(400, {'ok': False, 'error': str(e)})
            if '/workroom/' in path + '/':
                return self._workroom(path, 'GET')
            if path.endswith('/radar/qa/health') or path.endswith('/radar/health'):
                return self._send(200, {'ok': True, 'today': f'{now():%Y-%m-%d}', 'used': store.used(), 'cap': store.cap, 'model': model_name(), 'passwd': 2, 'link': bool(gate and gate.has_setup()), 'dangol': dangol.get() is not None,   # passwd: 비밀번호 창 길이 켜진 판인지 밖에서 알게
                                        'org': org_mark(store.L),   # 놓인 조직도의 지문(내용 아님) — 장부의 판과 같은지 밖에서 알게(12/30)
                                        'keys': [n for n, _ in server_keys()]})   # 이름(A·B)만 — 예비 키를 못 읽는 설치를 밖에서 알게(12/23)
            if path.endswith('/radar/me'):
                # 12/8까지 받은 쿠키는 Path=/api/radar — 여기 오면 같은 값을 /api 전체로 다시 심어 /api/wealth에도 닿게(새 토큰 아님)
                v = gate.valid(self.headers.get('Cookie')) if gate else None
                return self._send(200, {'ok': True, 'unlocked': self._authed()}, {'Set-Cookie': cookie_hdr(v)} if v else None)
            if path.endswith('/radar/refkey'):
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                k = ref_key(store.state)
                return self._send(200 if k else 404, {'ok': True, 'k': k} if k else {'ok': False, 'error': '원문 열쇠가 아직 없음'})
            if path.endswith('/radar/map'):   # 금융 앱 노선도(/map/). 자료는 서버 작업 finance-map이 놓는다(core/map/build.py --copy)
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                try:
                    with open(os.path.join(store.L, 'finance-map', 'out.json'), encoding='utf-8') as f:
                        out = json.load(f)
                except (OSError, ValueError):
                    return self._send(503, {'ok': False, 'error': '노선도 자료가 아직 없음'})
                try:   # 고장 감시 상태. 없으면 화면이 '받지 못함'으로 보인다
                    with open(os.path.join(store.L, 'finance-map', 'health.json'), encoding='utf-8') as f:
                        health = json.load(f)
                except (OSError, ValueError):
                    health = None
                if 'only=health' in (u.query or ''):   # 열어 둔 화면이 1분마다 부른다
                    return self._send(200, {'ok': True, 'built': out.get('built'), 'health': health})
                return self._send(200, {'ok': True, 'map': out, 'health': health})
            if path.endswith('/radar/org'):   # 조직도(/org/). 본문은 비공개 장부 org/index.html, 서버 작업 org-put이 놓는다
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                try:
                    with open(os.path.join(store.L, 'org', 'index.html'), 'rb') as f:
                        return self._raw(200, f.read(), 'text/html; charset=utf-8')
                except OSError:
                    return self._send(503, {'ok': False, 'error': '조직도가 아직 없음'})
            lm = re.search(r'/radar/lab(?:/(\d{1,3}))?$', path)
            if lm:   # 일요일 잡지(/lab/). 1/2 석스님 "가판대에도 올릴 디자인도 만들고". 잡지는 비공개 장부 lab/, 서버 작업 lab-put이 놓는다. 여는 때(open)가 안 된 호는 내지 않는다
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                try:
                    with open(os.path.join(store.L, 'lab', 'issues.json'), encoding='utf-8') as f:
                        every = sorted(json.load(f)['issues'], key=lambda x: -x['no'])
                    live, wait = [], []
                    for x in every:   # 여는 때를 못 읽는 호는 그 호만 빼고, 다른 호는 그대로 낸다
                        try:
                            (live if dt.datetime.fromisoformat(x['open']) <= now() else wait).append(x)
                        except (KeyError, ValueError, TypeError):
                            print('잡지 여는 때를 못 읽음:', x.get('no'), flush=True)
                    if not live and wait and not lm[1]:
                        return self._send(200, {'ok': True, 'soon': min(x['open'] for x in wait)})
                    it = next((x for x in live if not lm[1] or x['no'] == int(lm[1])), None)
                    if it is None:
                        return self._send(404, {'ok': False, 'error': '그 호가 없음'})
                    top = json.dumps({'ok': True, 'no': it['no'], 'issues': live}, ensure_ascii=False)
                    with open(os.path.join(store.L, 'lab', f"{it['no']}.json"), 'rb') as f:   # 이미 JSON 글 한 줄로 묶여 있다(core/magazine/bundle.py). 큰 글을 여기서 다시 묶지 않는다
                        return self._raw(200, top[:-1].encode() + b',"html":' + f.read() + b'}', 'application/json; charset=utf-8')
                except (OSError, ValueError, KeyError, IndexError, TypeError):
                    return self._send(503, {'ok': False, 'error': '잡지를 읽지 못함'})
            if path.endswith('/radar/visit'):   # 방문(/visit/). 본문은 서버 작업 visit-count가 놓는다. 배포 함수가 JSON만 넘겨서 글로 싸서 준다
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                try:
                    with open(os.path.join(store.L, 'visit', 'index.html'), encoding='utf-8') as f:
                        return self._send(200, {'ok': True, 'html': f.read()})
                except OSError:
                    return self._send(503, {'ok': False, 'error': '방문 화면이 아직 없음'})
            pm = re.search(r'/radar/daily/past(?:/(\d{4}-\d\d-\d\d))?$', path)
            if pm:   # 읽기는 지금 호와 같이 잠금 없음
                if PAST is None:
                    return self._send(503, {'ok': False, 'error': '지난 호 코드가 아직 없음'})
                try:
                    if not pm[1]:
                        return self._send(200, {'ok': True, 'issues': PAST.previous(os.path.join(store.L, 'daily'))})
                    ed = PAST.previous(os.path.join(store.L, 'daily'), pm[1])
                    return self._send(200, {'ok': True, 'daily': ed}) if ed else self._send(404, {'ok': False, 'error': '그 날짜의 호가 없음'})
                except (OSError, ValueError, AttributeError):
                    return self._send(503, {'ok': False, 'error': '지난 호를 읽지 못함'})
            if path.endswith('/radar/daily'):   # Seoks Daily(/daily/). 판은 비공개 장부 daily/latest.json, 서버 작업 daily-put이 놓는다. 읽기는 잠금 없음(1/1 07:16 석스님 "공개해"), 글마다의 답은 잠금이 풀린 기기에만
                mine = gate is not None and self._authed()
                try:
                    with open(os.path.join(store.L, 'daily', 'latest.json'), encoding='utf-8') as f:
                        ed = json.load(f)
                    try:
                        said = SAY.read(store.L, ed.get('date')) if mine and SAY is not None else None
                    except Exception:  # noqa: BLE001  답을 못 읽어도 신문은 연다
                        said = None
                    if not mine:   # 화면에 쓰지 않는 셈 자료는 내보내지 않는다
                        for c in (ed.get('ind') or {}).get('cards') or []:
                            c.pop('stat', None)
                    return self._send(200, {'ok': True, 'daily': ed, 'say': said})
                except FileNotFoundError:   # 첫 호를 내기 전
                    return self._send(200, {'ok': True, 'soon': True})
                except (OSError, ValueError):
                    return self._send(503, {'ok': False, 'error': '오늘 판을 읽지 못함'})
            if path.endswith('/radar/screen'):   # 조건으로 고르기(/tech/screen.html). 1/1 17:01 석스님 "어느정도 완성될때까지는 나만 보게". 표와 묶음은 서버 작업 tech-screen이 자료 폴더에 놓는다. 공개 저장소에는 두지 않는다
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                try:
                    with open(os.path.join(store.L, 'tech', 'screen.json'), 'rb') as f, open(os.path.join(store.L, 'tech', 'screen_sets.json'), 'rb') as g:
                        return self._raw(200, b'{"ok":true,"d":' + f.read() + b',"s":' + g.read() + b'}', 'application/json; charset=utf-8')
                except OSError:
                    pass
                return self._send(503, {'ok': False, 'error': '고르기 표가 아직 없음'})
            if path.endswith('/radar/soje'):   # 모은 소재 가운데 이 앱, 이 회사의 것(?app=radar|top100|tech&t=NVDA). 비공개라(core/data/POOL.md) 연 기기에만. 서버 작업 soje-digest가 놓는다
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                try:
                    return self._send(200, {'ok': True, 'items': SOJE.get(os.path.join(store.L, 'daily', 'soje.json'), (q.get('app') or [''])[0], (q.get('t') or [''])[0])})
                except FileNotFoundError:   # 아직 한 번도 놓이지 않음
                    return self._send(200, {'ok': True, 'items': []})
                except (OSError, ValueError, KeyError, AttributeError):
                    return self._send(503, {'ok': False, 'error': '소재를 읽지 못함'})
            if path.endswith('/radar/plan'):   # 「지금 사?」(/tech/)의 회사별 계획. 잠금 없음(12/31 22:56 석스님), 내보낼 칸은 plan_pub.py가 고른다. ?t=가 없으면 목록
                try:
                    return self._raw(200, plan_pub.get(os.path.join(store.L, 'tech'), (urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get('t') or [''])[0]), 'application/json; charset=utf-8')
                except (OSError, ValueError):
                    return self._send(503, {'ok': False, 'error': '계획을 읽지 못함'})
            if path.endswith('/radar/dangol'):
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                out = dangol.get()
                return self._raw(200, out, 'application/json; charset=utf-8') if out else self._send(503, {'ok': False, 'error': '서가 자료가 아직 없음'})
            if path.endswith('/radar/opt'):
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요 — 비밀번호를 먼저'})
                return self._send(200, vault.view())
            if path.endswith('/wealth/desk/state'):     # 지금 어느 길로 답하나(화면의 한 줄)
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                return self._send(200, {'ok': True, **(DESK.state() if DESK else {'online': False, 'where': [], 'ais': []}), 'server': asker.server_ai() if asker else ''})
            if path.endswith('/wealth/push/key'):   # 웹 푸시 공개 키(VAPID public — 비밀 아님, push.py가 서버에서 만듦)
                k = WPUSH.public_key(store.L) if WPUSH else None
                return self._send(200 if k else 503, {'ok': bool(k), 'key': k} if k else {'ok': False, 'error': '알림 키가 아직 없음'})
            m_ask = re.search(r'/wealth/ask/([0-9a-f-]{20,24})$', path)
            if m_ask:
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                if asker is None:
                    return self._send(503, {'ok': False, 'error': '물어보기 협의체 코드가 아직 없음'})
                st = asker.get(m_ask.group(1))
                return self._send(200 if st else 404, st or {'ok': False, 'error': '그 질문 없음'})
            if path.endswith('/wealth/qa'):
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                if BOOK is None:
                    return self._send(503, {'ok': False, 'error': '장부 코드가 아직 없음'})
                qa = BOOK.read_book(store.L).get('qa') or []
                if asker is not None:   # 협의체가 생각 중인 질문엔 위원 진행·걸린 초를 얹음
                    for x in qa:
                        if x.get('status') == '생각 중':
                            pg, sec = asker.progress_of(x.get('id'))
                            if pg is not None:
                                x['progress'], x['sec'] = pg, sec
                return self._send(200, {'ok': True, 'qa': qa})
            if path.endswith('/wealth/pick'):
                # 12/11 석스님 "포트를 읽는데 너무 오래걸리는데": 브리프 Port 탭은 장부 전체(약 600KB — 판단 이력이 대부분) 대신
                # 모아보기 최신 판단·성적·ETF 속만(약 1/5). 같은 잠금 쿠키.
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                if BOOK is None:
                    return self._send(503, {'ok': False, 'error': '장부 코드가 아직 없음'})
                b = BOOK.read_book(store.L)
                pf = b.get('perf') or {}
                return self._send(200, {'ok': True, 'j': ((b.get('judgments') or {}).get('all') or {}).get('latest'),
                                        'perf': {'score': {'month': (pf.get('score') or {}).get('month')}, 'model': pf.get('model')},
                                        'etf_look': b.get('etf_look'), 'synced_at': b.get('synced_at')})
            if path.endswith('/wealth/book'):
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                if BOOK is None:
                    return self._send(503, {'ok': False, 'error': '장부 코드가 아직 없음'})
                return self._send(200, {'ok': True, 'book': BOOK.read_book(store.L)})
            if path.endswith('/wealth/diary'):   # 12/22 매매 일기 — 쓰기는 POST /wealth/book {op:'diary'}
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                if BOOK is None:
                    return self._send(503, {'ok': False, 'error': '장부 코드가 아직 없음'})
                return self._send(200, {'ok': True, 'diary': BOOK._diary().view(store.L)})
            if path.endswith('/wealth/feed'):
                if gate is None or not self._authed():
                    return self._send(401, {'ok': False, 'error': '이 기기는 아직 잠금이 안 풀렸어요'})
                f = WEALTH.read_feed(store.L) if WEALTH else None
                return self._send(200 if f else 404, {'ok': bool(f), 'feed': f} if f else {'ok': False, 'error': '판단 재료가 아직 없음'})
            if path.endswith('/radar/prepared'):   # 준비 발언 요지는 공개(12/8 석스님 15:19 "어닝콜의 요지는 다 보여줘")
                call = (q.get('call') or [''])[0]
                if not KEY_RE.match(call):
                    return self._send(400, {'ok': False, 'error': '콜 id가 틀림'})
                pre = store.pre(call)
                return self._send(200 if pre else 404, {'ok': bool(pre), 'items': (pre or {}).get('prepared') or []})
            if path.endswith('/radar/call/full') or path.endswith('/radar/call/tr'):   # 12/15 어닝콜 전문 보기 — 원문·번역(잠금 풀린 기기만)
                if not self._authed():
                    return self._send(401, {'ok': False, 'error': '비밀번호로 먼저 들어가야 함'})
                call = (q.get('call') or [''])[0]
                if path.endswith('/full'):
                    code, obj = call_full(store, call)
                    return self._send(code, obj)
                try:
                    k = int((q.get('part') or ['-1'])[0])
                except ValueError:
                    k = -1
                saved = vault.get() if vault else {}
                want = saved.get('model') or ''
                want = CA.tier(want) if want and CA is not None else want   # 옛 모델 id → 그 등급의 지금 모델(roles.json replaced)
                code, obj = call_full_translate(store, call, k, model=want if want in allowed_models() else None, ukey=None)   # 서버 공용 통로만(12/12와 같음)
                return self._send(code, obj)
            if path.endswith('/radar/qa/src') or path.endswith('/radar/qa/tr'):   # 12/10 질의응답 보기 — 원문·번역(잠금 풀린 기기만)
                if not self._authed():
                    return self._send(401, {'ok': False, 'error': '비밀번호로 먼저 들어가야 함'})
                call = (q.get('call') or [''])[0]
                try:
                    n = int((q.get('n') or ['0'])[0])
                except ValueError:
                    n = 0
                if path.endswith('/src'):
                    code, obj = qa_source(store, call, n)
                    return self._send(code, obj)
                saved = vault.get() if vault else {}
                want = saved.get('model') or ''
                want = CA.tier(want) if want and CA is not None else want   # 옛 모델 id → 그 등급의 지금 모델(roles.json replaced)
                ukey = None  # 12/12 07:52 석스님 "api 키를 기기 별로 넣지 말고 너가 가지고 있는 클로드 a,b api 키 이용" — 서버 공용 통로(A·B 키 나눔)만
                code, obj = qa_translate(store, call, n, model=want if want in allowed_models() else None, ukey=ukey)
                return self._send(code, obj)
            if path.endswith('/radar/qa'):
                if not self._authed():
                    return self._send(401, {'ok': False, 'error': '비밀번호로 먼저 들어가야 함'})
                call = (q.get('call') or [''])[0]
                if path.endswith('/radar/prepared'):
                    if not KEY_RE.match(call):
                        return self._send(400, {'ok': False, 'error': '콜 id가 틀림'})
                    pre = store.pre(call)
                    return self._send(200 if pre else 404, {'ok': bool(pre), 'items': (pre or {}).get('prepared') or []})
                try:
                    n = int((q.get('n') or ['0'])[0])
                except ValueError:
                    n = 0
                # 화면 설정의 모델(등급표 안의 것만)·석스님이 넣은 키(이 요청에만 씀, 저장·기록 안 함) — 12/8 15:19 "api를 옵션에서 넣을 수 있게 … 모델도 선택하게"
                # 12/9부터 화면은 키·모델을 보내지 않고 설정 금고(Vault)의 것을 씀 — 어느 기기든 같은 키(머리글이 오면 그것 먼저, 옛 화면 호환)
                saved = vault.get()
                want = (q.get('model') or [''])[0] or saved.get('model') or ''
                allowed = allowed_models()
                ukey = ''  # 12/12: 기기·금고 키를 쓰지 않고 서버 공용 통로(계정 A·B 키)만 — 비밀번호만 맞으면 누구나
                code, obj = explain(store, call, n, model=want if want in allowed else None, ukey=ukey or None)
                return self._send(code, obj)
            return self._send(404, {'ok': False, 'error': '없는 길'})

        def log_message(self, fmt, *args):  # 요청 기록은 짧게(키·원문·비밀번호 없음)
            sys.stderr.write(f'{now():%H:%M:%S} {fmt % args}\n')

    srv = Server(('127.0.0.1', port), guarded(H))
    if store.push:
        def loop():
            while True:
                time.sleep(60)
                store.flush()
        threading.Thread(target=loop, daemon=True).start()
    print(f'레이더 문답 API 127.0.0.1:{port} (모델 {model_name()}, 하루 {store.cap}회)', flush=True)
    try:
        srv.serve_forever()
    finally:
        store.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--port', type=int, default=8830)
    ap.add_argument('--cap', type=int, default=300)
    ap.add_argument('--state', default=os.environ.get('RADAR_QA_STATE') or os.path.join(os.path.expanduser('~'), '.radar_qa'))
    ap.add_argument('--push', action='store_true')
    ap.add_argument('--allow-origin', default='')
    ap.add_argument('--once', nargs=2, metavar=('CALL', 'N'))
    ap.add_argument('--gate', action='store_true', help='비밀번호 문지기 켬(/radar/ 화면·/api/radar/qa 모두 쿠키 필요)')
    ap.add_argument('--key-file', help='ANTHROPIC_API_KEY 값만 든 파일(서비스용 — 값은 출력 안 함)')
    a = ap.parse_args()
    global KEY_FILE
    KEY_FILE = a.key_file
    few_arenas()
    store = Store(a.ledger, a.state, a.cap, a.push)
    if a.once:
        code, obj = explain(store, a.once[0], int(a.once[1]))
        print(code, json.dumps(obj, ensure_ascii=False, indent=1))
        store.flush()
        return
    global GATE_DIR
    GATE_DIR = a.ledger
    # 코드가 바뀌면 스스로 끝내 systemd(Restart=always)가 새 코드로 다시 켜게 — 12/10(전에는 6시간 기다림)
    me = os.path.abspath(__file__)
    # 12/12: 자산관리사 물어보기(core/wealth/ask_api.py)를 고쳐도 다시 켜지게 — 둘 다 지켜봄
    mine = [me, os.path.join(os.path.dirname(me), 'plan_pub.py'),   # 1/1 「지금 사?」 내보내는 칸(빠져 있어 새 칸이 안 나갔음)
            os.path.join(os.path.dirname(os.path.dirname(me)), 'wealth', 'ask_api.py'),
            os.path.join(os.path.dirname(os.path.dirname(me)), 'desk', 'desk.py'),
            os.path.join(os.path.dirname(os.path.dirname(me)), 'daily', 'say.py'),   # 12/31 Seoks Daily 답
            os.path.join(os.path.dirname(os.path.dirname(me)), 'daily', 'soje_apps.py'),   # 1/2 회사 화면의 모은 소재
            os.path.join(os.path.dirname(os.path.dirname(me)), 'daily', 'past.py'),   # 1/2 지난 호
            *(os.path.join(os.path.dirname(os.path.dirname(me)), 'wealth', f) for f in ('book.py', 'diary.py')),   # 12/22 장부 길과 매매 일기도
            os.path.join(os.path.dirname(os.path.dirname(me)), 'workroom', 'order_api.py'),   # 12/18 AI 작업실 길도
            *(os.path.join(os.path.dirname(os.path.dirname(me)), 'workroom', f) for f in ('live.py', 'watch.py')),   # 12/29 지금 도는 것
            os.path.join(os.path.dirname(os.path.dirname(me)), 'workroom', 'track.py')]   # 12/20 지시 흐름
    try:
        m0 = [os.path.getmtime(f) if os.path.exists(f) else 0 for f in mine]
        def watch():
            while True:
                time.sleep(60)
                try:
                    if [os.path.getmtime(f) if os.path.exists(f) else 0 for f in mine] != m0:
                        print('코드 바뀜 — 다시 켬', flush=True); os._exit(0)
                except OSError:
                    pass
        threading.Thread(target=watch, daemon=True).start()
    except OSError:
        pass
    serve(store, a.port, a.allow_origin, Gate(a.state) if a.gate else None)


if __name__ == '__main__':
    main()
