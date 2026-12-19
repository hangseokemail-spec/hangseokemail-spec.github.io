#!/usr/bin/env python3
"""자산관리사 비중 — 서버 채점·판단 재료 (O-hq-점선면, B 일감 20261208-2010 '비중 서버로 간단히').

석스님 12/8 20:06 "비중은 그냥 서버로 넘겨도 되" — 비중(종목→%)만, 금액은 어디에도 두지 않는다.
정본: 비공개 seoks-ledger wealth/weights/latest.json(전략실이 고치거나, 자산관리사 화면이 보낸 것을 서버가 넣음).
12/14 수신기 판정 1: 채점·판단 재료는 장부 wealth/db/holdings.json 보유+시세로 코드가 만든 비중을 먼저 쓴다(book_weights —
ask_api.weights 재사용, 미국 계좌 = kind 'overseas'). 장부·시세가 없는 묶음만 latest.json.
공개 허브에는 숫자를 남기지 않는다 — 이 코드는 읽고 계산할 뿐, 결과는 seoks-ledger와 서버 자료 폴더에만 쓴다.

  python3 core/wealth/score.py run --ledger <seoks-ledger> [--hub <허브>] [--data /srv/seoks/state/radar-data]
    ① 받은 비중(<data>/wealth/in/pending.json — 레이더 API가 POST /api/wealth/weights로 받아 둔 것)
       → <ledger>/wealth/weights/latest.json·<해-W주>.json (같은 비중이면 안 씀)
    ② latest.json 채점 → <ledger>/wealth/score.json (미국 계좌·가족 전체 따로: 반도체 3분의 1 이상, 상품 한 개 25% 이하,
       개별주 한 개 20% 이하 — 자산관리사 화면 원칙과 같은 값)
    ③ 판단 재료 → <ledger>/wealth/feed.json (채점 문장 + 보유 종목에 걸린 경보 + 논리 카드 상태 + 모델 방어 단계 + 일정)
    ④ feed.json을 <data>/wealth/feed.json으로(로그인한 브라우저가 GET /api/wealth/feed로 받음)
  python3 core/wealth/score.py score --weights <파일>   # 채점만 출력(시험)
표준 라이브러리만. 화면 문장은 코드가 만든다(토큰 0) — core/WRITING.md 1-1(설계 이름 안 씀).
"""
import argparse, datetime as dt, json, math, os, re, shutil, sys

KST = dt.timezone(dt.timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))

SCOPES = {'us': '미국 계좌', 'family': '가족 전체'}
SCOPE_ALIAS = {'us': 'us', 'usa': 'us', 'meritz': 'us', 'rule': 'us', '미국': 'us', '미국 계좌': 'us', '미국계좌': 'us', '메리츠': 'us',
               'family': 'family', 'all': 'family', 'total': 'family', '가족': 'family', '가족 전체': 'family', '가족전체': 'family', '전체': 'family'}
AXES = ('ai', 'semi', 'cyber', 'other', 'cash')
AXIS_KO = {'ai': 'AI·빅테크', 'semi': '반도체', 'cyber': '사이버보안', 'other': '세 축 밖', 'cash': '현금'}
CLS = ('stock', 'etf', 'fund', 'bond', 'mixed', 'cash')
AXIS_NORM = {'반도체': 'semi', 'AI': 'ai', 'AI·빅테크': 'ai', '빅테크': 'ai', '사이버보안': 'cyber', '보안': 'cyber', '현금': 'cash', '그 밖': 'other', '기타': 'other'}
CLS_NORM = {'개별주': 'stock', 'ETF': 'etf', '펀드': 'fund', '채권': 'bond', '채권·현금성': 'bond', '혼합': 'mixed', '현금': 'cash'}
# 원칙(자산관리사 wealth/app.js DEF_RULES와 같은 값 — 석스님 12/8 결정 '반도체 1/3·상품 25%' + 화면의 개별주 상한)
RULES = {'semi_min': 100 / 3, 'product_max': 25.0, 'single_max': 20.0}
KEY_RE = re.compile(r'^[A-Za-z0-9가-힣][A-Za-z0-9가-힣._:\-]{0,23}$')
# 금액·수량으로 보이는 칸 이름 — 어디에 있든 거절
MONEY_RE = re.compile(r'amount|value|total|qty|quantity|shares|price|cost|krw|usd|won|money|balance|금액|평가|수량|잔고|원화|달러|가격', re.I)
MAX_BODY, MAX_KEYS = 32 * 1024, 150


