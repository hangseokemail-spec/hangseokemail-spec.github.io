#!/usr/bin/env python3
"""리포트 카드 — 한 번 읽고 모두가 나눠 쓴다(주문 O-hq-리포트10, 2026-12-08 석스님).

  19:01 "유료 리포트니 뭐니 하면서 알맹이 다 빼고 그냥 거죽만 얘기할거면 아예 다 빼.. 정확하고 구체적인 수치와 논리"
  19:08 "정말 중요한거는 매일 3개 정도만 너가 직접 하고 나머지는 계정 b든 제미나이든 맡겨.. 토큰 소모량 잘 유지하고.. 속도도 챙기고"
  19:09 "계정 b 용량 남고 내일 아침에 리셋이니 밀린 리포트들 요약 다 b에게 시켜서 카드로 만들어놔"
  한 번 읽은 리포트는 다른 곳(소화·브리프 기자·의장·석코노미·TOP100)에서 다시 읽지 않는다 — 모두 이 카드를 읽는다(원문은 카드가 모자랄 때만).

  python3 core/reports/card.py --ledger <seoks-ledger> --daily            # 그날 10편(daily10.py) 중 카드 없는 것
  python3 core/reports/card.py --ledger <seoks-ledger> --export-backlog   # 밀린 리포트 원문 글 → 원장 reports/cards/src/ (계정 B 몫)
  python3 core/reports/card.py --ledger <seoks-ledger> --import           # B·누구든 쓴 카드 검사·색인, 카드가 생긴 src 글은 지움
  python3 core/reports/card.py --ledger <seoks-ledger> --check            # 할 일 없으면 0(skip_if)

읽는 사람 나누기(daily)
  중요도 상위 3편 → Claude API judge 등급(core/models/roles.json — '전략실이 직접' 몫, 구독 A 사용량을 쓰지 않음)
  나머지 7편     → 제미나이(agy 구독, 원문 파일을 작업 폴더에 두고 읽힘) → 안 되면 Gemini API → 그래도 안 되면 Claude API work 등급
  밀린 것(backlog) → 계정 B(core/b/inbox 일감, 같은 틀로 카드를 써서 reports/cards/에)
카드(비공개 seoks-ledger reports/cards/<YYYY-MM>/<id>.json) — 틀은 SYS_CARD. 숫자는 코드가 원문에서 찾아 맞는지 표시(verified), 못 찾으면 뺀다.
  원문 문장을 옮기지 않는다(15단어 넘는 인용 금지) — 수치·논리·근거는 우리 말로 빠짐없이.
비용: 리포트 몫 하루 6달러·월 120달러(허브 core/reports/api/runs 합계). 넘으면 Claude 몫도 제미나이로 돌린다.
"""
import argparse, datetime as dt, glob, gzip, json, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))   # 이 파일이 든 허브(비용 기록·공개 Lens를 같은 저장소에 커밋)
sys.path.insert(0, HERE)
KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)
TODAY = NOW.strftime('%Y-%m-%d')
STORE = os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'share', 'reports')
RUNS = os.path.join(HUB, 'core', 'reports', 'api', 'runs')
DAY_CAP, MONTH_CAP = 6.0, 120.0
CLAUDE_N = int(os.environ.get('CARD_CLAUDE_N', '3'))
MAX_CHARS = 140000      # 원문 글 상한(약 100쪽) — 넘으면 앞 70%·뒤 30%를 남김(결론·전망이 뒤에 있어서)

