#!/usr/bin/env python3
"""지수 변경 놓침 막기 — 선정 때 발표 식별자 집합 보관 → 06:20·07:40 수집 뒤 차집합 (GPT 검토 반영 결정 8번, 2026-12-13).

범위(rules_by_date.json index_scope, 12/15 판부터) = '판 08:30 기준 36시간' ∪ '직전 성공 잠금(core/brief/locked/<앞 판>.json locked_at) 이후 미처리'.
미처리 = 앞 판 잠긴 글(title·fact·grid.title)이 그 발표를 다루지 않은 것(index_watch.mentions — 티커 또는 지수 이름+변경 낱말).
토요일 판 → 화요일 판처럼 36시간이 비는 휴간 구간도 '직전 잠금 이후'로 메운다.

    python3 core/brief/tools/index_diff.py scope --date D                      # 그 판 범위의 발표 목록(지수별 묶음)
    python3 core/brief/tools/index_diff.py diff  --date D --slate D/slate.json [--front H] [--out D/index-diff.json]
        # slate의 index_ids(05:40 선정 때 본 발표)와 지금 index_changes.json 범위의 차집합 → 편집 진행이 누락분만 배정
        # 끝 코드 0 = 새 발표 없음(또는 대기판이 이미 다룸) · 2 = 배정할 새 발표 있음(목록 출력)
    python3 core/brief/tools/index_diff.py late  --date D [--out …]          # 08:40 늦은 재료 감사 — 잠긴(공개) 판이 범위 발표를 다뤘나 → 낮 개정판 후보
    python3 core/brief/tools/index_diff.py watch [--now HH:MM]              # 서버 index-watch 06:20·07:40 줄 끝(토큰 0): 오늘 판 slate가 있으면 diff → draft/<판>/index-diff-<HHMM>.json, 배정할 것이 있으면 hq 편지
    python3 core/brief/tools/index_diff.py late  --date D --out … --letter core/signal/hq/inbox   # 서버 brief-late-audit 08:40 — 끝 코드 2면 낮 개정판 줄(brief-revise-<MMDD> --midday) 초안을 담은 hq 편지
    python3 core/brief/tools/index_diff.py selftest
코드는 순서·목록만 낸다(판단 문장 없음). 표준 라이브러리만.
"""
import argparse
import datetime as dt
import glob
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import edrules  # noqa: E402

INDEX_FILE = os.path.join(HUB, 'core', 'data', 'index_changes.json')
LOCKED = os.path.join(HUB, 'core', 'brief', 'locked')
EDITIONS = os.path.join(HUB, 'core', 'brief', 'editions')
KST = dt.timezone(dt.timedelta(hours=9))
_IX = [None]


def ix():
    if _IX[0] is None:
        spec = importlib.util.spec_from_file_location('index_watch', os.path.join(HUB, 'core', 'data', 'index_watch.py'))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _IX[0] = m
    return _IX[0]


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


class InputError(Exception):
    pass


def load_index(path=None):
    """지수 수집 파일 — 없거나 깨지면 InputError(‘새 발표 없음’과 구별, 두 번째 시각 GPT·제미나이 2)."""
    p = path or INDEX_FILE
    try:
        d = json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError) as e:
        raise InputError(f'지수 파일 못 읽음 {p}: {type(e).__name__}')
    if not isinstance(d, dict) or not isinstance(d.get('items'), list):
        raise InputError(f'지수 파일 모양 틀림 {p}(items 목록 없음)')
    return d


def parse_pub(s):
    """발표 시각 → 시간대 있는 datetime 또는 None(시간대 없거나 깨짐 — 입력 오류로 따로 보고)."""
    try:
        t = dt.datetime.fromisoformat(str(s))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else None


def texts_of(front):
    out = []
    for h in (front or {}).get('hot') or []:
        if not isinstance(h, dict):
            continue
        fact = h.get('fact')
        parts = [h.get('title')] + (list(fact) if isinstance(fact, list) else [fact])
        if isinstance(h.get('grid'), dict):
            parts.append(h['grid'].get('title'))
        out.append(' '.join(str(x) for x in parts if x))
    return out


