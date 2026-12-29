#!/usr/bin/env python3
"""기업 TOP100의 「최근 어닝콜 핵심」을 아스트라가 쓴다(12/29 19:58 석스님 "실적 가이던스에 최근 어닝콜 핵심 내용이 탭 하나 새로 해서 넣어주면 좋을듯 해. 이거 아스트라 시켜").

읽는 것(비공개 장부): radar/cards_api의 가장 새 카드 + radar/calls_ko의 문답 요지. 문답 요지가 없는 새 콜은 녹취 정리본(digest/calls)의 문답을 바로 읽는다.
쓰는 것(공개): top100 저장소 data/calls/<티커>.json. 원문 인용은 싣지 않는다.
  {t, fq, date, head, points:[{t, x, so, tone:up|dn|mix}]×4, ask:[{who, q, a, dodge}]×3, changed:[..], watch:[..], src}
검사: 칸 수, 글자 수, 숫자가 읽은 글에 있는지, 주가와 투자 의견이 없는지. 틀리면 그 회사만 까닭과 함께 한 번 더 묻고, 그래도 틀린 줄은 뺀다. 남는 것이 모자라면 싣지 않고 앞 판을 둔다.

  python3 core/radar/call_key.py todo --ledger L --site S          # 할 회사가 있으면 1을 찍고 0으로 끝남(skip_if는 --check)
  python3 core/radar/call_key.py run  --ledger L --site S [--only AAPL,NVDA] [--max 100] [--minutes 45]
"""
import argparse, glob, hashlib, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from qa_check import en_numbers, ko_numbers, num_in

V = 1          # 틀이나 지시를 바꾸면 올린다. 올리면 모두 다시 쓴다
PER = 3        # 한 번에 묻는 회사 수
BAN = re.compile(r'목표\s?주가|투자\s?의견|매수|매도|저평가|고평가|주가가|주가는|주가를|역풍|순풍|헤드윈드|테일윈드|시사한다|주목된다|눈길을')
DODGE = re.compile(r'답하지 않|밝히지 않|말하지 않|내놓지 않|피했|미뤘|언급하지 않|공개하지 않')

ASK = """너는 미국 기업의 실적 발표를 처음 공부하는 사람에게 풀어 주는 기자다. 아래 회사마다 가장 최근 어닝콜(실적 발표 뒤 경영진이 투자자와 나눈 대화)의 요지가 있다. 그 글만 근거로 회사마다 한 화면에 들어갈 핵심을 쓴다.

칸
- head: 이 어닝콜을 한 문장으로. 46자 이하. 회사가 무엇을 말했고 그래서 무엇이 달라지는지.
- points: 정확히 4개. 중요한 순서. 적어도 하나는 나빠졌거나 걱정되는 것.
  - t: 제목 20자 이하(명사구나 짧은 말).
  - x: 무슨 말을 했나. 한두 문장, 60~105자. 숫자를 하나 이상 넣고, 무엇과 견준 것인지(1년 전, 직전 분기, 지난 전망) 함께 쓴다.
  - so: 그래서 매출이나 이익에 무엇이 달라지나. 한 문장, 55자 이하. x를 되풀이하지 않는다.
  - tone: up(좋아짐) | dn(나빠짐) | mix(섞임)
- ask: 정확히 3개. 투자자들이 가장 궁금해한 것. 같은 주제를 두 번 넣지 않고 points와도 되도록 겹치지 않게 한다.
  - who: 물은 곳의 한글 이름(예: 골드만삭스). 모르면 "".
  - q: 물음 한 문장, 45자 이하.
  - a: 경영진의 답. 한두 문장, 95자 이하. 누가 답했는지는 쓰지 않아도 된다.
  - dodge: 핵심을 답하지 않고 넘어갔으면 true. true면 a에 무엇을 답하지 않았는지 적는다.
- changed: 지난 분기와 견줘 달라진 말 0~2개. 한 문장, 60자 이하. 자료에 지난 분기와 견준 내용이 없으면 [].
- watch: 다음 발표에서 볼 숫자 2개. 28자 이하의 짧은 말. 가능하면 기준이 되는 숫자를 넣는다.

글
- 한국어 한다체, 문장은 '~다'로 끝맺는다(t와 watch는 빼고). 짧고 쉽게.
- 어려운 말은 풀어 쓴다: 가이던스는 회사 전망, 수주잔고는 받아 놓은 주문, 총마진은 매출총이익률, 캐펙스는 설비투자, 램프업은 생산을 늘리는 것. 역풍과 순풍은 무엇이 얼마나 부담이나 도움이 되는지로.
- 돈은 $114.5B, $820M처럼 쓴다. 다른 통화는 자료에 적힌 대로 쓴다. 자료에 없는 숫자를 쓰거나 새로 계산하지 않는다.
- '상당한', '긍정적인', '견조한' 같은 애매한 말, 주가, 목표 주가, 사거나 팔라는 말, 줄표(—)와 가운뎃점(·) 나열은 쓰지 않는다.
- 회사가 한 말과 사실을 가른다. 전망과 주장은 '회사는 ~로 본다'처럼 쓴다.

답은 JSON 하나만: {"회사 티커": {"head":"","points":[{"t":"","x":"","so":"","tone":""}],"ask":[{"who":"","q":"","a":"","dodge":false}],"changed":[],"watch":[]}}
"""


