#!/usr/bin/env python3
"""순위판(layout 4) 원고 검사. AI들이 자유롭게 쓴 글을 아스트라와 오퍼스가 순위로 매겨 많으면 8편, 겹침을 빼고 넷보다 모자라면 채워 싣는다
(2026-12-29 석스님 08:58 "최대 8개까지 안나오면 그날은 어쩔 수 없이 그만큼만", 10:07 "하루 총평", "클릭하지 않아도 주는 정보", "최대 48시간", 10:18 "아침 15~20분 정도 볼 거리").

글은 저마다의 자유라 칸 모양과 출처와 소식의 시각만 본다. 숫자 자리표(⟦토큰⟧)를 쓰지 않는 대신, 글의 숫자를 출처와 한 번 대조한 사람과 결과를
hot[].checked에 적어야 잠긴다. 화면은 brief/front4.js.
  front.summary · front.meaning.line(1위 제목, 목록과 가판대 카드에 쓴다)
  읽는 사람은 미국 주식 투자자다(12/29 석스님 13:17). 글마다 어느 미국 기업이 어떤 길로 언제 영향을 받는지로 끝난다
  front.editorial 하루 총평. 12/29 호까지만 있다(12/30 20:10 석스님 "하루 총평 빼자.. 기사를 짜깁기 한 수준이라"). 칸은 {title(34자, 오늘의 결론 한 문장),text[1~2문단, 모두 230자](첫 장 띠),essay[5~7문단, 모두 1,300~1,800자](눌러 여는 총평 전문),read,reporter,beat}
                  essay는 하루를 관통하는 생각 하나를 끝까지 미는 사설이다(12/29 석스님 15:28 "총평은 사설 처럼 써야지. 하루를 관통해서.. 이전 브리프 총평이 난 좋았어"). 문단마다 첫 문장(45자)이 논지이고 화면에서 굵다.
                  까닭, 회사, 반론, 틀렸다고 볼 신호, 다음 날짜는 칸으로 나누지 않고 글에 녹인다. 숫자는 실린 기사에 있는 것만. 본보기는 12월 24일 장을 다룬 제14호의 총평
  front.hot[] {rank,title(30자),what(무슨 일, 50자),why(왜 이 글을 봐야 하나, 50자. 1위는 80자),watch(볼 것, 50자),text[문단],writer(AI, 화면에는 안 나온다),reporter('앤트로픽 석스'),beat('산업'),when('2026.12.28 미국 시장'),also,src[{name,url,at(날짜)}],
               us[1~3곳 {name(12),t(티커),way(유리|불리|엇갈림),why(45)}],keys[2~4개 {at,t,v}](그림이 없을 때),guess{say(70자),by(날짜),p(50~95),wrong(70자)} 또는 없음(에둘러 갈 때만 붙이는 예측),
               main{fact,at(발표 시각),name,url}(판 날짜 08:20에서 48시간 안이어야 실린다),checked{at,by,bad},big{show(12자),label(18자),part},
               fig{title,note,foot,rows[{label,v,show,on}] 또는 이어 붙인 막대 rows[{label,show,parts[{name,v,on}]}]} 또는 없음}
  big은 카드마다 하나. show에 숫자가 없는 '절반가량' 같은 비율이면 part 0~1을 적어 막대로 그린다. 앞의 세 문장은 첫 장에 그대로 나온다
  읽는 시간은 minutes()가 재고, 여덟 편 기준 15분에 못 미치면 check가 알린다(막지는 않는다)

공부거리(장이 쉰 다음 날, front.kind = "study"): 긴 글 한 편을 장(章) 3~6개로 나눠 싣는다. 장 하나가 화면 하나다.
  front.study{title(40자),line(60자),text[머리글 문단 1~3],writer,helper(다듬은 쪽),reporter,beat,after(이어지는 편이면 앞 편 날짜),fig(표지 그림)}
  front.hot[] = 장. {rank,title,line,text,so(이 장에서 가져갈 것),src,checked,fig}. writer, also는 쓰지 않는다. 그림은 표지와 장을 합쳐 셋 이상

    python3 core/brief/tools/sheet4.py check core/brief/hold/<판>/front.json
    python3 core/brief/tools/sheet4.py selftest
"""
import datetime as dt
import json
import re
import sys

