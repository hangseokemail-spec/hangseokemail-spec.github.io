#!/usr/bin/env python3
"""추천 포트 넷 — 매일 아침 다시 보기 (석스님 2026-12-25 07:03 "왜 이 판정의 시간은 23일이지? 얘가 하는 판단 시점에 대한 조정이 필요해").

  python3 core/wealth/ports_daily.py tick     --ledger <seoks-ledger> --hub <허브> [--now ISO]   서버가 아침마다 여러 번(할 일 없으면 바로 끝)
  python3 core/wealth/ports_daily.py check    --ledger L --hub H [--sess 2026-12-24]             판단 쪽이 verdict.json을 올리기 전에
  시험: python3 core/wealth/test_ports_daily.py

계기: 화면의 '판단' 시각은 모아보기 판단 파일의 저장 시각이었다. 계좌 줄만 고쳐도 바뀌고, 포트를 다시 보지 않은 날도 새것처럼 보였다.
주중에는 방아쇠가 울릴 때만 포트를 봤고 넷을 다시 판단하는 자리가 토요일뿐이었다.

순서(미국 거래일마다 한 번, 한국 시각 다음 날 아침):
  1 make    확정 종가가 네 포트의 모든 종목에 들어오면 → 담은 종목의 이익 추정을 새로 받고(est_now.json) → ports_track으로 근거 9칸을 다시 재고
            → 장부 wealth/ports/daily/<미국 날짜>/pack.json(바뀐 칸·종목 등락·추정·빼는 조건·새 소식·실적 일정) → 아스트라 의견 요청 + B 판단 일감(모델 top)
  2 다시    45분 안에 verdict.json이 없으면 API 실행기로 한 번 더, 2시간이면 전략실 경보(하루 한 장씩)
  3 publish verdict.json 검사 → 공개 core/wealth/ports/daily.json(화면이 읽음) → '토요 안건'은 안건 줄에, '급한 회의'는 임시 협의체를 바로 엶
이 자리는 구성을 바꾸지 않는다. 바꾸는 길은 협의체(ports_council.py — Fable이 정하고 아스트라가 참석한 때만)뿐이다.
못 본 날: daily.json의 next[]에 앞으로 볼 거래일과 마감(다음 날 08:30)을 미리 적어 두어, 서버가 멈춰도 화면이 스스로 '아직 못 봄'을 안다.
토큰 0(판단 일감만 AI). 출력에는 종목·비중을 찍지 않는다. 표준 라이브러리만(yfinance는 있으면).
"""
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402
import cond_check as CC  # noqa: E402
import ports_council as PC  # noqa: E402
import ports_track as PT  # noqa: E402

STANCE = ('유지', '토요 안건', '급한 회의')
NAMES = {'flow': '시대 흐름', 'growth': '성장(실적)', 'est': '추정치 변화', 'val': '밸류에이션', 'trend': '추세', 'money': '자금흐름',
         'fit': '목적 달성', 'counter': '반론', 'break': '깨지는 조건'}
LV = {'g': '좋음', 'y': '보통', 'r': '나쁨'}
AGAIN_MIN, ALARM_MIN = 45, 120     # 판단이 안 왔을 때 다시 맡기는 시간 · 경보
PX_ALARM = (8, 0)                  # 이 시각까지 새 종가가 없으면 경보
DUE = (8, 30)                      # 브리프가 나오는 시각 — 이때까지 화면에 실려야 함
ADHOC_GAP_D = 3                    # 같은 포트로 임시 협의체를 다시 여는 최소 간격(일)


def ddir(L, sess):
    return os.path.join(L, 'wealth', 'ports', 'daily', sess)


def pub_path(hub):
    return os.path.join(hub, 'core', 'wealth', 'ports', 'daily.json')


def last_session(t):
    """마감이 지나 종가가 확정된 마지막 미국 거래일(휴장·반일장은 core/calendar.json)."""
    d, final = CC.session('us', t)
    return (d if final else CC.prev_session('us', d)).isoformat()


def ahead(sess, n=8):
    """앞으로 볼 거래일 [{sess, due}]와 그 사이 휴장일(주말은 뺌) — 휴장일 표가 없는 해에서 멈춘다."""
    d, nxt, closed = dt.date.fromisoformat(sess), [], []
    while len(nxt) < n:
        d += dt.timedelta(days=1)
        try:
            op = CC.is_open('us', d)
        except ValueError:
            break
        if op:
            due = dt.datetime.combine(d + dt.timedelta(days=1), dt.time(*DUE), tzinfo=B.KST)
            nxt.append({'sess': d.isoformat(), 'due': due.isoformat(timespec='minutes')})
        elif d.weekday() < 5:
            closed.append(d.isoformat())
    return nxt, closed


def missing_px(hub, tickers, sess):
    import perf as PF
    return sorted(t for t in tickers if sess not in (PF._px_series(hub, t) or {}))


