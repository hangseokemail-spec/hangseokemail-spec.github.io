#!/usr/bin/env python3
"""네이버 검색 API(뉴스·블로그) 읽는 함수 + 하루·월 사용량 계수기 (O-hq-네이버검색, 2026-12-02).

선생님 결정(12/2 18:54, "절대 이 한도 근처로 가지마"):
- 공식 한도(하루 25,000 · 월 775,000) 근처에 가지 않는다. 본부 상한 = 하루 1,000에서 멈춤(500에서 경고), 월 15,000에서 멈춤.
- 상한에 닿으면 그날은 더 부르지 않고 None을 돌려준다 — 부르는 쪽은 기존 수집 길(네이버 금융 긁기 등)로 돌아간다.
- 실패해도 같은 질의 재호출은 1번까지(재시도로 한도를 갉아먹지 않는다). 재호출도 1회로 센다.
- 셈은 서버 한 곳(공동 데이터 풀 장부 <root>/usage/naver.json)에서만 — 앱은 직접 부르지 않고 이 함수만 쓴다.
- 앱별 하루 예산(APP_BUDGET) 합은 1,000을 넘지 않는다. 앱을 새로 붙일 때는 여기 숫자를 먼저 정한다.

    import sys; sys.path.insert(0, '<허브>/core/data'); import naver
    items = naver.search('반도체 수출', kind='news', app='paper', display=20)   # 상한·예산이면 None
    naver.usage()                                                              # 오늘·이달 개수

비밀값: NAVER_CLIENT_ID · NAVER_CLIENT_SECRET(서버 환경 변수, 값은 어디에도 쓰지 않는다).
허브 core/data/feeds/status.json 'naver' 줄에는 개수만 남긴다(질의어·결과 없음).
손으로: python3 core/data/naver.py usage | selftest
"""
import datetime as dt
import fcntl
import json
import os
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import feed      # noqa: E402
import ledger    # noqa: E402

DAY_STOP, DAY_WARN, MONTH_STOP = 1000, 500, 15000
OFFICIAL = {'day': 25000, 'month': 775000}
# 앱별 하루 질의 예산(합 ≤ DAY_STOP). 첫 쓰임 Paper·Bridge 아침 한국어 뉴스(12/2 주문).
APP_BUDGET = {'paper': 400, 'bridge': 300, 'keyhealth': 2, 'hq': 98}
# 'dangol'(단골집 블로그 후기 글 수, feed_tmdb.py)은 예산 0 — 선생님이 몫을 정하기 전에는 부르지 않음(12/3 15:40)
assert sum(APP_BUDGET.values()) <= DAY_STOP
# 12/2 19:02 정정: 키는 NAVER API HUB(네이버 클라우드 플랫폼) 발급분 — 옛 openapi.naver.com 주소·X-Naver-Client-* 헤더는 통하지 않음
URL = {'news': 'https://naverapihub.apigw.ntruss.com/search/v1/news', 'blog': 'https://naverapihub.apigw.ntruss.com/search/v1/blog'}
KEY_LEN = {'NAVER_CLIENT_ID': 10, 'NAVER_CLIENT_SECRET': 40}   # 정상 길이(옛 20/10 아님) — keyhealth 길이 검사 기준


def headers(cid, sec):
    return {'X-NCP-APIGW-API-KEY-ID': cid, 'X-NCP-APIGW-API-KEY': sec, 'User-Agent': 'seoks-naver/1.0'}


def key_shape():
    """값은 안 찍고 길이만 본다. 맞으면 None, 틀리면 '길이 …' 한 줄."""
    bad = []
    for k, n in KEY_LEN.items():
        got = len(os.environ.get(k, '').strip())
        if got != n:
            bad.append(f'{k} 길이 {got}자(정상 {n}자)')
    return ' · '.join(bad) or None


def _path():
    return os.path.join(ledger.root(), 'usage', 'naver.json')


def _today():
    return feed.now().strftime('%Y-%m-%d')


def _load(f):
    try:
        f.seek(0)
        d = json.loads(f.read() or '{}')
    except ValueError:
        d = {}
    day, month = _today(), _today()[:7]
    if d.get('day') != day:
        d.update(day=day, day_count=0, apps={}, warned=False)
    if d.get('month') != month:
        d.update(month=month, month_count=0)
    return d


