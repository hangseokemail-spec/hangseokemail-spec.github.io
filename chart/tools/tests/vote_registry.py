# 등록부 신호 묶음(투표, 2026-12-14 — 합의 core/council/2026-12-14-ensemble/final.md, 정리 chart/TURNPTS.md 17절) 대조 검사.
#   1) 누적 검정 N 118 · 회차 tests 118 · 회차 숫자(후보·기각·판단 불가)가 신호 목록과 맞는지,
#   2) 신호 4개의 상태·판정과 nums의 계수·t가 결과 파일(result_vote_buy·result_vote_sell, 사전 점검)과 같은지(계수와 t를 바꿔 적지 않았는지),
#   3) 새 표시가 없는지(4개 모두 shown·shadow 아님, 참고 명단 그대로),
#   4) □ 매수 보류 참고 약점 칸 끝 문장 = xref.VOTE_HOLD_WEAK(숫자 없는 고정 문장).
# 돌리기: python3 chart/tools/tests/vote_registry.py  (어긋나면 종료 코드 1)
import json, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'chart', 'tools'))
import xref as XR
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding='utf-8'))
REG = J('chart/data/xsig_registry.json')
B = J('chart/db/turnpts/result_vote_buy.json'); S = J('chart/db/turnpts/result_vote_sell.json')
PB = J('chart/db/turnpts/vote_precheck_buy.json'); PS = J('chart/db/turnpts/vote_precheck_sell.json')
bad = []


def need(c, m):
    print(('  통과 ' if c else '  실패 ') + m)
    if not c: bad.append(m)


def same(a, b, d=2):
    return a is not None and b is not None and round(float(a), d) == round(float(b), d)


need(REG['N_tests'] == 118 == B['N'] == S['N'], f"누적 검정 N {REG['N_tests']} = 결과 파일 N 118")
rd = next(x for x in REG['rounds'] if x.get('id') == '2026-12-turnpts')
T = [s for s in REG['signals'] if s.get('round') == rd['id'] and s.get('status') != 'prereg']
need(rd['tests'] == 118, f"회차 tests {rd['tests']} = 118")
need(rd['candidates'] == len(T), f"회차 후보 {rd['candidates']} = 신호 {len(T)}")
need(rd['rejected'] == sum(s['status'] == 'rejected' for s in T), f"회차 기각 {rd['rejected']}")
need(rd.get('inconclusive') == sum(s['status'] == 'inconclusive' for s in T), f"회차 판단 불가 {rd.get('inconclusive')}")
need(rd['buy'] == sum(s['turn'] == 'buy' for s in T) and rd['sell'] == sum(s['turn'] == 'sell' for s in T), '회차 매수·매도 수')
V = rd.get('vote') or {}
need(V.get('ids') == ['vote_buy_fam', 'vote_dose_buy', 'vote_sell_fam', 'vote_dose_sell'], '회차 vote 칸 신호 4개')

sg = {s['id']: s for s in REG['signals']}
for k in V.get('ids', []):
    need(k in sg and sg[k].get('set') == 'vote' and sg[k]['status'] not in ('shown', 'shadow') and not sg[k].get('shown_at'), f'{k} 새 표시 없음(set vote, 상태 {sg.get(k, {}).get("status")})')

# 매수 묶음
c = B['cands']['vote_buy_fam']; n = sg['vote_buy_fam']['nums']; vb = B['verdict']['vote_buy_fam']
need(sg['vote_buy_fam']['status'] == 'rejected' and vb['pass'] is False and vb['opposite_sign_significant'] is True, 'vote_buy_fam 반대 부호 유의 → 기록만(rejected)')
for nm, src in (('p2', c['p2']['all']), ('p2_is', c['p2']['is']), ('p2_oos', c['p2']['oos'])):
    need(same(n[nm][0], src['coef']) and same(n[nm][1], src['t']), f"vote_buy_fam {nm} 계수 {n[nm][0]}·t {n[nm][1]} = 결과 {src['coef']}·{src['t']}")
