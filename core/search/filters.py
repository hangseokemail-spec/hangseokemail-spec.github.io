"""물음과 발행 글에 같은 회사 이름표를 쓴다."""
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

CORE = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def company_table():
    radar = CORE / 'radar'
    chains = read(radar / 'chains.json')
    names = chains['names']
    english = read(radar / 'link_names.json')['names']
    for row in read(radar / 'universe.json')['entries']:
        t = row['ticker']
        names.setdefault(t, row['name'])
        if row.get('en'):
            english.setdefault(t, []).append(re.sub(r' (Inc|Corp|Ltd|plc|ADR)\.?$', '', row['en']))

    # 레이더 명부 밖 카드도 같은 형식으로 표시한다(회사 표 us_profile, stock·chart 명부 등).
    for t, ko, en in [
        ('ACN', '액센추어', 'Accenture'), ('APP', '앱러빈', 'AppLovin'), ('BUD', 'AB인베브', 'Anheuser-Busch InBev'),
        ('FCEL', '퓨얼셀에너지', 'FuelCell Energy'), ('HDB', 'HDFC 은행', 'HDFC Bank'),
        ('HEI', '하이코', 'HEICO'), ('JBL', '자빌', 'Jabil'), ('LEN', '레나', 'Lennar'),
        ('WMB', '윌리엄스', 'Williams Companies')]:
        names.setdefault(t, ko)
        english.setdefault(t, [en])
    aliases = dict(chains['alias'])
    aliases.update({'삼성': '005930.KS', '하이닉스': 'SKHY', '알파벳': 'GOOGL', '마소': 'MSFT',
                    '오픈AI': 'OPENAI', '앤트로픽': 'ANT', 'Rocket Lab': 'RKLB', 'AST SpaceMobile': 'ASTS'})
    for t, name in names.items():
        for label in [name, *english.get(t, [])]:
            aliases[label] = t
    # 영문 이름은 대소문자 무시. 일반 단어와 겹치는 티커는 $로 명시.
    ambiguous = set('APP ARM CAT COP COST DE HD IT MA MS NOW ON PM SHOP SNOW TM WELL'.split())
    labels = {k.lower(): v for k, v in aliases.items()
              if k.upper() not in ambiguous and k.lower() not in ('비자', 'visa', 'shell', 'progressive')}
    tickers = {t for t in names if len(t) > 1 and t not in ambiguous}
    labels.update({'$' + t.lower(): t for t in names if len(t) > 1})

    def pattern(keys):
        return '|'.join(re.escape(k) for k in sorted(keys, key=len, reverse=True))

    rx = re.compile(r'(?<![\w$])(?:(?i:' + pattern(labels) + ')|' + pattern(tickers) +
                    r')(?=(?:은|는|이|가|을|를|의|에|에서|도|와|과|랑|하고|로|으로|만|보다|까지|부터|한테|인데)?(?!\w))')
    return names, labels, rx


NAMES, LABELS, COMPANY = company_table()


def companies(text):
    return {LABELS.get(m[0].lower(), m[0]) for m in COMPANY.finditer(text)}


def company(ticker):
    name = NAMES.get(ticker, ticker)
    return f'{name} {ticker}' if name != ticker else ticker


def calendar_q(day):
    return f'FY{day.year}Q{(day.month - 1) // 3 + 1}'


def period(text, today=None):
    """(발행일 접두어, 회계분기). 연도 없는 월은 최근에 시작한 달, 지난 N분기는 직전 완료분."""
    today = today or datetime.now(timezone(timedelta(hours=9))).date()
    full = re.search(r'(?<!\d)(20\d\d)[./-](\d{1,2})(?:[./-](\d{1,2}))?(?!\d)', text)
    if full:
        y, m, d = full.groups()
        return f'{y}-{int(m):02}' + (f'-{int(d):02}' if d else ''), ''
    year = re.search(r'(?<!\d)(?:FY\s*)?(20\d\d)(?=\s*(?:년|Q|[1-4]\s*(?:분기|Q)|\b))', text, re.I)
    y = int(year[1]) if year else None
    if '작년' in text or '지난해' in text:
        y = today.year - 1
    elif '올해' in text:
        y = today.year
    q = re.search(r'(?<!\d)([1-4])\s*(?:분기|Q)|Q\s*([1-4])(?!\d)', text, re.I)
    current = (today.month - 1) // 3 + 1
    quarter = ''
    if q:
        n = int(q[1] or q[2])
        if y is None and re.search(r'지난\s*$', text[:q.start()]):
            y = today.year - (n >= current)
        quarter = f'FY{y}Q{n}' if y else f'Q{n}'
    elif re.search(r'(?:지난|직전|전)\s*분기', text):
        quarter = calendar_q(today.replace(month=current * 3 - 2, day=1) - timedelta(days=1))
    elif re.search(r'이번\s*분기', text):
        quarter = calendar_q(today)
    month = re.search(r'(?<!\d)(1[0-2]|0?[1-9])\s*월(?:\s*(\d{1,2})\s*일)?', text)
    if month:
        m = int(month[1])
        day = f'{y or today.year - (m > today.month)}-{m:02}'
        return day + (f'-{int(month[2]):02}' if month[2] else ''), quarter
    if re.search(r'지난\s*달', text):
        return str(today.replace(day=1) - timedelta(days=1))[:7], quarter
    if re.search(r'이번\s*달', text):
        return str(today)[:7], quarter
    if '어제' in text or '오늘' in text:
        return str(today - timedelta(days=int('어제' in text))), quarter
    return (str(y) if y and not quarter else ''), quarter


def select(docs, parts, question, today=None):
    tickers = companies(question)
    day, quarter = period(question, today)
    if not (tickers or day or quarter):
        return None
    # 정식 이름 앞부분인 약칭으로 물으면 같은 이름으로 시작하는 계열사 기사도 남긴다.
    # 이때 기사에 다른 회사의 티커를 붙이지 않는다.
    related = set()
    for match in COMPANY.finditer(question):
        name = match[0]
        if re.fullmatch('[가-힣]{2,}', name) and any(NAMES[t].startswith(name) and NAMES[t] != name for t in tickers):
            prefix = re.compile(r'(?<!\w)' + name)
            related.update(p.doc for p in parts if p.doc.startswith('brief:') and prefix.search(p.text()))
    return {doc for doc, row in docs.items() if row.day.startswith(day) and row.quarter.endswith(quarter)
            and (not tickers or doc in related or tickers.intersection(row.tickers.split()))}
