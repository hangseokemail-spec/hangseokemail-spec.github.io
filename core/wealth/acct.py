#!/usr/bin/env python3
"""계좌마다의 목적과 추천 — 기록·검사·채점·화면 자료 (석스님 2026-12-24 "내 계좌 목적에 맞게 … 온전히 나만의 자산관리사").

  python3 core/wealth/acct.py sync  --ledger L [--hub H] [--dry]   # 협의체가 새로 쓴 판단 파일을 검사해 추천 기록에 한 줄 더함
  python3 core/wealth/acct.py build --ledger L [--hub H] [--out F] [--no-fetch]   # 화면 자료 view.json
  python3 core/wealth/acct.py check --ledger L                     # 기록이 고쳐지지 않았나
  python3 core/wealth/acct.py allow --ledger L --jid a2/….json --why "…"   # 다른 협의체(이 회의 틀 밖)가 정한 판단 한 장만 기록할 수 있게 함

이 코드는 추천을 만들지 않는다. 추천은 협의체(core/wealth/acct_watch.py가 열고 오퍼스가 정함)의 판단 파일에서만 온다. 규칙 글은 JUDGE.md 21절.
비공개 장부 wealth/acct/ — 종목·비중·계좌는 여기에만 있고, 이 코드의 출력에는 개수만 찍는다.
  purpose.json    계좌마다의 목적. 항목마다 근거와 '여쭈었나'(asked). irp_safe = IRP에서 안전자산으로 확인한 상품 {코드: {name, src 근거}}
  log.jsonl       추천 기록. 덧붙이기만 한다. 줄마다 앞 줄의 지문(prev)과 제 지문(sha)이 있어 고치거나 지우면 check가 찾는다
  judged/         추천이 된 판단의 그때 그대로(기록의 jsha와 지문이 같아야 화면에 나감 — 판단 파일을 나중에 고쳐도 이유가 바뀌지 않음)
  allow.jsonl     회의 틀 밖에서 정한 판단을 넣은 것 {jid, jsha, why, at}. 그 파일 그 내용에만 한 번 통함
  alt.jsonl       미리 적은 조건의 결과 {id, on, close, ma50, ma200, hit, prev, sha}. 한 번 정해지면 뒤의 시세로 다시 세지 않는다
  answers.jsonl   석스님이 목적의 빈칸에 답하신 것 {id, at, k, v, text, accounts[]}. sync가 purpose.json에 옮긴다
  decisions.jsonl 회의를 열었지만 그대로 두거나 보류한 기록
  queue.json · status.json · meet/   신호와 회의(acct_watch.py)
  view.json       화면이 읽는 파생본. 언제든 다시 만들 수 있다

판단 파일 wealth/judgments/<계좌>/<때>.json에서 추천으로 읽는 칸
  target[{ticker, pct, fit}]  비중(소수 둘째 자리까지. 합이 100보다 작으면 나머지는 현금). fit = 왜 이 계좌에 맞는가 한 줄
  meet  이 추천을 정한 회의. 없으면 allow로 넣은 것만 기록된다
  buy_day  사고파는 날(그 시장의 현지 날짜). 회의에서 온 추천은 기록하는 시각에서 BUY_H 시간 뒤에 끝나는 첫 장을 코드가 정하고, allow로 넣은 것도 그보다 이르면 안 된다
  cause{kind, line, num, src, ids[]}  왜 바꾸나 · alt[{on, test: below200, k}] 그날 종가가 조건에 걸리면 비중을 k배만(allow로 넣은 것만)
  cash_kind 대세 하락(현금 25~35%) | 나눠 사기(첫 몫만 사고 rest_on에 남은 몫을 정함) · cash_why 현금을 남기는 이유
  fit{ok: 닿음|못 미침|모름, line}  이 추천이 계좌의 목적에 닿나 · wrong_before{티커: {was 처음 이유, fact 틀렸다고 드러난 사실, src 근거}} 20거래일 안에 뒤집을 때

채점 규칙(추천·내 계좌·S&P 500 모두 같게): 원화, 배당은 다시 넣은 것으로, 사고판 금액의 0.1%를 비용으로, 세금은 셋 다 빼지 않음, 넣고 뺀 돈은 수익이 아님.
미국 계좌는 미국 거래일로, 국내 계좌는 국내 거래일로 센다. 추천과 S&P 500(SPY)은 같은 규칙으로 산다: buy_day 종가에 사되 종가가 앞 거래일의 103%를 넘으면 다음 장으로 넘긴다
(종가로 본 모의 체결이고, 장중에 지정가 주문이 체결됐을지는 따지지 않는다). 바뀐 종목만 사고판다. 새로 담는 종목은 그때 가치로 추천 비중까지만 사고, 남는 돈은 추천 비중보다 작아진 종목을 채운다.
"""
import argparse, contextlib, datetime as dt, glob, hashlib, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'data'))
import wbase as B  # noqa: E402
import acct_signs as SG  # noqa: E402
import book as BK  # noqa: E402
import duel as D  # noqa: E402
import prices as PR  # noqa: E402

COST, CAP = D.COST, 1.03
SHORT, LONG = 63, 252      # 이 거래일 전에는 앞뒤도 말하지 않음 · 이만큼 쌓이기 전에는 '낫다'고 하지 않음
FLIP = 20                  # 이 거래일 안에 뒤집으려면 처음 이유가 사실로 틀렸다는 글이 있어야 함
MAX_ONE = 20               # 한 회사의 상한(%)
MIN_ONE = 10               # 한 종목의 하한(%), ETF도 같음(12/25 석스님 "한개 종목의 최소한의 비중은 10%야. 그정도도 못살거면 그 종목을 내 계좌에 편입할 이유가 없어")
SAME_CO = {'GOOG': 'GOOGL', 'FOX': 'FOXA', 'NWS': 'NWSA', 'BRK-A': 'BRK-B'}      # 주식 종류만 다른 같은 회사
BUY_H = 6.5                # 기록하고 이만큼 뒤에 끝나는 첫 장에서 사고팖 = 화면에 나온 뒤 여섯 시간(석스님이 보시고 주문하실 시간) + 기록이 화면에 닿는 데 넉넉히 반 시간(12/24에 잰 가장 긴 것이 16분)
PLEDGE_H = 3             # 산 이유가 깨지는 조건을 잰 지(한 시간에 두 번) 이보다 오래되면 매수 안내를 멈춤
READ_D = 10               # 이만큼 다시 보지 않은 추천으로는 새로 사시라고 하지 않음
SHOW_H = 6.5              # 사도 된다고 보여 드린 때부터 장이 끝날 때까지 적어도 이만큼 = 여섯 시간 + 화면에 닿는 시간
OLD_H = 5      # 화면 자료의 만든 때가 이보다 오래되면 화면이 매수 안내를 감춤(시간)
BAND_MIN = 3.0             # 우연의 폭은 아무리 좁아도 이만큼(%) — 환율 시각·가격 어림 같은 셈의 오차
UNBOUGHT_D = 5             # 사는 날 뒤 이만큼의 거래일이 지나도 보유가 비어 있으면 그 추천은 사지 않으신 것
SAY_SHORT = 25            # 이보다 짧은 글에 그런 말이 있으면 의견이 아님. 긴 글은 첫머리가 그 말일 때만
WAIT_FOR = '네온'          # 이 자리의 의견만 나중에 받을 수 있음(12/25 석스님: 추천을 하루 먼저 보고 판단하심). 받을 때까지 '잠정'이고 매수 안내는 열지 않음
NO_SAY = (r'불참|빠짐(?!없)|못 부|못 불|미응답|미회신|미답변|무응답|응답 ?없|(?:답변?|응답|회신|의견)[이은을도]? ?(?:아직 )?(?:없(?!는|이)|오지 않|받지 못|못 받|듣지 못|못 들|대기|기다리)|(?:답변?|응답|참석|의견을 낼) ?할? 수 (?:없|가 없)'
          r'|(?:답변?|응답|참석)하지 (?:못|않)|한도(?:에 걸|를 다|가 다|로 (?:못|답))|대기 ?중')      # 의견을 내지 않았다는 말
GRADES = ('변화', '해자', '실적', '주가')
MUST = ('years', 'fall', 'scope')      # 이 가운데 아직 여쭙지 않은 것이 있으면 추천은 '임시'로 표시
NEED = ('goal', 'years', 'fall', 'products')      # 목적에 이 항목이 비어 있으면 추천을 기록하지 않음
LEVEL = ('강함', '보통', '약함')
OK = ('답이 됨', '절반만 답이 됨', '답이 약함')
FIT = ('닿음', '못 미침', '모름')
KINDS = ('첫 추천', '실적', '매크로', '시장 국면', '바꿀 신호', '정기 회의', '석스님 말씀', '보유 변화')
CASH_KINDS = ('대세 하락', '나눠 사기')
CASH = '현금'
US_ETF = {'QQQ', 'QQQM', 'SPY', 'VOO', 'IVV', 'VTI', 'RSP', 'VUG', 'SCHG', 'IWF', 'MGK', 'SPMO', 'MTUM', 'QUAL', 'XLK', 'VGT', 'SMH', 'SOXX', 'IGV', 'CIBR'}      # 미국 계좌에 담을 수 있는 주식 ETF — 채권·금·배당·레버리지는 없음
ADVICE = ('good', 'weak', 'caution', 'check', 'do')      # 좋은 점 · 아쉬운 점 · 주의할 점 · 확인할 것 · 권고안
ADVICE_D = 10              # 조언이 이만큼(일) 지나면 낡은 것으로 표시. 매주 회의가 새로 적음


def pj(L, *a):
    return os.path.join(L, 'wealth', 'acct', *a)


def lines(L, name):
    return B.read_jsonl(pj(L, name))


def digest(o):
    return hashlib.sha256(json.dumps(o, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:20]


def norm(t):
    """같은 회사를 두 이름으로 적지 않게: BRK.B = BRK-B"""
    return str(t or '').strip().upper().replace('.', '-')


@contextlib.contextmanager
def lock(L):
    """한 장부에 두 실행이 함께 쓰지 못하게. 이미 돌고 있으면 바로 끝낸다."""
    import fcntl
    import tempfile
    f = open(os.path.join(tempfile.gettempdir(), 'seoks-acct-' + digest(os.path.realpath(L)) + '.lock'), 'w')
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit('같은 장부에서 이미 돌고 있음')
    try:
        yield
    finally:
        f.close()


# ───────────── 기록 ─────────────
def sha(row):
    return digest({k: v for k, v in row.items() if k != 'sha'})


def verify(rows):
    """→ 앞에서부터 온전한 줄 수. 전체보다 작으면 그 줄부터 고쳐졌거나 빠졌다."""
    prev = ''
    for i, r in enumerate(rows):
        if not isinstance(r, dict) or r.get('prev') != prev or r.get('sha') != sha(r) or r.get('n') != i + 1:
            return i
        prev = r['sha']
    return len(rows)


def rewound(L, rows, name='log.jsonl'):
    """깃에 올라간 앞 판이 지금 기록의 앞부분과 같지 않으면 True — 마지막 줄을 지우거나 옛 백업으로 되돌린 것은 지문 사슬만으로는 못 찾는다. 깃을 읽지 못한 것도 True(온전한지 모름)."""
    import subprocess
    if not os.path.exists(os.path.join(L, '.git')):
        return False
    try:
        run = lambda *a: subprocess.run(['git', '-C', L, *a], capture_output=True, text=True, timeout=30)   # noqa: E731
        if run('rev-parse', '--verify', '-q', 'HEAD').returncode:
            return True
        has = run('ls-tree', 'HEAD', '--', f'wealth/acct/{name}')
        if has.returncode:
            return True
        if not has.stdout.strip():
            return False
        r = run('show', f'HEAD:wealth/acct/{name}')
        old = [json.loads(x)['sha'] for x in r.stdout.split('\n') if x.strip()]
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError):
        return True
    return bool(r.returncode) or old != [x.get('sha') for x in rows][:len(old)]


def read_log(L, name='log.jsonl'):
    """→ (온전한 앞부분의 줄들, 전체가 온전한가). 한 줄이라도 깨졌으면 그 줄부터는 버리고 False."""
    rows, whole = [], True
    try:
        with open(pj(L, name), encoding='utf-8') as f:
            text = f.read()
    except FileNotFoundError:
        text = ''
    except (OSError, UnicodeDecodeError):
        return [], False
    if text and not text.endswith('\n'):      # 줄이 덜 적힌 채 멈춤 — 다음 기록이 같은 줄에 붙음
        whole = False
    for ln in text.split('\n'):      # splitlines는 글 속의 다른 줄 나눔 글자(U+2028)에서도 끊음
        if ln.strip():
            try:
                rows.append(json.loads(ln))
            except ValueError:
                whole = False
                break
    n = verify(rows)
    return rows[:n], whole and n == len(rows) and not rewound(L, rows, name)


def rule_of(r):
    return digest([r.get('jsha'), r['alt'][0]])


def read_alts(L, log):
    """미리 적은 조건의 결과 → ({추천 id: 줄}, 온전한가). 지문이 이어지고, 적힌 숫자로 다시 셈한 답이 같아야 한다."""
    rows, whole = read_log(L, 'alt.jsonl')
    want = {r['id']: (r['alt'][0]['on'], rule_of(r)) for r in log if r.get('alt')}
    try:
        whole = whole and len({x['id'] for x in rows}) == len(rows) and all(x['id'] in want and (x['on'], x['rule']) == want[x['id']] and x['hit'] is (x['close'] < x['ma200'] and x['ma50'] < x['ma200']) for x in rows)
    except (KeyError, TypeError):
        whole = False
    return {x['id']: x for x in rows if isinstance(x, dict) and 'id' in x} if whole else {}, whole


def is_queue(o):
    val = lambda k, v: isinstance(v, dict) and isinstance(v.get('v'), dict) if k.split('|')[1].startswith(('earn:', 'macro:')) else k.split('|')[1] != 'cash30' or isinstance(v, list) and len(v) == 2   # noqa: E731
    ok = lambda e: isinstance(e, dict) and 'val' in e and isinstance(e.get('found'), str) and e.get('when') in ('now', 'week') and (e.get('state') == '끝' or e.get('state') in ('대기', '회의') and isinstance(e.get('sig'), dict) and {'key', 'vid'} <= set(e['sig']))   # noqa: E731
    return isinstance(o, dict) and isinstance(o.get('items', {}), dict) and isinstance(o.get('weeks', {}), dict) and all('|' in k and ok(e) and val(k, e['val']) for k, e in o.get('items', {}).items())


# 파일마다 갖춰야 할 모양 — JSON으로 읽혀도 모양이 다르면 깨진 것으로 본다
SHAPES = {'purpose.json': lambda o: isinstance(o, dict) and isinstance(o.get('accounts'), dict),
          'held.json': lambda o: isinstance(o, dict) and all(isinstance(x, dict) for x in o.values()),
          'queue.json': is_queue,
          'decisions.jsonl': lambda o: isinstance(o, dict) and isinstance(o.get('account'), str) and isinstance(o.get('at'), str),
          'allow.jsonl': lambda o: isinstance(o, dict) and isinstance(o.get('jid'), str) and isinstance(o.get('jsha'), str),
          'ask.json': lambda o: isinstance(o, dict) and all(isinstance(o.get(k), str) for k in ('key', 'at', 'step')) and all(isinstance(o.get(k), list) for k in ('accounts', 'signals')),
          'applied.json': lambda o: isinstance(o, dict) and isinstance(o.get('at'), str) and isinstance(o.get('results'), dict)}


def reads(path):
    """없으면 True. 있는데 못 읽거나 모양이 다르면 False."""
    if not os.path.exists(path):
        return True
    ok = SHAPES[os.path.basename(path)]
    try:
        with open(path, encoding='utf-8') as f:
            return all(ok(json.loads(x)) for x in f if x.strip()) if path.endswith('.jsonl') else ok(json.load(f))
    except (OSError, ValueError, TypeError, AttributeError):
        return False


def good(path, default):
    """모양까지 맞을 때만 그 내용. 깨졌으면 default(깨졌다는 사실은 unsound가 알림)."""
    return B.load(path, default) if os.path.exists(path) and reads(path) else default


def ran(L):
    """신호를 한 번이라도 제대로 살핀 장부인가."""
    st = B.load(pj(L, 'status.json'), {}) if os.path.exists(pj(L, 'status.json')) else {'ran': False}
    return not (isinstance(st, dict) and st.get('ran') is False)


def unsound(L, log):
    """추천 기록 말고도 매수 안내를 정하는 파일들 가운데 깨진 것 → 이름들. 못 읽은 것을 '없음'으로 치지 않는다."""
    bad = [n for n in ('purpose.json', 'held.json', 'queue.json', 'decisions.jsonl', 'allow.jsonl') if not reads(pj(L, n))]
    bad += ['alt.jsonl'] if not read_alts(L, log)[1] else []
    if 'queue.json' not in bad and ran(L):      # 돌기 시작했으면 계좌마다 목적의 기준이 적혀 있어야 함 — 없으면 줄이 비워진 것이라 기다리던 소식이 사라졌을 수 있음
        q = (B.load(pj(L, 'queue.json'), {}) or {}).get('items') or {}
        bad += ['queue.json'] if not q or any(f"{r['account']}|purpose" not in q for r in log) else []
    return bad + [os.path.relpath(p, pj(L)) for p in sorted(glob.glob(pj(L, 'meet', '*', '*.json'))) if os.path.basename(p) in ('ask.json', 'applied.json') and not reads(p)]


def target_of(r, alts):
    """그 추천이 실제로 사기로 한 비중 {티커: %} — 조건에 걸렸으면 줄인 뒤의 것. 조건의 결과를 모르면 None."""
    w = weights(r, alts)
    return w and {t: round(x * 100, 4) for t, x in w.items()}


def effective(rows):
    """사는 날이 되기 전에 다시 정한 추천은 사지 않은 것이므로 뺀다(한 계좌의 줄들). 잠정(pending)은 매수 안내를 연 적이 없으므로 산 것으로 세지 않는다."""
    out = []
    for r in rows:
        while out and out[-1]['buy_day'] >= r['buy_day']:
            out.pop()
        if not r.get('pending'):
            out.append(r)
    return out


def held_rows(rows):
    """effective에서 실제로는 사지 않으신 추천을 뺀 것. 사지 않은 것은 다음 추천의 줄(unbought)에 적혀 있어, 그 뒤에 다른 추천을 사셔도 되살아나지 않는다. 채점(perf)은 추천을 따랐을 때를 재는 것이라 effective를 쓴다."""
    out = {i for r in rows for i in r.get('unbought') or []}
    return [r for r in effective(rows) if r.get('id') not in out]


def last_held(L, a):
    """보유 변화 기록에서 그 계좌에 가진 것이 있던 마지막 때. 없으면 None. 기록을 읽지 못하면 그대로 오류를 낸다."""
    with open(os.path.join(L, 'wealth', 'db', 'changes.jsonl'), encoding='utf-8') as h:
        got = D.active_changes([json.loads(x) for x in h if x.strip()])
    return max((D.ts_of(c['ts']) for c in got if c.get('account') == a and (c.get('fp_before') != '' or c.get('fp_after') != '')), default=None)      # 지문이 비지 않았거나 적히지 않은 변화 = 가진 것이 있던 때


