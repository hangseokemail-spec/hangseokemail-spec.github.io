#!/usr/bin/env python3
"""미국 회사 공시를 바로 읽는다. EdgarTools(MIT, github.com/dgunning/edgartools)를 우리 물음 일곱 가지에 맞춰 감쌌다. 열쇠와 AI를 쓰지 않는다.

  서버에서만 돈다(SEC가 연락처를 요구하고 그 값 SEC_UA는 서버에만 있다). 물음은 edgar_ask.py로 보낸다.
  임원 COHR --건 40                                                   임원이 시장에서 산 것과 판 것, 미리 정한 계획인지
  … 큰손 1067983                                                      큰손(CIK 번호)의 지난 분기 대비 보유 변화
  … 주석 COHR --낱말 debt                                             최근 10-Q의 주석(--양식 10-K 로 연차)
  … 위험 COHR                                                         올해 연차보고서의 위험 항목에 새로 생기고 사라진 문단
  … 찾기 COHR --낱말 "material weakness" --양식 10-K                   공시 본문에서 낱말 둘레
  … 이유 COHR --날 2026-12-07                                          그날 앞뒤로 회사가 낸 8-K와 무엇에 관한 것인지
  … 맞대기 COHR                                                        이익과 현금이 어디서 왔는지 세 표를 견줌(tie.py)

연락처는 환경값 SEC_UA만 쓴다. 없으면 멈춘다. 지어낸 메일이나 새 메일을 적지 않는다.
한 번에 한 회사씩 부른다. SEC는 1초 10번까지만 받고, 막히면(429) 10분 쉰다.
"""
import argparse, difflib, os, re, sys, tempfile

os.environ['EDGAR_IDENTITY'] = os.environ.get('SEC_UA', '').strip()
# 받은 원문이 서버에 쌓이지 않게 작업이 끝나면 비는 자리에 둔다
os.environ.setdefault('EDGAR_LOCAL_DATA_DIR', os.path.join(tempfile.gettempdir(), 'edgar'))


def won(x):
    return f'{x / 1e6:,.1f}백만 달러'


def insiders(tk, n):
    """시장에서 산 것(P)과 판 것(S)만 센다. 받은 주식, 스톡옵션 바꾸기, 세금으로 뗀 것은 매매가 아니다."""
    from edgar import Company
    rows, other = [], {}
    for f in Company(tk).get_filings(form='4', amendments=False).head(n):
        s = f.obj().get_ownership_summary()
        for t in getattr(s, 'transactions', []):
            if t.code in ('P', 'S') and t.security_type == 'non-derivative':
                rows.append((str(f.filing_date), str(s.reporting_date), s.insider_name, s.position, t.code,
                             t.shares_numeric or 0, t.value_numeric or 0, planned(s)))
            else:
                other[t.code] = other.get(t.code, 0) + 1
    return rows, other


def planned(s):
    """미리 정한 계획(10b5-1)으로 판 것인가. 네모 칸이 없던 때(2023년 4월 앞)는 각주에서 찾는다."""
    if s.aff10b5_one or re.search(r'10b5-?1', s.all_footnotes_text or ''):
        return '계획'
    return '계획 표시 없음'


def show_insiders(a):
    rows, other = insiders(a.누구, a.건)
    print(f'{a.누구} 최근 임원 신고 {a.건}건. 공시한 날 / 거래한 날 / 누가 / 산 것·판 것 / 주식 수 / 금액 / 계획')
    for d, r, who, pos, c, sh, v, p in rows:
        print(f'{d} | {r} | {who}({pos}) | {"샀다" if c == "P" else "팔았다"} | {sh:,.0f} | {won(v)} | {p}')
    for c, ko in (('P', '산 것'), ('S', '판 것')):
        m = [x for x in rows if x[4] == c]
        print(f'{ko}: {len(m)}줄, {len({x[2] for x in m})}명, {won(sum(x[6] for x in m))}'
              + (f'(그 가운데 계획 {won(sum(x[6] for x in m if x[7] == "계획"))})' if c == 'S' else ''))
    print('매매로 세지 않은 줄(부호별):', other or '없음')