def now():
    return dt.datetime.now(KST)


def iso_week(d=None):
    y, w, _ = (d or now()).isocalendar()
    return f'{y}-W{w:02d}'


# ───────────── 받기(레이더 API 서버 안에서 부름 — 사용자 seoks-radar) ─────────────
class Reject(Exception):
    pass


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _keys(d, allowed, where):
    """칸 이름 검사 — 금액·수량처럼 보이면 그 뜻으로, 아니면 모르는 칸으로 거절(종목 키는 여기서 보지 않음 — 금액 낱말이 든 티커)."""
    for k in d:
        if k in allowed:
            continue
        if MONEY_RE.search(str(k)):
            raise Reject(f'{where}{k}: 금액·수량은 받지 않아요 — 비중(%)만')
        raise Reject(f'{where}{k}: 모르는 칸')


def check_post(raw):
    """POST 본문(bytes) → 정리된 {scopes:{us|family:{weights:{키:%}, meta:{키:{axis,cls}}, asof}}}. 틀리면 Reject."""
    if len(raw) > MAX_BODY:
        raise Reject('너무 큼')
    try:
        body = json.loads(raw.decode('utf-8'))
    except Exception:
        raise Reject('JSON이 아님')
    if not isinstance(body, dict) or not isinstance(body.get('scopes'), dict) or not body['scopes']:
        raise Reject('scopes가 없음')
    _keys(body, {'v', 'scopes', 'asof'}, '')
    out = {}
    for sid, sc in body['scopes'].items():
        if sid not in SCOPES or not isinstance(sc, dict):
            raise Reject(f'계좌 묶음은 us·family만: {sid}')
        _keys(sc, {'weights', 'meta', 'asof'}, f'{sid}.')
        ws = sc.get('weights')
        if not isinstance(ws, dict) or not ws or len(ws) > MAX_KEYS:
            raise Reject(f'{sid}: weights가 비었거나 너무 많음')
        clean = {}
        for k, v in ws.items():
            if not KEY_RE.match(str(k)):
                raise Reject(f'{sid}: 종목 키 모양이 틀림')
            if not _num(v):
                raise Reject(f'{sid}: 비중은 숫자만')
            if v < 0 or v > 100:
                raise Reject(f'{sid}: 0~100% 밖의 값 — 금액으로 보이는 값은 받지 않아요')
            clean[str(k)] = round(float(v), 2)
        tot = sum(clean.values())
        if tot > 100.5 or tot <= 1.5:   # 1.5 이하는 다시 읽을 때(load_weights) 0~1 비율로 보고 100배 하는 값 — 받는 쪽도 같은 경계로(12/20)
            raise Reject(f'{sid}: 비중 합이 {tot:.1f}% — 퍼센트 합은 100 안팎이어야 해요')
        meta = {}
        if not isinstance(sc.get('meta') or {}, dict):
            raise Reject(f'{sid}: meta 모양이 틀림')
        for k, m in (sc.get('meta') or {}).items():
            if k not in clean or not isinstance(m, dict):
                raise Reject(f'{sid}: meta는 보낸 종목의 axis·cls만')
            _keys(m, {'axis', 'cls'}, f'{sid}.meta.')
            a, c = m.get('axis'), m.get('cls')
            if (a is not None and a not in AXES) or (c is not None and c not in CLS):
                raise Reject(f'{sid}: axis·cls 값이 틀림')
            meta[k] = {x: y for x, y in (('axis', a), ('cls', c)) if y}
        asof = str(sc.get('asof') or body.get('asof') or '')[:10]
        if asof and not re.match(r'^\d{4}-\d{2}-\d{2}$', asof):
            raise Reject('asof는 YYYY-MM-DD')
        out[sid] = {'weights': clean, 'meta': meta, 'asof': asof or f'{now():%Y-%m-%d}'}
    return {'scopes': out}


def _mkdir(p):
    """서비스(seoks-radar)와 실행기(seoks)가 같은 그룹 seoks-rq로 함께 쓰는 폴더 — 2770."""
    os.makedirs(p, exist_ok=True)
    try:
        os.chmod(p, 0o2770)
    except OSError:
        pass


def _write(p, obj, mode=0o660):
    _mkdir(os.path.dirname(p))
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    try:
        os.chmod(tmp, mode)
    except OSError:
        pass
    os.replace(tmp, p)


