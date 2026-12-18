#!/usr/bin/env python3
"""새 지표 탐사 — 정량화돼 정기 발표되는 자료 중 선행 지표가 될 만한 것을 GPT·제미나이가 찾아 오게 한다.

석스님 12/9 06:35 "이런 새로운 지표들 활용은 나도 잘 몰라.. 내가 그때그때 알려줄 수 없어.. 너가 조금 더 적극적으로 찾아 …
새로운걸 발견하면 시뮬레이션 최근 1~2년 해보고 선행지표로 쓸만 하면 바로 수용해 … ai 등장으로 시대가 빠르게 바뀌고 있어서
고리타분한 지표들이 하나도 안맞아". 규칙 원본: core/projects/hq.md 공통 규칙 '새 지표 탐사', 시험 잣대 core/factors/README.md 5절(빠른 트랙).

서버(토큰 0 — 묶기·모으기는 코드, 찾기만 동료 구독 몫):
  python3 core/tools/indicator_scout.py make [--dry]      화·금 18:10 indicator-scout — 일감 둘(제미나이 조사·GPT 반대 시각) + 그록 CLI 로그인 뒤 셋째(X 업계 시각)
                                                           core/agents/tasks/req/<YYYYMMDD>-scout-<gem|gpt>.json
  python3 core/tools/indicator_scout.py collect [--check]  indicator-scout-collect — out/ 결과를 core/factors/scout/<YYYYMMDD>.json으로
                                                           (이미 풀·후보에 있는 것은 seen 표시, --check: 모을 것이 없으면 0)
읽는 곳: B 실행기 상시 일감 core/b/STANDING-지표탐사.md — 새 후보마다 최근 1~2년 선행성 시험 → 통과하면 빠른 편입(그림자 지표·카드).
B가 못 닿는 원천(census·eia·ercot·openrouter·fred·sec)이 섞인 묶음은 일감에 `- 실행: API`(서버 API 실행기, 12/15 수신기 판정).
보내지 않는 것: 키·보유 종목·비중·계좌. 표준 라이브러리만.
"""
import datetime as dt
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
REQ = os.path.join(ROOT, 'core', 'agents', 'tasks', 'req')
OUT = os.path.join(ROOT, 'core', 'agents', 'tasks', 'out')
SCOUT = os.path.join(ROOT, 'core', 'factors', 'scout')
REGISTRY = os.path.join(ROOT, 'core', 'series', 'registry.json')
CANDS = os.path.join(ROOT, 'core', 'factors', 'candidates.md')
KST = dt.timezone(dt.timedelta(hours=9))
A = sys.argv[1:]
GENERIC = {'price', 'prices', 'index', 'data', 'rate', 'spot', 'monthly', 'weekly', 'daily', 'total', 'global', 'value',
           '가격', '지수', '월별', '주간', '일별', '현물', '전체'}

FOCUS = [
    'AI 인프라 수요(데이터센터 전력·착공·임대, GPU 대여 가격, 토큰·API 사용량, 클라우드 지출)',
    '반도체·메모리(현물·계약가, 웨이퍼·기판·장비 리드타임, 대만·한국 월별 수출·매출, 재고)',
    '사이버보안(사고 공시, 악용 취약점, 보안 예산 조사)',
    '전력·에너지(지역 전력 수요, 송전 연결 대기열, 가스 발전 수요)',
    '유동성·심리(새로 생긴 고빈도 자료: 예측시장 확률, 개인 매매 흐름, 옵션 쏠림, 신용)',
    '실물 고빈도(구인 공고, 카드 결제, 물동량, 앱 내려받기·트래픽 — AI 활용 기업 매출을 앞서는 것)',
]

