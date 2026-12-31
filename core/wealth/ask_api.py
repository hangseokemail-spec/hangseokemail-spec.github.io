#!/usr/bin/env python3
"""자산관리사 물어보기: 질문하면 하나가 빨리 답하거나(one) 셋이 의논해(council) 답한다.

12/30 석스님 07:09 "비번 걸려 있는 곳은 내 구독으로", 07:10 "질문에 내가 선택하게 해줘. 단일, 협의체 뭐 이런 류의 버튼".
레이더 API(core/radar/qa_api.py, 같은 잠금 쿠키)가 이 파일을 읽어 두 길을 연다:
  POST /api/wealth/ask {q, scope, mode}  → 받자마자 {ok, id, status:'생각 중'}, 뒤에서 답함
  GET  /api/wealth/ask/<id>              → {ok, id, status('생각 중'|'답함'|'대기'), via, mode, sec, seats, answer?, note?}

흐름(서비스는 장부에 직접 쓰지 않는다. book.py와 같은 길):
  ① 질문 → 자료 폴더 거울 wealth/book.json의 qa 맨 앞 + 작업 줄 {op:'qa'}(wealth-book이 장부 wealth/qa/<id>.json으로)
  ② 재료(서버가 계산, 모델은 계산하지 않음): 그 범위 보유와 비중, 최신 판단, 질문 종목과 보유 종목의 숫자
  ③ 길 고르기: 석스님 컴퓨터가 켜져 있으면 구독(core/desk/desk.py, via 'sub'), 아니면 API(via 'api'), 그것도 안 되면 '대기'.
     '대기'는 컴퓨터가 켜지는 순간, 또는 서버의 AI가 풀리면 스스로 이어서 답한다(resume). 서비스가 다시 켜져 끊긴 질문도 같은 길로 잇는다.
  ④ 구독: one은 남은 연산이 많은 AI 하나, council은 오퍼스, 아스트라, 네온이 서로 안 보고 답한 뒤 누구 의견인지 가리고 하나로 모은다.
     한 AI가 막히면 다른 AI가 그 자리를 대신 본다. API: one은 하나, council은 둘과 합치기. 서버 AI 통로(core/ai_gate, 앱 이름 wealth)의
     아스트라가 먼저, 막혔으면 오퍼스가 답한다(12/31 석스님 "이유가 뭐야? 고쳐": 집 PC가 꺼지고 클로드 키도 한도에 막혀 멈춤).
  ⑤ 답 → 거울 qa 항목 + 작업 줄 {op:'qa_upd'} → wealth-book이 장부 qa 파일에
질문·종목·보유는 공개 허브 어디에도 쓰지 않는다(이 파일은 코드만). 표준 라이브러리만.

    python3 core/wealth/ask_api.py selftest
    python3 core/wealth/ask_api.py trial <자료 폴더> "<질문>" [scope]     # 서버 시험(임시 폴더, 출력은 숫자만)
    python3 core/wealth/ask_api.py replay <자료 폴더> <qid> [같은 qid …]  # B로 넘어간 질문을 고친 길로 한 번 답함
실패하면 GET·상태 파일·장부 qa에 err(위원별 HTTP 코드+본문 앞 300자, 모양 실패면 받은 글 앞 300자 — 키 값 없음)가 남는다.
"""
import datetime as dt
import json
import math
import os
import re
import threading
import time
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
API = os.environ.get('ANTHROPIC_BASE_URL', 'https://api.anthropic.com').rstrip('/')
try:   # 공용 통로(키 나눔·장부·예산판) — 서버 키가 있으면 이 길로(12/12 첫 실측 실패 고침)
    sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
    import claude_api as CA
except Exception:  # noqa: BLE001
    CA = None
try:   # 12/23 석스님 기본 모토(core/future/MOTTO.md) — 못 읽어도 답은 원래대로 나간다
    from motto import guide as motto_guide
except Exception:  # noqa: BLE001
    def motto_guide(app):
        return ''
KEY_RE = re.compile(r'sk-ant-[A-Za-z0-9_\-]+')

DAY_CAP = 30          # API로 답하는 것은 하루 30문까지(구독은 여기에 안 셈)
MEMBER_S = 60         # 위원 한 명 상한(초)
MEMBER_TOK = 3500     # 위원 max_tokens — 12/12 첫 실측 1500은 끊김, 2600도 넉넉히 3500으로
MERGE_TOK = 4000      # 12/12 07:41 실측에서 합치기가 2000에서 끊김(1323자) → 4000
MERGE_S = 30          # 합치기 상한(초)
SUB_S, SUB_MERGE_S = 170, 110   # 구독 CLI로 답할 때 한 사람, 합치기 상한(초)
WAIT_DAYS = 3         # 컴퓨터가 켜지기를 기다리는 날
WAIT_NOTE = '컴퓨터가 꺼졌고 서버의 AI도 막혀 있어요. 풀리는 대로 이어서 답해 드려요'
MODES = ('one', 'council')
TRIES = 5             # 못 답한 질문을 스스로 다시 해 보는 횟수(컴퓨터가 켜져 있을 때)
SRV_TRIES = 8         # 컴퓨터가 꺼진 채 서버에서만 다시 해 보는 횟수. 넘으면 컴퓨터가 켜지기를 기다림
ROUTES = 2            # 서버 길의 판. 길이 늘면 올린다: 옛 길에서 막힌 질문을 새 길로 바로 한 번 더 해 본다
ASTRA_S = 150         # 아스트라 한 번의 상한(초). 생각하는 시간이 들어 오퍼스보다 김
GATE = os.environ.get('SEOKS_AI_GATE', 'http://127.0.0.1:8860').rstrip('/')
QID_RE = re.compile(r'^\d{8}-\d{6}-[0-9a-f]{4}$')
SCOPE_RE = re.compile(r'^(all|a\d{1,4})$')
PRICE = {'claude-fable-5-2': (10.0, 50.0), 'claude-opus-5-6': (4.0, 20.0), 'claude-opus-5-5': (4.0, 20.0), 'claude-sonnet-5-6': (2.0, 10.0), 'claude-sonnet-5-5': (2.0, 10.0), 'claude-haiku-5-5': (0.1, 0.5)}
CONCL = ('산다', '일부', '기다린다', '안 산다', '판다', '유지')

# 살까·팔까·비중(판단) — 이 말이 있으면 협의체 2명. 없고 사실 말만 있으면 1명.
JUDGE_W = re.compile(r'살까|사도|사야|팔까|팔아|팔고|매수|매도|비중|늘릴|줄일|늘려|줄여|담을|담아|교체|갈아|추가|정리|빼|넣|들어가|손절|익절|어떻게 할|할까|괜찮|좋을까|어때|전망|들고|보유|유지|리밸런')
FACT_W = re.compile(r'뭐야|뭐하는|무슨 회사|언제|얼마|몇|가격|주가|배당일|배당금|실적 발표|발표일|뜻|의미|무엇|누구|어디')

SYSTEM = """너는 석스님(개인 투자자) 자산관리사의 협의체 위원이다. 입력은 [질문]과 서버가 계산해 둔 [재료 JSON]이다.
지킬 것(core/wealth/JUDGE.md):
- 그 순간 최고의 판단을 낸다. 숫자는 재료 JSON에 있는 값만 쓰고 새로 계산하거나 지어내지 않는다. 재료에 없으면 '자료 없음'이라고 쓴다. 숫자마다 무엇의 값인지 밝힌다.
- 현금 비중을 권하지 않는다. 수비 수단은 저베타 종목·ETF, 그리고 단기채 ETF 최대 20% — 꼭지라고 보는 변곡점 근처에서만, 그때는 되돌아올 조건을 같이 건다.
- 공격은 베타가 큰 쪽, 수비는 베타가 낮은 쪽(재료의 beta 숫자로 고른다). 계좌당 8종목 상한 — 새로 사면 9종목이 되면 무엇을 뺄지 말한다.
- 개별 기업 추천은 미국 시총 150위 안(재료 mcap_rank)에서만(ETF는 예외). 물어본 기업이 150위 밖이면 답은 하되 line 끝에 '추천 풀 밖'.
- 기계적 손절(−15%)·꼭지 점수만으로 강한 매도·차트만으로 결론을 내지 않는다. 이미 하락을 맞은 뒤 '그냥 버티라'로 끝내지 않고 숫자 조건의 행동을 준다.
- 한국어 한다체, 짧고 분명하게. 투자 결정은 석스님 몫이라는 말은 붙이지 않는다(화면에 따로 있다).
- 비중을 묻는 질문이면 conclusion은 늘리면 '일부'(더 삼)·줄이면 '판다'(일부 팖)·그대로면 '유지'로 고르고, 얼마나는 actions에 쓴다."""

