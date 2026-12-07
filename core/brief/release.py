#!/usr/bin/env python3
"""석스 브리프 정시 공개 (core/bridge/release.py 방식 — 계약 core/brief/CONTRACT.md 1·3절, 실행서 판정 10·11).

08:20 brief-lock이 core/brief/locked/<판>.json(숫자 끼움 끝난 판)을 두면, 서버 brief-release(화~토 08:27 KST)가
그 판으로 공개 칸을 쓴다:
  core/brief/editions/<판>.json · core/brief/editions/index.json · core/brief/hub.json(가판대 카드 — summary·cover 포함)
- 잠근 판이 없거나 이미 공개됐으면 아무것도 하지 않는다(코드 자동판은 없음).
- 공개 시각(그날 08:27) 전에는 아무것도 하지 않는다 — 잠근 판 푸시를 감시해 일찍 깨어나도 08:30 전에 나가지 않게.
  그래서 창간호(12/8)처럼 잠금이 늦으면, 다 고쳐 잠근 판이 올라오는 즉시 공개되고 published_at에 실제 시각이 남는다
  (석스님 결정 1 — 창간호만 늦어도 됨. 12/9부터는 08:30 고정).
- 공개 판에 ⟦가 남았거나 오늘의 의미·핫이슈가 없으면 멈춘다(끝 코드 1).
- --revise: lock.py --revise가 부른다. 이미 공개된 판을 수정판으로 덮고(published_at 그대로, revisions[] 는 잠근 판 것) 바로 공개.
- 시험 모드(rehearsal/ON — today.py 판정, 또는 REHEARSAL=1): rehearsal/<판>/locked.json → rehearsal/<판>/edition.json 만.
보유 잠금 칸(vault)은 열쇠(BRIEF_LOCK_PASS)를 받은 뒤 붙인다 — 그 전엔 brief.lock=false라 화면이 칸을 숨긴다.

    python3 core/brief/release.py              # 오늘(today.py 판정) 판
    python3 core/brief/release.py 2026-12-08   # 날짜 지정
    python3 core/brief/release.py 2026-12-08 --revise | --force(시각 무시)
"""
import argparse, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
KST = dt.timezone(dt.timedelta(hours=9))
RELEASE_AT = dt.time(8, 27)
COVER = '/icons/brief-cover.svg'


def P(*a):
    return os.path.join(HUB, *a)


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def jdump(o, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(json.dumps(o, ensure_ascii=False, indent=1) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ed', nargs='?')
    ap.add_argument('--revise', action='store_true')
    ap.add_argument('--force', action='store_true', help='공개 시각(08:27) 전이어도 공개(본부가 손으로)')
    a = ap.parse_args()
    from lock import decide
    ctx = decide(a.ed)
    ed = ctx['edition']
    if not ctx['turn']:
        print(f'오늘은 브리프 판이 아님({ed}) — 할 일 없음')
        return 0
    now = dt.datetime.now(KST)
    reh = ctx['mode'] == 'rehearsal'
    lp = os.path.join(ctx['rdir'], 'locked.json') if reh else P('core', 'brief', 'locked', f'{ed}.json')
    ep = os.path.join(ctx['rdir'], 'edition.json') if reh else P('core', 'brief', 'editions', f'{ed}.json')
    doc = jload(lp)
    if not doc:
        print(f'잠근 판 없음({ed}) — 할 일 없음')
        return 0
    if os.path.exists(ep) and not a.revise:
        print(f'이미 공개됨({ed}) — 할 일 없음(고칠 것은 lock.py --revise)')
        return 0
    if not (reh or a.revise or a.force):
        gate = dt.datetime.combine(dt.date.fromisoformat(ed), RELEASE_AT, KST)
        if now < gate:
            print(f'공개 시각 전({now:%H:%M} < {gate:%m-%d %H:%M}) — 할 일 없음(정시 brief-release가 냄)')
            return 0
    body = json.dumps({k: doc.get(k) for k in ('summary', 'front', 'brief')}, ensure_ascii=False)
    stop = []
    if '⟦' in body or '⟧' in body:
        stop.append('⟦⟧ 남음')
    if not (doc.get('front') or {}).get('hot'):
        stop.append('핫이슈 없음')
    if not ((doc.get('front') or {}).get('meaning') or {}).get('line'):
        stop.append('오늘의 의미 없음')
    if doc.get('edition') not in (None, ed):
        stop.append(f"판 날짜 다름({doc.get('edition')})")
    if stop:
        print('공개하지 않음 — ' + ', '.join(stop) + '(lock.py로 다시 잠글 것)')
        return 1

    old = jload(ep, {}) or {}
    if a.revise:
        doc['published_at'] = doc.get('published_at') or old.get('published_at') or now.isoformat(timespec='seconds')
        doc['state'] = 'revised'
    else:
        doc['published_at'] = now.isoformat(timespec='seconds')
        doc['state'] = 'published'
        doc.setdefault('revisions', [])
    doc['edition'] = ed
    if not doc.get('no'):
        idx0 = jload(P('core', 'brief', 'editions', 'index.json'), {}) or {}
        doc['no'] = len([x for x in idx0.get('issues') or [] if x.get('edition', '') < ed]) + 1
    if reh:
        jdump(doc, ep)
        print(f"시험 공개 · {os.path.relpath(ep, HUB)} · 제{doc['no']}호(editions·hub.json은 건드리지 않음)")
        return 0

    jdump(doc, ep)
    ip = P('core', 'brief', 'editions', 'index.json')
    idx = jload(ip, {}) or {}
    issues = [x for x in idx.get('issues') or [] if x.get('edition') != ed]
    issues.append({'edition': ed, 'no': doc['no'], 'asof': doc.get('asof'), 'summary': doc.get('summary', ''),
                   'published_at': doc['published_at'], 'revised': bool(doc.get('revisions'))})
    issues.sort(key=lambda x: x['edition'], reverse=True)
    jdump({'v': 1, 'latest': issues[0]['edition'], 'issues': issues}, ip)
    pub = dt.datetime.fromisoformat(doc['published_at'])
    hub = {'key': ed, 'date': ed, 'label': f"제{doc['no']}호", 'title': doc['front']['meaning']['line'],
           'summary': doc.get('summary', ''), 'link': '/brief/', 'cover': COVER,
           'publishedAt': pub.astimezone(dt.timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')}
    jdump(hub, P('core', 'brief', 'hub.json'))
    late = pub.time() > dt.time(8, 30) and not a.revise
    print(f"{'수정판 공개' if a.revise else '공개'} · {ed} 제{doc['no']}호 {pub:%H:%M}"
          f"{' (08:30보다 늦음 — published_at 그대로 판 머리에)' if late else ''}"
          f"{' · 수정 ' + str(len(doc.get('revisions') or [])) + '번째' if a.revise else ''}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