SRC_MISS = '출처 빠짐'   # lock.HARD
WRITERS = ('오퍼스', '아스트라', '네온', '그록봇', '피클', '뮤즈')
# 기자 이름표(12/29 석스님 "어느사의 누구인지.. 앤트로픽 석스 이런식으로", 13:18 "포커스를 둔 5개에 한명씩 붙여.. 나머지는 자율적으로").
# 자리마다 이름은 날마다 같다. 앞 다섯은 분야가 정해진 전담, 나머지는 소재가 자유라 원고의 beat로 분야를 바꿀 수 있다. 실제 기자나 유명인의 이름은 쓰지 않는다
DESKS = {
    '바이오': ('오퍼스', '앤트로픽', '하온', '바이오'), '우주': ('오퍼스', '앤트로픽', '도율', '우주'),  # 우주와 드론
    '보안': ('아스트라', '오픈AI', '이겸', '보안'), '로봇': ('아스트라', '오픈AI', '태린', '로봇'),  # 휴머노이드 로봇과 자율주행차
    '오퍼스1': ('오퍼스', '앤트로픽', '석스', '기술적 분석'), '오퍼스2': ('오퍼스', '앤트로픽', '서담', '경제'),
    '아스트라1': ('아스트라', '오픈AI', '윤슬', '기업'), '네온1': ('네온', '구글', '다온', '산업'),
    '피클1': ('피클', '피클', '이든', '리서치'), '과거사': ('오퍼스', '앤트로픽', '연호', '과거사'),
    '그록봇1': ('그록봇', 'xAI', '가람', '기업'), '뮤즈1': ('뮤즈', '메타', '나래', '매크로'),  # 자유 넷의 눈: 석스 기술적 분석, 다온 탑다운, 가람 바텀업, 나래 매크로
}
# 전담이 보는 분야. 첫째가 기본이고, 둘을 보는 자리는 그날 글이 beat에 어느 쪽인지 적는다(12/29 21:51 석스님 "우주, 드론 한 사람이 같이 보자.. 휴머노이드, 자율주행차를 한 사람이 보고")
FOCUS = {'바이오': ('바이오',), '우주': ('우주', '드론'), '보안': ('보안',), '로봇': ('로봇', '자율주행'), '과거사': ('과거사',)}
# 자리가 없어진 기자. 앞서 낸 호를 다시 검사할 때만 쓴다
PAST = ('구글 가온', '피클 도하')
WAYS = ('유리', '불리', '엇갈림')
# 화면에 나오면 안 되는 말. 만드는 이야기, 언제인지 모를 말, 사고팔라는 말
MAKING = re.compile(r'읽는 데 (?:약 )?\d|모두 읽(?:는|고)|AI들이|글쓴 AI|오퍼스|아스트라(?!제네카)|네온(?! ?(?:가스|사인))|그록봇|심사 ?위원|\d+편을 (?:골|실)')
VAGUE = re.compile(r'최근|얼마 전|요즘|근래|며칠 전|지난달|지난주|지난 주|이번 주|이번 달|다음 달|어제|엊그제|오늘 새벽')
ORDER = re.compile(r'(?:매수|매도)(?:하라|하자|하세요|해야)|주식을 (?:사야|팔아야|사라|팔아라)|지금 (?:사야|팔아야)|담아야')
DAY = re.compile(r'20\d\d\.\d{1,2}\.\d{1,2}')
TK = re.compile(r'^[A-Z]{1,5}(?:\.[A-Z])?$')


def byline(desk, beat=''):
    w = DESKS[desk]
    return {'reporter': f'{w[1]} {w[2]}', 'beat': (beat if beat in FOCUS[desk] else w[3]) if desk in FOCUS else (beat or w[3])}


NO_EDIT = '2026-12-30'   # 이 호부터 하루 총평이 없다


def _by(h):   # 이름은 장부(원고)에만 두고 공개 판에는 없다. 있으면 아는 이름이어야 한다
    return 1 <= len(_s(h, 'beat')) <= 8 and (not h.get('reporter') or _s(h, 'reporter') in {f'{d[1]} {d[2]}' for d in DESKS.values()} | set(PAST))


