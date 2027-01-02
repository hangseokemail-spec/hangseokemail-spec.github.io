#!/usr/bin/env python3
"""Claude API 공용 통로 (주문 O-hq-API이관, 2026-12-08 석스님 "api 쓸 수 있는 것들은 적극 활용해서 채팅 토큰 여력 확보 및 퀄리티 유지").

서버에서 Claude API(Messages)를 부르는 모든 일은 이 파일로만 부른다. 하는 일:
  ① 모델은 core/models/roles.json 등급(top·judge·work·fast)으로만 — call()에 등급 이름을 주면 지금 모델로 바꾼다(옛 id는 replaced로).
  ⓪ 예산판 core/agents/api_budget.json을 호출마다 읽는다(키 순서·상한, 칸 bucket 상한·등급, 날짜 비례 20% 넘으면 judge→work, 칸 상한이면 그 칸만 멈춤·ask는 work로).
  ② 키 나눔 — 그달 A 키(ANTHROPIC_API_KEY) 180달러까지 → B 키(ANTHROPIC_API_KEY_B) 180달러까지 → 둘 다 넘으면 멈추고 hq 편지.
     남은 40달러(합계 400까지)는 급한 몫(urgent=True)만. 키가 크레딧·한도 오류를 내면 그 호출은 다른 키로 넘긴다.
  ③ 급하지 않은 일은 batch()(Message Batches, 반값), 같은 지시문은 프롬프트 캐싱(system 끝·(글, True) 블록에 cache_control).
  ④ 호출마다 장부 한 줄: core/ops/ask/ledger/<YYYY-MM>.jsonl {at, app, job, label, model, key(A|B), batch, in, out, cw, cr, usd}
     — ask_usage.py가 앱별 표와 키별 합계를 만든다. 질문·답 내용은 장부에 쓰지 않는다.
  ⑤ 경보: 하루 15달러·달 350달러 넘으면 core/signal/hq/inbox/ 편지(급함: 즉시), 같은 경보는 하루·한 달 한 번.
  ⑥ 키 값은 출력·기록·커밋 어디에도 쓰지 않는다(장부에는 'A'·'B' 이름만).

쓰는 법(파이썬):
  sys.path.insert(0, '<허브>/core/tools'); import claude_api as CA
  m = CA.Meter('radar', 'api-card', target='NVDA')       # 앱·일
  txt = CA.call(m, '추출', 'work', [SYSTEM], [(묶음, True), '질문'], max_tokens=8000)
  out = CA.batch(m, [(cid, label, 'work', [SYSTEM], [블록], 4000), ...])   # {cid: 글 또는 None}
  CA.ask('radar', 'monthly', 'work', SYSTEM, USER)          # 한 번 부르고 글만
  배치표(core/agents/routing.json, 12/9 B): p = CA.route('digest_classify', 카드id) → p['seats']에 claude_api가 있으면 이 통로,
  아니면 그 자리(제미나이 등 — 일감 통로 req에 "job")로. CA.call(m, 라벨, None, …, job='digest_classify', key=카드id)는 배치표의
  claude_api 등급으로 부르고 장부에 rjob·slot을 남긴다(성적표 core/tools/routing_review.py가 job×자리로 묶음).
쓰는 법(명령):
  python3 core/tools/claude_api.py status        # 이번 달 키별·오늘 합계, 다음 호출이 쓸 키
  python3 core/tools/claude_api.py held <앱/일>   # 이번 달 쉬는 일이면 끝 코드 0(서버 skip_if에 쓴다)
  python3 core/tools/claude_api.py ping [등급]    # 아주 짧은 시험 호출(기본 fast, 1센트 안)
"""
import datetime as dt, glob, http.client, json, os, random, re, ssl, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
API = os.environ.get('ANTHROPIC_BASE_URL', 'https://api.anthropic.com').rstrip('/')
VER = '2023-06-01'
KST = dt.timezone(dt.timedelta(hours=9))
LEDGER = os.path.join(HUB, 'core', 'ops', 'ask', 'ledger')
INBOX = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox')
# 서버 AI 통로(core/ai_gate). ANTHROPIC_BASE_URL이 통로면 키 고르기와 장부는 통로가 맡는다. 통로 장부의 클로드 몫은 여기 합계에 더한다
GATED = API.startswith('http://127.0.0.1:')
GATE_LEDGER = os.path.join(os.environ.get('GATE_STATE') or '/srv/seoks/state/ai-gate', 'ledger')
# 다른 저장소에서 도는 서버 작업(fin-read 등)은 실행기의 허브 사본에 든 이 파일을 부른다. 그 사본에 적은 줄은 커밋되지 않고
# 다음에 받을 때 지워져 상한이 그 돈을 못 셌다(1/2 확인). 그런 줄은 여기에 두고, 합계를 낼 때 함께 읽는다
SIDE_LEDGER = os.path.join(os.environ.get('RUNNER_ROOT') or '/srv/seoks', 'state', 'api-ledger')

# 키 나눔(12/8 21:54 석스님 — 두 키 각 200달러, 월 400달러)
KEYS = (('A', 'ANTHROPIC_API_KEY'), ('B', 'ANTHROPIC_API_KEY_B'))
KEY_CAP = {'A': 180.0, 'B': 180.0}
KEY_HARD = {'A': 200.0, 'B': 200.0}   # 키마다 진짜 한도 — 급한 몫도 이 위로는 안 씀
MONTH_TOTAL = 400.0          # 180 + 180 + 급한 몫 예비 40
DAY_ALERT, MONTH_ALERT = 15.0, 350.0   # hq.md 공통 규칙 그대로

# 백만 토큰당 달러(chart/tools/claude_api.py와 같은 표 — roles.json prices가 있으면 더함). 배치는 절반.
PRICES = {
    'claude-fable-5-2': {'in': 10.0, 'out': 50.0, 'cw': 12.5, 'cr': 1.0},
    'claude-opus-5-6': {'in': 4.0, 'out': 20.0, 'cw': 5.0, 'cr': 0.2},
    'claude-opus-5-5': {'in': 4.0, 'out': 20.0, 'cw': 5.0, 'cr': 0.2},
    'claude-sonnet-5-6': {'in': 2.0, 'out': 10.0, 'cw': 2.5, 'cr': 0.1},
    'claude-sonnet-5-5': {'in': 2.0, 'out': 10.0, 'cw': 2.5, 'cr': 0.1},
    'claude-haiku-5-5': {'in': 0.1, 'out': 0.5, 'cw': 0.125, 'cr': 0.01},
}
FALLBACK = {'top': 'claude-fable-5-2', 'judge': 'claude-opus-5-6', 'work': 'claude-sonnet-5-6', 'fast': 'claude-haiku-5-5'}


