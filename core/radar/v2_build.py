#!/usr/bin/env python3
"""실적 레이더 v2 — radar.json · signals.json 만들기(코드, AI 0). 모양 약속: radar-v2 data-schema.md(DESIGN.md radar.json + ★).

읽는 것
  허브(공개): core/data/symbols.json · core/data/earnings_cal.json · chart/data/t·stock/data/px(주가) · TOP100 표(seoks.app/top100/data/top100.json 사본)
  허브(공개): core/radar/universe.json(명부 — universe.py, 없으면 TOP100 표 + EXTRA8) · core/radar/chains.json(실 정의 — 없으면 작업 폴더 사본)
  작업 폴더: numbers.json(core/radar/sec_numbers.py) · chains.json(옛 사본) · top100.json
  비공개 seoks-ledger: radar/cards_api/<발표일>-<티커>.json(api_card.py — 검사 통과본이 있으면 left·changed·guide·bneck·said_vs_done을 이 카드에서 먼저) · radar/calls_ko/<키>.json(qa_check 통과본) · radar/data/data.json(1차 시험판 8개사 — 보도자료 숫자·가이던스·관계선) · digest/calls(있는 콜 목록)
쓰는 것: <out>/radar.json · <out>/signals.json  (비공개 — 공개 허브·seoks.app에 올리지 않는다)

  python3 core/radar/v2_build.py --hub . --ledger <seoks-ledger> --work <작업 폴더> --out <폴더>
"""
import argparse, datetime as D, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build import load_px, reaction, session_of  # 1차 시험판과 같은 주가 반응 계산
from rules import QWIN, svd_kind  # 분기 맞댐 창·약속 대비 실적 근거 종류(여러 파일이 같이 씀)

KO = {  # chains.json names에 없는 회사(시총 100위 + 8개사)
    'BRK-A': '버크셔 해서웨이', 'SPCX': '스페이스X', 'SKHY': 'SK하이닉스', 'GOOGL': '알파벳(구글)', 'LLY': '일라이릴리',
    'NFLX': '넷플릭스', 'SAP': 'SAP', 'ANET': '아리스타', 'IBM': 'IBM', 'MUFG': '미쓰비시UFJ', 'BABA': '알리바바', 'CRWD': '크라우드스트라이크',
    'DELL': '델', 'GILD': '길리어드', 'AXP': '아메리칸익스프레스', 'DIS': '디즈니', 'GEV': 'GE버노바', 'TD': 'TD은행', 'MCD': '맥도날드',
    'VZ': '버라이즌', 'APH': '암페놀', 'PEP': '펩시코', 'KLAC': 'KLA', 'C': '씨티그룹', 'ARM': 'Arm', 'TTE': '토탈에너지',
    'BLK': '블랙록', 'ADI': '아날로그디바이스', 'BHP': 'BHP', 'ABT': '애보트', 'QCOM': '퀄컴', 'WELL': '웰타워', 'TMUS': 'T모바일',
    'NEE': '넥스트에라', 'SHOP': '쇼피파이', 'UNP': '유니언퍼시픽', 'DE': '디어', 'SAN': '산탄데르', 'SONY': '소니', 'SCHW': '찰스슈왑',
    'DHR': '다나허', 'PFE': '화이자', 'COP': '코노코필립스', 'TJX': 'TJX', 'T': 'AT&T', 'ISRG': '인튜이티브서지컬', 'BX': '블랙스톤',
    'CB': '처브', 'AMGN': '암젠', 'WFC': '웰스파고', 'GS': '골드만삭스', 'LIN': '린데', 'CAT': '캐터필러', 'TM': '도요타',
}
ALIAS_KO = {'NVDA': ['엔비', '엔디비아'], 'GOOGL': ['구글', '알파벳'], 'META': ['페북', '페이스북'], 'BRK-A': ['버크셔'], 'LLY': ['릴리'],
            'TSM': ['대만반도체', '티에스엠씨'], 'SKHY': ['하이닉스', '에스케이하이닉스'], 'JPM': ['제이피모건'], 'MSFT': ['마소', 'ms'],
            'AMZN': ['아마존'], 'AAPL': ['애플'], 'AVGO': ['브로드컴'], 'MU': ['마이크론'], 'ANT': ['앤트로픽', '클로드'], 'SPCX': ['스페이스엑스'],
            'PLTR': ['팔란'], 'COST': ['코스트코'], 'UNH': ['유나이티드'], 'HD': ['홈디포'], 'PG': ['피앤지', '프록터앤갬블'], 'KO': ['코크', '코카콜라'],
            'JNJ': ['존슨앤드존슨', '제이앤제이'], 'V': ['비자'], 'MA': ['마스터카드'], 'XOM': ['엑슨'], 'CVX': ['셰브런'], 'MRVL': ['마벨'],
            'CRDO': ['크레도'], 'NTAP': ['넷앱'], 'SNOW': ['스노플레이크', '스노우'], 'MDB': ['몽고디비', '몽고'], 'CRM': ['세일즈포스']}
SECTOR_KO = {'Technology': '기술', 'Communication Services': '통신·인터넷', 'Consumer Cyclical': '경기 소비재', 'Consumer Defensive': '필수 소비재',
             'Healthcare': '헬스케어', 'Financial': '금융', 'Financial Services': '금융', 'Energy': '에너지', 'Industrials': '산업재',
             'Basic Materials': '소재', 'Real Estate': '부동산', 'Utilities': '유틸리티'}
EXTRA8 = {'MRVL': ('Marvell Technology', 'Technology'), 'CRDO': ('Credo Technology', 'Technology'), 'NTAP': ('NetApp', 'Technology'),
          'CRM': ('Salesforce', 'Technology'), 'SNOW': ('Snowflake', 'Technology'), 'MDB': ('MongoDB', 'Technology')}
from qa_check import PRE_QA  # 문답 요지를 미리 만드는 곳(시총 20위 + 처음 8개사)
NONE_WHY = {'BRK-A': '버크셔는 실적 콜을 열지 않는다(연례 주주총회만) — 분기 숫자만 본다',
            'ANT': '비상장 시절 자료뿐 — 상장사 실적 콜 녹취가 아직 없다'}
REL_KO = {'customer': '고객', 'supplier': '공급처', 'partner': '협력사', 'competitor': '경쟁사', 'supply': '공급', 'investment': '투자', 'rival': '경쟁사', 'stake': '지분 관계'}
TOPIC_KO = {'demand': '수요', 'supply': '공급', 'guidance': '전망', 'margin': '이익률', 'pricing': '가격', 'capex': '설비투자', 'customers': '고객',
            'inventory': '재고', 'china': '중국', 'competition': '경쟁', 'ai': 'AI'}


def josa(word, a, b):
    """받침 있으면 a(이·을·으로), 없으면 b(가·를·로). 한글이 아니면 b."""
    ch = (word or ' ')[-1]
    if '가' <= ch <= '힣':
        jong = (ord(ch) - 0xAC00) % 28
        if a == '으로' and jong == 8:  # ㄹ 받침은 '로'
            return word + b
        return word + (a if jong else b)
    return word + (a if ch.isdigit() and ch in '0136789' else b)


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def r1(x):
    return None if x is None else round(x, 1)


def fmt_pct(v, plus=True):
    if v is None:
        return None
    return (f'+{v:.0f}%' if v >= 0 else f'−{abs(v):.0f}%') if abs(v) >= 10 else (f'+{v:.1f}%' if v >= 0 else f'−{abs(v):.1f}%')


def sec_quarter(nums, tk, call_date):
    """콜 날짜 바로 앞(QWIN일 안)에 끝난 SEC 분기 — 없으면 None(아직 10-Q/10-K 안 나옴). 100일이던 창은 직전 분기가 잡힐 수 있어 줄임(rules.py)."""
    qs = (nums.get(tk) or {}).get('quarters') or []
    if not qs or not call_date:
        return None, qs
    cd = D.date.fromisoformat(call_date)
    for i in range(len(qs) - 1, -1, -1):
        e = D.date.fromisoformat(qs[i]['end'])
        if 0 <= (cd - e).days <= QWIN:
            return i, qs
    return None, qs


