#!/usr/bin/env python3
"""앱에서 앱으로 자료를 보내는 길 `lane/1`. 게시판(board.py)이 '앱의 답'을 나눈다면, 여기는 답의 재료가 될 **확인된 소식과 리포트 내용**을 보낸다.
받는 앱의 답을 저절로 바꾸지 않는다. 받아서 어떻게 했는지(반영·참고·안씀)를 꼭 남긴다. 모두 비공개 장부 share/lane/ 에만 둔다.

  lane.py put  <보내는 이> --file 새것.json --ledger L      보내기. 틀에 맞지 않으면 하나도 넣지 않고 이유를 말한다
                                                            목록 대신 {"ok":…, "day":…, "items":[…]}이면 items 말고는 그날의 상태로 out/<보내는 이>.json 머리의 today에 적는다. 새것이 없는 날도 보낸다. none_against true는 반대쪽 근거를 읽고도 고르지 못한 날
  lane.py take <받는 앱> --ledger L [--on NVDA …] [--all]   아직 답하지 않은 것을 JSON으로 받는다(받은 기록이 남는다)
  lane.py used <받는 앱> <보내는 이/이름> --rev <받은 판> --did 반영|참고|안씀 --where "어느 칸" --why "한 줄" --ledger L
  lane.py table --ledger L [--write]                        앱마다 냄·받음·씀을 한 표로
  lane.py open <보내는 이/이름> --near 숫자나 낱말 --ledger L   비공개 원문에서 그 자리 앞뒤 400자만 꺼낸다(AI 없음). 원문을 통째로 다시 읽지 않게
  lane.py recheck --ledger L [--apply]                       주마다 열 건(많이 반영된 다섯, 무작위 다섯)의 숫자와 구절을 원문과 코드로 다시 맞춘다. --apply면 틀린 것을 거둔다

보내는 것 하나(put 파일은 이것의 목록)
  id    보내는 이가 정한 바뀌지 않는 이름. 내용을 고치면 같은 id로 다시 보낸다(rev가 저절로 오른다)
  about 회사 | 시장 | 업종        on 티커 목록(회사일 때 하나 이상)
  kind  소식 | 리포트 | 변화 | 기억
  line  사실과 숫자만으로 쓴 한국어 한 문장      why 이 앱들이 따져 볼 점 한 문장
  dir   좋음 | 나쁨 | 엇갈림 | 모름     sure 확인 | 보도 | 의견(증권사나 전문가의 전망)
  day   그 일이나 리포트의 날짜        seen 무엇으로 맞춰 봤나: 공시 | 회사 발표 | 정부 발표 | 당사자 발표(신용평가사 등) | 측정 기관 | 기사 원문 | 리포트 원문
        확인은 셋 중 하나: 당사자의 원문 · 직접 취재한 언론사 둘 이상 · 등록된 측정 기관이 되풀이해 재는 값. 나머지 기사는 보도
  nums  숫자 목록 [{what 무엇, v 값(수), u 단위('%'·'달러'·'백만 달러'·'배' …), period 어느 기간('2026Q4'·'FY2027'·'2027'·'2026-11'), loc (선택) 원문의 자리('p12'·'qa#3.2')}]. 숫자가 없는 일이면 []
  read  (선택) 처음 읽은 곳의 기록 {id 원문 번호, sha 원문 글 sha256 앞 16자, at 읽은 때, by 읽은 모델, ok 원문과 맞춰 봤나: 코드 | AI | 아니오}
        판(rev)을 정할 때 at과 by는 보지 않는다. ok나 loc이 바뀌면 판이 오른다. 리포트에 sha가 없거나 ok가 '아니오'면 받는 쪽에 pre(확인 전) true로 간다
  part  성장 | 이익률 | 경쟁력 | 위험 | 재무 | 수요 | 시장 | 기타      roots 서로 다른 처음 출처의 수(옮긴 방은 세지 않음)
  origins (소식) 처음 알린 곳의 이름 목록. 로이터를 인용한 기사만 있으면 ["로이터"] 하나
  src   [{name, url 또는 ref}]. ref는 비공개 원문이 있는 장부 안의 자리        open 공개 화면에 line을 그대로 실어도 되면 true(리포트와 유료 기사는 늘 false)
  topic 시장 항목만: 신용 | 금리·물가 | 고용·소비 | 기업 이익 | 수급·심리. 시장국면이 셈에 넣으려면 꼭 있어야 한다(없으면 참고로만). 시장 항목의 dir은 미국 주식시장에 좋은지 나쁜지
  house (선택) 증권사 이름 하나      due, measure (선택) 전망일 때 언제, 어느 지표의 어느 값으로 가릴지. 이미 나온 숫자면 비움
  to    (선택) 받을 앱을 좁힐 때       until (선택) 이날까지만 쓸 것      off (선택) true면 거둔다"""
