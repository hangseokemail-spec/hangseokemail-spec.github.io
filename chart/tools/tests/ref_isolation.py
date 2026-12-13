# 참고 표시(xref)를 켜고 꺼도 기존 출력이 같은지 — engine._ref_attach가 종목 파일에 'ref', index 줄에 'rf'만 더하는지 확인.
#   1) 켬: 이 저장소 chart/data/t 사본에 _ref_attach를 돌린 뒤, 'ref'·'rf'를 빼면 원본과 글자 하나까지 같아야 함.
#   2) 계산 실패(XR.day 예외): 파일·index가 바이트까지 그대로여야 함(그날 참고 표시만 빔).
#   3) 끔(ref_display off·intraday): XR.config가 빈 값 → engine._finish의 xr_on이 거짓. _finish 안에서 xohl·xr_old·_ref_attach를
#      쓰는 줄은 모두 'xr_on' 조건 아래(또는 초기화·비우기 줄)에 있어야 함 — 꺼지면 아무것도 모으지도 쓰지도 않음.
#   4) XR.day는 입력 자료(종목·SPY·VIX)를 고치지 않음.
# 엔진 전체 판(시세 캐시·야후 필요)을 두 번 돌리는 대신, 참고 표시가 닿는 길만 따로 떼어 본다. 약 20초.
# 실행: python3 chart/tools/tests/ref_isolation.py
import copy, inspect, json, os, shutil, sys, tempfile, hashlib
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from ref_common import ROOT, load
import importlib.util
from unittest import mock
for _top, _subs in (('ta', ()), ('pandas_ta_classic', ()), ('sklearn', ('metrics', 'linear_model', 'preprocessing', 'isotonic'))):
    # 이 검사가 닿는 길(_ref_attach·xref)은 안 쓰는 지표·학습 묶음 — 없는 곳(로컬 검사 기계)에서만 빈 껍데기로 대신. 서버엔 다 있음.
    if importlib.util.find_spec(_top) is None:
        sys.modules[_top] = mock.MagicMock()
        for _s in _subs:
            sys.modules[_top + '.' + _s] = mock.MagicMock()
import engine as E
import xref as XR

fail = []


def ok(c, msg):
    print(('  통과 ' if c else '  실패 ') + msg)
    if not c:
        fail.append(msg)


def h(df):
    return hashlib.md5(pd.util.hash_pandas_object(df, index=True).values.tobytes()).hexdigest()


