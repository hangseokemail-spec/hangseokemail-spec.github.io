#!/usr/bin/env python3
"""펀더멘털 앱 입구.
  python3 app.py signal --ticker NVDA [--asof 2025-04-08] [--price 141.2]   통합 PB 공통 형식 JSON 하나
  python3 app.py text --ticker NVDA                                        사람이 읽는 답
  python3 app.py list                                                     모든 회사를 살 점수 순서로(미리 만든 list.json)
  python3 app.py build --out 폴더 [--public]                              화면이 읽을 자료 만들기
자료 위치는 환경변수 HUB(허브 저장소), LEDGER(원장 저장소)로 바꿀 수 있다."""
import argparse, json, os, re, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'engine'))

def renew(here):
    """서버에서만: 만드는 동안 저장소의 규칙이나 어닝콜 답(engine, web)이 바뀌었으면 받아 온다. 바뀐 파일 이름을 돌려준다.
    서버 작업은 끝날 때 fund를 통째로 덮어, 옛 규칙으로 만든 결과가 방금 올린 것을 지운 적이 있다(2026-12-24 18:41)."""
    git = lambda *a: subprocess.run(['git', *a], cwd=here, capture_output=True, text=True, timeout=300)
    try:
        for i in range(3):
            if not git('fetch', '-q', 'origin', 'main').returncode: break
            time.sleep(10 * (i + 1))
        else: raise OSError('최신 규칙을 세 번 받지 못했습니다')
        new = git('rev-parse', 'FETCH_HEAD').stdout.strip(); F = [x for x in git('ls-tree', '-r', '--name-only', '--full-tree', new, 'fund/engine', 'fund/web').stdout.split('\n') if x.endswith(('.py', 'moat.json', '.js', '.html'))]; top = os.path.dirname(here); C = []
        for x in F:
            b = subprocess.run(['git', 'show', f'{new}:{x}'], cwd=here, capture_output=True, timeout=60); p = os.path.join(top, x)
            if b.returncode or (os.path.exists(p) and open(p, 'rb').read() == b.stdout): continue
            os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(b.stdout); C.append(x)
        return C
    except Exception as e: raise SystemExit('새 규칙을 확인하지 못해 멈춥니다. 확인 없이 올리면 옛 파일이 새것을 덮습니다: ' + repr(e)[:120])

SPARE = 20 * 60   # 첫 바퀴가 이보다 짧게 끝났을 때만 새 규칙으로 한 번 더 만든다. 작업 제한이 60분이라 길면 시작할 때의 규칙으로 끝낸다(2026-12-25 15:15 회차가 60분을 넘겨 끊겼다)

def once_more(n, spent, changed): return bool(changed) and n < 1 and spent < SPARE

def main():
    p = argparse.ArgumentParser(); p.add_argument('cmd', choices=['signal', 'text', 'build', 'list']); p.add_argument('--ticker'); p.add_argument('--asof'); p.add_argument('--price', type=float); p.add_argument('--out', default='out'); p.add_argument('--public', action='store_true', help='어닝콜 원문 인용을 뺀 공개용'); a = p.parse_args()
    if a.cmd == 'build':
        import build; t0 = time.monotonic(); r = build.main(a.out, a.public)
        n = int(os.environ.get('FUND_AGAIN', 0))
        C = renew(os.path.dirname(os.path.abspath(__file__))) if os.environ.get('RUNNER_TMP') else []      # 새 파일은 늘 받아 둔다. 안 받으면 끝날 때 옛 파일이 새것을 덮는다
        if C and not once_more(n, time.monotonic() - t0, C): print('만드는 동안 규칙이 바뀜. 이번 결과는 시작할 때의 규칙이고 다음 회차부터 새 규칙을 씀:', ' '.join(C[:6]))
        if once_more(n, time.monotonic() - t0, C):
            print('만드는 동안 규칙이 바뀌어 다시 만듦:', ' '.join(C[:6])); sys.exit(subprocess.run([sys.executable, os.path.abspath(__file__), *sys.argv[1:]], env=dict(os.environ, FUND_AGAIN=str(n + 1))).returncode)
        return r
    here = os.path.dirname(os.path.abspath(__file__))
    if a.cmd == 'list':
        if a.asof: raise SystemExit('지난 날짜의 목록은 만들지 않습니다. record/<날짜>.json에 그날의 판정과 점수가 있습니다')
        import score; L = score.prebuilt(here)
        if not L: raise SystemExit('list.json이 없습니다. 먼저 build를 돌리세요')
        print(json.dumps(L, ensure_ascii=False)); return
    raw = (a.ticker or '').strip().upper(); t = raw.replace('.', '-')
    import datetime as dt
    now = lambda: dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).replace(microsecond=0).isoformat()
    kr = re.fullmatch(r'\d[0-9A-Z]{4}\d(\.(KS|KQ))?', raw)
    if kr or not re.fullmatch(r'[A-Z][A-Z0-9-]{0,9}', t):
        why = '국내 회사는 아직 다루지 않습니다. 지금은 미국 상장사만 봅니다' if kr else '다루지 않는 티커입니다. 지금은 미국 상장사만 봅니다' if raw else '티커가 비어 있습니다'
        s = dict(schema='pb.signal/1', engine='fundamental', engine_version='fund-1.1/v1.3', status='unsupported', reason=why, subject=dict(type='stock', ticker=raw or 'X', name=raw or 'X'), computed_at=now())
        print(json.dumps(s, ensure_ascii=False) if a.cmd == 'signal' else f"{raw}: {why}"); return
    try:
        import engine, report, score
        if a.asof: dt.date.fromisoformat(a.asof)
        o = engine.analyze(t, a.asof, a.price); url = os.environ.get('FUND_URL') or (open(u).read().strip() if os.path.exists(u := os.path.join(os.path.dirname(os.path.abspath(__file__)), 'url.txt')) else None)
        s = report.signal(o, url, None if a.asof else score.prebuilt(here))
    except Exception as e:
        print(repr(e), file=sys.stderr); s = dict(schema='pb.signal/1', engine='fundamental', engine_version='error', status='error', reason=f'계산 중 오류: {type(e).__name__}', subject=dict(type='stock', ticker=t or 'X', name=t), computed_at=now())
    if a.cmd == 'signal': print(json.dumps(s, ensure_ascii=False, allow_nan=False)); return
    if s['status'] in ('unsupported', 'error'): print(f"{s['subject']['name']}: {s['reason']}"); return
    print(f"{s['subject']['name']} ({t})\n"); [print(f"[{x['title']}]\n" + '\n'.join(x['lines']) + '\n') for x in s['detail']['sections']]; print('[반대 근거]\n' + '\n'.join(c['text'] for c in s['counter']))

if __name__ == '__main__': main()