import argparse
import contextlib
import datetime as dt
import glob
import gzip
import hashlib
import json
import os
import re
import sys
import tempfile
import time

try:
    import fcntl
except ImportError:                                               # 윈도(집 PC)는 msvcrt로 잠근다
    fcntl = None

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from board import HUB, KST, add, days, load, place, rows, write  # noqa: E402
from givers import GIVERS, TAKERS  # noqa: E402

RULES, KEEP, CHECK = 'lane/1', 60, 'check/6'      # CHECK는 원문을 맞추는 규칙(check.py)의 판. 옛 판으로 맞춘 소식은 보내지도 받지도 않는다
ABOUT, KIND, DIR, SURE = ('회사', '시장', '업종'), ('소식', '리포트', '변화', '기억'), ('좋음', '나쁨', '엇갈림', '모름'), ('확인', '보도', '의견')
TOPIC = ('신용', '금리·물가', '고용·소비', '기업 이익', '수급·심리')
PART = ('성장', '이익률', '경쟁력', '위험', '재무', '수요', '시장', '기타')
SEEN, DID = ('공시', '회사 발표', '정부 발표', '당사자 발표', '측정 기관', '기사 원문', '리포트 원문'), ('반영', '참고', '안씀')
TRADE = re.compile(r'(사야|팔아야|매수(하|를 권)|매도(하|를 권)|비중을? ?(늘|줄|확대|축소)|담아야|덜어 ?내|목표 ?주가)')
# 받는 앱: 어떤 것을 받나(kind, about). use는 언제 쓰나. 규칙으로만 계산하는 앱은 날마다의 답이 아니라 규칙을 새로 찾을 때 읽는다
TO = {
    'fund': dict(name='펀더멘털 저울', want={('소식', '회사')}, use='날마다'),
    'pb': dict(name='석스 콜', want={('소식', '회사')}, use='날마다'),
    'top100': dict(name='기업 TOP100', want={('리포트', '회사')}, use='날마다'),
    'regime': dict(name='시장국면', want={('리포트', '시장')}, use='날마다'),
    'stance': dict(name='대세 협의체', want={('리포트', '시장'), ('소식', '시장'), ('리포트', '업종')}, use='회의마다'),
    'ports': dict(name='추천 포트', want={('소식', '회사'), ('리포트', '회사'), ('리포트', '업종'), ('변화', '업종')}, use='회의마다'),
    'wealth': dict(name='계좌별 추천', want={(k, a) for k in KIND for a in ABOUT}, use='회의마다'),
    **{a: dict(name=GIVERS[a]['name'], want={('리포트', '업종'), ('변화', '업종'), ('리포트', '시장')}, use='규칙 찾을 때') for a in ('chart', 'ta', 'etf', 'guru', 'wind', 'criteria')},
}
FROM = ('news', 'reports', 'future', 'research', 'moves')                # 보내는 이. 새로 보낼 곳이 생기면 여기에 먼저 적는다
OWN = {'radar': '실적 원문', 'brief': '글과 리포트 원문', 'seokonomy': '글 원문과 리포트 카드', 'future': '글 원문과 리포트 카드', 'research': '리포트 원문'}      # 원문을 직접 읽어 이 길로 받지 않는 앱
EDGE = {'seokonomy': 'seoko', 'wealth': 'acct'}                       # 노선도(finance-map)에서 쓰는 이름


def home(L, *p):
    return os.path.join(place(L), 'lane', *p)


