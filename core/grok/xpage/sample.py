"""연습: 실제 대기판과 장부를 건드리지 않고 한 판을 처음부터 끝까지 만들어 본다. 결과 sample/hold/<판>/x.json
  python core/grok/xpage/sample.py 2026-12-29 2026-12-27     # 판, 어느 날 다음 글부터"""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xpage as X
S = os.path.join(X.HERE, 'sample'); os.makedirs(S, exist_ok=True)
shutil.copy(X.ORDERS, os.path.join(S, 'ORDERS.md')); back = os.path.join(S, 'calls-start.jsonl')
X.HERE, X.HOLD, X.CALLS, X.ORDERS = S, os.path.join(S, 'hold'), os.path.join(S, 'calls.jsonl'), os.path.join(S, 'ORDERS.md')
if os.path.exists(back): shutil.copy(back, X.CALLS)
sys.exit(X.write(sys.argv[1], sys.argv[2], 'fix') if 'fix' in sys.argv else X.run(sys.argv[1], sys.argv[2]))
