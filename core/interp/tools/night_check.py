#!/usr/bin/env python3
# -*- coding: utf-8 -*-
'''밤 해석판의 형식과 근거를 검사한다. Python 3.8 이상, 표준 라이브러리만 사용한다.'''

import argparse
import json
import re
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP, localcontext
from pathlib import Path


BLOCK = '막음'
WARN = '표시'

CARD = re.compile(r'`\s*((?:cl|report|blog|tg|gmail|grok-close):[^`\s]+)\s*`')
NID = r'N\s*-\s*\d{8}\s*-\s*\d+'
META = re.compile(r'[(（]\s*(' + NID + r')(?=\s*[,，)）])')
CONF = re.compile(r'확\s*신\s*[:：]?\s*(\d+)(?![\d.])')
STATE = re.compile(r'←\s*' + NID + r'\s*[·ㆍ∙•]\s*([^·ㆍ∙•(（*\n]+)')
DAY = r'\d{4}\s*[-./]\s*\d{1,2}\s*[-./]\s*\d{1,2}'
DATE_RE = re.compile(r'(?<!\d)(' + DAY + r')(?!\d)')
CHECK = re.compile(r'확\s*인\s*일(?![가-힣])\s*[:：]?\s*(' + DAY + r')?(?!\d)')
SECTION = re.compile(r'^\s*##(?!#)\s*([A-D])(?:\s*[.．)]|\s+|$)')
HEADING = re.compile(r'^\s*#{1,6}(?:\s|$)')
A_START = re.compile(r'^\s*###(?!#)\s*선\s*\d+\s*(?:[.．)]|\s|$)')
B_START = re.compile(r'^\s*\d+\s*[.．)]\s*')
BOLD = re.compile(r'\*\*\s*(.+?)\s*\*\*')
LABEL = re.compile(
    r'^\s*(?:[-+*]\s*)?'
    r'(점|잇\s*는\s*말|그\s*래\s*서|반\s*대\s*근\s*거|틀\s*리\s*려\s*면)'
    r'\s*(?:[(（]([^）)]*)[)）])?\s*[:：]\s*(.*)$'
)
FIELDS = ('점', '잇는말', '그래서', '반대근거', '틀리려면')
FIELD_NAMES = {'잇는말': '잇는 말', '반대근거': '반대 근거'}
EXTERNAL = re.compile(
    r'[(（][^()（）\n]*(?:10\s*[-‐‑–]?\s*[QK]|8\s*[-‐‑–]?\s*K|'
    r'허브|공시|사업\s*보고서|분기\s*보고서|반기\s*보고서|'
    r'실적\s*발표|원문|감사\s*보고서|SEC\b)[^()（）\n]*[)）]', re.I
)
CIRCLED = re.compile(r'[①-⑳㉑-㉟㊱-㊿]')
SENTENCE_END = re.compile(r'[.!?。！？]+(?=\s|$)')

DEFAULT_NAMES = {
    '엔비디아': 'NVDA', '마이크로소프트': 'MSFT', '테슬라': 'TSLA',
    '애플': 'AAPL', '아마존': 'AMZN', '알파벳': 'GOOGL',
    '메타': 'META', '브로드컴': 'AVGO', '인텔': 'INTC',
    '넷플릭스': 'NFLX', '퀄컴': 'QCOM', '오라클': 'ORCL',
}

# 날짜와 순번을 먼저 지운다. 소수점과 날짜 구분 기호를 구별한다.
NON_NUMBER = re.compile(
    r'(?<!\d)\d{4}\s*[-./]\s*\d{1,2}\s*[-./]\s*\d{1,2}(?!\d)'
    r'|(?<!\d)\d{1,2}\s*/\s*\d{1,2}(?!\d)'
    r'|(?<!\d)(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])(?!\d)'
    r'|(?<![\d.])\d{1,4}\s*[년월일]'
    r'|(?<!\d)(?:10|8)\s*[-‐‑–]\s*[QK]\b'
    r'|(?:^|(?<=\s))(?:\(\d+\)|\d+\)|\d+\.(?=\s))'
    r'|제\s*\d+\s*(?:분기|차|회|호|항|장)'
    r'|(?<!\d)\d+\s*(?:번째|번\b)'
    r'|[①-⑳㉑-㉟㊱-㊿]', re.I | re.M
)
NUMBER = re.compile(
    r'(?<![A-Za-z0-9_.])(?P<sign>[+\-−]?)\s*'
    r'(?P<value>(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)'
    r'[ \t]*(?P<scale>십억|백만|천만|조|억|만|[BTMK](?![A-Za-z]))?'
    r'[ \t]*(?P<unit>%\s*[pP]|%\s*포인트|퍼센트\s*포인트|퍼센트|%|'
    r'[bB][pP][sS]?|달러|원|배|USD(?![A-Za-z]))?', re.I
)
POWERS = {'': 0, '만': 4, '백만': 6, '천만': 7, '억': 8,
          '십억': 9, '조': 12, 'K': 3, 'M': 6, 'B': 9, 'T': 12}