def fetch_est(hub, tickers, today, gap=1.0):
    """담은 종목만 이익 추정을 지금 다시 받는다 → est_now.json(break_rules._yf·port_evidence.load_pool이 겹쳐 읽음). 못 받으면 앞의 값."""
    p = os.path.join(hub, 'core', 'wealth', 'ports', 'est_now.json')
    try:
        import yfinance as yf
        sys.path.insert(0, os.path.join(hub, 'core', 'data'))
        import yf_est as Y
    except ImportError:
        return 0
    px, data, fail = Y.pool_px(tickers), {}, []
    for i, t in enumerate(tickers):
        if i:
            time.sleep(gap)
        try:
            r = Y.one(yf, t)
            if not r.get('eps_trend') or not r.get('earnings_estimate'):
                fail.append(t)
                continue
            v, day = px.get(t, (None, None))
            r.update(derived=Y.derive(r, v), px_asof=day, got=today)
            data[t] = r
        except Exception as e:  # noqa: BLE001 — 한 종목이 막혀도 나머지는 받음
            fail.append(t)
            if len(fail) >= 3 and not data:
                print(f'이익 추정 받기 멈춤: {type(e).__name__}', file=sys.stderr)
                break
    if data:
        B.write(p, {'at': today, 'about': '추천 포트에 담은 종목의 이익 추정(매일 아침 판단 직전, ports_daily.py)', 'fail': fail, 'data': data}, mode=0o644)
    return len(data)


def cells_of(pub):
    return {p.get('direction') or p.get('title'): p.get('evidence') or {} for p in ((pub or {}).get('j') or {}).get('picks') or []}


def flips(old, new):
    """좋음·보통·나쁨이 달라진 칸."""
    return [{'cell': NAMES[k], 'from': LV[(old.get(k) or {}).get('level')], 'to': LV[(new.get(k) or {}).get('level')], 'now': new[k].get('text')}
            for k in NAMES if (old.get(k) or {}).get('level') in LV and (new.get(k) or {}).get('level') in LV and old[k]['level'] != new[k]['level']]


def proven(c):
    """공개 매체(등급 A·B)의 근거가 하나라도 있는 카드인가. X·텔레그램·블로그뿐이면 아직 확인 안 된 말."""
    return c.get('fact') != '소문' and any(isinstance(s, dict) and s.get('grade') in ('A', 'B') for s in c.get('src') or [])


def src_name(s):
    """근거 이름 — X·텔레그램은 방 이름을 싣지 않는다(비공개 방의 이름이 판단 글로 나가지 않게)."""
    if s.get('grade') in ('A', 'B'):
        return s.get('name')
    return {'tg': '텔레그램', 'x': 'X'}.get(str(s.get('src_key') or '').split(':')[0], '등급 낮은 웹')


def news_of(L, tickers, since, today, per=4):
    """정보원 소화 카드 가운데 담은 종목이 든 것 — {티커: [한 일…]}과 그날의 큰 줄거리."""
    rows, seen, gist, cards = [], set(), [], {}
    for d in sorted(glob.glob(os.path.join(L, 'digest', 'day', '20*'))):
        day = os.path.basename(d)
        if not since < day <= today:
            continue
        for f in ('am.json', 'pm.json'):
            for c in (B.load(os.path.join(d, f), {}) or {}).get('cards') or []:
                cards[c.get('event_id')] = c
                hit = [t for t in c.get('syms') or [] if t in tickers]
                if hit and c.get('event_id') not in seen:
                    seen.add(c.get('event_id'))
                    rows.append((c.get('score') or 0, day, hit, c))
        gist = [('' if x.get('cards') and all(proven(cards.get(i) or {}) for i in x['cards']) else '[미확인 섞임] ') + str(x.get('text') or '')
                for x in (B.load(os.path.join(d, 'gist.json'), {}) or {}).get('lines') or []] or gist
    out = {}
    for sc, day, hit, c in sorted(rows, key=lambda r: -r[0]):
        one = {'day': day, 'say': ('[소문] ' if c.get('fact') == '소문' else '' if proven(c) else '[미확인] ') + (c.get('claim') or ''), 'src': list(dict.fromkeys(src_name(s) for s in c.get('src') or [] if isinstance(s, dict)))[:2]}
        free = [t for t in hit if len(out.get(t, [])) < per]
        if free:   # 여러 종목에 걸린 소식은 한 번만 싣고 나머지는 이름만
            out.setdefault(free[0], []).append({**one, 'also': [t for t in hit if t != free[0]]})
    return out, gist[:8]


def earn_of(hub, tickers, sess):
    d = B.load(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), {}) or {}
    ix = {c: i for i, c in enumerate(d.get('cols') or [])}
    if not {'date', 'symbol'} <= set(ix):
        return None   # 일정을 못 읽음 — 빈 목록(발표 없음)과 다름
    end = (dt.date.fromisoformat(sess) + dt.timedelta(days=10)).isoformat()
    return sorted([r[ix['date']], r[ix['symbol']]] for r in d.get('rows') or [] if r[ix['symbol']] in tickers and sess <= r[ix['date']] <= end)


