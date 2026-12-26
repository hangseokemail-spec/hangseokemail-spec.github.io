#!/usr/bin/env python3
"""8-K에서 두 가지만 본다 → fund/extra/_k8.json
  1. 실적 발표(2.02): 저울이 쓰는 분기보다 새 분기의 실적이 이미 나왔나. 나왔으면 화면에 '새 실적 반영 전'이라고 적는다. 답은 그대로 둔다
  2. 파산 절차(1.03)와 '예전 재무제표를 믿지 말라'(4.02): 계산의 바탕이 무효가 된 일. 원문을 대조해 이 회사의 일이고 우리가 쓰는 기간이 맞으면 판정을 멈춘다(2026-12-25 아스트라와 협의, SCORING.md)
  eight.py update   서버에서 날마다(extra.py가 부름). SEC_UA가 있어야 원문을 받는다"""
import datetime as dt, html, json, os, re, sys, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import collect, pool
D = dt.date.fromisoformat
OUT = pool.EXTRA + '/_k8.json'
NEXT = 98          # 앞 분기 끝에서 새 분기 실적이 나오기까지 가장 짧은 날수(분기 91일 + 일주일). 그보다 이르면 월간 매출 같은 다른 발표다
STOP = {'1.03': '파산 절차', '4.02': '재무제표를 믿을 수 없다는 공시'}
MON = {m: i for i, m in enumerate('January February March April May June July August September October November December'.split(), 1)}
OUTOF = re.compile(r'\bemerged\s+from\b[^.]{0,80}(chapter\s+11|bankruptcy)|\b(plan|effective\s+date)\b[^.]{0,120}\b(became|has\s+become|was)\s+effective\b|\beffective\s+date\b[^.]{0,60}\boccurred\b', re.I)
ON = False         # 꺼 둠. 1.03과 4.02가 나온 회사에는 확인하는 중이라고만 적고 판정은 멈추지 않는다. 반례 시험과 실제 공시로 재 본 뒤에 켠다(SCORING.md)
SHOW = 180         # 꺼 둔 동안 '공시 확인 중'을 보이는 날수
_M = {}

def data():
    if 't' not in _M:
        try: _M['t'] = json.load(open(OUT))['t']
        except (FileNotFoundError, ValueError): _M['t'] = {}
    return _M['t']

def plain(b):
    s = re.sub(r'<(style|script|ix:header)\b.*?</\1>', ' ', b.decode('utf-8', 'replace') if isinstance(b, bytes) else b, flags=re.S | re.I)
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', s)).split())

def item(text, no):
    """8-K 본문에서 그 항목의 글. 항목이 끝나는 자리는 다음 'Item n.nn'이나 서명"""
    head = r'(?<!\bthis )(?<!\bin )(?<!\bunder )(?<!\bof )(?<!\bto )(?<!\band )(?<!\bsee )(?<!\bby )(?<!\bsuch )'   # '이 항목 4.02에서 밝힌 일'처럼 본문 속에서 가리키는 말은 제목이 아니다
    out = ''
    for x in re.finditer(rf'{head}Item\s*{re.escape(no)}\b', text, re.I):
        s = text[x.start():]; e = re.search(rf'{head}Item\s*\d\.\d\d\b|\bSIGNATURES?\b', s[12:], re.I); s = s[:12 + e.start()] if e else s
        if len(s) > len(out): out = s                                            # 차례에 한 번, 본문에 한 번 나오면 긴 쪽이 본문이다
    return out

def ends(s):
    """글에 적힌 기간들. '2025 회계연도'처럼 해만 적힌 것은 그 해 전체로 본다. 결론을 내린 날과 제출한 날은 기간이 아니라서 뺀다"""
    s = re.sub(r'\b(on|dated|filed|since|effective)\s+(' + '|'.join(MON) + r')\s+\d{1,2},\s+20\d\d', ' ', s, flags=re.I)
    d = {f'{y}-{MON[m.capitalize()]:02d}' for m, y in re.findall(r'\b(' + '|'.join(MON) + r')\s+\d{1,2},\s+(20\d\d)', s, re.I)}
    return d, set(re.findall(r'(?:fiscal(?:\s+years?)?|years?\s+ended?|annual)\D{0,40}(20\d\d)', s, re.I))

