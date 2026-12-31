#!/usr/bin/env python3
"""kick을 저절로 돌린다: 새 콜이 오면 신호를 뽑고, 신호가 모이면 다시 엮고, 지난 예측을 채점한다.
(12/29 06:45 석스님 "지속적인 퍼포먼스를 원하는거지 1회용이 아니야", 12/30 08:24 "이런걸 빠르게 캐치할 수 있는 시스템을 갖추는게 너가 할일이야")

  job.py todo --ledger L            # 할 일이 없으면 0(실행기가 건너뜀), 있으면 1
  job.py run  --ledger L --out radar/kick.json [--max 6] [--minutes 40] [--dry]
차례
 1. 뽑기: 새 콜 하나에 아스트라 한 번(medium). 인용과 숫자를 코드가 원문과 맞춘다 → future/kick/sig/<티커>.json
 2. 채점: 시험을 건 회사가 새로 발표했으면 그 콜로 맞음, 틀림, 아직을 정한다. 인용이 원문에 없으면 아직으로 둔다 → changes.json의 test.done, score.jsonl
 3. 엮기: 새 신호를 낸 회사가 다섯 곳 넘게 모이거나 이레가 지났을 때만. 묶기와 판단은 아스트라, 읽고 고르고 고치기는 오퍼스(만든 쪽이 심사하지 않음)
    오퍼스를 못 부르는 날은 pending.json에 두고 나가 있는 판을 그대로 둔다. 다음 회차가 이어서 고친다
 4. 공개본: pub.py가 radar/kick.json을 만든다. 글 검사에 막히면 앞 판을 둔다
"""
import argparse, datetime as dt, glob, json, os, re, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '../../..'))
for p in (os.path.join(HUB, 'core/radar'), os.path.join(HUB, 'core/tools'), HERE):
    sys.path.insert(0, p)
import shape as SH  # noqa: E402
import signals as SG  # noqa: E402
import weave as WV  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
KEEP = 45      # 엮을 때 쓰는 신호의 나이(날)
FRESH = 21     # 이보다 오래된 콜은 새 콜로 보지 않는다
NEED, WAIT = 5, 7
TOP, MIN = 5, 7

GRADE = """아래에 미국 기업의 새 어닝콜 전문과, 지난번에 걸어 둔 예측이 있다. 예측마다 이번 콜로 맞았는지 정한다. 콜에 답이 뚜렷하지 않으면 '아직'이다. 짐작하지 않는다. JSON만 답해라.
{"r":[{"n":번호,"done":"맞음|틀림|아직","why":"한국어 한 문장 50자 이하, 숫자와 함께","quote":"그 근거인 영어 원문 그대로 8낱말 이상, 아직이면 빈칸"}]}
"""
EDIT = """너는 투자 신문의 편집장이다. 다른 AI가 여러 회사의 어닝콜을 엮어 쓴 변화 여러 개와 그 근거 원문이 있다. 석스님은 미국 주식 투자자이고, 처음 보는 사람도 바로 알아듣는 쉬운 글을 원하신다.
할 일
1. 근거 원문과 맞춰 틀리거나 부풀린 말을 고치거나 뺀다. 원문에 없는 숫자를 넣지 않는다. 억지로 이어 붙인 줄은 뺀다.
2. 가장 쓸모 있는 것을 다섯 개까지 고르고 중요한 차례로 놓는다. 나빠지는 쪽 이야기가 적어도 하나 있어야 한다. 근거가 약하면 다섯을 채우지 않는다. '지금 나가 있는 것'과 같은 변화면 id를 그대로 쓰고, 새로 알게 된 것을 반영한다.
3. 글을 고친다. title은 28자 이하로 무엇이 달라졌는지 바로 알게, so는 그래서 투자자가 무엇을 달리 볼지, before와 now는 한 회사가 전에 한 말과 이번에 한 말. '까닭', '값'(가격 뜻), '몫'(비중 뜻), 가운뎃점, 줄표를 쓰지 않는다. 주가 예상과 사라 팔라는 말은 쓰지 않는다.
4. win과 lose에서 amt가 비었으면, 회사가 말한 다른 크기(성장률, 물량, 이익률 변화)를 amt_ko(14자 이하)와 mean(그 크기가 무엇인지 16자 이하)에 적는다. 근거에 없으면 비운다.
5. tag를 더한다: 단추에 쓸 이름, 공백 포함 6자 이하(예: 광통신, 부품 선금). 금액이 있으면 of에 그것이 무엇인지 한 낱말(매출, 주문, 선금, 비용)을 적는다.
6. win과 lose의 회사마다, 같은 것을 견줄 수 있을 때만 was_ko(그 회사가 전에 한 말)와 now_ko(이번에 한 말)를 적는다. 화면에 그대로 띄우는 우리말 문장으로 32자 이하, 마침표 없이, 원문을 옮기지 않고 요지로 쓴다(예: '물량의 75% 이상이 계약됐다', '물량의 80%가 계약됐다'). 전에 한 말이 근거에 없으면 둘 다 비운다.
칸의 이름과 모양은 받은 그대로 두고, 고른 변화만 {"changes":[...]}로 답한다. JSON만.
"""


