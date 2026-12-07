#!/usr/bin/env python3
"""어닝콜 전문 수집기 (서버 작업 earnings-collect, 토큰 0) — 주문 O-hq-어닝콜수집, 받는 자리 계약 2026-12-05.

받는 자리(계약 — 바꾸지 않는다):
  1. 원문(영구): 드라이브 `AI/경제 리포트함/어닝콜/<YYYY>Q<n>/<티커>-<발표일>.txt`
     (<YYYY>Q<n> = 발표일이 속한 달력 분기 = 실적 시즌. 회계 분기는 정리본 fiscal_q에)
  2. 정리본(비공개): seoks-ledger `digest/calls/<발표일>-<티커>.json`
     {sym, company, fiscal_q, call_date, known_at, source, url, sections:{prepared, qa}, text_path, backfill, …}
     backfill=true(발표 7일 넘어 받은 지난 콜)는 보관·분석용 — 새 판 저녁 소화는 backfill=false만 카드로 읽는다.
  3. 공개 저장소에는 원문을 두지 않는다. 키는 환경 변수로만 읽고 어디에도 쓰지 않는다.

하루 한 번(여러 번 돌아도 됨) 하는 일 — 순서:
  ① 들어온 함 넣기: 서버 /srv/seoks/data/earnings/inbox/*.txt(GPT·제미나이) + 드라이브 어닝콜/_inbox/*.txt(석스님 손)
  ② 새 콜(발표 14일 안): 재시도 간격 D+1·2·4·7·14
  ③ 메우기: 시총 순서로 각 회사 최근 콜 → 그 앞 콜(--back)
  R1 Alpha Vantage EARNINGS_CALL_TRANSCRIPT(ALPHAVANTAGE_KEY, 무료 하루 25회 → 23회). 발표일·회계 분기는 SEC 8-K 2.02(외국 기업은 TOP100 earn, 최근 1콜만).
기록(원문 없음, 드라이브 어닝콜/에도): _status.json · _coverage.json(칸마다 결과) · _missing.json(빈 칸 — GPT·제미나이 몫) · _routes.jsonl(시도 모두)

  collect.py --ledger <seoks-ledger> [--top 100] [--back 3] [--tickers MSFT,GOOGL] [--state DIR] [--no-drive]
"""
import argparse, datetime as dt, glob, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.parse, urllib.request

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DRIVE_BASE = 'AI/경제 리포트함/어닝콜'
WORK = os.environ.get('EARN_WORK', '/srv/seoks/data/earnings')  # GPT·제미나이가 넣는 inbox/, 빈 칸 목록 _missing.json
AV_CAP = 23
AV_GAP = 2.5  # 무료 키는 초당 1회 — 넉넉히
RETRY_DAYS = [1, 2, 4, 7, 14]  # 새 콜: 첫 시도 뒤 이만큼 지나서 다시
OLD_RETRY = 14                 # 지난 콜이 비면 14일 뒤 한 번 더, 그다음 빈 칸 확정
UTC = dt.timezone.utc
SEC_UA = (os.environ.get('SEC_UA') or '').strip() or 'Seoks personal research seoks.app@gmail.com'
TODAY = dt.date.today()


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


def jload(p, default):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return default


_SECRET_ENVS = ('ALPHAVANTAGE_KEY', 'GDRIVE_RCLONE_TOKEN', 'GDRIVE_CLIENT_ID', 'GDRIVE_CLIENT_SECRET')


def scrub(o):
    """기록에 키가 새지 않게(12/7): 비밀값 자체·apikey=/token=/key= 쿼리·'API key as XXX'(알파 밴티지 한도 문구)를 ***로. 글·목록·사전 모두."""
    if isinstance(o, str):
        for n in _SECRET_ENVS:
            v = (os.environ.get(n) or '').strip()
            if len(v) >= 6:
                o = o.replace(v, '***')
        o = re.sub(r'(?i)\b(apikey|api_key|access_token|token|key|secret)=([^&\s"\']+)', r'\1=***', o)
        o = re.sub(r'(?i)(api key(?: as| is|:)?\s+)([A-Z0-9]{8,})', r'\1***', o)
        return o
    if isinstance(o, dict):
        return {k: scrub(v) for k, v in o.items()}
    if isinstance(o, list):
        return [scrub(v) for v in o]
    return o


