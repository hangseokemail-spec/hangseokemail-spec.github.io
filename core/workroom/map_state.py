#!/usr/bin/env python3
"""작업실 노선도 칸(map)을 화면 자료 점검(fresh_map.json)과 지금 도는 작업 기록(workroom/now)에서 만든다.

python3 map_state.py fresh_map.json [now 폴더] [--at 기준시각] > map.json
상태: run 도는 중, rest 켜져 있고 다음 시각을 기다림, late 늦음, bad 고장, off 일부러 쉼
늦음과 고장은 여기서 따로 계산하지 않고 fresh_map의 판정을 그대로 쓴다. 종목, 비중, 금액은 읽지도 쓰지도 않는다.
정거장 이름과 묶음을 바꿀 때는 STOPS와 LINKS만 고친다.
"""
import argparse, datetime as D, glob, json, os, re

KST = D.timezone(D.timedelta(hours=9))
STATE = {'정상': 'rest', '늦음': 'late', '고장': 'bad', '쉼': 'off', '모름': 'late'}
# 정거장: (이름표, 화면 이름, 그림, [(앱 이름, fresh_map의 id, 도는 중을 알아볼 작업 이름)])
# 12/29: 새 틀의 네 앱과 그 재료만 둔다. 자리 이름표(data, view, news, acct)는 화면이 쓰는 것이라 그대로다
STOPS = [
    ('data', '자료 창고', 'archive', [
        ('글', 's_text', 'nd-|share-news'), ('리포트', 's_rep', 'report-|digest-'), ('실적', 's_earn', 'fh-earnings|yf-est|earnings-'), ('시세', 's_px', 'prices-|toss-|kis-'),
        ('금리와 물가', 's_mac', 'macro-|feed-macro'), ('공시', 's_big', 'feed-sec')]),
    ('news', '신문사', 'write', [('신문', 'brief', 'brief-|fresh-gate-brief')]),
    ('view', '기업 분석실', 'desk', [('실적 레이더', 'radar', 'radar-'), ('TOP100', 'top100', 'top100-')]),
    ('acct', '자산관리', 'broadcast', [('자산관리', None, None)]),   # 아직 만들지 않은 앱은 번호가 없다
]
LINKS = [('data', 'news'), ('data', 'view'), ('news', 'view'), ('view', 'acct')]
# 옛 앱까지 보이던 것. 되돌리려면 이 둘을 STOPS와 LINKS로 쓴다
OLD_STOPS = [
    ('data', '자료 창고', 'archive', [
        ('시세', 's_px', 'prices-|toss-|kis-'), ('금리와 물가', 's_mac', 'macro-|feed-macro'), ('공시와 뉴스', 's_big', 'feed-sec|alpaca-news'),
        ('실적', 's_earn', 'fh-earnings|yf-est|earnings-'), ('리포트', 's_rep', 'report-sync|digest-'), ('리서치', 'research', 'research-hub'), ('ETF', 'etf', 'etf-')]),
    ('view', '분석실', 'desk', [
        ('시장국면', 'regime', 'regime-'), ('실적 레이더', 'radar', 'radar-'), ('TOP100', 'top100', 'top100-'), ('저울', 'fund', 'fund-daily'), ('타점', 'ta', 'ta-build'),
        ('차트', 'chart', 'chart-'), ('대세', 'stance', 'stance-watch'), ('판단 기준', 'criteria', 'criteria-judge')]),
    ('news', '신문사', 'write', [('새 브리프', 'brief', 'brief-|fresh-gate-brief'), ('석코노미', 'seoko', 'seokonomy-')]),
    ('acct', '알림과 계좌', 'broadcast', [('석스 콜', 'pb', 'pb-'), ('추천 포트', 'ports', 'wealth-ports'), ('계좌별 추천', 'acct', 'wealth-acct'), ('매매 알림', 'alert', 'wealth-trigger')]),
]
OLD_LINKS = [('data', 'news'), ('data', 'view'), ('view', 'news'), ('view', 'acct')]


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


def build(fresh, run, now):
    F, stops = {x['id']: x for x in fresh['items']}, []
    for sid, name, pic, apps in STOPS:
        A = []
        for an, fid, pat in apps:
            if fid is None:
                A.append({'name': an, 's': 'off', 'last': None, 'next': None, 'say': '아직 만들지 않음'})
                continue
            f = F.get(fid)
            if not f:
                continue
            st = 'run' if any(re.match(f'(?:{pat})', j) for j in run) else STATE.get(f['state'], 'late')
            A.append({'name': an, 's': st, 'last': f.get('ran'), 'next': f.get('next')})
        stops.append({'id': sid, 'name': name, 'pic': pic, 'apps': A})
    return {'built': now.isoformat(timespec='minutes'), 'live': now - D.datetime.fromisoformat(fresh['at']) < D.timedelta(minutes=90), 'map_last': fresh['at'], 'stops': stops, 'links': LINKS}


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('fresh'), a.add_argument('now', nargs='?'), a.add_argument('--at')
    a = a.parse_args()
    now = D.datetime.fromisoformat(a.at) if a.at else D.datetime.now(KST)
    print(json.dumps(build(json.load(open(a.fresh, encoding='utf-8')), running(a.now), now), ensure_ascii=False, indent=1))