def judge(no, text, name, used):
    """이 회사의 일이고 우리 계산에 닿으면 'stop', 아니면 'no', 원문으로 가릴 수 없으면 'look'. used = 계산에 쓰는 분기 끝(YYYY-MM-DD) 목록"""
    s = item(text, no)
    if len(s) < 80: return 'look'
    if no == '4.02':
        if not re.search(r'(should\s+no\s+longer|can\s*not|could\s+no\s+longer|not)\s+be\s+relied\s+upon|non-?reliance', s, re.I): return 'look'
        d, y = ends(s)
        if not d and not y: return 'look'
        return 'stop' if any(u[:7] in d or u[:4] in y for u in used) else 'no'
    me = re.escape(re.split(r'[\s,.]+', re.sub(r'^the\s+', '', name or '', flags=re.I).strip())[0]) if name else None
    act = r'(filed|commenced|initiated|entered|appointed)[^.]{0,160}(chapter\s+(7|11)|bankruptcy|receiver|liquidat)'
    for x in re.split(r'(?<=[.;])\s+', re.sub(r'\b(Corp|Inc|Co|Ltd|No|U\.S)\.', r'\1', s)):
        if re.search(act, x, re.I):
            who = x[:re.search(act, x, re.I).start()]
            if re.search(r"\b(not|no|never|neither|nor|may|might|could|would|if|unless|n't)\b", who[-60:] + ' ' + re.search(act, x, re.I)[0], re.I): continue      # 신청하지 않았다, 신청할 수 있다
            who = re.split(r',?\s*(?:\band|\btogether\s+with|\balong\s+with)\s+(?:certain|each|all|some|several|its|their|substantially)\b', who, flags=re.I)[0]      # '회사와 그 자회사들이'의 앞쪽이 이 회사인지 본다
            if re.search(r'subsidiar|affiliate|joint\s+venture|customer|tenant|supplier', who, re.I): return 'look'
            if me and re.search(rf'\b({me}|the\s+(company|registrant|corporation|debtors?))\b', who, re.I): return 'stop'
    return 'look'

def update(seconds=420, fetch=None, get=None, today=None):
    get_ = get
    sys.path.insert(0, pool.HUB + '/stock/tools'); import fetch_fund as ff
    fetch, get = fetch or ff.get_archive, get or collect.get; T = {t: dict(x) for t, x in data().items()}; now = today or dt.date.today(); t0 = time.time(); err = []; n = 0
    import listed
    names = sorted(set((pool.sets() or {}).get('sp500', [])) | set(listed.load()), key=lambda t: T.get(t, {}).get('at', ''))   # 오래 못 본 회사부터
    ids = {v['ticker'].upper().replace('.', '-'): (v['cik_str'], v['title']) for v in get('https://www.sec.gov/files/company_tickers.json').values()}
    for t in names:
        if time.time() - t0 > seconds: break
        try:
            cik, title = ids[t]; r = (get(f'https://data.sec.gov/submissions/CIK{int(cik):010d}.json') or {}).get('filings', {}).get('recent', {})
            K = [i for i, f in enumerate(r['form']) if f == '8-K']; its = lambda i: [x.strip() for x in (r['items'][i] or '').split(',')]
            old = {x['id']: x for x in T.get(t, {}).get('stop', [])}; stop = []
            for i in K:
                for no in STOP:
                    if no not in its(i) or (now - D(r['filingDate'][i])).days > 730: continue
                    k = f"{r['accessionNumber'][i]}:{no}"; x = old.get(k)
                    if not x or not x.get('text'):
                        u = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{r['accessionNumber'][i].replace('-', '')}/{r['primaryDocument'][i]}"; b = fetch(u)
                        x = dict(id=k, no=no, d=r['filingDate'][i], url=u, text=item(plain(b), no)[:6000] if b else '')
                    stop.append(x)
            T[t] = dict(at=now.isoformat(), name=title, earn=sorted({r['filingDate'][i] for i in K if '2.02' in its(i)})[-3:], stop=stop, fixed=max((r['filingDate'][i] for i, f in enumerate(r['form']) if f in ('10-K/A', '10-Q/A') and (r.get('isXBRLNumeric') or [1] * (i + 1))[i]), default=None), annual=max((r['filingDate'][i] for i, f in enumerate(r['form']) if f == '10-K'), default=None)); n += 1   # 숫자가 없는 수정본(임원 보수만 고친 10-K/A)은 고친 재무제표가 아니다
        except Exception as e: err.append(f'{t}: {e}'[:100])
    if n:
        _M['t'] = T; os.makedirs(os.path.dirname(OUT), exist_ok=True)
        json.dump(dict(updated=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), t=dict(sorted(T.items()))), open(OUT + '.tmp', 'w'), ensure_ascii=False, separators=(',', ':')); os.replace(OUT + '.tmp', OUT)
    asked = listed.ask(pool.HUB, now.isoformat()) if not get_ else []
    print('8-K', n, '곳 봄, 전체', len(T), '오류', len(err), err[:5], asked)

