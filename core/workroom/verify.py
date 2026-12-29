#!/usr/bin/env python3
"""상황실 화면이 실제와 같은지 스스로 맞대기 (서버 작업 workroom-state가 5분마다 부름, 모델 부르지 않음).

화면 쪽은 사람이 보는 길 그대로 https://seoks.app/api/workroom/live-check를 읽고, 실제 쪽은 감시기를 거치지 않고 ps로 따로 센다.
6초 간격 두 번 모두 떠 있던 codex exec, agy -p만 센다(그사이 시작하거나 끝난 것은 뺌).
두 번 이어서(10분) 어긋나면 끝 코드 1: 실행기가 실패로 적고 전략실에 편지를 보낸다.
  python3 core/workroom/verify.py [--state 파일]     시험: --selftest
"""
import argparse, json, os, re, subprocess, sys, time, urllib.request

URL = 'https://seoks.app/api/workroom/live-check'


def real(txt):
    """ps 글에서 실제로 일하는 번호: {'astra': {pid}, 'gem': {pid}}"""
    out = {'astra': set(), 'gem': set()}
    for ln in txt.splitlines():
        m = re.match(r'\s*(\d+)\s+(\S+)\s*(.*)', ln)
        if not m:
            continue
        b, a = m.group(2).split('/')[-1], m.group(3)
        if b == 'codex' and re.search(r'(^|\s)(exec|review)(\s|$)', a[:300]):
            out['astra'].add(m.group(1))
        if b == 'agy' and re.search(r'(^|\s)(-p|--print|--prompt)(\s|=|$)', a[:300]):
            out['gem'].add(m.group(1))
    return out


def judge(a, b, chk):
    """어긋난 것 목록. a, b는 앞뒤 ps, chk는 화면이 말하는 것."""
    bad = []
    for who, name in (('astra', '아스트라'), ('gem', '네온')):
        if a[who] & b[who] and (chk.get('shown', {}).get(who) or {}).get('state') != 'work':
            bad.append(f'{name} 쪽 프로그램이 서버에서 일하는데 화면은 {chk["shown"][who].get("state")}')
    bad += [f'{w}: 화면과 자료가 다름' for w in chk.get('bad') or []]
    q = next((x for x in chk.get('links') or [] if x['name'] == '서버 줄'), {})
    if q.get('state') != 'on':
        bad.append(f"줄 기록이 {q.get('at')} 뒤로 안 옴")
    return bad


def ps():
    return real(subprocess.run(['ps', '-eo', 'pid=,args='], capture_output=True, text=True).stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--state', default='')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        x = real(' 12 /n/codex exec -m gpt\n 13 node /n/codex.js exec\n 14 agy -p hi\n 15 codex app-server\n 16 grep codex exec\n')
        assert x == {'astra': {'12'}, 'gem': {'14'}}, x
        ok = {'shown': {'astra': {'state': 'work'}, 'gem': {'state': 'rest'}}, 'bad': [], 'links': [{'name': '서버 줄', 'state': 'on'}]}
        assert judge(x, x, ok) == ['네온 쪽 프로그램이 서버에서 일하는데 화면은 rest'] and judge(x, {'astra': {'12'}, 'gem': set()}, ok) == []
        return print('통과')
    p0 = ps()
    try:
        time.sleep(6)
        chk = json.load(urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0 (seoks-verify/1)'}), timeout=15))
        bad = judge(p0, ps(), chk)
    except Exception as e:  # noqa: BLE001
        bad = [f'화면 길이 답하지 않음({type(e).__name__})']
    old = {}
    try:
        old = json.load(open(a.state, encoding='utf-8'))
    except (OSError, ValueError):
        pass
    n = old.get('n', 0) + 1 if bad else 0
    if a.state:
        with open(a.state, 'w', encoding='utf-8') as f:
            json.dump({'at': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'n': n, 'bad': bad}, f, ensure_ascii=False)
    print('상황실과 실제가 같음' if not bad else '상황실이 실제와 다름: ' + ' / '.join(bad))
    sys.exit(1 if n >= 2 and n % 12 == 2 else 0)   # 두 번째에 알리고, 안 풀리면 한 시간마다 다시


if __name__ == '__main__':
    main()
