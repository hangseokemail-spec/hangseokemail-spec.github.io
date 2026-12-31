#!/usr/bin/env python3
"""실적 레이더 — 어닝콜 '한 말' 압축(최근 콜)과 월간 총평 (2026-12-08 석스님 15:19).

석스님 말: "어닝콜 실적 발표에서 한 말은 최근 5개 회사 정도만 … 요약을 3~5줄 정도로 압축해서 분기 실적을 그대로 얘기하기 보다
핵심 내용을 정리해서" · "한달 단위로 … 여태까지 어닝콜 결과들을 정리한 총평 … 어디가 문제가 있고, 어떤 위험이 있고, 뭐가 좋고".

  python3 core/radar/monthly.py --briefs            # 최근 콜 압축(새 콜만, 최근 12건까지 보관) → radar/briefs.json
  python3 core/radar/monthly.py --month [YYYY-MM]   # 그 달 총평(기본: 이번 달 — 말일 밤 작업, 12/8 21:28 석스님) → radar/monthly.json
  python3 core/radar/monthly.py --month --last-day  # 말일이 아니면 아무것도 안 함(28~31일 밤 예약용)
읽는 곳: 공개판 radar/index.html 안의 레이더 자료(R) — 숫자·주장·달라진 말·가이던스·경고·체인 자리(원문 녹취 아님).
모델: core/models/roles.json — 압축은 work 등급, 총평은 judge 등급. 키는 서버 비밀값 ANTHROPIC_API_KEY(_B)만(값은 어디에도 안 씀).
사용량: core/radar/api/runs/<월>/monthly-*.json(ask_usage.py가 'radar|api-card' 줄로 모음 — 레이더 몫 하루 15·월 150달러).
공개 파일에는 한국어 요지만 둔다(녹취 문장 통째 금지, 인용은 넣지 않음).
"""
import argparse, datetime as dt, json, os, re, sys, time, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
API = 'https://api.anthropic.com/v1/messages'
PRICE = {'claude-opus-5-6': (4, 20), 'claude-opus-5-5': (5, 25), 'claude-sonnet-5-6': (2, 10), 'claude-sonnet-5-5': (3, 15), 'claude-haiku-5-5': (1, 5), 'claude-fable-5-2': (15, 75)}


def now():
    return dt.datetime.now(KST)


def tier(name):
    try:
        return json.load(open(os.path.join(HUB, 'core', 'models', 'roles.json'), encoding='utf-8'))['tiers'][name]['model']
    except Exception:
        return {'work': 'claude-sonnet-5-6', 'judge': 'claude-opus-5-6'}[name]


def load_R():
    s = open(os.path.join(HUB, 'radar', 'index.html'), encoding='utf-8').read()
    i = s.find('R = {')
    R, _ = json.JSONDecoder().raw_decode(s[i + 4:])
    return R


sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
import motto  # 12/23 석스님 기본 모토(core/future/MOTTO.md)
import claude_api as CA  # 공용 통로(O-hq-API이관 12/8) — 키 나눔·장부·경보는 거기서
from numcheck import keep_sourced  # 12/9 수치 자동화 — 모델 글의 숫자 ↔ 입력 카드 대조(코드)


def keys():
    return CA._keys()


RUNS = []


def ask(model, system, user, max_tokens=2500):
    m = CA.Meter('radar', 'monthly', bucket='earnings')
    try:
        txt = CA.call(m, 'monthly', model, [system], [user], max_tokens=max_tokens, tries=3, timeout=180, cache=False)
    except Exception as e:
        raise RuntimeError(f'API 호출 실패: {type(e).__name__} {str(e)[:200]}')
    c = m.calls[-1]
    RUNS.append({'model': c['model'], 'in': c['in'], 'out': c['out'], 'usd': c['usd']})
    return txt


def jfrom(t):
    """모델 답에서 JSON 한 덩어리 — 코드 울타리·앞뒤 말이 있어도 첫 '{'부터 읽는다."""
    t = (t or '').replace('```json', '').replace('```', '')
    i = t.find('{')
    if i < 0:
        return {}
    try:
        return json.JSONDecoder().raw_decode(t[i:])[0]
    except Exception:
        m = re.search(r'\{.*\}', t[i:], re.S)
        try:
            return json.loads(m.group(0)) if m else {}
        except Exception:
            return {}


