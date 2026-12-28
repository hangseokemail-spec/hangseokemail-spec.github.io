#!/usr/bin/env python3
"""금융 앱 연계 '깊이' 점검 — 실적 내용이 끝까지 이어지고, 판단·결과가 날짜별로 쌓이는지 코드로 본다
(석스님 12/20 "겉핥기로 대충 수치만 코드화 되는건지.. 깊이 있게 내용이 반영되어 최종적으로 추천 시스템까지 영향을 주는 건지..
 매일 분석한 내용이 브리프나 석코노미에 제대로 반영되는지.. 나중에 평가할 수 있게 잘 축적되고 정리되고 있는지", 순환 관리실 하루 한 번 — 토큰 0).

cycle_check.py(3시간, 신선도·놓친 칸)와 겹치지 않는다. 여기서 보는 것은 '내용'과 '쌓임'뿐.

A. 깊이 — 최근 DAYS일 레이더 넘김 묶음(radar/handoff.json)의 회사마다
  내용 낱말 = 그 회사 left·changed·bneck·guide 항목에서 뽑은 낱말 중 다른 회사에는 드문 것(최대 15개).
  받는 곳마다 '이름이 나오는가'와 '내용 낱말이 몇 %나 나오는가'를 잰다. 이름만 있고 내용 낱말이 HIT_MIN 미만이면 '숫자만'.
    brief      발표 뒤 첫 브리프 판(core/brief/editions/<날>.json front·brief 칸)
    seokonomy  그 주 토요일 석코노미(issues/<토>.json, 없으면 hold/<토>/seokonomy.json)
    stance     대세 협의체 재료(core/stance/dossier/<날>.md)의 그 회사 칸 — '숫자:'·'레이더 대기' 말고 내용 줄이 있는가
    council    추천 포트 협의체 안건(장부 wealth/ports/council/<주>/dossier.json) — 그 회사가 포트에 있으면 펀더 줄에 실적 내용이 있는가
    record     장부 radar/calls_ko/<티커>-<분기>.json(어닝콜 해석 원본이 남았는가)
    lag        레이더 요지(radar/briefs.json made_at)가 콜 다음 날 아침보다 LAG_H시간 넘게 늦음
B. 쌓임 — 최근 WIN일
    brief 판(화~토) · Lens 날 파일 · 대세 open→log · 포트 협의체 토요일마다 dossier·ask(창이 토요일보다 뒤면 '주 밀림') ·
    석코노미 일요일 공개 · 성적 장부 score/daily.jsonl 'picks' 줄 · 판단 파일 주 1개 이상 · track.json 시리즈 덮어쓰기(이전 결과와 비교)

  python3 core/tools/depth_check.py --ledger <seoks-ledger> [--hub .] [--json core/ops/depth_check/latest.json] [--md core/ops/depth_check/latest.md] [--now ISO]
끝 코드 0 = 빈 곳 없음, 1 = 있음. 고친 뒤에도 지난 기록 때문에 남는 빈 곳은 core/ops/depth_check/ack.json {key: 까닭 또는 {why, until}}에 적으면 따로 보이고 끝 코드·B 일감에서 빠진다. 공개 저장소 — 계좌·보유·비중은 읽지도 쓰지도 않는다(추천 포트 종목은 공개 picks.json과 같은 범위).
"""
import argparse, datetime as dt, glob, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
DAYS, WIN, HIT_MIN, LAG_H = 10, 14, 0.15, 36
JOSA = ('으로', '에서', '에게', '까지', '부터', '보다', '처럼', '이다', '였다', '했다', '된다', '한다', '이며', '이고',
        '은', '는', '이', '가', '을', '를', '의', '에', '도', '로', '과', '와', '만', '고', '며')
STOP = set('있다 없다 지난 분기 이번 전망 기존 예상 보다 대비 매출 이익 달러 억 조 성장 늘었다 줄었다 높아졌다 낮아졌다 올해 내년 '
           '경영진 밝혔다 했다 것으로 수준 전년 연도 회계연도 달력연도 처음 유지 이상 이하 사실상 더욱 계속 이어 확인 the and of'.split())


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def rd(p):
    try:
        return open(p, encoding='utf-8').read()
    except Exception:
        return ''


def ts(s):
    if not s:
        return None
    try:
        t = dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=KST)


