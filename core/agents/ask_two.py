#!/usr/bin/env python3
"""아스트라 1과 2에게 나란히 묻기. 물음과 답은 비공개 장부에만 있다(12/31 19:20 석스님 "지금 아스트라 1,2 시켜서 100개 기업 다 찾아봐").
  python3 ask_two.py <장부 폴더> [todo]
물음 future/signal/ask/<이름>.md, 답 <이름>.답.md. 이름이 'A-'로 시작하면 아스트라 1, 'B-'면 아스트라 2가 답한다.
계정마다 WIDE개씩, 두 계정은 동시에. 시작한 지 MINUTES가 지나면 새로 부르지 않고 끝내 서버 자리를 비운다(다음 회차가 이어서 함).
주간 남은 양이 STOP 아래로 내려가면 그 계정은 멈춘다. 실패는 두 번까지, 까닭은 <이름>.못함.txt."""
import glob, os, re, sys, threading, time

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(HUB, 'core/daily'), os.path.join(HUB, 'core/runner'), os.path.join(HUB, 'core/home')]
FOLDER, MINUTES, STOP = 'future/signal/ask', 2, {'A': 30, 'B': 30}   # 5시간 몫과 주간 몫 가운데 적은 쪽
WIDE = {'A': 0, 'B': 0}   # 1/1 11:25 줄이 밀려 다시 쉼(집 PC를 기다림). 10:50 집 PC가 이어질 때까지 서버가 A-만 낮에 둘씩(급락 확인 52장). 이어지면 0으로. 12/31 23:30 물음은 모두 집 PC의 codex가 맡음(23:23 석스님 "본체 컴 연산 적극 활용해도 됨", 서버 큰 자리를 비움). PC가 꺼져 서버가 맡아야 하면 {'A': 1, 'B': 2}
#  # 12/31 19:31 석스님 "내일 아침에 이벤트로 리셋해준다는 정보가 있으니 걍 질러". 남은 양이 많은 2를 둘씩
HOME = {'A': os.path.expanduser('~/.codex'), 'B': os.path.expanduser('~/.codex-b')}


def waiting(led, who):
    out = []
    for q in sorted(glob.glob(os.path.join(led, FOLDER, who + '-*.md'))):
        b = q[:-3]
        no = b + '.못함.txt'
        if b.endswith('.답') or os.path.exists(b + '.답.md') or (os.path.exists(no) and len(open(no, encoding='utf-8').read().splitlines()) >= 2):
            continue
        out.append(b)
    return out


def left(who):
    """주간 남은 %. 못 재면 None(그때는 부르지 않는다)"""
    import ai_usage
    try:
        return min(w['left_pct'] for w in ai_usage.codex(HOME[who])['windows'])
    except Exception as e:
        print(who, '남은 양을 못 잼:', re.sub(r'\s+', ' ', str(e))[:100])


def ask(b, who, minutes=12):
    """tasks.gpt_one은 계정 폴더를 인자로 받아 두 계정을 한꺼번에 불러도 섞이지 않는다"""
    import tasks
    R = tasks.R()
    known = open(os.path.join(HUB, 'core/models/peers_known.json'), encoding='utf-8').read()
    astra = max(re.findall(r'gpt-[\d.]+-astra\b', known), key=lambda s: [int(x) for x in re.findall(r'\d+', s)])
    r = tasks.gpt_one(R, {'id': 'sig-' + who + '-' + re.sub(r'\W', '', os.path.basename(b)), 'to': ['gpt'], 'rules': 'work', 'want': 'md', 'title': '회사별 지표', 'model': astra,
                          'prompt': open(b + '.md', encoding='utf-8').read(), 'job': 'signal-ask'}, minutes * 60, HOME[who])
    if r.get('error') or not (r.get('text') or '').strip():
        raise RuntimeError(str(r.get('error') or '빈 답')[:200])
    return r['text']


def lane(led, who, end, ask=ask, left=left, part=0, wide=1):
    for b in waiting(led, who)[part::wide]:
        if time.time() > end:
            return print(who, '시간이 되어 다음 회차로')
        n = left(who)
        if n is None or n < STOP[who]:
            return print(who, f'남은 양 {n}%라 멈춤')
        t0 = time.time()
        try:
            t = ask(b, who)
        except Exception as e:  # 하나가 막혀도 다음 물음은 묻는다
            with open(b + '.못함.txt', 'a', encoding='utf-8') as f:
                f.write(re.sub(r'\s+', ' ', f'{type(e).__name__}: {e}') + '\n')
            print(os.path.basename(b), '못함')
            continue
        with open(b + '.답.md', 'w', encoding='utf-8') as f:
            f.write(f'<!-- 답한 계정: 아스트라 {"1" if who == "A" else "2"}, 남은 양 {n}%, {time.time() - t0:.0f}초 -->\n' + t.strip() + '\n')
        print(os.path.basename(b), f'답 받음 {time.time() - t0:.0f}초')


def main(led, todo=False):
    if todo:
        return 1 if any(WIDE[w] and waiting(led, w) for w in 'AB') else 0
    end = time.time() + MINUTES * 60
    th = [threading.Thread(target=lane, args=(led, w, end), kwargs={'part': k, 'wide': WIDE[w]}) for w in 'AB' for k in range(WIDE[w])]
    [t.start() for t in th]
    [t.join() for t in th]
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], 'todo' in sys.argv[2:]))