def compact(text):
    return re.sub(r'\s+', '', text)


def clean(text):
    return ' '.join(str(text).replace('**', '').strip().split())


def parse_day(text):
    if not text:
        return None
    try:
        parts = re.split(r'[-./]', compact(text))
        if len(parts) != 3:
            return None
        return date(*map(int, parts))
    except (TypeError, ValueError, OverflowError):
        return None


def day_text(text):
    d = parse_day(text)
    return d.isoformat() if d else clean(text or '')


@dataclass(frozen=True)
class Figure:
    raw: str
    value: Decimal
    step: Decimal
    unit: str


def figures(text):
    '''숫자를 기본 단위로 바꾸고 원문에 표시한 마지막 자릿수를 보관한다.'''
    text = CARD.sub(' ', str(text))
    text = re.sub(NID, ' ', text)
    text = NON_NUMBER.sub(' ', text)
    for match in NUMBER.finditer(text):
        value = match.group('value').replace(',', '')
        sign = '-' if match.group('sign') in ('-', '−') else ''
        scale = (match.group('scale') or '').upper()
        u = compact(match.group('unit') or '').lower()
        power = POWERS[scale]
        if u in ('bp', 'bps'):
            unit = 'pp'
            power -= 2
        elif u in ('%p', '%포인트', '퍼센트포인트'):
            unit = 'pp'
        elif u in ('%', '퍼센트'):
            unit = 'percent'
        elif u in ('달러', 'usd'):
            unit = 'usd'
        elif u == '원':
            unit = 'krw'
        elif u == '배':
            unit = 'multiple'
        else:
            unit = ''
        places = len(value.partition('.')[2])
        with localcontext() as ctx:
            ctx.prec = max(40, len(value) + 20)
            number = Decimal(sign + value).scaleb(power)
            step = Decimal(1).scaleb(power - places)
        yield Figure(match.group(0).strip(), number, step, unit)


def same_number(left, right):
    '''단위가 양쪽에 있으면 일치해야 한다. 더 정밀한 수치를 반올림해 비교한다.'''
    if left.unit and right.unit and left.unit != right.unit:
        return False
    if left.value == right.value:
        return True
    if left.value.is_signed() != right.value.is_signed():
        return False
    if not left.value or not right.value:
        return False
    if left.step == right.step:
        return False
    coarse, fine = (left, right) if left.step > right.step else (right, left)
    with localcontext() as ctx:
        ctx.prec = max(50, len(fine.value.as_tuple().digits) + 30,
                       len(coarse.value.as_tuple().digits) + 30)
        return fine.value.quantize(coarse.step, rounding=ROUND_HALF_UP) == coarse.value


def number_match(written, source):
    '''두 문자열에 같은 수치가 하나라도 있는지 확인한다. 외부에서도 호출할 수 있다.'''
    a, b = list(figures(written)), list(figures(source))
    return any(same_number(x, y) for x in a for y in b)


def strings(value):
    if isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from strings(v)
    elif value is not None and not isinstance(value, bool):
        yield str(value)


def card_figures(card):
    result = []
    nums = card.get('nums') or []
    if not isinstance(nums, list):
        nums = [nums]
    for row in nums:
        if isinstance(row, dict) and 'v' in row:
            v = str(row.get('v', '')).strip()
            u = str(row.get('u') or '').strip()
            combined = v if not u or v.lower().endswith(u.lower()) else v + ' ' + u
            result.extend(figures(combined))
            for key, value in row.items():
                if key not in ('v', 'u', 'date'):
                    for s in strings(value):
                        result.extend(figures(s))
        else:
            for s in strings(row):
                result.extend(figures(s))
    for key in ('claim', 'evidence', 'risks'):
        for s in strings(card.get(key)):
            result.extend(figures(s))
    return result


@dataclass
class Item:
    section: str
    line: int
    head: str
    rows: list = field(default_factory=list)
    fields: dict = field(default_factory=dict)
    positions: dict = field(default_factory=dict)
    modes: list = field(default_factory=list)
    checks: list = field(default_factory=list)
    title: str = ''
    ident: str = ''
    conf: object = None
    state: str = ''
    follow: bool = False

    def parse(self):
        header = self.head.replace('**', '')
        ident = META.search(header)
        conf = CONF.search(header)
        self.ident = compact(ident.group(1)) if ident else ''
        self.conf = int(conf.group(1)) if conf else None
        prefix = header[:ident.start()] if ident else header
        self.follow = '←' in prefix
        state = STATE.search(prefix)
        self.state = clean(state.group(1)) if state else ('' if self.follow else '새')
        if self.section == 'B':
            title = BOLD.search(self.head)
            self.title = clean(title.group(1)) if title else ''
        current = None
        for n, raw in self.rows:
            plain = raw.replace('**', '')
            for check in CHECK.finditer(plain):
                self.checks.append((n, check.group(1) or ''))
            if self.section != 'A' or n == self.line:
                continue
            m = LABEL.match(plain)
            if m:
                current = compact(m.group(1))
                self.fields.setdefault(current, []).append(m.group(3).strip())
                self.positions.setdefault(current, n)
                if current == '잇는말':
                    self.modes.append((n, compact(m.group(2) or '')))
            elif current:
                self.fields[current].append(plain.strip())
            elif not self.title:
                title = BOLD.search(raw)
                if title:
                    self.title = clean(title.group(1))

    def content(self, key):
        return '\n'.join(self.fields.get(key, [])).strip()

    def body(self):
        return '\n'.join(s for _, s in self.rows)


