#!/usr/bin/env python3
"""옛 시세 관문 시험: python3 core/brief/tools/test_px_gate.py
가짜 풀로 실제 lock.py --lock과 fresh_propagate.gate를 돌린다. 저장소에는 쓰지 않는다(--out, 임시 폴더)."""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path[:0] = [HERE, os.path.join(ROOT, 'core', 'data'), os.path.join(ROOT, 'core', 'tools')]
TMP = tempfile.mkdtemp()
os.environ.update(PRICE_POOL_DIR=os.path.join(TMP, 'prices'), SEOKS_DATA_DIR=os.path.join(TMP, 'data'))
os.environ.pop('RUNNER_ROOT', None)
import prices  # noqa: E402
import numfill as N  # noqa: E402
import px_gate as G  # noqa: E402
import vix  # noqa: E402

BARS = os.path.join(TMP, 'prices', 'bars')
os.makedirs(BARS)
SYMS = ('^GSPC', '^NDX', '^VIX', '^TNX', 'NVDA', 'AAPL')


def pool(last, skip=(), syms=SYMS):
    """last까지의 미국 거래일 봉. skip 날짜는 빈다."""
    d, rows, i = dt.date(2026, 9, 1), [], 0
    while d.isoformat() <= last:
        if prices.us_open(d):
            i += 1
            if d.isoformat() not in skip:
                rows.append({'date': d.isoformat(), 'open': None, 'high': None, 'low': None, 'close': 100.0 + i, 'adjclose': 100.0 + i, 'volume': 1, 'div': 0, 'split': 0})
        d += dt.timedelta(days=1)
    for s in syms:
        prices.write_bars(os.path.join(BARS, prices.fname(s) + '.csv'), rows)
    N._CACHE.clear()


def nums(asof, *toks):
    return N.fill({'t': ' '.join(f'⟦{t}⟧' for t in toks)}, asof)[1]


# 판 날짜 → 기준일: 반일장(12/24)은 거래일, 성탄절·주말은 건너뜀
for e, want in (('2026-12-24', '2026-12-23'), ('2026-12-25', '2026-12-24'), ('2026-12-28', '2026-12-24'), ('2026-12-29', '2026-12-28'), ('2026-11-28', '2026-11-27'), ('2026-11-27', '2026-11-25')):
    assert G.expected(e) == want, (e, G.expected(e))

T = ('spx|d1|pct1', 'px:NVDA|d1|pct1', 'vix|last|num1', 'px:AAPL|last|usd')
pool('2026-12-24')
assert G.check(nums('2026-12-24', *T), '2026-12-24') == ([], {})
pool('2026-12-23')
p, s = G.check(nums('2026-12-24', *T), '2026-12-24')
assert len(p) == 2 and len(s) == 4, (p, s)
# 종목 하나만 늦음 / 가운데 날이 빠짐(하루 등락만 틀리고 끝 값은 맞음)
pool('2026-12-24'); pool('2026-12-23', syms=('NVDA',))
p, s = G.check(nums('2026-12-24', *T), '2026-12-24')
assert not p and list(s.values()) == ['NVDA 2026-12-23']
pool('2026-12-24'); pool('2026-12-24', skip=('2026-12-23',), syms=('^VIX',))
n = nums('2026-12-24', 'vix|last|num1', 'vix|d1|num2')
p, s = G.check(n, '2026-12-24')
assert not p and list(s.values()) == ['^VIX 2026-12-23 빠짐'], s
assert G.drop_moves(n, '2026-12-24') == ['^VIX'] and all(x['mv'] is None for x in n.values())
# 빈 VIX 날은 CBOE 공식 종가로 풀에 다시 들어간다
assert vix.overlay_pool({'2026-12-23': 17.35}) == [('2026-12-23', None, 17.35)]
N._CACHE.clear()
assert N.load_rows('px:^VIX', '2026-12-24')[0][-2] == ('2026-12-23', 17.35)
assert not G.check(nums('2026-12-24', 'vix|d1|num2'), '2026-12-24')[1]
# 채권만 쉬는 날의 금리 지수, 미국 밖 시세는 막지 않음
pool('2026-11-11'); pool('2026-11-10', syms=('^TNX',))
assert G.check(nums('2026-11-11', 'us10y|last|num2'), '2026-11-11') == ([], {})
assert not any(G.is_us(x) for x in ('005930.KS', 'KRW=X', 'CL=F', '^KS11', 'DX-Y.NYB', 'ASML.AS'))
# 글에 없는 10년물을 채워 넣음
pool('2026-12-24')
n = nums('2026-12-24', 'spx|last|num0')
assert 'us10y' in G.pin(n, '2026-12-24') and any(x['tok'] == 'us10y|last|num2' and x.get('mv') for x in n.values())
assert G.pin(n, '2026-12-24') == []

