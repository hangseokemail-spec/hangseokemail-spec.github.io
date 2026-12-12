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
  restore 12/12 밤 report-global이 리포트함 반영완료/글로벌로 옮겨 버린 원문을 글로벌 원래 자리로 되돌림(한 번, 장부 reports/global/index.json의 path)
장부(비공개 seoks-ledger): research/files.jsonl (옮김·버림·되돌림 한 줄씩).

  python3 "$RUNNER_HUB/core/research/files.py" file|sweep|restore --ledger . [--dry]
  python3 core/research/files.py selftest
"""
import argparse, datetime as dt, glob, json, os, re, sys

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
    cut = week_start()
    ids = used_ids(a.ledger)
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
    assert got_at({'ModTime': '2026-12-11T07:30:00Z'}) < dt.datetime(2026, 12, 14, tzinfo=KST)
    print('selftest 통과')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['file', 'sweep', 'restore', 'selftest'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if a.cmd != 'selftest' and not a.dry and not drive.remote()[0]:
        print('드라이브 연결 없음 — 건너뜀'); return
    {'file': cmd_file, 'sweep': cmd_sweep, 'restore': cmd_restore, 'selftest': cmd_selftest}[a.cmd](a)


if __name__ == '__main__':
    main()