def numbers_from(tk, call_date, nums, t100row, old8):
    i, qs = sec_quarter(nums, tk, call_date)
    n = {}
    if old8 and old8.get('numbers', {}).get('revenue'):
        o = old8['numbers']
        n = {'revenue': o.get('revenue'), 'rev_yoy': o.get('revenue_yoy_pct'), 'rev_yoy_prev': o.get('prev_revenue_yoy_pct'),
             'rev_qoq': o.get('revenue_qoq_pct'), 'gm': o.get('gross_margin_pct'), 'gm_chg_bp': o.get('gross_margin_qoq_bp'),
             'op_margin': o.get('op_margin_pct'), 'eps': o.get('eps'), 'guide_dir': o.get('guide_dir'),
             'guide_next_vs_actual': o.get('guide_next_vs_actual_pct'), 'beat_vs_guide': o.get('beat_vs_guide_pct'),
             'fy_change': o.get('fy_change'), 'inv_yoy': o.get('inventory_yoy_pct'), 'ar_yoy': o.get('receivables_yoy_pct'),
             'capex': o.get('capex'), 'rpo': o.get('rpo'), 'period_end': o.get('period_end'), 'src': '보도자료·SEC XBRL'}
        if i is not None:
            q = qs[i]
            n.setdefault('capex_yoy', q.get('capex_yoy_pct'))
            n['rpo_yoy'] = q.get('rpo_yoy_pct')
        return n
    if i is not None:
        q, p = qs[i], (qs[i - 1] if i else {})
        m = lambda k: (round(q[k] / 1e6, 1) if q.get(k) is not None else None)
        n = {'revenue': m('revenue'), 'rev_yoy': q.get('revenue_yoy_pct'), 'rev_yoy_prev': p.get('revenue_yoy_pct'),
             'rev_qoq': q.get('revenue_qoq_pct'), 'gm': q.get('gross_margin_pct'), 'gm_chg_bp': q.get('gross_margin_qoq_bp'),
             'op_margin': q.get('op_margin_pct'), 'eps': r1(q.get('eps_diluted')) if q.get('eps_diluted') is None else round(q['eps_diluted'], 2),
             'inv_yoy': q.get('inventory_yoy_pct'), 'ar_yoy': q.get('receivables_yoy_pct'), 'capex': m('capex'), 'capex_yoy': q.get('capex_yoy_pct'),
             'rpo': m('rpo'), 'rpo_yoy': q.get('rpo_yoy_pct'), 'period_end': q.get('end'), 'src': 'SEC XBRL'}
        return n
    if t100row:
        return {'rev_yoy': t100row.get('sq'), 'gm': t100row.get('gm'), 'op_margin': t100row.get('om'), 'src': 'TOP100 표(최근 분기·참고)',
                'period_end': None}
    return {}


def history_from(tk, nums, upto=None):
    qs = (nums.get(tk) or {}).get('quarters') or []
    out = []
    for q in qs[-8:]:
        out.append({'end': q['end'], 'revenue': round(q['revenue'] / 1e6, 1) if q.get('revenue') else None, 'yoy': q.get('revenue_yoy_pct'),
                    'gm': q.get('gross_margin_pct'), 'om': q.get('op_margin_pct'), 'eps': round(q['eps_diluted'], 2) if q.get('eps_diluted') is not None else None})
    return out


def warnings_from(n):
    w = []
    ry = n.get('rev_yoy')
    if ry is None:
        return w
    for k, name in (('inv_yoy', '재고'), ('ar_yoy', '매출채권')):
        v = n.get(k)
        # 매출이 몇 배로 느는 회사는 %p 차이가 커 보여도 실제로는 같이 는 것(+387% 대 +366% = 1.04배) — 늘어난 뒤 크기로도 10% 넘게 벌어져야 경고(12/23)
        if v is not None and v - ry >= 10 and ry > -100 and (100 + v) / (100 + ry) >= 1.1:
            w.append(f'{josa(name, "이", "가")} 매출보다 {v - ry:.0f}%p 빠르게 증가(전년 대비 {name} {fmt_pct(v)}, 매출 {fmt_pct(ry)})')
    return w


def guide_dir_of(n, tone):
    g = n.get('guide_dir') or (tone or {}).get('guide_dir')
    return {'raise': 'raise', 'up': 'raise', 'lower': 'lower', 'down': 'lower', 'maintain': 'maintain', 'mixed': 'mixed'}.get(g, None if g in (None, 'none') else g)


def signal_of(n, tone, node):
    """radar-chain 점수 규칙(12/8 합의): +1 가속(+2%p 넘게)·−1 감속·+1 올림&다음 분기 성장≥이번·−1 내림 → 합으로, 공급 부족이면 slow→hold."""
    ry, rp = n.get('rev_yoy'), n.get('rev_yoy_prev')
    gd = guide_dir_of(n, tone)
    if ry is None and gd is None:
        return None
    s = 0
    acc = (ry - rp) if (ry is not None and rp is not None) else None
    if acc is not None:
        s += 1 if acc > 2 else (-1 if acc < -2 else 0)
    gnext = n.get('guide_next_vs_actual')
    if gd == 'raise' and (gnext is None or n.get('rev_qoq') is None or gnext >= n.get('rev_qoq')):
        s += 1
    if gd == 'lower':
        s -= 1
    tight = (tone or {}).get('supply') == 'tight'
    state = 'accel' if s > 0 else ('slow' if s < 0 else 'hold')
    if tight and state == 'slow':
        state = 'hold'
    # 마디에 맞는 숫자 하나
    if node == 'memory' and n.get('gm') is not None:
        label, val = '매출총이익률', f"{n['gm']:.0f}%"
    elif node == 'cloud' and n.get('capex_yoy') is not None:
        label, val = '설비투자 전년比', fmt_pct(n['capex_yoy'])
    elif node in ('apps', 'data', 'software') and n.get('rpo_yoy') is not None:
        label, val = '수주잔고(RPO) 전년比', fmt_pct(n['rpo_yoy'])
    elif ry is not None:
        label, val = '매출 전년比', fmt_pct(ry)
    else:
        label, val = None, None
    m = {'accel': 'up', 'hold': 'flat', 'slow': 'down'}
    return {'state': state, 'value': val, 'say': (tone or {}).get('say'), 'short_supply': tight,
            'signal': m[state], 'num': {'label': label, 'value': val}, 'label': label, 'tight': tight, 'score': s}


def verdict_of(n, tone, warns, changed, guide=None):
    """판정(코드 규칙 — DESIGN 판정 규칙). line은 근거 신호를 사람 말로 이어 붙임(숫자 포함), note는 Gemini 한 줄 정리."""
    good, bad = [], []
    ry, rp = n.get('rev_yoy'), n.get('rev_yoy_prev')
    gd = guide_dir_of(n, tone)
    said = (gd in ('raise', 'lower') and not n.get('guide_dir')
            and not any(g.get('vs_prev') == {'raise': '올림', 'lower': '내림'}[gd] for g in guide or []))   # 숫자 대조 없이 모델이 붙인 말투 딱지에서만 온 방향(12/22 — 근거 줄 없이 '전망을 내림'으로 단정하던 것). 점수·why는 그대로
    if gd == 'raise':
        good.append(('전망 올림', '전망 상향에 가까운 발언(숫자로는 미확인)' if said else '전망 상향'))
    if gd == 'lower':
        bad.append(('전망 내림', '전망 하향에 가까운 발언(숫자로는 미확인)' if said else '전망 하향'))
    if ry is not None and rp is not None:
        if ry - rp > 2:
            good.append((f'성장 빨라짐({fmt_pct(rp)}→{fmt_pct(ry)})', f'매출 성장 {fmt_pct(rp)}→{fmt_pct(ry)}로 빨라짐'))
        elif ry - rp < -2:
            bad.append((f'성장 느려짐({fmt_pct(rp)}→{fmt_pct(ry)})', f'매출 성장 {fmt_pct(rp)}→{fmt_pct(ry)}로 느려짐'))
    bp = n.get('gm_chg_bp')
    if bp is not None:
        if bp >= 50:
            good.append((f'이익률 오름(+{bp / 100:.1f}%p)', f'이익률 {bp / 100:.1f}%p 상승'))
        elif bp <= -50:
            bad.append((f'이익률 내림(−{abs(bp) / 100:.1f}%p)', f'이익률 {abs(bp) / 100:.1f}%p 하락'))
    if warns:
        bad.append(('재고·채권 경고', '재고·매출채권이 매출보다 빠르게 증가'))
    # 새 위험(changed kind risk)은 거의 모든 콜에 하나씩 나와 판정을 흐려 판정에는 안 넣음 — 화면 '달라진 말'에서 보임(12/8)
    tag = 'good' if good and not bad else ('bad' if bad and not good else 'mixed')
    label = {'good': '좋아짐', 'bad': '나빠짐', 'mixed': '섞임'}[tag]
    g, b_ = [x[1] for x in good], [x[1] for x in bad]
    if good and bad:
        line = f"{', '.join(g[:2])}. 그러나 {', '.join(b_[:2])}"
    elif good or bad:
        line = ', '.join((g or b_)[:3])
    else:
        line = (f'매출 {fmt_pct(ry)}, ' if ry is not None else '') + '뚜렷하게 달라진 신호 없음'
    if not re.search(r'\d', line) and ry is not None:
        line = f'매출 {fmt_pct(ry)} · ' + line
    say = (tone or {}).get('say') or ''
    # 경영진 말투(say)를 판정 문장 뒤에 붙이던 것은 뺀다 — 회사 홍보 문장이 판정처럼 읽힘(12/12 B 감사 '말투 섞임' 11곳)
    return {'tag': tag, 'label': label, 'line': line, 'why': [x[0] for x in good + bad], 'note': (tone or {}).get('note'), **({'guide_src': 'tone'} if said else {})}


