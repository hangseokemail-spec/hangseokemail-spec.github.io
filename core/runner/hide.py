#!/usr/bin/env python3
"""서버 기록을 공개 저장소에 싣기 직전에, 드러나면 안 되는 말을 거른다(1/1).
거를 말은 이 공개 저장소에 적지 않는다. 비공개 장부 command/review/가릴말.json의 words를 서버 사본에서 읽는다.
  ... | hide.py --root /srv/seoks        그 말이 든 줄을 빼고 내보냄(목록을 못 읽으면 내용을 싣지 않음)
  hide.py --root /srv/seoks --in a.jsonl  파일 안의 그 말만 (비공개)로 바꿈(기록 줄 수는 그대로)"""
import argparse, glob, json, os, re, sys, unicodedata, urllib.parse

NO_LIST = '(가릴 말 목록을 못 읽어 내용을 싣지 않음)'


def words(root):
    """거를 말의 정규식. 서버에 있는 장부 사본을 모두 읽어 합친다. 하나도 못 읽으면 None."""
    got = set()
    for p in glob.glob(os.path.join(root, 'repos', 'all', 'seoks-ledger@main*', 'command', 'review', '가릴말.json')):
        try:
            v = json.load(open(p, encoding='utf-8'))['words']
            got |= {x.strip() for x in v if isinstance(x, str) and len(x.strip()) >= 2} if isinstance(v, list) else set()
        except (OSError, ValueError, KeyError, TypeError):
            pass
    if not got:
        return None
    forms = set()   # 같은 말이 주소(%EA..)나 \uXXXX, 풀어 쓴 한글로 찍혀도 잡는다
    for w in got:
        forms |= {w, unicodedata.normalize('NFC', w), unicodedata.normalize('NFD', w), urllib.parse.quote(w), json.dumps(w)[1:-1]}
    return re.compile('|'.join(map(re.escape, sorted(forms, key=len, reverse=True))), re.I)


def drop(lines, pat):
    """그 말이 든 줄을 뺀다. pat이 None이면 내용을 싣지 않는다."""
    if pat is None:
        return [NO_LIST]
    return [x for x in lines if not pat.search(x)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=os.environ.get('RUNNER_ROOT', '/srv/seoks'))
    ap.add_argument('--in', dest='files', nargs='+')
    A = ap.parse_args()
    pat = words(A.root)
    if not A.files:
        sys.stdout.write('\n'.join(drop(sys.stdin.read().splitlines(), pat)) + '\n')
        return
    if pat is None:
        sys.exit('가릴 말 목록을 못 읽음')
    for p in A.files:
        if os.path.exists(p):
            s = open(p, encoding='utf-8').read()
            t = pat.sub('(비공개)', s)
            if t != s:
                open(p, 'w', encoding='utf-8').write(t)


if __name__ == '__main__':
    main()