def cal(t):
    """실적 달력에서 매출이 이미 나온 날들. 8-K를 아직 못 받은 회사에 쓴다"""
    if 'cal' not in _M:
        _M['cal'] = {}
        try:
            j = json.load(open(f'{pool.HUB}/core/data/earnings_cal.json'))
            for r in j['rows']:
                x = dict(zip(j['cols'], r))
                if x.get('revenueActual'): _M['cal'].setdefault(x['symbol'], []).append(x['date'])
        except Exception: pass
    return _M['cal'].get(t, [])

def fresh(t, end, today, ends=()):
    """저울이 쓰는 마지막 분기(end) 뒤에 나온 새 분기의 실적 발표일. 없으면 None. 월간 매출 발표나 지난 분기 이야기는 세지 않는다.
    ends = 계산에 쓴 분기 끝들. 한 해 전 같은 분기의 끝에서 새 분기의 끝을 짐작해, 한 분기가 16주인 회사(코스트코)의 월간 매출을 실적으로 잘못 보지 않는다"""
    y = [(D(e) - D(end)).days + 364 for e in ends if 50 <= (D(e) - D(end)).days + 364 <= 130]; gap = max(NEXT, min(y) + 7) if y else NEXT
    early = min(y) + 1 if y else NEXT                                            # 실적 달력은 분기 실적만 적으니 새 분기가 끝난 다음 날부터 센다
    L = [d for E, g in ((data().get(t, {}).get('earn', []), gap), (cal(t), early)) for d in E if (D(d) - D(end)).days >= g and d <= today]
    return min(L) if L else None

def stopped(t, used):
    """판정을 멈출 일. {no, d, url, sure}. sure가 아니면 멈추지 않고 확인하는 중이라고만 적는다"""
    x = data().get(t) or {}; out = None
    for s in sorted(x.get('stop', []), key=lambda s: s['d']):
        if s['no'] == '4.02' and ((x.get('fixed') or '') >= s['d'] or (x.get('annual') or '') > s['d']): continue         # 고친 재무제표가 나왔다
        if s['no'] == '1.03' and OUTOF.search(s.get('text') or ''):                 # 파산 절차를 마쳤다
            out = None if out and out['no'] == '1.03' else out; continue
        j = judge(s['no'], s['text'], x.get('name'), used) if s.get('text') else 'look'
        if j != 'no' and not (out and out['sure']): out = dict(no=s['no'], d=s['d'], url=s['url'], sure=j == 'stop')
    return out

if __name__ == '__main__': update()