class Report:
    def __init__(self, path):
        self.path = str(path)
        self.issues = []

    def add(self, rule, line, reason, level=BLOCK):
        self.issues.append({'rule': rule, 'level': level, 'line': max(1, line),
                            'reason': ' '.join(str(reason).splitlines())})

    def guard(self, rule, line, fn, *args):
        try:
            return fn(*args)
        except Exception as exc:
            self.add(rule, line, f'검사 못 함. {type(exc).__name__} 오류가 발생했습니다.', WARN)
            return None

    def result(self):
        issues = sorted(self.issues, key=lambda x: (x['line'], x['rule'], x['level']))
        code = int(any(x['level'] == BLOCK for x in issues))
        return {'file': self.path, 'exit': code, 'issues': issues}


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def load_cards(folders, report):
    cards = {}
    visited = set()
    for folder in folders:
        root = Path(folder)
        if not root.is_dir():
            report.add(1, 1, f'카드 폴더를 찾을 수 없습니다. {root}')
            continue
        try:
            paths = sorted(root.rglob('*.json'))
        except OSError as exc:
            report.add(1, 1, f'카드 폴더를 읽을 수 없습니다. {root} ({type(exc).__name__})')
            continue
        for path in paths:
            try:
                key = path.resolve()
                if key in visited:
                    continue
                visited.add(key)
                doc = read_json(path)
                if not isinstance(doc, dict) or not isinstance(doc.get('cards'), list):
                    continue    # 카드 파일이 아닌 것(녹취·점수표)은 지나간다
                for j, c in enumerate(doc['cards'], 1):
                    if not isinstance(c, dict) or not isinstance(c.get('event_id'), str) or not c['event_id'].strip():
                        report.add(1, 1, f'검사 못 함. {path}의 {j}번째 카드에 식별자가 없습니다.', WARN)
                        continue
                    cards.setdefault(c['event_id'].strip(), []).append(c)
            except (OSError, ValueError, UnicodeError) as exc:
                report.add(1, 1, f'검사 못 함. 카드 파일 {path}을 읽을 수 없습니다. ({type(exc).__name__})', WARN)
    return cards


def load_registry(path, report):
    entries = {}
    try:
        rows = Path(path).read_text(encoding='utf-8-sig').splitlines()
    except (OSError, UnicodeError) as exc:
        report.add(7, 1, f'장부를 읽을 수 없습니다. {path} ({type(exc).__name__})')
        return entries
    for n, row in enumerate(rows, 1):
        if not row.strip():
            continue
        try:
            entry = json.loads(row)
            if not isinstance(entry, dict) or not isinstance(entry.get('id'), str):
                raise ValueError('id')
            ident = compact(entry['id'])
            if ident in entries and entries[ident] != entry:
                report.add(7, 1, f'장부 {n}줄에 {ident}의 내용이 중복돼 서로 다릅니다.')
            entries[ident] = entry
        except (ValueError, TypeError):
            report.add(7, 1, f'장부 {n}줄에서 식별자가 있는 JSON 객체를 읽을 수 없습니다.')
    return entries


def load_names(path, report):
    names = dict(DEFAULT_NAMES)
    if path:
        try:
            extra = read_json(Path(path))
            if not isinstance(extra, dict) or not all(
                    isinstance(k, str) and k.strip() and isinstance(v, str) and v.strip()
                    for k, v in extra.items()):
                raise ValueError('names')
            names.update({k.strip(): v.strip() for k, v in extra.items()})
        except (OSError, ValueError, UnicodeError) as exc:
            report.add(11, 1, f'검사 못 함. 회사명 파일을 읽을 수 없어 기본 표만 적용합니다. ({type(exc).__name__})', WARN)
    return names


def structure(lines):
    items, sections, d_rows = [], {}, []
    section, current = '', None
    article_day, day_line = None, 1
    for n, raw in enumerate(lines, 1):
        if re.match(r'^\s*#(?!#)\s*', raw):
            match = DATE_RE.search(raw)
            if match and article_day is None:
                article_day, day_line = parse_day(match.group(1)), n
        sec = SECTION.match(raw)
        if sec:
            section, current = sec.group(1), None
            sections.setdefault(section, n)
            continue
        if re.match(r'^\s*#{1,2}(?!#)(?:\s|$)', raw):
            section, current = '', None
            continue
        if section == 'D':
            d_rows.append((n, raw))
            continue
        if section == 'A' and A_START.match(raw):
            current = Item('A', n, raw)
            items.append(current)
        elif section == 'B' and B_START.match(raw):
            current = Item('B', n, raw)
            items.append(current)
        elif HEADING.match(raw):
            current = None
        if current:
            current.rows.append((n, raw))
    return items, sections, d_rows, article_day, day_line


