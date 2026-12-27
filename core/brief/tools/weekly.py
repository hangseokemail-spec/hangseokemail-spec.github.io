#!/usr/bin/env python3
"""석코노미 잠금·공개 (서버 작업 seokonomy-lock 일 06:50 · seokonomy-release 일 06:57 → 일 07:00 공개. 판 키(<토>)는 그 주 토요일, 일요일 실행은 어제를 키로).
규칙 원본 core/seokonomy/SPEC.md — 이 파일은 v3 원고만 받는다.

    python3 core/brief/tools/lock.py --pre  --weekly [--date 토] [--src 파일]   검사만(통과 0 · 고칠 것 1)
    python3 core/brief/tools/lock.py --lock --weekly [--date 토]                대기판 → core/seokonomy/locked/<토>.json
    python3 core/brief/tools/weekly.py release [--date 토] [--force]           잠근 판 → issues/<토>.json + index.json(+ 첫 호면 가판대 카드 index 어댑터로)
    python3 core/brief/tools/weekly.py selftest
    (lock.py --weekly 는 이 파일의 pre·lock을 부른다 — 브리프 잠금 코드는 건드리지 않음)

경로: 대기 core/seokonomy/hold/<토>/seokonomy.json · 검사 core/seokonomy/check/<토>[-HHMM].json · 잠금 core/seokonomy/locked/<토>.json
      공개 core/seokonomy/issues/<토>.json + issues/index.json {issues:[{issue,date,headline,summary,reading,range,pub,v}]}
시험 모드(rehearsal/ON, today.py --slot weekly가 rehearsal): 쓰는 곳 core/brief/rehearsal/<토>/ — 공개·issues 안 건드림.
막는 것(HARD): 대기판 없음 · v3이 아닌 원고('잠금 기준: v3 원고가 아님') · core/seokonomy/tools/gate_v3.py 실패('잠금 기준: v3 …' —
  구조·문장 사전·숫자 연결·keep 넷·분량·일간지 겹침·시점·탭 사이). 경고는 warns. 숫자는 원고 nums에 이미 있다({{키}} 자리표).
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
HARD = ('대기판 없음', '잠금 기준')   # '잠금 기준' = v3이 아닌 원고 · gate_v3 실패
ON_TIME = dt.time(6, 57)   # 일요일 이 시각 전에는 허락이 있어도 안 냄(07:00 발행)
BANNED_RE = re.compile(r'(매수|매도)\s?(권유|추천|하라|하세요|할 때|해야)|(사|팔)(라|세요)[.!\s]|비중\s?(확대|축소|을 늘|을 줄|조절)|목표가\s?[\$\d⟦{]|손절|물타기|몰빵')
BLIND_RE = re.compile(r'보유\s?(종목|비중|현황)|우리\s?(보유|포트|계좌)|내\s?(계좌|포트|보유)|계좌')   # gate_v3 ②가 이 둘을 그대로 씀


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


def is_v3(doc):
    """v3 원고(tabs[{id,name,title,blocks}] + nums + keep). 그 밖은 False — 잠그지 않는다."""
    try:
        return isinstance(doc, dict) and int(str(doc.get('v') or '1')) >= 3
    except ValueError:
        return False


def voice_lines(doc):
    """말투 막음(core/polish/voice.py) — 12/27 석스님 "글에서 말투의 어색함이 너무 많아서 못 읽겠어 … 매번 똑같게 하지 말고"."""
    try:
        sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..', 'polish')))
        import voice
        return voice.lines(doc), None
    except Exception as e:  # noqa: BLE001
        return [], f'말투 검사 못 돎 {type(e).__name__}: {e}'[:200]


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


def check(doc, mode='pre', asof=None):
    """→ {'ok','errors','warns','stats'} — errors 중 HARD로 시작하는 것만 잠금을 막는다. v3 원고만 받는다(SPEC.md)."""
    if not isinstance(doc, dict):
        return {'ok': False, 'errors': ['대기판 없음'], 'warns': [], 'stats': {}}
    if not is_v3(doc):
        return {'ok': False, 'errors': [f"잠금 기준: v3 원고가 아님(v={doc.get('v')!r}) — 석코노미는 v3 원고만 잠근다(core/seokonomy/SPEC.md 2절)"],
                'warns': [], 'stats': {}}
    res = check_v3(doc)
    vs, why = voice_lines(doc)
    res['stats']['voice'] = len(vs)
    if why:
        res['warns'].append(why)
    # 토요일 제작 끝 검사(--pre)는 막는다. 일요일 06:50 잠금은 손볼 사람이 없는 시각이라 마감이 먼저 — 남은 것은 적어 두고 polish_round.py late가 고친 판으로 올린다
    (res['errors'] if mode == 'pre' and str(doc.get('date') or '9')[:10] >= '2026-12-27' else res['warns']).extend(vs)
    try:   # 윤문팀 필수 확인표(12/27 석스님 "윤문팀은 필수적으로 확인하게 하고")
        import must
        ms = must.errors('week', str(doc.get('date') or '')[:10] or '0')
        res['stats']['must'] = len(ms)
        (res['errors'] if mode == 'pre' else res['warns']).extend(ms)
    except Exception as e:  # noqa: BLE001
        res['warns'].append(f'윤문 확인표 검사 못 돎 {type(e).__name__}: {e}'[:200])
    res['ok'] = not res['errors']
    return res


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
    res['src'] = where
    save_check(res, sat, reh, wr, now, 'pre')
    report(res, f'석코노미 잠금 전 검사 {sat}{" (시험)" if reh else ""} ({where})')
    return 0 if res['ok'] else 1


def issue_no(sat):
    idx = jload(os.path.join(ROOT, 'core', 'seokonomy', 'issues', 'index.json'), {}) or {}
    for x in idx.get('issues') or []:
        if x.get('date') == sat:
            return x.get('issue')
    import glob   # 전략실이 내린 호도 번호는 차지함
    low = glob.glob(os.path.join(ROOT, 'core', 'seokonomy', 'down', '20*.json'))
    return len([x for x in idx.get('issues') or [] if x.get('date', '') < sat]) + len([p for p in low if os.path.basename(p)[:10] < sat]) + 1


def file_sha(rel):
    import hashlib
    try:
        return hashlib.sha256(open(os.path.join(ROOT, rel), 'rb').read()).hexdigest()
    except OSError:
        return None


def fill_toks(doc, asof):
    """12/20 07:51 석스님 "이미 있는거에서 가져와야지" — nums 칸에 tok(⟦⟧ 안 글: 풀 계열·card:·radar:·fact:)이 있으면 잠금 때 numfill이 값을 채운다.
    사람이 적은 v·d는 tok 값으로 덮고(라벨은 둠), 못 채우면 tok_err를 달아 관문(gate_v3 ③숫자)이 막는다. → (채움 수, 못 채움 수)"""
    nums = doc.get('nums') if isinstance(doc.get('nums'), dict) else {}
    if not any(isinstance(x, dict) and x.get('tok') for x in nums.values()):
        return 0, 0
    sys.path.insert(0, HERE)
    import numfill as NF
    ok = bad = 0
    live = NF.pool_here()
    for k, x in nums.items():
        if not (isinstance(x, dict) and x.get('tok')):
            continue
        tok = str(x['tok']).strip('⟦⟧').strip()
        if not live and not tok.startswith(('radar:', 'fact:')):
            continue   # 풀 계열은 풀이 있는 서버에서만 다시 잼(클라우드 시험·리허설은 적힌 값 그대로)
        n, err = NF.resolve(tok, asof)
        if err:
            x['tok_err'] = err
            bad += 1
            continue
        x.pop('tok_err', None)
        x.update({kk: n.get(kk) for kk in ('v', 'unit', 'asof', 'src', 'd') if n.get(kk) is not None})
        ok += 1
    return ok, bad


def cmd_lock(A):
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
    if not is_v3(doc):
        res = dict(check(doc, 'lock'), src=where)
        save_check(res, sat, reh, wr, now, 'lock')
        report(res, f'석코노미 잠금 {sat}{" (시험)" if reh else ""}')
        print('막음 — v3이 아닌 원고는 잠그지 않는다')
        return 1
    doc = dict(doc)
    doc.update({'v': int(doc['v']), 'date': sat, 'asof': doc.get('asof') or asof, 'state': 'locked', 'revisions': doc.get('revisions') or []})
    doc['issue'] = doc.get('issue') or issue_no(sat)
    if isinstance(doc['issue'], str):
        m = re.search(r'\d+', doc['issue'])
        doc['issue'] = int(m.group(0)) if m else issue_no(sat)
    try:
        nt = fill_toks(doc, doc['asof'])
        if nt != (0, 0):
            print(f'숫자 토큰 채움 {nt[0]} · 못 채움 {nt[1]}')
    except Exception as e:  # noqa: BLE001 — 못 채우면 tok_err 없이 넘어가니 관문이 손 숫자로 셈
        print(f'숫자 토큰 채우기 못 돎 {type(e).__name__}: {e}'[:200])
    res = check(doc, 'lock', doc['asof'])
    hard = [e for e in res['errors'] if e.startswith(HARD)]
    res['ok'] = not hard
    doc['checks'] = {'ok': res['ok'], 'hard': hard, 'soft': [e for e in res['errors'] if e not in hard], 'warns': res['warns'][:60],
                     'at': now.isoformat(timespec='minutes'), 'src': where, 'hold_sha': file_sha(where), **(res.get('stats') or {})}
    res['src'] = where
    save_check(res, sat, reh, wr, now, 'lock')
    report(res, f'석코노미 잠금 {sat}{" (시험)" if reh else ""}')
    if hard and '--allow' not in A:
        print(f'막음({len(hard)}) — 고쳐 대기판을 다시 쓰면 다음 시도에 잠금')
        return 1
    doc['locked_at'] = now.isoformat(timespec='minutes')
    jsave(locked, doc)
    print(f'잠금 · {os.path.relpath(locked, ROOT)} · 숫자 {len(doc.get("nums") or {})}')
    return 0


def headline_of(doc):
    return (doc.get('title') or doc.get('headline') or '').strip()   # v3 표지 제목은 title


def reading_of(doc):
    n = sum(len(s) for _, s in _walk(doc.get('tabs'), '', []))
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


def put_index(sat, doc, now):
    """issues/index.json에 이 호를 넣거나(doc) 뺀다(None)."""
    ip = os.path.join(ROOT, 'core', 'seokonomy', 'issues', 'index.json')
    rows = [x for x in (jload(ip, {}) or {}).get('issues') or [] if x.get('date') != sat]
    if doc:
        rows.append({'issue': doc.get('issue'), 'date': sat, 'headline': headline_of(doc), 'summary': (doc.get('summary') or '').strip(),
                     'reading': reading_of(doc), 'range': doc.get('range') or '', 'pub': str(doc.get('published_at') or now.isoformat())[:10], 'v': int(doc['v'])})
    rows.sort(key=lambda x: x.get('date') or '', reverse=True)
    jsave(ip, {'updated': now.isoformat(timespec='minutes'), 'issues': rows})


def n3_tool():
    sys.path.insert(0, os.path.join(os.path.abspath(os.path.join(HERE, '..', '..', '..')), 'core', 'seokonomy', 'tools'))
    import n3
    return n3


def cmd_move(A, up):
    """unpublish / republish — 전략실 내리기(core/publish/down/seokonomy-<토>.json)대로 목록에서 빼고 호 파일을 core/seokonomy/down/으로(되올리기는 거꾸로).
    core/tools/publish.py down이 부른다. 표시가 없으면(되올리기는 있으면) 아무것도 안 함."""
    sat = arg(A, '--date')
    sys.path.insert(0, os.path.join(os.path.abspath(os.path.join(HERE, '..', '..', '..')), 'core', 'publish'))
    import gate
    if not sat or gate.downed(ROOT, 'seokonomy', sat)[0] == up:
        print('전략실 내리기 표시와 맞지 않음 — 아무것도 안 함')
        return 1
    a, b = (os.path.join(ROOT, 'core', 'seokonomy', d, f'{sat}.json') for d in (('down', 'issues') if up else ('issues', 'down')))
    doc = jload(a)
    if not isinstance(doc, dict):
        print(f'옮길 호가 없음({os.path.relpath(a, ROOT)})')
        return 1
    os.makedirs(os.path.dirname(b), exist_ok=True)
    os.replace(a, b)
    if up:
        print(n3_tool().put(ROOT, sat, doc))
    else:
        n3_tool().drop(ROOT, sat)
    put_index(sat, doc if up else None, dt.datetime.now(KST))
    print(f'석코노미 {sat} ' + ('되올림' if up else '내림 — 목록에서 빼고 core/seokonomy/down/으로'))
    return 0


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
    if not is_v3(lk):
        print(f"잠근 판이 v3이 아님(v={lk.get('v')!r}) — 공개하지 않음")
        return 1
    if not (lk.get('checks') or {}).get('ok', True) and '--allow' not in A:
        print('잠근 판 checks.ok가 false — 공개하지 않음')
        return 1
    sys.path.insert(0, os.path.join(os.path.abspath(os.path.join(HERE, '..', '..', '..')), 'core', 'publish'))   # 12/20 석스님 — 전략실 허락이 있어야 공개
    import gate
    yes, why = gate.allowed(ROOT, 'seokonomy', sat, (lk.get('checks') or {}).get('hold_sha'))
    print(why)
    if not yes:
        halt = gate.stopped(ROOT, 'seokonomy', sat)[0] or gate.downed(ROOT, 'seokonomy', sat)[0]
        if halt:
            gate.log(ROOT, 'seokonomy', sat, '멈춤(전략실)', why)
        return 0 if halt else 3
    if now.date() == dt.date.fromisoformat(sat) + dt.timedelta(days=1) and now.time() < ON_TIME and '--force' not in A:
        print(f'정시 전({now:%H:%M}) — {ON_TIME:%H:%M}부터 공개')
        return 0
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
    print(n3_tool().put(ROOT, sat, doc))   # 새 화면(12/24 석스님 '26일 호부터 새 화면') — 새 글이 없거나 틀리면 옛 화면으로 나간다
    put_index(sat, doc, now)
    gate.log(ROOT, 'seokonomy', sat, '공개')
    sw = switch_card()
    print(f'공개 · core/seokonomy/issues/{sat}.json · 제{doc.get("issue")}호' + (' · 가판대 카드 index 어댑터로' if sw else ''))
    return 0


def main(A=None):
    A = list(sys.argv[1:] if A is None else A)
    if A and A[0] == 'selftest':
        return selftest()
    if A and A[0] == 'release':
        return cmd_release(A[1:])
    if A and A[0] in ('unpublish', 'republish'):
        return cmd_move(A[1:], A[0] == 'republish')
    if '--pre' in A:
        return cmd_pre(A)
    if '--lock' in A:
        return cmd_lock(A)
    print(__doc__)
    return 2


def selftest():
    """v3 견본(issues/2026-12-12.json)으로 검사 → 잠금 → 공개, 그리고 v3이 아닌 원고·대기판 없음은 막히는지."""
    import copy
    import shutil
    import tempfile
    global ROOT
    old = ROOT
    tmp = tempfile.mkdtemp()
    try:
        shutil.copy(os.path.join(old, 'projects.json'), os.path.join(tmp, 'projects.json'))
        import types   # 숫자 대조는 자기 시험이 따로 있음 — 실제 점검 장부·편지함을 건드리지 않게 '맞음'으로 둠
        sys.modules['numcheck'] = types.SimpleNamespace(check_doc=lambda d, a: {'ok': True, 'total': 0, 'count': {}}, write_day=lambda *a: None)
        ROOT = tmp
        d = jload(os.path.join(old, 'core', 'seokonomy', 'issues', '2026-12-12.json'))
        assert is_v3(d), '견본이 v3이 아님'
        for k in ('state', 'locked_at', 'published_at', 'checks'):
            d.pop(k, None)
        jsave(os.path.join(tmp, 'core', 'seokonomy', 'hold', '2026-12-12', 'seokonomy.json'), d)
        assert cmd_pre(['--pre', '--date', '2026-12-12', '--now', '2026-12-13T06:40']) == 0
        assert cmd_lock(['--lock', '--date', '2026-12-12', '--now', '2026-12-13T06:50']) == 0
        lk = jload(os.path.join(tmp, 'core', 'seokonomy', 'locked', '2026-12-12.json'))
        assert lk['v'] == 3 and lk['state'] == 'locked' and lk['checks']['ok'] and lk['nums'] == d['nums']
        rel = ['--date', '2026-12-12', '--now', '2026-12-13T06:57']
        assert cmd_release(rel) == 3, '문 설정이 없으면 막음'
        jsave(os.path.join(tmp, 'core', 'publish', 'gate.json'), {'on': ['seokonomy']})
        assert cmd_release(rel) == 3, '허락이 없으면 막음'
        okp = os.path.join(tmp, 'core', 'publish', 'ok', 'seokonomy-2026-12-12.json')
        jsave(okp, {'ok': True, 'by': '관문', 'sha': lk['checks']['hold_sha']})
        assert cmd_release(rel) == 3, '앱이 쓴 ok면 막음'
        jsave(okp, {'ok': False, 'by': '전략실 승인기', 'note': '고칠 것'})
        assert cmd_release(rel) == 3, 'ok:false면 막음'
        jsave(okp, {'ok': True, 'by': '전략실 승인기', 'sha': 'x' * 64})
        assert cmd_release(rel) == 3, '허락 뒤 바뀐 판이면 막음'
        assert not os.path.exists(os.path.join(tmp, 'core', 'seokonomy', 'issues', '2026-12-12.json'))
        jsave(okp, {'ok': True, 'by': '전략실 승인기', 'sha': lk['checks']['hold_sha']})
        isp = os.path.join(tmp, 'core', 'seokonomy', 'issues', '2026-12-12.json')
        stp, dnp = (os.path.join(tmp, 'core', 'publish', x, n) for x, n in (('stop', 'seokonomy.json'), ('down', 'seokonomy-2026-12-12.json')))
        jsave(stp, {'stop': True, 'why': '시험'})
        assert cmd_release(rel) == 0 and not os.path.exists(isp), '멈춤이면 허락이 있어도 안 나감'
        os.remove(stp)
        assert cmd_release(['--date', '2026-12-12', '--now', '2026-12-13T06:30']) == 0 and not os.path.exists(isp), '정시 전에는 안 나감'
        n3h, n3p = (os.path.join(tmp, 'core', 'seokonomy', *x) for x in (('hold', '2026-12-12', 'n3.json'), ('issues', 'n3', '2026-12-12.json')))
        new = {'date': '2026-12-05', 'nums': {'dp_n1': '앞 호 값'}, 'tabs': [1], 'issues': [1], 'fore': {'asof': 1}, 'n3': dict(no=d['issue'], must=1, only=1, reports=1, power=1)}
        jsave(n3h, dict(new, n3=dict(new['n3'], no=99)))
        assert '싣지 않음' in n3_tool().put(tmp, '2026-12-12', d) and not os.path.exists(n3p), '호가 다르면 새 글을 싣지 않음'
        jsave(n3h, new)
        assert cmd_release(rel) == 0 and os.path.exists(isp)
        nw = jload(n3p)
        assert nw['n3']['deep']['id'] == 'depth' and nw['nums']['dp_n1'] == '앞 호 값', '깊이를 붙이고 앞 호 숫자는 그대로'
        assert all(k in nw['nums'] for k in n3_tool().TOK.findall(json.dumps(nw['n3']['deep']))), '깊이의 숫자가 모두 있음'
        ixp = os.path.join(tmp, 'core', 'seokonomy', 'issues', 'index.json')
        was = jload(ixp)['issues']
        assert cmd_move(['--date', '2026-12-12'], False) == 1, '전략실 표시가 없으면 안 내림'
        jsave(dnp, {'down': True, 'why': '시험'})
        assert cmd_move(['--date', '2026-12-12'], False) == 0 and not os.path.exists(isp) and jload(ixp)['issues'] == [] and not os.path.exists(n3p), '내리면 목록·파일에서 빠짐'
        assert cmd_release(rel) == 0 and not os.path.exists(isp), '내린 판은 다시 안 나감'
        assert issue_no('2026-12-19') == 2, '내린 호도 번호는 차지'
        os.remove(dnp)
        assert cmd_move(['--date', '2026-12-12'], True) == 0 and os.path.exists(isp) and jload(ixp)['issues'] == was and os.path.exists(n3p), '표시를 풀면 그대로 되올림'
        ix = jload(os.path.join(tmp, 'core', 'seokonomy', 'issues', 'index.json'))
        assert (ix['issues'][0]['headline'], ix['issues'][0]['v']) == (d['title'], 3)
        # v3이 아닌 원고는 검사·잠금 모두 막힌다
        for v, sat in ((1, '2026-12-19'), (2, '2026-12-26')):
            old_doc = {'v': v, 'summary': '옛 판 원고다.', 'story': {'one': '옛 판'}, 'week': {}}
            jsave(os.path.join(tmp, 'core', 'seokonomy', 'hold', sat, 'seokonomy.json'), old_doc)
            assert cmd_pre(['--pre', '--date', sat, '--now', sat + 'T10:50']) == 1
            ck = jload(os.path.join(tmp, 'core', 'seokonomy', 'check', f'{sat}.json'))
            assert ck['errors'] and ck['errors'][0].startswith('잠금 기준: v3 원고가 아님'), ck['errors']
            assert cmd_lock(['--lock', '--date', sat, '--now', sat + 'T06:50']) == 1
            assert not os.path.exists(os.path.join(tmp, 'core', 'seokonomy', 'locked', f'{sat}.json'))
        # 금지어(비중 권유)면 막음
        bad = copy.deepcopy(d)
        bad['summary'] = '지금은 비중 확대 할 때다.'
        jsave(os.path.join(tmp, 'core', 'seokonomy', 'hold', '2027-01-02', 'seokonomy.json'), dict(bad, date='2027-01-02'))
        assert cmd_lock(['--lock', '--date', '2027-01-02', '--now', '2027-01-03T06:50']) == 1
        assert cmd_lock(['--lock', '--date', '2027-01-09', '--now', '2027-01-10T06:50']) == 1   # 대기판 없음
    finally:
        ROOT = old
        sys.modules.pop('numcheck', None)
        shutil.rmtree(tmp, ignore_errors=True)
    print('weekly selftest 통과')
    return 0


if __name__ == '__main__':
    sys.exit(main())
