#!/usr/bin/env python3
"""실적 레이더 숫자 장부 새로 만들기 — 서버 작업 radar-numbers (2026-12-19 O-top100-1219갱신 ③, 코드 0 토큰).

명부(core/radar/universe.json entries) 전 종목의 SEC companyfacts 숫자(sec_numbers.build)를 다시 받아
seoks-ledger radar/v2/numbers.json 에 합친다(받은 회사만 덮어쓰고, 못 받은 회사는 앞 값 그대로).
  python3 core/radar/numbers_refresh.py --ledger <seoks-ledger> [--only ADBE,CEG] [--extra PSTG,NBIS]
SEC www.sec.gov는 서버에서만 열린다 — CIK 지도는 filings_pull.cik_map(하루 캐시).
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
import sec_numbers as SN  # noqa: E402
import filings_pull as FP  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--only', default='')
    ap.add_argument('--extra', default='')
    ap.add_argument('--cache', default=os.path.join(os.environ.get('RUNNER_ROOT', '/tmp'), 'state', 'cik_map.json'))
    a = ap.parse_args()
    out = os.path.join(a.ledger, 'radar', 'v2')
    path = os.path.join(out, 'numbers.json')
    res = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    cik = FP.cik_map(a.cache)
    tks = [t for t in a.only.split(',') if t] or FP.tickers()
    for t in a.extra.split(','):
        if t and t not in tks:
            tks.append(t)
    ok, fail = 0, []
    for t in tks:
        c = cik.get(FP.sec_sym(t))
        if not c:
            fail.append(t + '(CIK 없음)')
            continue
        try:
            res[t] = SN.build(t, c)
            ok += 1
        except Exception as e:  # noqa: BLE001 — 한 회사 실패가 전체를 막지 않게
            fail.append(f'{t}({str(e)[:40]})')
        time.sleep(0.3)
    os.makedirs(out, exist_ok=True)
    json.dump(res, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'numbers.json {ok}곳 새로 · 실패 {len(fail)}: {fail[:12]}')
    if ok == 0:
        sys.exit(1)


if __name__ == '__main__':
    main()
