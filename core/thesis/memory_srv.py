#!/usr/bin/env python3
"""서버 DDR5 RDIMM 현물가 — 메모리 선행 '그림자' 지표 semi.dram_srv (O-hq-서버디램선행, B 일감 20261209-0640).

석스님 12/9 06:28 "현물 서버디램 가격 … 메모리 가격을 선행하는 지표로 의미가 있어보이는데".
전략실 판단: 선행성은 있다 — 단독 매매 신호가 아니라 '뷰 다시 보기' 신호. 현물만으로 꺾임을 판정하지 않고
현물÷계약 비율(현물이 계약 아래로 내려가는 '역전')과 함께 본다. 논리 카드에는 '그림자'로만, 깨짐 판정에 넣지 않는다.

풀 계열(값은 서버 장부에만 — 공개 화면은 방향만):
    dram:ddr5_rdimm_32gb_4800_5600   현물 평균(DRAMeXchange 평일, feed-industry) + 제미나이 백필(src=gemini-backfill, 주간)
    dram:server_rdimm_contract       서버 DDR5 RDIMM 32GB 환산 계약가(월·분기, 출처 달린 값만)
    dram:server_rdimm_contract_qoq   계약가 전분기 대비 %(값이 없고 변화율만 있을 때)

하는 일(코드만, 토큰 0 — feed-industry가 dram() 다음에 run()을 부름):
    1) 제미나이 결과 core/agents/tasks/out/20261209-gem-server-dram-spot.gemini.json 이 있으면 한 번 백필
       (출처 없는 값·[추정] 값은 넣지 않음, 이미 있는 날짜는 덮지 않음 — DRAMeXchange 원값이 먼저)
    2) 지표 계산: ① 4주 변화율 ② 전고점 대비 ③ 현물÷계약
    3) 알림 카드(소화 카드 풀, thr memory-cycle, 등급 A): ① 4주 변화 부호 바뀜 ② 4주 변화가 ±10% 처음 넘음
       ③ 현물이 계약 아래로/다시 위로 ④ 전고점 대비 −20% 처음 돌파. SHADOW_UNTIL 전에는 기록(log)만 하고 카드는 안 만듦,
       지난 7일 3번 이상이면 기록에 too_frequent — 전략실이 문턱을 올림.
    3-1) 계약가 월 1회(12/9 판정 0652): 달마다 5일 이후 첫 실행에 제미나이 일감 req/<YYYYMM>01-gem-server-dram-contract.json 한 장,
       결과는 EXTRA_OUTS로 backfill.
    4) 수집 공백: 마지막 값(또는 마지막으로 값이 바뀐 날)이 7영업일 넘게 지나면 hq 편지 한 장(같은 공백엔 한 번).

    python3 core/thesis/memory_srv.py show       # 지금 지표(값 포함 — 서버에서만 보기)
    python3 core/thesis/memory_srv.py run        # 백필 + 알림 + 공백 점검(feed-industry가 부름)
    python3 core/thesis/memory_srv.py backfill <제미나이 json>   # 손으로 합치기(석스님이 따로 준 결과 등)
    python3 core/thesis/memory_srv.py selftest
"""
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'data'))
import ledger  # noqa: E402

SPOT = 'dram:ddr5_rdimm_32gb_4800_5600'
CONTRACT = 'dram:server_rdimm_contract'
CONTRACT_QOQ = 'dram:server_rdimm_contract_qoq'
GEM_OUT = os.path.join(HUB, 'core', 'agents', 'tasks', 'out', '20261209-gem-server-dram-spot.gemini.json')
def EXTRA_OUTS():
    """core/agents/tasks/out/*-server-dram-spot.*.json 중 GEM_OUT 말고 — 12/9 드라이브 지시서(제미나이 6개월 정리) 등."""
    d = os.path.dirname(GEM_OUT)
    try:
        return sorted(os.path.join(d, n) for n in os.listdir(d)
                      if re.search(r'-server-dram-(spot|contract)\.[a-z]+\.json$', n) and os.path.join(d, n) != GEM_OUT)
    except OSError:
        return []


