#!/usr/bin/env python3
"""석코노미 잠금·공개 (서버 작업 seokonomy-lock 일 06:50 · seokonomy-release 일 06:57 → 일 07:00 공개 — 12/12 석스님 결정으로 토 10:00에서 옮김. 판 키(<토>)는 그 주 토요일 그대로, 일요일 실행은 어제를 키로. 2026-12-08 B 실행기 — 계약 1·11절).

    python3 core/brief/tools/lock.py --pre  --weekly [--date 토] [--src 파일]   검사만(통과 0 · 고칠 것 1) — 편집장 09:40
    python3 core/brief/tools/lock.py --lock --weekly [--date 토]                대기판 → 숫자 끼움 → core/seokonomy/locked/<토>.json
    python3 core/brief/tools/weekly.py release [--date 토] [--force]           잠근 판 → issues/<토>.json + index.json(+ 첫 호면 가판대 카드 index 어댑터로)
    python3 core/brief/tools/weekly.py selftest
    (lock.py --weekly 는 이 파일의 pre·lock을 부른다 — 브리프 잠금 코드는 건드리지 않음)

경로: 대기 core/seokonomy/hold/<토>/seokonomy.json · 검사 core/seokonomy/check/<토>[-HHMM].json · 잠금 core/seokonomy/locked/<토>.json
      공개 core/seokonomy/issues/<토>.json + issues/index.json {issues:[{issue,date,headline,summary,reading,range}]} (가판대 index 어댑터 칸 그대로)
시험 모드(rehearsal/ON, today.py --slot weekly가 rehearsal): 쓰는 곳 core/brief/rehearsal/<토>/ — 공개·issues·outcomes 안 건드림.
늦으면 쓴 데까지: 09:50에 대기판이 있으면 그대로 잠근다(빈 칸은 화면이 숨김). 대기판이 없으면 잠그지 않는다(그 주 휴간 — hq 편지는 서버 알림 몫).
막는 것(HARD): 대기판 없음 · summary 없음·말줄임표 · 금지어(매수·매도 권유·비중·목표가 숫자) · v2 '잠금 기준'(금지 칸 — overlap_check gate)
  · '숫자 연결'(numlink_check 실패, 잠금 때). 손 숫자는 경고(주간지는 사실 칸이 따로 없음).
v2.1(12/13 Astra 반영 — final.md 맨 위 ★ v2.1 절): 탭 다섯(공부는 next.study) · week.rethink · 깊이 hyp(필수)·novelty 다섯 물음
  — 빠지면 '고칠 것'(soft: --pre는 1로 끝나 편집장이 고치고, 잠금은 막지 않음). 문장 겹침·새 사실 몫은 보조 경고.
v3(12/13 협의체 — core/council/2026-12-13-seokonomy-v3/final.md): 원고 v≥3이면 check()가 core/seokonomy/tools/gate_v3.py 하나로 잰다
  (구조·문장 사전·숫자 연결·keep 넷·분량·일간지 겹침·시점·탭 사이). gate_v3 실패는 '잠금 기준: v3 …'로 HARD(잠금을 막음), 경고는 warns.
  v3는 numfill·gate_v2(v2 칸 겹침)를 건너뛴다 — 숫자는 원고 nums에 이미 있다({{키}} 자리표). v1·v2 길은 한 줄도 바뀌지 않았다.
"""
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
KST = dt.timezone(dt.timedelta(hours=9))
PARTS = ('story', 'depth', 'verdict', 'next')
PARTS2 = ('week', 'depth', 'calls', 'port', 'next')   # v2.1(12/13 Astra 반영 — 탭 다섯, 공부는 next.study 상세 읽기. 12/20 2호부터)
VERDICT2 = ('up', 'same', 'watch', 'down', 'hold')     # 포트 판정 낱말: 강해짐·그대로·주의·약해짐·보류(기존 경보 조건 기준)
CARD_STATES = ('early', 'latent')                        # 다음 대장 카드는 초기 주도·잠재 후보만(확립·경계·가격만은 줄)
HARD = ('대기판 없음', 'summary', '금지어', '잠금 기준', '숫자 연결')   # '잠금 기준' = v2 겹침·금지 칸(overlap_check gate) · '숫자 연결' = 12/13 Astra 🔴 numlink_check 실패
BANNED_RE = re.compile(r'(매수|매도)\s?(권유|추천|하라|하세요|할 때|해야)|(사|팔)(라|세요)[.!\s]|비중\s?(확대|축소|을 늘|을 줄|조절)|목표가\s?[\$\d⟦{]|손절|물타기|몰빵')
BLIND_RE = re.compile(r'보유\s?(종목|비중|현황)|우리\s?(보유|포트|계좌)|내\s?(계좌|포트|보유)|계좌')


WEEKLY_WORDS = [   # 12/11 시험판 검수 — 지면에 나오면 안 되는 내부 말(석코노미 전용, 브리프 검사는 그대로)
    (r'조건판', "'조건판' — '미리 정해 둔 판단 조건'처럼 뜻으로"),
    (r'(경보선|반증선)(?![^⟦]{0,12}⟦)', "'경보선·반증선' — 값(토큰)을 붙이거나 '이번 주보다 더 벌어지나'처럼"),
    (r'그림자\s*지표|memory_srv|검증대\s*재료|crosscheck|handoff', '내부 자료 이름 — 무엇을 보았는지로'),
    (r'반대편\s*최강\s*\(', "'반대편 최강 (…):' 머리말 — 바로 반대 논리로"),
    (r'숫자\s*너머를\s*보면|숫자가\s*말해\s*주지\s*않는\s*것도\s*여기에', '지시서 문장을 옮겨 적음 — 내용으로 보여 준다'),
]


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, p)