def check_refs(report, lines, cards):
    for n, raw in enumerate(lines, 1):
        for event in dict.fromkeys(CARD.findall(raw)):
            if event not in cards:
                report.add(1, n, f'카드 폴더에 {event}가 없습니다.')


def check_fields(report, item):
    for key in FIELDS:
        value = item.content(key)
        if key == '틀리려면':
            value = CHECK.sub('', value).strip(' \t\n.。*')
        if not value:
            name = FIELD_NAMES.get(key, key)
            report.add(2, item.positions.get(key, item.line), f'‘{name}’ 칸이 없거나 비어 있습니다.')
    if item.conf is None:
        report.add(2, item.line, '확신 수치가 없습니다.')
    if not item.checks:
        report.add(2, item.line, '확인일이 없습니다.')
    for n, mode in item.modes:
        if mode not in ('원인', '상관', '가설'):
            report.add(2, n, '잇는 말 괄호 안에 원인·상관·가설 중 하나를 적어야 합니다.')
        elif mode == '원인' and len(set(CARD.findall(item.body()))) < 2:
            report.add(2, n, '원인으로 설명하려면 서로 다른 카드가 두 장 이상 필요합니다.')


def check_points(report, item):
    points = item.content('점')
    if not points:
        return
    count = len(set(CARD.findall(points)))
    outside = bool(EXTERNAL.search(points))
    if count < 2 and not (count == 1 and outside):
        report.add(3, item.positions.get('점', item.line),
                   f'점에 인용한 카드는 {count}장입니다. 서로 다른 카드 두 장이나 카드 한 장과 괄호 안의 다른 출처가 필요합니다.')


def check_counts(report, items, sections):
    for section, lo, hi, label in (('A', 3, 5, '선'), ('B', 1, 2, '후보')):
        count = sum(i.section == section for i in items)
        if not lo <= count <= hi:
            report.add(3, sections.get(section, 1),
                       f'{section}의 {label}는 {count}개입니다. {lo}~{hi}개가 필요합니다.')


def check_dates(report, lines, article_day, day_line):
    if not article_day:
        report.add(4, day_line, '제목에서 유효한 글 날짜를 찾을 수 없습니다.')
    for n, raw in enumerate(lines, 1):
        for match in CHECK.finditer(raw.replace('**', '')):
            d = parse_day(match.group(1))
            if not d:
                report.add(4, n, '확인일을 연·월·일 순서로 정확히 적어야 합니다.')
            elif article_day and not 1 <= (d - article_day).days <= 62:
                first = article_day + timedelta(days=1)
                last = article_day + timedelta(days=62)
                report.add(4, n, f'확인일 {d}은 허용 기간을 벗어났습니다. {first}부터 {last}까지입니다.')


def check_summary(report, lines, items):
    n, header = next(((n, s) for n, s in enumerate(lines, 1) if s.strip()), (1, ''))
    header = header.replace('**', '')
    follow = sum(i.follow for i in items)
    for label, pattern, expected in (
            ('이어 씀', r'이어\s*씀\s*[:：]?\s*(\d+)', follow),
            ('새', r'(?<![가-힣])새\s*[:：]?\s*(\d+)', len(items) - follow)):
        m = re.search(pattern, header)
        if not m:
            report.add(5, n, f'맨 위 줄에 ‘{label}’ 개수가 없습니다.')
        elif int(m.group(1)) != expected:
            report.add(5, n, f'‘{label}’은 맨 위 줄에 {m.group(1)}개, 본문에 {expected}개입니다.')


def check_d(report, rows, sections):
    if 'D' not in sections:
        report.add(6, 1, 'D. 편집장에게 항목이 없습니다.')
        return
    body = '\n'.join(s for _, s in rows).strip('\n')
    if len(body) > 400:
        report.add(6, sections['D'], f'D는 공백을 포함해 {len(body)}자입니다. 400자 이내로 줄여야 합니다.')


def plain_title(text):
    '''장부에는 '선행 후보: '를 붙이고 문장부호를 달리 쓰기도 하므로 글자만 견준다.'''
    return re.sub(r'[^0-9A-Za-z가-힣]', '', re.sub(r'^\s*선행 후보\s*[:：]', '', text))


