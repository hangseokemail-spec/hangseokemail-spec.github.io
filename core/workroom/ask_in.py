#!/usr/bin/env python3
"""승인실 질문 받기 — seoks.app에 못 닿는 세션(claude.ai 클라우드 스레드·예약)의 질문을 장부로 받아 승인실에 올린다 (2026-12-22).

석스님 12/22 "승인 받을 것들이 텔레그램에 떠야 하는데 안뜨는데? 전략실 시각화에도 뜨는지 확실하게 체크" · "그게 되야 더 빠르게 내가 승인이 가능함".
**모든 세션이 이 길로 묻는다**(1/1): 이 길로 온 질문만 알림이 가고 답이 전달된다. POST로 올리면 「확인 안 됨」으로만 보인다.
까닭: 클라우드 세션은 프록시가 seoks.app을 막아(403) POST /api/workroom/ask를 못 한다 → 12/21~22 승인실 질문이 시험 2건뿐.

  세션 쪽:  python3 core/workroom/ask_in.py put --ledger <seoks-ledger> --who ca --q "물을 말" \
                --opt "보기 A (추천)" --opt "보기 B" --why ".." --then "고르시면 달라지는 것" [--project P] [--thread "물은 곳"] [--sid 8자] [--model id] [--push]
            → 비공개 seoks-ledger command/workroom/asks_in/<시각>-<sid>.json (푸시하면 서버가 바로 봄)
            답 확인: command/workroom/asks_out/<질문 번호>.json (state·choice·choice_text·note) — 넣은 파일 이름으로 찾으려면 asks_in/done/<같은 이름> 안의 'ask_id'
  서버 쪽:  python3 ask_in.py run --data /srv/seoks/state/radar-data --ledger .   (작업 workroom-ask-in, 장부 푸시 감시 + 5분)
            asks_in/*.json → order_api.ask()(승인실·앱 알림과 같은 길) → asks_in/done/ 으로(ask_id 덧붙임)
            → union-relay가 2분 안에 석스님 텔레그램에 내용을 알림(답은 받지 않음, core/notify/gate.py). 답하시는 곳은 상황실 승인실.
            asks_in으로 들어온 질문이 답을 받으면 asks_out/<id>.json으로 돌려줌(세션이 git으로 읽음).
  python3 ask_in.py idle ...   할 일이 없으면 0
키·비밀번호 꼴은 order_api가 거절한다. 질문은 비공개 장부에만(공개 허브에 쓰지 않음).
"""
import argparse, datetime as dt, glob, importlib.util, json, os, re, secrets, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
IN = os.path.join('command', 'workroom', 'asks_in')
OUT = os.path.join('command', 'workroom', 'asks_out')


def now():
    return dt.datetime.now(KST)


