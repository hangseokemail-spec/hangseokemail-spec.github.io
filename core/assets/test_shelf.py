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
tabs = {'목록': [list(HEAD), ['hf:' + C, '그림', '힉스필드', '', '', '오목', '', '', URL % (S.HOST, C), '미리보기 그림/x.jpg', '오목', '', '', '', '', '']], '정리 기록': []}
drive, sick = {}, set()


def api(method, path, body=None):
    if method == 'GET':
        return {'values': [r[:] for r in tabs['목록']]}
    if 'batchUpdate' in path:
        for d in body['data']:
            tabs['목록'][int(d['range'].split('J')[1]) - 1][9] = d['values'][0][0]
    else:
        tab = '정리 기록' if '%EC%A0%95' in path else '목록'
        tabs[tab] += [r[:] for r in body['values']]


def fetch(url, path):
    if any(s in url for s in sick):
        raise ValueError('덜 받음')
    open(path, 'w').write(url)
    return 10


S.D.sheets_api, S.fetch, S.drive_free_gb, S.disk_pct = api, fetch, lambda: 100, lambda: 10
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
    assert len(tabs['목록']) == 3 and len(drive) == 1                                  # 맨 처음은 몇 개만
    sick.add(B)
    S.cmd_run(run)
    S.cmd_run(run)
    names = [r[0] for r in tabs['목록']]
    assert len(names) == len(set(names)) == 5 and len(tabs['정리 기록']) == 2, names
    by = {r[0]: r for r in tabs['목록']}
    assert by['hf:' + A][9] == '그림/힉스필드/구구탑/20261224_구구탑_aaaaaaaa.png', by['hf:' + A]
    assert by['hf:' + C][9].endswith(' · 미리보기 그림/x.jpg') and list(drive)[0].startswith('그림/힉스필드/오목/')  # 앱이 쓰는 것 먼저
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
print('shelf 시험 통과')