def unsign(front):
    """공개 판에서 글쓴이 이름을 뺀다(12/30 20:01 석스님 "앤트로픽 석스 이런거 다 지워"). 누가 썼는지는 대기판과 장부에 남는다"""
    for x in [front.get('editorial'), front.get('study'), *(front.get('hot') or [])]:
        if isinstance(x, dict):
            x.pop('reporter', None)
    return front


def odd_words(rows, why):
    """글 기준의 어색한 표현 가운데 고치지도, 까닭을 적지도 않은 것. rows는 write_lint 줄, why는 {낱말: 까닭}(core/brief/hold/<판>/말이유.json)"""
    return [r for r in rows if r.get('kind') == '어색한 표현' and '.main.' not in r['where'] and not str((why or {}).get(r['hit']) or '').strip()]


def firms(us, lo, hi):
    us = us if isinstance(us, list) else []
    return ([] if lo <= len(us) <= hi else [f'미국 기업(us) {len(us)}곳({lo}~{hi}곳)']) + [
        f'기업 칸은 name(12자), t(미국 티커), way({"/".join(WAYS)}), why(45자): {c}' for c in us
        if not isinstance(c, dict) or not 1 <= len(_s(c, 'name')) <= 12 or not TK.match(_s(c, 't')) or c.get('way') not in WAYS or not 1 <= len(_s(c, 'why')) <= 45]


def _day(s):
    return isinstance(s, str) and bool(re.fullmatch(r'20\d\d-\d\d-\d\d', s)) and when(s) is not None


def words(doc):
    """화면에 나오는 글에서 쓰면 안 되는 말"""
    t = doc if isinstance(doc, str) else ' '.join(doc)
    return [f'{n}: {m.group()}' for n, rx in (('만드는 이야기', MAKING), ('언제인지 모를 말', VAGUE), ('사고팔라는 말', ORDER)) for m in [rx.search(t)] if m]


def companies(h):
    """글 하나의 회사, 날짜, 예측 칸에서 모자란 것. rank4.py가 싣기 전에도 부른다"""
    out, t = [], ' '.join(p for p in h.get('text') or [] if isinstance(p, str))
    us = [c for c in h.get('us') or [] if isinstance(c, dict)] if isinstance(h.get('us'), list) else []
    out += firms(h.get('us'), 1, 3) + [f"본문에 {_s(c, 'name')}({_s(c, 't')})이 없음" for c in us if f"({c.get('t')})" not in t]
    if not DAY.match(_s(h, 'when')):
        out.append('when은 2026.12.28로 시작(언제 소식인지)')
    if h.get('fig') is None and not (isinstance(h.get('keys'), list) and 2 <= len(h['keys']) <= 4 and all(_s(k, 'at') and _s(k, 't') for k in h['keys'])):
        out.append('그림이 없으면 날짜와 숫자(keys) 2~4개')
    if not DAY.search(t):
        out.append('본문에 날짜(2026.12.28)가 없음')
    g = h.get('guess')
    if g is not None and not (isinstance(g, dict) and 1 <= len(_s(g, 'say')) <= 70 and 1 <= len(_s(g, 'wrong')) <= 70 and _day(g.get('by')) and isinstance(g.get('p'), int) and 50 <= g['p'] <= 95):
        out.append('예측(guess)은 say, by(날짜), p(50~95), wrong')
    show = [t, *(_s(h, k) for k in ('title', 'what', 'why', 'watch')), *(_s(c, 'why') for c in us), _s(h.get('big'), 'label'), _s(h.get('fig'), 'title'), _s(h.get('fig'), 'note')]
    return out + words(show)


def _s(d, k):
    v = d.get(k) if isinstance(d, dict) else None
    return v.strip() if isinstance(v, str) else ''


def when(s):
    """'2026-12-28T22:30+09:00' 또는 날짜만. 날짜만 있으면 그날 0시(한국 시간)로 본다"""
    try:
        t = dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone(dt.timedelta(hours=9)))


def age(h, ed):
    """중심 사실이 판 마감(그날 08:20)보다 몇 시간 앞인가. 시각이 없으면 None"""
    t = when((h.get('main') or {}).get('at')) if isinstance(h.get('main'), dict) else None
    return None if t is None else (when(f'{ed}T08:20+09:00') - t).total_seconds() / 3600


