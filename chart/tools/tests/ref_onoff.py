# 참고 표시(ref) 켬·끔 회귀 검사 — 아스트라 검증(core/council/2026-12-13-turnpts/G_ref_verify.json) must_fix 6.
# 같은 입력으로 engine._finish(실제 함수)를 참고 표시 켬·끔으로 돌려, ref·rf 칸만 빼면 나머지 출력이 글자 하나까지 같은지 본다.
#   대조: 종목 파일(shown xsig·정식 콜·판정·점수·순위·가격선) · index.json(순위·점수·xs) · top10.json(실제 top10.build — 알림·TOP10의 원천)
#         · db/log(판정 기록 = 검증 기록) · data/xsig/log(그림자·표시 기록, 실제 XS.log_day) · 주봉 파일 쓰기 목록 · 등록부(누적 검정 수 N) 바이트
#   경우: ① 켬 vs 끔  ② 모듈 불러오기 실패(XR=None)·설정 오류(XR.config 예외) = 끔과 같음  ③ 전 종목 대량 결손(종목 수 < 300) — 지난 ref 되살리지 않음
#         ④ 부분 실행(요청 종목만) — 기준일·버전·판정 상태·마지막 봉이 맞는 ref만 재사용, 300종목 넘게 골라도 새로 계산 안 함
#         ⑤ 판정 기각(자동 내림)  ⑥ D+20 만료  ⑦ 저장 실패(쓰기·바꿔 넣기 실패 주입) — 원본 보존·임시 파일 없음·rf 안 붙음
# 무거운 부분(모델 예측·특징·시세 캐시)은 같은 가짜 값으로 바꾸고(두 실행에 똑같이), 참고 표시가 닿는 길(_finish·_ref_attach·xref)은 실제 코드.
# 자료: 이 저장소 chart/data/t(최근 320봉)·stock/data/px VIX — tests/ref_common.py. 약 2~4분. 실행: python3 chart/tools/tests/ref_onoff.py
import copy, hashlib, importlib.util, io, json, os, shutil, sys, tempfile, types
from unittest import mock
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from ref_common import ROOT, ohlcv, px
for _top, _subs in (('ta', ()), ('pandas_ta_classic', ()), ('sklearn', ('metrics', 'linear_model', 'preprocessing', 'isotonic'))):
    if importlib.util.find_spec(_top) is None:   # 이 검사가 닿지 않는 지표·학습 묶음 — 없는 기계에서만 빈 껍데기
        sys.modules[_top] = mock.MagicMock()
        for _s in _subs:
            sys.modules[_top + '.' + _s] = mock.MagicMock()
import engine as E
import xref as XR
import xsig as XS
import top10 as TOP

fail = []


def ok(c, msg):
    print(('  통과 ' if c else '  실패 ') + msg)
    if not c:
        fail.append(msg)


CH = os.path.join(ROOT, 'chart')
IX0 = json.load(open(os.path.join(CH, 'data', 'index.json')))
ASOF = pd.Timestamp(IX0['asof'])
UNI = json.load(open(os.path.join(CH, 'db', 'universe.json')))['list']
REG0 = XR.registry()
REG_BYTES = open(XR.REG, 'rb').read()
VER = REG0['ref']['version']

# ── 입력(두 실행에 똑같이) ──
PX = {}
BASE = {}
for x in UNI:
    p = os.path.join(CH, 'data', 't', f"{x['t']}.json")
    if not os.path.exists(p):
        continue
    d = ohlcv(x['t'])
    if d is None or len(d) < 200:
        continue
    PX[x['t']] = d.rename(columns={'o': 'open', 'h': 'high', 'l': 'low', 'c': 'close', 'v': 'volume'})
    b = json.load(open(p))
    for k in ('ref', 'xsig'):
        b.pop(k, None)
    BASE[x['t']] = b
SPY = ohlcv('SPY').rename(columns={'o': 'open', 'h': 'high', 'l': 'low', 'c': 'close', 'v': 'volume'})
VIX = px('IDX_VIX')
TICKS = [t for t in BASE]
SEL = [x for x in UNI if x['t'] in BASE]
NONAUTO = [x['t'] for x in SEL if not x.get('auto')]
print(f'입력: 종목 {len(TICKS)}(비자동 {len(NONAUTO)}) · 기준일 {ASOF.date()}')


