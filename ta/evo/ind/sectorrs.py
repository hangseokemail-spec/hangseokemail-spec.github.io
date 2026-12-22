"""업종 맨스필드: 업종 지수로 나눈 값이 제 200일 평균에서 얼마나 떨어졌나, 업종 자체의 힘(네온 제안)"""
from kit import *


def calc(b):
    r, q = b.c / b.g, b.g / b.m
    return dict(sec_mans=div(r, sma(r, 200)) - 1, sec_rs63=q / lag(q, 63) - 1, sec_rs200=div(q, sma(q, 200)) - 1)