def minutes(front):
    """읽는 시간(분). 1분에 500자. 화면에는 쓰지 않고 분량을 맞추는 데만 쓴다"""
    r, say = front.get('editorial') or {}, lambda d, *ks: [_s(d, k) for k in ks]
    t = [*(r.get('text') or []), *(r.get('essay') or [])]
    for h in front.get('hot') or []:
        t += [*(h.get('text') or []), *say(h, 'what', 'why', 'watch')] + [x for c in h.get('us') or [] for x in say(c, 'name', 'why')]
    return len(''.join(t)) / 500


def bad_fig(g):
    rows = g.get('rows') if isinstance(g, dict) and isinstance(g.get('rows'), list) else []
    if not isinstance(g, dict) or not _s(g, 'title'):
        return True
    if rows and all(isinstance(r, dict) and isinstance(r.get('parts'), list) for r in rows):
        return not 2 <= len(rows) <= 3 or any(not _s(r, 'label') or not _s(r, 'show') or not 2 <= len(r['parts']) <= 3 or any(
            not isinstance(q, dict) or not _s(q, 'name') or not isinstance(q.get('v'), (int, float)) or q['v'] <= 0 for q in r['parts']) for r in rows)
    return not 2 <= len(rows) <= 5 or any(
        not isinstance(r, dict) or not _s(r, 'label') or not _s(r, 'show') or not isinstance(r.get('v'), (int, float)) or r['v'] < 0 for r in rows)


def study_errors(f):
    s = f.get('study') if isinstance(f.get('study'), dict) else {}
    hot = f.get('hot') if isinstance(f.get('hot'), list) else []
    out = []
    if not 3 <= len(hot) <= 6:
        out.append(f'공부거리 장 {len(hot)}개(3~6개)')
    for k, hi in (('title', 40), ('line', 60)):
        if not 1 <= len(_s(s, k)) <= hi:
            out.append(f'study.{k} {len(_s(s, k))}자(1~{hi}자)')
    if _s(f.get('meaning'), 'line') != _s(s, 'title'):
        out.append('meaning.line은 study.title과 같아야 함')
    if s.get('writer') not in WRITERS or not _by(s):
        out.append('study.writer나 reporter, beat 모름')
    out += [f'공부거리 {x}' for x in words(json.dumps([s.get('title'), s.get('line'), s.get('text'), [[h.get(k) for k in ('title', 'line', 'text', 'so')] for h in hot if isinstance(h, dict)]], ensure_ascii=False)) if '만드는' in x or '사고' in x]
    t0 = s.get('text') if isinstance(s.get('text'), list) else []
    if not 1 <= len(t0) <= 3 or sum(len(p) for p in t0 if isinstance(p, str)) > 420:
        out.append('study.text는 머리글 1~3문단, 420자까지')
    if s.get('fig') is None or bad_fig(s['fig']):
        out.append('study.fig(표지 그림)는 제목과 막대')
    figs = [h.get('fig') for h in hot if isinstance(h, dict) and h.get('fig') is not None]
    if len(figs) < 2:
        out.append(f'장 그림 {len(figs)}개(둘부터)')
    n = 0
    for i, h in enumerate(hot):
        w = f'hot[{i}]'
        if not isinstance(h, dict):
            out.append(f'{w} 모양이 아님')
            continue
        if h.get('rank') != i + 1:
            out.append(f'{w}.rank가 자리와 다름')
        for k, hi in (('title', 40), ('line', 60), ('so', 200)):
            if not 1 <= len(_s(h, k)) <= hi:
                out.append(f'{w}.{k} {len(_s(h, k))}자(1~{hi}자)')
        t = [p for p in h.get('text') or [] if isinstance(p, str) and p.strip()]
        m = sum(map(len, t))
        n += m
        if len(t) < 2 or not 250 <= m <= 900:
            out.append(f'{w}.text {len(t)}문단 {m}자(두 문단부터, 250~900자)')
        if re.search(r'\*\*|https?://|⟦|\{\{', json.dumps([t, h.get('so'), h.get('line')], ensure_ascii=False)):
            out.append(f'{w} 본문에 표시 기호나 주소가 남음')
        if h.get('fig') is not None and bad_fig(h['fig']):
            out.append(f'{w}.fig 모양이 아님')
        src = h.get('src') if isinstance(h.get('src'), list) else []
        if any(not _s(x, 'name') or not (_s(x, 'url').startswith('https://') or _s(x, 'at')) for x in src):
            out.append(f'{SRC_MISS} {w} — 이름과 https 주소')
        c = h.get('checked') if isinstance(h.get('checked'), dict) else {}
        if not _s(c, 'at') or not _s(c, 'by') or c.get('bad') != 0:
            out.append(f'{SRC_MISS} {w}.checked — 글의 숫자를 출처와 대조하고 어긋난 것 0이어야 함')
    # 마지막 장은 실제 회사 하나의 숫자로 끝낸다(디자인팀 12/29). 회사 자료의 주소가 있어야 한다
    z = hot[-1] if hot and isinstance(hot[-1], dict) else {}
    if not z.get('fig') or not any(_s(x, 'url').startswith('https://') for x in z.get('src') or [] if isinstance(x, dict)):
        out.append(f'{SRC_MISS} 마지막 장은 실제 회사의 숫자로 — 그림과 회사 자료의 https 주소')
    if not any(h.get('src') for h in hot if isinstance(h, dict)):
        out.append(f'{SRC_MISS} 공부거리에 출처가 하나도 없음')
    if n < 1500:
        out.append(f'본문 {n}자(1,500자부터)')
    return out