def arg(A, name, d=None):
    return A[A.index(name) + 1] if name in A and A.index(name) + 1 < len(A) else d


def judge(A, out_root=ROOT):
    """→ (sat, rehearsal, write_root, asof, now)"""
    import today as T
    now = dt.datetime.fromisoformat(arg(A, '--now')).replace(tzinfo=KST) if arg(A, '--now') else dt.datetime.now(KST)
    d = dt.date.fromisoformat(arg(A, '--date')) if arg(A, '--date') else None
    reh = None if d else T.rehearsal(now)
    if reh and reh.get('ed'):
        sat = dt.date.fromisoformat(reh['ed'])
    else:
        # 12/12 석스님 "석코노미는 일요일 오전 7시에" — 판 키는 그 주 토요일 그대로, 일요일에 돌면 어제(토)
        sat = d or (now.date() - dt.timedelta(days=1) if now.date().weekday() == 6
                    else now.date() + dt.timedelta(days=(5 - now.date().weekday()) % 7))
    asof = (reh or {}).get('asof') or T.last_us_before(sat).isoformat()
    wr = f'core/brief/rehearsal/{sat.isoformat()}/' if reh else f'core/seokonomy/hold/{sat.isoformat()}/'
    return sat.isoformat(), bool(reh), wr, asof, now


def _walk(x, path, out):
    if isinstance(x, dict):
        for k, v in x.items():
            _walk(v, f'{path}.{k}' if path else k, out)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            _walk(v, f'{path}[{i}]', out)
    elif isinstance(x, str):
        out.append((path, x))
    return out


def is_v2(doc):
    return isinstance(doc, dict) and str(doc.get('v') or '1') not in ('1', '')


class _SkipV3(Exception):
    """v3 원고는 잠금 때 숫자 연결 검사를 gate_v3에 맡긴다(cmd_lock 안에서만 씀)."""


def is_v3(doc):
    """v3 원고(12/13 협의체 — tabs[{id,name,title,blocks}] + nums + keep). v2·v1은 False."""
    try:
        return isinstance(doc, dict) and int(str(doc.get('v') or '1')) >= 3
    except ValueError:
        return False


def check_v3(doc):
    """v3 원고 → check()와 같은 모양 {'ok','errors','warns','stats'}. 실패는 HARD 머리말 '잠금 기준'을 달아 잠금을 막는다."""
    try:
        sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..', 'seokonomy', 'tools')))
        import gate_v3
        g = gate_v3.check(doc, str(doc.get('date') or '')[:10] or None)
    except Exception as e:  # noqa: BLE001 — 관문이 못 돌면 막는다(경고로 통과 없음)
        return {'ok': False, 'errors': [f'잠금 기준: v3 관문 못 돎 {type(e).__name__}: {e}'[:200]], 'warns': [], 'stats': {}}
    errs = [f"잠금 기준: v3 {x['rule']} {x['where']} — {x['why']}"[:240] for x in g['fails']]
    warns = [f"v3 {x['rule']} {x['where']} — {x['why']}"[:240] for x in g['warns']]
    st = g.get('stats') or {}
    return {'ok': not errs, 'errors': errs, 'warns': warns, 'gate_v3': {'fails': len(g['fails']), 'warns': len(g['warns'])},
            'stats': {'mode': st.get('mode'), 'numbers': st.get('numbers'), 'keep': st.get('keep'),
                      'parts': [t.get('id') for t in doc.get('tabs') or [] if isinstance(t, dict)]}}


def parts_of(doc):
    return PARTS2 if is_v2(doc) else PARTS


def _txt(x):
    return x.strip() if isinstance(x, str) else ''


def _live(doc, k):
    """쉬지 않는 탭 dict(없거나 {'rest': …}면 None)."""
    v = doc.get(k) if isinstance(doc, dict) else None
    return v if isinstance(v, dict) and v and not v.get('rest') else None


