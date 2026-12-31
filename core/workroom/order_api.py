"""AI 작업실 명령 받기 — 레이더 API 서버(qa_api.py)가 불러 쓰는 모듈(표준 라이브러리만, 키 없음).

석스님 12/18 06:27 "내가 붙여넣기 하고 이런건 말이 안되고..거기 글로 치면 바로 연락이 닿아야지",
06:27 "대장은 프로젝트마다 정하면 좋겠어".

  POST /api/workroom/order {text, project?, lead?}  같은 잠금 쿠키(실적 레이더·자산관리사) — 자료 폴더 workroom/orders/in/에 한 장
  GET  /api/workroom/orders                         최근 명령 12개(상태: 접수 → 대장에게 전달 → 대장 깨움) + 프로젝트별 대장
  POST /api/workroom/lead {project, lead}           프로젝트 대장 정하기(자료 폴더 workroom/leads.json)
  GET  /api/workroom/state                          실행기 workroom-state가 만든 작업실 상태(자료 폴더 workroom/state.json)
  POST /api/workroom/beat {who, phase, text, project?, kind?, by?, oid?}  ★ 잠금 없음 — 어느 계정·세션이든 일 한 줄(12/18 석스님 "모든 계정의 모든 프로젝트가 다 보고")
       phase "order" = 석스님 지시를 받은 쪽이 남기는 지시 한 줄(캐릭터는 안 움직이고 '지시 흐름'에만, oid 없으면 만들어 돌려줌) · oid = 지시 번호(12/20, track.py)
       이름표(명부 id)·글자 수·키 모양 거르기·IP당 시간 60번. 자료 폴더 workroom/beats/beat-*.json에만, 화면엔 잠금 뒤에서만 보임.

이 모듈은 자료 폴더(/srv/seoks/state/radar-data)에만 쓴다. 비공개 장부로 옮기고 대장을 깨우는 일은
실행기 작업 workroom-order(core/workroom/order_bridge.py, 1~2분)가 한다. 명령 글은 공개 허브에 쓰지 않는다.
"""
import datetime as dt
import glob
from datetime import datetime
import json
import os
import re
import secrets
import sys
import threading
import time

try:   # 지시 흐름(지시 → 실행 → 결과, 12/20 track.py). 깨져도 나머지 화면은 그대로
    import importlib.util as _ilu
    _sp = _ilu.spec_from_file_location('workroom_track', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'track.py'))
    track = _ilu.module_from_spec(_sp)
    _sp.loader.exec_module(track)
except Exception:  # noqa: BLE001
    track = None

try:   # 지금 실제로 도는 것(프로세스)을 얹는 부품. 고장 나도 옛 화면은 뜬다
    _sp2 = _ilu.spec_from_file_location('workroom_live', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'live.py'))
    live = _ilu.module_from_spec(_sp2)
    _sp2.loader.exec_module(live)
except Exception:  # noqa: BLE001
    live = None

KST = dt.timezone(dt.timedelta(hours=9))
ID_RE = re.compile(r'^[a-z][a-z0-9_]{0,23}$')
MAX_TEXT = 1200


class Reject(ValueError):
    pass


def _dir(L, *p):
    d = os.path.join(L, 'workroom', *p)
    os.makedirs(d, exist_ok=True)
    return d


def _bdir(L):
    """한 줄 보고 폴더 — qa_api(seoks-radar)가 늘 쓸 수 있는 자료 폴더 바로 밑(workroom/은 실행기가 만들어 쓰기 거절될 수 있음)."""
    d = os.path.join(L, 'workroom-beats')
    os.makedirs(d, exist_ok=True)
    return d


def _load(p, d):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _save(p, obj):
    tmp = '%s.%d.%s.tmp' % (p, os.getpid(), secrets.token_hex(3))   # 동시 저장이 서로 깨지지 않게(네온 검토)
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def _clean(s, n):
    s = re.sub(r'[\x00-\x08\x0b-\x1f\x7f]', '', str(s or '')).strip()
    if '\ufffd' in s:   # 12/20 깨진 한글(윈도 셸 인코딩)이 목표 칸에 '����'로 뜸 — 깨진 글자는 지우고, 반 넘게 깨졌으면 비움
        k = s.count('\ufffd')
        s = re.sub(r'\s{2,}', ' ', s.replace('\ufffd', '')).strip()
        if k * 2 > len(s) + k:
            s = ''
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


# ---- 실시간 겹치기(12/18 석스님 "언제나 실시간으로 … 각 계정의 연산력으로 뭘 하는지") ----
# 실행기가 작업 시작·끝마다 자료 폴더 workroom/now/<작업>.json을 바로 남긴다(runner.py wr_beat).
# 화면이 상태를 물을 때마다 그 파일들을 읽어, 지금 돌고 있는 작업을 그 계정 캐릭터에 얹는다.
_HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


_fresh = {'t': 0}


