#!/usr/bin/env python3
"""자산관리사 — ETF 속 실제 노출 수집 (일감 20261211-1125, 서버 코드 토큰 0, 주 1회).

  python3 core/wealth/etf_look.py run --ledger <seoks-ledger> [--dry]

장부 보유 중 ETF(표 SRC에 있는 것)와 최신 판단의 추천에 든 미국 ETF(12/11 — 브리프 Port 탭·추천 카드에서 누르면 속을 보여 줌)의
구성 종목·비중(상위)을 받아 장부 wealth/etf_look.json 에 둔다. 공동 풀 us_profile의 한 줄 설명(about·desc)도 붙인다.
- 이 파일에는 ETF마다 '공개된 구성 종목'만 들어간다. 보유 수량·비중·계좌는 쓰지 않는다
  (개별 보유와 합친 실제 노출은 화면이 거울 `etf_look`과 자기 보유로 그 자리에서 계산 — wealth/panels.js).
- 원천 순서(ETF마다 표 SRC): ① 운용사 공개 보유 파일(live) ② 안 열리면 같은 지수를 따르는 미국 ETF로 '어림'(proxy, src='어림').
  미국 ETF는 운용사 파일(Invesco·iShares·VanEck)이 봇 차단이라 stockanalysis.com 보유 표(상위 25 + 나라 배분)를 쓴다.
- 국내 운용사는 Cloudflare 429를 쉽게 내므로 호출 사이 3초, 429면 그 ETF는 어림으로 넘어간다(다음 주에 다시).
- 시세·금액은 쓰지 않는다. 비중(%)은 ETF 안 비중이다.
"""
import argparse
import datetime as dt
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
KST = dt.timezone(dt.timedelta(hours=9))
GAP = 3.0  # 국내 사이트 호출 간격(초)

# 표: 장부 티커 → 원천. kind: us(stockanalysis) | kodex | koact | tiger. proxy = 안 열릴 때 같은 지수를 따르는 미국 ETF.
SRC = {
    'QQQM': {'kind': 'us', 'sym': 'qqqm'},
    'SMH': {'kind': 'us', 'sym': 'smh'},
    'SOXX': {'kind': 'us', 'sym': 'soxx'},
    '379800': {'kind': 'kodex', 'ksd': None, 'proxy': 'voo', 'idx': 'S&P500'},
    '379810': {'kind': 'kodex', 'ksd': None, 'proxy': 'qqqm', 'idx': '나스닥100'},
    '390390': {'kind': 'kodex', 'ksd': None, 'proxy': 'soxx', 'idx': '미국 반도체(MV)'},
    '381180': {'kind': 'tiger', 'proxy': 'soxx', 'idx': '필라델피아 반도체'},
    '418670': {'kind': 'tiger', 'proxy': 'cibr', 'idx': '글로벌 AI 사이버보안'},
    '0271B0': {'kind': 'tiger', 'proxy': None, 'idx': '글로벌 LLM 액티브'},
    '0104H0': {'kind': 'koact', 'fid': '2ETFS3', 'proxy': None, 'idx': '미국 나스닥·채권 혼합 액티브'},
}
CODE = re.compile(r'^[0-9A-Z]{6}$')


def now():
    return dt.datetime.now(KST).strftime('%Y-%m-%dT%H:%M+09:00')


def http(url, data=None, headers=None, timeout=40):
    h = dict(UA)
    h.update(headers or {})
    body = urllib.parse.urlencode(data).encode() if isinstance(data, dict) else data
    with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=h), timeout=timeout) as r:
        return r.read()


def fnum(x):
    s = str(x if x is not None else '').replace(',', '').replace('%', '').strip()
    try:
        return float(s)
    except ValueError:
        return None


def isin(code):
    """6자리 단축코드 → KR ISIN(Luhn)."""
    s = 'KR7' + code + '00'
    d = ''.join(str(int(c, 36)) for c in s)
    t = 0
    for i, c in enumerate(reversed(d)):
        n = int(c) * (2 if i % 2 == 0 else 1)
        t += n - 9 if n > 9 else n
    return s + str((10 - t % 10) % 10)