def tail_px(hub, tickers, sess):
    """Stock 종가 파일이 아직이면 공동 시세 풀(확정 종가)로 그 하루를 잇는다. 허브 파일은 건드리지 않고 이 실행 동안만."""
    import perf as PF
    sys.path.insert(0, os.path.join(hub, 'core', 'data'))
    import prices as PR
    out = {}
    for t in tickers:
        last = max(PF._px_series(hub, t) or {'': 0})
        if not last or last >= sess:
            continue
        try:
            rows = PR.get_daily([t], since=dt.date.fromisoformat(last) - dt.timedelta(days=10), app='wealth-ports-daily', allow_fetch=False).get(t) or []
            adj = {r['date'][:10]: float(r.get('adjclose') or r.get('close') or 0) for r in rows}
        except Exception as e:  # noqa: BLE001
            print(f'풀 읽기 실패: {type(e).__name__}')
            continue
        if adj.get(last) and adj.get(sess):
            out[t] = {'last': last, 'mult': {d: v / adj[last] for d, v in adj.items() if last < d <= sess and v > 0}}
    p = os.path.join(tempfile.gettempdir(), f'ports-px-tail-{os.getpid()}.json')
    B.write(p, out)
    os.environ['PX_TAIL'] = p
    return len(out)


def day_ret(P, t, sess):
    s = P.px(t)
    ks = sorted(k for k in s if k <= sess)
    return round((s[ks[-1]] / s[ks[-2]] - 1) * 100, 1) if len(ks) > 1 and ks[-1] == sess and PC.price(s[ks[-2]]) else None


def last_change(hub):
    tr = (B.load(os.path.join(hub, 'core', 'wealth', 'ports', 'track.json'), {}) or {}).get('ports') or {}
    out = {}
    for k, v in tr.items():
        ds = [c['d'] for c in v.get('changes') or [] if c.get('d')]
        out[k] = max(ds) if ds else None
    return out


def make_pack(L, hub, sess, t, old_pub):
    ports, _, _ = PC.ports_of(L, hub)
    d = dt.date.fromisoformat(sess)
    sat = d + dt.timedelta(days=5 - d.weekday())
    P, key = PC.Pool(hub, sat), PC.week_key(sat)
    pub = B.load(os.path.join(hub, 'core', 'wealth', 'ports', 'picks.json'), {}) or {}
    track = B.load(os.path.join(hub, 'core', 'wealth', 'ports', 'track.json'), {}) or {}
    trig, inside, old, new = PC.triggers_of(L, key, sat), PC.sp500_now(), cells_of(old_pub), cells_of(pub)
    tick = sorted({h['ticker'] for p in ports for h in p['holdings']})
    prev = B.load(pub_path(hub), {}) or {}
    since = prev.get('sess') if (prev.get('sess') or '') < sess else None
    news, gist = news_of(L, set(tick), since or (d - dt.timedelta(days=2)).isoformat(), t.date().isoformat())
    out = {'v': 1, 'sess': sess, 'made': B.stamp(t), 'est_asof': P.yat, 'gist': gist, 'market': PC.market_of(hub, sat),
           'spy': day_ret(P, 'SPY', sess), 'qqq': day_ret(P, 'QQQ', sess), 'earnings': earn_of(hub, set(tick), sess), 'news': news, 'ports': []}
    for p in ports:
        k = p['port']
        before = next((x for x in prev.get('ports') or [] if x.get('port') == k), {})
        fund = [dict(PC.fund_of(P, h), w=h['weight'], day=day_ret(P, h['ticker'], sess)) for h in p['holdings']]
        for f in fund:
            f.pop('radar', None)
        out['ports'].append({'port': k, 'ruler': PC.RULER[k], 'fund': fund, 'triggers': trig.get(k, []), 'perf': PC.perf_of(P, p, track),
                             'cells': {NAMES[c]: f"{LV.get(v.get('level'), '자료 없음')} — {v.get('text')} ({v.get('asof')})" for c, v in (new.get(k) or {}).items() if c in NAMES},
                             'flips': flips(old.get(k) or {}, new.get(k) or {}), 'outside': PC.outside_of(p, inside), 'recent_adhoc': recent_adhoc(L, k, t),
                             'last_time': {x: before.get(x) for x in ('stance', 'why', 'watch') if before.get(x)}})
    return out


