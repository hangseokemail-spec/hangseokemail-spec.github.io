#!/usr/bin/env python3
"""뇌 로직 순서 섞기 — 발행물별 무게(core/thesis/imp_weights.json)를 읽어 순위 점수를 낸다.

- 브리프(일간) 파급력 50 : 선점 50 — core/brief/tools/brief_select.py `_rank`가 'brief'로 부른다.
- 석코노미(주간) 파급력 30 : 선점 70 — 석코노미 글감 고르기(주간 선정·인뎁스 후보 순위)는 'seokonomy'로 부른다.
- 조용한 선행 글 1~3위 매일 최소 1건 규칙(quiet_top3_min)은 브리프 칸에만 있다.
- 지표 M1~M9는 발행물별로 따로: core/thesis/brain_metrics/<날짜>.json = {"brief": {...}, "seokonomy": {...}} (metrics_doc).

카드에 imp.I(importance.py compute가 씀)가 없으면 옛 순서(score+impact) 그대로 — 화면·지면 변화 0.
설계 원본 core/council/2026-12-09-brain/final.md 3-1·9절 2번.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, 'imp_weights.json')
PUBS = ('brief', 'seokonomy')
METRICS = tuple(f'M{i}' for i in range(1, 10))
_DEFAULT = {'brief': {'impact': 0.5, 'preempt': 0.5, 'quiet_top3_min': 1}, 'seokonomy': {'impact': 0.3, 'preempt': 0.7}}


def _doc():
    try:
        with open(PATH, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


FALLBACK = os.path.join(HERE, 'brain_fallback.json')   # 비상 조건(final.md 5절) — brain_metrics.py guard가 켜고, 전략실이 손으로 끔


def fallback_on():
    """비상 전환이 켜져 있나 — 켜지면 새 순서·새 tscore·다시 꺼내기·Beta 쉼을 모두 끄고 옛 것으로(지면은 옛 순서)."""
    try:
        with open(FALLBACK, encoding='utf-8') as f:
            return bool((json.load(f) or {}).get('on'))
    except (OSError, ValueError):
        return False


REGIME = os.path.join(HERE, 'memory', 'regime.json')   # 국면 깃발(memory.py — CUSUM>4 또는 늦음 2주 5건 초과, 4주)


def regime_on(date):
    """국면 전환 깃발이 그 날짜에 켜져 있나(final.md 3-5 국면 전환) — 적용일(브리프) 전·비상 전환 중엔 거짓.
    켜지면: triage 조용한 후보 20→30자리, importance L_src를 사전값 쪽으로 30% 되돌림, 단기 τ 절반(memory.py)."""
    if not applies('brief', date):
        return False
    try:
        with open(REGIME, encoding='utf-8') as f:
            rg = json.load(f) or {}
    except (OSError, ValueError):
        return False
    if not rg.get('flag'):
        return False
    d = str(date or '')[:10]
    return bool(d) and (rg.get('since') or '') <= d <= (rg.get('until') or '9999-12-31')


def applies(pub, date):
    """그 판 날짜(YYYY-MM-DD)에 새 순서를 실제로 쓰나 — imp_weights.json apply_from(브리프 12/11, 석코노미 12/12). 날짜 없으면 참.
    brain_fallback.json on이면 언제나 거짓(옛 순서로 자동 전환)."""
    if fallback_on():
        return False
    start = (_doc().get('apply_from') or {}).get(pub)
    return not (start and date and str(date)[:10] < start)


def load(pub):
    if pub not in PUBS:
        raise ValueError(f'발행물은 {PUBS} 중 하나: {pub}')
    try:
        with open(PATH, encoding='utf-8') as f:
            w = json.load(f).get(pub) or {}
    except (OSError, ValueError):
        w = {}
    return dict(_DEFAULT[pub], **w)


def imp_of(card):
    """카드의 선행·선점 중요도 I(0~100) — 없으면 None."""
    imp = card.get('imp') if isinstance(card, dict) else None
    v = imp.get('I') if isinstance(imp, dict) else None
    return float(v) if isinstance(v, (int, float)) else None


def blend(pub, old, I, date=None):
    """old = score+파급력, I = 선점 중요도. I가 None이거나 apply_from 전이면 old 그대로(옛 순서 — I는 그림자로만)."""
    if I is None or not applies(pub, date):
        return old
    w = load(pub)
    return round(w['impact'] * min(100.0, old) + w['preempt'] * I, 3)


def metrics_doc(date, brief=None, seokonomy=None):
    """brain_metrics/<날짜>.json 한 장의 틀 — 발행물별 칸 둘, 각 칸 M1~M9."""
    def part(d, pub):
        out = {m: None for m in METRICS}
        out.update(d or {})
        out['weights'] = {k: v for k, v in load(pub).items() if k in ('impact', 'preempt')}
        return out
    doc = {'date': date, 'brief': part(brief, 'brief'), 'seokonomy': part(seokonomy, 'seokonomy')}
    try:   # 월간 회차(final.md 10절) — 이 날이 들어갈 판정 회차·익은 라벨
        import brain_rounds
        ri = brain_rounds.which(date)
        doc['round'] = {'n': ri['n'], 'judge_on': ri['date'], 'labels': ri['labels']}
    except Exception:  # noqa: BLE001
        pass
    return doc


def selftest():
    b, s = load('brief'), load('seokonomy')
    assert (b['impact'], b['preempt']) == (0.5, 0.5), b
    assert (s['impact'], s['preempt']) == (0.3, 0.7), s
    assert b.get('quiet_top3_min') == 1 and 'quiet_top3_min' not in s
    assert blend('brief', 120, None) == 120                      # I 없으면 옛 순서
    assert blend('brief', 120, 80) == 90.0                       # 0.5·100 + 0.5·80
    assert blend('seokonomy', 60, 80) == 74.0                    # 0.3·60 + 0.7·80
    # 같은 두 카드라도 주간지는 선점 쪽이 앞선다
    hi_impact, hi_pre = (90, 40), (50, 80)
    assert blend('brief', *hi_impact) == blend('brief', *hi_pre) == 65.0  # 일간지 5:5 — 둘이 같음
    assert blend('seokonomy', *hi_pre) > blend('seokonomy', *hi_impact)
    assert blend('brief', 120, 80, date='2026-12-10') == 120    # 적용 전날 — 옛 순서
    assert blend('brief', 120, 80, date='2026-12-11') == 90.0
    assert applies('seokonomy', '2026-12-11') is False and applies('seokonomy', '2026-12-12') is True
    global FALLBACK
    _fb = FALLBACK
    try:   # 비상 전환 켜짐 → 적용일 뒤라도 옛 순서
        import tempfile
        FALLBACK = os.path.join(tempfile.mkdtemp(), 'brain_fallback.json')
        json.dump({'on': True, 'why': ['시험']}, open(FALLBACK, 'w', encoding='utf-8'))
        assert applies('brief', '2026-12-11') is False and blend('brief', 120, 80, date='2026-12-11') == 120
        json.dump({'on': False}, open(FALLBACK, 'w', encoding='utf-8'))
        assert applies('brief', '2026-12-11') is True
    finally:
        FALLBACK = _fb
    global REGIME
    _rg = REGIME
    try:
        import tempfile
        REGIME = os.path.join(tempfile.mkdtemp(), 'regime.json')
        json.dump({'flag': True, 'since': '2026-12-14', 'until': '2027-01-11'}, open(REGIME, 'w', encoding='utf-8'))
        assert regime_on('2026-12-20') and not regime_on('2026-12-13') and not regime_on('2027-01-12')
        assert not regime_on('2026-12-10')   # 적용일 전
    finally:
        REGIME = _rg
    d = metrics_doc('2026-12-09', brief={'M1': 0.1})
    assert set(d) - {'round'} == {'date', 'brief', 'seokonomy'} and d.get('round', {}).get('n') == 1 and d['brief']['M1'] == 0.1 and d['seokonomy']['M9'] is None
    print('imp_weights selftest 통과')


if __name__ == '__main__':
    selftest()
