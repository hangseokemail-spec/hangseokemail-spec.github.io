#!/usr/bin/env python3
"""shelf.py 시험 — 가짜 시트와 드라이브로 (python3 core/assets/test_shelf.py)."""
import argparse
import glob
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shelf as S  # noqa: E402

A, B, C, X = ('%s-1111-4111-8111-111111111111' % (c * 8) for c in 'abcd')
URL = 'https://%s/user_x/hf_20261224_010203_%s.png'
HEAD = ['번호'] + [''] * 15
main = [list(HEAD), ['hf:' + C, '그림', '힉스필드', '', '', '오목', '', '', URL % (S.HOST, C), '미리보기 그림/x.jpg', '오목', '', '', '', '', '']]
drive, sick, sheet = {}, set(), []


def publish(st, rows):
    st['sheet'] = 'x'
    sheet[:] = [r[:] for r in rows]


def merge():
    """줍기가 하는 일: 서버 시트의 줄을 목록에 더하고 드라이브 위치를 적는다."""
    main.extend(r[:16] for r in sheet if r[0])
    where = {r[17]: r[18] for r in sheet if len(r) > 17 and r[17]}
    for r in main:
        r[9] = where.get(r[0], r[9])


def fetch(url, path):
    if any(s in url for s in sick):
        raise ValueError('덜 받음')
    open(path, 'w').write(url)
    return 10


S.read_list, S.publish, S.fetch, S.drive_free_gb, S.disk_pct = lambda: [r[:] for r in main], publish, fetch, lambda: 100, lambda: 10
S.put = lambda path, dest: drive.__setitem__(dest, open(path).read())


def item(uid, prompt, at, status='completed', **k):
    return dict(dict(id=uid, type='image', model='m', status=status, params={'prompt': prompt}, results={'rawUrl': URL % (S.HOST, uid)}, createdAt=at), **k)


with tempfile.TemporaryDirectory() as t:
    led, hub = t + '/l', t + '/h'
    raw, su = t + '/raw.json', t + '/su.txt'
    items = [item(A, '[구구탑] Sprite sheet', 1798000000.5), item(X, 'x', 1798000050, status='in_progress'),
             item(B, '', 1798000100, params={'prompt': '', 'model_url': 'https://h/' + A + '.glb'}, type='3d', model='3d_rigging')]
    json.dump({'items': items}, open(raw, 'w'))
    open(su, 'w').write(f'2026-12-25|우르릉|달빛 갯벌|2026-12-25T01:00:00Z|{A}\n')
    mk = argparse.Namespace(ledger=led, hf=[raw], suno=[su])
    S.cmd_make(mk)
    rows = json.load(open(glob.glob(led + '/assets/in/*.json')[0]))
    assert [r['app'] for r in rows] == ['구구탑', '구구탑', '우르릉 사냥단'], rows
    assert rows[0]['use'] == '동작' and rows[1]['kind'] == '3D'
    cur = json.load(open(led + '/assets/cursor.json'))
    assert cur['hf'] == 1798000049 and cur['suno'].startswith('2026-12-25'), cur     # 만드는 중인 것 앞에서 멈춤
    S.cmd_make(mk)
    assert len(glob.glob(led + '/assets/in/*.json')) == 1                             # 같은 것을 두 번 적지 않음

    run = argparse.Namespace(ledger=led, hub=hub, minutes=1)
    S.TRIAL = 1
    S.cmd_run(run)
    assert list(drive)[0].startswith('그림/힉스필드/오목/') and len(drive) == 1           # 맨 처음은 하나만, 앱이 쓰는 것 먼저
    assert [r[0] for r in sheet] == ['hf:' + A, 'hf:' + B, 'suno:' + A]
    merge()
    sick.add(B)
    S.cmd_run(run)
    merge()
    S.cmd_run(run)
    names = [r[0] for r in main]
    assert len(names) == len(set(names)) == 5 and sheet == [['']], (names, sheet)       # 옮긴 뒤에는 더할 것이 없음
    by = {r[0]: r for r in main}
    assert by['hf:' + A][9] == '그림/힉스필드/구구탑/20261224_구구탑_aaaaaaaa.png', by['hf:' + A]
    assert by['hf:' + C][9].endswith(' · 미리보기 그림/x.jpg')
    assert by['hf:' + B][9] == '' and by['suno:' + A][9] == ''
    S.cmd_run(run)
    st = json.load(open(led + '/assets/state.json'))
    assert st['given_up'] == 1 and st['left'] == 0, st                                 # 세 번 안 되면 그만
    assert not glob.glob(hub + '/core/signal/hq/inbox/*')

    def idle():
        try:
            S.cmd_idle(run)
        except SystemExit as e:
            return e.code == 0

    assert idle()                                                                      # 다 했으면 건너뜀
    cur['seen_at'] = '2026-01-01T00:00:00+09:00'
    json.dump(cur, open(led + '/assets/cursor.json', 'w'))
    assert not idle()
    S.cmd_run(run)
    S.cmd_run(run)
    assert len(glob.glob(hub + '/core/signal/hq/inbox/*자료실-줍기-멈춤.md')) == 1     # 멈춤 편지는 하루 한 장
    assert not S.wants_file(['hf:x'] + [''] * 7 + ['https://evil.example/a.png'] + [''] * 7)
import zipfile, io, xml.dom.minidom as M  # noqa: E401,E402
z = zipfile.ZipFile(io.BytesIO(S.xlsx([['=1+1', '', '3:4', '<a&b>']])))
assert all(M.parseString(z.read(n)) for n in z.namelist()) and b'>=1+1<' in z.read('xl/worksheets/sheet1.xml')
print('shelf 시험 통과')