def card_digest(c, short=False):
    """모델에 줄 회사 카드 요지(숫자·주장·달라진 말 — 원문 녹취 아님)."""
    n = c.get('numbers') or {}
    d = {'회사': c.get('ko'), '티커': c.get('ticker'), '분기': c.get('period'), '발표일': c.get('call_date'),
         '매출 성장(전년比 %)': n.get('rev_yoy'), '지난 분기 매출 성장': n.get('rev_yoy_prev'), '매출총이익률': n.get('gm'),
         '이익률 변화(bp)': n.get('gm_chg_bp'), '다음 분기 전망': n.get('guide_dir'), '발표 다음 날 주가(%)': (c.get('reaction') or {}).get('d1'),
         '달라진 말': [x.get('text') for x in (c.get('changed') or [])][:4],
         '경영진 주장': [f"[{x.get('topic', '')}] {x.get('text')}" for x in (c.get('claims') or [])][: (4 if short else 8)],
         '가이던스': [f"{g.get('item')}: {g.get('value')} ({g.get('vs_prev', '')})" for g in (c.get('guide') or [])][:5],
         '경고': (c.get('warnings') or [])[:3], '공급 부족 언급': (c.get('signal') or {}).get('short_supply')}
    return {k: v for k, v in d.items() if v not in (None, [], '')}


SYS_BRIEF = ('너는 미국 기업 실적 콜을 읽고 한국 개인 투자자(병목 투자·AI 인프라→AI 활용 흐름을 보는 사람)에게 핵심만 전하는 편집자다. '
             '분기 숫자를 늘어놓지 말고, 이번 콜에서 새로 알게 된 것·달라진 것·수요와 공급(병목)에 대한 신호·위험을 3~5줄로 압축한다. '
             '한 줄은 완결된 한국어 문장(한다체), 40~80자. 매수·매도 권유 금지. 주어진 자료 밖의 숫자·사실을 지어내지 않는다. '
             'JSON만: {"lines": ["…", "…", "…"], "tag": "수요↑|공급 부족|마진 압박|위험|혼조 중 하나"}')

SYS_MONTH = ('너는 실적 레이더의 월간 총평을 쓰는 수석 애널리스트다. 독자는 한국 개인 투자자이고 병목 투자(공급이 부족한 곳)와 AI 인프라→AI 활용 흐름을 본다. '
             '주어진 회사 카드 요지(숫자·주장·달라진 말·가이던스·경고)만 근거로, 그 달까지 나온 어닝콜 결과를 종합한다. '
             '구체적으로: 어디가 좋은가(회사·마디 이름과 근거), 어디가 문제인가, 어떤 위험이 커지는가, 병목이 어디에 있고 어디로 옮겨 가는가, 다음 달 확인할 것. '
             '항목마다 근거 회사 이름을 붙인다. 지어낸 숫자 금지, 매수·매도 권유 금지, 한다체. '
             'JSON만: {"title": "한 문장 제목", "summary": "3문장 이내 총평", "good": ["…"], "bad": ["…"], "risk": ["…"], '
             '"bottleneck": ["…"], "watch": ["…"]} — 목록마다 3~6개, 각 60~120자.')


SYS_WEEK = ('너는 실적 레이더의 주간 총평을 쓰는 수석 애널리스트다. 독자는 한국 개인 투자자이고 병목 투자(공급이 부족한 곳)와 AI 인프라→AI 활용 흐름을 본다. '
            '총평은 그 달 1일부터 이번 주까지 나온 어닝콜을 누적해서 본다(달이 바뀌면 처음부터). 주어진 회사 카드 요지만 근거로 쓴다. '
            '"이번 주 새 발표"를 먼저 읽고, 그것이 이달 앞서 나온 발표들과 합쳐 전체 그림을 어떻게 바꾸는지(강해짐·약해짐·새로 생김)를 말한다. '
            '지난주 총평이 주어지면 그 판단에서 이번 주에 바뀐 것을 분명히 적는다. '
            '항목마다 근거 회사 이름을 붙인다. 지어낸 숫자 금지, 매수·매도 권유 금지, 한다체. '
            'JSON만: {"title": "한 문장 제목", "summary": "이달 누적 맥락의 총평 3~4문장", "this_week": ["이번 주 발표에서 새로 본 것"], '
            '"changed": ["지난주 판단에서 바뀐 것(첫째 주면 빈 목록)"], "good": ["…"], "bad": ["…"], "risk": ["…"], "bottleneck": ["…"], '
            '"watch": ["다음 주 확인할 것"]} — this_week·changed는 2~4개, 나머지 목록은 3~5개, 각 60~110자.')


