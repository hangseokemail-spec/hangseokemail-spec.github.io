"""지표별 예측력(정보계수 IC) 순위: alphalens(quantopian/alphalens, alphalens-reloaded)로 각 특징값과 20거래일 뒤 시장 대비 수익의 순위상관을 날짜마다 계산.
전체 기간과 최근 12개월을 나눠 '요즘 잘 맞는 지표'를 찾는다.
사용: python3 ic.py <데이터셋 pkl>  → db/indicator_ic.json
"""
import os, sys, json, warnings, numpy as np, pandas as pd
import alphalens as al
import features as F

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))


def ic_table(ds, feats, since=None):
    d = ds[ds.ex20.notna()]
    if since is not None: d = d[d.date >= since]
    out = {}
    for k in feats:
        x = d[["date", "t", k, "ex20"]].dropna()
        if x[k].nunique() < 5: continue
        fd = x.rename(columns={k: "factor", "ex20": "20D"}).set_index(["date", "t"])
        try:
            fd["factor_quantile"] = fd.groupby(level=0)["factor"].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
            ic = al.performance.factor_information_coefficient(fd, group_adjust=False, by_group=False)["20D"]
            mr = al.performance.mean_return_by_quantile(fd, by_date=False)[0]["20D"]
        except Exception:
            continue
        n = ic.notna().sum()
        out[k] = {"angle": F.FEATURES[k][0], "name": F.FEATURES[k][1], "ic": round(float(ic.mean()), 4),
                  "t": round(float(ic.mean() / ic.std() * np.sqrt(n / 4)), 2) if ic.std() > 0 else None,  # 20일 목표가 5일 간격 표본과 겹치므로 √(n/4)
                  "q5_q1": round(float((mr.iloc[-1] - mr.iloc[0]) * 100), 3), "dates": int(n)}
    return out


if __name__ == "__main__":
    ds = pd.read_pickle(sys.argv[1])
    feats = [k for k in F.FEATURES if k in ds.columns]
    last = ds.date.max()
    full = ic_table(ds, feats)
    recent = ic_table(ds, feats, since=last - pd.Timedelta(days=365))
    rows = []
    for k, v in full.items():
        r = recent.get(k, {})
        rows.append({"key": k, **v, "ic_12m": r.get("ic"), "t_12m": r.get("t"), "q5_q1_12m": r.get("q5_q1")})
    rows.sort(key=lambda x: -abs(x["ic_12m"] or 0))
    out = {"asof": str(last.date()), "note": "IC = 날짜마다 특징값 순위와 20거래일 뒤 시장 대비 수익 순위의 상관. 양수면 값이 클수록 잘 감, 음수면 반대. |t|≥2면 우연이 아니라고 봄.",
           "rows": rows}
    json.dump(out, open(os.path.join(HERE, "..", "db", "indicator_ic.json"), "w"), ensure_ascii=False, indent=0)
    print("전체 기간 IC 상위:")
    for x in sorted(rows, key=lambda x: -abs(x["ic"]))[:12]: print(f"  {x['name']:24s} IC {x['ic']:+.4f} t {x['t']}")
    print("최근 12개월 IC 상위:")
    for x in rows[:12]: print(f"  {x['name']:24s} IC {x['ic_12m']:+.4f} t {x['t_12m']}")
