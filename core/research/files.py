#!/usr/bin/env python3
"""글로벌 리서치 폴더의 한 주 살림 — 하루 1장에 쓴 것은 반영완료로, 그 주에 못 쓴 것은 버림 (2026-12-13).

석스님 12/13 06:24: "글로벌 리포트는 매일 1장씩 내는 걸로 하자.. 월욜 오후부터 매일 업로드되면 그걸로 화욜날 발행, 화요일 다운로드로
수요일 아침에 발행 하다가.. 토요일, 일요일은 다운이 없을텐데..그럼 주중에 미처 실리지 못한 보고서들 중 중요한거 정리해서 보여주면 되고..
그 주 리포트는 그 주에 소화 못한건 그냥 버리면 됨.. 소화된건 반영완료 폴더 만들어서 놓고.. 그리고 다시 다운 받아놓으면 그걸 그 담날 아침에
내보내는 걸로 하자"

드라이브 `AI/원장 보관/리포트/글로벌/` (GLOBAL):
  <YYYY>/<MM>/…pdf      피클(평일 16:30·목 17:00)·GPT 사냥이 올린 원문 = 아직 안 쓴 것
  반영완료/<YYYY-MM>/…  하루 1장(research/www/sheets/<날짜>.html)이 원본 링크(drive.google.com/file/d/<id>)로 쓴 것 — 지우지 않음
명령(서버, 원장 저장소에서):
  file    하루 1장들이 링크한 파일 id를 모아, 아직 반영완료 밖에 있으면 반영완료/<YYYY-MM>/로 moveto (research-file — 장이 바뀌면·매일 07:05)
  sweep   월요일 아침 장(05:47) 뒤: 반영완료 밖 PDF 중 '이번 주 월요일 0시(KST) 전에 받은' 것을 드라이브 휴지통으로(deletefile, 30일 되살림)
          — 일·월 아침 장이 주중 못 실은 것 중 중요한 것을 먼저 썼으니 남은 것은 버림 (research-sweep, 월 07:15)
  untrash 하루 1장이 링크한 원문이 휴지통에 있으면 되살림(Drive API trashed=false) — 12/15: 12/14 장이 07:15 sweep 뒤(08:38)에 나와 그 장 원문 10편이 버려졌던 일 막음. file 앞에 늘 돎
  logsync 장부 research/하루1장_기록.md → … 와 인용 목록(반영완료/인용_목록.md — 장마다 번호 → 원문 링크, 반영완료 밖이면 ⚠)
          장부 research/하루1장_기록.md → 드라이브 글로벌/<YYYY>/<MM>/하루1장_기록.md(덮어쓰기) — 클로드 드라이브 커넥터는 있는 파일에 덧붙이지 못해서(12/15 석스님 "구글 드라이브에 쓸 수 있게 조치하고")
  restore 12/12 밤 report-global이 리포트함 반영완료/글로벌로 옮겨 버린 원문을 글로벌 원래 자리로 되돌림(한 번, 장부 reports/global/index.json의 path)
장부(비공개 seoks-ledger): research/files.jsonl (옮김·버림·되돌림 한 줄씩).

  python3 "$RUNNER_HUB/core/research/files.py" untrash|file|sweep|logsync|restore --ledger . [--dry]
sweep은 월요일에 그날 장(sheets/<오늘>.html)이 아직 없으면 건너뜀 — 월요일 장은 지난주 원문을 쓰므로 장이 나온 뒤에 버린다.
  python3 core/research/files.py selftest
"""
import argparse, datetime as dt, glob, json, os, re, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', 'reports')))
import drive  # noqa: E402  rclone 연결(서버)

KST = dt.timezone(dt.timedelta(hours=9))
GLOBAL = os.environ.get('GLOBAL_DRIVE_PATH', 'AI/원장 보관/리포트/글로벌')
BOX_PATH = os.environ.get('REPORT_BOX_PATH', 'AI/경제 리포트함')
DONE = '반영완료'
ID_RE = re.compile(r'drive\.google\.com/file/d/([A-Za-z0-9_-]{20,})')