def reaction_view(rx, session, session_src, read):
    """build.reaction 결과 → 회사 카드 reaction 칸. session(bmo·dmh·amc·None)·base_date(기준 종가 날짜)를 같이 실어 d1이 어느 날 종가 대비인지 알 수 있게."""
    if not rx:
        return None
    return {'d1': rx.get('d1'), 'd1_excess': rx.get('d1_excess'), 'd5': rx.get('d5'), 'since': rx.get('last_chg'),
            'since_date': rx.get('last_date'), 'd5_partial': rx.get('d5_partial'), 'd1_date': rx.get('d1_date'),
            'base_date': rx.get('base_date'), 'session': session, 'session_src': session_src, 'read': read}


def reaction_read(tag, d1):
    if d1 is None:
        return None
    if tag == 'good':
        return '기대 이미 반영' if d1 < -1.5 else ('좋게 받음' if d1 > 1.5 else '담담')
    if tag == 'bad':
        return '나쁜 소식 이미 반영' if d1 > 1.5 else ('실망' if d1 < -1.5 else '담담')
    return '엇갈림 속 상승' if d1 > 1.5 else ('엇갈림 속 하락' if d1 < -1.5 else '담담')


def links_for(tk, edges, ko):
    out = []
    for e in edges or []:
        if tk not in (e.get('a'), e.get('b')):
            continue
        other = e['b'] if e['a'] == tk else e['a']
        conf, parts = 'guess', []
        for ev in e.get('evidence', []):
            by = ev.get('by')
            byk, otk = ko.get(by, by), ko.get(other if by == tk else tk, other if by == tk else tk)
            rel = REL_KO.get(ev.get('relation'), ev.get('relation') or '관계')
            if ev.get('kind') == '10-K':
                conf = 'confirmed'
                parts.append(f"{byk} 10-K가 {josa(otk, '을', '를')} {josa(rel, '으로', '로')} 적음")
            elif ev.get('kind') in ('카드 언급', 'card', '콜'):
                conf = conf if conf == 'confirmed' else 'said'
                parts.append(f"{byk} 콜에서 {josa(otk, '을', '를')} {josa(rel, '으로', '로')} 언급")
            elif ev.get('kind', '').startswith('8-K'):
                conf = conf if conf == 'confirmed' else 'said'
                parts.append(f'{byk} 보도자료에 {otk} 언급')
        if not parts:
            continue
        rel = e.get('type')
        if rel == 'supply':
            rel = 'supplier' if e['a'] == other else 'customer'
        out.append({'ticker': other, 'rel': rel, 'conf': conf, 'line': ' · '.join(dict.fromkeys(parts))[:120]})
    # 같은 상대는 하나로(확인 > 말 > 추정)
    rank = {'confirmed': 0, 'said': 1, 'guess': 2}
    best = {}
    for x in out:
        if x['ticker'] not in best or rank[x['conf']] < rank[best[x['ticker']]['conf']]:
            best[x['ticker']] = x
    return sorted(best.values(), key=lambda x: rank[x['conf']])


def api_cards(L):
    """API 카드기(core/radar/api_card.py) 카드 — 빌드 검사 통과(check.ok)한 것만, 티커마다 가장 최근 콜."""
    out = {}
    for p in glob.glob(os.path.join(L, 'radar', 'cards_api', '????-??-??-*.json')):
        c = jl(p)
        if not c or not (c.get('check') or {}).get('ok') or not c.get('call_date'):
            continue
        tk = c.get('ticker') or os.path.basename(p)[11:-5]
        if tk not in out or c['call_date'] > out[tk]['call_date']:
            out[tk] = c
    return out


def api_view(card):
    """카드 → 화면 칸. 인용·위치는 사실 id로 붙인다(사실마다 주인 한 칸 — bneck은 인용 없이 값만)."""
    fs = {f.get('id'): f for f in card.get('facts') or []}

    def q(x):
        f = fs.get(x.get('fact')) or {}
        return {'quote': f.get('quote') or None, 'loc': f.get('loc'), 'fact': x.get('fact')}
    kd = {'dn': 'down'}  # 화면(app.html)은 changed.kind down·gone을 '약해짐'으로 읽음
    return {
        'left': [dict({'q': x.get('q'), 'eff': x.get('eff'), 'text': x.get('text')}, **q(x)) for x in card.get('left') or []][:3],
        'changed': [dict({'kind': kd.get(x.get('kind'), x.get('kind')), 'text': x.get('text')}, **q(x)) for x in card.get('changed') or []][:3],
        'guide': [dict({'item': x.get('item'), 'value': x.get('value'), 'vs_prev': x.get('vs_prev')}, **q(x)) for x in card.get('guide') or []][:6],
        # kind: 'num' = 코드가 숫자로 맞댄 줄, 'said' = 경영진 말뿐(숫자 대조 없음) — 판정(api_verdict)·넘김 묶음(events.handoff)은 num만 쓴다(rules.svd_kind)
        'said_vs_done': [dict({k: x.get(k) for k in ('item', 'guided', 'actual', 'unit', 'diff', 'diff_unit', 'verdict', 'src')}, kind=svd_kind(x), **q(x)) for x in card.get('said_vs_done') or []],
        'bneck': {k: ({kk: v.get(kk) for kk in ('value', 'unit', 'vs_prev', 'ko', 'fact')} if v else None) for k, v in (card.get('bneck') or {}).items()},
    }


def fresh_quarters(nums, hub):
    """작업 폴더 numbers.json보다 새 분기가 공개 code_cards.json(서버 radar-code-cards, 매일 SEC)에 있으면 그 분기 목록으로 바꾼다
    (12/11 석스님 "어닝콜 들어오면 뒤의 내용들 자연스럽게 다 업데이트" — 어닝콜 카드가 붙은 회사도 숫자 칸이 최신 분기를 보게)."""
    by = (jl(os.path.join(hub or '.', 'core', 'radar', 'code_cards.json'), {}) or {}).get('by') or {}
    n = 0
    for tk, x in by.items():
        qs = (x or {}).get('quarters') or []
        if not qs:
            continue
        old = (nums.get(tk) or {}).get('quarters') or []
        if not old or qs[-1].get('end', '') > old[-1].get('end', ''):
            nums[tk] = dict(nums.get(tk) or {}, quarters=qs)
            n += 1
    return n


def facts_numbers(ac):
    """어닝콜 카드 facts(회사가 콜·보도자료에서 밝힌 이번 분기 숫자, 인용 검사 통과분)로 숫자 칸 — SEC 10-Q가 나오기 전 몫."""
    fq = ac.get('fiscal_q')
    F = [f for f in ac.get('facts') or [] if f.get('kind') == 'num' and (f.get('period') in (fq, None)) and f.get('metric')]
    def get(*ms, unit=None):
        for f in F:
            if f['metric'] in ms and (unit is None or f.get('unit') in unit) and isinstance(f.get('value'), (int, float)):
                return f
        return None
    n = {}
    r = get('revenue', unit=('USD_B', 'USD_M'))
    if r:
        n['revenue'] = round(r['value'] * (1000 if r['unit'] == 'USD_B' else 1), 1)
        m = re.search(r'(?:전년[^.]{0,20}?|전년 동기 대비\s*)(\d+(?:\.\d+)?)\s*%\s*(증가|늘|성장|감소|줄)', r.get('ko') or '')
        if m:
            n['rev_yoy'] = float(m.group(1)) * (-1 if m.group(2) in ('감소', '줄') else 1)
    g = get('revenue_growth', 'revenue_growth_yoy', 'revenue_yoy', unit=('%',))
    if g and 'rev_yoy' not in n:
        n['rev_yoy'] = g['value']
    # 이익률은 넣지 않는다 — 회사 발표 이익률은 조정·상품 마진 등 정의가 달라 SEC 역사 막대와 맞대면 가짜 급변(12/12 B 감사 '뿌리 2')
    e = get('eps', unit=('USD',))
    if e:
        n['eps'] = e['value']
    if not n.get('revenue') and not n.get('rev_yoy'):
        return None
    n.update(src='회사 발표 숫자(어닝콜·보도자료, 10-Q 전)', period_end=None)
    return n