def had_since(L, a, at, t):
    """그때 뒤로 그 종목을 가진 적이 있었나. 기록을 읽지 못하면 있었던 것으로 본다."""
    try:
        with open(os.path.join(L, 'wealth', 'db', 'changes.jsonl'), encoding='utf-8') as h:
            got = D.active_changes([json.loads(x) for x in h if x.strip()])
        return any(norm(d['ticker']) == t and (d.get('before', d.get('from')) or d.get('after', d.get('to'))) for c in got if c.get('account') == a and D.ts_of(c['ts']) > D.ts_of(at) for d in c.get('diff') or [])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return True


def unbought(L, a, mine, own, now):
    """기록한 뒤 지금까지 그 계좌에 가진 것이 한 번도 없던 추천의 id들. 지금 비어 있어도 그 사이에 보유가 있었으면(사셨다가 다 파심) 산 것이고, 보유 변화 기록을 읽지 못하면 산 것으로 본다. 사신 것이 장부에 늦게 적힐 수 있어 사는 날 뒤로 UNBOUGHT_D거래일이 지나야 사지 않은 것으로 친다."""
    if own != {}:
        return []
    try:
        last = last_held(L, a)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []
    return [r['id'] for r in held_rows(mine) if (last is None or D.ts_of(r['logged']) > last) and close_at(shift(r['buy_day'], r['market'], UNBOUGHT_D), r['market']) <= now]


def judged(L, r):
    """추천이 된 판단의 그때 그대로. 지문이 다르거나 없으면 None."""
    j = B.load(pj(L, 'judged', r['id'] + '.json'))
    return j if isinstance(j, dict) and digest(j) == r.get('jsha') else None


def market_of(kind):
    return 'US' if kind == 'us' else 'KR'


def cal_ok(day, mk):
    """그해의 휴장일 표가 있나 — 없으면 모든 평일을 장이 열린 날로 잘못 센다."""
    return any(str(x)[:4] == day[:4] for x in PR.calendar().get(mk.lower(), {}).get('closed', {}))


def close_at(day, mk):
    d = dt.date.fromisoformat(day)
    return dt.datetime(d.year, d.month, d.day, 15, 30, tzinfo=B.KST) if mk == 'KR' else PR.us_close_kst(d)


def is_open(day, mk):
    d = dt.date.fromisoformat(day)
    return PR.us_open(d) if mk == 'US' else d.weekday() < 5 and day not in PR.calendar().get('kr', {}).get('closed', {})


def shift(day, mk, n=1):
    """day에서 n거래일 뒤(n이 음수면 앞)의 장 열린 날."""
    d, step = dt.date.fromisoformat(day), 1 if n > 0 else -1
    while n:
        d += dt.timedelta(days=step)
        n -= step * is_open(d.isoformat(), mk)
    return d.isoformat()


def between(a, b, mk):
    """a 다음 날부터 b까지 장이 열린 날 수."""
    d, n = dt.date.fromisoformat(a), 0
    while d.isoformat() < b:
        d += dt.timedelta(days=1)
        n += is_open(d.isoformat(), mk)
    return n


def today(mk, now):
    """그 시장의 현지 날짜."""
    if mk == 'KR':
        return now.astimezone(B.KST).date().isoformat()
    u = now.astimezone(dt.timezone.utc)
    return (u + dt.timedelta(hours=PR._ny_offset(u.date()))).date().isoformat()


def buy_day(kind, now):
    """기록하는 시각에서 BUY_H 시간이 지나 끝나는 첫 장 — 사람이 유리한 날을 고르지 못하게 코드가 정한다."""
    mk, d = market_of(kind), (now.date() - dt.timedelta(days=2)).isoformat()
    while True:
        d = shift(d, mk)
        if close_at(d, mk) >= now + dt.timedelta(hours=BUY_H):
            return d


# ───────────── 판단 파일 검사 ─────────────
def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def shape(j):
    """자료형부터 본다 — 모양이 다른 파일 하나가 다른 계좌까지 멈추지 않게."""
    if not isinstance(j, dict):
        return ['판단 파일을 읽지 못함']
    t = j.get('target')
    if not isinstance(t, list) or not t or not all(isinstance(x, dict) and isinstance(x.get('ticker'), str) and x['ticker'].strip() and num(x.get('pct')) for x in t):
        return ['비중(target)이 비었거나 모양이 다름']
    want = {'stocks': list, 'council': list, 'heard': list, 'split': list, 'alt': list, 'cause': dict, 'fit': dict, 'wrong_before': dict, 'buy_day': str, 'cash_why': str, 'cash_kind': str, 'rest_on': str, 'pending': str, 'review': dict, 'pitch': dict, 'review_after': dict}
    return [f'{k} 칸의 모양이 다름' for k, ty in want.items() if j.get(k) is not None and not isinstance(j[k], ty)]


def is_company(t):
    """개별 회사의 주식이라고 확인되나 — 기본 정보에 ETF가 아니라고 적혀 있고 하는 일(업종)이 있거나, 나스닥100 명단에 있음. ETF로 적혀 있거나 이름이 펀드이거나 모르면 아님."""
    import companies
    x = companies.get([t]).get(t) or {}
    m = B.load(os.path.join(B.HUB, 'core', 'data', 'index_members.json'), {}) or {}
    nd = names_in(m.get('ndx100')) if listed(m.get('ndx100_asof')) else set()
    if x.get('etf') is True or x.get('industry_ko') == '펀드' or re.search(r'\b(fund|etf|etn)\b', str(x.get('name') or ''), re.I):
        return False
    return x.get('etf') is False and isinstance(x.get('industry'), str) and bool(re.search(r'[A-Za-z가-힣]', x['industry'])) and x['industry'].strip().lower() not in ('n/a', 'na', 'none', 'null', 'nan', 'unknown', 'other', '정보 없음', '없음', '모름') or len(nd) >= 90 and t in nd      # 나스닥100은 규정상 회사만 들어가고 ETF는 들어갈 수 없어, 갓 상장해 기본 정보가 없는 회사는 이 명단으로 확인한다


def also_errors(p):
    """목적의 예외(also)가 바르게 적혔나. 하나라도 틀리면 예외 전체를 쓰지 않고 그 계좌를 보류한다."""
    import ports_council as PC
    x = p.get('also') if isinstance(p, dict) else None
    if x is None:
        return []
    if not isinstance(x, dict) or set(x) - {'etf', 'names', 'src'} or 'etf' in x and not (num(x['etf']) and 0 < x['etf'] <= 100 and round(x['etf'], 2) == x['etf']) or not isinstance(x.get('names', []), list) or any(not isinstance(t, str) or not t.strip() for t in x.get('names', [])):
        return ['계좌 목적의 예외(also)의 모양이 다름']
    odd = [t for t in map(norm, x.get('names', [])) if t in PC.ETF_LIKE | US_ETF or not is_company(t)]
    return [f'계좌 목적의 예외(also)에 개별 회사로 확인되지 않는 것이 있음({", ".join(odd)})'] if odd else []


def also(p):
    """목적(purpose.json 계좌의 also)에 적힌 예외 → (ETF 합의 상한 %, S&P 500 밖이지만 담아도 되는 회사들). 적지 않았거나 하나라도 틀리면 예외 없음."""
    x = (p.get('also') if isinstance(p, dict) and not also_errors(p) else None) or {}
    return x.get('etf', 0), {norm(t) for t in x.get('names', [])}


def us_ok(p, sp):
    """이 미국 계좌가 담을 수 있는 종목. S&P 500 명단을 읽지 못했으면 빈 것(확인하지 못한 것으로 멈춤)."""
    (etf, names), sp = also(p), full(sp or ())
    return sp | names | (US_ETF if etf else set()) if sp else set()


def us_errors(b, p, sp):
    """미국 계좌가 이 비중 {티커: %}을 담아도 되나 → 막는 이유들. 새 추천, 회의의 '그대로', 화면이 모두 이 검사를 거친다."""
    import ports_council as PC
    bad, (cap, names), sp = also_errors(p), also(p), full(sp or ())
    fund = [t for t in b if t in PC.ETF_LIKE | US_ETF]
    if fund and not cap:
        bad.append('미국 계좌에는 S&P 500 안의 회사만 담음(ETF가 들어 있음)')
    elif any(t not in US_ETF for t in fund):
        bad.append('담을 수 없는 ETF가 있음(채권·금·배당 ETF는 뺌)')
    elif sum(b[t] for t in fund) > cap + 1e-4:      # 소수를 더할 때 생기는 찌꺼기만 눈감음
        bad.append(f'ETF의 합이 {cap:g}%를 넘음')
    if not sp:
        bad.append('S&P 500 명단을 읽지 못함')
    elif any(t not in sp and t not in names for t in b if t not in fund):
        bad.append('S&P 500 밖의 회사가 있음')
    return bad


# 사거나 팔라고 시키는 말. 총평은 매수 안내가 멈춰 있을 때도 보이므로 이런 말이 섞이면 안 됨
ORDER = r'(매수|매도|매입|처분|정리|청산|손절|익절|추가|축소|확대|교체|투자)(를|을)?\s*(하|해)?\s*(세요|십시오|시기\s*바|시길|시죠|시지요|야\s*합니다|야\s*한다|두세요|시?는\s*(것이|게|편이)\s*(좋|낫)|라\b|할\s*때)|(사|파|담으|파시|늘리|줄이|채우|옮기|갈아타|덜어\s*내|더\s*담으|사\s*두|사\s*모으|들어가)(세요|십시오|시기\s*바|시길|시죠|시지요|시?는\s*(것이|게|편이)\s*(좋|낫))|(사|팔아|담아|늘려|줄여|채워|옮겨|덜어\s*내)야\s*(합니다|한다|할)|(살|팔|담을|늘릴|줄일)\s*때(입니다|다|예요)|(매수|매도|비중\s*(확대|축소))(를|을)?\s*(권|추천)'


def hush(x):
    """매수 안내를 멈춘 동안의 조언. 말로 쓴 권고는 코드가 다 가려낼 수 없어(12/25 아스트라) 사람이 쓴 문장은 모두 거두고 정해진 말만 보낸다."""
    if x.get('state') != '있음':
        return x
    return {**x, 'verdict': '추천을 다시 보고 있어 총평을 잠시 거두었습니다.', 'body': '확인이 끝나면 새 총평을 보여 드립니다.', **{k: [] for k in ADVICE}, 'split': [], 'hushed': True}


QUIET = {'rec': ('state', 'stop', 'stop_why', 'watch', 'since', 'id', 'jid', 'at', 'date', 'buy_day', 'order_day', 'order_close', 'conf', 'cash', 'tentative', 'unasked', 'next'), 'rows': ('t', 'name', 'w', 'hit'), 'alt': ('on', 'test', 'k', 'state', 'rows'), 'moves': ('t', 'name', 'a', 'b'), 'w': ('t', 'w'),
         'changes': ('at', 'result', 'status', 'moves', 't'), 'watch': ('date', 'kind', 't', 'what', 'th', 'asof', 'state')}      # 멈춘 화면에 남기는 칸 — 코드가 적은 숫자·날짜·이름·정해진 말뿐


MACRO = ('CPI', 'PCE', 'PPI', 'FOMC', 'GDP', 'ISM', '소비자물가', '생산자물가', '고용', '소매판매', '금리')


def quiet(x):
    """추천이 멈춘 계좌의 화면 한 칸. 사람이나 AI가 쓴 글(제목·이유·갈린 의견·바뀐 이유·파는 조건)은 어느 칸에 있든 거두고, QUIET에 적은 칸만 남긴다. 정상 화면이 멈출 때(build)와 새 화면을 못 만들 때(stop_view)가 함께 쓴다."""
    pick = lambda k, v: {n: v[n] for n in QUIET[k] if n in v}      # noqa: E731
    pure = lambda y: {**y, 't': None} if 't' in y and y['t'] != CASH and not re.fullmatch(r'[A-Z0-9.=^-]{1,10}', str(y['t'])) else y      # noqa: E731 종목 칸에는 티커만
    each = lambda k, v: [pure(pick(k, y)) for y in (v if isinstance(v, list) else []) if isinstance(y, dict)]      # noqa: E731
    rec = x['rec'] if isinstance(x.get('rec'), dict) else {}
    firm = {y['t']: y['name'] for y in rec.get('rows') or [] if isinstance(y, dict) and y.get('t') and y.get('name')} if isinstance(rec.get('rows'), list) else {}
    gist = lambda s: s if re.fullmatch(r'종가는 200일선보다 [\d.]+% (위|아래), 50일선은 [\d.]+% (위|아래)', str(s or '')) else ''      # noqa: E731
    word = lambda s: next((f'{k} 발표' for k in MACRO if k in str(s or '')), '경제 지표 발표')      # noqa: E731 바깥 일정의 제목은 옮기지 않고 아는 지표 이름만
    nxt = {'date': rec['next'].get('date'), 'what': '실적 발표' if '실적' in str(rec['next'].get('what') or '') else word(rec['next'].get('what'))} if isinstance(rec.get('next'), dict) else None
    out = {**x, 'rec': {**pick('rec', rec), 'next': nxt} if not rec.get('id') else {**pick('rec', rec), 'rows': [{**y, 'fit': ''} for y in each('rows', rec.get('rows'))], 'alt': [{**y, 'rows': each('w', y.get('rows'))} for y in each('alt', rec.get('alt'))], 'next': nxt, 'headline': '', 'pitch': None, 'fit': {'ok': '모름', 'line': ''}, 'why': {'tickers': {}, 'all': []}, 'split': []}}
    out['changes'] = []
    for y in x['changes'] if isinstance(x.get('changes'), list) else []:
        if isinstance(y, dict):
            y = pure(y)
            kind = y['kind'] if y.get('kind') in KINDS else '새 소식'
            line = f"다시 보는 이유: {kind}" + (f", {y['t']}" if y.get('t') else '') if y.get('result') == '보는 중' else '추천을 다시 보는 동안 설명을 잠시 거두었습니다.'
            out['changes'].append({**pick('changes', y), 'moves': each('moves', y.get('moves')), 'kind': kind, 'cause': {'line': line, 'num': '', 'src': ''}, 'means': '', 'why': '', 'split': []})
    out['watch'] = [{**pure(pick('watch', y)), 'what': f"{firm.get(y.get('t')) or (y.get('t') if re.fullmatch(r'[A-Z0-9.-]{1,10}', str(y.get('t'))) else '담은 종목')} 실적 발표" if y.get('kind') == '실적' else '시장 국면' if y.get('kind') == '시장 국면' else word(y.get('what')), 'line': '숫자가 나오면 다음 회의에서 이 추천에 주는 뜻을 따집니다.' if y.get('kind') == '매크로' else '', 'now': gist(y.get('now')) if y.get('kind') == '시장 국면' else ''} for y in (x['watch'] if isinstance(x.get('watch'), list) else []) if isinstance(y, dict)]
    return out if not isinstance(x.get('advice'), dict) else {**out, 'advice': hush(x['advice'])}


def advice_errors(x):
    """가진 종목에 대한 조언(review)의 모양: verdict 총평 한 문장, body 두세 문장, 다섯 칸은 [{t: 문장, on: [티커]}]. 아쉬운 점과 주의할 점은 비울 수 없다."""
    if not isinstance(x, dict) or any(not isinstance(x.get(k), str) or len(x[k].strip()) < 5 for k in ('verdict', 'body')):
        return ['조언(review)의 총평(verdict·body)이 없음']
    if any(not isinstance(x.get(k), list) or not all(isinstance(v, dict) and isinstance(v.get('t'), str) and v['t'].strip() and isinstance(v.get('on', []), list) for v in x[k]) for k in ADVICE):
        return ['조언(review)의 다섯 칸(good·weak·caution·check·do)은 [{t, on}] 목록이어야 함']
    if any(re.search(ORDER, t) for t in [x['verdict'], x['body'], *(v['t'] for k in ADVICE if k != 'do' for v in x[k])]):
        return ['조언(review)의 글에 사거나 팔라는 말이 있음(무엇을 얼마나 사고팔지는 추천 비중으로만 보임)']
    return [] if x['weak'] and x['caution'] else ['조언(review)에 아쉬운 점(weak)이나 주의할 점(caution)이 없음']


PITCH = {'need': ('이 계좌에 왜 필요한가', 140), 'cost': ('그 대신 포기하는 것이나 감수할 것', 110)}


def pitch_errors(x):
    """추천 첫머리의 핵심 몇 줄(12/25 석스님 "그걸 내 관점에서 왜 필요하고 어떤 점 때문에 그리해야 하는지"). need 왜 필요한가, points 어떤 점 때문인가 두세 줄, cost 포기하는 것. 길면 핵심이 아니라 막는다."""
    if not isinstance(x, dict):
        return ['추천의 핵심(pitch)이 없음']
    bad = [f'추천의 핵심(pitch)에 {name}({k})이 없거나 {n}자를 넘음' for k, (name, n) in PITCH.items() if not isinstance(x.get(k), str) or not 10 <= len(x[k].strip()) <= n]
    v = x.get('points')
    if not isinstance(v, list) or not 2 <= len(v) <= 3 or any(not isinstance(t, str) or not 10 <= len(t.strip()) <= 90 for t in v):
        bad.append('추천의 핵심(pitch)의 points는 10~90자로 두세 줄')
    elif not any(re.search(r'\d', t) for t in v):
        bad.append('추천의 핵심(pitch)의 points에 숫자가 하나도 없음')
    return bad


def held_now(L, a):
    """지금 가진 종목과 수량의 (지문, 티커들). 가진 것이 없으면 ('', 빈 것)."""
    v = ((B.load(os.path.join(L, 'wealth', 'db', 'holdings.json'), {}) or {}).get('accounts') or {}).get(a) or {}
    own = [h for h in v.get('holdings') or [] if h.get('qty')]
    return BK.fp_of(own), {norm(h['ticker']) for h in own}


def holdings_mark(L):
    """보유 장부 파일의 지문 — 읽는 사이에 바뀌었는지 본다."""
    try:
        with open(os.path.join(L, 'wealth', 'db', 'holdings.json'), 'rb') as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return ''


def hold_errors(acc, own, rows):
    """석스님이 계속 가져가기로 하신 종목(목적의 hold, t) 가운데 가지고 계신 것이 추천(rows)에서 빠졌나 → 막는 이유들. own은 own_qty의 값(못 읽었으면 None)."""
    keep = {norm(t) for i in (acc or {}).get('items') or [] if i.get('k') == 'hold' for t in i.get('t') or []}
    if keep and own is None:
        return ['지금 가진 종목과 수량을 읽지 못해, 계속 가져가기로 하신 종목이 빠졌는지 알 수 없음']
    gone = sorted({t for t in keep if (own.get(t) or 0) > 0} - {norm(t) for t in rows}) if keep else []
    return [f"석스님이 계속 가져가기로 하신 종목이 빠짐({', '.join(gone)})"] if gone else []


def own_qty(L, a):
    """지금 가진 {티커: 수량}. 장부를 못 읽거나 계좌·보유 칸·수량이 이상하면 None(모르는 것을 빈 것으로 적지 않음)."""
    d = B.load(os.path.join(L, 'wealth', 'db', 'holdings.json'))
    v = d['accounts'].get(a) if isinstance(d, dict) and isinstance(d.get('accounts'), dict) else None
    if not isinstance(v, dict) or not isinstance(v.get('holdings'), list):
        return None
    out = {}
    try:
        for h in v['holdings']:      # 줄마다 보고 나서 더함 — 음수나 빈 수량이 다른 줄에 묻히지 않게
            n = float(h['qty'])
            if not (math.isfinite(n) and n >= 0):
                return None
            out[norm(h['ticker'])] = round(out.get(norm(h['ticker']), 0) + n, 6)
    except (KeyError, TypeError, ValueError, AttributeError):
        return None
    return {t: n for t, n in out.items() if n > 0}