def put_pending(data, rec):
    """받은 비중을 <data>/wealth/in/pending.json에 묶음별로 덮어 둔다(실행기 작업이 장부로 옮기고 지움)."""
    p = os.path.join(data, 'wealth', 'in', 'pending.json')
    cur = {}
    try:
        cur = json.load(open(p, encoding='utf-8'))
    except Exception:
        pass
    sc = dict(cur.get('scopes') or {})
    sc.update(rec['scopes'])
    _write(p, {'received_at': now().isoformat(timespec='seconds'), 'src': '자산관리사 화면', 'scopes': sc})
    return sorted(rec['scopes'])


def read_feed(data):
    p = os.path.join(data, 'wealth', 'feed.json')
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return None


# ───────────── 정본 읽기(형식을 너그럽게 — 전략실이 손으로 쓴 판도) ─────────────
def _rows(obj):
    """{키:%} · {weights:{…}|[…]} · [{ticker|key|sym, w|weight|pct, axis, cls}] · [[키, %]] → [(키, 값, meta)]."""
    if isinstance(obj, dict) and 'weights' in obj:
        rows = _rows(obj['weights'])
        meta = obj.get('meta') or {}
        return [(k, v, {**m, **(meta.get(k) or {})}) for k, v, m in rows]
    if isinstance(obj, dict):
        return [(str(k), float(v), {}) for k, v in obj.items() if _num(v)]
    out = []
    for r in obj or []:
        if isinstance(r, (list, tuple)) and len(r) >= 2 and _num(r[1]):
            out.append((str(r[0]), float(r[1]), {}))
        elif isinstance(r, dict):
            k = r.get('key') or r.get('ticker') or r.get('sym') or r.get('code') or r.get('종목')
            v = next((r[x] for x in ('w', 'weight', 'weight_pct', 'pct', '비중') if _num(r.get(x))), None)
            if k and v is not None:
                out.append((str(k), float(v), {x: r[x] for x in ('axis', 'cls') if r.get(x)}))
    return out


def load_weights(path):
    """→ {scope: {'asof', 'rows': [{key, pct, axis?, cls?}]}}, 못 읽으면 {}."""
    try:
        j = json.load(open(path, encoding='utf-8'))
    except Exception:
        return {}
    src = j.get('scopes') or j.get('accounts') or j if isinstance(j, dict) else {}
    out = {}
    for k, v in (src.items() if isinstance(src, dict) else []):
        sid = SCOPE_ALIAS.get(str(k).strip().lower()) or SCOPE_ALIAS.get(str(k).strip())
        if not sid or sid in out:
            continue
        rows = _rows(v)
        if not rows:
            continue
        tot = sum(x[1] for x in rows)
        mul = 100.0 if tot <= 1.5 else 1.0   # 0~1 비율로 적힌 판도 받음
        asof = (v.get('asof') if isinstance(v, dict) else None) or j.get('asof') or j.get('updated') or ''
        out[sid] = {'asof': str(asof)[:10], 'rows': [{'key': a, 'pct': round(b * mul, 2), **m} for a, b, m in rows]}
    return out


# ───────────── 분류 ─────────────
class Classifier:
    def __init__(self, hub):
        self.axes, self.uni = {}, {}
        try:
            self.axes = json.load(open(os.path.join(hub, 'core', 'thesis', 'axes.json'), encoding='utf-8'))
        except Exception:
            pass
        try:
            for it in json.load(open(os.path.join(hub, 'stock', 'data', 'universe.json'), encoding='utf-8'))['items']:
                self.uni[it['k']] = it
        except Exception:
            pass

    def axis(self, key):
        """자산관리사 axisOf와 같은 순서: 현금 → 감시 목록(반도체·보안·AI) → 종목 정보 묶음·이름."""
        if key.startswith('CASH_'):
            return 'cash'
        for ax in ('semi', 'cyber', 'ai'):
            if key in ((self.axes.get(ax) or {}).get('watch') or []):
                return ax
        it = self.uni.get(key) or {}
        g, n = it.get('g') or '', f"{it.get('n') or ''}"
        if g == '반도체' or re.search(r'반도체|semiconductor', n, re.I):
            return 'semi'
        if g == '사이버보안' or re.search(r'보안|사이버|cyber|security', n, re.I):
            return 'cyber'
        if g == '빅테크' or re.search(r'인공지능|빅테크|나스닥100|테크TOP|\bAI\b', n, re.I):
            return 'ai'
        return 'other'

    def cls(self, key):
        if key.startswith('CASH_'):
            return 'cash'
        t = (self.uni.get(key) or {}).get('t')
        return 'etf' if t in ('etf', 'fund') else 'stock'   # 모르면 개별주(Stock exposure()와 같음)