def check_v21(doc):
    """v2.1 칸 검사(final.md 맨 위 ★ v2.1 절 · CONTRACT 13-1절) → (고칠 것[], 경고[]).
    고칠 것은 soft — HARD 머리말이 아니라 --pre는 1로 끝나(편집장이 고침) 잠금은 막지 않는다. 깊이 탭 자체가 없으면 기존대로 '빈 칸' 경고만."""
    fix, warn = [], []
    if isinstance(doc.get('study'), dict) and doc['study']:
        fix.append('v2.1 맨 위 study — 공부는 next.study{for,why_this,parts,signals}로 옮긴다(탭 다섯, 다음 대장 카드에서 여는 상세 읽기)')
    if isinstance(doc.get('tabs'), list) and list(doc['tabs']) != list(PARTS2):
        warn.append(f"tabs {doc['tabs']} — v2.1은 {list(PARTS2)}(순서 고정, 쉬는 탭은 빼지 않고 그 키에 rest)")
    W = _live(doc, 'week')
    if W is not None:
        r = W.get('rethink')
        if not (isinstance(r, dict) and _txt(r.get('text'))):
            fix.append("v2.1 week.rethink{text,tab} 빈 칸 — 첫 화면 '이번 주 우리가 다시 생각하게 된 것' 2~3문장(다음 탭을 열고 싶게)")
        elif r.get('tab') and r['tab'] not in PARTS2:
            warn.append(f"week.rethink.tab '{r['tab']}' — {'·'.join(PARTS2)} 가운데 하나")
        if W.get('first'):
            warn.append("week.first — v2.1에서 없어짐('처음 나오는 것' 삭제 → week.rethink). 칸을 뺀다")
    D = _live(doc, 'depth')
    if D is not None:
        hyp = [h for h in (D.get('hyp') or []) if isinstance(h, dict) and _txt(h.get('says')) and _txt(h.get('predicts'))]
        if len(hyp) < 2:
            fix.append(f'v2.1 depth.hyp 경쟁하는 두 해석 {len(hyp)}/2 — 필수(name·says·predicts: 각자 다음 실적에서 예상하는 것)')
        nv = D.get('novelty') if isinstance(D.get('novelty'), dict) else {}
        if not nv:
            fix.append('v2.1 depth.novelty 없음 — 다섯 물음{level,knew,learned,differ,test,port}')
        else:
            empty = [k for k in ('learned', 'differ') if not _txt(nv.get(k))]
            if empty:
                fix.append(f"v2.1 depth.novelty.{'·'.join(empty)} 빈 칸 — 답하지 못하면 메인 기사에서 뺀다(질문을 바꾼다)")
            lv = nv.get('level')
            if not isinstance(lv, int) or isinstance(lv, bool) or lv < 2:
                fix.append(f'v2.1 depth.novelty.level {lv!r} — 깊이는 2단계(새 연결) 이상 필수, 3단계(새 이해) 목표')
            miss = [k for k in ('knew', 'test', 'port') if not _txt(nv.get(k))]
            if miss:
                warn.append(f"depth.novelty.{'·'.join(miss)} 빈 칸(다섯 물음)")
        if not isinstance(D.get('calc'), dict):
            warn.append('depth.calc 없음 — 개념을 보여 주는 가상 계산 표(있으면 note에 \'가상 계산\')')
        elif '가상' not in _txt(D['calc'].get('note')):
            warn.append("depth.calc.note에 '가상 계산' 표시가 없음 — 실제 회사 숫자로 읽히지 않게")
        if not (D.get('chain') or []):
            warn.append('depth.chain 없음 — 비용·이익이 공급망 층마다 어디서 멈추나(층마다 확인된 것 seen / 모르는 것 gap)')
    Q = _live(doc, 'port')
    if Q is not None:
        for nm in ('axes', 'premises'):
            for i, a in enumerate(Q.get(nm) or []):
                if isinstance(a, dict) and a.get('verdict') not in VERDICT2:
                    fix.append(f"v2.1 port.{nm}[{i}].verdict '{a.get('verdict')}' — {'·'.join(VERDICT2)}(강해짐·그대로·주의·약해짐·보류, 기존 경보 조건 기준)")
        if not (isinstance(Q.get('common'), dict) and _txt(Q['common'].get('answer'))):
            warn.append("port.common 없음 — '지금 세 축을 동시에 흔들 수 있는 가장 중요한 전제는?' 답 + 공통 전제 표(점수 합산 금지)")
        if 'review' not in Q:
            warn.append('port.review 없음 — 지난 판단 복기(당시 판단·반대 가설·확인 기준·결과·놓친 것·다음에 반영)')
    N = _live(doc, 'next')
    if N is not None:
        cands = [c for c in (N.get('cands') or []) if isinstance(c, dict)]
        if len(cands) > 3:
            fix.append(f'v2.1 next.cands {len(cands)}장 — 최대 3장(초기 1위 → 잠재 1위 → 남은 잠재·초기 순위 1위)')
        for i, c in enumerate(cands):
            if c.get('state') not in CARD_STATES:
                fix.append(f"v2.1 next.cands[{i}].state '{c.get('state')}' — 카드는 early·latent만(확립·경계·가격만은 estab·warn·price_only 줄)")
            for k in ('leader', 'rival'):
                if not isinstance(c.get(k), dict):
                    warn.append(f'next.cands[{i}].{k} 없음 — 대표 후보 기업 1 + 위협하는 경쟁사 1')
        scan = jload(os.path.join(ROOT, 'core', 'seokonomy', 'next', f"{doc.get('date')}.json")) if doc.get('date') else None
        if isinstance(scan, dict) and isinstance(scan.get('cards'), list):
            want = [str(x.get('sub_ko') or x.get('sub') or '') for x in scan['cards'] if isinstance(x, dict)]
            have = [str(c.get('sector') or '') for c in cands]
            if set(have) != set(want):
                fix.append(f"v2.1 next.cands {have} ≠ next_scan 카드 {want} — 후보를 고르거나 바꾸지 않는다(next/{doc.get('date')}.json cards 그대로)")
            elif have != want:
                warn.append(f'next.cands 순서 {have} ≠ next_scan 카드 순서 {want}')
        S = N.get('study')
        if isinstance(S, dict) and S and not S.get('rest'):
            if S.get('for') and cands and S['for'] not in {c.get('sector') for c in cands}:
                warn.append(f"next.study.for '{S['for']}'가 카드 업종에 없음 — 카드에 '이 산업 깊게 공부하기' 링크가 안 생김")
            n = sum(len(_txt(p.get('text'))) for p in (S.get('parts') or []) if isinstance(p, dict))
            if n > 1500:
                warn.append(f'next.study.parts {n}자 > 1,500자')
        if not cands and not _txt(N.get('none')):
            warn.append("next.cands 없음 — 후보가 없으면 next.none '이번 호 통과 후보 없음'(그런 주도 괜찮다)")
    return fix, warn


