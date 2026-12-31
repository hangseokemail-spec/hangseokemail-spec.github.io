#!/usr/bin/env python3
"""새 어닝콜을 늦지 않게 끝까지 — 준비 발언·질의응답 한국어 풀이를 저절로(서버 radar-ko 앞뒤, 코드, AI 0).

석스님 12/12 07:43 "실적 새롭게 발표하면 늦지 않게 바로바로 챙겨 … 어닝콜인데 어찌 질의 응답이 없지? … 얻어낼 수 있는 정보가 100이라면
지금은 10도 못 얻는 느낌" — 12/8 한 번에 만든 54콜 뒤로 새 콜(API 카드 38곳: AVGO·COST·ADI·DELL·CRWD…)은 녹취를 문답으로 나누지도,
한국어 풀이를 만들지도 않아 회사 화면에 '질문 0개'로 떴다(계획표 ko_plan.json을 사람이 채워야 돌던 구조).

  plan     : API 카드가 있는 최신 콜마다(창 밖 콜도 풀이가 아직 없으면 포함 — 12/19) calls_ko/<키>.json이 없으면 → qa_split.py로 calls_in/<키>.json(준비 발언 + 문답 덩어리) → ko_plan.json gemini 줄에 키를 더함
  finalize : 초안(qa·card)이 다 생긴 키 → qa_check.py --keys --write(인용·숫자·덮음 검사 뒤 calls_ko/<키>.json) → 질문 목록(items) 초안을 qa 초안에서 만들어 qa_check --items --write
  --check  : 할 일(plan·초안·finalize)이 없으면 0, 있으면 1(실행기 skip_if)

  python3 core/radar/calls_auto.py --ledger <seoks-ledger> plan|finalize|--check [--days 120]
"""
import argparse, datetime as dt, glob, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PLAN = os.path.join(HERE, 'ko_plan.json')
KST = dt.timezone(dt.timedelta(hours=9))


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def api_latest(L, days):
    cut = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    best = {}
    for p in glob.glob(os.path.join(L, 'radar', 'cards_api', '????-??-??-*.json')):
        c = jl(p) or {}
        tk, cd, fq = c.get('ticker'), c.get('call_date') or '', c.get('fiscal_q') or ''
        if not tk or not fq or not cd or not (c.get('check') or {}).get('ok', True):
            continue
        if cd < cut and glob.glob(os.path.join(L, 'radar', 'calls_ko', f'{tk}-FY*.json')):
            continue  # 창 밖 콜은 풀이가 이미 있을 때만 건너뜀 — 반기 발표 회사(MUFG 5/19 등)가 120일 창에 걸려 영영 풀이가 안 생기던 구멍(12/19)
        if tk not in best or cd > best[tk]['call_date']:
            best[tk] = {'call_date': cd, 'fq': fq, 'key': f'{tk}-{fq}'}
    return best


def drafts(L, key):
    d = os.path.join(L, 'radar', 'calls_ko', 'draft')
    have = {}
    for part in ('qa', 'card'):
        fs = [f for f in glob.glob(os.path.join(d, f'{key}.{part}.gemini.v*.json')) if not f.endswith('.err.json')]
        if fs:
            have[part] = sorted(fs, key=lambda f: int(re.search(r'\.v(\d+)\.json$', f).group(1)))[-1]
    return have


def near(a, b, n=4):
    try:
        return abs((dt.date.fromisoformat(a[:10]) - dt.date.fromisoformat(b[:10])).days) <= n
    except Exception:
        return False


def by_date(L, sub, tk, cd):
    """radar/<sub>/<tk>-FY*.json 가운데 발표일이 cd와 가까운 것의 키(분기 이름은 원자료마다 달라 날짜로 맞춤)."""
    for p in glob.glob(os.path.join(L, 'radar', sub, f'{tk}-FY*.json')):
        c = jl(p, {}) or {}
        if near(c.get('call_date') or '', cd):
            return os.path.basename(p)[:-5]
    return None


def need(L, days):
    """(새로 나눌 것, 초안 기다리는 것, 합칠 것) — 이미 최종본(calls_ko)이 있는 콜은 건너뜀."""
    split, wait, fin = [], [], []
    for tk, x in api_latest(L, days).items():
        if by_date(L, 'calls_ko', tk, x['call_date']):
            continue
        done = [(jl(p, {}) or {}).get('call_date') or '' for p in glob.glob(os.path.join(L, 'radar', 'calls_ko', f'{tk}-FY*.json'))]
        if done and max(done) > x['call_date']:  # 풀이가 이미 더 새 콜에 있음(API 카드가 옛 콜)
            continue
        key = by_date(L, 'calls_in', tk, x['call_date'])
        if not key:
            split.append((tk, x))
            continue
        x['key'] = key
        if len(drafts(L, key)) < 2:
            wait.append(key)
        else:
            fin.append(key)
    return split, wait, fin