# 실제 잠금: 12/25 판(12/24 반일장 종가)
FRONT = json.load(open(os.path.join(ROOT, 'core/brief/hold/2026-12-24/front.json'), encoding='utf-8'))


def only_px(o):   # 카드·지표 장부가 없는 자리에서도 끝까지 잠기게, 시세가 아닌 토큰은 시세 토큰으로 바꾼다
    if isinstance(o, str):
        return re.sub(r'⟦([^⟧]*)⟧', lambda m: m.group(0) if (N.spec_of(m.group(1).split('|')[0]) or {}).get('series', '').startswith('px:') else '⟦px:NVDA|d1|pct1⟧', o)
    return {k: only_px(v) for k, v in o.items()} if isinstance(o, dict) else [only_px(v) for v in o] if isinstance(o, list) else o


FRONT = only_px(FRONT)


def lock(tag, hm, *more):
    out = os.path.join(TMP, tag)
    src = os.path.join(TMP, 'src'); os.makedirs(src, exist_ok=True)
    json.dump(FRONT, open(os.path.join(src, 'front.json'), 'w'), ensure_ascii=False)
    r = subprocess.run([sys.executable, os.path.join(HERE, 'lock.py'), '--lock', '--date', '2026-12-25', '--src', src, '--out', out,
                        '--now', f'2026-12-25T{hm}', *more], capture_output=True, text=True, cwd=ROOT)
    p = os.path.join(out, 'core/brief/locked/2026-12-25.json')
    return r, json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None


def old_px(r):
    return '옛 시세(' in r.stdout


