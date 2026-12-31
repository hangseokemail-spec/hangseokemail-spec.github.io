#!/usr/bin/env python3
"""가판대 카드 문구 자동 반영·요약 빠짐 되묻기 (O-hq-카드요약자동, 2026-12-05 선생님
"애들이 뭐든 발행할때 요약본 제대로 보내라고 해서 가판대 올라올때 설명 자동으로 들어가게 해줘").

서버 작업 `card-sync`(core/runner/jobs.json)가 돌린다. Claude 토큰을 쓰지 않는다.

  card_sync.py run   [--dry]   편지 → projects.json 반영 + 카드 칸 없는 등록·업데이트 편지에 되묻기
  card_sync.py check [--dry]   호가 있는 앱(Paper·SEOKONOMY·Nova·Bridge·13F) 최신 호 요약 빠짐 → 그 앱에 되묻기
  card_sync.py idle            run 할 일이 없으면 0(skip_if용), 있으면 1

편지 안 '가판대 카드' 칸 (규칙 원본 core/signal/README.md 2-1절):
  - 카드 굵은 줄: …   (→ source.title)      옛 이름 '굵은 한 줄'·'굵은 줄'도 읽음
  - 카드 작은 줄: …   (→ source.label)      옛 이름 '작은 줄'
  - 카드 요약: …      (→ source.summary)
  - 한 줄 소개: …     (→ desc)
  - 카드 문구: 그대로  (바꿀 것 없음 — 되묻지 않음)
"""
import argparse, datetime as dt, json, os, re, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SIG = ROOT / 'core' / 'signal'
INBOXES = [SIG / 'hq' / 'inbox', SIG / 'game' / 'inbox', SIG / 'kids' / 'inbox']  # 12/24부터 게임 개발팀(game)·아이 앱 개발팀(kids) 편지함으로도 온다
STATE = SIG / 'card_sync.json'
PROJ = ROOT / 'projects.json'
KST = dt.timezone(dt.timedelta(hours=9))
SITE = os.environ.get('CARD_SYNC_SITE', 'https://seoks.app')

# 신호줄 폴더 이름 → projects.json id (같으면 생략)
FOLDER2PROJ = {'city-monster': 'hunter', 'maeul': 'mongle'}
# 호가 있는 앱: projects.json id → 되묻는 신호줄 폴더
ISSUE_APPS = {'news': 'paper', 'seokonomy': 'paper', 'nova': 'nova', 'bridge': 'bridge', 'guru13f': 'guru13f'}

FIELDS = [  # (편지 낱말들, 놓을 곳)
    (('카드 굵은 줄', '굵은 한 줄', '굵은 줄', '카드 굵은 한 줄'), 'title'),
    (('카드 작은 줄', '작은 줄'), 'label'),
    (('카드 요약',), 'summary'),
    (('한 줄 소개(desc)', '한 줄 소개', '카드 소개'), 'desc'),
]
KEEP = re.compile(r'카드\s*(문구|요약)[^\n:：]*[:：]?\s*(은|는)?\s*(그대로|변경 없음|바꿀 것 없음)')
NEEDS_CARD = re.compile(r'등록|업데이트|출시|새 ?판|리빌딩|발행|v\d+(\.\d+)+')
NOT_RELEASE = re.compile(r'서버|설치|반영 ?끝|요청|막힘|회신|점검|확인')
ASK_GAP_H = 12  # 같은 앱에 되묻기는 12시간에 한 번
LIMIT = {'title': 30, 'label': 30, 'summary': 110, 'desc': 70}


def now():
    return dt.datetime.now(KST)


# 볼 것 없던 편지(카드도 되묻기도 없음)는 서버에만 적는다 — 허브 장부에 적으면 편지가 올 때마다 커밋이 하나씩 생긴다(12/22, 3일에 202번).
# 서버 기록이 사라져도 그 편지를 다시 읽고 다시 '볼 것 없음'이 될 뿐이라 안전하다. 카드·되묻기 기록은 카드와 같은 커밋으로 허브에.
NOOP = ('앱 편지 아님', '카드 칸 없음(그대로·해당 없음)', '가판대 카드 없는 앱·호 있는 앱')
SKIP = Path(os.environ.get('RUNNER_ROOT', '/srv/seoks')) / 'state' / 'card_sync_skip.json'
WINDOW_D = 7   # 이보다 오래된 편지는 다시 보지 않음. 예전엔 장부만 400장에서 잘리고 since는 그대로라 500장이 늘 '새 편지'였다


