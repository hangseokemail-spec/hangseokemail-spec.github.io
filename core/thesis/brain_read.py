#!/usr/bin/env python3
"""기억 읽기 창구 — 정보지 넷(브리프·석코노미·글로벌 리서치·구루들의 생각)이 같은 장기기억을 같은 방식으로 읽는 한 곳.
(석스님 12/23 05:26 "장기기억 로직은 모든 정보지에 동일하게 반영..이것도 주기, 시스템 점검해서 제대로 적용" — 점선면 차트·AI 뇌 이어받기 스레드.
 설계 원본 core/council/2026-12-20-brain-review/final.md 9절 '다섯 앱 공용 기억 읽기 창구'.)

읽는 것(값만 — 판단은 각 정보지 편집장이):
  frames   세상을 보는 틀(면) — 갈래 확률·지금 자료가 가리키는 쪽·확인일·눈 먼 고리(12/25). 새 소식 → interpret 한 줄 → 확인일 채점
  liq      유동성 국면(liquidity.py today, 장부에 쓰지 않음)
  episodes 닮은 과거 사건 상위 3 + 거짓 경보 1(episodes.py recall, 시점 가림)
  lines    켜진 장기 고리(lines.json·lines_status.json·memory/long.json 강도)
  pins     잊지 않는 목록 중 켜진 것(memory/pinned_status.json)
  journal  이번 주 기억 일지(memory/journal/<최근>.json — 석코노미용)

남기는 것(효과를 재려고 — '낫다'고 적지 않음):
  core/thesis/brain_use.jsonl  한 줄 = (정보지, 판, 읽음 read | 실제로 씀 used). used는 편집장이 그 판 고르기·순서·글에 실제로 쓴 것만.
  core/thesis/brain_use_status.json  check 결과(정보지마다 그날 읽었나·썼나·빠졌나)

    python3 core/thesis/brain_read.py pack --pub research --ed 2026-12-23 --from-am <장부> --out core/thesis/brain_pack/research/2026-12-23.md
    python3 core/thesis/brain_read.py pack --pub seokonomy --ed 2026-12-26 --text "1면 주제 한 줄" [--tags 낱말,…] [--md]
    python3 core/thesis/brain_read.py used --pub seokonomy --ed 2026-12-26 --where "1면 해설" --ids E-…,L-mem-1 --how "어떻게 썼나 한 줄"
    python3 core/thesis/brain_read.py interpret --pub brief --ed 2026-12-26 --frame F-mem-cycle --toward 깨짐 --fact "소식 한 줄" [--src 카드 id] --ledger <장부>
    python3 core/thesis/brain_read.py check --date 2026-12-23 [--letter]
    python3 core/thesis/brain_read.py selftest
공개 저장소 — 종목 보유·비중은 읽지도 쓰지도 않는다(잊지 않는 목록의 '금고 안' 줄은 이름만).
"""
import argparse
import contextlib
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
USE = os.path.join(HERE, 'brain_use.jsonl')
STATUS = os.path.join(HERE, 'brain_use_status.json')
KST = dt.timezone(dt.timedelta(hours=9))
PUBS = {
    # 정보지: 발행 요일(월=1…일=7)·판 이름 규칙·읽는 칸. guru13f는 분기 갱신 때만(공시 숫자는 그대로, 해설·이어 보기에만)
    'brief': {'days': {2, 3, 4, 5, 6}, 'parts': ('frames', 'liq', 'episodes', 'lines', 'pins')},
    'research': {'days': {1, 2, 3, 4, 5, 6, 7}, 'parts': ('frames', 'liq', 'episodes', 'lines', 'pins')},
    'seokonomy': {'days': {6}, 'parts': ('frames', 'liq', 'episodes', 'lines', 'pins', 'journal')},
    'guru13f': {'days': set(), 'parts': ('frames', 'episodes', 'lines')},
    # 대세 협의체(core/stance/stance.py) — 12/25 노선도 스레드 요청. 회의 자료 칸 brain = pack 출력(참고, 근거로 세지 않음)
    'stance': {'days': set(), 'parts': ('frames', 'liq', 'lines', 'episodes')},
}


