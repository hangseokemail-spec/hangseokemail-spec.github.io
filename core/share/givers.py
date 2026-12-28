#!/usr/bin/env python3
"""앱마다 무엇을 내놓는지. 앱이 이미 만들어 둔 파일을 읽기만 하고, 앱의 계산이나 파일은 건드리지 않는다.

읽는 함수는 (자료의 날짜, 쪽지들)을 돌려준다. 읽을 파일이 없으면 None, 파일은 있는데 전할 것이 없으면 빈 목록.
쪽지 = (무엇에 대한 것, 방향, 상태, 한 줄, [세부])
  무엇에 대한 것  티커 · 'MARKET'(미국 시장) · '업종:통신 장비'
  방향            'up'(좋게 봄) · 'mid'(기다림) · 'down'(나쁘게 봄) · None(사실만 전함)
  상태            언제 바뀌었는지 셀 때 쓰는 짧은 말. 숫자처럼 날마다 흔들리는 것은 넣지 않는다
  세부            왜 그렇게 봤는지, 근거 숫자, 언제 답이 바뀌는지. 첫 줄이 가장 중요한 이유다. 앱이 공개한 값과 문장만 옮긴다
방향은 앱이 스스로 낸 답이 있을 때만 적는다. 답이 없는 앱의 방향을 여기서 지어내지 않는다."""
import datetime as dt
import glob
import json
import os
import re
from zoneinfo import ZoneInfo

MARKET = 'MARKET'
HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KST, NY = dt.timezone(dt.timedelta(hours=9)), ZoneInfo('America/New_York')