ASK = """너는 개인 투자자(교사, 미국 주식·AI 인프라·반도체·사이버보안 중심)의 지표 탐사원이다. AI 등장으로 시장 구조가 빨리 바뀌어
오래된 거시 지표는 잘 안 맞는다. 그래서 **최근 1~2년에 새로 의미가 생겼거나 새로 공개되기 시작한, 숫자로 정기 발표되는 자료** 중
주가·업황을 앞설 만한 것을 찾는다.

[이번 초점] {focus}
[이미 가진 것 — 다시 내지 말 것] {have}

[할 일] 새 후보를 정확히 {n}개. 조건: ① 정기 발표(일·주·월) ② 무료이거나 공개 요약으로 숫자를 얻을 수 있음 ③ 적어도 최근 1년치 과거 값을
얻을 수 있음 ④ 앞서는 이유가 설명됨. 앞선다는 근거(연구·보도·과거 사례)가 있으면 출처를 붙이고, 없으면 confidence를 낮게.
{angle}
출력: JSON 하나만.
{{"candidates": [{{"name": "짧은 이름", "what": "무엇을 재나", "publisher": "발표 기관·회사", "url": "자료 주소",
  "freq": "일|주|월", "release_lag": "관측 뒤 며칠에 공개", "history_from": "YYYY-MM", "access": "api|csv|웹 표|보도 수치",
  "free": true, "axis": "ai|semi|cyber|power|liquidity|sentiment|real", "leads": "무엇을 앞서나(예: MU 주가, SMH, 클라우드 매출)",
  "lead_guess": "몇 주·몇 달 앞서나 [추정 가능]", "why": "앞서는 이유 한 줄", "evidence": "근거 출처 이름·주소 또는 빈 칸",
  "confidence": 0-100}}]}}
"""
ANGLE = {
    'gem': '웹을 넓게 뒤져 실제로 받을 수 있는 자료 주소까지 확인하라(주소가 죽었거나 유료 벽이면 빼라).',
    'gpt': '다른 탐사원(제미나이)과 겹치지 않게 반대편에서 찾아라 — 금융권이 아직 잘 안 쓰는 산업·기술 쪽 자료, 그리고 '
           '우리 체계가 놓치기 쉬운 "꺾임을 먼저 알리는" 자료를 우선.',
    'grok': '다른 탐사원(제미나이·GPT)과 겹치지 않게 X(트위터)에서 업계 종사자·애널리스트·공급망 계정이 실제로 챙겨 보는 '
            '정기 발표 자료를 찾아라 — 후보마다 그 자료를 언급한 게시물 주소(계정·날짜) 하나와 자료 원출처 주소를 함께. 주소를 못 대면 빼라.',
}


def grok_ready():
    """서버 그록 CLI 로그인 됨(core/ops/probe_grok.json — O-hq-그록CLI). 아니면 그록 자리는 만들지 않는다(묵은 일감이 쌓이지 않게)."""
    try:
        return bool(json.load(open(os.path.join(ROOT, 'core', 'ops', 'probe_grok.json'), encoding='utf-8')).get('logged_in'))
    except Exception:
        return False


def now():
    return dt.datetime.now(KST)


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return d


def have_list():
    """풀 계열 이름 + 후보 표의 후보 이름(중복 제안 막기)."""
    names = []
    r = jload(REGISTRY, {}) or {}
    items = r if isinstance(r, list) else r.get('series', r)
    it = items.values() if isinstance(items, dict) else items
    for v in it:
        if isinstance(v, dict):
            vid = str(v.get('id', ''))
            if re.match(r'(sec|px|bar|kr|us):[A-Z0-9.]+[._]', vid):   # 종목별 계열은 빼고 지표 묶음만(프롬프트가 잘리지 않게)
                continue
            n = v.get('note') or v.get('name') or ''
            names.append(vid + ' ' + str(n)[:30])
    try:
        for line in open(CANDS, encoding='utf-8'):
            m = re.match(r'\|\s*[A-Z]+\d+\s*\|\s*([^|]+)\|', line)
            if m:
                names.append(m.group(1).strip()[:50])
    except OSError:
        pass
    return list(dict.fromkeys(names))


