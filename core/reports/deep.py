#!/usr/bin/env python3
"""글로벌 리포트 깊이 읽기 — 계정 B가 매일 2~3편을 끝까지 읽는다(2026-12-24 23:08 석스님 "글로벌 리포트 b한테 맡기기로 했잖아..깊이있게 읽는거..").

23:08 "그래서 이게 의미가 있는지 여부도 보기로 했으니 잘 기록해" · 23:09 "들어가는 토큰양도 챙겨보고" → 리포트마다 기록하고 1/22에 판정한다.
설명·기준: core/reports/DEEP.md. 자료는 모두 비공개 장부 reports/deep/ (공개 허브에는 id와 편수만).

서버(report-deep):
  deep.py tick --ledger L       # ① 오늘 후보 넘기기 ② B가 못 한 날 서버가 메우기 ③ 비교 읽기 ④ 채점표 ⑤ 일요일 되짚기·판정 일감
  deep.py check-due --ledger L  # 할 일 없으면 0(skip_if)
계정 B:
  deep.py list  --ledger L                      # 오늘 후보(앞머리만)
  deep.py first --ledger L <id>                 # 첫 쪽만
  deep.py text  --ledger L <id>                 # 원문 전체
  deep.py check --ledger L <id>                 # 다 쓴 카드 검사(숫자 원문 대조 포함) — 0이면 통과
  deep.py close --ledger L --read id,id --tokens '<JSON>' --note "<고른 이유>"
쓰는 앱:
  deep.py find  --ledger L NVDA MU              # 그 회사가 나온 깊이 읽은 카드
  deep.py used  --ledger L <id> --app brief --where "<글·칸>" --changed "<무엇이 달라졌나, 없으면 없음>"
"""
import argparse, collections, datetime as dt, glob, gzip, json, os, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import card as C  # noqa: E402 — 카드 틀·숫자 대조·서버 읽기를 그대로 쓴다

KST = dt.timezone(dt.timedelta(hours=9))
STORE = C.STORE
CAND_DAYS, CAND_MAX = 6, 14          # 후보: 6일 안에 들어온 것 14편까지(토·일에는 올라오는 것이 없어 주중 남은 것에서)
READ_MIN, READ_MAX = 1, 3
OFFER_FROM = '17:05'                 # 17:00 훑기가 끝난 뒤. 저녁 소화(18:50)에 들게
BULK_H, BULK_TRY = 4, 3                 # 밀린 묶음의 기한(시간), 같은 묶음을 넘기는 횟수
BULK = 10                            # 밀린 것을 한꺼번에 넘길 때 한 묶음의 후보 수
WAIT_H = 6                           # 이 시간 안에 B가 안 끝내면 서버가 메움
PAIR_WEEK = 2                        # 한 주에 두 편은 서버도 같은 리포트를 읽어 비교
START, VERDICT, VERDICT2 = '2026-12-24', '2027-01-22', '2027-03-26'
TRADE = re.compile(r'(사야|팔아야|매수(하|를 권)|매도(하|를 권)|비중을? ?(늘|줄|확대|축소)|담아야|덜어 ?내)')


def now():
    return dt.datetime.now(KST)


def d_(ledger, *p):
    return os.path.join(ledger, 'reports', 'deep', *p)


def queue(ledger):
    q = C.jload(d_(ledger, 'queue.json'), {})
    q.setdefault('about', '계정 B 깊이 읽기 후보(core/reports/deep.py) — items는 후보, days는 넘긴 날')
    q.setdefault('items', {}); q.setdefault('days', {})
    return q


def day_file(ledger, day):
    return C.jload(d_(ledger, 'day', f'{day}.json'), None)


def src_text(ledger, cid):
    p = d_(ledger, 'src', cid + '.txt.gz')
    return gzip.open(p, 'rt', encoding='utf-8').read() if os.path.exists(p) else None


def get_card(ledger, cid):
    return C.jload(C.card_path(ledger, cid), None)


def pick_id(key, date):
    import hashlib
    return f"{str(date).replace('-', '')[:8]}-{hashlib.md5(key.encode()).hexdigest()[:6]}"


# ───────────── 서버: 후보 넘기기 ─────────────
def pdf_of(item, tmp):
    """서버에 둔 원문, 없으면(종목 노트) 드라이브에서 한 번 받아 온다."""
    if item.get('server_pdf'):
        p = os.path.join(STORE, item['server_pdf'])
        if os.path.exists(p):
            return p
    try:
        import drive, global_in
        p = os.path.join(tmp, 'x.pdf')
        if os.path.exists(p):
            os.remove(p)
        r = drive.rclone(['copyto', '@R:' + global_in.GLOBAL + '/' + item['path'], p], box=False, timeout=180)
        return p if r.returncode == 0 and os.path.exists(p) else None
    except Exception as e:  # noqa: BLE001
        print('  원문 받기 실패', type(e).__name__)
        return None


def held(ledger, q, t):
    """매일 몫으로 넘겼고 아직 안 끝난 날의 후보. 끝날 때까지 다른 일감에 넣지 않는다"""
    return {c for day, v in q['days'].items() if not day_file(ledger, day) and t - dt.datetime.fromisoformat(v['offered_at']) <= dt.timedelta(days=3) for c in v['cands']}


