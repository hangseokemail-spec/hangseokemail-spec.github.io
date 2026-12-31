"""발행한 판과 장부 카드에서 읽을 칸만 고른다. 다른 칸은 따라 들어가지 않는다."""
import re
from datetime import date
from typing import NamedTuple

from filters import CORE, NAMES, calendar_q, companies, company, read

EDITIONS = CORE / 'brief' / 'editions'
PRIVATE = re.compile(r'보유|내\s*(종목|계좌|포트|비중)|포트폴리오|우리\s*집|가족|자녀|학생|개인|사생활|'
                     r'holdings?|portfolio|personal|family|student|private|vault|transcript|quote', re.I)


def fields(row, *keys):
    """지정한 칸의 문자열과 문자열 목록만. 이름을 붙인 개인 칸도 뺀다."""
    if not isinstance(row, dict) or any(PRIVATE.search(str(row.get(k, '')))
                                       for k in ('name', 'title', 'section', 'label', 'kind')):
        return []
    lines = []
    for key in keys:
        v = row.get(key)
        for s in v if isinstance(v, list) else [v]:
            if isinstance(s, str) and s.strip():
                lines.append(s.strip())
    return lines


def briefs(d):
    f, b = d['front'], d.get('brief', {})
    m, e = f.get('meaning', {}), f.get('editorial', {})
    lines = fields(f, 'summary') + fields(m, 'line', 'why', 'stance')
    lines += fields(m.get('axes'), 'ai', 'semi', 'cyber')
    lines += fields(m.get('fork'), 'text') + fields(f.get('contra'), 'text')
    lines += fields(e, 'text', 'essay')
    yield 'front', e.get('title') or '브리프 총평', lines, set()
    for item in f.get('hot', []):
        # 12/29부터 바뀐 판과 그 전 판
        lines = fields(item, 'what', 'why', 'text', 'watch', 'fact', 'meaning', 'link', 'wrong_if')
        if lines:
            tags = {item.get('lead')} | {r.get('t') for r in item.get('us') or [] if isinstance(r, dict)}
            yield str(item['rank']), item['title'], lines, tags & NAMES.keys()
    debate = f.get('debate', {})
    if debate:
        lines = []
        for side in debate.get('sides', []):
            lines += fields(side, 'who', 'claim')
        lines += fields(debate, 'known', 'unknown', 'verdict')
        yield 'debate', debate['q'], lines, set()
    lines = fields(b.get('regime'), 'name', 'why')
    lines += fields(f.get('desk_reads'), 'us10y', 'dxy', 'spx', 'ndx', 'kospi', 'wti', 'gold', 'copper', 'odds')
    for key in ('signals', 'noise', 'ifthen'):
        for item in b.get(key, []):
            lines += fields(item, 'what', 'why', 'if', 'then')
    yield 'brief', '브리프 시장 판단', lines, set()


def card(d):
    lines = []
    for key, cols in [('facts', ('ko',)), ('changed', ('text',)), ('guide', ('item', 'value')),
                      ('said_vs_done', ('item', 'guided', 'actual')), ('left', ('text',))]:
        for item in d.get(key, []):
            lines.append(' '.join(fields(item, *cols)))
    for key in ('sold_out', 'volume', 'capex', 'price', 'lta'):
        lines += fields(d.get('bneck', {}).get(key), 'ko')
    return list(dict.fromkeys(filter(None, lines)))


def documents(ledger, rejected):
    cards = ledger / 'radar' / 'cards_api'
    # 장부 경로를 잘못 준 것을 글이 다 지워졌다고 보지 않는다.
    if not cards.is_dir() or not EDITIONS.is_dir():
        raise ValueError('브리프 발행 폴더와 --ledger 아래 radar/cards_api를 확인하세요')
    for p in sorted(EDITIONS.iterdir()):
        if p.is_symlink() or not re.fullmatch(r'\d{4}-\d\d-\d\d\.json', p.name):
            continue
        d = read(p)
        if d.get('state') not in ('published', 'revised') or d.get('sample') or d.get('rehearsal'):
            continue
        nums = d.get('nums', {})

        def fill(s):
            return re.sub(r'\{\{(n\d+)\}\}', lambda m: str(nums.get(m[1], {}).get('d', m[0])), s)

        for key, title, lines, tags in briefs(d):
            if lines and not PRIVATE.search(title):
                title, body = fill(title), fill('\n'.join(lines))
                tickers = sorted(tags | companies(title + '\n' + body))
                yield (f'brief:{p.stem}:{key}', p.stem, title, f'core/brief/editions/{p.name}',
                       body, tickers, calendar_q(date.fromisoformat(p.stem)))

    for p in sorted(cards.iterdir()):
        if p.is_symlink() or not p.is_file() or p.suffix != '.json':
            continue
        d = read(p)
        if not isinstance(d.get('check'), dict) or d['check'].get('ok') is not True:
            rejected.add(f'card:{p.stem}')
            continue
        lines = card(d)
        if lines:
            t, q = d['ticker'], d['fiscal_q']
            yield (f'card:{p.stem}', d['call_date'], f'{company(t)} {q} 어닝콜',
                   f'radar/cards_api/{p.name}', '\n'.join(lines), [t], q)


def chunks(body, size=320):
    """문단이나 문장이 끝나는 자리에서 자른다. 긴 한 줄도 상한을 지킨다."""
    while len(body) > size:
        cut = max(body.rfind('\n', 0, size), body.rfind('. ', 0, size) + 1)
        if cut < size // 2:
            cut = size
        yield body[:cut].strip()
        body = body[cut:].lstrip()
    if body:
        yield body


class Piece(NamedTuple):
    doc: str
    part: int
    day: str
    title: str
    source: str
    tickers: str
    quarter: str
    heading: str
    body: str

    def text(self):
        return self.heading + '\n' + self.body


def pieces(ledger, rejected):
    for doc, day, title, source, body, tickers, q in documents(ledger, rejected):
        heading = f'{day} {title}'
        if doc.startswith('brief:'):
            heading += ' ' + ' '.join([q, *map(company, tickers)])
        for part, piece in enumerate(chunks(body)):
            yield Piece(doc, part, day, title, source, ' '.join(tickers), q, heading, piece)
