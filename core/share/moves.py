#!/usr/bin/env python3
"""앱의 답이 바뀐 것만 뽑아 moves.json에 쌓는다. 회의를 여는 쪽이 읽는 신호이고, 어느 앱의 답도 바꾸지 않는다. 표준 라이브러리만, 토큰 0.

  moves.py run      게시판(board.json)을 앞서 본 답(moves_last.json)과 견줘 바뀐 줄을 더한다. 서버 share-board가 게시판을 모은 바로 뒤에 돌린다
  moves.py show     앱마다 상태와 최근 바뀐 것

한 줄
  id · n        같은 줄의 이름 · 커지기만 하는 차례 번호(받는 쪽은 받은 마지막 n을 남긴다)
  app · on      낸 앱 · 티커나 MARKET
  from · to     {k 상태, d 방향, say 앱이 한 말}. 새로 다룬 것이면 from이, 답을 거둔 것이면 to가 null이다(gone)
  turn          방향(좋게·기다림·나쁘게)이 바뀌었으면 true
  asof · at     자료 날짜 · 바뀐 것을 처음 본 시각
  why · url     첫 근거 한 줄 · 앱 화면
  rule          회사 사정이 아니라 앱의 계산법이 바뀌어 달라졌다고 보는 줄이면 그 이유. 이런 줄로는 회의를 열지 않는다
  mixed         계산법이 바뀐 날이지만 그 무렵 실적도 낸 회사라 rule로 지우지 않은 줄. 근거를 보고 가린다
  code          계산 코드가 함께 바뀌었지만 답이 무더기로 바뀌지는 않은 줄. 사람이나 AI가 근거를 보고 가린다
  fix           같은 날짜의 종가로 다시 셈했는데 코드는 그대로이고 답만 달라진 줄(대개 종가를 고친 때). 고친 뒤의 답이 맞는 답이다
  by            다른 앱을 합친 답(석스 콜)이면 재료가 된 줄의 id들. 같은 바뀜을 두 번 세지 않게 한다
  fact          실적에서 나온 줄이면 facts.json의 그 발표 이름"""
import datetime as dt
import glob
import hashlib
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from board import HUB, KST, clock, days, load, write  # noqa: E402
from givers import GIVERS, MARKET, uses  # noqa: E402

CALL = 7                                     # 실적 콜이 이 날수 안의 것일 때만 새 소식으로 본다
KEEP = 30                                    # 남기는 날수
FLOOD = 20                                   # 계산 코드가 바뀐 회차에 이만큼, 그리고 평소의 세 배 넘게 바뀌면 계산법이 바뀐 것으로 본다
# url 앱 화면 · code 답을 정하는 계산 코드 · ver 앱이 스스로 적는 규칙 판(파일, 칸들) · price 확정 종가만으로 정하는 앱(같은 날짜의 자료에서 답이 달라지면 계산법이나 자료를 고친 것)
APPS = {
    'fund': dict(url='/fund/', code=['fund/app.py', 'fund/engine/*.py'], ver=('fund/list.json', ['engine_version', 'score_version'])),
    'ta': dict(url='/ta/', code=['ta/engine.py', 'ta/rules.py', 'ta/stage.py', 'ta/score.py', 'ta/data.py'], ver=('ta/data/index.json', ['version', 'score_version']), price=True),
    'chart': dict(url='/chart/', code=['chart/tools/engine.py', 'chart/tools/signals.py', 'chart/tools/model.py', 'chart/tools/features.py'], price=True),
    'radar': dict(url='/radar/'),
    'stance': dict(url='/regime/'),
    'regime': dict(url='/regime/', code=['core/regime/*.py']),
    'wind': dict(url='/seoks/'),
    'criteria': dict(url='/regime/'),
    'pb': dict(url='/pb/', code=['core/pb/board.py', 'core/pb/policy.py', 'core/pb/blend.py', 'core/pb/pb.py'], ver=('pb/board.json', ['policy', 'gene'])),
}


