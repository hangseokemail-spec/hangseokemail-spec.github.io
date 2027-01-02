#!/usr/bin/env python3
"""a_handoff.py 시험 — python3 core/runner/test_a_handoff.py (표준 라이브러리만, 임시 허브)."""
import datetime as dt, json, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a_handoff as H

KST = H.KST
HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.path.join(HERE, '..', 'a', 'HANDOFF.json')


def hub(until, twin=False):
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, 'core', 'a'))
    os.makedirs(os.path.join(d, 'core', 'b', 'inbox', 'done'))
    real = json.load(open(REAL, encoding='utf-8'))
    real['jobs'] = real.pop('quiet_stopped', []) + real['jobs']   # 1/2 멈춘 다섯 몫
    real['jobs'] += real.pop('brief_stopped', [])   # 12/30 밤 브리프를 멈춤. 다시 켤 때도 이 규칙이 맞는지 계속 본다
    real['jobs'] += real.pop('fin_stopped', [])   # 금융 멈춤(core/tools/fin_stop.py) 중에도 장치는 전체 표로 시험
    if not twin:   # 이어받기 몫(12/29)은 13)에서 따로 본다
        real['jobs'] = [j for j in real['jobs'] if j.get('if') != 'a_low']
    for j in real['jobs']:   # 늘 B가 하는 몫은 12)에서 따로 본다
        j.pop('share_from', None)
        if j['id'] == 'order-exec': j['at'] = ['12:17', '21:17']   # 1/2부터 하루 한 번. 장치는 두 번 도는 표로 시험
    json.dump(real, open(os.path.join(d, 'core', 'a', 'HANDOFF.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump({'until': until}, open(os.path.join(d, 'core', 'a', 'LIMIT.json'), 'w'))
    return d


def t(s):
    return dt.datetime.fromisoformat(s).replace(tzinfo=KST)


ok = 0
# 1) 표시 없음 → 아무것도 안 함
d = hub('')
assert H.plan(d, t('2026-12-14T08:00')) == []; ok += 1
# 2) 지난 표시 → 안 함
d = hub('2026-12-14T07:00+09:00')
assert H.plan(d, t('2026-12-14T08:00')) == []; ok += 1
# 3) 12/14 08:16 표시(until 20:00) → 새벽 세 몫 모두, '할 때: 바로'
d = hub('2026-12-14T20:00+09:00')
names = H.run(d, t('2026-12-14T08:16'), say=lambda *a: None)
assert not any('duet-' in n for n in names); names  # 12/24 맥박 파일 없음 → 듀엣 몫 안 씀
names = [n for n in names if 'duet-' not in n and 'cover-studio' not in n]  # 12/20 듀엣 점검·대행 몫, 12/21 그림실 안전망은 따로
assert names == ['20261214-0450-A한도-digest.md', '20261214-0547-A한도-research.md'], names; ok += 1
txt = open(os.path.join(d, 'core', 'b', 'inbox', names[1]), encoding='utf-8').read()
assert '- 할 때: 바로' in txt and '20261214.html' in txt and '- 급함: 즉시' in txt; ok += 1
# 4) 다시 돌려도 새로 안 씀, done으로 옮겨도 안 씀
assert H.plan(d, t('2026-12-14T08:30')) == []; ok += 1
os.rename(os.path.join(d, 'core', 'b', 'inbox', names[0]), os.path.join(d, 'core', 'b', 'inbox', 'done', names[0]))
assert [n for n, _, _ in H.plan(d, t('2026-12-14T09:00')) if 'duet-' not in n] == []; ok += 1
# 5) 전날 밤 표시(until 다음날 05:00) → 00:10엔 아무것도(미리 안 씀), 04:40에도 없음, 04:55엔 04:50 몫
d = hub('2026-12-15T05:00Z')   # Z 꼴도 읽음(= 14:00 KST)
d = hub('2026-12-15T05:00+09:00')
assert H.run(d, t('2026-12-15T00:10'), say=lambda *a: None) == []; ok += 1
assert H.run(d, t('2026-12-15T04:40'), say=lambda *a: None) == []; ok += 1
assert H.run(d, t('2026-12-15T04:55'), say=lambda *a: None) == ['20261215-0450-A한도-digest.md']; ok += 1
txt = open(os.path.join(d, 'core', 'b', 'inbox', '20261215-0450-A한도-digest.md'), encoding='utf-8').read()
assert '- 할 때: 바로' in txt; ok += 1
# 5-1) since — 오후에 걸린 한도는 아침 몫을 안 넘김
d = hub('2026-12-15T20:00+09:00')
lp = os.path.join(d, 'core', 'a', 'LIMIT.json')
json.dump({'until': '2026-12-15 20:00 KST', 'since': '2026-12-15T05:00+09:00'}, open(lp, 'w'))
assert set(n for n, _, _ in H.plan(d, t('2026-12-15T15:00')) if 'duet-' not in n) == {'20261215-0547-A한도-research.md', '20261215-0540-A한도-brief-front.md',
    '20261215-0657-A한도-brief-judge.md', '20261215-0805-A한도-brief-fix.md', '20261215-1217-A한도-order-exec.md',
    '20261215-0937-A한도-command-pickup.md', '20261215-1137-A한도-command-pickup.md', '20261215-1337-A한도-command-pickup.md',
    # 12/20 더한 몫(화요일 05:00 뒤 ~ 15:00)
    '20261215-0556-A한도-hyunhwang-comment.md', '20261215-0713-A한도-picker-sector.md', '20261215-0747-A한도-freshness.md',
    '20261215-1023-A한도-radar-all.md', '20261215-0546-A한도-cover-studio-am.md',
    '20261215-0920-A한도-grok.md', '20261215-0641-A한도-fin-brain.md', '20261215-0810-A한도-fin-etf.md', '20261215-0835-A한도-fin-brief.md', '20261215-0850-A한도-fin-flow.md', '20261215-0910-A한도-fin-cards.md', '20261215-1105-A한도-fin-fresh.md'}, H.plan(d, t('2026-12-15T15:00')); ok += 1
# 5-2) Z 꼴·못 읽는 until 경고
assert H.parse_t('2026-12-15T05:00Z').astimezone(KST).hour == 14; ok += 1
json.dump({'until': '내일 저녁'}, open(lp, 'w'))
w = []
assert H.run(d, t('2026-12-15T15:00'), say=lambda *a: w.append(a)) == [] and w and '못 읽음' in str(w[0]); ok += 1
# 6) 시험 모드는 파일을 안 씀
d = hub('2026-12-14T20:00+09:00')
H.run(d, t('2026-12-14T08:16'), dry=True, say=lambda *a: None)
assert os.listdir(os.path.join(d, 'core', 'b', 'inbox')) == ['done']; ok += 1
# 7) 깨진 LIMIT.json·HANDOFF.json에도 죽지 않음
open(os.path.join(d, 'core', 'a', 'LIMIT.json'), 'w').write('{깨짐')
assert H.plan(d, t('2026-12-14T08:16')) == []; ok += 1
d = hub('2026-12-14T20:00+09:00')
json.dump({'jobs': [{'id': 'x'}, {'at': '05:00'}, {'id': 'y', 'at': '06:00', 'days': [6]}, {'id': 'z', 'at': '06:00', 'days': []}]}, open(os.path.join(d, 'core', 'a', 'HANDOFF.json'), 'w'))
assert H.plan(d, t('2026-12-14T08:16')) == []; ok += 1  # 12/14는 월(0) — days [6]·[]는 빠짐
# 8) 월요일(12/14)엔 브리프 몫(화~토) 없음, 여러 시각 몫은 시각마다 한 장(12/14 A인계 ④-1)
d = hub('2026-12-15T20:00+09:00')
ns = [n for n, _, _ in H.plan(d, t('2026-12-14T22:00'))]
# 12/20: 카드 받기(vooy-take)는 A 예약이 화~토만 돌아 월요일엔 안 넘김, 저녁 소화 18:50·레이더 22:53은 넘김
assert not any('brief' in n or 'vooy-take' in n for n in ns) and '20261214-2117-A한도-order-exec.md' in ns and '20261214-1850-A한도-digest-pm.md' in ns, ns; ok += 1
d = hub('2026-12-16T20:00+09:00')
ns = [n for n, _, _ in H.plan(d, t('2026-12-15T23:00'))]
assert '20261215-1843-A한도-vooy-take.md' in ns and '20261215-2043-A한도-vooy-take.md' in ns and '20261215-2253-A한도-radar-top50.md' in ns, ns; ok += 1
# 9) 자동 표시(12/20) — 맥박 파일이 없으면 안 함
d = hub('')
pp = os.path.join(d, 'core', 'a', 'pulse.json')
assert H.auto_check(d, t('2026-12-19T10:00')) is None; ok += 1
# 토 10:00, 맥박 09:30 → 안 함 / 맥박 07:30 → 켬(until 월 20:00, since 07:30)
json.dump({'at': '2026-12-19T09:30+09:00'}, open(pp, 'w'))
assert H.auto_check(d, t('2026-12-19T10:00')) is None; ok += 1
json.dump({'at': '2026-12-19T07:30+09:00'}, open(pp, 'w'))
r = H.auto_check(d, t('2026-12-19T10:00'))
assert r and r[0] == 'set' and r[1] == t('2026-12-21T20:00') and r[2] == t('2026-12-19T07:30'), r; ok += 1
# 창 밖(목요일)은 맥박이 오래돼도 안 함
assert H.auto_check(d, t('2026-12-17T10:00')) is None; ok += 1
# 창이 막 열린 토 00:30 — 지난주 맥박(월 19:00)으로 바로 켜지지 않음, 02:20엔 켬(창 시작 기준 130분)
json.dump({'at': '2026-12-14T19:00+09:00'}, open(pp, 'w'))
assert H.auto_check(d, t('2026-12-19T00:30')) is None; ok += 1
r = H.auto_check(d, t('2026-12-19T02:20'))
assert r and r[0] == 'set' and r[2] == t('2026-12-19T00:00'), r; ok += 1
# run이 표시를 쓰고 같은 회차에 지난 몫을 넘김(since 뒤만)
w = H.run(d, t('2026-12-19T08:00'), say=lambda *a: None)
lim = json.load(open(os.path.join(d, 'core', 'a', 'LIMIT.json'), encoding='utf-8'))
assert lim['set_by'] == 'auto' and lim['until'].startswith('2026-12-21T20:00') and '20261219-0450-A한도-digest.md' in w and '20261219-0737-A한도-crit-weekly-1.md' in w and not any('seokonomy' in n for n in w), (lim, w); ok += 1
# 맥박이 다시 오면 자동 표시만 지움, 손 표시는 그대로
json.dump({'at': '2026-12-19T09:00+09:00'}, open(pp, 'w'))
r = H.auto_check(d, t('2026-12-19T09:05'))
assert r and r[0] == 'clear', r; ok += 1
H.auto(d, t('2026-12-19T09:05'), say=lambda *a: None)
assert H.limit_until(d, t('2026-12-19T09:06')) is None; ok += 1
H.write_limit(d, t('2026-12-21T20:00'), None, '손', '전략실', t('2026-12-19T09:10'))
json.dump({'at': '2026-12-19T09:30+09:00'}, open(pp, 'w'))
assert H.auto_check(d, t('2026-12-19T09:40')) is None and H.limit_until(d, t('2026-12-19T09:40')); ok += 1
# 월 20:00 지나면 저절로 꺼짐(A 복귀)
assert H.limit_until(d, t('2026-12-21T20:01')) is None and H.plan(d, t('2026-12-21T21:00')) == []; ok += 1
# 10) 매주 정해진 넘김(12/20) — 맥박 파일이 없어도 일 09:45에 켜지고 월 20:00에 꺼짐
WK = {'weekly': {'from': [6, '09:45'], 'to': [0, '20:00']}}
q = lambda *a: None
def whub(w=WK, until=''):
    d = hub(until)
    json.dump(w, open(os.path.join(d, 'core', 'a', 'WATCH.json'), 'w'))
    return d
lj = lambda d: json.load(open(os.path.join(d, 'core', 'a', 'LIMIT.json'), encoding='utf-8'))
d = whub()
for x in ('2026-12-26T12:00', '2026-12-27T09:44', '2026-12-28T20:00', '2026-12-30T10:00'):   # 창 밖
    assert H.auto_check(d, t(x)) is None, x
ok += 1
w = H.run(d, t('2026-12-27T09:50'), say=q)
assert lj(d)['set_by'] == 'weekly' and lj(d)['until'].startswith('2026-12-28T20:00') and lj(d)['since'].startswith('2026-12-27T09:45') and w == [], (lj(d), w); ok += 1
w = H.run(d, t('2026-12-27T12:20'), say=q)      # 09:45 전 몫은 안 넘기고 뒤 몫만
assert '20261227-1217-A한도-order-exec.md' in w and not any('seokonomy' in n or 'digest' in n for n in w), w; ok += 1
assert H.limit_until(d, t('2026-12-28T20:01')) is None and H.auto_check(d, t('2026-12-28T20:01')) is None; ok += 1
H.auto(d, t('2027-01-03T09:50'), say=q)         # 다음 주에도 다시
assert lj(d)['until'].startswith('2027-01-04T20:00'); ok += 1
H.write_limit(d, None, None, '손 해제', '손', t('2027-01-03T11:00'))     # 손으로 끄면 그 주엔 안 켜짐, 다음 주엔 켜짐
assert H.auto_check(d, t('2027-01-03T11:10')) is None and H.auto_check(d, t('2027-01-10T09:50'))[4] == 'weekly'; ok += 1
d = whub(dict(WK, weekly_skip=['2026-12-27']))  # 쉬는 주
assert H.auto_check(d, t('2026-12-27T10:00')) is None and H.auto_check(d, t('2027-01-03T10:00')); ok += 1
d = whub(until='2026-12-28T20:00+09:00')        # 손 표시가 이미 있으면 그대로
assert H.auto_check(d, t('2026-12-27T10:00')) is None; ok += 1
d = whub()                                      # 토요일에 A가 먼저 막혀 맥박으로 켜진 표시가 있으면 일요일 창이 덮지 않음
json.dump({'at': '2026-12-26T07:30+09:00'}, open(os.path.join(d, 'core', 'a', 'pulse.json'), 'w'))
H.auto(d, t('2026-12-26T10:00'), say=q)
assert lj(d)['set_by'] == 'auto' and H.auto_check(d, t('2026-12-27T09:50')) is None and lj(d)['since'].startswith('2026-12-26T07:30'); ok += 1

# 10) 창 끝 마무리(12/24 "서버 코드로") — until 지나면 한 번: 늦은 일감 취소·A가 받을 줄 편지·기록 줄·closed_for
d = hub('2026-12-21T20:00+09:00')
lp = os.path.join(d, 'core', 'a', 'LIMIT.json')
json.dump({'until': '2026-12-21T20:00+09:00', 'since': '2026-12-20T09:45+09:00'}, open(lp, 'w'))
ib = os.path.join(d, 'core', 'b', 'inbox')
open(os.path.join(ib, '20261221-2253-A한도-radar-top50.md'), 'w').write('# 늦게 생긴 몫\n')
open(os.path.join(ib, '20261221-1850-A한도-digest.md'), 'w').write('# 앞선 몫 — B가 끝내게 둠\n')
open(os.path.join(ib, '20261221-2117-A한도-order-exec.md'), 'w').write('처리: 12/21 21:20 B — 끝\n')
rd = os.path.join(d, 'core', 'b', 'results', '20261221'); os.makedirs(rd)
open(os.path.join(rd, 'A한도-order-exec-1217.md'), 'w').write('- 제 안: A — 포트 승격 확인\n- 전략실 몫: 없음\n- 제 안: A 보유 종목 비중 조정\n- 전략실 몫: 키 ghp_abcdefghijklmnop 바꾸기\n- 그냥 줄\n')
open(os.path.join(rd, '다른-결과.md'), 'w').write('- 제 안: A 이건 A한도 결과 아님\n')
assert H.close_due(d, t('2026-12-21T19:59')) is None; ok += 1                      # 아직 창 안
assert H.close_due(d, t('2026-12-25T20:01')) is None; ok += 1                      # 72시간 넘음
cp = H.close_plan(d, t('2026-12-21T20:10'))
assert cp[0] == ['20261221-2253-A한도-radar-top50.md'] and cp[3] == 1 and cp[2] == 2, cp; ok += 1
assert [l for _, l in cp[1]][0].startswith('- 제 안: A — 포트') and sum('옮기지 않은' in l for _, l in cp[1]) == 2 and not any('ghp_' in l or '비중' in l for _, l in cp[1]); ok += 1
w = H.run(d, t('2026-12-21T20:10'), say=lambda *a: None)
assert w == [], w; ok += 1                                                          # 창이 끝났으니 새 일감은 없음
assert os.path.exists(os.path.join(ib, 'done', '20261221-2253-A한도-radar-top50.md')) and not os.path.exists(os.path.join(ib, '20261221-2253-A한도-radar-top50.md')); ok += 1
assert open(os.path.join(ib, 'done', '20261221-2253-A한도-radar-top50.md'), encoding='utf-8').read().startswith('처리: '); ok += 1
assert os.path.exists(os.path.join(ib, '20261221-1850-A한도-digest.md')); ok += 1     # 앞선 몫은 그대로
hq = os.listdir(os.path.join(d, 'core', 'signal', 'hq', 'inbox'))
assert len(hq) == 1 and hq[0].endswith('-duet-A복귀-넘겨받을것.md'), hq; ok += 1
lt = open(os.path.join(d, 'core', 'signal', 'hq', 'inbox', hq[0]), encoding='utf-8').read()
assert '포트 승격' in lt and 'ghp_' not in lt and '비중' not in lt and '- 받는 곳: hq' in lt; ok += 1
log = open(os.path.join(d, 'core', 'a', 'duet_log.md'), encoding='utf-8').read()
assert 'A 복귀(서버)' in log and '취소한 일감 1' in log; ok += 1
assert json.load(open(lp))['closed_for'] == '2026-12-21T20:00+09:00' and H.close_due(d, t('2026-12-21T20:20')) is None; ok += 1   # 한 번만
# 모을 줄이 없으면 편지 없이 기록만
d = hub('2026-12-21T20:00+09:00')
H.close(d, t('2026-12-21T20:10'), say=lambda *a: None)
assert not os.path.exists(os.path.join(d, 'core', 'signal', 'hq', 'inbox')) and '편지 없음' in open(os.path.join(d, 'core', 'a', 'duet_log.md'), encoding='utf-8').read(); ok += 1
# 시험 모드는 아무것도 안 씀
d = hub('2026-12-21T20:00+09:00')
H.close(d, t('2026-12-21T20:10'), dry=True, say=lambda *a: None)
assert not os.path.exists(os.path.join(d, 'core', 'a', 'duet_log.md')) and H.close_due(d, t('2026-12-21T20:10')); ok += 1

# 11) 듀엣 A 멈춤 판정(12/24) — 듀엣 맥박이 살아 있거나 A 맥박이 살아 있으면 duet-share 안 씀, 둘 다 끊기면 씀
d = hub('2026-12-28T20:00+09:00')
pp = os.path.join(d, 'core', 'a', 'pulse.json'); dpp = os.path.join(d, 'core', 'a', 'duet_pulse.json')
json.dump({'from': [0, '20:00'], 'to': [0, '20:00'], 'window': {'from': [0, '20:00'], 'to': [0, '20:00']}, 'stale_min': 250, 'duet_stale_h': 7}, open(os.path.join(d, 'core', 'a', 'WATCH.json'), 'w'))
ds = lambda now: [n for n, _, _ in H.plan(d, t(now)) if 'duet-share' in n]
assert H.duet_down(d, t('2026-12-27T12:00')) is False and ds('2026-12-27T12:00') == []; ok += 1          # A 맥박 파일 없음 → 모름 → 안 깨움
json.dump({'at': '2026-12-27T11:30+09:00'}, open(pp, 'w'))
assert H.duet_down(d, t('2026-12-27T12:00')) is False and ds('2026-12-27T12:00') == []; ok += 1          # A 맥박 살아 있음(정해진 넘김 창이라도)
json.dump({'at': '2026-12-27T06:00+09:00'}, open(pp, 'w'))
assert H.duet_down(d, t('2026-12-27T12:00')) is True; ok += 1                                               # A 맥박 6시간 끊김, 듀엣 맥박 없음
assert ds('2026-12-27T12:00') == ['20261227-0837-A한도-duet-share.md', '20261227-1137-A한도-duet-share.md'], ds('2026-12-27T12:00'); ok += 1
json.dump({'at': '2026-12-27T10:00+09:00'}, open(dpp, 'w'))
assert H.duet_down(d, t('2026-12-27T12:00')) is False; ok += 1                                              # 듀엣 맥박이 7시간 안이면 살아 있음
json.dump({'at': '2026-12-27T03:00+09:00'}, open(dpp, 'w'))
assert H.duet_down(d, t('2026-12-27T12:00')) is True; ok += 1                                               # 듀엣 맥박도 오래됨
assert not any(j['id'] == 'duet-check' for j in json.load(open(REAL, encoding='utf-8'))['jobs']); ok += 1

# 12) 늘 B가 하는 몫(12/24 share_from) — 한도 표시가 없어도 제시각에 한 장, share_from 앞 회차·다른 몫은 안 씀
d = hub('')
hp = os.path.join(d, 'core', 'a', 'HANDOFF.json')
h = json.load(open(hp, encoding='utf-8'))
for j in h['jobs']:
    if j['id'] in ('radar-all', 'research'):
        j['share_from'] = '2026-12-24T18:00+09:00'
json.dump(h, open(hp, 'w', encoding='utf-8'), ensure_ascii=False)
assert H.plan(d, t('2026-12-24T18:30')) == [] and H.plan(d, t('2026-12-25T05:40')) == []; ok += 1
assert H.run(d, t('2026-12-25T10:30'), say=lambda *a: None) == ['20261225-0547-A한도-research.md', '20261225-1023-A한도-radar-all.md']; ok += 1
txt = open(os.path.join(d, 'core', 'b', 'inbox', '20261225-1023-A한도-radar-all.md'), encoding='utf-8').read()
assert '- 실행: B만' in txt and '늘 계정 B가 하는 몫' in txt and '한도 표시' not in txt and H.plan(d, t('2026-12-25T11:00')) == []; ok += 1
# 한도 표시가 켜져도 한 장, A 복귀 마무리가 share 몫은 취소하지 않고 나머지만 취소
json.dump({'until': '2026-12-28T20:00+09:00', 'since': '2026-12-27T09:45+09:00'}, open(os.path.join(d, 'core', 'a', 'LIMIT.json'), 'w'))
assert [n for n, _, _ in H.plan(d, t('2026-12-28T10:30'))].count('20261228-1023-A한도-radar-all.md') == 1; ok += 1
for n in ('20261229-1023-A한도-radar-all.md', '20261229-1217-A한도-order-exec.md'):
    open(os.path.join(d, 'core', 'b', 'inbox', n), 'w', encoding='utf-8').write('- 할 때: 바로\n')
assert H.close_plan(d, t('2026-12-28T20:10'))[0] == ['20261229-1217-A한도-order-exec.md']; ok += 1
# 13) 늘 B가 하는 몫이 150분 넘게 안 닫히면 본부에 편지 한 장(12/25 그록 — 결과가 초안 PR에만 있었음)
d = hub('')
hp = os.path.join(d, 'core', 'a', 'HANDOFF.json')
h = json.load(open(hp, encoding='utf-8'))
for j in h['jobs']:
    if j['id'] == 'radar-all':
        j['share_from'] = '2026-12-24T18:00+09:00'
json.dump(h, open(hp, 'w', encoding='utf-8'), ensure_ascii=False)
n = '20261225-1023-A한도-radar-all.md'; ip = os.path.join(d, 'core', 'b', 'inbox', n)
assert H.run(d, t('2026-12-25T10:30'), say=lambda *a: None) == [n]; ok += 1
open(os.path.join(d, 'core', 'b', 'inbox', '20261225-1217-A한도-order-exec.md'), 'w').write('늘 B 몫이 아님\n')
assert H.unfinished(d, t('2026-12-25T12:50')) == [] and [x[1] for x in H.unfinished(d, t('2026-12-25T15:30'))] == [n]; ok += 1
H.run(d, t('2026-12-25T15:30'), say=lambda *a: None)
lp = os.path.join(d, 'core', 'signal', 'hq', 'inbox', '20261225-1023-안끝남-radar-all.md')
assert '- 급함: 즉시' in open(lp, encoding='utf-8').read() and H.unfinished(d, t('2026-12-25T16:00')) == []; ok += 1
os.remove(lp); open(ip, 'a', encoding='utf-8').write('- 처리: 끝\n')
assert H.unfinished(d, t('2026-12-25T16:00')) == []; ok += 1
# 13-2) 끝났고 PR 합치기만 남은 일감: A가 없는 동안은 편지를 쓰지 않는다(1/1 같은 일로 B만 되풀이해 깨어남). A가 있으면 예전대로 알린다
open(ip, 'w', encoding='utf-8').write('- 할 때: 바로\n')
cp = os.path.join(d, 'core', 'claims', f'b-{n[:-3]}.json'); os.makedirs(os.path.dirname(cp), exist_ok=True)
lim = os.path.join(d, 'core', 'a', 'LIMIT.json')
for by, until, want in (('B 1', '2026-12-28T20:00+09:00', [n]), ('B 1 · 끝남, 허브 PR #9', '2026-12-28T20:00+09:00', []), ('B 1 · 끝남, 허브 PR #9', '', [n])):
    json.dump({'by': by, 'at': '', 'until': '2026-12-25T12:00+09:00'}, open(cp, 'w', encoding='utf-8'))
    json.dump({'until': until}, open(lim, 'w'))
    assert [x[1] for x in H.unfinished(d, t('2026-12-25T15:30'))] == [n] * len(want), (by, until); ok += 1
# 14) 계정 B 쉼 창(12/25 b_hold) — 창 안에는 hold: run 몫만, 끝나면 일마다 최근 회차 한 장, 끝난 뒤 회차는 평소대로
d = hub('')
hp = os.path.join(d, 'core', 'a', 'HANDOFF.json')
h = json.load(open(REAL, encoding='utf-8'))
h['jobs'] = [j for j in h['jobs'] if j.get('if') != 'a_low'] + [j for j in h.pop('quiet_stopped', []) if j.get('if') != 'a_low'] + h.pop('fin_stopped', []) + h.pop('to_server', [])      # 실제 넘김표가 바뀌어도(금융 멈춤·A 복귀) 시험은 12/25 모양으로
for j in h['jobs']:
    if j['id'] in ('newmodel', 'gmail-daily', 'command-pickup'):
        j['share_from'] = '2026-12-25T11:40+09:00'
json.dump(h, open(hp, 'w', encoding='utf-8'), ensure_ascii=False)
json.dump({'b_hold': {'since': '2026-12-25T22:15+09:00', 'until': '2026-12-28T20:00+09:00'}}, open(os.path.join(d, 'core', 'a', 'LIMIT.json'), 'w'))
names = lambda s: [n for n, _, _ in H.plan(d, t(s))]
assert not [n for n in names('2026-12-25T22:14') if '2253' in n] and names('2026-12-26T23:30') == [n for n in names('2026-12-26T23:30') if n < '20261225-2215']; ok += 1
assert [n for n in names('2026-12-27T19:00')] == ['20261227-0347-A한도-seokonomy-6.md'] and names('2026-12-28T19:59') == []; ok += 1
up = names('2026-12-28T20:01')
jobs = [n.split('-A한도-')[1] for n in up]
assert len(jobs) == len(set(jobs)) and {'20261228-1850-A한도-digest-pm.md', '20261228-1937-A한도-command-pickup.md', '20261226-0737-A한도-crit-weekly-1.md', '20261227-1343-A한도-picker-weekly.md', '20261228-1023-A한도-newmodel.md'} <= set(up) and 'seokonomy-6.md' not in jobs; ok += 1
assert '20261228-2141-A한도-gmail-daily.md' in names('2026-12-28T21:50') and names('2026-12-29T20:30') and not [n for n in names('2026-12-29T20:30') if n < '20261229']; ok += 1
open(os.path.join(d, 'core', 'b', 'inbox', '20261225-2141-A한도-gmail-daily.md'), 'w').write('- 할 때: 바로\n')
assert H.unfinished(d, t('2026-12-26T01:00')) == []; ok += 1
L = lambda rel, txt='', u='즉시', s='2026-12-26T10:00': H.hold_letter(d, t(s), rel, txt, u)
assert L('core/b/inbox/20261226-0900-가.md') == t('2026-12-28T20:00') and L('core/b/inbox/20261228-2010-가.md', s='2026-12-28T20:10') is None; ok += 1
assert L('core/b/inbox/20261226-0900-가.md', '- 보류 중에도: 예') is None and L('core/b/inbox/20261227-0347-A한도-seokonomy-6.md') is None and L('core/signal/hq/inbox/20261226-0900-가.md', u='즉시(선생님)') is None; ok += 1
H.run(d, t('2026-12-28T20:01'), say=lambda *a: None)
txt = open(os.path.join(d, 'core', 'b', 'inbox', '20261227-1343-A한도-picker-weekly.md'), encoding='utf-8').read()
assert '- 할 때: 2026-12-28 20:01' in txt and H.unfinished(d, t('2026-12-28T20:20')) == []; ok += 1      # 막 쓴 밀린 몫을 늦었다고 알리지 않음
assert '20261227-1343-A한도-picker-weekly.md' in [x[1] for x in H.unfinished(d, t('2026-12-28T22:40'))]; ok += 1
lp = os.path.join(d, 'core', 'a', 'LIMIT.json')
assert L('core/signal/hq/inbox/20261226-0900-가.md') is None and L('core/b/inbox/20261226-0900-가.md'); ok += 1      # letters_until이 없으면 hq 편지는 A로 바로
x = json.load(open(lp)); x['letters_until'] = '2026-12-28T20:00+09:00'; json.dump(x, open(lp, 'w'))
assert L('core/signal/hq/inbox/20261226-0900-가.md') == t('2026-12-28T20:00'); ok += 1
# 13) 남은 양으로 넘김(12/29)
def use(d, left, at, reset='2027-01-04T20:00:00+09:00'):
    os.makedirs(os.path.join(d, 'core', 'ops'), exist_ok=True)
    json.dump({'ais': [{'id': 'claude-a', 'at': at + '+09:00', 'windows': [{'name': '주간', 'left_pct': left, 'reset': reset}]}]}, open(os.path.join(d, 'core', 'ops', 'ai_usage_pc.json'), 'w'))
d = hub('2026-12-21T20:00+09:00', twin=True)
q = lambda *a: None
NEW = ('twin', 'brief-daily', 'brief-study')
mine = lambda s: [n for n, j, _ in H.plan(d, t(s)) if j['id'] in NEW]
use(d, 43, '2026-12-31T07:00:00')
assert H.auto_check(d, t('2026-12-31T07:30')) is None and not H.a_low(d, t('2026-12-31T07:30')) and mine('2026-12-31T07:30') == []; ok += 1
use(d, 8, '2026-12-31T07:00:00')
assert H.auto_check(d, t('2026-12-31T07:30')) is None and H.a_low(d, t('2026-12-31T07:30')) and mine('2026-12-31T07:30') == ['20261231-0541-A한도-brief-daily.md', '20261231-0705-A한도-brief-daily.md']; ok += 1      # 10% 아래는 준비만, 넘기지는 않음(브리프만 a_need로 먼저 가름)
use(d, 43, '2026-12-31T04:00:00')
assert H.auto_check(d, t('2026-12-31T07:30')) is None; ok += 1      # 넉넉하던 묵은 값으로는 안 켬
use(d, 8, '2026-12-31T04:00:00')
assert H.auto_check(d, t('2026-12-31T07:30'))[4] == 'usage'; ok += 1      # 10% 아래에서 집 PC가 꺼지면 켬
use(d, 1, '2026-12-30T22:00:00')
r = H.auto(d, t('2026-12-30T22:05'), say=q)
x = json.load(open(os.path.join(d, 'core', 'a', 'LIMIT.json')))
assert r[0] == 'set' and x['set_by'] == 'usage' and x['until'] == '2027-01-04T20:00+09:00' and H.auto_check(d, t('2026-12-30T22:10')) is None; ok += 1
x['b_hold'] = {'since': '2026-12-25T22:15+09:00', 'until': '2026-12-31T07:00+09:00'}
json.dump(x, open(os.path.join(d, 'core', 'a', 'LIMIT.json'), 'w'))
assert mine('2026-12-31T06:30') == [] and mine('2026-12-31T07:30') == ['20261231-0703-A한도-twin.md', '20261231-0705-A한도-brief-daily.md']; ok += 1      # B가 쉬는 05:41은 안 쓰고 07:05부터
x['since'] = '2026-12-31T07:17+09:00'; json.dump(x, open(os.path.join(d, 'core', 'a', 'LIMIT.json'), 'w'))
assert len(mine('2026-12-31T07:30')) == 2 and mine('2026-12-31T12:00') == ['20261231-1020-A한도-twin.md']; ok += 1      # 늦게 켜져도 직전 회차는 씀
assert '20270103-0511-A한도-brief-study.md' in mine('2027-01-03T05:30') and mine('2027-01-04T20:30') == []; ok += 1      # A가 새로 차면 멈춤
use(d, 60, '2026-12-31T08:00:00')
assert H.auto_check(d, t('2026-12-31T08:05'))[0] == 'clear'; ok += 1
H.write_limit(d, t('2027-01-04T20:00'), t('2027-01-03T09:45'), '매주', 'weekly', t('2027-01-03T09:50'))
use(d, 60, '2027-01-02T08:00:00')
assert mine('2027-01-03T10:30') == []; ok += 1      # 정해진 일요일 넘김만으로는 A 스레드 일을 또 하지 않음
H.write_limit(d, None, None, '손으로 끔', '전략실', t('2027-01-03T11:00')); use(d, 1, '2027-01-03T11:30:00')
assert H.usage_check(d, H.watch_conf(d), json.load(open(os.path.join(d, 'core', 'a', 'LIMIT.json'))), False, t('2027-01-03T11:35')) is None; ok += 1
J = [j for j in H.expand((lambda h: h['jobs'] + h.get('brief_stopped', []) + h.get('quiet_stopped', []))(json.load(open(REAL, encoding='utf-8')))) if j['id'] in NEW]
b = H.body(J[0], t('2026-12-31T07:20'), t('2026-12-31T07:20'), t('2027-01-04T20:00'))
assert len(J) == 10 and '- 실행: B만' in b and 'command/twin/이어받기.md' in b; ok += 1
# 14) A에 연산이 남아 있어도 B가 하던 일을 잇는 때(12/30)
d = hub('', twin=True)
_h = json.load(open(REAL, encoding='utf-8')); _h['jobs'] += _h.pop('brief_stopped', []) + _h.pop('quiet_stopped', []); json.dump(_h, open(os.path.join(d, 'core', 'a', 'HANDOFF.json'), 'w', encoding='utf-8'), ensure_ascii=False)   # 멈춘 브리프 몫도 넣어 시험
use(d, 14, '2026-12-31T06:50:00')
json.dump({'b_hold': {'since': '2026-12-25T22:15+09:00', 'until': '2026-12-31T07:00+09:00'}}, open(os.path.join(d, 'core', 'a', 'LIMIT.json'), 'w'))
assert mine('2026-12-31T06:59') == [] and mine('2026-12-31T07:04') == ['20261231-0703-A한도-twin.md']; ok += 1      # 브리프는 A가 하니 안 씀
assert '20270104-1620-A한도-twin.md' in mine('2027-01-04T16:30') and '20270104-2220-A한도-twin.md' not in mine('2027-01-04T22:30') and mine('2027-01-05T10:30') == []; ok += 1
assert H.twin_until(d, t('2026-12-31T06:59')) is None and H.twin_until(d, t('2026-12-31T07:04')) == t('2027-01-04T20:00') and H.twin_until(d, t('2027-01-04T20:00')) is None; ok += 1
H.run(d, t('2026-12-31T07:04'), say=q)
txt = open(os.path.join(d, 'core', 'b', 'inbox', '20261231-0703-A한도-twin.md'), encoding='utf-8').read()
assert '- 실행: B만' in txt and '바로 잇는 때' in txt and mine('2026-12-31T07:30') == ['20261231-0705-A한도-brief-daily.md']; ok += 1      # 12/31 07:05부터 듀엣이 멈춘 브리프를 B가 이음(12/30 21:01 석스님)
# 15) 브리프는 A가 끝까지 낼 연산이 없으면 시작 전에 B로(12/30)
use(d, 11, '2026-12-31T05:20:00')
assert H.brief_turn(d, t('2026-12-31T05:41')) == 'A' and '20261231-0541-A한도-brief-daily.md' not in mine('2026-12-31T05:45'); ok += 1      # B가 쉬면 A
use(d, 5, '2026-12-31T22:00:00')
assert H.brief_turn(d, t('2027-01-01T05:41')) == 'B' and '20270101-0541-A한도-brief-daily.md' in mine('2027-01-01T05:42'); ok += 1      # 묵은 값이어도
assert '20270103-0511-A한도-brief-study.md' in mine('2027-01-03T05:12') and H.brief_turn(d, t('2027-01-05T05:41')) == 'A' and mine('2027-01-05T05:45') == []; ok += 1      # 새로 차면 A
use(d, 40, '2027-01-01T05:20:00')
assert H.brief_turn(d, t('2027-01-01T05:41')) == 'B' and '20270101-0541-A한도-brief-daily.md' in mine('2027-01-01T05:42'); ok += 1      # 1/1~1/4는 A에 남아 있어도 B(12/30 17:36 석스님)
use(d, 40, '2027-01-05T05:20:00', '2027-01-11T20:00:00+09:00')
assert H.brief_turn(d, t('2027-01-05T05:41')) == 'A' and mine('2027-01-05T05:45') == []; ok += 1
use(d, 15, '2026-12-31T05:20:00')
assert H.brief_turn(d, t('2026-12-31T06:30')) == 'A' and H.brief_turn(d, t('2026-12-31T07:06')) == 'B' and H.brief_turn(d, t('2027-01-01T05:41')) == 'B'; ok += 1      # 하루 가까이 못 쟀으면 넉넉히 본다
print(f'a_handoff 시험 {ok}/{ok} 통과')