FIRST_FROM = '2026-12-28'   # 이 종가 판단부터 first가 필수(12/25 10:50 석스님 — 셋이 따로 의견을 내고 페이블이 정한다)
FRAME = {'sess': '', 'by': 'fable|opus', 'seats': {'gpt': '참석|미도착', 'gemini': '참석|미도착'},
         'first': {k: '다른 의견을 열기 전에 고른 답(유지|토요 안건|급한 회의)' for k in ('공격', '방어', '노후', '올라운드')},
         'turned': {'first와 최종 답이 다른 포트': '무엇을 듣고 바꿨나 한 문장(같으면 빈칸)'}, 'heard_at': '의견 파일을 마지막으로 확인한 시각(ISO, +09:00)', 'at': '다 쓴 시각(ISO, +09:00)', 'stance_used': '대세 협의체의 답을 반영했는지와 그 이유 한두 문장',
         'ports': [{'port': '공격|방어|노후|올라운드', 'stance': '유지|토요 안건|급한 회의', 'new': '지난번 판단 뒤 새로 나온 것 한 문장(없으면 "새로 나온 것이 없다")',
                    'why': '그래서 왜 그대로 두나, 또는 왜 회의에 올리나 — 두세 문장', 'watch': '이 판단이 바뀌는 때 한 문장', 'fresh': '급한 회의이고 recent_adhoc에 같은 포트 회의가 있을 때만: 그 회의가 다루지 않은 새 사실 한 문장',
                    'src': ['근거 자료 이름과 날짜'], 'split': [{'who': '아스트라', 'say': '그 자리의 의견', 'why': '그 근거', 'not_taken': '채택하지 않은 이유'}]}]}


# 석스님 12/25 07:19 — 과거 시험은 정하는 근거가 아니라 낙폭과 상관성을 재는 도구
ORDER = ('보는 순서: ① 추세와 최근 흐름, 돈이 몰리는 곳 ② 바뀌는 환경에서도 해자를 지키는가 ③ 이익이 늘 개연성 ④ 튼튼한 재무. '
         '과거 시험 성적(backtest)은 최대 낙폭과 종목끼리의 상관성을 보는 참고일 뿐 결정의 근거로 쓰지 않는다. '
         '과거는 비슷한 거시 상황에서 사람들이 어떻게 움직였는지를 볼 때만 끌어온다. 방어와 노후는 목적(덜 떨어지기, 연금)을 먼저 본다.')


def seat_prompt(pack, seat='아스트라(로직 반론)'):
    sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
    import motto
    return (f'너는 추천 포트 넷을 매일 아침 다시 보는 자리의 {seat}다. ' + motto.guide('ports')
            + '\n\n포트마다 유지 / 토요 안건(지금은 두고 토요일 협의체에서 다시 논의) / 급한 회의(토요일까지 기다리면 손해가 분명한 새 사실) 가운데 하나를 고르고, '
            '근거에서 결론으로 건너뛴 곳과 이미 가격에 반영된 것을 짚는다. 가격만으로 판다 금지, 현금 권고 금지. ' + ORDER + ' ' + PC.STANCE_ASK + ' JSON만 답한다:\n'
            + json.dumps({'stance_used': '', 'ports': [{'port': '', 'stance': '', 'why': '두 문장', 'risk': '틀릴 조건'}]}, ensure_ascii=False)
            + '\n\n[자료]\n' + json.dumps(pack, ensure_ascii=False))