SHADOW_UNTIL = '2026-12-23'   # 첫 2주는 문턱을 그림자로(기록만) — 그 뒤 카드
T_4W = 10.0                   # ② 4주 ±10%
T_PEAK = -20.0                # ④ 전고점 대비 −20%
STALE_BDAYS = 7
KST = ledger.KST


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def rows(sid):
    return [r for r in (ledger.get_series(sid).get(sid) or []) if _num(r.get('value')) is not None]


def _d(s):
    return dt.date.fromisoformat(str(s)[:10])


# ── 계산 ──
def compute(spot, contract=None, upto=None):
    """spot·contract: [{date, value}] 날짜순. upto(날짜)까지만 본다. 값 없으면 None 칸."""
    s = [r for r in spot if upto is None or _d(r['date']) <= upto]
    out = {'asof': None, 'now': None, 'chg_4w': None, 'span_days': 0, 'vs_peak': None, 'peak_date': None,
           'ratio': None, 'contract_asof': None, 'n': len(s)}
    if not s:
        return out
    last = s[-1]
    ld = _d(last['date'])
    out.update(asof=last['date'][:10], now=last['value'])
    base = [r for r in s if _d(r['date']) >= ld - dt.timedelta(days=28)][0]
    span = (ld - _d(base['date'])).days
    out['span_days'] = span
    if span >= 5 and base['value']:
        out['chg_4w'] = round((last['value'] / base['value'] - 1) * 100, 2)
    pk = max(s, key=lambda r: r['value'])
    out['peak_date'] = pk['date'][:10]
    out['vs_peak'] = round((last['value'] / pk['value'] - 1) * 100, 2) if pk['value'] else None
    c = [r for r in (contract or []) if _d(r['date']) <= ld]
    if c and c[-1]['value']:
        out['ratio'] = round(last['value'] / c[-1]['value'], 3)
        out['contract_asof'] = c[-1]['date'][:10]
    return out


def direction(v, eps=0.5):
    if v is None:
        return None
    return '오름' if v > eps else '내림' if v < -eps else '보합'


def indicator():
    """논리 카드 반도체 축의 그림자 줄(cards.py가 부름). status '그림자' — 깨짐·근처 셈에 들어가지 않는다."""
    m = compute(rows(SPOT), rows(CONTRACT))
    hist = '쌓인 만큼' if m['span_days'] < 28 else '4주'
    return {'id': 'dram_srv', 'name': f'서버 DDR5 RDIMM 32GB 현물 — 그림자({hist})', 'shadow': True,
            'value': m['chg_4w'], 'unit': '% 4주', 'now': m['now'], 'asof': m['asof'], 'span_days': m['span_days'],
            'vs_peak_pct': m['vs_peak'], 'peak_date': m['peak_date'], 'spot_contract': m['ratio'], 'contract_asof': m['contract_asof'],
            'dir': direction(m['chg_4w']),
            'break': '(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 4주 부호 바뀜 · ±10% · 현물÷계약 1 아래로 · 전고점 −20%',
            'status': '그림자' if m['now'] is not None else '자료 없음(그림자)',
            'note': "선행 지표 '뷰 다시 보기' 신호(12/9 전략실). 현물만으로 꺾임 판정 안 함 — 현물÷계약 역전과 함께. "
                    "DDR5 16Gb 칩(semi.dram, 소비자 채널)의 대체가 아니라 둘째 줄. 시험은 core/factors/candidates.md D1·D2"}


