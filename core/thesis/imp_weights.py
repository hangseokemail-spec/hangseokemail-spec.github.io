#!/usr/bin/env python3
"""뇌 로직 순서 섞기 — 발행물별 무게(core/thesis/imp_weights.json)를 읽어 순위 점수를 낸다.

- 브리프(일간) 파급력 50 : 선점 50 — core/brief/tools/brief_select.py `_rank`가 'brief'로 부른다.
- 석코노미(주간) 파급력 30 : 선점 70 — 석코노미 글감 고르기(주간 선정·인뎁스 후보 순위)는 'seokonomy'로 부른다.
- 조용한 선행 글 1~3위 매일 최소 1건 규칙(quiet_top3_min)은 브리프 칸에만 있다.
- 지표 M1~M9는 발행물별로 따로: core/thesis/brain_metrics/<날짜>.json = {"brief": {...}, "seokonomy": {...}} (metrics_doc).

적용일(apply_from — 브리프·석코노미 모두 12/15 = 동결 시작, 날짜 원본 core/brief/rules_by_date.json brain_freeze) 전에는 옛 순서(score+impact) 그대로 — I는 그림자로만.
적용일 뒤 I가 없는 카드는 그날 계산된 I 중앙값(없으면 50)으로 섞는다(fill — 12/10 검수 1: 옛 점수 최대 130 그대로면
I 있는 카드(최대 100)를 밀어냄).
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
            fb = json.load(f) or {}
    except (OSError, ValueError):
        return False
    return bool(fb.get('on')) and not expired(fb)


def expired(fb, now=None):
    """전략실이 정한 해제 시각(until, KST ISO)이 지났나 — 지났으면 on이어도 꺼진 것으로 본다(12/21 주간 수리 1번,
    D-hq-2026-12-19-c 안에서만: 끄는 한 번 작업이 놓쳐도 지면이 옛 순서에 묶이지 않게). until 없으면 거짓(전략실 손으로만)."""
    u = (fb or {}).get('until')
    if not u:
        return False
    import datetime as _dt
    try:
        t = _dt.datetime.fromisoformat(str(u))
    except ValueError:
        return False
    kst = _dt.timezone(_dt.timedelta(hours=9))
    if t.tzinfo is None:
        t = t.replace(tzinfo=kst)
    return (now or _dt.datetime.now(kst)) >= t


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
    """그 판 날짜(YYYY-MM-DD)에 새 순서를 실제로 쓰나 — imp_weights.json apply_from(브리프·석코노미 12/15). 날짜 없으면 참.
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


I_FILL = 50.0   # 그날 계산된 I가 하나도 없을 때 채우는 값(검수 1)


def fill_of(cards):
    """그날 계산된 I 중앙값 — I 없는 카드를 섞을 때 쓴다(검수 1). 하나도 없으면 I_FILL."""
    vs = sorted(v for v in (imp_of(c) for c in cards or []) if v is not None)
    if not vs:
        return I_FILL
    n = len(vs)
    return round(vs[n // 2] if n % 2 else (vs[n // 2 - 1] + vs[n // 2]) / 2, 3)


OLD_SCALE = 1.3   # 옛 점수(score+파급력, 최대 130)를 0~100으로 — 12/11 검수 8: min(100, 옛)은 상위권이 포화(9건 중 6건)해 파급력 반쪽이 상수였음


def blend(pub, old, I, date=None, fill=None, shadow=False):
    """old = score+파급력, I = 선점 중요도. apply_from 전이면 old 그대로(옛 순서 — I는 그림자로만).
    적용 뒤 I가 None이면 fill(그날 I 중앙값 — fill_of)로 섞는다. fill도 None이면 old 그대로(옛 호출 호환).
    옛 점수는 min(130, 옛)/1.3으로 비례(검수 8). shadow=True(그림자 'new'·석코노미 rank_shadow)는 적용일·비상 전환을
    보지 않고 언제나 새 순서로 셈한다(12/11 검수 4 — 비상 전환이 켜져도 그림자까지 옛 순서가 되지 않게)."""
    if not shadow and not applies(pub, date):
        return old
    if I is None:
        I = fill
    if I is None:
        return old
    w = load(pub)
    return round(w['impact'] * (min(130.0, old) / OLD_SCALE) + w['preempt'] * I, 3)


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
    assert blend('brief', 120, 80) == 86.154                     # 0.5·120/1.3 + 0.5·80(검수 8 — 옛 min(100)은 90)
    assert blend('brief', 130, 80) == blend('brief', 200, 80) == 90.0   # 130 넘으면 130으로
    assert blend('seokonomy', 60, 80) == 69.846                  # 0.3·60/1.3 + 0.7·80
    # 같은 두 카드라도 주간지는 선점 쪽이 앞선다
    hi_impact, hi_pre = (90, 40), (50, 80)
    assert (blend('brief', *hi_impact), blend('brief', *hi_pre)) == (54.615, 59.231)  # 일간지 5:5 — 옛 점수를 1.3으로 나눠 선점 쪽이 조금 앞섬
    assert blend('seokonomy', *hi_pre) > blend('seokonomy', *hi_impact)
    assert blend('brief', 120, 80, date='2026-12-14') == 120    # 적용 전날(동결 시작 12/15) — 옛 순서
    assert blend('brief', 120, 80, date='2026-12-15') == 86.154
    assert blend('brief', 120, None, date='2026-12-15', fill=40) == 66.154   # I 없음 → 그날 중앙값으로 섞음
    assert blend('brief', 120, None, date='2026-12-14', fill=40) == 120   # 적용 전엔 채우지 않음
    assert fill_of([{'imp': {'I': 30}}, {'imp': {'I': 70}}, {}]) == 50.0 and fill_of([{}]) == I_FILL and fill_of([{'imp': {'I': 10}}]) == 10
    assert applies('seokonomy', '2026-12-14') is False and applies('seokonomy', '2026-12-15') is True
    global FALLBACK
    _fb = FALLBACK
    try:   # 비상 전환 켜짐 → 적용일 뒤라도 옛 순서
        import tempfile
        FALLBACK = os.path.join(tempfile.mkdtemp(), 'brain_fallback.json')
        json.dump({'on': True, 'why': ['시험']}, open(FALLBACK, 'w', encoding='utf-8'))
        assert applies('brief', '2026-12-15') is False and blend('brief', 120, 80, date='2026-12-15') == 120
        assert blend('brief', 120, 80, date='2026-12-15', shadow=True) == 86.154   # 그림자는 비상 전환과 상관없이 새 순서(검수 4)
        assert blend('seokonomy', 60, 80, shadow=True) == 69.846
        json.dump({'on': False}, open(FALLBACK, 'w', encoding='utf-8'))
        assert applies('brief', '2026-12-15') is True
        # 12/21 주간 수리 1번: until 지남 → 꺼짐, until 미래·없음 → 그대로
        json.dump({'on': True, 'until': '2020-01-01T07:05+09:00'}, open(FALLBACK, 'w', encoding='utf-8'))
        assert fallback_on() is False
        json.dump({'on': True, 'until': '2999-01-01T07:05+09:00'}, open(FALLBACK, 'w', encoding='utf-8'))
        assert fallback_on() is True
        json.dump({'on': True, 'until': None}, open(FALLBACK, 'w', encoding='utf-8'))
        assert fallback_on() is True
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
