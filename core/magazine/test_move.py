"""python3 core/magazine/test_move.py : 임시 폴더에서 오가는 것만 본다."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import move as M

with tempfile.TemporaryDirectory() as d:
    s, l = d + '/s', d + '/l'
    assert M.main(s, l, True) == 0
    M.put(s + '/out/items.json', b'{"items": []}'); M.put(s + '/out/files/1-1.jpg', b'\xff'); M.put(l + '/magazine/out/1.json', b'{"id": 1}'); M.put(l + '/magazine/out/2.fail.json', b'{}')
    assert M.main(s, l, True) == 1 and M.main(s, l) == 0
    assert M.read(l + '/magazine/in/files/1-1.jpg') == b'\xff' and M.read(l + '/magazine/in/items.json') and os.listdir(s + '/in') == ['1.json']
    assert os.stat(s + '/in/1.json').st_mode & 0o777 == 0o640
    os.remove(s + '/in/1.json')                       # 소재함이 받아 치워도 다시 보내지 않음
    assert M.main(s, l, True) == 0
    M.put(l + '/magazine/out/1.json', b'{"id": 1, "version": 2}')
    assert M.main(s, l, True) == 1 and M.main(s, l) == 0 and M.read(s + '/in/1.json').endswith(b'2}')
    M.put(s + '/out/items.json', b'{"items": [')      # 쓰다 만 목록은 옮기지 않음
    try:
        M.main(s, l); raise AssertionError
    except json.JSONDecodeError:
        assert M.read(l + '/magazine/in/items.json') == b'{"items": []}'
print('통과')
