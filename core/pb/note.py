"""텔레그램 한 줄 → 매매 일기. "엔비디아 샀어, 실적이 좋아서"처럼 지난 일로 말한 것만 적고, 물음은 건드리지 않는다.
기록과 채점은 자산관리사 쪽 core/wealth/diary.py가 한다. 이 봇의 답 기록(PB_STATE)에는 남기지 않는다."""
import html
import importlib.util
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('WEALTH_DATA', '/srv/seoks/state/radar-data')
WORDS = {'buy': '사세요', 'wait': '기다리세요', 'avoid': '사지 마세요', 'hold': '들고 가세요', 'trim': '줄이세요', 'sell': '파세요'}
APPS = (('total', '석스 콜'), ('fund', '펀더멘털'), ('chart', '차트'), ('macro', '매크로'))
UNDO = re.compile(r'^(?:방금 ?(?:것|거|적은 ?(?:것|거))?(?:은|을)? ?)?(?:지워|지워 ?줘|취소|취소해 ?줘?)[.!]?$')
MORE = re.compile(r'^(조건|까닭|이유)(?:은|는)?[ :,]+(.+)$')
NO_ROOM = '지금은 매매 일기를 적을 수 없습니다. 잠시 뒤 다시 보내 주세요.'
_mod = None


def diary():
    global _mod
    if _mod is None:
        spec = importlib.util.spec_from_file_location('wealth_diary', os.path.join(HERE, '..', 'wealth', 'diary.py'))
        _mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_mod)
    return _mod


def last(D, data):
    """이 봇으로 적은 마지막 기록. 하루가 지났으면 None"""
    return next((n for n in D.view(data)['notes'] if n['via'] == 'telegram' and n['open']), None)


def said(n, D):
    checks, _ = D.quality(n)
    e = html.escape
    who = e(n['name']) + ('' if n['name'] == n['ticker'] else f' ({e(n["ticker"])})')
    L = [f'<b>{who} · {D.SIDES[n["side"]]}</b>', '매매 일기에 적었습니다.' + (f' {int(n["on"][5:7])}월 {int(n["on"][8:])}일 장에서 매매한 것으로 봅니다.' if n.get('on') else '')]
    got = [f'{label} {WORDS[n["snap"][k]["a"]]}' for k, label in APPS if (n.get('snap') or {}).get(k)]
    L += ['', '그때 앱의 답: ' + ', '.join(got)] if got else []
    miss = {c['k'] for c in checks if c['ok'] is False}
    if 'warn' in miss:
        L += ['', '⚠️ 차트나 매크로 앱이 큰 위험을 알리는 상황입니다.']
    if 'why' in miss:
        L += ['', '나중에 확인할 수 있는 이유가 아직 없습니다. "이유 실적이 늘어서"처럼 보내면 기록에 덧붙입니다.']
    if 'stop' in miss:
        L += ['', '틀렸다고 볼 조건도 있으면 "조건 매출이 꺾이면 판다"처럼 보내 주세요.']
    return '\n'.join([*L, '', '잘못 적었으면 "지워"라고 보내 주세요.'])


def take(text, uni, data=None):
    """→ 보낼 글 목록. 매매 일기가 아니면 None"""
    data = data or DATA
    D, text = diary(), text.strip()
    more, side = MORE.match(text), D.read_side(text)
    if not (UNDO.match(text) or more or side):
        return None
    if not os.path.isdir(data):
        return [NO_ROOM] if side else None
    try:
        if UNDO.match(text) or more:
            n = last(D, data)
            if not n:
                return ['하루 안에 이 방에서 적은 매매 일기가 없습니다.']
            if not more:
                D.record(data, {'act': 'del', 'id': n['id']})
                return [f'지웠습니다: {html.escape(n["name"])} · {D.SIDES[n["side"]]}']
            line, stop = n['line'], n['stop']
            if more.group(1) == '조건':
                stop = more.group(2)
            else:
                line = f'{line} {more.group(2)}'
            return [said(D.record(data, {'act': 'edit', 'id': n['id'], 'line': line, 'stop': stop}), D)]
        ts = uni.find(text)
        if not ts:
            return None if len(text) > 200 else ['어느 종목인지 찾지 못해 적지 않았습니다. 종목 이름이나 티커를 넣어 다시 보내 주세요. 예: 엔비디아 샀어, 실적이 좋아서']
        head = uni.find(text[:D.side_at(text, side)])      # 까닭에 나온 다른 회사와 가른다
        if len(head) > 1 or (not head and len(ts) > 1):
            return ['한 번에 한 종목씩 적습니다. 종목마다 나눠 보내 주세요. 아직 적지 않았습니다.']
        s = uni.subject((head or ts)[0])
        on = 'last' if re.search(r'어제|어젯|지난 ?장|간밤|밤사이|새벽', text) else None
        return [said(D.record(data, {'side': side, 'ticker': s['ticker'], 'name': s['name'], 'line': text, 'on': on, 'via': 'telegram'}), D)]
    except D.Reject as e:
        return [f'적지 못했습니다. {html.escape(str(e))}']
    except OSError:
        return [NO_ROOM]