def load_state():
    try:
        st = json.loads(STATE.read_text(encoding='utf-8'))
    except Exception:
        # 처음: 지금 이후 편지만(옛 편지로 사람이 고친 카드를 덮지 않게)
        st = {'since': now().strftime('%Y%m%d-%H%M'), 'done': {}, 'asked': {}}
    st['since'] = max(st['since'], (now() - dt.timedelta(days=WINDOW_D)).strftime('%Y%m%d-%H%M'))
    try:
        for n in json.loads(SKIP.read_text(encoding='utf-8')):
            st['done'].setdefault(n, NOOP[0])
    except Exception:
        pass
    return st


def _kept(st):
    """허브에 남길 기록 — 창 안의 카드·되묻기만(편지 이름은 시각으로 시작해 since와 바로 견준다)."""
    return ({k: v for k, v in sorted(st.get('done', {}).items()) if k >= st['since'] and v not in NOOP},
            dict(sorted(st.get('asked', {}).items(), key=lambda x: x[1])[-400:]))


def save_state(st):
    if SKIP.parent.is_dir():
        SKIP.write_text(json.dumps(sorted(k for k, v in st['done'].items() if v in NOOP and k >= st['since']), ensure_ascii=False), encoding='utf-8')
    done, asked = _kept(st)
    try:
        old = json.loads(STATE.read_text(encoding='utf-8'))
        if _kept({**old, 'since': st['since']}) == (done, asked) and (SKIP.parent.is_dir() or done == old.get('done')):
            return   # 허브에 남길 것이 그대로 — 쓰지 않음(커밋 없음)
    except Exception:
        pass
    st['done'], st['asked'] = done, asked
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def folders():
    return sorted((p.name for p in SIG.iterdir() if p.is_dir() and (p / 'inbox').is_dir() and p.name not in ('hq', 'game', 'kids')),
                  key=len, reverse=True)


def letters(st):
    out = []
    for d in [x for b in INBOXES for x in (b, b / 'done')]:
        if not d.is_dir():
            continue
        for f in d.glob('*.md'):
            m = re.match(r'(\d{8}-\d{4})-', f.name)
            if not m or m.group(1) < st['since'] or f.name in st['done']:
                continue
            out.append((f.name, f))
    return sorted(out)


def sender(fname, text, fl):
    rest = fname[14:]
    for name in fl:  # 긴 이름부터(city-monster)
        if rest.startswith(name + '-'):
            return name
    m = re.search(r'보낸 곳\s*[:：]\s*([^\n]+)', text)
    if m:
        v = m.group(1)
        for name in fl:
            if re.search(r'(^|[\s(（])' + re.escape(name) + r'($|[\s)）,·])', v):
                return name
    return None


def clean(v):
    v = v.strip().strip('`').strip()
    if len(v) >= 2 and v[0] in '"“\'‘' and v[-1] in '"”\'’':
        v = v[1:-1].strip()
    return re.sub(r'\s+', ' ', v)


def parse(text):
    got = {}
    for line in text.splitlines():
        s = re.sub(r'^[\s>*\-•\d.]+', '', line).replace('**', '')
        for names, key in FIELDS:
            for n in names:
                m = re.match(re.escape(n) + r'\s*[:：]\s*(.+)$', s)
                if m and key not in got:  # 한 편지에 두 번 나오면 앞의 것(같은 문구 세트가 되풀이되는 편지가 많음)
                    v = clean(m.group(1))
                    if v and v not in ('그대로', '없음', '-'):
                        got[key] = v
                    break
    return got


def problems(got):
    bad = []
    for k, v in got.items():
        if len(v) > LIMIT[k]:
            bad.append(f'{k} {len(v)}자(한도 {LIMIT[k]})')
    s = got.get('summary', '')
    if s and (s.endswith('…') or s.endswith('...')):
        bad.append('요약이 말줄임표로 끝남')
    if s and re.search(r'를 다룹니다|을 다룹니다|내용이 들어 있', s):
        bad.append("요약에 '~를 다룹니다'류 문장")
    return bad


def letter(folder, title, body, urgent=False):
    ts = now().strftime('%Y%m%d-%H%M')
    d = SIG / folder / 'inbox'
    d.mkdir(parents=True, exist_ok=True)
    f = d / f'{ts}-hq-{title}.md'
    f.write_text(body.replace('{URG}', '즉시' if urgent else '다음 정기'), encoding='utf-8')
    return f.relative_to(ROOT)


