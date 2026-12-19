#!/usr/bin/env python3
"""쉬는 동료 → 맡길 만한 일 추천(작업실 오케스트레이션 돕기). 모델을 부르지 않는 순서 코드.

석스님 2026-12-19 20:28 "놀고 있는 동료들이 있고 그 아이들이 할 일이 있으면 적극적으로 활용 … 오케스트레이션의
효율화를 이 앱을 통해 자연스럽게". build_state.py가 부르고, 따로 돌려 볼 수도 있다:
  python3 core/workroom/idle_suggest.py [--hub .]        # 추천 목록을 화면에 찍음(파일은 안 씀)

읽는 곳(모두 공개 허브):
  core/b/inbox/*.md               B 일감 — '처리:' 줄 없고, 선점(core/claims/b-<파일>.json) 안 걸린 것
  core/agents/tasks/req/*.json    아스트라·네온 일감 — out에 결과가 아직 없는 것
  core/signal/hq/inbox/*.md       전략실이 아직 안 읽은 편지(A 몫 — 클로드 A·B 듀엣에게만)
  workroom/goals.json             안 끝난 큰 목표
  workroom/roster.json            주특기(good)·깨우는 길(wake)
  core/agents/PLAYBOOK.md         석스님이 본 주특기 표 — 아래 SPECIAL에 낱말로 옮겨 둠(표가 바뀌면 같이 고침)
지킬 것: 일감 제목·동료 이름만(주문 원문·개인 정보 없이), 점수는 밖으로 내지 않는다(생산성 순위처럼 보이지 않게).
화면은 보기만 — 실제로 맡기는 건 A·코디네이터.
"""
import argparse, glob, json, os, re
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
PRIVATE = re.compile(r'wealth|자산관리|계좌|판단요청|보유|비중|가족|아이 ?이름|비밀번호|키 ?넣', re.I)   # 공개 state에 제목도 안 올림
# PLAYBOOK '석스님이 본 주특기'(12/19 15:50) — 동료마다 특히 잘 맞는 낱말. good(roster)보다 먼저 본다.
SPECIAL = {
    'astra': (r'코드|code|검토|review|기획|영상|video|고침|버그|시험|test|스크립트', '코드·기획·영상은 아스트라가 발군(사용 노트)'),
    'grok': (r'\bX\b|트윗|엑스|반응|리서치|조사|research|찾아', 'X·기본 리서치는 그록이 발군(사용 노트)'),
    'pickle': (r'로그인|내려받|다운로드|모으|수집|요약', '로그인 걸린 곳·모으기는 피클(사용 노트)'),
    'muse': (r'인스타|SNS|디자인|레퍼런스|시각화|문장 구성|트렌드', 'SNS·디자인 레퍼런스는 뮤즈(사용 노트)'),
    'vooy': (r'심부름|국내|앱 비교|서비스 비교|옮기', '단순 심부름·국내 서비스 비교는 Vooy(사용 노트)'),
    'dot': (r'글|초안|다듬|번역|요약|찾아|옮기|write', 'GPT가 할 수 있는 일은 dot에게 적극적으로(사용 노트)'),
    'gem': (r'자료|PDF|표|긴 글|근거|이미지|그림|archive', '긴 자료·표·PDF는 네온(명부)'),
    'cb': (r'코드|시험|검사|그림 손질|고침|작업실', '코드·시험은 클로드 B(명부)'),
    'bd': (r'글|정리|검토|긴', '긴 글·정리·검토는 B 듀엣(명부)'),
    'ca': (r'판단|종합|쪼개|결정|최종', '판단·종합은 클로드 A(명부)'),
}
KIND = [(r'그림|image|표지|cover|디자인|일러스트|아틀라스|캐릭터', 'art'), (r'영상|video|음악|소리', 'media'),
        (r'조사|리서치|research|찾|확인|비교|점검|반응|트렌드', 'research'), (r'글|요약|번역|초안|다듬|정리|write', 'write'),
        (r'자료|표|숫자|수집|PDF|archive|장부', 'archive'), (r'판단|결정|종합|협의|회의', 'lead'), (r'배달|옮기|올리|심부름', 'deliver')]
