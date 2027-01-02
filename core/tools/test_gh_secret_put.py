#!/usr/bin/env python3
"""gh_secret_put: 실행기가 켜진 뒤 바뀐 열쇠도 새 값으로 옮기는지."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gh_secret_put as g


class T(unittest.TestCase):
    def test_file_first(self):
        with tempfile.NamedTemporaryFile('w', suffix='.env', delete=False, encoding='utf-8') as f:
            f.write("# 설명\nT_A=new\nT_B='a b'\\''c'\nT_C=\"q\"\nT_D=\n")
        self.addCleanup(os.unlink, f.name)
        os.environ.update(T_A='old', T_D='env', T_E='only')
        self.assertEqual([g.now_value(n, f.name) for n in ('T_A', 'T_B', 'T_C', 'T_D', 'T_E', 'T_F')], ['new', "a b'c", 'q', 'env', 'only', ''])

    def test_no_file(self):
        os.environ['T_A'] = 'old'
        self.assertEqual(g.now_value('T_A', '/없는/파일'), 'old')


if __name__ == '__main__':
    unittest.main()
