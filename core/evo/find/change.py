#!/usr/bin/env python3
"""검증 기준을 통과한 방법을 앱에 넣기까지: 제안 한 장 → 아스트라 검증 → 페이블 최종 판단과 적용(계정 B).
자산관리사와 판단 기준은 아스트라가 맞다고 해도 석스님께 여쭙는 편지까지만."""
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path, empty=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return empty


def save(path, d):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(path + '.tmp', path)


def homes(hub, ledger):
    return [os.path.join(hub, 'core/evo')] + ([os.path.join(ledger, 'wealth/evo')] if ledger else [])


def waiting(hub, ledger):
    return [p for h in homes(hub, ledger) for p in sorted(glob.glob(os.path.join(h, 'change', '*.json'))) if (load(p) or {}).get('state') == 'ask']


def outside(hub):
    """자기 경쟁장이 있는 앱들. 지금보다 나은 것이 있으면 [(앱, 이름, 무엇, 방법, 차이, 겨룬 수, 넣는 법)]"""
    out, WAIT = [], 4                                       # 60일 뒤의 결과로 겨루는 곳(README 4절)
    p = load(os.path.join(hub, 'pb/evo.json')) or {}
    v = [(r['versus']['r60'], r) for r in p.get('rows') or [] if (r.get('versus') or {}).get('blocks', 0) >= WAIT and not r.get('control') and not r.get('twin') and ('lead' in r or 'split' in r) and r['versus']['r60'] > 0 and r['versus']['crash'] <= .02]
    if v:
        _, r = max(v, key=lambda x: x[0])
        out.append(('pbrank', '석스 콜 순위', '순위를 정하는 점수의 비중', r['id'], r['versus'], len(p['rows']) - 1, 'core/pb/evo/genes.json의 champion과 champion_since를 이 후보로 바꾸고 core/pb/BLEND.md에 적는다'))
    a = load(os.path.join(hub, 'regime/arena.json')) or {}
    v = [(x['diff'], k, x) for k, x in (a.get('versus') or {}).items() if x['blocks'] >= a.get('need', 10) and x['days'] >= 3 and x['diff'] > 0]
    if v:
        _, k, x = max(v)
        out.append(('regime', '시장 국면', '반등이 진짜 바닥일 확률을 내는 규칙', k, x, len(a['versus']), HOW['regime']))
    return out


HOW = {
    'regime': 'core/regime/engine.py가 이름을 정할 때 쓰는 확률을 이 규칙의 것으로 바꾼다. 먼저 지난 자료로 이름이 달라지는 날을 뽑아 본다. 문턱 65/35와 국면의 뜻은 그대로 둔다. core/regime/test_engine.py와 validate.py를 돌린다. 옛 규칙은 겨루기에 그대로 남는다. 석스 콜·대세 협의체·자산관리사가 이 이름을 읽으므로, 자산관리사의 매수·매도 답이 달라지면 거기서 멈추고 finance 편지로 석스님께 여쭙는다',
}


def season(hub, month, now):
    """석 달에 한 번, 손이 많이 가는 두 경쟁장의 다음 세대를 계정 B에게"""
    if int(month[4:]) % 3 != 1:
        return
    path = os.path.join(hub, 'core/b/inbox', f'{now:%Y%m%d}-1500-금융-타점저울-다음세대.md')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(f"""# 타점과 펀더멘털 저울, 이번 분기 다음 세대 ({month})
- 보낸 곳: 서버 evo-find(core/evo/find/change.py)
- 할 때: 다음 정기 회차. 화~토 04:20~08:45에는 쓰지 않는다
- 실행: 모델 judge
- 급함: 이레 안
- 상한: 10%
- 결과 둘 곳: ta/evo/README.md와 fund/README.md의 결과 절, core/signal/finance/inbox/ 한 장
- 왜: 석스님 12/23 "금융앱 전체 기준으로 … 한꺼번에 해". 이 둘은 계산이 무거워 석 달에 한 번 돈다

## 할 일
1. core/evo/find/book.json에서 갈래가 stock이고 1차 시험을 넘은 후보 가운데 ta/evo/ind에 없는 것을 최대 다섯 개, 지표 파일로 옮긴다(ta/evo/README.md '새 지표 넣기').
2. 타점: 다시 번식하고, 지난번 뒤로 ta/log에 쌓인 앞날 기록으로 도전자를 챔피언과 견준다. 수익이 낫고 급락이 늘지 않으면 제안한다.
3. 펀더멘털 저울: fund/engine/evolve.py의 대표를 **앱이 실제로 쓰는 어림(model.growth, model.margins의 1년 뒤)**과 같은 표본에서 견준다. 나으면 제안한다.
4. 제안은 core/evo/change/{month}-<ta|fund>.json(모양은 change.py propose, state는 ask, 넣는 법은 how). 그 뒤 아스트라 검증과 적용은 서버가 이어 간다.
""")


