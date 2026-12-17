#!/usr/bin/env python3
"""한경 프리미엄 — 피클 수집본을 news-data에 합친다 (2026-12-14 석스님 "잘 가져오면 앞으로 한경은 피클이 전담").

길: 피클(예약 17:40·22:20 KST)이 드라이브 `AI/원장 보관/뉴스/한경/hk_<YYYYMMDD>_<HHMM>.json`에 올림
  → 이 스크립트(서버 hk-pickle-pull 17:52·18:02·22:32·22:47)가 검사 → 통과하면
    news-data `data/raw/<날짜>/hankyung_evening.json`에 주소 기준으로 합치고 `pc_collect_status.json`의 `hk_passes`에 시각을 넣는다.
  → 집 컴퓨터 예약(18:07·19:07, B 예비 18:37·19:37)은 17:00 뒤 hk_passes가 있으면 한경을 건너뛴다(예비 길로 남음).
검사에 떨어지면 hk_passes를 넣지 않고(집 컴퓨터가 그대로 모음) 허브 `core/signal/hq/inbox/`에 '이상' 편지 — 전략실이 피클에게 구체 지시를 다시 낸다.
규칙 원본 `core/hk/README.md`. 유료 본문은 옮기지 않는다(요약만). 드라이브는 rclone 원격 seoks-drive:를 폴더 ID로 연다. 지우기 없음.

  python3 core/hk/pickle_pull.py run --nd <news-data 폴더> [--date 2026-12-15]
  python3 core/hk/pickle_pull.py check-file <내려받은 json>          # 검사만(시험용)
"""
import datetime as dt, json, os, re, subprocess, sys, tempfile

KST = dt.timezone(dt.timedelta(hours=9))
FOLDER_ID = os.environ.get('HK_PICKLE_FOLDER_ID', '1YxrPucdPRnLU6ClbjFKO6rzV4ZQZtQRo')  # AI/원장 보관/뉴스/한경
REMOTE = 'seoks-drive:'
RC = ['--drive-root-folder-id', FOLDER_ID, '--low-level-retries', '10', '--retries', '2', '--timeout', '60s', '--tpslimit', '4']
HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MIN_LIST, MIN_READ, MIN_SUM, MAX_SUM = 10, 3, 30, 700


def now():
    return dt.datetime.now(KST)


