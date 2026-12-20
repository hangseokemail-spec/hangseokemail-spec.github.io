#!/usr/bin/env python3
"""작업실 보고 길 점검표(12/20 석스님 "내 계정으로 하는 모든 ai들의 보고 시스템 확인해 … 꾸준하게 확인할것").

길마다 보고하는 쪽별 마지막 도착 시각과 '정상/의심'을 한 표로 낸다. 서버에서 돌린다(자료 폴더를 읽음 — 쓰지 않음).
    python3 core/workroom/report_audit.py            # 표
    python3 core/workroom/report_audit.py --json     # 기계용

정상 기준(넘으면 '의심'):
  ① 서버 beat API — 마지막 줄 3시간 안(계정 A·B 세션·예약이 하루 내내 보냄)
  ② 허브 live/ — 마지막 줄 12시간 안(curl이 막힌 클라우드 세션 길)
  ③ 실행기 workroom/now — 10분 안 / workroom-state 작업 — 마지막 성공 10분 안
  ④ 일감 통로 req·out — out 6시간 안
  ⑤ 뮤즈 state·그록 판 — 24시간 안
  ⑥ 연합 장부 relay_status — 30분 안 · ⑦ 텔레그램 중계 last_batch_at 30분 안
  ⑧ 서버 작업(signal-watch·api-exec·union-relay·union-listen) — 연속 실패 3 미만
  ⑨ 장부 지휘 편지함(dot·뮤즈·피클·Vooy·B 듀엣 outbox) — 참고(정상 기준 없음)
보유 종목·가족·키는 읽지도 내지도 않는다(파일 이름·시각만).
"""
import argparse
import datetime as dt
import glob
import json
import os

KST = dt.timezone(dt.timedelta(hours=9))
HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
STATE = '/srv/seoks/state'
RD = os.path.join(STATE, 'radar-data')
LEDGER = os.environ.get('SEOKS_LEDGER_DIR', '/srv/seoks/repos/all/seoks-ledger@main')


def ts(x):
    try:
        t = dt.datetime.fromisoformat(str(x).replace('Z', '+00:00'))
        return t if t.tzinfo else t.replace(tzinfo=KST)
    except (TypeError, ValueError):
        return None


def mt(f):
    try:
        return dt.datetime.fromtimestamp(os.path.getmtime(f), KST)
    except OSError:
        return None