def now():
    return dt.datetime.now(KST)


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def js(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def ago(d):
    return (now().date() - dt.date.fromisoformat(d)).days


class Kick:
    def __init__(self, L):
        self.L, self.R = L, os.path.join(L, 'future/kick')
        self.by = SG.calls(L)
        self.ch = jl(os.path.join(self.R, 'changes.json')) or {'changes': []}
        self.st = jl(os.path.join(self.R, 'state.json')) or {'woven': self.ch.get('asof', '2026-01-01'), 'since': []}
        self.sig = {os.path.basename(p)[:-5]: jl(p) for p in glob.glob(os.path.join(self.R, 'sig/*.json'))}

    def new(self):
        return sorted((t for t, C in self.by.items() if t not in SG.SKIP and ago(C[-1][0]) <= FRESH and (self.sig.get(t) or {}).get('date', '') < C[-1][0]),
                      key=lambda t: self.by[t][-1][0], reverse=True)

    def due(self):
        """새 콜이 나와 채점할 수 있는 시험. 한 콜은 한 번만 본다"""
        out = {}
        for c in self.ch['changes'] + self.ch.get('old', []):
            for i, x in enumerate(c.get('test', [])):
                C = self.by.get(x['t'])
                if C and x.get('done') in (None, '', '아직') and C[-1][0] > max(c.get('date', ''), x.get('seen', '')):
                    out.setdefault(x['t'], []).append((c, i))
        return out

    def ready(self):
        n = len(set(self.st['since']))
        return os.path.exists(os.path.join(self.R, 'pending.json')) or n >= NEED or n and ago(self.st['woven']) >= WAIT


def codex(meter, label, txt):
    import api_card as AC
    return SG.parse(AC.astra_call(meter, label, '', [], [txt]))


def opus(meter, label, txt):
    """편집은 크레딧의 오퍼스. 날짜와 예산은 레이더 카드와 같은 곳(api/opus.json, 예산판)을 따른다"""
    import api_card as AC
    f = jl(os.path.join(HUB, 'core/radar/api/opus.json'), {}) or {}
    if now().strftime('%Y-%m-%d') < f.get('from', '9999'):
        raise RuntimeError('오퍼스 크레딧을 쓰는 날이 아직 아님')
    if AC.CA.plan_call('judge', meter.bucket)[0] != AC.CA.tier('judge'):
        raise RuntimeError('예산이 앞서 오퍼스를 못 씀')
    return SG.parse(AC.API_CALL(meter, label, AC.CA.tier('judge'), [EDIT], [txt], max_tokens=32000))


def extract(K, meter, t):
    with tempfile.TemporaryDirectory() as w:
        SG.pack(argparse.Namespace(ledger=K.L, since='', only=t, out=w))
        os.makedirs(w + '/a')
        js(f'{w}/a/{t}.json', codex(meter, f'{t} 신호', open(f'{w}/{t}.md', encoding='utf-8').read()))
        SG.check(argparse.Namespace(ledger=K.L, ans=w + '/a', out=w + '/s.json'))
        S = jl(w + '/s.json')[0]
    js(os.path.join(K.R, 'sig', t + '.json'), S)
    K.sig[t] = S
    K.st['since'].append(t)
    if S.get('sales'):   # SEC 숫자가 없는 회사의 화면에 쓴다
        p = os.path.join(K.R, 'sales.json')
        js(p, {**(jl(p) or {}), t: S['sales']})


def grade(K, meter, t, rows):
    d, p = K.by[t][-1]
    raw = SG.body(jl(p))
    q = '\n'.join(f"{n}. {c['title']} | 볼 숫자: {c['test'][i]['what']} | 맞음: {c['test'][i]['right']} | 틀림: {c['test'][i]['wrong']}" for n, (c, i) in enumerate(rows, 1))
    got = {r.get('n'): r for r in codex(meter, f'{t} 채점', f'{GRADE}\n[예측]\n{q}\n\n[{t} {d} 콜]\n{raw}').get('r', [])}
    nr = SG.NORM(raw)
    for n, (c, i) in enumerate(rows, 1):
        r, x = got.get(n) or {}, c['test'][i]
        ok = r.get('done') in ('맞음', '틀림') and len(r.get('quote', '').split()) >= 6 and SG.NORM(r['quote']) in nr
        x['seen'], x['done'] = d, r['done'] if ok else '아직'
        if ok:
            x['got'] = r.get('why', '')
            with open(os.path.join(K.R, 'score.jsonl'), 'a', encoding='utf-8') as f:
                f.write(json.dumps({'date': now().strftime('%Y-%m-%d'), 'id': c['id'], 'title': c['title'], 'made': c.get('date'), 't': t, 'what': x['what'], 'done': x['done'], 'why': x['got'], 'quote': r['quote'], 'call': d}, ensure_ascii=False) + '\n')
        print(f"  채점 {c['id']} {t}: {x['done']}")


def weave(K, meter, end):
    day = now().strftime('%Y-%m-%d')
    R = os.path.join(K.R, 'run', day)
    os.makedirs(R, exist_ok=True)
    A = argparse.Namespace(ledger=K.L, signals=R + '/signals.json', groups=R + '/groups.json', scan=R + '/scan.json', cards=R + '/ask', ans=R + '/ans', out='')
    if not os.path.exists(R + '/checked.json'):
        S = [s for s in K.sig.values() if ago(s['date']) <= KEEP]
        js(A.signals, S)
        A.out = R + '/ask1.md'
        WV.group(A)
        old = '\n'.join(f"{c['id']}: {c['title']}" for c in K.ch['changes'])
        js(A.groups, codex(meter, '변화로 묶기', open(A.out, encoding='utf-8').read() + '\n\n지금 나가 있는 변화(같은 것이면 id를 그대로 쓴다)\n' + old))
        A.out = A.scan
        WV.scan(A)
        for p in sorted(glob.glob(A.cards + '/*.md')):
            n = os.path.basename(p)[:-3]
            if time.time() > end:
                raise RuntimeError('시간이 다 됨. 다음 회차에 이어서')
            if not os.path.exists(f'{A.ans}/{n}.json'):
                try:
                    js(f'{A.ans}/{n}.json', codex(meter, f'{n} 판단', open(p, encoding='utf-8').read()))
                except (RuntimeError, ValueError) as e:
                    print('  답 없음', n, str(e)[:120])
        A.out = R + '/checked.json'
        WV.check(A)
    js(os.path.join(K.R, 'pending.json'), {'day': day, 'n': len(jl(A.signals)), 'to': max(s['date'] for s in jl(A.signals))})
    K.st['woven'], K.st['since'] = day, []


def edit(K, meter, fix=''):
    P = jl(os.path.join(K.R, 'pending.json'))
    R = os.path.join(K.R, 'run', P['day'])
    C = [c for c in jl(R + '/checked.json') if c['score'] >= MIN]
    S = {g['id']: g for c in jl(R + '/signals.json') for g in c['signals']}
    X = {r['id']: r['X'] for r in jl(R + '/scan.json')}
    if not C:
        os.remove(os.path.join(K.R, 'pending.json'))
        return print('  실을 만한 변화 없음. 앞 판을 둠')
    L = ['지금 나가 있는 것: ' + ', '.join(f"{c['id']} {c['title']}" for c in K.ch['changes'])]
    for c in C:
        ev = {e for k in ('links', 'win', 'lose') for x in c[k] for e in x['ev']}
        L.append(json.dumps({k: v for k, v in c.items() if k not in ('spread', 'first', 'odd')}, ensure_ascii=False) + '\n원문에 없는 숫자(살펴볼 것): ' + ', '.join(c['odd']) + '\n근거\n'
                 + '\n'.join(f"{e} {S[e]['quote'] if e in S else X[c['id']][e]['t'] + ' ' + X[c['id']][e]['d'] + ' ' + X[c['id']][e]['q']}" for e in sorted(ev) if e in S or e in X[c['id']]))
    got = opus(meter, 'kick 편집', '\n\n'.join(L) + fix)['changes'][:TOP]
    src = {c['id']: c for c in C}
    out = []
    for g in got:
        c = src.get(g.get('id'))
        if not c:
            continue
        ok = set(c['ids']) | set(X[c['id']]) | set(S)
        for k in ('links', 'win', 'lose'):
            g[k] = [x for x in g.get(k, []) if x.get('ev') and set(x['ev']) <= ok]
        if len(g['links']) >= 2 and g['win'] + g['lose']:
            out.append({**c, **g, 'date': P['day']})
    if len(out) < 2 or not any(c['lose'] for c in out):
        raise RuntimeError(f'편집 뒤 남은 변화 {len(out)}개, 앞 판을 둠')
    was = [c for c in K.ch['changes'] if any(x.get('done') in (None, '', '아직') for x in c.get('test', []))]   # 아직 채점하지 못한 예측은 옛 칸에서 계속 센다
    K.ch = {**K.ch, 'asof': P['day'], 'from': (dt.date.fromisoformat(P['day']) - dt.timedelta(KEEP)).isoformat(), 'to': P['to'], 'n': P['n'], 'changes': out, 'old': (was + K.ch.get('old', []))[:40]}
    return True


def publish(K, out, fresh=False):
    """(끝 코드, 막힌 말)"""
    keep = open(out, encoding='utf-8').read() if os.path.exists(out) else None
    js(os.path.join(K.R, 'changes.json'), K.ch)
    subprocess.run([sys.executable, os.path.join(HERE, 'pub.py'), '--ledger', K.L, '--out', out], check=True)
    r = subprocess.run([sys.executable, os.path.join(HUB, 'core/skills/seoks-writing/check.py'), 'scan', out], capture_output=True, text=True)
    if r.returncode:
        print('글 검사에 막혀 앞 판을 둠\n' + r.stdout[-800:])
        if keep is not None:
            open(out, 'w', encoding='utf-8').write(keep)
        return 1, r.stdout[-800:]
    if fresh:
        os.remove(os.path.join(K.R, 'pending.json'))
    return 0, ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['todo', 'run'])
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--out', default=os.path.join(HUB, 'radar/kick.json'))
    ap.add_argument('--max', type=int, default=6)
    ap.add_argument('--minutes', type=int, default=40)
    a = ap.parse_args()
    K = Kick(a.ledger)
    new, due = K.new(), K.due()
    print(f"kick: 새 콜 {len(new)} {' '.join(new[:12])} · 채점할 곳 {len(due)} · 엮기 {'예' if K.ready() else '아니오'}")
    if a.cmd == 'todo':
        return 1 if new or due or K.ready() else 0
    import api_card as AC
    meter, end, bad = AC.CA.Meter('radar', 'kick', bucket='earnings'), time.time() + a.minutes * 60, 0
    save = lambda: js(os.path.join(K.R, 'state.json'), K.st)
    jobs = [(extract, (K, meter, t)) for t in new[:a.max]] + [(grade, (K, meter, t, r)) for t, r in due.items()]
    for f, arg in jobs:
        if time.time() > end:
            break
        try:
            f(*arg)
        except (RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired) as e:
            bad += 1
            print('  못 함', f.__name__, arg[2], str(e)[:160])
        save()
    new_ed = False
    if K.ready() and time.time() < end:
        try:
            if not os.path.exists(os.path.join(K.R, 'pending.json')):
                weave(K, meter, end)
                save()
            new_ed = edit(K, meter)
        except (RuntimeError, ValueError, KeyError, AC.CA.BudgetStop, subprocess.TimeoutExpired) as e:
            print('  엮기 멈춤:', str(e)[:200])
    rc, why = publish(K, a.out, new_ed)
    if rc and new_ed:
        try:
            edit(K, meter, '\n\n앞서 고친 글이 아래 말 때문에 막혔다. 그 말을 쓰지 말고 다시 쓴다.\n' + why)
            rc, why = publish(K, a.out, True)
        except (RuntimeError, ValueError, KeyError, AC.CA.BudgetStop) as e:
            print('  다시 고치지 못함:', str(e)[:160])
    print(f"kick 끝: 부른 횟수 {len(meter.calls)}, 토큰 {sum(c.get('tokens') or 0 for c in meter.calls)}")
    return rc or (1 if bad and bad == len(jobs) else 0)


if __name__ == '__main__':
    sys.exit(main())