def prev_lock(ed, locked_dir=LOCKED):
    """판 ed 앞의 마지막 성공 잠금 → (판 날짜, locked_at datetime, front) 또는 (None, None, None)."""
    names = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(locked_dir, '????-??-??.json')))
    for n in reversed([n for n in names if n < str(ed)[:10]]):   # 깨진 최신 파일은 건너뛰고 그 앞의 유효한 잠금(두 번째 시각 4)
        d = jload(os.path.join(locked_dir, n + '.json'), None)
        if not isinstance(d, dict) or not isinstance(d.get('front'), dict):
            continue
        try:
            at = dt.datetime.fromisoformat(d.get('locked_at'))
            at = at if at.tzinfo else at.replace(tzinfo=KST)   # 잠금 시각은 우리 코드가 KST로 씀
        except (TypeError, ValueError):
            continue
        return n, at, d['front']
    return None, None, None


def covers(g, text):
    """이 발표(묶음)를 글이 다뤘나 — 티커가 있는 발표는 티커가 글에 있어야(같은 지수의 다른 편입 기사로 대신하지 않게), 없으면 지수 이름+변경 낱말."""
    import re
    tk = g.get('tickers') or []
    if tk:
        return any(re.search(rf'(?<![A-Za-z]){re.escape(t)}(?![A-Za-z])', str(text or '')) for t in tk)
    return ix().mentions(g, text)


def _group_of(x):
    return {'index': x.get('index'), 'tickers': x.get('tickers') or [],
            'aliases': list(getattr(ix(), 'ALIASES', {}).get(x.get('index'), [x.get('index')]))}


def scope_items(ed, doc=None, locked_dir=LOCKED, upper=None):
    """판 범위 발표(dict 목록, id 중복 없음) — 36시간 ∪ 직전 성공 잠금 이후 미처리. 각 항목에 'why': '36h'|'since_lock'.
    upper: 위 끝(기본 판 08:30 — 08:40 감사는 감사 시각까지, 두 번째 시각 3). 시간대 없는 pub는 meta['bad']로."""
    doc = doc if doc is not None else load_index()
    sc = edrules.get('index_scope', ed, None) or {'hours': 36, 'since_last_lock': False}
    ref = ix().edition_ref(ed)
    top = max(ref, upper) if upper else ref
    lo = ref - dt.timedelta(hours=int(sc.get('hours') or 36))
    p_ed, p_at, p_front = prev_lock(ed, locked_dir) if sc.get('since_last_lock') else (None, None, None)
    p_texts = texts_of(p_front)
    out, seen, bad = [], set(), []
    for x in doc.get('items') or []:
        pub = parse_pub(x.get('pub'))
        if pub is None:
            bad.append(x.get('id'))
            continue
        if not x.get('id') or x['id'] in seen or pub > top or ix().NOISE.search(str(x.get('title') or '')):   # 거르는 말이 늘기 전에 담긴 것도 뺀다
            continue
        why = None
        if pub >= lo:
            why = '36h'
        elif p_at is not None and pub >= p_at and not any(covers(_group_of(x), t) for t in p_texts):
            why = 'since_lock'
        if why:
            seen.add(x['id'])
            out.append(dict(x, why=why if pub <= ref else 'after_ref'))
    if bad:
        print(f'index_diff: 발표 시각(시간대) 못 읽음 {len(bad)}건 — {bad[:5]}', file=sys.stderr)
    return out, {'ref': ref.isoformat(timespec='minutes'), 'lo': lo.isoformat(timespec='minutes'), 'prev_lock': p_ed, 'bad_pub': bad,
                 'prev_lock_at': p_at.isoformat(timespec='minutes') if p_at else None}


def _grp(ed, its, upper=None):
    """발표 목록 → 지수별 묶음(for_edition 모양). upper가 판 08:30보다 늦으면 그 시각을 기준으로(늦은 감사)."""
    if not its:
        return []
    if upper is None:
        return ix().for_edition(ed, doc={'items': its}, hours=24 * 60)
    keep = ix().edition_ref
    try:
        ix().edition_ref = lambda e: max(keep(e), upper)
        return ix().for_edition(ed, doc={'items': its}, hours=24 * 60)
    finally:
        ix().edition_ref = keep


def groups(ed, doc=None, locked_dir=LOCKED):
    """brief_select·checks가 쓰는 지수별 묶음(index_watch.for_edition 모양) — 범위만 '36시간 ∪ 직전 잠금 이후 미처리'로."""
    its, _ = scope_items(ed, doc, locked_dir)
    return _grp(ed, its)