def now():
    return dt.datetime.now(KST)


def log(ledger, row):
    p = os.path.join(ledger, 'research', 'files.jsonl')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps(dict(at=now().isoformat(timespec='minutes'), **row), ensure_ascii=False) + '\n')


def used_ids(ledger):
    ids = set()
    for p in glob.glob(os.path.join(ledger, 'research', 'www', 'sheets', '*.html')):
        ids.update(ID_RE.findall(open(p, encoding='utf-8', errors='ignore').read()))
    return ids


def listing():
    return [it for it in drive.lsjson(GLOBAL, box=False, recursive=True) if it['Name'].lower().endswith('.pdf')]


def in_done(it):
    return it['Path'].startswith(DONE + '/')


def ym_of(it):
    m = re.match(r'(\d{4})(\d{2})\d{2}_', it['Name'])
    if m:
        return f'{m.group(1)}-{m.group(2)}'
    return str(it.get('ModTime') or now().isoformat())[:7]


def cmd_file(a):
    ids = used_ids(a.ledger)
    n = 0
    for it in listing():
        if in_done(it) or it.get('ID') not in ids:
            continue
        dest = f"{DONE}/{ym_of(it)}/{it['Name']}"
        if not a.dry:
            x = drive.rclone(['moveto', '@R:' + GLOBAL + '/' + it['Path'], '@R:' + GLOBAL + '/' + dest], box=False, timeout=180)
            if x.returncode != 0:
                print('옮기기 실패', it['Name'][:60], drive.err(x)); continue
            log(a.ledger, {'do': '반영완료', 'name': it['Name'], 'from': it['Path'], 'to': dest})
        n += 1
    print(f"글로벌 하루 1장: {'(시험) ' if a.dry else ''}쓴 원문 {n}편 반영완료로")


def drive_api(method, fid, body=None, fields='id,name,trashed'):
    tok = drive._access_token()
    if not tok:
        raise RuntimeError('드라이브 토큰 없음')
    req = urllib.request.Request(f'https://www.googleapis.com/drive/v3/files/{fid}?fields={fields}&supportsAllDrives=true',
                                 method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read() or b'{}')


def cmd_untrash(a):
    n = bad = 0
    for fid in sorted(used_ids(a.ledger)):
        try:
            meta = drive_api('GET', fid)
        except Exception as e:  # 없는 id·권한 없음은 넘어감
            bad += 1; print('조회 실패', fid[:12], str(e)[:120]); continue
        if not meta.get('trashed'):
            continue
        if not a.dry:
            try:
                drive_api('PATCH', fid, {'trashed': False})
            except Exception as e:
                bad += 1; print('되살리기 실패', meta.get('name', '')[:60], str(e)[:120]); continue
            log(a.ledger, {'do': '휴지통에서 되살림', 'name': meta.get('name', ''), 'id': fid})
        n += 1
    print(f"하루 1장 원문 휴지통 되살림: {'(시험) ' if a.dry else ''}{n}편 · 조회·실패 {bad}")


def cmd_logsync(a):
    src = os.path.join(a.ledger, 'research', '하루1장_기록.md')
    if not os.path.exists(src):
        print('기록 파일 없음 — 건너뜀'); return
    dest = f"{GLOBAL}/{now():%Y}/{now():%m}/하루1장_기록.md"
    if a.dry:
        print('(시험) 기록 →', dest); return
    x = drive.rclone(['copyto', src, '@R:' + dest], box=False, timeout=120)
    print('하루 1장 기록 → 드라이브', 'ok' if x.returncode == 0 else '실패 ' + drive.err(x))
    cite_index(a)


RF_RE = re.compile(r'<a class="rf" href="https://drive\.google\.com/file/d/([A-Za-z0-9_-]{20,})/view"[^>]*>(\d+)</a>')