def task_body(sess, title, api=False):
    rel = f'wealth/ports/daily/{sess}'
    return (f"# {title} (자동 — 서버 core/wealth/ports_daily.py)\n- 보낸 곳: hq(서버 코드)\n- 받는 곳: b\n- 급함: 즉시\n- 할 때: 바로\n- 모델: top\n"
            + ('- 실행: API\n' if api else '') +
            f"- 상한: 웹 검색 8회 · 15분 · 계정 B 사용량 약 2% 안\n- 참조(비공개 장부): `{rel}/pack.json`\n"
            f"- 할 일: `core/future/MOTTO.md`와 JUDGE.md 14절 '매일 아침 다시 보기'를 읽는다. 장부 `{rel}/pack.json`(미국 {sess} 종가로 다시 잰 근거 9칸·달라진 칸·"
            f"종목 등락·이익 추정·빼는 조건·새 소식·실적 일정)**만 먼저 읽고 네 답을 first에 정해 둔 다음**, `wealth/council-out/daily-{sess}-gpt.gpt.json`(아스트라)과 `wealth/council-out/daily-{sess}-gem.gemini.json`(네온) 의견을 연다(없으면 5분만 기다리고 '미도착'으로). "
            f"포트 넷마다 하나를 정해 `{rel}/verdict.json` **한 파일만** 쓴다. 이미 있으면 아무것도 하지 않고 끝낸다. 틀: {json.dumps({**FRAME, 'sess': sess}, ensure_ascii=False)}\n"
            "  - **유지**: 새로 나온 것이 넣은 이유를 깨지 않는다. **토요 안건**: 지금은 두지만 토요일 협의체가 다시 봐야 한다. "
            "**급한 회의**: 토요일까지 기다리면 손해가 분명한 새 사실(회사 전망 하향, 규제 확정, 사고)이 나왔다 — 서버가 그날 협의체를 연다. 이 자리에서 구성과 비중은 바꾸지 않는다.\n"
            f"  - {ORDER}\n  - {PC.STANCE_ASK} 자리는 stance_used다. 화면에 그대로 나온다.\n"
            "  - 지난번 판단(last_time)을 베끼지 않는다. 새 종가와 새 소식을 보고 다시 쓰되, 새로 나온 것이 없으면 없다고 쓴다. 큰 소식은 원문을 웹에서 한 번 확인한다. **[미확인]·[소문]·[미확인 섞임]이 붙은 소식은 공개 매체의 원문을 웹에서 찾아 확인했을 때만 쓰고, src에 그 매체와 날짜를 적는다. 못 찾으면 쓰지 않는다.** X나 텔레그램 글의 요지, 방 이름, '전언'은 화면 글과 src에 옮기지 않는다. 예전에 나온 추산을 새 소식처럼 쓰지 않는다. 숫자는 pack이나 원문에 있는 것만.\n"
            "  - 아스트라나 네온의 의견이 결정과 다르면 split을 채운다. 비면 빈 목록. first와 최종 답이 다르면 무엇을 듣고 바꿨는지 turned에 포트마다 한 문장으로 적는다. seats는 실제로 답 파일을 읽었을 때만 '참석'.\n"
            "  - 글은 브리프 화면에 그대로 나온다: 경제지 말투, 처음 보는 사람이 알아듣는 말, 회사 이름 옆에 티커, 칸·방아쇠 번호(P9 등) 금지, 계좌나 석스님 보유 이야기 금지.\n"
            f"  - 올리기 전에 `python3 core/wealth/ports_daily.py check --ledger <장부> --hub . --sess {sess}` 통과. 올리면 서버가 화면에 싣는다.\n"
            "- 지킬 것: 이 일감과 결과 편지에 티커·비중을 쓰지 않는다. 공개 파일은 건드리지 않는다.\n")


UNPROVEN = ('전언', '텔레그램', 't.me', '//x.com', ' x.com', '"x.com', '[미확인', '[소문')   # 화면 글과 근거에 나오면 안 되는 말
SEAT_OK, BY_OK = ('참석', '미도착', '불참'), re.compile(r'(claude[- ])?(fable|opus)[-. 0-9×]*')
SPLIT_OUT = ('who', 'on', 'ours', 'say', 'why', 'not_taken')
SEAT_FILES = (('gpt', 'gpt', '아스트라'), ('gemini', 'gem', '네온'))


def seat_errors(v, sess, L, rows):
    """판단에 적은 참석·반대 의견이 실제 답 파일과 맞나."""
    bad, seats, done = [], v.get('seats') if isinstance(v.get('seats'), dict) else {}, PC.when(v.get('at'))
    heard = PC.when(v.get('heard_at')) or done and done - dt.timedelta(minutes=10)   # 의견 받기를 끝낸 때 — 그 뒤 글을 쓰는 동안 온 답은 못 읽은 것이 맞음
    for who, tail, name in SEAT_FILES:
        j = B.load(os.path.join(L, 'wealth', 'council-out', f'daily-{sess}-{tail}.{who}.json'))
        came = PC.when(j.get('finished') or j.get('at')) if isinstance(j, dict) else None
        mine = isinstance(j, dict) and j.get('id') == f'daily-{sess}-{tail}'
        for box in ('result', 'data'):
            if isinstance(j, dict) and box in j and not j.get('ports'):
                j = PC._parse(j[box]) or j
        ps = j.get('ports') if mine and isinstance(j, dict) and isinstance(j.get('ports'), list) else []
        said = {o['port']: o['stance'] for o in ps if isinstance(o, dict) and o.get('port') in PC.PORTS and o.get('stance') in STANCE}
        if len(ps) != len(PC.PORTS):   # 한 포트를 두 번 적었거나 빠뜨린 답
            said = {}
        if seats.get(who) == '참석' and len(said) != len(PC.PORTS):
            bad.append(f'{name}: 넷에 답한 파일이 없는데 참석으로 적음')
        if len(said) != len(PC.PORTS):
            continue
        if seats.get(who) != '참석':
            if not (came and heard and came > heard):
                bad.append(f'{name}: 답이 와 있는데 읽지 않음')
            continue
        for x in rows:
            sp = x.get('split') if isinstance(x.get('split'), list) else []
            if x.get('port') in said and said[x['port']] != x.get('stance') and not any(isinstance(r, dict) and name in str(r.get('who')) for r in sp):
                bad.append(f"{x['port']}: {name}의 의견이 다른데 split에 없음")
    return bad


