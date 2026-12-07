#!/usr/bin/env python3
"""실적 레이더 v2 — 시험용 radar.json 만들기(1차 data.json → v2 약속 모양, 질의응답·달라진 말 번역 없음).
radar-data의 진짜 radar.json이 오기 전 화면 개발용. 결과는 비공개 자리에만 둔다.
  python3 core/radar/v2/stub.py --data <seoks-ledger>/radar/data/data.json --out <radar.json>
"""
import argparse, json
ap = argparse.ArgumentParser(); ap.add_argument('--data', required=True); ap.add_argument('--out', required=True)
a = ap.parse_args()
d = json.load(open(a.data))
NODE = {'compute': 'chip', 'network': 'network', 'memory': 'memory', 'software': 'software'}
NODE_T = {'MU': 'memory', 'NTAP': 'storage', 'SNOW': 'software', 'MDB': 'software', 'CRM': 'software'}
EN = {'NVDA': 'NVIDIA', 'MRVL': 'Marvell', 'CRDO': 'Credo', 'MU': 'Micron', 'NTAP': 'NetApp', 'CRM': 'Salesforce',
      'SNOW': 'Snowflake', 'MDB': 'MongoDB', 'AVGO': 'Broadcom', 'MSFT': 'Microsoft', 'ORCL': 'Oracle', 'GOOGL': 'Alphabet',
      'AMZN': 'Amazon', 'META': 'Meta', 'TSM': 'TSMC', 'AMD': 'AMD'}
TOPIC = {'demand': '수요', 'supply': '공급', 'guidance': '전망', 'margin': '이익률', 'pricing': '가격', 'capex': '설비투자',
         'inventory': '재고', 'customers': '고객', 'competition': '경쟁', 'ai': 'AI'}
def verdict(c):
    n = c['numbers']; good = []; bad = []
    if n.get('guide_dir') == 'raise': good.append('전망 올림')
    if n.get('guide_dir') == 'cut': bad.append('전망 내림')
    acc = (n.get('revenue_yoy_pct') or 0) - (n.get('prev_revenue_yoy_pct') or 0)
    if acc > 2: good.append('성장 빨라짐')
    if acc < -2: bad.append('성장 느려짐')
    bp = n.get('gross_margin_qoq_bp') or 0
    if bp >= 50: good.append('이익률 오름')
    if bp <= -50: bad.append('이익률 깎임')
    if c['ticker'] in d.get('r3', {}): bad.append('재고·채권 경고')
    if len(c.get('risks_new') or []) >= 2: bad.append('새 위험')
    tag = 'good' if good and not bad else 'bad' if bad and not good else 'mixed'
    return {'tag': tag, 'line': c['tone']['note'], 'good': good, 'bad': bad}
def warn(t):
    out = []
    for s in d.get('r3', {}).get(t, []):
        kind = '재고' if s.startswith('재고') else '매출채권'
        gap = s.split('=')[-1].split('%p')[0].strip()
        out.append(f'{kind}가 매출보다 {gap}%p 빨리 늘어남' if kind == '재고' else f'{kind}이 매출보다 {gap}%p 빨리 늘어남')
    return out
comp = {}
for c in d['cards']:
    t = c['ticker']; n = c['numbers']; r = c.get('reaction') or {}
    links = []
    for e in d['edges']:
        if t not in (e['a'], e['b']): continue
        o = e['b'] if e['a'] == t else e['a']
        rel = None
        for ev in e.get('evidence', []):
            if ev.get('by') == t: rel = ev.get('relation')
        rel = rel or e['type']
        conf = 'confirmed' if e['parts'].get('공시', 0) >= 35 else 'said' if e['parts'].get('강도', 0) else 'guess'
        links.append({'ticker': o, 'rel': rel, 'conf': conf, 'line': e.get('verdict_why', '')})
    acc = (n.get('revenue_yoy_pct') or 0) - (n.get('prev_revenue_yoy_pct') or 0)
    comp[t] = {
        'ticker': t, 'ko': c['name'], 'en': EN.get(t, t), 'alias': [EN.get(t, t).lower()], 'chain': 'ai_infra',
        'node': NODE_T.get(t, NODE[c['group']]), 'status': 'reported',
        'period': f"FY{c['fiscal_year']} {c['fiscal_quarter']}분기", 'period_end': n.get('period_end'), 'call_date': c['call_date'],
        'verdict': verdict(c),
        'numbers': {'revenue': n.get('revenue'), 'rev_yoy': n.get('revenue_yoy_pct'), 'rev_yoy_prev': n.get('prev_revenue_yoy_pct'),
                    'guide_dir': n.get('guide_dir'), 'guide_next_vs_actual': n.get('guide_next_vs_actual_pct'),
                    'beat_vs_guide': n.get('beat_vs_guide_pct'), 'gm': n.get('gross_margin_pct'), 'gm_chg_bp': n.get('gross_margin_qoq_bp'),
                    'op_margin': n.get('op_margin_pct'), 'eps': n.get('eps'), 'fy_change': n.get('fy_change')},
        'reaction': {'d1': r.get('d1'), 'd1_excess': r.get('d1_excess'), 'd5': r.get('d5'), 'since': r.get('last_chg'),
                     'read': (c.get('reaction_read') or '').split('(')[0]},
        'changed': [{'kind': 'new', 'text': x['text'], 'quote': x.get('quote')} for x in c.get('claims', [])[:4]]
                   + [{'kind': 'risk', 'text': x['text'], 'quote': x.get('quote')} for x in c.get('risks_new', [])],
        'warnings': warn(t),
        'claims': [{'topic': TOPIC.get(x['topic'], x['topic']), 'dir': x['direction'], 'text': x['text'], 'quote': x.get('quote')} for x in c.get('claims', [])],
        'watch': c.get('watch', []), 'links': links,
        'signal': {'state': 'accel' if acc > 2 else 'slow' if acc < -2 else 'hold', 'value': f"{n.get('revenue_yoy_pct'):+.0f}%",
                   'say': c['claims'][0]['text'] if c.get('claims') else '', 'short_supply': c['tone'].get('supply') == 'tight'},
        'history': d['history'].get(t, {}).get('quarters', []),
        'qa': [{'topic': q['topic'], 'asker': '', 'firm': '', 'q_short': f"{q['topic']} 질문 {q['count']}개", 'q_ko': '(번역 대기 — radar-data)', 'a_by': '', 'a_ko': '', 'loc': ''} for q in c.get('qa_pressure', [])],
    }
for t, nm in d['names'].items():
    if t not in comp:
        comp[t] = {'ticker': t, 'ko': nm, 'en': EN.get(t, t), 'alias': [EN.get(t, t).lower()], 'status': 'none', 'chain': 'ai_infra', 'node': None,
                   'links': [{'ticker': x['ticker'], 'rel': 'partner', 'conf': 'said', 'line': ''} for x in []]}
comp['AVGO'].update({'status': 'upcoming', 'next_date': '2026-12-11', 'node': 'chip'})
node_temp = {f"ai_infra/{NODE[f['id']]}": {'score': f['score'], 'phase': f['phase'], 'n': len(f['members'])} for f in d['faces']}
out = {'asof': d['built_at'][:10], 'market': {'state': d['market']['state'], 'line': f"나스닥 고점 대비 {d['market']['qqq_dd']}%, VIX {d['market']['vix']}"},
       'season_line': '', 'node_temp': node_temp, 'companies': comp}
json.dump(out, open(a.out, 'w'), ensure_ascii=False, indent=1)
print(a.out, len(comp))