def check_registry(report, item, entries, hold):
    if not item.ident:
        report.add(7, item.line, '항목에서 이번 글의 식별자를 찾을 수 없습니다.')
        return
    entry = entries.get(item.ident)
    if entry is None:
        report.add(7, item.line, f'장부에 {item.ident}가 없습니다.')
        return
    if not item.title:
        report.add(7, item.line, f'{item.ident}의 굵은 글씨 제목을 찾을 수 없습니다.')
    elif plain_title(entry.get('title') or '') != plain_title(item.title):
        report.add(7, item.line, f'{item.ident}의 제목이 장부와 다릅니다.')
    reg_conf = entry.get('conf')
    if isinstance(reg_conf, str) and reg_conf.strip().isdigit():
        reg_conf = int(reg_conf.strip())
    if item.conf is None or isinstance(reg_conf, bool) or reg_conf != item.conf:
        report.add(7, item.line, f'{item.ident}의 확신 수치가 장부와 다릅니다.')
    dates = {day_text(s) for _, s in item.checks} or {''}
    reg_date = day_text(entry.get('check') or '')
    if dates != {reg_date}:
        n = item.checks[0][0] if item.checks else item.line
        report.add(7, n, f'{item.ident}의 확인일이 장부와 다릅니다.')
    state = clean(entry.get('state') or '')
    if (item.state or '새') != (state or '새'):
        report.add(7, item.line, f'{item.ident}의 상태가 장부와 다릅니다.')
    if hold and entry.get('hold') is not True:
        report.add(7, item.line, f'장부에서 {item.ident}의 hold가 true로 설정되지 않았습니다.')


def before_card(text):
    '''①②③ 토막이면 토막 전체를, 아니면 인용 바로 앞의 마지막 문장만 남긴다.'''
    parts = CIRCLED.split(text)
    text = parts[-1]
    text = text.rstrip(' \t\n.!?。！？*')
    if len(parts) == 1:
        text = SENTENCE_END.split(text)[-1]
    text = re.sub(r'[(（]\s*' + NID + r'[^)）]*[)）]', ' ', text)
    text = re.sub(r'확\s*신\s*[:：]?\s*\d+', ' ', text)
    text = re.sub(r'^\s*###\s*선\s*\d+\s*[.．)]?', ' ', text)
    return text.replace('**', '')


def check_numbers(report, lines, cards):
    cache = {}
    pending = ''
    for n, raw in enumerate(lines, 1):
        if not raw.strip() or HEADING.match(raw):
            pending = ''
        if re.match(r'^\s*(?:[-+*]\s+|\d+\s*[.．)]\s*)', raw):
            pending = ''
        if not raw.strip():
            continue
        start = 0
        for ref in CARD.finditer(raw):
            event = ref.group(1)
            fragment = pending + ' ' + raw[start:ref.start()]
            if event in cards:
                def compare(event=event, fragment=fragment, n=n):
                    if event not in cache:
                        cache[event] = [v for c in cards[event] for v in card_figures(c)]
                    seen = set()
                    for num in figures(before_card(fragment)):
                        key = (num.value, num.unit)
                        if key in seen:
                            continue
                        seen.add(key)
                        if not any(same_number(num, other) for other in cache[event]):
                            report.add(8, n, f'{event}의 수치와 근거에서 ‘{num.raw}’을 확인할 수 없습니다.', WARN)
                report.guard(8, n, compare)
            start = ref.end()
            pending = ''
        tail = raw[start:]
        pending = (pending + ' ' + tail).strip()
        if HEADING.match(raw) or re.fullmatch(r'\s*\*\*[^*]+\*\*\s*', raw):
            pending = ''
        elif pending:
            pending = CIRCLED.split(pending)[-1]
            # 줄을 바꿔 인용한 경우를 위해 마지막 문장을 남긴다.
            parts = SENTENCE_END.split(pending)
            if len(parts) > 1:
                pending = parts[-1] or parts[-2]


def check_ratio(report, items, sections):
    a = [i for i in items if i.section == 'A']
    causes = sum(any(mode == '원인' for _, mode in i.modes) for i in a)
    if a and causes * 5 > len(a) * 2:
        report.add(9, sections.get('A', 1),
                   f'A의 선 {len(a)}개 중 {causes}개가 원인입니다. 비율이 {causes / len(a):.1%}로 40%를 넘습니다.', WARN)


def check_sentences(report, lines):
    buffer, first = '', 1

    def emit(text, n):
        # 카드 id(역따옴표)와 ①②③은 문장 길이에 넣지 않는다. 카드 id로 끝난 토막은 거기서 문장이 끝난 것으로 본다.
        bits = [b.strip() for b in re.split(r'[①-⑳]|`[^`]*`', text)]
        text = max(bits, key=len) if bits else ''
        if len(text) > 100:
            report.add(10, n, f'문장이 공백을 포함해 {len(text)}자입니다. 100자 이내로 나누는 편이 좋습니다.', WARN)

    for n, raw in enumerate(lines, 1):
        if not raw.strip() or HEADING.match(raw) or re.match(r'^\s*줄기\s*[—–-]', raw):
            emit(buffer, first)
            buffer = ''
            continue
        if re.match(r'^\s*(?:[-+*]\s+|\d+\s*[.．)]\s*)', raw) or re.fullmatch(r'\s*\*\*[^*]+\*\*\s*', raw):
            emit(buffer, first)
            buffer = ''
        s = CARD.sub('', raw).replace('**', '')
        s = re.sub(r'[(（]\s*' + NID + r'[^)）]*[)）]', '', s)
        s = re.sub(r'←\s*' + NID + r'\s*[·ㆍ∙•]\s*[^·ㆍ∙•]+[·ㆍ∙•]', '', s)
        s = re.sub(r'^\s*(?:[-+*]\s+|\d+\s*[.．)]\s*)', '', s)
        label = LABEL.match(s)
        if label:
            s = label.group(3)
        s = CHECK.sub('', s).strip()
        if not s:
            continue
        if not buffer:
            first = n
        buffer = (buffer + ' ' + s).strip()
        pos = 0
        for m in SENTENCE_END.finditer(buffer):
            emit(buffer[pos:m.end()], first)
            pos = m.end()
            first = n
        buffer = buffer[pos:].strip()
    emit(buffer, first)


