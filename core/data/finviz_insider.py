#!/usr/bin/env python3
"""Finviz 내부자 거래(시장 전체) → 공동 데이터 풀 — O-hq-내부자매수(2026-12-09 석스님 "매도보다는 매수가 잘 맞는 거 같으니까
매수에 좀 더 가점 주고 적용할 수 있는 거 바로 진행하자").

  python3 core/data/finviz_insider.py collect --hub .   # 매수(tc=1)·매도(tc=2) 최신 목록 → 누적 장부 + 신호
  python3 core/data/finviz_insider.py signal --hub .    # 장부만으로 신호 다시 계산(받지 않음)

만드는 파일
  core/data/fv_insider.json    누적 장부(최근 60일 거래, SEC 원문 주소로 중복 제거) — 매수 전부, 매도는 10만 달러 이상만
  core/data/insider_signal.json 종목별 30일 내부자 점수(매수 가중) — 앱은 이 파일만 읽는다

점수(사전등록 — 바꿀 때는 core/factors/candidates.md I1 줄과 결정 줄을 먼저 고친다)
  한 건 점수 = 직책 가중 × min(log10(금액/1만 달러), 3)   (1만 달러 미만 0)
  직책 가중: CEO·CFO·사장·회장 1.5 / 그 밖 임원·이사 1.0 / 10% 대주주 0.6
  매수 점수 = 30일 장내 매수 합 + 집단 매수 가점(서로 다른 매수자 2명 +1.5, 3명 이상 +3)
  매도 점수 = 30일 장내 매도 합 × 0.25   (매도는 세금·계획 매도가 많아 신호가 약함 — 매수를 4배 무겁게)
  내부자 점수 = 매수 점수 − 매도 점수
  표시: cluster(매수자 2명+) · top_buy(CEO·CFO 25만 달러+ 매수) · small(시총 3억 달러 미만 — 잡음 주의)

원칙: 서버가 한 번만 받아 풀에 넣는다(앱이 Finviz를 직접 부르지 않음). 그림자(mode: shadow) — 화면 표시는 각 앱이
'참고'로, 점수 반영은 팩터 순환 시험(I1)을 통과한 뒤. FINVIZ_AUTH(또는 FINVIZ_KEY·FINVIZ_API_KEY)가 있으면
elite 주소로 받고, 없으면 공개 쪽. 받기에 실패하면 장부를 건드리지 않고 정상 종료. 표준 라이브러리만.
"""
import argparse
import datetime as dt
import html as htmlmod
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'
KEEP_DAYS = 60
WIN_DAYS = 30
SELL_MIN_USD = 100_000
SELL_W = 0.25
CLUSTER = {2: 1.5, 3: 3.0}
TOP_ROLES = ('ceo', 'cfo', 'president', 'chairman', 'chief executive', 'chief financial')


def now_kst():
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)


def auth():
    for n in ('FINVIZ_AUTH', 'FINVIZ_KEY', 'FINVIZ_API_KEY'):
        v = (os.environ.get(n) or '').strip()
        if v:
            m = re.search(r'auth=([^&\s]+)', v)
            return m.group(1) if m else v
    return ''


def fetch(tc):
    tok = auth()
    urls = []
    if tok:
        urls.append('https://elite.finviz.com/insidertrading?tc=%d&auth=%s' % (tc, urllib.parse.quote(tok)))
    urls.append('https://finviz.com/insidertrading?tc=%d' % tc)
    last = None
    for u in urls:
        for attempt in range(2):
            try:
                req = urllib.request.Request(u, headers={'User-Agent': UA, 'Accept': 'text/html'})
                with urllib.request.urlopen(req, timeout=40) as r:
                    body = r.read().decode('utf-8', 'replace')
                rows = parse(body)
                if rows:
                    return rows, ('elite' if 'elite.' in u else 'public')
                last = 'rows 0'
            except Exception as e:  # noqa: BLE001
                last = '%s' % e
            time.sleep(3)
    raise RuntimeError('finviz tc=%d 받기 실패: %s' % (tc, last))


TD = re.compile(r'<td\b([^>]*)>(.*?)</td>', re.S)
TAG = re.compile(r'<[^>]+>')


def txt(s):
    return htmlmod.unescape(TAG.sub('', s)).strip()


def num(s):
    s = s.replace(',', '').strip()
    try:
        return float(s)
    except ValueError:
        return None