SYS_ONE = ('너는 신문사 논설위원이다. 아래 주간 총평을 읽고 독자가 이번 주에 기억할 것 하나를 골라 쓴다. 한 사람의 의견이며 여러 의견을 늘어놓지 않는다. '
           '비즈니스 경제지 사설의 말투(한다체, 단정문)로 쓰고 직역체·비유·줄표를 쓰지 않는다. 총평에 없는 사실·숫자·판단을 넣지 않고 매수·매도를 권하지 않는다. '
           '그림(chart)은 그 한 문장을 증명하는 것 하나만 고른다. 값은 코드가 회사 실적에서 넣으니 종류와 티커만 적는다: '
           '{"kind":"fcf","t":[비교할 두 곳]}=분기 잉여현금흐름 다섯 분기, {"kind":"d1x","t":[3~5곳]}=발표 다음 날 주가(S&P500 대비), {"kind":"yoy","t":[3~6곳]}=분기 매출 성장률. title은 그림이 보여 주는 결론을 38자 이내 문장으로. '
           'title은 그림에 나온 기업만 말하고 업종 전체로 넓히지 않는다. d1x는 S&P500과의 차이이므로 주가가 내렸다고 쓰지 않고 시장에 뒤졌다고 쓴다. 이익률은 매출총이익률인지 영업이익률인지 적고, 주가가 움직인 이유를 사실처럼 단정하지 않는다. '
           'JSON만: {"line":"완결된 한 문장, 40자 안팎","lead":"왜 그렇게 보는지 110~140자","counter":"반대 근거 60~110자",'
           '"three":[{"k":"강해진 것","n":"대표 숫자와 단위(예 146%)","u":"무엇의 값인지 20자 이내","s":"45자 이내 한 문장"},{"k":"약해진 것","n":"","u":"","s":""},{"k":"다음 주 확인할 것","n":"","u":"","s":""}],"chart":{"kind":"","t":[],"title":""}}')


def one_chart(c, frm, through):
    """주간 총평의 그림 — 모델은 종류와 티커만 고르고 값은 기업 화면(radar/v3)에서 코드가 넣는다. 자료가 모자라면 None(화면이 매출 성장률로 대신)."""
    c = c or {}
    ts = [str(x) for x in c.get('t') or []]
    page = lambda p: open(os.path.join(HUB, 'radar', 'v3', p), encoding='utf-8').read()
    if c.get('kind') == 'fcf':
        out = []
        for t in ts[:2]:
            try:
                Q = json.loads(re.search(r'^const D=(.*);$', page(f'c/{t}.html'), re.M)[1])
            except (OSError, TypeError, ValueError):
                return None
            q = (Q.get('Q') or [])[-5:]
            if Q.get('U') != '억 달러' or len(q) < 5 or any(x.get('fcf') is None or not x.get('end') for x in q):
                return None   # 단위가 다른 돈을 한 눈금에 놓지 않는다
            out.append({'t': t, 'q': [{'e': x['end'][:7], 'v': x['fcf']} for x in q]})
        return {'title': c.get('title') or '분기 잉여현금흐름', 'sub': '분기 잉여현금흐름, 억 달러. 날짜는 분기 마감 연월', 'unit': '억 달러', 'series': out,
                'src': '각 사 분기 실적(기업 화면과 같은 값)'} if len(out) == 2 else None
    if c.get('kind') not in ('d1x', 'yoy'):
        return None
    F = json.loads(re.search(r'^const F=(.*);$', page('index.html'), re.M)[1])
    it = [{'t': r['t'], 'v': r[c['kind']]} for r in F['rows'] if r['t'] in ts and r.get(c['kind']) is not None and frm <= (r.get('call_date') or '') <= through]
    if len(it) < 3:
        return None
    sub, u = ('발표 다음 날 주가, S&P500 등락률과의 차이', '%p') if c['kind'] == 'd1x' else ('분기 매출 성장률, 1년 전 대비', '%')
    return {'title': c.get('title') or sub, 'sub': sub, 'unit': u, 'items': sorted(it, key=lambda x: -x['v']), 'src': '기업 화면과 같은 값'}