def make():
    t = now()
    day = t.strftime('%Y%m%d')
    # 회차마다 초점을 돌린다(화·금 → 주에 두 칸)
    k = (t.isocalendar()[1] * 2 + (0 if t.weekday() < 3 else 1)) % len(FOCUS)
    focus = FOCUS[k] + ' / ' + FOCUS[(k + 3) % len(FOCUS)]
    have = '; '.join(have_list())[:6000]
    made = []
    seats = [('gem', 'gemini', {'kind': 'research', 'model': 'orchestrator'}), ('gpt', 'gpt', {})]  # GPT 계속(12/12 석스님 GPT 유지)
    if grok_ready():  # O-hq-그록활용 ③(12/12 B): 그록 자리 — X에서 업계가 챙겨 보는 자료, 검색 도구만 허용(run.py to grok)
        seats.append(('grok', 'grok', {'grok_approve': True}))
    for who, to, extra in seats:
        rid = f'{day}-scout-{who}'
        path = os.path.join(REQ, rid + '.json')
        if os.path.exists(path) or glob.glob(os.path.join(OUT, rid + '.*')):
            continue
        req = {'id': rid, 'to': to, 'title': f'새 지표 탐사 {day} — {who}', 'want': 'json', 'timeout_min': 40,
               'use': '석스님 12/9 06:35 새 지표 적극 탐사 — 결과는 indicator_scout.py collect → B 상시 일감(1~2년 선행성 시험)',
               'prompt': ASK.format(focus=focus, have=have or '(없음)', n=6, angle=ANGLE[who])}
        req.update(extra)
        made.append(path)
        if '--dry' in A:
            print(json.dumps(req, ensure_ascii=False)[:600])
            continue
        os.makedirs(REQ, exist_ok=True)
        json.dump(req, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({'made': [os.path.basename(p) for p in made], 'focus': focus}, ensure_ascii=False))


def parse(res):
    """후보 목록, 읽을 수 없으면 None(그 출처를 처리 완료로 적지 않는다)."""
    if not isinstance(res, dict):
        return None
    if isinstance(res.get('candidates'), list):
        return res['candidates']
    r = res.get('result')
    if isinstance(r, dict):
        return r.get('candidates') if isinstance(r.get('candidates'), list) else None
    return parse_text(r)


def parse_text(s):
    if not isinstance(s, str):
        return None
    m = re.search(r'\{.*\}', s, re.S)
    try:
        c = (json.loads(m.group(0)) if m else {}).get('candidates')
        return c if isinstance(c, list) else None
    except Exception:  # noqa: BLE001
        return None


KEEP = {'name': 80, 'what': 200, 'publisher': 80, 'url': 300, 'freq': 10, 'release_lag': 40, 'history_from': 10, 'access': 20,
        'free': 0, 'axis': 20, 'leads': 120, 'lead_guess': 60, 'why': 200, 'evidence': 300, 'confidence': 0}


def clean(c):
    """허용 칸만, 한 줄로, 길이 제한. 인증 값이 붙은 주소는 버림."""
    out = {}
    for k, n in KEEP.items():
        v = c.get(k)
        if v is None:
            continue
        if n == 0:
            out[k] = v if isinstance(v, (bool, int, float)) else None
            continue
        v = ' '.join(str(v).split())[:n]
        if k in ('url', 'evidence') and re.search(r'(api[_-]?key|token|secret|serviceKey|password)=', v, re.I):
            v = ''
        out[k] = v
    return out


# B 클라우드에서 프록시 403인 원천 — 후보 주소가 여기 걸리면 일감을 처음부터 `- 실행: API`로(서버 API 실행기).
# 12/15 수신기 판정(B 결과 20261215-1830 제안 채택, B 회차 하나 절약). CHANNEL 2절과 같은 규칙.
API_ONLY = ('census.gov', 'eia.gov', 'ercot.com', 'openrouter.ai', 'fred.stlouisfed.org', 'stlouisfed.org', 'sec.gov')


