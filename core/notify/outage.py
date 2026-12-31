#!/usr/bin/env python3
"""고장을 스스로 찾아 텔레그램에 한 번, 풀리면 한 번 (2026-12-31 석스님 "고장은 당연히 알려야지").

  python3 core/notify/outage.py run [--dry]      서버 작업 outage-watch(5분마다). AI를 부르지 않는다

보는 것: ① 앱이 열리나(projects.json에서 숨기지 않은 앱 모두) ② 그날 나와야 할 것이 나왔나 ③ 놓치면 안 되는 작업이 끝난 지 오래됐나(outages.json) ④ 서버 자리가 95%를 넘었나 ⑤ AI 키, 크레딧, 구독 연산이 막혔나(ai_watch.py).
앱은 세 번(10분) 이어서 안 열릴 때만 고장으로 본다. 그 전에 스스로 돌아오면 상황실에만 한 줄 남는다.
서버가 통째로 멈추면 이 파일도 멈추므로, 그것은 서버 밖의 outside.py(깃허브 작업 core-heartbeat)가 본다."""
import argparse, concurrent.futures as cf, datetime as dt, glob, json, os, shutil, sys, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ai_watch, gate  # noqa: E401,E402

HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = gate.KST
TIMES, MANY = 3, 3
ASK = '저절로 풀리면 바로 알려 드립니다. 기다리기 어려우시면 클로드의 통합 전략팀 채팅에 "{}"라고 써 주세요.'


def apps(hub):
    out = []
    for p in (gate._load(os.path.join(hub, 'projects.json'), {}) or {}).get('projects') or []:
        u = str(p.get('url') or '')
        if u and not p.get('hidden'):
            out.append((str(p.get('id')), str(p.get('name') or p.get('title') or p.get('id')), ('https://seoks.app' + u if u.startswith('/') else u).split('#')[0]))
    return [('home', 'seoks.app 첫 화면', 'https://seoks.app/')] + out


def opens(u):
    """열리면 True, 안 열리면 까닭. 403은 막는 장치가 답한 것이라 열린 것으로 본다."""
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (outage-watch)'}), timeout=20) as r:
            r.read(2048)
        return True
    except urllib.error.HTTPError as e:
        return True if e.code < 500 and e.code not in (404, 410) else f'오류 {e.code}'
    except Exception:  # noqa: BLE001
        return '답이 없음'


def product(p, t, state):
    """나왔으면 True, 때가 지났는데 없으면 False, 아직 볼 때가 아니면 None."""
    today = t.date().isoformat()
    if today < p.get('from', ''):
        return None
    f = (p.get('json') or p['file']).format(state=state, today=today)
    ok = str((gate._load(f, {}) or {}).get(p['key']) or '')[:10] >= today if p.get('json') else os.path.exists(f)
    return True if ok else False if f'{t:%H:%M}' >= p['due'] else None


def last_ok(state):
    out = {}
    for f in glob.glob(os.path.join(state, 'state-*.json')):
        for n, v in ((gate._load(f, {}) or {}).get('jobs') or {}).items():
            if isinstance(v, dict) and str(v.get('last_ok') or '') > out.get(n, ''):
                out[n] = v['last_ok']
    return out


def look(hub, state, conf, t, probe=opens, disk=None):
    """→ [(열쇠, 상태 True·False·None, 몇 번 이어지면 고장, 칸들)]"""
    L = apps(hub)
    with cf.ThreadPoolExecutor(8) as ex:
        got = list(ex.map(lambda a: probe(a[2]), L))
    out = []
    for (i, n, u), r in zip(L, got):
        out.append((f'app-{i}', r is True, TIMES, {'무엇': f'{n} 앱이 열리지 않습니다' if i != 'home' else f'{n}이 열리지 않습니다', '영향': f'지금은 들어가실 수 없습니다. 저장된 자료가 지워진 것은 아닙니다. ({"" if r is True else r}, {u})',
                                                  '하는 중': '서버가 5분마다 다시 열어 보고 있습니다.', '하실 일': ASK.format(f'{n} 안 열려')}))
    for p in conf['products']:
        out.append((f"product-{p['id']}", product(p, t, state), 1, {'무엇': p['what'], '영향': p['impact'], '하는 중': '나왔는지 5분마다 보고 있습니다.', '하실 일': ASK.format(p['fix'])}))
    ok = last_ok(state)
    for j in conf['jobs']:
        a = ok.get(j['job'])
        old = a and (t - dt.datetime.fromisoformat(a)).total_seconds() > j['hours'] * 3600
        s = f'{dt.datetime.fromisoformat(a):%m월 %d일 %H:%M}' if a else ''
        out.append((f"job-{j['job']}", None if not a else not old, 1, {'무엇': j['what'], '영향': j['impact'].format(last=s), '하는 중': '서버가 정해진 때마다 다시 해 보고 있습니다.', '하실 일': ASK.format(j['fix'])}))
    pct = disk if disk is not None else (lambda d: d.used / (d.used + d.free) * 100)(shutil.disk_usage('/'))
    out.append(('disk', False if pct >= 95 else True if pct < 90 else None, 1, {
        '무엇': f'서버의 저장 자리가 {pct:.0f}% 찼습니다', '영향': '가득 차면 앱에 새 자료가 들어오지 않고 모든 자동 작업이 멈춥니다. 지금은 아직 돌고 있습니다.',
        '하는 중': '매시간 임시 파일을 지우고, 드라이브에 사본이 있는 것부터 서버에서 내리고 있습니다.', '하실 일': ASK.format('서버 자리 비워')}))
    return out + ai_watch.rows(hub, state, t)


