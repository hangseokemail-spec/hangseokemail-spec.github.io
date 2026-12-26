#!/usr/bin/env python3
"""해석실 한 주 일감 만들기 (2026-12-19 B, 석스님 "내가 할일 다 해봐").

까닭: 해석실 예약 넷은 비공개 장부(seoks-ledger)가 붙어 있지 않고, 예약 회차는 저장소를 스스로 못 붙인다.
서버가 일감의 '할 때'에 깨우는 「B 실행기 — 즉시」는 붙일 수 있으므로, 같은 시각 일감으로 대신 돌린다.
겹침은 owner.py take interp <칸>-<날짜>가 막는다. 절차는 core/interp/README.md 그대로 — 이 파일은 일감만 쓴다.

쓰는 법: python3 core/interp/tools/week_tasks.py <그 주 월요일 YYYY-MM-DD>   (이미 있거나 끝난 일감은 건너뜀)
"""
import datetime as dt, os, sys
HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
INBOX = os.path.join(HUB, 'core', 'b', 'inbox')
END = dt.date(2027, 1, 17)          # README 5절 1달 판정일
SLOTS = [('night', '밤해석판', range(0, 5), '22:40', 4), ('claim', '주장검증대', [2], '21:30', 7),
         ('miss', '놓침점검', [4], '21:30', 7), ('deep', '깊이판', [1, 2], '09:30', 7)]
BODY = '''# 해석실 — {ko} {d}
- 보낸 곳: b(해석실 — core/interp/tools/week_tasks.py)
- 할 때: {d} {t} KST 이후
- 급함: 즉시
- 실행: B 먼저(비공개 장부를 붙일 수 있는 즉시 회차 — 한도로 못 하면 서버 API 실행기)
- 상한: 웹 검색 5회 · 계정 B 주간 사용량 약 {pct}% 안
- 결과 둘 곳: 비공개 장부 seoks-ledger interp/{k}/ (공개 허브에는 core/interp/ledger.jsonl 등록 줄만)
- 할 일:
  1. seoks-ledger를 push로 붙인다(API 실행기는 git clone으로 받는다). 못 붙이면 선점하지 말고 이 일감을 그대로 두고 끝낸다(정기 회차는 손대지 않음).
  2. `python3 core/tools/owner.py take interp {k}-{d8} --by "해석실(B)"` — 해도 됨이 아니면 이 일감만 닫는다.
  3. core/interp/README.md의 {k} 절차 그대로(D = {d}). 항목마다 interp.py new로 등록.
  4-0. 드라이브 사본: README 4절 첫 줄대로(본문 → AI/석코노미/interp/<칸>/, `interp.py export` → 장부/).
  4. 두 저장소 푸시 → `python3 core/tools/owner.py done interp {k}-{d8} --by "해석실(B)"`.
{more}- 지킬 것: 새 수집 0, 공개 허브에 리포트 원문·목표가·보유·비중·계좌 0.
- 예약 만들기: 없음
'''


def main(a):
    mon = dt.date.fromisoformat(a[0])
    if mon.weekday():
        sys.exit('월요일 날짜를 주세요')
    done = {f.split('-해석실-', 1)[-1] for f in os.listdir(os.path.join(INBOX, 'done')) if '-해석실-' in f}
    n = 0
    for k, ko, days, t, pct in SLOTS:
        for i in days:
            d = mon + dt.timedelta(days=i)
            tail = f'{k}-{d:%Y%m%d}.md'
            if d > END or tail in done:
                continue
            p = os.path.join(INBOX, f'{d:%Y%m%d}-{t.replace(":", "")}-해석실-{tail}')
            if os.path.exists(p):
                continue
            nxt = mon + dt.timedelta(days=7)
            more = (f'  5. 다음 주 일감: `python3 core/interp/tools/week_tasks.py {nxt}` 뒤 같이 커밋.\n'
                    if k == 'miss' and nxt <= END else '')
            open(p, 'w', encoding='utf-8').write(BODY.format(ko=ko, d=d, t=t, pct=pct, k=k, d8=f'{d:%Y%m%d}', more=more))
            n += 1
    print(f'해석실 일감 {n}장 만듦({mon} 주)')


if __name__ == '__main__':
    main(sys.argv[1:])