# ───────────── 채점 ─────────────
def score_scope(sid, sc, C):
    rows = []
    for r in sc['rows']:
        a = AXIS_NORM.get(r.get('axis'), r.get('axis'))
        c = CLS_NORM.get(r.get('cls'), r.get('cls'))
        rows.append({'key': r['key'], 'pct': r['pct'], 'axis': a if a in AXES else C.axis(r['key']), 'cls': c if c in CLS else C.cls(r['key'])})
    ax = {a: 0.0 for a in AXES}
    for r in rows:
        ax[r['axis']] = ax.get(r['axis'], 0.0) + r['pct']
    ax = {a: round(v, 1) for a, v in ax.items()}
    semi = ax['semi']
    over_p = [{'key': r['key'], 'pct': r['pct']} for r in rows if r['cls'] not in ('stock', 'cash') and r['pct'] > RULES['product_max'] + 1e-9]
    over_s = [{'key': r['key'], 'pct': r['pct']} for r in rows if r['cls'] == 'stock' and r['pct'] > RULES['single_max'] + 1e-9]
    checks = {
        'semi_min': {'ok': semi >= RULES['semi_min'] - 0.05, 'value': semi, 'line': round(RULES['semi_min'], 1), 'gap_pp': round(semi - RULES['semi_min'], 1)},
        'product_max': {'ok': not over_p, 'line': RULES['product_max'], 'over': over_p},
        'single_max': {'ok': not over_s, 'line': RULES['single_max'], 'over': over_s},
    }
    kept = sum(1 for c in checks.values() if c['ok'])
    return {'name': SCOPES[sid], 'asof': sc.get('asof'), 'src': sc.get('src') or 'weights', 'unpriced': sc.get('unpriced', 0), 'n': len(rows), 'sum_pct': round(sum(r['pct'] for r in rows), 1),
            'axis_pct': ax, 'checks': checks, 'kept': kept, 'of': len(checks), 'rows': rows}


def score_all(W, C):
    out = {}
    for sid in SCOPES:
        if sid in W and W[sid].get('empty'):
            out[sid] = {'name': SCOPES[sid], 'status': '보유 없음', 'src': 'book'}
        else:
            out[sid] = score_scope(sid, W[sid], C) if sid in W else {'name': SCOPES[sid], 'status': '입력 대기'}
    return out


def _f(x):
    return f'{x:.1f}'.rstrip('0').rstrip('.')


def rule_lines(S):
    """채점 → 읽는 문장(결론 먼저, 숫자에 뜻). 설계 이름 없이."""
    out = []
    for sid in SCOPES:
        s = S.get(sid) or {}
        nm = SCOPES[sid]
        if s.get('status') == '입력 대기':
            out.append({'kind': 'rule', 'scope': sid, 'level': 'info', 'text': f'{nm} 비중이 아직 들어오지 않아 이 계좌 묶음은 점검을 비워 둔다.'})
            continue
        if s.get('status') == '보유 없음':
            out.append({'kind': 'rule', 'scope': sid, 'level': 'info', 'text': f'{nm}는 장부에 보유도 예수금도 없어 이 계좌 묶음은 점검을 비워 둔다.'})
            continue
        c = s['checks']
        sm = c['semi_min']
        if sm['ok']:
            out.append({'kind': 'rule', 'scope': sid, 'level': 'ok',
                        'text': f'{nm}의 반도체 비중은 {_f(sm["value"])}%로, 정해 둔 3분의 1 이상을 지키고 있다({s["asof"]} 비중).'})
        else:
            out.append({'kind': 'rule', 'scope': sid, 'level': 'warn',
                        'text': f'{nm}의 반도체 비중은 {_f(sm["value"])}%로, 정해 둔 3분의 1보다 {_f(-sm["gap_pp"])}%p 모자란다({s["asof"]} 비중). 다음에 넣는 돈의 자리를 먼저 정할 일이다.'})
        for k, lab in (('product_max', 'ETF 같은 상품'), ('single_max', '개별 종목')):
            ov = c[k]['over']
            if ov:
                names = ', '.join(f'{o["key"]} {_f(o["pct"])}%' for o in ov)
                out.append({'kind': 'rule', 'scope': sid, 'level': 'warn',
                            'text': f'{nm}에서 {lab} 한 개가 {_f(c[k]["line"])}%를 넘었다: {names}. 한 곳에 몰린 만큼 그 하나가 흔들릴 때 계좌 전체가 같이 흔들린다.'})
    return out