def check(doc, mode='pre', asof=None):
    """→ {'ok','errors','warns','stats'} — errors 중 HARD로 시작하는 것만 잠금을 막는다."""
    import numfill
    err, warn = [], []
    if not isinstance(doc, dict):
        return {'ok': False, 'errors': ['대기판 없음'], 'warns': [], 'stats': {}}
    if is_v3(doc):   # 12/13 v3 — gate_v3 한 길(아래 v1·v2 줄은 그대로)
        return check_v3(doc)
    PARTS = parts_of(doc)
    sm = (doc.get('summary') or '').strip()
    if not sm:
        err.append('summary(가판대 한 문장) 빈 칸')
    elif sm.endswith(('…', '...')):
        err.append('summary가 말줄임표로 끝남')
    elif re.search(r'다룹니다|담았다|들어 있', sm):
        warn.append("summary에 '~를 다룹니다'류 — 결론으로 맺거나 질문으로")
    have = [p for p in PARTS if doc.get(p)]
    if not have:
        err.append(f"{'·'.join(PARTS)} 모두 빈 칸")
    for p in PARTS:
        if p not in have:
            warn.append(f'{p} 빈 칸 — 화면이 그 탭을 비움')
    if is_v2(doc):   # v2.1 칸(soft — 편집장 고칠 것)
        f2, w2 = check_v21(doc)
        err += f2
        warn += w2
    body ={k: v for k, v in doc.items() if k in PARTS + ('summary', 'headline')}
    bare = 0
    for path, s in _walk(body, '', []):
        m = BANNED_RE.search(s)
        if m:
            err.append(f'금지어 {path}: "{m.group(0)}"')
        m = BLIND_RE.search(s)
        if m and 'locked' not in path:
            err.append(f'금지어(보유) {path}: "{m.group(0)}"')
        if re.search(r'\.(url|link|id|card|cards|axis|by|date|pid)$', path) or re.search(r'preds\[\d+\]\.check', path) \
                or re.search(r'\.(sig|code)\.|\.(rule|when|ref)$', path) \
                or re.match(r'depth\.calc\.(rows|cols)', path) or re.match(r'next\.(log|card_rule|src)', path):   # v2 코드 칸(next.cands[].sig·port.premises[].code·next.log 등)은 코드가 채움, depth.calc는 '가상 계산' 손 숫자
            continue
        hits = numfill.bare_numbers(s)
        if hits:
            bare += len(hits)
            warn.append(f'토큰 아닌 숫자 {path}: {", ".join(hits[:3])}')
        if mode == 'pre':
            for t in numfill.TOK_RE.findall(s):
                e = numfill.lint_token(t)
                if e:
                    warn.append(f'토큰 {path}: ⟦{t}⟧ — {e}')
        if mode == 'lock' and numfill.MISSING in s:
            warn.append(f'숫자 빠짐 {path}')
    preds = ((doc.get('next') or {}).get('preds') or []) if isinstance(doc.get('next'), dict) else []
    if is_v2(doc) and isinstance(doc.get('preds'), list):   # v2는 맨 위 preds(4절 틀)
        preds = preds + doc['preds']
    try:
        import predict
        for i, p in enumerate(preds):
            if isinstance(p, dict):
                for e in predict.check(p, ed=doc.get('date'), asof=asof):
                    warn.append(f'예측 next.preds[{i}]: {e}')
    except Exception as e:  # noqa: BLE001
        warn.append(f'predict 검사 건너뜀: {type(e).__name__}')
    if (doc.get('verdict') or {}).get('locked') if isinstance(doc.get('verdict'), dict) else False:
        lk = doc['verdict']['locked']
        if not (isinstance(lk, dict) and set(lk) <= {'vault', 'note'}):
            err.append('금지어(보유) verdict.locked — 자리표시 {vault}만(보유 평문은 seoks-ledger)')
    # 12/11 새 눈 검수: 석코노미에도 글 기준 금지어(write_lint) + 주간지 전용 설계 말 — '고칠 것'(HARD 아님, 잠금은 안 막음)
    try:
        import importlib.util as _iu
        _sp = _iu.spec_from_file_location('write_lint', os.path.join(ROOT, "core", "tools", "write_lint.py"))
        _wl = _iu.module_from_spec(_sp); _sp.loader.exec_module(_wl)
        _wr = _wl.lint_doc({k: doc.get(k) for k in ('summary', 'headline') + PARTS if doc.get(k)})
        err += [_wl.line(x) for x in _wr['fix']]
        warn += [_wl.line(x) for x in _wr['warn']]
    except Exception as e:  # noqa: BLE001
        warn.append(f'write_lint 건너뜀: {type(e).__name__}')
    for pth, txt in _walk({k: doc.get(k) for k in ('summary', 'headline') + PARTS}, '', []):
        for rx, why in WEEKLY_WORDS:
            if re.search(rx, txt or ''):
                err.append(f'설계 말 {pth}: {why}')
    if isinstance(doc.get('next'), dict) and doc['next'].get('swap') == '':
        warn.append("next.swap 빈 글자 — 칸을 빼야 화면이 숨김")
    st = {'parts': have, 'bare': bare, 'tokens': sum(len(numfill.TOK_RE.findall(s)) for _, s in _walk(body, '', [])), 'preds': len(preds)}
    return {'ok': not err, 'errors': err, 'warns': warn, 'stats': st}