SYS_CARD = """너는 증권사 리포트를 한 번 끝까지 읽고, 다른 사람이 원문을 다시 읽지 않아도 되게 '리포트 카드'를 만드는 분석가다.
독자는 미국 주식 투자자이고, 여러 리포트의 카드를 모아 '세상을 보는 일관된 논리'를 만든다. 그래서 거죽(목차·일반론) 말고 알맹이를 남긴다:
이 리포트만의 주장, 그 주장을 받치는 구체적 수치, 숫자에서 결론으로 가는 인과 사슬, 시장 생각과 다른 점, 틀릴 조건.

규칙
- 원문에 있는 것만. 숫자를 만들지 않는다. 숫자마다 쪽(p)과 기준 시점·단위를 붙인다. 추정치(증권사 전망)와 실적치를 구분한다(kind).
- 원문 문장을 옮기지 않는다 — 한국어로 다시 쓴다(인용이 꼭 필요하면 15단어 미만, quote 칸에만).
- 한다체. 회사·지표 이름은 한국어(티커 병기 가능).
- 미국 시장·미국 기업에 닿는 내용을 먼저. 국내 내용은 미국과 이어질 때만.

출력: JSON 하나만
{
 "thesis": "이 리포트가 결국 말하는 것 — 완결된 한 문장(제목 되풀이 금지)",
 "why_now": "왜 지금 이 말을 하나(촉발 사건·데이터) 한 문장",
 "chain": [{"step": "인과 고리 한 단계(원인→결과)", "nums": ["n1","n3"]}],          // 3~6단계, 숫자 id로 근거를 단다
 "nums": [{"id":"n1","what":"무엇","value":"원문 표기 그대로의 숫자(예 1,250 / 38.5)","unit":"억달러|%|배|…","period":"2026E|3Q26|2027년|…","kind":"actual|estimate|target","p":12,"ko":"한국어 한 문장"}],   // 8~15개, 결론을 받치는 것 위주
 "calls": [{"what":"검증 가능한 예측","target":"수치·방향","by":"기한(YYYY-MM 또는 분기)","nums":["n4"]}],   // 날짜·숫자가 있는 예측만, 없으면 []
 "vs_consensus": "시장 통념·컨센서스와 다른 점 한두 문장(없으면 '같음' + 이유)",
 "counter": "이 논리가 틀리려면 무엇이 보여야 하나 — 지표·문턱으로",
 "risks": ["리포트가 스스로 든 위험 2~4개"],
 "tickers": ["NVDA","MU"],                 // 미국 상장 티커 위주, 리포트가 직접 다룬 것만
 "sectors": ["반도체","전력"],
 "tags": ["AI 설비투자 지속성","메모리 가격 사이클"],   // 이 리포트가 답하는 '현상' 질문 2~4개 — 다른 리포트와 묶는 열쇠(일반적인 말로)
 "stance": {"view":"강세|약세|중립|혼재","on":"무엇에 대해"},
 "grade_note": "이 리포트의 근거가 얼마나 단단한가 한 줄(1차 자료·자체 조사·단순 인용 등)"
}"""

AXIS_W = {'ai_infra': 3, 'energy': 2, 'software': 2, 'defense': 1, 'health': 1, 'other': 0}