def all_bought(r, w, g, fp, prev, now):
    """추천대로 다 샀나. 담을 종목을 모두 들고, 추천에 없는 종목이 없고, 비중이 3%p 안일 때. 한 번 다 산 뒤에는 보유가 그대로인 한 주가만 움직여도 다 산 것이다(prev = 앞 화면이 적은 (추천 번호, 지문))."""
    if not r or not fp:
        return False
    if prev == (r['id'], fp):
        return True
    if not w or not g['cash'] or not g['rows'] or today(r['market'], now) < r['buy_day']:
        return False
    own = {x['t'] for x in g['rows'] if x['t'] != CASH and x.get('now')}
    return own == {t for t in w if t != CASH and w[t]} and max(abs(x['diff']) for x in g['rows']) <= 3


def advice(L, hub, a, kept, now, mine=(), done=False):
    """가진 종목에 대한 가장 새 조언 — 추천으로 기록된 판단(mine의 judged)이나 끝난 회의의 기록(그대로·보류)에서만. 
    사람이 쓴 권고안(do)은 추천 비중과 어긋나도 코드가 알 수 없어 언제나 비워 보낸다 — 무엇을 얼마나 사고팔지는 화면이 추천 비중(rec)과 지금 보유로만 보인다(12/25 아스트라).
    done = 지금 보유가 추천과 같음. 그러면 추천할 때 미리 적어 둔 '산 뒤의 총평'(review_after)을 바로 보인다(12/25 석스님 "사고 파는게 달라지는 순간 … 모든걸 그에 맞춰서").
    state: 없음(현금뿐) · 아직 · 있음. 자료를 본 때 뒤로 달라진 것이 있으면 stale과 이유(why)를 단다. 본 때는 회의면 코드가 적은 것(seen·cut), 회의 밖이면 판단한 때(at)이고, 글에 적힌 seen은 믿지 않는다."""
    fp, own = held_now(L, a)
    if not fp:
        return {'state': '없음'}
    last = max((r.get('n', 0) for r in mine), default=0)
    got = [((x.get('rec_n', -1), D.ts_of(x['at']), 0), x['at'], x['review'].get('seen') or x['at'], x['review'], None, '오퍼스' if str(x['at']) >= '2027-01-01' else '페이블') for x in kept if x.get('account') == a and not advice_errors(x.get('review'))]
    for r in reversed(mine):
        j = judged(L, r)
        if j and j.get('at') and not advice_errors(j.get('review')):
            at = min(D.ts_of(j['at']), D.ts_of(r['logged']))
            got.append(((r.get('n', 0), at, 0), str(j['at']), r['cut'] if j.get('meet') and r.get('cut') else at.isoformat(), {'fp': j.get('fp'), **j['review']}, r['jid'], j.get('judge')))
            break
    if done and mine and (j := judged(L, mine[-1])) and j.get('at') and j.get('review_after') and not advice_errors(j['review_after']):
        got.append(((last, D.ts_of(mine[-1]['logged']), 1), str(j['at']), mine[-1].get('cut') or mine[-1]['logged'], {**j['review_after'], 'fp': fp}, mine[-1]['jid'], j.get('judge')))
    if not got:
        return {'state': '아직'}
    (n, *_), at, seen, x, jid, by = max(got, key=lambda g: g[0])
    t, why = D.ts_of(seen), []
    if t > now:
        why.append('자료를 본 때가 잘못 적혀 있습니다')
    if last > n:      # 시각이 아니라 추천이 기록된 차례로 견줌 — 같은 초에 기록돼도 놓치지 않게
        why.append('그 뒤 추천이 새로 정해졌습니다')
    if x.get('fp') != fp:
        why.append('보유 종목이나 수량이 바뀌었습니다')
    facts = B.load(os.path.join(hub, 'core', 'share', 'facts.json'), {}) or {}
    news = {norm(f['on']) for f in facts.get('facts') or [] if f.get('kind') == 'earn' and f.get('state') == '발표됨' and f.get('in_at') and D.ts_of(f['in_at']) > t}
    if news & own:
        why.append('담은 회사의 실적이 새로 나왔습니다')
    e = ((B.load(pj(L, 'queue.json'), {}) or {}).get('items') or {}).get(f'{a}|app:stance')
    if e and D.ts_of(e['found']) > t:
        why.append('시장 판단이 바뀌었습니다')
    if now - t > dt.timedelta(days=ADVICE_D):
        why.append(f'{ADVICE_D}일이 지났습니다')
    return {'state': '있음', 'at': at, 'by': by, 'jid': jid, 'stale': bool(why), 'why': why, 'basis': {'fp': x.get('fp')}, **{k: x[k] for k in ('verdict', 'body', *ADVICE)}, 'split': x.get('split') or [], 'do': []}


def rows_of(j):
    return [{'t': norm(x.get('ticker')), 'w': x.get('pct'), **({'fit': x['fit']} if x.get('fit') else {})} for x in (j.get('target') if isinstance(j.get('target'), list) else []) if isinstance(x, dict)]


def why_of(j):
    return {norm(s.get('ticker')): s['why'] for s in (j.get('stocks') if isinstance(j.get('stocks'), list) else []) if isinstance(s, dict) and isinstance(s.get('why'), dict)}


def why_errors(t, y):
    bad = []
    g = y.get('grade') if isinstance(y.get('grade'), dict) else {}
    if any(g.get(k) not in LEVEL for k in GRADES):
        bad.append(f'{t}: 네 칸(변화·해자·실적·주가) 등급이 덜 참')
    if any(not str(y.get(k) or '').strip() for k in ('change', 'moat', 'now', 'size', 'sell')):
        bad.append(f'{t}: 이유 글이 빠짐')
    a = y.get('anti')
    if not (isinstance(a, list) and a and all(isinstance(x, dict) and x.get('q') and x.get('a') and x.get('ok') in OK for x in a)):
        bad.append(f'{t}: 반대와 그 답이 빠짐')
    return bad


def spoke(x):
    """의견을 실제로 말했나 — 글이어야 하고, 뜻이 있는 글자가 두 자는 있어야 하고, 답하지 못했다는 말로 시작하지 않아야 한다. 찬성·반대로 시작하면 뒤에 무슨 말이 나와도 의견이다. 받았는지는 글이 아니라 answered로 가린다."""
    if not isinstance(x, str) or len(re.findall(r'[가-힣A-Za-z]', x)) < 2:
        return False
    x = x.strip()
    return bool(re.match(r'(조건부 ?)?(찬성|반대|동의)', x)) or not re.search(NO_SAY, x) if len(x) <= SAY_SHORT else not re.match(r'(?:(?:현재|아직|이번에는?|네온[은이]?|아스트라[는가]?|위원[은이]?)[ ,:]*)*(?:' + NO_SAY + r')(?!한|던|는|했던)', x)


def said(c, j):
    """그 줄이 의견인가. 회의 밖에서 사람이 옮겨 적는 판단은 "찬성"이나 "반대"로 시작해야만 의견으로 센다(답을 못 받았다는 말은 끝없이 많아 하나씩 막을 수 없음). 회의의 답은 정해진 답(예·아니요·바꿈…)을 코드가 옮기므로 글만 본다."""
    v = c.get('verdict')
    return spoke(v) if j.get('meet') is not None else isinstance(v, str) and bool(re.match(r'(조건부 ?)?(찬성|반대)(?!도 | ?(?:의견)?[이은]? ?(?:없|못|모름|미정|여부))', v.strip()))


def seat_rows(j, who):
    """그 위원의 줄들. 자리(seat)와 모델(model)을 함께 보고, 두 위원의 이름이 섞인 줄은 누구의 것도 아니다 — 한 줄로 두 자리를 채우지 못하게."""
    name = {'아스트라': r'아스트라|astra|gpt', '네온': r'네온|neon|제미나이|gemini'}
    hit = lambda c, k: re.search(name[k], f"{c.get('seat')} {c.get('model')}", re.I)      # noqa: E731
    own = lambda c: re.search(name[who], str(c.get('model')), re.I) or j.get('meet') is None and who == '아스트라' and not str(c.get('model') or '').strip()      # noqa: E731 자리 이름만 네온이고 다른 모델이 답한 줄은 네온이 아님
    return [c for c in j.get('council') or [] if isinstance(c, dict) and hit(c, who) and own(c) and not re.search(r'claude|opus|sonnet|fable|클로드|오퍼스|페이블', str(c.get('model')), re.I) and not any(hit(c, k) for k in name if k != who)]


ANSWER_D = 5      # 회의 밖 판단에 쓸 수 있는 답의 나이(일)


def answered(c, j):
    """회의 밖 판단에서 답을 실제로 받았나 — 받은 때(answered)가 시각으로 적혀 있고 판단한 때(at)보다 늦지 않고 ANSWER_D일 안이어야 한다. 글의 말투로는 받았는지 다 가릴 수 없다(12/25 아스트라)."""
    try:
        t = dt.datetime.fromisoformat(c['answered'])
        return t.tzinfo is not None and dt.timedelta() <= D.ts_of(j['at']) - t <= dt.timedelta(days=ANSWER_D)
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def seats_errors(j):
    """필요한 자리의 의견이 다 있나. 기록할 때와 화면을 만들 때(앞서 기록된 추천도) 같은 검사를 한다."""
    bad = []
    who = str(j.get('judge') or '')
    if not re.search(r'fable|페이블|opus|오퍼스', who, re.I) or re.search(r'\bnot\b|아님|아닌|빠짐|불참|없', who, re.I):
        bad.append('오퍼스(2026년 말까지는 페이블)가 정한 판단이 아님')
    astra = [c for c in seat_rows(j, '아스트라') if said(c, j)]
    if not astra:
        bad.append('아스트라 의견이 없음')
    elif j.get('meet') is None and not any(answered(c, j) for c in astra):
        bad.append('아스트라의 답을 받은 때(answered)가 없거나 판단한 때와 맞지 않음')
    neon, wait = [c for c in seat_rows(j, '네온') if said(c, j)], j.get('pending')
    if j.get('meet') is not None:      # 회의의 줄은 코드가 위원이 낸 답 파일에서 옮겨 적은 것
        if wait:
            bad.append('회의에서 정한 판단은 오퍼스와 아스트라의 의견이 다 있어야 해 잠정(pending)으로 적을 수 없음')
    elif wait not in (None, WAIT_FOR):      # 회의 밖(allow)에서 넣는 판단 — 네온을 기다리는 중이면 그렇다고 적어야 하고, 그동안은 '잠정'으로만 보인다
        bad.append(f"기다리는 의견(pending)에는 '{WAIT_FOR}'만 적음")
    elif neon and wait:
        bad.append('네온의 의견이 있는데 기다리는 중(pending)이라고 적힘')
    elif not neon and not wait:
        bad.append(f"네온의 의견이 없음(아직 기다리는 중이면 pending에 '{WAIT_FOR}'을 적어 잠정으로 기록함)")
    elif neon and not any(answered(c, j) for c in neon):
        bad.append('네온의 답을 받은 때(answered)가 없거나 판단한 때와 맞지 않음')
    return bad


def purpose_errors(p):
    if any(not isinstance(i, dict) or not i.get('k') or not str(i.get('label') or '').strip() for i in p.get('items') or []):
        return ['계좌 목적 항목의 모양이 다름(k나 label이 없음)']
    have = {i.get('k') for i in p.get('items') or [] if str(i.get('v') or '').strip()}
    miss = [k for k in NEED + (() if p.get('kind') == 'us' else ('scope',)) if k not in have]
    return [f'계좌의 목적에 빈 항목이 있음({", ".join(miss)})'] if miss else []


def cash_errors(j, left, now, mk):
    """남긴 현금(100분의 1% 단위)이 석스님 기준에 맞나: 평소 0, 대세 하락 때 25~35%, 나눠 사기는 남은 몫을 언제 정할지가 있어야 함."""
    if left == 0:
        return []
    kind = j.get('cash_kind')
    if not str(j.get('cash_why') or '').strip() or kind not in CASH_KINDS:
        return ['현금을 남기는 이유(cash_why)와 종류(cash_kind)가 없음']
    if kind == '대세 하락':
        return [] if 2500 <= left <= 3500 else ['대세 하락 때 현금은 25~35%']
    day = str(j.get('rest_on') or '')
    if not re.fullmatch(r'\d{4}-\d\d-\d\d', day) or not today(mk, now) < day <= (now.date() + dt.timedelta(days=100)).isoformat():
        return ['나눠 사기는 남은 몫을 정할 날(rest_on, 100일 안)이 있어야 함']
    try:
        dt.date.fromisoformat(day)
    except ValueError:
        return ['나눠 사기의 남은 몫을 정할 날(rest_on)이 없는 날짜임']
    return [] if left <= 6000 else ['나눠 사기의 첫 몫이 너무 작음(40% 미만)']


def safe_why(safe, t):
    """IRP 안전자산으로 셀 근거 글. 모양이 다르거나 비었으면 ''(위험자산으로 셈)."""
    x = (safe if isinstance(safe, dict) else {}).get(t)
    return str((x.get('src') if isinstance(x, dict) else '') or '').strip()


def kr_errors(b, kind, safe, etfs):
    """국내 계좌가 이 비중 {코드: %}을 담아도 되나 → 막는 이유들. 새 추천, 회의의 '그대로', 화면이 모두 이 검사를 거친다."""
    bad = []
    if not etfs:
        bad.append('국내 ETF 명단을 읽지 못함')
    elif any(t not in etfs or re.search(r'레버리지|인버스|곱버스|곱하기|[2-9]\s*[X배]', etfs[t], re.I) for t in b):
        bad.append('국내 상장 ETF가 아니거나 레버리지·인버스인 상품이 있음')
    if kind == 'irp' and sum(round(w * 100) for t, w in b.items() if not safe_why(safe, t)) > 7000:
        bad.append('IRP 위험자산이 70%를 넘음(안전자산은 purpose.json의 irp_safe에 확인해 둔 상품만 셈)')
    return bad


def small_ones(bp):
    """하한에 못 미치는 종목들. 현금을 남기는 때(대세 하락, 나눠 사기)는 담는 돈 가운데의 몫으로 봄. 사시는 단위인 티커마다 본다(GOOG 5%와 GOOGL 5%는 둘 다 못 미침). bp {티커: 비중}"""
    tot = sum(bp.values())
    return sorted(t for t, w in bp.items() if w * 100 < tot * MIN_ONE - 1e-6)


def errors(j, acc, now, sp500=(), etfs=None, day=None, last=None, base=None, sold=None, own=None):
    """판단 파일 하나를 추천으로 기록해도 되나 → 막는 이유들. 하나라도 있으면 앞 추천이 그대로 남는다.
    acc 계좌(kind·items·safe), etfs {국내 ETF 코드: 이름}, day 사는 날, last 앞 추천 줄, base 이미 산 마지막 추천 줄, sold {티커: (방향, 그 매매를 한 날)}, own 지금 가진 {티커: 수량}(못 읽었으면 None)."""
    import judge_lint as JL
    import ports_council as PC
    bad = shape(j)
    if bad:
        return bad
    if base and base['rows'] is None:
        return ['앞 추천에 미리 정한 조건의 결과가 아직 없어 무엇을 줄이거나 늘리는지 정할 수 없음']
    rows, kind, day, sold = rows_of(j), acc['kind'], str(day or ''), sold or {}
    kr, mk = kind != 'us', market_of(kind)
    bp = {r['t']: round(r['w'] * 100) for r in rows}      # 1% = 100
    if len(bp) != len(rows):
        return ['같은 종목이 두 번 있음']
    if any(r['w'] <= 0 or abs(r['w'] * 100 - bp[r['t']]) > 1e-6 for r in rows):
        return ['비중이 0 이하이거나 소수 둘째 자리보다 잘게 적힘']
    left = 10000 - sum(bp.values())
    bad = purpose_errors(acc) + hold_errors(acc, own, bp) + seats_errors(j) + JL.split_check(j)
    if left < 0:
        bad.append('비중 합이 100을 넘음')
    bad += cash_errors(j, max(0, left), now, mk)
    if small := small_ones(bp):
        bad.append(f"한 종목이 {MIN_ONE}%에 못 미침({', '.join(small)}). 그만큼 담지 못할 종목은 넣지 않음")
    if any(D.is_kr(t) != kr for t in bp):
        bad.append('이 계좌에서 살 수 없는 종목이 있음')
    elif kr:
        bad += kr_errors({t: w / 100 for t, w in bp.items()}, kind, acc.get('safe'), etfs)
    else:
        bad += us_errors({t: w / 100 for t, w in bp.items()}, acc, sp500)
        co = [t for t in bp if t not in PC.ETF_LIKE | US_ETF]
        old = {r['t']: round(r['w'] * 100) for r in (base or {}).get('rows') or []}
        def one(b):      # 구글(GOOGL·GOOG)처럼 주식 종류만 다른 것은 한 회사로 합쳐서
            out = {}
            for t, w in b.items():
                out[SAME_CO.get(t, t)] = out.get(SAME_CO.get(t, t), 0) + w
            return out
        was = one(old)
        if any(w > max(MAX_ONE * 100, was.get(t, 0)) for t, w in one({t: bp[t] for t in co}).items()):
            bad.append(f'한 회사가 {MAX_ONE}%를 넘음')
    if j.get('review') is not None:
        bad += advice_errors(j['review'])
    if j.get('review_after') is not None:
        bad += [f'추천대로 산 뒤의 {e}' for e in advice_errors(j['review_after'])]
    bad += pitch_errors(j.get('pitch'))
    why = why_of(j)
    for r in rows:
        bad += why_errors(r['t'], why.get(r['t']) or {})
        if len(str(r.get('fit') or '').strip()) < 10:
            bad.append(f"{r['t']}: 이 계좌에 맞는 이유(fit)가 없음")
    f = j.get('fit') or {}
    if f.get('ok') not in FIT or not str(f.get('line') or '').strip():
        bad.append('목적에 닿는지(fit)가 없음')
    good_day = False
    try:
        dt.date.fromisoformat(day)
        if not cal_ok(day, mk):
            bad.append('그해의 휴장일 표가 없음')
        elif not is_open(day, mk):
            bad.append('사는 날(buy_day)이 장이 열리는 날이 아님')
        elif close_at(day, mk) <= now:
            bad.append('사는 날(buy_day)의 장이 이미 끝남 — 지난 가격으로 산 것처럼 적을 수 없음')
        elif close_at(day, mk) < now + dt.timedelta(hours=BUY_H):
            bad.append(f'사는 날(buy_day)의 장이 {BUY_H:g}시간 안에 끝나 주문할 시간이 모자람')
        elif between(today(mk, now), day, mk) > 10:
            bad.append('사는 날(buy_day)이 열흘 넘게 남음')
        else:
            good_day = True
            if j.get('rest_on') and str(j['rest_on']) <= day:
                bad.append('남은 몫을 정할 날(rest_on)이 사는 날보다 뒤가 아님')
    except ValueError:
        bad.append('사는 날(buy_day)이 없음')
    c = j.get('cause') or {}
    if last and (c.get('kind') not in KINDS or not str(c.get('line') or '').strip()):
        bad.append('바꾸는 이유(cause)가 없음')
    if base:
        a = {r['t']: round(r['w'] * 100) for r in base['rows']}
        for t, w in a.items():
            room = t == 'QQQM' and sum(max(0, y - a.get(x, 0)) for x, y in bp.items() if x != t) >= w - bp.get(t, 0)      # 회사로 채우고 남은 몫이라, 덜어 낸 만큼 다른 종목을 살 때만 일부를 팔 수 있음
            if 0 < bp.get(t, 0) < w and abs(bp[t] * 2 - w) > 1 and not room:
                bad.append(f'{t}: 줄일 때는 전부 또는 절반(절반이 {MIN_ONE}%에 못 미치면 전부)')
        said = j.get('wrong_before') or {}
        for t in set(a) | set(bp):
            side, was = (bp.get(t, 0) > a.get(t, 0)) - (bp.get(t, 0) < a.get(t, 0)), sold.get(t)
            if side and was and was[0] == -side and good_day and between(was[1], day, mk) <= FLIP:
                x = next((v for k, v in said.items() if norm(k) == t), None)
                if not (isinstance(x, dict) and all(len(str(x.get(k) or '').strip()) >= n for k, n in (('was', 8), ('fact', 15), ('src', 5)))):
                    bad.append(f'{t}: {FLIP}거래일 안에 뒤집으면서 처음 이유(was)·틀렸다고 드러난 사실(fact)·근거(src)를 적지 않음')
    alt = j.get('alt') or []
    if alt and last:
        bad.append('미리 적은 조건(alt)은 첫 추천에만')
    if len(alt) > 1:
        bad.append('미리 적은 조건(alt)은 하나만')
    for x in alt[:1]:
        try:
            if not (kind == 'us' and isinstance(x, dict) and x.get('test') in TESTS and num(x.get('k')) and 0 < x['k'] < 1 and is_open(x['on'], 'US') and (not day or x['on'] < day)):
                bad.append('미리 적은 조건(alt)의 모양이나 날짜가 맞지 않음')
            elif PR.us_close_kst(dt.date.fromisoformat(x['on'])) <= now:
                bad.append('미리 적은 조건(alt)의 종가가 이미 나옴')
            elif not 2500 <= 10000 - sum(bp.values()) * x['k'] <= 3500:
                bad.append('미리 적은 조건(alt)에 걸렸을 때 남는 현금은 25~35%')
        except (ValueError, TypeError, KeyError):
            bad.append('미리 적은 조건(alt)의 모양이나 날짜가 맞지 않음')
    return bad


