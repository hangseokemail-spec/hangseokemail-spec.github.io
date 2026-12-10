#!/usr/bin/env python3
"""한투 'ETF 구성종목시세'(FHKST121600C0)가 국내 상장 해외 주식형 액티브 ETF의 미국 종목까지 주는지 한 번 시험(O-etf-3, 2026-12-02).

홈페이지 원천이 없는 집(SOL·PLUS·HANARO·에셋플러스·마이티)은 지금 WiseReport라 하루 늦다. 한투가 그날 구성을 주면 그 길로 바꾼다.
결과(행 수·칸 이름·앞 몇 줄)는 비공개 원장 snap/etf/kis_component_probe.json — 키·토큰 값은 쓰지 않는다.
  python3 core/kis/probe_etf.py --ledger <seoks-ledger>
"""
import argparse, json, os, sys, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kis import Kis, KisError

CODES = ['0118S0', '0153X0', '407830', '0236J0', '0219Z0', '426030']   # SOL·PLUS·에셋플러스·마이티·HANARO + 비교용 TIME


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--codes', help='쉼표로 나눈 ETF 코드(기본 CODES) — 12/10 RISE 3종 시험(B 일감 차트신호-그림자 같이 처리)')
    ap.add_argument('--out', default='kis_component_probe.json', help='snap/etf/ 아래 파일 이름')
    root = os.environ.get('RUNNER_ROOT', '/srv/seoks')
    ap.add_argument('--state', default=os.path.join(root, 'state', 'kis'))
    a = ap.parse_args()
    k = Kis(a.state)
    out = {'made_at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime('%Y-%m-%d %H:%M KST'), 'tr': 'FHKST121600C0', 'etfs': {}}
    for c in (a.codes.split(',') if a.codes else CODES):
        try:
            j = k.get('FHKST121600C0', {'FID_COND_MRKT_DIV_CODE': 'J', 'FID_INPUT_ISCD': c, 'FID_COND_SCR_DIV_CODE': '11216'})
            o1, o2 = j.get('output1'), j.get('output2') or []
            rows = o2 if isinstance(o2, list) else [o2]
            out['etfs'][c] = {'ok': True, 'output1_keys': sorted(o1.keys()) if isinstance(o1, dict) else type(o1).__name__,
                              'output1': o1 if isinstance(o1, dict) else None, 'n_rows': len(rows),
                              'row_keys': sorted(rows[0].keys()) if rows and isinstance(rows[0], dict) else [],
                              'rows_head': rows[:12], 'next': j.get('_next')}
        except KisError as e:
            out['etfs'][c] = {'ok': False, 'error': str(e)}
    d = os.path.join(a.ledger, 'snap', 'etf')
    os.makedirs(d, exist_ok=True)
    json.dump(out, open(os.path.join(d, os.path.basename(a.out)), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print({c: (v.get('n_rows') if v.get('ok') else v.get('error')) for c, v in out['etfs'].items()})


if __name__ == '__main__':
    main()
