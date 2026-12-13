# 등록부 'practice'(평소 매매 기준 시험, 2026-12-14) 7개 문장의 숫자가 결과 파일과 맞는지 검사 — 아스트라 검증(core/council/2026-12-14-practice/G_verify.json) nice_to_have.
# 결과 파일: chart/db/turnpts/result_practice_c.json · result_practice_d.json · result_elder_idx.json
# 돌리기: python3 chart/tools/tests/practice_registry.py  (어긋나면 종료 코드 1)
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding='utf-8'))
REG = J('chart/data/xsig_registry.json')


def find_practice(o):
    if isinstance(o, dict):
        if 'practice' in o and isinstance(o['practice'], dict):
            return o['practice']
        for v in o.values():
            r = find_practice(v)
            if r: return r
    elif isinstance(o, list):
        for v in o:
            r = find_practice(v)
            if r: return r
    return None


P = find_practice(REG)
C = J('chart/db/turnpts/result_practice_c.json')
D = J('chart/db/turnpts/result_practice_d.json')
E = J('chart/db/turnpts/result_elder_idx.json')
bad = []


def need(cond, msg):
    if not cond: bad.append(msg)


def has(line, s, iid):
    need(s in line, f'{iid}: 문장에 "{s}" 없음')


def f(v, d=1):   # 표시용: −(유니코드 빼기)·소수 d자리
    s = f'{abs(v):.{d}f}'
    return ('−' if v < 0 else '') + s


def fp(v, d=2):   # 부호 붙임(+/−)
    return ('+' if v > 0 else '') + f(v, d)


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v