def split_covered(its, texts):
    """발표 하나씩 다뤘나 판정(묶음 전체가 아니라 — 두 번째 시각 1) → (미처리, 다룸)."""
    todo, done = [], []
    for x in its:
        (done if any(covers(_group_of(x), t) for t in texts) else todo).append(x)
    return todo, done


def ids(ed, doc=None, locked_dir=LOCKED):
    return sorted(x['id'] for x in scope_items(ed, doc, locked_dir)[0])


def diff(ed, slate_doc, front=None, doc=None, locked_dir=LOCKED):
    """slate가 본 발표(index_ids) 밖의 새 발표 → 지수별 [{index, tier, kinds, ids, tickers, rep, covered}]. covered = 대기판이 이미 다룸."""
    seen = set((slate_doc or {}).get('index_ids') or [])
    its, meta = scope_items(ed, doc, locked_dir)
    new = [x for x in its if x['id'] not in seen]
    todo, done = split_covered(new, texts_of(front))
    g = [dict(x, covered=False) for x in _grp(ed, todo)] + [dict(x, covered=True) for x in _grp(ed, done)]
    return g, dict(meta, seen=len(seen), now=len(its), new=len(new))


def late(ed, doc=None, locked_dir=LOCKED, editions=EDITIONS, now=None):
    """08:40 늦은 재료 감사 — 잠긴(공개) 판이 범위의 발표를 다뤘나(위 끝 = 감사 시각, 발행 뒤 08:31~ 발표 포함). → (miss 묶음, meta)."""
    e = jload(os.path.join(editions, f'{ed}.json')) or jload(os.path.join(locked_dir, f'{ed}.json')) or {}
    now = now or dt.datetime.now(KST)
    its, _ = scope_items(ed, doc, locked_dir, upper=now)
    todo, _d = split_covered(its, texts_of(e.get('front')))
    g = _grp(ed, its, now)
    miss = _grp(ed, todo, now)
    revs = [r for r in e.get('revisions') or [] if isinstance(r, dict) and r.get('kind') == '개정판']
    win = edrules.get('revise_window', ed, None) or {}
    return miss, {'edition': bool(e), 'groups': len(g), 'major_miss': sum(1 for x in miss if x.get('tier') == 'major'),
                  'revised_today': len(revs), 'revise_max': win.get('max', 1), 'revise_until': win.get('until', '13:00')}


LETTERS = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox')
DRAFT = os.path.join(HUB, 'core', 'brief', 'draft')
HOLD = os.path.join(HUB, 'core', 'brief', 'hold')
WATCH_SLOTS = ('06:20', '07:40')   # index-watch 회차 중 판 만들기 전(06:20)·잠금 전(07:40)만 — 12:40·21:40·05:20은 diff 안 함


def _md_groups(gs):
    out = []
    for g in gs:
        tk = ', '.join(g.get('tickers') or []) or '-'
        out.append(f"- {g.get('index')}({g.get('tier')}) · {'·'.join(g.get('kinds') or [])} · 티커 {tk} · id {', '.join(g.get('ids') or [])}" +
                   (f" — {g['rep'].get('title')}" if isinstance(g.get('rep'), dict) and g['rep'].get('title') else ''))
    return '\n'.join(out) or '- (없음)'


def write_letter(folder, stamp, slug, title, body, urgent=True):
    """hq 편지 한 장 — 이름은 실행 분이 아니라 판·회차로 고정(stamp=YYYYMMDD-HHMM), 같은 이름이 있으면 덮지 않음(재시도 중복 막기 — 두 번째 시각).
    임시 파일에 다 쓴 뒤 덮어쓰지 않는 이름으로 건다."""
    os.makedirs(folder, exist_ok=True)
    p = os.path.join(folder, f"{stamp}-{slug}.md")
    if os.path.exists(p):
        return p
    head = f"# {title}\n- 보낸 곳: 서버(index_diff.py) · 받는 곳: hq · 급함: {'즉시' if urgent else '다음 정기'} · 종류: 알림\n\n"
    tmp = p + f'.{os.getpid()}.tmp'
    open(tmp, 'w', encoding='utf-8').write(head + body.rstrip() + '\n')
    try:
        os.link(tmp, p)
    except FileExistsError:
        pass
    finally:
        os.unlink(tmp)
    return p