def _load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _jl(p):
    out = []
    try:
        with open(p, encoding='utf-8') as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def _append(row, path=None):
    with open(path or USE, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def _now():
    return dt.datetime.now(KST).isoformat(timespec='minutes')


def part_liq(ed):
    sys.path.insert(0, HERE)
    import liquidity
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            o = liquidity.cmd_today(argparse.Namespace(date=ed, log=None, cache=None))
    except (SystemExit, Exception) as e:  # noqa: BLE001
        return {'ok': False, 'why': f'{type(e).__name__}: {str(e)[:80]}'}
    return {'ok': True, 'regime': o.get('regime'), 'L': o.get('L'), 'turned': o.get('turned'), 'p_up_1m': (o.get('forecast_1m') or {}).get('p_up')}


def part_episodes(ed, text, tags):
    if not text:
        return {'ok': False, 'why': '주제 한 줄(--text) 없음'}
    sys.path.insert(0, HERE)
    import episodes
    try:
        # 주제가 여러 줄이면(아침 카드 여러 장) 줄마다 따로 찾아 합친다 — 긴 글 하나로 찾으면 닮음(자카드)이 문턱 밑으로 묽어진다
        ev = episodes.load_src()
        oc = json.load(open(os.path.join(episodes.D, 'outcomes.json'), encoding='utf-8'))['rows']
        best = {}
        for q in [x for x in text.split('\n') if x.strip()] or [text]:
            for r in episodes.recall(q, tags, ed, ev=ev, oc=oc):
                if r[2]['id'] not in best or r[0] > best[r[2]['id']][0]:
                    best[r[2]['id']] = r
        got = sorted(best.values(), key=lambda r: -r[0])[:3]
    except Exception as e:  # noqa: BLE001
        return {'ok': False, 'why': f'{type(e).__name__}: {str(e)[:80]}'}
    return {'ok': True, 'rows': [{'id': e['id'], 'date': e['date'], 'type': e.get('type'), 'sim': round(j, 3), 'what': (e.get('what') or '')[:160],
                                   'hindsight_lesson': e.get('lesson')} for _, j, e, _ in got],
            'note': 'hindsight_*는 사후 기록 — 근거로 쓰지 말고 그날 공개된 사실만 근거로'}


def part_lines():
    doc = _load(os.path.join(HERE, 'lines.json'), {}) or {}
    st = (_load(os.path.join(HERE, 'lines_status.json'), {}) or {}).get('lines') or {}
    lg = (_load(os.path.join(HERE, 'memory', 'long.json'), {}) or {}).get('lines') or {}
    on = []
    for ln in doc.get('lines') or []:
        s = st.get(ln['id']) or {}
        if s.get('state') != '켜짐' or ln.get('state') == '그림자':
            continue
        e = lg.get(ln['id']) or {}
        on.append({'id': ln['id'], 'frame': ln.get('frame'), 'since': s.get('since'), 'dir': s.get('dir'), 'lag': ln.get('lag'),
                   'why': (ln.get('why') or '')[:120], 'rival': (ln.get('rival') or '')[:120], 's': e.get('s'),
                   'beta': (e.get('beta') or {}).get('verdict')})
    return {'ok': True, 'on': on, 'n_lines': len(doc.get('lines') or [])}


def part_pins():
    it = (_load(os.path.join(HERE, 'memory', 'pinned_status.json'), {}) or {}).get('items') or {}
    return {'ok': bool(it), 'on': sorted(k for k, v in it.items() if v.get('state') == '켜짐')}


def ledger_dir(ledger=None):
    for c in (ledger, os.environ.get('LEDGER_DIR'), os.path.join(os.path.dirname(HUB), 'seoks-ledger')):
        if c and os.path.isdir(os.path.join(c, 'frames')):
            return c
    return None


BLIND_DAYS = 3   # 고리가 이 날수 넘게 '자료 없음'이면 그 틀은 눈이 먼 것으로 드러낸다


def blind_lines(today):
    """자료를 못 받는 고리 — (id, 틀, 며칠째, trigger). 조용히 넘어가지 않게 pack·check·편지에 그대로 낸다(12/25 석스님)."""
    doc = _load(os.path.join(HERE, 'lines.json'), {}) or {}
    st = (_load(os.path.join(HERE, 'lines_status.json'), {}) or {}).get('lines') or {}
    out = []
    for ln in doc.get('lines') or []:
        s = st.get(ln['id']) or {}
        if s.get('state') != '자료 없음':
            continue
        try:
            days = (dt.date.fromisoformat(today) - dt.date.fromisoformat(str(s.get('since'))[:10])).days
        except ValueError:
            days = None
        if days is None or days >= BLIND_DAYS:
            out.append({'id': ln['id'], 'frame': ln.get('frame'), 'days': days, 'since': s.get('since'), 'needs': ln.get('trigger')})
    return out


def _nowcast_rules(fr, ed):
    """갈래 rule을 오늘 값으로 판정해 참인 갈래(하나일 때만). else 갈래는 나머지가 모두 거짓일 때. 못 읽으면 None."""
    try:
        import frame_score as FS
    except Exception:  # noqa: BLE001
        return None
    ref = str(fr.get('updated') or fr.get('born') or ed)[:10]
    got, els = {}, None
    for sc in fr.get('scenarios') or []:
        if FS.is_else(sc.get('rule')):
            els = sc.get('s')
            continue
        try:
            t, _ = FS.eval_rule(sc.get('rule') or '', ed, ref)
        except Exception:  # noqa: BLE001
            t = None
        got[sc.get('s')] = t
    tr = [k for k, v in got.items() if v is True]
    if len(tr) == 1:
        return tr[0]
    if els and got and all(v is False for v in got.values()):
        return els
    return None


def part_frames(ed, private=False, ledger=None):
    """살아 있는 틀(면) — 세상을 보는 틀(12/25 석스님 "프레임을 갖는거고 그 프레임을 통해 즉시즉시 지금 일어난 사실을 해석하고 미래를 예측").
    공개 몫: id·상태·갈래 확률·확인일·지금 자료가 가리키는 갈래(lines_status nowcast)·눈 먼 고리. private면 주장·맞수·갈래 모습(비공개 장부 몫 — 공개 파일에 쓰지 말 것)."""
    L = ledger_dir(ledger)
    now = (_load(os.path.join(HERE, 'lines_status.json'), {}) or {}).get('frames') or {}
    bl = blind_lines(ed)
    if not L:
        return {'ok': False, 'why': '비공개 장부 frames/ 없음(LEDGER_DIR) — 지금 자료가 가리키는 쪽만', 'nowcast': now, 'blind': bl}
    rows = []
    for f in sorted(os.listdir(os.path.join(L, 'frames'))):
        if not (f.startswith('F-') and f.endswith('.json')):
            continue
        fr = _load(os.path.join(L, 'frames', f), {}) or {}
        if not isinstance(fr, dict) or fr.get('state') == '버림':
            continue
        today = dt.datetime.now(KST).date().isoformat()
        if ed < today:
            # 지난 판을 다시 볼 때는 그 판 날의 보관본(그때 살아 있던 rev·확률)과 그날 기록만(12/25 아스트라 2-3)
            org = [o for o in _jl(os.path.join(L, 'frames', 'origins.jsonl')) if o.get('kind') == 'frame-origin' and o.get('frame') == fr.get('id')
                   and str(o.get('ref'))[:10] <= ed < str(o.get('next_check'))[:10]]
            if not org:
                continue
            o = org[-1]
            fr = dict(fr, rev=o.get('rev'), next_check=o.get('next_check'), scenarios=[dict(x) for x in o.get('scenarios') or []])
            h = next((r for r in _jl(os.path.join(L, 'frames', 'now_hist.jsonl')) if r.get('day') == ed), None)
            nc = {'lean': None, 'partial': None, 'note': '지난 판 — 그날 기록 없음' if not h else '지난 판 — 그날 기록'}
        else:
            nc = now.get(fr.get('id')) or {}
            if not nc.get('lean'):
                nc = dict(nc, lean=_nowcast_rules(fr, ed))   # 고리 없이 수치 식으로만 된 틀 — 오늘 값으로 갈래 식을 직접 판정
        r = {'id': fr.get('id'), 'state': fr.get('state'), 'rev': fr.get('rev'), 'next_check': fr.get('next_check'),
             'scenarios': [{'s': x.get('s'), 'p': x.get('p')} for x in fr.get('scenarios') or []],
             'now_lean': nc.get('lean'), 'now_partial': nc.get('partial'),
             'blind': [b['id'] for b in bl if b['frame'] == fr.get('id')] or None,
             'drop_candidate': bool(fr.get('drop_candidate'))}
        if private:   # 이름·주장·맞수·갈래 모습은 비공개(FRAMES.md 1절 — 공개는 id·상태·확률만, 12/25 아스트라 6)
            r.update({'name': fr.get('name'), 'claim': fr.get('claim'), 'rival': fr.get('rival'),
                      'looks_like': {x.get('s'): x.get('looks_like') for x in fr.get('scenarios') or []}})
        rows.append(r)
    return {'ok': bool(rows), 'live': rows, 'blind': bl,
            'how': '오늘 소식 하나가 어느 틀의 어느 갈래를 밀어주나 → interpret 한 줄(확인일에 채점). 맞는 틀이 없으면 쓰지 않는다.'}


def interpret(pub, ed, frame, toward, fact, src=None, by=None, ledger=None):
    """새 소식 → 틀 → 갈래 풀이 한 줄(비공개 장부 frames/reads.jsonl). 그 틀의 다음 확인일에 frame_score가 '민 갈래가 맞았나'로 채점."""
    L = ledger_dir(ledger)
    if not L:
        raise SystemExit('비공개 장부(--ledger 또는 LEDGER_DIR)가 있어야 풀이 줄을 남김')
    fr = _load(os.path.join(L, 'frames', f'{frame}.json'))
    if not isinstance(fr, dict):
        raise SystemExit(f'그런 틀 없음: {frame}')
    today = (os.environ.get('BRAIN_TODAY') or dt.datetime.now(KST).date().isoformat())[:10]
    if fr.get('next_check') and max(ed, today) >= str(fr['next_check'])[:10]:   # 확인일 당일부터는 결과가 보일 수 있음 — 전날까지만(2-1)
        raise SystemExit(f"이 틀의 확인일({fr['next_check']})이 오늘이거나 지남 — 다음 판(roll 뒤)에 적는다")
    mine = [r for r in _jl(os.path.join(L, 'frames', 'reads.jsonl')) if r.get('pub') == pub and r.get('ed') == ed]
    if len(mine) >= 3:
        raise SystemExit('이 판 풀이는 하루 3줄까지(3-1)')
    if src and any(r.get('src') == src and r.get('frame') == frame and r.get('rev') == fr.get('rev') for r in mine + [x for x in _jl(os.path.join(L, 'frames', 'reads.jsonl')) if x.get('pub') == pub]):
        raise SystemExit('같은 소식은 처음 적은 풀이로 고정(3-1)')
    names = [x.get('s') for x in fr.get('scenarios') or []]
    if toward not in names:
        raise SystemExit(f'갈래 이름: {", ".join(names)}')
    row = {'at': _now(), 'pub': pub, 'ed': ed, 'frame': frame, 'rev': fr.get('rev'), 'toward': toward, 'fact': fact[:200],
           'src': src, 'check': fr.get('next_check'), 'by': by}
    _append(row, os.path.join(L, 'frames', 'reads.jsonl'))
    _append({'kind': 'interpret', 'pub': pub, 'ed': ed, 'at': row['at'], 'ids': [frame], 'by': by})   # 풀이는 '씀(used)'과 따로 센다(3-6)
    return {'ok': True, 'frame': frame, 'rev': row['rev'], 'check': row['check']}   # 출력엔 등록 결과만(2-4)


def part_journal(ed):
    d = os.path.join(HERE, 'memory', 'journal')
    fs = sorted(f for f in (os.listdir(d) if os.path.isdir(d) else []) if f.endswith('.json') and f[:10] <= ed)
    if not fs:
        return {'ok': False, 'why': '기억 일지 없음(memory-journal 토 01:40)'}
    j = _load(os.path.join(d, fs[-1]), {}) or {}
    return {'ok': True, 'asof': j.get('asof'), 'new': j.get('new'), 'forgot': j.get('forgot'), 'rewrote': j.get('rewrote'),
            'watching': (j.get('watching') or [])[:7], 'scorecard': {k: (j.get('scorecard') or {}).get(k) for k in ('saw_rate', 'missed')}}


def pack(pub, ed, text='', tags=(), write=True, src='call', private=False, ledger=None):
    if pub not in PUBS:
        raise SystemExit(f'정보지 이름: {", ".join(PUBS)}')
    fn = {'frames': lambda: part_frames(ed, private, ledger), 'liq': lambda: part_liq(ed), 'episodes': lambda: part_episodes(ed, text, tags), 'lines': part_lines,
          'pins': part_pins, 'journal': lambda: part_journal(ed)}
    out = {'pub': pub, 'ed': ed, 'at': _now(), 'parts': {}}
    for p in PUBS[pub]['parts']:
        out['parts'][p] = fn[p]()
    if write:
        _append({'kind': 'read', 'pub': pub, 'ed': ed, 'at': out['at'], 'text_len': len(text or ''), 'src': src,
                 'ok': {p: bool(v.get('ok')) for p, v in out['parts'].items()},
                 'ids': [r['id'] for r in (out['parts'].get('episodes') or {}).get('rows') or []]
                 + [r['id'] for r in (out['parts'].get('lines') or {}).get('on') or []]})
    return out


def md(o):
    P = o['parts']
    L = [f"# 기억 읽기 — {o['pub']} {o['ed']}", '']
    if 'frames' in P:
        q = P['frames']
        L.append('- 세상을 보는 틀(살아 있는 것):' if q.get('ok') else f"- 세상을 보는 틀: {q.get('why')}")
        for r in q.get('live') or []:
            sc = ' · '.join(f"{x['s']} {x['p']}" for x in r['scenarios'])
            L.append(f"  - {r['id']}{(' ' + r['name']) if r.get('name') else ''} [{r.get('state')}] 갈래 {sc} · 지금 자료는 '{r.get('now_lean') or '판정 못 함'}' 쪽 · 확인일 {r.get('next_check')}"
                     + (f" · **눈 먼 고리 {', '.join(r['blind'])}**" if r.get('blind') else '') + (' · 버림 후보' if r.get('drop_candidate') else ''))
            if r.get('claim'):
                L.append(f"    주장: {r['claim']} / 맞수: {r.get('rival')}")
        for b in q.get('blind') or []:
            L.append(f"  - 자료 없음 {b['days']}일째: {b['id']}({b['frame']}) — 필요한 값 `{b['needs']}`")
    if 'liq' in P:
        q = P['liq']
        L.append(f"- 유동성: {q.get('regime')} (L {q.get('L')}, 전환 {q.get('turned')}, 한 달 뒤 L 오를 확률 {q.get('p_up_1m')})" if q.get('ok') else f"- 유동성: 못 읽음 — {q.get('why')}")
    if 'episodes' in P:
        q = P['episodes']
        L.append('- 닮은 과거 사건:' if q.get('ok') else f"- 닮은 과거 사건: 못 읽음 — {q.get('why')}")
        for r in q.get('rows') or []:
            L.append(f"  - {r['date']} {r['id']} ({r['type']}, 닮음 {r['sim']}): {r['what']}")
    if 'lines' in P:
        q = P['lines']
        L.append(f"- 켜진 장기 고리 {len(q.get('on') or [])}개 / 전체 {q.get('n_lines')}")
        for r in q.get('on') or []:
            L.append(f"  - {r['id']} ({r['frame']}, {r['since']}부터, 시차 {r['lag']}): {r['why']} · 맞수: {r['rival']}")
    if 'pins' in P:
        L.append(f"- 잊지 않는 목록 켜짐: {', '.join(P['pins'].get('on') or []) or '없음'}")
    if 'journal' in P:
        q = P['journal']
        L.append(f"- 이번 주 기억 일지({q.get('asof')}): 새로 생긴 연결 {len(q.get('new') or [])} · 접은 연결 {len(q.get('forgot') or [])} · 고쳐 본 연결 {len(q.get('rewrote') or [])}"
                 if q.get('ok') else f"- 이번 주 기억 일지: {q.get('why')}")
    L += ['', '오늘 소식이 어느 틀의 어느 갈래를 미는지 보이면 `brain_read.py interpret --frame <id> --toward <갈래> --fact "<소식 한 줄>"`(하루 3줄 안 — 확인일에 채점).',
          '쓰면 `brain_read.py used`로 한 줄(어디에·무엇을·어떻게). 안 쓰면 안 적는다 — 효과는 쓴 판과 안 쓴 판을 비교해 잰다.']
    return '\n'.join(L)


def used(pub, ed, where, ids, how, by=None, log=None):
    """편집장이 그 판에 실제로 쓴 기억 한 줄. 허브에 못 쓰는 자리(글로벌 리서치 — 비공개 장부에서 일함)는 --log로 장부 쪽 파일에."""
    row = {'kind': 'used', 'pub': pub, 'ed': ed, 'at': _now(), 'where': where[:120], 'ids': ids, 'how': how[:200], 'by': by}
    _append(row, log)
    return row


def am_text(ledger, ed, k=12):
    """그날 아침 소화 카드(seoks-ledger digest/day/<날>/am.json) 앞 k장의 주장 — 글로벌 리서치 묶음의 '주제 한 줄' 대신.
    공개 기록(brain_use.jsonl)에는 글자 수만 남긴다(카드 내용은 비공개 장부 몫)."""
    d = _load(os.path.join(ledger, 'digest', 'day', ed, 'am.json'), {}) or {}
    cs = d.get('cards') or []
    return '\n'.join((c.get('claim') or '')[:300] for c in cs[:k]), len(cs)


def write_md(o, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(md(o) + '\n')
    os.replace(tmp, path)


def _brief_imp(ed):
    sl = _load(os.path.join(HUB, 'core', 'brief', 'draft', ed, 'slate.json'), {}) or {}
    st = sl.get('imp_status') or (sl.get('shadow') or {}).get('imp_status')
    if not st:
        return None
    return {'ok': bool(st.get('ok')), 'measured': st.get('measured'), 'why': st.get('why') or st.get('note')}


def _brief_reads(ed):
    """브리프는 RUN-judge 1-4가 이미 장부에 남긴다(episodes recall_log·liquidity ledger·predict 줄 또는 skip)."""
    w = f'brief:{ed}'
    ep = any(r.get('where') == w for r in _jl(os.path.join(HERE, 'episodes', 'recall_log.jsonl')))
    lq = any(r.get('ed') == ed for r in _jl(os.path.join(HERE, 'liquidity', 'ledger.jsonl')))
    pr = any(r.get('ed') == ed for r in _jl(os.path.join(HERE, 'predict', 'ledger.jsonl'))) or \
        any(r.get('ed') == ed for r in _jl(os.path.join(HERE, 'predict', 'skips.jsonl')))
    return {'episodes': ep, 'liq': lq, 'predict': pr}


def check(date, letter=False, ledger=None):
    """그날 판마다 기억을 읽었나·썼나. 빠진 정보지는 status에 '빠짐' + (letter면) hq 편지. 같은 날 같은 빠짐은 한 번만 알림.
    석코노미 판 이름은 토요일(issues/<토>.json) — 토요일에 잰다(묶음 금 23:00·토 07:50, 집필 토 08:35)."""
    d = dt.date.fromisoformat(date)
    rows = [r for r in _jl(USE) if r.get('kind') in ('read', 'used')] + (_jl(os.path.join(ledger, 'research', 'brain_used.jsonl')) if ledger else [])
    prev = _load(STATUS, {}) or {}
    out = {'date': date, 'at': _now(), 'pubs': {}}
    for pub, cfg in PUBS.items():
        if d.isoweekday() not in cfg['days']:
            continue
        r = [x for x in rows if x.get('pub') == pub and x.get('ed') == date]
        st = {'read': any(x['kind'] == 'read' for x in r), 'used': sum(1 for x in r if x['kind'] == 'used')}
        if pub == 'brief':
            st['imp'] = _brief_imp(date)
            st.update(_brief_reads(date))
            st['read'] = st['read'] or (st['episodes'] and st['liq'])
            miss = [k for k in ('episodes', 'liq', 'predict') if not st[k]] + ([] if (st['imp'] or {}).get('ok') else ['imp(순서)'])
        else:
            miss = [] if st['read'] else ['read']
        st['missing'] = miss
        out['pubs'][pub] = st
    out['blind'] = blind_lines(date)   # 저장 전에(4-7)
    _save = json.dumps(dict(out, history=((prev.get('history') or []) + [{'date': date, 'missing': {p: v['missing'] for p, v in out['pubs'].items() if v['missing']}}])[-60:]),
                       ensure_ascii=False, indent=1)
    tmp = STATUS + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(_save)
    os.replace(tmp, STATUS)
    bad = {p: v['missing'] for p, v in out['pubs'].items() if v['missing']}
    if out['blind']:   # 자료 끊긴 틀 — 주마다 한 번(같은 고리 묶음이면 그 주엔 다시 안 씀)
        bad['_눈 먼 고리'] = sorted(f"{b['id']}({b['frame']}, {b['needs']})" for b in out['blind'])   # 경과 일수는 키에서 뺌(4-7)
    # 같은 빠짐 묶음은 7일에 한 번만 편지(매일 같은 '리서치 읽음 빠짐'으로 편지함을 채우지 않게) — 상태 파일에는 매일 남음
    d7 = (d - dt.timedelta(days=7)).isoformat()
    told = {json.dumps(h.get('missing'), ensure_ascii=False, sort_keys=True) for h in prev.get('told') or [] if str(h.get('date')) > d7}
    key = json.dumps({k: v for k, v in bad.items() if k != '_주'}, ensure_ascii=False, sort_keys=True)
    if bad and letter and key not in told:
        ts = dt.datetime.now(KST).strftime('%Y%m%d-%H%M')
        p = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', f'{ts}-brain-기억빠짐.md')
        lines = [f'# 장기기억이 빠진 채 나간 판 — {date}', '- 보낸 곳: brain-use-check(서버, core/thesis/brain_read.py check)',
                 '- 받는 곳: hq(뇌 로직 담당 — 금융 프로젝트 「점선면 차트·AI 뇌 이어받기」) · 급함: 다음 정기 · 종류: 문제 알림', '']
        for pub, m in bad.items():
            if pub == '_눈 먼 고리':
                lines.append('- 자료를 못 받아 판정 못 하는 고리(그 틀은 지금 눈이 멂): ' + '; '.join(m))
                continue
            lines.append(f'- {pub}: 빠짐 {", ".join(m)}')
        lines += ['', '## 대안', '- 브리프 imp(순서) 빠짐: brain-imp를 깨움(core/runner/kick/brain-imp.txt) — 판이 잠기기 전이면 slate를 다시, 잠긴 뒤면 그 판은 한 달 평가에서 \'적용 실패 판\'.',
                  '- 그 밖: 그 정보지 다음 판 편집장 지시문에 `brain_read.py pack` 줄이 있는지 확인(core/thesis/BRAIN_READ.md 2절).',
                  '- 눈 먼 고리: 그 고리 trigger의 계열을 공동 풀(core/data)에 잇거나 같은 뜻의 있는 계열로 바꾼다(lines.json) — 계정 B 일감으로(12/25 「뇌틀-*」 여섯 장 참고).']
        with open(p, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
        doc = _load(STATUS, {}) or {}
        doc['told'] = ((prev.get('told') or []) + [{'date': date, 'missing': json.loads(key)}])[-30:]
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
        os.replace(tmp, STATUS)
        out['letter'] = os.path.relpath(p, HUB)
    elif prev.get('told'):
        doc = _load(STATUS, {}) or {}
        doc['told'] = prev['told']
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
        os.replace(tmp, STATUS)
    return out


def selftest():
    global USE, STATUS
    import tempfile
    t = tempfile.mkdtemp()
    old = (USE, STATUS)
    USE, STATUS = os.path.join(t, 'use.jsonl'), os.path.join(t, 'st.json')
    try:
        o = pack('seokonomy', '2026-12-26', '메모리 가격 반등 AI 서버 수요', ['메모리', '반도체'])
        assert set(o['parts']) == {'frames', 'liq', 'episodes', 'lines', 'pins', 'journal'}
        assert isinstance(o['parts']['frames'].get('blind'), list)
        # 틀 풀이 줄 — 임시 장부
        lg = os.path.join(t, 'lg')
        os.makedirs(os.path.join(lg, 'frames'))
        nc_z = (dt.date.today() + dt.timedelta(days=10)).isoformat()
        json.dump({'id': 'F-z', 'rev': 2, 'name': 'z', 'state': '살아 있음', 'next_check': nc_z,
                   'scenarios': [{'s': '기본', 'p': 0.7, 'rule': 'else'}, {'s': '깨짐', 'p': 0.3, 'rule': 'x>1'}]},
                  open(os.path.join(lg, 'frames', 'F-z.json'), 'w'))
        td = dt.datetime.now(KST).date().isoformat()
        fp = part_frames(td, ledger=lg)
        assert fp['ok'] and fp['live'][0]['id'] == 'F-z' and 'claim' not in fp['live'][0] and 'name' not in fp['live'][0]
        assert part_frames(td, private=True, ledger=lg)['live'][0]['name'] == 'z'
        assert part_frames('2000-01-03', ledger=lg)['live'] == []   # 지난 판인데 그날 보관본이 없으면 지금 틀을 보여 주지 않음
        r = interpret('brief', td, 'F-z', '깨짐', '소식', src='c1', ledger=lg)
        assert r == {'ok': True, 'frame': 'F-z', 'rev': 2, 'check': nc_z} and _jl(os.path.join(lg, 'frames', 'reads.jsonl'))[0]['toward'] == '깨짐'
        for bad_args in (('없는갈래', 'c2'), ('기본', 'c1')):   # 없는 갈래 · 같은 소식 다시
            try:
                interpret('brief', td, 'F-z', bad_args[0], '소식', src=bad_args[1], ledger=lg)
                raise AssertionError(bad_args)
            except SystemExit:
                pass
        interpret('brief', td, 'F-z', '기본', '소식2', src='c2', ledger=lg)
        interpret('brief', td, 'F-z', '기본', '소식3', src='c3', ledger=lg)
        try:
            interpret('brief', td, 'F-z', '기본', '소식4', src='c4', ledger=lg)
            raise AssertionError('하루 4줄을 받음')
        except SystemExit:
            pass
        os.environ['BRAIN_TODAY'] = nc_z
        try:
            interpret('research', td, 'F-z', '기본', '소식', src='c5', ledger=lg)
            raise AssertionError('확인일 당일 풀이를 받음')
        except SystemExit:
            pass
        finally:
            os.environ.pop('BRAIN_TODAY', None)
        assert o['parts']['lines']['ok'] and isinstance(o['parts']['lines']['on'], list)
        assert '기억 읽기' in md(o)
        used('seokonomy', '2026-12-26', '1면 해설', ['E-x'], '닮은 사건을 반례로')
        c = check('2026-12-26')
        assert c['pubs']['seokonomy']['read'] and c['pubs']['seokonomy']['used'] == 1 and not c['pubs']['seokonomy']['missing']
        assert c['pubs']['research']['missing'] == ['read']
        c2 = check('2026-12-29')            # 화요일 — 브리프 칸이 있음
        assert 'brief' in c2['pubs'] and 'seokonomy' not in c2['pubs']
        try:
            pack('nova', '2026-12-27')
            raise AssertionError('정보지 아닌 이름을 받음')
        except SystemExit:
            pass
    finally:
        USE, STATUS = old
    print('brain_read selftest 통과')


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('pack'); p.add_argument('--pub', required=True); p.add_argument('--ed', required=True)
    p.add_argument('--text', default=''); p.add_argument('--tags', default=''); p.add_argument('--md', action='store_true'); p.add_argument('--no-log', action='store_true')
    u = sp.add_parser('used'); u.add_argument('--pub', required=True); u.add_argument('--ed', required=True); u.add_argument('--where', required=True)
    u.add_argument('--ids', default=''); u.add_argument('--how', required=True); u.add_argument('--by')
    p.add_argument('--private', action='store_true', help='틀의 주장·맞수·갈래 모습까지(비공개 — 공개 파일에 쓰지 말 것)'); p.add_argument('--ledger')
    i = sp.add_parser('interpret'); i.add_argument('--pub', required=True); i.add_argument('--ed', required=True); i.add_argument('--frame', required=True)
    i.add_argument('--toward', required=True); i.add_argument('--fact', required=True); i.add_argument('--src'); i.add_argument('--by'); i.add_argument('--ledger')
    p.add_argument('--from-am', metavar='LEDGER', help='주제 한 줄 대신 그날 아침 소화 카드 앞 12장(비공개 장부 경로)'); p.add_argument('--out', help='md로 이 파일에 씀')
    u.add_argument('--log', help='허브 대신 이 파일에(글로벌 리서치: <장부>/research/brain_used.jsonl)')
    c = sp.add_parser('check'); c.add_argument('--date'); c.add_argument('--letter', action='store_true'); c.add_argument('--ledger')
    sp.add_parser('selftest')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        return selftest()
    if a.cmd == 'pack':
        text, src = a.text, 'call'
        if a.from_am:
            text, n = am_text(a.from_am, a.ed)
            src = f'am:{n}'
            if not n:
                print(f'아침 소화 카드 없음({a.ed}) — 주제 없이 유동성·고리만', file=sys.stderr)
        if a.private and a.out:
            raise SystemExit('--private는 --out(공개 파일)과 같이 못 씀')
        o = pack(a.pub, a.ed, text, [x for x in a.tags.split(',') if x], write=not a.no_log, src=src, private=a.private, ledger=a.ledger or a.from_am)
        if a.out:
            write_md(o, a.out)
        print(md(o) if (a.md or a.out) else json.dumps(o, ensure_ascii=False, indent=1))
    elif a.cmd == 'interpret':
        print(json.dumps(interpret(a.pub, a.ed, a.frame, a.toward, a.fact, a.src, a.by, a.ledger), ensure_ascii=False))
    elif a.cmd == 'used':
        print(json.dumps(used(a.pub, a.ed, a.where, [x for x in a.ids.split(',') if x], a.how, a.by, a.log), ensure_ascii=False))
    else:
        print(json.dumps(check(a.date or dt.datetime.now(KST).date().isoformat(), a.letter, a.ledger), ensure_ascii=False, indent=1))


if __name__ == '__main__':
    sys.exit(main())
