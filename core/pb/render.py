"""텔레그램에 보이는 글. 첫 줄만 읽어도 무엇을 할지 알 수 있어야 한다."""
import datetime as dt
from html import escape as esc

import contract
import council
import policy
import watch

KST = dt.timezone(dt.timedelta(hours=9))
DOT = {'buy': '🟢', 'hold': '🟢', 'wait': '🟡', 'trim': '🟡', 'avoid': '🔴', 'sell': '🔴'}
SAYS = {'entry': {'buy': '사도 됨', 'wait': '기다림', 'avoid': '사지 않음'}, 'holder': {'hold': '유지', 'trim': '일부 줄임', 'sell': '팔기'}}
# 차트의 판정은 상승세가 살아 있나만 말한다. 급락 위험은 출렁임으로 잰 비율(ta detail.risk)이 전체보다 높을 때만 말한다(README '차트를 읽는 법')
CHART = {'buy': '상승세 유지', 'wait': '흐름을 기다림', 'avoid': '상승세 꺾임'}
LEVEL = {'보통': '확신 보통', '낮음': '확신 낮음', '없음': '판단 보류'}


def day(d):
    if isinstance(d, str):
        d = dt.date.fromisoformat(d)
    return f'{d.month}월 {d.day}일({"월화수목금토일"[d.weekday()]})'


def late(nq):
    """새 분기 실적이 나왔지만 답은 앞 분기로 낸 회사. nq = [나온 날, 계산한 마지막 분기 말일]"""
    d, e = ([int(v) for v in x.split('-')] for x in nq)
    return f'{d[1]}월 {d[2]}일에 새 분기 실적이 나왔지만 이 답에는 아직 들어 있지 않습니다. {e[1]}월까지의 실적으로 계산한 답입니다.'


EST = '주식 수가 자료마다 달라 추정한 값으로 계산했습니다. 답과 가격도 추정입니다.'


def waits(d, pick, signals):
    """새로 사려는 사람에게 펀더멘털 때문에 기다리라고 할 때, 무엇을 기다리는지(engines.waiting). 시장이나 차트 때문이면 None."""
    f = d['engines'].get('fundamental') or {}
    if d['kind'] != 'entry' or pick != 'wait' or d['answer'] != 'wait' or d['lead'] != 'fundamental' or f.get('entry') != 'wait':
        return None
    x = (signals.get('fundamental') or {}).get('waits') or {}
    return {'why': 'moat'} if f.get('moat') else x if x.get('why') in council.WAITS and x['why'] != 'moat' else None


def today(x):
    """'기다리세요'를 읽고 오늘 무엇을 할지 바로 알게 붙이는 한 줄"""
    s = '오늘은 사지 마세요.'
    return f'{s} 살 만한 가격은 {x["px"]:,.2f}달러이고, 거기까지 {-x["far"] * 100:.1f}% 더 내려야 합니다.' if x.get('px') else s


def headline(d, pick, on=None):
    if on:
        return council.WAITS[on['why']]
    w = council.WORDS[d['kind']][pick]
    if pick == 'wait' and d['recheck']:
        return f'{day(d["recheck"])}까지 {w}'
    return w


def title(subject):
    if subject['type'] == 'market':
        return subject['name']
    return subject['name'] if subject['name'] == subject['ticker'] else f'{subject["name"]} {subject["ticker"]}'


def others(kind, c):
    """규칙과 다르게 본 AI가 있을 때의 한 줄. 모델 하나의 답은 다시 물으면 바뀌기도 해서, 모두 같을 때만 한목소리로 적는다."""
    picks = [x['pick'] for x in c.get('seats', {}).values()] + [c['opinion']]
    if set(picks) == {c['pick']}:
        return []
    if len(set(picks)) == 1:
        return [f'검토한 AI는 다르게 봅니다: {council.WORDS[kind][picks[0]]}']
    count = sorted(((picks.count(p), p) for p in set(picks)), reverse=True)
    return ['검토한 AI의 의견은 갈렸습니다: ' + ', '.join(f'{council.WORDS[kind][p]} {n}' for n, p in count)]