def W():
    sp = importlib.util.spec_from_file_location('workroom_order_ask_in', os.path.join(HERE, 'order_api.py'))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def save(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def pending(ledger):
    return sorted(glob.glob(os.path.join(ledger, IN, '*.json')))


def waiting(ledger):
    """asks_in으로 들어와 아직 답을 돌려주지 않은 질문 번호."""
    out = []
    for f in glob.glob(os.path.join(ledger, IN, 'done', '*.json')):
        r = load(f, {}) or {}
        aid = r.get('ask_id')
        if aid and not r.get('returned') and not os.path.exists(os.path.join(ledger, OUT, aid + '.json')):
            out.append((f, aid))
    return out


def cmd_put(a):
    opts = []
    for o in a.opt or []:
        rec = '(추천)' in o or o.startswith('★')
        opts.append({'t': o.replace('(추천)', '').lstrip('★').strip(), 'rec': rec})
    if len(opts) < 2:
        sys.exit('보기(--opt)는 2~4개')
    sid = re.sub(r'[^0-9A-Za-z_-]', '', a.sid or secrets.token_hex(4))[-8:]
    body = {'who': a.who, 'q': a.q, 'options': opts[:4], 'why': a.why or '', 'then': a.then or '', 'project': a.project or '', 'thread': a.thread or '',
            'sid': sid, 'model': a.model or '', 'put_at': now().isoformat(timespec='seconds')}
    name = f'{now():%Y%m%d-%H%M%S}-{sid}.json'
    p = os.path.join(a.ledger, IN, name)
    save(p, body)
    print(os.path.relpath(p, a.ledger))
    if a.push:
        g = lambda *x: subprocess.run(['git', '-C', a.ledger] + list(x), capture_output=True, text=True)
        g('add', IN)
        g('commit', '-q', '-m', f'승인실 질문 넣음 {name}')
        for i in range(4):
            if g('pull', '-q', '--rebase', 'origin', 'main').returncode == 0 and g('push', '-q', 'origin', 'HEAD:main').returncode == 0:
                print('푸시함 — 서버가 몇 분 안에 승인실·텔레그램에 올림')
                break
            g('rebase', '--abort')
            time.sleep(3 * (i + 1))
        else:
            print('푸시 실패 — 손으로 푸시하세요')


def cmd_idle(a):
    return 1 if (pending(a.ledger) or waiting(a.ledger)) else 0


def cmd_run(a):
    M = W()
    done_dir = os.path.join(a.ledger, IN, 'done')
    status = {'at': now().isoformat(timespec='minutes'), 'job': 'workroom-ask-in', 'put': [], 'returned': [], 'errs': []}
    for f in pending(a.ledger):
        body = load(f, None)
        name = os.path.basename(f)
        if not isinstance(body, dict):
            status['errs'].append(f'{name}: 읽기 실패')
            os.makedirs(done_dir, exist_ok=True)
            os.replace(f, os.path.join(done_dir, name))
            continue
        try:
            r = M.ask(a.data, body, 'ledger', verified=True)
            body.update({'ask_id': r['id'], 'posted_at': now().isoformat(timespec='seconds')})
            status['put'].append({'file': name, 'id': r['id']})
        except Exception as e:  # noqa: BLE001
            body.update({'error': str(e)[:200]})
            status['errs'].append(f'{name}: {str(e)[:120]}')
        save(os.path.join(done_dir, name), body)
        os.remove(f)
    for f, aid in waiting(a.ledger):
        # 비공개 장부에는 메모도 돌려주므로 공개 조회 대신 서버 원본을 읽는다.
        r = load(os.path.join(a.data, 'workroom-asks', aid + '.json'), {}) or {}
        if r.get('state') in ('answered', 'stale'):
            save(os.path.join(a.ledger, OUT, aid + '.json'),
                 {k: r.get(k) for k in ('id', 'state', 'choice', 'choice_text', 'note', 'answered_at', 'q', 'project', 'thread', 'who', 'sid')})
            b = load(f, {}) or {}
            b['returned'] = now().isoformat(timespec='seconds')
            save(f, b)
            status['returned'].append(aid)
    for t in threading.enumerate():   # 앱 알림(order_api.push_ask)이 뒤 실에서 끝나도록 잠깐 기다림
        if t is not threading.current_thread() and t.daemon:
            t.join(15)
    if a.out:
        save(os.path.join(a.ledger, a.out) if not os.path.isabs(a.out) else a.out, status)
    print(json.dumps(status, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['put', 'idle', 'run'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--data', default='/srv/seoks/state/radar-data')
    ap.add_argument('--out')
    ap.add_argument('--who', default='ca')
    ap.add_argument('--q')
    ap.add_argument('--opt', action='append')
    ap.add_argument('--why', help='왜 여쭙는지. 텔레그램 글에 그대로 들어감')
    ap.add_argument('--then', help='고르시면 무엇이 달라지는지 한두 문장')
    ap.add_argument('--project')
    ap.add_argument('--thread')
    ap.add_argument('--sid')
    ap.add_argument('--model')
    ap.add_argument('--push', action='store_true')
    a = ap.parse_args()
    return {'put': cmd_put, 'idle': cmd_idle, 'run': cmd_run}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main() or 0)