BUDGET = os.path.join(HUB, 'core', 'agents', 'api_budget.json')


def budget():
    """전략실 예산판 core/agents/api_budget.json(12/8 22:05 석스님 '너가 컨트롤') — 호출마다 다시 읽어 숫자를 바로 적용.
    키 순서·상한, 달 합계, 경보, 칸(bucket)별 상한·등급. 파일이 없거나 깨지면 이 파일 맨 위 기본값."""
    global KEYS, MONTH_TOTAL, DAY_ALERT, MONTH_ALERT
    try:
        b = json.load(open(BUDGET, encoding='utf-8'))
    except Exception:
        return {}
    ks = [(chr(ord('A') + i), k['env'], float(k.get('cap_usd') or 0)) for i, k in enumerate(b.get('keys') or []) if k.get('env')]
    if ks:
        KEYS = tuple((n, e) for n, e, _ in ks)
        for n, _, c in ks:
            KEY_CAP[n] = c
            KEY_HARD.setdefault(n, 200.0)
        for n, c in (lean(b).get('key_cap_usd') or {}).items():   # 그 달만 다른 몫 — 나머지는 꼭 필요한 일(essential)에 남김
            if n in KEY_CAP:
                KEY_CAP[n] = float(c)
    MONTH_TOTAL = float(b.get('month_usd') or MONTH_TOTAL)
    al = b.get('alarm') or {}
    DAY_ALERT, MONTH_ALERT = float(al.get('day_usd') or DAY_ALERT), float(al.get('month_usd') or MONTH_ALERT)
    return b


def lean(b=None):
    """예산판 lean 칸 — 그 달에만 걸리는 아끼기 규칙({'2026-12': {...}}). 달이 바뀌면 저절로 풀린다. 없으면 {}."""
    b = budget() if b is None else b
    return (b.get('lean') or {}).get(now().strftime('%Y-%m')) or {}


def held(name, b=None):
    """이번 달 쉬는 일인가 — name은 '앱/일'(예 'hq/role-trial', 메우기는 'radar/qa-deep:backlog')."""
    return name in (lean(b).get('hold') or {})


def bucket_spent(bucket, month=None):
    return round(sum(float(r.get('usd') or 0) for r in rows(month) if r.get('bucket') == bucket), 4)


def live_keys():
    """지금 쓸 수 있는 키 수 — 열쇠 확인(core/ops/keyhealth.json)에서 'ok'이거나 막힘이 풀릴 때(until)가 지난 것. 기록이 없으면 1."""
    try:
        k = json.load(open(os.path.join(HUB, 'core', 'ops', 'keyhealth.json'), encoding='utf-8'))['keys']
    except Exception:
        return 1
    n = 0
    for _, env in KEYS:
        r = k.get(env) or {}
        until = r.get('until')
        if r.get('status') == 'ok' or (r.get('status') == 'blocked' and until and dt.datetime.fromisoformat(until) <= now()):
            n += 1
    return n


def group_stop(b, bk):
    """묶음(groups_usd) 상한과 min_keys. 멈춰야 하면 까닭, 아니면 None."""
    if bk.get('min_keys') and live_keys() < bk['min_keys']:
        return f"살아 있는 키가 {bk['min_keys']}개가 아님"
    g = (b.get('groups_usd') or {}).get(bk.get('group'))
    if not g:
        return None
    caps = g['cap_by_keys']
    cap = float(caps['2' if live_keys() >= 2 else '1'])
    names = {n for n, v in b['buckets_usd'].items() if v.get('group') == bk['group']}
    used = sum(float(r.get('usd') or 0) for r in rows() if r.get('bucket') in names)
    return f"묶음 {bk['group']} 상한 ${cap:.0f}에 닿음(${used:.2f})" if used >= cap else None


