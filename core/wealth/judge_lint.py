#!/usr/bin/env python3
"""판단 한 장 검사·고침 (석스님 12/12 05:51 "뭘 하나 바꾸면 그에 연동된거 한꺼번에 바꿔" — 판단을 쓰는 모든 쪽이 같은 규칙).

  python3 core/wealth/judge_lint.py check <판단.json> [--scope a1|all] [--prev <앞 판.json>] [--fix]

쓰는 쪽(물어보기 API ask_api.py · 보유 바뀜 자동 판단 · B·API 판단 세션 — JUDGE.md 3절)은 판단 파일을 쓰기 전에 이걸 거친다.
 고치는 것(--fix, 그리고 거울·물어보기가 읽을 때 normalize):
  - do_now는 늘 글 목록. 글 하나면 [글], 글자 하나씩 쪼개진 목록(12/12 05:50 a1 판)은 다시 붙임
  - 추천 넷(picks·model_ports)은 모아보기(all) 판단에만 — 계좌 판단에서는 뺌
 - 트리거(triggers[])의 release가 글이면 release_note로 옮김(12/14 금융고리 2차 — 글 release에서 트리거 감시가 죽었음)
 막는 것(고쳐 써야 함 — 종료 코드 1):
  - 트리거 cond가 글이거나 type이 없음(코드가 잴 수 없어 영영 안 울림 — trigger_watch.py 머리의 모양으로)
  - 옛 이름(아래 OLD_NAMES — JUDGE.md '옛 이름 금지 목록')이 글에 있음(기록 칸 port_changes·port_checks·history는 안 봄)
  - 앞 판의 headline·do_now·stocks.me를 그대로 베낌(그 순간 상태로 새로 써야 함)
  - (12/18 석스님 "사자, 팔자가 한꺼번에 오면 이상한거 아냐??" — 협의체 결정) 장부 전체와 맞춰 본 축 규칙(trigger_axis.lint):
    같은 축 반대 방향 구간 겹침(L2) · 느린 계좌 중간·바닥 가격 매도(L4·L5) · 느린 계좌 사자는 새 납입(L6·L7) · 가족 띠(L8)
    · 같은 조건 여러 장(L9 — 묶음 한 장) · 합침 꼬임(L10) · '옮기자' 모양(L12) · 빈 상태·계좌(L13) · 어려운 말(L16).
    막음이 있으면 장부에 쓰지 않고 협의체 안건으로 돌린다. --fix는 대상으로 알 수 있는 axis·axis_dir를 채운다.
출력에 종목·숫자를 찍지 않는다.
"""
import argparse, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trigger_axis as AX  # noqa: E402  12/18 한 축 한 방향(협의체 K1~K11·린트 L1~L18)

OLD_NAMES = ('바벨', '편집장 포트', '공격 강화', '방어 보강', 'MDD 낮추기', '깨짐')
SKIP_KEYS = ('port_changes', 'port_checks', 'history', 'changed', 'changed_auto', 'prev', 'id', 'file')
ALL_ONLY = ('picks', 'model_ports')


def _do_now(v):
    if v is None:
        return []
    if isinstance(v, str):
        return [v] if v.strip() else []
    if isinstance(v, dict):
        return [v]
    if isinstance(v, list):
        strs = [x for x in v if isinstance(x, str)]
        if len(v) > 2 and len(strs) == len(v) and sum(1 for x in strs if len(x) <= 1) >= len(v) * 0.8:
            s = ''.join(strs).strip()        # 글자 하나씩 쪼개진 판
            return [s] if s else []
        return [x for x in v if (x.strip() if isinstance(x, str) else x)]
    return [str(v)]


def normalize(j, scope=None):
    """제자리 고침 → 고친 것 목록."""
    fixed = []
    if not isinstance(j, dict):
        return fixed
    if 'do_now' in j:
        n = _do_now(j['do_now'])
        if n != j['do_now']:
            j['do_now'] = n
            fixed.append('do_now 글 목록으로')
    for x in trig_list(j):
        fixed += fix_trigger(x)
    if scope and scope != 'all':
        for k in ALL_ONLY:
            if k in j:
                j.pop(k)
                fixed.append(f'계좌 판단에서 {k} 뺌')
    return fixed


COND_TYPES = ('price_above', 'price_below', 'price_range', 'ma_gap', 'from_high', 'indicator', 'eps_cut', 'manual', 'all')


def trig_list(j):
    t = j.get('triggers') if isinstance(j, dict) else j
    if isinstance(t, dict):
        t = t.get('triggers')
    return [x for x in t if isinstance(x, dict)] if isinstance(t, list) else []


