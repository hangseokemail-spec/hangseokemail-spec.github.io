#!/usr/bin/env python3
"""실적 레이더 — '새로 들어온 분석' 기록(radar/updates.json)과 다른 앱에 넘기는 어닝콜 묶음(radar/handoff.json). 코드, AI 0.

석스님 12/11 20:33 "실적 레이더에서 최근에 업데이트 된 것들을 보여주는 달력이 맨 첫 화면에 … 뭐가 새로 나왔구나, 이거 읽어봐야지"
          20:35 "실적 발표하면 top100도 자연스럽게 업데이트 … 일간지 쪽에도 정보 올리고 … 어닝콜 쪽은 좀 정리해서 잘 넘기면"

updates.json — 공개판(radar/index.html의 const R) 바뀌기 전·뒤를 비교해 회사마다 '무엇이 새로 들어왔나'를 날짜와 함께 쌓는다.
  종류(kind): call = 어닝콜 분석(카드) · num = 숫자 카드(SEC 분기 숫자만) · tenq = 10-Q·10-K 정독 · watch = 공시 주목 숫자
  {"v":1,"built":…,"seen":{티커:{kind:지문}},"events":[{"d":"2026-12-11","at":"…+09:00","t":"AVGO","kind":"call","fq":"FY2026Q4","call_date":"2026-12-09","line":"…"}]}
  처음 한 번(seen 없음)은 자료에 적힌 날짜(카드 만든 시각·정독 접수일·공시일)로 지난 기록을 채운다. 숫자 카드는 처음엔 기록하지 않음(언제 들어왔는지 모름).
  120일 넘은 기록은 지운다.

handoff.json — 최근 30일 어닝콜 카드(어닝콜 분석이 붙은 회사)를 다른 앱이 바로 쓰게 정리(인용 원문 없음 — 우리 말 요지·숫자만).
  읽는 곳: 브리프(일간지) Front 'earn'·cal_look 줄, TOP100(radar_link.py가 index.html을 읽는 것과 같은 내용을 한 장으로), 자산관리사·석코노미.

  python3 core/radar/events.py --old <옛 index.html> --new <새 index.html|radar.public.json> --updates radar/updates.json --handoff radar/handoff.json
"""
import argparse, datetime as D, hashlib, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rules import svd_kind  # noqa: E402

KST = D.timezone(D.timedelta(hours=9))
KIND_KO = {'call': '어닝콜 분석', 'num': '숫자 카드', 'tenq': '10-Q 정독', 'watch': '공시 주목 숫자'}


def now():
    return D.datetime.now(KST)


def read_R(path):
    """index.html(const R = {...}) 또는 radar.json 어느 쪽이든."""
    if not path or not os.path.exists(path):
        return None
    s = open(path, encoding='utf-8').read()
    if path.endswith('.json'):
        return json.loads(s)
    i = s.find('const R = ')
    if i < 0:
        return None
    return json.JSONDecoder().raw_decode(s[i + len('const R = '):])[0]


def h(*xs):
    return hashlib.sha1('|'.join(str(x) for x in xs).encode()).hexdigest()[:10]


def marks(co):
    """회사 하나의 종류별 (지문, 자료에 적힌 날짜 or None, 한 줄)."""
    out = {}
    if co.get('status') == 'reported' and co.get('card') != 'code' and co.get('call_date'):
        ac = co.get('api_card') or {}
        out['call'] = (h(co.get('call_date'), co.get('fq'), ac.get('made_at')), (ac.get('made_at') or '')[:10] or None,
                       (co.get('verdict') or {}).get('line'))
    if co.get('status') == 'reported' and co.get('card') == 'code':
        out['num'] = (h(co.get('period_end'), co.get('card_src')), None, (co.get('verdict') or {}).get('line'))
    tq = co.get('tenq')
    if tq and tq.get('filed'):
        out['tenq'] = (h(tq.get('form'), tq.get('filed')), tq.get('filed'), tq.get('line'))
    nb = co.get('notable')
    if nb and nb.get('lines'):
        out['watch'] = (h(nb.get('filed'), *nb['lines']), nb.get('filed'), nb['lines'][0])
    return out


