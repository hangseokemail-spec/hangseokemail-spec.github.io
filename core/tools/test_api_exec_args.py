"""api_exec.py: 도움말이나 모르는 말에는 일감을 잡지 않는다(1/1 실제로 잡힘). python3 core/tools/test_api_exec_args.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_exec as A  # noqa: E402

ran = []
A.run_one = lambda *a: ran.append(a) or 1
A.letters = lambda dry: ran.append('letters') or 0
A.diag = lambda: ran.append('diag') or 0
A.livetest = lambda push: ran.append('live') or 0
A.candidates = lambda: [('p', 'n', 't', 'w')]
A.morning_window = A.idle_twice = lambda: False
A.month_cost = lambda: 0
A.cap = lambda: 0
for argv, rc in ((['--help'], 0), (['-h'], 0), (['pick', '--help'], 0), (['letters', '--help'], 0), (['livetest', '-h'], 0), (['help'], 2), (['--dry'], 2)):
    assert A.main(argv) == rc, argv
    assert not ran, argv
for argv in ([], ['pick', '--max', '1'], ['pick', '--dry'], ['letters'], ['diag']):   # 서버가 부르는 모양은 그대로
    ran.clear()
    assert A.main(argv) == 0 and len(ran) == 1, argv
print('통과')