def _take(app):
    """한 번 부를 몫을 잡는다. 됐으면 (True, 상태), 상한·예산이면 (False, 이유). 파일 잠금으로 동시 실행도 한 장부."""
    p = _path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a+', encoding='utf-8') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        d = _load(f)
        why = None
        if d['day_count'] >= DAY_STOP:
            why = f'하루 상한 {DAY_STOP}'
        elif d['month_count'] >= MONTH_STOP:
            why = f'월 상한 {MONTH_STOP}'
        elif d['apps'].get(app, 0) >= APP_BUDGET.get(app, 0):
            why = f'{app} 하루 예산 {APP_BUDGET.get(app, 0)}'
        if not why:
            d['day_count'] += 1
            d['month_count'] += 1
            d['apps'][app] = d['apps'].get(app, 0) + 1
        warn = d['day_count'] >= DAY_WARN and not d.get('warned')
        if warn:
            d['warned'] = True
        f.seek(0)
        f.truncate()
        f.write(json.dumps(d, ensure_ascii=False, indent=1))
    if warn:
        print(f'네이버 검색 경고: 오늘 {d["day_count"]}회 — 경고선 {DAY_WARN}', file=sys.stderr)
    return (why is None), (why or d)


def usage():
    p = _path()
    if not os.path.exists(p):
        return {'day': _today(), 'day_count': 0, 'month': _today()[:7], 'month_count': 0, 'apps': {}}
    with open(p, 'r', encoding='utf-8') as f:
        return _load(f)


def _report(stopped=None, error=None):
    u = usage()
    kw = dict(day_count=u['day_count'], month_count=u['month_count'], apps=u.get('apps', {}),
              day_stop=DAY_STOP, day_warn=DAY_WARN, month_stop=MONTH_STOP)
    if stopped:
        kw['stopped'] = stopped
    if error:
        kw['error_sample'] = [error]
    try:
        feed.report('naver', error is None, **kw)
    except OSError:
        pass


def search(query, kind='news', app='hq', display=20, start=1, sort='date'):
    """네이버 검색 결과 items(list). 상한·예산·키 없음이면 None — 부르는 쪽은 기존 길로 돌아간다."""
    cid, sec = os.environ.get('NAVER_CLIENT_ID', '').strip(), os.environ.get('NAVER_CLIENT_SECRET', '').strip()
    if not cid or not sec or kind not in URL:
        return None
    url = URL[kind] + '?' + urllib.parse.urlencode({'query': query, 'display': min(int(display), 100), 'start': start, 'sort': sort})
    hdr = headers(cid, sec)
    err = None
    for attempt in range(2):                    # 첫 호출 + 재호출 1번까지, 둘 다 센다
        ok, st = _take(app)
        if not ok:
            _report(stopped=st)
            return None
        try:
            doc = feed.get(url, headers=hdr, tries=1, timeout=20)
            _report()
            return doc.get('items', [])
        except RuntimeError as e:
            err = str(e).split(' · ')[0]
            if 'HTTP 4' in err:   # 키 거부·잘못된 질의·429(하루 한도 초과)는 다시 부르지 않음
                break
    _report(error=f'{kind}: {err}')
    return None


def search_total(query, kind='blog', app='hq'):
    """검색 결과 '전체 글 수'(total) 하나만 — display=1, 한 번 = 1회로 셈. 상한·예산·키 없음이면 None."""
    cid, sec = os.environ.get('NAVER_CLIENT_ID', '').strip(), os.environ.get('NAVER_CLIENT_SECRET', '').strip()
    if not cid or not sec or kind not in URL:
        return None
    ok, st = _take(app)
    if not ok:
        _report(stopped=st)
        return None
    url = URL[kind] + '?' + urllib.parse.urlencode({'query': query, 'display': 1, 'sort': 'sim'})
    try:
        doc = feed.get(url, headers=headers(cid, sec), tries=1, timeout=20)
    except RuntimeError as e:
        _report(error=f'{kind}: ' + str(e).split(' · ')[0])
        return None
    _report()
    return doc.get('total')


def _selftest():
    import tempfile
    os.environ['SEOKS_DATA_DIR'] = tempfile.mkdtemp()
    for _ in range(APP_BUDGET['keyhealth']):
        assert _take('keyhealth')[0]
    ok, why = _take('keyhealth')
    assert not ok and '예산' in why, why
    u = usage()
    assert u['day_count'] == 2 and u['month_count'] == 2, u
    print('selftest 통과 — 예산 합', sum(APP_BUDGET.values()), '/', DAY_STOP)


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'usage'
    if cmd == 'selftest':
        _selftest()
    else:
        print(json.dumps(usage(), ensure_ascii=False, indent=1))