def make_one(j, user):
    """기억할 한 문장·짧은 사설·반대 근거·세 칸·그림(12/23 석스님 "핵심 메세지가 확 오지 않아"). 원문에 없는 숫자가 있으면 쓰지 않는다. 실패해도 총평은 그대로 나간다."""
    src = json.dumps({k: j.get(k) for k in ('title', 'summary', 'this_week', 'changed', 'good', 'bad', 'risk', 'bottleneck', 'watch')}, ensure_ascii=False)
    ok = lambda x: bool(x) and not keep_sourced([x], src + user)[1]
    try:
        o = jfrom(ask(tier('judge'), SYS_ONE, src, 4000))
        T = [x for x in o.get('three') or [] if x.get('k') and ok(x.get('s')) and (not x.get('n') or ok(x['n'])) and (not x.get('u') or ok(x['u']))]
        if not ok(o.get('line')) or not ok(o.get('lead')) or len(T) < 3:
            print('  주간 한 문장: 근거 없는 숫자나 빈 글 — 뺌')
            return None
        out = {'line': o['line'], 'lead': o['lead'], 'three': T[:3]}
        if ok(o.get('counter')):
            out['counter'] = o['counter']
        c = one_chart(o.get('chart'), j['month'] + '-01', j['through'])
        if c and ok(c['title']):
            out['chart'] = c
        return out
    except Exception as e:  # noqa: BLE001
        print('  주간 한 문장 실패:', type(e).__name__, str(e)[:120])
        return None


def week_span(friday):
    """그 주(월~금)와 그 달 안 몇째 주 — 달이 바뀌면 1일부터, 주가 달을 걸치면 그 달 몫만."""
    mon = friday - dt.timedelta(days=friday.weekday())
    m0 = friday.replace(day=1)
    start = max(mon, m0)
    no = 1 + (mon - (m0 - dt.timedelta(days=m0.weekday()))).days // 7   # 1일이 든 주(월요일 시작)가 첫째 주
    return start, m0, no


