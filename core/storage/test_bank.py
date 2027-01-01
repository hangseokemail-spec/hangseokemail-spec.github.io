#!/usr/bin/env python3
"""석스뱅크 시험: 설명 없이는 안 받음, 바뀐 것만 넘김, 넘긴 가지에는 bank-in만, 시트가 열림. python3 core/storage/test_bank.py"""
import argparse, io, json, os, subprocess, sys, tarfile, tempfile, zipfile
import xml.dom.minidom
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bank


def ns(**k):
    return argparse.Namespace(**k)


with tempfile.TemporaryDirectory() as t:
    box, led, bare = (os.path.join(t, x) for x in ('box', 'led', 'hangseokemail-spec/seoks-ledger.git'))
    os.makedirs(box + '/tech'); os.makedirs(led + '/bank')
    subprocess.run(['git', 'init', '-q', '--bare', bare], check=True)
    subprocess.run(['git', 'init', '-q', led], check=True)
    subprocess.run(['git', '-C', led, 'remote', 'add', 'origin', bare], check=True)
    open(box + '/tech/가.csv', 'w').write('1,2')
    open(box + '/남.txt', 'w').write('설명 없음')
    open(box + '/열쇠.txt', 'w').write('sk-ant-' + 'a' * 30)
    # 기사 주소의 risk-of-…는 키가 아니고, 키는 앞에 무엇이 붙어도 막는다(가짜 키)
    mix, low = 'aB3' * 14, 'ab3' * 14
    for body in ('https://a.com/reduced-the-ri' + 'sk-of-death-by-half-in-patients-with-cancer', 'https://a.com/mu' + 'sk-hints-at-future-of-the-starship-program'):
        open(t + '/글.txt', 'w').write(body)
        assert not bank.secret(t + '/글.txt'), body
    for k in ('sk-ant-' + low, 'sk-' + mix, 'sk-' + low, 'sk-proj-' + mix, 'sk-or-v1-' + low, *(f'sk-{x}-' + ('a' * 15 + y) * 2 + mix for x in ('proj', 'svcacct', 'admin') for y in '_-'), 'AIza' + mix, 'ghp_' + mix, 'github_pat_' + mix, 'xoxb-' + low, '123456789:AA' + mix):
        for w in ('{}', 'KEY={}', 'a_{}', '키{}', '\\n{}', 'k%3D{}', 'token{}', '"{}"'):
            open(t + '/글.txt', 'w').write(w.format(k))
            assert bank.secret(t + '/글.txt'), w + k[:8]
    add = dict(box=box, tags='', src='', ledger=led)
    assert bank.cmd_add(ns(path=box + '/tech', kind='시험 결과', name='시험', what='짧음', use='', **add)) == 2, '설명이 짧으면 안 받음'
    assert bank.cmd_add(ns(path=box + '/tech', kind='없는 종류', name='가 시험', what='무엇이 들었는지 길게 적음 열두 자', use='다음 시험 전', **add)) == 2
    assert bank.cmd_add(ns(path=box + '/열쇠.txt', kind='글', name='열쇠 글', what='무엇이 들었는지 길게 적음 열두 자', use='다음 시험 전', **add)) == 2, '키는 안 받음'
    assert bank.cmd_add(ns(path=box + '/tech', kind='시험 결과', name='가 시험', what='무엇이 들었는지 길게 적음 열두 자', use='다음 시험 전', **add)) == 0
    assert bank.bare(sorted(bank.scan(box)), bank.notes_in(box)) == ['남.txt', '열쇠.txt'], '폴더 설명은 아래에 걸림'
    s = ns(box=box, ledger=led, branch='claude/x-bank', source='시험', mb=50, over='')
    # 공개 저장소로는 절대 넘기지 않음(임시 폴더의 가짜 저장소로만 본다)
    pub, open_ = os.path.join(t, 'hangseokemail-spec/공개.git'), os.path.join(t, 'open')
    subprocess.run(['git', 'init', '-q', '--bare', pub], check=True)
    subprocess.run(['git', 'init', '-q', open_], check=True)
    subprocess.run(['git', '-C', open_, 'remote', 'add', 'origin', pub], check=True)
    try:
        bank.cmd_send(ns(**dict(vars(s), ledger=open_)))
        raise AssertionError('공개 저장소로 넘김')
    except SystemExit as e:
        assert '멈춤' in str(e)
    assert not subprocess.run(['git', '-C', pub, 'for-each-ref'], capture_output=True, text=True).stdout
    os.makedirs(box + '/uploads'); open(box + '/uploads/안본것', 'w').write('화면'); open(box + '/uploads/계좌', 'w').write('화면')
    assert bank.cmd_stay(ns(path=box + '/uploads/계좌', why='계좌 화면', box=box)) == 0 and 'uploads/계좌' not in bank.scan(box)
    assert bank.cmd_send(s) == 0 and bank.cmd_send(s) == 4, '서버가 가져가기 전에는 덮어쓰지 않음'
    show = lambda p: subprocess.run(['git', '-C', bare, 'show', 'claude/x-bank:' + p], capture_output=True, check=True).stdout
    assert show('').decode().split()[-1] == 'bank-in/'
    m = json.loads(show('bank-in/manifest.json'))
    assert set(m['files']) == {'tech/가.csv', '남.txt'} and len(m['notes']) == 1 and '열쇠.txt' not in m['files']
    tarfile.open(fileobj=io.BytesIO(show('bank-in/000.tar'))).extractall(t + '/out', filter='data')
    assert bank.md5(t + '/out/tech/가.csv') == m['files']['tech/가.csv']['md5']
    up = {k: dict(v, id='D1') for k, v in m['files'].items()}
    bank.save(led + '/bank/올림/시험.json', up)
    bank.merge_notes(led, '시험', m['notes'], up)
    assert set(bank.changed(box, led, '시험')[0]) == {'uploads/안본것'}; os.remove(box + '/uploads/안본것')
    assert bank.changed(box, led, '시험')[0] == {}, '넣은 것은 다시 넘기지 않음'
    r = bank.rows(led)[0]
    assert r['개수'] == 1 and r['자리'].endswith('시험/tech')
    bank.cmd_used(ns(id=r['번호'], where='글 가', ledger=led))
    bank.merge_notes(led, '시험', m['notes'], up)
    assert bank.rows(led)[0]['쓴곳'] == ['글 가'], '다시 넣어도 쓴 곳이 남음'
    bank.save(led + '/bank/자리.json', {'갈래': [{'번호': 'a', '이름': '카드', '무엇': '무', '쓸곳': '쓸', '드라이브': ['리포트'], '시간': 48}, {'번호': 'b', '이름': '없는 것', '무엇': '무', '쓸곳': '쓸', '장부': ['없음']},
                                                   {'번호': 'c', '이름': '끈 것', '무엇': '무', '쓸곳': '쓸', '장부': ['bank'], '작업': ['j']}]})
    os.makedirs(led + '/새폴더')
    tree = bank.tree_sum([('리포트/a.pdf', 5, '2026-01-01 00:00'), ('모르는/b', 1, '2026-01-01 00:00')], 4)
    g = bank.measure(led, tree, {'j': {'name': 'j', 'enabled': False}}, {}, {})
    assert [g[k]['상태'] for k in 'abc'] == ['늦음', '비었음', '멈춤'], g
    os.makedirs(t + '/사건/안'); [open(t + '/사건/' + n, 'w').write('x') for n in ('1.jsonl', '2.jsonl', '안/3')]
    assert bank.disk_sum(t + '/사건')['사건']['개수'] == 3, '폴더 바로 아래 파일도 셈'
    its = [('공용 자료실/성/a.png', 1, ''), ('공용 자료실/성/b.png', 1, '')]
    assert bank.peek(its, '공용 자료실/성') == {'개수': 2, '보기': ['a.png', 'b.png']}
    assert bank.unknown(led, tree) == ['드라이브 AI/모르는', '장부 새폴더']
    z = zipfile.ZipFile(io.BytesIO(bank.book(bank.sheets(led, {'갈래': g, '모름': ['가'], '잰때': '2026-12-31T21:00'}))))
    for n in z.namelist():
        xml.dom.minidom.parseString(z.read(n))
    if len(sys.argv) > 1:
        open(sys.argv[1], 'wb').write(bank.book(bank.sheets(led, {'갈래': g, '모름': ['가'], '잰때': '2026-12-31T21:00'})))
print('통과')