def errors(front, kind=None, ed=None):
    f = front or {}
    if kind and (f.get('kind') == 'study') != (kind == 'study'):
        return [f'{SRC_MISS} 오늘은 {"공부거리" if kind == "study" else "순위판"} 날인데 원고가 다름(front.kind)']
    if f.get('kind') == 'study':
        return study_errors(f)
    hot = f.get('hot') if isinstance(f.get('hot'), list) else []
    out = []
    few = 1 if (ed or '') < '2026-12-31' else 4   # 12/30 20:11 석스님 "개별 기사를 4~8개까지 넣어줘"
    if not few <= len(hot) <= 8:
        out.append(f'기사 {len(hot)}편({few}~8편)')
    m = f.get('meaning') if isinstance(f.get('meaning'), dict) else {}
    if hot and _s(m, 'line') != _s(hot[0], 'title'):
        out.append('meaning.line은 1위 제목과 같아야 함')
    seen = set()
    for i, h in enumerate(hot):
        w = f'hot[{i}]'
        if not isinstance(h, dict):
            out.append(f'{w} 모양이 아님')
            continue
        if h.get('rank') != i + 1:
            out.append(f'{w}.rank가 자리와 다름')
        for k, hi in (('title', 30), ('what', 50), ('why', 50), ('watch', 50)):
            n, hi = len(_s(h, k)), 80 if i == 0 and k == 'why' else hi   # 1위 칸은 넓다
            if not 1 <= n <= hi:
                out.append(f'{w}.{k} {n}자(1~{hi}자)')
        if _s(h, 'title') in seen:
            out.append(f'{w} 제목이 앞 기사와 같음')
        seen.add(_s(h, 'title'))
        t = h.get('text') if isinstance(h.get('text'), list) else []
        if len(t) < 2 or any(not isinstance(p, str) or not p.strip() for p in t):
            out.append(f'{w}.text는 두 문단부터')
        elif re.search(r'\*\*|https?://|⟦|\{\{', json.dumps([t, h.get('what'), h.get('why'), h.get('watch')], ensure_ascii=False)):
            out.append(f'{w} 본문에 표시 기호나 주소가 남음')
        if h.get('writer') not in WRITERS or not _by(h):
            out.append(f'{w}.writer나 reporter, beat(기자 이름표) 모름')
        out += [f'{w} {x}' for x in companies(h)]
        if not isinstance(h.get('also'), int) or not 1 <= h['also'] <= len(WRITERS):
            out.append(f'{w}.also(고른 AI 수)')
        src = h.get('src') if isinstance(h.get('src'), list) else []
        # 피클의 유료 자료는 주소가 없을 수 있어 이름과 날짜로 적는다
        if not src or any(not _s(s, 'name') or not (_s(s, 'url').startswith('https://') or _s(s, 'at')) for s in src):
            out.append(f'{SRC_MISS} {w} — 이름과 https 주소(주소가 없는 유료 자료는 날짜 at)')
        c = h.get('checked') if isinstance(h.get('checked'), dict) else {}
        if not _s(c, 'at') or not _s(c, 'by') or c.get('bad') != 0:
            out.append(f'{SRC_MISS} {w}.checked — 글의 숫자를 출처와 대조하고 어긋난 것 0이어야 함')
        if ed:
            n = age(h, ed)
            if n is None or not _s(h['main'], 'name') or not _s(h['main'], 'fact'):
                out.append(f'{SRC_MISS} {w}.main — 중심 사실(fact)과 처음 나온 시각(at)과 출처(name)')
            elif n > 48:
                out.append(f'{SRC_MISS} {w} 중심 사실이 {n:.0f}시간 전 — 48시간 안의 소식만 싣는다')
        big = h.get('big')
        if not (_s(big, 'show') and len(_s(big, 'show')) <= 12 and 1 <= len(_s(big, 'label')) <= 18):
            out.append(f'{w}.big은 show(12자까지)와 label(18자까지)')
        else:
            part = big.get('part')
            if part is not None and not (isinstance(part, (int, float)) and not isinstance(part, bool) and 0 < part <= 1):
                out.append(f'{w}.big.part는 0보다 크고 1까지')
            elif part is None and not re.search(r'\d', _s(big, 'show')):
                out.append(f'{w}.big.show에 숫자가 없음. 비율이면 part(0~1)를 적거나 숫자로')
        if h.get('fig') is not None and bad_fig(h['fig']):
            out.append(f'{w}.fig는 제목과 막대 2~5개(label, v, show), 이어 붙인 막대는 줄 2~3개에 parts 2~3개')
    r = f.get('editorial')
    if (ed or NO_EDIT) < NO_EDIT:
        return out + (editorial(r, hot) if isinstance(r, dict) else ['front.editorial(하루 총평) 없음'])
    return out + (['front.editorial(하루 총평)은 12/30 호부터 싣지 않음'] if r else [])