def main():
    reg = XR.registry()
    ok(bool(XR.config(reg)), '등록부 ref_display on — 켜진 종류 ' + ','.join(sorted(XR.config(reg))))
    off = copy.deepcopy(reg); off['ref_display'] = 'off'
    ok(XR.config(off) == {}, 'ref_display off면 XR.config가 빈 값(엔진 xr_on 거짓)')

    # 3) 정적: _finish 안 참고 표시 줄은 모두 xr_on 아래
    src = inspect.getsource(E._finish).split('\n')
    bad = []
    for i, ln in enumerate(src):
        if not any(k in ln for k in ('xohl', 'xr_old', '_ref_attach')):
            continue
        s = ln.strip()
        if s.startswith('#') or s.startswith('xr_on, xohl, xr_old =') or s == 'xohl = None' or 'xr_on' in s:
            continue
        ind = len(ln) - len(ln.lstrip()); guarded = False
        for j in range(i - 1, -1, -1):   # 감싼 블록 머리 중 xr_on이 있는지
            l2 = src[j]
            if not l2.strip():
                continue
            ind2 = len(l2) - len(l2.lstrip())
            if ind2 < ind:
                if 'xr_on' in l2:
                    guarded = True; break
                ind = ind2
                if ind2 == 0:
                    break
        if not guarded:
            bad.append(s)
    ok(not bad, '_finish의 참고 표시 줄은 모두 xr_on 조건 아래' + (' — 밖: ' + ' | '.join(bad) if bad else ''))

    data, spy, vix, sectors = load()
    IX = json.load(open(os.path.join(ROOT, 'chart', 'data', 'index.json')))
    U = json.load(open(os.path.join(ROOT, 'chart', 'db', 'universe.json')))['list']
    asof = pd.Timestamp(IX['asof'])
    src_t = os.path.join(ROOT, 'chart', 'data', 't')
    before = {k: h(v) for k, v in data.items()}; spy_h, vix_h = h(spy), hashlib.md5(vix.values.tobytes()).hexdigest()

    tmp = tempfile.mkdtemp(prefix='ref_iso_')
    os.makedirs(os.path.join(tmp, 'data'))
    real_root, real_load = E.ROOT, E.F.load_px
    E.ROOT = tmp
    E.F.load_px = lambda px_dir, t: pd.DataFrame({'close': vix}) if t == '^VIX' else None
    spy_px = spy.rename(columns={'o': 'open', 'h': 'high', 'l': 'low', 'c': 'close', 'v': 'volume'})
    try:
        # 1) 켬
        shutil.copytree(src_t, os.path.join(tmp, 'data', 't'))
        rows = copy.deepcopy(IX['list'])
        E._ref_attach('-', U, data, {}, rows, spy_px, asof, reg, full=True)
        n_ref = n_same = n_diff = 0; diff = []
        for f in sorted(os.listdir(src_t)):
            a = json.load(open(os.path.join(src_t, f))); b = json.load(open(os.path.join(tmp, 'data', 't', f)))
            if 'ref' in b:
                n_ref += 1
            a.pop('ref', None); b.pop('ref', None)
            if a == b:
                n_same += 1
            else:
                n_diff += 1; diff.append(f)
        ok(n_diff == 0, f'켬: 종목 파일 {n_same + n_diff}개 — ref 칸 생긴 {n_ref}개, ref를 빼면 원본과 같음 {n_same}, 다름 {n_diff} {diff[:5]}')
        rf = sum(1 for r in rows if 'rf' in r)
        r2 = [{k: v for k, v in r.items() if k != 'rf'} for r in rows]
        r0 = [{k: v for k, v in r.items() if k != 'rf'} for r in IX['list']]
        ok(r2 == r0, f'켬: index 줄 {len(rows)}개 — rf 칸 {rf}개, rf를 빼면 원본과 같음(순서·값)')
        ok(n_ref > 0 and rf > 0, f'켬: 실제로 참고 표시가 붙음(ref {n_ref}·rf {rf})')

        # 2) 실패
        shutil.rmtree(os.path.join(tmp, 'data', 't')); shutil.copytree(src_t, os.path.join(tmp, 'data', 't'))
        rows = copy.deepcopy(IX['list']); real_day = XR.day
        XR.day = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('시험용 실패'))
        try:
            E._ref_attach('-', U, data, {}, rows, spy_px, asof, reg, full=True)
        finally:
            XR.day = real_day
        same = all(open(os.path.join(src_t, f), 'rb').read() == open(os.path.join(tmp, 'data', 't', f), 'rb').read() for f in os.listdir(src_t))
        ok(same and rows == IX['list'], '계산 실패: 종목 파일 바이트까지·index 줄 그대로(참고 표시만 빔)')
    finally:
        E.ROOT, E.F.load_px = real_root, real_load
        shutil.rmtree(tmp, ignore_errors=True)

    # 4) 입력 불변
    ok(all(h(v) == before[k] for k, v in data.items()) and h(spy) == spy_h and hashlib.md5(vix.values.tobytes()).hexdigest() == vix_h,
       'XR.day가 입력 자료(종목·SPY·VIX)를 고치지 않음')

    print('결과:', '모두 통과' if not fail else f'실패 {len(fail)}건')
    sys.exit(1 if fail else 0)


if __name__ == '__main__':
    main()