need(P is not None, '등록부에 practice 칸 없음')
if P:
    items = {x['id']: x for x in P.get('items', [])}
    need(len(items) == 7, f'practice 항목 수 {len(items)} ≠ 7')
    for k in ('elder', 'exposure_value', 'pace_by_stage', 'calendar_4', 'dip_ladder', 'trend_trim', 'band_rebalance'):
        need(k in items, f'practice에 {k} 없음')
    need('확인하지 못했어요' in P.get('conclusion', ''), '결론이 검증 결과로 한정되지 않음(must_fix 6)')
    need('덜 들고 있는 것 자체' not in P.get('conclusion', ''), '결론에 낙폭 원인 단정이 남음')

    # 1) 엘더 임펄스 — 9개 종목
    if 'elder' in items:
        L = items['elder']['line']; T = E['tickers']
        bm = {t: T[t]['periods']['all']['B_minus_A_pct_of_A'] for t in T}
        need(all(num(v) for v in bm.values()), 'elder: B−A 값 결손')
        need(len(T) == 9, f'elder: 종목 {len(T)} ≠ 9')
        lose = sum(1 for v in bm.values() if v < 0)
        has(L, f'9개(SPY·QQQ·빅테크 7) 중 {lose}개', 'elder')
        has(L, f'{f(min(bm.values()), 2)}~+{max(bm.values()):.2f}%', 'elder')
        Cc = {t: T[t]['periods']['all']['C']['cagr_pct'] for t in T}; Dc = {t: T[t]['periods']['all']['D']['cagr_pct'] for t in T}
        Cm = {t: T[t]['periods']['all']['C']['mdd_pct'] for t in T}; Dm = {t: T[t]['periods']['all']['D']['mdd_pct'] for t in T}
        need(all(Cc[t] < Dc[t] for t in T), 'elder: 9개 모두 연 수익 낮음이 결과와 다름')
        need(all(Cm[t] > Dm[t] for t in T), 'elder: 낙폭이 줄었다가 결과와 다름')
        has(L, f'SPY {Cc["SPY"]:.1f}% vs 그냥 보유 {Dc["SPY"]:.1f}%', 'elder')

    # 2) 앱 비중 제안대로 — 2017~ SPY·QQQ
    tc = {x['id']: x for x in C['tests']}
    if 'exposure_value' in items:
        L = items['exposure_value']['line']; R = tc['exposure_value']['결과']
        for t in ('SPY', 'QQQ'):
            s, e = R[t]['2017~']['S_Picker']['연수익%'], R[t]['2017~']['E_고정']['연수익%']
            has(L, f'{t} {s:.2f}% vs {e:.2f}%', 'exposure_value')
            need(s < e, f'exposure_value: {t} 앱 제안이 고정보다 낮다는 말이 결과와 다름')
        has(L, f'SPY {R["SPY"]["낙폭개선_%p(+면 S가 작음)"]:.1f}%p, QQQ {R["QQQ"]["낙폭개선_%p(+면 S가 작음)"]:.1f}%p', 'exposure_value')
        need(tc['exposure_value']['판정'] == items['exposure_value']['verdict'], 'exposure_value: 판정 다름')

    # 3) 시장 단계로 매수 속도 — 전체 기간
    if 'pace_by_stage' in items:
        L = items['pace_by_stage']['line']; R = tc['pace_by_stage']['결과']
        rat = [R[t]['기간별']['전체']['최종비_S/A%'] for t in ('SPY', 'QQQ')]
        dd = [R[t]['기간별']['전체'][k] for t in ('SPY', 'QQQ') for k in ('TWR낙폭개선_%p', '계좌낙폭개선_%p')]
        has(L, f'{min(rat):.1f}~{max(rat):.1f}%', 'pace_by_stage')
        has(L, f'낙폭 개선 {min(dd):.1f}~{max(dd):.1f}%p', 'pace_by_stage')
        need(not any(R[t]['통과'] for t in ('SPY', 'QQQ')), 'pace_by_stage: 미달이 결과와 다름')

    # 4) 목돈 한 번에 vs 4주
    if 'calendar_4' in items:
        L = items['calendar_4']['line']; R = D['calendar_4']['by_target']
        need(all(R[t]['all_2004_2025']['mdd_impr_median_pp'] == 0 for t in ('SPY', 'QQQ')), 'calendar_4: 낙폭 개선 중앙값 0이 결과와 다름')
        has(L, f'SPY {f(R["SPY"]["all_2004_2025"]["ret_diff_median_pp"], 2)}%p·QQQ {f(R["QQQ"]["all_2004_2025"]["ret_diff_median_pp"], 2)}%p', 'calendar_4')
        need(D['calendar_4']['pass'] is False, 'calendar_4: 미달이 결과와 다름')

    # 5) 급락 대기 현금(사다리)
    if 'dip_ladder' in items:
        L = items['dip_ladder']['line']; R = D['dip_ladder']['by_target']
        has(L, f'SPY {f(R["SPY"]["all"]["ladder_minus_A_pct_of_A"], 1)}%, QQQ {f(R["QQQ"]["all"]["ladder_minus_A_pct_of_A"], 1)}%', 'dip_ladder')

    # 6) 40주선 이탈 절반 줄이기 — 종목 패널 중앙값
    if 'trend_trim' in items:
        L = items['trend_trim']['line']; R = D['trend_trim']['panel_median']['all']
        has(L, f'연 {f(R["cagr_diff_median_pp"], 1)}%p', 'trend_trim')
        has(L, f'낙폭 비율 {R["mdd_ratio_median"]:.2f}', 'trend_trim')

    # 7) 비중 맞추기 밴드
    if 'band_rebalance' in items:
        L = items['band_rebalance']['line']; R = tc['band_rebalance']['결과']
        fd = [R[t]['Fable']['연수익차_밴드-E_%p'][p] for t in ('SPY', 'QQQ') for p in ('전체', '전반', '후반')]
        has(L, f'연 {f(max(fd), 1)}~{f(min(fd), 1)}%p로 미달', 'band_rebalance')
        a5 = [R[t]['아스트라_vs_F']['아스트라밴드5'][p] for t in ('SPY', 'QQQ') for p in ('전반', '후반')]
        need(all(x['통과'] for x in a5), 'band_rebalance: 5%p 밴드 통과가 결과와 다름')
        has(L, f'매매 회전율 −{int(min(x["회전감소%"] for x in a5))}%', 'band_rebalance')
        has(L, f'연 수익 {fp(min(x["연수익차_%p"] for x in a5))}~{fp(max(x["연수익차_%p"] for x in a5))}%p', 'band_rebalance')
        has(L, '앱 목표로 시험한 결과이며 고정 목표와의 결합은 미검증', 'band_rebalance')
        has(L, '다음 주 다시 계산한 남은 초과분', 'band_rebalance')

for m in bad: print('어긋남:', m)
print('practice 대조', '통과' if not bad else f'실패 {len(bad)}건')
sys.exit(1 if bad else 0)