# ───────────── 판단 재료 ─────────────
def _load(p, default=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return default


def alert_lines(L, S, watch_all=frozenset(), days=45):
    """보유 종목(또는 갖고 있는 축의 대표 ETF)에 걸린 '고점 대비 −20%인데 실적 근거는 멀쩡' 줄."""
    held, axes_held = {}, set()
    for sid in SCOPES:
        for r in (S.get(sid) or {}).get('rows') or []:
            held.setdefault(r['key'], set()).add(sid)
            if r['pct'] > 0 and r['axis'] in ('ai', 'semi', 'cyber'):
                axes_held.add(r['axis'])
    since = (now() - dt.timedelta(days=days)).strftime('%Y-%m-%d')
    out, raw = [], []
    p = os.path.join(L, 'thesis', 'alerts.jsonl')
    if not os.path.exists(p):
        return out, raw
    for ln in open(p, encoding='utf-8'):
        try:
            a = json.loads(ln)
        except ValueError:
            continue
        if str(a.get('asof') or '') < since:
            continue
        mine = a.get('sym') in held
        axis_etf = a.get('axis') in axes_held and a.get('sym') not in watch_all   # 갖고 있는 축의 대표 ETF 줄(감시 종목 줄이 아님)
        if not (mine or axis_etf):
            continue
        raw.append({**a, 'held_in': sorted(held.get(a.get('sym'), []))})
        q = a.get('questions') or []
        qs = ' '.join(f'{"①②③"[i]} {x}' for i, x in enumerate(q[:3]))
        who = f'갖고 있는 {a["sym"]}' if mine else f'{AXIS_KO.get(a.get("axis"), "")} 대표 ETF {a["sym"]}'
        out.append({'kind': 'alert', 'level': 'warn', 'sym': a.get('sym'), 'axis': a.get('axis'), 'asof': a.get('asof'),
                    'text': f'{who}가 1년 고점({a.get("peak")})보다 {_f(-float(a.get("dd") or 0))}% 내려왔다({a.get("asof")} 종가). '
                            f'그런데 이 축의 실적 근거는 아직 무너지지 않았다 — 주가가 먼저 등을 돌린 모양이다. '
                            f'미리 정한 대로 더 사지 않고 먼저 따져 볼 것: {qs}'.strip()})
    return out, raw


def insider_lines(hub, S):
    """보유 종목의 최근 30일 내부자 장내 매수·매도(사실 숫자만) — 공개 요약 core/data/insider_board.json(sec_boards.py)에서
    보유 종목만 골라 이 비공개 재료 안에서만 맞춘다(보유는 허브에 쓰지 않음). 12/19 전략실 인계 4."""
    B_ = _load(os.path.join(hub, 'core', 'data', 'insider_board.json'), {}) or {}
    syms = B_.get('syms') or {}
    held = {}
    for sid in SCOPES:
        for r in (S.get(sid) or {}).get('rows') or []:
            if (r.get('pct') or 0) > 0:
                held.setdefault(str(r['key']).upper().replace('.', '-'), set()).add(sid)
    out, raw = [], {}
    for t in sorted(held):
        x = syms.get(t)
        if not x or not (x.get('buy_n') or x.get('sell_n')):
            continue
        raw[t] = dict(x, held_in=sorted(held[t]))
        parts = []
        if x.get('buy_n'):
            parts.append(f'장내 매수 {x["buy_n"]}건 {_usd(x.get("buy_usd"))}')
        if x.get('sell_n'):
            parts.append(f'장내 매도 {x["sell_n"]}건 {_usd(x.get("sell_usd"))}(10만 달러 이상 건)')
        last = str(x.get('last') or '')[5:].replace('-', '/')
        out.append({'kind': 'insider', 'level': 'info', 'sym': t, 'asof': B_.get('asof'),
                    'text': f'갖고 있는 {t}의 최근 {B_.get("win") or 30}일 내부자 거래: ' + ' · '.join(parts) +
                            (f' — SEC Form 4 공시 {x.get("n30")}건, 마지막 {last}' if x.get('n30') else '') + '. 사실 기록일 뿐 신호 점수는 아니다.'})
    return out, raw


def _usd(v):
    v = float(v or 0)
    return f'{v / 1e6:,.1f}백만 달러' if v >= 1e6 else f'{v / 1e3:,.0f}천 달러'


def card_state(L):
    out = {}
    for ax in ('ai', 'semi', 'cyber'):
        c = _load(os.path.join(L, 'thesis', f'{ax}.json'))
        if not c:
            continue
        e = c.get('expect_break') or {}
        ev = [i.get('evid_7d') or {} for i in c.get('indicators') or []]
        out[ax] = {'made': c.get('made'), 'touched': c.get('touched'), 'near': c.get('near'), 'missing': c.get('missing'),
                   'indicators': [{'name': i.get('name'), 'value': i.get('value'), 'unit': i.get('unit'), 'status': i.get('status')} for i in c.get('indicators') or []],
                   'price_vs_market': {'etf': e.get('etf'), 'status': e.get('status'), 'value': e.get('value'), 'asof': e.get('asof')},
                   'evidence_7d': {'plus': sum(x.get('plus') or 0 for x in ev), 'minus': sum(x.get('minus') or 0 for x in ev)}}
    return out


def market_lines(cards, S):
    held = set()
    for sid in SCOPES:
        for a, v in ((S.get(sid) or {}).get('axis_pct') or {}).items():
            if v > 0:
                held.add(a)
    out = []
    for ax, c in cards.items():
        e = c['price_vs_market']
        if ax not in held or e.get('status') not in ('닿음', '근처'):
            continue
        if e['status'] == '닿음':
            t = f'{AXIS_KO[ax]}: 실적 근거는 그대로인데 주가가 시장보다 먼저 빠지고 있다. {e.get("etf")}가 S&P 500 대비 26주 저점을 새로 썼다({e.get("asof")} 종가).'
        else:
            t = f'{AXIS_KO[ax]}: {e.get("etf")}의 S&P 500 대비 흐름이 26주 저점에 {_f(abs(e.get("value") or 0))}%까지 다가왔다({e.get("asof")} 종가). 닿으면 더 사지 않고 판단부터 다시 본다.'
        out.append({'kind': 'market', 'axis': ax, 'level': 'warn' if e['status'] == '닿음' else 'info', 'text': t})
    return out


def defense(hub):
    t = _load(os.path.join(hub, 'core', 'model', 'target', 'today.json')) or {}
    return {'date': t.get('date'), 'stage': {k: v.get('stage') for k, v in (t.get('portfolios') or {}).items() if isinstance(v, dict)}}


def book_weights(L, hub):
    """장부 보유+시세 → load_weights와 같은 모양 {scope: {asof, rows, src, unpriced}} (12/14 수신기 판정 1 — 화면 비중 대신).
    미국 계좌 = 장부 accounts.json의 kind 'overseas' 계좌, 가족 전체 = 모든 계좌. 비중 계산은 ask_api.weights 그대로.
    화면 비중(latest.json)의 axis·cls 표시는 같은 키면 이어 받는다. 장부가 없거나 시세가 하나도 없으면 그 묶음은 비움."""
    h = _load(os.path.join(L, 'wealth', 'db', 'holdings.json'))
    if not isinstance(h, dict) or not isinstance(h.get('accounts'), dict) or not h['accounts']:
        return {}
    try:
        if HERE not in sys.path:
            sys.path.insert(0, HERE)
        import ask_api as A
    except Exception as e:  # noqa: BLE001 — 못 읽으면 화면 비중으로(알리고)
        print(f'장부 비중 못 만듦(ask_api 읽기): {type(e).__name__}', file=sys.stderr)
        return {}
    accs = (_load(os.path.join(L, 'wealth', 'db', 'accounts.json'), {}) or {}).get('accounts') or []
    us_ids = {a.get('id') for a in accs if isinstance(a, dict) and a.get('kind') == 'overseas'}
    old = load_weights(os.path.join(L, 'wealth', 'weights', 'latest.json'))
    meta = {sid: {r['key']: {x: r[x] for x in ('axis', 'cls') if r.get(x)} for r in sc['rows']} for sid, sc in old.items()}   # 묶음별(두 번째 시각)
    asof = str(h.get('asof') or '')[:10] or f'{now():%Y-%m-%d}'
    out = {}
    for sid, ids in (('us', us_ids), ('family', None)):
        sub = {k: v for k, v in h['accounts'].items() if isinstance(v, dict) and (ids is None or k in ids)}
        if not sub:
            continue
        cash = {}
        for v in sub.values():
            for cur, amt in ((v.get('cash') or {}).items() if isinstance(v.get('cash'), dict) else []):
                try:
                    cash[cur] = cash.get(cur, 0.0) + float(amt or 0)
                except (TypeError, ValueError):
                    pass
        try:
            H = A.held({'holdings': {'accounts': sub}}, 'all')
            W, unpriced = A.weights(H, hub, cash=cash)
        except Exception as e:  # noqa: BLE001
            print(f'장부 비중 못 만듦({SCOPES[sid]}): {type(e).__name__}', file=sys.stderr)
            continue
        if not H and not W:   # 장부를 제대로 읽었는데 보유·예수금이 모두 없음(전량 매도·출금) — 옛 화면 비중으로 되살리지 않음
            out[sid] = {'asof': asof, 'src': 'book', 'unpriced': 0, 'rows': [], 'empty': True}
            continue
        if H and not any(not w['t'].startswith('CASH_') for w in W):   # 보유는 있는데 시세가 하나도 없음 — 현금 100%로 채점하지 않고 화면 비중으로
            continue
        out[sid] = {'asof': asof, 'src': 'book', 'unpriced': len(unpriced),
                    'rows': [{'key': w['t'], 'pct': w['w'], **meta.get(sid, {}).get(w['t'], {})} for w in W]}
    return out


def build_feed(L, hub, C):
    # 12/14 수신기 판정 1: 장부 보유+시세 비중이 먼저, 없는 묶음만 화면 비중(latest.json)
    W = {**load_weights(os.path.join(L, 'wealth', 'weights', 'latest.json')), **book_weights(L, hub)}
    S = score_all(W, C)
    cards = card_state(L)
    watch_all = frozenset(s for x in ('ai', 'semi', 'cyber') for s in ((C.axes.get(x) or {}).get('watch') or []))
    al, raw = alert_lines(L, S, watch_all)
    sched = _load(os.path.join(L, 'wealth', 'schedule.json'), []) or []
    today = f'{now():%Y-%m-%d}'
    il, iraw = insider_lines(hub, S)
    lines = rule_lines(S) + al + market_lines(cards, S) + il
    head = next((x['text'] for x in lines if x['level'] == 'warn'), None) or '두 계좌 묶음 모두 정해 둔 비중 원칙 안에 있고, 갖고 있는 종목에 걸린 경고도 없다.'
    if not W:
        head = '비중이 아직 없어 점검을 비워 둔다.'
    elif not any('kept' in x for x in S.values()):   # 장부에 보유·예수금이 모두 없음(두 번째 시각 — 빈 장부를 '원칙 안'으로 쓰지 않게)
        head = '장부에 보유가 없어 비중 점검을 비워 둔다.'
    score = {sid: {k: v for k, v in s.items() if k != 'rows'} for sid, s in S.items()}
    return S, {
        'v': 1, 'asof': today, 'weights_asof': {sid: (S[sid] or {}).get('asof') for sid in SCOPES},
        # 이 재료가 본 포트 버전(port.json v) — 신선도(fresh_inputs)가 지금 포트와 견줌(12/14 금융고리 2차, Dot·피클·뮤즈 '버전 도장')
        'port_v': (_load(os.path.join(L, 'wealth', 'db', 'port.json'), {}) or {}).get('v'),
        'headline': head, 'lines': lines, 'score': score,
        'cards': cards, 'alerts': raw, 'insider': iraw, 'defense': defense(hub),
        'schedule': [x for x in sched if isinstance(x, dict) and str(x.get('date') or '') >= today][:12],
    }


# ───────────── 받은 비중 → 장부 ─────────────
def _same(a, b):
    ka, kb = {r['key']: r['pct'] for r in a['rows']}, {r['key']: r['pct'] for r in b['rows']}
    return set(ka) == set(kb) and all(abs(ka[k] - kb[k]) < 0.05 for k in ka)


def intake(L, data):
    """pending.json → 장부 latest.json(받은 묶음만 바꿈)·<주>.json. 바뀌었으면 True."""
    p = os.path.join(data, 'wealth', 'in', 'pending.json') if data else None
    if not p or not os.path.exists(p):
        return False, '받은 비중 없음'
    pend = _load(p)
    if not pend or not isinstance(pend.get('scopes'), dict):
        os.remove(p)
        return False, '받은 파일이 깨져 버림'
    lp = os.path.join(L, 'wealth', 'weights', 'latest.json')
    cur_raw = _load(lp, {}) or {}
    cur = load_weights(lp)
    t16 = lambda x: str(x or '').replace(' ', 'T')[:16]   # '2026-12-08 20:05'와 ISO를 같은 모양으로
    upd = t16(cur_raw.get('updated'))
    if upd and upd > t16(pend.get('received_at')):
        os.remove(p)
        return False, '장부가 받은 것보다 새것(전략실 손) — 받은 비중 버림'
    new = {sid: {'asof': sc['asof'], 'rows': [{'key': k, 'pct': v, **(sc.get('meta') or {}).get(k, {})} for k, v in sc['weights'].items()]}
           for sid, sc in pend['scopes'].items() if sid in SCOPES}
    if all(sid in cur and _same(cur[sid], new[sid]) for sid in new):
        os.remove(p)
        return False, '같은 비중 — 안 씀'
    merged = {**cur, **new}
    doc = {'v': 1, 'updated': pend.get('received_at') or now().isoformat(timespec='seconds'), 'src': pend.get('src') or '자산관리사 화면',
           'note': '비중(%)만 — 금액 없음. 정본(전략실도 고침). 형식: scopes.<us|family>.weights {종목: %} + meta {종목: {axis, cls}}',
           'scopes': {sid: {'name': SCOPES[sid], 'asof': sc['asof'],
                            'weights': {r['key']: r['pct'] for r in sc['rows']},
                            'meta': {r['key']: {x: r[x] for x in ('axis', 'cls') if r.get(x)} for r in sc['rows'] if r.get('axis') or r.get('cls')}}
                      for sid, sc in merged.items()}}
    os.makedirs(os.path.dirname(lp), exist_ok=True)
    for q in (lp, os.path.join(L, 'wealth', 'weights', f'{iso_week()}.json')):
        with open(q, 'w', encoding='utf-8') as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
    os.remove(p)
    return True, f'받은 비중 넣음: {", ".join(SCOPES[s] for s in new)}'


def _strip_made(d):
    return {k: v for k, v in (d or {}).items() if k != 'made'}


def run(L, hub, data):
    L = os.path.realpath(L)
    ok, msg = intake(L, data)
    C = Classifier(hub)
    S, feed = build_feed(L, hub, C)
    stamp = now().isoformat(timespec='minutes')
    sp, fp = os.path.join(L, 'wealth', 'score.json'), os.path.join(L, 'wealth', 'feed.json')
    score = {'v': 1, 'rules': {k: round(v, 2) for k, v in RULES.items()}, 'scopes': S}
    wrote = []
    for p, obj in ((sp, score), (fp, feed)):
        if _strip_made(_load(p)) != obj:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f:
                json.dump({**obj, 'made': stamp}, f, ensure_ascii=False, indent=1)
            wrote.append(os.path.basename(p))
    if data and os.path.isdir(data):
        dst = os.path.join(data, 'wealth', 'feed.json')
        cur = _load(dst)
        new = _load(fp)
        if cur != new:
            _write(dst, new, 0o660)
    kept = ', '.join(f'{SCOPES[s]} {S[s]["kept"]}/{S[s]["of"]}' if 'kept' in S[s] else f'{SCOPES[s]} {S[s].get("status") or "입력 대기"}' for s in SCOPES)
    print(f'{msg} · 채점 {kept} · 쓴 파일 {", ".join(wrote) or "없음(같음)"}')   # 종목·비중은 찍지 않는다


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--ledger', required=True)
    r.add_argument('--hub', default=HUB)
    r.add_argument('--data', default='')
    s = sub.add_parser('score')
    s.add_argument('--weights', required=True)
    s.add_argument('--hub', default=HUB)
    a = ap.parse_args()
    if a.cmd == 'run':
        run(a.ledger, a.hub, a.data)
    else:
        S = score_all(load_weights(a.weights), Classifier(a.hub))
        print(json.dumps({'scopes': S, 'lines': rule_lines(S)}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
