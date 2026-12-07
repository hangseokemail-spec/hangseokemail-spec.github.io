#!/usr/bin/env python3
"""레이더 문답 API 서버 안 시험(서버 작업 radar-qa-api-test, 127.0.0.1만) — 2026-12-08 지휘 본부 지시.

빈 포트 확인 → qa_api.py를 127.0.0.1:<포트>에 띄움 → 미리 안 만든 문답 2개 호출(시간 잼) → 첫 문답을 다시 불러 저장분(캐시)인지 확인
→ health → 끄기. 결과(상태·시간·캐시 여부·글자 수만, 풀이 글 없음)를 <ledger>/radar/qa_cache/_test.json에.
  python3 core/radar/qa_api_test.py --ledger <seoks-ledger> [--port 8830] [--state DIR] [--calls XOM-FY2026Q3:1 KO-FY2026Q3:2]
"""
import argparse, datetime as dt, json, os, socket, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))


def get(url, timeout=150):
    t0 = time.time()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            code, body = r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        code, body = e.code, json.loads(e.read().decode() or '{}')
    except Exception as e:
        code, body = 0, {'error': type(e).__name__}
    return code, body, round(time.time() - t0, 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--port', type=int, default=8830)
    ap.add_argument('--state', default=os.path.join(os.path.expanduser('~'), '.radar_qa'))
    ap.add_argument('--calls', nargs='+', default=['XOM-FY2026Q3:1', 'KO-FY2026Q3:2'])
    a = ap.parse_args()
    s = socket.socket()
    try:
        s.bind(('127.0.0.1', a.port))
    except OSError:
        print(f'포트 {a.port}이 이미 쓰이는 중 — 시험 멈춤')
        sys.exit(1)
    finally:
        s.close()
    p = subprocess.Popen([sys.executable, os.path.join(HERE, 'qa_api.py'), '--ledger', a.ledger, '--port', str(a.port), '--state', a.state, '--push'],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    base = f'http://127.0.0.1:{a.port}'
    res = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'listen': f'127.0.0.1:{a.port}', 'calls': []}
    try:
        for _ in range(30):
            code, body, _ = get(base + '/radar/qa/health', 3)
            if code == 200:
                break
            time.sleep(0.5)
        res['health_before'] = body
        for c in a.calls:
            k, n = c.split(':')
            code, body, sec = get(f'{base}/radar/qa?call={k}&n={n}')
            it = body.get('item') or {}
            res['calls'].append({'call': k, 'n': int(n), 'status': code, 'cached': body.get('cached'), 'sec': sec, 'model': body.get('model'),
                                 'error': body.get('error'), 'a_ko_len': len(it.get('a_ko') or ''), 'quote_ok': it.get('quote') is not None,
                                 'third_person': not any(w in (it.get('a_ko') or '') for w in ('우리는', '저희', '습니다'))})
            print(res['calls'][-1], flush=True)
        k, n = a.calls[0].split(':')
        code, body, sec = get(f'{base}/radar/qa?call={k}&n={n}')
        res['again'] = {'call': k, 'n': int(n), 'status': code, 'cached': body.get('cached'), 'sec': sec}
        print('다시 부름', res['again'], flush=True)
        code, body, sec = get(base + '/radar/qa?call=../x&n=1')
        res['bad_input'] = {'status': code}
        code, body, _ = get(base + '/radar/qa/health', 3)
        res['health_after'] = body
    finally:
        p.terminate()
        try:
            out, _ = p.communicate(timeout=90)  # 끌 때 저장분 커밋·푸시(flush)
        except subprocess.TimeoutExpired:
            p.kill()
            out = ''
        res['server_log_tail'] = [l for l in (out or '').splitlines() if 'key' not in l.lower()][-8:]
    os.makedirs(os.path.join(a.ledger, 'radar', 'qa_cache'), exist_ok=True)
    json.dump(res, open(os.path.join(a.ledger, 'radar', 'qa_cache', '_test.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ok = all(x['status'] == 200 for x in res['calls']) and res['again'].get('cached')
    print('시험', '통과' if ok else '실패')
    sys.exit(0 if ok else 2)


if __name__ == '__main__':
    main()