def check_names(report, lines, names):
    for n, raw in enumerate(lines, 1):
        text = CARD.sub(' ', raw)
        for name, ticker in names.items():
            pattern = (r'(?<![가-힣A-Za-z0-9])' + re.escape(name) +
                       r'(?=$|[^가-힣A-Za-z0-9]|(?:은|는|이|가|을|를|과|와|의|에|도|로|에서|보다|처럼|만|부터|까지|으로|에게|에는|와의|과의)(?![가-힣]))')
            for match in re.finditer(pattern, text):
                after = text[match.end():]
                if re.match(r'\s*[(（]\s*' + re.escape(ticker) + r'\s*[)）]', after, re.I):
                    continue
                report.add(11, n, f'회사명 ‘{name}’은 티커 {ticker}로 바꿀 수 있습니다.', WARN)
                break


def inspect(path, folders, reg=None, hold=False, names=None):
    report = Report(path)
    try:
        lines = Path(path).read_text(encoding='utf-8-sig').splitlines()
    except (OSError, UnicodeError) as exc:
        report.add(1, 1, f'원고를 읽을 수 없습니다. {path} ({type(exc).__name__})')
        return report.result()
    cards = report.guard(1, 1, load_cards, folders, report)
    built = report.guard(2, 1, structure, lines)
    if built is None:
        items, sections, d_rows, article_day, day_line = [], {}, [], None, 1
    else:
        items, sections, d_rows, article_day, day_line = built
    for item in items:
        report.guard(2, item.line, item.parse)
    if cards is not None:
        report.guard(1, 1, check_refs, report, lines, cards)
    for item in items:
        if item.section == 'A':
            report.guard(2, item.line, check_fields, report, item)
            report.guard(3, item.line, check_points, report, item)
    report.guard(3, 1, check_counts, report, items, sections)
    report.guard(4, 1, check_dates, report, lines, article_day, day_line)
    report.guard(5, 1, check_summary, report, lines, items)
    report.guard(6, sections.get('D', 1), check_d, report, d_rows, sections)
    if hold and not reg:
        report.add(7, 1, '--hold를 쓰려면 --reg로 장부를 지정해야 합니다.')
    if reg:
        entries = report.guard(7, 1, load_registry, reg, report)
        if entries is not None:
            seen = set()
            for item in items:
                if item.ident and item.ident in seen:
                    report.add(7, item.line, f'본문에서 {item.ident}가 중복됐습니다.')
                seen.add(item.ident)
                report.guard(7, item.line, check_registry, report, item, entries, hold)
    if cards is not None:
        report.guard(8, 1, check_numbers, report, lines, cards)
    report.guard(9, sections.get('A', 1), check_ratio, report, items, sections)
    report.guard(10, 1, check_sentences, report, lines)
    table = report.guard(11, 1, load_names, names, report)
    if table is not None:
        report.guard(11, 1, check_names, report, lines, table)
    return report.result()


