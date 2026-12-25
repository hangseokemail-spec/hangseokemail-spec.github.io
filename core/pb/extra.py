#!/usr/bin/env python3
"""석스 콜 화면이 점수판 곁에서 읽는 자료(pb/extra.json): 시장 한 장, 회사마다의 근거와 가격, 과거 시험 성적.

    python3 core/pb/extra.py

세 앱이 이미 공개한 파일에서 화면에 쓰는 칸만 모은다. 답을 새로 내지 않는다. 점수판(board.py)이 끝난 뒤 같은 작업에서 돈다."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
PARTS = ('기대', '성장', '이익률', '과거 값', '위험')


def read(hub, path):
    with open(os.path.join(hub, path), encoding='utf-8') as f:
        return json.load(f)


def basis(text):
    """배수가 어느 실적으로 낸 것인지만 남긴다(날짜는 up에 있다)"""
    return re.sub(r'\((지난 4분기|지난 분기 말|분기 말)[^)]*\)', lambda k: f'({k[1]})', text or '')


def market(hub, base):
    v = read(hub, 'regime/verdict.json')
    days = v['chart'][-130:]
    return dict(alarm=[v['n_alarm'], len(v['alarms'])], base=base, chart=[x[1] for x in days], days=[x[0] for x in days], entry=v['stance']['entry'], holder=v['stance']['holder'],
                id=v['verdict'], price=v['price'], flips=[{k: x[k] for k in ('side', 'price', 'id', 'days')} for x in v['flips']])


def build(hub=HUB):
    board, fund, ta = read(hub, 'pb/board.json'), read(hub, 'fund/index.json'), read(hub, 'ta/data/index.json')
    risk = {r[0]: r[ta['cols'].index('risk')] for r in ta['rows']}
    listed, detail, reread = {r['t']: r for r in fund['rows']}, {}, read(hub, 'fund/engine/moat.json')['t']
    for i in range(8):
        detail.update(read(hub, f'fund/g{i}.json'))
    rows = {}
    for r in board['rows']:
        t = r['t']
        f, g = listed.get(t), detail.get(t)
        try:
            c = read(hub, f'ta/data/t/{t}.json')
        except OSError:
            continue                                       # 막 편입돼 차트가 아직 없는 회사는 화면이 답을 미룬다
        if not f or not g or len(g.get('gd') or []) < 5:
            continue
        y, m, _ = g['end'].split('-')
        x = dict(gd=g['gd'], up=f'{y}년 {int(m)}월 분기까지의 실적', dr=risk.get(t), fe=f['entry'], fh=f['holder'], at=f['buy_px'], er=f['er'], th=c['verdict']['holder'],
                 tx=list(zip(PARTS, [*f['tx'][:3], basis(f['tx'][3]), *f['tx'][4:]])))
        if r.get('mt') and (reread.get(t) or {}).get('up'):
            x['ru'] = reread[t]['up'].rstrip('.')          # 두 AI가 다시 읽을 조건
        rows[t] = x
    if len(rows) < .9 * len(board['rows']):
        raise ValueError(f'근거를 모은 회사가 {len(rows)}곳뿐입니다(점수판 {len(board["rows"])}곳)')
    return dict(schema='pb.extra/1', asof=board['asof'], market=market(hub, ta['risk']['base']), rec=fund.get('rec') or fund['proof'],
                fresh=[{k: r[k] for k in ('t', 'n', 'e') if r.get(k)} for r in fund.get('fresh') or [] if r['t'] not in listed], rows=rows)   # fresh: 점수 없이 펀더멘털 화면만 있는 새 회사


def main():
    try:
        d = build()
    except (ValueError, OSError, KeyError) as e:
        sys.exit(f'화면 자료를 만들지 않음(앞 파일을 그대로 둠): {type(e).__name__} {e}')
    out = os.path.join(HUB, 'pb', 'extra.json')
    with open(out + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(out + '.tmp', out)
    print(d['asof'], f'근거 {len(d["rows"])}곳, {os.path.getsize(out) // 1024}KB')


if __name__ == '__main__':
    main()
