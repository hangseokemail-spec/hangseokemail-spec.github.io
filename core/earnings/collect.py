#!/usr/bin/env python3
"""어닝콜 전문 수집기 (서버 작업 earnings-collect, 토큰 0) — 주문 O-hq-어닝콜수집, 받는 자리 계약 2026-12-05.

받는 자리(계약 — 바꾸지 않는다):
  1. 원문(영구): 드라이브 `AI/경제 리포트함/어닝콜/<YYYY>Q<n>/<티커>-<발표일>.txt`
     (<YYYY>Q<n> = 발표일이 속한 달력 분기 = 실적 시즌. 회계 분기는 정리본 fiscal_q에)
  2. 정리본(비공개): seoks-ledger `digest/calls/<발표일>-<티커>.json`
     {sym, company, fiscal_q, call_date, known_at, source, url, sections:{prepared, qa}, text_path}
  3. 공개 저장소에는 원문을 두지 않는다. 키는 환경 변수로만 읽고 어디에도 쓰지 않는다.

경로: R1 Alpha Vantage EARNINGS_CALL_TRANSCRIPT(ALPHAVANTAGE_KEY, 무료 하루 25회 → 23회까지).
발표일·회계 분기는 SEC 공시(8-K 2.02 날짜, 10-K 결산월)로 정한다(SEC_UA).
기록: digest/calls/_status.json(원문 없음) · digest/calls/_routes.jsonl(시도 모두) — 상태는 드라이브 어닝콜/_status.json에도.

  collect.py --ledger <seoks-ledger> --tickers MSFT,GOOGL,META [--top 60] [--state DIR] [--quarter 2027Q1] [--no-drive]
"""
import argparse, datetime as dt, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.parse, urllib.request

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DRIVE_BASE = 'AI/경제 리포트함/어닝콜'
AV_CAP = 23
UTC = dt.timezone.utc
SEC_UA = (os.environ.get('SEC_UA') or '').strip() or 'Seoks personal research seoks.app@gmail.com'


def http_json(url, headers=None, tries=3):
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=headers or {'User-Agent': 'Mozilla/5.0 seoks-research'})
            return json.loads(urllib.request.urlopen(req, timeout=40).read().decode('utf-8', 'replace')), None
        except Exception as e:
            err = f"{type(e).__name__} {getattr(e, 'code', '') or ''}".strip()
            time.sleep(1.5 + i * 2)
    return None, err


# ---------- SEC: 발표일·회계 분기 ----------
_TOP = {}


def top100_rows():
    if 'rows' not in _TOP:
        d, _ = http_json('https://seoks.app/top100/data/top100.json')
        _TOP['rows'] = (d or {}).get('rows', [])
    return _TOP['rows']


def top100_earn(sym):
    for r in top100_rows():
        if r.get('t') == sym and (r.get('earn') or '').strip():
            try:
                m, d, y = (int(x) for x in r['earn'].strip().split('/'))
                e = dt.date(y, m, d)
                return e.isoformat() if e <= dt.date.today() else None
            except Exception:
                return None
    return None


def cik_of(sym):
    try:
        for s in json.load(open(os.path.join(HUB, 'core/data/symbols.json'), encoding='utf-8'))['symbols']:
            if s.get('sym') == sym and s.get('cik'):
                return s['cik'].zfill(10)
    except Exception:
        pass
    d, _ = http_json('https://www.sec.gov/files/company_tickers.json', {'User-Agent': SEC_UA})
    for v in (d or {}).values():
        if v.get('ticker', '').upper() == sym.replace('-', '.').upper() or v.get('ticker', '').upper() == sym.upper():
            return str(v['cik_str']).zfill(10)
    return None


