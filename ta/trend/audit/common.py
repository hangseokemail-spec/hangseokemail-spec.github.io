"""검수용 공통: 규칙 넷(G1~G4)과 자료 불러오기."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from sim import Land, NAMES, COST
from land import mkt
DATA = os.environ['BT_DATA']
G1 = dict(door=2, door2=-1, rs=.7, cl=0, vol=1, slots=12, f0=1, add=0, addk=2, stop=3, exit=4, part=0, pfrac=.33, rebuy=0, tstop=0, sw=0, hold=0, pon=0, poff=0, key=0)
G2 = dict(G1, sw=7, add=1, f0=.5, part=2, rebuy=1, poff=2, hold=1, exit=8, slots=20, key=3)
G3 = dict(G1, door=15, sw=2, exit=0, hold=2, poff=1)
G4 = dict(G1, door=14, add=4, f0=.33, tstop=40, exit=10, key=1)
RULES = dict(G1=G1, G2=G2, G3=G3, G4=G4)


def plain(L):
    """sim_plain이 쓰는 모양으로. 시장 자료는 market.csv.gz에서 다시 만든다(Land의 스위치·둘 곳을 쓰지 않음)."""
    r = lambda n: mkt(n).reindex(L.d).ffill()
    q = mkt('GSPC')
    return dict(O=L.O, C=L.C, P=L.P, E=L.E, vr=L.vr, d=L.d, breadth=L.br, irx=r('IRX').fillna(4).values,
                r_spy=r('SPY').pct_change(fill_method=None).values, r_ief=r('IEF').pct_change(fill_method=None).values,
                r_gld=r('GLD').pct_change(fill_method=None).values, gspc=r('GSPC').values, q=q)