def gate_v2(doc, sat, write=False):
    """v2 호 잠금 기준 — 그 주 브리프 판(화~토)과 겹침·새 사실·금지 칸. → (오류 줄[], 결과 dict). v1이면 ([], None).
    v2.1(final.md ★ v2.1 절): 막는 것은 금지 칸뿐, 겹침·새 사실·후보 이름 횟수는 '보조' 경고(overlap_check OVERLAP_BLOCK=False).
    write=True면 doc 제자리에 fresh·seen을 쓴다(OVERLAP_BLOCK=True일 때만 걸린 탭 '이번 호 쉼'·후보 빼기)."""
    if not is_v2(doc):
        return [], None
    try:
        import importlib.util as _iu
        sp = _iu.spec_from_file_location('sk_overlap', os.path.join(HERE, '..', '..', 'seokonomy', 'tools', 'overlap_check.py'))
        oc = _iu.module_from_spec(sp); sp.loader.exec_module(oc)
        g = oc.gate(doc, oc.week_editions(sat), write=write)
        if write:
            oc.apply(doc, g)
    except Exception as e:  # noqa: BLE001 — 검사가 못 돌면 막는다(경고로 통과 없음)
        return [f'잠금 기준: 겹침 검사 실패 {type(e).__name__}: {e}'[:200]], None
    errs = [f'잠금 기준: {b}' for b in g['block']]
    soft = [f'탭 빠짐 {k}: {v}' for k, v in g['drop'].items()] + [f"다음 대장 후보 빠짐 {d['sector']}: {d['why']}" for d in g['drop_cands']]
    soft += [w if '보조' in w else f'보조 {w}' for w in g.get('warn') or []]   # v2.1: 겹침·새 사실·후보 이름 횟수는 보조 검사(경고)
    return errs + soft, g


def save_check(res, sat, reh, wr, now, tag):
    out = dict(res, at=now.isoformat(timespec='minutes'), date=sat, mode=tag, rehearsal=reh)
    d = os.path.join(ROOT, wr, 'check') if reh else os.path.join(ROOT, 'core', 'seokonomy', 'check')
    jsave(os.path.join(d, f'{sat}-{now:%H%M}.json'), out)
    jsave(os.path.join(d, f'{sat}.json'), out)


def report(res, head):
    print(f"{head} · {'통과' if res['ok'] else '고칠 것 %d' % len(res['errors'])} · 경고 {len(res['warns'])} · {json.dumps(res.get('stats') or {}, ensure_ascii=False)}")
    for e in res['errors'][:30]:
        print('  ✗', e)
    for w in res['warns'][:20]:
        print('  ·', w)


def load_hold(A, wr):
    src = arg(A, '--src')
    p = (src if os.path.isabs(src) else os.path.join(ROOT, src)) if src else os.path.join(ROOT, wr, 'seokonomy.json')
    return jload(p), os.path.relpath(p, ROOT)


def cmd_pre(A):
    sat, reh, wr, asof, now = judge(A)
    doc, where = load_hold(A, wr)
    res = check(doc, 'pre', asof)
    if is_v2(doc) and not is_v3(doc):   # 토 11:00 1차 푸시·일 06:30 2차 통과본에도 잠금과 똑같은 기준(결정 1) — v3는 check()가 gate_v3로 다 잼
        import copy
        import numfill
        try:
            fdoc, fnums, _ = numfill.fill(copy.deepcopy(doc), asof)
            fdoc['nums'] = {**(doc.get('nums') or {}), **(fnums or {})}
        except Exception:  # noqa: BLE001
            fdoc = copy.deepcopy(doc)
        ge, g = gate_v2(fdoc, sat)
        res['errors'] += [e for e in ge if e.startswith('잠금 기준')]
        res['warns'] = [e for e in ge if not e.startswith('잠금 기준')] + res['warns']
        try:   # v2.1: 잠금(일 06:50)과 같은 숫자 연결 검사를 1차·2차 푸시 전에도(숫자를 끼운 사본으로) — 잠금 쪽 줄은 그대로
            sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..', 'seokonomy', 'tools')))
            import numlink_check as NL
            nf, nw = NL.check(fdoc)
            res['errors'] += [f"숫자 연결 {x.get('tok')} {x.get('path')}: {x.get('why')}"[:240] for x in nf]
            res['warns'] += [f"숫자 연결(경고) {x.get('tok')} {x.get('path')}: {x.get('why')}"[:240] for x in nw]
        except Exception as e:  # noqa: BLE001
            res['warns'].append(f'숫자 연결 검사 못 돎: {type(e).__name__}: {str(e)[:120]}')
        res['ok'] = not res['errors']
        if g:
            res['stats'] = dict(res.get('stats') or {}, overlap=g['overlap']['all'], fresh=g['fresh'])
    res['src'] = where
    save_check(res, sat, reh, wr, now, 'pre')
    report(res, f'석코노미 잠금 전 검사 {sat}{" (시험)" if reh else ""} ({where})')
    return 0 if res['ok'] else 1