def mcap(s):
    m = re.match(r'([\d.]+)\s*([KMBT]?)', s or '')
    if not m:
        return None
    mult = {'': 1, 'K': 1e3, 'M': 1e6, 'B': 1e9, 'T': 1e12}[m.group(2)]
    return float(m.group(1)) * mult


def tdate(s, ref):
    """"Nov 05 '26" → 2026-11-05"""
    try:
        return dt.datetime.strptime(s.replace("'", ''), '%b %d %y').date().isoformat()
    except ValueError:
        return None


def parse(body):
    out = []
    for chunk in re.split(r'<tr\b', body)[1:]:
        if 'insider-row' not in chunk[:200]:
            continue
        cells = TD.findall(chunk.split('</tr>')[0])
        if len(cells) < 10:
            continue
        attrs0 = cells[0][0]
        tk = re.search(r'data-boxover-ticker="([^"]+)"', attrs0)
        if not tk:
            continue
        mc = re.search(r'data-boxover-value="([^"]*)"', attrs0)
        ind = re.search(r'data-boxover-industry="([^"]*)"', attrs0)
        link = re.search(r'href="([^"]*sec\.gov[^"]*)"', cells[9][1])
        out.append({
            't': tk.group(1).strip().upper(),
            'who': txt(cells[1][1]),
            'role': txt(cells[2][1]),
            'd': tdate(txt(cells[3][1]), None),
            'tx': txt(cells[4][1]),
            'px': num(txt(cells[5][1])),
            'sh': num(txt(cells[6][1])),
            'usd': num(txt(cells[7][1])),
            'own': num(txt(cells[8][1])),
            'filed': txt(cells[9][1]),
            'sec': link.group(1) if link else '',
            'mcap': mcap(mc.group(1)) if mc else None,
            'ind': htmlmod.unescape(ind.group(1)) if ind else '',
        })
    return out


def role_w(role):
    r = (role or '').lower()
    if any(k in r for k in TOP_ROLES):
        return 1.5
    if '10%' in r and not any(k in r for k in ('director', 'officer', 'vp', 'chief', 'coo', 'cto')):
        return 0.6
    return 1.0


def pts(row):
    v = row.get('usd') or 0
    if v < 10_000:
        return 0.0
    return role_w(row.get('role')) * min(math.log10(v / 10_000), 3.0)


def load(path, default):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return default


def save(path, obj):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
    os.replace(tmp, path)


COLS = ['t', 'who', 'role', 'd', 'tx', 'px', 'sh', 'usd', 'own', 'filed', 'sec', 'mcap', 'ind']


def merge(ledger, rows, today):
    have = {r[10] or '|'.join(map(str, r[:5])) for r in ledger.get('rows', [])}
    keep = list(ledger.get('rows', []))
    added = 0
    for r in rows:
        if r['tx'] not in ('Buy', 'Sale') or not r['d']:
            continue
        if r['tx'] == 'Sale' and (r['usd'] or 0) < SELL_MIN_USD:
            continue
        k = r['sec'] or '|'.join(map(str, [r[c] for c in COLS[:5]]))
        if k in have:
            continue
        have.add(k)
        keep.append([r[c] for c in COLS])
        added += 1
    cut = (today - dt.timedelta(days=KEEP_DAYS)).isoformat()
    keep = [r for r in keep if (r[3] or '') >= cut]
    keep.sort(key=lambda r: (r[3] or '', r[0]), reverse=True)
    return keep, added


