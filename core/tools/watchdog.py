#!/usr/bin/env python3
"""생존 감시(0토큰) — 조용히 멈추는 일을 매시간 서버 코드가 본다(12/9 제미나이 기획 검토 5① 채택).

12/3~12/7 논리 카드 6일 멈춤·소화 카드 4일 0장을 아무도 몰랐다. 서버 작업 watchdog(매시 23분)이 셋을 보고,
이상이면 core/signal/hq/inbox/<시각>-감시-<무엇>.md 편지(급함 즉시)를 쓴다. 같은 일은 하루 한 장. 고쳐지면 다시 조용.
  ① 논리 카드 나이 > 26시간(매일 06:45 → 하루 + 2시간 여유) — 공개 core/thesis/status.json의 축별 made
  ② 소화 카드 지난 24시간 0장 — 서버 장부 cards(digest.get_cards). 장부가 없는 자리(클라우드)면 '확인 못 함'으로 건너뜀
  ③ 성적표 안 생김 — core/fusion/scorecard.json updated가 마지막 23:40 회차(늦게 줍기 포함 03:00까지)보다 옛것

    python3 core/tools/watchdog.py run  [--state DIR] [--hub DIR] [--now 2026-12-09T10:23+09:00] [--dry]
    python3 core/tools/watchdog.py selftest
"""
import datetime as dt
import glob
import json
import os
import sys

KST = dt.timezone(dt.timedelta(hours=9))
HUB0 = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CARD_MAX_H = 26
DIGEST_H = 24
SCORE_GRACE = dt.time(3, 0)   # 23:40 회차를 03:00까지 기다림(late_ok_min 180)


def _ts(s):
    try:
        t = dt.datetime.fromisoformat(str(s))
        return t if t.tzinfo else t.replace(tzinfo=KST)
    except (TypeError, ValueError):
        return None