def issue_no(sat):
    idx = jload(os.path.join(ROOT, 'core', 'seokonomy', 'issues', 'index.json'), {}) or {}
    for x in idx.get('issues') or []:
        if x.get('date') == sat:
            return x.get('issue')
    return len([x for x in idx.get('issues') or [] if x.get('date', '') < sat]) + 1


def cmd_lock(A):
    import numfill
    sat, reh, wr, asof, now = judge(A)
    locked = os.path.join(ROOT, wr, 'locked.json') if reh else os.path.join(ROOT, 'core', 'seokonomy', 'locked', f'{sat}.json')
    if os.path.exists(locked) and '--force' not in A:
        print(f'이미 잠금({sat}) — 할 일 없음(--force로 다시)')
        return 0
    doc, where = load_hold(A, wr)
    if not isinstance(doc, dict):
        res = {'ok': False, 'errors': ['대기판 없음'], 'warns': [], 'stats': {}, 'src': where}
        save_check(res, sat, reh, wr, now, 'lock')
        print(f'대기판 없음({where}) — 잠그지 않음(그 주 휴간, 생기면 다음 시도에 잠금)')
        return 1
    doc = dict(doc)
    doc.update({'v': int(doc['v']) if is_v3(doc) else 2 if is_v2(doc) else 1, 'date': sat, 'asof': doc.get('asof') or asof, 'state': 'locked', 'revisions': doc.get('revisions') or []})
    doc['issue'] = doc.get('issue') or issue_no(sat)
    if isinstance(doc['issue'], str):
        m = re.search(r'\d+', doc['issue'])
        doc['issue'] = int(m.group(0)) if m else issue_no(sat)
    if is_v3(doc):   # v3 — 숫자는 원고 nums에 이미 있음({{키}}), v2 칸 겹침(gate_v2) 대신 check()의 gate_v3
        filled, nums, errs, ge, g = doc, {}, [], [], None
    else:
        try:
            filled, nums, errs = numfill.fill(doc, doc['asof'])
        except Exception as e:  # noqa: BLE001
            filled, nums, errs = doc, {}, [{'tok': '', 'path': '', 'why': f'numfill 실패: {type(e).__name__}: {e}'[:200]}]
        filled['nums'] = {**(doc.get('nums') or {}), **(nums or {})}
        ge, g = gate_v2(filled, sat, write=True)   # v2: fresh·seen 써 넣고, 걸린 탭·후보는 빼고, 호 전체 기준은 HARD
    res = check(filled, 'lock', doc['asof'])
    res['errors'] = [e for e in ge if e.startswith('잠금 기준')] + res['errors']
    res['warns'] = [e for e in ge if not e.startswith('잠금 기준')] + [f"숫자 빠짐 {x.get('path')}: ⟦{x.get('tok')}⟧ — {x.get('why')}" for x in errs] + res['warns']
    try:   # 12/13 Astra 🔴 숫자 연결 검사 — 지표·대상·기간·단위·값을 완성 문장과 대조(실패=잠금 막음, 경고=기록)
        if is_v3(filled):   # v3는 gate_v3 ③이 같은 검사를 이미 했다(두 번 세지 않음)
            raise _SkipV3
        sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'seokonomy', 'tools')))
        import numlink_check as NL
        nf, nw = NL.check(filled)
        res['errors'] += [f"숫자 연결 {x.get('tok')} {x.get('path')}: {x.get('why')}"[:240] for x in nf]
        res['warns'] += [f"숫자 연결(경고) {x.get('tok')} {x.get('path')}: {x.get('why')}"[:240] for x in nw]
    except _SkipV3:
        pass
    except Exception as e:  # noqa: BLE001
        res['warns'].append(f'숫자 연결 검사 못 돎: {type(e).__name__}: {str(e)[:120]}')
    hard = [e for e in res['errors'] if e.startswith(HARD)]
    res['ok'] = not hard
    filled['checks'] = {'ok': res['ok'], 'hard': hard, 'soft': [e for e in res['errors'] if e not in hard], 'warns': res['warns'][:60],
                        'missing': len(errs), 'at': now.isoformat(timespec='minutes'), 'src': where, **(res.get('stats') or {})}
    if g:
        filled['checks'].update({'overlap': g['overlap'], 'fresh': g['fresh'], 'dropped': list(g['drop']) + [d['sector'] for d in g['drop_cands']]})
    res['src'] = where
    save_check(res, sat, reh, wr, now, 'lock')
    report(res, f'석코노미 잠금 {sat}{" (시험)" if reh else ""}')
    if hard and '--allow' not in A:
        print(f'막음({len(hard)}) — 편집장이 고쳐 대기판을 다시 쓰면 다음 시도에 잠금')
        return 1
    filled['locked_at'] = now.isoformat(timespec='minutes')
    jsave(locked, filled)
    print(f'잠금 · {os.path.relpath(locked, ROOT)} · 숫자 {len(nums)} · 못 채움 {len(errs)}')
    return 0


def headline_of(doc):
    s = doc.get('story') if isinstance(doc.get('story'), dict) else {}
    return (doc.get('headline') or (doc.get('title') if is_v3(doc) else '') or s.get('one') or '').strip()   # v3 표지 제목은 title


def reading_of(doc):
    body = doc.get('tabs') if is_v3(doc) else {k: doc.get(k) for k in parts_of(doc)}
    n = sum(len(s) for _, s in _walk(body, '', []))
    return f'{max(3, round(n / 600))}분'