def version(hub, app):
    """(계산 코드의 지문, 앱이 적은 규칙 판)"""
    a = APPS[app]
    fs = sorted(f for p in a.get('code', ()) for f in glob.glob(os.path.join(hub, p)))
    h = hashlib.sha256()
    for f in fs:
        with open(f, 'rb') as x:
            h.update(x.read())
    path, keys = a.get('ver', (None, ()))
    d = load(hub, path) if path else None
    return {'code': h.hexdigest()[:12] if fs else None, 'ver': '|'.join(str((d or {}).get(k)) for k in keys) or None}


def earned(facts, on, day):
    """그 회사가 그 무렵 낸 실적 발표의 이름. 열흘 넘게 떨어졌으면 다른 발표로 본다"""
    got = [(abs(days(f['day'], day)), f['id']) for f in facts if f.get('kind') == 'earn' and f.get('state') == '발표됨' and f.get('on') == on and f.get('day')]
    return min(got)[1] if got and min(got)[0] <= 10 else None


def moved(facts, on, day):
    """그 무렵(닷새 안) 실적을 낸 회사인가. 계산법이 바뀐 날이라도 회사 사정이 함께 바뀌었을 수 있다"""
    return any(f.get('kind') == 'earn' and f.get('on') == on and f.get('state') == '발표됨' and f.get('day') and 0 <= days(f['day'], day) <= 5 for f in facts)