def own(w):
    """그 앱의 고유한 방식이 얼마나 남나 0~1. 새로 찾은 재료(x_)와 모든 앱이 함께 쓰는 뇌 기억(mem)을 뺀 몫"""
    return sum(abs(v) for k, v in w.items() if not k.startswith('x_') and k != 'mem') / (sum(map(abs, w.values())) or 1)


def taken(hub, key, w):
    """새 재료가 이미 다른 앱의 규칙이 되었나. 앱들이 서로 닮아 가지 않게 한 재료는 한 앱에만"""
    used = {k for p in glob.glob(os.path.join(hub, 'core/evo/change', '*.json')) if (o := load(p)) and o['app'] != key and o['state'] != 'no' and isinstance(o['w'], dict) for k in o['w']}
    return any(k.startswith('x_') and k in used for k in w)


def propose(hub, ledger, month, now):
    """앱마다 지금보다 나은 방법 가운데 가장 나은 하나 → 제안 파일. 이미 물었는데 그 뒤로 새 결과가 없으면 다시 묻지 않는다"""
    season(hub, month, now)
    book, out = (load(os.path.join(HERE, 'book.json')) or {'cands': {}})['cands'], []
    for home in homes(hub, ledger):
        for key, s in ((load(os.path.join(home, 'status.json')) or {}).get('apps') or {}).items():
            old = [load(p) for p in glob.glob(os.path.join(home, 'change', f'*-{key}.json'))]
            for g in s.get('ready') or []:
                r = next(x for x in s['rows'] if x['id'] == g)
                if own(r['w']) < .5 or taken(hub, key, r['w']):
                    continue
                if any(o['gene'] == g and (o['state'] != 'no' or o['versus']['blocks'] >= r['versus']['blocks']) for o in old if o):
                    continue
                save(os.path.join(home, 'change', f'{month}-{key}.json'), {
                    'app': key, 'name': s['name'], 'what': s['what'], 'gene': g, 'w': r['w'], 'versus': r['versus'], 'rivals': len(s['rows']) - 1 + (s.get('dead') or 0), 'guard': bool(s.get('guard')), 'state': 'ask', 'made': now.isoformat(timespec='minutes'),
                    'parts': [{k: book[x[2:]].get(k) for k in ('id', 'name', 'expr', 'why', 'source', 'by', 'first', 'final')} for x in r['w'] if x.startswith('x_') and x[2:] in book]})
                out.append(f'{key}:{g}' if home.startswith(hub) else '비공개')
                break
    old = [load(p) for p in glob.glob(os.path.join(hub, 'core/evo/change', '*.json'))]
    for key, name, what, gene, versus, rivals, how in outside(hub):
        if any(o['app'] == key and o['gene'] == gene and (o['state'] != 'no' or o['versus'].get('blocks', 0) >= versus['blocks']) for o in old if o):
            continue
        save(os.path.join(hub, 'core/evo/change', f'{month}-{key}.json'), {'app': key, 'name': name, 'what': what, 'gene': gene, 'w': versus.get('w') or gene, 'versus': versus, 'rivals': rivals, 'guard': False, 'state': 'ask', 'made': now.isoformat(timespec='minutes'), 'parts': [], 'how': how})
        out.append(f'{key}:{gene}')
    return out


