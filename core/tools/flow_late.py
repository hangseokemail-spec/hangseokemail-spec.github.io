#!/usr/bin/env python3
"""flow-late — 풍향계 Flow 지표가 저녁 동기화 뒤에도 늦으면 전략실에 편지 한 장(O-hq-Flow신선도 2, 2026-12-08).

서버 작업 flow-late 가 매일 19:20·23:20 KST(seoks-flow-sync 18:40·22:40 뒤) 부른다. 토큰 0 — 파일만 읽음.
  python3 core/tools/flow_late.py --state "$RUNNER_ROOT/state"
읽는 곳: 서버 seoks 사본($RUNNER_ROOT/repos/all/seoks@main/data/runs/flow_fresh.json) → 없으면 공개 주소.
late 가 비었거나, 표가 오늘(KST) 18시 전 판이면 아무것도 안 함. 하루 한 장(<state>/flow_late_seen.json).
편지: core/signal/hq/inbox/<YYYYMMDD-HHMM>-Flow-늦음.md — 지표마다 '원천 문제'(풀·원천 모두 멈춤) / '연결 문제'(풀이 더 새것) 구분과 대안.
  --dry 는 편지를 쓰지 않고 내용만 찍는다.
"""
import argparse, datetime as dt, json, os, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
RAW = 'https://raw.githubusercontent.com/hangseokemail-spec/seoks/main/data/runs/flow_fresh.json'
FIX = {  # 지표 → 손볼 곳(대안)
    'pc': 'CBOE 일별 통계 공개가 늦음 — 풀 us_cboe 수집(06:36·07:50) 시각 뒤로 한 번 더, 또는 다음 날 아침 판에서 자동 메움',
    'fg': 'fg_auto·제미나이 시트(gemini-sheet-sync 18:20·22:20 → us_sentiment) 둘 다 비었는지 확인 — 시트 기록 시각 또는 손 입력',
    'vixts': '공동 시세 풀 ^VIX·^VIX3M 종가 — prices 풀(06:12) 갱신 확인',
    'aaii': '제미나이 시트(gemini-sheet-sync → core/series/us_sentiment.json) 기록 확인, 없으면 손 입력',
    'margin': 'FINRA 월간 — 풀 us_margin(macro-more) 확인',
}


def load(path):
    try:
        if os.path.exists(path):
            return json.load(open(path, encoding='utf-8')), '서버 seoks 사본'
        with urllib.request.urlopen(urllib.request.Request(RAW, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30) as r:
            return json.loads(r.read()), '공개 주소'
    except Exception as e:  # noqa: BLE001
        print('flow_fresh.json 읽기 실패:', e)
        return None, None


def main():
    root = os.environ.get('RUNNER_ROOT', '/srv/seoks')
    ap = argparse.ArgumentParser()
    ap.add_argument('--state', default=root + '/state')
    ap.add_argument('--src', default=os.path.join(root, 'repos', 'all', 'seoks@main', 'data', 'runs', 'flow_fresh.json'))
    ap.add_argument('--dry', action='store_true')
    A = ap.parse_args()
    now = dt.datetime.now(KST)
    d, where = load(A.src)
    if not d:
        return 0
    late = d.get('late') or []
    at = str(d.get('at', ''))[:16]
    if not late:
        print('늦은 지표 없음 —', at)
        return 0
    if not (at[:10] == now.strftime('%Y-%m-%d') and at[11:16] >= '18:00') and not A.dry:
        print('저녁 동기화 판이 아님(', at, ') — 다음 회차에 봄')
        return 0
    sp = os.path.join(A.state, 'flow_late_seen.json')
    try:
        seen = json.load(open(sp))
    except Exception:  # noqa: BLE001
        seen = {}
    today = now.strftime('%Y-%m-%d')
    if seen.get('date') == today and not A.dry:
        print('오늘 편지 이미 보냄')
        return 0
    rows = d.get('rows') or {}
    pool = [k for k in late if str((rows.get(k) or {}).get('why', '')).startswith('연결')]
    src = [k for k in late if k not in pool]
    lines = []
    for k in late:
        r = rows.get(k) or {}
        lines.append(f"- {k}: 관측 {r.get('obs')} · {r.get('gap_days')}일 늦음(허용 {r.get('allow')}) · 읽은 곳 {r.get('src')} · 풀 마지막 {r.get('pool_last')} → **{r.get('why')}**")
    alt = []
    if pool:
        alt.append(f"- 연결 문제({', '.join(pool)}): 풀에는 새 값이 있는데 풍향계가 못 씀 — seoks `scripts/flowpool.py`·`data/pool_map.json` 연결과 `data/runs/pool_last.json` 오류(_err) 확인, 급하면 `seoks-flow-sync` 다시 돌림.")
    for k in src:
        alt.append(f"- 원천 문제({k}): {FIX.get(k, '원천 공개 지연 — 다음 회차(22:40·06:15 sync)에서 자동으로 따라잡는지 보고, 이틀 넘으면 원천 바꾸기 검토')}")
    body = (f"# Flow 지표 늦음 — {', '.join(late)} ({today} {at[11:16]} 판)\n"
            f"- 보낸 곳: flow-late(서버 자동, 토큰 0)\n- 받는 곳: hq\n- 급함: 다음 정기\n- 종류: 알림\n"
            f"- 근거: seoks `data/runs/flow_fresh.json`({where}) · 마지막 미국 거래일 {d.get('last_us_day')}\n\n"
            f"## 늦은 지표(저녁 seoks-flow-sync 뒤에도)\n" + '\n'.join(lines) +
            "\n\n## 대안\n" + '\n'.join(alt) +
            "\n\n(하루 한 장 — 같은 날 다시 늦어도 더 안 보냄. 만든 곳 `core/tools/flow_late.py`, 작업 `flow-late`.)\n")
    if A.dry:
        print(body)
        return 0
    p = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', f"{now:%Y%m%d-%H%M}-Flow-늦음.md")
    open(p, 'w', encoding='utf-8').write(body)
    os.makedirs(A.state, exist_ok=True)
    json.dump({'date': today, 'late': late}, open(sp, 'w'))
    print('편지:', p)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