def recent_trades(rows, alts=None):
    """한 계좌의 추천 줄들 → {티커: (1 삼 | -1 팖, 그날)} 마지막 매매. 사기 전에 대신한 추천은 매매가 아니다."""
    out, prev = {}, {}
    for r in held_rows(rows):
        w = target_of(r, alts or {}) or {x['t']: x['w'] for x in r['rows']}
        for t in set(prev) | set(w):
            d = w.get(t, 0) - prev.get(t, 0)
            if d:
                out[t] = (1 if d > 0 else -1, r['buy_day'])
        prev = w
    return out


def bought(rows, now):
    """이미 사는 날의 장이 끝난 마지막 추천 줄 — 줄이거나 뒤집는 규칙은 실제로 산 것에만 건다."""
    return next((r for r in reversed(held_rows(rows)) if close_at(r['buy_day'], r['market']) <= now), None)


def check_for(L, hub, a, P, log, now, sp=None, day=None):
    """한 계좌의 판단을 검사하는 데 드는 것들 — 기록할 때와 회의에서 미리 볼 때 같은 것으로. 견주는 상대는 새로 사는 날(day) 직전에 들고 있을 추천이다."""
    mine = [r for r in log if r['account'] == a]
    acc = {**P['accounts'][a], 'safe': P.get('irp_safe') or {}}
    own = own_qty(L, a)
    skip = unbought(L, a, mine, own, now)      # 안내가 멈춰 있어 사지 않으신 추천에는 산 것에만 거는 규칙(전부 또는 절반, 20거래일 안에 뒤집기)을 걸지 않음
    real = [r for r in held_rows(mine) if r['id'] not in skip]
    done, alts = next((r for r in reversed(real) if r['buy_day'] < day), None) if day else bought(real, now), read_alts(L, log)[0]
    if done:      # 조건에 걸려 덜 샀으면 줄인 비중을 기준으로 '전부 또는 절반'을 본다
        w = target_of(done, alts)
        done = {**done, 'rows': w and [{'t': t, 'w': x} for t, x in w.items()]}
    return {'acc': acc, 'now': now, 'own': own, 'sp500': sp if sp is not None else sp500() if acc['kind'] == 'us' else set(), 'etfs': None if acc['kind'] == 'us' else kr_etfs(hub), 'last': next((r for r in reversed(mine) if not r.get('pending')), None), 'base': done,      # 잠정은 아직 추천이 아니므로 확정이 첫 추천일 수 있음
           
            'sold': recent_trades([x for x in real if x['n'] <= done['n']], alts) if done else {}}


def sp500():
    import ports_council as PC
    return full(PC.sp500_now()) if listed((B.load(os.path.join(B.HUB, 'core', 'data', 'index_members.json'), {}) or {}).get('sp500_asof')) else set()


SPX_MIN = 480


def names_in(s):
    """명단에서 티커의 모양인 것만."""
    return {norm(t) for t in (s if isinstance(s, (list, tuple, set, frozenset)) else []) if isinstance(t, str) and re.fullmatch(r'[A-Z]{1,5}([.-][A-Z]{1,2})?', t)}


def listed(day, days=45):
    """명단을 받은 날이 너무 오래되지 않았나(지수는 석 달에 한 번 크게 바뀜)."""
    try:
        return 0 <= (B.now().date() - dt.date.fromisoformat(str(day))).days <= days
    except ValueError:
        return False


def full(s):
    """S&P 500 명단이 온전한가 — 일부만 읽혔으면 빈 것으로 돌려 멈추게 한다."""
    s = names_in(s)
    return s if len(s) > SPX_MIN else set()


KR_LIST_D = 10      # 국내 ETF 명단은 날마다 새로 받음. 명절 연휴까지는 봐 줌


def kr_etfs(hub):
    """{국내 상장 ETF 코드: 이름}"""
    d = B.load(os.path.join(hub, 'stock', 'data', 'kr_all.json'), {})
    rows = d.get('etfs') if isinstance(d, dict) and listed(str(d.get('updated'))[:10], KR_LIST_D) else None      # 묵은 명단으로 상장된 상품이라고 하지 않음
    return {str(x[0]): str(x[1]) for x in (rows if isinstance(rows, list) else []) if isinstance(x, list) and len(x) > 1}


def take_answers(L, dry=False):
    """석스님이 화면이나 대화에서 답하신 목적(answers.jsonl: {id, at, k, v, text, accounts[]})을 purpose.json에 옮긴다. 한 번의 답이 여러 계좌에 함께 들어간다 → 답까지 넣은 목적."""
    P, n = B.load(pj(L, 'purpose.json'), {}) or {}, 0
    done = P.setdefault('answered', [])
    for x in lines(L, 'answers.jsonl'):
        v, accts = str(x.get('v') or '').strip(), x.get('accounts') or []
        if not x.get('id') or x['id'] in done or not v or len(v) > 200 or not x.get('at'):
            continue
        hit = 0
        for a in accts:
            for i in (P.get('accounts') or {}).get(a, {}).get('items') or []:
                if i['k'] == x.get('k'):
                    i.update(v=v, asked=True, src={'date': str(x['at'])[:10], 'by': '석스님', 'text': str(x.get('text') or v)[:300]})
                    hit += 1
        if not hit:      # 어느 칸에도 들어가지 않은 답은 처리한 것으로 치지 않음
            continue
        done.append(x['id'])
        n += 1
    if n and not dry:
        B.write(pj(L, 'purpose.json'), P, mode=0o644)
    return P


def was_held_of(j):
    """첫 추천인데 이미 가진 계좌면, 판단이 적은 전의 비중(was) {티커: %}. 없으면 빈 것."""
    w = (j or {}).get('was')
    return {norm(t): x for t, x in w.items()} if isinstance(w, dict) and all(num(x) and 0 < x <= 100 for x in w.values()) else {}


def names_of(L):
    out = dict((B.load(os.path.join(L, 'wealth', 'screen.json'), {}) or {}).get('names') or {})
    for v in ((B.load(os.path.join(L, 'wealth', 'db', 'holdings.json'), {}) or {}).get('accounts') or {}).values():
        for h in v.get('holdings') or []:
            out.setdefault(h['ticker'], h.get('name') or h['ticker'])
    for r in read_log(L)[0]:      # 새로 담는 종목은 앞의 두 명단에 없음
        for s in (judged(L, r) or {}).get('stocks') or []:
            if isinstance(s, dict) and s.get('ticker') and s.get('name'):
                t = str(s['ticker'])
                out.setdefault(norm(t), s['name'] if t[:1].isdigit() else f"{s['name']} ({t})")
    return out | (B.load(pj(L, 'purpose.json'), {}) or {}).get('names', {})


def newest(L, a, after=''):
    """그 계좌의 비중(target)이 든 가장 새 판단 파일 → (jid, 내용) 또는 None. after(지금 추천의 판단)보다 새것만 본다. 더 새 파일이 깨져 있으면 옛것으로 넘어가지 않고 (jid, None)."""
    for f in sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', a, '*.json')), reverse=True):
        jid = f'{a}/{os.path.basename(f)}'
        if jid <= after:
            return None
        j = B.load(f)
        if not isinstance(j, dict):
            return jid, None
        if 'target' in j:
            return jid, j
    return None


SAME = ('target', 'cause', 'split', 'fit', 'cash_why', 'cash_kind', 'rest_on', 'wrong_before', 'alt', 'buy_day', 'judge', 'council', 'chair', 'confidence', 'why_all', 'review', 'pitch', 'review_after', 'heard')      # 회의 뼈대와 판단 파일이 같아야 하는 칸


def source_errors(L, a, jid, j, log, opened, kind='us', now=None):
    """이 판단이 어디서 왔나 → (막는 이유, 회의 이름 또는 None, 그 회의가 자료를 본 시각)."""
    now = now or B.now()
    if str(j.get('account') or '') != a or not jid.startswith(a + '/'):
        return ['다른 계좌의 판단 파일'], None, None
    try:
        late = D.ts_of(j['at']) > now
    except (KeyError, TypeError, ValueError):
        late = True
    if late:
        return ['판단한 때(at)가 없거나 아직 오지 않은 때임'], None, None
    if j.get('meet') is not None:
        key = str(j['meet'])
        m = next((m for m in opened if m.get('key') == key), None)
        if any(r['account'] == a and r.get('meet') == key for r in log):
            return ['이미 반영한 회의의 결정을 다시 냄'], key, None
        if not m or m.get('step') != '반영' or a not in (m.get('change') or []):
            return ['반영할 차례인 회의가 아님'], key, None
        d = B.load(pj(L, 'meet', key, f'new_{a}.json'), {}) or {}
        if not d or digest(d) != (m.get('new') or {}).get(a) or any(j.get(k) != d.get(k) for k in SAME) or why_of(j) != why_of(d):
            return ['협의체 결정과 판단 파일이 다름'], key, None
        return [], key, m.get('cut') or m['at']
    if any(a in (m.get('accounts') or []) for m in opened):
        return ['회의가 열려 있는데 회의를 거치지 않은 판단'], None, None
    ok = next((x for x in reversed(lines(L, 'allow.jsonl')) if x.get('jid') == jid and x.get('jsha') == digest(j)), None)
    if not ok:
        return ['회의를 거치지 않은 판단'], None, None
    if D.ts_of(j['at']) < now - dt.timedelta(days=3):
        return ['사흘이 지난 판단 — 새 자료로 다시 정해야 함'], None, None
    if str(j.get('buy_day') or '') > buy_day(kind, now) and len(str(ok.get('day_why') or '').strip()) < 10:
        return ['살 수 있는 첫 장보다 늦은 날을 고른 이유(--day-why)가 없음'], None, None
    if str(j.get('fp') or '') != held_now(L, a)[0]:
        return ['판단할 때 본 보유(fp)와 지금 보유가 다름 — 지금 보유로 다시 정해야 함'], None, None
    wait = next((r for r in reversed(log) if r['account'] == a), {})
    if wait.get('pending') and not j.get('pending') and not any(said(c, j) and answered(c, j) and D.ts_of(c['answered']) > D.ts_of(wait['cut'] if wait.get('allowed') else wait['logged']) for c in seat_rows(j, wait['pending'])):      # 잠정을 확정하는 답은 그 잠정을 정한 때보다 뒤에 온 것이어야 함(의견과 때를 한 줄에서 봄). 회의 밖의 잠정은 판단한 때(cut)가 정한 때
        return [f"{wait['pending']}의 답이 잠정 추천을 정한 때보다 앞섬 — 이번 추천을 보고 한 답이 아님"], None, None
    hold = ((B.load(pj(L, 'queue.json'), {}) or {}).get('items') or {}).get(f'{a}|hold') or {}
    if hold.get('state') == '대기' and ['hold', hold['sig']['vid']] not in (ok.get('saw') or []):      # 새 추천이 기록되면 앞 추천에 견준 보유 변화는 끝나므로, 읽고 정한 것만
        return ['협의체가 읽지 않은 보유 변화가 기다리고 있음'], None, None
    return [], None, j.get('at')


def waiting(L, a, at):
    """그 계좌에서 답을 기다리는 급한 소식 가운데 판단한 때(at)보다 먼저 온 것들. 뒤에 온 소식은 그 판단이 볼 수 없었으므로 넣지 않는다. at이 None이면 기다리는 것 모두."""
    try:
        t = at and D.ts_of(at)
    except (KeyError, TypeError, ValueError):
        return []
    return [e for k, e in ((B.load(pj(L, 'queue.json'), {}) or {}).get('items') or {}).items() if k.split('|')[0] == a and e['state'] == '대기' and e['when'] == 'now' and (at is None or D.ts_of(e['found']) < t)]


def same_as(j, r, alts):
    """회의 밖에서 온 판단이 지금 추천과 같은 주문인가 — 차례는 상관없고, 조건에 걸려 줄어든 뒤라면 줄인 비중과 견준다."""
    new, was = {x['t']: round(x['w'], 4) for x in rows_of(j)}, {x['t']: round(x['w'], 4) for x in r['rows']}
    alt = lambda o: [[x.get('on'), x.get('test'), x.get('k')] for x in o.get('alt') or []]   # noqa: E731
    if any((j.get(k) or None) != (r.get(k) or None) for k in ('cash_kind', 'rest_on')):
        return False
    return new == was and alt(j) == alt(r) or not j.get('alt') and new == target_of(r, alts)


def sync(L, hub, now=None, dry=False):
    """→ (더한 줄, {계좌: 막힌 이유}). 막힌 판단은 held.json에 남아 화면의 매수 안내가 멈춘다."""
    log, whole = read_log(L)
    if not whole or unsound(L, log):
        return [], {'기록': {'jid': '', 'why': ['추천 기록이나 딸린 파일이 고쳐졌거나 빠짐 — 새 추천을 더하지 않음'] + unsound(L, log)}}
    alts = read_alts(L, log)[0]
    P, new, held, opened, sp = take_answers(L, dry), [], {}, meetings(L), None      # own = 그 판단이 본 보유(회의면 회의를 연 때, 회의 밖이면 지금). 기록한 뒤의 거래를 이것에 견줌
    was_held = good(pj(L, 'held.json'), {})
    seeded = (B.load(pj(L, 'queue.json'), {}) or {}).get('items') or {} if ran(L) else None
    for a, p in (P.get('accounts') or {}).items():
        if p.get('watch'):      # 추천을 내지 않고 지켜보기만 하는 계좌
            if a in was_held:      # 멈춰 두던 이유를 잃지 않게
                held[a] = was_held[a]
            continue
        mine = [r for r in log if r['account'] == a]
        got = newest(L, a, mine[-1]['jid'] if mine else '')
        if not got:
            continue
        if seeded is not None and f'{a}|purpose' not in seeded:      # 새로 넣은 계좌는 신호의 기준부터 적은 뒤 다음 실행에서 기록함
            continue
        jid, j = got
        r = None
        try:
            bad = shape(j)
            if not bad and mine and j.get('meet') is None and same_as(j, mine[-1], alts) and not any(x.get('jid') == jid and x.get('jsha') == digest(j) for x in lines(L, 'allow.jsonl')):
                continue      # 비중이 지금 추천과 같은 판단은 새 추천이 아님. 다만 협의체가 다시 보고 그대로 두기로 해 넣은 것(allow)은 기록해야 그때 읽은 소식이 끝남
            own = own_qty(L, a)
            if not bad and own is None:      # 이때의 보유를 모르면 그 뒤에 사고파신 것을 알 수 없음
                bad = ['지금 가진 종목과 수량을 읽지 못해 기록하지 않음']
            if not bad:
                bad, meet, cut = source_errors(L, a, jid, j, log, opened, p['kind'], now)
            if not bad:
                if p['kind'] == 'us' and sp is None:
                    sp = sp500()
                t = now or B.now()      # 명단을 읽는 동안 장이 끝날 수 있어 기록하기 바로 앞의 시각으로
                day = buy_day(p['kind'], t) if meet else j.get('buy_day')
                bad = errors(j, day=day, **check_for(L, hub, a, P, log, t, sp, day))
            if not bad and meet:
                seen = next((m.get('own') or {} for m in opened if m.get('key') == meet), {}).get(a)
                if isinstance(seen, dict):      # {}는 가진 것이 없던 것
                    own = seen
                else:
                    bad = ['회의를 연 때의 보유를 읽지 못해, 회의 도중에 사고파신 것을 알 수 없어 기록하지 않음']
            if not bad:
                c = {k: v for k, v in (j.get('cause') or {'kind': '첫 추천', 'line': str(j.get('changed') or j.get('headline') or '')}).items() if k != 'meet'}
                r = {'n': len(log) + 1, 'id': f"{a}-{os.path.basename(jid)[:-5]}", 'account': a, 'logged': t.isoformat(timespec='seconds'), 'cut': D.ts_of(cut or t).isoformat(timespec='seconds'), 'jid': jid, 'jsha': digest(j),
                     'market': market_of(p['kind']), 'buy_day': day, 'rows': rows_of(j), 'cause': c, **({'meet': meet} if meet else {'allowed': True}),
                     **{k: j[k] for k in ('alt', 'cash_kind', 'rest_on', 'pending') if j.get(k)}, **({'unbought': skip} if (skip := unbought(L, a, mine, own_qty(L, a), t)) else {}), 'own': own, 'prev': log[-1]['sha'] if log else ''}
        except Exception as e:  # noqa: BLE001 한 계좌의 이상한 파일이 다른 계좌를 멈추지 않게
            bad = [f'검사하다 멈춤({type(e).__name__})']
        if bad:
            held[a] = {'jid': jid, 'why': bad}
            continue
        r['sha'] = sha(r)
        if not dry:
            B.write(pj(L, 'judged', r['id'] + '.json'), j, mode=0o644)
            B.append_jsonl(pj(L, 'log.jsonl'), r)
        log.append(r)
        new.append(r)
    if not dry and (B.load(pj(L, 'held.json'), {}) or {}) != held:
        B.write(pj(L, 'held.json'), held, mode=0o644)
    return new, held


