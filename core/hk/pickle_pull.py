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


# 숫자 없는 요약이 원래 정상인 기사(의견·해설·인터뷰) — 제목·갈래에 이 말이 있으면 그 기사만 빼고 합친다(12/18 hk-pickle-pull 막힘)
OPINION = re.compile(r'사설|칼럼|시론|기고|에세이|인터뷰|대담|기자수첩|취재수첩|데스크|특파원|논단|포럼|오피니언|여기는|한경의 창|천자|다산|글로벌 view|opinion|column', re.I)
MAX_NODIGIT = 1  # 의견 기사가 아닌데 숫자 없는 요약은 1건까지만 빼고 넘어간다 — 2건 넘으면 피클이 숫자를 버리는 것으로 보고 탈락


def judge(doc, day, drop=None):
    """(통과, 이유 목록). 숫자 기준은 README 3절.
    drop(집합)을 주면 합칠 때 뺄 기사 주소를 채운다 — 요약에 숫자가 없는 의견·해설 기사, 또는 일반 기사 1건까지."""
    why = []
    drop = set() if drop is None else drop
    if not isinstance(doc, dict):
        return False, ['JSON이 객체가 아님']
    if doc.get('login') != 'ok':
        why.append(f"로그인 상태 {doc.get('login')!r}(ok가 아님)")
    lst, arts = doc.get('list') or [], doc.get('articles') or []
    if len(lst) < MIN_LIST:
        why.append(f'목록 {len(lst)}건(최소 {MIN_LIST})')
    if len(arts) < MIN_READ:
        why.append(f'읽은 기사 {len(arts)}건(최소 {MIN_READ})')
    plain = []
    for i, a in enumerate(arts, 1):
        s = (a.get('summary') or '').strip()
        t = (a.get('title') or '').strip()
        if 'hankyung.com' not in (a.get('url') or ''):
            why.append(f'읽은 기사 {i}: 주소가 한경이 아님')
        if len(s) < MIN_SUM:
            why.append(f'읽은 기사 {i}: 요약이 너무 짧음({len(s)}자)')
        if len(s) > MAX_SUM:
            why.append(f'읽은 기사 {i}: 요약이 {len(s)}자 — 본문을 옮긴 것으로 보임')
        if s and not re.search(r'\d', s):
            drop.add(norm_url(a.get('url')))
            kind = ' '.join(str(a.get(k) or '') for k in ('title', 'section', 'kind', 'category'))
            if OPINION.search(kind):
                print(f'  · 읽은 기사 {i} 「{t[:40]}」: 의견·해설이라 숫자 없는 요약 — 그 기사만 빼고 합침')
            else:
                plain.append(f'읽은 기사 {i} 「{t[:40]}」')
    if len(plain) > MAX_NODIGIT:
        why += [f'{x}: 요약에 숫자가 없음' for x in plain] + [f'숫자 없는 요약 {len(plain)}건(의견 기사 빼고, 최대 {MAX_NODIGIT}) — 피클 요약이 숫자를 버리는 것으로 봄']
    else:
        for x in plain:
            print(f'  · {x}: 요약에 숫자가 없음 — 그 기사만 빼고 합침(최대 {MAX_NODIGIT}건)')
    if arts and len(arts) - len(drop) < MIN_READ <= len(arts):
        why.append(f'숫자 있는 읽은 기사 {len(arts) - len(drop)}건(최소 {MIN_READ})')
    for i, a in enumerate(lst, 1):
        if 'hankyung.com' not in (a.get('url') or ''):
            why.append(f'목록 {i}: 주소가 한경이 아님')
            break
    if str(doc.get('date', '')) not in (day, ''):
        why.append(f"날짜 {doc.get('date')} ≠ {day}")
    return not why, why


def merge(nd, day, doc, fname, hm, drop=()):
    base = os.path.join(nd, 'data', 'raw', day)
    hp, sp = os.path.join(base, 'hankyung_evening.json'), os.path.join(base, 'pc_collect_status.json')
    cur = jload(hp, {'date': day, 'articles': []})
    by = {norm_url(a.get('url')): a for a in cur.get('articles', [])}
    added = 0
    read = {norm_url(a.get('url')): a for a in doc.get('articles') or [] if norm_url(a.get('url')) not in drop}  # 숫자 없는 요약은 뺌(목록 줄의 한경 AI 요약은 그대로)
    for a in doc.get('list') or []:
        u = norm_url(a.get('url'))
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
    st.setdefault('runs', []).append({'time': hm, 'x': 'grok', 'hk': 'ok', 'note': f'피클 {fname} — 목록 {len(doc.get("list") or [])}·읽음 {len(doc.get("articles") or [])}·새로 {added}' + (f'·숫자 없는 요약 {len(drop)}건 뺌' if drop else '')})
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


def ev(fname, verdict, note):
    """성적 장부 한 줄(12/19 총동원 4번 — 피클 기록 0줄이라 자리 나누기가 눈멀어 있었음). 실패해도 수집은 계속."""
    try:
        import importlib.util as iu
        spec = iu.spec_from_file_location('handoff', os.path.join(HUB, 'core', 'agents', 'handoff.py'))
        H = iu.module_from_spec(spec)
        spec.loader.exec_module(H)
        H.eval_row('pickle', 'hk-' + fname.replace('.json', ''), verdict, None, note)
    except Exception as e:  # noqa: BLE001
        print('성적 장부 못 씀:', type(e).__name__)


def run(nd, day=None):
    """날짜를 안 주면 오늘 + 어제(news-data에 그날 폴더가 있을 때) — 늦게 올라왔거나 앞선 실행이 남기지 못한 파일을 다시 본다."""
    if day:
        return run_day(nd, day)
    t = now()
    rcs = [run_day(nd, d) for d in ((t - dt.timedelta(days=1)).strftime('%Y-%m-%d'), t.strftime('%Y-%m-%d'))
           if d == t.strftime('%Y-%m-%d') or os.path.isdir(os.path.join(nd, 'data', 'raw', d))]
    return max(rcs)


def run_day(nd, day):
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
            drop = set()
            ok, why = judge(doc, day, drop) if doc is not None else (False, ['JSON을 읽을 수 없음'])
            hm = (re.search(r'_(\d{2})(\d{2})\.json$', n) or [None, now().strftime('%H'), now().strftime('%M')])
            hm = f'{hm[1]}:{hm[2]}'
            if ok:
                added, total = merge(nd, day, doc, n, hm, drop)
                print(f'{n}: 합침 — 새로 {added}건, 그날 한경 {total}건')
                ev(n, '채택', f'한경 수집 검사 통과 — 새로 {added}건, 그날 {total}건')
            else:
                bad += 1
                mark_seen(nd, day, n, why)
                print(f'{n}: 검사 탈락 → hq 편지 {letter(day, n, why)}')
                ev(n, '버림', '한경 수집 검사 탈락 — ' + '; '.join(why)[:200])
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
