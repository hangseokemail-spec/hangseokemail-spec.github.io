#!/usr/bin/env python3
"""새 Claude 모델 알아채기 (주문 O-hq-모델정책, 2026-12-01 선생님 "새로운 모델이 나오고 성능이 좋아지면 … 자동으로").

서버 작업 model-watch 가 매일 09:13 부른다(토큰 0 — 모델 목록 조회만).
  python3 core/tools/model_watch.py --state "$RUNNER_ROOT/state"
ANTHROPIC_API_KEY 로 GET /v1/models → core/models/roles.json 의 known_models 에 없는 id 가 있으면
core/signal/hq/inbox/<시각>-새모델-<id>.md (급함: 즉시, 할 일: core/models/README.md 3절)와 역할 시험 대기열 core/models/trials/queue/claude_<id>.json. 같은 모델은 한 번만(<state>/model_seen.json).
"""
import argparse, datetime as dt, json, os, re, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


def enqueue(model, by):
    """역할 시험 대기열(core/models/trials/queue/) 한 장 — 서버 role-trial이 감시로 줍는다(같은 모델은 한 번)."""
    q = os.path.join(HUB, 'core', 'models', 'trials', 'queue')
    os.makedirs(q, exist_ok=True)
    p = os.path.join(q, re.sub(r'[^0-9A-Za-z._-]+', '_', model) + '.json')
    if not os.path.exists(p):
        json.dump({'model': model, 'found': dt.datetime.now(KST).isoformat(timespec='minutes'), 'by': by}, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--state', default=os.environ.get('RUNNER_ROOT', '/srv/seoks') + '/state')
    A = ap.parse_args()
    key = os.environ.get('ANTHROPIC_API_KEY', '').strip()
    keys = [k for k in (key, os.environ.get('ANTHROPIC_API_KEY_B', '').strip()) if k]
    if not keys:
        raise SystemExit('ANTHROPIC_API_KEY·_B 둘 다 없음 — 새 모델 감시가 안 돌았음')
    data, last = None, None
    for k in keys:   # A 키가 거절(401)되면 B 키로
        try:
            req = urllib.request.Request('https://api.anthropic.com/v1/models?limit=100',
                                         headers={'x-api-key': k, 'anthropic-version': '2023-06-01'})
            data = json.load(urllib.request.urlopen(req, timeout=30)).get('data', [])
            break
        except Exception as e:
            last = e
    if data is None:
        raise last
    ids = [m.get('id', '') for m in data if m.get('id')]
    roles = json.load(open(os.path.join(HUB, 'core', 'models', 'roles.json'), encoding='utf-8'))
    known = set(roles.get('known_models', []))
    sp = os.path.join(A.state, 'model_seen.json')
    try:
        seen = set(json.load(open(sp)))
    except Exception:
        seen = set()
    new = [i for i in ids if i not in known and i not in seen and re.match(r'^claude-[a-z0-9.\-]+$', i)]
    names = {m.get('id'): m.get('display_name', '') for m in data}
    for i in new:
        stamp = dt.datetime.now(KST).strftime('%Y%m%d-%H%M')
        p = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', f'{stamp}-새모델-{i}.md')
        open(p, 'w', encoding='utf-8').write(
            f'# 새 모델: {i} ({names.get(i, "")})\n\n- 보낸 곳: model-watch(서버)\n- 받는 곳: hq\n- 급함: 즉시\n'
            f'- 역할 시험: 서버 role-trial이 자동으로 6과목 시험 → 과목별 이긴 쪽을 core/agents/routing.json에 반영 → 결과 편지(core/models/README.md 1-1절, 12/9 석스님)\n'
            f'- 할 일: core/models/README.md 3절 — 0절(12/22 석스님 상시 규칙 — 말씀을 기다리지 않음): 공식 발표·가격 확인 → decisions 기록 → roles.json 등급과 옛 모델이 하던 일 전부 바로 교체 → 견주기는 바꾼 뒤 → 코드·스킬·로직 점검(NEW_MODEL_TEAM.md)(비용 1.5배 넘으면 선생님 한 줄 알림 뒤 24시간). top 등급이 바뀌면 4절 스킬 점검도.\n'
            f'- 지금 등급표: ' + ', '.join(f"{k}={v['model']}" for k, v in roles.get('tiers', {}).items()) + '\n')
        enqueue('claude:' + i, 'model-watch')
        seen.add(i)
    os.makedirs(A.state, exist_ok=True)
    json.dump(sorted(seen), open(sp, 'w'))
    print(f'모델 {len(ids)}개 · 새 모델 {len(new)}개' + (': ' + ', '.join(new) if new else ''))


if __name__ == '__main__':
    main()