# ───────────── 시장 신호(현금 30%) ─────────────
def averages(px):
    """[(날짜, 종가)] → {날짜: (종가, 50일선, 200일선)}"""
    c, out, hole = [x for _, x in px], {}, -1
    for i in range(len(c)):
        if not (num(c[i]) and c[i] > 0):      # 틀린 값이 든 200일은 모두 버림(그 값 자신이 맨 앞인 200일까지)
            hole = i + 1
        if not i:
            continue
        miss = between(px[i - 1][0], px[i][0], 'US') - 1      # 0 = 바로 다음 거래일. 빠진 날이 있으면 1 이상, 장이 쉰 날의 줄이면 -1
        if miss not in ((0,) if cal_ok(px[i - 1][0], 'US') and cal_ok(px[i][0], 'US') else (0, 1)):      # 휴장일 표가 없는 해는 하루 쉰 것까지 휴장으로 봄
            hole = max(hole, i)
        if i < 199 or hole > i - 199:      # 200거래일이 빠짐없이 있을 때만 셈함
            continue
        out[px[i][0]] = (c[i], sum(c[i - 49:i + 1]) / 50, sum(c[i - 199:i + 1]) / 200)
    return out


def below200(ma, day):
    """그날 종가와 50일선이 모두 200일선 아래였나. 그날 종가가 아직 없으면 None."""
    v = ma.get(day)
    return None if v is None else v[0] < v[2] and v[1] < v[2]


TESTS = {'below200': below200}


def week_ends(ma):
    """[(그 주의 마지막 거래일, 그날 값 또는 None)] — 달력의 모든 주를 차례로. 자료가 빠진 주는 None이라 앞뒤 주가 이어진 것으로 세지 않는다."""
    if not ma:
        return []
    d, end, out = dt.date.fromisoformat(min(ma)), max(ma), []
    d += dt.timedelta(days=4 - d.weekday()) if d.weekday() < 5 else dt.timedelta(days=11 - d.weekday())
    while True:
        x = d
        while not PR.us_open(x):
            x -= dt.timedelta(days=1)
        if x.isoformat() > end:
            return out
        out.append((x.isoformat(), ma.get(x.isoformat())))
        d += dt.timedelta(days=7)


def risk_off(ma):
    """주 마지막 종가로 본 현금 30% 신호의 바뀜 [(날짜, 켜짐?)] — 24·28번: 둘 다 200일선 아래로 두 주 연속이면 켜짐, 종가가 200일선 위로 두 주 연속이면 꺼짐."""
    wk, on, out = week_ends(ma), False, []
    for (_, a), (d, b) in zip(wk, wk[1:]):
        if a is None or b is None:
            continue
        if not on and all(v[0] < v[2] and v[1] < v[2] for v in (a, b)):
            on = True
            out.append((d, True))
        elif on and all(v[0] > v[2] for v in (a, b)):
            on = False
            out.append((d, False))
    return out


def under200(ma):
    """S&P 500 종가가 이틀 연속 200일선 아래로 마감한 날과 다시 이틀 연속 위로 마감한 날 [(날짜, 아래인가)]. 이틀 사이에 거래일이 빠졌으면 이어진 것으로 보지 않는다."""
    d, on, out = sorted(ma), False, []
    for x, y in zip(d, d[1:]):
        if between(x, y, 'US') != 1:
            continue
        if not on and all(ma[z][0] < ma[z][2] for z in (x, y)) or on and all(ma[z][0] > ma[z][2] for z in (x, y)):
            on = not on
            out.append((y, on))
    return out


def risk_known(ma, expect=None):
    """마지막 두 주의 값이 다 있고 자료가 멈추지 않았나(expect = 끝난 마지막 거래일). 아니면 신호는 '모름'."""
    wk = week_ends(ma)[-2:]
    return not (expect and ma and between(max(ma), expect, 'US') > 1) and len(wk) == 2 and all(v is not None for _, v in wk)


def missed(t, cut, bars, now):
    """cut 뒤에 끝난 장 가운데 그 종목의 시세(그날과 앞날)가 없어 하루 급락을 확인하지 못한 날들."""
    mk, bar, out = 'KR' if D.is_kr(t) else 'US', bars.get(t) or {}, []
    d = shift(today(mk, cut), mk, -1)
    while (n := shift(d, mk)) and close_at(n, mk) <= now:      # 장이 끝나자마자 봄. 종가가 아직 안 왔으면 올 때까지 멈춤
        if close_at(n, mk) > cut and (n not in bar or d not in bar):
            out.append(n)
        d = n
    return out


def blind(r, ctx, now, old=None):
    """이 추천을 멈춰야 할 소식이 왔는지 시세로 확인하지 못했으면 그 이유(확인했으면 ''). old = 사는 날 전이라 아직 들고 있을 앞 추천."""
    if r['market'] == 'US' and (not ctx['ma'] or max(ctx['ma']) < ctx['expect']['US'] or not risk_known(ctx['ma'], ctx['expect']['US'])):
        return 'S&P 500의 새 종가를 받지 못해 시장이 크게 꺾였는지 확인하지 못했습니다. 확인이 끝날 때까지 멈춥니다.'
    if any(missed(t, D.ts_of(r.get('cut') or r['logged']), ctx['bars'], now) for t in {x['t'] for y in (r, old) if y for x in y['rows']}):
        return '추천 종목의 새 종가를 받지 못해 크게 떨어진 종목이 있는지 확인하지 못했습니다. 확인이 끝날 때까지 멈춥니다.'
    return ''


def lost_meet(L, e):
    """회의 중이라고 적혀 있는데 그 회의가 없나."""
    return e.get('state') == '회의' and not reads(pj(L, 'meet', str(e.get('meet')), 'ask.json'))


def unpledged(L, a, now, queue=None):
    """산 이유가 깨지는 조건(pledges.py, 매시 두 번)을 제대로 재고 있지 않거나, 닿았는데 아직 회의 줄에 서지 않았으면 그 이유. 아직 잴 때가 아닌 것(상장 초기의 이동평균)과 협의체가 이미 다룬 것은 뺀다.
    queue = 회의를 기다리는 줄(queue.json의 items)."""
    import pledges as PL
    d = B.load(os.path.join(L, 'wealth', 'turn', 'pledge_state.json'), {})
    try:
        ok = d['v'] == PL.V and dt.timedelta(minutes=-5) <= now - D.ts_of(d['at']) <= dt.timedelta(hours=PLEDGE_H)
        blind_ = [x for x in d['rows'] if x.get('blind') and not x.get('handled')] + [x for x in d['bad'] if x.get('blind')]
        mine = any(a in x['accounts'] for x in blind_)
    except (KeyError, TypeError, ValueError, AttributeError):
        ok = mine = False
    touched, whole = PL.hits(L)
    queue = queue or {}
    try:      # 지금 닿아 있는데 그 계좌의 기록이 없으면 기록이 빠진 것
        whole = whole and all(any(h['id'] == x['id'] and a in h['accounts'] and not h.get('done') for h in touched) for x in d['rows'] if ok and x.get('live') and a in x['accounts'])
    except KeyError:
        whole = False
    if not ok or not whole:
        return '산 이유가 아직 맞는지 재는 일이 멈춰 있어, 다시 잴 때까지 멈춥니다.'
    if mine:
        return '산 이유가 깨졌는지 확인할 자료가 비어 있어, 확인이 끝날 때까지 멈춥니다.'
    if any(f"{a}|pledge:{x['hit']}" not in queue or lost_meet(L, queue[f"{a}|pledge:{x['hit']}"]) for x in touched if not x.get('done') and a in x['accounts']):
        return '산 이유가 깨지는 조건에 닿은 종목이 있어, 추천이 아직 맞는지 다시 보고 있습니다.'
    return ''


def settle_alts(L, log, ma, dry=False):
    """미리 적은 조건의 종가가 나오면 그 결과를 한 번만 적어 둔다 → {추천 id: 줄}. 앞의 결과가 깨졌거나 멈춤 칸이 켜졌으면 새로 적지 않는다."""
    out, whole = read_alts(L, log)
    for r in log if whole and not dry else []:
        for x in r.get('alt') or []:
            hit = TESTS[x['test']](ma, x['on'])
            if r['id'] not in out and hit is not None and cal_ok(shift(x['on'], 'US', -199), 'US'):      # 한 번 적으면 못 고치므로 200거래일 모두 휴장일 표가 있는 해일 때만
                c, m50, m200 = ma[x['on']]
                x = {'n': len(out) + 1, 'id': r['id'], 'on': x['on'], 'close': c, 'ma50': m50, 'ma200': m200, 'hit': hit, 'rule': rule_of(r), 'at': B.stamp(), 'prev': list(out.values())[-1]['sha'] if out else ''}
                out[r['id']] = {**x, 'sha': sha(x)}
                B.append_jsonl(pj(L, 'alt.jsonl'), out[r['id']])
    return out


# ───────────── 채점 ─────────────
def weights(r, alts):
    """추천 줄의 실제 비중 — 미리 적은 조건에 걸렸으면 k배(나머지는 현금). 조건의 결과가 아직 없으면 None."""
    w = {x['t']: x['w'] / 100 for x in r['rows']}
    if not r.get('alt'):
        return w
    got = alts.get(r['id'])
    if not got:
        return None
    return {t: v * r['alt'][0]['k'] for t, v in w.items()} if got['hit'] else w


def walk(evs, ticks, px, raw, fx):
    """추천 한 계좌를 날마다 따라간다. evs [(사는 날, {티커: 비중}[, 현금을 꼭 채우나])], ticks 그 시장이 열린 날들(첫 매수 앞 거래일부터), px 배당을 다시 넣은 종가, raw 그대로의 종가, fx {날: 원/달러 또는 1}.
    → {날짜: (원화 가치, {티커·현금·비용: 그날 번 돈}, {티커·현금: 비중})}. 처음 가치 = 1. 시세가 빈 날에서 멈춘다.
    filled = 추천 비중 가운데 실제로 산 만큼, want와의 차이가 아직 못 산 몫이다. fill = 남는 돈으로 추천 비중까지 채울, 바뀌지 않은 종목."""
    units, cash, out, want, filled, fill, prev, k = {}, 0.0, {}, {}, {}, set(), None, 0
    for i, d in enumerate(ticks):
        if not k and evs[0][0] > d:
            continue
        got = {}
        if d not in fx:
            return out
        if prev:
            for t, u in units.items():
                if d not in px.get(t, {}):
                    return out
                got[t] = u * (px[t][d] * fx[d] - px[t][prev] * fx[prev])
            got[CASH] = cash * (fx[d] - fx[prev])
        else:
            cash = 1 / fx[d]
        while k < len(evs) and evs[k][0] <= d:
            new = evs[k][1]
            for t in list(units):
                b = new.get(t, 0)
                if b < filled[t] - 1e-9:      # 산 것보다 줄었으면 줄인 만큼만 판다. 아직 못 산 몫은 그냥 사지 않는다
                    if d not in px.get(t, {}):
                        return out
                    u = units[t] * (1 - b / filled[t])
                    units[t] -= u
                    filled[t] = b
                    if b <= 0:
                        units.pop(t), filled.pop(t)
                    v = u * px[t][d]
                    cash += v * (1 - COST)
                    got['비용'] = got.get('비용', 0) - v * COST * fx[d]
            if evs[k][2:] == (True,) and all(d in px.get(t, {}) for t in set(units) | set(new)):
                # 대세 하락의 현금 25~35%는 비중을 줄이는 것이 목적이라, 바뀐 종목만 팔아서 모자라면 추천 비중보다 커진 종목을 큰 만큼씩 더 판다
                val = {t: u * px[t][d] for t, u in units.items()}
                nav = cash + sum(val.values())
                over = {t: max(0.0, x - nav * new.get(t, 0)) for t, x in val.items()}
                short = nav * (1 - sum(new.values())) + sum(max(0.0, nav * w - val.get(t, 0)) for t, w in new.items() if w > filled.get(t, 0) + 1e-9) - cash
                part = min(1.0, max(0.0, short) / sum(over.values())) if sum(over.values()) > 1e-12 else 0
                for t, x in over.items():
                    if x * part > 1e-12:
                        units[t] -= x * part / px[t][d]
                        cash += x * part * (1 - COST)
                        got['비용'] = got.get('비용', 0) - x * part * COST * fx[d]
            fill = {t for t in new if filled.get(t, 0) >= new[t] - 1e-9 and want.get(t) == new[t]}
            want, k = new, k + 1
        owe = [t for t in want if want[t] > filled.get(t, 0) + 1e-9]
        if owe or fill:
            before = ticks[i - 1] if i else None
            if any(d not in px.get(t, {}) for t in set(units) | set(owe)) or any(before not in raw.get(t, {}) or d not in raw[t] for t in set(owe) | fill):
                return out      # 바로 앞 거래일의 종가를 모르면 살 수 있었는지 정할 수 없음
            nav = cash + sum(u * px[t][d] for t, u in units.items())
            room = {t: max(0.0, nav * want[t] - units.get(t, 0) * px[t][d]) for t in want}
            spend = max(0.0, cash - nav * max(0.0, 1 - sum(want.values())))
            first = sum(room[t] for t in owe)
            part = min(1.0, spend / first) if first else 0
            rest = max(0.0, spend - first)
            low = sum(room[t] for t in fill)
            pay = {t: room[t] * part for t in owe} | {t: room[t] * min(1.0, rest / low) if low else 0.0 for t in fill}
            for t, v in pay.items():
                if raw[t][d] > raw[t][before] * CAP:      # 앞 종가보다 3% 넘게 오른 날은 사지 않고 다음 장에
                    continue
                if v > 1e-12:
                    units[t] = units.get(t, 0) + v * (1 - COST) / px[t][d]
                    cash -= v
                    got['비용'] = got.get('비용', 0) - v * COST * fx[d]
                filled[t] = want[t]
                fill.discard(t)
        now = {t: u * px[t][d] for t, u in units.items()} | {CASH: cash}
        out[d] = (sum(now.values()) * fx[d], got, {t: x / sum(now.values()) for t, x in now.items()})
        prev = d
    return out


def cash_said(L, a, again=False):
    """그 계좌의 현금을 석스님이 알려 주신 때와 금액 [(때, {통화: 금액})] — 없으면 빈 목록(현금을 모르는 계좌).
    cash_at은 확인한 때마다 한 번씩 센다. 확인 시각이 없는 옛 기록만 같은 금액의 되풀이를 가려낸다.
    again이면 거꾸로 되풀이된 것만 돌려준다 — 셈한 현금과 다르면 정말 그 금액인지 옮겨 적힌 것인지 모르는 때다."""
    got, confirmed = [], {}
    for p in sorted(glob.glob(os.path.join(L, 'wealth', 'db', 'daily', '*.json'))) + [os.path.join(L, 'wealth', 'db', 'holdings.json')]:
        j = B.load(p, {}) or {}
        v = (((j.get('book') or j).get('accounts') or {}).get(a)) or {}
        c = {k: float(x) for k, x in (v.get('cash') or {}).items() if num(x)}
        at = v.get('updated') or (os.path.basename(p)[:10] + 'T09:00' if 'daily' in p else None)
        if c and v.get('cash_at'):
            confirmed[D.ts_of(v['cash_at'])] = c
        elif c and at:
            got.append((D.ts_of(at), c))
    out, rep = [], []
    got = [(t, c) for t, c in got if t not in confirmed]
    got.extend(confirmed.items())
    for t, c in sorted(got, key=lambda x: x[0]):
        (rep if t not in confirmed and out and out[-1][1] == c else out).append((t, c))
    return rep if again else out


def stale_cash(said, book, t):
    """마지막으로 알려 주신 현금 뒤에 매매가 있었나 — 그러면 그 금액은 지금 현금이 아니다."""
    last = max((x for x, _ in said if x <= t), default=None)
    return last is not None and book is not None and any(last < st[0] <= t for st in book['steps'])


def logs(tot, den):
    return math.log1p(tot / den) if den > 0 and tot / den > -1 else None


def real(r, said, clk, fxs, again=(), doubt=False):
    """장부로 본 실제 계좌 → 칸마다 {i, r 수익률, g {티커: 몫}, known 현금과 판 값을 알았나, doubt 지금 현금이 맞는지 모르는 때인가, cash 원화로 본 현금, slack 몰라서 벌어질 수 있는 폭(로그)}. r은 duel.account_rows(raw=True)의 결과.
    달러로 판 돈은 달러 현금으로 남고, 달러가 모자라면 원화를 바꿔 산 것으로 본다. 현금보다 많이 샀으면 그만큼 새로 넣은 돈이다.
    알려 주신 현금이 셈과 다르면 그 차이가 지난번 확인 뒤 어느 날 들어오거나 나갔는지 모르므로, 가장 크게 어긋나는 날에 옮겼다고 볼 때의 차이를 폭으로 삼는다."""
    at = [dt.datetime.fromisoformat(k + 'T15:30').replace(tzinfo=B.KST) for k, _, _ in clk]
    cash = next((dict(c) for t, c in reversed(said) if t <= at[0]), None)
    out, span = [], []
    for i in range(1, len(r['pnl']) + 1):
        f0, f1, flow, usd, den = fxs[clk[i - 1][1]], fxs[clk[i][1]], r['flow'][i - 1], r['usd'][i - 1], r['base'][i - 1]
        got = {t: v[i - 1] for t, v in r['by'].items() if v[i - 1]}
        add, wide, known = max(0.0, flow), max(-r['lo'][i - 1], r['hi'][i - 1], 0), cash is not None
        if known:
            u, k = cash.get('USD', 0), cash.get('KRW', 0)
            den += k + u * f0
            got[CASH] = u * (f1 - f0)
            u, k = u - usd, k - (flow - usd * f1)
            if u < 0:
                u, k = 0.0, k + u * f1
            add = max(0.0, -k)
            cash = {'KRW': max(0.0, k), 'USD': u}
        den += add
        won = lambda c: c.get('KRW', 0) + c.get('USD', 0) * f1   # noqa: E731
        here = lambda xs: next((c for t, c in reversed(xs) if at[i - 1] < t <= at[i]), None)   # noqa: E731
        seen, rep, tot, slack = here(said), here(again), sum(got.values()), 0.0
        if wide:
            ends = [logs(tot + x, den) for x in (-wide, wide)]
            slack = 9.0 if None in ends + [logs(tot, den)] else max(abs(x - logs(tot, den)) for x in ends)
        span.append((tot, den, f0, wide))
        if seen is not None:
            if known and den > 0:
                delta, tail, worst = won(seen) - won(cash), 0.0, 0.0
                for x, y, _, _ in reversed(span):
                    a, b = logs(x, y), logs(x, y + delta)
                    if y <= 0:
                        continue
                    if a is None or b is None:      # 그날 이미 빠져나갔을 수는 없는 돈이면 거기서 멈춤
                        worst = max(worst, 9.0) if y + delta > 0 else worst
                        break
                    tail += b - a
                    worst = max(worst, abs(tail))
                slack += worst + abs(seen.get('USD', 0) - cash['USD']) * max(abs(f1 - f) for _, _, f, _ in span) / den      # 언제 환전했는지 모르는 달러
                if any(w for _, _, _, w in span) and abs(delta) > 0.01 * den:      # 판 값도 넣고 뺀 돈도 모르면 어림하지 않음
                    slack = 9.0
            cash, span, doubt = dict(seen), [], False
        elif rep is not None and known and abs(won(rep) - won(cash)) > 0.01 * max(den, 1):
            doubt = True
        out.append({'i': i, 'r': tot / den if den > 0 else 0.0, 'g': {t: x / den for t, x in got.items()} if den > 0 else {}, 'known': known and not (r.get('blind') or [0] * i)[i - 1], 'doubt': doubt, 'cash': won(cash) if cash is not None else 0.0, 'slack': slack})
    return out