LENS = {
    'm1': ('실적·밸류', '실적 성장·추정치 변화(30일)·밸류(선행 PER·성장 대비)·목표가 여유로 결론을 낸다.'),
    'm2': ('추세·포트 위험·반론', '추세(50·200일선·52주 고점 대비·QQQ 대비)·베타·포트 겹침(ETF 속 포함)·8종목 상한·깨지는 조건을 보고, '
                          '실적·밸류만 보는 위원이 놓칠 반론을 반드시 하나 이상 낸다.'),
}
# 구독으로 셋이 의논할 때의 자리. 하나만 부를 때는 one을 쓴다
SUB_LENS = {
    'm1': ('claude', '실적과 값', '실적 성장·추정치 변화(30일)·밸류(선행 PER·성장 대비)·목표가 여유로 결론을 낸다.'),
    'm2': ('astra', '추세와 위험', '추세(50·200일선·52주 고점 대비·QQQ 대비)·베타·포트 겹침(ETF 속 포함)·8종목 상한·깨지는 조건으로 결론을 낸다.'),
    'm3': ('neon', '반대로 보기', '가장 그럴듯한 결론을 먼저 떠올린 뒤 그것이 틀릴 까닭을 재료의 숫자로 찾는다. 그래도 남는 쪽을 결론으로 낸다.'),
}
ONE_LENS = '실적, 값, 추세, 포트 위험을 모두 보고 가장 센 반론까지 스스로 따진 뒤 결론을 낸다.'
AI_NAME = {'claude': '오퍼스', 'astra': '아스트라', 'neon': '네온'}
FACT_MERGE = '''여러 AI가 같은 사실 질문에 낸 답(JSON)을 하나로 모은다. 숫자는 [재료 JSON]과 맞는 것만 쓰고, 답끼리 다르면 재료와 맞는 쪽을 고른다. 새 숫자를 만들지 않는다.\n\n'''

MEMBER_OUT = """답은 JSON 하나만(설명·코드 울타리 없이):
{"conclusion":"산다|일부|기다린다|안 산다|판다|유지 중 하나","confidence":0~100 정수,"line":"한 줄 결론 45자 안",
 "reasons":[{"axis":"실적|밸류|추세|포트|위험","text":"숫자 포함 한 문장"}],"risks":["한 문장"],
 "actions":[{"target":"티커","cond":{"type":"price_below|price_above|from_high|ma_gap|eps_cut|manual","value":숫자,"ma":50|200,"text":"manual일 때 조건 글"},"action":"그때 할 일"}]}
reasons 3~4개, risks 1~2개, actions 1~3개(조건은 숫자로). 문장마다 60자 안.
마지막 확인: 답 전체가 { 로 시작해 } 로 끝나는 JSON 하나다(앞뒤 글·코드 블록 없음)."""

FACT_OUT = """사실을 묻는 질문이다. 판단·권유 없이 재료의 사실로만 짧게 답한다. 답은 JSON 하나만:
{"conclusion":"사실","confidence":0~100,"line":"답 한 줄 60자 안","reasons":[{"axis":"사실","text":"숫자·날짜 포함 한 문장"}]}
reasons 1~4개. 재료에 없으면 line에 '자료 없음'과 어디서 확인하면 되는지. 앞뒤 글·코드 블록 없이 { 로 시작해 } 로 끝낸다."""

MERGE_SYS = """너는 석스님 자산관리사 협의체의 의장이다. 두 위원의 의견(JSON)을 받아 최종 답 하나로 합친다.
- 둘의 결론이 같으면 근거를 합쳐 정리한다. 다르면 갈린 점을 'split'에 그대로 밝히고, 더 나은 쪽을 고른 까닭을 line이나 reasons에 쓴다.
- 위원이 쓰지 않은 숫자를 새로 만들지 않는다. 현금 권고 금지·8종목 상한·추천 풀 150위 원칙은 위원과 같다.
답은 JSON 하나만:
{"conclusion":"산다|일부|기다린다|안 산다|판다|유지","confidence":0~100,"line":"한 줄 결론 45자 안",
 "reasons":[{"axis":"…","text":"…"}],"triggers":[{"target":"티커","cond":{…위원과 같은 꼴},"action":"…"}],
 "remove":"8종목이 넘으면 뺄 것(없으면 빈 글)","split":"갈린 점(같으면 빈 글)"}
앞뒤 글·코드 블록 없이 { 로 시작해 } 로 끝낸다."""


def now():
    return dt.datetime.now(KST)


def stamp():
    return now().isoformat(timespec='seconds')


