#!/usr/bin/env python3
"""공매도 잔고. FINRA 공개 API(계정 없이 열림)에서 「조건으로 고르기」에 나오는 회사만 골라 받는다.
  python3 core/data/short_int.py --hub .
한 달에 두 번 바뀐다(15일과 말일 기준, 7거래일쯤 뒤 공개). 새 기준일이 없으면 목록 한 번만 보고 끝낸다.
쓰는 조건(FINRA Equity Data 약관 2.2, 2.3): 돈을 받지 않는 쓰임만, 출처 FINRA를 화면에 적는다. 이 화면에 광고나 요금을 붙이면 먼저 뺀다. 웹사이트 파일은 긁지 않고 API만 쓴다.
short_int.json: by[회사] = [공매도 주식 수, 앞 기준일의 수, 모두 갚는 데 걸리는 날]"""
import argparse, datetime as dt, json, os, sys, urllib.request
API = 'https://api.finra.org/{}/group/otcMarket/name/consolidatedShortInterest'


def call(kind, body=None):
    q = urllib.request.Request(API.format(kind), data=json.dumps(body).encode() if body else None, headers={'Content-Type': 'application/json', 'Accept': 'application/json', 'User-Agent': 'seoks research'})
    with urllib.request.urlopen(q, timeout=60) as r:
        return json.loads(r.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    hub = ap.parse_args().hub
    path = os.path.join(hub, 'core/data/short_int.json')
    old = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    day = max(p for x in call('partitions')['availablePartitions'] for p in x['partitions'])
    if old.get('asof', '') >= day:
        print('공매도 잔고 그대로', day)
        return 0
    names = {x[0].replace('-', ''): x[0] for x in json.load(open(os.path.join(hub, 'tech/data/index.json'), encoding='utf-8'))['rows']}
    got = call('data', {'limit': 5000, 'fields': ['symbolCode', 'currentShortPositionQuantity', 'previousShortPositionQuantity', 'daysToCoverQuantity'],
                        'compareFilters': [{'compareType': 'EQUAL', 'fieldName': 'settlementDate', 'fieldValue': day}], 'domainFilters': [{'fieldName': 'symbolCode', 'values': list(names)}]})
    by = {names[x['symbolCode']]: [x['currentShortPositionQuantity'], x['previousShortPositionQuantity'], x['daysToCoverQuantity']] for x in got if x['symbolCode'] in names}
    if len(by) < len(names) * .9:
        print('공매도 잔고가 덜 왔습니다. 앞 자료를 둡니다', len(by), '/', len(names))
        return 1
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump({'asof': day, 'at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes'), 'src': 'FINRA Equity Short Interest', 'by': dict(sorted(by.items()))}, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(path + '.tmp', path)
    print('공매도 잔고', day, len(by), '곳. 없는 곳', ' '.join(sorted(set(names.values()) - set(by))))
    return 0


if __name__ == '__main__':
    sys.exit(main())