def figures(x):
    """글에 나온 숫자의 종류. 날짜 2026.12.28은 셋으로 나눠 센다"""
    t = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    t = re.sub(r'(20\d\d)[.-](\d{1,2})[.-](\d{1,2})', r'\1 \2 \3', t)
    return {str(float(n.replace(',', ''))) for n in re.findall(r'\d[\d,]*(?:\.\d+)?', t)}


def editorial(r, hot):
    out = []
    if not 1 <= len(_s(r, 'title')) <= 34:
        out.append(f"editorial.title {len(_s(r, 'title'))}자(1~34자)")
    if not _by(r):
        out.append('editorial.reporter, beat(기자 이름표)')
    L = lambda k: [p.strip() for p in r.get(k) or [] if isinstance(p, str) and p.strip()] if isinstance(r.get(k), list) else []  # noqa: E731
    t, s = L('text'), L('essay')
    n, m = sum(map(len, t)), sum(map(len, s))
    if not 80 <= n <= 230 or len(t) > 2:
        out.append(f'editorial.text {len(t)}문단 {n}자(80~230자)')
    if not 5 <= len(s) <= 7 or not 1300 <= m <= 1800:
        out.append(f'editorial.essay {len(s)}문단 {m}자(5~7문단, 1,300~1,800자)')
    for i, p in enumerate(s):
        k = re.match(r'.*?[다까요]\.(?=\s|$)', p)
        if not k or len(k.group()) > 45:
            out.append(f'editorial.essay[{i}] 첫 문장이 논지 한 문장(45자까지)이어야 함: {p[:30]}')
    a, b = ' '.join(s), json.dumps(hot, ensure_ascii=False)
    tk = set(re.findall(r'\(([A-Z]{1,5}(?:\.[A-Z])?)\)', a))
    if hot and len(tk) < min(3, len({c.get('t') for h in hot if isinstance(h, dict) for c in h.get('us') or [] if isinstance(c, dict)})):
        out.append(f'editorial.essay에 종목 기호를 붙인 미국 회사 {len(tk)}곳(세 곳부터)')
    if tk - set(re.findall(r'[A-Z][A-Z.]*', b)):
        out.append(f"editorial.essay의 종목이 실린 기사에 없음: {', '.join(sorted(tk - set(re.findall(r'[A-Z][A-Z.]*', b))))}")
    if s and not re.search(r'\d{1,2}월 \d{1,2}일', s[-1]):
        out.append('editorial.essay 끝 문단에 다음에 볼 날짜(1월 10일)가 없음')
    new = figures([r.get('title'), t, s]) - figures(hot)
    if new:
        out.append(f"editorial에 실린 기사에 없는 숫자: {', '.join(sorted(new))}")
    a = ' '.join([_s(r, 'title'), *t, *s])
    if re.search(r'\*\*|https?://|⟦|\{\{', a):
        out.append('editorial에 표시 기호나 주소가 남음')
    out += [f'editorial {x}' for x in words(a)]
    if not isinstance(r.get('read'), int) or r['read'] < len(hot):
        out.append('editorial.read(읽은 글 수)')
    return out