def jsave(p, d):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    tmp = p + '.tmp'
    json.dump(scrub(d), open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, p)


# ---------- 대상·SEC ----------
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
                return e.isoformat() if e <= TODAY else None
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
    if 'tick' not in _TOP:
        _TOP['tick'], _ = http_json('https://www.sec.gov/files/company_tickers.json', {'User-Agent': SEC_UA})
    for v in (_TOP['tick'] or {}).values():
        if v.get('ticker', '').upper() in (sym.upper(), sym.replace('-', '.').upper(), sym.replace('-', '').upper()):
            return str(v['cik_str']).zfill(10)
    return None


def fiscal_of(call_date, fye):
    """발표일 직전에 끝난 분기(결산월 fye 기준) → (fy, q, 분기 말 연, 월)."""
    cd = dt.date.fromisoformat(call_date)
    ends = {(fye - 3 * k - 1) % 12 + 1 for k in range(4)}
    y, m = cd.year, cd.month
    for _ in range(14):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        if m in ends:
            break
    q = ((m - fye - 1) % 12) // 3 + 1
    return (y if m <= fye else y + 1), q, y, m


def sec_calls(sym, back, cache_dir):
    """최근 콜 목록(최신 먼저, 최대 back+1개) 또는 (None, 이유)."""
    cik = cik_of(sym)
    if not cik:
        return None, 'CIK 없음(SEC 미등록 — 비상장·신규 상장일 수 있음)'
    cp = os.path.join(cache_dir, f'sec_{cik}_{TODAY.isoformat()}.json') if cache_dir else None
    d = jload(cp, None) if cp and os.path.exists(cp) else None
    if d is None:
        d, err = http_json(f'https://data.sec.gov/submissions/CIK{cik}.json', {'User-Agent': SEC_UA})
        if not d:
            return None, f'SEC submissions {err}'
        if cp:
            for old in glob.glob(os.path.join(cache_dir, f'sec_{cik}_*.json')):
                os.remove(old)
            jsave(cp, {'name': d.get('name'), 'fiscalYearEnd': d.get('fiscalYearEnd'), 'filings': {'files': d.get('filings', {}).get('files', []), 'recent': {
                k: d.get('filings', {}).get('recent', {}).get(k, [])[:400] for k in ('form', 'filingDate', 'items', 'accessionNumber', 'reportDate')}}})
        time.sleep(0.15)
    r = d.get('filings', {}).get('recent', {})
    forms, dates, items, acc, rdates = (list(r.get(k, [])) for k in ('form', 'filingDate', 'items', 'accessionNumber', 'reportDate'))
    fye = None
    for i, f in enumerate(forms):
        if f in ('10-K', '20-F', '40-F') and rdates[i]:
            fye = (dt.date.fromisoformat(rdates[i]) - dt.timedelta(days=7)).month
            break
    if not fye:
        fe = str(d.get('fiscalYearEnd') or '1231')
        fye = int(fe[:2]) if fe[:2].isdigit() else 12
    picks = []
    for i, f in enumerate(forms):
        if f == '8-K' and '2.02' in (items[i] or ''):
            if picks and (dt.date.fromisoformat(picks[-1][0]) - dt.date.fromisoformat(dates[i])).days < 45:
                continue  # 같은 분기 고침 공시
            picks.append((dates[i], i, 'SEC 8-K 2.02'))
            if len(picks) > back:
                break
    if len(picks) <= back and any(f in ('10-Q', '10-K') for f in forms):
        # 큰 은행처럼 공시가 많은 회사는 '최근' 목록이 몇 주치뿐 → 옛 공시 쪽(files)에서 8-K 2.02를 더 찾는다(12/5 JPM·BAC·MS·WFC·GS·C)
        cutoff = (TODAY - dt.timedelta(days=430)).isoformat()
        for fmeta in sorted(d.get('filings', {}).get('files', []), key=lambda x: x.get('filingTo', ''), reverse=True)[:4]:
            if fmeta.get('filingTo', '') < cutoff or len(picks) > back:
                break
            ep = os.path.join(cache_dir, f"sec_{cik}_{fmeta['name'].replace('.json', '')}_{TODAY.isoformat()}.json") if cache_dir else None
            e = jload(ep, None) if ep and os.path.exists(ep) else None
            if e is None:
                e, _ = http_json('https://data.sec.gov/submissions/' + fmeta['name'], {'User-Agent': SEC_UA})
                time.sleep(0.15)
                if not e:
                    break
                e = {k: e.get(k, []) for k in ('form', 'filingDate', 'items', 'accessionNumber')}
                if ep:
                    jsave(ep, e)
            for j, f in enumerate(e.get('form', [])):
                if f == '8-K' and '2.02' in (e['items'][j] or ''):
                    dj = e['filingDate'][j]
                    if dj < cutoff or (picks and (dt.date.fromisoformat(picks[-1][0]) - dt.date.fromisoformat(dj)).days < 45):
                        continue
                    forms.append(f); dates.append(dj); items.append(e['items'][j]); acc.append(e['accessionNumber'][j])
                    picks.append((dj, len(forms) - 1, 'SEC 8-K 2.02'))
                    if len(picks) > back:
                        break
    if not picks:  # 외국 기업(6-K): 어느 6-K가 실적인지 공시만으로는 모름 → TOP100 지난 실적일, 최근 1콜만
        e = top100_earn(sym)
        if not e:
            return None, '8-K 2.02도 TOP100 실적일도 없음(어닝콜을 안 하는 회사일 수 있음)'
        picks = [(e, next((i for i, f in enumerate(forms) if f == '6-K' and dates[i] >= e), 0), 'TOP100 earn')]
    out = []
    for call_date, i, src in picks:
        fy, q, y, m = fiscal_of(call_date, fye)
        a = acc[i].replace('-', '') if i < len(acc) else ''
        out.append({'sym': sym, 'company': d.get('name'), 'call_date': call_date, 'date_src': src, 'fye_month': fye,
                    'fiscal_q': f'FY{fy}Q{q}', 'q_num': q, 'fiscal': f'{fy}Q{q}', 'calendar': f'{y}Q{(m - 1) // 3 + 1}',
                    'sec_url': f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{a}/' if a else ''})
    return out, None


# ---------- R1 Alpha Vantage ----------
class Quota:
    def __init__(self, state):
        self.p = os.path.join(state, 'av_quota.json') if state else None
        self.d = jload(self.p, {}) if self.p else {}
        self.day = dt.datetime.now(UTC).strftime('%Y-%m-%d')
        self.blocked = False

    def left(self):
        return 0 if self.blocked else AV_CAP - self.d.get(self.day, 0)

    def use(self):
        self.d = {self.day: self.d.get(self.day, 0) + 1}
        if self.p:
            jsave(self.p, self.d)


def av_transcript(sym, quarter, key):
    base = f'https://www.alphavantage.co/query?function=EARNINGS_CALL_TRANSCRIPT&symbol={urllib.parse.quote(sym)}&quarter={quarter}'
    d, err = http_json(base + '&apikey=' + urllib.parse.quote(key), tries=2)
    if d is None:
        return None, base, f'error {err}', ''
    info = d.get('Information') or d.get('Note') or ''
    if info:
        if re.search(r'spreading out|per second|sparingly', info, re.I):
            kind = 'rate'      # 초당 1회 넘김(12/5 13:20 실측) — 쉬었다가 같은 분기 한 번 더
        elif re.search(r'per day|daily', info, re.I):
            kind = 'limit'
        elif re.search(r'premium', info, re.I):
            kind = 'premium'
        else:
            kind = 'limit'
        return None, base, kind, scrub(info)[:160]
    if 'Error Message' in d:
        return None, base, 'error 응답', scrub(str(d['Error Message']))[:120]
    t = d.get('transcript') or []
    return (t or None), base, ('ok' if t else 'empty'), ''


def prev_q(q):
    y, n = int(q[:4]), int(q[-1])
    return f'{y - 1}Q4' if n == 1 else f'{y}Q{n - 1}'


# ---------- 나누기·쓰기 ----------
def to_rows(turns):
    rows = []
    for t in turns:
        r = {'speaker': (t.get('speaker') or '').strip(), 'role': (t.get('title') or t.get('role') or '').strip(),
             'text': (t.get('content') or t.get('text') or '').strip()}
        try:
            r['sentiment'] = float(t['sentiment'])
        except Exception:
            pass
        rows.append(r)
    return rows


def split(rows):
    qa = next((i for i, r in enumerate(rows) if re.search(r'analyst', r['role'] + ' ' + r['speaker'], re.I)), None)
    if qa is not None and qa > 0 and re.search(r'operator', rows[qa - 1]['role'] + rows[qa - 1]['speaker'], re.I):
        qa -= 1
    return (rows, []) if qa is None else (rows[:qa], rows[qa:])


def avg(xs):
    xs = [x for x in xs if isinstance(x, float)]
    return round(sum(xs) / len(xs), 3) if xs else None


def season(call_date):
    d = dt.date.fromisoformat(call_date)
    return f'{d.year}Q{(d.month - 1) // 3 + 1}'


def q_check_of(prepared, q_num):
    head = ' '.join(r['text'] for r in prepared[:4]).lower()
    qword = ['first', 'second', 'third', 'fourth'][q_num - 1]
    return 'match' if re.search(qword + r' (fiscal )?quarter|q' + str(q_num) + r'\b', head) else 'mismatch'


def write_call(c, rows, source, url, route, out, stage, extra=None):
    """받는 자리 두 곳에 쓴다(드라이브는 stage에 모았다가 한 번에)."""
    prepared, qa = split(rows)
    words = sum(len(r['text'].split()) for r in rows)
    rel = f"{season(c['call_date'])}/{c['sym']}-{c['call_date']}.txt"
    local = os.path.join(stage, rel)
    os.makedirs(os.path.dirname(local), exist_ok=True)
    with open(local, 'w', encoding='utf-8') as f:
        f.write(f"# {c['sym']} {c.get('company') or ''} — {c['fiscal_q']} 어닝콜 (발표 {c['call_date']}) · 출처 {source}\n\n")
        for r in rows:
            f.write(f"{r['speaker']} ({r['role']}): {r['text']}\n\n")
    qc = q_check_of(prepared, c['q_num']) if c.get('q_num') else 'unknown'
    backfill = (TODAY - dt.date.fromisoformat(c['call_date'])).days > 7
    doc = {'sym': c['sym'], 'company': c.get('company'), 'fiscal_q': c['fiscal_q'], 'call_date': c['call_date'],
           'known_at': dt.datetime.now(UTC).isoformat(timespec='seconds'), 'source': source, 'url': url,
           'sections': {'prepared': prepared, 'qa': qa}, 'text_path': f'{DRIVE_BASE}/{rel}', 'backfill': backfill,
           'route': route, 'q_check': qc, 'date_src': c.get('date_src'), 'sec_url': c.get('sec_url', ''),
           'stats': {'words': words, 'turns': len(rows), 'prepared': len(prepared), 'qa': len(qa),
                     'speakers': len({r['speaker'] for r in rows}),
                     'sentiment_prepared': avg([r.get('sentiment') for r in prepared]), 'sentiment_qa': avg([r.get('sentiment') for r in qa])}}
    if extra:
        doc.update(extra)
    jsave(os.path.join(out, f"{c['call_date']}-{c['sym']}.json"), doc)
    return {'result': 'ok', 'route': route, 'q_check': qc, 'words': words, 'qa': len(qa), 'backfill': backfill, 'text_path': doc['text_path']}


# ---------- 드라이브 ----------
def rclone_remote():
    if not shutil.which('rclone'):
        return None
    try:
        rs = subprocess.run(['rclone', 'listremotes'], capture_output=True, text=True, timeout=30).stdout.split()
    except Exception:
        return None
    return 'seoks-drive:' if 'seoks-drive:' in rs else None


def drive_push(stage):
    """stage 폴더 전체를 한 번에(--no-traverse — 리포트함이 커서 파일마다 올리면 한 장에 4분, 12/5 시험)."""
    rm = rclone_remote()
    if not rm:
        return 'rclone·seoks-drive: 없음'
    r = subprocess.run(['rclone', 'copy', stage, f'{rm}{DRIVE_BASE}', '--no-traverse', '--transfers', '4',
                        '--low-level-retries', '5', '-q'], capture_output=True, text=True, timeout=1200)
    return 'ok' if r.returncode == 0 else 'rclone 실패 ' + (r.stderr or '')[-160:]


def drive_inbox_pull(dest):
    """석스님이 드라이브 어닝콜/_inbox/에 넣은 .txt를 받아 오고, 드라이브 쪽은 _inbox/done/으로 옮긴다(지우지 않음)."""
    rm = rclone_remote()
    if not rm:
        return []
    src = f'{rm}{DRIVE_BASE}/_inbox'
    ls = subprocess.run(['rclone', 'lsf', src, '--files-only', '--include', '*.txt'], capture_output=True, text=True, timeout=120)
    got = []
    for name in [x for x in ls.stdout.splitlines() if x.strip()]:
        local = os.path.join(dest, 'drive__' + name)
        if subprocess.run(['rclone', 'copyto', f'{src}/{name}', local, '-q'], timeout=300).returncode == 0:
            subprocess.run(['rclone', 'moveto', f'{src}/{name}', f'{src}/done/{TODAY.isoformat()}_{name}', '-q'], timeout=300)
            got.append(local)
    return got


# ---------- 들어온 함 ----------
HEAD_RE = re.compile(r'^#\s*(\w+)\s*:\s*(.+?)\s*$')
TURN_RE = re.compile(r'^(.{1,80}?) \(([^()]{0,120})\):\s?(.*)$')


def parse_inbox(path):
    meta, rows, cur = {}, [], None
    for line in open(path, encoding='utf-8', errors='replace').read().splitlines():
        m = HEAD_RE.match(line)
        if m and not rows:
            meta[m.group(1).lower()] = m.group(2)
            continue
        t = TURN_RE.match(line)
        if t:
            cur = {'speaker': t.group(1).strip(), 'role': t.group(2).strip(), 'text': t.group(3).strip()}
            rows.append(cur)
        elif cur is not None and line.strip():
            cur['text'] += ' ' + line.strip()
    return meta, rows


def ingest(paths, out, stage, routes_log):
    done = []
    for p in paths:
        meta, rows = parse_inbox(p)
        sym, cd, fq = (meta.get('sym') or '').upper(), meta.get('call_date', ''), meta.get('fiscal_q', '')
        why = None
        if not (sym and re.match(r'\d{4}-\d{2}-\d{2}$', cd) and re.match(r'FY\d{4}Q[1-4]$', fq)):
            why = '머리(sym·call_date·fiscal_q) 틀림'
        elif len(rows) < 8 or sum(len(r['text'].split()) for r in rows) < 2500:
            why = f'발언 {len(rows)}줄 — 너무 짧음(2,500단어 아래)'
        route = meta.get('route', 'M-manual')
        if why:
            routes_log(t=sym or os.path.basename(p), fq=fq, route=route, url=meta.get('url', ''), result='bad', note=why)
            bad = os.path.join(os.path.dirname(p), 'bad')
            os.makedirs(bad, exist_ok=True)
            shutil.move(p, os.path.join(bad, os.path.basename(p)))
            done.append({'sym': sym, 'call_date': cd, 'result': 'bad', 'why': why, 'route': route})
            continue
        c = {'sym': sym, 'company': meta.get('company'), 'call_date': cd, 'fiscal_q': fq, 'q_num': int(fq[-1]), 'date_src': 'inbox'}
        res = write_call(c, rows, meta.get('source') or route, meta.get('url', ''), route, out, stage,
                         {'fetched_by': meta.get('by', '')})
        routes_log(t=sym, fq=fq, route=route, url=meta.get('url', ''), result='ok', note=f"inbox {meta.get('by', '')}")
        ok = os.path.join(os.path.dirname(p), 'done')
        os.makedirs(ok, exist_ok=True)
        shutil.move(p, os.path.join(ok, os.path.basename(p)))
        done.append({'sym': sym, 'call_date': cd, **res})
    return done


# ---------- 본체 ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--tickers', default='')
    ap.add_argument('--top', type=int, default=100)
    ap.add_argument('--back', type=int, default=3, help='최근 콜 앞으로 몇 분기 더 메울지')
    ap.add_argument('--state', default='')
    ap.add_argument('--no-drive', action='store_true')
    a = ap.parse_args()
    key = (os.environ.get('ALPHAVANTAGE_KEY') or '').strip()
    out = os.path.join(a.ledger, 'digest', 'calls')
    os.makedirs(out, exist_ok=True)
    state = a.state or os.path.join(out, '.state')
    cache = os.path.join(state, 'sec')
    os.makedirs(cache, exist_ok=True)
    inbox = os.path.join(WORK, 'inbox')
    try:
        os.makedirs(inbox, exist_ok=True)
        os.chmod(WORK, 0o2775); os.chmod(inbox, 0o2775)
    except OSError:
        inbox = None
    quota = Quota(state)
    qmap = jload(os.path.join(state, 'av_qmap.json'), {})      # 티커별로 맞은 분기 방식(fiscal|calendar)
    cov_p = os.path.join(out, '_coverage.json')
    cov = jload(cov_p, {})                                    # 'SYM|발표일' → {result, tries:[날짜], …}
    status = {'at': dt.datetime.now(UTC).isoformat(timespec='seconds'), 'contract': 'claude/어닝콜-받는자리-계약-2026-12-05.md',
              'got': [], 'inbox': [], 'av': {}}
    routes = open(os.path.join(out, '_routes.jsonl'), 'a', encoding='utf-8')

    def log(**kw):
        routes.write(json.dumps(scrub({'at': dt.datetime.now(UTC).isoformat(timespec='seconds'), **kw}), ensure_ascii=False) + '\n')

    tmp = tempfile.mkdtemp(prefix='earn-')
    stage = os.path.join(tmp, 'up')
    os.makedirs(stage)
    try:
        # ① 들어온 함
        paths = sorted(glob.glob(os.path.join(inbox, '*.txt'))) if inbox else []
        if inbox and not a.no_drive:
            paths += drive_inbox_pull(inbox)
        status['inbox'] = ingest(sorted(set(paths)), out, stage, log)
        for x in status['inbox']:
            if x.get('result') == 'ok':
                cov[f"{x['sym']}|{x['call_date']}"] = {'result': 'ok', 'route': x['route']}

        # 대상 칸 만들기
        rows = top100_rows()
        rank = {r['t']: r['rank'] for r in rows}
        syms = [s.strip().upper() for s in a.tickers.split(',') if s.strip()] or \
               [r['t'] for r in sorted(rows, key=lambda r: r['rank'])[:a.top]]
        cells, sec_fail = [], {}
        for sym in syms:
            calls, why = sec_calls(sym, a.back, cache)
            if not calls:
                sec_fail[sym] = why
                continue
            for depth, c in enumerate(calls):
                c['depth'], c['rank'] = depth, rank.get(sym, 999)
                cells.append(c)

        def due(c):
            k = f"{c['sym']}|{c['call_date']}"
            v = cov.get(k, {})
            if v.get('result') == 'ok' or os.path.exists(os.path.join(out, f"{c['call_date']}-{c['sym']}.json")):
                return False
            tries = v.get('tries', [])
            if not tries:
                return True
            last = dt.date.fromisoformat(tries[-1])
            age = (TODAY - dt.date.fromisoformat(c['call_date'])).days
            if age <= 14 + 14:  # 새 콜: D+1·2·4·7·14
                n = len(tries)
                return n <= len(RETRY_DAYS) and (TODAY - dt.date.fromisoformat(tries[0])).days >= RETRY_DAYS[min(n, len(RETRY_DAYS)) - 1]
            return len(tries) < 2 and (TODAY - last).days >= OLD_RETRY

        def exhausted(c):
            v = cov.get(f"{c['sym']}|{c['call_date']}", {})
            if v.get('result') != 'empty':
                return False
            n = len(v.get('tries', []))
            age = (TODAY - dt.date.fromisoformat(c['call_date'])).days
            return n > len(RETRY_DAYS) if age <= 28 else n >= 2

        new = [c for c in cells if (TODAY - dt.date.fromisoformat(c['call_date'])).days <= 14]
        old = [c for c in cells if c not in new]
        order = sorted(new, key=lambda c: c['rank']) + sorted(old, key=lambda c: (c['depth'], c['rank']))
        queue = [c for c in order if due(c)]

        # ②·③ Alpha Vantage
        for c in queue:
            if not key:
                status['av']['stop'] = 'ALPHAVANTAGE_KEY 없음'
                break
            if quota.left() <= 0:
                status['av']['stop'] = 'limit' if quota.blocked else f'오늘 {AV_CAP}회 다 씀'
                break
            k = f"{c['sym']}|{c['call_date']}"
            mode = qmap.get(c['sym'])
            cands = [c['fiscal'], c['calendar']] if mode != 'calendar' else [c['calendar'], c['fiscal']]
            if not mode:
                cands.append(prev_q(c['fiscal']))
            cands = list(dict.fromkeys(cands))[: (1 if mode else 3)]
            turns, got_q = None, None
            for q in cands:
                if quota.left() <= 0:
                    break
                time.sleep(AV_GAP)
                t0 = time.time()
                turns, url, res, note = av_transcript(c['sym'], q, key)
                quota.use()
                if res == 'rate' and quota.left() > 0:
                    time.sleep(8)
                    turns, url, res, note = av_transcript(c['sym'], q, key)
                    quota.use()
                log(t=c['sym'], call_date=c['call_date'], fq=q, route='R1-alphavantage', url=url, result=res,
                    ms=int((time.time() - t0) * 1000), note=note)
                if res in ('limit', 'premium', 'rate'):
                    quota.blocked = True
                    status['av']['stop'] = f'{res}: {note}'
                    break
                if turns:
                    got_q = q
                    break
            if quota.blocked and not turns:
                break
            v = cov.setdefault(k, {})
            if turns:
                rws = to_rows(turns)
                prepared, _ = split(rws)
                if q_check_of(prepared, c['q_num']) == 'mismatch' and not mode and got_q == prev_q(c['fiscal']):
                    # 앞 분기 콜을 잘못 집었을 수 있음 → 받지 않고 기록만
                    v.update(result='empty', note='앞 분기 후보만 응답(분기 불일치)')
                    v.setdefault('tries', []).append(TODAY.isoformat())
                    continue
                qmap[c['sym']] = 'fiscal' if got_q == c['fiscal'] else ('calendar' if got_q == c['calendar'] else qmap.get(c['sym'], ''))
                res = write_call(c, rws, 'Alpha Vantage EARNINGS_CALL_TRANSCRIPT', url, 'R1-alphavantage', out, stage,
                                 {'av_quarter': got_q})
                cov[k] = {'result': 'ok', 'route': 'R1-alphavantage', 'fiscal_q': c['fiscal_q'], 'q_check': res['q_check']}
                status['got'].append({'sym': c['sym'], 'call_date': c['call_date'], 'fiscal_q': c['fiscal_q'], **res})
            elif not quota.blocked:
                v.update(result='empty', fiscal_q=c['fiscal_q'], tried_q=cands)
                v.setdefault('tries', []).append(TODAY.isoformat())

        # 빈 칸 목록(GPT·제미나이 몫): 재시도가 끝났거나 SEC로 날짜를 못 정한 칸
        missing = []
        for c in order:
            k = f"{c['sym']}|{c['call_date']}"
            v = cov.get(k, {})
            if exhausted(c):
                missing.append({'sym': c['sym'], 'rank': c['rank'], 'company': c.get('company'), 'call_date': c['call_date'],
                                'fiscal_q': c['fiscal_q'], 'date_src': c['date_src'], 'why': v.get('note') or 'Alpha Vantage 빈 응답(재시도 끝)'})
        for sym, why in sec_fail.items():
            missing.append({'sym': sym, 'rank': rank.get(sym, 999), 'call_date': None, 'fiscal_q': None, 'why': why})
        for c in old:  # 외국 기업(또는 SEC로 지난 발표일을 못 찾은 회사)은 최근 1콜만 잡히므로 그 앞 분기도 빈 칸으로
            if c['date_src'] == 'TOP100 earn' and c['depth'] == 0 and a.back:
                missing.append({'sym': c['sym'], 'rank': c['rank'], 'call_date': None, 'fiscal_q': f'{c["fiscal_q"]} 앞 {a.back}분기',
                                'why': 'SEC 8-K 2.02로 지난 발표일을 못 찾음(외국 기업 6-K 등) — 앞 분기들'})
        missing.sort(key=lambda m: (m['rank'], m.get('call_date') or ''))

        total = len(order)
        have = sum(1 for c in order if cov.get(f"{c['sym']}|{c['call_date']}", {}).get('result') == 'ok'
                   or os.path.exists(os.path.join(out, f"{c['call_date']}-{c['sym']}.json")))
        latest = [c for c in order if c['depth'] == 0]
        have_latest = sum(1 for c in latest if cov.get(f"{c['sym']}|{c['call_date']}", {}).get('result') == 'ok'
                          or os.path.exists(os.path.join(out, f"{c['call_date']}-{c['sym']}.json")))
        status['progress'] = {'cells': total, 'have': have, 'latest_have': have_latest, 'latest_of': len(latest),
                              'missing': len(missing), 'queue_left': max(0, len([c for c in order if due(c)])),
                              'av_used_today': AV_CAP - quota.left() if not quota.blocked else 'blocked'}
        jsave(cov_p, cov)
        jsave(os.path.join(state, 'av_qmap.json'), qmap)
        jsave(os.path.join(out, '_missing.json'), {'at': status['at'], 'items': missing})
        jsave(os.path.join(out, '_status.json'), status)
        if os.path.isdir(WORK):
            try:
                jsave(os.path.join(WORK, '_missing.json'), {'at': status['at'], 'items': missing})
            except OSError:
                pass
        if not a.no_drive:
            routes.flush()
            for extra in ('_status.json', '_coverage.json', '_missing.json', '_routes.jsonl'):
                shutil.copy(os.path.join(out, extra), os.path.join(stage, extra))
            status['drive'] = drive_push(stage)
            jsave(os.path.join(out, '_status.json'), status)
    finally:
        routes.close()
        shutil.rmtree(tmp, ignore_errors=True)
    print(json.dumps({k: status.get(k) for k in ('progress', 'av', 'drive')} | {'got': len(status['got']), 'inbox': len(status['inbox'])}, ensure_ascii=False))


if __name__ == '__main__':
    main()