# ── 알림(소화 카드) ──
def triggers(prev, cur):
    """prev·cur: compute() 결과. 넘어간 문턱 목록 [(kind, dir, 한 줄)]."""
    out = []
    a, b = prev.get('chg_4w'), cur.get('chg_4w')
    if a is not None and b is not None:
        if (a > 0) != (b > 0) and a != 0 and b != 0:
            out.append(('sign', '+' if b > 0 else '-', f"4주 변화가 {'오름' if b > 0 else '내림'}으로 돌아섰다"))
        if abs(b) >= T_4W and abs(a) < T_4W:
            out.append(('band', '+' if b > 0 else '-', f"4주 변화가 {'+' if b > 0 else '−'}{T_4W:g}%를 넘었다"))
    ra, rb = prev.get('ratio'), cur.get('ratio')
    if ra is not None and rb is not None and (ra >= 1) != (rb >= 1):
        out.append(('cross', '+' if rb >= 1 else '-',
                    '현물이 계약가 위로 다시 올라섰다(복귀)' if rb >= 1 else '현물이 계약가 아래로 내려갔다(역전)'))
    pa, pb = prev.get('vs_peak'), cur.get('vs_peak')
    if pb is not None and pb <= T_PEAK and (pa is None or pa > T_PEAK):
        out.append(('peak20', '-', f'전고점({cur.get("peak_date")}) 대비 −{abs(T_PEAK):g}%를 처음 밑돌았다'))
    return out


def make_card(day, kind, d, line, cur):
    nums = [{'what': '4주 변화', 'v': cur.get('chg_4w'), 'u': '%', 'date': cur.get('asof')},
            {'what': '전고점 대비', 'v': cur.get('vs_peak'), 'u': '%', 'date': cur.get('asof')}]
    if cur.get('ratio') is not None:
        nums.append({'what': '현물÷계약', 'v': cur['ratio'], 'u': '배', 'date': cur.get('contract_asof')})
    return {'event_id': f'calc:memory-cycle:srv:{day}:{kind}', 'type': 'event', 'cls': '산업',
            'claim': f'서버 DDR5 RDIMM 현물 {line} — 메모리 뷰 다시 보기 신호(단독 매매 신호 아님)',
            'title': '서버 DDR5 RDIMM 현물가(풀 계열)', 'grade': 'A', 'src_key': 'series:dramexchange',
            'src': [{'name': 'DRAMeXchange 서버 RDIMM 현물(풀 계열 ' + SPOT + ')', 'grade': 'A', 'src_key': 'series:dramexchange'}],
            'known_at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'axis': ['semi'], 'thr': ['memory-cycle'],
            'syms': ['MU'], 'inds': ['memory'], 'nums': nums, 'hits': [{'to': 'semi.dram_srv', 'dir': d}],
            'valid_until': (_d(day) + dt.timedelta(days=28)).isoformat(), 'by': 'code:memory_srv'}


def _state_path():
    return os.path.join(ledger.root(), 'state', 'memory_srv.json')


def _log(rec):
    p = os.path.join(ledger.root(), 'state', 'memory_srv_log.jsonl')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    recent = []
    for ln in open(p, encoding='utf-8'):
        try:
            recent.append(json.loads(ln))
        except ValueError:
            pass
    return recent