KO = {'art': '그림', 'media': '영상·소리', 'research': '조사', 'write': '글', 'archive': '자료', 'lead': '판단·종합', 'deliver': '옮기기', 'code': '코드', 'meet': '회의'}
WHO_TO = {'gpt': 'astra', 'gemini': 'gem'}   # tasks/req의 to → 구성원


def kind_of(s):
    for pat, k in KIND:
        if re.search(pat, s, re.I):
            return k
    return 'code'


def _load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return d


def _title(path):
    try:
        with open(path, encoding='utf-8') as f:
            head = f.read(4000)
    except Exception:
        return None, ''
    m = re.search(r'^#\s+(.+)$', head, re.M)
    t = (m.group(1) if m else os.path.basename(path)[:-3]).strip()
    return re.sub(r'\s+', ' ', t), head


def _claimed(hub, key, now):
    c = {}
    for k in (key, re.sub(r'\.md$', '', key)):   # claim.py는 '.md'를 떼고 적는다
        c = c or _load(os.path.join(hub, 'core', 'claims', k + '.json'), {}) or {}
    try:
        return bool(c.get('until')) and datetime.fromisoformat(c['until']) > now
    except Exception:
        return False


def pending(hub, now):
    """남은 일 — [{t, src, kind, only?}] (only = 이 동료들에게만 맞는 일)."""
    out = []
    for f in sorted(glob.glob(os.path.join(hub, 'core', 'b', 'inbox', '*.md'))):
        t, head = _title(f)
        if not t or re.search(r'^\s*-?\s*처리:', head, re.M) or _claimed(hub, 'b-' + os.path.basename(f), now):
            continue
        m = re.search(r'^\s*-\s*할 때:\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2})', head, re.M)
        if m and datetime.fromisoformat(m.group(1).replace(' ', 'T') + ':00+09:00') > now:
            continue   # 아직 때가 아님
        api = bool(re.search(r'^\s*-\s*실행:\s*API', head, re.M))
        bonly = bool(re.search(r'^\s*-\s*실행:\s*B만', head, re.M))
        # B 일감은 허브 저장소에 올리는 일이라 저장소를 만질 수 있는 동료(클로드 B·아스트라·B 듀엣)에게만
        out.append({'t': t, 'src': 'B 일감함', 'kind': kind_of(t), 'only': ['cb'] if bonly else ['cb', 'astra', 'bd'], 'skip': api})
    T = os.path.join(hub, 'core', 'agents', 'tasks')
    done = {re.sub(r'\.(gpt|gemini|claude)(\.err)?\.(md|json)$', '', os.path.basename(f)) for f in glob.glob(os.path.join(T, 'out', '*'))}
    for f in sorted(glob.glob(os.path.join(T, 'req', '*.json'))):
        r = _load(f, {}) or {}
        rid = r.get('id') or os.path.basename(f)[:-5]
        if rid in done:
            continue
        m = re.search(r'(20\d{6})', rid)
        if m and now - datetime.strptime(m.group(1), '%Y%m%d').replace(tzinfo=KST) > timedelta(days=2):
            continue   # 오래 묵은 건 '못 끝냄'(build_state가 이미 끝 칸으로 내림) — 다시 권하지 않음
        tos = r.get('to') or []
        tos = [tos] if isinstance(tos, str) else tos
        out.append({'t': str(r.get('title') or rid), 'src': '일감 통로', 'kind': str(r.get('kind') or kind_of(str(r.get('title', '')))),
                    'only': [WHO_TO.get(x, x) for x in tos] or None, 'queued': True})
    for f in sorted(glob.glob(os.path.join(hub, 'core', 'signal', 'hq', 'inbox', '*.md'))):
        t, head = _title(f)
        if t and not re.search(r'^\s*-?\s*처리:', head, re.M):
            out.append({'t': t, 'src': '전략실 편지', 'kind': 'lead', 'only': ['ca', 'bd']})
    g = _load(os.path.join(hub, 'workroom', 'goals.json'), {}) or {}
    for x in g.get('goals') or []:
        if not x.get('done') and x.get('text'):
            out.append({'t': '목표: ' + x['text'] + (f" — {x['note']}" if x.get('note') else ''), 'src': '지금 목표', 'kind': kind_of(x['text'] + ' ' + x.get('note', ''))})
    return [x for x in out if not x.get('skip') and not PRIVATE.search(x['t'])]


