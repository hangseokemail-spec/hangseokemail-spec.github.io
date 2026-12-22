#!/usr/bin/env python3
"""어닝콜 한국어 글의 '억·조' 금액을 그 콜의 영어 원문과 맞대 본다(표준 라이브러리, AI 0).

왜: billion → 억은 10을 곱해야 해서 10배 틀리기 쉽다. 전에는 '아는 값 근처면 10으로 나누는' 어림 고침(v3/company.py unit_fix·
gen.py sanity_fix)을 썼는데, 아는 값에 여러 해 분기 숫자가 섞여 **맞는 금액을 10분의 1로 망가뜨렸다**(2026-12-23, 마이크론
'DRAM 매출 465억 달러' → '46.5억 달러'). 이제는 원문에 있는 금액만 근거로 고친다.

규칙: 글의 금액이 원문에 있으면 그대로 둔다. 없고 10배·10분의 1이 원문에 단위까지 있으면(달러·엔 등) 그 값으로 고친다. 둘 다 아니면
그대로 두고 '못 찾음'으로 센다(합·차처럼 계산한 값일 수 있음). 10배와 10분의 1이 모두 원문에 있으면 고치지 않는다.

  amounts.Source(영어 글).fix(한국어 글) → (글, [(전, 후)], [못 찾은 금액])
  python3 core/radar/amounts.py --ledger <장부>   # 레이더 전체 점검표
"""
import argparse, glob, json, os, re, sys

UNIT = {'trillion': 1e4, 'tn': 1e4, 't': 1e4, 'billion': 10.0, 'billions': 10.0, 'bn': 10.0, 'b': 10.0, 'million': .01, 'millions': .01, 'mn': .01, 'mm': .01, 'm': .01}
W1 = {w: i for i, w in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split())}
W10 = {w: (i + 2) * 10 for i, w in enumerate('twenty thirty forty fifty sixty seventy eighty ninety'.split())}
EN = re.compile(r'(?:(?<![\w.])|(?<=US)|(?<=USD)|(?<=NT))(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?:\s*[- ]?\s*(trillion|billions?|millions?|tn|bn|mn|mm|[tbm])\b)?', re.I)
CUR = r'(?:달러|엔|유로|원|위안|파운드|캐나다달러|캐나다 달러|크로나|루피|대만달러|프랑|크로네)'
SPAN = r'(?:\s*[~∼–-]\s*(?:\d[\d,.]*\s*조\s*)?\d[\d,.]*\s*억(?:\s*\d[\d,]*\s*만)?)?'     # '3,070억~3,100억 달러'의 앞쪽 값도 같은 통화로 본다
KO = re.compile(r'(?<![\d.,])(?:(\d[\d,]*(?:\.\d+)?)\s*조\s*)?(\d[\d,]*(?:\.\d+)?)\s*억(?:\s*(\d[\d,]*)\s*만)?(?=' + SPAN + r'\s*' + CUR + r')')


def _f(s):
    return float(s.replace(',', ''))


def _dec(s):
    return len(s.split('.')[1]) if '.' in s else 0


def value(m):
    """KO가 잡은 금액 → (억 값, 반올림 폭)."""
    jo, ek, man = m.group(1), m.group(2), m.group(3)
    return (_f(jo) * 1e4 if jo else 0) + _f(ek) + (_f(man) / 1e4 if man else 0), 10 ** -_dec(ek) / 2 if not man else 5e-5


def words(t):
    """말로 적은 수(seventeen point five · forty-six) → 숫자. 녹취가 숫자를 글자로 적는 곳이 있다."""
    def rep(m):
        n, dec, seen = 0, '', False
        for w in re.split(r'[\s-]+', m.group(0).lower()):
            if w == 'point':
                seen = True
            elif w in ('hundred',):
                n = (n or 1) * 100
            elif seen:
                dec += str(W1.get(w, W10.get(w, '')))
            else:
                n += W10.get(w, W1.get(w, 0))
        return str(n) + ('.' + dec if dec else '')
    w = '(?:' + '|'.join(list(W10) + sorted(W1, key=len, reverse=True)) + ')'
    t = re.sub(r'\bhundred\s+and\s+(?=' + w + r'\b)', 'hundred ', t, flags=re.I)
    return re.sub(r'\b' + w + r'(?:[\s-]+(?:' + w + r'|hundred|point))*\b', rep, t, flags=re.I)


MONEY = re.compile(r'(?:[$€£¥]|\b(?:USD|EUR|JPY|KRW|RMB|TWD|NT))\s*$')
NOT_USD = re.compile(r'(?:[€£¥]|NT\$?|\b(?:EUR|JPY|KRW|RMB|TWD))\s*$')


