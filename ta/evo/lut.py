"""항마다의 점수표: 지표 자리(0~255) → 점수. 경쟁장과 매일 판정이 함께 쓴다."""
import numpy as np

B = np.arange(256) / 255.


def lut(terms):
    """[장세(0 내림장 1 오름장), 항, 256]"""
    out = np.zeros((2, len(terms), 256))
    for j, (g, shape, at, w, reg) in enumerate(terms):
        x = np.array([B, 1 - B, 1 - np.minimum(np.abs(B - at) * 2.5, 1), (B > at) * 1., (B < at) * 1.][shape] * w, float)
        x[0] = .5 * w                                                             # 자료가 없으면 중간 점수
        for k in (0, 1):
            if reg == 0 or reg == (1 if k == 1 else 2):
                out[k, j] = x
    return out
