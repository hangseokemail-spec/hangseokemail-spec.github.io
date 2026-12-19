#!/usr/bin/env python3
"""연합 작전 중계 — 장부 말고도 '일이 어떻게 되고 있는지'를 같은 텔레그램 방으로 (2026-12-20).

석스님 12/20 08:13 "이번 수정에 맞춰" — 12/20 아침 바뀐 흐름(관리실이 점검·수정, 배포 Actions 1순위 → 서버 25분 → 집 PC 45분,
작업실 지시 흐름의 넘김 선·asker 칸, 연산 분배 + 작업실이 목표 대비 결과 점검)에 중계도 맞춘다. union_relay.py가 부른다(모델 호출 0).

보는 곳과 보내는 것
  ① 작업실 지시 흐름(core/workroom/track.py build — 서버 자료 폴더 radar-data까지)
     · 빨간 표시가 새로 생김(norun 지시했는데 아무도 시작 안 함 · late 시한 넘김 · nores 끝났다는데 결과물 없음 · fail 못 함) → 바로
     · 빨간 표시가 풀림(끝남) → 묶음
     · 석스님 지시·관리실 일이 결과와 함께 끝남 → 묶음
  ② 배포 꼬리표 seoks.app/deploy-stamp.json: Actions 배포 끝 → 묶음 · 서버나 집 PC가 이어받아 배포 → 바로(Actions가 막혔다는 뜻)
  ③ 배포 늦음·멈춤 편지(허브 core/signal/hq/inbox 이름에 '배포') → 바로, 제목 한 줄만
처음 켤 때(state 'w_primed' 없음)는 지금 있는 것을 다 '본 것'으로 적고 요약 한 줄만 보낸다(옛 일로 방을 덮지 않게).
보낸 표시: union_relay state 'w' 칸. 글은 union_relay.clean()으로 가린 뒤 보낸다.

  python3 union_watch.py selftest
"""
import datetime as dt
import glob
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
STAMP_URL = 'https://seoks.app/deploy-stamp.json'
FLAG_WORD = {'norun': '지시했는데 30분 넘게 아무도 시작 안 함', 'late': '시한을 넘겼는데 끝·결과가 없음',
             'nores': '끝났다는데 결과물이 없음', 'fail': '맡은 AI가 못 한다고 답함'}
BY_WORD = {'actions': 'GitHub Actions', 'server': 'AWS 서버', 'home': '집 PC'}
WHO = {'ca': '클로드 A', 'cb': '클로드 B', 'bd': '듀엣 B', 'lead': '대장', 'astra': '아스트라', 'gem': '네온', 'grok': '그록',
       'muse': '뮤즈', 'pickle': '피클', 'dot': 'Dot', 'vooy': 'Vooy', 'me': '석스님'}
KEEP = 3000
BAD_WORDS = ('늦', '멈', '안됨', '실패', '초과', '지연', '막힘', '끊')   # 배포 편지 중 '잘 안 됨' 편지만
MAX_URGENT = 5                         # 한 번에 바로 보내는 빨간 표시 글 수(넘으면 한 줄로 묶음)


def now():
    return dt.datetime.now(KST)


def hm(s):
    m = re.search(r'T?(\d{2}):(\d{2})', str(s or ''))
    return f'{m.group(1)}:{m.group(2)}' if m else ''


def name(r):
    return r.get('name') or WHO.get(r.get('who'), r.get('who') or '?')


# ── 읽기(각각 실패해도 나머지는 돎) ──────────────────────────────────
def read_flows(hub, data):
    sys.path.insert(0, os.path.join(hub, 'core', 'workroom'))
    import track   # noqa: E402
    return track.build(os.path.abspath(hub), data if data and os.path.isdir(data) else None).get('rows', [])


