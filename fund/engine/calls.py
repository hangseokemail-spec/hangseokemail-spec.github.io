#!/usr/bin/env python3
"""펀더멘털이 읽을 어닝콜 전문 받기(서버 작업 earnings-collect-fund). 가격이 맞는데 읽을 전문이 없는 회사(read.py)가 맨 앞, 그다음 명단 fund/calls_watch.json 순서.
공용 수집기 core/earnings/collect.py를 고치지 않고 부른다. 다른 점은 둘이다.
  · 하루 몫에서 10회를 남긴다(실적이 늦게 올라오는 시총 100위·레이더 회사 몫, 전략실 12/23)
  · 받은 전문은 seoks-ledger fund/digest/calls/에 따로 둔다. 공용 자리(digest/calls)에 두면 돈이 드는 카드 만들기(radar-api-card)가 저절로 따라붙는다
  calls.py <seoks-ledger 폴더> <상태 폴더>"""
import importlib.util, json, os, sys
KEEP = 10
HERE = os.path.dirname(os.path.abspath(__file__)); FUND = os.path.dirname(HERE); HUB = os.path.dirname(FUND)


def main(ledger, state):
    T = json.load(open(FUND + '/calls_watch.json'))['tickers']
    try:
        sys.path.insert(0, HERE); import read
        first = read.due(ledger)[1]; T = first + [t for t in T if t not in first]
    except Exception as e: print(f'먼저 받을 회사를 찾지 못해 명단대로 받음: {type(e).__name__}', file=sys.stderr)
    os.environ['EARN_WORK'] = os.path.join(state, 'fund-work'); os.environ.pop('ALPHAVANTAGE_KEY', None)   # 공용 들어온 함·빈 칸 목록을 건드리지 않게
    s = importlib.util.spec_from_file_location('earn_collect', HUB + '/core/earnings/collect.py'); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
    cap = C.server_cap; C.server_cap = lambda src, d: max(0, cap(src, d) - KEEP)
    sys.argv = ['collect.py', '--ledger', os.path.join(ledger, 'fund'), '--tickers', ','.join(T), '--back', '0', '--state', state, '--no-drive']; C.main()

if __name__ == '__main__': main(*sys.argv[1:3])