def bad(x):
    """틀에 맞지 않는 곳. 없으면 빈 목록"""
    if not isinstance(x, dict) or not re.fullmatch(r'[\w:.-]{3,80}', str(x.get('id') or '')):
        return ['id']
    if x.get('off') is True:
        return []
    out = [k for k, ok in (('about', ABOUT), ('kind', KIND), ('dir', DIR), ('sure', SURE), ('seen', SEEN), ('part', PART)) if x.get(k) not in ok]
    on, line, src = x.get('on'), str(x.get('line') or ''), x.get('src')
    out += ['on'] if not isinstance(on, list) or any(not re.fullmatch(r'[A-Z][A-Z0-9.-]{0,6}', str(t)) for t in on) or x.get('about') == '회사' and not on else []
    out += ['nums'] if not isinstance(x.get('nums'), list) or any(not isinstance(v, dict) or isinstance(v.get('v'), bool) or not isinstance(v.get('v'), (int, float)) or not all(str(v.get(k) or '').strip() for k in ('what', 'u', 'period')) for v in x['nums']) else []
    out += ['roots'] if isinstance(x.get('roots'), bool) or not isinstance(x.get('roots'), int) or x['roots'] < 1 else []
    out += ['origins'] if x.get('origins') is not None and (not isinstance(x['origins'], list) or any(not isinstance(o, str) or not o.strip() for o in x['origins'])) else []
    out += ['line'] if not 10 <= len(line) <= 300 or TRADE.search(line) else []
    out += ['why'] if not str(x.get('why') or '').strip() else []
    out += ['src'] if not isinstance(src, list) or not src or any(not isinstance(s, dict) or not s.get('name') or not (s.get('url') or s.get('ref')) for s in src) else []
    for k in ('day', 'until'):
        try:
            if k == 'day' or x.get(k):
                dt.date.fromisoformat(str(x.get(k)))
        except ValueError:
            out.append(k)
    out += ['topic'] if x.get('topic') is not None and (x['topic'] not in TOPIC or x.get('about') != '시장') else []
    out += [k for k in ('house', 'due', 'measure') if x.get(k) is not None and not (isinstance(x[k], str) and x[k].strip())]
    out += ['seen'] if x.get('kind') == '소식' and x.get('seen') == '리포트 원문' else []      # 증권사 리포트로는 소식을 확인할 수 없다
    out += ['open'] if x.get('open') and (x.get('kind') == '리포트' or x.get('seen') == '리포트 원문' or not any(isinstance(s, dict) and s.get('url') for s in src or [])) else []      # 리포트에서 나온 내용은 이름을 바꿔도 공개할 수 없다
    out += ['to'] if any(a not in TO for a in x.get('to') or []) else []
    out += ['nums.loc'] if 'nums' not in out and any(v.get('loc') is not None and not (isinstance(v['loc'], str) and 0 < len(v['loc'].strip()) <= 40) for v in x['nums']) else []
    r = x.get('read')
    out += ['read'] if r is not None and (not isinstance(r, dict) or set(r) - READ or not isinstance(r.get('id'), str) or not r['id'].strip() or r.get('ok') not in OK
                                          or r.get('sha') is not None and not re.fullmatch(r'[0-9a-f]{16}', str(r['sha'])) or any(r.get(k) is not None and not isinstance(r[k], str) for k in ('at', 'by'))) else []
    return out


READ, OK = {'id', 'sha', 'at', 'by', 'ok'}, ('코드', 'AI', '아니오')


def same(x):
    """판을 정할 때 견주는 모양. 다시 읽은 때(at)와 읽은 모델(by)만 바뀐 것으로는 판을 올리지 않는다"""
    v = {k: x.get(k) for k in (*FIELDS, 'open')}
    if isinstance(v.get('read'), dict):
        v['read'] = {k: y for k, y in v['read'].items() if k not in ('at', 'by')}
    return v


def pre(x):
    """요약이 아직 원문과 맞춰 보기 전인가. 리포트만 본다(글 소식은 check.py가 맞춘 것만 온다)"""
    r = x.get('read') or {}
    return x.get('kind') == '리포트' and (not r.get('sha') or r.get('ok') == '아니오')


FIELDS = ('about', 'on', 'kind', 'line', 'why', 'dir', 'sure', 'day', 'seen', 'part', 'nums', 'roots', 'origins', 'src', 'topic', 'house', 'due', 'measure', 'to', 'until', 'read')


WAIT = 120                                                        # 잠금을 기다리는 초. 넘으면 TimeoutError로 그 회차를 접는다(끝없이 기다리지 않게)


def padlock(L):
    """자물쇠 파일 자리. 장부가 git 저장소면 그 .git 안(커밋되지 않고, 같은 컴퓨터의 다른 계정·다른 임시 폴더에서도 같은 파일)에, 아니면 임시 폴더에 둔다"""
    real = os.path.realpath(L)
    name = 'lane-' + hashlib.sha256(real.encode()).hexdigest()[:12] + '.lock'
    return os.path.join(real, '.git', name) if os.path.isdir(os.path.join(real, '.git')) else os.path.join(tempfile.gettempdir(), name)


def padlocks(L):
    """잡을 자물쇠 파일들, 잡는 순서대로. 12/25 앞 판은 늘 임시 폴더에 두었으므로, 옛 판이 아직 도는 동안에도 같은 장부를 함께 고치지 않게 그 자리도 함께 잡는다(아스트라 반론 7).
    옛 판은 임시 폴더 하나만 잡으니 순서가 엇갈려 서로 막히는 일은 없다"""
    real = os.path.realpath(L)
    old = os.path.join(tempfile.gettempdir(), 'lane-' + hashlib.sha256(real.encode()).hexdigest()[:12] + '.lock')
    return list(dict.fromkeys([padlock(L), old]))


