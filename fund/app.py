#!/usr/bin/env python3
"""펀더멘털 앱 입구.
  python3 app.py signal --ticker NVDA [--asof 2025-04-08] [--price 141.2]   통합 PB 공통 형식 JSON 하나
  python3 app.py text --ticker NVDA                                        사람이 읽는 답
  python3 app.py build --out 폴더 [--public]                              화면이 읽을 자료 만들기
자료 위치는 환경변수 HUB(허브 저장소), LEDGER(원장 저장소)로 바꿀 수 있다."""
import argparse, json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'engine'))

def main():
    p = argparse.ArgumentParser(); p.add_argument('cmd', choices=['signal', 'text', 'build']); p.add_argument('--ticker'); p.add_argument('--asof'); p.add_argument('--price', type=float); p.add_argument('--out', default='out'); p.add_argument('--public', action='store_true', help='어닝콜 원문 인용을 뺀 공개용'); a = p.parse_args()
    if a.cmd == 'build':
        import build; return build.main(a.out, a.public)
    t = (a.ticker or '').strip().upper().replace('.', '-')
    import datetime as dt
    try:
        import engine, report
        if not re.fullmatch(r'[A-Z][A-Z0-9-]{0,9}', t): raise SystemExit('티커를 확인해 주세요')
        if a.asof: dt.date.fromisoformat(a.asof)
        o = engine.analyze(t, a.asof, a.price); url = os.environ.get('FUND_URL') or (open(u).read().strip() if os.path.exists(u := os.path.join(os.path.dirname(os.path.abspath(__file__)), 'url.txt')) else None)
        s = report.signal(o, url)
    except Exception as e:
        print(repr(e), file=sys.stderr); s = dict(schema='pb.signal/1', engine='fundamental', engine_version='error', status='error', reason=f'계산 중 오류: {type(e).__name__}', subject=dict(type='stock', ticker=t or 'X', name=t), computed_at=dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).replace(microsecond=0).isoformat())
    if a.cmd == 'signal': print(json.dumps(s, ensure_ascii=False, allow_nan=False)); return
    if s['status'] in ('unsupported', 'error'): print(f"{s['subject']['name']}: {s['reason']}"); return
    print(f"{s['subject']['name']} ({t})\n"); [print(f"[{x['title']}]\n" + '\n'.join(x['lines']) + '\n') for x in s['detail']['sections']]; print('[반대 근거]\n' + '\n'.join(c['text'] for c in s['counter']))

if __name__ == '__main__': main()