def with_cost(steps, c):
    """첫날 사는 비용(그날 가치에 대한 몫, 0 이하)을 첫 칸에 더한다 — 추천·실제·S&P 500 모두 이 함수로. 비용을 치르기 전 가치가 100이다."""
    if not steps or not c:
        return steps
    r, g = steps[0]
    g = {t: x * (1 + c) for t, x in g.items()}
    g['비용'] = g.get('비용', 0) + c
    return [(c + r * (1 + c), g)] + steps[1:]


def steps_of(nav, ds):
    out = []
    for a, b in zip(ds, ds[1:]):
        v0 = nav[a][0]
        g = {t: x / v0 for t, x in nav[b][1].items()}
        out.append((sum(g.values()), g))
    c = nav[ds[0]][1].get('비용', 0)
    return with_cost(out, c / (nav[ds[0]][0] - c))


def chain(steps):
    """[(수익률, {티커: 몫})] → (처음이 100인 줄, {티커: 더한 몫(%p)}) — 몫을 모두 더하면 마지막 값 − 100."""
    v, by = [100.0], {}
    for r, g in steps:
        for t, x in g.items():
            by[t] = by.get(t, 0) + v[-1] * x
        v.append(v[-1] * (1 + r))
    return v, by


def drop(v):
    top, low = v[0], 0.0
    for x in v:
        top = max(top, x)
        low = min(low, x / top - 1)
    return low * 100


def lead(a, b):
    """a가 b보다 얼마나 앞섰나(로그 %). band와 같은 단위라 시장이 전체로 오르내린 것에 흔들리지 않는다."""
    return 100 * math.log((a[-1] / a[0]) / (b[-1] / b[0]))


def band(a, b):
    """우연히 벌어질 수 있는 폭(로그 %) — 두 줄의 하루 차이가 흩어진 크기 × √날 수 × 1.96. 차이가 며칠씩 이어지면 그만큼 넓힌다(Newey-West). 스무 날이 안 되면 None."""
    d = [math.log(a[i] / a[i - 1]) - math.log(b[i] / b[i - 1]) for i in range(1, len(a))]
    n = len(d)
    if n < 20:
        return None
    m = sum(d) / n
    cov = lambda k: sum((d[i] - m) * (d[i - k] - m) for i in range(k, n)) / (n - 1)   # noqa: E731
    lag = int(4 * (n / 100) ** (2 / 9))
    v = max(cov(0), cov(0) + 2 * sum((1 - k / (lag + 1)) * cov(k) for k in range(1, lag + 1)))
    return max(BAND_MIN, 196 * math.sqrt(v * n))


def perf(L, a, log, ctx):
    """추천·실제·S&P 500을 같은 칸에 놓는다. log는 이 계좌의 온전한 추천 줄들. 미국 계좌의 칸은 미국 거래일, 국내 계좌의 칸은 국내 거래일이다."""
    mk, fxs, bars, books, nm = log[0]['market'], ctx['fxs'], ctx['bars'], ctx['books'], ctx['names']
    cl = ctx['cells'][mk]
    day = (lambda c: c[1]) if mk == 'US' else (lambda c: c[0])
    evs, until = [], None
    for r in effective(log):
        w = weights(r, ctx['alts'])
        if w is None:      # 조건의 결과를 모르면 그날부터는 무엇을 샀는지 모른다 — 옛 추천을 계속 든 것으로 세지 않음
            until = r['buy_day']
            break
        evs.append((r['buy_day'], w, r.get('cash_kind') == '대세 하락'))
    rules = {'fx': '셋 다 원화로 바꿔 셉니다.', 'div': '배당은 셋 다 다시 넣은 것으로 셉니다.', 'cost': '사고판 금액의 0.1%를 비용으로 뺍니다. 세금은 셋 다 빼지 않았습니다.',
             'how': '추천은 정한 날의 종가에 산 것으로 셉니다. 그날 3% 넘게 오른 종목은 다음 거래일로 미룹니다.', 'spy_is': 'S&P 500은 이 지수를 따라가는 ETF(SPY)를 같은 날 산 것으로 셉니다.', 'need': SHORT, 'long': LONG,
             'flows': '넣었다가 다시 뺀 돈을 알려 주시지 않으면 내 계좌의 수익률에 드러나지 않습니다.'}
    wait = {'state': '시작 전', 'start': (evs[0][0] if evs else log[-1]['buy_day']), 'n': 0, 'days': [], 'rec': [], 'mine': [], 'spy': [], **rules}
    if until:
        cl = [c for c in cl if day(c) < until]
    ticks = [day(c) for c in cl]
    if not evs or evs[0][0] not in ticks[1:]:
        if evs and evs[0][0] < ctx['expect'][mk] and not until:
            wait['cut'] = '사는 날의 시세나 환율이 빠져 아직 견주지 못했습니다.'
        return wait
    names, own = {t for _, w, _ in evs for t in w}, (lambda c: c[1]) if mk == 'US' else (lambda c: c[0])
    ser = lambda t, f, key: {day(c): bars[t][key(c)][f] for c in cl if key(c) in (bars.get(t) or {})}   # noqa: E731
    fx = {day(c): fxs[c[1]] for c in cl}
    nav = walk(evs, ticks, {t: ser(t, 'a', own) for t in names}, {t: ser(t, 'c', own) for t in names}, fx if mk == 'US' else dict.fromkeys(ticks, 1.0))
    sp = walk([(evs[0][0], {'SPY': 1.0})], ticks, {'SPY': ser('SPY', 'a', lambda c: c[1])}, {'SPY': ser('SPY', 'c', lambda c: c[1])}, fx)
    i0 = ticks.index(evs[0][0])
    n = 0
    while i0 + n < len(ticks) and ticks[i0 + n] in nav and ticks[i0 + n] in sp:
        n += 1
    if not n:
        return wait
    n -= 1
    out = {'start': ticks[i0], 'buy_day': evs[0][0], 'market': mk, **rules}
    if until:
        out['cut'] = '추천에 미리 정한 조건의 결과가 아직 없어 그 앞날까지만 견줍니다.'
    # 실제 계좌 — 산 날의 가격 차이는 첫 칸 앞에서 끝나고 비용만 첫 칸에 넣는다. 한 칸 앞에서부터 따라가 현금을 맞춘다
    got, r, known, slack, doubt = [], None, False, 0.0, False
    if a not in books:
        out['mine_why'] = '장부의 매매 기록이 지금 보유와 맞지 않아 실제 수익률을 계산하지 못했습니다.'
    else:
        r, _ = D.account_rows(books[a], ctx['avgs'].get(a) or [], ctx['fills'], bars, cl[i0 - 1:i0 + n + 1], fxs, raw=True)
        said, t0 = cash_said(L, a), dt.datetime.fromisoformat(cl[i0 - 1][0] + 'T15:30').replace(tzinfo=B.KST)
        got = real(r, said, cl[i0 - 1:i0 + n + 1], fxs, cash_said(L, a, True), stale_cash(said, books[a], t0))
        if not got:
            out['mine_why'] = '보유 종목의 시세가 비어 실제 수익률을 계산하지 못했습니다.'
        elif len(got) - 1 < n:      # 셋을 모두 같은 날까지만
            n = len(got) - 1
            out['cut'] = f'보유 종목의 시세가 {ticks[i0 + n]}까지만 있어 셋 다 그날까지 견줍니다.'
        known, slack, doubt = bool(got) and all(x['known'] for x in got), 100 * sum(x['slack'] for x in got[1:]), bool(got) and (got[-1]['doubt'] or stale_cash(said, books[a], dt.datetime.fromisoformat(cl[i0 + n][0] + 'T15:30').replace(tzinfo=B.KST)))
    ds = ticks[i0:i0 + n + 1]
    (rec, rby), (spy, _) = chain(steps_of(nav, ds)), chain(steps_of(sp, ds))
    mine, mby = [], {}
    if got:
        c = got[0]['g'].get('비용', 0)
        mine, mby = chain(with_cost([(x['r'], x['g']) for x in got[1:]], c / (1 + got[0]['r'] - c)))
        e, whole = r['edge'], next((x['i'] for x in got if r['base'][x['i'] - 1] + max(0, r['flow'][x['i'] - 1]) > 0), None)
        if whole:      # 산 날의 차이는 '종가부터'라는 같은 규칙 때문에 내 수익률에 들어 있지 않고, 그 뒤 매매의 차이는 들어 있음
            start = r['base'][whole - 1] + max(0, r['flow'][whole - 1])
            out['fill'] = {'day1': round(e[0] / start * 100, 2), 'after': round(sum(e[1:]) / start * 100, 2)}
    seg = cl[i0:i0 + n + 1]
    diff, far = apart(books[a], seg, fxs, bars, [nav[d][2] for d in ds], [x['cash'] for x in got], day, nm) if got and known else (None, None)
    out.update(days=ds, rec=[round(x, 3) for x in rec], spy=[round(x, 3) for x in spy], mine=[round(x, 3) for x in mine], n=n, cash_known=known and not doubt, slack=round(slack, 2), apart=diff or [])
    out['by'] = sorted(({'t': t, 'name': nm.get(t, t), 'rec': round(rby.get(t, 0), 2), 'mine': round(mby.get(t, 0), 2), 'diff': round(rby.get(t, 0) - mby.get(t, 0), 2)}
                        for t in set(rby) | set(mby) if abs(rby.get(t, 0)) + abs(mby.get(t, 0)) >= 0.005), key=lambda x: -abs(x['diff']))
    dd = {'rec': drop(rec), 'spy': drop(spy), 'mine': drop(mine) if mine else None}
    out['dd'] = {k: x if x is None else round(x, 1) for k, x in dd.items()}
    out['won100'] = {k: round(x[-1] * 10000) for k, x in (('rec', rec), ('mine', mine), ('spy', spy)) if x}
    out['ready'] = {'short': shift(ds[0], mk, SHORT), 'long': shift(ds[0], mk, LONG)}
    wide = {'mine': band(rec, mine) if mine else None, 'spy': band(rec, spy)}
    ahead = {'mine': lead(rec, mine) if mine else None, 'spy': lead(rec, spy)}
    out['band'], out['lead'] = ({k: x if x is None else round(x, 1) for k, x in o.items()} for o in (wide, ahead))
    out['keep'] = kept_as_was(L, a, log[0]['logged'], books.get(a), seg, fxs, bars)
    out['model'] = {t: round(x * 100, 1) for t, x in sorted(nav[ds[-1]][2].items(), key=lambda y: -y[1]) if x > 0.0005}      # 추천대로 샀다면 지금의 비중(사고판 뒤 주가로 움직인 것까지)
    late = between(ds[-1], ctx['expect'][mk], mk) > 1
    if late and not out.get('cut'):
        out['cut'] = f'시세가 {ds[-1]}에서 멈춰 그날까지만 견줍니다.'
    same = n >= 1 and diff == [] and far <= 6      # 날마다 종목마다 3%p 안, 다 더해 6%p 안으로 같았을 때만
    out['state'] = '같이 가는 중' if same else '기록 짧음' if n < SHORT else '앞뒤만' if n < LONG else '판정 가능'
    out['ahead'], out['ahead_why'] = verdict(n, ahead['mine'], wide['mine'], dd, known, slack, same)
    if doubt and known and not same and n >= SHORT:
        out['ahead'], out['ahead_why'] = '모름', '사고판 뒤의 현금을 다시 알려 주시지 않아 실제 수익률을 확정하지 못했습니다.'
    if (late or until) and out['ahead'] != '모름':
        out['ahead'], out['ahead_why'] = '모름', out['cut']
    if out['ahead'].endswith('나음'):
        out['note'] = '1년 남짓의 기록으로 본 잠정 평가입니다. 3년은 지나야 실력인지 운인지 가려집니다.'
    return out


def verdict(n, ahead, wide, dd, known, slack, same):
    """추천이 내 계좌보다 어떤가 → (모름 | 비슷함 | 추천이 앞섬 | 내가 앞섬 | 추천이 나음 | 내가 나음, 모르는 이유). '나음'은 LONG이 지나고, 우연의 폭을 넘고, 더 깊이 떨어지지도 않은 때만."""
    if ahead is None:
        return '모름', '실제 수익률을 계산하지 못했습니다.'
    if same:
        return '모름', '추천대로 들고 계셔서 견줄 차이가 없습니다.'
    if not known:
        return '모름', '이 계좌의 현금을 몰라 실제 수익률을 끝까지 맞추지 못했습니다.'
    if n < SHORT or wide is None:
        return '모름', f'{SHORT}거래일이 쌓이기 전에는 앞뒤를 말하지 않습니다.'
    if abs(ahead) + slack <= wide:
        return '비슷함', ''
    if abs(ahead) - slack <= wide:      # 모르는 만큼을 이긴 쪽에 불리하게 넣어도 우연의 폭을 넘어야 함
        return ('모름', '사고판 값이나 돈을 넣고 뺀 때를 모르는 것이 있어 앞뒤가 뒤집힐 수 있습니다.') if slack > 0 else ('비슷함', '')
    won, lost = ('rec', 'mine') if ahead > 0 else ('mine', 'rec')
    return ('추천이 ' if ahead > 0 else '내가 ') + ('나음' if n >= LONG and dd[won] >= dd[lost] + slack else '앞섬'), ''


def kept_as_was(L, a, at, book, clk, fxs, bars):
    """첫 추천 직전에 들고 있던 것을 그대로 두었다면(처음 = 100). 보유나 현금을 장부로 알 수 없으면 빈 목록 — '추천에 따라 바꾼 것이 도움이 되었나'의 비교 상대."""
    t0 = D.ts_of(at)
    c = next((x for t, x in reversed(cash_said(L, a)) if t <= t0), None)
    if not book or not clk or c is None or stale_cash(cash_said(L, a), book, t0):
        return []
    q = dict(book['first'][1])
    for st in book['steps']:
        if st[0] <= t0:
            q.update({t: n for t, (_, n) in st[2].items()})

    def one(t, i, f):
        k, u, _ = clk[i]
        b = (bars.get(t) or {}).get(k if D.is_kr(t) else u)
        return b and b[f] * (1 if D.is_kr(t) else fxs[u])
    q, out = {t: n for t, n in q.items() if n > 0}, []
    for i in range(len(clk)):
        if any(not one(t, i, 'a') for t in q):
            break
        out.append(sum(n * one(t, 0, 'c') * one(t, i, 'a') / one(t, 0, 'a') for t, n in q.items()) + c.get('KRW', 0) + c.get('USD', 0) * fxs[clk[i][1]])
    return [round(100 * x / out[0], 3) for x in out] if out and out[0] > 0 else []


def apart(book, clk, fxs, bars, rec, cashes, day, nm):
    """추천과 다르게 들고 있던 때 [{t, name, side 덜 담음|더 담음, from, to(지금도면 None), avg(%p)}] — 비중 차이가 3%p를 넘은 날이 이어진 동안을 한 줄로, 그리고 날마다의 차이를 더한 것 가운데 가장 큰 것(%p). 시세가 비어 비중을 모르면 (None, None)."""
    q, steps, days = dict(book['first'][1]), list(book['steps']), []
    for (k, u, _), r, c in zip(clk, rec, cashes):
        at = dt.datetime.fromisoformat(k + 'T15:30').replace(tzinfo=B.KST)
        while steps and steps[0][0] <= at:
            q.update({t: n for t, (_, n) in steps.pop(0)[2].items()})
        v = {CASH: c}
        for t, n in q.items():
            b = (bars.get(t) or {}).get(k if D.is_kr(t) else u)
            if n > 0 and not b:
                return None, None
            if n > 0:
                v[t] = n * b['c'] * (1 if D.is_kr(t) else fxs[u])
        tot = sum(v.values())
        days.append((day((k, u, _)), {t: (v.get(t, 0) / tot if tot else 0) * 100 - r.get(t, 0) * 100 for t in set(v) | set(r)}))
    out = []
    for t in sorted({t for _, x in days for t in x}):
        run = None
        for k, x in days + [(None, {})]:
            d = x.get(t, 0)
            side = '더 담음' if d > 3 else '덜 담음' if d < -3 else None
            if run and side != run['side']:
                out.append({'t': t, 'name': nm.get(t, t), 'side': run['side'], 'from': run['days'][0], 'to': run['days'][-1] if k else None, 'avg': round(sum(run['v']) / len(run['v']), 1)})
                run = None
            if side:
                run = run or {'side': side, 'days': [], 'v': []}
                run['days'].append(k)
                run['v'].append(d)
    return sorted(out, key=lambda x: (x['to'] is not None, -abs(x['avg']))), max((sum(abs(d) for d in x.values()) / 2 for _, x in days), default=0)


# ───────────── 화면 자료 ─────────────
def cents(w):
    """{이름: %}를 소수 둘째 자리로. 추천 비중은 본래 둘째 자리까지라 적힌 그대로 나가고, 상한을 넘는 숫자로 바뀌지 않는다(한 자리로 줄이면 20%가 20.1%가 됨)."""
    return {t: round(x, 2) for t, x in w.items()}


def shares(w, k):
    """미리 적은 조건에 걸려 k배로 줄인 비중 {티커: %}. 둘째 자리 아래는 버려, 합이 정한 몫을 넘지 않게 하고 남는 끝수는 현금으로 간다."""
    return {t: math.floor(round(x * k * 100, 6)) / 100 for t, x in w.items()}


