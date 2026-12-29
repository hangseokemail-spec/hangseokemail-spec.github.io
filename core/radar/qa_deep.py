#!/usr/bin/env python3
"""실적 레이더 — 어닝콜 문답 '애널리스트가 몰린 주제 Top3'·'피한 답' · B 일감 20261212-1005 5번(감사 §4-3·4).

콜 하나의 문답 전체(비공개 seoks-ledger radar/calls_in/<키>.json)를 판정 모델 한 번(공용 통로 claude_api.py, judge 등급, earnings 칸)에 보내
고정 칸 JSON을 받는다:
  {"topics": [{"t": 주제(한국어 12자 안), "n": [문답 덩어리 번호…], "tone": "걱정"|"확인"|"칭찬"}] (많이 물은 순 최대 3),
   "dodged": [{"n": 덩어리 번호, "q": 물은 것 한 줄(한국어), "why": 피한 방식 한 줄}] (없으면 [] · 최대 3)}
코드가 번호·길이·개수를 검사하고 통과한 것만 seoks-ledger radar/calls_ko/deep/<키>.json(따로 둠 — finalize가 calls_ko를 다시 써도 남게)과
radar/calls_ko/<키>.json의 'deep' 칸에 붙인다. v2_build(advanced.apply)가 co.deep으로 공개 화면 어닝콜 절에 싣는다(질문 요지·주제만 — 답 풀이 아님).

차례: 새 콜(--new-from 날짜 뒤)은 다 · 지난 콜은 하루 --backlog곳(기본 15)씩, 새 콜 먼저.
  python3 core/radar/qa_deep.py --ledger <seoks-ledger> [--new-from 2026-12-09] [--backlog 15] [--only AVGO-FY2026Q4] [--dry|--check]
  python3 core/radar/qa_deep.py selftest
"""
import argparse, datetime as D, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
KST = D.timezone(D.timedelta(hours=9))
TONES = ('걱정', '확인', '칭찬')

