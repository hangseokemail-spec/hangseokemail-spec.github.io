"""집 컴퓨터에서 한 번: 아스트라에게 세 물음을 동시에 맡기고 답을 이 폴더에 둔다."""
import json, os, sys, threading
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..')); sys.path.insert(0, os.path.join(H, '..', '..', '..', 'home'))
import subprocess, tempfile, cli, xpage
def go(n):
    try:
        with tempfile.TemporaryDirectory() as d:
            o = os.path.join(d, 'out.txt')
            r = subprocess.run([cli.codex_exe(), 'exec', *cli.CODEX_SAFE, '-m', 'gpt-6.3-astra', '-c', 'model_reasoning_effort="high"', '-o', o, '-'],
                               input=open(os.path.join(H, n + '.md'), encoding='utf-8').read().encode('utf-8'), capture_output=True, timeout=2400, cwd=d)
            t = open(o, encoding='utf-8').read() if os.path.exists(o) else ''
            if not t: raise RuntimeError(r.stderr.decode('utf-8', 'replace')[-400:])
        json.dump(xpage.js(t), open(os.path.join(H, n + '.out.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(n, '됨', flush=True)
    except Exception as e: print(n, '실패', str(e)[-400:], flush=True)
T = [threading.Thread(target=go, args=(n,)) for n in (sys.argv[1:] or ('write', 'enough', 'back'))]
[t.start() for t in T]; [t.join() for t in T]