def sec_info(sym):
    """{company, call_date, fye_month, period_end, fiscal_q, sec_url} 또는 (None, 이유)."""
    cik = cik_of(sym)
    if not cik:
        return None, 'CIK 없음'
    d, err = http_json(f'https://data.sec.gov/submissions/CIK{cik}.json', {'User-Agent': SEC_UA})
    if not d:
        return None, f'SEC submissions {err}'
    r = d.get('filings', {}).get('recent', {})
    forms, dates, items, acc, rdates = (r.get(k, []) for k in ('form', 'filingDate', 'items', 'accessionNumber', 'reportDate'))
    call = None
    for i, f in enumerate(forms):
        if f == '8-K' and '2.02' in (items[i] or ''):
            call = i
            break
    if call is not None:
        call_date, date_src = dates[call], 'SEC 8-K 2.02'
    else:  # 외국 기업(6-K)은 어느 6-K가 실적인지 공시만으로 모름 → TOP100 지난 실적일
        call_date, date_src = top100_earn(sym), 'TOP100 earn'
        if not call_date:
            return None, '8-K 2.02도 TOP100 실적일도 없음'
        call = next((i for i, f in enumerate(forms) if f == '6-K' and dates[i] >= call_date), 0)
    # 결산월: 가장 최근 10-K(20-F)의 reportDate — 52·53주 결산(예: 9/27, 10/2)은 7일 빼서 달을 맞춘다
    fye = None
    for i, f in enumerate(forms):
        if f in ('10-K', '20-F', '40-F') and rdates[i]:
            fye = (dt.date.fromisoformat(rdates[i]) - dt.timedelta(days=7)).month
            break
    if not fye:
        fye = 12 if str(d.get('fiscalYearEnd') or '1231')[:2] == '12' else int(str(d.get('fiscalYearEnd'))[:2])
    cd = dt.date.fromisoformat(call_date)
    # 발표일 직전에 끝난 분기 말(결산월 기준 3개월 간격)
    ends = sorted({(fye - 3 * k - 1) % 12 + 1 for k in range(4)})
    y, m = cd.year, cd.month
    for _ in range(14):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        if m in ends:
            break
    q = ((m - fye - 1) % 12) // 3 + 1
    fy = y if m <= fye else y + 1
    a = acc[call].replace('-', '')
    return {'company': d.get('name'), 'cik': cik, 'call_date': call_date, 'date_src': date_src, 'fye_month': fye,
            'period_end_month': f'{y}-{m:02d}', 'fiscal_q': f'FY{fy}Q{q}', 'av_quarter': f'{fy}Q{q}',
            'cal_quarter': f'{y}Q{(m - 1) // 3 + 1}', 'q_num': q,
            'sec_url': f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{a}/'}, None


# ---------- R1 Alpha Vantage ----------
class Quota:
    def __init__(self, state):
        self.p = os.path.join(state, 'av_quota.json') if state else None
        self.d = {}
        if self.p and os.path.exists(self.p):
            try:
                self.d = json.load(open(self.p))
            except Exception:
                self.d = {}
        self.day = dt.datetime.now(UTC).strftime('%Y-%m-%d')

    def left(self):
        return AV_CAP - self.d.get(self.day, 0)

    def use(self):
        self.d = {self.day: self.d.get(self.day, 0) + 1}
        if self.p:
            os.makedirs(os.path.dirname(self.p), exist_ok=True)
            json.dump(self.d, open(self.p, 'w'))


def av_transcript(sym, quarter, key):
    base = f'https://www.alphavantage.co/query?function=EARNINGS_CALL_TRANSCRIPT&symbol={urllib.parse.quote(sym)}&quarter={quarter}'
    d, err = http_json(base + '&apikey=' + urllib.parse.quote(key), tries=2)
    if d is None:
        return None, base, f'error {err}'
    if 'Information' in d or 'Note' in d:
        return None, base, 'limit'
    if 'Error Message' in d:
        return None, base, 'error 응답'
    t = d.get('transcript') or []
    return (t or None), base, ('ok' if t else 'empty')


def prev_q(q):
    y, n = int(q[:4]), int(q[-1])
    return f'{y - 1}Q4' if n == 1 else f'{y}Q{n - 1}'


# ---------- 나누기·쓰기 ----------
def split(turns):
    rows = [{'speaker': (t.get('speaker') or '').strip(), 'role': (t.get('title') or '').strip(),
             'text': (t.get('content') or '').strip()} for t in turns]
    qa = next((i for i, r in enumerate(rows) if re.search(r'analyst', r['role'] + ' ' + r['speaker'], re.I)), None)
    if qa is not None and qa > 0 and re.search(r'operator', rows[qa - 1]['role'] + rows[qa - 1]['speaker'], re.I):
        qa -= 1
    return (rows, []) if qa is None else (rows[:qa], rows[qa:])


def season(call_date):
    d = dt.date.fromisoformat(call_date)
    return f'{d.year}Q{(d.month - 1) // 3 + 1}'


def rclone_remote():
    if not shutil.which('rclone'):
        return None
    try:
        rs = subprocess.run(['rclone', 'listremotes'], capture_output=True, text=True, timeout=30).stdout.split()
    except Exception:
        return None
    return 'seoks-drive:' if 'seoks-drive:' in rs else None


def drive_push(stage):
    """stage 폴더 전체를 한 번에 올린다(--no-traverse — 리포트함이 커서 파일마다 올리면 한 장에 4분 걸렸음, 12/5 시험)."""
    rm = rclone_remote()
    if not rm:
        return 'rclone·seoks-drive: 없음'
    r = subprocess.run(['rclone', 'copy', stage, f'{rm}{DRIVE_BASE}', '--no-traverse', '--transfers', '4',
                        '--low-level-retries', '5', '-q'], capture_output=True, text=True, timeout=1200)
    return 'ok' if r.returncode == 0 else 'rclone 실패 ' + (r.stderr or '')[-160:]


def top_tickers(n):
    rows = top100_rows()
    if not rows:
        sys.exit('top100.json 못 읽음')
    return [r['t'] for r in sorted(rows, key=lambda r: r['rank'])[:n]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--tickers', default='')
    ap.add_argument('--top', type=int, default=0)
    ap.add_argument('--state', default='')
    ap.add_argument('--quarter', default='', help='시험용: Alpha Vantage 분기를 강제(예 2024Q1)')
    ap.add_argument('--no-drive', action='store_true')
    ap.add_argument('--probe', action='store_true', help='덮는지만 확인 — 받는 자리에 떨구지 않음(새 판 소화가 옛 콜을 읽지 않게), _coverage.json에 기록')
    a = ap.parse_args()
    key = (os.environ.get('ALPHAVANTAGE_KEY') or '').strip()
    out = os.path.join(a.ledger, 'digest', 'calls')
    os.makedirs(out, exist_ok=True)
    syms = [s.strip().upper() for s in a.tickers.split(',') if s.strip()] or top_tickers(a.top or 60)
    quota = Quota(a.state)
    now = dt.datetime.now(UTC).isoformat(timespec='seconds')
    status = {'at': now, 'contract': 'claude/어닝콜-받는자리-계약-2026-12-05.md', 'items': []}
    routes = open(os.path.join(out, '_routes.jsonl'), 'a', encoding='utf-8')
    cov_p = os.path.join(out, '_coverage.json')
    cov = json.load(open(cov_p, encoding='utf-8')) if os.path.exists(cov_p) else {}

    def log(**kw):
        routes.write(json.dumps({'at': dt.datetime.now(UTC).isoformat(timespec='seconds'), **kw}, ensure_ascii=False) + '\n')

    tmp = tempfile.mkdtemp(prefix='earn-')
    try:
        for sym in syms:
            it = {'sym': sym}
            info, why = sec_info(sym)
            time.sleep(0.3)
            if not info:
                it.update(result='sec_fail', why=why); log(t=sym, route='sec', result='error', note=why)
                status['items'].append(it); continue
            it.update(call_date=info['call_date'], fiscal_q=info['fiscal_q'])
            name = f"{info['call_date']}-{sym}.json"
            if a.probe and cov.get(sym, {}).get('call_date') == info['call_date']:
                it.update(result='have_probe'); status['items'].append(it); continue
            if os.path.exists(os.path.join(out, name)):
                it.update(result='have'); status['items'].append(it); continue
            if not key:
                it.update(result='no_key', why='ALPHAVANTAGE_KEY 없음'); status['items'].append(it); continue
            tries = [a.quarter] if a.quarter else list(dict.fromkeys([info['av_quarter'], info['cal_quarter'], prev_q(info['av_quarter'])]))
            turns = None
            for q in tries:
                if quota.left() <= 0:
                    it.update(result='quota', why=f'오늘 {AV_CAP}회 다 씀'); break
                t0 = time.time()
                turns, url, res = av_transcript(sym, q, key)
                quota.use()
                log(t=sym, fq=q, route='R1-alphavantage', url=url, result=res, ms=int((time.time() - t0) * 1000))
                if res == 'limit':
                    it.update(result='limit'); break
                if turns:
                    it['av_quarter'] = q; break
                time.sleep(1.2)
            if not turns:
                it.setdefault('result', 'empty')
                if a.probe and it['result'] == 'empty':
                    cov[sym] = {'call_date': info['call_date'], 'fiscal_q': info['fiscal_q'], 'result': 'empty', 'tried': tries}
                status['items'].append(it); continue
            prepared, qa = split(turns)
            words = sum(len(r['text'].split()) for r in prepared + qa)
            head = ' '.join(r['text'] for r in prepared[:4]).lower()
            qword = ['first', 'second', 'third', 'fourth'][info['q_num'] - 1]
            q_check = 'match' if re.search(qword + r' (fiscal )?quarter|q' + str(info['q_num']) + r'\b', head) else 'mismatch'
            if a.probe:
                cov[sym] = {'call_date': info['call_date'], 'fiscal_q': info['fiscal_q'], 'result': 'ok', 'av_quarter': it['av_quarter'],
                            'q_check': q_check, 'words': words, 'qa': len(qa), 'date_src': info['date_src']}
                it.update(result='probe_ok', q_check=q_check, words=words, qa=len(qa)); status['items'].append(it); continue
            rel = f"{season(info['call_date'])}/{sym}-{info['call_date']}.txt"
            local = os.path.join(tmp, 'up', rel)
            os.makedirs(os.path.dirname(local), exist_ok=True)
            with open(local, 'w', encoding='utf-8') as f:
                f.write(f"# {sym} {info['company']} — {info['fiscal_q']} 어닝콜 (발표 {info['call_date']}) · 출처 Alpha Vantage {it['av_quarter']}\n\n")
                for r in prepared + qa:
                    f.write(f"{r['speaker']} ({r['role']}): {r['text']}\n\n")
            doc = {'sym': sym, 'company': info['company'], 'fiscal_q': info['fiscal_q'], 'call_date': info['call_date'],
                   'known_at': dt.datetime.now(UTC).isoformat(timespec='seconds'), 'source': 'Alpha Vantage EARNINGS_CALL_TRANSCRIPT',
                   'url': url, 'sections': {'prepared': prepared, 'qa': qa}, 'text_path': f'{DRIVE_BASE}/{rel}',
                   'sec_url': info['sec_url'], 'av_quarter': it['av_quarter'], 'q_check': q_check, 'date_src': info['date_src']}
            json.dump(doc, open(os.path.join(out, name), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            it.update(result='ok', q_check=q_check, date_src=info['date_src'], words=words, turns=len(prepared) + len(qa), prepared=len(prepared), qa=len(qa),
                      speakers=len({r['speaker'] for r in prepared + qa}), text_path=doc['text_path'])
            status['items'].append(it)
        status['av_used_today'] = AV_CAP - quota.left()
        if a.probe:
            json.dump(cov, open(cov_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            status['coverage'] = {'ok': sum(v['result'] == 'ok' for v in cov.values()), 'empty': sum(v['result'] == 'empty' for v in cov.values()), 'of': len(syms)}
        sp = os.path.join(out, '_probe_status.json' if a.probe else '_status.json')
        json.dump(status, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        if not a.no_drive:
            os.makedirs(os.path.join(tmp, 'up'), exist_ok=True)
            shutil.copy(sp, os.path.join(tmp, 'up', '_probe_status.json' if a.probe else '_status.json'))
            for extra in ('_coverage.json', '_routes.jsonl'):
                if os.path.exists(os.path.join(out, extra)):
                    shutil.copy(os.path.join(out, extra), os.path.join(tmp, 'up', extra))
            status['drive'] = drive_push(os.path.join(tmp, 'up'))
            json.dump(status, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    finally:
        routes.close()
        shutil.rmtree(tmp, ignore_errors=True)
    print(json.dumps(status, ensure_ascii=False))


if __name__ == '__main__':
    main()