class _Model:
    def predict(self, X, pred_contrib=False):
        n = len(X)
        return np.zeros((n, len(E.M.FEATS) + 1)) if pred_contrib else np.zeros(n)


def _d_frame():
    rows = [{'date': ASOF, 't': t, **{f: 0.0 for f in E.M.FEATS}} for t in TICKS]
    return pd.DataFrame(rows)


META = {'importance': {'up20': {'feature': []}}, 'calibration': {'up20': {'qs': None, 'tail': None}}, 'version': 'ref-onoff-test'}
STALE = set()   # 이 종목들은 마지막 봉을 하루 앞에서 자름(대량 결손 흉내 — 목록엔 남고 참고 계산엔 빠짐)


def load_px(px_dir, t):
    if t == '^VIX':
        return pd.DataFrame({'close': VIX})
    if t == 'SPY':
        return SPY.copy()
    d = PX.get(t)
    if d is None:
        return None
    d = d.copy()
    if t in STALE:
        d = d[d.index < ASOF]
    return d


def analyze(x, df, frow, contrib, meta, mkt, secs, imp):
    return copy.deepcopy(BASE[x['t']])


HIST = []
XLOG = []


def run(tmp, reg, sel=None, partial=True, full=True, seed=None, xr='real'):
    """tmp 판에 engine._finish 한 번. reg = 이번 실행 등록부. seed = {티커: 미리 넣어 둘 지난 ref}. xr: 'real' | 'none'(불러오기 실패) | 'cfgerr'."""
    for sub in ('data/t', 'data/model', 'db'):
        os.makedirs(os.path.join(tmp, sub), exist_ok=True)
    for t, b in BASE.items():
        o = dict(b)
        if seed and t in seed:
            o['ref'] = seed[t]
        json.dump(o, open(os.path.join(tmp, 'data', 't', f'{t}.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    ix0 = copy.deepcopy(IX0)   # 운영 index의 지난 rf는 빼고 시작(이번 실행이 붙인 것만 셈)
    for r in ix0['list']:
        r.pop('rf', None)
    json.dump(ix0, open(os.path.join(tmp, 'data', 'index.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    shutil.copy(os.path.join(CH, 'data', 'model', 'meta.json'), os.path.join(tmp, 'data', 'model', 'meta.json'))
    shutil.copy(os.path.join(CH, 'db', 'watch.json'), os.path.join(tmp, 'db', 'watch.json'))
    del HIST[:]; del XLOG[:]
    real_log = XS.log_day
    stub_hist = types.SimpleNamespace(write_all=lambda px_dir, ts: HIST.append(sorted(ts)))
    stub_sec = types.SimpleNamespace(build=lambda px_dir: None)
    xr_obj = XR
    if xr == 'none':
        xr_obj = None
    elif xr == 'cfgerr':
        xr_obj = types.SimpleNamespace(**{k: getattr(XR, k) for k in dir(XR) if not k.startswith('__')})
        xr_obj.config = lambda *a, **k: (_ for _ in ()).throw(KeyError('등록부 구조 오류(시험)'))
    with mock.patch.object(E, 'ROOT', tmp), mock.patch.object(TOP, 'ROOT', tmp), mock.patch.object(E, 'XR', xr_obj), \
            mock.patch.object(E.M, 'load', lambda: ({tg: _Model() for tg in E.M.TGT}, copy.deepcopy(META))), \
            mock.patch.object(E.F, 'load_px', load_px), mock.patch.object(E, 'analyze', analyze), \
            mock.patch.object(E, 'market_state', lambda m, p: {'state': '상승', 'asof': str(ASOF.date())}), \
            mock.patch.object(E.MV, 'market_scores', lambda m: (_ for _ in ()).throw(RuntimeError('시험: 시장 꼭지·바닥 생략'))), \
            mock.patch.object(XS, 'registry', lambda: copy.deepcopy(reg)), \
            mock.patch.object(XS, 'log_day', lambda asof, rows, root=None, extra=None, mkt=None: (XLOG.append(1), real_log(asof, rows, root=tmp, extra=extra, mkt=mkt))[1]), \
            mock.patch.dict(sys.modules, {'history': stub_hist, 'sectors': stub_sec}), \
            mock.patch('sys.stdout', new_callable=io.StringIO) as out:
        E._finish('-', UNI, sel if sel is not None else SEL, _d_frame(), None, log=True, partial=partial, full=full)
        txt = out.getvalue()
    return txt


def snap(tmp):
    """비교용 출력 묶음(ref·rf 칸은 따로 셈)."""
    S, refs = {}, {}
    for f in sorted(os.listdir(os.path.join(tmp, 'data', 't'))):
        o = json.load(open(os.path.join(tmp, 'data', 't', f)))
        if 'ref' in o:
            refs[f[:-5]] = o.pop('ref')
        S['t/' + f] = o
    ix = json.load(open(os.path.join(tmp, 'data', 'index.json')))
    rfs = {r['t']: r.pop('rf') for r in ix['list'] if 'rf' in r}
    S['index'] = ix
    for rel in ('data/top10.json',):
        p = os.path.join(tmp, rel)
        S[rel] = json.load(open(p)) if os.path.exists(p) else None
        if S[rel]:
            S[rel].pop('made', None)   # 만든 시각(분)만 다름
    for sub in ('db/log', 'data/xsig/log'):
        dd = os.path.join(tmp, sub)
        for f in sorted(os.listdir(dd)) if os.path.isdir(dd) else []:
            S[sub + '/' + f] = json.load(open(os.path.join(dd, f)))
    S['history'] = copy.deepcopy(HIST)
    S['log_day_calls'] = len(XLOG)
    left = [f for f in os.listdir(os.path.join(tmp, 'data', 't')) if f.endswith('.tmp')]
    return S, refs, rfs, left


def diff(a, b):
    ks = sorted(set(a) | set(b))
    return [k for k in ks if json.dumps(a.get(k), sort_keys=True, ensure_ascii=False) != json.dumps(b.get(k), sort_keys=True, ensure_ascii=False)]


def tmpd():
    return tempfile.mkdtemp(prefix='ref_onoff_')


def main():
    reg_on = copy.deepcopy(REG0); reg_on['ref_display'] = 'on'
    reg_off = copy.deepcopy(REG0); reg_off['ref_display'] = 'off'
    dirs = []
    try:
        # ① 켬 vs 끔
        a, b = tmpd(), tmpd(); dirs += [a, b]
        run(b, reg_off); Soff, Roff, Foff, _ = snap(b)
        txt = run(a, reg_on); Son, Ron, Fon, left = snap(a)
        dd = diff(Son, Soff)
        ok(not dd, f'켬 vs 끔: 출력 {len(Son)}묶음(종목 파일·index·top10·판정 기록·그림자 기록·주봉 목록) — ref·rf 빼면 차이 {len(dd)} {dd[:5]}')
        ok(not Roff and not Foff, f'끔: ref {len(Roff)}·rf {len(Foff)} = 0')
        ok(len(Ron) > 0 and set(Ron) == set(Fon), f'켬: 실제로 붙음 — ref {len(Ron)}개 = rf 줄 {len(Fon)}개(같은 종목)')
        ok(all(r['asof'] == str(ASOF.date()) and r['v'] == VER for r in Ron.values()), '켬: ref 모두 오늘 기준일·지금 버전')
        ok(not left, '켬: 임시 파일 안 남음')
        ok(Son['log_day_calls'] == 1 and 'data/xsig/log/%s.json' % ASOF.date() in Son, '그림자·표시 기록(XS.log_day)이 두 실행 모두 같은 내용으로 씀')
        ok(open(XR.REG, 'rb').read() == REG_BYTES and json.loads(REG_BYTES)['N_tests'] == REG0['N_tests'], f"등록부(누적 검정 수 N {REG0['N_tests']}) 바이트 그대로")
        ok('참고 표시:' in txt, '켬: 전 종목 판에서 새로 계산(XR.day) 로그')

        # ② 불러오기 실패·설정 오류 = 끔과 같음
        for mode in ('none', 'cfgerr'):
            c = tmpd(); dirs.append(c)
            run(c, reg_on, xr=mode); S2, R2, F2, _ = snap(c)
            dd = diff(S2, Soff)
            ok(not dd and not R2 and not F2, f"{'xref 불러오기 실패(XR=None)' if mode == 'none' else 'XR.config 예외'}: 엔진은 끝까지 — 끔과 차이 {len(dd)}, ref {len(R2)}")

        # ③ 전 종목 대량 결손: 비자동 종목 대부분의 마지막 봉이 기준일 앞 → XR.day 종목 수 < 300. 지난 ref(오늘 기준일·지금 버전)를 미리 넣어도 되살리지 않음
        seed = {t: {'asof': str(ASOF.date()), 'v': VER, **{k: v for k, v in r.items() if k in XR.KINDS}} for t, r in Ron.items()}
        STALE.update(NONAUTO[:len(NONAUTO) - 250])
        try:
            c = tmpd(); dirs.append(c)
            txt = run(c, reg_on, seed=seed); S3, R3, F3, _ = snap(c)
        finally:
            STALE.clear()
        ok(not R3 and not F3, f'대량 결손(참고 계산 종목 250 < 300): 지난 ref {len(seed)}개를 되살리지 않음 — ref {len(R3)}·rf {len(F3)}')
        ok('< 300' in txt and '결손' in txt, '대량 결손: 까닭(종목 수 부족)을 로그에 남김')

        # ④ 부분 실행(요청 종목만, full=False)
        on_t = sorted(Ron)
        if len(on_t) >= 5:
            A_, B_, C_, D_, F_ = on_t[:5]
            yest = str((ASOF - pd.offsets.BDay(1)).date())
            seed = {A_: dict(Ron[A_]),                                   # 맞음 → 이어 씀
                    B_: {**Ron[B_], 'asof': yest},                         # 기준일 다름 → 비움
                    C_: {**Ron[C_], 'v': '2026-12-01 v0'},                # 버전 다름 → 비움
                    D_: {**Ron[D_]},                                       # 마지막 봉 ≠ 기준일(아래 STALE) → 비움
                    F_: {**Ron[F_], **{k: {**v, 'd': 21} for k, v in Ron[F_].items() if k in XR.KINDS}}}   # D+21 → 만료로 비움
            extra = [x for x in SEL if x['t'] not in Ron and not x.get('auto')][:20]   # 20종목 넘어야 index를 씀(엔진 규칙)
            sel = [x for x in SEL if x['t'] in seed] + extra
            STALE.add(D_)
            try:
                c = tmpd(); dirs.append(c)
                with mock.patch.object(XR, 'day', lambda *a, **k: (_ for _ in ()).throw(AssertionError('부분 실행에서 XR.day를 부름'))):
                    txt = run(c, reg_on, sel=sel, partial=True, full=False, seed=seed); S4, R4, F4, _ = snap(c)
            finally:
                STALE.discard(D_)
            ok(set(R4) == {A_} and set(F4) == {A_}, f'부분 실행: 맞는 것만 이어 씀 ref {sorted(R4)}·rf {sorted(F4)} = [{A_}] · 기준일·버전·마지막 봉·D+21 안 맞는 {B_},{C_},{D_},{F_}는 ref·rf 함께 비움')
            ok(R4.get(A_) == seed[A_], '부분 실행: 이어 쓴 ref는 지난 것과 같음')
            ok('참고 표시 계산 실패' not in txt, '부분 실행: XR.day를 부르지 않음(새로 계산 안 함)')
            # 300종목 넘게 골라도 full=False면 새로 계산하지 않음(종목 수로 추정하지 않음)
            c = tmpd(); dirs.append(c)
            with mock.patch.object(XR, 'day', lambda *a, **k: (_ for _ in ()).throw(AssertionError('부분 실행에서 XR.day를 부름'))):
                txt = run(c, reg_on, sel=SEL, partial=True, full=False); S5, R5, F5, _ = snap(c)
            ok('참고 표시 계산 실패' not in txt and not R5, f'부분 실행 {len(SEL)}종목(≥300)도 full=False면 새로 계산 안 함 — 지난 ref 없으면 0')
            # 판정 기각(자동 내림) — 부분 실행 재사용에서도
            reg_rej = copy.deepcopy(reg_on)
            for s in reg_rej['signals']:
                if s['id'] in ('panic_rebound_loser', 'hold_warning'):
                    s['status'] = 'rejected'
            ok(XR.config(reg_rej) == {}, '판정 기각: 두 판정 신호가 기각되면 켜진 종류 0(자동 내림)')
            ok(XR.reuse(seed[A_], ASOF, ASOF, reg_rej) is None, '판정 기각: 지난 ref도 재사용 안 함')
        else:
            ok(False, f'부분 실행 검사에 쓸 참고 표시 종목이 모자람({len(on_t)})')

        # ⑤ 판정 기각(전 종목 판) — 분할매수 참고만 기각
        reg_rb = copy.deepcopy(reg_on)
        for s in reg_rb['signals']:
            if s['id'] == 'panic_rebound_loser':
                s['status'] = 'rejected'
        c = tmpd(); dirs.append(c)
        run(c, reg_rb); S6, R6, F6, _ = snap(c)
        ok(not any('buy_ref' in r for r in R6) and not any('b' in f for f in F6.values()), f'판정 기각(panic_rebound_loser): 분할매수 참고 0 — 남은 ref {len(R6)}(매수 보류만)')
        dd = diff(S6, Soff)
        ok(not dd, f'판정 기각: 나머지 출력은 끔과 같음 — 차이 {len(dd)} {dd[:4]}')

        # ⑥ D+20 만료(XR.active)
        idx = pd.bdate_range('2026-01-01', periods=60)
        for pos, want in ((59, 1), (40, 20), (39, None)):
            keep = np.zeros(60, bool); keep[pos] = True
            x = XR.active(idx, keep, {'s': keep.copy()})
            got = x['d'] if x else None
            ok(got == want, f'D+20 만료: 사건이 끝에서 {59 - pos}봉 전 → D+{got}(기대 {want})')
        ev = np.zeros(60, bool); ev[[0, 10, 19, 20, 45]] = True
        ok(list(np.flatnonzero(XR.spaced(ev))) == [0, 20, 45], '같은 종목 20봉 간격: 앞 사건 뒤 20봉 안 재발화는 새 사건 아님')

        # ⑦ 저장 실패 — 원자 쓰기
        w = tmpd(); dirs.append(w)
        p = os.path.join(w, 'X.json'); json.dump({'a': 1, 'big': list(range(1000))}, open(p, 'w')); orig = open(p, 'rb').read()

        def half(obj, fh, **k):
            fh.write('{"a": 2, "bi'); raise IOError('시험: 쓰기 도중 실패')
        for name, patch in (('쓰기 도중 실패', mock.patch('json.dump', half)), ('바꿔 넣기 실패', mock.patch('os.replace', side_effect=OSError('시험: 교체 실패')))):
            try:
                with patch:
                    E._write_json_atomic(p, {'a': 3})
                raised = False
            except Exception:
                raised = True
            ok(raised and open(p, 'rb').read() == orig and os.listdir(w) == ['X.json'], f'저장 실패({name}): 예외 전달 · 원본 바이트 그대로 · 임시 파일 없음')
        # _ref_attach 안에서 한 종목 저장 실패 → 그 줄만 rf 없음, 파일은 그날 판정 그대로(ref 없음)
        bad = sorted(Ron)[0]
        real_w = E._write_json_atomic

        def wfail(pp, obj):
            if os.path.basename(pp) == f'{bad}.json':
                raise OSError('시험: 저장 실패')
            return real_w(pp, obj)
        c = tmpd(); dirs.append(c)
        with mock.patch.object(E, '_write_json_atomic', wfail):
            run(c, reg_on); S7, R7, F7, left = snap(c)
        ok(bad not in R7 and bad not in F7 and set(R7) == set(Ron) - {bad} and not left, f'저장 실패 1종목({bad}): 그 종목만 ref·rf 없음, 나머지 {len(R7)}개 그대로')
        dd = diff(S7, Soff)
        ok(not dd, f'저장 실패: 나머지 출력은 끔과 같음(종목 파일 손상 없음) — 차이 {len(dd)} {dd[:4]}')
    finally:
        for d in dirs:
            shutil.rmtree(d, ignore_errors=True)
    ok(open(XR.REG, 'rb').read() == REG_BYTES, '검사 뒤 등록부 바이트 그대로')
    print('결과:', '모두 통과' if not fail else f'실패 {len(fail)}건')
    sys.exit(1 if fail else 0)


if __name__ == '__main__':
    main()
