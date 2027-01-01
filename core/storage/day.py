#!/usr/bin/env python3
"""매일 만든 것과 모은 것을 드라이브에 날짜와 갈래별로 쌓는다(1/2 06:21 석스님 "지금 매일매일 정리한 자료는 구글 드라이브에 차고차곡 잘 쌓아놔").
  day.py run --ledger <장부>     빠진 날을 차례로 채움(어제까지). AI를 부르지 않음. 서버에서만
  day.py todo --ledger <장부>    0 = 할 일 없음(실행기 skip_if)
그날 장부 main에서 새로 생기거나 바뀐 파일을 그날 끝의 내용 그대로 올리고, 드라이브에서 잰 지문이 맞아야 했다고 적는다(장부 bank/하루.json).
자리: AI/원장 보관/매일 정리/<연>/<월>/<일>/<갈래>/. 아는 갈래(GROUPS)만 여기에 두고, 나머지(계좌, 학교, 가족, 운영 기록)는 모두 「매일 정리 (석스님만)」에 둔다.
어느 쪽도 공유 링크를 만들지 않는다. 키로 보이는 파일은 어느 쪽에도 올리지 않고 이름만 장부에 적는다. 드라이브와 서버의 것을 지우는 코드는 없다."""
import argparse, collections, datetime as dt, os, re, subprocess, sys, tarfile, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bank as B

START = '2027-01-01'
OPEN, MINE = 'AI/원장 보관/매일 정리', 'AI/원장 보관/매일 정리 (석스님만)'
MANY = 150          # 이보다 많은 갈래는 파일마다 올리면 오래 걸려 한 묶음으로
GROUPS = [          # 먼저 맞는 것. (갈래, 장부 자리, 무엇)
    ('소재 소화', r'daily/(소화|map|inbox)/', '소재함에 넣으신 것을 읽고 정리한 결과, 하루를 엮은 그림, 원문'),
    ('석스랩 정리', r'magazine/', '생명과학, 기술, 바이오, 물건 소재를 주제별로 묶은 것'),
    ('AI에게 물은 것', r'daily/ask/', 'AI끼리 대조하고 검토한 물음과 답'),
    ('Seoks Daily', r'daily/', 'Seoks Daily의 글감 차례, 초안, 통과 기록, 낸 판'),
    ('Seoks Call과 매매 시험', r'future/', '그날의 답과 채점, 매매 시험 장부, 가설'),
    ('실적과 공시', r'(radar|filings)/', '실적 발표 녹취, 회사별 숫자, 공시 원문'),
    ('리포트와 정보원', r'(reports|digest)/', '읽은 리포트의 요지와 모은 글의 정리'),
    ('시장 숫자', r'snap/', '증권사 창구의 수급, 순위, 환율 같은 그날의 값'),
    ('글과 원고', r'(tistory|polish|threads)/', '까보니와 스레드에 쓴 글과 기록'),
]
PRIV = re.compile(r'(magazine|daily/(소화|inbox|map|답))/')      # 석스님 메모와 학교, 가족 이야기가 섞일 수 있는 갈래는 이름과 상관없이 석스님만 보는 곳으로
OWN = re.compile(r'가족|학생|학교|계좌|보유|잔고|진료|건강|아이들|family|school|student|wealth|private|비공개', re.I)      # 아는 갈래 안이라도 이름에 이것이 있으면 석스님만 보는 곳으로
SKIP = re.compile(r'^bank/|(^|/)(\.|__pycache__/|node_modules/)|\.(tmp|lock)$')


def mirror():
    return os.path.join(os.environ.get('RUNNER_ROOT') or '/srv/seoks', 'backup/mirror/seoks-ledger.git')   # 작업 사본은 지난 기록이 없다(depth 1)


def git(*a):
    return subprocess.run(['git', '-c', 'core.quotepath=off', '-C', mirror(), *a], capture_output=True, check=True, timeout=600).stdout


def edge(day):
    """그날 0시(한국) 바로 앞의 main 커밋."""
    return git('rev-list', '-1', '--first-parent', f'--before={day}T00:00:00+09:00', 'refs/heads/main').decode().strip()


def after(day):
    return (dt.date.fromisoformat(day) + dt.timedelta(1)).isoformat()


def group(p):
    for name, rx, what in GROUPS:
        if re.match(rx, p) and not OWN.search(p):
            return MINE if PRIV.match(p) else OPEN, name, what
    return MINE, p.split('/')[0] if '/' in p else '그 밖', ''


def due(led):
    done, day, out = B.load(os.path.join(led, 'bank/하루.json'), {}).get('날', {}), START, []
    while day < f'{B.now():%Y-%m-%d}':
        if not done.get(day, {}).get('됨'):
            out.append(day)
        day = after(day)
    return sorted(out, key=lambda x: done.get(x, {}).get('실패', 0))      # 막힌 날이 다음 날들을 세우지 않게 뒤로


def files_of(day):
    a, b = edge(day), edge(after(day))
    if not a or not b:
        raise RuntimeError('그날의 장부 기록을 거울에서 못 찾음')
    ps = [p for p in git('diff', '--name-only', '--no-renames', '--diff-filter=AM', '-z', a, b).decode().split('\0') if p]
    return b, [p for p in ps if not SKIP.search(p)], [p for p in ps if SKIP.search(p)]


