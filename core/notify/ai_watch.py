#!/usr/bin/env python3
"""AI 키와 남은 연산이 막히면 고장으로 알린다 (2026-12-31 20:25 석스님 "Api 사용량 체크 잘하고.. 뭔가 api를 재신청해야 하거나 하면 바로 알려").

outage.py가 5분마다 부른다. AI를 부르지 않고 이미 잰 파일만 읽는다.
  키       core/ops/keyhealth.json(하루 두 번 직접 물음) + 서버 ai-gate/status.json(앱이 거절당한 것이 5분 안에 뜸)
  크레딧   status.json의 남은 돈이 받은 돈의 10% 아래
  구독     core/ops/ai_usage.json, ai_usage_pc.json의 주간 남은 양이 10% 아래(15%로 돌아오면 풀림), 로그인 풀림
모르는 값은 None이다. 고장으로도, 풀린 것으로도 보지 않는다."""
import datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
LOW, BACK, LOGIN = 10, 15, 8       # LOGIN 8번(40분): 30분마다 재므로 두 번 이어서 못 쟀을 때
KEYS = (('claude-a', '클로드 서버 키 A', ('ANTHROPIC_API_KEY',), '첫째 계정의 platform.claude.com > API Keys', 'ANTHROPIC_API_KEY'),
        ('claude-b', '클로드 서버 키 B', ('ANTHROPIC_API_KEY_B',), '둘째 계정의 platform.claude.com > API Keys', 'ANTHROPIC_API_KEY_B'),
        ('openai', '오픈AI 서버 키', ('OPENAI_API_KEY',), 'platform.openai.com/api-keys', 'OPENAI_API_KEY'),
        ('google', '구글 서버 키', ('GEMINI_RESEARCH_KEY', 'GEMINI_API_KEY'), 'aistudio.google.com의 API keys', 'GEMINI_API_KEY'))
WHO = {'claude-a': '클로드 A', 'claude-b': '클로드 B', 'astra': '아스트라', 'astra-b': '아스트라2', 'neon': '네온', 'grok': '그록', 'muse': '뮤즈', 'pickle': '피클'}
PRE = ('key-', 'credit-', 'usage-', 'login-')