def gap(L, a, r, w, ctx, now):
    """지금 비중과 추천의 차이. 오늘 칸의 종가가 없는 종목이 있으면 계산하지 않고, 현금을 모르면 주식끼리의 비중(part)만 낸다."""
    v = (((B.load(os.path.join(L, 'wealth', 'db', 'holdings.json'), {}) or {}).get('accounts') or {}).get(a)) or {}
    us, kr, fxs, bars, nm = ctx['cells']['US'], ctx['cells']['KR'], ctx['fxs'], ctx['bars'], ctx['names']
    none = {'asof': None, 'cash': None, 'rows': []}
    if not us or not kr:
        return {**none, 'reason': '시세나 환율을 읽지 못해 지금 비중을 계산하지 못했습니다.'}
    u, k = us[-1][1], kr[-1][0]
    mk = r['market'] if r else 'US' if any(not D.is_kr(h['ticker']) for h in v.get('holdings') or []) else 'KR'
    if between(u if mk == 'US' else k, ctx['expect'][mk], mk) > 1:
        return {**none, 'asof': u if mk == 'US' else k, 'reason': '시세가 며칠 늦어 지금 비중을 계산하지 않았습니다.'}
    val, c = {}, v.get('cash') or {}
    old = bool(c) and stale_cash(cash_said(L, a), ctx['books'].get(a), now)
    c = {} if old else c
    for h in v.get('holdings') or []:
        t = h['ticker']
        b = (bars.get(t) or {}).get(k if D.is_kr(t) else u)
        if not b:
            return {**none, 'asof': k if D.is_kr(t) else u, 'reason': '오늘 시세가 빠진 종목이 있어 지금 비중을 계산하지 못했습니다.'}
        val[norm(t)] = val.get(norm(t), 0) + float(h['qty']) * b['c'] * (1 if D.is_kr(t) else fxs[u])
    if not val and not c:
        return {**none, 'reason': '보유 기록이 없습니다.'}
    cash = sum(float(x) * (fxs[u] if q == 'USD' else 1) for q, x in c.items() if q in ('KRW', 'USD'))
    tot, stock = sum(val.values()) + cash, sum(val.values())
    now_w = {t: x / tot * 100 for t, x in val.items()} if c and tot else {}
    if c and tot:
        now_w[CASH] = cash / tot * 100
    rec = {t: x * 100 for t, x in (w or {}).items()}
    if rec and sum(rec.values()) < 99.995:
        rec[CASH] = 100 - sum(rec.values())
    one = lambda x: None if x is None else round(x, 2) + 0.0   # noqa: E731 차이는 줄이기 전의 값으로 셈
    rows = [{'t': t, 'name': nm.get(t, t), 'rec': one(rec.get(t, 0)) if w else None, 'now': one(now_w.get(t, 0)) if c else None, 'part': one(val[t] / stock * 100) if val.get(t) else None,
             'diff': one(now_w.get(t, 0) - rec.get(t, 0)) if w and c else None} for t in sorted(set(rec) | set(now_w) | set(val), key=lambda t: (-rec.get(t, 0), -val.get(t, 0)))]
    if not r:
        why = ''
    elif not w:
        why = '추천에 미리 정한 조건이 있어 그날 종가가 나온 뒤에 비중을 견줍니다.'
    elif old:
        why = '사고판 뒤의 현금을 아직 몰라 주식끼리의 비중만 보여 드립니다. 남은 현금을 알려 주시면 전체 비중을 계산합니다.'
    elif not c:
        why = '이 계좌의 현금을 몰라 전체에서 차지하는 비중은 계산하지 않았습니다. 주식끼리의 비중만 보여 드립니다.'
    elif r.get('pending'):
        why = '추천이 아직 잠정이라 비중을 견주어만 보여 드립니다. 다음 회의에서 확정하기 전에는 사거나 팔지 않습니다.'
    elif close_at(r['buy_day'], r['market']) > now:
        d = dt.date.fromisoformat(r['buy_day'])
        why = f'추천은 {d.month}월 {d.day}일에 사는 것입니다. 그 전이라 지금은 비중이 다릅니다.'
    elif max((abs(x['diff']) for x in rows), default=0) <= 3:
        why = '추천과 거의 같게 들고 계십니다.'
    else:
        why = '추천과 다르게 들고 계십니다. 아래 수익률은 두 쪽을 따로 셉니다.'
    return {'asof': u if all(not D.is_kr(t) for t in val) else k, 'cash': bool(c), 'rows': rows, 'reason': why}


def cash_guess(v, book, t):
    """확인하지 않고 가정한 현금(holdings.json의 cash_guess {at, cash, why}). 가정한 뒤에 매매가 또 있었으면 쓰지 않는다. 목표 셈에만 쓰고 성적과 비중에는 쓰지 않는다."""
    g = v.get('cash_guess') or {}
    return dict(g.get('cash') or {}) if g.get('at') and not stale_cash([(D.ts_of(g['at']), {})], book, t) else None


def cash_unsaid(L, a, ctx):
    """사고판 뒤의 현금을 아직 안 알려 주셨고 가정한 값도 없는 계좌인가. 이때는 화면의 지금 값으로도 총액을 내지 않는다."""
    v = (((B.load(os.path.join(L, 'wealth', 'db', 'holdings.json'), {}) or {}).get('accounts') or {}).get(a)) or {}
    b = ctx['books'].get(a)
    return bool(v.get('cash') and stale_cash(cash_said(L, a), b, ctx['now']) and cash_guess(v, b, ctx['now']) is None)


def guessed(L, a, ctx):
    """지금 총액이 가정한 현금으로 셈한 것인가."""
    v = (((B.load(os.path.join(L, 'wealth', 'db', 'holdings.json'), {}) or {}).get('accounts') or {}).get(a)) or {}
    b = ctx['books'].get(a)
    return bool(v.get('cash') and stale_cash(cash_said(L, a), b, ctx['now']) and cash_guess(v, b, ctx['now']) is not None)


def worth(L, a, ctx):
    """계좌의 지금 총액(원). 시세나 환율이 하나라도 없으면 None. 사고판 뒤의 현금을 아직 모르면 역시 None(빼고 더하면 달성률이 낮게 나온다)."""
    v = (((B.load(os.path.join(L, 'wealth', 'db', 'holdings.json'), {}) or {}).get('accounts') or {}).get(a))
    us, kr, out = ctx['cells']['US'], ctx['cells']['KR'], 0.0
    if not v or not us or not kr:
        return None
    fx = ctx['fxs'][us[-1][1]]
    for h in v.get('holdings') or []:
        own = D.is_kr(h['ticker'])
        b = (ctx['bars'].get(h['ticker']) or {}).get(kr[-1][0] if own else us[-1][1])
        if not b:
            return None
        out += float(h['qty']) * b['c'] * (1 if own else fx)
    c = v.get('cash') or {}
    if c and stale_cash(cash_said(L, a), ctx['books'].get(a), ctx['now']):
        c = cash_guess(v, ctx['books'].get(a), ctx['now'])
        if c is None:
            return None
    return out + sum(float(x) * (fx if q == 'USD' else 1) for q, x in c.items() if q in ('KRW', 'USD'))


def goals_now(L, ctx):
    """목표까지 얼마나 왔고 해마다 몇 %가 필요한가(retire.py, JUDGE.md 23절). 셈이 안 되면 이유만."""
    import retire
    try:
        with open(pj(L, 'goals.json'), encoding='utf-8') as f:
            g = json.load(f)
        w = {a: worth(L, a, ctx) for a in [*g['plan']['accounts'], *g.get('kids_plan', {})]}
        mute = [a for a in g['plan']['accounts'] if w[a] is None and cash_unsaid(L, a, ctx)]
        return {**retire.all_of(g, {a: x and x / 1e4 for a, x in w.items()}, ctx['now'].strftime('%Y-%m'), mute), 'guess': [a for a in w if w[a] is not None and guessed(L, a, ctx)], 'asof': ctx['cells']['US'][-1][1] if ctx['cells']['US'] else None}
    except Exception as e:  # noqa: BLE001 목표 셈이 틀어져도 추천 화면은 나가게
        return {'retire': {'reason': f'목표를 셈하지 못했습니다({type(e).__name__}).'}, 'kids': {}}


def moves(prev, r, nm, alts, had={}):      # had = 첫 기록이면 그 판단이 적은, 전에 갖고 있던 비중
    a, b = (target_of(x, alts) or {y['t']: y['w'] for y in x['rows']} if x else {} for x in (prev, r))
    a = a or had
    return [{'t': t, 'name': nm.get(t, t), 'a': a.get(t, 0), 'b': b.get(t, 0)} for t in list(b) + [t for t in a if t not in b] if a.get(t, 0) != b.get(t, 0)]


def earn_days(hub, names, today):
    """담긴 종목의 다음 실적 발표일 {티커: (날짜, 장 전·장 뒤)}."""
    out = {}
    for f in ('earnings_cal.json', 'earnings_cal_ahead.json'):
        d = B.load(os.path.join(hub, 'core', 'data', f), {}) or {}
        c = d.get('cols') or []
        for x in d.get('rows') or []:
            x = dict(zip(c, x))
            t = norm(x.get('symbol'))
            if t in names and x.get('date', '') >= today and x['date'] < out.get(t, ('9',))[0]:
                out[t] = (x['date'], (d.get('hour_codes') or {}).get(x.get('hour'), '미정'))
    return out


def watch(L, hub, r, j, ctx, now):
    """이 추천을 바꿀 수 있는 다음 일정과 바꾸는 기준. 원천을 못 읽은 것은 '아직'이 아니라 '모름'."""
    out, nm, st = [], ctx['names'], B.load(pj(L, 'status.json'), {}) or {}
    if not r:
        return out
    why, held = why_of(j), [x['t'] for x in r['rows']]
    blind = any(re.match('calendar|radar|press|사실', x) for x in st.get('bad') or [])
    days = earn_days(hub, set(held), today('US', now))
    for t in held if r['market'] == 'US' else []:
        d = days.get(t)
        out.append({'date': d and d[0], 'kind': '실적', 't': t, 'what': f'{nm.get(t, t)} 실적 발표' + (f' ({d[1]})' if d and d[1] != '미정' else ''), 'line': (why.get(t) or {}).get('sell') or '',
                    'th': None, 'now': (why.get(t) or {}).get('now') or '', 'asof': r['logged'][:10], 'state': '아직' if d and not blind else '모름'})
    ma = ctx['ma']
    if ma and r['market'] == 'US':
        d = max(ma)
        c, m50, m200 = ma[d]
        sw = risk_off(ma)
        on = bool(sw and sw[-1][1])
        pct = lambda x: f"{abs(x / m200 - 1) * 100:.1f}% {'위' if x >= m200 else '아래'}"   # noqa: E731
        out.append({'date': None, 'kind': '시장 국면', 't': None, 'what': '현금을 30%로 늘리는 신호',
                    'line': 'S&P 500의 한 주 마지막 종가와 50일선이 모두 200일선 아래인 상태가 2주 이어지면 켜집니다.' if not on else 'S&P 500의 한 주 마지막 종가가 2주 연속 200일선 위로 오면 꺼지고, 주식을 다시 100%로 채웁니다.',
                    'th': '200일선', 'now': f'종가는 200일선보다 {pct(c)}, 50일선은 {pct(m50)}', 'asof': d, 'state': '모름' if not risk_known(ma, ctx['expect']['US']) else '닿음' if on else '가까움' if min(c, m50) < m200 * 1.01 else '아직'})
    elif r['market'] == 'US':
        out.append({'date': None, 'kind': '시장 국면', 't': None, 'what': '현금을 30%로 늘리는 신호', 'line': 'S&P 500 종가를 읽지 못해 확인하지 못했습니다.', 'th': '200일선', 'now': '', 'asof': None, 'state': '모름'})
    for e in (B.load(os.path.join(L, 'wealth', 'cal.json'), {}) or {}).get('events') or []:
        if e.get('kind') == 'macro' and e.get('date', '') >= now.date().isoformat():
            out.append({'date': e['date'], 'kind': '매크로', 't': None, 'what': e.get('title') or '', 'line': '숫자가 나오면 다음 회의에서 이 추천에 주는 뜻을 따집니다.', 'th': None, 'now': '', 'asof': None, 'state': '아직'})
    return sorted(out, key=lambda x: x['date'] or '9')