def fluke(d):
    """실력이 모두 같아도 지금 방법을 앞서는 것이 하나 이상 나올 비율. 막는 조건이 아니라 함께 보는 값"""
    n = max(1, d.get('rivals') or 1)
    return f"\n함께 볼 값: 지금까지 겨룬 {n}벌(중간에 뺀 것까지)의 실력이 지금 방법과 모두 같아도, 우연히 앞서는 것이 하나 이상 나올 비율은 약 {n / (n + 1):.0%}입니다. 이 비율이 높다는 것만으로는 막지 않지만, 앞선 폭과 묶음마다의 차이(by)를 읽을 때 감안해 주세요.\n"


def prompt(d):
    if d.get('text'):
        return d['text'] + fluke(d) + ANSWER
    return f"""할 일: 투자 앱의 규칙 하나를 바꿔도 되는지, 계산과 자료의 잘못을 찾아 주세요. 개인 투자자 한 사람이 쓰는 분석 도구예요.

우리 원칙: 새 규칙이 검증 기준을 통과하면 바꿉니다. 검증 기준은 실제 기록에서 정해진 횟수 넘게 겨뤄 지금 규칙보다 앞서고, 아래 세 가지 잘못이 없는 것입니다. 이보다 높은 기준은 세우지 않아요. 그래서 '차이가 작다'거나 '95% 구간이 0을 넘는다'는 것만으로는 막지 않아요. 막아야 하는 것은 셋입니다.
1. 계산이 틀렸다(적힌 숫자끼리 맞지 않는다, 재는 법이 규칙의 쓰임과 어긋난다)
2. 그날 알 수 없던 값을 썼다(앞날을 봤다)
3. 표본이 너무 적거나 한두 번의 결과가 전부를 만들었다

앱: {d['name']} — {d['what']}
바꾸려는 방법(재료마다의 무게): {json.dumps(d['w'], ensure_ascii=False)}
now는 앱의 지금 답, x_로 시작하는 것은 새로 찾은 재료예요. 재료는 그날 후보들 사이의 순위(0~1)로 바꿔 무게대로 더합니다.

실제 기록으로 겨룬 결과(적은 뒤에 생긴 시세로만 채점, 지금 방법과의 차이)
{json.dumps(d['versus'], ensure_ascii=False)}
days 함께 산 날 · blocks 결과 기간이 겹치지 않는 묶음 수 · diff 그 묶음들의 평균 차이 · every 모든 날의 평균 차이 · need 적어도 있어야 하는 묶음 수 · by 묶음마다의 차이. 함께 겨룬 다른 방법 {d['rivals']}벌 가운데 가장 나은 것을 골랐습니다.

새 재료의 과거 시험(first 앞 시기, final 아껴 둔 뒤 시기를 한 번만)
{json.dumps(d['parts'], ensure_ascii=False, indent=1)}
add 이미 쓰는 재료를 다 본 뒤에 더해 준 몫 · t 그 몫의 t값 · tries 지금까지 시험한 후보 수 · luck 그만큼 여러 개를 시험했을 때 우연히 이만큼 나올 확률.
종목 시험은 지금 지수에 들어 있는 회사로 했기 때문에 살아남은 회사 쪽으로 치우쳐 있습니다. 가장 많이 오른 10%를 뺀 결과(plain)를 함께 봐 주세요.
""" + fluke(d) + ANSWER


ANSWER = """

답 모양: 아래 JSON 하나만.
{"ok": true 또는 false, "why": "가장 중요한 이유 두세 문장", "problems": ["찾은 문제마다 한 줄"], "watch": "바꾼 뒤 무엇이 보이면 되돌려야 하는지 한 줄"}"""


