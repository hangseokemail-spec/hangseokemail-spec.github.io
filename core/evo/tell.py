"""겨루기가 점검한 일을 노선도의 '바뀐 것'에 적는다(12/25 석스님 "점검 기록도 이곳에 남고"). 형식은 core/map/README.md.
석스님이 읽으시는 글이다. 공개 폴더이므로 비공개 앱(자산관리사·구루)의 회차는 부르지 않는다."""
import json
import os

BY = '모든 금융 앱 새 기준 찾아 겨루기'


def tell(hub, now, slug, what, res, kind='점검', app='evo', file='core/evo/README.md'):
    """now는 한국 시각 'YYYY-MM-DDTHH:MM…'. 같은 분에 다시 부르면 같은 파일에 덮어쓴다"""
    d = os.path.join(hub, 'core/map/inbox')
    os.makedirs(d, exist_ok=True)
    at = now[:16]
    with open(os.path.join(d, f"{at[:10].replace('-', '')}-{at[11:].replace(':', '')}-{slug}.json"), 'w', encoding='utf-8') as f:
        json.dump({'app': app, 'kind': kind, 'at': at + '+09:00', 'what': what, 'res': res, 'by': BY, 'file': file, 'live': True}, f, ensure_ascii=False, indent=1)


def day(now):
    return f'{int(now[5:7])}월 {int(now[8:10])}일'


def daily(hub, now, old, new):
    """날마다의 채점. 새로 적거나 채점한 것도, 막힌 것도 없으면 쓰지 않는다. old·new = {앱: 상태}"""
    wrote = [s for s in new.values() if s['today'] == '적음']
    more = sum(max(0, s.get('graded', 0) - (old.get(k) or {}).get('graded', 0)) for k, s in new.items())
    stop = [s for s in new.values() if s['today'] not in ('적음', '이미 적음')]
    if not wrote and not more and [s['name'] for s in stop] == [s['name'] for k, s in old.items() if k in new and s['today'] not in ('적음', '이미 적음')]:
        return False
    ready = [s['name'] for s in new.values() if s.get('ready')]
    graded = sum(s.get('graded', 0) for s in new.values())
    res = f'앱 {len(new)}개 가운데 {len(wrote)}개의 새 답을 적었습니다. ' + (f'결과가 나온 답은 모두 {graded}건이고, ' if graded else '아직 결과가 나온 답은 없고, ')
    res += f"{', '.join(ready)}에서 지금 방법을 앞선 후보가 나왔습니다." if ready else '지금 방법을 바꿀 만한 후보도 없습니다.'
    if stop:
        res += f" {', '.join(s['name'] for s in stop)}의 답은 적지 못했습니다."
    tell(hub, now, '겨루기-채점', f'{day(now)} {int(now[11:13])}시 채점. 앱마다 지금 쓰는 방법과 시험 중인 방법의 답을 주가와 비교함', res)
    return True


def trial(hub, now, stage, r):
    """주말의 과거 시험. stage = first(1차)·final(마지막), r = {tested, passed}"""
    name = {'first': '1차', 'final': '마지막'}[stage]
    after = {'first': '통과한 것은 앞으로 나올 실제 결과로 지금 방법과 겨룹니다.', 'final': '통과했다고 바로 쓰지는 않고, 실제 결과에서도 앞서야 바꿉니다.'}[stage]
    n, p = r['tested'], r['passed']
    tell(hub, now, f'새기준-{name}시험', f'{day(now)} 새 판단 기준 {name} 시험. 후보를 지난 시세에 넣어 지금 방법보다 나은지 봄',
         (f'후보 {n}개 가운데 {p}개가 통과했습니다. ' + (after if p else '바뀌는 앱은 없습니다.')) if n else '새로 시험할 후보가 없었습니다.', file='core/evo/find/README.md')
