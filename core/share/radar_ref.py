#!/usr/bin/env python3
"""실적 레이더의 넓은 묶음(radar/latest.json, 회사마다 가장 새 어닝콜)을 다른 앱의 참고 칸에 넣을 모양으로 고른다. 코드만, AI 0.

radar/handoff.json은 최근 30일만 담아 실적 철이 아니면 회사가 크게 준다. 이 파일은 그 밖의 회사까지 사실만 옮긴다.
- 옮기는 것: 발표일, 분기, 발표된 숫자, 지난 분기와 달라진 사실(문장만), 회사가 낸 전망
- 옮기지 않는 것: 판정(verdict), 약속 대비 넘김·못 미침(said_vs_done), 달라진 점의 방향 표시(kind), 우리 해석(left)
- 기준일 뒤에 나온 콜은 빼고, 발표한 지 90일이 넘은 것에는 '지난 분기'를 붙인다

  python3 core/share/radar_ref.py [--hub H] [--day YYYY-MM-DD]     # 사람과 기자가 읽는 줄로 찍는다
"""
import datetime as dt
import json
import math
import os
import sys

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OLD = 90            # 발표 뒤 이 날수가 넘으면 '지난 분기'
NUM = (('revenue', '매출', '백만 달러'), ('rev_yoy', '매출 성장', '%'), ('rev_yoy_prev', '앞 분기 매출 성장', '%'),
       ('gm', '매출총이익률', '%'), ('op_margin', '영업이익률', '%'), ('eps', 'EPS', '달러'))
LOCAL_EPS = ('TSM',)   # 매출은 달러인데 EPS는 보고 통화인 회사(TSM 2026-10-15: EPS 29.43은 대만 달러)
HOW = '참고만 한다. 발표일이 저마다 다르므로 오늘 소식으로 읽지 않고, 이 칸만으로 결론을 바꾸지 않는다'


def val(v):
    """전망 값으로 쓸 것: 0을 포함한 유한한 수(참·거짓은 빼고)나 비지 않은 글(12/25 아스트라 반론 8)"""
    return isinstance(v, str) and bool(v.strip()) or isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def age(call, day):
    """발표 뒤 지난 날수. 날짜를 못 읽으면 None."""
    try:
        return (dt.date.fromisoformat(str(day)[:10]) - dt.date.fromisoformat(str(call)[:10])).days
    except ValueError:
        return None


def is_old(call, day):
    n = age(call, day)
    return n is not None and n > OLD


def usd_eps(it):
    """EPS를 달러로 볼 수 있나. 레이더는 달러로 보고하지 않는 회사의 매출을 비워 두므로, 매출이 없으면 보고 통화로 본다."""
    return (it.get('numbers') or {}).get('revenue') is not None and it.get('t') not in LOCAL_EPS


def listed(it, k):
    v = it.get(k)
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def row(it, day):
    """한 회사 → 사실만 담은 줄. 쓸 수 없으면 None."""
    n = age(it.get('call_date'), day)
    if not isinstance(it.get('t'), str) or not it['t'] or not isinstance(it.get('call_date'), str) or n is None or n < 0:
        return None
    nums = it.get('numbers') if isinstance(it.get('numbers'), dict) else {}
    out = {'t': it['t'], 'ko': it.get('ko') if isinstance(it.get('ko'), str) else None, '발표일': dt.date.fromisoformat(it['call_date'][:10]).isoformat(), '때': '지난 분기' if n > OLD else '최근 분기', '분기': it.get('period') if isinstance(it.get('period'), str) else None,
           '숫자': {ko: nums[k] for k, ko, _ in NUM if isinstance(nums.get(k), (int, float)) and not isinstance(nums[k], bool) and math.isfinite(nums[k])},
           '달라진 점': [c['text'] for c in listed(it, 'changed') if isinstance(c.get('text'), str) and c['text']][:2],
           '회사 전망': [f"{g['item']} {g['value']}" for g in listed(it, 'guide') if isinstance(g.get('item'), str) and g['item'].strip() and val(g.get('value'))][:2]}
    if 'EPS' in out['숫자'] and not usd_eps(it):
        out['숫자']['EPS(보고 통화, 달러 아님)'] = out['숫자'].pop('EPS')
    return out if out['숫자'] or out['달라진 점'] or out['회사 전망'] else None


def rows(hub, day, skip=()):
    """기준일까지 나온 콜, 새것부터. skip = 이미 다른 칸에 실은 (티커, 발표일). 파일이 없거나 깨졌으면 None."""
    try:
        with open(os.path.join(hub, 'radar', 'latest.json'), encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    its = d.get('items') if isinstance(d, dict) else None
    if not isinstance(its, list):
        return None
    skip = set(skip)
    new = {}     # 같은 회사가 두 번 있으면 새 발표만
    for r in (row(it, day) for it in its if isinstance(it, dict)):
        if r and (r['t'] not in new or r['발표일'] > new[r['t']]['발표일']):
            new[r['t']] = r
    out = [r for r in new.values() if (r['t'], r['발표일']) not in skip]
    return sorted(out, key=lambda r: (r['발표일'], r['t']), reverse=True)


def block(hub, day, skip=()):
    """대세 협의체 재료의 '실적 참고' 칸."""
    rs = rows(hub, day, skip)
    if not rs:     # 못 읽었거나 쓸 회사가 하나도 없으면 '0곳'으로 넘기지 않는다
        every = rows(hub, day)
        if not every:
            return '없음(radar/latest.json 못 읽음)' if every is None else f'없음({day}까지 발표한 회사가 없음)'
    return {'읽는 법': HOW, '회사 수': len(rs), '지난 분기 회사 수': sum(r['때'] == '지난 분기' for r in rs), '회사': rs}


def line(r, short=False):
    """한 회사 한 줄. short = 달라진 점 하나만, 회사 전망은 빼고(글자 한도가 있는 자리)."""
    if short:
        r = dict(r, **{'달라진 점': [x[:90] for x in r['달라진 점'][:1]], '회사 전망': []})
        r['숫자'] = {k: v for k, v in r['숫자'].items() if k in ('매출 성장', '앞 분기 매출 성장', '영업이익률')}
    unit = {ko: u for _, ko, u in NUM}
    nums = ', '.join(f'{k} {v:,g}%' if unit.get(k) == '%' else f"{k} {v:,.10g} {unit.get(k, '')}".strip() for k, v in r['숫자'].items())
    return f"{r['t']} {r['ko'] or ''} ({r['발표일']} 발표, {r['때']}{', ' + r['분기'] if r['분기'] else ''}) " + ' / '.join(
        x for x in (nums, '달라진 점: ' + ' '.join(r['달라진 점']) if r['달라진 점'] else '', '회사 전망: ' + '; '.join(r['회사 전망']) if r['회사 전망'] else '') if x)


def main(a):
    get = lambda k, d: a[a.index(k) + 1] if k in a else d  # noqa: E731
    b = block(get('--hub', HUB), get('--day', dt.date.today().isoformat()))
    if isinstance(b, str):
        print(b)
        return 1
    print(f"실적 참고 {b['회사 수']}곳(그 가운데 지난 분기 {b['지난 분기 회사 수']}곳). {b['읽는 법']}")
    for r in b['회사']:
        print('- ' + line(r))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
