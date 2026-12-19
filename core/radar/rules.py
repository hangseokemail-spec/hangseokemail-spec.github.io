#!/usr/bin/env python3
"""실적 레이더 — 여러 파일이 같이 쓰는 규칙 한 곳(2026-12-20 P0 고침). 같은 규칙을 파일마다 따로 적어 어긋나던 것을 막는다.

  QWIN      콜(발표) 날짜와 분기 말을 '같은 분기'로 맞대는 창(일). 분기 말을 모를 때만 쓴다.
            100일이면 직전 분기가 잡힌다(ADBE 12/09 콜 − 08/31 = 100일 → 3분기 영업이익률·설비투자가 4분기 칸에 들어감).
            실제 맞댐 간격은 13~45일(12/20 발표함 110곳) — 80일이면 직전 분기(늘 100일 안팎 이상)는 못 들어오고 늦은 4분기 발표는 들어온다.
            창 밖이면 비운다('모르면 비움').
  svd_kind  '약속 대비 실적'(said_vs_done) 한 줄의 근거 종류:
            'num'  = 코드가 지난 전망과 실제를 맞댄 줄(src == 'code')이고 약속·실제 값이 둘 다 있다(0은 정상값) → 판정·넘김 묶음에 쓴다
            'said' = 경영진이 "넘겼다"고 말한 것뿐(숫자 대조 없음) → 회사 화면에는 남기되 판정 근거·넘김 묶음에는 쓰지 않는다
  PUBLIC_DROP  공개 파일(handoff·crosscheck·묶음)에 넣지 않는 판정 칸(12/15 0단계 결정) — flow_check·시험이 같은 목록으로 본다
"""
QWIN = 80
PUBLIC_DROP = {'verdict': ('tag', 'label'), 'reaction': ('read',)}


def has_val(v):
    return v is not None and v != ''


def svd_kind(x):
    x = x or {}
    return 'num' if (x.get('src') == 'code' and has_val(x.get('guided')) and has_val(x.get('actual'))) else 'said'