def _state(L):
    """작업실 상태 원본. 실행기 workroom-state(2분)가 밀리면(아침 창 등) 이 서버가 직접 다시 만든다 — 12/19 석스님
    '지금은 아무것도 안 나오는데' (실행기 상태가 2시간 묵어 모두 휴게실). 6분 넘게 묵었으면 2분에 한 번만 직접 짓고
    자기 자료 폴더(workroom-beats/state-live.json)에 둔다. 둘 중 새것을 쓴다."""
    import subprocess
    import time
    a = os.path.join(_dir(L), 'state.json')
    b = os.path.join(_bdir(L), 'state-live.json')
    mt = lambda f: os.path.getmtime(f) if os.path.exists(f) else 0
    newest = max(mt(a), mt(b))
    if time.time() - newest > 360 and time.time() - _fresh['t'] > 120:
        _fresh['t'] = time.time()
        try:   # 요청을 막지 않게 뒤에서 짓고 다음 요청부터 씀(12/19 — 기다리게 했더니 서버가 502)
            subprocess.Popen(['nice', '-n', '15', 'sh', '-c', 'timeout 90 python3 "$0" --hub "$1" --out "$2.tmp" --ok-same --detail && mv -f "$2.tmp" "$2"',
                              os.path.join(_HUB, 'core', 'workroom', 'build_state.py'), _HUB, b],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except Exception:
            pass
    f = b if mt(b) > mt(a) else a
    return _load(f, None) or _load(os.path.join(_HUB, 'core', 'workroom', 'state.json'), None) or {'v': 1, 'members': {}, 'projects': [], 'events': []}
_JOBS = {'t': 0, 'map': {}}
RULES = [('workroom-order', 'lead'), ('codex', 'astra'), ('gpt', 'astra'), ('agy', 'gem'), ('gemchat', 'gem'),
         ('gemini', 'gem'), ('grok', 'grok'), ('muse', 'muse'), ('agent-post', 'muse')]
NOW_SKIP = {'workroom-state'}
LABEL = {'radar-api-card': '실적 레이더 카드 쓰기', 'firm-fill': 'TOP100 회사 설명 채우기', 'firm-about': 'TOP100 회사 설명 쓰기', 'firm-think': 'TOP100 회사 생각 다시 쓰기',
         'firm-strength': '이익의 튼튼함 확인하기', 'firm-promises': '회사가 한 약속 뽑기', 'report-pick': '증권사 리포트 고르기',
         'agent-tasks': '일감 통로 — 맡긴 일 처리', 'radar-ko': '실적 레이더 한글 풀이', 'gemchat-push': '제미나이 채팅으로 일 보내기',
         'gemchat-pull': '제미나이 채팅 답 받기', 'gemchat-daily-late': '제미나이 아침 일 챙기기', 'wealth-council-gemini': '자산관리사 협의체 자리',
         'agent-post-sync': '뮤즈 통로 주고받기', 'grok-x-pull': 'X 글 읽어 오기', 'grok-main-pull': '그록 아침 수집',
         'grok-close-digest': '그록 마감 요약', 'role-trial': '역할 시험', 'peer-model-watch': '새 모델 살피기',
         'gem-model-trial': '모델 시험 채점', 'report-gpt-fetch': '증권사 리포트 받기', 'report-gpt-ask': '증권사 리포트 찾기 부탁',
         'workroom-order': '석스님 명령을 대장에게 전달', 'agy-usage': '제미나이 사용량 재기', 'seokonomy-agents': '석코노미 동료 검토'}


_WHAT = {}


def _jobmap():
    import time
    if time.time() - _JOBS['t'] < 300:
        return _JOBS['map']
    m = {}
    try:
        for j in json.load(open(os.path.join(_HUB, 'core', 'runner', 'jobs.json'), encoding='utf-8')).get('jobs', []):
            name = j.get('name') or ''
            txt = (name + ' ' + json.dumps(j.get('cmd') or j.get('run') or '', ensure_ascii=False)).lower()
            who = next((w for k, w in RULES if k in txt), None)
            if j.get('title'):
                _WHAT[name] = j['title']
            if who:
                m[name] = {'who': who, 'note': LABEL.get(name, '')}
    except Exception:
        pass
    _JOBS.update(t=time.time(), map=m)
    return m


def _label(j):
    """작업의 쉬운 이름: 적어 둔 이름, 없으면 그 작업이 부르는 코드의 첫 설명 줄. 새 작업도 저절로 이름이 붙는다."""
    if j not in _WHAT and live:
        c = [x for x in re.findall(r'core/[\w/.-]+\.py', live.cmds().get(j, '')) if 'codex_auth' not in x]
        t = live.watch.label('/' + c[0], _HUB) if c else ''
        _WHAT[j] = t if re.search('[가-힣]', t) else j
    return LABEL.get(j) or _WHAT.get(j) or j


def _ts(x):
    try:
        t = datetime.fromisoformat(str(x))
        return t if t.tzinfo else t.replace(tzinfo=KST)
    except Exception:
        return None


def _notes(L, nowt):
    """텔레그램에 보내지 않는 알림(core/notify/gate.py note, 12/31). 하루 안의 것을 상황실 대화 줄에 섞는다."""
    out = []
    try:
        with open(os.path.join(_dir(L), 'notes.jsonl'), encoding='utf-8') as f:
            for r in f.read().splitlines()[-60:]:
                r = json.loads(r)
                t = _ts(r.get('at'))
                if t and r.get('text') and 0 <= (nowt - t).total_seconds() + 60 < 86400:
                    out.append({'at': t.isoformat(timespec='minutes'), 'who': '알림', 'text': str(r['text'])[:600]})
    except (OSError, ValueError):
        pass
    return out


def overlay(L, st):
    nowt = datetime.now(KST)
    jm = _jobmap()
    mem = st.setdefault('members', {})
    ev = st.setdefault('events', [])
    d = os.path.join(_dir(L), 'now')
    beats, says = [], []
    for f in glob.glob(os.path.join(d, '*.json')):
        b = _load(f, None) or {}
        if b.get('phase') == 'say' and b.get('who'):
            says.append(b)
            continue
        if b.get('job') in NOW_SKIP or b.get('job') not in jm:
            continue
        beats.append(b)
    # 허브 core/workroom/live/<id>.json — 각 세션이 beat.py로 남긴 한 줄(서버 허브는 1분마다 당김)
    for f in glob.glob(os.path.join(_HUB, 'core', 'workroom', 'live', '*.json')):
        if '-' in os.path.basename(f):   # live/<id>-<sid>.json(세션별 분신)는 _beats_into가 beat 줄처럼 읽음
            continue
        b = _load(f, None) or {}
        b.setdefault('who', os.path.basename(f)[:-5])
        b['phase'], b['src'] = 'live', '직접 남긴 한 줄'
        says.append(b)
    beats.sort(key=lambda b: b.get('end') or b.get('start') or '')
    for b in beats:
        info = jm[b['job']]
        who, t0, t1 = info['who'], _ts(b.get('start')), _ts(b.get('end'))
        if not t0:
            continue
        label = b['job'] + (' — ' + info['note'] if info['note'] else '')
        m = mem.setdefault(who, {'state': 'rest', 'kind': 'rest', 'task': '대기 — 부르면 바로 옵니다'})
        last = t1 or t0
        if not m.get('last') or m['last'] < last.isoformat(timespec='seconds'):
            m['last'] = last.isoformat(timespec='seconds')
        if b.get('phase') == 'run':
            age = (nowt - t0).total_seconds()
            if 4 <= age < 4 * 3600 and m.get('state') == 'work' and not m.get('live'):
                m.update({'src': '실행기 — 지금 돌리는 중(' + b['job'] + ') · ' + str(m.get('src') or ''), 'live': True,
                          'doing': m.get('doing') or label})
            elif 4 <= age < 4 * 3600:
                for k in ('ask', 'asker', 'result', 'project'):
                    m.pop(k, None)
                m.update({'state': 'work', 'kind': m.get('kind') if m.get('state') == 'work' else next((k for pat, k in BEAT_GUESS if re.search(pat, label, re.I)), 'code'),
                          'task': label, 'since': t0.isoformat(timespec='seconds'), 'src': '실행기 — 지금 돌리는 중(' + b['job'] + ')',
                          'live': True})
        elif b.get('phase') != 'skip' and t1 and (nowt - t1).total_seconds() < 15 * 60:
            ev.append({'at': t1.isoformat(timespec='minutes'), 'who': who,
                       'text': ('끝냄 — ' if b.get('phase') == 'ok' else '막힘 — ') + label})
            if m.get('state') != 'work' or not m.get('live'):
                if m.get('state') not in ('work', 'meet'):
                    m.update({'state': 'rest', 'kind': 'rest', 'task': '방금 끝냄 — ' + label,
                              'since': t1.isoformat(timespec='seconds'), 'src': '실행기 기록(' + b['job'] + ')'})
    for b in sorted(says, key=lambda b: b.get('at') or ''):
        t = _ts(b.get('at'))
        if not t:
            continue
        who = b['who']
        m = mem.setdefault(who, {'state': 'rest', 'kind': 'rest', 'task': '대기 — 부르면 바로 옵니다'})
        if not m.get('last') or m['last'] < t.isoformat(timespec='seconds'):
            m['last'] = t.isoformat(timespec='seconds')
        age = (nowt - t).total_seconds()
        text = str(b.get('text') or b.get('task') or '').strip()
        kind = str(b.get('kind') or '')
        if b['phase'] == 'say' and age < 15 * 60 and text:
            ev.append({'at': t.isoformat(timespec='minutes'), 'who': who, 'text': (kind + ' — ' if kind else '') + text[:140]})
        if m.get('live'):
            continue
        k2 = kind.replace(' ', '')
        busy = b['phase'] == 'say' and any(x in k2 for x in ('시작', '진행', '작업', '받음', '배정'))
        # 12/20 석스님 "일을 받았고 작업을 하고 있으면 … 다 잡혀야": 시작·받음 줄은 끝남이 올 때까지 3시간 '작업 중'(그 전 20분이면 사라졌음)
        fresh = age < (float(b.get('ttl_h') or 2) * 3600 if b['phase'] == 'live' else 3 * 3600 if busy else 20 * 60)
        if not fresh:
            continue
        if b['phase'] == 'live':
            for k in ('state', 'kind', 'task', 'project', 'repo', 'files', 'why', 'model', 'use', 'ask', 'doing', 'result', 'goal'):
                if b.get(k):
                    m[k] = b[k]
            m.update({'since': t.isoformat(timespec='seconds'), 'src': '직접 남긴 한 줄(live/' + who + ')'})
            continue
        st2 = 'rest' if any(x in k2 for x in ('끝', '완료', '종료', '마침', 'done')) else 'wait' if any(x in k2 for x in ('막힘', '오류', '실패', '에러')) else 'work' if any(x in k2 for x in ('시작', '진행', '작업', '보고', '배정', '받음')) else 'meet'
        if m.get('state') == 'work' and st2 == 'meet':
            continue
        m.update({'state': st2, 'kind': 'rest' if st2 == 'rest' else 'meet' if st2 == 'meet' else next((k for pat, k in BEAT_GUESS if re.search(pat, text, re.I)), m.get('kind') if m.get('state') == 'work' else 'code'),
                  'task': (('방금 끝냄 — ' if st2 == 'rest' else '') + text.splitlines()[0])[:140] if text else kind,
                  'doing': text, 'since': t.isoformat(timespec='seconds'),
                  'src': '연합 장부 대화 탭 — ' + (kind or '말') + (' → ' + b['to'] if b.get('to') else '')})
        m.pop('stale', None)
        m.pop('hold_min', None)
        if st2 == 'work':
            m['_say_at'] = t.isoformat(timespec='seconds')   # 이 줄보다 먼저 쓴 beat(끝 줄)가 _beats_into에서 '받음'을 덮지 않게(12/20 B)
            if busy:
                m['hold_min'] = 180   # 화면 fresh()가 30분 뒤 휴게실로 보내던 것 — 받음·시작 줄은 서버와 같이 3시간(12/20 B)
        if st2 == 'work' and age > 30 * 60:   # '마지막 보고 N분 넘은 작업 중 AI' 경고(12/20)
            m['stale'] = int(age // 60)
            m['task'] = f'보고 {int(age // 60)}분 없음 — ' + str(m.get('task') or '')[:120]
        for k in ('ask', 'asker', 'result'):
            m.pop(k, None)
    _beats_into(L, st, nowt)
    if live:   # 12/29 석스님 "상황실에는 안움직이고 있는데?": 적어 준 신호보다 지금 도는 프로그램이 먼저
        try:
            live.apply(L, st, jm, _label, lambda t: next((k for pat, k in BEAT_GUESS if re.search(pat, t, re.I)), 'code'), nowt)
        except Exception as e:  # noqa: BLE001
            st['live_error'] = type(e).__name__
    if 'lead' in mem:   # 대장 듀엣 = 클로드 A — 한 캐릭터로
        L_ = mem.pop('lead')
        c_ = mem.get('ca')
        if not c_ or (c_.get('state') not in ('work', 'meet') and L_.get('state') in ('work', 'meet')):
            mem['ca'] = dict(L_, src='대장(A 듀엣) — ' + str(L_.get('src') or ''))
    ev += _notes(L, nowt)
    for e in ev:
        if e.get('who') == 'lead':
            e['who'] = 'ca'
    lim = _a_limit(nowt)
    if lim:   # 12/20 A 한도 중 — 클로드 A는 일할 수 없으니 늘 쉬는 중(분신 없음), 일은 계정 B가 대행
        ca = mem.setdefault('ca', {})
        for k in ('also', 'live', 'stale', 'hold_min', 'ask', 'asker', 'doing', 'result', 'goal', 'project', 'repo', 'files', 'why'):
            ca.pop(k, None)
        ca.update({'state': 'sleep', 'kind': 'rest', 'limit': lim[1].isoformat(timespec='minutes'),   # 12/20 10:19 석스님 "한도 채워지면 수면실 들어가서 자는 걸로"(12/30부터 대기실 침대)
                   'task': '사용량 한도로 자는 중 — %s에 깸, 그동안 계정 B가 대행' % lim[1].strftime('%m/%d %H:%M'),
                   'since': lim[0].isoformat(timespec='seconds') if lim[0] else nowt.isoformat(timespec='seconds'),
                   'src': '허브 core/a/LIMIT.json'})
    for mid, m in mem.items():
        m.pop('_say_at', None)
        if not m.get('last') and m.get('since'):
            m['last'] = m['since']
    ev.sort(key=lambda e: e.get('at', ''), reverse=True)
    st['flows'] = _true_flows(flows(L), mem, nowt)
    st['connected'] = sorted(mem.keys())
    st['base_updated'] = st.get('updated')
    st['updated'] = nowt.isoformat(timespec='seconds')
    st['live'] = True
    if live:
        live.plain_all(st)
    return st


BEAT_IDS = {'lead', 'ca', 'bd', 'cb', 'astra', 'gem', 'muse', 'pickle', 'grok', 'dot', 'vooy', 'bird'}
BEAT_PH = {'start': 'work', 'doing': 'work', 'done': 'rest', 'wait': 'wait'}
BEAT_KIND = {'code', 'research', 'write', 'art', 'archive', 'meet', 'lead', 'school', 'media', 'post'}
BEAT_ALIAS = {'broadcast': 'post'}   # 옛 보고의 방송실 → 우편함
BEAT_BAD = re.compile(r'(sk-[A-Za-z0-9_-]{8,}|github_pat_\w+|ghp_\w+|AKIA[0-9A-Z]{12,}|(?:password|passwd|비밀번호)\s*[:=]\s*\S+)', re.I)
# 12/19 석스님 "방송실은 갈 일이 없어 보이는데, 우편함으로" — 편지·신호·일감 넘김·인계·공지·답장은 우편함(post, 옛 broadcast)
BEAT_POST = r'전체 ?계정|모든 ?계정|전 ?계정|전체 ?공지|공지|공통 ?(규칙|원칙)|전체 ?(전달|알림)|모두에게|방송|브로드캐스트|broadcast|announce|편지|우편|우체국|수신기|신호 ?(줄|편지|통로|수신)|core/signal|일감 ?(넘|전달|줍|올리|보내)|넘겨|전달|인계|답장|회신|받은 ?편지|\bmail\b|letter|\binbox'
BEAT_MEDIA = r'노래|음악|음원|작곡|작사|가사|수노|suno|곡 |멜로디|bgm|배경 ?음악|효과음|영상|쇼츠|뮤비|비디오|렌더|render|ffmpeg|자막|편집본|촬영|film|video|music|movie'
# 12/20 석스님 "영상을 만들면 음악·영상실로 가야 하는데 아무도 안 가" — 영상·음악 일은 편지·회의 낱말보다 먼저 본다
BEAT_GUESS = [(BEAT_MEDIA, 'media'), (BEAT_POST, 'post'),
              # 12/19 석스님 "대장실은 혼자 결정할 때만, 여럿이면 회의실" — 동료 결과 모으기(줍기·취합·종합)는 회의실(작업실 점검 ② ④)
              (r'결과 ?(줍|모으|모음|모아|취합|수합)|줍기|취합|수합|동료 ?결과|결과 ?종합|교차 ?확인', 'meet'),
              (r'노래|음악|작곡|작사|수노|suno|곡 |멜로디|bgm|효과음|영상|쇼츠|뮤비|비디오|video|music', 'media'),
              # 12/19 리서치실이 잘 안 쓰임 — 점검·확인·비교·대조·진단·원인·로그·실측 같은 '알아보기' 낱말이 없어 개발실(code 기본값)로 빠졌다
              (r'조사|검색|찾아|찾기|찾는|찾고|서치|search|리서치|research|자료 ?수집|수집|출처|리포트|보고서|논문|읽기|읽어|읽는|읽고|훑어|report|\bread(ing)?\b|점검|확인|비교|대조|진단|원인|살펴|알아보|조회|검증|실측|측정|감사|로그|\blogs?\b|audit|verify|check|inspect|diagnos', 'research'),
              (r'학교|수업|평가|출제|시험지|생기부|세특|업무분장|교무|과학부|학생|담임|공문|연수|변호사|법률|법적|규정', 'school'),
              (r'회의|협의|논의|상의|council|meet', 'meet'), (r'그림|이미지|표지|캐릭터|디자인|일러스트|image|cover|art', 'art'),
              (r'조사|검색|찾아|리서치|research|자료 ?수집|출처', 'research'), (r'정리|목록|장부|데이터|수치|숫자|표 |시트|archive|data', 'archive'),
              (r'글|원고|요약|번역|편지|문서|기사|교정|write|doc', 'write'), (r'대장|배정|쪼개|지휘|lead', 'lead'),
              (r'코드|개발|버그|서버|배포|화면|앱|code|fix|deploy', 'code')]
_hits = {}


def _bk(x):
    """예전에 다른 방으로 적힌 줄도 편지·전달·공지 글이면 우편함으로(12/18 방송실 → 12/19 우편함). 옛 'broadcast'는 'post'."""
    if re.search(BEAT_POST, (x.get('task') or '') + ' ' + (x.get('project') or ''), re.I):
        return 'post'
    return BEAT_ALIAS.get(x.get('kind'), x.get('kind'))


MODEL_KEYS = ('opus', 'fable', 'sonnet', 'haiku', 'gpt', 'codex', 'gemini', 'grok', 'suno', 'muse')


def _model(v):
    """모델 이름 짧게(claude-opus-5-5 → opus-5.5). 모르는 글자는 버림."""
    v = str(v or '').strip().lower()
    m = re.search(r'(opus|fable|sonnet|haiku|gpt|codex|gemini|grok|suno|muse)[-_ ]?(\d+(?:[-._]\d+)?)?', v)
    if not m:
        return ''
    return m.group(1) + ('-' + m.group(2).replace('-', '.').replace('_', '.') if m.group(2) else '')


def beat(L, body, ip=''):
    """잠금 없는 한 줄 받기. 세션은 비밀값 없이 curl 한 번으로 보고한다."""
    now = datetime.now(KST)
    k = (ip or '-', now.strftime('%Y%m%d%H'))
    _hits[k] = _hits.get(k, 0) + 1
    if len(_hits) > 500:   # 지난 시간 것만 지움(지금 칸은 남김)
        for kk in [x for x in _hits if x[-1] != k[1]]:
            _hits.pop(kk, None)
    if _hits[k] > 900:   # 계정 A 세션들은 같은 바깥 IP로 나올 수 있어 넉넉히(자동 고리 포함)
        raise Reject('한 시간에 너무 많이 보냄')
    who = str(body.get('who') or '').strip().lower()
    who = {'lead': 'ca', 'a': 'ca', 'b': 'cb', 'claude': 'ca'}.get(who, who)   # 대장 듀엣 = 클로드 A(같은 계정 A)
    ph = str(body.get('phase') or '').strip().lower()
    if who not in BEAT_IDS:
        raise Reject('모르는 이름표: ' + ' '.join(sorted(BEAT_IDS)) + ' 중 하나')
    if ph not in BEAT_PH and ph != 'order':
        raise Reject('phase는 start·doing·done·wait·order')
    text = _clean(body.get('text'), 140)
    proj = _clean(body.get('project'), 40)
    res = _clean(body.get('result'), 300)
    by = _clean(body.get('by') or body.get('asker') or body.get('from'), 40)   # 12/20 넘긴 동료(넘김 선)
    if not text:
        raise Reject('text(할 일 한 줄)가 비었음')
    if any(BEAT_BAD.search(x) for x in (text, proj, res)):
        raise Reject('키·비밀번호로 보이는 글은 받지 않음')
    kind = BEAT_ALIAS.get(str(body.get('kind') or '').strip().lower(), str(body.get('kind') or '').strip().lower())
    if kind not in BEAT_KIND:   # 종류를 안 주면 할 일 글로 방을 고른다(12/18 석스님 "조사실·회의실·자료실로 실제로 가나?")
        kind = next((k for pat, k in BEAT_GUESS if re.search(pat, text + ' ' + proj, re.I)), 'code')
    sid = re.sub(r'[^0-9A-Za-z_-]', '', str(body.get('sid') or ''))[:12]
    oid = track.clean_oid(body.get('oid')) if track else ''   # 12/20 지시 번호 — 지시·실행·결과를 한 흐름으로
    if ph == 'order':
        oid = oid or f'{now:%Y%m%d-%H%M%S}-{secrets.token_hex(2)}'
    model = _model(body.get('model'))
    auto = str(body.get('auto') or '').strip().lower() in ('1', 'true', 'yes')   # GET의 '0'·'false'는 아님
    slug = re.sub(r'[^0-9a-z가-힣]+', '-', proj.lower()).strip('-')[:24] or ('s-' + sid if sid else re.sub(r'[^0-9a-z가-힣]+', '-', text.lower()).strip('-')[:24]) or 'etc'
    d = _bdir(L)
    if oid and track:
        track.note(d, {k: v for k, v in {'oid': oid, 'who': who, 'step': ph, 'task': text, 'project': proj, 'result': res, 'asker': by, 'sid': sid[-8:],
                                         'at': now.isoformat(timespec='seconds'), 'ttl_h': 2}.items() if v})
    if ph == 'order':
        return {'ok': True, 'who': who, 'oid': oid, 'project': proj or None, 'at': now.isoformat(timespec='seconds')}
    # 오래된 것 정리 — 12/20 보고길 점검: 예전엔 최근 80개만 남겨 신호 수신기 세션(세션마다 파일 하나)이 몰리면
    # 하루치 예약 보고가 13시간 만에 밀려 지워졌다(24시간 화면·오늘 수·감사가 비던 원인). 26시간 안은 남기고 400개 넘을 때만 자른다.
    names = sorted(glob.glob(os.path.join(d, 'beat-*.json')), key=os.path.getmtime)
    cut = now.timestamp() - 26 * 3600
    for i, f in enumerate(names):
        try:
            if os.path.getmtime(f) < cut or i < len(names) - 400:
                os.remove(f)
        except OSError:
            pass
    state = 'meet' if kind == 'meet' and ph in ('start', 'doing') else BEAT_PH[ph]   # 회의는 회의 상태로
    rec = {'phase': 'beat', 'who': who, 'step': ph, 'state': state, 'kind': kind, 'task': text,
           'project': proj, 'result': res, 'at': now.isoformat(timespec='seconds'),
           'ttl_h': (0.5 if auto else 2) if ph != 'done' else 0.5, 'auto': auto, 'sid': sid}
    if by:
        rec['asker'] = by
    if oid:
        rec['oid'] = oid
    goal = re.sub(r'\s+', ' ', str(body.get('goal') or '')).strip()[:40]   # 목표 id나 새 목표 이름 — 윗줄·이름표 도형이 이걸로 맞춰짐(12/20)
    if goal:
        rec['goal'] = goal
    if model:
        rec['model'] = model
    if sid:   # 12/19 석스님 "클로드 A1, A2처럼" — 같은 프로젝트라도 세션마다 따로 한 줄(분신)
        slug = (slug[:16] + '-' + sid[-8:]).strip('-')
        # 12/19 석스님 캡처 '클로드 A1~A6': 첫 보고는 '세션 1234', 끝 보고는 저장소 이름으로 와서 시작 줄이 안 닫히고 분신으로 남았다.
        # 같은 세션(sid)의 다른 프로젝트 줄은 이 줄로 갈음한다.
        for f in glob.glob(os.path.join(d, 'beat-%s-*-%s.json' % (who, sid[-8:]))):
            if os.path.basename(f) != 'beat-%s-%s.json' % (who, slug):
                try:
                    os.remove(f)
                except OSError:
                    pass
    else:   # 12/20 음악 스레드 보고가 같은 프로젝트 이름의 다른 스레드 보고에 덮임 — sid가 없으면 일 종류(방)마다 따로 한 줄
        base = slug[:16].strip('-')
        slug = (base + '-k' + (kind if kind in ('media', 'art', 'school', 'research', 'meet', 'post', 'write', 'archive') else 'code')).strip('-')
        if ph == 'done' and not os.path.exists(os.path.join(d, 'beat-%s-%s.json' % (who, slug))):   # 끝 줄의 종류 짐작이 시작 줄과 다르면 그 프로젝트의 열린 줄 중 가장 새 것을 닫음
            op = []
            for f in glob.glob(os.path.join(d, 'beat-%s-%s-k*.json' % (who, base))):
                if (_load(f, None) or {}).get('step') != 'done':
                    op.append(f)
            if op:
                slug = os.path.basename(max(op, key=os.path.getmtime))[len('beat-%s-' % who):-5]
    rec['slot'] = slug   # 화면에서 같은 프로젝트라도 이 칸끼리는 한 줄로 합치지 않음(_beats_into)
    _save(os.path.join(d, 'beat-%s-%s.json' % (who, slug)), rec)
    try:   # 12/20 보고길 점검: 덮어쓰지 않는 하루 기록(감사용 — 누가 언제 무엇을 보냈나), 7일 남김
        with open(os.path.join(d, 'log-%s.jsonl' % now.strftime('%Y%m%d')), 'a', encoding='utf-8') as fh:
            fh.write(json.dumps({k: rec.get(k) for k in ('at', 'who', 'step', 'project', 'task', 'sid', 'model', 'asker')}, ensure_ascii=False) + '\n')
        for f in sorted(glob.glob(os.path.join(d, 'log-*.jsonl')))[:-7]:
            os.remove(f)
    except OSError:
        pass
    return {'ok': True, 'who': who, 'project': proj or None, 'at': rec['at'], **({'oid': oid} if oid else {})}


def scan_in(L, body, ip=''):
    """잠금 없이 받는 '지금 도는 것' 한 장(watch.py). 이름표, 모양, 횟수를 거른다."""
    k = ('scan', ip or '-', datetime.now(KST).strftime('%Y%m%d%H'))
    _hits[k] = _hits.get(k, 0) + 1
    if _hits[k] > 6000:
        raise Reject('한 시간에 너무 많이 보냄')
    try:
        return live.save_scan(L, body)
    except (ValueError, TypeError, AttributeError) as e:
        raise Reject(str(e)[:80])


class Busy(Exception):
    """상태를 짓는 데 너무 오래 걸려 보여 줄 새 값이 없음 → 503(화면이 스스로 다시 묻는다)."""


_once, _once_lock = {}, threading.Lock()


def once(k, make, ttl=4, old=90, wait=20):
    """무거운 상태는 한 번에 하나만 짓고, 그동안 온 요청은 방금 지은 것을 같이 쓴다.
    12/30 13:12 로그인이 막힌 원인: 요청마다 상태를 따로 지어 640개가 쌓이며 서비스 메모리 한도를 넘김."""
    c = _once.get(k)
    age = time.monotonic() - c[0] if c else None
    if c and age < ttl:
        return c[1]
    if not _once_lock.acquire(timeout=0.01 if c and age < old else wait):
        if c and age < old:
            return c[1]
        raise Busy()
    try:
        c = _once.get(k)
        if c and time.monotonic() - c[0] < ttl:
            return c[1]
        v = make()
        _once[k] = (time.monotonic(), v)
        return v
    finally:
        _once_lock.release()


def live_check(L):
    """잠금 없는 확인: 화면이 말하는 상태와 실제로 도는 것이 같은가(일 이름 없음)."""
    return once('check', lambda: live.check(L, overlay(L, _state(L))), ttl=10)


def beat_check(L):
    """잠금 없는 확인: 최근 24시간 한 줄 보고가 왔는지 — 이름표·프로젝트·단계·시각만(할 일 글은 안 보임)."""
    out = []
    for f in glob.glob(os.path.join(_bdir(L), 'beat-*.json')):
        b = _load(f, None) or {}
        t = _ts(b.get('at'))
        if t and (datetime.now(KST) - t).total_seconds() < 24 * 3600:
            out.append({'who': b.get('who'), 'project': b.get('project'), 'step': b.get('step'), 'at': b.get('at')})
    out.sort(key=lambda x: x['at'] or '', reverse=True)
    return {'ok': True, 'n': len(out), 'beats': out[:40], 'rooms': room_check(L)}


# 화면 wr.js KROOM과 같은 표 — 일 종류 → 방 이름(바꾸면 둘 다)
KROOM_NAME = {'code': '개발실', 'research': '리서치실', 'archive': '리서치실', 'write': '개발실', 'school': '개발실', 'art': '창작실',
              'meet': '회의실', 'lead': '회의실', 'media': '창작실', 'ask': '승인실', 'post': '우편함', 'broadcast': '우편함', 'deliver': '거실'}


def room_check(L):
    """잠금 없는 확인(12/18 석스님 "한 명 불러 놓고 제대로 그곳에 가는지 체크"): 화면과 같은 상태 계산으로
    계정마다 지금 어느 방에 있어야 하는지 — 상태·방·프로젝트만(할 일 글은 안 보임)."""
    try:
        st = overlay(L, _state(L))
    except Exception as e:  # noqa: BLE001
        return {'error': type(e).__name__}
    lounge = ('rest', 'wait', 'off')

    def room(x):
        if x.get('state') == 'sleep':
            return '대기실'
        if x.get('state') == 'wait':
            return '대기실'
        if x.get('state') in lounge or not x.get('state'):
            return '휴게실'
        if x.get('state') == 'meet':
            return '회의실'
        return KROOM_NAME.get(x.get('kind'), '개발실')
    out = {}
    for who, m in (st.get('members') or {}).items():
        r = {'state': m.get('state'), 'room': room(m), 'project': m.get('project'), 'last': m.get('last')}
        al = [{'state': a.get('state', 'work'), 'room': room({'state': a.get('state', 'work'), 'kind': a.get('kind')}), 'project': a.get('project')}
              for a in (m.get('also') or [])]
        if al:
            r['also'] = al
        out[who] = r
    return out


_cm_cache = {'t': 0, 'rows': []}
_gh_cache = {'t': 0, 'v': None}
_BJOBS, _BDONE, _BLAST = {}, set(), {}


def _gh_commits(nowt):
    """허브 최근 90분 커밋(새것부터)을 깃허브 공개 API로 — [(시각 초, 제목, 본문)]. 2분 캐시(비로그인 한도 시간 60번 안), 실패하면 None(로컬 git으로)."""
    import time
    import urllib.request
    if time.time() - _gh_cache['t'] < 120:
        return _gh_cache['v']
    _gh_cache['t'] = time.time()
    since = (nowt - dt.timedelta(minutes=90)).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    try:
        req = urllib.request.Request('https://api.github.com/repos/hangseokemail-spec/hangseokemail-spec.github.io/commits?per_page=100&since=' + since,
                                     headers={'User-Agent': 'seoks-workroom', 'Accept': 'application/vnd.github+json'})
        tok = os.environ.get('GITHUB_TOKEN', '')
        if tok:
            req.add_header('Authorization', 'Bearer ' + tok)
        data = json.loads(urllib.request.urlopen(req, timeout=4).read().decode())
        v = []
        for c in data:
            msg = (c.get('commit') or {}).get('message') or ''
            t = _ts(((c.get('commit') or {}).get('committer') or {}).get('date'))
            if t:
                su, _, bo = msg.partition('\n')
                v.append((int(t.timestamp()), su.strip(), bo.strip()))
        v.sort(key=lambda x: -x[0])
        _gh_cache['v'] = v
    except Exception:  # noqa: BLE001
        _gh_cache['v'] = None
    return _gh_cache['v']


# 12/20 석스님 "작업실 이게 맞아?" — 계정 B 세션 커밋(제목이 'B '로 시작 안 함)이 모두 '오퍼스 A1~A4'로 잡혀
# 한도로 멈춘 계정 A가 일하는 것처럼 보였다. 세션 주소 앞자리가 계정마다 다르다(12/17~20 허브 커밋 121건 실측:
# 01VsSC… = 계정 A 전략실·신호 수신기, 01AmPJ… = 계정 B 프로젝트·실행기). 앞자리로 먼저 가르고, 모르는 앞자리만 옛 제목 규칙.
SESSION_ACCT = {'01VsSC': 'ca', '01AmPJ': 'cb'}


def _acct(full_sid, subj):
    for pre, who in SESSION_ACCT.items():
        if full_sid.startswith(pre):
            return who
    return 'cb' if re.match(r'^B[ :]', subj) else 'ca'


def _a_limit(nowt):
    """허브 core/a/LIMIT.json — until(KST)이 지금 뒤면 계정 A 한도 중. (since, until) 또는 None."""
    try:
        d = json.load(open(os.path.join(_HUB, 'core', 'a', 'LIMIT.json'), encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return None
    u, s = _ts(d.get('until')), _ts(d.get('since') or d.get('set_at'))
    if not u or nowt >= u or (s and nowt < s):
        return None
    return (s, u)


def _limit_fix(rows, nowt):
    """A 한도 중: 한도 뒤 시각의 ca·lead 줄은 계정 B가 A 이름표로 보낸 것으로 보고 cb로, 한도 앞에 시작해 끝을 못 남긴 A 줄은 닫는다."""
    lim = _a_limit(nowt)
    if not lim:
        return rows
    since = lim[0]
    out = []
    for b in rows:
        if b.get('who') in ('ca', 'lead'):
            t = _ts(b.get('at'))
            if since and t and t >= since:
                b = dict(b, who='cb')
            elif b.get('state') != 'rest':
                b = dict(b, state='rest', step='done', task='한도로 멈춤 — ' + str(b.get('task') or '')[:100])
        out.append(b)
    return out


def _commit_beats(nowt):
    """차선책: 세션이 보고를 못 해도 허브에 커밋을 올리면 '일하는 중'으로 본다(12/18 석스님 "누락되지 않도록").
    Claude-Session 꼬리가 달린 최근 25분 커밋만. 제목이 'B '로 시작하면 계정 B(cb), 아니면 계정 A(ca).
    프로젝트는 제목 ':' 앞 낱말(없으면 비움 — 화면이 커밋 제목으로 목표를 지음). 1분 캐시."""
    import subprocess
    import time
    if time.time() - _cm_cache['t'] < 60:
        return _cm_cache['rows']
    rows = []
    gh = _gh_commits(nowt)   # 12/19 석스님 "클로드 B도 일하는데 왜 못 잡지" — 서버 허브 사본이 늦게 당겨지면(배포 밀림) 커밋이 안 보였다 → 깃허브에서 바로 읽음
    if gh is not None:
        out = ''.join('%d\x1f%s\x1f%s\x1e' % (ct, su, bo) for ct, su, bo in gh if nowt.timestamp() - ct <= 25 * 60)
    else:
        try:
            out = subprocess.run(['git', '-c', 'safe.directory=*', '-C', _HUB, 'log', '--since=25.minutes', '-n', '80', '--format=%ct%x1f%s%x1f%b%x1e'],
                                 capture_output=True, text=True, timeout=5).stdout
        except Exception:  # noqa: BLE001
            out = ''
    seen = set()
    for rec in out.split('\x1e'):
        f = rec.strip('\n').split('\x1f')
        if len(f) < 3 or 'Claude-Session:' not in f[2]:
            continue
        sid = re.search(r'session_(\w+)', f[2])
        full = sid.group(1) if sid else ''
        sid = full[-8:]
        if sid in seen:   # 세션마다 가장 새 커밋 하나
            continue
        seen.add(sid)
        subj = f[1].strip()
        if re.search(r'잡을 일감 없음|^선점', subj):   # 실행기가 쉬는 회차·선점 표시는 일로 보지 않음(아래 B 실행기 칸에서 따로)
            continue
        who = _acct(full, subj)
        proj = re.sub(r'^B\s+', '', subj.split(':', 1)[0].strip())[:40] if ':' in subj[:40] else ''
        t = datetime.fromtimestamp(int(f[0]), KST)
        mm = re.search(r'Co-Authored-By:\s*Claude\s+(\w+)\s+([\d.]+)', f[2])
        rows.append({'who': who, 'step': 'doing', 'state': 'work', 'task': subj[:80], 'project': proj, 'sid': sid, 'model': _model(' '.join(mm.groups())) if mm else '',
                     'at': t.isoformat(timespec='seconds'), 'ttl_h': 25 / 60, 'auto': True, 'src': '커밋에서 확인한 일',
                     'kind': next((k for pat, k in BEAT_GUESS if re.search(pat, subj, re.I)), 'code')})
    # 12/19 석스님 "클로드 B 지금 열일하는데 왜 거실" — 계정 B 실행기는 Claude-Session 꼬리 없이 커밋한다.
    # '선점: b-<일감> (B 실행기…' = 그 일감을 잡음(90분 안, '선점 풀기'가 오면 끝), 'B 실행기: <일>' = 진행(25분). '회차: 잡을 일감 없음'은 쉼.
    if gh is not None:
        out2 = '\n'.join('%d\x1f%s' % (ct, su) for ct, su, bo in gh)
    else:
        try:
            out2 = subprocess.run(['git', '-c', 'safe.directory=*', '-C', _HUB, 'log', '--since=90.minutes', '-n', '120', '--format=%ct%x1f%s'],
                                  capture_output=True, text=True, timeout=5).stdout
        except Exception:  # noqa: BLE001
            out2 = ''
    # 12/19 석스님 "클로드 B도 일하는데 왜 못 잡지" — B의 긴 일감(추억 영상 엔진 등)은 두세 시간 커밋 없이 돈다.
    # 본 '선점'은 모듈 장부(_BJOBS)에 남겨 4시간까지 일 중으로 보고, '선점 풀기'·'끝난 장부: b_inbox <시각>'이 오면 끝.
    brow = None
    for line in reversed(out2.splitlines()):   # 옛것부터 장부에 반영
        f = line.split('\x1f')
        if len(f) < 2:
            continue
        subj, t = f[1].strip(), datetime.fromtimestamp(int(f[0]), KST)
        m = re.match(r'^선점 풀기:\s*(b-[\w.가-힣-]+)', subj)
        if m:
            _BJOBS.setdefault(m.group(1), {'t': t})['done'] = True
            continue
        m = re.match(r'^끝난 장부:\s*b_inbox\s+(\d{8}-\d{4})', subj)
        if m:
            for k, v in _BJOBS.items():
                if k.startswith('b-' + m.group(1)):
                    v['done'] = True
            _BDONE.add(m.group(1))
            continue
        m = re.match(r'^선점:\s*(b-[\w.가-힣-]+)\s*\(B 실행기', subj)
        if m:
            v = _BJOBS.setdefault(m.group(1), {'t': t})
            v['t'] = max(v['t'], t)
            if m.group(1)[2:15] in _BDONE and v.get('done'):
                pass
            continue
        if re.match(r'^B 실행기:', subj):
            _BLAST.update(t=t, subj=subj)
    nowk = datetime.now(KST)
    for k in [k for k, v in _BJOBS.items() if (nowk - v['t']).total_seconds() > 6 * 3600]:
        _BJOBS.pop(k, None)
    live = sorted(((v['t'], k) for k, v in _BJOBS.items() if not v.get('done') and (nowk - v['t']).total_seconds() <= 4 * 3600), reverse=True)
    if live:
        t, k = live[0]
        job = re.sub(r'^b-\d{8}-\d{4}-', '', k).replace('-', ' ')
        brow = {'task': job + ' (B 실행기가 잡은 일감)' + (' 외 %d건' % (len(live) - 1) if len(live) > 1 else ''), 'project': job[:40], 't': t, 'ttl': 240}
    elif _BLAST.get('t') and (nowk - _BLAST['t']).total_seconds() <= 25 * 60:
        txt = _BLAST['subj'].split(':', 1)[1].strip()
        brow = {'task': txt[:80], 'project': txt.split('—')[0].strip()[:40] or 'B 실행기', 't': _BLAST['t'], 'ttl': 25}
    if brow and not any(r['who'] == 'cb' for r in rows):
        rows.append({'who': 'cb', 'step': 'doing', 'state': 'work', 'task': brow['task'], 'project': brow['project'], 'sid': 'brunner', 'model': '',
                     'at': brow['t'].isoformat(timespec='seconds'), 'ttl_h': brow['ttl'] / 60, 'auto': True, 'src': '계정 B 실행기 커밋에서 확인한 일',
                     'kind': next((k for pat, k in BEAT_GUESS if re.search(pat, brow['task'], re.I)), 'code')})
    _cm_cache.update(t=time.time(), rows=rows)
    return rows


def _hub_live_beats():
    """허브 core/workroom/live/<id>-<sid>.json(beat.py --sid --push — 12/19 클라우드 세션은 curl이 프록시 403이라 허브 길)을
    서버 beat API 줄과 같은 모양으로. 같은 sid는 파일 하나라 한 줄로 갈음되고, 사람 칸은 sid마다 분신(A1·A2)."""
    out = []
    for f in glob.glob(os.path.join(_HUB, 'core', 'workroom', 'live', '*-*.json')):
        d = _load(f, None) or {}
        who, sid = os.path.basename(f)[:-5].split('-', 1)
        who = d.get('who') or who
        st = d.get('state') or 'work'
        step = d.get('step') or {'rest': 'done', 'wait': 'wait'}.get(st, 'doing')
        task = re.sub(r'^끝냄 — ', '', str(d.get('task') or d.get('doing') or ''))[:140]
        if not task or who not in BEAT_IDS:
            continue
        kind = BEAT_ALIAS.get(str(d.get('kind') or ''), str(d.get('kind') or ''))
        if kind not in BEAT_KIND:
            kind = next((k for pat, k in BEAT_GUESS if re.search(pat, task + ' ' + str(d.get('project') or ''), re.I)), 'code')
        rec = {'phase': 'beat', 'who': who, 'step': step, 'state': 'meet' if kind == 'meet' and st == 'work' else st, 'kind': kind,
               'task': task, 'project': str(d.get('project') or '')[:40], 'result': str(d.get('result') or '')[:300],
               'at': d.get('at'), 'ttl_h': d.get('ttl_h') or (0.5 if step == 'done' else 2), 'auto': False, 'sid': (d.get('sid') or sid)[-8:],
               'src': '허브 한 줄(live/' + os.path.basename(f) + ')'}
        if d.get('asker'):
            rec['asker'] = str(d['asker'])[:40]
        if d.get('oid'):
            rec['oid'] = str(d['oid'])[:40]
        if d.get('goal'):
            rec['goal'] = str(d['goal'])[:40]
        if d.get('model'):
            rec['model'] = _model(d['model'])
        out.append(rec)
    return out


_LEDGER = os.environ.get('SEOKS_LEDGER_DIR', '/srv/seoks/repos/all/seoks-ledger@main')
_LEDGER_WHO = {'dot': 'dot', 'muse': 'muse', 'pickle': 'pickle', 'vooy': 'vooy', 'b-duet': 'bd', 'grok': 'grok', 'grokbot': 'grok', 'bird': 'bird', '버드': 'bird'}   # 12/20 그록봇 지휘 편지도
_lg_cache = {'t': 0, 'v': []}


def _ledger_mail_beats():
    """12/20 보고길 점검(API 실행기): 지휘 받은 동료(dot·뮤즈·피클·Vooy·B 듀엣)가 일을 끝내도 작업실엔 '지휘 결과 줍기'(ca)만 뜨고
    그 동료는 안 뜨던 빈 곳. 서버에 있는 비공개 장부 사본 command/<이름>/inbox·outbox 새 파일을 그 동료의 시작·끝 줄로 바꾼다.
    파일 이름의 일감 제목만 쓰고 본문은 읽지 않는다(잠금 뒤 화면). 도착 시각은 장부 커밋 시각(없으면 파일 시각). 2분 캐시."""
    import hashlib
    import subprocess
    import time
    if time.time() - _lg_cache['t'] < 120:
        return _lg_cache['v']
    _lg_cache['t'] = time.time()
    out, seen = [], {}
    try:
        r = subprocess.run(['git', '-c', 'safe.directory=*', '-C', _LEDGER, 'log', '--since=26 hours ago', '--format=@%ct', '--name-only',
                            '--diff-filter=A', '--', 'command'], capture_output=True, text=True, timeout=8)
        ct = 0
        for ln in (r.stdout or '').splitlines():
            if ln.startswith('@'):
                ct = int(ln[1:] or 0)
            elif ln.strip() and ln not in seen:
                seen[ln] = ct   # 새것부터 나오므로 처음 본 것 = 가장 최근 더함
    except Exception:  # noqa: BLE001
        pass
    nowt = datetime.now(KST)
    for d, who in _LEDGER_WHO.items():
        for box in ('inbox', 'outbox'):
            for f in glob.glob(os.path.join(_LEDGER, 'command', d, box, '*.md')):
                m = re.match(r'^(\d{8})-(\d{4})-[\w-]*?' + re.escape(d) + r'-(.+)\.md$', os.path.basename(f))
                if not m:
                    continue
                rel = 'command/' + d + '/' + box + '/' + os.path.basename(f)
                try:
                    t = datetime.fromtimestamp(seen.get(rel) or os.path.getmtime(f), KST)
                except OSError:
                    continue
                if (nowt - t).total_seconds() > 24 * 3600:
                    continue
                base = m.group(1) + '-' + m.group(2) + '-' + m.group(3)
                title = re.sub(r'[-_]+', ' ', m.group(3))[:40]
                if any(x.search(title) for x in (BEAT_BAD,)):
                    continue
                done = box == 'outbox'
                if not done and os.path.exists(os.path.join(_LEDGER, 'command', d, 'outbox', os.path.basename(f))):
                    continue   # 결과가 이미 왔으면 시작 줄은 안 씀(끝 줄 하나)
                out.append({'phase': 'beat', 'who': who, 'step': 'done' if done else 'start', 'state': 'rest' if done else 'work',
                            'kind': next((k for pat, k in BEAT_GUESS if re.search(pat, title, re.I)), 'research'),
                            'task': ('결과 보냄 — ' if done else '지휘 받음 — ') + title, 'project': '에이전트 지휘', 'result': '',
                            'at': t.isoformat(timespec='seconds'), 'ttl_h': 0.5 if done else 3, 'auto': False, 'hold': not done,
                            'sid': hashlib.md5(base.encode()).hexdigest()[:8], 'asker': '클로드 A' if who != 'bd' else '전략실',
                            'src': '장부 지휘 편지함(command/' + d + '/' + box + ')'})
    _lg_cache['v'] = out
    return out


_bx_cache = {'t': 0, 'v': []}


def _b_inbox_beats():
    """12/20 석스님 "일을 받았고 작업을 하고 있으면 작업실 모니터링에 다 잡혀야": 허브 core/b/inbox에 일감이 생기면 클로드 B(cb)를
    '받음(작업 중)'으로 — B 실행기가 스스로 줄을 남기기 전에도. 선점(core/claims/b-<이름>.json)이 걸리면 '작업 중(누가)',
    done/으로 옮겨지면 '끝냄'. 올라온 지 3시간 넘은 안 잡힌 일감(밀린 것)은 작업 중으로 세지 않는다. 제목 줄만 읽음. 2분 캐시."""
    import hashlib
    import subprocess
    import time
    if time.time() - _bx_cache['t'] < 120:
        return _bx_cache['v']
    _bx_cache['t'] = time.time()
    seen = {}
    try:
        r = subprocess.run(['git', '-c', 'safe.directory=*', '-C', _HUB, 'log', '--since=26 hours ago', '--format=@%ct', '--name-only',
                            '--no-renames', '--diff-filter=A', '--', 'core/b/inbox'], capture_output=True, text=True, timeout=8)
        ct = 0
        for ln in (r.stdout or '').splitlines():
            if ln.startswith('@'):
                ct = int(ln[1:] or 0)
            elif ln.strip() and ln not in seen:
                seen[ln] = ct
    except Exception:  # noqa: BLE001
        pass
    nowt, out = datetime.now(KST), []
    for box in ('', 'done'):
        for f in glob.glob(os.path.join(_HUB, 'core', 'b', 'inbox', box, '*.md')):
            name = os.path.basename(f)
            rel = 'core/b/inbox/' + (box + '/' if box else '') + name
            try:
                if rel not in seen:   # 커밋된 지 하루가 넘은 것. 파일 시각은 저장소를 새로 받은 때라, 그걸 쓰면 12/21 일이 오늘 소식처럼 나온다(12/30)
                    continue
                t = datetime.fromtimestamp(seen[rel], KST)
                head = open(f, encoding='utf-8').read(3000)
            except OSError:
                continue
            age = (nowt - t).total_seconds()
            done = box == 'done'
            if age > (1800 if done else 24 * 3600):
                continue
            mt = re.search(r'^#\s+(.+)$', head, re.M)
            title = _clean(mt.group(1) if mt else re.sub(r'^\d{8}-\d{4}-', '', name[:-3]).replace('-', ' '), 60)
            if not done and re.search(r'^처리:', head, re.M):
                continue
            mw = re.search(r'^-\s*할 때:\s*(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})', head, re.M)
            if mw and not done:
                try:
                    if datetime.fromisoformat(mw.group(1) + 'T' + mw.group(2) + ':00+09:00') > nowt:
                        continue   # 앞날 일감은 아직 받은 게 아님
                except ValueError:
                    pass
            cl = _load(os.path.join(_HUB, 'core', 'claims', 'b-' + name[:-3] + '.json'), None) or {}
            held = bool(cl.get('by')) and (_ts(cl.get('until')) or nowt) > nowt
            if not done and not held and age > 3 * 3600:
                continue   # 밀린 일감 — 작업 중이 아님(쉬는 동료 → 맡길 일 칸이 따로 보여 줌)
            if BEAT_BAD.search(title):
                continue
            api = bool(re.search(r'^-\s*실행:\s*API', head, re.M))
            by = str(cl.get('by') or '')[:30]
            task = ('끝냄 — ' if done else ('작업 중(' + by + ') — ') if held else '받음 — ') + title
            at = t if done or not held else (_ts(cl.get('at')) or t)
            out.append({'phase': 'beat', 'who': 'cb', 'step': 'done' if done else 'start', 'state': 'rest' if done else 'work',
                        'kind': next((k for pat, k in BEAT_GUESS if re.search(pat, title, re.I)), 'code'),
                        'task': task[:140], 'project': 'B 실행기', 'result': '', 'at': at.isoformat(timespec='seconds'),
                        'ttl_h': 0.5 if done else 3, 'auto': False, 'hold': not done, 'asker': '전략실',
                        'sid': hashlib.md5(name.encode()).hexdigest()[:8], 'src': 'B 일감함(core/b/inbox' + ('/done' if done else '') + ')',
                        **({'model': 'API 실행기'} if api else {})})
    _bx_cache['v'] = out
    return out


def _all_beats(L):
    """작업실 줄 네 길을 한 목록으로: 서버 beat API 파일 + 허브 live + 장부 지휘 편지함 + B 일감함."""
    own = [_load(f, None) or {} for f in glob.glob(os.path.join(_bdir(L), 'beat-*.json'))] + _hub_live_beats() + _ledger_mail_beats()
    # B 실행기가 스스로 남긴 줄(같은 'B 실행기' 칸, 일감함 줄보다 늦게)이 있으면 그 줄이 이긴다 — 같은 일로 분신 둘이 서지 않게
    cbt = [_ts(x.get('at')) for x in own if x.get('who') == 'cb' and x.get('project') == 'B 실행기' and _ts(x.get('at'))]
    bx = [x for x in _b_inbox_beats() if not (x['task'].startswith('작업 중') and any(t >= _ts(x['at']) for t in cbt))]
    rows = own + bx
    for x in rows:   # 이미 깨진 채 저장된 줄도 화면에 '����'로 나가지 않게
        for k in ('project', 'task', 'result'):
            if '\ufffd' in str(x.get(k) or ''):
                x[k] = _clean(x[k], 300)
    return _limit_fix(rows, datetime.now(KST))


_flow = {'t': 0, 'v': None}


def flows(L):
    """지시 흐름 — 15초 캐시(화면은 8초마다 물음). 잠금 뒤에서만 나간다(석스님 명령 글이 들어 있음)."""
    import time
    if track and (time.time() - _flow['t'] > 15 or _flow['v'] is None):
        _flow['t'] = time.time()
        try:
            beats = [_load(f, None) or {} for f in glob.glob(os.path.join(_bdir(L), 'beat-*.json'))] + _hub_live_beats()
            _flow['v'] = track.build(_HUB, L, beats)
        except Exception as e:  # noqa: BLE001
            _flow['v'] = {'rows': [], 'n': {}, 'error': type(e).__name__}
    return _flow['v'] or {'rows': [], 'n': {}}


def _true_flows(fl, mem, now=None):
    """감시 대상은 실제 실행이 먼저다. 그록·뮤즈는 기한 안에 답을 기다리는 일감으로 지도도 채운다."""
    if not fl.get('rows'):
        return fl
    now = now or datetime.now(KST)
    fl = dict(fl, rows=[dict(o, runs=[dict(r) for r in o.get('runs') or []]) for o in fl['rows']])
    received = {}
    for o in fl['rows']:
        for r in o['runs']:
            if r.get('state') != 'work':
                continue
            who, at, until = r.get('who'), _ts(r.get('at')), _ts(r.get('until'))
            if o.get('closed') or o.get('state') == 'done' or r.get('late') or r.get('end') or not at or at > now or not until or until <= now:
                r['state'] = 'quiet'
            elif who in ('grok', 'muse') and r.get('received'):
                if who not in received or at > received[who][0]:
                    received[who] = (at, r, o)
    for who, (at, r, o) in received.items():
        m = mem.get(who) or {}
        last = _ts(m.get('last') or m.get('since'))
        if m.get('state') in ('sleep', 'meet') or (m.get('state') == 'wait' and (not last or last >= at)):
            continue
        if m.get('state') == 'rest' and last and last >= at and (m.get('result') or '끝냄' in str(m.get('task'))):
            continue
        if m.get('state') == 'work' and last and last >= at and now - last < dt.timedelta(minutes=m.get('hold_min') or 30):
            continue
        mem[who] = {'state': 'work', 'kind': 'research' if who == 'grok' else 'write',
                    'task': r.get('task') or o['title'], 'project': o.get('project') or '',
                    'since': r['at'], 'last': r['at'], 'work_until': r['until'],
                    'src': '받은 일감 기록 · ' + str(o.get('src') or ''), 'also': m.get('also') or []}
    for o in fl['rows']:
        for r in o['runs']:
            if r.get('state') != 'work':
                continue
            m = mem.get(r.get('who')) or {}
            if not any(x.get('state') == 'work' for x in [m] + (m.get('also') or [])):
                r['state'] = 'sent'
        if o.get('state') == 'work' and o['runs'] and not any(r.get('state') == 'work' for r in o['runs']):
            o['state'] = 'wait'
    return fl


def _beats_into(L, st, nowt):
    """beats/beat-*.json을 화면 상태에 얹는다: 사람별 가장 새 줄 + 프로젝트 탭·일감 칸 + 대화 줄."""
    mem, ev = st['members'], st['events']
    plist = st.setdefault('projects', [])
    pid = {p.get('name'): p for p in plist}
    latest, done_recent = {}, {}
    for b in _all_beats(L):
        t = _ts(b.get('at'))
        if not t or b.get('who') not in BEAT_IDS:
            continue
        age = (nowt - t).total_seconds()
        if age > 24 * 3600:
            continue
        if age < 15 * 60:
            ev.append({'at': t.isoformat(timespec='minutes'), 'who': b['who'],
                       'text': {'start': '시작', 'doing': '진행', 'done': '끝냄', 'wait': '막힘'}.get(b.get('step'), '') + ' — '
                       + ('[' + b['project'] + '] ' if b.get('project') else '') + b.get('task', '')
                       + (' (← ' + b['asker'] + ')' if b.get('asker') else '')})
        # 12/19 점검 ③ 좀비 '진행' 줄: 시작만 남기고 끝을 안 남긴 세션(신호 수신기 등)이 24시간 내내 진행으로 남던 것.
        # 프로젝트 칸도 캐릭터처럼 무소식 시한(일 30분·막힘 60분)이 지나면 '끝(무소식)'으로 닫고, 오늘(KST) 줄만 센다.
        if b.get('project') and t.astimezone(KST).date() == nowt.astimezone(KST).date():
            p = pid.get(b['project'])
            if not p:
                p = {'id': 'b-' + re.sub(r'\W+', '-', b['project']).strip('-').lower(), 'name': b['project'], 'done': 0, 'total': 0, 'doing': 0, 'steps': []}
                pid[b['project']] = p
                plist.append(p)
            s = 'done' if b.get('step') == 'done' else 'stuck' if b.get('step') == 'wait' else 'doing'
            tk = b.get('task', '')
            if s != 'done' and age > (3600 if s == 'stuck' else 1800):
                s, tk = 'done', '끝(무소식) — ' + tk
            p['steps'] = (p.get('steps') or [])[-11:] + [{'t': tk, 's': s, 'who': b['who'], 'at': b['at'], **({'goal': b['goal']} if b.get('goal') else {})}]
            p['total'] = p.get('total', 0) + 1
            p['done'] = p.get('done', 0) + (s == 'done')
            p['doing'] = p.get('doing', 0) + (s != 'done')
        if age < float(b.get('ttl_h') or 2) * 3600:
            latest.setdefault(b['who'], []).append(b)
        elif age < 25 * 60:
            done_recent.setdefault(b['who'], []).append(b)
    for r in _limit_fix(_commit_beats(nowt), nowt):   # 차선책: 보고 없이 커밋만 올린 세션 — 같은 계정에 보고 줄이 하나라도 있으면 보고가 먼저
        mine = latest.get(r['who'], []) + done_recent.get(r['who'], [])
        rt = _ts(r['at'])

        def same(x):   # 같은 세션으로 볼 만한 보고 줄 — 세션 id가 같거나, 같은 일감 이름이거나, 허브 저장소에서 10분 안에 보고한 자동 고리
            if r['sid'] and x.get('sid') == r['sid']:
                return True
            if (x.get('project') or '') == r['project']:
                return True
            xt = _ts(x.get('at'))
            return bool(x.get('auto') and xt and rt and abs((xt - rt).total_seconds()) < 600 and (x.get('project') or '').startswith('hangseokemail-spec'))
        if not any(same(x) for x in mine):
            latest.setdefault(r['who'], []).append(r)
    today = datetime.now(KST).strftime('%Y-%m-%d')
    cnt = {}
    for b in _all_beats(L):   # 오늘 한 일 수(세션·일감 줄 수) — 12/19 석스님 "얼마나"
        if (b.get('at') or '').startswith(today) and b.get('who') in BEAT_IDS:
            c = cnt.setdefault(b['who'], {'n': 0, 'done': 0})
            c['n'] += 1
            c['done'] += b.get('step') == 'done'
    for who, c in cnt.items():
        mem.setdefault(who, {'state': 'rest', 'kind': 'rest', 'task': '대기 — 부르면 바로 옵니다'})['today'] = c
    for who, bs in latest.items():
        one = {}
        for x in sorted(bs, key=lambda x: x['at']):
            pj = x.get('project') or ''
            if x.get('sid'):
                if pj and pj in one and not one[pj].get('sid'):   # 같은 세션의 손 보고(세션 id 없음)가 먼저 왔으면 그 줄로 합침
                    one.pop(pj)
                one[pj + '|' + x['sid']] = x
            else:
                ks = [k for k in one if pj and k.startswith(pj + '|')]
                if ks:   # 세션 id 없는 손 보고 → 같은 프로젝트의 가장 새 세션 줄을 새 글로 바꿈(분신을 늘리지 않음)
                    k = max(ks, key=lambda k: one[k]['at'])
                    if x['at'] > one[k]['at']:
                        one[k] = dict(x, sid=one[k]['sid'], model=x.get('model') or one[k].get('model'))
                else:   # 12/20 같은 프로젝트 이름의 다른 스레드 보고가 서로 덮지 않게 — 보고 칸(slot: 프로젝트+일 종류)마다 한 줄
                    one[(pj + '#' + x['slot']) if x.get('slot') else (pj or ('s-' + x['task']))] = x
        bs = list(one.values())
        # 한 계정이 여러 프로젝트를 동시에(12/18 여행·성장 앨범): 일하는 줄이 하나라도 있으면 그것을, 끝난 줄은 그다음
        act = sorted([x for x in bs if x['state'] != 'rest'], key=lambda x: (x['state'] in ('work', 'meet'), x['at']))   # 대표는 일·회의 먼저, 막힘은 분신으로
        b = act[-1] if act else max(bs, key=lambda x: x['at'])
        also = [{'project': x.get('project') or '', 'task': x['task'], 'kind': _bk(x), 'since': x['at'], 'last': x['at'], 'state': x['state'],
                 'model': x.get('model') or '', 'sid': x.get('sid') or '', 'goal': x.get('goal') or ''} for x in reversed(act[:-1])]
        m = mem.setdefault(who, {'state': 'rest', 'kind': 'rest', 'task': '대기 — 부르면 바로 옵니다'})
        if m.get('live') and m.get('state') == 'work' and b['state'] != 'work':
            continue
        sa, bt = _ts(m.get('_say_at')), _ts(b.get('at'))
        if sa and bt and bt < sa and b['state'] != 'work':
            continue   # 12/20 B: 대화 탭 '받음' 줄이 더 새것 — 그보다 먼저 쓴 끝·막힘 줄로 '쉬는 중'을 만들지 않음
        for k in ('stale', 'hold_min'):
            m.pop(k, None)
        for k in ('ask', 'asker', 'doing', 'goal'):
            m.pop(k, None)
        if b.get('goal'):
            m['goal'] = b['goal']
        st_now = b['state']   # 12/19 석스님 "오늘 끝·입구 창구는 뺌" — 끝내면 창구(90초) 없이 바로 거실(작업실 점검 ② ⑤)
        m.update({'state': st_now, 'kind': _bk(b), 'task': ('방금 끝냄 — ' if b['state'] == 'rest' else '') + b['task'],
                  'since': b['at'], 'last': b['at'], 'src': '세션이 바로 보낸 한 줄', 'live': b['state'] == 'work'})
        if b.get('step') == 'wait':
            m['why'] = '막힘'
            m.pop('waiting_on', None)
        if b.get('project'):
            m['project'] = b['project']
        if b.get('hold') and b['state'] == 'work':   # 받은 일(지휘 편지·B 일감) — 받은 쪽이 따로 안 남겨도 ttl 동안 '작업 중', 30분 넘게 새 줄 없으면 경고
            m['hold_min'] = int(float(b.get('ttl_h') or 2) * 60)
            bage = (nowt - _ts(b['at'])).total_seconds() if _ts(b.get('at')) else 0
            if bage > 30 * 60:
                m['stale'] = int(bage // 60)
                m['task'] = f'보고 {int(bage // 60)}분 없음 — ' + str(m.get('task') or '')[:120]
        m['model'] = b.get('model') or m.get('model') or ''
        m['sid'] = b.get('sid') or ''
        if b.get('asker') and b['state'] != 'rest':
            m['asker'] = b['asker']
        if also:
            m['also'] = also   # 한 계정이 동시에 하는 다른 일 — 화면은 일 하나에 한 줄씩
        if b.get('result'):
            m['result'] = b['result']


# ---- 승인실(12/21 석스님 "너가 나한테 묻는걸 알려주는 곳 … A.00(추천), B.00 … 서류판을 들고 승인실로 오면 클릭하면 내용 보이고 선택하면 반영") ----
# 묻기: 비공개 장부 길(ask_in.py put --push)로 온 질문만 '확인됨'(verified) — 휴대폰·텔레그램 알림이 가고, 고르신 답이 물은 곳에 전달된다.
#       POST /api/workroom/ask로 온 질문은 「확인 안 됨」으로 화면에만 보인다. 알림도 전달도 없다. 새 열쇠는 두지 않는다(장부에 올릴 수 있는 것이 곧 열쇠).
# 답 확인: 잠금 없는 GET /api/workroom/ask?id=<번호>는 상태와 고른 보기(choice·text)만 공개. 글로만 답하면 has_note만 표시하고 메모 본문은 잠금 뒤 /api/workroom/asks에서 확인.
# 고르기: 잠금 뒤 POST /api/workroom/answer — 고른 답은 명령 길(orders/in → 지시서·신호 수신기)로도 보내 물은 세션이 끝났어도 반영되게.
ASK_ID = re.compile(r'^[0-9]{8}-[0-9]{6}-[0-9a-f]{6}$')


def _adir(L):
    d = os.path.join(L, 'workroom-asks')
    os.makedirs(d, exist_ok=True)
    try:   # 12/21 텔레그램 중계(서버 실행기 union-relay, 다른 사용자)가 질문을 읽어 보내도록 그룹 읽기
        os.chmod(d, 0o2775)
        for f in glob.glob(os.path.join(d, '*.json')):
            if os.stat(f).st_mode & 0o044 != 0o044:
                os.chmod(f, 0o664)
    except OSError:
        pass
    return d


UNSURE = '확인 안 됨: '
UNSURE_WHY = '우리 AI가 올렸는지 확인되지 않은 질문입니다. 고르셔도 AI에게 전해지지 않습니다. '
UNSURE_DAY = 20   # 확인 안 된 질문은 하루 20건까지(진짜 질문이 목록에서 밀려나지 않게)


def ask(L, body, ip='', verified=False):
    """verified는 부르는 코드만 정한다(보낸 글 속 값은 보지 않음). 장부 길 ask_in.py만 True."""
    now = datetime.now(KST)
    k = (ip or '-', 'ask' + now.strftime('%Y%m%d%H'))
    _hits[k] = _hits.get(k, 0) + 1
    if _hits[k] > 60:
        raise Reject('한 시간에 질문을 너무 많이 보냄')
    who = str(body.get('who') or '').strip().lower()
    who = {'lead': 'ca', 'a': 'ca', 'b': 'cb', 'claude': 'ca'}.get(who, who)
    if who not in BEAT_IDS:
        raise Reject('모르는 이름표: ' + ' '.join(sorted(BEAT_IDS)) + ' 중 하나')
    q = _clean(body.get('q') or body.get('question') or body.get('text'), 300)
    if not q:
        raise Reject('q(물을 말)가 비었음')
    raw = body.get('options') or body.get('choices') or []
    if isinstance(raw, str):
        raw = [x for x in re.split(r'\s*\|\s*', raw) if x.strip()]
    opts = []
    for i, o in enumerate(raw[:4]):
        t = _clean(o.get('t') or o.get('text') if isinstance(o, dict) else o, 140)
        if not t:
            continue
        rec = bool(o.get('rec')) if isinstance(o, dict) else False
        if t.endswith('(추천)') or t.startswith('★'):
            rec, t = True, t.replace('(추천)', '').lstrip('★').strip()
        opts.append({'k': chr(65 + len(opts)), 't': t, 'rec': rec})
    if len(opts) < 2:
        raise Reject('options(보기)는 2~4개')
    if not any(o['rec'] for o in opts):
        opts[0]['rec'] = True   # 추천이 없으면 첫 보기(세션이 추천을 먼저 쓰는 약속)
    proj, why, thread = _clean(body.get('project'), 40), _clean(body.get('why'), 300), _clean(body.get('thread') or body.get('reply_to'), 120)
    if any(BEAT_BAD.search(x) for x in [q, why, proj, thread] + [o['t'] for o in opts]):
        raise Reject('키·비밀번호로 보이는 글은 받지 않음')
    sid = re.sub(r'[^0-9A-Za-z_-]', '', str(body.get('sid') or ''))[-8:]
    aid = f'{now:%Y%m%d-%H%M%S}-{secrets.token_hex(3)}'
    rec = {'id': aid, 'at': now.isoformat(timespec='seconds'), 'who': who, 'sid': sid, 'project': proj, 'q': q, 'why': why, 'then': _clean(body.get('then'), 300),
           'options': opts, 'thread': thread, 'model': _model(body.get('model')), 'state': 'open', 'verified': verified is True}
    if not rec['verified']:
        day = glob.glob(os.path.join(_adir(L), now.strftime('%Y%m%d') + '-*.json'))   # 파일로 센다. 메모리 셈은 서버가 다시 켜지면 0이 됨
        if sum((_load(f, None) or {}).get('verified') is not True for f in day) >= UNSURE_DAY:
            raise Reject('확인 안 된 질문이 오늘 너무 많음. 장부 길(core/workroom/ask_in.py put --push)로 올릴 것')
    _save(os.path.join(_adir(L), aid + '.json'), rec)
    out = {'ok': True, 'id': aid, 'check': '/api/workroom/ask?id=' + aid, 'verified': rec['verified']}
    if rec['verified']:
        push_ask(L, rec)
    else:
        out['note'] = '「확인 안 됨」으로만 보이고 알림과 답 전달은 없음. 장부 길(core/workroom/ask_in.py put --push)로 올릴 것'
    return out


# ───── 승인실 앱 알림(12/21 석스님 "나한테 해야 할 연락은 이 앱의 알림기능으로도 하고 텔레그램도") ─────
# 자산관리사 웹 푸시(core/wealth/push.py — VAPID 키·암호화)를 그대로 빌려 씀. 구독은 자료 폴더 workroom-push/subs.json(자산관리사 구독과 따로).
# 질문이 오면 qa_api 안에서 바로(뒤 실 하나) 구독 기기 모두에 — 누르면 /workroom/?ask=<번호>로 열려 그 질문 서류가 뜸.
_WP = []
WHO_KO = {'ca': '클로드 A', 'cb': '클로드 B'}


def _wpush():
    if not _WP:
        import importlib.util as _u
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'wealth', 'push.py')
        sp = _u.spec_from_file_location('workroom_push', p)
        m = _u.module_from_spec(sp)
        sp.loader.exec_module(m)
        _WP.append(m)
    return _WP[0]


def _psubs(L):
    d = os.path.join(L, 'workroom-push')
    os.makedirs(d, exist_ok=True)
    try:
        os.chmod(d, 0o2770)
    except OSError:
        pass
    return os.path.join(d, 'subs.json')


def push_sub(L, raw, off=False):
    W = _wpush()
    p = _psubs(L)
    S = _load(p, []) or []
    if off:
        ep = str((json.loads(raw or '{}') or {}).get('endpoint') or '')
        T = [s for s in S if s.get('endpoint') != ep]
        _save(p, T)
        return {'ok': True, 'removed': len(S) - len(T)}
    try:
        sub = W.check_sub((raw or '').encode('utf-8'))
    except W.Reject as e:
        raise Reject(str(e))
    S = [s for s in S if s.get('endpoint') != sub['endpoint']] + [{**sub, 'at': datetime.now(KST).isoformat(timespec='seconds'), 'fails': 0}]
    _save(p, S[-20:])
    return {'ok': True, 'devices': len(S[-20:])}


def push_send(L, payload):
    """구독 기기 모두에 한 통 → 보낸 수. 404·410은 지우고, 5번 이어 실패하면 지움."""
    W = _wpush()
    pv, pb = W.vapid(L, make=False)
    if not (pv and pb):
        return 0
    p = _psubs(L)
    n, drop, fails = 0, set(), {}
    for s in _load(p, []) or []:
        ep, c = s.get('endpoint'), W.send_one(s, payload, pv, pb, urgency='high', ttl=3 * 86400)
        if c in (200, 201, 202):
            n += 1
            fails[ep] = 0
        elif c in (404, 410):
            drop.add(ep)
        else:
            fails[ep] = int(s.get('fails') or 0) + 1
            if fails[ep] >= 5:
                drop.add(ep)
    cur = _load(p, []) or []   # 보내는 사이 새로 켠 기기를 잃지 않게 다시 읽어 고친다
    keep = [{**s, 'fails': fails.get(s.get('endpoint'), s.get('fails', 0))} for s in cur if s.get('endpoint') not in drop]
    if keep != cur:
        _save(p, keep)
    return n


def push_ask(L, rec):
    def go():
        try:
            push_send(L, {'title': '승인실 · ' + WHO_KO.get(rec['who'], rec['who']) + (' · ' + rec['project'] if rec.get('project') else ''),
                          'body': rec['q'] + '\n' + ' / '.join(o['k'] + '. ' + o['t'] + (' (추천)' if o.get('rec') else '') for o in rec['options']),
                          'url': '/workroom/?ask=' + rec['id'], 'tag': 'ask-' + rec['id']})
        except Exception as e:  # noqa: BLE001
            print('[workroom] 승인실 알림 못 보냄', type(e).__name__, file=sys.stderr)
    import threading
    threading.Thread(target=go, daemon=True).start()


def ask_get(L, aid):
    if not ASK_ID.match(aid or ''):
        raise Reject('번호가 틀림')
    r = _load(os.path.join(_adir(L), aid + '.json'), None)
    if not r:
        raise Reject('없는 번호')
    out = {'ok': True, 'id': aid, 'state': r.get('state')}
    if r.get('state') == 'answered':
        if r.get('choice'):
            out.update({'choice': r['choice'], 'text': r.get('choice_text')})
        elif r.get('note'):
            out['has_note'] = True
    return out


def asks_list(L, hours=24):
    now = datetime.now(KST)
    out = []
    for f in sorted(glob.glob(os.path.join(_adir(L), '*.json')))[-200:]:   # 사흘 치 확인 안 된 질문(많아야 60건)이 진짜 질문을 밀어내지 않게 넉넉히
        r = _load(f, None)
        t = _ts((r or {}).get('at'))
        if not r or not t:
            continue
        if r.get('state') == 'open' and (now - t).total_seconds() > 3 * 86400:
            r['state'] = 'stale'   # 사흘 넘게 답이 없으면 내림(파일은 남김)
            _save(f, r)
        if r.get('state') == 'open' or (now - t).total_seconds() < hours * 3600:
            if r.get('verified') is not True:   # 파일은 그대로 두고 보이는 글에만 표시. 바깥 주소로 가는 링크도 내지 않음
                r = {**r, 'verified': False, 'q': UNSURE + str(r.get('q') or ''), 'why': UNSURE_WHY + str(r.get('why') or ''), 'thread': ''}
            out.append(r)
    return out


def answer(L, body):
    aid = str(body.get('id') or '')
    if not ASK_ID.match(aid):
        raise Reject('번호가 틀림')
    f = os.path.join(_adir(L), aid + '.json')
    r = _load(f, None)
    if not r:
        raise Reject('없는 번호')
    if r.get('state') == 'answered':
        if r.get('relayed') is False and r.get('verified') is True:   # 앞서 답은 적었는데 전달이 실패한 것 — 다시 누르면 전달만 다시
            _relay_answer(L, f, r)
        return {'ok': True, 'id': aid, 'state': 'answered', 'choice': r.get('choice'), 'again': True, 'verified': r.get('verified') is True}
    ch = str(body.get('choice') or '').strip().upper()[:1]
    o = next((x for x in r.get('options') or [] if x['k'] == ch), None)
    note = _clean(body.get('note'), 300)
    if not o and not note:
        raise Reject('보기를 고르거나 한 줄 적어 주세요')
    now = datetime.now(KST)
    r.update({'state': 'answered', 'choice': o['k'] if o else '', 'choice_text': o['t'] if o else '', 'note': note,
              'answered_at': now.isoformat(timespec='seconds'), 'relayed': False if r.get('verified') is True else None})   # None: 전달하지 않기로 한 것
    _save(f, r)
    _relay_answer(L, f, r)
    return {'ok': True, 'id': aid, 'state': 'answered', 'choice': r['choice'], 'verified': r.get('verified') is True}


def _relay_answer(L, f, r):
    if r.get('verified') is not True:
        return
    aid, note = r['id'], r.get('note') or ''
    try:   # 물은 세션이 끝났어도 반영되게 명령 길로도 — 지시서는 비공개 장부, 공개 허브에는 안 씀
        pick = (r['choice'] + '. ' + r['choice_text']) if r.get('choice') else '직접 적음'
        post(L, {'text': f"[승인실 답 {aid}] {r.get('who')}{('(세션 ' + r['sid'] + ')') if r.get('sid') else ''}가 물은 「{r['q']}」 → 석스님 선택: {pick}"
                         + (f" / 메모: {note}" if note else '') + (f" / 물은 곳: {r['thread']}" if r.get('thread') else '') + ' — 물은 곳에 이 답대로 반영할 것',
                 'project': r.get('project') or '', 'lead': 'lead'})
    except Reject:
        pass   # 글 모양 때문이면 다시 해도 같으니 넘김
    except Exception as e:  # noqa: BLE001 — 저장 실패 등: relayed가 False로 남아 다시 누르면 전달됨
        print('승인실 답 전달 실패', aid, type(e).__name__, e, flush=True)
        raise Reject('답은 적었는데 전달이 안 됐어요 — 한 번 더 눌러 주세요')
    r['relayed'] = True
    _save(f, r)


_BOARD = {}


class _Self:
    """board.py에 이 파일의 함수들을 넘기는 손잡이. qa_api가 이 파일을 sys.modules에 올리지 않고 읽어서 이름으로 찾을 수 없다."""

    def __getattr__(self, k):
        try:
            return globals()[k]
        except KeyError:
            raise AttributeError(k) from None


def _board(name):
    """board.py와 extra.py를 고치면 서버를 다시 켜지 않고도 새것을 쓴다. 새것이 깨졌으면 앞의 것을 그대로 쓴다."""
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), name + '.py')
    c = _BOARD.setdefault(name, {'mt': 0, 'm': None})
    try:
        mt = os.path.getmtime(f)
        if mt != c['mt']:
            c['mt'] = mt
            sp = _ilu.spec_from_file_location('workroom_' + name, f)
            m = _ilu.module_from_spec(sp)
            sp.loader.exec_module(m)
            c['m'] = m
    except Exception as e:  # noqa: BLE001
        print('작업실 자료 읽기 실패', name, type(e).__name__, e, flush=True)
    return c['m']


def _full(L):
    st = overlay(L, _state(L))
    try:
        st['asks'] = asks_list(L)   # 승인실 서류(질문 글은 잠금 뒤에서만)
    except Exception:  # noqa: BLE001
        st['asks'] = []
    x = _board('extra')   # 남은 사용량, 노선도, 넘기는 흐름, 다음 일정(12/28, extra.py)
    if x:
        st.update(x.get(L, _Self()))
    return st


def handle(L, method, path, raw):
    """qa_api에서 부르는 한 길. (code, obj)"""
    p = path.rstrip('/')
    if method == 'GET' and p.endswith('/workroom/orders'):
        return 200, listing(L)
    if method == 'GET' and p.endswith('/workroom/state'):   # 실행기 workroom-state가 2분마다 만든 상태(잠금 뒤에서만)
        try:
            return 200, once('state', lambda: _full(L))
        except Busy:
            return 503, {'ok': False, 'retry': True, 'error': '서버가 바빠 잠시 뒤 다시 읽음'}
    if method == 'GET' and p.endswith('/workroom/push/key'):
        k = _wpush().public_key(L)
        return (200, {'ok': True, 'key': k}) if k else (503, {'ok': False, 'error': '알림 키가 아직 없음'})
    if method == 'GET' and p.endswith('/workroom/asks'):
        return 200, {'ok': True, 'asks': asks_list(L)}
    if method == 'POST':
        try:
            body = json.loads(raw or '{}') or {}
        except ValueError:
            return 400, {'ok': False, 'error': '보낸 형식이 틀림'}
        _once.pop('state', None)   # 답하거나 맡긴 것이 다음 화면에 바로 보이게
        try:
            if p.endswith('/workroom/order'):
                return 200, post(L, body)
            if p.endswith('/workroom/lead'):
                return 200, set_lead(L, body)
            if p.endswith('/workroom/answer'):
                return 200, answer(L, body)
            if p.endswith('/workroom/todo'):
                return 200, _board('extra').todo_done(L, body)
            if p.endswith('/workroom/push/subscribe'):
                return 200, push_sub(L, raw)
            if p.endswith('/workroom/push/unsubscribe'):
                return 200, push_sub(L, raw, off=True)
            if p.endswith('/workroom/push/test'):
                return 200, {'ok': True, 'sent': push_send(L, {'title': 'AI 연합 작업실', 'body': '알림이 켜졌어요 — 승인실 질문이 오면 여기로도 알려 드려요', 'url': '/workroom/', 'tag': 'wr-test'})}
        except Reject as e:
            return 400, {'ok': False, 'error': str(e)}
    return 404, {'ok': False, 'error': '없는 길'}