def verdict_errors(v, sess, L=None):
    if not isinstance(v, dict):
        return ['판단 파일을 읽지 못함']
    bad, rows = [], [x for x in v.get('ports') or [] if isinstance(x, dict)] if isinstance(v.get('ports'), list) else []
    if v.get('sess') != sess:
        bad.append('sess가 기준 종가 날짜와 다름')
    if not BY_OK.fullmatch(str(v.get('by') or '').strip().lower()):   # by와 seats도 공개 파일로 나간다
        bad.append('by(누가 판단했나)가 fable이나 opus로 시작하는 모델 이름이 아님')
    st = v.get('seats') or {}
    if not isinstance(st, dict) or any(k not in ('gpt', 'gemini') or x not in SEAT_OK for k, x in st.items()):
        bad.append('seats에는 gpt·gemini의 참석·미도착만 적음')
    if sess >= FIRST_FROM:
        f1 = v.get('first')
        if not isinstance(f1, dict) or any(f1.get(k) not in STANCE for k in PC.PORTS):
            bad.append('first(다른 의견을 보기 전에 고른 답)가 포트마다 없음')
        else:
            tn = v.get('turned') if isinstance(v.get('turned'), dict) else {}
            bad += [f"{x['port']}: 처음 답과 달라졌는데 turned에 이유가 없음" for x in rows
                    if x.get('port') in PC.PORTS and f1[x['port']] != x.get('stance') and len(str(tn.get(x['port']) or '').strip()) < 8]
        if not PC.when(v.get('at')):
            bad.append('at(판단한 시각)이 비었음')
        if L:
            bad += seat_errors(v, sess, L, rows)
    su = v.get('stance_used')
    if not isinstance(su, str) or not 15 <= len(su.strip()) <= 260:
        bad.append('stance_used(대세 협의체의 답을 반영했나와 이유)가 15~260자가 아님')
    elif PT.private(su):
        bad.append('stance_used: 계좌·보유 이야기가 섞임')
    for k in PC.PORTS:
        if sum(1 for x in rows if x.get('port') == k) != 1:
            bad.append(f'{k}: 판단이 한 번이 아님')
    for x in rows:
        k = x.get('port')
        if k not in PC.PORTS:
            bad.append('모르는 포트 이름')
            continue
        if x.get('stance') not in STANCE:
            bad.append(f'{k}: 결정이 {"·".join(STANCE)} 가운데 하나가 아님')
        for f, lo, hi in (('new', 8, 220), ('why', 40, 420), ('watch', 12, 220)):
            s = x.get(f)
            if not isinstance(s, str) or not lo <= len(s.strip()) <= hi:
                bad.append(f'{k}: {f} 길이가 {lo}~{hi}자가 아님')
        if not isinstance(x.get('src'), list) or not x['src'] or not all(isinstance(s, str) and s.strip() for s in x['src']):
            bad.append(f'{k}: src(근거 자료)가 비었음')
        sp = x.get('split') or []
        if not isinstance(sp, list) or not all(isinstance(r, dict) and all(str(r.get(f) or '').strip() for f in ('who', 'say', 'why', 'not_taken')) for r in sp):
            bad.append(f'{k}: split 칸이 덜 채워짐')
        txt = json.dumps(x, ensure_ascii=False)
        if PT.private(txt):
            bad.append(f'{k}: 계좌·보유 이야기가 섞임')
        if any(w in txt for w in UNPROVEN):
            bad.append(f'{k}: 확인하지 않은 말(전언·텔레그램·X 글)이 섞임 — 공개 원문으로 바꾸거나 뺌')
    return bad


def recent_adhoc(L, port, t):
    """그 포트로 요즘 연 임시 협의체와 연 이유 — 날마다 같은 이유로 회의를 다시 열지 않게. 다른 사건이면 판단 쪽이 fresh에 적어 다시 연다."""
    out = []
    for f in glob.glob(os.path.join(L, 'wealth', 'ports', 'council', '*-adhoc-*', 'ask.json')):
        a = B.load(f, {}) or {}
        try:
            at = dt.datetime.fromisoformat(a['at'])
        except (KeyError, ValueError, TypeError):
            continue
        if port in str(a.get('adhoc') or '') and t - at < dt.timedelta(days=ADHOC_GAP_D):
            out.append({'at': a['at'], 'why': str(a.get('adhoc'))[:300]})
    return out


def hand_on(L, hub, sess, rows, t):
    """'토요 안건'은 안건 줄로, '급한 회의'는 임시 협의체로 — 같은 종가로는 한 번만(장부 done.json)."""
    p = os.path.join(ddir(L, sess), 'done.json')
    if (B.load(p, {}) or {}).get('sent'):
        return False
    now_ = [x for x in rows if x['stance'] == '급한 회의']
    hits = [{'port': x['port'], 'trig': [{'code': 'D1', 'why': f"아침 판단({sess} 종가): {x['new']} {x['why']}"}]} for x in rows if x['stance'] != '유지']
    if hits:
        PC.queue(L, hits, t)
    fresh = [x for x in now_ if not recent_adhoc(L, x['port'], t) or len(str(x.get('fresh') or '').strip()) >= 8]
    if fresh:
        PC.ask(L, hub, t=t, adhoc='; '.join(f"{x['port']} 아침 판단 — {x['new']}" for x in fresh))
    B.write(p, {'sent': B.stamp(t), 'queued': len(hits), 'adhoc': len(fresh)}, mode=0o644)
    return True