def toks(s):
    out = []
    for w in re.findall(r'[A-Za-z][A-Za-z0-9\-]{1,}|[가-힣]{2,}', s or ''):
        for j in JOSA:
            if len(w) > len(j) + 1 and w.endswith(j):
                w = w[:-len(j)]
                break
        if len(w) >= 2 and w.lower() not in STOP and w not in STOP:
            out.append(w)
    return out


def item_text(x):
    parts = list(x.get('left') or []) + [c.get('text', '') for c in x.get('changed') or []]
    parts += [str(v) for v in (x.get('bneck') or {}).values()] + [g.get('item', '') for g in x.get('guide') or []]
    parts += [s.get('item', '') for s in x.get('said_vs_done') or []]
    return ' '.join(parts)


def keywords(items):
    sets = {x['t']: set(toks(item_text(x))) - set(toks(x.get('ko', ''))) - {x['t']} for x in items}
    n = max(len(sets), 1)
    df = {}
    for s in sets.values():
        for w in s:
            df[w] = df.get(w, 0) + 1
    out = {}
    for t, s in sets.items():
        ws = sorted(s, key=lambda w: (df[w], -len(w), w))
        out[t] = [w for w in ws if df[w] <= max(1, n // 3)][:15]
    return out


def score(text, x, kw):
    named = bool(text) and (x['t'] in text or (x.get('ko') and x['ko'] in text))
    if not kw:
        return named, None
    hit = sum(1 for w in kw if w in text)
    return named, round(hit / len(kw), 2)


def sat_after(d):
    return d + dt.timedelta(days=(5 - d.weekday()) % 7)


def week_key(sat):
    y, w, _ = sat.isocalendar()
    return f'{y}-W{w:02d}'


def gap(out, key, area, what, fix):
    out.append({'key': key, 'area': area, 'what': what, 'fix': fix})


# ───────────────────────── A. 깊이

def brief_text(H, d0):
    for k in range(1, 5):
        d = d0 + dt.timedelta(days=k)
        e = jl(os.path.join(H, 'core/brief/editions', f'{d}.json'))
        if e:
            return d, json.dumps({'front': e.get('front'), 'brief': e.get('brief')}, ensure_ascii=False)
    return None, ''


def seok_text(H, sat):
    for p in (f'core/seokonomy/issues/{sat}.json', f'core/seokonomy/hold/{sat}/seokonomy.json'):
        s = rd(os.path.join(H, p))
        if s:
            return p, s
    return None, ''


def stance_block(H, x, d0):
    for k in range(0, 8):
        d = d0 + dt.timedelta(days=k)
        md = rd(os.path.join(H, 'core/stance/dossier', f'{d}.md'))
        m = re.search(r'^### ' + re.escape(x['t']) + r'\b.*?(?=^### |^## |\Z)', md, re.M | re.S)
        if m:
            lines = [l[2:] for l in m.group(0).splitlines() if l.startswith('- ')]
            body = [l for l in lines if not re.match(r'(숫자|레이더 대기|이익 수정|체인 반응)', l)]
            return d, ' '.join(lines), len(body)
    return None, '', 0


def council_line(L, x, d0):
    """콜 뒤 7일 안에 만들어진 포트 협의체 안건(제 주 것이 없으면 밀려 만들어진 것까지)."""
    best = None
    for p in sorted(glob.glob(os.path.join(L, 'wealth/ports/council', '*', 'dossier.json'))):
        d = jl(p, {}) or {}
        m = ts(d.get('made'))
        if m and d0 <= m.date() <= d0 + dt.timedelta(days=7):
            best = d
            break
    if not best:
        return week_key(sat_after(d0)), None, None
    inport, txt = False, []
    for p in best.get('ports') or []:
        for f in p.get('fund') or []:
            if f.get('t') == x['t']:
                inport = True
                txt.append(json.dumps(f, ensure_ascii=False))
    return best.get('week'), inport, ' '.join(txt)


def wiring(H, out):
    """받는 코드가 레이더 묶음을 읽기는 하는가 — 자료가 없어도 설계 빈 곳은 보인다."""
    need = {'core/wealth/ports_council.py': ('추천 포트 협의체 안건', 'Pool이 radar/handoff.json을 읽어 fund_of에 verdict.line·guide·changed·warnings를 붙임'),
            'core/stance/stance.py': ('대세 협의체 재료', 'radar_cards가 briefs.json에 없는 콜은 handoff.json left·changed·guide로 채움')}
    for f, (what, fix) in need.items():
        if 'handoff' not in rd(os.path.join(H, f)):
            gap(out, f'wire:{f}', 'depth', f'{what}({f})가 레이더 넘김 묶음(radar/handoff.json)을 읽지 않음 — 가이던스·콜 요지가 이 길로 못 감', fix)


def depth(H, L, now, out, rows):
    h = jl(os.path.join(H, 'radar/handoff.json'), {}) or {}
    items = [x for x in h.get('items') or [] if x.get('t') and x.get('call_date')]
    kw = keywords(items)
    br = {(b.get('ticker'), b.get('call_date')): b for b in (jl(os.path.join(H, 'radar/briefs.json'), {}) or {}).get('items') or []}
    cut = (now - dt.timedelta(days=DAYS)).date()
    for x in items:
        d0 = dt.date.fromisoformat(x['call_date'][:10])
        if d0 < cut:
            continue
        t, k = x['t'], kw.get(x['t']) or []
        r = {'t': t, 'call': str(d0), 'fq': x.get('fq'), 'kw': k}
        # 레이더 자체 — 내용이 있는가
        if not (x.get('left') or x.get('changed') or x.get('guide')):
            gap(out, f'radar:{t}', 'depth', f'{t} 레이더 묶음에 콜 내용(요지·바뀐 것·안내)이 비어 숫자만 넘어감',
                'core/radar/events.py가 calls_ko 해석을 못 읽음 — 해석(calls_ko) 생성 일감부터 확인')
        # 원본 기록
        rec = os.path.join(L, 'radar/calls_ko', f"{t}-{x.get('fq')}.json")
        r['record'] = os.path.exists(rec)
        if not r['record']:
            gap(out, f'record:{t}', 'store', f'{t} {x.get("fq")} 어닝콜 해석 원본(장부 radar/calls_ko)이 없음 — 나중에 채점할 근거가 묶음(30일 창)에만 있음',
                '레이더 해석 저장 단계 확인, 없으면 handoff 항목을 장부 radar/calls_ko에 날짜 붙여 보관')
        # 지연
        b = br.get((t, x['call_date']))
        due = dt.datetime.combine(d0 + dt.timedelta(days=1), dt.time(9, 0), KST)
        mb = ts((b or {}).get('made_at'))
        r['brief_lag_h'] = round((mb - due).total_seconds() / 3600, 1) if mb else None
        if (mb and mb - due > dt.timedelta(hours=LAG_H)) or (not mb and now - due > dt.timedelta(hours=LAG_H)):
            gap(out, f'lag:{t}', 'depth', f'{t} 레이더 요지(radar/briefs.json)가 콜 다음 날 09시보다 ' +
                (f'{r["brief_lag_h"]:.0f}시간 늦게 나옴' if mb else '아직 없음') + ' — 그 사이 대세 재료는 숫자만 받음',
                '대세 재료(core/stance/stance.py radar_cards)가 briefs.json이 없을 때 handoff.json left·changed를 대신 쓰게')
        # 브리프
        bd, bt = brief_text(H, d0)
        r['brief'] = dict(zip(('named', 'hit'), score(bt, x, k)), day=str(bd) if bd else None)
        if bd and r['brief']['named'] and (r['brief']['hit'] or 0) < HIT_MIN:
            gap(out, f'brief:{t}', 'depth', f'{t} {bd} 브리프에 이름은 나오나 콜 내용 낱말 {int((r["brief"]["hit"] or 0)*100)}% — 숫자만',
                '브리프 실적 탭 재료에 handoff left·guide를 넣었는지(RUN-front earn) 확인')
        # 석코노미
        sat = sat_after(d0)
        sp, st = seok_text(H, sat)
        r['seokonomy'] = dict(zip(('named', 'hit'), score(st, x, k)), src=sp)
        if sp and r['seokonomy']['named'] and (r['seokonomy']['hit'] or 0) < HIT_MIN:
            gap(out, f'seok:{t}', 'depth', f'{t} {sat} 석코노미에 이름만 있고 콜 내용 낱말 {int((r["seokonomy"]["hit"] or 0)*100)}%',
                'seokonomy week_pack이 handoff를 묶었는지 확인')
        # 대세
        sd, stx, nbody = stance_block(H, x, d0)
        r['stance'] = {'day': str(sd) if sd else None, 'content_lines': nbody}
        if sd and nbody == 0:
            gap(out, f'stance:{t}', 'depth', f'{t} 대세 재료 {sd}에 숫자 줄만 있고 콜 내용 0줄 — 판단이 수치만 보고 남',
                'stance.py radar_cards: briefs.json에 없으면 handoff.json left·changed·guide로 채우고, 둘 다 없으면 radar_wait에 넣어 기다리게')
        # 포트 협의체
        ck, inport, ctx = council_line(L, x, d0)
        r['council'] = {'week': ck, 'in_port': inport}
        if inport:
            hit = score(ctx, x, k)[1] or 0
            has_earn = '"earn"' in ctx
            r['council'].update(hit=hit, earn=has_earn)
            if hit < HIT_MIN:
                gap(out, f'council:{t}', 'depth', f'{t} 추천 포트 협의체 {ck} 안건 펀더 줄에 실적 ' + ('서프라이즈 숫자만' if has_earn else '내용 없음(EPS 추정 변화만)') +
                    ' — 가이던스·콜 요지가 추천 판단까지 안 감(JUDGE.md 14절 ①은 레이더 결과·가이던스를 약속)',
                    'core/wealth/ports_council.py Pool에 radar/handoff.json을 읽어 fund_of에 verdict.line·guide·changed·warnings를 붙임')
        rows.append(r)


# ───────────────────────── B. 쌓임

BRIEF_OPTIONAL = {'gloss'}   # 판에 따라 없을 수 있는 칸(core/brief/CONTRACT.md 9절 용어) — 형식 비교에서 뺌


def ack_why(a, now):
    """ack.json 한 칸 → 까닭(없거나 기한이 지났으면 None). 값은 '까닭' 또는 {'why': 까닭, 'until': 'YYYY-MM-DD'} —
    키에 날짜가 없는 빈 곳(lag:·stance:)은 until을 적는다. 안 적으면 다음 분기에 다시 난 것까지 묻힌다."""
    if isinstance(a, dict):
        if a.get('until') and now.astimezone(KST).date().isoformat() > str(a['until']):
            return None
        return a.get('why')
    return a


def stack(H, L, now, out, prev):
    today = now.date()
    days = [today - dt.timedelta(days=i) for i in range(1, WIN + 1)]
    # 브리프 판(화~토, 미국장이 쉰 다음 날은 없음, KST) — 08:40 지난 오늘도
    sys.path.insert(0, os.path.join(H, 'core', 'brief', 'tools'))
    import today as cal
    eds = sorted(os.path.basename(p)[:10] for p in glob.glob(os.path.join(H, 'core/brief/editions/20??-*.json')))
    chk = [d for d in days if cal.is_publish(d)]
    if cal.is_publish(today) and now.time() >= dt.time(8, 40):
        chk.append(today)
    first = eds[0] if eds else str(today)
    miss = [str(d) for d in chk if str(d) >= first and str(d) not in eds]
    if miss:
        gap(out, 'stack:brief', 'store', f'브리프 판 파일 빠진 날 {", ".join(miss)}', 'brief-release 기록·editions 커밋 확인')
    keysets = [tuple(sorted(set(jl(os.path.join(H, 'core/brief/editions', f'{e}.json'), {}) or {}) - BRIEF_OPTIONAL)) for e in eds[-2:]]
    if len(keysets) == 2 and keysets[0] != keysets[1]:
        a, b = set(keysets[0]), set(keysets[1])
        gap(out, 'stack:brief-shape', 'store', f'브리프 판 형식 바뀜 {eds[-2]}→{eds[-1]} (빠짐 {sorted(a - b)} · 새로 {sorted(b - a)})',
            '채점 코드가 옛 칸을 읽는지 확인, 바뀐 까닭을 CONTRACT에 한 줄')
    # Lens 날 파일
    lens = {os.path.basename(p)[:10] for p in glob.glob(os.path.join(H, 'core/brief/lens/day/*.json'))}
    if lens:
        lm = [str(d) for d in days if str(d) >= min(lens) and str(d) not in lens]
        if lm:
            gap(out, 'stack:lens', 'store', f'Lens 날 파일 빠진 날 {", ".join(lm)}', 'lens 작업 기록 확인')
    # 대세 open → log
    for p in sorted(glob.glob(os.path.join(H, 'core/stance/open/*.json'))):
        d = os.path.basename(p)[:10]
        o = jl(p, {}) or {}
        da = ts(o.get('decide_at'))
        if da and now - da > dt.timedelta(hours=3) and not os.path.exists(os.path.join(H, 'core/stance/log', f'{d}.json')):
            gap(out, f'stack:stance:{d}', 'store', f'대세 협의체 {d}가 열렸는데(마감 {da:%m-%d %H:%M}) 결정 기록 core/stance/log/{d}.json 없음 — 그날 대세가 채점에서 빠짐',
                'stance-decide·stance-apply 실행 기록 확인, 늦게라도 decide 한 번')
    # 포트 협의체 — 지난 토요일마다
    cdir = os.path.join(L, 'wealth/ports/council')
    for i in range(0, WIN + 7, 7):
        sat = sat_after(today - dt.timedelta(days=6)) - dt.timedelta(days=i)
        if sat > today or sat < dt.date(2026, 12, 19):
            continue
        k = week_key(sat)
        if dt.datetime.combine(sat, dt.time(11, 0), KST) <= now:
            if not os.path.exists(os.path.join(cdir, k, 'dossier.json')):
                gap(out, f'stack:council:{k}', 'store', f'{sat} 토요일 포트 협의체({k}) 안건 묶음 없음 — 그 주 추천 판단 기록이 비어 채점 불가',
                    f'wealth-ports-weekly(토 07:20) 기록 확인 + ports_council.py dossier --week {k}로 늦게라도 묶음')
    for p in glob.glob(os.path.join(cdir, '*', 'dossier.json')):
        d = jl(p, {}) or {}
        w = d.get('us_window') or []
        made = ts(d.get('made'))
        if len(w) == 2 and made and w[0] > str(made.date()):
            gap(out, f'stack:council-shift:{d.get("week")}', 'store',
                f'포트 협의체 {d.get("week")} 안건이 {made:%m-%d %H:%M}에 만들어졌는데 볼 주가 {w[0]}~{w[1]}(아직 안 온 주) — 늦게 돈 회차가 다음 주로 밀려 그 주 실적·주가가 비었음',
                'ports_council.saturday_for: 토 11:00 뒤 회차는 다음 주가 아니라 그 주(지난 월~금)로 묶고 마감만 미루게')
    # 석코노미 일요일 공개
    iss = {os.path.basename(p)[:10] for p in glob.glob(os.path.join(H, 'core/seokonomy/issues/20??-*.json'))}
    for i in range(0, WIN + 7):
        sun = today - dt.timedelta(days=i)
        if sun.weekday() != 6 or sun < dt.date(2026, 12, 13):
            continue
        if dt.datetime.combine(sun, dt.time(7, 40), KST) > now:
            continue
        sat = sun - dt.timedelta(days=1)
        if str(sat) not in iss:
            gap(out, f'stack:seok:{sat}', 'store', f'{sun} 석코노미({sat} 판)가 공개 칸(core/seokonomy/issues)에 없음',
                'seokonomy-lock·release 기록 확인 — 대기판이 통과했으면 weekly.py lock --weekly → release 다시')
    # 성적 장부 — picks 줄이 미국 거래일마다
    spy = jl(os.path.join(H, 'stock/data/px/SPY.json'), {}) or {}
    trade = set()
    k0 = spy.get('k') or spy.get('d0')
    for r in spy.get('c') or []:
        if isinstance(r, list) and r and isinstance(r[0], int):
            trade.add(dt.date(r[0] // 10000, r[0] // 100 % 100, r[0] % 100))
    seen = set()
    for line in rd(os.path.join(L, 'wealth/score/daily.jsonl')).splitlines():
        try:
            j = json.loads(line)
        except ValueError:
            continue
        if j.get('scope') == 'picks':
            seen.add(j.get('date'))
    if seen:
        lo = min(seen)
        sm = sorted(str(d) for d in trade if lo <= str(d) < str(today - dt.timedelta(days=1)) and str(d) not in seen)
        if sm:
            gap(out, 'stack:score', 'store', f'추천 포트 성적 줄(score/daily.jsonl picks) 빠진 거래일 {", ".join(sm[-6:])}', 'wealth-perf 기록 확인')
    # 판단 파일 — 주 1개 이상
    js = sorted(glob.glob(os.path.join(L, 'wealth/judgments/all/*.json')))
    if js:
        last = os.path.basename(js[-1])[:8]
        ld = dt.date(int(last[:4]), int(last[4:6]), int(last[6:8]))
        if (today - ld).days > 7:
            gap(out, 'stack:judg', 'store', f'모아보기 판단 파일이 {ld} 뒤로 없음(7일 넘음)', 'wealth-judge-req 기록 확인')
    # track.json 덮어쓰기
    tr = jl(os.path.join(H, 'core/wealth/ports/track.json'), {}) or {}
    cur = {p: [s[0][0], len(v.get('series') or []), (v.get('series') or [[None]])[-1][0]] for p, v in (tr.get('ports') or {}).items()
           for s in [v.get('series') or [[None]]]}
    for p, (st, n, last) in cur.items():
        pv = (prev.get('track') or {}).get(p)
        if pv and (st != pv[0] or n < pv[1]):
            gap(out, f'stack:track:{p}', 'store', f'추천 포트 {p} 운용 기록이 앞 점검보다 짧아지거나 시작일이 바뀜({pv[0]}·{pv[1]}칸 → {st}·{n}칸) — 덮어쓰기 의심',
                'ports_track.py가 이전 series를 이어 쓰는지 확인, 바꾼 포트면 changes[]에 남기는지')
    return cur


def md_of(res):
    L = [f"# 금융 연계 깊이 점검 {res['at'][5:16].replace('T', ' ')} KST — 빈 곳 {len(res['gaps'])}", '',
         f"- 기준: 최근 {DAYS}일 실적 {len(res['rows'])}건 · 쌓임 {WIN}일 · '숫자만' = 이름은 있고 콜 내용 낱말 {int(HIT_MIN*100)}% 미만", '']
    for area, title in (('depth', '## 깊이(실적 내용이 끝까지 가나)'), ('store', '## 쌓임(나중에 채점할 수 있나)')):
        g = [x for x in res['gaps'] if x['area'] == area and not x.get('ack')]
        L.append(title)
        L += [f"- **{x['what']}**" + (f" (연속 {x['runs']}회)" if x.get('runs', 1) > 1 else '') + f" → {x['fix']}" for x in g] or ['- 빈 곳 없음']
        L.append('')
    ak = [x for x in res['gaps'] if x.get('ack')]
    if ak:
        L.append('## 알고 있음(고침 끝 — 지난 기록이라 창에서 빠질 때까지 남음, ack.json)')
        L += [f"- {x['what']} — {x['ack']}" for x in ak]
        L.append('')
    L.append('## 회사별 길(브리프·석코노미 낱말 적중 / 대세 내용 줄 / 협의체)')
    for r in res['rows']:
        f = lambda v: '–' if v is None else f'{int(v*100)}%'
        c = r['council']
        L.append(f"- {r['t']} {r['call']} · 브리프 {f(r['brief'].get('hit')) if r['brief'].get('named') else '안 나옴'}"
                 f" · 석코노미 {f(r['seokonomy'].get('hit')) if r['seokonomy'].get('named') else '안 나옴'}"
                 f" · 대세 {r['stance']['content_lines'] if r['stance']['day'] else '–'}줄"
                 f" · 협의체 {('포트 밖' if c.get('in_port') is False else ('안건 없음' if c.get('in_port') is None else f(c.get('hit'))))}"
                 f" · 요지 지연 {r['brief_lag_h'] if r['brief_lag_h'] is not None else '–'}h · 원본 {'있음' if r['record'] else '없음'}")
    return '\n'.join(L) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--hub', default=HUB)
    ap.add_argument('--json')
    ap.add_argument('--md')
    ap.add_argument('--now')
    a = ap.parse_args()
    now = ts(a.now) if a.now else dt.datetime.now(KST)
    prev = jl(a.json, {}) if a.json else {}
    out, rows = [], []
    wiring(a.hub, out)
    depth(a.hub, a.ledger, now, out, rows)
    track = stack(a.hub, a.ledger, now, out, prev or {})
    pr = {g['key']: g.get('runs', 1) for g in (prev or {}).get('gaps') or []}
    ack = jl(os.path.join(a.hub, 'core/ops/depth_check/ack.json'), {}) or {}
    for g in out:
        g['runs'] = pr.get(g['key'], 0) + 1
        why = ack_why(ack.get(g['key']), now)
        if why:
            g['ack'] = why
    res = {'v': 1, 'at': now.astimezone(KST).isoformat(timespec='minutes'), 'gaps': out, 'rows': rows, 'track': track}
    md = md_of(res)
    for p, s in ((a.json, json.dumps(res, ensure_ascii=False, indent=1)), (a.md, md)):
        if p:
            os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
            open(p, 'w', encoding='utf-8').write(s)
    print(md)
    sys.exit(1 if any(not g.get('ack') for g in out) else 0)


if __name__ == '__main__':
    main()