def switch_card():
    """첫 호 공개 커밋에서 가판대 석코노미 카드를 static → index 어댑터로(S1 6-1 줄 그대로). 바꿨으면 True."""
    p = os.path.join(ROOT, 'projects.json')
    raw = open(p, encoding='utf-8').read()
    pj = json.loads(raw)
    for x in pj.get('projects') or []:
        if x.get('id') == 'seokonomy' and (x.get('source') or {}).get('type') == 'static':
            x['source'] = {'type': 'index', 'index': '/core/seokonomy/issues/index.json', 'list': 'issues', 'label': '제{issue}호',
                           'title': '{headline}', 'summary': '{summary}', 'deck': '{reading}', 'body': '{summary}', 'foot': '{range}'}
            x['read'] = '새 틀 /seokonomy/ — index 어댑터(/core/seokonomy/issues/index.json, list issues — S1 6-1). 첫 호 공개(weekly.py release)에서 static → index로 바꿈. 옛 /news/seokonomy/는 deploy_cf.py MOVED가 /seokonomy/로 넘김'
            ind = 2 if raw.startswith('{\n  "') else 1
            open(p, 'w', encoding='utf-8').write(json.dumps(pj, ensure_ascii=False, indent=ind) + '\n')
            return True
    return False


def register_preds(doc):
    p = os.path.join(ROOT, 'core', 'fusion', 'outcomes.jsonl')
    have = set()
    if os.path.exists(p):
        for line in open(p, encoding='utf-8'):
            try:
                have.add(json.loads(line).get('id'))
            except ValueError:
                pass
    new = []
    pl = ((doc.get('next') or {}).get('preds') or []) if isinstance(doc.get('next'), dict) else []
    if is_v2(doc) and isinstance(doc.get('preds'), list):
        pl = pl + doc['preds']
    for i, x in enumerate(pl, 1):
        if not isinstance(x, dict) or str(x.get('area', '')).startswith('rehearsal:'):
            continue
        x = dict(x)
        x.setdefault('kind', 'predict')
        x.setdefault('id', f'P-seokonomy-{doc["date"]}-{i}')
        x.setdefault('ed', doc['date'])
        x.setdefault('area', 'seokonomy')
        x.setdefault('subject', 'invest')
        if x['id'] not in have:
            new.append(x)
    if new:
        with open(p, 'a', encoding='utf-8') as fh:
            for x in new:
                fh.write(json.dumps(x, ensure_ascii=False) + '\n')
    return len(new)


def cmd_release(A):
    sat, reh, wr, asof, now = judge(A)
    if reh:
        print('시험 모드 — 공개하지 않음(잠근 사본만)')
        return 0
    lk = jload(os.path.join(ROOT, 'core', 'seokonomy', 'locked', f'{sat}.json'))
    if not isinstance(lk, dict):
        print(f'잠근 판 없음({sat}) — 공개 없음')
        return 1
    out = os.path.join(ROOT, 'core', 'seokonomy', 'issues', f'{sat}.json')
    if os.path.exists(out) and '--force' not in A:
        print(f'이미 공개됨({sat}) — 할 일 없음')
        return 0
    if not (lk.get('checks') or {}).get('ok', True) and '--allow' not in A:
        print('잠근 판 checks.ok가 false — 공개하지 않음')
        return 1
    doc = dict(lk, state='published', published_at=now.isoformat(timespec='minutes'))
    try:  # 12/9 수치 자동화 4 — 공개 직전 화면 숫자 ↔ 공동 풀 대조. 어긋나면 멈춤 + hq 편지(급함: 즉시). --allow면 그 칸만 '확인 중'으로 공개
        sys.path.insert(0, os.path.join(ROOT, 'core', 'tools'))
        import numcheck
        lp = os.path.join(ROOT, 'core', 'seokonomy', 'locked', f'{sat}.json')
        nres = numcheck.check_doc(doc, 'seokonomy')
        numcheck.write_day(nres, lp)
        if not nres['ok']:
            held = numcheck.mark(doc, nres) if '--allow' in A else []
            numcheck.letter(nres, os.path.relpath(lp, ROOT), held, stopped=not held)
            if not held:
                print(f"숫자 대조 어긋남 {nres['bad']}칸·사실 칸 손 숫자 {nres['bare_hard']} — 공개하지 않음(hq 편지). 확인 뒤 --allow로 그 칸만 '확인 중' 공개")
                return 2
        print(f"숫자 대조 {nres['total']}칸 · {nres['count']}")
    except Exception as e:  # 대조 도구 고장으로 발행을 막지 않는다
        print(f'숫자 대조 건너뜀: {type(e).__name__}: {str(e)[:160]}')
    doc.setdefault('range', doc.get('range') or '')
    jsave(out, doc)
    ip = os.path.join(ROOT, 'core', 'seokonomy', 'issues', 'index.json')
    idx = jload(ip, {}) or {}
    rows = [x for x in idx.get('issues') or [] if x.get('date') != sat]
    rows.append({'issue': doc.get('issue'), 'date': sat, 'headline': headline_of(doc), 'summary': (doc.get('summary') or '').strip(),
                 'reading': reading_of(doc), 'range': doc.get('range') or '', 'pub': now.date().isoformat(),
                 **({'v': int(doc['v'])} if is_v3(doc) else {})})
    rows.sort(key=lambda x: x.get('date') or '', reverse=True)
    jsave(ip, {'updated': now.isoformat(timespec='minutes'), 'issues': rows})
    np_ = register_preds(doc)
    sw = switch_card()
    print(f'공개 · core/seokonomy/issues/{sat}.json · 제{doc.get("issue")}호 · 예측 등록 {np_}' + (' · 가판대 카드 index 어댑터로' if sw else ''))
    return 0


