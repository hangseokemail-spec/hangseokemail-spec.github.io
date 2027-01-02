#!/usr/bin/env python3
"""금융 일 한꺼번에 멈추기·되살리기 (석스님 2026-12-28 "모든 금융과 관련된 앱 다 멈춰. 다시 시작하는거야").

끈 것마다 표시(fin_stop)를 달고 원래 상태를 core/ops/fin_stop/20261228.json에 적어, 그 표시가 있는 것만 되살린다.
켜기는 석스님이나 대협의회가 정한 뒤에만 한다. 앱 하나만 켤 때는 이름을 준다.

  python3 core/tools/fin_stop.py status                     # 지금 멈춘 것
  python3 core/tools/fin_stop.py off                        # KEEP에 없는 서버 작업·금융 넘김 몫·B 금융 일감을 멈춤
                                                            # (on --names로 되살린 것은 그대로 둠. off --all이면 그것까지)
  python3 core/tools/fin_stop.py on --names radar-sync,…    # 그 서버 작업·넘김 몫만 되살림(--all이면 전부)
B 일감은 core/b/inbox/hold/에서 core/b/inbox/로 옮기면 다시 돈다(목록 b_inbox). 날짜가 지난 것은 옮기지 않는다.
"""
import argparse
import datetime as dt
import glob
import json
import os

import dup_check

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
JOBS = os.path.join(HUB, 'core', 'runner', 'jobs.json')
HAND = os.path.join(HUB, 'core', 'a', 'HANDOFF.json')
BOX = os.path.join(HUB, 'core', 'b', 'inbox')
LOG = os.path.join(HUB, 'core', 'ops', 'fin_stop', '20261228.json')
WHY = '석스님 12/28 20:04 "모든 금융과 관련된 앱 다 멈춰", 20:05 "금융과 관련된 모든 일을 멈추고 전면 재검토해서 다시 가자"'
WHY2 = '석스님 12/29 08:53 "음.. 석스 브리프 보니까 금융과 관련된 모든 것은 현시간부로 스톱". 08:56 브리프만 가벼운 새 방식으로 다시 내자고 하셔서 공개에 쓰는 brief-precheck, brief-lock, brief-release만 남김'

# 금융이 아니거나, 금융과 다른 일을 함께 맡아 남기는 서버 작업
KEEP = set('''
dangol-put org-put media-tmdb media-kobis
deploy-site deploy-kick deploy-watch hq-approver publish-down card-sync card-check cover-watch
signal-watch a-late a-copy-check mailbox-bridge drive-inbox agent-post-sync hq-letter-api api-exec core-orders core-decisions now
agent-tasks gemchat-push gemchat-pull gemchat-debug gem-model-trial gemini-report routing-review role-trial agents-sync
model-watch peer-model-watch ask-usage agy-install agy-usage agy-models agy-webperm grok-install grok-login probe-gemini-cli
codex-pick-test codex-update-63 codex-login-b nd-codex-test nd-codex-login peer-ideas peer-ideas-collect
backup-repos backup-drive hub-archive results-media disk-survey-1203 server-tidy-1223 disk-watch
key-health gh-secret-put notify-relay runner-log log-tail runner-journal watchdog seat-lag doc-watch catalog polish-daily
union-relay union-plain-try union-room-out union-listen
workroom-order workroom-ask-in workroom-assign workroom-stall workroom-state
album-ps-1220 album-ops-diag album-ps-1223
asset-shelf
prices-daily
fh-earnings yf-est radar-consensus filings-pull radar-call-chase radar-numbers radar-rebuild radar-api-card
top100-daily top100-daily-late top100-px top100-fund
earn-days radar-gap
tech-build tech-watch
nd-telegram feed-blogs report-pick feed-industry index-watch customs10 fh-weekly
firm-promises firm-strength firm-think firm-front firm-about fin-read firm-story firm-fill radar-new-calls radar-onepage radar-ko top100-call-key
wealth-book wealth-port-sync wealth-daily wealth-etf-look wealth-perf wealth-duel wealth-trades
fusion-score frame-score report-card inst-research
finance-map
finance-map-put
fresh-map
finance-map-daily
'''.split())
with open(os.path.join(HUB, 'core', 'ops', 'fin_stop', 'feeds.json'), encoding='utf-8') as _f:
    KEEP |= set(json.load(_f)['jobs'])   # 자료 받기는 앱을 멈춰도 끄지 않는다(12/30 "정보 막으면 다 받아 이제"). off --all도 같다
