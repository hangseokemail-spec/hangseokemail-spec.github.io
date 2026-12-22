"""얼린 시험 자료 — 12/18 종가까지의 시세 묶음과 그때 state.json(v2·전환 대기). 실제 시세가 고쳐져도 시험이 안 깨지게(12/22).

실제 자료가 깨진 날을 잡는 일은 시험이 아니라 port_v2.verify()와 judge.py의 기준 판 대조가 맡는다."""
import gzip
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, 'state-20261218.json')


def unpack(root):
    """root에 <티커>.json으로 풀어 줌 → root"""
    os.makedirs(root, exist_ok=True)
    with gzip.open(os.path.join(HERE, 'px-20261218.json.gz'), 'rt', encoding='utf-8') as g:
        for t, d in json.load(g).items():
            with open(os.path.join(root, f'{t}.json'), 'w') as f:
                json.dump(d, f)
    return root