def main(A=None):
    A = list(sys.argv[1:] if A is None else A)
    if A and A[0] == 'selftest':
        return selftest()
    if A and A[0] == 'release':
        return cmd_release(A[1:])
    if '--pre' in A:
        return cmd_pre(A)
    if '--lock' in A:
        return cmd_lock(A)
    print(__doc__)
    return 2


def selftest():
    import shutil
    import tempfile
    global ROOT
    old = ROOT
    tmp = tempfile.mkdtemp()
    try:
        for f in ('projects.json',):
            shutil.copy(os.path.join(old, f), os.path.join(tmp, f))
        os.makedirs(os.path.join(tmp, 'core', 'fusion'))
        ROOT = tmp
        sat = '2026-12-12'
        hold = {'summary': '금리가 이야기를 이겼고, 다음 주는 물가가 판가름한다.',
                'story': {'one': '돈값이 다시 이야기를 눌렀다', 'threads': [{'title': '금리', 'text': '10년물이 ⟦us10y|d5|bp⟧ 움직였다. 3.5% 빠졌다.'}]},
                'depth': {'street': {'conclusions': ['하나', '둘', '셋']}}, 'verdict': {'axes': [{'axis': 'ai', 'move': 'same'}]},
                'next': {'preds': []}}
        jsave(os.path.join(tmp, 'core', 'seokonomy', 'hold', sat, 'seokonomy.json'), hold)
        A = ['--date', sat, '--now', '2026-12-12T09:40']
        assert cmd_pre(['--pre'] + A) == 0
        ck = jload(os.path.join(tmp, 'core', 'seokonomy', 'check', f'{sat}.json'))
        assert any('토큰 아닌 숫자' in w for w in ck['warns']), ck['warns']
        assert cmd_lock(['--lock'] + A[:2] + ['--now', '2026-12-12T09:50']) == 0
        lk = jload(os.path.join(tmp, 'core', 'seokonomy', 'locked', f'{sat}.json'))
        assert lk['issue'] == 1 and lk['state'] == 'locked' and '⟦' not in json.dumps(lk['story'], ensure_ascii=False)
        assert cmd_release(['--date', sat, '--now', '2026-12-12T09:57']) == 0
        ix = jload(os.path.join(tmp, 'core', 'seokonomy', 'issues', 'index.json'))
        assert ix['issues'][0]['issue'] == 1 and ix['issues'][0]['headline'] == '돈값이 다시 이야기를 눌렀다'
        pj = jload(os.path.join(tmp, 'projects.json'))
        assert [x for x in pj['projects'] if x['id'] == 'seokonomy'][0]['source']['type'] == 'index'
        # 금지어면 막음
        bad = dict(hold, summary='지금은 비중 확대 할 때다.')
        jsave(os.path.join(tmp, 'core', 'seokonomy', 'hold', '2026-12-19', 'seokonomy.json'), bad)
        assert cmd_lock(['--lock', '--date', '2026-12-19', '--now', '2026-12-19T09:50']) == 1
        assert cmd_lock(['--lock', '--date', '2026-12-26', '--now', '2026-12-26T09:50']) == 1   # 대기판 없음
        # v2.1 견본(seokonomy-v2/sample-2026-12-12.json) — pre 통과, 칸이 빠지면 '고칠 것'(soft)이라 pre는 1·잠금은 통과
        smp = os.path.join(old, 'seokonomy-v2', 'sample-2026-12-12.json')
        if os.path.exists(smp):
            assert cmd_pre(['--pre', '--date', '2026-12-12', '--now', '2026-12-12T10:50', '--src', smp]) == 0
            ck = jload(os.path.join(tmp, 'core', 'seokonomy', 'check', '2026-12-12.json'))
            assert ck['ok'] and not any(e.startswith('v2.1') for e in ck['errors']), ck['errors']
            bad2 = jload(smp)
            del bad2['depth']['hyp']
            bad2['depth']['novelty']['differ'] = ''
            bad2['week'].pop('rethink', None)
            jsave(os.path.join(tmp, 'core', 'seokonomy', 'hold', '2027-01-02', 'seokonomy.json'), bad2)
            assert cmd_pre(['--pre', '--date', '2027-01-02', '--now', '2027-01-02T10:50']) == 1
            ck = jload(os.path.join(tmp, 'core', 'seokonomy', 'check', '2027-01-02.json'))
            v21 = [e for e in ck['errors'] if e.startswith('v2.1')]
            assert len(v21) == 3 and not [e for e in ck['errors'] if e.startswith(HARD)], ck['errors']
            assert cmd_lock(['--lock', '--date', '2027-01-02', '--now', '2027-01-03T06:50']) == 0   # soft는 잠금을 막지 않음
            lk = jload(os.path.join(tmp, 'core', 'seokonomy', 'locked', '2027-01-02.json'))
            assert lk['v'] == 2 and lk['checks']['ok'] and len([e for e in lk['checks']['soft'] if e.startswith('v2.1')]) == 3
    finally:
        ROOT = old
    print('weekly selftest 통과 —', tmp)
    return 0


if __name__ == '__main__':
    sys.exit(main())
