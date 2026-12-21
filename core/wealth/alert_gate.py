#!/usr/bin/env python3
"""자산관리사 매수·매도 알림의 문 (2026-12-22 석스님 "이거 실수 나면 절대로 안되 … 이미 매수 매도 하고 난 뒤인데 어쩔꺼야").

계기: 12/22 GOOGL 알림이 이틀 전 종가로, AMD 알림이 '이벤트 뒤·종가 이틀' 확인 없이 휴대폰으로 나감.
원칙: **모르면 막는다.** 걸어 둔 트리거(kind 'trigger')의 "사자·줄이자·할 일" 문구는 약속한 조건이 코드로 모두 확인된 기록(verified)이
있을 때만 앱 푸시·텔레그램으로 나간다. 확인이 안 되면 조용히 버리지 않고 "조건 확인 필요 — 아직 사고팔지 마세요"로 바꿔 보낸다
(원래 문구는 장부 줄의 held 칸에 남김 — 사람이 볼 수 있게).

문은 두 곳: ① trigger_watch.py가 알림 줄을 쓸 때 ② push.py가 보내기 직전(손으로 적은 줄도 걸림).
스위치 core/wealth/alert_gate.json {"open": false} — 파일이 없거나 못 읽으면 닫힘. 시험은 환경 변수 WEALTH_GATE_FILE로 다른 파일을 봄.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402

NEED = '확인 필요'          # 트리거 state — 선에 닿았지만 조건을 다 확인하지 못함(실행 아님)
WAIT_WORDS = '아직 사고팔지 마세요'


def is_open():
    p = os.environ.get('WEALTH_GATE_FILE') or os.path.join(B.HUB, 'core', 'wealth', 'alert_gate.json')
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f).get('open') is True
    except Exception:  # noqa: BLE001 — 못 읽으면 닫힘
        return False


def passed(rec):
    """이 알림 줄이 매수·매도 문구를 내보내도 되나."""
    return rec.get('kind') != 'trigger' or is_open()


def neutral(rec):
    """매수·매도 문구를 뺀 줄 — 원래 문구는 held에. 이미 바뀐 줄이면 그대로."""
    if rec.get('gate') == NEED:
        return rec
    name = str(rec.get('title') or '').split('—')[-1].replace('걸어 둔 트리거', '').strip() or '걸어 둔 조건'
    say = f'{name}: 걸어 둔 선에 닿았지만 나머지 조건을 아직 확인하지 못했습니다. {WAIT_WORDS}. 확인이 끝나면 다시 알려 드립니다.'
    return {**rec, 'gate': NEED, 'loud': False, 'level': 'mid', 'title': f'조건 확인 필요 — {WAIT_WORDS}', 'push': say,
            'tg': f'조건 확인 필요 — {say}', 'held': {k: rec.get(k) for k in ('title', 'push', 'tg', 'level', 'loud') if rec.get(k) is not None}}


def guard(rec):
    return rec if passed(rec) else neutral(rec)