def api_verdict(v, co):
    """어닝콜 카드(API)가 붙은 회사의 판정에 카드의 '전망 올림·내림'과 '말한 것 vs 한 것'(코드 대조)을 더한다.
    숫자 칸이 아직 없는 분기(10-Q 전)라도 '뚜렷하게 달라진 신호 없음'으로 남지 않게(12/11 AVGO 예)."""
    good, bad = [], []
    up = sum(1 for g in co.get('guide') or [] if g.get('vs_prev') == '올림')
    dn = sum(1 for g in co.get('guide') or [] if g.get('vs_prev') == '내림')
    # 12/20 P0 근거 없는 '넘김': 약속·실제 숫자를 코드가 맞댄 줄(kind num)만 센다 — 경영진이 "넘겼다"고 말한 것뿐인 줄은 판정 근거가 아니다
    svd = [x for x in co.get('said_vs_done') or [] if svd_kind(x) == 'num']
    beat = sum(1 for x in svd if x.get('verdict') == 'beat')
    miss = sum(1 for x in svd if x.get('verdict') == 'miss')
    why = list(v.get('why') or [])
    # 12/12 B 감사 '개수 세기' — 무엇을 얼마로 올렸고 무엇을 넘겼는지 이름과 값으로
    def gname(want):
        g = next((g for g in co.get('guide') or [] if g.get('vs_prev') == want), None)
        # 절대 기간 꼬리표(advanced.abs_item)가 이미 연도가 적힌 항목에 덧붙은 것은 문장에서 뺀다('2026년 FY2026 연간 …' → '2026년 연간 …')
        return re.sub(r'(20\d\d년) FY\d{4} (연간|통년)', r'\1 \2', f"{g.get('item')} {g.get('value')}".strip()) if g else ''
    def sname(want):
        x = next((x for x in svd if x.get('verdict') == want and x.get('item')), None)
        return x.get('item') if x else ''
    if up and not any(w.startswith('전망 올림') for w in why):
        good.append((f'전망 올림 {up}', f"전망 상향({gname('올림')}{f' 외 {up - 1}개' if up > 1 else ''})"))
    if dn and not any(w.startswith('전망 내림') for w in why):
        bad.append((f'전망 내림 {dn}', f"전망 하향({gname('내림')}{f' 외 {dn - 1}개' if dn > 1 else ''})"))
    if beat > miss:
        good.append((f'약속보다 잘함 {beat}', f"지난 전망을 넘김({sname('beat')}{f' 외 {beat - 1}개' if beat > 1 else ''})"))
    elif miss > beat:
        bad.append((f'약속 못 미침 {miss}', f"지난 전망에 못 미침({sname('miss')}{f' 외 {miss - 1}개' if miss > 1 else ''})"))
    if not good and not bad:
        if not v.get('why'):  # 숫자 판정도 비면 '신호 없음' 대신 이 회사 콜에서 달라진 말 하나(12/12 B 감사 '빈말' 6곳)
            ch = next((x for x in co.get('changed') or [] if x.get('kind') in ('up', 'new') and x.get('text')), None) or next((x for x in co.get('changed') or [] if x.get('text')), None)
            if ch:
                return dict(v, line=re.sub(r'뚜렷하게 달라진 신호 없음', '', v.get('line') or '').strip(' ,·') + (' · ' if re.search(r'\d', v.get('line') or '') else '') + ch['text'])
        return v
    gw = [w for w in why if w.startswith(('전망 올림', '성장 빨라짐', '이익률 오름'))] + [x[0] for x in good]
    bw = [w for w in why if w not in gw] + [x[0] for x in bad]
    tag = 'good' if gw and not bw else ('bad' if bw and not gw else 'mixed')
    if v.get('why'):
        line = v['line']
        extra = [x[1] for x in good + bad]
        line = line + ' · ' + ', '.join(extra[:2]) if extra else line
    else:
        g, b_ = [x[1] for x in good], [x[1] for x in bad]
        line = f"{', '.join(g[:2])}. 그러나 {', '.join(b_[:2])}" if g and b_ else ', '.join((g or b_)[:3])
    return dict(v, tag=tag, label={'good': '좋아짐', 'bad': '나빠짐', 'mixed': '섞임'}[tag], line=line, why=gw + bw)


W3 = re.compile(r'가이던스|전망|수요|공급|수급|가격|마진|이익률|경쟁|규제|수출|관세|자본|배당|자사주|매입|투자 배분|재고')


def questions_of(L, key, ci, made):
    """공개 화면 질문 목록 — calls_ko/items/<키>.json(qa_check --items 통과본, 덩어리마다 질문 여러 줄)이 먼저,
    없으면 덩어리마다 한 줄(미리 만든 q_ko). 줄마다 n(덩어리 = 잠금 풀이 단위)·k·topic·weight·q_ko·asker·firm·a_by."""
    blocks = {b['n']: b for b in ci.get('qa', [])}
    by = {n: '·'.join(dict.fromkeys(t['speaker'] for t in b['turns'] if t['kind'] == 'a')) for n, b in blocks.items()}
    it = jl(os.path.join(L, 'radar', 'calls_ko', 'items', key + '.json'), {}) or {}
    rows = []
    if it.get('items') and it.get('n_blocks') == len(blocks):
        for x in it['items']:
            b = blocks.get(x['n'])
            if not b:
                continue
            m = made.get(x['n']) or {}
            rows.append({'n': x['n'], 'k': x.get('k') or 1, 'topic': x.get('topic'), 'weight': x.get('weight') or 2, 'q_ko': x.get('q_ko'),
                         'asker': b['asker'], 'firm': m.get('firm_ko') or b['firm'], 'a_by': m.get('a_by') or by.get(x['n'])})
        have = {r['n'] for r in rows}
    else:
        have = set()
    for n, b in blocks.items():  # 목록에 빠진 덩어리는 미리 만든 한 줄(없으면 질문자만)
        if n in have:
            continue
        m = made.get(n) or {}
        tp = m.get('topic')
        rows.append({'n': n, 'k': 1, 'topic': tp, 'weight': 3 if tp and W3.search(tp) else 2, 'q_ko': m.get('q_ko'),
                     'asker': b['asker'], 'firm': m.get('firm_ko') or b['firm'], 'a_by': m.get('a_by') or by.get(n)})
    rows.sort(key=lambda r: (r['n'], r['k']))
    return rows, ('items' if have else 'blocks')