def do_week(R, friday, final=False):
    """주간 총평(12/12 16:06 석스님): 그 달 1일~이번 주 금요일까지 누적, 이번 주 새 발표를 앞세워. 월말 마감은 final."""
    out_p = os.path.join(HUB, 'radar', 'monthly.json')
    doc = {'months': [], 'weeks': []}
    if os.path.exists(out_p):
        try:
            doc = json.load(open(out_p, encoding='utf-8'))
        except Exception:
            pass
    doc.setdefault('weeks', [])
    start, m0, no = week_span(friday)
    month = m0.strftime('%Y-%m')
    end = friday + dt.timedelta(days=1)   # 금요일 장 뒤 발표까지(한국 토요일 아침)
    C = R.get('companies') or {}
    allm = [c for c in C.values() if not c.get('scout') and c.get('status') == 'reported' and c.get('call_date') and m0.isoformat() <= c['call_date'][:10] < end.isoformat()]
    new = [c for c in allm if c['call_date'][:10] >= start.isoformat()]
    if not allm:
        print(f'week {friday}: 이달 발표 없음 — 건너뜀')
        return
    prev = next((w for w in sorted(doc['weeks'], key=lambda w: w['to'], reverse=True) if w.get('month') == month and w['to'] < friday.isoformat()), None)
    if prev and not new and len(allm) <= (prev.get('n_calls') or 0):   # 12/26: 새로 발표한 회사가 없는 주에는 모델을 부르지 않는다. 같은 카드로 같은 말을 다시 쓰게 될 뿐이다
        doc['checked'] = {'to': friday.isoformat(), 'at': now().isoformat(timespec='seconds'), 'note': '새 발표 없음'}
        if final and not prev.get('final'):
            prev.update(final=True, label=prev['label'] + ' · 월 마감')
        json.dump(doc, open(out_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f"week {friday}: 새로 발표한 회사 없음 — {prev['label']} 총평을 그대로 둠")
        return
    allm.sort(key=lambda c: (c.get('chain') or '', c.get('node') or '', c.get('mcap_rank') or 999))
    user = json.dumps({'기준 달': month, '몇째 주': no, '이번 주': f'{start}~{friday}',
                       '이번 주 새 발표': [dict(card_digest(c, short=False), 마디=chain_of(c)) for c in new],
                       '이달 앞서 나온 발표': [dict(card_digest(c, short=True), 마디=chain_of(c)) for c in allm if c not in new],
                       '지난주 총평': {k: prev.get(k) for k in ('title', 'summary', 'good', 'bad', 'risk', 'bottleneck')} if prev else None}, ensure_ascii=False)
    j = jfrom(ask(tier('judge'), motto.guide('radar').strip() + '\n\n' + SYS_WEEK, user, 12000))
    if not j.get('title'):
        j = jfrom(ask(tier('judge'), motto.guide('radar').strip() + '\n\n' + SYS_WEEK + ' 목록마다 3개, 각 80자 이내로 짧게.', user, 12000))
    if not j.get('title'):
        raise RuntimeError('주간 총평 형식이 틀림')
    for k in ('this_week', 'changed', 'good', 'bad', 'risk', 'bottleneck', 'watch'):
        if isinstance(j.get(k), list):
            j[k], cut = keep_sourced(j[k], user)
            for l, b in cut:
                print(f'  주간 {k}: 카드에 없는 숫자 {b} — 뺌: {l[:60]}')
    wk = ['첫째', '둘째', '셋째', '넷째', '다섯째'][min(no, 5) - 1]
    j.update({'month': month, 'week': no, 'label': f"{m0.month}월 {wk} 주" + (' · 월 마감' if final else ''), 'from': start.isoformat(), 'to': friday.isoformat(),
              'n_calls': len(allm), 'n_new': len(new), 'new': [c['ticker'] for c in new], 'final': final,
              'through': max(c['call_date'][:10] for c in allm), 'model': tier('judge'), 'made_at': now().isoformat(timespec='seconds')})
    one = make_one(j, user)
    if one:
        j['one'] = one
    doc['weeks'] = [w for w in doc['weeks'] if not (w.get('month') == month and w.get('week') == no)] + [j]
    doc['weeks'].sort(key=lambda w: w['to'], reverse=True)
    doc['weeks'] = doc['weeks'][:30]
    json.dump(doc, open(out_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"week {j['label']}: 이달 누적 {len(allm)}건(이번 주 새 {len(new)}건) → radar/monthly.json")


def chain_of(c):
    return f"{c.get('chain') or ''}/{c.get('node') or ''}"


def do_briefs(R, keep=12, limit=8):
    out_p = os.path.join(HUB, 'radar', 'briefs.json')
    old = {}
    if os.path.exists(out_p):
        try:
            old = {b['key']: b for b in json.load(open(out_p, encoding='utf-8')).get('items', [])}
        except Exception:
            old = {}
    C = R.get('companies') or {}
    rep = sorted([c for c in C.values() if c.get('status') == 'reported' and c.get('call_date')], key=lambda c: c['call_date'], reverse=True)[:keep]
    items, made, calls, failed = [], 0, 0, []
    max_calls = limit * 2   # 두 번째 시각(12/20): 실패가 이어져도 호출은 성공 한도의 두 배까지만(재시도 포함)

    def good_lines(j, c):
        ls = j.get('lines') if isinstance(j, dict) else None
        ls = [l.strip() for l in ls if isinstance(l, str) and l.strip()][:5] if isinstance(ls, list) else []
        ls, cut = keep_sourced(ls, card_digest(c))  # 12/9 수치 자동화 — 입력 카드에 없는 숫자를 쓴 줄은 뺀다(지어낸 숫자 0)
        for l, b in cut:
            print(f'  {c["ticker"]}: 카드에 없는 숫자 {b} — 줄 뺌: {l[:60]}')
        return ls
    for c in rep:
        key = f"{c['ticker']}|{c['call_date']}"
        if key in old:
            items.append(old[key])
            continue
        if made >= limit or calls >= max_calls:
            continue
        # 12/20 깊이 점검: 900토큰이면 답이 잘려(12/18 07:47~12/19 19:41 17회 모두 out=900) JSON을 못 읽고 MU를 36시간 건너뜀 → 2000 + 검증 뒤 3줄 미만이면 짧게 한 번 더
        dig = json.dumps(card_digest(c), ensure_ascii=False)
        j = jfrom(ask(tier('work'), SYS_BRIEF, dig, 2000))
        calls += 1
        lines = good_lines(j, c)
        if len(lines) < 3 and calls < max_calls:
            print(f'  {c["ticker"]}: 쓸 줄 {len(lines)}개 — 짧게 다시')
            j = jfrom(ask(tier('work'), SYS_BRIEF + ' 설명 없이 JSON 한 덩어리만, 줄마다 70자 안으로.', dig, 2000))
            calls += 1
            lines = good_lines(j, c)
        if len(lines) < 3:
            print(f'  {c["ticker"]}: 줄 수 모자람 — 건너뜀(failed에 적음)')
            failed.append({'key': key, 'at': now().isoformat(timespec='seconds'), 'lines': len(lines)})
            continue
        items.append({'key': key, 'ticker': c['ticker'], 'ko': c.get('ko'), 'call_date': c['call_date'], 'period': c.get('period'),
                      'node': chain_of(c), 'lines': lines, 'tag': (j.get('tag') if isinstance(j, dict) else '') or '', 'model': tier('work'),
                      'made_at': now().isoformat(timespec='seconds')})
        made += 1
        print(f'  압축 {c["ticker"]} {c["call_date"]} ({len(lines)}줄)')
    items.sort(key=lambda b: b['call_date'], reverse=True)
    doc = {'made_at': now().isoformat(timespec='seconds'), 'items': items[:keep]}
    if failed:
        doc['failed'] = failed   # 이번 회차에 못 만든 콜(대세 재료는 handoff로 대신 채움 — stance.radar_cards)
    json.dump(doc, open(out_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'briefs: 새로 {made}건, 못 만듦 {len(failed)}건, 호출 {calls}회, 모두 {len(items[:keep])}건 → radar/briefs.json')


def do_month(R, month):
    out_p = os.path.join(HUB, 'radar', 'monthly.json')
    doc = {'months': []}
    if os.path.exists(out_p):
        try:
            doc = json.load(open(out_p, encoding='utf-8'))
        except Exception:
            pass
    C = R.get('companies') or {}
    end = (dt.date.fromisoformat(month + '-01') + dt.timedelta(days=32)).replace(day=1)
    rep = [c for c in C.values() if not c.get('scout') and c.get('status') == 'reported' and c.get('call_date') and c['call_date'] < end.isoformat()]
    rep.sort(key=lambda c: (c.get('chain') or '', c.get('node') or '', c.get('mcap_rank') or 999))
    user = json.dumps({'기준 달': month, '회사 수': len(rep), '회사 카드': [dict(card_digest(c, short=True), 마디=chain_of(c)) for c in rep]}, ensure_ascii=False)
    j = jfrom(ask(tier('judge'), motto.guide('radar').strip() + '\n\n' + SYS_MONTH, user, 12000))
    if not j.get('title'):
        # 12/8 20:35 첫 실행이 4000토큰에서 잘려 형식이 깨짐 — 한도를 늘리고, 그래도 깨지면 짧게 한 번 더
        j = jfrom(ask(tier('judge'), motto.guide('radar').strip() + '\n\n' + SYS_MONTH + ' 목록마다 3~4개, 각 80자 이내로 짧게.', user, 12000))
    if not j.get('title'):
        raise RuntimeError('총평 형식이 틀림')
    for k in ('good', 'bad', 'risk', 'bottleneck', 'watch'):  # 12/9 수치 자동화 — 카드 요지에 없는 숫자를 쓴 항목은 뺀다
        if isinstance(j.get(k), list):
            j[k], cut = keep_sourced(j[k], user)
            for l, b in cut:
                print(f'  총평 {k}: 카드에 없는 숫자 {b} — 뺌: {l[:60]}')
    j.update({'month': month, 'n_calls': len(rep), 'through': max(c['call_date'] for c in rep) if rep else '', 'model': tier('judge'),
              'made_at': now().isoformat(timespec='seconds')})
    doc['months'] = [m for m in doc.get('months', []) if m.get('month') != month] + [j]
    doc['months'].sort(key=lambda m: m['month'], reverse=True)
    json.dump(doc, open(out_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'monthly {month}: 콜 {len(rep)}건 → radar/monthly.json')


def save_runs(job):
    if not RUNS:
        return
    d = os.path.join(HUB, 'core', 'radar', 'api', 'runs', f'{now():%Y-%m}')
    os.makedirs(d, exist_ok=True)
    usd = round(sum(r['usd'] for r in RUNS), 4)
    json.dump({'job': 'monthly-' + job, 'at': now().isoformat(timespec='seconds'), 'usd': usd,
               'tokens': {'in': sum(r['in'] for r in RUNS), 'out': sum(r['out'] for r in RUNS)}, 'calls': RUNS}, open(os.path.join(d, f'monthly-{job}-{now():%Y%m%d-%H%M%S}.json'), 'w'), ensure_ascii=False, indent=1)
    print(f'사용: {len(RUNS)}회 ${usd}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--briefs', action='store_true')
    ap.add_argument('--month', nargs='?', const='last')
    ap.add_argument('--last-day', action='store_true')
    ap.add_argument('--week', nargs='?', const='last', help='주간 총평 — 금요일 날짜(기본: 지난 금요일)')
    ap.add_argument('--week-backfill', action='store_true', help='이번 달 지나간 주를 첫째 주부터 차례로(처음 한 번)')
    ap.add_argument('--month-final', action='store_true', help='말일 밤: 그 달 마지막 누적 총평(월 마감)')
    a = ap.parse_args()
    if a.week or a.week_backfill or a.month_final:
        if not keys():
            print('API 키 없음 — 건너뜀')
            return 0
        R = load_R()
        t = now().date()
        try:
            if a.month_final:
                if (t + dt.timedelta(days=1)).day != 1:
                    print('말일 아님 — 건너뜀')
                    return 0
                do_week(R, t, final=True)   # 말일(주 중간이어도) 그날까지 누적 = 그 달 마감
            elif a.week_backfill:
                f = t.replace(day=1) + dt.timedelta(days=(4 - t.replace(day=1).weekday()) % 7)
                while f <= t:
                    do_week(R, f)
                    f += dt.timedelta(days=7)
            else:
                f = dt.date.fromisoformat(a.week) if a.week != 'last' else t - dt.timedelta(days=(t.weekday() - 4) % 7)
                # 이달 앞 주 총평이 빠져 있으면(처음·서버 멈춤) 첫째 주부터 차례로 먼저 — 누적 맥락이 이어지게
                have = set()
                try:
                    have = {w['to'] for w in json.load(open(os.path.join(HUB, 'radar', 'monthly.json'), encoding='utf-8')).get('weeks', [])}
                except Exception:
                    pass
                m0 = f.replace(day=1)
                g = m0 + dt.timedelta(days=(4 - m0.weekday()) % 7)
                while g < f:
                    if g.isoformat() not in have:
                        do_week(R, g)
                    g += dt.timedelta(days=7)
                do_week(R, f)
        finally:
            save_runs('week')
        return 0
    if a.last_day and (now().date() + dt.timedelta(days=1)).day != 1:
        print('말일 아님 — 건너뜀')
        return 0
    if not keys():
        print('API 키 없음 — 건너뜀')
        return 0
    R = load_R()
    try:
        if a.briefs:
            do_briefs(R)
        if a.month:
            m = a.month
            if m == 'last':
                t = now().date()
                # 1일~3일에 돌면 지난달, 그 밖(손으로 부름)은 이번 달(지금까지)
                m = ((t.replace(day=1) - dt.timedelta(days=1)) if t.day <= 3 else t).strftime('%Y-%m')
            do_month(R, m)
    finally:
        save_runs('briefs' if a.briefs and not a.month else 'month' if a.month and not a.briefs else 'both')
    return 0


if __name__ == '__main__':
    sys.exit(main())