def cite_index(a):
    """인용 목록 — 하루 1장마다 번호 → 원문 이름·자리·링크. 드라이브 글로벌/반영완료/인용_목록.md (12/15 석스님 "인용된것들은 따로 폴더 만들어서 잘 관리하고..그래야 원본 링크를 열어 확인할 수 있으니까")."""
    where = {it.get('ID'): it for it in listing()}
    lines = ['# 하루 1장 인용 원문 목록', '',
             '하루 1장(research.seoks.app)의 주홍 번호가 가리키는 원문. 모두 이 폴더(반영완료/<YYYY-MM>/)에 두고 버리지 않는다.',
             '서버 research-file이 장이 바뀔 때·매일 07:05 다시 만든다. ⚠ 줄은 반영완료 밖이거나 찾지 못한 원문(다음 회차가 되살리기·옮기기를 다시 시도).', '']
    miss = 0
    for p in sorted(glob.glob(os.path.join(a.ledger, 'research', 'www', 'sheets', '[0-9]*.html')), reverse=True):
        d = os.path.basename(p)[:8]
        refs = RF_RE.findall(open(p, encoding='utf-8', errors='ignore').read())
        if not refs:
            continue
        lines += [f'## {d[:4]}-{d[4:6]}-{d[6:]}', '']
        for fid, no in refs:
            it = where.get(fid)
            ok = bool(it and in_done(it))
            miss += 0 if ok else 1
            name = it['Name'] if it else '(목록에 없음 — 휴지통이거나 다른 폴더)'
            lines.append(f"- {no}. {'' if ok else '⚠ '}[{name}](https://drive.google.com/file/d/{fid}/view)")
        lines.append('')
    tmp = os.path.join(a.ledger, 'research', '.cite_index.md')
    open(tmp, 'w', encoding='utf-8').write('\n'.join(lines))
    x = drive.rclone(['copyto', tmp, '@R:' + GLOBAL + '/' + DONE + '/인용_목록.md'], box=False, timeout=120)
    os.remove(tmp)
    print(f"인용 목록 → 드라이브 {'ok' if x.returncode == 0 else '실패 ' + drive.err(x)} · 반영완료 밖 {miss}편")


def week_start(t=None):
    t = t or now()
    d = (t - dt.timedelta(days=t.weekday())).date()
    return dt.datetime(d.year, d.month, d.day, tzinfo=KST)


def got_at(it):
    try:
        t = dt.datetime.fromisoformat(str(it.get('ModTime')).replace('Z', '+00:00'))
        return t if t.tzinfo else t.replace(tzinfo=KST)
    except (TypeError, ValueError):
        return None


def cmd_sweep(a):
    t = now()
    cut = week_start()
    have = [p for p in glob.glob(os.path.join(a.ledger, 'research', 'www', 'sheets', '2*.html')) if os.path.basename(p)[:8] >= f'{cut:%Y%m%d}']
    if not have:   # 12/22 — 월요일만 보던 것을 이번 주 전체로(화요일 예비 회차가 장보다 먼저 버리지 않게)
        print(f'이번 주({cut:%m/%d}~) 장이 아직 없음 — 그 장이 지난주 원문을 쓰니 버리기는 장이 나온 뒤로 미룸'); return
    ids = used_ids(a.ledger)
    if not ids:
        sys.exit('장에서 쓴 원문 목록을 하나도 못 읽음 — 쓴 것까지 버릴 수 있어 멈춤')
    gone = keep = 0
    for it in listing():
        if in_done(it) or it.get('ID') in ids:
            continue   # 쓴 것은 file이 옮김(못 옮겼어도 지우지 않음)
        t = got_at(it)
        if not t or t >= cut:
            keep += 1; continue
        if not a.dry:
            x = drive.rclone(['deletefile', '@R:' + GLOBAL + '/' + it['Path']], box=False, timeout=120)
            if x.returncode != 0:
                print('버리기 실패', it['Name'][:60], drive.err(x)); continue
            log(a.ledger, {'do': '버림(휴지통)', 'name': it['Name'], 'path': it['Path'], 'got': str(it.get('ModTime'))[:16]})
        gone += 1
    print(f"글로벌 지난주 못 쓴 원문: {'(시험) ' if a.dry else ''}{gone}편 휴지통 · 이번 주 것 {keep}편 남김 · 기준 {cut:%m/%d} 0시")


