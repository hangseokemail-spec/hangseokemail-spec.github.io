#!/usr/bin/env python3
"""앱 하나를 한 번만 켜서 여러 종목의 signal을 잇달아 부른다. 앱의 명령줄 입구를 그대로 돌리므로 답은 따로 부를 때와 같다.

    python3 core/pb/batch.py fund/app.py < 티커 목록        # 종목마다 {"ticker", "out"} 한 줄
"""
import contextlib
import io
import json
import os
import sys


def main():
    path = os.path.abspath(sys.argv[1])
    sys.path[0] = os.path.dirname(path)
    with open(path, encoding='utf-8') as f:
        code = compile(f.read(), path, 'exec')
    for t in sys.stdin.read().split():
        sys.argv, buf = [path, 'signal', '--ticker', t], io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                exec(code, {'__name__': '__main__', '__file__': path})
        except (Exception, SystemExit) as e:                # 한 종목이 틀어져도 나머지는 계속한다
            print(f'{t}: {type(e).__name__} {e}', file=sys.stderr)
        print(json.dumps({'ticker': t, 'out': buf.getvalue()}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