def read_stamp():
    req = urllib.request.Request(f'{STAMP_URL}?t={int(time.time())}', headers={'User-Agent': 'seoks union-watch', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def read_letters(hub, hours=24):
    out, cut = [], (now() - dt.timedelta(hours=hours)).strftime('%Y%m%d-%H%M')
    for p in glob.glob(os.path.join(hub, 'core', 'signal', 'hq', 'inbox', '**', '*.md'), recursive=True):
        b = os.path.basename(p)
        if '배포' not in b or not any(x in b for x in BAD_WORDS) or b[:13] < cut:
            continue
        head = ''
        try:
            for ln in open(p, encoding='utf-8'):
                if ln.startswith('# '):
                    head = ln[2:].strip()
                    break
        except OSError:
            pass
        out.append((b[:-3], head or b[14:-3].replace('-', ' ')))
    return sorted(set(out))


# ── 판단 ─────────────────────────────────────────────────────────────
def flow_line(o):
    runs = ', '.join(name(r) for r in o.get('runs') or []) or '아직 없음'
    head = f"{o.get('title', '')}"
    if o.get('project'):
        head += f" · {o['project']}"
    return head, f"지시 {o.get('by') or '?'} → 맡은 이 {runs}"


def result_of(o):
    r = o.get('result') or {}
    return r.get('path') or r.get('text') or ''


def plan(w, flows, stamp, letters):
    """(바로 보낼 글들, 묶음에 넣을 글들, 보낸 뒤 w에 적을 것) — w는 고치지 않는다."""
    seen_f = set(w.get('flag', []))
    seen_d = set(w.get('done', []))
    flagged = dict(w.get('open', {}))        # 빨간 표시가 있던 흐름 id → 제목
    urgent, batch, mark = [], [], {'flag': set(), 'done': set(), 'open_add': {}, 'open_del': set()}
    for o in flows:
        fid, f = o.get('id'), o.get('flag') or {}
        if not fid:
            continue
        k = f.get('k')
        if k:
            key = f'{fid}|{k}'
            if fid not in flagged:
                mark['open_add'][fid] = o.get('title', '')[:90]
            if key not in seen_f:
                head, sub = flow_line(o)
                tag = '못 함' if k == 'fail' else '결과 어긋남'
                urgent.append(f"[{tag}] {f.get('text') or FLAG_WORD.get(k, k)}\n{head}\n{sub}")
                mark['flag'].add(key)
            continue
        if o.get('state') == 'done':
            if fid in flagged:
                batch.append(f"{hm(o.get('last'))} [풀림] {o.get('title', '')}" + (f" → {result_of(o)}" if result_of(o) else ''))
                mark['open_del'].add(fid)
                mark['done'].add(fid)
                continue
            if fid not in seen_d and (o.get('by') == '석스님' or '관리실' in (o.get('project') or '') + (o.get('title') or '')):
                res = result_of(o)
                if res:
                    who = ', '.join(name(r) for r in o.get('runs') or [])
                    batch.append(f"{hm(o.get('last'))} [끝] {o.get('title', '')}" + (f" · {who}" if who else '') + f"\n결과: {res}")
                    mark['done'].add(fid)
    if len(urgent) > MAX_URGENT:   # 한꺼번에 많이 빨개지면 한 줄로 묶어 방을 덮지 않음
        heads = [x.split('\n')[1] for x in urgent]
        urgent = [f"[결과 어긋남] 작업실 지시 흐름에 빨간 표시가 새로 {len(heads)}건:\n" + '\n'.join('· ' + h for h in heads[:MAX_URGENT])
                  + (f"\n…그 밖 {len(heads) - MAX_URGENT}건은 작업실 '지시 흐름'에서" if len(heads) > MAX_URGENT else '')]
    if stamp and stamp.get('at') and stamp.get('at') != w.get('deploy_at'):
        by = stamp.get('by') or '?'
        if w.get('deploy_at'):
            if by == 'actions':
                batch.append(f"{hm(stamp['at'])} [배포] seoks.app 배포 끝(GitHub Actions)")
            else:
                urgent.append(f"[배포] {hm(stamp['at'])} Actions 대신 {BY_WORD.get(by, by)}가 seoks.app을 배포함 — Actions 배포가 늦거나 실패한 것")
        mark['deploy_at'] = stamp['at']
    seen_l = set(w.get('letters', []))
    for key, head in letters:
        if key not in seen_l:
            urgent.append(f"[배포 늦음] {head}")
            mark.setdefault('letters', set()).add(key)
    return urgent, batch, mark


def apply(w, mark):
    w['flag'] = sorted(set(w.get('flag', [])) | mark['flag'])[-KEEP:]
    w['done'] = sorted(set(w.get('done', [])) | mark['done'])[-KEEP:]
    op = dict(w.get('open', {}))
    op.update(mark['open_add'])
    for k in mark['open_del']:
        op.pop(k, None)
    w['open'] = dict(list(op.items())[-500:])
    if 'deploy_at' in mark:
        w['deploy_at'] = mark['deploy_at']
    if mark.get('letters'):
        w['letters'] = sorted(set(w.get('letters', [])) | mark['letters'])[-500:]
    return w


def look(hub, data, errs):
    flows, stamp, letters = [], {}, []
    try:
        flows = read_flows(hub, data)
    except Exception as e:  # noqa: BLE001
        errs.append(f'지시 흐름: {type(e).__name__}')
    try:
        stamp = read_stamp()
    except Exception as e:  # noqa: BLE001
        errs.append(f'배포 꼬리표: {type(e).__name__}')
    try:
        letters = read_letters(hub)
    except Exception as e:  # noqa: BLE001
        errs.append(f'편지: {type(e).__name__}')
    return flows, stamp, letters


def prime(w, flows, stamp, letters):
    """처음: 지금 것은 본 것으로, 요약 한 줄."""
    u, b, m = plan({}, flows, stamp, letters)
    m['deploy_at'] = (stamp or {}).get('at')
    open_now = m['open_add']
    for o in flows:   # 이미 끝난 석스님·관리실 일도 본 것으로
        if o.get('id') and o.get('state') == 'done':
            m['done'].add(o['id'])
    apply(w, m)
    w['primed'] = now().isoformat(timespec='minutes')
    titles = list(open_now.values())[:5]
    line = (f"[작업실 연결] 이제 이 방에 작업실 지시 흐름(빨간 표시·풀림·석스님 지시와 관리실 일의 결과)과 seoks.app 배포 결과도 올라와요. "
            f"지금 빨간 표시 {len(open_now)}건" + (':\n' + '\n'.join('· ' + t for t in titles) if titles else '') +
            ("\n(앞으로는 새로 생기는 것만 바로 알려요)" if open_now else ''))
    return line


def selftest():
    import tempfile
    H = tempfile.mkdtemp()
    os.makedirs(os.path.join(H, 'core', 'signal', 'hq', 'inbox'))
    t = now().strftime('%Y%m%d-%H%M')
    open(os.path.join(H, 'core', 'signal', 'hq', 'inbox', f'{t}-workroom-배포멈춤.md'), 'w', encoding='utf-8').write('# 배포가 40분째 멈춤\n')
    flows = [{'id': 'A', 'title': '표지 바꿔', 'by': '석스님', 'runs': [], 'state': 'wait', 'flag': {'k': 'norun'}, 'last': '2026-12-20T08:00+09:00'},
             {'id': 'B', 'title': '관리실 점검', 'project': 'AI 연결·보고 관리실', 'by': '클로드 A', 'runs': [{'who': 'cb'}], 'state': 'done',
              'result': {'path': 'core/x.md'}, 'last': '2026-12-20T08:10+09:00'}]
    w = {}
    first = prime(w, flows, {'at': '2026-12-20T08:00:00+09:00', 'by': 'actions'}, read_letters(H))
    bad = []
    if '빨간 표시 1건' not in first or '표지 바꿔' not in first:
        bad.append(('prime', first))
    u, b, m = plan(w, flows, {'at': '2026-12-20T08:00:00+09:00', 'by': 'actions'}, read_letters(H))
    if u or b:
        bad.append(('prime 뒤 다시 보냄', u, b))
    flows2 = [dict(flows[0], state='done', flag=None, result={'path': 'core/y.md'}, last='2026-12-20T08:30+09:00'),
              {'id': 'C', 'title': '그림 고치기', 'by': '뮤즈', 'runs': [{'who': 'gem'}], 'state': 'wait', 'flag': {'k': 'late'}},
              {'id': 'D', 'title': '석스님 새 지시', 'by': '석스님', 'runs': [{'who': 'ca'}], 'state': 'done', 'result': {'text': '끝냈어요'}, 'last': '2026-12-20T08:31+09:00'}]
    u, b, m = plan(w, flows2, {'at': '2026-12-20T08:40:00+09:00', 'by': 'server'}, read_letters(H))
    if not (len(u) == 2 and any('결과 어긋남' in x and '그림 고치기' in x for x in u) and any('AWS 서버' in x for x in u)):
        bad.append(('바로', u))
    if not (any('[풀림] 표지 바꿔' in x for x in b) and any('[끝] 석스님 새 지시' in x for x in b) and not any('[끝] 표지 바꿔' in x for x in b)):
        bad.append(('묶음', b))
    apply(w, m)
    u, b, m = plan(w, flows2, {'at': '2026-12-20T08:40:00+09:00', 'by': 'server'}, read_letters(H))
    if u or b:
        bad.append(('두 번 보냄', u, b))
    u, b, m = plan(w, flows2, {'at': '2026-12-20T09:00:00+09:00', 'by': 'actions'}, [])
    if u or not any('배포 끝' in x for x in b):
        bad.append(('Actions 배포', u, b))
    many = [{'id': f'M{i}', 'title': f'일{i}', 'by': '아스트라', 'runs': [], 'state': 'wait', 'flag': {'k': 'late'}} for i in range(8)]
    u, b, m = plan(w, many, {}, [])
    if len(u) != 1 or '새로 8건' not in u[0] or len(m['flag']) != 8:
        bad.append(('묶기', u))
    import shutil
    shutil.rmtree(H)
    print('통과' if not bad else ('틀림', bad))
    return 1 if bad else 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['selftest']:
        sys.exit(selftest())
    print(__doc__)
