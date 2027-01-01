#!/usr/bin/env python3
"""자산관리사 장부 길 — 2판(2026-12-10 B 일감 '자산관리사 2판 ① 장부·입력·화면', 석스님 12/10 13:14~13:25).

정본은 비공개 장부 seoks-ledger `wealth/db/`(README 형식: accounts.json · holdings.json · changes.jsonl · daily/).
이 파일은 공개 허브라 보유·수량·금액·계좌 이름을 담지 않는다 — 코드만.

흐름(서비스는 장부에 직접 쓰지 않는다 — wealth-score와 같은 방식):
  화면 POST /api/wealth/book → 레이더 API(qa_api.py)가 apply_post()
      → 자료 폴더 <data>/wealth/book.json(거울)을 바로 고쳐 응답(화면이 곧바로 새 보유를 봄)
      → <data>/wealth/in/book_ops.jsonl 에 한 줄(작업) · 지문이 바뀌면 <data>/wealth/in/judge_req/<계좌>.json
  서버 작업 wealth-book(장부, 10분마다) → sync(): 작업 줄을 장부 db에 같은 규칙으로 다시 적용·changes.jsonl·커밋
      → 장부(판단·알림·성적표 포함)로 거울을 다시 만듦(그사이 들어온 작업은 거울에 다시 얹음)
  서버 작업 wealth-judge-req(허브, 10분마다) → letters(): 마지막 변화 뒤 10분 지난 계좌만 core/b/inbox/ 판단 요청 일감(보유 없이)
  서버 작업 wealth-daily(장부, 화~토 07:30) → daily(): daily/<날짜>.json(보유 + 종가 + 평가액(원래 통화) + 배당)

입력 규칙(장부 README 그대로): 캡처 = 그 계좌 통째 교체(replace) · 거래 내역·체결 메시지 = 더하고 빼기(delta,
평균단가는 사는 쪽만 이동평균, 파는 쪽은 그대로, 0주면 지움). 계좌당 9종목째부터 받기는 하되 경고(석스님 원칙 8종목).

  python3 core/wealth/book.py sync    --ledger <L> --data <D>
  python3 core/wealth/book.py letters --data <D> --hub <허브>
  python3 core/wealth/book.py daily   --ledger <L> --hub <허브> [--date YYYY-MM-DD]
출력에는 종목·수량·금액을 찍지 않는다(건수만).
"""
import argparse
import datetime as dt
try:
    import fcntl
except ImportError:   # 윈도우 PC(집 컴퓨터)에는 fcntl이 없다. 읽기 점검만 도는 자리라 잠금 없이 읽는다(12/26 순환 점검 '포트 지문 못 봄')
    fcntl = None
import glob
import hashlib
import json
import os
import re
import threading
import uuid

KST = dt.timezone(dt.timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))

MAX_BODY = 64_000
MAX_ROWS = 60
UNDO_DAYS = 7               # 고친 것을 되돌릴 수 있는 기간(화면과 서버가 같음)
MAX_PER_ACCOUNT = 8          # 석스님 원칙 — 9종목째부터 경고
DEBOUNCE_MIN = 10            # 10분 안 여러 번 바뀌면 판단 요청 한 번
SOURCES = ('capture', 'trades', 'message', 'chat', 'app-vault', 'edit')
TICKER_RE = re.compile(r'^[A-Za-z0-9가-힣][A-Za-z0-9가-힣._:\-]{0,23}$')
ACC_RE = re.compile(r'^a\d{1,4}$')
CUR = ('KRW', 'USD')
LOCK = threading.Lock()


class Reject(Exception):
    pass


def now():
    return dt.datetime.now(KST)


def stamp():
    return now().isoformat(timespec='seconds')


