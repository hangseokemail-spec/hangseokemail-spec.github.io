#!/usr/bin/env python3
"""표지 주식 수 읽기와 고르기. 네트워크를 쓰지 않는다: python3 fund/tests/test_cover.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine'))
import collect, cover
CIK = 47111

def ctx(i, a, b=None, dim=None, who=CIK):
    seg = f'<segment><xbrldi:explicitMember dimension="{dim[0]}">{dim[1]}</xbrldi:explicitMember></segment>' if dim else ''
    return f'<context id="{i}"><entity><identifier scheme="x">{who:010d}</identifier>{seg}</entity><period>' + (f'<startDate>{a}</startDate><endDate>{b}</endDate>' if b else f'<instant>{a}</instant>') + '</period></context>'

def doc(c, facts):
    return ('<?xml version="1.0"?><xbrl xmlns="http://www.xbrl.org/2003/instance" xmlns:dei="http://xbrl.sec.gov/dei/2026" xmlns:us-gaap="http://fasb.org/us-gaap/2026" xmlns:xbrldi="http://xbrl.org/2006/xbrldi">'
            + ''.join(c) + ''.join(f'<{t} contextRef="{i}" unitRef="s">{v}</{t}>' for t, i, v in facts) + '</xbrl>').encode()

S, B, L = 'dei:EntityCommonStockSharesOutstanding', 'us-gaap:WeightedAverageNumberOfSharesOutstandingBasic', 'us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding'
AX = 'us-gaap:StatementClassOfStockAxis'; Q = ('2026-06-29', '2026-09-27')
HSY = doc([ctx('a', '2026-10-26', dim=(AX, 'us-gaap:CommonStockMember')), ctx('b', '2026-10-26', dim=(AX, 'us-gaap:CommonClassBMember')), ctx('qa', *Q, dim=(AX, 'us-gaap:CommonStockMember')), ctx('qb', *Q, dim=(AX, 'us-gaap:CommonClassBMember')),
           ctx('y', '2026-01-01', '2026-09-27', dim=(AX, 'us-gaap:CommonStockMember')), ctx('sub', '2026-10-26', dim=('dei:LegalEntityAxis', 'x:Sub')), ctx('other', '2026-10-26', who=999)],
          [(S, 'a', 146366875), (S, 'b', 54613514), (S, 'sub', 9e9), (S, 'other', 8e9), (B, 'qa', 146541486), (B, 'qb', 54613514), (L, 'qa', 201692000), (L, 'qb', 54613514), (L, 'y', 5e9)])

def main():
    n = 0
    def ok(c, m):
        nonlocal n
        assert c, m
        n += 1
    o = cover.pick(cover.instance(HSY, CIK))
    ok(o['out'] == 200980389, '표지는 종류를 더하고 자회사와 다른 회사는 뺀다'); ok(o['basic'] == 201155000 and o['dil'] == 201692000, '희석 평균은 B주를 두 번 세지 않는다'); ok(o['end'] == '2026-09-27', '아홉 달 누계는 쓰지 않는다')
    H = [('2026-04-17', 901.7e6), ('2026-07-10', 877451541), ('2026-10-09', 843549423)]; gm = dict(d='2026-10-09', out=843549423, basic=872e6, dil=887e6)
    a, k, why = cover.choose('GM', gm, H, 1, 1.9e9, 60); ok(a == 843549423 and not why and abs(a * k - 858060021) < 2, 'GM: 자사주 매입으로 설명되면 최신 표지')
    ok(cover.choose('X', dict(gm, d='2026-09-01', out=877451541), H, 1, 1.9e9, 60)[0] == 843549423, '낡은 표지가 평균에 더 가까워도 날짜가 최근인 쪽')
    ok(cover.choose('GM', gm, H, 1, 1.4e9, 60)[2] and cover.choose('GM', gm, H, 1, 3e9, 60)[2], '산 주식이 줄어든 주식의 80%에 못 미치거나 120%를 넘으면 설명되지 않음'); ok(cover.choose('GM', gm, H, 1, None, 60)[2], '매입 자료가 없으면 설명되지 않음')
    lly = dict(d='2026-10-26', out=940745031, basic=891.9e6, dil=893.4e6); a, k, why = cover.choose('LLY', lly, [('2026-09-30', 891.2e6)]); ok(a == 890745031 and not why, '일라이릴리: 신탁 주식을 뺌'); ok(cover.choose('X', lly, [('2026-09-30', 891.2e6)])[2], '예외로 적지 않은 회사는 보류')
    ok(cover.choose('X', dict(d='2026-10-09', out=100e6, basic=100e6, dil=101e6), [('2026-10-09', 90e6)])[2], '같은 날의 두 값이 다르면 보류')
    ok(cover.choose('X', dict(d='2026-10-30', out=71.1e6, basic=65e6, dil=65.1e6), [('2026-07-27', 60.1e6), ('2026-10-30', 71.1e6)], 1, 1e9, 500)[2], '새 주식으로 크게 늘면 보류'); ok(not cover.choose('X', dict(d='2026-09-30', out=705.8e6, basic=706.6, dil=708.3), [])[2], '백만 단위로 잘못 적은 평균은 견주지 않는다')
    ok(cover.ratio(dict(basic=100, dil=90)) is None and cover.ratio(dict(basic=100, dil=99)) == 1 and cover.ratio({}) is None and cover.choose('X', dict(d='2026-09-30', out=5e6), [])[2], '희석 배율이 없으면 1로 치지 않고 보류'); ok(cover.choose('GM', gm, H, 2, 4e9, 60)[0] == 2 * 843549423, '보고서 뒤의 분할')
    yr = cover.pick({'shares': [(None, '2026-10-23', 1e9, '')], cover.BAS[0]: [('2025-10-01', '2026-09-30', 1.01e9, '')], cover.DIL[0]: [('2025-10-01', '2026-09-30', 1.02e9, '')]}); ok(yr['yr'] == 1 and cover.choose('X', dict(yr, basic=1.2e9, dil=1.21e9), [])[2] == '', '한 해 평균은 배율에만 쓰고 견주지 않는다')
    z = cover.instance(doc([ctx('a', '2026-12-03'), ctx('b', '2026-11-30')], [(S, 'a', 671264970), ('us-gaap:CommonStockSharesOutstanding', 'b', 592000000), ('us-gaap:TreasuryStockCommonShares', 'b', 78500000)]), CIK); z = cover.pick(z)
    ok(z['tre'] == 78500000 and cover.mixed(z) and not cover.mixed(dict(z, bal=670e6)) and '들고 있는' in cover.choose('X', dict(z, basic=592e6, dil=601e6), [])[2], '첫 장에 자기 주식이 섞인 회사는 보류')
    ok(cover.pick({'shares': [(None, '2026-10-31', 162030348, 'x:A'), (None, '2026-10-31', 162030348, 'x:B')]})['out'] == 162030348, '한 종류를 두 이름으로 적은 값은 한 번만 센다')
    blk = {'shares': [(None, '2026-10-31', 154423421, 'CommonStockMember'), (None, '2026-10-31', 7606927, 'SubsidiaryUnits'), (None, '2026-10-31', 162030348, 'Total')]}
    ok('out' not in cover.pick(blk) and cover.FIX['BLK']['out'] == 154423421, '블랙록: 합계 줄이 섞이면 읽지 않고 사람이 적은 값을 쓴다'); ok(cover.pick({'shares': [(None, 'd', 3e6, 'A'), (None, 'd', 2e6, 'B'), (None, 'd', 5e6, 'C')]})['out'] == 10e6, '어림수 세 종류가 우연히 더해지는 것은 합계로 보지 않는다')
    q = {cover.BAS[0]: [('2026-07-01', '2026-09-30', 90, '')], cover.BAS[2]: [('2026-07-01', '2026-09-30', 100, '')], cover.DIL[0]: [('2026-07-01', '2026-09-30', 91, '')]}; ok(cover.pick(q)['basic'] == 90, '표준 이름이 있으면 대신 쓰는 이름은 보지 않는다')
    ok(cover.pick({cover.BAS[0]: [('2026-02-01', '2026-05-23', 90, '')], cover.DIL[0]: [('2026-02-01', '2026-05-23', 91, '')]})['dil'] == 91, '크로거의 16주 분기'); ok(cover.pick({'shares': [(None, 'd', 3, 'CommonClassAMember'), (None, 'd', 2, 'CommonClassBMember'), (None, 'd', 9, 'SeriesBPreferredStockMember')]})['out'] == 5, '우선주는 더하지 않는다')
    ok(cover.pick({'shares': [(None, 'd', 3, 'CommonClassAMember'), (None, 'd', 2, 'CommonClassBMember')]})['out'] == 5, '종류가 둘이면 그대로 더한다')
    x = cover.FIX['XOM']; ok(cover.mend({'XOM': dict(out=9, filed=x['filed'])})['XOM']['dil'] == x['dil'] and cover.mend({'XOM': dict(out=9, filed='2027-02-20')})['XOM'] == dict(out=9, filed='2027-02-20'), '바로잡은 값은 그 보고서에만')
    # 서버에서 도는 길: 새 보고서만 읽고, 못 받으면 옛 값을 지키며, 연간 보고서는 앞 분기의 희석 비율을 쓴다
    saved = {}; cover.save = lambda T: saved.update(T); cover._M['raw'] = {'HSY': dict(out=1, filed='2026-07-30', src='bulk', basic=100, dil=102), 'KO': dict(out=5, filed='2026-07-30', src='bulk')}
    cover.pool.sets = lambda: dict(sp500=['HSY', 'KO']); cover.pool.fund = lambda: dict(t={'HSY': 1, 'KO': 1}); cover.pool.extra = lambda: {}
    sub = lambda form: {'filings': {'recent': {'form': ['8-K', form], 'reportDate': ['', '2026-09-27'], 'filingDate': ['', '2026-10-29'], 'accessionNumber': ['', '0-1'], 'primaryDocument': ['', 'hsy.htm']}}}; form = ['10-Q']
    collect.get = lambda u, **k: {'0': dict(ticker='HSY', cik_str=CIK), '1': dict(ticker='KO', cik_str=21344)} if 'tickers' in u else sub(form[0])
    cover.update(fetch=lambda u: HSY if '/47111/' in u else None)
    ok(saved['HSY']['out'] == 200980389 and saved['HSY']['src'] == 'filing' and saved['HSY']['filed'] == '2026-10-29', '새 보고서를 읽음'); ok(saved['KO']['out'] == 5 and saved['KO']['src'] == 'bulk', '못 받으면 옛 값')
    form[0] = '10-K'; cover._M['raw'] = {'HSY': dict(out=1, filed='2026-07-30', src='bulk', basic=100, dil=102)}
    cover.update(fetch=lambda u: doc([ctx('a', '2027-02-01')], [(S, 'a', 777)]) if '/47111/' in u else None); ok(saved['HSY']['out'] == 777 and saved['HSY']['dil'] == 102, '연간 보고서')
    print(n, '가지 모두 맞음')

if __name__ == '__main__': main()