def apply_links(out, L):
    """회사끼리 연결 — 콜에서 나온 것(links_auto.py, 장부 radar/links/calls.json) + 사업보고서(10-K)에 적힌 것. 2026-12-23.
    전에는 12/8 카드 8장의 52개를 계속 다시 썼다. 이제 새 콜이 들어오면 그 회사 연결이 그 콜 것으로 바뀐다.
    conf: confirmed = 양쪽 회사가 각자 콜에서 말했거나 10-K에 적힘, said = 한쪽만 말함. at = 근거가 된 콜 날짜, src = 말한 회사."""
    try:
        import links_auto
        db = links_auto.load(L)
        said = links_auto.pairs(db)
    except Exception as e:  # noqa: BLE001
        print('콜 연결 건너뜀 — 앞 연결 그대로:', e)
        return
    if not isinstance(db.get('by'), dict):
        print('콜 연결 파일이 없음 — 앞 연결 그대로')
        return
    cos = out['companies']
    ko = {t: c.get('ko') or t for t, c in cos.items()}
    book = [dict(e, evidence=[v for v in e.get('evidence', []) if v.get('kind') == '10-K'])
            for e in (jl(os.path.join(L, 'radar', 'data', 'data.json'), {}) or {}).get('edges') or []]
    book = [e for e in book if e['evidence']]
    n = 0
    for tk, co in cos.items():
        ten = {x['ticker']: x for x in links_for(tk, book, ko)}
        rows = []
        for o, p in (said.get(tk) or {}).items():
            line = ' · '.join(f"{ko.get(x['src'], x['src'])} 콜({int(x['at'][5:7])}/{int(x['at'][8:10])}): {x['ko'] or REL_KO.get(x['rel'], '관계')}" for x in p['said'][:2])
            top, x10 = p['said'][0], ten.pop(o, None)
            x10 = x10 if x10 and (x10['rel'] == p['rel'] or 'partner' in (x10['rel'], p['rel'])) else None    # 관계가 다르면 확인으로 치지 않는다
            rows.append({'ticker': o, 'rel': p['rel'], 'conf': 'confirmed' if p['conf'] == 'both' or x10 else 'said', 'line': line + (' · 10-K에도 적힘' if x10 else ''),
                         'ko': top['ko'], 'at': top['at'], 'src': top['src'], 'quote': top['quote'], 'by': top['by'], 'loc': top['loc'], 'both': p['conf'] == 'both'})
        rows += [dict(x, src='10-K') for x in ten.values()]
        rows.sort(key=lambda x: (x['conf'] != 'confirmed', x.get('src') != tk, (cos.get(x['ticker']) or {}).get('mcap_rank') or 999))
        co['links'] = rows
        n += len(rows)
    out['links_at'] = db.get('updated')
    print(f"회사끼리 연결: {sum(1 for c in cos.values() if c.get('links'))}곳 {n}줄(양쪽에서 셈) · 콜 {len(db.get('by') or {})}개 · {db.get('updated')}")


def make_public(out):
    """공개판(석스님 12/8 08:49·15:19·21:35): 문답 답 풀이만 잠금. 질문 요지(qs)·준비 발언 요지(인용 뺌)·콜 한 줄은 누구나."""
    pub = json.loads(json.dumps(out))
    for co in pub['companies'].values():
        for k in [k for k in co if k.startswith('_')]:   # 빌드 안에서만 쓰는 칸(_tone 등)
            co.pop(k)
        if co.get('prepared') is not None:
            co['prepared_n'] = len(co['prepared'])
            co['prepared'] = [{k: x.get(k) for k in ('topic', 'by', 'ko') if x.get(k)} for x in co['prepared'] if x.get('ko')]
        co['qa'] = [{k: x.get(k) for k in ('n', 'topic', 'asker', 'firm', 'a_by') if x.get(k) is not None} for x in co.get('qa') or []]
        co['qs'] = [{k: x.get(k) for k in ('n', 'k', 'topic', 'weight', 'q_ko', 'asker', 'firm', 'a_by') if x.get(k) is not None} for x in co.get('qs') or []]
        co.pop('qa_pre', None)
        co['links'] = [{k: v for k, v in x.items() if k not in ('quote', 'by', 'loc')} for x in co.get('links') or []]
        if co.get('api_card'):  # 공개 화면 인용은 카드당 6개까지(최종안 3절 확인 2)
            n = 0
            for col in ('left', 'changed', 'guide', 'said_vs_done'):
                for x in co.get(col) or []:
                    if x.get('quote'):
                        n += 1
                        if n > 6:
                            x['quote'] = None
    return pub


def add_notable(out, hub):
    """'이번 공시에서 눈에 띈 것'(core/radar/watch_numbers.py → 공개 허브 core/radar/watch/notable.json, 공시 숫자만) — 회사 한 장 숫자 칸 위.
    같은 회사 최근 발표(call_date)보다 60일 넘게 오래된 공시면 붙이지 않는다."""
    nb = (jl(os.path.join(hub or '.', 'core', 'radar', 'watch', 'notable.json'), {}) or {}).get('by') or {}
    for tk, co in out.get('companies', {}).items():
        x = nb.get(tk)
        co.pop('notable', None)
        if not x or not x.get('lines'):
            continue
        cd = co.get('call_date')
        if cd and x.get('filed') and abs((D.date.fromisoformat(cd[:10]) - D.date.fromisoformat(x['filed'][:10])).days) > 60:
            continue
        co['notable'] = {'lines': x['lines'][:3], 'form': x.get('form'), 'filed': x.get('filed')}


def check_amounts(out, L):
    """한국어 글의 억·조 금액을 그 콜의 영어 원문과 맞대 10배 틀린 곳만 고친다(amounts.py, 2026-12-23). 여기서 고치면 화면·넘김 묶음·브리프 요지가 같은 글을 쓴다."""
    try:
        import amounts
        rep = amounts.apply(out, L)
    except Exception as e:  # noqa: BLE001
        print('금액 원문 대조 건너뜀:', e)
        return
    fx = {t: [f'{a}→{b}' for _, a, b in x['fix']] for t, x in rep.items() if x['fix']}
    out['amounts'] = {'companies': len(rep), 'n': sum(x['n'] for x in rep.values()), 'fixed': fx,
                      'not_found': {t: sorted({a for _, a in x['lost']}) for t, x in rep.items() if x['lost']}}
    print(f"금액 원문 대조: {len(rep)}곳 {out['amounts']['n']}개 · 고침 {sum(map(len, fx.values()))}개 {list(fx)[:8]} · 원문에서 못 찾음 {sum(len(x['lost']) for x in rep.values())}개")


def close_out(out, hub, chains):
    """숫자 단계가 다 끝난 뒤: 시장 예상 대비(beat)를 최종 숫자로 다시 → 판정 마무리(finalize) → 일치 점검. signals를 돌려준다."""
    try:
        import advanced
        advanced.beats(out, hub)
    except Exception as e:  # noqa: BLE001
        print('시장 예상 대비 다시 계산 건너뜀:', e)
    signals = finalize(out, hub, chains)
    bad = consistency(out)
    out['consistency'] = {'ok': not bad, 'bad': bad[:40]}
    print('일치 점검:', '모두 맞음' if not bad else f'{len(bad)}건 어긋남 — ' + ' / '.join(bad[:8]))
    return signals