def cmd_restore(a):
    ip = os.path.join(a.ledger, 'reports', 'global', 'index.json')
    idx = json.load(open(ip, encoding='utf-8'))
    n = bad = 0
    for v in idx['items'].values():
        if not v.get('moved_at') or not v.get('path'):
            continue
        src = f"{BOX_PATH}/{drive.DONE_DIR}/글로벌/{v['date'][:7]}/{v.get('dest_name') or v['name']}"
        if not a.dry:
            x = drive.rclone(['moveto', '@R:' + src, '@R:' + GLOBAL + '/' + v['path']], box=False, timeout=180)
            if x.returncode != 0:
                bad += 1; print('되돌리기 실패', v['name'][:60], drive.err(x)); continue
            log(a.ledger, {'do': '되돌림', 'name': v['name'], 'from': src, 'to': v['path']})
            v['restored_at'] = now().isoformat(timespec='minutes')
            v.pop('moved_at', None)
        n += 1
    if not a.dry:
        json.dump(idx, open(ip, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"글로벌 원문 되돌림: {'(시험) ' if a.dry else ''}{n}편 · 실패 {bad}")


def cmd_selftest(a):
    t = dt.datetime(2026, 12, 16, 9, 0, tzinfo=KST)   # 수
    assert week_start(t) == dt.datetime(2026, 12, 14, tzinfo=KST)
    assert week_start(dt.datetime(2026, 12, 14, 7, 15, tzinfo=KST)).day == 14
    assert ym_of({'Name': '20261211_스티펠_x.pdf'}) == '2026-12'
    assert ID_RE.findall('<a href="https://drive.google.com/file/d/1AbcDEFghiJKLmnopQRstu-_xyz/view">') == ['1AbcDEFghiJKLmnopQRstu-_xyz']
    assert RF_RE.findall('<a class="rf" href="https://drive.google.com/file/d/1AbcDEFghiJKLmnopQRstu-_xyz/view" target="_blank" rel="noopener">3</a>') == [('1AbcDEFghiJKLmnopQRstu-_xyz', '3')]
    assert got_at({'ModTime': '2026-12-11T07:30:00Z'}) < dt.datetime(2026, 12, 14, tzinfo=KST)
    import tempfile
    from types import SimpleNamespace
    global listing, now
    keep, tmp, old = (listing, now), tempfile.mkdtemp(), []
    try:   # 12/22 — 이번 주 장이 없으면 화요일에도 버리지 않고, 쓴 목록을 못 읽으면 멈춘다
        listing = lambda: old.append(1) or []
        now = lambda: dt.datetime(2026, 12, 22, 7, 15, tzinfo=KST)
        A = SimpleNamespace(ledger=tmp, dry=True)
        cmd_sweep(A)
        assert not old, '장이 없는데 버리러 감'
        sh = os.path.join(tmp, 'research', 'www', 'sheets')
        os.makedirs(sh)
        open(os.path.join(sh, '20261221.html'), 'w').write('<p>x</p>')
        try:
            cmd_sweep(A)
            raise AssertionError('쓴 목록이 비었는데 안 멈춤')
        except SystemExit:
            pass
        assert not old
    finally:
        listing, now = keep
    print('selftest 통과')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['untrash', 'file', 'sweep', 'logsync', 'restore', 'selftest'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if a.cmd != 'selftest' and not a.dry and not drive.remote()[0]:
        print('드라이브 연결 없음 — 건너뜀'); return
    {'untrash': cmd_untrash, 'file': cmd_file, 'sweep': cmd_sweep, 'logsync': cmd_logsync, 'restore': cmd_restore, 'selftest': cmd_selftest}[a.cmd](a)


if __name__ == '__main__':
    main()
