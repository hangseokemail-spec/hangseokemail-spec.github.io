"""AI 작업실 명령 받기 — 레이더 API 서버(qa_api.py)가 불러 쓰는 모듈(표준 라이브러리만, 키 없음).

석스님 12/18 06:27 "내가 붙여넣기 하고 이런건 말이 안되고..거기 글로 치면 바로 연락이 닿아야지",
06:27 "대장은 프로젝트마다 정하면 좋겠어".

  POST /api/workroom/order {text, project?, lead?}  같은 잠금 쿠키(실적 레이더·자산관리사) — 자료 폴더 workroom/orders/in/에 한 장
  GET  /api/workroom/orders                         최근 명령 12개(상태: 접수 → 대장에게 전달 → 대장 깨움) + 프로젝트별 대장
  POST /api/workroom/lead {project, lead}           프로젝트 대장 정하기(자료 폴더 workroom/leads.json)
  GET  /api/workroom/state                          실행기 workroom-state가 만든 작업실 상태(자료 폴더 workroom/state.json)

이 모듈은 자료 폴더(/srv/seoks/state/radar-data)에만 쓴다. 비공개 장부로 옮기고 대장을 깨우는 일은
실행기 작업 workroom-order(core/workroom/order_bridge.py, 1~2분)가 한다. 명령 글은 공개 허브에 쓰지 않는다.
"""
import datetime as dt
import json
import os
import re
import secrets

KST = dt.timezone(dt.timedelta(hours=9))
ID_RE = re.compile(r'^[a-z][a-z0-9_]{0,23}$')
MAX_TEXT = 1200


class Reject(ValueError):
    pass


def _dir(L, *p):
    d = os.path.join(L, 'workroom', *p)
    os.makedirs(d, exist_ok=True)
    return d


def _load(p, d):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def _save(p, obj):
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def _clean(s, n):
    s = re.sub(r'[\x00-\x08\x0b-\x1f\x7f]', '', str(s or '')).strip()
    return s[:n]


def leads(L):
    return _load(os.path.join(_dir(L), 'leads.json'), {})


def set_lead(L, body):
    proj = _clean(body.get('project'), 60)
    lead = _clean(body.get('lead'), 24)
    if not proj:
        raise Reject('프로젝트 이름이 없음')
    if not ID_RE.match(lead):
        raise Reject('대장 id가 틀림')
    d = leads(L)
    d[proj] = lead
    _save(os.path.join(_dir(L), 'leads.json'), d)
    return {'ok': True, 'leads': d}


def post(L, body):
    text = _clean(body.get('text'), MAX_TEXT)
    if not text:
        raise Reject('시킬 일이 비었음')
    proj = _clean(body.get('project'), 60)
    lead = _clean(body.get('lead'), 24) or (leads(L).get(proj) if proj else '') or 'lead'
    if not ID_RE.match(lead):
        raise Reject('대장 id가 틀림')
    names = body.get('names') if isinstance(body.get('names'), dict) else {}
    t = dt.datetime.now(KST)
    oid = f'{t:%Y%m%d-%H%M%S}-{secrets.token_hex(2)}'
    rec = {'id': oid, 'at': t.isoformat(timespec='seconds'), 'text': text, 'project': proj, 'lead': lead,
           'lead_name': _clean(names.get(lead), 20), 'state': '접수'}
    _save(os.path.join(_dir(L, 'orders', 'in'), oid + '.json'), rec)
    if proj and lead and body.get('remember'):
        d = leads(L)
        d[proj] = lead
        _save(os.path.join(_dir(L), 'leads.json'), d)
    return {'ok': True, 'id': oid, 'state': '접수'}


def listing(L):
    out = []
    for sub in ('in', 'done'):
        d = _dir(L, 'orders', sub)
        for f in sorted(os.listdir(d))[-12:]:
            if f.endswith('.json'):
                r = _load(os.path.join(d, f), None)
                if r:
                    out.append(r)
    out.sort(key=lambda r: r.get('at', ''))
    return {'ok': True, 'orders': out[-12:], 'leads': leads(L)}


def handle(L, method, path, raw):
    """qa_api에서 부르는 한 길. (code, obj)"""
    p = path.rstrip('/')
    if method == 'GET' and p.endswith('/workroom/orders'):
        return 200, listing(L)
    if method == 'GET' and p.endswith('/workroom/state'):   # 실행기 workroom-state가 2분마다 만든 상태(잠금 뒤에서만)
        st = _load(os.path.join(_dir(L), 'state.json'), None)
        return (200, st) if st else (404, {'ok': False, 'error': '상태가 아직 없음'})
    if method == 'POST':
        try:
            body = json.loads(raw or '{}') or {}
        except ValueError:
            return 400, {'ok': False, 'error': '보낸 모양이 틀림'}
        try:
            if p.endswith('/workroom/order'):
                return 200, post(L, body)
            if p.endswith('/workroom/lead'):
                return 200, set_lead(L, body)
        except Reject as e:
            return 400, {'ok': False, 'error': str(e)}
    return 404, {'ok': False, 'error': '없는 길'}