@contextlib.contextmanager
def lock(L, wait=None):
    """한 컴퓨터에서 같은 장부에 두 작업이 함께 적지 않게. 리눅스와 윈도 모두 WAIT초까지만 기다린다. 집 PC와 서버가 함께 도는 것은 작업표가 막는다(파일 잠금은 컴퓨터를 넘지 못한다)"""
    sec = WAIT if wait is None else wait
    end = time.monotonic() + sec
    with contextlib.ExitStack() as st:
        for p in padlocks(L):
            st.enter_context(_one(p, end, sec))
        yield


@contextlib.contextmanager
def _one(path, end, sec):
    with open(path, 'a+') as f:
        if fcntl:
            get, free = (lambda: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)), (lambda: fcntl.flock(f, fcntl.LOCK_UN))
        else:
            import msvcrt

            def get():
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)

            def free():
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        while True:
            try:
                get()
                break
            except OSError:
                if time.monotonic() >= end:
                    raise TimeoutError(f'장부 잠금을 {sec}초 기다려도 풀리지 않음') from None
                time.sleep(.5)
        try:
            yield
        finally:
            free()


SAME = ('on', 'line', 'why', 'dir', 'nums', 'part', 'sure', 'seen', 'src', 'open', 'roots', 'origins')


def held(c, s):
    """이 이야기에 쓸 수 있는 원문 확인 기록. 지금 판의 것만 쓰되, 확인된 악재는 새 판을 맞출 때까지 앞 판을 둔다(새 글이 붙었다고 사라지지 않게). 취소·부인이거나 원문에 없다고 나오면 없다"""
    if not c or s.get('cancel') or s.get('out') or c.get('ok') is False:
        return None
    if c.get('ok') is True and c.get('rev') == s.get('rev'):
        return c
    old = c.get('prev') if c.get('rev') == s.get('rev') else c if c.get('ok') is True else c.get('prev')
    return old if old and old.get('ok') is True and (old['sure'], old['dir']) == ('확인', '나쁨') else None


def facts(L):
    """원문과 맞춘 기록과 지금의 소식 묶음. 잠금 안에서 한 번만 읽어 여러 건에 같이 쓴다"""
    return load(place(L), 'check.json') or {}, {s['id']: s for s in (load(place(L), 'news.json') or {}).get('stories') or []}


def matched(L, frm, x, have=None):
    """글에서 나온 소식은 모두 원문과 맞춘 기록(check.json)에 같은 문장과 등급으로 있어야 한다. 다른 곳은 리포트가 아니면 확인됐다거나 공개해도 된다고 적을 수 없다. have는 facts()로 미리 읽은 것"""
    if x.get('off'):
        return True
    if frm != 'news':
        return x.get('kind') == '리포트' or x.get('sure') != '확인' and not x.get('open')
    if x.get('kind') != '소식':
        return False
    i, (d, live) = x['id'].removeprefix('news:'), have or facts(L)
    c, s = (d.get('items') or {}).get(i) or {}, live.get(i)
    c = held(c, s or {'rev': c.get('rev')}) or {}                  # 그사이 취소됐거나 새 판이 왔으면 막는다. 한 달이 지나 지워진 것은 그대로 쓴다
    return d.get('rules') == CHECK and c.get('ok') is True and all(c.get(k) == x.get(k) for k in SAME)


def put(L, frm, new, now, today=None):
    with lock(L):
        return _put(L, frm, new, now, today)