def context(L, hub, log, now, fetch=True, bars=None, dry=False):
    """시세·시계·장부를 한 번만 읽는다. cells = 시장마다의 칸 [(한국 날짜, 미국 거래일, 굳었나)]: 미국은 미국 거래일마다 하나(그 장이 끝난 다음 날 15:30까지의 매매를 담음), 국내는 국내 거래일마다 하나."""
    books, bad = D.load_books(L)
    for a, b in books.items():
        b['id'] = a
    names = {t for b in books.values() for t in b['first'][1]} | {t for b in books.values() for s in b['steps'] for t in s[2]} | {x['t'] for r in log for x in r['rows']} | {'SPY', 'KRW=X'}
    start = min([r['buy_day'] for r in log] + [now.date().isoformat()])
    d0 = (dt.date.fromisoformat(start) - dt.timedelta(days=10)).isoformat()
    since = (dt.date.fromisoformat(d0) - dt.timedelta(days=15)).isoformat()
    last_us = PR.last_us_session(now).isoformat()
    if bars is None:
        bars = D.load_bars(hub, names, since, fetch)
        g = PR.get_daily(['^GSPC'], since=(now.date() - dt.timedelta(days=800)).isoformat(), app='wealth-acct', allow_fetch=fetch).get('^GSPC') or []
        idx = [(b['date'], b['close']) for b in g if b.get('close') and b['date'] <= last_us]
        # 시세 창고가 비었거나 늦으면 허브가 따로 모아 둔 환율·지수로 — 둘 다 같은 원천의 확정 종가
        fx2, sp2 = D._px_raw(hub, 'FX_USDKRW') or {}, D._px_raw(hub, 'IDX_GSPC') or {}
        if fx2 and max(fx2) > max(bars.get('KRW=X') or {'': 0}):
            bars['KRW=X'] = {d: {'c': c, 'a': c, 'o': c, 'lo': c, 'hi': c} for d, c in fx2.items() if d >= since} | (bars.get('KRW=X') or {})
        if sp2:      # 한쪽에 빠진 날은 다른 쪽으로 채움
            idx = sorted(({d: c for d, c in sp2.items() if d <= last_us} | dict(idx)).items())
    else:
        idx = sorted((d, b['c']) for d, b in (bars.get('^GSPC') or {}).items() if d <= last_us)
    fxd, rate, last = {}, bars.get('KRW=X') or {}, None
    for d in sorted(set(rate) | set(bars.get('SPY') or {})):
        last = (d, rate[d]['c']) if d in rate else last
        if last and (dt.date.fromisoformat(d) - dt.date.fromisoformat(last[0])).days <= 4:
            fxd[d] = last[1]
    have = lambda u: u in fxd and u in (bars.get('SPY') or {})   # noqa: E731
    kr, us, d = [], [], shift(d0, 'US', -1)
    for c in D.clock(d0, now):
        if not c[2] or not have(c[1]):
            break
        kr.append(c)
    while (d := shift(d, 'US')) <= last_us and have(d):
        us.append(((dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat(), d, True))
    ma, kr_last = averages(idx), now.date().isoformat()
    kr_last = kr_last if is_open(kr_last, 'KR') and close_at(kr_last, 'KR') <= now else shift(kr_last, 'KR', -1)
    return {'now': now, 'books': books, 'bad': bad, 'bars': bars, 'cells': {'US': us, 'KR': kr}, 'fxs': fxd, 'ma': ma, 'expect': {'US': last_us, 'KR': kr_last}, 'alts': settle_alts(L, log, ma, dry), 'names': names_of(L), 'avgs': D.load_avgs(L),
            'fills': B.read_jsonl(os.path.join(L, 'wealth', 'db', 'fills.jsonl'))}


def meetings(L):
    """열려 있는 회의 [{key, at, accounts, signals}]."""
    out = []
    for p in sorted(glob.glob(pj(L, 'meet', '*', 'ask.json'))):
        if not os.path.exists(os.path.join(os.path.dirname(p), 'applied.json')):
            m = good(p, None)
            out.append(m if m else {'key': os.path.basename(os.path.dirname(p)), 'accounts': [], 'signals': [], 'at': B.stamp(), 'step': '읽지 못함'})
    return out


def paused(hub):
    """급히 멈춤 — 문 파일이 없거나, 읽지 못하거나, open·paused가 참·거짓으로 적혀 있지 않으면 멈춘 것으로 본다."""
    g = B.load(os.path.join(hub, 'core', 'wealth', 'acct_gate.json'))
    return not isinstance(g, dict) or g.get('paused') is not False or not isinstance(g.get('open'), bool)


BROKEN = '추천 기록이 고쳐졌거나 빠졌습니다. 확인이 끝날 때까지 추천과 매수 안내를 멈춥니다.'


def state_of(a, r, j, w, whole, off, here, held, kept, news=''):
    """추천 한 줄의 상태와 멈춘 이유 → (state, why). 상태가 '추천'이 아니면 화면은 사라는 안내를 하지 않는다."""
    last = next((x for x in reversed(kept) if x.get('account') == a and str(x.get('at')) > r['logged']), {})
    if not whole:
        return '다시 보는 중', BROKEN
    if j is None:
        return '다시 보는 중', '추천의 이유를 적은 글이 기록과 달라 확인하고 있습니다.'
    if off:
        return '보류', '추천을 잠시 멈춰 두었습니다.'
    if news == 'hold' and not here:
        return '다시 보는 중', '추천과 다르게 사고파셔서, 바뀐 보유에 맞춰 다시 보고 있습니다.'
    if here or news:
        return '다시 보는 중', '새 소식이 있어 추천이 아직 맞는지 다시 보고 있습니다.'
    if a in held:
        return '보류', '새로 정한 내용에 확인할 것이 있어 확인이 끝날 때까지 멈춥니다.'
    if last.get('held'):
        return '보류', '지난 회의에서 자료가 모자라 답을 미뤘습니다. 다시 보기 전까지 새로 사지 않습니다.'
    if w is None:
        d = dt.date.fromisoformat(r['alt'][0]['on'])
        return '조건 기다림', f'{d.month}월 {d.day}일 S&P 500 종가를 보고 한 번에 살지, 일부만 살지 정합니다.'
    return '추천', ''


def shown_before(L, now):
    """앞 화면에서 사도 된다고 보여 주기 시작한 때 {계좌: (추천 id, 때)} — 읽을 수 없거나, 멈춰 두었거나, 화면이 안내를 감출 만큼 오래됐으면 처음 보여 주는 것으로 본다."""
    out, v = {}, B.load(pj(L, 'view.json'), {})
    try:
        if now - D.ts_of(v['made']) >= dt.timedelta(hours=OLD_H):
            return out
    except (KeyError, TypeError, ValueError):
        return out
    for a, x in (v.get('accounts') if isinstance(v, dict) and isinstance(v.get('accounts'), dict) else {}).items():
        try:
            if x['rec']['stop'] is False:
                out[a] = (x['rec']['id'], D.ts_of(x['rec']['since']))
        except (KeyError, TypeError, ValueError):
            pass
    return out


def build(L, hub, now=None, fetch=True, bars=None, ctx=None, halt='', inside=None):
    """now를 주지 않으면(서버) 보여 주기 시작한 때는 시세를 다 읽은 뒤의 시각이다. ctx = 이미 읽어 둔 것, halt = 소식을 확인하지 못한 이유, inside = S&P 500 명단."""
    live, now = now is None, now or (ctx or {}).get('now') or B.now()
    P = good(pj(L, 'purpose.json'), {})
    safe, whole = read_log(L)
    off, whole = paused(hub), whole and not unsound(L, safe)
    ctx = ctx or context(L, hub, safe, now, fetch, bars, dry=off or not whole)
    shown = B.now() if live else now
    seen = shown_before(L, shown)
    past = B.load(pj(L, 'view.json'), {})
    bought_before = {a: tuple(x['bought']) for a, x in (past.get('accounts') if isinstance(past, dict) and isinstance(past.get('accounts'), dict) else {}).items() if isinstance(x, dict) and isinstance(x.get('bought'), list)}      # 앞 화면이 적은 '다 산 보유'
    can = full(inside) if inside is not None else sp500() if any(r['market'] == 'US' for r in safe) else set()
    lined = good(pj(L, 'queue.json'), {}).get('items') or {}
    etfs = kr_etfs(hub) if any(r['market'] == 'KR' for r in safe) else {}
    talk = B.load(os.path.join(hub, 'core', 'share', 'board.json'))
    talk = talk if isinstance(talk, dict) else {}
    fresh = {}
    for k, e in lined.items():
        if e.get('when') == 'now' and (e.get('state') == '대기' or lost_meet(L, e)):
            fresh.setdefault(k.split('|')[0], set()).add(k.split('|')[1])
    fresh = {a: 'hold' if x == {'hold'} else 'news' for a, x in fresh.items()}      # 아직 답하지 않은 급한 소식이 있는 계좌
    nm, held, kept, opened = ctx['names'], good(pj(L, 'held.json'), {}), lines(L, 'decisions.jsonl') if reads(pj(L, 'decisions.jsonl')) else [], meetings(L)

    def one(a, p):
        mine = [r for r in safe if r['account'] == a]
        r = mine[-1] if mine else None
        was = {x['id']: judged(L, x) for x in mine}
        j0 = was[r['id']] if r else None
        j, w = j0 or {}, weights(r, ctx['alts']) if r else None
        g = gap(L, a, r, w, ctx, now)
        here = [m for m in opened if a in (m.get('accounts') or [])]
        ch = [{'at': x['logged'], 'kind': x['cause'].get('kind'), 'cause': {k: x['cause'].get(k) or '' for k in ('line', 'num', 'src')}, 'result': '바꿈', 'status': '확정 전' if x.get('pending') else '잠정안을 확정함' if q and q.get('pending') else '반영함', 'means': x['cause'].get('means') or '',
               'moves': moves(q, x, nm, ctx['alts'], {} if q else was_held_of(was[x['id']])), 'why': (was[x['id']] or {}).get('headline') or '', 'split': (was[x['id']] or {}).get('split') or []} for q, x in zip([None] + mine, mine)]
        ch += [{'at': x['at'], 'kind': x.get('kind'), 'cause': x.get('cause') or {}, 'result': '보류' if x.get('held') else '그대로', 'status': '답을 미룸' if x.get('held') else '반영했고 그대로', 'means': x.get('means') or '', 'moves': [], 'why': x.get('why') or '', 'split': x.get('split') or []}
               for x in kept if x.get('account') == a]
        ch += [{'at': m['at'], 'kind': s.get('kind'), 'cause': {k: s.get(k) or '' for k in ('line', 'num', 'src')}, 'result': '보는 중', 'status': '아직 반영 전', 'means': '', 'moves': [], 'why': '', 'split': [], 't': nm.get(s.get('t'), s.get('t'))}
               for m in here for s in m.get('signals') or [] if a in s.get('accounts', [a])]
        rec = {'state': '준비 중', 'stop': True, 'stop_why': str(p.get('watch') or '첫 추천을 정하고 있습니다.'), **({'watch': True} if p.get('watch') else {})}
        if r and not p.get('watch'):      # 지켜보기만 하기로 한 계좌는 앞 추천이 있어도 안내하지 않음
            hit = {s.get('t') for m in here for s in m.get('signals') or [] if a in s.get('accounts', [a])}
            state, stop_why = state_of(a, r, j0, w, whole, off, here, held, kept, fresh.get(a, ''))
            why = state == '추천' and (halt or blind(r, ctx, now, bought(mine, now)) or unpledged(L, a, now, lined))
            if why:
                state, stop_why = '보류', why
            own = {x['t']: x['w'] for x in r['rows']}
            if state == '추천' and (r['market'] != market_of(p['kind']) or (us_errors(own, p, can) if r['market'] == 'US' else kr_errors(own, p['kind'], P.get('irp_safe'), etfs))):      # 명단이나 안전자산의 근거가 바뀌었으면 앞서 통과한 추천도 멈춤
                state, stop_why = '보류', '추천 종목이 이 계좌에 담을 수 있는 범위인지 확인하지 못해 확인이 끝날 때까지 멈춥니다.'
            if state == '추천' and small_ones(own):
                state, stop_why = '보류', f'한 종목에 적어도 {MIN_ONE}%를 담는 기준에 맞지 않는 종목이 있어, 다시 정할 때까지 멈춥니다.'
            if state == '추천' and (seats_errors(j) or r.get('pending') != j.get('pending')):      # 이 검사가 생기기 전에 기록된 추천도 네온의 의견 없이는 안내하지 않음
                state, stop_why = '보류', '세 자리의 의견이 다 모이지 않은 추천이라, 다시 정할 때까지 멈춥니다.'
            read = max([D.ts_of(r['logged']), *(D.ts_of(x['at']) for x in kept if x.get('account') == a and not x.get('held'))])
            if state == '추천' and now - read > dt.timedelta(days=READ_D) and not all_bought(r, w, g, held_now(L, a)[0], bought_before.get(a), now):      # 회의가 열리지 않는 동안 옛 추천이 기한 없이 남지 않게
                state, stop_why = '보류', f'이 추천을 다시 본 지 {READ_D}일이 지나, 아직 맞는지 확인할 때까지 멈춥니다.'
            since = order = None
            if state == '추천' and not r.get('pending'):      # 언제부터 사도 된다고 보여 드렸나 — 멈췄다가 풀리면 그때부터 다시 셈
                since = seen[a][1] if seen.get(a, ('',))[0] == r['id'] and seen[a][1] <= shown else shown
                d = r['buy_day']
                while close_at(d, r['market']) <= shown:      # 사는 날이 지났으면 다음에 끝나는 장으로
                    d = shift(max(d, today(r['market'], shown - dt.timedelta(days=5))), r['market'])
                if close_at(d, r['market']) < since + dt.timedelta(hours=SHOW_H):
                    state, stop_why = '보류', '이번 장이 끝나기까지 여섯 시간 반이 안 남아 이번 장에는 사지 않습니다. 장이 끝난 뒤 다시 보여 드립니다.'
                since = since.isoformat(timespec='seconds') if state == '추천' else None
                order = d if state == '추천' else None
            if state == '추천' and r.get('pending'):      # 모든 검사를 통과했지만 아직 듣지 못한 의견이 있음 — 비중과 이유는 보이고 매수 안내만 닫아 둠
                d = dt.date.fromisoformat(r['buy_day'])
                state, since, order = '잠정', None, None
                same = was_held_of(j) and target_of(r, ctx['alts']) == {t: round(x, 4) for t, x in was_held_of(j).items()}      # 지금 비중 그대로면 열 매수 안내가 없음
                stop_why = (f"페이블과 아스트라가 정한 잠정 추천입니다. 지금 비중을 그대로 두므로 {d.month}월 {d.day}일에는 거래가 없습니다. 다음 회의에서 확정합니다." if same
                            else f"페이블과 아스트라가 정한 잠정 추천입니다. 다음 회의에서 확정한 뒤 {d.month}월 {d.day}일 매수 안내를 엽니다." if close_at(r['buy_day'], r['market']) >= shown + dt.timedelta(hours=SHOW_H)
                            else '아직 확정하지 않은 추천입니다. 다음 회의에서 확정하기 전에는 사지 않습니다.')
            y = why_of(j)
            prev = next((target_of(x, ctx['alts']) for x in reversed(held_rows(mine)) if x['n'] < r['n'] and x['buy_day'] < r['buy_day']), None)
            qty, share = own_qty(L, a), {x['t']: x['now'] for x in g['rows']}
            loud = SG.tone([(t, SG.side((w.get(t) or 0) * 100, None if prev is None else prev.get(t, 0), share.get(t), (r.get('own') or qty).get(t, 0) if r.get('own') != {} else 0, qty.get(t, 0))) for t in sorted({*w, *qty} - {CASH}) if qty.get(t) or not had_since(L, a, r['logged'], t)], talk, ctx['expect']['US']) if state == '추천' and r['market'] == 'US' and w and qty is not None else {}      # 멈췄거나 잠정이면, 또 추천을 정한 뒤 사셨다가 다 파셨으면 사라는 말에 힘을 싣지 않음
            pct = {x['t']: (w or {}).get(x['t'], x['w'] / 100) * 100 for x in r['rows']}
            if r.get('alt') and ctx['alts'].get(r['id'], {}).get('hit'):
                pct = shares(own, r['alt'][0]['k'])
            pct = cents(pct | {CASH: max(0.0, 100 - sum(pct.values()))})
            rows = [{'t': x['t'], 'name': nm.get(x['t'], x['t']), 'w': pct[x['t']], 'fit': x.get('fit') or '', 'hit': x['t'] in hit} for x in r['rows']]
            days = [x for x in watch(L, hub, r, j, ctx, now) if x['date'] and x['kind'] == '실적']
            alt = [{**x, 'state': '기다림' if w is None else '걸림' if ctx['alts'][r['id']]['hit'] else '안 걸림', 'rows': [{'t': t, 'w': y} for t, y in shares(own, x['k']).items()]} for x in r.get('alt') or []]
            rec = {'state': state, 'stop': state != '추천', 'stop_why': stop_why, 'since': since, 'id': r['id'], 'jid': r['jid'], 'at': r['logged'], 'date': r['logged'][:10], 'buy_day': r['buy_day'], 'order_day': order, 'order_close': close_at(order, r['market']).isoformat(timespec='seconds') if order else None, 'conf': j.get('confidence'), 'headline': j.get('headline') or '', 'pitch': j.get('pitch'),
                   'fit': j.get('fit') or {'ok': '모름', 'line': ''}, 'rows': rows, 'tone': loud, 'cash': pct[CASH], 'tentative': w is None, 'why': {'tickers': y, 'all': j.get('why_all') or []}, 'split': j.get('split') or [], 'heard': j.get('heard') or [],
                   'unasked': [x.get('label') or x['k'] for x in p.get('items') or [] if x.get('k') in MUST and not x.get('asked')] + [k for k in NEED + (() if p['kind'] == 'us' else ('scope',)) if k not in {x.get('k') for x in p.get('items') or []}], 'alt': alt, 'next': {'date': days[0]['date'], 'what': days[0]['what']} if days else None}
        jid = r['jid'] if r else (sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', a, '*.json'))) or [''])[-1].replace(os.path.join(L, 'wealth', 'judgments', ''), '')
        day = re.search(r'/(\d{4})(\d\d)(\d\d)', jid)      # 모든 탭이 함께 읽을 판단 한 건 — 추천이 있으면 추천이 된 판단, 없으면 가장 새 판단
        fp = held_now(L, a)[0]
        done = all_bought(r, w, g, fp, bought_before.get(a), now) and rec['state'] == '추천'
        kept_done = done or bool(r and fp) and bought_before.get(a) == (r['id'], fp)
        x = {'judged': {'jid': jid or None, 'date': '-'.join(day.groups()) if day else None}, 'purpose': {k: p.get(k) for k in ('line', 'items')}, 'rec': rec, 'gap': g, **({'bought': [r['id'], fp]} if kept_done else {}), 'advice': advice(L, hub, a, kept, now, mine, done), 'changes': sorted(ch, key=lambda x: x['at'], reverse=True)[:40],
                  'watch': watch(L, hub, r, j, ctx, now), 'perf': perf(L, a, mine, ctx) if mine else {'state': '시작 전', 'start': None, 'n': 0, 'days': [], 'rec': [], 'mine': [], 'spy': []}}
        return quiet(x) if rec['stop'] and rec['state'] != '잠정' else x
    out, wrong = {}, []
    for a, p in (P.get('accounts') or {}).items():
        try:
            for _ in range(3):      # 만드는 사이에 장부가 바뀌면 옛 비중과 새 지문이 섞이므로 처음부터 다시
                was = holdings_mark(L)
                out[a] = one(a, p)
                if was and holdings_mark(L) == was:
                    break
            else:
                raise RuntimeError('보유 장부를 읽지 못하거나 계속 바뀜')
        except Exception as e:  # noqa: BLE001 한 계좌의 이상한 자료가 다른 계좌의 화면을 멈추지 않게
            wrong.append(f'{a}: {type(e).__name__}')
            out[a] = {'judged': {'jid': None, 'date': None}, 'purpose': {'line': (p or {}).get('line') if isinstance(p, dict) else '', 'items': []}, 'rec': {'state': '보류', 'stop': True, 'stop_why': '이 계좌의 자료를 만들지 못해 확인하고 있습니다.'},
                      'gap': {'asof': None, 'cash': None, 'rows': [], 'reason': '이 계좌의 자료를 만들지 못했습니다.'}, 'changes': [], 'watch': [], 'perf': {'state': '시작 전', 'start': None, 'n': 0, 'days': [], 'rec': [], 'mine': [], 'spy': []}}
    return {'v': 2, 'made': B.stamp(now), 'accounts': out, **({'goals': goals_now(L, ctx)} if os.path.exists(pj(L, 'goals.json')) else {}), **({'wrong': wrong} if wrong else {}), **({} if whole else {'broken': BROKEN})}


def stop_view(p, why, now):
    """새 화면을 만들지 못했을 때 — 앞 화면의 매수 안내를 모두 멈춘 것으로 바꿔 적는다."""
    v = B.load(p, {})
    v = v if isinstance(v, dict) and isinstance(v.get('accounts'), dict) else {'v': 2, 'accounts': {}}
    for a, x in v['accounts'].items():
        if isinstance(x, dict):
            x = v['accounts'][a] = quiet(x)
            x['rec'].update(state='보류', stop=True, stop_why=why, since=None, order_day=None, order_close=None)
            if isinstance(x.get('advice'), dict) and x['advice'].get('state') == '있음':
                x['advice'] = {**x['advice'], 'stale': True, 'do': [], 'why': [*(x['advice']['why'] if isinstance(x['advice'].get('why'), list) else []), '새 화면을 만들지 못했습니다']}
    B.write(p, {**v, 'made': B.stamp(now), 'broken': why}, mode=0o644)


def save_view(p, v):
    """달라졌으면 적고, 같아도 두 시간에 한 번은 만든 때(made)를 새로 적는다 — 화면이 made가 오래된 것을 보고 서버가 멈춘 줄 알게."""
    old = B.load(p, {}) or {}
    try:
        aged = D.ts_of(v['made']) - D.ts_of(old['made']) >= dt.timedelta(hours=2)
    except (KeyError, TypeError, ValueError):
        aged = True
    if aged or {**old, 'made': 0} != {**v, 'made': 0}:
        B.write(p, v, mode=0o644)


def save_goals(L, hub, p, now=None, fetch=True, ctx=None):
    """추천 엔진이 쉬는 동안 목표 셈만 새로 적는다. 추천 칸과 만든 때(made)는 그대로 둔다: 화면이 그 때를 보고 오래된 매수 안내를 계속 감춘다."""
    v = B.load(p, None)
    if not isinstance(v, dict) or not isinstance(v.get('accounts'), dict) or not os.path.exists(pj(L, 'goals.json')):
        return None
    now = now or B.now()
    g = goals_now(L, ctx or context(L, hub, read_log(L)[0], now, fetch, None, dry=True))
    if g != v.get('goals'):
        B.write(p, {**v, 'goals': g}, mode=0o644)
    return g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['sync', 'build', 'check', 'allow', 'waiting', 'goals'])
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--out')
    ap.add_argument('--jid')
    ap.add_argument('--why', default='')
    ap.add_argument('--day-why', default='', help='살 수 있는 첫 장보다 늦은 날을 고른 이유')
    ap.add_argument('--saw', default='', help='협의체가 실제로 읽은 급한 소식(쉼표로). 읽을 때 waiting이 보여 준 이름@번호 그대로. 하나도 안 읽었으면 none')
    ap.add_argument('--account', help='waiting: 이 계좌에서 기다리는 급한 소식')
    ap.add_argument('--saw-why', default='', help='협의체가 그 소식을 보고 정했다는 근거')
    ap.add_argument('--no-fetch', action='store_true')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    L, hub = os.path.realpath(a.ledger), os.path.realpath(a.hub)
    if a.cmd == 'check':
        log, whole = read_log(L)
        bad = unsound(L, log)
        print(f'추천 기록: 온전한 줄 {len(log)} · ' + ('온전함' if whole else '그 뒤가 고쳐졌거나 빠짐, 또는 깃의 앞 판과 다름') + (f" · 깨진 파일 {', '.join(bad)}" if bad else ''))
        sys.exit(not whole or bool(bad))
    tag = lambda e: f"{e['sig']['key']}@{e['sig']['vid']}"   # noqa: E731
    if a.cmd == 'waiting':      # 협의체 자료에 이 목록을 그대로 붙이고, 정한 뒤 allow --saw에 그대로 적음
        for e in waiting(L, a.account, None):
            print(f"{tag(e)}: {e['sig']['line']} {e['sig'].get('num') or ''}".rstrip())
        return
    with lock(L):
        if a.cmd == 'allow':
            j = B.load(os.path.join(L, 'wealth', 'judgments', a.jid or ''))
            if not isinstance(j, dict) or shape(j) or len(a.why.strip()) < 10 or str(j.get('account')) != (a.jid or '').split('/')[0]:
                sys.exit('그 계좌의 읽을 수 있는 판단 파일(--jid 계좌/파일.json)과 어느 협의체가 왜 정했는지(--why)가 있어야 함')
            if any(r['jid'] == a.jid and r['jsha'] != digest(j) for r in read_log(L)[0]):      # 같은 내용에 읽은 소식(saw)만 더하는 것은 됨
                sys.exit('이미 추천으로 기록된 판단 파일임. 고친 내용은 새 이름의 파일로 써서 다시 넣어야 읽힘')
            if any(r['account'] == j['account'] and r['jid'] > a.jid for r in read_log(L)[0]):
                sys.exit('이 계좌에는 이보다 뒤의 이름으로 기록된 추천이 있어 읽히지 않음. 지금 시각의 이름(연월일-시분)으로 써서 다시 넣어야 함')
            wait = waiting(L, str(j['account']), j.get('at'))
            saw = {x.strip() for x in a.saw.split(',') if x.strip()} - {'none'}
            if wait and not a.saw.strip() or saw - {tag(e) for e in wait} or saw and len(a.saw_why.strip()) < 10:
                sys.exit('협의체가 실제로 읽은 급한 소식을 이름@번호로 --saw에(그 뒤 같은 이름으로 새 소식이 왔으면 번호가 달라 막힘. 새 소식은 다시 읽고 정함), 근거를 --saw-why에 적음(읽지 않은 소식은 계속 기다리고 매수 안내도 멈춰 있음. 하나도 안 읽었으면 --saw none). 기다리는 소식:\n' + '\n'.join(f"  {tag(e)}: {e['sig']['line']}" for e in wait))
            if a.dry:
                print('이 판단 한 장은 넣을 수 있음(--dry라 적지 않음)')
                return
            B.append_jsonl(pj(L, 'allow.jsonl'), {'jid': a.jid, 'jsha': digest(j), 'why': a.why, **({'saw': [[e['sig']['key'], e['sig']['vid']] for e in wait if tag(e) in saw], 'saw_why': a.saw_why} if saw else {}), **({'day_why': a.day_why} if a.day_why else {}), 'at': B.stamp()})
            print('이 판단 한 장을 기록할 수 있게 함. 내용이 바뀌면 다시 해야 함')
        elif a.cmd == 'goals':
            g = save_goals(L, hub, a.out or pj(L, 'view.json'), fetch=not a.no_fetch)
            print('목표 셈: ' + ('적을 자료 없음' if g is None else f"은퇴 {'셈함' if (g.get('retire') or {}).get('pool') else '총액은 화면이 셈함'} · 기준 {g.get('asof')}"))
        elif a.cmd == 'sync':
            if paused(hub):
                sys.exit('멈춤 칸(acct_gate.json paused)이 켜져 있음')
            new, held = sync(L, hub, dry=a.dry)
            print(f'추천 기록: 더함 {len(new)} · 막힘 {len(held)}')
            for x in held.values() if a.dry else []:
                print('  ' + ' / '.join(x['why']))
        else:
            if a.out and os.path.commonpath([os.path.realpath(a.out), os.path.realpath(hub)]) == os.path.realpath(hub):
                sys.exit('추천 자료에는 보유와 비중이 있어 공개 허브 안에는 쓰지 않음')
            v = build(L, hub, fetch=not a.no_fetch)
            p = a.out or pj(L, 'view.json')
            save_view(p, v)
            print(f"계좌별 추천 자료: 계좌 {len(v['accounts'])} · 추천 있음 {sum(x['rec']['state'] != '준비 중' for x in v['accounts'].values())}")


if __name__ == '__main__':
    main()
