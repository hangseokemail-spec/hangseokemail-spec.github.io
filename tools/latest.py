#!/usr/bin/env python3
"""가판대 요약 도우미: 각 프로그램의 '지금 최신 호'와 그 호 키를 hub.js와 같은 방식으로 계산하고,
summaries.json에 요약이 있는지 알려 준다.  사용: python3 tools/latest.py  (저장소 맨 위에서)
여러 호를 카드로 보이는 프로그램(source.stack, 예: 질문 최근 8호)은 카드에 보이는 호마다 한 줄씩 낸다."""
import json, re, sys, urllib.request
from datetime import datetime, timezone

SITE = 'https://seoks.app'  # 2026-11-29: 깃허브 Pages가 404라 seoks.app(같은 파일을 Cloudflare로 배포)에서 읽는다
OLD = 'https://hangseokemail-spec.github.io'

def get(u):
    url = u if u.startswith('http') else SITE + u
    if url.startswith(OLD):
        url = SITE + url[len(OLD):]
    with urllib.request.urlopen(urllib.request.Request(url, headers={'Cache-Control': 'no-cache', 'User-Agent': 'Mozilla/5.0 (seoks-hub latest.py)'}), timeout=30) as r:
        return json.loads(r.read().decode('utf-8'))

def path(o, p):
    if not p: return o
    for k in str(p).split('.'):
        if o is None: return None
        o = o[int(k)] if isinstance(o, list) and k.isdigit() else (o.get(k) if isinstance(o, dict) else None)
    return o

def fill(tpl, ctx):
    if tpl is None: return None
    def rep(m):
        v = path(ctx, m.group(1))
        if v is None: return ''
        return str(v).zfill(int(m.group(2))) if m.group(2) else str(v)
    return re.sub(r'\{([\w.]+)(?:\|pad(\d))?\}', rep, str(tpl))

def latest(p):
    s = p.get('source', {}); t = s.get('type', 'static')
    if t == 'index':
        raw = get(s['index']); lst = path(raw, s.get('list')) or []
        now = datetime.now(timezone.utc); dk = s.get('dateKey', 'date')
        if s.get('publishAt'):
            def pub(v):  # 날짜만이면 한국 0시(hub.js pubMs와 같게)
                return datetime.fromisoformat(v + 'T00:00:00+09:00' if re.fullmatch(r'\d{4}-\d\d-\d\d', v) else v)
            lst = [e for e in lst if not e.get(s['publishAt']) or pub(e[s['publishAt']]) <= now]
        lst = [e for e in lst if e and e.get(dk)]
        if not lst: return None
        if s.get('stackBy') == 'no':  # hub.js와 같게: 여러 호는 번호 큰 순
            lst.sort(key=lambda e: (float(e.get('no') or 0), str(e[dk])), reverse=True)
        else:
            lst.sort(key=lambda e: (str(e[dk]), float(e.get('no') or 0)), reverse=True)
        n = min(8, max(1, int(s.get('stack') or 1)))
        out = []
        for e in lst[:n]:
            date = str(e[dk])[:10]; label = fill(s.get('label'), e) or ''
            out.append({'key': f'{date}|{label}', 'date': date, 'label': label, 'entry': e})
        return out if n > 1 else out[0]
    if t == 'seoks-wind':
        w = get(s['wind']); vals = w['w']; i = len(vals) - 1
        while i >= 0 and vals[i] is None: i -= 1
        d = w['dates'][i + (len(w['dates']) - len(vals))]
        return {'key': d, 'date': d, 'label': f'미국 {d} 마감', 'entry': {'date': d}}
    if t == 'guru13f':
        st = get(s['stats']); info = next((x for x in st if x.get('sec') == 'info'), {})
        per = info.get('latest'); return {'key': per, 'date': per, 'label': f'{per} 분기', 'entry': {'date': per}}
    if t == 'hub':
        d = get(s['feed']); return {'key': d.get('key') or d.get('date'), 'date': d.get('date'), 'label': d.get('label'), 'entry': d}
    return None  # static: 요약은 projects.json에 고정

def main():
    cfg = json.load(open('projects.json', encoding='utf-8'))
    sums = json.load(open('summaries.json', encoding='utf-8'))
    out = []
    for p in cfg['projects']:
        try: L = latest(p)
        except Exception as ex: out.append({'id': p['id'], 'error': str(ex)}); continue
        if not L: continue
        for one in (L if isinstance(L, list) else [L]):
            e = one['entry']
            out.append({
                'id': p['id'], 'name': p['name'], 'key': one['key'], 'label': one['label'],
                'has_summary': bool((sums.get(p['id']) or {}).get(one['key'])),
                'read': fill(p.get('read', ''), e).replace(OLD, SITE),  # 11/29 리허설: 읽을 주소도 seoks.app으로
                'tone': p.get('summaryTone', '한다체'),
            })
    print(json.dumps(out, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
