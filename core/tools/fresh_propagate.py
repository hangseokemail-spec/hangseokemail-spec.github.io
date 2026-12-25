#!/usr/bin/env python3
"""늦게 온 수치를 이미 낸 판에 바로 다시 채운다 — fresh-propagate (서버 작업, 토큰 0).

석스님 2026-12-09 08:25 "전략실로 올라오는 수치 최신화 관련하여 바로바로 처리하고 처리되는대로 수치들 일간지와 나머지 앱에 모두 업데이트 해"
원칙 core/data/FRESH.md — 최신 수치를 채운 뒤 내보내고, 늦게 온 값은 그날 바로 수정판.

    python3 core/tools/fresh_propagate.py brief [--date 2026-12-09] [--dry]
        오늘 낸 석스 브리프 판(core/brief/editions/<날짜>.json)의 숫자 자리(nums — ⟦px:…⟧·⟦sox…⟧·Wind 띠·numrow가 잠금 때 바뀐 것)를
        풀 최신 값으로 다시 계산해 값이 바뀐 자리만 갈아 끼우고 판 revisions에 '수치 갱신 HH:MM(무엇 n개)'.
        글(해석)은 건드리지 않는다. 부호가 뒤집히면(+ → −) 고치지 않고 hq 편지 '수정판 필요'. 풀이 없는 자리(클라우드)는 아무것도 안 함.
    python3 "$RUNNER_HUB/core/tools/fresh_propagate.py" wind --seoks . [--date 2026-12-08] [--dry]
        풍향계 숫자판(seoks data/board/<미국 날짜>.json)의 VIX를 허브 풀 core/series/us_vol.json(같은 미국 날짜 값)과 대조 —
        다르면 숫자판·db.csv·해석 속 같은 숫자(VIX·공포지수 문장 안만)를 고치고 코멘트 revised에 한 줄. VIX 점수 구간(15·20·30·40)을
        넘으면 점수가 바뀌므로 고치지 않고 hq 편지(재계산은 keys-work recalc 몫).
    python3 core/tools/fresh_propagate.py gate [--dry]
        08:15 브리프 발행 전 수치 관문 — 계열마다 기대 관측일이 찼나, 옛 값이면 둘째 원천을 바로 당김 → core/brief/check/<날짜>-fresh-gate.json.
기록: core/fresh/propagate-<KST 날짜>.json (무엇이 몇 시에 무엇에서 무엇으로). 같은 값이면 아무것도 안 함(기록도 안 늘림).
종료 코드 0 = 정상(바뀐 것 없음 포함).
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import glob
import hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)
VIX_CUTS = (15, 20, 30, 40)       # seoks collect.py s_lo(vix) 구간 — 넘으면 심리 점수가 바뀜


def rj(p, default=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def wj(p, obj, indent=1):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=indent) + '\n')


SINK = {'seoks': None}   # wind 모드: seoks 작업은 seoks 저장소만 커밋되므로 기록·편지를 seoks data/runs/fresh_propagate.json에 두고 허브 회차가 옮김


def log(kind, app, changes, extra=None):
    """core/fresh/propagate-<KST 날짜>.json 에 한 회차 덧붙임(wind 모드는 seoks data/runs/fresh_propagate.json)."""
    row = {'at': NOW.strftime('%H:%M'), 'kind': kind, 'app': app, 'changes': changes, **(extra or {})}
    if SINK['seoks']:
        p = os.path.join(SINK['seoks'], 'data', 'runs', 'fresh_propagate.json')
        d = rj(p, {'about': '허브 core/tools/fresh_propagate.py wind 기록 — 허브 fresh-propagate가 core/fresh/propagate-<날짜>.json으로 옮김', 'runs': []})
        d['runs'] = [r for r in d['runs'] if r.get('day', '') >= (NOW - dt.timedelta(days=7)).strftime('%Y-%m-%d')]
        d['runs'].append({'day': f'{NOW:%Y-%m-%d}', **row})
        wj(p, d)
        return
    p = os.path.join(HUB, 'core', 'fresh', f'propagate-{NOW:%Y-%m-%d}.json')
    d = rj(p, {'about': '늦게 온 수치를 낸 판에 다시 채운 기록(core/tools/fresh_propagate.py)', 'runs': []})
    if row not in d['runs']:
        d['runs'].append(row)
    wj(p, d)


def mirror_wind():
    """서버의 seoks 사본에 남은 오늘 wind 기록을 허브 기록·편지로 옮김(한 번만 — 'mirrored' 표시)."""
    root = os.environ.get('RUNNER_ROOT')
    p = os.path.join(root, 'repos', 'all', 'seoks@main', 'data', 'runs', 'fresh_propagate.json') if root else None
    d = rj(p) if p else None
    if not d:
        return
    hp = os.path.join(HUB, 'core', 'fresh', f'propagate-{NOW:%Y-%m-%d}.json')
    h = rj(hp, {'about': '늦게 온 수치를 낸 판에 다시 채운 기록(core/tools/fresh_propagate.py)', 'runs': []})
    for r in d.get('runs') or []:
        if r.get('day') != f'{NOW:%Y-%m-%d}':
            continue
        r2 = {k: v for k, v in r.items() if k not in ('day', 'letter')}
        if r2 in h['runs']:
            continue
        h['runs'].append(r2)
        if r.get('letter'):
            letter(*r['letter'])
    wj(hp, h)


def letter(title, body):
    """hq 편지 — 해석까지 고쳐야 하거나 점수가 바뀌는 경우만."""
    if SINK['seoks']:
        SINK.setdefault('letters', []).append([title, body])
        return
    inbox = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox')
    # 같은 내용은 한 번만(12/19 브리프 유가 경보가 14:27·14:54·18:18 세 번 나감) — 제목+본문 해시를 편지에 적어 두고 받은 편지함·done 에서 찾음
    h = hashlib.sha1((title + '\n' + body).encode('utf-8')).hexdigest()[:12]
    mark = f'<!-- fresh-hash: {h} -->'
    for d in (inbox, os.path.join(inbox, 'done')):
        for fn in glob.glob(os.path.join(d, '*-fresh-propagate.md')):
            try:
                with open(fn, encoding='utf-8') as f:
                    if mark in f.read():
                        print('hq 편지 건너뜀(같은 내용을 이미 보냄):', os.path.basename(fn))
                        return
            except OSError:
                pass
    p = os.path.join(inbox, f'{NOW:%Y%m%d-%H%M}-fresh-propagate.md')
    txt = (f'# {title}\n- 보낸 곳: server(fresh-propagate) · 받는 곳: hq · 급함: 즉시 · 종류: 판단 요청\n\n{body}\n{mark}\n')
    with open(p, 'a', encoding='utf-8') as f:
        f.write(txt)
    print('hq 편지:', os.path.relpath(p, HUB))


def sign(x):
    try:
        x = float(str(x).replace('−', '-').replace('+', ''))
    except ValueError:
        return 0
    return (x > 0) - (x < 0)


def older(new, old):
    """새 값의 기준일이 판에 실린 것보다 앞서면 True(YYYY-MM-DD 둘 다 있을 때만)."""
    a, b = str(new or '')[:10], str(old or '')[:10]
    return len(a) == 10 and len(b) == 10 and a < b


# ── 석스 브리프 ──
def brief(date, dry):
    sys.path.insert(0, os.path.join(HUB, 'core', 'brief', 'tools'))
    import numfill  # noqa: E402
    p = os.path.join(HUB, 'core', 'brief', 'editions', f'{date}.json')
    ed = rj(p)
    if not ed or not ed.get('published_at'):
        print(f'브리프 {date}: 낸 판 없음 — 할 일 없음')
        return 0
    if not numfill.pool_here():
        print('시세 풀이 없는 자리(클라우드) — 서버에서만 돈다')
        return 0
    asof = ed.get('asof') or (ed.get('checks') or {}).get('numfill', {}).get('asof_us')
    import px_gate  # noqa: E402 — 옛 시세 관문과 같은 잣대
    changes, flips = [], []
    for k, n in (ed.get('nums') or {}).items():
        tok = (n or {}).get('tok') or ''
        if not tok or tok.startswith('card:'):
            continue                       # 카드 숫자는 원문 인용 — 풀 값이 아님
        if (n or {}).get('hold') and px_gate.check({k: n}, asof)[1]:
            continue                       # '확인 중'으로 비운 칸은 기준일 값이 들어온 뒤에만 채운다
        new, err = numfill.resolve(tok, asof)
        if err or not new or str(new.get('d')) == str(n.get('d')):
            continue
        row = {'key': k, 'tok': tok, 'label': n.get('label'), 'from': n.get('d'), 'to': new.get('d'),
               'asof_from': n.get('asof'), 'asof_to': new.get('asof')}
        # 풀에서 새 날짜 줄이 빠지면 더 옛날 값이 '바뀐 값'으로 온다 — 덮어쓰지도, 수정판을 부르지도 않는다
        if older(new.get('asof'), n.get('asof')):
            print(f"  {k} {n.get('label') or tok}: 풀 값이 더 옛날({n.get('asof')} → {new.get('asof')}) — 그대로 둠")
            continue
        if sign(n.get('v')) and sign(new.get('v')) and sign(n.get('v')) != sign(new.get('v')):
            flips.append(row)              # 부호가 뒤집힘 — 글이 '올랐다/내렸다'로 어긋날 수 있음
            continue
        new['tok'] = tok
        ed['nums'][k] = {**{x: v for x, v in n.items() if x not in ('mv', 'hold', 'why')}, **new}
        changes.append(row)
    nums = ed.get('nums') or {}
    if not px_gate.pool_late(asof):   # 변화 폭 창(mv)도 풀 최신 값으로 — 거래일이 빠진 계열은 손대지 않음
        for name in px_gate.pin(nums, asof):
            changes.append({'key': name, 'tok': name, 'label': (numfill.spec_of(name) or {}).get('label'), 'from': '하루 늦은 값', 'to': '기준일 값',
                            'asof_from': None, 'asof_to': asof})
        for k, n in nums.items():
            if not isinstance(n, dict) or n.get('hold') or not str(n.get('asof') or '').startswith(asof):
                continue
            t = {'x': {x: v for x, v in n.items() if x != 'mv'}}
            numfill.attach_moves(t, asof)
            px_gate.drop_moves(t, asof)
            mv = t['x'].get('mv')
            if mv and mv != n.get('mv'):
                changes.append({'key': k, 'tok': n.get('tok'), 'label': f"{n.get('label') or n.get('tok')} 변화 폭", 'from': (n.get('mv') or {}).get('d1'), 'to': mv.get('d1'),
                                'asof_from': n.get('asof'), 'asof_to': n.get('asof')})
                n['mv'] = mv
    if flips:
        letter(f'브리프 {date} 수치가 부호까지 바뀜 — 수정판 필요',
               '\n'.join(f"- {r['label'] or r['tok']}: {r['from']} → {r['to']} (기준일 {r['asof_from']} → {r['asof_to']})" for r in flips)
               + '\n\n숫자만 바꾸면 해석 문장과 어긋나 고치지 않았다. 해석을 고친 수정판을 내 주세요.')
    if not changes:
        print(f'브리프 {date}: 바뀐 숫자 없음' + (f'(부호 바뀜 {len(flips)}개는 hq 편지)' if flips else ''))
        if flips and not dry:
            log('brief', '석스 브리프', [], {'flips': flips})
        return 0
    what = ', '.join(sorted({str(r['label'] or r['tok']) for r in changes}))
    ed.setdefault('revisions', []).append({'at': NOW.strftime('%H:%M'), 'what': f'수치 갱신 {NOW:%H:%M}({what} {len(changes)}개)', 'by': 'fresh-propagate'})
    for r in changes:
        print(f"  {r['key']} {r['label'] or r['tok']}: {r['from']} → {r['to']}")
    if not dry:
        wj(p, ed, indent=2)
        log('brief', '석스 브리프', changes, {'flips': flips} if flips else None)
    return 0


# ── 풍향계(seoks) ──
def josa_ro(num_txt):
    """숫자 끝 소리로 '로/으로' — 0·1·3·6·7·8 은 받침(영·일·삼·육·칠·팔) → 으로."""
    return '으로' if num_txt[-1] in '013678' else '로'


def fix_text(s, old, new, words=('VIX', '공포지수')):
    """VIX 낱말이 든 문장 안에서만 old 숫자를 new로(조사 로/으로도 맞춤)."""
    if not isinstance(s, str) or old not in s or not any(w in s for w in words):
        return s, 0
    n, prev = 0, [False]

    def sent(m):   # 그 문장이나 바로 앞 문장에 VIX 낱말이 있어야(‘VIX입니다. 하루에 6.79% 내려 21.68이…’)
        nonlocal n
        t = m.group(0)
        has = any(w in t for w in words)
        ok, prev[0] = has or prev[0], has
        if not ok:
            return t
        t2 = re.sub(re.escape(old) + r'(으로|로)(?![가-힣])', lambda mm: new + josa_ro(new), t)
        t2 = re.sub(r'(?<![\d.])' + re.escape(old) + r'(?![\d])', new, t2)
        n += t2 != t
        return t2
    return re.sub(r'(?:[^.!?。\n]|\.(?=\d))+[.!?。]?', sent, s), n   # 21.68 의 점은 문장 끝이 아님


def walk(o, fn):
    if isinstance(o, dict):
        return {k: (v if k == '_num' else walk(v, fn)) for k, v in o.items()}   # 자리표 원본은 numbind 몫
    if isinstance(o, list):
        return [walk(v, fn) for v in o]
    return fn(o)


def pool_vix(day):
    # 12/12 VIX 한 원천: 통합 자료실 카드 core/series/vix.json(정산값·CBOE 공식) 먼저, 없으면 옛 us_vol
    c = rj(os.path.join(HUB, 'core', 'series', 'vix.json'), {})
    for r in c.get('hist') or []:
        if r and r[0] == day:
            return float(r[1])
    d = rj(os.path.join(HUB, 'core', 'series', 'us_vol.json'), {})
    ex = (((d.get('board') or {}).get('vix_term') or {}).get('extra') or {}).get('vix') or {}
    if ex.get('date') == day and ex.get('value') is not None:
        return float(ex['value'])
    for r in (d.get('hist') or {}).get('vix') or []:
        if r and r[0] == day:
            return float(r[1])
    return None


def wind(seoks, date, dry):
    lt = rj(os.path.join(seoks, 'data', 'latest.json'), {})
    U = date or lt.get('date')
    bp = os.path.join(seoks, 'data', 'board', f'{U}.json')
    raw = open(bp, encoding='utf-8').read() if os.path.exists(bp) else ''
    if not raw:
        print(f'풍향계 숫자판 {U} 없음')
        return 0
    bd = json.loads(raw)
    vx = (bd.get('indices') or {}).get('vix') or {}
    pv = pool_vix(U)
    if pv is None or vx.get('close') is None:
        print(f'풍향계 {U}: 풀 VIX 없음 — 할 일 없음')
        return 0
    old = float(vx['close'])
    if abs(old - pv) < 0.005:
        print(f'풍향계 {U}: VIX {old} = 풀 {pv} — 그대로')
        return 0
    band = lambda v: sum(v >= c for c in VIX_CUTS)   # noqa: E731
    if band(old) != band(pv):
        letter(f'풍향계 {U} VIX가 점수 구간을 넘음 — 재계산·수정판 필요',
               f'- 숫자판 {old} ↔ 풀(us_vol, 야후 최종) {pv}. 구간 {VIX_CUTS}을 넘어 심리 점수가 바뀐다.\n'
               '- 숫자만 바꾸지 않았다. seoks에서 keys-work recalc 뒤 해석 수정판을 내 주세요.')
        if not dry:
            log('wind', '증시 풍향계', [], {'blocked': {'vix_from': old, 'vix_to': pv, 'why': '점수 구간 넘음'}, 'letter': SINK['letters'][-1]})
        return 0
    sp = list(vx.get('spark') or [])
    prev = sp[-2] if len(sp) >= 2 else None
    chg_old = vx.get('chg')
    chg_new = round((pv / prev - 1) * 100, 2) if prev else chg_old
    if sp:
        sp[-1] = round(pv, 2)
    o_txt, n_txt = f'{old:.2f}', f'{pv:.2f}'
    vx.update({'close': round(pv, 2), 'chg': chg_new, 'spark': sp, 'final': True,
               'src': '야후 ^VIX 최종 종가(수정판)', 'src_time': NOW.strftime('%m-%d %H:%M KST')})
    new_obj = json.dumps(vx, ensure_ascii=False, separators=(',', ':'))
    m = re.search(r'"vix":\{[^{}]*\}', raw)
    raw2 = raw[:m.start()] + '"vix":' + new_obj + raw[m.end():] if m else None
    changes = [{'what': 'VIX 종가', 'from': old, 'to': round(pv, 2)}]
    if chg_old is not None and chg_new != chg_old:
        changes.append({'what': 'VIX 등락%', 'from': chg_old, 'to': chg_new})
    # 해석(코멘트) 속 같은 숫자 — 12/9 수치 코드화: 자리표로 묶인 칸(seoks scripts/numbind.py, 코멘트 `_num`)은 숫자판을
    # 먼저 쓰고 numbind render로 코드가 다시 채운다. 아래 글 고치기는 묶이지 않은 나머지 문장만 맡는다.
    cp = os.path.join(seoks, 'data', 'comments', f'{U}.json')
    nb = os.path.join(seoks, 'scripts', 'numbind.py')
    rendered, nb_err = 0, None
    has_num = bool((rj(cp) or {}).get('_num')) and os.path.exists(nb)
    if not dry and raw2 and has_num:
        import subprocess
        open(bp, 'w', encoding='utf-8').write(raw2)   # render가 새 숫자판을 읽게 먼저 씀(아래에서 다시 쓰지 않음)
        try:
            r = subprocess.run([sys.executable, nb, 'render', U, '--note',
                                f'VIX {int(U[5:7])}/{int(U[8:10])} 최종값 {n_txt} — 묶인 숫자 칸을 코드가 다시 채움(fresh-propagate·numbind)'],
                               cwd=seoks, capture_output=True, encoding='utf-8', errors='replace', timeout=60)
            out = json.loads(r.stdout) if r.stdout.strip() else None
            if r.returncode != 0 or not isinstance(out, dict):
                nb_err = f'numbind render 끝 코드 {r.returncode}: {(r.stderr or r.stdout)[-200:]}'
            else:
                rendered = int(out.get('changed') or 0)
                if out.get('missing') or out.get('stale'):
                    nb_err = f"numbind render 남은 것: 못 채움 {out.get('missing')} · 바뀐 칸 {out.get('stale')}"[:300]
        except (subprocess.TimeoutExpired, ValueError, OSError) as e:
            nb_err = f'numbind render 실패: {type(e).__name__}: {e}'[:300]
        if nb_err:
            print(nb_err)
            letter(f'풍향계 {U} 자리표 다시 채우기 문제 — 숫자판은 최종값, 묶인 글 확인 필요',
                   f'- {nb_err}\n- 숫자판은 VIX {n_txt}로 바뀜. seoks에서 `python3 scripts/numbind.py render {U}` 결과를 보고 고쳐 주세요.')
    elif dry and has_num:
        print('(dry: numbind render 생략 — 실제 실행에서는 묶인 칸을 코드가 먼저 다시 채움)')
    cm = rj(cp)
    n_fix = [0]
    pairs = [(o_txt, n_txt)]
    if chg_old is not None and chg_new != chg_old:
        pairs.append((f'{abs(chg_old):.2f}%', f'{abs(chg_new):.2f}%'))

    def fn(s):
        for a, b in pairs:
            s, k = fix_text(s, a, b)
            n_fix[0] += k
        return s
    if cm:
        rev = cm.get('revised')
        cm = walk({k: v for k, v in cm.items() if k != 'revised'}, fn)
        cm = {'date': cm.pop('date', U), 'revised': (rev or []) + [{'at': NOW.strftime('%H:%M'),
              'what': f'VIX {int(U[5:7])}/{int(U[8:10])} 최종값 {n_txt}({"−" if chg_new < 0 else "+"}{abs(chg_new):.2f}%) 반영 — 숫자판이 최종값 전 {o_txt}을 씀(fresh-propagate)'}], **cm}
    # db.csv 그 날짜 줄의 VIX 칸
    dbp = os.path.join(seoks, 'data', 'db.csv')
    db_b = open(dbp, 'rb').read() if os.path.exists(dbp) else b''
    lines = db_b.split(b'\n')
    for i, ln in enumerate(lines):
        if ln.startswith(U.encode()):
            lines[i] = re.sub(rb',' + re.escape(o_txt.encode()) + rb',', b',' + n_txt.encode() + b',', ln, count=1)
    print(f'풍향계 {U}: VIX {old} → {pv:.2f}, 등락 {chg_old} → {chg_new}, 자리표로 다시 채운 칸 {rendered} · 글 고친 문장 {n_fix[0]}곳')
    if dry:
        return 0
    if raw2 and not (has_num and not dry):
        open(bp, 'w', encoding='utf-8').write(raw2)
    if cm:
        wj(cp, cm)
        if has_num and n_fix[0]:   # 글 고치기가 바꾼 칸은 자리표를 다시 묶음(다음 render가 '바뀐 칸'으로 건너뛰지 않게 — late_fix와 같게)
            import subprocess
            try:
                subprocess.run([sys.executable, nb, 'bind', U], cwd=seoks, capture_output=True, encoding='utf-8', errors='replace', timeout=60)
            except (subprocess.TimeoutExpired, OSError) as e:
                print('numbind bind 실패:', e)
    if db_b:
        open(dbp, 'wb').write(b'\n'.join(lines))
    log('wind', '증시 풍향계', changes, {'date_us': U, 'text_fixed': n_fix[0], 'numbind_fields': rendered, **({'numbind_error': nb_err} if nb_err else {})})
    return 0


def wind_dxy(seoks, date, dry):
    """12/12 굳는 시각표(core/data/SETTLE.md): 달러인덱스는 17:00 ET(겨울 07:10 KST)에 굳어 07:00 숫자판보다 늦다.
    굳은 뒤 풀(정산 기준 같은 prices.get_daily) 값으로 숫자판 dxy 칸만 바꾸고 final 표시. 글 속 같은 숫자도 고침."""
    lt = rj(os.path.join(seoks, 'data', 'latest.json'), {})
    U = date or lt.get('date')
    bp = os.path.join(seoks, 'data', 'board', f'{U}.json')
    raw = open(bp, encoding='utf-8').read() if os.path.exists(bp) else ''
    if not raw:
        return 0
    bd = json.loads(raw)
    dx = (bd.get('indices') or {}).get('dxy') or {}
    if dx.get('close') is None or dx.get('final'):
        return 0
    sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
    try:
        import prices as P
        b = P.get_daily(['DX-Y.NYB'], since=(dt.date.fromisoformat(U) - dt.timedelta(days=10)).isoformat(), app='fresh-dxy') .get('DX-Y.NYB') or []
    except Exception as e:  # noqa: BLE001
        print('달러인덱스 풀 못 읽음:', e)
        return 0
    rows = [(x['date'], x['close']) for x in b if isinstance(x.get('close'), (int, float)) and x['date'] <= U]
    if not rows or rows[-1][0] != U:
        print(f'풍향계 {U}: 달러인덱스 아직 안 굳음 — 다음 회차')
        return 0
    pv, prev = round(rows[-1][1], 3), (rows[-2][1] if len(rows) > 1 else None)
    old = float(dx['close'])
    sp = list(dx.get('spark') or [])
    if sp:
        sp[-1] = pv
    chg_old, chg_new = dx.get('chg'), (round((pv / prev - 1) * 100, 2) if prev else dx.get('chg'))
    dx.update({'close': pv, 'chg': chg_new, 'spark': sp, 'final': True, 'asof': U,
               'src': '달러인덱스 17:00 ET 세션 끝 값(굳은 뒤 수정판)', 'src_time': NOW.strftime('%m-%d %H:%M KST')})
    m = re.search(r'"dxy":\{[^{}]*\}', raw)
    if not m:
        return 0
    raw2 = raw[:m.start()] + '"dxy":' + json.dumps(dx, ensure_ascii=False, separators=(',', ':')) + raw[m.end():]
    changes = [{'what': '달러인덱스', 'from': old, 'to': pv}]
    if abs(old - pv) < 0.0005 and chg_old == chg_new:
        changes = []
    print(f'풍향계 {U}: 달러인덱스 {old} → {pv}(굳은 값), 등락 {chg_old} → {chg_new}')
    if dry:
        return 0
    open(bp, 'w', encoding='utf-8').write(raw2)
    cp = os.path.join(seoks, 'data', 'comments', f'{U}.json')
    cm = rj(cp)
    if cm and changes:
        pairs = [(f'{old:.2f}', f'{pv:.2f}')] + ([(f'{abs(chg_old):.2f}%', f'{abs(chg_new):.2f}%')] if chg_old is not None and chg_new != chg_old else [])
        def fn(s):
            for a, b2 in pairs:
                s, _ = fix_text(s, a, b2, words=('달러인덱스', '달러 인덱스', 'DXY', '달러'))
            return s
        wj(cp, walk(cm, fn))
    log('wind', '증시 풍향계', changes, {'date_us': U, 'what': '달러인덱스 굳은 값'})
    return 0


# ── 브리프 발행 전 수치 관문(08:15, FRESH.md '발행 전 수치 관문' 표) ──
def us_day_expected():
    """지금(KST 아침) 판이 다뤄야 할 미국 장 날짜 = 오늘 KST 날짜 전의 마지막 미국 거래일."""
    cal = rj(os.path.join(HUB, 'core', 'calendar.json'), {}).get('us', {})
    closed = set(cal.get('closed') or [])
    d = NOW.date() - dt.timedelta(days=1)
    while d.weekday() >= 5 or d.isoformat() in closed:
        d -= dt.timedelta(days=1)
    return d.isoformat()


def px_alert(px_gate, want, got):
    """08:15에도 시세가 옛 종가면 바로 알림 — 텔레그램 한 장(그날 한 번)과 전략실 편지, prices-daily 다시 깨움."""
    sys.path.insert(0, os.path.join(HUB, 'core', 'publish'))
    import gate as pub  # noqa: E402
    woke = px_gate.wake(NOW)
    md = lambda s: f'{int(s[5:7])}/{int(s[8:10])}' if s else '없음'   # noqa: E731
    pub.tell(HUB, f'브리프-옛시세-{NOW:%Y-%m-%d}',
             f'석스 브리프 {NOW:%Y-%m-%d}: {NOW:%H:%M}에도 미국 시세가 {md(got)} 종가에 머물러 있습니다. 오늘 판에는 {md(want)} 종가가 필요합니다.\n'
             f'옛 숫자로 내지 않도록 발행을 미뤘습니다. 시세가 들어오면 3~5분 안에 자동으로 판을 확정하고 공개 절차로 넘깁니다.')
    letter(f'브리프 {NOW:%Y-%m-%d} 시세가 옛 종가 — 잠금 미룸',
           f"- 기대 {want}, 풀 {got or '없음'}\n- prices-daily {'다시 깨움' if woke else '이미 줄에 있거나 방금 깨움'}\n- 08:45까지 안 풀리면 prices-daily 기록과 실행기 줄을 볼 것")


def gate(dry):
    """계열마다 기대 관측일이 찼는지 → 옛 값이면 둘째 원천을 바로 당김(지금은 재무부 일별 수익률 = late_fill.py treasury).
    결과 core/brief/check/<날짜>-fresh-gate.json 한 장 + 표준 출력 한 줄(brief-precheck 결과 옆에 둠)."""
    import subprocess
    U = us_day_expected()
    rows = []
    st = rj(os.path.join(HUB, 'core', 'data', 'prices', 'status.json'), {})
    sys.path.insert(0, os.path.join(HUB, 'core', 'brief', 'tools'))
    import px_gate  # noqa: E402 — 잠금과 같은 잣대: 풀 상태표가 아니라 대표 지수의 마지막 날짜를 직접 본다
    if px_gate.N.pool_here():
        got = min((r[-1][0] if r else '') for r in (px_gate.N.load_rows('px:' + s, U)[0] for s in px_gate.ANCHORS)) or None
    else:
        got = ((st.get('sample') or {}).get('^GSPC') or {}).get('date')
    rows.append({'series': '시세 풀(미국 일봉)', 'want': U, 'got': got, 'next': 'prices-daily 다시 깨움 → 들어오면 brief-lock이 잠금'})
    vx = (rj(os.path.join(HUB, 'core', 'series', 'vix.json'), {}).get('last') or {})
    rows.append({'series': 'VIX(vix.json 한 원천)', 'want': U, 'got': vx.get('date'), 'next': '06:26·07:40 prices-daily 끝 vix.py build(정산 16:15 ET 뒤)'})
    lf = (rj(os.path.join(HUB, 'core', 'series', 'late_fill.json'), {}).get('days') or {}).get(U) or {}
    for k, nm in (('fred:DGS10', '미 10년물'), ('fred:DGS2', '미 2년물'), ('fred:BAMLH0A0HYM2', '하이일드 OAS')):
        it = (lf.get('items') or {}).get(k) or {}
        rows.append({'series': nm, 'want': U, 'got': U if it.get('status') == '넣음' else None,
                     'next': '재무부 일별 CSV(late_fill.py treasury)' if 'DGS' in k else '다음 영업일 FRED(아침엔 대개 없음 — 확인 중 표기)'})
    late = [r for r in rows if (r['got'] or '') < U]
    pulled = None
    if late and not dry and any('재무부' in r['next'] for r in late):
        r = subprocess.run([sys.executable, os.path.join(HUB, 'core', 'tools', 'late_fill.py'), 'treasury'],
                           cwd=HUB, capture_output=True, text=True, timeout=120)
        pulled = {'cmd': 'late_fill.py treasury', 'rc': r.returncode, 'tail': (r.stdout + r.stderr)[-300:]}
    for r in rows:
        r['ok'] = (r['got'] or '') >= U
    line = f"수치 관문 {NOW:%H:%M}: 기대 {U} — " + ('모두 찼음' if not late else '옛 값 ' + ', '.join(f"{r['series']}({r['got'] or '없음'})" for r in late))
    print(line)
    if not rows[0]['ok'] and not dry:
        px_alert(px_gate, U, got)
    if not dry:
        wj(os.path.join(HUB, 'core', 'brief', 'check', f'{NOW:%Y-%m-%d}-fresh-gate.json'),
           {'at': NOW.strftime('%Y-%m-%dT%H:%M+09:00'), 'want_us': U, 'line': line, 'rows': rows, 'pulled': pulled})
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('kind', choices=['brief', 'wind', 'gate'])
    ap.add_argument('--date')
    ap.add_argument('--seoks', default='.')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if a.kind == 'gate':
        return gate(a.dry)
    if a.kind == 'brief':
        if not a.dry:
            mirror_wind()
        return brief(a.date or f'{NOW:%Y-%m-%d}', a.dry)
    SINK['seoks'] = os.path.abspath(a.seoks)
    r = wind(os.path.abspath(a.seoks), a.date, a.dry)
    try:
        wind_dxy(os.path.abspath(a.seoks), a.date, a.dry)
    except Exception as e:  # noqa: BLE001
        print('달러인덱스 수정판 실패(VIX는 그대로):', e)
    return r


if __name__ == '__main__':
    sys.exit(main())