syms = {N.spec_of(t.split('|')[0].strip('⟦'))['series'][3:] for _, t in N.tokens(FRONT) if (N.spec_of(t.split('|')[0].strip('⟦')) or {}).get('series', '').startswith('px:')} | set(SYMS)
pool('2026-12-23', syms=syms)
r, d = lock('a', '08:20')
assert r.returncode == 1 and d is None and '옛 시세(풀)' in r.stdout, r.stdout + r.stderr
r, d = lock('a2', '09:30')
assert d is None and '옛 시세(풀)' in r.stdout          # 시간이 지나도 옛 종가로는 안 잠김
pool('2026-12-24', syms=syms)
r, d = lock('b', '08:23')
assert r.returncode == 0 and d and not old_px(r), r.stdout + r.stderr   # 반일장 종가가 들어오면 바로 잠김
assert d['asof'] == '2026-12-24' and not [e for e in d['checks']['hard'] if e.startswith('옛 시세')]
assert all(x['asof'] == '2026-12-24' for x in d['nums'].values() if (x.get('tok') or '').startswith(('px:NVDA|', 'spx|')))
one = next(t.strip('⟦').split('|')[0][3:] for _, t in N.tokens(FRONT) if t.strip('⟦').startswith('px:') and G.is_us(t.strip('⟦').split('|')[0][3:]) and '^' not in t)
pool('2026-12-23', syms=(one,))
r, d = lock('c', '08:20', '--allow')
assert any(e.startswith('옛 시세(종목)') and one in e for e in d['checks']['hard'])
r, d = lock('c2', '08:41', '--allow')
assert not any(e.startswith('옛 시세') for e in d['checks']['hard'])
assert {x['d'] for x in d['nums'].values() if (x.get('tok') or '').startswith(f'px:{one}|')} == {'확인 중'}
# VIX만 늦음(지수·종목은 기준일 종가): 08:40까지 기다리고 그 뒤엔 VIX 칸만 비워 잠근다
pool('2026-12-24', syms=syms); pool('2026-12-23', syms=('^VIX',))
assert G.pool_late('2026-12-24') == []
r, d = lock('v', '08:39')
assert r.returncode == 1 and d is None and '옛 시세(종목)' in r.stdout
r, d = lock('v2', '08:41')
assert r.returncode == 0 and d, r.stdout
hv = {k: x for k, x in d['nums'].items() if (x.get('tok') or '').startswith('vix|')}
assert hv and all(x['d'] == '확인 중' and x['v'] is None and x['mv'] is None for x in hv.values())
assert all(x['d'] != '확인 중' for x in d['nums'].values() if not (x.get('tok') or '').startswith('vix|'))
assert any(e.startswith('확인 중이 문장 가운데') and 'meaning' in e for e in d['checks']['soft']), d['checks']['soft'][:5]
# 낸 뒤 fresh-propagate: 아직 옛 값이면 그대로, 기준일 값이 들어오면 채움
import fresh_propagate as F  # noqa: E402
d['published_at'] = 'x'
eh = os.path.join(TMP, 'edhub'); ep = os.path.join(eh, 'core/brief/editions/2026-12-25.json')
os.makedirs(os.path.dirname(ep)); os.makedirs(os.path.join(eh, 'core/signal/hq/inbox'))
json.dump(d, open(ep, 'w', encoding='utf-8'), ensure_ascii=False)
F.HUB = eh
F.brief('2026-12-25', False)
now_ = json.load(open(ep, encoding='utf-8'))['nums']
assert all(now_[k]['d'] == '확인 중' for k in hv)
pool('2026-12-24', syms=syms); F.brief('2026-12-25', False)
now_ = json.load(open(ep, encoding='utf-8'))['nums']
assert all(now_[k]['asof'] == '2026-12-24' and not now_[k].get('hold') and now_[k]['mv'] for k in hv)
pool('2026-12-23', syms=syms)
r, d = lock('e', '11:50', '--deadline')
assert d and all(x['d'] == '확인 중' for x in d['nums'].values() if (x.get('tok') or '').startswith(('px:NVDA|', 'spx|')))

# 08:15 관문 알림
hub = os.path.join(TMP, 'hub')
os.makedirs(os.path.join(hub, 'core/signal/hq/inbox')); os.makedirs(os.path.join(hub, 'core/tools'))
os.symlink(os.path.join(ROOT, 'core/publish'), os.path.join(hub, 'core/publish'))
os.symlink(os.path.join(ROOT, 'core/calendar.json'), os.path.join(hub, 'core/calendar.json'))
open(os.path.join(hub, 'core/tools/late_fill.py'), 'w').close()
F.HUB, F.NOW = hub, dt.datetime(2026, 12, 25, 8, 15, tzinfo=F.KST)
os.environ['RUNNER_ROOT'] = os.path.join(TMP, 'runner')
note = os.path.join(hub, 'core/notify/out/브리프-옛시세-2026-12-25.md')
q = os.path.join(TMP, 'runner/state/queue/prices-daily')
pool('2026-12-24'); F.gate(False)
assert not os.path.exists(note) and not os.path.exists(q)
pool('2026-12-23'); F.gate(False); F.gate(False)
txt = open(note, encoding='utf-8').read()
assert '12/23 종가' in txt and '12/24 종가' in txt and os.path.exists(q), txt
assert len(os.listdir(os.path.join(hub, 'core/signal/hq/inbox'))) == 1
os.remove(q)
assert not G.wake(dt.datetime.now(F.KST).replace(hour=8, minute=20)) and not os.path.exists(q)   # 방금 깨웠으면 다시 안 깨움
print(txt)
print('옛 시세 관문 시험 통과')