def selftest():
    tests = []

    def expect(name, condition):
        tests.append((name, bool(condition)))

    numeric = [
        ('1,180억', '118B', True),
        ('1,180억', '1180억', True),
        ('3.55%p', '355bp', True),
        ('355bps', '3.55%포인트', True),
        ('5억 달러', '500M', True),
        ('1조', '10000억', True),
        ('3만', '30,000', True),
        ('12.3%', '12.34%', True),
        ('12.4%', '12.35%', True),
        ('3.6%p', '355bp', True),
        ('40%', '40', True),
        ('2.5배', '2.50배', True),
        ('-3.2%', '−3.24%', True),
        ('3.55%', '355bp', False),
        ('40%', '41%', False),
        ('5억 달러', '5억 원', False),
        ('3.5%p', '355bp', False),
        ('1조', '1억', False),
        ('-3%', '3%', False),
        ('12/24', '12', False),
        ('2027년 1월', '2027', False),
        ('① ② ③', '1', False),
        ('1. 2) (3)', '2', False),
        ('2026-12-28', '28', False),
        ('10-Q', '10', False),
        ('0%', '0.4%', False),
    ]
    for a, b, expected in numeric:
        expect(f'숫자 {a} / {b}', number_match(a, b) == expected)
    expect('날짜와 수치 분리', [v.value for v in figures('① 12/24 매출 40%')] == [Decimal('40')])
    expect('같은 토막의 마지막 문장', '19' not in before_card('① 매출 19억. ② 이익 40%'))
    expect('반올림 경계', not number_match('1.2%', '1.25%'))
    expect('카드 위험 항목', any(same_number(v, next(figures('15%'))) for v in card_figures({'risks': ['하락률 15%']})))

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        folder1, folder2 = root / 'cards1', root / 'cards2'
        nested = folder1 / '2026' / '12'
        nested.mkdir(parents=True)
        folder2.mkdir()
        md = root / 'night.md'
        reg = root / 'reg.jsonl'
        namefile = root / 'names.json'
        event1 = 'cl:2026-12-25:sample-a'
        event2 = 'report:20261223-942b82'
        ref1, ref2 = '`' + event1 + '`', '`' + event2 + '`'

        def write_json(path, obj):
            path.write_text(json.dumps(obj, ensure_ascii=False), encoding='utf-8')

        write_json(nested / 'one.json', {'cards': [
            {'event_id': event1, 'claim': '매출이 늘었다.',
             'nums': [{'v': '40', 'u': '%', 'what': '증가율', 'date': '2026-12-25'}],
             'evidence': ['매출은 118B다.'], 'risks': ['이익률이 15%로 낮아질 수 있다.']}
        ]})
        write_json(folder2 / 'two.json', {'cards': [
            {'event_id': event2, 'claim': '이익은 5억 달러다.', 'nums': [],
             'evidence': ['금리 차는 355bp다.'], 'risks': []}
        ]})
        write_json(namefile, {'가상전자': 'TEST'})

        def make_item(i):
            prev = '← N-20261224-1 · 굵어짐 · ' if i == 1 else ''
            return '\n'.join([
                f'### 선 {i}. {prev}수출 동향 (N-20261228-{i}, 확신 78, 실 sample)',
                f'**수출 증가 {i}**',
                f'- **점**: ① 매출 40% {ref1} ② 이익 5억 달러 {ref2}',
                '- **잇는 말(상관)**: 수출과 매출이 함께 늘었다.',
                '- **그래서**: 다음 달 수출 실적을 살핀다.',
                '- **반대 근거**: 재고가 늘었다.',
                '- **틀리려면**: 수출이 감소한다. **확인일 2027-02-28.**',
            ])

        source = '\n'.join([
            '줄기 — 이어 씀 1 · 끊음 0 · 둠 0 · 새 3', '',
            '# 해석실 밤 해석판 2026-12-28', '## A. 이어지는 선',
            make_item(1), make_item(2), make_item(3), '### 둔 줄기',
            '## B. 조용한 선행 후보',
            '1. **고용 둔화** (N-20261228-4, 확신 50) — 고용 증가율이 낮아졌다.',
            '## C. 투자 가설에 닿은 새 증거', '## D. 편집장에게', '수출 실적을 확인한다.',
        ])
        entries = [
            {'id': f'N-20261228-{i}', 'kind': 'night', 'date': '2026-12-28',
             'title': f'수출 증가 {i}' if i < 4 else '고용 둔화',
             'check': '2027-02-28' if i < 4 else None, 'conf': 78 if i < 4 else 50,
             'state': '굵어짐' if i == 1 else '새', 'hold': True}
            for i in range(1, 5)
        ]

        def write_reg(data):
            reg.write_text('\n'.join(json.dumps(x, ensure_ascii=False) for x in data), encoding='utf-8')

        write_reg(entries)

        def run(text=source, **options):
            md.write_text(text, encoding='utf-8')
            return inspect(md, [folder1, folder2], **options)

        def has(result, rule, level=None):
            return any(x['rule'] == rule and (level is None or x['level'] == level)
                       for x in result['issues'])

        good = run(reg=reg, hold=True)
        expect('정상 원고와 장부', good['exit'] == 0 and not good['issues'])
        missing = run(source.replace(event1, 'blog:missing', 1))
        expect('없는 카드', missing['exit'] == 1 and has(missing, 1, BLOCK))
        expect('빈 칸', has(run(source.replace('재고가 늘었다.', '', 1)), 2))
        expect('잘못된 관계', has(run(source.replace('(상관)', '(추측)', 1)), 2))
        expect('확신 누락', has(run(source.replace('확신 78, ', '', 1)), 2))
        expect('확인일 누락', has(run(source.replace('**확인일 2027-02-28.**', '', 1)), 2))
        one = source.replace(ref2, ref1, 1)
        expect('중복 카드', has(run(one), 3))
        outside = one.replace('이익 5억 달러 ' + ref1, '이익 증가 (10-Q)', 1)
        expect('다른 출처 인정', not has(run(outside), 3))
        expect('원인에는 카드 두 장 필요', has(run(outside.replace('(상관)', '(원인)', 1)), 2))
        expect('A의 선 부족', has(run(source.replace(make_item(3), '')), 3))
        expect('B의 후보 부족', has(run(source.replace('1. **고용 둔화**', '**고용 둔화**')), 3))
        expect('확인일 당일', has(run(source.replace('2027-02-28', '2026-12-28', 1)), 4))
        expect('확인일 63일', has(run(source.replace('2027-02-28', '2027-03-01', 1)), 4))
        expect('없는 날짜', has(run(source.replace('2027-02-28', '2027-02-29', 1)), 4))
        expect('요약 개수', has(run(source.replace('이어 씀 1', '이어 씀 2')), 5))
        expect('D 400자', not has(run(source.replace('수출 실적을 확인한다.', '가 ' * 200)), 6))
        expect('D 401자', has(run(source.replace('수출 실적을 확인한다.', '가 ' * 200 + '가')), 6))
        expect('장부와 제목 불일치', has(run(source.replace('수출 증가 1', '수출 감소 1'), reg=reg), 7))
        expect('장부와 확신 불일치', has(run(source.replace('확신 78', '확신 77', 1), reg=reg), 7))
        expect('장부와 상태 불일치', has(run(source.replace('굵어짐', '그대로'), reg=reg), 7))
        expect('장부와 확인일 불일치', has(run(source.replace('2027-02-28', '2027-02-27', 1), reg=reg), 7))
        expect('장부에 없는 식별자', has(run(source.replace('N-20261228-1', 'N-20261228-9'), reg=reg), 7))
        write_reg([dict(x, hold=False) for x in entries])
        expect('hold 선택 검사', not has(run(reg=reg), 7) and has(run(reg=reg, hold=True), 7))
        expect('장부 없는 hold', has(run(hold=True), 7))
        wrong = run(source.replace('매출 40%', '매출 47%', 1))
        expect('근거에 없는 수치', wrong['exit'] == 0 and has(wrong, 8, WARN))
        expect('날짜 제외', not has(run(source.replace('매출 40%', '12/24 매출 40%', 1)), 8))
        expect('다른 토막 수치 제외', not has(run(source.replace('① 매출 40%', '① 전월 77% ② 매출 40%', 1)), 8))
        expect('원인 비율 초과', has(run(source.replace('(상관)', '(원인)', 2)), 9))
        expect('원인 비율 이내', not has(run(source.replace('(상관)', '(원인)', 1)), 9))
        expect('긴 문장', has(run(source.replace('수출 실적을 확인한다.', '가' * 101)), 10))
        expect('기본 회사명', has(run(source.replace('재고가', '엔비디아의 재고가', 1)), 11))
        expect('추가 회사명', has(run(source.replace('재고가', '가상전자의 재고가', 1), names=namefile), 11))
        expect('띄어쓰기 허용', not run(source.replace('잇는 말(상관)', '잇 는 말 ( 상관 )').replace('확인일 ', '확인 일 : '))['issues'])
        expect('줄 번호 기록', all(x['line'] >= 1 for x in wrong['issues']))
        isolated = Report(md)
        isolated.guard(8, 3, lambda: 1 / 0)
        isolated.guard(6, 4, isolated.add, 6, 4, '다음 검사를 실행했습니다.')
        expect('예외 뒤 검사 계속', len(isolated.issues) == 2 and '검사 못 함' in isolated.issues[0]['reason'])

    failed = [name for name, passed in tests if not passed]
    print(f'자체 검사 {len(tests)}건 중 {len(tests) - len(failed)}건 통과, {len(failed)}건 실패')
    for name in failed:
        print(f'실패  {name}')
    return int(bool(failed))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ['selftest']:
        try:
            return selftest()
        except Exception as exc:
            print(f'자체 검사 실행 실패  {type(exc).__name__}  {exc}', file=sys.stderr)
            return 1
    parser = argparse.ArgumentParser(description='밤 해석판의 형식과 근거를 검사합니다.')
    parser.add_argument('file', help='검사할 마크다운 원고')
    parser.add_argument('--cards', action='append', required=True, metavar='폴더',
                        help='카드 폴더. 여러 번 지정할 수 있습니다.')
    parser.add_argument('--reg', metavar='장부.jsonl', help='대조할 장부')
    parser.add_argument('--hold', action='store_true', help='장부의 hold가 true인지 검사합니다.')
    parser.add_argument('--names', metavar='회사명.json', help='추가 회사명과 티커를 담은 JSON 객체')
    parser.add_argument('--json', action='store_true', help='결과를 JSON으로 출력합니다.')
    args = parser.parse_args(argv)
    result = inspect(args.file, args.cards, args.reg, args.hold, args.names)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, separators=(',', ':')))
    else:
        for issue in result['issues']:
            print('{line}줄 [{level} {rule}] {reason}'.format(**issue))
        if not result['issues']:
            print('검사를 통과했습니다.')
    return result['exit']


if __name__ == '__main__':
    sys.exit(main())
