#!/usr/bin/env python3
"""etf-tracker 수집 범위 고침(2026-11-30 선생님 06:34 "이 셋도 넣어줘. 보유 비중 중 미국 주식 비중이 50% 이상이면 넣어줘") — 한 번 쓰는 고침.

서버 작업 etf-tracker-patch-1130 이 etf-tracker 작업본(cwd)에서 돌리고 커밋한다(지휘 본부 대화는 그 저장소에 바로 못 올려서).
  - us_related: 이름에 '미국' 또는 **미국 비중 50% 이상**(예전 40%) 또는 선생님이 콕 집은 KoAct 셋
  - 콕 집은 셋은 국내 비중이 커도 '해외'로 다뤄 미국 종목 티커를 맞춘다(Active ETF 판은 미국 주식만 씀)
  - CLAUDE.md 폐간 머리 예외 줄에 한 줄
이미 고쳐져 있으면 아무것도 안 한다.
"""
import os, sys

P = 'pipeline/collect_active_etf.py'
s = open(P, encoding='utf-8').read()
if 'FORCE_US' in s:
    print('이미 고침')
    sys.exit(0)
old1 = '''def us_related(name, us, cp, tab):
    """미국 주식과 연관된 액티브 ETF인가: 이름에 '미국'이 있거나, 자산 중 미국 비중 40% 이상.
    국가 비중 자료가 없으면 해외 주식 탭이면서 다른 나라 이름이 없는 것."""
    if '미국' in name:
        return True
    if cp:
        return (us or 0) >= 40'''
new1 = '''# 선생님이 콕 집어 넣은 ETF(2026-11-30 06:34 "이 셋도 넣어줘") — 미국 비중과 상관없이 넣고, 미국 종목만 쓴다
FORCE_US = {'0174B0': 'KoAct 글로벌AI메모리반도체액티브', '0132D0': 'KoAct 글로벌K컬처밸류체인액티브',
            '0219B0': 'KoAct 광통신&위성네트워크액티브'}

def us_related(name, us, cp, tab, code=''):
    """미국 주식과 연관된 액티브 ETF인가: 이름에 '미국'이 있거나, 자산 중 미국 비중 50% 이상(2026-11-30 선생님, 예전 40%),
    또는 FORCE_US. 국가 비중 자료가 없으면 해외 주식 탭이면서 다른 나라 이름이 없는 것."""
    if code in FORCE_US or '미국' in name:
        return True
    if cp:
        return (us or 0) >= 50'''
old2 = '''        region = ('국내' if kr >= 50 else '해외') if cp else ('국내' if i['etfTabCode'] in (1, 2) else '해외')
        if not us_related(n, us, cp, i['etfTabCode']):'''
new2 = '''        region = ('국내' if kr >= 50 else '해외') if cp else ('국내' if i['etfTabCode'] in (1, 2) else '해외')
        if i['itemcode'] in FORCE_US:
            region = '해외'   # 미국 종목 티커를 맞추려고(국내 종목은 빠져도 됨 — 미국 주식만 씀)
        if not us_related(n, us, cp, i['etfTabCode'], i['itemcode']):'''
for o, n in ((old1, new1), (old2, new2)):
    if o not in s:
        sys.exit('고칠 자리를 못 찾음 — 코드가 바뀜, 지휘 본부 확인 필요')
    s = s.replace(o, n)
open(P, 'w', encoding='utf-8').write(s)

C = 'CLAUDE.md'
c = open(C, encoding='utf-8').read()
mark = '> - 아래는 폐간 전 기록이다.'
line = ('> - **범위 고침(2026-11-30 선생님 06:34 "이 셋도 넣어줘. 보유 비중 중 미국 주식 비중이 50% 이상이면 넣어줘")**: '
        '`us_related`가 이름에 \'미국\' 또는 미국 비중 **50% 이상**(예전 40%), 그리고 `FORCE_US`의 KoAct 셋(글로벌AI메모리반도체·글로벌K컬처밸류체인·광통신&위성네트워크 — 해외로 다뤄 미국 종목만). '
        '결과는 허브 `core/etf/board.py`가 Seok\'s Bridge \'Active ETF\' 탭(Street MP 자리, 11/30)으로 보여 준다.\n')
if mark in c and 'FORCE_US' not in c:
    c = c.replace(mark, line + mark)
    open(C, 'w', encoding='utf-8').write(c)
print('고침 끝: 미국 비중 50%·KoAct 셋')