class Source:
    """text = 근거로 볼 글 전체(맞는 값을 지키는 데 씀). main = 이번 콜(고칠 값은 여기 있는 돈에서만 — 지난 콜·대수·주식 수로는 안 고친다, 12/23 아스트라 검토)."""

    def __init__(self, text, main=None):
        self._read(text)
        if main is not None:
            hard = self.hard
            only = Source(main)
            self.cash, self.sums, self.hard = only.cash, only.sums, hard

    def _read(self, text):
        t = words(text or '')
        t = re.sub(r'\bhalf a (trillion|billion|million)\b', r'0.5 \1', t, flags=re.I)
        t = re.sub(r'\ba[ -](trillion|billion|million)\b', r'1 \1', t, flags=re.I)
        t = re.sub(r'(\d)\s*(?:and a|and one) half\b', r'\1.5', t)
        self.cash, self.sums = [], []                     # 돈인 것이 확실한 금액 · 가까이 나온 두 금액의 합과 차(계산한 값은 고치지 않는다)
        self.hard, self.soft, self.bare = [], [], []      # (억 값, 반올림 폭) · bare = 단위 없이 말한 수(고치지 말아야 할 근거로만)
        ms = list(EN.finditer(t))
        for i, m in enumerate(ms):
            v, u = _f(m.group(1)), (m.group(2) or '').lower()
            step = 10 ** -_dec(m.group(1))
            if len(u) == 1 and t[max(0, m.start() - 1):m.start()] != '$':   # 1.6T(광 모듈 속도)처럼 돈이 아닌 글자
                u = ''
            if u:
                k = UNIT[u]
                self.hard.append((v * k, step * k / 2))
                pre, post = t[max(0, m.start() - 5):m.start()], t[m.end():m.end() + 12]
                if (MONEY.search(pre) and not NOT_USD.search(pre)) or re.match(r'\s*(?:US )?dollars?\b', post, re.I):
                    for b, w in self.cash[-4:]:
                        self.sums += [(v * k + b, max(w, step * k / 2)), (abs(v * k - b), max(w, step * k / 2))]
                    self.cash.append((v * k, step * k / 2))
                nx = ms[i + 1] if i + 1 < len(ms) else None     # 26 trillion 962.4 billion
                if nx and nx.group(2) and nx.start() - m.end() <= 3 and UNIT[nx.group(2).lower()] < k:
                    self.hard.append((v * k + _f(nx.group(1)) * UNIT[nx.group(2).lower()], 10 ** -_dec(nx.group(1)) * UNIT[nx.group(2).lower()] / 2))
                pv = ms[i - 1] if i else None                    # $36 to $40 billion · between 36 and 40 billion
                if pv and not pv.group(2) and re.fullmatch(r'\s*(?:to|and|or|-|–|—|through|,)?\s*(?:about|approximately)?\s*(?:US)?\$?\s*', t[pv.end():m.start()], re.I):
                    self.hard.append((_f(pv.group(1)) * k, 10 ** -_dec(pv.group(1)) * k / 2))
                continue
            if v < 100:
                self.bare.append((v * 10, .05))
            if v >= 1e6:
                self.hard.append((v / 1e8, .005))
            elif '.' in m.group(1) or t[max(0, m.start() - 1):m.start()] == '$':   # 단위 없는 맨 숫자는 소수점·달러표가 있을 때만
                self.soft += [(v * 10, step * 5), (v / 100, step / 200)]

    @staticmethod
    def _in(v, half, L):
        return any(abs(v - s) <= max(half, min(w, abs(s) * .02)) * 1.001 + 1e-9 for s, w in L)

    def has(self, v, half):
        return self._in(v, half, self.hard) or self._in(v, half, self.soft)

    def fix(self, text):
        done, lost = [], []

        def rep(m):
            v, half = value(m)
            if not v or self.has(v, half):
                return m.group(0)
            usd = re.match(SPAN + r'\s*달러', text[m.end():])
            whole = not re.search(r'(?:\d\s*[천백십만조억]|[천백십])\s*$', text[:m.start()])   # '1조 2천500억'의 뒷부분만 잡힌 것
            dn, up = self._in(v / 10, half / 10, self.cash), self._in(v * 10, half * 10, self.cash)
            if dn == up or not usd or not whole or any(abs(v - x) <= max(half, min(w, x * .002)) * 1.001 for x, w in self.sums) or self._in(v, half, self.bare):   # '140억에서 16으로 올렸다'처럼 단위 없이 말한 값이면 맞는 것일 수 있다
                lost.append(m.group(0))
                return m.group(0)
            w = v / 10 if dn else v * 10
            if w >= 1e4:
                a, b = divmod(round(w, 1), 1e4)
                s = f'{a:,.0f}조' + (f' {b:,.0f}억' if b >= .5 else '')
            else:
                s = (f'{w:,.0f}' if abs(w - round(w)) < .005 else f'{w:,.2f}'.rstrip('0')) + '억'
            done.append((m.group(0), s))
            return s
        return KO.sub(rep, text or ''), done, lost


