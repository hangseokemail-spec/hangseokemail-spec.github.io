#!/usr/bin/env python3
"""작업실 상태(/api/workroom/state)에 얹는 네 칸. 모두 이미 있는 기록에서 만들고 모델을 부르지 않는다.

  usage  AI마다 남은 사용량   core/ops/ai_usage*.json (core/runner/ai_usage.py가 서버와 집 PC에서 잰 값)
  map    금융 노선도          core/ops/fresh_map.json + 자료 폴더 workroom/now (map_state.py, 디자인팀)
  relay  넘기고 받는 흐름      core/design/desk/box (디자인 검수 장부의 맡긴 시각과 답한 시각)
  next   다음 일정            core/ops/fin_stop/plan.json, B가 쉬는 시간의 끝, 편지의 마감 (board.py)

칸의 모양은 디자인팀 README(core/design/review/workroom)가 정했다. 한 칸이 깨져도 나머지는 나가고, 깨진 칸은 넣지 않는다.
시험: python3 core/workroom/extra.py selftest
"""
import datetime as dt
import glob
import importlib.util as _ilu
import json
import os
import re
import sys
import time

KST = dt.timezone(dt.timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
SEAT = {'오퍼스': 'ca', '클로드': 'ca', '아스트라': 'astra', '네온': 'gem', '뮤즈': 'muse', '피클': 'pickle', '그록': 'grok'}
USAGE = {'claude-a': 'ca', 'claude-b': 'cb', 'astra': 'astra', 'neon': 'gem', 'grok': 'grok', 'muse': 'muse', 'pickle': 'pickle', 'api': 'api'}
OLD_MIN = 210     # 서버가 3시간마다 잰다. 그보다 오래된 값은 '마지막 값'
RELAY_H = 12      # 이만큼 소식 없는 흐름은 '지금 하는 일'로 보이지 않는다
SEAT_MIN = 60     # 검수 자리의 시한은 20~40분(core/design/desk/README.md)
RUN_MIN = 240     # 끝 표시를 못 남기고 죽은 작업이 계속 도는 것처럼 보이지 않게


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def ts(x):
    try:
        t = dt.datetime.fromisoformat(str(x))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=KST)


def mod(name):
    sp = _ilu.spec_from_file_location('workroom_' + name, os.path.join(HERE, name + '.py'))
    m = _ilu.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def usage(files, now):
    best = {}
    for d in files:
        for r in (d or {}).get('ais') or []:
            if r.get('windows') and ts(r.get('at')) and (r['id'] not in best or ts(r['at']) > ts(best[r['id']]['at'])):
                best[r['id']] = r
    out = []
    for i, who in USAGE.items():
        r = best.get(i)
        if not r:
            continue
        o = {'who': who, 'at': r['at'], 'how': r.get('how')}
        if r.get('miss') or (now - ts(r['at'])).total_seconds() > OLD_MIN * 60:
            o['old'] = True
        for w in r['windows']:
            end = ts(w.get('reset'))
            if end and end <= now:
                continue   # 이미 다시 찼을 한도의 옛 값은 틀린 값이다
            k = {'5시간': 'h5', '주간': 'wk', '이달 예산': 'mo', '이달 한도': 'mo'}.get(w['name'])
            if k:
                o[k] = {'left': w['left_pct'], 'reset': w.get('reset')}
        if i == 'api':
            o['name'] = r['name']
            if r.get('usable') is False and 'mo' in o:
                o['mo']['left'] = 0   # 돈이 남아 보여도 쓸 수 있는 키가 없다
                o['note'] = '쓸 수 있는 키가 없습니다'
        if any(k in o for k in ('h5', 'wk', 'mo')):
            out.append(o)
    return out


def running(folder, now):
    out = []
    for p in glob.glob(os.path.join(folder, '*.json')):
        b = load(p, {})
        t = ts(b.get('start') or b.get('at')) if isinstance(b, dict) else None
        if t and b.get('phase') == 'run' and 0 <= (now - t).total_seconds() < RUN_MIN * 60:
            out.append(os.path.basename(p)[:-5])
    return out