def _pace_over(b, s):
    """그달 사용이 날짜 비례 예산보다 20% 넘게 앞섰나."""
    t = now()
    nxt = (t.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    days = (nxt - t.replace(day=1)).days
    plan = float(b.get('month_usd') or MONTH_TOTAL) * t.day / days
    return s['total'] > plan * 1.2, plan


def plan_call(model, bucket):
    """(모델 id, 메모) — 예산판 규칙을 적용. 칸 상한에 닿으면 BudgetStop(질문하기 ask는 work로 낮추고 계속)."""
    b = budget()
    bk = (b.get('buckets_usd') or {}).get(bucket) if bucket else None
    if model is None:
        model = (bk or {}).get('tier') or 'work'
    if model == 'top' or tier(model) == tier('top'):
        model = 'judge'   # 규칙: top은 API로 쓰지 않음(전략실 허락 줄이 생기면 풀기)
    note = ''
    day = now().strftime('%Y-%m-%d')
    if bk:
        why = group_stop(b, bk)
        if why:
            if bk.get('min_keys') is None:
                _letter(f"묶음상한-{bk['group']}", [why + ' — 이 묶음만 다음 달까지 멈춤'], f"group:{bk['group']}:{day}")
            raise BudgetStop(f'칸 {bucket}: {why}')
        used, cap = bucket_spent(bucket), float(bk.get('cap') or 0)
        if cap and used >= cap:
            if bucket == 'ask':
                model, note = 'work', f'칸 {bucket} 상한 — work로 낮춤'
                _letter(f'칸상한-{bucket}', [f'칸 {bucket} 이번 달 ${used:.2f} ≥ 상한 ${cap:.0f} — 질문하기라 멈추지 않고 work 등급으로 낮춤'], f'bucket:{bucket}:{day}')
            else:
                _letter(f'칸상한-{bucket}', [f'칸 {bucket}({bk.get("what", "")}) 이번 달 ${used:.2f} ≥ 상한 ${cap:.0f} — 이 칸만 멈춤',
                                          '다른 칸에서 끌어 쓰지 않음 — 옮기려면 core/agents/api_budget.json'], f'bucket:{bucket}:{day}')
                raise BudgetStop(f'칸 {bucket} 상한 ${cap:.0f}에 닿음(${used:.2f})')
    if b and tier(model) == tier('judge') and not (bk or {}).get('keep_tier'):
        over, plan = _pace_over(b, spent())
        if over:
            model, note = 'work', '날짜 비례 예산 20% 넘게 앞섬 — judge를 work로'
            _letter('속도경보', [f'이번 달 사용이 날짜 비례 예산 ${plan:.2f}보다 20% 넘게 앞섬 — judge 호출을 work로 낮추는 중, 새 이관 멈춤'], 'pace:' + day)
    return tier(model), note


class BudgetStop(RuntimeError):
    """이번 달 키 몫을 다 써서 멈춤(부른 쪽은 일을 미루거나 세션 길로)."""


def now():
    return dt.datetime.now(KST)


# ───────────────────────── 등급 ─────────────────────────
def _roles():
    try:
        r = json.load(open(os.path.join(HUB, 'core', 'models', 'roles.json'), encoding='utf-8'))
    except Exception:
        return {}
    for k, v in (r.get('prices') or {}).items():
        if isinstance(v, dict):
            PRICES[k] = {x: float(v.get(x, 0)) for x in ('in', 'out', 'cw', 'cr')}
    return r


def tier(name_or_model):
    """'work' 같은 등급 이름 → 지금 모델 id. 모델 id를 주면 replaced(옛 id → 등급)만 적용해 돌려준다."""
    r = _roles()
    tiers, rep = r.get('tiers') or {}, r.get('replaced') or {}
    x = name_or_model
    if x in FALLBACK:
        return (tiers.get(x) or {}).get('model') or FALLBACK[x]
    if x in rep:
        return (tiers.get(rep[x]) or {}).get('model') or x
    return x


# ───────────────────────── 장부 ─────────────────────────
def _ledger_path(month=None):
    return os.path.join(LEDGER, (month or now().strftime('%Y-%m')) + '.jsonl')


def _in_control_copy():
    """실행기의 허브 사본에 든 이 파일을 다른 저장소에서 부르고 있나. 허브 안에서 돌면 그 사본이 커밋되니 아니다."""
    hub, ctl = os.path.realpath(HUB), os.environ.get('RUNNER_HUB')
    if not ctl or os.path.realpath(ctl) != hub:
        return False
    cwd = os.path.realpath(os.getcwd())
    return cwd != hub and not cwd.startswith(hub + os.sep)


def side_path(month):
    return os.path.join(SIDE_LEDGER, month + '.jsonl')


def rows(month=None):
    out = []
    month = month or now().strftime('%Y-%m')
    for p in (_ledger_path(month), os.path.join(GATE_LEDGER, month + '.jsonl'), side_path(month)):
        if not os.path.exists(p):
            continue
        for ln in open(p, encoding='utf-8'):
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if r.get('engine', 'claude') == 'claude':   # 오픈AI와 구글은 통로가 따로 센다
                out.append(r)
    return out


def _picker_month(month):
    """Picker(chart/tools/claude_api.py — 다른 앱 코드라 장부를 안 거침)는 A 키를 먼저 쓰므로 A 몫으로 센다."""
    tot = 0.0
    for p in glob.glob(os.path.join(HUB, 'chart', 'db', 'api', 'runs', month, '*.json')):
        m = re.search(r'-(\d+\.\d+)\.json$', p)
        if m:
            tot += float(m.group(1))
    return tot


PRE_CUT = '2026-12-08T22:30'   # 통로가 들어간 시각 — 그 전 레이더 runs(A 먼저 씀)만 A 몫으로 더함(그 뒤는 장부가 셈)
_PRE = {}


def _pre_ledger_radar(month):
    if month > PRE_CUT[:7]:
        return 0.0
    if month not in _PRE:
        tot = 0.0
        for p in glob.glob(os.path.join(HUB, 'core', 'radar', 'api', 'runs', month, '*.json')):
            try:
                d = json.load(open(p, encoding='utf-8'))
            except Exception:
                continue
            at = str(d.get('at') or '')[:16]
            if len(at) == 16 and at < PRE_CUT:
                tot += float(d.get('usd') or 0)
        _PRE[month] = tot
    return _PRE[month]


def spent(month=None):
    """{'A': 달러, 'B': 달러, 'day': 오늘 합계, 'total': 달 합계}."""
    month = month or now().strftime('%Y-%m')
    today = now().strftime('%Y-%m-%d')
    s = {'A': _picker_month(month), 'B': 0.0, 'day': 0.0}
    R = rows(month)
    s['A'] += _pre_ledger_radar(month)
    for r in R:
        u = float(r.get('usd') or 0)
        s[r.get('key') if r.get('key') in ('A', 'B') else 'A'] += u
        if str(r.get('at', ''))[:10] == today:
            s['day'] += u
    s['total'] = s['A'] + s['B']
    return {k: round(v, 4) for k, v in s.items()}


def _write_row(row):
    p = side_path(row['at'][:7]) if _in_control_copy() else _ledger_path(row['at'][:7])
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def _alert_state_path():
    st = os.path.join(os.environ.get('RUNNER_ROOT', ''), 'state') if os.environ.get('RUNNER_ROOT') else LEDGER
    return os.path.join(st, 'claude_api_alert.json')


def _letter(title, lines, tag):
    """같은 tag는 한 번만. 편지 쓰기에 실패해도 호출은 막지 않는다."""
    p = _alert_state_path()
    try:
        sent = json.load(open(p, encoding='utf-8'))
    except Exception:
        sent = {}
    if tag in sent.get('tags', []):
        return False
    try:
        os.makedirs(INBOX, exist_ok=True)
        fp = os.path.join(INBOX, f"{now().strftime('%Y%m%d-%H%M')}-API통로-{title}.md")
        open(fp, 'w', encoding='utf-8').write(
            f'# Claude API 공용 통로 — {title}\n\n- 보낸 곳: claude_api(서버)\n- 받는 곳: hq\n- 급함: 즉시\n- 종류: 경보\n'
            '- 할 일: core/ops/ask/README.md 키별·앱별 표를 보고 줄일 일을 고르거나 몫을 조정(확신 80 미만이면 석스님께)\n\n'
            + '\n'.join('- ' + x for x in lines) + '\n')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        sent.setdefault('tags', []).append(tag)
        sent['tags'] = sent['tags'][-200:]
        tmp = f'{p}.{os.getpid()}.tmp'
        json.dump(sent, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False)
        os.replace(tmp, p)   # 여러 작업이 함께 써도 반쯤 쓴 파일이 남지 않게
        return True
    except Exception as e:
        print(f'[claude_api] 경보 편지 실패: {type(e).__name__}', file=sys.stderr)
        return False


def _check_alerts():
    s = spent()
    d, m = now().strftime('%Y-%m-%d'), now().strftime('%Y-%m')
    if s['day'] > DAY_ALERT:
        _letter('하루경보', [f"오늘({d}) 합계 ${s['day']:.2f} — 하루 기준 ${DAY_ALERT:.0f} 넘음", f"이번 달 A ${s['A']:.2f} · B ${s['B']:.2f}"], 'day:' + d)
    if s['total'] > MONTH_ALERT:
        _letter('달경보', [f"이번 달({m}) 합계 ${s['total']:.2f} — 달 기준 ${MONTH_ALERT:.0f} 넘음(예산 ${MONTH_TOTAL:.0f})", f"A ${s['A']:.2f} · B ${s['B']:.2f}"], 'month:' + m)


# ───────────────────────── 키 고르기 ─────────────────────────
def _env_keys():
    if GATED:
        return {'A': 'gate'}   # 진짜 키는 통로만 안다
    return {n: os.environ.get(v, '').strip() for n, v in KEYS if os.environ.get(v, '').strip()}


def _keys():
    """있는 키 이름 목록(['A','B']) — '키가 있나'를 볼 때만 쓴다(값은 돌려주지 않음)."""
    k = _env_keys()
    return [n for n, _ in KEYS if n in k]


def pick_key(urgent=False, skip=(), notify=True):
    """(이름, 값). 몫을 다 썼으면 BudgetStop."""
    ks = _env_keys()
    if not ks:
        raise BudgetStop('ANTHROPIC_API_KEY·ANTHROPIC_API_KEY_B 둘 다 없음 — 서버 비밀값을 넣어 주세요')
    if GATED and 'A' not in skip:
        return 'A', ks['A']
    s = spent()
    for n, _ in KEYS:
        if n in ks and n not in skip and s[n] < KEY_CAP[n]:
            return n, ks[n]
    if urgent and s['total'] < MONTH_TOTAL:
        for n in sorted((n for n in ks if n not in skip and s[n] < KEY_HARD[n]), key=lambda n: s[n]):
            return n, ks[n]
    if skip:
        raise BudgetStop(f"남은 키가 모두 크레딧·한도 오류({', '.join(sorted(skip))})")
    m = now().strftime('%Y-%m')
    if notify:
        _letter('몫소진', [f"이번 달({m}) A ${s['A']:.2f}/{KEY_CAP['A']:.0f} · B ${s['B']:.2f}/{KEY_CAP['B']:.0f} — 급하지 않은 호출을 멈춤",
                         f"급한 몫(urgent) 남은 돈 ${max(0, MONTH_TOTAL - s['total']):.2f}"], 'stop:' + m)
    raise BudgetStop(f"이번 달 키 몫을 다 씀(A ${s['A']:.2f}·B ${s['B']:.2f})")


def _credit_error(code, body):
    b = (body or '').lower()
    # 12/18: 콘솔 월 한도 400 'You have reached your specified API usage limits'도 키 소진으로 보고 다음 키로
    return code == 402 or (code == 400 and ('credit' in b or 'billing' in b or 'usage limit' in b)) or (code == 429 and 'spend' in b)


# ───────────────────────── 사용량 ─────────────────────────
class Meter:
    """한 실행(일 하나)의 호출별 토큰·달러. add()마다 장부 한 줄. chart Meter와 칸이 같아 부르는 쪽이 runs 파일도 쓸 수 있다."""

    def __init__(self, app, job, target='', ledger=True, alerts=True, bucket=None):
        self.alerts, self.bucket = alerts, bucket
        ledger = ledger and not GATED
        self.app, self.job, self.target, self.ledger = app, job, target, ledger
        self.route = None   # 배치표 기록 {'rjob': routing job, 'slot': primary|alt|fixed} — call(job=…)·일감 통로가 채움
        self.calls, self.notes = [], []
        self.started = now()

    def add(self, model, usage, label='', batch=False, key='A'):
        P = PRICES.get(model) or PRICES['claude-opus-5-6']
        u = usage or {}
        i, o = u.get('input_tokens', 0) or 0, u.get('output_tokens', 0) or 0
        cw, cr = u.get('cache_creation_input_tokens', 0) or 0, u.get('cache_read_input_tokens', 0) or 0
        usd = (i * P['in'] + o * P['out'] + cw * P['cw'] + cr * P['cr']) / 1e6 * (0.5 if batch else 1.0)
        c = {'label': label, 'model': model, 'batch': batch, 'key': key, 'in': i, 'out': o, 'cache_write': cw, 'cache_read': cr, 'usd': round(usd, 4)}
        self.calls.append(c)
        if self.ledger:
            try:
                row = {'at': now().isoformat(timespec='seconds'), 'app': self.app, 'job': self.job, 'label': str(label)[:60],
                       'model': model, 'key': key, 'bucket': self.bucket, 'batch': batch, 'in': i, 'out': o, 'cw': cw, 'cr': cr, 'usd': round(usd, 6)}
                if self.route and self.route.get('rjob'):
                    row.update({'rjob': self.route['rjob'], 'slot': self.route.get('slot') or 'fixed'})
                _write_row(row)
                if self.alerts:
                    _check_alerts()
            except Exception as e:
                print(f'[claude_api] 장부 쓰기 실패: {type(e).__name__}', file=sys.stderr)
        return usd

    @property
    def usd(self):
        return round(sum(c['usd'] for c in self.calls), 4)


# ───────────────────────── 호출 ─────────────────────────
def _req(path, body=None, key_val='', timeout=900, method=None):
    h = {'x-api-key': key_val, 'anthropic-version': VER}
    if body is not None:
        h['content-type'] = 'application/json'
    req = urllib.request.Request(API + path, data=None if body is None else json.dumps(body).encode(), headers=h, method=method)
    return urllib.request.urlopen(req, timeout=timeout)


def _read_stream(resp):
    text, usage, stop = [], {}, None
    for raw in resp:
        line = raw.decode('utf-8', 'replace').strip()
        if not line.startswith('data:'):
            continue
        try:
            ev = json.loads(line[5:].strip())
        except Exception:
            continue
        t = ev.get('type')
        if t == 'message_start':
            usage.update((ev.get('message') or {}).get('usage') or {})
        elif t == 'content_block_delta' and (ev.get('delta') or {}).get('type') == 'text_delta':
            text.append(ev['delta']['text'])
        elif t == 'message_delta':
            usage.update({k: v for k, v in (ev.get('usage') or {}).items() if v is not None})
            stop = (ev.get('delta') or {}).get('stop_reason') or stop
        elif t == 'error':
            et = (ev.get('error') or {}).get('type', '')
            if et in ('overloaded_error', 'api_error'):
                raise ConnectionError('스트림 중 ' + et)   # 다시 부름
            raise RuntimeError('스트림 오류: ' + json.dumps(ev.get('error'), ensure_ascii=False))
    if stop is None:
        raise ConnectionError('스트림이 끝 신호 없이 끊김')
    return ''.join(text), usage, stop


def build(model, system, blocks, max_tokens=16000, cache=True):
    """system: 문자열 목록(앞쪽이 공통 — 끝에 캐시 표시), blocks: 사용자 글 목록. (글, True) 블록까지 캐시."""
    if system is None:
        system = []
    if isinstance(system, str):
        system = [system]
    system = _plain_guide(system)
    if isinstance(blocks, tuple) and len(blocks) == 2 and isinstance(blocks[1], bool):
        blocks = [blocks]
    sys_b = [{'type': 'text', 'text': s} for s in system if s]
    if cache and sys_b:
        sys_b[-1]['cache_control'] = {'type': 'ephemeral'}
    user = []
    for b in blocks if isinstance(blocks, (list, tuple)) else [blocks]:
        if isinstance(b, tuple):
            if not b[0]:
                continue
            x = {'type': 'text', 'text': b[0]}
            if cache and b[1]:
                x['cache_control'] = {'type': 'ephemeral'}
            user.append(x)
        elif b:
            user.append({'type': 'text', 'text': b})
    body = {'model': model, 'max_tokens': max_tokens, 'messages': [{'role': 'user', 'content': user}]}
    if sys_b:
        body['system'] = sys_b
    return body


_THINK = {}


def _think_variants(model, max_tokens, think_budget):
    if not think_budget or max_tokens <= 2048:
        return [None]
    order = [{'type': 'adaptive'}, {'type': 'enabled', 'budget_tokens': max(1024, min(think_budget, max_tokens // 2))}, None]
    if model in _THINK:
        kind = (_THINK[model] or {}).get('type')
        i = next((n for n, o in enumerate(order) if (o or {}).get('type') == kind), 0)
        order = order[i:]
    return order


def route(job, key=None):
    """배치표(core/agents/routing.json) — 이 job·key가 갈 자리. {'slot','target','seats',…} 또는 None. 약 1/3은 후보(alt)."""
    try:
        sys.path.insert(0, HERE)
        import routing as R
        return R.pick(job, key)
    except Exception:
        return None


def _route_tier(meter, job, key):
    """job의 claude_api 자리 등급(고른 칸 먼저, 없으면 다른 칸) → meter.route에 rjob·slot. 등급이 없으면 None."""
    p = route(job, key)
    if not p:
        meter.route = {'rjob': job, 'slot': 'fixed'}
        return None
    try:
        import routing as R
        cfg = R.load()
        j = (cfg.get('jobs') or {}).get(job) or {}
        order = [p['slot']] + [x for x in ('primary', 'alt') if x != p['slot']]
        for slot in order:
            for st in R.seats(j.get(slot)):
                if st['company'] == 'claude_api':
                    meter.route = {'rjob': job, 'slot': slot, 'picked': p['slot']}
                    return st.get('model') or 'work'
    except Exception:
        pass
    meter.route = {'rjob': job, 'slot': 'other', 'picked': p['slot']}
    return None


# ───────────────────────── 중복 막기(owner.py, 12/9 석스님 15:03) ─────────────────────────
def _owner():
    try:
        sys.path.insert(0, HERE)
        import owner
        return owner
    except Exception:
        return None


def _by(meter):
    return f'claude_api:{meter.app}'


def _skip_row(meter, label, job, key, why):
    """부르지 않은 일 — 장부에 0달러 한 줄('skip:중복')."""
    try:
        _write_row({'at': now().isoformat(timespec='seconds'), 'app': meter.app, 'job': meter.job, 'label': f'skip:중복 {label}'[:60],
                    'model': 'skip', 'key': '-', 'bucket': meter.bucket, 'batch': False, 'in': 0, 'out': 0, 'cw': 0, 'cr': 0, 'usd': 0.0,
                    'rjob': job, 'okey': str(key)[:120], 'skip': '중복', 'why': str(why)[:160]})
    except Exception:
        pass
    meter.notes.append(f'skip:중복 {label} — {why}')
    print(f'  {label}: 부르지 않음(중복 막기 — {why})', file=sys.stderr)


def own_take(meter, label, job, key, own=True, ttl=90):
    """job·key를 이 통로가 해도 되나. (True, None) 또는 (False, 이유). owner.py를 못 읽으면 막지 않는다."""
    O = _owner()
    if not O or not job or key in (None, ''):
        return True, None
    ok, why = O.take(job, key, _by(meter), ttl=ttl, own=own, local=True)
    if not ok:
        _skip_row(meter, label, job, key, why)
    return ok, why


def own_end(meter, job, key, ok):
    O = _owner()
    if not O or not job or key in (None, ''):
        return
    try:
        if ok:
            O.done(job, key, _by(meter), local=True)
        else:
            O.release(job, key, _by(meter), local=True)
    except Exception:
        pass


# ── 말투(12/23 석스님 "첨부터 이렇게 안쓰면 되는데") — 한국어 글을 쓰는 호출이면 지시문 끝에 말투 기준을 붙이고,
#    답에 '막음' 표현이 있으면 같은 모델이 그 문장만 한 번 고친다. 기준·규칙 core/polish/plain.py.
#    무엇이 잘못돼도 원래 답을 그대로 돌려준다. 끄기: 환경 변수 PLAIN_OFF=1.
_PLAIN = None


def _plain():
    global _PLAIN
    if _PLAIN is None:
        _PLAIN = False
        if not os.environ.get('PLAIN_OFF'):
            try:
                import importlib.util
                sp = importlib.util.spec_from_file_location('seoks_plain', os.path.join(HUB, 'core', 'polish', 'plain.py'))
                m = importlib.util.module_from_spec(sp)
                sp.loader.exec_module(m)
                _PLAIN = m
            except Exception as e:  # noqa: BLE001
                print(f'  말투 기준 못 읽음(건너뜀): {type(e).__name__}', file=sys.stderr)
    return _PLAIN


def _plain_guide(system):
    m = _plain()
    try:
        if m and m.wants(system):
            system = list(system)
            i = max(i for i, x in enumerate(system) if x)
            system[i] = system[i] + '\n\n' + m.guide()
    except Exception as e:  # noqa: BLE001
        print(f'  말투 기준 못 붙임(건너뜀): {type(e).__name__}', file=sys.stderr)
    return system


def _plain_fix(text, system, again):
    """again(지시문) → 같은 모델의 답. 급한 호출(질문하기 등)은 부르는 쪽에서 거른다."""
    m = _plain()
    try:
        if not (m and text and system and m.wants(system)):
            return text, []
        ask_ = m.fix_prompt(text)
        return m.apply_fix(text, ask_[1], again(ask_[0])) if ask_ else (text, [])
    except Exception as e:  # noqa: BLE001
        print(f'  말투 고침 건너뜀: {type(e).__name__}', file=sys.stderr)
        return text, []


def _plain_log(app, done):
    """고친 문장은 하루 한 번 learn.py harvest가 목록에 더한다. 비공개 앱은 남기지 않는다."""
    m = _plain()
    if not done or not m or app in m.PRIVATE:
        return
    try:
        d = os.path.join(LEDGER, 'plain')
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, now().strftime('%Y-%m') + '.jsonl'), 'a', encoding='utf-8') as f:
            for b, a in done:
                f.write(json.dumps({'app': app, 'before': b, 'after': a, 'kind': '', 'src': '쓴 모델이 스스로', 'at': now().strftime('%Y-%m-%d')}, ensure_ascii=False) + '\n')
    except OSError:
        pass


def call(meter, label, model, system, blocks, max_tokens=16000, tries=6, think_budget=None, urgent=False, cache=True, timeout=900, bucket=None,
         job=None, key=None, own=True, redo=False):
    """바로 부르기(스트리밍). 답 글을 돌려준다. model은 등급 이름('work') 또는 모델 id.
    과부하·한도는 기다렸다 다시, 크레딧 오류는 다른 키로, 생각하기 방식이 안 맞으면 다음 방식으로.
    bucket(예산판 칸)을 꼭 준다 — 안 주면 meter.bucket. model=None이면 칸 등급.
    job(배치표 job 이름)을 주면: model이 None·'auto'일 때 배치표의 claude_api 등급을 쓰고, 장부에 rjob·slot을 남긴다.
    job과 key를 함께 주면 중복 막기(owner.py): 이미 끝났거나·남이 잡았거나·배치표 주인이 아니면 부르지 않고 None(장부 'skip:중복').
    own=False면 주인 칸은 보지 않음(제미나이 실패 뒤 API로 메우는 지휘 코드), redo=True면 끝난 것도 다시."""
    if job and key not in (None, '') and not redo:
        ok, _ = own_take(meter, label, job, key, own)
        if not ok:
            return None
        good = False
        try:
            text = _call(meter, label, model, system, blocks, max_tokens, tries, think_budget, urgent, cache, timeout, bucket, job, key)
            good = bool(text)
            return text
        finally:
            own_end(meter, job, key, good)
    return _call(meter, label, model, system, blocks, max_tokens, tries, think_budget, urgent, cache, timeout, bucket, job, key)


def _call(meter, label, model, system, blocks, max_tokens, tries, think_budget, urgent, cache, timeout, bucket, job, key):
    if job:
        t = _route_tier(meter, job, key)
        if model in (None, 'auto') and t:
            model = t
    if model == 'auto':
        model = None
    if bucket:
        meter.bucket = bucket
    if held(f'{meter.app}/{meter.job}'):
        raise BudgetStop(f'{meter.app}/{meter.job} — 이번 달은 쉼(예산판 lean.hold)')
    must = urgent or meter.bucket in (lean().get('essential_buckets') or [])   # 사람이 기다리는 일은 마지막 몫까지
    model, note = plan_call(model, meter.bucket)
    if note:
        meter.notes.append(note)
    body = build(model, system, blocks, max_tokens, cache)
    skip = set()
    for th in _think_variants(model, max_tokens, think_budget):
        b = dict(body, stream=True)
        if th:
            b['thinking'] = th
        i = 0
        while i < tries:
            kname, kval = pick_key(must, skip)
            try:
                with _req('/v1/messages', b, kval, timeout=timeout) as r:
                    text, usage, stop = _read_stream(r)
                if think_budget:
                    _THINK[model] = th
                meter.add(model, usage, label, key=kname)
                if stop == 'max_tokens':
                    print(f'  주의: {label} 답이 길이 한도에서 끊김', file=sys.stderr)
                elif not urgent and not str(label).endswith('·말투') and _plain() and meter.app not in _plain().PRIVATE:
                    text, done = _plain_fix(text, system, lambda q: _call(
                        meter, f'{label}·말투', model, None, [q], 3000, 2, None, False, False, 120, meter.bucket, None, None))
                    _plain_log(meter.app, done)
                return text
            except urllib.error.HTTPError as e:
                msg = e.read().decode('utf-8', 'replace')[:600]
                if _credit_error(e.code, msg) and kname not in skip:
                    skip.add(kname)
                    print(f'  {label}: 키 {kname} 크레딧·한도 끝 — 다른 키로', file=sys.stderr)
                    continue
                if e.code == 400 and 'thinking' in msg.lower() and th:
                    print(f"  {label}: 생각하기 방식 {th['type']} 안 됨 → 다음 방식", file=sys.stderr)
                    break
                # 12/17 공용 키 규칙(WIKI 3절): 키 거절(401·403)이거나 마지막 시도의 429면 남은 다른 키로 넘김
                if (e.code in (401, 403) or (e.code == 429 and i >= tries - 1)) and kname not in skip \
                        and any(n not in skip and n != kname for n in _env_keys()):
                    skip.add(kname)
                    print(f'  {label}: 키 {kname} 오류 {e.code} — 다른 키로', file=sys.stderr)
                    continue
                if e.code in (401, 403):
                    raise RuntimeError(f'{label}: 키 {kname} 거절({e.code})')
                if e.code in (429, 500, 502, 503, 529) and i < tries - 1:
                    w = min(120, 8 * 2 ** i) + random.random() * 3
                    print(f'  {label}: {e.code} — {w:.0f}초 뒤 다시', file=sys.stderr)
                    time.sleep(w)
                    i += 1
                    continue
                err = RuntimeError(f'{label}: API 오류 {e.code} {msg[:300]}')
                err.code = e.code
                raise err
            except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.IncompleteRead, ssl.SSLError) as e:
                if i < tries - 1:
                    print(f'  {label}: 연결 문제 {type(e).__name__} — 다시', file=sys.stderr)
                    time.sleep(10 * (i + 1))
                    i += 1
                    continue
                raise
        else:
            raise RuntimeError(f'{label}: 호출 실패({tries}번)')
    raise RuntimeError(f'{label}: 호출 실패')


def ask(app, job, model, system, user, max_tokens=2500, urgent=False, timeout=180, tries=3, bucket=None, route_job=None, key=None):
    """한 번 부르고 글만 돌려준다(장부는 자동). route_job: 배치표 job(장부에 rjob·slot, model None이면 배치표 등급).
    route_job과 key를 함께 주면 중복 막기 — 이미 했거나 남의 몫이면 None."""
    return call(Meter(app, job, bucket=bucket), job, model, system, [user], max_tokens=max_tokens, urgent=urgent, timeout=timeout, tries=tries,
                job=route_job, key=key)


# ───────────────────────── 배치(반값) ─────────────────────────
def batch(meter, items, poll=60, max_wait=5 * 3600, urgent=False, bucket=None, job=None, keys=None, own=True):
    """items: [(custom_id, label, model, system, blocks, max_tokens[, think_budget])] → {custom_id: 글 또는 None}.
    실패한 것은 None(부르는 쪽이 call()로 다시). 배치 하나는 한 키로 보낸다.
    job을 주면 중복 막기(owner.py): key는 keys[custom_id](없으면 custom_id). take가 거절한 것은 보내지 않고 None(장부 'skip:중복')."""
    if not items:
        return {}
    if job:
        if bucket:
            meter.bucket = bucket
        okey = lambda cid: (keys or {}).get(cid, cid)
        go, skipped = [], {}
        ttl = max(90, int(max_wait // 60) + 15)   # 배치를 기다리는 동안 선점이 풀리지 않게
        res = {}
        try:
            for it in items:
                ok, _ = own_take(meter, it[1], job, okey(it[0]), own, ttl)
                (go.append(it) if ok else skipped.__setitem__(it[0], None))
            res = _batch(meter, go, poll, max_wait, urgent, bucket) if go else {}
        finally:
            for it in go:
                own_end(meter, job, okey(it[0]), bool(res.get(it[0])))
        return {**skipped, **res}
    return _batch(meter, items, poll, max_wait, urgent, bucket)


def batch_submit(meter, items, path, bucket=None):
    """묶음을 보내기만 하고 받을 표를 path에 적는다(서버 자리를 쥐고 기다리지 않게). 받는 것은 batch_collect. 보냈으면 True."""
    _batch(meter, items, bucket=bucket, ticket=path)
    return os.path.exists(path)


def batch_collect(meter, path):
    """batch_submit이 적은 표로 결과를 받는다. 아직 안 끝났으면 None, 끝났으면 {custom_id: 글 또는 None}. 표는 부른 쪽이 결과를 저장한 뒤 지운다."""
    t = json.load(open(path, encoding='utf-8'))
    kval = _env_keys().get(t['key'])
    if not kval:
        raise BudgetStop(f"묶음을 보낸 키 {t['key']}가 지금 없음")
    meter.bucket = t['bucket']
    with _req(f"/v1/messages/batches/{t['id']}", None, kval, timeout=60) as r:
        B = json.loads(r.read())
    if B.get('processing_status') != 'ended':
        return None
    return _batch_take(meter, B, t['labels'], t['models'], t['safe'], t['key'], kval, t['t0'])


def _batch(meter, items, poll=60, max_wait=5 * 3600, urgent=False, bucket=None, ticket=None):
    if not items:
        return {}
    if bucket:
        meter.bucket = bucket
    budget()
    kname, kval = pick_key(urgent)
    bskip = set()
    reqs, labels, models, safe = [], {}, {}, {}
    for n, it in enumerate(items):
        cid, label, model, system, blocks, mt = it[:6]
        model, _ = plan_call(model, meter.bucket)
        b = build(model, system, blocks, mt)
        tb = it[6] if len(it) > 6 else None
        if tb and mt > 2048:
            b['thinking'] = {'type': 'enabled', 'budget_tokens': max(1024, min(tb, mt // 2))}
        sid = f'r{n}-' + re.sub(r'[^A-Za-z0-9_-]', '_', str(cid))[:56]   # custom_id는 영문·숫자·_·- 64자까지
        safe[sid] = cid
        reqs.append({'custom_id': sid, 'params': b})
        labels[cid], models[cid] = label, model
    B = None
    for i in range(5):
        try:
            with _req('/v1/messages/batches', {'requests': reqs}, kval, timeout=300) as r:
                B = json.loads(r.read())
            break
        except urllib.error.HTTPError as e:
            msg = e.read().decode('utf-8', 'replace')[:400]
            if _credit_error(e.code, msg):
                bskip.add(kname)
                meter.notes.append(f'배치 키 {kname} 크레딧·한도 끝')
                kname, kval = pick_key(urgent, bskip)   # 남은 키가 없으면 BudgetStop이 부른 쪽으로
                continue
            if e.code in (429, 500, 502, 503, 529) and i < 4:
                time.sleep(30 * (i + 1))
                continue
            meter.notes.append(f'배치 거절 {e.code}: {msg[:160]}')
            return {cid: None for cid in labels}
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if i < 4:
                time.sleep(30 * (i + 1))
                continue
            meter.notes.append(f'배치 연결 실패: {type(e).__name__}')
            return {cid: None for cid in labels}
    if not B:
        return {cid: None for cid in labels}
    bid, t0 = B['id'], time.time()
    print(f'배치 {bid} — {len(reqs)}건(반값, 키 {kname})')
    if ticket:
        with open(ticket, 'w', encoding='utf-8') as f:
            json.dump({'id': bid, 'key': kname, 't0': t0, 'bucket': meter.bucket, 'labels': labels, 'models': models, 'safe': safe}, f, ensure_ascii=False)
        return {}
    while True:
        time.sleep(poll)
        try:
            with _req(f'/v1/messages/batches/{bid}', None, kval, timeout=60) as r:
                B = json.loads(r.read())
            if B.get('processing_status') == 'ended':
                break
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404):
                meter.notes.append(f'배치 확인 거절 {e.code}')
                return {cid: None for cid in labels}
            print(f'  배치 확인 실패(다시): {e.code}')
        except Exception as e:
            print(f'  배치 확인 실패(다시): {type(e).__name__}')
        if time.time() - t0 > max_wait:
            try:
                _req(f'/v1/messages/batches/{bid}/cancel', {}, kval, timeout=60).read()
            except Exception:
                pass
            return {cid: None for cid in labels}
    return _batch_take(meter, B, labels, models, safe, kname, kval, t0)


def _batch_take(meter, B, labels, models, safe, kname, kval, t0):
    out = {cid: None for cid in labels}
    if not B.get('results_url'):
        meter.notes.append('배치 결과 주소 없음')
        return out
    lines = None
    for i in range(4):
        try:
            rq = urllib.request.Request(B['results_url'], headers={'x-api-key': kval, 'anthropic-version': VER})
            with urllib.request.urlopen(rq, timeout=300) as r:
                lines = r.read().splitlines()
            break
        except Exception as e:
            print(f'  배치 결과 받기 실패(다시): {type(e).__name__}')
            time.sleep(20 * (i + 1))
    if lines is None:
        meter.notes.append('배치 결과 받기 4번 실패')
        return out
    alerts, meter.alerts = meter.alerts, False   # 결과마다 경보 검사하지 않고 끝에 한 번
    try:
        for line in lines:
            if not line.strip():
                continue
            x = json.loads(line)
            cid = safe.get(x['custom_id'], x['custom_id'])
            res = x.get('result') or {}
            if res.get('type') == 'succeeded':
                msg = res['message']
                meter.add(models[cid], msg.get('usage'), labels[cid], batch=True, key=kname)
                out[cid] = ''.join(c.get('text', '') for c in msg.get('content', []) if c.get('type') == 'text')
            else:
                meter.notes.append(f"배치 {labels[cid]}: {res.get('type')}")
    finally:
        meter.alerts = alerts
    if alerts:
        _check_alerts()
    print(f'배치 끝 — {sum(1 for v in out.values() if v)}/{len(out)}건, {int(time.time() - t0)}초')
    return out


# ───────────────────────── 답에서 JSON ─────────────────────────
def parse_json(text):
    """답 글에서 JSON 하나(객체 또는 배열). 코드 울타리·앞뒤 설명이 있어도 된다."""
    if text is None:
        raise ValueError('답 없음')
    t = text.strip()
    m = re.search(r'```(?:json)?\s*(.*?)```', t, re.S)
    if m and m.group(1).strip()[:1] in '{[':
        try:
            return json.loads(m.group(1).strip())
        except Exception:
            pass   # 울타리 안이 잘렸으면 원문 그대로 아래 괄호 세기로
    try:
        return json.loads(t)
    except Exception:
        pass
    starts = [i for i in (t.find('{'), t.find('[')) if i >= 0]
    if not starts:
        raise ValueError('JSON을 찾지 못함')
    s = min(starts)
    op = t[s]
    cl = '}' if op == '{' else ']'
    depth, ins, esc = 0, False, False
    for j in range(s, len(t)):
        ch = t[j]
        if ins:
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == '"':
                ins = False
            continue
        if ch == '"':
            ins = True
        elif ch == op:
            depth += 1
        elif ch == cl:
            depth -= 1
            if depth == 0:
                return json.loads(t[s:j + 1])
    raise ValueError('JSON이 끝나지 않음(답이 끊겼을 수 있음)')


def _main(argv):
    cmd = argv[1] if len(argv) > 1 else 'status'
    if cmd == 'status':
        b = budget()
        s = spent()
        ks = _env_keys()
        try:
            nxt = pick_key(notify=False)[0]
        except BudgetStop as e:
            nxt = f'없음({e})'
        print(f"이번 달 A ${s['A']:.2f}/{KEY_CAP['A']:.0f} · B ${s['B']:.2f}/{KEY_CAP['B']:.0f} · 합계 ${s['total']:.2f}/{MONTH_TOTAL:.0f} · 오늘 ${s['day']:.2f}")
        print(f"키 있음: {', '.join(sorted(ks)) or '없음'} · 다음 호출 키: {nxt}")
        print('등급: ' + ', '.join(f'{t}={tier(t)}' for t in FALLBACK))
        for k, v in (b.get('buckets_usd') or {}).items():
            print(f"  칸 {k}: ${bucket_spent(k):.2f}/{v.get('cap')} ({v.get('tier')}{'·batch' if v.get('batch') else ''})")
        return 0
    if cmd == 'held':
        return 0 if len(argv) > 2 and held(argv[2]) else 1
    if cmd == 'ping':
        t = argv[2] if len(argv) > 2 else 'fast'
        m = Meter('hq', 'ping')
        txt = call(m, 'ping', t, ['한 단어로만 답한다.'], ['안녕?'], max_tokens=20, tries=2, timeout=60)
        print(f"{tier(t)} 답 {txt.strip()[:20]!r} · 키 {m.calls[-1]['key']} · ${m.usd:.5f}")
        return 0
    print(__doc__)
    return 1


if __name__ == '__main__':
    sys.exit(_main(sys.argv))
