#!/usr/bin/env python3
"""다른 저장소에서 부른 호출의 돈도 상한에 들어가는지. 돈도 네트워크도 쓰지 않는다: python3 core/tools/test_api_side_ledger.py"""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CALL = """
import json, sys
sys.path.insert(0, sys.argv[1] + '/core/tools')
import claude_api as CA
m = CA.Meter('claims', 'daily', alerts=False, bucket='fin_daily')
m.add('claude-opus-5-6', {'input_tokens': 1000000, 'output_tokens': 0}, 'x', batch=True, key='A')
print(json.dumps([CA.bucket_spent('fin_daily'), CA.spent()['A']]))
"""


class T(unittest.TestCase):
    def setUp(self):
        self.d = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d)
        for h in ('hub', 'work'):
            os.makedirs(f'{self.d}/{h}/core/tools')
            os.makedirs(f'{self.d}/{h}/core/agents')
            for f in ('tools/claude_api.py', 'tools/ask_usage.py', 'agents/api_budget.json'):
                shutil.copy(os.path.join(HERE, '..', f), f'{self.d}/{h}/core/{f}')
        os.makedirs(f'{self.d}/ledger')

    def call(self, code_in, cwd):
        env = {k: v for k, v in os.environ.items() if not k.startswith(('ANTHROPIC', 'RUNNER', 'GATE'))}
        env.update(RUNNER_ROOT=self.d, RUNNER_HUB=f'{self.d}/hub', GATE_STATE=f'{self.d}/gate')
        r = subprocess.run([sys.executable, '-c', CALL, f'{self.d}/{code_in}'], cwd=f'{self.d}/{cwd}', env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout), env

    def files(self):
        return sorted(os.path.relpath(p, self.d) for p in glob.glob(self.d + '/**/*.jsonl', recursive=True))

    def test_other_repo_kept_outside_control_copy(self):
        got, env = self.call('hub', 'ledger')
        self.assertEqual(got, [2.0, 2.0])
        self.assertEqual(len(self.files()), 1)
        self.assertTrue(self.files()[0].startswith('state/api-ledger/'))
        shutil.rmtree(f'{self.d}/hub/core/ops', ignore_errors=True)      # 실행기가 허브를 새로 받은 뒤에도
        self.assertEqual(self.call('work', 'work')[0], [4.0, 4.0])       # 다른 작업이 그 돈을 함께 센다
        out = subprocess.run([sys.executable, '-c', "import sys,datetime as d; sys.path.insert(0,'core/tools'); import ask_usage as A, claude_api as C;"
                              "print(A.ledger(C.now().strftime('%Y-%m-%d'))['claims|daily']['n'])"], cwd=f'{self.d}/work', env=env, capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), '2', out.stderr)

    def test_hub_job_stays_in_repo(self):
        self.call('work', 'work')
        self.assertTrue(self.files()[0].startswith('work/core/ops/ask/ledger/'))

    def test_hub_itself_stays_in_repo(self):
        self.call('hub', 'hub')
        self.assertTrue(self.files()[0].startswith('hub/core/ops/ask/ledger/'))


if __name__ == '__main__':
    unittest.main()
