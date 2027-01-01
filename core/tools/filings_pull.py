#!/usr/bin/env python3
"""실적 자료 창고 — SEC 공시 원문을 서버가 받아 seoks-ledger `filings/`에 넣는다(코드, AI 0).

석스님 12/10 10:46 "실적 자료는 너든 b든 다운 받아서 바로 저장소에 넣어.. 그럼 그거 보고 바로바로 하면 되잖아..
뭐 b가 안되니 a가 안되니 하지 말고" → 어느 계정·세션도 SEC에 직접 닿지 않아도 되게, 서버가 새 공시를 받아 둔다.

대상: 실적 레이더 명부(core/radar/universe.json entries, 시총 100위 + 실 핵심)와 기업 TOP150 목록(core/radar/top_list.py) 중 SEC에 공시하는 회사.
받는 것(새 접수번호만, 이미 있으면 건너뜀):
  - 8-K 중 Item 2.02(실적 발표) — 본문 + EX-99.x(보도자료·CFO 설명 자료) 전부
  - 10-Q · 10-K · 20-F · 6-K · NT 10-Q/10-K — 본문(primary document)
둘 곳: <out>/<티커>/<접수일>-<양식>-<접수번호>/<파일>.txt (HTML을 글로 바꿈) + <out>/index.json + <out>/LATEST.md
읽는 법(누구나): seoks-ledger를 받아 filings/LATEST.md(새로 들어온 것) → filings/<티커>/… 원문 텍스트.

  python3 core/tools/filings_pull.py --out <ledger>/filings [--since 2026-09-01] [--only NVDA,AVGO] [--max 300]
  python3 core/tools/filings_pull.py selftest
환경: SEC_UA(있으면 — SEC 요청 머리말 '이름 연락처'), 없으면 기본값.
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
import once  # noqa: E402
sys.path.insert(0, os.path.join(HUB, 'core', 'radar'))
import top_list  # noqa: E402
UNIVERSE = os.path.join(HUB, 'core', 'radar', 'universe.json')
UA = os.environ.get('SEC_UA') or 'SeoksResearch filings-pull hangseokemail-spec@users.noreply.github.com'
KST = dt.timezone(dt.timedelta(hours=9))
FORMS = ('10-Q', '10-K', '20-F', '6-K', 'NT 10-Q', 'NT 10-K', '10-Q/A', '10-K/A')
# 12/19 O-top100-1219갱신(석스님 '앤트로픽 S-1·상장 서류'): ANT는 상장 서류(S-1·증보·최종 설명서)도 받는다 — 다른 회사는 그대로
CIK_FIX = {'PSTG': 1474432}   # 퓨어스토리지 — SEC에서 사명 Everpure·티커 P로 바뀜(12/19 확인, 레이더 명부·chains.json은 PSTG 그대로)
EXTRA_FORMS = {'ANT': ('S-1', 'S-1/A', '424B4', '424B1', '424B3', '8-A12B')}
SLEEP = 0.15   # SEC 초당 10회 한도 안


def get(url, raw=False):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Encoding': 'identity'})
    with urllib.request.urlopen(req, timeout=60) as r:
        b = r.read()
    time.sleep(SLEEP)
    return b if raw else json.loads(b)


def shared(url, max_age):
    """max_age초 안에 feed-sec·earnings-collect가 받은 같은 목록이 있으면 그것을 쓴다."""
    def direct():
        b = get(url, raw=True)
        json.loads(b)
        return b
    return json.loads(once.fetch(url, direct, max_age))


def to_text(b):
    s = b.decode('utf-8', 'ignore')
    s = re.sub(r'(?is)<(script|style|ix:header).*?</\1>', ' ', s)
    s = re.sub(r'(?i)<br\s*/?>|</p>|</div>|</tr>|</h\d>|</li>', '\n', s)
    s = re.sub(r'(?i)</t[dh]>', ' | ', s)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    s = re.sub(r'[ \t\xa0]+', ' ', s)
    return re.sub(r'\n\s*\n+', '\n', s).strip()


def tickers():
    try:
        d = json.load(open(UNIVERSE, encoding='utf-8'))
    except (OSError, ValueError):
        return []
    out = []
    for t in [(e or {}).get('ticker') for e in d.get('entries') or []] + top_list.tickers():   # 기업 TOP150도 함께(2027-01-02)
        if t and re.fullmatch(r'[A-Z][A-Z0-9.\-]{0,6}', t) and t not in out:
            out.append(t)
    return out


def cik_map(cache):
    m = _cik_map(cache)
    for k, v in CIK_FIX.items():      # SEC 목록에서 티커·이름이 바뀐 곳(레이더 명부 티커 그대로 받기)
        m.setdefault(k, str(v).zfill(10))
    return m


def _cik_map(cache):
    """SEC company_tickers.json → {티커: CIK(10자리)} — 하루 한 번만 받음(cache 파일)."""
    try:
        st = os.stat(cache)
        if time.time() - st.st_mtime < 86400:
            return json.load(open(cache))
    except OSError:
        pass
    d = shared('https://www.sec.gov/files/company_tickers.json', 86400)
    m = {v['ticker'].upper(): str(v['cik_str']).zfill(10) for v in d.values()}
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    json.dump(m, open(cache, 'w'))
    return m


def sec_sym(t):
    return t.replace('.', '-').upper()   # BRK.B → BRK-B


# 12/11 외부 검수: 엔비디아 12/7 8-K(5.02 — 사임 때 실효된 보상·연봉 인하)를 브리프가 2차 보도로 옮기다 섞었다.
# 실적(2.02) 말고도 지면에 자주 오르는 8-K 항목을 받는다 — 1.01 중요 계약, 2.03 빚·보증, 2.05 구조조정, 5.02 임원·보상.
ITEMS_8K = ('2.02', '1.01', '2.03', '2.05', '5.02')


def wanted(form, items, tk=None):
    return (form == '8-K' and any(i in (items or '') for i in ITEMS_8K)) or form in FORMS or form in EXTRA_FORMS.get(tk, ())


def pull_one(tk, cik, out, since, have, cap, times=None):
    """한 회사 새 공시 받기 → [새 항목]. times를 주면 {접수번호: SEC 접수 시각(UTC)}을 채운다(발표가 장 전인지 뒤인지 가리는 근거, 12/29)"""
    sub = shared(f'https://data.sec.gov/submissions/CIK{cik}.json', 600)
    r = sub.get('filings', {}).get('recent', {})
    if times is not None:
        times.update({a: t for a, t in zip(r.get('accessionNumber', []), r.get('acceptanceDateTime', [])) if t})
    rows = zip(r.get('form', []), r.get('filingDate', []), r.get('accessionNumber', []),
               r.get('items', [''] * len(r.get('form', []))), r.get('primaryDocument', []))
    new = []
    for form, filed, accn, items, prim in rows:
        if filed < since:
            break
        if not wanted(form, items, tk) or accn in have:
            continue
        if len(new) >= cap:
            break
        nocik = str(int(cik))
        base = f'https://www.sec.gov/Archives/edgar/data/{nocik}/{accn.replace("-", "")}'
        folder = os.path.join(out, tk, f'{filed}-{form.replace("/", "_").replace(" ", "_")}-{accn}')
        os.makedirs(folder, exist_ok=True)
        files = []
        names = [prim]
        if form == '8-K' and '2.02' in (items or ''):   # 보도자료(EX-99)는 실적 8-K만
            try:
                idx = get(f'{base}/index.json')
                names += [x['name'] for x in idx.get('directory', {}).get('item', [])
                          if re.search(r'(?i)ex-?99|ex99|dex99', x.get('name', '')) and re.search(r'(?i)\.(htm|html|txt)$', x.get('name', ''))]
            except Exception as e:  # noqa: BLE001
                print(f'  {tk} {accn} 목록 실패 {type(e).__name__}')
        for nm in dict.fromkeys(names):
            if not nm:
                continue
            try:
                b = get(f'{base}/{nm}', raw=True)
            except Exception as e:  # noqa: BLE001
                print(f'  {tk} {nm} 실패 {type(e).__name__}')
                continue
            t = to_text(b) if re.search(r'(?i)\.(htm|html)$', nm) else b.decode('utf-8', 'ignore')
            fn = re.sub(r'(?i)\.(htm|html)$', '', nm) + '.txt'
            open(os.path.join(folder, fn), 'w', encoding='utf-8').write(t)
            files.append({'file': os.path.relpath(os.path.join(folder, fn), out), 'url': f'{base}/{nm}',
                          'chars': len(t), 'sha256': hashlib.sha256(b).hexdigest()[:16]})
        if files:
            new.append({'form': form, 'items': items or '', 'filed': filed, 'accn': accn, 'files': files,
                        'got': dt.datetime.now(KST).isoformat(timespec='minutes')})
    return new


def latest_md(index, n=60):
    rows = []
    for tk, lst in index.items():
        for x in lst:
            rows.append((x.get('got', ''), x['filed'], tk, x))
    rows.sort(key=lambda r: r[:3], reverse=True)   # 12/10 20:03 막힘: 같은 got·filed·tk면 dict끼리 비교해 TypeError
    out = ['# 실적 자료 창고 — 새로 들어온 공시(서버 filings-pull)', '',
           '원문 텍스트는 이 폴더 `<티커>/<접수일>-<양식>-<접수번호>/`. 8-K 2.02 = 실적 발표(EX-99 = 보도자료). 숫자는 원문에서 코드로.', '',
           '| 받은 때 | 접수일 | 티커 | 양식 | 파일 |', '|---|---|---|---|---|']
    for got, filed, tk, x in rows[:n]:
        f = ' · '.join(y['file'] for y in x['files'][:4])
        out.append(f'| {got[5:16]} | {filed} | {tk} | {x["form"]}{" " + x["items"] if x["form"] == "8-K" else ""} | {f} |')
    return '\n'.join(out) + '\n'


def run(out, since, only=None, cap_total=300, cap_one=6):
    os.makedirs(out, exist_ok=True)
    ipath = os.path.join(out, 'index.json')
    try:
        index = json.load(open(ipath, encoding='utf-8'))
    except (OSError, ValueError):
        index = {}
    cmap = cik_map(os.path.join(out, '.cache', 'cik.json'))
    tks = only or tickers()
    got, miss, total = [], [], 0
    for tk in tks:
        cik = cmap.get(sec_sym(tk))
        if not cik:
            miss.append(tk)
            continue
        have, times = {x['accn'] for x in index.get(tk, [])}, {}
        try:
            new = pull_one(tk, cik, out, since, have, min(cap_one, cap_total - total), times)
        except Exception as e:  # noqa: BLE001 — 한 회사가 막혀도 나머지는 받는다
            print(f'{tk} 실패 {type(e).__name__}: {e}'[:160])
            continue
        if new:
            index[tk] = sorted(index.get(tk, []) + new, key=lambda x: x['filed'], reverse=True)
            got += [(tk, x['form'], x['filed']) for x in new]
            total += len(new)
        for x in index.get(tk, []):
            if not x.get('accepted') and times.get(x['accn']):
                x['accepted'] = times[x['accn']]
        if total >= cap_total:
            print(f'이번 회차 상한 {cap_total}건 — 나머지는 다음 회차')
            break
    json.dump(index, open(ipath, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(os.path.join(out, 'LATEST.md'), 'w', encoding='utf-8').write(latest_md(index))
    print(f'새 공시 {len(got)}건: ' + ', '.join(f'{t} {f} {d}' for t, f, d in got[:30]))
    if miss:
        print(f'SEC 공시 안 하는 곳(건너뜀) {len(miss)}: {" ".join(miss[:20])}')
    return got


def selftest():
    assert wanted('S-1', '', 'ANT') and not wanted('S-1', '', 'AAPL')
    assert wanted('8-K', '2.02,9.01') and wanted('8-K', '5.02') and not wanted('8-K', '8.01,9.01') and wanted('10-Q', '')
    assert sec_sym('BRK.B') == 'BRK-B'
    t = to_text(b'<p>Revenue <b>$35.4</b> billion</p><table><tr><td>A</td><td>1</td></tr></table>')
    assert 'Revenue $35.4 billion' in t and 'A | 1 |' in t, t
    md = latest_md({'AVGO': [{'got': '2026-12-10T11:00+09:00', 'filed': '2026-12-09', 'form': '8-K', 'items': '2.02,9.01',
                               'accn': 'x', 'files': [{'file': 'AVGO/a/ex99.txt'}]},
                              {'got': '2026-12-10T11:00+09:00', 'filed': '2026-12-09', 'form': '10-Q', 'items': '',
                               'accn': 'y', 'files': [{'file': 'AVGO/b/q.txt'}]}]})   # 같은 got·filed·tk 두 줄(12/10 막힘 재현)
    assert 'AVGO' in md and '2.02' in md
    assert len(tickers()) >= 50, len(tickers())
    print('filings_pull selftest 통과 —', len(tickers()), '곳')


def main():
    if sys.argv[1:2] == ['selftest']:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--since', default=(dt.date.today() - dt.timedelta(days=100)).isoformat())
    ap.add_argument('--only', default='')
    ap.add_argument('--max', type=int, default=300)
    a = ap.parse_args()
    only = [x.strip().upper() for x in a.only.split(',') if x.strip()] or None
    run(a.out, a.since, only, a.max)


if __name__ == '__main__':
    main()