def write_json(path, doc):
    """결과 JSON — 임시 파일 후 교체(편지보다 먼저 — 두 번째 시각)."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + f'.{os.getpid()}.tmp'
    open(tmp, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    os.replace(tmp, path)


def slot_of(now):
    """회차 — RUNNER_SLOT(KST HH:MM)이 있으면 그것, 없으면 벽시계를 창으로(06:20~07:39 → 06:20, 07:40~08:59 → 07:40). 형식이 깨졌으면 ValueError."""
    rs = os.environ.get('RUNNER_SLOT')
    if rs:
        try:
            dt.datetime.strptime(rs, '%H:%M')
        except ValueError:
            raise InputError(f'RUNNER_SLOT 형식 틀림({rs!r}) — HH:MM이어야')
        return rs
    hm = now.strftime('%H:%M')
    if '06:20' <= hm < '07:40':
        return '06:20'
    if '07:40' <= hm < '09:00':
        return '07:40'
    return hm


def revise_job(ed, now=None):
    """낮 개정판 한 번짜리 작업 줄 초안(jobs.json에 넣을 모양 — 기존 brief-revise-<MMDD>와 같음 + --midday)."""
    now = now or dt.datetime.now(KST)
    win = edrules.get('revise_window', ed, None) or {}
    until = win.get('until', '13:00')
    mmdd = ed[5:7] + ed[8:10]
    return {'name': f'brief-revise-{mmdd}', 'lane': 'signal', 'repo': 'hangseokemail-spec.github.io', 'priority': 9,
            'checkouts': [{'repo': 'seoks-ledger', 'link': '{tmp}/ledger'}],
            'cmd': [f'LEDGER_DIR="$RUNNER_TMP/ledger" python3 core/brief/tools/lock.py --revise --midday --date {ed} --src core/brief/hold/{ed}-rev --why "<빠진 것 한 줄>"'],
            'timeout_min': 6,
            'commit': {'paths': ['core/brief/editions', 'core/brief/hub.json', 'core/brief/check'],
                       'message': f'석스 브리프 {ed} 개정판(서버 lock --revise --midday — 늦은 재료 감사)', 'theirs': True},
            'where': 'server', 'where_why': 'numfill이 서버 시세 풀을 읽음', 'mem_mb': 90, 'mem_src': 'brief-lock과 같음',
            'once': f'{ed}T<HH:MM>', 'once_until': f'{ed}T{until}',
            'note': '결정 15번 낮 개정판 — index_diff.py late 끝 코드 2(major 지수 발표 빠짐)에서 만든 초안. hold/<판>-rev/front.json을 고친 뒤 once 시각을 넣는다'}


def watch(now=None, hub_draft=DRAFT, hold=HOLD, letters=LETTERS, doc=None, locked_dir=LOCKED):
    """index-watch 줄 끝 — 오늘(KST) 판 slate가 있을 때만 diff. 끝 코드 0(할 것 없음·건너뜀) · 2(배정할 것 → 편지) · 1(입력 깨짐)."""
    now = now or dt.datetime.now(KST)
    slot = slot_of(now)
    if slot not in WATCH_SLOTS:
        print(f'index_diff watch: {slot} 회차는 diff 안 함({"·".join(WATCH_SLOTS)}만)', file=sys.stderr)
        return 0, None
    ed = now.strftime('%Y-%m-%d')
    sp = os.path.join(hub_draft, ed, 'slate.json')
    if not os.path.exists(sp):
        print(f'index_diff watch: {ed} slate 없음 — 판 없는 날이거나 아직 선정 전(건너뜀)', file=sys.stderr)
        return 0, None
    sl = jload(sp, None)
    if not isinstance(sl, dict) or not isinstance(sl.get('index_ids'), list):
        raise InputError(f'slate 못 읽음 또는 index_ids 없음({sp})')
    fr = jload(os.path.join(hold, ed, 'front.json'), None) if slot == '07:40' else None
    if isinstance(fr, dict) and 'front' in fr:
        fr = fr['front']
    g, meta = diff(ed, sl, fr, doc, locked_dir)
    todo = [x for x in g if not x.get('covered')]
    out = {'ed': ed, 'at': now.isoformat(timespec='minutes'), 'slot': slot, 'by': 'index-watch(서버)', **meta,
           'new': [_brief(x) for x in g], 'todo': len(todo),
           '_설명': '05:40 slate 뒤 새로 들어온 지수 발표 — covered=false만 편집 진행이 배정(RUN-front 2절). 서버 index-watch가 06:20·07:40에 코드로 씀'}
    op = os.path.join(hub_draft, ed, f"index-diff-{slot.replace(':', '')}.json")
    locked = os.path.exists(os.path.join(locked_dir, f'{ed}.json')) or now.strftime('%H:%M') >= '08:20'
    out['after_lock'] = locked
    write_json(op, out)
    print(f"지수 차집합(watch) {ed} {slot} — 선정 때 {meta['seen']} · 지금 {meta['now']} · 새로 {meta['new']} · 배정할 것 {len(todo)}", file=sys.stderr)
    if not todo:
        return 0, op
    if locked:   # 늦게 돈 회차(late_ok 60분) — 잠금 뒤면 배정 안내 대신 감사·이월 안내(두 번째 시각)
        todo_txt = ("- 이 회차가 잠금(08:20) 뒤에 돌았다 — 지금은 배정할 수 없다. 08:40 늦은 재료 감사(brief-late-audit)가 major 누락이면 낮 개정판 줄 초안을 따로 보내고, "
                    "아니면 다음 판 slate가 '직전 잠금 이후 미처리'로 자동으로 다시 넣는다(따로 할 일 없음).\n")
    else:
        todo_txt = ("- 할 것(편집 진행, RUN-front 2절): 같은 지수 기사가 있으면 그 기자에게 '기존 기사 갱신', 없으면 남은 손이 가장 적은 기자에게 새 건. 08:20 잠금 전까지.\n"
                    "- 잠금 뒤 들어오면 08:40 늦은 재료 감사(brief-late-audit) → 낮 개정판 또는 다음 판 필수 이월.\n")
    body = (f"오늘 판({ed}) 05:40 선정 뒤 새 지수 발표 중 대기판이 아직 안 다룬 것 {len(todo)}묶음({slot} 회차, 서버 코드).\n\n"
            f"{_md_groups([_brief(x) for x in todo])}\n\n"
            f"- 자료: `{os.path.relpath(op, HUB)}`\n" + todo_txt + "\n## 막힌 것\n없음\n")
    write_letter(letters, ed.replace('-', '') + '-' + slot.replace(':', ''), '지수차집합', f'지수 변경 누락분 {len(todo)}묶음 — {ed} 판 {slot}', body, urgent=not locked)
    return 2, op


def late_letter(ed, miss, meta, out_path, letters=LETTERS, now=None):
    now = now or dt.datetime.now(KST)
    job = revise_job(ed, now)
    body = (f"오늘 판({ed}) 공개본이 범위 안 major 지수 발표를 다루지 않았다(08:40 늦은 재료 감사, 서버 코드). 개정판 {meta['revised_today']}/{meta['revise_max']}(하루 {meta['revise_max']}번) · {meta['revise_until']} KST 전만.\n\n"
            f"{_md_groups([_brief(x) for x in miss])}\n\n"
            f"- 감사 자료: `{os.path.relpath(out_path, HUB) if out_path else '-'}`\n"
            "- 기준(RUN-front 5-2절): ① major 지수 편입·편출·정기 변경 누락(이 편지) ② 총평 결론을 뒤집을 사건 누락(편집장 판단).\n"
            f"- 낮 개정판 길: `core/brief/hold/{ed}-rev/front.json`에 그 꼭지를 더한 판 → 아래 줄을 `core/runner/jobs.json`에 넣고 once 시각을 채움(새 정기 예약 없음). {meta['revise_until']}이 지나면 다음 판 필수 이월(slate가 '직전 잠금 이후 미처리'로 다시 넣음 — 따로 할 일 없음).\n\n"
            "```json\n" + json.dumps(job, ensure_ascii=False, indent=1) + "\n```\n\n"
            f"## 전략실이 정할 것\n- 낮 개정판을 낼지. 제 안: A — {meta['revise_until']} 전이면 위 줄로 개정판(하루 {meta['revise_max']}번), 지났으면 이월.\n")
    return write_letter(letters, ed.replace('-', '') + '-0840', '늦은재료감사', f'늦은 재료 감사 — {ed} 판 major 지수 발표 빠짐 {meta["major_miss"]}', body, urgent=True)


def _brief(g):
    return {k: g.get(k) for k in ('index', 'tier', 'kinds', 'ids', 'tickers', 'rep', 'covered') if k in g}


def selftest():
    import tempfile
    tmp = tempfile.mkdtemp()
    ld = os.path.join(tmp, 'locked')
    os.makedirs(ld)
    # 12/12(토) 판 잠금 08:20, 다음 판 12/15(화) — 36시간 창(12/13 20:30~12/15 08:30) 밖 12/12 09:00 발표는 since_lock으로 들어와야 함
    json.dump({'locked_at': '2026-12-12T08:20+09:00', 'front': {'hot': [{'title': '엔비디아 실적', 'fact': ['가']}]}},
              open(os.path.join(ld, '2026-12-12.json'), 'w'))
    doc = {'items': [
        {'id': 'ix:a', 'index': 'S&P 500', 'tier': 'major', 'kind': '편입', 'title': 'X joins S&P 500', 'src': 'PR Newswire', 'pub': '2026-12-12T09:00+09:00', 'tickers': ['XYZ']},
        {'id': 'ix:b', 'index': 'Nasdaq-100', 'tier': 'major', 'kind': '편입', 'title': 'Y joins Nasdaq-100', 'src': 'GlobeNewswire', 'pub': '2026-12-14T22:00+09:00', 'tickers': ['YY']},
        {'id': 'ix:c', 'index': 'Russell 2000', 'tier': 'minor', 'kind': '정기 변경', 'title': 'Russell rebalance', 'src': 'x', 'pub': '2026-12-11T09:00+09:00', 'tickers': []},
        {'id': 'ix:d', 'index': 'S&P 500', 'tier': 'major', 'kind': '편출', 'title': 'Z leaves S&P 500', 'src': 'x', 'pub': '2026-12-15T07:50+09:00', 'tickers': ['ZZ']},
    ]}
    its, meta = scope_items('2026-12-15', doc, ld)
    got = {x['id']: x['why'] for x in its}
    assert got == {'ix:a': 'since_lock', 'ix:b': '36h', 'ix:d': '36h'}, got   # ix:c는 잠금 전 → 범위 밖
    # 05:40 slate가 본 것: a·b → 07:40 뒤 d가 새로 → 차집합 d 하나
    g, m = diff('2026-12-15', {'index_ids': ['ix:a', 'ix:b']}, {'hot': [{'title': 'S&P 500 편입 X', 'fact': ['XYZ 편입']}]}, doc, ld)
    assert [x['ids'] for x in g] == [['ix:d']] and g[0]['covered'] is False and m['new'] == 1, (g, m)
    g2, _ = diff('2026-12-15', {'index_ids': ['ix:a', 'ix:b']}, {'hot': [{'title': 'Z S&P 500 편출', 'fact': ['ZZ 빠짐']}]}, doc, ld)
    assert g2[0]['covered'] is True
    # 같은 지수 두 발표 중 하나만 다룸 → 다른 하나는 미처리로 남음(두 번째 시각 1)
    doc2 = {'items': doc['items'] + [{'id': 'ix:e', 'index': 'S&P 500', 'tier': 'major', 'kind': '편입', 'title': 'Q joins S&P 500', 'src': 'x', 'pub': '2026-12-15T07:55+09:00', 'tickers': ['QQ']}]}
    g3, _ = diff('2026-12-15', {'index_ids': ['ix:a', 'ix:b']}, {'hot': [{'title': 'ZZ S&P 500 편출', 'fact': ['가']}]}, doc2, ld)
    assert [(x['ids'], x['covered']) for x in g3] == [(['ix:e'], False), (['ix:d'], True)], g3
    # 08:35 발표 — 발행 전 범위엔 없고 08:40 감사엔 있음(두 번째 시각 3)
    doc3 = {'items': [{'id': 'ix:f', 'index': 'S&P 500', 'tier': 'major', 'kind': '편입', 'title': 'F joins S&P 500', 'src': 'x', 'pub': '2026-12-15T08:35+09:00', 'tickers': ['FF']}]}
    assert scope_items('2026-12-15', doc3, ld)[0] == []
    miss, mm = late('2026-12-15', doc3, ld, ld, now=dt.datetime(2026, 12, 15, 8, 40, tzinfo=KST))
    assert [x['ids'] for x in miss] == [['ix:f']] and mm['major_miss'] == 1, (miss, mm)
    # 시간대 없는 pub는 건너뛰고 bad로(TypeError 없음 — 두 번째 시각 4), 깨진 최신 잠금은 건너뜀
    assert scope_items('2026-12-15', {'items': [{'id': 'ix:g', 'pub': '2026-12-15T07:00'}]}, ld)[1]['bad_pub'] == ['ix:g']
    open(os.path.join(ld, '2026-12-13.json'), 'w').write('{깨짐')
    assert prev_lock('2026-12-15', ld)[0] == '2026-12-12'
    try:
        load_index(os.path.join(tmp, 'none.json'))
        raise AssertionError('없는 파일인데 통과')
    except InputError:
        pass
    # 앞 판이 이미 다룬 발표는 since_lock으로 다시 안 들어옴
    json.dump({'locked_at': '2026-12-12T08:20+09:00', 'front': {'hot': [{'title': 'XYZ S&P 500 편입', 'fact': ['가']}]}},
              open(os.path.join(ld, '2026-12-12.json'), 'w'))
    assert 'ix:a' not in {x['id'] for x in scope_items('2026-12-15', doc, ld)[0]}
    # 12/14 판 이전 규칙(index_scope 없음) → 36시간만
    assert {x['id'] for x in scope_items('2026-12-14', doc, ld)[0]} <= {'ix:b', 'ix:c', 'ix:a'}
    # watch — 회차 밖은 건너뜀, slate 없으면 건너뜀, 배정할 것 있으면 파일+편지(끝 코드 2)
    dr, hd, lt = os.path.join(tmp, 'draft'), os.path.join(tmp, 'hold'), os.path.join(tmp, 'letters')
    old = os.environ.pop('RUNNER_SLOT', None)
    try:
        assert watch(dt.datetime(2026, 12, 15, 12, 40, tzinfo=KST), dr, hd, lt, doc, ld) == (0, None)
        assert watch(dt.datetime(2026, 12, 15, 7, 40, tzinfo=KST), dr, hd, lt, doc, ld) == (0, None)
        os.makedirs(os.path.join(dr, '2026-12-15'))
        json.dump({'index_ids': ['ix:a', 'ix:b']}, open(os.path.join(dr, '2026-12-15', 'slate.json'), 'w'))
        rc, op = watch(dt.datetime(2026, 12, 15, 7, 40, tzinfo=KST), dr, hd, lt, doc, ld)
        assert rc == 2 and op.endswith('index-diff-0740.json') and len(os.listdir(lt)) == 1, (rc, op)
        os.makedirs(os.path.join(hd, '2026-12-15'))
        json.dump({'front': {'hot': [{'title': 'ZZ S&P 500 편출', 'fact': ['가']}]}}, open(os.path.join(hd, '2026-12-15', 'front.json'), 'w'))
        rc, _ = watch(dt.datetime(2026, 12, 15, 7, 41, tzinfo=KST).replace(minute=40), dr, hd, os.path.join(tmp, 'l2'), doc, ld)
        assert rc == 0 and not os.path.exists(os.path.join(tmp, 'l2')), rc
        p = late_letter('2026-12-15', miss, mm, None, os.path.join(tmp, 'l3'), now=dt.datetime(2026, 12, 15, 8, 40, tzinfo=KST))
        t = open(p, encoding='utf-8').read()
        assert '--midday' in t and 'brief-revise-1215' in t and '2026-12-15T13:00' in t, t[:300]
    finally:
        if old is not None:
            os.environ['RUNNER_SLOT'] = old
    os.environ.pop('RUNNER_SLOT', None)
    assert slot_of(dt.datetime(2026, 12, 15, 7, 41, tzinfo=KST)) == '07:40' and slot_of(dt.datetime(2026, 12, 15, 12, 40, tzinfo=KST)) == '12:40'
    # 같은 회차 재시도 → 편지 한 장(이름이 판·회차로 고정)
    l4 = os.path.join(tmp, 'l4')
    for m in (40, 43):
        try:
            os.remove(os.path.join(dr, '2026-12-15', 'index-diff-0740.json'))
        except OSError:
            pass
        os.remove(os.path.join(hd, '2026-12-15', 'front.json'))
        json.dump({'front': {'hot': []}}, open(os.path.join(hd, '2026-12-15', 'front.json'), 'w'))
        assert watch(dt.datetime(2026, 12, 15, 7, m, tzinfo=KST), dr, hd, l4, doc, ld)[0] == 2
    assert len(os.listdir(l4)) == 1, os.listdir(l4)
    # 잠금 뒤에 돈 07:40 회차 → 배정 대신 감사·이월 안내
    l5 = os.path.join(tmp, 'l5')
    os.environ['RUNNER_SLOT'] = '07:40'
    try:
        assert watch(dt.datetime(2026, 12, 15, 8, 25, tzinfo=KST), dr, hd, l5, doc, ld)[0] == 2
    finally:
        os.environ.pop('RUNNER_SLOT', None)
    t5 = open(os.path.join(l5, os.listdir(l5)[0]), encoding='utf-8').read()
    assert '잠금(08:20) 뒤' in t5 and '급함: 다음 정기' in t5, t5[:300]
    print('index_diff selftest 통과 — 36시간 ∪ 직전 잠금 이후 미처리 · 차집합 · 대기판이 다룬 것 표시')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['scope', 'diff', 'late', 'watch', 'selftest'])
    ap.add_argument('--date')
    ap.add_argument('--slate')
    ap.add_argument('--front')
    ap.add_argument('--out')
    ap.add_argument('--letter', help='late: 끝 코드 2면 이 폴더에 hq 편지(낮 개정판 줄 초안)')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        selftest()
        return 0
    if a.cmd == 'watch':
        try:
            return watch()[0]
        except InputError as e:
            print(f'입력 오류: {e}', file=sys.stderr)
            return 1
    if not a.date:
        print('--date 필요')
        return 1
    rc = 0
    try:
        return _run(a)
    except InputError as e:   # 입력 깨짐 = 끝 코드 1(‘새 발표 없음’ 0과 구별)
        print(f'입력 오류: {e}', file=sys.stderr)
        return 1


def _run(a):
    rc = 0
    if a.cmd == 'scope':
        its, meta = scope_items(a.date)
        out = {'ed': a.date, **meta, 'ids': [x['id'] for x in its], 'groups': [_brief(g) for g in groups(a.date)]}
    elif a.cmd == 'diff':
        sl = jload(a.slate, None) if a.slate else None
        if not isinstance(sl, dict) or not isinstance(sl.get('index_ids'), list):
            raise InputError(f'slate 못 읽음 또는 index_ids 없음({a.slate}) — 선정 때 본 발표를 몰라 전부 새것으로 배정하지 않음')
        fr = jload(a.front, {}) if a.front else None
        if isinstance(fr, dict) and 'front' in fr:
            fr = fr['front']
        g, meta = diff(a.date, sl, fr)
        todo = [x for x in g if not x.get('covered')]
        out = {'ed': a.date, 'at': dt.datetime.now(KST).isoformat(timespec='minutes'), **meta, 'new': [_brief(x) for x in g], 'todo': len(todo),
               '_설명': '05:40 slate 뒤 새로 들어온 지수 발표 — covered=false만 편집 진행이 배정(기존 기사 갱신 또는 새 건). RUN-front 2·5절'}
        rc = 2 if todo else 0
        print(f"지수 차집합 {a.date} — 선정 때 {meta['seen']} · 지금 {meta['now']} · 새로 {meta['new']} · 배정할 것 {len(todo)}", file=sys.stderr)
    else:
        now = dt.datetime.now(KST)
        miss, meta = late(a.date, now=now)
        open_ = now.strftime('%H:%M') < str(meta['revise_until']) and now.strftime('%Y-%m-%d') == a.date   # 개정판 창(그날 revise_until 전)
        out = {'ed': a.date, 'at': now.isoformat(timespec='minutes'), **meta, 'revise_open': open_, 'miss': [_brief(x) for x in miss]}
        rc = 2 if meta['major_miss'] and meta['revised_today'] < meta['revise_max'] and open_ else 0
        if a.out:   # 감사 JSON을 먼저 쓰고 그다음 편지(편지가 가리키는 파일이 늘 있게 — 두 번째 시각)
            write_json(a.out, out)
        if rc == 2 and a.letter:
            print('편지:', late_letter(a.date, miss, meta, a.out, a.letter), file=sys.stderr)
        print(f"늦은 재료 감사 {a.date} — 범위 {meta['groups']} · 빠짐 {len(miss)}(major {meta['major_miss']}) · 개정판 {meta['revised_today']}/{meta['revise_max']}", file=sys.stderr)
    if a.out:
        if a.cmd != 'late':
            write_json(a.out, out)
    else:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    return rc


if __name__ == '__main__':
    sys.exit(main())