def tkey(code):
    m = re.match(r'^([A-Z0-9.\-/]+) (US|UW|UN|UQ|UA|UR|UP|UV)( EQUITY)?$', re.sub(r'\s+', ' ', str(code or '').strip()), re.I)
    return m.group(1).upper().replace('/', '.') if m else str(code or '').strip()


# ── 미국 ETF: stockanalysis 보유 표 ────────────────────────────
def fetch_us(sym):
    html = http('https://stockanalysis.com/etf/%s/holdings/' % sym).decode('utf-8', 'replace')
    m = re.search(r'holdingsTable:\{.*?rows:\[(.*?)\]\]', html, re.S)
    if not m:
        raise ValueError('보유 표 없음')
    rows = []
    for k, n, w in re.findall(r'\["\$?([^"]+)","((?:[^"\\]|\\.)*)",([\d.\-]+)', m.group(1) + ']'):
        rows.append({'k': k.replace('/', '.'), 'n': n.replace('\\"', '"'), 'w': float(w)})
    cnt = re.search(r'infoTable:\{count:(\d+)', html)
    nation = [{'n': a, 'w': float(b)} for a, b in re.findall(r'countries:\[(?:.*?)\]', html, re.S)[:0]]
    cm = re.search(r'countries:\[(.*?)\]', html, re.S)
    if cm:
        nation = [{'n': a, 'w': float(b)} for a, b in re.findall(r'\{name:"([^"]+)",y:([\d.]+)\}', cm.group(1))]
    sm = re.search(r'sectors:\[(.*?)\]', html, re.S)
    sector = [{'n': a, 'w': float(b)} for a, b in re.findall(r'\{name:"([^"]+)",y:([\d.]+)\}', sm.group(1))] if sm else []
    tm = re.search(r'<title>([^<]+)</title>', html)
    title = re.sub(r'\s*(Holdings.*|\|.*)$', '', tm.group(1)).strip() if tm else ''   # 예: 'DBMF ETF' 또는 펀드 이름
    return {'rows': rows, 'total': int(cnt.group(1)) if cnt else None, 'nation': nation, 'sector': sector, 'asof': None, 'title': title,
            'from': 'stockanalysis.com 보유 표(상위 %d종목 — 운용사 파일은 봇 차단)' % len(rows)}


# ── 삼성 KODEX / KoAct 엑셀 ─────────────────────────────────────
def _samsung_xls(url):
    import xlrd
    b = http(url, headers={'Referer': 'https://www.samsungfund.com/'})
    if b[:4] != b'\xd0\xcf\x11\xe0':
        raise ValueError('엑셀이 아님(차단·자료 없음)')
    s = xlrd.open_workbook(file_contents=b).sheet_by_index(0)
    echo, head, out = None, None, []
    for i in range(s.nrows):
        v = [str(c.value).strip() for c in s.row(i)]
        if echo is None and re.match(r'^\d{4}[/.-]\d{2}[/.-]\d{2}$', v[0]):
            echo = re.sub(r'\D', '', v[0])
            continue
        if head is None:
            if '종목명' in v and any('비중' in x for x in v):
                head = {x: j for j, x in enumerate(v)}
            continue
        wc = next((x for x in head if '비중' in x), None)
        code = (v[head['종목코드']] if '종목코드' in head else '') or (v[head['ISIN']] if 'ISIN' in head else '')
        if not code or code == 'CASH00000001' or wc is None:
            continue
        w = fnum(v[head[wc]])
        if w is None:
            continue
        out.append({'k': tkey(code), 'n': v[head['종목명']] if '종목명' in head else '', 'w': round(w * 100, 4)})
    return echo, out