def jl(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def cards(L):
    """회사마다 가장 새 카드"""
    out = {}
    for p in sorted(glob.glob(os.path.join(L, 'radar', 'cards_api', '20??-??-??-*.json'))):
        b = os.path.basename(p)[:-5]
        out[b[11:]] = p
    return out


def pack(L, t, p):
    """아스트라에게 줄 글. (글, 카드)"""
    c = jl(p)
    if not c:
        return None, None
    o = [f'### {t} 회계 {c.get("fiscal_q")} 발표 {c.get("call_date")}', '[사실]']
    o += [f'- {x.get("ko")}' for x in c.get('facts') or []]
    o += ['[달라진 것]'] + [f'- ({x.get("kind")}) {x.get("text")}' for x in c.get('changed') or []]
    o += ['[회사 전망]'] + [f'- {x.get("item")}: {x.get("value")} (지난 전망 대비 {x.get("vs_prev") or "모름"})' for x in c.get('guide') or []]
    o += [f'- 지난 전망과 견줌: {x.get("item")} {x.get("guided") or ""} → {x.get("actual") or ""} {x.get("verdict") or ""}' for x in c.get('said_vs_done') or []]
    k = jl(os.path.join(L, 'radar', 'calls_ko', f'{t}-{c.get("fiscal_q")}.json'))
    if k and k.get('call_date') == c.get('call_date') and k.get('qa'):
        o += ['[경영진이 먼저 한 말]'] + [f'- {x.get("topic")}: {x.get("ko")}' for x in k.get('prepared') or []]
        o += ['[달라진 말]'] + [f'- ({x.get("kind")}) {x.get("text")}' for x in k.get('changed') or []]
        o += ['[문답]'] + [f'{x.get("n")}. ({x.get("firm_ko") or ""}) 물음: {x.get("q_ko")} 답: {x.get("a_ko")}' for x in k['qa'][:14]]
        d = k.get('deep') or {}
        o += ['[여러 명이 물은 주제] ' + ', '.join(f'{x.get("t")}({x.get("k")}명)' for x in d.get('topics') or [])]
        o += ['[답을 피한 것]'] + [f'- {x.get("q")}: {x.get("why")}' for x in d.get('dodged') or []]
        o += ['[볼 것] ' + ' / '.join(k.get('watch') or [])]
    else:
        d = jl(os.path.join(L, 'digest', 'calls', f'{c.get("call_date")}-{t}.json'))
        qa = ((d or {}).get('sections') or {}).get('qa') or []
        if not qa:
            return None, c       # 문답이 아직 없으면(보도자료만 나온 때) 기다린다
        o += ['[문답 원문]', '\n'.join(f'{x.get("speaker")}({x.get("role")}): {x.get("text")}' for x in qa if x.get('role') != 'Operator')[:42000]]
    return '\n'.join(o), c


def sig(c):
    return hashlib.sha1(f'{V}|{c.get("call_date")}|{c.get("fiscal_q")}'.encode()).hexdigest()[:10]


def todo(L, S, only=None):
    names = list(jl(os.path.join(S, 'data', 'reports.json'), {}))
    have, out = cards(L), []
    for t in names:
        if (only and t not in only) or t not in have:
            continue
        c = jl(have[t]) or {}
        old = jl(os.path.join(S, 'data', 'calls', t + '.json'), {})
        if only or old.get('src') != sig(c):
            txt, c = pack(L, t, have[t])
            if txt:
                out.append((t, txt, c))
    return out


def faults(d, txt):
    """[(자리, 까닭)]"""
    bad, pool = [], [(k, v) for k, v, _ in ko_numbers(txt)] + list(en_numbers(txt))

    def line(at, s, top, end=True):
        s = s if isinstance(s, str) else ''
        if not s.strip():
            bad.append((at, '비어 있음'))
        elif len(s) > top:
            bad.append((at, f'{len(s)}자, {top}자 이하여야 함'))
        elif end and not re.search(r'다[.]?$', s.strip()):
            bad.append((at, "'~다'로 끝나지 않음"))
        m = BAN.search(s)
        if m:
            bad.append((at, f'쓰지 않는 말: {m.group(0)}'))
        if '—' in s:
            bad.append((at, '줄표를 씀'))
        nums = list(ko_numbers(s)) + [(k, v, f'{v:g}') for k, v in en_numbers(s) if re.search(r'\$|[BM]\b', s)]
        for k, v, raw in nums:
            if not (k == 'n' and v <= 10) and not num_in(k, abs(v), [(a, abs(b)) for a, b in pool]):
                bad.append((at, f'자료에 없는 숫자: {raw}'))
                break
    if not isinstance(d, dict):
        return [('', 'JSON이 아님')]
    line('head', d.get('head'), 60)
    for n, key, subs in ((4, 'points', (('t', 26, 0), ('x', 130, 1), ('so', 75, 1))), (3, 'ask', (('q', 60, 0), ('a', 120, 1)))):
        a = d.get(key) if isinstance(d.get(key), list) else []
        if len(a) != n:
            bad.append((key, f'{len(a)}개, {n}개여야 함'))
        for i, x in enumerate(a):
            for f, top, end in subs:
                line(f'{key}.{i}.{f}', x.get(f) if isinstance(x, dict) else '', top, end)
            if key == 'ask' and isinstance(x, dict) and x.get('dodge') and not DODGE.search(x.get('a') or ''):
                bad.append((f'ask.{i}.a', 'dodge가 true인데 무엇을 답하지 않았는지 없음'))
    for key, top, end in (('changed', 78, 1), ('watch', 40, 0)):
        for i, x in enumerate(d.get(key) or []):
            line(f'{key}.{i}', x, top, end)
    return bad


def keep(d, bad):
    """틀린 줄을 뺀다. 넷 가운데 셋, 물음 둘은 남아야 싣는다"""
    hit = {b[0] for b in bad}
    if any(h in ('', 'head') for h in hit):
        return None
    for key in ('points', 'ask', 'changed', 'watch'):
        d[key] = [x for i, x in enumerate(d.get(key) or []) if not any(h == f'{key}.{i}' or h.startswith(f'{key}.{i}.') for h in hit)]
    d['points'], d['ask'], d['changed'], d['watch'] = d['points'][:4], d['ask'][:3], d['changed'][:2], d['watch'][:2]
    return d if len(d['points']) >= 3 and len(d['ask']) >= 2 else None


def ask(meter, label, txt):
    import api_card as AC
    out = AC.astra_call(meter, label, '', [ASK], [txt])
    m = re.search(r'\{.*\}', out, re.S)
    return json.loads(m.group(0)) if m else {}


class Meter:
    bucket = 'earnings'

    def __init__(self):
        self.calls = []


def group(a, items, meter):
    done = 0
    try:
        got = ask(meter, ' '.join(t for t, _, _ in items), '\n\n'.join(x for _, x, _ in items))
    except (RuntimeError, ValueError, OSError) as e:
        print('  답 없음:', ', '.join(t for t, _, _ in items), str(e)[:160])
        return 0
    fix = {t: faults(got.get(t), x) for t, x, _ in items}
    redo = [(t, x, c) for t, x, c in items if fix[t]]
    if redo:
        body = '\n\n'.join(f'{x}\n[먼저 쓴 글]\n{json.dumps(got.get(t), ensure_ascii=False)}\n[고칠 곳]\n' + '\n'.join(f'- {p}: {w}' for p, w in fix[t]) for t, x, _ in redo)
        try:
            again = ask(meter, '고침 ' + ' '.join(t for t, _, _ in redo), '먼저 쓴 글에서 [고칠 곳]만 고치고 나머지는 그대로 두어 회사마다 모든 칸을 다시 낸다.\n\n' + body)
            for t, x, _ in redo:
                b = faults(again.get(t), x)
                if len(b) <= len(fix[t]):
                    got[t], fix[t] = again.get(t), b
        except (RuntimeError, ValueError, OSError) as e:
            print('  고침 답 없음:', str(e)[:160])
    for t, _, c in items:
        for b in fix[t]:
            print(f'  {t} {b[0]}: {b[1]}')
        d = keep(got.get(t) or {}, fix[t])
        if not d:
            print(f'  {t}: 싣지 않음')
            continue
        doc = {'t': t, 'fq': c.get('fiscal_q'), 'date': c.get('call_date'), **{k: d.get(k) for k in ('head', 'points', 'ask', 'changed', 'watch')}, 'src': sig(c)}
        os.makedirs(os.path.join(a.site, 'data', 'calls'), exist_ok=True)
        with open(os.path.join(a.site, 'data', 'calls', t + '.json'), 'w', encoding='utf-8') as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
            f.write('\n')
        done += 1
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['todo', 'run'])
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--site', required=True)
    ap.add_argument('--only')
    ap.add_argument('--max', type=int, default=100)
    ap.add_argument('--minutes', type=int, default=45)
    a = ap.parse_args()
    L = todo(a.ledger, a.site, set(a.only.split(',')) if a.only else None)[:a.max]
    print(f'어닝콜 핵심: 쓸 회사 {len(L)}곳 {" ".join(t for t, _, _ in L[:12])}')
    if a.cmd == 'todo':
        return 0 if not L else 1          # 0이면 실행기가 건너뛴다
    end, meter, G = time.time() + a.minutes * 60, Meter(), [L[i:i + PER] for i in range(0, len(L), PER)]
    with ThreadPoolExecutor(3) as ex:
        n = sum(ex.map(lambda g: group(a, g, meter) if time.time() < end else 0, G))
    print(f'어닝콜 핵심: {n}/{len(L)}곳, 부른 횟수 {len(meter.calls)}, 토큰 {sum(c.get("tokens") or 0 for c in meter.calls)}')
    return 0 if n or not L else 1


if __name__ == '__main__':
    sys.exit(main())