def jl(f, d=None):
    try:
        with open(f, encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    now = dt.datetime.now(KST)
    rows = []

    def add(path, who, t, lim_h, note=''):
        age = (now - t).total_seconds() / 3600 if t else None
        ok = '참고' if lim_h is None else ('정상' if age is not None and age <= lim_h else '의심')
        rows.append({'길': path, '보고하는 쪽': who, '마지막 도착': t.strftime('%m-%d %H:%M') if t else '없음', '판정': ok, '한 줄': note})

    # ① 서버 beat API — 파일(덮어씀) + 하루 기록 log-*.jsonl(12/20부터)
    last = {}
    for f in glob.glob(os.path.join(RD, 'workroom-beats', 'beat-*.json')):
        d = jl(f, {}) or {}
        t = ts(d.get('at'))
        if t and (d.get('who') not in last or t > last[d['who']]):
            last[d.get('who')] = t
    for f in sorted(glob.glob(os.path.join(RD, 'workroom-beats', 'log-*.jsonl')))[-2:]:
        for ln in open(f, encoding='utf-8'):
            try:
                d = json.loads(ln)
            except ValueError:
                continue
            t = ts(d.get('at'))
            if t and (d.get('who') not in last or t > last[d['who']]):
                last[d.get('who')] = t
    for who, t in sorted(last.items(), key=lambda x: str(x[0])):
        add('① 서버 beat API', who, t, 3 if who in ('ca', 'cb') else None)
    # ② 허브 live
    lv = {}
    for f in glob.glob(os.path.join(HUB, 'core', 'workroom', 'live', '*.json')):
        d = jl(f, {}) or {}
        t = ts(d.get('at'))
        who = d.get('who') or os.path.basename(f).split('-')[0].replace('.json', '')
        if t and (who not in lv or t > lv[who]):
            lv[who] = t
    for who, t in sorted(lv.items()):
        add('② 허브 live/', who, t, 12 if who == 'cb' else None)
    # ③ 실행기 now + workroom-state
    nows = [mt(f) for f in glob.glob(os.path.join(RD, 'workroom', 'now', '*.json'))]
    add('③ 실행기 workroom/now', '서버 실행기', max([x for x in nows if x], default=None), 10 / 60 * 6)
    jobs = {}
    for f in glob.glob(os.path.join(STATE, 'state-*.json')):
        jobs.update((jl(f, {}) or {}).get('jobs', {}))
    w = jobs.get('workroom-state', {})
    add('③ workroom-state 작업', '서버 실행기', ts(w.get('last_ok')), 10 / 60, '연속 실패 %s' % w.get('fail_streak', 0))
    # ④ 일감 통로
    outs = sorted(glob.glob(os.path.join(HUB, 'core', 'agents', 'tasks', 'out', '*')), key=os.path.getmtime)
    for tag, who in (('.gpt', 'GPT 아스트라'), ('.gemini', '제미나이')):
        fs = [f for f in outs if tag + '.' in os.path.basename(f)]
        add('④ 일감 통로 out', who, mt(fs[-1]) if fs else None, 6)
    # ⑤ 뮤즈·그록
    add('⑤ 뮤즈 state', '뮤즈', mt(os.path.join(HUB, 'core', 'agents', 'muse', 'state.json')), 24)
    add('⑤ 그록 판 board.md', '그록', mt(os.path.join(HUB, 'core', 'agents', 'grokchat', 'board.md')), 24)
    # ⑥⑦ 연합 장부 relay·텔레그램
    rs = jl(os.path.join(LEDGER, 'command', 'union', 'relay_status.json'), {}) or {}
    add('⑥ 연합 장부 relay', '서버 union-relay', ts(rs.get('at')), 0.5, '결과 %s' % rs.get('result'))
    add('⑦ 텔레그램 중계', '서버 union-relay', ts(rs.get('last_batch_at')), 0.5, '마지막 실제 전송 %s' % (rs.get('last_sent_at') or '-'))
    # ⑧ 서버 작업
    for k in ('signal-watch', 'api-exec', 'union-relay', 'union-listen', 'agent-tasks', 'agents-sync'):
        j = jobs.get(k, {})
        bad = (j.get('fail_streak') or 0) >= 3
        rows.append({'길': '⑧ 서버 작업', '보고하는 쪽': k, '마지막 도착': (ts(j.get('last_ok')) or now).strftime('%m-%d %H:%M') if j.get('last_ok') else '없음',
                     '판정': '의심' if bad else '정상', '한 줄': '연속 실패 %s · 마지막 상태 %s' % (j.get('fail_streak', 0), j.get('last_status'))})
    # ⑨ 장부 지휘 편지함
    for d in ('dot', 'muse', 'pickle', 'vooy', 'b-duet'):
        fs = glob.glob(os.path.join(LEDGER, 'command', d, 'outbox', '*.md'))
        add('⑨ 장부 지휘 결과(outbox)', d, max([mt(f) for f in fs if mt(f)], default=None), None, '작업실엔 order_api._ledger_mail_beats가 그 동료 줄로')
    if a.json:
        print(json.dumps({'at': now.isoformat(timespec='seconds'), 'rows': rows}, ensure_ascii=False, indent=1))
        return
    print('| 길 | 보고하는 쪽 | 마지막 도착(KST) | 판정 | 한 줄 |\n|---|---|---|---|---|')
    for r in rows:
        print('| %s | %s | %s | %s | %s |' % (r['길'], r['보고하는 쪽'], r['마지막 도착'], r['판정'], r['한 줄']))


if __name__ == '__main__':
    main()