def fix_trigger(x):
    """트리거 하나 제자리 고침 → 고친 것 목록. release 글 → release_note(사람이 읽음)."""
    out = []
    r = x.get('release')
    if r is not None and not isinstance(r, dict):
        if str(r).strip():   # 있던 메모는 이어 붙임(페이블 2차 9)
            x['release_note'] = (str(x['release_note']) + ' / ' if x.get('release_note') else '') + str(r)
        x.pop('release')
        out.append('트리거 release 글 → release_note')
    return out


IND_T = ('vix', 'a50', 'fg', 'top_score', 'margin_dd')   # trigger_watch.IND와 같게


def _num(v):
    try:
        return float(v) == float(v)
    except (TypeError, ValueError):
        return False


def cond_ok(c, target):
    """trigger_watch.check가 실제로 잴 수 있는 모양인가(아스트라 2차 2 — type만이 아니라 필요한 숫자·대상까지)."""
    if not isinstance(c, dict):
        return False
    ty = c.get('type')
    if ty == 'all':   # 여러 지표 AND(12/14 A인계 ②) — 하위 조건이 모두 잴 수 있어야
        subs = c.get('conds')
        return isinstance(subs, list) and len(subs) >= 1 and all(isinstance(x, dict) and cond_ok(x, x.get('series') or target) for x in subs)
    if ty == 'indicator' and c.get('series'):
        target = c['series']
    if target in IND_T:
        return _num(c.get('value')) and c.get('op', '>=') in ('>=', '<=', '>', '<') if ty in (None, 'indicator') else ty == 'manual'
    if ty == 'manual':
        return True
    if ty in ('price_above', 'price_below', 'from_high', 'eps_cut'):
        return _num(c.get('value'))
    if ty == 'price_range':
        return _num(c.get('lo')) and _num(c.get('hi')) and float(c['lo']) <= float(c['hi'])
    if ty == 'ma_gap':
        return _num(c.get('value')) and str(c.get('ma', 200)) in ('50', '200') and c.get('op', '>=') in ('>=', '<=', '>', '<')
    return False   # indicator인데 대상이 지표가 아님·모르는 type


def bad_conds(j):
    """잴 수 없는 cond·release(글은 fix_trigger가 release_note로 옮긴 뒤) — id만."""
    out = []
    for x in trig_list(j):
        say = x.get('say')
        if say is not None and not (isinstance(say, dict) and all(isinstance(v, str) for v in say.values())):   # 글이 아닌 모양이면 단계 말을 만들다 멈춤
            out.append(str(x.get('id') or '?') + '(say)')
            continue
        if (x.get('state') or '대기') != '대기':
            continue
        tg = x.get('target')
        if not cond_ok(x.get('cond'), tg):
            out.append(str(x.get('id') or '?'))
        elif isinstance(x.get('release'), dict) and not cond_ok(x['release'], tg):
            out.append(str(x.get('id') or '?') + '(release)')
    return out


def _walk(v, key=''):
    if key in SKIP_KEYS:
        return
    if isinstance(v, str):
        yield key, v
    elif isinstance(v, dict):
        for k, x in v.items():
            yield from _walk(x, k)
    elif isinstance(v, list):
        for x in v:
            yield from _walk(x, key)


def old_names(j):
    hit = set()
    for _, s in _walk(j):
        for w in OLD_NAMES:
            if w in s:
                hit.add(w)
    return sorted(hit)


def _me(j):
    return [(s.get('ticker') or s.get('key'), json.dumps(s.get('mine') if 'mine' in s else s.get('me'), ensure_ascii=False, sort_keys=True))
            for s in (j.get('stocks') or []) if isinstance(s, dict) and ('mine' in s or 'me' in s)]


def copied(j, prev):
    if not isinstance(prev, dict) or not prev:
        return []
    out = []
    if j.get('headline') and j.get('headline') == prev.get('headline'):
        out.append('headline')
    if _do_now(j.get('do_now')) and _do_now(j.get('do_now')) == _do_now(prev.get('do_now')):
        out.append('do_now')
    a, b = _me(j), _me(prev)
    if a and a == b and len(a) >= 2:
        out.append('stocks.me')
    return out


