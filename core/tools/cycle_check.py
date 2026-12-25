#!/usr/bin/env python3
"""금융 앱 순환 점검 — 실적 → 레이더 → 브리프·TOP100 → 판단 기준 → 자산관리사 추천 고리의 '정상 기준'을 한 번에 코드로 본다
(석스님 12/20 "제대로 된건지 체크해봐.. 꾸준히 관리해.. 이게 사실 핵심", 순환 관리실 3시간 점검의 계산 몫 — 토큰 0).

정상 기준
  1 ports    core/wealth/ports/track.json·picks.json made가 가장 최근 화~토 08:05 칸 뒤(30분 여유)
  2 fresh    core/wealth/fresh_inputs.py check — 늦은 재료 0
  3 slots    core/tools/slot_audit.py --days 2 — 놓친·실패 칸 0
  4 council  장부 wealth/ports/council/<그 토요일의 ISO 주>/ask.json — at이 토 11:00 전, deadline 날짜가 그 토요일
  5 radar    radar/handoff.json built 36시간 안 · core/brief/lens/latest.json date 오늘(01:30 뒤) · core/data/flow_status.json at 12시간 안
  6 b        core/b/inbox(완료 폴더 밖)의 B 일감 중 마감이 지났는데 결과 파일이 없는 것
  7 feeds    core/series/mem_cn.json(중국 메모리 도매, feed-industry 19:40·평일 23:10) updated 28시간 안·원천 날짜 3일 안·바구니 5칸
  7b silicon 장부 snap/silicon/series.json(Silicon Data 비공개 쌓기) updated 30시간 안
  8 etf      화~토 08:10 뒤(12/22부터): 빈칸 ETF 4개(RISE 0176E0·495940, HANARO 461340·0219Z0)의 앞 한국 거래일 보유가 원장 집 파일(snap/etf/home) 또는 홈페이지 수집(snap/etf/us_hold, src=site)에 있나

  python3 core/tools/cycle_check.py --ledger <seoks-ledger> [--hub .] [--json 경로] [--md 경로] [--now 2026-12-20T08:37+09:00]
--json에 이전 결과가 있으면 빈 곳마다 연속 횟수(runs)를 이어 센다.
끝 코드 0 = 빈 곳 없음, 1 = 빈 곳 있음. 보유 종목·비중·숫자는 다루지 않는다(파일 이름·시각·작업 이름만).
"""
import argparse, datetime as dt, glob, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))


def ts(s):
    if not s:
        return None
    s = str(s).strip().replace('Z', '+00:00')
    try:
        t = dt.datetime.fromisoformat(s)
    except ValueError:
        try:
            t = dt.datetime.fromisoformat(s[:10])
        except ValueError:
            return None
    return t if t.tzinfo else t.replace(tzinfo=KST)