def meaning(signals, d, pick):
    """회사에 대한 '사세요'와 '사지 마세요'가 무슨 뜻이고 과거에 얼마나 맞았는지. 오를 종목을 고른 말로 읽히지 않게 늘 붙인다."""
    if d['kind'] != 'entry' or pick not in ('buy', 'avoid') or 'fundamental' not in d['used'] or d['engines']['fundamental'].get('entry') != pick:
        return None
    c = signals['fundamental']['confidence']
    if pick == 'buy':
        s, than = '"사세요"는 지금 실적에 비해 가격이 적당하다는 뜻이고, 다른 종목보다 더 오른다는 뜻이 아닙니다.', '나았던'
    else:
        s, than = '"사지 마세요"는 회사나 지금 가격이 기준에 맞지 않는다는 뜻이고, 곧 떨어진다는 뜻이 아닙니다.', '못했던'
    if c.get('n'):
        s += f' 과거에 같은 판정이 나온 {c["n"]:,}번 중에서 3년 수익이 다른 회사들의 중간값보다 {than} 비율은 {c["p"] * 100:.1f}%였습니다.'
    return s


def mixed(w):
    return ', '.join(f'{n} {w[k] * 100:.0f}%' for k, n in SCORE if w.get(k))


def parts(s, w):
    return ' · '.join(f'{n} {s[k]:.0f}' for k, n in SCORE if w.get(k))


def strength(way, risky=False):
    """차트로 정하는 세기(council.how)를 읽고 바로 움직일 수 있게 푼 한두 줄. 급락 위험은 사는 방법보다 먼저 말한다"""
    if way == 'split':
        return ['급락 위험이 평균보다 높고 차트도 꺾여 두 번에 나눠 삽니다.', f'계좌의 10%를 담는다면 지금 5%, 두 달 뒤 나머지 5%입니다. {council.REST}']
    if way == 'once':
        return ['급락 위험이 평균보다 높으니 크게 떨어져도 버틸 수 있는지 먼저 확인하세요.'] * risky + ['한 번에 사도 됩니다. 계좌의 10% 이상을 담으세요.']
    return [f'차트도 꺾였으니 {council.HOW[way]}.'] if way else []


SCORE = (('f', '회사 가치'), ('n', '성장과 이익률'), ('t', '주가 흐름'), ('m', '시장 상황'))      # 순서를 정하는 점수. 비중이 있는 것만 말한다
ONE = {'fundamental': ('f', '회사 가치'), 'technical': ('t', '주가 흐름')}
SETS = {'ndx100': '나스닥100', 'top50': '시총 50위'}      # 점수판 전체가 S&P 500 안이다


