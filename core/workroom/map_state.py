#!/usr/bin/env python3
"""작업실 노선도 칸(map)을 화면 자료 점검(fresh_map.json)과 지금 도는 작업 기록(workroom/now)에서 만든다.

python3 map_state.py fresh_map.json [now 폴더] [--at 기준시각] > map.json
상태: run 도는 중, rest 켜져 있고 다음 시각을 기다림, late 늦음, bad 고장, off 일부러 쉼
늦음과 고장은 여기서 따로 계산하지 않고 fresh_map의 판정을 그대로 쓴다. 종목, 비중, 금액은 읽지도 쓰지도 않는다.
정거장 이름과 묶음을 바꿀 때는 STOPS만 고친다. 길은 장부 finance-map/map.json에서 고친다.
"""
import argparse, datetime as D, glob, json, os, re

KST = D.timezone(D.timedelta(hours=9))
STATE = {'정상': 'rest', '늦음': 'late', '고장': 'bad', '쉼': 'off', '모름': 'late'}
# 정거장: (이름표, 화면 이름, 그림, 도는 중에 보일 말, [(앱 이름, fresh_map의 id, 도는 중을 알아볼 작업 이름)])
# 꼭 다섯. 첫째가 가운데, 나머지는 왼쪽 위, 오른쪽 위, 왼쪽 아래, 오른쪽 아래 차례로 놓인다(디자인팀 12/29)
STOPS = [
    ('data', '재료', 'archive', '받는 중', [
        ('글로 읽는 자료', 's_text', 'nd-|share-news'), ('리포트', 's_rep', 'report-|digest-'), ('실적과 어닝콜', 's_earn', 'fh-earnings|yf-est|earnings-'), ('주가', 's_px', 'prices-|toss-|kis-'),
        ('금리와 심리', 's_mac', 'macro-|feed-macro'), ('큰손의 매매', 's_big', 'feed-sec')]),
    ('brief', '브리프', 'write', '쓰는 중', [('브리프', 'brief', 'brief-|fresh-gate-brief')]),
    ('radar', '실적 레이더', 'research', '계산 중', [('실적 레이더', 'radar', 'radar-')]),
    ('top100', '기업 TOP100', 'desk', '계산 중', [('기업 TOP100', 'top100', 'top100-')]),
    ('wealth', '자산관리', 'broadcast', '계산 중', [('자산관리', None, None)]),   # 아직 만들지 않은 앱은 번호가 없다. 만들면 fresh_map의 id를 적는다
]
# 길 목록의 원본은 장부 finance-map/map.json 하나다. 노선도 앱(/map/)이 읽는 out.json의 frame을 여기서도 그대로 읽는다.
# 아래 둘은 out.json을 못 읽을 때만 쓰는 대비이고, 원본과 어긋나면 core/map/build.py가 고칠 일로 남긴다
USES = {'brief': ('s_text', 's_rep', 's_px', 's_mac'), 'radar': ('s_earn',), 'top100': ('s_rep', 's_earn', 's_px')}
NEXT = [('brief', 'radar'), ('brief', 'top100'), ('radar', 'wealth'), ('top100', 'wealth')]   # 정했지만 아직 코드로 잇지 않은 길


def links(state, frame=None):
    """길마다의 상태 [보내는 곳, 받는 곳, on|late|bad|no]. state는 fresh_map의 판정(정상, 늦음, 고장, 쉼, 모름) 그대로.
    길 하나의 셈은 노선도 앱 map.js의 ways4와 같다(test_map_state.py가 견준다). 한 앱이 재료를 여럿 받으면 가장 나쁜 것을 보인다"""
    ids = [s[0] for s in STOPS]
    if frame and frame.get('on') and frame.get('ways'):
        uses, nxt = {}, [tuple(x) for x in frame.get('next') or []]
        for w in frame['ways']:
            uses.setdefault(w['t'], []).append(w['f'])
        uses = {a: uses[a] for a in ids if a in uses}
    else:
        uses, nxt = USES, NEXT
    dead, out = lambda i: state.get(i, '모름') in ('쉼', '모름'), []
    for app, mats in uses.items():
        v = ['no' if dead(i) or dead(app) else {'고장': 'bad', '늦음': 'late'}.get(state[i], 'on') for i in mats]
        out.append(['data', app, next(c for c in ('bad', 'late', 'on', 'no') if c in v)])
    return out + [[a, b, 'no'] for a, b in nxt if a in ids and b in ids]


def running(folder):
    """workroom/now/<작업>.json 가운데 phase가 run인 작업 이름."""
    out = []
    for p in glob.glob(os.path.join(folder or '', '*.json')) if folder else []:
        try:
            if json.load(open(p, encoding='utf-8')).get('phase') == 'run':
                out.append(os.path.basename(p)[:-5])
        except (OSError, ValueError, AttributeError):
            continue   # 쓰는 도중의 파일은 다음 바퀴에 읽는다
    return out


def build(fresh, run, now, frame=None):
    F, stops = {x['id']: x for x in fresh['items']}, []
    for sid, name, pic, ing, apps in STOPS:
        A = []
        for an, fid, pat in apps:
            if fid is None:
                A.append({'name': an, 's': 'off', 'last': None, 'next': None, 'say': '아직 만들지 않음'})
                continue
            f = F.get(fid)
            if not f:
                continue
            st = 'run' if any(re.match(f'(?:{pat})', j) for j in run) else STATE.get(f['state'], 'late')
            A.append({'name': an, 's': st, 'last': f.get('ran'), 'next': f.get('next') if f.get('next') and D.datetime.fromisoformat(f['next']) > now else None})
        stops.append({'id': sid, 'name': name, 'pic': pic, 'ing': ing, 'apps': A})
    return {'built': now.isoformat(timespec='minutes'), 'live': now - D.datetime.fromisoformat(fresh['at']) < D.timedelta(minutes=90), 'map_last': fresh['at'], 'stops': stops, 'links': links({i: x['state'] for i, x in F.items()}, frame)}


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('fresh'), a.add_argument('now', nargs='?'), a.add_argument('--at'), a.add_argument('--out', help='노선도 out.json')
    a = a.parse_args()
    now = D.datetime.fromisoformat(a.at) if a.at else D.datetime.now(KST)
    print(json.dumps(build(json.load(open(a.fresh, encoding='utf-8')), running(a.now), now, json.load(open(a.out, encoding='utf-8')).get('frame') if a.out else None), ensure_ascii=False, indent=1))