# ───────────── 파일 ─────────────
def _load(p, default=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def _rq_gid():
    """레이더 서비스와 같이 쓰는 그룹 seoks-rq(12/10 — 설치 전에 실행기가 만든 폴더가 그룹 seoks라 서비스가 못 읽던 것)."""
    try:
        import grp
        return grp.getgrnam('seoks-rq').gr_gid
    except Exception:
        return None


def _rq(p):
    g = _rq_gid()
    if g is not None:
        try:
            if os.stat(p).st_gid != g:
                os.chown(p, -1, g)
        except OSError:
            pass


def _mkdir(p):
    """서비스(seoks-radar)와 실행기(seoks)가 같은 그룹(seoks-rq)으로 함께 쓰는 폴더 — 2770(score.py와 같음)."""
    os.makedirs(p, exist_ok=True)
    _rq(p)
    try:
        os.chmod(p, 0o2770)
    except OSError:
        pass


def _write(p, obj, mode=0o660):
    _mkdir(os.path.dirname(p))
    tmp = f'{p}.{os.getpid()}.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    _rq(tmp)
    try:
        os.chmod(tmp, mode)
    except OSError:
        pass
    os.replace(tmp, p)


def _append(p, obj, mode=0o660):
    _mkdir(os.path.dirname(p))
    new = not os.path.exists(p)
    while True:
        with open(p, 'a', encoding='utf-8') as f:
            if fcntl is None:
                raise RuntimeError('이 컴퓨터는 파일 잠금이 없어 포트 원본에 적지 않음')
            fcntl.flock(f, fcntl.LOCK_EX)
            try:   # 여는 사이 다른 회차가 이 파일을 옮겨 갔으면 새 파일에 다시 — 옮겨진 파일에 적으면 사라짐
                if os.stat(p).st_ino != os.fstat(f.fileno()).st_ino:
                    continue
            except FileNotFoundError:
                continue
            f.write(json.dumps(obj, ensure_ascii=False) + '\n')
            f.flush()
        break
    if new:
        _rq(p)
        try:
            os.chmod(p, mode)
        except OSError:
            pass


def _jsonl(p, tail=None):
    out = []
    try:
        with open(p, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except Exception:
                        pass
    except Exception:
        pass
    return out[-tail:] if tail else out


# ───────────── 지문·적용(순수 함수 — 시험은 가짜 종목으로) ─────────────
def fp_of(rows):
    """계좌 지문 — 종목·수량만(가격·평균단가·현금 빼고). 정렬한 'TICKER:수량'의 sha1 앞 12자."""
    m = {}
    for r in rows or []:
        t = str(r.get('ticker') or '').upper()
        if t:
            m[t] = round(m.get(t, 0) + float(r.get('qty') or 0), 6)
    s = '|'.join(f'{k}:{m[k]:g}' for k in sorted(m) if m[k])
    return hashlib.sha1(s.encode()).hexdigest()[:12] if s else ''


def _num(v, where, allow_none=False, neg=False):
    if v is None or v == '':
        if allow_none:
            return None
        raise Reject(f'{where}: 숫자가 비었음')
    if isinstance(v, bool):
        raise Reject(f'{where}: 숫자가 아님')
    try:
        x = float(v)
    except Exception:
        raise Reject(f'{where}: 숫자가 아님')
    if x != x or abs(x) > 1e13 or (x < 0 and not neg):
        raise Reject(f'{where}: 숫자 범위 밖')
    return x


def _ticker(v, where):
    t = str(v or '').strip()
    if not TICKER_RE.match(t):
        raise Reject(f'{where}: 종목 코드 모양이 아님')
    return t.upper() if re.match(r'^[A-Za-z.\-]+$', t) else t


def _cur(v):
    c = str(v or 'KRW').upper()
    return c if c in CUR else 'KRW'


def _name(v):
    return re.sub(r'[\x00-\x1f]', '', str(v or ''))[:60]


def _date(v):
    s = str(v or '')[:10]
    return s if re.match(r'^\d{4}-\d{2}-\d{2}$', s) else None


def _line(v):
    return re.sub(r'\s+', ' ', re.sub(r'[\x00-\x1f<>]', ' ', str(v or ''))).strip()


def _edit_number(v, digits=None):
    if type(v) not in (int, float):
        raise Reject('숫자를 확인해 주세요.')
    x = _num(v, '편집')
    if digits is None:
        return x
    if round(x, digits) <= 0:
        raise Reject('수량과 평단가는 0보다 커야 합니다.')
    return x


def _position(v):
    if v is None:
        return None
    if not isinstance(v, dict) or set(v) != {'qty', 'avg'}:
        raise Reject('수량과 평단가를 확인해 주세요.')
    return {'qty': _edit_number(v['qty'], 6),
            'avg': None if v['avg'] is None else round(_edit_number(v['avg'], 4), 4)}


def _check_edit(body):
    acc = body.get('account')
    if not isinstance(acc, str) or not ACC_RE.fullmatch(acc):
        raise Reject('계좌를 확인해 주세요.')
    op = {'op': 'apply', 'account': acc, 'kind': 'edit', 'source': 'edit'}
    keys = set(body) - {'account', 'kind', 'source'}
    if keys == {'undo'}:
        eid = body['undo']
        if isinstance(eid, str) and re.fullmatch('[0-9a-f]{32}', eid):
            return {**op, 'undo': eid}
    elif keys == {'cash'}:
        c = body['cash']
        if isinstance(c, dict) and set(c) == {'cur', 'was', 'now'} and c['cur'] in CUR:
            return {**op, 'cash': {'cur': c['cur'], 'was': None if c['was'] is None else _edit_number(c['was']),
                                   'now': _edit_number(c['now'])}}
    elif keys == {'ticker', 'name', 'cur', 'was', 'now'}:
        if (isinstance(body['ticker'], str) and isinstance(body['name'], str) and body['cur'] in CUR
                and (body['was'] is not None or body['now'] is not None)):
            return {**op, 'ticker': _ticker(body['ticker'], '편집'), 'name': _name(_line(body['name'])), 'cur': body['cur'],
                    'was': _position(body['was']), 'now': _position(body['now'])}
    raise Reject('고칠 내용을 확인해 주세요.')


def check_post(raw):
    """POST /api/wealth/book 본문 검사 → 정리한 작업(op). 틀리면 Reject."""
    try:
        body = json.loads(raw.decode('utf-8') if isinstance(raw, (bytes, bytearray)) else raw)
    except Exception:
        raise Reject('보낸 모양이 JSON이 아님')
    if not isinstance(body, dict):
        raise Reject('보낸 모양이 틀림')
    if body.get('kind') == 'edit':
        return _check_edit(body)
    if body.get('op') == 'ack':   # JUDGE 9절 — 발동한 트리거·알림을 석스님이 '봤음'(하루 한 번 다시 알림을 멈춤)
        rid = str(body.get('id') or '')
        if not re.match(r'^[A-Za-z0-9가-힣._:/\-]{1,96}$', rid):
            raise Reject('봤음 id 모양이 틀림')
        return {'op': 'ack', 'id': rid, 'what': body.get('what') if body.get('what') in ('trigger', 'judgment', 'qa') else 'alert'}
    if body.get('op') == 'diary':    # 12/22 매매 일기 — 검사와 규칙은 diary.py
        return {'op': 'diary', 'body': body}
    if body.get('op') == 'action':   # 12/11 화면 개편 — 발동 띠 [했음][안 함][나중에] → 장부 wealth/actions.jsonl(성적표가 채점)
        tid = str(body.get('trigger') or '')
        if not re.match(r'^[A-Za-z0-9가-힣._:\-]{1,80}$', tid):
            raise Reject('트리거 id 모양이 틀림')
        ch = {'했음': 'done', '안 함': 'skip', '나중에': 'later'}.get(body.get('choice'), body.get('choice'))
        if ch not in ('done', 'skip', 'later'):
            raise Reject('choice는 done·skip·later')
        return {'op': 'action', 'trigger': tid, 'choice': ch, 'note': _name(body.get('note'))[:200]}
    if body.get('op') == 'answer':   # 12/24 계좌의 목적에 답하신 것 → 장부 wealth/acct/answers.jsonl(acct.take_answers가 purpose.json에 옮김)
        k, v = str(body.get('k') or ''), _line(body.get('v'))
        ids = body.get('accounts')
        if not re.match(r'^[a-z_]{1,20}$', k):
            raise Reject('목적 칸 이름이 틀림')
        if not v or len(v) > 200:
            raise Reject('답은 1~200자')
        if not isinstance(ids, list) or not ids or len(ids) > 30 or not all(isinstance(x, str) and ACC_RE.match(x) for x in ids):
            raise Reject('답을 넣을 계좌가 틀림')
        return {'op': 'answer', 'k': k, 'v': v, 'text': (_line(body.get('text')) or v)[:300], 'accounts': sorted(set(ids))}
    if body.get('op') == 'fill':     # 12/24 주문표를 어디까지 했는지(입금·환전 확인, 종목마다 산 주식 수) → 장부 wealth/acct/fills.jsonl. 보유는 바꾸지 않는다
        acc, rec, done = str(body.get('account') or ''), str(body.get('rec') or ''), body.get('done') or {}
        if not ACC_RE.match(acc) or not re.match(r'^[A-Za-z0-9_\-]{1,60}$', rec):
            raise Reject('계좌나 추천 id가 틀림')
        if not isinstance(done, dict) or len(done) > MAX_ROWS:
            raise Reject('산 주식 수 모양이 틀림')
        return {'op': 'fill', 'account': acc, 'rec': rec, 'paid': bool(body.get('paid')), 'fx': bool(body.get('fx')), 'end': bool(body.get('end')),
                'done': {_ticker(t, '산 종목'): _num(n, '산 주식 수', neg=False) for t, n in done.items()}}
    if body.get('op') == 'qa':   # JUDGE 12절 물어보기 — 질문만(공개 쪽엔 id만)
        q = re.sub(r'[\x00-\x08\x0b-\x1f]', '', str(body.get('text') or '')).strip()
        if not q:
            raise Reject('질문이 비었음')
        if len(q) > 2000:
            raise Reject('질문은 2000자 안')
        return {'op': 'qa', 'q': q}
    if body.get('op') == 'import':   # 12/10 13:48 석스님 — 앱 금고(1판)에 넣은 계좌를 장부로 한 번
        nm = _name(body.get('name')).strip()
        if not nm:
            raise Reject('계좌 이름이 비었음')
        inner = check_post(json.dumps({'account': 'a1', 'kind': 'replace', 'rows': body.get('rows') or [], 'cash': body.get('cash'), 'source': 'app-vault', 'note': body.get('note')}))
        return {'op': 'import', 'name': nm, 'cur': _cur(body.get('cur')), 'rows': inner['rows'], **({'cash': inner['cash']} if 'cash' in inner else {}),
                'note': inner['note'] or '12/10 단순화판에서 넣은 계좌', 'source': 'app-vault'}
    if body.get('op') == 'account':
        nm = _name(body.get('name')).strip()
        if not nm:
            raise Reject('계좌 이름이 비었음')
        return {'op': 'account', 'name': nm, 'owner': _name(body.get('owner') or '석스님')[:20],
                'kind': _name(body.get('kind') or 'other')[:20], 'cur': _cur(body.get('cur'))}
    acc = str(body.get('account') or '')
    if not ACC_RE.match(acc):
        raise Reject('계좌 id가 틀림(a1, a2 …)')
    kind = body.get('kind')
    if kind not in ('replace', 'delta'):
        raise Reject('kind는 replace 또는 delta')
    src = body.get('source') if body.get('source') in SOURCES and body['source'] != 'edit' else ('capture' if kind == 'replace' else 'trades')
    op = {'op': 'apply', 'account': acc, 'kind': kind, 'source': src, 'note': _name(body.get('note'))[:200]}
    if kind == 'replace':
        rows = body.get('rows')
        if not isinstance(rows, list) or len(rows) > MAX_ROWS:
            raise Reject(f'rows는 {MAX_ROWS}줄 안의 목록')
        out = []
        for i, r in enumerate(rows):
            if not isinstance(r, dict):
                raise Reject(f'{i + 1}번째 줄 모양이 틀림')
            q = _num(r.get('qty'), f'{i + 1}번째 줄 수량')
            if q <= 0:
                continue
            out.append({'ticker': _ticker(r.get('ticker'), f'{i + 1}번째 줄'), 'name': _name(r.get('name')),
                        'qty': q, 'avg': _num(r.get('avg'), f'{i + 1}번째 줄 평균단가', allow_none=True), 'cur': _cur(r.get('cur'))})
        op['rows'] = out
    else:
        tr = body.get('trades')
        only_cash = tr == [] and isinstance(body.get('cash'), dict) and any(k in CUR and v not in (None, '') for k, v in body['cash'].items())   # 주식은 그대로, 남은 현금만
        if not isinstance(tr, list) or (not tr and not only_cash) or len(tr) > MAX_ROWS:
            raise Reject(f'trades는 1~{MAX_ROWS}줄 목록')
        out = []
        for i, t in enumerate(tr):
            if not isinstance(t, dict):
                raise Reject(f'{i + 1}번째 거래 모양이 틀림')
            side = str(t.get('side') or '').lower()
            side = {'매수': 'buy', '매도': 'sell', 'b': 'buy', 's': 'sell'}.get(side, side)
            if side not in ('buy', 'sell'):
                raise Reject(f'{i + 1}번째 거래: side는 buy·sell')
            out.append({'side': side, 'ticker': _ticker(t.get('ticker'), f'{i + 1}번째 거래'), 'name': _name(t.get('name')),
                        'qty': _num(t.get('qty'), f'{i + 1}번째 거래 수량'), 'price': _num(t.get('price'), f'{i + 1}번째 거래 가격', allow_none=True),
                        'cur': _cur(t.get('cur')), 'date': _date(t.get('date'))})
        op['trades'] = out
    if body.get('cash') is not None:
        c = body['cash']
        if not isinstance(c, dict):
            raise Reject('cash는 {KRW: 숫자, USD: 숫자}')
        op['cash'] = {k: _num(v, f'현금 {k}', neg=False) for k, v in c.items() if k in CUR and v not in (None, '')}
    return op


def _qty_map(rows):
    return {r['ticker']: r['qty'] for r in rows or []}


def _resolve_edit(b, op):
    """거울 잠금 안에서만 이전 값을 견준다. 일지에는 되돌리기도 절대값으로 남긴다."""
    acc = op['account']
    a = b['holdings']['accounts'].get(acc) or {}
    conflict = '다른 곳에서 먼저 바뀌었습니다. 새 값을 보고 다시 고쳐 주세요.'
    if 'undo' in op:
        eid = op['undo']
        changes = [c for c in b.get('changes') or [] if c.get('account') == acc]
        ch = next((c for c in changes if c.get('eid') == eid and c.get('kind') == 'edit'), None)
        if not ch or ch.get('undo_of') or any(c.get('undo_of') == eid for c in changes):
            raise Reject('이 변경은 되돌릴 수 없습니다.')
        if _secs(ch.get('ts')) < now().timestamp() - UNDO_DAYS * 86400:
            raise Reject(f'{UNDO_DAYS}일이 지난 변경은 되돌릴 수 없습니다.')
        e = ch['edit']
        op = {**op, 'undo_of': eid}
        del op['undo']
        if 'cash' in e:
            op['cash'] = {'cur': e['cash'], 'was': e['after'], 'now': e['before']}
            # 그 뒤에 현금을 또 알려 주셨으면 그 확인 시각을 둔다
            later = changes[:changes.index(ch)]
            undone = {c['undo_of'] for c in later if c.get('undo_of')}
            again = any('cash_at_before' in c and not c.get('undo_of') and c.get('eid') not in undone for c in later)
            if again:
                op['cash_at'] = a.get('cash_at')
            else:
                # 먼저 고친 것을 먼저 되돌렸으면 그 앞까지 거슬러 올라간다. 모두 되돌렸을 때 처음의 확인 시각과 가정이 나와야 한다.
                base, gone = ch, {c['undo_of'] for c in changes if c.get('undo_of')}
                guess = ch.get('cash_guess_before')
                for c in changes[changes.index(ch) + 1:]:
                    if 'cash_at_before' in c and not c.get('undo_of'):
                        if c.get('eid') not in gone:
                            break
                        base, guess = c, guess or c.get('cash_guess_before')
                op['cash_at'] = base.get('cash_at_before')
                if guess:
                    op['cash_guess'] = guess     # 고치면서 지운 가정도 함께 되살린다
                moved = [c for c in changes[:changes.index(base)] if c.get('diff')]
                if base.get('cash_ok_before') and moved and all(c.get('kind') == 'edit' for c in moved):
                    op['cash_at'] = a.get('qty_at')  # 사이에 수량만 바로잡았으면 그때까지 맞던 현금이다
        else:
            # 수량이 우연히 되돌아와도 사이의 매매는 남는다. 양 끝만 빼면 매매 전후 수량이 이어지지 않는다.
            if ch.get('diff'):
                later = changes[:changes.index(ch)]
                undone = {c['undo_of'] for c in later if c.get('undo_of')}
                if any(d['ticker'] == e['ticker'] for c in later if not c.get('undo_of') and c.get('eid') not in undone
                       for d in c.get('diff') or []):
                    raise Reject(conflict)
            op.update(ticker=e['ticker'], name=e['name'], cur=e['cur'], was=e['after'], now=e['before'])
            if 'removed' in ch:
                op['restore'] = ch['removed']

    if 'cash' in op:
        c = op['cash']
        current = (a.get('cash') or {}).get(c['cur'])
        if (current or 0) != (c['was'] or 0):
            raise Reject(conflict)
        edit = {'cash': c['cur'], 'before': current, 'after': c['now']}
    else:
        rows = a.get('holdings') or []
        matches = [(i, r) for i, r in enumerate(rows) if r['ticker'].upper() == op['ticker'].upper()]
        if len(matches) > 1:
            raise Reject(conflict)
        row = matches[0][1] if matches else None
        current = _position({'qty': row['qty'], 'avg': row.get('avg')}) if row else None
        if current != op['was'] or (row and row['cur'] != op['cur']):
            raise Reject(conflict)
        after = op['now']
        if after is not None and (not current or after['qty'] != current['qty']):
            after = {**after, 'qty': round(after['qty'], 6)}
        meta = row or op
        edit = {'ticker': meta['ticker'], 'name': meta.get('name', ''), 'cur': meta['cur'],
                'before': current, 'after': after}
        if row and after is None:
            op = {**op, 'removed': {'index': matches[0][0], 'row': row}}
    return {k: op[k] for k in ('op', 'account', 'kind', 'source', 'undo_of', 'removed', 'restore', 'cash_at', 'cash_guess') if k in op} | {
        'eid': os.urandom(16).hex(), 'edit': edit}


def _apply_edit(a, rows, op):
    e = op['edit']
    if 'cash' in e:
        cash = dict(a.get('cash') or {})
        if e['after'] is None:
            cash.pop(e['cash'], None)
        else:
            cash[e['cash']] = e['after']
        a['cash'] = cash
        return
    i = next((i for i, r in enumerate(rows) if r['ticker'] == e['ticker']), None)
    if e['after'] is None:
        if i is not None:
            rows.pop(i)
    elif i is not None:
        rows[i].update(e['after'])
    elif 'restore' in op:
        rows.insert(op['restore']['index'], dict(op['restore']['row']))
    else:
        rows.append({'ticker': e['ticker'], 'name': e['name'], 'cur': e['cur'], **e['after']})


def apply_op(holdings, op, when=None):
    """holdings.json 문서(제자리 고침)에 작업 하나 → (change 한 줄, 경고 목록, 지문 전, 지문 후)."""
    when = when or stamp()
    accs = holdings.setdefault('accounts', {})
    a = accs.setdefault(op['account'], {'holdings': [], 'cash': {}, 'fp': '', 'updated': None, 'source': None})
    before = [dict(r) for r in a.get('holdings') or []]
    fp0 = fp_of(before)
    warn = []
    if op['kind'] == 'edit':
        rows = [dict(r) for r in before]
        _apply_edit(a, rows, op)
    elif op['kind'] == 'replace':
        merged = {}
        for r in op['rows']:
            t = r['ticker']
            if t in merged:   # 여러 장 캡처에 같은 종목 — 수량 더하고 평균단가 가중
                m = merged[t]
                q = m['qty'] + r['qty']
                m['avg'] = (m['avg'] * m['qty'] + r['avg'] * r['qty']) / q if m.get('avg') and r.get('avg') else (m.get('avg') or r.get('avg'))
                m['qty'] = q
            else:
                merged[t] = dict(r)
        rows = list(merged.values())
        if 'cash' in op:
            a['cash'] = dict(op['cash'])
    else:
        rows = [dict(r) for r in before]
        idx = {r['ticker']: r for r in rows}
        for t in op['trades']:
            r = idx.get(t['ticker'])
            if t['side'] == 'buy':
                if r is None:
                    r = {'ticker': t['ticker'], 'name': t['name'], 'qty': 0.0, 'avg': None, 'cur': t['cur']}
                    rows.append(r)
                    idx[t['ticker']] = r
                q0, q1 = float(r.get('qty') or 0), float(t['qty'])
                if t.get('price') is not None:
                    r['avg'] = (float(r['avg']) * q0 + t['price'] * q1) / (q0 + q1) if r.get('avg') is not None and q0 > 0 else t['price']
                r['qty'] = q0 + q1
                if not r.get('name') and t.get('name'):
                    r['name'] = t['name']
            else:
                if r is None:
                    warn.append(f'{t["ticker"]}: 갖고 있지 않은 종목을 판 기록 — 건너뜀')
                    continue
                q = float(r.get('qty') or 0) - float(t['qty'])
                if q < -1e-9:
                    warn.append(f'{t["ticker"]}: 가진 것보다 많이 판 기록 — 0주로')
                r['qty'] = max(q, 0.0)
        rows = [r for r in rows if float(r.get('qty') or 0) > 1e-9]
        if 'cash' in op:   # 메시지에 예수금이 함께 왔으면 그 값으로
            a['cash'] = {**(a.get('cash') or {}), **op['cash']}
    if op['kind'] != 'edit':
        for r in rows:
            r['qty'] = int(r['qty']) if float(r['qty']).is_integer() else round(float(r['qty']), 6)
            if r.get('avg') is not None:
                r['avg'] = round(float(r['avg']), 4)
    a['holdings'] = rows
    a['fp'] = fp_of(rows)
    a['updated'] = when
    a['source'] = op['source']
    holdings['asof'] = when[:10]
    holdings.setdefault('fx_rule', '환율은 저장하지 않음 — 보는 날 환율로 계산')
    if len(rows) > MAX_PER_ACCOUNT:
        warn.append(f'{len(rows)}종목 — 계좌당 {MAX_PER_ACCOUNT}종목 넘음(판단이 빼기를 제안)')
    q0, q1 = _qty_map(before), _qty_map(rows)
    diff = [{'ticker': t, 'before': q0.get(t, 0), 'after': q1.get(t, 0)} for t in sorted(set(q0) | set(q1)) if q0.get(t, 0) != q1.get(t, 0)]
    change = {'ts': when, 'account': op['account'], 'source': op['source'], 'kind': op['kind'], 'note': op.get('note') or '',
              'diff': diff, 'fp_before': fp0, 'fp_after': a['fp']}
    # 현금을 확인한 때(cash_at)는 현금을 알려 주셨을 때만 새로 적는다. 평단가만 고친 것은 확인이 아니다.
    # 수량을 바로잡은 것은 매매가 아니므로, 그 전까지 현금이 맞던 계좌만 맞는 채로 둔다(매매 뒤 현금을 모르는 계좌는 모르는 채로).
    was = a.get('cash_at')
    fresh = bool(was and _secs(a.get('qty_at') or was) <= _secs(was))      # 확인한 뒤로 사고판 적이 없는가
    said = 'cash' in op or 'cash' in (op.get('edit') or {})
    if said:
        guess = a.pop('cash_guess', None)      # 진짜 금액을 알려 주셨으니 가정은 지운다
        if guess:
            change['cash_guess_before'] = guess
        if op.get('cash_guess'):
            a['cash_guess'] = op['cash_guess']
        a['cash_at'] = op['cash_at'] if 'cash_at' in op else when      # 되돌리기는 앞의 확인 시각까지 되돌린다
        if not a['cash_at']:
            a.pop('cash_at')
        change.update(cash_at_before=was, cash_ok_before=fresh)
    elif op['kind'] == 'edit' and diff and fresh:
        a['cash_at'] = when
    if diff:
        a['qty_at'] = when
    if op['kind'] == 'edit':
        change.update({k: op[k] for k in ('eid', 'edit', 'undo_of', 'removed') if k in op})
    return change, warn, fp0, a['fp']


def norm_name(n):
    """공백·괄호·번호를 빼고 비교(13:48 일감 2번)."""
    return re.sub(r'[\s()\[\]{}<>·\-_.,#0-9]', '', str(n or '')).lower()


def match_account(accounts_doc, name):
    """같거나 거의 같은 이름의 계좌 후보들."""
    k = norm_name(name)
    if not k:
        return []
    same = [a for a in accounts_doc.get('accounts') or [] if norm_name(a.get('name')) == k]
    if same:
        return same
    return [a for a in accounts_doc.get('accounts') or [] if norm_name(a.get('name')) and (k in norm_name(a.get('name')) or norm_name(a.get('name')) in k)]


def same_fp_accounts(doc, rows):
    """보유 지문(종목·수량)이 rows와 같은 기존 계좌들 — 빈 계좌는 견주지 않음."""
    f = fp_of(rows)
    if not f:
        return []
    H = (doc.get('holdings') or {}).get('accounts') or {}
    out = []
    for a in doc['accounts'].get('accounts') or []:
        h = H.get(a.get('id'))
        if isinstance(h, dict) and (h.get('fp') or fp_of(h.get('holdings'))) == f:
            out.append(a)
    return out


def import_op(doc, op, when):
    """금고 계좌 하나 → 합치기(후보 하나면 교체, 없으면 새로, 둘 이상이면 새로 + 검토). 반환 (계좌 id, 'replace'|'new'|'review', change).
    이름 후보가 없어도 지문이 기존 계좌와 같으면 '새 계좌'가 아니라 '검토'(12/10 B 제 안 A — a10~a13 겹침 재발 막기)."""
    cand = match_account(doc['accounts'], op['name'])
    why = 'name'
    if not cand:
        cand = same_fp_accounts(doc, op.get('rows'))
        why = 'fp' if cand else why
    if len(cand) == 1 and why == 'name':
        acc, how = cand[0]['id'], 'replace'
    else:
        nm = op['name'] if not cand else f"{op['name']} (검토)"
        a, _ = add_account(doc['accounts'], {'name': nm, 'cur': op.get('cur')})
        acc, how = a['id'], 'new' if not cand else 'review'
    ap = {'op': 'apply', 'account': acc, 'kind': 'replace', 'source': 'app-vault', 'note': op.get('note') or '', 'rows': op['rows']}
    if 'cash' in op:
        ap['cash'] = op['cash']
    ch, _, _, _ = apply_op(doc['holdings'], ap, when)
    ch['import'] = how
    if how == 'review':
        ch['needs_review'] = True
        ch['candidates'] = [c['id'] for c in cand]
        ch['review_why'] = why
    return acc, how, ch


def add_account(accounts_doc, op):
    """accounts.json에 계좌 하나 — 다음 a<번호>. 같은 이름이 있으면 그 계좌를 돌려줌."""
    lst = accounts_doc.setdefault('accounts', [])
    accounts_doc.setdefault('v', 1)
    for a in lst:
        if a.get('name') == op['name']:
            return a, False
    n = max([int(a['id'][1:]) for a in lst if ACC_RE.match(str(a.get('id') or ''))] or [0]) + 1
    a = {'id': f'a{n}', 'name': op['name'], 'owner': op.get('owner') or '석스님', 'kind': op.get('kind') or 'other',
         'rule': False, 'horizon': '', 'cur': op.get('cur') or 'KRW'}
    lst.append(a)
    return a, True


# ───────────── 거울(자료 폴더) — 서비스 쪽 ─────────────
def _paths(data):
    w = os.path.join(data, 'wealth')
    return {'mirror': os.path.join(w, 'book.json'), 'ops': os.path.join(w, 'in', 'book_ops.jsonl'),
            'req': os.path.join(w, 'in', 'judge_req')}


def _empty_book():
    return {'v': 1, 'accounts': {'v': 1, 'accounts': []}, 'holdings': {'asof': None, 'fx_rule': '환율은 저장하지 않음 — 보는 날 환율로 계산', 'accounts': {}},
            'changes': [], 'judgments': {}, 'alerts': [], 'scoreboard': None, 'synced_at': None}


def _recent_changes(newest_first):
    """최근 60건과 일주일 안의 편집부터 지금까지 사이의 매매를 거울에 남긴다."""
    cutoff = (now() - dt.timedelta(days=UNDO_DAYS)).timestamp()
    changes = list(newest_first)
    for i in range(len(changes) - 1, 59, -1):
        c = changes[i]
        if c.get('kind') == 'edit' and _secs(c.get('ts')) >= cutoff:
            return changes[:i + 1]
    return changes[:60]


def read_book(data):
    """GET /api/wealth/book — 거울을 그대로(없으면 빈 장부)."""
    b = _load(_paths(data)['mirror'])
    if not isinstance(b, dict):
        b = _empty_book()
    b['pending_ops'] = len(_jsonl(_paths(data)['ops']))
    return b


def _judge_req(data, acc, fp0, fp1, why):
    p = os.path.join(_paths(data)['req'], f'{acc}.json')
    cur = _load(p, {}) or {}
    t = stamp()
    _write(p, {'account': acc, 'first': cur.get('first') or t, 'last': t, 'fp_before': cur.get('fp_before', fp0), 'fp_after': fp1,
               'why': (cur.get('why') or [])[-4:] + [why]})


def apply_post(data, op):
    """서비스가 부른다(잠금 안). 거울 고침 + 작업 줄 + 판단 요청 → 응답 dict."""
    if op['op'] == 'diary':
        D = _diary()
        try:
            return {'ok': True, 'note': D.record(data, op['body']), 'diary': D.view(data)}
        except D.Reject as e:
            raise Reject(str(e)) from None
    P = _paths(data)
    with LOCK:
        b = _load(P['mirror'])
        if not isinstance(b, dict):
            b = _empty_book()
        t = stamp()
        if op['op'] == 'qa':
            qid = f'{now():%Y%m%d-%H%M%S}-{os.urandom(2).hex()}'
            rec = {'id': qid, 'q': op['q'], 'at': t, 'status': '대기'}
            _append(P['ops'], {'op': 'qa', 'id': qid, 'q': op['q'], 'at': t})
            b['qa'] = ([rec] + list(b.get('qa') or []))[:50]
            _write(P['mirror'], b)
            _write(os.path.join(P['req'], '..', 'qa_req', f'{qid}.json'), {'id': qid, 'at': t})
            return {'ok': True, 'qa': rec}
        if op['op'] == 'action':
            rec = {**op, 'at': t}
            _append(P['ops'], rec)
            b['actions'] = ([{k: v for k, v in rec.items() if k != 'op'}] + list(b.get('actions') or []))[:50]
            _write(P['mirror'], b)
            return {'ok': True, 'action': {k: v for k, v in rec.items() if k != 'op'}}
        if op['op'] in ('answer', 'fill'):
            known = {x.get('id') for x in b['accounts'].get('accounts') or []}
            if not set(op['accounts'] if op['op'] == 'answer' else [op['account']]) <= known:
                raise Reject('장부에 없는 계좌')
            rec = {**op, 'at': t, **({'id': f'{now():%Y%m%d-%H%M%S}-{os.urandom(3).hex()}'} if op['op'] == 'answer' else {})}
            _append(P['ops'], rec)
            _replay(b, [rec])
            _write(P['mirror'], b)
            return {'ok': True, op['op']: _bare(rec), 'answers': b.get('answers') or [], 'fills': b.get('fills') or {}}
        if op['op'] == 'ack':
            _append(P['ops'], {**op, 'at': t})
            b.setdefault('acks', {})[op['id']] = t
            _write(P['mirror'], b)
            return {'ok': True, 'ack': op['id']}
        if op['op'] == 'import':
            fp0 = ''
            acc, how, ch = import_op(b, op, t)
            fp0 = ch['fp_before']
            b['changes'] = _recent_changes([ch, *(b.get('changes') or [])])
            _append(P['ops'], {**op, 'at': t})
            _write(P['mirror'], b)
            if fp0 != ch['fp_after']:
                _judge_req(data, acc, fp0, ch['fp_after'], f'{t[5:16]} 앱 금고 계좌 옮김({how})')
            if how == 'review':
                _write(os.path.join(P['req'], '..', 'review', f'{acc}.json'), {'account': acc, 'candidates': ch['candidates'], 'why': ch.get('review_why', 'name'), 'at': t})
            return {'ok': True, 'account': acc, 'how': how, 'changed': fp0 != ch['fp_after'], 'fp': ch['fp_after'], 'warnings': [], 'holdings': b['holdings']['accounts'][acc], 'change': ch}
        if op['op'] == 'account':
            a, new = add_account(b['accounts'], op)
            if new:
                _append(P['ops'], {**op, 'id': a['id'], 'at': t})
                _write(P['mirror'], b)
            return {'ok': True, 'account': a, 'new': new}
        if not any(x.get('id') == op['account'] for x in b['accounts'].get('accounts') or []):
            raise Reject('장부에 없는 계좌 — 계좌를 먼저 더해 주세요')
        if op['kind'] == 'edit':
            op = _resolve_edit(b, op)
        change, warn, fp0, fp1 = apply_op(b['holdings'], op, t)
        b['changes'] = _recent_changes([change, *(b.get('changes') or [])])
        _append(P['ops'], {**op, 'at': t})
        _write(P['mirror'], b)
        if fp0 != fp1:
            _judge_req(data, op['account'], fp0, fp1, f'{t[5:16]} {op["source"]} {op["kind"]} {len(change["diff"])}종목 바뀜')
        return {'ok': True, 'account': op['account'], 'changed': fp0 != fp1, 'fp': fp1, 'warnings': warn,
                'holdings': b['holdings']['accounts'][op['account']], 'change': change}


def _diary():
    import sys
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import diary
    return diary


# ───────────── 장부 쪽 — 서버 작업 ─────────────
def _db(L):
    return os.path.join(L, 'wealth', 'db')


def _judgments(L):
    """wealth/judgments/<계좌|all>/<YYYYMMDD-HHMM>.json → {id: {latest: 전체, history: [머리 20]}}"""
    out = {}
    for d in sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', '*'))):
        if not os.path.isdir(d):
            continue
        files = sorted(glob.glob(os.path.join(d, '*.json')), reverse=True)
        if not files:
            continue
        latest = _load(files[0])
        hist = []
        for f in files[1:21]:
            j = _load(f) or {}
            hist.append({'file': os.path.basename(f), 'at': j.get('at') or j.get('made'), 'headline': j.get('headline'), 'verdict': j.get('verdict'),
                         'confidence': j.get('confidence'), 'fp': j.get('fp'), 'by': j.get('by'), 'model': j.get('model')})
        if isinstance(latest, dict):
            latest = {**latest, 'id': f'{os.path.basename(d)}/{os.path.basename(files[0])}'}
            try:     # 12/12 판단 쓰는 쪽 규칙(judge_lint) — do_now 글 목록, 추천 넷은 all에만
                import sys
                if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
                    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                import judge_lint
                judge_lint.normalize(latest, os.path.basename(d))
            except Exception:
                pass
            if not latest.get('changed') and hist:   # 12절 '지난 판단과 달라진 점' — 없으면 결론 비교
                h0 = hist[0]
                if h0.get('verdict') and h0.get('verdict') != latest.get('verdict'):
                    latest['changed_auto'] = f"결론 {h0['verdict']} → {latest.get('verdict')}"
                elif h0.get('verdict'):
                    latest['changed_auto'] = f"결론은 그대로({h0['verdict']})"
        out[os.path.basename(d)] = {'latest': latest, 'history': hist}
    return out


def _scoreboard(L):
    s = _load(os.path.join(L, 'wealth', 'scoreboard.json'))
    if not isinstance(s, dict):
        return None
    keep = {k: s[k] for k in ('line', 'n', 'hit', 'asof', 'summary', 'next_decision') if k in s}
    return keep or {'line': None}


def build_mirror(L):
    db = _db(L)
    return {'v': 1, 'accounts': _load(os.path.join(db, 'accounts.json'), {'v': 1, 'accounts': []}),
            'holdings': _load(os.path.join(db, 'holdings.json'), _empty_book()['holdings']),
            'changes': _recent_changes(reversed(_jsonl(os.path.join(db, 'changes.jsonl')))),
            'judgments': _judgments(L), 'alerts': list(reversed(_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl'), tail=30))),
            'scoreboard': _scoreboard(L), 'triggers': _triggers(L), 'acks': _acks(L), 'qa': _qa(L),
            'actions': list(reversed(_jsonl(os.path.join(L, 'wealth', 'actions.jsonl'), tail=50))), 'perf': _perf(L), 'cal': _load(os.path.join(L, 'wealth', 'cal.json')), 'etf_look': _etf_look(L), 'ma_levels': _ma_levels(L), 'screen': _screen(L), 'look': _look(L), 'port_split': _port_split(),
            'answers': _jsonl(os.path.join(L, 'wealth', 'acct', 'answers.jsonl'), tail=60), 'fills': _fills(_jsonl(os.path.join(L, 'wealth', 'acct', 'fills.jsonl'), tail=300)), 'synced_at': stamp()}


def _ma_levels(L):
    """이동평균선 가격표(서버 ma_levels.py → 장부 wealth/ma_levels.json, 매 거래일 종가 뒤) — 화면 maNote가 'N일선' 글에 선 가격·차이를 끼움."""
    j = _load(os.path.join(L, 'wealth', 'ma_levels.json'))
    if not isinstance(j, dict) or not isinstance(j.get('tickers'), dict):
        return None
    return {'made': j.get('made'), 'tickers': j['tickers'], 'check': j.get('check')}


def _port_split():
    """추천 포트에서 갈린 의견(공개 core/wealth/ports/council.json의 split — ports_council.publish가 결정에서 옮김)."""
    j = _load(os.path.join(HUB, 'core', 'wealth', 'ports', 'council.json'))
    s = j.get('split') if isinstance(j, dict) else None
    return s if isinstance(s, list) else []


def _look(L):
    """첫 화면 다섯의 글(장부 wealth/acct/look.json — 고민해 볼 것·종목마다 생각해 볼 점·좋은 점과 위험·목표의 가정). 모양이 틀리면 싣지 않는다."""
    s = _load(os.path.join(L, 'wealth', 'acct', 'look.json'))
    ok = isinstance(s, dict) and isinstance(s.get('at'), str) and isinstance(s.get('acc'), dict) and isinstance(s.get('goals'), dict)
    return s if ok else None


def _screen(L):
    """첫 화면 글(장부 wealth/screen.json — 판단 쪽이 씀, JUDGE.md 19절). 모양이 틀리면 싣지 않는다(화면은 '정리 없음')."""
    s = _load(os.path.join(L, 'wealth', 'screen.json'))
    ok = isinstance(s, dict) and s.get('until') and isinstance(s.get('accounts'), dict) and isinstance(s.get('axes'), list) and len(s['axes']) == 7
    return s if ok else None


def _etf_look(L):
    """ETF 속 구성 종목(서버 etf_look.py → 장부 wealth/etf_look.json, 주 1회). 공개된 ETF 구성만 — 화면이 자기 보유와 합쳐 속까지 계산."""
    j = _load(os.path.join(L, 'wealth', 'etf_look.json'))
    if not isinstance(j, dict) or not isinstance(j.get('etfs'), dict):
        return None
    return {'made': j.get('made'), 'etfs': j['etfs'], 'no_source': j.get('no_source') or []}


def _perf(L):
    """성적표·모델 포트(서버 wealth-perf → 장부 wealth/score·wealth/model). 화면에 필요한 요약만."""
    s = _load(os.path.join(L, 'wealth', 'score', 'summary.json'))
    m = _load(os.path.join(L, 'wealth', 'model', 'summary.json'))
    if not isinstance(s, dict) and not isinstance(m, dict):
        return None
    out = {}
    if isinstance(s, dict):
        out['score'] = {k: s[k] for k in ('line', 'month', 'periods', 'curves', 'decisions', 'start', 'asof_us', 'scoreboard_line', 'made') if k in s}
    if isinstance(m, dict):
        out['model'] = {k: m[k] for k in ('ports', 'lines', 'pending', 'asof_us', 'made', 'compare') if k in m}
    d = _load(os.path.join(L, 'wealth', 'score', 'duel.json'))   # 추천 포트와 내 계좌 비교(core/wealth/duel.py)
    if isinstance(d, dict):
        out['duel'] = d
        try:                                            # 바뀐 추천은 계산을 기다리지 않고 판단 파일에서 바로(12/23 석스님 "즉시성")
            import duel
            d['next'] = duel.changes(L, duel.B.HUB)
        except Exception as e:  # noqa: BLE001
            print(f'바뀐 추천 못 읽음: {type(e).__name__}')
    a = _load(os.path.join(L, 'wealth', 'acct', 'view.json'))    # 계좌마다의 목적·추천·비교(core/wealth/acct.py, JUDGE.md 21절)
    if isinstance(a, dict) and isinstance(a.get('accounts'), dict):
        out['acct'] = a
    return out


def _triggers(L):
    """JUDGE 9절 걸어 둔 트리거(장부 wealth/triggers.json — 판단 쪽·서버 감시가 씀). 목록이든 {triggers:[…]}든 받음."""
    t = _load(os.path.join(L, 'wealth', 'triggers.json'))
    t = t.get('triggers') if isinstance(t, dict) else t
    xs = [x for x in (t or []) if isinstance(x, dict) and x.get('state', x.get('status')) not in ('해제', '만료', '대체됨', '닫음')]
    return sorted(xs, key=lambda x: str(x.get('state') or '대기') in ('대기', '보류', '대세 대기'))[:120]   # 울린 것·확인 필요를 맨 앞에 — 40개에서 잘려 화면에 안 보이던 것(12/22)


def _qa(L):
    out = []
    for f in sorted(glob.glob(os.path.join(L, 'wealth', 'qa', '*.json')), reverse=True)[:50]:
        j = _load(f)
        if isinstance(j, dict):
            out.append({**j, 'id': j.get('id') or os.path.basename(f)[:-5]})
    return out


def notify(L, accs_doc=None):
    """새 판단·답이 온 질문 → 장부 wealth/alerts.jsonl 한 줄(push.py가 앱 푸시·텔레그램). 처음엔 지금 것을 '본 것'으로만."""
    sp = os.path.join(L, 'wealth', 'turn', 'book_state.json')
    st = _load(sp)
    first = not isinstance(st, dict)
    st = st if isinstance(st, dict) else {'judgments': [], 'qa': []}
    names = {a.get('id'): a.get('name') for a in (accs_doc or {}).get('accounts') or []}
    lines = []
    t = stamp()
    for acc, e in _judgments(L).items():
        jid = (e.get('latest') or {}).get('id')
        if jid and jid not in st['judgments']:
            st['judgments'].append(jid)
            if not first:
                when = str((e['latest'].get('at') or e['latest'].get('made') or t))[:16].replace('T', ' ')
                who = '모아보기' if acc == 'all' else (names.get(acc) or acc)
                lines.append({'id': f'judg-{jid}', 'at': t[:16], 'level': 'info', 'kind': 'judgment', 'title': f'새 판단 — {who} {when[5:]}',
                              'push': f"새 판단 — {who} {when[5:]}: {e['latest'].get('headline') or ''}"[:180], 'url': f'/wealth/#account'})
    for q in _qa(L):
        if q.get('answer') and q['id'] not in st['qa']:
            st['qa'].append(q['id'])
            if not first:
                lines.append({'id': f"qa-{q['id']}", 'at': t[:16], 'level': 'info', 'kind': 'qa', 'title': '답이 왔어요',
                              'push': f"답이 왔어요 — {str(q.get('q') or '')[:40]}", 'url': '/wealth/#ask'})
    st['judgments'] = st['judgments'][-400:]
    st['qa'] = st['qa'][-400:]
    os.makedirs(os.path.dirname(sp), exist_ok=True)
    with open(sp, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    if lines:
        with open(os.path.join(L, 'wealth', 'alerts.jsonl'), 'a', encoding='utf-8') as f:
            for x in lines:
                f.write(json.dumps(x, ensure_ascii=False) + '\n')
    return len(lines)


def _acks(L):
    return {a.get('id'): a.get('at') for a in _jsonl(os.path.join(L, 'wealth', 'acks.jsonl'), tail=200) if a.get('id')}


def _bare(op):
    return {k: v for k, v in op.items() if k not in ('op', 'oid')}


def _fills(rows):
    """계좌마다 가장 나중에 적은 주문 진행 하나."""
    return {r['account']: r for r in rows if r.get('account')}


def _replay(doc, ops):
    for op in ops:
        try:
            if op.get('op') == 'answer':
                doc['answers'] = (list(doc.get('answers') or []) + [_bare(op)])[-60:]
            elif op.get('op') == 'fill':
                doc['fills'] = {**(doc.get('fills') or {}), op['account']: _bare(op)}
            elif op.get('op') == 'account':
                add_account(doc['accounts'], op)
            elif op.get('op') == 'apply':
                if op.get('eid') and any(c.get('eid') == op['eid'] for c in doc['changes']):
                    continue
                ch, _, _, _ = apply_op(doc['holdings'], op, op.get('at'))
                doc['changes'] = _recent_changes([ch, *doc['changes']])
            elif op.get('op') == 'ack':
                doc.setdefault('acks', {})[op['id']] = op.get('at')
            elif op.get('op') == 'action':
                doc['actions'] = ([{k: v for k, v in op.items() if k != 'op'}] + list(doc.get('actions') or []))[:50]
            elif op.get('op') == 'qa':
                if not any(q.get('id') == op['id'] for q in doc.get('qa') or []):
                    doc['qa'] = ([{'id': op['id'], 'q': op['q'], 'at': op.get('at'), 'status': op.get('status') or '대기',
                                   **({'engine': op['engine']} if op.get('engine') else {})}] + list(doc.get('qa') or []))[:50]
            elif op.get('op') == 'qa_upd' and isinstance(op.get('set'), dict):
                for q in doc.get('qa') or []:
                    if q.get('id') == op.get('id') and (q.get('status') != '답함' or op['set'].get('status') == '답함'):
                        q.update({k: v for k, v in op['set'].items() if k in QA_UPD_KEYS})
            elif op.get('op') == 'import':
                _, _, ch = import_op(doc, op, op.get('at'))
                doc['changes'] = _recent_changes([ch, *doc['changes']])
        except Exception:
            pass


def _take_ops(P, applied):
    """화면 작업 줄 → 일지(<작업 줄>.applied)에 이름표(oid)를 붙여 먼저 적고 돌려준다(12/22).
    일지는 장부가 실제로 올라간 것이 확인될 때까지(새로 받은 장부의 op_ids에 있음) 남아, 올리기가 실패했거나 도중에 죽어도 다음 회차가 같은 순서로 다시 넣는다.
    이름표가 장부에 있는 줄은 다시 넣지 않으므로 거래가 두 번 더해지지 않는다."""
    jp = P['ops'] + '.applied'
    jour = [o for o in _read_ops(P, jp) if o.get('oid') and o['oid'] not in applied]
    have = {o['oid'] for o in jour}
    for w in sorted(glob.glob(P['ops'] + '.take-*')):      # 옮긴 직후 죽은 회차 — 아직 넣지 않은 줄
        jour += [o for o in _tagged(P, w) if o['oid'] not in have and o['oid'] not in applied]
        have = {o['oid'] for o in jour}
    if os.path.exists(P['ops']):
        w = P['ops'] + f'.take-{dt.datetime.now(KST):%Y%m%d%H%M%S}-{os.getpid()}'
        os.replace(P['ops'], w)          # 그사이 서비스가 쓰는 줄은 새 파일로
        jour += _tagged(P, w)
    if jour or os.path.exists(jp):
        with open(jp + '.tmp', 'w', encoding='utf-8') as f:
            f.write(''.join(json.dumps(o, ensure_ascii=False) + '\n' for o in jour))
            f.flush(); os.fsync(f.fileno())
        os.replace(jp + '.tmp', jp)
    for w in glob.glob(P['ops'] + '.take-*'):
        os.remove(w)                     # 일지에 적은 뒤에만 지움
    return jour


def _read_ops(P, p):
    """작업 줄 읽기 — 못 읽으면 OSError를 그대로 올림('빈 파일'로 보고 지우면 화면에서 넣은 매매 기록이 사라져 이미 한 일을 또 하라고 알림, 12/22 아스트라 6차).
    깨진 줄은 버리지 않고 .bad에 남김."""
    if not os.path.exists(p):
        return []
    with open(p, 'rb') as f:
        if fcntl:
            fcntl.flock(f, fcntl.LOCK_SH)   # 쓰는 중이면 끝날 때까지
        raw = f.read()
    out = []
    for ln in raw.split(b'\n'):
        if not ln.strip():
            continue
        try:
            o = json.loads(ln.decode('utf-8'))
            if not isinstance(o, dict):
                raise ValueError
            out.append(o)
        except ValueError:
            _append(P['ops'] + '.bad', {'raw': ln.decode('utf-8', 'replace'), 'err': '줄이 깨짐', 'failed_at': stamp()})
    return out


def pending_accounts(L, data):
    """화면에서 넣었지만 아직 장부에 안 들어간 보유 변경의 {계좌: 넣은 때}. 어느 계좌인지 모르면 '*', 못 읽으면 None."""
    P, out = _paths(data), {}
    ids = _load(os.path.join(_db(os.path.realpath(L)), 'op_ids.json'), [])
    try:
        for p in (P['ops'], P['ops'] + '.applied', *glob.glob(P['ops'] + '.take-*')):
            if not os.path.exists(p):
                continue
            with open(p, encoding='utf-8') as f:
                if fcntl:
                    fcntl.flock(f, fcntl.LOCK_SH)
                rows = [json.loads(z) for z in f if z.strip()]
            for o in rows:
                if o.get('op') in ('apply', 'import') and not (o.get('oid') and isinstance(ids, list) and o['oid'] in ids):
                    a = str(o.get('account') or '*') if o['op'] == 'apply' else '*'
                    out[a] = min(out.get(a) or '9', str(o.get('at') or ''))
        # 못 넣고 .bad로 빠진 보유 변경 — 다시 넣거나(그 계좌의 더 새 변경이 장부에 생김) .bad에서 지울 때까지 반영 전으로 봄. 어느 계좌인지 모르는 것(깨진 줄·통째 넣기)은 지워야만 풀림
        done = {}
        for c in _jsonl(os.path.join(_db(os.path.realpath(L)), 'changes.jsonl')):
            a = str(c.get('account'))
            done[a] = max(done.get(a) or '', str(c.get('ts') or ''))
        for o in _jsonl(P['ops'] + '.bad'):
            if o.get('op') in ('apply', 'import') or 'raw' in o:
                a, at = str(o.get('account') or '*') if o.get('op') == 'apply' else '*', str(o.get('failed_at') or '')
                if at and (a == '*' or _secs(done.get(a)) <= _secs(at)):
                    out[a] = min(out.get(a) or '9', at)
    except (OSError, ValueError, AttributeError):
        return None
    return out


def _secs(s):
    try:
        d = dt.datetime.fromisoformat(str(s))
        return (d if d.tzinfo else d.replace(tzinfo=KST)).timestamp()
    except ValueError:
        return 0.0


def _tagged(P, w):
    """옮겨 둔 줄에 이름표를 붙여 그 파일에 다시 적고 돌려준다(두 번 읽어도 같은 이름표)."""
    ops = _read_ops(P, w)
    if any(not o.get('oid') for o in ops):
        for o in ops:
            o.setdefault('oid', uuid.uuid4().hex[:16])
        with open(w + '.tmp', 'w', encoding='utf-8') as f:
            f.write(''.join(json.dumps(o, ensure_ascii=False) + '\n' for o in ops))
        os.replace(w + '.tmp', w)
    return ops


def _ops_alarm(L, n, todo='서버 자료 폴더 wealth/in/book_ops.jsonl.bad의 까닭을 보고 손으로 넣는다.'):
    try:
        import sys
        if HERE not in sys.path:
            sys.path.insert(0, HERE)
        import wbase as W
        t = W.now()
        W.leave_alarm(L, 'book', f'wealth-화면입력실패-{t:%m%d}', W.alarm_body(f'화면에서 넣은 작업 {n}건을 장부에 못 넣음', todo, t), t)
    except Exception as e:
        print(f'작업 실패 경보 못 씀 {type(e).__name__}')


def sync(L, data):
    """작업 줄 → 장부 db(같은 규칙) → 거울 다시. 반환: (적용 건수, 메시지)."""
    L = os.path.realpath(L)
    P = _paths(data)
    db = _db(L)
    acc_p, hold_p, ch_p = (os.path.join(db, x) for x in ('accounts.json', 'holdings.json', 'changes.jsonl'))
    accs = _load(acc_p, None if os.path.exists(acc_p) else {'v': 1, 'accounts': []})
    hold = _load(hold_p, None if os.path.exists(hold_p) else _empty_book()['holdings'])
    if not (isinstance(accs, dict) and isinstance(accs.get('accounts'), list) and isinstance(hold, dict) and isinstance(hold.get('accounts'), dict)):
        return 0, '장부(accounts·holdings)를 못 읽어 쓰지 않음 — 작업 줄은 그대로 두고 다음 회차에 다시'   # 빈 장부로 덮어쓰지 않게(12/22)
    ids_p = os.path.join(db, 'op_ids.json')
    ids = _load(ids_p, None if os.path.exists(ids_p) else [])
    if not isinstance(ids, list):
        return 0, '장부(op_ids)를 못 읽어 쓰지 않음 — 작업 줄은 그대로 두고 다음 회차에 다시'
    bad_p = P['ops'] + '.bad'
    bad0 = os.path.getsize(bad_p) if os.path.exists(bad_p) else 0
    try:
        ops = _take_ops(P, set(ids))
    except OSError as e:
        _ops_alarm(L, '몇', '작업 줄 파일을 못 읽거나 못 씀 — 지우지 않고 다음 회차에 다시')
        return 0, f'화면 작업 줄을 못 읽음({type(e).__name__}) — 지우지 않고 다음 회차에 다시'
    if os.path.exists(bad_p) and os.path.getsize(bad_p) > bad0:   # 깨진 줄 — 무엇을 잃었는지 모르니 알림
        _ops_alarm(L, '몇')
    n, failed = 0, 0
    if ops:
        for op in ops:
            try:
                if op.get('op') == 'action':
                    os.makedirs(os.path.join(L, 'wealth'), exist_ok=True)
                    with open(os.path.join(L, 'wealth', 'actions.jsonl'), 'a', encoding='utf-8') as f:
                        f.write(json.dumps({k: v for k, v in op.items() if k not in ('op', 'oid')}, ensure_ascii=False) + '\n')
                    n += 1
                elif op.get('op') in ('answer', 'fill'):
                    os.makedirs(os.path.join(L, 'wealth', 'acct'), exist_ok=True)
                    with open(os.path.join(L, 'wealth', 'acct', op['op'] + 's.jsonl'), 'a', encoding='utf-8') as f:
                        f.write(json.dumps(_bare(op), ensure_ascii=False) + '\n')
                    n += 1
                elif op.get('op') == 'diary':
                    _diary().to_ledger(L, op)
                    n += 1
                elif op.get('op') == 'ack':
                    os.makedirs(os.path.join(L, 'wealth'), exist_ok=True)
                    with open(os.path.join(L, 'wealth', 'acks.jsonl'), 'a', encoding='utf-8') as f:
                        f.write(json.dumps({'id': op['id'], 'what': op.get('what'), 'at': op.get('at')}, ensure_ascii=False) + '\n')
                    n += 1
                elif op.get('op') == 'qa':
                    qp = os.path.join(L, 'wealth', 'qa', f"{op['id']}.json")
                    if not os.path.exists(qp):
                        os.makedirs(os.path.dirname(qp), exist_ok=True)
                        rec = {'id': op['id'], 'q': op['q'], 'at': op.get('at'), 'status': op.get('status') or '대기'}
                        if op.get('engine'):
                            rec['engine'] = op['engine']
                        with open(qp, 'w', encoding='utf-8') as f:
                            json.dump(rec, f, ensure_ascii=False, indent=1)
                    n += 1
                elif op.get('op') == 'qa_upd' and QID_RE.match(str(op.get('id') or '')) and isinstance(op.get('set'), dict):
                    # 12/11 물어보기 API 협의체(core/wealth/ask_api.py) — 답·상태를 장부 qa 파일에 합침
                    qp = os.path.join(L, 'wealth', 'qa', f"{op['id']}.json")
                    cur = _load(qp, {}) or {}
                    if cur.get('status') != '답함' or op['set'].get('status') == '답함':
                        cur.update({k: v for k, v in op['set'].items() if k in QA_UPD_KEYS})
                        os.makedirs(os.path.dirname(qp), exist_ok=True)
                        with open(qp, 'w', encoding='utf-8') as f:
                            json.dump({'id': op['id'], **cur}, f, ensure_ascii=False, indent=1)
                    n += 1
                elif op.get('op') == 'import':
                    tmp = {'accounts': accs, 'holdings': hold}
                    _, how, ch = import_op(tmp, op, op.get('at'))
                    os.makedirs(db, exist_ok=True)
                    with open(ch_p, 'a', encoding='utf-8') as f:
                        f.write(json.dumps(ch, ensure_ascii=False) + '\n')
                    n += 1
                elif op.get('op') == 'account':
                    a, new = add_account(accs, op)
                    if new and a['id'] != op.get('id'):
                        print(f'계좌 id가 거울과 다름(장부 {a["id"]}) — 거울을 장부로 다시 맞춤')
                    n += 1
                elif op.get('op') == 'apply':
                    if not any(x.get('id') == op['account'] for x in accs.get('accounts') or []):
                        print('장부에 없는 계좌 작업 1건 버림')
                        continue
                    ch, _, _, _ = apply_op(hold, op, op.get('at'))
                    os.makedirs(db, exist_ok=True)
                    with open(ch_p, 'a', encoding='utf-8') as f:
                        f.write(json.dumps(ch, ensure_ascii=False) + '\n')
                    n += 1
            except Exception as e:
                failed += 1
                print(f'작업 1건 실패 {type(e).__name__}')
                _append(P['ops'] + '.bad', {**op, 'err': type(e).__name__, 'failed_at': stamp()})   # 버리지 않고 남김(12/22)
        os.makedirs(db, exist_ok=True)
        for p, obj in ((acc_p, accs), (hold_p, hold)):
            with open(p + '.tmp', 'w', encoding='utf-8') as f:
                json.dump(obj, f, ensure_ascii=False, indent=1)
            os.replace(p + '.tmp', p)   # 쓰는 중에 감시가 잘린 파일을 읽지 않게
        with open(ids_p + '.tmp', 'w', encoding='utf-8') as f:   # 이 장부가 품은 작업 이름표 — 올라간 뒤 새로 받은 장부에 있으면 일지에서 지운다
            json.dump((ids + [o['oid'] for o in ops])[-3000:], f)
        os.replace(ids_p + '.tmp', ids_p)
        if failed:
            _ops_alarm(L, failed)
    try:
        import sys
        if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import auto_act      # 12/12 계좌가 바뀌면 행동 요령을 자동 채점(사람에게 묻지 않음)
        auto_act.run(L)
    except Exception as e:
        print(f'자동 채점 못 함 {type(e).__name__}')
    try:
        notify(L, _load(os.path.join(db, 'accounts.json')))
    except Exception as e:
        print(f'알림 줄 못 씀 {type(e).__name__}')
    if data and os.path.isdir(data):
        with LOCK:
            m = build_mirror(L)
            _replay(m, _jsonl(P['ops']))      # 이 사이 들어온 작업
            _write(P['mirror'], m)
            try:
                _diary().sync_mirror(L, data)
            except Exception as e:
                print(f'매매 일기 거울 못 씀 {type(e).__name__}')
    return n, f'장부에 작업 {n}건 넣음'


def _runs(name):
    """누가 할지(예산판 lean 칸 — B 구독이 먼저인 달이 있다). 못 읽으면 전처럼 API."""
    try:
        import importlib.util
        sp = importlib.util.spec_from_file_location('seoks_api_exec', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'api_exec.py'))
        m = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(m)
        return m.runs_line(name)
    except Exception:  # noqa: BLE001
        return 'API'


def _letter(acc, req, t):
    why = '\n'.join(f'  - {w}' for w in req.get('why') or [])
    return f"""# 자산관리사 판단 요청 — 계좌 {acc} (보유 바뀜)
- 보낸 곳: 서버 wealth-judge-req(자동)
- 받는 곳: b
- 급함: 즉시
- 할 때: 바로
- 모델: judge
- 실행: {_runs('판단요청')}
- 상한: 웹 검색 0회 · 계정 B 사용량 약 8% 안
- 결과 둘 곳: 비공개 장부 seoks-ledger `wealth/judgments/{acc}/<YYYYMMDD-HHMM>.json` (B가 못 쓰면 드라이브 `AI/자산관리사/판단_B/` — 전략실이 옮김) + hq 결과 편지(보유·숫자 없이)
- 계좌: {acc} · 지문은 공개 편지에 쓰지 않음(12/14 — 종목 적은 계좌는 대입으로 풀림) → 장부 holdings.json의 이 계좌 `fp`(없으면 `python3 -c "import sys;sys.path.insert(0,'core/wealth');import book"`의 book.fp_of)로 · 처음 바뀐 때 {str(req.get('first'))[:16]} · 마지막 {str(req.get('last'))[:16]}
- 까닭:
{why}
- 할 일: core/wealth/JUDGE.md 3절대로 이 계좌 판단(보유는 장부 `wealth/db/holdings.json`의 이 계좌, 판단 틀 그대로 — 새 종목이면 4절 약정 초안도) → 같은 구성(지문 같은) 계좌는 묶어 같은 판단을 씀 → 모아보기 판단 요청 편지를 `core/signal/hq/inbox/<시각>-wealth-모아보기-판단요청.md`에(같은 틀, 보유 없이 계좌 id·지문만).
- 지킬 것: 이 일감·결과 편지·커밋 메시지에 종목·수량·금액·계좌 이름을 쓰지 않는다. 판단 파일에 `fp`를 꼭 넣는다(화면이 '보유가 바뀐 뒤 판단 대기 중'을 이걸로 가린다).
- 만든 때: {t}
"""


QID_RE = re.compile(r'^\d{8}-\d{6}-[0-9a-f]{4}$')
QA_API_STUCK_MIN = 10        # API 협의체(ask_api.py)가 '생각 중'인 채 10분 — 서비스가 멈춘 것, B로 넘김(보통 2분 안)
QA_UPD_KEYS = ('status', 'answer', 'answered_at', 'engine', 'sec', 'usage', 'usd', 'model', 'note', 'partial', 'scope', 'via', 'mode')
QA_REWAKE_MIN = 25           # 질문 편지 뒤 25분 지나도 '대기'면 B를 한 번 더 깨움(12/11 화면 개편 — 약속 20분 + 여유 5분)


def _qa_letter(hub, qid, at, t, again=False):
    """물어보기 편지 → core/b/inbox(12/11 석스님 — B 실행기(즉시) 루틴이 실제로 깨어나 처리). 본문엔 id만."""
    tag = '-다시' if again else ''
    out = os.path.join(hub, 'core', 'b', 'inbox', f'{t:%Y%m%d-%H%M}-wealth-질문-{qid}{tag}.md')
    if os.path.exists(out):
        return None
    os.makedirs(os.path.dirname(out), exist_ok=True)
    head = f'다시 깨움 — {QA_REWAKE_MIN}분 지나도 답이 없음. ' if again else ''
    with open(out, 'w', encoding='utf-8') as f:
        f.write(f"""# 자산관리사 물어보기 — 질문 {qid}{' (다시)' if again else ''}
- 보낸 곳: 서버 wealth-judge-req(자동)
- 받는 곳: b
- 급함: 즉시
- 할 때: 바로
- 실행: API (비공개 장부 seoks-ledger가 필요 — 12/12 수신기 판정, B 회차는 건너뜀)
- 모델: judge (살까/팔까면 협의체 3명)
- 상한: 웹 검색 6회 안 · 계정 B 사용량 약 10% 안 · 답은 20분 안 목표
- 결과 둘 곳: 비공개 장부 seoks-ledger `wealth/qa/{qid}.json`(답 칸) + `core/signal/hq/inbox/<시각>-b-결과.md`(질문·종목 없이)
- 질문: 비공개 장부 `wealth/qa/{qid}.json`(이 편지엔 질문 내용을 쓰지 않음) · 받은 때 {str(at)[:16]}
- 할 일: {head}장부를 add_repo(push)로 붙여 `wealth/qa/{qid}.json`을 읽는다 → 이미 `status: 답함`이면 손대지 않고 끝 → 아니면 `core/wealth/JUDGE.md` 11·12·13절대로 답을 같은 파일에 쓴다 — 사실이면 judge 한 명(5분 안), 살까/팔까면 협의체(Claude 둘 서로 안 보게 + 제미나이, 15분 넘으면 Claude 대신, 20분 안 — 넘으면 중간 답 `partial`부터). 답 칸: `answer`{{conclusion, confidence, line, reasons[], triggers[], remove, council[], alternatives[]}} — 표준 모양은 장부 `wealth/qa/20261211-061715-5ae1.json`(12/11 화면 개편)·`status: 답함`·`answered_at`. 트리거는 장부 `wealth/triggers.json`에도. 서버 wealth-book이 보고 앱 푸시 "답이 왔어요".
- 지킬 것: 이 편지·결과 편지·커밋 메시지(허브)에 질문 내용·종목·수량·계좌를 쓰지 않는다.

## 막힌 것
없음
""")
    return out


def qa_rewake(data, hub, t=None, wait_min=QA_REWAKE_MIN):
    """거울에서 '대기'인 질문이 wait_min 분 넘었으면 B 편지 한 번 더(질문마다 한 번 — 표시 qa_rewake/<id>).
    ask_api.py가 받은 질문(engine api-2)은 빼고: 그쪽은 컴퓨터가 켜지면 스스로 이어서 답한다(12/30)."""
    t = t or now()
    b = _load(_paths(data)['mirror'])
    made = []
    mark = os.path.join(_paths(data)['req'], '..', 'qa_rewake')
    for q in (b.get('qa') if isinstance(b, dict) else None) or []:
        qid = str(q.get('id') or '')
        if q.get('engine') == 'api-2' or q.get('status') not in ('대기', '생각 중') or q.get('answer') or not QID_RE.match(qid) or os.path.exists(os.path.join(mark, qid)):
            continue
        try:
            at = dt.datetime.fromisoformat(str(q.get('at')))
            if at.tzinfo is None:
                at = at.replace(tzinfo=t.tzinfo)
        except Exception:
            continue
        if (t - at).total_seconds() < (QA_API_STUCK_MIN if q.get('status') == '생각 중' else wait_min) * 60:
            continue
        out = _qa_letter(hub, qid, q.get('at'), t, again=True)
        _write(os.path.join(mark, qid), {'id': qid, 'at': t.isoformat(timespec='minutes')})
        if out:
            made.append(os.path.relpath(out, hub))
    return made


def letters(data, hub, wait_min=DEBOUNCE_MIN):
    """마지막 변화 뒤 wait_min 분 지난 판단 요청만 일감으로. 반환: 만든 파일 목록."""
    rq = _paths(data)['req']
    made = []
    t = now()
    for p in sorted(glob.glob(os.path.join(rq, '*.json'))):
        r = _load(p)
        if not isinstance(r, dict) or not ACC_RE.match(str(r.get('account') or '')):
            os.remove(p)
            continue
        try:
            last = dt.datetime.fromisoformat(str(r.get('last')))
        except Exception:
            last = t
        if (t - last).total_seconds() < wait_min * 60:
            continue
        if r.get('fp_before') == r.get('fp_after'):     # 바뀌었다 되돌아옴 — 판단 필요 없음
            os.remove(p)
            continue
        name = f'{t:%Y%m%d-%H%M}-판단요청-{r["account"]}.md'
        out = os.path.join(hub, 'core', 'b', 'inbox', name)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'w', encoding='utf-8') as f:
            f.write(_letter(r['account'], r, t.isoformat(timespec='minutes')))
        os.remove(p)
        made.append(os.path.relpath(out, hub))
    for p in sorted(glob.glob(os.path.join(rq, '..', 'qa_req', '*.json'))):   # 물어보기 — 미루지 않음, 본문엔 id만
        r = _load(p) or {}
        qid = str(r.get('id') or '')
        if QID_RE.match(qid):
            out = _qa_letter(hub, qid, r.get('at'), t)
            if out:
                made.append(os.path.relpath(out, hub))
        os.remove(p)
    made += qa_rewake(data, hub, t)
    for p in sorted(glob.glob(os.path.join(rq, '..', 'review', '*.json'))):
        r = _load(p) or {}
        acc = str(r.get('account') or '')
        if ACC_RE.match(acc):
            out = os.path.join(hub, 'core', 'signal', 'hq', 'inbox', f'{t:%Y%m%d-%H%M}-wealth-계좌검토-{acc}.md')
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, 'w', encoding='utf-8') as f:
                f.write(f"""# 자산관리사 — 앱 금고 계좌 합치기 검토 (계좌 {acc})
- 보낸 곳: 서버 wealth-judge-req(자동) · 받는 곳: hq · 급함: 다음 정기 · 종류: 검토
- 앱 금고(12/10 단순화판)에서 옮긴 계좌가 장부의 {'이름은 다르지만 보유 지문(종목·수량)이 같은 계좌' if r.get('why') == 'fp' else '이름 비슷한 계좌 둘 이상'}({', '.join(r.get('candidates') or [])})과 겹쳐 새 계좌 {acc}로 두었음(이름 끝 '(검토)'). 합치기 전까지 모아보기 합계에 두 번 들어갈 수 있음.
- 할 일: 장부 `wealth/db/accounts.json`·`changes.jsonl`(needs_review 줄)을 보고 어느 계좌인지 정해 합치기(채팅으로 석스님께 한 번 확인).

## 막힌 것
없음
""")
            made.append(os.path.relpath(out, hub))
        os.remove(p)
    return made


# ───────────── 하루 한 장 ─────────────
def _pool_close(hub, ticker):
    """공동 시세 풀의 마지막 종가 (날짜, 종가, 묵음) — 없으면 None. 국내 여섯 자리는 .KS·.KQ로 찾는다(12/22 — px 파일이 아침에 하루 더 묵던 것)."""
    try:
        import sys
        p = os.path.join(hub, 'core', 'data')
        if p not in sys.path:
            sys.path.insert(0, p)
        import prices as P
        t = str(ticker or '')
        names = [t + '.KS', t + '.KQ'] if re.fullmatch(r'[0-9][0-9A-Z]{5}', t) else [t]
        got = P.get_daily(names, app='wealth', allow_fetch=False)
        best = max((b for b in (got.get(n) for n in names) if b and b[-1].get('close')), key=lambda b: b.last, default=None)
        return (best.last, float(best[-1]['close']), bool(best.stale)) if best is not None else None
    except Exception:  # noqa: BLE001  풀이 없는 곳(클라우드·시험)은 예전대로
        return None


def _px(hub, ticker):
    """px 파일 값에, 풀 종가가 더 새것이면 그 날짜·종가로 → (날짜, 종가, 최근 1년 주당 배당 합, 고른 한 해치) 또는 None.
    배당 내역은 px 파일 것이지만 두 합계는 고른 종가 날짜를 기준일로 다시 센다(12/22 다13 세 번째 — 종가는 새 날짜인데 1년 창은 옛 날짜이던 것)."""
    b = _pool_close(hub, ticker)
    a = _px_file(hub, ticker, b[0] if b else None)   # 파일은 한 번만 읽는다 — 두 번째 읽기만 실패하면 배당이 0이 되던 것
    if b and (a is None or b[0] > a[0]):
        return (b[0], b[1], *(a[2:] if a else (0, 0)))
    return a


def _px_far(hub, ticker):
    """px 파일에도 공동 풀에도 없는 종목(목록 밖 ETF)의 마지막 종가 → (날짜, 종가) 또는 None. 바로 받아 비공개 하루 한 장에만 적고, 공개 풀이나 '빠진 종목' 기록에는 남기지 않는다(12/31)."""
    t = str(ticker or '').strip().upper()
    if not re.fullmatch(r'[A-Z]{1,5}([.-][A-Z])?', t):
        return None
    try:
        import sys
        p = os.path.join(hub, 'core', 'data')
        if p not in sys.path:
            sys.path.insert(0, p)
        import prices as P
        n = P.now_kst()
        rows, _ = P.yahoo_daily(t.replace('.', '-'), n.date() - dt.timedelta(days=12))
        end = P.last_us_session(n).isoformat()      # 장중의 덜 끝난 값은 쓰지 않음
        r = [x for x in rows or [] if x.get('close') and x['date'] <= end]
        return (r[-1]['date'], float(r[-1]['close'])) if r else None
    except Exception:  # noqa: BLE001  못 받으면 예전처럼 비움
        return None


def _px_stale(d, cur):
    """종가 날짜가 마지막 거래일보다 앞이면 True(국내는 전 거래일까지 봐줌)."""
    try:
        import prices as P
        return d < P.expected_date('005930.KS' if cur == 'KRW' else 'SPY').isoformat()
    except Exception:  # noqa: BLE001
        return False


def _px_file(hub, ticker, asof=None):
    """허브 stock/data/px/<키>.json(Stock 시세 형식 d0·dd·c·dv) → (날짜, 종가, 최근 1년 주당 배당 합, 고른 한 해치) 또는 None.
    asof(날짜 글자)가 파일의 마지막 봉보다 뒤면 배당 두 합계만 그 날을 기준일로 센다 — 날짜·종가는 파일의 마지막 봉 그대로."""
    o = _load(os.path.join(hub, 'stock', 'data', 'px', f'{ticker}.json'))
    if not isinstance(o, dict) or not o.get('c'):
        return None
    d = dt.date.fromisoformat(str(o['d0'])[:10])
    days = [d]
    for x in o.get('dd') or []:
        d = d + dt.timedelta(days=int(x))
        days.append(d)
    last = days[min(len(days), len(o['c'])) - 1]
    base = max(last, _ymd(asof) or last)
    return last.isoformat(), float(o['c'][-1]), round(_div_1y(o.get('dv'), base), 6), round(_div_1y(o.get('dv'), base, even=True), 6)


def _ymd(s):
    """20251219 · '2025-12-19' · '2025/12/19' → date. 여덟 자리(연 넷·달 둘·날 둘)가 아니면 None — 숫자만 이어 붙이면 '2026-1-15'가 11월 5일로 읽힌다."""
    m = re.match(r'\s*(\d{4})[-/.]?(\d{2})[-/.]?(\d{2})(?!\d)', str(s))
    try:
        return dt.date(*map(int, m.groups())) if m else None
    except ValueError:
        return None


def _div_1y(dv, last, even=False):
    """배당락일이 (기준일−365일, 기준일] 안인 주당 배당 합 — 실제 지급건을 모두 더한다(12/22 다13 두 번째: 350일 컷이 특별배당·연 1회 배당의 실제 지급을 지웠다).
    날짜는 숫자·글자 모두 date로 바꿔 견준다(글자 비교라 기준 해 1월부터 다 들어가 최대 두 배이던 것).
    even=True = '고른 한 해치'(칸 이름 div_even_ps) — 배당락일이 해마다 며칠씩 앞당겨지면 365일 안에 같은 차례가 두 번 든다(연 1회 배당이면 두 해치).
    가장 새 배당에서 350일(한 해 40번 넘게 주면 360일) 이상 떨어진 옛 차례를 뺀 어림값이고 특별배당·횟수가 바뀐 해에는 틀릴 수 있다."""
    win = sorted((d, float(a)) for d, a in ((_ymd(x[0]), x[1]) for x in dv or []) if d and last - dt.timedelta(days=365) < d <= last)
    if even and win:
        cut = win[-1][0] - dt.timedelta(days=360 if len(win) > 40 else 350)
        win = [(d, a) for d, a in win if d > cut]
    return sum(a for _, a in win)


def daily(L, hub, date=None):
    L = os.path.realpath(L)
    hold = _load(os.path.join(_db(L), 'holdings.json'))
    if not isinstance(hold, dict) or not hold.get('accounts'):
        return None, '보유 장부가 아직 없음'
    date = date or f'{now():%Y-%m-%d}'
    out = {'date': date, 'made': stamp(), 'fx_rule': '평가액은 원래 통화 — 원화 합은 보는 날 환율로', 'accounts': {}}
    miss = 0
    for acc, a in (hold.get('accounts') or {}).items():
        rows, val = [], {}
        for h in a.get('holdings') or []:
            p = _px(hub, h.get('ticker'))
            r = {'ticker': h.get('ticker'), 'qty': h.get('qty'), 'avg': h.get('avg'), 'cur': h.get('cur')}
            if p:
                r.update({'px_date': p[0], 'close': p[1], 'value': round(p[1] * float(h.get('qty') or 0), 2),
                          'div_ttm_ps': p[2], 'div_ttm': round(p[2] * float(h.get('qty') or 0), 2), 'div_even_ps': p[3],   # div_even_ps = 겹친 차례를 뺀 고른 한 해치(어림)
                          'yield_pct': round(p[2] / p[1] * 100, 2) if p[1] else None})
                if _px_stale(p[0], h.get('cur')):
                    r['stale'] = True
                val[h.get('cur') or 'KRW'] = round(val.get(h.get('cur') or 'KRW', 0) + r['value'], 2)
            elif (f := _px_far(hub, h.get('ticker'))):      # 배당은 모르므로 적지 않음
                c = h.get('cur') or 'USD'
                r.update({'px_date': f[0], 'close': f[1], 'value': round(f[1] * float(h.get('qty') or 0), 2)})
                val[c] = round(val.get(c, 0) + r['value'], 2)
            else:
                miss += 1
            rows.append(r)
        out['accounts'][acc] = {'fp': a.get('fp'), 'holdings': rows, 'cash': a.get('cash') or {}, 'value_by_cur': val,
                                **{k: a[k] for k in ('updated', 'cash_at') if a.get(k)}}
    p = os.path.join(_db(L), 'daily', f'{date}.json')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return p, f'하루 한 장 {date} — 계좌 {len(out["accounts"])}개, 시세 없는 종목 {miss}개'


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('sync')
    s.add_argument('--ledger', required=True)
    s.add_argument('--data', required=True)
    l = sub.add_parser('letters')
    l.add_argument('--data', required=True)
    l.add_argument('--hub', default=HUB)
    l.add_argument('--wait', type=int, default=DEBOUNCE_MIN)
    d = sub.add_parser('daily')
    d.add_argument('--ledger', required=True)
    d.add_argument('--hub', default=HUB)
    d.add_argument('--date', default=None)
    a = ap.parse_args()
    if a.cmd == 'sync':
        if not os.path.isdir(a.data):
            print('자료 폴더 없음(설치 전) — 끝')
            return
        print(sync(a.ledger, a.data)[1])
    elif a.cmd == 'letters':
        if not os.path.isdir(a.data):
            print('자료 폴더 없음(설치 전) — 끝')
            return
        made = letters(a.data, a.hub, a.wait)
        print(f'판단 요청 일감 {len(made)}건')
    else:
        print(daily(a.ledger, a.hub, a.date)[1])


if __name__ == '__main__':
    main()
