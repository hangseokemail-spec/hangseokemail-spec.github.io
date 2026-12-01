"""아침 준비 요약 한 통(O-hq-12월2일준비, 2026-12-01 지휘 본부) — 서버 once 작업이 07:20 KST에 돈다.

준비표(core/fresh/ready-<날짜>.json)·신선도(core/fresh/status.json)·교차 확인(core/xcheck/out|report/<날짜>)을 읽어
core/notify/out/<YYYYMMDD>-0720-아침준비.md 한 장을 쓴다 → 같은 작업이 send.py로 바로 보낸다(notify-relay 감시는 예비).
문제(틀린 숫자·late·missing·bad·warn)가 있으면 줄마다 원인·대안 한 줄, 없으면 '모두 정상' 한 줄. 표준 라이브러리만, 키 없음.

  python3 core/notify/morning_brief.py [--date YYYY-MM-DD] [--dry]
  python3 core/notify/morning_brief.py --fallback   send.py 뒤: 텔레그램이 안 갔으면(sent.json) 허브 hq 편지(급함: 즉시)로 앱 알림 길에 맡김
                                                    (12/1 17:20 시험: seoks-notify가 봇 쪽 .env를 못 읽어 rc=1 — 서버 권한 고치기 전 예비)
"""
import datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
A = sys.argv[1:]
D = A[A.index('--date') + 1] if '--date' in A else dt.datetime.now(KST).strftime('%Y-%m-%d')
DRY = '--dry' in A

# 상태별 기본 대안(준비표 항목에 retry 작업이 있으면 그 이름을 넣는다)
ALT = {
    'missing': '판에 「자료 늦음」을 밝히고 발행, 들어오면 준비표에만 기록(수정판은 지휘 본부 판단)',
    'late': '굳힘 뒤 들어온 값이면 수정판 여부를 지휘 본부가 정함 — 내일은 수집 시각을 앞당김',
    'bad': '전날 값(날짜 표기)으로 굳히고 원천을 바꿔 다시 받기',
}


