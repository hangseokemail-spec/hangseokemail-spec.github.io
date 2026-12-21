#!/usr/bin/env python3
"""feed-silicon — Silicon Data GPU 임대료·LLM 토큰 지출·RAM 지수를 하루 한 번 비공개 장부에 쌓기만 한다
(12/21 석스님 "3번은 하자" — 돈 안 들이고 매일 쌓기, 지표·브리프에는 넣지 않음).

원천: https://www.silicondata.com/products/silicon-index?gpu=b200 공개 페이지(키 없음, robots 허용).
     페이지 안 Next.js 자료에 지수 12개(H100·H200·A100·B200·B300·MI300X 네오클라우드, H100·A100 하이퍼스케일러,
     LLM 토큰 지출 SDLLMTK·오픈·독점, RAM GDDR6)가 각각 최근 30일치 날짜·가격으로 들어 있다 → 매일 받으면 끊김 없이 이어진다.
약관(/terms-of-use): 개인·비상업 내려받기는 허용, 서면 동의 없는 배포·복제는 금지 →
  · 값은 비공개 장부(seoks-ledger snap/silicon/)에만 둔다. 공개 허브·화면·편지·로그에 값을 쓰지 않는다(이 파일이 찍는 줄도 개수·날짜만).
  · 원본 HTML은 남기지 않고 뽑은 숫자만(고치지 않은 그대로).
  · 화면·지표에 쓰려면 회사 서면 동의가 먼저(core/../project-files 금융연계/silicondata-원천안.md).

만드는 것(장부):
  snap/silicon/raw/<KST 날짜>.json — 그날 받은 지수별 30일치 그대로
  snap/silicon/series.json        — 지수별 날짜→값을 합친 긴 줄(같은 날 값이 바뀌면 새 값, 바뀐 횟수 revised)

    python3 core/data/feed_silicon.py --ledger <seoks-ledger>
    python3 core/data/feed_silicon.py selftest
끝 코드 0 받음 · 1 못 받음(페이지·구조 바뀜). 표준 라이브러리만.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request

URL = 'https://www.silicondata.com/products/silicon-index?gpu=b200'
UA = 'Mozilla/5.0 (personal research; daily once)'
KST = dt.timezone(dt.timedelta(hours=9))
SER = re.compile(r'\{"key":"([^"]+)","group":"([^"]*)","name":"([^"]+)","ticker":(null|"[^"]*"),"model":(null|"[^"]*"),'
                 r'"unit":"([^"]*)".*?"points":(\[[^\]]*\])', re.S)


def fetch(url=URL, timeout=40):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'text/html'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def parse(html):
    s = html.replace('\\"', '"')
    out = {}
    for m in SER.finditer(s):
        k = m.group(1)
        if k in out:
            continue
        try:
            pts = json.loads(m.group(7))
        except ValueError:
            continue
        pts = [p for p in pts if isinstance(p, dict) and re.match(r'\d{4}-\d\d-\d\d$', str(p.get('date', ''))) and isinstance(p.get('price'), (int, float))]
        if not pts:
            continue
        t = m.group(4)
        out[k] = {'name': m.group(3), 'group': m.group(2), 'ticker': None if t == 'null' else t.strip('"'),
                  'unit': m.group(6), 'points': [[p['date'], p['price']] for p in pts]}
    return out


def merge(series, got, now):
    revised = 0
    for k, v in got.items():
        s = series.setdefault(k, {'name': v['name'], 'ticker': v['ticker'], 'unit': v['unit'], 'points': {}})
        s.update(name=v['name'], ticker=v['ticker'], unit=v['unit'])
        for d, p in v['points']:
            old = s['points'].get(d)
            if old is not None and old != p:
                revised += 1
            s['points'][d] = p
        s['points'] = dict(sorted(s['points'].items()))
        s['first'], s['last'] = next(iter(s['points'])), next(reversed(s['points']))
    return revised


def wjson(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def run(ledger, html=None):
    now = dt.datetime.now(KST)
    try:
        html = html if html is not None else fetch()
    except Exception as e:
        print(f'silicon: 못 받음 {type(e).__name__}')
        return 1
    got = parse(html)
    if len(got) < 4:
        print(f'silicon: 지수 {len(got)}개만 찾음 — 페이지 구조 바뀜(feed_silicon.py SER 확인)')
        return 1
    base = os.path.join(ledger, 'snap', 'silicon')
    wjson(os.path.join(base, 'raw', f'{now:%Y-%m-%d}.json'),
          {'at': now.isoformat(timespec='minutes'), 'src': URL, 'note': '개인·비상업 보관 — 배포 금지(Silicon Data 약관)', 'series': got})
    sp = os.path.join(base, 'series.json')
    try:
        S = json.load(open(sp, encoding='utf-8'))
    except (OSError, ValueError):
        S = {'about': 'Silicon Data 지수 일별 긴 줄 — 비공개, 배포 금지(약관). core/data/feed_silicon.py', 'series': {}}
    rev = merge(S['series'], got, now)
    S['updated'] = now.isoformat(timespec='minutes')
    S['n_days'] = max(len(v['points']) for v in S['series'].values())
    wjson(sp, S)
    print(f'silicon: 지수 {len(got)}개 받음 · 긴 줄 최대 {S["n_days"]}일 · 고쳐진 값 {rev}')   # 값은 찍지 않음
    return 0


def selftest():
    h = ('x {\\"key\\":\\"b200-neo\\",\\"group\\":\\"neo\\",\\"name\\":\\"B200 Index\\",\\"ticker\\":\\"SDB200RT\\",\\"model\\":\\"B200\\",'
         '\\"unit\\":\\"USD / GPU-hour\\",\\"decimals\\":2,\\"points\\":[{\\"date\\":\\"2026-12-19\\",\\"price\\":7.54},{\\"date\\":\\"2026-12-20\\",\\"price\\":7.5}]} y')
    g = parse(h)
    assert g['b200-neo']['ticker'] == 'SDB200RT' and g['b200-neo']['points'][-1] == ['2026-12-20', 7.5], g
    S = {}
    assert merge(S, g, None) == 0 and S['b200-neo']['last'] == '2026-12-20'
    g['b200-neo']['points'] = [['2026-12-20', 7.6], ['2026-12-21', 7.7]]
    assert merge(S, g, None) == 1 and len(S['b200-neo']['points']) == 3
    print('통과 3')
    return 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['selftest']:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    sys.exit(run(ap.parse_args().ledger))