def kodex_ids():
    """KODEX 단축코드 → fId (상품 목록 API를 3초 간격으로 쪽마다)."""
    m = {}
    for p in range(1, 20):
        l = json.loads(http('https://www.samsungfund.com/api/v1/kodex/product.do?pageNo=%d' % p, headers={'Accept': 'application/json'}))
        if not l:
            break
        for x in l:
            m[x['stkTicker']] = x['fId']
        time.sleep(GAP)
    return m


def fetch_kodex(code, fid, d):
    echo, rows = _samsung_xls('https://m.samsungfund.com/excel_pdf.do?fId=%s&gijunYMD=%s' % (fid, d))
    return {'rows': rows, 'total': len(rows), 'asof': echo, 'from': '삼성자산운용 KODEX 구성종목(PDF 엑셀)'}


def fetch_koact(fid, d):
    echo, rows = _samsung_xls('https://www.samsungactive.co.kr/excel_pdf.do?fId=%s&gijunYMD=%s' % (fid, d))
    return {'rows': rows, 'total': len(rows), 'asof': echo, 'from': '삼성액티브 KoAct 구성종목(PDF 엑셀)'}


# ── 미래에셋 TIGER ─────────────────────────────────────────────
def fetch_tiger(code, d):
    from html.parser import HTMLParser

    class P(HTMLParser):
        def __init__(s):
            super().__init__()
            s.rows, s.r, s.c = [], None, None

        def handle_starttag(s, t, a):
            if t == 'tr':
                s.r = []
            elif t in ('td', 'th') and s.r is not None:
                s.c = []

        def handle_endtag(s, t):
            if t in ('td', 'th') and s.r is not None and s.c is not None:
                s.r.append(re.sub(r'\s+', ' ', ''.join(s.c)).strip())
                s.c = None
            elif t == 'tr' and s.r is not None:
                s.rows.append(s.r)
                s.r = None

        def handle_data(s, x):
            if s.c is not None:
                s.c.append(x)

    html = http('https://investments.miraeasset.com/tigeretf/ko/product/search/detail/pdfListAjax.ajax',
                {'ksdFund': isin(code), 'pageIndex': '1', 'firstIndex': '0', 'listCnt': '500',
                 'fixDate': '%s.%s.%s' % (d[:4], d[4:6], d[6:]), 'prfPrd': 'Week01', 'order': 'SRD'},
                {'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8', 'X-Requested-With': 'XMLHttpRequest'}).decode('utf-8', 'replace')
    p = P()
    p.feed(html)
    rows = [{'k': tkey(r[0]), 'n': r[1], 'w': fnum(r[4])} for r in p.rows if len(r) >= 5 and r[0] and fnum(r[4]) is not None]
    if not rows:
        raise ValueError('TIGER 구성종목 빈 응답')
    return {'rows': rows, 'total': len(rows), 'asof': d, 'from': '미래에셋 TIGER 구성종목(PDF)'}


def prev_biz(d0):
    d = d0
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d


def held_etfs(ledger):
    """장부 보유 중 표에 있는 ETF 코드, 표에 없지만 ETF 이름인 것(원천 없음 표시용)."""
    h = json.load(open(os.path.join(ledger, 'wealth', 'db', 'holdings.json'), encoding='utf-8'))
    accs = h.get('accounts') or {}
    accs = list(accs.values()) if isinstance(accs, dict) else accs
    have, unknown = {}, {}
    for a in accs:
        for x in a.get('holdings') or []:
            t = str(x.get('ticker') or '')
            if t in SRC:
                have[t] = x.get('name') or t
            elif re.match(r'^[A-Z][A-Z.\-]{0,5}$', t) and re.search(r'ETF', str(x.get('name') or ''), re.I):  # 표에 없는 미국 ETF는 저절로 같은 원천에서
                SRC[t] = {'kind': 'us', 'sym': t.lower().replace('.', '-')}
                have[t] = x.get('name') or t
            elif re.search(r'ETF|TIGER|KODEX|KoAct|ACE|SOL|RISE|PLUS|HANARO|KIWOOM|iShares|SPDR|Vanguard|반에크|인베스코', str(x.get('name') or ''), re.I):
                unknown[t] = x.get('name') or t
    return have, unknown