def _put(L, frm, new, now, today):
    """(넣은 수, 고친 수). 하나라도 틀리면 아무것도 넣지 않는다"""
    if frm not in FROM:
        raise ValueError(f"보내는 이 이름: {', '.join(FROM)}")
    have = facts(L) if frm == 'news' else None
    wrong = [f"{(x or {}).get('id') if isinstance(x, dict) else x}: {', '.join(b)}" for x in new if (b := bad(x) or ([] if matched(L, frm, x, have) else ['원문과 맞춘 기록 없음']))]
    ids = [x['id'] for x in new if isinstance(x, dict) and x.get('id')]
    if wrong or len(ids) != len(set(ids)):
        raise ValueError(' / '.join(wrong) or '같은 id가 두 번')
    p = home(L, 'out', f'{frm}.json')
    d = load(p) or {'rules': RULES, 'from': frm, 'seq': 0, 'items': []}
    old, fresh, fixed = {x['id']: x for x in d['items']}, 0, 0
    last = {**(d.get('last') or {}), **{i: x['rev'] for i, x in old.items()}}      # 오래돼 지운 것도 판 번호는 이어 간다. 1부터 다시 세면 받는 앱이 이미 답한 것으로 안다
    for x in new:
        o = old.get(x['id'])
        if x.get('off'):
            if o and not o.get('off'):
                d['seq'], fixed = d['seq'] + 1, fixed + 1
                old[x['id']] = {**o, 'off': True, 'n': d['seq'], 'rev': o['rev'] + 1, 'at': now}
            continue
        v = {**{k: x[k] for k in FIELDS if x.get(k) is not None}, 'open': x.get('open') is True}
        if o and not o.get('off') and same(o) == same(v):
            if o.get('read') != v.get('read'):
                o['read'] = v['read']                                  # 다시 읽은 때만 적어 두고 판은 그대로
            continue
        d['seq'] += 1
        fresh, fixed = fresh + (not o), fixed + bool(o)
        old[x['id']] = {'id': x['id'], 'n': d['seq'], 'rev': last.get(x['id'], 0) + 1, 'at': now, **v}
    last.update({i: x['rev'] for i, x in old.items()})
    d.update(made=now, today=today, last=last, items=sorted((x for x in old.values() if days(x['at'][:10], now[:10]) <= KEEP), key=lambda x: x['n']))
    write(p, d)
    return fresh, fixed


def items(L):
    out = []
    for p in sorted(glob.glob(home(L, 'out', '*.json'))):
        d = load(p) or {}
        out += [{**x, 'from': d['from']} for x in d.get('items') or []]
    return out


def fits(app, x):
    if x.get('to') and app not in x['to']:
        return False
    return (x['kind'], x['about']) in TO[app]['want']


def log(L, app, what):
    """그 앱이 마지막으로 받거나 답한 판"""
    out = {}
    for r in rows(home(L, what, f'{app}.jsonl')):                    # 앱마다 따로 적는다. 서버와 여러 세션이 함께 적어도 부딪치지 않는다
        out.update(r['ids'] if what == 'took' else {f"{r['from']}/{r['id']}": r['rev']})
    return out


def take(L, app, now, on=(), every=False):
    with lock(L):
        return _take(L, app, now, on, every)


def _take(L, app, now, on, every):
    """아직 답하지 않은 것. 받았던 것을 거두거나 받을 앱에서 빼면 off로 한 번 알려 준다"""
    took, used, out, have = log(L, app, 'took'), log(L, app, 'used'), [], facts(L)
    for x in items(L):
        k = f"{x['from']}/{x['id']}"
        if x.get('off') or not fits(app, x):                      # 거둔 것은 기한이나 --on과 상관없이 받았던 앱에 알린다
            if (k in took or k in used) and used.get(k, 0) < x['rev']:
                out.append({**{f: x.get(f) for f in ('id', 'from', 'n', 'rev', 'on', 'at')}, 'off': True})
            continue
        if on and not set(on) & set(x['on']) or not every and (used.get(k, 0) >= x['rev'] or x.get('until') and x['until'] < now[:10]):
            continue
        if not matched(L, x['from'], x, have):                          # 보낸 뒤 취소됐거나 다시 맞추는 중. 다음 회차에 거두거나 새 판이 온다
            continue
        out.append({**x, 'pre': True} if pre(x) else x)
    new = {f"{x['from']}/{x['id']}": x['rev'] for x in out if took.get(f"{x['from']}/{x['id']}") != x['rev']}
    add(home(L, 'took', f'{app}.jsonl'), {'at': now, 'app': app, 'n': len(out), 'ids': new})
    return out


def use(L, app, name, rev, did, where, why, now):
    with lock(L):
        return _use(L, app, name, rev, did, where, why, now)