def plan(L, days):
    split, wait, fin = need(L, days)
    P = jl(PLAN, {}) or {}
    gem = P.setdefault('gemini', [])
    added = []
    for tk, x in split:
        r = subprocess.run([sys.executable, os.path.join(HERE, 'qa_split.py'), '--ledger', L, tk], capture_output=True, text=True)
        print((r.stdout or r.stderr).strip()[-300:])
        key = by_date(L, 'calls_in', tk, x['call_date'])
        if key:
            wait.append(key)
        else:
            print('  나누기 실패(녹취 없음·날짜 다름):', tk, x['call_date'])
    for key in wait:
        if key not in gem:
            gem.append(key)
            added.append(key)
    if added:
        json.dump(P, open(PLAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'새 콜 나눔 {len(split)} · 계획에 더함 {len(added)} {added[:40]} · 합칠 것 {len(fin)}')


def items_from_qa(qa_draft_path, key, out_dir):
    d = jl(qa_draft_path, {}) or {}
    res = d.get('result')
    if isinstance(res, list):
        res = {'qa': res}
    rows = []
    for b in (res or {}).get('qa') or []:
        if b.get('n') is None or not b.get('q_ko'):
            continue
        w = 3 if (b.get('topic') or '') in ('가이던스', '수요', '공급', '가격', '마진', '설비투자', '경쟁', '고객') else 2
        rows.append({'n': b['n'], 'k': 0, 'topic': b.get('topic'), 'weight': w, 'q_ko': b['q_ko']})
    if rows:
        json.dump({'key': key, 'items': rows}, open(os.path.join(out_dir, key + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return len(rows)


def finalize(L, days):
    _, _, fin = need(L, days)
    if not fin:
        print('합칠 것 없음')
        return
    r = subprocess.run([sys.executable, os.path.join(HERE, 'qa_check.py'), '--ledger', L, '--keys', *fin, '--write', '--redo-plan', PLAN],
                       capture_output=True, text=True)
    print((r.stdout or '')[-1500:], (r.stderr or '')[-800:])
    tmp = tempfile.mkdtemp(prefix='items_')
    n = 0
    for key in fin:
        if os.path.exists(os.path.join(L, 'radar', 'calls_ko', 'items', key + '.json')):
            continue
        dr = drafts(L, key)
        if dr.get('qa'):
            n += items_from_qa(dr['qa'], key, tmp)
    if n:
        r = subprocess.run([sys.executable, os.path.join(HERE, 'qa_check.py'), '--ledger', L, '--items', tmp, '--write'], capture_output=True, text=True)
        print((r.stdout or '')[-800:], (r.stderr or '')[-400:])
    print(f"합침 {len(fin)}곳 · 질문 목록 {n}줄 → {', '.join(fin[:20])}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--days', type=int, default=120)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('step', nargs='?', choices=['plan', 'finalize'])
    a = ap.parse_args()
    L = os.path.realpath(a.ledger)
    if a.check:
        split, wait, fin = need(L, a.days)
        # 녹취가 없는 발표(보도자료만)는 나눌 것이 없으니 할 일로 세지 않는다(30분마다 헛돌던 것, 12/29)
        split = [(t, x) for t, x in split if os.path.exists(os.path.join(L, 'digest', 'calls', f"{x['call_date']}-{t}.json"))]
        deep = subprocess.run([sys.executable, os.path.join(HERE, 'qa_deep.py'), '--ledger', L, '--engine', 'neon', '--check'], capture_output=True).returncode
        todo = subprocess.run([sys.executable, os.path.join(HERE, 'ko_draft.py'), '--ledger', L, '--check'], capture_output=True).returncode
        print(f'나눌 것 {len(split)} · 초안 기다림 {len(wait)} · 합칠 것 {len(fin)} · 초안 할 일 {"있음" if todo else "없음"} · 주제와 피한 답 {"있음" if deep else "없음"}')
        sys.exit(1 if (split or fin or todo or deep) else 0)
    if a.step == 'plan':
        plan(L, a.days)
    elif a.step == 'finalize':
        finalize(L, a.days)


if __name__ == '__main__':
    main()