# 넘김표에서 남기는 몫(금융 밖, 또는 여러 일을 함께 하는 것)
KEEP_HAND = {'order-exec', 'command-pickup', 'sunday-growth', 'gmail-daily', 'token-usage', 'newmodel', 'nova-plan', 'nova-make', 'nova-finish',
             'duet-share'}
KEEP_BOX = ('gmail-daily', 'order-exec', 'command-pickup', 'sunday-growth', 'token-usage', 'nova-')


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return d


def dump(p, d):
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')


def off(everything=False):
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes')
    log = load(LOG) or {'about': '금융 일 멈춤 기록. 되살리기 core/tools/fin_stop.py on', 'why': WHY, 'at': now, 'server': [], 'handoff': [], 'b_inbox': []}
    reopened = set() if everything else set(log.get('reopened', []))   # 이름을 대고 되살린 것은 다시 끄지 않는다
    if everything:
        log.pop('reopened', None)
        log.setdefault('again', []).append({'at': now, 'why': WHY2})
    d = load(JOBS)
    for j in d['jobs']:
        if j['name'] in KEEP or j['name'] in reopened or not j.get('enabled', True):
            continue
        log['server'].append({'name': j['name'], 'at': now, 'was': {k: j[k] for k in ('enabled', 'cron', 'after') if k in j}})
        j['enabled'], j['fin_stop'] = False, now
    dump(JOBS, d)
    h = load(HAND)
    stop = [x for x in h['jobs'] if x['id'] not in KEEP_HAND | reopened]
    h['jobs'] = [x for x in h['jobs'] if x['id'] in KEEP_HAND | reopened]
    h.setdefault('fin_stopped', []).extend(stop)
    log['handoff'] += [{'id': x['id'], 'name': x['name'], 'at': now, 'was': {k: x.get(k) for k in ('at', 'days', 'share_from')}} for x in stop]
    dump(HAND, h)
    for p in sorted(glob.glob(os.path.join(BOX, '*.md'))):
        n = os.path.basename(p)
        if n == 'README.md' or any(k in n for k in KEEP_BOX):
            continue
        os.rename(p, os.path.join(BOX, 'hold', n))
        log['b_inbox'].append({'name': n, 'at': now})
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    dump(LOG, log)
    status()


def on(names):
    d, h = load(JOBS), load(HAND)
    log = load(LOG) or {}
    was = {x['name']: x['was'] for x in log.get('server', [])}
    hit = []
    for j in d['jobs']:
        if j.get('fin_stop') and (names is None or j['name'] in names):
            j.pop('fin_stop')
            j.pop('enabled', None)
            if 'enabled' in was.get(j['name'], {}):
                j['enabled'] = was[j['name']]['enabled']
            hit.append(j['name'])
    back = [x for x in h.get('fin_stopped', []) if names is None or x['id'] in names]
    h['jobs'] += back
    h['fin_stopped'] = [x for x in h.get('fin_stopped', []) if x not in back]
    dump(JOBS, d)
    dump(HAND, h)
    if names is not None:
        log['reopened'] = sorted(set(log.get('reopened', [])) | set(hit) | {x['id'] for x in back})
        dump(LOG, log)
    print('되살림:', ', '.join(hit + [x['id'] for x in back]) or '없음')
    if dup_check.main([]):
        print('위 자료는 두 번 받게 된다. main에 올리기 전에 하나만 켜거나 이유를 core/data/owners.json에 적는다.')


def status():
    print('멈춘 서버 작업', sum(1 for j in load(JOBS)['jobs'] if j.get('fin_stop')),
          '· 멈춘 넘김 몫', len(load(HAND).get('fin_stopped', [])), '· 보류한 B 일감', len((load(LOG) or {}).get('b_inbox', [])))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['status', 'off', 'on'])
    ap.add_argument('--names', default='')
    ap.add_argument('--all', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'off':
        off(a.all)
    elif a.cmd == 'on':
        if not a.all and not a.names:
            ap.error('--names 또는 --all')
        on(None if a.all else set(a.names.split(',')))
    else:
        status()
