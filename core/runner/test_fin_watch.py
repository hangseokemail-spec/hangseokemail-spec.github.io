#!/usr/bin/env python3
"""fin_watch.py 시험 — python3 core/runner/test_fin_watch.py (표준 라이브러리만, 임시 허브)."""
import datetime as dt, json, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a_handoff as H
import fin_watch as F

HERE = os.path.dirname(os.path.abspath(__file__))
Q = lambda *a: None  # noqa: E731


def hub():
    d = tempfile.mkdtemp()
    for x in ('core/a', 'core/b/inbox/done', 'core/ops/ui_probe', 'core/b/results/20261223'):
        os.makedirs(os.path.join(d, x))
    real = json.load(open(os.path.join(HERE, '..', 'a', 'HANDOFF.json'), encoding='utf-8'))
    real['jobs'] += real.pop('quiet_stopped', [])   # 1/2 멈춘 다섯 몫
    real['jobs'] += real.pop('fin_stopped', [])   # 금융 멈춤(core/tools/fin_stop.py) 중에도 장치는 전체 표로 시험
    json.dump(real, open(os.path.join(d, 'core', 'a', 'HANDOFF.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump({'usMarketClosed': ['2026-12-25']}, open(os.path.join(d, 'projects.json'), 'w'))
    return d


def t(s):
    return dt.datetime.fromisoformat(s).replace(tzinfo=H.KST)


def ids(d, s):
    return [j['id'] for _, j, _ in F.plan(d, t(s))]


def put(d, p, x=''):
    with open(os.path.join(d, p), 'w', encoding='utf-8') as f:
        f.write(x)


ok = 0
d = hub()
assert ids(d, '2026-12-23T06:50') == []; ok += 1                       # 마감 + 10분 전엔 안 씀
assert ids(d, '2026-12-23T06:51') == ['fin-brain']; ok += 1
put(d, 'core/b/results/20261223/금융-brain-A.md')
assert ids(d, '2026-12-23T06:51') == []; ok += 1                       # A가 남겼으면 안 씀
n = F.run(d, t('2026-12-23T08:20'), say=Q)
assert n == ['20261223-0810-A한도-fin-etf.md'], n; ok += 1
txt = open(os.path.join(d, 'core/b/inbox', n[0]), encoding='utf-8').read()
assert '아침 확인 한 장이 마감 08:10' in txt and 'LIMIT.json' not in txt and 'fin_watch.py' in txt and '20261223' in txt and '<날짜>' not in txt; ok += 1
assert ids(d, '2026-12-23T08:21') == []; ok += 1                       # 두 번 안 씀
os.rename(os.path.join(d, 'core/b/inbox', n[0]), os.path.join(d, 'core/b/inbox/done', n[0]))
assert ids(d, '2026-12-23T08:22') == []; ok += 1
assert ids(d, '2026-12-23T08:45') == ['fin-brief']; ok += 1            # 화면 점검 결과가 없으면 B가 봄
put(d, 'core/ops/ui_probe/2026-12-23-brief.json', '{"ok": false}')
assert ids(d, '2026-12-23T08:45') == ['fin-brief']; ok += 1            # 문제가 있으면 B가 봄
put(d, 'core/ops/ui_probe/2026-12-23-brief.json', '{"ok": true}')
assert ids(d, '2026-12-23T08:45') == []; ok += 1                       # 서버가 정상으로 봤으면 안 씀
put(d, 'core/ops/ui_probe/2026-12-23-market.json', '{"ok": true}')
assert ids(d, '2026-12-23T09:20') == ['fin-flow']; ok += 1             # 카드도 서버가 봄, 흐름은 화면이 아니라 그대로
assert 'fin-brain' not in ids(hub(), '2026-12-23T11:15'); ok += 1      # 4시간 넘게 지난 몫은 다시 안 부름
assert 'fin-brief' not in ids(hub(), '2026-12-26T08:45'); ok += 1      # 미국 휴장 다음 날은 판이 없음
assert 'fin-brief' not in ids(hub(), '2026-12-21T08:45'); ok += 1      # 월요일
print(f'fin_watch 시험 통과 {ok}')
