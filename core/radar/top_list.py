#!/usr/bin/env python3
"""기업 TOP150 목록(시가총액 150위까지)의 티커. 공시, 콜, 발표 감시가 레이더 명부와 함께 이 목록도 챙기게 한다.

2027-01-02 석스님 "150개 수집하자 앞으로", "더 늘릴 생각은 없고". 목록의 원본은 top100 저장소 data/top100.json 하나뿐이라
여기에 복사해 두지 않고 읽는다(차례: 환경 TOP_LIST_FILE, 공개 주소). 못 읽으면 빈 목록이라 레이더 명부만으로 그대로 돈다.

  python3 core/radar/top_list.py
"""
import json
import os
import sys
import urllib.request

URL = 'https://seoks.app/top100/data/top100.json'


def tickers():
    for src in (os.environ.get('TOP_LIST_FILE'), URL):
        if not src:
            continue
        try:
            if src == URL:
                raw = urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'SeoksRadar top-list'}), timeout=20).read()
            else:
                raw = open(src, encoding='utf-8').read()
            out = [r['t'] for r in json.loads(raw).get('rows') or [] if r.get('t')]
            if out:
                return out
        except Exception as e:
            print('TOP150 목록 못 읽음:', type(e).__name__, file=sys.stderr)
    return []


if __name__ == '__main__':
    print(','.join(tickers()))