def ranking(b, side, group=None, only=None, top=10):
    """"지금 뭐 사?"에 대한 글. 종합 점수(한 앱만 물었으면 그 앱의 점수) 높은 순서"""
    if not b:
        return '<b>순위를 보여 드릴 수 없습니다</b>\n오늘 점수판이 아직 만들어지지 않았습니다. 종목 이름을 주시면 그 종목은 바로 봐 드립니다.'
    group = group if group in SETS else None
    kind, yes = ('entry', ('buy',)) if side == 'buy' else ('holder', ('sell', 'trim'))
    rows = [r for r in b['rows'] if not group or r['t'] in b['sets'][group]]
    where = 'S&P 500 ' + (f'가운데 {SETS[group]} ' if group else '')
    if only:
        k, name = ONE[only]
        pick = sorted(rows, key=lambda r: -r[side]['s'][k])[:top]
        head, score = f'{name}만 보고 {"살" if side == "buy" else "팔"} 점수가 높은 순서', lambda r: r[side]['s'][k]
    else:
        hit = [r for r in rows if r[side]['a'] in yes]
        pick = sorted(hit or rows, key=lambda r: (yes.index(r[side]['a']) if hit else 0, r[side]['rank']))[:top]
        say = '지금 사세요' if side == 'buy' else '갖고 있다면 파세요, 줄이세요'
        head, score = f'{say}: {len(hit)}곳' if hit else f'지금 "{"사세요" if side == "buy" else "파세요"}"인 회사가 없습니다', lambda r: r[side]['v']
    L = [f'<b>{esc(head)}</b>', f'{where}{len(rows)}곳의 순위를 점수순으로 매겼습니다.', '']
    for i, r in enumerate(pick, 1):
        x = r[side]
        L.append(f'{i}. <b>{esc(r["n"])}</b> {r["t"]}  <b>{score(r):.0f}점</b>{" · 추정" if r.get("est") else ""}')
        if not only:
            tail = '' if side != 'buy' else ''.join(f' · {x}' for x, on in (('급락 위험 높은 편', (r.get('cr') or 0) > (b.get('crash') or 1)), ('차트가 꺾임', r['c'] == 'avoid')) if on)
            way = council.HOW.get(council.how(kind, x['a'], r['c'], r.get('cr'), b.get('crash'), r.get('fh')))
            L.append(f'    {council.WORDS[kind][x["a"]]}{f" · {way}" if way else ""} · {parts(x["s"], b["weights"])}{tail}')
    if not only and hit and len(hit) > top:
        L.append(f'나머지 {len(hit) - top}곳은 화면에서 볼 수 있습니다.')
    if not only:
        L += ['', f'순위는 {mixed(b["weights"])}로 정합니다.' + ('' if not b['weights'].get('n') else ' 차트는 순위가 아니라 한 번에 살지 나눠 살지를 정합니다.' if side == 'buy' else f' {council.TRIM}')]
        if side == 'buy':
            L.append('"사세요"는 실적에 비해 가격이 적당하다는 뜻입니다. 순위가 높을수록 더 오른다는 것은 과거 자료로 확인되지 않았습니다.')
    return _fit([*L, '', f'{day(b["asof"])} 미국 종가 기준 · <a href="https://seoks.app/pb/">전체 순위</a>'])