def compare(b, last, ver, facts, old):
    """게시판 한 장과 앞서 본 답을 견준다. (바뀐 줄들, 새로 적을 '앞서 본 답')을 준다"""
    now, new, had, out = b['made'], {}, last.get('apps') or {}, []
    recent = [m for m in old if days(m['at'], now) <= 1]
    for app in APPS:                                               # 합친 답은 APPS의 뒤쪽에 두어 재료 다음에 본다
        a, p = b['apps'].get(app), had.get(app)
        if not a:
            if p:
                new[app] = p
            continue
        if a['state'] != '정상':                                    # 못 읽었거나 묵은 자료로는 바뀌었다고 하지 않는다
            if p:
                new[app] = p
            continue
        ren = GIVERS[app].get('renamed') or {}
        mine = {n['on']: n for n in b['notes'] if n['app'] == app}
        was = {on: {**v, 'k': ren.get(v['k'], v['k']), 'say': ren.get(v['say'], v['say'])} for on, v in ((p or {}).get('said') or {}).items()}
        rows = []
        for on, n in mine.items():
            v, to = was.get(on), {x: n[x] for x in ('k', 'd', 'say')}
            if p is None or (v and (v['k'], v['d']) == (to['k'], to['d'])):
                continue
            if v is None and n['d'] is not None:                    # 새로 다루기 시작한 회사의 첫 답은 바뀐 것이 아니다. 새 실적 콜만 센다
                continue
            if app == 'radar' and days(n['k'], now) > CALL:
                continue                                            # 묵은 콜이 뒤늦게 게시판에 들어온 것은 새 소식이 아니다
            turn = bool(v) and not v.get('gone') and v['d'] != to['d']
            if n['d'] is not None and on != MARKET and not turn and not (v or {}).get('gone'):
                continue                                            # 방향이 그대로인 이름 차이(매도와 분할매도)는 회의 신호가 아니다
            if (v or {}).get('gone') and v['d'] == to['d']:
                continue                                            # 잠깐 빠졌다가 같은 답으로 돌아온 것
            rows.append((on, n, v, to, bool(v) and v['d'] != to['d']))
        gone = [on for on, v in was.items() if on not in mine and not v.get('gone')] if p and app != 'radar' else []
        for on in gone:
            rows.append((on, None, was[on], None, False))
        flips = sum(1 for r in rows if r[4])
        usual, code, vers = (p or {}).get('usual') or [], bool(p and (p.get('code') != ver[app]['code'] or p.get('pend'))), p and p.get('ver') != ver[app]['ver']
        flood = flips >= FLOOD and flips > 3 * (statistics.median(usual) if usual else 0)
        same = bool(APPS[app].get('price') and p and p.get('asof') == a['asof'])
        rule = ('앱이 적은 규칙 판이 바뀜' if vers and flips else '계산 코드가 바뀐 뒤 답이 한꺼번에 바뀜' if code and flood
                else '같은 날짜의 종가인데 계산 코드가 바뀐 뒤 답이 달라짐' if same and (code or vers) else None)
        for on, n, v, to, turn in rows:
            m = {'id': f'{app}:{on}:{now}', 'app': app, 'on': on, 'from': {x: v[x] for x in ('k', 'd', 'say')} if v else None, 'to': to, 'turn': turn,
                 'asof': a['asof'], 'at': now, 'url': APPS[app]['url'], **({'why': n['why']} if n and n.get('why') else {}), **({'gone': True} if to is None else {})}
            src = [x for x in recent + out if x['app'] in uses(app) and x['on'] in (on, MARKET) and (x['turn'] or x.get('gone'))] if GIVERS[app].get('mix') else []
            if src:
                m['by'] = [x['id'] for x in src]
            own = [x for x in src if x['on'] == on]                 # 시장 전체 줄은 이름만 달고, 계산법 탓으로 돌리는 근거로는 쓰지 않는다
            why = rule or ('재료로 쓰는 앱의 계산법이 바뀜' if own and all(x.get('rule') for x in own) else None)
            sure = same or bool(own) and all(x.get('rule') for x in own)   # 같은 날짜의 자료면 계산법 때문인 것이 분명하다. 무더기로 바뀐 날은 그 속에 진짜 변화가 섞일 수 있다
            if why and not sure and moved(facts, on, a['asof']):
                m['mixed'] = why
            elif why:
                m['rule'] = why
            elif code:
                m['code'] = True
            elif same:
                m['fix'] = True
            f = earned(facts, on, n['k']) if app == 'radar' and n else None
            out.append({**m, **({'fact': f} if f else {})})
        said = {on: {**{x: n[x] for x in ('k', 'd', 'say')}} for on, n in mine.items()}
        said.update({on: {**v, 'gone': True} for on, v in was.items() if on not in mine})
        new[app] = {'asof': a['asof'], **ver[app], 'pend': bool(code and not flips and p and p.get('asof') == a['asof']), 'usual': (usual + [flips])[-20:] if not p or p.get('asof') != a['asof'] else usual, 'said': said}
    return out, new


