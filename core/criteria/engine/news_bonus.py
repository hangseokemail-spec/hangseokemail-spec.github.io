#!/usr/bin/env python3
"""브리프 기사 고르기 가점 — 기준판 current.json `news_weights`(2026-12-20 B 실행기, 일감 20261220-0945 ④).

brief_select._rank가 부른다: rank += bonus(card) × scale. 켜고 끄기·배수는 core/criteria/engine/news_flag.json(없으면 꺼짐).
가점 칸(위에서 처음 맞는 하나 — 겹쳐 더하지 않음, 0~30):
  30 켜진 감지기 테마(state.json 테마 중 반등 울림 5일 안·돌파) 종목
  25 대기 후보(current.json watchlist 후보 이름) · 안전층 자산(QQQ·SMH·SPY)
  20 발동 조건 근접(state.json 안전층 덜기선·다시 들 값까지 2% 안인 자산과 그 테마 — 반도체=SMH, 대형 기술=QQQ)
  15 실적·정책 이벤트(thr·제목 낱말)
  10 이익 추정 수정(제목 낱말)
   0 그 밖 읽을거리 — 감점(penalty)은 돈과 무관한 꼭지(thr·cls가 생활·문화 쪽)만
보유는 공개 허브에 없으므로 '보유 관련'은 대기 후보로만 본다.

    python3 core/criteria/engine/news_bonus.py selftest
    python3 core/criteria/engine/news_bonus.py show <slate.json>     # 그 판 카드마다 가점(고르기는 안 바꿈)
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
CUR = os.path.join(HUB, 'core', 'criteria', 'current.json')
STATE = os.path.join(HUB, 'core', 'criteria', 'state.json')
FLAG = os.path.join(HERE, 'news_flag.json')
SEMI = {'메모리·저장', '반도체 장비', 'AI 연산칩', '네트워크칩', '아날로그칩', '파운드리'}
BIGTECH = {'대형 플랫폼', '소프트웨어', 'AI 연산칩'}
EVENT_RX = re.compile(r'실적|가이던스|어닝|earnings|금리|FOMC|연준|관세|수출\s?통제|규제|정책|CPI|고용|지수 편입|락업')
REVISION_RX = re.compile(r'추정치|컨센서스|목표가|상향|하향|revision|EPS 전망')
OFF_RX = re.compile(r'여행|요리|연예|스포츠|패션|건강 상식|생활')
_C = {}


def _load():
    if _C:
        return _C
    try:
        cur = json.load(open(CUR, encoding='utf-8'))
    except Exception:
        cur = {}
    try:
        st = json.load(open(STATE, encoding='utf-8'))
    except Exception:
        st = {}
    try:
        flag = json.load(open(FLAG, encoding='utf-8'))
    except Exception:
        flag = {'on': False}
    import judge as J
    w = (cur.get('news_weights') or {}).get('weights') or [30, 25, 20, 15, 10, 0]
    hot = set()
    near_theme = set()
    warm = set()   # 5일 안 울림만(오늘은 아님) — hot_mode 'today'면 30이 아니라 20(발동 근접과 같은 칸)
    today_only = flag.get('hot_mode') == 'today'   # 12/20 a-takeover 대안 A(그림자) — 기본은 '5d'(옛 그대로)
    for th in st.get('테마', []):
        names = set(J.THEMES.get(th['테마'], []))
        if th.get('반등 울림(오늘)') or th.get('돌파(오늘)'):
            hot |= names
        elif th.get('반등 울림(5일 안)'):
            (warm if today_only else hot).update(names)
    cand = set()
    for x in cur.get('watchlist', []):
        # 12/20 a-takeover 검수: '조용'(감지기 0) 테마의 후보까지 넣으면 후보가 56종목 — 거의 모든 대형주가 25점이라
        # 가점이 종목 없는 정책·거시 카드만 밀어냈다(12/18 미중 휴전 연장 → 백신 카드). 감지기가 켜졌거나 돌파 대기인 테마만 '대기'.
        if not x.get('detectors_on') and '돌파' not in str(x.get('scene') or ''):
            continue
        for k in ('rebound_top', 'breakout_top', 'trim_first'):
            cand |= {c['ticker'] for c in x.get(k, [])}
    near_assets = set()
    for k, a in (st.get('안전층') or {}).items():
        c, lo, hi = a.get('종가'), a.get('다음 장 덜기선'), a.get('다음 장 다시 들 값')
        if not c:
            continue
        if (a.get('상태') == 'hold' and lo and c / lo - 1 <= 0.02) or (a.get('상태') == 'out' and hi and hi / c - 1 <= 0.02):
            near_assets.add(k)
    for k in near_assets:
        for name in (SEMI if k == 'SMH' else BIGTECH):
            near_theme |= set(J.THEMES.get(name, []))
    _C.update(w=w, hot=hot, cand=cand | {'QQQ', 'SMH', 'SPY'}, near=near_assets | near_theme | warm, flag=flag)
    return _C


def bonus(card):
    """카드 하나 → (가점 0~30, 까닭)."""
    if not isinstance(card, dict):
        return 0, ''
    C = _load()
    w = C['w']
    syms = {s for s in (card.get('syms') or []) if isinstance(s, str)}
    if card.get('lead'):
        syms.add(card['lead'])
    text = ' '.join(str(card.get(k) or '') for k in ('title', 'claim')) + ' ' + ' '.join(card.get('thr') or [])
    if syms & C['hot']:
        return w[0], '켜진 감지기 테마'
    if syms & C['cand']:
        return w[1], '대기 후보·안전층 자산'
    if syms & C['near']:
        return w[2], '발동 조건 근접'
    if EVENT_RX.search(text):
        return w[3], '실적·정책 이벤트'
    if REVISION_RX.search(text):
        return w[4], '이익 추정 수정'
    if OFF_RX.search(text) and not syms:
        return -10, '돈과 무관한 읽을거리'
    return w[5], ''


def rank_bonus(card):
    """brief_select._rank가 더할 값. 깃발이 꺼져 있으면 0."""
    C = _load()
    f = C['flag']
    if not f.get('on'):
        return 0.0
    b, _ = bonus(card)
    return b * float(f.get('scale', 0.5))


def selftest():
    _C.clear()
    _C.update(w=[30, 25, 20, 15, 10, 0], hot={'NVDA'}, cand={'QQQ', 'SMH', 'SPY', 'DELL'}, near={'AMAT'}, flag={'on': True, 'scale': 0.5})
    assert bonus({'syms': ['NVDA', 'DELL']})[0] == 30
    assert bonus({'syms': ['DELL']})[0] == 25
    assert bonus({'syms': ['AMAT']})[0] == 20
    assert bonus({'syms': [], 'title': '연준 금리 동결'})[0] == 15
    assert bonus({'syms': ['XYZ'], 'title': '목표가 상향'})[0] == 10
    assert bonus({'title': '주말 여행 추천'})[0] == -10
    assert bonus({'syms': ['XYZ'], 'title': '그냥 소식'})[0] == 0
    assert rank_bonus({'syms': ['NVDA']}) == 15
    _C['flag'] = {'on': False}
    assert rank_bonus({'syms': ['NVDA']}) == 0
    _C.clear()
    print('news_bonus selftest 통과')


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'selftest':
        selftest()
    elif len(sys.argv) > 2 and sys.argv[1] == 'show':
        d = json.load(open(sys.argv[2], encoding='utf-8'))
        for it in d.get('items', []):
            print(bonus(it), it.get('rank'), (it.get('title') or '')[:50])