def relay_one(d, now=None):
    """검수 장부 한 장 → 만든 이, 이번 바퀴에 본 이들, 다음에 쥘 이. 차례는 적힌 시각만으로 정한다."""
    who = lambda s: SEAT.get(re.split(r'[\s(]', str(s or ''))[0])  # noqa: E731
    maker = who(d.get('maker'))
    seats = sorted([s for s in d.get('seats') or [] if s.get('round') == d.get('round') and who(s.get('seat')) and s.get('asked')], key=lambda s: s['asked'])
    if now:   # 시한을 훌쩍 넘긴 자리는 지금 쥐고 있는 것이 아니다
        seats = [s for s in seats if s.get('at') or not ts(s['asked']) or (now - ts(s['asked'])).total_seconds() < SEAT_MIN * 60]
    if not maker or not seats:
        return None
    fixed = [f['at'] for f in d.get('fixed') or [] if f.get('at')]
    steps = [{'who': maker, 'do': '고치기' if fixed else '만들기', 'from': fixed[-1] if fixed else d['opened'], 'to': seats[0]['asked']}]
    steps += [{'who': who(s['seat']), 'do': '살피기', 'from': s['asked'], **({'to': s['at']} if s.get('at') else {})} for s in seats]
    if all(s.get('at') for s in seats):
        last, team = max(s['at'] for s in seats), next((t for t in d.get('team') or [] if t.get('round') == d.get('round')), None)
        if any(s.get('result') == '반려' for s in seats) or team and team.get('result') == '반려':
            steps.append({'who': maker, 'do': '고치기', 'from': max(last, (team or {}).get('at') or last)})
        elif team:
            steps.append({'who': 'ca', 'do': '확인', 'from': last, 'to': max(last, team['at'])})
        else:
            steps.append({'who': 'ca', 'do': '확인', 'from': last})
    return {'id': d['id'], 'title': d.get('app') or d['id'], 'app': d.get('app') or '', 'steps': steps}


def relay(box, now):
    rows = []
    for d in box:
        try:
            r = relay_one(d, now)
        except (KeyError, TypeError):
            continue
        if r:
            last = max(x for s in r['steps'] for x in (s.get('from'), s.get('to')) if x)
            if ts(last) and (now - ts(last)).total_seconds() < RELAY_H * 3600:
                rows.append((last, r))
    same = {}
    for last, r in sorted(rows, key=lambda x: x[0], reverse=True):   # 한꺼번에 맡겨 같은 길을 가는 것들은 한 줄로
        same.setdefault(json.dumps([[s['who'], s['do'], str(s.get('from'))[:15], 'to' in s] for s in r['steps']]), []).append(r)
    rows = [{**g[0], 'title': f"{g[0]['title']} 외 {len(g) - 1}개"} if len(g) > 1 else g[0] for g in same.values()]
    rows.sort(key=lambda r: -len({s['who'] for s in r['steps']}))   # 여러 AI가 오간 일부터
    done = lambda r: all(s.get('to') for s in r['steps'])  # noqa: E731
    return [r for r in rows if not done(r)] + [r for r in rows if done(r)][:3]


def upcoming(L, api, now):
    b = mod('board').collect(L, api, now)
    rows = []
    for x in b.get('next') or []:
        t = ts(x.get('at'))
        if t and t > now and not x.get('day'):   # 시각이 정해지지 않은 일을 밤 11시 59분으로 보이지 않는다
            rows.append({'at': x['at'], 't': re.split(r'[:：]', x['title'])[0].strip()[:30] if x.get('kind') == 'letter' else x['title'][:30]})
    return rows[:3]


_cache = {'t': 0, 'v': {}}


