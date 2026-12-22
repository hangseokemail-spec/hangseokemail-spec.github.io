"""거래대금 크기와 아미후드 비유동성(돈이 조금 돌아도 가격이 뛰는 정도)"""
from kit import *


def calc(b):
    d = b.c * b.v
    return dict(dollar=np.log(sma(d, 60) + 1), illiq=np.log(sma(np.nan_to_num(div(np.abs(ret(b.c)), d)), 60) + 1e-16))