def call_text(ci, prev=True):
    """calls_in 한 건 → 이번 콜과 지난 콜(달라진 말에 지난 값이 나옴)의 영어 글 전체."""
    out = []
    for c in (ci, (ci or {}).get('prev') or {}) if prev else (ci,):
        for x in (c or {}).get('prepared') or []:
            out.append(x.get('text') or '')
        for b in ((c or {}).get('qa') or []) + ((c or {}).get('closing') or []):
            out += [x.get('text') or '' for x in b.get('turns') or []] or [b.get('text') or '']
    return '\n'.join(out)


SKIP = {'quote', 'prev_quote', 'loc', 'q_loc', 'quote_loc', 'alias', 'url', 'fill_url', 'links', 'history', 'reaction', 'tenq', 'notable', 'numbers', 'deep'}


def walk(o, S, stat):
    """회사 카드의 한국어 글을 제자리에서 고친다."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k in SKIP:
                continue
            if isinstance(v, str):
                t, d, l = S.fix(v)
                if d:
                    o[k] = t
                stat['fix'] += [(k, a, b) for a, b in d]
                stat['lost'] += [(k, a) for a in l]
                stat['n'] += len(KO.findall(v))
            else:
                walk(v, S, stat)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            if isinstance(v, str):
                t, d, l = S.fix(v)
                if d:
                    o[i] = t
                stat['fix'] += [('', a, b) for a, b in d]
                stat['lost'] += [('', a) for a in l]
                stat['n'] += len(KO.findall(v))
            else:
                walk(v, S, stat)


def apply(out, L):
    """radar.json(v2_build 결과)의 회사마다 글의 금액을 원문과 맞댄다 → {티커: {n, fix, lost}}. 원문이 없는 회사는 건드리지 않는다."""
    rep = {}
    for tk, co in (out.get('companies') or {}).items():
        if co.get('status') != 'reported' or not co.get('fq'):
            continue
        try:
            ci = json.load(open(os.path.join(L, 'radar', 'calls_in', f"{tk}-{co['fq']}.json"), encoding='utf-8'))
        except (OSError, ValueError):
            continue
        txt, main = call_text(ci), call_text(ci, prev=False)
        for p in glob.glob(os.path.join(L, 'filings', tk, f"{co.get('call_date')}-8-K-*", '*ex99*.txt')):
            ex = '\n' + open(p, encoding='utf-8', errors='replace').read()
            txt, main = txt + ex, main + ex
        st = {'n': 0, 'fix': [], 'lost': []}
        S = Source(txt, main)
        S.sums = Source(call_text(ci, prev=False)).sums      # 합·차 지키기는 말한 글에서만(보도자료 표의 이웃 숫자는 우연히 맞음)
        walk(co, S, st)
        rep[tk] = st
    return rep


def selftest():
    S = Source('DRAM revenue was a record $46.5 billion. Opex between 36 and 40 billion. JPY 26 trillion 962.4 billion. We spent $2,378,000,000 and forty-six point five million. a billion-dollar deal, 1.6T optics. Capacity of $14 billion, now about 16.')
    for a, b in (('465억 달러', '465억 달러'), ('46.5억 달러', '465억 달러'), ('4,650억 달러', '465억 달러'), ('360억~400억 달러', None), ('26조 9,624억 엔', '26조 9,624억 엔'),
                 ('23억 7,800만 달러', '23억 7,800만 달러'), ('77억 달러', '77억 달러'), ('10억 달러', '10억 달러'), ('160억 달러', '160억 달러')):
        if b:
            assert S.fix(a)[0] == b, (a, S.fix(a))
    assert S.fix('77억 달러')[2] == ['77억']
    keep = [('We booked $40 billion in H1 and $6.5 billion in H2. Capex $4.65 billion.', '465억 달러'),      # 합산한 값
            ('Revenue was USD500 million. We shipped 50 million units.', '5억 달러'), ('Revenue was USD500 million. Capex was JPY 5 billion.', '5억 달러'),
            ('Revenue was one hundred and eleven billion dollars.', '1,110억 달러'), ('Revenue was $1.25 trillion. Opex was $5 billion.', '1조 2천500억 달러')]
    for en, ko in keep:
        assert Source(en).fix(ko)[0] == ko, (en, ko, Source(en).fix(ko))
    assert Source('Prior $4.65 billion.', 'Nothing.').fix('465억 달러')[0] == '465억 달러'      # 지난 콜 값으로는 안 고침
    assert Source('We now expect $30.7 billion to $31.0 billion.').fix('3,070억~3,100억 달러')[0] == '307억~310억 달러'      # 범위는 앞뒤를 같이
    print('amounts selftest ok')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest or not a.ledger:
        selftest()
        sys.exit(0)
    R = json.load(open(os.path.join(a.ledger, 'radar', 'v2', 'radar.json'), encoding='utf-8'))
    rep = apply(R, a.ledger)
    print('회사', len(rep), '금액', sum(x['n'] for x in rep.values()), '고칠 곳', sum(len(x['fix']) for x in rep.values()), '원문에 없음', sum(len(x['lost']) for x in rep.values()))
    for t, x in rep.items():
        if x['fix'] or x['lost']:
            print(t, '고침', x['fix'], '없음', x['lost'][:12])