def answer(subject, signals, d, c, stand=None, ahead=()):
    """한 질문(entry 또는 holder)에 대한 글. 앞으로 무엇이 일어나면 답이 바뀌는지(ahead, watch.py)를 한마디 바로 아래에 둔다."""
    ask = '지금 새로 산다면' if d['kind'] == 'entry' else '이미 갖고 있다면'
    on = waits(d, c['pick'], signals)
    r = ((signals.get('technical') or {}).get('detail') or {}).get('risk') if 'technical' in d['used'] and d['engines']['technical']['state'] != 'missing' else None
    way = council.how(d['kind'], c['pick'], d['engines']['technical'].get('entry'), r.get('rate'), r.get('base'), d['engines']['fundamental'].get('holder')) if r and 'fundamental' in d['used'] else None
    L = [f'<b>{esc(title(subject))}</b> · {ask}', '', f'<b>{esc(headline(d, c["pick"], on))}</b>', *([esc(today(on))] if on else []), *map(esc, strength(way, bool(r) and r['rate'] > r['base'])), *([council.TRIM] if d['kind'] == 'holder' and c['pick'] == 'trim' and d['lead'] == 'fundamental' else []), esc(c['line'])]
    if (signals.get('fundamental') or {}).get('est') and 'fundamental' in d['used']:
        L += ['', EST]
    if (signals.get('fundamental') or {}).get('nq') and 'fundamental' in d['used']:
        L += ['', late(signals['fundamental']['nq'])]
    if subject.get('outside') and d['kind'] == 'entry':
        L += ['', 'S&P 500에 없는 회사라 순위와 추천에는 나오지 않습니다.']
    if ahead:
        L += ['', f'<b>{"모두 확인돼야 합니다" if len(d["shut"]) > 1 else "답이 바뀌는 때"}</b>', *[f'• {esc(watch.say(o, day))}' for o in ahead[:4]]]
    if stand:
        L += ['', f'{"살" if d["kind"] == "entry" else "팔"} 이유 100점 만점에 <b>{stand["value"]:.0f}점</b> ({'기다리는 회사' if d["answer"] == "wait" else chr(34) + council.WORDS[d["kind"]][d["answer"]] + chr(34)} {stand["of"]}곳 중 {stand["rank"]}위)',
              f'{parts(stand["s"], stand["weights"])}. 반영 비중은 {mixed(stand["weights"])}']
    if c['why']:
        L += ['', *[f'• {esc(x)}' for x in c['why']]]
    if r and d['kind'] == 'entry':
        L += ['', f'{"⚠️ 급락 위험이 높은 편입니다. " if r["rate"] > r["base"] else ""}{esc(r["text"])}']
    shown = [] if ahead else [t['text'] for t in d['conditions'] if t['text'] not in c['line']][:4]
    if shown:
        name = '모두 확인돼야 합니다' if len(d['shut']) > 1 else '답이 바뀌는 때'
        L += ['', f'<b>{name}</b>', *[f'• {esc(x)}' for x in shown]]
    if d['kind'] == 'entry' and c['pick'] == 'wait' and d['recheck']:
        L += ['', f'그 전에 답이 바뀌면 먼저 알려 드리고, 늦어도 {day(d["recheck"])}에 다시 보겠습니다.']
    # 앱이 '계산에 넣지 않은 위험'이라고 밝힌 것은 줄여 말하지 않는다
    risks = [x['text'] for k in d['used'] if d['engines'][k]['state'] != 'missing' for x in signals[k]['counter'] if x['text'].startswith('계산에 넣지 않은 위험')]
    if risks:
        L += ['', *[f'⚠️ {esc(x)}' for x in risks]]
    if d['event_soon']:
        L += ['', *[f'⚠️ {day(x["date"])} {esc(x["what"])}' for x in d['event_soon'][:2]]]
    L.append('')
    for k in d['used']:
        r, s = d['engines'][k], signals.get(k)
        if r['state'] == 'missing':
            L.append(f'⚪️ {policy.NAME[k]}  {esc(r["reason"])}')
        else:
            v = s['verdict']
            if r.get('short'):   # 앱이 판정하지 못한 것을 '기다림'이나 '유지'로 옮기지 않는다
                L.append(f'⚪️ {policy.NAME[k]}  {esc(v["label"])}')
                continue
            L.append(f'{DOT[v[d["kind"]]]} {policy.NAME[k]}  {(CHART if k == "technical" and d["kind"] == "entry" else SAYS[d["kind"]])[v[d["kind"]]]} · {esc(v["label"])}' + (' (자료 늦음)' if r['state'] == 'old' else ''))
    said = meaning(signals, d, c['pick'])
    if said:
        L += ['', esc(said)]
    weak = [k for k in d['weak'] if not (said and k == 'fundamental')]
    if weak and c['pick'] != 'unknown':
        L += ['', f'{"과 ".join(policy.NAME[k] for k in weak)} 신호는 과거에 아무 때나 매매했을 때보다 뚜렷이 낫지 않았습니다.']
    if c.get('opinion'):
        views = others(d['kind'], c)
        L += ['', *views] if views else []
    if c.get('doubt') and c['doubt'] not in risks:
        L += ['', f'<i>틀릴 수 있는 이유: {esc(c["doubt"])}</i>']
    seen = [contract.parse_time(signals[k]['data_as_of']) for k in d['used'] if d['engines'][k]['state'] != 'missing']
    foot = LEVEL[d['level']]
    if seen:
        t = min(seen).astimezone(KST)
        foot += f' · 가장 오래된 자료 {day(t.date())} {t:%H:%M}'
    return _fit(L + ['', foot])


def _fit(lines, limit=3900):
    """텔레그램 한 글의 상한(4,096자) 안으로. 줄 가운데를 자르지 않아 태그가 깨지지 않는다."""
    out, n = [], 0
    for x in lines:
        n += len(x) + 1
        if n > limit:
            return '\n'.join([*out, '…'])
        out.append(x)
    return '\n'.join(out)