def axis_check(new, ledger=None, fix=False, hub=None):
    """새 트리거(new)를 장부 전체와 합쳐 축 린트 — 새 id가 낀 막음만. → (고친 것, 막음, 경고 수)."""
    fixed = [f'{x.get("id")} {k}' for x in new for k in (AX.fix_axis(x) if fix else [])]
    allx = list(new)
    ref, fw, bad = {}, None, []
    if ledger:
        old = []
        try:
            with open(os.path.join(ledger, 'wealth', 'triggers.json'), encoding='utf-8') as f:
                old = trig_list(json.load(f))
        except FileNotFoundError:   # 새 장부(아직 트리거 없음)만 빈 것으로 — wealth 폴더조차 없으면 경로를 잘못 준 것
            if not os.path.isdir(os.path.join(ledger, 'wealth')):
                bad.append('장부 경로가 아님(--ledger) — 충돌을 못 봄')
        except (OSError, ValueError):
            bad.append('장부 트리거 파일을 못 읽음 — 충돌을 못 봄')
        mine = {x.get('id') for x in new}
        allx = [x for x in old if x.get('id') not in mine] + list(new)
        ref, fw = AX.ref_from_ma(ledger), AX.family_weights(ledger, hub=hub)   # hub: 축 상한 장부값 없으면 hq 편지
    b, w = AX.lint(allx, ref, fw, only={x.get('id') for x in new} if ledger else None)
    return fixed, bad + b, len(w)


def B_DAY():
    import wbase as B
    return B.now().date().isoformat()


def verify_check(trs):
    """12/22 — 함께 약속한 조건(verify)이 코드가 확인할 모양으로 다 적혔나. → (막음, 옛 트리거 경고)."""
    import cond_check as CC
    block, warn = [], []
    for x in trs:
        c = x.get('cond') if isinstance(x, dict) else None
        if not isinstance(c, dict) or str(x.get('state') or '대기') not in ('대기', '발동', '확인 필요', '대세 대기'):
            continue
        if c.get('type') in ('manual', 'event', None) and not x.get('verify'):
            continue   # 사람이 읽는 조건 — 알림으로 나가지 않음
        for b in CC.lint(x):
            (block if (CC.made_of(x) or '9') >= '2026-12-22' else warn).append(f"{x.get('id') or x.get('target')}: {b}")
    return block, warn


SPLIT_FROM = '2026-12-23T10:00'   # 이때부터 쓴 계좌 판단은 split 칸이 꼭 있어야 함
SPLIT_KEYS = ('who', 'on', 'ours', 'say', 'why', 'not_taken')


def split_shape(rows):
    """의견이 갈린 곳(split[]) 한 줄마다 반대한 위원·무엇·우리 결정·의견·근거·채택하지 않은 이유가 있나(12/23 석스님 — JUDGE 5-1절)."""
    if not isinstance(rows, list):
        return ['split이 목록이 아님']
    bad = []
    for i, x in enumerate(rows, 1):
        gone = [k for k in SPLIT_KEYS if not (isinstance(x, dict) and isinstance(x.get(k), str) and x[k].strip())]
        if gone:
            bad.append(f'split {i}번째에 {"·".join(gone)} 빠짐')
        elif min(len(x['why'].strip()), len(x['not_taken'].strip())) < 15:
            bad.append(f'split {i}번째의 근거나 채택하지 않은 이유가 너무 짧음')
    return bad


def _not_hold(s):
    return bool(re.match(r'(안 갖|보유 안|비보유)', str(s or '').strip()))


def split_check(j):
    """갈린 의견이 split에 다 적혔나 → 막는 것. 종목 표결에서 결론과 다른 표, 아스트라의 비보유 50% 이상, 의장의 not_taken을 본다."""
    if not j.get('council') or str(j.get('at') or '') < SPLIT_FROM:
        return split_shape(j['split']) if 'split' in j else []
    if 'split' not in j:
        return ['split 칸이 없음 — 갈린 의견을 적거나 없으면 빈 목록 []']
    bad = split_shape(j['split'])
    if bad:
        return bad
    on = [(x['on'], x['who']) for x in j['split']]
    has = lambda t, who='': any(re.search(rf'(?<![A-Z0-9]){re.escape(t)}(?![A-Z0-9])', o) and who in w for o, w in on)   # noqa: E731
    seats = [m for m in j['council'] if isinstance(m, dict)]
    astra = [m for m in seats if re.search(r'아스트라|astra', f"{m.get('seat')} {m.get('model')} {m.get('lens')}", re.I)]
    for m in astra:
        if not isinstance(m.get('p_not_hold'), dict):
            bad.append('아스트라 칸에 p_not_hold{종목: 확률}가 없음')
    held = {}
    for s in j.get('stocks') or []:
        v, t = (s.get('hold_vote') or {}), str(s.get('ticker') or s.get('key') or '')
        if not isinstance(v, dict) or not t:
            continue
        held[t] = _not_hold(v.get('result'))
        if any(c.get('vote') and _not_hold(c['vote']) != held[t] for c in v.get('council') or [] if isinstance(c, dict)) and not has(t):
            bad.append(f'{t}: 표결이 갈렸는데 split에 없음')
    for m in astra:
        for t, p in (m['p_not_hold'] if isinstance(m.get('p_not_hold'), dict) else {}).items():
            if isinstance(p, (int, float)) and p >= 50 and not held.get(t) and not has(t, '아스트라'):
                bad.append(f'{t}: 아스트라가 반대했는데 split에 없음')
    if not on and any(str(m.get('not_taken') or '').strip() for m in seats):
        bad.append('채택하지 않은 의견(not_taken)이 있는데 split이 비었음')
    return bad