def tick(rows, w, send=True):
    """w = 이어진 횟수 {열쇠: n}. 새로 고장이 된 것과 풀린 것을 알린다. 앱이 한꺼번에 여럿이면 한 통으로."""
    new, bad = [], 0
    for k, ok, need, f in rows:
        if ok is None:
            continue
        if ok:
            if send and k.startswith('app-') and 0 < w.get(k, 0) < need:
                gate.note(f"{f['무엇'].rsplit(' ', 2)[0]} 잠깐 안 열리다가 스스로 돌아옴")
            w.pop(k, None)
            continue
        w[k] = w.get(k, 0) + 1
        if w[k] >= need:
            new.append((k, f))
    down = {k for k, _ in new}
    if not send:
        return new
    A = [(k, f) for k, f in new if k.startswith('app-')]
    with gate.state() as s:
        if '_ai' not in w:      # 처음 볼 때 이미 막혀 있던 AI는 채팅에서 알려 드린 것이라 보내지 않고 적어만 둔다(12/31 20:3x). 풀리면 알린다
            for k, f in new:
                if k.startswith(ai_watch.PRE):
                    s['open'].setdefault(k, {'what': f['무엇'], 'at': gate.now().isoformat(timespec='seconds')})
            w['_ai'] = 1
        opened = set(s['open'])
        grouped = set(w.get('_many') or [])
    fresh = [(k, f) for k, f in A if k not in opened and k not in grouped]
    todo = [(k, f) for k, f in new if not k.startswith('app-')]
    if len(fresh) > MANY and 'apps' not in opened:
        names = [f['무엇'].replace(' 앱이 열리지 않습니다', '').replace('이 열리지 않습니다', '') for _, f in fresh]
        r = gate.outage('apps', {'무엇': f'앱 {len(fresh)}개가 한꺼번에 열리지 않습니다', '영향': '지금 못 들어가시는 앱: ' + ', '.join(names) + '\n저장된 자료가 지워진 것은 아닙니다.',
                                 '하는 중': '서버가 5분마다 다시 열어 보고 있습니다. 여럿이 함께 멈춘 것이라 앱 하나가 아니라 서버나 인터넷 길의 문제로 보입니다.', '하실 일': ASK.format('앱이 안 열려')})
        bad += r.startswith('실패')
        if r == 'ok':
            w['_many'] = [k for k, _ in fresh]
    else:
        todo += fresh
    for k, f in todo:
        bad += gate.outage(k, f).startswith('실패')
    okay = {k for k, ok, *_ in rows if ok}
    if w.get('_many') and set(w['_many']) <= okay and not gate.clear('apps').startswith('실패'):
        w.pop('_many')
    for k in opened & okay:
        bad += gate.clear(k).startswith('실패')
    return bad


def main():
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=['run'])
    p.add_argument('--dry', action='store_true', help='보내지 않고 본 것만 찍음')
    a = p.parse_args()
    state = gate.sdir()
    if not state:
        print('서버 상태 폴더가 없음')
        return 1
    conf = gate._load(os.path.join(HERE, 'outages.json'), None)
    rows = look(HUB, state, conf, gate.now())
    wp = os.path.join(state, 'outage_watch.json')
    w = gate._load(wp, {})
    r = tick(rows, dict(w) if a.dry else w, not a.dry)
    print(f"본 것 {len(rows)} · 정상 {sum(x[1] is True for x in rows)} · 아직 {sum(x[1] is None for x in rows)} · 안 됨 " + (', '.join(k for k, ok, *_ in rows if ok is False) or '없음'))
    if a.dry:
        return 0
    with open(wp + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(w, f, ensure_ascii=False)
    os.replace(wp + '.tmp', wp)
    return 1 if r else 0


if __name__ == '__main__':
    sys.exit(main())
