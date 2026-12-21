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
# 12/20 협의체(아스트라 반론·Neon 자료, 집 PC CLI) 반영: 대소문자 무시, 정책·고용은 수식어와 묶음, 상향·하향은 재무 낱말 뒤에만,
# 영문 실 이름(export-control 등)도 이벤트로, '생활' 단독은 '생활물가'를 깎아 뺌.
EVENT_RX = re.compile(r'실적|가이던스|어닝|earnings|금리|FOMC|연준|Fed|파월|관세|tariff|수출\s?통제|export[- ]?control|제재|sanction|법안|행정명령|보조금|'
                      r'(?:통화|재정|관세|무역|산업|정부|연준)\s?정책|규제|CPI|PCE|PPI|GDP|PMI|ISM|비농업|실업률|고용\s?(?:지표|보고서|통계)|'
                      r'지수\s?편입|락업|설비\s?투자|capex|수주|무역\s?휴전', re.I)
REVISION_RX = re.compile(r'컨센서스|목표\s?(?:주)?가|투자의견|upgrade|downgrade|price\s?target|estimate|revision|EPS\s?전망|'
                         r'(?:실적|이익|매출|EPS|추정치|전망)\s?.{0,6}(?:상향|하향)', re.I)
OFF_RX = re.compile(r'여행|요리|레시피|맛집|연예|드라마|스포츠|패션|건강\s?상식|생활\s?(?:팁|정보)|운세|반려동물|lifestyle|entertainment', re.I)
OFF_CLS = {'생활', '문화', '연예', '스포츠', '여행', 'lifestyle', 'culture', 'entertainment'}
_C = {}


def _load():
    if _C:
        return _C
    bad = []   # 12/20 협의체: 입력이 깨지면 조용히 일부만 살리지 말고 가점 전체를 끄고 까닭을 남김
    try:
        cur = json.load(open(CUR, encoding='utf-8'))
    except Exception as e:  # noqa: BLE001
        cur, _ = {}, bad.append(f'current.json {type(e).__name__}')
    try:
        st = json.load(open(STATE, encoding='utf-8'))
    except Exception as e:  # noqa: BLE001
        st, _ = {}, bad.append(f'state.json {type(e).__name__}')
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
        # 12/20 협의체: 근접은 선 앞 0~2%만(이미 넘은 것은 근접이 아님)
        if (a.get('상태') == 'hold' and lo and 0 <= c / lo - 1 <= 0.02) or (a.get('상태') == 'out' and hi and 0 <= hi / c - 1 <= 0.02):
            near_assets.add(k)
    for k in near_assets:
        # 12/20 협의체: SPY 근접을 대형 기술로 번지게 하지 않음(SMH→반도체, QQQ→대형 기술만)
        for name in {'SMH': SEMI, 'QQQ': BIGTECH}.get(k, set()):
            near_theme |= set(J.THEMES.get(name, []))
    _C.update(w=w, hot=hot, cand=cand | {'QQQ', 'SMH', 'SPY'}, near=near_assets | near_theme | warm, flag=flag, bad=bad)
    return _C


def bonus(card):
    """카드 하나 → (가점 0~30, 까닭)."""
    if not isinstance(card, dict):
        return 0, ''
    C = _load()
    w = C['w']
    syms = {s for s in (card.get('syms') or []) if isinstance(s, str)}
    if isinstance(card.get('lead'), str) and card['lead']:   # 12/21 고침: lead가 dict(뇌 로직 앞뒤 주장 — rules.lead_of와 같음)면 티커가 아님 — 전엔 TypeError로 그 카드 가점이 조용히 0
        syms.add(card['lead'])
    text = ' '.join(str(card.get(k) or '') for k in ('title', 'claim')) + ' ' + ' '.join(card.get('thr') or [])
    cls = {str(x) for x in ([card.get('cls')] if isinstance(card.get('cls'), str) else (card.get('cls') or []))}
    if not syms and (cls & OFF_CLS or OFF_RX.search(text)) and not EVENT_RX.search(text):
        return -10, '돈과 무관한 읽을거리'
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
    return w[5], ''


def rank_bonus(card):
    """brief_select._rank가 더할 값. 깃발이 꺼져 있으면 0."""
    C = _load()
    f = C['flag']
    if not f.get('on') or C.get('bad'):
        return 0.0
    b, _ = bonus(card)
    return b * float(f.get('scale', 0.5))


def shadow(card):
    """깃발과 상관없이 매긴 가점(그림자 기록용) — (점수, 까닭) 또는 입력이 깨졌으면 (None, 까닭)."""
    C = _load()
    if C.get('bad'):
        return None, '입력 깨짐: ' + ', '.join(C['bad'])
    return bonus(card)


def selftest():
    _C.clear()
    _C.update(w=[30, 25, 20, 15, 10, 0], hot={'NVDA'}, cand={'QQQ', 'SMH', 'SPY', 'DELL'}, near={'AMAT'}, flag={'on': True, 'scale': 0.5}, bad=[])
    assert bonus({'syms': ['NVDA', 'DELL']})[0] == 30
    assert bonus({'syms': ['DELL']})[0] == 25
    assert bonus({'syms': ['AMAT']})[0] == 20
    assert bonus({'syms': [], 'title': '연준 금리 동결'})[0] == 15
    assert bonus({'syms': ['XYZ'], 'title': '목표가 상향'})[0] == 10
    assert bonus({'title': '주말 여행 추천'})[0] == -10
    assert bonus({'syms': ['XYZ'], 'title': '그냥 소식'})[0] == 0
    assert bonus({'title': '생활물가 3% 올라'})[0] == 0          # '생활' 단독 감점 없음
    assert bonus({'title': '해상도 상향 패치'})[0] == 0           # 상향 단독은 수정 아님
    assert bonus({'title': 'Export-control 강화', 'thr': ['export-control']})[0] == 15
    assert bonus({'title': '주말 맛집', 'cls': '생활'})[0] == -10
    assert bonus({'syms': ['DELL'], 'lead': {'claim': '앞뒤 주장'}})[0] == 25   # lead dict는 티커 아님(12/21)
    _C['bad'] = ['state.json x']
    assert rank_bonus({'syms': ['NVDA']}) == 0 and shadow({'syms': ['NVDA']})[0] is None
    _C['bad'] = []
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