HUB = os.environ.get('RUNNER_HUB') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
KIND_RE = re.compile(r'^(DBMF|BTAL|GLD|IAU|USMV|QQQ|QQQM|SPY|VOO|IVV|RSP|TLT|IEF|SHY|BIL|SGOV|SCHD|VIG|SMH|SOXX|XL.|KMLM|CTA|TAIL)$')


def profile():
    """공동 풀 미국 종목 명부(core/data/companies/us_profile.json) → 티커: (etf?, 이름, 한 줄 설명)."""
    try:
        d = json.load(open(os.path.join(HUB, 'core', 'data', 'companies', 'us_profile.json'), encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return {}
    ix = {c: i for i, c in enumerate(d['cols'])}
    g = lambda r, k: r[ix[k]] if k in ix else None  # noqa: E731
    return {g(r, 't'): (bool(g(r, 'etf')), g(r, 'name_ko') or g(r, 'name'), g(r, 'what_ko'), g(r, 'desc_ko')) for r in d['rows']}


def rec_etfs(ledger, prof):
    """12/11 석스님 \"etf의 경우는 클릭하면 보유 종목 비중 보여주는 정도는 하자.. 무슨 etf인지 모를 수 있으니까\":
    최신 판단(계좌·모아보기)의 추천 카드·모델 포트·대안에 든 미국 ETF 티커 → 이름."""
    out = {}
    jd = os.path.join(ledger, 'wealth', 'judgments')
    for acc in sorted(os.listdir(jd)) if os.path.isdir(jd) else []:
        fs = sorted(f for f in os.listdir(os.path.join(jd, acc)) if f.endswith('.json'))
        if not fs:
            continue
        try:
            j = json.load(open(os.path.join(jd, acc, fs[-1]), encoding='utf-8'))
        except Exception:  # noqa: BLE001
            continue
        cand = []
        for p in (j.get('picks') or []) + (j.get('alternatives') or []) + (j.get('model_ports') or []):
            if not isinstance(p, dict):
                continue
            cand += [(k, None) for k in (p.get('weights') or {}) if isinstance(p.get('weights'), dict)]
            cand += [(h.get('ticker'), h.get('kind')) for h in (p.get('holdings') or []) if isinstance(h, dict)]
        for t, kind in cand:
            t = str(t or '').upper().strip()
            if not re.match(r'^[A-Z][A-Z.\-]{0,5}$', t) or t in SRC:
                continue
            pr = prof.get(t)
            if kind == 'ETF' or (pr and pr[0]) or KIND_RE.match(t):
                out[t] = (pr[1] if pr else None) or t
    return out


def collect(ledger, old=None):
    have, unknown = held_etfs(ledger)
    prof = profile()
    for t, nm in rec_etfs(ledger, prof).items():  # 추천에만 든 미국 ETF도 같은 표로(stockanalysis 보유 표)
        if t not in have:
            SRC[t] = {'kind': 'us', 'sym': t.lower().replace('.', '-'), 'rec': True}
            have[t] = nm
    old = (old or {}).get('etfs') or {}
    out, notes = {}, []
    base = prev_biz(dt.datetime.now(KST).date() - dt.timedelta(days=1))
    cache_us = {}

    def us(sym):
        if sym not in cache_us:
            time.sleep(1.5)
            cache_us[sym] = fetch_us(sym)
        return cache_us[sym]

    kmap, kmap_tried = None, False
    for code, name in have.items():
        s = SRC[code]
        res, err = None, None
        try:
            if s['kind'] == 'us':
                res = dict(us(s['sym']), src='공개 표', kind='직접')
            else:
                d = base.strftime('%Y%m%d')
                for back in range(4):  # 기준일이 아직 안 열렸으면 앞 영업일로
                    try:
                        if s['kind'] == 'tiger':
                            res = fetch_tiger(code, d)
                        elif s['kind'] == 'koact':
                            res = fetch_koact(s['fid'], d)
                        else:
                            if s.get('ksd') is None and kmap is None:
                                if kmap_tried:
                                    raise ValueError('KODEX 상품 목록 못 받음(앞에서 실패)')
                                kmap_tried = True
                                kmap = kodex_ids()
                            fid = s.get('ksd') or (kmap or {}).get(code)
                            if not fid:
                                raise ValueError('KODEX 상품 코드를 못 찾음')
                            res = fetch_kodex(code, fid, d)
                        break
                    except urllib.error.HTTPError:
                        raise
                    except ValueError:
                        if back == 3:
                            raise
                        d = prev_biz(dt.datetime.strptime(d, '%Y%m%d').date() - dt.timedelta(days=1)).strftime('%Y%m%d')
                    time.sleep(GAP)
                res.update(src='운용사', kind='직접')
        except Exception as e:  # noqa: BLE001 — 한 ETF 실패가 전체를 막지 않게
            err = '%s: %s' % (type(e).__name__, e)
        time.sleep(GAP if s['kind'] != 'us' else 0)
        if res is None and s.get('proxy'):
            try:
                r = us(s['proxy'])
                res = dict(r, src='어림', kind='대용', proxy=s['proxy'].upper(),
                           note='%s 지수 대용 — 운용사 구성 종목을 못 받아 같은 지수를 따르는 미국 ETF(%s)로 어림' % (s['idx'], s['proxy'].upper()))
            except Exception as e:  # noqa: BLE001
                err = (err or '') + ' / 대용 실패 %s' % e
        if res is None and old.get(code) and old[code].get('rows'):
            res = dict(old[code], stale=True)  # 못 받았으면 지난주 것을 '묵음' 표시로 유지
        if res is None and s.get('rec') and prof.get(code) and (prof[code][2] or prof[code][3]):
            res = {'rows': [], 'src': '설명만', 'kind': '설명', 'from': '구성 종목 표 없음(금 현물·선물형 등) — 공동 풀 종목 명부 설명'}
        if res is None:
            notes.append('%s: %s' % (code, err))
            continue
        rows = [r for r in res['rows'] if r.get('w')]
        if name == code and res.get('title') and res['title'].upper() not in (code, code + ' ETF'):
            name = res['title']
        e = {'name': name, 'idx': s['idx'] if 'idx' in s else None, 'src': res.get('src'), 'kind': res.get('kind'),
             'asof': res.get('asof'), 'total': res.get('total'), 'covered': round(sum(r['w'] for r in rows), 2),
             'from': res.get('from'), 'rows': rows}
        pr = prof.get(code)
        if pr and (pr[2] or pr[3]):
            e['about'] = pr[2] or ''
            e['desc'] = pr[3] or ''
        if s.get('rec'):
            e['rec'] = True   # 보유 아님 — 추천에만 든 ETF
        for k in ('proxy', 'note', 'nation', 'sector', 'stale'):
            if res.get(k):
                e[k] = res[k]
        if err and res.get('kind') == '대용':
            e['err'] = err
        out[code] = e
        if err:
            notes.append('%s: 직접 실패(%s)' % (code, err))
    return {'v': 1, 'made': now(), 'etfs': out, 'no_source': sorted(unknown), 'notes': notes[:12]}


def run(ledger, dry=False):
    path = os.path.join(ledger, 'wealth', 'etf_look.json')
    old = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else None
    doc = collect(ledger, old)
    if not doc['etfs'] and old:
        print('받은 것이 하나도 없어 기존 파일 유지:', doc['notes'])
        return 1
    txt = json.dumps(doc, ensure_ascii=False, indent=1)
    if not dry:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(txt + '\n')
    print('ETF %d개(직접 %d·어림 %d) 메모 %d' % (len(doc['etfs']), sum(1 for v in doc['etfs'].values() if v['kind'] == '직접'),
                                         sum(1 for v in doc['etfs'].values() if v['kind'] == '대용'), len(doc['notes'])))
    for n in doc['notes']:
        print(' -', n)
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    sys.exit(run(os.path.abspath(a.ledger), a.dry))