def candidates(ledger, q, t, most=CAND_MAX):
    """6일 안에 들어온 글로벌 리포트 가운데 아직 아무도 깊이 읽지 않은 것. 여기서는 순서만 어림하고, 고르는 것은 첫 쪽을 읽은 B가 한다."""
    import daily10 as P
    idx = C.jload(os.path.join(ledger, 'reports', 'global', 'index.json'), {}).get('items', {})
    st = C.jload(os.path.join(ledger, 'reports', 'daily10', 'state.json'), {})
    served, busy_ids = set((st.get('picked') or {})), held(ledger, q, t)
    cut = (t - dt.timedelta(days=CAND_DAYS)).isoformat()
    rows = []
    for md5, r in idx.items():
        key = 'global/' + md5[:16]
        cid = pick_id(key, r.get('date'))
        if str(r.get('at', '')) < cut or r.get('scanned') or r.get('kind') == 'unread' or key in served or cid in busy_ids or get_card(ledger, cid) or (q['items'].get(cid) or {}).get('bulk'):
            continue
        title = str(r.get('title') or '').replace('-', ' ')
        axis = P.axis_of(title, '')
        fresh = 1 if str(r.get('at', ''))[:10] == t.strftime('%Y-%m-%d') else 0
        s = min(r.get('pages') or 0, 20) / 4 + C.AXIS_W.get(axis, 0) + (2 if r.get('tickers') else 0) + fresh
        rows.append((s, {'id': cid, 'key': key, 'title': title, 'broker': r.get('broker'), 'date': r.get('date'), 'pages': r.get('pages'),
                         'axis': axis, 'tickers': r.get('tickers') or [], 'path': r.get('path'), 'server_pdf': r.get('server_pdf')}))
    rows.sort(key=lambda x: -x[0])
    out = []
    with tempfile.TemporaryDirectory(prefix='deep-') as tmp:
        for _, r in rows:
            if len(out) >= most:
                break
            if not src_text(ledger, r['id']):
                p = pdf_of(r, tmp)
                txt = P.pdf_text(p) if p else ''
                if len(re.sub(r'\s', '', txt or '')) < 1200:   # 그림뿐이거나 거의 빈 원문
                    continue
                sp = d_(ledger, 'src', r['id'] + '.txt.gz')
                os.makedirs(os.path.dirname(sp), exist_ok=True)
                with gzip.open(sp, 'wt', encoding='utf-8') as f:
                    f.write(C.paged(C.clip(txt)))
                r['chars'] = len(txt)
            else:
                r['chars'] = (q['items'].get(r['id']) or {}).get('chars')
            out.append(r)
    return out


def offer(ledger, q, t):
    day = t.strftime('%Y-%m-%d')
    rows = candidates(ledger, q, t)
    for r in rows:
        q['items'][r['id']] = {**q['items'].get(r['id'], {}), **r, 'offered': day}
    q['days'][day] = {'offered_at': t.isoformat(timespec='minutes'), 'cands': [r['id'] for r in rows]}
    if not rows:
        close_day(ledger, day, [], 'server', {}, '후보 없음', t)
        print('후보 없음'); return
    letter(f"{t:%Y%m%d-%H%M}-글로벌리포트-깊이읽기.md", f"""# 글로벌 리포트 깊이 읽기 {day} (후보 {len(rows)}편 가운데 2~3편)
- 보낸 곳: report-deep(서버 코드 — 석스님 12/24 23:08 "글로벌 리포트 b한테 맡기기로 했잖아..깊이있게 읽는거..")
- 받는 곳: b
- 할 때: 바로
- 급함: 즉시
- 실행: B만
- 모델: judge
- 마감: {(t + dt.timedelta(hours=WAIT_H)):%Y-%m-%d %H:%M} KST. 18:40까지 끝나면 저녁 소화에 바로 들어간다. 늦으면 서버가 메운다.
- 상한: 웹 검색 5회 · 원천 호출 0
- 결과 둘 곳: 비공개 seoks-ledger(add_repo push) `reports/cards/<YYYY-MM>/<id>.json`와 `reports/deep/day/{day}.json`
- 할 일: 허브 `core/reports/DEEP.md` 1절을 끝까지 읽고 그대로 한다. 날짜는 {day}. 이 공개 저장소에는 리포트 제목·내용을 쓰지 않는다(편수만).
""")
    print(f'후보 {len(rows)}편을 계정 B로 넘김')