def merge(orig, more):
    """고침 공시가 '새로 드러낸 보유'면 더하고, '다시 낸 것'이면 바꾼다."""
    import pandas as pd
    parts = [orig.infotable]
    for m in more:
        parts = parts + [m.infotable] if m.amendment_type == 'NEW HOLDINGS' else [m.infotable]
    t = pd.concat(parts)
    t['PutCall'] = t['PutCall'].fillna('') if 'PutCall' in t else ''
    return t.groupby(['Cusip', 'PutCall']).agg(이름=('Issuer', 'first'), 주식=('SharesPrnAmount', 'sum'), 금액=('Value', 'sum'))


def show_big(a):
    from edgar import Company
    by = {}
    for f in Company(int(a.누구)).get_filings(form='13F-HR').head(8):
        by.setdefault(str(f.report_date if hasattr(f, 'report_date') else f.obj().report_period), []).append(f)
    q = sorted(by, reverse=True)[:2]
    tabs = []
    for k in q:
        fs = sorted(by[k], key=lambda f: str(f.filing_date))
        o = [f.obj() for f in fs]
        tabs.append(merge(o[0], o[1:]))
        print(f'{k} 기준, 공시한 날 {", ".join(str(f.filing_date) for f in fs)}, 종목 {len(tabs[-1])}개, 합 {won(tabs[-1].금액.sum())}')
    j = tabs[0].join(tabs[1], how='outer', rsuffix='앞').fillna({'주식': 0, '주식앞': 0, '금액': 0, '금액앞': 0})
    j['이름'] = j['이름'].fillna(j['이름앞'])
    j['늘어남'] = j.주식 - j.주식앞
    j = j[j.늘어남 != 0]
    j['크기'] = j[['금액', '금액앞']].max(axis=1)
    for (cus, pc), r in j.sort_values('크기', ascending=False).head(a.건).iterrows():
        how = '새로 삼' if r.주식앞 == 0 else '다 팖' if r.주식 == 0 else f'{r.늘어남 / r.주식앞:+.0%}'
        print(f'{r.이름} {pc} | {how} | {r.주식앞:,.0f} → {r.주식:,.0f}주 | {won(r.금액)}')
    print('분기 끝에서 45일까지 늦게 나오는 자료다. 그 사이 이미 바뀌었을 수 있고, 공매도와 현금은 없다.')


def report(tk, form, i=0):
    from edgar import Company
    f = Company(tk).get_filings(form=form, amendments=False)[i]
    return f, f.obj()


def show_note(a):
    f, r = report(a.누구, a.양식)
    hits = r.notes.search(a.낱말)[:3] if a.낱말 else []
    print(f'{a.누구} {a.양식} {f.filing_date} {f.homepage_url}')
    if not hits:
        print('주석 제목:', *[n.title for n in r.notes], sep='\n- ')
    for n in hits:
        print(f'\n## {n.title}\n{(n.text or "")[:a.길이]}')


def paras(t):
    return [re.sub(r'\s+', ' ', p).strip() for p in re.split(r'\n\s*\n', t or '') if len(p.strip()) > 80]


def fresh(new, old, cut=0.6):
    """old에 비슷한 문단이 없는 new의 문단. 낱말 겹침으로 먼저 거르고 글자로 다시 본다."""
    bag = [(set(o.lower().split()), o) for o in old]
    out = []
    for p in new:
        w = set(p.lower().split())
        near = sorted(bag, key=lambda b: -len(w & b[0]) / max(1, len(w | b[0])))[:2]
        if not any(len(w & b) / max(1, len(w | b)) > cut or difflib.SequenceMatcher(None, p, o, autojunk=False).ratio() > cut + .15 for b, o in near):
            out.append(p)
    return out


def show_risk(a):
    (f1, r1), (f0, r0) = report(a.누구, '10-K'), report(a.누구, '10-K', 1)
    n, o = paras(r1.risk_factors), paras(r0.risk_factors)
    if min(len(n), len(o)) < 5:
        sys.exit(f'위험 항목이 너무 짧다(올해 {len(n)}문단, 지난해 {len(o)}문단). 다른 문서를 가리키는 것일 수 있으니 원문을 연다: {f1.homepage_url}')
    for name, x in ((f'{f1.filing_date}에 새로 생긴 문단', fresh(n, o)), (f'{f0.filing_date}에는 있었는데 사라진 문단', fresh(o, n))):
        print(f'\n# {name} {len(x)}개')
        for p in x[:a.건]:
            print('-', p[:a.길이])


