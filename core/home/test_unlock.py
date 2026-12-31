#!/usr/bin/env python3
"""묵은 git 잠금 파일 치우기 시험: python3 core/home/test_unlock.py"""
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import worker as W  # noqa: E402

with tempfile.TemporaryDirectory() as d:
    W.BASE, f = d, os.path.join(d, 'x.lock')
    st = {}
    assert not W.unlock(st, f, False) and not st            # 없으면 아무것도 안 함
    open(f, 'w').close()
    assert not W.unlock(st, f, False) and os.path.exists(f)  # 막 생긴 잠금은 쓰는 중
    os.utime(f, (time.time() - 600,) * 2)
    assert not W.unlock(st, f, True) and os.path.exists(f)   # 도는 git이 있으면 기다림
    assert W.unlock(st, f, False) and not os.path.exists(f)
    assert [x for x in os.listdir(d) if x.startswith('index.lock.')] and '치움' in st['lock']   # 지우지 않고 옮김
print('통과')
