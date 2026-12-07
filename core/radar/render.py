#!/usr/bin/env python3
"""실적 레이더 시험판 화면 만들기 — core/radar/preview.html 틀에 data.json을 넣어 한 장짜리 HTML로.
  python3 core/radar/render.py --data <data.json> --out <index.html>
결과 HTML에는 카드 인용(15단어 미만)이 들어가므로 공개 허브·가판대에 올리지 않는다(비공개 자리·석스님 확인용).
"""
import argparse, json, os
ap = argparse.ArgumentParser()
ap.add_argument('--data', required=True)
ap.add_argument('--out', required=True)
a = ap.parse_args()
tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'preview.html')).read()
data = json.dumps(json.load(open(a.data)), ensure_ascii=False, default=list).replace('</', '<\\/')
open(a.out, 'w').write(tpl.replace('__DATA__', data))
print(a.out, os.path.getsize(a.out), 'bytes')