def show_find(a):
    f, _ = report(a.누구, a.양식)
    t = re.sub(r'\s+', ' ', f.text())
    at = [m.start() for m in re.finditer(re.escape(a.낱말), t, re.I)]
    print(f'{a.누구} {a.양식} {f.filing_date} {f.homepage_url}\n「{a.낱말}」 {len(at)}번')
    last = -999
    for i in at:
        if i - last > 300 and a.건 > 0:
            print('-', t[max(0, i - 200):i + 300]); last = i; a.건 -= 1


ITEMS = {'1.01': '중요한 계약', '1.02': '계약 끝남', '1.05': '해킹 사고', '2.01': '인수나 매각을 마침', '2.02': '실적 발표', '2.03': '빚을 짐',
         '2.05': '구조조정', '2.06': '자산 가치 깎음', '3.01': '상장 요건', '3.02': '새 주식을 팖', '4.01': '회계법인 바꿈', '4.02': '앞 재무제표를 믿지 말 것',
         '5.02': '임원이나 이사 바뀜', '5.07': '주주총회 결과', '7.01': '투자자에게 알림', '8.01': '그 밖의 일'}


def show_why(a):
    """그날에서 사흘 앞부터 이틀 뒤까지의 8-K. 같은 때 나왔다는 것이지 주가가 그것 때문에 움직였다는 뜻은 아니다."""
    import datetime as dt
    from edgar import Company
    d = dt.date.fromisoformat(a.날)
    fs = Company(a.누구).get_filings(form='8-K', filing_date=f'{d - dt.timedelta(3)}:{d + dt.timedelta(2)}')
    print(f'{a.누구} {a.날} 앞뒤 8-K {len(fs) if fs else 0}건. 때가 겹친다는 것뿐이고 이유라는 증거는 아니다.')
    for f in list(fs or [])[:6]:
        o = f.obj()
        its = [re.sub(r'[^0-9.]', '', str(i)) for i in (o.items or [])]
        print(f'\n- {f.filing_date} | {", ".join(i + " " + ITEMS.get(i, "") for i in its if i != "9.01")} | {f.homepage_url}')
        for i in its:
            if i != '9.01':
                print(' ', re.sub(r'\s+', ' ', str(o['Item ' + i] or ''))[:a.길이])


def show_tie(a):
    import json, urllib.request
    from edgar import Company
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import tie
    c = Company(a.누구)
    r = urllib.request.Request(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{int(c.cik):010d}.json', headers={'User-Agent': os.environ['EDGAR_IDENTITY']})
    tie.show(c.name, json.load(urllib.request.urlopen(r, timeout=60)))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('무엇', choices=['임원', '큰손', '주석', '위험', '찾기', '이유', '까닭', '맞대기'])
    p.add_argument('누구'); p.add_argument('--낱말', default=''); p.add_argument('--양식', default='10-Q')
    p.add_argument('--날', default='')
    p.add_argument('--건', type=int, default=20); p.add_argument('--길이', type=int, default=700)
    a = p.parse_args()
    if not os.environ['EDGAR_IDENTITY']:
        sys.exit('SEC_UA가 없다. 서버에서 돌린다: 비공개 장부 filings/ask/에 물음을 올린다(edgar_ask.py)')
    if a.무엇 in ('이유', '까닭') and not re.fullmatch(r'\d{4}-\d\d-\d\d', a.날):
        p.error('이유에는 --날 2026-12-07 처럼 날짜가 있어야 한다')
    if a.무엇 == '찾기' and not a.낱말:
        p.error('찾기에는 --낱말이 있어야 한다')
    {'임원': show_insiders, '큰손': show_big, '주석': show_note, '위험': show_risk, '찾기': show_find, '이유': show_why, '까닭': show_why, '맞대기': show_tie}[a.무엇](a)