def letters(hub, ledger, home, path, d, now):
    """아스트라가 맞다고 한 것을 다음 사람에게"""
    secret, day, rel = not home.startswith(hub), now.strftime('%Y%m%d-%H%M'), os.path.relpath(path, hub if home.startswith(hub) else ledger)
    if d['guard']:
        box = os.path.join(ledger, 'mail/finance/in') if secret else os.path.join(hub, 'core/signal/finance/inbox')
        text = f"""# {d['name']}: 지금보다 조금 나은 규칙이 나왔고 아스트라도 맞다고 했습니다
- 보낸 곳: 서버 evo-find
- 받는 곳: finance
- 급함: 오늘
- 읽을 파일: {rel}
- 할 일: 페이블이 마지막으로 보고, 바꿔도 되는지 석스님께 한 번 여쭙는다. 말씀이 있기 전에는 아무것도 바꾸지 않는다.
- 회신 받을 곳: core/signal/hq/inbox/
"""
    else:
        todo = f"3. {d['how']}\n4. 제안 파일 state를 done으로.\n" if d.get('how') else f"""3. 앱이 답을 만드는 코드에 이 방법을 넣는다. 그 앱의 지침과 시험을 따른다. **바꾸기 전 답은 prev라는 이름으로 계속 계산해** core/evo/apps.py의 그 앱 줄에 넣는다(되돌릴 때 쓴다).
4. `python3 core/evo/arena.py switched {d['app']} {d['gene']}` → 제안 파일 state를 done으로.
5. 노선도에 알린다: 같은 커밋에 core/map/inbox/ 한 장(형식 core/map/README.md, kind는 로직). 무엇을 왜 바꿨는지 두 문장으로.
"""
        box = os.path.join(hub, 'core/b/inbox')
        text = f"""# {d['name']} 규칙 바꾸기: {d['gene']}
- 보낸 곳: 서버 evo-find(core/evo/find/change.py)
- 할 때: 다음 정기 회차. 화~토 04:20~08:45에는 쓰지 않는다
- 실행: 모델 top(페이블이 마지막 판단)
- 급함: 이틀 안
- 상한: 5%
- 결과 둘 곳: {rel}의 state와 judge, core/signal/finance/inbox/ 한 장
- 왜: 석스님 12/24 "검증 기준 통과하면 교체로 하는데.. 검증 기준을 너무 높이지는 말고"(core/evo/find/README.md 4절)

## 할 일
0. 앱마다 각각의 방식이 있어야 한다(12/23 석스님). 넣은 뒤에도 그 앱만의 보는 눈이 남는지, 다른 앱과 고른 것이 거의 같아지지 않는지 본다. 그렇게 되면 막고 이유를 적는다.
1. 제안 파일을 읽는다. 아스트라의 답은 gpt 칸에 있다. 계산 잘못, 앞날 보기, 너무 적은 표본이 없으면 바꾼다. 차이가 작다는 것만으로는 막지 않는다. 막으면 state를 no로 하고 이유를 judge에 적는다.
2. core/decisions/APP_DECIDE.md 4·7·8대로 결정 줄을 먼저 올린다.
{todo}5. 실제 주소에서 확인하고, 앱 화면에는 시험 과정이나 규칙 이름을 넣지 않는다.
"""
    os.makedirs(box, exist_ok=True)
    with open(os.path.join(box, f"{day}-금융-규칙바꾸기-{d['app']}.md"), 'w', encoding='utf-8') as f:
        f.write(text)


def verify(hub, ledger, now, cli):
    """기다리는 제안을 아스트라에게. 답이 없으면 그대로 두고 다음 날 다시 묻는다(답 없이 바꾸지 않는다)"""
    bad = []
    for path in waiting(hub, ledger):
        d, home = load(path), os.path.dirname(os.path.dirname(path))
        name = d['name'] if home.startswith(hub) else '비공개 앱'
        try:
            a = cli('gpt', f"{now:%Y%m%d}-evo-change-{d['app']}", prompt(d), '규칙 바꾸기 검증')
            if not isinstance(a, dict) or not isinstance(a.get('ok'), bool):
                raise RuntimeError('답 모양이 다름')
        except Exception as e:
            bad.append(f'{name} 아스트라 검증을 받지 못함({type(e).__name__} {str(e)[:80]})')
            continue
        d.update(gpt={**a, 'at': now.isoformat(timespec='minutes')}, state='ok' if a['ok'] else 'no')
        save(path, d)
        if a['ok']:
            letters(hub, ledger, home, path, d, now)
        print(name, d['gene'], '아스트라:', '맞음' if a['ok'] else '막음')
    return bad