def limit_of(mid, now, members):
    """한도·시각 제약 — (맡겨도 되나, 덧붙일 말)."""
    h = now.hour
    if mid == 'grok':
        return (5 <= h < 10, '그록은 아침 회차(05~10시)에 질문판으로' if not 5 <= h < 10 else '질문판(board.md)에 세 칸으로')
    if mid == 'gem':
        pol = _load(os.path.join(os.path.dirname(__file__), '..', 'agents', 'gemini_policy.json'), {}) or {}
        n = sum(1 for k, m in members.items() if k.startswith('gem') and m.get('state') == 'work')
        return (n < 2, '구독 한도 안에서(API 안 씀)' + ('' if pol.get('api') else ' · agy·채팅 통로'))
    if mid == 'muse':
        return (True, '메일 통로라 답이 몇 시간 걸림 — 급하지 않은 일만')
    if mid == 'pickle':
        return (True, '로그인 뒤 자료 모으기')
    return (True, '')


def suggest(hub, members, now=None, per=3):
    now = now or datetime.now(KST)
    ros = _load(os.path.join(hub, 'workroom', 'roster.json'), {}) or {}
    rmap = {m['id']: m for m in ros.get('members') or [] if m.get('id')}
    idle = [mid for mid, m in members.items() if m.get('state') in ('rest', 'sleep') and mid in rmap and rmap[mid].get('wake')]
    work = pending(hub, now)
    taken, rows = set(), []
    for mid in sorted(idle, key=lambda k: list(rmap).index(k)):
        ok, note = limit_of(mid, now, members)
        if not ok:
            rows.append({'who': mid, 'name': rmap[mid].get('name', mid), 'items': [], 'later': note})
            continue
        good = set(rmap[mid].get('good') or [])
        sp, sp_why = SPECIAL.get(mid, (None, ''))
        cand = []
        for i, w in enumerate(work):
            if w.get('only') and mid not in w['only']:
                continue
            if w.get('queued') and not w.get('only'):
                continue
            hit = bool(sp and re.search(sp, w['t'], re.I))
            mine = bool(w.get('queued') and mid in (w.get('only') or [])) or (w['src'] == 'B 일감함' and mid == 'cb')   # 이미 이 동료 앞으로 온 일(B 일감함은 클로드 B 몫)은 주특기와 상관없이
            if not hit and not mine and w['kind'] not in good:
                continue
            if w['src'] == '지금 목표' and i in taken:
                continue   # 큰 목표는 한 동료에게만 권함(모두에게 같은 줄이 뜨지 않게)
            score = (1 if w['src'] == '지금 목표' else 0, 0 if hit else 1, 1 if i in taken else 0, i)   # 안에서만 쓰는 차례(밖으로 안 냄)
            why = sp_why if hit else f"주특기({KO.get(w['kind'], w['kind'])})와 맞음"
            if mine:
                why = '이미 이 동료 앞으로 온 일 — 깨우면 바로'
            cand.append((score, i, w, why))
        cand.sort(key=lambda c: c[0])
        real = [c for c in cand if c[2]['src'] != '지금 목표']
        cand = real[:per] if real else cand[:1]   # 남은 일이 있으면 그것만, 없을 때만 큰 목표 하나
        items = []
        for _, i, w, why in cand:
            taken.add(i)
            items.append({'t': w['t'][:60], 'src': w['src'], 'why': why + (f' · {note}' if note else '')})
        if items:
            rows.append({'who': mid, 'name': rmap[mid].get('name', mid), 'items': items})
    rows.sort(key=lambda r: (not r['items'], all(i['src'] == '지금 목표' for i in r['items'])))   # 남은 일이 있는 동료 먼저, 큰 목표만 있는 동료는 뒤
    return {'v': 1, 'about': '쉬는 동료 × 남은 일 × 주특기 짝짓기(보기만 — 실제 배분은 클로드 A·코디네이터). 순서 코드, 점수 없음.',
            'idle': len(idle), 'left': len(work), 'rows': rows}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default=os.path.join(os.path.dirname(__file__), '..', '..'))
    a = ap.parse_args()
    hub = os.path.abspath(a.hub)
    st = _load(os.path.join(hub, 'core', 'workroom', 'state.json'), {}) or {}
    print(json.dumps(suggest(hub, st.get('members') or {}), ensure_ascii=False, indent=1))