def rclone(args, timeout=120):
    r = subprocess.run(['rclone'] + args + RC, capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise RuntimeError(f'rclone rc={r.returncode}: {r.stderr.strip()[-300:]}')
    return r.stdout


def jload(p, default):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def jdump(o, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
        f.write('\n')


def norm_url(u):
    u = (u or '').strip().split('?')[0].split('#')[0].rstrip('/')
    m = re.search(r'hankyung\.com/(?:article/)?([0-9]{8,}[a-z]?)', u)
    return f'https://www.hankyung.com/article/{m.group(1)}' if m else u


def fix_time(t, day):
    """'12-14 20:02'·'20:02'·'2026-12-14 20:02' → '2026-12-14 20:02'."""
    t = (t or '').strip()
    if re.fullmatch(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}', t):
        return t
    m = re.fullmatch(r'(\d{1,2})-(\d{1,2}) (\d{1,2}):(\d{2})', t)
    if m:
        return f'{day[:4]}-{int(m[1]):02d}-{int(m[2]):02d} {int(m[3]):02d}:{m[4]}'
    m = re.fullmatch(r'(\d{1,2}):(\d{2})', t)
    if m:
        return f'{day} {int(m[1]):02d}:{m[2]}'
    return t


def tick(v):
    """['삼성전자'] 꼴로 — 피클이 [{"name","code"}]로 줘도 이름만(집 컴퓨터 판과 같은 모양)."""
    out = []
    for t in v or []:
        t = (t.get('name') or t.get('code') or '') if isinstance(t, dict) else str(t)
        if t.strip() and t.strip() not in out:
            out.append(t.strip())
    return out


def no_digit_ok(a):
    """숫자 없는 요약이 정상인 기사인가 — 한경 자체 AI 요약(hk_ai_summary)에도 숫자가 없으면 의견·해설·경고 기사(12/17 Fed 부의장 경고 기사).
    한경 요약엔 숫자가 있는데 피클 요약에 없으면 피클이 숫자를 버린 것이라 탈락 그대로(README 3절)."""
    h = (a.get('hk_ai_summary') or '').strip()
    return bool(h) and not re.search(r'\d', h)


def skip_urls(doc):
    """합칠 때 뺄 기사 주소 — 숫자 없는 게 정상인 읽은 기사(목록 줄도 같이 뺌)."""
    return {norm_url(a.get('url')) for a in (doc or {}).get('articles') or []
            if not re.search(r'\d', (a.get('summary') or '')) and no_digit_ok(a)}


def judge(doc, day):
    """(통과, 이유 목록). 숫자 기준은 README 3절."""
    why = []
    if not isinstance(doc, dict):
        return False, ['JSON이 객체가 아님']
    if doc.get('login') != 'ok':
        why.append(f"로그인 상태 {doc.get('login')!r}(ok가 아님)")
    lst, arts = doc.get('list') or [], doc.get('articles') or []
    if len(lst) < MIN_LIST:
        why.append(f'목록 {len(lst)}건(최소 {MIN_LIST})')
    skip = skip_urls(doc)
    if len(arts) - len(skip) < MIN_READ:
        why.append(f'읽은 기사 {len(arts)}건(숫자 없는 의견 기사 {len(skip)}건 빼면 {len(arts) - len(skip)}, 최소 {MIN_READ})')
    for i, a in enumerate(arts, 1):
        s = (a.get('summary') or '').strip()
        if 'hankyung.com' not in (a.get('url') or ''):
            why.append(f'읽은 기사 {i}: 주소가 한경이 아님')
        if len(s) < MIN_SUM:
            why.append(f'읽은 기사 {i}: 요약이 너무 짧음({len(s)}자)')
        if len(s) > MAX_SUM:
            why.append(f'읽은 기사 {i}: 요약이 {len(s)}자 — 본문을 옮긴 것으로 보임')
        if not re.search(r'\d', s) and not no_digit_ok(a):
            why.append(f'읽은 기사 {i}: 요약에 숫자가 없음(한경 요약엔 숫자 있음 — 피클이 버림)')
    for i, a in enumerate(lst, 1):
        if 'hankyung.com' not in (a.get('url') or ''):
            why.append(f'목록 {i}: 주소가 한경이 아님')
            break
    if str(doc.get('date', '')) not in (day, ''):
        why.append(f"날짜 {doc.get('date')} ≠ {day}")
    return not why, why


def merge(nd, day, doc, fname, hm):
    base = os.path.join(nd, 'data', 'raw', day)
    hp, sp = os.path.join(base, 'hankyung_evening.json'), os.path.join(base, 'pc_collect_status.json')
    cur = jload(hp, {'date': day, 'articles': []})
    by = {norm_url(a.get('url')): a for a in cur.get('articles', [])}
    added = 0
    skip = skip_urls(doc)  # 숫자 없는 의견 기사는 싣지 않는다(아침 소화 재료는 숫자 있는 기사만)
    read = {u: a for a in doc.get('articles') or [] if (u := norm_url(a.get('url'))) not in skip}
    for a in doc.get('list') or []:
        u = norm_url(a.get('url'))
        if u in skip:
            continue
        r = read.get(u, {})
        summ = (r.get('summary') or a.get('hk_ai_summary') or r.get('hk_ai_summary') or '').strip()
        if not summ:
            continue  # 요약 없는 목록 줄은 싣지 않는다(아침 소화가 빈 요약을 못 씀) — 목록 전체는 드라이브 원본에 남음
        new = {'time': fix_time(r.get('time') or a.get('time'), day), 'title': (r.get('title') or a.get('title') or '').strip(),
               'url': u, 'summary': summ, 'tickers': tick(r.get('tickers')), 'by': 'pickle'}
        old = by.get(u)
        if old is None:
            added += 1
            by[u] = new
        elif len(summ) > len(old.get('summary') or '') or cur.get('note'):
            by[u] = dict(old, **new)
    for u, r in read.items():  # 목록에 없는 읽은 기사
        if u not in by and (r.get('summary') or '').strip():
            added += 1
            by[u] = {'time': fix_time(r.get('time'), day), 'title': r.get('title', ''), 'url': u,
                     'summary': r['summary'].strip(), 'tickers': tick(r.get('tickers')), 'by': 'pickle'}
    arts = sorted(by.values(), key=lambda a: a.get('time') or '', reverse=True)
    cur.update({'date': day, 'collected': hm, 'articles': arts})
    cur.pop('note', None)  # 로그인된 수집본으로 바꿨으니 '공개 부분' 표시를 걷는다(PC_COLLECT 0-2절 규칙과 같음)
    cur['sources'] = sorted(set(cur.get('sources', ['pc'])) | {'pickle'})
    jdump(cur, hp)
    st = jload(sp, {'date': day, 'runs': [], 'x_passes': [], 'hk_passes': [], 'notified': []})
    st.setdefault('runs', []).append({'time': hm, 'x': 'grok', 'hk': 'ok', 'note': f'피클 {fname} — 목록 {len(doc.get("list") or [])}·읽음 {len(doc.get("articles") or [])}·새로 {added}' + (f'·숫자 없는 의견 기사 {len(skip)}건 뺌' if skip else '')})
    st.setdefault('hk_passes', []).append(hm)
    st.setdefault('pickle_files', []).append(fname)
    jdump(st, sp)
    return added, len(arts)


def mark_seen(nd, day, fname, why):
    sp = os.path.join(nd, 'data', 'raw', day, 'pc_collect_status.json')
    st = jload(sp, {'date': day, 'runs': [], 'x_passes': [], 'hk_passes': [], 'notified': []})
    st.setdefault('runs', []).append({'time': now().strftime('%H:%M'), 'x': 'grok', 'hk': 'pickle-bad', 'note': f'피클 {fname} 검사 탈락: ' + '; '.join(why[:4])})
    st.setdefault('pickle_files', []).append(fname)
    jdump(st, sp)


def letter(day, fname, why):
    t = now()
    p = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', f"{t:%Y%m%d-%H%M}-hk-피클수집-이상.md")
    body = (f"# 한경 피클 수집 이상 — {fname}\n- 보낸 곳: 서버 hk-pickle-pull\n- 받는 곳: hq\n- 급함: 즉시\n- 종류: 막힘\n\n"
            f"## 무엇\n피클이 올린 `{fname}`이 검사에 떨어져 news-data에 합치지 않았다. 집 컴퓨터 예약이 그대로 한경을 모은다(hk_passes 안 넣음).\n\n"
            "## 이유\n" + ''.join(f'- {w}\n' for w in why[:12]) +
            "\n## 전략실 할 일(core/hk/README.md 4절)\n"
            "1. 첫 이상이면: 이유를 짚어 피클에게 구체 지시를 다시 보낸다(seoks-ledger command/pickle, 지메일 [지휘:pickle]). 로그인 풀림이면 석스님께 '피클 볼트에 한경 로그인' 한 줄.\n"
            "2. 같은 이유로 두 번째면: 피클 위임을 멈추고(피클에 중지 편지, 이 작업 enabled false) 한경은 전략실·집 컴퓨터 길이 맡는다.\n")
    with open(p, 'w', encoding='utf-8') as f:
        f.write(body)
    return p


def run(nd, day=None):
    day = day or now().strftime('%Y-%m-%d')
    st = jload(os.path.join(nd, 'data', 'raw', day, 'pc_collect_status.json'), {})
    seen = set(st.get('pickle_files', []))
    names = [n.strip() for n in rclone(['lsf', REMOTE, '--files-only', '--include', f"hk_{day.replace('-', '')}_*.json"]).splitlines() if n.strip()]
    todo = sorted(n for n in names if n not in seen)
    if not todo:
        print(f'{day}: 새 피클 파일 없음(드라이브 {len(names)}개, 합친 것 {len(seen)}개)')
        return 0
    bad = 0
    with tempfile.TemporaryDirectory() as td:
        for n in todo:
            p = os.path.join(td, n)
            rclone(['copyto', REMOTE + n, p])
            doc = jload(p, None)
            ok, why = judge(doc, day) if doc is not None else (False, ['JSON을 읽을 수 없음'])
            hm = (re.search(r'_(\d{2})(\d{2})\.json$', n) or [None, now().strftime('%H'), now().strftime('%M')])
            hm = f'{hm[1]}:{hm[2]}'
            if ok:
                added, total = merge(nd, day, doc, n, hm)
                sk = skip_urls(doc)
                print(f'{n}: 합침 — 새로 {added}건, 그날 한경 {total}건' + (f'(숫자 없는 의견 기사 {len(sk)}건 뺌)' if sk else ''))
            else:
                bad += 1
                mark_seen(nd, day, n, why)
                print(f'{n}: 검사 탈락 → hq 편지 {letter(day, n, why)}')
                for w in why:
                    print('  -', w)
    return 3 if bad else 0


if __name__ == '__main__':
    A = sys.argv[1:]
    if A[:1] == ['check-file']:
        d = jload(A[1], None)
        ok, why = judge(d, (d or {}).get('date', ''))
        print('통과' if ok else '탈락', *why, sep='\n- ')
        sys.exit(0 if ok else 3)
    if A[:1] == ['run']:
        nd = A[A.index('--nd') + 1] if '--nd' in A else sys.exit('--nd <news-data 폴더>가 필요하다')
        sys.exit(run(nd, A[A.index('--date') + 1] if '--date' in A else None))
    sys.exit(__doc__)
