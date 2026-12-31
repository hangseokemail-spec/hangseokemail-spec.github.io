#!/usr/bin/env python3
"""석스 브리프 잠금 (서버 작업 brief-precheck 08:05·08:12 / brief-lock 08:20, 2026-12-07 C 서버).

판정표(core/council/2026-12-05-two-papers/runbook/RUNBOOK.md 1절) 2·3·7·10번대로:
  대기판   core/brief/hold/<날짜>/front.json · brief.json   (예약 셋이 씀)
  검사 결과 core/brief/check/<날짜>.json(마지막) · check/<날짜>-<HHMM>.json
  잠근 판  core/brief/locked/<날짜>.json                     (08:20, release.py가 08:27에 공개)
  공개 판  core/brief/editions/<날짜>.json                   (수정판만 여기서 바로 고침)

    python3 core/brief/tools/lock.py --pre  [--date D] [--src 파일|폴더]   검사만(통과 0 · 고칠 것 1)
    python3 core/brief/tools/lock.py --lock [--date D] [--src 파일|폴더]   합침·숫자 끼움·예측 등록 → locked/
    python3 core/brief/tools/lock.py --revise [--date D] --src 파일 [--why 이유]   공개 판 수정판('수정판 HH:MM')
    python3 core/brief/tools/lock.py --revise --midday [--date D] --src … --why …   낮 개정판(결정 15번 — 13:00 KST 전·하루 1번, 화면 '개정판 HH:MM')
    python3 core/brief/tools/lock.py --lock --deadline [--date D]   마감 잠금(석스님 12/7 20:15·21:05 — 창간호 12:00): 손 숫자·못 채운
        사실 줄은 '[숫자 빠짐]'으로 바꾸고, 판단이 없으면 코드판, 빈 칸은 '빠짐'으로 둔 채 잠근다. front 대기판이 아예 없어도
        코드 칸(숫자 띠·일정)만 든 front(_missing:true)로 잠근다 — 마감 잠금은 막는 검사 없이 반드시 잠금(옛 판으로 돌아가지 않음)
    공통: --out 폴더(쓰는 뿌리를 바꿈 — 시험용), --now 2026-12-08T08:20 (시각 고정 — 시험용)
    --weekly 를 붙이면 석코노미(core/brief/tools/weekly.py의 --pre·--lock) — 브리프 쪽 코드와 따로

--src 는 시험 판(core/brief/sample/<날짜>.json — front·brief를 한 파일에 담은 것) 또는 front.json·brief.json이 든 폴더.
숫자는 쓰는 글에 ⟦series|measure|fmt⟧ 토큰으로만 — 사실 칸에 토큰 아닌 숫자(%·$·bp·억·조 …)가 있으면 '손 숫자'로 막는다.
코드는 판단 문장을 쓰지 않는다(15절): 판단(brief)이 끝내 없으면 빈 국면 칸만 싣고 by '코드판'·brief.fallback='판단 빠짐'.
계약 2판(2026-12-09, 석스님 12/8 '모델 셋 폐지'): 노출(exposure)·todo는 없음 — 옛 대기판에 남아 있으면 잠글 때 걷어 내고 경고만.
--pre 는 fred 계열(DGS2·DFF·DGS10)이 판 기준일 전날까지 장부에 없으면 경고하고 서버 feed-macro를 한 번 더 깨운다(12/8 판 asof 12/4·장부 12/3).
검사 함수는 core/brief/tools/checks.py(B)가 있으면 그것을, 숫자 끼우기는 core/brief/numfill.py(B)가 있으면 그것을 쓴다.
12/12 14:50 석스님(계약 맨 위 상자·3-1절): 12/15 판부터 겉봉에 "layout": 2(balance.json {"layout": 1}이면 그날 옛 화면), 잠근 판 nums를
checks.run에 넘겨 핫이슈 격자 큰 숫자 방향(dir) 부호까지 본다. 축 밖 최소 3건 줄은 12/15 판부터 쓰지 않는다(12/12 12:09 결정, checks·rules와 같게).
"""
import datetime as dt
import glob
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
A = sys.argv[1:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet4 as SHEET4  # noqa: E402 — 순위판(layout 4) 원고 칸
import sheet3 as SHEET3  # noqa: E402 — 새 첫 장(layout 3) 원고 칸
import edrules as EDR  # noqa: E402 — 판 날짜별 유효 규칙 한 곳(core/brief/rules_by_date.json, 12/13 GPT 검토 6번)


def arg(name, d=None):
    return A[A.index(name) + 1] if name in A and A.index(name) + 1 < len(A) else d


NOW = dt.datetime.fromisoformat(arg('--now')).replace(tzinfo=KST) if arg('--now') else dt.datetime.now(KST)
OUT = os.path.abspath(arg('--out')) if arg('--out') else ROOT
BRIEF = os.path.join(OUT, 'core', 'brief')


def _today():
    """계약 12절: today.py의 date·asof·rehearsal·write_root·publish를 그대로 따른다."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import today as T  # noqa: E402
        d = dt.date.fromisoformat(arg('--date')) if arg('--date') else None
        out, _ = T.judge(NOW, d, 'brief')
        return out
    except Exception as e:  # noqa: BLE001
        print(f'[알림] today.py 못 읽음 — 오늘 날짜로: {type(e).__name__}: {e}'[:200])
        ed = arg('--date') or NOW.date().isoformat()
        return {'date': ed, 'publish': True, 'rehearsal': False, 'asof': None, 'write_root': f'core/brief/hold/{ed}/'}


TD = _today()
ED = TD['date']
REH = bool(TD.get('rehearsal'))
WR = TD.get('write_root') or f'core/brief/hold/{ED}/'
if not REH and WR.rstrip('/').endswith('hold'):
    WR = WR.rstrip('/') + f'/{ED}/'
# 시험 모드: 잠근 판·공개 판 사본은 rehearsal/<판>/ 안(공개·outcomes·deviation 안 건드림)
LOCKED = os.path.join(OUT, WR, 'locked.json') if REH else os.path.join(BRIEF, 'locked', f'{ED}.json')
EDITION = os.path.join(OUT, WR, 'edition.json') if REH else os.path.join(BRIEF, 'editions', f'{ED}.json')

TOK = re.compile(r'⟦[^⟧]*⟧')            # 쓰는 글의 숫자 토큰
FILLED = re.compile(r'\{\{\s*n\d+\s*\}\}')  # 잠근 뒤 토큰
# 토큰 아닌 숫자: 단위가 붙은 수(날짜·호수·차례 제외)
BARE = re.compile(r'(?<![\w.⟦{])[-+−]?\d[\d,]*(?:\.\d+)?\s*(?:%p?|퍼센트|bp|배|억|조|만\s*달러|달러|원|엔|위안|포인트|pt)(?![가-힣A-Za-z])'
                  r'|[$€£₩]\s?\d[\d,]*(?:\.\d+)?')
PROCESS_WORDS = ('Opus', 'Fable', '협의체')  # 독자 글에 만든 과정 낱말 금지(11/27 규칙) — 막음
SOFT_WORDS = ('분석가', '편집장', '기자 ')  # '파월 의장'·'FOMC 위원'은 시장 낱말이라 빼고, 이 셋은 경고만
GUIDE_WORDS = ('준비 중', '곧 공개', '안내:', '잠시 후')  # 15절 '안내 문구 쓰지 않음'
BY_OK = ('의장', '편집장 대체', '코드판', '규칙값')  # '규칙값'은 12/8 이전 옛 판 읽기용(새 판은 '코드판')
GONE_KEYS = ('exposure', 'todo')  # 12/8 모델 셋 폐지 — 잠글 때 걷어 냄
FRED_FRESH = ('DGS2', 'DFF', 'DGS10')
WAIT_BRIEF = {'2026-12-08': '12:00'}  # 판단을 마감까지 기다리는 날(창간호) — 그 밖의 날은 08:20에 판단이 없으면 바로 코드판


def P(*a):
    return os.path.join(ROOT, *a)


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    json.dump(obj, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def mod(*cands):
    """B가 내보낸 모듈이 있으면 읽는다(없으면 None)."""
    for rel in cands:
        p = P(*rel.split('/'))
        if os.path.exists(p):
            try:
                spec = importlib.util.spec_from_file_location(os.path.splitext(os.path.basename(p))[0] + '_b', p)
                m = importlib.util.module_from_spec(spec)
                sys.path.insert(0, os.path.dirname(p))
                spec.loader.exec_module(m)
                return m
            except Exception as e:  # noqa: BLE001
                print(f'[알림] {rel} 읽기 실패 — 최소 검사로: {type(e).__name__}: {e}'[:300])
    return None


CHECKS = mod('core/brief/tools/checks.py')
SRC_ASOF = None  # 시험 판(--src, sample:true)의 asof — load_src가 채움
SRC_SAMPLE = False
NUMFILL = mod('core/brief/numfill.py', 'core/brief/tools/numfill.py')
PREDICT = mod('core/brief/predict.py', 'core/brief/tools/predict.py')
PRED_CAP = 5  # 하루 예측 상한(O-hq-점선면 6)
VOICE = mod('core/polish/voice.py')  # 말투 막음(12/27 석스님 "매번 똑같게 하지 말고") — --pre는 끝 코드 1, 잠금은 VOICE_BLOCK_UNTIL 전까지 막음
MUST = mod('core/polish/must.py')  # 윤문팀 필수 확인표
VOICE_BLOCK_UNTIL = dt.time(8, 25)  # 08:20·08:23 시도는 막고 08:26부터는 마감이 먼저 — 남은 것은 checks.voice에 적고 polish_round.py late가 고친 판으로 올린다
WLINT = mod('core/tools/write_lint.py')  # 글 기준 금지어(core/WRITING.md 1-1·2절 — 12/9 제미나이 검토 5②)


# ───────────── 읽기 ─────────────
def load_cards():
    """⟦card:…⟧용 카드: --cards 파일들 > 시험 판 옆 cards-<판>.json > seoks-ledger digest/day/<판>/am·pm.json(--ledger 또는 LEDGER_DIR)."""
    paths = []
    if arg('--cards'):
        paths += [x for x in arg('--cards').split(',') if x]
    src = arg('--src')
    if src:
        sp = src if os.path.isabs(src) else P(src)
        paths.append(os.path.join(os.path.dirname(sp) if os.path.isfile(sp) else sp, f'cards-{ED}.json'))
    led = arg('--ledger') or os.environ.get('LEDGER_DIR')
    if led:
        if REH or 'rehearsal' in str(src or ''):  # 시험 모드 소화물은 digest/rehearsal/<판>/ (RUN-front 0절 — 없으면 day/). --date를 주면 REH가 꺼지므로 --src로도 판정
            paths += [os.path.join(led, 'digest', 'rehearsal', ED, f'{x}.json') for x in ('am', 'pm')]
        # 12/23 의미 쓰기: slate가 지난 며칠 카드도 자리에 넣는다('선점 구제') — 지난 5일 카드를 앞에 둔다(같은 id면 뒤의 오늘 카드가 이긴다)
        try:
            d0 = dt.date.fromisoformat(str(ED)[:10])
            paths[0:0] = [os.path.join(led, 'digest', 'day', (d0 - dt.timedelta(days=n)).isoformat(), f'{x}.json') for n in range(5, 0, -1) for x in ('am', 'pm')]
        except ValueError:
            pass
        paths += [os.path.join(led, 'digest', 'day', ED, f'{x}.json') for x in ('am', 'pm')]
    paths.append(os.path.join(ROOT, 'core', 'brief', 'asks', f'{ED}.json'))   # 석스님 지정 꼭지 카드(숫자 전부 — 소화 장부는 3개까지만 남김)라 맨 뒤(같은 id면 이긴다)
    out = []
    for p_ in paths:
        d = jload(p_ if os.path.isabs(p_) else P(p_))
        if isinstance(d, dict):
            d = d.get('cards') or []
        if isinstance(d, list):
            out += [c for c in d if isinstance(c, dict)]
    return out


CARDS = None


def cards():
    global CARDS
    if CARDS is None:
        CARDS = load_cards()
    return CARDS

def load_src():
    """(front, brief, 어디서) — --src가 없으면 대기판."""
    src = arg('--src')
    if src:
        sp = src if os.path.isabs(src) else P(src)
        if os.path.isdir(sp):
            return jload(os.path.join(sp, 'front.json')), jload(os.path.join(sp, 'brief.json')), os.path.relpath(sp, ROOT)
        d = jload(sp)
        if d is None:
            return None, None, src
        global SRC_ASOF
        global SRC_SAMPLE
        if d.get('sample') or d.get('rehearsal'):
            SRC_ASOF = d.get('asof')
            SRC_SAMPLE = True
        if 'front' in d or 'brief' in d:
            return d.get('front'), d.get('brief'), os.path.relpath(sp, ROOT)
        return d, (d.get('regime') or d.get('exposure')) and d, os.path.relpath(sp, ROOT)  # 한 덩어리 판
    hd = os.path.join(ROOT, WR)
    return jload(os.path.join(hd, 'front.json')), jload(os.path.join(hd, 'brief.json')), os.path.relpath(hd, ROOT)


def texts(o, path=''):
    """(경로, 글) 모두."""
    if isinstance(o, str):
        yield path, o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from texts(v, f'{path}.{k}' if path else k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from texts(v, f'{path}[{i}]')


def bare_numbers(t):
    if NUMFILL and hasattr(NUMFILL, 'bare_numbers'):
        try:
            return list(NUMFILL.bare_numbers(t))
        except Exception:  # noqa: BLE001
            pass
    t = TOK.sub(' ', FILLED.sub(' ', t or ''))
    return [m.group(0).strip() for m in BARE.finditer(t)]


FACT_KEYS = re.compile(r'(^|\.)(fact|numrow|concl|body|table|chart)(\[|\.|$)')
META_KEYS = re.compile(r'(^|\.)(by|seat|seats|pid|id|ed|no|link|url|src|cards|card|research|state|asof|edition|v|fallback|check|preds|thr|window|axis|axes|rank|conf|tok)(\[|\.|$)')


# ───────────── 검사 (계약 3·4·6·7·9절) ─────────────
MISSING = '[숫자 빠짐]'
HARD = ('출처 빠짐', 'front 대기판 없음', '손 숫자', '숫자 빠짐(사실 칸)', 'front.summary', 'front.meaning.line', '옛 시세', '말투 막음', '어색한 표현')  # 잠금을 막는 것('옛 시세'는 px_gate.py)


def tlen(t):
    """의미·사실 글자 수 — 토큰은 6자로 셈(계약 3절)."""
    return len(FILLED.sub('x' * 6, TOK.sub('x' * 6, t or '')))


def _old_sheet(f, m, err, warn, ck):
    """12/28 판까지의 칸 검사(layout 1·2) — 지난 호를 고쳐 다시 잠글 때 쓴다."""
    for k in ('why', 'fork', 'stance'):
        if m.get(k) in (None, '', {}):
            err.append(f'meaning.{k} 빈 칸')
    # 12/12 석스님: 옆칸 AI·반도체·보안 세 칸 → '지금 시장을 이끄는 업종'(meaning.lead{text,talk}, 숫자는 lead_sector.py가 snap.lead에)
    ld = m.get('lead')
    if isinstance(ld, dict):
        if not isinstance(ld.get('text'), str) or not ld['text'].strip():
            err.append('meaning.lead.text(대장 업종 한 단락) 빈 칸')
        if ld.get('talk') is not None and not isinstance(ld.get('talk'), str):
            err.append('meaning.lead.talk는 글(빈 칸 허용)')
    elif EDR.get('lead_box', str(ED), 'lead') == 'lead':
        err.append('meaning.lead 빈 칸 — 12/15 판부터 대장 업종 칸(RUN-judge 1-1절)')
    elif m.get('axes') in (None, '', {}):
        err.append('meaning.lead 빈 칸 — 대장 업종 칸(RUN-judge 1절)')
    elif isinstance(m.get('axes'), dict) and set(m['axes']) != {'ai', 'semi', 'cyber'}:
        err.append('meaning.axes는 ai·semi·cyber 세 칸')
    if m.get('stance') and m['stance'] not in ('bull', 'bear', 'neutral'):
        err.append(f"meaning.stance {m['stance']} — bull·bear·neutral")
    hot = f.get('hot') or []
    if not 7 <= len(hot) <= 12:   # 12/8 12:25 석스님: 최소 7·최대 12
        err.append(f'핫이슈 {len(hot)}건(7~12건)')
    off = 0
    for i, h in enumerate(hot):
        if not isinstance(h, dict):
            err.append(f'hot[{i}] 모양이 아님'); continue
        for k in ('rank', 'title', 'fact', 'numrow', 'meaning', 'link', 'wrong_if', 'src'):
            if h.get(k) in (None, '', []):
                err.append(f'hot[{i}].{k} 빈 칸')
        ax = h.get('axis')
        if not isinstance(ax, list) or any(x not in ('ai', 'semi', 'cyber') for x in ax):
            err.append(f'hot[{i}].axis는 [] 또는 ai·semi·cyber')
        elif not ax:
            off += 1
            if not h.get('window'):
                err.append(f'hot[{i}] 축 밖인데 window 없음')
            if h.get('off_axis') is not True:
                warn.append(f'hot[{i}].off_axis가 true가 아님(axis==[])')
        fl = h.get('fact') if isinstance(h.get('fact'), list) else [h.get('fact') or '']
        if isinstance(h.get('fact'), list) and not 3 <= len(fl) <= 4:
            err.append(f'hot[{i}].fact {len(fl)}줄(3~4줄)')
        nr = h.get('numrow') or []
        if isinstance(nr, list) and nr and not 2 <= len(nr) <= 4:
            warn.append(f'hot[{i}].numrow {len(nr)}칸(2~4)')
        ft, mt = ' '.join(str(x) for x in fl), str(h.get('meaning') or '')
        if ft and mt and tlen(mt) <= tlen(ft):
            err.append(f'hot[{i}] 의미({tlen(mt)}자)가 사실({tlen(ft)}자)보다 길지 않음')
    ck['off_axis'] = off
    need_off = int(EDR.get('min_off', str(ED), 3) or 0)   # 판 날짜별(rules_by_date.json — 12/15 판부터 0, checks·rules·slate와 같은 값)
    if hot and off < need_off:
        err.append(f'축 밖 핫이슈 {off}건(최소 {need_off} — 편협 방지)')
    st = f.get('street') or []
    # 12/8 12:25 석스님: '증권가는 어떻게 보나'는 일간지에서 뺌 — 칸이 남아 있어도 화면은 그리지 않고 목표가 숫자만 막는다
    ck['street_diff'] = sum(1 for x in st if isinstance(x, dict) and x.get('same_as_us') is False)
    for i, x in enumerate(st):
        if isinstance(x, dict):
            for k in ('view', 'target_dir'):
                if x.get(k) not in (None, 'up', 'keep', 'down', 'new', 'none'):
                    err.append(f'street[{i}].{k} {x.get(k)} — up·keep·down·new·none')
            for k in ('target', 'tp_from', 'tp_to', 'target_price'):
                if x.get(k) not in (None, ''):
                    err.append(f'street[{i}].{k} — 목표가 숫자는 공개 판에 싣지 않음(판정 9)'); ck['banned'] += 1
    c = f.get('contra') if isinstance(f.get('contra'), dict) else {}
    if not (c.get('text') or '').strip() or not (c.get('would_show') or '').strip():
        err.append('반대로 보면(contra.text·would_show) 빈 칸'); ck['contra'] = 'miss'


def check(front, brief, mode='pre', nums=None):
    """{'ok','errors','warns','stats','checks'} — errors는 --pre에서 막고, --lock은 HARD로 시작하는 것만 막는다.
    nums(잠근 판 숫자)를 주면 checks.run이 핫이슈 격자 큰 숫자의 방향(dir) 부호까지 본다(12/15 새 형식)."""
    err, warn = [], []
    ck = {'nums': 'ok', 'bare': 0, 'missing': 0, 'banned': 0, 'off_axis': 0, 'street_diff': 0, 'fringe': 0,
          'blind': True, 'predict': 'ok', 'contra': 'ok'}
    if not front:
        err.append('front 대기판 없음')
    if not brief:
        (warn if mode == 'lock' else err).append('brief 대기판 없음' + (' — 코드판 대체(by:코드판)' if mode == 'lock' else ''))
    f = front or {}
    b = brief or {}
    if f:
        sm = (f.get('summary') or '').strip()
        if not sm:
            err.append('front.summary(카드 한 문장) 빈 칸')
        elif sm.endswith(('…', '...')):
            err.append('front.summary가 말줄임표로 끝남')
        m = f.get('meaning') if isinstance(f.get('meaning'), dict) else {}
        if not (m.get('line') or '').strip():
            err.append('front.meaning.line(오늘의 의미 한 줄) 빈 칸')
        if layout_of(ED) == 4:
            err += SHEET4.errors(f, None if REH or SRC_SAMPLE else TD.get('kind'), None if SRC_SAMPLE else ED)
            if f.get('kind') != 'study' and SHEET4.minutes(f) < 15:
                warn.append(f'읽는 시간 약 {SHEET4.minutes(f):.0f}분 — 석스님 기준은 15~20분')
        elif layout_of(ED) == 3:
            err += SHEET3.errors(f, ED)
        else:
            _old_sheet(f, m, err, warn, ck)
        if 'exposure' in json.dumps(f, ensure_ascii=False):
            err.append('Front에 exposure — 블라인드 위반'); ck['blind'] = False
    # 손 숫자·숫자 빠짐 — 사실 칸은 막고, 나머지는 경고
    for part, doc in (('front', f), ('brief', b)):
        for path, t in texts(doc):
            if META_KEYS.search(path) or (part == 'brief' and re.search(r'(exposure\.\w+\.(rule|sib|brief|dev_pp)|ifthen\[\d+\]\.value)$', path)):
                continue
            fact = part == 'front' and bool(FACT_KEYS.search(path))
            if MISSING in t:
                ck['missing'] += t.count(MISSING)
                (err.append(f'숫자 빠짐(사실 칸) {part}.{path}') if fact else warn.append(f'숫자 빠짐 {part}.{path}'))
            bn = [] if layout_of(ED) == 4 and part == 'front' else bare_numbers(t.replace(MISSING, ' '))   # 순위판은 자리표 대신 글마다 출처 대조(sheet4 checked)
            if not bn:
                continue
            ck['bare'] += len(bn)
            if fact:
                err.append(f'손 숫자 {part}.{path}: {", ".join(bn[:3])} — ⟦토큰⟧으로')
            else:
                warn.append(f'토큰 아닌 숫자 {part}.{path}: {", ".join(bn[:3])}')
    if ck['missing'] or any(e.startswith('손 숫자') for e in err):
        ck['nums'] = 'bad'
    # 독자 글 금지어
    reader = json.dumps({k: v for k, v in f.items() if k not in ('preds',)}, ensure_ascii=False)
    reader += json.dumps({k: v for k, v in b.items() if k not in ('preds', 'by', 'seats', 'fallback', 'locked_seat')}, ensure_ascii=False)
    reader = re.sub(r'"by"\s*:\s*"[^"]*"', '', reader)
    for w in PROCESS_WORDS:
        if w in reader:
            err.append(f"독자 글에 만든 과정 낱말 '{w}'")
    for w in SOFT_WORDS:
        if w in reader:
            warn.append(f"독자 글에 '{w.strip()}' — 만든 과정 이야기면 빼기")
    for w in GUIDE_WORDS:
        if w in reader:
            err.append(f"안내 문구 '{w}'(15절 — 쓰지 않음)")
    # Brief 머리(계약 2판 4절 — 노출·todo 폐지, 새 칸 검사는 checks.run이 fix·warn으로)
    if b:
        if b.get('by') not in BY_OK:
            err.append(f"brief.by {b.get('by')} — 의장·편집장 대체·코드판")
        if not isinstance(b.get('regime'), dict) or not b['regime'].get('name'):
            (warn if b.get('by') in ('코드판', '규칙값') else err).append('brief.regime.name 빈 칸')
        for k in GONE_KEYS:
            if k in b:
                warn.append(f'brief.{k} — 모델 셋 폐지(12/8), 잠글 때 걷어 냄')
    # 예측 줄(계약 7절)
    preds = [p for p in (f.get('preds') or []) + (b.get('preds') or []) if isinstance(p, dict)]
    ids = {p.get('id') for p in preds}
    for i, p in enumerate(preds):
        c = p.get('check') or {}
        miss = [k for k in ('id', 'ed', 'area', 'seat', 'claim', 'horizon', 'confidence') if p.get(k) in (None, '')]
        miss += [f'check.{k}' for k in ('series', 'op', 'value', 'by') if c.get(k) in (None, '')]
        if miss:
            err.append(f'예측 {p.get("id") or i}: {"·".join(miss)} 빈 칸'); ck['predict'] = 'bad'
        elif c.get('op') not in ('>=', '<=', '>', '<', '=='):
            err.append(f'예측 {p.get("id") or i}: op {c.get("op")} 모름'); ck['predict'] = 'bad'
    fork_pid = ((f.get('meaning') or {}).get('fork') or {}).get('pid') if isinstance((f.get('meaning') or {}).get('fork'), dict) else None
    for pid in [fork_pid]:
        if pid and pid not in ids:
            warn.append(f'예측 id {pid}가 preds에 없음')
    if PREDICT and hasattr(PREDICT, 'check') and preds:
        try:
            for i, p in enumerate(preds):
                r = PREDICT.check(p)
                bad = r if isinstance(r, list) else (r.get('errors') if isinstance(r, dict) else ([] if r in (True, None) else [str(r)]))
                for e in bad or []:
                    err.append(f'예측 {p.get("id") or i}: {e}'); ck['predict'] = 'bad'
        except Exception as e:  # noqa: BLE001
            warn.append(f'predict.check 실패(형식 검사만): {type(e).__name__}')
    # 거절 규칙(O-hq-점선면 6, 12/8): 하루 예측 상한 5 · 이미 참(level) · 자신감이 기저율(clim)과 10%p 안 → --pre에서 '고칠 것'
    if mode == 'pre' and preds:
        live = [p for p in preds if not str(p.get('area', '')).startswith(('rehearsal:', 'standby'))]
        if len(live) > PRED_CAP:
            err.append(f'예측 {len(live)}줄 — 하루 상한 {PRED_CAP}(가장 자신 있는 {PRED_CAP}줄만 남길 것)'); ck['predict'] = 'bad'
        if PREDICT and hasattr(PREDICT, 'base_of'):
            for i, p in enumerate(live):
                c = p.get('check') or {}
                if not c.get('series') or not isinstance(p.get('confidence'), (int, float)):
                    continue
                try:
                    ed = str(p.get('ed') or ED)[:10]
                    bs = PREDICT.base_of(p, str(c.get('ref') or (SRC_ASOF or TD.get('asof') or ed)))
                except Exception:  # noqa: BLE001 — 풀이 없으면(클라우드) 이 규칙만 건너뜀
                    bs = None
                if not bs:
                    continue
                pid = p.get('id') or i
                if c.get('measure', 'level') == 'level' and bs.get('persist') is True:
                    err.append(f'예측 {pid}: 이미 참(지금 값이 벌써 {c.get("op")} {c.get("value")}) — 문턱을 바꾸거나 뺄 것'); ck['predict'] = 'bad'
                elif bs.get('clim') is not None and abs(float(p['confidence']) - bs['clim']) < 0.10:
                    err.append(f'예측 {pid}: 자신감 {p["confidence"]}가 기저율 {bs["clim"]}과 10%p 안 — 정보 없음, 빼거나 근거로 자신감을 바꿀 것'); ck['predict'] = 'bad'
    # B의 검사 모음 checks.run(계약 9절) — 있으면 그 결과를 더하고 checks 칸은 B 값을 씀
    if CHECKS and hasattr(CHECKS, 'run'):
        try:
            asof = (SRC_ASOF or TD.get('asof'))
            r = CHECKS.run(f if front else None, b if brief else None, mode=mode, ed=ED, asof=asof, rehearsal=REH or SRC_SAMPLE, cards=cards(), nums=nums)
            def line(x):
                if not isinstance(x, dict):
                    return str(x)
                w, t = x.get('where', ''), x.get('what', '')
                if '손 숫자' in t and 'hot[' in w and FACT_KEYS.search(w):
                    return f'손 숫자 {w}: {t} [B]'
                if '못 채움' in t and 'hot[' in w and FACT_KEYS.search(w):
                    return f'숫자 빠짐(사실 칸) {w}: {t} [B]'
                return f'[B] {w}: {t}'
            have = set(err)
            for x in r.get('fail', []):
                ln = line(x)
                if ln not in have:
                    err.append(ln); have.add(ln)
            for x in r.get('fix', []):
                (err if mode == 'pre' else warn).append(line(x))
            warn += [line(x) for x in r.get('warn', [])]
            for k, v in (r.get('checks') or {}).items():
                ck[k] = v
        except Exception as e:  # noqa: BLE001
            warn.append(f'checks.run 실패(최소 검사만): {type(e).__name__}: {e}'[:200])
    # 글 기준 금지어(개념어·id·AI 티): --pre는 '고칠 것', --lock은 경고만(잠금·공개를 막지 않음)
    if WLINT and (f or b):
        try:
            wr = WLINT.lint_doc({'front': f, 'brief': b})
            for x in wr['fix']:
                (err if mode == 'pre' else warn).append(WLINT.line(x))
            warn += [WLINT.line(x) for x in wr['warn']]
            if layout_of(ED) == 4:   # 12/30 20:01 석스님 "표현이 너무 어색해": 고치거나 까닭을 적어야 나간다. 12/30 호는 경고 여섯이 그대로 나갔다
                odd = SHEET4.odd_words(wr['fix'] + wr['warn'], jload(os.path.join(ROOT, 'core/brief/hold', ED, '말이유.json')))
                err += [f"어색한 표현 '{x['hit']}' @ {x['where']} → {x['how']} — 고치거나 hold/{ED}/말이유.json에 까닭을 적는다" for x in odd]
            ck['write_lint'] = len(wr['fix'])
        except Exception as e:  # noqa: BLE001
            warn.append(f'write_lint 실패(건너뜀): {type(e).__name__}: {e}'[:200])
    # 윤문팀 필수 확인표(core/polish/must.py) — 12/27 석스님 "윤문팀은 필수적으로 확인하게 하고". 마감(VOICE_BLOCK_UNTIL)이 지나면 판이 먼저 나가고 경고로 남는다
    if MUST and (f or b):
        try:
            ms = MUST.errors('brief', ED)
            ck['must'] = len(ms)
            if ms and not REH and (mode == 'pre' or ('--deadline' not in A and NOW.time() < VOICE_BLOCK_UNTIL)):
                err += ms
            else:
                warn += ms
        except Exception as e:  # noqa: BLE001
            warn.append(f'윤문 확인표 검사 실패(건너뜀): {type(e).__name__}: {e}'[:200])
    # 말투: 긴 문장·'바로잡는다'류·되풀이된 실수. 전에는 경고라 12/25 판이 81문장 걸린 채 나갔다 → 이제 막는다
    if VOICE and (f or b):
        try:
            vs = VOICE.lines({'front': f, 'brief': b})
            ck['voice'] = len(vs)
            if ED < VOICE.FROM:
                warn += vs
            elif mode == 'pre':
                err += vs
            elif vs and '--deadline' not in A and NOW.time() < VOICE_BLOCK_UNTIL and not REH:
                err.append(f'말투 막음 {len(vs)}곳 — polish.py finish가 짚은 문장을 고쳐 대기판을 다시 쓴다')
                warn += vs
            else:
                warn += vs
        except Exception as e:  # noqa: BLE001
            warn.append(f'말투 검사 실패(건너뜀): {type(e).__name__}: {e}'[:200])
    fr = (b.get('seats') or []) if b else []
    ck['fringe'] = 5 if any(isinstance(x, dict) and x.get('seat') == 'C' for x in fr) else ck['fringe']
    stats = {'hot': len(f.get('hot') or []), 'off_axis': ck['off_axis'], 'street': len(f.get('street') or []), 'preds': len(preds),
             'tokens': sum(len(TOK.findall(t)) for _, t in texts([f, b])), 'checks_b': bool(CHECKS), 'numfill_b': bool(NUMFILL)}
    return {'ok': not err, 'errors': err, 'warns': warn, 'stats': stats, 'checks': ck}


# ───────────── 숫자 끼우기 ─────────────
def asof_us(ed):
    """판 날짜(KST) → 미국 종가 날짜: 전 평일, 휴장일은 건너뜀(projects.json usMarketClosed)."""
    closed = set((jload(P('projects.json'), {}) or {}).get('usMarketClosed') or [])
    d = dt.date.fromisoformat(ed) - dt.timedelta(days=1)
    while d.weekday() >= 5 or d.isoformat() in closed:
        d -= dt.timedelta(days=1)
    return d.isoformat()


def numfill(doc, asof):
    """B의 numfill.fill → ⟦⟧를 {{nK}}로, nums{nK:{v,unit,asof,src}}. 못 채운 토큰은 '[숫자 빠짐]'."""
    errs, nums = [], {}
    if NUMFILL and hasattr(NUMFILL, 'fill'):
        try:
            try:
                r = NUMFILL.fill(doc, asof, cards())
            except TypeError:
                r = NUMFILL.fill(doc, asof)
            doc2, got, e2 = (r + (None,) * 3)[:3] if isinstance(r, tuple) else (r, [], [])
            doc = doc2 if doc2 is not None else doc
            errs += [(f"{x.get('path')}: ⟦{x.get('tok')}⟧ — {x.get('why')}" if isinstance(x, dict) else str(x)) for x in (e2 or [])]
            if isinstance(got, dict):
                nums.update(got)
            elif isinstance(got, list):
                for i, g in enumerate(got, 1):
                    if isinstance(g, dict):
                        k = g.get('key') or g.get('id') or f'n{len(nums) + 1}'
                        nums[k] = {'v': g.get('value', g.get('v')), 'unit': g.get('unit', g.get('u')), 'asof': g.get('date', g.get('asof')),
                                   'src': g.get('src'), 'tok': g.get('tok'), 'known_at': g.get('known_at')}
        except Exception as e:  # noqa: BLE001
            errs.append(f'numfill 실패: {type(e).__name__}: {e}'[:300])
    else:
        errs.append('numfill.py 없음 — 토큰을 못 채움')
    # 남은 ⟦⟧(B가 {{}}로 바꾸지 않았거나 못 채운 것)
    left = []

    def walk(o):
        if isinstance(o, str):
            def rep(m):
                left.append(m.group(0)); return '[숫자 빠짐]'
            return TOK.sub(rep, o)
        if isinstance(o, dict):
            return {k: walk(v) for k, v in o.items()}
        if isinstance(o, list):
            return [walk(v) for v in o]
        return o
    doc = walk(doc)
    if left:
        errs.append(f'못 채운 토큰 {len(left)}개: {", ".join(left[:5])}')
    return doc, nums, errs, len(left)


# ───────────── 쓰기 ─────────────
def rule_fallback():
    """판단이 끝내 없을 때(계약 5절): 문장 칸은 비움 — by:'코드판', fallback:true. 12/8 모델 셋 폐지로 노출 칸 없음."""
    return {'regime': {'name': '', 'pctile': None, 'why': ''}, 'by': '코드판', 'fallback': True}


def resolve(v, nums):
    """'{{n5}}' → nums.n5.v (숫자면 그대로). 못 풀면 None."""
    if isinstance(v, (int, float)) or v is None:
        return v
    if isinstance(v, list):
        return [resolve(x, nums) for x in v]
    m = re.fullmatch(r'\s*\{\{\s*(n\d+)\s*\}\}\s*', str(v))
    if m:
        x = (nums.get(m.group(1)) or {}).get('v')
        if isinstance(x, list):
            return x
        try:
            return float(x) if x not in (None, '', '—') else None
        except (TypeError, ValueError):
            return None
    try:
        return float(str(v).replace('%', '').strip())
    except ValueError:
        return None


def strip_gone(brief, warn):
    """12/8 모델 셋 폐지: 옛 대기판에 남은 exposure·todo를 걷어 낸다(공개 판에 싣지 않음) → 새 brief."""
    if not isinstance(brief, dict):
        return brief
    gone = [k for k in GONE_KEYS if k in brief]
    if gone:
        warn.append(f'모델 셋 폐지(12/8) — brief.{"·".join(gone)} 걷어 냄')
        brief = {k: v for k, v in brief.items() if k not in GONE_KEYS}
    if brief.get('by') == '규칙값':
        brief['by'] = '코드판'
    return brief


def register_preds(doc, ed):
    """예측 줄 → core/fusion/outcomes.jsonl(같은 id는 한 번). 시험 모드·rehearsal: 영역은 넣지 않음."""
    if REH or doc.get('sample'):
        return 0
    p = os.path.join(OUT, 'core', 'fusion', 'outcomes.jsonl')
    have = set()
    if os.path.exists(p):
        for line in open(p, encoding='utf-8'):
            try:
                have.add(json.loads(line).get('id'))
            except ValueError:
                pass
    preds = [x for x in ((doc.get('front') or {}).get('preds') or []) + ((doc.get('brief') or {}).get('preds') or []) if isinstance(x, dict)]
    new = []
    for i, x in enumerate(preds, 1):
        x = dict(x)
        if str(x.get('area', '')).startswith('rehearsal:'):
            continue
        x.setdefault('kind', 'predict')
        x.setdefault('id', f'P-brief-{ed}-{i}')
        x.setdefault('ed', ed)
        x.setdefault('area', 'brief')
        x.setdefault('subject', 'invest')
        x.setdefault('at', NOW.isoformat(timespec='minutes'))
        c = x.get('check') or {}
        if c.get('by') and not c.get('when'):
            c['when'] = c['by']  # 옛 채점기(fusion-score)가 읽는 칸
        if x['id'] in have:
            continue
        new.append(x)
    if new:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'a', encoding='utf-8') as fh:
            for x in new:
                fh.write(json.dumps(x, ensure_ascii=False) + '\n')
    return len(new)


def log_deviation(doc, ed):
    """이탈 장부(core/brief/deviation.jsonl)는 12/8 모델 셋 폐지로 더 쓰지 않는다 — 옛 줄은 기록으로 남김."""
    return 0


LAYOUT2_FROM = '2026-12-15'  # (참고 — 날짜 원본은 rules_by_date.json layout)  석스님 12/12 14:50 — 이 판부터 "layout": 2(핫이슈 격자·짧은 상세, 총평 칸 스크롤). 계약 2절·3-1절


def layout_of(ed):
    """판 화면 배치 번호 — 12/15 판부터 2, 12/29 판부터 4(순위판, sheet4.py). 첫 판 날 배치가 안 풀리면 전략실이 core/brief/balance.json {"layout": 1}로 그날 옛 화면(계획서 11절)."""
    v = EDR.get('layout', str(ed))   # rules_by_date.json layout(balance.json layout이 먼저)
    if v in (None, '', 0):
        return None
    return int(v) if str(v) in ('1', '3', '4') else 2


def envelope(front, brief, state, src_doc=None):
    """계약 2절 겉봉."""
    sd = src_doc or {}
    asof = sd.get('asof') if sd.get('sample') or REH and sd.get('asof') else None  # 시험 판은 자기 asof(계약 판정 17)
    lay = layout_of(ED)
    return {'v': 1, **({'layout': lay} if lay else {}), 'edition': ED, 'no': sd.get('no') or 0, 'asof': asof or TD.get('asof') or sd.get('asof') or (front or {}).get('asof'),
            'state': state, 'published_at': None, 'late': False,
            'rehearsal': REH or bool(sd.get('rehearsal')), 'sample': bool(sd.get('sample')),
            'revisions': [], 'nums': {}, 'checks': {}, 'front': front or {}, 'brief': brief}


def fp_of(front, brief):
    """검사본·잠금 대상 지문(결정 7번) — 대기판 front·brief를 키 정렬 JSON으로 sha256 앞 16자. 윤문 뒤 lock --pre를 다시 안 돌리면 둘이 다름."""
    import hashlib
    body = json.dumps({'front': front or {}, 'brief': brief or {}}, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(body.encode('utf-8')).hexdigest()[:16]


def last_pre_fp():
    """이 판 마지막 사전 검사(mode pre)의 지문 → (fp, at) 또는 (None, None)."""
    d = os.path.join(OUT, WR, 'check') if REH else os.path.join(BRIEF, 'check')
    best = (None, None)
    for p in sorted(glob.glob(os.path.join(d, f'{ED}-[0-9][0-9][0-9][0-9].json'))):
        x = jload(p) or {}
        if x.get('mode') == 'pre' and x.get('fp'):
            best = (x['fp'], x.get('at'))
    return best


def save_check(res, tag):
    out = dict(res, at=NOW.isoformat(timespec='minutes'), edition=ED, mode=tag, rehearsal=REH)
    d = os.path.join(OUT, WR, 'check') if REH else os.path.join(BRIEF, 'check')
    jsave(os.path.join(d, f'{ED}-{NOW:%H%M}.json'), out)
    jsave(os.path.join(d, f'{ED}.json'), out)
    if tag == 'lock' and not res.get('ok'):
        save_lock_err(d, res)


def save_lock_err(d, res):
    """잠금 실패 사유 한 장(O-hq-브리프잠금 대안 B, 12/8): brief-lock이 실패해도 서버가 이 파일만은 커밋한다(jobs.json commit always).
    사유가 같으면 내용이 안 바뀌어(시각은 처음 본 때 since만) 3분마다 다시 해도 커밋이 쌓이지 않는다."""
    p = os.path.join(d, f'{ED}-lock-err.json')
    old = jload(p) if os.path.exists(p) else None
    body = {'edition': ED, 'errors': list(res.get('errors') or [])[:40], 'warns': list(res.get('warns') or [])[:20],
            'src': res.get('src'), 'stats': res.get('stats') or {}}
    same = isinstance(old, dict) and {k: old.get(k) for k in body} == body
    body['since'] = old.get('since') if same else NOW.isoformat(timespec='minutes')
    if not same:
        jsave(p, body)


def report(res, head):
    print(f"{head} · {'통과' if res['ok'] else '고칠 것 %d' % len(res['errors'])} · 경고 {len(res['warns'])} · {json.dumps(res['stats'], ensure_ascii=False)}")
    for e in res['errors'][:40]:
        print('  ✗', e)
    for w in res['warns'][:20]:
        print('  ·', w)


def src_doc():
    sp = arg('--src')
    if not sp:
        return {}
    sp = sp if os.path.isabs(sp) else P(sp)
    d = jload(sp) if os.path.isfile(sp) else None
    return d if isinstance(d, dict) else {}


def skip_day():
    if not TD.get('publish') and not REH and not arg('--src') and not arg('--date'):
        print(f"오늘은 발행 없음({TD.get('why') or ED}) — 할 일 없음")
        return True
    return False


def fred_fresh(res):
    """fred 계열(DGS2·DFF·DGS10)이 판 기준일 전날까지 장부에 없으면 경고 + 서버 feed-macro를 한 번 더 깨움(신호 파일). 막지 않음."""
    if layout_of(ED) == 4:   # 순위판은 시세 장부를 쓰지 않는다
        return
    asof = SRC_ASOF or TD.get('asof')
    if not asof:
        return
    try:
        sys.path.insert(0, os.path.join(ROOT, 'core', 'data'))
        import ledger as L  # noqa: E402
        want = (dt.date.fromisoformat(asof) - dt.timedelta(days=1)).isoformat()
        late = []
        for sid in FRED_FRESH:
            rows = L.get_series([f'fred:{sid}']).get(f'fred:{sid}') or []  # 목록으로 넘겨야 함(문자열이면 글자마다 돌아 늘 '없음' — 12/9 고침)
            last = max((r.get('date') or '' for r in rows if isinstance(r, dict)), default='')
            if last < want:
                late.append(f'{sid} {last or "없음"}')
    except Exception as e:  # noqa: BLE001 — 장부 없는 자리(클라우드)에서는 건너뜀
        res['warns'].append(f'fred 지난 값 검사 건너뜀: {type(e).__name__}'[:120])
        return
    if not late:
        return
    res['warns'].append(f'fred 지난 값 — {", ".join(late)} (기준일 {asof} 전날 {want}까지 필요) · feed-macro 다시 깨움')
    res.setdefault('checks', {})['fred_late'] = late
    if REH or arg('--src'):
        return
    rr = os.environ.get('RUNNER_ROOT')  # 서버 실행기 안에서만: state/queue/<작업> 표시 = 한 번 더 줄 세움(runner.py due 'queue')
    if not rr:
        res['warns'].append('feed-macro 깨우기 건너뜀(서버 실행기 밖)')
        return
    try:
        q = os.path.join(rr, 'state', 'queue')
        os.makedirs(q, exist_ok=True)
        open(os.path.join(q, 'feed-macro'), 'w').write(NOW.isoformat(timespec='minutes') + ' brief --pre fred 지난 값\n')
    except OSError as e:
        res['warns'].append(f'feed-macro 깨우기 실패: {type(e).__name__}')


def px_gate(nums, asof, res, doc=None):
    """옛 시세 관문(px_gate.py, 12/24 제13호가 12/22 종가로 잠긴 뒤). 풀이 늦으면 막고, 종목 하나만 늦으면 SINGLE_UNTIL 뒤부터 그 칸만 비운다.
    풀이 없는 자리(클라우드)와 견본 판은 건너뜀 — 거기서는 숫자를 채우지 않는다."""
    if SRC_SAMPLE or not NUMFILL or not NUMFILL.pool_here():
        return
    import px_gate as G  # noqa: E402 — 같은 폴더
    if not REH and not SRC_ASOF and asof != G.expected(ED):
        res['errors'].insert(0, f'{G.HARD} — 판 기준일 {asof}가 직전 미국 거래일 {G.expected(ED)}와 다름')
    pool, single = G.check(nums, asof)
    if pool:
        res['errors'].insert(0, f'{G.HARD}(풀) — 기준일 {asof}, 풀 {", ".join(pool)}')
        res.setdefault('checks', {})['px_late'] = pool
    if (pool or single) and not REH and not arg('--src') and G.wake(NOW):
        print('옛 시세 — prices-daily를 다시 깨움')
    if not pool:
        G.pin(nums, asof)
    gone = G.drop_moves(nums, asof)
    if gone:
        res['warns'].append(f'변화 폭 창을 뺌(최근 거래일이 빠진 계열) — {", ".join(gone)}')
    names = ', '.join(sorted(set(single.values())))
    if single and ('--deadline' in A or (not pool and (NOW.date().isoformat() > ED or NOW.strftime('%H:%M') >= G.SINGLE_UNTIL))):
        G.hold(nums, single)
        res['warns'].append(f'{len(single)}칸을 확인 중으로 비움 — 기준일 {asof}, {names}')
        for p in G.held_lines(doc or {}, single):
            res['errors'].append(f'확인 중이 문장 가운데 들어감 {p} — 그 수치를 말하는 문장을 고칠 것(값이 오면 fresh-propagate가 채움)')
    elif single and not pool:
        res['errors'].insert(0, f'{G.HARD}(종목) — 기준일 {asof}, {names} · {G.SINGLE_UNTIL}까지 기다림')


def hot_len(front):
    """핫이슈 총 글자 수와 앞 20판 중앙값 대비 차이 — 뇌 로직 지표 M9와 같은 자(brain_metrics.hot_chars·LEN_TOL). 잠근 뒤 자리표 길이로 맞춰 센다."""
    sys.path.insert(0, os.path.join(ROOT, 'core', 'thesis'))
    import brain_metrics as BM  # noqa: E402
    import statistics
    one = [BM.hot_chars({'front': {'hot': [json.loads(TOK.sub('{{n00}}', json.dumps(h, ensure_ascii=False)))]}}) for h in (front or {}).get('hot') or []]
    pp = BM.Paths()
    old = [BM.hot_chars(BM.edition(pp, d)) for d in BM.edition_dates(pp, ED) if d < ED][-20:]
    old = [x for x in old if x]
    med = statistics.median(old) if len(old) >= BM.LEN_BASE_N else None
    dev = round(sum(one) / med - 1, 3) if one and med else None
    top = sorted(range(len(one)), key=lambda i: -one[i])[:3]
    return {'chars': sum(one), 'median': med, 'base_n': len(old), 'dev': dev, 'tol': BM.LEN_TOL, 'longest': [[i, one[i]] for i in top]}


def hot_len_note(front, res):
    """잠금 전 검사에 핫이슈 분량을 적고, 기준을 넘으면 경고만 한다(막지 않음, 12/25)."""
    try:
        n = hot_len(front)
    except Exception as e:  # noqa: BLE001 — 재지 못해도 검사는 간다
        res['warns'].insert(0, f'핫이슈 분량을 재지 못함: {type(e).__name__}')
        return
    res['stats']['hot_len'] = n
    if n['dev'] is None or abs(n['dev']) <= n['tol']:
        return
    line = f"핫이슈 {n['chars']:,}자, 앞 {n['base_n']}판 중앙값보다 {n['dev']:+.1%}(기준 ±{n['tol']:.0%})"
    if n['dev'] > 0:
        line += ' · 가장 긴 꼭지 ' + ', '.join(f"hot[{i}] {c:,}자" for i, c in n['longest'])
    res['warns'].insert(0, line)   # 화면에는 앞 20줄만 나와 맨 앞에 둔다


def px_late_cells(front, brief, asof):
    """판 기준일보다 늦은 시세를 쓰는 칸 — 12/25 07:45까지 ^SOX가 12/23 값이라 방향이 거꾸로 찍힐 뻔했다. → 한 줄 또는 None"""
    if SRC_SAMPLE or not NUMFILL or not NUMFILL.pool_here():
        return None
    import px_gate as G  # noqa: E402 — 같은 폴더
    cells = {f'{p}·{t}': {'tok': t} for p, t in NUMFILL.tokens({'front': front, 'brief': brief})}
    single = G.check(cells, asof)[1]
    if not single:
        return None
    return f'{G.HARD}를 쓰는 칸 {len(single)}개(기준일 {asof}) — ' + ', '.join(f'{k}({why})' for k, why in list(single.items())[:8]) + ' · 방향을 말하는 문장이면 값이 들어온 뒤 다시 볼 것'


def cmd_pre():
    if skip_day():
        return 0
    front, brief, where = load_src()
    res = check(front, brief, 'pre')
    res['src'] = where
    res['fp'] = fp_of(front, brief)   # 결정 7번 — 잠글 때 이 지문과 같아야 '검사본 = 잠금본'
    fred_fresh(res)
    px = {'errors': [], 'warns': []}
    px_gate({}, SRC_ASOF or TD.get('asof'), px)
    res['warns'] += [f'{e} · 원고는 고칠 것 없음, 시세가 들어오면 잠금' for e in px['errors']]
    late = px_late_cells(front, brief, SRC_ASOF or TD.get('asof'))
    if late:
        res['warns'].insert(0, late)
    hot_len_note(front, res)
    save_check(res, 'pre')
    report(res, f"잠금 전 검사 {ED}{' (시험)' if REH else ''} ({where})")
    return 0 if res['ok'] else 1


def lock_doc(front, brief, where, state, sd=None):
    """(doc, res, hard) — 합침 → 숫자 끼움 → 노출 숫자화 → 끼운 판으로 검사(mode lock)."""
    pre_warn = []
    if not brief:
        if CHECKS and hasattr(CHECKS, 'rule_only_brief'):
            try:
                brief = CHECKS.rule_only_brief()
            except Exception as e:  # noqa: BLE001
                pre_warn.append(f'rule_only_brief 실패 — 빈 코드판으로: {type(e).__name__}')
        brief = brief or rule_fallback()
        pre_warn.append('brief 대기판 없음 — 코드판 대체(by:코드판)')
    brief = strip_gone(brief, pre_warn)
    doc = envelope(front, brief, state, sd)
    try:   # 12/10 석스님: 용어 괄호 풀이는 글을 끊는다 → 판 gloss 칸으로 옮기고 화면은 밑줄 클릭 풀이
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import rules as _rules  # noqa: E402
        _gm = _rules.gloss_move(doc)
        if _gm:
            pre_warn.append(f'용어 괄호 풀이 {_gm}곳 → gloss 칸(화면 밑줄 풀이)')
    except Exception as e:  # noqa: BLE001 — 옮기기가 깨져도 잠금은 간다
        pre_warn.append(f'gloss_move 실패: {type(e).__name__}')
    doc, nums, nerr, left = numfill(doc, doc['asof'])
    doc['nums'] = dict(doc.get('nums') or {}, **nums)
    res = check(doc['front'], doc['brief'], 'lock', doc.get('nums'))
    res['warns'] = pre_warn + res['warns']
    for e in nerr:
        (res['errors'] if e.startswith('numfill.py 없음') else res['warns']).append(e)
    # 12/10 수신기 판정 1: 풍향계 값으로 맞춘 숫자(numfill aligned)는 '고칠 것'(soft — 판은 막지 않음)에 한 줄
    for k, n in sorted((doc.get('nums') or {}).items()):
        if isinstance(n, dict) and n.get('aligned'):
            ln = f"원천 차 맞춤: {n['aligned']}"
            if ln not in res['errors']:
                res['errors'].append(ln)
    for i, h in enumerate((doc['front'] or {}).get('hot') or []):
        if isinstance(h, dict) and MISSING in json.dumps({k: h.get(k) for k in ('fact', 'numrow')}, ensure_ascii=False):
            ln = f'숫자 빠짐(사실 칸) hot[{i}] — 토큰을 못 채움'
            if not any(x.startswith(f'숫자 빠짐(사실 칸) front.hot[{i}]') for x in res['errors']):
                res['errors'].append(ln)
    px_gate(doc['nums'], doc['asof'], res, doc)
    res['checks']['missing'] = sum(t.count(MISSING) for _, t in texts([doc['front'], doc['brief']]))
    if res['checks']['missing']:
        res['checks']['nums'] = 'bad'
    if '--deadline' in A:
        n = deadline_scrub(doc)
        if n:
            res['warns'].append(f'마감 잠금: 사실 칸 {n}줄을 [숫자 빠짐]으로 바꿈')
        # 12/7 21:05: 마감 잠금은 반드시 공개 — 막는 검사(HARD)는 모두 '고칠 것(soft)'으로 내린다
        res['errors'] = [e for e in res['errors'] if not e.startswith(HARD + ('numfill.py 없음',))]
        res['checks']['deadline'] = True
    hard = [e for e in res['errors'] if e.startswith(HARD) or e.startswith('numfill.py 없음')]
    res['ok'] = not hard
    if layout_of(ED) == 4:
        SHEET4.unsign(doc.get('front') or {})
    doc['checks'] = dict(res['checks'], ok=res['ok'], hard=hard, soft=[e for e in res['errors'] if e not in hard],
                         warns=res['warns'][:60], left_tokens=left, at=NOW.isoformat(timespec='minutes'), src=where)
    return doc, res, hard


def deadline_scrub(doc):
    """마감 잠금: 사실 칸(hot[].fact·numrow)에서 손 숫자·[숫자 빠짐]이 든 줄을 '[숫자 빠짐]' 한 마디로(코드는 문장을 쓰지 않음)."""
    n = 0
    for h in (doc.get('front') or {}).get('hot') or []:
        if not isinstance(h, dict):
            continue
        if isinstance(h.get('fact'), list):
            for i, t in enumerate(h['fact']):
                if isinstance(t, str) and (MISSING in t or bare_numbers(t.replace(MISSING, ' '))):
                    h['fact'][i] = MISSING; n += 1
        for c in h.get('numrow') or []:
            if isinstance(c, dict) and isinstance(c.get('tok'), str) and (MISSING in c['tok'] or bare_numbers(c['tok'])):
                c['tok'] = MISSING; n += 1
    return n


DEFAULT_TICKER = [  # 계약 3절 숫자 띠 기본(S&P500·나스닥100·미10년·VIX·원/달러)
    {'label': 'S&P500', 'tok': '⟦px:^GSPC|d1|pct1⟧'}, {'label': '나스닥100', 'tok': '⟦px:^NDX|d1|pct1⟧'},
    {'label': '미 10년', 'tok': '⟦fred:DGS10|d1|bp⟧'}, {'label': 'VIX', 'tok': '⟦px:^VIX|last|num1⟧'},
    {'label': '원/달러', 'tok': '⟦px:KRW=X|d1|pct1⟧'}]


def code_front():
    """마감 잠금용 front — 코드가 만드는 칸(숫자 띠·일정)만. 문장 칸은 비우고 화면이 칸 이름 옆 '빠짐'(코드는 문장을 쓰지 않음)."""
    cal = []
    try:
        sys.path.insert(0, os.path.join(ROOT, 'core', 'data'))
        import ledger as L  # noqa: E402
        for i in L.get_calendar(7, kinds=['macro'], today=ED):
            what = i.get('title') or i.get('what') or i.get('name')
            if what:
                cal.append({'date': i.get('date'), 'time': '', 'what': str(what)[:60]})
    except Exception as e:  # noqa: BLE001
        print(f'[알림] 일정 못 읽음 — 일정 칸 비움: {type(e).__name__}'[:120])
    return {'_missing': True, 'summary': '', 'meaning': {}, 'hot': [], 'street': [], 'contra': {},
            'ticker': [dict(x) for x in DEFAULT_TICKER], 'calendar': cal[:8], 'preds': []}


def cmd_lock():
    if skip_day():
        return 0
    if os.path.exists(LOCKED) and '--force' not in A:
        print(f'이미 잠금({ED}) — 할 일 없음(--force로 다시)')
        return 0
    if os.path.exists(EDITION):
        print(f'이미 공개({ED}) — 고칠 것은 --revise')
        return 0
    front, brief, where = load_src()
    if not front and '--deadline' in A:
        # 12/7 21:05: 마감에 Front 원고가 없어도 잠그지 않고 끝내지 않는다 — 코드 칸만으로 판을 만들고 Front는 '빠짐'
        front = code_front()
        where += ' + 코드 front(Front 빠짐)'
        print('front 대기판 없음 — 마감 잠금: 코드 칸(숫자 띠·일정)만 든 front로 잠금(Front 칸은 빠짐 표기)')
    if not front:
        print(f'front 대기판 없음({where}) — 잠그지 않음(전환·공개 없음, 생기면 다시 잠금)')
        save_check({'ok': False, 'errors': ['front 대기판 없음'], 'warns': [], 'stats': {}, 'checks': {}, 'src': where}, 'lock')
        return 1
    if not brief and ED in WAIT_BRIEF and '--deadline' not in A and not REH and not arg('--src'):
        # 창간호(석스님 12/7 20:15): 판단이 오면 그때 잠그고, 10:00 마감 잠금까지 없을 때만 코드판 대체
        print(f'brief 대기판 없음 — 창간호는 {WAIT_BRIEF[ED]} 마감까지 판단을 기다림(그때 코드판 대체)')
        save_check({'ok': False, 'errors': ['brief 대기판 없음(창간호 마감 전 — 기다림)'], 'warns': [], 'stats': {}, 'checks': {}, 'src': where}, 'lock')
        return 1
    fp_lock = fp_of(front, brief)
    fp_pre, fp_at = last_pre_fp()
    doc, res, hard = lock_doc(front, brief, where, 'locked', src_doc())
    res['fp'], res['fp_pre'], res['fp_match'] = fp_lock, fp_pre, (fp_pre == fp_lock) if fp_pre else None
    if fp_pre and fp_pre != fp_lock:   # 결정 7번 — 막지는 않음(잠금 검사는 lock 모드로 다시 돎), 기록·경고만
        res.setdefault('warns', []).append(f'잠금 대상 지문 {fp_lock} ≠ 마지막 사전 검사본 {fp_pre}({fp_at}) — 윤문·수정 뒤 lock --pre를 다시 안 돌림(RUN-front 5-1절 끝 순서)')
    elif not fp_pre:
        res.setdefault('warns', []).append('사전 검사 지문 없음 — 이 판은 lock --pre(지문 기록)를 거치지 않음')
    doc.setdefault('checks', {})['fp'] = {'lock': fp_lock, 'pre': fp_pre, 'pre_at': fp_at, 'match': res['fp_match']}
    save_check(res, 'lock')
    report(res, f"잠금 {ED}{' (시험)' if REH else ''}")
    if hard and '--allow' not in A:
        if all(e.startswith('옛 시세') for e in hard):
            print(f'막음({len(hard)}): 옛 시세로는 잠그지 않는다 — 시세가 들어오면 다음 시도에 잠금')
        else:
            print(f'막음({len(hard)}): 손 숫자·사실 칸 숫자 빠짐·틀 빠짐·말투(08:25 전)는 잠그지 않는다 — 편집 진행이 고쳐 대기판을 다시 쓰면 다음 시도에 잠금')
        return 1
    doc['locked_at'] = NOW.isoformat(timespec='minutes')
    doc['snap'] = snap_now(doc.get('asof'))
    jsave(LOCKED, doc)
    np_ = register_preds(doc, ED)
    print(f'잠금 · {os.path.relpath(LOCKED, OUT)} · 숫자 {len(doc["nums"])} · 못 채움 {doc["checks"]["left_tokens"]} · 예측 등록 {np_}'
          + (' · 판단 빠짐(코드판)' if doc['brief'].get('by') in ('코드판', '규칙값') else '') + (f" · 남은 고칠 것 {len(doc['checks']['soft'])}" if doc['checks']['soft'] else ''))
    return 0


def snap_now(asof):
    """12/11 외부 검수(GPT) 2번 — 지난 호에 최신 맥박·풍향계가 섞였다. 잠글 때 맥박(market_turn.turn)과 그날 풍향계 점수를 판에 찍어 둔다.
    화면(app.js)은 지난 호를 열면 이 값을 쓰고, 없으면 '지금 데이터' 띠를 단다. 실패해도 판은 그대로(빈 dict)."""
    out = {}
    try:
        t = (jload(os.path.join(ROOT, 'chart', 'data', 'market_turn.json')) or {}).get('turn')
        if isinstance(t, dict):
            out['turn'] = t
    except Exception:  # noqa: BLE001
        pass
    try:   # 12/12 대장 업종 판 — 그날 판 숫자를 찍어 둠(없으면 지금 만듦)
        lp = os.path.join(ROOT, 'core', 'brief', 'lead', f'{ED}.json')
        old = jload(lp) if os.path.exists(lp) else None
        # 12/23: 편집장이 아침 차트 갱신 전에 만든 파일은 기준일이 하루 늦어 버려졌다(대장 업종 이름 빈 칸, 12/19·12/22 판) → 기준일이 판과 다르면 다시 만든다
        stale = not isinstance(old, dict) or str(old.get('asof') or '')[:10] != str(asof or '')[:10]
        if stale and not REH and not arg('--out'):
            import subprocess
            r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lead_sector.py'), '--date', ED],
                               timeout=120, check=False, capture_output=True, text=True)
            if r.returncode:
                print(f'대장 업종 판 못 만듦(끝 코드 {r.returncode}): {(r.stderr or "").strip()[:200]} — 옆칸은 숫자 없이 글만', file=sys.stderr)
        ld = jload(lp) if os.path.exists(lp) else None   # latest.json 대신 넣지 않음(12/12 GPT 검토 — 다른 날 숫자가 섞임)
        if isinstance(ld, dict) and ld.get('lead') and str(ld.get('asof') or '')[:10] == str(asof or '')[:10]:
            out['lead'] = ld
            o1 = (old or {}).get('lead') or {} if isinstance(old, dict) else {}
            if o1.get('id') and o1['id'] != ld['lead'].get('id'):   # 글(meaning.lead)은 옛 1위로 썼을 수 있음 — 막지 않고 알림만
                print(f"대장 업종이 바뀜: 글을 쓸 때 {o1.get('name')}({old.get('asof')}) → 잠글 때 {ld['lead'].get('name')}({ld.get('asof')}) — meaning.lead 글 확인", file=sys.stderr)
        elif isinstance(ld, dict):
            print(f"대장 업종 판 기준일 {ld.get('asof')} ≠ 판 {asof} — 붙이지 않음", file=sys.stderr)
    except Exception:  # noqa: BLE001
        pass
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import figure_check  # noqa: E402 — 풍향계 자료 읽는 길 하나(SEOKS_DATA → 옆 저장소 → seoks.app)
        w = figure_check.seoks('wind') or {}
        D = w.get('dates') or []
        W = w.get('w') or []
        d = str(asof or '')[:10]
        i = max((k for k, x in enumerate(D) if x <= d), default=-1)
        if i >= 0 and i < len(W) and W[i] is not None:
            out['wind'] = {'date': D[i], 'w': W[i]}
    except Exception:  # noqa: BLE001
        pass
    return out


def cmd_revise():
    old = jload(EDITION)
    if not old:
        print(f'공개 판 없음({ED}) — 수정판은 공개 뒤에만')
        return 1
    if not arg('--src'):
        print('--src 고친 판(파일·폴더)이 필요'); return 1
    midday = '--midday' in A   # 결정 15번 낮 개정판 — 08:40 늦은 재료 감사(index_diff.py late)에서 필수 발표·총평 결론을 바꿀 사건이 빠졌을 때만
    if midday:
        win = EDR.get('revise_window', ED, None) or {}
        until = str(win.get('until') or '13:00')
        n_mid = sum(1 for r in old.get('revisions') or [] if isinstance(r, dict) and r.get('kind') == '개정판')
        if NOW.strftime('%H:%M') >= until:
            print(f'개정판은 {until} KST 전까지만 — 이번 것은 다음 판 필수 이월로 기록(RUN-front 5-2절)'); return 1
        if n_mid >= int(win.get('max') or 1):
            print(f'개정판은 하루 {win.get("max") or 1}번 — 이미 냄. 다음 판 필수 이월로 기록'); return 1
    front, brief, where = load_src()
    front = front or old.get('front')
    brief = brief or old.get('brief')
    doc, res, hard = lock_doc(front, brief, where, 'revised', old)
    report(res, f'수정판 검사 {ED}')
    if hard and '--allow' not in A:
        print('막음: 수정판도 손 숫자·사실 칸 숫자 빠짐·틀 빠짐은 안 냄'); return 1
    hm = NOW.strftime('%H:%M')
    for k in ('no', 'published_at', 'late', 'locked_at', 'asof', 'sample', 'rehearsal', 'snap', 'layout'):
        if old.get(k) is not None and not (k == 'layout' and layout_of(ED) == 4):   # 12/29 호는 순위판으로 바꿔 냄
            doc[k] = old[k]
    doc['revisions'] = list(old.get('revisions') or []) + [{'at': hm, 'what': arg('--why') or arg('--what') or '고침',
                                                          **({'kind': '개정판'} if midday else {})}]
    if not REH:   # 고치기 전 판을 남긴다(12/28 대협의회) — editions/first/<판>-<몇 번째>.json
        jsave(os.path.join(os.path.dirname(EDITION), 'first', f'{ED}-{len(old.get("revisions") or [])}.json'), old)
    jsave(EDITION, doc)
    if not REH:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import release  # noqa: E402 — 같은 폴더
        release.write_index_hub(doc, OUT, NOW, revised=hm)
    print(f"{'개정판' if midday else '수정판'} {hm} · {os.path.relpath(EDITION, OUT)}" + ('' if REH else ' · index·hub.json 갱신'))
    return 0


def main():
    if '--weekly' in A:  # 석코노미(12/8 B 실행기): 브리프 잠금 코드는 건드리지 않고 weekly.py로 넘김
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import weekly  # noqa: E402
        return weekly.main([x for x in A if x != '--weekly'])
    if '--pre' in A:
        return cmd_pre()
    if '--lock' in A:
        return cmd_lock()
    if '--revise' in A:
        return cmd_revise()
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main())
