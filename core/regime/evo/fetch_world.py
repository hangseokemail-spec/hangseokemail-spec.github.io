# -*- coding: utf-8 -*-
"""다른 나라 주가지수 일봉을 받아 macro_world_px.zip 하나로 묶는다. 허브의 공동 시세 함수(야후)만 쓴다. 키 없음.
환경 변수: HUB=허브 저장소 폴더, BT_OUT=결과 폴더"""
import csv, datetime as dt, io, json, os, sys, time, zipfile

T = ['^GSPC', '^IXIC', '^RUT', '^DJI', '^N225', '^GDAXI', '^FTSE', '^FCHI', '^HSI', '^KS11', '^KQ11', '^TWII', '^AXJO', '^AORD',
     '^GSPTSE', '^BSESN', '^NSEI', '^BVSP', '^MXX', '^STI', '^AEX', '^SSMI', '^IBEX', '^BFX', '^ATX', '^OMX', '^KLSE', '^JKSE',
     '^NZ50', '^IPSA', '^TA125.TA', 'FTSEMIB.MI', '000001.SS', '399001.SZ', '^STOXX50E', '^OSEAX', '^HEX', 'PSI20.LS', '^PSEI', '^SET.BK']


def main():
    sys.path.insert(0, os.path.join(os.environ['HUB'], 'core', 'data'))
    import prices
    out = os.path.join(os.environ['BT_OUT'], 'macro_world_px.zip')
    log = {}
    with zipfile.ZipFile(out + '.tmp', 'w', zipfile.ZIP_DEFLATED) as z:
        for t in T:
            try:
                rows, _ = prices.yahoo_daily(t, dt.date(1927, 1, 1))
                b = io.StringIO(); w = csv.writer(b); w.writerow(['date', 'close', 'volume'])
                n = 0
                for r in rows:
                    if r.get('close'):
                        w.writerow([r['date'], repr(r['close']), r.get('volume') or 0]); n += 1
                z.writestr(t.replace('^', '') + '.csv', b.getvalue())
                log[t] = [n, rows[0]['date'], rows[-1]['date']]
            except Exception as e:
                log[t] = ['실패', str(e)[:120]]
            print(t, log[t], flush=True); time.sleep(1)
        z.writestr('log.json', json.dumps(log, ensure_ascii=False, indent=1))
    os.replace(out + '.tmp', out)


if __name__ == '__main__':
    main()