def needs_api(c):
    """후보의 url·evidence에 API_ONLY 도메인이 있으면 그 도메인을 돌려줌(없으면 '')."""
    hosts = re.findall(r'https?://([^/\s)\]]+)', f'{c.get("url", "")} {c.get("evidence", "")}')
    for h in hosts:
        h = h.lower()
        for d in API_ONLY:
            if h == d or h.endswith('.' + d):
                return d
    return ''


def b_order(day, rel, fresh):
    """새 후보가 생기면 B 실행기 일감 한 장(코드가 씀, 토큰 0) — 같은 날 묶음엔 한 장만, 결과가 둘째로 와도 덧붙임.
    후보 하나라도 B가 못 닿는 원천(API_ONLY)이면 `- 실행: API` 줄을 넣어 서버 API 실행기가 바로 잡게 한다."""
    blocked = sorted({d for d in (needs_api(c) for c in fresh) if d})
    # 12/18 수신기 판정(B 결과 20261218-2145 제안 채택): B 클라우드는 탐사 원천·가격 원천 모두 프록시 403 → 늘 API
    why = ("·".join(blocked) + ' — ') if blocked else ''
    api_line = f'- 실행: API ({why}B 클라우드에서 원천·가격 프록시 403, 12/18 수신기 판정)\n'
    inbox = os.path.join(ROOT, 'core', 'b', 'inbox')
    name = f'{day}-지표탐사-시험.md'
    path = os.path.join(inbox, name)
    done = os.path.join(inbox, 'done', name)
    lines = '\n'.join(f'  - {c.get("name")} ({c.get("axis", "")}, {c.get("freq", "")}, {c.get("history_from", "")}~) — {c.get("leads", "")}'
                      for c in fresh)
    if os.path.exists(path):          # 아직 처리 안 된 일감 → 덧붙임
        if api_line:
            with open(path, encoding='utf-8') as f:
                txt = f.read()
            if '- 실행:' not in txt and '- 급함:' in txt:
                txt = txt.replace('- 급함:', api_line + '- 급함:', 1)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(txt)
        with open(path, 'a', encoding='utf-8') as f:
            f.write(f'\n## 더 온 후보 ({now().strftime("%m/%d %H:%M")})\n{lines}\n')
        return
    k = 2
    while os.path.exists(done) or os.path.exists(path):   # 처리 끝난 일감 뒤에 온 후보 → 새 일감
        name = f'{day}-지표탐사-시험-{k}.md'
        path, done = os.path.join(inbox, name), os.path.join(inbox, 'done', name)
        k += 1
    os.makedirs(inbox, exist_ok=True)
    body = f"""# 새 지표 탐사 후보 시험 — {day} (빠른 트랙)
- 보낸 곳: hq(서버 indicator-scout-collect — 코드가 씀)
- 할 때: 바로(화~토 04:20~08:45 아침 창에는 발행 파일을 건드리지 않음)
{api_line}- 급함: 다음 정기
- 상한: 웹 검색 10회(자료 주소 확인·과거 값 받기만) · 계정 B 사용량 약 6% 안 · 과거 값을 사람이 찾아야 하면 제미나이 일감으로
- 결과 둘 곳: `core/factors/scout/{day}-결과.md` + 통과한 것은 `core/factors/candidates.md` 상태 줄
- 왜: 석스님 12/9 06:35 "새로운걸 발견하면 시뮬레이션 최근 1~2년 해보고 선행지표로 쓸만 하면 바로 수용해 … 너무 오랫동안 맞아야 한다는 잣대를 높일 필요가 없어"
## 할 일
1. 후보 묶음 `{rel}`의 status '새로'만. 자료 주소가 살아 있고 무료로 최근 1년 이상 값을 받을 수 있는지 확인(안 되면 '못 받음'으로 끝).
2. 받을 수 있으면 `core/factors/README.md` 5절(빠른 트랙) 그대로 시험 — 최근 1~2년, 시차 1·4·8주(월 자료는 1·2·3개월) 사전등록, 대상은 후보 `leads`에 적힌 것과 축 대표(반도체 SMH·MU, AI NDX·빅테크, 사이버 CIBR 등).
3. 통과 → 풀 계열 등록(서버 수집 작업 한 줄, 토큰 0이 원칙) + 논리 카드·브리프 소화 카드에 그림자 지표로 + candidates.md `빠른 편입 <날짜>`. 탈락 → `표시 전용 <날짜>`와 까닭 한 줄(3개월 뒤 다시 볼 수 있게).
4. 결과 편지 한 장(`core/signal/hq/inbox/` — 받아들인 것·뺀 것·까닭).
## 이번 후보
{lines}
"""
    with open(path, 'w', encoding='utf-8') as f:
        f.write(body)