def _use(L, app, name, rev, did, where, why, now):
    """받은 판(rev)에만 답한다. 그사이 새 판이 왔으면 그것은 다음에 다시 온다"""
    hit = [x for x in items(L) if name in (x['id'], f"{x['from']}/{x['id']}")]
    if len(hit) > 1:
        raise ValueError(f"같은 이름이 둘입니다. '보내는 이/이름'으로 적습니다: {', '.join(x['from'] for x in hit)}")
    x = hit[0] if hit else None
    if app not in TO or did not in DID or not x or not (why or '').strip() or did == '반영' and not (where or '').strip():
        raise ValueError('앱·이름·did를 확인하고, 반영이면 where를, 늘 why를 적습니다')
    k = f"{x['from']}/{x['id']}"
    if type(rev) is not int or log(L, app, 'took').get(k) != rev:
        raise ValueError('마지막으로 받은 판(rev)이 아닙니다. take로 다시 받아 그 rev를 적습니다')
    last = next((r for r in reversed(rows(home(L, 'used', f'{app}.jsonl'))) if (r['from'], r['id']) == (x['from'], x['id'])), {})
    if (last.get('rev'), last.get('did'), last.get('where'), last.get('why')) == (rev, did, where, why):
        return                                                     # 같은 답을 두 번 적지 않는다. 답을 고치면 새 줄로 남고 마지막 것을 센다
    add(home(L, 'used', f'{app}.jsonl'), {'at': now, 'app': app, 'from': x['from'], 'id': x['id'], 'rev': rev, 'did': did, 'where': where, 'why': why})


def table(L, hub, now):
    """앱마다: 게시판에 낸 것, 이 길로 온 것, 받은 것, 답한 것, 노선도에서 끊긴 길. 빈 곳은 gap에 말로 적는다"""
    b, m, xs, out = load(hub, 'core/share/board.json') or {}, load(L, 'finance-map/map.json') or {}, items(L), []
    apps = [*GIVERS, *(a for a in TO if a not in GIVERS)]
    for a in apps:
        g, name, gap = (b.get('apps') or {}).get(a), (GIVERS.get(a) or TO.get(a) or TAKERS[a])['name'], []
        if a == 'research':
            g = (load(L, 'share/board.json') or {}).get('apps', {}).get(a)
        if a in GIVERS and (not g or g['state'] != '정상'):
            gap.append('내는 것이 멈춤')
        r = {'app': a, 'name': name, 'gives': (g or {}).get('n'), 'state': (g or {}).get('state')}
        if a in TO:
            mine = [x for x in xs if fits(a, x) and not x.get('off') and not (x.get('until') and x['until'] < now[:10])]
            took, used = log(L, a, 'took'), log(L, a, 'used')
            key = lambda x: f"{x['from']}/{x['id']}"  # noqa: E731
            did = {(u['from'], u['id']): u['did'] for u in rows(home(L, 'used', f'{a}.jsonl'))}
            r.update(use=TO[a]['use'], came=len(mine), took=sum(took.get(key(x), 0) >= x['rev'] or used.get(key(x), 0) >= x['rev'] for x in mine), used=sum(used.get(key(x), 0) >= x['rev'] for x in mine),
                     put=sum(did.get((x['from'], x['id'])) == '반영' and used.get(key(x), 0) >= x['rev'] for x in mine))
            wait = [x for x in mine if used.get(key(x), 0) < x['rev'] and days(x['at'][:10], now[:10]) > (8 if TO[a]['use'] != '날마다' else 2)]
            gap += ['보내 온 것이 없음'] if not mine else ['한 번도 받지 않음'] if not took else []
            gap += [f'받고 답하지 않은 것 {len(wait)}건'] if wait else []
        else:
            r['own'] = OWN.get(a)
        cut = [e for e in m.get('edges') or [] if e.get('r') == '끊김' and e['t'] == EDGE.get(a, a)]
        gap += [f"노선도에서 끊김: {e['w']}" for e in cut]
        out.append({**r, 'gap': gap})
    return {'rules': RULES, 'made': now, 'about': '앱마다 낸 것, 이 길로 온 것(came), 받은 것(took), 답한 것(used), 그 가운데 반영한 것(put)', 'ok': not any(r['gap'] for r in out), 'apps': out}


TEXT = ('reports/deep/src', 'reports/cards/src')                # 리포트 원문 글이 있는 장부 자리. 이름은 카드 번호.txt.gz
NEAR = 400


def source(L, x):
    """그 항목의 비공개 원문 글. 없으면 None(글 소식처럼 주소만 있는 것)"""
    names = [(x.get('read') or {}).get('id')] + [os.path.basename(s['ref']).split('.')[0] for s in x.get('src') or [] if isinstance(s, dict) and s.get('ref')]
    refs = [s['ref'] for s in x.get('src') or [] if isinstance(s, dict) and str(s.get('ref') or '').endswith(('.txt', '.txt.gz'))]
    root = os.path.realpath(L)
    for r in refs + [f'{d}/{n}.txt.gz' for n in names if n and re.fullmatch(r"[\w.-]{1,80}", n) for d in TEXT]:
        p = os.path.realpath(os.path.join(L, r))
        if p.startswith(root + os.sep) and os.path.isfile(p):
            with (gzip.open(p, 'rt', encoding='utf-8') if p.endswith('.gz') else open(p, encoding='utf-8')) as f:
                return f.read()
    return None