def log_updates(old, new, path, at=None):
    at = at or now()
    U = {}
    if os.path.exists(path):
        try:
            U = json.load(open(path, encoding='utf-8'))
        except ValueError:
            U = {}
    seed = not U.get('seen')
    seen, ev = U.get('seen') or {}, U.get('events') or []
    if seed and old:  # 처음: 옛 화면에 이미 있던 것도 '본 것'으로 먼저 담고, 그 날짜를 기록으로
        for tk, co in (old.get('companies') or {}).items():
            for k, (fp, d, line) in marks(co).items():
                seen.setdefault(tk, {})[k] = fp
                if d and k != 'num':
                    ev.append({'d': d, 'at': None, 't': tk, 'kind': k, 'fq': co.get('fq'), 'call_date': co.get('call_date'), 'line': line, 'seed': True})
    added = []
    for tk, co in (new.get('companies') or {}).items():
        for k, (fp, d, line) in marks(co).items():
            if seen.get(tk, {}).get(k) == fp:
                continue
            first = k not in seen.get(tk, {})
            seen.setdefault(tk, {})[k] = fp
            if seed and first and k == 'num':
                continue
            # 날짜: 자료에 적힌 날짜가 최근 3일 안이면 그 날, 아니면 화면에 들어온 오늘(늦게 들어온 분석도 '새로 나온 것'으로 보이게)
            dd = d if d and (at.date() - D.date.fromisoformat(d[:10])).days <= 3 else at.date().isoformat()
            e = {'d': dd, 'at': at.isoformat(timespec='minutes'), 't': tk, 'kind': k, 'fq': co.get('fq'), 'call_date': co.get('call_date'), 'line': line}
            ev.append(e)
            added.append(e)
    # 이미 기록된 줄의 한 줄(line)도 지금 자료의 문장으로 맞춘다 — 같은 회사·같은 종류·같은 콜(분기)일 때만.
    # 12/20: 지문이 같으면 옛 문장을 120일 그대로 둬서, 판정 문장을 고쳐도 첫 화면 '새로 들어온 분석'에 옛 문장(숫자 없는 '넘김' 49줄)이 남았음
    cur = {(tk, k): (co, line) for tk, co in (new.get('companies') or {}).items() for k, (fp, d, line) in marks(co).items()}
    for e in ev:
        hit = cur.get((e.get('t'), e.get('kind')))
        if hit and e.get('fq') == hit[0].get('fq') and e.get('call_date') == hit[0].get('call_date') and hit[1] and e.get('line') != hit[1]:
            e['line'] = hit[1]
    cut = (at.date() - D.timedelta(days=120)).isoformat()
    ev = [e for e in ev if e['d'] >= cut]
    # 같은 회사·종류·날짜는 하나만(마지막 것)
    uniq = {}
    for e in ev:
        uniq[(e['d'], e['t'], e['kind'])] = e
    ev = sorted(uniq.values(), key=lambda e: (e['d'], e.get('at') or '', e['t']))
    U = {'v': 1, 'built': at.isoformat(timespec='minutes'), 'kinds': KIND_KO,
         'about': 'core/radar/events.py — 실적 레이더 첫 화면 「새로 들어온 분석」 달력. d = 화면에 들어온 날(KST)',
         'seen': seen, 'events': ev}
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    json.dump(U, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return added


def handoff(new, path, at=None, days=30):
    """최근 어닝콜 카드 요지 — 인용 원문 없이. 공개 파일이라 판정 태그(verdict.tag·label)·주가 반응 해석(reaction.read)은 어떤 자료가 들어와도 싣지 않는다
    (12/15 0단계 결정 · 12/20 P0: rebuild가 지우기 전 자료를 넘겨 17곳에 남아 있었음 — 칸 이름은 읽는 쪽이 깨지지 않게 빈 값으로 둔다).
    said_vs_done은 코드가 숫자로 맞댄 줄(kind num)만 — 경영진 말뿐인 '넘김' 줄은 넘기지 않는다. d5가 아직 덜 찬 값이면 d5를 빼고 d5_partial만 알린다."""
    at = at or now()
    cut = (at.date() - D.timedelta(days=days)).isoformat()
    items = []
    for tk, co in (new.get('companies') or {}).items():
        if co.get('status') != 'reported' or co.get('card') == 'code' or not co.get('call_date') or co['call_date'] < cut:
            continue
        v = co.get('verdict') or {}
        n = co.get('numbers') or {}
        rx = co.get('reaction') or {}
        bn = co.get('bneck') or {}
        items.append({
            't': tk, 'ko': co.get('ko'), 'call_date': co.get('call_date'), 'fq': co.get('fq'), 'period': co.get('period'),
            'chain': co.get('chain'), 'node': co.get('node'), 'rank': co.get('mcap_rank'),
            **({'scout': co['scout']} if co.get('scout') else {}),   # 변화 관찰 기업 — 추천 후보가 아니라 변화의 흔적을 읽는 자료
            'verdict': {'tag': None, 'label': None, 'line': v.get('line'), 'why': v.get('why')},
            'left': [x.get('text') for x in co.get('left') or [] if x.get('text')][:3],
            'changed': [{'kind': x.get('kind'), 'text': x.get('text')} for x in co.get('changed') or [] if x.get('text')][:4],
            'guide': [{k: x.get(k) for k in ('item', 'value', 'vs_prev')} for x in co.get('guide') or []][:6],
            'said_vs_done': [{k: x.get(k) for k in ('item', 'guided', 'actual', 'unit', 'verdict')} for x in co.get('said_vs_done') or [] if svd_kind(x) == 'num'][:5],
            'bneck': {k: (x or {}).get('ko') for k, x in bn.items() if x and x.get('ko')},
            'warnings': (co.get('warnings') or [])[:3],
            'numbers': {k: n.get(k) for k in ('revenue', 'rev_yoy', 'rev_yoy_prev', 'gm', 'op_margin', 'eps', 'period_end') if n.get(k) is not None},
            # session: 발표가 장 전(bmo)·장중(dmh)·장 마감 뒤(amc) — None이면 발표 시각을 몰라 장 마감 뒤로 가정한 값(받는 쪽이 알 수 있게 늘 싣는다)
            'reaction': dict({k: rx.get(k) for k in ('d1', 'd1_excess', 'd5', 'd5_partial', 'base_date', 'd1_date') if rx.get(k) not in (None, False)
                              and not (k == 'd5' and rx.get('d5_partial'))}, **({'session': rx.get('session')} if rx.get('d1') is not None else {})),
            'links': [{k: x.get(k) for k in ('ticker', 'rel', 'conf', 'line', 'at')} for x in co.get('links') or []][:10],   # 콜·10-K에서 나온 회사끼리 연결(12/23)
            'tenq': (co.get('tenq') or {}).get('line'),
            'next_date': co.get('next_date'),
            'api': bool(co.get('api_card')), 'made_at': (co.get('api_card') or {}).get('made_at'),
            'url': f'https://seoks.app/radar/v3/c/{tk}.html',
        })
    items.sort(key=lambda x: (x['call_date'], -(x['rank'] or 999)), reverse=True)
    out = {'v': 1, 'built': at.isoformat(timespec='minutes'), 'days': days, 'n': len(items),
           'about': ('실적 레이더 어닝콜 묶음(core/radar/events.py, 레이더가 새로 그릴 때마다). 인용 원문 없음 — 요지·숫자만. '
                     '브리프 Front earn·cal_look, TOP100, 석코노미가 녹취를 다시 열지 않고 이것을 읽는다.'),
           'items': items}
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return len(items)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--old')
    ap.add_argument('--new', required=True)
    ap.add_argument('--updates', default='radar/updates.json')
    ap.add_argument('--handoff', default='radar/handoff.json')
    a = ap.parse_args()
    old, new = read_R(a.old), read_R(a.new)
    added = log_updates(old, new, a.updates)
    n = handoff(new, a.handoff)
    print(f'새로 들어온 것 {len(added)}건 · 어닝콜 묶음 {n}곳')
    for e in added[:30]:
        print(' ', e['d'], e['t'], KIND_KO[e['kind']], (e.get('line') or '')[:50])


if __name__ == '__main__':
    main()