def check_cards(hub, now):
    try:
        st = json.load(open(os.path.join(hub, 'core', 'thesis', 'status.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return {'kind': '논리카드', 'ok': False, 'why': 'core/thesis/status.json 없음·깨짐'}
    made = [t for t in (_ts(a.get('made')) for a in (st.get('axes') or {}).values()) if t]
    if not made:
        return {'kind': '논리카드', 'ok': False, 'why': 'status.json에 made 없음'}
    age = (now - max(made)).total_seconds() / 3600
    return {'kind': '논리카드', 'ok': age <= CARD_MAX_H, 'why': f'마지막 갱신 {max(made).isoformat(timespec="minutes")} — {age:.0f}시간 전',
            'fix': '서버 thesis-cards(06:45)·thesis-status 실행 기록(runner_log) 확인 → 실패면 다시 돌리기(core/runner/kick)'}


def digest_due(now):
    """지난 DIGEST_H시간 안에 끝난 소화 회차 중 발행 있는 것 — today.py 판정 그대로(12/14 H9). 못 불러오면 None(그대로 셈)."""
    try:
        sys.path.insert(0, os.path.join(HUB0, 'core', 'brief', 'tools'))
        import today
        return today.digest_due_between(now - dt.timedelta(hours=DIGEST_H), now)
    except Exception:  # noqa: BLE001
        return None


def check_digest(now, cards_fn=None):
    if cards_fn is None:
        sys.path.insert(0, os.path.join(HUB0, 'core', 'data'))
        try:
            import ledger
            import digest
        except Exception as e:  # noqa: BLE001
            return {'kind': '소화카드', 'ok': None, 'why': f'확인 못 함(가져오기 {type(e).__name__})'}
        if not glob.glob(os.path.join(ledger.root(), 'cards', '*.jsonl')):
            return {'kind': '소화카드', 'ok': None, 'why': '확인 못 함(이 자리에 카드 장부 없음)'}
        cards_fn = digest.get_cards
    due = digest_due(now)
    if due is not None and not due:
        return {'kind': '소화카드', 'ok': None, 'why': f'지난 {DIGEST_H}시간 발행 있는 소화 회차 없음(today.py --slot digest = none — 토 pm·일·월 am·휴장 다음 날)'}
    since = (now - dt.timedelta(hours=DIGEST_H)).isoformat(timespec='seconds')
    n = len(cards_fn(since=since))
    return {'kind': '소화카드', 'ok': n > 0, 'why': f'지난 {DIGEST_H}시간 새 카드 {n}장',
            'fix': '카드 쓰기 회차(소화 am·pm)가 돌았는지·seoks-ledger digest/inbox 푸시(inbox/bad 포함) 확인 → 빠진 묶음은 메움 카드(backfill_for)'}


def expected_score_day(now):
    """지금 있어야 할 성적표 날짜(마지막 23:40 회차 날)."""
    d = now.date()
    if now.time() >= SCORE_GRACE:
        return d - dt.timedelta(days=1)
    return d - dt.timedelta(days=2)


def check_score(hub, now):
    p = os.path.join(hub, 'core', 'fusion', 'scorecard.json')
    try:
        sc = json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return {'kind': '성적표', 'ok': False, 'why': 'core/fusion/scorecard.json 없음·깨짐'}
    want = expected_score_day(now).isoformat()
    got = str(sc.get('updated') or '')[:10]
    last = sc.get('last_ok') or '기록 없음'
    return {'kind': '성적표', 'ok': got >= want, 'why': f'성적표 날짜 {got or "없음"}(있어야 할 날 {want}) · 마지막 성공 {last}',
            'fix': '서버 fusion-score(23:40) 실행 기록 확인 → 실패면 로그의 첫 오류(풀·장부 체크아웃)부터, 다시 돌리기'}


def letter(hub, now, r, dry=False):
    box = os.path.join(hub, 'core', 'signal', 'hq', 'inbox')
    os.makedirs(box, exist_ok=True)
    p = os.path.join(box, now.strftime('%Y%m%d-%H%M') + f'-감시-{r["kind"]}.md')
    body = (f'# 생존 감시 — {r["kind"]} 멈춤 의심\n\n- 보낸 곳: 서버(watchdog)\n- 받는 곳: hq\n- 급함: 즉시\n- 종류: 경보\n'
            f'- 본 것: {r["why"]}\n- 할 일: {r.get("fix", "")}\n- 같은 일은 하루 한 장 — 고쳐지면 감시가 조용해진다(core/tools/watchdog.py).\n')
    if not dry:
        open(p, 'w', encoding='utf-8').write(body)
    return p


def run(hub=HUB0, state=None, now=None, dry=False, cards_fn=None):
    now = now or dt.datetime.now(KST)
    sp = os.path.join(state, 'watchdog.json') if state else None
    st = {}
    if sp and os.path.exists(sp):
        try:
            st = json.load(open(sp, encoding='utf-8'))
        except ValueError:
            st = {}
    today = now.date().isoformat()
    res = [check_cards(hub, now), check_digest(now, cards_fn), check_score(hub, now)]
    sent = []
    for r in res:
        if r['ok'] is False:
            box = os.path.join(hub, 'core', 'signal', 'hq', 'inbox')
            dup = st.get(r['kind']) == today or glob.glob(os.path.join(box, now.strftime('%Y%m%d') + f'-*-감시-{r["kind"]}.md')) \
                or glob.glob(os.path.join(box, 'done', now.strftime('%Y%m%d') + f'-*-감시-{r["kind"]}.md'))
            if not dup:
                sent.append(letter(hub, now, r, dry))
                st[r['kind']] = today
        elif r['ok'] is True and r['kind'] in st:
            st.pop(r['kind'], None)
    if sp and not dry:
        os.makedirs(state, exist_ok=True)
        json.dump(st, open(sp, 'w', encoding='utf-8'), ensure_ascii=False)
    for r in res:
        print(f"{r['kind']}: {'정상' if r['ok'] else ('확인 못 함' if r['ok'] is None else '이상')} — {r['why']}")
    for s in sent:
        print('편지', s)
    return res, sent


def selftest():
    import tempfile
    hub = tempfile.mkdtemp()
    stdir = tempfile.mkdtemp()
    os.makedirs(os.path.join(hub, 'core', 'thesis'))
    os.makedirs(os.path.join(hub, 'core', 'fusion'))
    now = dt.datetime(2026, 12, 9, 10, 23, tzinfo=KST)
    json.dump({'axes': {'ai': {'made': '2026-12-09T06:46+09:00'}, 'semi': {'made': '2026-12-09T06:46+09:00'}}},
              open(os.path.join(hub, 'core', 'thesis', 'status.json'), 'w'))
    json.dump({'updated': '2026-12-08', 'last_ok': '2026-12-08T23:41+09:00'}, open(os.path.join(hub, 'core', 'fusion', 'scorecard.json'), 'w'))
    good = lambda since: [{'id': 'c1'}]
    res, sent = run(hub, stdir, now, cards_fn=good)
    assert all(r['ok'] for r in res) and not sent, res
    # 카드 6일 멈춤 · 소화 0장 · 성적표 이틀 전
    json.dump({'axes': {'ai': {'made': '2026-12-03T06:46+09:00'}}}, open(os.path.join(hub, 'core', 'thesis', 'status.json'), 'w'))
    json.dump({'updated': '2026-12-07'}, open(os.path.join(hub, 'core', 'fusion', 'scorecard.json'), 'w'))
    res, sent = run(hub, stdir, now, cards_fn=lambda since: [])
    assert [r['ok'] for r in res] == [False, False, False] and len(sent) == 3, (res, sent)
    assert '144시간' in res[0]['why'] or '148시간' in res[0]['why'] or '시간 전' in res[0]['why']
    res, sent = run(hub, stdir, now + dt.timedelta(hours=1), cards_fn=lambda since: [])
    assert sent == [], '같은 날 두 번째 편지 없음'
    res, sent = run(hub, stdir, now + dt.timedelta(days=1), cards_fn=lambda since: [])
    assert len(sent) == 3, '다음 날 다시'
    # 새벽 01시엔 그제 성적표면 정상(23:40 회차 늦게 줍기 03:00까지)
    assert expected_score_day(dt.datetime(2026, 12, 10, 1, 0, tzinfo=KST)).isoformat() == '2026-12-08'
    assert expected_score_day(dt.datetime(2026, 12, 10, 3, 30, tzinfo=KST)).isoformat() == '2026-12-09'
    txt = open(sent[0], encoding='utf-8').read()
    assert '급함: 즉시' in txt and '받는 곳: hq' in txt
    assert check_digest(now, None)['ok'] in (None, True, False)
    # 12/14 H9 — 발행 없는 회차(토 pm·일 am/pm·월 am)만 낀 24시간은 0장이어도 경보 없음
    sun = dt.datetime(2026, 12, 13, 8, 23, tzinfo=KST)   # 토 08:23~일 08:23: 토 pm·일 am 모두 none
    mon = dt.datetime(2026, 12, 14, 8, 23, tzinfo=KST)   # 일 pm·월 am none
    for t in (sun, mon):
        r = check_digest(t, lambda since: [])
        assert r['ok'] is None and '발행 있는 소화 회차 없음' in r['why'], r
    assert check_digest(dt.datetime(2026, 12, 14, 19, 23, tzinfo=KST), lambda since: [])['ok'] is False, '월 pm은 셈'
    assert check_digest(dt.datetime(2026, 12, 12, 7, 23, tzinfo=KST), lambda since: [])['ok'] is False, '토 am은 셈'
    print('watchdog selftest 통과')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['selftest']:
        selftest()
    elif a[:1] == ['run']:
        g = lambda k, d=None: a[a.index(k) + 1] if k in a else d
        nw = _ts(g('--now')) if g('--now') else None
        run(g('--hub', HUB0), g('--state'), nw, '--dry' in a)
    else:
        print(__doc__)