def forms(w):
    """숫자 하나가 글에 적힐 수 있는 모양들(120 → 120, 120.0, 1,200 …). 낱말이면 그대로"""
    try:
        v = float(str(w).replace(',', ''))
    except ValueError:
        return [str(w)]
    out = {f'{v:,.0f}', f'{v:.0f}'} if v == int(v) else set()
    out |= {f'{v:,.1f}', f'{v:.1f}', f'{v:,.2f}', f'{v:.2f}'} if v != int(v) or abs(v) < 1000 else set()
    out = {o for o in out if float(o.replace(',', '')) == v}
    return sorted(out, key=len, reverse=True)


def spots(t, w):
    """w가 나오는 자리(글자 위치). 숫자는 앞뒤가 다른 숫자에 붙지 않은 곳만"""
    hit = set()
    for f in forms(w):
        pat = re.escape(f) if not re.fullmatch(r'[\d.,]+', f) else r'(?<![\d.,])' + re.escape(f) + r'(?![\d]|[.,]\d)'
        hit |= {m.start() for m in re.finditer(pat, t)}
    return sorted(hit)


def page_of(t, i):
    return len(re.findall(r'\[p \d+\]', t[:i + 1])) or None


def loc_span(t, loc):
    """loc('p12')이 가리키는 글 범위. 모르는 모양이면 None"""
    m = re.fullmatch(r'p\.? ?(\d+)', str(loc or '').strip())
    if not m:
        return None
    a = t.find(f'[p {m.group(1)}]')
    if a < 0:
        return None
    b = t.find('[p ', a + 3)
    return a, b if b > 0 else len(t)


def peek(L, name, near):
    """open: 원문에서 near가 나오는 자리 앞뒤 400자. 한 곳이면 글을, 여러 곳이면 자리만 돌려준다"""
    hit = [x for x in items(L) if name in (x['id'], f"{x['from']}/{x['id']}")]
    if len(hit) != 1:
        raise ValueError('그런 이름이 없습니다' if not hit else '같은 이름이 둘입니다. \'보내는 이/이름\'으로 적습니다')
    x, t = hit[0], None
    t = source(L, x)
    if t is None:
        return {'name': name, 'text': None, 'why': '장부에 원문 글이 없습니다. src의 주소를 엽니다', 'src': x.get('src')}
    sha = hashlib.sha256(t.encode('utf-8')).hexdigest()[:16]
    want = (x.get('read') or {}).get('sha')
    at = spots(t, near)
    locs = [v.get('loc') for v in x.get('nums') or [] if v.get('loc') and (str(near) in forms(v.get('v')) or str(near) in str(v.get('what')))]
    for lc in locs:                                                   # loc이 있으면 그 자리 안의 것을 먼저 본다
        sp = loc_span(t, lc)
        inside = [i for i in at if sp and sp[0] <= i < sp[1]]
        if inside:
            at = inside
            break
    out = {'name': name, 'sha': sha, 'changed': bool(want and want != sha), 'n': len(at)}
    if len(at) == 1:
        i = at[0]
        out.update(page=page_of(t, i), text=t[max(0, i - NEAR):i + NEAR])
    else:
        out.update(at=[{'i': i, 'page': page_of(t, i)} for i in at], text=None, why='한 곳도 없습니다' if not at else '여러 곳에 있습니다. loc을 적거나 낱말을 더 길게 줍니다')
    return out


def check_one(t, x):
    """숫자마다 원문에 있나, loc이 있으면 그 쪽 안에 있나. (맞음 여부, 틀린 것)"""
    bad_ = []
    for v in x.get('nums') or []:
        at = spots(t, v.get('v'))
        sp = loc_span(t, v.get('loc'))
        if not at or sp and not any(sp[0] <= i < sp[1] for i in at):
            bad_.append({'what': v.get('what'), 'v': v.get('v'), 'loc': v.get('loc'), 'why': '원문에 없음' if not at else 'loc 쪽에 없음'})
    return not bad_, bad_