def jload(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return None


def gap(items, key, what, fix):
    items.append({'key': key, 'what': what, 'fix': fix})


def c_ports(H, now, out):
    t = now - dt.timedelta(minutes=30)
    d = t.date()
    while True:  # 가장 최근 화~토(weekday 1~5) 08:05 칸
        slot = dt.datetime.combine(d, dt.time(8, 5), KST)
        if d.weekday() in (1, 2, 3, 4, 5) and slot <= t:
            break
        d -= dt.timedelta(days=1)
    for f in ('track.json', 'picks.json'):
        m = ts((jload(os.path.join(H, 'core/wealth/ports', f)) or {}).get('made'))
        if not m or m < slot:
            gap(out, f'ports:{f}', f'core/wealth/ports/{f} made {m:%m-%d %H:%M}' if m else f'core/wealth/ports/{f} made 없음',
                f'wealth-ports-track {slot:%m-%d %H:%M} 칸 뒤 실행 없음 — 서버에서 한 번 돌리고 due() 칸 놓침 원인 고침')
    return slot


def c_fresh(L, H, now, out):
    sys.path.insert(0, os.path.join(H, 'core', 'wealth'))
    try:
        import fresh_inputs as F
        bad = F.check(L, H)
    except Exception as e:
        gap(out, 'fresh:error', f'fresh_inputs 실행 실패 {type(e).__name__}', 'fresh_inputs.py 고침')
        return
    for b in bad:
        gap(out, f'fresh:{b[0]}', f'{b[0]} 늦음 ({" · ".join(str(x) for x in b[1:3])})', f'만드는 작업 {b[3] if len(b) > 3 else ""} 다시 돌림')


def c_slots(H, out):
    try:
        r = subprocess.run([sys.executable, os.path.join(H, 'core/tools/slot_audit.py'), '--days', '2', '--hub', H],
                           capture_output=True, text=True, timeout=180)   # 12/25: cycle_watch가 이 도구를 240초에 끊는다 — 그보다 짧아야 나머지 점검이라도 남음
        txt = r.stdout
    except Exception as e:
        gap(out, 'slots:error', f'slot_audit 실행 실패 {type(e).__name__}', 'slot_audit.py 고침')
        return
    m = re.search(r'기록 (\d\d-\d\d \d\d:\d\d) KST', txt)
    ck = ts((jload(os.path.join(H, 'core/ops/runner_status.json')) or {}).get('checked_at'))
    if not ck or dt.datetime.now(KST) - ck > dt.timedelta(hours=4):
        gap(out, 'slots:status-stale', f'core/ops/runner_status.json checked_at {ck:%m-%d %H:%M}' if ck else 'runner_status.json checked_at 없음',
            'runner-log·상태 사본이 4시간 넘게 안 올라옴 — 그 뒤 칸 놓침은 못 봄. 사본 올리는 작업 고침')
    for line in txt.splitlines():
        c = [x.strip() for x in line.strip('|').split('|')]
        if len(c) >= 6 and c[2].isdigit() and c[0] not in ('작업', '(없음)'):
            # 12/21 A 신선도: 창이 2일이라 한 번 놓친 칸이 이틀 내내 '연속 N회'로 다시 보임 — 마지막 놓친 칸이 12시간 넘게 지났으면 지난 기록이라고 적는다
            old = ''
            try:
                now = dt.datetime.now(KST)
                lm = dt.datetime.strptime(f'{now.year}-{c[4]}', '%Y-%m-%d %H:%M').replace(tzinfo=KST)
                if lm > now + dt.timedelta(days=1):
                    lm = lm.replace(year=now.year - 1)
                if now - lm > dt.timedelta(hours=12) and (len(c) < 7 or c[6] not in ('fail', 'stale', 'oom')):   # 12/24: 마지막 회차가 실패면 지난 칸이 아님
                    old = ' · 지난 칸(그 뒤 새 놓침 없음 — 창에서 빠질 때까지 남음)'
            except ValueError:
                pass
            lastfail = len(c) >= 7 and c[6] in ('fail', 'stale', 'oom')
            gap(out, f'slot:{c[0]}', f'{c[0]} 놓침 {c[2]}·실패 {c[3]} (마지막 {c[4]}{" · " + c[5] if c[5] else ""}{" · 마지막 회차 " + c[6] if lastfail else ""}){old}',
                '지난 칸이면 할 일 없음' if old else '실행기 state·jobs.json 칸 확인, 끈 것이면 off와 까닭')
    return m.group(1) if m else None


def c_council(L, now, out):
    d = now.date()
    while d.weekday() != 5:
        d -= dt.timedelta(days=1)
    sat11 = dt.datetime.combine(d, dt.time(11, 0), KST)
    y, w, _ = d.isocalendar()
    wk = f'{y}-W{w:02d}'
    a = jload(os.path.join(L, 'wealth/ports/council', wk, 'ask.json'))
    if not a:
        if now >= sat11:
            gap(out, f'council:{wk}', f'주간 포트 협의체 {wk} ask.json 없음', f'{wk}를 임시 협의체로 열기(마감 요청+3시간), 주는 칸 토요일로 잡게 ask 고침')
        return wk
    at, dl = ts(a.get('at')), ts(a.get('deadline'))
    # 늦게 돈 회차(meeting_for 설계): 토 11시 뒤~일요일에 열려도 마감을 물은 뒤 3시간으로 미룬 것이면 정상(12/21 순환 점검 1)
    late_ok = bool(at and dl and sat11 <= at < sat11 + dt.timedelta(hours=37) and dt.timedelta(0) < dl - at <= dt.timedelta(hours=3, minutes=5))
    if not at or not dl or (not late_ok and (at >= sat11 or dl.date() != d)):
        gap(out, f'council:{wk}', f'{wk} ask at {at:%m-%d %H:%M}·마감 {dl:%m-%d}' if at and dl else f'{wk} ask 시각 칸 없음',
            '토 11시 전 열림·그 토요일 마감이어야 함 — saturday_for() 칸 기준으로')
    return wk


def c_radar(H, now, out):
    b = ts((jload(os.path.join(H, 'radar/handoff.json')) or {}).get('built'))
    if not b or now - b > dt.timedelta(hours=36):
        gap(out, 'radar:handoff', f'radar/handoff.json built {b:%m-%d %H:%M}' if b else 'radar/handoff.json built 없음', '레이더 인계 작업 다시 돌림')
    lz = (jload(os.path.join(H, 'core/brief/lens/latest.json')) or {}).get('date')
    if now.time() >= dt.time(1, 30) and lz != now.date().isoformat():
        gap(out, 'radar:lens', f'core/brief/lens/latest.json date {lz}', 'report-lens(00:10) 다시 돌림')
    f = ts((jload(os.path.join(H, 'core/data/flow_status.json')) or {}).get('at'))
    if not f or now - f > dt.timedelta(hours=12):
        gap(out, 'radar:flow', f'core/data/flow_status.json at {f:%m-%d %H:%M}' if f else 'flow_status.json at 없음', 'flow-check 다시 돌림')


def c_b(H, now, out):
    for p in sorted(glob.glob(os.path.join(H, 'core/b/inbox/*.md'))):
        if os.path.exists(os.path.join(H, 'core/b/inbox/done', os.path.basename(p))):
            continue   # 이미 끝난 일감(12/25 오늘탭조사: 11:05에 done으로 갔는데 빈 곳으로 네 번 남음 — 작업 사본에 옛 파일이 남아도 세지 않게)
        txt = open(p, encoding='utf-8').read(4000)
        m = re.search(r'마감[^0-9\n]*(\d{4})-(\d\d)-(\d\d)\s+(\d\d):(\d\d)', txt)
        r = re.search(r'결과 둘 곳[:：]\s*`?([^\s`(]+)', txt)
        if not m or not r:
            continue
        dl = dt.datetime(*map(int, m.groups()), tzinfo=KST)
        if dl > now or dl < now - dt.timedelta(days=3):
            continue
        if not os.path.exists(os.path.join(H, r.group(1))):
            gap(out, f'b:{os.path.basename(p)}', f'B 일감 {os.path.basename(p)} 마감 {dl:%m-%d %H:%M} 지남, 결과 {r.group(1)} 없음',
                '대안 바꿔 재요청(마감 3시간)')


def c_feeds(H, now, out):
    """새 원천 신선도(12/20 중국 메모리 도매가 스레드 부탁) — 브리프 Desk 지표판 둘째 줄·석코노미 반도체 재료가 읽음."""
    m = jload(os.path.join(H, 'core/series/mem_cn.json')) or {}
    up = ts(str(m.get('updated') or '').replace(' KST', '').replace(' ', 'T') + '+09:00') if m.get('updated') else None
    if not up or now - up > dt.timedelta(hours=28):
        gap(out, 'feeds:mem_cn', f'core/series/mem_cn.json updated {up:%m-%d %H:%M}' if up else 'core/series/mem_cn.json updated 없음',
            'feed-industry(19:40·평일 23:10) 실행 기록·core/data/feeds/status.json mem_cn 줄 확인, core/data/feed_mem_cn.py 손으로 한 번')
    sd = str(m.get('src_updated') or '')[:10]
    if up and re.match(r'\d{4}-\d\d-\d\d$', sd) and (now.date() - dt.date.fromisoformat(sd)).days > 3:
        gap(out, 'feeds:mem_cn-src', f'mem_cn 원천(电脑报价网) 날짜 {sd} — 3일 넘게 안 바뀜', '원천 화면 구조 바뀜·막힘 확인(feed_mem_cn.py)')
    b = m.get('board') or {}
    if up and len([k for k, v in b.items() if (v or {}).get('n')]) < 5:
        gap(out, 'feeds:mem_cn-board', f'mem_cn 바구니 {len(b)}칸 중 값 있는 칸 부족', 'feed_mem_cn.py 품목 맞추기(같은 품목 같은 비중) 확인')


def c_silicon(L, now, out):
    """Silicon Data 지수 비공개 쌓기(12/21, 서버 silicon-index 10:20·22:20) — 장부 snap/silicon/series.json updated 30시간 안. 값은 안 읽음."""
    up = ts((jload(os.path.join(L, 'snap/silicon/series.json')) or {}).get('updated'))
    if not up or now - up > dt.timedelta(hours=30):
        gap(out, 'feeds:silicon', f'장부 snap/silicon/series.json updated {up:%m-%d %H:%M}' if up else '장부 snap/silicon/series.json 없음',
            '서버 silicon-index 기록 확인, 깨우기 core/runner/kick/silicon-index.txt — 30일 창이라 30일 넘게 빠지면 메울 수 없음')


ETF_FILL = {'RISE': ['0176E0', '495940'], 'HANARO': ['461340', '0219Z0']}


def prev_kr_day(H, d):
    cal = jload(os.path.join(H, 'core', 'calendar.json')) or {}
    cl = (cal.get('kr') or {}).get('closed') or []
    closed = set(x if isinstance(x, str) else x.get('date', '') for x in (cl.keys() if isinstance(cl, dict) else cl))
    d -= dt.timedelta(days=1)
    while d.weekday() >= 5 or d.isoformat() in closed:
        d -= dt.timedelta(days=1)
    return d


def site_held(hold, code, day):
    """us_changes 장부(us_hold)의 지금·직전 보유 중에 그날 운용사 원천(src=site) 보유가 있나."""
    for k in ('cur', 'prev'):
        x = (hold.get(code) or {}).get(k) or {}
        if x.get('src') == 'site' and x.get('date') == day.isoformat() and x.get('h'):
            return True
    return False


def c_etf(L, H, now, out):
    """브리프 Active ETF 빈칸 4개(제미나이 채움 etf-gem-fill 07:35 → etf-board 08:00, 첫 실행 12/22 화)가 실제로 채워졌나."""
    if now.date() < dt.date(2026, 12, 22) or now.weekday() not in (1, 2, 3, 4, 5) or now.time() < dt.time(8, 10):
        return
    want = prev_kr_day(H, now.date())
    # 12/22: 채움 길은 둘 — 집 파일(컴퓨터·제미나이)과 운용사 홈페이지 직접 수집(HANARO는 집 파일 없이 us_hold에 src=site로 들어옴). 둘 다 없을 때만 빈 곳.
    hold = jload(os.path.join(L, 'snap/etf/us_hold/state.json')) or {}
    for house, codes in ETF_FILL.items():
        f = os.path.join(L, 'snap/etf/home', f'{house}-{want:%Y%m%d}.json')
        e = (jload(f) or {}).get('etfs') or {}
        miss = [c for c in codes if not (e.get(c) or {}).get('rows') and not site_held(hold, c, want)]
        if miss:
            gap(out, f'etf:{house}', f'ETF 빈칸 {house} {",".join(miss)} — {want:%m-%d} 집 파일·홈페이지 수집 모두 보유 없음',
                'etf-gem-fill(07:35) 기록·core/agents/gemchat/out/<오늘>-ETF빈칸.md(제미나이 결과) 있나, gem_fill.py 상태 줄의 까닭(ISIN 빠짐·기준일 옛날)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--hub', default=HUB)
    ap.add_argument('--json'); ap.add_argument('--md'); ap.add_argument('--now')
    A = ap.parse_args()
    H, L = os.path.realpath(A.hub), os.path.realpath(A.ledger)
    now = ts(A.now) if A.now else dt.datetime.now(KST)
    now = now.astimezone(KST)
    g = []
    slot = c_ports(H, now, g)
    c_fresh(L, H, now, g)
    upto = c_slots(H, g)
    wk = c_council(L, now, g)
    c_radar(H, now, g)
    c_b(H, now, g)
    c_feeds(H, now, g)
    c_silicon(L, now, g)
    c_etf(L, H, now, g)
    prev = {x['key']: x.get('runs', 1) for x in ((jload(A.json) or {}).get('gaps') or [])} if A.json else {}
    for x in g:
        x['runs'] = prev.get(x['key'], 0) + 1  # 연속 몇 번째 점검에서 보였나(3시간 간격 — 2 이상이면 마감 지나도 안 고쳐진 것)
    res = {'at': now.strftime('%Y-%m-%dT%H:%M+09:00'), 'ports_slot': slot.strftime('%m-%d %H:%M'), 'runner_log_upto': upto,
           'council_week': wk, 'n': len(g), 'gaps': g}
    md = [f'# 금융 순환 점검 {now:%m-%d %H:%M} KST — 빈 곳 {len(g)}', '',
          f'- 기준: 포트 칸 {res["ports_slot"]} · 실행 기록 {upto} · 협의체 {wk}', '']
    md += [f'- **{x["what"]}** → {x["fix"]}' + (f' · 연속 {x["runs"]}회' if x['runs'] > 1 else '') for x in g] or ['- 빈 곳 없음']
    txt = '\n'.join(md) + '\n'
    if A.json:
        json.dump(res, open(A.json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if A.md:
        open(A.md, 'w', encoding='utf-8').write(txt)
    print(txt)
    sys.exit(1 if g else 0)


if __name__ == '__main__':
    main()
