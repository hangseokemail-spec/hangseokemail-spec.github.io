"""시험용 자료 읽기: fore_data.zip(야후 일봉, FRED)."""
import csv, io, os, sys, zipfile
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import odds


def load(path, start='1985-01-02'):
    z = zipfile.ZipFile(path); raw = {}
    for n in z.namelist():
        if n.startswith('y/'):
            rows = list(csv.DictReader(io.StringIO(z.read(n).decode())))
            t = n[2:-4].replace('_', '^') if n[2] == '_' else n[2:-4].replace('-F', '=F').replace('-X', '=X')
            raw[t] = ([r['date'] for r in rows], [float(r['close']) for r in rows], [float(r['adjclose'] or r['close']) for r in rows])
    d = np.array(raw['^GSPC'][0], dtype='datetime64[D]'); d = np.unique(d[d >= np.datetime64(start)])
    px = {}
    for t, (ds, c, a) in raw.items():
        ds = np.array(ds, dtype='datetime64[D]'); v = np.array(c if t[0] == '^' or '=' in t else a)
        o = np.argsort(ds, kind='stable'); ds, v = ds[o], v[o]
        i = np.searchsorted(ds, d, side='right') - 1
        x = np.where(i >= 0, v[np.maximum(i, 0)], np.nan)
        late = (d - ds[np.maximum(i, 0)]).astype(int)
        px[t] = np.where(late <= 7, x, np.nan)
    return odds.World(d, px)