def check(j, scope=None, prev=None, ledger=None, hub=None):
    """→ (고친 것, 막는 것)."""
    fixed = normalize(j, scope)
    block = [f'옛 이름: {w}' for w in old_names(j)]
    block += [f'앞 판 베낌: {k}' for k in copied(j, prev)]
    block += [f'트리거 조건을 잴 수 없음: {i}' for i in bad_conds(j)]
    if scope != 'all':
        block += split_check(j)
    if trig_list(j):
        f2, b2, _ = axis_check(trig_list(j), ledger, fix=True, hub=hub)
        fixed += f2
        block += b2 + verify_check([{'made': B_DAY(), **x} for x in trig_list(j) if isinstance(x, dict)])[0]
    return fixed, block


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['check', 'triggers'])
    ap.add_argument('file')
    ap.add_argument('--scope', default=None, help='계좌 id 또는 all (없으면 파일이 든 폴더 이름)')
    ap.add_argument('--prev', default=None)
    ap.add_argument('--ledger', default=None, help='장부 뿌리 — 판단의 새 트리거를 장부 전체와 맞춰 봄(축 린트)')
    ap.add_argument('--fix', action='store_true')
    a = ap.parse_args()
    with open(a.file, encoding='utf-8') as f:
        j = json.load(f)
    if a.cmd == 'triggers':   # 장부 wealth/triggers.json 통째로 — 판단 세션이 트리거를 쓴 뒤
        fixed = [y for x in trig_list(j) for y in fix_trigger(x)]
        fixed += [f'{x.get("id")} {k}' for x in trig_list(j) for k in (AX.fix_axis(x) if a.fix else [])]
        block = [f'트리거 조건을 잴 수 없음: {i}' for i in bad_conds(j)]
        L = a.ledger or os.path.dirname(os.path.dirname(os.path.abspath(a.file)))
        b2, w2 = AX.lint(trig_list(j), AX.ref_from_ma(L), AX.family_weights(L, hub=AX.HUB))
        b3, w3 = verify_check(trig_list(j))
        block += b2 + b3
        if w3:
            print(f'조건 확인(verify) 경고 {len(w3)}: ' + ' / '.join(w3))
        if w2:
            n3 = sum(1 for x in w2 if x.startswith('L3'))
            rest = ', '.join(x for x in w2 if not x.startswith('L3')) or '-'
            print(f"경고 {len(w2)}: {rest}" + (f' · 빠른·느린 계좌 사이 반대 방향(L3) {n3}' if n3 else ''))
        if a.fix and fixed:
            with open(a.file, 'w', encoding='utf-8') as f:
                json.dump(j, f, ensure_ascii=False, indent=1)
        print(f"트리거 고침 {len(fixed)}{' (씀)' if a.fix and fixed else ''} · 막음 {len(block)}: {', '.join(block) or '-'}")
        sys.exit(1 if block else 0)
    scope = a.scope or os.path.basename(os.path.dirname(os.path.abspath(a.file)))
    prev = None
    if a.prev:
        with open(a.prev, encoding='utf-8') as f:
            prev = json.load(f)
    fixed, block = check(j, scope, prev, a.ledger, hub=AX.HUB)
    if a.fix and fixed:
        with open(a.file, 'w', encoding='utf-8') as f:
            json.dump(j, f, ensure_ascii=False, indent=1)
    print(f"고침 {len(fixed)}{' (씀)' if a.fix and fixed else ''}: {', '.join(fixed) or '-'} · 막음 {len(block)}: {', '.join(block) or '-'}")
    if not block:
        print('다음 차례(JUDGE.md 20절): 이 파일을 저장한 뒤 python3 core/share/board.py read wealth --of <이 파일> --on <티커들> --ledger <장부>. 빠뜨리면 정보 점검에 걸린다')
    sys.exit(1 if block else 0)


if __name__ == '__main__':
    main()
