#!/usr/bin/env python3
"""brief_clean.py 시험 — 텔레그램이 빠진 날에도 X·한경은 오늘 판 기준인가.  python3 core/runner/test_brief_clean.py <news-data 폴더>
news-data(비공개)의 tools/shadow_triage.py를 써야 해서 폴더가 없으면 건너뛴다. 네트워크 없음."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ND = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', '..', 'news-data')
if not os.path.exists(os.path.join(ND, 'tools', 'shadow_triage.py')):
    sys.exit(print('news-data 폴더가 없어 건너뜀'))

T = tempfile.mkdtemp()
nd, led = os.path.join(T, 'nd'), os.path.join(T, 'led')
ED = '2026-12-10'   # 목요일 — 지난 날짜라 '소화 중' 창에 걸리지 않는다


def put(p, d):
    p = os.path.join(nd, 'data', 'raw', p)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(d, open(p, 'w'))


def tg(day):
    put(f'{day}/telegram.json', {'chats': [{'title': '방', 'messages': [{'id': 1, 'text': f'텔레그램 {day} ' + '가' * 30, 'views': 999}]}]})


def run(*a):
    r = subprocess.run([sys.executable, os.path.join(HERE, 'brief_clean.py'), '--nd', nd, '--ledger', led, '--date', ED, *a], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    d = os.path.join(led, 'digest', 'clean', f'{ED}-am')
    text = ''.join(open(os.path.join(d, f)).read() for f in os.listdir(d) if f.startswith('chunk-'))
    return json.load(open(os.path.join(d, 'clean.done'))), text, r.stdout


try:
    shutil.copytree(os.path.join(ND, 'tools'), os.path.join(nd, 'tools'))
    tg('2026-12-09')
    for d in ('2026-12-08', '2026-12-09'):
        put(f'{d}/x_evening.json', {'posts': [{'url': f'https://x.com/{d}', 'text': f'엑스 {d} ' + '나' * 30, 'views': 9999}]})
        put(f'{d}/hankyung_evening.json', {'articles': [{'title': f'한경 {d}', 'summary': '요약'}]})
    done, text, _ = run()
    assert done['stale'] is True and done['src_date'] == '2026-12-09', done
    assert '엑스 2026-12-09' in text and '한경 2026-12-09' in text and '12-08' not in text, text
    assert '텔레그램 2026-12-09' in text and done['x_files'] == ['2026-12-09']
    assert '할 일 없음' in run()[2]                       # 오늘 텔레그램이 아직 없으면 그대로
    tg(ED)
    done, text, _ = run()                                  # 들어오면 다시 만든다
    assert 'stale' not in done and f'텔레그램 {ED}' in text and '엑스 2026-12-09' in text, done
    assert '이미 정리됨' in run()[2]
    print('brief_clean 시험 통과')
finally:
    shutil.rmtree(T, ignore_errors=True)