def jl(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return None


def ready_part():
    r = jl(os.path.join(ROOT, 'core', 'fresh', f'ready-{D}.json'))
    if not r:
        return ['■ 준비표 없음 — 서버 fresh-ready(04:50·06:12·06:25·06:50)가 안 돈 듯',
                '  대안: core/runner/kick/fresh-ready.txt 를 바꿔 다시 돌리고, 각 판 머리의 날짜를 직접 확인'], 1
    bad = [it for it in r.get('items', []) if it.get('status') in ('late', 'missing', 'bad')]
    out = [f"■ 준비표 {r.get('summary', '')} (마지막 {(r.get('runs') or [{}])[-1].get('at', r.get('made', ''))})"]
    retried = set(r.get('retried') or [])
    for it in bad:
        st = it.get('status')
        why = it.get('detail') or '(설명 없음)'
        got = f"받음 {it.get('at') or '-'}, 기한 {it.get('need_by', '-')}"
        alt = ALT.get(st, '')
        if it.get('retry'):
            alt = (f"예비 회차 {it['retry']} 이미 다시 돌림 — " if it['retry'] in retried else f"{it['retry']} 다시 돌리기(kick) 또는 ") + alt
        out.append(f"- {it.get('app')}: {st} — {why} ({got})")
        out.append(f"  대안: {alt}")
    if r.get('handled'):
        out.append(f"  처리 중: {str(r['handled'])[:200]}")
    return out, len(bad)


def fresh_part():
    s = jl(os.path.join(ROOT, 'core', 'fresh', 'status.json'))
    if not s:
        return ['■ 신선도 읽기 실패(core/fresh/status.json 없음) — 대안: core/kick/core-fresh.txt 로 다시'], 1
    bad = [it for it in s.get('items', []) if it.get('state') not in ('ok', 'skip')]
    out = [f"■ 신선도 {s.get('summary', '')} ({s.get('checked_at', '')})"]
    for it in bad:
        msg = it.get('msg') or f"기대 {it.get('expected')} · 실제 {it.get('actual')}"
        alt = f"{it['retry']} 다시 돌리기" if it.get('retry') else '담당 앱에 편지(다음 정기)'
        out.append(f"- {it.get('app')}: {it.get('state')} — {msg}")
        out.append(f"  대안: {alt}")
    if not bad:
        out[0] += ' — 모두 ok'
    return out, len(bad)


def xcheck_part():
    o = jl(os.path.join(ROOT, 'core', 'xcheck', 'out', f'{D}.json'))
    rep = os.path.exists(os.path.join(ROOT, 'core', 'xcheck', 'report', f'{D}.md'))
    if not o:
        return ([f'■ 교차 확인: 보고서 core/xcheck/report/{D}.md 있음(서버 결과 없음)'] if rep else ['■ 교차 확인: 오늘 요청 없음']), 0
    sm = o.get('summary', {})
    out = [f"■ 교차 확인 맞음 {sm.get('맞음', 0)} · 갈림 {sm.get('갈림', 0)} · 틀림 의심 {sm.get('틀림 의심', 0)} · 확인 못 함 {sm.get('확인 못 함', 0)}"
           f" (GPT {o.get('gpt_state', '?')}{' — ' + str(o.get('gpt_error'))[:80] if o.get('gpt_error') else ''})"]
    bad = [x for x in o.get('rows', []) if x.get('verdict') in ('틀림 의심', '갈림')]
    for x in bad[:8]:
        out.append(f"- {x.get('app')} {x.get('label')}: 발행 {x.get('published')} / GPT {x.get('gpt')} / Gemini {x.get('gemini')} — {x.get('verdict')}")
        out.append('  대안: 원천 날짜(asof)부터 확인 → 틀리면 수정판(지휘 본부 판단)' + (f' · 보고서 report/{D}.md' if rep else ''))
    return out, len(bad)


def fallback():
    md = D.replace('-', '')
    name = f'{md}-0720-아침준비.md'
    sent = jl(os.path.join(HERE, 'sent.json')) or {}
    res = (sent.get(name) or {}).get('result', '없음')
    if str(res).startswith('ok'):
        print('텔레그램 감 — 예비 길 안 씀')
        return
    p = os.path.join(HERE, 'out', name)
    body = open(p, encoding='utf-8').read() if os.path.exists(p) else '(요약 파일 없음)'
    now = dt.datetime.now(KST)
    letter = os.path.join(ROOT, 'core', 'signal', 'hq', 'inbox', f"{now:%Y%m%d-%H%M}-아침준비-텔레그램실패.md")
    open(letter, 'w', encoding='utf-8').write(
        f"# {int(D[5:7])}/{int(D[8:10])} 아침 준비 요약 — 텔레그램이 안 가서 앱 알림으로\n\n- 보낸 곳: 서버 morning-brief\n- 받는 곳: hq\n- 급함: 즉시\n"
        f"- 할 일: 아래 요약의 둘째 줄(모두 정상 / 확인할 줄 N개)과 가장 급한 줄 하나를 PushNotification 한 줄(200자 안)로 선생님께 보내고 끝. 고치는 일은 하지 않는다(발행 창이면 08:45 뒤 깨어나도 그대로 보냄).\n"
        f"- 읽을 파일: core/notify/out/{name}, core/notify/sent.json\n- 마감: 없음\n- 회신 받을 곳: core/orders/replies/\n\n텔레그램 결과: {str(res)[:300]}\n\n---\n{body}\n")
    print('텔레그램 실패 — 편지', os.path.relpath(letter, ROOT))


def main():
    if '--fallback' in A:
        return fallback()
    parts, n = [], 0
    for f in (ready_part, fresh_part, xcheck_part):
        try:
            lines, k = f()
        except Exception as e:
            lines, k = [f'■ {f.__name__} 읽기 실패: {type(e).__name__}'], 1
        parts += lines
        n += k
    md = D.replace('-', '')
    head = f"{int(D[5:7])}/{int(D[8:10])} 아침 준비 요약(07:20)"
    body = [head, '모두 정상' if n == 0 else f'확인할 줄 {n}개', ''] + parts
    text = '\n'.join(body)[:3800]
    if DRY:
        print(text)
        return
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    p = os.path.join(HERE, 'out', f'{md}-0720-아침준비.md')
    open(p, 'w', encoding='utf-8').write(text + '\n')
    print(os.path.relpath(p, ROOT), '확인할 줄', n)


if __name__ == '__main__':
    main()
