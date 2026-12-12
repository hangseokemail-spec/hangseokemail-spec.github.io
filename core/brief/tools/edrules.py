#!/usr/bin/env python3
"""석스 브리프 판 날짜별 유효 규칙 읽기 — core/brief/rules_by_date.json 한 곳(GPT 검토 반영 결정 6번, 2026-12-13).

시험(rehearsal·brain_rehearsal)·실전(brief_select·lock)·검사(checks·rules)가 모두 이 모듈로 같은 값을 읽는다.
날짜 상수를 코드에 다시 적지 않는다 — 날짜를 바꿀 때는 rules_by_date.json만 고친다.

    python3 core/brief/tools/edrules.py table --ed 2026-12-15     # 그 판의 규칙 표
    python3 core/brief/tools/edrules.py get min_off --ed 2026-12-14
    python3 core/brief/tools/edrules.py selftest                   # 12/14·12/15 판 사례(축 밖 2건 + 대장 업종 45점 후보)를 시험·실전·검사가 같게 보는지
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
FILE = os.path.join(HUB, 'core', 'brief', 'rules_by_date.json')
BALANCE = os.path.join(HUB, 'core', 'brief', 'balance.json')
_C = {}
_MISS = object()


def _load():
    if 'r' not in _C:
        try:
            _C['r'] = json.load(open(FILE, encoding='utf-8')).get('rules') or []
        except (OSError, ValueError) as e:
            print(f'edrules: {FILE} 읽기 실패 — 코드 기본값으로 ({type(e).__name__})', file=sys.stderr)
            _C['r'] = []
    return _C['r']


def _balance():
    try:
        return json.load(open(BALANCE, encoding='utf-8')) or {}
    except (OSError, ValueError):
        return {}


def _ed(ed):
    return str(ed or '9999-12-31')[:10]


def row(key, ed):
    """그 판에 맞는 줄(dict) 또는 None."""
    e = _ed(ed)
    for r in _load():
        if r.get('key') != key:
            continue
        if r.get('from') and e < r['from']:
            continue
        if r.get('until') and e > r['until']:
            continue
        return r
    return None


def get(key, ed=None, default=None, balance=True):
    """판 날짜 ed의 규칙 값. 줄에 override가 있고 balance.json에 그 키가 있으면 그 값이 먼저(전략실 비상 스위치)."""
    r = row(key, ed)
    if r is None:
        return default
    if balance and r.get('override'):
        b = _balance().get(r['override'], _MISS)
        if b is not _MISS and b is not None:
            return b
    return r.get('value', default)


def since(key, value=True):
    """그 값이 처음 시작하는 판 날짜(예 since('lead_mode') → '2026-12-15') — 문서·로그용."""
    for r in _load():
        if r.get('key') == key and r.get('value') == value:
            return r.get('from')
    return None


def table(ed):
    keys = []
    for r in _load():
        if r.get('key') not in keys:
            keys.append(r['key'])
    return {k: get(k, ed) for k in keys}


# ── 시험 ──
def _cards():
    """축 안 카드 8장(60↑) + 축 밖 2장(60↑) + 대장 업종 카드 1장(축 안 45점)."""
    out = []
    for i, ax in enumerate(['ai', 'semi', 'cyber', 'ai', 'semi', 'cyber', 'ai', 'semi']):
        out.append({'event_id': f'E-on{i}', 'type': 'event', 'axis': [ax], 'score': 90 - i, 'conf': 80,
                    'claim': f'축 카드 {i}', 'syms': [f'ON{i}'], 'thr': [f'thr-on{i}']})
    out.append({'event_id': 'E-off0', 'type': 'event', 'axis': [], 'window': 'energy', 'score': 75, 'conf': 80,
                'claim': '유가 카드', 'syms': ['XOM'], 'thr': ['win-energy']})
    out.append({'event_id': 'E-off1', 'type': 'event', 'axis': [], 'window': 'consumer', 'score': 72, 'conf': 80,
                'claim': '소비 카드', 'syms': ['WMT'], 'thr': ['win-consumer']})
    out.append({'event_id': 'E-lead45', 'type': 'event', 'axis': ['ai'], 'score': 45, 'conf': 80,   # 축 안 45점 — 옛 구성은 60↑ 순이라 못 들고, 새 구성은 대장 업종 40↑로 듦
                'claim': '대장 업종 카드', 'syms': ['LEADT'], 'thr': ['thr-lead']})
    return out


def _front(n_off=2):
    hot = []
    for i in range(7):
        off = i < n_off
        hot.append({'rank': i + 1, 'title': f'제목 {i}', 'axis': [] if off else [['ai', 'semi', 'cyber'][i % 3]],
                    'off_axis': off, 'window': ['energy', 'consumer'][i] if off else None,
                    'sector': ['에너지', '소비'][i] if off else None, 'card': f'E-{i}', 'cards': [f'E-{i}'],
                    'fact': ['가', '나', '다'], 'numrow': [], 'meaning': '의미가 사실보다 길다 의미가 사실보다 길다', 'link': 'x',
                    'wrong_if': 'y', 'src': [{'name': 's', 'url': 'u', 'grade': 'A'}], 'conf': 70})
    return {'hot': hot}


def selftest():
    sys.path.insert(0, HERE)
    import importlib.util
    import brief_select as BS
    import checks
    import rules
    # 규칙 표
    assert get('lead_mode', '2026-12-14', balance=False) is False and get('lead_mode', '2026-12-15', balance=False) is True
    assert get('min_off', '2026-12-15') == 0 and get('min_off', '2026-12-14', balance=False) == 3
    assert get('layout2_level', '2026-12-19', balance=False) == 'warn' and get('layout2_level', '2026-12-20', balance=False) == 'fail'
    assert get('polish_due', '2026-12-15') == '07:56' and get('pick_score', '2026-12-15') == 40 and get('pick_score', '2026-12-14') == 60
    assert since('lead_mode') == '2026-12-15'
    # 대장 업종을 시험용으로 고정(실자료 lead_sector에 기대지 않음)
    BS._LEAD_CACHE['g'] = [{'name': '시험 대장', 'members': {'LEADT'}, 'words': []}]
    keep_ix, keep_asks = BS.index_groups, BS.load_asks
    BS.index_groups = lambda d: []
    BS.load_asks = lambda d: ([], [])
    spec = importlib.util.spec_from_file_location('lock_t', os.path.join(HERE, 'lock.py'))
    keep_argv = sys.argv
    sys.argv = ['lock.py', '--pre', '--date', '2026-12-14', '--out', '/tmp/edrules_selftest']
    LK = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(LK)
    finally:
        sys.argv = keep_argv
    res = {}
    try:
        for ed in ('2026-12-14', '2026-12-15'):
            r = {}
            for mode in ('new', 'old'):   # 실전 slate(auto=new)·그림자 old — 시험 brain_rehearsal도 같은 두 갈래
                s = BS.slate(_cards(), ed, BS.min_off(ed), [], {}, mode=mode, _inner=True)
                r[f'slate_{mode}_has45'] = any(x.get('card') == 'E-lead45' for x in s['items'])
                r[f'slate_{mode}_min_off'] = s['min_off']
            f = _front(2)
            r['select_check'] = not any('축 밖' in m for m in BS.check(dict(f, ed=ed), None, ed)[1])
            for reh in (False, True):   # 실전·시험 검사가 같은 결과
                out = checks.run(f, None, mode='pre', ed=ed, rehearsal=reh, min_off=BS.min_off(ed))
                r[f'checks_reh{int(reh)}'] = not any('축 밖' in x['what'] for x in out['fail'])
            rr = rules.run(f, None, ed)
            r['rules_sector'] = not any('축 밖 섹터' in t for _, t in rr['fix'])
            LK.ED = ed
            e = LK.check({'hot': f['hot']}, None, 'pre')
            errs = e.get('errors') if isinstance(e, dict) else e
            r['lock_pre'] = not any('축 밖 핫이슈' in str(x) for x in (errs or []))
            res[ed] = r
    finally:
        BS.index_groups, BS.load_asks = keep_ix, keep_asks
        BS._LEAD_CACHE.pop('g', None)
    a, b = res['2026-12-14'], res['2026-12-15']
    # 12/14: 축 밖 2건은 모든 쪽에서 막힘, 45점 대장 업종 후보는 안 뽑힘
    assert not a['select_check'] and not a['checks_reh0'] and not a['checks_reh1'] and not a['lock_pre'], a
    assert not a['slate_new_has45'] and not a['slate_old_has45'] and a['slate_new_min_off'] == 3, a
    # 12/15: 축 밖 2건은 모든 쪽에서 통과, 45점 대장 업종 후보는 뽑힘(시험·실전 같게)
    assert b['select_check'] and b['checks_reh0'] and b['checks_reh1'] and b['lock_pre'] and b['rules_sector'], b
    assert b['slate_new_has45'] and b['slate_old_has45'] and b['slate_new_min_off'] == 0, b
    print(json.dumps(res, ensure_ascii=False))
    print('edrules selftest 통과 — 12/14·12/15 판을 시험·실전·검사가 같게 봄')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['table', 'get', 'selftest'])
    ap.add_argument('key', nargs='?')
    ap.add_argument('--ed')
    a = ap.parse_args()
    if a.cmd == 'table':
        print(json.dumps(table(a.ed), ensure_ascii=False, indent=1))
    elif a.cmd == 'get':
        print(json.dumps(get(a.key, a.ed), ensure_ascii=False))
    else:
        selftest()


if __name__ == '__main__':
    main()
