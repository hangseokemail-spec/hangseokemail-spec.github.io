"""2번 과제: 자료를 t일에서 잘라 다시 만들어도 t일까지의 판(E·P·vr·U·폭·스위치·둘 곳)과 거래·계좌가 같은가. 날짜 20개.
  BT_DATA=<폴더> python3 cut.py          land.py 그대로
  BT_DATA=<폴더> python3 cut.py 254      land.py의 '전체 300일 못 되는 종목은 뺀다'만 254일로 바꿔서(원인 가리기, 원래 파일은 그대로)
E는 문 0(무작위)을 빼고 센다: 문 0은 줄 번호로 난수를 뽑아 종목 수가 바뀌면 원래 달라진다."""
import json, shutil, tempfile
os_threads = __import__('os').environ.setdefault('NUMBA_NUM_THREADS', '1')
from multiprocessing import Pool
from common import *
import land, sim
if len(sys.argv) > 1:
    import types
    src = open(land.__file__).read(); assert src.count('if n<300:continue') == 1
    alt = types.ModuleType('land_alt'); alt.__file__ = land.__file__
    exec(compile(src.replace('if n<300:continue', 'if n<%d:continue' % int(sys.argv[1])).replace('cache=True', 'cache=False'), 'land_alt', 'exec'), alt.__dict__)
    build = alt.build
else: build = land.build


def job(day):
    L = Land(DATA + '/land_B'); z = np.load(DATA + '/B.npz'); d = z['dates'].astype(str); a = np.searchsorted(d, '1994-01-01')
    e = int(np.searchsorted(d, day, 'right')); day = d[e - 1]; raw = [z[k][:, a:e] for k in 'OHLCV']; tmp = tempfile.mkdtemp(dir=DATA)
    try:
        so = sys.stdout; sys.stdout = open(os.devnull, 'w'); build(*raw, d[a:e], tmp); sys.stdout = so
        full = land.mkt; sim.mkt = lambda n: full(n)[lambda x: x.index <= day]       # 시장 자료도 그날에서 자름
        K = Land(tmp); sim.mkt = full
    finally: shutil.rmtree(tmp)
    T = K.C.shape[1]; kf = np.load(DATA + '/land_B/m.npz')['keep']; n = np.isfinite(raw[3]).sum(1)
    kk = np.zeros(len(n), bool); U = land.uni(raw[3], raw[4], 600); kk[U.any(1)] = True; kc = np.where(kk)[0]; row = np.searchsorted(kf, kc)
    assert (kf[row] == kc).all() and len(kc) == len(K.C)
    o = dict(day=str(day), stocks=len(kc)); short = n[kc] < 300
    ne = lambda x, y: ~((x == y) | (np.isnan(x.astype(float)) & np.isnan(y.astype(float))))
    rest = np.setdiff1d(np.arange(len(kf)), row)
    o['E_diff'] = int((K.E[1:] != L.E[1:, row, :T]).sum()); o['E_diff_long'] = int((K.E[1:, ~short] != L.E[1:, row[~short], :T]).sum())
    dp = ne(K.P, L.P[:, row, :T]); o['P_diff'] = int(dp.sum()); o['P_diff_long'] = int(dp[:, ~short].sum()); o['P_diff_raw_long'] = int(dp[:8][:, ~short].sum())
    o['short_stocks'] = int(dp[:, short].any((0, 2)).sum())
    x = np.abs(np.nan_to_num(K.P[8:]) - np.nan_to_num(L.P[8:, row, :T]))[:, ~short]; o['rank_gap'] = float(x.max())
    o['vr_diff_long'] = int(ne(K.vr, L.vr[row, :T])[~short].sum()); o['U_diff'] = int((K.U != L.U[row, :T]).sum()); o['U_missing'] = int(L.U[rest, :T].sum())
    o['breadth_gap'] = float(np.abs(K.br - L.br[:T]).max()); o['ew_gap'] = float(np.abs(K.ew - L.ew[:T]).max())
    o['switch_diff'] = int((K.S != L.S[:, :T]).sum()); o['park_gap'] = float(np.abs(K.park - L.park[:, :T]).max())
    for k, g in RULES.items():
        e1, _, t1 = K.go(g); e2, _, t2 = L.go(g, b=T)
        A = {(int(x[0]), int(x[1]), int(kc[int(x[2])]), round(float(x[3]), 9)) for x in t1}; B = {(int(x[0]), int(x[1]), int(kf[int(x[2])]), round(float(x[3]), 9)) for x in t2}
        o[k] = [len(B), len(A ^ B), float(np.abs(e1 / e2 - 1).max())]
    return o


if __name__ == '__main__':
    d = Land(DATA + '/land_B').d; r = np.random.default_rng(20261222); ix = np.sort(r.choice(np.arange(700, len(d) - 5), 20, replace=False))
    with Pool(3) as p: R = p.map(job, [d[i] for i in ix], chunksize=1)
    json.dump(R, open(os.path.join(HERE, 'cut%s.json' % (sys.argv[1] if len(sys.argv) > 1 else '')), 'w'), ensure_ascii=False, indent=1)
    for x in R: print(x)
