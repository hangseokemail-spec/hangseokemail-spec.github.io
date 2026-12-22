"""계절성: 지난 해들의 같은 달 수익(헤스턴·사드카)"""
from kit import *


def calc(b):
    k = [lag(b.c, 252 * y - 21) / lag(b.c, 252 * y) - 1 for y in (1, 2, 3)]
    return dict(season=np.where(np.isnan(k[1]), k[0], np.nanmean(np.stack([np.nan_to_num(x) for x in k]), 0)))