def collect():
    have = ' '.join(have_list()).lower()
    batches, added = {}, {}
    for p in sorted(glob.glob(os.path.join(OUT, '*-scout-*.json'))):
        if p.endswith('.err.json'):
            continue
        m = re.match(r'(\d{8})-scout-((?:[a-z]+-)?(?:gem|gpt|grok))\.(gemini|gpt|grok)\.json$', os.path.basename(p))  # 12/11 주제 탐사(scout-semi-gem 등)·그록 대비
        if not m:
            continue
        day, who = m.group(1), m.group(2)
        dst = os.path.join(SCOUT, day + '.json')
        if dst in batches:
            cur = batches[dst]
        elif os.path.exists(dst):
            cur = jload(dst)
            if not isinstance(cur, dict):
                print(os.path.basename(dst), '묶음 파일이 깨짐 — 덮어쓰지 않고 멈춤')
                continue
        else:
            cur = {'day': day, 'from': [], 'candidates': []}
        if who in cur['from']:
            continue
        rows = parse(jload(p))
        if rows is None:
            print(os.path.basename(p), '결과를 읽을 수 없음 — 처리 완료로 적지 않음')
            continue
        names = {str(c.get('name', '')).lower() for c in cur['candidates']}
        for c in rows:
            if not isinstance(c, dict) or not c.get('name'):
                continue
            c = clean(c)
            key = c['name'].lower()
            if key in names:          # 두 탐사원이 같은 것을 냄
                continue
            names.add(key)
            words = [w for w in re.findall(r'[a-z가-힣0-9]{3,}', key) if w not in GENERIC]
            hit = sum(1 for w in words if w in have)
            c['by'] = who
            c['seen'] = bool(words) and hit / len(words) >= 0.67
            c['status'] = '이미 있음' if c['seen'] else '새로'
            cur['candidates'].append(c)
            if not c['seen']:
                added.setdefault(dst, []).append(c)
        cur['from'].append(who)
        batches[dst] = cur
    if '--check' in A:   # 실행기 skip_if: 모을 것이 없으면 0(건너뜀), 있으면 1
        sys.exit(1 if batches else 0)
    os.makedirs(SCOUT, exist_ok=True)
    for dst, cur in batches.items():
        tmp = dst + '.tmp'
        json.dump(cur, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        os.replace(tmp, dst)
        if added.get(dst):
            b_order(cur['day'], os.path.relpath(dst, ROOT), added[dst])
    print(json.dumps({'wrote': [os.path.basename(d) for d in batches], 'new': sum(len(v) for v in added.values())},
                     ensure_ascii=False))


if __name__ == '__main__':
    cmd = A[0] if A else ''
    if cmd == 'make':
        make()
    elif cmd == 'collect':
        collect()
    else:
        print(__doc__)
        sys.exit(2)