need(same(n['indep_t'], c['p2_indep']['t']), 'vote_buy_fam 독립 t')
ad = c['extra']['all']['vote_minus_one']; need(same(n['added'][0], ad['coef'], 3) and same(n['added'][1], ad['t']), 'vote_buy_fam 추가 계수')
need(same(n['perm_p_upper'], B['perm']['vote']['coef']['p_upper'], 3), 'vote_buy_fam 자리바꿈 p')
need(round(n['hold_overlap'], 2) == round(PB['hold_overlap']['share_any_hold_on'], 2), 'vote_buy_fam 매수 보류 겹침 86%')
need(n['K'] == B['K'] == PB['K']['final'], 'vote_buy_fam K')
d = B['cands']['vote_dose_buy']; n = sg['vote_dose_buy']['nums']
need(same(n['slope'][0], d['all']['h']['coef'], 3) and same(n['slope'][1], d['all']['t_used']), 'vote_dose_buy 기울기 계수·t(반기 군집)')
need(same(n['slope_is'][1], d['is']['t_used']) and same(n['slope_oos'][1], d['oos']['t_used']), 'vote_dose_buy 안/밖 t')
need(all(same(n['dummies'][k], d['dummies_all'][k]['coef'], 3) for k in ('F1', 'F2', 'F3+')), 'vote_dose_buy F=1·2·3+')
need(sg['vote_dose_buy']['status'] == 'rejected' and B['verdict']['vote_dose_buy']['pass'] is False, 'vote_dose_buy 기각')

# 매도 묶음
m = S['verdict']['vote_sell_fam']; n = sg['vote_sell_fam']['nums']
for nm, src in (('p2', m['main_p2_dnfirst']['all']), ('p2_is', m['main_p2_dnfirst']['is']), ('p2_oos', m['main_p2_dnfirst']['oos'])):
    need(same(n[nm][0], src['coef'], 3) and same(n[nm][1], src['t']), f"vote_sell_fam {nm} 계수 {n[nm][0]}·t {n[nm][1]} = 결과 {src['coef']}·{src['t']}")
need(same(n['mde_pp'], PS['mde']['mde_pp']) and PS['mde']['mde_pp'] > 4 and '검정력 부족' in PS['mde']['label'], '매도 최소 탐지 효과 4.24%p > 4%p(검정력 부족)')
for k in ('vote_sell_fam', 'vote_dose_sell'):
    need(sg[k]['status'] == 'inconclusive' and '판단 불가' in sg[k]['verdict'] and '효과 없음' not in sg[k]['verdict'], f"{k} 판단 불가('효과 없음' 아님)")
d = S['verdict']['vote_dose_sell']; n = sg['vote_dose_sell']['nums']
need(same(n['slope'][0], d['slope_all_h']['coef'], 3) and same(n['slope'][1], d['slope_all_h']['t']), 'vote_dose_sell 기울기 계수·t')
need(same(n['slope_is'][0], d['is_h']['coef'], 3) and same(n['slope_oos'][0], d['oos_h']['coef'], 3), 'vote_dose_sell 안/밖 계수')
need(same(n['slope_is'][1], d['is_h']['t']) and same(n['slope_oos'][1], d['oos_h']['t']), 'vote_dose_sell 안/밖 t(반기 군집 — 전체와 같은 군집)')
need(n['monotone'] is False and d['monotone'] is False, 'vote_dose_sell F 단조 아님')

# □ 약점 고정 문장
hold = next(x for x in REG['ref']['items'] if x['id'] == 'hold_ref')
need(hold['weak'][-1] == XR.VOTE_HOLD_WEAK, '□ 약점 칸 끝 = xref.VOTE_HOLD_WEAK')
need(not re.search(r'\d', XR.VOTE_HOLD_WEAK.replace('2026.12.11', '')), '고정 문장에 통계 숫자 없음(자료 날짜만)')
need([x['id'] for x in REG['ref']['items']] == ['buy_ref', 'hold_ref'] and REG['ref']['version'] == '2026-12-14 v1', '참고 명단·버전 그대로')

print('결과:', '모두 통과' if not bad else f'실패 {len(bad)}건')
sys.exit(1 if bad else 0)