def get(L, api):
    if time.time() - _cache['t'] < 10:
        return _cache['v']
    now, out = dt.datetime.now(KST), {}
    core = lambda *p: os.path.join(HUB, 'core', *p)  # noqa: E731
    for k, f in (('usage', lambda: usage([load(p) for p in glob.glob(core('ops', 'ai_usage*.json'))], now)),
                 ('map', lambda: mod('map_state').build(load(core('ops', 'fresh_map.json')), running(os.path.join(L, 'workroom', 'now'), now), now)),
                 ('relay', lambda: relay([d for d in (load(p) for p in glob.glob(core('design', 'desk', 'box', '*.json'))) if isinstance(d, dict)], now)),
                 ('next', lambda: upcoming(L, api, now))):
        try:
            out[k] = f()
        except Exception as e:  # noqa: BLE001
            print('작업실 칸', k, type(e).__name__, e, file=sys.stderr, flush=True)
    _cache.update(t=time.time(), v=out)
    return out


def selftest():
    now = dt.datetime(2026, 12, 29, 2, 0, tzinfo=KST)
    U = [{'ais': [{'id': 'neon', 'how': '공식', 'at': '2026-12-28T23:26:00+09:00', 'windows': [
            {'name': '주간', 'left_pct': 68.9, 'reset': '2027-01-03T08:29:11+09:00'}, {'name': '5시간', 'left_pct': 0.0, 'reset': '2026-12-29T01:09:25+09:00'}]}]},
         {'ais': [{'id': 'neon', 'how': '공식', 'at': '2026-12-28T21:35:00+09:00', 'windows': [{'name': '주간', 'left_pct': 79, 'reset': None}]},
                  {'id': 'grok', 'how': '공식', 'miss': {'why': 'x'}},
                  {'id': 'api', 'name': '서버 API', 'how': '계산값', 'usable': False, 'at': '2026-12-29T01:59:00+09:00',
                   'windows': [{'name': '이달 예산', 'left_pct': 41.2, 'reset': '2027-01-01T00:00:00+09:00'}]}]}]
    u = usage(U, now)
    assert [x['who'] for x in u] == ['gem', 'api'], u                       # 잰 적 없는 그록은 지어내지 않음
    assert u[0]['wk']['left'] == 68.9 and 'h5' not in u[0] and 'old' not in u[0], u   # 새 값, 이미 풀린 5시간 0%는 뺌
    assert u[1]['mo']['left'] == 0 and u[1]['note'], u
    assert usage(U[:1], now + dt.timedelta(hours=3))[0]['old']

    d = {'id': 'a', 'app': '새 신문', 'maker': '오퍼스', 'opened': '2026-12-29T00:00:00+09:00', 'round': 1, 'seats': []}
    assert relay_one(d) is None                                              # 아직 아무에게도 안 맡김
    d['seats'] = [{'seat': '아스트라', 'round': 1, 'asked': '2026-12-29T00:30:00+09:00', 'by': ''}]
    s = relay_one(d)['steps']
    assert [(x['who'], x['do'], 'to' in x) for x in s] == [('ca', '만들기', True), ('astra', '살피기', False)], s
    d['seats'][0].update(at='2026-12-29T00:50:00+09:00', result='반려')
    assert relay_one(d)['steps'][-1] == {'who': 'ca', 'do': '고치기', 'from': '2026-12-29T00:50:00+09:00'}
    d['seats'][0]['result'] = '통과'
    assert relay_one(d)['steps'][-1]['do'] == '확인' and 'to' not in relay_one(d)['steps'][-1]
    d['team'] = [{'round': 1, 'result': '통과', 'at': '2026-12-29T01:00:00+09:00'}]
    assert all(x.get('to') for x in relay_one(d)['steps'])
    assert relay([d, {**d, 'id': 'b', 'app': '오목'}], now)[0]['title'] == '새 신문 외 1개'
    assert len(relay([d, {}, {'id': 'b'}], now)) == 1 and not relay([d], now + dt.timedelta(hours=20))
    print('통과')


if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']:
        selftest()
    else:
        sys.path.insert(0, HERE)
        import order_api
        print(json.dumps(get(sys.argv[1] if len(sys.argv) > 1 else '/nonexistent', order_api), ensure_ascii=False, indent=1))