SYS = """너는 어닝콜 질의응답 분석가다. 아래 문답(덩어리마다 [번호], Q = 애널리스트 질문, A = 경영진 답)만 근거로 JSON 하나로만 답한다(설명·코드 블록 없이).
{"topics": [{"t": "주제", "n": [덩어리 번호...], "tone": "걱정|확인|칭찬"}], "dodged": [{"n": 번호, "q": "물은 것", "why": "피한 방식"}]}
- topics: 애널리스트 질문이 몰린 주제를 많이 물은 순으로 최대 3개. t는 한국어 12자 안의 명사구(예 "AI 매출 지속성", "총이익률 하락", "중국 수출 규제").
  n은 그 주제를 물은 덩어리 번호 전부(한 덩어리는 한 주제에만). tone은 그 주제 질문들의 결: 걱정(위험·하락·의심), 확인(숫자·시점 확인), 칭찬(축하·낙관).
- dodged: 경영진이 답을 피한 질문만. 숫자·시점을 물었는데 숫자 없이 답함, "다음에 말하겠다·지금은 말하지 않겠다", 다른 주제로 돌림 중 하나일 때만.
  q는 물은 것을 한국어 한 줄(40자 안), why는 피한 방식을 한국어 한 줄(40자 안, 한다체). 분명하지 않으면 넣지 않는다. 없으면 [].
- 문답에 없는 내용을 지어내지 않는다. 회사 홍보 문장을 옮기지 않는다. 투자 의견(사라·팔라)을 쓰지 않는다."""


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(obj, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def bundle(ci, per_turn=1400, total=60000):
    out = []
    for b in ci.get('qa') or []:
        lines = [f"[{b['n']}] ({b.get('asker') or '?'}, {b.get('firm') or '?'})"]
        for t in b.get('turns') or []:
            tag = 'Q' if t.get('kind') == 'q' else 'A'
            txt = (t.get('text') or '').strip()
            lines.append(f"{tag} {t.get('speaker') or ''}: {txt[:per_turn]}{'…' if len(txt) > per_turn else ''}")
        out.append('\n'.join(lines))
    s = '\n\n'.join(out)
    return s[:total]


def check(d, nblocks):
    """모델 답 → 검사 통과본(번호는 1..nblocks, 주제 3·피한 답 3까지, 글 길이). 못 쓰면 None."""
    if not isinstance(d, dict):
        return None
    ok = set(range(1, nblocks + 1))
    used, topics = set(), []
    for x in d.get('topics') or []:
        if not isinstance(x, dict) or not isinstance(x.get('t'), str) or not x['t'].strip():
            continue
        ns = sorted({int(n) for n in x.get('n') or [] if isinstance(n, (int, float)) and int(n) in ok and int(n) not in used})
        if not ns:
            continue
        used.update(ns)
        topics.append({'t': x['t'].strip()[:20], 'n': ns, 'k': len(ns), 'tone': x.get('tone') if x.get('tone') in TONES else '확인'})
    topics.sort(key=lambda x: -x['k'])
    dodged = []
    for x in d.get('dodged') or []:
        if not isinstance(x, dict) or not isinstance(x.get('n'), (int, float)) or int(x['n']) not in ok:
            continue
        q, w = str(x.get('q') or '').strip(), str(x.get('why') or '').strip()
        if q and w:
            dodged.append({'n': int(x['n']), 'q': q[:60], 'why': w[:60]})
    if not topics and not dodged:
        return None
    return {'topics': topics[:3], 'dodged': dodged[:3], 'n_blocks': nblocks}


def todo(L, new_from, backlog, only=None):
    ds = os.path.join(L, 'radar', 'calls_ko', 'deep')
    log = jl(os.path.join(ds, '_log.json'), {}) or {}
    today = D.datetime.now(KST).date().isoformat()
    left = max(0, backlog - (log.get(today) or 0))
    new, old = [], []
    for p in glob.glob(os.path.join(L, 'radar', 'calls_in', '*.json')):
        key = os.path.basename(p)[:-5]
        if only and key not in only:
            continue
        if os.path.exists(os.path.join(ds, key + '.json')) and not only:
            continue
        ci = jl(p, {}) or {}
        if not ci.get('qa'):
            continue
        (new if (ci.get('call_date') or '') >= new_from else old).append(((ci.get('call_date') or ''), key))
    new.sort(reverse=True)
    old.sort(reverse=True)
    return [k for _, k in new] + [k for _, k in old[:left]], len(new), log


def neon_todo(L, days=75):
    """한국어 풀이가 있는 최근 콜 가운데 주제·피한 답이 없는 것(새 콜 먼저). 두 번 못 쓴 콜은 쉰다."""
    cut = (D.datetime.now(KST).date() - D.timedelta(days=days)).isoformat()
    ds = os.path.join(L, 'radar', 'calls_ko', 'deep')
    fail, out = jl(os.path.join(ds, '_fail.json'), {}) or {}, []
    for p in glob.glob(os.path.join(L, 'radar', 'calls_ko', '*-FY*.json')):
        key = os.path.basename(p)[:-5]
        ci = jl(os.path.join(L, 'radar', 'calls_in', key + '.json'), {}) or {}
        if (ci.get('call_date') or '') >= cut and ci.get('qa') and fail.get(key, 0) < 2 and not os.path.exists(os.path.join(ds, key + '.json')):
            out.append((ci['call_date'], key))
    return [k for _, k in sorted(out, reverse=True)]


def run_neon(a):
    """구독 안에서 네온이 읽는다(유료 통로 안 씀, 12/29). 셋씩 함께, 남은 것은 다음 회차."""
    from concurrent.futures import ThreadPoolExecutor
    L = os.path.abspath(a.ledger)
    keys = neon_todo(L)
    print(f'문답 주제·피한 답(네온): 할 일 {len(keys)}콜', ' '.join(keys[:12]))
    if a.check or a.dry or not keys:
        return 1 if a.check and keys else 0
    sys.path.insert(0, HERE)
    import ko_draft as K
    t0, ds = D.datetime.now(), os.path.join(L, 'radar', 'calls_ko', 'deep')
    fail = jl(os.path.join(ds, '_fail.json'), {}) or {}

    def one(key):
        rest = a.budget_s - (D.datetime.now() - t0).total_seconds()
        if rest < 130:
            return key, None, '시간'
        ci = jl(os.path.join(L, 'radar', 'calls_in', key + '.json'), {}) or {}
        nb = len(ci['qa'])
        r = K.run_gemini(SYS, {'콜': key, '덩어리 수': nb, '문답': bundle(ci)}, int(rest))
        if r.get('error') and K.QUOTA.search(r['error']):      # 네온 한도면 아스트라가 나눠 맡는다(12/29 10:23)
            rest = a.budget_s - (D.datetime.now() - t0).total_seconds()
            r = K.run_gpt(SYS, {'콜': key, '덩어리 수': nb, '문답': bundle(ci)}, int(max(60, rest)))
        x = r.get('data')
        if isinstance(x, str):
            try:
                x = json.loads(x[x.index('{'):x.rindex('}') + 1])
            except ValueError:
                x = None
        deep = check(x, nb)
        if deep:
            deep.update(at=D.datetime.now(KST).isoformat(timespec='minutes'), call_date=ci.get('call_date'), model=r.get('model') or 'neon')
        return key, deep, r.get('error') or '형식 검사'

    n = 0
    with ThreadPoolExecutor(3) as ex:
        for key, deep, why in ex.map(one, keys):
            if not deep:
                if why != '시간':
                    print(' ', key, '못 씀:', str(why)[:120])
                    if not K.QUOTA.search(str(why)):
                        fail[key] = fail.get(key, 0) + 1
                continue
            jsave(os.path.join(ds, key + '.json'), deep)
            kp = os.path.join(L, 'radar', 'calls_ko', key + '.json')
            ko = jl(kp)
            if isinstance(ko, dict):
                ko['deep'] = deep
                jsave(kp, ko)
            fail.pop(key, None)
            n += 1
            print(' ', key, '주제', [(x['t'], x['k'], x['tone']) for x in deep['topics']], '· 피한 답', len(deep['dodged']))
    jsave(os.path.join(ds, '_fail.json'), fail)
    print(f'문답 주제·피한 답(네온) {n}/{len(keys)}콜')
    return 0


def run(a):
    if a.engine == 'neon':
        return run_neon(a)
    L = os.path.abspath(a.ledger)
    sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
    import claude_api as CA
    if CA.held('radar/qa-deep:backlog'):   # 예산판 lean — 옛 콜 메우기만 그 달 쉼(새 콜은 그대로)
        a.backlog = 0
    only = set(x.strip() for x in (a.only or '').split(',') if x.strip())
    keys, n_new, log = todo(L, a.new_from, a.backlog, only)
    print(f'할 일 {len(keys)}콜(새 {n_new}):', ' '.join(keys[:30]))
    if a.check:
        return 1 if keys else 0
    if a.dry or not keys:
        return 0
    ds = os.path.join(L, 'radar', 'calls_ko', 'deep')
    today = D.datetime.now(KST).date().isoformat()
    t0, done = D.datetime.now(), 0
    for key in keys:
        if (D.datetime.now() - t0).total_seconds() > a.budget_s:
            print('시간 한도 — 나머지는 다음 회차')
            break
        ci = jl(os.path.join(L, 'radar', 'calls_in', key + '.json'), {}) or {}
        nb = len(ci.get('qa') or [])
        m = CA.Meter('radar', 'qa-deep', target=key)
        txt = CA.call(m, '문답 주제·피한 답', 'judge', [SYS], [(bundle(ci), False), f'콜 {key} · 문답 덩어리 {nb}개(번호 1~{nb}). JSON 하나만.'],
                      max_tokens=3000, bucket='earnings')
        try:
            deep = check(CA.parse_json(txt) if txt else None, nb)
        except ValueError as e:  # 답이 끊겨도 그 콜만 건너뛰고 나머지를 이어 감(12/20 연속 실패 6 고침)
            print(key, '답이 끊김 — 건너뜀:', e)
            continue
        if not deep:
            print(key, '답을 못 씀(형식·번호 검사)')
            continue
        deep.update(at=D.datetime.now(KST).isoformat(timespec='minutes'), call_date=ci.get('call_date'), model='judge')
        jsave(os.path.join(ds, key + '.json'), deep)
        kp = os.path.join(L, 'radar', 'calls_ko', key + '.json')
        ko = jl(kp)
        if isinstance(ko, dict):
            ko['deep'] = deep
            jsave(kp, ko)
        if (ci.get('call_date') or '') < a.new_from:
            log[today] = (log.get(today) or 0) + 1
        done += 1
        print(key, '주제', [(x['t'], x['k'], x['tone']) for x in deep['topics']], '· 피한 답', len(deep['dodged']))
    log = {k: v for k, v in log.items() if k >= (D.date.fromisoformat(today) - D.timedelta(days=14)).isoformat()}
    jsave(os.path.join(ds, '_log.json'), log)
    print(f'문답 주제·피한 답 {done}콜')
    return 0


def load(L, key):
    """v2_build용: 따로 둔 deep 파일 → 없으면 calls_ko의 deep 칸."""
    d = jl(os.path.join(L or '', 'radar', 'calls_ko', 'deep', key + '.json'))
    if not d:
        d = (jl(os.path.join(L or '', 'radar', 'calls_ko', key + '.json'), {}) or {}).get('deep')
    if not d:
        return None
    return {'topics': d.get('topics') or [], 'dodged': d.get('dodged') or [], 'at': d.get('at')}


def selftest():
    ci = {'qa': [{'n': 1, 'asker': 'A', 'firm': 'GS', 'turns': [{'kind': 'q', 'speaker': 'A', 'text': 'Gross margin next quarter?'}, {'kind': 'a', 'speaker': 'CFO', 'text': 'We will share later.'}]},
                 {'n': 2, 'asker': 'B', 'firm': 'MS', 'turns': [{'kind': 'q', 'speaker': 'B', 'text': 'AI demand?'}, {'kind': 'a', 'speaker': 'CEO', 'text': 'Strong.'}]}]}
    assert '[2] (B, MS)' in bundle(ci)
    d = check({'topics': [{'t': 'AI 수요', 'n': [2], 'tone': '확인'}, {'t': '이익률', 'n': [1, 1, 9], 'tone': '걱정'}, {'t': '빈', 'n': [2]}],
               'dodged': [{'n': 1, 'q': '다음 분기 이익률', 'why': '다음에 말하겠다며 숫자를 피함'}, {'n': 7, 'q': 'x', 'why': 'y'}]}, 2)
    assert [x['t'] for x in d['topics']] == ['AI 수요', '이익률'] and d['topics'][1]['n'] == [1] and len(d['dodged']) == 1, d
    assert check({'topics': [], 'dodged': []}, 2) is None and check('x', 2) is None
    print('selftest ok')


def main():
    if sys.argv[1:2] == ['selftest']:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--new-from', default='2026-12-09')
    ap.add_argument('--backlog', type=int, default=15)
    ap.add_argument('--only')
    ap.add_argument('--budget-s', type=int, default=600)
    ap.add_argument('--engine', choices=['api', 'neon'], default='api')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--check', action='store_true')
    return run(ap.parse_args())


if __name__ == '__main__':
    sys.exit(main() or 0)