def _load(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def ts(s):
    try:
        d = dt.datetime.fromisoformat(s)
        return d if d.tzinfo else d.replace(tzinfo=KST)
    except (TypeError, ValueError):
        return None


def say(d):
    d = d.astimezone(KST)
    return f'{d.month}월 {d.day}일 {d:%H:%M}'


def key_rows(H, G, t):
    at = ts(G.get('at'))
    items = (G.get('items') or []) if at and (t - at).total_seconds() < 1800 else []
    out = []
    for i, name, envs, where, env in KEYS:
        got = [H[e] for e in envs if (H.get(e) or {}).get('status') in ('ok', 'bad', 'blocked')]
        got = [r for r in got if not (r['status'] == 'blocked' and ts(r.get('until')) and ts(r['until']) <= t)]   # 풀릴 때가 지났으면 다시 물을 때까지 모름
        mine = [x for x in items if str(x.get('id') or '').startswith(i)]
        no = [x for x in mine if x.get('usable') is False and '통로 한도' not in str(x.get('note') or '')]
        good = any(r['status'] == 'ok' for r in got)
        ok, why, until = None, '', None
        if got and not good:
            ok, why, until = False, got[0].get('why') or '거절됨', ts(got[0].get('until'))
        elif no and not (i == 'google' and good):     # 구글 무료 키의 짧은 횟수 제한은 고장이 아님
            ok, why = False, no[0].get('note') or '거절됨'
        elif good or (mine and not no):
            ok = True
        cap = '한도' in why
        todo = (f'없습니다. {say(until)}에 저절로 풀립니다.' if until else
                '없습니다. 다음 달에 저절로 풀립니다. 그 전에 꼭 쓰셔야 하면 그 회사 화면에서 한도를 올리실 수 있습니다.' if cap else
                '크레딧을 더 채울지 정해 주세요. 채우지 않으시면 이 키를 쓰는 일은 쉬거나 다른 키로 갑니다.' if ('크레딧' in why or '잔액' in why) else
                f'새 키를 만들어 넣어 주세요. 만드는 곳은 {where}, 넣는 곳은 서버 터미널의 sudo seoks-secret {env} 입니다. 키는 채팅에 붙이지 마세요.')
        out.append((f'key-{i}', ok, 1, {'무엇': f'{name}로 답을 받지 못합니다', '영향': f'까닭: {why}. 이 키를 쓰는 앱의 질문과 서버 작업이 멈추거나 다른 키로 넘어갑니다. 구독으로 쓰시는 채팅은 그대로 됩니다.',
                                       '하는 중': '앱이 다시 답을 받는지 5분마다 보고, 하루 두 번 직접 물어봅니다.', '하실 일': todo}))
        money = [x for x in mine if isinstance(x.get('left'), (int, float)) and x.get('given')]
        if money:
            left = sum(x['left'] for x in money) / sum(x['given'] for x in money) * 100
            out.append((f'credit-{i}', False if left < LOW else True if left >= BACK else None, 1, {
                '무엇': f'{name}의 남은 크레딧이 {max(0, left):.0f}%입니다', '영향': '다 쓰면 이 키로 하던 일이 멈추거나 구독 연산으로 넘어갑니다.',
                '하는 중': '쓴 돈을 5분마다 세고 있습니다. 자동으로 충전되게 해 두지는 않았습니다.', '하실 일': '더 쓰실 생각이면 채우시고, 아니면 그대로 두셔도 됩니다.'}))
    return out


def usage_rows(files, t):
    best = {}
    for d in files:
        for r in d.get('ais') or []:
            if r.get('id') in WHO and (r['id'] not in best or (r.get('at') or '') > (best[r['id']].get('at') or '')):
                best[r['id']] = r
    out = []
    for i, r in best.items():
        w = next((x for x in r.get('windows') or [] if x.get('name') == '주간'), {})
        left, end = w.get('left_pct'), ts(w.get('reset'))
        if isinstance(left, (int, float)) and end:
            ok = None if end <= t else False if left < LOW else True if left >= BACK else None
            out.append((f'usage-{i}', ok, 1, {'무엇': f'{WHO[i]}의 이번 주 남은 양이 {left:.0f}%입니다', '영향': f'남은 것을 다 쓰면 {say(end)}까지 {WHO[i]}에게 맡긴 일이 멈추거나 다른 AI로 넘어갑니다.',
                                             '하는 중': '남은 양을 30분마다 재고 있습니다.', '하실 일': f'없습니다. {say(end)}에 저절로 다시 찹니다. 그 전에 꼭 쓰실 일이 있으면 이 AI는 그 일에만 써 주세요.'}))
        out.append((f'login-{i}', '로그인' not in str((r.get('miss') or {}).get('why') or ''), LOGIN, {
            '무엇': f'{WHO[i]}의 로그인이 풀린 것 같습니다', '영향': f'{WHO[i]}에게 맡긴 서버나 집 컴퓨터의 일이 되지 않을 수 있습니다.', '하는 중': '30분마다 다시 물어보고 있습니다.',
            '하실 일': f'클로드의 통합 전략팀 채팅에 "{WHO[i]} 로그인 이어 줘"라고 써 주세요. 눌러 주실 곳만 모아 알려 드리겠습니다.'}))
    return out


def rows(hub, state, t):
    ops = lambda n: _load(os.path.join(hub, 'core', 'ops', n))  # noqa: E731
    return key_rows(ops('keyhealth.json').get('keys') or {}, _load(os.path.join(state, 'ai-gate', 'status.json')), t) + usage_rows([ops('ai_usage.json'), ops('ai_usage_pc.json')], t)


if __name__ == '__main__':      # 보내지 않고 본 것만
    for k, ok, _, f in rows(os.path.abspath(os.path.join(HERE, '..', '..')), sys.argv[1] if len(sys.argv) > 1 else '/srv/seoks/state', dt.datetime.now(KST)):
        print({True: '됨', False: '안 됨', None: '모름'}[ok], k, '' if ok else f['무엇'] + ' / ' + f['영향'] + ' / ' + f['하실 일'])