def alerts(today=None, dry=False):
    """오늘(마지막 값 날짜) 지표를 지난번과 비교해 문턱 넘음을 기록·카드로. 같은 날은 한 번."""
    spot, con = rows(SPOT), rows(CONTRACT)
    if len(spot) < 2:
        return []
    cur = compute(spot, con)
    sp = _state_path()
    try:
        st = json.load(open(sp, encoding='utf-8'))
    except (OSError, ValueError):
        st = {}
    if st.get('asof') == cur['asof']:
        return []
    prev = st.get('last') or compute(spot, con, upto=_d(spot[-2]['date']))
    hits = triggers(prev, cur)
    made = []
    day = cur['asof']
    shadow = (today or dt.date.today()).isoformat() < SHADOW_UNTIL
    for kind, d, line in hits:
        recent = _log({'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'asof': day, 'kind': kind, 'dir': d,
                       'line': line, 'shadow': shadow}) if not dry else []
        wk = [r for r in recent if r.get('asof') and _d(r['asof']) > _d(day) - dt.timedelta(days=7) and r.get('kind') not in ('too_frequent', 'put_fail')]
        if len(wk) > 2 and not dry:
            _log({'asof': day, 'kind': 'too_frequent', 'n_7d': len(wk), 'note': '주 2회 넘음 — 전략실이 문턱(T_4W·T_PEAK)을 올림'})
        if not shadow:
            made.append(make_card(day, kind, d, line, cur))
    if made and not dry:
        try:
            import digest
            digest.put_cards(made)
        except Exception as e:  # noqa: BLE001
            _log({'asof': day, 'kind': 'put_fail', 'err': f'{type(e).__name__}: {e}'[:200]})
    if not dry:
        os.makedirs(os.path.dirname(sp), exist_ok=True)
        st.update(asof=cur['asof'], last=cur)
        json.dump(st, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return hits


# ── 수집 공백 ──
def bdays_between(a, b):
    n, d = 0, a
    while d < b:
        d += dt.timedelta(days=1)
        n += d.weekday() < 5
    return n


def stale(today=None):
    """(공백 영업일, 기준 날짜) — 마지막 값 날짜와 마지막으로 값이 바뀐 날 중 이른 쪽(DRAMeXchange 화면이 안 바뀐 날도 잡음)."""
    s = [r for r in rows(SPOT) if 'gemini' not in str(r.get('src') or '')]
    if not s:
        return None, None
    today = today or dt.datetime.now(KST).date()
    changed = s[0]['date']
    for a, b in zip(s, s[1:]):
        if b['value'] != a['value']:
            changed = b['date']
    ref = min(_d(s[-1]['date']), _d(changed))
    return bdays_between(ref, today), ref.isoformat()


def stale_letter(today=None):
    n, ref = stale(today)
    if n is None or n <= STALE_BDAYS:
        return None
    sp = _state_path()
    try:
        st = json.load(open(sp, encoding='utf-8'))
    except (OSError, ValueError):
        st = {}
    if st.get('stale_ref') == ref:
        return None
    now = dt.datetime.now(KST)
    d = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox')
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, f'{now:%Y%m%d-%H%M}-hq-서버디램-수집공백.md')
    open(f, 'w', encoding='utf-8').write(
        f'# 서버 RDIMM 현물가 수집 공백 {n}영업일 (자동 — memory_srv)\n\n- 보낸 곳: hq(서버 feed-industry · core/thesis/memory_srv.py)\n'
        f'- 받는 곳: hq\n- 급함: 다음 정기\n- 종류: 알림\n\n'
        f'`{SPOT}`에 {ref} 뒤로 새 값(또는 바뀐 값)이 {n}영업일 없다. DRAMeXchange 첫 화면 표가 바뀌었거나 휴장·차단일 수 있다.\n\n'
        f'대안: ① feed-industry 로그의 dram 오류 확인 ② 화면 구조가 바뀌었으면 feed_industry.dram()의 tb_*SpotPrice 정규식 고침 '
        f'③ 그동안은 제미나이 월 1회 일감으로 주간 값을 메움(memory_srv.py backfill).\n')
    st['stale_ref'] = ref
    os.makedirs(os.path.dirname(sp), exist_ok=True)
    json.dump(st, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return f


# ── 제미나이 백필 ──
def _good_src(src):
    s = str(src or '').strip()
    return bool(s) and '[추정]' not in s and '추정' not in s and re.search(r'https?://|\w+\.\w+', s) is not None


def _period_date(p):
    p = str(p or '').strip().upper()
    m = re.fullmatch(r'(\d{4})Q([1-4])', p)
    if m:
        y, q = int(m.group(1)), int(m.group(2))
        end = dt.date(y + (q == 4), 1 if q == 4 else q * 3 + 1, 1) - dt.timedelta(days=1)
        return end.isoformat()
    m = re.fullmatch(r'(\d{4})-(\d{2})', p)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
        if not 1 <= mo <= 12:
            return None
        end = dt.date(y + (mo == 12), 1 if mo == 12 else mo + 1, 1) - dt.timedelta(days=1)
        return end.isoformat()
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', p):
        try:
            return dt.date.fromisoformat(p).isoformat()
        except ValueError:
            return None
    return None


def backfill(path=GEM_OUT, tag='gemini-backfill'):
    """{'spot':n,'contract':n,'qoq':n,'skipped':n} — 출처 없음·[추정]·숫자 아님은 건너뜀, 이미 있는 날짜는 덮지 않음."""
    try:
        raw = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return None
    if isinstance(raw, dict) and isinstance(raw.get('result'), (dict, str)):
        raw = raw['result'] if isinstance(raw['result'], dict) else json.loads(raw['result'])
    known = dt.datetime.now(KST).isoformat(timespec='seconds')
    res = {'spot': 0, 'contract': 0, 'qoq': 0, 'skipped': 0}
    have = {r['date'][:10] for r in ledger.get_series(SPOT).get(SPOT) or []}
    sp = []
    for r in raw.get('rdimm_spot') or []:
        v, w = _num(r.get('usd')), str(r.get('week') or '')[:10]
        if v is None or v <= 0 or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', w) or not _good_src(r.get('src')) or '추정' in json.dumps(r, ensure_ascii=False):
            res['skipped'] += 1
            continue
        if w in have:
            continue
        sp.append({'date': w, 'value': v, 'known_at': known, 'src': tag})
    res['spot'] = ledger.put_series(SPOT, sp)
    con, qoq = [], []
    for r in raw.get('server_contract') or []:
        d = _period_date(r.get('period'))
        if not d or not _good_src(r.get('src')) or '추정' in json.dumps(r, ensure_ascii=False):
            res['skipped'] += 1
            continue
        v = _num(r.get('usd'))
        if v is not None and v > 0:
            gb = _num(r.get('gb')) or (64 if re.search(r'64\s*GB', json.dumps(r, ensure_ascii=False), re.I) else 32)
            con.append({'date': d, 'value': round(v * 32 / gb, 2), 'known_at': known, 'src': tag})
        q = _num(r.get('qoq_pct'))
        if q is not None:
            qoq.append({'date': d, 'value': q, 'known_at': known, 'src': tag})
    res['contract'] = ledger.put_series(CONTRACT, con)
    res['qoq'] = ledger.put_series(CONTRACT_QOQ, qoq)
    ledger.register(CONTRACT, src='trendforce', unit='달러(32GB 환산)', freq='월·분기', axis=['semi'], history='2024~(제미나이 백필, 출처 달린 값만)',
                    note='서버 DDR5 RDIMM 계약가(TrendForce 월간 Server DIMM 요약 등) — 64GB 값은 32GB로 환산. 현물÷계약 비율의 분모. 값은 서버에만')
    ledger.register(CONTRACT_QOQ, src='trendforce', unit='% 전분기비', freq='분기', axis=['semi'], history='2024~(제미나이 백필)',
                    note='서버 DDR5 RDIMM 계약가 전분기 대비(값이 없고 변화율만 있을 때)')
    return res


REQ_DIR = os.path.join(HUB, 'core', 'agents', 'tasks', 'req')
CONTRACT_DAY = 5   # 달마다 5일 이후 첫 실행에 한 장(전달 말 TrendForce 월간 계약가 요약이 나온 뒤)


def contract_req_id(today):
    return f'{today:%Y%m}01-gem-server-dram-contract'


def contract_req(today=None):
    """12/9 전략실 판정 0652: 서버 DDR5 RDIMM 계약가 월 1회 제미나이 일감 — 달마다 한 장(이미 있으면 안 씀).
    결과 out/<id>.gemini.json은 EXTRA_OUTS(-server-dram-contract)로 run()이 backfill(출처 없는 값·[추정]은 안 넣음).
    돌려줌: 쓴 경로 또는 None. feed-industry 커밋 경로에 req가 있어 서버가 올림 → agent-tasks가 주움."""
    today = today or dt.datetime.now(KST).date()
    if today.day < CONTRACT_DAY:
        return None
    rid = contract_req_id(today)
    path = os.path.join(REQ_DIR, rid + '.json')
    out = os.path.join(os.path.dirname(GEM_OUT), rid + '.gemini.json')
    if os.path.exists(path) or os.path.exists(out):
        return None
    y, m = today.year, today.month
    since = f'{y - 1 if m <= 3 else y}-{(m - 3 - 1) % 12 + 1:02d}'
    req = {
        'id': rid, 'to': 'gemini', 'kind': 'research', 'want': 'json', 'timeout_min': 30,
        'title': f'서버 DDR5 RDIMM 계약가 월간 갱신 {y}-{m:02d}',
        'use': '전략실 판정 0652 — memory_srv.py 현물÷계약 비율의 분모(dram:server_rdimm_contract), run()이 backfill',
        'prompt': (f'서버용 DDR5 RDIMM(32GB 또는 64GB) 계약가를 {since}부터 지금까지 월·분기 값으로 모아라. '
                   '공개 출처(TrendForce 월간 Server DRAM/DIMM 계약가 요약·분기 전망 보도자료, DRAMeXchange Contract Price 표, '
                   '보도에 인용된 수치)만. 값이 없고 전분기 대비 변화율만 있으면 qoq_pct만 채운다. 64GB 값이면 gb에 64. '
                   '숫자마다 출처 주소와 날짜, 확인 못 한 값은 [추정]. 출력 JSON: '
                   '{"server_contract":[{"period":"YYYY-MM 또는 YYYYQn","usd":null,"gb":32,"qoq_pct":null,"src":""}],'
                   '"rdimm_spot":[{"week":"YYYY-MM-DD","usd":0,"src":""}],"notes":""} — rdimm_spot은 같은 기간 주간 현물이 출처와 함께 보이면만.'),
    }
    os.makedirs(REQ_DIR, exist_ok=True)
    json.dump(req, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return path


def run():
    """feed-industry가 dram() 다음에 부름. 실패해도 feed를 멈추지 않는다 — 오류 문장 목록만 돌려줌."""
    errs = []
    sp = _state_path()
    try:
        st = json.load(open(sp, encoding='utf-8'))
    except (OSError, ValueError):
        st = {}
    try:
        if os.path.exists(GEM_OUT) and st.get('gem_done') != os.path.getmtime(GEM_OUT):
            r = backfill(GEM_OUT)
            st = json.load(open(sp, encoding='utf-8')) if os.path.exists(sp) else {}
            st['gem_done'], st['gem_result'] = os.path.getmtime(GEM_OUT), r
            os.makedirs(os.path.dirname(sp), exist_ok=True)
            json.dump(st, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        # 덧붙인 결과(드라이브 지시서로 온 제미나이 정리 등) — 같은 틀이면 파일마다 한 번씩
        for f in EXTRA_OUTS():
            done = st.get('extra_done') or {}
            k = os.path.basename(f)
            if done.get(k) == os.path.getmtime(f):
                continue
            r = backfill(f, tag='gemini-backfill-drive')
            st = json.load(open(sp, encoding='utf-8')) if os.path.exists(sp) else {}
            st.setdefault('extra_done', {})[k] = os.path.getmtime(f)
            st.setdefault('extra_result', {})[k] = r
            os.makedirs(os.path.dirname(sp), exist_ok=True)
            json.dump(st, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    except Exception as e:  # noqa: BLE001
        errs.append(f'dram_srv backfill: {e}'[:120])
    try:
        contract_req()
    except Exception as e:  # noqa: BLE001
        errs.append(f'dram_srv contract_req: {e}'[:120])
    for f in (alerts, stale_letter):
        try:
            f()
        except Exception as e:  # noqa: BLE001
            errs.append(f'dram_srv {f.__name__}: {e}'[:120])
    return errs


def selftest():
    import tempfile
    tmp = tempfile.mkdtemp()
    os.environ['SEOKS_DATA_DIR'] = tmp
    base = dt.date(2026, 10, 1)
    vals = [100 + i for i in range(30)] + [129 - 2 * i for i in range(20)]
    ds = []
    d = base
    for v in vals:
        while d.weekday() >= 5:
            d += dt.timedelta(days=1)
        ds.append({'date': d.isoformat(), 'value': float(v)})
        d += dt.timedelta(days=1)
    m = compute(ds, [{'date': '2026-10-31', 'value': 120.0}])
    assert m['chg_4w'] is not None and m['chg_4w'] < 0 and m['vs_peak'] < 0 and m['ratio'] < 1, m
    t = triggers({'chg_4w': 5, 'ratio': 1.05, 'vs_peak': -15}, {'chg_4w': -11, 'ratio': 0.95, 'vs_peak': -21, 'peak_date': 'x'})
    assert {k for k, _, _ in t} == {'sign', 'band', 'cross', 'peak20'}, t
    assert triggers({'chg_4w': -11, 'ratio': 0.9, 'vs_peak': -25}, {'chg_4w': -12, 'ratio': 0.9, 'vs_peak': -26}) == []
    assert _period_date('2025-13') is None and _period_date('2025Q4') == '2025-12-31' and _period_date('2024-02') == '2024-02-29'
    g = os.path.join(tmp, 'g.json')
    json.dump({'rdimm_spot': [{'week': '2025-01-06', 'usd': 150, 'src': 'https://www.trendforce.com/x'},
                              {'week': '2025-01-13', 'usd': 151, 'src': '[추정]'},
                              {'week': '2025-01-20', 'usd': 152, 'src': ''}],
               'server_contract': [{'period': '2025Q1', 'usd': 300, 'src': 'TrendForce 64GB https://t.co/a'},
                                   {'period': '2025Q2', 'qoq_pct': 8, 'src': 'https://www.trendforce.com/y'}]}, open(g, 'w'))
    r = backfill(g)
    assert r == {'spot': 1, 'contract': 1, 'qoq': 1, 'skipped': 2}, r
    assert rows(CONTRACT)[0]['value'] == 150.0
    assert backfill(g)['spot'] == 0  # 같은 날짜는 다시 안 넣음
    ledger.put_series(SPOT, [{'date': x['date'], 'value': x['value']} for x in ds])
    n, ref = stale(today=_d(ds[-1]['date']) + dt.timedelta(days=14))
    assert n == 10, (n, ref)
    hits = alerts(today=dt.date(2027, 1, 5))
    assert isinstance(hits, list)
    ind = indicator()
    assert ind['status'] == '그림자' and ind['dir'] in ('오름', '내림', '보합'), ind
    global REQ_DIR, GEM_OUT
    keep, REQ_DIR = REQ_DIR, os.path.join(tmp, 'req')
    keep_g, GEM_OUT = GEM_OUT, os.path.join(tmp, 'out', os.path.basename(GEM_OUT))   # 실제 out/에 결과가 생겨도 시험이 흔들리지 않게(12/20 B 점검 2차)
    try:
        assert contract_req(dt.date(2026, 12, 3)) is None                     # 5일 전엔 안 씀
        p1 = contract_req(dt.date(2026, 12, 9))
        assert p1 and p1.endswith('20261201-gem-server-dram-contract.json') and '2026-09' in open(p1, encoding='utf-8').read()
        assert contract_req(dt.date(2026, 12, 20)) is None                    # 같은 달 두 번 안 씀
        assert contract_req(dt.date(2027, 2, 5)).endswith('20270201-gem-server-dram-contract.json')
        assert '2026-11' in open(os.path.join(REQ_DIR, '20270201-gem-server-dram-contract.json'), encoding='utf-8').read()
    finally:
        REQ_DIR, GEM_OUT = keep, keep_g
    print('selftest ok', m, ind['dir'])


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'show'
    if cmd == 'selftest':
        selftest()
    elif cmd == 'run':
        print(json.dumps(run(), ensure_ascii=False))
    elif cmd == 'backfill':
        print(json.dumps(backfill(sys.argv[2] if len(sys.argv) > 2 else GEM_OUT), ensure_ascii=False))
    else:
        print(json.dumps(indicator(), ensure_ascii=False, indent=1))