def unpack(rev, paths, to):
    """그날 끝의 내용 그대로. 이름이 길어도 되게 한 번에 200개씩."""
    for i in range(0, len(paths), 200):
        p = subprocess.Popen(['git', '-C', mirror(), '--literal-pathspecs', 'archive', '--format=tar', rev, '--', *paths[i:i + 200]], stdout=subprocess.PIPE)
        with tarfile.open(fileobj=p.stdout, mode='r|') as tf:
            tf.extractall(to, filter='data')
        if p.wait():
            raise RuntimeError('장부에서 꺼내지 못함')


def up(stage, dest):
    """stage를 통째로 올리고 드라이브에서 다시 잰 크기와 지문이 모두 맞으면 True."""
    want = {os.path.relpath(f, stage): (os.path.getsize(f), B.md5(f)) for f in B.walk(stage)}
    B.rc(['copy', stage, '@R:' + dest, '--checksum', '--transfers', '3', '--drive-chunk-size', '16M'])
    got = {g['Path']: (g['Size'], (g.get('Hashes') or {}).get('md5')) for g in B.listing(dest)}
    return all(got.get(k) == v for k, v in want.items())


def one(day):
    rev, paths, off = files_of(day)
    rec = {'커밋': rev, '갈래': {}, '키로 보여 뺌': [], '빈 파일': 0, '석스뱅크 장부와 숨은 파일이라 뺌': off[:50], '그렇게 뺀 수': len(off)}
    with tempfile.TemporaryDirectory(prefix='day-') as tmp:
        raw = os.path.join(tmp, 'raw')
        os.makedirs(raw)
        unpack(rev, paths, raw)
        by = collections.defaultdict(list)
        for p in paths:
            f = os.path.join(raw, p)
            if not os.path.isfile(f) or os.path.islink(f):
                continue
            if not os.path.getsize(f):
                rec['빈 파일'] += 1
            elif B.secret(f):
                rec['키로 보여 뺌'].append(p)
            else:
                by[group(p)].append(p)
        for root in (OPEN, MINE):
            gs = sorted((k, v) for k, v in by.items() if k[0] == root)
            if not gs:
                continue
            stage, lines = os.path.join(tmp, 'open' if root == OPEN else 'mine'), [f'# {day} 정리한 자료', '']
            for (_, name, what), ps in gs:
                d = os.path.join(stage, name)
                os.makedirs(d)
                if len(ps) > MANY:
                    with tarfile.open(os.path.join(d, f'{name}.tar.gz'), 'w:gz') as tf:
                        for p in ps:
                            tf.add(os.path.join(raw, p), p)
                else:
                    for p in ps:
                        os.makedirs(os.path.dirname(os.path.join(d, p)), exist_ok=True)
                        os.replace(os.path.join(raw, p), os.path.join(d, p))
                lines += [f'## {name} ({len(ps)}개)', *([what] if what else []), *[f'- {p}' for p in ps[:MANY]], *([f'- 그 밖 {len(ps) - MANY}개는 묶음 안에'] if len(ps) > MANY else []), '']
                rec['갈래'][name] = {'개수': len(ps), '자리': root}
            with open(os.path.join(stage, '설명.md'), 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines))
            dest = f"{root}/{day[:4]}/{day[5:7]}/{day[8:]}"
            if not up(stage, dest):
                raise RuntimeError('드라이브의 지문이 다름')
    return rec


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['run', 'todo']); ap.add_argument('--ledger', required=True); ap.add_argument('--max', type=int, default=3)
    a = ap.parse_args()
    days = due(a.ledger)
    if a.cmd == 'todo':
        return 1 if days else 0
    B.only_private(a.ledger)
    p = os.path.join(a.ledger, 'bank/하루.json')
    tip, bad = int(git('log', '-1', '--format=%ct', 'refs/heads/main')), 0
    here = [x for x in days if tip >= dt.datetime.fromisoformat(after(x) + 'T00:00:00+09:00').timestamp()]
    if len(here) < len(days):
        print('거울이 아직 안 온 날은 다음 회차에:', ', '.join(x for x in days if x not in here))
    for day in here[:a.max]:
        book = B.load(p, {'날': {}})
        try:
            rec = dict(one(day), 됨=True, 때=B.stamp())
            print(day, '쌓음', sum(g['개수'] for g in rec['갈래'].values()), '개, 키로 보여 뺌', len(rec['키로 보여 뺌']))
        except Exception as e:
            bad += 1
            rec = {'됨': False, '때': B.stamp(), '까닭': f'{type(e).__name__} {str(e)[:160]}', '실패': book['날'].get(day, {}).get('실패', 0) + 1}
            print(day, '실패', type(e).__name__)
        book['날'][day] = rec
        held = B.load(os.path.join(os.environ.get('RUNNER_ROOT') or '/srv/seoks', 'state/offload_held.json'), None)
        if held:
            book['서버에 남긴 키로 보이는 파일'] = held
        B.save(p, book)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