def refresh(path, L, outd, hub=None, cov_out=None):
    """radar.json(비공개판)의 보고된 회사마다 calls_ko·calls_in·items로 qs·call_line을 다시 붙이고 radar.json·radar.public.json을 쓴다."""
    out = jl(path)
    for tk, co in out['companies'].items():
        if co.get('status') != 'reported' or not co.get('fq'):
            continue
        key = f"{tk}-{co['fq']}"
        c = jl(os.path.join(L, 'radar', 'calls_ko', key + '.json'), {}) or {}
        ci = jl(os.path.join(L, 'radar', 'calls_in', key + '.json'), {}) or {}
        co['qs'], co['qs_src'] = questions_of(L, key, ci, {it.get('n'): it for it in (c.get('qa') or [])})
        tone = c.get('tone') or {}
        co['call_line'] = tone.get('say') or tone.get('note')
        if not co.get('prepared') and c.get('prepared'):
            co['prepared'] = [{'topic': x.get('topic'), 'by': x.get('by'), 'ko': x.get('ko'), 'quote': x.get('quote'), 'loc': x.get('loc')} for x in c['prepared']]
    add_notable(out, hub or os.path.normpath(os.path.join(HERE, '..', '..')))
    try:  # 코드 카드(code_cards.py)
        import code_cards
        code_cards.apply(out, hub or os.path.normpath(os.path.join(HERE, '..', '..')), ledger=L)
    except Exception as e:
        print('코드 카드 건너뜀:', e)
    try:  # 10-Q 정독 칸(tenq_cards.py, 12/10)
        import tenq_cards
        tenq_cards.apply(out, hub)
    except (Exception, SystemExit) as e:
        print('10-Q 정독 칸 건너뜀:', e)
    try:  # 고급 분석 칸(advanced.py, 12/12)
        import advanced
        advanced.apply(out, hub or os.path.normpath(os.path.join(HERE, '..', '..')), L, reaction_read)
    except Exception as e:
        print('고급 칸 건너뜀:', e)
    hub0 = hub or os.path.normpath(os.path.join(HERE, '..', '..'))
    try:  # 기본 지표 빈칸 메우기·두 출처 맞대기·상식 검사(coverage.py, 12/12 16:01 석스님 '오라클 매출총이익률 … 누락이 생기지 않도록')
        import coverage
        coverage.apply(out, hub0, cov_out)
    except Exception as e:
        print('기본 지표 점검 건너뜀:', e)
    check_amounts(out, L)
    apply_links(out, L)
    signals = close_out(out, hub0, jl(os.path.join(hub0, 'core', 'radar', 'chains.json'), {}) or {})
    os.makedirs(outd, exist_ok=True)
    json.dump(out, open(os.path.join(outd, 'radar.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(make_public(out), open(os.path.join(outd, 'radar.public.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'asof': out.get('asof'), 'by': signals}, open(os.path.join(outd, 'signals.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    rep = [c for c in out['companies'].values() if c.get('status') == 'reported']
    print(f"보고 {len(rep)}곳 · 질문 {sum(len(c.get('qs') or []) for c in rep)}줄 · 목록(items) {sum(1 for c in rep if c.get('qs_src') == 'items')}곳")


def node_names(chains):
    names = {}
    for ch in (chains or {}).get('chains', []):
        for st in ch.get('steps', []):
            for nd in st.get('nodes', []):
                names[f"{ch['id']}/{nd['id']}"] = nd.get('short') or nd.get('name')
    return names


def _mods():
    try:
        import advanced
    except Exception:  # noqa: BLE001
        advanced = None
    try:
        import tenq_cards
    except (Exception, SystemExit):  # noqa: BLE001
        tenq_cards = None
    return advanced, tenq_cards


def judge_one(tk, co, advanced=None, tenq_cards=None):
    """회사 하나의 (판정, 경고, 신호)를 지금 숫자로 — finalize와 일치 점검(consistency)이 같은 함수를 쓴다. 경영진 말투를 모르면(_tone 없음) None."""
    n = co.get('numbers') or {}
    code = co.get('card') == 'code'
    tone = {} if code else co.get('_tone')
    if tone is None:
        return None
    warns = warnings_from(n)
    v = verdict_of(n, tone, warns, co.get('changed'), co.get('guide'))
    if code:
        v['note'] = (co.get('verdict') or {}).get('note')
    if co.get('api_card'):
        v = api_verdict(v, co)
    tv = None
    if tenq_cards and co.get('tenq'):
        try:
            tv = tenq_cards.verdict_patch(tk, co)
        except (Exception, SystemExit):  # noqa: BLE001
            tv = None
    if tv:   # 10-Q 정독 카드가 판정 문장·근거를 갈아 끼움(태그는 그대로) — tenq_cards.apply와 같은 내용
        v = dict(v, **tv)
    b = co.get('beat')
    if advanced and b:   # 시장 예상 대비 — 늘 새 판정에서 시작(line_base가 묵지 않게). 발표 뒤에 받은 예상치는 쓰지 않는다(12/15 0단계 5번 — 공개판에서 beat는 지워지는데 문장에는 남았음, SNOW)
        import stage0
        if not stage0._late(b, co.get('call_date')):
            v = advanced.beat_verdict(v, b)
    return v, warns, signal_of(n, tone, co.get('node'))


def finalize(out, hub, chains=None):
    """판정 마무리 — 숫자가 다 확정된 뒤 한 번(2026-12-20 P0 '숫자 확정 뒤 판정 계산').

    전에는 판정·신호·경고·마디 온도·시즌 문장을 먼저 계산하고, 그 뒤에 어닝콜 카드 숫자(facts_numbers)·코드 카드·보도자료(advanced.press_numbers)·
    Yahoo 메움과 원문 대조(coverage)가 숫자를 바꿨다 → 판정 문장의 '매출 +N%'가 최종 숫자와 다르고(TSM +41%/+51%), 지워진 이익률이 근거에 남고(COP·CVX),
    신호가 비어 마디 온도에서 빠졌다(ADBE·NBIS). 여기서 최종 숫자로 경고 → 판정 → (어닝콜 카드) 전망·약속 → (10-Q 정독) 문장 → (시장 예상 대비) → 신호 →
    주가 반응 해석 → 마디 온도·개수·시즌 문장을 다시 계산한다. 무게·문턱은 그대로(verdict_of·signal_of·warnings_from 함수 그대로) — 순서만 바로잡음.
    회사마다 경영진 말투(tone)는 main이 고른 것을 co['_tone']에 남겨 둔 것을 쓴다(코드 카드는 빈 tone). _tone이 없는 옛 radar.json 회사는 판정을 건드리지 않는다.
    돌려주는 값: signals.json에 쓸 {티커: 신호}. 몇 번을 다시 불러도 같은 결과(시험 core/radar/flow_test.py)."""
    advanced, tenq_cards = _mods()
    comp = out.get('companies') or {}
    signals = {}
    for tk, co in comp.items():
        if co.get('status') != 'reported':
            signals[tk] = {'signal': None, 'name': co.get('ko')}
            continue
        j = judge_one(tk, co, advanced, tenq_cards)
        if j:
            co['verdict'], co['warnings'], co['signal'] = j
        rx = co.get('reaction')
        if isinstance(rx, dict):
            rx['read'] = reaction_read((co.get('verdict') or {}).get('tag'), rx.get('d1')) if rx.get('d1') is not None else None
        sg = dict(co.get('signal') or {'signal': None})
        sg.update(q=co.get('fq'), date=co.get('call_date'), name=co.get('ko'))
        signals[tk] = sg
    # 마디 온도(코드 카드 포함) — 식·문턱은 전과 같음
    node_temp = {}
    for co in comp.values():
        if co.get('status') == 'reported' and co.get('chain') and co.get('signal') and not co.get('scout'):
            node_temp.setdefault(f"{co['chain']}/{co['node']}", []).append(co['signal']['score'])
    nt = {}
    for k, ss in node_temp.items():
        mean = sum(ss) / len(ss)
        ph = '가속' if mean > 0.33 else ('둔화' if mean < -0.33 else '유지')
        acc, hold, slow = sum(1 for x in ss if x > 0), sum(1 for x in ss if x == 0), sum(1 for x in ss if x < 0)
        nt[k] = {'score': round(50 + 25 * mean), 'phase': ph, 'n': len(ss), 'line': f'{len(ss)}곳 중 가속 {acc}·유지 {hold}·둔화 {slow}'}
    out['node_temp'] = nt
    rep = [c for c in comp.values() if c.get('status') == 'reported']
    tag = lambda c: (c.get('verdict') or {}).get('tag')
    out['counts'] = {'companies': len(comp), 'reported': len(rep), 'code': sum(1 for c in rep if c.get('card') == 'code'),
                     'good': sum(1 for c in rep if tag(c) == 'good'), 'bad': sum(1 for c in rep if tag(c) == 'bad'),
                     'pending': sum(1 for c in comp.values() if c.get('status') == 'pending'),
                     'upcoming': sum(1 for c in comp.values() if c.get('status') == 'upcoming'),
                     'none': sum(1 for c in comp.values() if c.get('status') == 'none')}
    rep = [c for c in rep if not c.get('scout')]   # 시즌 문장은 변화 관찰 기업을 빼고 센다
    raise_n = sum(1 for c in rep if '전망 올림' in ((c.get('verdict') or {}).get('why') or []))   # 세는 법은 전과 같음
    down_after = sum(1 for c in rep if (c.get('reaction') or {}).get('d1') is not None and c['reaction']['d1'] < 0)
    hot = sorted(((v['score'], k) for k, v in nt.items() if v['n'] >= 2), reverse=True)
    names = node_names(chains)
    hot_line = (f" — {josa(names.get(hot[0][1], hot[0][1]), '이', '가')} 가장 뜨겁고 {josa(names.get(hot[-1][1], hot[-1][1]), '이', '가')} 가장 식었다"
                if len(hot) > 1 else '')
    out['season_line'] = '' if not rep else f'{len(rep)}곳 중 {raise_n}곳이 전망을 올렸지만 {down_after}곳은 발표 뒤 첫 거래일 주가가 내렸다{hot_line}'
    return signals


def consistency(out):
    """판정·신호가 최종 숫자와 맞는지(재발 점검). 어긋난 곳 목록 — 비어야 정상. finalize 뒤에는 늘 비어야 한다.
    회사마다 판정을 지금 숫자로 다시 내(judge_one) 태그·문장·근거·경고·신호를 통째로 맞대고, 문장 속 '매출 ±N%'도 최종 성장률과 따로 맞댄다."""
    advanced, tenq_cards = _mods()
    bad = []
    comp = out.get('companies') or {}
    for tk, co in comp.items():
        if co.get('status') != 'reported':
            continue
        n = co.get('numbers') or {}
        v = co.get('verdict') or {}
        j = judge_one(tk, co, advanced, tenq_cards)
        if j:
            v2, w2, s2 = j
            for name, a, b in (('판정 태그', v.get('tag'), v2.get('tag')), ('판정 문장', v.get('line'), v2.get('line')), ('판정 근거', v.get('why'), v2.get('why')),
                               ('경고', co.get('warnings') or [], w2), ('신호', co.get('signal'), s2)):
                if a != b:
                    bad.append(f'{tk}: {name}이(가) 최종 숫자로 다시 낸 값과 다름')
        m = re.match(r'매출 ([+−][\d.]+%)', v.get('line') or '')
        if m and not co.get('tenq') and n.get('rev_yoy') is not None and m.group(1) != fmt_pct(n['rev_yoy']):
            bad.append(f"{tk}: 문장의 매출 {m.group(1)} ≠ 숫자 칸 {fmt_pct(n['rev_yoy'])}")
        if any(str(w).startswith(('약속보다 잘함', '약속 못 미침')) for w in v.get('why') or []) and not any(svd_kind(x) == 'num' for x in co.get('said_vs_done') or []):
            bad.append(f'{tk}: 숫자 대조 없는 약속 근거가 판정에 남음')
        rx = co.get('reaction') or {}
        if rx.get('d1') is not None and rx.get('read') not in (None, reaction_read(v.get('tag'), rx['d1'])):
            bad.append(f'{tk}: 주가 반응 해석이 판정과 다름')
    rep = [c for c in comp.values() if c.get('status') == 'reported']
    c = out.get('counts') or {}
    if c.get('reported') is not None and c.get('reported') != len(rep):
        bad.append(f"개수: counts.reported {c.get('reported')} ≠ 실제 {len(rep)}")
    for k in ('good', 'bad'):
        if k in c and c[k] != sum(1 for x in rep if (x.get('verdict') or {}).get('tag') == k):
            bad.append(f'개수: counts.{k}이(가) 실제 태그 수와 다름')
    return bad


def near(d1, d2, days=3):
    try:
        return abs((D.date.fromisoformat(d1) - D.date.fromisoformat(d2)).days) <= days
    except (TypeError, ValueError):
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', required=True)
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--work', help='작업 폴더(top100.json·numbers.json) — --from-radar면 없어도 됨')
    ap.add_argument('--out', required=True)
    ap.add_argument('--asof', default=D.date.today().isoformat())
    ap.add_argument('--cov-out', help='기본 지표 점검 결과(coverage.json)를 쓸 자리 — 안 주면 <hub>/radar/coverage.json. 시험(--dry)은 임시 자리를 준다')
    ap.add_argument('--from-radar', help='이미 만든 radar.json에 질문 목록(qs)만 다시 붙이고 공개판을 새로(작업 폴더 없이)')
    a = ap.parse_args()
    W, L, H = a.work, a.ledger, a.hub
    if a.from_radar:
        return refresh(a.from_radar, L, a.out, H, a.cov_out)
    t100 = jl(os.path.join(W, 'top100.json'), {}).get('rows', [])
    nums = jl(os.path.join(W, 'numbers.json'), {})
    fresh_quarters(nums, H)
    chains = jl(os.path.join(H, 'core', 'radar', 'chains.json')) or jl(os.path.join(W, 'chains.json')) or jl('/home/claude/radar-v2/chains.json', {})
    uni = jl(os.path.join(H, 'core', 'radar', 'universe.json'), {}) or {}
    old = jl(os.path.join(L, 'radar', 'data', 'data.json'), {})
    old8 = {c['ticker']: c for c in old.get('cards', [])}
    cal = jl(os.path.join(H, 'core', 'data', 'earnings_cal.json'), {})
    calrows = {}
    for r in cal.get('rows', []):
        d = dict(zip(cal['cols'], r))
        calrows.setdefault(d['symbol'], d['date'])
    home = chains.get('home', {})
    ko = dict(KO)
    ko.update({k: v for k, v in (chains.get('names') or {}).items()})
    spy, _ = load_px(H, 'SPY')
    calls = {}
    for p in glob.glob(os.path.join(L, 'radar', 'calls_ko', '*-FY*.json')):
        c = jl(p)
        if c and c.get('qa') is not None:
            tk = os.path.basename(p).split('-FY')[0]
            if tk not in calls or (c.get('call_date') or '') > (calls[tk].get('call_date') or ''):
                calls[tk] = c
    apis = api_cards(L)  # API 카드가 더 새 콜이거나 요지 초안이 없으면 그 콜을 카드로
    for tk, ac in apis.items():
        c0 = calls.get(tk)
        if not c0 or ((c0.get('call_date') or '') < ac['call_date'] and not near(c0.get('call_date'), ac['call_date'])):
            calls[tk] = {'call_date': ac['call_date'], 'fq': ac.get('fiscal_q') or '', 'qa': [], 'tone': {}, 'src': 'api-card'}
    have_digest = {os.path.basename(p)[11:-5] for p in glob.glob(os.path.join(L, 'digest', 'calls', '????-??-??-*.json'))}
    have_in = {os.path.basename(p).split('-FY')[0] for p in glob.glob(os.path.join(L, 'radar', 'calls_in', '*.json'))}

    rows = sorted(t100, key=lambda r: r['rank'])
    ents = {e['ticker']: e for e in uni.get('entries', []) if not e.get('private') or e.get('group') != 'core'}
    if ents:  # 명부(universe.json): 시총 100위(top100·outside) 순위대로 → 실 핵심(core, 비상장 뺌)
        byt = {r['t']: r for r in rows}
        t1 = sorted((e for e in ents.values() if e['group'] in ('top100', 'outside')), key=lambda e: (e.get('rank') or 999, e['ticker']))
        universe = [(e['ticker'], byt.get(e['ticker']) or {'t': e['ticker'], 'n': e.get('en'), 'rank': e.get('rank')}) for e in t1]
        universe += [(e['ticker'], None) for e in ents.values() if e['group'] == 'core']
    else:
        universe = [(r['t'], r) for r in rows] + [(t, None) for t in EXTRA8 if t not in {r['t'] for r in rows}]
    companies, signals = {}, {}
    for tk, r in universe:
        ue = ents.get(tk) or {}
        en = (r or {}).get('n') or EXTRA8.get(tk, (None,))[0] or ue.get('en') or ko.get(tk) or tk
        sec = SECTOR_KO.get((r or {}).get('sec') or EXTRA8.get(tk, ('', None))[1], (r or {}).get('sec'))
        hn = home.get(tk)
        chain, node = (hn.split('/', 1) if hn else (None, None))
        name_ko = ko.get(tk, en)
        al = {tk.lower(), en.lower(), re.sub(r'\b(inc|corp|co|plc|ltd|holdings?|group|technologies|technology|platforms|adr|sa|ag|nv|se)\b\.?', '', en.lower()).strip(' .,&'),
              name_ko, name_ko.replace(' ', '')} | set(ALIAS_KO.get(tk, []))
        nd = calrows.get(tk) or ((r or {}).get('earn') or '').strip()
        if nd and '/' in nd:
            mm, dd, yy = nd.split('/')
            nd = f'{yy}-{int(mm):02d}-{int(dd):02d}'
        nd = nd if nd and nd > a.asof else None
        co = {'ticker': tk, 'ko': name_ko, 'en': en, 'alias': sorted(x for x in al if x), 'chain': chain, 'node': node,
              'mcap_rank': (r or {}).get('rank'), 'sector_ko': sec, 'next_date': nd}
        if ue:  # 명부 묶음·보조 자리·동종 묶음
            co['group'] = ue.get('group')
            if ue.get('also'):
                co['also'] = ue['also']
            if ue.get('peer'):
                co['peer'] = ue['peer']
            if ue.get('scout'):
                co['scout'] = ue['scout']   # 변화 관찰 기업(추천 아님)
        c = calls.get(tk)
        if not c:
            if tk in NONE_WHY:
                co.update(status='none', none_why=NONE_WHY[tk])
            elif nd and tk not in have_in:
                co.update(status='upcoming')
            else:
                co.update(status='pending')
            n = numbers_from(tk, None, nums, r, None) if r else {}
            if n.get('rev_yoy') is not None:
                co['numbers'] = n
            companies[tk] = co
            signals[tk] = {'signal': None, 'name': name_ko}
            continue
        tone = c.get('tone') or {}
        o8 = old8.get(tk)
        if o8 and o8.get('call_date') != c.get('call_date'):
            o8 = None
        n = numbers_from(tk, c.get('call_date'), nums, r, o8)
        warns = warnings_from(n)
        changed = [{'kind': x.get('kind'), 'text': x.get('text'), 'quote': x.get('quote'), 'prev_quote': x.get('prev_quote'), 'loc': x.get('loc')}
                   for x in (c.get('changed') or [])][:4]
        if not changed:
            changed = [{'kind': 'new', 'text': x.get('text'), 'quote': x.get('quote'), 'loc': x.get('loc')} for x in (c.get('claims') or [])[:3]]
        v = verdict_of(n, tone, warns, changed, c.get('guide'))
        ses, ses_src = session_of(H, L, tk, c['call_date']) if c.get('call_date') else (None, None)
        rx = reaction(H, tk, c['call_date'], spy, ses) if c.get('call_date') else None
        rr = reaction_view(rx, ses, ses_src, reaction_read(v['tag'], (rx or {}).get('d1')))
        sig = signal_of(n, tone, node)
        fq = c.get('fq') or ''
        m = re.match(r'FY(\d{4})Q(\d)', fq)
        # 문답 목록은 늘 코드로 나눈 덩어리 전부(calls_in) — 미리 만든 요지가 있으면 그 칸을 덧붙임(비공개판만, 공개판은 목록만)
        pre = tk in PRE_QA and bool(c.get('qa_style_ok'))
        made = {it.get('n'): it for it in (c.get('qa') or [])} if pre else {}
        ci = jl(os.path.join(L, 'radar', 'calls_in', f"{tk}-{c.get('fq')}.json"), {}) or {}
        qa = []
        for b in ci.get('qa', []):
            by = list(dict.fromkeys(t['speaker'] for t in b['turns'] if t['kind'] == 'a'))
            x = {'n': b['n'], 'asker': b['asker'], 'firm': b['firm'], 'a_by': '·'.join(by), 'loc': b['loc']}
            it = made.get(b['n'])
            if it:
                x.update({'topic': it.get('topic'), 'firm': it.get('firm_ko') or b['firm'], 'q_short': it.get('q_short'), 'q_ko': it.get('q_ko'),
                          'a_by': it.get('a_by') or x['a_by'], 'a_role': it.get('a_role'), 'a_ko': it.get('a_ko'), 'quote': it.get('quote')})
            else:
                x['api'] = True
            qa.append(x)
        qs, qs_src = questions_of(L, f"{tk}-{c.get('fq')}", ci, {it.get('n'): it for it in (c.get('qa') or [])})
        co.update({
            'status': 'reported', 'period': f'FY{m.group(1)} {m.group(2)}분기' if m else fq, 'fq': fq, 'period_end': n.get('period_end'),
            'call_date': c.get('call_date'), 'verdict': v, 'numbers': n, 'reaction': rr, 'changed': changed, 'warnings': warns,
            'claims': [{'topic': TOPIC_KO.get(x.get('topic'), x.get('topic')), 'dir': x.get('dir'), 'text': x.get('text'), 'quote': x.get('quote')}
                       for x in (c.get('claims') or [])][:8],
            'guide': [{'item': x.get('item'), 'value': x.get('value'), 'vs_prev': x.get('vs_prev'), 'quote': x.get('quote')} for x in (c.get('guide') or [])][:6],
            'watch': (c.get('watch') or [])[:3], 'risk_new': tone.get('risk_new') or [],
            'links': links_for(tk, old.get('edges'), ko), 'signal': sig, 'history': history_from(tk, nums),
            'prepared': [{'topic': x.get('topic'), 'by': x.get('by'), 'ko': x.get('ko'), 'quote': x.get('quote'), 'loc': x.get('loc')} for x in (c.get('prepared') or [])],
            '_tone': {k: tone.get(k) for k in ('guide_dir', 'supply', 'say', 'note')},   # finalize가 최종 숫자로 판정을 다시 낼 때 쓰는 경영진 말투(공개판에서는 뺌)
            'qa': qa, 'qs': qs, 'qs_src': qs_src, 'call_line': tone.get('say') or tone.get('note'), 'qa_call': f"{tk}-{fq}", 'qa_pre': pre, 'qa_note': ('발표 뒤 애널리스트 콜(준비 발언 없음)' if 'post' in (c.get('src') or '') or tk == 'MU' else None),
        })
        ac = apis.get(tk)
        if ac and near(ac['call_date'], c.get('call_date')):  # 같은 콜이면 API 카드 칸이 먼저(없는 칸은 지금처럼)
            co.update({k: v for k, v in api_view(ac).items() if v})
            co['api_card'] = {'made_at': ac.get('made_at'), 'models': ac.get('models'), 'quotes': (ac.get('check') or {}).get('quotes')}
            fn = facts_numbers(ac)
            if fn and (not co.get('numbers') or str((co.get('numbers') or {}).get('src', '')).startswith('TOP100') or not (co.get('numbers') or {}).get('revenue')):
                co['numbers'] = fn  # 12/12 석스님 "코스트코 너무 이상한데?? 다른것도 비슷한지 전체 확인" — 10-Q 전엔 TOP100 표(다른 분기·다른 기준) 대신 콜에서 회사가 밝힌 이번 분기 숫자
            co['verdict'] = api_verdict(co['verdict'], co)
            if co.get('reaction') and co['reaction'].get('d1') is not None:
                co['reaction']['read'] = reaction_read(co['verdict']['tag'], co['reaction']['d1'])
        companies[tk] = co
        sg = dict(sig or {'signal': None})
        sg.update(q=fq, date=c.get('call_date'), name=name_ko)
        signals[tk] = sg

    mk = old.get('market') or {}
    market = {'state': mk.get('state'), 'line': (f"나스닥 고점 대비 −{abs(mk['qqq_dd']):.1f}% · VIX {mk.get('vix')}" if mk.get('qqq_dd') is not None else None),
              'asof': mk.get('asof')}
    out = {'asof': a.asof, 'built_at': D.datetime.now(D.timezone(D.timedelta(hours=9))).isoformat(timespec='minutes'),
           'market': market, 'season_line': '', 'chains': 'chains.json', 'node_temp': {}, 'counts': {},   # 마디 온도·개수·시즌 문장은 숫자 확정 뒤 finalize가 채움
           'companies': companies}
    add_notable(out, H)
    try:  # 어닝콜 카드가 없는 회사는 SEC 숫자 코드 카드로(code_cards.py, 12/9 석스님 "실적 레이더부터 최신으로")
        import code_cards
        code_cards.apply(out, H, ledger=L)
    except Exception as e:
        print('코드 카드 건너뜀:', e)
    try:  # 10-Q 정독 칸(tenq_cards.py, 12/10)
        import tenq_cards
        tenq_cards.apply(out, H)
    except (Exception, SystemExit) as e:
        print('10-Q 정독 칸 건너뜀:', e)
    try:  # 고급 분석 칸(advanced.py, 12/12 B 일감 — 시장 예상 대비·전망 절대 기간·사다리·보도자료 조정 EPS)
        import advanced
        advanced.apply(out, H, L, reaction_read)
    except Exception as e:
        print('고급 칸 건너뜀:', e)
    try:  # 기본 지표 빈칸 메우기·두 출처 맞대기·상식 검사(coverage.py, 12/12)
        import coverage
        coverage.apply(out, H, a.cov_out)
    except Exception as e:
        print('기본 지표 점검 건너뜀:', e)
    check_amounts(out, L)
    apply_links(out, L)
    signals = close_out(out, H, chains)   # 숫자 확정 뒤 판정·신호·마디 온도·시즌 문장(12/20 P0)
    rep = [c for c in out['companies'].values() if c.get('status') == 'reported']
    season = out.get('season_line') or ''
    os.makedirs(a.out, exist_ok=True)
    json.dump(out, open(os.path.join(a.out, 'radar.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    pub = make_public(out)
    json.dump(pub, open(os.path.join(a.out, 'radar.public.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'asof': a.asof, 'by': signals}, open(os.path.join(a.out, 'signals.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"회사 {len(companies)} · 카드 {len(rep)} · {season}")
    for c in rep:
        print(f"  {c['ticker']:5s} {c['verdict']['label']} {c['verdict']['line'][:50]} | 신호 {(c.get('signal') or {}).get('state')} {(c.get('signal') or {}).get('value')} | 문답 {len(c['qa'])} | 반응 {(c.get('reaction') or {}).get('d1')}")


if __name__ == '__main__':
    main()