def load(*p):
    try:
        with open(os.path.join(*p), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def newest(pattern):
    fs = sorted(glob.glob(pattern))
    return load(fs[-1]) if fs else None


def short(s, n=90):
    s = ' '.join(str(s or '').split())
    return s if len(s) <= n else s[:n - 1].rstrip() + '…'


def money(v):
    return f'${v:,.2f}'


def until(hub, day):
    """미국 종가로 만든 자료가 언제부터 묵은 것이 되는가. 그다음 거래일 장이 끝나는 때(한국 시각)"""
    c = (load(hub, 'core/calendar.json') or load(HUB, 'core/calendar.json'))['us']
    d = dt.date.fromisoformat(day) + dt.timedelta(days=1)
    while d.weekday() > 4 or d.isoformat() in c['closed']:
        d += dt.timedelta(days=1)
    h = c['half_close'] if d.isoformat() in c['half_days'] else c['close']
    return dt.datetime.fromisoformat(f'{d}T{h}').replace(tzinfo=NY).astimezone(KST).isoformat(timespec='minutes')


def gap(v):
    return f"{abs(v):g}% {'위' if v >= 0 else '아래'}"


def lines(*xs):
    """빈 줄은 빼고 짧게 다듬는다"""
    return [short(x, 400) for x in xs if x]


def chart(hub, x):
    d = load(hub, 'chart/data/index.json')
    way = {'매수': 'up', '분할매수': 'up', '관망': 'mid', '분할매도': 'down', '매도': 'down'}
    if not d:
        return None
    out = [(r['t'], way[r['v']], r['v'], f"{r['v']}({r.get('p') or '추세'})", lines(
        f"주가가 200일 평균선보다 {gap(r['d2'])}" if r.get('d2') is not None else '', f"1년 최고 종가보다 {abs(r['h52']):g}% 낮음" if r.get('h52') else '', f"1년 최저 종가보다 {r['l52']:g}% 높음" if r.get('l52') else '',
        f"최근 한 달 {r['r1']:+g}%" if r.get('r1') is not None else '', f"상대 강도 {r['rs']:g}(99가 가장 강함)" if r.get('rs') is not None else '')) for r in d['list'] if r.get('v') in way]
    t = (d.get('market') or {}).get('turn') or {}
    if t.get('phase'):
        out.append((MARKET, None, t['phase'], f"시장 단계 {t['phase']}, 꼭지 위험 {t.get('top_score')}점({t.get('top_band')}), {t.get('bottom_band')}", lines(
            *(f'{k}: {v:g}' if isinstance(v, (int, float)) and not isinstance(v, bool) else '' for k, v in (t.get('facts') or {}).items()))))
    return d['asof'], out


def ta(hub, x):
    d = load(hub, 'ta/data/index.json')
    if not d:
        return None
    c = {k: i for i, k in enumerate(d['cols'])}
    way = {'buy': ('up', '사도 됨'), 'wait': ('mid', '기다리기, 평균선 위'), 'edge': ('mid', '기다리기, 평균선 아래'), 'avoid': ('down', '위험')}      # 앱과 같은 이름. 차트만 본 답이라 매도 권유가 아니다(12/24 석스님)

    def more(r):
        g = lambda k: r[c[k]] if k in c else None  # noqa: E731
        up = g('need') and g('need') > g('close') * 1.0001
        some = g('stage') == 'trim' and g('state') != 'avoid' and (g('peak') or 0) > (g('sell') or 0)      # ta/act.js have()와 같은 조건
        return lines('차트만 본 답이라 매도 권유가 아닙니다' if g('state') == 'avoid' else '이미 갖고 있다면 위험 시작(고점에서 내려옴)' if some else '', f"{money(g('need'))} 위에서 마감해야 살 조건을 다시 봅니다" if up and g('state') != 'buy' else '', f"파는 선 {money(g('sell'))}, 확정 종가 {money(g('close'))}" if g('sell') else '', f"이 상태로 {g('days')}거래일째" if g('days') else '')
    return d['asof'], [(r[c['t']], *way[r[c['state']]], way[r[c['state']]][1], more(r)) for r in d['rows'] if r[c['state']] in way]


ENTRY = {'buy': ('up', '사세요'), 'wait': ('mid', '기다리세요'), 'avoid': ('down', '사지 마세요')}


def expect(g):
    """저울이 셈한 예상 수익률 한 줄. 문장이 아니라 회사별 파일의 er 칸에서 읽는다(문구가 바뀌어도 빠지지 않게)"""
    return f"지금 주가에 사면 예상 수익률 연 {g['er'] * 100:.1f}%(기준 9%)" if g.get('er') is not None else ''


def fund(hub, x):
    d = load(hub, 'fund/list.json')
    if not d:
        return None
    each = {t: g for f in glob.glob(os.path.join(hub, 'fund/g*.json')) for t, g in (load(f) or {}).items()}
    return dt.datetime.fromisoformat(d['data_as_of']).astimezone(NY).date().isoformat(), [(r['ticker'], ENTRY[r['entry']][0], ENTRY[r['entry']][1], f"{ENTRY[r['entry']][1]}({r['label']})",
                                    lines(expect(each.get(r['ticker']) or {}), r.get('line'), *(f"{p['name']}: {p['text']}" for p in ((r.get('scores') or {}).get('buy') or {}).get('parts') or []))) for r in d['rows'] if r.get('entry') in ENTRY]


def pb(hub, x):
    d = load(hub, 'pb/board.json')
    if not d:
        return None
    return d['asof'], [(r['t'], *ENTRY[r['buy']['a']], ENTRY[r['buy']['a']][1], lines(*(r['buy'].get('why') or []), *(f"{n['what'] if 'what' in n else n.get('by')}: {n['then']}" for n in r['buy'].get('next') or [] if n.get('then'))))
                       for r in d['rows'] if r['buy'].get('a') in ENTRY]


def radar(hub, x):
    """레이더의 판정은 비밀번호 안에만 둔다(12/15 결정). 그래서 verdict 칸은 아예 읽지 않고, 지난 분기와 달라진 사실(changed)만 옮긴다"""
    d = load(hub, 'radar/latest.json') or load(hub, 'radar/handoff.json')     # latest는 회사마다 가장 새 콜, handoff는 최근 30일만
    if not d:
        return None
    out = []
    for r in d['items']:
        say = next((c['text'] for c in r.get('changed') or [] if c.get('text')), None)
        if say:
            out.append((r['t'], None, str(r['call_date']), short(f"{r['call_date'][5:].replace('-', '/')} 실적: {say}", 130), lines(
                *(c.get('text') for c in r['changed']), *(f"회사 전망 {g.get('item')}: {g.get('value')}(지난번과 비교: {g.get('vs_prev') or '모름'})" for g in r.get('guide') or [] if g.get('item')),
                *(r.get('warnings') or []), *(f"{c['ticker']}와의 관계(두 회사 콜에서 모두 확인): {c['line']}" for c in [c for c in r.get('links') or [] if c.get('conf') == 'confirmed' and c.get('line')][:4]))))
    return d['built'][:10], out


def etf(hub, x):
    d = load(hub, 'core/etf/board.json')
    if not d:
        return None
    held, out = {t: n for t, _, n, _ in d['common']}, []
    for f in d.get('flow') or []:
        more, less = f.get('new', 0) + f.get('buy', 0), f.get('sell', 0) + f.get('out', 0)
        out.append((f['t'], None, f'늘림 {more} 줄임 {less}', f"국내 액티브 ETF {more}개가 늘리고 {less}개가 줄임" + (f", 모두 {held[f['t']]}개가 담음" if f['t'] in held else ''),
                    lines(f"새로 담음 {f.get('new', 0)}, 더 담음 {f.get('buy', 0)}, 덜어 냄 {f.get('sell', 0)}, 다 팖 {f.get('out', 0)}")))
    moved = {f['t'] for f in d.get('flow') or []}
    out += [(t, None, '담음', f'국내 액티브 ETF {n}개가 담음') for t, n in held.items() if t not in moved]
    return d['asof'], out


def guru(hub, x):
    d = load(x['guru'], 'data/stats.json') if x.get('guru') else None
    b = next((s for s in d or [] if s.get('sec') == 'brief'), None)
    if not b:
        return None
    q = f"{b['p'][:4]}년 {(int(b['p'][5:7]) + 2) // 3}분기"
    mv = next((s['q'].get(b['p'], {}).get('all', {}).get('rows', []) for s in d if s.get('sec') == 'moves'), [])
    both = {t: r for r in mv if len(r) > 5 for t in (r[0], r[5])}                 # 알파벳처럼 두 종류를 합쳐 센 줄(앱 첫 화면과 같은 수)
    out, seen = [], set()
    for kind in ('inflow', 'outflow', 'split'):                                 # 비중 변화 상위 · 산 곳과 판 곳이 갈린 종목. 한 종목이 두 묶음에 들면 한 번만
        for c in b['cards'].get(kind) or []:
            if not c.get('k') or c['k'] in seen:
                continue
            seen.add(c['k'])
            out.append((c['k'].replace('.', '-'), None, f"{b['p']} {kind}", f"구루 30곳 {q}: 산 곳 {c.get('nb')}, 판 곳 {c.get('ns')}", lines(
                '산 곳: ' + ', '.join(r[0] for r in c['buy']) if c.get('buy') else '',
                '판 곳: ' + ', '.join(r[0] for r in c['sell']) if c.get('sell') else '',
                f"포트폴리오 비중 변화 합계 {c['score']:+.1f}%p(주가 변화 포함)" if c.get('score') is not None else '',
                '{0}와 {5}를 합쳐 세면 늘린 곳 {2}, 줄인 곳 {3}'.format(*both[c['k']]) if c['k'] in both else '')))
    return b['filed'], out


def top100(hub, x):
    """순위는 시가총액이라 의견이 아니다. 다른 앱에 없는 두 가지, 증권가 의견의 변화와 내부자 매수만 전한다"""
    d = load(x['top100'], 'data/top100.json') if x.get('top100') else None
    if not d:
        return None
    out = []
    for r in d['rows']:
        ins, rec, say = r.get('ins30') or {}, r.get('recd') or {}, []
        if ins.get('buy_n'):
            say.append(f"최근 30일 내부자 {ins.get('buyers')}명이 삼")
        if abs(rec.get('d') or 0) >= .1:                                        # 5점 척도에서 0.1 넘게 움직였을 때만
            say.append(f"증권가 의견이 한 달 새 {'나아짐' if rec['d'] < 0 else '나빠짐'}")
        if say:
            out.append((r['t'], None, ' '.join(say), ', '.join(say), lines(
                f"증권가 의견: 사라 {rec.get('buy')}, 그대로 {rec.get('hold')}, 팔라 {rec.get('sell')}" if rec.get('buy') is not None else '',
                f"증권가 목표 주가 평균 {money(r['tgt'])}(지금보다 {(r['tgt'] / r['px'] - 1) * 100:+.0f}%)" if r.get('tgt') and r.get('px') else '',
                f"앞으로 1년 이익으로 본 PER {r['fpe']:g}배" if r.get('fpe') else '')))
    return d['snap'][:10], out


def names100(hub, x):
    """지금 명단 100곳. 자연선택(core/evo)이 이 안에서만 겨룬다"""
    d = load(x['top100'], 'data/top100.json') if x.get('top100') else None
    return sorted({r['t'] for r in d['rows']}) if d else None


def edition(hub):
    """가장 새 정식판. 연습본과 견본은 건너뛴다"""
    fs = sorted(glob.glob(os.path.join(hub, 'core/brief/editions/20*.json')), reverse=True)
    return next((d for d in map(load, fs[:8]) if d and not d.get('rehearsal') and not d.get('sample')), None)


def brief(hub, x):
    d = edition(hub)
    if not d:
        return None
    out, ed, nums = [], d['edition'], d.get('nums') or {}

    def full(s):
        """글 속 숫자 자리표를 판에 잠긴 숫자로 채운다. 못 채우면 그 글은 넘기지 않는다"""
        s = re.sub(r'{{(\w+)}}', lambda m: str((nums.get(m[1]) or {}).get('d') or m[0]), s or '')
        return '' if '{{' in s else s
    b = d.get('brief') or {}
    r = b.get('regime') or {}
    if r.get('name'):
        out.append((MARKET, None, r['name'], short(r['name']), lines(full(r.get('why')), *(f"신호: {full(s.get('what'))}" for s in b.get('signals') or [] if full(s.get('what'))), *(f"흘려들을 것: {full(s.get('what'))}" for s in b.get('noise') or [] if full(s.get('what'))))))
    for h in (d.get('front') or {}).get('hot') or []:
        if h.get('lead'):
            out.append((h['lead'], None, f"{ed} {h['rank']}", short(f"{ed[5:].replace('-', '/')} 핫이슈: {h['title']}", 120), lines(full(h.get('meaning')), *(full(f) for f in h.get('fact') or []))))
    return ed, out


def wind(hub, x):
    d = edition(hub)
    w = ((d or {}).get('snap') or {}).get('wind') or {}
    return (w['date'], [(MARKET, None, f"{round(w['w'] / 10) * 10}점대", f"시장 점수 100점 만점에 {w['w']:g}점")]) if w.get('w') is not None else None


def seokonomy(hub, x):
    d, out = newest(os.path.join(hub, 'core/seokonomy/next/20*.json')), []
    if not d:
        return None
    for c in d.get('cards') or []:
        out.append((f"업종:{c['sub_ko']}", None, c['state'], f"다음 대장 후보 {c['card']}번: {c['sub_ko']}({c['state']})"))
    i = ((load(hub, 'core/seokonomy/issues/index.json') or {}).get('issues') or [{}])[0]
    if i.get('headline'):
        out.append((MARKET, None, i['date'], short(i['headline']), lines(i.get('summary'))))
    return d['asof'], out


def regime(hub, x):
    d = load(hub, 'regime/verdict.json')
    if not d or (d.get('stance') or {}).get('entry') not in ENTRY:
        return None
    al = d.get('alarms') or []
    return d['asof'], [(MARKET, ENTRY[d['stance']['entry']][0], d['label'], short(f"{d['label']}. 새로 사는 것은 {ENTRY[d['stance']['entry']][1]}"), lines(
        d.get('one_liner'), '울린 경보: ' + (', '.join(a['name'] for a in al if a.get('on')) or '없음'), '조용한 경보: ' + (', '.join(a['name'] for a in al if not a.get('on')) or '없음'),
        *(f"S&P 500이 {f['price']:,.0f} {f['side']}에서 {f['days']}일 마감하면 {f['label']}(으)로 바뀜" for f in d.get('flips') or [])))]


def stance(hub, x):
    d = load(hub, 'core/stance/current.json')
    way = {'공격': 'up', '중립': 'mid', '수비': 'down'}
    return (d['day'], [(MARKET, way[d['direction']], f"{d['phase']} {d['direction']}", f"{d['phase']}, {d['direction']}, 확신 {d['conf']}%", lines(
        *((d.get('why') or {}).get(k) for k in ('all', 'fund', 'senti', 'macro')), *(f"답이 바뀌는 조건: {i['text']}" for i in d.get('invalid_if') or []), f"{d['valid_until']}까지 유효" if d.get('valid_until') else ''))]) if d and d.get('direction') in way else None


def criteria(hub, x):
    ax = ((load(hub, 'core/criteria/state.json') or {}).get('v2') or {})
    s = {k: v.get('단계') for k, v in (ax.get('축') or {}).items()}
    return (ax['asof'], [(MARKET, None, ' '.join(f'{k} {v}' for k, v in s.items()), '원칙 규칙의 보유 단계: ' + ', '.join(f'{k} {v}' for k, v in s.items()), lines(
        *(f"{k}: 200일선보다 {gap(v['200일선까지 %'])}, 12개월 수익 {v['12개월 총수익 %']}%(단기채 {v['단기채 12개월 %']}%), 다시 늘릴 값 {v['다시 들 값(200일선)']}, 줄일 값 {v['덜기선']}" for k, v in ax['축'].items() if v.get('덜기선') and v.get('200일선까지 %') is not None)))]) if s and ax.get('asof') else None


def research(hub, x):
    """비공개. 리포트 내용이라 공개 게시판에는 싣지 않는다(재배포 금지)"""
    d = load(x['ledger'], 'research/www/sheets/index.json') if x.get('ledger') else None
    return (f"{d[0]['d'][:4]}-{d[0]['d'][4:6]}-{d[0]['d'][6:]}", [(MARKET, None, d[0]['d'], f"{d[0]['t']} (주제: {', '.join(d[0]['k'])})", sheet(x['ledger'], d[0]['d']))]) if d else None


def sheet(ledger, day):
    """리포트 한 장의 글만. 비공개 장부 안에서만 돈다"""
    try:
        with open(os.path.join(ledger, 'research/www/sheets', f'{day}.html'), encoding='utf-8') as f:
            s = re.sub(r'<(style|script)\b.*?</\1>', '', f.read(), flags=re.S)
    except OSError:
        return []
    return [short(re.sub(r'<[^>]+>', ' ', s), 6000)]


def future(hub, x):
    """이미 와 있는 미래의 지도(core/future/map.json). 변화만 옮기고 회사 이름과 추천은 싣지 않는다."""
    d = load(hub, 'core/future/map.json')
    out = []
    for p in (d or {}).get('pieces') or []:
        now = f"{p['of']} 가운데 {p['now']:g}%" if p.get('now') is not None else f"{p['of']} 가운데 몇 %인지 모름"
        out.append((f"변화:{p['name']}", None, p['verdict'], short(f"{p['name']}: {now}, 판정 {p['verdict']}", 120), lines(
            f"1년 전 {p['prev']:g}%" if p.get('prev') is not None else '1년 전 값은 모름',
            f"{p['by'].replace('-', '년 ')}월까지 20%를 넘을 확률 {p['p20']}%(협의체 판단)" if p.get('p20') else '',
            f"{'틀렸다고 볼 조건' if p['kind'] == '조각' else '다시 볼 조건'}: {p['wrong']}, 확인일 {p['check']}")))
    return (d['locked'], out) if out else None


# way 그 앱만의 방식 · root 근거의 뿌리(뿌리가 같으면 근거 하나로 센다) · uses 이미 재료로 쓰는 앱 · mix 다른 앱의 답을 합친 답 · late 이보다 묵으면 '늦음'(날) · us 자료 날짜가 미국 종가 날짜(다음 장이 끝나면 '묵음')
GIVERS = {
    'fund': dict(name='펀더멘털 저울', way='공시와 어닝콜로 회사의 값을 셈합니다', root='실적·공시', read=fund, late=5, us=True),
    'radar': dict(name='실적 레이더', way='실적과 어닝콜에서 달라진 점을 찾습니다', root='실적·공시', read=radar, late=3),
    'chart': dict(name='차트 시그널', way='주가 흐름과 상대 강도로 매수·매도를 가릅니다', root='주가', read=chart, late=5, us=True),
    'ta': dict(name='타점', way='차트만 보고 살 가격과 파는 선을 정합니다', root='주가', read=ta, late=5, us=True, renamed={'팔 때': '위험'}),
    'pb': dict(name='석스 콜', way='펀더멘털 저울·타점·시장국면을 합쳐 한마디로 답합니다', root='합친 답', read=pb, late=5, us=True, uses=('fund', 'ta', 'regime'), mix=True),
    'etf': dict(name='액티브 ETF', way='국내 운용사가 실제로 늘리고 줄인 것을 셉니다', root='국내 운용사 매매', read=etf, late=5),
    'guru': dict(name='구루들의 생각', way='미국 큰손의 분기 매매를 모읍니다', root='미국 큰손 매매', read=guru, late=140),
    'top100': dict(name='기업 TOP100', way='큰 회사 100곳의 숫자와 증권가 의견을 모읍니다', root='증권가·내부자', read=top100, late=5, us=True, uses=('radar', 'brief'), names=names100),
    'brief': dict(name='석스 브리프', way='밤새 나온 소식을 고르고 해석합니다', root='소식', read=brief, late=5, uses=('radar', 'chart', 'etf', 'stance')),
    'seokonomy': dict(name='석코노미', way='한 주의 이야기를 엮고 다음 대장 업종을 찾습니다', root='소식', read=seokonomy, late=10, uses=('brief', 'radar', 'guru', 'etf', 'research')),
    'research': dict(name='글로벌 리서치', way='그날 나온 글로벌 증권사 리포트를 한 장에 담습니다', root='증권사 리포트', read=research, late=4, private=True),
    'regime': dict(name='시장국면', way='지수의 오르내림과 경보로 시장을 여섯 국면으로 나눕니다', root='지수', read=regime, late=5, us=True),
    'wind': dict(name='증시 풍향계', way='유동성·심리·추세를 점수 하나로 모읍니다', root='유동성·심리', read=wind, late=6, us=True),
    'stance': dict(name='대세 협의체', way='여러 AI가 따로 판단한 뒤 시장 방향을 정합니다', root='합친 답', read=stance, late=10, uses=('radar', 'brief', 'seokonomy', 'criteria'), mix=True),
    'future': dict(name='이미 와 있는 미래', way='침투율이 낮은 변화가 초기인지 관심이 없는 것인지 가릅니다', root='침투율', read=future, late=200),
    'criteria': dict(name='판단 기준', way='미리 정한 규칙으로 들고 있을 몫을 정합니다', root='지수', read=criteria, late=5, us=True),
}

# 받기만 하는 앱. 자산관리사는 보유가 드러날 수 있어 내놓지 않고, 받은 기록도 비공개 장부에만 남긴다.
# 비공개 쪽지(글로벌 리서치)도 이 앱만 받는다. 공개 글을 쓰는 앱에 주면 리포트 내용이 글로 새어 나갈 수 있다
TAKERS = {'wealth': dict(name='자산관리사', private=True)}

# 글이나 판단을 AI가 쓰는 앱. 자기 결과물을 먼저 저장한 뒤에 읽는다.
# id 결과물 한 회차의 이름(파일 길과 내용에서) · made 세상에 나온 결과물 {이름: 나온 시각}. 시각을 못 읽으면 값이 None
def _date(path, d):
    m = re.findall(r'20\d\d-\d\d-\d\d', path)
    return m[-1] if m else None


def _at(path, d):
    return d.get('at')


def _brief(hub, ledger):
    return {os.path.basename(f)[:10]: (load(f) or {}).get('published_at') for f in sorted(glob.glob(os.path.join(hub, 'core/brief/editions/20*.json')))[-12:]}


def _seokonomy(hub, ledger):
    return {i['date']: (load(hub, 'core/seokonomy/issues', f"{i['date']}.json") or {}).get('published_at') for i in ((load(hub, 'core/seokonomy/issues/index.json') or {}).get('issues') or [])[:4]}


def _logged(pattern):
    """결정마다 파일 하나씩 남는 앱. 그 파일의 at이 이름이자 시각이다"""
    out = {}
    for f in sorted(glob.glob(pattern), key=os.path.basename)[-30:]:
        at = (load(f) or {}).get('at')
        out[at or os.path.basename(f)] = at
    return out


READERS = {
    'brief': dict(id=_date, made=_brief),
    'seokonomy': dict(id=_date, made=_seokonomy),
    'stance': dict(id=_at, made=lambda hub, ledger: _logged(os.path.join(hub, 'core/stance/log/20*.json'))),
    'wealth': dict(id=_at, made=lambda hub, ledger: _logged(os.path.join(ledger, 'wealth/judgments/*/20*.json')) if ledger else {}),
}


def uses(app):
    """그 앱이 재료로 쓰는 앱들(재료의 재료까지). 회차마다 실제로 썼는지까지는 모르므로 '들어 있을 수 있음'으로만 말한다"""
    out, todo = set(), list(GIVERS.get(app, {}).get('uses', ()))
    while todo:
        a = todo.pop()
        if a not in out:
            out.add(a)
            todo += GIVERS[a].get('uses', ())
    return out - {app}