ASK = """# 가판대 카드 문구를 보내 주세요 (자동 — 서버 card-sync)

- 보낸 곳: hq (서버 card-sync)
- 받는 곳: {folder}
- 급함: {URG}
- 할 일: {why} 아래 '가판대 카드' 칸을 채워 hq로 편지 한 장만 다시 보내 주세요. 받으면 서버가 몇 분 안에 가판대(seoks.app)에 그대로 올립니다.
- 읽을 파일: core/signal/README.md 2-1절
- 마감: 없음
- 회신 받을 곳: core/signal/hq/inbox/

받은 편지: {src}

```
## 가판대 카드
- 카드 굵은 줄: (한 줄, 30자 안 — 숫자·규모 위주, 예 '15곡 · 곡마다 레벨 1~10')
- 카드 작은 줄: (한 줄, 30자 안 — 어디서·어떻게, 예 '휴대폰으로 바로 · 둘이서는 태블릿')
- 카드 요약: (핵심을 완결된 한 문장, 80자 안팎 — 제목 되풀이·말줄임표·'~를 다룹니다' 금지. 아이 앱·Nova는 해요체, 나머지 한다체)
- 한 줄 소개: (앱이 무엇인지, 40자 안)
```
바뀐 게 없으면 `카드 문구: 그대로` 한 줄만 써도 됩니다.
"""