def signal(rows, today):
    cut = (today - dt.timedelta(days=WIN_DAYS)).isoformat()
    by = {}
    for r in rows:
        if (r[3] or '') < cut:
            continue
        d = dict(zip(COLS, r))
        s = by.setdefault(d['t'], {'buy_n': 0, 'buy_usd': 0.0, 'buyers': set(), 'sell_n': 0, 'sell_usd': 0.0,
                                   'buy_pts': 0.0, 'sell_pts': 0.0, 'top_buy': False, 'mcap': d['mcap'], 'ind': d['ind'],
                                   'last': d['d'], 'recent': []})
        if d['tx'] == 'Buy':
            s['buy_n'] += 1
            s['buy_usd'] += d['usd'] or 0
            s['buyers'].add(d['who'])
            s['buy_pts'] += pts(d)
            if role_w(d['role']) == 1.5 and (d['usd'] or 0) >= 250_000:
                s['top_buy'] = True
        else:
            s['sell_n'] += 1
            s['sell_usd'] += d['usd'] or 0
            s['sell_pts'] += pts(d) * SELL_W
        s['last'] = max(s['last'] or '', d['d'] or '')
        if len(s['recent']) < 5:
            s['recent'].append([d['d'], d['who'], d['role'], 'B' if d['tx'] == 'Buy' else 'S', d['usd']])
    out = {}
    for t, s in by.items():
        nb = len(s['buyers'])
        bonus = CLUSTER[3] if nb >= 3 else CLUSTER.get(nb, 0.0)
        score = s['buy_pts'] + bonus - s['sell_pts']
        out[t] = {
            'score': round(score, 2), 'buy_pts': round(s['buy_pts'] + bonus, 2), 'sell_pts': round(s['sell_pts'], 2),
            'buy_n': s['buy_n'], 'buyers': nb, 'buy_usd': round(s['buy_usd']), 'sell_n': s['sell_n'],
            'sell_usd': round(s['sell_usd']), 'cluster': nb >= 2, 'top_buy': s['top_buy'],
            'small': bool(s['mcap'] and s['mcap'] < 3e8), 'mcap': s['mcap'], 'ind': s['ind'], 'last': s['last'],
            'recent': s['recent'],
        }
    return out


def write_signal(hub, ledger, today):
    sig = signal(ledger.get('rows', []), today)
    fh = load(os.path.join(hub, 'core/data/fh_insider.json'), {}).get('data', {})
    for t, f in fh.items():  # TOP100은 Finnhub 90일 요약을 곁에 붙여 교차 확인(점수엔 안 씀)
        if t in sig:
            sig[t]['fh90'] = {k: f.get(k) for k in ('buy_n', 'buy_usd', 'sell_n', 'sell_usd')}
    picks = sorted((t for t, s in sig.items() if s['score'] >= 3 and not s['small']),
                   key=lambda t: -sig[t]['score'])
    obj = {
        'at': now_kst().strftime('%Y-%m-%d %H:%M KST'), 'source': 'Finviz 내부자 거래(SEC Form 4)',
        'order': 'O-hq-내부자매수', 'mode': 'shadow', 'window_days': WIN_DAYS,
        'rule': '한 건=직책가중×min(log10(금액/1만$),3) · 매수 합+집단가점(2명 1.5·3명+ 3) − 매도 합×0.25 · '
                '직책 CEO·CFO·사장·회장 1.5/임원·이사 1.0/10%대주주 0.6 — 사전등록 core/factors/candidates.md I1',
        'note': '그림자 — 앱 화면엔 "참고"로만, 점수 반영은 I1 시험 통과 뒤. small=시총 3억$ 미만(잡음 주의)',
        'picks': picks[:40], 'count': len(sig), 'data': sig,
    }
    save(os.path.join(hub, 'core/data/insider_signal.json'), obj)
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['collect', 'signal'])
    ap.add_argument('--hub', default='.')
    a = ap.parse_args()
    today = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=5)).date()
    lpath = os.path.join(a.hub, 'core/data/fv_insider.json')
    ledger = load(lpath, {'rows': []})
    if a.cmd == 'collect':
        got, srcs = [], []
        for tc in (1, 2):
            try:
                rows, src = fetch(tc)
                got += rows
                srcs.append('%s:%d' % (src, len(rows)))
            except Exception as e:  # noqa: BLE001
                print(e, file=sys.stderr)
            time.sleep(2)
        if not got:
            print('받은 것 없음 — 장부 그대로, 건너뜀')
            return 0
        rows, added = merge(ledger, got, today)
        ledger = {'at': now_kst().strftime('%Y-%m-%d %H:%M KST'), 'source': 'Finviz insidertrading(tc=1 매수·tc=2 매도)',
                  'got': srcs, 'keep_days': KEEP_DAYS, 'sell_min_usd': SELL_MIN_USD, 'cols': COLS,
                  'order': 'O-hq-내부자매수', 'rows': rows}
        save(lpath, ledger)
        print('받음 %s · 새 거래 %d · 장부 %d건' % (' '.join(srcs), added, len(rows)))
    obj = write_signal(a.hub, ledger, today)
    print('신호 %d종목 · 점수 3+ (소형 제외) %d: %s' % (obj['count'], len(obj['picks']), ' '.join(obj['picks'][:12])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