def jload(p, d):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def jsave(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    json.dump(o, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def card_path(ledger, cid):
    return os.path.join(ledger, 'reports', 'cards', f'20{cid[2:4]}-{cid[4:6]}', f'{cid}.json')


BACKLOG_CHARS = 80000   # 밀린 리포트는 약 50쪽 분량까지(B 사용량 — 녹취 75KB ≈ 5%를 넘지 않게)


def clip(txt, cap=None):
    cap = cap or MAX_CHARS
    if len(txt) <= cap:
        return txt
    a, b = int(cap * 0.7), int(cap * 0.3)
    return txt[:a] + '\n\n[… 가운데 줄임 …]\n\n' + txt[-b:]


def paged(txt):
    """pdftotext 쪽 나눔(\\f)마다 [p N] 머리를 붙여 모델이 쪽을 적게 한다."""
    return '\n'.join(f'[p {i}]\n{pg.strip()}' for i, pg in enumerate(txt.split('\f'), 1) if pg.strip())


def numkey(s):
    return re.sub(r'[^0-9.]', '', str(s or '')).strip('.')


def verify(card, txt):
    """숫자마다 원문에 같은 숫자가 있는지(쉼표·공백 무시). 없으면 뺀다 — 근거 없는 숫자가 논리 장부로 들어가지 않게."""
    flat = re.sub(r'[,\s]', '', txt)
    keep, drop = [], []
    for n in card.get('nums') or []:
        k = numkey(n.get('value'))
        if k and (k in flat or k.rstrip('0').rstrip('.') in flat):
            n['verified'] = True
            keep.append(n)
        else:
            drop.append(n.get('id'))
    card['nums'] = keep
    ids = {n.get('id') for n in keep}
    for c in card.get('chain') or []:
        c['nums'] = [x for x in c.get('nums') or [] if x in ids]
    for c in card.get('calls') or []:
        c['nums'] = [x for x in c.get('nums') or [] if x in ids]
    card['check'] = {'nums_ok': len(keep), 'nums_dropped': drop, 'ok': len(keep) >= 3 and bool(card.get('thesis'))}
    return card


# ───────────────────────── 읽는 사람 ─────────────────────────
def spent(prefix):
    tot = 0.0
    for p in glob.glob(os.path.join(RUNS, NOW.strftime('%Y-%m'), '*.json')):
        if os.path.basename(p).startswith(prefix):
            m = re.search(r'-(\d+\.\d+)\.json$', p)
            tot += float(m.group(1)) if m else 0
    return tot


def budget_ok(expect=1.0):
    return spent(NOW.strftime('%d')) + expect <= DAY_CAP and spent('') + expect <= MONTH_CAP


def tier(t):
    r = jload(os.path.join(HUB, 'core', 'models', 'roles.json'), {})
    return ((r.get('tiers') or {}).get(t) or {}).get('model') or {'top': 'claude-fable-5-2', 'judge': 'claude-opus-5-5', 'work': 'claude-sonnet-5-5'}[t]


def claude_read(meta, txt, t='judge'):
    sys.path.insert(0, os.path.join(HUB, 'chart', 'tools'))
    import claude_api as CA
    m = CA.Meter('report-card', meta['id'])
    src = f"[리포트] {meta.get('broker')} · {meta.get('title')} · {meta.get('date')} · {meta.get('pages')}쪽\n\n{paged(clip(txt))}"
    t0 = time.time()
    raw = CA.call(m, f"{meta['id']} 카드", tier(t), [SYS_CARD], [src, '위 리포트로 리포트 카드 JSON 하나.'], max_tokens=20000, think_budget=4000)
    save_cost(m, meta['id'], time.time() - t0)
    return CA.parse_json(raw), f'claude-{t}'


def save_cost(m, cid, sec):
    if not m.calls:
        return
    tok = {k: sum(c[k] for c in m.calls) for k in ('in', 'out', 'cache_write', 'cache_read')}
    name = f"{NOW.strftime('%d%H%M%S')}-card-{cid[-6:]}-{m.usd:.3f}.json"
    jsave(os.path.join(RUNS, NOW.strftime('%Y-%m'), name),
          {'at': NOW.isoformat(timespec='seconds'), 'app': 'reports', 'service': 'claude_api', 'job': 'report-card', 'target': cid, 'usd': m.usd,
           'sec': round(sec), 'tokens_in': tok['in'] + tok['cache_write'] + tok['cache_read'], 'tokens_out': tok['out'], 'tokens': tok,
           'models': sorted({c['model'] for c in m.calls})})


def gemini_read(meta, txt):
    """agy(구독) — 원문 파일을 작업 폴더에 두고 읽게 한다(명령줄 글자 한도 때문). 안 되면 Gemini API에 원문을 붙여 보냄."""
    sys.path.insert(0, os.path.join(HUB, 'core', 'agents', 'tasks'))
    os.environ.setdefault('AGENT_TASKS_BUDGET_S', '7200')   # run.py의 시간 예산(36분)은 일감 통로용 — 카드·장부 작업은 넉넉히
    import run as R
    work = tempfile.mkdtemp(prefix='card-')
    open(os.path.join(work, 'report.txt'), 'w', encoding='utf-8').write(paged(clip(txt)))
    prompt = (SYS_CARD + f"\n\n[리포트] {meta.get('broker')} · {meta.get('title')} · {meta.get('date')} · {meta.get('pages')}쪽\n"
              "원문은 이 작업 폴더의 report.txt다([p N]이 쪽 번호). 파일을 끝까지 읽고 위 틀의 JSON 하나만 답한다.")
    exe = shutil.which('agy') or os.path.expanduser('~/.local/bin/agy')
    if os.path.exists(exe):
        env = {k: v for k, v in os.environ.items() if k not in ('GEMINI_API_KEY', 'GEMINI_RESEARCH_KEY', 'GOOGLE_API_KEY')}
        try:
            r = subprocess.run(R.agy_cmd(['-p', prompt, '--output-format', 'json', '--print-timeout', '540s']), cwd=work, env=env,
                               stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=600)
            out = r.stdout or ''
            try:
                j = json.loads(out)
                out = j.get('result') or j.get('response') or j.get('text') or out if isinstance(j, dict) else out
            except ValueError:
                pass
            data = R.jfrom(out if isinstance(out, str) else json.dumps(out, ensure_ascii=False))
            if isinstance(data, dict) and data.get('thesis'):
                shutil.rmtree(work, ignore_errors=True)
                return data, 'gemini-cli'
            print(f"  {meta['id']}: agy 답이 틀과 다름 rc={r.returncode} — API로")
        except subprocess.TimeoutExpired:
            print(f"  {meta['id']}: agy 시간 넘음 — API로")
    shutil.rmtree(work, ignore_errors=True)
    full = SYS_CARD + f"\n\n[리포트] {meta.get('broker')} · {meta.get('title')} · {meta.get('date')} · {meta.get('pages')}쪽\n\n" + paged(clip(txt))
    res = R.run_gemini_api(full + '\n\n위 리포트로 리포트 카드 JSON 하나만.', 'json', 600)
    if res.get('data') and isinstance(res['data'], dict) and res['data'].get('thesis'):
        return res['data'], 'gemini-api:' + str(res.get('model'))
    return None, 'gemini 실패: ' + str(res.get('error'))[:120]


def importance(p):
    return (p.get('us', 0) / 10) + min(p.get('pages', 0), 100) / 20 + AXIS_W.get(p.get('axis'), 0) + (2 if p.get('speakers') else 0)


def make_card(meta, txt, reader):
    if reader == 'claude':
        if budget_ok(1.0):
            try:
                c, who = claude_read(meta, txt, 'judge')
                if c:
                    return c, who
            except Exception as e:  # noqa: BLE001
                print(f"  {meta['id']}: Claude 실패 {type(e).__name__} — 제미나이로")
        else:
            print(f"  {meta['id']}: 리포트 API 몫 상한 — 제미나이로")
    c, who = gemini_read(meta, txt)
    if c:
        return c, who
    if budget_ok(0.5):
        try:
            return claude_read(meta, txt, 'work')
        except Exception as e:  # noqa: BLE001
            return None, f'모두 실패({who}; claude-work {type(e).__name__})'
    return None, who


def finish(ledger, meta, card, who, txt):
    card = verify(card, txt)
    card.update({'id': meta['id'], 'title': meta.get('title'), 'broker': meta.get('broker'), 'date': meta.get('date'), 'pages': meta.get('pages'),
                 'axis': meta.get('axis'), 'us': meta.get('us'), 'speakers': meta.get('speakers', []), 'drive': meta.get('drive'),
                 'url': meta.get('url'), 'reader': who, 'made_at': NOW.isoformat(timespec='minutes')})
    jsave(card_path(ledger, meta['id']), card)
    index_add(ledger, card)
    return card


def index_add(ledger, card):
    p = os.path.join(ledger, 'reports', 'cards', 'index.json')
    idx = jload(p, {'about': '리포트 카드 색인 — 모두가 이 카드를 읽는다(원문 다시 읽지 않음). used_by = 카드를 쓴 곳(쓰임 장부)', 'cards': {}})
    old = idx['cards'].get(card['id'], {})
    idx['cards'][card['id']] = {'title': card.get('title'), 'broker': card.get('broker'), 'date': card.get('date'), 'pages': card.get('pages'),
                                'axis': card.get('axis'), 'tags': card.get('tags', []), 'tickers': card.get('tickers', []),
                                'thesis': card.get('thesis'), 'reader': card.get('reader'), 'ok': card.get('check', {}).get('ok'),
                                'made_at': card.get('made_at'), 'used_by': old.get('used_by', [])}
    idx['updated'] = NOW.isoformat(timespec='minutes')
    jsave(p, idx)


# ───────────────────────── 중복 막기(owner.py, 12/9 석스님 15:03) ─────────────────────────
# job report_card · key = 리포트 id(파일 이름). 서버 코드는 제미나이 먼저→API로 자리를 스스로 고르니 주인 칸은 보지 않고(own=False)
# 선점(파일만)·끝난 장부(core/ops/done/report_card.jsonl)만 — 세션(예약 ①)·B·제미나이 몫이 같은 카드를 다시 만들지 않게.
OWN_JOB, OWN_BY = 'report_card', 'server:report-card'


def own_take(cid):
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
        import owner
    except Exception:  # noqa: BLE001
        return True, None
    return owner.take(OWN_JOB, cid, OWN_BY, own=False, local=True)


def own_end(cid, ok, by=OWN_BY):
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
        import owner
        (owner.done if ok else owner.release)(OWN_JOB, cid, by, local=True)
    except Exception:  # noqa: BLE001
        pass


# ───────────────────────── 모드 ─────────────────────────
def todo_daily(ledger):
    out = []
    for p in sorted(glob.glob(os.path.join(ledger, 'reports', 'daily10', '20*.json')))[-3:]:
        for r in jload(p, {}).get('picks', []):
            if not os.path.exists(card_path(ledger, r['id'])):
                out.append(r)
    return out


def cmd_daily(a):
    picks = todo_daily(a.ledger)
    if not picks:
        print('카드 만들 리포트 없음'); return
    order = sorted(picks, key=importance, reverse=True)
    n_ok = 0
    for i, meta in enumerate(order):
        tp = os.path.join(STORE, meta.get('text') or '')
        if not meta.get('text') or not os.path.exists(tp):
            print(f"  {meta['id']}: 원문 글 없음 — 건너뜀"); continue
        ok, why = own_take(meta['id'])
        if not ok:
            print(f"  {meta['id']}: 건너뜀(중복 막기 — {why})"); continue
        good = False
        try:
            txt = open(tp, encoding='utf-8', errors='replace').read()
            reader = 'claude' if i < CLAUDE_N else 'gemini'
            card, who = make_card(meta, txt, reader)
            if not card:
                print(f"  {meta['id']}: 카드 실패 — {who}"); continue
            c = finish(a.ledger, meta, card, who, txt)
            good = True
        finally:
            own_end(meta['id'], good)
        n_ok += 1
        print(f"  {meta['id']} [{who}] 숫자 {c['check']['nums_ok']}개 확인 · {str(c.get('thesis'))[:60]}")
    print(f'카드 {n_ok}/{len(picks)}장')


def cmd_export(a):
    """밀린 리포트(20쪽↑·미국, 아직 카드 없음·하루 10편에 안 든 것) → 원장 reports/cards/src/<id>.txt.gz + backlog.json(계정 B 몫).
    여기 든 리포트는 daily10 state.picked에 'backlog'로 적어 다시 고르지 않는다(한 번 받은 것 두 번 쓰지 않기)."""
    import daily10 as P
    st_p = os.path.join(a.ledger, 'reports', 'daily10', 'state.json')
    st = jload(st_p, {'picked': {}, 'pool': {}, 'seen': {}})
    for k in ('picked', 'pool', 'seen'):
        st.setdefault(k, {})
    picked_same = {v.get('same') for v in st['picked'].values()}
    sp = P.speakers()
    metas = P.from_backlog(a.ledger, st) + P.from_telegram(a.ledger) + [dict(v) for v in st['pool'].values()]
    seen_same, rows = set(), []
    for m in metas:
        if not os.path.exists(m.get('path') or ''):
            continue
        same = P.same_key(m.get('broker'), m.get('title'))
        if m['key'] in st['picked'] or same in picked_same or same in seen_same:
            continue
        c = P.examine(m['path'], m, sp)
        if not c['ok']:
            continue
        seen_same.add(same)
        c['same'] = same
        rows.append(c)
    rows.sort(key=importance, reverse=True)
    rows = rows[:a.max]
    n_b = a.b_n
    D = os.path.join(a.ledger, 'reports', 'cards', 'src')
    os.makedirs(D, exist_ok=True)
    man = jload(os.path.join(a.ledger, 'reports', 'cards', 'backlog.json'), {'about': '계정 B가 카드로 만들 밀린 리포트 — src/<id>.txt.gz 원문 글, 카드는 reports/cards/<YYYY-MM>/<id>.json', 'items': []})
    have = {x['id'] for x in man['items']}
    for i, c in enumerate(rows):
        cid = P.pick_id(c)
        if cid in have:
            continue
        txt = P.pdf_text(c['path'])
        with gzip.open(os.path.join(D, cid + '.txt.gz'), 'wt', encoding='utf-8') as f:
            f.write(paged(clip(txt, BACKLOG_CHARS)))
        item = {'id': cid, 'key': c['key'], 'title': c.get('title'), 'broker': c.get('broker'), 'date': c.get('date'), 'pages': c['pages'],
                'us': c['us'], 'axis': c['axis'], 'speakers': c.get('speakers', []), 'url': c.get('url'), 'drive': c.get('drive'),
                'src': f'reports/cards/src/{cid}.txt.gz', 'chars': len(txt), 'status': '대기',
                'who': 'B' if i < n_b else 'gemini'}   # 중요한 앞 n_b편은 계정 B(클로드), 나머지는 제미나이(서버 --backlog-gemini)
        man['items'].append(item)
        st['picked'][c['key']] = {'id': cid, 'same': c['same'], 'date': 'backlog ' + TODAY, 'title': c.get('title')}
        st['pool'].pop(c['key'], None)
    man['updated'] = man['exported_at'] = NOW.isoformat(timespec='minutes')
    jsave(os.path.join(a.ledger, 'reports', 'cards', 'backlog.json'), man)
    jsave(st_p, st)
    print(f"밀린 리포트 {sum(1 for x in man['items'] if x['status'] == '대기')}편 대기(이번에 더함 {len(rows)}) — 계정 B 몫")


def cmd_import(a):
    """누가 쓴 카드든(B·채팅) 검사·색인. 원문 글(src)과 숫자를 대조해 verified를 붙이고, 카드가 된 src 글은 지운다."""
    man_p = os.path.join(a.ledger, 'reports', 'cards', 'backlog.json')
    man = jload(man_p, {'items': []})
    by = {x['id']: x for x in man['items']}
    n = 0
    for p in sorted(glob.glob(os.path.join(a.ledger, 'reports', 'cards', '20*', '*.json'))):
        c = jload(p, None)
        if not isinstance(c, dict) or (c.get('check') or {}).get('imported'):
            continue
        cid = c.get('id') or os.path.basename(p)[:-5]
        it = by.get(cid)
        src = os.path.join(a.ledger, it['src']) if it else None
        if src and os.path.exists(src):
            txt = gzip.open(src, 'rt', encoding='utf-8').read()
            c = verify(c, txt)
            for k in ('title', 'broker', 'date', 'pages', 'axis', 'us', 'speakers', 'drive', 'url'):
                c.setdefault(k, it.get(k))
            c['id'] = cid
            c.setdefault('reader', 'claude-b')
            c.setdefault('made_at', NOW.isoformat(timespec='minutes'))
            if c['check']['ok']:
                os.remove(src)
                it['status'] = '카드'
            else:
                it['status'] = '다시(숫자 부족)'
        c.setdefault('check', {})['imported'] = NOW.isoformat(timespec='minutes')
        jsave(p, c)
        index_add(a.ledger, c)
        if (c.get('check') or {}).get('ok'):
            own_end(cid, True, f"claude_session:{c.get('reader') or 'import'}")   # B·채팅이 쓴 카드도 끝난 장부에(다시 안 만들게)
        n += 1
    man['updated'] = NOW.isoformat(timespec='minutes')
    if man.get('items'):
        jsave(man_p, man)
    left = sum(1 for x in man.get('items', []) if x['status'] != '카드')
    print(f'카드 색인 {n}장 · 밀린 리포트 남음 {left}편')


def cmd_backlog_gemini(a):
    """밀린 리포트 중 who=gemini(또는 B가 못 한 지 하루 지난 것)를 제미나이로 카드화 — 한 회 a.max편."""
    man_p = os.path.join(a.ledger, 'reports', 'cards', 'backlog.json')
    man = jload(man_p, {'items': []})
    stale = (NOW - dt.timedelta(hours=36)).isoformat(timespec='minutes')
    todo = [x for x in man['items'] if x['status'] in ('대기', '다시(숫자 부족)') and (x.get('who') == 'gemini' or str(man.get('exported_at', '')) < stale)
            and not os.path.exists(card_path(a.ledger, x['id']))][:a.max]
    n = 0
    for it in todo:
        src = os.path.join(a.ledger, it['src'])
        if not os.path.exists(src):
            continue
        ok, why = own_take(it['id'])
        if not ok:
            print(f"  {it['id']}: 건너뜀(중복 막기 — {why})"); continue
        good = False
        try:
            txt = gzip.open(src, 'rt', encoding='utf-8').read()
            c, who = gemini_read(it, txt)
            if not c:
                print(f"  {it['id']}: {who}"); continue
            c = finish(a.ledger, it, c, who, txt)
            c['check']['imported'] = NOW.isoformat(timespec='minutes')
            jsave(card_path(a.ledger, it['id']), c)
            good = bool(c['check']['ok'])   # 숫자 부족이면 끝난 장부에 안 적음(다시 하게)
        finally:
            own_end(it['id'], good)
        it['status'] = '카드' if c['check']['ok'] else '다시(숫자 부족)'
        if c['check']['ok']:
            os.remove(src)
        n += 1
        print(f"  {it['id']} [{who}] 숫자 {c['check']['nums_ok']} · {str(c.get('thesis'))[:60]}")
    jsave(man_p, man)
    print(f"제미나이 밀린 카드 {n}/{len(todo)}장 · 남음 {sum(1 for x in man['items'] if x['status'] != '카드')}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', default='.')
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--daily', action='store_true')
    g.add_argument('--export-backlog', action='store_true')
    g.add_argument('--import', dest='imp', action='store_true')
    g.add_argument('--backlog-gemini', action='store_true')
    g.add_argument('--check', action='store_true')
    ap.add_argument('--max', type=int, default=150)
    ap.add_argument('--b-n', type=int, default=25, help='밀린 리포트 중 계정 B가 맡을 앞쪽 편수')
    a = ap.parse_args()
    if a.check:
        sys.exit(0 if not todo_daily(a.ledger) else 1)
    if a.daily:
        cmd_daily(a)
    elif a.export_backlog:
        cmd_export(a)
    elif a.backlog_gemini:
        cmd_backlog_gemini(a)
    else:
        cmd_import(a)


if __name__ == '__main__':
    main()