def jl(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return d


def jfrom(t):
    t = re.sub(r'```[A-Za-z]*', '', t or '').strip()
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


def judge_model():
    try:
        return jl(os.path.join(HUB, 'core', 'models', 'roles.json'))['tiers']['judge']['model']
    except Exception:
        return 'claude-opus-5-6'


def classify(q):
    """'judge'(살까/팔까·비중 — 협의체) | 'fact'(사실 — 한 명). 애매하면 judge(11절: 판단은 모두 협의체)."""
    if JUDGE_W.search(q or ''):
        return 'judge'
    return 'fact' if FACT_W.search(q or '') else 'judge'


# ───────────── 재료(코드가 계산) ─────────────
_CACHE = {}
_CACHE_LOCK = threading.Lock()
SLOTS = threading.BoundedSemaphore(2)   # 동시에 도는 질문은 둘까지(서비스 MemoryMax 80M — 두 번째 시각 GPT 3)


def _cached(path, build):
    try:
        m = os.path.getmtime(path)
    except OSError:
        return None
    with _CACHE_LOCK:   # 같은 큰 JSON을 여러 질문이 동시에 읽지 않게
        c = _CACHE.get(path)
        if c and c[0] == m:
            return c[1]
        v = build(jl(path))
        _CACHE[path] = (m, v)
        return v


def profiles(hub=HUB):
    """us_profile → {티커: 필요한 칸만} + 시총 순위(ETF 빼고). 설명 글은 버려 메모리를 아낌(서비스 MemoryMax 80M)."""
    keep = ('name', 'name_ko', 'sector', 'industry_ko', 'etf', 'mcap', 'pe', 'fpe', 'eps_yoy', 'sales_yoy', 'eps_next_y', 'pm', 'div_yield', 'earnings')

    def build(u):
        if not isinstance(u, dict):
            return {}
        cols = u.get('cols') or []
        out = {}
        for r in u.get('rows') or []:
            d = dict(zip(cols, r))
            if d.get('t'):
                out[d['t']] = {k: d.get(k) for k in keep}
        rank = sorted((t for t, d in out.items() if not d.get('etf') and isinstance(d.get('mcap'), (int, float))), key=lambda t: -out[t]['mcap'])
        for i, t in enumerate(rank, 1):
            out[t]['mcap_rank'] = i
        out['_asof'] = (u.get('rows') or [[None]])[0][-1] if u.get('rows') else None
        return out
    return _cached(os.path.join(hub, 'core', 'data', 'companies', 'us_profile.json'), build) or {}


def yf(hub=HUB):
    def build(y):
        y = y if isinstance(y, dict) else {}
        out = {'_at': str(y.get('at') or '')[:10]}
        for t, d in (y.get('data') or {}).items():
            if isinstance(d, dict):
                tr = ((d.get('eps_trend') or {}).get('+1y') or {})
                out[t] = {**(d.get('derived') or {}), 'eps_next_y': tr.get('current'), 'tgt_mean': (d.get('price_targets') or {}).get('mean')}
        return out
    return _cached(os.path.join(hub, 'core', 'data', 'yf_est.json'), build) or {}


def px(t, hub=HUB):
    """허브 stock/data/px/<키>.json → [(날짜, 종가)] (없으면 [])."""
    if not re.match(r'^[A-Za-z0-9][A-Za-z0-9.\-^=_]{0,15}$', t or ''):
        return []
    f = jl(os.path.join(hub, 'stock', 'data', 'px', f'{t}.json'))
    if not isinstance(f, dict) or not f.get('c'):
        return []
    d0 = int(f['d0'])
    d = dt.date(d0 // 10000, d0 // 100 % 100, d0 % 100)
    out = [(d, float(f['c'][0]))]
    for step, c in zip(f.get('dd') or [], f['c'][1:]):
        d = d + dt.timedelta(days=int(step))
        out.append((d, float(c)))
    return out[-400:]


KR_RE = re.compile(r'^[0-9][0-9A-Z]{5}(\.K[SQ])?$')
LAG_MAX_DAYS = 4


def is_kr(t):
    """국내 상장(6자리 코드·.KS·.KQ 꼬리)인가 — beta.py·ma_levels.py와 같은 판정."""
    t = (t or '').upper()
    return t.endswith(('.KS', '.KQ')) or bool(KR_RE.match(t))


def lag1(a, m):
    """1일 시차 맞춤(12/14 수신기 판정): 국내 종가 날짜 d마다 d보다 앞선 마지막 미국 거래일 값을 붙인다
    — 서울 장은 전날 밤 뉴욕 장을 따라가므로. [(날짜, 값)] 둘 → m을 a 날짜에 옮긴 [(날짜, 값)]."""
    ms = sorted(m)
    out, j = [], -1
    for d, _ in a:
        while j + 1 < len(ms) and ms[j + 1][0] < d:
            j += 1
        # 지수 자료가 끊긴 구간은 옛 값을 끌어 쓰지 않음(주말+연휴까지 4일 안만 — 12/14 두 번째 시각)
        if j >= 0 and (d - ms[j][0]).days <= LAG_MAX_DAYS:
            out.append((d, ms[j][1]))
    return out


def beta(a, m, n=252, lag=False):
    """일간 수익률 베타(날짜를 맞춰서, lag=True면 지수를 1일 시차로). 표본 60일 미만이면 None."""
    mm = dict(lag1(a, m) if lag else m)
    pairs = [(c, mm[d]) for d, c in a[-(n + 1):] if d in mm]
    if len(pairs) < 61:
        return None
    ra = [pairs[i][0] / pairs[i - 1][0] - 1 for i in range(1, len(pairs))]
    rm = [pairs[i][1] / pairs[i - 1][1] - 1 for i in range(1, len(pairs))]
    ma, mb = sum(ra) / len(ra), sum(rm) / len(rm)
    v = sum((x - mb) ** 2 for x in rm)
    return round(sum((x - ma) * (y - mb) for x, y in zip(ra, rm)) / v, 2) if v else None


def tech(t, qqq, hub=HUB):
    a = px(t, hub)
    if len(a) < 30:
        return None
    c = [x[1] for x in a]
    last = c[-1]
    o = {'asof': str(a[-1][0]), 'close': round(last, 2)}
    if len(c) >= 50:
        o['vs_ma50_pct'] = round((last / (sum(c[-50:]) / 50) - 1) * 100, 1)
    if len(c) >= 200:
        o['vs_ma200_pct'] = round((last / (sum(c[-200:]) / 200) - 1) * 100, 1)
        o['ma200'] = round(sum(c[-200:]) / 200, 2)
    o['from_52w_high_pct'] = round((last / max(c[-252:]) - 1) * 100, 1)
    o['high_52w'] = round(max(c[-252:]), 2)
    if len(c) > 252:
        o['ret_1y_pct'] = round((last / c[-253] - 1) * 100, 1)
    if len(c) > 63:
        o['ret_3m_pct'] = round((last / c[-64] - 1) * 100, 1)
        if len(qqq) > 63:
            o['vs_qqq_3m_pp'] = round(o['ret_3m_pct'] - (qqq[-1][1] / qqq[-64][1] - 1) * 100, 1)
    if is_kr(t):
        # 국내 상장: 1일 시차 베타가 본값(원지수 베타와 맞음), 같은 날짜 베타는 참고로만
        o['beta_qqq_1y'] = beta(a, qqq, lag=True)
        o['beta_qqq_1y_same_day'] = beta(a, qqq)
        o['beta_note'] = '국내 상장 — 전날 미국 종가와 맞춘 1일 시차 베타(같은 날짜 값은 참고)'
    else:
        o['beta_qqq_1y'] = beta(a, qqq)
    return o


def _rows_of(v):
    if isinstance(v, dict):
        for k in ('rows', 'holdings', 'positions', 'items'):
            if isinstance(v.get(k), list):
                return v[k]
        return []
    return v if isinstance(v, list) else []


def held(book, scope):
    """거울 → {계좌 id: [{t, qty, cur, name, avg}]} (scope 'all'이면 전부). 현금(CASH*) 뺌."""
    src = ((book or {}).get('holdings') or {}).get('accounts') or {}
    out = {}
    for aid, v in (src.items() if isinstance(src, dict) else []):
        if scope != 'all' and aid != scope:
            continue
        for r in _rows_of(v):
            if not isinstance(r, dict):
                continue
            t = str(r.get('ticker') or r.get('key') or '').strip()
            try:
                q = float(r.get('qty') or 0)
            except (TypeError, ValueError):
                q = 0
            if not t or t.upper().startswith('CASH') or q <= 0:
                continue
            out.setdefault(aid, []).append({'t': t, 'qty': q, 'cur': r.get('cur') or ('KRW' if t[:1].isdigit() else 'USD'),
                                            'name': r.get('name') or '', 'avg': r.get('avg')})
    return out


def weights(H, hub=HUB, cash=None):
    """보유 → ([{t, name, w(%), pl(%)}], 시세 없는 티커들)(원화 환산 — 환율은 stock/data/px/FX_USDKRW 마지막 값).
    cash={KRW: 숫자, USD: 숫자}를 주면 CASH_KRW·CASH_USD 줄로 분모에 넣는다(score.py 장부 비중 — 12/14 수신기 판정 1)."""
    fx = px('FX_USDKRW', hub)
    fx = fx[-1][1] if fx else 1400.0
    agg, unpriced = {}, []
    for cur, amt in ((cash or {}).items() if isinstance(cash, dict) else []):
        cur = str(cur).upper()
        if cur not in ('KRW', 'USD'):   # 두 통화만(다른 코드는 1:1 원화로 잘못 셈 — 두 번째 시각)
            continue
        try:
            v = float(amt or 0) * (fx if cur == 'USD' else 1)
        except (TypeError, ValueError):
            continue
        if math.isfinite(v) and v > 0:
            a = agg.setdefault(f'CASH_{cur}', {'t': f'CASH_{cur}', 'name': '현금', 'v': 0.0, 'cost': 0.0})
            a['v'] += v
    for rows in H.values():
        for r in rows:
            try:
                p = px(r['t'], hub)
                last = p[-1][1] if p else None
            except Exception:  # noqa: BLE001 — 행 하나가 깨져도 나머지는 계산
                last = None
            if last is None:   # 시세 없음 — 매입가로 채우지 않음(손익 0%처럼 보이지 않게), 비중 분모에서 빠졌다고 적음
                unpriced.append(r['t'])
                continue
            v = last * r['qty'] * (fx if r['cur'] == 'USD' else 1)
            a = agg.setdefault(r['t'], {'t': r['t'], 'name': r['name'], 'v': 0.0, 'cost': 0.0})
            a['v'] += v
            if r.get('avg'):
                a['cost'] += float(r['avg']) * r['qty'] * (fx if r['cur'] == 'USD' else 1)
    tot = sum(a['v'] for a in agg.values()) or 1
    out = []
    for a in sorted(agg.values(), key=lambda x: -x['v']):
        out.append({'t': a['t'], 'name': a['name'], 'w': round(a['v'] / tot * 100, 1),
                    'pl': round((a['v'] / a['cost'] - 1) * 100, 1) if a['cost'] else None})
    return out, sorted(set(unpriced))


def tickers_in(q, H, prof):
    """질문에 나온 종목: 영문 대문자 티커(시세·명부에 있는 것) + 보유 종목 이름 + 명부 한국어 이름. 최대 6개."""
    out = []
    for m in re.findall(r'(?<![A-Za-z])([A-Z]{1,5}(?:\.[A-Z])?)(?![A-Za-z])', q or ''):
        if m in prof or os.path.exists(os.path.join(HUB, 'stock', 'data', 'px', f'{m}.json')):
            out.append(m)
    for m in re.findall(r'\b(\d{6})\b', q or ''):
        out.append(m)
    low = (q or '').lower()
    for rows in H.values():
        for r in rows:
            n = (r.get('name') or '').strip()
            if n and len(n) >= 2 and n.lower() in low:
                out.append(r['t'])
    if len(out) < 6:
        for t, d in prof.items():
            nk = (d or {}).get('name_ko') if isinstance(d, dict) else None
            if nk and len(nk) >= 2 and nk in (q or ''):
                out.append(t)
    seen = []
    for t in out:
        if t not in seen:
            seen.append(t)
    return seen[:6]


def material(data, hub, q, scope, book=None):
    """질문 하나의 재료(JSON) — 서버 계산 숫자만."""
    book = book if isinstance(book, dict) else (jl(os.path.join(data, 'wealth', 'book.json'), {}) or {})
    scope = scope if SCOPE_RE.match(scope or '') else 'all'
    H = held(book, scope)
    prof, Y = profiles(hub), yf(hub)
    qqq = px('QQQ', hub)
    W, unpriced = weights(H, hub)
    asked = tickers_in(q, H, prof)
    names = {a.get('id'): a.get('name') for a in ((book.get('accounts') or {}).get('accounts') or []) if isinstance(a, dict)}
    look = list(dict.fromkeys(asked + [w['t'] for w in W]))[:16]
    nums = {}
    for t in look:
        p = prof.get(t) or {}
        y = Y.get(t) or {}
        d = {'held': any(w['t'] == t for w in W), 'asked': t in asked}
        if p:
            d.update({k: p.get(k) for k in ('name', 'name_ko', 'sector', 'industry_ko', 'etf', 'mcap', 'mcap_rank', 'pe', 'fpe', 'sales_yoy',
                                              'eps_yoy', 'pm', 'div_yield', 'earnings') if p.get(k) is not None})
            if p.get('mcap') is not None:
                d['mcap_note'] = '백만 달러'
            if not p.get('etf') and p.get('mcap_rank'):
                d['in_pool_150'] = p['mcap_rank'] <= 150
        if y:
            d['est'] = {k: y.get(k) for k in ('fpe', 'egt', 'rev30', 'trend30_pct', 'tgt', 'n', 'eps_next_y') if y.get(k) is not None}
        tk = tech(t, qqq, hub)
        if tk:
            d['px'] = tk
            if y.get('tgt') and tk.get('close'):
                d['tgt_upside_pct'] = round((y['tgt'] / tk['close'] - 1) * 100, 1)
        nums[t] = d
    # 포트 베타(비중 가중, 베타 있는 것만)
    bw = [(w['w'], (nums.get(w['t']) or {}).get('px', {}).get('beta_qqq_1y')) for w in W]
    bw = [(a, b) for a, b in bw if b is not None]
    port_beta = round(sum(a * b for a, b in bw) / sum(a for a, _ in bw), 2) if bw else None
    # ETF 속 겹침(질문 종목이 보유 ETF 안에 얼마나)
    etfs = ((book.get('etf_look') or {}).get('etfs') or {})
    overlap = []
    for t in asked:
        via = []
        for w in W:
            e = etfs.get(w['t'])
            for r in (e or {}).get('rows') or []:
                if str(r.get('k') or '').upper() == t.upper() and r.get('w'):
                    via.append({'etf': w['t'], 'etf_w': w['w'], 'in_etf_w': r['w'], 'through_pct': round(w['w'] * float(r['w']) / 100, 2)})
        direct = next((w['w'] for w in W if w['t'] == t), 0)
        if via or direct:
            overlap.append({'t': t, 'direct_w': direct, 'via_etf': via, 'total_w': round(direct + sum(v['through_pct'] for v in via), 2)})
    # 최신 판단 요약
    J = (book.get('judgments') or {}).get(scope if scope != 'all' else 'all') or (book.get('judgments') or {}).get('all') or {}
    j = J.get('latest') or {}
    arr = lambda x: x if isinstance(x, list) else ([x] if x else [])
    tx = lambda x: x if isinstance(x, str) else (x.get('text') or x.get('what') or x.get('why') or '') if isinstance(x, dict) else str(x)
    judg = None
    if j:
        try:     # 12/12 do_now가 글자 하나씩 쪼개진 판도 글 목록으로(judge_lint)
            import sys
            if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
                sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import judge_lint
            j = dict(j)
            judge_lint.normalize(j, scope)
        except Exception:
            pass
        judg = {'at': j.get('at') or j.get('made'), 'verdict': j.get('verdict'), 'headline': j.get('headline'),
                'do_now': [tx(x) for x in arr(j.get('do_now'))][:3],
                'stocks': [{'t': s.get('ticker') or s.get('key'), 'call': (s.get('mine') or {}).get('call') if isinstance(s.get('mine'), dict) else s.get('mine')}
                           for s in arr(j.get('stocks')) if isinstance(s, dict)][:12]}
    trig = [{'target': x.get('target'), 'cond': x.get('cond'), 'action': x.get('action'), 'state': x.get('state')}
            for x in (book.get('triggers') or []) if isinstance(x, dict) and (scope == 'all' or not x.get('account') or x.get('account') == scope)][:10]
    return {'asof': f'{now():%Y-%m-%d %H:%M} KST', 'scope': scope, 'scope_name': '모아보기(전 계좌)' if scope == 'all' else names.get(scope, scope),
            'accounts': {names.get(a, a): len(r) for a, r in H.items()}, 'max_per_account': 8,
            'holdings': W, 'holdings_unpriced': unpriced, 'weights_note': '비중은 시세 있는 보유만으로 계산(holdings_unpriced는 빠짐)',
            'port_beta_qqq_1y': port_beta, 'asked': asked, 'numbers': nums, 'etf_overlap': overlap,
            'judgment': judg, 'triggers': trig,
            'src': {'px': 'stock/data/px(종가)', 'est': f"yf_est {Y.get('_at') or ''}", 'profile': f"us_profile {prof.get('_asof') or ''}",
                    'beta': 'QQQ 대비 1년 일간'}}


# ───────────── 모델 부르기 ─────────────
class ShapeError(ValueError):
    """모델 답이 JSON 모양이 아님 — 받은 글 앞부분을 달고 다님(까닭 남기기)."""


def _shape(txt, stop=None):
    o = jfrom(txt)
    if isinstance(o, dict):
        return o
    t = (txt or '').strip()
    cut = stop == 'max_tokens' or (t and not t.endswith('}'))
    raise ShapeError(('길이 한도에서 끊김 ' if cut else 'JSON 아님 ') + f'(글 {len(t)}자) 앞: ' + t[:300])


def call(key, model, system, user, max_tokens, timeout):
    """(JSON, usage). 서버 키가 있으면 공용 통로 core/tools/claude_api(키 나눔·장부·예산판 칸 ask, 스트림),
    없으면 설정 금고 키로 바로. 둘 다 없으면 RuntimeError. 모양이 틀리면 ShapeError(받은 글 앞 300자)."""
    if CA is not None and CA._keys():
        m = CA.Meter('wealth', 'ask', bucket='ask')
        txt = CA.call(m, 'ask', model, [system], [user], max_tokens=max_tokens, tries=2, timeout=timeout, cache=False)
        c = m.calls[-1] if m.calls else {}
        u = {'input_tokens': (c.get('in') or 0) + (c.get('cache_write') or 0) + (c.get('cache_read') or 0), 'output_tokens': c.get('out') or 0,
             'model': c.get('model') or model, 'usd': c.get('usd')}
        return _shape(txt), u
    if not key:
        raise RuntimeError('키 없음(서버 키·설정 금고 둘 다 비어 있음)')
    body = {'model': model, 'max_tokens': max_tokens, 'system': system, 'messages': [{'role': 'user', 'content': user}]}
    req = urllib.request.Request(API + '/v1/messages', data=json.dumps(body).encode(),
                                 headers={'content-type': 'application/json', 'x-api-key': key, 'anthropic-version': '2023-06-01'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        res = json.loads(r.read().decode())
    txt = ''.join(c.get('text', '') for c in res.get('content', []) if c.get('type') == 'text')
    return _shape(txt, res.get('stop_reason')), res.get('usage') or {}


def astra(system, user, max_tokens, timeout):
    """서버 AI 통로의 아스트라. (JSON, usage). 키는 통로만 갖고, 통로가 저장 끔(store: false)과 한도를 맡는다."""
    c = jl(os.path.join(HUB, 'core', 'ai_gate', 'apps.json'), {}) or {}
    model = c['engines']['openai']['model']
    body = {'model': model, 'instructions': system, 'input': user, 'reasoning': {'effort': 'medium'}, 'max_output_tokens': max_tokens + 8000}
    req = urllib.request.Request(GATE + '/openai/v1/responses', data=json.dumps(body).encode(),
                                 headers={'content-type': 'application/json', 'x-seoks-app': 'wealth'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read().decode())
    txt = ''.join(p.get('text', '') for o in d.get('output') or [] if o.get('type') == 'message' for p in o.get('content') or [] if p.get('type') == 'output_text')
    u, p = d.get('usage') or {}, (c.get('prices') or {}).get(model) or {'in': 0, 'out': 0}
    i, o = u.get('input_tokens') or 0, u.get('output_tokens') or 0
    return _shape(txt, None if d.get('status') == 'completed' else 'max_tokens'), {
        'input_tokens': i, 'output_tokens': o, 'model': model, 'usd': round((i * p['in'] + o * p['out']) / 1e6, 4)}


def claude_blocked(hub=HUB):
    """열쇠 확인(core/ops/keyhealth.json)에서 클로드 서버 키가 모두 막혔다고 하면 True. 풀리는 시각이 지났거나 기록이 없으면 False."""
    k = (jl(os.path.join(hub, 'core', 'ops', 'keyhealth.json'), {}) or {}).get('keys') or {}

    def bad(r):
        if (r or {}).get('status') not in ('bad', 'blocked'):
            return False
        try:
            return not r.get('until') or dt.datetime.fromisoformat(r['until']) > now()
        except ValueError:
            return False
    names = [e for _, e in CA.KEYS] if CA is not None else ['ANTHROPIC_API_KEY']
    return bool(names) and all(bad(k.get(n)) for n in names)


def why(e):
    """오류 → 한 줄 까닭(HTTP 코드 + 응답 본문 앞 300자 / 모양 실패면 받은 글 앞 300자). 키 값은 지움."""
    if isinstance(e, urllib.error.HTTPError):
        try:
            body = e.read().decode('utf-8', 'replace')
        except Exception:  # noqa: BLE001
            body = ''
        t = f'HTTP {e.code} ' + body[:300]
    else:
        t = f'{type(e).__name__} {e}'
    return KEY_RE.sub('sk-ant-…', t)[:400]


def usd(model, usage):
    if usage.get('usd') is not None:   # 공용 통로가 셈한 값(실제 쓴 모델 기준)
        return float(usage['usd'])
    p = PRICE.get(usage.get('model') or model, (4.0, 20.0))
    i = (usage.get('input_tokens') or 0) + (usage.get('cache_creation_input_tokens') or 0) + (usage.get('cache_read_input_tokens') or 0)
    return round(i / 1e6 * p[0] + (usage.get('output_tokens') or 0) / 1e6 * p[1], 4)


def timed(fn, limit):
    """fn()을 limit초 안에. (결과, 오류) — 넘으면 (None, '시간 넘김'), 뒤에 남은 일꾼은 버림(데몬)."""
    box = {}

    def run():
        try:
            box['v'] = fn()
        except Exception as e:  # noqa: BLE001
            box['e'] = why(e)
    th = threading.Thread(target=run, daemon=True)
    th.start()
    th.join(limit)
    if th.is_alive():
        return None, '시간 넘김'
    return box.get('v'), box.get('e')


def _int(v):
    if isinstance(v, str):
        m = re.search(r'-?\d+(?:\.\d+)?', v)
        v = m.group(0) if m else None
    try:
        return max(0, min(100, int(round(float(v)))))
    except (TypeError, ValueError):
        return None


def _clean(o):
    """모델 답의 칸 모양을 맞춤(두 번째 시각 GPT 2 — 확신이 글이면 합치기에서 터지던 것)."""
    o['confidence'] = _int(o.get('confidence'))
    for k in ('reasons', 'risks', 'actions', 'triggers'):
        v = o.get(k)
        o[k] = [x for x in v if isinstance(x, (dict, str))][:8] if isinstance(v, list) else []
    o['reasons'] = [x if isinstance(x, dict) else {'axis': '', 'text': x} for x in o['reasons']]
    o['actions'] = [x for x in o['actions'] if isinstance(x, dict)]
    o['triggers'] = [x for x in o['triggers'] if isinstance(x, dict)]
    for k in ('line', 'remove', 'split'):
        if k in o and not isinstance(o[k], str):
            o[k] = str(o[k])
    return o


def norm_concl(c):
    """결론 말을 여섯 가지로(모델이 '일부 매도'·'비중 축소'처럼 써도 받음). 못 맞추면 None."""
    c = str(c or '').strip()
    if c in CONCL:
        return c
    for w, v in (('안 사', '안 산다'), ('사지 않', '안 산다'), ('매수 보류', '기다린다'), ('기다', '기다린다'), ('관망', '기다린다'), ('보류', '기다린다'),
                 ('축소', '판다'), ('줄', '판다'), ('매도', '판다'), ('판', '판다'), ('정리', '판다'), ('일부', '일부'), ('분할', '일부'), ('나눠', '일부'),
                 ('늘', '일부'), ('확대', '일부'), ('매수', '산다'), ('산다', '산다'), ('사', '산다'), ('유지', '유지'), ('보유', '유지'), ('홀드', '유지'), ('조정', '유지')):
        if w in c:
            return v
    return None


def _ok_member(o, fact=False):
    if not isinstance(o, dict):
        return False
    if not isinstance(o.get('line'), str) or not o['line'].strip():
        for k in ('answer', 'summary', 'headline', 'one_line'):
            if isinstance(o.get(k), str) and o[k].strip():
                o['line'] = o[k]
                break
    if not isinstance(o.get('line'), str) or not o['line'].strip():
        return False
    if not fact:
        c = norm_concl(o.get('conclusion'))
        if not c:
            return False
        o['conclusion'] = c
    _clean(o)
    return True


def code_merge(ms):
    """합치기가 늦거나 틀렸을 때 — 확신 높은 위원을 앞에, 둘 다 보이게."""
    ms = sorted(ms, key=lambda m: -(m['out'].get('confidence') or 0))
    a = ms[0]['out']
    same = len(ms) == 1 or all(m['out'].get('conclusion') == a.get('conclusion') for m in ms)
    cs = [m['out'].get('confidence') for m in ms if isinstance(m['out'].get('confidence'), int)]
    conf = (round(sum(cs) / len(cs)) if cs else None) if same else a.get('confidence')
    trig = []
    for m in ms:
        trig += [x for x in (m['out'].get('actions') or []) if isinstance(x, dict)]
    split = '' if same else ' / '.join(f"{m['lens']}: {m['out'].get('conclusion')}" for m in ms)
    return {'conclusion': a.get('conclusion'), 'confidence': conf, 'line': a.get('line'),
            'reasons': [r for m in ms for r in (m['out'].get('reasons') or [])][:6], 'triggers': trig[:4], 'remove': '',
            'split': split, 'merged_by': 'code'}


# ───────────── 협의체 일꾼 ─────────────
class Asker:
    def __init__(self, data, book_mod, key_fn, hub=HUB, desk=None):
        self.data, self.B, self.key_fn, self.hub, self.desk = data, book_mod, key_fn, hub, desk
        if desk is not None:
            desk.wake = self.resume
        self.dir = os.path.join(data, 'wealth', 'ask')
        self.lock = threading.Lock()
        self.live = {}   # id → 진행 상태(메모리)
        self.rest = {}   # 서버 길에서 막힌 AI → 다시 볼 시각

    # 파일
    def _p(self, qid):
        return os.path.join(self.dir, f'{qid}.json')

    def _save(self, st):
        self.B._write(self._p(st['id']), st)

    def _reserve(self):
        """하루 몫 확인과 예약을 잠금 한 번에(두 번째 시각 GPT 3). 넘었으면 False."""
        p = os.path.join(self.dir, f'_count_{now():%Y-%m-%d}.json')
        with self.lock:
            n = (jl(p, {}) or {}).get('n', 0)
            if n >= DAY_CAP:
                return False
            self.B._write(p, {'n': n + 1, 'at': stamp()})
            return True

    def _mirror(self, qid, fields, new=None):
        """거울 qa 항목 고치기(없으면 new를 맨 앞에) + 작업 줄(wealth-book이 장부로)."""
        P = self.B._paths(self.data)
        with self.B.LOCK:
            b = self.B._load(P['mirror'])
            if not isinstance(b, dict):
                b = self.B._empty_book()
            qa = list(b.get('qa') or [])
            if new is not None:
                qa = [new] + [x for x in qa if x.get('id') != qid]
                self.B._append(P['ops'], {'op': 'qa', 'id': qid, 'q': new['q'], 'at': new['at'], 'status': new['status'], 'engine': new.get('engine'),
                                          'scope': new.get('scope')})
            for x in qa:
                if x.get('id') == qid:
                    x.update(fields)
            b['qa'] = qa[:50]
            self.B._write(P['mirror'], b)
            if fields:
                self.B._append(P['ops'], {'op': 'qa_upd', 'id': qid, 'set': fields, 'at': stamp()})

    def _wait(self, qid, note=None, err=None):
        """지금은 답할 길이 없음. 질문을 그대로 두고 컴퓨터가 켜지면 resume이 잇는다."""
        note = note or ('AI들이 지금 막혀 있어요. 풀리는 대로 답해 드려요' if self.desk is not None and self.desk.ais() else WAIT_NOTE)
        with self.lock:
            st = dict(self.live.pop(qid, None) or jl(self._p(qid), {}) or {'id': qid})
            if st.get('status') == '답함':
                return
            k = 'tries' if self.desk is not None and self.desk.ais() else 'srv_tries'      # 컴퓨터가 꺼진 동안 헛돈 것은 따로 셈
            st.update({'status': '대기', 'note': note, 'wait': 'pc', 'routes': ROUTES, k: int(st.get(k) or 0) + 1})
            if err:
                st['err'] = err
            st['next'] = time.time() + 600 * 3 ** min(st[k], 4)      # 30분, 1시간 반, 4시간 반… 뒤에 다시
            if int(st.get('tries') or 0) >= TRIES:
                note = st['note'] = '여러 번 해 봤어요. 한 번 더 물어봐 주세요'
            self._save(st)
        self._mirror(qid, {'status': '대기', 'note': note})

    def resume(self, due=False):
        """컴퓨터가 막 켜졌을 때(desk.wake): 기다리던 질문과 서비스가 다시 켜지며 끊긴 질문을 오래된 것부터 잇는다. 몇 개를 이었는지 돌려줌.
        due면(5분마다, 화면이 물을 때) 끊긴 것과 다시 해 볼 때가 된 것만. 컴퓨터가 꺼져 있어도 서버 길로 다시 해 본다."""
        on = self.desk is not None and bool(self.desk.ais())
        n = 0
        with self.lock:
            names = sorted(x for x in (os.listdir(self.dir) if os.path.isdir(self.dir) else []) if QID_RE.match(x[:-5]))
        for x in names[-60:]:
            qid = x[:-5]
            with self.lock:
                st = jl(self._p(qid), {}) or {}
                old = (now() - dt.datetime.fromisoformat(st['at'])).days >= WAIT_DAYS if st.get('at') else True
                cut = st.get('status') == '생각 중' and qid not in self.live
                idle = st.get('wait') == 'pc' and st.get('status') == '대기' and (
                    int(st.get('routes') or 1) < ROUTES or (on and not due) or (time.time() >= (st.get('next') or 0) and (on or int(st.get('srv_tries') or 0) < SRV_TRIES)))
                if old or not st.get('q') or not (cut or idle) or int(st.get('tries') or 0) >= TRIES:
                    continue
                st.update({'status': '생각 중', 't0': time.time(), 'note': None, 'wait': None, 'seats': []})
                self.live[qid] = st
                self._save(st)
            self._mirror(qid, {'status': '생각 중', 'note': None})
            threading.Thread(target=self._run, args=(qid, st['q'], st.get('scope') or 'all', st.get('kind') or classify(st['q'])), daemon=True).start()
            n += 1
        return n

    # 길
    def start(self, q, scope, mode=None):
        mode = mode if mode in MODES else 'council'
        q = re.sub(r'[\x00-\x08\x0b-\x1f]', '', str(q or '')).strip()
        if not q:
            raise ValueError('질문이 비었음')
        if len(q) > 2000:
            raise ValueError('질문은 2000자 안')
        if scope in (None, ''):
            scope = 'all'
        if not isinstance(scope, str) or not SCOPE_RE.match(scope):
            raise ValueError('범위(scope)가 틀림')
        if scope != 'all':   # 없는 계좌면 거절(전체 계좌 자료가 엉뚱하게 나가지 않게 — 두 번째 시각 GPT 4)
            b = jl(os.path.join(self.data, 'wealth', 'book.json'), {}) or {}
            ids = {a.get('id') for a in ((b.get('accounts') or {}).get('accounts') or []) if isinstance(a, dict)}
            ids |= set(((b.get('holdings') or {}).get('accounts') or {}).keys())
            if scope not in ids:
                raise ValueError('없는 계좌')
        qid = f'{now():%Y%m%d-%H%M%S}-{os.urandom(2).hex()}'
        at = stamp()
        kind = classify(q)
        st = {'id': qid, 'q': q, 'at': at, 'scope': scope, 'kind': kind, 'mode': mode, 'status': '생각 중', 't0': time.time(), 'seats': []}
        with self.lock:
            self.live[qid] = st
        self._save(st)
        self._mirror(qid, {}, new={'id': qid, 'q': q, 'at': at, 'status': '생각 중', 'engine': 'api-2', 'scope': scope})
        threading.Thread(target=self._run, args=(qid, q, scope, kind), daemon=True).start()
        return {'ok': True, 'id': qid, 'status': '생각 중', 'kind': kind, 'mode': mode}

    def get(self, qid):
        if not QID_RE.match(qid or ''):
            return None
        with self.lock:
            st = self.live.get(qid)
        st = dict(st) if st else jl(self._p(qid))
        if not isinstance(st, dict):
            return None
        if st.get('status') == '생각 중' and qid not in self.live:
            threading.Thread(target=self.resume, args=(True,), daemon=True).start()   # 서비스가 다시 켜져 끊긴 질문
        if st.get('status') != '답함':   # B가 장부에 답했으면(거울로 옴) 그 답을 돌려줌
            b = jl(os.path.join(self.data, 'wealth', 'book.json'), {}) or {}
            m = next((x for x in b.get('qa') or [] if isinstance(x, dict) and x.get('id') == qid), None)
            if m and m.get('answer'):
                st = {**st, 'status': '답함', 'answer': m['answer'], 'answered_at': m.get('answered_at'), 'note': None}
            elif m and m.get('status') == '대기' and st.get('status') == '생각 중' and qid not in self.live:
                st = {**st, 'status': '대기', 'note': m.get('note') or '전략실로 넘김'}
        out = {k: st.get(k) for k in ('id', 'status', 'kind', 'mode', 'via', 'seats', 'answer', 'note', 'answered_at', 'sec', 'at', 'err')}
        if st.get('status') == '생각 중':
            out['sec'] = round(time.time() - float(st.get('t0') or time.time()), 1)
        return {'ok': True, **out}

    def progress_of(self, qid):
        with self.lock:
            st = self.live.get(qid)
            return ({k: st.get(k) for k in ('seats', 'via', 'mode', 'kind')}, round(time.time() - st['t0'], 1)) if st else (None, None)

    def _seat(self, qid, k, **kw):
        """화면에 보일 자리 하나를 고침(없으면 더함). s: wait 보는 중, done 끝, fail 못 옴, swap 다른 AI가 대신."""
        with self.lock:
            st = self.live.get(qid)
            if st:
                L = [dict(x) for x in st.get('seats') or []]
                x = next((x for x in L if x['k'] == k), None)
                if x is None:
                    L.append(x := {'k': k})
                x.update(kw)
                st['seats'] = L

    def _via(self, qid, via):
        with self.lock:
            if qid in self.live:
                self.live[qid]['via'] = via
                self.live[qid]['seats'] = []

    def _run(self, qid, q, scope, kind):
        """일꾼 진입점. 어떤 예외든 질문을 잃지 않는다. 동시에 둘까지."""
        with SLOTS:
            try:
                self._work(qid, q, scope, kind)
            except Exception as e:  # noqa: BLE001
                self._wait(qid, '답을 만들지 못했어요. 조금 뒤 스스로 다시 해 볼게요', err=why(e))

    def _work(self, qid, q, scope, kind):
        t0 = time.time()
        with self.lock:
            mode = (self.live.get(qid) or {}).get('mode') or 'council'
        mat = material(self.data, self.hub, q, scope)      # 재료 없이 모델에 묻지 않음
        user = '[질문]\n' + q + '\n\n[재료 JSON]\n' + json.dumps(mat, ensure_ascii=False, separators=(',', ':'))
        errs = {}
        if self.desk is not None and self.desk.ais():
            self._via(qid, 'sub')
            got = self._sub(qid, q, user, kind, mode, errs)
            if got:
                return self._finish(qid, t0, 'sub', mode, kind, *got, errs)
        if self._reserve():
            self._via(qid, 'api')
            got = self._api(qid, q, user, kind, mode, errs)
            if got:
                return self._finish(qid, t0, 'api', mode, kind, *got, errs)
        self._wait(qid, err=errs or None)

    @staticmethod
    def _member(kind, seat, focus):
        if kind == 'fact':
            return SYSTEM + '\n\n' + FACT_OUT
        return SYSTEM + f"\n\n너의 자리: '{seat}'. {focus} 다른 위원의 의견은 보지 않는다." + motto_guide('wealth') + '\n\n' + MEMBER_OUT

    @staticmethod
    def _card(m):
        o = m['out']
        return {'seat': m['seat'], 'model': m['who'], 'lens': m['lens'], **{k: o.get(k) for k in ('conclusion', 'confidence', 'line', 'reasons', 'risks', 'actions')}}

    # ── 구독(석스님 컴퓨터의 CLI)
    def _ask_sub(self, ai, sysm, user, limit, ok):
        """(답, 모델). 모양이 틀리면 한 번 더 부르지 않고 실패로 둔다(다른 AI가 대신)."""
        t, meta = self.desk.ask(ai, sysm, user, timeout=limit)
        o = _shape(t)
        if not ok(o):
            raise ShapeError('칸이 틀림')
        return o, meta

    def _sub(self, qid, q, user, kind, mode, errs):
        """(위원 목록, 모은 답 또는 None) 아무도 답하지 못하면 None."""
        fact = kind == 'fact'
        if mode == 'one':
            first = (self.desk.order() or [None])[0]
            seats = {'m1': (first, '사실' if fact else '한 번에 보기', ONE_LENS)} if first else {}
        else:
            seats = SUB_LENS
        got, lock = {}, threading.Lock()

        def member(k, ai, lens, focus):
            used, own = [], AI_NAME.get(ai)
            for _ in range(2):          # 막히면 다른 AI가 같은 자리를 한 번 대신 봄
                if ai is None or ai not in self.desk.ais():
                    ai = (self.desk.order(skip=used) or [None])[0]
                if ai is None:
                    break
                self._seat(qid, k, ai=AI_NAME[ai], lens=lens, s='wait' if AI_NAME[ai] == own else 'swap', own=own)
                try:
                    o, meta = self._ask_sub(ai, self._member(kind, lens, focus), user, SUB_S, lambda o: _ok_member(o, fact))
                    with lock:
                        got[k] = {'seat': k, 'ai': ai, 'who': AI_NAME[ai], 'model': meta.get('model'), 'lens': lens, 'out': o}
                    self._seat(qid, k, s='done')
                    return
                except Exception as e:  # noqa: BLE001
                    errs[f'{k}-{ai}'] = why(e)
                    used.append(ai)
                    ai = None
            self._seat(qid, k, s='fail')
        ths = [threading.Thread(target=member, args=(k, *v), daemon=True) for k, v in seats.items()]
        for th in ths:
            th.start()
        for th in ths:
            th.join(2 * SUB_S + 60)
        ms = [got[k] for k in sorted(got)]
        if not ms:
            return None
        fin = None
        if len(ms) > 1:
            view = [{'위원': '가나다'[i], **({} if fact else {'본 것': m['lens']}), **m['out']} for i, m in enumerate(ms)]      # 누구 의견인지 가림
            mu = (user if fact else '[질문]\n' + q) + '\n\n[위원 의견]\n' + json.dumps(view, ensure_ascii=False)
            sysm = FACT_MERGE + FACT_OUT if fact else MERGE_SYS.replace('두 위원', '여러 위원').replace('둘의', '모두의') + motto_guide('wealth')
            for ai in self.desk.order()[:2]:
                self._seat(qid, 'merge', ai=AI_NAME[ai], lens='하나로 모으기', s='wait')
                try:
                    fin = _clean(self._ask_sub(ai, sysm, mu, SUB_MERGE_S, lambda o: _ok_member(o, fact))[0])
                    fin['merged_by'] = AI_NAME[ai]
                    self._seat(qid, 'merge', s='done')
                    break
                except Exception as e:  # noqa: BLE001
                    errs[f'merge-{ai}'] = why(e)
                    self._seat(qid, 'merge', s='fail')
        return ms, fin, {}, 0.0

    # ── API(컴퓨터가 모두 꺼졌을 때): 아스트라 먼저(1/22에 사라지는 크레딧), 막혔으면 오퍼스
    def _rested(self, ai):
        return self.rest.get(ai, 0) < time.time() and not (ai == 'claude' and claude_blocked(self.hub))

    def server_ai(self):
        """컴퓨터가 꺼졌을 때 답할 AI 이름(화면의 한 줄). 둘 다 막혔으면 빈 글."""
        return next((AI_NAME[a] for a in ('astra', 'claude') if self._rested(a)), '')

    def _api(self, qid, q, user, kind, mode, errs):
        model, key = judge_model(), self.key_fn() if self.key_fn else ''
        fact, use, cost = kind == 'fact', {'input_tokens': 0, 'output_tokens': 0}, [0.0]
        seats = {'m1': ('사실' if fact else '한 번에 보기', ONE_LENS)} if fact or mode == 'one' else LENS
        got, lock = {}, threading.Lock()

        def go(k, lens, sysm, text, tok, limit):
            """(답, AI, 모델). 막힌 AI는 뒤로 미루고, 앞의 AI가 못 답하면 다음 AI가 같은 자리를 본다."""
            order = sorted(('astra', 'claude'), key=lambda a: not self._rested(a))
            for ai in order:
                self._seat(qid, k, ai=AI_NAME[ai], lens=lens, s='wait' if ai == order[0] else 'swap', own=AI_NAME[order[0]])
                if ai == 'claude':
                    v, err = timed(lambda: call(key, model, sysm, text, tok, limit), limit)
                else:
                    v, err = timed(lambda: astra(sysm, text, tok, ASTRA_S), ASTRA_S)
                if v and _ok_member(v[0], fact):
                    with lock:
                        for x in use:
                            use[x] += v[1].get(x) or 0
                        cost[0] += usd(model, v[1])
                    self._seat(qid, k, s='done')
                    return v[0], ai, v[1].get('model') or model
                errs[f'{k}-api-{ai}'] = err or '칸이 틀림'
                if err and not err.startswith(('ShapeError', '시간 넘김')):      # 키나 한도에 막힘: 한 시간은 다른 AI를 먼저
                    self.rest[ai] = time.time() + 3600
            self._seat(qid, k, s='fail')
            return None, None, None

        def member(k, lens, focus):
            o, ai, mo = go(k, lens, self._member(kind, lens, focus), user, MEMBER_TOK, MEMBER_S)
            if o:
                got[k] = {'seat': k, 'ai': ai, 'who': AI_NAME[ai], 'model': mo, 'lens': lens, 'out': o}
        ths = [threading.Thread(target=member, args=(k, *v), daemon=True) for k, v in seats.items()]
        for th in ths:
            th.start()
        for th in ths:
            th.join(MEMBER_S + ASTRA_S + 10)
        ms, fin = [got[k] for k in sorted(got)], None
        if not ms:
            return None
        if len(ms) > 1:
            mu = '[질문]\n' + q + '\n\n[위원 의견]\n' + json.dumps([{'위원': m['lens'], **m['out']} for m in ms], ensure_ascii=False)
            fin, ai, _ = go('merge', '하나로 모으기', MERGE_SYS + motto_guide('wealth'), mu, MERGE_TOK, MERGE_S)
            if fin:
                fin['merged_by'] = AI_NAME[ai]
        return ms, fin, use, cost[0]

    def _finish(self, qid, t0, via, mode, kind, ms, fin, use, cost, errs):
        council = [self._card(m) for m in ms]
        fin = fin or (ms[0]['out'] | {'triggers': ms[0]['out'].get('actions') or []} if len(ms) == 1 or kind == 'fact' else code_merge(ms))
        names = ', '.join(dict.fromkeys(m['who'] for m in ms))
        ans = {'conclusion': '사실' if kind == 'fact' else fin.get('conclusion'), **{k: fin.get(k) for k in ('confidence', 'line')},
               'reasons': fin.get('reasons') or [], 'triggers': fin.get('triggers') or [], 'remove': fin.get('remove') or '', 'split': fin.get('split') or '',
               'council': council if len(council) > 1 else [], 'alternatives': [], 'merged_by': fin.get('merged_by') or ('code' if len(ms) > 1 else None),
               'by': f"{names}, {'석스님 구독' if via == 'sub' else 'API'}"}
        sec, t = round(time.time() - t0, 1), stamp()
        fields = {'status': '답함', 'answer': ans, 'answered_at': t, 'engine': 'api-2', 'via': via, 'mode': mode, 'sec': sec, 'note': None,
                  'model': ', '.join(dict.fromkeys(str(m.get('model')) for m in ms)), **({'usage': use, 'usd': round(cost, 4)} if via == 'api' else {})}
        with self.lock:
            st = dict(self.live.get(qid) or {'id': qid})
        st.update({**fields, 'err': errs or None})
        st.pop('q', None)
        self._save(st)            # 디스크에 먼저, 그다음 live에서 뺌
        with self.lock:
            self.live.pop(qid, None)
        self._mirror(qid, fields)


def selftest():
    import tempfile
    import importlib.util as ilu
    sp = ilu.spec_from_file_location('wealth_book', os.path.join(HERE, 'book.py'))
    B = ilu.module_from_spec(sp)
    sp.loader.exec_module(B)
    assert classify('지금 더 사도 될까?') == 'judge' and classify('배당일이 언제야') == 'fact' and classify('어떻게 봐') == 'judge'
    d = tempfile.mkdtemp()
    book = {'accounts': {'accounts': [{'id': 'a1', 'name': '시험 계좌'}]},
            'holdings': {'accounts': {'a1': {'holdings': [{'ticker': 'QQQ', 'qty': 3, 'cur': 'USD', 'name': '시험 ETF', 'avg': 100}]}}}}
    os.makedirs(os.path.join(d, 'wealth'))
    json.dump(book, open(os.path.join(d, 'wealth', 'book.json'), 'w'))
    m = material(d, HUB, 'QQQ 더 사도 될까?', 'a1')
    assert m['asked'] == ['QQQ'] and m['holdings'][0]['w'] == 100.0, m
    # 가짜 모델로 협의체 한 바퀴
    global call, astra, claude_blocked
    real = call, astra, claude_blocked
    claude_blocked = lambda hub=HUB: False
    astra = lambda *a: (_ for _ in ()).throw(RuntimeError('통로 없음'))
    calls = []

    def fake(key, model, system, user, mt, to):
        calls.append(system[:10])
        if '의장' in system:
            return {'conclusion': '일부', 'confidence': 70, 'line': '나눠 산다', 'reasons': [{'axis': '실적', 'text': 'x'}], 'triggers': []}, {'input_tokens': 1000, 'output_tokens': 200}
        return {'conclusion': '일부', 'confidence': 65, 'line': '일부만', 'reasons': [], 'risks': [], 'actions': []}, {'input_tokens': 2000, 'output_tokens': 300}
    call = fake
    try:
        def wait(A, r, sec=8):
            for _ in range(sec * 20):
                g = A.get(r['id'])
                if g['status'] != '생각 중':
                    return g
                time.sleep(0.05)
            raise AssertionError('답이 안 옴')

        class Fake:         # 가짜 구독 창구
            wake, on, bad, asked = None, ('claude', 'astra', 'neon'), (), []

            def ais(self):
                return {a: i for i, a in enumerate(self.on)}

            def order(self, skip=()):
                return [a for a in reversed(self.on) if a not in skip]

            def ask(self, ai, system, prompt, timeout=0, images=None):
                self.asked.append(ai)
                if ai in self.bad:
                    raise RuntimeError('한도')
                o = {'conclusion': '일부', 'confidence': 60, 'line': '나눠 산다', 'reasons': [{'axis': '추세', 'text': 'x'}], 'actions': []}
                return json.dumps(o, ensure_ascii=False), {'model': ai + '-1'}
        D = Fake()
        A = Asker(d, B, lambda: 'k', desk=D)
        g = wait(A, A.start('QQQ 더 사도 될까?', 'a1', 'council'))
        assert g['status'] == '답함' and g['via'] == 'sub' and [c['model'] for c in g['answer']['council']] == ['오퍼스', '아스트라', '네온'], g
        assert not calls and len(D.asked) == 4 and g['answer']['by'].endswith('석스님 구독'), D.asked       # API는 한 번도 안 부름
        D.asked = []
        g = wait(A, A.start('QQQ 더 사도 될까?', 'a1', 'one'))
        assert D.asked == ['neon'] and g['mode'] == 'one' and g['answer']['council'] == [], (D.asked, g)
        D.asked, D.bad = [], ('neon',)
        g = wait(A, A.start('QQQ 더 사도 될까?', 'a1', 'council'))
        assert len(g['answer']['council']) == 3 and '네온' not in g['answer']['by'] and 'm3-neon' in g['err'], g   # 막힌 자리를 다른 AI가 대신
        g = wait(A, A.start('배당일이 언제야', 'all', 'council'))
        assert g['answer']['conclusion'] == '사실', g
        D.on = ()       # 컴퓨터가 꺼짐: API가 대신
        g = wait(A, A.start('QQQ 더 사도 될까?', 'a1'))
        assert g['status'] == '답함' and g['via'] == 'api' and len(g['answer']['council']) == 2 and len(calls) == 3, g
        for _ in range(100):        # 거울은 답을 디스크에 적은 바로 뒤에 바뀌니 잠깐 기다림
            mir = jl(os.path.join(d, 'wealth', 'book.json'))
            if mir['qa'][0]['status'] != '생각 중':
                break
            time.sleep(0.05)
        assert mir['qa'][0]['status'] == '답함' and mir['qa'][0]['engine'] == 'api-2'
        assert {o['op'] for o in B._jsonl(B._paths(d)['ops'])} == {'qa', 'qa_upd'}
        # API도 안 됨: 기다리다가 컴퓨터가 켜지면 이어서 답함
        call = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('x'))
        r2 = A.start('얼마야 QQQ', 'all')
        g2 = wait(A, r2)
        assert g2['status'] == '대기' and g2['note'] == WAIT_NOTE and 'RuntimeError x' in json.dumps(g2['err'], ensure_ascii=False), g2
        assert A.server_ai() == '', A.rest      # 둘 다 막힘
        assert A.resume() == 0 and A.resume(due=True) == 0      # 컴퓨터가 꺼져 있고 아직 때가 아님
        # 클로드 키가 막혀도 서버의 아스트라가 답함. 옛 판에서 멈춘 질문도 스스로 이어짐(12/31)
        seen = []

        def fake_astra(system, user, mt, to):
            seen.append(system[:10])
            o, u = fake('', '', system, user, mt, to)
            return o, {**u, 'model': 'gpt-astra', 'usd': 0.1}
        old = jl(A._p(r2['id']))
        old.pop('routes'), old.pop('srv_tries')
        A._save({**old, 'tries': 1, 'mode': 'council', 'kind': 'judge'})
        assert g['answer']['by'] == '오퍼스, API', g      # 아스트라가 막혔을 때는 오퍼스가 대신했음
        astra, A.rest = fake_astra, {}
        assert A.resume(due=True) == 1
        g3 = wait(A, r2)
        assert g3['status'] == '답함' and g3['via'] == 'api' and g3['answer']['by'] == '아스트라, API' and len(g3['answer']['council']) == 2 and len(seen) == 3, g3
        assert A.server_ai() == '아스트라'
        g4 = wait(A, A.start('QQQ 더 사도 될까?', 'a1', 'one'))
        assert g4['answer']['by'] == '아스트라, API' and g4['answer']['council'] == [] and not g4['err'], g4
        astra = lambda *a: (_ for _ in ()).throw(RuntimeError('y'))
        r2 = A.start('얼마야 QQQ', 'all')
        wait(A, r2)
        st = jl(A._p(r2['id']))
        assert st['srv_tries'] == 1 and not st.get('tries'), st
        A._save({**st, 'next': 0, 'srv_tries': SRV_TRIES})
        assert A.resume(due=True) == 0      # 서버에서만 끝없이 돌지 않음
        A._save(st)
        D.on, D.bad = ('claude',), ()
        assert A.resume(due=True) == 0      # 아직 다시 해 볼 때가 아님
        assert A.resume() == 1 and wait(A, r2)['via'] == 'sub' and A.resume() == 0
        assert 'q' not in jl(A._p(r2['id']))
        assert norm_concl('일부 매도') == '판다' and norm_concl('비중 축소') == '판다' and norm_concl('유지') == '유지' and norm_concl('') is None
        try:
            _shape('{"conclusion":"일부","line":"나눠')
            raise AssertionError('끊긴 JSON을 받아 줌')
        except ShapeError as e:
            assert '끊김' in str(e)
        assert _shape('```json\n{"a":1}\n```') == {'a': 1}
        assert 'sk-ant-…' in why(RuntimeError('sk-' + 'ant-' + 'z9' * 4 + ' 거절'))
    finally:
        call, astra, claude_blocked = real
    print(f'ask_api selftest 통과(재료 종목 {len(m["numbers"])}·가짜 호출 {len(calls)})')
    return 0


def _book_mod():
    import importlib.util as ilu
    sp = ilu.spec_from_file_location('wealth_book', os.path.join(HERE, 'book.py'))
    B = ilu.module_from_spec(sp)
    sp.loader.exec_module(B)
    return B


def _brief(st):
    """질문·종목 없이 숫자만(편지·로그용)."""
    a = st.get('answer') or {}
    return {'id': st.get('id'), 'status': st.get('status'), 'kind': st.get('kind'), 'sec': st.get('sec'), 'usd': st.get('usd'),
            'usage': st.get('usage'), 'merged_by': a.get('merged_by'), 'via': st.get('via'), 'seats': st.get('seats'), 'err': st.get('err')}


def replay(data, qid, also=()):
    """서버에서: 이미 B로 넘어간 질문(qid)을 고친 길로 한 번 답한다(질문은 거울 qa에서 읽음 — 출력엔 숫자만).
    also의 qid들은 같은 질문 — 같은 답을 붙이고 모두 '답함'.  python3 core/wealth/ask_api.py replay <자료 폴더> <qid> [같은 qid …]"""
    B = _book_mod()
    A = Asker(data, B, lambda: '')
    b = jl(os.path.join(data, 'wealth', 'book.json'), {}) or {}
    m = next((x for x in b.get('qa') or [] if isinstance(x, dict) and x.get('id') == qid), None)
    if not m or not m.get('q'):
        raise SystemExit(f'거울 qa에 {qid} 없음')
    if m.get('status') == '답함' and m.get('answer'):
        print(json.dumps({'id': qid, 'skip': '이미 답함'}, ensure_ascii=False))
        return 0
    kind = classify(m['q'])
    st = jl(A._p(qid), {}) or {'id': qid, 'at': m.get('at')}
    st.update({'kind': kind, 'status': '생각 중', 't0': time.time()})
    with A.lock:
        A.live[qid] = st
    A._work(qid, m['q'], m.get('scope') or 'all', kind)
    st = jl(A._p(qid), {}) or {}
    print(json.dumps(_brief(st), ensure_ascii=False))
    if st.get('status') != '답함':
        return 1
    for q2 in also:
        if not QID_RE.match(q2):
            continue
        s2 = jl(A._p(q2), {}) or {'id': q2}
        s2.update({'status': '답함', 'answer': st['answer'], 'answered_at': st.get('answered_at'), 'sec': st.get('sec'), 'same_as': qid})
        A._save(s2)
        A._mirror(q2, {'status': '답함', 'answer': st['answer'], 'answered_at': st.get('answered_at'), 'engine': 'api-2',
                       'sec': st.get('sec'), 'note': f'같은 질문 {qid}의 답'})
        print(json.dumps({'id': q2, 'status': '답함', 'same_as': qid}, ensure_ascii=False))
    return 0


def trial(data, q, scope='all'):
    """서버 시험: 장부 거울을 임시 폴더로 복사해 한 문 끝까지(진짜 장부·거울은 안 건드림). 출력은 숫자만.
    python3 core/wealth/ask_api.py trial <자료 폴더> "<질문>" [scope]"""
    import shutil
    import tempfile
    d = tempfile.mkdtemp(prefix='ask-trial-')
    try:
        os.makedirs(os.path.join(d, 'wealth'))
        shutil.copy(os.path.join(data, 'wealth', 'book.json'), os.path.join(d, 'wealth', 'book.json'))
        A = Asker(d, _book_mod(), lambda: '')
        r = A.start(q, scope)
        t = time.time()
        while time.time() - t < 200:
            g = A.get(r['id'])
            if g['status'] != '생각 중':
                break
            time.sleep(1)
        st = jl(A._p(r['id']), {}) or {}
        print(json.dumps(_brief({**st, **{k: g.get(k) for k in ('status', 'seats', 'err')}}), ensure_ascii=False))
        return 0 if g['status'] == '답함' else 1
    finally:
        shutil.rmtree(d, ignore_errors=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['selftest']:
        sys.exit(selftest())
    if a[:1] == ['replay'] and len(a) >= 3:
        sys.exit(replay(a[1], a[2], a[3:]))
    if a[:1] == ['trial'] and len(a) >= 3:
        sys.exit(trial(a[1], a[2], a[3] if len(a) > 3 else 'all'))
    print(__doc__)
    sys.exit(0)
