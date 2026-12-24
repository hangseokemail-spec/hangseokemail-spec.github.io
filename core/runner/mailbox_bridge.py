#!/usr/bin/env python3
"""서버 우편함 다리(mailbox-bridge) — 주문 O-hq-서버우편함(2026-11-29 선생님 "서버 우편함 만들고..").

계정 B 독립 앱(팔도유람 마블·구구탑·블록팡·칠교 …)은 허브에 쓸 권한이 없고 서버(Lightsail 터미널, 사용자 ubuntu)만 쓴다.
그래서 서버 폴더 하나를 우편함으로 두고, 이 작업이 허브 신호줄과 이어 준다(키 없음, 표준 라이브러리만).

  /srv/seoks/mailbox/in/<앱>/*.md    B 앱 → 지휘 본부   → 허브 core/signal/hq/inbox/<YYYYMMDD-HHMM>-<앱>-<제목>.md
                                                         ('받는 곳: game'·'kids'면 core/signal/<game|kids>/inbox/ — routes.json mailbox_to)
                                                         (원본은 in/<앱>/sent/로, '급함: 즉시'면 signal-watch가 수신기를 깨움)
                                                         개인 정보가 의심되면 → seoks-ledger mail/<앱>/in/ (허브에는 경로만 적은 짧은 편지)
                                                         키·비밀번호·토큰으로 보이면 → 옮기지 않고 in/<앱>/held/ + out/<앱>/에 보류 안내
  /srv/seoks/mailbox/out/<앱>/*.md   지휘 본부 → B 앱   ← 허브 core/signal/<앱>/inbox/*.md (routes.json 'via: mailbox' 앱만,
                                                         옮긴 뒤 '처리:' 한 줄을 더해 inbox/done/으로)
                                                         ← seoks-ledger mail/<앱>/out/*.md (비공개 답장, 처음 보는 것만)
                                                         ← 허브 core/signal/<앱>/inbox/*.md 복사만 (routes.json 'mailbox_copy' 앱 — 신호줄은 그대로, 11/29 picker)

명령:
  run   [--dry]   한 번 돈다(실행기 작업 mailbox-bridge의 cmd)
  idle            skip_if용: 할 일이 없으면 0(건너뜀), 있으면 1
  init            앱 폴더·README만 만든다(그룹 권한 폴더 아래에서 실행기 사용자로)
규칙 원본: core/signal/README.md 9절, 설치 core/runner/mailbox/install.sh, 편지 틀 core/runner/mailbox/README.md
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sys

KST = dt.timezone(dt.timedelta(hours=9))
APP_RE = re.compile(r'^[a-z0-9][a-z0-9-]{1,30}$')
MAX_BYTES = 64 * 1024
SETTLE_S = 15  # 쓰는 중인 파일을 집지 않게 — 마지막으로 고친 뒤 15초 지난 것만
FIELDS = ['보낸 곳', '받는 곳', '급함', '할 일', '읽을 파일', '마감', '회신 받을 곳']

# 키·비밀번호·토큰으로 보이는 글 → 어디에도 옮기지 않는다
SECRET_RES = [
    re.compile(r'sk-ant-[A-Za-z0-9_-]{8,}'),
    re.compile(r'\bgh[pousr]_[A-Za-z0-9]{20,}'),
    re.compile(r'github_pat_[A-Za-z0-9_]{20,}'),
    re.compile(r'\bAKIA[0-9A-Z]{16}\b'),
    re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----'),
    re.compile(r'\bxox[baprs]-[A-Za-z0-9-]{10,}'),
    re.compile(r'\b\d{8,10}:[A-Za-z0-9_-]{30,}\b'),  # 텔레그램 봇 토큰 모양
]
SECRET_KV = re.compile(r'(?i)(password|passwd|pw|비밀번호|비번|암호|token|토큰|api[ _-]?key|secret|시크릿)\s*[:=]\s*[`"\']?([^\s`"\']{3,})')
SECRET_OK = ('없음', '있음', '필요', '값', '(값', '이름', '금지', '넣음', '서버', '선생님', '지휘', '입장', '숨김', '***', '…', '...')
LONG_RAND = re.compile(r'(?<![A-Za-z0-9+/_-])[A-Za-z0-9+/_-]{40,}(?![A-Za-z0-9+/_-])')

# 개인 정보로 보이는 글 → 공개 허브 대신 비공개 seoks-ledger
PII_RES = [
    re.compile(r'\d\s*학년'),
    re.compile(r'\d+\s*반(?![가-힣])'),
    re.compile(r'01[016789][-. ]?\d{3,4}[-. ]?\d{4}'),
    re.compile(r'\d{6}-?[1-4]\d{6}'),
    re.compile(r'[\w.+-]+@(?!users\.noreply\.github\.com)[\w-]+\.[\w.]+'),
    re.compile(r'(초등학교|초등학생|중학교|유치원|어린이집|주민등록|생년월일|전화번호|휴대폰 번호|집 주소|계좌)'),
    re.compile(r'(?m)^\s*[-*]?\s*\**비공개\**\s*:\s*(예|네|yes|y|o)\b', re.I),
    re.compile(r'\[비공개\]'),
]


def now_kst():
    if A.now:
        return dt.datetime.fromisoformat(A.now).astimezone(KST)
    return dt.datetime.now(KST)


def say(*a):
    print(*a, flush=True)


def jload(p, d):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def jdump(o, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    t = p + '.tmp'
    with open(t, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(t, p)


def mkdir2770(p):
    if not os.path.isdir(p):
        os.makedirs(p, exist_ok=True)
        try:
            os.chmod(p, 0o2770)
        except OSError:
            pass


# ───────── 권한 지키기 (11/29 20:15 — bootstrap.sh 재실행이 chown -R seoks:seoks로 우편함 그룹을 덮어 ubuntu가 못 들어간 일) ─────────
MAIL_GROUP = 'seoks-mail'


def _mail_gid():
    try:
        import grp
        return grp.getgrnam(MAIL_GROUP).gr_gid
    except (KeyError, ImportError):
        return None


def perm_bad():
    """우편함 안에 그룹이 seoks-mail이 아니거나 그룹 쓰기가 빠진 곳이 있으면 첫 경로를 돌려준다."""
    gid = _mail_gid()
    if gid is None or not os.path.isdir(A.root):
        return None
    for d, dirs, files in os.walk(A.root):
        for n in [d] + [os.path.join(d, f) for f in files]:
            try:
                st = os.lstat(n)
            except OSError:
                continue
            want = 0o070 if n == d else 0o060
            if st.st_gid != gid or (st.st_mode & want) != want:
                return n
    return None


def fix_perm(log):
    """그룹을 seoks-mail로, 폴더 2770·파일 g+rw로 되돌린다(주인 seoks라 root 없이 됨). 기본 ACL은 setfacl이 있으면."""
    gid = _mail_gid()
    if gid is None:
        return
    n_fix, n_fail = 0, 0
    for d, dirs, files in os.walk(A.root):
        for n in [d] + [os.path.join(d, f) for f in files]:
            try:
                st = os.lstat(n)
                isdir = n == d
                want = 0o070 if isdir else 0o060
                if st.st_gid == gid and (st.st_mode & want) == want:
                    continue
                if st.st_gid != gid:
                    os.chown(n, -1, gid)
                os.chmod(n, 0o2770 if isdir else (st.st_mode & 0o7777) | 0o060)
                n_fix += 1
            except OSError:
                n_fail += 1
    if n_fix or n_fail:
        if shutil.which('setfacl'):
            os.system(f"setfacl -R -m g:{MAIL_GROUP}:rwX '{A.root}' 2>/dev/null; setfacl -R -d -m g:{MAIL_GROUP}:rwX -m u::rwX -m o::--- '{A.root}' 2>/dev/null")
        log.append(f'권한 되돌림 {n_fix}곳' + (f' (실패 {n_fail} — 주인이 seoks가 아님, root로 core/runner/mailbox/install.sh 다시)' if n_fail else ''))


# ───────── 경로 ─────────
def routes():
    return jload(os.path.join(A.hub, 'core', 'signal', 'routes.json'), {}) or {}


def mailbox_apps():
    """routes.json에서 via: mailbox인 앱."""
    return sorted(k for k, v in (routes().get('apps') or {}).items() if (v or {}).get('via') == 'mailbox' and APP_RE.match(k))


def copy_apps():
    """routes.json에서 mailbox_copy: "<YYYYMMDD-HHMM>"인 앱 — 신호줄은 그대로(수신기를 깨우고 그 앱 예약이 읽음) 두고,
    그 시각 이후 core/signal/<앱>/inbox/ 편지를 서버 out/<앱>/에도 복사만 한다(옮기거나 '처리:'를 달지 않음). 11/29 O-picker-자료없는판정."""
    return {k: str(v.get('mailbox_copy')) for k, v in (routes().get('apps') or {}).items()
            if (v or {}).get('mailbox_copy') and (v or {}).get('via') != 'mailbox' and APP_RE.match(k)}


def box_of(f):
    """편지 '받는 곳'이 routes.json에서 mailbox_to를 단 앱이면 그 편지함, 아니면 hq(12/24 게임 개발팀 game·아이 앱 개발팀 kids)."""
    to = f.get('받는 곳', '').strip().strip('`').lower()
    for k, v in (routes().get('apps') or {}).items():
        if APP_RE.match(k) and any(re.match(re.escape(n.lower()) + r'(?![0-9a-z-])', to) for n in (v or {}).get('mailbox_to') or []):
            return k
    return 'hq'


def in_apps():
    """in/ 아래 앱 폴더(등록 안 된 앱이 스스로 만든 폴더도 받음 — 편지에 표시)."""
    d = os.path.join(A.root, 'in')
    try:
        return sorted(x for x in os.listdir(d) if APP_RE.match(x) and os.path.isdir(os.path.join(d, x)))
    except OSError:
        return []


def incoming(app, now):
    d = os.path.join(A.root, 'in', app)
    out = []
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return out
    for n in names:
        p = os.path.join(d, n)
        if n.startswith('.') or not n.lower().endswith('.md') or n.lower() == 'readme.md' or not os.path.isfile(p):
            continue
        if now.timestamp() - os.path.getmtime(p) < SETTLE_S:
            continue
        out.append(p)
    return out


def hub_out_letters(app):
    d = os.path.join(A.hub, 'core', 'signal', app, 'inbox')
    try:
        return sorted(os.path.join(d, n) for n in os.listdir(d)
                      if n.endswith('.md') and n.lower() != 'readme.md' and os.path.isfile(os.path.join(d, n)))
    except OSError:
        return []


def ledger_out_letters(app):
    if not A.ledger:
        return []
    d = os.path.join(A.ledger, 'mail', app, 'out')
    try:
        return sorted(os.path.join(d, n) for n in os.listdir(d) if n.endswith('.md') and os.path.isfile(os.path.join(d, n)))
    except OSError:
        return []


def state_path():
    return os.path.join(A.state, 'mailbox_seen.json')


# ───────── 편지 읽기 ─────────
def fields(txt):
    f = {}
    for line in txt.splitlines():
        m = re.match(r'\s*[-*]\s*\**([^:*]+?)\**\s*:\s*(.*)$', line)
        if m and m.group(1).strip() in FIELDS and m.group(1).strip() not in f:
            f[m.group(1).strip()] = m.group(2).strip()
    return f


def title_of(txt, fallback):
    for l in txt.splitlines():
        if l.startswith('#'):
            t = l.lstrip('#').strip()
            if t:
                return t
    return fallback


def slug(s, n=40):
    s = re.sub(r'\.md$', '', s, flags=re.I)
    s = re.sub(r'^\d{4}-?\d{2}-?\d{2}-?\d{4}-?', '', s)  # 파일 이름 앞 날짜는 뺌(새 이름에 다시 붙음)
    s = re.sub(r'[^0-9A-Za-z가-힣·]+', '-', s).strip('-')
    return (s[:n].strip('-')) or '편지'


def has_secret(txt):
    for r in SECRET_RES:
        if r.search(txt):
            return True
    for m in SECRET_KV.finditer(txt):
        v = m.group(2)
        if not any(v.startswith(x) for x in SECRET_OK):
            return True
    for m in LONG_RAND.finditer(txt):
        v = m.group(0)
        if re.fullmatch(r'[0-9a-fA-F]+', v) or '/' in v and not re.search(r'\d', v):
            continue  # 커밋·sha256 해시, 경로 같은 것은 통과
        if re.search(r'[A-Za-z]', v) and re.search(r'\d', v) and re.search(r'[a-z]', v) and re.search(r'[A-Z]', v):
            return True
    return False


def has_pii(txt):
    return any(r.search(txt) for r in PII_RES)


def defang(txt):
    """원문 안의 '처리:' 줄이 감시에 '이미 처리됨'으로 읽히지 않게."""
    return re.sub(r'(?m)^(\s*(?:[-*>]\s*)?\**)처리(\**\s*:)', r'\1처리(원문)\2', txt)


def unique(p):
    if not os.path.exists(p):
        return p
    b, e = os.path.splitext(p)
    i = 2
    while os.path.exists(f'{b}-{i}{e}'):
        i += 1
    return f'{b}-{i}{e}'


def write(p, txt):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(txt if txt.endswith('\n') else txt + '\n')


def move(src, ddir):
    mkdir2770(ddir)
    dst = unique(os.path.join(ddir, os.path.basename(src)))
    shutil.move(src, dst)
    return dst


# ───────── 들어온 편지(B → 본부) ─────────
def take_in(app, p, now, known, log):
    name = os.path.basename(p)
    stamp = now.strftime('%Y%m%d-%H%M')
    hm = now.strftime('%Y-%m-%d %H:%M')
    note_app = '' if app in known else ' (routes.json에 아직 없는 앱 — 지휘 본부가 등록할 것)'
    raw = open(p, 'rb').read()
    why = ''
    if len(raw) > MAX_BYTES:
        why = f'너무 큼({len(raw)//1024}KB — 64KB까지)'
    else:
        try:
            txt = raw.decode('utf-8')
        except UnicodeDecodeError:
            why = 'UTF-8 글자가 아님'
    if not why and has_secret(txt):
        why = '키·비밀번호·토큰으로 보이는 글'
    if why:
        log.append(f'보류 {app}/{name}: {why}')
        if A.dry:
            return
        dst = move(p, os.path.join(A.root, 'in', app, 'held'))
        write(unique(os.path.join(A.root, 'out', app, f'{now:%Y-%m-%d-%H%M}-보류-{slug(name)}.md')),
              f'# 편지를 옮기지 않았어요 — {why}\n\n- 보낸 곳: hq(서버 우편함 mailbox-bridge)\n- 받는 곳: {app}\n'
              f'- 급함: 다음 정기\n- 할 일: 편지 `{name}`에 {why}이 있어 지휘 본부로 옮기지 않았어요. '
              f'키·비밀번호·토큰 값과 개인 정보를 빼고 새 편지로 다시 써 주세요(필요한 키는 이름만). '
              f'원본은 `in/{app}/held/{os.path.basename(dst)}`에 있으니 확인 뒤 지워 주세요.\n- 마감: 없음\n')
        write(unique(os.path.join(A.hub, 'core', 'signal', 'hq', 'inbox', f'{stamp}-{app}-편지보류.md')),
              f'# {app} 편지 보류 — {why}(내용은 옮기지 않음)\n\n- 보낸 곳: 서버 mailbox-bridge\n- 받는 곳: hq\n- 급함: 다음 정기\n'
              f'- 할 일: 서버 우편함 in/{app}/에 온 편지에 {why}이 있어 옮기지 않고 held/에 두었다. {app}에는 out/로 다시 써 달라고 안내함. 따로 할 일 없음(같은 일이 되풀이되면 그 앱에 연락).\n'
              f'- 읽을 파일: 없음(서버 /srv/seoks/mailbox/in/{app}/held/ — 공개 저장소에 옮기지 않음)\n- 마감: 없음\n- 회신 받을 곳: 없음\n'
              f'- 경로: 서버 우편함 in/{app}/{name} ({hm}, mailbox-bridge){note_app}\n')
        return
    f = fields(txt)
    urgent = f.get('급함', '').replace(' ', '').startswith('즉시')
    gb = f.get('급함', '') if urgent else '다음 정기'
    box = box_of(f)
    reply_to = f'core/signal/{app}/inbox/ (mailbox-bridge가 서버 out/{app}/로 전달)'
    if has_pii(txt):
        lname = f'{now:%Y-%m-%d-%H%M}-{slug(name)}.md'
        log.append(f'비공개 {app}/{name} → seoks-ledger mail/{app}/in/{lname}')
        if A.dry:
            return
        if not A.ledger or not os.path.isdir(A.ledger):
            raise SystemExit('seoks-ledger 작업 폴더가 없음 — 개인 정보 편지를 옮기지 못해 멈춤(원본은 그대로)')
        lp = unique(os.path.join(A.ledger, 'mail', app, 'in', lname))
        write(lp, txt.rstrip('\n') + f'\n\n<!-- 서버 우편함 in/{app}/{name}에서 {hm} mailbox-bridge가 옮김(개인 정보 의심) -->\n')
        rel = os.path.relpath(lp, A.ledger).replace(os.sep, '/')
        write(unique(os.path.join(A.hub, 'core', 'signal', box, 'inbox', f'{stamp}-{app}-비공개편지.md')),
              f'# {app} 비공개 편지 — seoks-ledger에서 읽기\n\n- 보낸 곳: {app}(서버 우편함)\n- 받는 곳: {box}\n- 급함: {gb}\n'
              f'- 할 일: 개인 정보가 의심돼 공개 저장소에 옮기지 않은 편지. seoks-ledger 파일을 읽고 답장은 seoks-ledger mail/{app}/out/에(서버 out/{app}/로 전달됨). '
              f'주문서 실행기 정기 우편함 처리(LAST_READ)가 이미 답했으면 건너뜀.\n'
              f'- 읽을 파일: seoks-ledger {rel}\n- 마감: {f.get("마감", "없음") or "없음"}\n- 회신 받을 곳: seoks-ledger mail/{app}/out/\n'
              f'- 경로: 서버 우편함 in/{app}/{name} ({hm}, mailbox-bridge){note_app}\n')
    else:
        title = title_of(txt, slug(name))
        hp = unique(os.path.join(A.hub, 'core', 'signal', box, 'inbox', f'{stamp}-{app}-{slug(title)}.md'))
        log.append(f'옮김 {app}/{name} → {os.path.relpath(hp, A.hub)} (급함 {gb})')
        if A.dry:
            return
        head = (f'# {title}\n\n- 보낸 곳: {app}(서버 우편함)\n- 받는 곳: {box}\n- 급함: {gb}\n'
                f'- 할 일: {f.get("할 일") or "아래 원문을 읽고 답장"}\n- 읽을 파일: {f.get("읽을 파일") or "없음"}\n'
                f'- 마감: {f.get("마감") or "없음"}\n- 회신 받을 곳: {reply_to}\n'
                f'- 경로: 서버 우편함 in/{app}/{name} ({hm}, mailbox-bridge){note_app}\n\n## 원문\n\n')
        write(hp, head + defang(txt))
    move(p, os.path.join(A.root, 'in', app, 'sent'))


# ───────── 나가는 편지(본부 → B) ─────────
def give_hub(app, p, now, log):
    name = os.path.basename(p)
    txt = open(p, encoding='utf-8', errors='replace').read()
    if re.search(r'(?m)^\s*(?:[-*>]\s*)?\**처리\**\s*:', txt):
        return  # 이미 처리 표시가 있는 편지(드묾) — 건드리지 않음
    dst = os.path.join(A.root, 'out', app, name)
    log.append(f'전달 core/signal/{app}/inbox/{name} → out/{app}/')
    if A.dry:
        return
    mkdir2770(os.path.dirname(dst))
    if not (os.path.exists(dst) and open(dst, encoding='utf-8', errors='replace').read() == txt):
        dst = unique(dst)
        write(dst, txt)
    done = os.path.join(os.path.dirname(p), 'done')
    os.makedirs(done, exist_ok=True)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(f'{"" if txt.endswith(chr(10)) else chr(10)}- 처리: {now:%Y-%m-%d %H:%M} mailbox-bridge — 서버 우편함 out/{app}/{os.path.basename(dst)}로 전달\n')
    os.replace(p, unique(os.path.join(done, name)))


def give_copy(app, p, now, seen, log):
    """신호줄 편지를 서버 out/<앱>/에 복사만(허브 파일은 그대로 — 그 앱 예약도 읽는다)."""
    rel = os.path.relpath(p, A.hub).replace(os.sep, '/')
    txt = open(p, encoding='utf-8', errors='replace').read()
    h = hashlib.sha1(txt.encode()).hexdigest()[:12]
    if seen.get(rel) == h:
        return
    if has_secret(txt):
        log.append(f'신호줄 편지 {rel}: 키로 보이는 글 — 서버로 복사하지 않음')
        if not A.dry:
            seen[rel] = h
        return
    log.append(f'복사 {rel} → out/{app}/')
    if A.dry:
        return
    dst = os.path.join(A.root, 'out', app, os.path.basename(p))
    mkdir2770(os.path.dirname(dst))
    if os.path.exists(dst) and open(dst, encoding='utf-8', errors='replace').read() != txt:
        dst = unique(dst)
    write(dst, txt)
    seen[rel] = h


def give_ledger(app, p, now, seen, log):
    rel = os.path.relpath(p, A.ledger).replace(os.sep, '/')
    txt = open(p, encoding='utf-8', errors='replace').read()
    h = hashlib.sha1(txt.encode()).hexdigest()[:12]
    if seen.get(rel) == h:
        return
    if has_secret(txt):
        log.append(f'원장 답장 {rel}: 키로 보이는 글 — 서버로 옮기지 않음')
        if not A.dry:
            seen[rel] = h
        return
    log.append(f'전달 seoks-ledger {rel} → out/{app}/')
    if A.dry:
        return
    dst = os.path.join(A.root, 'out', app, os.path.basename(p))
    mkdir2770(os.path.dirname(dst))
    if os.path.exists(dst) and open(dst, encoding='utf-8', errors='replace').read() != txt:
        dst = unique(dst)
    write(dst, txt)
    seen[rel] = h


# ───────── 폴더·README ─────────
def ensure_dirs(apps):
    made = []
    for side in ('in', 'out'):
        if not os.path.isdir(os.path.join(A.root, side)):
            continue  # 뿌리 폴더는 설치(root)가 만든다
        for app in apps:
            for d in ([os.path.join(A.root, side, app)] + ([os.path.join(A.root, side, app, x) for x in ('sent', 'held')] if side == 'in' else [])):
                if not os.path.isdir(d):
                    try:
                        mkdir2770(d)
                        made.append(os.path.relpath(d, A.root))
                    except OSError as e:
                        say(f'폴더를 못 만듦 {d}: {e.__class__.__name__}')
    src = os.path.join(A.hub, 'core', 'runner', 'mailbox', 'README.md')
    dst = os.path.join(A.root, 'README.md')
    try:
        s = open(src, encoding='utf-8').read()
        if not os.path.exists(dst) or open(dst, encoding='utf-8').read() != s:
            write(dst, s)
            made.append('README.md')
    except OSError:
        pass
    return made


def need_dirs(apps):
    for side in ('in', 'out'):
        if os.path.isdir(os.path.join(A.root, side)):
            for app in apps:
                if not os.path.isdir(os.path.join(A.root, side, app)):
                    return True
    src = os.path.join(A.hub, 'core', 'runner', 'mailbox', 'README.md')
    dst = os.path.join(A.root, 'README.md')
    try:
        return os.path.isdir(os.path.join(A.root, 'in')) and (not os.path.exists(dst) or open(src, 'rb').read() != open(dst, 'rb').read())
    except OSError:
        return False


# ───────── 명령 ─────────
def work_list(now):
    known = mailbox_apps()
    seen_all = jload(state_path(), None)
    ins = [(a, p) for a in sorted(set(in_apps())) for p in incoming(a, now)]
    hubs = [(a, p) for a in known for p in hub_out_letters(a)]
    sc = (seen_all or {}).get('hub_copy', {})
    copies = [(a, p) for a, since in sorted(copy_apps().items()) for p in hub_out_letters(a)
              if os.path.basename(p)[:13] >= since
              and sc.get(os.path.relpath(p, A.hub).replace(os.sep, '/')) != hashlib.sha1(open(p, 'rb').read().decode('utf-8', 'replace').encode()).hexdigest()[:12]]
    leds = []
    if seen_all is not None:
        s = seen_all.get('ledger_out', {})
        for a in known:
            for p in ledger_out_letters(a):
                rel = os.path.relpath(p, A.ledger).replace(os.sep, '/')
                if s.get(rel) != hashlib.sha1(open(p, 'rb').read().decode('utf-8', 'replace').encode()).hexdigest()[:12]:
                    leds.append((a, p))
    return known, seen_all, ins, hubs, leds, copies


def cmd_idle():
    now = now_kst()
    if not os.path.isdir(os.path.join(A.root, 'in')):
        sys.exit(0)  # 아직 설치 전
    known, seen_all, ins, hubs, leds, copies = work_list(now)
    busy = perm_bad() or ins or hubs or leds or copies or (seen_all is None and A.ledger) or need_dirs(known + sorted(copy_apps()))
    sys.exit(1 if busy else 0)


def cmd_init():
    known = mailbox_apps()
    for m in ensure_dirs(known + sorted(copy_apps())):
        say('만듦', m)


def cmd_run():
    now = now_kst()
    if not os.path.isdir(os.path.join(A.root, 'in')):
        say(f'우편함이 아직 없음({A.root}) — 설치(core/runner/mailbox/install.sh) 전이라 할 일 없음')
        return
    known, seen_all, ins, hubs, leds, copies = work_list(now)
    log = []
    if not A.dry:
        fix_perm(log)
        for m in ensure_dirs(known + sorted(copy_apps())):
            log.append(f'만듦 {m}')
    for app, p in ins:
        try:
            take_in(app, p, now, known, log)
        except SystemExit:
            raise
        except Exception as e:  # 한 장이 깨져도 나머지는 계속
            log.append(f'실패 {app}/{os.path.basename(p)}: {e.__class__.__name__}')
    for app, p in hubs:
        give_hub(app, p, now, log)
    st = seen_all if seen_all is not None else {}
    hc = st.setdefault('hub_copy', {})
    for app, p in copies:
        give_copy(app, p, now, hc, log)
    seen = st.setdefault('ledger_out', {})
    if seen_all is None and A.ledger:
        # 처음: 원장에 이미 있는 답장은 옛 것으로 보고 기록만(계정 B는 원장을 못 읽었으니 최신 공지는 허브 쪽으로 전달된다)
        for a in known:
            for p in ledger_out_letters(a):
                seen[os.path.relpath(p, A.ledger).replace(os.sep, '/')] = hashlib.sha1(open(p, 'rb').read().decode('utf-8', 'replace').encode()).hexdigest()[:12]
        log.append(f'처음: 원장 답장 {len(seen)}장은 기록만')
    else:
        for app, p in leds:
            give_ledger(app, p, now, seen, log)
    if not A.dry:
        st['updated'] = now.isoformat(timespec='seconds')
        jdump(st, state_path())
    for l in log:
        say(l)
    if not log:
        say('할 일 없음')


def main():
    global A
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run', 'idle', 'init'])
    ap.add_argument('--root', default='/srv/seoks/mailbox')
    ap.add_argument('--hub', default='.')
    ap.add_argument('--ledger', default='')
    ap.add_argument('--state', default=os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'state'))
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--now', default='')
    A = ap.parse_args()
    A.root, A.hub = os.path.abspath(A.root), os.path.abspath(A.hub)
    A.ledger = os.path.abspath(A.ledger) if A.ledger else ''
    if A.ledger and not os.path.isdir(A.ledger):
        A.ledger = ''
    {'run': cmd_run, 'idle': cmd_idle, 'init': cmd_init}[A.cmd]()


A = None
if __name__ == '__main__':
    main()
