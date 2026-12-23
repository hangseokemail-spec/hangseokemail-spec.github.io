#!/usr/bin/env python3
"""자산관리사 매수·매도 알림의 문 (2026-12-22 석스님 "이거 실수 나면 절대로 안되 … 이미 매수 매도 하고 난 뒤인데 어쩔꺼야").

계기: 12/22 한 알림이 이틀 전 종가로, 다른 알림이 '이벤트 뒤·종가 이틀' 확인 없이 휴대폰으로 나감.
원칙: **모르면 막는다.** 걸어 둔 트리거(kind 'trigger')의 "사자·줄이자·할 일" 문구는 약속한 조건이 코드로 모두 확인된 기록(verified)이
있을 때만 앱 푸시·텔레그램으로 나간다. 확인이 안 되면 조용히 버리지 않고 "조건 확인 필요 — 아직 사고팔지 마세요"로 바꿔 보낸다
(원래 문구는 장부 줄의 held 칸에 남김 — 사람이 볼 수 있게).

문은 두 곳: ① trigger_watch.py가 알림 줄을 쓸 때 ② push.py가 보내기 직전 — 트리거를 그 자리에서 다시 재고, 코드가 혼자 낸 바닥·꼭지·종목 신호도
중립 글로 바꾼다(협의체 판단·답·추천·대세는 문이 닫혀 있는 동안 '새 판단이 나왔어요 — 앱에서 확인'만). 중립 글은 정해 둔 글로 새로 만든다.
스위치 core/wealth/alert_gate.json {"open": false} — 파일이 없거나 못 읽으면 닫힘. 시험은 환경 변수 WEALTH_GATE_FILE로 다른 파일을 봄.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402

NEED = '확인 필요'          # 트리거 state — 선에 닿았지만 조건을 다 확인하지 못함(실행 아님)
WAIT_WORDS = '아직 사고팔지 마세요'


def council_open():
    """협의체 판단·답의 내용까지 휴대폰에 실을지 — 매매 알림 문과 따로 정함(alert_gate.json의 council: true). 아니면 '앱에서 확인'만."""
    return is_open('council')


def is_open(also=None):
    p = os.environ.get('WEALTH_GATE_FILE') or os.path.join(B.HUB, 'core', 'wealth', 'alert_gate.json')
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
            return d.get('open') is True and (also is None or d.get(also) is True)
    except Exception:  # noqa: BLE001 — 못 읽으면 닫힘
        return False


FRESH_H = 36             # 확인한 지 이보다 오래된 매수·매도 문구는 보내지 않음(밀린 알림)
SAFE = ('system', 'cal', 'port', 'earn')              # 소식 — 사고팔라는 말이 없는 것(있으면 막음)
COUNCIL = ('judgment', 'qa', 'pick', 'stance')        # 협의체가 낸 판단·답 — 코드가 혼자 낸 신호가 아님
_ACT = re.compile(r'사세요|파세요|팔아|줄이자|사자|산다|판다|매수하|매도하|더 사|덜어|담는다|담으|옮긴다|할 일\s*:')
_ANY = re.compile(r'매수|매도|사기|팔기|사지|팔지|담|덜|줄이|늘리|옮기|바꾸|정리|청산|처분|비우|넣|진입|익절|손절|전부|전량|절반|\d+ ?주(?!간)')   # 남은 확인에 섞이면 그 줄을 뺌
_TICK = re.compile(r'^[\^A-Za-z0-9.\-=]{1,12}$')


def ids_of(rec):
    return [i for i in str(rec.get('trigger') or '').split(',') if i]


def passed(rec, now=None, live=None):
    """이 알림 줄의 원문이 휴대폰으로 나가도 되나 — 모르는 종류는 막는다.
    트리거: 문이 열려 있고, 보내는 순간 장부의 바로 그 트리거를 다시 재서(live(ids) → {id: (상태, 울림 번호, 확인 결과)}) 모두 '발동'이고 True일 때만.
    알림 줄에 적힌 verified·nothing·gate 표시는 믿지 않는다(손으로 적을 수 있음 — 아스트라 12/22)."""
    k = rec.get('kind')
    if k in COUNCIL:   # 문이 닫혀 있는 동안은 협의체 글도 내용 없이 '앱에서 확인'만(12/22 석스님 "이거 실수 나면 절대로 안되")
        return council_open()
    if k in SAFE:
        s = ' '.join(str(rec.get(x) or '') for x in ('title', 'push', 'tg'))
        return not _ACT.search(s) and (is_open() or not _ANY.search(s))
    if k != 'trigger' or rec.get('note') or rec.get('gate') or not is_open() or live is None:
        return False
    try:
        import datetime as dt
        age = ((now or B.now()) - dt.datetime.fromisoformat(str(rec.get('at')))).total_seconds() / 3600
    except (TypeError, ValueError):
        return False
    if rec.get('body') != B.body_sig(rec):   # 줄을 적은 뒤 글이 바뀜
        return False
    ids = ids_of(rec)
    sigs = rec.get('sigs') or {}
    if set(sigs) != set(ids):   # 묶음 구성원이 하나라도 빠졌거나 지문이 없는 줄
        return False
    if not ids or not -0.1 <= age <= FRESH_H:
        return False
    got = live(ids)
    return all(i in got and got[i]['state'] == '발동' and rec.get('id') in got[i]['fires'] and got[i]['ok'] is True and got[i].get('sig') == sigs[i] and not got[i].get('moved') and not got[i].get('acked') for i in ids)


def _name(rec):
    n = str(rec.get('name') or '').strip()
    return n if _TICK.match(n) else '걸어 둔 조건'


NOTES = {   # 정해 둔 글만 — 알림 줄의 글을 옮겨 적지 않는다
    'need': (f'조건 확인 필요 — {WAIT_WORDS}', '{n}: 걸어 둔 선에 닿았지만 나머지 조건을 아직 확인하지 못했습니다. ' + WAIT_WORDS + '. 확인이 끝나면 다시 알려 드립니다.'),
    'hold': (f'다시 확인하는 중 — {WAIT_WORDS}', '{n}: 앞서 알린 할 일의 조건을 지금은 확인할 수 없습니다. 아직 안 하셨으면 하지 마세요. 확인되면 다시 알려 드립니다.'),
    'cool': ('조건이 풀렸습니다 — 아직 안 하셨으면 하지 마세요', '{n}: 앞서 알린 할 일의 조건이 풀렸습니다. 아직 안 하셨으면 하지 마세요. 이미 하셨으면 되돌리지 말고 다음 판단을 기다리세요.'),
    'clash': ('신호가 서로 엇갈립니다 — 지금은 아무것도 하지 마세요', '같은 원인으로 서로 반대되는 신호가 함께 나와 둘 다 멈췄습니다. 협의체가 한 방향으로 정한 뒤 알려 드립니다. ' + WAIT_WORDS + '.'),
    'council': ('새 판단이 나왔어요', '앱에서 확인해 주세요.'),
    'answer': ('답이 왔어요', '앱에서 확인해 주세요.'),
    'news': ('새 소식이 있어요', '앱에서 확인해 주세요.'),
    'market': (f'시장 신호가 켜졌습니다 — {WAIT_WORDS}', '시장이나 종목의 흐름이 바뀌는 신호가 켜졌습니다. 아직 협의체 판단이 나온 것은 아니니 이것만 보고 움직이지 마세요.'),
}


def neutral(rec):
    """매수·매도 문구를 뺀 새 줄 — 정해 둔 글로만 만든다. 원래 문구는 held에(장부에만)."""
    note = rec.get('note') if rec.get('note') in NOTES else {'trigger': 'need', 'qa': 'answer', **dict.fromkeys(('judgment', 'pick', 'stance'), 'council'), **dict.fromkeys(SAFE, 'news')}.get(rec.get('kind'), 'market')
    title, say = NOTES[note]
    say = say.format(n=_name(rec))
    why = [w for w in rec.get('left') or [] if not _ACT.search(str(w)) and not _ANY.search(str(w))] if note in ('need', 'hold') else []
    if why:
        say += ' 남은 확인: ' + '; '.join(map(str, why))[:300]
    out = {k: rec[k] for k in ('id', 'at', 'send_at', 'src', 'kind', 'target', 'trigger', 'name', 'url', 'left') if k in rec}
    return {**out, 'note': note, 'gate': NEED, 'loud': False, 'level': 'mid', 'title': title, 'push': say, 'tg': f'{title}\n  {say}',
            'held': rec.get('held') or {k: rec.get(k) for k in ('title', 'push', 'tg', 'level', 'loud') if rec.get(k) is not None}}


def guard(rec, now=None, live=None):
    return rec if passed(rec, now, live) else neutral(rec)
