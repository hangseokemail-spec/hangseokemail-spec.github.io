#!/usr/bin/env python3
"""배달부 아틀라스 자르기(12/19 B 실행기) — 힉스필드 nano_banana_3 시트(4열×3줄, 투명 배경)를 작업실 규격(한 줄 12칸, 칸 160px, 발끝 159px)으로.
쓰는 법: python3 core/b/results/20261220/workroom-walk/cut_courier.py [시트.png 또는 주소]  → workroom/img/ch/courier.webp·courier-d.webp·courier-c.webp
작업실 규격으로 세 장: 기본(걷기·서기·인사) · -d(앞·뒤 걷기) · -c(서류·상자).
"""
import io, sys, urllib.request
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[5]
SRC = sys.argv[1] if len(sys.argv) > 1 else 'https://d8j0ntlcm91z4.cloudfront.net/user_3MgicSGgBwV8fylUrrgMSoP0v6o/hf_20261219_113637_0fdc9d4c-f9fa-43c5-a742-dc39d50ba30e.139d3085dbb476af30c522abb55a91adc92ddab84b61a656ba7521e722c729a9.png'
raw = urllib.request.urlopen(SRC, timeout=60).read() if SRC.startswith('http') else Path(SRC).read_bytes()
im = Image.open(io.BytesIO(raw)).convert('RGBA'); W, H = im.size; cw, ch = W / 4, H / 3
cells = []
for r in range(3):
    for c in range(4):
        cell = im.crop((int(c * cw), int(r * ch), int((c + 1) * cw), int((r + 1) * ch)))
        bb = cell.split()[3].point(lambda v: 255 if v > 40 else 0).getbbox(); cells.append(cell.crop(bb))
s = 142 / max(x.height for x in cells)   # 다른 캐릭터와 같은 키(칸 160 안 약 142px)
def strip(order, name):   # 시트 칸 번호 12개 → 한 줄 아틀라스
    out = Image.new('RGBA', (1920, 160), (0, 0, 0, 0))
    for i, n in enumerate(order):
        x = cells[n]; x = x.resize((max(1, round(x.width * s)), max(1, round(x.height * s))), Image.LANCZOS)
        out.alpha_composite(x, (i * 160 + 80 - x.width // 2, 159 - x.height))
    dst = ROOT / f'workroom/img/ch/{name}.webp'; out.save(dst, quality=86, method=6); print('저장', dst, dst.stat().st_size, 'bytes')
# 시트 칸: 0~3 옆 걷기 4~5 앞 걷기 6~7 뒤 걷기 8 서기 9 편지 건네기 10 상자 들고 11 손 인사
# 작업실 기본 아틀라스 규격(다른 캐릭터와 같음 — wr.js FR): 0~3 걷기 4~5 뛰기 6 서기 7 눈 감기 8~9 타자 10 잠 11 손 인사
strip([0, 1, 2, 3, 1, 3, 8, 8, 9, 9, 8, 11], 'courier')
# -d: 0~3 앞으로 걸어옴 4~7 뒤로 걸어감 8~11 옆 앉기(배달원은 앉지 않아 서기)
strip([4, 5, 4, 5, 6, 7, 6, 7, 8, 8, 8, 8], 'courier-d')
# -c: 8 서류 들고 걷기 9 상자 배달 — 나머지는 서기·인사
strip([8, 8, 8, 8, 8, 8, 8, 8, 9, 10, 8, 11], 'courier-c')