def bulk(ledger, q, t, name):
    """밀린 리포트를 한꺼번에(12/25 10:50 석스님 "무거운 작업들 다 b로 넘겨 … 병렬로 동시에 빠르게"). 매일 몫 14편은 남기고 나머지를 겹치지 않는 묶음으로 나눈다.
    깊이 읽기의 의미를 재는 기록(3절)과는 섞지 않는다"""
    rows = candidates(ledger, q, t, 200)[max(0, CAND_MAX - len(held(ledger, q, t))):]
    parts = [rows[i::-(-len(rows) // BULK)] for i in range(-(-len(rows) // BULK))] if rows else []
    got = q.setdefault('bulk', {})[name] = {'at': t.isoformat(timespec='minutes'), 'n': len(rows), 'parts': {}}
    for n, xs in enumerate(parts, 1):
        for r in xs:
            q['items'][r['id']] = {**r, 'offered': t.strftime('%Y-%m-%d'), 'bulk': f'{name}-{n}'}
        got['parts'][str(n)] = {'ids': [r['id'] for r in xs], 'left': [r['id'] for r in xs], 'tries': 0}
        bulk_letter(name, n, len(parts), got['parts'][str(n)], t)
    print(f'밀린 리포트 {len(rows)}편을 {len(parts)}묶음으로 계정 B에 넘김')


def bulk_letter(name, n, of, part, t):
    """묶음 하나를 넘긴다. 다시 넘길 때는 남은 것만"""
    part.update(tries=part['tries'] + 1, sent=t.strftime('%Y-%m-%d'), due=(t + dt.timedelta(hours=BULK_H)).isoformat(timespec='minutes'))
    again = f"-다시{part['tries']}" if part['tries'] > 1 else ''
    letter(f"{t:%Y%m%d-%H%M}-금융-밀린리포트-{n}{again}.md", f"""# 밀린 글로벌 리포트 읽기 {n}/{of} (후보 {len(part['left'])}편{', 다시 넘김' if again else ''})
- 바로 B: 예
- 보낸 곳: report-deep(서버 코드, 석스님 12/25 10:50 "리포트의 내용이 top100, 시장 국면 판단에도 전달되게" · "무거운 작업들 다 b로 넘겨")
- 받는 곳: b
- 할 때: 바로
- 급함: 즉시
- 실행: B만
- 모델: judge. 연산을 아끼지 말고, 리포트마다 하위 에이전트를 하나씩 두어 동시에 읽는다. 다른 묶음을 기다리지 않는다
- 마감: {(t + dt.timedelta(hours=BULK_H)):%Y-%m-%d %H:%M} KST. 서버가 결과 파일과 카드를 확인해 끝난 것으로 적고, 기한이 지나면 남은 것만 다시 넘긴다
- 상한: 웹 검색 0회
- 결과 둘 곳: 비공개 seoks-ledger main의 `reports/cards/<YYYY-MM>/<id>.json`과 `reports/deep/bulk/{name}-{n}.json`

허브 뿌리에서 부르고, `L`은 seoks-ledger 경로다.
1. `python3 core/reports/deep.py list --ledger L --part {name}-{n}`으로 후보의 앞머리를 본다. 목록에는 아직 남은 것만 나온다.
2. 읽을 것을 고른다. **미국 시장 전체(신용, 금리·물가, 고용·소비, 기업 이익, 수급·심리)나 미국의 한 업종을 숫자로 다루거나, 회사 목록 `https://raw.githubusercontent.com/hangseokemail-spec/top100/main/data/reports.json`에 있는 회사를 숫자로 다룬 것만** 읽는다. 시장이 나빠진다는 근거를 든 리포트도 빠뜨리지 않는다. 해당하는 것이 없으면 한 편도 읽지 않아도 된다.
3. `deep.py text --ledger L <id>`로 원문을 끝까지 읽고 카드를 쓴다. 틀은 `core/reports/card.py`의 `SYS_CARD` 그대로에 `"id"`와 `"reader": "claude-b"`를 더한다. `deep` 칸은 쓰지 않는다. 회사 이름은 `tickers`에 미국 티커로 꼭 적는다.
4. `deep.py check --ledger L <id>`가 '통과'할 때까지 고친다. 원문에 없는 숫자는 뺀다. 통과하면 카드에 검사한 지문이 남는다. 그 뒤에 카드를 고쳤으면 다시 검사한다.
5. `reports/deep/bulk/{name}-{n}.json`에 `{{"read": ["<id>"], "skip": {{"<id>": "안 읽은 이유 한 줄"}}, "tokens": 쓴 토큰 합계}}`를 남기고 커밋, `git pull --rebase` 뒤 푸시한다. 목록에 나온 것은 하나도 빠짐없이 read나 skip에 한 번씩 적는다.
받아들일 내용을 고르는 일은 서버(`core/reports/claims.py`)가 이어서 한다. 이 공개 저장소에는 리포트 제목과 내용을 쓰지 않는다(편수만).
""")


def bulk_open(q):
    return [(name, n, len(v['parts']), x) for name, v in q.get('bulk', {}).items() for n, x in v['parts'].items() if not x.get('end')]


def bulk_result(ledger, name, n, part):
    """B가 남긴 결과에서 정말 끝난 것. (읽은 것, 안 읽기로 한 것, 결과 파일의 지문)"""
    import hashlib
    p = d_(ledger, 'bulk', f'{name}-{n}.json')
    r = C.jload(p, None)
    r = r if isinstance(r, dict) else {}
    left = set(part['left'])
    read = {c for c in left if C.sealed(get_card(ledger, c) or {})}                # 카드가 검사를 지났으면 파일에 못 적었어도 읽은 것이다
    skip = {c: str(w).strip() for c, w in (r.get('skip') if isinstance(r.get('skip'), dict) else {}).items() if c in left - read and str(w or '').strip()}
    return read, skip, hashlib.sha256(open(p, 'rb').read()).hexdigest()[:12] if os.path.exists(p) else ''


def bulk_late(ledger, q, t):
    """새 결과가 왔거나 기한이 지난 묶음"""
    out = []
    for name, n, of, x in bulk_open(q):
        read, skip, sign = bulk_result(ledger, name, n, x)
        late = t >= dt.datetime.fromisoformat(x['due'])
        if read or sign and sign != x.get('seen') or late and not busy(x['sent'], f'밀린리포트-{n}[!0-9]'):
            out.append((name, n, of, x, read, skip, sign, late))
    return out


def bulk_check(ledger, q, t):
    for name, n, of, x, read, skip, sign, late in bulk_late(ledger, q, t):
        x['read'], x['skip'] = sorted({*x.get('read', []), *read}), {**x.get('skip', {}), **skip}
        x['left'] = [c for c in x['left'] if c not in read and c not in skip]
        new, x['seen'] = bool(sign) and sign != x.get('seen'), sign
        if not x['left']:
            x['end'] = t.isoformat(timespec='minutes')
            print(f"밀린 묶음 {name}-{n} 끝, 읽음 {len(x['read'])} 안 읽음 {len(x['skip'])}")
        elif not (late or new) or busy(x['sent'], f'밀린리포트-{n}[!0-9]'):
            continue
        elif x['tries'] < BULK_TRY:
            bulk_letter(name, n, of, x, t)
            print(f"밀린 묶음 {name}-{n}: {len(x['left'])}편 남아 다시 넘김({x['tries']}번째)")
        else:                                                                       # 세 번 넘겨도 남으면 매일 몫 후보로 돌려놓는다
            for c in x['left']:
                (q['items'].get(c) or {}).pop('bulk', None)
            x.update(end=t.isoformat(timespec='minutes'), back=x['left'], left=[])
            print(f"밀린 묶음 {name}-{n}: {len(x['back'])}편을 매일 몫 후보로 돌려놓음")
            letter(f"{t:%Y%m%d-%H%M}-밀린리포트-못끝냄-{n}.md", f"""# 계정 B가 밀린 글로벌 리포트 {len(x['back'])}편을 {BULK_TRY}번 넘겨도 끝내지 못함
- 보낸 곳: report-deep(서버 코드)
- 받는 곳: hq
- 급함: 다음 정기
- 종류: 막힘
- 할 일: 계정 B 실행기가 일감 `*-금융-밀린리포트-{n}*.md`를 왜 못 끝냈는지 `core/b/inbox/`와 `core/claims/`에서 본다. 리포트는 매일 읽는 후보로 돌려놓았으니 다시 넘길 필요는 없다.
""", ('core', 'signal', 'hq', 'inbox'))


def bulk_asked(q):
    """core/runner/kick/report-deep.txt에 'bulk <이름>' 줄이 있고 아직 안 한 것이면 그 이름"""
    p = os.path.join(HUB, 'core', 'runner', 'kick', 'report-deep.txt')
    got = re.findall(r'^bulk ([\w-]+)$', open(p, encoding='utf-8').read(), re.M) if os.path.exists(p) else []
    return got[-1] if got and got[-1] not in q.get('bulk', {}) else None


def letter(name, body, where=('core', 'b', 'inbox')):
    p = os.path.join(HUB, *where, name)
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8').write(body)


def close_day(ledger, day, read, by, tokens, note, t, **kw):
    C.jsave(d_(ledger, 'day', f'{day}.json'), {'date': day, 'by': by, 'read': read, 'tokens': tokens, 'note': note,
                                                'closed_at': t.isoformat(timespec='minutes'), **kw})


def overdue(ledger, q, t):
    """B에게 넘기고 기한이 지났는데 끝 표시가 없는 날(사흘 안)."""
    out = []
    for day, v in sorted(q['days'].items()):
        at = dt.datetime.fromisoformat(v['offered_at'])
        if day_file(ledger, day) or t - at < dt.timedelta(hours=WAIT_H) or t - at > dt.timedelta(days=3):
            continue
        out.append(day)
    return out


def busy(day, word='깊이읽기'):
    """B가 아직 이 일감을 쥐고 있으면(선점이 살아 있으면) 서버가 끼어들지 않는다."""
    for p in glob.glob(os.path.join(HUB, 'core', 'claims', f"*{day.replace('-', '')}*{word}*json")):
        c = C.jload(p, {})
        try:
            if dt.datetime.fromisoformat(str(c.get('until') or c.get('expires'))) > now():
                return True
        except ValueError:
            pass
    return False


def fallback(ledger, q, day, t):
    """B가 빠진 날 — 이미 카드가 된 것은 그대로 두고, 모자란 만큼 서버가 어림 순서로 두 편까지 읽는다."""
    cands = q['days'][day]['cands']
    done = [c for c in cands if get_card(ledger, c)]
    read_b = list(done)
    for cid in cands:
        if len(done) >= 2:
            break
        if cid in done or not src_text(ledger, cid):
            continue
        meta, txt = q['items'][cid], src_text(ledger, cid)
        ok, why = C.own_take(cid)
        if not ok:
            print('  건너뜀', cid, why); continue
        good = False
        try:
            c, who = C.make_card(meta, txt, 'gemini')
            if c:
                c = C.finish(ledger, meta, c, who, txt)
                c['check']['imported'] = t.isoformat(timespec='minutes')
                C.jsave(C.card_path(ledger, cid), c)
                good = True
                done.append(cid)
        finally:
            C.own_end(cid, good)
    if not done:
        print(f'{day}: 서버도 읽지 못함 — 다음 회차에 다시'); return
    close_day(ledger, day, done, 'server', {}, 'B가 기한 안에 끝내지 않아 서버가 메움', t, missed=True, read_b=read_b)
    print(f'{day}: B 빠짐 — 서버가 {len(done) - len(read_b)}편 메움')
    miss = [x for x in sorted(q['days'])[-3:] if (day_file(ledger, x) or {}).get('missed')]
    if len(miss) >= 2:
        letter(f"{t:%Y%m%d-%H%M}-깊이읽기-연속빠짐.md", f"""# 계정 B 글로벌 리포트 깊이 읽기가 최근 사흘에 {len(miss)}번 빠짐
- 보낸 곳: report-deep(서버 코드)
- 받는 곳: hq
- 급함: 즉시
- 종류: 막힘
- 빠진 날: {', '.join(miss)} (그날 몫은 서버가 대신 읽음)
- 할 일: 계정 B 실행기가 일감 `*-글로벌리포트-깊이읽기.md`를 왜 못 끝냈는지 `core/b/inbox/`와 `core/claims/`에서 보고 고친다. 대안: B 한도(core/b/LIMIT.json)면 리셋 때까지 그대로 두고(서버가 계속 메움), 저장소 붙이기 실패면 즉시 실행기 설정을 고친다.
""", ('core', 'signal', 'hq', 'inbox'))


# ───────────── 서버: 비교 읽기(같은 리포트를 서버가 읽으면) ─────────────
def b_cards(ledger):
    out = []
    for p in sorted(glob.glob(d_(ledger, 'day', '20*.json'))):
        d = C.jload(p, {})
        ids = d.get('read', []) if d.get('by') == 'B' else d.get('read_b', [])
        out += [(d.get('date'), c) for c in ids if isinstance((get_card(ledger, c) or {}).get('deep'), dict)]
    return out


PAIR_DAYS = 21                       # 12/25 a-takeover(편지 20261225-1920): 서버 키가 쉬는 12월 카드가 1월에 빠지지 않게 지난 21일 카드까지 본다


def pair_todo(ledger, t):
    """비교 읽기할 카드. 지난 PAIR_DAYS일 카드 가운데 아직 견주지 않은 것, 최근 것부터.
    한 주에 새로 읽는 편수는 PAIR_WEEK 그대로 — 이번 주에 읽은 것(pair 파일의 at, 없으면 카드 날짜가 이번 주)을 뺀 만큼."""
    day0 = t.date() if isinstance(t, dt.datetime) else t
    wk, since = day0.isocalendar()[:2], day0 - dt.timedelta(days=PAIR_DAYS)
    near = [(d, c) for d, c in b_cards(ledger) if dt.date.fromisoformat(d) >= since]
    done = 0
    for d, c in near:
        p = d_(ledger, 'pair', c + '.json')
        if os.path.exists(p):
            at = str((C.jload(p, {}) or {}).get('at') or '')[:10]
            day = dt.date.fromisoformat(at) if at else dt.date.fromisoformat(d)
            done += day.isocalendar()[:2] == wk
    todo = [c for d, c in sorted(near, reverse=True) if not os.path.exists(d_(ledger, 'pair', c + '.json')) and src_text(ledger, c)]
    return todo[:max(0, PAIR_WEEK - done)]


def pair(ledger, cid):
    if not C.budget_ok(0.5):
        return
    meta = queue(ledger)['items'].get(cid) or {'id': cid}
    try:
        txt = src_text(ledger, cid)
        c, who = C.claude_read(meta, txt, 'work')
    except (Exception, SystemExit) as e:  # noqa: BLE001
        print('비교 읽기 실패', cid, type(e).__name__); return
    if c:
        C.jsave(d_(ledger, 'pair', cid + '.json'), {**C.verify(c, txt), 'id': cid, 'reader': who, 'at': dt.date.today().isoformat()})
        print('비교 읽기', cid, who)


def server_cost():
    """서버 report-card가 한 편 읽는 데 든 실제 토큰(core/reports/api/runs)."""
    out = {}
    for p in glob.glob(os.path.join(C.RUNS, '*', '*-card-*.json')):
        r = C.jload(p, {})
        if r.get('job') == 'report-card' and re.match(r'\d{8}-', str(r.get('target'))) and not str(r['target']).startswith('lens'):
            out.setdefault(r['target'], []).append({'in': r.get('tokens_in', 0), 'out': r.get('tokens_out', 0), 'usd': r.get('usd', 0), 'model': (r.get('models') or ['?'])[0]})
    return out


# ───────────── 채점표 ─────────────
def used_auto(ledger):
    """카드가 옮겨 담긴 곳을 파일에서 찾는다(소화 카드·Lens·브리프 인뎁스). 옮겨 담긴 것과 글이 달라진 것은 따로 센다."""
    hit = collections.defaultdict(set)
    for p in glob.glob(os.path.join(ledger, 'digest', 'day', '20*', '[ap]m.json')):
        s = open(p, encoding='utf-8').read()
        for cid in re.findall(r'card:(\d{8}-[0-9a-f]{6})', s):
            hit[cid].add('소화 ' + p.split(os.sep)[-2])
    idx = C.jload(os.path.join(ledger, 'reports', 'cards', 'index.json'), {}).get('cards', {})
    for cid, v in idx.items():
        for u in v.get('used_by') or []:
            hit[cid].add({'lens': 'Lens 장부', 'brief-deep': '브리프 인뎁스'}.get(u, u))
    return hit


def jsonl(p):
    if not os.path.exists(p):
        return []
    out = []
    for line in open(p, encoding='utf-8'):
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def score(ledger, t):
    q, auto, cost = queue(ledger), used_auto(ledger), server_cost()
    said = collections.defaultdict(list)
    for u in jsonl(d_(ledger, 'used.jsonl')):
        said[u.get('id')].append(u)
    rev = {}
    for p in sorted(glob.glob(d_(ledger, 'review', '*.json'))):
        for r in C.jload(p, {}).get('reports', []):
            rev[r.get('id')] = {**rev.get(r.get('id'), {}), **{k: v for k, v in r.items() if k != 'predict'},
                                'predict': {**rev.get(r.get('id'), {}).get('predict', {}), **{x['id']: x for x in r.get('predict', []) if x.get('id')}}}
    rows, days = [], []
    for p in sorted(glob.glob(d_(ledger, 'day', '20*.json'))):
        d = C.jload(p, {})
        days.append(d)
        ids = d.get('read', []) if d.get('by') == 'B' else d.get('read_b', [])
        for cid in ids:
            c = get_card(ledger, cid) or {}
            dp = c.get('deep') if isinstance(c.get('deep'), dict) else {}
            r = rev.get(cid, {})
            tk = (d.get('tokens') or {}).get(cid) or {}
            preds = []
            for x in dp.get('predict') or []:
                s = (r.get('predict') or {}).get(x.get('id'), {})
                preds.append({**{k: x.get(k) for k in ('id', 'by', 'what', 'p', 'base', 'due')}, 'result': s.get('result'), 'why': s.get('why')})
            rows.append({'date': d.get('date'), 'id': cid, 'title': c.get('title'), 'broker': c.get('broker'), 'pages': c.get('pages'),
                         'new_b': len(dp.get('new') or []), 'new_ok': r.get('new_ok'), 'better_than_server': r.get('better_than_server'),
                         'carried': sorted(auto.get(cid, [])), 'said': [{k: u.get(k) for k in ('app', 'where', 'changed')} for u in said.get(cid, [])],
                         'changed_ok': r.get('changed_ok'), 'changed_what': r.get('changed_what'), 'tokens': tk, 'predict': preds,
                         'server_pair': (cost.get(cid) or [None])[-1]})
    closed = [x for r in rows for x in r['predict'] if x.get('result') in ('맞음', '틀림')]
    br = lambda k: round(sum((x[k] / 100 - (x['result'] == '맞음')) ** 2 for x in closed) / len(closed), 3)  # noqa: E731
    full = [x for x in closed if isinstance(x.get('p'), (int, float)) and isinstance(x.get('base'), (int, float))]
    closed = full
    tot = [r['tokens'].get('total') for r in rows if isinstance(r['tokens'].get('total'), (int, float))]
    sc = [y for v in cost.values() for y in v]
    judged = [r for r in rows if r['new_ok'] is not None]
    ch = [r for r in rows if r['changed_ok'] is not None]
    out = {'about': '계정 B 깊이 읽기 채점표(core/reports/deep.py score). 기준과 판정일은 허브 core/reports/DEEP.md 3절, 12/24에 결과를 보기 전에 정함',
           'updated': t.isoformat(timespec='minutes'), 'start': START, 'verdict': VERDICT,
           'days': {'all': len(days), 'b': sum(d.get('by') == 'B' for d in days), 'missed': [d['date'] for d in days if d.get('missed')]},
           'n_read': len(rows),
           'new': {'judged': len(judged), 'ok': sum(1 for r in judged if (r['new_ok'] or 0) >= 1)},
           'use': {'carried': sum(1 for r in rows if r['carried']), 'said': sum(1 for r in rows if r['said']), 'judged': len(ch), 'changed': sum(bool(r['changed_ok']) for r in ch)},
           'predict': {'all': sum(len(r['predict']) for r in rows), 'closed': len(closed), 'hit': sum(x['result'] == '맞음' for x in closed),
                       'brier': br('p') if closed else None, 'brier_base': br('base') if closed else None,
                       'due': sorted([{'id': r['id'], 'p': x['id'], 'due': x['due']} for r in rows for x in r['predict'] if not x.get('result') and str(x.get('due') or '9') <= t.strftime('%Y-%m-%d')], key=lambda x: x['due'])},
           'tokens': {'b_total': sum(tot), 'b_per_report': round(sum(tot) / len(tot)) if tot else None, 'b_reports_with_tokens': len(tot),
                      'b_how': dict(collections.Counter(r['tokens'].get('how', '없음') for r in rows)),
                      'b_per_changed': round(sum(tot) / max(1, sum(bool(r['changed_ok']) for r in ch))) if tot and any(r['changed_ok'] for r in ch) else None,
                      'server_per_report': round(sum(x['in'] + x['out'] for x in sc) / len(sc)) if sc else None, 'server_usd': round(sum(x['usd'] for x in sc) / len(sc), 3) if sc else None, 'server_n': len(sc)},
           'rows': rows}
    old = C.jload(d_(ledger, 'score.json'), {})
    if {k: v for k, v in old.items() if k != 'updated'} != json.loads(json.dumps({k: v for k, v in out.items() if k != 'updated'}, ensure_ascii=False)):
        C.jsave(d_(ledger, 'score.json'), out)
    by = collections.defaultdict(list)
    for r in rows:
        c = get_card(ledger, r['id']) or {}
        for tk in c.get('tickers') or []:
            by[tk].append(r['id'])
    if by:
        C.jsave(d_(ledger, 'by_ticker.json'), {k: v[::-1][:6] for k, v in sorted(by.items())})
    return out


def weekly(ledger, t):
    """일요일 10시 뒤 — 읽은 회차와 다른 B 회차가 되짚는다. 판정일에는 판정 일감."""
    wk = '%d-W%02d' % t.isocalendar()[:2]
    if t.weekday() == 6 and t.hour >= 10 and b_cards(ledger) and not os.path.exists(d_(ledger, 'review', wk + '.json')) and not C.jload(d_(ledger, 'sent.json'), {}).get(wk):
        letter(f"{t:%Y%m%d-%H%M}-깊이읽기-되짚기-{wk}.md", f"""# 글로벌 리포트 깊이 읽기 되짚기 {wk}
- 보낸 곳: report-deep(서버 코드)
- 받는 곳: b
- 할 때: 바로
- 급함: 즉시
- 실행: B만
- 모델: judge
- 결과 둘 곳: 비공개 seoks-ledger `reports/deep/review/{wk}.json`
- 할 일: 허브 `core/reports/DEEP.md` 2절대로 이번 주에 읽은 리포트를 되짚고, 기한이 된 예측을 채점한다. 카드를 쓴 회차의 말을 그대로 믿지 않고 실제 나간 글과 대조한다. 공개 저장소에는 편수만 쓴다.
""")
        mark(ledger, wk, t)
    for v in (VERDICT, VERDICT2):
        if t.strftime('%Y-%m-%d') >= v and not C.jload(d_(ledger, 'sent.json'), {}).get(v):
            letter(f"{t:%Y%m%d-%H%M}-깊이읽기-판정-{v}.md", f"""# 글로벌 리포트 깊이 읽기, 의미가 있었나 판정 ({v})
- 보낸 곳: report-deep(서버 코드 — 석스님 12/24 "그래서 이게 의미가 있는지 여부도 보기로 했으니 잘 기록해")
- 받는 곳: b
- 할 때: 바로
- 급함: 즉시
- 실행: B만
- 모델: top
- 결과 둘 곳: 비공개 seoks-ledger `reports/deep/verdict-{v}.md` + 허브 `core/signal/hq/inbox/`에 편지(급함: 즉시, 내용은 편수와 결론만)
- 할 일: 허브 `core/reports/DEEP.md` 3절 기준을 고치지 않고 그대로 대어 계속·고침·멈춤을 정한다. 숫자는 비공개 장부 `reports/deep/score.json`. 끝나면 석스님께 결론 한 줄과 들어간 토큰을 텔레그램 한 장(`core/notify/out/`)으로 알린다.
""")
            mark(ledger, v, t)


def mark(ledger, k, t):
    s = C.jload(d_(ledger, 'sent.json'), {})
    s[k] = t.isoformat(timespec='minutes')
    C.jsave(d_(ledger, 'sent.json'), s)


def prune(ledger, q, t):
    """고르지 않은 원문 글은 7일, 읽은 것은 30일 뒤 지운다(드라이브 원본은 그대로)."""
    for p in glob.glob(d_(ledger, 'src', '*.gz')):
        cid = os.path.basename(p)[:-7]
        off = (q['items'].get(cid) or {}).get('offered') or START
        keep = 30 if get_card(ledger, cid) else 7
        if off < (t - dt.timedelta(days=keep)).strftime('%Y-%m-%d'):
            os.remove(p)
            if keep == 7:
                q['items'].pop(cid, None)


def active(ledger):
    """B 몫으로 돌고 있으면 True — 서버의 하루 고르기(daily10)는 글로벌 폴더를 건드리지 않는다. 사흘 넘게 안 돌면 서버가 다시 맡는다."""
    ds = sorted(C.jload(d_(ledger, 'queue.json'), {}).get('days', {}))
    return bool(ds) and ds[-1] >= (now() - dt.timedelta(days=3)).strftime('%Y-%m-%d')


def due(ledger, t):
    q = queue(ledger)
    if t.strftime('%Y-%m-%d') not in q['days'] and t.strftime('%H:%M') >= OFFER_FROM or bulk_asked(q) or bulk_late(ledger, q, t):
        return True
    if [d for d in overdue(ledger, q, t) if not busy(d)] or pair_todo(ledger, t):
        return True
    return t.strftime('%H:%M') >= '23:00' or (t.weekday() == 6 and t.hour >= 10)


def tick(a):
    t, L = now(), a.ledger
    q = queue(L)
    try:
        for day in overdue(L, q, t):
            if not busy(day):
                fallback(L, q, day, t)
        if t.strftime('%Y-%m-%d') not in q['days'] and (t.strftime('%H:%M') >= OFFER_FROM or a.force):
            offer(L, q, t)
        bulk_check(L, q, t)
        if name := bulk_asked(q):
            bulk(L, q, t, name)
    finally:
        prune(L, q, t)
        C.jsave(d_(L, 'queue.json'), q)
    for cid in pair_todo(L, t):
        pair(L, cid)
    s = score(L, t)
    weekly(L, t)
    print(f"깊이 읽기 — 읽은 날 {s['days']['b']}/{s['days']['all']} · {s['n_read']}편")


# ───────────── 계정 B가 쓰는 것 ─────────────
def stamp(ledger, cid, plain):
    """카드를 검사하고, 통과한 내용의 지문을 카드에 남긴다. 고르는 쪽은 지문이 맞는 카드만 쓴다"""
    c, txt = get_card(ledger, cid), src_text(ledger, cid)
    if not isinstance(c, dict) or not txt:
        return ['카드나 원문 글이 없음']
    if c.get('id') != cid:
        return [f'카드의 id가 {cid}와 다름']
    e = problems(c, txt, plain)
    if not e and not ('seal' in (c.get('check') or {}) and C.sealed(c)):
        C.jsave(C.card_path(ledger, cid), C.verify(c, txt))
    return e


def problems(c, txt, plain=False):
    """카드가 약속한 모양인지. 빈 목록이면 통과."""
    e = []
    dp = c.get('deep') if isinstance(c.get('deep'), dict) else {}
    c = C.verify(json.loads(json.dumps(c)), txt)
    ids = {n.get('id') for n in c['nums']}
    if c['check']['nums_dropped']:
        e.append(f"원문에서 못 찾은 숫자: {c['check']['nums_dropped']} — 원문 표기대로 고치거나 뺀다")
    if not c['check']['ok']:
        e.append('확인된 숫자가 3개보다 적거나 thesis가 없음')
    for k in ('flow', 'us_take', 'assumptions', 'counter', 'tickers', 'tags', 'stance', 'vs_consensus'):
        if k not in c:
            e.append(f'카드 칸 빠짐: {k}')
    if c.get('reader') != 'claude-b':
        e.append('reader는 "claude-b"')
    if plain:                                          # 밀린 것을 한꺼번에 읽은 보통 카드
        return e + (['deep 칸은 쓰지 않는다'] if dp else [])
    if len(str(dp.get('baseline') or '')) < 40:
        e.append('deep.baseline: 첫 쪽만 읽고 알게 된 것을 두세 문장으로')
    for k in ('new', 'missed', 'against', 'delta', 'predict'):
        if not isinstance(dp.get(k), list):
            e.append(f'deep.{k}: 목록이어야 함(없으면 빈 목록과 deep.none에 이유)')
        elif not dp[k] and not (dp.get('none') or {}).get(k):
            e.append(f'deep.{k}: 비었으면 deep.none.{k}에 이유 한 줄')
    for x in dp.get('new') or []:
        if not [n for n in x.get('nums') or [] if n in ids]:
            e.append(f"deep.new '{str(x.get('what'))[:20]}': 받치는 숫자 id가 없음")
    for x in dp.get('delta') or []:
        if not all(x.get(k) for k in ('app', 'target', 'before', 'after')):
            e.append('deep.delta: app·target·before·after 모두 필요')
        if TRADE.search(str(x.get('after'))):
            e.append(f"deep.delta '{x.get('target')}': 사고파는 결론은 협의체 몫 — 재료로 고쳐 쓴다")
    for x in dp.get('predict') or []:
        if not (x.get('id') and x.get('by') in ('report', 'b') and x.get('what') and x.get('measure') and x.get('yes_if')):
            e.append('deep.predict: id·by(report|b)·what·measure·yes_if 모두 필요')
        if not re.fullmatch(r'20\d\d-\d\d-\d\d', str(x.get('due') or '')):
            e.append(f"deep.predict {x.get('id')}: due는 YYYY-MM-DD")
        if not all(isinstance(x.get(k), (int, float)) and 0 < x[k] < 100 for k in ('p', 'base')):
            e.append(f"deep.predict {x.get('id')}: p(읽은 뒤 확률)·base(리포트를 안 읽었다면 볼 확률)는 1~99")
    return e


def cmd_list(a):
    q = queue(a.ledger)
    if a.part:
        name, _, n = a.part.rpartition('-')
        return show(a.ledger, q, ((q.get('bulk', {}).get(name) or {}).get('parts', {}).get(n) or {}).get('left', []))
    day = a.date or (sorted(q['days'])[-1] if q['days'] else None)
    if not day or day not in q['days']:
        print('넘긴 후보 없음'); return 1
    if day_file(a.ledger, day):
        print(f'{day}은 이미 끝남 — 할 일 없음'); return 1
    return show(a.ledger, q, q['days'][day]['cands'])


def show(ledger, q, ids):
    for cid in ids:
        r = q['items'][cid]
        print(f"{cid} · {r['broker']} · {r['title']} · {r['pages']}쪽 · {r.get('chars')}자 · {','.join(r['tickers'])}" + (' · 이미 카드 있음' if get_card(ledger, cid) else ''))
        print('   ' + re.sub(r'\s+', ' ', (src_text(ledger, cid) or '')[:700]))
    return 0 if ids else 1


def cmd_close(a):
    q, t = queue(a.ledger), now()
    day = a.date or sorted(q['days'])[-1]
    ids = [x for x in a.read.split(',') if x]
    if day_file(a.ledger, day):
        print(f'{day}은 이미 끝남'); return 1
    if len(ids) != len(set(ids)):
        print('같은 id를 두 번 적음'); return 1
    if len(ids) > READ_MAX or (len(ids) < READ_MIN and not a.note):
        print(f'편수 {len(ids)} — {READ_MIN}~{READ_MAX}편. 읽을 만한 것이 없었으면 --note에 이유'); return 1
    tk = json.loads(a.tokens or '{}')
    for cid in ids:
        e = stamp(a.ledger, cid, False)
        if cid not in q['days'][day]['cands']:
            e.append('오늘 후보가 아님')
        if (tk.get(cid) or {}).get('how') not in ('실측', '문맥차', '어림') or not (tk.get(cid) or {}).get('total'):
            e.append('tokens에 {"<id>": {"total": 숫자, "how": "실측|문맥차|어림"}} 필요')
        if e:
            print(cid, *e, sep='\n  '); return 1
    close_day(a.ledger, day, ids, 'B', tk, a.note, t)
    print(f'{day} 끝 — {len(ids)}편'); return 0


def cmd_find(a):
    n = 0
    for _, cid in b_cards(a.ledger)[::-1]:
        c = get_card(a.ledger, cid)
        if a.ids and not set(a.ids) & set(c.get('tickers') or []):
            continue
        n += 1
        dp = c['deep']
        print(f"[{cid}] {c.get('broker')} {c.get('date')} — {c.get('thesis')}")
        for k, name, f in (('new', '새로 안 것', 'what'), ('missed', '시장이 놓친 변화', 'change'), ('against', '반대 근거', 'what')):
            for x in dp.get(k) or []:
                print(f"   {name}: {x.get(f)}")
        for x in dp.get('delta') or []:
            print(f"   달라지는 점({x['app']}·{x['target']}): {x['before']} → {x['after']}")
        if n >= 6:
            break
    if not n:
        print('없음')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['tick', 'check-due', 'list', 'first', 'text', 'check', 'close', 'find', 'used', 'score'])
    ap.add_argument('ids', nargs='*')
    ap.add_argument('--ledger', required=True)
    for k in ('date', 'read', 'tokens', 'note', 'app', 'where', 'changed', 'part'):
        ap.add_argument('--' + k, default='')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'tick':
        return tick(a)
    if a.cmd == 'check-due':
        return 1 if due(a.ledger, now()) else 0
    if a.cmd == 'list':
        return cmd_list(a)
    if a.cmd in ('first', 'text'):
        s = src_text(a.ledger, a.ids[0])
        if not s:
            print('원문 글 없음'); return 1
        print(s if a.cmd == 'text' else s.split('[p 2]')[0]); return 0
    if a.cmd == 'check':
        e = stamp(a.ledger, a.ids[0], bool((queue(a.ledger)['items'].get(a.ids[0]) or {}).get('bulk')))
        print('\n'.join(e) or '통과'); return 1 if e else 0
    if a.cmd == 'close':
        return cmd_close(a)
    if a.cmd == 'find':
        return cmd_find(a)
    if a.cmd == 'used':
        if not (a.ids and a.app and a.where and a.changed):
            print('id --app --where --changed 모두 필요'); return 1
        os.makedirs(d_(a.ledger), exist_ok=True)
        with open(d_(a.ledger, 'used.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps({'at': now().isoformat(timespec='minutes'), 'id': a.ids[0], 'app': a.app, 'where': a.where, 'changed': a.changed}, ensure_ascii=False) + '\n')
        return 0
    s = score(a.ledger, now())
    print(json.dumps({k: v for k, v in s.items() if k != 'rows'}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    sys.exit(main())