def single(subject, engine, s, r, kinds):
    """한 앱만 물었을 때의 글. 앱이 낸 근거, 반대 근거, 조건, 고유 항목을 모두 싣는다."""
    head = f'<b>{esc(title(subject))}</b> · {policy.NAME[engine]}'
    if r['state'] == 'missing' and not r.get('shape'):
        return f'{head}\n\n<b>답을 미룹니다</b>\n{esc(r["reason"])}'
    v, c, detail = s['verdict'], s['confidence'], s.get('detail') or {}
    L = [head, '', f'<b>{esc(v["label"])}</b>', esc(v['line']), '']
    if s.get('est'):
        L += [EST, '']
    if s.get('nq'):
        L += [late(s['nq']), '']
    if r.get('shape'):   # 차트의 모양만 말한다. 사라거나 가져가라는 말로 읽힐 줄은 넣지 않는다
        L.append(f'⚠️ {esc(s["reason"])}')
    for k in [] if r.get('shape') else kinds:
        ask = '새로 산다면' if k == 'entry' else '갖고 있다면'
        if k == 'holder' and s.get('hc') and v[k] in ('sell', 'trim'):
            L.append(f'{DOT["wait"]} {ask}: 팔아야 한다는 근거를 다시 확인하는 중입니다. {esc(s["hc"])}')
        else:
            L.append(f'{DOT[v[k]]} {ask}: {council.WORDS[k][v[k]]}')
    if r['state'] == 'old':
        L += ['', f'⚠️ {esc(r["reason"])}. 지금 어떻게 할지 정하는 근거로 쓰지 마세요.']
    blocks = [('근거', [x['text'] for x in s['evidence']]), ('반대 근거', [x['text'] for x in s['counter']]),
              ('답이 바뀌는 때', [t['text'] for t in s.get('triggers', [])] + [f'{day(x["date"])} {x["what"]}' for x in s.get('next_checks', [])])]
    blocks += [(x['title'], x['lines']) for x in detail.get('sections', [])]
    seen = set()
    for name, lines in blocks:
        lines = [x for x in lines if not (x in seen or seen.add(x))]   # 앱이 자세한 설명에 같은 문장을 또 적어도 한 번만
        if lines:
            L += ['', f'<b>{esc(name)}</b>', *[f'• {esc(x)}' for x in lines]]
    if r.get('shape'):
        p = []
    elif c['kind'] == 'backtest':   # 무엇의 비율인지 함께 적는다. 차트 앱의 숫자는 오를 확률이 아니다
        p = [f'과거 비율 {c["p"] * 100:.0f}% (아무 때나 매매했을 때 {c["base_rate"] * 100:.0f}%, {c["n"]:,}번)', c['basis']]
    elif engine == 'fundamental' and c.get('n'):   # 처음 보는 회사로 잰 값. 살아남은 회사뿐이라 추정이라고 적는다
        p = [f'과거 비율 {c["p"] * 100:.1f}% (기준 {c["base_rate"] * 100:.0f}%, {c["n"]:,}번, 추정)', c['basis']]
    else:   # 재지 않은 숫자를 백분율로 보이면 정확해 보이기만 한다
        p = ['새 기간에서 확인한 적중률은 아직 없습니다.']
    t = contract.parse_time(s['data_as_of']).astimezone(KST)
    L += ['', *map(esc, p), f'자료 {day(t.date())} {t:%H:%M} 기준']
    if detail.get('url'):
        L.append(f'<a href="{esc(detail["url"])}">자세히 보기</a>')
    return _fit(L)


def progress(subject, state):
    """진행 중 글. state: {engine: None/True/False, 'council': bool}"""
    mark = {None: '◌', True: '●', False: '×'}
    L = [f'<b>{esc(title(subject))}</b> 보고 있습니다.', '']
    L += [f'{mark[v]} {policy.NAME[k]}' for k, v in state.items() if k in policy.NAME]
    if state.get('council'):
        L.append('◌ 의견을 모으는 중')
    return '\n'.join(L)


HELP = ('<b>석스 콜</b>입니다. 종목이나 시장을 물어봐 주세요.\n\n'
        '• 지금 뭐 사?\n• 엔비디아 지금 사 말아?\n• TSLA 들고 있는데 팔까?\n• 지금 시장 들어가도 돼?\n• 엔비디아 차트만 봐줘\n• 애플 펀더멘털 어때?\n\n'
        '사고판 뒤에는 이유를 한 줄로 남겨 두세요. 나중에 채점합니다.\n• 엔비디아 샀어, 실적이 좋아서\n• TSLA 안 샀어, 주가가 비싸서')
UNKNOWN = '어느 종목인지 찾지 못했습니다. 종목 이름이나 티커로 다시 물어봐 주세요. 예: 엔비디아 사 말아?, $AI 살까?'