def run(dry=False):
    st = load_state()
    fl = folders()
    proj = json.loads(PROJ.read_text(encoding='utf-8'))
    byid = {p['id']: p for p in proj['projects']}
    changed, log = False, []
    batch = letters(st)
    has_card = set()  # 이번에 카드 칸을 보낸 앱(그 앱의 다른 편지는 되묻지 않음)
    for fname, f in batch:
        t = f.read_text(encoding='utf-8', errors='replace')
        a = sender(fname, t, fl)
        if a and (parse(t) or KEEP.search(t)):
            has_card.add(a)
    for fname, f in batch:
        text = f.read_text(encoding='utf-8', errors='replace')
        app = sender(fname, text, fl)
        if not app:
            st['done'][fname] = '앱 편지 아님'
            continue
        pid = FOLDER2PROJ.get(app, app)
        p = byid.get(pid)
        got = parse(text)
        title = fname[14:] + ' ' + next((l for l in text.splitlines() if l.startswith('#')), '')
        if not got:
            if KEEP.search(text) or not NEEDS_CARD.search(title) or NOT_RELEASE.search(title):
                st['done'][fname] = '카드 칸 없음(그대로·해당 없음)'
                continue
            if p is None or pid in ISSUE_APPS:
                st['done'][fname] = '가판대 카드 없는 앱·호 있는 앱'
                continue
            if app in has_card or (st['asked'].get('app:' + app, '') > (now() - dt.timedelta(hours=ASK_GAP_H)).strftime('%Y-%m-%d %H:%M')):
                st['done'][fname] = '카드 칸 없음(같은 앱 다른 편지에 있음·최근 되물음)'
                continue
            why = '등록·업데이트 편지에 가판대 카드 칸이 없습니다(2026-12-05 선생님 결정 — 발행·업데이트 때마다 요약 필수).'
            src = f.relative_to(ROOT)
            if not dry:
                letter(app, '카드요약-요청', ASK.format(folder=app, why=why, src=src, URG='{URG}'))
            st['done'][fname] = '되물음(카드 칸 없음)'
            st['asked']['app:' + app] = now().strftime('%Y-%m-%d %H:%M')
            log.append(f'{fname}: 카드 칸 없음 → {app}에 되물음')
            continue
        if p is None:
            st['done'][fname] = f'projects.json에 {pid} 없음(등록 전 — 본부 등록 때 씀)'
            log.append(f'{fname}: {pid} 아직 미등록 — 건너뜀')
            continue
        if pid in ISSUE_APPS:
            got.pop('summary', None)  # 호 요약은 앱 자료의 summary 칸이 원본
            got.pop('title', None)
        bad = problems(got)
        if bad:
            if not dry:
                letter(app, '카드문구-고쳐주세요', ASK.format(folder=app, why='카드 문구가 규칙에 맞지 않습니다: ' + ', '.join(bad) + '.', src=f.relative_to(ROOT), URG='{URG}'))
            st['done'][fname] = '되물음(규칙 위반: ' + ', '.join(bad) + ')'
            log.append(f'{fname}: 규칙 위반 {bad} → 되물음')
            continue
        src = p.setdefault('source', {})
        diff = []
        for k, v in got.items():
            if k == 'desc':
                if p.get('desc') != v:
                    p['desc'] = v; diff.append('desc')
            elif src.get(k) != v:
                src[k] = v; diff.append(k)
        st['done'][fname] = '반영 ' + (','.join(diff) if diff else '(같음)')
        if diff:
            changed = True
            log.append(f'{fname}: {pid} {",".join(diff)} 반영')
    st['last_run'] = now().strftime('%Y-%m-%d %H:%M')
    if changed and not dry:
        PROJ.write_text(json.dumps(proj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if not dry:
        save_state(st)
    print('\n'.join(log) or '할 일 없음')


def idle():
    st = load_state()
    return 0 if not letters(st) else 1


def fetch(path):
    req = urllib.request.Request(SITE + path, headers={'User-Agent': 'Mozilla/5.0 seoks-card-sync'})
    return json.load(urllib.request.urlopen(req, timeout=20))


def latest_issue(pid, proj):
    """(호 키, 요약, 발행 시각 datetime|None)"""
    s = proj['source']
    if s.get('type') == 'index':
        d = fetch(s['index'])
        items = d[s['list']]
        items = sorted(items, key=lambda x: x.get('date', ''))
        pub_key = s.get('publishAt')
        if pub_key:  # 예약 발행(Nova) — 아직 안 나온 호는 빼기
            items = [x for x in items if not x.get(pub_key) or dt.datetime.fromisoformat(x[pub_key]) <= now()]
        it = items[-1]
        label = re.sub(r'\{(\w+)\}', lambda m: str(it.get(m.group(1), '')), s.get('label', ''))
        when = it.get('publishedAt') or (it.get(pub_key) if pub_key else None)
        return f"{it.get('date')}|{label}", it.get('summary', ''), when
    if s.get('type') == 'hub':
        d = fetch(s['feed'])
        return d.get('key') or d.get('date'), d.get('summary', ''), d.get('publishedAt')
    if s.get('type') == 'guru13f':
        d = fetch(s['stats'])
        info = next((x for x in d if isinstance(x, dict) and x.get('sec') == 'info'), {})
        return (info.get('periods') or [''])[-1], info.get('summary', ''), None
    return None, '', None


ASK_ISSUE = """# 최신 호 요약이 비어 있어요 (자동 — 서버 card-sync)

- 보낸 곳: hq (서버 card-sync)
- 받는 곳: {folder}
- 급함: 다음 정기
- 할 일: {name} {key}의 가판대 카드 요약이 비어 있습니다. 그 호 자료의 `summary` 칸({where})에 핵심을 완결된 한 문장으로 넣어 푸시해 주세요 — 가판대가 바로 읽습니다. 앞으로는 발행 단계 안에서 요약을 꼭 같이 씁니다(2026-12-05 선생님 결정).
- 읽을 파일: tools/GUIDE.md(가판대) 4절 요약 원칙, core/signal/README.md 2-1절
- 마감: 없음
- 회신 받을 곳: core/signal/hq/inbox/
"""
WHERE = {'news': 'news `data/index.json` 그 호 항목', 'seokonomy': 'news `seokonomy/data/index.json` 그 호 항목',
         'nova': 'nova `editions/index.json` 그 호 항목(해요체)', 'bridge': '`core/bridge/hub.json`(publish.py)',
         'guru13f': '`data/stats.json`의 `sec: info` 줄'}


def check(dry=False):
    st = load_state()
    proj = json.loads(PROJ.read_text(encoding='utf-8'))
    try:
        curated = json.loads((ROOT / 'summaries.json').read_text(encoding='utf-8'))
    except Exception:
        curated = {}
    log = []
    for p in proj['projects']:
        pid = p['id']
        if pid not in ISSUE_APPS:
            continue
        try:
            key, summ, when = latest_issue(pid, p)
        except Exception as e:
            log.append(f'{pid}: 읽기 실패 {e}')
            continue
        if not key or summ or (curated.get(pid, {}) or {}).get(key):
            continue
        if when:  # 발행 뒤 90분은 기다림(발행 단계가 요약을 뒤이어 넣는 앱)
            try:
                t = dt.datetime.fromisoformat(str(when).replace('Z', '+00:00'))
                if t.tzinfo is None:
                    t = t.replace(tzinfo=KST)
                if now() - t < dt.timedelta(minutes=90):
                    continue
            except Exception:
                pass
        ak = f'{pid}:{key}'
        if ak in st['asked']:
            continue
        folder = ISSUE_APPS[pid]
        if not dry:
            letter(folder, f'요약빠짐-{pid}', ASK_ISSUE.format(folder=folder, name=p['name'], key=key, where=WHERE[pid]))
        st['asked'][ak] = now().strftime('%Y-%m-%d %H:%M')
        log.append(f'{pid} {key}: 요약 없음 → {folder}에 되물음')
    if not dry:
        save_state(st)
    print('\n'.join(log) or '빠진 요약 없음')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['run', 'check', 'idle'])
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--since', help='처음 장부를 만들 때 이 시각(YYYYMMDD-HHMM) 뒤 편지부터')
    A = ap.parse_args()
    if A.since and not STATE.exists():
        save_state({'since': A.since, 'done': {}, 'asked': {}})
    if A.what == 'idle':
        sys.exit(idle())
    run(A.dry) if A.what == 'run' else check(A.dry)
