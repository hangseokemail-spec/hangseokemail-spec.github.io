"""시장 꼭지 경고·바닥 확인 점수 구간별로 '그 뒤 S&P 500이 실제로 어땠나'(화면 설명용 숫자, 토큰 없음).
선생님 질문(2026-11-26): "꼭지 경고면 더 떨어질 가능성이 있다는 말이 되는 건가? 바닥 확인은 이제 오를 가능성이 높다는 말이고?"
→ 구간마다 20거래일 뒤 오른 비율·평균, 그 20일 안에 한 번이라도 −5% 넘게 빠진 비율(흔들림)을 세어 화면이 쉬운 말로 보여 준다.
입력: 월간 작업이 만든 날짜별 시장 점수(ds_sepa.pkl의 top_score·bot_score, 주 1회 표본) + SPY 시세.
사용: python3 turn_stats.py /tmp/chart_px /tmp/chart_month/ds_sepa.pkl   → data/turn_stats.json (매달 2일, MONTHLY.md 2-2)
"""
import os, sys, json
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import minervini as MV

TOP = [(20, "정상"), (40, "주의"), (60, "경계"), (80, "위험"), (100, "심각")]
BOT = [(25, "미확인"), (50, "찾는 중"), (75, "확인 가까움"), (100, "새 상승")]


def main(px_dir, ds_path):
    D = pd.read_pickle(ds_path)
    m = D.groupby("date")[["top_score", "bot_score"]].first()
    s = pd.read_csv(os.path.join(px_dir, "SPY.csv"))
    s.index = pd.to_datetime(s.ts, unit="s").dt.normalize()
    c = s.adjclose
    f20 = (c.shift(-20) / c - 1) * 100
    low20 = c[::-1].rolling(20, min_periods=1).min()[::-1].shift(-1)
    dd20 = (low20 / c - 1) * 100
    m = m.join(pd.DataFrame({"f20": f20, "dd20": dd20}), how="inner").dropna()

    def table(col, bands):
        out, lo = {}, -1
        for hi, lab in bands:
            g = m[(m[col] > lo) & (m[col] <= hi)]
            lo = hi
            if len(g) == 0:
                out[lab] = {"n": 0}; continue
            out[lab] = {"n": int(len(g)), "up20": round(float((g.f20 > 0).mean()) * 100, 1), "avg20": round(float(g.f20.mean()), 2),
                        "dd5": round(float((g.dd20 < -5).mean()) * 100, 1), "dd_avg": round(float(g.dd20.mean()), 2)}
        return out
    base = {"n": int(len(m)), "up20": round(float((m.f20 > 0).mean()) * 100, 1), "avg20": round(float(m.f20.mean()), 2),
            "dd5": round(float((m.dd20 < -5).mean()) * 100, 1)}
    o = {"made": pd.Timestamp.utcnow().strftime("%Y-%m-%d"), "from": str(m.index.min().date()), "to": str(m.index.max().date()),
         "sample": "주 1회(월간 데이터셋 날짜) — 그날 점수와 그 뒤 20거래일 S&P 500(SPY)",
         "all": base, "top": table("top_score", TOP), "bot": table("bot_score", BOT)}
    json.dump(o, open(os.path.join(HERE, "..", "data", "turn_stats.json"), "w"), ensure_ascii=False, indent=1)
    return o


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1], sys.argv[2]), ensure_ascii=False, indent=1))