def selftest():
    a = {'rank': 1, 'keys': [{'at': '01.10', 't': '가', 'v': '1'}] * 2, 'title': '제목', 'what': '한 문장.', 'why': '까닭.', 'watch': '볼 것.', 'text': ['가나(MP)는 2026.12.28에 올랐다', '나'], 'writer': '오퍼스', **byline('오퍼스1'), 'when': '2026.12.28 미국 시장', 'us': [{'name': '가나', 't': 'MP', 'way': '유리', 'why': '판다.'}], 'also': 1, 'big': {'show': '3할', 'label': '몫'},
         'src': [{'name': '가', 'url': 'https://a.b'}], 'checked': {'at': '09:10', 'by': '오퍼스', 'bad': 0}, 'main': {'fact': '사실', 'at': '2026-12-28T22:30+09:00', 'name': '가'},
         'fig': {'title': '그림', 'rows': [{'label': '가', 'v': 1, 'show': '1'}, {'label': '나', 'v': 2, 'show': '2'}]}}
    b = dict(a, rank=2, title='둘째', fig=None)
    assert unsign({'hot': [dict(a)], 'editorial': byline('오퍼스1')}) == {'hot': [{k: v for k, v in a.items() if k != 'reporter'}], 'editorial': {'beat': byline('오퍼스1')['beat']}} and _by({'beat': '보안'})
    od = [{'kind': '어색한 표현', 'hit': '몫', 'where': 'front.hot[0].why'}, {'kind': '어색한 표현', 'hit': '몫', 'where': 'front.hot[0].main.fact'}, {'kind': '긴 문장', 'hit': '9', 'where': 'front'}]
    assert odd_words(od, None) == od[:1] and odd_words(od, {'몫': '표 칸 이름'}) == [] and odd_words(od, {'몫': ' '}) == od[:1]
    r = {'title': '총평', 'text': ['가' * 100], 'essay': ['가나(MP)가 앞선다. ' + '가' * 260 + '.'] * 5 + ['다음은 12월 28일이다.'], 'read': 13, **byline('오퍼스1', '총평')}
    good, ED = {'meaning': {'line': '제목'}, 'hot': [a, b], 'editorial': r}, '2026-12-29'
    assert errors(good, ed=ED) == [], errors(good, ed=ED)
    for bad, want in ((dict(b, src=[{'name': '가', 'url': 'http://a'}]), SRC_MISS), (dict(b, checked={'at': '1', 'by': '가', 'bad': 1}), 'checked'),
                      (dict(b, title='제목'), '앞 기사와'), (dict(b, text=['**가**', '나']), '표시 기호'), (dict(b, rank=3), 'rank'), (dict(b, writer='누구'), 'writer'), (dict(b, big=None), 'big'), (dict(b, big={'show': '절반가량', 'label': '몫'}), 'part'), (dict(b, big={'show': '절반', 'label': '몫', 'part': 2}), 'part'), (dict(b, what='가' * 51), 'what'),
                      (dict(b, main={'fact': '사실', 'name': '가', 'at': '2026-12-27T08:00+09:00'}), '48시간'), (dict(b, main={'fact': '사실', 'name': '가', 'at': '어제'}), 'main'), (dict(b, fig={'title': '그림', 'rows': []}), 'fig'),
                      (dict(b, us=[]), '미국 기업'), (dict(b, us=[{'name': '다', 't': 'NVDA', 'way': '유리', 'why': '판다.'}]), '본문에 다'), (dict(b, when='어제'), 'when'), (dict(b, text=['가나(MP)', '나']), '날짜'), (dict(b, why='최근 올랐다.'), '언제인지'),
                      (dict(b, watch='오퍼스가 고름.'), '만드는'), (dict(b, reporter='앤트로픽 누구'), '이름표'), (dict(b, guess={'say': '오른다'}), '예측')):
        assert any(want in e for e in errors(dict(good, hot=[a, bad]), ed=ED)), want
    assert errors(dict(good, hot=[a, dict(b, main={'fact': '사실', 'name': '가', 'at': '2026-12-27T08:21+09:00'})]), ed=ED) == []
    assert errors(dict(good, hot=[a, dict(b, guess={'say': '동결한다.', 'by': '2027-01-22', 'p': 70, 'wrong': '올리면 틀린 것이다.'})]), ed=ED) == [] and words('아스트라제네카가 네온 가스를 샀다') == [] and byline('보안', '경제')['beat'] == '보안'
    bare = {k: v for k, v in good.items() if k != 'editorial'}
    assert any('총평' in e for e in errors(bare, ed=ED)) and any('text' in e for e in errors(dict(good, editorial=dict(r, text=['짧다'])), ed=ED)) and errors(bare) == [] and any('싣지' in e for e in errors(good))
    for k, bad, want in (('essay', r['essay'][:3], '문단'), ('essay', [r['essay'][0].replace('.', ' 9.7%다.')] + r['essay'][1:], '없는 숫자'), ('essay', ['가' * 50 + '다. 나'] + r['essay'][1:], '첫 문장'), ('essay', r['essay'][:5], '날짜')):
        assert any(want in e for e in editorial(dict(r, **{k: bad}), [a, b])), want
    st = {'title': '그림', 'rows': [{'label': k, 'show': '3', 'parts': [{'name': '가', 'v': 1}, {'name': '나', 'v': 2}]} for k in '12']}
    assert errors(dict(good, hot=[dict(a, fig=st), b]), ed=ED) == []
    assert errors(dict(good, hot=[a] * 9)) and 2 < minutes(good) < 4
    fg = a['fig']
    ch = {'title': '장', 'line': '한 문장.', 'text': ['가' * 300, '나' * 300], 'so': '남길 것.', 'src': a['src'], 'checked': a['checked'], 'fig': fg}
    st4 = {'kind': 'study', 'meaning': {'line': '큰 제목'}, 'study': {'title': '큰 제목', 'line': '한 줄.', 'text': ['머리'], 'writer': '오퍼스', **byline('오퍼스1'), 'fig': fg}, 'hot': [dict(ch, rank=k + 1) for k in range(3)]}
    assert errors(st4, 'study') == [], errors(st4)
    assert errors(st4, 'rank') and errors(good, 'study') and any('장 2개' in e for e in errors(dict(st4, hot=st4['hot'][:2])))
    print('sheet4 시험 통과')
    return 0


def report(d, path):
    f, m = d.get('front', d), re.search(r'\d{4}-\d\d-\d\d', str(d.get('edition') or path))
    if f.get('kind') != 'study':
        n = minutes(f)
        print(f'읽는 시간 약 {n:.0f}분' + (' — 15분에 못 미침. 배경과 숫자의 앞뒤, 반대로 볼 까닭을 채운다' if n < 15 else ''))
    return errors(f, ed=m and m.group())


if __name__ == '__main__':
    if sys.argv[1:2] == ['check'] and len(sys.argv) > 2:
        d = json.load(open(sys.argv[2], encoding='utf-8'))
        e_ = report(d, sys.argv[2])
        print('\n'.join(e_) or '고칠 것 없음')
        sys.exit(1 if e_ else 0)
    sys.exit(selftest())