def seat_ask(hub, sess, pack, t):
    """그록이 토요일 04시 본판에서 읽는 공개 물음 — 목적과 종목만(비중·보유 없음). 우리 판단은 싣지 않는다(끌려가지 않게)."""
    ports = [{'port': p['port'], 'purpose': p['ruler'], 'tickers': [f['t'] for f in p['fund']]} for p in pack.get('ports') or []]
    if len(ports) == len(PC.PORTS):
        p = os.path.join(hub, 'core', 'wealth', 'ports', 'seat_ask.json')
        was = B.load(p, {}) or {}
        same = {x['port']: x['tickers'] for x in was.get('ports') or []} == {x['port']: x['tickers'] for x in ports}
        B.write(p, {
            'v': 1, 'about': '추천 포트 협의체에 참고 의견을 내는 AI가 읽는 물음(답하는 법은 core/grok/ORDERS.md). 공개 모델 포트이고 누구의 보유도 아님',
            'since': was.get('since') if same else B.stamp(t),   # 이 구성이 된 때 — 이보다 앞서 쓴 답은 회의가 세지 않는다
            'sess': sess, 'ports': ports}, mode=0o644)


def publish(L, hub, sess, v, t):
    d = ddir(L, sess)
    pack = B.load(os.path.join(d, 'pack.json'), {}) or {}
    pk = {p['port']: p for p in pack.get('ports') or []}
    nxt, closed = ahead(sess)
    rows = [{**{f: x.get(f) for f in ('port', 'stance', 'new', 'why', 'watch', 'src')}, **({'fresh': x['fresh']} if x.get('fresh') else {}), 'split': [{f: r[f] for f in SPLIT_OUT if r.get(f)} for r in x.get('split') or []],
             'flips': (pk.get(x['port']) or {}).get('flips') or []} for x in sorted(v['ports'], key=lambda x: PC.PORTS.index(x['port']))]
    at = v.get('at')
    try:   # 판단 쪽이 적은 시각은 자료를 만든 뒤, 지금보다 앞일 때만 믿는다
        x = dt.datetime.fromisoformat(str(at))
        ok = x.tzinfo and dt.datetime.fromisoformat(pack['made']) <= x <= t
    except (ValueError, KeyError, TypeError):
        ok = False
    doc = {'v': 1, 'about': '추천 포트 넷을 미국 거래일마다 다시 본 결과(core/wealth/ports_daily.py). 구성 변경은 협의체만 — council.json·track.json',
           'sess': sess, 'at': at if ok else B.stamp(t), 'by': v.get('by'), 'seats': v.get('seats') or {}, 'spy': pack.get('spy'), 'qqq': pack.get('qqq'),
           'last_change': last_change(hub),
           'stance': {**{k: ((pack.get('market') or {}).get('stance') or {}).get(k) for k in ('direction', 'at', 'expired')}, 'used': v.get('stance_used')}, 'ports': rows, 'next': nxt, 'closed': closed}
    hand_on(L, hub, sess, rows, t)
    B.write(pub_path(hub), doc, mode=0o644)
    seat_ask(hub, sess, pack, t)
    PC.map_note(hub, f'아침-{sess}', f"추천 포트 아침 판단({int(sess[5:7])}월 {int(sess[8:])}일 종가): {PC.said_line(rows, {'유지': '그대로', '토요 안건': '토요일 회의에서 다시 봄', '급한 회의': '오늘 임시 회의를 엶'})}.",
                '새 종가와 새 소식으로 넷을 다시 봄. 구성은 회의에서만 바뀜', '추천 포트 아침 판단', B.stamp(PC.when(doc['at']) or t), t)
    print(f'{sess}: 화면에 실음 · 유지 {sum(x["stance"] == "유지" for x in rows)} · 토요 안건 {sum(x["stance"] == "토요 안건" for x in rows)} · 급한 회의 {sum(x["stance"] == "급한 회의" for x in rows)}')


def alarm(hub, sess, what, t):
    return B.task_file(hub, 'hq', f'추천포트-아침판단-{what}-{sess}', f'# 추천 포트 아침 판단이 늦음 — {what} ({sess} 종가)\n- 보낸 곳: 서버 core/wealth/ports_daily.py\n- 받는 곳: hq\n'
                       f'- 급함: 즉시\n- 종류: 경보\n- 지금 화면: 마감(08:30)이 지나면 "아직 못 봄"으로 스스로 바뀜\n- 할 일: 장부 wealth/ports/daily/{sess}/ 와 core/ops/runner_log.jsonl의 wealth-ports-daily를 보고 막힌 곳을 푼다\n', t)