def run(hub, out=HERE, ver=None):
    b, last, d = load(out, 'board.json'), load(out, 'moves_last.json') or {}, load(out, 'moves.json') or {}
    if not b:
        raise SystemExit('게시판이 없습니다')
    old, facts = d.get('moves') or [], (load(out, 'facts.json') or {}).get('facts') or []
    miss = [m for m in last.get('fresh') or [] if m['n'] > (d.get('seq') or 0)]      # 앞 회차가 moves.json을 못 적고 멈췄으면 그 줄부터 되찾는다
    old += miss
    if last.get('made') and clock(last['made']) >= clock(b['made']) and not miss:
        return d, []
    for m in old:                                                 # 실적 발표가 사실 파일에 늦게 들어오면 이름을 뒤에 붙인다. 새 소식이 아니라서 번호는 그대로 둔다
        if m['app'] == 'radar' and m['to'] and not m.get('fact') and (f := earned(facts, m['on'], m['to']['k'])):
            m['fact'] = f
    ver = ver or {a: version(hub, a) for a in APPS}
    got, new = compare(b, last, ver, facts, old) if not (last.get('made') and clock(last['made']) >= clock(b['made'])) else ([], last['apps'])
    seq, seen = max(d.get('seq') or 0, last.get('seq') or 0), {m['id'] for m in old}
    fresh = []
    for m in got:
        if m['id'] not in seen:
            seq += 1
            fresh.append({'n': seq, **m})
    apps = {}
    for a in APPS:
        x = b['apps'].get(a)
        rows = [m for m in fresh if m['app'] == a]
        apps[a] = {'name': (x or GIVERS.get(a) or {}).get('name'), 'root': (x or GIVERS.get(a) or {}).get('root'), 'ok': bool(x) and x['state'] == '정상', 'state': x['state'] if x else '게시판에 없음', 'asof': (x or {}).get('asof'),
                   'until': (x or {}).get('until'), 'at': b['made'], 'n': (x or {}).get('n') or 0, 'new': len(rows), 'bad': None if x and x['state'] == '정상' else (x or {}).get('state') or '게시판에 없음'}
    rows = [m for m in old if days(m['at'], b['made']) <= KEEP] + fresh
    d = {'rules': 'moves/1', 'about': '앱의 답이 바뀐 것만 모은 줄. 회의를 여는 신호로만 쓰고, 어느 앱의 답도 바꾸지 않는다. 읽는 법은 moves.py 첫머리', 'made': b['made'], 'seq': seq, 'since': rows[0]['n'] if rows else None, 'apps': apps, 'moves': rows}
    write(os.path.join(out, 'moves_last.json'), {'made': b['made'], 'seq': seq, 'apps': new, 'fresh': miss + fresh})      # 견준 상태와 새 줄을 먼저 함께 적는다. 여기서 멈춰도 다음 회차가 줄을 되찾는다
    save(out, d)
    return d, fresh


def aged(d, now=None):
    """읽는 때를 기준으로 앱의 상태를 다시 본다. 게시판이 멈추면 마지막에 적힌 '정상'이 그대로 남기 때문에 읽는 쪽은 이것을 거쳐 읽는다"""
    now = clock(now) if now else dt.datetime.now(KST)
    for x in (d.get('apps') or {}).values():
        if x.get('ok') and x.get('until') and clock(x['until']) < now:
            x.update({'ok': False, 'state': '늦음', 'bad': f"새 게시판이 들어오지 않음(마지막 {d.get('made')})"})
    return d


def save(out, d):
    """바뀐 것 하나에 한 줄. 깃에 새 줄만 남는다"""
    head = json.dumps({k: v for k, v in d.items() if k != 'moves'}, ensure_ascii=False, indent=1)[:-2]
    tmp = os.path.join(out, f'moves.json.{os.getpid()}.tmp')
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(head + ',\n "moves": [\n' + ',\n'.join(json.dumps(m, ensure_ascii=False, separators=(',', ':')) for m in d['moves']) + '\n]}\n')
    os.replace(tmp, os.path.join(out, 'moves.json'))


def main():
    do = sys.argv[1] if len(sys.argv) > 1 else 'show'
    if do == 'run':
        d, fresh = run(HUB)
        print(f"{d['made']} 바뀐 답 {len(fresh)}건, 계산법이 바뀐 것 {sum(1 for m in fresh if m.get('rule'))}건, 마지막 번호 {d['seq']}")
        for a, x in d['apps'].items():
            if not x['ok']:
                print(f"{x['name']}: {x['bad']}")
        return
    d = aged(load(HERE, 'moves.json') or {})
    for a, x in (d.get('apps') or {}).items():
        print(f"{x['name']}: {x['state']} · {x['asof']} 자료 · 새로 바뀐 것 {x['new']}건")
    for m in (d.get('moves') or [])[-30:]:
        k = lambda v: v['k'] if v else '없음'  # noqa: E731
        print(f"{m['n']} {m['at'][:16]} {GIVERS[m['app']]['name']} {m['on']}: {k(m['from'])} → {k(m['to'])}" + (f" ({m['rule']})" if m.get('rule') else ''))


if __name__ == '__main__':
    main()