def recheck(L, now, apply=False, k=5):
    """주마다 열 건: 반영이 많은 다섯과 무작위 다섯(요약이 없는 것도 넣는다). AI는 부르지 않는다"""
    import random
    live = [x for x in items(L) if not x.get('off')]
    put_n = {}
    for p in glob.glob(home(L, 'used', '*.jsonl')):
        last = {}
        for r in rows(p):
            last[(r['from'], r['id'])] = r['did']
        for key_, did in last.items():
            put_n[key_] = put_n.get(key_, 0) + (did == '반영')
    top = sorted((x for x in live if put_n.get((x['from'], x['id']))), key=lambda x: (-put_n[(x['from'], x['id'])], x['n']))[:k]
    rest = [x for x in live if x not in top]
    week = dt.date.fromisoformat(now[:10]).isocalendar()
    pick = top + random.Random(f'{week[0]}-{week[1]}').sample(rest, min(k, len(rest)))
    out, gone = [], {}
    for x in pick:
        t = source(L, x)
        r = {'from': x['from'], 'id': x['id'], 'rev': x['rev'], 'why': '많이 반영' if x in top else '무작위', 'read': bool((x.get('read') or {}).get('sha'))}
        if t is None:
            r['res'] = '원문 없음'
        else:
            sha, want = hashlib.sha256(t.encode('utf-8')).hexdigest()[:16], (x.get('read') or {}).get('sha')
            ok, wrong = check_one(t, x)
            r.update(res='맞음' if ok else '틀림', wrong=wrong, changed=bool(want and want != sha))
            if not ok:
                gone.setdefault(x['from'], []).append({'id': x['id'], 'off': True})
        out.append(r)
    if apply:
        for frm, offs in gone.items():
            put(L, frm, offs, now, (load(home(L, 'out', f'{frm}.json')) or {}).get('today'))      # 거두기만 한다. 그날의 상태(today)는 보낸 이가 적은 대로 둔다
    d = {'rules': RULES, 'made': now, 'week': f'{week[0]}-W{week[1]:02d}', 'applied': apply, 'n': len(out), 'wrong': sum(r['res'] == '틀림' for r in out), 'items': out}
    write(home(L, 'recheck', f"{d['week']}.json"), d)
    return d


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('do', choices=['put', 'take', 'used', 'table', 'open', 'recheck'])
    a.add_argument('who', nargs='?')
    a.add_argument('name', nargs='?')
    a.add_argument('--ledger', required=True)
    for k in ('file', 'did', 'where', 'why', 'hub', 'now', 'near'):
        a.add_argument(f'--{k}')
    a.add_argument('--rev', type=int)
    a.add_argument('--on', nargs='*', default=[])
    a.add_argument('--all', action='store_true')
    a.add_argument('--write', action='store_true')
    a.add_argument('--apply', action='store_true')
    x = a.parse_args()
    now = x.now or dt.datetime.now(KST).isoformat(timespec='seconds')
    if x.do in ('take', 'used') and x.who not in TO:
        raise SystemExit(f"받는 앱 이름: {', '.join(TO)}")
    try:
        if x.do == 'put':
            if not x.who or not x.file:
                raise SystemExit('put <보내는 이> --file 파일')
            d = load(x.file)
            today = {k: v for k, v in d.items() if k != 'items'} if isinstance(d, dict) else None
            d = d.get('items') if isinstance(d, dict) else d
            if not isinstance(d, list):
                raise SystemExit('파일은 목록이거나 items가 있는 묶음이어야 합니다')
            print('새로 {}건, 고친 것 {}건'.format(*put(x.ledger, x.who, d, now, today)))
        elif x.do == 'take':
            print(json.dumps(take(x.ledger, x.who, now, x.on, x.all), ensure_ascii=False, indent=1))
        elif x.do == 'used':
            use(x.ledger, x.who, x.name, x.rev, x.did, x.where, x.why, now)
        elif x.do == 'open':
            if not x.who or not x.near:
                raise SystemExit('open <보내는 이/이름> --near 숫자나 낱말')
            print(json.dumps(peek(x.ledger, x.who, x.near), ensure_ascii=False, indent=1))
        elif x.do == 'recheck':
            d = recheck(x.ledger, now, x.apply)
            print(f"{d['week']} {d['n']}건 중 틀림 {d['wrong']}건" + (' (거둠)' if x.apply and d['wrong'] else ''))
        else:
            d = table(x.ledger, x.hub or HUB, now)
            if x.write:
                write(home(x.ledger, 'table.json'), d)
            for r in d['apps']:
                print(f"{r['name']} | 냄 {r['gives'] if r['gives'] is not None else '-'} | " + (f"옴 {r['came']} 받음 {r['took']} 답함 {r['used']} 반영 {r['put']} ({r['use']})" if 'came' in r else f"{r['own'] or '받는 길 없음'} 직접 읽음") + (' | ' + ' · '.join(r['gap']) if r['gap'] else ''))
    except ValueError as e:
        raise SystemExit(f'넣지 않았습니다. {e}')


if __name__ == '__main__':
    main()