def tick(L, hub, t=None, est=True):
    t = t or B.now()
    sess = last_session(t)
    pub = B.load(pub_path(hub), {}) or {}
    if pub.get('sess', '') >= sess:
        sent = pub['sess'] == sess and hand_on(L, hub, sess, pub.get('ports') or [], t)   # 화면에는 올랐는데 안건을 못 넘긴 날(장부 저장 실패·손으로 올린 판)을 메운다
        print(f'{sess}: 이미 봄' + (' · 안건 넘김' if sent else ''))
        return 'done'
    d = ddir(L, sess)
    os.makedirs(d, exist_ok=True)
    vp, ap = os.path.join(d, 'verdict.json'), os.path.join(d, 'ask.json')
    if os.path.exists(vp):
        v = B.load(vp)
        bad = verdict_errors(v, sess, L)
        if not bad:
            publish(L, hub, sess, v, t)
            return 'publish'
        print(f'{sess}: 판단 파일이 어긋남 — ' + ' · '.join(bad))
        B.task_file(hub, 'b', f'추천 포트 아침 판단 고치기 {sess}', task_body(sess, f'추천 포트 아침 판단 고치기 {sess}').replace(
            '이미 있으면 아무것도 하지 않고 끝낸다.', '이미 있는 파일이 검사에 걸렸다: ' + ' / '.join(bad) + '. 그 파일을 고친다.'), t)
        return 'bad'
    if not os.path.exists(ap):
        ports, _, _ = PC.ports_of(L, hub)
        if len(ports) != len(PC.PORTS):
            print('추천 포트 넷을 읽지 못함')
            return 'none'
        tick_ = sorted({h['ticker'] for p in ports for h in p['holdings']})
        lack = missing_px(hub, ['SPY', 'QQQ'] + tick_, sess)
        if lack:
            tail_px(hub, lack, sess)
            lack = missing_px(hub, ['SPY', 'QQQ'] + tick_, sess)
        if lack:
            print(f'{sess}: 새 종가를 기다림 — {len(lack)}종목')
            if t >= dt.datetime.combine(t.date(), dt.time(*PX_ALARM), tzinfo=B.KST):
                alarm(hub, sess, '종가없음', t)
            return 'wait'
        old = B.load(os.path.join(hub, 'core', 'wealth', 'ports', 'picks.json'), {}) or {}
        if est:
            print('이익 추정 새로 받음', fetch_est(hub, [x for x in tick_ if x not in PC.ETF_LIKE], t.date().isoformat()))
        subprocess.run([sys.executable, os.path.join(HERE, 'ports_track.py'), 'run', '--ledger', L, '--hub', hub, '--dry'], check=True)
        pack = make_pack(L, hub, sess, t, old)
        B.write(os.path.join(d, 'pack.json'), pack, mode=0o644)
        for tail, to, seat in (('gpt', 'gpt', '아스트라(로직 반론)'), ('gem', 'gemini', '네온(매크로와 과거 사례)')):
            B.write(os.path.join(L, 'wealth', 'council-req', f'daily-{sess}-{tail}.json'),
                    {'id': f'daily-{sess}-{tail}', 'to': to, 'kind': 'council', 'want': 'json', 'prompt': seat_prompt(pack, seat)}, mode=0o644)
        title = f'추천 포트 아침 판단 {sess}'
        B.task_file(hub, 'b', title, task_body(sess, title), t)
        B.write(ap, {'sess': sess, 'at': B.stamp(t)}, mode=0o644)
        print(f'{sess}: 자료를 만들고 판단을 맡김')
        return 'ask'
    late = (t - dt.datetime.fromisoformat(B.load(ap)['at'])).total_seconds() / 60
    if late >= AGAIN_MIN:
        title = f'추천 포트 아침 판단 다시 {sess}'
        if B.task_file(hub, 'b', title, task_body(sess, title, api=True), t):
            print(f'{sess}: 판단이 안 와 API 실행기에 다시 맡김')
            return 'again'
    if late >= ALARM_MIN and alarm(hub, sess, '판단없음', t):
        return 'alarm'
    print(f'{sess}: 판단을 기다림({late:.0f}분)')
    return 'waiting'


def arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else default


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    L, hub = arg('--ledger', '.'), arg('--hub', B.HUB)
    t = dt.datetime.fromisoformat(arg('--now')) if arg('--now') else B.now()
    if cmd == 'tick':
        tick(L, hub, t)
        return 0
    if cmd == 'check':
        sess = arg('--sess') or last_session(t)
        bad = verdict_errors(B.load(os.path.join(ddir(L, sess), 'verdict.json')), sess, L)
        print('\n'.join(bad) or '통과')
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main())
